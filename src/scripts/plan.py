#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Foyzul Islam. Editor Mama, https://github.com/designerfaisal3/editor-mama
"""plan.py: the second of three commands. Cuts the talk, finds the head and the highlights, and writes a first edit.json in the look that fits the kind of video.

  python3 scripts/plan.py reels/x            # cut + first plan + storyboard + check
  python3 scripts/plan.py reels/x --look     # after you changed edit.json: new storyboard and check
  python3 scripts/plan.py reels/x --again    # throw the plan away and draft it again (another kind, another cut)

The draft is a start, not the edit: it knows which lines are strong, not what they mean. Go through every scene and make it say something.
"""
import argparse, math
from bre import *
import highlight as H

KD = os.path.join(SKILL, "kinds")
def kinds(): return sorted(f[:-5] for f in os.listdir(KD) if f.endswith(".json"))
def kind(k): return jload(os.path.join(KD, k + ".json"))
ICON = {"smartphone": "মোবাইল ফোন", "banknote": "টাকা", "wallet": "পকেট খরচ বাজেট", "timer": "মিনিট সেকেন্ড ঘণ্টা ঘন্টা", "clock": "সময়", "zap": "দ্রুত তাড়াতাড়ি", "rocket": "গ্রোথ বুস্ট লঞ্চ", "heart": "ভালোবাসা মন", "lightbulb": "আইডিয়া বুদ্ধি", "brain": "ব্রেইন মাথা", "book-open": "বই পড়া কুরআন কোরআন", "graduation-cap": "কোর্স ক্লাস স্টুডেন্ট ছাত্র",
        "camera": "ক্যামেরা ছবি", "video": "ভিডিও", "clapperboard": "রিল রিলস সিন", "scissors": "কাট এডিট", "captions": "ক্যাপশন সাবটাইটেল", "music": "মিউজিক গান", "volume-2": "সাউন্ড", "mic": "মাইক ভয়েস কণ্ঠ", "palette": "ডিজাইন কালার রঙ", "chart-column-big": "গ্রাফিক্স রিপোর্ট", "trending-up": "সেল বিক্রি ভিউ লাভ আয় ইনকাম", "trending-down": "লস ক্ষতি", "users": "কাস্টমার ক্লায়েন্ট ফলোয়ার দর্শক মানুষ",
        "store": "বিজনেস ব্যবসা দোকান শপ", "shopping-cart": "অর্ডার কিনতে", "package": "প্রোডাক্ট পণ্য", "truck": "ডেলিভারি", "percent": "ডিসকাউন্ট ছাড়", "gift": "ফ্রি গিফট উপহার বিনামূল্যে", "message-circle": "কমেন্ট মেসেজ ইনবক্স", "mail": "ইমেইল মেইল মেইলে", "link": "লিংক লিঙ্ক", "globe": "ওয়েবসাইট অনলাইন ইন্টারনেট", "laptop": "ল্যাপটপ কম্পিউটার", "bot": "AI এআই রোবট চ্যাটজিপিটি ক্লড ক্লডকে Claude ChatGPT",
        "sparkles": "ম্যাজিক জাদু", "download": "ডাউনলোড", "upload": "আপলোড", "lock": "পাসওয়ার্ড সিকিউরিটি", "house": "বাসা বাড়ি ঘর", "moon": "রাত", "coffee": "চা কফি", "utensils": "খাবার রান্না", "car": "গাড়ি", "plane": "বিদেশ ভ্রমণ", "map-pin": "জায়গা ঠিকানা", "bell": "সাবস্ক্রাইব নোটিফিকেশন", "flame": "ভাইরাল আগুন", "trophy": "সফল সফলতা জয়", "target": "টার্গেট লক্ষ্য", "eye": "দেখেন",
        "thumbs-up": "লাইক", "triangle-alert": "সাবধান ভুল সমস্যা", "circle-help": "প্রশ্ন", "search": "সার্চ খুঁজে", "settings": "সেটিং সেটিংস সিস্টেম", "code": "কোড", "credit-card": "পেমেন্ট সাবস্ক্রিপশন", "briefcase": "চাকরি জব", "dumbbell": "জিম ব্যায়াম", "baby": "বাচ্চা", "moon-star": "রমজান রোজা নামাজ", "hand-heart": "দোয়া সাহায্য"}
def icon_for(k): return next((i for i, ws in ICON.items() if any(k == w or len(w) > 2 and k.startswith(w) and len(k) - len(w) <= 3 for w in ws.split())), None)

def people(video):
    """heads in a few frames of the raw clip: [[x, y, height] ...], and whether the picture is wide"""
    import cv2
    d = probe(video); T = float(d["format"]["duration"]); v = next(s for s in d["streams"] if s["codec_type"] == "video"); rot = next((abs(int(x["rotation"])) for x in v.get("side_data_list", []) if "rotation" in x), 0); w, h = (int(v["height"]), int(v["width"])) if rot % 180 == 90 else (int(v["width"]), int(v["height"])); k = 640 / max(w, h); w2, h2 = round(w * k / 2) * 2, round(h * k / 2) * 2; F = cv2.FaceDetectorYN.create("onnx", np.fromfile(model("face.onnx"), np.uint8), np.empty(0, np.uint8), (w2, h2), .7); seen = []
    for t in np.linspace(.08, .92, 7) * T:
        b = subprocess.run(["ffmpeg", "-v", "error", "-noaccurate_seek", "-skip_frame", "nokey", "-ss", f"{t:.2f}", "-i", video, "-frames:v", "1", "-vf", f"scale={w2}:{h2}", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True).stdout
        if len(b) < w2 * h2 * 3: continue
        f = F.detect(np.frombuffer(b, np.uint8).reshape(h2, w2, 3))[1]; f = [] if f is None else [q for q in f if q[3] > .06 * h2]; seen.append(sorted([[(q[0] + q[2] / 2) / w2, (q[1] + q[3] * .42) / h2, q[3] * 1.25 / h2] for q in f]))
    n = int(np.median([len(s) for s in seen])) if seen else 0; s = [q for q in seen if len(q) == n]
    return [[round(float(np.median([q[i][j] for q in s])), 3) for j in range(3)] for i in range(n)], w > h
def guess(words, dur, faces, wide):
    """the kind of video, from what is said and who is in the picture. A guess with its reasons, never the last word"""
    ks = [H.key(w["w"]) for w in words]; out = []
    for k in kinds():
        hit = {}; [hit.__setitem__(s, hit.get(s, 0) + 1) for q in ks for s in kind(k)["signs"] if q == s or len(s) > 2 and q.startswith(s) and len(q) - len(s) <= 3]
        out.append([sum(1 + .35 * min(3, n - 1) for n in hit.values()) / math.sqrt(max(1, len(words) / 60)) - (1.2 if k == "talk" else 0), k, list(hit)])
    for q in out:
        if q[1] == "podcast": q[0] += 3 * (len(faces) == 2) + 1.2 * (wide and dur > 150)
        if q[1] == "faith" and len(q[2]) > 1: q[0] *= 1.6                      # one word of faith is everyday Bangla; several are the subject
    s, k, hit = max(out); return (k, ", ".join(hit[:7]) + (", two people" if k == "podcast" and len(faces) == 2 else "")) if s >= 2 else ("talk", "nothing points clearly to another kind")

def size(t): return len(re.findall(r"[^\u0981-\u0983\u09bc-\u09cd\u09d7]", t))                 # letters as the eye counts them
def rows(ws, keys, width, most):
    """a line in rows of about equal length that end where the sentence breathes, the key words starred"""
    from itertools import combinations
    z = [size(w["w"]) + 1 for w in ws]; n = min(most, len(ws), max(1, math.ceil(sum(z) / width))); stop = [bool(re.search(r"[।,?!…]$", w["w"])) for w in ws]
    def cost(c): e = [0, *c, len(ws)]; q = [sum(z[a:b]) for a, b in zip(e, e[1:])]; m = sum(z) / len(q); return sum(((x - m) / m) ** 2 for x in q) + sum(max(0, x - width * 1.35) for x in q) + .45 * sum(not stop[x - 1] for x in c) + .5 * sum(stop[x] and x + 1 < len(ws) and x not in [y - 1 for y in c] for x in c)
    best = min((c for k in {n, max(1, n - 1)} for c in combinations(range(1, len(ws)), k - 1)), key=cost); e = [0, *best, len(ws)]
    star = lambda w: ("*" + re.sub(r"([।,?!…:]*)$", r"*\1", w["w"], count=1)) if w["i"] in keys else w["w"]
    return [" ".join(star(w) for w in ws[a:b]).replace("* *", " ") for a, b in zip(e, e[1:])]

def draft(proj, ed):
    """edit.json in the look of its kind: every strong line gets its moment, quiet stretches get something small, the rest is left alone"""
    cut = jload(P(proj, "cut.json")); W, cuts, dur = cut["words"], cut["cuts"], cut["dur"]; K = kind(ed.get("kind", "talk")); pl = K["plan"]; L, key = H.find(W, P(proj, "voice_cut.wav"), .10 if pl.get("few") else .2); at = {w["i"]: w for w in W}; ks = set(key); sc, fx, pu = [], [], []; busy = []
    free = lambda a, b, g=.12: all(b + g <= x or a >= y + g for x, y in busy); faces = jload(P(proj, "face.json"), {"default": [.5, .36, .26]})["default"]; big = 0; strong = [q for q in L if q["strong"]]
    if pl.get("few"): strong = sorted(sorted(strong, key=lambda q: -q["score"])[:max(1, round(dur / 15))], key=lambda q: q["s"])
    for k in pl.get("frame", []): sc.append({"type": k, "at": "start", "until": "end"})
    turn = 0
    for n, q in enumerate(strong):
        ws = [w for w in W if q["from"] <= w["i"] <= q["to"]]; kw = [w for w in ws if w["i"] in ks]; hook = q["s"] < 2.5; pick = pl["hook"][0] if hook and pl["hook"] else pl["strong"][turn % len(pl["strong"])] if pl["strong"] else None; end = max(ws[-1]["e"] + .25, ws[0]["s"] + 1.2); nxt = strong[n + 1]["s"] if n + 1 < len(strong) else dur; end = min(end, nxt - .1, dur); tries = [pick] + [x for x in pl["strong"] + ["punch"] if x != pick]
        if not kw: kw = [at[i] for i in q["best"][:1]] or ws[:1]
        for ty in tries:
            r = lambda w, d=0.: f"w{w['i']}" + (f"{d:+g}" if d else "")
            if ty in ("stack", "full", "quote"):
                most = {"stack": 4, "full": 8, "quote": 12}[ty]; part = ws; a = 0
                if len(ws) > most: part = max((ws[i:i + most] for i in range(len(ws) - most + 1)), key=lambda g: sum(w["i"] in ks for w in g) + 1.4 * bool(re.search(r"[।?!,]$", g[-1]["w"])) + .8 * (g[0] is ws[0] or bool(re.search(r"[।?!,]$", ws[ws.index(g[0]) - 1]["w"]))))      # the stretch with the most key words, whole phrases first
                a, b = part[0]["s"] - .05, end if part[-1] is ws[-1] else max(part[-1]["e"] + .4, part[0]["s"] + 1.2)
                if len(part) < 2 or b - a < 1.1 or len(part) / (b - a) > 5.5 or not free(a, b) or ty == "full" and (hook or big > .28 * dur): continue
                R = rows(part, ks, 13 if ty != "quote" else 16, 4); base = {"at": r(part[0], -.05), "until": f"w{part[-1]['i']}e+{max(.05, round(b - part[-1]['e'], 2)):g}"}
                if ty == "full": sc.append({"type": "full", **base, "ground": pl["ground"][big and turn % len(pl["ground"])], "lines": [{"t": x} for x in R]}); big += b - a
                else: sc.append({"type": ty, **base, "text": "|".join(R)})
            elif ty in ("behind", "burst"):
                b0 = max(kw, key=lambda w: (w["i"] in q["best"][:1], w["e"] - w["s"])); g = [b0]; i = ws.index(b0)
                if i + 1 < len(ws) and ws[i + 1]["i"] in ks and size(b0["w"] + ws[i + 1]["w"]) <= 11: g.append(ws[i + 1])
                elif i and ws[i - 1]["i"] in ks and size(b0["w"] + ws[i - 1]["w"]) <= 11: g.insert(0, ws[i - 1])
                tx = re.sub(r"[।,]", "", " ".join(w["w"] for w in g)); a, b = g[0]["s"] - .05, min(end, max(g[-1]["e"] + .7, g[0]["s"] + 1.3))
                if size(tx) > 12 or b - a < .9 or not free(a, b): continue
                sc.append({"type": ty, "at": r(g[0], -.05), "until": f"w{g[-1]['i']}e+{round(b - g[-1]['e'], 2):g}", "text": tx, "captions": ty == "behind"})
                if ty == "burst": fx.append({"type": "shake", "at": r(g[0]), "sfx": False})
            elif ty in ("punch", "slam"):
                b0 = kw[0]; a, b = b0["s"], min(end, b0["s"] + (2.2 if pl.get("soft") else 1.3)); 
                if not free(a, b, 0): continue
                pu.append({"at": r(b0, -.03), "until": round(b, 2), "z": 1.42 if ty == "slam" else 1.12 if pl.get("soft") else 1.2, "sfx": False if pl.get("soft") else "whoosh_soft"}); 
                if ty == "slam": fx.append({"type": "shake", "at": r(b0)})
            busy.append((a, b)); turn += not hook; break
    # small things where nothing happens for a while
    every = pl["every"]; side = 0; last_pop = -9
    if pl["small"]:
        t = 0.
        while t < dur:
            ev = sorted([0.] + [a for a, _ in busy] + [b for _, b in busy] + [dur]); nx = min((x for x in ev if x > t + .05), default=dur)
            if any(a - .05 <= t < b for a, b in busy) or nx - t <= every: t = nx; continue
            cand = [w for w in W if t + 1 < w["s"] < min(nx - .8, t + every + 1.2) and free(w["s"], w["s"] + 1.1)]
            ic = next((w for w in cand if "pop" in pl["small"] and icon_for(H.key(w["w"])) and w["s"] - last_pop > 2.4), None); w = ic or max((w for w in cand if w["i"] in ks), key=lambda w: w["e"] - w["s"], default=None) or (cand[0] if cand else None)
            if not w: t = min(nx, t + every); continue
            b = min(w["s"] + 1.7, nx - .1, dur)
            if ic: sc.append({"type": "pop", "at": f"w{w['i']}-0.05", "until": round(b, 2), "icon": icon_for(H.key(w["w"])), "side": ("right", "left")[side % 2], **({"fill": "ink"} if pl.get("pop") == "ink" else {})}); side += 1; last_pop = w["s"]
            else: pu.append({"at": f"w{w['i']}-0.03", "until": round(b, 2), "z": 1.1 if pl.get("soft") else 1.16, "sfx": False})
            busy.append((w["s"] - .05, b)); t = b
    for i, k in enumerate(pl["fx"]):                                                                    # at a cut that opens a strong line, far apart
        c = next((n + 1 for n, x in enumerate(cuts) if any(-.3 < q["s"] - x < .5 for q in strong) and all(abs(x - when(f["at"], W, cuts, dur, "fx")) > 6 for f in fx) and 2 < x < dur - 2), None) if k not in ("shake", "flash") else None
        if c: fx.append({"type": k, "at": f"cut{c}"})
    keep = {k: v for k, v in ed.items() if k in ("color", "ratio", "kind", "music", "tail", "face", "lufs", "voice", "own", "people")}; own = ed.get("own", {}); e = {**keep, **K["edit"], **own, "captions": {**K["edit"].get("captions", {}), **own.get("captions", {}), "key": key}, "strong": [{"from": f"w{q['from']}", "to": f"w{q['to']}", "key": [i for i in q["key"]]} for q in strong], "scenes": sorted(sc, key=lambda s: when(s["at"], W, cuts, dur, "at")), "punch": pu, "fx": fx}
    e.setdefault("font", "anek"); ppl = ed.get("people") or []
    if e.get("kind") == "podcast" and len(ppl) == 2:                                                    # two people: both stay in the picture, one above the other, except while a quote stands
        t = 0.; hold = sorted((when(s["at"], W, cuts, dur, "at"), when(s["until"], W, cuts, dur, "until")) for s in e["scenes"] if s["type"] in BACK)
        for a, b in hold + [(dur + ed.get("tail", 0), 0)]:
            if a - t > 1.5: e["scenes"].append({"type": "duo", "at": round(t, 2), "until": round(a, 2) if a < dur else "end", "a": ppl[0], "b": ppl[1]})
            t = b
        e["scenes"].sort(key=lambda s: when(s["at"], W, cuts, dur, "at"))
    if "y" not in own.get("captions", {}) and e.get("ratio", "9:16") == "9:16":                          # below the chin, also in the closest shot, and above the app's own buttons
        jsave(P(proj, "edit.json"), e); f = resolve(proj, False)["face"]; chin = f[1] + f[2] * .5 * e.get("zoom", {}).get("tight", 1.12); y = e["captions"].get("y", .7); e["captions"]["y"] = round(min(.785, max(y, chin + .045)), 3)
    return e, L

if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("proj"); a.add_argument("--look", action="store_true"); a.add_argument("--again", action="store_true"); a = a.parse_args(); t0 = time.time(); p = a.proj; py = lambda *c: [sys.executable, os.path.join(HERE, c[0]), *c[1:]]
    ed = jload(P(p, "edit.json")); new = lambda x, y: not os.path.exists(P(p, y)) or os.path.exists(P(p, x)) and os.path.getmtime(P(p, x)) > os.path.getmtime(P(p, y))
    if not a.look:
        if any(new(x, "cut.json") for x in ("cuts.txt", "cuts.json", "fixes.txt")):
            print(run(py("cut.py", "apply", p)).stdout.decode()); os.path.exists(P(p, "face.json")) and os.remove(P(p, "face.json"))
        if not os.path.exists(P(p, "face.json")): print(run(py("matte.py", p, "--face")).stdout.decode().strip())
        if a.again or not ed.get("scenes"):
            if not ed.get("color"): die("edit.json needs \"color\": the main colour, like #1E90FF")
            e, L = draft(p, ed); jsave(P(p, "edit.json"), e); print(f"\nHIGHLIGHTS (kind: {e['kind']}). ★ lines get a moment of their own, key words get the colour"); H.show(L); print("\nFIRST PLAN in edit.json:")
            for s in e["scenes"]: print("  ", s["type"], s["at"], "->", s["until"], s.get("text") or s.get("icon") or " / ".join(l["t"] for l in s.get("lines", [])))
            print("  ", len(e["punch"]), "push-ins,", ", ".join(f["type"] + " " + str(f["at"]) for f in e["fx"]) or "no transitions")
        f = jload(P(p, "face.json"))["default"]
        if f[1] - f[2] / 2 < .17: print(f"\nThe head starts {max(0, f[1] - f[2] / 2):.0%} down: little room for words behind it. headroom.py can make room")
    if any(s["type"] in MASKED for s in jload(P(p, "edit.json")).get("scenes", [])): run(py("matte.py", p))
    q = subprocess.Popen(py("check.py", p), stdout=subprocess.PIPE, stderr=subprocess.STDOUT); r = run(py("render.py", p, "--stills", "auto", "--out", P(p, "storyboard.jpg"))); print("\nCHECK"); print("\n".join(x for x in q.communicate()[0].decode(errors="replace").splitlines() if x.startswith(("FAIL", "WARN", "OK", "ERROR")) or "to fix" in x))
    print(f"\n{time.time() - t0:.0f}s. Open {P(p, 'storyboard.jpg')} and look at every picture. Change edit.json, run plan.py {p} --look, then\n  python3 {os.path.join(HERE, 'render.py')} {p} --out {P(p, 'reel.mp4')}")
