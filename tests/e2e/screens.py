#!/usr/bin/env python3
"""Screenshots of every page on phone, tablet and desktop (plus landscape).

    python3 tests/e2e/screens.py      # writes docs/screenshots/<device>/NN-page.jpg and contact sheets

Uses the same local server and helpers as tests/e2e/run.py.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run as R  # noqa: E402
from playwright.sync_api import sync_playwright, expect  # noqa: E402

OUT = R.ROOT / "docs/screenshots"
DEVICES = {
    "phone": {"viewport": {"width": 390, "height": 844}, "device_scale_factor": 2, "is_mobile": True, "has_touch": True},
    "tablet": {"viewport": {"width": 820, "height": 1180}, "device_scale_factor": 1.5, "is_mobile": True, "has_touch": True},
    "desktop": {"viewport": {"width": 1440, "height": 900}, "device_scale_factor": 1.25},
}
EXTRA = {
    "phone-landscape": {"viewport": {"width": 844, "height": 390}, "device_scale_factor": 2, "is_mobile": True, "has_touch": True},
    "tablet-landscape": {"viewport": {"width": 1180, "height": 820}, "device_scale_factor": 1.5, "is_mobile": True, "has_touch": True},
}
LABELS = {}


def snap(page, device, name, label):
    folder = OUT / device
    folder.mkdir(parents=True, exist_ok=True)
    page.wait_for_timeout(450)
    page.screenshot(path=str(folder / f"{name}.jpg"), type="jpeg", quality=80)
    LABELS[(device, name)] = label


def menu(page, section):
    if not page.locator("dialog.menu[open]").count():
        page.locator(".menu-trigger").click()
    _t = page.locator(f'.menu-tab[data-section="{section}"]')
    if not _t.is_visible():
        page.locator('.sections-btn').click()   # phones: the menu shows all sections first
    _t.click()


def pick(page, section, card_id):
    menu(page, section)
    page.locator(f'.menu-body .key[data-id="{card_id}"]').click()
    expect(page.locator("dialog.menu")).to_be_hidden()


def capture(browser, base, device, opts):
    ctx = browser.new_context(**opts)
    page = ctx.new_page()
    R.ready(page, base)
    snap(page, device, "01-first-launch", "প্রথমবার খুললে")
    R.dismiss_welcome(page)
    snap(page, device, "02-card-vowel", "মূল পাতা: স্বরবর্ণ")
    pick(page, "consonants", "c35")
    snap(page, device, "03-card-consonant", "মূল পাতা: ব্যঞ্জনবর্ণ (ময়ূর)")
    pick(page, "numbers1", "n014")
    snap(page, device, "04-card-number", "মূল পাতা: সংখ্যা")
    pick(page, "vowels", "v01")
    for i, (section, label) in enumerate([("vowels", "মেনু: স্বরবর্ণ"), ("consonants", "মেনু: ব্যঞ্জনবর্ণ"), ("numbers1", "মেনু: ১–৩০"),
                                          ("numbers2", "মেনু: ৩১–১০০"), ("games", "মেনু: খেলা")], start=5):
        menu(page, section)
        snap(page, device, f"{i:02d}-menu-{section}", label)
    page.locator('.game-btn[data-game="letter-vowel"]').click()
    snap(page, device, "10-game-levels", "খেলা: সহজ না কঠিন")
    page.locator('.levels [data-difficulty="easy"]').click()
    snap(page, device, "11-game-listen", "খেলা: শুনে বর্ণ খুঁজি")
    R.answer_round(page)
    snap(page, device, "13-game-end", "খেলা শেষ")
    page.get_by_role("button", name=R.tx("games.shekhar_patay_phiri")).click()
    menu(page, "games")
    page.locator('.game-btn[data-game="spelling-consonant"]').click()
    page.locator('.levels [data-difficulty="easy"]').click()
    snap(page, device, "12-game-picture-word", "খেলা: ছবি–শব্দ মিলাই")
    page.keyboard.press("Escape")
    pages = [("identity", "সেটিংস: সাজাই"), ("cards", "সেটিংস: কার্ড"), ("cards/c01", "সেটিংস: একটি বর্ণের কার্ড"),
             ("voices", "সেটিংস: কণ্ঠ"), ("voices/studio", "সেটিংস: কণ্ঠ-স্টুডিও"), ("games", "সেটিংস: খেলা"),
             ("backup", "সেটিংস: ব্যাকআপ"), ("slate", "সেটিংস: স্লেট")]
    for i, (hash_, label) in enumerate(pages, start=14):
        R.ready(page, base + f"settings.html#{hash_}")
        if hash_ == "cards/c01":
            page.locator(".word-item", has=page.locator(".word-text", has_text="কলম")).locator("summary").click()
            page.locator(".word-item", has=page.locator(".word-text", has_text="কলম")).scroll_into_view_if_needed()
        snap(page, device, f"{i:02d}-settings-{hash_.replace('/', '-')}", label)
    page.goto(base + "about.html")
    snap(page, device, "22-about", "অ্যাপ সম্পর্কে")
    ctx.close()


def capture_extra(browser, base, device, opts):
    ctx = browser.new_context(**opts)
    page = ctx.new_page()
    R.ready(page, base)
    R.dismiss_welcome(page)
    snap(page, device, "02-card-vowel", "মূল পাতা (আড়াআড়ি)")
    pick(page, "consonants", "c35")
    snap(page, device, "03-card-consonant", "মূল পাতা (আড়াআড়ি)")
    page.locator(".menu-trigger").click()
    snap(page, device, "05-menu-vowels", "মেনু (আড়াআড়ি)")
    ctx.close()


def sheet(files, target, cols, h, font):
    from PIL import Image, ImageDraw
    ims = [Image.open(f).convert("RGB") for f in files]
    thumbs = [im.resize((int(im.width * h / im.height), h)) for im in ims]
    w = max(t.width for t in thumbs)
    rows = (len(thumbs) + cols - 1) // cols
    out = Image.new("RGB", (cols * (w + 16) + 16, rows * (h + 50) + 16), (247, 243, 234))
    draw = ImageDraw.Draw(out)
    for k, (f, t) in enumerate(zip(files, thumbs)):
        x, y = 16 + (k % cols) * (w + 16), 16 + (k // cols) * (h + 50)
        out.paste(t, (x, y + 32))
        label = LABELS.get((f.parent.name, f.stem), f.stem)
        draw.text((x, y), f"{f.stem[:2]}  {label}", fill=(60, 55, 45), font=font)
    out.save(target, quality=84)
    return target


def sheets():
    """Overview sheets named as docs/visual-guide.md shows them."""
    from PIL import ImageFont
    font = ImageFont.truetype("/usr/share/fonts/truetype/freefont/FreeSerif.ttf", 24) if Path("/usr/share/fonts/truetype/freefont/FreeSerif.ttf").exists() else ImageFont.load_default()
    made = []
    for device, nick, (h, cols_child, cols_set) in (("phone", "mobile", (560, 7, 5)), ("tablet", "tablet", (560, 7, 5)), ("desktop", "desktop", (330, 4, 3))):
        files = sorted((OUT / device).glob("*.jpg"))
        child = [f for f in files if int(f.stem[:2]) <= 13]
        settings = [f for f in files if int(f.stem[:2]) >= 14]
        made.append(sheet(child, OUT / f"sheet-{nick}-child.jpg", cols_child, h, font))
        made.append(sheet(settings, OUT / f"sheet-{nick}-settings.jpg", cols_set, h, font))
    land = sorted((OUT / "phone-landscape").glob("*.jpg")) + sorted((OUT / "tablet-landscape").glob("*.jpg"))
    if land:
        made.append(sheet(land, OUT / "sheet-landscape.jpg", 3, 330, font))
    return made


def main():
    httpd, base = R.serve()
    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"])
        for device, opts in DEVICES.items():
            capture(browser, base, device, opts)
            print(f"{device}: {len(list((OUT / device).glob('*.jpg')))} screenshots")
        for device, opts in EXTRA.items():
            capture_extra(browser, base, device, opts)
        browser.close()
    httpd.shutdown()
    for s in sheets():
        print("sheet:", s.relative_to(R.ROOT))


if __name__ == "__main__":
    main()
