#!/usr/bin/env python3
"""Add new words or sentences to the app, voiced by Gemini in the same voice as the rest.

Words
    python3 scripts/gemini_add.py word ক কাক --meaning crow --image ~/Pictures/crow.png
    python3 scripts/gemini_add.py word ম মামা --meaning uncle
    python3 scripts/gemini_add.py words my-words.csv       # columns: letter,word,meaning[,image,note]
  A new word is added to its letter card (after the existing words), gets its
  word clip and its spelling clip, and appears in the app and in the
  picture-and-word test. The list lives in data/extra-words.json. Its picture
  is assets/img/words/<word id>.png (or .svg/.jpg): --image copies one there;
  without it, the stock picture shows until you add the file.

Sentences
    python3 scripts/gemini_add.py prompt well-done "সাবাশ! খুব ভালো হয়েছে!"
  Changes one of the five spoken test prompts: listen-touch, spell, well-done,
  try-again, again.
    python3 scripts/gemini_add.py praise "দারুণ খেলেছ!" "তুমি তো একদম পাকা খেলোয়াড়!"
  Adds praise lines; at the end of a round the app picks one at random (or
  the usual সাবাশ). They live in data/ui.json.

Housekeeping
    python3 scripts/gemini_add.py list
    python3 scripts/gemini_add.py remove c01-3            # a word you added, or praise-2

The voice, model and style are the ones remembered from
scripts/gemini_voice.py (default: gemini-3.8-flash-tts, Sulafat). Needs
GEMINI_API_KEY and ffmpeg. Use --no-audio to add words now and voice them
later with `gemini_voice.py generate --only words,spelling`.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import shutil
import subprocess
import sys
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from gemini_voice import (api_key, synthesize, call, Pacer, load_state, save_state, settings,  # noqa: E402
                          raw_path, bump_sw, seconds, RateLimited, speakable, style_for)
from make_voice import clean  # noqa: E402

ROOT = HERE.parent
PROMPTS = ["listen-touch", "spell", "well-done", "try-again", "again"]
DEFAULT_UI = {"prompts": {"listen-touch": "মন দিয়ে শোনো, তারপর ঠিকটা ছুঁয়ে দাও!", "spell": "ছবিটা দেখো, তারপর ঠিক শব্দটা বেছে নাও!", "well-done": "সাবাশ! খুব ভালো হয়েছে!", "try-again": "প্রায় হয়ে গেছে! আরেকবার চেষ্টা করো তো!", "again": "আরেকবার শোনো!"}, "praise": []}
BANGLA = re.compile(r"[\u0980-\u09FF]")
WORD_CHARS = re.compile(r"^[\u0980-\u09FF\u200C\u200D \-'’]+$")
SENTENCE_CHARS = re.compile(r"^[\u0980-\u09FF\u200C\u200D \-'’।!?,.:;]+$")
VOWEL_SIGN = {"আ": "া", "ই": "ি", "ঈ": "ী", "উ": "ু", "ঊ": "ূ", "ঋ": "ৃ", "এ": "ে", "ঐ": "ৈ", "ও": "ো", "ঔ": "ৌ"}
IMAGE_TYPES = {".svg", ".png", ".webp", ".jpg", ".jpeg"}


def nfc(text: str) -> str:
    return unicodedata.normalize("NFC", re.sub(r"\s+", " ", str(text)).strip())


def clean_word(text: str) -> str:
    w = nfc(text)
    if not (1 <= len(w) <= 24 and BANGLA.search(w) and WORD_CHARS.match(w)):
        sys.exit(f"“{text}” is not a Bangla word (Bangla letters only, up to 24 characters)")
    return w


def clean_sentence(text: str) -> str:
    t = nfc(text)
    if not (1 <= len(t) <= 80 and BANGLA.search(t) and SENTENCE_CHARS.match(t)):
        sys.exit(f"“{text}” is not a Bangla sentence (Bangla letters and । ! ? , only, up to 80 characters)")
    return t


def read_json(path: Path, fallback):
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else fallback


def write_json(path: Path, data) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def rebuild(root: Path) -> None:
    subprocess.run([sys.executable, str(root / "scripts/build_data.py")], check=True, stdout=subprocess.DEVNULL)


def speak(a, jobs: list[tuple[Path, str, str]]) -> int:
    """Voice (out, text, kind) jobs with the remembered voice and put them straight into the app."""
    if not jobs:
        return 0
    if not shutil.which("ffmpeg"):
        sys.exit("ffmpeg is needed (apt install ffmpeg / brew install ffmpeg)")
    key = api_key()
    state = load_state(a.root)
    model, voice, style = settings(a, state)
    for k, v in (("model", model), ("voice", voice), ("style", style)):
        state.setdefault(k, v)
    pacer = Pacer(a.rpm)
    made = 0
    try:
        for out, text, kind in jobs:
            wav = call(lambda: synthesize(key, model, voice, speakable(text, kind, model), style_for(out, kind, style)), pacer)
            raw = raw_path(a.root, out)
            raw.parent.mkdir(parents=True, exist_ok=True)
            raw.write_bytes(wav)
            clean(raw, a.root / out)
            state["done"][str(out)] = {"text": text, "voice": voice, "model": model, "seconds": round(seconds(wav), 2)}
            print(f"  ✓ {out.relative_to('assets/audio')}  {text}")
            made += 1
    except RateLimited as r:
        print(f"\nStopped: {r}\nThe rest can be voiced later with `python3 scripts/gemini_voice.py generate`.")
    finally:
        save_state(a.root, state)
    return made


def letter_card(letters: list, letter: str) -> dict:
    target = nfc(letter)
    card = next((c for c in letters if nfc(c["letter"]) == target), None)
    if not card:
        sys.exit(f"“{letter}” is not one of the 50 letters: " + " ".join(c["letter"] for c in letters))
    return card


def copy_picture(image: str | None, wid: str, root: Path) -> None:
    """Copy a picture in under the word's audio name (assets/img/words/<id>.<ext>)."""
    if not image:
        print(f"  (no --image: the word shows the stock picture until assets/img/words/{wid}.png or .svg/.jpg exists)")
        return
    src = Path(image).expanduser()
    if not src.is_file() or src.suffix.lower() not in IMAGE_TYPES:
        sys.exit(f"{image}: need an existing .svg, .png, .jpg, .jpeg or .webp file")
    for old in (root / "assets/img/words").glob(f"{wid}.*"):
        if old.suffix.lower() in IMAGE_TYPES:
            old.unlink()
    shutil.copyfile(src, root / "assets/img/words" / f"{wid}{src.suffix.lower()}")


def add_words(a, entries: list[dict]) -> None:
    letters = read_json(a.root / "data/letters.json", [])
    extras_path = a.root / "data/extra-words.json"
    extras = read_json(extras_path, [])
    added = []
    for e in entries:
        card = letter_card(letters, e["letter"])
        word = clean_word(e["word"])
        mine = [x for x in extras if x["id"].startswith(card["id"] + "-")]
        if word in {w["word"] for w in card["words"]} | {x["word"] for x in mine}:
            print(f"  skipped {word}: already on the {card['letter']} card")
            continue
        elsewhere = [c["letter"] for c in letters if c is not card and any(w["word"] == word for w in c["words"])]
        if elsewhere:
            print(f"  note: {word} is also a word of {', '.join(elsewhere)}")
        letter = nfc(card["letter"])
        if letter not in word and VOWEL_SIGN.get(letter, "\0") not in word:
            print(f"  note: {word} does not contain {letter}; the slate will not light up a letter in it")
        used = [int(w["id"].split("-")[1]) for w in card["words"]] + [int(x["id"].split("-")[1]) for x in mine]
        wid = f"{card['id']}-{max(used) + 1}"
        record = {"id": wid, "letter": card["letter"], "word": word, "meaning": (e.get("meaning") or "").strip()}
        copy_picture(e.get("image"), wid, a.root)
        if (e.get("note") or "").strip():
            record["note"] = e["note"].strip()
        extras.append(record)
        added.append(record)
        print(f"  + {wid}  {card['letter']}: {word}")
    if not added:
        return
    write_json(extras_path, extras)
    rebuild(a.root)
    if not a.no_audio:
        letters = read_json(a.root / "data/letters.json", [])
        by_id = {w["id"]: w for c in letters for w in c["words"]}
        jobs = []
        for rec in added:
            w = by_id[rec["id"]]
            jobs.append((Path(f"assets/audio/words/{rec['id']}.m4a"), w["word"], "words"))
            jobs.append((Path(f"assets/audio/spelling/{rec['id']}.m4a"), w["spellingText"], "spelling"))
        speak(a, jobs)
        rebuild(a.root)
    finish(a, f"{len(added)} word(s) added")


def cmd_word(a) -> None:
    add_words(a, [{"letter": a.letter, "word": a.word, "meaning": a.meaning, "image": a.image, "note": a.note}])


def cmd_words(a) -> None:
    with open(a.file, newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    if not rows or not {"letter", "word"} <= set(rows[0]):
        sys.exit("the CSV needs a header row with at least: letter,word (optional: meaning,image,note)")
    add_words(a, rows)


def cmd_prompt(a) -> None:
    if a.key not in PROMPTS:
        sys.exit(f"unknown prompt “{a.key}”; choose one of: {', '.join(PROMPTS)}")
    text = clean_sentence(a.text)
    ui_path = a.root / "data/ui.json"
    ui = read_json(ui_path, DEFAULT_UI)
    ui.setdefault("prompts", {})[a.key] = text
    write_json(ui_path, ui)
    speak(a, [(Path(f"assets/audio/ui/{a.key}.m4a"), text, "ui")])
    print("  (a recording made in the app's settings for this prompt still takes priority on that device)")
    finish(a, f"prompt {a.key} is now “{text}”")


def cmd_praise(a) -> None:
    ui_path = a.root / "data/ui.json"
    ui = read_json(ui_path, DEFAULT_UI)
    praise = ui.setdefault("praise", [])
    jobs, entries = [], []
    for raw in a.texts:
        text = clean_sentence(raw)
        if any(p["text"] == text for p in praise + entries):
            print(f"  skipped “{text}”: already there")
            continue
        n = max([int(p["id"].split("-")[1]) for p in praise + entries] or [0]) + 1
        entry = {"id": f"praise-{n}", "text": text, "audio": f"assets/audio/ui/praise-{n}.m4a"}
        entries.append(entry)
        jobs.append((Path(entry["audio"]), text, "ui"))
    if not entries:
        return
    if a.no_audio:
        sys.exit("praise lines need their audio: run without --no-audio")
    speak(a, jobs)
    # only lines whose clip exists are listed, so the app never picks a silent one
    praise += [e for e in entries if (a.root / e["audio"]).is_file()]
    write_json(ui_path, ui)
    finish(a, f"{len(entries)} praise line(s) added")


def cmd_list(a) -> None:
    extras = read_json(a.root / "data/extra-words.json", [])
    ui = read_json(a.root / "data/ui.json", DEFAULT_UI)
    print(f"Words you added ({len(extras)}):")
    for x in extras:
        voiced = "voiced" if (a.root / f"assets/audio/words/{x['id']}.m4a").is_file() else "no voice yet"
        print(f"  {x['id']:7} {x['letter']}  {x['word']}  {x.get('meaning', '')}  [{voiced}]")
    print("\nTest prompts:")
    for k, t in ui.get("prompts", {}).items():
        print(f"  {k:13} {t}")
    print(f"\nPraise lines ({len(ui.get('praise', []))}):")
    for p in ui.get("praise", []):
        print(f"  {p['id']:10} {p['text']}")


def cmd_remove(a) -> None:
    ident = a.id.strip()
    audio = a.root / "assets/audio"
    if re.fullmatch(r"praise-\d+", ident):
        ui_path = a.root / "data/ui.json"
        ui = read_json(ui_path, DEFAULT_UI)
        before = len(ui.get("praise", []))
        ui["praise"] = [p for p in ui.get("praise", []) if p["id"] != ident]
        if len(ui["praise"]) == before:
            sys.exit(f"no praise line {ident}")
        write_json(ui_path, ui)
        (audio / f"ui/{ident}.m4a").unlink(missing_ok=True)
        finish(a, f"removed {ident}")
        return
    extras_path = a.root / "data/extra-words.json"
    extras = read_json(extras_path, [])
    if not any(x["id"] == ident for x in extras):
        sys.exit(f"{ident} is not a word you added (stock words stay; hide them in the app's settings instead)")
    write_json(extras_path, [x for x in extras if x["id"] != ident])
    for folder in ("words", "spelling"):
        (audio / f"{folder}/{ident}.m4a").unlink(missing_ok=True)
    for f in (a.root / "assets/img/words").glob(f"{ident}.*"):
        f.unlink()
    rebuild(a.root)
    finish(a, f"removed {ident}")


def finish(a, what: str) -> None:
    version = bump_sw(a.root)
    print(f"{what}. Offline cache version is now {version}, so installed copies pick up the change.")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", type=Path, default=ROOT, help=argparse.SUPPRESS)
    sub = ap.add_subparsers(dest="cmd", required=True)

    def voice_opts(p):
        p.add_argument("--model", help="TTS model (default: the one remembered, else gemini-3.8-flash-tts)")
        p.add_argument("--voice", help="voice (default: the one remembered, else Sulafat)")
        p.add_argument("--style", help="delivery (default: the one remembered)")
        p.add_argument("--rpm", type=float, default=8)
        p.add_argument("--no-audio", action="store_true", help="only add the text; voice it later")

    p = sub.add_parser("word", help="add one word to a letter")
    p.add_argument("letter")
    p.add_argument("word")
    p.add_argument("--meaning", default="")
    p.add_argument("--image", help="picture file (.svg .png .jpg .jpeg .webp), saved as assets/img/words/<word id>.<ext>")
    p.add_argument("--note", help="a note grown-ups see in the card editor")
    voice_opts(p)
    p = sub.add_parser("words", help="add many words from a CSV file")
    p.add_argument("file")
    voice_opts(p)
    p = sub.add_parser("prompt", help="change a spoken test prompt")
    p.add_argument("key", help=", ".join(PROMPTS))
    p.add_argument("text")
    voice_opts(p)
    p = sub.add_parser("praise", help="add praise lines for the end of a round")
    p.add_argument("texts", nargs="+")
    voice_opts(p)
    sub.add_parser("list", help="show added words, prompts and praise lines")
    p = sub.add_parser("remove", help="remove a word you added, or a praise line")
    p.add_argument("id")
    a = ap.parse_args()
    a.root = a.root.resolve()
    {"word": cmd_word, "words": cmd_words, "prompt": cmd_prompt, "praise": cmd_praise,
     "list": cmd_list, "remove": cmd_remove}[a.cmd](a)


if __name__ == "__main__":
    main()
