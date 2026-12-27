"""How to read numbers in Malayalam, for every engine. The rules come with Maya 2."""

from __future__ import annotations

from app.engines.maya_numbers.normalization import normalise_text


def expand_malayalam_numbers(text: str) -> str:
    return str(normalise_text(text, "ml"))  # type: ignore[no-untyped-call, unused-ignore]
