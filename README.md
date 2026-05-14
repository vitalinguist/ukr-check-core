# ukr-check-core

Shared core for Ukrainian-language checking. Powers three surfaces:

- **[ua.vitalinguist.com](https://ua.vitalinguist.com)** — human-readable grammar checker
- **[xcit.in](https://xcit.in)** — UMI (Ukrainian as Foreign Language) A1-C2 diagnostic test
- **[ukr.vitalinguist.com](https://ukr.vitalinguist.com)** — AI-friendly reference (also served via the [ukr-vitalinguist-mcp](https://github.com/vitalinguist/ukr-vitalinguist-mcp) MCP server)

Each surface formats results its own way; this package owns the data
loaders and matching logic so they stay in sync.

## Install

```bash
pip install ukr-check-core
# or
uv pip install ukr-check-core
```

## Public API

```python
from ukr_check_core import find_calques, CalqueMatch

matches = find_calques("На протязі дня я заболів.")
# [CalqueMatch(start=0, end=10, surface='На протязі', avoid_form='на протязі',
#              prefer='упродовж', severity='moderate',
#              source='serbenska-antysurzhyk', confidence=0.8),
#  CalqueMatch(start=15, end=22, surface='заболів', avoid_form='заболів',
#              prefer='захворів', severity='moderate',
#              source='manual:vitalinguist', confidence=0.95)]
```

## Data sources

The matcher loads from two JSONL files:

1. **Book corpus** (optional, ~1.6k validator-AGREE pairs) — Сербенська's
   *Антисуржик* + Антоненко-Давидович *Як ми говоримо*. Loaded from
   `/srv/ukr-vital/citation/eval/28b_grounded_calques_cleaned.jsonl` by
   default (override with `UKR_CHECK_DATA_DIR` env var). The file
   contains a `quality_class` field — only `AGREE` entries are loaded.

   **Karavansky entries (his 2016 RU→UA dictionary and *Секрети
   української мови*) are explicitly excluded.** His RU-headword
   structure required a cascade of carve-outs (no lemma-indexing, OCR
   errors, 58% non-AGREE per validator) that hurt signal-to-noise.
   Сербенська + Антоненко-Давидович + the manual list below cover the
   high-value russianisms cleanly.

2. **Manual antisurzhyk list** (bundled, 43+ pairs) — high-confidence
   russianisms with no legitimate UA usage (e.g. `вопрос → питання`,
   `чтоби → щоб`, `заболів → захворів`). Ships with the package at
   `ukr_check_core/data/manual_antisurzhyk.jsonl`.

When both files are present, the book corpus loads first and the manual
list extends it (no overwrites on collision).

## Matching guards

- **Single-token lemma-indexing is disabled** for one-word avoid forms.
  Lemmatizing single tokens collapses inflection paradigms (e.g.
  Сербенська's `хотять → хочуть` lemmatizes to `хотіти`, which would
  then match every form of "хотіти" including the correct `хочу`).
  Multi-token phrases are safe — combinations rarely collide.

- **Karavansky entries are never lemma-indexed.** Their `avoid` forms
  are Russian originals; lemmatizing through UA pymorphy creates UA
  homonym collisions.

## Lower-level primitives

For callers building on the same lemmatizer / token regex:

```python
from ukr_check_core import lemma, lemmatize_phrase, UA_TOKEN_RE

lemma("заболів")             # → "захворіти"  (pymorphy3 normal_form)
lemmatize_phrase("на протязі")  # → "на протяг"
UA_TOKEN_RE.findall(text)
```

The lemmatizer has a 200k-entry LRU cache, so repeated calls across
consumers don't pay the pymorphy3 parse cost twice.

## License

MIT. Data files vendored under `ukr_check_core/data/` follow upstream
licenses (CC BY-SA 4.0 for the citation-corpus pairs, public domain
or fair use for the manual curated list).
