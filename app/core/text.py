"""Validation and Malayalam text normalisation.

The goal is to turn written text into something that can be read aloud without changing what it
says. Numbers, dates and money are expanded by Maya 2's own Malayalam rules; this module adds what
those rules leave out: old chillu spellings, units, symbols, and case endings on numerals.
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Callable

from app.core.errors import InvalidTextError

NumberExpander = Callable[[str], str]

VIRAMA = "\u0d4d"
_ZWJ, _ZWNJ = "\u200d", "\u200c"

# Before Unicode 5.1 chillus were typed as consonant + virama + joiner. Both spellings are common.
_CHILLUS = {"ണ": "ൺ", "ന": "ൻ", "ര": "ർ", "ല": "ൽ", "ള": "ൾ", "ക": "ൿ"}
_OLD_CHILLU = re.compile(f"([{''.join(_CHILLUS)}]){VIRAMA}{_ZWJ}")

_UNITS = {
    "കി.മീ": "കിലോമീറ്റർ",
    "കി.ഗ്രാം": "കിലോഗ്രാം",
    "സെ.മീ": "സെന്റിമീറ്റർ",
    "മി.മീ": "മില്ലിമീറ്റർ",
    "മി.ലി": "മില്ലിലിറ്റർ",
    "ച.കി.മീ": "ചതുരശ്ര കിലോമീറ്റർ",
    "km/h": "കിലോമീറ്റർ പെർ അവർ",
    "km": "കിലോമീറ്റർ",
    "kg": "കിലോഗ്രാം",
    "cm": "സെന്റിമീറ്റർ",
    "mm": "മില്ലിമീറ്റർ",
    "ml": "മില്ലിലിറ്റർ",
    "mg": "മില്ലിഗ്രാം",
    "°C": "ഡിഗ്രി സെൽഷ്യസ്",
    "℃": "ഡിഗ്രി സെൽഷ്യസ്",
    "°F": "ഡിഗ്രി ഫാരൻഹീറ്റ്",
    "°": "ഡിഗ്രി",
}
_UNIT = re.compile(
    r"(?<=\d)\s*("
    + "|".join(re.escape(u) for u in sorted(_UNITS, key=len, reverse=True))
    + r")\.?(?![A-Za-z\u0d00-\u0d7f])",
)
# Written forms that Maya's number rules would misread, fixed before those rules run.
_REWRITES = (
    (re.compile(r"(?<=\d)\s*\*\s*(?=\d)"), " × "),
    (re.compile(r"(?<=\d)/-"), ""),  # 50/- is an old way to write 50 rupees
    (re.compile(r"(?<![\d/])1/2(?![\d/])"), "½"),
    (re.compile(r"(?<![\d/])1/4(?![\d/])"), "¼"),
    (re.compile(r"(?<![\d/])3/4(?![\d/])"), "¾"),
    (re.compile(r"(?<=[A-Za-z]{4})-(?=\d)"), " "),  # COVID-19 is a word, not a code to spell out
)
# Alone (½ = അര), and joined to the number before it (2½ = രണ്ടര).
_FRACTIONS = {"½": ("അര", "ര"), "¼": ("കാൽ", "േകാൽ"), "¾": ("മുക്കാൽ", "േമുക്കാൽ")}
_SYMBOLS = {"&": " ആൻഡ് ", "+": " പ്ലസ് ", "=": " സമം ", "×": " ഗുണം ", "÷": " ഹരണം "}

_PUNCTUATION = str.maketrans(
    {
        "“": '"', "”": '"', "„": '"', "«": '"', "»": '"',
        "‘": "'", "’": "'", "`": "'",
        "–": "-", "—": ",", "―": ",", "…": "...", "।": ".", "॥": ".",
        "•": ",", "·": ",",
        # The engine reads [square brackets] as stage directions such as [laughs].
        "[": "(", "]": ")", "{": "(", "}": ")",
    }
)  # fmt: skip

# Endings written after a numeral, with or without a hyphen: 1990-ൽ, 26 ന്, 1-ാം.
_ENDINGS = {
    "ൽ": "ിൽ", "ഇൽ": "ിൽ", "ിൽ": "ിൽ", "ന്": "ിന്", "ിന്": "ിന്", "ന": "ിന",
    "ാം": "ാം", "ആം": "ാം", "ാമത്തെ": "ാമത്തെ", "ആമത്തെ": "ാമത്തെ",
    "ാമത്": "ാമത്", "ആമത്": "ാമത്", "ലെ": "ിലെ", "ിലെ": "ിലെ",
    "ഓടെ": "ോടെ", "ോടെ": "ോടെ", "ലേക്ക്": "ിലേക്ക്", "ിലേക്ക്": "ിലേക്ക്",
    "ഉം": "ും", "ും": "ും", "ഓളം": "ോളം", "ോളം": "ോളം", "ലധികം": "ിലധികം",
}  # fmt: skip
_ENDING_PATTERN = "|".join(sorted(map(re.escape, _ENDINGS), key=len, reverse=True))
_MARK = "\ue000"  # private-use characters: keep an ending attached while its number is expanded
_MARK_END = "\ue001"
_NUMBER_ENDING = re.compile(
    rf"(?:(?<=[\d%])|(?<=[APap][Mm]))(?:\s*-\s*|\s+|{_ZWNJ})?({_ENDING_PATTERN})(?![\u0d00-\u0d7f])"
)
_MARKED = re.compile(rf"([\u0d00-\u0d7f]+)\s*{_MARK}(.+?){_MARK_END}")

_MARKDOWN = re.compile(
    r"^\s{0,3}(?:#{1,6}\s+|>\s+|[-*+]\s+)|[*~|\\^]+|(?<!\w)_+|_+(?!\w)", re.MULTILINE
)
_URL_OR_EMAIL = re.compile(r"\S*(?:://|www\.|@)\S*")


def validate(text: str, max_chars: int) -> None:
    """Raise InvalidTextError, with a message for the person, when nothing can be read aloud."""
    if not text.strip():
        raise InvalidTextError("Please enter some Malayalam text first.")
    if len(text) > max_chars:
        raise InvalidTextError(
            f"This text has {len(text):,} characters. The limit is {max_chars:,}. "
            "Please convert it in parts."
        )
    if not has_speech(text):
        raise InvalidTextError("This text has no words or numbers that can be read aloud.")


def has_speech(text: str) -> bool:
    return any(unicodedata.category(c)[0] in "LN" for c in text)


def normalise(text: str, expand_numbers: NumberExpander) -> str:
    """Return speakable text. Paragraph breaks are kept as newlines."""
    lines = _clean(text).split("\n")
    spoken = (_speak(line, expand_numbers) for line in lines)
    return "\n".join(line for line in spoken if has_speech(line))


def _clean(text: str) -> str:
    text = unicodedata.normalize("NFC", text.replace("\r\n", "\n").replace("\r", "\n"))
    text = re.sub("[\u2028\u2029\v\f]", "\n", text)
    text = _OLD_CHILLU.sub(lambda m: _CHILLUS[m[1]], text)
    for pattern, replacement in _REWRITES:
        text = pattern.sub(replacement, text)
    text = _MARKDOWN.sub(" ", text).translate(_PUNCTUATION)
    return "".join(c for c in text if c in "\n\t°₹" + _ZWJ + _ZWNJ or _is_readable(c))


def _is_readable(char: str) -> bool:
    """Drop control characters, emoji and private-use characters."""
    category = unicodedata.category(char)
    return category[0] in "LMNPZ" or category in {"Sc", "Sm"}


def _speak(line: str, expand_numbers: NumberExpander) -> str:
    for symbol, (alone, joined) in _FRACTIONS.items():
        line = re.sub(rf"(?<=\d)\s*{symbol}", _MARK + joined + _MARK_END, line)
        line = line.replace(symbol, alone)
    line = _UNIT.sub(lambda m: " " + _UNITS[m[1]], line)
    line = _NUMBER_ENDING.sub(lambda m: _MARK + _ENDINGS[m[1]] + _MARK_END, line)
    line = expand_numbers(line)
    line = _MARKED.sub(lambda m: join_ending(m[1], m[2]), line)
    line = line.replace(_MARK, "").replace(_MARK_END, "")
    if not _URL_OR_EMAIL.search(line):
        for symbol, word in _SYMBOLS.items():
            line = line.replace(symbol, word)
    return re.sub(r"\s+", " ", line).strip()


def join_ending(word: str, ending: str) -> str:
    """Attach a case ending that starts with a vowel sign to a Malayalam number word."""
    if word.endswith(VIRAMA):  # തൊണ്ണൂറ് + ിൽ = തൊണ്ണൂറിൽ
        return word[:-1] + ending
    if word.endswith("ം"):  # ആയിരം + ിൽ = ആയിരത്തിൽ, but ആയിരം + ാം = ആയിരാം
        return word[:-1] + (ending if ending.startswith("ാ") else "ത്ത" + ending)
    if word.endswith(("ി", "െ", "ീ")):  # കോടി + ിൽ = കോടിയിൽ, but മണി + ിന് = മണിക്ക്
        if ending == "ിന്":
            return word + "ക്ക്"
        return word + "യ" + ending
    return word + ending
