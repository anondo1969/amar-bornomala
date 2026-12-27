#!/usr/bin/env python3
"""Derive the vowel-sign name clips (আ-কার, ই-কার ... হসন্ত) from the stock spelling clips.

The app spells any word it has no spelling recording for (alternative words,
a parent's own words) by playing letter-name clips and vowel-sign names in
order: কলম = "ক, ল, ম"; মা = "ম, আ-কার". Letter names already exist
(assets/audio/letters/). The sign names are cut out of the stock spelling
clips, which were generated from text such as "ক, ল, আ-কার":

  1. split each clip at its pauses,
  2. align the pieces to the comma-separated spelling text (a name of
     several words may span several pieces),
  3. keep one clean copy of every sign name.

Signs that no stock word uses (ঈ-কার, ঋ-কার, ঐ-কার) are joined from the
vowel's letter clip plus the "কার" tail of আ-কার, giving the traditional
names "দীর্ঘ ঈ-কার", "ঋ-কার", "ঐ-কার".

Needs ffmpeg and numpy. Re-run after regenerating the stock voice:

    python3 scripts/build_sign_audio.py
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from functools import lru_cache
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "assets/audio/signs"
SR = 22050

# sign → (file key, spoken name in the stock spelling text)
SIGNS = {
    "া": ("aa", "আ-কার"), "ি": ("i", "ই-কার"), "ী": ("ii", "ঈ-কার"), "ু": ("u", "উ-কার"),
    "ূ": ("uu", "ঊ-কার"), "ৃ": ("ri", "ঋ-কার"), "ে": ("e", "এ-কার"), "ৈ": ("oi", "ঐ-কার"),
    "ো": ("o", "ও-কার"), "ৌ": ("ou", "ঔ-কার"), "্": ("hasanta", "হসন্ত"),
}
# signs with no stock example: letter card whose clip is joined with "কার"
JOIN_FROM_LETTER = {"ী": "v04", "ৃ": "v07", "ৈ": "v09"}


def load(path: Path) -> np.ndarray:
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32).copy()


def rms_frames(x: np.ndarray, win: int) -> np.ndarray:
    n = len(x) // win
    return np.sqrt(np.mean(x[: n * win].reshape(n, win) ** 2, axis=1) + 1e-12)


def segments(x: np.ndarray, thr_db: float = -35, min_sil: float = 0.12) -> list[tuple[int, int]]:
    win = int(0.01 * SR)
    loud = 20 * np.log10(rms_frames(x, win) + 1e-9) > thr_db
    segs, start, sil = [], None, 0
    for i, is_loud in enumerate(loud):
        if is_loud:
            start = i if start is None else start
            sil = 0
        elif start is not None:
            sil += 1
            if sil * 0.01 >= min_sil:
                segs.append((start * win, (i - sil + 1) * win))
                start, sil = None, 0
    if start is not None:
        segs.append((start * win, len(loud) * win))
    return segs


def align(tokens: list[str], segs: list[tuple[int, int]]):
    """Give each token 1..(words in token) consecutive segments, covering all segments."""
    widths = [t.count(" ") + 1 for t in tokens]

    @lru_cache(None)
    def go(i: int, j: int):
        if i == len(tokens):
            return () if j == len(segs) else None
        for take in range(1, widths[i] + 1):
            if j + take > len(segs):
                break
            rest = go(i + 1, j + take)
            if rest is not None:
                return ((segs[j][0], segs[j + take - 1][1]),) + rest
        return None

    return go(0, 0)


def trim(x: np.ndarray) -> np.ndarray:
    segs = segments(x, min_sil=0.05)
    return x[segs[0][0]: segs[-1][1]] if segs else x


def pad(x: np.ndarray, ms: int = 40) -> np.ndarray:
    z = np.zeros(int(SR * ms / 1000), dtype=np.float32)
    return np.concatenate([z, x, z])


def write_m4a(x: np.ndarray, out: Path) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    peak = float(np.max(np.abs(x)) or 1.0)
    x = (x / peak * 0.89).astype(np.float32)
    with tempfile.NamedTemporaryFile(suffix=".f32") as tmp:
        tmp.write(x.tobytes())
        tmp.flush()
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", tmp.name,
                        "-c:a", "aac", "-b:a", "40k", str(out)], check=True)


def kar_tail(aa_kar: np.ndarray) -> np.ndarray:
    """The "কার" half of আ-কার: cut at the quiet stop closure of ক."""
    win = int(0.01 * SR)
    r = rms_frames(aa_kar, win)
    lo, hi = int(len(r) * 0.25), int(len(r) * 0.65)
    cut = (lo + int(np.argmin(r[lo:hi]))) * win
    return aa_kar[cut:]


def main() -> None:
    letters = json.loads((ROOT / "data/letters.json").read_text(encoding="utf-8"))
    by_name = {name: sign for sign, (_, name) in SIGNS.items()}
    found: dict[str, list[np.ndarray]] = {}
    for card in letters:
        main = card["words"][0]
        clip = main.get("spelling")
        text = main.get("spellingText")
        if not clip or not text:
            continue
        x = load(ROOT / clip)
        tokens = [t.strip() for t in text.split(",")]
        spans = align(tokens, segments(x))
        if spans is None:
            print(f"  could not align {card['id']} ({main['word']}); skipped", file=sys.stderr)
            continue
        for token, (a, b) in zip(tokens, spans):
            if token in by_name:
                found.setdefault(by_name[token], []).append(x[a:b])

    OUT.mkdir(parents=True, exist_ok=True)
    written = []
    for sign, (key, name) in SIGNS.items():
        takes = found.get(sign)
        if takes:
            # the take closest to the median length is the least likely to be clipped
            lengths = np.array([len(t) for t in takes])
            best = takes[int(np.argmin(np.abs(lengths - np.median(lengths))))]
            write_m4a(pad(trim(best)), OUT / f"{key}.m4a")
            written.append(f"{name} (from {len(takes)} stock clip(s))")
    tail = kar_tail(trim(found["া"][0])) if found.get("া") else None
    for sign, card_id in JOIN_FROM_LETTER.items():
        key, name = SIGNS[sign]
        if (OUT / f"{key}.m4a").exists() and sign in found:
            continue
        if tail is None:
            print(f"  cannot build {name}: no আ-কার example", file=sys.stderr)
            continue
        vowel = trim(load(ROOT / f"assets/audio/letters/{card_id}.m4a"))
        gap = np.zeros(int(SR * 0.03), dtype=np.float32)
        write_m4a(pad(np.concatenate([vowel, gap, tail])), OUT / f"{key}.m4a")
        written.append(f"{name} (joined: letter {card_id} + কার)")
    print(f"wrote {len(written)} sign-name clips to assets/audio/signs/:")
    for w in written:
        print("  " + w)


if __name__ == "__main__":
    main()
