# 6. Maya reads several parts at once

Date: 2026-12-26. Status: accepted.

**Context.** Maya made speech at about twice real time. Each 80 ms of sound needs 32 small steps in a row,
so the graphics chip mostly waited. mlx-audio can read only one text at a time.

**Decision.** `app/engines/maya_batch.py` repeats mlx-audio's reading loop for up to 12 texts together. A
waiting text takes the place of a finished one. Engines now receive all pieces and return them in any order.

**Tried and left out.** Compiling the slowest step (no gain in real use), 8 texts at once (6.8x against
8.5x), and smaller parts (more to read at once, but sentences would lose their flow).

**Consequences.** 8 to 9 times real time for long texts, with 1 GB more memory. One short part is no
faster. The loop copies the sampling rules of mlx-audio 0.6.13, so an update of that library needs a look
at both; a test with the real model compares the predictions.
