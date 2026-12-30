# The hook and the cut

## Find the line that goes first
Read the whole transcript, then look for the line that would stop *you*: a question viewers already ask themselves, a result, a mistake people make, a number, a claim that sounds
wrong. It is often in the middle or near the end, because people warm up while talking.

- It must make sense alone. "এই জন্যই" or "ওটা" pointing at something unsaid is not a hook.
- It should be 1.5-4 s long. Take half a sentence if that half is the strong part.
- It must be true to the reel: the promise has to be paid off later.
- Moved up from later? Usually take it out of its old place. Keep both only when the second time is the answer.

If two lines are close, pick the more concrete one.

## What goes
আসসালামু আলাইকুম and "আজকে আমি কথা বলব..." (unless it is part of the channel's identity), false starts, the same point said twice (keep the better take), "মানে", "আসলে",
"তো" when they carry nothing, apologies, and side stories the reel works without.

`start.py` marks a slip only when the same words come again after "ধুর", "সরি", "আবার বলি", "ভুল বললাম" and the like. "আবার বলি" can also be plain emphasis: if the first time was a whole, good line, keep
the better of the two.

## What stays
- The breath before an important line. All pauses gone sounds like a machine. Use `hold 0.3` in cuts.txt on a line that should sink in.
- Conditions and warnings ("সবার জন্য না", "ডাক্তারের পরামর্শ নিন", a price's terms). Cutting those changes what was said.
- Enough of the joke, or of the sadness.

## Numbers
`max_gap` 0.26 s is lively. 0.4 for a calm subject, 0.18 for a fast one. Target 20-45 s; over 60 only if every line earns it. A 3-minute ramble usually holds one good
35-second reel, sometimes two: say so and offer the second.
