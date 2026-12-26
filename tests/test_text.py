from __future__ import annotations

import pytest

from app.core.errors import InvalidTextError
from app.core.text import join_ending, normalise, validate
from app.engines.maya import MayaEngine


@pytest.fixture(scope="module")
def expand(tmp_path_factory: pytest.TempPathFactory):  # type: ignore[no-untyped-def]
    # Number expansion is plain Python rules, so it needs no downloaded model.
    return MayaEngine(tmp_path_factory.mktemp("models")).expand_numbers


@pytest.mark.parametrize("text", ["", "   \n\t ", "...!?", "😀 🎉", "— • —"])
def test_text_without_words_is_rejected(text: str) -> None:
    with pytest.raises(InvalidTextError):
        validate(text, 100)


def test_too_long_text_is_rejected_with_the_limit() -> None:
    with pytest.raises(InvalidTextError, match="100"):
        validate("അ" * 101, 100)


def test_malayalam_english_and_numbers_are_accepted() -> None:
    for text in ("മലയാളം", "Hello", "123"):
        validate(text, 100)


@pytest.mark.parametrize(
    ("written", "spoken"),
    [
        ("1990-ൽ ജനിച്ചു.", "ആയിരത്തി തൊള്ളായിരത്തി തൊണ്ണൂറിൽ ജനിച്ചു."),
        ("ഡിസംബർ 26 ന് വരും.", "ഡിസംബർ ഇരുപത്തിയാറിന് വരും."),
        ("1-ാം ക്ലാസ്", "ഒന്നാം ക്ലാസ്"),
        ("വില ₹1,800 ആണ്.", "വില ആയിരത്തി എണ്ണൂറ് രൂപ ആണ്."),
        ("10 കി.മീ. ദൂരം", "പത്ത് കിലോമീറ്റർ ദൂരം"),
        ("5 kg അരി", "അഞ്ച് കിലോഗ്രാം അരി"),
        ("30°C ചൂട്", "മുപ്പത് ഡിഗ്രി സെൽഷ്യസ് ചൂട്"),
        ("5 PM ന് വരൂ", "വൈകുന്നേരം അഞ്ച് മണിക്ക് വരൂ"),
        ("അച്ഛൻ & അമ്മ", "അച്ഛൻ ആൻഡ് അമ്മ"),
        ("൧൨൩ രൂപ", "നൂറ്റി ഇരുപത്തിമൂന്ന് രൂപ"),
        ("50% ൽ താഴെ", "അമ്പത് ശതമാനത്തിൽ താഴെ"),
        ("5*3 = 15", "അഞ്ച് ഗുണം മൂന്ന് സമം പതിനഞ്ച്"),
        ("1/2 കപ്പ്", "അര കപ്പ്"),
        ("2½ മണിക്കൂർ", "രണ്ടര മണിക്കൂർ"),
        ("3 1/4 കിലോ", "മൂന്നേകാൽ കിലോ"),
        ("COVID-19 കാലം", "COVID പത്തൊമ്പത് കാലം"),
        ("2018-ലെ പ്രളയം", "രണ്ടായിരത്തി പതിനെട്ടിലെ പ്രളയം"),
        ("Rs. 50/- മാത്രം", "അമ്പത് രൂപ മാത്രം"),
        ("10-20 പേർ", "പത്ത്-ഇരുപത് പേർ"),
        ("38,863 ച.കി.മീ. ആണ്", "മുപ്പത്തിയെട്ടായിരത്തി എണ്ണൂറ്റി അറുപത്തിമൂന്ന് ചതുരശ്ര കിലോമീറ്റർ ആണ്"),
    ],
)
def test_written_forms_become_speakable(written, spoken, expand) -> None:  # type: ignore[no-untyped-def]
    assert normalise(written, expand) == spoken


def test_plain_prose_is_not_changed(expand) -> None:  # type: ignore[no-untyped-def]
    text = "ഇന്ന് നല്ല മഴയാണ്, പുറത്തിറങ്ങരുത്! The bus is late; നമുക്ക് നടക്കാം?"
    assert normalise(text, expand) == text


def test_old_chillu_spelling_becomes_modern() -> None:
    assert normalise("അവന്\u200d വന്നു", str) == "അവൻ വന്നു"


def test_other_joiners_are_kept() -> None:
    assert "\u200c" in normalise("സോഫ്റ്റ്\u200cവെയർ", str)


def test_markup_emoji_and_stage_directions_are_removed() -> None:
    assert normalise("# തലക്കെട്ട്\n\n**പ്രധാനം** 😀 [laughs]", str) == "തലക്കെട്ട്\nപ്രധാനം (laughs)"


def test_paragraphs_stay_separate() -> None:
    assert normalise("ഒന്ന്.\r\n\r\n***\r\nരണ്ട്.", str) == "ഒന്ന്.\nരണ്ട്."


@pytest.mark.parametrize(
    ("word", "ending", "joined"),
    [
        ("നൂറ്", "ിൽ", "നൂറിൽ"),
        ("ആയിരം", "ിൽ", "ആയിരത്തിൽ"),
        ("ആയിരം", "ാം", "ആയിരാം"),
        ("കോടി", "ിൽ", "കോടിയിൽ"),
        ("മണി", "ിന്", "മണിക്ക്"),
    ],
)
def test_endings_join_the_number_word(word: str, ending: str, joined: str) -> None:
    assert join_ending(word, ending) == joined
