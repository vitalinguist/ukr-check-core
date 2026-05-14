"""Calque-pair matcher.

Loads grounded antisurzhyk pairs (Сербенська + Караванський +
Антоненко-Давидович, validator-cleaned) and scans input text for spans
matching the `avoid` side. Each surface formats the resulting matches
for its own audience.
"""
from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from typing import Iterator

from .data import calque_paths
from .lemma import lemma, lemmatize_phrase
from .tokens import UA_TOKEN_RE

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class CalqueMatch:
    """A span in the input text matching a known antisurzhyk avoid form.

    Fields are intentionally generic — each surface (human checker,
    UMI scorer, MCP) maps them to its own response shape.
    """
    start: int
    end: int
    surface: str        # The exact text span (case as in input).
    avoid_form: str     # The canonical avoid phrase from the data file.
    prefer: str         # Suggested replacement (canonical form).
    severity: str       # 'strict' | 'moderate' | 'soft' (from source)
    source: str         # 'serbenska-antysurzhyk' | 'karavansky-2016' | ...
    source_detail: str | None
    confidence: float   # 0..1, defaults to 0.8


# Module-level indices. Built once on first call to find_calques().
_AVOID: dict[str, dict] = {}
_PHRASES: set[str] = set()
_LOADED = False
_MAX_N = 5  # max n-gram length to scan


def _build_indices() -> None:
    global _LOADED
    if _LOADED:
        return
    paths = calque_paths()
    if not paths:
        logger.warning("ukr_check_core.calques: no data files found; "
                       "find_calques will return []")
        _LOADED = True
        return

    n_rows = n_skipped = 0
    per_source: dict[str, int] = {}
    for path in paths:
        for ln in path.read_text(encoding="utf-8").splitlines():
            if not ln.strip():
                continue
            try:
                r = json.loads(ln)
            except json.JSONDecodeError:
                n_skipped += 1
                continue
            phrase = (r.get("avoid") or "").lower().strip()
            if not phrase or len(phrase) < 2 or not r.get("prefer"):
                n_skipped += 1
                continue
            # Drop ALL Karavansky-authored entries (both his 2016
            # RU→UA dictionary and *Секрети української мови*). His
            # RU→UA dictionary structure required a stream of carve-outs
            # (no lemma-indexing for RU homonyms; OCR errors producing
            # "найти → находить"; 58% of rows non-AGREE per validator).
            # Net signal-to-noise wasn't worth the cumulative special
            # cases. Сербенська + Антоненко-Давидович + the manual
            # vitalinguist list cover the high-value russianisms cleanly.
            # Decision: 2026-05-14.
            src_str = (r.get("source") or "")
            if src_str.startswith("karavansky") or src_str.startswith("karavanskyi"):
                n_skipped += 1
                continue
            # Quality gate: drop rows whose validator-assigned class isn't
            # 'AGREE'. The cleaned-corpus file still contains:
            #   PREFER_FP        — the *suggested* replacement is itself a
            #                      russianism (would suggest one wrong form
            #                      for another)
            #   SENSE_CONDITIONAL — context-dependent; can fire wrong sense
            #   CARRIER_ARTIFACT — OCR / extraction artefact
            #   GAP              — missing target data
            # Letting these through produces hallucinated suggestions like
            # Karavansky's "найти → находить" (RU → RU). Stress-test 2026-05-14
            # caught this; filtering to AGREE-only drops ~3k bad pairs while
            # retaining the validator-approved entries.
            qc = r.get("quality_class") or r.get("quality_flag", "")
            if qc and qc != "AGREE" and qc != "validated_agree":
                n_skipped += 1
                continue
            entry = {
                "prefer": r["prefer"],
                "severity": r.get("severity", "moderate"),
                "source": r.get("source") or "ukr_vital",
                "source_detail": r.get("source_detail"),
                "confidence": float(r.get("confidence", 0.8)),
            }
            # Don't overwrite earlier-file entries (book corpus wins on
            # collision; manual list extends).
            if phrase not in _AVOID:
                _AVOID[phrase] = entry
                _PHRASES.add(phrase)
                per_source[entry["source"]] = per_source.get(entry["source"], 0) + 1
                # Lemma-index ONLY multi-token UA-native phrases. Single-token
                # avoid phrases that lemmatize collide with the entire
                # inflection paradigm of the lemma (e.g. Сербенська's
                # `хотять → хочуть` lemmatizes to `хотіти`, which then
                # matches correct `хочу`). Karavansky RU-source phrases
                # are also exempt from lemma-indexing.
                if entry["source"] != "karavansky-2016" and " " in phrase:
                    lemma_phrase = lemmatize_phrase(phrase)
                    if lemma_phrase != phrase:
                        _AVOID.setdefault(lemma_phrase, entry)
                        _PHRASES.add(lemma_phrase)
                n_rows += 1
    logger.info("ukr_check_core.calques: loaded %d pairs from %d file(s); "
                "by source: %s; skipped=%d",
                n_rows, len(paths), per_source, n_skipped)
    _LOADED = True


def find_calques(text: str) -> list[CalqueMatch]:
    """Scan `text` for spans matching known antisurzhyk avoid forms.

    Longest-match-first n-gram scan (n = 1..5). Once a span is claimed,
    overlapping shorter candidates are skipped — so a 3-gram hit
    suppresses the 1-gram subspans inside it.

    Surface-form match is preferred (so the input form is preserved in
    error messages); falls back to lemmatized form for inflection-aware
    matching (only effective for multi-token phrases — see _build_indices).
    """
    _build_indices()
    if not _AVOID or not text:
        return []

    tokens = [(m.group(0), m.start(), m.end()) for m in UA_TOKEN_RE.finditer(text)]
    if not tokens:
        return []

    matches: list[CalqueMatch] = []
    claimed: list[tuple[int, int]] = []

    def overlaps(s: int, e: int) -> bool:
        return any(s < ce and cs < e for cs, ce in claimed)

    for i in range(len(tokens)):
        for n in range(min(_MAX_N, len(tokens) - i), 0, -1):
            chunk = tokens[i:i + n]
            start = chunk[0][1]
            end = chunk[-1][2]
            if overlaps(start, end):
                continue
            surface = " ".join(t[0] for t in chunk).lower()
            phrase = surface if surface in _PHRASES else None
            if phrase is None:
                lemma_phrase = " ".join(lemma(t[0]) for t in chunk)
                if lemma_phrase in _PHRASES:
                    phrase = lemma_phrase
            if phrase is None:
                continue
            entry = _AVOID.get(phrase)
            if not entry:
                continue
            matches.append(CalqueMatch(
                start=start,
                end=end,
                surface=text[start:end],
                avoid_form=phrase,
                prefer=entry["prefer"],
                severity=entry["severity"],
                source=entry["source"],
                source_detail=entry.get("source_detail"),
                confidence=entry["confidence"],
            ))
            claimed.append((start, end))
            break

    matches.sort(key=lambda m: m.start)
    return matches


def calque_index_stats() -> dict[str, int]:
    """Diagnostic: how many pairs / phrases are loaded."""
    _build_indices()
    return {"calque_pairs": len(_AVOID), "phrases": len(_PHRASES)}


def _iter_raw_rows() -> Iterator[dict]:
    """Internal helper for tests/scripts that want raw access."""
    path = calques_path()
    if path is None:
        return
    for ln in path.read_text(encoding="utf-8").splitlines():
        if not ln.strip():
            continue
        try:
            yield json.loads(ln)
        except json.JSONDecodeError:
            continue
