#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Foyzul Islam. Editor Mama, https://github.com/designerfaisal3/editor-mama
"""Build dist/Editor-Mama-Pack.zip, the download on the website, from src/ and guide/."""
import pathlib, shutil, zipfile

ROOT = pathlib.Path(__file__).resolve().parent
DIST = ROOT / "dist"
SKIP = {"__pycache__", ".DS_Store"}


def guide(out):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        try:
            browser = p.chromium.launch()
        except Exception:
            browser = p.chromium.launch(channel="chrome")
        page = browser.new_page()
        page.goto((ROOT / "guide" / "guide.html").as_uri())
        page.evaluate("document.fonts.ready")
        page.wait_for_timeout(500)
        page.pdf(path=str(out), prefer_css_page_size=True, print_background=True)
        browser.close()


def main():
    shutil.rmtree(DIST, ignore_errors=True)
    DIST.mkdir()
    version = (ROOT / "VERSION").read_text().strip()
    pdf = DIST / "Editor-Mama-Guide-Bangla.pdf"
    guide(pdf)
    skill = DIST / "editor-mama.zip"
    with zipfile.ZipFile(skill, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted((ROOT / "src").rglob("*")):
            if f.is_file() and not SKIP & set(f.parts):
                z.write(f, pathlib.Path("editor-mama") / f.relative_to(ROOT / "src"))
        z.writestr("editor-mama/VERSION", version + "\n")
    pack = DIST / "Editor-Mama-Pack.zip"
    with zipfile.ZipFile(pack, "w", zipfile.ZIP_DEFLATED) as z:
        z.write(skill, skill.name)
        z.write(pdf, pdf.name)
        z.write(ROOT / "install.py", "install.py")
        z.write(ROOT / "src" / "LICENSE", "LICENSE")
        z.write(ROOT / "src" / "NOTICE.md", "NOTICE.md")
    print(f"{pack}  v{version}  {pack.stat().st_size / 1e6:.2f} MB")


if __name__ == "__main__":
    main()
