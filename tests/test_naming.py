from __future__ import annotations

import pytest

from app.services.naming import automatic_name, clean_name, file_name


@pytest.mark.parametrize(
    ("typed", "expected"),
    [
        ("  Scene   1 ", "Scene 1"),
        ("v1.2 (new) #3 50%", "v1.2 (new) #3 50%"),
        ("../../secret", "secret"),
        ("a/b:c~d", "a_b_c_d"),
        ("line\nbreak\u202e\x00", "line break"),
        ("അവന്\u200d", "അവന്\u200d"),  # older spelling that needs its invisible joiner
        ("???", ""),
        ("Aux", "audio Aux"),  # Windows keeps these names for itself
        ("con.1", "audio con.1"),
        ("console", "console"),
        (" . ", ""),
    ],
)
def test_typed_names_become_safe_file_names(typed: str, expected: str) -> None:
    assert clean_name(typed) == expected
    assert clean_name(expected) == expected


def test_automatic_name_is_two_words_and_the_voice() -> None:
    assert automatic_name("രാത്രി 12 മണിക്ക് ആരോ", "Meera") == "രാത്രി_12_Meera"
    assert automatic_name('"നിൽക്ക്!" – അവൾ പറഞ്ഞു', "Meera") == "നിൽക്ക്_അവൾ_Meera"
    assert automatic_name("മഴ.", "Voice A") == "മഴ_Voice_A"


def test_the_typed_name_comes_first() -> None:
    assert file_name("എന്റെ കഥ", "രാത്രി ആരോ", "Meera") == "എന്റെ കഥ"
    assert file_name("??", "രാത്രി ആരോ", "Meera") == "രാത്രി_ആരോ_Meera"


def test_long_names_fit_on_the_disk_and_keep_the_voice() -> None:
    assert len(file_name("ക" * 500, "", "Meera").encode()) <= 150
    name = file_name("", "ക" * 500 + " മഴ", "Meera")
    assert name.endswith("_Meera")
    assert len(name.encode()) < 200
