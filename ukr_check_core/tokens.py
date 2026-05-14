"""Ukrainian word tokenization."""
import re

# Matches Cyrillic letters incl. Ukrainian-specific (ҐІЇЄ), apostrophes
# (straight and curly), and intra-word hyphens. Used for n-gram scanning.
UA_TOKEN_RE = re.compile(r"[А-Яа-яҐґІіЇїЄєЁё'’\-]+")
