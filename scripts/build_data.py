#!/usr/bin/env python3
"""Refresh the app's content files: data/letters.json and data/numbers.json.

data/letters.json is the source. Edit it directly: add, remove or reorder
cards, change words or meanings (the first card of a letter is its default).
Then run

    python3 scripts/build_data.py

and this script keeps all of that, and fills in what it can work out itself:

* each card's voice, spelling-voice and picture paths, found by the card's
  id (never its position): card c01-1 uses c01.* (or c01-1.*), card c01-2
  uses c01-2.*, and so on, in assets/audio/words, assets/audio/spelling and
  assets/img/words (.svg .png .webp .jpg .jpeg). A missing picture shows the
  app's built-in picture;
* each card's spelling text, from its word (so a changed word is re-spelled);
* an id for a new card that has none (the next free c01-N);
* words still listed in data/extra-words.json, copied in once (after that the
  file can be deleted);
* the letters' own voice paths, the number files, the picture checklist
  (assets/img/words/README.md) and the offline cache version in sw.js;
* the list pages for search engines (bangla-alphabet-list/, bangla-number-list/,
  bangla-rhyme-list/) and sitemap.xml, from the data (scripts/catalogue.py).

Only when data/letters.json does not exist yet is it created from the word
list below.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import catalogue  # noqa: E402  the list pages and sitemap.xml (bangla-alphabet-list/ …)

# (letter, spoken name, [(word, meaning), ...])
# Pictures are image files named exactly like the word's audio file (see PICTURES below).
VOWELS = [
    ("অ", "স্বরে অ", [("অজগর", "python")]),
    ("আ", "স্বরে আ", [("আম", "mango")]),
    ("ই", "হ্রস্ব ই", [("ইঁদুর", "mouse"), ("ইট", "brick")]),
    ("ঈ", "দীর্ঘ ঈ", [("ঈগল", "eagle")]),
    ("উ", "হ্রস্ব উ", [("উট", "camel")]),
    ("ঊ", "দীর্ঘ ঊ", [("ঊষা", "dawn")]),
    ("ঋ", "ঋ", [("ঋষি", "sage"), ("ঋতু", "season")]),
    ("এ", "এ", [("একতারা", "one-string lute"), ("এক", "one")]),
    ("ঐ", "ঐ", [("ঐরাবত", "the great elephant of legend"), ("ঐ", "that one (pointing)")]),
    ("ও", "ও", [("ওল", "elephant-foot yam"), ("ওড়না", "scarf")]),
    ("ঔ", "ঔ", [("ঔষধ", "medicine")]),
]

# Consonants in chart order. Rows 1 to 5 are the five বর্গ; row 6 is
# য র ল শ ষ স হ; row 7 is ড় ঢ় য় ৎ ং ঃ ঁ.
CONSONANTS = [
    ("ক", "ক", [("কলা", "banana"), ("কলম", "pen")]),
    ("খ", "খ", [("খরগোশ", "rabbit"), ("খই", "puffed rice")]),
    ("গ", "গ", [("গরু", "cow"), ("গাছ", "tree")]),
    ("ঘ", "ঘ", [("ঘড়ি", "clock"), ("ঘর", "house")]),
    ("ঙ", "উঙ", [("ব্যাঙ", "frog"), ("আঙুল", "finger")]),
    ("চ", "চ", [("চশমা", "glasses"), ("চক", "chalk")]),
    ("ছ", "ছ", [("ছাতা", "umbrella"), ("ছাগল", "goat")]),
    ("জ", "বর্গীয় জ", [("জাহাজ", "ship"), ("জবা", "hibiscus")]),
    ("ঝ", "ঝ", [("ঝড়", "storm"), ("ঝুড়ি", "basket")]),
    ("ঞ", "ইঞ", [("ইঞ্জিন", "engine"), ("মিঞা", "man (older spelling)")]),
    ("ট", "ট", [("টমেটো", "tomato"), ("টব", "flower pot")]),
    ("ঠ", "ঠ", [("ঠোঁট", "lips"), ("ঠেলাগাড়ি", "handcart")]),
    ("ড", "ড", [("ডিম", "egg"), ("ডাব", "green coconut")]),
    ("ঢ", "ঢ", [("ঢোল", "drum"), ("ঢেউ", "wave")]),
    ("ণ", "মূর্ধন্য ণ", [("হরিণ", "deer"), ("বাণ", "arrow")]),
    ("ত", "ত", [("তরমুজ", "watermelon"), ("তারা", "star")]),
    ("থ", "থ", [("থালা", "plate"), ("থলি", "bag")]),
    ("দ", "দ", [("দই", "yogurt"), ("দরজা", "door")]),
    ("ধ", "ধ", [("ধান", "paddy"), ("ধনুক", "bow")]),
    ("ন", "দন্ত্য ন", [("নৌকা", "boat"), ("নদী", "river")]),
    ("প", "প", [("পাখি", "bird"), ("পাতা", "leaf")]),
    ("ফ", "ফ", [("ফুল", "flower"), ("ফল", "fruit")]),
    ("ব", "ব", [("বই", "book"), ("বাঘ", "tiger")]),
    ("ভ", "ভ", [("ভালুক", "bear"), ("ভাত", "rice")]),
    ("ম", "ম", [("মাছ", "fish"), ("মা", "mother")]),
    ("য", "অন্তঃস্থ য", [("যমজ", "twins"), ("যব", "barley")]),
    ("র", "র", [("রাজা", "king"), ("রকেট", "rocket")]),
    ("ল", "ল", [("লেবু", "lemon"), ("লাটিম", "spinning top")]),
    ("শ", "তালব্য শ", [("শিয়াল", "jackal"), ("শাপলা", "water lily")]),
    ("ষ", "মূর্ধন্য ষ", [("ষাঁড়", "bull"), ("ষোলো", "sixteen")]),
    ("স", "দন্ত্য স", [("সিংহ", "lion"), ("সাপ", "snake")]),
    ("হ", "হ", [("হাঁস", "duck"), ("হাতি", "elephant")]),
    ("ড়", "ড-য়ে শূন্য ড়", [("ঘোড়া", "horse"), ("পাহাড়", "hill")]),
    ("ঢ়", "ঢ-য়ে শূন্য ঢ়", [("আষাঢ়", "first month of the rains"), ("গাঢ়", "deep (colour)")]),
    ("য়", "অন্তঃস্থ অ", [("ময়ূর", "peacock"), ("টিয়া", "parrot")]),
    ("ৎ", "খণ্ড ত", [("উৎসব", "festival"), ("শরৎ", "autumn")]),
    ("ং", "অনুস্বার", [("রং", "colour"), ("সিংহ", "lion")]),
    ("ঃ", "বিসর্গ", [("দুঃখ", "sadness"), ("উঃ", "ouch")]),
    ("ঁ", "চন্দ্রবিন্দু", [("চাঁদ", "moon"), ("হাঁস", "duck")]),
]

ROW_NAMES = ["স্বরবর্ণ", "ক-বর্গ", "চ-বর্গ", "ট-বর্গ", "ত-বর্গ", "প-বর্গ", "অন্তঃস্থ ও উষ্ম", "বিশেষ বর্ণ ও চিহ্ন"]

# Alternative words that say exactly what an existing clip already says.
REUSE = {
    "v08-2": "assets/audio/numbers/001.m4a",   # এক
    "v09-2": "assets/audio/letters/v09.m4a",   # ঐ (the word is the letter name)
    "c30-2": "assets/audio/numbers/016.m4a",   # ষোলো
    "c37-2": "assets/audio/words/c31.m4a",     # সিংহ
    "c39-2": "assets/audio/words/c32.m4a",     # হাঁস
}

# Short notes shown to grown-ups in the card editor, so they can decide
# whether to keep, hide or replace a word.
NOTES = {
    "ঊষা": "ভোর: ছবিতে বোঝানো একটু কঠিন",
    "ঋষি": "ধর্মীয় আবহ থাকতে পারে; চাইলে ঋতু রাখুন",
    "ঐরাবত": "পৌরাণিক হাতি",
    "ঐ": "দেখানোর শব্দ (বিশেষ্য নয়)",
    "মিঞা": "পুরনো বানান; এখনকার বানান মিয়া",
    "গাঢ়": "বিশেষণ (গাঢ় রং)",
    "উঃ": "ব্যথার শব্দ (বিশেষ্য নয়)",
    "দুঃখ": "অনুভূতির শব্দ",
    "এক": "সংখ্যা",
    "ষোলো": "সংখ্যা",
}

# ---- spelling ------------------------------------------------------------------------------
# A word is spelled aloud the way children learn it: letter names, then কার, ফলা, রেফ,
# হসন্ত and punctuation by name (data/spelling.json lists them). The same rules as the app
# (js/bn.js, spellingParts), checked by tests/spelling_check.py. The written spelling in
# data/letters.json has no connectors: "ক্লান্ত" → "ক, ল-ফলা, আ-কার, দন্ত্য ন, দন্ত্য ত".
SPELLING = json.loads((ROOT / "data/spelling.json").read_text(encoding="utf-8"))["parts"]
PART_LABEL = {p["key"]: p.get("speak") or p["label"] for p in SPELLING}   # the spoken names (হ্রস্ব ই-কার): spellingText is what a voice says
KAR_KEY = {c: p["key"] for p in SPELLING if p["group"] == "kar" for c in p["chars"]}
PHOLA_KEY = {c: p["key"] for p in SPELLING if p["group"] == "phola" for c in p["chars"]}
PUNCT_KEY = {c: p["key"] for p in SPELLING if p["group"] == "punct" for c in p["chars"]}
HASANTA, NUKTA, ZWJ, ZWNJ = "\u09CD", "\u09BC", "\u200D", "\u200C"
CONSONANT = re.compile(r"[\u0995-\u09B9\u09DC\u09DD\u09DF]")
VOWEL_LETTER = re.compile(r"[\u0985-\u0994]")
LETTER_SIGNS = {"ং", "ঃ", "ঁ", "ৎ"}


def spelling_parts(word: str, connectors: bool = False) -> list:
    """("letter", "ক") / ("sign", "ja-phola", joins) / ("gap",) in reading order."""
    ch = list(nfc(word))
    out = []
    is_cons = lambda i: i < len(ch) and bool(CONSONANT.match(ch[i]))  # noqa: E731

    def unit_at(i):
        return (ch[i] + NUKTA, i + 2) if i + 1 < len(ch) and ch[i + 1] == NUKTA else (ch[i], i + 1)

    at = lambda i: ch[i] if i < len(ch) else ""  # noqa: E731
    i = 0
    while i < len(ch):
        c = ch[i]
        if c in (ZWJ, ZWNJ):
            i += 1
            continue
        if c.isspace():
            if out and out[-1][0] != "gap":
                out.append(("gap",))
            i += 1
            continue
        if CONSONANT.match(c):
            unit, j = unit_at(i)
            reph = False
            if unit == "র" and at(j) == HASANTA and is_cons(j + 1):
                reph = True
                unit, j = unit_at(j + 1)
            members, visible = [unit], False
            while True:
                if at(j) == ZWJ and at(j + 1) == HASANTA and is_cons(j + 2):
                    j += 1
                if at(j) != HASANTA:
                    break
                if is_cons(j + 1):
                    u, j = unit_at(j + 1)
                    members.append(u)
                    continue
                visible, j = True, j + 1
                if at(j) == ZWNJ:
                    j += 1
                break
            tail = []
            while len(members) > 1:
                last, prev = members[-1], members[-2]
                if last not in PHOLA_KEY or last == prev or (last == "ব" and prev == "ম"):
                    break
                tail.insert(0, members.pop())
            out += [("letter", m) for m in members]
            if len(members) > 1 and connectors:
                out.append(("sign", "jukto", False))
            for t in tail:
                if connectors:
                    out.append(("sign", "ye", True))
                out.append(("sign", PHOLA_KEY[t], False))
            if reph:
                if connectors:
                    out.append(("sign", "ye", True))
                out.append(("sign", "reph", False))
            if visible:
                if connectors:
                    out.append(("sign", "ye", True))
                out.append(("sign", "hasanta", False))
            i = j
            while i < len(ch) and ch[i] in KAR_KEY:
                out.append(("sign", KAR_KEY[ch[i]], False))
                i += 1
            continue
        if VOWEL_LETTER.match(c) or c in LETTER_SIGNS:
            out.append(("letter", c))
        elif c in KAR_KEY:
            out.append(("sign", KAR_KEY[c], False))
        elif c == HASANTA:
            out.append(("sign", "hasanta", False))
        elif c in PUNCT_KEY:
            out.append(("sign", PUNCT_KEY[c], False))
        i += 1
    while out and out[-1][0] == "gap":
        out.pop()
    return out


def spelling_text(word: str, letter_names: dict, connectors: bool = False) -> str:
    """"কলা" → "ক, ল, আ-কার"; "ব্যাঙ" → "ব, য-ফলা, আ-কার, উঙ" (no হসন্ত inside a যুক্তবর্ণ)."""
    text, joined = "", False
    for part in spelling_parts(word, connectors):
        if part[0] == "gap":
            text, joined = text + "; ", False
            continue
        t = letter_names.get(part[1], part[1]) if part[0] == "letter" else PART_LABEL.get(part[1], part[1])
        if part[0] == "sign" and part[2]:
            text, joined = text + "-" + t.lstrip("-"), True
            continue
        text += (" " + t) if joined else ((", " + t) if text and not text.endswith("; ") else t)
        joined = False
    return text


def contains_letter_fully(word: str, letter: str) -> bool:
    """The letter as a letter (or inside a যুক্তবর্ণ), not only as a কার, ফলা or রেফ."""
    target = nfc(letter)
    return any(p[0] == "letter" and p[1] == target for p in spelling_parts(word))


NUMBER_WORDS = {
    0: "শূন্য",      # ০ comes before ১ among the cards (the river without the boat of ১); the games leave it out (js/quiz-engine.js)
    1: "এক", 2: "দুই", 3: "তিন", 4: "চার", 5: "পাঁচ", 6: "ছয়", 7: "সাত", 8: "আট", 9: "নয়", 10: "দশ",
    11: "এগারো", 12: "বারো", 13: "তেরো", 14: "চৌদ্দ", 15: "পনেরো", 16: "ষোলো", 17: "সতেরো", 18: "আঠারো", 19: "উনিশ", 20: "বিশ",
    21: "একুশ", 22: "বাইশ", 23: "তেইশ", 24: "চব্বিশ", 25: "পঁচিশ", 26: "ছাব্বিশ", 27: "সাতাশ", 28: "আটাশ", 29: "ঊনত্রিশ", 30: "ত্রিশ",
    31: "একত্রিশ", 32: "বত্রিশ", 33: "তেত্রিশ", 34: "চৌত্রিশ", 35: "পঁয়ত্রিশ", 36: "ছত্রিশ", 37: "সাঁইত্রিশ", 38: "আটত্রিশ", 39: "ঊনচল্লিশ", 40: "চল্লিশ",
    41: "একচল্লিশ", 42: "বিয়াল্লিশ", 43: "তেতাল্লিশ", 44: "চুয়াল্লিশ", 45: "পঁয়তাল্লিশ", 46: "ছেচল্লিশ", 47: "সাতচল্লিশ", 48: "আটচল্লিশ", 49: "ঊনপঞ্চাশ", 50: "পঞ্চাশ",
    51: "একান্ন", 52: "বায়ান্ন", 53: "তিপ্পান্ন", 54: "চুয়ান্ন", 55: "পঞ্চান্ন", 56: "ছাপ্পান্ন", 57: "সাতান্ন", 58: "আটান্ন", 59: "ঊনষাট", 60: "ষাট",
    61: "একষট্টি", 62: "বাষট্টি", 63: "তেষট্টি", 64: "চৌষট্টি", 65: "পঁয়ষট্টি", 66: "ছেষট্টি", 67: "সাতষট্টি", 68: "আটষট্টি", 69: "ঊনসত্তর", 70: "সত্তর",
    71: "একাত্তর", 72: "বাহাত্তর", 73: "তিয়াত্তর", 74: "চুয়াত্তর", 75: "পঁচাত্তর", 76: "ছিয়াত্তর", 77: "সাতাত্তর", 78: "আটাত্তর", 79: "ঊনআশি", 80: "আশি",
    81: "একাশি", 82: "বিরাশি", 83: "তিরাশি", 84: "চুরাশি", 85: "পঁচাশি", 86: "ছিয়াশি", 87: "সাতাশি", 88: "অষ্টআশি", 89: "ঊননব্বই", 90: "নব্বই",
    91: "একানব্বই", 92: "বিরানব্বই", 93: "তিরানব্বই", 94: "চুরানব্বই", 95: "পঁচানব্বই", 96: "ছিয়ানব্বই", 97: "সাতানব্বই", 98: "আটানব্বই", 99: "নিরানব্বই", 100: "একশত",
}
BN_DIGITS = str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")


def nfc(text: str) -> str:
    """All Bangla text is stored in Unicode NFC, the form the app compares in."""
    return unicodedata.normalize("NFC", text)


def rel_if_exists(path: str) -> str | None:
    return path if (ROOT / path).is_file() and (ROOT / path).stat().st_size > 200 else None


# ---- pictures -----------------------------------------------------------------------
# A picture has exactly the name of the word's audio file, minus the extension:
#   audio assets/audio/words/c01.m4a    (কলা, the main word of ক)  → assets/img/words/c01.png
#   audio assets/audio/words/c01-2.m4a  (কলম, its alternative)     → assets/img/words/c01-2.jpg
#   audio assets/audio/numbers/014.m4a                              → assets/img/numbers/014.svg
# Any of .svg .png .jpg .jpeg .webp, in any letter case. A word without a picture shows
# the stock picture until one is added; a number without one keeps its counting drawing.
PICTURE_TYPES = (".svg", ".png", ".webp", ".jpg", ".jpeg")      # if two files share a name, the first wins
PLACEHOLDER = "assets/img/logo.webp"
_folders: dict[str, dict[str, str]] = {}


def picture_file(folder: str, *stems: str) -> str | None:
    """The picture in `folder` named like one of `stems`, as a path the app can load."""
    if folder not in _folders:
        found = {}
        path = ROOT / folder
        files = [f for f in path.iterdir() if f.is_file() and f.suffix.lower() in PICTURE_TYPES] if path.is_dir() else []
        for f in sorted(files, key=lambda f: (PICTURE_TYPES.index(f.suffix.lower()), f.name)):
            found.setdefault(f.stem.lower(), f.name)
        _folders[folder] = found
    for stem in stems:
        name = _folders[folder].get(stem.lower())
        if name:
            return f"{folder}/{name}"
    return None


def word_picture(card_id: str, word_id: str, index: int) -> dict:
    stems = [card_id, word_id] if index == 1 else [word_id]      # the main word's audio is <card>.m4a
    path = picture_file("assets/img/words", *stems)
    return {"image": path} if path else {"image": PLACEHOLDER, "placeholder": True}


def word_audio(card_id: str, index: int) -> str | None:
    word_id = f"{card_id}-{index}"
    candidates = [f"assets/audio/words/{word_id}.m4a"]
    if index == 1:
        candidates.insert(0, f"assets/audio/words/{card_id}.m4a")
    for c in candidates:
        if rel_if_exists(c):
            return c
    reuse = REUSE.get(word_id)
    return reuse if reuse and rel_if_exists(reuse) else None


def spelling_audio(card_id: str, index: int) -> str | None:
    word_id = f"{card_id}-{index}"
    candidates = [f"assets/audio/spelling/{word_id}.m4a"]
    if index == 1:
        candidates.insert(0, f"assets/audio/spelling/{card_id}.m4a")
    return next((c for c in candidates if rel_if_exists(c)), None)


def build_letter(card_id: str, part: str, row: int, letter: str, name: str, words: list, letter_names: dict) -> dict:
    out_words = []
    for i, (word, meaning) in enumerate(words, start=1):
        record = {"id": f"{card_id}-{i}", "word": nfc(word), "meaning": meaning, **word_picture(card_id, f"{card_id}-{i}", i),
                  "audio": word_audio(card_id, i),
                  "spelling": spelling_audio(card_id, i),
                  "spellingText": spelling_text(nfc(word), letter_names)}
        if word in NOTES:
            record["note"] = NOTES[word]
        out_words.append(record)
    return {
        "id": card_id, "part": part, "row": row, "group": ROW_NAMES[row],
        "letter": nfc(letter), "name": nfc(name),
        "audio": rel_if_exists(f"assets/audio/letters/{card_id}.m4a"),
        "words": out_words,
    }


EXTRA_WORDS = ROOT / "data/extra-words.json"


def load_extras() -> list[dict]:
    """Words added later with scripts/gemini_add.py (or by hand), each with a fixed id."""
    if not EXTRA_WORDS.is_file():
        return []
    return json.loads(EXTRA_WORDS.read_text(encoding="utf-8"))


def extra_records(card_id: str, letter: str, extras: list[dict], letter_names: dict) -> list[dict]:
    out = []
    for e in extras:
        if nfc(e["letter"]) != nfc(letter):
            continue
        wid = e["id"]
        assert wid.startswith(f"{card_id}-") and wid.split("-")[1].isdigit(), f"bad id {wid} for {letter}"
        record = {"id": wid, "word": nfc(e["word"]), "meaning": e.get("meaning", ""),
                  **word_picture(card_id, wid, int(wid.split("-")[1])),
                  "audio": rel_if_exists(f"assets/audio/words/{wid}.m4a"),
                  "spelling": rel_if_exists(f"assets/audio/spelling/{wid}.m4a"),
                  "spellingText": spelling_text(nfc(e["word"]), letter_names), "added": True}
        if e.get("note"):
            record["note"] = e["note"]
        out.append(record)
    return sorted(out, key=lambda r: int(r["id"].split("-")[1]))


def file_stem(card_id: str, word_id: str) -> str:
    """Files are named after the card's id: c01-1 uses c01.*, c01-2 uses c01-2.*."""
    return card_id if word_id == f"{card_id}-1" else word_id


def refresh_word(card_id: str, w: dict, word_id: str, letter_names: dict) -> dict:
    stem = file_stem(card_id, word_id)
    word = nfc(w.get("word", ""))
    pic = picture_file("assets/img/words", stem, word_id)
    audio = (rel_if_exists(f"assets/audio/words/{stem}.m4a") or rel_if_exists(f"assets/audio/words/{word_id}.m4a")
             or (REUSE[word_id] if word_id in REUSE and rel_if_exists(REUSE[word_id]) else None))
    spelling = rel_if_exists(f"assets/audio/spelling/{stem}.m4a") or rel_if_exists(f"assets/audio/spelling/{word_id}.m4a")
    record = {"id": word_id, "word": word, "meaning": w.get("meaning", ""),
              **({"image": pic} if pic else {"image": PLACEHOLDER, "placeholder": True}),
              "audio": audio, "spelling": spelling,
              "spellingText": spelling_text(word, letter_names) if word else ""}
    if w.get("note"):
        record["note"] = w["note"]
    return record


def refresh_letters(source: list, extras: list) -> tuple[list, int]:
    """Keep every letter's cards in the source's order; recompute paths and spellings."""
    letter_names = {nfc(c["letter"]): nfc(c["name"]) for c in source}
    added = 0
    out = []
    for c in source:
        cid = c["id"]
        words = list(c.get("words", []))
        known = {w.get("id") for w in words}
        for e in extras:                                   # words from extra-words.json not copied yet
            if nfc(e.get("letter", "")) == nfc(c["letter"]) and e.get("id") not in known:
                words.append({k: e[k] for k in ("id", "word", "meaning", "note") if k in e})
                known.add(e.get("id"))
                added += 1
        taken = {w.get("id") for w in words if re.fullmatch(rf"{cid}-\d+", str(w.get("id", "")))}
        refreshed, seen = [], set()
        for w in words:
            wid = str(w.get("id", ""))
            if not re.fullmatch(rf"{cid}-\d+", wid) or wid in seen:     # a new card without an id
                n = 1
                while f"{cid}-{n}" in taken or f"{cid}-{n}" in seen:
                    n += 1
                wid = f"{cid}-{n}"
            seen.add(wid)
            refreshed.append(refresh_word(cid, w, wid, letter_names))
        out.append({"id": cid, "part": c["part"], "row": c["row"], "group": c["group"],
                    "letter": nfc(c["letter"]), "name": nfc(c["name"]),
                    "audio": rel_if_exists(f"assets/audio/letters/{cid}.m4a"), "words": refreshed})
    return out, added


def seed_letters(letter_names: dict) -> list:
    """A fresh project: the word list in this file."""
    letters = []
    for i, (letter, name, words) in enumerate(VOWELS, start=1):
        letters.append(build_letter(f"v{i:02d}", "vowel", 0, letter, name, words, letter_names))
    for i, (letter, name, words) in enumerate(CONSONANTS, start=1):
        row = (i - 1) // 5 + 1 if i <= 25 else (6 if i <= 32 else 7)
        letters.append(build_letter(f"c{i:02d}", "consonant", row, letter, name, words, letter_names))
    return letters


def write_picture_checklist(letters: list, numbers: list) -> None:
    """assets/img/words/README.md: every picture the app can show, and which ones exist."""
    rows = []
    for c in letters:
        for w in c["words"]:
            name = file_stem(c["id"], w["id"])
            have = "" if w.get("placeholder") else Path(w["image"]).name
            rows.append(f"| {c['letter']} | {w['word']} | {w.get('meaning', '')} | `{name}` | {have or '(stock picture for now)'} |")
    done = sum(1 for c in letters for w in c["words"] if not w.get("placeholder"))
    total = sum(len(c["words"]) for c in letters)
    num_done = sum(1 for n in numbers if n.get("image"))
    text = f"""# Word pictures

Put one picture per word in this folder, named **exactly like the word's audio file without the
extension** (the audio is in `assets/audio/words/`). Any of `.svg`, `.png`, `.jpg`, `.jpeg` or
`.webp` works. Then run `python3 scripts/build_data.py`, which wires them in and makes installed
copies of the app fetch them.

- `c01` is the main word of a letter (কলা for ক); `c01-2`, `c01-3` … are its other words.
- A word without a picture shows the app's built-in picture (`assets/img/logo.webp`) for now.
- Numbers work the same way in `assets/img/numbers/` (`000.png` … `100.png`); a number without
  a picture keeps its counting drawing.
- Square-ish pictures look best; they are shown whole (never cropped) on a light card.

**{done} of {total} word pictures added; {num_done} of {len(numbers)} number pictures.** This list is rewritten
by `scripts/build_data.py`.

| Letter | Word | Meaning | File name (+ .svg/.png/.jpg/.jpeg) | Added |
|---|---|---|---|---|
""" + "\n".join(rows) + "\n"
    (ROOT / "assets/img/words").mkdir(parents=True, exist_ok=True)
    (ROOT / "assets/img/words/README.md").write_text(text, encoding="utf-8")


# ---- rhymes (ছড়া) -------------------------------------------------------------------
# data/rhymes.json lists the rhymes: each with its title, author and verses (the lines as printed, one
# card per verse). scripts/rhymes.py adds, updates and removes them (docs/rhymes.md); this script only
# fills in what the files say. Each rhyme's files are in one folder, named by the verse's id:
#   assets/rhymes/r02/r02-03.webp          the picture, at its own resolution
#   assets/rhymes/r02/r02-03.thumb.webp    a small copy for the menu and the settings
#   assets/rhymes/r02/r02-03.m4a           the voice; without one, assets/rhymes/placeholder.m4a (a chime)
# A removed rhyme stays in the list as {"id": "r02", "retired": …}, so its id is never given again.
RHYME_ID = re.compile(r"^r\d{2,3}$")
VERSE_ID = re.compile(r"^r\d{2,3}-\d{2,3}$")
RHYME_PLACEHOLDER = "assets/rhymes/placeholder.m4a"


def image_size(path: Path) -> tuple[int, int] | None:
    """Width and height of a PNG, JPEG or WebP file, read from its header (no imaging library needed)."""
    b = path.read_bytes()
    if b[:8] == b"\x89PNG\r\n\x1a\n":
        return int.from_bytes(b[16:20], "big"), int.from_bytes(b[20:24], "big")
    if b[:4] == b"RIFF" and b[8:12] == b"WEBP":
        kind = b[12:16]
        if kind == b"VP8 ":
            return int.from_bytes(b[26:28], "little") & 0x3FFF, int.from_bytes(b[28:30], "little") & 0x3FFF
        if kind == b"VP8L":
            bits = int.from_bytes(b[21:25], "little")
            return (bits & 0x3FFF) + 1, ((bits >> 14) & 0x3FFF) + 1
        if kind == b"VP8X":
            return int.from_bytes(b[24:27], "little") + 1, int.from_bytes(b[27:30], "little") + 1
        return None
    if b[:2] == b"\xff\xd8":                                  # JPEG: the first frame header (SOF) has the size
        i = 2
        while i + 9 < len(b):
            if b[i] != 0xFF:
                i += 1
                continue
            marker = b[i + 1]
            if marker in (0xD8, 0x01) or 0xD0 <= marker <= 0xD7:
                i += 2
                continue
            length = int.from_bytes(b[i + 2:i + 4], "big")
            if 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
                return int.from_bytes(b[i + 7:i + 9], "big"), int.from_bytes(b[i + 5:i + 7], "big")
            i += 2 + length
    return None                                               # SVG: the app measures it once it has loaded


def check_rhymes(rhymes: list) -> None:
    """Fail loudly on mistakes in data/rhymes.json instead of shipping them."""
    seen = set()
    for r in rhymes:
        assert RHYME_ID.match(r["id"]), f"rhyme id {r['id']}: use r01, r02, …"
        assert r["id"] not in seen, f"rhyme {r['id']} listed twice"
        seen.add(r["id"])
        if r.get("retired"):
            continue
        assert r["title"], f"{r['id']}: the rhyme needs a title"
        assert r["verses"], f"{r['id']}: the rhyme has no verses"
        for v in r["verses"]:
            assert VERSE_ID.match(v["id"]) and v["id"].startswith(f"{r['id']}-"), f"verse id {v['id']}: use {r['id']}-01, {r['id']}-02, …"
            assert v["id"] not in seen, f"verse {v['id']} listed twice"
            assert v["lines"], f"{v['id']}: the verse has no text"
            seen.add(v["id"])


def refresh_rhymes() -> list:
    """data/rhymes.json with every verse's picture, its size, its small copy and its voice filled in from assets/."""
    path = ROOT / "data/rhymes.json"
    if not path.is_file():
        return []
    try:
        source = json.loads(path.read_text(encoding="utf-8"))
    except ValueError as err:
        sys.exit(f"data/rhymes.json is not valid JSON ({err}); fix it and run again")
    placeholder = rel_if_exists(RHYME_PLACEHOLDER)
    rhymes = []
    for r_index, r in enumerate(source, 1):
        rid = r.get("id") if RHYME_ID.match(str(r.get("id", ""))) else f"r{r_index:02d}"
        if r.get("retired"):                                   # removed: kept only so the id is never given again
            rhymes.append({k: r[k] for k in ("id", "retired", "title_was") if k in r})
            continue
        folder = f"assets/rhymes/{rid}"
        verses = []
        for n, v in enumerate(r.get("verses") or [], 1):
            vid = v.get("id") if VERSE_ID.match(str(v.get("id", ""))) and str(v.get("id")).startswith(f"{rid}-") else f"{rid}-{n:02d}"
            entry = {"id": vid, "n": n, "numeral": str(n).translate(BN_DIGITS),
                     "lines": [nfc(str(x)).strip() for x in (v.get("lines") or []) if str(x).strip()]}
            if pic := picture_file(folder, vid):
                entry["image"] = pic
                if size := image_size(ROOT / pic):
                    entry["width"], entry["height"] = size
                if thumb := picture_file(folder, f"{vid}.thumb"):
                    entry["thumb"] = thumb
            if voice := rel_if_exists(f"{folder}/{vid}.m4a"):
                entry["audio"] = voice
            elif placeholder:
                entry["audio"], entry["placeholder"] = placeholder, True
            else:
                entry["audio"] = None
            verses.append(entry)
        rhymes.append({"id": rid, "title": nfc(str(r.get("title", ""))).strip(),
                       "author": nfc(str(r.get("author", ""))).strip(), "verses": verses})
    check_rhymes(rhymes)
    path.write_text(json.dumps(rhymes, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return rhymes


def stamp_service_worker() -> str:
    """Give sw.js a content version that changes whenever the data, the texts or any file in assets/
    changes: card pictures, sounds, the desktop paintings, the tablet frame, the guide pictures,
    icons and fonts. So installed copies of the app fetch new files, even one replaced under the
    same name."""
    digest = hashlib.sha1()
    texts = [str(p.relative_to(ROOT)) for p in sorted((ROOT / "text").glob("*.json"))]   # the app's words: an edit reaches every phone
    for rel in ("data/letters.json", "data/numbers.json", "data/rhymes.json", "data/ui.json", "data/spelling.json", "data/sign-glyphs.json", *texts):
        if (ROOT / rel).is_file():
            digest.update(rel.encode() + (ROOT / rel).read_bytes())
    files = {}
    for f in sorted((ROOT / "assets").rglob("*")):        # every asset; READMEs and hidden files (.DS_Store) do not count
        if f.is_file() and f.name != "README.md" and not f.name.startswith("."):
            rel, data = f.relative_to(ROOT).as_posix(), f.read_bytes()
            digest.update(rel.encode() + data)
            files[rel] = hashlib.sha1(data).hexdigest()[:12]
    # every file's own fingerprint: a new offline copy takes the files that did not change from the old
    # copy instead of downloading them again (sw.js), so adding a rhyme downloads only that rhyme
    (ROOT / "data/files.json").write_text(json.dumps(files, indent=0, sort_keys=True) + "\n", encoding="utf-8")
    content = digest.hexdigest()[:10]
    sw = ROOT / "sw.js"
    text = sw.read_text(encoding="utf-8")
    stamped = re.sub(r"const CONTENT = '[^']*';", f"const CONTENT = '{content}';", text)
    if stamped != text:
        sw.write_text(stamped, encoding="utf-8")
    return content


def check(letters: list) -> None:
    """Fail loudly on content mistakes instead of shipping them."""
    assert sum(c["part"] == "vowel" for c in letters) == 11, "expected 11 vowels"
    assert sum(c["part"] == "consonant" for c in letters) == 39, "expected 39 consonants"
    assert len({c["letter"] for c in letters}) == 50, "duplicate letter"
    for c in letters:
        assert c["words"], f"{c['id']} has no words"
        seen = set()
        for w in c["words"]:
            if w["word"]:                                   # cards whose text was cleared may repeat ''
                assert w["word"] not in seen, f"{c['id']}: word {w['word']} listed twice"
                seen.add(w["word"])
            assert w.get("image") and "emoji" not in w, f"{w['id']}: needs a picture file or the placeholder"


def main() -> None:
    letters_path, numbers_path = ROOT / "data/letters.json", ROOT / "data/numbers.json"
    if letters_path.is_file():
        try:
            source = json.loads(letters_path.read_text(encoding="utf-8"))
        except ValueError as err:
            sys.exit(f"data/letters.json is not valid JSON ({err}); fix it and run again")
    else:
        source = seed_letters({nfc(letter): nfc(name) for letter, name, _ in VOWELS + CONSONANTS})
        print("data/letters.json did not exist: created it from the word list in this script")
    letters, copied = refresh_letters(source, load_extras())
    check(letters)
    stray = [f"{c['letter']} {w['id']} {w['word']}" for c in letters for w in c["words"]
             if w["word"] and not contains_letter_fully(w["word"], c["letter"])]
    if stray:
        print("warning: these cards do not contain their letter in full form (not only as কার, ফলা or রেফ):")
        for line in stray:
            print("   ", line)

    old_numbers = {}
    if numbers_path.is_file():
        try:
            old_numbers = {n["n"]: n for n in json.loads(numbers_path.read_text(encoding="utf-8"))}
        except (ValueError, KeyError, TypeError):
            old_numbers = {}
    numbers = []
    for n in range(0, 101):                                                     # ০ (শূন্য), then ১ to ১০০
        word = nfc(old_numbers.get(n, {}).get("word") or NUMBER_WORDS[n])      # keeps a number word you changed
        numbers.append({"id": f"n{n:03d}", "n": n, "part": 1 if n <= 30 else 2,
                        "numeral": str(n).translate(BN_DIGITS), "word": word,
                        "audio": rel_if_exists(f"assets/audio/numbers/{n:03d}.m4a"),
                        **({"image": img} if (img := picture_file("assets/img/numbers", f"{n:03d}")) else {})})

    letters_path.write_text(json.dumps(letters, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    numbers_path.write_text(json.dumps(numbers, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    words = [w for c in letters for w in c["words"]]
    silent = [f'{w["id"]} {w["word"]}' for w in words if w["word"] and not w["audio"]]
    write_picture_checklist(letters, numbers)
    rhymes = refresh_rhymes()
    lists = catalogue.write(ROOT, letters, numbers, rhymes, image_size)    # the list pages and sitemap.xml, for search engines
    content = stamp_service_worker()
    pictured = sum(1 for w in words if not w.get("placeholder"))
    print(f"wrote {len(letters)} letters ({len(words)} cards) and {len(numbers)} numbers")
    if copied:
        print(f"copied {copied} card(s) from data/extra-words.json into data/letters.json; you can delete that file now")
    print(f"card pictures: {pictured} found, {len(words) - pictured} showing the built-in picture "
          f"(list: assets/img/words/README.md); number pictures: {sum(1 for n in numbers if n.get('image'))}")
    print(f"cards with a voice: {len(words) - len(silent)}; waiting for one: {len(silent)}")
    spelled = sum(1 for w in words if w["spelling"])
    print(f"cards with a spelling voice: {spelled}; spelled from letter and sign names: {len(words) - spelled}")
    live = [r for r in rhymes if not r.get("retired")]
    verses = [v for r in live for v in r["verses"]]
    if live:
        print(f"rhymes: {len(live)} with {len(verses)} verse cards; pictures: {sum(1 for v in verses if v.get('image'))}, "
              f"voices: {sum(1 for v in verses if v['audio'] and not v.get('placeholder'))} "
              f"(the others play the chime); see: python3 scripts/rhymes.py list")
    print("list pages (scripts/catalogue.py): " + "; ".join(lists))
    print(f"offline cache version: {content}")


if __name__ == "__main__":
    main()
