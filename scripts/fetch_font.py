#!/usr/bin/env python3
"""Put Noto Serif Bengali (Regular and Bold) into assets/fonts/.

Downloads the official hinted TTFs from the Noto project, keeps only the
Bangla part (smaller file, same shaping), and writes WOFF2 when the brotli
module is installed, TTF otherwise. Also fetches the SIL Open Font License.

    pip install fonttools brotli
    python3 scripts/fetch_font.py

Already downloaded the family from Google Fonts or the Noto site? Point the
script at the zip, a folder, or the .ttf files instead of downloading:

    python3 scripts/fetch_font.py --from ~/Downloads/Noto_Serif_Bengali.zip

Sources (official):
  https://notofonts.github.io/bengali/        (Noto project, all formats)
  https://fonts.google.com/noto/specimen/Noto+Serif+Bengali
"""
from __future__ import annotations

import argparse
import io
import sys
import urllib.request
import zipfile
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parents[1]
BASE = "https://notofonts.github.io/bengali/fonts/NotoSerifBengali/hinted/ttf/"
WEIGHTS = {"Regular": 400, "Bold": 700}
LICENSE_URLS = [
    "https://raw.githubusercontent.com/notofonts/bengali/main/OFL.txt",
    "https://raw.githubusercontent.com/google/fonts/main/ofl/notoserifbengali/OFL.txt",
]
# Bangla block, dandas, ZWNJ/ZWJ, dotted circle, and the space
UNICODES = [*range(0x0980, 0x0A00), 0x0964, 0x0965, 0x200C, 0x200D, 0x25CC, 0x0020, 0x00A0]


def download(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "amar-borno-mala/7.1 font fetch"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def from_variable(data: bytes, weight: int) -> bytes:
    """Make a static instance from the variable font (wght axis; wdth kept at 100)."""
    from fontTools.varLib import instancer
    font = TTFont(io.BytesIO(data))
    axes = {a.axisTag: a for a in font["fvar"].axes}
    location = {"wght": weight}
    if "wdth" in axes:
        location["wdth"] = 100
    out = io.BytesIO()
    instancer.instantiateVariableFont(font, location, inplace=False).save(out)
    return out.getvalue()


def local_sources(path: Path) -> dict[str, bytes]:
    """Find Regular and Bold (or the variable font) in a zip, a folder or files."""
    files: dict[str, bytes] = {}
    if path.suffix.lower() == ".zip":
        with zipfile.ZipFile(path) as z:
            for name in z.namelist():
                files[Path(name).name] = z.read(name)
    elif path.is_dir():
        for f in path.rglob("*.ttf"):
            files[f.name] = f.read_bytes()
    else:
        files[path.name] = path.read_bytes()
    out = {}
    for weight in WEIGHTS:
        for name, data in files.items():
            if name.lower() == f"notoserifbengali-{weight.lower()}.ttf":
                out[weight] = data
    if len(out) < len(WEIGHTS):
        variable = next((d for n, d in files.items() if n.lower().startswith("notoserifbengali") and ("[" in n or "variable" in n.lower())), None)
        if variable:
            for weight, value in WEIGHTS.items():
                out.setdefault(weight, from_variable(variable, value))
    return out


def check(data: bytes, label: str) -> TTFont:
    font = TTFont(io.BytesIO(data))
    cmap = font.getBestCmap() or {}
    if 0x0995 not in cmap or 0x09BE not in cmap:
        sys.exit(f"{label} does not look like a Bangla font (no ক or া)")
    family = font["name"].getDebugName(1) or "?"
    print(f"  {label}: {family}, {len(cmap)} characters")
    return font


def shrink(font: TTFont) -> TTFont:
    opts = subset.Options()
    opts.layout_features = ["*"]        # keep every shaping feature: conjuncts, reph, vowel signs
    opts.name_IDs = ["*"]
    opts.name_languages = ["*"]
    opts.notdef_outline = True
    opts.hinting = True
    opts.drop_tables = []
    sub = subset.Subsetter(options=opts)
    sub.populate(unicodes=UNICODES)
    sub.subset(font)
    return font


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--from", dest="source", type=Path, help="zip, folder or .ttf you already downloaded")
    ap.add_argument("--out", type=Path, default=ROOT / "assets/fonts", help="where to write (default assets/fonts)")
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)

    if args.source:
        sources = local_sources(args.source.expanduser())
        missing = [w for w in WEIGHTS if w not in sources]
        if missing:
            sys.exit(f"could not find {', '.join(missing)} in {args.source}")
    else:
        sources = {}
        for weight in WEIGHTS:
            url = f"{BASE}NotoSerifBengali-{weight}.ttf"
            print(f"downloading {url}")
            sources[weight] = download(url)

    try:
        import brotli  # noqa: F401
        flavor, ext = "woff2", "woff2"
    except ImportError:
        flavor, ext = None, "ttf"
        print("  (brotli not installed: writing TTF; `pip install brotli` for smaller WOFF2)")

    for weight, data in sources.items():
        font = shrink(check(data, weight))
        font.flavor = flavor
        target = args.out / f"NotoSerifBengali-{weight}.{ext}"
        font.save(target)
        print(f"  wrote {target.relative_to(ROOT) if target.is_relative_to(ROOT) else target} ({target.stat().st_size // 1024} KB)")

    license_file = args.out / "OFL.txt"
    if not license_file.exists():
        for url in LICENSE_URLS:
            try:
                license_file.write_bytes(download(url))
                print(f"  wrote {license_file.name} (SIL Open Font License 1.1)")
                break
            except Exception:  # noqa: BLE001
                continue
        else:
            print("  could not download OFL.txt: copy it from the font zip into assets/fonts/ (the licence must travel with the font)")
    print("done. Reload the app; the service worker caches the new files on its next update.")


if __name__ == "__main__":
    main()
