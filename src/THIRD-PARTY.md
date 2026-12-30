# Parts made by others

Editor Mama itself is under the AGPL-3.0 licence (`LICENSE`, `NOTICE.md`). The parts below keep their own licences.

## Inside this package
| part | by | licence |
|---|---|---|
| Anek Bangla | The Anek Project Authors | SIL OFL 1.1, `fonts/LICENSE-anek-bangla.txt` |
| Hind Siliguri | Indian Type Foundry | SIL OFL 1.1, `fonts/LICENSE-hind-siliguri.txt` |
| Noto Serif Bengali | The Noto Project Authors | SIL OFL 1.1, `fonts/LICENSE-noto-serif-bengali.txt` |
| Lucide icons | Lucide Icons and Contributors | ISC, `engine/LICENSE-lucide-icons.txt` |

## Downloaded on first use, from their official places
| part | by | licence |
|---|---|---|
| Bangla speech model (Zipformer) | Alpha Cephei; packaged by k2-fsa / sherpa-onnx | Apache-2.0 |
| PP-HumanSeg, person model | PaddlePaddle Authors; packaged by OpenCV Zoo | Apache-2.0 |
| YuNet, face finder | Shiqi Yu; packaged by OpenCV Zoo | MIT |
| MODNet, fine-edge model | Zhanghan Ke and others; ONNX file by yakhyo/modnet | Apache-2.0 |
| Whisper turbo, only with `--second` | OpenAI; packaged by k2-fsa / sherpa-onnx | MIT |

## Installed on the user's computer, not included
NumPy and SciPy (BSD-3-Clause), OpenCV (Apache-2.0), ONNX Runtime (MIT), sherpa-onnx (Apache-2.0), Playwright (Apache-2.0), certifi (MPL-2.0), on a very new Python also uv (MIT or Apache-2.0) and Python itself (PSF licence), and FFmpeg (LGPL or GPL, depending on the build), which
is run as a separate program. If the computer has no FFmpeg, setup fetches a ready-made build (GPL-3.0) from github.com/eugeneware/ffmpeg-static into `~/.editor-mama/bin`.

Everything else, including the sounds, the music maker, the colour table, the transitions and the graphics, was made for Editor Mama.
