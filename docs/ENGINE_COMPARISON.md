# Malayalam TTS engines compared

Which open Malayalam text-to-speech models exist, how well they work on a Mac, and which ones
[Kelkkam](../README.md) uses.

Researched and measured on 26 December 2026, on a MacBook Pro M4 Pro with 24 GB.

**Most natural: Maya 2 Native (8-bit), run by mlx-audio.** It is the only option found that combines native
Malayalam voices, mixed Malayalam and English, a permissive licence, a download without an account,
and maintained support for the Mac's graphics chip.

**Also offered since version 1.1:** Svara, because it can act a mood, and Piper, because it is over 30
times faster and very small. Since version 2.3 Piper is selected when the app opens; it is also the engine
that runs on every system.

## Candidates

| Engine | Malayalam | Size | On a Mac | Licence | Verdict |
|---|---|---|---|---|---|
| **[Maya 2 Native](https://huggingface.co/maya-research/maya2-native)** (Oct 2026) | 10 native voices; English words; number rules | 3.3 GB (8-bit) + 0.4 GB codec | [mlx-audio](https://github.com/Blaizzy/mlx-audio), GPU | Apache-2.0; codec CC-BY-4.0 | **Included, default** |
| [Mozhi-TTS](https://huggingface.co/nuhmanpk/mozhi-tts-v1) (updated Dec 2026) | Malayalam only, 10 voices, also Malayalam in English letters | 0.3 GB | Its author reports 4.8x real time on a CPU | CC-BY-SA-4.0 | Best alternative. Needs a Hugging Face account and accepted terms, so it was not tested |
| [IndicF5](https://huggingface.co/ai4bharat/IndicF5) | Yes | 1.4 GB | Community MLX port | MIT | Needs an account, and a recording of a voice to imitate |
| [Indic Parler-TTS](https://huggingface.co/ai4bharat/indic-parler-tts) | Yes, 3 suggested voices | 3.8 GB | No documented Mac support | Apache-2.0 | Needs an account; older |
| [Svara v1](https://huggingface.co/kenpath/svara-tts-v1) (Oct 2025) | 2 voices | 3.5 GB (8-bit) | mlx-audio, GPU | Apache-2.0 | **Included** for its moods |
| [Piper](https://huggingface.co/rhasspy/piper-voices/tree/main/ml/ml_IN) Meera and Arjun | 2 voices; English words | 0.06 GB each | CPU | Software GPL-3.0; recordings: terms not confirmed | **Included** for its speed |
| Piper "google" | 38 crowd-recorded voices | 0.08 GB | CPU | CC-BY-SA-4.0 | 10 to 21% of characters wrong. Six women were included in versions 1.5 and 1.6, then removed at the owner's request |
| [OmniVoice](https://huggingface.co/k2-fsa/OmniVoice) (2026) | Yes; can whisper | 1.6 GB | mlx-audio, GPU | Weights CC-BY-NC | Left out: non-commercial |
| [Indic-Speak](https://huggingface.co/iniquitous/indic-speak-mlx-bf16) | 2 voices | 7.6 GB | Community MLX port | Restricted use | Licence and size |
| [Indic-Mio](https://huggingface.co/SPRINGLab/Indic-Mio) | Yes | 1.2 GB | Written for NVIDIA | Apache-2.0 | No Mac support |
| [MMS Malayalam](https://huggingface.co/facebook/mms-tts-mal) (2023) | 1 voice; no digits or English letters | 0.15 GB | CPU | CC-BY-NC-4.0 | Tested as a baseline. Non-commercial, dated sound |

Maya's own release tests report 3.8 to 4.2% character error for Malayalam. Its Hindi speech ranks
second among real-time engines in the VoiceArena listening test; there is no such test for Malayalam.

## Our measurements

Eight Malayalam sentences for each voice, transcribed by an independent recogniser
([IndicConformer Malayalam](https://huggingface.co/OpenVoiceOS/ai4bharat-indicconformer-ml-onnx)).
Lower is better, and the recogniser's own mistakes are included.

| Voice | Characters wrong | | Voice | Characters wrong |
|---|---|---|---|---|
| Jahnavi | 1.6% | | Malini | 3.6% |
| Anirban | 2.7% | | Nakul | 3.6% |
| Vasant | 2.5% | | Vaidehi | 4.3% |
| Charvi | 2.8% | | Ahana | 4.6% |
| Siddhant | 3.4% | | Satvik | 5.0% |
| Svara, woman | 2.8% | | Svara, man | 4.8% |
| Piper, Meera | 2.1% | | Piper, Arjun | 3.2% |
| Piper, Lakshmi (13) * | 9.9% | | Piper, Nandini (11) * | 11.0% |
| Piper, Revathi (5) * | 10.6% | | Piper, Parvathy (16) * | 11.4% |
| Piper, Anjali (10) * | 11.0% | | Piper, Bhavani (19) * | 11.4% |
| *MMS baseline* | *3.2%* | | | |

\* Speaker number in the "google" model; four sentences only. They are the clearest women of its 21.

With eight sentences each, small differences between voices mean little.

**Piper's Jahnavi, 27 December 2026.** 32 sentences, 24 of them not used in her training: Piper's Jahnavi 6.3%,
Maya's Jahnavi 8.5%, Piper's Meera 3.5%. Compare these only with each other. The newly installed recogniser
missed the first word of clips that start at once; it gave Maya of versions 1.0, 1.3 and 1.5 alike 10 to 12%
on the eight sentences above, where the table says 1.6%.

| Speed and memory of Maya 2 | |
|---|---|
| Speed until version 1.3 | 1.57x real time on battery in Low Power Mode, 1.94x plugged in |
| Speed since version 1.4, plugged in | 9.4x (166 s of speech), 8.0 to 8.4x (105 s), 5.0x (43 s), 2.0x (one part) |
| Speed while the Mac was busy with other work, version 1.0 | 0.92x |
| Model memory, peak | 4.8 GB (3.9 GB until version 1.3); it did not grow during a long conversion |
| Load time | 5 to 11 s, once per start |

Svara makes speech at 0.74x real time (slower than it plays) with a 5.2 GB peak.

### Svara's prompt and moods

Svara's own inference repository and the original Orpheus use different prompt layouts and sampling.
With the first, phrases were repeated and 9 to 19% of characters were wrong. With the second, 3 to 5%.
We changed layout and sampling together, so we do not know which one matters.

Two sentences for each mood and voice gave 2 to 9% wrong characters. The moods differ measurably from the
normal voice: angry and happy are higher (by 2 to 3 semitones), sad is lower. The tags `formal`, `chat`
and `clear` brought no benefit and are not offered.

### Sound settings

Eight sentences by Meera (2.1% unchanged): 0.7x speed 2.8%, 1.5x 5.2%, pitch -4 7.1%, pitch +4 2.7%, warmest
2.3%, brightest 2.0%. Adjusting an hour of audio took 3.4 seconds.

## What these numbers do not show

They measure whether the right words are spoken, not how natural or pleasant the voice sounds. The
recogniser cannot judge that. The owner approved Maya samples by ear on 2026-12-26, without scoring
each voice. Piper's Jahnavi was approved by ear on 2026-12-27, Charvi on 2026-12-29. Charvi has not been
measured with the recogniser. Svara and the other Piper voices have not been judged by ear. If you prefer another engine by ear, it can be added behind the `TTSEngine` interface.

## Why the 8-bit version

It needs two thirds of the memory of the full version. Another Mac port measured no difference in
error rate between the two beyond chance (English and Hindi). We did not compare them for Malayalam.
