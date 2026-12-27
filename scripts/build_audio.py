#!/usr/bin/env python3
"""Generate placeholder stock clips with eSpeak NG and ffmpeg, then refresh the data.

Only missing files are written (use --force to regenerate everything), so it
is safe to run after adding words. This is how the 39 alternative words that
have no clip yet get one:

    sudo apt install espeak-ng ffmpeg      # or: brew install espeak-ng ffmpeg
    python3 scripts/build_audio.py
    python3 scripts/build_sign_audio.py   # only needed after --force

A calm human voice is better than eSpeak for a small child: record in the
app's settings, export a backup, and copy the WAV files in if you want them
as stock clips (convert to .m4a with ffmpeg).
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FORCE = "--force" in sys.argv
UI = {"listen-touch": "শুনে সঠিকটি ছোঁও", "spell": "ছবির সঙ্গে শব্দ মিলাও", "well-done": "সাবাশ",
      "try-again": "আবার চেষ্টা করো", "again": "আবার শোনো"}


def engine() -> str:
    for name in ("espeak-ng", "espeak"):
        if shutil.which(name):
            return name
    sys.exit("eSpeak NG is not installed (apt install espeak-ng / brew install espeak-ng)")


def make(tts: str, out: Path, text: str) -> bool:
    if out.exists() and out.stat().st_size > 500 and not FORCE:
        return False
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(suffix=".wav") as wav:
        subprocess.run([tts, "-v", "bn", "-s", "128", "-g", "5", "-w", wav.name, text], check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", wav.name, "-ac", "1", "-ar", "22050",
                        "-c:a", "aac", "-b:a", "40k", str(out)], check=True)
    return True


def main() -> None:
    if not shutil.which("ffmpeg"):
        sys.exit("ffmpeg is not installed")
    tts = engine()
    letters = json.loads((ROOT / "data/letters.json").read_text(encoding="utf-8"))
    numbers = json.loads((ROOT / "data/numbers.json").read_text(encoding="utf-8"))
    jobs: list[tuple[Path, str]] = []
    for card in letters:
        jobs.append((ROOT / f"assets/audio/letters/{card['id']}.m4a", card["name"]))
        for i, w in enumerate(card["words"], start=1):
            name = card["id"] if i == 1 else w["id"]
            jobs.append((ROOT / f"assets/audio/words/{name}.m4a", w["word"]))
            if i == 1:
                jobs.append((ROOT / f"assets/audio/spelling/{card['id']}.m4a", w["spellingText"]))
    for n in numbers:
        jobs.append((ROOT / f"assets/audio/numbers/{n['n']:03d}.m4a", n["word"]))
    for key, text in UI.items():
        jobs.append((ROOT / f"assets/audio/ui/{key}.m4a", text))
    made = sum(make(tts, out, text) for out, text in jobs)
    print(f"{made} clip(s) written, {len(jobs) - made} already present")
    subprocess.run([sys.executable, str(ROOT / "scripts/build_data.py")], check=True)


if __name__ == "__main__":
    main()
