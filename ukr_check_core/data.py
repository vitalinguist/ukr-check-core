"""Resolve paths to shared data files.

Two data sources for calque pairs:

  1. Book corpus (Сербенська, Караванський, Антоненко-Давидович) — lives
     under the ukr-vital citation deployment by default. Both this package
     and the citation site read from the same file when available.
     Override the location with env var UKR_CHECK_DATA_DIR.

  2. Manual curated list — bundled with this package at
     ukr_check_core/data/manual_antisurzhyk.jsonl. High-confidence
     russianisms with no legitimate UA usage (e.g. "вопрос", "чтоби",
     "заболів"). These always ship with the package.
"""
from __future__ import annotations

import os
from pathlib import Path

_DEFAULT_BOOK_BASE = Path("/srv/ukr-vital/citation/eval")
_PACKAGE_DATA_DIR = Path(__file__).resolve().parent / "data"

BASE_DIR = Path(os.environ.get("UKR_CHECK_DATA_DIR", str(_DEFAULT_BOOK_BASE)))

# Canonical filenames (book corpus).
CALQUES_CLEANED = BASE_DIR / "28b_grounded_calques_cleaned.jsonl"
CALQUES_RAW = BASE_DIR / "28_grounded_calques.jsonl"
ENTRIES = BASE_DIR / "17_pilot_entries.jsonl"

# Bundled manual list (always present when package installed).
MANUAL_ANTISURZHYK = _PACKAGE_DATA_DIR / "manual_antisurzhyk.jsonl"


def calque_paths() -> list[Path]:
    """All JSONL files that should be loaded into the calque index.

    Order matters: the first file's entries take precedence on conflict
    (book corpus first, manual list extends).
    """
    out: list[Path] = []
    if CALQUES_CLEANED.exists():
        out.append(CALQUES_CLEANED)
    elif CALQUES_RAW.exists():
        out.append(CALQUES_RAW)
    if MANUAL_ANTISURZHYK.exists():
        out.append(MANUAL_ANTISURZHYK)
    return out


def calques_path() -> Path | None:
    """Path to the primary book-corpus calques file (back-compat shim)."""
    paths = calque_paths()
    return paths[0] if paths else None


def entries_path() -> Path | None:
    return ENTRIES if ENTRIES.exists() else None
