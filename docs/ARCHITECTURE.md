# Architecture

One local process: a small web server (FastAPI) with a static page, and one background thread that
owns the speech model.

```
Browser page ──► app/ui/server.py ──► app/services/jobs.py ──► app/services/conversion.py
 (ui/static)      JSON API             one worker thread         the pipeline
                                                                  ├─ core/text.py       validate, normalise
                                                                  ├─ core/chunking.py   split
                                                                  ├─ engines/*.py       text → samples
                                                                  └─ audio/processing.py check, trim, join
                  app/audio/export.py  sound settings, MP3 and M4A with FFmpeg, when asked for
```

| Part | Responsibility | Depends on |
|---|---|---|
| `core` | Text rules and error types. No audio, no model | nothing |
| `engines` | `TTSEngine` protocol, one adapter for each engine, and their registry | `core` |
| `audio` | Trim, join, sound settings and export | `core`, `engines.base` (sample type) |
| `services` | Pipeline and job queue | all above, only through the protocol |
| `ui` | HTTP and the page | `services` |

`app/engines/registry.py` lists the engines; the first is the default. To add one, implement
`TTSEngine` and add it there. The page, the setup script and the job queue pick it up by themselves.

| Engine | Runs on | Model → sound |
|---|---|---|
| `maya.py` | graphics chip (MLX), Apple only | Qwen3-based model → Mimi codec |
| `svara.py` | graphics chip (MLX), Apple only | Llama-based model → SNAC codec; a tag after the text sets the mood |
| `piper.py` | processor (ONNX Runtime) | eSpeak NG phonemes → VITS network. Also offers voices we trained, when their files are in `models/piper-trained` |

## How a conversion works

1. **Validate**: refuse empty text, text without words, and text over the limit.
2. **Normalise**: modern chillu spelling, units, symbols; Maya's rules turn numbers into words; case
   endings are attached to them (`1990-ൽ` → `തൊണ്ണൂറിൽ`). Markdown marks and emoji are dropped.
3. **Split** into pieces of up to 220 characters: at paragraphs, then sentences, clauses, words.
4. **Speak** the pieces. An engine gets all of them and returns each one when it is ready, in any order.
   `maya_batch.py` reads up to 12 at once; `maya.py` removes the false start Maya leaves after the end of
   the speech. A piece that is silent, or far too short or long for its text, is generated again with
   another seed, then in smaller parts, before the conversion fails.
5. **Save** each piece to `data/work/<hash of model, voice, mood and text>/`. The same text finds the same
   folder, which is how an interrupted conversion continues.
6. **Join**: decode each piece, add pauses, write one mono 16-bit WAV at the engine's own rate. One
   piece is in memory at a time. The work folder is then deleted.
7. **Keep**: `services/naming.py` makes a safe file name, and `services/library.py` stores the WAV and a JSON description in `data/generated/`. These
   files are the list the page shows; there is no database.
8. **Sound**: `audio.wav?speed=1.2&pitch=-2&tone=1` makes an adjusted copy with FFmpeg. The original
   stays, so changing a setting never makes the speech again.

## Things to know

- **One thread for the model.** MLX arrays belong to the thread that made them, so the single-worker
  pool in `jobs.py` is required, not a simplification. A model stays loaded
  until another engine is used; `ConversionService` keeps only one in memory.
- **Refresh clears everything.** On a reload the page calls `DELETE /api/recordings`. Audio goes at once;
  unfinished pieces and models go on the worker thread, after the piece being read. Reloads that the
  browser does by itself (`document.wasDiscarded`) are ignored.
- **Pinned versions.** `mlx-audio` is pinned exactly because `maya.py` sets a private attribute to
  load the codec from `models/`. Model files are pinned by commit in each adapter.
- **Other systems.** `registry.py` offers Maya and Svara only on Apple chips, and `pyproject.toml` installs
  MLX only there. `app/engines/maya_numbers` is an unchanged copy of the number rules from mlx-audio, so
  that Piper reads numbers everywhere; a test on the Mac compares it with the original.
- **Windows** refuses to delete open files: `export.py` waits briefly, then leaves the file for the next
  refresh. `setup.sh` and `start.bat` only find Python; `scripts/setup.py` does the work on every system.
- **Security.** The server listens on 127.0.0.1 only, refuses other host names (DNS rebinding), and
  accepts JSON only, so other websites cannot start conversions. A strict content policy blocks
  outside scripts. There is no login: do not expose the port to a network.
