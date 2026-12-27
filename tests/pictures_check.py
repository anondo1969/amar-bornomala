#!/usr/bin/env python3
"""Offline proof that word and number pictures come from image files named like the audio.

On a throwaway copy of the app it adds sample pictures (made on the fly, never shipped):
    assets/img/words/c01.png      the main word of ক (কলা), audio words/c01.m4a
    assets/img/words/c01-2.JPG    its alternative (কলম), capital extension
    assets/img/words/v02.jpeg     আম
    assets/img/words/c28.svg + c28.png   the same name twice: the .svg wins
    assets/img/words/c13.png      a broken file: the app falls back to the stock picture
    assets/img/numbers/014.png    the number ১৪
then runs scripts/build_data.py and opens the app to check what each card shows.

    python3 tests/pictures_check.py
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import tempfile
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SVG = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10"><rect width="10" height="10" fill="#e33"/></svg>'


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def image(path: Path, color, fmt: str) -> None:
    from PIL import Image
    Image.new("RGB", (120, 90), color).save(path, fmt)


def content(app: Path) -> str:
    return re.search(r"const CONTENT = '([^']*)';", (app / "sw.js").read_text(encoding="utf-8")).group(1)


def main() -> None:
    tmp = Path(tempfile.mkdtemp(prefix="abm-pictures-"))
    app = tmp / "app"
    shutil.copytree(REPO, app, ignore=shutil.ignore_patterns("build", ".git", "__pycache__", "node_modules"))
    # a controlled start, in this copy only: the words and numbers this check plays with have no picture of
    # their own yet, whatever pictures the family has added to the real app
    for folder, stems in ((app / "assets/img/words", {"c01", "c01-2", "v02", "c28", "c13", "c05"}), (app / "assets/img/numbers", {"014", "007"})):
        for f in folder.glob("*"):
            if f.stem.lower() in stems and f.suffix.lower() != ".md": f.unlink()
    subprocess.run([sys.executable, "scripts/build_data.py"], cwd=app, check=True, capture_output=True)
    before = content(app)
    had_picture = {w['id'] for c in json.loads((app / 'data/letters.json').read_text(encoding='utf-8')) for w in c['words'] if not w.get('placeholder')}
    number_pictures = {n['id']: n.get('image') for n in json.loads((app / 'data/numbers.json').read_text(encoding='utf-8'))}   # the real ones stay
    words, numbers = app / "assets/img/words", app / "assets/img/numbers"
    numbers.mkdir(parents=True, exist_ok=True)
    image(words / "c01.png", (200, 60, 60), "PNG")
    image(words / "c01-2.JPG", (60, 160, 60), "JPEG")
    image(words / "v02.jpeg", (230, 170, 30), "JPEG")
    (words / "c28.svg").write_text(SVG, encoding="utf-8")
    image(words / "c28.png", (0, 0, 0), "PNG")
    (words / "c13.png").write_bytes(b"not really a picture")
    image(numbers / "014.png", (40, 90, 200), "PNG")
    subprocess.run([sys.executable, "scripts/build_data.py"], cwd=app, check=True, capture_output=True)

    letters = json.loads((app / "data/letters.json").read_text(encoding="utf-8"))
    nums = json.loads((app / "data/numbers.json").read_text(encoding="utf-8"))
    by_id = {w["id"]: w for c in letters for w in c["words"]}
    expect = {"c01-1": "assets/img/words/c01.png", "c01-2": "assets/img/words/c01-2.JPG",
              "v02-1": "assets/img/words/v02.jpeg", "c28-1": "assets/img/words/c28.svg",
              "c13-1": "assets/img/words/c13.png"}
    problems = [f"{wid}: {by_id[wid].get('image')} (wanted {want})" for wid, want in expect.items() if by_id[wid].get("image") != want]
    problems += [f"{wid} should not be a placeholder" for wid in expect if by_id[wid].get("placeholder")]
    others = [w for wid, w in by_id.items() if wid not in expect and wid not in had_picture]   # real pictures already in the app stay
    problems += [f"{w['id']} should show the stock picture" for w in others if not w.get("placeholder") or not w["image"].endswith("logo.webp")]
    num = {n["id"]: n for n in nums}                                              # by id: ০ comes first
    if num["n014"].get("image") != "assets/img/numbers/014.png" or num["n007"].get("image"):
        problems.append("number pictures are not matched by their audio name")                # ১৪: its picture; ৭: none, so its drawing
    problems += [f"{n['id']} lost or changed its picture" for n in nums if n["id"] not in ("n014", "n007") and n.get("image") != number_pictures[n["id"]]]
    readme = (words / "README.md").read_text(encoding="utf-8")
    if "| ক | কলা | banana | `c01` | c01.png |" not in readme:
        problems.append("the checklist does not show c01.png as added")
    after = content(app)
    if after == before:
        problems.append("adding pictures did not change the offline cache version")
    image(words / "c01.png", (10, 10, 200), "PNG")                   # same name, new picture
    subprocess.run([sys.executable, "scripts/build_data.py"], cwd=app, check=True, capture_output=True)
    if content(app) == after:
        problems.append("replacing a picture under the same name did not change the cache version")
    print(f"builder: {len(expect)} pictures matched by audio name, {len(others)} words on the stock picture, number 14 has its picture")

    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("(Playwright not installed: skipped the in-app check)")
    else:
        httpd = ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=str(app)))
        threading.Thread(target=httpd.serve_forever, daemon=True).start()
        base = f"http://127.0.0.1:{httpd.server_address[1]}/"
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page(viewport={"width": 390, "height": 844})
            page.goto(base)
            page.wait_for_selector('html[data-ready="true"]')
            page.locator('[data-action="start"]').first.click()               # a new device: the welcome page first
            page.wait_for_url(lambda u: u.split("?")[0].split("#")[0].rsplit("/", 1)[-1] in ("app", "app.html"))                       # into the app (app.html)
            page.wait_for_selector('html[data-ready="true"]')
            src = lambda: page.locator(".card-picture img").evaluate("img => img.getAttribute('src')")  # noqa: E731
            shown = lambda: page.locator(".card-picture img").evaluate("img => img.complete && img.naturalWidth > 0 ? img.currentSrc : 'not loaded'")  # noqa: E731

            def show(section, card_id):
                page.locator(".menu-trigger").click()
                _t = page.locator(f'.menu-tab[data-section="{section}"]')
                if not _t.is_visible():
                    page.locator('.sections-btn').click()   # phones: the menu shows all sections first
                _t.click()
                page.locator(f'.menu .key[data-id="{card_id}"]').click()
                page.wait_for_timeout(400)

            checks = []
            show("vowels", "v02"); checks.append(("আম", src(), "v02.jpeg"))
            show("consonants", "c01"); checks.append(("কলা", src(), "c01.png"))
            show("consonants", "c28"); checks.append(("লেবু (svg wins)", src(), "c28.svg"))
            show("consonants", "c05"); checks.append(("ব্যাঙ (no picture yet)", src(), "logo.webp"))
            show("consonants", "c13"); page.wait_for_timeout(500); checks.append(("ডিম (broken file)", shown(), "logo.webp"))
            show("numbers1", "n014"); checks.append(("১৪", src(), "014.png"))
            show("numbers1", "n007")
            drawing = page.locator(".card-picture .pic-chalk svg").count() == 1
            checks.append(("৭ (no picture: counting drawing)", "drawing" if drawing else "no drawing", "drawing"))
            page.goto(base + "settings.html#cards/c01")
            page.wait_for_selector(".word-list")
            thumb = page.locator(".word-item", has=page.locator(".word-summary", has_text="কলম")).first.locator(".word-thumb img")
            checks.append(("কলম (another card, in the editor)", thumb.get_attribute("src") or "", "c01-2.JPG"))
            browser.close()
        httpd.shutdown()
        for label, got, want in checks:
            ok = got.endswith(want)
            print(f"  {'✓' if ok else '✗'} {label}: {got.split('/')[-1]}")
            if not ok:
                problems.append(f"in the app, {label} shows {got}")
    if problems:
        print("\nPROBLEMS:\n  " + "\n  ".join(problems))
        raise SystemExit(1)
    print("\nOK: pictures come from files named like the audio; everything else shows the stock picture.")
    shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
