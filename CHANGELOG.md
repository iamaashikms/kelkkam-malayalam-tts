# Changelog

## 2.3.0 - 2026-12-29

- Piper is now the engine selected when the app opens, also on Macs. Maya 2, the most natural, is one choice
  away. The page still remembers the engine you chose last

## 2.2.0 - 2026-12-29

- Charvi for Piper: a copy of the Maya 2 voice, on Mac, Windows and Linux. New installations get her by
  themselves. To add her to an existing one, run `./scripts/setup.sh`, or `start.bat --setup` on Windows

## 2.1.0 - 2026-12-27

- Kelkkam runs on Windows 10 and 11 and on Linux, with Piper's three voices. Maya 2 and Svara still need a
  Mac with an Apple chip
- Windows: double-click `start.bat`. The first start installs everything
- Python 3.14 also works on Windows and Linux
- Every change is now tested on a Mac, Windows and Linux; on the last two by installing the app like a new user

## 2.0.0 - 2026-12-27

First version prepared for the public.

- New name: Kelkkam (കേൾക്കാം). New address: `kelkkam-malayalam-tts`
- Free software under the GNU General Public License v3.0
- Setup also downloads Jahnavi for Piper
- A stopped voice download continues where it was. Before, the largest file started again. Setup checks every
  voice file by its hash and replaces damaged ones
- Installing takes three lines: the first start runs the setup by itself
- New API guide and user guide. The project documents are now in `docs`

## 1.7.0 - 2026-12-27

- Piper keeps only its clear voices: Meera, Arjun and Jahnavi. Revathi, Bhavani, Lakshmi, Parvathy, Anjali
  and Nandini are removed, and setup downloads 77 MB less

## 1.6.0 - 2026-12-27

- Jahnavi for Piper: a copy of the Maya 2 voice, trained on speech made with Maya. She appears in the list
  when her files are in `models/piper-trained`; the setup does not download them yet

## 1.5.1 - 2026-12-26

- `./start.sh` starts the app from VS Code or any terminal; Control-C stops it

## 1.5.0 - 2026-12-26

- Six more women for Piper: Revathi, Bhavani, Lakshmi, Parvathy, Anjali and Nandini. They are less clear
  than Meera. Run `./scripts/setup.sh` after updating: they need another 77 MB

## 1.4.0 - 2026-12-26

- Maya 2 is 4 to 5 times faster for texts longer than about a minute of speech: it reads up to 12 parts
  at once. The voice model and its settings are unchanged. A text of a single part takes as long as before
- The time left no longer counts parts that were kept from an earlier, stopped conversion

## 1.3.0 - 2026-12-26

- Name box: the audio file, the list and the downloads use the name you give. Without one, the name is the
  first two words of the text and the voice, joined with underscores

## 1.2.0 - 2026-12-26

- Fixed: a short noise between parts. Maya began a new sound after the end of many parts; it is now
  removed, and all parts fade smoothly into the pauses
- List of generated audio, kept in `data/generated`, with play and delete buttons
- Spectrum that moves with the voice
- Word count for the text, and the time each conversion took
- Refreshing the page deletes all generated audio and frees the memory. Finished audio is no longer
  deleted after 7 days

## 1.1.0 - 2026-12-26

- Choose between three engines: Maya 2, Svara (with moods) and Piper (very fast)
- Speed, pitch and tone controls that work before and after converting
- `./scripts/setup.sh svara` adds the optional Svara engine
- README rewritten for people who are new to this: setup, how it works, credits and licences

## 1.0.0 - 2026-12-26

First release.

- Malayalam speech with ten voices, using Maya 2 Native on the Mac's graphics chip
- Reads numbers, dates, times, money, units, fractions and English words, with Malayalam case endings
- Splits text of up to 500,000 characters and joins the speech into one file
- Checks every part and repeats failed ones; continues after an interruption
- Web page with progress, time left, player, and WAV, MP3 and M4A downloads
- Works without the internet after setup
