#!/usr/bin/env python3
"""cut.py: decide what stays, by word number, never by guessing seconds.

  python3 scripts/cut.py propose reels/x      # fixes.txt applied, cuts.json written: one line per spoken line, likely retakes dropped
  (read cuts.json, move the strongest line to the top, drop what is weak)
  python3 scripts/cut.py apply reels/x        # cut.json + voice_cut.wav, and the new word list with ids for edit.json
  python3 scripts/cut.py apply reels/x --preview   # also a rough cut_preview.mp4 to watch

fixes.txt, one per line:   12 শব্দ        word 12 is really this
                           13-14 শব্দ     words 13 and 14 are really this one word (or several: time is shared out)
                           15 x           not a word, leave it out of the captions
cuts.json "keep" is the play order. A line can be split (0-4, 9-12) or moved. "drop": true leaves it out.
"""
import argparse, difflib, re
from bre import *

FILLER = {"উম", "উমম", "আআ", "অ্যা", "এ্যা", "এ্যাঁ", "হুম", "উহ", "আহ", "এম", "অ্যাঁ"}
NFC = lambda q: q.replace("\u09af\u09bc", "\u09df").replace("\u09a1\u09bc", "\u09dc").replace("\u09a2\u09bc", "\u09dd")
a = argparse.ArgumentParser(); a.add_argument("cmd", choices=["propose", "apply"]); a.add_argument("proj"); a.add_argument("--preview", action="store_true"); a = a.parse_args()
W = jload(P(a.proj, "words.json")); words = W["words"]; key = lambda q: re.sub(r"[^\u0980-\u09ffA-Za-z0-9]", "", q)

blank = set()
def fixed():
    """raw words with fixes.txt applied. A joined word keeps the first id; ids never shift, so cuts.json stays valid."""
    ws = {w["i"]: dict(w, parts=None) for w in words}; f = P(a.proj, "fixes.txt")
    if os.path.exists(f):
        for ln in open(f, encoding="utf-8"):
            ln = ln.split("#")[0].strip()
            if not ln: continue
            m = re.match(r"(\d+)(?:-(\d+))?\s+(.+)$", ln) or die(f"fixes.txt: can't read {ln!r}"); i, j, t = int(m[1]), int(m[2] or m[1]), NFC(m[3].strip())
            if j not in ws or i > j: die(f"fixes.txt: there is no word {m[1]}-{m[2] or m[1]}")
            q = [] if t == "x" else t.split(); blank.update(range(i, j + 1) if t == "x" else []); s, e = ws[i]["s"], ws[j]["e"]
            for n in range(i, j + 1): ws[n]["parts"] = []
            tot = sum(len(z) + 1 for z in q) or 1; parts = []
            for z in q: d = (e - s) * (len(z) + 1) / tot; parts.append({"w": z, "s": s, "e": s + d}); s += d
            ws[i]["parts"] = parts
    return ws
ws = fixed(); show = lambda i: " ".join(p["w"] for p in ws[i]["parts"]) if ws[i]["parts"] is not None else ws[i]["w"]

# the speaker stumbles, says so, and says it again: "বাংলা ক্যা... ধুর! আবার বলি। বাংলা ক্যাপশন"
CL = re.compile(r"(?:[\u0985-\u09b9\u09ce\u09dc-\u09df]\u09bc?(?:\u09cd[\u0995-\u09b9]\u09bc?)*)[\u09be-\u09cc\u0981-\u0983\u09d7]*|.")                     # one Bangla letter with everything that belongs to it
def broken(x, y):
    """the word broke off: the recogniser guesses an ending for it ("ক্যাট"). Only what it shares with the word that comes later was really said ("ক্যা")"""
    p, q = CL.findall(x), CL.findall(y); n = 0
    while n < min(len(p), len(q)) and p[n] == q[n]: n += 1
    return "".join(p[:n]) if 0 < n < len(p) <= len(q) else x
OOPS = {"ধুর", "ধুরো", "ধুরু", "ধ্যাত", "ধ্যাৎ", "ধ্যাত্তেরি", "সরি", "স্যরি", "দুঃখিত"}; AGAIN = {"আবার", "আবারও", "আবারো", "আরেকবার"}
SAY = ("বলি", "বলছি", "বলতেছি", "বলতাছি", "বলতেসি", "শুরু", "করি", "নেই", "নিই"); WRONG = ("বললাম", "বলছি", "বলসি", "বলেছি", "হইছে", "হইসে", "হয়েছে", "হলো", "হইলো", "হয়ে", "হইয়া", "গেছে", "গেল")
def slips():
    """[(first word, last word, where the correction starts)]. Only when the same words really do come again right after: "আবার বলি" alone can be plain emphasis"""
    ids = [w["i"] for w in words if key(show(w["i"]))]; t = [key(show(i)) for i in ids]; out, look, p = [], [], 0
    def mark(k):
        if t[k] in OOPS: return k + 1
        if t[k] in AGAIN and k + 1 < len(t) and t[k + 1].startswith(SAY): return k + 2 + (t[k + 1] == "শুরু" and k + 2 < len(t) and t[k + 2].startswith(("করি", "করছি", "করতেছি")))
        if t[k] == "ভুল" and k + 1 < len(t) and t[k + 1] in WRONG: return k + 2 + (k + 2 < len(t) and t[k + 2] in WRONG)
    alike = lambda x, y: difflib.SequenceMatcher(None, x, y).ratio()
    while p < len(t):
        n = mark(p)
        if not n: p += 1; continue
        while n < len(t) and mark(n): n = mark(n)
        best = None
        for s in range(p - 1, max(-1, p - 15), -1):                       # where did the broken line start?
            k = min(3, p - s); x, y = "".join(t[s:s + k]), "".join(t[n:n + k])
            if len(y) < 2: break
            r = alike(x, y) if k > 1 else float(len(x) > 2 and y.startswith(x)) * .9; first = t[s][:3] == t[n][:3]
            if first and r >= .7 and (best is None or r > best[0] + .05): best = (r, s)
        (out if best else look).append((ids[best[1]] if best else ids[p], ids[n - 1], ids[p]) + (([show(i) for i in ids[best[1]:p - 1][-1:]] + [broken(key(show(ids[p - 1])), t[n + p - 1 - best[1]] if n + p - 1 - best[1] < len(t) else "")],) if best else ([],))); p = n
    return out, look

if a.cmd == "propose":
    lines, cur = [], []; slip, look = slips(); starts = {z[0] for z in slip} | {min((w["i"] for w in words if w["i"] > z[1]), default=-1) for z in slip}
    for w in words:
        joined = ws[w["i"]]["parts"] == [] and w["i"] not in blank          # swallowed by the word before it: never starts a line
        if cur and not joined and (w["i"] in starts or not any(z[0] < w["i"] <= z[1] for z in slip) and (w["s"] - cur[-1]["e"] > .42 or re.search(r"[।?!]$", show(max(z["i"] for z in cur if show(z["i"])) if any(show(z["i"]) for z in cur) else cur[-1]["i"])))): lines.append(cur); cur = []
        cur.append(w)
    if cur: lines.append(cur)
    keep = []
    for k, l in enumerate(lines):
        ids = [w["i"] for w in l]; t = [key(show(i)) for i in ids]; why = ""
        if all(q in FILLER or not q for q in t): why = "only a filler sound"
        for m in lines[k + 1:k + 5]:                                  # the same opening again soon after: the line was restarted
            u = [key(show(w["i"])) for w in m]; n = min(len(t), len(u))
            if n >= 2 and len(t) <= len(u) + 1 and difflib.SequenceMatcher(None, " ".join(t), " ".join(u[:len(t)])).ratio() > .82: why = why or f"said again at word {m[0]['i']}, keeping the later take"
        while not why and ids and key(show(ids[0])) in FILLER: ids.pop(0)
        while not why and ids and key(show(ids[-1])) in FILLER: ids.pop()
        hit = next((z for z in slip if z[0] == l[0]["i"]), None)
        if hit: why = "a slip: the speaker corrects it and says it again, keeping the later take"
        q = {"from": ids[0], "to": ids[-1], "text": " ".join(filter(None, map(show, ids)))}
        if hit: q["slip"] = hit[2]; q["said"] = [" ".join(hit[3]).rstrip(".…,। ") + "…", key(show(hit[2])) + "!"]
        if why: q.update(drop=True, why=why)
        keep.append(q)
    jsave(P(a.proj, "cuts.json"), {"max_gap": .26, "keep": keep})
    for q in keep: print(f"{'DROP' if q.get('drop') else 'keep'}  {q['from']:>3}-{q['to']:<3} {q['text']}" + (f"   <- {q['why']}" if q.get("why") else ""))
    for s, e, *_ in look: print(f"LOOK  {s:>3}-{e:<3} {' '.join(show(i) for i in range(s, e + 1))}   <- sounds like a correction, but nothing is repeated after it. Read it and decide")
    print("\nEdit cuts.json: strongest line first, then  cut.py apply"); raise SystemExit

# ---- apply: word ranges -> pieces of the base clip, cut on whole frames -------------------------------------------------------------
C = jload(P(a.proj, "cuts.json")); mg = float(C.get("max_gap", .26)); HEAD, TAIL = C.get("head", .06), C.get("tail", .12); pieces = []; base = P(a.proj, "base.mp4")
v = next(s for s in probe(base)["streams"] if s["codec_type"] == "video"); nf = int(v["nb_frames"])
for q in C["keep"]:
    if q.get("drop"): continue
    for n in ("from", "to"):
        if q[n] not in ws: die(f"cuts.json: there is no word {q[n]}")
    ids = [i for i in range(q["from"], q["to"] + 1) if not (ws[i]["parts"] is None and key(ws[i]["w"]) in FILLER)]; grp = [[ids[0]]]
    for i, j in zip(ids, ids[1:]): (grp.append([j]) if ws[j]["s"] - ws[i]["e"] > mg or j != i + 1 else grp[-1].append(j))
    for n, g in enumerate(grp):
        i, j = g[0], g[-1]; lo = ws[i - 1]["e"] if i - 1 in ws else 0; hi = ws[j + 1]["s"] if j + 1 in ws else W["dur"]
        s = max((lo + ws[i]["s"]) / 2 if ws[i]["s"] - lo < 2 * HEAD else ws[i]["s"] - HEAD, 0); last = n == len(grp) - 1
        e = min((hi + ws[j]["e"]) / 2 if hi - ws[j]["e"] < 2 * TAIL else ws[j]["e"] + TAIL + (.05 if last else 0) + float(q.get("hold", 0)) * last, W["dur"])
        fs, fe = round(s * FPS), min(nf, max(round(e * FPS), round(s * FPS) + 3))
        if pieces and pieces[-1]["src"] + pieces[-1]["n"] >= fs > pieces[-1]["src"]: pieces[-1]["n"] = fe - pieces[-1]["src"]; pieces[-1]["ids"] += g      # nothing was removed between them
        else: pieces.append({"src": fs, "n": fe - fs, "ids": list(g)})
import wave
w = wave.open(P(a.proj, "voice.wav")); sr = w.getframerate(); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32); out, t, nw, cuts = [], 0, [], []
fd = int(.008 * sr); ramp = np.linspace(0, 1, fd, dtype=np.float32)
for k, p in enumerate(pieces):
    A, N = p["src"] * sr // FPS, p["n"] * sr // FPS; y = x[A:A + N].copy(); y = np.pad(y, (0, N - len(y))); y[:fd] *= ramp; y[-fd:] *= ramp[::-1]; out.append(y); off = t / FPS - p["src"] / FPS
    if k: cuts.append(round(t / FPS, 4))
    for i in p.pop("ids"):
        for z in (ws[i]["parts"] if ws[i]["parts"] is not None else [ws[i]]): nw.append({"i": len(nw), "raw": i, "w": z["w"], "s": round(max(t / FPS, z["s"] + off), 3), "e": round(min((t + p["n"]) / FPS, z["e"] + off), 3), "piece": k})
    t += p["n"]
y = np.concatenate(out).clip(-32768, 32767).astype(np.int16); w = wave.open(P(a.proj, "voice_cut.wav"), "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(y.tobytes()); w.close()
jsave(P(a.proj, "cut.json"), {"fps": FPS, "dur": round(t / FPS, 4), "base": [int(v["width"]), int(v["height"])], "pieces": pieces, "cuts": cuts, "words": nw})
print(f"{W['dur']:.1f}s -> {t / FPS:.1f}s in {len(pieces)} pieces\n")
for k in range(len(pieces)): q = [z for z in nw if z["piece"] == k] or [{"s": 0, "i": "-", "w": "(no caption)"}]; print((f"cut{k:<3}" if k else "start ") + f" {q[0]['s']:6.2f}s  " + " ".join(f"w{z['i']}:{z['w']}" for z in q))
if a.preview:
    L = P(a.proj, "_pv"); os.makedirs(L, exist_ok=True)
    for k, p in enumerate(pieces): run(["ffmpeg", "-y", "-v", "error", "-ss", f"{max(0, p['src'] - .5) / FPS:.5f}", "-i", base, "-frames:v", p["n"], "-vf", "scale=-2:960", "-an", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "24", "-bf", "0", P(L, f"{k:03d}.mp4")])
    open(P(L, "l.txt"), "w").write("".join(f"file '{k:03d}.mp4'\n" for k in range(len(pieces)))); run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", P(L, "l.txt"), "-i", P(a.proj, "voice_cut.wav"), "-c:v", "copy", "-c:a", "aac", "-b:a", "128k", P(a.proj, "cut_preview.mp4")])
    import shutil; shutil.rmtree(L); print("\nwatch:", P(a.proj, "cut_preview.mp4"))
