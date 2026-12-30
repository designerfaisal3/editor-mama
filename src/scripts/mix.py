#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Foyzul Islam. Editor Mama, https://github.com/designerfaisal3/editor-mama
"""mix.py: voice first, sounds on the frame they belong to, music that ducks. Writes mix.wav at -14 LUFS (edit.json "lufs" to change). render.py calls this."""
import argparse, wave
from bre import *
a = argparse.ArgumentParser(); a.add_argument("proj"); a = a.parse_args(); pl = resolve(a.proj); SR = 48000; N = int(pl["dur"] * SR); ed = jload(P(a.proj, "edit.json"))
def rd(f, af=None): return np.frombuffer(run(["ffmpeg", "-v", "error", "-i", f] + (["-af", af] if af else []) + ["-ac", "2", "-ar", str(SR), "-f", "f32le", "-"]).stdout, np.float32).reshape(-1, 2).copy()
def lufs(x):
    p = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", "-af", "ebur128=peak=true", "-f", "null", "-"], input=x.astype(np.float32).tobytes(), capture_output=True).stderr.decode(); q = p[p.rfind("Summary"):]
    return float(re.search(r"I:\s+(-?[\d.]+|-inf)", q)[1]), float(re.search(r"Peak:\s+(-?[\d.]+|-inf)", q)[1])
fixv = lambda x: np.pad(x, ((0, max(0, N - len(x))), (0, 0)))[:N]
vo = ed.get("voice", {}); chain = ["highpass=f=80"] + ([f"afftdn=nr={vo.get('denoise', 8)}:nf=-45"] if vo.get("denoise", 8) else []) + ["equalizer=f=250:t=q:w=1.1:g=-1.5", "equalizer=f=3400:t=q:w=1:g=2", "acompressor=threshold=0.09:ratio=3:attack=6:release=140:makeup=1.6"]
v = fixv(rd(P(a.proj, "voice_cut.wav"), ",".join(chain))); TG = float(ed.get("lufs", -14)); i, _ = lufs(v); v *= 10 ** ((TG - 1.5 - i) / 20) if np.isfinite(i) else 1
fx = np.zeros((N, 2), np.float32); sm = jload(P(SKILL, "sfx", "sfx.json")); g = ed.get("sfx_db", 0); C = {}
for e in pl["sounds"]:
    s = sm[e["name"]]; x = C.setdefault(e["name"], rd(P(SKILL, "sfx", e["name"] + ".wav"))); k = int((e["t"] - s["peak"]) * SR); x = x[max(0, -k):]; k = max(0, k); n = min(len(x), N - k)
    if n > 0: fx[k:k + n] += x[:n] * 10 ** ((s["db"] + e["db"] + g) / 20)
out = v + fx; m = pl.get("music")
if m and m.get("file"):
    f = m["file"] if os.path.isabs(m["file"]) else P(a.proj, m["file"]); os.path.exists(f) or die(f"music {m['file']} not found"); x = rd(f)[int(m.get("start", 0) * SR):]; len(x) > SR or die("the music is shorter than its start time"); x = np.tile(x, (N // len(x) + 1, 1))[:N]; q, _ = lufs(x); x *= 10 ** ((TG + m.get("db", -20) + 8 - q) / 20)
    # duck: follow the voice, down fast, back up slowly in the pauses
    h = SR // 100; r = np.sqrt((v[:N // h * h].mean(1).reshape(-1, h) ** 2).mean(1)); on = (r > 10 ** (-38 / 20)).astype(np.float32); d = np.zeros(len(on)); c = 0.
    for j, z in enumerate(on): c += (z - c) * (.35 if z > c else .035); d[j] = c
    k = np.interp(np.arange(N), np.arange(len(d)) * h, 10 ** (-8 * d / 20)); fo = int(min(1.6, pl["dur"] / 4) * SR); k[-fo:] *= np.linspace(1, 0, fo) ** 1.5; k[:int(.04 * SR)] *= np.linspace(0, 1, int(.04 * SR)); out = out + x * k[:, None].astype(np.float32)
i, _ = lufs(out); out *= 10 ** ((TG - i) / 20); before = np.abs(out).max(1)
def limit(x, c=10 ** (-1.6 / 20)):                                        # look-ahead peak limiter
    from scipy.ndimage import maximum_filter1d, uniform_filter1d
    p = np.abs(x).max(1); w = 2 * int(.004 * SR) + 1; gn = np.minimum(1, c / np.maximum(maximum_filter1d(p, w), 1e-9)); return x * uniform_filter1d(gn, w)[:, None]
out = limit(out); i, pk = lufs(out); out = limit(out * 10 ** ((TG - i) / 20)); i, pk = lufs(out); h = 480; n = len(out) // h; big = np.sqrt((before[:n * h].reshape(n, h) ** 2).mean(1)); now = np.sqrt((np.abs(out).max(1)[:n * h].reshape(n, h) ** 2).mean(1)); sq = 20 * np.log10((big + 1e-9) / (now + 1e-9)); sq = float(np.percentile(sq[big > .05], 95)) if (big > .05).any() else 0.
w = wave.open(P(a.proj, "mix.wav"), "wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((out.clip(-1, 1) * 32767).astype(np.int16).tobytes()); w.close(); print(f"mix: {i:.1f} LUFS, peak {pk:.1f} dBTP, {len(pl['sounds'])} sounds" + (", music" if m else ", no music") + f", limiter holds back {max(0, sq):.1f} dB" + ("  <- voice is squashed: lower \"lufs\"" if sq > 5 else ""))
