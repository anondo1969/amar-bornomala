#!/usr/bin/env python3
"""End-to-end check of the whole app in headless Chromium (the one-card screen and its menu).

    pip install playwright pillow && playwright install chromium
    python3 tests/e2e/run.py            # checks only
    python3 tests/e2e/run.py --shots    # also refresh docs/screenshots/

It serves the folder on localhost, uses a fake microphone, and fails on any
page error, Content-Security-Policy or Trusted Types violation.
Chromium (open-source build) cannot decode AAC, so stock .m4a clips are not
heard here; recorded WAV clips are.
"""
from __future__ import annotations

import io, json, re, math, os, struct, sys, tempfile, threading, time, unicodedata, wave, zipfile
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path

from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[2]

# ---- What the tests expect follows the app's own files: text/texts.json for the words on screen and
#      data/*.json for the cards. A family can reword texts and reorder or change cards, and the
#      tests still hold. (Words the tests type themselves stay as they are.)
TEXT = {k: v for k, v in json.loads((ROOT / "text/texts.json").read_text(encoding="utf-8")).items() if isinstance(v, dict)}


def tx(key, **values):
    """The current text for "file.key", with its {placeholders} filled in."""
    file, name = key.split(".", 1)
    return re.sub(r"\{(\w+)\}", lambda m: str(values.get(m.group(1), m.group(0))), TEXT[file][name])


def tx_part(key):
    """The longest stretch of a text between its placeholders: what a shown message must contain."""
    file, name = key.split(".", 1)
    return max(re.split(r"\{\w+\}", TEXT[file][name]), key=lambda part: len(part.strip())).strip()


_letters = json.loads((ROOT / "data/letters.json").read_text(encoding="utf-8"))
LETTERS = {c["id"]: c for c in (_letters if isinstance(_letters, list) else _letters["letters"])}
NUMBERS = {n["id"]: n for n in json.loads((ROOT / "data/numbers.json").read_text(encoding="utf-8"))}
SPELLING = json.loads((ROOT / "data/spelling.json").read_text(encoding="utf-8"))
LETTER_ID = {c["letter"]: cid for cid, c in LETTERS.items()}
RHYMES = [r for r in json.loads((ROOT / "data/rhymes.json").read_text(encoding="utf-8")) if not r.get("retired")]
_shape = lambda v: v["width"] / v["height"]                                              # noqa: E731
# for the sideways checks: a rhyme whose first picture is upright, with the widest picture of such rhymes
SIDE_RHYME = max([r for r in RHYMES if _shape(r["verses"][0]) < 1] or RHYMES, key=lambda r: max(map(_shape, r["verses"])))
SIDE_WIDE = max(SIDE_RHYME["verses"], key=_shape)


def words(cid):
    """A letter's words, in the data's order (the first is the card shown first)."""
    return [w["word"] for w in LETTERS[cid]["words"]]


def first_word(cid):
    return words(cid)[0]


def word_of(wid):
    return next(w["word"] for c in LETTERS.values() for w in c["words"] if w.get("id") == wid)


def number_word(nid):
    return NUMBERS[nid]["word"]


def part(key):
    return next(p for p in SPELLING["parts"] if p["key"] == key)


def clip(path):
    """An audio path as the tests see it requested: "spelling/c01.m4a"."""
    return (path or "").split("assets/audio/", 1)[-1]


def hit(page, word, piece):
    """The part of a word the app highlights for a letter or sign, by the app's own rule."""
    return page.evaluate("async ([w, p]) => (await import('./js/bn.js')).markBlocks(w, p).filter((b) => b.hit).map((b) => b.text).join('')", [word, piece])


def hit_part(page, key):
    """The highlighted piece of a spelling part's example word in the menu, by the app's own rule."""
    return page.evaluate("""async (key) => { const sp = await import('./js/spelling.js'); const bn = await import('./js/bn.js');
        const p = sp.DEFAULT_PARTS.find((x) => x.key === key); return bn.markBlocks(p.example, sp.pieceOf(p)).filter((b) => b.hit).map((b) => b.text).join(''); }""", key)


def show_word(page, word):
    """Press "another word" until the card shows this word."""
    for _ in range(12):
        if page.locator(".card-word-text").inner_text().strip() == word:
            return
        page.wait_for_timeout(350)                                    # past the double-tap guard
        page.locator(".card-more").click()
    expect(page.locator(".card-word-text")).to_have_text(word)
SHOTS = ROOT / "docs/screenshots"
TAKE_SHOTS = "--shots" in sys.argv
TMP = Path(tempfile.mkdtemp(prefix="abm-e2e-"))
PHONE = {"viewport": {"width": 390, "height": 844}, "device_scale_factor": 2, "is_mobile": True, "has_touch": True}
TABLET = {"viewport": {"width": 820, "height": 1180}, "device_scale_factor": 1.5, "is_mobile": True, "has_touch": True}
DESKTOP = {"viewport": {"width": 1440, "height": 900}, "device_scale_factor": 1.25}
results: list[tuple[str, bool, str]] = []


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def handle(self):
        try:
            super().handle()
        except (BrokenPipeError, ConnectionResetError):
            pass  # the browser closed a page mid-download


def serve():
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=str(ROOT)))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd, f"http://127.0.0.1:{httpd.server_address[1]}/"


def make_png(path: Path, color=(214, 120, 64)):
    from PIL import Image, ImageDraw
    img = Image.new("RGB", (480, 360), color)
    d = ImageDraw.Draw(img)
    for i in range(0, 480, 24):
        d.line([(i, 0), (i + 120, 360)], fill=(250, 220, 170), width=6)
    img.save(path)
    return path


def wav_bytes(seconds=1.0, rate=16000, freq=440.0):
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate)
        pad = int(rate * 0.3)
        frames = [0] * pad + [int(12000 * math.sin(2 * math.pi * freq * i / rate)) for i in range(int(rate * seconds))] + [0] * pad
        w.writeframes(struct.pack(f"<{len(frames)}h", *frames))
    return buf.getvalue()


def stored_zip(path: Path, entries: dict[str, bytes | str]):
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_STORED) as z:
        for name, data in entries.items():
            z.writestr(name, data)
    return path


class Watch:
    """Collects console errors, page errors and security violations for one page."""
    IGNORE = ("/assets/fonts/",)

    def __init__(self, page, name):
        self.problems = []
        page.on("pageerror", lambda e: self.problems.append(f"{name} pageerror: {e}"))
        page.on("console", self.console)
        page.on("requestfailed", lambda r: None)
        self.name = name

    def console(self, msg):
        text = msg.text
        bad = msg.type == "error" or "Content Security Policy" in text or "TrustedHTML" in text or "Trusted Type" in text
        if bad and not any(i in text for i in self.IGNORE) and "404" not in text:
            self.problems.append(f"{self.name} console {msg.type}: {text}")


def check(name, fn):
    try:
        fn()
        results.append((name, True, ""))
        print(f"  ok   {name}")
    except Exception as e:  # noqa: BLE001
        results.append((name, False, repr(e)[:400]))
        print(f"  FAIL {name}: {repr(e)[:400]}")


def ready(page, url):
    page.goto(url)
    page.wait_for_selector('html[data-ready="true"]', timeout=15000)


def picture_loaded(page, timeout=10000):
    """Wait until the card's picture has loaded. Polled from here with page.evaluate, not wait_for_function:
    wait_for_function's later polls run eval inside the page, which the app's CSP and Trusted Types block."""
    end = time.monotonic() + timeout / 1000
    while not page.evaluate("() => { const i = document.querySelector('.card-picture img'); return !!(i && i.complete && i.naturalWidth > 0); }"):
        if time.monotonic() > end:
            raise AssertionError("the card's picture did not load")
        page.wait_for_timeout(100)


IN_APP = lambda u: u.split("?")[0].split("#")[0].rsplit("/", 1)[-1] in ("app", "app.html")   # app.html (Cloudflare drops ".html")


def dismiss_welcome(page):
    """A new device starts on the welcome page, at the app's own address: start with the ready-made content."""
    if page.locator('[data-action="start"]').count():
        page.locator('[data-action="start"]').first.click()
        page.wait_for_url(IN_APP)
        page.wait_for_selector('html[data-ready="true"]')


def shot(page, name, full=False):
    if TAKE_SHOTS:
        SHOTS.mkdir(parents=True, exist_ok=True)
        page.wait_for_timeout(250)
        page.screenshot(path=str(SHOTS / f"{name}.jpg"), type="jpeg", quality=82, full_page=full)


def answer_round(page, max_questions=20):
    """Answer every question correctly by reading the target the quiz exposes."""
    for _ in range(max_questions):
        if page.locator("#quiz-root .bravo").count():
            return
        quiz = page.locator("#quiz-root .quiz[data-target]")
        target = quiz.get_attribute("data-target")
        page.locator(f'#quiz-root .answers [data-id="{target}"]').click()
        page.wait_for_function(
            "t => !document.querySelector('#quiz-root .quiz[data-target]') || document.querySelector('#quiz-root .quiz[data-target]').dataset.target !== t || document.querySelectorAll('#quiz-root .quiz-dots i.done').length > 0 && false",
            arg=target, timeout=8000) if False else page.wait_for_function(
            """t => { const q = document.querySelector('#quiz-root .quiz'); return !q.dataset.target || q.dataset.target !== t || q.querySelector('.quiz-dots .now') === null; }""",
            arg=target, timeout=8000)
    raise AssertionError("round did not finish")



def tab(page, key):
    """Open a menu section; on narrow screens first go to all sections (tx("card-and-menu.sob_bhag"))."""
    t = page.locator(f'.menu-tab[data-section="{key}"]')
    if not t.is_visible():
        page.locator(".sections-btn").click()
    t.click()


def open_voice_sections(page):
    """The voice page folds its sections: open them all."""
    page.evaluate("document.querySelectorAll('details.voice-group').forEach((d) => { d.open = true; })")
    page.wait_for_timeout(100)


def go(page, section, card_id):
    """Through the menu: open it, pick a section, tap a letter, number or verse."""
    page.locator(".menu-trigger").click()
    expect(page.locator("dialog.menu")).to_be_visible()
    tab(page, section)
    pick(page, card_id)


def pick(page, card_id):
    """In the open menu, tap a card. With several rhymes, a verse of a rhyme that is not open is reached
    through the rhyme's cover, which opens the rhyme; the menu then shows its verses."""
    key = page.locator(f'.menu-body .key[data-id="{card_id}"]')
    if not key.count() and re.fullmatch(r"r\d{2,3}-\d{2,3}", card_id):
        page.locator(f'.menu-body .key-rhyme[data-rhyme="{card_id.rsplit("-", 1)[0]}"]').click()
        expect(page.locator("dialog.menu")).to_be_hidden()
        page.locator(".menu-trigger").click()
        expect(page.locator("dialog.menu")).to_be_visible()
    key.click()
    expect(page.locator("dialog.menu")).to_be_hidden()


def start_game(page, game, level=None, stage=None):
    """Open a game from the menu; `stage` picks a level (স্তর) first, `level` then easy or hard."""
    page.locator(".menu-trigger").click()
    tab(page, "games")
    page.locator(f'.game-btn[data-game="{game}"]').click()
    if stage:
        page.locator(f'#quiz-root .stage[data-level="{stage}"]').click()
    if level:
        page.locator(f'.levels [data-difficulty="{level}"]').click()


def play_round(page, check_options, max_questions=40):
    """Play a whole round with right answers, checking each question's answer tiles (their ids) first."""
    for _ in range(max_questions):
        if page.locator("#quiz-root .bravo").count():
            return
        page.wait_for_selector("#quiz-root .quiz[data-target]")
        target = page.locator("#quiz-root .quiz[data-target]").get_attribute("data-target")
        ids = page.locator("#quiz-root .answers [data-id]").evaluate_all("els => els.map((e) => e.dataset.id)")
        assert target in ids, f"the answer {target} is among {ids}"
        check_options(ids)
        page.locator(f'#quiz-root .answers [data-id="{target}"]').click()
        page.wait_for_function("t => { const q = document.querySelector('#quiz-root .quiz'); return !q || q.dataset.target !== t || !!document.querySelector('#quiz-root .bravo'); }", arg=target, timeout=8000)
    raise AssertionError("the round did not end")


def hold(page, locator, ms=2800):
    """A long press with the mouse, longer than a lock's 2.5 seconds."""
    box = locator.bounding_box()
    page.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
    page.mouse.down(); page.wait_for_timeout(ms); page.mouse.up()


def touch_hold(page, locator, ms=2800):
    """A long press with a finger (touch events through the browser's own input, as on a phone)."""
    box = locator.bounding_box()
    x, y = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
    cdp = page.context.new_cdp_session(page)
    cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": x, "y": y}]})
    page.wait_for_timeout(ms)
    cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
    cdp.detach()


# the consonant games' nine levels, as the app has them (js/quiz-engine.js), then চূড়ান্ত with all 39
CONSONANT_LEVELS = ["ক খ গ ঘ ঙ", "চ ছ জ ঝ ঞ", "ট ঠ ড ঢ ণ", "ত থ দ ধ ন", "প ফ ব ভ ম", "য র ল", "শ ষ স হ", "ড় ঢ় য়", "ৎ ং ঃ ঁ"]


def level_ids(n):
    """The card ids of a consonant level's letters."""
    by_letter = {unicodedata.normalize("NFC", c["letter"]): cid for cid, c in LETTERS.items()}
    return {by_letter[unicodedata.normalize("NFC", x)] for x in CONSONANT_LEVELS[n - 1].split()}


def word_text(page):
    return page.locator(".card-word-text").inner_text()


def main():
    httpd, base = serve()
    png = make_png(TMP / "photo.png")
    voice = TMP / "voice.wav"
    voice.write_bytes(wav_bytes())
    watches: list[Watch] = []
    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream", "--autoplay-policy=no-user-gesture-required"])
        ctx = browser.new_context(**PHONE, permissions=["microphone"])
        page = ctx.new_page(); watches.append(Watch(page, "phone"))
        audio_requests = []
        page.on("request", lambda r: audio_requests.append(r.url.split("/assets/audio/")[-1]) if "/assets/audio/" in r.url else None)

        def first_run():
            ready(page, base)
            assert not IN_APP(page.url) and page.locator('[data-action="start"]').count(), "a new device starts on the welcome page, at the app's own address"
            expect(page.locator(".about-hero h1")).to_be_visible()
            expect(page.locator(".facts li").first).to_be_visible()                  # the about page's sections, here too
            shot(page, "01-first-launch")
            dismiss_welcome(page)
            assert IN_APP(page.url)
            assert page.evaluate("localStorage.getItem('amar-borno-mala-returning')") == "1", "the welcome is done: its quick mark is kept (js/returning.js reads it)"
            ready(page, base)                                                         # the app's address again
            assert IN_APP(page.url), "a returning visitor goes straight on to the app"
            # … before the welcome page draws anything, even on a slow network: here js/welcome.js is held back
            # for 1.5 s (with the offline worker off, so the delay applies), and the page must not be drawn meanwhile
            c = browser.new_context(**PHONE, service_workers="block"); pg = c.new_page()
            try:
                ready(pg, base)
                hit = pg.evaluate("""() => { const t = document.querySelector('.welcome-default p'); t.scrollIntoView({ block: 'center' }); const r = t.getBoundingClientRect();
                    return document.elementFromPoint(r.left + 12, r.top + r.height / 2)?.closest('[data-action]')?.dataset.action ?? null; }""")
                assert hit == "start", f"the whole first choice is clickable, its text too: a tap there reaches {hit}"
                pg.locator(".welcome-default p").click(force=True)                    # a tap on its text (the button's area lies over it)
                pg.wait_for_url(IN_APP); pg.wait_for_selector('html[data-ready="true"]')
                def slow(route):
                    time.sleep(1.5)
                    try: route.continue_()
                    except Exception: pass                                            # (the page had already gone on)
                pg.route("**/js/welcome.js", slow)
                pg.add_init_script("""if (/\\/(index\\.html)?$/.test(location.pathname)) new PerformanceObserver((list) => {
                    for (const e of list.getEntries()) if (e.name === 'first-contentful-paint') sessionStorage.setItem('welcome-drawn', location.href); }).observe({ type: 'paint', buffered: true });""")
                ready(pg, base)
                assert IN_APP(pg.url), "a returning visitor goes straight on to the app"
                assert pg.evaluate("sessionStorage.getItem('welcome-drawn')") is None, "a returning visitor must not see the welcome page flash by"
                pg.evaluate("localStorage.clear()"); ready(pg, base)                 # a device from before 8.9.2 (no quick mark): the old way, and the mark is set
                assert IN_APP(pg.url) and pg.evaluate("localStorage.getItem('amar-borno-mala-returning')") == "1", "without the mark the welcome page still sends the visitor on, and sets it"
            finally:
                c.close()
            expect(page.locator(".card-letter-btn")).to_be_visible()
            ready(page, base + "?welcome")                                            # "?welcome" shows the welcome page anyway
            expect(page.locator('[data-action="start"]').first).to_be_visible()
            ready(page, base + "welcome.html")                                       # the old address forwards to the app's address
            assert IN_APP(page.url), "welcome.html forwards (and a returning visitor goes on to the app)"
        check("first launch: the welcome page at the app's address (with the about sections), shown once, its first choice clickable as a whole; a returning visitor goes on to the app before it draws; ?welcome and old links", first_run)

        def welcome_video():
            seen = []
            def on_request(r): seen.append(r.url)
            page.on("request", on_request)
            try:
                ready(page, base + "?welcome")
                page.evaluate("window.__blocked = []; document.addEventListener('securitypolicyviolation', (e) => window.__blocked.push(e.violatedDirective + ' ' + e.blockedURI))")
                box = page.locator(".video-box")
                expect(box.locator(".video-facade")).to_be_visible()
                vid = box.get_attribute("data-video")
                assert box.locator("iframe").count() == 0 and not any("youtube" in u for u in seen), "nothing comes from YouTube before play"
                box.locator(".video-facade").click()
                frame = box.locator("iframe")
                expect(frame).to_have_count(1)
                src = frame.get_attribute("src") or ""
                assert src.startswith(f"https://www.youtube-nocookie.com/embed/{vid}?"), f"the privacy-enhanced player, for the page's own video: {src}"
                assert frame.get_attribute("referrerpolicy") == "strict-origin-when-cross-origin", "YouTube refuses to play without the site's address"
                page.wait_for_timeout(800)
                blocked = page.evaluate("window.__blocked")
                assert not blocked, f"the page's security policy must allow the player: {blocked}"
                for other in ("about.html",):                                          # the same poster on the about page
                    errors = []
                    def on_error(e): errors.append(str(e))
                    page.on("pageerror", on_error)
                    page.goto(base + other)
                    expect(page.locator(".video-box .video-play svg")).to_have_count(1)   # its play icon is drawn
                    expect(page.locator("#about-title")).not_to_be_empty()
                    page.remove_listener("pageerror", on_error)
                    assert not errors, f"{other}: {errors}"
            finally:
                page.remove_listener("request", on_request)
                ready(page, base)                                                     # back to the app for the checks that follow
        check("video: nothing from YouTube before play; then the privacy-enhanced player, allowed by the security policy; the poster on the about page too", welcome_video)

        def slate_at_a_glance():
            look = """() => { const t = document.querySelector('.app-tour'), i = t?.querySelector('img'); if (!i) return null;
                const r = i.getBoundingClientRect(), at = (s) => document.querySelector(s)?.getBoundingClientRect().top ?? null;
                const card = document.querySelector('.about-hero');
                return { afterCard: !!card && !!(card.compareDocumentPosition(t) & Node.DOCUMENT_POSITION_FOLLOWING), first: t.parentElement.firstElementChild === t, href: t.getAttribute('href'),
                  action: t.dataset.action ?? null, src: (i.currentSrc || '').split('/').pop(), loaded: i.complete && i.naturalWidth > 0, named: i.alt,
                  sized: ((s) => { const o = s && i.currentSrc.endsWith(s.getAttribute('srcset')) ? s : i;          // the size written in the page is the shown picture's
                    return i.naturalWidth > 0 && Math.abs(o.getAttribute('width') / o.getAttribute('height') - i.naturalWidth / i.naturalHeight) < .005; })(t.querySelector('source')),
                  even: i.naturalWidth > 0 && Math.abs(r.width / r.height - i.naturalWidth / i.naturalHeight) < .01, width: r.width, left: r.left,
                  page: document.documentElement.clientWidth, wide: document.documentElement.scrollWidth > innerWidth,
                  top: r.top, bottom: r.bottom, nav: at('.gu-nav'), navRight: document.querySelector('.gu-nav')?.getBoundingClientRect().right ?? null,
                  youtube: document.querySelectorAll('a[href*="youtube"]').length }; }"""
            reach = """(sel) => { const t = document.querySelector(sel); t.scrollIntoView({ block: 'center' }); const r = t.getBoundingClientRect();
                const a = document.elementFromPoint(r.left + 12, r.top + r.height / 2)?.closest('a'); return a ? [a.getAttribute('href'), a.dataset.action ?? null] : null; }"""
            def tour(pg):
                end = time.monotonic() + 10
                while True:
                    got = pg.evaluate(look)
                    if (got and got["loaded"]) or time.monotonic() > end:
                        return got
                    pg.wait_for_timeout(100)
            def shown(pg, sel):
                end = time.monotonic() + 10
                while not pg.evaluate("""(sel) => { const t = document.querySelector(sel); t.scrollIntoView({ block: 'center' });
                        const i = t.matches('img') ? t : t.querySelector('img'); return (!i || (i.complete && i.naturalWidth > 0)) && t.getBoundingClientRect().height > 0; }""", sel):
                    if time.monotonic() > end:
                        raise AssertionError(f"{sel} did not show")
                    pg.wait_for_timeout(100)
            def opens_the_slate(pg, what):
                pg.wait_for_url(IN_APP); pg.wait_for_selector('html[data-ready="true"]')
                assert pg.evaluate("localStorage.getItem('amar-borno-mala-returning')") == "1", f"{what}: the choice is remembered, so the app stays open"
            # the welcome page on a new device: the picture right after the app's card, upright on a phone, wide on a computer
            for name, opts, src in (("phone", PHONE, "app-tour-phone.svg"), ("computer", DESKTOP, "app-tour.svg")):
                c = browser.new_context(**opts); pg = c.new_page(); watches.append(Watch(pg, f"slate-at-a-glance-{name}"))
                try:
                    ready(pg, base)
                    got = tour(pg)
                    assert got and got["loaded"] and got["src"] == src, f"welcome, {name}: the picture of the slate is {src}: {got}"
                    assert got["afterCard"] and got["href"] == "app.html" and got["action"] == "start", f"welcome, {name}: after the app's card, a link that starts the app: {got}"
                    assert got["named"] == tx("first-launch.app_tour_alt") and got["even"] and not got["wide"], f"welcome, {name}: named, not stretched, nothing to scroll sideways: {got}"
                    assert got["sized"], f"welcome, {name}: the width and height in index.html are not {src}'s own (scripts/make_app_tour.py prints them): {got}"
                    if name == "phone":
                        assert abs(got["width"] - got["page"]) < 1, f"on a phone the picture takes the page's whole width: {got['width']} of {got['page']}"
                    assert got["youtube"] == 0, "the banner opens the slate now, not the video"
                    # the two choices: two blocks of their own, no title above them, large words, the same large buttons
                    blocks = pg.evaluate("""() => [...document.querySelectorAll('.welcome-choice')].map((b) => ({ block: b.classList.contains('about-block'),
                        h2: parseFloat(getComputedStyle(b.querySelector('h2')).fontSize), p: parseFloat(getComputedStyle(b.querySelector('p')).fontSize),
                        buttons: [...b.querySelectorAll('.btn')].map((x) => [x.classList.contains('btn-big'), getComputedStyle(x).fontSize, getComputedStyle(x).minHeight]) }))""")
                    assert len(blocks) == 2 and all(b["block"] for b in blocks), f"welcome, {name}: the two choices are blocks of their own: {blocks}"
                    assert pg.locator(".welcome-start, .welcome-options").count() == 0, "no block around them, and no title above them"
                    assert all(b["h2"] >= 22 and b["p"] >= 18 for b in blocks), f"welcome, {name}: their words are large: {blocks}"
                    sizes = {tuple(x) for b in blocks for x in b["buttons"]}
                    assert len(sizes) == 1 and next(iter(sizes))[0], f"welcome, {name}: every button of the two is as large as the first: {sizes}"
                finally:
                    c.close()
            # the picture, the app's card (anywhere on it) and the banner each start the app on a new device
            for what, sel, href in (("the picture", ".app-tour", None), ("the app's card", ".about-hero .lead", "app.html"), ("the banner", ".primer-promo img", "app.html")):
                c = browser.new_context(**PHONE); pg = c.new_page(); watches.append(Watch(pg, "slate-at-a-glance-start"))
                try:
                    ready(pg, base)
                    shown(pg, sel)                                                    # (the banner is a lazy picture, far down on a phone)
                    if href:
                        assert pg.evaluate(reach, sel) == [href, "start"], f"welcome: a tap on {what} reaches the link that starts the app"
                    pg.locator(sel).first.click(force=True)
                    opens_the_slate(pg, f"welcome: {what}")
                finally:
                    c.close()
            # the about page: no picture; its card and banner open the slate
            try:
                page.goto(base + "about.html")
                expect(page.locator("#about-title")).not_to_be_empty()
                assert page.locator(".app-tour").count() == 0, "the about page has no picture of the slate"
                assert page.evaluate(reach, ".about-hero .lead") == ["app.html", None] and page.locator(".primer-promo a").get_attribute("href") == "app.html", "about: the card and the banner are links to the slate"
                assert page.evaluate(look) is None and page.evaluate("document.querySelectorAll('a[href*=\"youtube\"]').length") == 0, "about: the banner opens the slate now, not the video"
                page.locator(".about-hero .lead").click(force=True); page.wait_for_url(IN_APP); page.wait_for_selector('html[data-ready="true"]')
                # settings: only স্লেট shows the picture, at the top of its contents, below the menu (beside it on a computer)
                ready(page, base + "settings.html")
                views = page.evaluate("() => [...document.querySelectorAll('#gu-nav a')].map((a) => a.dataset.view)")
                assert "slate" in views and len(views) > 1, f"settings: its menus: {views}"
                for view in [v for v in views if v != "slate"] + ["slate"]:
                    page.locator(f'#gu-nav a[data-view="{view}"]').click()
                    expect(page.locator(f'#gu-nav a[data-view="{view}"]')).to_have_attribute("aria-current", "page")
                    shown = page.locator(".app-tour").count()
                    assert shown == (view == "slate"), f"settings: the picture is in স্লেট only, but {view} shows {shown}"
                got = tour(page)
                assert got["first"] and got["src"] == "app-tour-phone.svg" and got["href"] == "app.html" and got["named"] == tx("first-launch.app_tour_alt") and got["sized"], f"settings → স্লেট, phone: {got}"
                assert got["nav"] < got["top"] and abs(got["width"] - got["page"]) < 1, f"settings → স্লেট, phone: below the menu, across the page: {got}"
                c = browser.new_context(**DESKTOP); pg = c.new_page(); watches.append(Watch(pg, "slate-at-a-glance-settings"))
                try:
                    ready(pg, base + "settings.html#slate")
                    wide = tour(pg)
                    assert wide["first"] and wide["src"] == "app-tour.svg" and wide["sized"] and wide["left"] >= wide["navRight"], f"settings → স্লেট, computer: beside the menu: {wide}"
                finally:
                    c.close()
                page.locator(".app-tour").click()
                page.wait_for_url(IN_APP); page.wait_for_selector('html[data-ready="true"]')
            finally:
                ready(page, base)                                                     # back to the app for the checks that follow
        check("the slate at a glance: after the app's card on the welcome page, and in settings only at the top of স্লেট; upright on a phone and wide on a computer; it, the app's card and the banner open the slate (the card and the banner on the about page too); the welcome page's two choices are blocks of their own", slate_at_a_glance)

        def own_picture():
            c = browser.new_context(**PHONE); pg = c.new_page(); watches.append(Watch(pg, "own-picture"))
            try:
                ready(pg, base)
                pg.locator('[data-action="start"]').first.click(); pg.wait_for_selector(".menu-trigger")
                pg.evaluate("""async (id) => { const { Store } = await import('./js/store.js'); const s = await new Store().open();
                  const c = document.createElement('canvas'); c.width = c.height = 64; c.getContext('2d').fillRect(0, 0, 64, 64);
                  await s.saveBranding({ imageBlob: await new Promise((r) => c.toBlob(r, 'image/png')) });
                  await s.updateCard(id, (r) => { r.customWords = [{ id: `${id}-u1`, word: 'নতুন' }]; r.primary = `${id}-u1`; }); }""", LETTER_ID["ক"])
                ready(pg, base + "app.html")
                go(pg, "consonants", LETTER_ID["ক"])
                logo = pg.locator(".brand img, header img").first.get_attribute("src")
                assert logo.startswith("blob:"), f"the family's app picture is in the top bar: {logo}"
                assert pg.locator(".card-picture img").first.get_attribute("src") == logo, "a card without a picture shows the family's app picture"
                start_game(pg, "letter-vowel", "easy"); answer_round(pg)
                end = pg.locator("#quiz-root .end-sticker img").first.get_attribute("src")
                assert end == pg.locator("#quiz-root .quiz-brand img").first.get_attribute("src"), f"a game ends on the family's app picture: {end}"
            finally:
                c.close()
        check("the family's app picture: shown for a card without a picture, and at the end of a game", own_picture)

        def one_card_screen():
            expect(page.locator(".card-word-text")).to_have_text(first_word("v01"))
            assert page.locator(".card-count").inner_text().startswith("১ /"), "counter uses Bangla digits"
            assert page.locator(".keys, .tests, .tabs").count() == 0, "only the card is on screen"
            pic = page.locator(".card-picture").bounding_box()
            col = page.locator(".column").bounding_box()
            assert pic["width"] >= col["width"] - 40 and abs(pic["width"] - pic["height"]) < 2, f"square picture as wide as the card: {pic} in {col}"
            shot(page, "02-card-phone")
            page.locator(".edge-next").click()
            expect(page.locator(".card-word-text")).to_have_text(first_word("v02"))
            page.wait_for_timeout(300)
            page.locator(".edge-prev").click()
            expect(page.locator(".card-word-text")).to_have_text(first_word("v01"))
            page.wait_for_timeout(300)
            box = page.locator(".card-picture").bounding_box()          # swipe left on the picture
            page.mouse.move(box["x"] + box["width"] * .8, box["y"] + box["height"] / 2)
            page.mouse.down(); page.mouse.move(box["x"] + box["width"] * .2, box["y"] + box["height"] / 2, steps=6); page.mouse.up()
            expect(page.locator(".card-word-text")).to_have_text(first_word("v02"))
        check("main screen: only the card; arrows and swipe move between cards", one_card_screen)

        def menu_and_letters():
            page.locator(".menu-trigger").click()
            expect(page.locator("dialog.menu")).to_be_visible()
            expect(page.locator(".back-to-card")).to_be_visible()
            shot(page, "03-menu-vowels-phone")
            page.locator(".back-to-card").click()
            expect(page.locator("dialog.menu")).to_be_hidden()
            page.locator(".menu-trigger").click()
            page.keyboard.press("Escape")
            expect(page.locator("dialog.menu")).to_be_hidden()
            page.locator(".menu-trigger").click()
            page.go_back()
            expect(page.locator("dialog.menu")).to_be_hidden()
            assert page.url.startswith(base), "the back gesture closes the menu, it does not leave the app"
            go(page, "consonants", "c01")
            expect(page.locator(".card-word-text")).to_have_text(first_word("c01"))
            go(page, "consonants", "c33")
            expect(page.locator(".card-word-text")).to_have_text(first_word("c33"))
            expect(page.locator(".card-word-text .hit")).to_have_text(hit(page, first_word("c33"), LETTERS["c33"]["letter"]))
            go(page, "consonants", "c13")
            expect(page.locator(".card-word-text .hit")).to_have_text(hit(page, first_word("c13"), LETTERS["c13"]["letter"]))
            go(page, "consonants", "c37")
            assert page.locator(".card-letter-btn .sign-glyph").count() == 1, "ং is drawn from its outline"
            page.locator(".menu-trigger").click()
            tab(page, "consonants")
            assert page.locator('.menu-body .key[data-id="c39"] .sign-glyph').count() == 1
            expect(page.locator('.menu-body .key.current')).to_have_attribute("data-id", "c37")
            shot(page, "04-menu-consonants-phone")
            page.locator(".back-to-card").click()
        check("menu: opens, closes (button, Escape, back), letters jump to their card", menu_and_letters)

        def locks():
            set_locks = """async (on) => { const m = await import('./js/store.js'); const st = await new m.Store().open(); await st.saveSettings({ menuLock: on, settingsLock: on }); }"""
            page.evaluate(set_locks, True)
            page.reload(); page.wait_for_selector("html[data-ready='true']")
            trigger, menu, hint = page.locator(".menu-trigger"), page.locator("dialog.menu"), page.locator(".trigger-hint")
            expect(trigger).to_have_class(re.compile(r"\blocked\b"))
            # a tap only explains
            trigger.click()
            expect(hint).to_have_class(re.compile(r"\bshow\b"))
            expect(hint).to_have_text(tx("card-and-menu.menute_jete_chepe_rakhun"))
            expect(menu).to_be_hidden()
            # holding the button: the ring fills, and the menu opens only after the whole 2.5 seconds
            box = trigger.bounding_box()
            page.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
            page.mouse.down(); page.wait_for_timeout(700)
            expect(trigger).to_have_class(re.compile(r"\bholding\b"))
            assert not menu.is_visible(), "the menu waits for the whole hold"
            page.wait_for_timeout(2200); page.mouse.up()
            expect(menu).to_be_visible()
            # a key held to open it keeps repeating: inside the menu the repeats are ignored
            prevented = page.evaluate("""() => { const e = new KeyboardEvent('keydown', { key: 'Enter', repeat: true, bubbles: true, cancelable: true });
                document.activeElement.dispatchEvent(e); return e.defaultPrevented; }""")
            assert prevented, "a repeated Enter must not press the menu's buttons"
            page.keyboard.press("Escape"); expect(menu).to_be_hidden()
            # the keyboard: holding Enter on the button opens it too
            trigger.focus(); page.keyboard.down("Enter"); page.wait_for_timeout(2800); page.keyboard.up("Enter")
            expect(menu).to_be_visible()
            page.keyboard.press("Escape"); expect(menu).to_be_hidden()
            # the settings lock still works as before: a tap stays, a hold opens settings
            gear = page.locator(".topbar .settings-btn")
            gear.click(); page.wait_for_timeout(300)
            assert IN_APP(page.url), "a tap on the locked gear stays on the card"
            expect(page.locator(".topbar .hold-hint")).to_have_text(tx("card-and-menu.borora_batonoti_chepe_dhore"))
            box = gear.bounding_box()
            page.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
            page.mouse.down(); page.wait_for_url(re.compile(r"settings"), timeout=6000); page.mouse.up()
            # the switch sits in স্লেট, right under the settings lock
            page.goto(page.url.split("#")[0] + "#slate"); page.wait_for_timeout(400)
            expect(page.get_by_text(tx("settings-slate.menu_batone_tala"), exact=True)).to_be_visible()
            # both off again: a plain tap opens the menu at once
            ready(page, base); dismiss_welcome(page)
            page.evaluate(set_locks, False)
            page.reload(); page.wait_for_selector("html[data-ready='true']")
            trigger.click(); expect(menu).to_be_visible()
            page.keyboard.press("Escape"); expect(menu).to_be_hidden()
        check("locks: with the menu lock and the settings lock on, a tap only shows a hint; a 2.5-second hold (pointer or Enter) opens the menu or settings; the switch is in স্লেট", locks)

        def numbers():
            go(page, "numbers1", "n014")
            expect(page.locator(".card-word-text")).to_have_text(number_word("n014"))
            expect(page.locator(".card-count")).to_have_text("১৪ / ৩০")           # ০ comes first, and ১৪ still counts ১৪ / ৩০
            shot(page, "05-card-number-phone")
            page.locator(".menu-trigger").click()
            tab(page, "numbers2")
            expect(page.locator(".menu-body .key")).to_have_count(70)
            expect(page.locator(".num-group")).to_have_count(7)
            shot(page, "06-menu-numbers-phone")
            page.locator('.menu-body .key[data-id="n047"]').click()
            expect(page.locator(".card-word-text")).to_have_text(number_word("n047"))
            # ০ (শূন্য): first in ১–৩০, on a row of its own, so the rows stay ১–৫, ৬–১০ …; its card counts ০ / ৩০
            page.locator(".menu-trigger").click()
            tab(page, "numbers1")
            keys = page.locator(".menu-body .key")
            expect(keys).to_have_count(31)
            zero, one, five = (keys.nth(i).bounding_box() for i in (0, 1, 5))
            assert keys.first.get_attribute("data-id") == "n000", keys.first.get_attribute("data-id")
            assert one["y"] > zero["y"] + zero["height"] / 2 and abs(one["x"] - zero["x"]) < 2 and abs(five["y"] - one["y"]) < 2, \
                f"০ alone on the first row, then ১–৫: {zero}, {one}, {five}"
            keys.first.click()
            expect(page.locator(".card-word-text")).to_have_text(number_word("n000"))
            expect(page.locator(".card-count")).to_have_text("০ / ৩০")
            picture_loaded(page)
            assert page.locator(".card-picture img").get_attribute("src").endswith("/000.webp"), "০ has its own picture"
            page.keyboard.press("ArrowRight")                                        # the next card is ১
            expect(page.locator(".card-word-text")).to_have_text(number_word("n001"))
            expect(page.locator(".card-count")).to_have_text("১ / ৩০")
        check("numbers: ০, then ১–৩০, and ৩১–১০০ (grouped in tens) from the menu", numbers)

        WHOLE = """() => { const img = document.querySelector('.card-picture img'); const b = img.getBoundingClientRect(); const c = document.querySelector('.card-picture').getBoundingClientRect();
            return { ratio: b.width / b.height, natural: img.naturalWidth / img.naturalHeight, w: b.width, h: b.height,
                     inside: b.left >= c.left - 1 && b.right <= c.right + 1 && b.top >= c.top - 1 && b.bottom <= c.bottom + 1 }; }"""

        def picture_whole(label):
            picture_loaded(page)
            page.wait_for_timeout(150)
            pic = page.evaluate(WHOLE)
            assert abs(pic["ratio"] - pic["natural"]) < 0.02 and pic["inside"] and pic["w"] > 150, f"{label}: the picture is whole, in its own shape, inside the card: {pic}"

        def rhymes():
            rhyme = RHYMES[0]
            verses = rhyme["verses"]
            sounds = []
            page.on("request", lambda r: sounds.append(r.url.split("/assets/")[-1]) if "/assets/rhymes/" in r.url and r.url.endswith(".m4a") else None)
            go(page, "rhymes", verses[0]["id"])
            expect(page.locator(".screen")).to_have_attribute("data-kind", "verse")
            expect(page.locator(".verse-title")).to_have_text(rhyme["title"])
            expect(page.locator(".verse-author")).to_have_text(rhyme["author"])
            expect(page.locator(".verse-line")).to_have_text(verses[0]["lines"])
            expect(page.locator(".verse-count")).to_have_text(f"১ / {verses[-1]['numeral']}")
            expect(page.locator(".card-letter-btn")).to_be_hidden()
            picture_whole("verse 1")
            page.wait_for_timeout(1300)
            assert verses[0]["audio"].split("assets/")[-1] in sounds, f"the verse's recording (or the chime) plays: {sounds}"
            shot(page, "05b-card-verse-phone")
            page.locator(".edge-next").click()
            expect(page.locator(".verse-count")).to_have_text("২ / " + verses[-1]["numeral"])
            expect(page.locator(".verse-title")).to_have_count(0)                         # the title only on the first verse
            expect(page.locator(".verse-line")).to_have_text(verses[1]["lines"])
            page.wait_for_timeout(300)
            page.locator(".edge-prev").click(); page.wait_for_timeout(300)
            page.locator(".edge-prev").click()                                            # round: from the first to the last verse
            expect(page.locator(".verse-line")).to_have_text(verses[-1]["lines"])
            page.locator(".menu-trigger").click()
            expect(page.locator(".menu-tab.active")).to_have_attribute("data-section", "rhymes")
            expect(page.locator(".menu-body .key-verse")).to_have_count(len(verses))
            expect(page.locator(".menu-body .rhyme-name")).to_contain_text(rhyme["title"])
            expect(page.locator(f'.menu-body .key-verse[data-id="{verses[-1]["id"]}"]')).to_have_class(re.compile(r"\bcurrent\b"))
            if len(RHYMES) > 1:                                                         # several: every rhyme has its cover
                expect(page.locator(".menu-body .key-rhyme")).to_have_count(len(RHYMES))
            pick(page, SIDE_WIDE["id"])                                                  # a wide picture
            expect(page.locator(".verse-line")).to_have_text(SIDE_WIDE["lines"])
            picture_whole(f"{SIDE_WIDE['id']} (a wide picture)")
            page.locator(".verse-say").click()
            page.locator(".menu-trigger").click()
            tab(page, "vowels")
            page.locator('.menu-body .key[data-id="v01"]').click()
            expect(page.locator(".card-word-text")).to_have_text(first_word("v01"))
            expect(page.locator(".card-verse")).to_be_hidden()
        check("ছড়া: a card per verse from the menu, the title and author on the first, the picture whole in its own shape; the arrows stay in the rhyme", rhymes)

        def rhymes_sideways_and_guides():
            expect(page.locator(".menu-trigger .block-rhymes svg")).to_be_visible()               # a book among the menu button's blocks
            SIDEWAYS = """() => { const p = document.querySelector('.card-picture').getBoundingClientRect(), v = document.querySelector('.card-verse'), t = v.getBoundingClientRect(),
                i = document.querySelector('.card-picture img').getBoundingClientRect(), card = document.querySelector('.card-bg').getBoundingClientRect();
                return { p: p.width, t: t.width, beside: t.left >= p.right - 1, tall: i.height / p.height, card: card.width, screen: innerWidth,
                         size: parseFloat(getComputedStyle(v).fontSize), fits: v.scrollHeight <= v.clientHeight + 1 && v.scrollWidth <= v.clientWidth + 1 }; }"""
            for name, opts in (("computer", {"viewport": {"width": 1440, "height": 900}}),
                               ("sideways phone", {**PHONE, "viewport": {"width": 844, "height": 390}}),
                               ("sideways Pixel 9a", {**PHONE, "viewport": {"width": 818, "height": 331}})):
                c = browser.new_context(**opts)
                pg = c.new_page(); watches.append(Watch(pg, f"rhymes, {name}"))
                ready(pg, base); dismiss_welcome(pg)
                go(pg, "rhymes", SIDE_RHYME["verses"][0]["id"])
                picture_loaded(pg)
                pg.wait_for_timeout(250)
                box = pg.evaluate(SIDEWAYS)
                assert box["beside"], f"{name}: sideways, the verse is beside its picture: {box}"
                assert box["tall"] > 0.97, f"{name}: an upright picture is as tall as the card allows: {box}"
                assert box["fits"], f"{name}: the first verse (title, author, lines) fits beside the picture: {box}"
                if name == "computer":                                                   # the paintings beside the card stay in view
                    share = box["p"] / (box["p"] + box["t"])
                    assert 0.64 < share < 0.76, f"{name}: the picture's part is about 70 %: {share:.2f}"
                else:                                                                    # a touch screen: the card fills the width, the text is as big as fits
                    assert box["card"] >= box["screen"] - 2 * 24 - 4, f"{name}: the card fills the screen's width: {box}"
                    assert box["size"] >= 20, f"{name}: the text is as big as fits, not small: {box}"
                go(pg, "rhymes", SIDE_WIDE["id"])                                       # the wide picture: a narrower text part
                picture_loaded(pg)
                pg.wait_for_timeout(250)
                wide = pg.evaluate(SIDEWAYS)
                assert wide["fits"] and abs(wide["size"] - box["size"]) < .2, f"{name}: the same text size on every verse of the rhyme, and it fits: {box} {wide}"
                c.close()
            for url, sel, count in ((base + "?welcome", "ol.steps img", 5), (base + "settings.html#identity", "ol.guide img", 9)):
                ready(page, url)
                shown = page.evaluate("""async (sel) => { const imgs = [...document.querySelectorAll(sel)];
                    for (const i of imgs) { i.loading = 'eager'; await i.decode().catch(() => {}); }
                    return imgs.map((i) => [i.getAttribute('src'), i.naturalWidth > 0]); }""", sel)
                assert len(shown) == count and all(ok for _, ok in shown), f"{url}: every guide picture shows: {shown}"
                assert any(src.endswith("rhymes.svg") for src, _ in shown), f"{url}: the ছড়া picture is there"
            assert any(src.endswith("slate.svg") for src, _ in shown) and any(src.endswith("games.svg") for src, _ in shown), "সাজাই: স্লেট and খেলা too"
            # সাজাই's steps: each one done in another section links there, named as in the side menu; the first two are on this page
            links = page.evaluate("() => [...document.querySelectorAll('ol.guide > li')].map((li) => li.querySelector('a')?.getAttribute('href') ?? null)")
            assert links == [None, None, "#cards", "#rhymes", "#voices", "#slate", "#games", "#backup", "#backup"], f"সাজাই: each step links to its section: {links}"
            pills = page.evaluate("() => [...document.querySelectorAll('ol.guide .guide-go')].map((g) => [g.closest('a').getAttribute('href'), g.textContent.trim()])")
            nav = page.evaluate("() => Object.fromEntries([...document.querySelectorAll('#gu-nav a')].map((a) => ['#' + a.dataset.view, a.textContent.trim()]))")
            assert len(pills) == 7 and all(nav[href] == label for href, label in pills), f"each link names its section as the side menu does: {pills} {nav}"
            for href, view in (("#voices", "voices"), ("#backup", "backup")):
                page.locator(f'ol.guide a[href="{href}"]').last.click()                  # for ব্যাকআপ: the restore step's link
                expect(page.locator(f'#gu-nav a[data-view="{view}"]')).to_have_attribute("aria-current", "page")
                assert page.evaluate("() => scrollY") < 5, f"{view} opens at its top"
                ready(page, base + "settings.html#identity")
                expect(page.locator("ol.guide")).to_be_visible()
            ready(page, base)                                                         # back to the card, for the checks that follow
            expect(page.locator(".card-word-text")).to_be_visible()
        check("ছড়া sideways: on a computer the picture's part about 70 %; on phones (Pixel 9a too) the card fills the width and the text is as big as fits, the same on every verse; the book on the menu button; the guide pictures; সাজাই's steps link to their sections", rhymes_sideways_and_guides)

        def logo_home():
            before = word_text(page)
            audio_requests.clear()
            page.locator(".topbar .brand").click()
            page.wait_for_timeout(500)
            assert any("ui/app-name" in u for u in audio_requests), f"the app's name is said: {audio_requests}"
            assert word_text(page) == before, "the card stays as it was"
            page.locator(".menu-trigger").click()
            tab(page, "vowels")
            page.locator(".menu-top .brand").click()
            expect(page.locator("dialog.menu")).to_be_hidden()
            assert word_text(page) == before, "from the menu too, the card stays"
            start_game(page, "letter-vowel", "easy")
            expect(page.locator("#quiz-root")).to_be_visible()
            page.locator(".quiz-brand").click()
            expect(page.locator("#quiz-root")).to_be_hidden()
            assert word_text(page) == before, "from a game too, the card stays"
        check("logo and name: back to the start screen, say the name, card unchanged", logo_home)

        def quiz_letters():
            go(page, "vowels", "v01")
            page.locator(".menu-trigger").click()
            tab(page, "games")
            shot(page, "07-menu-games-phone")
            page.locator('.game-btn[data-game="letter-vowel"]').click()
            shot(page, "08-test-levels-phone")
            page.locator('.levels [data-difficulty="hard"]').click()
            target = page.locator("#quiz-root .quiz[data-target]").get_attribute("data-target")
            shot(page, "09-test-listen-phone")
            page.locator(f'#quiz-root .answers [data-id="{target}"]').dblclick()
            page.wait_for_function("t => document.querySelector('#quiz-root .quiz').dataset.target !== t", arg=target, timeout=8000)
            assert page.locator("#quiz-root .quiz-dots i.done").count() == 1, "a double tap advances once"
            answer_round(page)
            expect(page.locator("#quiz-root .bravo")).to_be_visible()
            shot(page, "11-test-done-phone")
            page.get_by_role("button", name=tx("games.shekhar_patay_phiri")).click()
            expect(page.locator("#quiz-root")).to_be_hidden()
        check("tests: from the menu; a double tap advances once; end screen", quiz_letters)

        def quiz_picture_word():
            start_game(page, "spelling-consonant", stage="1")
            target = page.locator("#quiz-root .quiz[data-target]").get_attribute("data-target")
            wrong = page.locator(f'#quiz-root .answers [data-id]:not([data-id="{target}"])').first
            wrong.click()
            expect(wrong).to_have_class(re.compile("wrong"))
            shot(page, "10-test-picture-word-phone")
            answer_round(page)
            expect(page.locator("#quiz-root .bravo")).to_be_visible()
            page.get_by_role("button", name=tx("games.shekhar_patay_phiri")).click()
        check("tests: picture–word round uses the default cards", quiz_picture_word)

        def quiz_mixed_and_numbers():
            start_game(page, "mixed-mixed")
            kinds = page.locator("#quiz-root .answers .key").evaluate_all("els => els.map(e => e.classList.contains('key-num') ? 'n' : 'l')")
            assert "n" in kinds and "l" in kinds, f"mixed test must mix, got {kinds}"
            page.locator("#quiz-root .quiz-close").click()
            start_game(page, "number-number")
            expect(page.locator("#quiz-root .stages .stage")).to_have_count(11)               # the counting game's ten levels and চূড়ান্ত
            page.locator('#quiz-root .stage[data-level="4"]').click()
            page.locator('.levels [data-difficulty="hard"]').click()
            target = page.locator("#quiz-root .quiz[data-target]").get_attribute("data-target")
            assert 31 <= int(target[1:]) <= 40, target
            ns = [NUMBERS[i]["n"] for i in page.locator("#quiz-root .answers [data-id]").evaluate_all("els => els.map((e) => e.dataset.id)")]
            assert len(set(ns)) == 5 and all(31 <= n <= 40 for n in ns), f"hard: five numbers of স্তর ৪, got {ns}"
            page.keyboard.press("Escape")
            expect(page.locator("#quiz-root")).to_be_hidden()
            start_game(page, "number-number", "easy", stage="1")                                # easy: two neighbours, the smaller first
            ns = [NUMBERS[i]["n"] for i in page.locator("#quiz-root .answers [data-id]").evaluate_all("els => els.map((e) => e.dataset.id)")]
            assert len(ns) == 2 and ns[1] == ns[0] + 1 and 1 <= ns[0] and ns[1] <= 10, ns
            page.keyboard.press("Escape")
            expect(page.locator("#quiz-root")).to_be_hidden()
        check("tests: mixed test mixes; the listening number game has the counting game's levels (স্তর ৪: ৩১–৪০, five numbers in hard; two neighbours in easy); Escape closes", quiz_mixed_and_numbers)

        def consonant_levels():
            consonants = {cid for cid, c in LETTERS.items() if c["part"] == "consonant"}
            card = lambda wid: wid.split("-")[0]                                                 # noqa: E731  (a picture tile's id is its word's)
            for game in ("letter-consonant", "spelling-consonant"):
                start_game(page, game)
                expect(page.locator("#quiz-root .stages .stage")).to_have_count(10)              # nine levels and চূড়ান্ত, no easy or hard
                expect(page.locator("#quiz-root .stage-final")).to_have_attribute("data-level", "10")
                shown = page.locator('#quiz-root .stage[data-level="6"] .stage-letters').inner_text().split()
                assert shown == CONSONANT_LEVELS[5].split(), f"স্তর ৬ shows its letters: {shown}"
                page.locator("#quiz-root .quiz-close").click()
            for game, stage, size, pool in (("letter-consonant", "6", 3, level_ids(6)),          # য র ল: all three, every time
                                            ("letter-consonant", "1", 3, level_ids(1)),          # three of ক খ গ ঘ ঙ
                                            ("letter-consonant", "10", 5, consonants),           # চূড়ান্ত: five of all 39
                                            ("spelling-consonant", "9", 3, level_ids(9))):       # pictures: three words of ৎ ং ঃ ঁ
                start_game(page, game, stage=stage)
                assert not page.locator(".levels [data-difficulty]").count(), "a level starts the game at once"
                def rule(ids, size=size, pool=pool, game=game):
                    cards = [card(i) for i in ids] if game.startswith("spelling") else ids
                    assert len(cards) == size and len(set(cards)) == size and set(cards) <= pool, f"{game} স্তর {stage}: {cards}"
                play_round(page, rule)
                expect(page.locator("#quiz-root .bravo")).to_be_visible()
                page.locator("#quiz-root .quiz-close").click()
                expect(page.locator("#quiz-root")).to_be_hidden()
            start_game(page, "letter-vowel", "hard")                                              # the vowels' hard game: three of the group
            assert page.locator("#quiz-root .answers [data-id]").count() == 3, "vowels, hard: three tiles by default"
            page.keyboard.press("Escape")
            # বর্ণের খেলায় কয়টি টাইল: four, then back to three
            for n in ("4", "3"):
                ready(page, base + "settings.html#games")
                page.locator(f'label.seg:has(input[name="letterChoices"][value="{n}"])').click()
                expect(page.locator("#toast")).to_contain_text(tx("settings-games.rakha_holo"))
                page.wait_for_timeout(400)
                ready(page, base)
                start_game(page, "letter-consonant", stage="2")
                assert page.locator("#quiz-root .answers [data-id]").count() == int(n), f"{n} tiles chosen in settings"
                page.keyboard.press("Escape")
                start_game(page, "letter-vowel", "hard")
                assert page.locator("#quiz-root .answers [data-id]").count() == int(n), f"vowels, hard: {n} tiles chosen in settings"
                page.keyboard.press("Escape")
            expect(page.locator("#quiz-root")).to_be_hidden()
        check("tests: consonant games: nine levels and চূড়ান্ত, no easy or hard; three tiles of the level (য র ল all three), five of all 39 in চূড়ান্ত; the picture game too; vowels' hard game three tiles; the tile setting changes both", consonant_levels)

        def counting_game():
            def play_round(check_options):
                for _ in range(40):
                    if page.locator("#quiz-root .bravo").count():
                        return
                    page.wait_for_selector("#quiz-root .quiz[data-target]")
                    target = page.locator("#quiz-root .quiz[data-target]").get_attribute("data-target")
                    ids = page.locator("#quiz-root .answers [data-id]").evaluate_all("els => els.map((e) => e.dataset.id)")
                    assert target in ids, f"the counted number {target} is among {ids}"
                    assert page.locator("#quiz-root .quiz-picture img, #quiz-root .quiz-picture svg").count() == 1, "the number's picture is the question"
                    check_options([NUMBERS[i]["n"] for i in ids])
                    page.locator(f'#quiz-root .answers [data-id="{target}"]').click()
                    page.wait_for_function("t => { const q = document.querySelector('#quiz-root .quiz'); return !q || q.dataset.target !== t || !!document.querySelector('#quiz-root .bravo'); }", arg=target, timeout=8000)
                raise AssertionError("the round did not end")
            def easy(ns):                                                          # স্তর ৩: two neighbours, the smaller first
                assert len(ns) == 2 and ns[1] == ns[0] + 1 and 21 <= ns[0] and ns[1] <= 30, ns
            def hard(ns):                                                          # স্তর ১০: five different numbers of the level
                assert len(ns) == 5 and len(set(ns)) == 5 and all(91 <= n <= 100 for n in ns), ns
            def final_hard(ns):                                                    # চূড়ান্ত: five different numbers from all of ১–১০০
                assert len(ns) == 5 and len(set(ns)) == 5 and all(1 <= n <= 100 for n in ns), ns
            for stage, difficulty, rule in (("3", "easy", easy), ("10", "hard", hard), ("11", "hard", final_hard)):
                start_game(page, "count-count")
                expect(page.locator("#quiz-root .stages .stage")).to_have_count(11)       # ten levels and চূড়ান্ত, then easy or hard
                expect(page.locator("#quiz-root .stage-final")).to_have_attribute("data-level", "11")
                page.locator(f'#quiz-root .stage[data-level="{stage}"]').click()
                page.locator(f'.levels [data-difficulty="{difficulty}"]').click()
                play_round(rule)
                expect(page.locator("#quiz-root .bravo")).to_be_visible()
                page.locator("#quiz-root .quiz-close").click()
                expect(page.locator("#quiz-root")).to_be_hidden()
        check("tests: counting game: ten levels and চূড়ান্ত; easy offers two neighbours, smaller first; hard offers five of the level; whole rounds", counting_game)

        def game_foot():
            foot = page.locator("#quiz-root .quiz-foot")
            menu_btn, gear = foot.locator(".quiz-menu"), foot.locator(".quiz-settings")
            menu, game = page.locator("dialog.menu"), page.locator("#quiz-root")
            def below(where):                                   # the menu on the left, the settings on the right, on screen
                expect(menu_btn).to_have_text(tx("games.menu")); expect(gear).to_have_text(tx("games.oyap_setings"))
                page.wait_for_timeout(400)                      # (each screen rises into place)
                m, g = menu_btn.bounding_box(), gear.bounding_box()
                assert m["x"] + m["width"] < g["x"] and max(m["y"] + m["height"], g["y"] + g["height"]) <= page.viewport_size["height"] + 1, f"{where}: {m}, {g}"
            # below every game screen: the levels, easy or hard, a question, the end of a round
            start_game(page, "count-count"); below("the levels")
            page.locator('#quiz-root .stage[data-level="1"]').click(); below("easy or hard")
            page.locator('.levels [data-difficulty="easy"]').click(); below("a question")
            fits = page.evaluate("""() => { const q = document.querySelector('#quiz-root .quiz-play');
                const f = q.querySelector('.quiz-foot').getBoundingClientRect(), a = q.querySelector('.answers').getBoundingClientRect();
                return q.scrollHeight <= q.clientHeight + 1 && f.top >= a.bottom; }""")
            assert fits, "the buttons sit below the answer tiles, and the game still fits without scrolling"
            # the menu: the game closes and the menu opens at the games
            menu_btn.click()
            expect(game).to_be_hidden(); expect(menu).to_be_visible()
            expect(page.locator('.menu-tab[data-section="games"]')).to_have_attribute("aria-selected", "true")
            expect(page.locator(".menu-body .game-btn")).to_have_count(7)
            page.keyboard.press("Escape"); expect(menu).to_be_hidden()
            start_game(page, "spelling-consonant", stage="6")
            answer_round(page)
            expect(page.locator("#quiz-root .bravo")).to_be_visible(); below("the end of a round")
            # the settings: the settings page, at খেলা
            gear.click()
            page.wait_for_url(re.compile(r"settings(\.html)?#games$")); page.wait_for_selector("html[data-ready='true']")
            expect(page.locator('#gu-nav a[data-view="games"]')).to_have_attribute("aria-current", "page")
            # the locks: a tap only shows a hint, a long press acts, and letting go presses nothing that opened under the finger
            set_locks = """async ([menu, settings]) => { const m = await import('./js/store.js'); const st = await new m.Store().open(); await st.saveSettings({ menuLock: menu, settingsLock: settings }); }"""
            def locks(menu_on, settings_on):
                ready(page, base); dismiss_welcome(page)
                page.evaluate(set_locks, [menu_on, settings_on])
                page.reload(); page.wait_for_selector("html[data-ready='true']")
            def locked_game():                                  # the slate's menu button is locked too: held, then খেলা
                hold(page, page.locator(".menu-trigger")); expect(menu).to_be_visible()
                tab(page, "games"); page.locator('.game-btn[data-game="letter-vowel"]').click()
                page.locator('.levels [data-difficulty="easy"]').click()
                expect(menu_btn).to_have_class(re.compile(r"\blocked\b"))
            try:
                locks(True, True)
                locked_game()
                expect(gear).to_have_class(re.compile(r"\blocked\b"))
                menu_btn.click()
                expect(foot.locator(".hold-hint").first).to_have_text(tx("games.menute_jete_chepe_rakhun"))
                gear.click(); page.wait_for_timeout(300)
                expect(foot.locator(".hold-hint").last).to_have_text(tx("games.setings_menute_jete_chepe_rakhun"))
                assert IN_APP(page.url) and game.is_visible() and not menu.is_visible(), "a tap on a locked button stays in the game"
                box = menu_btn.bounding_box()                   # the ring fills; the menu waits for the whole hold
                page.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
                page.mouse.down(); page.wait_for_timeout(700)
                expect(menu_btn).to_have_class(re.compile(r"\bholding\b"))
                assert not menu.is_visible(), "the menu waits for the whole hold"
                page.wait_for_timeout(2100); page.mouse.up()
                expect(menu).to_be_visible(); expect(game).to_be_hidden()
                page.keyboard.press("Escape"); expect(menu).to_be_hidden()
                locked_game()
                box = gear.bounding_box()
                page.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
                page.mouse.down(); page.wait_for_url(re.compile(r"settings(\.html)?#games$"), timeout=6000); page.mouse.up()
                # by finger, with only the menu locked: the menu opens where the finger is, its own settings button right under it
                locks(True, False)
                locked_game()
                touch_hold(page, menu_btn)
                page.wait_for_timeout(600)
                expect(menu).to_be_visible()
                assert IN_APP(page.url), "letting go after the long press must not press the menu's settings button under the finger"
                page.keyboard.press("Escape"); expect(menu).to_be_hidden()
            finally:
                locks(False, False)
        check("games: below every game screen, the menu (it opens at the games) and the settings (at খেলা); with their locks on, a tap only shows a hint, and a long press acts without pressing what opens under the finger", game_foot)

        def menu_links():
            # অ্যাপ মেনু at the foot of the settings and about pages, between the slate and the other page: it opens the
            # slate with its menu open (app.html#menu, the address then without #menu); back closes the menu, back again
            # returns to the page. On a phone the three are one under another, equally wide.
            c = browser.new_context(**PHONE); pg = c.new_page(); watches.append(Watch(pg, "menu-links"))
            try:
                ready(pg, base); dismiss_welcome(pg)
                rows = {"settings.html": [["app.html", tx("settings.page_back")], ["app.html#menu", tx("settings.page_menu_link")],
                                          ["about.html", tx("settings.page_about_link")]],
                        "about.html": [["app.html", tx("about.last_app_link")], ["app.html#menu", tx("about.last_menu_link")],
                                       ["settings.html", tx("card-and-menu.boroder_setings")]]}
                for url, want in rows.items():
                    pg.goto(base + url)
                    row = pg.locator(".welcome-end .btn-row a")
                    expect(row.nth(1)).to_have_text(want[1][1])
                    got = row.evaluate_all("""(as) => as.map((a) => { const r = a.getBoundingClientRect();
                        return [a.getAttribute('href'), a.textContent.trim(), !!a.querySelector('svg path'), Math.round(r.width), Math.round(r.top)]; })""")
                    assert [g[:2] for g in got] == want and all(g[2] for g in got), f"{url}: the three buttons in order, with their icons: {got}"
                    assert len({g[3] for g in got}) == 1 and got[0][4] < got[1][4] < got[2][4], f"{url}: on a phone, one under another and equally wide: {got}"
                    row.nth(1).click()
                    pg.wait_for_url(IN_APP); pg.wait_for_selector('html[data-ready="true"]')
                    expect(pg.locator("dialog.menu")).to_be_visible()
                    assert not pg.url.endswith("#menu"), f"{url}: the slate's address without #menu: {pg.url}"
                    pg.go_back(); expect(pg.locator("dialog.menu")).to_be_hidden()
                    assert IN_APP(pg.url), f"{url}: back from the menu stays on the slate: {pg.url}"
                    pg.go_back(); pg.wait_for_url(lambda u: u.split("#")[0].rsplit("/", 1)[-1] in (url, url.removesuffix(".html")))
            finally:
                c.close()
        check("অ্যাপ মেনু at the foot of the settings and about pages, between the slate and the other page: it opens the slate with its menu open; back closes the menu, then returns to the page; on a phone the three are one under another", menu_links)

        def settings_identity():
            ready(page, base + "settings.html#identity")
            inp = page.locator("#gu-main .text-input").first
            inp.fill("<script>x</script>")
            page.get_by_role("button", name=tx("settings-identity.namoti_rakhi")).click()
            expect(page.locator("#toast")).to_contain_text(tx("settings-identity.shudhu_bangla_okshore_40"))
            inp.fill("আমাদের বর্ণমালা")
            page.get_by_role("button", name=tx("settings-identity.namoti_rakhi")).click()
            expect(page.locator("#toast")).to_contain_text(tx("settings-identity.namoti_rakha_holo"))
            page.locator('#gu-main input[type=file][accept="image/*"]:not([capture])').first.set_input_files(str(png))
            expect(page.locator("#toast")).to_contain_text(tx("settings.chhobi_ei_dibhaise_rakha"))
            name_row = page.locator(".audio-row", has=page.locator(".audio-label", has_text="আমাদের বর্ণমালা"))
            name_row.locator('input[type=file][accept="audio/*"]').set_input_files(str(voice))
            expect(page.locator("#toast")).to_contain_text(tx("settings.odio_rakha_holo"))
            shot(page, "12-settings-identity-phone")
        check("settings: title validation, own main picture, own voice for the app's name", settings_identity)

        def settings_cards():
            ready(page, base + "settings.html#cards")
            shot(page, "13-settings-cards-phone")
            page.goto(base + "settings.html#cards/c23"); page.wait_for_selector(".word-list")
            default = page.locator(".word-item.is-default")
            expect(default).to_have_count(1)
            default.locator("summary").click()
            expect(default.get_by_role("button", name=tx("settings-cards.kard_muchhi"))).to_be_disabled()
            expect(default.locator(".delete-rule")).to_contain_text("ডিফল্ট")
            default.locator("summary").click()
            add = page.locator(".add-card")
            add.locator(f'input[aria-label="{tx("settings-cards.notun_karder_lekha")}"]').fill(tx("settings-voices.kola"))
            add.get_by_role("button", name=tx("settings-cards.kard_jog_kori")).click()
            expect(page.locator("#toast")).to_contain_text(tx("settings-cards.shobde_bornoti_puro_rupe_2", letter=LETTERS["c23"]["letter"]))          # ব is not in the word: refused
            add.locator(f'input[aria-label="{tx("settings-cards.notun_karder_lekha")}"]').fill("বাবা")
            add.locator(f'input[aria-label="{tx("settings-cards.notun_karder_orth")}"]').fill("father")
            add.locator('input[type=file][accept="image/*"]').set_input_files(str(png))
            expect(add.locator(".inline-status")).to_contain_text(tx("settings-cards.chhobi_neoya_holo"))
            add.locator("label.toggle-field").click()
            add.get_by_role("button", name=tx("settings-cards.kard_jog_kori")).click()
            expect(page.locator("#toast")).to_contain_text("ডিফল্ট")
            item = page.locator(".word-item", has=page.locator(".word-text", has_text="বাবা"))
            expect(item.locator(".word-summary .tag-main")).to_be_visible()
            expect(item).to_have_attribute("open", "")
            item.locator(".audio-row").first.get_by_role("button", name=tx("settings.rekord")).click()
            expect(item.locator(".rec-live")).to_be_visible()
            page.wait_for_timeout(1500)
            item.get_by_role("button", name=tx("settings.thamai")).click()
            expect(page.locator("#toast")).to_contain_text(tx("settings.rekording_rakha_holo"), timeout=10000)
            bagh = page.locator(".word-item", has=page.locator(".word-text", has_text=word_of("c23-2")))
            bagh.locator("summary").click()
            bagh.get_by_role("button", name=tx("settings-cards.kard_muchhi")).click()
            page.get_by_role("button", name=tx("settings-cards.muchhe_pheli")).click()
            expect(page.locator("#toast")).to_contain_text(tx("settings-cards.kardoti_muchhe_phela_holo"))
            expect(page.locator(".removed-item", has_text=word_of("c23-2"))).to_be_visible()
            first = page.locator(".word-item").first
            expect(first.locator(".word-text")).to_have_text("বাবা")                   # a new default card goes to the top

            def press(word, name):                                                   # a card's buttons sit in its fold
                it = page.locator(".word-item", has=page.locator(".word-text", has_text=word)).first
                if it.get_attribute("open") is None:
                    it.locator("summary").click()
                it.get_by_role("button", name=name).click()
            press(word_of("c23-1"), tx("settings-cards.opore"))                      # moved to the top: the default now
            expect(first.locator(".word-text")).to_have_text(word_of("c23-1"))
            expect(first.locator(".word-summary .tag-main")).to_be_visible()
            expect(page.locator("#toast")).to_contain_text(tx("settings-cards.ekhon_dipholt_shishur_patay", word=word_of("c23-1")))
            press("বাবা", tx("settings-cards.opore"))                                 # and back: বাবা first, the default again
            expect(first.locator(".word-text")).to_have_text("বাবা")
            boi = page.locator(".word-item", has=page.locator(".word-text", has_text=word_of("c23-1")))
            if boi.get_attribute("open") is None:
                boi.locator("summary").click()
            boi.locator(f'input[aria-label="{tx("settings-cards.orth_boroder_jony")}"]').fill("a book")
            boi.locator(".field", has_text=tx("settings-cards.orth_boroder_jony")).get_by_role("button", name=tx("settings-cards.rakhi")).click()
            expect(page.locator("#toast")).to_contain_text(tx("settings-cards.orth_rakha_holo"))
            page.locator(".editor-fields .panel").first.locator('input[type=file][accept="audio/*"]').set_input_files(str(voice))
            expect(page.locator("#toast")).to_contain_text(tx("settings.odio_rakha_holo"))
            shot(page, "14-settings-card-editor-phone", full=True)
        check("settings: add a card as default (it goes to the top), record it, delete a stock card, reorder (the first card is the default), edit a meaning", settings_cards)

        def child_reflects():
            ready(page, base)
            expect(page.locator(".topbar .brand-title")).to_have_text("আমাদের বর্ণমালা")
            go(page, "consonants", "c23")
            expect(page.locator(".card-word-text")).to_have_text("বাবা")
            expect(page.locator(".card-picture .pic-photo")).to_be_visible()
        check("child page shows the new default card with its photo", child_reflects)

        def rhyme_settings():
            rhyme = next(r for r in RHYMES if len(r["verses"]) >= 3)
            v = rhyme["verses"][2]
            ready(page, base + f"settings.html#rhymes/{rhyme['id']}")                  # (#rhymes: its verses, or the list of rhymes)
            expect(page.locator(".verse-tile")).to_have_count(len(rhyme["verses"]))
            page.locator(f'.verse-tile[href="#rhymes/{v["id"]}"]').click()
            expect(page.locator(".verse-quote")).to_contain_text(v["lines"][0])
            assert page.locator("#gu-main input[type=text], #gu-main textarea, #gu-main [contenteditable]").count() == 0, "a verse's text cannot be changed"
            page.locator('#gu-main input[type=file][accept="image/*"]:not([capture])').first.set_input_files(str(png))
            expect(page.locator("#toast")).to_contain_text(tx("settings.chhobi_ei_dibhaise_rakha"))
            page.locator('#gu-main input[type=file][accept="audio/*"]').first.set_input_files(str(voice))
            expect(page.locator("#toast")).to_contain_text(tx("settings.odio_rakha_holo"))
            rec = page.evaluate("""async (id) => { const { Store } = await import('./js/store.js'); const s = await new Store().open(); const r = await s.getCardRecord(id);
                const bmp = await createImageBitmap(r.imageBlob); return { w: bmp.width, h: bmp.height, voice: r.audioBlob?.type, keys: Object.keys(r).sort() }; }""", v["id"])
            assert (rec["w"], rec["h"]) == (480, 360) and rec["voice"] == "audio/wav", f"the family's picture keeps its shape (not cut square), and the voice is kept: {rec}"
            assert rec["keys"] == ["audioBlob", "id", "imageBlob", "updated"], rec
            expect(page.locator(".editor-preview .pic-photo")).to_be_visible()
            shot(page, "14b-settings-verse-phone", full=True)
            ready(page, base + f"settings.html#rhymes/{rhyme['id']}")
            expect(page.locator(f'.verse-tile.changed[href="#rhymes/{v["id"]}"]')).to_be_visible()
            if len(RHYMES) > 1:                                                         # the list of rhymes marks this one
                ready(page, base + "settings.html#rhymes")
                expect(page.locator(".rhyme-row")).to_have_count(len(RHYMES))
                expect(page.locator(f'.rhyme-row.changed[href="#rhymes/{rhyme["id"]}"]')).to_be_visible()
            expect(page.locator("#gu-main input[type=range]")).to_have_count(0)          # the text size is under স্লেট now
            ready(page, base + "settings.html#slate")
            titles = page.locator("#gu-main .panel h2").all_inner_texts()
            assert titles.index(tx("settings-slate.chhorar_lekhar_map")) == titles.index(tx("settings-slate.karder_lekha")) + 1, f"স্লেট: ছড়ার লেখার মাপ right after the card sizes: {titles}"
            verse_size = page.locator("#gu-main .panel", has=page.locator("h2", has_text=tx("settings-slate.chhorar_lekhar_map"))).locator("input[type=range]")
            expect(page.locator(".preview-verse .mini-verse")).to_be_visible()
            verse_size.fill("130"); verse_size.dispatch_event("change")
            expect(page.locator("#toast")).to_contain_text(tx("settings-slate.map_rakha_holo"))
            ready(page, base)
            go(page, "rhymes", v["id"])
            expect(page.locator(".card-picture .pic-photo")).to_be_visible()
            picture_whole("the family's own picture")
            assert abs(page.evaluate(WHOLE)["ratio"] - 4 / 3) < 0.02, "the family's picture keeps its own shape"
            size = page.evaluate("parseFloat(getComputedStyle(document.querySelector('.verse-text')).fontSize)")
            ready(page, base + "settings.html#slate")
            verse_size.fill("100"); verse_size.dispatch_event("change")
            expect(page.locator("#toast")).to_contain_text(tx("settings-slate.map_rakha_holo"))
            ready(page, base)
            go(page, "rhymes", v["id"])
            smaller = page.evaluate("parseFloat(getComputedStyle(document.querySelector('.verse-text')).fontSize)")
            assert size > smaller * 1.2, f"the text size setting makes the verse bigger ({size} vs {smaller})"
        check("settings → ছড়া: a verse's own picture (kept whole) and voice; the text cannot be changed; the text size, under স্লেট right after the card sizes", rhyme_settings)

        def own_rhymes():
            # A small rhyme of the family's own: two cards, sample text, no picture (the default one) and the fake
            # microphone's tone as the voice; a folk rhyme, so its writer is the suggested লোকছড়া. Then the menu,
            # the order (the app's rhymes too), a change, and the delete.
            sample = {"title": "আমার প্রথম ছড়া", "author": tx("settings-rhymes.lokchhora"), "cards": [["আয় রে আয় টিয়ে", "নায়ে ভরা দিয়ে"], ["না নিয়ে গেল বোয়াল মাছে"]]}
            stored = lambda: page.evaluate("""async () => { const { Store } = await import('./js/store.js'); const s = await new Store().open();
                return (await s.getAllCardRecords()).filter((r) => /^u\\d{2,3}$/.test(r.id)).map((r) => ({ id: r.id, title: r.title, author: r.author,
                  verses: r.verses.map((v) => ({ lines: v.lines, voice: v.audioBlob?.type, size: v.audioBlob?.size || 0, image: !!v.imageBlob })) })); }""")  # noqa: E731
            def close_menu():
                page.keyboard.press("Escape")
                expect(page.locator("dialog.menu")).to_be_hidden()
                page.wait_for_timeout(600)                                            # the menu's step back in the history settles first

            assert stored() == [], "no rhymes of the family's own yet"
            ready(page, base + "settings.html#rhymes")
            expect(page.locator(".rhyme-row")).to_have_count(len(RHYMES))
            page.get_by_role("link", name=tx("settings-rhymes.notun_chhora_banai")).click()
            editor = page.locator(".rhyme-editor")
            expect(editor.locator(".rhyme-card")).to_have_count(1)
            expect(editor.locator(".rhyme-card").first.get_by_role("button", name=tx("settings-rhymes.kardti_muchhi"))).to_be_disabled()   # a rhyme keeps one card at least
            save = page.get_by_role("button", name=tx("settings-rhymes.chhorati_rakhi"))
            save.click()                                                              # nothing is kept without a name, a writer, lines and a voice
            expect(page.locator(".form-errors li")).to_have_count(4)
            for text in (tx("settings-rhymes.nam_likhun"), tx("settings-rhymes.lekhok_likhun", lokchhora=sample["author"]),
                         tx("settings-rhymes.choron_likhun", numeral="১"), tx("settings-rhymes.konth_din", numeral="১")):
                expect(page.locator(".form-errors")).to_contain_text(text)
            expect(page.get_by_label(tx("settings-rhymes.chhorar_nam"))).to_be_focused()
            assert stored() == [], "nothing is stored before the rhyme is complete"
            page.get_by_label(tx("settings-rhymes.chhorar_nam")).fill(sample["title"])
            writer = page.get_by_label(tx("settings-rhymes.lekhok"))
            expect(writer).to_have_attribute("aria-invalid", "true")
            page.locator(".suggest-row").get_by_role("button", name=sample["author"]).click()     # the suggestion for an unknown writer
            expect(writer).to_have_value(sample["author"])
            expect(writer).not_to_have_attribute("aria-invalid", "true")

            def record(card):                                # the fake microphone's tone: it beeps about once a second, and a
                card.get_by_role("button", name=tx("settings.rekord")).click()          # recording is cut to its sound, so 2.5 s
                expect(card.locator(".rec-live")).to_be_visible()                      # keeps more than 1.5 s
                page.wait_for_timeout(2500)
                card.get_by_role("button", name=tx("settings.thamai")).click()
                expect(page.locator("#toast")).to_contain_text(tx("settings.rekording_rakha_holo"), timeout=10000)
                expect(card.locator(".audio-row.is-own")).to_be_visible()

            first = editor.locator(".rhyme-card").nth(0)
            first.locator("textarea").fill("\n".join(sample["cards"][0]))
            expect(first.locator(".mini-verse-text")).to_contain_text(sample["cards"][0][1])          # the preview follows the text
            expect(first.locator(".mini-verse-head")).to_contain_text(sample["title"])
            record(first)
            page.get_by_role("button", name=tx("settings-rhymes.notun_kard_jog_kori")).click()
            second = editor.locator(".rhyme-card").nth(1)
            expect(second.locator("textarea")).to_be_focused()
            second.locator("textarea").fill("\n".join(sample["cards"][1]))
            save.click()                                                              # the second card has no voice yet
            expect(page.locator(".form-errors li")).to_have_count(1)
            expect(second.locator(".voice-slot.invalid")).to_be_visible()
            record(second)
            expect(second.locator(".voice-slot.invalid")).to_have_count(0)
            expect(second.locator(".mini-verse-picture img")).to_have_attribute("src", "assets/rhymes/own-rhyme.webp")   # no picture: the default one
            shot(page, "14c-settings-own-rhyme-phone", full=True)
            save.click()
            expect(page.locator("#toast")).to_contain_text(tx("settings-rhymes.chhorati_rakha_holo"))
            expect(page).to_have_url(re.compile(r"#rhymes$"))
            expect(page.locator(".rhyme-row")).to_have_count(len(RHYMES) + 1)
            row = page.locator(".rhyme-row.own-rhyme")
            expect(row).to_have_class(re.compile(r"\bjust-saved\b"))
            rid = row.get_attribute("data-rhyme")
            rec = stored()
            assert [r["id"] for r in rec] == [rid] and rec[0]["title"] == sample["title"] and rec[0]["author"] == sample["author"], rec
            assert [v["lines"] for v in rec[0]["verses"]] == sample["cards"], rec
            assert all(v["voice"] == "audio/wav" and v["size"] > 8000 and not v["image"] for v in rec[0]["verses"]), f"two WAV voices, no pictures: {rec}"

            # the child's ছড়া menu: the same menu, the new rhyme after the app's, with the default picture; it plays the recording
            ready(page, base)
            page.locator(".menu-trigger").click()
            tab(page, "rhymes")
            covers = page.locator(".menu-body .key-rhyme")
            expect(covers).to_have_count(len(RHYMES) + 1)
            assert covers.evaluate_all("els => els.map((e) => e.dataset.rhyme)") == [r["id"] for r in RHYMES] + [rid]
            cover = page.locator(f'.menu-body .key-rhyme[data-rhyme="{rid}"]')
            expect(cover.locator("img")).to_have_attribute("src", "assets/rhymes/own-rhyme.thumb.webp")
            cover.click()
            expect(page.locator(".verse-title")).to_have_text(sample["title"])
            expect(page.locator(".verse-author")).to_have_text(sample["author"])
            expect(page.locator(".verse-count")).to_have_text("১ / ২")
            for line in sample["cards"][0]:
                expect(page.locator(".verse-lines")).to_contain_text(line)
            expect(page.locator(".card-picture img")).to_have_attribute("src", re.compile(r"assets/rhymes/own-rhyme\.webp$"))
            picture_loaded(page)
            expect(page.locator(".verse-text.speaking")).to_have_count(0, timeout=8000)   # the reading on opening is over
            page.evaluate("""() => { const start = AudioBufferSourceNode.prototype.start; window.__played = [];
                AudioBufferSourceNode.prototype.start = function (...args) { window.__played.push(this.buffer ? this.buffer.duration : 0); return start.apply(this, args); }; }""")
            page.wait_for_timeout(300)
            page.locator(".verse-say").click()                                          # again, from the speaker button
            expect(page.locator(".verse-text.speaking")).to_be_visible()               # the lines light up while the voice plays …
            page.wait_for_timeout(700)
            expect(page.locator(".verse-text.speaking")).to_be_visible()               # … for as long as the recording (not a quick fallback)
            played = page.evaluate("window.__played")
            assert len(played) == 1 and played[0] > 1, f"the family's recording plays (this browser cannot play the app's own .m4a voices): {played}"
            expect(page.locator(".verse-text.speaking")).to_have_count(0, timeout=8000)
            page.wait_for_timeout(300)
            page.locator(".edge-next").click()
            expect(page.locator(".verse-count")).to_have_text("২ / ২")
            expect(page.locator(".verse-lines")).to_contain_text(sample["cards"][1][0])
            shot(page, "14d-own-rhyme-on-the-slate-phone")

            # the order: the family's rhyme to the top, an app rhyme down by one; the menu follows; then the app's order again
            ready(page, base + "settings.html#rhymes")
            page.get_by_role("link", name=tx("settings-rhymes.chhorar_krom_bodlai")).click()
            expect(page.locator(".order-row")).to_have_count(len(RHYMES) + 1)
            up = lambda r: page.locator(f'.order-row[data-rhyme="{r}"] [data-focus="up-{r}"]')        # noqa: E731
            for n in range(len(RHYMES), 0, -1):
                up(rid).click()
                expect(page.locator(".order-row").nth(n - 1)).to_have_attribute("data-rhyme", rid)
            expect(up(rid)).to_be_disabled()
            expect(page.locator(f'.order-row[data-rhyme="{rid}"] [data-focus="down-{rid}"]')).to_be_focused()   # at the top: the keyboard stays on the row
            one = RHYMES[0]["id"]
            page.locator(f'.order-row[data-rhyme="{one}"]').get_by_role("button", name=tx("settings-rhymes.niche_sorai", title=RHYMES[0]["title"])).click()
            want = [rid, RHYMES[1]["id"], one] + [r["id"] for r in RHYMES[2:]]
            expect(page.locator(".order-row").nth(2)).to_have_attribute("data-rhyme", one)
            assert page.locator(".order-row").evaluate_all("els => els.map((e) => e.dataset.rhyme)") == want
            shot(page, "14e-settings-rhyme-order-phone")
            ready(page, base)
            page.locator(".menu-trigger").click()
            tab(page, "rhymes")
            expect(page.locator(".menu-body .key-rhyme").first).to_have_attribute("data-rhyme", rid)
            assert page.locator(".menu-body .key-rhyme").evaluate_all("els => els.map((e) => e.dataset.rhyme)") == want, "the menu shows the rhymes in the family's order"
            close_menu()
            ready(page, base + "settings.html#rhymes/order")
            page.get_by_role("button", name=tx("settings-rhymes.oyaper_krome_phiri")).click()
            expect(page.locator("#toast")).to_contain_text(tx("settings-rhymes.oyaper_krom_phirechhe"))
            assert page.locator(".order-row").evaluate_all("els => els.map((e) => e.dataset.rhyme)") == [r["id"] for r in RHYMES] + [rid]

            # a change: the two cards swapped. Kept only with "ছড়াটি রাখি"; leaving first keeps the draft, and the list says so
            ready(page, base + f"settings.html#rhymes/{rid}")
            expect(editor.locator(".rhyme-card")).to_have_count(2)
            expect(editor.locator("textarea").first).to_have_value("\n".join(sample["cards"][0]))
            expect(page.get_by_label(tx("settings-rhymes.chhorar_nam"))).to_have_value(sample["title"])
            expect(page.get_by_label(tx("settings-rhymes.lekhok"))).to_have_value(sample["author"])
            editor.locator(".rhyme-card").nth(1).get_by_role("button", name=tx("settings-rhymes.kard_opore_sorai", numeral="২")).click()
            expect(editor.locator("textarea").first).to_have_value("\n".join(sample["cards"][1]))
            page.locator('.editor-head a[href="#rhymes"]').click()
            expect(page.locator(".draft-note")).to_contain_text(tx_part("settings-rhymes.chhorar_bodol_ekhono_rakha"))
            assert [v["lines"] for v in stored()[0]["verses"]] == sample["cards"], "not kept yet"
            page.get_by_role("link", name=tx("settings-rhymes.abar_khuli")).click()
            expect(editor.locator("textarea").first).to_have_value("\n".join(sample["cards"][1]))
            page.get_by_role("button", name=tx("settings-rhymes.chhorati_rakhi")).click()
            expect(page.locator("#toast")).to_contain_text(tx("settings-rhymes.chhorar_bodol_rakha_holo"))
            assert [v["lines"] for v in stored()[0]["verses"]] == sample["cards"][::-1]
            expect(page.locator(".draft-note")).to_have_count(0)

            # the app's rhymes can never be deleted: their pages have no delete, only the note that says so
            for r in RHYMES:
                ready(page, base + f"settings.html#rhymes/{r['id']}")
                expect(page.locator(".note-stock")).to_be_visible()
                assert page.locator("#gu-main .btn-danger").count() == 0, f"{r['id']}: nothing deletes an app rhyme"

            # deleting the family's rhyme: a clear warning; delete works only once "I understand" is ticked; "keep it" has the keyboard
            ready(page, base + f"settings.html#rhymes/{rid}")
            page.get_by_role("button", name=tx("settings-rhymes.chhorati_muchhe_pheli")).click()
            dialog = page.locator("dialog#dialog")
            expect(dialog).to_contain_text(tx("settings-rhymes.sabdhan_chirotore_muchhe", count="২"))
            remove = dialog.get_by_role("button", name=tx("settings-rhymes.hyan_muchhe_pheli"))
            expect(remove).to_be_disabled()
            expect(dialog.get_by_role("button", name=tx("settings-rhymes.na_rekhe_dii"))).to_be_focused()
            shot(page, "14f-settings-delete-own-rhyme-phone")
            page.keyboard.press("Enter")                                              # a careless Enter keeps it
            expect(dialog).to_be_hidden()
            assert len(stored()) == 1
            page.get_by_role("button", name=tx("settings-rhymes.chhorati_muchhe_pheli")).click()
            dialog.get_by_label(tx("settings-rhymes.ami_bujhechhi")).check()
            expect(remove).to_be_enabled()
            remove.click()
            expect(page.locator("#toast")).to_contain_text(tx("settings-rhymes.muchhe_phela_holo", title=sample["title"]))
            expect(page.locator(".rhyme-row")).to_have_count(len(RHYMES))
            assert stored() == []
            ready(page, base)
            page.locator(".menu-trigger").click()
            tab(page, "rhymes")
            expect(page.locator(".menu-body .key-rhyme")).to_have_count(len(RHYMES))
            close_menu()
        check("settings → ছড়া: the family's own rhyme (two cards, sample text, default picture, the microphone's tone, the writer লোকছড়া as suggested): kept only when complete; in the menu; the order of all rhymes; changed; deleted only after a clear warning; the app's rhymes never", own_rhymes)

        def other_cards_and_connectors():
            ready(page, base)
            go(page, "consonants", "c01")
            expect(page.locator(".card-word-text")).to_have_text(first_word("c01"))
            expect(page.locator(".card-more")).to_be_visible()
            page.wait_for_timeout(350)                                        # past the double-tap guard
            page.locator(".card-more").click()
            expect(page.locator(".card-word-text")).to_have_text(words("c01")[1])
            page.wait_for_timeout(350)
            page.locator(".card-more").click()
            expect(page.locator(".card-word-text")).to_have_text(first_word("c01"))
            fetched = []
            listen = lambda r: fetched.append(r.url.split("/assets/audio/")[-1]) if "/assets/audio/" in r.url else None  # noqa: E731
            page.on("request", listen)
            conjunct = next(w for w in LETTERS["c10"]["words"] if "্" in w["word"] and w.get("spelling"))   # a ঞ card with a যুক্তবর্ণ and a saved spelling (ইঞ্জিন)
            go(page, "consonants", "c10")
            show_word(page, conjunct["word"])
            page.wait_for_timeout(500)
            fetched.clear()
            page.locator(".spell-btn").click()
            page.wait_for_timeout(1800)
            assert "signs/jukto.m4a" in fetched and clip(conjunct["spelling"]) not in fetched, f"with connectors, from parts: {fetched}"
            ready(page, base + "settings.html#voices"); open_voice_sections(page)
            expect(page.locator("label.toggle-field", has_text=tx("settings-voices.konth_chhara_shobde_dibhaiser"))).to_have_count(1)   # the device voice lives under কণ্ঠ
            page.locator("label.toggle-field", has_text=tx("settings-voices.banane_songjog_byobohar_kori")).click()   # connectors off
            expect(page.locator("#toast")).to_contain_text(tx("settings-voices.rakha_holo"))
            page.wait_for_timeout(600)                                        # let the save finish before leaving the page
            ready(page, base)
            go(page, "consonants", "c10")
            show_word(page, conjunct["word"])                                 # the same card: it has a saved spelling clip
            page.wait_for_timeout(500)
            fetched.clear()
            page.locator(".spell-btn").click()
            page.wait_for_timeout(1500)
            assert clip(conjunct["spelling"]) in fetched and "signs/jukto.m4a" not in fetched, f"without connectors, the saved clip: {fetched}"
            ready(page, base + "settings.html#slate")
            page.locator("label.toggle-field", has_text=tx("settings-slate.mul_patay_ekoi_borner")).click()          # other words off
            expect(page.locator("#toast")).to_contain_text(tx("settings-slate.rakha_holo"))
            page.wait_for_timeout(600)                                        # let the save finish before leaving the page
            ready(page, base)
            go(page, "consonants", "c01")
            expect(page.locator(".card-more")).to_be_hidden()
            page.remove_listener("request", listen)
            ready(page, base + "settings.html#voices"); open_voice_sections(page)
            page.locator("label.toggle-field", has_text=tx("settings-voices.banane_songjog_byobohar_kori")).click()
            expect(page.locator("#toast")).to_contain_text(tx("settings-voices.rakha_holo"))
            page.wait_for_timeout(600)                                        # let the save finish before leaving the page
            ready(page, base + "settings.html#slate")
            page.locator("label.toggle-field", has_text=tx("settings-slate.mul_patay_ekoi_borner")).click()
            expect(page.locator("#toast")).to_contain_text(tx("settings-slate.rakha_holo"))
            page.wait_for_timeout(600)                                        # let the save finish before leaving the page
        check("main screen: a letter's other cards; spelling connectors on and off", other_cards_and_connectors)

        def advanced_menu_and_number_pictures():
            ready(page, base)
            plain = [n for n in NUMBERS.values() if not n.get("image")]       # without a picture, a number shows its counting drawing
            shown = plain[0] if plain else NUMBERS["n040"]                      # all have pictures: ৪০'s picture
            go(page, "numbers1" if shown["part"] == 1 else "numbers2", shown["id"])
            page.wait_for_timeout(400)
            fit = page.evaluate("""() => { const pic = document.querySelector('.card-picture').getBoundingClientRect();
                const art = document.querySelector('.card-picture svg, .card-picture img').getBoundingClientRect();
                return art.top >= pic.top - 1 && art.bottom <= pic.bottom + 1 && art.left >= pic.left - 1 && art.right <= pic.right + 1; }""")
            assert fit, f"the picture for {shown['numeral']} must fit inside its box"
            fetched = []
            listen = lambda r: fetched.append(r.url.split("/assets/audio/")[-1]) if "/assets/audio/" in r.url else None  # noqa: E731
            page.on("request", listen)
            page.locator(".menu-trigger").click()
            expect(page.locator("dialog.menu")).to_be_visible()
            for section, count in (("kar", 10), ("phola", 9), ("punct", 15)):
                tab(page, section)
                expect(page.locator(".menu-body .key-part")).to_have_count(count)
            tab(page, "kar")
            expect(page.locator(".menu-body .key-part svg.part-svg")).to_have_count(10)
            expect(page.locator(".menu-body .key-part .part-example")).to_have_count(sum(1 for p in SPELLING["parts"] if p["group"] == "kar"))     # an example word under every কার
            expect(page.locator('.menu-body .key-part[data-part="ii"] .part-example b')).to_have_text(hit_part(page, "ii"))
            tab(page, "phola")
            expect(page.locator(".menu-body .key-part svg.part-svg")).to_have_count(9)
            assert "◌" not in page.locator(".menu-body").inner_text() + page.locator(".menu-tabs").inner_text(), "no dotted circles in the menu"
            tab(page, "kar")
            page.locator('.menu-body .key-part[data-part="aa"]').click()
            page.wait_for_timeout(700)
            expect(page.locator("dialog.menu")).to_be_visible()             # a tap only plays the sound
            assert "signs/aa.m4a" in fetched, fetched
            tab(page, "jukto")
            expect(page.locator(".menu-body .key-conjunct")).to_have_count(57)
            expect(page.locator(".menu-body .key-conjunct .part-example")).to_have_count(57)
            expect(page.locator('.menu-body .key-conjunct[data-conjunct="ক্ত"] .part-example')).to_have_text(next(c["example"] for c in SPELLING["conjuncts"] if c["text"] == tx("card-and-menu.kt")))
            fetched.clear()
            page.locator('.menu-body .key-conjunct[data-conjunct="ক্ত"]').click()
            page.wait_for_timeout(1800)
            expect(page.locator("dialog.menu")).to_be_visible()
            assert "letters/c01.m4a" in fetched and "signs/jukto.m4a" in fetched, f"ক্ত is spelled ক, ত, যুক্ত: {fetched}"
            page.remove_listener("request", listen)
            page.keyboard.press("Escape")
            expect(page.locator("dialog.menu")).to_be_hidden()
        check("menu: কার, ফলা, যুক্তবর্ণ and বিরামচিহ্ন play without leaving, with example words; ৪০'s picture fits", advanced_menu_and_number_pictures)

        def games_setting_and_voices():
            ready(page, base + "settings.html#voices"); open_voice_sections(page)
            parts = len(json.loads((Path(__file__).resolve().parents[2] / "data/spelling.json").read_text(encoding="utf-8"))["parts"])
            ui = json.loads((Path(__file__).resolve().parents[2] / "data/ui.json").read_text(encoding="utf-8"))
            rows = 1 + 4 + len(ui["praise"]) + len(ui["right"]) + len(ui["wrong"]) + parts   # name, 4 prompts (listen, picture, counting, again), the three lists, every spelling part
            expect(page.locator(".audio-row")).to_have_count(rows)
            for title in [g["title"] for g in SPELLING["groups"]]:
                expect(page.locator(".sign-group-title", has_text=title)).to_be_visible()
            assert "◌" not in page.locator("main").inner_text(), "no dotted circles in the settings"
            expect(page.locator(".hint-glyph svg.part-svg")).to_have_count(19)
            ready(page, base + "settings.html#games")
            page.locator("label.toggle-field", has_text=tx("settings-games.khelay_ony_kardoguloo")).click()
            expect(page.locator("#toast")).to_contain_text(tx("settings-games.rakha_holo"))
            page.locator('label.seg:has(input[name="roundLength"][value="5"])').click()
            expect(page.locator("#toast")).to_contain_text(tx("settings-games.rakha_holo"))
            # how often each game was played: at the bottom of খেলা (counted on this device only), no longer under ব্যাকআপ
            last = page.locator("#gu-main .panel").last
            expect(last.locator("h2")).to_have_text(tx("settings-games.kotobar_khela_holo"))
            expect(last.locator("table.tally tbody tr")).to_have_count(5)
            ready(page, base + "settings.html#backup")
            expect(page.locator("table.tally")).to_have_count(0)
        check("settings: voice rows for prompts, praise and every spelling part; test settings save; the play counts at the bottom of খেলা", games_setting_and_voices)

        def spelling_uses_recorded_signs():
            ready(page, base + "settings.html#voices"); open_voice_sections(page)
            row = page.locator(".audio-row", has=page.locator(".audio-label", has_text=part("aa")["label"])).first
            row.locator('input[type=file][accept="audio/*"]').set_input_files(str(voice))
            expect(page.locator("#toast")).to_contain_text(tx("settings.odio_rakha_holo"))
            fetched = []
            ready(page, base)
            page.on("request", lambda r: fetched.append(r.url.split("/assets/audio/")[-1]) if "/assets/audio/" in r.url else None)
            go(page, "consonants", "c01")
            page.wait_for_timeout(600)
            fetched.clear()
            page.locator(".spell-btn").click()
            page.wait_for_timeout(1500)
            assert clip(LETTERS["c01"]["words"][0]["spelling"]) not in fetched, f"the ready-made spelling must not play: {fetched}"
            later = [f"letters/{LETTER_ID[ch]}.m4a" for ch in first_word("c01")[1:] if ch in LETTER_ID and LETTER_ID[ch].startswith("c")]
            assert later and all(x in fetched for x in later), f"its letters must be spoken from their own clips: {later} in {fetched}"
        check("spelling: a recorded আ-কার is used in কলা", spelling_uses_recorded_signs)

        def feedback_and_pink():
            rights = [x["text"] for x in json.loads((Path(__file__).resolve().parents[2] / "data/ui.json").read_text(encoding="utf-8"))["right"]]
            start_game(page, "letter-vowel", "easy")
            fits = page.evaluate("() => { const q = document.querySelector('#quiz-root .quiz-play'); return q.scrollHeight <= q.clientHeight + 1; }")
            assert fits, "the game screen must fit without scrolling"
            target = page.locator("#quiz-root .quiz[data-target]").get_attribute("data-target")
            wrong = page.locator(f'#quiz-root .answers [data-id]:not([data-id="{target}"])').first
            wrong.click()
            expect(wrong).to_have_class(re.compile("wrong"))
            first_phrase = page.locator("#quiz-root .quiz-feedback").inner_text()
            wrong.click()                                                   # the same pink tile again: a new phrase
            page.wait_for_timeout(300)
            expect(wrong).to_have_class(re.compile("wrong"))
            assert page.locator("#quiz-root .quiz-feedback").inner_text() != first_phrase, "pressing a pink tile again says a different phrase"
            hint = page.locator("#quiz-root .quiz-hint .pic")
            expect(hint).to_be_visible()                                    # the answer's picture, as a hint
            size = hint.evaluate("(el) => el.offsetWidth")                  # its size, not its pop-in animation
            assert size >= 150, f"the hint picture must be big enough to notice, got {size} px"
            page.wait_for_timeout(1600)
            expect(wrong).to_have_class(re.compile("wrong"))                 # pink stays (the default)
            page.locator(f'#quiz-root .answers [data-id="{target}"]').click()
            expect(page.locator(f'#quiz-root .answers [data-id="{target}"]')).to_have_class(re.compile("correct"))
            text = page.locator("#quiz-root .quiz-feedback").inner_text()
            assert text in rights, f"a right answer says one of the right words, got {text!r}"
            page.keyboard.press("Escape")
            def two_misses():
                start_game(page, "mixed-mixed")
                target = page.locator("#quiz-root .quiz[data-target]").get_attribute("data-target")
                wrongs = page.locator(f'#quiz-root .answers [data-id]:not([data-id="{target}"])')
                assert wrongs.count() >= 2, "the mixed game needs at least three tiles"
                for k in range(wrongs.count()):                         # every wrong tile, one after another
                    wrongs.nth(k).click()
                    page.wait_for_timeout(250)
                return page.locator(f'#quiz-root .answers [data-id="{target}"]')
            expect(two_misses()).to_have_class(re.compile("glow"))            # the default: the right tile glows
            page.keyboard.press("Escape")
            ready(page, base + "settings.html#games")
            page.locator("label.toggle-field", has_text=tx("settings-games.dubar_bhul_hole_thik")).click()
            expect(page.locator("#toast")).to_contain_text(tx("settings-games.rakha_holo"))
            page.wait_for_timeout(500)
            page.locator("label.toggle-field", has_text=tx("settings-games.bhul_hole_chhobi_diye")).click()
            page.wait_for_timeout(500)
            ready(page, base)
            right_tile = two_misses()
            page.wait_for_timeout(600)
            expect(right_tile).not_to_have_class(re.compile("glow"))          # switched off: never, however many misses
            assert page.locator("#quiz-root .quiz-hint .pic").count() == 0, "switched off: no hint picture"
            page.keyboard.press("Escape")
            ready(page, base + "settings.html#games")
            page.locator("label.toggle-field", has_text=tx("settings-games.dubar_bhul_hole_thik")).click()
            expect(page.locator("#toast")).to_contain_text(tx("settings-games.rakha_holo"))
            page.wait_for_timeout(500)
            page.locator("label.toggle-field", has_text=tx("settings-games.bhul_hole_chhobi_diye")).click()
            page.wait_for_timeout(500)
            ready(page, base + "settings.html#games")
            page.locator("label.toggle-field", has_text=tx("settings-games.bhul_tail_golapi_thake")).click()
            expect(page.locator("#toast")).to_contain_text(tx("settings-games.rakha_holo"))
            page.wait_for_timeout(500)
            ready(page, base)
            start_game(page, "letter-vowel", "easy")
            target = page.locator("#quiz-root .quiz[data-target]").get_attribute("data-target")
            wrong = page.locator(f'#quiz-root .answers [data-id]:not([data-id="{target}"])').first
            wrong.click()
            expect(wrong).to_have_class(re.compile("wrong"))
            page.wait_for_timeout(1600)
            expect(wrong).not_to_have_class(re.compile("wrong"))             # switched off: back to normal
            page.keyboard.press("Escape")
            ready(page, base + "settings.html#games")
            page.locator("label.toggle-field", has_text=tx("settings-games.bhul_tail_golapi_thake")).click()
            expect(page.locator("#toast")).to_contain_text(tx("settings-games.rakha_holo"))
            page.wait_for_timeout(500)
        check("games: green with a right word, pink with a wrong phrase; pink stays, a big hint picture, and the right tile glows after two misses, each unless switched off; nothing to scroll", feedback_and_pink)

        def webkit_recording():
            # iPhone, iPad, Safari and DuckDuckGo (WebKit): a page whose audio session is "playback"
            # cannot record. This stand-in behaves the same way, inside Chrome.
            c = browser.new_context(**PHONE, permissions=["microphone"]); pg = c.new_page(); watches.append(Watch(pg, "webkit-recording"))
            pg.add_init_script("""(() => {
                const session = { type: 'auto' };
                Object.defineProperty(navigator, 'audioSession', { value: session, configurable: true });
                const real = navigator.mediaDevices.getUserMedia.bind(navigator.mediaDevices);
                navigator.mediaDevices.getUserMedia = (c) => session.type === 'playback'
                    ? Promise.reject(new DOMException('Failed to start audio capture', 'NotReadableError'))
                    : real(c);
            })();""")
            ready(pg, base + "settings.html#identity")
            row = pg.locator(".audio-row").first
            row.get_by_role("button", name=tx("settings.shuni")).click()                    # a sound first: the session becomes "playback"
            pg.wait_for_timeout(400)
            assert pg.evaluate("navigator.audioSession.type") == "playback", "playing a sound sets the session to playback"
            row.get_by_role("button", name=tx("settings.rekord")).click()
            expect(row.locator(".rec-live")).to_be_visible()                  # recording started (it failed here before 7.12.6)
            pg.wait_for_timeout(1500)
            row.get_by_role("button", name=tx("settings.thamai")).click()
            expect(pg.locator("#toast")).to_contain_text(tx("settings.rekording_rakha_holo"), timeout=10000)
            assert pg.evaluate("navigator.audioSession.type") == "playback", "after recording, sounds play through the silent switch again"
            c.close()
        check("recording: works when the page's audio session is set for playback (iPhone, iPad, Safari)", webkit_recording)

        def game_sentences():
            ready(page, base + "settings.html#voices"); open_voice_sections(page)
            def reword(where, words, nth=0):
                row = page.locator(".sentence", has=page.locator(".sentence-where", has_text=where)).nth(nth)
                row.locator(".sentence-input").fill(words)
                row.get_by_role("button", name=tx("settings-voices.lekha_rakhi")).click()
                expect(page.locator("#toast")).to_contain_text(tx_part("settings-voices.lekha_rakha_holo_notun"))   # the voice page's own message
                page.wait_for_timeout(150)
            listen, wrong = "খুব মন দিয়ে শোনো, সোনা!", "উঁহু, আরেকবার দেখো তো!"
            reword(tx("app.shonar_khelar_shurute"), listen)
            for i in range(15):                                             # the 15 wrong phrases, all the same here
                reword(tx("settings-voices.bhul_uttore_elomelo_krome"), wrong, nth=i)
            ready(page, base)
            start_game(page, "letter-vowel", "easy")
            expect(page.locator("#quiz-root .quiz-prompt")).to_have_text(listen)
            target = page.locator("#quiz-root .quiz[data-target]").get_attribute("data-target")
            page.locator(f'#quiz-root .answers [data-id]:not([data-id="{target}"])').first.click()
            expect(page.locator("#quiz-root .quiz-feedback")).to_have_text(wrong)
            page.keyboard.press("Escape")
        check("settings: reworded game sentences show in the games", game_sentences)

        def voice_studio():
            ready(page, base + "settings.html#voices/studio")
            page.get_by_role("button", name=tx("settings-studio.shuru_kori")).click()
            first = page.locator(".studio-progress span").first.inner_text()
            page.locator(".studio-rec").click()
            page.wait_for_function("t => document.querySelector('.studio-progress span')?.textContent !== t", arg=first, timeout=25000)
            page.get_by_role("button", name=tx("settings-studio.thami")).click()
        check("voice studio: one tap records, stops by itself, moves on", voice_studio)

        backup_path = TMP / "backup.zip"
        own_rhyme = {}
        def export_backup():
            # a rhyme of the family's own, with its own picture, first in the menu: it travels too
            ready(page, base + "settings.html#rhymes/new")
            page.get_by_label(tx("settings-rhymes.chhorar_nam")).fill("ব্যাকআপের ছড়া")
            page.get_by_label(tx("settings-rhymes.lekhok")).fill("মা")
            card = page.locator(".rhyme-card").first
            card.locator("textarea").fill("এক দুই তিন\nচার পাঁচ ছয়")
            card.locator('input[type=file][accept="audio/*"]').set_input_files(str(voice))
            expect(page.locator("#toast")).to_contain_text(tx("settings.odio_rakha_holo"))
            card.locator('input[type=file][accept="image/*"]:not([capture])').set_input_files(str(png))
            expect(page.locator("#toast")).to_contain_text(tx("settings-rhymes.chhobi_neoya_holo"))
            page.get_by_role("button", name=tx("settings-rhymes.chhorati_rakhi")).click()
            expect(page.locator("#toast")).to_contain_text(tx("settings-rhymes.chhorati_rakha_holo"))
            own_rhyme["id"] = rid = page.locator(".rhyme-row.own-rhyme").get_attribute("data-rhyme")
            page.evaluate("""async (id) => { const { Store } = await import('./js/store.js'); const s = await new Store().open(); await s.saveSettings({ rhymeOrder: [id] }); }""", rid)
            ready(page, base + "settings.html#backup")
            with page.expect_download() as d:
                page.get_by_role("button", name=tx("settings-backup.purn_byakoap_banai")).click()
            d.value.save_as(str(backup_path))
            z = zipfile.ZipFile(backup_path)
            names = z.namelist()
            assert "customization.json" in names, names
            assert any(n.startswith("media/c23-u1-photo.") for n in names) and "media/c23-u1-word.wav" in names, names
            assert "media/clip-app-name.wav" in names, names
            manifest = json.loads(z.read("customization.json"))
            card = next(c for c in manifest["cards"] if c["id"] == "c23")
            assert card["primary"] == "c23-u1" and card["removed"] == ["c23-2"] and card["order"][0] == "c23-u1", card
            own = next(c for c in manifest["cards"] if c["id"] == rid)
            assert own["title"] == "ব্যাকআপের ছড়া" and own["verses"][0]["lines"] == ["এক দুই তিন", "চার পাঁচ ছয়"], own
            assert f"media/{rid}-01-verse.wav" in names and any(n.startswith(f"media/{rid}-01-photo.") for n in names), names
            assert manifest["settings"]["rhymeOrder"] == [rid], manifest["settings"]
            shot(page, "15-settings-backup-phone")
        check("backup: default, order, deleted cards, meanings and the name's voice travel", export_backup)

        def share_refused():
            ready(page, base + "settings.html#backup")
            refuse = """(kind) => { Object.defineProperty(navigator, 'canShare', { value: () => true, configurable: true });
                Object.defineProperty(navigator, 'share', { value: () => Promise.reject(new DOMException('no', kind)), configurable: true }); }"""
            page.evaluate(refuse, "NotAllowedError")                       # like Chrome on a computer: "can share", then refuses
            with page.expect_download():
                page.get_by_role("button", name=tx("settings-backup.purn_byakoap_banai")).click()
            share = page.get_by_role("button", name=tx("settings-backup.sheyar_ba_sebh_kori"))
            with page.expect_download() as again:
                share.click()                                               # refused: the file is saved again
            assert again.value.suggested_filename.endswith(".zip"), again.value.suggested_filename
            expect(page.locator(".inline-status").first).to_have_text(tx("settings-backup.share_hoyni_download"))
            page.evaluate(refuse, "AbortError")                            # the share sheet closed by the person: nothing more
            saved = []
            def on_download(d): saved.append(d)
            page.on("download", on_download)
            share.click(); page.wait_for_timeout(800)
            page.remove_listener("download", on_download)
            assert not saved, "closing the share sheet saves nothing"
        check("backup: when the browser refuses to share, the button saves the file again and says so", share_refused)

        def offline():
            ready(page, base)
            page.evaluate("navigator.serviceWorker.ready.then(() => true)")
            page.wait_for_function("caches.keys().then(k => k.length ? caches.open(k[0]) : null).then(c => c && c.keys()).then(k => k && k.length > 300)", timeout=30000, polling=500)
            ctx.set_offline(True)
            page.reload(); page.wait_for_selector('html[data-ready="true"]', timeout=15000)
            expect(page.locator(".card-picture")).to_be_visible()
            ctx.set_offline(False)
        check("offline: works with the network off after the first visit", offline)
        ctx.close()

        def restore_new_device():
            c2 = browser.new_context(**PHONE); pg = c2.new_page(); watches.append(Watch(pg, "restore"))
            ready(pg, base + "settings.html#backup")
            pg.locator('#gu-main input[type=file][accept=".zip,application/zip"]').set_input_files(str(backup_path))
            pg.get_by_role("button", name=tx("settings-backup.sob_bodole_dii")).click()
            expect(pg.locator("#toast")).to_contain_text(tx_part("settings-backup.ti_kard_ar_ti"), timeout=10000)
            ready(pg, base); dismiss_welcome(pg)
            expect(pg.locator(".topbar .brand-title")).to_have_text("আমাদের বর্ণমালা")
            go(pg, "consonants", "c23")
            expect(pg.locator(".card-word-text")).to_have_text("বাবা")
            rid = own_rhyme["id"]                                                     # the family's own rhyme: back, first in the menu, its picture whole
            pg.locator(".menu-trigger").click()
            tab(pg, "rhymes")
            expect(pg.locator(".menu-body .key-rhyme").first).to_have_attribute("data-rhyme", rid)
            pg.locator(f'.menu-body .key-rhyme[data-rhyme="{rid}"]').click()
            expect(pg.locator(".verse-title")).to_have_text("ব্যাকআপের ছড়া")
            expect(pg.locator(".card-picture .pic-photo")).to_be_visible()
            size = pg.evaluate("""async (id) => { const { Store } = await import('./js/store.js'); const s = await new Store().open(); const r = await s.getCardRecord(id);
                const bmp = await createImageBitmap(r.verses[0].imageBlob); return [bmp.width, bmp.height, r.verses[0].audioBlob?.type]; }""", rid)
            assert size == [480, 360, "audio/wav"], f"the rhyme's picture comes back whole (not cut square), with its voice: {size}"
            c2.close()
        check("backup: restore on a fresh browser brings the cards back as they were (the family's own rhyme too, in its place)", restore_new_device)

        def merge_keeps_both():
            # another device, where ব got its own card বেলুন (c23-u1 there too). The backup has ব's own card বাবা as c23-u1,
            # its default, and a deleted app card. মিশিয়ে নিই keeps both own cards; this device's newer ব keeps the rest.
            c5 = browser.new_context(**PHONE); pg = c5.new_page(); watches.append(Watch(pg, "merge"))
            ready(pg, base + "settings.html#cards/c23"); pg.wait_for_selector(".word-list")
            add = pg.locator(".add-card")
            add.locator(f'input[aria-label="{tx("settings-cards.notun_karder_lekha")}"]').fill("বেলুন")
            add.get_by_role("button", name=tx("settings-cards.kard_jog_kori")).click()
            word = lambda w: pg.locator(".word-item .word-text").filter(has_text=re.compile(f"^{w}$"))          # noqa: E731
            expect(word("বেলুন")).to_have_count(1)
            pg.wait_for_timeout(50)                                                   # this device's change is newer than the backup
            ready(pg, base + "settings.html#backup")
            pg.locator('#gu-main input[type=file][accept=".zip,application/zip"]').set_input_files(str(backup_path))
            expect(pg.locator("dialog#dialog")).to_contain_text(tx_part("settings-backup.sob_bodole_dii_ei"))
            pg.get_by_role("button", name=tx("settings-backup.mishiye_nii")).click()
            expect(pg.locator("#toast")).to_contain_text(tx_part("settings-backup.ti_kard_ar_ti"), timeout=10000)
            ready(pg, base + "settings.html#cards/c23"); pg.wait_for_selector(".word-list")
            expect(word("বেলুন")).to_have_count(1)
            expect(word("বাবা")).to_have_count(1)
            rec = pg.evaluate("""async () => { const { Store } = await import('./js/store.js'); const s = await new Store().open(); const r = await s.getCardRecord('c23');
                return { own: r.customWords.map((w) => [w.id, w.word, !!w.audioBlob]), primary: r.primary || null, removed: r.removed || [] }; }""")
            assert rec["own"] == [["c23-u1", "বেলুন", False], ["c23-u2", "বাবা", True]], f"both own cards, the other device's with its voice, under the next free id: {rec}"
            assert rec["primary"] is None and rec["removed"] == [], f"this device's newer ব keeps its own default and its app cards: {rec}"
            expect(pg.locator(".word-item.is-default .word-text")).to_have_text(first_word("c23"))
            c5.close()
        check("backup: মিশিয়ে নিই keeps both devices' own cards of a letter (a clashing id gets the next free one); the newer letter keeps the rest", merge_keeps_both)

        def restore_v6_from_first_launch():
            v6 = stored_zip(TMP / "v6.zip", {
                "customization.json": json.dumps({"format": "amar-borno-mala-backup", "version": 6, "settings": {"displaySize": "large"},
                    "branding": {"title": "পুরনো নাম", "titleFontSize": 28}, "uiAudio": {"well-done": {"file": "media/ui-well-done.wav", "type": "audio/wav"}},
                    "cards": [{"id": "c25", "updated": 1, "word": "মামণি", "wordAudioBlob": {"file": "media/c25-wordAudioBlob.wav", "type": "audio/wav"}}]}),
                "media/ui-well-done.wav": wav_bytes(), "media/c25-wordAudioBlob.wav": wav_bytes(),
            })
            c3 = browser.new_context(**PHONE); pg = c3.new_page(); watches.append(Watch(pg, "v6"))
            ready(pg, base)
            pg.locator('[data-action="restore-file"]').set_input_files(str(v6))
            pg.wait_for_url(IN_APP, timeout=10000)
            pg.wait_for_selector('html[data-ready="true"]')
            expect(pg.locator(".topbar .brand-title")).to_have_text("পুরনো নাম")
            go(pg, "consonants", "c25")
            expect(pg.locator(".card-word-text")).to_have_text("মামণি")
            c3.close()
        check("backup: a v6 backup restores from the first-launch screen", restore_v6_from_first_launch)

        def hostile_backup():
            evil = stored_zip(TMP / "evil.zip", {
                "customization.json": json.dumps({"format": "amar-borno-mala-backup", "version": 7, "settings": {"roundLength": 1000000000},
                    "branding": {"title": "<img src=x onerror=window.__pwned=1>", "image": {"file": "media/x.png"}},
                    "cards": [{"id": "c01", "customWords": [{"id": "c01-u1", "word": "<img src=x onerror=window.__pwned=1>"}],
                               "words": {"c01-1": {"word": "<b>x</b>", "meaning": "<script>"}}},
                              {"id": "../../x"}]}),
                "media/x.png": b"<html><script>window.__pwned=1</script></html>",
            })
            c4 = browser.new_context(**PHONE); pg = c4.new_page(); watches.append(Watch(pg, "hostile"))
            ready(pg, base + "settings.html#backup")
            pg.locator('#gu-main input[type=file][accept=".zip,application/zip"]').set_input_files(str(evil))
            pg.get_by_role("button", name=tx("settings-backup.sob_bodole_dii")).click()
            expect(pg.locator("#toast")).to_contain_text(tx_part("settings-backup.ti_jinis_bad_gechhe"), timeout=10000)
            ready(pg, base + "settings.html#cards/c01")
            assert pg.locator(".word-item").count() == len(words("c01")), "no hostile card may be added"
            expect(pg.locator(".word-item").first.locator(".word-text")).to_have_text(first_word("c01"))
            ready(pg, base + "settings.html#games")
            assert pg.locator('input[name="roundLength"]:checked').get_attribute("value") == "10"
            assert pg.evaluate("window.__pwned") is None
            c4.close()
        check("security: a hostile backup is skipped, nothing runs", hostile_backup)

        def screens():
            for name, opts in (("tablet", TABLET), ("desktop", DESKTOP), ("phone-landscape", {**PHONE, "viewport": {"width": 844, "height": 390}})):
                c = browser.new_context(**opts); pg = c.new_page(); watches.append(Watch(pg, name))
                ready(pg, base); dismiss_welcome(pg)
                pic = pg.locator(".card-picture").bounding_box()
                letter = pg.locator(".card-letter").bounding_box()
                if name == "phone-landscape":
                    assert letter["x"] > pic["x"] + pic["width"] - 5, "landscape: picture on the left, letter beside it"
                    card = pg.locator(".card-bg").bounding_box()
                    assert card["width"] >= 844 - 2 * 24 - 4, f"landscape: the card fills the width, like a rhyme's verse ({card['width']:.0f} px)"
                else:
                    assert pic["width"] >= 500, f"{name}: the picture is big ({pic['width']:.0f} px)"
                if name == "tablet":
                    pad = pg.evaluate("parseFloat(getComputedStyle(document.querySelector('.screen')).paddingTop)")
                    assert pad >= 30, "tablet: room for the kantha frame"
                if name == "desktop":
                    bg = pg.evaluate("getComputedStyle(document.body).backgroundImage")
                    assert "left-1080" in bg and "right-1080" in bg, "desktop: landscape panels (placeholders until the paintings exist)"
                shot(pg, f"16-card-{name}")
                c.close()
        check("tablet, desktop and landscape phone layouts (sideways, the card fills the width)", screens)

        def sizes_and_frame():
            # "অটো": the size follows the screen, so its slider cannot be moved
            c = browser.new_context(**PHONE); pg = c.new_page(); watches.append(Watch(pg, "display-mode"))
            ready(pg, base + "settings.html#slate")
            slider = pg.locator("input[type=range]").last
            assert slider.is_disabled(), "in auto mode the custom size slider is locked"
            pg.locator("input[name=displayMode][value=custom]").check(force=True)
            expect(slider).to_be_enabled()
            pg.locator("input[name=displayMode][value=auto]").check(force=True)
            expect(slider).to_be_disabled()
            # big sizes: a warning that long words get cut, and how that looks
            expect(pg.locator(".size-warning")).to_be_hidden()
            pg.evaluate("""async () => { const m = await import('./js/store.js'); const st = await new m.Store().open(); await st.saveSettings({ letterScale: 130, wordScale: 120 }); }""")
            pg.reload(); pg.wait_for_selector("html[data-ready='true']")             # the same address: a real reload
            expect(pg.locator(".size-warning")).to_be_visible()
            expect(pg.locator(".size-warning .cut-look")).to_contain_text("…")
            card_sizes = pg.locator("#gu-main .panel", has=pg.locator("h2", has_text=tx("settings-slate.karder_lekha")))   # (ছড়ার লেখার মাপ has its own)
            card_sizes.locator("button", has_text=tx("settings-slate.ager_mape_phiri")).click()
            expect(pg.locator(".size-warning")).to_be_hidden()
            # the safety net: a card off screen switches to the standard sizes, a normal one never does
            ready(pg, base); dismiss_welcome(pg); pg.wait_for_timeout(200)
            assert not pg.evaluate("document.documentElement.classList.contains('safe-sizes')"), "a normal card needs no safety net"
            pg.evaluate("document.querySelector('.column').style.transform = 'translateY(3000px)'; window.dispatchEvent(new Event('resize'))")
            expect(pg.locator("html")).to_have_class(re.compile("safe-sizes"), timeout=3000)   # (a locator: nothing evaluated as text)
            c.close()
            measure = """() => { const px = (sel) => { const el = document.querySelector(sel); return el ? parseFloat(getComputedStyle(el).fontSize) : 0; };
                return { letter: px('.card-letter-btn'), word: px('.card-word-text'), name: px('.topbar .brand-title'),
                         logo: document.querySelector('.topbar .brand-frame').getBoundingClientRect().width,
                         picture: document.querySelector('.card-picture').getBoundingClientRect().width }; }"""
            bigger = """async () => { const m = await import('./js/store.js'); const st = await new m.Store().open();
                await st.saveSettings({ letterScale: 130, wordScale: 130 }); await st.saveBranding({ titleFontSize: 44, imageSize: 90 }); }"""
            for name, opts in (("phone", PHONE), ("laptop", dict(viewport={"width": 1440, "height": 900}))):
                c = browser.new_context(**opts); pg = c.new_page(); watches.append(Watch(pg, f"sizes-{name}"))
                ready(pg, base); dismiss_welcome(pg)
                before = pg.evaluate(measure)
                pg.evaluate(bigger)
                ready(pg, base)
                after = pg.evaluate(measure)
                grew = {k: round(after[k] / before[k], 2) for k in before}
                assert grew["letter"] >= 1.2 and grew["word"] >= 1.2, f"{name}: letter and word must follow the settings: {grew}"
                assert grew["logo"] == 1.0 and grew["name"] == 1.0, f"{name}: the logo and the name have fixed sizes: {grew}"
                if name == "laptop":
                    assert grew["picture"] < .95, f"a bigger letter and word leave the picture less room: {grew}"
                c.close()
            # a phone held sideways (Pixel 9 in Chrome): the wooden frame stays on screen, all of it
            c = browser.new_context(viewport={"width": 865, "height": 331}, is_mobile=True, has_touch=True); pg = c.new_page()
            ready(pg, base); dismiss_welcome(pg)
            frame_ok = pg.evaluate("""() => { const bg = document.querySelector('.card-bg'); const r = bg.getBoundingClientRect();
                const spread = Math.max(0, ...[...getComputedStyle(bg).boxShadow.matchAll(/(-?[\\d.]+)px (-?[\\d.]+)px (-?[\\d.]+)px (-?[\\d.]+)px/g)].map((m) => +m[4]));
                return r.top - spread >= 0 && r.left - spread >= 0 && r.right + spread <= innerWidth && r.bottom + spread <= innerHeight; }""")
            assert frame_ok, "sideways, the wooden frame must stay on screen"
            c.close()
            # games on a phone held sideways: no sentence ever covers a picture or the sound button
            c = browser.new_context(viewport={"width": 865, "height": 331}, is_mobile=True, has_touch=True); pg = c.new_page()
            ready(pg, base); dismiss_welcome(pg)
            overlap = """() => { const board = document.querySelector('#quiz-root .quiz-question .slate-board'); const r = (e) => e.getBoundingClientRect();
                const pics = [...board.querySelectorAll('.pic, .big-speaker, .small-speaker')].map(r).filter((x) => x.width);
                const texts = [...board.querySelectorAll('.quiz-feedback, .quiz-prompt, .quiz-cheer, .bravo')].filter((t) => t.textContent.trim()).map(r);
                return texts.some((t) => pics.some((p) => Math.min(t.right, p.right) - Math.max(t.left, p.left) > 1 && Math.min(t.bottom, p.bottom) - Math.max(t.top, p.top) > 1)); }"""
            start_game(pg, "letter-vowel", "easy")
            t = pg.locator("#quiz-root .quiz-play").get_attribute("data-target")
            pg.locator(f'#quiz-root .answers .key:not([data-id="{t}"])').first.click(); pg.wait_for_timeout(650)
            assert not pg.evaluate(overlap), "sideways: a sentence covers the hint picture"
            for _ in range(14):
                if pg.locator("#quiz-root .quiz-end").count(): break
                t = pg.locator("#quiz-root .quiz-play").get_attribute("data-target")
                pg.locator(f'#quiz-root .answers .key[data-id="{t}"]').click()
                for _ in range(80):                                       # the next question, or the end (polled, not evaluated as text)
                    if pg.locator("#quiz-root .quiz-end").count() or pg.locator("#quiz-root .quiz-play").get_attribute("data-target") != t: break
                    pg.wait_for_timeout(100)
            pg.wait_for_selector("#quiz-root .quiz-end"); pg.wait_for_timeout(300)
            assert not pg.evaluate(overlap), "sideways: the end-of-game sentence covers the picture"
            c.close()
            for name, vp, want in (("tablet sideways", {"width": 1024, "height": 690}, True), ("phone sideways", {"width": 915, "height": 412}, False)):
                c = browser.new_context(viewport=vp, is_mobile=True, has_touch=True); pg = c.new_page()
                ready(pg, base); dismiss_welcome(pg)
                framed = pg.evaluate("getComputedStyle(document.querySelector('.screen'), '::before').content !== 'none'")
                assert framed == want, f"{name}: kantha frame {'missing' if want else 'should not show'}"
                c.close()
            c = browser.new_context(**PHONE); pg = c.new_page()                  # the letter alone, on a phone
            ready(pg, base); dismiss_welcome(pg)
            before = pg.evaluate(measure)["letter"]
            pg.evaluate("""async () => { const m = await import('./js/store.js'); const st = await new m.Store().open(); await st.saveSettings({ letterScale: 80 }); }""")
            ready(pg, base)
            assert pg.evaluate(measure)["letter"] <= before * .85, "a smaller letter setting must shrink the letter on phones"
            c.close()
        check("sizes: letter and word settings change the card (a bigger text, a smaller picture); a warning for cut words; logo and name are fixed; the auto size locks its slider; a safety net against an empty screen; the frame stays on screen sideways; no game sentence covers a picture sideways", sizes_and_frame)

        def names_for_controls():
            c = browser.new_context(**PHONE); pg = c.new_page()
            missing = []
            for url in (base, base + "settings.html#cards/c05", base + "settings.html#backup"):
                ready(pg, url)
                if url == base:
                    dismiss_welcome(pg)
                    pg.locator(".menu-trigger").click()
                missing += pg.evaluate("""() => [...document.querySelectorAll('button, a[href], [role=tab]')]
                  .filter(e => e.offsetParent !== null || e.closest('dialog[open]'))
                  .filter(e => !(e.getAttribute('aria-label') || e.textContent.trim() || e.title
                                 || [...e.querySelectorAll('img')].some((i) => i.alt.trim())))   // a picture's alt text names its link (the picture of the slate)
                  .map(e => e.outerHTML.slice(0, 80))""")
            assert not missing, missing
            c.close()
        check("accessibility: every visible control has a name", names_for_controls)

        def list_pages():
            """The list pages scripts/build_data.py writes (scripts/catalogue.py), sitemap.xml, and the links to them."""
            import xml.etree.ElementTree as ET
            slugs = ("bangla-alphabet-list", "bangla-number-list", "bangla-rhyme-list")
            canonical = lambda name: re.search(r'<link rel="canonical" href="([^"]+)"', (ROOT / name).read_text(encoding="utf-8")).group(1)
            site = canonical("index.html")
            live = [r for r in json.loads((ROOT / "data/rhymes.json").read_text(encoding="utf-8")) if not r.get("retired")]
            look = """async () => { const imgs = [...document.querySelectorAll('main img')], all = [...document.querySelectorAll('img')];
                all.forEach((i) => { i.loading = 'eager'; });                           // the pictures further down load too
                await Promise.all(all.map((i) => i.complete ? 0 : new Promise((done) => { i.addEventListener('load', done); i.addEventListener('error', done); })));
                const cards = [...document.querySelectorAll('main .cat-card')], src = (i) => i.getAttribute('src');
                return { srcs: imgs.map(src), broken: imgs.filter((i) => !(i.naturalWidth > 0)).map(src), noAlt: imgs.filter((i) => !i.alt.trim()).map(src),
                  misSized: imgs.filter((i) => !(i.getAttribute('width') > 0) || Math.abs(i.naturalWidth / i.naturalHeight - i.getAttribute('width') / i.getAttribute('height')) > .02).map(src),
                  textless: cards.filter((k) => !k.querySelector('figcaption, .cat-caption')?.textContent.trim()).length,
                  textAbove: cards.filter((k) => { const i = k.querySelector('img'), t = k.querySelector('figcaption'); return i && t && t.getBoundingClientRect().top < i.getBoundingClientRect().bottom - 1; }).length,
                  wide: document.documentElement.scrollWidth > innerWidth, tall: document.documentElement.scrollHeight > innerHeight,
                  canonical: document.querySelector('link[rel=canonical]')?.getAttribute('href'), robots: document.querySelector('meta[name=robots]')?.content,
                  current: document.querySelector('.cat-top a[aria-current=page]')?.getAttribute('href'),
                  heroes: [...document.querySelectorAll('.about-hero')].map((h) => [h.parentElement.tagName, h.querySelector('img').naturalWidth > 0,
                                                                                h.querySelector('.about-name').textContent]),
                  buttons: [...document.querySelectorAll('.welcome-end a.btn')].map((a) => [a.parentElement.closest('header, footer').tagName,
                                                                                         a.getAttribute('href'), !!a.querySelector('svg path'), a.textContent.trim()]) }; }"""
            c = browser.new_context(**PHONE); pg = c.new_page(); watches.append(Watch(pg, "list-pages"))
            seen = {}
            try:
                for slug in slugs:
                    pg.goto(base + slug + "/")
                    got = pg.evaluate(look)
                    seen[slug] = got["srcs"]
                    assert got["srcs"] and not got["broken"], f"{slug}: pictures that do not load: {got['broken'][:4]}"
                    assert not got["noAlt"], f"{slug}: pictures without alt text: {got['noAlt'][:4]}"
                    assert not got["misSized"], f"{slug}: width and height that are not the picture's: {got['misSized'][:4]}"
                    assert got["textless"] == 0 and got["textAbove"] == 0, f"{slug}: every card has its text, below its picture"
                    assert not got["wide"] and got["tall"], f"{slug}: as wide as the phone, and it scrolls"
                    assert got["canonical"] == f"{site}{slug}/" and "noindex" not in (got["robots"] or ""), f"{slug}: {got['canonical']}, {got['robots']}"
                    assert got["current"] == f"../{slug}/", f"{slug}: the top links mark this page"
                    # the top and the bottom: the app's card, as on the about page, and three buttons, as in the app's menu
                    assert got["heroes"] == [["HEADER", True, tx("about.app_name")], ["FOOTER", True, tx("about.app_name")]], f"{slug}: the app's card at the top and the bottom: {got['heroes']}"
                    three = [["../app.html", True, tx("about.last_app_link")], ["../settings.html", True, tx("card-and-menu.boroder_setings")],
                             ["../about.html", True, tx("card-and-menu.oyap_somporke")]]
                    assert got["buttons"] == [["HEADER", *b] for b in three] + [["FOOTER", *b] for b in three], f"{slug}: its three buttons, with their icons: {got['buttons']}"
                    if slug == "bangla-alphabet-list":                                   # স্বরবর্ণ, then ব্যঞ্জনবর্ণ; every card of a letter, in the app's order
                        shown = pg.evaluate("""() => [...document.querySelectorAll('main .cat-part')].map((p) => [p.querySelector('h2').textContent,
                            [...p.querySelectorAll('.cat-letter')].map((s) => [s.id, s.querySelector('.cat-glyph').textContent,
                              [...s.querySelectorAll('.cat-card')].map((k) => [k.querySelector('.cat-word').textContent, k.querySelector('.cat-en')?.textContent ?? ''])])])""")
                        want = [[tx(f"card-and-menu.{key}"), [[cid, c_["letter"], [[w["word"].strip(), (w.get("meaning") or "").strip()] for w in c_["words"] if (w.get("word") or "").strip()]]
                                 for cid, c_ in LETTERS.items() if c_.get("part") == part]] for part, key in (("vowel", "sboroborn"), ("consonant", "byonjonoborn"))]
                        assert shown == want, "the alphabet list: স্বরবর্ণ, then ব্যঞ্জনবর্ণ, every letter with all its cards in the app's order"
                    elif slug == "bangla-number-list":                                   # no parts: ০ to ১০০
                        shown = pg.evaluate("""() => [document.querySelectorAll('main h2').length,
                            [...document.querySelectorAll('main .cat-card')].map((k) => [k.querySelector('.cat-word').textContent, k.querySelector('.cat-en').textContent])]""")
                        nums = sorted(NUMBERS.values(), key=lambda n: n["n"])
                        assert shown == [0, [[f'{n["numeral"]} · {n["word"].strip()}', str(n["n"])] for n in nums]], "the number list: every number in order, no parts"
                        assert len(nums) == 101 and nums[0]["n"] == 0, "০ to ১০০"
                    else:                                                                # a section per rhyme (title, author), a card per verse with its lines
                        shown = pg.evaluate("""() => [...document.querySelectorAll('main .cat-rhyme')].map((s) => [s.id, s.querySelector('h2').textContent, s.querySelector('.cat-author')?.textContent ?? '',
                            [...s.querySelectorAll('.cat-card')].map((k) => [k.querySelector('.cat-verse-n').textContent,
                              [...k.querySelector('.cat-lines').childNodes].filter((n) => n.nodeType === 3).map((n) => n.textContent)])])""")
                        want = [[r["id"], r["title"], r.get("author", ""), [[v["numeral"], [x for x in v["lines"] if x]] for v in r["verses"]]] for r in live]
                        assert live and shown == want, "the rhyme list: every rhyme with its title and author, every verse with its lines"
                pg.locator(".cat-top .cat-nav a").first.click()                          # the top links lead to the other lists
                pg.wait_for_url(f"**/{slugs[0]}/")
                # sitemap.xml names each list's pictures, the same as the page shows (the rest: tests/crawl_check.py)
                assert pg.request.get(base + "sitemap.xml").ok, "sitemap.xml is served"
                ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9", "i": "http://www.google.com/schemas/sitemap-image/1.1"}
                listed = {u.findtext("s:loc", namespaces=ns): [x.text for x in u.findall("i:image/i:loc", ns)]
                          for u in ET.fromstring((ROOT / "sitemap.xml").read_bytes()).findall("s:url", ns)}
                for slug in slugs:
                    assert listed[f"{site}{slug}/"] == list(dict.fromkeys(site + s.removeprefix("../") for s in seen[slug])), f"sitemap.xml: the pictures of {slug}"
                # the welcome and about pages: the three links, quietly at the very bottom
                for url in (base + "?welcome", base + "about.html"):
                    pg.goto(url)
                    expect(pg.locator("main h1").first).not_to_be_empty()
                    links = pg.evaluate("""() => { const nav = document.querySelector('main nav.catalogue-links'), a = nav ? [...nav.querySelectorAll('a')] : [];
                        return nav && { last: nav.parentElement.lastElementChild === nav, shown: nav.getBoundingClientRect().height > 0,
                                        hrefs: a.map((x) => x.getAttribute('href')), texts: a.map((x) => x.textContent.trim()) }; }""")
                    assert links and links["last"] and links["shown"] and links["hrefs"] == [f"{s}/" for s in slugs], f"{url}: the list links at the bottom: {links}"
                    assert links["texts"] == [tx("catalogue.alphabet_link"), tx("catalogue.number_link"), tx("catalogue.rhyme_link")], links["texts"]
                pg.locator("main nav.catalogue-links a").nth(2).click()
                pg.wait_for_url(f"**/{slugs[2]}/")
                expect(pg.locator("main h1")).to_contain_text(tx("catalogue.rhyme_heading"))
            finally:
                c.close()
            c = browser.new_context(**DESKTOP); pg = c.new_page(); watches.append(Watch(pg, "list-pages-desktop"))
            for slug in slugs:
                pg.goto(base + slug + "/")
                assert not pg.evaluate("document.documentElement.scrollWidth > innerWidth"), f"{slug}: wider than a laptop screen"
            c.close()
        check("list pages: স্বরবর্ণ then ব্যঞ্জনবর্ণ with every card of a letter in order, the numbers ০ to ১০০, a section per rhyme with its verses; every card's text below its picture; all pictures load, with alt text and their real sizes; the app's card and its three buttons at the top and the bottom; sitemap.xml names each page's pictures; the links at the bottom of the welcome and about pages", list_pages)
        browser.close()
    httpd.shutdown()

    problems = [pr for w in watches for pr in w.problems]
    check("no page errors, CSP or Trusted Types violations", lambda: (_ for _ in ()).throw(AssertionError("\n".join(problems[:12]))) if problems else None)
    failed = [r for r in results if not r[1]]
    print(f"\n{len(results) - len(failed)} passed, {len(failed)} failed")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
