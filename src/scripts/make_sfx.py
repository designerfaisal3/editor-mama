#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Foyzul Islam. Editor Mama, https://github.com/designerfaisal3/editor-mama
"""make_sfx.py: draws every sound effect from scratch into sfx/, so there is nothing to license.
Each file has a "peak": the moment inside it that must land on the picture. mix.py lines that moment up with the event."""
import json, os, wave
import bre
import numpy as np
from scipy.signal import butter, sosfilt, fftconvolve
SR = 48000; OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "sfx"); rng = np.random.default_rng(7); T = lambda d: np.arange(int(d * SR)) / SR
def bp(x, a, b, o=2): return sosfilt(butter(o, [a, b], "band", fs=SR, output="sos"), x)
def lp(x, f, o=2): return sosfilt(butter(o, f, "low", fs=SR, output="sos"), x)
def hp(x, f, o=2): return sosfilt(butter(o, f, "high", fs=SR, output="sos"), x)
def sweep(x, f0, f1, q=1.1, n=64):                              # noise through a moving band, block by block with overlap
    L = len(x); h = max(256, L // n); w = np.hanning(2 * h); y = np.zeros(L + 2 * h)
    for i in range(0, L, h):
        f = f0 * (f1 / f0) ** (i / L); s = x[max(0, i - h):i + h]; s = np.pad(s, (2 * h - len(s), 0)) if i < h else np.pad(s, (0, 2 * h - len(s))); y[i:i + 2 * h] += bp(s, max(40, f / 2 ** (q / 2)), min(21000, f * 2 ** (q / 2))) * w
    return y[h:h + L]
def room(x, d=.5, wet=.18, f=5200): n = T(d); ir = lp(rng.normal(size=len(n)), f) * np.exp(-n * 6.5 / d); ir /= np.sqrt((ir ** 2).sum()); y = np.pad(x, (0, len(ir) - 1)); return y + wet * fftconvolve(x, ir)
def tone(f, d, k): t = T(d); return np.sin(2 * np.pi * f * t) * np.exp(-t * k)
def bell(a, up, dn): return np.r_[np.linspace(0, 1, int(up * SR)) ** 2.2, np.linspace(1, 0, int(dn * SR)) ** 2.4] * a
S = {}
def add(name, x, peak, db, use): x = np.asarray(x, float); e = min(len(x), 240); x[-e:] *= np.linspace(1, 0, e); x = x / np.abs(x).max() * .89; S[name] = {"peak": peak, "db": db, "use": use}; w = wave.open(os.path.join(OUT, name + ".wav"), "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x * 32767).astype(np.int16).tobytes()); w.close()
os.makedirs(OUT, exist_ok=True); n = lambda L: rng.normal(size=L)
e = bell(1, .24, .34); add("whoosh_soft", room(sweep(n(len(e)), 350, 1900) * e, .4, .12), .24, -17, "a graphic or full-screen type arriving")
e = bell(1, .13, .2); add("whoosh_fast", room(sweep(n(len(e)), 700, 4200, 1.4) * e + .3 * sweep(n(len(e)), 200, 700) * e, .3, .1), .13, -14, "whip transition")
e = bell(1, .09, .16); add("swipe", sweep(n(len(e)), 1200, 3800, 1.2) * e, .09, -20, "a card or tag sliding")
t = T(.11); add("pop", np.sin(2 * np.pi * np.cumsum(330 + 620 * np.exp(-((t - .035) / .02) ** 2)) / SR) * np.exp(-t * 42) * np.minimum(1, t / .003), .02, -13, "an icon or chat bubble")
t = T(.05); add("tick", (np.sin(2 * np.pi * 2100 * t) * np.exp(-t * 190) + .5 * hp(n(len(t)), 3500) * np.exp(-t * 420)) * np.minimum(1, t / .0008), .003, -19, "a list line landing")
x = np.zeros(int(1.55 * SR)); at = .02
while at < 1.42: q = T(.035); k = (hp(n(len(q)), 1700) * np.exp(-q * 240) + .55 * np.sin(2 * np.pi * rng.uniform(380, 520) * q) * np.exp(-q * 150)) * rng.uniform(.55, 1); i = int(at * SR); x[i:i + len(q)] += k; at += rng.uniform(.065, .125)
add("typing", room(x, .16, .1), .02, -20, "text being typed")
x = np.zeros(int(1.4 * SR)); g = 0
for i in range(26): at = 1.25 * (1 - (1 - i / 26) ** .5) if 0 else 1.25 * (i / 26) ** 1.7; q = tone(1300 + 14 * i, .03, 170); j = int(at * SR); x[j:j + len(q)] += q * (.45 + .02 * i)
add("count", x, .0, -21, "a number counting up")
x = sum(a * tone(f, .9, k) for f, a, k in ((1318.5, 1, 5.5), (1975.5, .55, 7), (2637, .3, 9), (3951, .12, 14))); x[:96] *= np.linspace(0, 1, 96); add("ding", room(x, .7, .16), .004, -18, "the right answer, a tick mark")
t = T(.55); add("thud", lp(np.sin(2 * np.pi * np.cumsum(52 + 110 * np.exp(-t * 34)) / SR) * np.exp(-t * 11) + .22 * lp(n(len(t)), 900) * np.exp(-t * 60), 2600), .012, -13, "key phrase landing")
t = T(1.0); add("boom", room(np.tanh(1.5 * np.sin(2 * np.pi * np.cumsum(40 + 95 * np.exp(-t * 22)) / SR) * np.exp(-t * 5.2)) + .16 * lp(n(len(t)), 500) * np.exp(-t * 18), .8, .12, 900), .02, -13, "giant word behind the speaker")
t = T(.7); add("impact", room(np.tanh(2 * np.sin(2 * np.pi * np.cumsum(46 + 150 * np.exp(-t * 40)) / SR) * np.exp(-t * 9)) + .5 * lp(n(len(t)), 3200) * np.exp(-t * 34), .6, .16, 2600), .008, -12, "camera shake")
x = np.zeros(int(1.1 * SR)); 
for at, f, a in ((0, 520, 1), (.115, 760, .5), (.2, 640, .34), (.31, 900, .2)): q = T(.13); d = np.sin(2 * np.pi * np.cumsum(f * (1 + 1.5 * (q / .13) ** 1.6)) / SR) * np.exp(-q * 30) * np.minimum(1, q / .003); j = int(at * SR); x[j:j + len(q)] += a * d
e = bell(1, .1, .6); x[:len(e)] += .16 * sweep(n(len(e)), 1800, 380) * e; add("ripple", room(x, .9, .3, 4200), .012, -13, "puddle transition")
e = bell(1, .32, .62); L = len(e); t = np.arange(L) / SR; x = sum(np.sin(2 * np.pi * f * t + p) * (.6 + .4 * np.sin(2 * np.pi * r * t + p)) for f, r, p in zip(rng.uniform(2200, 6400, 9), rng.uniform(5, 11, 9), rng.uniform(0, 6, 9))) * .1 + .5 * sweep(n(L), 900, 3600); add("shimmer", room(x * e, .8, .3, 7000), .32, -20, "light leak")
x = np.zeros(int(.17 * SR)); 
for at, a in ((0, 1), (.075, .8)): q = T(.05); j = int(at * SR); x[j:j + len(q)] += a * bp(n(len(q)), 1100, 6500) * np.exp(-q * 130)
add("shutter", room(x, .15, .1), .004, -18, "b-roll picture, flash")
e = np.linspace(0, 1, int(1.2 * SR)) ** 2.6; t = np.arange(len(e)) / SR; add("riser", (sweep(n(len(e)), 300, 5200, 1.2) + .3 * np.sin(2 * np.pi * np.cumsum(180 * 4 ** (t / 1.2)) / SR)) * e, 1.18, -19, "building up to a reveal; ends exactly on the event")
json.dump(S, open(os.path.join(OUT, "sfx.json"), "w"), indent=1); print(len(S), "sounds")
