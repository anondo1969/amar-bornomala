#!/usr/bin/env python3
"""Offline proof that the Gemini voice pipeline gives EVERY clip a voice.

Runs the real scripts on a throwaway copy of the app with GEMINI_FAKE=1
(tones instead of speech, no key, no network):

    design → use → generate (every set) → install → add a new word

then checks, from the app's own data files, that every letter name, every
word (all alternatives and added words included), every spelling, number,
prompt, praise line and sign name has a clip, and that each one is served
over HTTP exactly as the app will fetch it.

    python3 tests/voice_pipeline.py
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import urllib.request
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def run(app: Path, *args: str, ok=(0,), env_extra=None) -> str:
    env = {**os.environ, "GEMINI_FAKE": "1", **(env_extra or {})}
    out = subprocess.run([sys.executable, *args], cwd=app, env=env, capture_output=True, text=True)
    if out.returncode not in ok:
        raise SystemExit(f"FAILED: {' '.join(args)}\n{out.stdout[-2000:]}\n{out.stderr[-2000:]}")
    return out.stdout


def browser_check(base: str) -> list[str]:
    """In the real app: the default card plays its own clips on the main screen, and every
    other card (alternatives, an added word) plays its own clips in the card editor."""
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        return ["  (Playwright not installed: skipped the in-app check)"]
    lines, fetched = [], []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 390, "height": 844})
        page.on("request", lambda r: fetched.append(r.url.split("/assets/audio/")[-1]) if "/assets/audio/" in r.url else None)
        page.goto(base)
        page.wait_for_selector('html[data-ready="true"]')
        page.locator('[data-action="start"]').first.click()                   # a new device: the welcome page first
        page.wait_for_url(lambda u: u.split("?")[0].split("#")[0].rsplit("/", 1)[-1] in ("app", "app.html"))                       # into the app (app.html)
        page.wait_for_selector('html[data-ready="true"]')
        page.locator(".menu-trigger").click()
        _t = page.locator('.menu-tab[data-section="consonants"]')
        if not _t.is_visible():
            page.locator('.sections-btn').click()   # phones: the menu shows all sections first
        _t.click()
        page.locator('.menu-body .key[data-id="c01"]').click()
        page.wait_for_timeout(400)
        page.locator(".spell-btn").click()
        page.wait_for_timeout(400)
        ok = "words/c01.m4a" in fetched and "spelling/c01.m4a" in fetched
        lines.append(f"  {'✓' if ok else '✗'} main screen: the default card কলা plays words/c01.m4a and spelling/c01.m4a")
        for card, word_id, text in (("c01", "c01-2", "কলম"), ("c10", "c10-2", "মিঞা"), ("c01", "c01-3", "কাক")):
            page.goto(base + f"settings.html#cards/{card}")
            page.wait_for_selector(".word-list")
            item = page.locator(".word-item", has=page.locator(".word-text", has_text=text))
            item.locator("summary").click()
            rows = item.locator(".audio-row")
            rows.nth(0).get_by_role("button", name="শুনি").click()
            page.wait_for_timeout(300)
            rows.nth(1).get_by_role("button", name="শুনি").click()
            page.wait_for_timeout(300)
            ok = f"words/{word_id}.m4a" in fetched and f"spelling/{word_id}.m4a" in fetched
            lines.append(f"  {'✓' if ok else '✗'} card {text} plays words/{word_id}.m4a and spelling/{word_id}.m4a")
        browser.close()
    return lines


def main() -> None:
    tmp = Path(tempfile.mkdtemp(prefix="abm-voice-"))
    app = tmp / "app"
    shutil.copytree(REPO, app, ignore=shutil.ignore_patterns("build", ".git", "__pycache__", "node_modules"))
    before = json.loads((app / "data/letters.json").read_text(encoding="utf-8"))
    silent_before = [w["id"] for c in before for w in c["words"] if not w["audio"]]
    print(f"before: {len(silent_before)} word(s) without a voice in the app")

    G = "scripts/gemini_voice.py"
    run(app, G, "design")
    run(app, G, "use", "1")
    # like a real first run on Tier 1: one clip per request until the daily limit stops it
    stopped = run(app, G, "generate", "--batch", "1", "--rpm", "100000", ok=(2,), env_extra={"GEMINI_FAKE_LIMIT": "40"})
    assert "daily request limit" in stopped and "Finished clips are kept" in stopped, stopped[-600:]
    # the next day: the same command finishes the rest, several clips per request
    finished = run(app, G, "generate", "--rpm", "100000").strip().splitlines()[-1]
    print(finished)
    requests = int(finished.split(" in ")[1].split()[0])
    assert requests <= 45, f"too many requests for the rest: {requests}"
    install = run(app, G, "install", "--no-backup")
    run(app, "scripts/gemini_add.py", "word", "ক", "কাক", "--meaning", "crow")

    letters = json.loads((app / "data/letters.json").read_text(encoding="utf-8"))
    numbers = json.loads((app / "data/numbers.json").read_text(encoding="utf-8"))
    ui = json.loads((app / "data/ui.json").read_text(encoding="utf-8"))
    words = [w for c in letters for w in c["words"]]
    problems = []
    problems += [f"letter {c['id']} has no clip" for c in letters if not c.get("audio")]
    problems += [f"word {w['id']} {w['word']} has no clip" for w in words if not w.get("audio")]
    problems += [f"word {w['id']} {w['word']} has no spelling clip" for w in words if not w.get("spelling")]
    problems += [f"number {n['n']} has no clip" for n in numbers if not n.get("audio")]
    assert any(w["id"] == "c01-3" and w["audio"] and w["spelling"] for w in words), "the added word কাক must be voiced"

    urls = [c["audio"] for c in letters] + [w["audio"] for w in words] + [w["spelling"] for w in words]
    urls += [n["audio"] for n in numbers] + [p["audio"] for p in ui["praise"]]
    urls += [f"assets/audio/ui/{k}.m4a" for k in ui["prompts"]]
    urls += [f"assets/audio/signs/{k}.m4a" for k in ("aa", "i", "ii", "u", "uu", "ri", "e", "oi", "o", "ou", "hasanta")]
    urls = [u for u in urls if u]
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=str(app)))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{httpd.server_address[1]}/"
    for u in urls:
        try:
            with urllib.request.urlopen(base + u, timeout=10) as r:
                if r.status != 200 or len(r.read()) < 500:
                    problems.append(f"{u} is empty")
        except Exception as err:  # noqa: BLE001
            problems.append(f"{u}: {err}")
    app_checks = browser_check(base)
    httpd.shutdown()

    alternatives = [w for c in letters for w in c["words"][1:]]
    print(f"after:  {len(words)} words ({len(alternatives)} alternatives), every one with a word clip and a spelling clip")
    print(f"        {len(urls)} clips served over HTTP")
    print("\n".join(line for line in install.splitlines() if line.strip().startswith(("✓", "✗"))))
    for line in app_checks:
        print(line)
        if line.startswith("  ✗"):
            problems.append(line.strip())
    if problems:
        print("\nPROBLEMS:\n  " + "\n  ".join(problems[:30]))
        raise SystemExit(1)
    print("\nOK: every clip the app can play has a voice.")
    shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
