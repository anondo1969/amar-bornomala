#!/usr/bin/env python3
"""Copy the web app (only the files a browser needs) into a folder of another site.

Used to publish the app at mahbub.se/primer: the site's repository gets a primer/
folder with exactly these files, and nothing else of the site changes. See
docs/deploy-mahbub-se.md.

    python3 scripts/build_data.py                     # first: check content, refresh the offline-cache stamp
    python3 scripts/export_web.py ../anon/primer      # then: mirror the web files there

The target folder is made an exact mirror: files that no longer exist in the app are
removed from it. For safety it only ever empties a folder it created itself (marked
with a .primer-export file), or a new/empty one.
"""
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FILES = ["index.html", "app.html", "welcome.html", "settings.html", "about.html", "manifest.webmanifest", "sw.js", "sitemap.xml"]
FOLDERS = ["css", "js", "data", "text", "assets",
           "bangla-alphabet-list", "bangla-number-list", "bangla-rhyme-list"]   # the list pages (build_data.py)
SKIP_NAMES = {"README.txt", ".DS_Store", "Thumbs.db", "extra-words.json"}   # and every .md file: notes, never needed online
OPTIONAL = {"sitemap.xml"}       # build_data.py writes it only when index.html names the site's address
MARK = ".primer-export"


def wanted():
    for name in FILES:
        if name not in OPTIONAL or (ROOT / name).is_file():
            yield ROOT / name
    for folder in FOLDERS:
        for path in sorted((ROOT / folder).rglob("*")):
            if path.is_file() and path.name not in SKIP_NAMES and path.suffix.lower() != ".md" and not path.name.startswith("."):
                yield path


def main():
    if len(sys.argv) != 2:
        sys.exit("usage: python3 scripts/export_web.py <target folder, e.g. ../anon/primer>")
    missing = [name for name in FILES + FOLDERS if not (ROOT / name).exists()]
    if [name for name in missing if name not in OPTIONAL]:
        sys.exit(f"not found: {', '.join(missing)}\n"
                 "Run python3 scripts/build_data.py first: it also writes the list pages and sitemap.xml.")
    target = Path(sys.argv[1]).expanduser().resolve()
    if target == ROOT or ROOT in target.parents or target in ROOT.parents or len(target.parts) < 3:
        sys.exit(f"refusing to export into {target}: choose a folder outside the app, e.g. ../anon/primer")
    if target.exists() and any(target.iterdir()) and not (target / MARK).exists():
        sys.exit(f"{target} has files that were not put there by this script: refusing to overwrite them.\n"
                 "Use an empty or new folder (e.g. ../anon/primer).")
    target.mkdir(parents=True, exist_ok=True)
    keep = set()
    copied = size = 0
    for src in wanted():
        rel = src.relative_to(ROOT)
        dst = target / rel
        keep.add(dst)
        size += src.stat().st_size
        if dst.exists() and dst.stat().st_size == src.stat().st_size and dst.read_bytes() == src.read_bytes():
            continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        copied += 1
    removed = 0
    for path in sorted(target.rglob("*"), reverse=True):
        if path.is_file() and path not in keep and path.name != MARK:
            path.unlink()
            removed += 1
        elif path.is_dir() and not any(path.iterdir()):
            path.rmdir()
    (target / MARK).write_text("Made by scripts/export_web.py of amar-borno-mala. Safe to overwrite with a new export.\n", encoding="utf-8")
    big = [p for p in keep if p.stat().st_size > 25 * 1024 * 1024]
    print(f"{len(keep)} files ({size / 1024 / 1024:.1f} MB) in {target}: {copied} copied, {removed} removed")
    if big:
        print("warning: over 25 MiB (Cloudflare's per-file limit):", *[str(p.relative_to(target)) for p in big], sep="\n  ")
    if missing:
        print("note: exported without sitemap.xml (build_data.py writes it when index.html has a canonical link)")


if __name__ == "__main__":
    main()
