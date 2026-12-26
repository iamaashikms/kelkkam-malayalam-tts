# 5. Change speed, pitch and tone after the speech is made

Date: 2026-12-26. Status: accepted.

**Context.** Maya 2 and Svara have no speed or pitch setting, and making speech is slow.

**Decision.** Keep the original WAV and let FFmpeg make an adjusted copy when the player or a download
asks for it. The settings are part of the audio address.

**Consequences.** The controls work the same for every engine and take moments to try. They need FFmpeg.
Pitch also moves the character of the voice, so large changes sound artificial. Only the last adjusted
sound of each conversion is kept, because long recordings are large.
