# 7. Piper voices trained on Maya 2 speech

Date: 2026-12-27. Status: accepted for Jahnavi, and for Charvi on 2026-12-29.

**Context.** The owner wants Maya's five women at Piper's speed. A voice cannot be copied between the two:
Piper needs a network trained for each voice.

**Decision.** Maya read an hour of sentences as Jahnavi (954 sentences, 62 minutes, text from
[OpenSLR 63](https://openslr.org/63/)). Piper's trainer (piper1-gpl 1.9.2) then continued from Meera's
checkpoint, 14 rounds as a trial and 330 more overnight, at about 83 seconds a round on the M4 Pro. The
voice is offered only when `models/piper-trained/ml_IN-<name>-medium.onnx` and its `.json` are there, so the
app works the same without it. `noise_scale` 0.5 and `noise_w` 0.333 in the `.json` are Meera's values.

Charvi was made the same way: 949 sentences, 64 minutes, 350 rounds in one night, straight from Meera.

**Needed on a Mac.** Batches padded to a few fixed sizes: every new size costs seconds and memory. 16
sentences at once, none longer than 7.3 seconds, and memory cleared when it passes 8 GB. PyTorch 2.9.1,
because 2.16 no longer has a function the trainer uses.

**Consequences.** One night for each voice. The training folder is outside this repository. The voice file
(63 MB) is not in Git: it belongs to the release `voices-1`, and the setup downloads it and checks its hash.
