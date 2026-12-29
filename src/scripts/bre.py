"""bre.py: shared parts. Paths, model downloads, frame reading, and edit.json -> plan.json."""
import colorsys, hashlib, importlib.util, json, os, pathlib, re, shutil, subprocess, sys, tarfile, urllib.error, urllib.request

# setup.py keeps the packages in their own folder, so nothing on the computer is disturbed. Any script started with plain python3 moves itself there
for _s in (sys.stdout, sys.stderr):                                     # Windows would otherwise stop at the first Bangla letter
    if hasattr(_s, "reconfigure"): _s.reconfigure(encoding="utf-8", errors="replace")
os.environ["PYTHONUTF8"] = "1"
HOME = os.environ.get("EDITOR_MAMA_HOME", os.path.join(os.path.expanduser("~"), ".editor-mama"))
os.environ["PATH"] = os.environ.get("PATH", "") + os.pathsep + os.path.join(HOME, "bin")      # our own ffmpeg, only used when the computer has none
_py = os.path.join(HOME, "venv", "Scripts" if os.name == "nt" else "bin", "python.exe" if os.name == "nt" else "python")
if any(importlib.util.find_spec(m) is None for m in ("numpy", "scipy", "cv2", "onnxruntime", "sherpa_onnx", "playwright")):
    if os.path.exists(_py) and not os.environ.get("EDITOR_MAMA_IN"): sys.exit(subprocess.call([_py, *sys.argv], env={**os.environ, "EDITOR_MAMA_IN": "1"}))
    sys.exit("ERROR  not set up yet. Run:  python3 " + os.path.join(os.path.dirname(os.path.abspath(__file__)), "setup.py") + " --install")
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
MODELS = os.path.join(HOME, "models")
# every download is a fixed file with a known fingerprint: a changed or broken file is refused
GET = {
    "speech-bn": ("https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/sherpa-onnx-streaming-zipformer-bn-vosk-2026-02-09.tar.bz2", "1bc89d81ee33ba7ddef8454736aeeb55e3cc1593274272485c6da342202b4b18"),
    "person.onnx": ("https://media.githubusercontent.com/media/opencv/opencv_zoo/48b10fa505aeb51fbd127fc60a5c660040e823b7/models/human_segmentation_pphumanseg/human_segmentation_pphumanseg_2023mar.onnx", "552d8a984054e59b5d773d24b9b12022b22046ceb2bbc4c9aaeaceb36a9ddf24"),
    "edge.onnx": ("https://github.com/yakhyo/modnet/releases/download/weights/modnet_photographic.onnx", "5069a5e306b9f5e9f4f2b0360264c9f8ea13b257c7c39943c7cf6a2ec3a102ae"),
    "face.onnx": ("https://media.githubusercontent.com/media/opencv/opencv_zoo/48b10fa505aeb51fbd127fc60a5c660040e823b7/models/face_detection_yunet/face_detection_yunet_2023mar.onnx", "8f2383e4dd3cfbb4553ea8718107fc0423210dc964f9f4280604804ed2552fa4"),
    "speech-second": ("https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/sherpa-onnx-whisper-turbo.tar.bz2", None),
}
# ffmpeg and ffprobe, ready to run, for a computer that has none
TOOLS = {
    "darwin-arm64": ("a90e3db6a3fd35f6074b013f948b1aa45b31c6375489d39e572bea3f18336584", "bb2db6f5d8cef919da12fbf592119a987202a8c060a886f3cab091f9cab90b64"),
    "darwin-x64": ("ebdddc936f61e14049a2d4b549a412b8a40deeff6540e58a9f2a2da9e6b18894", "fa3add0ce901f7241abe0dfc0155d958fc834aca3f8ce61f87cc712ae669c1e0"),
    "win32-x64": ("04e1307997530f9cf2fe35cba2ca7e8875ca91da02f89d6c7243df819c94ad00", "3a7e2dc003dc2cd1472827e4c7c4f056ae1ae0ae7c5bbc580c99b49827351ba4"),
    "linux-x64": ("e7e7fb30477f717e6f55f9180a70386c62677ef8a4d4d1a5d948f4098aa3eb99", "4f231a1960d83e403d08f7971e271707bec278a9ae18e21b8b5b03186668450d"),
}
FPS = 30

# ---- small helpers -------------------------------------------------------------------------------------------------
def die(msg): sys.exit("ERROR  " + msg)
def run(cmd, **k):
    r = subprocess.run([str(c) for c in cmd], capture_output=True, **k)
    if r.returncode: die(f"{cmd[0]} failed:\n" + r.stderr.decode(errors="replace")[-1500:])
    return r
def jload(p, default=None):
    if not os.path.exists(p):
        if default is not None: return default
        die(f"{p} is missing")
    with open(p, encoding="utf-8") as f:
        try: return json.load(f)
        except json.JSONDecodeError as e: die(f"{p} is not valid JSON: {e}")
def jsave(p, d):
    with open(p, "w", encoding="utf-8") as f: json.dump(d, f, ensure_ascii=False, indent=1)
def probe(path):
    d = json.loads(run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", path]).stdout)
    return d
def P(proj, *a): return os.path.join(proj, *a)

def fetch(url, dst):
    """download to a file. Python from python.org on a Mac comes without security certificates: then use the ones from certifi"""
    def go(ctx=None):
        with urllib.request.urlopen(url, timeout=60, context=ctx) as r, open(dst, "wb") as f: shutil.copyfileobj(r, f, 1 << 20)
    try: go()
    except urllib.error.URLError as e:
        if "CERTIFICATE_VERIFY_FAILED" not in str(e): raise
        import certifi, ssl; go(ssl.create_default_context(cafile=certifi.where()))

def imr(path, flag=1):
    """cv2.imread that also opens folders with a Bangla name on Windows"""
    import cv2; return cv2.imdecode(np.fromfile(path, np.uint8), flag) if os.path.exists(path) else None
def imw(path, im, opt=()):
    import cv2; ok, b = cv2.imencode(os.path.splitext(path)[1], im, list(opt)); b.tofile(path) if ok else die(f"can't write {path}")

def model(name):
    """Path of a model, downloaded once from its official place and checked."""
    os.makedirs(MODELS, exist_ok=True); dst = os.path.join(MODELS, name)
    if os.path.exists(dst): return dst
    url, want = GET[name]; print(f"downloading {name} (first time only)", flush=True); tmp = dst + ".part"
    try: fetch(url, tmp)
    except Exception as e: die(f"could not download {name}: {e}\nFrom: {url}\nIn a Claude chat, allow github.com and githubusercontent.com under Settings > Capabilities; on a computer, check the internet connection.")
    h = hashlib.sha256()
    with open(tmp, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""): h.update(c)
    if want and h.hexdigest() != want: os.remove(tmp); die(f"{name}: the downloaded file is not the one this version was tested with. Try again; if it repeats, email hey@foyzulislam.me.")
    if url.endswith(".tar.bz2"):
        box = dst + ".new"; os.makedirs(box, exist_ok=True)
        with tarfile.open(tmp) as t:
            try: t.extractall(box, filter="data")
            except TypeError: t.extractall(box)                              # older Python without the filter option
        os.remove(tmp); os.replace(os.path.join(box, os.listdir(box)[0]), dst); os.rmdir(box)
    else: os.replace(tmp, dst)
    return dst

def tools():
    """Put ffmpeg and ffprobe into our own folder. No Homebrew, no administrator password"""
    import platform; sy, m = platform.system(), platform.machine().lower(); k = {"Darwin": "darwin-arm64" if m == "arm64" else "darwin-x64", "Windows": "win32-x64", "Linux": "linux-x64" if m in ("x86_64", "amd64") else ""}.get(sy, "")
    if k not in TOOLS: die("there is no ready-made ffmpeg for this computer")
    d = os.path.join(HOME, "bin"); os.makedirs(d, exist_ok=True)
    for n, want in zip(("ffmpeg", "ffprobe"), TOOLS[k]):
        dst = os.path.join(d, n + (".exe" if sy == "Windows" else "")); tmp = dst + ".part"
        if os.path.exists(dst): continue
        print(f"downloading {n} (first time only)", flush=True)
        try: fetch(f"https://github.com/eugeneware/ffmpeg-static/releases/download/b6.1.1/{n}-{k}", tmp)
        except Exception as e: die(f"could not download {n}: {e}")
        with open(tmp, "rb") as f: h = hashlib.sha256(f.read()).hexdigest()
        if h != want: os.remove(tmp); die(f"{n}: the downloaded file is not the one this version was tested with. Try again; if it repeats, email hey@foyzulislam.me.")
        os.chmod(tmp, 0o755); os.replace(tmp, dst)

# ---- frames of the base clip, by index ---------------------------------------------------------------------------------
class Frames:
    def __init__(self, path, size=None, base=True):
        self.base = base
        s = next(x for x in probe(path)["streams"] if x["codec_type"] == "video")
        self.path = path; self.n = int(s.get("nb_frames") or 0); self.w, self.h = size or (int(s["width"]), int(s["height"])); self.size = size; self.p = None; self.i = -1; self.f = None
        if not base: self.n = 0
    def _open(self, i):
        self.close(); vf = ["-vf", ("" if self.base else f"fps={FPS},") + f"scale={self.w}:{self.h}" + (":in_color_matrix=bt709:in_range=tv" if self.base else "")]
        cmd = ["ffmpeg", "-v", "error"] + (["-ss", f"{max(0, i - .5) / FPS:.5f}"] if i else []) + ["-i", self.path] + vf + ["-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
        self.p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, bufsize=1 << 24); self.i = i - 1
    def get(self, i):
        if self.n: i = min(max(0, i), self.n - 1)
        if i == self.i and self.f is not None: return self.f
        if self.p is None or i <= self.i or i > self.i + 45: self._open(i)
        while self.i < i:
            b = self.p.stdout.read(self.w * self.h * 3)
            if len(b) < self.w * self.h * 3:
                if self.f is None: die(f"no frame {i} in {self.path}")
                self.i = i; return self.f                     # past the end: hold the last frame
            self.i += 1; self.f = np.frombuffer(b, np.uint8).reshape(self.h, self.w, 3)
        return self.f
    def close(self):
        if self.p: self.p.stdout.close(); self.p.kill(); self.p.wait(); self.p = None

# ---- colour: everything on screen is derived from one main colour ----------------------------------------------------------
def _rgb(h): h = h.lstrip("#"); return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
def _hex(c): return "#" + "".join(f"{round(max(0, min(1, x)) * 255):02x}" for x in c)
def _mix(a, b, k): return tuple(x + (y - x) * k for x, y in zip(a, b))
def _lum(c): return sum(w * (x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4) for w, x in zip((.2126, .7152, .0722), c))
def contrast(a, b): a, b = sorted((_lum(a), _lum(b)), reverse=True); return (a + .05) / (b + .05)
def _toward(c, bg, light, want):
    h, l, s = colorsys.rgb_to_hls(*c)
    for _ in range(60):
        q = colorsys.hls_to_rgb(h, l, s)
        if contrast(q, bg) >= want: return q
        l = min(1, l + .015) if light else max(0, l - .015)
    return q
def theme(main):
    if not re.fullmatch(r"#[0-9a-fA-F]{6}", main or ""): die(f"main colour must look like #1E90FF, got {main!r}")
    m = _rgb(main); ink = _mix(m, (.035, .035, .045), .90); paper = _mix(m, (1, 1, 1), .925); white = (1, 1, 1)
    # large bold type: white is preferred on the main colour, dark ink when white would be hard to read
    on = white if contrast(white, m) >= 3 else ink
    return dict(main=_hex(m), ink=_hex(ink), paper=_hex(paper), text="#ffffff", onMain=_hex(on), altOnMain=_hex(_mix(on, m, .0) if on == ink else _toward(_mix(m, (0, 0, 0), .55), m, False, 3)),
                mainOnInk=_hex(_toward(m, ink, True, 5)), mainOnPaper=_hex(_toward(m, paper, False, 3.6)))

# ---- edit.json -> plan.json ---------------------------------------------------------------------------------------------------
SIZES = {"9:16": (1080, 1920), "4:5": (1080, 1350), "1:1": (1080, 1080), "16:9": (1920, 1080)}
FONTS = {"anek": "Anek Bangla", "serif": "Noto Serif Bengali", "hind": "Hind"}
BACK = {"behind", "full", "card", "broll", "end"}
FX = {"puddle": (.0, .62), "whip": (-.14, .2), "leak": (-.28, .5), "shake": (0, .42), "flash": (0, .2)}
SFX_FX = {"puddle": "ripple", "whip": "whoosh_fast", "leak": "shimmer", "shake": "impact", "flash": "shutter"}

def when(v, words, cuts, dur, where):
    if isinstance(v, (int, float)): return float(v)
    m = re.fullmatch(r"\s*(w(\d+)(e?)|cut(\d+)|start|end)\s*([+-]\s*[\d.]+)?\s*", str(v))
    if not m: die(f"{where}: can't read time {v!r}. Use seconds, w12, w12e, cut3, end, each with an optional +0.2 or -0.2")
    if m[2] is not None:
        k = int(m[2])
        if k >= len(words): die(f"{where}: there is no word w{k}, the last one is w{len(words) - 1}")
        t = words[k]["e" if m[3] else "s"]
    elif m[4] is not None:
        k = int(m[4])
        if not 1 <= k <= len(cuts): die(f"{where}: there is no cut{k}, there are {len(cuts)}")
        t = cuts[k - 1]
    else: t = 0. if v.strip().startswith("start") else dur
    return max(0., min(dur, t + (float(m[5].replace(" ", "")) if m[5] else 0)))

def resolve(proj, write=True):
    ed = jload(P(proj, "edit.json")); cut = jload(P(proj, "cut.json")); W, H = SIZES.get(ed.get("ratio", "9:16")) or die("ratio must be one of " + ", ".join(SIZES))
    words, cuts, dur = cut["words"], cut["cuts"], cut["dur"]; T = lambda v, w: when(v, words, cuts, dur, w)
    tail = float(ed.get("tail", 0)); total = dur + tail
    faces = jload(P(proj, "face.json"), {"pieces": [], "default": [.5, .36, .26]}); dflt = ed.get("face") or faces["default"]
    fc = lambda i: ed.get("face") or (faces["pieces"][i] if i < len(faces["pieces"]) else dflt)
    sfxmap = jload(P(SKILL, "sfx", "sfx.json")); ev = []; warn = []
    snd = lambda t, name, db=0.: ev.append({"t": round(max(0, t), 3), "name": name, "db": db})

    # scenes
    scenes = []
    for n, s in enumerate(ed.get("scenes", [])):
        w = f"scenes[{n}] ({s.get('type')})"; s = dict(s)
        for k in ("type", "at", "until"):
            if k not in s: die(f"{w}: needs {k!r}")
        s["s"], s["e"] = T(s.pop("at"), w), (total if s["until"] == "end" else T(s["until"], w)); s.pop("until")
        if s["e"] - s["s"] < .35: die(f"{w}: runs {s['e'] - s['s']:.2f} s, too short to read")
        for q in ([s] if s.get("src") else []) + ([s] if s.get("logo") else []):
            for key in ("src", "logo"):
                if q.get(key):
                    f = q[key] if os.path.isabs(q[key]) else P(proj, q[key])
                    if not os.path.exists(f): die(f"{w}: {q[key]} not found")
                    q[key] = os.path.abspath(f) if key == "src" else pathlib.Path(os.path.abspath(f)).as_uri()
        if s.get("graphic") == "blooper":
            sl = next((q for q in jload(P(proj, "cuts.json"), {"keep": []})["keep"] if "slip" in q), None); raw = {x["i"]: x for x in jload(P(proj, "words.json"), {"words": []})["words"]}; fr = s.get("from", f"r{sl['from']}" if sl else None)
            if fr is None: die(f"{w}: cuts.json has no slip. Say which one with \"from\": \"r12\" (the word number in cuts.json) or seconds in the raw clip")
            if isinstance(fr, str):
                if not re.fullmatch(r"r\d+", fr) or int(fr[1:]) not in raw: die(f"{w}: \"from\" is seconds in the raw clip, or r and a word number from cuts.json, like r12")
                fr = max(0, raw[int(fr[1:])]["s"] - .1)
            if "said" not in s:
                if not sl: die(f"{w}: needs \"said\": [\"what was said\", \"ধুর!\"]")
                q = sl["text"].split(); k = sum(x["i"] < sl["slip"] for i, x in raw.items() if x["i"] >= sl["from"]); s["said"] = sl.get("said") or [" ".join(q[:k][-2:]).rstrip(".…,। ") + "…", (q[k] if k < len(q) else "ধুর").rstrip("!।., ") + "!"]
            cy = T(s.pop("cut"), w) if "cut" in s else s["s"] + (s["e"] - s["s"]) * .42; s.update(src=os.path.abspath(P(proj, "base.mp4")), **{"from": round(fr, 3)}, fx=dflt[0], fy=dflt[1], fh=dflt[2])
            scenes.append({"type": "cutmark", "s": max(cy, s["s"] + .3), "e": s["e"], "text": s.get("stamp", "কাট!")}); snd(max(cy, s["s"] + .3), "shutter", -2)
        n_it = len(s.get("items", [])) or (2 if s.get("graphic") == "compare" else 0)
        if n_it:
            its = [i if isinstance(i, dict) else {"t": i} for i in s.get("items", [])] or [{"t": s.get("no")}, {"t": s.get("yes")}]
            step = min(.9, (s["e"] - s["s"] - 1.2) / n_it); at = []
            for i, it in enumerate(its): at.append(T(it["at"], f"{w} item {i + 1}") if "at" in it else s["s"] + .45 + i * step)
            s["at_items"] = at
            if any(a < s["s"] or a > s["e"] - .3 for a in at): warn.append(f"{w}: an item lands outside its scene")
        if s["type"] == "full": s["lines"] = [{**(l if isinstance(l, dict) else {"t": l})} for l in s["lines"]]; [l.update(at=T(l["at"], w)) for l in s["lines"] if "at" in l]
        scenes.append(s)
    scenes.sort(key=lambda s: s["s"]); bk = [s for s in scenes if s["type"] in BACK or s.get("layer") == "back"]
    for a, b in zip(bk, bk[1:]):
        if b["s"] < a["e"] - 1e-3: die(f"scenes {a['type']} ({a['s']:.2f}-{a['e']:.2f}) and {b['type']} ({b['s']:.2f}-{b['e']:.2f}) overlap; only one can own the frame at a time")
        if b["s"] - a["e"] < .06 and a["type"] == b["type"] and a["type"] in ("card", "full"): a["joinNext"] = b["joinPrev"] = True
        elif b["s"] - a["e"] < .06 and a["type"] in ("card", "full") and b["type"] in ("card", "full", "end"): a["exit"] = "cut"; a["joinNext"] = True; b["prevGround"] = a.get("ground", "paper")      # colour hands over to colour, the speaker does not flash up between

    # transitions
    fx = []
    for n, f in enumerate(ed.get("fx", [])):
        if f.get("type") not in FX: die(f"fx[{n}]: type must be one of {', '.join(FX)}")
        t = T(f["at"], f"fx[{n}]"); a, b = FX[f["type"]]; k = float(f.get("len", 1)); fx.append({**f, "t": t, "s": t + a * k, "e": t + b * k}); 
        if f.get("sfx", True): snd(t, SFX_FX[f["type"]] if f.get("sfx", True) is True else f["sfx"], f.get("db", 0))

    # framing: each piece of speech is a shot. Alternate a small push so a jump cut looks like a second camera
    shots, edges, z = [], [0.] + cuts + [total], ed.get("zoom", {}); lo, hi, creep = z.get("wide", 1.0), z.get("tight", 1.12), z.get("creep", .03); lvl = 0
    for i, (a, b) in enumerate(zip(edges, edges[1:])):
        covered = any(s["type"] in ("full", "broll", "end") and s["s"] <= a < s["e"] for s in bk) or any(f["type"] in ("puddle", "whip") and abs(f["t"] - a) < .05 for f in fx)
        if i and not covered: lvl ^= 1
        base = hi if lvl else lo; f = fc(i); shots.append({"s": a, "e": b, "z0": base, "z1": base + creep * min(1, (b - a) / 3), "fx": f[0], "fy": f[1], "fh": f[2]})
    punches = []
    for n, q in enumerate(ed.get("punch", [])):
        t = T(q["at"], f"punch[{n}]"); punches.append({"s": t, "e": T(q["until"], f"punch[{n}]") if "until" in q else t + 1.2, "z": q.get("z", 1.18)}); snd(t, q.get("sfx", "whoosh_soft"), -4) if q.get("sfx", True) else None

    # sounds that belong to a scene
    for s in scenes:
        if s.get("sfx") is False: continue
        t = s["type"]; joined = s.get("joinPrev"); near = lambda x: any(abs(f["t"] - x) < .3 for f in fx)
        if t == "behind": snd(s["s"] + .1, "boom", -2)
        elif t in ("full", "end") and not joined and not near(s["s"]): snd(s["s"] + .16, "whoosh_soft")
        elif t == "card" and not joined and not near(s["s"]): snd(s["s"] + .14, "swipe")
        elif t == "pop" or t == "title" and s.get("icon"): snd(s["s"] + .07, "pop", 0 if t == "pop" else -4)
        elif t == "stack": snd(s["s"] + .04, "thud", -4)
        elif t == "tag": snd(s["s"] + .2, "swipe", -6)
        elif t == "broll" and not near(s["s"]): snd(s["s"] + .02, "shutter", -4)
        if t == "card":
            g = s.get("graphic", "icon")
            if g in ("list", "flow", "chat", "bars"): [snd(a + .05, "tick" if g != "chat" else "pop", -2) for a in s["at_items"]]
            elif g == "compare": snd(s["at_items"][0] + .1, "tick", -2); snd(s["at_items"][1] + .15, "ding", -3)
            elif g == "icon": snd(s["s"] + .3, "pop", -2)
            elif g == "number": snd(s["s"] + .2, "count", -2)
            elif g == "search": snd(s["s"] + .5, "typing", -3)
    for n, x in enumerate(ed.get("sfx", [])): snd(T(x["at"], f"sfx[{n}]"), x["name"], x.get("db", 0))
    for e in ev:
        if e["name"] not in sfxmap: die(f"no sound called {e['name']!r}. There is: {', '.join(sfxmap)}")
    ev.sort(key=lambda e: e["t"]); keep = []
    for e in ev:                                                   # two sounds on one moment turn to mud: the first keeps it
        if keep and e["t"] - keep[-1]["t"] < .09: continue
        keep.append(e)

    # the head sits here in the output frame when the shot is wide (used to place the big word and the stickers)
    bw, bh = cut["base"]; f = dflt; a = W / H; cw = min(bw, bh * a); chh = cw / a; x0 = min(max(f[0] * bw - cw / 2, 0), bw - cw); y0 = min(max(f[1] * bh - chh * .40, 0), bh - chh)
    face = [(f[0] * bw - x0) / cw, (f[1] * bh - y0) / chh, f[2] * bh / chh]
    def head(t):                                                    # where the head really is in the output during a scene, zoom included
        q = next(x for x in reversed(shots) if t >= x["s"] - 1e-6); f = fc(shots.index(q)); z = q["z1"]; w = min(bw, bh * a) / z; h = w / a; y = min(max(f[1] * bh - h * .40, 0), bh - h); x = min(max(f[0] * bw - w / 2, 0), bw - w); cy, hh = (f[1] * bh - y) / h, f[2] * bh / h; n = shots.index(q); up = faces.get("high", []); up = (up[n] * bh - y) / h if n < len(up) and not ed.get("face") else cy - hh / 2
        return {"x": round((f[0] * bw - x) / w, 4), "top": round(cy - hh / 2, 4), "bottom": round(cy + hh / 2, 4), "high": round(min(up, cy - hh / 2), 4)}
    for s in scenes:
        s["head"] = head((s["s"] + s["e"]) / 2)
        if s["type"] == "behind": s["head"] = min((head(t) for t in [(s["s"] + s["e"]) / 2, s["s"] + .15, s["e"] - .3] + [c + .01 for c in cuts if s["s"] < c < s["e"] - .3]), key=lambda h: h["high"])      # words over a cut: the shot where the head reaches highest decides
    font = ed.get("font", "anek"); th = theme(ed.get("color") or die("edit.json needs \"color\": the main colour, like #1E90FF"))
    plan = dict(w=W, h=H, fps=FPS, dur=round(round(total * FPS) / FPS, 4), voice_dur=dur, theme=th, font=FONTS.get(font) or die("font must be anek, serif or hind"), words=words, cuts=cuts, captions=ed.get("captions", {}), scenes=scenes, fx=fx,
                shots=shots, punches=punches, sounds=keep, music=ed.get("music"), face=[round(x, 4) for x in face], look=ed.get("look", {}), pieces=cut["pieces"], file=cut.get("file", "base.mp4"), base=cut["base"], warn=warn)
    plan["captions"] = {**plan["captions"], "at": [p.get("cap_y") for p in cut["pieces"]]}
    if write: jsave(P(proj, "plan.json"), plan)
    return plan

# ---- the overlay page --------------------------------------------------------------------------------------------------------------
class Overlay:
    def __init__(self, proj, plan):
        from playwright.sync_api import sync_playwright
        self.pw = sync_playwright().start(); exe = os.environ.get("EDITOR_MAMA_CHROME")
        args = ["--allow-file-access-from-files", "--force-color-profile=srgb", "--font-render-hinting=none", "--hide-scrollbars"]
        self.b = None
        for kw in ([dict(executable_path=exe)] if exe else [dict(), dict(channel="chrome"), dict(channel="msedge")]):
            try: self.b = self.pw.chromium.launch(args=args, **kw); break
            except Exception as e: err = e
        if not self.b: die(f"no browser: install Google Chrome, or run setup.py --install\n{str(err)[:300]}")
        self.pg = self.b.new_page(viewport={"width": plan["w"], "height": plan["h"]}); self.errs = []
        self.pg.on("pageerror", lambda e: self.errs.append(str(e))); self.pg.goto(pathlib.Path(SKILL, "engine", "overlay.html").as_uri())
        with open(os.path.join(SKILL, "engine", "icons.json")) as f: self.pg.evaluate("d => { window.ICONS = JSON.parse(d) }", f.read())
        cj = P(proj, "custom.js")
        if os.path.exists(cj): self.pg.add_script_tag(path=cj)
        try: self.pg.evaluate("p => RE.init(p)", plan)
        except Exception as e: die("overlay: " + str(e).split("\n")[0])
        self.cdp = self.pg.context.new_cdp_session(self.pg); self.cdp.send("Emulation.setDefaultBackgroundColorOverride", {"color": {"r": 0, "g": 0, "b": 0, "a": 0}}); self.cache = {}
    def seek(self, t): return self.pg.evaluate("t => RE.seek(t)", t)
    def grab(self, which, info):
        import base64, cv2
        c = self.cache.get(which)
        if c and c[0] == (info["sig"], tuple(info["box"])): return c[1]
        x, y, w, h = info["box"]; self.pg.evaluate("w => RE.only(w)", which)
        d = self.cdp.send("Page.captureScreenshot", {"format": "png", "optimizeForSpeed": True, "clip": {"x": x, "y": y, "width": w, "height": h, "scale": 1}})
        im = cv2.cvtColor(cv2.imdecode(np.frombuffer(base64.b64decode(d["data"]), np.uint8), cv2.IMREAD_UNCHANGED), cv2.COLOR_BGRA2RGBA)
        self.cache[which] = ((info["sig"], tuple(info["box"])), im); return im
    def close(self): self.b.close(); self.pw.stop()
