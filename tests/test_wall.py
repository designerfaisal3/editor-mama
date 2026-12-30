#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Foyzul Islam. Editor Mama, https://github.com/designerfaisal3/editor-mama
"""Checks for wall.py on drawn frames, no real footage and no models needed. Run:  python3 tests/test_wall.py [folder to keep the pictures in]

A drawn speaker moves in front of a pale wall: a beige cap, a knitted one with light and dark ribs, or dark hair, a soft mask, a chair edge that shows when the head moves, thin strands, a bun, light hair, a raised hand.
matte.py is replaced by one that copies ready masks, so only wall.py and the mask keeping in bre.py are tested.
"""
import hashlib, json, os, pathlib, shutil, subprocess, sys, tempfile
ROOT = pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT / "src" / "scripts"))
from bre import np, imr, imw, Frames
import cv2
W, H, N = 540, 960, 48; WALL = (226, 219, 208); SKIN = (176, 128, 100); FACE = [.5, .4, .29]; fh = FACE[2] * H; S = 4
RIBS = [(207, 194, 166), (192, 174, 149), (188, 172, 144), (198, 178, 150), (221, 210, 187), (222, 211, 184), (221, 210, 187), (198, 178, 150), (218, 203, 177), (188, 172, 144)]
def size(kind): global W, H, fh; W, H = (1080, 1920) if kind == "knit" else (540, 960); fh = FACE[2] * H      # the knitted cap needs the full size: its edge is measured in pixels
def at(i): return W / 2 + W * .048 * np.sin(i / N * 6.3)                     # the middle of the head
OUT = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else tempfile.mkdtemp()).resolve(); OUT.mkdir(parents=True, exist_ok=True); bad = []

def shape(draw):                                                         # smooth edges: drawn four times as big
    q = np.zeros((H * 2, W * 2), np.uint8); draw(q, lambda x, y: (round(x * 2 * S), round(y * 2 * S)), lambda r: round(r * 2)); return cv2.resize(q, (W, H), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
def ell(q, p, c, a, b): cv2.ellipse(q, p(*c), (round(a * 2 * S), round(b * 2 * S)), 0, 0, 360, 255, -1, cv2.LINE_AA, 2)
def line(q, p, a, b, t): cv2.line(q, p(*a), p(*b), 255, max(1, round(t * 2)), cv2.LINE_AA, 2)
def scene(kind, i):
    """frame, true outline of the speaker, chair, and the named parts"""
    x = at(i); y = FACE[1] * H; rng = np.random.default_rng(i); im = np.full((H, W, 3), WALL, np.float32); im += np.linspace(6, -10, W)[None, :, None]; part = {}
    if kind == "knit": im[:] = (217, 217, 209); im += np.linspace(4, -8, H)[:, None, None]
    def put(m, c): nonlocal im; im = im * (1 - m[..., None]) + np.array(c, np.float32) * m[..., None]
    hat = kind in ("cap", "rest", "knit"); peep = .13 * fh * np.sin(np.clip((i - 12) / 14, 0, 1) * np.pi)
    chair = shape(lambda q, p, r: ell(q, p, (W / 2 + 26, y + .12 * fh), .43 * fh, .42 * fh) if kind == "cap" else ell(q, p, (x + (peep if kind == "rest" else .3 * peep), y - .06 * fh), .35 * fh, .38 * fh)) if hat else np.zeros((H, W), np.float32); put(chair, (188, 184, 183) if kind == "knit" else (120, 104, 92))      # cap: a chair that stands still. rest: a headrest that comes out behind the head for a moment
    body = shape(lambda q, p, r: (ell(q, p, (x, y + 1.25 * fh), .95 * fh, .62 * fh), line(q, p, (x, y + .3 * fh), (x, y + .8 * fh), .3 * fh))); face = shape(lambda q, p, r: ell(q, p, (x, y + .04 * fh), .34 * fh, .46 * fh)); put(body, (70, 86, 120)); hair = (206, 192, 172) if hat or kind == "fair" else (38, 30, 28)
    if hat: part["cap"] = shape(lambda q, p, r: (ell(q, p, (x, y - .13 * fh), .37 * fh, .37 * fh), cv2.rectangle(q, p(0, y - .05 * fh)[:1] + (round(2 * (y - .05 * fh)),), (W * 2, H * 2), 0, -1)))
    else:
        part["hair"] = shape(lambda q, p, r: (ell(q, p, (x, y - .1 * fh), .39 * fh, .4 * fh), ell(q, p, (x - .3 * fh, y + .1 * fh), .12 * fh, .4 * fh)))
        part["bun"] = shape(lambda q, p, r: ell(q, p, (x + .06 * fh, y - .52 * fh), .1 * fh, .1 * fh)); part["strands"] = shape(lambda q, p, r: [line(q, p, (x + .3 * fh, y - .2 * fh + j * 14), (x + .52 * fh, y - .3 * fh + j * 26), 3) for j in range(4)])
        part["curls"] = shape(lambda q, p, r: [ell(q, p, (x + np.cos(t) * .4 * fh, y - .1 * fh + np.sin(t) * .4 * fh), .04 * fh, .04 * fh) for t in np.linspace(3.2, 6.2, 11)])
    for n, m in part.items(): put(m, hair)
    if kind == "knit":                                                   # light and dark ribs that run upwards, so at the side they follow the edge, a light one just inside a dark rim
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); t = np.arccos(np.clip(np.abs(xx - x) / (.37 * fh), 0, 1)) * 11 % len(RIBS); im = im * (1 - part["cap"][..., None]) + cv2.GaussianBlur(np.array(RIBS, np.float32)[t.astype(int)], (0, 0), 1.5) * part["cap"][..., None]
    put(face * (1 - part.get("cap", 0)), SKIN); him = np.maximum.reduce([body, face, *part.values()])
    if kind == "hand":                                                   # comes up beside the head for half a second. The mask misses it at first, then sees the palm but no fingers
        up = np.clip(min(i - 24, 44 - i) / 5, 0, 1) * 1.3 * fh; hx, hy = W / 2 + .62 * fh, y + 1.4 * fh - up; part["hand"] = shape(lambda q, p, r: (ell(q, p, (hx, hy), .16 * fh, .17 * fh), line(q, p, (hx, hy), (hx + 8, hy + fh), .17 * fh), [line(q, p, (hx + (j - 1.5) * .08 * fh, hy), (hx + (j - 1.5) * .11 * fh, hy - .36 * fh), .06 * fh) for j in range(4)])); put(part["hand"], SKIN); him = np.maximum(him, part["hand"])
    im = im + cv2.GaussianBlur(rng.normal(0, 3, (H, W, 1)).astype(np.float32), (0, 0), .7)[..., None]; return im.clip(0, 255).astype(np.uint8), him, chair, part
def given(kind, i):                                                      # what matte.py would say: a little too soft and too wide round a pale cap
    _, him, _, part = scene(kind, i); him = np.maximum(scene("hair", i)[1], cv2.morphologyEx(part["hand"], cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (31, 31))) if i > 34 else 0) if kind == "hand" else him; hat = kind in ("cap", "rest")
    if kind == "knit":                                                   # the edge fades over 30 to 45 pixels on the upper left, 10 to 15 elsewhere
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); x = at(i); k = (np.clip((x - xx) / (.15 * fh), 0, 1) * np.clip((FACE[1] * H - yy) / (.1 * fh), 0, 1))[..., None]; a, b = (cv2.GaussianBlur(cv2.dilate(him, np.ones((r, r))), (0, 0), g)[..., None] for g, r in ((4.5, 1), (14, 11))); return ((a * (1 - k) + b * k)[..., 0].clip(0, 1) * 255 + .5).astype(np.uint8)
    s = 9 if hat else 1.6; return (((cv2.GaussianBlur(him, (0, 0), s) - .5) * (1.3 if hat else 1.15) + .5).clip(0, 1) * 255 + .5).astype(np.uint8)

def project(kind, script=None):
    size(kind)
    box = pathlib.Path(tempfile.mkdtemp(prefix="wall ")); sc = box / "scripts"; shutil.copytree(ROOT / "src" / "scripts", sc, ignore=shutil.ignore_patterns("__pycache__")); pr = box / "reel"; (box / "given").mkdir(); pr.mkdir()
    if script: shutil.copy(script, sc / "wall.py")
    (sc / "matte.py").write_text("import os, shutil, sys\nD = sys.argv[1] + '/matte'; os.path.isdir(D) or os.makedirs(D + '/plain'); G = sys.argv[1] + '/../given/'; ids = sys.argv[3].split(',') if '--frames' in sys.argv else [f[:-4] for f in os.listdir(G)]\n[shutil.copy(G + i + '.png', D) for i in ids if not os.path.exists(D + '/' + i + '.png')]\n")
    e = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", "30", "-i", "-", "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-c:v", "libx264", "-crf", "10", "-g", "15", "-bf", "0", str(pr / "base.mp4")], stdin=subprocess.PIPE)
    for i in range(N): e.stdin.write(scene(kind, i)[0].tobytes()); imw(str(box / "given" / f"{i}.png"), given(kind, i))
    e.stdin.close(); assert e.wait() == 0; json.dump({"base": [W, H], "pieces": [{"src": 0, "n": N}]}, open(pr / "cut.json", "w")); json.dump({"default": FACE, "pieces": [FACE]}, open(pr / "face.json", "w")); return pr
def wall(pr, *a, pre=None):
    cmd = [sys.executable, str(pr.parent / "scripts" / "wall.py")]
    if pre: cmd = [sys.executable, "-c", f"import sys, runpy; sys.path.insert(0, {str(pr.parent / 'scripts')!r}); sys.argv = sys.argv[1:]\n{pre}\nrunpy.run_path(sys.argv[0], run_name='__main__')", cmd[1]]
    r = subprocess.run(cmd + [str(pr), *a], capture_output=True, text=True, timeout=600); return r.returncode, r.stdout + r.stderr
def masks(pr): return {f.name: hashlib.md5(f.read_bytes()).hexdigest() for f in (pr / "matte").glob("*.png")}
def pixels(pr, i=None): f = Frames(str(pr / "base.mp4")); q = [f.get(k).copy() for k in (range(N) if i is None else [i])]; f.close(); return np.stack(q)
def first(pr): return {f.name: hashlib.md5(f.read_bytes()).hexdigest() for f in (pr.parent / "given").glob("*.png")}
def ok(name, yes, more=""): print(("ok    " if yes else "FAIL  ") + name + (f"  ({more})" if more != "" else ""), flush=True); yes or bad.append(name)
def seen(pr, kind):
    """per frame: the masks, and how much of each named part the finished picture still shows, 1 = as filmed, 0 = as dark as the wall"""
    out = pixels(pr); got = {}; box = np.zeros((H, W), bool); box[: round((FACE[1] + FACE[2] * .28) * H), round(W / 2 - .6 * fh): round(W / 2 + .6 * fh)] = True
    for i in range(4, N, 4):
        im, him, chair, part = scene(kind, i); m = imr(str(pr / "matte" / f"{i}.png"), 0) / 255.; far = cv2.dilate(him, np.ones((9, 9))) < .02; inn = cv2.erode(him, np.ones((9, 9))) > .98
        got.setdefault("extra", []).append(float(((m > .35) & (given(kind, i) < 50))[far & box].sum())); got.setdefault("holes", []).append(float((m < .65)[inn & box].sum()))
        y = out[i].astype(np.float32).mean(2); ring = (cv2.dilate(him, np.ones((21, 21))) > .5) & (cv2.dilate(him, np.ones((7, 7))) < .02) & box & (chair < .01); got.setdefault("rim", []).append(float(y[ring].mean()))
        if kind == "knit":                                               # from the middle of the cap outwards: how deep the solid mask is bitten, and how far the picture glows outside the cap
            x = at(i); cy = FACE[1] * H - .13 * fh; R = .37 * fh; g0 = given(kind, i); g1 = imr(str(pr / "matte" / f"{i}.png"), 0); wall_y = y[round(cy - R - 90), round(x)]
            for t in np.radians(np.arange(185, 356, 3)):
                r = np.arange(round(R * .7), round(R + 60)); px, py = np.round(x + np.cos(t) * r).astype(int), np.round(cy + np.sin(t) * r).astype(int); run = lambda v: int(np.argmax(v < 200)) if (v < 200).any() else len(v)
                got.setdefault("bite", []).append(run(g0[py, px]) - run(g1[py, px])); q = y[py, px]; got.setdefault("glow", []).append(int((q[r > R + 3] > wall_y + 22).sum())); got.setdefault("lost", []).append(int((np.abs(out[i].astype(np.float32) - im).max(2)[py, px][r < R - 3] > 40).sum()))
        for k, p in part.items():
            q = (cv2.erode(p, np.ones((3, 3))) if k != "strands" else p) > .8; q &= box if k != "hand" else True
            if q.any(): got.setdefault(k, []).append(float((np.abs(out[i].astype(np.float32) - im).max(2) < 40)[q].mean()))
    return {k: round(float(np.mean(v)), 3) if k not in ("extra", "holes", "bite", "glow", "lost") else round(max(v)) for k, v in got.items()}
def sheet(pr, kind, name): im = pixels(pr); imw(str(OUT / name), cv2.cvtColor(np.hstack([np.vstack([im[i], cv2.cvtColor(imr(str(pr / "matte" / f"{i}.png"), 0), cv2.COLOR_GRAY2RGB)])[:, :] for i in (4, 19, 32, 38)]), cv2.COLOR_RGB2BGR))

def again():
    """the picture is put together from other pieces after wall.py ran: the plain masks get the new numbers, the changed ones go"""
    import bre; pr = pathlib.Path(tempfile.mkdtemp()); (pr / "segs").mkdir(); (pr / "matte" / "plain").mkdir(parents=True); json.dump({"n": 240}, open(pr / ".base.json", "w")); json.dump([0, 1], open(pr / "segs" / "base.json", "w"))
    for k in (0, 1): subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=gray:s=64x64:r=30", "-frames:v", "120", str(pr / "segs" / f"{k:04d}.mp4")], check=True)
    for n in ("base.mp4", "base_bright.mp4"): shutil.copy(pr / "segs" / "0000.mp4", pr / n)
    for i in (5, 125, 130): (pr / "matte" / f"{i}.png").write_text("changed")
    for i in (5, 125): (pr / "matte" / "plain" / f"{i}.png").write_text(f"plain {i}")
    bre.ready(str(pr), [1]); got = {f.name: f.read_text() for f in (pr / "matte").glob("*.png")}; ok("picture put together again: plain masks, new numbers", got == {"5.png": "plain 125"} and (pr / "matte" / "plain").is_dir(), got); shutil.rmtree(pr)

def main():
    old = os.environ.get("OLD_WALL")                                     # another wall.py, to compare with
    for kind in os.environ.get("ONLY", "cap rest knit hair fair hand").split():
        pr = project(kind); src = pixels(pr); c, t = wall(pr); ok(f"{kind}: the run finishes", c == 0, t.strip()[-300:] if c else ""); m1, p1 = masks(pr), pixels(pr); q = seen(pr, kind); print("     ", q); sheet(pr, kind, f"{kind}.jpg")
        if old: o = project(kind, old); wall(o); print("  old ", seen(o, kind)); sheet(o, kind, f"{kind}_old.jpg")
        if old: wall(o, "--undo"); wall(o); print("  old, second run ", seen(o, kind)); sheet(o, kind, f"{kind}_old2.jpg")
        if kind in ("cap", "rest", "knit"): ok(f"{kind}: no strands beside the head", q["extra"] < 60, q["extra"]); ok(f"{kind}: no notches in the head", q["holes"] < 20, q["holes"]); ok(f"{kind}: stays as filmed", q["cap"] > .93, q["cap"]); kind == "knit" or ok(f"{kind}: no pale rim", q["rim"] < 122, q["rim"])
        if kind == "knit": ok("knit: the solid mask is not bitten", q["bite"] <= 4, q["bite"]); ok("knit: no glow outside the cap", q["glow"] <= 4, q["glow"]); ok("knit: the rim of the cap is kept", q["lost"] <= 10, q["lost"])
        if kind == "cap":
            c, _ = wall(pr, "--undo"); ok("undo: the first masks are back", c == 0 and masks(pr) == first(pr)); ok("undo: the first picture is back", (pixels(pr) == src).all())
            c, _ = wall(pr); ok("run, undo, run: the same masks", masks(pr) == m1); ok("run, undo, run: the same picture", (pixels(pr) == p1).all())
            wall(pr, "--undo"); c, t = wall(pr, "--try", "0.3,1"); ok("--try leaves the masks alone", c == 0 and masks(pr) == first(pr), t.strip()[-200:] if c else "")
            c, t = wall(pr, pre="import cv2, os, signal; me = os.getpid(); r = cv2.resize\ndef boom(*a, **k): os.kill(os.getpid(), signal.SIGABRT) if os.getpid() != me else None; return r(*a, **k)\ncv2.resize = boom"); print("     ", t.strip().splitlines()[-1]); ok("a killed worker is named, with its signal", c != 0 and "SIGABRT" in t and "Worker 1 of" in t); ok("after a crash the masks and the picture are the first ones", masks(pr) == first(pr) and (pixels(pr) == src).all() and not (pr / "base_bright.mp4").exists())
            c, t = wall(pr, pre="import os; del os.fork"); ok("without fork, as on Windows: finishes, the same masks", c == 0 and masks(pr) == m1, t.strip()[-300:] if c else ""); wall(pr, "--undo")
            c, t = wall(pr, pre="import os; del os.fork; import cv2; cv2.setNumThreads(1); n = [0]; r = cv2.GaussianBlur\ndef boom(*a, **k):\n    n[0] += 1\n    if n[0] == 40: raise RuntimeError('forced')\n    return r(*a, **k)\ncv2.GaussianBlur = boom"); ok("without fork: a failure is reported", c != 0 and "forced" in t and "Worker 1 of" in t and masks(pr) == first(pr))
            for f in list((pr / "matte").glob("*.png"))[:20]: os.replace(f, pr / "matte" / "plain" / f.name); imw(str(f), np.zeros((H, W), np.uint8))
            c, _ = wall(pr); ok("after a run that was stopped halfway: the same masks", masks(pr) == m1)
            wall(pr, "--undo"); shutil.rmtree(pr / "matte" / "plain"); [imw(str(f), np.zeros((H, W), np.uint8)) for f in (pr / "matte").glob("*.png")]; c, _ = wall(pr); ok("a project with masks changed by an older version: made again", masks(pr) == m1)
            shutil.rmtree(pr / "matte" / "plain"); wall(pr, "--undo"); ok("undo of a run by an older version: its masks go", not masks(pr))
        if kind in ("hair", "fair", "hand"):
            for k in ("hair", "bun", "curls", "strands"): ok(f"{kind}: {k} not chopped", q[k] > (.97 if k != "strands" else .9), q[k])
            if kind == "hand": ok("hand: a hand the mask missed is kept", q["hand"] > .9, q["hand"])
        shutil.rmtree(pr.parent)
    size("cap"); again(); print("pictures:", OUT); sys.exit(f"{len(bad)} failed" if bad else 0)
if __name__ == "__main__": main()
