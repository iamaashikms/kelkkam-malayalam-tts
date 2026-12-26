"""The contract between the application and any speech engine."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

import numpy as np
from numpy.typing import NDArray

Samples = NDArray[np.float32]


@dataclass(frozen=True)
class Voice:
    id: str
    label: str


class TTSEngine(Protocol):
    @property
    def name(self) -> str:
        """Identifies the model version, so that audio from different models is never mixed."""
        ...

    @property
    def sample_rate(self) -> int: ...

    @property
    def voices(self) -> tuple[Voice, ...]: ...

    @property
    def is_installed(self) -> bool: ...

    def load(self) -> None:
        """Load the model. Does nothing when it is already in memory."""
        ...

    def expand_numbers(self, text: str) -> str:
        """Write numbers, dates and money as words."""
        ...

    def synthesize(self, text: str, voice: str, seed: int) -> Samples:
        """Return mono speech for one short piece of text."""
        ...
