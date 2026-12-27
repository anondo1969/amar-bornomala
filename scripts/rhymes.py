#!/usr/bin/env python3
"""ছড়া (rhymes): add and manage the app's rhymes with one command.

Prepare each rhyme as one folder, anywhere on your computer:

    khokon/
      poem.txt         the title, the author and the verses (one card per verse; see docs/rhymes.md)
      1.png 2.jpg …    one picture per verse, numbered like the verses (any size; png, jpg, webp …)
      1.m4a 2.wav …    optional: a recording per verse (m4a, mp3, wav, ogg …)

Then, from the app's folder:

    python3 scripts/rhymes.py new ~/rhymes/khokon            make that folder, with a poem.txt to fill in
    python3 scripts/rhymes.py add ~/rhymes/khokon            add it as the next rhyme, last in the menu
    python3 scripts/rhymes.py update r02 ~/rhymes/khokon     replace what the folder has: text, pictures, recordings
    python3 scripts/rhymes.py list                           every rhyme: verses, pictures, voices, size
    python3 scripts/rhymes.py move r03 1                     put r03 first in the menu
    python3 scripts/rhymes.py remove r02                     take a rhyme out of the app, with its files
    python3 scripts/rhymes.py check                          look for problems (--fix remakes thumbnails)

add and update convert everything to the app's standard: a picture becomes WebP at its own resolution,
with a small copy for the menu and the settings; a recording becomes AAC like every stock clip. A verse
without a recording plays a short chime (assets/rhymes/placeholder.m4a) until it has one. Each rhyme's
files live in one folder, assets/rhymes/r02/. Then build_data.py runs: it writes data/rhymes.json and
gives the offline copy a new version. Add --dry-run to see what would happen without changing anything.

Families can change only a verse's picture and voice in the app (Settings → ছড়া), never its text.
Needs Pillow (pip install pillow) for pictures and ffmpeg for recordings.
"""
from __future__ import annotations

import argparse
import datetime
import json
import re
import shutil
import subprocess
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/rhymes.json"
ASSETS = ROOT / "assets/rhymes"
PLACEHOLDER = ASSETS / "placeholder.m4a"
OLD_FOLDERS = [ROOT / "assets/img/rhymes", ROOT / "assets/audio/rhymes"]       # the layout of 8.5.0

PICTURES = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp", ".tif", ".tiff"}
SOUNDS = {".m4a", ".mp3", ".wav", ".ogg", ".oga", ".opus", ".webm", ".aac", ".flac", ".aif", ".aiff", ".caf", ".mp4"}
QUALITY = 80                 # a verse's picture: WebP quality, at the picture's own resolution
THUMB, THUMB_QUALITY = 400, 70   # the small copy for the menu and settings tiles: longer side in px
MAX_LINES, MAX_CHARS = 8, 200    # the most the app shows of a verse (js/content.js, cleanRhymes)
LONG_VOICE = 20              # seconds: longer recordings are kept, with a warning
AUDIO = ("silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.05,areverse,"
         "silenceremove=start_periods=1:start_threshold=-60dB:start_silence=0.25,areverse,"
         "adelay=60,apad=pad_dur=0.15,loudnorm=I=-18:TP=-2:LRA=7")              # docs/RUNBOOK.md, 5.2
CHIME = ("aevalsrc='0.32*(sin(2*PI*659.25*t)*exp(-5*t)*lt(t,0.9)+0.8*sin(2*PI*987.77*(t-0.22))*exp(-5*(t-0.22))"
         "*gte(t,0.22))*min(1,t*200)*min(1,(1.1-t)*8)':s=24000:d=1.1")             # two soft notes
TO_ASCII = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")
TO_BN = str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")
RHYME_ID = re.compile(r"^r\d{2,3}$")
HEADER = re.compile(r"^(শিরোনাম|নাম|title|লেখক|কবি|author)\s*[:：]\s*(.*)$", re.I)
MARK = re.compile(r"^[(\[]?([0-9০-৯]{1,3})\s*[)\].:।]?$")          # a line that is only a verse number: ১  2.  (৩)

TEMPLATE = """\
# A rhyme for আমার বর্ণমালা. Lines that start with # are left out.
# First the title and the author, then every verse under its number: each verse is one card.
# Name the pictures by verse number (1.png, 2.png …) and, if you have them, the recordings too (1.m4a …).
# Then run, from the app's folder:  python3 scripts/rhymes.py add <this folder>

শিরোনাম: ছড়ার নাম
লেখক: লেখকের নাম

১
প্রথম অংশের প্রথম লাইন
প্রথম অংশের দ্বিতীয় লাইন

২
দ্বিতীয় অংশের লাইন
"""


def nfc(text: str) -> str:
    return unicodedata.normalize("NFC", text)


def bn(n: int) -> str:
    return str(n).translate(TO_BN)


def verse_id(rid: str, n: int) -> str:
    return f"{rid}-{n:02d}"


# ---- reading a rhyme's folder ---------------------------------------------------------------

def parse_poem(text: str) -> tuple[str | None, str | None, list[list[str]], list[str]]:
    """(title, author, verses, notes) from the text of a poem.txt.

    Two forms are understood:
      numbered: a line with only a number (১, 2, ৩.) starts a verse; blank lines inside a verse do not matter
      stanzas:  without numbers, verses are separated by blank lines
    The title and the author come from "শিরোনাম:" and "লেখক:" lines (or title:, author:, কবি:); without
    them, the first line is the title and the second the author. Lines starting with # are left out.
    """
    notes: list[str] = []
    title = author = None
    lines: list[str] = []
    for raw in nfc(text.replace("﻿", "")).splitlines():
        line = " ".join(raw.split())                 # trim, one space between words (ZWNJ is not a space: kept)
        if line.startswith("#"):
            continue
        m = HEADER.match(line)
        if m:
            if m.group(1).lower() in ("শিরোনাম", "নাম", "title"):
                title = m.group(2).strip()
            else:
                author = m.group(2).strip()
            continue
        lines.append(line)

    pre: list[str] = []
    blocks: list[list[str]] = []
    numbers: list[int] = []
    if any(MARK.match(x) for x in lines if x):
        current = pre
        for line in lines:
            m = MARK.match(line) if line else None
            if m:
                current = []
                blocks.append(current)
                numbers.append(int(m.group(1).translate(TO_ASCII)))
            elif line:
                current.append(line)
    else:
        current = []
        for line in lines + [""]:
            if line:
                current.append(line)
            elif current:
                blocks.append(current)
                current = []

    def take() -> str | None:                        # the first line left: for the title, then the author
        for block in [pre, *blocks]:
            if block:
                return block.pop(0)
        return None

    if title is None:
        title = take()
    if author is None:
        author = take()
    if numbers:
        if pre:                                      # lines before the first number
            if numbers[0] == 2:
                blocks.insert(0, pre[:])
                numbers.insert(0, 1)
            else:
                notes.append("left out, before the first verse number: " + " / ".join(pre))
        empty = [n for n, b in zip(numbers, blocks) if not b]
        if empty:
            sys.exit(f"poem.txt: verse {', '.join(map(str, empty))} has no text")
        if numbers != list(range(1, len(numbers) + 1)):
            notes.append(f"the verse numbers in poem.txt are {', '.join(map(str, numbers))}: "
                         f"the cards are numbered 1–{len(numbers)} in this order")
    else:
        blocks = [b for b in blocks if b]            # a stanza that held only the title and the author
    return title, author, blocks, notes


def read_poem(folder: Path) -> tuple[str, str, list[list[str]], list[str]]:
    poem = folder / "poem.txt"
    if not poem.is_file():
        sys.exit(f"{folder} has no poem.txt (make one with: python3 scripts/rhymes.py new {folder})")
    title, author, verses, notes = parse_poem(poem.read_text(encoding="utf-8"))
    if not title:
        sys.exit("poem.txt: the rhyme needs a title (a line “শিরোনাম: …”)")
    if not verses:
        sys.exit("poem.txt: no verses found")
    check_text(title, author or "", verses)
    return title, author or "", verses, notes


def check_text(title: str, author: str, verses: list[list[str]]) -> None:
    if len(title) > 120 or len(author) > 120:
        sys.exit("poem.txt: the title and the author can have up to 120 characters each")
    if len(verses) > 999:
        sys.exit("poem.txt: up to 999 verses")
    for n, lines in enumerate(verses, 1):
        if len(lines) > MAX_LINES:
            sys.exit(f"poem.txt: verse {n} has {len(lines)} lines; a card shows up to {MAX_LINES}: split it into two verses")
        for line in lines:
            if len(line) > MAX_CHARS:
                sys.exit(f"poem.txt: a line of verse {n} is longer than {MAX_CHARS} characters: {line[:40]}…")


def numbered(folder: Path, kinds: set[str], count: int) -> tuple[dict[int, Path], list[str]]:
    """The files of one kind (pictures or recordings) in a folder, by the verse number in their names."""
    found: dict[int, Path] = {}
    notes: list[str] = []
    files = sorted(p for p in folder.rglob("*") if p.is_file() and not p.name.startswith(".")
                   and p.suffix.lower() in kinds and not p.stem.endswith(".thumb"))
    for f in files:
        digits = re.findall(r"\d+", f.stem.translate(TO_ASCII))
        n = int(digits[-1]) if digits else 0
        if not 1 <= n <= count:
            notes.append(f"{f.relative_to(folder)}: " + (f"there is no verse {n}" if n else "no verse number in the name") + ", left out")
            continue
        if n in found:
            sys.exit(f"two files for verse {n}: {found[n].relative_to(folder)} and {f.relative_to(folder)}")
        found[n] = f
    return found, notes


# ---- converting pictures and recordings ------------------------------------------------------

def pillow():
    try:
        from PIL import Image, ImageOps
    except ImportError:
        sys.exit("pictures need Pillow: pip install pillow")
    return Image, ImageOps


def ffmpeg() -> str:
    exe = shutil.which("ffmpeg")
    if not exe:
        sys.exit("recordings need ffmpeg: brew install ffmpeg (macOS) or apt install ffmpeg (Linux)")
    return exe


def save_picture(src: Path, vid: str, folder: Path) -> tuple[int, int, int]:
    """The verse's picture as WebP at its own resolution, and its small copy. Returns (width, height, bytes)."""
    Image, ImageOps = pillow()
    folder.mkdir(parents=True, exist_ok=True)
    out, thumb = folder / f"{vid}.webp", folder / f"{vid}.thumb.webp"
    for old in folder.glob(f"{vid}.*"):              # the same verse as another type of picture: it would win
        if old.suffix.lower() in PICTURES | {".svg"} and old.name not in (out.name, thumb.name):
            old.unlink()
    with Image.open(src) as opened:
        rotated = opened.getexif().get(0x0112, 1) not in (0, 1)
        im = ImageOps.exif_transpose(opened)
        alpha = im.mode in ("RGBA", "LA") or (im.mode == "P" and "transparency" in im.info)
        im = im.convert("RGBA" if alpha else "RGB")
        if src.suffix.lower() == ".webp" and not rotated:
            shutil.copyfile(src, out)                    # already WebP: kept as it is, not compressed twice
        else:
            im.save(out, "WEBP", quality=QUALITY, method=6)
        small = im.copy()
        small.thumbnail((THUMB, THUMB), Image.LANCZOS)
        small.save(thumb, "WEBP", quality=THUMB_QUALITY, method=6)
        return im.width, im.height, out.stat().st_size


def make_thumb(picture: Path) -> None:
    Image, ImageOps = pillow()
    with Image.open(picture) as im:
        small = ImageOps.exif_transpose(im)
        small = small.convert("RGBA" if small.mode in ("RGBA", "LA") else "RGB")
        small.thumbnail((THUMB, THUMB), Image.LANCZOS)
        small.save(picture.with_name(f"{picture.stem}.thumb.webp"), "WEBP", quality=THUMB_QUALITY, method=6)


def duration(path: Path) -> float | None:
    probe = shutil.which("ffprobe")
    if not probe:
        return None
    out = subprocess.run([probe, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                         capture_output=True, text=True)
    try:
        return float(out.stdout.strip())
    except ValueError:
        return None


def save_voice(src: Path, out: Path) -> float | None:
    """A recording as AAC with the stock clips' standard: mono, 24 kHz, trimmed, even loudness."""
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_name(out.stem + ".part.m4a")
    done = subprocess.run([ffmpeg(), "-v", "error", "-y", "-i", str(src), "-af", AUDIO, "-ac", "1", "-ar", "24000",
                           "-c:a", "aac", "-b:a", "64k", str(tmp)], capture_output=True, text=True)
    if done.returncode or not tmp.is_file() or tmp.stat().st_size <= 200:
        tmp.unlink(missing_ok=True)
        sys.exit(f"could not convert {src.name}: {done.stderr.strip()[:300] or 'it seems to be silent'}")
    tmp.replace(out)
    return duration(out)


def ensure_placeholder() -> None:
    """The short chime a verse plays until it has a recording (shipped with the app; made again if missing)."""
    if PLACEHOLDER.is_file() and PLACEHOLDER.stat().st_size > 200:
        return
    PLACEHOLDER.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([ffmpeg(), "-v", "error", "-y", "-f", "lavfi", "-i", CHIME, "-ac", "1", "-c:a", "aac", "-b:a", "64k",
                    str(PLACEHOLDER)], check=True)


# ---- data/rhymes.json --------------------------------------------------------------------------

def load() -> list[dict]:
    if not DATA.is_file():
        return []
    try:
        data = json.loads(DATA.read_text(encoding="utf-8"))
    except ValueError as err:
        sys.exit(f"data/rhymes.json is not valid JSON ({err}): fix it first")
    if not isinstance(data, list):
        sys.exit("data/rhymes.json should hold a list of rhymes")
    return data


def save(rhymes: list[dict]) -> None:
    DATA.write_text(json.dumps(rhymes, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def live(rhymes: list[dict]) -> list[dict]:
    return [r for r in rhymes if not r.get("retired")]


def find(rhymes: list[dict], rid: str) -> dict:
    for r in live(rhymes):
        if r.get("id") == rid:
            return r
    known = ", ".join(r["id"] for r in live(rhymes)) or "none yet"
    sys.exit(f"there is no rhyme {rid} (the rhymes: {known}; see: python3 scripts/rhymes.py list)")


def next_id(rhymes: list[dict]) -> str:
    """The next free id. Ids are never used twice, not even a removed rhyme's: a family's own
    recordings of an old verse must never play on a new one."""
    used = [int(r["id"][1:]) for r in rhymes if RHYME_ID.match(str(r.get("id", "")))]
    return f"r{max(used, default=0) + 1:02d}"


def build() -> None:
    """build_data.py: fills in data/rhymes.json from the files and gives the offline copy a new version."""
    subprocess.run([sys.executable, str(ROOT / "scripts/build_data.py")], check=True)


def size_of(paths) -> int:
    return sum(p.stat().st_size for p in paths if p.is_file())


def mb(n: int) -> str:
    return f"{n / 1e6:.1f} MB"


def show(rid: str, title: str, author: str, verses: list[list[str]], pictures: dict, voices: dict, notes: list[str]) -> None:
    print(f"{rid}  {title}" + (f"  ·  {author}" if author else "") + f"  ·  {len(verses)} verse(s)")
    for n, lines in enumerate(verses, 1):
        marks = ("picture" if n in pictures else "NO PICTURE") + (", voice" if n in voices else "")
        print(f"  {bn(n):>3}  {lines[0]}" + (f"  (+{len(lines) - 1} line{'s' if len(lines) > 2 else ''})" if len(lines) > 1 else "") + f"   [{marks}]")
    for note in notes:
        print(f"  note: {note}")


def write_media(rid: str, pictures: dict[int, Path], voices: dict[int, Path]) -> list[str]:
    folder = ASSETS / rid
    notes = []
    for n, src in sorted(pictures.items()):
        w, h, size = save_picture(src, verse_id(rid, n), folder)
        print(f"  picture {bn(n)}: {src.name} → {verse_id(rid, n)}.webp ({w} × {h}, {size // 1000} KB)")
    for n, src in sorted(voices.items()):
        secs = save_voice(src, folder / f"{verse_id(rid, n)}.m4a")
        print(f"  voice   {bn(n)}: {src.name} → {verse_id(rid, n)}.m4a" + (f" ({secs:.1f} s)" if secs else ""))
        if secs and secs > LONG_VOICE:
            notes.append(f"the recording of verse {n} is {secs:.0f} seconds long")
    return notes


# ---- the commands --------------------------------------------------------------------------------

def cmd_new(a) -> None:
    folder = Path(a.folder).expanduser()
    poem = folder / "poem.txt"
    if poem.exists():
        sys.exit(f"{poem} already exists")
    folder.mkdir(parents=True, exist_ok=True)
    poem.write_text(TEMPLATE, encoding="utf-8")
    print(f"made {poem}: write the rhyme in it, put the pictures next to it (1.png, 2.png …), then run\n"
          f"  python3 scripts/rhymes.py add {folder}")


def cmd_add(a) -> None:
    folder = Path(a.folder).expanduser()
    title, author, verses, notes = read_poem(folder)
    pictures, more = numbered(folder, PICTURES, len(verses))
    voices, more2 = numbered(folder, SOUNDS, len(verses))
    rhymes = load()
    for r in live(rhymes):
        if r.get("title") == title and not a.force:
            sys.exit(f"{r['id']} is already called “{title}”: to change it use  update {r['id']} {folder}  (or add --force)")
    rid = next_id(rhymes)
    show(rid, title, author, verses, pictures, voices, notes + more + more2)
    missing = [n for n in range(1, len(verses) + 1) if n not in pictures]
    if missing and not a.allow_missing_pictures:
        sys.exit(f"no picture for verse {', '.join(map(str, missing))}: name the pictures by verse number "
                 f"(1.png, 2.png …), or add --allow-missing-pictures (those verses show the app's own picture)")
    if a.dry_run:
        print("dry run: nothing was changed")
        return
    notes2 = write_media(rid, pictures, voices)
    if len(voices) < len(verses):
        ensure_placeholder()
    entry = {"id": rid, "title": title, "author": author,
             "verses": [{"id": verse_id(rid, n), "lines": lines} for n, lines in enumerate(verses, 1)]}
    order = live(rhymes)
    at = len(order) if not a.position else max(0, min(len(order), a.position - 1))
    order.insert(at, entry)
    save(order + [r for r in rhymes if r.get("retired")])
    build()
    for note in notes2:
        print(f"note: {note}")
    waiting = len(verses) - len(voices)
    print(f"\nadded {rid} “{title}”, {len(verses)} verse(s), place {at + 1} of {len(order)} in the menu"
          + (f"; {waiting} verse(s) play the chime until they have a voice" if waiting else ""))
    print("check it with  npm start  (menu → ছড়া), then publish as usual")


def cmd_update(a) -> None:
    folder = Path(a.folder).expanduser()
    rhymes = load()
    r = find(rhymes, a.id)
    rid = r["id"]
    changed = []
    if (folder / "poem.txt").is_file():
        title, author, verses, notes = parse_poem((folder / "poem.txt").read_text(encoding="utf-8"))
        for note in notes:
            print(f"  note: {note}")
        if title:
            r["title"] = title
        if author is not None:
            r["author"] = author
        if verses:
            check_text(r["title"], r.get("author", ""), verses)
            old = len(r["verses"])
            r["verses"] = [{"id": verse_id(rid, n), "lines": lines} for n, lines in enumerate(verses, 1)]
            if len(verses) != old:
                changed.append(f"now {len(verses)} verses (was {old})")
            if len(verses) < old and not a.dry_run:
                gone = {verse_id(rid, n) for n in range(len(verses) + 1, old + 1)}
                for f in (ASSETS / rid).glob("*"):
                    if f.name.split(".")[0] in gone:
                        f.unlink()
        changed.append("text")
    count = len(r["verses"])
    pictures, notes1 = numbered(folder, PICTURES, count)
    voices, notes2 = numbered(folder, SOUNDS, count)
    show(rid, r["title"], r.get("author", ""), [v["lines"] for v in r["verses"]], pictures, voices, notes1 + notes2)
    if not changed and not pictures and not voices:
        sys.exit(f"nothing to update: {folder} has no poem.txt, no numbered pictures and no numbered recordings")
    if a.dry_run:
        print("dry run: nothing was changed")
        return
    notes3 = write_media(rid, pictures, voices)
    if pictures:
        changed.append(f"{len(pictures)} picture(s)")
    if voices:
        changed.append(f"{len(voices)} voice(s)")
    ensure_placeholder()
    save(rhymes)
    build()
    for note in notes3:
        print(f"note: {note}")
    print(f"\nupdated {rid} “{r['title']}”: " + ", ".join(changed))


def cmd_remove(a) -> None:
    rhymes = load()
    r = find(rhymes, a.id)
    folder = ASSETS / r["id"]
    print(f"{r['id']}  {r['title']}  ·  {len(r['verses'])} verse(s)  ·  {mb(size_of(folder.glob('*')))} in {folder.relative_to(ROOT)}")
    if not a.yes and input("take it out of the app and delete its files? [y/N] ").strip().lower() not in ("y", "yes"):
        sys.exit("nothing was changed")
    i = rhymes.index(r)
    rhymes[i] = {"id": r["id"], "retired": datetime.date.today().isoformat(), "title_was": r.get("title", "")}
    save(rhymes)
    shutil.rmtree(folder, ignore_errors=True)
    build()
    print(f"removed {r['id']}. Its id is never used again, so families' own recordings of it stay unused.")


def cmd_move(a) -> None:
    rhymes = load()
    r = find(rhymes, a.id)
    order = [x for x in live(rhymes) if x is not r]
    at = max(0, min(len(order), a.position - 1))
    order.insert(at, r)
    save(order + [x for x in rhymes if x.get("retired")])
    build()
    print("the menu's order: " + ", ".join(f"{x['id']} {x['title']}" for x in order))


def cmd_list(a) -> None:
    rhymes = load()
    if not live(rhymes):
        print("no rhymes yet: python3 scripts/rhymes.py new ~/rhymes/<name>, then add")
    total = 0
    for place, r in enumerate(live(rhymes), 1):
        vs = r.get("verses", [])
        folder = ASSETS / r["id"]
        size = size_of(folder.glob("*"))
        total += size
        pics = sum(1 for v in vs if v.get("image"))
        voiced = sum(1 for v in vs if v.get("audio") and not v.get("placeholder"))
        print(f"{place:>2}. {r['id']}  {r['title']}" + (f"  ·  {r['author']}" if r.get("author") else "")
              + f"\n      {len(vs)} verses · pictures {pics}/{len(vs)} · voices {voiced}/{len(vs)}"
              + (f" (the others play the chime)" if voiced < len(vs) else "") + f" · {mb(size)}")
        if a.verses:
            for v in vs:
                kind = "chime" if v.get("placeholder") else ("voice" if v.get("audio") else "no sound")
                print(f"        {v['id']}  {v['lines'][0]}  [{'picture' if v.get('image') else 'NO PICTURE'}, {kind}]")
    gone = [r for r in rhymes if r.get("retired")]
    if gone:
        print("removed (their ids stay unused): " + ", ".join(f"{r['id']} ({r.get('title_was', '')}, {r['retired']})" for r in gone))
    if live(rhymes):
        print(f"all rhymes: {mb(total)} (every family's device keeps a copy for offline use)")


def cmd_check(a) -> None:
    rhymes = load()
    problems, fixed = [], []
    ids = set()
    for r in rhymes:
        rid = str(r.get("id", ""))
        if not RHYME_ID.match(rid):
            problems.append(f"rhyme id {rid!r}: should be r01, r02 …")
            continue
        if rid in ids:
            problems.append(f"{rid} is listed twice")
        ids.add(rid)
        if r.get("retired"):
            if (ASSETS / rid).exists():
                problems.append(f"{rid} was removed but assets/rhymes/{rid}/ is still there: delete it")
            continue
        if not r.get("title"):
            problems.append(f"{rid}: no title")
        verses = r.get("verses") or []
        if not verses:
            problems.append(f"{rid}: no verses")
        names = set()
        for n, v in enumerate(verses, 1):
            vid = verse_id(rid, n)
            if v.get("id") != vid:
                problems.append(f"{rid}: verse {n} should have the id {vid} (it has {v.get('id')})")
            lines = v.get("lines") or []
            if not lines or len(lines) > MAX_LINES or any(len(x) > MAX_CHARS for x in lines):
                problems.append(f"{vid}: the text is empty or too long ({len(lines)} lines)")
            pics = [p for p in (ASSETS / rid).glob(f"{vid}.*") if p.suffix.lower() in PICTURES | {".svg"} and not p.stem.endswith(".thumb")]
            thumb = ASSETS / rid / f"{vid}.thumb.webp"
            if not pics:
                problems.append(f"{vid}: no picture (it shows the app's own picture)")
            elif not thumb.is_file() or thumb.stat().st_mtime < pics[0].stat().st_mtime:
                if a.fix and pics[0].suffix.lower() != ".svg":
                    make_thumb(pics[0])
                    fixed.append(f"{vid}: made its small picture")
                else:
                    problems.append(f"{vid}: its small picture is missing or older than the picture (check --fix makes it)")
            names |= {p.name for p in pics} | {thumb.name, f"{vid}.m4a"}
        stray = [p.name for p in (ASSETS / rid).glob("*") if p.name not in names] if (ASSETS / rid).is_dir() else []
        if stray:
            problems.append(f"{rid}: files that belong to no verse: {', '.join(sorted(stray))}")
    if ASSETS.is_dir():
        for folder in sorted(p for p in ASSETS.iterdir() if p.is_dir()):
            if folder.name not in ids:
                problems.append(f"assets/rhymes/{folder.name}/ belongs to no rhyme in data/rhymes.json")
    if not PLACEHOLDER.is_file() and any(not v.get("audio") or v.get("placeholder") for r in live(rhymes) for v in r.get("verses", [])):
        problems.append("assets/rhymes/placeholder.m4a is missing (any add or update makes it again)")
    for old in OLD_FOLDERS:
        if old.exists():
            problems.append(f"{old.relative_to(ROOT)}/ is the old place for rhyme files (8.5.0): delete it")
    for line in fixed:
        print(f"fixed: {line}")
    for line in problems:
        print(f"problem: {line}")
    if fixed:
        build()
    if problems:
        sys.exit(1)
    print(f"all good: {len(live(rhymes))} rhyme(s), {sum(len(r.get('verses', [])) for r in live(rhymes))} verse card(s)")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True, metavar="command")
    p = sub.add_parser("new", help="make a folder for a new rhyme, with a poem.txt to fill in")
    p.add_argument("folder")
    p.set_defaults(run=cmd_new)
    p = sub.add_parser("add", help="add a rhyme from its folder")
    p.add_argument("folder")
    p.add_argument("--position", type=int, help="its place in the menu (1 = first); default: last")
    p.add_argument("--allow-missing-pictures", action="store_true", help="add it even if some verses have no picture")
    p.add_argument("--force", action="store_true", help="add it even if a rhyme with the same title exists")
    p.add_argument("--dry-run", action="store_true", help="only show what would be added")
    p.set_defaults(run=cmd_add)
    p = sub.add_parser("update", help="replace a rhyme's text, pictures or recordings with what a folder has")
    p.add_argument("id", help="the rhyme, e.g. r02 (see: list)")
    p.add_argument("folder")
    p.add_argument("--dry-run", action="store_true", help="only show what would change")
    p.set_defaults(run=cmd_update)
    p = sub.add_parser("remove", help="take a rhyme out of the app and delete its files")
    p.add_argument("id")
    p.add_argument("--yes", action="store_true", help="do not ask first")
    p.set_defaults(run=cmd_remove)
    p = sub.add_parser("move", help="change a rhyme's place in the menu")
    p.add_argument("id")
    p.add_argument("position", type=int, help="1 = first")
    p.set_defaults(run=cmd_move)
    p = sub.add_parser("list", help="every rhyme, with its pictures, voices and size")
    p.add_argument("--verses", action="store_true", help="also every verse")
    p.set_defaults(run=cmd_list)
    p = sub.add_parser("check", help="look for problems in the rhymes' data and files")
    p.add_argument("--fix", action="store_true", help="make missing or outdated small pictures")
    p.set_defaults(run=cmd_check)
    a = ap.parse_args()
    a.run(a)


if __name__ == "__main__":
    main()
