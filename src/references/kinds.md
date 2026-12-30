# Which kind of video is this?

The kind sets colours, captions, scenes, pace and sound together, so a podcast does not come out looking like a comedy. Decide from what the talk is *for*, not from single words: a joke in a lesson is still a lesson.
Set `"kind"` in edit.json before `plan.py` (or run `plan.py --again` after changing it). Not sure between two? Take the calmer one.

| kind | it is about | the look | what you add |
|---|---|---|---|
| `talk` | one person, an opinion, advice, an experience | highlighter captions, words behind the head, one bold colour | the sentence people will quote, as `stack` |
| `teach` | how-to, tips, a lesson | squared paper, a progress bar, numbered steps | `step` at the start of every point, a `card` list for the summary, `marks` on the progress bar |
| `saas` | an app, a website, AI, software | dark room with light in the main colour, cool grade, slim captions | the real screen recording in `device`, what is typed in `prompt`, results as `notify`. Ask for a screen recording |
| `podcast` | a long talk, an interview | warm grade, whole-line captions, the voice as a wave, almost no sound effects | `quote` with the speaker's name, `duo` for two people, `tag` once at the start |
| `fun` | comedy, a reaction, a roast, a funny story | thick outlined captions one or two words at a time, the speaker cut out on rays, hard zooms, hits | `burst` on the punchline, never before it. Leave the pause before the joke alone |
| `sell` | a product, a service, an offer | big key words, bold colour | `price` (only prices you were given), `broll` or `media` with real product pictures, `end` with how to order |
| `story` | something that happened, motivation, feelings | serif letters, film grade, slow push, silence | `quote` for the line that hurts or lifts. Keep the breaths. A quiet bed under it (`make_bed.py`) |
| `news` | current affairs, facts, an explainer | a headline that stays, captions on a bar | `headline` with a short `kicker` and a neutral text; sources and dates as said. No shaking, no jokes |
| `faith` | a reminder, a dua, a talk on religion | serif, warm, still. No effects, no sounds | read the part on religious reels in `style.md` first |
| `moments` | family, travel, an event, hardly any talk | | `moments.md` |

A user's own taste comes on top: `"own": {"captions": {"size": 80}, "font": "serif"}` in edit.json survives every new draft.

To make a new kind, copy a file in `kinds/`: `edit` is what goes into edit.json, `plan` is how the draft is made (`hook` and `strong` = scene types in turn, `every` = longest quiet stretch in seconds), `signs` = words that point to it.
