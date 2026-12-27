#!/usr/bin/env python3
"""Links to the app look right when shared, and search engines understand the pages.

Checks index.html: title, description, canonical address, Open Graph and X/Twitter tags,
valid structured data (JSON-LD). Checks that the share card every page points to exists in
the app, has the size the page declares, and is small enough for every app (under 300 KB).
Checks the list pages and sitemap.xml that scripts/build_data.py writes: each list page has
its own address and may be indexed; the sitemap lists the welcome page, the about page and the
three lists, and every picture it names is in the app (at most 1000 per page). The grown-ups'
settings page stays out of search results.

    python3 tests/crawl_check.py
"""
import json
import sys
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
LISTS = ("bangla-alphabet-list", "bangla-number-list", "bangla-rhyme-list")   # scripts/catalogue.py
NS = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9", "i": "http://www.google.com/schemas/sitemap-image/1.1"}


class Head(HTMLParser):
    def __init__(self):
        super().__init__()
        self.meta, self.links, self.ld, self.title, self._in = {}, {}, [], "", None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "meta" and (a.get("property") or a.get("name")):
            self.meta[a.get("property") or a.get("name")] = a.get("content", "")
        elif tag == "link" and a.get("rel"):
            self.links[a["rel"]] = a.get("href", "")
        elif tag == "script" and a.get("type") == "application/ld+json":
            self._in = "ld"
        elif tag == "title":
            self._in = "title"

    def handle_endtag(self, tag):
        self._in = None

    def handle_data(self, data):
        if self._in == "ld":
            self.ld.append(data)
        elif self._in == "title":
            self.title += data


def read(path: Path) -> Head:
    head = Head()
    head.feed(path.read_text(encoding="utf-8"))
    return head


head = read(ROOT / "index.html")
problems = []
need = ["description", "og:type", "og:title", "og:description", "og:url", "og:image", "og:image:width", "og:image:height",
        "og:image:alt", "og:locale", "twitter:card", "twitter:title", "twitter:description", "twitter:image", "twitter:image:alt"]
problems += [f"missing <meta> {k}" for k in need if not head.meta.get(k)]
if not head.title.strip():
    problems.append("missing <title>")
canonical = head.links.get("canonical", "")
if not canonical.startswith("https://"):
    problems.append("the canonical address must be absolute https")
site = canonical if canonical.endswith("/") else canonical + "/"
image = head.meta.get("og:image", "")
if not image.startswith(canonical or "https://"):
    problems.append(f"og:image {image} is not under the canonical address {canonical}")
if head.meta.get("twitter:image") != image:
    problems.append("twitter:image differs from og:image")
try:
    data = json.loads("".join(head.ld))
    if data.get("@type") != "WebApplication" or data.get("url") != canonical:
        problems.append("structured data: expected a WebApplication at the canonical address")
except ValueError as err:
    problems.append(f"structured data is not valid JSON: {err}")

# the share card of every page that has one: there, with the size the page declares, and small
weighed = set()
for name in ("index.html", "app.html", "about.html", "settings.html"):
    page = head if name == "index.html" else read(ROOT / name)
    image = page.meta.get("og:image", "")
    if not image:
        continue
    card = ROOT / unquote(image[len(site):]) if image.startswith(site) else None
    if not card or not card.is_file():
        problems.append(f"{name}: the share card {card or image} does not exist (make it: python3 scripts/make_og_card.py)")
        continue
    from PIL import Image
    with Image.open(card) as im:
        size = im.size
    declared = (int(page.meta.get("og:image:width") or 0), int(page.meta.get("og:image:height") or 0))
    if size != declared:
        problems.append(f"{name}: the card is {size[0]} x {size[1]}, but the page says {declared[0]} x {declared[1]}")
    if card.stat().st_size > 300 * 1024 and card not in weighed:
        problems.append(f"the share card {card.relative_to(ROOT)} is {card.stat().st_size // 1024} KB: WhatsApp skips previews over 300 KB")
    weighed.add(card)

# the grown-ups' settings: nothing there for a search
if "noindex" not in read(ROOT / "settings.html").meta.get("robots", ""):
    problems.append('settings.html: <meta name="robots"> should say noindex')

# the list pages and sitemap.xml, written by scripts/build_data.py (scripts/catalogue.py)
for slug in LISTS:
    path = ROOT / slug / "index.html"
    if not path.is_file():
        problems.append(f"{slug}/index.html is missing: run python3 scripts/build_data.py")
        continue
    page = read(path)
    if page.links.get("canonical") != f"{site}{slug}/":
        problems.append(f"{slug}: the canonical address should be {site}{slug}/, not {page.links.get('canonical')}")
    if "noindex" in page.meta.get("robots", "") or not page.title.strip() or not page.meta.get("description"):
        problems.append(f"{slug}: needs a title and a description, and must not say noindex")
sitemap = ROOT / "sitemap.xml"
pages = pictures = 0
if not sitemap.is_file():
    problems.append("sitemap.xml is missing: run python3 scripts/build_data.py")
else:
    try:
        urls = [(u.findtext("s:loc", namespaces=NS), [x.text for x in u.findall("i:image/i:loc", NS)])
                for u in ET.fromstring(sitemap.read_bytes()).findall("s:url", NS)]
    except ET.ParseError as err:
        urls = []
        problems.append(f"sitemap.xml is not valid XML: {err}")
    about = read(ROOT / "about.html").links.get("canonical")
    want = [site] + ([about] if about else []) + [f"{site}{slug}/" for slug in LISTS]
    if urls and [loc for loc, _ in urls] != want:
        problems.append(f"sitemap.xml lists {[loc for loc, _ in urls]}, expected {want}")
    for loc, pics in urls:
        if len(pics) > 1000 or len(pics) != len(set(pics)):
            problems.append(f"sitemap.xml: {loc} names {len(pics)} pictures (at most 1000, none twice)")
        gone = [p for p in pics if not (p.startswith(site) and (ROOT / unquote(p[len(site):])).is_file())]
        if gone:
            problems.append(f"sitemap.xml: {loc} names pictures that are not in the app: {gone[:3]}")
    pages, pictures = len(urls), sum(len(p) for _, p in urls)

print(f"title: {head.title.strip()}\nshare card: {head.meta.get('og:image', '')}\ncanonical: {canonical}\n"
      f"sitemap: {pages} pages, {pictures} pictures")
if problems:
    print("PROBLEMS:", *problems, sep="\n  ")
    sys.exit(1)
print("OK: sharing and search information is complete")
