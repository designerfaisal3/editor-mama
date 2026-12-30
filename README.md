# Editor Mama (এডিটর মামা)

<p align="center"><img src="docs/preview.jpg" width="820" alt="Editor Mama: raw clip in, Bangla reel out"></p>

A free, open-source skill for Claude and Google Antigravity that edits raw phone videos into finished Bangla reels: clean cuts, animated Bangla captions, big text behind the speaker, graphics, sound effects and music.

মোবাইলে তোলা কাঁচা ভিডিও দিন, বাংলায় বলুন কী চান, রেডি রিল নিন।

Made by [Foyzul Islam](https://foyzulislam.me). Download the ready pack: **https://foyzulislam.me/shop/editor-mama.html**

## What you need

- A paid Claude plan (best). Without one you can try Google Antigravity with a free Google account, or a chat on Claude's Free plan for short clips (files up to 30 MB). Support for both is new
- A Mac or Windows computer with 8 GB RAM and about 3 GB free. It also runs on Linux
- Python 3.9 or newer
- Internet for the first setup, which downloads the speech and person models (about 120 MB)

**Works on:** Mac and Linux, with a paid Claude plan. Support for Windows, Google Antigravity and Claude's Free plan is new. Something not working? Email hey@foyzulislam.me

## Install

1. Download `Editor-Mama-Pack.zip` from the page above and unzip it.
2. Open the folder in the **Code** tab of the Claude Desktop app, or in Antigravity, and write: `Run install.py and install Editor Mama`.
3. When it says **ready**, start a new session, give it a video and write: `মামা, এই ভিডিওটা এডিট করে দেন`.

In the Claude app or on claude.ai, upload `editor-mama.zip` (it is inside the pack) as a skill, and keep code execution and network access on in Settings > Capabilities.

A step-by-step guide in Bangla is inside the pack.

## What is here

| Path | What it is |
|---|---|
| `src/` | The skill. This folder becomes `editor-mama.zip`. Start with `src/SKILL.md` |
| `src/scripts/` | Python: speech to text, cutting, person masks, rendering, sound |
| `src/engine/` | The page that draws captions and graphics, frame by frame |
| `src/kinds/` | Nine kinds of video (talk, teaching, SaaS, podcast, entertainment, sales, story, news, religious), each with its own look |
| `src/references/` | Every option and style rule, written for Claude to read |
| `guide/guide.html` | Source of the Bangla guide |
| `src/NOTICE.md`, `src/BRAND.md` | The licence in plain words, and the rules for the name |
| `install.py` | Installs or updates the skill for Claude Code and Antigravity |
| `build.py` | Makes the download pack |
| `tests/` | Checks for `wall.py` on drawn frames: `python3 tests/test_wall.py` |

## Build the pack yourself

```bash
pip install playwright && python3 -m playwright install chromium
python3 build.py
```

It writes `dist/Editor-Mama-Pack.zip`.

## Licence

Copyright (C) 2026 Foyzul Islam. [AGPL-3.0](LICENSE), with a few extra terms in [src/NOTICE.md](src/NOTICE.md).

- Use it for anything, paid work too. **The videos you make are yours.**
- If you give or sell a copy or a changed version, or run it for others online, share the full source code under this same licence and keep the notices.
- The name Editor Mama / এডিটর মামা and its logo are not part of the licence: give your version its own name. See [src/BRAND.md](src/BRAND.md).

Versions up to 0.10.4 were MIT, and those copies stay MIT. Fonts, icons and models made by others keep their own licences: see [src/THIRD-PARTY.md](src/THIRD-PARTY.md).

Editor Mama is an independent project. It is not made, checked or endorsed by Anthropic.

## Changes

- **0.11.3** (30 Dec 2026): `wall.py` no longer crashes on a Mac, and says how a worker stopped when one does. The head keeps a clean outline: no notches or glow on a pale cap in front of a pale wall, no edge of a chair beside the head. `--undo` brings the first masks back too, so a second run gives the same picture as the first
- **0.11.2** (30 Dec 2026): now under the AGPL-3.0 licence instead of MIT. The speaker stays on screen until the end card has covered them (there was a short empty moment), title lines no longer wait half finished
- **0.11.1**: warns when words that are spoken are missing from the captions, the end card's main word stands out, no more two-row captions
- **0.11.0**: finds the highlights: strong lines get a moment of their own and only the words that matter are coloured. Nine kinds of video, each with its own look, guessed by itself. Three commands instead of twelve. Only the parts of a clip that are used are prepared, in the background, so a long 4K phone recording is ready in minutes; a correction takes seconds. New scenes: quote, burst, two people, step, headline, notifications, app screen, prompt box, price. Works with Google Antigravity, and in a chat on Claude's Free plan. Colours of iPhone HDR clips are more exact
- **0.10.4** (26 Dec 2026): free and open source under the MIT licence. `wall.py` turns a pale room dark behind the speaker, `look.shade` keeps captions readable on light clothes, words rising behind the head are no longer clipped
- **0.10.3** (26 Dec 2026): the dots of র ড় য় stay clear of the hair
- **0.10.2** (25 Dec 2026): steadier head size, balanced caption lines, `my-words.txt`, own FFmpeg download, `install.py`
- **0.10.1** (25 Dec 2026): installs on the newest Python (3.15), on a Mac without Python's security certificates, and on Windows consoles that can't print Bangla
- **0.10.0** (25 Dec 2026): cuts slips by itself ("ধুর! আবার বলি"), `blooper` card with the "কাট!" stamp, `headroom.py`, taller speaker card for close-up faces
- **0.9.0** (25 Dec 2026): first full version under the name Editor Mama
