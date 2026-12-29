#!/usr/bin/env python3
"""render.py: speaker video + graphics + transitions + sound -> MP4.

  python3 scripts/render.py reels/x --out reels/x/draft.mp4            # everything, sound included
  python3 scripts/render.py reels/x --out a.mp4 --from 4 --to 7        # one stretch, to check a change
  python3 scripts/render.py reels/x --stills 0.6,2.4,5.1 --out s.jpg   # a contact sheet, seconds instead of minutes
"""
import argparse, math, shutil, tempfile, time
from multiprocessing import Process
from bre import *
import cv2
cv2.setNumThreads(1)

def over(dst, im, box, mul=None):
    x, y, w, h = box; roi = dst[y:y + h, x:x + w]; im = im[:roi.shape[0], :roi.shape[1]]; al = im[..., 3]
    if mul is not None: al = cv2.multiply(al, mul[y:y + h, x:x + w], scale=1 / 255)
    if al.min() == 255: roi[:] = im[..., :3]; return
    a3 = cv2.merge([al, al, al]); roi[:] = cv2.add(cv2.multiply(roi, 255 - a3, scale=1 / 255), cv2.multiply(im[..., :3], a3, scale=1 / 255))

class Comp:
    def __init__(self, proj, plan):
        self.proj, self.pl = proj, plan; self.W, self.H = plan["w"], plan["h"]; self.ov = Overlay(proj, plan); self.fr = Frames(P(proj, plan["file"])); self.media = {}; self.prev = {}; self.U = min(self.W, self.H) / 1080
        self.src = [i for p in plan["pieces"] for i in range(p["src"], p["src"] + p["n"])]; self.N = round(plan["dur"] * FPS); lk = plan["look"]; self.lut = self.sat = None
        if lk.get("contrast", 1) != 1 or lk.get("bright", 0): v = np.arange(256) / 255; self.lut = (((v - .5) * lk.get("contrast", 1) + .5 + lk.get("bright", 0)).clip(0, 1) * 255 + .5).astype(np.uint8)
        if lk.get("sat", 1) != 1: k = lk["sat"]; g = np.array([.2126, .7152, .0722]); self.sat = (np.eye(3) * k + (1 - k) * np.tile(g, (3, 1))).astype(np.float32)
        self.shade = None      # look.shade: the lower part goes a little darker, so white captions stay readable on a light shirt
        if lk.get("shade"): y = np.linspace(0, 1, self.fr.h, dtype=np.float32); q = lambda a, b: (lambda k: k * k * (3 - 2 * k))(((y - a) / (b - a)).clip(0, 1)); g = 1 - float(lk["shade"]) * q(.44, .70); self.shade = np.repeat(np.repeat(g[:, None, None], self.fr.w, 1), 3, 2)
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
    def draw_media(self, dst, m): im = self.med(m); self.place(dst, im, self.fit(im.shape[1], im.shape[0], m, m.get("fx", .5) + m.get("dx", 0), m.get("fy", .5), .5), m, m.get("op", 1))

    def clean(self, i, st=None):
        """frame i before any transition: speaker, graphics around them, b-roll"""
        st = st or self.ov.seek(i / FPS); v = st["video"]; b = st["back"]; W, H = self.W, self.H; gi = self.src[min(i, len(self.src) - 1)]; img = self.fr.get(gi)
        if self.lut is not None: img = cv2.LUT(img, self.lut)
        if self.sat is not None: img = cv2.transform(img, self.sat)
        if self.shade is not None:
            k = 1 - float(st.get("plain") or 0)      # a custom scene may ask for the clip as it is: st.plain = 1
            if k > 0: img = cv2.multiply(img, ((1 - (1 - self.shade) * k) * 255).astype(np.uint8), scale=1 / 255)
        M = self.fit(self.fr.w, self.fr.h, v, v["fx"], v["fy"], .40 - .03 * v.get("tight", 0)); dst = np.zeros((H, W, 3), np.uint8); back = self.ov.grab("back", b) if b else None
        if st["order"] == "under":
            over(dst, back, b["box"]); self.place(dst, img, M, v)
            if st["media"]: self.draw_media(dst, st["media"])
            return dst
        if st.get("mediaFirst"): self.draw_media(dst, st["media"])
        else: self.place(dst, img, M, {**v, "x": 0, "y": 0, "w": W, "h": H, "r": 0})
        if back is not None:
            mul = None
            if st["order"] == "mask":
                f = P(self.proj, "matte", f"{gi}.png"); m = imr(f, cv2.IMREAD_GRAYSCALE)
                if m is None: die(f"no mask for frame {gi}: run matte.py again (cuts or `behind` scenes changed)")
                k = self.fr.w / m.shape[1]; m = cv2.warpAffine(m, np.array([[M[0, 0] * k, 0, M[0, 2]], [0, M[1, 1] * k, M[1, 2]]]), (W, H), flags=cv2.INTER_LINEAR); m = cv2.LUT(m, ((np.arange(256) / 255 - .5) * 1.25 + .5).clip(0, 1).__mul__(255).astype(np.uint8)); mul = 255 - m
                # the person throws a soft shadow on the letters: this is what sells the depth
                sh = cv2.blur(cv2.blur(cv2.resize(m, (W // 8, H // 8), interpolation=cv2.INTER_AREA), (9, 9)), (9, 9)); sh = cv2.resize(sh, (W, H), interpolation=cv2.INTER_LINEAR); x, y, w, h = b["box"]; dk = cv2.LUT(sh[y:y + h, x:x + w], (255 - np.arange(256) * .42).astype(np.uint8)); back = back.copy(); back[..., :3] = cv2.multiply(back[..., :3], cv2.merge([dk] * 3), scale=1 / 255)
            over(dst, back, b["box"], mul)
        if st["media"] and not st.get("mediaFirst"): self.draw_media(dst, st["media"])
        return dst

    # ---- transitions ---------------------------------------------------------------------------------------------------------------
    def before(self, f):
        k = round(f["t"], 4)
        if k not in self.prev: self.prev[k] = self.clean(max(0, math.ceil(f["t"] * FPS - 1e-6) - 1)).copy()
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

    def frame(self, i):
        t = i / FPS; act = [f for f in self.pl["fx"] if f["s"] - 1e-6 <= t < f["e"]]
        for f in act:
            if f["type"] == "puddle" and t >= f["t"]: self.before(f)
        st = self.ov.seek(t); front = (self.ov.grab("front", st["front"]).copy(), st["front"]["box"]) if st["front"] else None; img = self.clean(i, st)
        for f in act:
            if f["type"] in ("puddle", "whip", "shake") and (f["type"] == "whip" or t >= f["t"]): img = getattr(self, f["type"])(img, f, t)
        if front: over(img, *front)
        for f in act:
            if f["type"] in ("leak", "flash") and (f["type"] == "leak" or t >= f["t"]): img = getattr(self, f["type"])(img, f, t)
        return img

from bre import _rgb
def enc(path, W, H, crf): return subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-c:v", "libx264", "-preset", "faster", "-crf", str(crf), "-bf", "0", "-g", "30", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", path], stdin=subprocess.PIPE)
def work(k, proj, plan, a, b, path, crf):
    c = Comp(proj, plan); e = enc(path, plan["w"], plan["h"], crf); t0 = time.time()
    for n, i in enumerate(range(a, b)):
        e.stdin.write(c.frame(i).tobytes())
        if k == 0 and n in (15, (b - a) // 2): print(f"  {n / (time.time() - t0):.1f} fps per worker, about {(b - a - n) * (time.time() - t0) / n:.0f}s left", flush=True)
    e.stdin.close(); e.wait(); c.ov.close()
    if c.ov.errs: die("overlay: " + c.ov.errs[0])

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("proj"); ap.add_argument("--out", required=True); ap.add_argument("--from", dest="a", type=float, default=0); ap.add_argument("--to", type=float); ap.add_argument("--stills"); ap.add_argument("--cols", type=int, default=5); ap.add_argument("--workers", type=int, default=max(1, min(6, (os.cpu_count() or 2) // 2 + (os.cpu_count() == 2)))); ap.add_argument("--crf", type=int, default=19); ap.add_argument("--silent", action="store_true"); a = ap.parse_args()
    plan = resolve(a.proj); [print("WARN ", w) for w in plan["warn"]]; os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    if any(s["type"] == "behind" for s in plan["scenes"]): run([sys.executable, os.path.join(HERE, "matte.py"), a.proj])
    if a.stills:
        c = Comp(a.proj, plan); th = []; k = 340 / plan["w"]
        for t in map(float, a.stills.split(",")): q = cv2.resize(c.frame(min(c.N - 1, round(t * FPS))), None, fx=k, fy=k, interpolation=cv2.INTER_AREA); q = np.ascontiguousarray(np.pad(q, ((34, 6), (3, 3), (0, 0)))); cv2.putText(q, f"{t:.2f}s", (8, 24), cv2.FONT_HERSHEY_SIMPLEX, .7, (255, 255, 255), 2, cv2.LINE_AA); th.append(q)
        while len(th) % a.cols and len(th) > a.cols: th.append(np.zeros_like(th[0]))
        imw(a.out, cv2.cvtColor(np.vstack([np.hstack(th[i:i + a.cols]) for i in range(0, len(th), min(a.cols, len(th)))]), cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 90]); c.ov.close(); print(a.out); raise SystemExit
    N0, N1 = round(a.a * FPS), min(round(plan["dur"] * FPS), round((a.to or plan["dur"]) * FPS)); n = min(a.workers, max(1, (N1 - N0) // 40)); tmp = tempfile.mkdtemp(); ed = [N0 + (N1 - N0) * k // n for k in range(n + 1)]; t0 = time.time(); print(f"{N1 - N0} frames, {n} workers", flush=True)
    ps = [Process(target=work, args=(k, a.proj, plan, ed[k], ed[k + 1], P(tmp, f"{k}.mp4"), a.crf)) for k in range(n)]; [p.start() for p in ps]; [p.join() for p in ps]
    if any(p.exitcode for p in ps): die("a render worker stopped, see the message above")
    open(P(tmp, "l.txt"), "w").write("".join(f"file '{k}.mp4'\n" for k in range(n))); cmd = ["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", P(tmp, "l.txt")]
    if not a.silent: print(run([sys.executable, os.path.join(HERE, "mix.py"), a.proj]).stdout.decode().strip()); cmd += ["-ss", str(N0 / FPS), "-t", str((N1 - N0) / FPS), "-i", P(a.proj, "mix.wav"), "-c:a", "aac", "-b:a", "192k", "-ar", "48000"]
    run(cmd + ["-c:v", "copy", "-movflags", "+faststart", a.out]); shutil.rmtree(tmp); print(f"{a.out}  {(N1 - N0) / FPS:.1f}s, {os.path.getsize(a.out) / 1e6:.1f} MB, took {time.time() - t0:.0f}s")
