# User guide

For installing, see the [README](../README.md#install).

## Use it

1. Open the `kelkkam-malayalam-tts` folder and double-click **Start Malayalam TTS.command**
   (on Windows **start.bat**, on Linux run `./start.sh`). A Terminal window opens, then the app appears in your browser.
2. Paste your text and choose an engine and a voice. Piper, the fastest, is selected at first; the page
   remembers your choice.
3. Press **Convert to Speech**. The first time takes a few seconds longer, while the voice loads.
4. Listen, adjust the sound if you like, then download the MP3, WAV or M4A.

To stop the app, close the Terminal window.

### Start it from VS Code or a terminal

In VS Code, choose **File > Open Folder** and open `kelkkam-malayalam-tts`. Then choose **Terminal > New Terminal**
and run:

```bash
./start.sh
```

On Windows, write `.\start.bat` instead of `./start.sh`, here and below.

The app opens in your browser. If the terminal is in another folder, go to the app's folder first, for
example with `cd ~/kelkkam-malayalam-tts`.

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

## If something goes wrong

| Problem | What to do |
|---|---|
| `command not found: brew` | Finish installing Homebrew: run the lines Homebrew showed under "Next steps", then open a new Terminal window |
| "On a Mac, this app needs an Apple chip" | The app does not run on Intel Macs |
| Maya 2 and Svara are not in the list | They need a Mac with an Apple chip. Windows and Linux have Piper |
| Windows: "Python is missing" | Run `winget install Python.Python.3.12`, then open `start.bat` again |
| Windows: "Windows protected your PC" | Choose **More info > Run anyway**. Windows shows this for files without a paid signature |
| Linux: "Part of Python is missing" | Run `sudo apt install python3-venv`, then `./start.sh` again |
| "No voice engine is installed yet" | Run the setup: `./scripts/setup.sh` in the app's folder, on Windows `.\start.bat --setup` |
| An engine says "(not installed)" | Run the setup for Piper, or `./scripts/setup.sh svara` for Svara, then restart the app |
| "could not be loaded" | Close other large apps. If it keeps failing, run the setup again to repair the files |
| Only WAV, and the sound controls are grey | Install FFmpeg, then restart the app. Mac: `brew install ffmpeg`. Windows: `winget install Gyan.FFmpeg`. Linux: `sudo apt install ffmpeg` |
| "Port 4740 is used by another app" | Start with [another port](#settings) |
| macOS refuses to open the `.command` file | Open System Settings > Privacy & Security, scroll down and click **Open Anyway** |
| "This part could not be read aloud correctly" | Check that part for unusual symbols, then press Convert again; finished parts are reused |
| Conversion is slow | Connect the charger, turn off Low Power Mode, or use Piper |


## Settings

Set these in front of the start command, for example `MTTS_PORT=4750 ./start.sh`. In PowerShell:
`$env:MTTS_PORT=4750; .\start.bat`.

| Setting | Normal value | Meaning |
|---|---|---|
| `MTTS_PORT` | 4740 | Port of the page and the API |
| `MTTS_MODELS_DIR` | `models` in the app's folder | Where the voices are |
| `MTTS_DATA_DIR` | `data` in the app's folder | Where generated audio is kept |
| `MTTS_MAX_TEXT_CHARS` | 500000 | Longest text |
| `MTTS_MAX_CHUNK_CHARS` | 220 | Longest part read in one go |
| `MTTS_KEEP_DAYS` | 7 | How long parts of stopped conversions are kept |
