<div align="center">

# Kelkkam (കേൾക്കാം)

**Malayalam text to speech (TTS) that runs entirely on your computer.**<br>
Free, open source and offline. No account, no API key, no limits.

[![Checks](https://github.com/iamaashikms/kelkkam-malayalam-tts/actions/workflows/checks.yml/badge.svg)](https://github.com/iamaashikms/kelkkam-malayalam-tts/actions/workflows/checks.yml)
[![Licence: GPL-3.0](https://img.shields.io/badge/licence-GPL--3.0-blue)](LICENSE)
![Platforms: macOS, Windows and Linux](https://img.shields.io/badge/platform-macOS%20%7C%20Windows%20%7C%20Linux-black)
![Python 3.11 to 3.14](https://img.shields.io/badge/python-3.11%20to%203.14-blue)

[Install](#install) · [Voices](#voices-and-engines) · [API](docs/API.md) · [User guide](docs/USER_GUIDE.md) ·
[Questions](#frequently-asked-questions) · [How it works](#what-happens-under-the-hood)

<img src="docs/images/malayalam-tts-app.png" width="560" alt="Kelkkam, a Malayalam text to speech app: a Malayalam story in the text box, engine and voice menus, speed, pitch and tone sliders, and an audio player">

</div>

Kelkkam (*kēḷkkāṁ*, "let's listen") turns Malayalam text into natural speech and saves it as MP3, WAV or
M4A. Paste a sentence or a whole book chapter, choose one of 16 voices and press **Convert to Speech**.
It suits YouTube and Reels narration, audiobooks, podcasts, lessons, reading aloud, and apps that need a
Malayalam voice through a local [HTTP API](docs/API.md).

> **മലയാളം ടെക്സ്റ്റ് ടു സ്പീച്ച്:** മലയാളത്തിൽ എഴുതിയത് സ്വാഭാവികമായ ശബ്ദത്തിൽ കേൾക്കാം. സൗജന്യമാണ്,
> ഇന്റർനെറ്റ് ഇല്ലാതെ നിങ്ങളുടെ കമ്പ്യൂട്ടറിൽ തന്നെ പ്രവർത്തിക്കും.

## Why Kelkkam

- **Private by design.** After setup it needs no internet, and your text never leaves your computer. An
  automated test runs every engine with network connections forbidden.
- **Three engines in one app.** Maya 2 for the most natural voice, Svara for moods such as sad or fearful,
  Piper for speed.
- **Mac, Windows and Linux.** Every engine on Macs with an Apple chip; Piper everywhere else.
- **Made for Malayalam.** It reads numbers, dates, times, money and units as Malayalam words, attaches case
  endings (`1990-ൽ` → `തൊണ്ണൂറിൽ`), accepts old and new chillu spellings, and reads English words inside
  Malayalam text.
- **Built for long text.** Up to 500,000 characters at once. It splits at sentences, joins without clicks,
  checks every part, and continues where it stopped after an interruption.
- **Fast on Apple Silicon.** Ten minutes of narration take 1 to 2 minutes with Maya 2 and about 10 seconds
  with Piper, on an M4 Pro.
- **Its own Malayalam voices.** Piper's Jahnavi and Charvi were trained for this project, and
  [how it was done](docs/decisions/0007-train-piper-voices-on-maya.md) is written down.
- **A real app and an API.** A simple page for everyone, and a [documented local API](docs/API.md) for
  developers.
- **Measured, not just claimed.** [Eleven Malayalam TTS options compared](docs/ENGINE_COMPARISON.md), with
  licences and sizes, and the error rates and speed we measured, including the limits of our tests.

## Install

| Your computer | Voices you get | Download |
|---|---|---|
| **Mac with an Apple chip** (M1 or newer, 16 GB of memory) | All 16, including the most natural ones | about 4 GB |
| **Windows** 10 or 11, or **Linux** (64-bit Intel or AMD) | Piper's 4 fast voices | about 250 MB |

The first start downloads the voices, once. If the download stops, run the last step again: it continues.

### Mac

Install [Homebrew](https://brew.sh), open the **Terminal** app and paste these three lines, one after another:

```bash
brew install python@3.12 ffmpeg git
```

```bash
cd ~ && git clone https://github.com/iamaashikms/kelkkam-malayalam-tts.git
```

```bash
cd ~/kelkkam-malayalam-tts && ./start.sh
```

**Next time**, double-click **Start Malayalam TTS.command** in the `kelkkam-malayalam-tts` folder.

**Optional:** add the Svara engine for voices with moods (another 3.6 GB), then restart the app.

```bash
cd ~/kelkkam-malayalam-tts && ./scripts/setup.sh svara
```

### Windows

Open **PowerShell** from the Start menu and paste this line:

```powershell
winget install Python.Python.3.12 Git.Git Gyan.FFmpeg
```

Close PowerShell, open it again, and paste this line:

```powershell
cd ~; git clone https://github.com/iamaashikms/kelkkam-malayalam-tts.git; .\kelkkam-malayalam-tts\start.bat
```

**Next time**, double-click **start.bat** in the `kelkkam-malayalam-tts` folder.

### Linux

For Ubuntu and Debian; other systems need the same programs from their own store.

```bash
sudo apt update && sudo apt install python3 python3-venv ffmpeg git curl
```

```bash
cd ~ && git clone https://github.com/iamaashikms/kelkkam-malayalam-tts.git
```

```bash
cd ~/kelkkam-malayalam-tts && ./start.sh
```

### Every system

The app opens in your browser. To stop it, close the Terminal window or press Control-C.

**Update** to a newer version: run `git pull` in the app's folder, then `./scripts/setup.sh`
(on Windows `.\start.bat --setup`).

Something not working? See [Problems and solutions](docs/USER_GUIDE.md#if-something-goes-wrong). To remove
Kelkkam, delete its folder: everything it downloaded is inside.

## Voices and engines

| Engine | Best for | Voices | Ten minutes of speech take | Memory |
|---|---|---|---|---|
| **Piper** (default) | Quick drafts and slower computers; sounds plainer. **Also on Windows and Linux** | Women: Meera, Jahnavi, Charvi<br>Man: Arjun | about 10 seconds | under 1 GB |
| **Maya 2** (Mac only) | Finished narration; the most natural | Women: Jahnavi, Charvi, Malini, Vaidehi, Ahana<br>Men: Anirban, Vasant, Siddhant, Nakul, Satvik | 1 to 2 minutes | 5 GB |
| **Svara** (optional, Mac only) | Stories: happy, sad, fearful, angry, surprised, disgusted | One woman, one man | about 14 minutes | 5 GB |

Measured on a MacBook Pro M4 Pro with 24 GB. A speech recogniser understood all three engines well: most
voices had 2 to 5% of letters different, including its own mistakes. See
[the measurements](docs/ENGINE_COMPARISON.md) for details and limits.

You can change **speed**, **pitch** and **tone** after converting, without making the speech again. The
[user guide](docs/USER_GUIDE.md) explains everything else, with tips for better speech.

## Use it from your own programs

```bash
curl -s http://127.0.0.1:4740/api/jobs \
  -H 'Content-Type: application/json' \
  -d '{"text": "നമസ്കാരം! സുഖമാണോ?", "engine": "piper", "voice": "meera", "name": "hello"}'

curl -s -o hello.mp3 http://127.0.0.1:4740/api/recordings/hello/audio.mp3   # a few seconds later
```

The [API guide](docs/API.md) has every endpoint, and complete examples in Python and JavaScript.

## Frequently asked questions

**Is there a free Malayalam text to speech app that works offline?**
Yes. Kelkkam is free and open source, and after setup it makes Malayalam speech without the internet.

**Does it work on Windows, Linux, Intel Macs or phones?**
Windows and Linux: yes, with Piper's four voices. Maya 2 and Svara run through MLX, which this app uses on
Apple chips only. Intel Macs and phones: no. The Mac version was tested on an M4 Pro; other Apple chips
should work but have not been tested.

**Can I use the audio in YouTube videos or for paid work?**
The app itself adds no restriction to the audio you make. Each voice has its own licence: Maya 2 is
Apache-2.0. The terms of the recordings behind Piper's voices could not be confirmed. Check
[the licences](#voices-and-models) before paid work, and tell listeners that the voice is computer-generated.

**Can it clone a voice?**
No. It offers fixed voices only.

**Can it read Manglish (Malayalam in English letters)?**
No, that is read as English. Use Malayalam script.

**How is it different from cloud text to speech?**
Cloud services send your text to a company and usually need an account or payment. Kelkkam runs on your own
computer, so there is no cost for each character. In return you install it once, and the most natural voices need a recent Mac.

**How does it compare with IndicF5, Indic Parler-TTS, MMS or Mozhi-TTS?**
Those are speech models; Kelkkam is a complete app around three models. The
[comparison](docs/ENGINE_COMPARISON.md) says why each model was included or left out.

## Contributing

Help is welcome, above all from Malayalam speakers: tell us which words sound wrong in an
[issue](https://github.com/iamaashikms/kelkkam-malayalam-tts/issues). See [CONTRIBUTING.md](CONTRIBUTING.md),
the [architecture](docs/ARCHITECTURE.md) and the [roadmap](docs/ROADMAP.md).

If Kelkkam is useful to you, a star helps other Malayalam speakers find it.

## What happens under the hood

The app is a small web server that runs only on your computer. Your browser is just its window.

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

**Why it is private.** The server answers only to your own computer, the page loads nothing from outside,
and the app needs no internet after setup. An automated test runs each engine with network
connections forbidden.

## Open-source tools and credits

This app stands on the work of these projects. Thank you to everyone who made them.

### Voices and models

| What | Made by | Used for | Licence |
|---|---|---|---|
| [Maya 2 Native](https://huggingface.co/maya-research/maya2-native) ([8-bit Mac version](https://huggingface.co/aruntemme/maya2-native-mlx-8bit)) | Maya Research; converted by aruntemme | Main engine | Apache-2.0 |
| [Qwen3 1.7B](https://huggingface.co/Qwen/Qwen3-1.7B-Base) | Alibaba Qwen | The language model inside Maya 2 | Apache-2.0 |
| [Mimi codec](https://huggingface.co/kyutai/moshiko-pytorch-bf16) | Kyutai | Turns Maya's codes into sound | [CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/) |
| [Svara v1](https://huggingface.co/kenpath/svara-tts-v1) ([8-bit Mac version](https://huggingface.co/mlx-community/svara-tts-v1-8bit)) | Kenpath Technologies; converted by mlx-community | Mood engine | Apache-2.0 |
| [Orpheus](https://huggingface.co/canopylabs/3b-hi-ft-research_release) and [Llama 3.2](https://huggingface.co/meta-llama/Llama-3.2-3B-Instruct) | Canopy Labs; Meta | The models Svara was built from | Apache-2.0; [Llama 3.2 licence](https://huggingface.co/meta-llama/Llama-3.2-3B-Instruct/blob/main/LICENSE.txt) |
| [SNAC codec](https://github.com/hubertsiuzdak/snac) | Hubert Siuzdak | Turns Svara's codes into sound | MIT |
| [Piper voices](https://huggingface.co/rhasspy/piper-voices/tree/main/ml/ml_IN) Meera and Arjun | Rhasspy and contributors, from the [Indic TTS Malayalam recordings](https://www.kaggle.com/code/mpwolke/indic-tts-malayalam-speech-corpus) | Fast engine | Collection: MIT. Recordings: see their page |
| Piper voices Jahnavi and Charvi | This project, trained on speech made with Maya 2, starting from Meera. Sentences from [OpenSLR 63](https://openslr.org/63/) | Fast engine | Maya 2: Apache-2.0. Sentences: CC-BY-SA-4.0. Meera: see above |

### Software

| What | Used for | Licence |
|---|---|---|
| [MLX](https://github.com/ml-explore/mlx) (Apple) and [mlx-audio](https://github.com/Blaizzy/mlx-audio) | Running Maya 2 and Svara on the Mac's graphics chip. Its [number-reading rules](app/engines/maya_numbers) are included here for every engine | MIT |
| [Piper](https://github.com/OHF-Voice/piper1-gpl) (Open Home Foundation), with [eSpeak NG](https://github.com/espeak-ng/espeak-ng) | Running the Piper voices; letters to speech sounds | GPL-3.0 |
| [ONNX Runtime](https://github.com/microsoft/onnxruntime) (Microsoft) | Running Piper's neural network | MIT |
| [Tokenizers](https://github.com/huggingface/tokenizers) and [huggingface_hub](https://github.com/huggingface/huggingface_hub) | Preparing text for Svara; finding and checking the model files | Apache-2.0 |
| [FFmpeg](https://ffmpeg.org) | Speed, pitch, tone, MP3 and M4A. Installed separately | [LGPL or GPL](https://ffmpeg.org/legal.html) |
| [NumPy](https://numpy.org), [SoundFile](https://github.com/bastibe/python-soundfile) and [libsndfile](https://github.com/libsndfile/libsndfile) | Checking and joining audio | BSD-3-Clause; libsndfile LGPL-2.1 |
| [FastAPI](https://github.com/fastapi/fastapi) and [Uvicorn](https://github.com/Kludex/uvicorn) | The local web server | MIT; BSD-3-Clause |
| [uv](https://github.com/astral-sh/uv) | Installing exact versions of everything | Apache-2.0 or MIT |
| [pytest](https://github.com/pytest-dev/pytest), [Ruff](https://github.com/astral-sh/ruff), [mypy](https://github.com/python/mypy) | Testing and checking the code | MIT |

[uv.lock](uv.lock) lists every package with its exact version. The voices were compared with the
[IndicConformer Malayalam](https://huggingface.co/OpenVoiceOS/ai4bharat-indicconformer-ml-onnx) speech
recogniser, originally by AI4Bharat; the app itself does not use it.

### Licence

Kelkkam's own code is free software under the [GNU General Public License v3.0](LICENSE). The voices, models
and libraries above keep their own licences. Do not use the voices to imitate a real person.
