"""Speed, pitch and tone. They change finished audio, so trying a setting needs no new speech."""

from __future__ import annotations

from dataclasses import dataclass

SPEED_RANGE = (0.5, 2.0)
PITCH_RANGE = (-6.0, 6.0)  # semitones
TONE_RANGE = (-5.0, 5.0)  # negative is warmer, positive is brighter

_DECIBELS_PER_TONE_STEP = 1.5
_MIN_ATEMPO = 0.5  # the slowest single step FFmpeg accepts
_PEAK = 0.89  # -1 dBFS


@dataclass(frozen=True)
class Sound:
    speed: float = 1.0
    pitch: float = 0.0
    tone: float = 0.0

    @property
    def is_natural(self) -> bool:
        return self == Sound()

    @property
    def tag(self) -> str:
        """A file name part that is different for every setting."""
        return f"s{self.speed:g}p{self.pitch:g}t{self.tone:g}"

    def filters(self, sample_rate: int) -> str:
        """The FFmpeg filter chain for these settings."""
        chain: list[str] = []
        ratio = 2 ** (self.pitch / 12)
        if self.pitch:
            # Playing faster raises the pitch; the tempo step below takes the extra speed out again.
            chain += [f"asetrate={round(sample_rate * ratio)}", f"aresample={sample_rate}"]
        chain += _tempo(self.speed / ratio)
        if self.tone:
            gain = self.tone * _DECIBELS_PER_TONE_STEP
            chain += [f"bass=g={-gain:g}:f=250", f"treble=g={gain:g}:f=3000"]
        # Boosted bass or treble must not distort.
        chain.append(f"alimiter=limit={_PEAK}:level=false")
        return ",".join(chain)


def _tempo(factor: float) -> list[str]:
    steps = []
    while factor < _MIN_ATEMPO:
        steps.append(f"atempo={_MIN_ATEMPO}")
        factor /= _MIN_ATEMPO
    return [*steps, f"atempo={factor:.6f}"]
