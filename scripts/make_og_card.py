#!/usr/bin/env python3
"""Make the share card (Open Graph image) for links to the app: assets/img/og-card-bright.jpg.

A bright, colourful 1200 x 630 picture: the app's name in Bangla and English, four key points,
and five of the cards' own paintings as little chalkboard cards with their words (the letter
highlighted, as in the app). Links to the app on WhatsApp, Facebook, X, LinkedIn and Slack show
it; index.html points to it. Remake it after changing the paintings, the words or the address:

    python3 -m venv .venv
    source .venv/bin/activate
    python3 -m pip install playwright && python3 -m playwright install chromium   # once
    python3 scripts/make_og_card.py
    python3 scripts/make_og_card.py --cards c25-4,v09-2,c39,c36,c10-3       # which cards to show (5)
    python3 scripts/make_og_card.py --pictures ~/Downloads                  # paintings from another folder

The paintings are assets/img/words/<card id>.webp (or .jpg/.png); the words come from
data/letters.json. The file stays under 300 KB, because WhatsApp skips larger previews.
Pillow is not required. Use the same Python interpreter for installation and execution;
plain `pip` can install into a different environment, especially with Conda.
"""
import argparse
import html
import json
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "assets/img/og-card-my-personal-bangla-alphabet.jpg"
W, H = 1200, 630
CARDS = "c25-3,c36,c39,c23-2, v02"           # মা, ময়ূর, চাঁদ, ভাত, নদী
POINTS = [  # (accent colour, Bangla, English)
    ("#E53935", "৫০টি বর্ণ আর ১–১০০ সংখ্যা", "50 letters & numbers 1–100, with sound and spelling"),
    ("#43A047", "নিজের কণ্ঠে, নিজের ছবিতে", "In the family's own voice and pictures"),
    ("#8E24AA", "মজার খেলা, অনেক অনেক প্রশংসা", "Playful games, lots of praise"),
    ("#1E88E5", "বিনামূল্যে · ব্যক্তিগত · অফলাইন", "Free · private · offline · any browser"),
]


def load_playwright():
    """Report a missing package accurately; preserve other import failures."""
    try:
        from playwright.sync_api import Error, sync_playwright
    except ModuleNotFoundError as exc:
        if exc.name != "playwright":
            # For example, missing greenlet or a local playwright.py shadowing the package.
            print(f"Playwright import failed. Python: {sys.executable}", file=sys.stderr)
            raise
        python = shlex.quote(sys.executable)
        sys.exit(
            f"Playwright is not installed for the Python running this script:\n"
            f"  {sys.executable}\n\n"
            "If you already installed it, pip may have used a different environment.\n"
            "Install with this exact interpreter:\n"
            f"  {python} -m pip install playwright\n"
            f"  {python} -m playwright install chromium"
        )
    except ImportError:
        # Keep the original traceback for incompatible binaries or broken installations.
        print(f"Playwright import failed. Python: {sys.executable}", file=sys.stderr)
        raise
    return sync_playwright, Error


def first(*paths):
    return next((Path(p) for p in paths if p and Path(p).is_file()), None)


def font_faces():
    fonts = ROOT / "assets/fonts"
    google = Path("/usr/share/fonts/truetype/google-fonts")
    faces = []
    for family, weight, style, candidates in (
        ("OG Bengali", "400", "normal", [fonts / "NotoSerifBengali-Regular.woff2", fonts / "NotoSerifBengali-Regular.ttf", "/tmp/fontout/NotoSerifBengali-Regular.ttf"]),
        ("OG Bengali", "700", "normal", [fonts / "NotoSerifBengali-Bold.woff2", fonts / "NotoSerifBengali-Bold.ttf", "/tmp/fontout/NotoSerifBengali-Bold.ttf"]),
        ("OG Serif", "400 700", "normal", [google / "Lora-Variable.ttf", Path.home() / "Library/Fonts/Lora-VariableFont_wght.ttf"]),
        ("OG Serif", "400 700", "italic", [google / "Lora-Italic-Variable.ttf", Path.home() / "Library/Fonts/Lora-Italic-VariableFont_wght.ttf"]),
    ):
        path = first(*candidates)
        if path:
            faces.append(f'@font-face {{ font-family: "{family}"; src: url("{path.resolve().as_uri()}"); font-weight: {weight}; font-style: {style}; }}')
    return "\n".join(faces)


def card_words(ids):
    """{card id: (word, letter)} from data/letters.json."""
    data = json.loads((ROOT / "data/letters.json").read_text(encoding="utf-8"))
    out = {}
    for c in data if isinstance(data, list) else data.get("letters", []):
        for i, w in enumerate(c.get("words", [])):
            # a card is known by its id (c35-1), its painting's file name (c35) or, for a letter's first card, the letter's id
            names = {w.get("id"), Path(w.get("image") or "").stem, c["id"] if i == 0 else None}
            for name in names & set(ids):
                out[name] = (w.get("word", ""), c.get("letter", ""))
    return out


def highlighted(word, letter):
    """The word as HTML with the block that holds its letter in yellow, using the app's own rule (js/bn.js)."""
    if shutil.which("node"):
        js = ("import { markBlocks } from './js/bn.js'; const [w, l] = JSON.parse(process.argv[1]);"
              "console.log(JSON.stringify(markBlocks(w, l)));")
        try:
            r = subprocess.run(["node", "--input-type=module", "-e", js, json.dumps([word, letter])], cwd=ROOT, capture_output=True, text=True, check=True)
            return "".join(f"<b>{html.escape(b['text'])}</b>" if b["hit"] else html.escape(b["text"]) for b in json.loads(r.stdout))
        except (subprocess.CalledProcessError, ValueError):
            pass
    return html.escape(word)


def picture(card_id, folder):
    for ext in ("webp", "jpg", "jpeg", "png"):
        for base in (folder, ROOT / "assets/img/words"):
            if base and (Path(base) / f"{card_id}.{ext}").is_file():
                return (Path(base) / f"{card_id}.{ext}").resolve().as_uri()
    sys.exit(f"no painting for {card_id} (looked for {card_id}.webp in assets/img/words/ and --pictures)")


def page(ids, folder, url_text, credit, email=''):
    linkedin = "linkedin.com/in/anondo"
    words = card_words(set(ids))
    footer = '<span class="foot-sep" aria-hidden="true">·</span>'.join(
        html.escape(x) for x in (credit, email, linkedin) if x
    )
    asset = lambda rel: (ROOT / rel).resolve().as_uri()  # noqa: E731
    tilts = [(-5, 336), (3, 346), (-2, 332), (4, 344), (-4, 336)]
    cards = []
    for i, cid in enumerate(ids):
        word, letter = words.get(cid, ("", ""))
        deg, top = tilts[i % len(tilts)]
        left = 74 + i * 214
        cards.append(f'<div class="mini" style="left:{left}px;top:{top}px;transform:rotate({deg}deg)"><div class="slate">'
                     f'<img src="{picture(cid, folder)}" alt=""><div class="word">{highlighted(word, letter)}</div></div></div>')
    points = "".join(f'<li><i style="background:{c}"></i><div><b>{html.escape(bn)}</b><span>{html.escape(en)}</span></div></li>' for c, bn, en in POINTS)
    confetti = "".join(f'<i style="left:{x}px;top:{y}px;background:{c};transform:rotate({r}deg)"></i>' for x, y, c, r in [
        (560, 22, "#FFB300", 20), (1150, 300, "#E91E63", -15), (590, 300, "#00ACC1", 35), (30, 300, "#7CB342", -25), (1170, 40, "#AB47BC", 10),
        (1020, 312, "#FFB300", 60), (480, 312, "#E91E63", -40), (20, 20, "#1E88E5", 15), (860, 18, "#43A047", -30), (300, 312, "#FB8C00", 25)])
    gamepad = ('<svg viewBox="0 0 24 24" width="30" height="30" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
               '<path d="M6 9h4M8 7v4"/><circle cx="15.5" cy="9.5" r=".9" fill="currentColor"/><circle cx="17.5" cy="11.5" r=".9" fill="currentColor"/>'
               '<path d="M7.5 5h9a5 5 0 0 1 4.6 3.1l1 2.6A3 3 0 0 1 17 14l-1.5-1.5h-7L7 14a3 3 0 0 1-5.1-3.3l1-2.6A5 5 0 0 1 7.5 5Z"/></svg>')
    return f"""<!doctype html><html lang="bn"><head><meta charset="utf-8"><style>
{font_faces()}
:root {{ --bn: "OG Bengali", "Noto Serif Bengali", "Kohinoor Bangla", "Bangla Sangam MN", serif; --en: "OG Serif", Lora, Georgia, serif; --ink: #2A2622; }}
html, body {{ margin: 0; }}
body {{
  position: relative; width: {W}px; height: {H}px; overflow: hidden; font-family: var(--bn); color: var(--ink);
  background:
    radial-gradient(30% 42% at 22% 30%, rgba(255, 255, 255, .8), transparent 72%),
    radial-gradient(38% 55% at 6% 10%, rgba(255, 213, 79, .95), transparent 70%),
    radial-gradient(36% 52% at 96% 6%, rgba(129, 212, 250, .9), transparent 70%),
    radial-gradient(42% 58% at 50% 108%, rgba(244, 143, 177, .85), transparent 70%),
    radial-gradient(32% 48% at 102% 96%, rgba(129, 199, 132, .9), transparent 70%),
    radial-gradient(30% 44% at -2% 100%, rgba(206, 147, 216, .9), transparent 70%),
    radial-gradient(30% 40% at 58% 30%, rgba(255, 255, 255, .7), transparent 70%),
    linear-gradient(135deg, #FFF6D6, #FFEFF5 50%, #E6F6FF);
}}
body::after {{ content: ""; position: absolute; inset: 0; background: url("{asset('assets/img/chalk-noise.png')}"); opacity: .05; mix-blend-mode: multiply; }}
.confetti i {{ position: absolute; width: 16px; height: 9px; border-radius: 3px; opacity: .85; }}
/* the name */
.title {{ position: absolute; left: 52px; top: 38px; width: 520px; }}
.blocks {{ display: flex; gap: 10px; margin-bottom: 14px; }}
.blocks span {{ display: grid; place-items: center; width: 52px; height: 52px; border-radius: 12px; font-weight: 700; font-size: 32px; line-height: 1;
  background: linear-gradient(#FFF3D9, #F5DFAF); box-shadow: 0 4px 0 #C99E60, 0 10px 16px -6px rgba(90, 60, 20, .35); }}
.b1 {{ color: #D32F2F; }} .b2 {{ color: #2E7D32; }} .b3 {{ color: #1565C0; }} .b4 {{ color: #7A4FB0; }}
h1 {{ margin: 0; font-size: 80px; line-height: 1.12; font-weight: 700; letter-spacing: -.005em; text-shadow: 0 1px 0 rgba(255, 255, 255, .7), 0 0 22px rgba(255, 255, 255, .85); }}
.en {{ display: flex; align-items: center; gap: 14px; margin: 2px 0 12px; white-space: nowrap; font-family: var(--en); font-style: italic; font-weight: 700;
  font-size: 27px; line-height: 1.2; color: #5E2F99; text-shadow: 0 0 16px rgba(255, 255, 255, .9); }}
.en .url {{ flex: none; display: block; padding: 5px 12px 6px; border-radius: 999px; font-style: normal; font-weight: 700;
  font-size: 18px; letter-spacing: .02em; color: #FFF8E7; background: #27352F; text-shadow: none; box-shadow: 0 5px 12px -6px rgba(0, 0, 0, .5); }}
.kicker {{ display: inline-block; margin: 0; padding: 4px 14px 5px; border-radius: 999px; font-size: 22px; color: #2A2622; background: rgba(255, 255, 255, .82); box-shadow: 0 4px 12px -8px rgba(60, 40, 20, .5); }}
/* the key points */
.points {{ position: absolute; left: 610px; top: 30px; width: 550px; margin: 0; padding: 0; list-style: none; }}
.points li {{ display: flex; align-items: center; gap: 14px; margin-bottom: 8px; padding: 7px 16px; border-radius: 16px;
  background: rgba(255, 255, 255, .93); box-shadow: 0 6px 16px -10px rgba(60, 40, 20, .45); }}
.points li i {{ flex: none; width: 18px; height: 18px; border-radius: 50%; box-shadow: 0 0 0 4px rgba(255, 255, 255, .9); }}
.points b {{ display: block; font-size: 23px; line-height: 1.25; font-weight: 700; }}
.points span {{ display: block; font-family: var(--en); font-size: 15.5px; color: #3F392F; }}
/* five cards, as in the app */
.mini {{ position: absolute; width: 196px; box-sizing: border-box; padding: 9px; border-radius: 20px;
  background: repeating-linear-gradient(96deg, #A56F3E 0 5px, #9C6737 5px 9px, #AE7A45 9px 16px, #A26C3B 16px 21px);
  box-shadow: 0 5px 0 #6B4421, 0 18px 26px -10px rgba(60, 35, 10, .5); }}
.mini .slate {{ position: relative; overflow: hidden; padding: 10px 10px 4px; border-radius: 13px; background: radial-gradient(130% 85% at 50% 0%, #35473E, #27352F 55%, #1E2924); }}
.mini .slate::before {{ content: ""; position: absolute; inset: 0; background: url("{asset('assets/img/chalk-noise.png')}"); opacity: .4; mix-blend-mode: screen; }}
.mini img {{ position: relative; display: block; width: 100%; aspect-ratio: 1; object-fit: cover; border-radius: 10px; border: 2px solid rgba(243, 240, 230, .85); box-sizing: border-box; }}
.mini .word {{ position: relative; text-align: center; color: #F3F0E6; font-weight: 700; font-size: 34px; line-height: 1.3; }}
.mini .word b {{ color: #F4D06F; }}
.foot {{ position: absolute; left: 50%; bottom: 8px; transform: translateX(-50%); white-space: nowrap; padding: 4px 18px 5px; border-radius: 999px;
  font-family: var(--en); font-weight: 700; font-size: 16px; letter-spacing: .02em; color: #FFF8E7; background: #27352F; box-shadow: 0 6px 14px -6px rgba(0, 0, 0, .5); }}
.foot-sep {{ display: inline-block; margin: 0 14px; }}
</style></head><body>
<div class="confetti" aria-hidden="true">{confetti}</div>
<div class="title">
  <div class="blocks"><span class="b1">অ</span><span class="b2">ক</span><span class="b3">১</span><span class="b4">{gamepad}</span></div>
  <h1>আমার বর্ণমালা</h1>
  <p class="en"><span>My Bangla Alphabet</span><span class="url">{html.escape(url_text)}</span></p>
  <p class="kicker">ছোটদের বাংলা বর্ণ আর সংখ্যা শেখার ব্যক্তিগত রঙিন অ্যাপ</p>
</div>
<ul class="points">{points}</ul>
{''.join(cards)}
<div class="foot">{footer}</div>
</body></html>"""


def main():
    ap = argparse.ArgumentParser(description="Make the share card for links to the app.")
    ap.add_argument("--cards", default=CARDS, help="five card ids whose paintings and words to show")
    ap.add_argument("--pictures", help="a folder with the paintings (default: assets/img/words/)")
    ap.add_argument("--url", default="mahbub.se/primer", help="the address written after the app's name")
    ap.add_argument("--credit", default="Mahbub Ul Alam", help="the name written on the card")
    ap.add_argument("--email", default="mahbub.ul.alam.anondo@gmail.com", help="the email written after the name (\"\" for none)")
    ap.add_argument("--out", default=str(OUT))
    ap.add_argument("--quality", type=int, default=90)
    a = ap.parse_args()
    sync_playwright, PlaywrightError = load_playwright()
    ids = [x.strip() for x in a.cards.split(",") if x.strip()][:5]
    html_file = ROOT / "build/og-card.html"
    html_file.parent.mkdir(parents=True, exist_ok=True)
    html_file.write_text(page(ids, a.pictures, a.url, a.credit, a.email), encoding="utf-8")
    out = Path(a.out)
    with sync_playwright() as p:
        try:
            browser = p.chromium.launch()
        except PlaywrightError as exc:
            if "Executable doesn't exist" not in str(exc):
                raise
            python = shlex.quote(sys.executable)
            sys.exit(
                f"Playwright imported successfully, but its Chromium executable is missing.\n"
                f"Python: {sys.executable}\n\n"
                f"Install the browser with:\n  {python} -m playwright install chromium\n\n"
                f"Original error:\n{exc}"
            )
        pg = browser.new_page(viewport={"width": W, "height": H}, device_scale_factor=1)
        pg.goto(html_file.as_uri())
        pg.evaluate("document.fonts.ready")
        pg.wait_for_timeout(400)
        quality = a.quality
        while True:
            pg.screenshot(path=str(out), type="jpeg", quality=quality, clip={"x": 0, "y": 0, "width": W, "height": H})
            if out.stat().st_size <= 300 * 1024 or quality <= 60:
                break
            quality -= 4
        browser.close()
    print(f"{out}: {W} x {H}, {out.stat().st_size // 1024} KB (quality {quality})")


if __name__ == "__main__":
    main()
