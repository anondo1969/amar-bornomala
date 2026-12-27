#!/usr/bin/env python3
"""Five large, original picture cards inside the app's own Nakshi Kantha border.

All five pictures are loaded from letters.json/numbers.json (including number ২),
so adding or changing an image in the app's JSON works here too. This script
NEVER redraws the paintings: it crops/positions the original files in CSS.

Default: মা, চাঁদ, উৎসব, মিঞা, ২ · দুই.

To render in your app repository:
  python -m pip install playwright
  python -m playwright install chromium         # unless system Chromium exists
  python scripts/make_og_card.py

For custom cards:
  python scripts/make_og_card.py --cards c25-4,c39,c36,c10-3,n002

For custom outputs:
  python scripts/make_og_card.py --png /tmp/og-master.png --max-kb 500

Input paths relative to the app root:
  data/letters.json, data/numbers.json
  assets/img/{logo.webp,left-1080.webp,right-1080.webp,
              kantha-frame.svg,kantha-field.svg,kalka-corner.svg}
  assets/img/words/<word image file>
  assets/img/numbers/<number image file>
  assets/fonts/NotoSerifBengali-{Regular,Bold}.{woff2,ttf} if present;
  otherwise local system Noto Serif Bengali when available.

Output: a 1200x630 Open Graph card rendered 1.5x (1800x945) by default.
JPEG is automatically adjusted to honor --max-kb whenever possible.
"""
from __future__ import annotations

import argparse
import base64
import html
import json
import mimetypes
import shutil
import sys
from dataclasses import dataclass
from pathlib import Path

W, H = 1200, 630
DEFAULT_CARDS = 'c25-4,c39,c36,c10-3,n002'
DEFAULT_OUT = 'assets/img/og-card-amar-bornomala-my-personal-bangla-alphabet.jpg'


@dataclass(frozen=True)
class Item:
    id: str
    word: str
    letter: str
    image: str
    kind: str


def find_root(explicit: str | None) -> Path:
    if explicit:
        search = [Path(explicit).expanduser().resolve()]
    else:
        here = Path(__file__).resolve().parent
        search = [here.parent, here, Path.cwd()]
    for root in search:
        if all(any((root / p).is_file() for p in (f'data/{n}.json', f'{n}.json'))
               for n in ('letters', 'numbers')):
            return root
    sys.exit('Missing letters.json or numbers.json; use --root PATH.')


def load(root: Path, name: str) -> list:
    file = next((p for p in (root / f'data/{name}.json', root / f'{name}.json')
                 if p.is_file()), None)
    if file is None:
        sys.exit(f'Missing {name}.json')
    obj = json.loads(file.read_text(encoding='utf-8'))
    if isinstance(obj, dict):
        obj = obj.get(name, [])
    if not isinstance(obj, list):
        sys.exit(f'Expected a JSON list in {file}')
    return obj


def catalog(root: Path) -> dict[str, Item]:
    result: dict[str, Item] = {}
    for group in load(root, 'letters'):
        for i, word in enumerate(group.get('words', [])):
            image = word.get('image')
            if not image:
                continue
            item = Item(word.get('id') or Path(image).stem,
                        word.get('word', ''), group.get('letter', ''), image, 'letter')
            # Some word IDs differ from actual image stems (e.g. c10-2 -> c10-3.webp).
            for key in [item.id, Path(image).stem] + ([group['id']] if i == 0 else []):
                result[key] = item
    for n in load(root, 'numbers'):
        num = int(n['n'])
        item = Item(n.get('id', f'n{num:03d}'), n.get('word', ''),
                    n.get('numeral', ''), n.get('image', ''), 'number')
        for key in (item.id, f'n{num:03d}', str(num), f'{num:03d}', f'number:{num}'):
            result[key] = item
    return result


def locate_art(root: Path, item: Item, extra: Path | None) -> Path:
    path = Path(item.image)
    guesses: list[Path] = []
    if extra is not None:
        guesses += [extra / path, extra / path.name, extra / 'words' / path.name,
                    extra / 'numbers' / path.name]
    guesses += [root / path, root / 'assets/img/words' / path.name,
                root / 'assets/img/numbers' / path.name]
    for guess in guesses:
        for candidate in [guess] + [guess.with_suffix(ext) for ext in ('.webp', '.png', '.jpg', '.jpeg')]:
            if candidate.is_file():
                return candidate.resolve()
    sys.exit(f'Could not find picture {item.image} (card {item.id}); use --pictures DIR.')


def locate_decor(root: Path, extra: Path | None, name: str,
                 override: str | None) -> Path | None:
    if override:
        path = Path(override).expanduser().resolve()
        if not path.is_file():
            sys.exit(f'Asset not found: {path}')
        return path
    candidates: list[Path] = []
    if extra:
        candidates += [extra / name, extra / 'assets/img' / name]
    candidates += [root / 'assets/img' / name, root / name,
                   root / 'assets/img/ui' / name, root / 'assets/img/backgrounds' / name]
    return next((p.resolve() for p in candidates if p.is_file()), None)


def data_url(file: Path | None) -> str:
    if not file:
        return ''
    typ = mimetypes.guess_type(str(file))[0] or 'application/octet-stream'
    return 'data:' + typ + ';base64,' + base64.b64encode(file.read_bytes()).decode('ascii')


def fonts_css(root: Path) -> str:
    local = root / 'assets/fonts'
    system = Path('/usr/share/fonts/truetype/noto')
    faces: list[str] = []
    for weight, label in ((400, 'Regular'), (700, 'Bold')):
        paths = [local / f'NotoSerifBengali-{label}.woff2',
                 local / f'NotoSerifBengali-{label}.ttf',
                 system / f'NotoSerifBengali-{label}.ttf']
        match = next((p for p in paths if p.is_file()), None)
        if match:
            faces.append('@font-face{font-family:"ExactNotoSerifBengali";'
                         f'src:url("{data_url(match)}");font-style:normal;'
                         f'font-weight:{weight};font-display:block;}}')
    return '\n'.join(faces)


def make_html(root: Path, cards: list[Item], paintings: list[Path],
              art: dict, args: argparse.Namespace) -> str:
    children = []
    for item, image in zip(cards, paintings):
        is_mia = item.word == 'মিঞা'
        is_number = item.kind == 'number'
        label = (f'<span class="num">{html.escape(item.letter)}</span>'
                 f'<span class="separator"> · </span>{html.escape(item.word)}'
                 if is_number else html.escape(item.word))
        # Use a semantic class to ensure the special crop is reusable.
        classes = 'picture-card' + (' crop-mia' if is_mia else '')
        children.append(f'''<article class="{classes}" data-id="{html.escape(item.id)}">
          <div class="inner">
            <div class="painting"><img alt="{html.escape(item.word, quote=True)}"
                  src="{data_url(image)}"></div>
            <div class="word">{label}</div>
          </div>
        </article>''')
    logo = ('<div class="app-logo"><img src="' + data_url(art['logo']) +
            '" alt="আমার বর্ণমালা অ্যাপের লোগো"></div>') if art.get('logo') else ''
    corners = ('<div class="corner tl"></div><div class="corner tr"></div>'
               '<div class="corner bl"></div><div class="corner br"></div>') if art.get('corner') else ''
    footer = '<span class="credit">' + html.escape(args.credit) + '</span>'
    if args.email:
        footer += '<span class="sep">•</span><span>' + html.escape(args.email) + '</span>'
    if args.linkedin:
        footer += '<span class="sep">•</span><span>' + html.escape(args.linkedin) + '</span>'

    css = r'''
*{box-sizing:border-box}
html,body{margin:0;width:1200px;height:630px;overflow:hidden}
:root{--ink:#243b31;--forest:#243c32;--cream:#fbf1dd;--gold:#e9c879;--bn:"ExactNotoSerifBengali","Noto Serif Bengali",serif}
body{position:relative;background:var(--cream);font-family:var(--bn);color:var(--ink)}
/* Real Bangladesh watercolors, gracefully faded. The app's quilt pattern remains visible. */
.scenery{position:absolute;inset:0;z-index:0;pointer-events:none;overflow:hidden}
.scenery .side{position:absolute;top:0;height:630px;width:660px;background-size:cover;background-repeat:no-repeat;filter:brightness(.79) saturate(.67) contrast(.88);opacity:var(--bg-opacity)}
.scenery .left{left:0;background-image:url("__LEFT__");background-position:left 46%;-webkit-mask-image:linear-gradient(90deg,#000 0%,#000 31%,transparent 96%)}
.scenery .right{right:0;background-image:url("__RIGHT__");background-position:right 46%;-webkit-mask-image:linear-gradient(270deg,#000 0%,#000 31%,transparent 96%)}
.scenery::after{content:"";position:absolute;inset:0;background:linear-gradient(180deg,rgba(255,247,227,.22),rgba(255,246,226,.16) 40%,rgba(255,246,226,.30));}
.quilt{position:absolute;inset:0;z-index:1;background-image:url("__FIELD__");background-size:196px 196px;opacity:.32;pointer-events:none}
/* Authentic fish-and-vine embroidery supplied with the app; not newly invented flowers. */
.kantha-border{position:absolute;z-index:25;inset:0;border:27px solid transparent;border-image:url("__FRAME__") 128 / 27px round;pointer-events:none}
.corner{position:absolute;z-index:26;width:46px;height:46px;background:url("__CORNER__") center/contain no-repeat;pointer-events:none}
.corner.tl{top:19px;left:19px}.corner.tr{top:19px;right:19px;transform:scaleX(-1)}
.corner.bl{bottom:19px;left:19px;transform:scaleY(-1)}.corner.br{bottom:19px;right:19px;transform:scale(-1)}
/* Calm, large masthead. */
.app-logo{position:absolute;z-index:10;top:43px;left:45px;width:99px;height:99px;border-radius:50%;padding:4px;background:#fff9e9;box-shadow:0 0 0 2px #aa804b,0 5px 13px #58432b35;overflow:hidden}
.app-logo img{display:block;width:100%;height:100%;object-fit:cover;border-radius:50%}
.masthead{position:absolute;z-index:10;top:28px;left:159px;white-space:nowrap;text-shadow:0 0 17px rgba(255,250,235,.9)}
.masthead h1{margin:0;color:#243e31;font-family:var(--bn);font-size:67px;font-weight:700;line-height:1.26;letter-spacing:-.45px}
.masthead .english{font:italic 700 25px/1.05 Georgia,serif;color:#744781;margin:-2px 0 0 6px}
.feature-badge{z-index:10;position:absolute;right:52px;top:52px;min-width:298px;border:2px solid #c9b481;background:rgba(255,249,233,.9);border-radius:20px;text-align:center;padding:10px 16px 8px;box-shadow:0 3px 11px #5f45301f}
.feature-badge .big{font:700 23px/1.35 var(--bn);color:#283d33;white-space:nowrap}
.feature-badge .small{font:700 17px/1.35 var(--bn);color:#66513e;white-space:nowrap}
/* The large originals are the attraction. We use a tall view of each square painting;
   মিঞা is specifically zoomed towards the TOP HALF of his original artwork. */
.gallery{position:absolute;z-index:11;left:34px;top:153px;width:1132px;display:grid;grid-template-columns:repeat(__COUNT__,minmax(0,1fr));gap:8px}
.picture-card{--stitch:#e5b873;position:relative;min-width:0;padding:5px;border-radius:16px;background:linear-gradient(115deg,#936438,#b08350 35%,#875b32 82%);box-shadow:0 3px 0 #704a2a,0 8px 14px #342f2845}
.picture-card:nth-child(1){--stitch:#dfaa91}.picture-card:nth-child(2){--stitch:#a5cbe7}.picture-card:nth-child(3){--stitch:#ebca87}.picture-card:nth-child(4){--stitch:#a6c9a2}.picture-card:nth-child(5){--stitch:#8cc9cc}
.picture-card::after{content:"";position:absolute;inset:3px;border-radius:14px;border:1.5px dashed var(--stitch);pointer-events:none}
.inner{padding:4px 4px 0;border-radius:12px;background:#243b31;overflow:hidden;box-shadow:inset 0 0 0 1px #142920}
.painting{height:286px;width:100%;overflow:hidden;border-radius:9px;border:2px solid #fef4df;background:#d7e4d2;box-shadow:0 0 0 1px #7b927b;position:relative}
.painting img{width:100%;height:100%;object-fit:cover;object-position:center center;display:block}
.crop-mia .painting img{object-position:center top;transform:scale(__MIA_ZOOM__);transform-origin:center top}
.word{display:flex;height:46px;align-items:center;justify-content:center;white-space:nowrap;color:#fff9e8;text-shadow:0 1px 1px #16261b;font:700 34px/1.1 var(--bn)}
.word .num{color:#f8d27d;font-size:37px}
.word .separator{font-size:20px;color:#d3dbd4;margin:0 6px;font-family:Georgia,serif}
/* Giant legible website callout plus a separate, larger footer. */
.url-bar{z-index:15;position:absolute;left:144px;right:144px;top:506px;height:55px;border-radius:19px;border:3px solid #edd089;background:#234c3c;display:flex;align-items:center;justify-content:center;box-shadow:0 4px 0 #9c7949,0 8px 16px #46382e3b}
.url-bar::before{content:"";position:absolute;inset:6px;border-radius:12px;border:1.3px dashed #eccc7d}
.url-bar .address{font:700 46px/.99 Arial,DejaVu Sans,sans-serif;color:#fff8e9;letter-spacing:.5px;text-shadow:0 2px 1px #183b2d}
.footer{position:absolute;z-index:16;left:62px;right:62px;top:572px;height:35px;padding:0 10px;display:flex;align-items:center;justify-content:center;gap:12px;border-radius:13px;background:rgba(255,250,238,.93);border:1px solid #d4c19b;box-shadow:0 3px 8px #554b3728;color:#293e35;font:700 18px/1.15 Arial,DejaVu Sans,sans-serif;white-space:nowrap}
.footer .credit{color:#25503f}.footer .sep{font-size:18px;color:#b88b47}
'''
    for token, val in {
        '__LEFT__': data_url(art.get('left')),
        '__RIGHT__': data_url(art.get('right')),
        '__FIELD__': data_url(art.get('field')),
        '__FRAME__': data_url(art.get('frame')),
        '__CORNER__': data_url(art.get('corner')),
        '__COUNT__': str(len(cards)),
        '__MIA_ZOOM__': str(args.mia_zoom),
    }.items():
        css = css.replace(token, val)
    return f'''<!doctype html><html lang="bn"><head><meta charset="utf-8">
<meta name="viewport" content="width=1200"><style>
{fonts_css(root)}\n{css}</style></head>
<body style="--bg-opacity:{args.bg_opacity}">
<div class="scenery"><div class="side left"></div><div class="side right"></div></div>
<div class="quilt"></div>
{logo}
<header class="masthead"><h1>আমার বর্ণমালা</h1><div class="english">My Bangla Alphabet</div></header>
<div class="feature-badge"><div class="big">৫০টি বর্ণ • ১–১০০ সংখ্যা</div>
<div class="small">নিজের ছবিতে, নিজের কণ্ঠে</div></div>
<main class="gallery">{''.join(children)}</main>
<div class="url-bar"><span class="address">{html.escape(args.url)}</span></div>
<footer class="footer">{footer}</footer>
<div class="kantha-border"></div>{corners}
</body></html>'''


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--root', help='Root folder containing data/letters.json and data/numbers.json')
    ap.add_argument('--cards', default=DEFAULT_CARDS,
                    help='3 to 5 card IDs, including n001..n100 for number cards')
    ap.add_argument('--pictures', help='Another folder containing the pictures/decorations')
    ap.add_argument('--logo', help='Override logo.webp')
    ap.add_argument('--scenery-left', help='Override background left-1080.webp')
    ap.add_argument('--scenery-right', help='Override background right-1080.webp')
    ap.add_argument('--kantha-frame', help='Override kantha-frame.svg')
    ap.add_argument('--kantha-field', help='Override kantha-field.svg')
    ap.add_argument('--kantha-corner', help='Override kalka-corner.svg')
    ap.add_argument('--mia-zoom', type=float, default=1.85,
                    help='Mia portrait zoom, keeping the top half prominent (default 1.85)')
    ap.add_argument('--bg-opacity', type=float, default=.52,
                    help='Background watercolor opacity, 0..1 (default .52)')
    ap.add_argument('--url', default='mahbub.se/primer')
    ap.add_argument('--credit', default='Mahbub Ul Alam')
    ap.add_argument('--email', default='mahbub.ul.alam.anondo@gmail.com')
    ap.add_argument('--linkedin', default='linkedin.com/in/anondo')
    ap.add_argument('--out', default=DEFAULT_OUT)
    ap.add_argument('--png', help='Optional high-resolution PNG master output')
    ap.add_argument('--html', help='Optional self-contained HTML preview')
    ap.add_argument('--scale', type=float, default=1.5,
                    help='Raster export multiplier (default 1.5 = 1800 x 945)')
    ap.add_argument('--max-kb', type=int, default=480, help='JPEG target size KiB (default 480, below 500 KB)')
    ap.add_argument('--quality', type=int, default=90, help='Starting JPEG quality')
    args = ap.parse_args()
    if not 0 <= args.bg_opacity <= 1:
        sys.exit('Background opacity must be between 0 and 1.')
    if not 1 <= args.mia_zoom <= 2.5:
        sys.exit('Mia zoom must be between 1 and 2.5.')
    root = find_root(args.root)
    wanted = [x.strip() for x in args.cards.split(',') if x.strip()]
    library = catalog(root)
    if len(wanted) not in (3, 4, 5) or any(x not in library for x in wanted):
        sys.exit('Use 3 to 5 valid IDs, e.g. --cards c25-4,c39,c36,c10-3,n002')
    cards = [library[x] for x in wanted]
    extra = Path(args.pictures).expanduser().resolve() if args.pictures else None
    images = [locate_art(root, item, extra) for item in cards]
    decor = {
        'logo': locate_decor(root, extra, 'logo.webp', args.logo),
        'left': locate_decor(root, extra, 'left-1080.webp', args.scenery_left),
        'right': locate_decor(root, extra, 'right-1080.webp', args.scenery_right),
        'frame': locate_decor(root, extra, 'kantha-frame.svg', args.kantha_frame),
        'field': locate_decor(root, extra, 'kantha-field.svg', args.kantha_field),
        'corner': locate_decor(root, extra, 'kalka-corner.svg', args.kantha_corner),
    }
    markup = make_html(root, cards, images, decor, args)
    if args.html:
        file = Path(args.html).expanduser().resolve()
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(markup, encoding='utf-8')
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        sys.exit('Playwright missing. Run: python -m pip install playwright')
    with sync_playwright() as pw:
        path = (shutil.which('chromium') or shutil.which('google-chrome') or
                shutil.which('chromium-browser'))
        options = {'headless': True}
        if path:
            options.update(executable_path=path, args=['--no-sandbox', '--disable-dev-shm-usage'])
        browser = pw.chromium.launch(**options)
        page = browser.new_page(viewport={'width': W, 'height': H}, device_scale_factor=args.scale)
        page.set_content(markup, wait_until='load')
        page.evaluate('document.fonts.ready')
        page.wait_for_timeout(250)
        # Catch invisible/failed source images instead of silently making blank cards.
        broken = page.eval_on_selector_all('.painting img, .app-logo img',
            '(els) => els.filter(x => !x.complete || !x.naturalWidth).map(x => x.alt)')
        if broken:
            sys.exit(f'Image could not load: {broken}')
        target = Path(args.out).expanduser().resolve()
        target.parent.mkdir(parents=True, exist_ok=True)
        if args.png:
            png = Path(args.png).expanduser().resolve()
            png.parent.mkdir(parents=True, exist_ok=True)
            page.screenshot(path=str(png), type='png')
        quality = max(35, min(99, args.quality))
        while True:
            page.screenshot(path=str(target), type='jpeg', quality=quality)
            if target.stat().st_size <= args.max_kb * 1024 or quality <= 35:
                break
            quality -= 3
        browser.close()
    print('Cards: ' + ' | '.join(f'{it.word} ({im.name})' for it, im in zip(cards, images)))
    print(f'{target}: {W*args.scale:.0f} x {H*args.scale:.0f}px, '
          f'{target.stat().st_size / 1024:.1f} KiB JPEG (quality {quality})')
    if target.stat().st_size > args.max_kb * 1024:
        print('Note: minimum quality still exceeds --max-kb; use smaller --scale.')


if __name__ == '__main__':
    main()
