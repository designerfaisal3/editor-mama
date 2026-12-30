#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Foyzul Islam. Editor Mama, https://github.com/designerfaisal3/editor-mama
"""render.py: speaker video + graphics + transitions + sound -> MP4.

  python3 scripts/render.py reels/x --out reels/x/draft.mp4            # everything, sound included
  python3 scripts/render.py reels/x --out a.mp4 --from 4 --to 7        # one stretch, to check a change
  python3 scripts/render.py reels/x --stills 0.6,2.4,5.1 --out s.jpg   # a contact sheet, seconds instead of minutes
  python3 scripts/render.py reels/x --stills auto --out s.jpg          # it picks the moments itself: every scene, and the strongest lines
  python3 scripts/render.py reels/x --out d.mp4 --draft                # half size, about three times as quick, to watch the movement
  python3 scripts/render.py reels/x --out a.mp4 --mb 28                # keep the file under a size

The reel is drawn in stretches of two seconds, and every finished stretch is kept in reels/x/.cache. After a change only the stretches that look different are
drawn again, so a correction takes seconds.
"""
import argparse, hashlib, math, queue, shutil, tempfile, threading, time
from multiprocessing import Process, Queue
from bre import *
import cv2
cv2.setNumThreads(1)

READY = {}
def over(dst, im, box, mul=None):
    """lay a picture with see-through parts over dst. The work for one picture is kept, because most pictures stay for many frames"""
    x, y, w, h = box; im = im[:dst.shape[0] - y, :dst.shape[1] - x]
    if mul is None:
        n = (im.ctypes.data, im.shape); c = READY.get(n)
        if not c:
            al = im[..., 3]; rows, cols = np.flatnonzero(cv2.reduce(al, 1, cv2.REDUCE_MAX)), np.flatnonzero(cv2.reduce(al, 0, cv2.REDUCE_MAX))
            if not len(rows): return
            r = slice(rows[0], rows[-1] + 1), slice(cols[0], cols[-1] + 1); al = al[r]; full = al.min() == 255; a3 = None if full else cv2.merge([al, al, al])
            if len(READY) > 40: READY.clear()
            c = READY[n] = (n, r, im[r][..., :3].copy() if full else cv2.multiply(im[r][..., :3], a3, scale=1 / 255), None if full else 255 - a3, im)
        _, (r0, r1), pre, inv, _ = c; roi = dst[y + r0.start:y + r0.stop, x + r1.start:x + r1.stop]
        if inv is None: roi[:] = pre
        else: roi[:] = cv2.add(cv2.multiply(roi, inv, scale=1 / 255), pre)
        return
    roi = dst[y:y + h, x:x + w]; al = cv2.multiply(im[..., 3], mul[y:y + h, x:x + w], scale=1 / 255); a3 = cv2.merge([al, al, al]); roi[:] = cv2.add(cv2.multiply(roi, 255 - a3, scale=1 / 255), cv2.multiply(im[..., :3], a3, scale=1 / 255))
def shrink(st, k):
    """the same frame, k times as big: for a quick draft"""
    if k == 1: return st
    f = lambda q, ks: {**q, **{x: q[x] * k for x in ks if x in q}}; st = {**st, "video": f(st["video"], "xywhr")}
    if st["media"]: st["media"] = f(st["media"], "xywhr")
    for n in ("back", "front"):
        if st[n]: st[n] = {**st[n], "box": [round(q * k) for q in st[n]["box"]]}
    return st

# a grade is a starting point; contrast, sat, bright, lift, cool, edge and shade in `look` overrule it
GRADE = {"clean": {"contrast": 1.04, "sat": 1.05}, "cool": {"contrast": 1.06, "sat": 1.02, "cool": .7, "edge": .22}, "warm": {"contrast": 1.05, "sat": .98, "cool": -.55, "edge": .3}, "loud": {"contrast": 1.10, "sat": 1.2}, "film": {"contrast": 1.05, "sat": .86, "lift": .035, "cool": -.35, "edge": .42}}

class Comp:
    def __init__(self, proj, plan, live=True, k=1):
        self.proj, self.pl, self.k = proj, plan, k; self.W, self.H = round(plan["w"] * k), round(plan["h"] * k); self.ov = Overlay(proj, plan, k) if live else None; self.fr = Frames(P(proj, plan["file"]), None if k == 1 else tuple(round(q * k / 2) * 2 for q in plan["base"])); self.shades = {}; self.media = {}; self.prev = {}; self.U = min(self.W, self.H) / 1080
        self.src = [i for p in plan["pieces"] for i in range(p["src"], p["src"] + p["n"])]; self.N = round(plan["dur"] * FPS); lk = plan["look"]; self.lut = self.sat = None
        g = {**GRADE.get(lk.get("grade", ""), {}), **lk}; v = np.arange(256) / 255; c = ((v - .5) * g.get("contrast", 1) + .5 + g.get("bright", 0)).clip(0, 1); lift, cool = g.get("lift", 0), g.get("cool", 0)
        # split tone: the shadows lean one way and the light the other, so skin in the middle hardly moves
        tone = [(c * (1 - lift) + lift + sgn * cool * ((1 - c) ** 2 * .10 - c ** 2 * .05)).clip(0, 1) for sgn in (-1, 0, 1)]
        if any(g.get(k) for k in ("lift", "cool", "bright")) or g.get("contrast", 1) != 1: self.lut = (np.stack(tone, 1) * 255 + .5).astype(np.uint8)[None]
        if g.get("sat", 1) != 1: k = g["sat"]; q = np.array([.2126, .7152, .0722]); self.sat = (np.eye(3) * k + (1 - k) * np.tile(q, (3, 1))).astype(np.float32)
        self.shade = None      # look.shade: the lower part goes a little darker, so white captions stay readable on a light shirt. look.edge: the corners fall off
        if g.get("shade") or g.get("edge"):
            y, x = np.linspace(0, 1, self.fr.h, dtype=np.float32), np.linspace(-1, 1, self.fr.w, dtype=np.float32); q = lambda a, b: (lambda k: k * k * (3 - 2 * k))(((y - a) / (b - a)).clip(0, 1)); m = (1 - float(g.get("shade", 0)) * q(.44, .70))[:, None] * (1 - float(g.get("edge", 0)) * ((x[None] ** 2 * .8 + (y[:, None] * 2 - 1) ** 2 * .7) / 1.5) ** 1.5); self.shade = np.repeat(m[:, :, None], 3, 2)
        yy, xx = np.mgrid[0:self.H // 4, 0:self.W // 4].astype(np.float32); self.gx, self.gy = xx * 4 + 1.5, yy * 4 + 1.5

    # where the speaker sits: rectangle in the frame, how tight, centred on the head
    def fit(self, bw, bh, v, fx, fy, anchor):
        a = v["w"] / v["h"]; cw = min(bw, bh * a) / v["z"]; ch = cw / a; x0 = min(max(fx * bw - cw / 2, 0), bw - cw); y0 = min(max(fy * bh - ch * anchor, 0), bh - ch); s = v["w"] / cw
        return np.array([[s, 0, v["x"] - x0 * s], [0, s, v["y"] - y0 * s]], np.float64)
    def place(self, dst, im, M, v, op=1.):
        """draw `im` through M into v's rounded rectangle on dst"""
        x0, y0 = max(0, round(v["x"])), max(0, round(v["y"])); x1, y1 = min(self.W, round(v["x"] + v["w"])), min(self.H, round(v["y"] + v["h"])); w, h = x1 - x0, y1 - y0
        if w < 2 or h < 2: return
        m = M.copy(); m[0, 2] -= x0; m[1, 2] -= y0; q = cv2.warpAffine(im, m, (w, h), flags=cv2.INTER_AREA if M[0, 0] < .6 else cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); roi = dst[y0:y1, x0:x1]; r = int(min(v["r"], w / 2, h / 2))
        if op < .999: q = cv2.addWeighted(q, op, roi, 1 - op, 0)
        if r > 1:
            g = np.arange(r, dtype=np.float32) + .5; d = np.hypot(r - g[None], r - g[:, None]); c = (r - d + .5).clip(0, 1)[..., None]
            for sy, sx, k in ((slice(0, r), slice(0, r), c), (slice(0, r), slice(w - r, w), c[:, ::-1]), (slice(h - r, h), slice(0, r), c[::-1]), (slice(h - r, h), slice(w - r, w), c[::-1, ::-1])): q[sy, sx] = (q[sy, sx] * k + roi[sy, sx] * (1 - k) + .5).astype(np.uint8)
        roi[:] = q
    def med(self, m):
        f = m["src"]
        if f not in self.media:
            if f.lower().endswith((".jpg", ".jpeg", ".png", ".webp")):
                im = imr(f); im = cv2.cvtColor(im, cv2.COLOR_BGR2RGB) if im is not None else die(f"can't open {f}"); k = min(1, max(self.W / im.shape[1], self.H / im.shape[0]) * 1.2); self.media[f] = cv2.resize(im, None, fx=k, fy=k, interpolation=cv2.INTER_AREA) if k < 1 else im
            else: self.media[f] = Frames(f, base=False)
        q = self.media[f]; return q if isinstance(q, np.ndarray) else q.get(int(round(m["t"] * FPS)))
    def draw_media(self, dst, m):
        im = self.med(m)
        if m.get("grade"): im = cv2.LUT(im, self.lut) if self.lut is not None else im; im = cv2.transform(im, self.sat) if self.sat is not None else im      # the second person comes from the same clip
        self.place(dst, im, self.fit(im.shape[1], im.shape[0], m, m.get("fx", .5) + m.get("dx", 0), m.get("fy", .5), .5), m, m.get("op", 1))

    def look(self, i):
        """the overlay of frame i: what the page says, and its two pictures"""
        st = self.ov.seek(i / FPS); return shrink(st, self.k), *(self.ov.grab(k, st[k]) if st[k] else None for k in ("back", "front"))
    def clean(self, i, st, back, img=None):
        """frame i before any transition: speaker, graphics around them, b-roll"""
        v = st["video"]; b = st["back"]; W, H = self.W, self.H; gi = self.src[min(i, len(self.src) - 1)]; img = self.fr.get(gi) if img is None else img
        if self.lut is not None: img = cv2.LUT(img, self.lut)
        if self.sat is not None: img = cv2.transform(img, self.sat)
        if self.shade is not None:
            k = round((1 - float(st.get("plain") or 0)) * 16)      # a custom scene may ask for the clip as it is: st.plain = 1
            if k > 0:
                if k not in self.shades: self.shades[k] = ((1 - (1 - self.shade) * k / 16) * 255).astype(np.uint8)
                img = cv2.multiply(img, self.shades[k], scale=1 / 255)
        M = self.fit(self.fr.w, self.fr.h, v, v["fx"], v["fy"], .40 - .03 * v.get("tight", 0)); dst = np.zeros((H, W, 3), np.uint8)
        if st["order"] == "under":
            over(dst, back, b["box"]); self.place(dst, img, M, v)
            if st["media"]: self.draw_media(dst, st["media"])
            return dst
        if st.get("mediaFirst"): self.draw_media(dst, st["media"])
        else: self.place(dst, img, M, v if st.get("card") else {**v, "x": 0, "y": 0, "w": W, "h": H, "r": 0})
        if back is not None:
            mul = None
            if st["order"] == "mask":
                f = P(self.proj, "matte", f"{gi}.png"); m = imr(f, cv2.IMREAD_GRAYSCALE)
                if m is None: die(f"no mask for frame {gi}: run matte.py again (cuts or `behind` scenes changed)")
                k = self.fr.w / m.shape[1]; m = cv2.warpAffine(m, np.array([[M[0, 0] * k, 0, M[0, 2]], [0, M[1, 1] * k, M[1, 2]]]), (W, H), flags=cv2.INTER_LINEAR); m = cv2.LUT(m, ((np.arange(256) / 255 - .5) * 1.25 + .5).clip(0, 1).__mul__(255).astype(np.uint8)); mul = 255 - m
                # the person throws a soft shadow on the letters: this is what sells the depth
                sh = cv2.blur(cv2.blur(cv2.resize(m, (W // 8, H // 8), interpolation=cv2.INTER_AREA), (9, 9)), (9, 9)); sh = cv2.resize(sh, (W, H), interpolation=cv2.INTER_LINEAR); x, y, w, h = b["box"]; dk = cv2.LUT(sh[y:y + h, x:x + w], (255 - np.arange(256) * .42).astype(np.uint8)); back = back.copy(); back[..., :3] = cv2.multiply(back[..., :3], cv2.merge([dk] * 3), scale=1 / 255)
            over(dst, back, b["box"], mul)
            if st.get("outline") and mul is not None: r = max(1, round(st["outline"] * self.k)); ring = cv2.multiply(cv2.blur(cv2.dilate(255 - mul, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))), (3, 3)), mul, scale=1 / 255); w3 = cv2.merge([ring] * 3); dst[:] = cv2.add(cv2.multiply(dst, 255 - w3, scale=1 / 255), w3)
        if st["media"] and not st.get("mediaFirst"): self.draw_media(dst, st["media"])
        return dst

    # ---- transitions ---------------------------------------------------------------------------------------------------------------
    def before(self, f):
        k = round(f["t"], 4)
        if k not in self.prev: i = last(f); st, back, _ = self.look(i); self.prev[k] = self.clean(i, st, back)
        return self.prev[k]
    def puddle(self, img, f, t):
        """a drop lands: rings run outward from a point and the new shot is inside them"""
        k = (t - f["t"]) / (f["e"] - f["t"]); old = self.before(f); cx, cy = (f["x"] * self.W, f["y"] * self.H) if "x" in f else (self.pl["face"][0] * self.W, self.pl["face"][1] * self.H); dx, dy = self.gx - cx, self.gy - cy; r = np.sqrt(dx * dx + dy * dy) + 1e-3
        U = self.U; far = float(r.max()); R = (1 - (1 - k) ** 1.7) * (far + 220 * U); q = r - R; lam = 210 * U; env = np.exp(-(q / (300 * U)) ** 2) * (q < 90 * U) + .35 * np.exp(-((q + 420 * U) / (300 * U)) ** 2); A = 44 * U * (1 - k) ** .7 * float(f.get("strength", 1)); ph = 2 * np.pi * q / lam; d = A * np.sin(ph) * env
        big = lambda m: cv2.resize(m.astype(np.float32), (self.W, self.H), interpolation=cv2.INTER_LINEAR); X, Y = big(self.gx + dx / r * d), big(self.gy + dy / r * d); a = cv2.remap(img, X, Y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101); b = cv2.remap(old, X, Y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
        m = big(((R - r) / (34 * U) + .5).clip(0, 1)); out = cv2.blendLinear(a, b, m, 1 - m); li = np.cos(ph) * env * (1 - k) ** .6; up, dn = big((li.clip(0, 1) ** 2 * 78)).astype(np.uint8), big((-li).clip(0, 1) * 34).astype(np.uint8)
        return cv2.subtract(cv2.add(out, cv2.merge([up] * 3)), cv2.merge([dn] * 3))
    def whip(self, img, f, t):
        sgn = -1 if f.get("dir", "left") == "left" else 1; W = self.W
        if t < f["t"]: u = (t - f["s"]) / (f["t"] - f["s"]); off = W * .55 * u ** 2.4; vel = u ** 1.6
        else: u = (t - f["t"]) / (f["e"] - f["t"]); off = -W * .45 * (1 - u) ** 3; vel = (1 - u) ** 2
        q = cv2.warpAffine(img, np.array([[1, 0, sgn * off], [0, 1, 0]], np.float64), (W, self.H), borderMode=cv2.BORDER_REFLECT_101); n = int(vel * 210 * self.U) | 1; return cv2.blur(cv2.blur(q, (n, 1)), (max(1, n // 2) | 1, 1)) if n > 2 else q
    def shake(self, img, f, t):
        u = t - f["t"]; d = math.exp(-7.5 * u) * float(f.get("strength", 1)); A = 34 * self.U * d; dx = A * math.sin(u * 61 + 1.1); dy = A * .8 * math.sin(u * 73 + .3); rot = 1.1 * d * math.sin(u * 52); M = cv2.getRotationMatrix2D((self.W / 2, self.H / 2), rot, 1 + .05 * d); M[0, 2] += dx; M[1, 2] += dy
        return cv2.warpAffine(img, M, (self.W, self.H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
    def leak(self, img, f, t):
        u = (t - f["s"]) / (f["e"] - f["s"]); g = math.sin(math.pi * u) ** 1.3 * .72 * float(f.get("strength", 1)); x, y = self.gx[::2, ::2] / self.W, self.gy[::2, ::2] / self.H; m = np.array(_rgb(self.pl["theme"]["main"])) * 255; warm = np.array([255, 150, 60.]); L = np.zeros(x.shape + (3,), np.float32)
        for cx, cy, sx, sy, c, p in ((-.12 + .5 * u, .2, .36, .5, warm, 1.), (1.12 - .45 * u, .8, .34, .42, warm * .5 + m * .5, .9), (-.1 + 1.2 * u, .5, .13, 1.1, np.array([255, 214, 170.]), .42)): L += (np.exp(-((x - cx) / sx) ** 2 - ((y - cy) / sy) ** 2) * p)[..., None].astype(np.float32) * c.astype(np.float32)
        L = cv2.resize((L * g).clip(0, 255), (self.W, self.H), interpolation=cv2.INTER_CUBIC).clip(0, 255).astype(np.uint8); return 255 - cv2.multiply(255 - img, 255 - L, scale=1 / 255)
    def flash(self, img, f, t): k = max(0, 1 - (t - f["t"]) / (f["e"] - f["t"])) ** 2 * .75; return cv2.addWeighted(img, 1 - k, np.full_like(img, 255), k, 0)

    def frame(self, i, got=None, src=None):
        t = i / FPS; act = [f for f in self.pl["fx"] if f["s"] - 1e-6 <= t < f["e"]]
        for f in act:
            if f["type"] == "puddle" and t >= f["t"]: self.before(f)
        st, back, front = got or self.look(i); img = self.clean(i, st, back, src)
        for f in self.pl["fx"]:
            if f["type"] == "puddle" and last(f) == i: self.prev[round(f["t"], 4)] = img.copy()      # the next frame needs this one
        for f in act:
            if f["type"] in ("puddle", "whip", "shake") and (f["type"] == "whip" or t >= f["t"]): img = getattr(self, f["type"])(img, f, t)
        for im, box in front if isinstance(front, list) else [(front, st["front"]["box"])] if front is not None else []: over(img, im, box)
        for f in act:
            if f["type"] in ("leak", "flash") and (f["type"] == "leak" or t >= f["t"]): img = getattr(self, f["type"])(img, f, t)
        return img

def last(f): return max(0, math.ceil(f["t"] * FPS - 1e-6) - 1)      # the frame just before a transition lands
from bre import _rgb
def enc(path, W, H, crf): return subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-c:v", "libx264", "-preset", "veryfast", "-crf", str(crf), "-bf", "0", "-g", "30", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", path], stdin=subprocess.PIPE)

# ---- three things at once: the page is captured, the clip is read, and the frames are put together --------------------------------------
def behind(fn, size):
    """run a generator in the background, a few results ahead. An error comes out where the result was expected"""
    q = queue.Queue(size)
    def go():
        try:
            for x in fn(): q.put((x, None))
        except BaseException as e: q.put((None, e))
    threading.Thread(target=go, daemon=True).start()
    def take():
        x, e = q.get()
        if e: raise e
        return x
    return take
class Files:
    """everything outside the plan that changes how a frame looks"""
    def __init__(self, proj, plan, crf):
        self.proj, self.pl = proj, plan; self.src = [i for p in plan["pieces"] for i in range(p["src"], p["src"] + p["n"])]; self.st = {}; h = hashlib.sha256(f"{crf} 1".encode())
        for f in [os.path.join(SKILL, "engine", x) for x in ("engine.js", "scenes.js", "kinds.js", "overlay.html")] + [os.path.abspath(__file__), P(proj, "custom.js")]:
            if os.path.exists(f): h.update(open(f, "rb").read())
        h.update(json.dumps([{k: plan.get(k) for k in ("w", "h", "theme", "font", "look", "face", "file", "base", "kind")}, {k: v for k, v in plan["captions"].items() if k != "key"}, self.stat(P(proj, plan["file"]))]).encode()); self.base = h.digest()
    def stat(self, f):
        if f not in self.st: self.st[f] = (lambda q: [q.st_size, q.st_mtime_ns])(os.stat(f)) if os.path.exists(f) else 0
        return self.st[f]
    def name(self, a, b, groups):
        """a name that is the same only when every frame from a to b would come out the same"""
        p, t0, t1 = self.pl, a / FPS, b / FPS; key = set(p["captions"].get("key", [])); near = lambda q, m=.7, s="s", e="e": q[s] < t1 + m and q[e] > t0 - m; sc = [q for q in p["scenes"] if near(q)]; src = self.src[a:b]
        d = [a, b, src[:1], [i for i, j in zip(src[1:], src) if i != j + 1], src[-1:], sc, [q for q in p["fx"] if near(q, .1)], [q for q in p["shots"] if near(q, 0)], [q for q in p["punches"] if q["s"] < t1 and q["e"] + 3 > t0], [[g, [w[3] in key for w in g[3]]] for g in groups if g[0] < t1 + .1 and g[1] > t0 - .1], [w for w in p["words"] if w["s"] < t1 + 4 and w["e"] > t0 - 4] if sc else 0, p.get("env", [])[max(0, a - 80):b]]
        d.append([self.stat(q[k]) for q in sc for k in ("src",) if q.get(k)])
        if any(q["type"] in MASKED or q.get("order") == "mask" for q in sc): d.append([self.stat(P(self.proj, "matte", f"{i}.png")) for i in src[::5]])
        return hashlib.sha256(self.base + json.dumps(d, sort_keys=True, default=str).encode()).hexdigest()[:24]

def work(proj, plan, todo, crf, box, back, size):
    """one worker: takes two-second stretches until there are none left"""
    c = Comp(proj, plan, live=False, k=size); fs = Files(proj, plan, (crf, size)); plan_q, src_q = queue.Queue(2), queue.Queue(2); T = {"wait": 0.}
    def jobs(ov):
        while True:
            z = todo.get()
            if z is None: plan_q.put(None); src_q.put(None); return
            a, b = z; f = P(box, fs.name(a, b, ov.groups) + ".mp4")
            if os.path.exists(f): back.put((a, f, 0)); continue
            # a stretch that starts inside a drop transition also needs the frame before it
            pre = [last(q) for q in plan["fx"] if q["type"] == "puddle" and last(q) < a < q["e"] * FPS]; seq = pre + list(range(a, b)); plan_q.put((a, b, f, pre)); src_q.put(seq); yield from ((i, shrink(g[0], c.k), *g[1:]) for k in range(0, len(seq), 10) for i, g in zip(seq[k:k + 10], ov.block([i / FPS for i in seq[k:k + 10]])))
    def pages():
        c.ov = Overlay(proj, plan, size); c.ov.groups = c.ov.pg.evaluate("RE.capGroups()")
        yield from jobs(c.ov)
        if c.ov.errs: die("overlay: " + c.ov.errs[0])
        c.ov.close(); yield None
    def clips():
        nxt = None
        while (seq := src_q.get()) is not None:
            g = [c.src[min(i, len(c.src) - 1)] for i in seq]; runs = []
            for x in g:
                if runs and x == runs[-1][-1]: runs[-1].append(x)                                    # held: the end card keeps the last frame
                elif runs and x == runs[-1][-1] + 1: runs[-1].append(x)
                else: runs.append([x])
            for n, r in enumerate(runs):
                size = lambda z: z[-1] - z[0] + 1; p = nxt or c.fr.pipe(r[0], size(r)); nxt = c.fr.pipe(runs[n + 1][0], size(runs[n + 1])) if n + 1 < len(runs) else None; f = None; at = -1      # the next piece is opened while this one plays: a cut costs nothing
                for x in r:
                    if x != at: q = p.next(); f = f if q is None else q; at = x
                    yield f if f is not None else die("the base clip ended early")
                p.close()
    page, clip = behind(pages, 4), behind(clips, 2)
    while (j := plan_q.get()) is not None:
        a, b, f, pre = j; t0 = time.time(); e = enc(f + ".part.mp4", c.W, c.H, crf); wq = queue.Queue(3)
        def put():
            while (x := wq.get()) is not None: e.stdin.write(x)
        w = threading.Thread(target=put, daemon=True); w.start()
        for i in pre + list(range(a, b)):
            n, *got = page(); img = clip()
            if i in pre and i < a: q = next(q for q in plan["fx"] if q["type"] == "puddle" and last(q) == i); c.prev[round(q["t"], 4)] = c.clean(i, got[0], got[1], img)
            else: wq.put(memoryview(np.ascontiguousarray(c.frame(i, got, img))))
        wq.put(None); w.join(); e.stdin.close()
        if e.wait(): die("ffmpeg could not write the video")
        os.replace(f + ".part.mp4", f); back.put((a, f, time.time() - t0))
    page()

def moments(plan):
    """where to look before rendering: once in every scene when its words have landed, and on every strong line"""
    out = []
    for s in plan["scenes"]:
        if s["type"] in ("progress", "wave"): continue
        out.append(s["e"] - .35 if s["type"] in ("full", "stack", "quote", "headline") and s["e"] - s["s"] < 6 else min(s["e"] - .12, max([s["s"] + .7] + [a + .4 for a in s.get("at_items", [])])))
    for h in plan.get("strong", []): out.append((h["s"] + h["e"]) / 2)
    out.append(.3); out.sort(); keep = []
    for t in out:
        if not keep or t - keep[-1] > .5: keep.append(round(t, 2))
    return keep
def workers(): n = os.cpu_count() or 2; return max(1, min(6, n // 2 if n > 2 else n))

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("proj"); ap.add_argument("--out", required=True); ap.add_argument("--from", dest="a", type=float, default=0); ap.add_argument("--to", type=float); ap.add_argument("--stills"); ap.add_argument("--cols", type=int, default=5); ap.add_argument("--workers", type=int, default=workers()); ap.add_argument("--crf", type=int, default=19); ap.add_argument("--mb", type=float); ap.add_argument("--draft", action="store_true", help="half size, to watch the movement quickly"); ap.add_argument("--silent", action="store_true"); ap.add_argument("--fresh", action="store_true", help="draw everything again"); a = ap.parse_args()
    plan = resolve(a.proj); [print("WARN ", w) for w in plan["warn"]]; os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    if any(s["type"] in MASKED for s in plan["scenes"]): run([sys.executable, os.path.join(HERE, "matte.py"), a.proj])
    if a.stills:
        c = Comp(a.proj, plan); th = []; k = 340 / plan["w"]
        for t in moments(plan) if a.stills == "auto" else sorted(map(float, a.stills.split(","))): q = cv2.resize(c.frame(min(c.N - 1, round(t * FPS))), None, fx=k, fy=k, interpolation=cv2.INTER_AREA); q = np.ascontiguousarray(np.pad(q, ((34, 6), (3, 3), (0, 0)))); cv2.putText(q, f"{t:.2f}s", (8, 24), cv2.FONT_HERSHEY_SIMPLEX, .7, (255, 255, 255), 2, cv2.LINE_AA); th.append(q)
        while len(th) % a.cols and len(th) > a.cols: th.append(np.zeros_like(th[0]))
        imw(a.out, cv2.cvtColor(np.vstack([np.hstack(th[i:i + a.cols]) for i in range(0, len(th), min(a.cols, len(th)))]), cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 90]); c.ov.close(); print(a.out); raise SystemExit
    N = round(plan["dur"] * FPS); S = 2 * FPS; N0 = int(a.a * FPS // S * S); N1 = min(N, math.ceil(round((a.to or plan["dur"]) * FPS) / S) * S); box = P(a.proj, ".cache"); shutil.rmtree(box, ignore_errors=True) if a.fresh else None; os.makedirs(box, exist_ok=True); t0 = time.time()
    edges = list(range(N0, N1, S)); edges = edges[:-1] if len(edges) > 1 and N1 - edges[-1] < 12 else edges; bits = [(x, y) for x, y in zip(edges, edges[1:] + [N1])]; todo, back = Queue(), Queue(); n = max(1, min(a.workers, len(bits))); [todo.put(z) for z in bits]; [todo.put(None) for _ in range(n)]; print(f"{(N1 - N0) / FPS:.0f}s of reel in {len(bits)} stretches, {n} at a time", flush=True)
    ps = [Process(target=work, args=(a.proj, plan, todo, a.crf, box, back, .5 if a.draft else 1), daemon=True) for _ in range(n)]; [p.start() for p in ps]; got = {}; drawn = 0; said = 0
    while len(got) < len(bits):
        try: k, f, took = back.get(timeout=1)
        except queue.Empty:
            if any(p.exitcode for p in ps): die("a render worker stopped, see the message above")
            continue
        got[k] = f; drawn += took > 0
        if time.time() - said > 8 and len(got) < len(bits): said = time.time(); print(f"  {len(got)} of {len(bits)}, {time.time() - t0:.0f}s" + (f", about {(time.time() - t0) / drawn * (len(bits) - len(got)):.0f}s left" if drawn > n else ""), flush=True)
    [p.join(20) for p in ps]; tmp = tempfile.mkdtemp(); keep = set(got.values())
    if N1 - N0 == N: [os.remove(P(box, f)) for f in os.listdir(box) if P(box, f) not in keep and not a.draft]                      # older versions of these stretches
    open(P(tmp, "l.txt"), "w", encoding="utf-8").write("".join(f"file '{os.path.abspath(got[k]).replace(chr(39), chr(39) + chr(92) + chr(39) + chr(39))}'\n" for k in sorted(got))); cmd = ["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", P(tmp, "l.txt")]
    if not a.silent: print(run([sys.executable, os.path.join(HERE, "mix.py"), a.proj]).stdout.decode().strip()); cmd += ["-ss", str(N0 / FPS), "-t", str((N1 - N0) / FPS), "-i", P(a.proj, "mix.wav"), "-c:a", "aac", "-b:a", "192k", "-ar", "48000"]
    run(cmd + ["-c:v", "copy", "-movflags", "+faststart", a.out]); shutil.rmtree(tmp); T = (N1 - N0) / FPS
    if a.mb and os.path.getsize(a.out) > a.mb * 1e6:                                                             # a chat with a size limit
        kb = int(a.mb * 8000 * .95 / T - 192); q = a.out + ".small.mp4"; run(["ffmpeg", "-y", "-v", "error", "-i", a.out, "-c:v", "libx264", "-preset", "veryfast", "-b:v", f"{kb}k", "-maxrate", f"{int(kb * 1.5)}k", "-bufsize", f"{kb * 2}k", "-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags", "+faststart", q]); os.replace(q, a.out)
    print(f"{a.out}  {T:.1f}s, {os.path.getsize(a.out) / 1e6:.1f} MB, took {time.time() - t0:.0f}s ({drawn} of {len(bits)} stretches drawn, the rest had not changed)")
