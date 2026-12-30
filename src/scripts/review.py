#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Foyzul Islam. Editor Mama, https://github.com/designerfaisal3/editor-mama
"""review.py: a page where the user pauses, draws on the picture and writes what to change.

  python3 scripts/review.py reels/x --video draft.mp4                 # review.html, one file: open on a phone or publish as an artifact
  python3 scripts/review.py reels/x --video draft.mp4 --serve         # on this computer: notes arrive in reels/x/notes.json by themselves
  python3 scripts/review.py reels/x --video draft.mp4 --show          # notes.json -> notes.jpg: every marked frame with the drawing on it
Pasted notes (from the phone page) can be saved as notes.txt; --show reads those too.
"""
import argparse, base64, http.server, tempfile
from bre import *
a = argparse.ArgumentParser(); a.add_argument("proj"); a.add_argument("--video", required=True); a.add_argument("--serve", action="store_true"); a.add_argument("--show", action="store_true"); a.add_argument("--port", type=int, default=8765); a.add_argument("--height", type=int, default=854); a = a.parse_args(); pl = resolve(a.proj, write=False); name = os.path.basename(os.path.abspath(a.proj))
if a.show:
    import cv2; from render import _rgb
    j = P(a.proj, "notes.json"); notes = jload(j)["notes"] if os.path.exists(j) else []
    if not notes and os.path.exists(P(a.proj, "notes.txt")):
        for m in re.finditer(r"\[([\d.]+)s(.*?)\]\s*(.*)", open(P(a.proj, "notes.txt"), encoding="utf-8").read()):
            b = re.search(r"x(\d+)-(\d+)% y(\d+)-(\d+)%", m[2]); s = []
            if b: x0, x1, y0, y1 = (int(z) / 100 for z in b.groups()); s = [{"c": "#ffd34d", "p": [[x0, y0], [x1, y0], [x1, y1], [x0, y1], [x0, y0]]}]
            notes.append({"t": float(m[1]), "text": m[3], "strokes": s})
    if not notes: die("no notes yet")
    th = []
    for i, n in enumerate(notes):
        f = tempfile.mktemp(".png"); run(["ffmpeg", "-y", "-v", "error", "-ss", max(0, n["t"] - .001), "-i", a.video, "-frames:v", "1", "-vf", "scale=360:-2", f]); im = imr(f); os.remove(f); h, w = im.shape[:2]
        for s in n["strokes"]: q = (np.array(s["p"]) * [w, h]).astype(np.int32); c = tuple(int(z * 255) for z in _rgb(s["c"])[::-1]); cv2.polylines(im, [q], False, c, 5, cv2.LINE_AA)
        im = np.pad(im, ((34, 4), (4, 4), (0, 0))); cv2.putText(im, f"#{i + 1}  {n['t']:.2f}s", (8, 25), cv2.FONT_HERSHEY_SIMPLEX, .7, (255, 255, 255), 2, cv2.LINE_AA); th.append(im); print(f"#{i + 1} {n['t']:.2f}s  {n['text']}")
    while len(th) % 5 and len(th) > 5: th.append(np.zeros_like(th[0]))
    imw(P(a.proj, "notes.jpg"), np.vstack([np.hstack(th[i:i + 5]) for i in range(0, len(th), 5)])); print(P(a.proj, "notes.jpg")); raise SystemExit
t = P(a.proj, "review.mp4"); run(["ffmpeg", "-y", "-v", "error", "-i", a.video, "-vf", f"scale=-2:'min(ih,{a.height})'", "-c:v", "libx264", "-preset", "medium", "-crf", "27", "-g", "15", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "96k", "-movflags", "+faststart", t])
b64 = lambda f: base64.b64encode(open(f, "rb").read()).decode(); F = lambda n: P(SKILL, "fonts", n + ".woff2")
font = "".join(f'@font-face{{font-family:"Hind";src:url(data:font/woff2;base64,{b64(F(f"hind-{s}-{w}"))}) format("woff2");font-weight:{w};unicode-range:{r}}}' for w in (500, 700) for s, r in (("bengali", "U+0964-0965,U+0980-09FE,U+200C-200D,U+25CC"), ("latin", "U+0000-00FF,U+2000-200B,U+2010-206F")))
data = {"id": name, "dur": pl["dur"], "serve": a.serve, "src": "/review.mp4" if a.serve else "data:video/mp4;base64," + b64(t), "words": [[w["w"], w["s"], w["e"]] for w in pl["words"]], "scenes": [[s["type"], round(s["s"], 2), round(s["e"], 2)] for s in pl["scenes"]]}
h = open(P(SKILL, "engine", "review.html"), encoding="utf-8").read().replace("/*FONT*/", font).replace("--main:#ff5a1f;--on:#fff", f"--main:{pl['theme']['main']};--on:{pl['theme']['onMain']}").replace("/*DATA*/{}", json.dumps(data, ensure_ascii=False).replace("</", "<\\/"))
if not a.serve: o = P(a.proj, "review.html"); open(o, "w", encoding="utf-8").write(h); print(f"{o}  {os.path.getsize(o) / 1e6:.1f} MB"); raise SystemExit
class S(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *_): pass
    def out(self, b, ct, code=200, extra=()): self.send_response(code); self.send_header("Content-Type", ct); self.send_header("Content-Length", str(len(b))); [self.send_header(*e) for e in extra]; self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        if self.path == "/": return self.out(h.encode(), "text/html; charset=utf-8")
        if self.path != "/review.mp4": return self.out(b"", "text/plain", 404)
        d = open(t, "rb").read(); m = re.match(r"bytes=(\d+)-(\d*)", self.headers.get("Range", ""))
        if not m: return self.out(d, "video/mp4", 200, [("Accept-Ranges", "bytes")])
        s, e = int(m[1]), min(int(m[2] or len(d) - 1), len(d) - 1); self.out(d[s:e + 1], "video/mp4", 206, [("Accept-Ranges", "bytes"), ("Content-Range", f"bytes {s}-{e}/{len(d)}")])
    def do_POST(self):
        n = int(self.headers.get("Content-Length", 0))
        if self.path != "/notes" or n > 5_000_000 or "json" not in self.headers.get("Content-Type", ""): return self.out(b"", "text/plain", 400)
        d = json.loads(self.rfile.read(n)); jsave(P(a.proj, "notes.json"), d); print(d.get("text", ""), flush=True); self.out(b"ok", "text/plain")
print(f"open http://127.0.0.1:{a.port}   notes land in {P(a.proj, 'notes.json')}", flush=True); http.server.ThreadingHTTPServer(("127.0.0.1", a.port), S).serve_forever()
