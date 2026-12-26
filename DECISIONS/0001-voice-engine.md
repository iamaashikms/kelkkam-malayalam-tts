# 1. Maya 2 Native through mlx-audio

Date: 2026-12-26. Status: accepted.

**Context.** We need natural Malayalam speech, offline, on Apple Silicon, with a licence that allows
publishing the audio, and a setup that works without accounts.

**Decision.** Use the 8-bit Maya 2 Native weights with `mlx-audio`. See
[the comparison](../docs/ENGINE_COMPARISON.md).

**Consequences.** 3.7 GB download, about 4 GB of memory, 1.5x real time. `mlx-audio` is pinned exactly,
because the adapter sets a private attribute to load the codec from `models/`; check `maya.py` when
upgrading. Mimi's CC-BY-4.0 licence requires attribution, given in the README.
