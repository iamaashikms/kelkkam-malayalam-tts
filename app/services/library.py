"""The list of generated audio, kept as plain files: one WAV and one JSON description each."""

from __future__ import annotations

import json
import logging
from dataclasses import asdict, dataclass
from pathlib import Path

from app.audio.export import MEDIA_TYPES, delete_audio
from app.services.naming import clean_name

logger = logging.getLogger(__name__)

_MAX_ID_BYTES = 200
_PREVIEW_CHARS = 160


@dataclass(frozen=True)
class Recording:
    id: str  # also its name, and the name of its files
    text: str
    words: int
    engine: str
    voice: str
    mood: str
    duration: float
    seconds_taken: float
    created: float = 0.0  # missing in recordings made before version 1.3


def count_words(text: str) -> int:
    return len(text.split())


def preview(text: str) -> str:
    line = " ".join(text.split())
    return line if len(line) <= _PREVIEW_CHARS else line[:_PREVIEW_CHARS].rstrip() + "…"


class Library:
    def __init__(self, folder: Path) -> None:
        self._folder = folder

    def free_id(self, name: str) -> str:
        """The name itself, or with _2, _3 … when it is taken: nothing is ever overwritten."""
        candidate, number = name, 1
        while self.wav(candidate).exists() or self._description(candidate).exists():
            number += 1
            candidate = f"{name}_{number}"
        return candidate

    def wav(self, recording_id: str) -> Path:
        return self._folder / f"{recording_id}.wav"

    def add(self, recording: Recording) -> None:
        self._description(recording.id).write_text(
            json.dumps(asdict(recording), ensure_ascii=False, indent=2), encoding="utf-8"
        )

    def get(self, recording_id: str) -> Recording | None:
        # The id comes from a web address: never let it point outside the folder.
        is_safe = recording_id and clean_name(recording_id) == recording_id
        if not is_safe or len(recording_id.encode()) > _MAX_ID_BYTES:
            return None
        if not self.wav(recording_id).is_file():
            return None
        try:
            fields = json.loads(self._description(recording_id).read_text(encoding="utf-8"))
            return Recording(**fields)
        except (OSError, ValueError, TypeError):
            logger.warning("Skipping %s: its description cannot be read", recording_id)
            return None

    def all(self) -> list[Recording]:
        """Newest first."""
        found = [self.get(path.stem) for path in self._folder.glob("*.json")]
        return sorted(filter(None, found), key=lambda r: (r.created, r.id), reverse=True)

    def delete(self, recording_id: str) -> None:
        self._description(recording_id).unlink(missing_ok=True)
        delete_audio(self.wav(recording_id))

    def clear(self) -> None:
        for path in list(self._folder.glob("*")):
            if path.suffix[1:] in {"json", *MEDIA_TYPES}:
                self.delete(path.stem)

    def _description(self, recording_id: str) -> Path:
        return self._folder / f"{recording_id}.json"
