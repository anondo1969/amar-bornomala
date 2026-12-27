#!/usr/bin/env python3
"""Draw the standalone signs ং ঃ ঁ as SVG files for the keyboard and slate.

ং ঃ ঁ are combining marks. When one stands alone, text shapers insert a
dotted-circle placeholder, so the chart would show ◌ং. The app draws these
three from SVG outlines instead (used as CSS masks, so they take the text
colour), which looks the same on every device.

Usage:
    python3 scripts/build_signs.py [path/to/bengali-font.ttf]

The default font is GNU FreeSerif. Rendering glyph outlines into an image is
use of the font in a document, which the FreeFont licence's font exception
allows without placing the output under the GPL.
"""
from __future__ import annotations

import sys
from pathlib import Path

from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "assets/img/signs"
DEFAULT_FONT = "/usr/share/fonts/truetype/freefont/FreeSerif.ttf"

# code point, file name, scale relative to the font's em
SIGNS = [(0x0982, "anusvar", 1.15), (0x0983, "bisorgo", 1.15), (0x0981, "chandrabindu", 1.75)]


def main() -> None:
    font_path = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_FONT
    font = TTFont(font_path)
    cmap = font.getBestCmap()
    glyphs = font.getGlyphSet()
    em = font["head"].unitsPerEm
    OUT.mkdir(parents=True, exist_ok=True)
    for cp, name, scale in SIGNS:
        gname = cmap.get(cp)
        if not gname:
            sys.exit(f"{font_path} has no glyph for U+{cp:04X}")
        bounds_pen = BoundsPen(glyphs)
        glyphs[gname].draw(bounds_pen)
        x0, y0, x1, y1 = bounds_pen.bounds
        pen = SVGPathPen(glyphs)
        glyphs[gname].draw(pen)
        # Centre the glyph in a square em box and scale it about its centre.
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        tx, ty = em / 2 - cx * scale, em / 2 + cy * scale
        svg = (
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {em} {em}">'
            f'<path transform="matrix({scale} 0 0 {-scale} {tx:.1f} {ty:.1f})" d="{pen.getCommands()}"/></svg>\n'
        )
        (OUT / f"{name}.svg").write_text(svg, encoding="utf-8")
        print(f"wrote assets/img/signs/{name}.svg (U+{cp:04X})")


if __name__ == "__main__":
    main()
