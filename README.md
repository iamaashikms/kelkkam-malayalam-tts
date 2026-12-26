# Malayalam TTS

Turns Malayalam text into natural speech, entirely on your Mac. No account, no cloud, no fees: your
text never leaves the computer. Paste text of any length, press **Convert to Speech**, listen, and
download the result as MP3, WAV or M4A.

- Ten Malayalam voices (five women, five men)
- Reads numbers, dates, times, money, units and English words inside Malayalam text
- Splits long documents by itself and joins the parts into one file
- Continues where it stopped if a conversion is interrupted

## What you need

| | |
|---|---|
| Mac | Apple chip (M1 or newer), 16 GB memory or more. Built and tested on an M4 Pro with 24 GB |
| Disk | 8 GB free for setup; about 5 GB once installed |
| Python | 3.11, 3.12 or 3.13 |
| FFmpeg | For MP3 and M4A. WAV works without it |
| Internet | Only for the first setup (a 3.7 GB download) |

## Install

1. Install [Homebrew](https://brew.sh) if you don't have it, then Python and FFmpeg:

   ```bash
   brew install python@3.12 ffmpeg
   ```

2. Get the code and run the setup. It creates a private Python environment in `.venv` (nothing is
   installed globally) and downloads the speech model into `models/`.

   ```bash
   git clone https://github.com/iamaashikms/malayalam-tts.git
   cd malayalam-tts
   ./scripts/setup.sh
   ```

If the download is interrupted, run `./scripts/setup.sh` again.

## Use

1. Double-click **Start Malayalam TTS.command** in Finder. The app opens in your browser.
   (From Terminal: `.venv/bin/python -m app`.)
2. Paste your text and choose a voice.
3. Press **Convert to Speech**. The first conversion takes a few seconds longer, while the voice loads.
4. Listen, then press **Download MP3**, **Download WAV** or **Download M4A**.

Close the Terminal window to stop the app.

Speech is made about 1.5 times faster than it plays: a 10-minute narration takes 6 to 7 minutes.
**Stop** keeps the finished parts; converting the same text with the same voice continues from there.
Finished audio and unfinished parts are kept in `data/` and deleted after 7 days, so download what
you want to keep.

### Tips for better speech

- Punctuation controls the rhythm: commas and full stops become pauses, a new line a longer pause.
- If a name or an English word sounds wrong, spell it the way it sounds in Malayalam script.
- Check important numbers by ear. They are read correctly in our tests, but unusual formats exist.

## Offline use

After setup the app needs no internet connection, and it tells its libraries not to look for one. A
long conversion was tested with all network access blocked by macOS.

## Troubleshooting

| Problem | What to do |
|---|---|
| "The voice model is not installed yet" | Run `./scripts/setup.sh`, then start the app again |
| "The speech model could not be loaded" | Close other large apps. If it keeps failing, run `./scripts/setup.sh` to repair the files |
| Only WAV can be downloaded | Install FFmpeg (`brew install ffmpeg`), then restart the app |
| "Port 4740 is used by another app" | Start with another port: `MTTS_PORT=4750 .venv/bin/python -m app` |
| macOS refuses to open the `.command` file | Right-click it, choose **Open**, then **Open** again |
| "Part N could not be read aloud correctly" | Check that part for unusual symbols, then press Convert again; finished parts are reused |
| Conversion is slow | Connect the charger and turn off Low Power Mode |

## Settings

Optional environment variables: `MTTS_PORT` (4740), `MTTS_MODELS_DIR`, `MTTS_DATA_DIR`,
`MTTS_MAX_TEXT_CHARS` (500000), `MTTS_MAX_CHUNK_CHARS` (220), `MTTS_KEEP_DAYS` (7).

## The voice engine

The app uses [Maya 2 Native](https://huggingface.co/maya-research/maya2-native) (Maya Research, 2026)
through [mlx-audio](https://github.com/Blaizzy/mlx-audio), which runs it on the Mac's own graphics
chip. [docs/ENGINE_COMPARISON.md](docs/ENGINE_COMPARISON.md) explains why, with measurements.

Licences: Maya 2 weights Apache-2.0, Qwen3 base Apache-2.0, Mimi audio codec by Kyutai CC-BY-4.0,
mlx-audio MIT. The voices are synthetic characters, not real people. When you publish the audio,
please tell listeners that the voice is computer-generated.

## Development

```bash
./scripts/setup.sh              # includes the developer tools
./scripts/check.sh              # formatting, lint, types, tests
./scripts/check.sh --model      # also the test with the real voice
```

See [ARCHITECTURE.md](ARCHITECTURE.md) and [CONTRIBUTING.md](CONTRIBUTING.md).
