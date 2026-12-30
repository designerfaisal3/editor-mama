#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Foyzul Islam. Editor Mama, https://github.com/designerfaisal3/editor-mama
"""make_hdr.py: writes engine/hlg.cube, the colour table that turns iPhone HDR (HLG, BT.2020) into normal video colour (BT.709).
Every ffmpeg can read it, so no special build is needed. HLG is made to be read as a normal picture; only the primaries need moving.
"""
import os, sys
import bre, numpy as np
N = 33; g = np.linspace(0, 1, N); b, gr, r = np.meshgrid(g, g, g, indexing="ij"); x = np.stack([r, gr, b], -1).reshape(-1, 3)
A, B = 1.09929682680944, .018053968510807                                    # BT.2020 / BT.709 share this curve
lin = np.where(x < 4.5 * B, x / 4.5, ((x + A - 1) / A) ** (1 / .45))
M = np.array([[1.660491, -.587641, -.072850], [-.124550, 1.132900, -.008349], [-.018151, -.100579, 1.118730]]); lin = (lin @ M.T).clip(0, 1)
y = np.where(lin < B, 4.5 * lin, A * lin ** .45 - (A - 1)).clip(0, 1)
from scipy.interpolate import CubicSpline
y = CubicSpline([0, .25, .5, .75, 1], [0, .215, .44, .70, .985], bc_type="natural")(y)                                            # a little depth back into the middle tones
l = y @ np.array([.2126, .7152, .0722]); y = (l[:, None] + (y - l[:, None]) * 1.1).clip(0, 1)
out = os.path.join(bre.SKILL, "engine", "hlg.cube")
with open(out, "w") as f: f.write(f"TITLE \"HLG 2020 to 709\"\nLUT_3D_SIZE {N}\n" + "".join("%.5f %.5f %.5f\n" % tuple(q) for q in y))
print(out, os.path.getsize(out))
