# Choosing the voice engine

Researched and measured on 26 December 2026, on a MacBook Pro M4 Pro with 24 GB.

**Choice: Maya 2 Native (8-bit), run by mlx-audio.** It is the only option found that combines native
Malayalam voices, mixed Malayalam and English, a permissive licence, a download without an account,
and maintained support for the Mac's graphics chip.

## Candidates

| Engine | Malayalam | Size | On a Mac | Licence | Verdict |
|---|---|---|---|---|---|
| **[Maya 2 Native](https://huggingface.co/maya-research/maya2-native)** (Oct 2026) | 10 native voices; English words; number rules | 3.3 GB (8-bit) + 0.4 GB codec | [mlx-audio](https://github.com/Blaizzy/mlx-audio), GPU | Apache-2.0; codec CC-BY-4.0 | **Chosen** |
| [Mozhi-TTS](https://huggingface.co/nuhmanpk/mozhi-tts-v1) (updated Dec 2026) | Malayalam only, 10 voices, also Malayalam in English letters | 0.3 GB | Its author reports 4.8x real time on a CPU | CC-BY-SA-4.0 | Best alternative. Needs a Hugging Face account and accepted terms, so it was not tested |
| [IndicF5](https://huggingface.co/ai4bharat/IndicF5) | Yes | 1.4 GB | Community MLX port | MIT | Needs an account, and a recording of a voice to imitate |
| [Indic Parler-TTS](https://huggingface.co/ai4bharat/indic-parler-tts) | Yes, 3 suggested voices | 3.8 GB | No documented Mac support | Apache-2.0 | Needs an account; older |
| [Svara v1](https://huggingface.co/kenpath/svara-tts-v1) (Oct 2025) | 2 voices | 3.5 GB (8-bit) | mlx-audio, GPU | Apache-2.0 | No published accuracy; fewer voices. Not tested here |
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
| *MMS baseline* | *3.2%* | | | |

With eight sentences each, small differences between voices mean little.

| Speed and memory | |
|---|---|
| Speed | 1.57x faster than real time, on battery in Low Power Mode |
| Speed while the Mac was busy with other work | 0.92x |
| Model memory, peak | 3.9 GB; it did not grow during a long conversion |
| Load time | 5 to 11 s, once per start |

## What these numbers do not show

They measure whether the right words are spoken, not how natural or pleasant the voice sounds. The
recogniser cannot judge that. The owner approved the samples by ear on 2026-12-26, without scoring
each voice. If you prefer another engine by ear, it can be added behind the `TTSEngine` interface.

## Why the 8-bit version

It needs two thirds of the memory of the full version. Another Mac port measured no difference in
error rate between the two beyond chance (English and Hindi). We did not compare them for Malayalam.
