from __future__ import annotations

import unicodedata

import pytest

from app.core.chunking import split_sentences, split_text

STORY = (
    "ഒരിക്കൽ ഒരു ഗ്രാമത്തിൽ രാമു എന്നൊരു കുട്ടി ഉണ്ടായിരുന്നു. അവൻ എന്നും പുഴക്കരയിൽ കളിക്കാൻ പോകും! "
    "ഒരു ദിവസം, പുഴയിൽ വെള്ളം കൂടി; എല്ലാവരും പേടിച്ചു. ഇനി എന്തു ചെയ്യും?\n"
    "അടുത്ത ദിവസം മഴ മാറി. The sun came out again."
)


def squeeze(text: str) -> str:
    return "".join(text.split())


@pytest.mark.parametrize("limit", [1, 7, 30, 80, 200, 5000])
def test_nothing_is_lost_or_reordered(limit: int) -> None:
    text = STORY * 5
    chunks = split_text(text, limit)
    assert squeeze("".join(c.text for c in chunks)) == squeeze(text)


@pytest.mark.parametrize("limit", [30, 80, 200])
def test_chunks_respect_the_limit(limit: int) -> None:
    assert all(0 < len(c.text) <= limit for c in split_text(STORY, limit))


def test_chunks_end_at_sentences_when_they_fit() -> None:
    assert all(c.text[-1] in ".!?" for c in split_text(STORY, 120))


def test_paragraph_ends_are_marked() -> None:
    chunks = split_text(STORY, 5000)
    assert [c.ends_paragraph for c in chunks] == [True, True]


@pytest.mark.parametrize(
    "sentence",
    ["ഡോ. രാജൻ വന്നു.", "എം. ടി. വാസുദേവൻ നായർ എഴുതി.", "വില 3.5 കോടി ആണ്.", "Mr. Nair വന്നു."],
)
def test_abbreviations_and_decimals_do_not_end_a_sentence(sentence: str) -> None:
    assert split_sentences(sentence) == [sentence]


def test_missing_space_after_full_stop() -> None:
    assert split_sentences("അവൻ വന്നു.അവൾ പോയി.") == ["അവൻ വന്നു.", "അവൾ പോയി."]


def test_text_without_spaces_never_loses_a_vowel_sign() -> None:
    chunks = split_text("കീ" * 500, 33)
    assert all(unicodedata.category(c.text[0])[0] == "L" for c in chunks)


def test_empty_text_gives_no_chunks() -> None:
    assert split_text(" \n ", 50) == []


def test_invalid_limit() -> None:
    with pytest.raises(ValueError, match="positive"):
        split_text("a", 0)
