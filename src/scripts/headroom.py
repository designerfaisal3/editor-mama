#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Foyzul Islam. Editor Mama, https://github.com/designerfaisal3/editor-mama
"""headroom.py: make room above a head that sits too high, so big text can stand behind it.

  python3 scripts/headroom.py reels/x             # after cut.py and matte.py --face. Decides how much by itself
  python3 scripts/headroom.py reels/x --px 300    # or say how far down the picture moves (in pixels of base.mp4)
  python3 scripts/headroom.py reels/x --undo

The picture moves down and the wall above is continued upward from its own top edge; the same strip leaves the bottom. It works for a camera that stands still in front of
a plain or out-of-focus background. Anything else (shelves, windows, a moving phone) would show streaks, so it says no. --force overrules that: look at the stills after.
"""
import argparse, shutil
from bre import *
import cv2
a = argparse.ArgumentParser(); a.add_argument("proj"); a.add_argument("--px", type=int); a.add_argument("--to", type=float, default=.235); a.add_argument("--force", action="store_true"); a.add_argument("--undo", action="store_true"); a = a.parse_args()
base, keep, ff = P(a.proj, "base.mp4"), P(a.proj, "base_before.mp4"), P(a.proj, "face.json"); mt, rf = P(a.proj, "matte"), P(a.proj, "room.json")
def shift(f, d): j = jload(f); mv = lambda q: [q[0], round(q[1] + d, 4), q[2]]; j["default"] = mv(j["default"]); j["pieces"] = [mv(q) for q in j["pieces"]]; j["high"] = [round(q + d, 4) for q in j.get("high", [])]; jsave(f, j)
if not os.path.exists(ff): die("run  matte.py --face  first: I need to know where the head is")
if a.undo:
    if not os.path.exists(keep): die("nothing to undo")
    shift(ff, -jload(rf)["down"]); os.remove(rf); os.replace(keep, base); shutil.rmtree(mt, ignore_errors=True); print("back to the picture as it was"); raise SystemExit
if os.path.exists(keep): die("already done once. Use --undo first")
if jload(P(a.proj, "cut.json")).get("file", "base.mp4") != "base.mp4": die("this is for a talking clip cut with cut.py")
v = next(s for s in probe(base)["streams"] if s["codec_type"] == "video"); W, H, N = int(v["width"]), int(v["height"]), int(v["nb_frames"]); q = jload(ff); tops = [f[1] - f[2] / 2 for f in q["pieces"]]; top = float(np.median(tops)); S = a.px or round((a.to - top) * H)
if S < .03 * H: print(f"there is room already: the head starts {top:.0%} down"); raise SystemExit
S = min(S, round(.20 * H)); fr = Frames(base); band = max(6, round(.006 * H)); rows = []; prob = []
for i in np.linspace(0, N - 1, 14).astype(int): rows.append(fr.get(int(i))[:band].astype(np.float32).mean(0))
fr.close(); R = np.stack(rows); soft = np.stack([cv2.GaussianBlur(r[None], (0, 0), W * .012, borderType=cv2.BORDER_REPLICATE)[0] for r in R]); detail = float(np.abs(R - soft).mean()); move = float(np.abs(soft - np.median(soft, 0)).mean(1).max())
if min(tops) < .02: prob.append("the head touches the top edge in some shots")
if detail > 3.2: prob.append(f"there is too much detail along the top edge ({detail:.1f})")
if move > 7: prob.append(f"the background moves or changes light ({move:.1f})")
if prob and not a.force: print("NO   " + "; ".join(prob) + ". Leave the frame as it is: use `pop`, `stack` or `full` instead of `behind`."); raise SystemExit(2)
# ---- continue the wall: the top edge, smoothed over time, with a little of the camera's own grain ------------------------------------
J = min(round(.047 * H), max(8, round(min(tops) * H * .8))); ramp = np.linspace(0, 1, J, dtype=np.float32)[:, None, None]; rng = np.random.default_rng(1); G = [cv2.GaussianBlur(rng.normal(0, 1.6, (S + J, W)).astype(np.float32), (0, 0), .8) for _ in range(5)]; G = [cv2.merge([g] * 3) for g in G]
far = np.linspace(1, 0, S + J, dtype=np.float32)[:, None, None] ** .6; tmp = P(a.proj, "_room.mp4"); fr = Frames(base); m = None
e = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-c:v", "libx264", "-preset", "veryfast", "-crf", "13", "-g", "15", "-bf", "0", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv", tmp], stdin=subprocess.PIPE)
for i in range(N):
    f = fr.get(i); r = cv2.GaussianBlur(f[:band].astype(np.float32).mean(0, keepdims=True), (0, 0), W * .008, borderType=cv2.BORDER_REPLICATE); m = r if m is None else m * .9 + r * .1
    soft = cv2.GaussianBlur(m, (0, 0), W * .035, borderType=cv2.BORDER_REPLICATE); wall = cv2.add(m * (1 - far) + soft * far, G[i % 5]); out = np.empty((H, W, 3), np.uint8); out[S:] = f[:H - S]; out[:S] = wall[:S].clip(0, 255); out[S:S + J] = (f[:J] * ramp + wall[S:] * (1 - ramp)).clip(0, 255); e.stdin.write(out.tobytes())
e.stdin.close(); fr.close()
if e.wait(): die("ffmpeg could not write the new picture")
os.replace(base, keep); os.replace(tmp, base); shift(ff, S / H); jsave(rf, {"down": round(S / H, 4)}); shutil.rmtree(mt, ignore_errors=True)
print(f"moved down {S} px: the head now starts {top + S / H:.0%} down. Look at the stills: no line should show where the wall was continued. --undo brings the old picture back")
