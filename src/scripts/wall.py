#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Foyzul Islam. Editor Mama, https://github.com/designerfaisal3/editor-mama
"""wall.py: turn the light down behind the speaker. A bright room becomes a calm, darker one, the speaker stays as filmed.

  python3 scripts/wall.py reels/x                 # after cut.py and matte.py --face, before edit.json. Then look at the stills
  python3 scripts/wall.py reels/x --dark .6       # how dark: 0 leaves the room as it is, 1 is nearly black (.5)
  python3 scripts/wall.py reels/x --try 3,12.5    # only show these seconds, before and after, in reels/x/wall.jpg
  python3 scripts/wall.py reels/x --undo

Why: white words behind the head need something dark to stand on, and a pale wall makes every reel look like a phone video. It needs a mask for every frame, so it is slow
(about a third of a second a frame). Skip it when the background is already dark, or busy with things the viewer should see.
"""
import argparse, multiprocessing, signal, time, traceback
from bre import *
import cv2
if hasattr(os, "fork"): cv2.setNumThreads(0)      # the work is shared out with fork below, and on a Mac OpenCV's own threads crash in a forked process
a = argparse.ArgumentParser(); a.add_argument("proj"); a.add_argument("--dark", type=float, default=.5); a.add_argument("--warm", type=float, default=.03); a.add_argument("--soft", type=float, default=.006); a.add_argument("--try", dest="see"); a.add_argument("--undo", action="store_true"); a = a.parse_args()
base, keep, D = P(a.proj, "base.mp4"), P(a.proj, "base_bright.mp4"), P(a.proj, "matte"); O = D if a.see else P(D, "plain")      # O: the masks as matte.py made them, D: the better ones
if a.undo:
    if not os.path.exists(keep): die("nothing to undo")
    os.replace(keep, base); masks_back(a.proj, True); print("back to the room as it was"); raise SystemExit
if os.path.exists(keep): die("already done once. Use --undo first")
cut = jload(P(a.proj, "cut.json")); face = jload(P(a.proj, "face.json"), {"default": [.5, .34, .28], "pieces": []}); W, H = cut["base"]; h, w = H // 2, W // 2; yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
def pool(f):
    """the light left on the wall: a soft pool behind the head that falls off to the corners"""
    r = np.sqrt(((xx / w - f[0]) / .78) ** 2 + ((yy / h - f[1]) * H / W / 1.12) ** 2); g = (1 - a.dark) * (1.22 - .72 * np.clip(r / 1.15, 0, 1) ** 1.25); return cv2.merge([(g * k).astype(np.float32) for k in (1 + a.warm, 1, 1 - a.warm * 1.6)])
step = lambda x, lo, hi: (lambda k: k * k * (3 - 2 * k))(np.clip((x - lo) / (hi - lo), 0, 1))
def near(im, m, s):                                                      # the average colour of the pixels under m, carried into the rest
    k = 4; q = cv2.resize(cv2.multiply(im, cv2.merge([m] * 3)), (w // k, h // k), interpolation=cv2.INTER_AREA); c = cv2.resize(m, (w // k, h // k), interpolation=cv2.INTER_AREA); u = max(1, s * w / k); q, c = cv2.GaussianBlur(q, (0, 0), u), cv2.GaussianBlur(c, (0, 0), u); q2, c2 = cv2.GaussianBlur(q, (0, 0), u * 3), cv2.GaussianBlur(c, (0, 0), u * 3); e = .02
    return cv2.resize((q + q2 * e) / (c + c2 * e + 1e-5)[..., None], (w, h), interpolation=cv2.INTER_LINEAR)
N3 = np.ones((3, 3), np.uint8); cache = {}; small = lambda i, k=cv2.INTER_AREA: cv2.resize(fr.get(i), (w, h), interpolation=k)
def plate(s, e):
    """the empty room in this stretch, or None when the phone was moving. A hand that comes in from the side is not in the mask, but it is not in the empty room either"""
    ids = np.unique(np.linspace(s, e - 1, min(36, e - s)).astype(int)); ims, off = [], []
    for i in ids: ims.append(small(int(i))); off.append(cv2.dilate(cv2.resize(imr(P(O, f"{i}.png"), 0), (w, h), interpolation=cv2.INTER_AREA), N3, iterations=6) > 8)
    ims, off = np.stack(ims).astype(np.int16), np.stack(off); n = (~off).sum(0); ims[off] = 999; ims.sort(axis=0); at = np.maximum(n // 2, 0)[None, :, :, None]; pl = np.take_along_axis(ims, np.minimum(np.repeat(at, 3, 3), len(ids) - 1), 0)[0]; ok = n >= max(3, len(ids) * .15); pl[~ok] = 0
    far = np.stack([(np.abs(small(int(i)).astype(np.int16) - pl).max(2) > 26) & ok for i in ids[::4]]); pale = ok & ((pl.max(2) - pl.min(2)) / (pl.max(2) + 8.) < .25) & (pl.max(2) > 90); return (pl.astype(np.uint8), ok.astype(np.uint8) * 255, pale.astype(np.uint8)) if ok.any() and np.median(far.sum((1, 2)) / max(1, ok.sum())) < .06 else None
def headzone(f):
    """1 round the head, down to the chin, 0 elsewhere. f: the head's middle and height"""
    if ("z", f) not in cache: r = f[2] * H / W; cache["z", f] = ((1 - step(yy / h, f[1] + f[2] * .30, f[1] + f[2] * .42)) * (1 - step(np.abs(xx / w - f[0]), r * .62, r * .74))).astype(np.float32)
    return cache["z", f]
def alike(I, M, B, f):
    """1 where a cap, a scarf or hair has nearly the colour of the wall B: colour can't say which is which there, so the mask decides. Decided for a whole stretch, because a knitted cap goes from
    light to dark with every rib. What looks like the bare wall itself hardly counts: it is a light rib, or a gap between dark hair, and the pixels round it know which"""
    d = cv2.blur(I, (3, 3)) - B; d = np.sqrt((d * d).sum(2)); at = (cv2.erode(M, N3) > .97) * (.15 + .85 * step(d, 12, 24)); return headzone(f) * step(near(cv2.merge([(1 - step(d, 55, 105)).astype(np.float32)] * 3), at.astype(np.float32), .025)[..., 0], .12, .35)
def firm(M):
    """the edge of the mask, a few pixels wide. In a soft one it sits a little inside the middle. An edge that was sharp, or a thin strand of hair, stays as it is"""
    G = lambda q, u: cv2.GaussianBlur(q, (0, 0), u); e = lambda q: np.hypot(cv2.Sobel(q, cv2.CV_32F, 1, 0, scale=.125), cv2.Sobel(q, cv2.CV_32F, 0, 1, scale=.125)); u = w / 540; k = step(e(G(M, 1)) * u, .05, .13); q = G(M, 3 * u) * (1 - k) + M * k; b = np.clip(e(q) * 1.6, .05, .35); thin = M - cv2.morphologyEx(M, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (round(4 * u) * 2 + 1,) * 2)); return np.maximum(step(q, .64 - b, .64 + b), np.minimum(1, M * 1.25) * step(thin, .2, .45))
def held(x, m, f):
    """what `whole` adds beside the head stays only when it belongs to something thick, like a hand with its fingers. A thin strand on its own is the edge of a chair that shows when the head moves"""
    Z = headzone(f)
    if not ((x > 0) & (Z > 0)).any(): return x
    k = 4; t = f[2] * h / k; E = lambda n: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (round(n * t) | 1,) * 2); q = cv2.resize(cv2.max(x, cv2.resize(m, (w, h), interpolation=cv2.INTER_AREA)), (w // k, h // k), interpolation=cv2.INTER_AREA); at = lambda g, v, rx, ry: cv2.ellipse(g, (round(f[0] * g.shape[1]), round(f[1] * h / k)), (round(rx * t), round(ry * t)), 0, 0, 360, v, -1)
    b = at((q > 90).astype(np.uint8) * 255, 0, .38, .5)[:max(1, round((f[1] + f[2] * .42) * h / k))]; e = round(.4 * t) + 1; b = cv2.copyMakeBorder(b, e, e, e, e, cv2.BORDER_REPLICATE); b = cv2.dilate(cv2.morphologyEx(b, cv2.MORPH_OPEN, E(.2)), E(.7))[e:-e, e:-e]
    ok = np.full((h // k, w // k), 255, np.uint8); ok[:len(b)] = b; return (x * (1 - Z * (1 - cv2.resize(at(ok, 255, .28, .42), (w, h), interpolation=cv2.INTER_LINEAR) / 255.))).astype(np.uint8)
def whole(im, m, pl, f):
    """the mask with what it missed, and without the wall it took along. Hair in m itself is never cut away here"""
    if pl is None: return m
    m0 = m; zone = f
    q = cv2.resize(im, (w, h), interpolation=cv2.INTER_AREA); d = cv2.absdiff(q, pl[0]).max(2); z = cv2.LUT(cv2.blur(d, (3, 3)), (step(np.arange(256, dtype=np.float32), 13, 32) * 255).astype(np.uint8)); see = cv2.morphologyEx(((z < 60) & (pl[2] > 0)).astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8)); see = cv2.blur(cv2.dilate(see, N3, iterations=3) * 255, (5, 5))      # the bare wall shows here: between fingers, beside the hair
    f = q.astype(np.float32); p0 = pl[0].astype(np.float32); sat = lambda v: (v.max(2) - v.min(2)) / (v.max(2) + 8); sp, lp = sat(p0), p0.mean(2); own = np.maximum((sat(f) - sp) / np.maximum(.04, .28 - sp), (lp - f.mean(2)) / (lp * .2 + 1)).clip(0, 1); own = np.where(cv2.erode(pl[2], N3) > 0, own, 1).astype(np.float32); m = cv2.multiply(m, cv2.resize(cv2.blur(own, (5, 5)), (m.shape[1], m.shape[0]), interpolation=cv2.INTER_LINEAR), dtype=cv2.CV_8U); washed = (own * 255).astype(np.uint8)      # a hand in fast motion is half wall
    if see.any(): m = cv2.min(m, cv2.resize(cv2.max(z, 255 - see), (m.shape[1], m.shape[0]), interpolation=cv2.INTER_LINEAR))
    M = cv2.resize(m0, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32) / 255; B = near(f, (cv2.dilate(M, N3, iterations=max(2, round(w * .010))) < .03).astype(np.float32), .02); al = np.maximum(alike(f, M, B, zone), headzone(zone) * step((f.mean(2) - lp) / (lp * .2 + 1), .3, 1) * (pl[2] > 0)); m = cv2.max(m, cv2.multiply(m0, cv2.resize(al, (m.shape[1], m.shape[0]), interpolation=cv2.INTER_LINEAR), dtype=cv2.CV_8U))      # a pale cap is not a hole in the head, and neither is one that is lighter than the chair behind it
    d = cv2.blur(cv2.min(d, pl[1]), (3, 3)); q = (d > 30).astype(np.uint8); q = cv2.morphologyEx(q, cv2.MORPH_OPEN, np.ones((7, 7), np.uint8)); n, lab, st, _ = cv2.connectedComponentsWithStats(q); big = np.isin(lab, 1 + np.flatnonzero(st[1:, 4] > w * h * .0006)).astype(np.uint8)
    if not big.any(): return m
    big = cv2.morphologyEx(big, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (25, 25))); wide = cv2.dilate(big, N3, iterations=5); soft = cv2.LUT(d, (step(np.arange(256, dtype=np.float32), 12, 40) * 255).astype(np.uint8)); x = cv2.min(cv2.max(cv2.erode(big, N3, iterations=2) * 255, soft) * wide, cv2.max(z, 255 - see)); x = held(cv2.min(x, cv2.blur(washed, (5, 5))), m, zone); return cv2.max(m, cv2.resize(cv2.blur(x, (3, 3)), (m.shape[1], m.shape[0]), interpolation=cv2.INTER_LINEAR))
GR = np.random.default_rng(1).normal(0, 1, (H + 64, W + 64)).astype(np.float32); GR = cv2.GaussianBlur(GR, (0, 0), .7); GR *= 2.1 / GR.std()      # a little grain: a smooth dark wall without it breaks into rings
def relight(im, m, f, i=0):
    """im: the frame, m: its mask. The wall's light is taken out of the soft edge too, otherwise the hair keeps a bright rim"""
    I = cv2.resize(im, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32); M = cv2.resize(m, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32) / 255; n = max(2, round(w * .010)); lo, hi = cv2.erode(M, N3, iterations=n), cv2.dilate(M, N3, iterations=n)
    B, F = near(I, (hi < .03).astype(np.float32), .02), near(I, (lo > .97).astype(np.float32), .012); d = F - B; dd = (d * d).sum(2); c = (((I - B) * d).sum(2) / (dd + 1)).clip(0, 1); band = step(hi, .03, .25) * (1 - step(lo, .6, .97)); k = band * step(np.sqrt(dd), 40, 95); r = I - B; rr = np.sqrt((r * r).sum(2)); fb = np.sqrt(dd); pale = 1 - step((I.max(2) - I.min(2)) / (I.max(2) + 8), .17, .25); gap = (1 - step(rr, 26, 66)) * step(fb, 125, 170) * (1 - step(cv2.erode(lo, N3, iterations=n * 3), .6, .97)); hole = (1 - step(cv2.blur(rr, (3, 3)), 20, 46)) * step(fb, 60, 95) * pale * (1 - step(cv2.erode(lo, N3, iterations=n * 8), .6, .97)); gap = np.maximum(gap, hole)      # wall seen between strands of hair, or through a hand
    k = np.maximum(k, gap); A = M * (1 - k) + c * k; k = alike(I, M, B, f); A = A * (1 - k) + firm(M) * k      # a soft mask on a wall of the same colour would glow: a firm edge there
    g = cache.get(f) if f in cache else cache.setdefault(f, pool(f)); u = cv2.GaussianBlur(I, (0, 0), a.soft * w) if a.soft else I; clean = step(hi, .02, .3)[..., None]; back = u * (1 - clean) + B * clean      # behind the edge: the wall itself, without the hair in it
    sat = cv2.blur((back.max(2) - back.min(2)) / (back.max(2) + 8), (13, 13)); t = step(sat, .24, .44)[..., None]; back = back * (g * (1 - t) + np.minimum(g * .8 / (1 - a.dark + .05), .9) * t)      # a pale wall goes dark, a coloured sofa keeps most of its light, and so does a hand the mask has missed
    al = cv2.resize(A, (W, H), interpolation=cv2.INTER_CUBIC).clip(0, 1); q = 1 - al; B, back = (cv2.resize(z, (W, H), interpolation=cv2.INTER_LINEAR) for z in (B, back)); q3 = cv2.merge([q] * 3); own = cv2.subtract(im.astype(np.float32), cv2.multiply(B, q3)); own = cv2.multiply(cv2.max(own, 0), cv2.merge([step(al, .0, .14).astype(np.float32)] * 3))
    oy, ox = (i * 37) % 64, (i * 53) % 64; back = cv2.add(back, cv2.merge([GR[oy:oy + H, ox:ox + W]] * 3)); out = cv2.add(own, cv2.multiply(back, q3)).clip(0, 255).astype(np.uint8); y0, y1 = round(H * min(.9, f[1] + f[2] / 2 + .2)), round(H * min(.98, f[1] + f[2] / 2 + .4))      # a laptop, a table or a mug in front is not in the mask: below the chest the frame stays as it was filmed
    k = step(np.arange(y0, H, dtype=np.float32), y0, max(y1, y0 + 2))[:, None, None]; out[y0:] = (out[y0:] * (1 - k) + im[y0:] * k + .5).astype(np.uint8); return out
which = [(p["src"], p["src"] + p["n"], tuple(face["pieces"][i] if i < len(face["pieces"]) else face["default"])) for i, p in enumerate(cut["pieces"])]; f_of = {i: f for s, e, f in which for i in range(s, e)}; src = sorted(f_of)
if a.see: order = [i for p in cut["pieces"] for i in range(p["src"], p["src"] + p["n"])]; src = sorted({order[min(len(order) - 1, round(float(t) * FPS))] for t in a.see.split(",")})
if os.path.isdir(D) and not os.path.isdir(P(D, "plain")): print("the masks are from an older version: they are made again, once", flush=True)
masks_back(a.proj)                                                       # a run that was stopped halfway
if [i for i in src if not os.path.exists(P(D, f"{i}.png"))]: run([sys.executable, os.path.join(HERE, "matte.py"), a.proj, "--all"] if not a.see else [sys.executable, os.path.join(HERE, "matte.py"), a.proj, "--frames", ",".join(map(str, src))])
fr = Frames(base); room = {}
def new(i):
    """frame i, relit. The better mask is kept: words behind the head go behind the hand too"""
    s0, e0 = next((s, e) for s, e, _ in which if s <= i < e)
    if s0 not in room: room.clear(); room[s0] = plate(s0, e0) if a.see is None or all(os.path.exists(P(O, f"{j}.png")) for j in range(s0, e0)) else None
    im = fr.get(i).copy(); m = whole(im, imr(P(O, f"{i}.png"), 0), room[s0], f_of[i])
    if not a.see: imw(P(D, f"{i}.png"), m, [cv2.IMWRITE_PNG_COMPRESSION, 1])
    return relight(im, m, f_of[i], i)
if a.see:
    k = 420 / W; ro = [np.hstack([cv2.resize(z, None, fx=k, fy=k, interpolation=cv2.INTER_AREA) for z in (fr.get(i).copy(), new(i))]) for i in src]; imw(P(a.proj, "wall.jpg"), cv2.cvtColor(np.hstack(ro), cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 90]); print(P(a.proj, "wall.jpg")); raise SystemExit
tmp = P(a.proj, "_wall.mp4"); have = set(src); NF = fr.n; fr.close(); n = max(1, min(4, (os.cpu_count() or 2))); ed = [NF * k // n for k in range(n + 1)]
def part(k):
    global fr
    fr = Frames(base); t0 = time.time(); e = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-c:v", "libx264", "-preset", "veryfast", "-crf", "12", "-g", "15", "-bf", "0", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv", P(a.proj, f"_wall{k}.mp4")], stdin=subprocess.PIPE)
    for q, i in enumerate(range(ed[k], ed[k + 1])):
        e.stdin.write((new(i) if i in have else fr.get(i)).tobytes())
        if k == 0 and q in (60, (ed[1]) // 2): print(f"about {(ed[1] - q) * (time.time() - t0) / q:.0f}s left", flush=True)
    e.stdin.close(); fr.close(); raise SystemExit(e.wait())
def ended(c):
    """how a worker stopped, in words. Below zero: the system killed it, and it could not say anything itself"""
    try: return f"crashed: signal {-c}, {signal.Signals(-c).name}" if c < 0 else f"stopped with exit code {c}"
    except ValueError: return f"crashed: signal {-c}"
if __name__ == "__main__":
    [os.replace(P(D, f"{i}.png"), P(O, f"{i}.png")) for i in src]
    ps = [multiprocessing.get_context("fork").Process(target=part, args=(k,)) for k in range(n)] if hasattr(os, "fork") else []
    if ps: [q.start() for q in ps]; [q.join() for q in ps]; codes = [q.exitcode for q in ps]
    else:
        codes = []
        for k in range(n):
            try: part(k)
            except SystemExit as q: codes.append(q.code if isinstance(q.code, int) else int(bool(q.code))); isinstance(q.code, str) and print(q.code, file=sys.stderr)
            except Exception: traceback.print_exc(); codes.append(1)
    if any(codes): masks_back(a.proj); die("the new picture could not be written, the old one is unchanged. " + "; ".join(f"Worker {k + 1} of {n} {ended(c)}" for k, c in enumerate(codes) if c))
    open(P(a.proj, "_wall.txt"), "w").write("".join(f"file '_wall{k}.mp4'\n" for k in range(n))); run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", P(a.proj, "_wall.txt"), "-c", "copy", tmp]); [os.remove(P(a.proj, f"_wall{k}.mp4")) for k in range(n)]; os.remove(P(a.proj, "_wall.txt"))
    os.replace(base, keep); os.replace(tmp, base); print("the room is darker now. Look at the stills: no bright rim round the hair, no grey patch on the clothes. --undo brings the old picture back")
