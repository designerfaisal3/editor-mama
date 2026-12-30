#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Foyzul Islam. Editor Mama, https://github.com/designerfaisal3/editor-mama
"""setup.py: get this machine ready.

  python3 scripts/setup.py             # check only, change nothing
  python3 scripts/setup.py --install   # install what is missing into ~/.editor-mama and fetch the models

Nothing is installed into the system's own Python. To remove Editor Mama later, delete the .editor-mama folder.
"""
import importlib.util, os, platform, shutil, subprocess, sys
PK = {"numpy": "numpy", "scipy": "scipy", "cv2": "opencv-python-headless", "onnxruntime": "onnxruntime", "sherpa_onnx": "sherpa-onnx", "playwright": "playwright", "certifi": "certifi"}
for s in (sys.stdout, sys.stderr):
    if hasattr(s, "reconfigure"): s.reconfigure(encoding="utf-8", errors="replace")
os.environ["PYTHONUTF8"] = "1"
HOME = os.environ.get("EDITOR_MAMA_HOME", os.path.join(os.path.expanduser("~"), ".editor-mama")); HERE = os.path.dirname(os.path.abspath(__file__)); inst = "--install" in sys.argv; WIN = os.name == "nt"
VPY = os.path.join(HOME, "venv", "Scripts" if WIN else "bin", "python.exe" if WIN else "python"); bad = []
if sys.version_info < (3, 9): sys.exit("Python 3.9 or newer is needed. Get it from python.org, then run this again.")
here = all(importlib.util.find_spec(m) for m in PK)
def has(py): return os.path.exists(py) and subprocess.run([py, "-c", "import " + ", ".join(PK)], capture_output=True).returncode == 0
if not here and not has(VPY):
    if inst:
        print("installing the Python parts into", HOME, flush=True); os.makedirs(HOME, exist_ok=True)
        # Some parts are not made for the very newest Python yet (3.15 at the time of writing). Then a private Python 3.12 is fetched into our own folder
        pip = lambda: subprocess.run([VPY, "-m", "pip", "install", "-q", "--upgrade", "pip"]).returncode == 0 and subprocess.run([VPY, "-m", "pip", "install", "-q", "--only-binary", ":all:", *PK.values()]).returncode == 0
        done = False; V = os.path.join(HOME, "venv")
        if sys.version_info < (3, 15):
            if not os.path.exists(VPY): subprocess.run([sys.executable, "-m", "venv", V], check=True)
            done = pip()
        if not done:
            print("this Python is too new for some parts, so a private Python 3.12 goes into the same folder", flush=True); boot = os.path.join(HOME, "boot"); shutil.rmtree(V, ignore_errors=True)
            subprocess.run([sys.executable, "-m", "venv", boot], check=True); bpy = os.path.join(boot, "Scripts" if WIN else "bin", "python.exe" if WIN else "python")
            subprocess.run([bpy, "-m", "pip", "install", "-q", "uv"]); env = {**os.environ, "UV_PYTHON_INSTALL_DIR": os.path.join(HOME, "python")}
            if subprocess.run([bpy, "-m", "uv", "venv", "-q", "--seed", "--managed-python", "--python", "3.12", V], env=env).returncode == 0: pip()
    if not has(VPY): bad.append("Python parts are missing: run this again with --install")
PY = sys.executable if here else VPY
if has(PY):
    test = "from playwright.sync_api import sync_playwright as s\nimport sys\nwith s() as p:\n  for k in ({}, {'channel': 'chrome'}, {'channel': 'msedge'}):\n    try: p.chromium.launch(**k).close(); sys.exit(0)\n    except Exception: pass\nsys.exit(1)"
    ok = lambda: subprocess.run([PY, "-c", test], capture_output=True).returncode == 0
    if not ok() and inst: print("fetching a browser for drawing the text", flush=True); subprocess.run([PY, "-m", "playwright", "install", "chromium"])
    if not ok(): bad.append("no browser found: install Google Chrome, or run this again with --install")
os.environ["PATH"] = os.environ.get("PATH", "") + os.pathsep + os.path.join(HOME, "bin")
need = [t for t in ("ffmpeg", "ffprobe") if not shutil.which(t)]
if need and inst and has(PY): subprocess.run([PY, "-c", "import sys; sys.path.insert(0, sys.argv[1]); from bre import tools; tools()", HERE], env={**os.environ, "EDITOR_MAMA_IN": "1"})
for t in ("ffmpeg", "ffprobe"):
    if shutil.which(t) and subprocess.run([t, "-version"], capture_output=True).returncode == 0: continue
    if not inst: bad.append(f"{t} is missing: run this again with --install"); break
    how = {"Darwin": ["brew", "install", "ffmpeg"], "Windows": ["winget", "install", "--id", "Gyan.FFmpeg", "-e"]}.get(platform.system(), ["sudo", "apt", "install", "-y", "ffmpeg"])
    bad.append(f"{t} is missing: run  {' '.join(how)}" + ("   (needs Homebrew, brew.sh)" if how[0] == "brew" and not shutil.which("brew") else "") + "   then open a new terminal"); break
if inst and has(PY): subprocess.run([PY, "-c", "import sys; sys.path.insert(0, sys.argv[1]); from bre import model; [model(m) for m in ('speech-bn', 'person.onnx', 'edge.onnx', 'face.onnx')]", HERE], env={**os.environ, "EDITOR_MAMA_IN": "1"}).returncode and bad.append("the models did not download, see the message above")
elif not all(os.path.exists(os.path.join(HOME, "models", m)) for m in ("speech-bn", "person.onnx", "edge.onnx", "face.onnx")): bad.append("models not downloaded yet: run this again with --install")
print("ready" if not bad else "\n".join("MISSING  " + b for b in bad)); sys.exit(bool(bad))
