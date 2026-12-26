# Project status

Version 1.0.0, 26 December 2026. All five phases are done; see [TASKS.md](TASKS.md).

| Check | Result |
|---|---|
| Automated tests | Passing (`./scripts/check.sh --model`) |
| Long text (2,000 characters, 16 parts) | All parts present and in order; 5.2% characters differ in transcription |
| Very long text (68 parts) | 11 min 22 s of audio in 7 min 18 s, after a forced crash at part 3; it continued from there. All parts in order; 2.4% characters differ in transcription |
| Clean installation | Works from a fresh clone. The model files were copied, and setup repaired two that were removed on purpose |
| Offline | Converted with all network access blocked by macOS |
| Memory | 3.7 GB for the app during a long conversion, constant |
| Speed | 1.57x real time on an M4 Pro in Low Power Mode |

## Not verified

- How natural each of the ten voices sounds: the owner listened to samples and approved them on
  2026-12-26, but did not score the voices one by one
- Real conversions longer than 11 minutes of audio
- Macs other than the M4 Pro
- Voice quality of the full-size model compared with the 8-bit one

## Known limits

- Stop takes effect after the part being read, up to about 15 seconds
- Uncommon abbreviations and codes may be read letter by letter or wrongly
- Malayalam typed in English letters (Manglish) is read as English
