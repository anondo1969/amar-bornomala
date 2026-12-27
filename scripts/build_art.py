#!/usr/bin/env python3
"""Draw the stock identity picture (a child holding a slate with chalk অ) and the app icons.

The অ on the slate is the glyph outline from GNU FreeSerif, embedded as a
path so the picture looks the same on every device (FreeFont's font
exception covers embedding glyphs in documents). PNG icons are rendered with
Playwright/Chromium.

    python3 scripts/build_art.py
"""
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen

ROOT = Path(__file__).resolve().parents[1]
FONT = "/usr/share/fonts/truetype/freefont/FreeSerif.ttf"


def glyph_path(ch: str, box: tuple[float, float, float, float]) -> str:
    """Outline of `ch`, scaled and centred into box (x, y, w, h), in SVG coordinates."""
    font = TTFont(FONT)
    gs = font.getGlyphSet()
    name = font.getBestCmap()[ord(ch)]
    from fontTools.pens.boundsPen import BoundsPen
    bp = BoundsPen(gs)
    gs[name].draw(bp)
    x0, y0, x1, y1 = bp.bounds
    x, y, w, h = box
    s = min(w / (x1 - x0), h / (y1 - y0))
    dx = x + (w - (x1 - x0) * s) / 2 - x0 * s
    dy = y + (h - (y1 - y0) * s) / 2 + y1 * s
    pen = SVGPathPen(gs)
    gs[name].draw(TransformPen(pen, (s, 0, 0, -s, dx, dy)))
    return pen.getCommands()


def child_svg(background: bool = True) -> str:
    letter = glyph_path("অ", (96, 164, 48, 42))
    bg = ('<circle cx="120" cy="120" r="118" fill="#F6E7C6"/>'
          '<circle cx="120" cy="120" r="118" fill="none" stroke="#E7CF9E" stroke-width="3"/>') if background else ""
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 240 240" role="img" aria-label="স্লেটে অ লিখছে একটি শিশু">
  <defs>
    <clipPath id="c"><circle cx="120" cy="120" r="118"/></clipPath>
    <linearGradient id="wood" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#B98249"/><stop offset="1" stop-color="#94602F"/></linearGradient>
    <linearGradient id="board" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#33453C"/><stop offset="1" stop-color="#223029"/></linearGradient>
  </defs>
  {bg}
  <g clip-path="url(#c)">
    <path d="M52 250c2-52 30-84 68-84s66 32 68 84z" fill="#2F7E6C"/>
    <path d="M98 168c6 10 14 15 22 15s16-5 22-15" fill="none" stroke="#F3E3BF" stroke-width="5" stroke-linecap="round"/>
    <rect x="110" y="140" width="20" height="26" rx="8" fill="#DDA27A"/>
    <ellipse cx="120" cy="92" rx="52" ry="50" fill="#3A281D"/>
    <circle cx="72" cy="100" r="10" fill="#DDA27A"/>
    <circle cx="168" cy="100" r="10" fill="#DDA27A"/>
    <ellipse cx="120" cy="100" rx="45" ry="44" fill="#E9B48C"/>
    <path d="M74 94c-2-34 22-52 48-52 28 0 48 20 46 50-10-12-24-20-40-20 2-6-4-12-12-10-10 2-18 10-22 20-8 0-14 4-20 12z" fill="#3A281D"/>
    <path d="M121 43c-3-9 5-15 12-11" fill="none" stroke="#3A281D" stroke-width="5" stroke-linecap="round"/>
    <path d="M95 89q8-5 16 0M129 89q8-5 16 0" fill="none" stroke="#3A281D" stroke-width="3" stroke-linecap="round"/>
    <ellipse cx="104" cy="102" rx="5" ry="6.5" fill="#2B211B"/>
    <ellipse cx="136" cy="102" rx="5" ry="6.5" fill="#2B211B"/>
    <circle cx="106" cy="99.5" r="1.8" fill="#fff"/>
    <circle cx="138" cy="99.5" r="1.8" fill="#fff"/>
    <circle cx="94" cy="116" r="8" fill="#F29A86" opacity=".55"/>
    <circle cx="146" cy="116" r="8" fill="#F29A86" opacity=".55"/>
    <path d="M110 121q10 11 20 0" fill="#9E3F31" stroke="#8A3528" stroke-width="2.5" stroke-linejoin="round"/>
    <rect x="62" y="150" width="116" height="86" rx="10" fill="url(#wood)"/>
    <rect x="71" y="159" width="98" height="68" rx="5" fill="url(#board)"/>
    <path d="M80 218c10-3 18 2 28-1" fill="none" stroke="#F3F0E6" stroke-width="2" stroke-linecap="round" opacity=".35"/>
    <path d="{letter}" fill="#F3F0E6"/>
    <path d="M148 172l8-6" stroke="#F4D06F" stroke-width="3" stroke-linecap="round"/>
    <circle cx="64" cy="186" r="12" fill="#E9B48C"/>
    <circle cx="176" cy="186" r="12" fill="#E9B48C"/>
    <path d="M58 180q6-4 12 0M170 180q6-4 12 0" fill="none" stroke="#D0916B" stroke-width="2" stroke-linecap="round"/>
  </g>
</svg>
'''


def icon_svg(maskable: bool = False) -> str:
    """Square app icon: the slate with chalk অ on a wooden frame."""
    pad = 70 if maskable else 36
    inner = 512 - 2 * pad
    letter = glyph_path("অ", (pad + inner * 0.22, pad + inner * 0.18, inner * 0.56, inner * 0.56))
    radius = 0 if maskable else 112
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512">
  <rect width="512" height="512" rx="{radius}" fill="#A56F3E"/>
  <rect x="{pad - 14}" y="{pad - 14}" width="{inner + 28}" height="{inner + 28}" rx="{max(0, radius - 30)}" fill="#8E5C2E"/>
  <rect x="{pad}" y="{pad}" width="{inner}" height="{inner}" rx="{max(0, radius - 44)}" fill="#27352F"/>
  <path d="{letter}" fill="#F3F0E6"/>
  <path d="M{pad + inner * 0.2} {pad + inner * 0.86}h{inner * 0.6}" stroke="#F4D06F" stroke-width="{inner * 0.03}" stroke-linecap="round" opacity=".9"/>
</svg>
'''


def main() -> None:
    (ROOT / "assets/img/stock-child.svg").write_text(child_svg(), encoding="utf-8")
    (ROOT / "assets/icons/icon-maskable.svg").write_text(icon_svg(maskable=True), encoding="utf-8")
    try:
        import asyncio
        from playwright.async_api import async_playwright
    except ImportError:
        print("SVGs written; install Playwright to render the PNG icons")
        return

    async def render():
        async with async_playwright() as p:
            b = await p.chromium.launch()
            for src, out, size in [("icon-192.png", 192), ("icon-512.png", 512),
                                   ("icon-maskable.svg", "icon-maskable-512.png", 512), ("apple-touch-icon.png", 180)]:
                page = await b.new_page(viewport={"width": size, "height": size})
                svg = (ROOT / "assets/icons" / src).read_text(encoding="utf-8")
                await page.set_content(f'<html><body style="margin:0;background:transparent">{svg.replace("<svg ", f"<svg width={size} height={size} ", 1)}</body></html>')
                await page.screenshot(path=str(ROOT / "assets/icons" / out), omit_background=True)
                await page.close()
            await b.close()
    asyncio.run(render())
    print("wrote stock-child.svg, icon-maskable.svg and PNG icons")


if __name__ == "__main__":
    main()
