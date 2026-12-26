"""The list of generated audio, kept as plain files: one WAV and one JSON description each."""

from __future__ import annotations

import json
import logging
import re
import uuid
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path

from app.audio.export import delete_audio

logger = logging.getLogger(__name__)

_ID = re.compile(r"[A-Za-z0-9_-]+")
_PREVIEW_CHARS = 160


@dataclass(frozen=True)
class Recording:
    id: str
    text: str
    words: int
    engine: str
    voice: str
    mood: str
    duration: float
    seconds_taken: float


def count_words(text: str) -> int:
    return len(text.split())


def preview(text: str) -> str:
    line = " ".join(text.split())
    return line if len(line) <= _PREVIEW_CHARS else line[:_PREVIEW_CHARS].rstrip() + "…"


class Library:
    def __init__(self, folder: Path) -> None:
        self._folder = folder

    @staticmethod
    def new_id(engine: str, voice: str) -> str:
        """A file name that sorts by time and can be recognised in Finder."""
        speaker = re.sub(r"[^A-Za-z0-9]+", "-", f"{engine}-{voice}").strip("-")
        return f"{datetime.now():%Y-%m-%d_%H-%M-%S}_{speaker}_{uuid.uuid4().hex[:6]}"

    def wav(self, recording_id: str) -> Path:
        return self._folder / f"{recording_id}.wav"

    def add(self, recording: Recording) -> None:
        self._description(recording.id).write_text(
            json.dumps(asdict(recording), ensure_ascii=False, indent=2), encoding="utf-8"
        )

    def get(self, recording_id: str) -> Recording | None:
        # The id comes from a web address: never let it point outside the folder.
        if not _ID.fullmatch(recording_id) or not self.wav(recording_id).is_file():
            return None
        try:
            fields = json.loads(self._description(recording_id).read_text(encoding="utf-8"))
            return Recording(**fields)
        except (OSError, ValueError, TypeError):
            logger.warning("Skipping %s: its description cannot be read", recording_id)
            return None

    def all(self) -> list[Recording]:
        """Newest first."""
        ids = sorted((path.stem for path in self._folder.glob("*.json")), reverse=True)
        return [recording for i in ids if (recording := self.get(i)) is not None]

    def delete(self, recording_id: str) -> None:
        self._description(recording_id).unlink(missing_ok=True)
        delete_audio(self.wav(recording_id))

    def clear(self) -> None:
        for path in [*self._folder.glob("*.json"), *self._folder.glob("*.wav")]:
            self.delete(path.stem)

    def _description(self, recording_id: str) -> Path:
        return self._folder / f"{recording_id}.json"
