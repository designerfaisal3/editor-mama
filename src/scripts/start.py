#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Foyzul Islam. Editor Mama, https://github.com/designerfaisal3/editor-mama
"""start.py: the first of three commands. A raw clip in, everything you need to decide on the cut out.

  python3 scripts/start.py reels/x --video clip.mov --color "#1E6BFF" [--kind saas] [--ratio 9:16] [--music track.mp3] [--script script.txt] [--profile mine.json]

It pulls out the voice, reads the words, marks retakes and slips, guesses what kind of video this is, and stars the strongest lines of the whole recording.
The heavy part, preparing the picture, goes on in the background while you correct the words.
"""
import argparse
from bre import *
import highlight, plan as planner

a = argparse.ArgumentParser(); a.add_argument("proj"); a.add_argument("--video", required=True); a.add_argument("--color"); a.add_argument("--ratio", default="9:16", choices=SIZES); a.add_argument("--kind", choices=planner.kinds() + ["moments"]); a.add_argument("--music"); a.add_argument("--script"); a.add_argument("--profile"); a = a.parse_args(); t0 = time.time()
opt = [q for k in ("color", "music", "profile") if getattr(a, k) for q in ("--" + k, getattr(a, k))]
say = lambda r: r.stdout.decode(errors="replace").strip()
go = lambda *c: run([sys.executable, os.path.join(HERE, c[0]), *c[1:]])
print(say(go("new_reel.py", a.proj, "--video", a.video, "--ratio", a.ratio, "--later", *opt)))
if a.kind == "moments": later(a.proj); print("\nA moments clip: go on with references/moments.md"); raise SystemExit
go("transcribe.py", a.proj, *(["--script", a.script] if a.script else [])); W = jload(P(a.proj, "words.json"))
faces, wide = planner.people(a.video)
if len(W["words"]) < max(6, W["dur"] / 6): print(f"\nHardly anyone talks here ({len(W['words'])} words in {W['dur']:.0f} s): probably a moments clip. Go on with references/moments.md"); later(a.proj); raise SystemExit
lines, keys = highlight.find(W["words"], P(a.proj, "voice.wav")); star = {i: q["score"] for q in lines if q["strong"] for i in range(q["from"], q["to"] + 1)}; pr = say(go("cut.py", "propose", a.proj)); n = jload(P(a.proj, ".base.json"))["n"]
rng = lambda q: (int(q["s"] * FPS) - 4, int(q["e"] * FPS) + 8); at = {w["i"]: w for w in W["words"]}; keep = [{"s": at[q["from"]]["s"], "e": at[q["to"]]["e"]} for q in jload(P(a.proj, "cuts.json"))["keep"] if not q.get("drop")]; first = [k for q in sorted(lines, key=lambda q: -q["score"]) if q["strong"] for k in segs_of([rng(q)], n)]
later(a.proj, list(dict.fromkeys(first + segs_of([rng(q) for q in keep], n))))
print(f"\nTHE WORDS ({W['dur']:.0f} s). ★ = one of the strongest lines, DROP = said again better, or a slip")
for ln in pr.splitlines():
    m = re.match(r"(DROP|keep)\s+(\d+)-(\d+)\s*(.*)", ln)
    if m: ids = range(int(m[2]), int(m[3]) + 1); s = [star[i] for i in ids if i in star]; tx, _, why = m[4].partition("   <- "); q = [w for w in W["words"] if w["i"] in ids]; print(f"{'DROP' if m[1] == 'DROP' else '★   ' if len(s) > len(q) / 2 else '    '} {q[0]['s']:6.1f}s  " + " ".join(f"{w['i']}:{w['w']}" for w in q) + (f"   <- {why}" if why else "\n                strongest words: " + ", ".join(f"{w['w']}" for w in q if w["i"] in keys) if len(q) > 6 and any(w["i"] in keys for w in q) else ""))
    elif ln.startswith("LOOK"): print(ln)
k, why = planner.guess(W["words"], W["dur"], faces, wide); k = a.kind or k; ed = jload(P(a.proj, "edit.json")); ed["kind"] = k; ed.update({"people": faces} if len(faces) > 1 else {}); jsave(P(a.proj, "edit.json"), ed)
print(f"\nKIND: {k} ({planner.kind(k)['bn']})" + ("" if a.kind else f"   guessed from: {why}. Wrong? Change \"kind\" in edit.json. There is: {', '.join(planner.kinds())}"))
if faces and len(faces) > 1: print("PEOPLE: " + "  ".join(f"{list(f)}" for f in faces) + "   [x, y, height of the head], for a `duo` scene")
print(f"\n{time.time() - t0:.0f}s. Next: write {P(a.proj, 'fixes.txt')} (misheard words) and {P(a.proj, 'cuts.txt')} (what plays, in which order), then\n  python3 {os.path.join(HERE, 'plan.py')} {a.proj}")
