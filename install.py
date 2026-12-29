#!/usr/bin/env python3
"""Installs Editor Mama for Claude Code, or updates it. Run it from the unzipped pack, or from a copy of the GitHub repository:

  python3 install.py        (Windows:  py install.py)

It puts the skill into ~/.claude/skills/editor-mama, gets everything it needs into ~/.editor-mama, and says "ready" at the end.
An older version is kept in ~/.editor-mama/old-skill. Your reels and my-words.txt are not touched.
"""
import os, shutil, subprocess, sys, tempfile, zipfile
for s in (sys.stdout, sys.stderr):
    if hasattr(s, "reconfigure"): s.reconfigure(encoding="utf-8", errors="replace")
if sys.version_info < (3, 9): sys.exit("Python 3.9 or newer is needed. Get it from python.org, then run this again.")
here = os.path.dirname(os.path.abspath(__file__)); pack = os.path.join(here, "editor-mama.zip"); user = os.path.expanduser("~")
home = os.environ.get("EDITOR_MAMA_HOME", os.path.join(user, ".editor-mama")); skills = os.path.join(os.environ.get("CLAUDE_CONFIG_DIR", os.path.join(user, ".claude")), "skills"); to = os.path.join(skills, "editor-mama"); old = os.path.join(home, "old-skill")
src = os.path.join(here, "src")                                                   # in the repository there is no zip: the skill is the src folder
if not os.path.exists(pack) and not os.path.exists(os.path.join(src, "SKILL.md")): sys.exit("editor-mama.zip is not next to this file. Unzip the whole pack first, then run this again.")
os.makedirs(skills, exist_ok=True); os.makedirs(home, exist_ok=True); tmp = tempfile.mkdtemp(prefix=".editor-mama-new-", dir=skills)
try:
    new = os.path.join(tmp, "editor-mama")
    if os.path.exists(pack):
        with zipfile.ZipFile(pack) as z: z.extractall(tmp)
    else:
        shutil.copytree(src, new, ignore=shutil.ignore_patterns("__pycache__", ".DS_Store")); shutil.copy2(os.path.join(here, "VERSION"), new)
    if not os.path.exists(os.path.join(new, "SKILL.md")): sys.exit("This pack is not complete. Please download it again.")
    if os.path.exists(to):
        mine = os.path.join(to, "profiles"); base = os.path.join(new, "profiles")
        for f in os.listdir(mine) if os.path.isdir(mine) else []:                 # styles the user saved here come along
            if not os.path.exists(os.path.join(base, f)): shutil.copy2(os.path.join(mine, f), base)
        shutil.rmtree(old, ignore_errors=True); shutil.move(to, old)
    shutil.move(new, to)
finally: shutil.rmtree(tmp, ignore_errors=True)
with open(os.path.join(to, "VERSION"), encoding="utf-8") as f: v = f.read().strip()
print(f"Editor Mama {v} is in {to}\nNow getting what it needs. The first time takes a few minutes.", flush=True)
code = subprocess.run([sys.executable, os.path.join(to, "scripts", "setup.py"), "--install"]).returncode
print("\nDone. Start a NEW Claude Code session, give it a video and write:  মামা, এই ভিডিওটা এডিট করে দেন" if code == 0 else "\nNot finished yet: see the lines above. Fix them, then run this again."); sys.exit(code)
