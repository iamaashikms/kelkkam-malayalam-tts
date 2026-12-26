"""The conversion pipeline: text in, one joined audio file out."""

from __future__ import annotations

import hashlib
import logging
import shutil
import time
from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from app.audio import processing
from app.config import Settings
from app.core.chunking import Chunk, split_text
from app.core.errors import AudioProcessingError, ConversionCancelled, SynthesisError
from app.core.text import normalise, validate
from app.engines.base import Samples, TTSEngine

logger = logging.getLogger(__name__)

SENTENCE_PAUSE = 0.35
PARAGRAPH_PAUSE = 0.75
_ATTEMPTS = 3
_MIN_SPLIT_CHARS = 40
# Malayalam is read at roughly 10-20 characters a second. Audio far outside that range means the
# model skipped words or got stuck, so the piece is generated again.
_MAX_CHARS_PER_SECOND = 26.0
_MIN_CHARS_PER_SECOND = 5.0

Progress = Callable[[int, int], None]
IsCancelled = Callable[[], bool]


@dataclass(frozen=True)
class Speaker:
    """Who reads the text, and how."""

    engine: TTSEngine
    voice: str
    mood: str = ""


@dataclass(frozen=True)
class ConversionResult:
    wav: Path
    duration: float


class ConversionService:
    def __init__(self, engines: Sequence[TTSEngine], settings: Settings) -> None:
        self._engines = engines
        self._settings = settings

    def check(self, text: str) -> None:
        validate(text, self._settings.max_text_chars)

    def convert(
        self,
        text: str,
        speaker: Speaker,
        destination: Path,
        on_progress: Progress = lambda done, total: None,
        is_cancelled: IsCancelled = lambda: False,
    ) -> ConversionResult:
        """Convert text to one WAV file.

        Finished pieces stay on disk until the whole text is done, so converting the same text
        again after a failure, a cancel or a crash continues where it stopped.
        """
        self.check(text)
        engine = speaker.engine
        self._load_only(engine)
        chunks = split_text(normalise(text, engine.expand_numbers), self._settings.max_chunk_chars)
        work = self._work_folder(chunks, speaker)
        work.mkdir(parents=True, exist_ok=True)
        destination.parent.mkdir(parents=True, exist_ok=True)

        paths = [work / f"{index:06d}.wav" for index in range(len(chunks))]
        missing = [
            index
            for index, path in enumerate(paths)
            if not processing.is_valid_chunk(path, engine.sample_rate)
        ]
        done = len(chunks) - len(missing)
        on_progress(done, len(chunks))
        if missing:
            if is_cancelled():
                raise ConversionCancelled("The conversion was stopped.")
            for position, audio in self._speak([chunks[i].text for i in missing], speaker):
                processing.save_chunk(paths[missing[position]], audio, engine.sample_rate)
                done += 1
                on_progress(done, len(chunks))
                if is_cancelled() and done < len(chunks):
                    raise ConversionCancelled("The conversion was stopped.")

        pauses = [PARAGRAPH_PAUSE if c.ends_paragraph else SENTENCE_PAUSE for c in chunks]
        parts = list(zip(paths, pauses, strict=True))
        duration = processing.join_chunks(parts, destination, engine.sample_rate)
        shutil.rmtree(work, ignore_errors=True)
        return ConversionResult(destination, duration)

    def remove_old_pieces(self) -> None:
        """Delete pieces of conversions that were left unfinished long ago."""
        oldest = time.time() - self._settings.keep_days * 86_400
        for path in self._settings.work_dir.glob("*"):
            if path.stat().st_mtime < oldest:
                shutil.rmtree(path, ignore_errors=True)

    def forget_everything(self) -> None:
        """Delete all unfinished pieces and free the memory of the engines."""
        shutil.rmtree(self._settings.work_dir, ignore_errors=True)
        for engine in self._engines:
            engine.unload()

    def _load_only(self, engine: TTSEngine) -> None:
        """Two large models at once would not fit in the memory of a 16 GB Mac."""
        for other in self._engines:
            if other is not engine:
                other.unload()
        engine.load()

    def _work_folder(self, chunks: list[Chunk], speaker: Speaker) -> Path:
        who = [speaker.engine.name, speaker.voice, speaker.mood]
        key = "\n".join([*who, *(c.text for c in chunks)])
        return self._settings.work_dir / hashlib.sha256(key.encode()).hexdigest()[:24]

    def _speak(self, texts: Sequence[str], speaker: Speaker) -> Iterator[tuple[int, Samples]]:
        """Yield (position, speech) in any order. Implausible results are tried again."""
        engine = speaker.engine
        waiting = list(range(len(texts)))
        for attempt in range(_ATTEMPTS):
            failed = []
            for position, audio in engine.synthesize_many(
                [texts[index] for index in waiting], speaker.voice, speaker.mood, 1000 + attempt
            ):
                index = waiting[position]
                speech = _usable_speech(texts[index], audio, engine.sample_rate)
                if speech is None:
                    failed.append(index)
                else:
                    yield index, speech
            waiting = sorted(failed)
            if not waiting:
                return
        for index in waiting:
            yield index, self._speak_in_halves(texts[index], speaker)

    def _speak_in_halves(self, text: str, speaker: Speaker) -> Samples:
        """Shorter text is easier for the model, so this is the last thing to try."""
        if len(text) < _MIN_SPLIT_CHARS:
            raise SynthesisError(
                f"This part could not be read aloud correctly: “{text[:60]}”. "
                "Check that part of the text, then press Convert again to continue."
            )
        halves = [half.text for half in split_text(text, len(text) * 2 // 3)]
        speech = dict(self._speak(halves, speaker))
        pause = np.zeros(int(SENTENCE_PAUSE * speaker.engine.sample_rate), dtype=np.float32)
        parts = [part for i in range(len(halves)) for part in (speech[i], pause)]
        return np.concatenate(parts[:-1])


def _usable_speech(text: str, audio: Samples, rate: int) -> Samples | None:
    """The speech without silence around it, or None when it cannot be right."""
    try:
        speech = processing.trim(audio, rate)
    except AudioProcessingError:
        logger.warning("A piece was silent: %s…", text[:20])
        return None
    seconds = len(speech) / rate
    if _is_plausible(len(text), seconds):
        return speech
    logger.warning("%d characters in %.1f s is implausible: %s…", len(text), seconds, text[:20])
    return None


def _is_plausible(characters: int, seconds: float) -> bool:
    fastest = characters / _MAX_CHARS_PER_SECOND - 0.5
    slowest = characters / _MIN_CHARS_PER_SECOND + 3.0
    return fastest <= seconds <= slowest
