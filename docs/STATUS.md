# Project status

Version 2.3.0, 29 December 2026. It has three engines, sound settings and a named list of generated audio; see the [roadmap](ROADMAP.md).

| Check | Result |
|---|---|
| Automated tests | Passing (`./scripts/check.sh --model`) |
| Long text (2,000 characters, 16 parts) | All parts present and in order; 5.2% characters differ in transcription |
| Very long text (68 parts) | 11 min 22 s of audio in 7 min 18 s, after a forced crash at part 3; it continued from there. All parts in order; 2.4% characters differ in transcription |
| Clean installation | Works from a fresh clone. The model files were copied, and setup repaired two that were removed on purpose |
| Windows and Linux | GitHub's machines (Windows Server 2025, Ubuntu 24.04) install the app with `start.bat` or `start.sh`, make speech with Piper, change its sound and delete it. Length and rhythm match the Mac's audio |
| Offline | Converted with all network access blocked by macOS |
| Memory | 3.7 GB for the app during a long conversion, constant |
| Speed (M4 Pro) | Maya 2: 8 to 9x real time for 100 s of speech or more, 5x for 43 s, 2x for a single part (plugged in). Svara: 0.74x. Piper: about 54x |
| Engines | Each converts real text with network connections forbidden |
| Reading 12 parts at once | Predicts the same sounds as one at a time, within rounding (1.6% against 1.8% for rounding alone); 39 joins without noise; not transcribed again |
| Noise between parts | 40 short Maya pieces, five voices: 29 ended with a noise before the fix, none after |
| Jahnavi for Piper | 62 s story in 0.8 s; the words a recogniser first missed were all found with other cuts. 6.3% of letters differed on 32 sentences, Maya's own Jahnavi 8.5%, Meera 3.5% |
| Charvi for Piper | 40 sentences not used in her training: all valid, 15.8 letters a second and 210 Hz (Jahnavi 16.2 and 201 Hz), 68x real time |
| List, delete, refresh | Tested in the browser, also refreshing during a conversion: files deleted, memory freed |
| Sound settings | Length, pitch and bass/treble measured; speech stays understandable; checked in the browser |

## Not verified

- How smooth the spectrum looks at full speed: the test browser drew about one frame a second
- Safari and Firefox (tested in a Chromium browser)
- How natural Svara's moods and the Piper voices sound to a Malayalam speaker
- Long conversions (over a minute) with Svara, and Svara on a 16 GB Mac
- Windows 10 and 11 on a home computer, the `winget` line, double-clicking `start.bat`, and Linux systems
  other than Ubuntu: only GitHub's machines were used, without a person listening
- How many letters of Piper's Charvi a speech recogniser gets wrong
- Setup on a new Mac by following the README from the start; Svara through `./scripts/setup.sh svara` was
  only checked with the files already present
- How natural each of the ten Maya voices sounds: the owner listened to samples and approved them on
  2026-12-26, but did not score the voices one by one
- Real conversions longer than 11 minutes of audio
- Macs other than the M4 Pro
- Voice quality of the full-size model compared with the 8-bit one

## Known limits

- Stop takes effect when the next part is finished, up to about 15 seconds. Maya's other unfinished parts
  are read again when the conversion continues
- Uncommon abbreviations and codes may be read letter by letter or wrongly
- Malayalam typed in English letters (Manglish) is read as English
