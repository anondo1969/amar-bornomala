#!/usr/bin/env python3
"""Offline proof that the rhyme framework works from end to end: scripts/rhymes.py, build_data.py,
the app, the settings and the offline copy.

On a throwaway copy of the app it:
  1. reads poem.txt in its two forms (numbered verses with the title and author as the first lines,
     as for বোম্বাগড়ের রাজা; and stanzas under শিরোনাম: and লেখক:), and refuses a rhyme with a
     verse that has no picture;
  2. opens the app once, so its offline copy holds the first rhyme (the copy keeps only the app's
     first rhyme, however many it has);
  3. adds a second rhyme from a folder (pictures made on the fly, upright, wide and square, one
     named with a Bangla digit; one recording) and checks data/rhymes.json and its assets/rhymes/ folder;
  4. updates the offline copy: the new rhyme's files are downloaded, the first rhyme's and the
     letters' are not (they are copied from the old copy);
  5. checks the app: a cover per rhyme in the ছড়া menu, a cover opens its rhyme, the arrows stay in
     it, the wide picture is whole; Settings → ছড়া lists both rhymes and marks the verses without a voice;
  6. moves, updates, removes and adds again (a removed rhyme's id is never given again), then check.

    python3 tests/rhymes_check.py
"""
from __future__ import annotations

import json
import math
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import threading
import wave
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
REQUESTS: list[str] = []

POEM_NUMBERED = """১
খোকা ঘুমালো
লোকছড়া

খোকা ঘুমালো পাড়া জুড়ালো

বর্গী এল দেশে

২
বুলবুলিতে ধান খেয়েছে খাজনা দেব কিসে?

৩
ধান ফুরলো পান ফুরলো খাজনার উপায় কী?
"""
POEM_STANZAS = """# a comment line, left out
শিরোনাম: আয় রে আয় টিয়ে
লেখক: লোকছড়া

আয় রে আয় টিয়ে
নায়ে ভরা দিয়ে

না নিয়ে গেল বোয়াল মাছে
তাই না দেখে ভোঁদড় নাচে
"""


class Logged(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        REQUESTS.append(self.path.split("?")[0].lstrip("/"))
        super().do_GET()


def picture(path: Path, size, color) -> None:
    from PIL import Image, ImageDraw
    im = Image.new("RGB", size, color)
    d = ImageDraw.Draw(im)
    for i in range(0, size[0] + size[1], 24):
        d.line([(i, 0), (i - size[1], size[1])], fill=(250, 230, 180), width=5)
    im.save(path)


def tone(path: Path, seconds=1.2, rate=16000) -> None:
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate)
        pad = [0] * int(rate * 0.3)
        frames = pad + [int(9000 * math.sin(2 * math.pi * 330 * i / rate)) for i in range(int(rate * seconds))] + pad
        w.writeframes(struct.pack(f"<{len(frames)}h", *frames))


def until(page, fn: str, arg=None, seconds=90) -> None:
    """Wait for an async condition in the page (wait_for_function does not wait for a promise)."""
    for _ in range(seconds * 4):
        if page.evaluate(fn, arg):
            return
        page.wait_for_timeout(250)
    raise SystemExit(f"timed out waiting for: {fn}")


def run(app: Path, *args, ok=True) -> subprocess.CompletedProcess:
    done = subprocess.run([sys.executable, "scripts/rhymes.py", *args], cwd=app, capture_output=True, text=True)
    if ok and done.returncode:
        raise SystemExit(f"rhymes.py {' '.join(args)} failed:\n{done.stdout}\n{done.stderr}")
    return done


def rhymes_of(app: Path) -> list[dict]:
    return json.loads((app / "data/rhymes.json").read_text(encoding="utf-8"))


def main() -> None:
    problems: list[str] = []
    expect = lambda cond, what: None if cond else problems.append(what)  # noqa: E731
    tmp = Path(tempfile.mkdtemp(prefix="abm-rhymes-"))
    app = tmp / "app"
    shutil.copytree(REPO, app, ignore=shutil.ignore_patterns("build", ".git", "__pycache__", "node_modules", "Screenshot*", ".venv"))
    # the check starts from one rhyme, however many the app has: its first one
    first = next(r for r in rhymes_of(app) if not r.get("retired"))
    (app / "data/rhymes.json").write_text(json.dumps([first], ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for folder in (app / "assets/rhymes").iterdir():
        if folder.is_dir() and folder.name != first["id"]:
            shutil.rmtree(folder)
    subprocess.run([sys.executable, "scripts/build_data.py"], cwd=app, check=True, capture_output=True)
    first = rhymes_of(app)[0]
    number = int(first["id"][1:])
    new, newer = f"r{number + 1:02d}", f"r{number + 2:02d}"                 # the ids the next rhymes get
    before = rhymes_of(app)

    # 1. poem.txt, both forms
    sys.path.insert(0, str(app / "scripts"))
    from rhymes import parse_poem  # noqa: E402
    title, author, verses, notes = parse_poem(POEM_NUMBERED)
    expect((title, author) == ("খোকা ঘুমালো", "লোকছড়া"), f"numbered form: title and author {title!r}, {author!r}")
    expect([len(v) for v in verses] == [2, 1, 1] and not notes, f"numbered form: verses {verses} {notes}")
    title, author, verses, notes = parse_poem(POEM_STANZAS)
    expect((title, author, len(verses)) == ("আয় রে আয় টিয়ে", "লোকছড়া", 2), f"stanza form: {title!r} {author!r} {verses}")
    _, _, verses, _ = parse_poem("শিরোনাম: ক\nলেখক: খ\n১\nট্যাঁক্‌ঘড়ি  দেখি\n")
    expect(verses == [["ট্যাঁক্‌ঘড়ি দেখি"]], f"ZWNJ kept, spaces evened: {verses}")

    src = tmp / "khoka"
    src.mkdir()
    (src / "poem.txt").write_text(POEM_NUMBERED, encoding="utf-8")
    picture(src / "1.png", (300, 400), (200, 90, 60))
    picture(src / "2.jpg", (480, 320), (60, 120, 200))
    tone(src / "2.wav")
    refused = run(app, "add", str(src), ok=False)
    expect(refused.returncode and "no picture for verse 3" in refused.stderr, f"a verse without a picture is refused: {refused.stderr[-200:]}")
    picture(src / "৩.png", (300, 300), (90, 160, 90))                  # a Bangla digit in the name works too
    picture(src / "cover.png", (100, 100), (0, 0, 0))                   # no number: left out, with a note
    expect(rhymes_of(app) == before, "the refused add changed nothing")

    try:
        from playwright.sync_api import sync_playwright, expect as pw_expect
    except ImportError:
        sync_playwright = None
        print("(Playwright not installed: skipped the in-app and offline checks)")

    httpd = ThreadingHTTPServer(("127.0.0.1", 0), partial(Logged, directory=str(app)))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{httpd.server_address[1]}/"
    with (sync_playwright() if sync_playwright else _Nothing()) as p:
        page = None
        if p:
            browser = p.chromium.launch()
            page = browser.new_page(viewport={"width": 390, "height": 844}, has_touch=True)
            page.goto(base)
            page.wait_for_selector('html[data-ready="true"]')
            page.locator('[data-action="start"]').first.click()
            page.wait_for_url(lambda u: u.split("?")[0].split("#")[0].rsplit("/", 1)[-1] in ("app", "app.html"))
            page.wait_for_selector('html[data-ready="true"]')
            installed = lambda: page.evaluate("caches.keys()")  # noqa: E731
            page.wait_for_function("() => navigator.serviceWorker.controller !== null", timeout=60000)   # functions: the CSP forbids eval
            until(page, "async () => (await caches.keys()).length === 1")
            old_cache = installed()[0]

        # 2–3. add the second rhyme
        REQUESTS.clear()
        added = run(app, "add", str(src))
        expect("cover.png" in added.stdout and "left out" in added.stdout, "a picture without a verse number is noted")
        data = rhymes_of(app)
        r2 = data[-1]
        expect(r2["id"] == new and r2["title"] == "খোকা ঘুমালো" and r2["author"] == "লোকছড়া", f"the new rhyme: {r2.get('id')} {r2.get('title')}")
        expect([v["id"] for v in r2["verses"]] == [f"{new}-01", f"{new}-02", f"{new}-03"], "verse ids")
        sizes = [(v.get("width"), v.get("height")) for v in r2["verses"]]
        expect(sizes == [(300, 400), (480, 320), (300, 300)], f"pictures keep their size: {sizes}")
        for v in r2["verses"]:
            expect(v.get("image") == f"assets/rhymes/{new}/{v['id']}.webp" and (app / v["image"]).is_file(), f"{v['id']}: picture")
            expect(v.get("thumb") == f"assets/rhymes/{new}/{v['id']}.thumb.webp" and (app / v["thumb"]).is_file(), f"{v['id']}: small picture")
        voiced = [v["id"] for v in r2["verses"] if not v.get("placeholder")]
        expect(voiced == [f"{new}-02"] and r2["verses"][1]["audio"] == f"assets/rhymes/{new}/{new}-02.m4a", f"one voice, the others the chime: {voiced}")
        expect(all(v["audio"] == "assets/rhymes/placeholder.m4a" for v in r2["verses"] if v.get("placeholder")), "the chime is shared")
        probe = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_name,channels,sample_rate", "-of", "csv=p=0",
                                str(app / f"assets/rhymes/{new}/{new}-02.m4a")], capture_output=True, text=True).stdout.strip()
        expect(probe == "aac,24000,1", f"the recording follows the audio standard: {probe}")
        expect(data[0] == first, "the first rhyme is unchanged")

        if page:
            # 4. the offline copy: only what is new is downloaded
            had = set(page.evaluate("async (k) => (await (await caches.open(k)).keys()).map((r) => new URL(r.url).pathname.slice(1))", old_cache))
            REQUESTS.clear()
            page.evaluate("navigator.serviceWorker.getRegistration().then((r) => r.update())")
            until(page, "async (old) => { const k = await caches.keys(); return k.length === 1 && k[0] !== old; }", old_cache)
            got = [r for r in REQUESTS if r.startswith("assets/")]
            expect(any(r.startswith(f"assets/rhymes/{new}/") for r in got), "the new rhyme's files are downloaded")
            again = [r for r in got if r in had]                         # the old copy had it, yet it came again (the chime, say, is new
                                                                         # when the first rhyme has all its voices)
            expect(not again, f"unchanged files are taken from the old offline copy, not downloaded again: {again[:5]}")
            kept = page.evaluate("""async ([a, b]) => { const c = await caches.open((await caches.keys())[0]);
                return [!!(await c.match(a)), !!(await c.match(b))]; }""", [first["verses"][0]["image"], r2["verses"][0]["image"]])
            expect(kept == [True, True], f"the new offline copy has both rhymes: {kept}")
            print(f"offline update: {len([r for r in got if r.startswith(f'assets/rhymes/{new}/')])} new file(s) downloaded, "
                  f"{len(again)} unchanged file(s) downloaded again {again}")

            # 5. the app with two rhymes
            page.reload()
            page.wait_for_selector('html[data-ready="true"]')

            def menu():
                page.locator(".menu-trigger").click()
                tab = page.locator('.menu-tab[data-section="rhymes"]')
                if not tab.is_visible():
                    page.locator(".sections-btn").click()
                tab.click()

            menu()
            pw_expect(page.locator(".menu-body .key-rhyme")).to_have_count(2)
            pw_expect(page.locator(".menu-body .key-verse")).to_have_count(0)            # nothing opened yet: covers only
            page.locator(f'.menu-body .key-rhyme[data-rhyme="{new}"]').click()
            pw_expect(page.locator(".verse-title")).to_have_text("খোকা ঘুমালো")
            pw_expect(page.locator(".verse-count")).to_have_text("১ / ৩")
            for want in ("২ / ৩", "৩ / ৩", "১ / ৩"):                                       # round, within the rhyme
                page.wait_for_timeout(300)
                page.locator(".edge-next").click()
                pw_expect(page.locator(".verse-count")).to_have_text(want)
            page.wait_for_timeout(300)
            page.locator(".edge-next").click()                                           # the wide picture
            page.wait_for_function("() => { const i = document.querySelector('.card-picture img'); return i && i.complete && i.naturalWidth > 0; }")
            page.wait_for_timeout(200)
            box = page.evaluate("(() => { const b = document.querySelector('.card-picture img').getBoundingClientRect(); return b.width / b.height; })()")
            expect(abs(box - 1.5) < 0.03, f"the wide picture is whole: {box:.2f}")
            menu()
            pw_expect(page.locator(".menu-body .key-verse")).to_have_count(3)            # the open rhyme's verses first …
            pw_expect(page.locator(".menu-body .key-rhyme.open")).to_have_attribute("data-rhyme", new)   # … then the covers
            page.locator(f'.menu-body .key-rhyme[data-rhyme="{first["id"]}"]').click()
            pw_expect(page.locator(".verse-title")).to_have_text(first["title"])
            page.wait_for_timeout(600)                                                   # the menu's history step settles
            page.goto(base + "settings.html#rhymes")
            page.wait_for_selector('html[data-ready="true"]')
            pw_expect(page.locator(".rhyme-row")).to_have_count(2)
            page.locator(f'.rhyme-row[href="#rhymes/{new}"]').click()
            pw_expect(page.locator(".verse-tile")).to_have_count(3)
            marks = page.evaluate("[...document.querySelectorAll('.verse-tile')].map((t) => !!t.querySelector('.dot-warn'))")
            expect(marks == [True, False, True], f"the verses without a voice are marked: {marks}")
            page.locator(f'.verse-tile[href="#rhymes/{new}-02"]').click()
            pw_expect(page.locator(".verse-quote")).to_contain_text("বুলবুলিতে")
            pw_expect(page.locator(".editor-head a.btn")).to_have_attribute("href", f"#rhymes/{new}")
            browser.close()
    httpd.shutdown()

    # 6. move, update, remove, add again, check
    run(app, "move", new, "1")
    expect([r["id"] for r in rhymes_of(app) if not r.get("retired")][:2] == [new, first["id"]], f"move: {new} first")
    voices = tmp / "voices"
    voices.mkdir()
    tone(voices / "1.wav")
    run(app, "update", new, str(voices))
    expect(not rhymes_of(app)[0]["verses"][0].get("placeholder"), "update: verse 1 has its voice now")
    run(app, "remove", new, "--yes")
    data = rhymes_of(app)
    expect(any(r.get("id") == new and r.get("retired") for r in data) and not (app / f"assets/rhymes/{new}").exists(), "remove: retired, files gone")
    run(app, "add", str(src))
    expect([r for r in rhymes_of(app) if not r.get("retired")][-1]["id"] == newer, "a removed rhyme's id is never given again")
    checked = run(app, "check", ok=False)
    expect(checked.returncode == 0, f"check: {checked.stdout}{checked.stderr}")
    listed = run(app, "list").stdout
    expect(newer in listed and new in listed, "list shows the rhymes and the removed id")

    if problems:
        print("\nPROBLEMS:\n  " + "\n  ".join(problems))
        raise SystemExit(1)
    print("OK: poem.txt in both forms; add, update, move, remove, check; two rhymes in the menu and settings; "
          "the offline copy downloads only what is new.")
    shutil.rmtree(tmp, ignore_errors=True)


class _Nothing:
    def __enter__(self):
        return None

    def __exit__(self, *exc):
        return False


if __name__ == "__main__":
    main()
