"""How to read numbers in Malayalam, for every engine. The rules come with Maya 2."""

from __future__ import annotations


def expand_malayalam_numbers(text: str) -> str:
    from mlx_audio.tts.models.maya2.normalization import normalise_text

    return str(normalise_text(text, "ml"))
