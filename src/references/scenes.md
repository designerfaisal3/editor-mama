# Scenes, transitions, captions: every option

Contents: time · edit.json · scenes · card graphics · transitions · captions · zoom · sound · custom graphics

## Time
Anywhere a time is asked: seconds (`4.2`), a word (`"w17"` its start, `"w17e"` its end), a join (`"cut2"`), `"start"`, `"end"`, each with an optional
nudge (`"w17-0.1"`). Prefer words: they survive a new cut far better than seconds. Ids are printed by `cut.py apply`; after re-cutting, check them again.

## edit.json
```json
{"color": "#FF5A1F", "ratio": "9:16", "font": "anek", "tail": 1.6,
 "captions": {}, "scenes": [], "fx": [], "punch": [], "sfx": [], "music": {"file": "music.mp3", "db": -20, "start": 0}}
```
- `color`: the one main colour. Dark ground, light ground and readable text shades are worked out from it.
- `font`: `anek` (modern, default) · `serif` (Noto Serif Bengali, calm and literary) · `hind`.
- `tail`: seconds held after the last word, for an end card.
- `look`: `{"contrast": 1.05, "sat": 1.08, "bright": 0.02}`, small touches for a flat clip; `"grade"`: clean / cool / warm / loud / film, a whole colour mood; `"edge": 0.3` darkens the corners; `"shade": 0.35` darkens the lower part under the captions. `voice`: `{"denoise": 0-20}` (8).
- `kind`: which look (`kinds.md`). `strong`: [{"from": "w5", "to": "w12"}] the lines that carry the reel; the checker makes sure each gets a moment. `own`: your user's lasting taste.
- `face`: `[x, y, height]` to overrule the head finder.

## Scenes: `{"type", "at", "until", ...}`
In any text, `*stars*` around one or more words give them the main colour. `|` starts a new line. If the words on screen are the words the speaker says, each one
lands as it is spoken.

| type | looks like | options |
|---|---|---|
| `behind` | giant word standing behind the speaker, head overlapping | `text` 1-2 short words, `fill` white / main / ink, `echo` true (outlined repeats), `y`, `size` |
| `full` | full-screen type on a colour | `lines` [{t, size s/m/l/xl, c main/dim, at}], `ground` paper / ink / main, `icon`, `align`, `enter` wipe / slide / cut |
| `card` | the speaker shrinks into a rounded card, a graphic takes the top | `graphic` (below), `title`, `ground` |
| `stack` | key phrase set big over the speaker, replaces captions | `lines` or `text`, `align`, `y`, `scrim` 0-1 (how dark the shade under it is) |
| `broll` | a picture or clip fills the frame, the voice continues | `src`, `from`, `text`, `move` in / out / left / right, `captions` true |
| `pop` | icon sticker beside the head | `icon`, `label`, `side`, `fill` main / ink, `x`, `y`, `size` |
| `tag` | who is speaking | `name`, `role`, `scale` |
| `title` | a short line above the picture | `text`, `icon`, `fill` white / ink (ink on a plain ground), `y`, `size` |
| `end` | closing card | `text`, `handle`, `logo`, `ground` |
| `quote` | the speaker moves up into a card, one sentence stands below | `text` with `|` for rows, `name`, `size` |
| `burst` | the speaker as a sticker with a white edge on turning rays | `text` 1-2 words behind the head, `fill` main / ink |
| `duo` | two people from one wide clip, one above the other | `a`, `b` = [x, y, height of the head], `swap` |
| `step` | a numbered label at the top | `n`, `text`, `y` |
| `progress` | thin bar at the top | `marks` [times a new point begins] |
| `headline` | a news headline that stays | `kicker`, `text`, `y` |
| `notify` | messages that drop in from above | `items` [{icon, t, sub, at}] |
| `wave` | the voice as moving bars | `name`, `y` |

`behind`, `full`, `card`, `broll`, `end`, `quote`, `burst`, `duo` each own the frame: they can't overlap. The others sit on top.
`ground` can be `paper`, `ink`, `main`, `glow` (a dark room with light in the main colour) or `grid` (squared paper). Any scene takes `"sfx": false` and
`"captions": true/false`. A `full` that ends where a `card` starts hands its colour over by itself.

## Card graphics: `"graphic": ...`
`icon` {icon} · `list` {items: ["..." or {t, icon, at}]} · `number` {value, prefix, suffix, label} · `compare` {no, yes} · `flow` {items: [{icon, t, at}]} 2-4 steps ·
`bars` {items: [{t, v, main}], suffix} · `search` {text} · `prompt` {text, items: what comes out} an AI box · `device` {frame: browser / phone, src: a real screen recording, url} without `src` a plain sketch · `price` {was, now, note} · `chat` {items: [{t, me, at}]} · `media` {src, from} · `blooper` {cut, said, from, stamp}

`blooper` plays the slip that was cut, beside what was said, and stamps it "কাট!" at `cut` (a word id). With a slip marked in cuts.json it needs nothing else. Otherwise give `from` (`"r43"`, a word
number from cuts.json, or seconds in the raw clip) and `said` ["বাংলা ক্যা…", "ধুর!"]. Fun for a reel about making videos or an honest behind-the-scenes moment; don't show a slip the speaker would rather hide.

A face that fills the frame gets a taller speaker card by itself, so the caption stays off the mouth. `"tall": true/false` overrules it.

Give `at` a word id so each item lands when it is named. Icons are Lucide names (`zap`, `scissors`, `wallet`, `moon-star`, `book-open`): search with
`python3 -c "import json;print([k for k in json.load(open('engine/icons.json')) if 'book' in k])"`.

## Transitions: `"fx": [{"type", "at"}]`
| type | what | use |
|---|---|---|
| `puddle` | a drop lands, rings run out, the new shot is inside | one big turn in the reel |
| `whip` | blurred swipe (`dir` left / right) | moving to the next point |
| `leak` | warm light sweeps across | a softer turn, a memory, a result |
| `shake` | the frame takes a hit | on one heavy word, with `behind` |
| `flash` | quick white | a photo, never twice within half a second |

Each brings its own sound; `"sfx": false` to mute, `strength` 0-1.5, `len` to stretch.

## Captions
`key` [word numbers] are the words that matter. Every style shows them differently; without them all words look alike.
`style`: `mark` (a highlighter sweeps the key words, default) · `key` (key words bigger and in the colour) · `outline` (thick black edge, words jump in) · `line` (a whole line, lights up as spoken) · `bar` (on a dark
band) · `clean` (small and quiet) · `pop` (words jump in) · `pill` (a block glides over *every* word; it hides the key words, so only for very short reels) · `off`. Also `y` (0.70), `size`, `max_words` (3), `breaks` [word numbers that must start a new caption].

## Zoom
Every join gets a small change of size by itself, so a jump cut reads as a second camera. `"zoom": {"wide": 1.0, "tight": 1.12, "creep": 0.03}` tunes it.
`"punch": [{"at": "w9", "until": "w12e", "z": 1.18}]` pushes in on a word.

## Sound
Scenes and transitions place their own sounds. Extra ones: `"sfx": [{"at": "w20-0.1", "name": "riser", "db": -3}]`. `sfx_db` lifts or lowers all of them. Names and
what each is for: `sfx/sfx.json`. The mix comes out at -14 LUFS (`lufs` to change), voice on top, music ducking under it.

## Custom graphics
`reels/<slug>/custom.js` is loaded after the built-in ones:
```js
RE.graphic('battery', {
  build(box, s, area) { box._f = RE.el('div', {height: '200px', background: 'var(--main)'}, box); },   // area: w, h, bg, text, main
  draw(box, s, t) { box._f.style.width = 100 * RE.ease.io(RE.span(t, s.s + .3, s.s + 1.2)) + '%'; }     // only from t: no timers, no Math.random
});
```
Then `{"type": "card", "graphic": "battery", ...}`. Whole scenes: `RE.scene('name', {layer: 'back'|'front', order: 'mask'|'under'|'top', build, draw})`; for a back-layer
one add `"layer": "back"` to the scene in edit.json, and give drawn elements class `bb` so the renderer knows where to look.
