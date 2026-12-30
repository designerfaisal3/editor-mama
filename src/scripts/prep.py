#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Foyzul Islam. Editor Mama, https://github.com/designerfaisal3/editor-mama
"""prep.py: the background worker behind start.py. Makes the light working copy of the clip, piece by piece, in the order segs/want.json asks for. Not to be run by hand."""
import threading
from bre import *
proj = sys.argv[1]; box = P(proj, "segs"); live = P(box, "alive"); stop = threading.Event()
if busy(proj, 8): raise SystemExit
def beat():
    while not stop.is_set(): open(live, "w").close(); stop.wait(3)
threading.Thread(target=beat, daemon=True).start()
try:
    while True:
        k = next((k for k in jload(P(box, "want.json"), []) if not os.path.exists(seg(proj, k))), None)
        if k is None: break
        make_seg(proj, k)
except RuntimeError as e:
    with open(P(box, "error.txt"), "w", encoding="utf-8") as f: f.write(str(e))
finally: stop.set(); os.path.exists(live) and os.remove(live)
