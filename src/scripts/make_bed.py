#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Foyzul Islam. Editor Mama, https://github.com/designerfaisal3/editor-mama
"""make_bed.py: a soft kalimba bed, composed and played here, so there is nothing to license.

  python3 scripts/make_bed.py reels/x/bed.wav --len 28 [--bpm 96] [--seed 1]

For family and quiet reels when the user has no track. Cut lengths that are multiples of 30/bpm seconds land on its beat. Skip it for religious reels.
"""
import argparse, wave
import bre
import numpy as np
from scipy.signal import butter, sosfilt, fftconvolve
a = argparse.ArgumentParser(); a.add_argument("out"); a.add_argument("--len", type=float, required=True); a.add_argument("--bpm", type=float, default=96); a.add_argument("--seed", type=int, default=1); a = a.parse_args()
SR = 48000; E = 30 / a.bpm; N = int((a.len + 3) * SR); rng = np.random.default_rng(a.seed); L, R = np.zeros(N), np.zeros(N); f = lambda m: 440 * 2 ** ((m - 69) / 12)
def put(t, x, pan, g):
    i = int(t * SR); x = x[:max(0, N - i)] * g; L[i:i + len(x)] += x * np.cos((pan + 1) * np.pi / 4); R[i:i + len(x)] += x * np.sin((pan + 1) * np.pi / 4)
def tine(m, v):                                                        # a plucked metal tongue: round body, short bright overtone, soft thumb
    n = int(SR * (1.9 if m < 66 else 1.4)); t = np.arange(n) / SR; h = f(m); x = np.sin(2 * np.pi * h * t) * np.exp(-t * (2.6 + (m - 60) * .05)) + .22 * np.sin(2 * np.pi * 2 * h * t + .3) * np.exp(-t * 6) + .10 * v * np.sin(2 * np.pi * 5.9 * h * t) * np.exp(-t * 26); k = int(.012 * SR); x[:k] += rng.normal(size=k) * np.linspace(.09, 0, k); x[:48] *= np.linspace(0, 1, 48); x[-2400:] *= np.linspace(1, 0, 2400); return x * v
def pad(ms, d):
    n = int(d * SR); t = np.arange(n) / SR; x = sum(np.sin(2 * np.pi * f(m) * t * (1 + c)) for m in ms for c in (-.0012, .0013)); e = np.minimum(1, np.minimum(t / .7, (d - t) / .8)).clip(0, 1); return x * e
CH = [(41, (57, 60, 65)), (36, (55, 60, 64)), (38, (57, 62, 65)), (34, (58, 62, 65))]                  # F  C  Dm  Bb
AR = [0, 2, 1, 2, 0, 2, 1, 2]; TUNE = [[81, 0, 84, 81, 77, 0, 79, 81], [79, 0, 84, 79, 76, 0, 77, 79], [77, 0, 81, 77, 74, 0, 77, 79], [82, 0, 81, 77, 79, 0, 0, 0], [81, 0, 84, 86, 84, 0, 81, 0], [79, 0, 76, 79, 84, 0, 79, 0], [77, 0, 81, 84, 81, 0, 77, 0], [82, 0, 81, 79, 77, 0, 0, 0]]
bars = max(1, round(a.len / (8 * E)))
for b in range(bars):
    t0 = b * 8 * E; end = b == bars - 1; bass, ch = CH[0] if end else CH[b % 4]; full = min(1, .55 + b * .15); put(t0, pad(ch, 8 * E + .9), 0, .020 * full); n = int(8 * E * SR); t = np.arange(n) / SR; put(t0, np.sin(2 * np.pi * f(bass) * t) * np.exp(-t * .8) * np.minimum(1, t / .02), 0, .15 * full)
    for i in range(8):
        h = rng.normal(0, .004)
        if not end or i < 3: put(max(0, t0 + i * E + h), tine(ch[AR[i]], .55 + .2 * (i % 4 == 0) + rng.uniform(-.05, .05)), -.35, .16)
        m = ([77, 0, 81, 0, 84, 0, 0, 0] if end else TUNE[b % 8])[i]
        if m and (b > 0 or i > 3): put(max(0, t0 + i * E + h), tine(m, .8 + .15 * (i % 4 == 0) + rng.uniform(-.06, .06)), .3, .17)
ir = np.arange(int(1.6 * SR)) / SR
def wet(x, s): r = np.random.default_rng(s).normal(size=len(ir)) * np.exp(-ir * 4.2); r = sosfilt(butter(2, [250, 4800], "band", fs=SR, output="sos"), r); return x + .2 * fftconvolve(x, r / np.sqrt((r ** 2).sum()))[:N]
y = np.stack([wet(L, 5), wet(R, 6)], 1)[:int((a.len + .02) * SR)]; k = int(1.4 * SR); y[-k:] *= np.linspace(1, 0, k)[:, None] ** 1.3; y = y / np.abs(y).max() * .7; w = wave.open(a.out, "wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((y * 32767).astype(np.int16).tobytes()); w.close(); print(f"{a.out}: {bars} bars at {a.bpm:g} bpm, one beat {2 * E:.3f}s, half a beat {E:.4f}s")
