"""Lemmatization wrapper. Shared LRU cache across all callers."""
from __future__ import annotations

import functools
import logging

from .tokens import UA_TOKEN_RE

logger = logging.getLogger(__name__)

try:
    import pymorphy3
    _MORPH = pymorphy3.MorphAnalyzer(lang="uk")
except Exception:  # pragma: no cover
    _MORPH = None
    logger.warning("pymorphy3 not available; lemmatization will return lowercased input")


@functools.lru_cache(maxsize=200_000)
def lemma(token: str) -> str:
    """Return the lemma (normal_form) of a Ukrainian token, lowercase."""
    if not _MORPH:
        return token.lower()
    try:
        return _MORPH.parse(token)[0].normal_form
    except Exception:
        return token.lower()


def lemmatize_phrase(phrase: str) -> str:
    """Return the phrase with each token replaced by its lemma."""
    toks = UA_TOKEN_RE.findall(phrase)
    if not toks:
        return phrase.lower().strip()
    return " ".join(lemma(t) for t in toks)


def morph_available() -> bool:
    return _MORPH is not None
