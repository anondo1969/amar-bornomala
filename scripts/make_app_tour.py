#!/usr/bin/env python3
"""The guide pictures of the slate: the app on a phone, with numbered notes.

    assets/guide/app-tour.svg          wide: the notes in a column beside the phone (a computer, a tablet)
    assets/guide/app-tour-phone.svg    upright: the notes under the phone, large enough to read on a phone

Both are on the welcome page (index.html) and in settings, at the top of the স্লেট section only
(js/settings/slate.js): a <picture> there shows the upright one up to 700 px wide, the wide one above. Both
places write the pictures' sizes, so the page keeps their room while they load; this script updates them.

    python3 scripts/make_app_tour.py                       # both, from docs/images/app-tour-shot.jpg
    python3 scripts/make_app_tour.py --shot shot.png       # another screenshot of the same screen

The screenshot is a phone held upright, 864 px wide (another width is scaled to it). The words are in
HEADER and NOTES below: the picture's title, then each note's title and its text, which is broken into
lines to fit its box (NB, a space that never breaks, keeps words together). Each note marks its places
on the screenshot, in the screenshot's own pixels (from its top-left corner, after CROP_TOP), and puts
its number beside each of them. Change the words, run this again, and both pictures are made anew,
as tall as their words need: this prints their sizes, for the <picture> in the two pages.

Under the title, the app's address (LINK_LABEL and the canonical address in index.html): a link, and
words a search engine reads in the picture too. Noto Serif Bengali has no Latin letters, so the address is
set in Poppins (scripts/fonts, OFL).

Like the other guide pictures, each file carries everything it shows: the screenshot (WebP) and only
the letters of Noto Serif Bengali and Poppins it uses, so it looks the same everywhere, also as an
<img>. Needs Pillow and fontTools (pip install pillow fonttools).
"""
from __future__ import annotations

import argparse
import base64
import html
import io
import re
from pathlib import Path

from PIL import Image, ImageFont

ROOT = Path(__file__).resolve().parents[1]
SHOT = ROOT / "docs/images/app-tour-shot.jpg"
OUT = ROOT / "assets/guide/app-tour.svg"
OUT_PHONE = ROOT / "assets/guide/app-tour-phone.svg"
FONTS = {400: ROOT / "assets/fonts/NotoSerifBengali-Regular.ttf", 700: ROOT / "assets/fonts/NotoSerifBengali-Bold.ttf"}
LATIN = ROOT / "scripts/fonts/Poppins-Medium.ttf"          # the address's Latin letters (Poppins, OFL: scripts/fonts/OFL.txt)
BN_FACE, LATIN_FACE = "Noto Serif Bengali Guide", "Poppins Guide"
# where the pages write the two pictures' sizes: (the text before the width, between width and height), per picture
SIZES_IN = {
    ROOT / "index.html": {"wide": r'(<img src="assets/guide/app-tour\.svg" width=")\d+(" height=")\d+',
                          "phone": r'(srcset="assets/guide/app-tour-phone\.svg" width=")\d+(" height=")\d+'},
    ROOT / "js/settings/slate.js": {"wide": r'(const TOUR = \{ wide: \[)\d+(, )\d+', "phone": r'(\], phone: \[)\d+(, )\d+'},
}

SCREEN_W = 864          # the screenshot's width, in its own pixels
CROP_TOP = 16           # the phone's status bar at the very top, left out
QUALITY = 78            # WebP quality of the embedded screenshot

HEADER = "এক নজরে আমার বর্ণমালার স্লেট"                    # the picture's title
LINK_LABEL = "অ্যাপ লিংক:"                                  # then, under it, the app's address (index.html's canonical link)
SITE = re.search(r'<link rel="canonical" href="([^"]+)"', (ROOT / "index.html").read_text(encoding="utf-8")).group(1)
NB = "\u00a0"                                              # a space that never breaks a line

# Each note: its title, its text, and what it marks on the screenshot:
#   ("ring", x, y, w, h)   a rounded frame around a button or a bar
#   ("circle", x, y, r)    a circle around a round button
#   ("tap", x, y, r)       a touch with ripples (r: the largest ripple)
#   ("ripple", x, y, r)    ripples only, around something that must stay readable (a letter, a word)
#   ("swipe", x1, x2, y)   a finger moving sideways
#   ("badge", x, y)        the note's number: one beside each thing it marks
# A number is BADGE_R + 8 from its centre to its white edge: keep that clear of the letters and buttons.
NOTES = [
    ("অ্যাপের নাম ও ছবি", f"ছবি বা নাম স্পর্শ করলে অ্যাপের নাম শোনা যাবে। অ্যাপের নিজস্ব ছবি, নাম আর কণ্ঠও দেওয়া যাবে “অ্যাপ{NB}সেটিংস” থেকে।",
     [("ring", 14, -4, 446, 126), ("badge", 232, 132)]),
    ("অ্যাপ সেটিংস", "নিজস্ব ছবি, বর্ণের কার্ড, শব্দ, আর কণ্ঠ দেওয়া সহ আরো অনেককিছু নিজের মতন করে সাজিয়ে নিতে পারবেন। অ্যাপের সকল ফিচার দেখতে পারবেন।",
     [("ring", 706, -4, 140, 126), ("badge", 646, 58)]),
    ("একই বর্ণের আরো কার্ড", "স্পর্শ করলে একের পর এক কার্ডগুলো আসবে। বিন্দুগুলো দিয়ে একই বর্ণের মোট কতোগুলো কার্ড তা বুঝতে পারবেন।",
     [("ring", 624, 152, 192, 116), ("badge", 720, 328)]),
    ("যেখানে খুশি ছুঁয়ে শুনুন", "বর্ণ স্পর্শ করলে শুধু বর্ণ শোনা যাবে। ছবি বা শব্দ ছুঁলে বর্ণ আর শব্দ দুটোই শুনতে পারবেন।",
     [("ripple", 432, 256, 96), ("tap", 168, 548, 78), ("ripple", 432, 1232, 70),
      ("badge", 280, 256), ("badge", 261, 455), ("badge", 432, 1104)]),
    ("আগের আর পরের কার্ড", f"কার্ডের মাঝখানে ডানে-বামের তীর-চিহ্ন স্পর্শ করলে অথবা কার্ডের ছবিতে ডানে-বামে টানলে (স্লাইড{NB}করলে) আগের বা পরের বর্ণ, সংখ্যা বা ছড়ার স্তবকে যেতে পারবেন।",
     [("circle", 124, 784, 64), ("circle", 740, 784, 64), ("swipe", 300, 566, 980),
      ("badge", 124, 660), ("badge", 740, 660), ("badge", 238, 980)]),
    ("বানান", "শব্দটির বানান শুনুন। কার, ফলা, রেফ, হসন্ত আর যুক্তবর্ণের পূর্ণ উচ্চারণের ব্যবস্থা আছে।",
     [("circle", 122, 1237, 72), ("badge", 122, 1104)]),
    ("আবার শুনুন", "স্পর্শ করলে কার্ডের বর্ণ, শব্দ, সংখ্যা বা ছড়ার স্তবকটি আবার শুনতে পারবেন।",
     [("circle", 741, 1239, 72), ("badge", 741, 1104)]),
    ("সব বর্ণ, সংখ্যা, ছড়া ও খেলা", "আমার বর্ণমালার স্লেটে অন্য যেকোনো বর্ণ, সংখ্যা, ছড়া বা খেলার কার্ডটি নিয়ে আসতে পারবেন। এসব মেনুর পাশাপাশি কার, ফলা, রেফ, হসন্ত আর যুক্তবর্ণ শেখার মেনুগুলোও দেখতে পারবেন।",
     [("ring", 16, 1334, 832, 158), ("badge", 300, 1316)]),
]

# the app's colours (css/base.css)
SLATE, INK, INK2, CHALK_Y, PAPER, LINE = "#27352F", "#27352F", "#4E5953", "#F4D06F", "#F7F3EA", "#E3DACA"   # PAPER: the pages' own, so the picture sits on them without an edge
LINK = "#2F7A4F"                                           # the pages' own link colour (css/base.css --good)
BN = str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")

# the layout, in the picture's own units
M, BEZEL = 40, 22                       # outer margin; the phone's edge around the screen
BADGE_R = 44                            # the numbers on the screen
NUMERAL = 1.75                          # a number's size, times its circle's radius: about 3/5 of the circle's height
# A note's box: its title's line (title_y), the text's first line (body_y), then one line every body_dy;
# below the last line, `bottom`. So a box is as tall as its text.
# wide: the title across the top; the phone on the left, the notes in a column on its right
COL_GAP, COL_W = 60, 652
WIDE = dict(head_px=54, link_px=34, gap=16, rx=28, badge_r=46, badge_x=66, text_x=136, pad=24,
            title_px=37, title_y=54, body_px=30, body_y=102, body_dy=41, bottom=28)
# upright: the title, the phone, then the notes under it, each as wide as the phone
PHONE = dict(head_px=64, link_px=42, gap=24, rx=36, badge_r=54, badge_x=82, text_x=168, pad=32,
             title_px=52, title_y=80, body_px=44, body_y=150, body_dy=58, bottom=44)


def font_face(path: Path, family: str, weight: int, text: str) -> str:
    """Only the glyphs this picture uses (with what Bangla shaping needs), as an embedded WOFF."""
    from fontTools import subset
    from fontTools.ttLib import TTFont
    options = subset.Options()
    options.layout_features = ["*"]                     # all of Bangla shaping: conjuncts, vowel signs, marks
    options.hinting = False                             # (a picture needs no hinting: a third of the size)
    options.flavor = "woff"
    font = TTFont(path, recalcTimestamp=False)   # the font's own date kept: the same picture every run, so nothing to download again
    sub = subset.Subsetter(options)
    sub.populate(text=text)
    sub.subset(font)
    buf = io.BytesIO()
    font.flavor = "woff"
    font.save(buf)
    data = base64.b64encode(buf.getvalue()).decode("ascii")
    return f'@font-face{{font-family:"{family}";font-weight:{weight};src:url(data:font/woff;base64,{data}) format("woff")}}'


def measure(weight: int, px: int):
    """How wide a line is, with Bangla shaping (the same font the picture carries)."""
    return ImageFont.truetype(str(FONTS[weight]), px, layout_engine=ImageFont.Layout.RAQM).getlength


def check_width(text: str, weight: int, px: int, room: float) -> None:
    """Warn when a line is wider than its box."""
    if measure(weight, px)(text) > room:
        print(f"warning: too wide for its box ({measure(weight, px)(text):.0f} > {room:.0f}): {text}")


def wrap(text: str, px: int, room: float) -> list[str]:
    """A note's text in lines that fit its box, broken between words only, and of even length: as few lines
    as fit, then each as short as still gives that many (so no line is left with one word)."""
    width = measure(400, px)
    def greedy(limit):
        lines = []
        for word in text.split(" "):
            if lines and width(lines[-1] + " " + word) <= limit:
                lines[-1] += " " + word
            else:
                lines.append(word)
        return lines
    n = len(greedy(room))
    lo, hi = room / 2, room
    while hi - lo > 1:
        mid = (lo + hi) / 2
        lo, hi = (lo, mid) if len(greedy(mid)) <= n else (mid, hi)
    return [line.replace(NB, " ") for line in greedy(hi)]


def esc(s: str) -> str:
    return html.escape(s, quote=True)


def text(x, y, s, px, weight=400, fill=INK, anchor="start", extra="") -> str:
    return (f'<text x="{x:.0f}" y="{y:.0f}" font-family="\'{BN_FACE}\', serif" font-size="{px}" '
            f'font-weight="{weight}" fill="{fill}" text-anchor="{anchor}"{extra}>{esc(s)}</text>')


_ink: dict[str, tuple[float, float, float, float]] = {}


def ink(digit: str) -> tuple[float, float, float, float]:
    """Where a Bangla digit's ink is (xMin, yMin, xMax, yMax, in ems), to set it in the middle of its circle."""
    if not _ink:
        from fontTools.pens.boundsPen import BoundsPen
        from fontTools.ttLib import TTFont
        font = TTFont(FONTS[700])
        glyphs, cmap, upm = font.getGlyphSet(), font.getBestCmap(), font["head"].unitsPerEm
        for d in "০১২৩৪৫৬৭৮৯":
            pen = BoundsPen(glyphs)
            glyphs[cmap[ord(d)]].draw(pen)
            _ink[d] = tuple(v / upm for v in pen.bounds)
    return _ink[digit]


def badge(cx, cy, n, r, rim=True) -> str:
    """A note's number: dark on the app's chalk yellow. On the screen it has a white rim and a shadow, so it
    stands out on the dark slate, the light bar and the picture alike."""
    s, px = str(n).translate(BN), r * NUMERAL
    out = []
    if rim:
        out += [f'<circle cx="{cx:.0f}" cy="{cy + 3:.0f}" r="{r + 8}" fill="{SLATE}" fill-opacity=".3"/>',
                f'<circle cx="{cx:.0f}" cy="{cy:.0f}" r="{r + 7}" fill="#FFFFFF"/>']
    out.append(f'<circle cx="{cx:.0f}" cy="{cy:.0f}" r="{r}" fill="{CHALK_Y}" stroke="{SLATE}" stroke-width="5"/>')
    if len(s) == 1:                         # the digit's own ink in the middle, not its line
        x0, y0, x1, y1 = ink(s)
        out.append(text(cx - (x0 + x1) / 2 * px, cy + (y0 + y1) / 2 * px, s, round(px), 700, SLATE))
    else:
        out.append(text(cx, cy + px * 0.3, s, round(px * 0.8), 700, SLATE, "middle"))
    return "".join(out)


def marks(kind, args, ox, oy) -> str:
    """What a note marks on the screen; (ox, oy) is the screenshot's top-left corner in the picture."""
    halo = f'stroke="{SLATE}" stroke-opacity=".45" stroke-width="13" fill="none"'
    glow = f'stroke="{CHALK_Y}" stroke-width="7" fill="none"'
    if kind == "ring":
        x, y, w, h = args
        r = min(w, h) / 2.4
        shape = f'x="{ox + x:.0f}" y="{oy + y:.0f}" width="{w:.0f}" height="{h:.0f}" rx="{r:.0f}"'
        return f'<rect {shape} {halo}/><rect {shape} {glow}/>'
    if kind == "circle":
        x, y, r = args
        shape = f'cx="{ox + x:.0f}" cy="{oy + y:.0f}" r="{r:.0f}"'
        return f'<circle {shape} {halo}/><circle {shape} {glow}/>'
    if kind == "ripple":                    # ripples around a letter or a word, which stays readable
        x, y, r = args
        cx, cy = ox + x, oy + y
        return "".join(f'<circle cx="{cx:.0f}" cy="{cy:.0f}" r="{r * k:.0f}" fill="none" stroke="{CHALK_Y}" stroke-width="{w}" '
                       f'stroke-opacity="{o}" stroke-dasharray="{d}"/>' for k, w, o, d in ((1, 4, .55, "10 12"), (.82, 5, .9, "18 10")))
    if kind == "tap":                       # a touch: a dot and three ripples
        x, y, r = args
        cx, cy = ox + x, oy + y
        out = [f'<circle cx="{cx:.0f}" cy="{cy:.0f}" r="{r * k:.0f}" fill="none" stroke="{CHALK_Y}" stroke-width="{w}" stroke-opacity="{o}"/>'
               for k, w, o in ((1, 4, .55), (.68, 5, .8), (.36, 6, 1))]
        out.insert(0, f'<circle cx="{cx:.0f}" cy="{cy:.0f}" r="{r:.0f}" fill="{SLATE}" fill-opacity=".18"/>')
        out.append(f'<circle cx="{cx:.0f}" cy="{cy:.0f}" r="{r * .15:.0f}" fill="{CHALK_Y}" stroke="{SLATE}" stroke-width="3"/>')
        return "".join(out)
    if kind == "swipe":                     # a finger moving sideways: a two-headed arrow with the finger's dot
        x1, x2, y = args
        a, b, cy = ox + x1, ox + x2, oy + y
        path = f'M{a + 26:.0f} {cy:.0f}H{b - 26:.0f}M{a + 46:.0f} {cy - 20:.0f}L{a + 22:.0f} {cy:.0f}l24 20M{b - 46:.0f} {cy - 20:.0f}L{b - 22:.0f} {cy:.0f}l-24 20'
        return (f'<rect x="{a:.0f}" y="{cy - 42:.0f}" width="{b - a:.0f}" height="84" rx="42" fill="{SLATE}" fill-opacity=".55"/>'
                f'<path d="{path}" fill="none" stroke="{CHALK_Y}" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/>'
                f'<circle cx="{(a + b) / 2:.0f}" cy="{cy:.0f}" r="13" fill="{CHALK_Y}" stroke="{SLATE}" stroke-width="3"/>')
    return ""


def phone(px, py, picture, sw, sh) -> list[str]:
    """The phone with the screenshot, what each note marks, then the numbers on top; (px, py): its top-left."""
    phone_w, phone_h = sw + 2 * BEZEL, sh + 2 * BEZEL
    ox, oy = px + BEZEL, py + BEZEL                     # the screen's top-left corner
    out = [f'<rect x="{px}" y="{py + 8}" width="{phone_w}" height="{phone_h}" rx="78" fill="{SLATE}" fill-opacity=".22"/>',
           f'<rect x="{px}" y="{py}" width="{phone_w}" height="{phone_h}" rx="78" fill="#1F2723"/>',
           f'<clipPath id="screen"><rect x="{ox}" y="{oy}" width="{sw}" height="{sh}" rx="58"/></clipPath>',
           f'<image href="data:image/webp;base64,{picture}" x="{ox}" y="{oy}" width="{sw}" height="{sh}" clip-path="url(#screen)"/>']
    for _, _, marks_ in NOTES:
        out += [marks(m[0], m[1:], ox, oy) for m in marks_ if m[0] != "badge"]
    for i, (_, _, marks_) in enumerate(NOTES, 1):
        out += [badge(ox + m[1], oy + m[2], i, BADGE_R) for m in marks_ if m[0] == "badge"]
    return out


def lines_of(body, w, b) -> list[str]:
    return wrap(body, b["body_px"], w - b["text_x"] - b["pad"])


def note_h(body, w, b) -> float:
    """How tall a note's box is: as its text needs."""
    return b["body_y"] + (len(lines_of(body, w, b)) - 1) * b["body_dy"] + b["bottom"]


def note(x, y, w, i, title, body, b) -> list[str]:
    """One note: a white box with its number, its title and its text."""
    h, lines = note_h(body, w, b), lines_of(body, w, b)
    out = [f'<rect x="{x}" y="{y + 5:.0f}" width="{w}" height="{h:.0f}" rx="{b["rx"]}" fill="{LINE}"/>',
           f'<rect x="{x}" y="{y:.0f}" width="{w}" height="{h:.0f}" rx="{b["rx"]}" fill="#FFFFFF" stroke="{LINE}" stroke-width="2"/>',
           badge(x + b["badge_x"], y + h / 2, i, b["badge_r"], rim=False)]
    tx = x + b["text_x"]
    out.append(text(tx, y + b["title_y"], title, b["title_px"], 700, INK))
    check_width(title, 700, b["title_px"], w - b["text_x"] - b["pad"])
    for k, line in enumerate(lines):
        out.append(text(tx, y + b["body_y"] + k * b["body_dy"], line, b["body_px"], 400, INK2))
    return out


def head(width, b) -> tuple[list[str], float]:
    """The picture's title, and under it the app's address: a link (when the picture is opened by itself), and
    words a search engine reads too. Returns the two lines and where what follows them begins."""
    title_y = M + b["head_px"] * 1.1
    link_y = title_y + b["link_px"] * 1.75
    room = measure(400, b["link_px"])(LINK_LABEL + " ") + ImageFont.truetype(str(LATIN), b["link_px"]).getlength(SITE)
    if room > width - 2 * M:
        print(f"warning: the address line is too wide ({room:.0f} > {width - 2 * M})")
    check_width(HEADER, 700, b["head_px"], width - 2 * M)
    link = (f'<a href="{esc(SITE)}"><text x="{width / 2:.0f}" y="{link_y:.0f}" font-size="{b["link_px"]}" text-anchor="middle">'
            f'<tspan font-family="\'{BN_FACE}\', serif" font-weight="400" fill="{INK2}">{esc(LINK_LABEL)}</tspan> '
            f'<tspan font-family="\'{LATIN_FACE}\', sans-serif" font-weight="500" fill="{LINK}">{esc(SITE)}</tspan></text></a>')
    return [text(width / 2, title_y, HEADER, b["head_px"], 700, INK, "middle"), link], link_y + b["link_px"] * 1.3


def wide(picture, sw, sh) -> tuple[list[str], int, int]:
    """The title across the top; below it the phone on the left and the notes in a column on its right,
    the shorter of the two centred beside the other."""
    phone_w, phone_h = sw + 2 * BEZEL, sh + 2 * BEZEL
    col_x = M + phone_w + COL_GAP
    width = col_x + COL_W + M
    heights = [note_h(body, COL_W, WIDE) for _, body, _ in NOTES]
    notes_h = sum(heights) + (len(NOTES) - 1) * WIDE["gap"]
    out, top = head(width, WIDE)                            # the title and the address, then the rest below them
    band = max(phone_h, notes_h)
    height = round(top + band + M)
    out += phone(M, top + (band - phone_h) / 2, picture, sw, sh)
    y = top + (band - notes_h) / 2
    for i, ((title, body, _), h) in enumerate(zip(NOTES, heights), 1):
        out += note(col_x, y, COL_W, i, title, body, WIDE)
        y += h + WIDE["gap"]
    return out, width, height


def upright(picture, sw, sh) -> tuple[list[str], int, int]:
    """The title, the phone, then the notes one under another, each as wide as the phone."""
    phone_w, phone_h = sw + 2 * BEZEL, sh + 2 * BEZEL
    width = M + phone_w + M
    out, top = head(width, PHONE)                           # the title and the address, then the phone
    phone_y = round(top)
    out += phone(M, phone_y, picture, sw, sh)
    y = phone_y + phone_h + 60
    for i, (title, body, _) in enumerate(NOTES, 1):
        out += note(M, y, phone_w, i, title, body, PHONE)
        y += note_h(body, phone_w, PHONE) + PHONE["gap"]
    return out, width, round(y - PHONE["gap"] + M)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--shot", default=str(SHOT), help="the screenshot (default: docs/images/app-tour-shot.jpg)")
    ap.add_argument("--out", default=str(OUT), help="the wide picture (default: assets/guide/app-tour.svg)")
    ap.add_argument("--out-phone", default=str(OUT_PHONE), help="the upright one (default: assets/guide/app-tour-phone.svg)")
    a = ap.parse_args()

    shot = Image.open(a.shot).convert("RGB")
    if shot.width != SCREEN_W:
        shot = shot.resize((SCREEN_W, round(shot.height * SCREEN_W / shot.width)), Image.LANCZOS)
    shot = shot.crop((0, CROP_TOP, SCREEN_W, shot.height))
    sw, sh = shot.size
    buf = io.BytesIO()
    shot.save(buf, "WEBP", quality=QUALITY, method=6)
    picture = base64.b64encode(buf.getvalue()).decode("ascii")

    # each weight carries only the letters it shows: the bold one the title, the notes' titles and numbers
    bold = HEADER + "".join(t for t, _, _ in NOTES) + "".join(str(i + 1).translate(BN) for i in range(len(NOTES)))
    regular = LINK_LABEL + "".join(b.replace(NB, " ") for _, b, _ in NOTES)
    style = font_face(FONTS[400], BN_FACE, 400, regular) + font_face(FONTS[700], BN_FACE, 700, bold) + font_face(LATIN, LATIN_FACE, 500, SITE)
    desc = esc("আমার বর্ণমালা অ্যাপের বর্ণমালার স্লেট, ফোনে: " + " ".join(
        f"{str(i + 1).translate(BN)}. {t}: {b.replace(NB, ' ')}" for i, (t, b, _) in enumerate(NOTES)) + f" {LINK_LABEL} {SITE}")

    sizes = {}
    for layout, path in ((wide, a.out), (upright, a.out_phone)):
        body, width, height = layout(picture, sw, sh)
        out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="t d">',
               f"<style>{style}</style>",
               f'<title id="t">{esc(HEADER)}</title>',
               f'<desc id="d">{desc}</desc>',
               f'<rect width="{width}" height="{height}" rx="44" fill="{PAPER}"/>',
               *body,
               "</svg>"]
        Path(path).write_text("\n".join(out) + "\n", encoding="utf-8")
        print(f"{path}: {width} x {height}, {Path(path).stat().st_size // 1024} KB (screenshot {len(buf.getvalue()) // 1024} KB)")
        sizes["wide" if layout is wide else "phone"] = (width, height)
    if (Path(a.out), Path(a.out_phone)) == (OUT, OUT_PHONE):    # the app's own pictures: their sizes in the pages too
        write_sizes(sizes)


def write_sizes(sizes) -> None:
    """Write the two pictures' sizes where the pages show them, so each page keeps their room while they load."""
    for page, where in SIZES_IN.items():
        text, changed = page.read_text(encoding="utf-8"), []
        for name, pattern in where.items():
            w, h = sizes[name]
            text, n = re.subn(pattern, lambda m: f"{m.group(1)}{w}{m.group(2)}{h}", text)
            if n != 1:
                print(f"warning: {page.relative_to(ROOT)}: the {name} picture's size was not found; write {w} x {h} there by hand")
            changed.append(f"{name} {w} x {h}")
        page.write_text(text, encoding="utf-8")
        print(f"{page.relative_to(ROOT)}: sizes {', '.join(changed)}")


if __name__ == "__main__":
    main()
