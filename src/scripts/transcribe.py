#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Foyzul Islam. Editor Mama, https://github.com/designerfaisal3/editor-mama
"""transcribe.py: Bangla speech -> words with times, free and offline.

  python3 scripts/transcribe.py reels/x                      # words.json + transcript.txt
  python3 scripts/transcribe.py reels/x --second             # also a Whisper reading of every line, to compare when a word looks wrong
  python3 scripts/transcribe.py reels/x --script script.txt  # it was read from a script: take the spelling from it

Main model: the Bangla streaming Zipformer from the sherpa-onnx project (87 MB, fetched once). It gives a time for every
piece of a word, which is what the captions and cuts hang on. It mishears some words, so transcript.txt is a draft to correct.
"""
import argparse, difflib, re
from bre import *

a = argparse.ArgumentParser(); a.add_argument("proj"); a.add_argument("--second", action="store_true"); a.add_argument("--script"); a = a.parse_args()
try: import sherpa_onnx
except ImportError: die("pip install sherpa-onnx")
pcm = run(["ffmpeg", "-v", "error", "-i", P(a.proj, "voice.wav"), "-af", "highpass=f=70,dynaudnorm=f=250:g=15", "-ac", "1", "-ar", "16000", "-f", "f32le", "-"]).stdout
x = np.frombuffer(pcm, np.float32); dur = len(x) / 16000

# where there is voice, from loudness (10 ms steps). Used to pull word edges onto the sound they belong to
raw = np.frombuffer(run(["ffmpeg", "-v", "error", "-i", P(a.proj, "voice.wav"), "-af", "highpass=f=90", "-ac", "1", "-ar", "16000", "-f", "f32le", "-"]).stdout, np.float32)
n = len(raw) // 160; rms = np.sqrt((raw[:n * 160].reshape(n, 160) ** 2).mean(1) + 1e-12); db = 20 * np.log10(rms); db = np.convolve(db, np.ones(3) / 3, "same")
floor, top = np.percentile(db, 8), np.percentile(db, 95); thr = floor + max(6, (top - floor) * .32); on = db > thr
def close(m, gap):                                                       # fill holes shorter than gap steps
    m = m.copy(); i = 0
    while i < len(m):
        if not m[i]:
            j = i
            while j < len(m) and not m[j]: j += 1
            if 0 < i and j < len(m) and j - i < gap: m[i:j] = True
            i = j
        else: i += 1
    return m
on = close(on, 12); e = np.flatnonzero(np.diff(np.r_[0, on.astype(int), 0])); runs = [(s / 100, t / 100) for s, t in zip(e[::2], e[1::2]) if t - s >= 6]

d = model("speech-bn")
r = sherpa_onnx.OnlineRecognizer.from_transducer(tokens=d + "/tokens.txt", encoder=d + "/encoder.onnx", decoder=d + "/decoder.onnx", joiner=d + "/joiner.onnx", num_threads=1, decoding_method="modified_beam_search", max_active_paths=8)
# one phrase at a time: over a whole clip the model can lose a few words after a long pause
phr = []
for q in runs:
    if phr and q[0] - phr[-1][1] < .45 and q[1] - phr[-1][0] < 22: phr[-1][1] = q[1]
    else: phr.append(list(q))
words = []; lost = []; heard = {}
def listen(k):
    p0, p1 = phr[k]; o = max(0, p0 - .15); s = r.create_stream(); s.accept_waveform(16000, np.r_[np.zeros(4800, np.float32), x[int(o * 16000):int((p1 + .2) * 16000)], np.zeros(12800, np.float32)]); s.input_finished()
    while r.is_ready(s): r.decode_stream(s)
    heard[k] = s
from concurrent.futures import ThreadPoolExecutor
with ThreadPoolExecutor(min(8, os.cpu_count() or 2)) as ex: list(ex.map(listen, sorted(range(len(phr)), key=lambda k: phr[k][0] - phr[k][1])))      # every core takes a phrase, the longest first
for k, (p0, p1) in enumerate(phr):
    o = max(0, p0 - .15); s = heard[k]; new = True; k0 = len(words)
    for tok, t in zip(r.tokens(s), r.timestamps(s)):
        t = min(max(0, t - .3) + o, p1)
        if tok.startswith(" "): new = True
        q = tok.strip()
        if not q: continue
        if new: words.append({"w": q, "s": t, "e": t + .08}); new = False
        else: words[-1]["w"] += q; words[-1]["e"] = t + .08
    if len(words) == k0 and p1 - p0 > .5: lost.append((p0, p1))
# token times mark when the model was sure, not the edges of the sound. Move the edges onto the voice
for i, w in enumerate(words):
    nxt = words[i + 1]["s"] if i + 1 < len(words) else dur; rn = min(runs, key=lambda q: 0 if q[0] - .15 <= w["s"] <= q[1] else min(abs(q[0] - w["s"]), abs(q[1] - w["s"]))) if runs else (0, dur)
    prev_e = words[i - 1]["e"] if i else 0
    if i == 0 or words[i - 1].get("_r") != rn: w["s"] = max(prev_e, min(w["s"], rn[0])) if rn[0] < w["s"] + .3 else w["s"]
    w["_r"] = rn; w["e"] = min(nxt, rn[1]) if rn[1] > w["s"] + .05 else min(nxt, w["e"] + .25)
    if w["e"] - w["s"] > 1.4: w["e"] = max(w["s"] + 1.4, 0)
for i, w in enumerate(words): w.pop("_r"); w.update(i=i, s=round(w["s"], 3), e=round(max(w["e"], w["s"] + .06), 3), w=w["w"].replace("\u09af\u09bc", "\u09df").replace("\u09a1\u09bc", "\u09dc").replace("\u09a2\u09bc", "\u09dd"))

# spellings it always gets wrong, and the user's own names and brands (my-words.txt, one per line: what was heard = what is right)
SURE = {"এডিড": "এডিট", "এডিডর": "এডিটর", "লিঙ্ক": "লিংক"}; mine = os.path.join(HOME, "my-words.txt")
if os.path.exists(mine):
    for ln in open(mine, encoding="utf-8-sig"):
        if "=" in ln and not ln.lstrip().startswith("#"): p, q = ln.split("=", 1); SURE[p.strip()] = q.strip()
END = r"(কে|র|এর|ের|টা|টি|তে|ে|য়|গুলো|রা|ও|ই)"
for w in words:
    for p, q in SURE.items():
        m = re.fullmatch(re.escape(p) + END + "?", w["w"]) if p else None
        if m: new = q + (("-" if q[-1:].isascii() and m[1] else "") + (m[1] or "")); print(f"fixed  {w['i']}: {w['w']} -> {new}"); w["w"] = new; break

if a.script:
    key = lambda q: re.sub(r"[^\u0980-\u09ffA-Za-z0-9]", "", q); sw = open(a.script, encoding="utf-8").read().replace("\u09af\u09bc", "\u09df").replace("\u09a1\u09bc", "\u09dc").replace("\u09a2\u09bc", "\u09dd").split(); sw = [q for q in sw if key(q)]; heard = [w["w"] for w in words]; out = []
    for op, i0, i1, j0, j1 in difflib.SequenceMatcher(None, [key(q) for q in heard], [key(q) for q in sw], autojunk=False).get_opcodes():
        if op == "equal": out += [{**words[i], "w": sw[j]} for i, j in zip(range(i0, i1), range(j0, j1))]
        elif op == "replace" and difflib.SequenceMatcher(None, "".join(heard[i0:i1]), "".join(sw[j0:j1])).ratio() > .45:
            # letters of the script are laid along the letters that were heard, so a pause between two lines stays a pause
            H = words[i0:i1]; ends = np.cumsum([len(w["w"]) for w in H]); k = ends[-1] / sum(len(q) for q in sw[j0:j1]); c = 0.
            def at(pos, end):
                n = min(int(np.searchsorted(ends, pos, "left" if end else "right")), len(H) - 1); b = ends[n] - len(H[n]["w"]); return n, H[n]["s"] + (H[n]["e"] - H[n]["s"]) * min(1, max(0, (pos - b) / len(H[n]["w"])))
            for q in sw[j0:j1]:
                (n0, S), (n1, E) = at(c, False), at(c + len(q) * k, True); c += len(q) * k
                for n in range(n0, n1):
                    if H[n + 1]["s"] - H[n]["e"] > .3: S, E = (S, H[n]["e"]) if H[n]["e"] - S >= E - H[n + 1]["s"] else (H[n + 1]["s"], E); break
                S = max(S, out[-1]["e"] if out else 0); out.append({"w": q, "s": round(S, 3), "e": round(max(E, S + .06), 3)})
        elif op != "insert": out += words[i0:i1]                         # said but not in the script (a retake, a filler): keep it as heard
    words = [{**w, "i": i} for i, w in enumerate(out)]

lines, cur = [], []
for w in words:
    if cur and (w["s"] - cur[-1]["e"] > .42 or len(cur) >= 14): lines.append(cur); cur = []
    cur.append(w)
if cur: lines.append(cur)
alt = {}
if a.second:
    m = model("speech-second"); wr = sherpa_onnx.OfflineRecognizer.from_whisper(encoder=m + "/turbo-encoder.int8.onnx", decoder=m + "/turbo-decoder.int8.onnx", tokens=m + "/turbo-tokens.txt", language="bn", num_threads=min(4, os.cpu_count() or 2))
    for k, l in enumerate(lines):
        q = x[int(max(0, l[0]["s"] - .2) * 16000):int((l[-1]["e"] + .25) * 16000)]; st = wr.create_stream(); st.set_option("max_tokens_per_second", "40"); st.accept_waveform(16000, q); wr.decode_stream(st); alt[k] = st.result.text.strip()
jsave(P(a.proj, "words.json"), {"dur": dur, "words": words, "voice": runs})
with open(P(a.proj, "transcript.txt"), "w", encoding="utf-8") as f:
    for k, l in enumerate(lines):
        gap = (lines[k + 1][0]["s"] if k + 1 < len(lines) else dur) - l[-1]["e"]
        f.write(f"[{l[0]['s']:6.2f}-{l[-1]['e']:6.2f}] " + " ".join(f"{w['i']}:{w['w']}" for w in l) + f"   (pause {gap:.1f}s)\n")
        if alt.get(k): f.write(f"                 whisper: {alt[k]}\n")
print(open(P(a.proj, "transcript.txt"), encoding="utf-8").read()); [print(f"WARN  {p0:.1f}-{p1:.1f}s has a voice or noise but no words were read") for p0, p1 in lost]; print(f"{len(words)} words, {dur:.1f}s\nnext: write {P(a.proj, 'fixes.txt')} for misheard words, then  python3 {os.path.join(HERE, 'cut.py')} propose {a.proj}")
