# Home and moment clips (no talk to cut)

Family, travel, events, behind the scenes: the story is in the faces, not the transcript. Use `scripts/moments.py` instead of `cut.py`.

1. `new_reel.py` as usual, then `transcribe.py`. Most lines will be nonsense; that is normal with baby talk and laughter. Look for the one or two real sentences.
2. **Watch it.** Make sheets at 2 frames a second and read every one: `ffmpeg -i base.mp4 -vf "fps=2,scale=216:-2,drawtext=text='%{pts\:flt}':fontsize=22:fontcolor=yellow,tile=12x4" sh_%d.jpg`. Write down the second of every laugh, look, touch and funny face.
3. **Find the small story**: a question, a reveal, something tender, something funny, a last look. 8-12 shots, 1.2-4 s each, 20-30 s in all. Open on the best laugh, not on the first second.
4. Write `moments.json` (format at the top of `moments.py`). `--sheet m.jpg` draws the middle of every shot in seconds: get the framing right there.
5. `matte.py --face` is not needed. Give `"head": [x, y, height]` for shots that use `behind` or face-aware text.
6. Then edit.json, stills, render and check as always.

## Framing
- **Phone held sideways** (heads point left or right): `"turn": 90` or `-90`. One wide shot of two people becomes a `split`: each gets half the screen. It is the best thing you can do with it.
- When they touch or look at each other, don't split them: use `frame`, with a short `title` above.
- Shots shorter than 2 s need no movement. `push` 1 to 1.05 on the rest.
- End on a calm face with `"bounce": true` and `behind`.

## Words
- Caption only what you are sure was said. Compare readers (`--second`, or run the phrase through more than one model) and use what they agree on. A name needs the user's own spelling: caption your best reading and ask.
- Anything else on screen is your own title. Keep it to 2-3 warm or funny words, and tell the user which lines are yours. Don't state a relation, an age or a place you were not told.
- Don't change how anyone looks. Colour and framing only, and a child is always shown decently and fully dressed.

## Sound
The real voice and the laughter lead. If there is no track, `make_bed.py` plays a soft kalimba bed: 96 bpm, so shot lengths in steps of 0.3125 s land on the beat. Use `"lufs": -15`, `"sfx_db": -3`, music `"db": -13`. One `puddle`, two `leak`, one light `shake` is plenty. Skip `whip` next to a close-up face: it smears it.
