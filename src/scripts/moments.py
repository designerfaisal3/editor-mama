#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Foyzul Islam. Editor Mama, https://github.com/designerfaisal3/editor-mama
"""moments.py: for clips that are moments, not a talk (family, travel, events, behind the scenes).

  python3 scripts/moments.py reels/x        # reads reels/x/moments.json and the base clip from new_reel.py

You pick the shots by eye (time in the clip) and how each one sits in the frame. It builds the assembled picture and sound, and the same cut.json the
rest of the tools use, so captions, scenes, transitions, sound and check.py all work as usual.

moments.json: {"ground": "paper", "shots": [
  {"at": 5.45, "len": 1.9, "view": "full",  "push": [1, 1.06], "focus": [0.6, 0.4]},
  {"at": 12.0, "len": 2.5, "view": "split", "turn": 90, "top": [x, y, w], "bottom": [x, y, w]},        two people from one wide shot
  {"at": 19.4, "len": 2.5, "view": "frame", "turn": 90, "box": [x, y, w, h], "y": 0.5},               a rounded picture on a plain ground
  {"at": 92.3, "len": 2.0, "speed": 0.6, "db": -6, "cap_y": 0.13, "head": [0.5, 0.42, 0.3]}],
 "words": [[1.45, 1.95, "হ্যালো,"], ...]}      times in the clip, so words follow their shot
sound always runs at normal speed from "at", or from "sound_at". "bounce": true plays the shot forward and back, for a calm ending.
turn: 90 stands a sideways shot up (head pointing right), -90 the other way. Boxes are pixels of the turned picture; a box may be a list of [second, x, y, w] to follow.
"""
import argparse, wave
from bre import *
import cv2
a = argparse.ArgumentParser(); a.add_argument("proj"); a.add_argument("--sheet", help="only draw the middle of every shot into this picture"); a = a.parse_args(); ready(a.proj); J = jload(P(a.proj, "moments.json")); ed = jload(P(a.proj, "edit.json")); W, H = SIZES[ed.get("ratio", "9:16")]; T = theme(ed["color"]); src = P(a.proj, "base.mp4"); GAP = 12
from bre import _rgb
gc = np.array([round(c * 255) for c in _rgb(T[J.get("ground", "paper")])], np.uint8)
fr = Frames(src); TURN = {90: cv2.ROTATE_90_COUNTERCLOCKWISE, -90: cv2.ROTATE_90_CLOCKWISE, 180: cv2.ROTATE_180}
def box(b, t):
    if not isinstance(b[0], (list, tuple)): return b
    q = np.array(b, float); k = np.clip(t, q[0, 0], q[-1, 0]); i = min(max(0, int(np.searchsorted(q[:, 0], k)) - 1), len(q) - 2); u = (k - q[i, 0]) / max(1e-6, q[i + 1, 0] - q[i, 0]); u = u * u * (3 - 2 * u); return (q[i, 1:] * (1 - u) + q[i + 1, 1:] * u).tolist()
def cell(im, b, w, h, z, f=(.5, .5)):
    x, y, bw = b[:3]; bh = bw * h / w; nw, nh = bw / z, bh / z; x += (bw - nw) * f[0]; y += (bh - nh) * f[1]; x = min(max(0, x), max(0, im.shape[1] - nw)); y = min(max(0, y), max(0, im.shape[0] - nh)); s = w / nw
    return cv2.warpAffine(im, np.array([[s, 0, -x * s], [0, s, -y * s]]), (w, h), flags=cv2.INTER_CUBIC if s > 1.05 else cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
def rounded(dst, q, x, y, r):
    h, w = q.shape[:2]; g = np.arange(r) + .5; d = np.hypot(r - g[None], r - g[:, None]); c = (r - d + .5).clip(0, 1)[..., None]; roi = dst[y:y + h, x:x + w]; q = q.copy()
    for sy, sx, k in ((slice(0, r), slice(0, r), c), (slice(0, r), slice(w - r, w), c[:, ::-1]), (slice(h - r, h), slice(0, r), c[::-1]), (slice(h - r, h), slice(w - r, w), c[::-1, ::-1])): q[sy, sx] = (q[sy, sx] * k + roi[sy, sx] * (1 - k)).astype(np.uint8)
    roi[:] = q
def grab(s, t):
    i = t * FPS; i0 = int(i); f = i - i0; im = fr.get(i0)
    if s.get("speed", 1) != 1 and f > .02: im = cv2.addWeighted(im, 1 - f, fr.get(i0 + 1), f, 0)
    return cv2.rotate(im, TURN[s["turn"]]) if s.get("turn") else im
def draw(s, k, n):
    u = k / max(1, n - 1); q = k / FPS * s.get("speed", 1)
    if s.get("bounce"): m = n / FPS * s.get("speed", 1) / 2; q = m - abs(q - m); q = q if q < m - .12 else m - .06 - (m - q) ** 2 / .24      # forward, then back, easing round the turn
    t = s["at"] + q; im = grab(s, t); p = s.get("push", [1, 1.05]); z = p[0] + (p[1] - p[0]) * u; v = s.get("view", "full")
    if v == "split":
        h = (H - GAP) // 2; out = np.empty((H, W, 3), np.uint8); out[:] = gc; out[:h] = cell(im, box(s["top"], t), W, h, z); out[H - h:] = cell(im, box(s["bottom"], t), W, h, z); return out
    if v == "frame":
        b = box(s["box"], t); w = round(W * .91); h = round(w * b[3] / b[2]); out = np.empty((H, W, 3), np.uint8); out[:] = gc; rounded(out, cell(im, b, w, h, z, s.get("focus", (.5, .5))), (W - w) // 2, round(H * s.get("y", .5) - h / 2), 56); return out
    if "box" in s: return cell(im, box(s["box"], t), W, H, z, s.get("focus", (.5, .5)))
    ih, iw = im.shape[:2]; bw = min(iw, ih * W / H); return cell(im, [(iw - bw) / 2, (ih - bw * H / W) / 2, bw], W, H, z, s.get("focus", (.5, .4)))
S = J["shots"]; edges = [0]; acc = 0.
for s in S: acc += s["len"]; edges.append(round(acc * FPS))                   # rounded on the running total, so cuts stay on the beat
if a.sheet:
    th = [cv2.resize(draw(s, (edges[i + 1] - edges[i]) // 2, edges[i + 1] - edges[i]), (270, round(270 * H / W)), interpolation=cv2.INTER_AREA) for i, s in enumerate(S)]; c = 6
    while len(th) % c: th.append(np.zeros_like(th[0]))
    imw(a.sheet, cv2.cvtColor(np.vstack([np.hstack(th[i:i + c]) for i in range(0, len(th), c)]), cv2.COLOR_RGB2BGR)); print(a.sheet); raise SystemExit
out = P(a.proj, "base_cut.mp4"); e = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-c:v", "libx264", "-preset", "veryfast", "-crf", "13", "-g", "15", "-bf", "0", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv", out], stdin=subprocess.PIPE)
w = wave.open(P(a.proj, "voice.wav")); sr = w.getframerate(); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32); y = np.zeros(edges[-1] * sr // FPS + sr, np.float32); fd = int(.03 * sr); r = np.sin(np.linspace(0, np.pi / 2, fd)); nw, heads = [], []
for i, s in enumerate(S):
    n = edges[i + 1] - edges[i]; t0 = edges[i] / FPS
    for k in range(n): e.stdin.write(draw(s, k, n).tobytes())
    A0 = s.get("sound_at", s["at"]); A = int(A0 * sr); q = x[A:A + n * sr // FPS + fd].copy(); q *= 10 ** (s.get("db", 0) / 20); q[:fd] *= r; q[-fd:] *= r[::-1]; o = edges[i] * sr // FPS; y[o:o + len(q)] += q; heads.append(s.get("head"))
    for ws, we, tx in J.get("words", []):
        if A0 - .02 <= ws < A0 + n / FPS - .05: nw.append({"i": len(nw), "w": tx, "s": round(t0 + max(0, ws - A0), 3), "e": round(min(edges[i + 1] / FPS, t0 + we - A0), 3), "piece": i})
e.stdin.close(); e.wait(); y = y[:edges[-1] * sr // FPS].clip(-32768, 32767).astype(np.int16); w = wave.open(P(a.proj, "voice_cut.wav"), "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(y.tobytes()); w.close()
jsave(P(a.proj, "cut.json"), {"fps": FPS, "dur": round(edges[-1] / FPS, 4), "file": "base_cut.mp4", "base": [W, H], "pieces": [{"src": edges[i], "n": edges[i + 1] - edges[i], "view": s.get("view", "full"), "cap_y": s.get("cap_y", {"split": .5, "frame": .82}.get(s.get("view")))} for i, s in enumerate(S)], "cuts": [round(q / FPS, 4) for q in edges[1:-1]], "words": nw})
jsave(P(a.proj, "face.json"), {"default": [.5, .4, .28], "pieces": [h or [.5, .4, .28] for h in heads]}); import shutil; shutil.rmtree(P(a.proj, "matte"), ignore_errors=True)
print(f"{edges[-1] / FPS:.1f}s in {len(S)} shots"); [print((f"cut{i:<3}" if i else "start ") + f" {edges[i] / FPS:6.2f}s  {s.get('view', 'full'):6}" + " ".join(f"w{q['i']}:{q['w']}" for q in nw if q["piece"] == i)) for i, s in enumerate(S)]
