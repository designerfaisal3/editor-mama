# Editor Mama (এডিটর মামা)

<p align="center"><img src="docs/preview.jpg" width="820" alt="Editor Mama: raw clip in, Bangla reel out"></p>

A free, open-source skill for Claude that edits raw phone videos into finished Bangla reels: clean cuts, animated Bangla captions, big text behind the speaker, graphics, sound effects and music.

মোবাইলে তোলা কাঁচা ভিডিও দিন, বাংলায় বলুন কী চান, রেডি রিল নিন।

Made by [Foyzul Islam](https://foyzulislam.me). Download the ready pack: **https://foyzulislam.me/shop/editor-mama.html**

## What you need

- A paid Claude plan
- A Mac or Windows computer with 8 GB RAM and about 3 GB free. It also runs on Linux
- Python 3.9 or newer
- Internet for the first setup, which downloads the speech and person models (about 120 MB)

## Install

1. Get the files. Either download `Editor-Mama-Pack.zip` from [the website](https://foyzulislam.me/shop/editor-mama.html) and unzip it, or get this repository:
   ```bash
   git clone https://github.com/designerfaisal3/editor-mama-skill.git
   ```
2. Open the folder in the **Code** tab of the Claude Desktop app and write: `Run install.py and install Editor Mama`.
3. When it says **ready**, start a new session, give it a video and write: `মামা, এই ভিডিওটা এডিট করে দেন`.

In the Claude app or on claude.ai, upload `editor-mama.zip` (it is inside the pack from the website) as a skill, and allow `github.com` and `githubusercontent.com` in Settings > Capabilities.

A step-by-step guide in Bangla is inside the pack. Its source is `guide/guide.html`.

## What is here

| Path | What it is |
|---|---|
| `src/` | The skill. This folder becomes `editor-mama.zip`. Start with `src/SKILL.md` |
| `src/scripts/` | Python: speech to text, cutting, person masks, rendering, sound |
| `src/engine/` | The page that draws captions and graphics, frame by frame |
| `src/references/` | Every option and style rule, written for Claude to read |
| `guide/guide.html` | Source of the Bangla guide |
| `install.py` | Installs or updates the skill for Claude Code |
| `build.py` | Makes the download pack |

## Build the pack yourself

```bash
pip install playwright && python3 -m playwright install chromium
python3 build.py
```

It writes `dist/Editor-Mama-Pack.zip`.

## Tested on

Mac (Apple silicon) and Linux. It is written for Windows too, but has not been tested on a real Windows computer yet. If you try it there, please email what happens.

## Licence

[MIT](LICENSE). Use it, change it, share it, sell the videos you make with it. Fonts, icons and models made by others keep their own licences: see [src/THIRD-PARTY.md](src/THIRD-PARTY.md).

Editor Mama is an independent project. It is not made, checked or endorsed by Anthropic.

## Changes

- **0.10.4** (26 Dec 2026): free and open source under the MIT licence. `wall.py` turns a pale room dark behind the speaker, `look.shade` keeps captions readable on light clothes, words rising behind the head are no longer clipped
- **0.10.3** (26 Dec 2026): the dots of র ড় য় stay clear of the hair
- **0.10.2** (25 Dec 2026): steadier head size, balanced caption lines, `my-words.txt`, own FFmpeg download, `install.py`
- **0.10.1** (25 Dec 2026): installs on the newest Python (3.15), on a Mac without Python's security certificates, and on Windows consoles that can't print Bangla
- **0.10.0** (25 Dec 2026): cuts slips by itself ("ধুর! আবার বলি"), `blooper` card with the "কাট!" stamp, `headroom.py`, taller speaker card for close-up faces
- **0.9.0** (25 Dec 2026): first full version under the name Editor Mama
