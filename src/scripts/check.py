#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Foyzul Islam. Editor Mama, https://github.com/designerfaisal3/editor-mama
"""check.py: look for the faults a viewer would notice, before the user does.

  python3 scripts/check.py reels/x                      # the plan
  python3 scripts/check.py reels/x --video draft.mp4    # and the rendered file
FAIL must be fixed. WARN is a judgement: read it and decide.
"""
import argparse
from bre import *
import cv2
a = argparse.ArgumentParser(); a.add_argument("proj"); a.add_argument("--video"); a = a.parse_args(); pl = resolve(a.proj); W, H, U = pl["w"], pl["h"], min(pl["w"], pl["h"]) / 1080; F, Wn = [], list(pl["warn"]); ov = Overlay(a.proj, pl)
tall = H > W; lo, hi = (.045, .835) if tall else (.03, .97); seen = {}
def note(k, t, msg, L):
    if k not in seen: seen[k] = [t, t, msg, L, k[0] in ("y", "fc")]
    seen[k][1] = t
from render import Comp
fit = Comp.__new__(Comp).fit; bw, bh = pl["base"]; talk = not any("view" in p for p in pl["pieces"])
for t in np.arange(.1, pl["dur"], .2):
    tx = ov.pg.evaluate("t => RE.audit(t)", float(t)); st = ov.seek(float(t)); kind = next((s["type"] for s in pl["scenes"] if s["s"] <= t < s["e"] and s["type"] in BACK), None)
    cap = [o for o in tx if o["where"] == "caption"]; sc = [o for o in tx if o["where"] == "scene"]; hd = pl["face"]; pc = pl["pieces"][sum(c <= t for c in pl["cuts"])]; full = kind not in ("card", "full", "broll", "end") and pc.get("view", "full") == "full"
    for o in tx:
        n = o["text"][:24]; x0, x1, y0, y1 = o["x"] / W, (o["x"] + o["w"]) / W, o["y"] / H, (o["y"] + o["h"]) / H
        if o["where"] == "scene" and kind not in ("behind", "burst") and o["size"] < 40 * U: note(("sz", n), t, f"\"{n}\" is {o['size']:.0f}px, too small on a phone", F)
        if kind not in ("behind", "burst") and (x0 < -.005 or x1 > 1.005): note(("x", n), t, f"\"{n}\" runs off the side", F)
        if y0 + o["h"] / H * .15 < lo or y1 - o["h"] / H * .15 > hi: note(("y", n), t, f"\"{n}\" sits under the app's own buttons (keep text between {lo:.0%} and {hi:.0%} of the height)", Wn)
    if cap and sc and kind not in ("behind", "burst"):
        c0, c1 = min(o["y"] for o in cap), max(o["y"] + o["h"] for o in cap); cx0, cx1 = min(o["x"] for o in cap), max(o["x"] + o["w"] for o in cap)
        for o in sc:
            if min(c1, o["y"] + o["h"] * .85) - max(c0, o["y"] + o["h"] * .15) > 10 * U and min(cx1, o["x"] + o["w"]) - max(cx0, o["x"]) > 10 * U: note(("ov", o["text"][:20]), t, f"captions cross \"{o['text'][:24]}\"", F)
    if talk and kind not in ("full", "broll", "end"):                            # where the chin really is on screen, also when the speaker sits in a card
        sh = next(q for q in reversed(pl["shots"]) if t >= q["s"] - 1e-6); M = fit(bw, bh, st["video"], sh["fx"], sh["fy"], .40); hh = sh["fh"] * bh * M[1, 1]; cy = sh["fy"] * bh * M[1, 1] + M[1, 2]; cx = sh["fx"] * bw * M[0, 0] + M[0, 2]
        for o in cap + (sc if kind not in ("behind", "card", "burst", "quote") else []):
            if o["y"] + o["h"] * .2 < cy + hh * .42 and o["y"] + o["h"] * .8 > cy - hh * .15 and o["x"] < cx + hh * .25 and o["x"] + o["w"] > cx - hh * .25: note(("fc", o["where"], kind), t, f"{o['where']} text \"{o['text'][:20]}\" is on the face", F if o["where"] == "scene" or tall else Wn)
    elif full and not talk:
        h = next((s["head"] for s in pl["scenes"] if s["s"] <= t < s["e"]), None); top, bot = (h["top"], h["bottom"]) if h else (hd[1] - hd[2] / 2, hd[1] + hd[2] / 2)
        for o in cap + ([q for q in sc] if kind != "behind" else []):
            if (o["y"] + o["h"] * .2) / H < bot - .03 and (o["y"] + o["h"] * .8) / H > top + (bot - top) * .35 and o["x"] < W * (hd[0] + .08) and o["x"] + o["w"] > W * (hd[0] - .08): note(("fc", o["where"]), t, f"{o['where']} text \"{o['text'][:20]}\" is on the face", F if o["where"] == "scene" or tall else Wn)
for (t0, t1, m, L, brief) in seen.values():
    if brief and t1 - t0 < .3: continue                                          # only passing through while something moves: nobody sees it
    L.append(f"{t0:.1f}-{t1:.1f}s  {m}")
if ov.errs: F.append("overlay error: " + ov.errs[0])

src = [i for p in pl["pieces"] for i in range(p["src"], p["src"] + p["n"])]
for s in pl["scenes"]:
    if s["type"] == "behind":                                                   # how much of the word does the person hide?
        t = max(s["s"] + .1, s["e"] - .3); st = ov.seek(t); f = P(a.proj, "matte", f"{src[min(len(src) - 1, round(t * FPS))]}.png")
        if not os.path.exists(f): Wn.append(f"{s['s']:.1f}s  masks not made yet, can't tell if \"{s['text']}\" is readable"); continue
        fr = Frames(P(a.proj, pl["file"])); M = fit(fr.w, fr.h, st["video"], st["video"]["fx"], st["video"]["fy"], .40); m = imr(f, 0); k = fr.w / m.shape[1]
        m = cv2.warpAffine(m, np.array([[M[0, 0] * k, 0, M[0, 2]], [0, M[1, 1] * k, M[1, 2]]]), (W, H)); im = ov.grab("back", st["back"]); x, y, w, h = st["back"]["box"]; al = im[..., 3].astype(np.float32); hid = float((al * m[y:y + h, x:x + w] / 255).sum() / max(1, al.sum()))
        (F if hid > .5 else Wn if hid > .36 else []).append(f"{s['s']:.1f}s  the person hides {hid:.0%} of \"{s['text']}\"" + (": use a shorter word, move it up with y, or pick another scene type" if hid > .36 else ""))
        lost = sorted({o["c"] for o in ov.pg.evaluate("t => RE.dots(t)", float(t)) if m[int(min(H - 1, max(0, o["y"]))), int(min(W - 1, max(0, o["x"])))] > 110})
        if lost: Wn.append(f"{s['s']:.1f}s  the head hides the dot of {', '.join(lost)} in \"{s['text']}\", so it reads as another letter: put the words on two lines with | , or move it up with y")
        if hid < .03 and "y" in s: Wn.append(f"{s['s']:.1f}s  \"{s['text']}\" does not touch the person, so it won't look like it stands behind them. Raise y a little")
    n = len(" ".join(l["t"] if isinstance(l, dict) else l for l in s.get("lines", [])).split()) or len(str(s.get("text", "")).replace("|", " ").split()); d = s["e"] - s["s"]
    if n / d > 4.5: Wn.append(f"{s['s']:.1f}s  {n} words in {d:.1f}s, too fast to read")
    if s["type"] == "card" and s.get("at_items") and s["at_items"][0] - s["s"] > 1.6 and not s.get("title"): Wn.append(f"{s['s']:.1f}s  the space above the speaker is empty for {s['at_items'][0] - s['s']:.1f}s")
ov.close(); w = pl["words"]; ev = sorted({round(x, 2) for x in [s["s"] for s in pl["scenes"]] + [s["e"] for s in pl["scenes"]] + [f["t"] for f in pl["fx"]] + pl["cuts"] + [p["s"] for p in pl["punches"]] + [q for s in pl["scenes"] for q in s.get("at_items", [])]} | {0, pl["dur"]})
if w and w[0]["s"] > .4 and not any(s["s"] < .4 for s in pl["scenes"]): F.append(f"speech starts at {w[0]['s']:.1f}s: the first word should land inside 0.4s")
if not any(x < 2.6 for x in ev[1:]): Wn.append("nothing changes on screen in the first 2.6s, the part that decides if people stay")
K = jload(os.path.join(SKILL, "kinds", pl.get("kind", "") + ".json"), {"plan": {}})["plan"]; calm = max(5, K.get("every", 0) + 2.5)      # a story may breathe longer than a comedy
for p, q in zip(ev, ev[1:]):
    if q - p > calm: Wn.append(f"{p:.1f}-{q:.1f}s  nothing changes for {q - p:.1f}s")
# the lines that carry the reel must be seen to carry it
key = set(pl["captions"].get("key", [])); shown = lambda a, b: any(s["s"] < b and s["e"] > a and s["type"] not in ("progress", "wave", "tag", "headline") for s in pl["scenes"]) or any(a - .1 <= p["s"] < b for p in pl["punches"])
for q in pl.get("strong", []):
    if q["e"] <= pl["voice_dur"] and not shown(q["s"], q["e"]): F.append(f"{q['s']:.1f}s  a strong line passes with captions only: \"{' '.join(x['w'] for x in w if q['s'] - .01 <= x['s'] < q['e'])[:60]}\". Give it a scene or a push-in, or take it out of \"strong\"")
if pl["captions"].get("style") != "off" and w:
    r = len(key) / len(w)
    if r > .38: F.append(f"{r:.0%} of the words are highlighted: when everything stands out, nothing does. Keep it under a quarter")
    elif pl["captions"].get("style") == "pill" and pl["dur"] > 15: Wn.append("the `pill` caption puts a box on every word, so the important ones don't stand out: `mark` or `key` shows them")
    elif not key: Wn.append("no caption word is highlighted: put the words that matter in captions.key")
big = sum(s["e"] - s["s"] for s in pl["scenes"] if s["type"] in ("full", "broll", "end")); 
if big > .4 * pl["dur"]: Wn.append(f"the speaker is off screen {big / pl['dur']:.0%} of the time")
for k in FX:
    n = sum(f["type"] == k for f in pl["fx"])
    if n > max(2, pl["dur"] / 12): Wn.append(f"{k} is used {n} times: it stops being special")
fl = [f["t"] for f in pl["fx"] if f["type"] == "flash"]
if any(y - x < .5 for x, y in zip(fl, fl[1:])): F.append("flashes closer than 0.5s apart can be harmful to people with photosensitive epilepsy")
if len(pl["sounds"]) / pl["dur"] > 1.6: Wn.append(f"{len(pl['sounds'])} sounds in {pl['dur']:.0f}s is busy")
if a.video:
    d = probe(a.video); v = next(s for s in d["streams"] if s["codec_type"] == "video"); T = float(d["format"]["duration"]); e = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", a.video, "-vf", "scale=270:-2,blackdetect=d=0.1:pix_th=0.04", "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True).stderr.decode(); s = e[e.rfind("Summary"):]; I = float(re.search(r"I:\s+(-?[\d.]+)", s)[1]); pk = float(re.search(r"Peak:\s+(-?[\d.]+)", s)[1])
    if (v["width"], v["height"]) != (W, H): F.append(f"file is {v['width']}x{v['height']}, should be {W}x{H}")
    if abs(T - pl["dur"]) > .15: F.append(f"file is {T:.1f}s, plan is {pl['dur']:.1f}s: render again")
    tg = float(jload(P(a.proj, 'edit.json')).get('lufs', -14))
    if abs(I - tg) > 1.2: F.append(f"loudness {I:.1f} LUFS, aim for {tg:g}")
    if pk > -.9: Wn.append(f"peak {pk:.1f} dBTP, may crackle after upload")
    [F.append(f"black picture at {m[1]}s for {m[2]}s") for m in re.finditer(r"black_start:([\d.]+).*?black_duration:([\d.]+)", e)]; print(f"file: {v['width']}x{v['height']}, {T:.1f}s, {I:.1f} LUFS, peak {pk:.1f} dBTP, {os.path.getsize(a.video) / 1e6:.1f} MB")
print("captions, read every word:"); k = 0
for p in range(len(pl["pieces"])): print("  " + " ".join(x["w"] for x in w if x["piece"] == p))
[print("FAIL ", x) for x in F]; [print("WARN ", x) for x in Wn]; print("OK" if not F else f"{len(F)} to fix"); sys.exit(bool(F))
