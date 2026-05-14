"""ukr-check-core: shared Ukrainian-language checking primitives.

Three surfaces consume this package, each formatting differently:

  * ua.vitalinguist.com  — human-readable inline editor highlights
  * xcit.in              — CEFR-weighted UMI diagnostic scoring
  * ukr.vitalinguist.com — AI-friendly MCP/REST for LLMs to call before
                            returning Ukrainian text to users

Public API (stable):

    from ukr_check_core import CalqueMatch, find_calques

    matches = find_calques("На протязі дня я зайнятий.")
    # -> [CalqueMatch(start=0, end=10, surface='На протязі', prefer='упродовж', ...)]

Lower-level primitives (lemma, tokens) are exported for callers that
need to share the lemmatizer cache with their own logic.
"""
from .calques import CalqueMatch, find_calques, calque_index_stats
from .lemma import lemma, lemmatize_phrase
from .tokens import UA_TOKEN_RE

__all__ = [
    "CalqueMatch",
    "find_calques",
    "calque_index_stats",
    "lemma",
    "lemmatize_phrase",
    "UA_TOKEN_RE",
]

__version__ = "0.1.0"
