"""Picks the language of an answer from the script the person wrote in (ADV-1)."""

from __future__ import annotations

from khetsetu_shared.contracts.common import Language

DEVANAGARI_START = "\u0900"
DEVANAGARI_END = "\u097f"


def detect_language(text: str, default: Language) -> Language:
    """Return Hindi when the text contains Devanagari letters, otherwise the default."""
    if any(DEVANAGARI_START <= char <= DEVANAGARI_END for char in text):
        return Language.HI
    return default
