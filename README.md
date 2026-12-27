# Malayalam TTS

Turns Malayalam text into speech, entirely on your Mac. No account, no cloud, no fees: your text
never leaves the computer. Paste text of any length, press **Convert to Speech**, listen, and
download the result as MP3, WAV or M4A.

- **Three voice engines to choose from**: natural (Maya 2), acted moods (Svara) or very fast (Piper)
- **Sound controls**: speed, pitch and tone, which you can change even after converting
- **A list of everything you generate**, to compare voices reading the same text, with a moving
  spectrum while it plays
- Reads numbers, dates, times, money, units and English words inside Malayalam text
- Splits long documents by itself and joins the parts into one file
- Continues where it stopped if a conversion is interrupted

**On this page:** [What you need](#what-you-need) · [Set it up](#set-it-up) · [Use it](#use-it) ·
[Engines](#choose-an-engine) · [Sound](#change-the-sound) · [Problems](#if-something-goes-wrong) ·
[How it works](#what-happens-under-the-hood) · [Credits and licences](#open-source-tools-and-credits)

## What you need

| | |
|---|---|
| Mac | With an Apple chip (M1 or newer) and 16 GB of memory or more. Check in the Apple menu > About This Mac. Intel Macs and Windows do not work |
| Free disk space | 8 GB. Add 4 GB if you want the Svara engine |
| Internet | Only for the setup: a download of about 4 GB |
| Time | 15 to 60 minutes, almost all of it waiting for the download |

Built and tested on a MacBook Pro M4 Pro with 24 GB. Other Macs have not been tested.

## Set it up

You do this once. No programming knowledge is needed: you copy each grey line into the **Terminal**
app and press Return. To open Terminal, press Command-Space, type `Terminal` and press Return.

**1. Install Homebrew**, the usual tool for installing free software on a Mac. Skip this if you have
it. Copy the command shown on [brew.sh](https://brew.sh) into Terminal and follow what it says. At
the end it may show two or three lines under "Next steps": run those too.

**2. Install Python and FFmpeg.**

```bash
brew install python@3.12 ffmpeg git
```

**3. Download this app.** This puts it in a folder called `malayalam-tts` in your home folder.

```bash
cd ~ && git clone https://github.com/iamaashikms/malayalam-tts.git
```

If it asks for a password or says "not found", the project is still private: ask its owner to
give your GitHub account access, or to send you the folder as a ZIP file.

**4. Run the setup.** It downloads the voices (about 4 GB) and everything else the app needs. All
of it stays inside the app's folder.

```bash
cd ~/malayalam-tts && ./scripts/setup.sh
```

When you see **✓ Ready**, it is done. If the download stops halfway, run the same line again: it
continues.

**5. Optional: add the Svara engine**, if you want voices that sound sad, afraid or angry (another
3.6 GB).

```bash
cd ~/malayalam-tts && ./scripts/setup.sh svara
```

## Use it

1. In Finder, open the `malayalam-tts` folder and double-click **Start Malayalam TTS.command**. A
   Terminal window opens, then the app appears in your browser.
2. Paste your text and choose an engine and a voice.
3. Press **Convert to Speech**. The first time takes a few seconds longer, while the voice loads.
4. Listen, adjust the sound if you like, then download the MP3, WAV or M4A.

To stop the app, close the Terminal window.

### Start it from VS Code or a terminal

In VS Code, choose **File > Open Folder** and open `malayalam-tts`. Then choose **Terminal > New Terminal**
and run:

```bash
./start.sh
```

The app opens in your browser. If the terminal is in another folder, go to the app's folder first, for
example with `cd ~/malayalam-tts`.

- **To stop it**, click in the terminal and press **Control-C**.
- **To restart it**, for example after an update, stop it and run `./start.sh` again.
- If it says the app is already running, it was started somewhere else: it only opens the page.
- `./start.sh --no-browser` starts it without opening the page, which is at <http://127.0.0.1:4740>.

**Stop** keeps the finished parts for 7 days: converting the same text with the same voice continues
from there.

### Your generated audio

Every conversion is added to the **Generated audio** list, with its voice, length, word count and the
time it took. To compare voices, keep the same text, choose another voice and convert again.

- **Name** gives the audio file its name. Leave it empty to use the first two words of the text and the
  voice, such as `രാത്രി_ആരോ_Meera`. If the name is taken, the new file gets `_2`, `_3` and so on.
- The files are in the app's folder, in `data/generated`. Git ignores them, so they are never uploaded.
- **Delete** removes one recording.
- **Refreshing the page deletes all of them**, stops a running conversion, empties the text box and
  frees the memory of the voices. Download what you want to keep first.
- Closing the page or the app deletes nothing: the list is there when you open the app again.

### Choose an engine

| Engine | Best for | Voices | Speed | Memory |
|---|---|---|---|---|
| **Maya 2** (normal choice) | Finished narration; the most natural | 10 | 10 minutes of speech in 1 to 2 minutes | about 5 GB |
| **Svara** | Stories that need a mood: happy, sad, fearful, angry, surprised or disgusted | 2 | 10 minutes of speech in about 14 minutes | about 5 GB |
| **Piper** | Quick drafts and slower Macs; sounds plainer. Meera, Arjun and Jahnavi* are clear; the other six women are less clear | 8, or 9 with Jahnavi* | 10 minutes of speech in about 10 seconds | under 1 GB |

All three were understood well by a speech recogniser: 2 to 5% of letters differed. Piper's six extra
women are the exception, with 10 to 11%: listen to the result before you use it. The mood applies
to the whole text. For a story that changes mood, convert each part separately.

\* Piper's Jahnavi is a copy of the Maya 2 voice that we trained ourselves. The setup does not download
her yet. She appears in the list when these two files are in the folder `models/piper-trained`:
`ml_IN-jahnavi-medium.onnx` and `ml_IN-jahnavi-medium.onnx.json`.

Changing the engine frees the memory of the previous one, so the next conversion starts a few
seconds later.

### Change the sound

| Control | What it does |
|---|---|
| **Speed** | From half to double speed, without changing the voice's pitch |
| **Pitch** | Deeper or higher, by up to 6 semitones, without changing the speed |
| **Tone** | Warmer (more bass) or brighter (more treble) |

You can move these before or after converting. The speech is not made again, so a change takes
moments, and the download has the sound you hear. Small changes sound best: beyond about 3 steps of
pitch, or a speed under 0.7×, the voice starts to sound artificial. **Reset sound** returns to normal.

### Tips for better speech

- Punctuation controls the rhythm: commas and full stops become pauses, a new line a longer pause.
- If a name or an English word sounds wrong, spell it the way it sounds in Malayalam script.
- Malayalam typed in English letters (Manglish) is read as English. Use Malayalam script.
- Check important numbers by ear. They are read correctly in our tests, but unusual formats exist.

## Update to a newer version

```bash
cd ~/malayalam-tts && git pull && ./scripts/setup.sh
```

## If something goes wrong

| Problem | What to do |
|---|---|
| `command not found: brew` | Finish step 1: run the lines Homebrew showed under "Next steps", then open a new Terminal window |
| "This app needs a Mac with an Apple chip" | The app cannot run on this computer |
| "No voice engine is installed yet" | Run `./scripts/setup.sh` in the app's folder, then start the app again |
| An engine says "(not installed)" | Run `./scripts/setup.sh` for Piper, or `./scripts/setup.sh svara` for Svara, then restart the app |
| "could not be loaded" | Close other large apps. If it keeps failing, run the setup again to repair the files |
| Only WAV, and the sound controls are grey | Install FFmpeg with `brew install ffmpeg`, then restart the app |
| "Port 4740 is used by another app" | Start with another port: `MTTS_PORT=4750 ./start.sh` |
| macOS refuses to open the `.command` file | Open System Settings > Privacy & Security, scroll down and click **Open Anyway** |
| "This part could not be read aloud correctly" | Check that part for unusual symbols, then press Convert again; finished parts are reused |
| Conversion is slow | Connect the charger, turn off Low Power Mode, or use Piper |

To remove the app, delete its folder. Everything it downloaded is inside; only Homebrew, Python and
FFmpeg stay.

## For developers

```bash
./scripts/setup.sh              # includes the developer tools
./scripts/check.sh              # formatting, lint, types, tests
./scripts/check.sh --model      # also tests every installed engine with its real voice
```

Optional environment variables: `MTTS_PORT` (4740), `MTTS_MODELS_DIR`, `MTTS_DATA_DIR`,
`MTTS_MAX_TEXT_CHARS` (500000), `MTTS_MAX_CHUNK_CHARS` (220), `MTTS_KEEP_DAYS` (7).

See [ARCHITECTURE.md](ARCHITECTURE.md), [CONTRIBUTING.md](CONTRIBUTING.md) and
[the engine comparison](docs/ENGINE_COMPARISON.md).

## What happens under the hood

The app is a small web server that runs only on your Mac. Your browser is just its window.

```
Your text
   │  1. Check       refuse empty or far too long text
   │  2. Clean up    "1990-ൽ" → "തൊണ്ണൂറിൽ": numbers, dates, money and units become words
   │  3. Split       into pieces of up to 220 characters, at the ends of sentences
   ▼
Voice engine         reads the pieces (Maya reads up to 12 at once)
   │  4. Verify      a silent, cut-off or stuck piece is made again
   │  5. Save        each finished piece, so an interruption loses nothing
   ▼
One audio file       pieces trimmed, faded and joined, with short pauses between them
   │  6. Sound       your speed, pitch and tone
   ▼
WAV · MP3 · M4A
```

**How each engine makes a voice**

- **Maya 2** works like a chatbot that writes sound instead of words. A language model (based on
  Qwen3) reads the text and predicts a stream of audio codes, 12.5 steps for each second. A second
  model, the Mimi codec, turns those codes into sound. Both run on the Mac's graphics chip.
- **Svara** uses the same idea with other parts: a Llama-based model writes codes for the SNAC codec.
  Its training included acted speech, so a tag such as `<sad>` at the end of the text changes
  how it is spoken.
- **Piper** is older and much smaller. eSpeak NG first turns the letters into speech sounds
  (phonemes). A compact neural network (VITS) then draws the whole sound wave in one go. It is fast
  enough to need only the processor.

**How the joins stay quiet.** Maya often stops one step (80 ms) too late, after it has already begun
another sound. The app recognises that false start by the silence before it and removes it. Every piece
is then trimmed, centred and faded in and out, so that nothing clicks where a pause begins.

**How the spectrum works.** Your browser splits the playing sound into 64 bands, from deep to high, many
times a second, and draws one bar for each.

**How the sound controls work.** The original speech is kept unchanged, and FFmpeg makes an adjusted
copy. Speed cuts the sound into tiny overlapping slices and spaces them differently. Pitch plays the
sound faster or slower, then corrects the length. Tone turns bass and treble up or down, and a
limiter prevents distortion.

**Why it is private.** The server answers only to your own Mac, the page loads nothing from outside,
and the app needs no internet after setup. An automated test runs each engine with network
connections forbidden.

## Open-source tools and credits

This app stands on the work of these projects. Thank you to everyone who made them.

### Voices and models

| What | Made by | Used for | Licence |
|---|---|---|---|
| [Maya 2 Native](https://huggingface.co/maya-research/maya2-native) ([8-bit Mac version](https://huggingface.co/aruntemme/maya2-native-mlx-8bit)) | Maya Research; converted by aruntemme | Main engine, and the number-reading rules | Apache-2.0 |
| [Qwen3 1.7B](https://huggingface.co/Qwen/Qwen3-1.7B-Base) | Alibaba Qwen | The language model inside Maya 2 | Apache-2.0 |
| [Mimi codec](https://huggingface.co/kyutai/moshiko-pytorch-bf16) | Kyutai | Turns Maya's codes into sound | [CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/) |
| [Svara v1](https://huggingface.co/kenpath/svara-tts-v1) ([8-bit Mac version](https://huggingface.co/mlx-community/svara-tts-v1-8bit)) | Kenpath Technologies; converted by mlx-community | Mood engine | Apache-2.0 |
| [Orpheus](https://huggingface.co/canopylabs/3b-hi-ft-research_release) and [Llama 3.2](https://huggingface.co/meta-llama/Llama-3.2-3B-Instruct) | Canopy Labs; Meta | The models Svara was built from | Apache-2.0; [Llama 3.2 licence](https://huggingface.co/meta-llama/Llama-3.2-3B-Instruct/blob/main/LICENSE.txt) |
| [SNAC codec](https://github.com/hubertsiuzdak/snac) | Hubert Siuzdak | Turns Svara's codes into sound | MIT |
| [Piper voices](https://huggingface.co/rhasspy/piper-voices/tree/main/ml/ml_IN) Meera and Arjun | Rhasspy and contributors, from the [Indic TTS Malayalam recordings](https://www.kaggle.com/code/mpwolke/indic-tts-malayalam-speech-corpus) | Fast engine | Collection: MIT. Recordings: see their page |
| [Piper voice "google"](https://huggingface.co/rhasspy/piper-voices/tree/main/ml/ml_IN/google/medium): Revathi, Bhavani, Lakshmi, Parvathy, Anjali and Nandini. The names are ours | Rhasspy and contributors, from [Google's crowd-sourced Malayalam recordings](https://openslr.org/63/) | Fast engine | Recordings: CC-BY-SA-4.0 |
| Piper voice Jahnavi | This project, trained on speech made with Maya 2, starting from Meera. Sentences from [OpenSLR 63](https://openslr.org/63/) | Fast engine | Maya 2: Apache-2.0. Sentences: CC-BY-SA-4.0. Meera: see above |

### Software

| What | Used for | Licence |
|---|---|---|
| [MLX](https://github.com/ml-explore/mlx) (Apple) and [mlx-audio](https://github.com/Blaizzy/mlx-audio) | Running Maya 2 and Svara on the Mac's graphics chip | MIT |
| [Piper](https://github.com/OHF-Voice/piper1-gpl) (Open Home Foundation), with [eSpeak NG](https://github.com/espeak-ng/espeak-ng) | Running the Piper voices; letters to speech sounds | GPL-3.0 |
| [ONNX Runtime](https://github.com/microsoft/onnxruntime) (Microsoft) | Running Piper's neural network | MIT |
| [Tokenizers](https://github.com/huggingface/tokenizers) and [huggingface_hub](https://github.com/huggingface/huggingface_hub) | Preparing text for Svara; downloading the models | Apache-2.0 |
| [FFmpeg](https://ffmpeg.org) | Speed, pitch, tone, MP3 and M4A. Installed separately | [LGPL or GPL](https://ffmpeg.org/legal.html) |
| [NumPy](https://numpy.org), [SoundFile](https://github.com/bastibe/python-soundfile) and [libsndfile](https://github.com/libsndfile/libsndfile) | Checking and joining audio | BSD-3-Clause; libsndfile LGPL-2.1 |
| [FastAPI](https://github.com/fastapi/fastapi) and [Uvicorn](https://github.com/Kludex/uvicorn) | The local web server | MIT; BSD-3-Clause |
| [uv](https://github.com/astral-sh/uv) | Installing exact versions of everything | Apache-2.0 or MIT |
| [pytest](https://github.com/pytest-dev/pytest), [Ruff](https://github.com/astral-sh/ruff), [mypy](https://github.com/python/mypy) | Testing and checking the code | MIT |

[uv.lock](uv.lock) lists every package with its exact version. The voices were compared with the
[IndicConformer Malayalam](https://huggingface.co/OpenVoiceOS/ai4bharat-indicconformer-ml-onnx) speech
recogniser, originally by AI4Bharat; the app itself does not use it.

### Before you publish or share

- Tell listeners that the voice is computer-generated. Do not use it to imitate a real person.
- For paid work, check the licences above yourself. The recordings behind the Piper voices have
  their own terms, which we have not been able to confirm.
- This project has no licence of its own yet, so others may not copy or change its code without the
  owner's permission. Piper is GPL-3.0: take that into account when choosing one.
