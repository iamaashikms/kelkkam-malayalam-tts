# Project status

Version 1.3.0, 26 December 2026. It has three engines, sound settings and a named list of generated audio; see [TASKS.md](TASKS.md).

| Check | Result |
|---|---|
| Automated tests | Passing (`./scripts/check.sh --model`) |
| Long text (2,000 characters, 16 parts) | All parts present and in order; 5.2% characters differ in transcription |
| Very long text (68 parts) | 11 min 22 s of audio in 7 min 18 s, after a forced crash at part 3; it continued from there. All parts in order; 2.4% characters differ in transcription |
| Clean installation | Works from a fresh clone. The model files were copied, and setup repaired two that were removed on purpose |
| Offline | Converted with all network access blocked by macOS |
| Memory | 3.7 GB for the app during a long conversion, constant |
| Speed (M4 Pro) | Maya 2: 1.57x real time in Low Power Mode. Svara: 0.74x. Piper: about 54x |
| Engines | Each converts real text with network connections forbidden |
| Noise between parts | 40 short Maya pieces, five voices: 29 ended with a noise before the fix, none after |
| List, delete, refresh | Tested in the browser, also refreshing during a conversion: files deleted, memory freed |
| Sound settings | Length, pitch and bass/treble measured; speech stays understandable; checked in the browser |

## Not verified

- How smooth the spectrum looks at full speed: the test browser drew about one frame a second
- Safari and Firefox (tested in a Chromium browser)
- How natural Svara's moods and the Piper voices sound to a Malayalam speaker
- Long conversions (over a minute) with Svara, and Svara on a 16 GB Mac
- Setup on a new Mac by following the README from the start; Svara through `./scripts/setup.sh svara` was
  only checked with the files already present
- How natural each of the ten Maya voices sounds: the owner listened to samples and approved them on
  2026-12-26, but did not score the voices one by one
- Real conversions longer than 11 minutes of audio
- Macs other than the M4 Pro
- Voice quality of the full-size model compared with the 8-bit one

## Known limits

- Stop takes effect after the part being read, up to about 15 seconds
- Uncommon abbreviations and codes may be read letter by letter or wrongly
- Malayalam typed in English letters (Manglish) is read as English
