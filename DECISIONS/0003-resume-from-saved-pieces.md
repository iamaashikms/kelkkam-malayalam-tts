# 3. Continue interrupted conversions from saved pieces

Date: 2026-12-26. Status: accepted.

**Context.** A long document can take an hour. A crash, a full disk or Stop must not waste that.

**Decision.** Save each piece in a folder named after a hash of the model, voice and normalised text.
Converting the same text again finds the folder and skips finished pieces. Success deletes it.

**Consequences.** No resume button, job database or extra state. Unfinished pieces stay up to 7 days.
Changing even one character of the text starts again from the beginning.
