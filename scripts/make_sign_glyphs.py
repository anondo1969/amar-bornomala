#!/usr/bin/env python3
"""Draw the spelling signs as standalone SVG glyphs, without the dotted circle.

A কার, ফলা, রেফ or হসন্ত written alone is shown by browsers on a dotted circle (◌).
This takes each sign's real shape from the app's font (Noto Serif Bengali): the
vowel signs and হসন্ত directly, রেফ from the font's `rphf` substitution, the ফলা
from `blwf`/`pstf` (below-base and post-base forms), and ো/ৌ as their two parts
side by side. It writes data/sign-glyphs.json with one SVG path per sign (js/spelling.js loads it).

    python3 scripts/fetch_font.py            # if the font is not downloaded yet
    python3 scripts/make_sign_glyphs.py [path/to/NotoSerifBengali-Regular.ttf]
"""
import json
import sys
from pathlib import Path

from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parents[1]
CANDIDATES = [ROOT / "assets/fonts/NotoSerifBengali-Regular.ttf", Path("/tmp/fontout/NotoSerifBengali-Regular.ttf")]


def lookups(font, tag):
    """Ligature substitutions of one GSUB feature: tuple of input glyphs → output glyph."""
    gsub = font["GSUB"].table
    out = {}
    for rec in gsub.FeatureList.FeatureRecord:
        if rec.FeatureTag != tag:
            continue
        for i in rec.Feature.LookupListIndex:
            lk = gsub.LookupList.Lookup[i]
            for st in lk.SubTable:
                st = getattr(st, "ExtSubTable", st)
                if getattr(st, "ligatures", None):
                    for first, ligs in st.ligatures.items():
                        for lig in ligs:
                            out[(first, *lig.Component)] = lig.LigGlyph
                if getattr(st, "mapping", None):
                    for a, b in st.mapping.items():
                        out[(a,)] = b
    return out


def main():
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else next((p for p in CANDIDATES if p.exists()), None)
    if not path or not path.exists():
        sys.exit("Font not found: run scripts/fetch_font.py or give the path to NotoSerifBengali-Regular.ttf")
    font = TTFont(path)
    cmap, gs = font.getBestCmap(), font.getGlyphSet()
    g = lambda cp: cmap[cp]  # noqa: E731
    virama, ra = g(0x09CD), g(0x09B0)
    rphf, blwf, pstf = lookups(font, "rphf"), lookups(font, "blwf"), lookups(font, "pstf")

    def below(cons):
        """A ফলা: the font's below-base or post-base form of virama + consonant. ম, ল, ন and ণ
        have none (they only occur inside conjunct shapes), so they are the consonant drawn at
        subscript size, the way they look under another letter."""
        for table in (pstf, blwf):
            for key in ((virama, g(cons)), (g(cons), virama)):
                if key in table:
                    return table[key]
        return ("small", g(cons))

    reph = rphf.get((ra, virama)) or rphf.get((virama, ra))
    parts = {  # key → glyphs drawn left to right (ো and ৌ are two pieces)
        "aa": [g(0x09BE)], "i": [g(0x09BF)], "ii": [g(0x09C0)], "u": [g(0x09C1)], "uu": [g(0x09C2)],
        "ri": [g(0x09C3)], "e": [g(0x09C7)], "oi": [g(0x09C8)], "o": [g(0x09C7), g(0x09BE)], "ou": [g(0x09C7), g(0x09D7)],
        "hasanta": [virama], "reph": [reph],
        "ja-phola": [below(0x09AF)], "ra-phola": [below(0x09B0)], "ba-phola": [below(0x09AC)], "ma-phola": [below(0x09AE)],
        "la-phola": [below(0x09B2)], "na-phola": [below(0x09A8)], "nna-phola": [below(0x09A3)],
    }
    GAP = 40                                   # font units between the two pieces of ো and ৌ
    SMALL = 0.62                               # subscript size for ম, ল, ন and ণ as ফলা
    glyphs = {}
    for key, names in parts.items():
        pen = SVGPathPen(gs)
        x = 0
        box = None
        for name in names:
            scale = 1.0
            if isinstance(name, tuple):          # ("small", consonant): a subscript-size letter
                scale, name = SMALL, name[1]
            bp = BoundsPen(gs)
            gs[name].draw(bp)
            if not bp.bounds:
                continue
            x0, y0, x1, y1 = (v * scale for v in bp.bounds)
            dx = x - x0                         # place each piece by its ink, not its advance (marks have none)
            gs[name].draw(TransformPen(pen, (scale, 0, 0, -scale, dx, 0)))
            b = (x0 + dx, -y1, x1 + dx, -y0)
            box = b if box is None else (min(box[0], b[0]), min(box[1], b[1]), max(box[2], b[2]), max(box[3], b[3]))
            x = b[2] + GAP
        pad = 60
        vb = [round(box[0] - pad), round(box[1] - pad), round(box[2] - box[0] + 2 * pad), round(box[3] - box[1] + 2 * pad)]
        if any(isinstance(n, tuple) for n in names):   # a subscript letter: full-letter box, glyph at the bottom
            h_full = (box[3] - box[1]) / SMALL
            w_full = max((box[2] - box[0]) / SMALL, h_full * 0.8)
            vb = [round((box[0] + box[2]) / 2 - w_full / 2 - pad), round(box[3] - h_full - pad), round(w_full + 2 * pad), round(h_full + 2 * pad)]
        d = pen.getCommands()
        glyphs[key] = {"d": " ".join(f"{float(t):.0f}" if t.replace('.', '', 1).replace('-', '', 1).isdigit() else t for t in d.replace("M", " M ").replace("L", " L ").replace("Q", " Q ").replace("C", " C ").replace("Z", " Z ").split()), "vb": vb}
    out = ROOT / "data/sign-glyphs.json"
    out.write_text(json.dumps(glyphs, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{len(glyphs)} sign glyphs from {path.name} → data/sign-glyphs.json ({out.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
