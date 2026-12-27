"""Names for the generated files: the user's own, or one made from the text and the voice."""

from __future__ import annotations

import re
import unicodedata

# Not allowed in file names on a Mac or Windows. "~" marks the files made from a recording.
_FORBIDDEN = re.compile(r'[/\\:*?"<>|~]')
_RESERVED = re.compile(r"(con|prn|aux|nul|com\d|lpt\d)(\..*)?", re.IGNORECASE)  # by Windows
_JOINERS = "\u200c\u200d"  # invisible, but part of Malayalam spelling
_MAX_BYTES = 150  # macOS allows 255 for the whole file name; a Malayalam letter needs 3


def clean_name(name: str) -> str:
    """Make a safe file name, or "" when nothing is left. Cleaning twice changes nothing."""
    name = " ".join(name.split())
    name = "".join(c for c in name if c in _JOINERS or unicodedata.category(c)[0] != "C")
    name = unicodedata.normalize("NFC", _FORBIDDEN.sub("_", name)).strip(" ._")
    return f"audio {name}" if _RESERVED.fullmatch(name) else name


def file_name(name: str, text: str, voice: str) -> str:
    """The given name, or the first two words of the text and the voice: ``word_word_voice``."""
    return _shorten(clean_name(name)) or automatic_name(text, voice)


def automatic_name(text: str, voice: str) -> str:
    words = [word for part in text.split() if (word := _without_punctuation(part))]
    start = _shorten(clean_name("_".join(words[:2])))
    return "_".join(part for part in (start, clean_name(voice).replace(" ", "_")) if part)


def _without_punctuation(word: str) -> str:
    kept = [i for i, c in enumerate(word) if c in _JOINERS or unicodedata.category(c)[0] in "LMN"]
    return word[kept[0] : kept[-1] + 1] if kept else ""


def _shorten(name: str) -> str:
    return clean_name(name.encode()[:_MAX_BYTES].decode(errors="ignore"))
