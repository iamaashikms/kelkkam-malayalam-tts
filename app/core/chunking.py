"""Split long text into pieces the speech model can read reliably."""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Iterator
from dataclasses import dataclass

_ABBREVIATIONS = (
    "ഡോ", "ശ്രീ", "അഡ്വ", "പ്രൊഫ", "നമ്പർ", "നം", "രൂ", "സെ", "മി", "കി", "ക്രി",
    "Dr", "Mr", "Mrs", "Ms", "Prof", "St", "No", "vs", "etc", "e.g", "i.e",
)  # fmt: skip
_SENTENCE_END = re.compile(r"[.!?]+[\"')]*(?=\s|$)|[.!?]+(?=[\u0d05-\u0d39])")
_LAST_WORD = re.compile(r"[\w\u0d00-\u0d7f.]+$")
_CLAUSE_END = re.compile(r"(?<=[,;:])\s+")


@dataclass(frozen=True)
class Chunk:
    text: str
    ends_paragraph: bool = False


def split_text(text: str, max_chars: int) -> list[Chunk]:
    """Split at paragraphs, then sentences, then clauses, then words; never lose a character."""
    if max_chars < 1:
        raise ValueError("max_chars must be positive")
    chunks: list[Chunk] = []
    for paragraph in filter(None, (line.strip() for line in text.split("\n"))):
        parts = list(_pack(split_sentences(paragraph), max_chars))
        chunks += [Chunk(part) for part in parts[:-1]]
        chunks.append(Chunk(parts[-1], ends_paragraph=True))
    return chunks


def split_sentences(paragraph: str) -> list[str]:
    sentences, start = [], 0
    for match in _SENTENCE_END.finditer(paragraph):
        if match[0] == "." and _is_abbreviation(paragraph[start : match.start()]):
            continue
        sentences.append(paragraph[start : match.end()].strip())
        start = match.end()
    sentences.append(paragraph[start:].strip())
    return [s for s in sentences if s]


def _is_abbreviation(before: str) -> bool:
    word = _LAST_WORD.search(before)
    if word is None:
        return False
    # Initials (എം. ടി. or M. T.) are one letter, perhaps with its vowel sign.
    letters = [c for c in word[0] if unicodedata.category(c)[0] == "L"]
    return word[0] in _ABBREVIATIONS or (len(letters) == 1 and not word[0].isdigit())


def _pack(sentences: list[str], limit: int) -> Iterator[str]:
    """Join neighbouring sentences while they fit, so that the voice keeps its flow."""
    current = ""
    for piece in (p for s in sentences for p in _fit(s, limit)):
        if current and len(current) + 1 + len(piece) > limit:
            yield current
            current = piece
        else:
            current = f"{current} {piece}".strip()
    if current:
        yield current


def _fit(sentence: str, limit: int) -> Iterator[str]:
    if len(sentence) <= limit:
        yield sentence
        return
    clauses = _CLAUSE_END.split(sentence)
    if len(clauses) > 1:
        yield from _pack(clauses, limit)
        return
    words = sentence.split()
    if len(words) > 1:
        yield from _pack(words, limit)
        return
    yield from _split_word(sentence, limit)


def _split_word(word: str, limit: int) -> Iterator[str]:
    """Last resort for text without spaces. Never separates a letter from its vowel sign."""
    start = 0
    while len(word) - start > limit:
        end = start + limit
        while end > start + 1 and unicodedata.category(word[end])[0] == "M":
            end -= 1
        yield word[start:end]
        start = end
    yield word[start:]
