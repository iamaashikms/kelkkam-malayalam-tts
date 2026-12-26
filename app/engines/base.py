"""The contract between the application and any speech engine."""

from __future__ import annotations

from collections.abc import Iterable, Iterator, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

import numpy as np
from numpy.typing import NDArray

Samples = NDArray[np.float32]


@dataclass(frozen=True)
class Voice:
    id: str
    label: str

    @property
    def short_label(self) -> str:
        """The label without its explanation: "Meera – woman, clear reader" becomes "Meera"."""
        return self.label.split(" – ")[0]


@dataclass(frozen=True)
class Mood:
    id: str
    label: str


@dataclass(frozen=True)
class ModelFiles:
    """Files of one Hugging Face repository, pinned to an exact version."""

    repo: str
    revision: str
    folder: str
    files: tuple[str, ...]


def are_downloaded(models: Iterable[ModelFiles], models_dir: Path) -> bool:
    return all((models_dir / m.folder / name).is_file() for m in models for name in m.files)


class TTSEngine(Protocol):
    @property
    def id(self) -> str:
        """Short permanent name, used by the page and by the download script."""
        ...

    @property
    def label(self) -> str: ...

    @property
    def description(self) -> str: ...

    @property
    def name(self) -> str:
        """Identifies the model version, so that audio from different models is never mixed."""
        ...

    @property
    def sample_rate(self) -> int: ...

    @property
    def voices(self) -> tuple[Voice, ...]: ...

    @property
    def moods(self) -> tuple[Mood, ...]:
        """Ways of speaking, the normal one first. Empty when the engine has no choice."""
        ...

    @property
    def model_files(self) -> tuple[ModelFiles, ...]: ...

    @property
    def is_installed(self) -> bool: ...

    def load(self) -> None:
        """Load the model. Does nothing when it is already in memory."""
        ...

    def unload(self) -> None:
        """Free the memory of the model. Does nothing when it is not loaded."""
        ...

    def expand_numbers(self, text: str) -> str:
        """Write numbers, dates and money as words."""
        ...

    def synthesize_many(
        self, texts: Sequence[str], voice: str, mood: str, seed: int
    ) -> Iterator[tuple[int, Samples]]:
        """Yield (position in ``texts``, mono speech) for short texts, in any order."""
        ...


class OneAtATime:
    """For engines that read one text at a time."""

    def synthesize(self, text: str, voice: str, mood: str, seed: int) -> Samples:
        raise NotImplementedError

    def synthesize_many(
        self, texts: Sequence[str], voice: str, mood: str, seed: int
    ) -> Iterator[tuple[int, Samples]]:
        for index, text in enumerate(texts):
            yield index, self.synthesize(text, voice, mood, seed)
