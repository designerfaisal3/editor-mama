#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Foyzul Islam. Editor Mama, https://github.com/designerfaisal3/editor-mama
"""matte.py: find the head, and cut the speaker out wherever text stands behind them.

  python3 scripts/matte.py reels/x --face      # once after cutting: where the head is in every piece (face.json)
  python3 scripts/matte.py reels/x             # after edit.json: masks for the frames under `behind` scenes only

Three small models share the work: YuNet finds the face, PP-HumanSeg says where the person is, MODNet draws the fine edge. None of them watches video, so this
script does: it looks at the whole stretch forwards and backwards, follows the movement, and lets every frame borrow from its neighbours. That is
what stops the edge from flickering.
"""
import argparse, time
from bre import *
os.environ.setdefault("OPENCV_LOG_LEVEL", "ERROR")
import cv2, onnxruntime as ort

a = argparse.ArgumentParser(); a.add_argument("proj"); a.add_argument("--face", action="store_true"); a.add_argument("--all", action="store_true"); a.add_argument("--frames"); a = a.parse_args()
so = ort.SessionOptions(); so.intra_op_num_threads = os.cpu_count() or 2; so.log_severity_level = 3
ses = lambda n: ort.InferenceSession(model(n), so, providers=["CPUExecutionProvider"]); PERSON, EDGE = ses("person.onnx"), ses("edge.onnx"); en = EDGE.get_inputs()[0].name; pn = PERSON.get_inputs()[0].name
chw = lambda q: (q / 127.5 - 1).transpose(2, 0, 1)[None].astype(np.float32)
def person(im):                                                          # rough but steady. The frame and its mirror image, averaged
    q = cv2.resize(im, (192, 192), interpolation=cv2.INTER_AREA); f = lambda z: PERSON.run(None, {pn: chw(z)})[0][0, 1]; return (f(q) + f(q[:, ::-1])[:, ::-1]) / 2
def edge(im): h, w = im.shape[:2]; k = 320 / min(h, w); return EDGE.run(None, {en: chw(cv2.resize(im, (round(w * k / 32) * 32, round(h * k / 32) * 32), interpolation=cv2.INTER_AREA))})[0][0, 0]
def guided(I, p, r, eps): b = lambda q: cv2.blur(q, (2 * r + 1, 2 * r + 1)); mI, mp = b(I), b(p); g = (b(I * p) - mI * mp) / (b(I * I) - mI * mI + eps); return b(g), b(mp - g * mI)
def rough(im, chin=None):
    """where the person is, and the fine model's own answer. Above the chin the fine model may take away background that stuck to the shape, but only
    when the two broadly agree: on busy rooms the fine model alone goes wrong"""
    h, w = im.shape[:2]; k = 384 / max(h, w); sz = (round(w * k), round(h * k)); c = cv2.resize(person(im), sz, interpolation=cv2.INTER_LINEAR); q = edge(im); u = cv2.morphologyEx(cv2.resize(q, sz, interpolation=cv2.INTER_AREA), cv2.MORPH_CLOSE, np.ones((15, 15), np.uint8)); A, B = u > .5, c > .5; iou = (A & B).sum() / max(1, (A | B).sum()); g = float(np.clip((iou - .80) / .07, 0, 1)) * .85
    if chin is not None: g = g * (1 - np.clip((np.arange(sz[1], dtype=np.float32) / sz[1] - chin) / .06 + .5, 0, 1))[:, None]
    return c * (1 - g) + np.minimum(c, u) * g, q, cv2.cvtColor(cv2.resize(im, sz, interpolation=cv2.INTER_AREA), cv2.COLOR_RGB2GRAY)
def settle(C, G):
    n = len(C); d = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_FAST); yy, xx = np.mgrid[0:C[0].shape[0], 0:C[0].shape[1]].astype(np.float32)
    def sweep(order):
        out, p = [None] * n, None
        for i in order:
            q = C[i]
            if p is not None: f = d.calc(G[i], G[p], None); mx, my = xx + f[..., 0], yy + f[..., 1]; wa, wg = (cv2.remap(z, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE) for z in (out[p], G[p])); t = np.exp(-(cv2.blur(cv2.absdiff(wg, G[i]).astype(np.float32), (11, 11)) / 12) ** 2) * .8; q = q * (1 - t) + wa * t
            out[i] = q; p = i
        return out
    return [(x + y) / 2 for x, y in zip(sweep(range(n)), sweep(range(n - 1, -1, -1)))]
def finish(im, c, q):
    h, w = im.shape[:2]; hw, hh = w // 2, h // 2; c = ((c - .5) * 3 + .5).clip(0, 1); F = cv2.cvtColor(im, cv2.COLOR_RGB2GRAY).astype(np.float32) / 255; I = cv2.resize(F, (hw, hh), interpolation=cv2.INTER_AREA); base = cv2.resize(c, (hw, hh), interpolation=cv2.INTER_CUBIC); A, B = guided(I, base, 16, 6e-4); soft = (A * I + B).clip(0, 1); q = cv2.resize(q, (hw, hh), interpolation=cv2.INTER_CUBIC); r = max(6, round(hw * .03)); band = (1 - (cv2.blur(base, (2 * r + 1, 2 * r + 1)) * 2 - 1) ** 2).clip(0, 1)
    k = band * np.exp(-(cv2.blur(np.abs(q - base), (4 * r + 1, 4 * r + 1)) / .22) ** 2); soft = soft * (1 - k) + q * k; A, B = guided(I, soft.astype(np.float32), 5, 2e-4); z = cv2.resize(A, (w, h)) * F + cv2.resize(B, (w, h)); return ((z - .5) * 1.15 + .5).clip(0, 1)
cut = jload(P(a.proj, "cut.json")); bw, bh = cut["base"]

if a.face:
    k = min(1, 540 / min(bw, bh))      # half size is plenty to find a head, and four times as quick
    sz = (round(bw * k / 2) * 2, round(bh * k / 2) * 2); fr = Frames(P(a.proj, cut.get("file", "base.mp4")), sz); out = []; high = []; FACE = cv2.FaceDetectorYN.create("onnx", np.fromfile(model("face.onnx"), np.uint8), np.empty(0, np.uint8), (320, 320), .6)
    want = [np.linspace(p["src"] + 1, p["src"] + p["n"] - 2, min(4, max(3, p["n"] // 30))).astype(int) for p in cut["pieces"]]; frames = fr.some([i for w in want for i in w])
    for w in want:
        got = []
        for _ in w:
            im = next(frames)
            if im is None: continue
            c0, q0, _ = rough(im); q = finish(im, c0, q0) > .5; q = cv2.morphologyEx(q.astype(np.uint8), cv2.MORPH_OPEN, np.ones((13, 13), np.uint8)); n, lab, st, _ = cv2.connectedComponentsWithStats(q)
            if n < 2: continue
            c = 1 + int(st[1:, 4].argmax())
            if st[c, 4] < .02 * q.size: continue
            z = 640 / max(im.shape[:2]); sm = cv2.cvtColor(cv2.resize(im, None, fx=z, fy=z, interpolation=cv2.INTER_AREA), cv2.COLOR_RGB2BGR); FACE.setInputSize((sm.shape[1], sm.shape[0])); fb = FACE.detect(sm)[1]
            if fb is not None:                                           # a face: its box ends at the chin. The hair is what the outline adds above it
                x, y, w, h = max(fb, key=lambda r: r[2] * r[3])[:4] / z; x0, x1 = max(0, int(x - .25 * w)), int(x + 1.25 * w); m = q[:, x0:x1]; r = m.sum(1); chin = min(y + h, sz[1] - 1); top = int(max(y, 0)); stop = max(0, y - .7 * h)
                while top > stop and r[top - 1] > .15 * w: top -= 1
                col = np.flatnonzero(m[top:int(chin)].sum(0) > .1 * h); cx = x0 + (col.min() + col.max()) / 2 if len(col) else x + w / 2
                got.append((float(np.clip(cx, x + .2 * w, x + .8 * w)) / sz[0], (top + chin) / 2 / sz[1], (chin - top) / sz[1])); continue
            rows = (lab == c).sum(1); top = int(np.flatnonzero(rows > .02 * sz[0])[0]) if (rows > .02 * sz[0]).any() else st[c, 1]
            # no face to be seen (turned away, a hand in front): the head is the part before the outline first narrows into the neck
            w = np.convolve(rows[top:top + sz[1] // 2], np.ones(11) / 11, "same"); hw = 0; end = None; y = 12
            while y < len(w) - 12 and not (hw and w[y] < hw * .82): hw = max(hw, w[y]); y += 1
            if y < len(w) - 12:                                          # past the cheeks: follow it down to the narrowest point
                lo = y
                while y < len(w) - 12 and w[y] < w[lo] * 1.12: lo = y if w[y] < w[lo] else lo; y += 1
                end = next(q for q in range(lo + 1) if q > hw * .5 and w[q] <= w[lo] * 1.07)
            if end is None or end > hw * 1.8: hw = float(np.median(w[6:max(12, int(.10 * sz[1]))])); end = int(hw * 1.3)      # scarf, long hair, no visible neck
            end = min(end, int(hw * 1.7)); col = np.flatnonzero((lab[top:top + max(4, end)] == c).any(0)); got.append(((col.min() + col.max()) / 2 / sz[0], (top + end / 2) / sz[1], end / sz[1]))
        out.append([round(float(np.median([g[j] for g in got])), 4) for j in range(3)] if got else None); high.append(round(float(min(g[1] - g[2] / 2 for g in got)), 4) if got else None)
    ok = [o for o in out if o]
    if not ok: print("WARN  no person found: using the middle of the frame. Set \"face\": [x, y, height] in edit.json (0-1) if the framing is off."); ok = [[.5, .34, .24]]
    d = [round(float(np.median([o[j] for o in ok])), 4) for j in range(3)]; jsave(P(a.proj, "face.json"), {"default": d, "pieces": [o or d for o in out], "high": [d[1] - d[2] / 2 if q is None else q for q in high]}); print(f"head at x={d[0]:.2f} y={d[1]:.2f}, {d[2] * 100:.0f}% of the frame high ({len(ok)} of {len(out)} pieces)"); raise SystemExit

src = [i for p in cut["pieces"] for i in range(p["src"], p["src"] + p["n"])]; need = set(src) if a.all else set(map(int, a.frames.split(","))) if a.frames else set()      # --all and --frames are for wall.py
for s in [] if need else resolve(a.proj)["scenes"]:
    if s["type"] in MASKED or s.get("order") == "mask": need |= {src[min(f, len(src) - 1)] for f in range(int(s["s"] * FPS), min(len(src), int(s["e"] * FPS) + 2))}
D = P(a.proj, "matte"); os.path.isdir(D) or os.makedirs(P(D, "plain")); need = sorted(i for i in need if not os.path.exists(P(D, f"{i}.png")))
if not need: print("masks: nothing new to do"); raise SystemExit
k = min(1, 1080 / min(bw, bh)); sz = (round(bw * k / 2) * 2, round(bh * k / 2) * 2); fr = Frames(P(a.proj, cut.get("file", "base.mp4")), sz); fr2 = Frames(P(a.proj, cut.get("file", "base.mp4")), sz); t0 = time.time(); done = 0
faces = jload(P(a.proj, "face.json"), {"pieces": [], "default": [.5, .36, .26]}); piece = {f: n for n, p in enumerate(cut["pieces"]) for f in range(p["src"], p["src"] + p["n"])}; runs = []
for i in need:                                                              # one stretch of neighbouring frames from one piece at a time
    if runs and i == runs[-1][-1] + 1 and piece.get(i) == piece.get(runs[-1][-1]) and len(runs[-1]) < 240: runs[-1].append(i)
    else: runs.append([i])
for r in runs:
    f = faces["pieces"][piece[r[0]]] if piece.get(r[0], 99999) < len(faces["pieces"]) else faces["default"]; C, Q, G = zip(*(rough(fr.get(i), f[1] + f[2] / 2) for i in r)); C = settle(C, G)
    for i, c, q in zip(r, C, Q): imw(P(D, f"{i}.png"), (finish(fr2.get(i), c, q) * 255 + .5).astype(np.uint8), [cv2.IMWRITE_PNG_COMPRESSION, 1]); done += 1
    print(f"{done} of {len(need)} masks, {time.time() - t0:.0f}s", flush=True)
