#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Foyzul Islam. Editor Mama, https://github.com/designerfaisal3/editor-mama
"""new_reel.py: start a reel folder from a raw clip.

  python3 scripts/new_reel.py reels/my-reel --video clip.mov --color "#1E6BFF" [--ratio 9:16] [--profile calm] [--music track.mp3]

Makes a steady 30 fps copy (phones record at a wobbling rate, which drifts the sound), turns HDR phone footage into normal
colour, and pulls out the voice. The raw clip is never changed.
"""
import argparse, os, shutil, sys
from bre import *

a = argparse.ArgumentParser(); a.add_argument("proj"); a.add_argument("--video", required=True); a.add_argument("--later", action="store_true", help="only the sound now; start.py starts the picture itself"); a.add_argument("--color"); a.add_argument("--ratio", default="9:16", choices=SIZES); a.add_argument("--profile"); a.add_argument("--music"); a = a.parse_args()
os.makedirs(a.proj, exist_ok=True); d = probe(a.video); v = next((s for s in d["streams"] if s["codec_type"] == "video"), None) or die("no picture in this file"); au = [s for s in d["streams"] if s["codec_type"] == "audio"]
if not au: die("this clip has no sound, so there is no speech to cut or caption")
rot = next((int(x.get("rotation", 0)) for x in v.get("side_data_list", []) if "rotation" in x), 0); w, h = int(v["width"]), int(v["height"])
if abs(rot) % 180 == 90: w, h = h, w
W, H = SIZES[a.ratio]; k = min(1, max(W / w, H / h) * 1.12)          # keep a little spare size for the punch-ins, never upscale here
bw, bh = round(w * k / 2) * 2, round(h * k / 2) * 2; vf = []; tag = lambda m, r: f"in_color_matrix={m}:in_range={r}"
flags = "bilinear" if k < .7 else "lanczos"                              # going down a lot, the plain one looks the same and is much quicker. Always shrink first: four times fewer pixels to colour
if v.get("color_transfer") == "arib-std-b67":                           # iPhone HDR: our own colour table, so any ffmpeg will do
    lut = P(SKILL, "engine", "hlg.cube").replace("\\", "/").replace(":", "\\:").replace("'", r"'\\\''"); vf += [f"scale={bw}:{bh}:flags={flags}:{tag('bt2020', 'tv')}:out_range=pc", "format=gbrp10le", f"lut3d='{lut}':interp=tetrahedral", "scale=out_color_matrix=bt709:out_range=tv"]
elif v.get("color_transfer") == "smpte2084" and b"zscale" in run(["ffmpeg", "-hide_banner", "-filters"]).stdout: vf += [f"scale={bw}:{bh}:flags={flags}", "zscale=t=linear:npl=203,format=gbrpf32le,zscale=p=bt709,tonemap=mobius:desat=0,zscale=t=bt709:m=bt709:r=tv"]
else:
    if v.get("color_transfer") == "smpte2084": print("WARN  HDR10 clip and this ffmpeg can't convert it: colours may look washed out. Turn HDR off on the camera, or install a full ffmpeg.")
    vf.append(f"scale={bw}:{bh}:flags={flags}:out_color_matrix=bt709:out_range=tv" + (":in_color_matrix=bt709" if v.get("color_space", "unknown") in ("unknown", "bt709") and min(w, h) >= 700 else ""))
vf += [f"fps={FPS}:start_time=0", "setsar=1", "format=yuv420p"]
run(["ffmpeg", "-y", "-v", "error", "-i", a.video, "-map", "0:a:0", "-ac", "1", "-ar", "48000", "-af", "aresample=async=1:first_pts=0", "-c:a", "pcm_s16le", P(a.proj, "voice.wav")])
T = float(d["format"]["duration"]); n = max(1, int(float(v.get("duration", T)) * FPS + .001)); print(f"{w}x{h} {T:.1f}s -> base {bw}x{bh} {FPS}fps", flush=True)
jsave(P(a.proj, ".base.json"), {"video": os.path.abspath(a.video), "vf": ",".join(vf), "n": n, "size": [bw, bh], "light": k < .7})
if not a.later: ready(a.proj)
ed = {"color": a.color or "", "ratio": a.ratio}
if a.profile:
    f = a.profile if os.path.exists(a.profile) else P(SKILL, "profiles", a.profile + ".json"); p = {k: v for k, v in jload(f).items() if k != "about"}; ed = {**p, **{x: y for x, y in ed.items() if y}}; ed["own"] = {k: v for k, v in p.items() if k not in ("color", "ratio")}
if a.music: shutil.copy(a.music, P(a.proj, "music" + os.path.splitext(a.music)[1])); ed["music"] = {"file": "music" + os.path.splitext(a.music)[1], "db": -20}
ed.setdefault("captions", {}); ed.setdefault("scenes", []); ed.setdefault("fx", [])
if not os.path.exists(P(a.proj, "edit.json")): jsave(P(a.proj, "edit.json"), ed)
if not a.later: print(f"ready: {a.proj}\nnext: python3 {os.path.join(HERE, 'transcribe.py')} {a.proj}")
