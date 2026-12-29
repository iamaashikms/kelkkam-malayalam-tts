# 4. Several engines, one in memory at a time

Date: 2026-12-26. Status: accepted. Since 2026-12-29 Piper is the default instead of Maya 2, at the owner's
wish.

**Context.** The owner wants to switch between voice engines. Each large engine needs about 4 GB of
memory, and we want setup without accounts.

**Decision.** Offer Maya 2 (most natural, default), Svara (moods) and Piper (fast). All implement
`TTSEngine` and are listed in `app/engines/registry.py`. Starting a conversion unloads the other
engines. Setup installs Maya 2 and Piper; Svara is an optional 3.6 GB.

**Consequences.** Switching costs a few seconds of loading. Piper brings a GPL-3.0 dependency, which
matters if the project is published under a licence. Engines that need an account (Mozhi-TTS, IndicF5)
or forbid commercial use (OmniVoice, MMS) were left out.
