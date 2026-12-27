#!/usr/bin/env python3
"""The content builder spells exactly like the app.

tests/spelling-cases.json holds words with their spelling, with and without connectors,
as the app produces it (js/bn.js), with the parts' short names (ই-কার). The builder writes
the names a voice says (হ্রস্ব ই-কার, the "speak" names in data/spelling.json), so each
expected part is named as it is said before comparing. This checks scripts/build_data.py
against the same cases, and that every card in data/letters.json contains its letter.

    python3 tests/spelling_check.py
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import build_data as B  # noqa: E402

letters = json.loads((ROOT / "data/letters.json").read_text(encoding="utf-8"))
names = {B.nfc(c["letter"]): c["name"] for c in letters}
cases = json.loads((ROOT / "tests/spelling-cases.json").read_text(encoding="utf-8"))
SPOKEN = {p["label"]: p.get("speak") or p["label"] for p in json.loads((ROOT / "data/spelling.json").read_text(encoding="utf-8"))["parts"]}
# a part, or both sides of a joined one ("মূর্ধন্য ষ-য়ে ণ-ফলা"), named as it is said
spoken = lambda text: ", ".join("-য়ে ".join(SPOKEN.get(s, s) for s in part.split("-য়ে ")) for part in text.split(", "))  # noqa: E731
bad = []
for c in cases:
    for connectors, want in ((True, c["with"]), (False, c["without"])):
        got = B.spelling_text(c["word"], names, connectors)
        if got != spoken(want):
            bad.append(f"{c['word']} ({'with' if connectors else 'without'} connectors): {got!r} != {spoken(want)!r}")
stray = [f"{c['letter']}:{w['word']}" for c in letters for w in c["words"] if w["word"] and not B.contains_letter_fully(w["word"], c["letter"])]
print(f"{len(cases)} words, both forms: {'all match' if not bad else f'{len(bad)} differ'}")
print(f"cards without their letter in full form: {stray or 'none'}")
if bad or stray:
    print("\n".join(bad[:20]))
    sys.exit(1)
