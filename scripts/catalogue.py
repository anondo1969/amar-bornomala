"""The list pages: every card of the app as a plain page, for search engines and anyone browsing.

    bangla-alphabet-list/index.html   the letters, স্বরবর্ণ then ব্যঞ্জনবর্ণ: every card of a letter, in the app's order
    bangla-number-list/index.html     the numbers, ০ to ১০০
    bangla-rhyme-list/index.html      the rhymes: a section per rhyme (its title and author), a card per verse
    sitemap.xml                       these pages, the welcome page and the about page, each with its pictures

scripts/build_data.py writes them from data/letters.json, numbers.json and rhymes.json, so they follow every
change; do not edit them by hand. Every card is its picture (the app's own file, nothing extra to download)
with the card's text below it. Each page begins and ends with the app's own card, as at the top of the about
page, and three buttons, as in the app's menu: to the app, its settings and the about page. Plain HTML with css/about.css and
css/catalogue.css, no script. The pages' words are in text/texts.json ("catalogue", and the about page's own);
the site's address comes from the canonical link of index.html. Families' own pictures and words never leave
their devices, so they are never in these pages.
"""
from __future__ import annotations

import html
import json
import math
import re
from pathlib import Path
from urllib.parse import quote

PAGES = {"alphabet": "bangla-alphabet-list", "numbers": "bangla-number-list", "rhymes": "bangla-rhyme-list"}
CSP = ("default-src 'self'; img-src 'self'; style-src 'self'; font-src 'self'; script-src 'none'; "
       "object-src 'none'; base-uri 'none'; form-action 'none'")
TO_LATIN = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")
# how wide a verse's picture is shown (css/catalogue.css: one column on a phone, else 190-300 px), so a
# screen that needs no more takes the verse's small copy
SIZES = "(max-width: 425px) calc(100vw - 32px), 300px"


def esc(text) -> str:
    return html.escape(str(text), quote=True)


def _gear() -> str:
    """The gear of js/icons.js (gearPath), worked out the same way."""
    pts = []
    for i in range(8):
        a0 = 2 * math.pi * i / 8
        for da, r in ((-0.27, 7.6), (-0.15, 10.2), (0.15, 10.2), (0.27, 7.6)):
            a = a0 + da
            pts.append(f"{12 + r * math.cos(a):.2f} {12 + r * math.sin(a):.2f}")
    return "M" + " L".join(pts) + " Z"


ICONS = {"arrowRight": ["M5 12h14M13 6l6 6-6 6"],                     # the same drawings as js/icons.js
         "gear": [_gear(), "M15.1 12a3.1 3.1 0 1 1-6.2 0 3.1 3.1 0 0 1 6.2 0z"],
         "info": ["M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0z", "M12 11v6M12 7.5v.5"]}


def icon(name: str, size: int = 22) -> str:
    """An icon as the app's fillIcons() draws it, written into the page (the list pages have no script)."""
    paths = "".join(f'<path d="{d}"/>' for d in ICONS[name])
    return (f'<span data-icon="{name}" aria-hidden="true"><svg viewBox="0 0 24 24" width="{size}" height="{size}" '
            f'class="icon icon-{name}" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" '
            f'stroke-linejoin="round" aria-hidden="true" focusable="false">{paths}</svg></span>')


def write(root: Path, letters: list, numbers: list, rhymes: list, image_size) -> list[str]:
    """Write the three list pages and sitemap.xml. Returns one line per file, for build_data.py to print."""
    texts = json.loads((root / "text/texts.json").read_text(encoding="utf-8"))

    def T(ref: str) -> str:                       # "section.key", the same names the app's T() uses
        section, key = ref.split(".", 1)
        return texts[section][key]

    index = (root / "index.html").read_text(encoding="utf-8")
    site = canonical(index)                       # e.g. https://mahbub.se/primer/
    if site and not site.endswith("/"):
        site += "/"
    share = re.search(r'<meta property="og:image" content="([^"]+)"', index)

    def picture(path: str, alt: str, thumb: str | None = None) -> str:
        """A card's picture: the app's own file, its size given so the page does not jump while loading."""
        size = image_size(root / path) if (root / path).is_file() else None
        attrs = [f'src="../{as_url(path)}"']
        small = image_size(root / thumb) if thumb and (root / thumb).is_file() else None
        if size and small and small[0] < size[0]:   # phones take the small copy, Google the full picture in src
            attrs.append(f'srcset="../{as_url(thumb)} {small[0]}w, ../{as_url(path)} {size[0]}w" sizes="{SIZES}"')
        attrs.append(f'alt="{esc(alt)}"')
        if size:
            attrs.append(f'width="{size[0]}" height="{size[1]}"')
        attrs += ['loading="lazy"', 'decoding="async"']
        return f"<img {' '.join(attrs)}>"

    def card(pic: str | None, text: str) -> str:
        if pic:
            return f'<li class="cat-card"><figure>{pic}<figcaption>{text}</figcaption></figure></li>'
        return f'<li class="cat-card"><p class="cat-caption">{text}</p></li>'

    shown: dict[str, list[str]] = {name: [] for name in PAGES}     # the pictures on each page, for sitemap.xml

    # the letters: স্বরবর্ণ, then ব্যঞ্জনবর্ণ; a letter's cards in the app's order
    parts = []
    for part, heading in (("vowel", T('card-and-menu.sboroborn')), ("consonant", T('card-and-menu.byonjonoborn'))):
        blocks = []
        for c in (c for c in letters if c.get("part") == part):
            cards = []
            for w in c.get("words", []):
                word = (w.get("word") or "").strip()
                if not word:                            # a card whose text was cleared: nothing to show
                    continue
                meaning = (w.get("meaning") or "").strip()
                pic = None
                if w.get("image") and not w.get("placeholder"):   # the built-in picture is not this word's picture
                    pic = picture(w["image"], f"{word} ({meaning})" if meaning else word)
                    shown["alphabet"].append(w["image"])
                text = f'<span class="cat-word">{esc(word)}</span>' + (f'<span class="cat-en" lang="en">{esc(meaning)}</span>' if meaning else "")
                cards.append(card(pic, text))
            name = c.get("name", "")                   # "স্বরে অ", "বর্গীয় জ"; not when it is only the letter again
            named = f' <span class="cat-name">{esc(name)}</span>' if name and name != c["letter"] else ""
            blocks.append(f'<section class="cat-letter" id="{esc(c["id"])}" aria-labelledby="{esc(c["id"])}-h">\n'
                          f'<h3 id="{esc(c["id"])}-h"><span class="cat-glyph">{esc(c["letter"])}</span>{named}</h3>\n'
                          f'<ul class="cat-cards">\n' + "\n".join(cards) + "\n</ul>\n</section>")
        parts.append(f'<section class="cat-part" aria-labelledby="{part}"><h2 id="{part}">{esc(heading)}</h2>\n'
                     + "\n".join(blocks) + "\n</section>")
    alphabet = "\n".join(parts)

    # the numbers, ০ to ১০০
    cards = []
    for n in sorted(numbers, key=lambda x: x["n"]):
        numeral, word = n["numeral"], (n.get("word") or "").strip()
        pic = None
        if n.get("image"):
            pic = picture(n["image"], f"{word} ({numeral})")
            shown["numbers"].append(n["image"])
        text = (f'<span class="cat-word">{esc(numeral)} · {esc(word)}</span>'
                f'<span class="cat-en" lang="en">{esc(numeral.translate(TO_LATIN))}</span>')
        cards.append(card(pic, text))
    number_list = '<ul class="cat-cards">\n' + "\n".join(cards) + "\n</ul>"

    # the rhymes: a section per rhyme, its title and author, then a card per verse with its lines
    sections = []
    for r in (r for r in rhymes if not r.get("retired")):
        title, author = r.get("title", ""), r.get("author", "")
        cards = []
        for v in r.get("verses", []):
            lines = [x for x in v.get("lines", []) if x]
            pic = None
            if v.get("image"):
                pic = picture(v["image"], f"{title}: {lines[0]}" if lines else title, v.get("thumb"))
                shown["rhymes"].append(v["image"])
            text = (f'<span class="cat-verse-n">{esc(v.get("numeral", ""))}</span>'
                    f'<span class="cat-lines">{"<br>".join(esc(x) for x in lines)}</span>')
            cards.append(card(pic, text))
        sections.append(f'<section class="cat-rhyme" id="{esc(r["id"])}" aria-labelledby="{esc(r["id"])}-h">\n'
                        f'<h2 id="{esc(r["id"])}-h">{esc(title)}</h2>\n'
                        + (f'<p class="cat-author">{esc(author)}</p>\n' if author else "")
                        + '<ul class="cat-cards cat-verses">\n' + "\n".join(cards) + "\n</ul>\n</section>")
    rhyme_list = "\n".join(sections)

    links = [("alphabet", T('catalogue.alphabet_link')), ("numbers", T('catalogue.number_link')),
             ("rhymes", T('catalogue.rhyme_link'))]
    app_name = T('app.amar_bornomala')
    logo = "assets/img/logo.webp"
    logo_size = image_size(root / logo) if (root / logo).is_file() else None

    def welcome(lazy: bool) -> str:
        """The app's own card, as at the top of the about page, then three buttons: the app, its settings, the about page."""
        size = f' width="{logo_size[0]}" height="{logo_size[1]}"' if logo_size else ""
        load = ' loading="lazy" decoding="async"' if lazy else ""
        return (f'<section class="about-hero"><img src="../{as_url(logo)}" alt=""{size}{load}>'
                f'<div><p class="kicker">{esc(T("about.kicker"))}</p><p class="about-name">{esc(T("about.app_name"))}</p>'
                f'<p class="lead">{esc(T("about.lead"))}</p></div></section>\n'
                f'<div class="welcome-end"><div class="btn-row">'
                f'<a class="btn btn-primary btn-big" href="../app.html">{icon("arrowRight")}<span>{esc(T("about.last_app_link"))}</span></a>'
                f'<a class="btn btn-big" href="../settings.html">{icon("gear")}<span>{esc(T("card-and-menu.boroder_setings"))}</span></a>'
                f'<a class="btn btn-big" href="../about.html">{icon("info")}<span>{esc(T("card-and-menu.oyap_somporke"))}</span></a>'
                f'</div></div>')

    def page(name: str, h1: str, h1_en: str, intro: str, intro_en: str, body: str) -> str:
        slug = PAGES[name]
        url = f"{site}{slug}/" if site else None
        title = f"{h1} · {h1_en} | {app_name}"
        description = f"{intro} {intro_en}"

        def link(key: str, label: str) -> str:
            current = ' aria-current="page"' if key == name else ""
            return f'<a href="../{PAGES[key]}/"{current}>{esc(label)}</a>'

        nav = (f'<nav class="cat-nav" aria-label="{esc(T("catalogue.lists_label"))}">'
               + "".join(link(k, label) for k, label in links) + "</nav>")
        head = [f'<link rel="canonical" href="{esc(url)}">', f'<meta property="og:url" content="{esc(url)}">'] if url else []
        if share:
            head.append(f'<meta property="og:image" content="{esc(share.group(1))}">')
        head_tags = "\n  ".join(head)
        return f"""<!doctype html>
<!-- Written by scripts/build_data.py (scripts/catalogue.py) from the data folder: change the data, not this file. -->
<html lang="bn">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta http-equiv="Content-Security-Policy" content="{CSP}">
  <meta name="referrer" content="no-referrer">
  <title>{esc(title)}</title>
  <meta name="description" content="{esc(description)}">
  <meta name="robots" content="index, follow, max-image-preview:large">
  <meta property="og:type" content="website">
  <meta property="og:title" content="{esc(title)}">
  <meta property="og:description" content="{esc(description)}">
  {head_tags}
  <link rel="icon" href="../assets/icons/favicon-32x32.png" type="image/png" sizes="32x32">
  <link rel="stylesheet" href="../css/base.css">
  <link rel="stylesheet" href="../css/about.css">
  <link rel="stylesheet" href="../css/catalogue.css">
</head>
<body class="catalogue">
<header class="cat-top">
{welcome(False)}
{nav}
</header>
<main class="cat-main">
<h1>{esc(h1)} <span class="cat-h1-en" lang="en">{esc(h1_en)}</span></h1>
<p class="cat-intro">{esc(intro)}</p>
<p class="cat-intro" lang="en">{esc(intro_en)}</p>
{body}
</main>
<footer class="cat-foot">
{nav}
{welcome(True)}
</footer>
</body>
</html>
"""

    written = []
    for name, (h1, h1_en, intro, intro_en, body) in {
        "alphabet": (T('catalogue.alphabet_heading'), T('catalogue.alphabet_heading_en'),
                     T('catalogue.alphabet_intro'), T('catalogue.alphabet_intro_en'), alphabet),
        "numbers": (T('catalogue.number_heading'), T('catalogue.number_heading_en'),
                    T('catalogue.number_intro'), T('catalogue.number_intro_en'), number_list),
        "rhymes": (T('catalogue.rhyme_heading'), T('catalogue.rhyme_heading_en'),
                   T('catalogue.rhyme_intro'), T('catalogue.rhyme_intro_en'), rhyme_list),
    }.items():
        out = root / PAGES[name] / "index.html"
        out.parent.mkdir(exist_ok=True)
        out.write_text(page(name, h1, h1_en, intro, intro_en, body), encoding="utf-8")
        written.append(f"{PAGES[name]}/ ({len(shown[name])} pictures)")

    if not site:                                  # without the site's address there is nothing to point Google to
        written.append("sitemap.xml not written: index.html has no canonical link with the site's address")
        return written
    about = canonical((root / "about.html").read_text(encoding="utf-8")) if (root / "about.html").is_file() else None
    entries = [(site, page_pictures(index))]
    if about:
        entries.append((about, page_pictures((root / "about.html").read_text(encoding="utf-8"))))
    entries += [(f"{site}{PAGES[name]}/", shown[name]) for name in PAGES]
    lines = ['<?xml version="1.0" encoding="UTF-8"?>',
             "<!-- Written by scripts/build_data.py (scripts/catalogue.py): the pages and their pictures, for search engines. -->",
             '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">']
    for url, pictures in entries:
        lines.append(f"  <url>\n    <loc>{esc(url)}</loc>")
        lines += [f"    <image:image><image:loc>{esc(site)}{as_url(p)}</image:loc></image:image>" for p in dict.fromkeys(pictures)]
        lines.append("  </url>")
    lines.append("</urlset>")
    (root / "sitemap.xml").write_text("\n".join(lines) + "\n", encoding="utf-8")
    written.append(f"sitemap.xml ({len(entries)} pages, {sum(len(dict.fromkeys(p)) for _, p in entries)} pictures)")
    return written


def as_url(path: str) -> str:
    """A file's path as it goes into an address: a space or a Bangla letter in a file name is %-escaped."""
    return esc(quote(path, safe="/%"))


def canonical(page: str) -> str | None:
    m = re.search(r'<link rel="canonical" href="([^"]+)"', page)
    return m.group(1) if m else None


def page_pictures(page: str) -> list[str]:
    """The app's own pictures a page shows in <img> tags (relative paths, as the sitemap needs them)."""
    return [src for src in re.findall(r'<img\b[^>]*?\bsrc="([^"]+)"', page)
            if not re.match(r"^(?:[a-z]+:|//|/)", src)]
