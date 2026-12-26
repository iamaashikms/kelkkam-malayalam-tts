# Architecture

One local process: a small web server (FastAPI) with a static page, and one background thread that
owns the speech model.

```
Browser page ──► app/ui/server.py ──► app/services/jobs.py ──► app/services/conversion.py
 (ui/static)      JSON API             one worker thread         the pipeline
                                                                  ├─ core/text.py       validate, normalise
                                                                  ├─ core/chunking.py   split
                                                                  ├─ engines/maya.py    text → samples
                                                                  └─ audio/processing.py check, trim, join
                  app/audio/export.py  MP3 / M4A with FFmpeg, on first download
```

| Part | Responsibility | Depends on |
|---|---|---|
| `core` | Text rules and error types. No audio, no model | nothing |
| `engines` | `TTSEngine` protocol and the Maya 2 adapter | `core` |
| `audio` | Trim, join and export | `core`, `engines.base` (sample type) |
| `services` | Pipeline and job queue | all above, only through the protocol |
| `ui` | HTTP and the page | `services` |

`app/__main__.py` is the only place that picks a concrete engine. To add another one, implement
`TTSEngine` and pass it to `create_app`.

## How a conversion works

1. **Validate**: refuse empty text, text without words, and text over the limit.
2. **Normalise**: modern chillu spelling, units, symbols; Maya's rules turn numbers into words; case
   endings are attached to them (`1990-ൽ` → `തൊണ്ണൂറിൽ`). Markdown marks and emoji are dropped.
3. **Split** into pieces of up to 220 characters: at paragraphs, then sentences, clauses, words.
4. **Speak** each piece. A piece that is silent, or far too short or long for its text, is generated
   again with another seed, then in smaller parts, before the conversion fails.
5. **Save** each piece to `data/work/<hash of model, voice and text>/`. The same text finds the same
   folder, which is how an interrupted conversion continues.
6. **Join**: decode each piece, add pauses, write one 24 kHz mono 16-bit WAV. One piece is in memory
   at a time. The work folder is then deleted.

## Things to know

- **One thread for the model.** MLX arrays belong to the thread that made them, so the single-worker
  pool in `jobs.py` is required, not a simplification. The model loads once and stays loaded.
- **Pinned versions.** `mlx-audio` is pinned exactly because `maya.py` sets a private attribute to
  load the codec from `models/`. Model files are pinned by commit in `maya.py`.
- **Security.** The server listens on 127.0.0.1 only, refuses other host names (DNS rebinding), and
  accepts JSON only, so other websites cannot start conversions. A strict content policy blocks
  outside scripts. There is no login: do not expose the port to a network.
