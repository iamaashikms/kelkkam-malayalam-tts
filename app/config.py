"""Application settings. Every value can be overridden with an MTTS_* environment variable."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def _env_path(name: str, default: Path) -> Path:
    return Path(os.environ.get(name, default)).expanduser()


def _env_int(name: str, default: int) -> int:
    return int(os.environ.get(name, default))


@dataclass(frozen=True)
class Settings:
    models_dir: Path = field(
        default_factory=lambda: _env_path("MTTS_MODELS_DIR", PROJECT_ROOT / "models")
    )
    data_dir: Path = field(
        default_factory=lambda: _env_path("MTTS_DATA_DIR", PROJECT_ROOT / "data")
    )
    # Loopback only: the app has no login, so it must not be reachable from the network.
    host: str = "127.0.0.1"
    port: int = field(default_factory=lambda: _env_int("MTTS_PORT", 4740))
    max_text_chars: int = field(default_factory=lambda: _env_int("MTTS_MAX_TEXT_CHARS", 500_000))
    max_chunk_chars: int = field(default_factory=lambda: _env_int("MTTS_MAX_CHUNK_CHARS", 220))
    keep_days: int = field(default_factory=lambda: _env_int("MTTS_KEEP_DAYS", 7))

    @property
    def work_dir(self) -> Path:
        """Audio chunks of conversions that have not finished yet."""
        return self.data_dir / "work"

    @property
    def generated_dir(self) -> Path:
        """Finished audio. It stays until the user deletes it or refreshes the page."""
        return self.data_dir / "generated"
