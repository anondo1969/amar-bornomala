#!/usr/bin/env python3
"""Make a family's recordings the app's stock voice.

Record everything in the app (settings → কণ্ঠ → কণ্ঠ-স্টুডিও), export a
backup, then run:

    python3 scripts/voice_from_backup.py amar-borno-mala-backup-YYYY-MM-DD.zip

Every recording of a stock item (letter names, stock words, spellings,
numbers, prompts, sign names) replaces the matching file in assets/audio/;
a recording of a rhyme's verse becomes that verse's voice in
assets/rhymes/<rhyme>/ (the verse then no longer plays the chime).
Recordings of your own added words stay personal and are skipped. The clips
are converted to AAC with even loudness, and data/letters.json is rebuilt.
Accepts backups from app v6 and v7. Needs ffmpeg.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SIGN_FILES = {"sign-aa": "aa", "sign-i": "i", "sign-ii": "ii", "sign-u": "u", "sign-uu": "uu", "sign-ri": "ri",
              "sign-e": "e", "sign-oi": "oi", "sign-o": "o", "sign-ou": "ou", "sign-hasanta": "hasanta"}
UI_KEYS = {"listen-touch", "spell", "well-done", "try-again", "again"}
CLEAN = "loudnorm=I=-18:TP=-2:LRA=7"


def targets(manifest: dict) -> list[tuple[str, str]]:
    """(file inside the ZIP, target path under assets/) pairs."""
    out = []
    ref = lambda entry: entry.get("file") if isinstance(entry, dict) else None  # noqa: E731
    version = int(manifest.get("version") or 1)
    for card in manifest.get("cards", []):
        cid = str(card.get("id", ""))
        if re.fullmatch(r"r\d{2,3}-\d{2,3}", cid):           # a verse of a rhyme (ছড়া): in its rhyme's folder
            if f := ref(card.get("audio")):
                out.append((f, f"rhymes/{cid.split('-')[0]}/{cid}.m4a"))
            continue
        if cid.startswith("n") and cid[1:].isdigit():
            f = ref(card.get("audio")) or ref(card.get("numberAudioBlob"))
            if f and not card.get("word"):
                out.append((f, f"audio/numbers/{cid[1:]}.m4a"))
            continue
        if f := ref(card.get("letterAudio")) or ref(card.get("letterAudioBlob")):
            out.append((f, f"audio/letters/{cid}.m4a"))
        if version <= 6 or manifest.get("format") == "okkh-backup":
            if "word" not in card:  # a changed word is personal
                if f := ref(card.get("wordAudioBlob")):
                    out.append((f, f"audio/words/{cid}.m4a"))
                if f := ref(card.get("spellingAudioBlob")):
                    out.append((f, f"audio/spelling/{cid}.m4a"))
            continue
        for wid, media in (card.get("words") or {}).items():
            stem = cid if wid == f"{cid}-1" else wid
            if f := ref(media.get("audio")):
                out.append((f, f"audio/words/{stem}.m4a"))
            if f := ref(media.get("spelling")):
                out.append((f, f"audio/spelling/{stem}.m4a"))
    for key, entry in (manifest.get("clips") or manifest.get("uiAudio") or {}).items():
        if (f := ref(entry)) and key in UI_KEYS:
            out.append((f, f"audio/ui/{key}.m4a"))
        elif f and key in SIGN_FILES:
            out.append((f, f"audio/signs/{SIGN_FILES[key]}.m4a"))
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("backup", type=Path)
    ap.add_argument("--root", type=Path, default=ROOT, help="app folder (default: this repo)")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    with zipfile.ZipFile(a.backup) as z:
        names = set(z.namelist())
        manifest_name = "customization.json" if "customization.json" in names else "manifest.json"
        manifest = json.loads(z.read(manifest_name).decode("utf-8"))
        if manifest.get("format") not in ("amar-borno-mala-backup", "okkh-backup"):
            sys.exit("this is not an আমার বর্ণমালা backup")
        pairs = [(src, dst) for src, dst in targets(manifest) if src in names]
        print(f"{len(pairs)} recording(s) to use as stock voice")
        if a.dry_run:
            for src, dst in pairs:
                print(f"  {src} → assets/{dst}")
            return
        with tempfile.TemporaryDirectory() as tmp:
            for src, dst in pairs:
                raw = Path(tmp) / Path(src).name
                raw.write_bytes(z.read(src))
                out = a.root / "assets" / dst
                out.parent.mkdir(parents=True, exist_ok=True)
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(raw), "-af", CLEAN, "-ac", "1", "-ar", "24000",
                                "-c:a", "aac", "-b:a", "64k", str(out)], check=True)
    subprocess.run([sys.executable, str(a.root / "scripts/build_data.py")], check=True)
    print("done. Bump VERSION in sw.js so installed copies fetch the new voice.")


if __name__ == "__main__":
    main()
