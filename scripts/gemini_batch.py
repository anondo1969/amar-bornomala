#!/usr/bin/env python3
"""Make many clips with Gemini TTS, by category, in the app's own voice, and listen to them.

The simple way to make new voices: write the texts in a file under [category] headings, run
this, listen in build/batch/index.html, and rename the good files to their place in the app
(the page shows the exact name for each). Nothing in the app is changed by this script.

    export GEMINI_API_KEY=...                            # the same key as for gemini_voice.py
    python3 scripts/gemini_batch.py voices               # the voices designed with gemini_voice.py; which is chosen
    python3 scripts/gemini_batch.py --example > lines.txt   # a starting file with every category
    python3 scripts/gemini_batch.py lines.txt            # make every item (the chosen voice)
    python3 scripts/gemini_batch.py lines.txt --voice 1  # designed voice number 1 (as `gemini_voice.py use 1`)
    python3 scripts/gemini_batch.py lines.txt --only right,wrong --takes 3
    open build/batch/index.html                          # listen, then rename

The file: a [category] line starts a list; one item per line; lines starting with # are
comments. In [rhyme], a rhyme is several lines, and a blank line starts the next rhyme.

    [right]
    সাবাশ!
    দারুণ!

    [rhyme]
    আয় আয় চাঁদ মামা
    টিপ দিয়ে যা

Categories and their delivery (the same as gemini_voice.py uses for the app's clips):
letter, sign, word, number, spelling, prompt, right, wrong, end, and rhyme (to hear how
Gemini reads a children's rhyme; not used by the app). Files are named by category and
position: build/batch/right/right-01.m4a, … (with --takes 3: right-01-t1.m4a, -t2, -t3).
Running again only makes what is missing, so it also continues after the daily limit.
Needs Python 3.10+ and ffmpeg.
"""
import argparse
import base64
import html
import io
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
API = "https://generativelanguage.googleapis.com/v1beta"
MODEL = "gemini-3.8-flash-tts"
VOICE = "Achernar"

# name → (delivery, where the chosen file goes in the app: {n} is the item's position)
CATEGORIES = {
    "letter":   ("soft, soothing and very clear, speaking slowly", "assets/audio/letters/<letter id>.m4a: v01–v11 vowels, c01–c39 consonants (RUNBOOK 4.3)"),
    "sign":     ("soft, soothing and very clear, speaking slowly", "assets/audio/signs/<key>.m4a: the key of the part in data/spelling.json"),
    "word":     ("soft, warm and cheerful, speaking slowly and clearly", "assets/audio/words/<card>.m4a: c01 for card c01-1, c01-2 for c01-2 (RUNBOOK 4.3)"),
    "number":   ("soft, warm and clear, speaking slowly", "assets/audio/numbers/<three digits>.m4a: 001 … 100"),
    "spelling": ("calm, soft and very clear, speaking very slowly", "assets/audio/spelling/<card>.m4a: named like the word (RUNBOOK 4.3)"),
    "prompt":   ("friendly, gentle and encouraging, speaking slowly", "assets/audio/ui/<listen-touch | spell | again>.m4a"),
    "right":    ("bright, happy and warm, a short joyful cheer", "assets/audio/ui/right-{n}.m4a"),
    "wrong":    ("gentle, kind and encouraging, never disappointed, speaking slowly", "assets/audio/ui/wrong-{n}.m4a"),
    "end":      ("very happy, excited and proud, bright and encouraging", "assets/audio/ui/praise-{n}.m4a"),
    "rhyme":    ("a playful, rhythmic recitation of a Bangla children's rhyme (ছড়া): sing-song, warm and smiling, "
                 "with a gentle beat and a small pause at the end of each line", "not used by the app: to hear how rhymes sound"),
}
ALIASES = {"letters": "letter", "signs": "sign", "words": "word", "numbers": "number", "prompts": "prompt",
           "praise": "end", "rhymes": "rhyme", "chhora": "rhyme", "ছড়া": "rhyme"}
TRIM = ("silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.05,areverse,"
        "silenceremove=start_periods=1:start_threshold=-60dB:start_silence=0.25,areverse,")
FINISH = "adelay=60,apad=pad_dur=0.15,loudnorm=I=-18:TP=-2:LRA=7"
FAKE = os.environ.get("BATCH_FAKE") == "1"          # testing without a key: a tone instead of speech


class Stop(Exception):
    """Google's daily limit: stop for today."""


# ---- the input file ------------------------------------------------------------------------

def read_lines(path: Path) -> dict:
    """{category: [text, …]} in file order. Rhymes may span lines; a blank line ends one."""
    lists, cat, block = {}, None, []
    def flush():
        if cat == "rhyme" and block:
            lists.setdefault(cat, []).append("\n".join(block))
        block.clear()
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        head = re.fullmatch(r"\[([^\]]+)\]", line)
        if head:
            flush()
            name = head.group(1).strip().lower()
            cat = ALIASES.get(name, name)
            if cat not in CATEGORIES:
                sys.exit(f"unknown category [{head.group(1)}]; use one of: {', '.join(CATEGORIES)}")
            continue
        if line.startswith("#"):
            continue
        if cat is None:
            if line:
                sys.exit(f"text before any [category] line: {line!r}")
            continue
        if cat == "rhyme":
            if line: block.append(line)
            else: flush()
        elif line:
            lists.setdefault(cat, []).append(line)
    flush()
    return lists


def example() -> str:
    ui = json.loads((ROOT / "data/ui.json").read_text(encoding="utf-8"))
    out = ["# Texts for scripts/gemini_batch.py: one item per line under a [category] heading.",
           "# Categories: " + ", ".join(CATEGORIES) + ".", ""]
    for cat, key in (("right", "right"), ("wrong", "wrong"), ("end", "praise")):
        out.append(f"[{cat}]")
        out += [p["text"] for p in ui.get(key, [])]
        out.append("")
    out += ["[prompt]", ui["prompts"]["listen-touch"], ui["prompts"]["spell"], ui["prompts"]["again"], "",
            "[rhyme]", "আয় আয় চাঁদ মামা", "টিপ দিয়ে যা", "চাঁদের কপালে চাঁদ", "টিপ দিয়ে যা", ""]
    return "\n".join(out)


# ---- the voice ------------------------------------------------------------------------------

def load_state() -> dict:
    f = ROOT / "build/gemini/state.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.is_file() else {}


def pick_voice(choice: str | None, state: dict) -> str:
    designed = [d["id"] if isinstance(d, dict) else d for d in state.get("designed", [])]
    if choice and choice.isdigit():
        n = int(choice)
        if not 1 <= n <= len(designed):
            sys.exit(f"there are {len(designed)} designed voice(s): see `python3 scripts/gemini_batch.py voices`")
        return designed[n - 1]
    return choice or state.get("voice") or (designed[0] if designed else VOICE)


def list_voices(state: dict) -> None:
    designed = state.get("designed", [])
    if not designed:
        print("No designed voices yet (make them with: python3 scripts/gemini_voice.py design). Default:", VOICE)
        return
    chosen = state.get("voice")
    for i, d in enumerate(designed, 1):
        vid = d["id"] if isinstance(d, dict) else d
        about = d.get("persona") or d.get("name") or d.get("description", "") if isinstance(d, dict) else ""
        print(f"{i:>2}. {vid}{'   ← chosen' if vid == chosen else ''}{'   ' + str(about)[:70] if about else ''}")
    print(f"\nModel: {state.get('model') or MODEL}. Use one with --voice N (or keep the chosen one).")


# ---- Google ----------------------------------------------------------------------------------

def to_wav(data: bytes, rate: int = 24000) -> bytes:
    if data[:4] == b"RIFF":
        return data
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate); w.writeframes(data[: len(data) // 2 * 2])
    return buf.getvalue()


def fake_wav(text: str) -> bytes:
    import array, math
    n = int(24000 * min(4.0, 0.4 + 0.07 * len(text)))
    return to_wav(array.array("h", (int(6000 * math.sin(2 * math.pi * 330 * i / 24000)) for i in range(n))).tobytes())


def find_audio(obj):
    found = None
    if isinstance(obj, dict):
        if obj.get("type") == "audio" and isinstance(obj.get("data"), str):
            found = obj
        for v in obj.values():
            found = find_audio(v) or found
    elif isinstance(obj, list):
        for v in obj:
            found = find_audio(v) or found
    return found


def synthesize(key: str, model: str, voice: str, text: str, style: str) -> bytes:
    if FAKE:
        return fake_wav(text)
    item = {"type": "text", "text": text}
    if model.startswith("gemini-3.8"):
        item["annotations"] = [{"type": "speech_metadata", "style": style}]      # the text itself is read verbatim
    else:
        item["text"] = f"Say this in a {style} voice: {text}"
    body = {"model": model, "input": [{"type": "user_input", "content": [item]}],
            "response_format": {"type": "audio"}, "generation_config": {"speech_config": [{"voice": voice}]}}
    req = urllib.request.Request(f"{API}/interactions", data=json.dumps(body).encode("utf-8"), method="POST",
                                 headers={"x-goog-api-key": key, "Content-Type": "application/json"})
    for attempt in range(6):
        try:
            with urllib.request.urlopen(req, timeout=180) as r:
                audio = find_audio(json.loads(r.read().decode("utf-8")))
            if audio:
                return to_wav(base64.b64decode(audio["data"]))
            wait = 5
            print("    the answer had no audio; asking again")
        except urllib.error.HTTPError as e:
            raw = e.read().decode("utf-8", "replace")
            message = raw[:400]
            try:
                message = json.loads(raw).get("error", {}).get("message", message)
            except ValueError:
                pass
            if e.code == 429:
                if "per day" in message.lower() or "PerDay" in raw:
                    raise Stop(message)
                m = re.search(r"retry in\s+(?:(\d+)h)?\s*(?:(\d+)m)?\s*(?:([\d.]+)s)?", message)
                wait = (int(m.group(1) or 0) * 3600 + int(m.group(2) or 0) * 60 + float(m.group(3) or 0)) if m and any(m.groups()) else 20 * (attempt + 1)
                print(f"    Google asks to slow down: waiting {wait:.0f} s")
            elif e.code >= 500:
                wait = 5 * 2 ** attempt
                print(f"    server error {e.code}; trying again in {wait} s")
            else:
                sys.exit(f"Gemini API error {e.code}: {message}")
        except urllib.error.URLError as e:
            wait = 5 * 2 ** attempt
            print(f"    network problem ({e.reason}); trying again in {wait} s")
        time.sleep(wait)
    raise Stop("still failing after several tries")


def encode(raw: Path, out: Path) -> None:
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(raw), "-af", TRIM + FINISH, "-ac", "1", "-ar", "24000",
                    "-c:a", "aac", "-b:a", "64k", str(out)], check=True)


# ---- the listening page ------------------------------------------------------------------------

def write_page(out_dir: Path, manifest: dict) -> Path:
    sections = []
    for cat in CATEGORIES:
        items = [m for m in manifest.values() if m["category"] == cat]
        if not items:
            continue
        rows = []
        for m in sorted(items, key=lambda m: m["n"]):
            takes = "".join(f'<div class="take"><audio controls preload="none" src="{html.escape(f)}"></audio><code>{html.escape(Path(f).name)}</code></div>'
                            for f in m["files"])
            text = html.escape(m["text"]).replace("\n", "<br>")
            rows.append(f'<div class="item"><div class="text"><b>{m["n"]}</b> <span lang="bn">{text}</span></div>'
                        f'<div class="to">→ <code>{html.escape(m["target"])}</code></div>{takes or "<em>not made yet</em>"}</div>')
        sections.append(f'<section><h2>{cat} <small>{html.escape(CATEGORIES[cat][0])}</small></h2>{"".join(rows)}</section>')
    out_dir.mkdir(parents=True, exist_ok=True)
    page = out_dir / "index.html"
    page.write_text(f"""<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Gemini batch</title>
<style>
body {{ font: 15px/1.5 system-ui, sans-serif; margin: 24px auto; max-width: 1000px; padding: 0 16px; background: #f6f1e4; color: #222; }}
section {{ background: #fff; border-radius: 12px; padding: 12px 16px; margin: 14px 0; box-shadow: 0 1px 3px #0002; }}
h2 {{ margin: 0 0 8px; }} h2 small {{ font-weight: 400; font-size: .8rem; color: #777; margin-left: 8px; }}
.item {{ padding: 8px 0; border-top: 1px solid #eee; }} .item:first-of-type {{ border-top: 0; }}
.text b {{ color: #9a6a39; margin-right: 6px; }} [lang=bn] {{ font-family: "Noto Serif Bengali", "Kohinoor Bangla", "Nirmala UI", serif; font-size: 1.1rem; }}
.to {{ color: #666; font-size: .85rem; margin: 2px 0 4px; }} code {{ background: #f1ece0; border-radius: 6px; padding: 1px 6px; font-size: .82rem; }}
.take {{ display: flex; align-items: center; gap: 10px; margin: 3px 0; }} .take audio {{ height: 32px; }}
</style>
<h1>Gemini batch: listen, pick, rename</h1>
<p>Copy the file you like to the place after the arrow, with that name. Then run <code>python3 scripts/build_data.py</code>.</p>
{''.join(sections)}
""", encoding="utf-8")
    return page


# ---- main --------------------------------------------------------------------------------------

def main():
    ap = argparse.ArgumentParser(description="Make many clips with Gemini TTS, by category, in the app's voice.")
    ap.add_argument("file", nargs="?", help="the texts, under [category] headings; or `voices` to list the voices")
    ap.add_argument("--example", action="store_true", help="print a starting file with every category")
    ap.add_argument("--voice", help="a designed voice's number (as in `gemini_voice.py use 1`), or a voice name")
    ap.add_argument("--model", help=f"the TTS model (default: gemini_voice.py's choice, else {MODEL})")
    ap.add_argument("--only", help="only these categories, e.g. right,wrong")
    ap.add_argument("--takes", type=int, default=1, help="takes of each item (default 1)")
    ap.add_argument("--redo", action="store_true", help="make the chosen categories again, even what exists")
    ap.add_argument("--style", help="one delivery for everything, instead of each category's own")
    ap.add_argument("--out", default=str(ROOT / "build/batch"), help="where the clips go (default build/batch)")
    ap.add_argument("--rpm", type=float, default=8, help="requests per minute (default 8)")
    a = ap.parse_args()

    state = load_state()
    if a.example:
        print(example()); return
    if a.file == "voices":
        list_voices(state); return
    if not a.file:
        ap.error("give a file of texts (see --example), or `voices`")
    lists = read_lines(Path(a.file))
    only = {ALIASES.get(c.strip(), c.strip()) for c in (a.only or "").split(",") if c.strip()}
    if only - set(CATEGORIES):
        sys.exit(f"unknown categories: {', '.join(sorted(only - set(CATEGORIES)))}")
    out_dir = Path(a.out)
    manifest_file = out_dir / "batch.json"
    manifest = json.loads(manifest_file.read_text(encoding="utf-8")) if manifest_file.is_file() else {}
    todo = []
    for cat, texts in lists.items():
        if only and cat not in only:
            continue
        width = 3 if len(texts) > 99 else 2
        for n, text in enumerate(texts, 1):
            name = f"{cat}-{n:0{width}d}"
            files = [f"{cat}/{name}.m4a"] if a.takes == 1 else [f"{cat}/{name}-t{k}.m4a" for k in range(1, a.takes + 1)]
            target = CATEGORIES[cat][1].replace("{n}", str(n))
            prev = manifest.get(name)
            if prev and prev["text"] != text:                          # the text changed: make it again
                prev = None
            manifest[name] = {"category": cat, "n": n, "text": text, "target": target,
                              "files": [f for f in files if (out_dir / f).is_file() and prev and not a.redo]}
            todo += [(name, f) for f in files if a.redo or not prev or not (out_dir / f).is_file()]
    page = write_page(out_dir, manifest) if manifest else None
    if not todo:
        print(f"Nothing to make: everything exists. Listen: {page}" if page else "No texts found.")
        return
    if not shutil.which("ffmpeg"):
        sys.exit("ffmpeg is needed (brew install ffmpeg / apt install ffmpeg)")
    key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY") or ""
    if not key and not FAKE:
        sys.exit("Set GEMINI_API_KEY first (the same key as for gemini_voice.py).")
    model = a.model or state.get("model") or MODEL
    voice = pick_voice(a.voice, state)
    print(f"{len(todo)} clip(s) to make with {model}, voice {voice}, into {out_dir}")

    gap, last, made = 60.0 / max(a.rpm, 0.1), 0.0, 0
    try:
        for name, rel in todo:
            item = manifest[name]
            style = a.style or CATEGORIES[item["category"]][0]
            dst = out_dir / rel
            raw = dst.parent / "raw" / (dst.stem + ".wav")
            raw.parent.mkdir(parents=True, exist_ok=True)
            wait = last + gap - time.monotonic()
            if wait > 0 and not FAKE:
                time.sleep(wait)
            last = time.monotonic()
            print(f"  {rel:28} {item['text'].splitlines()[0][:40]}")
            raw.write_bytes(synthesize(key, model, voice, item["text"], style))
            encode(raw, dst)
            if rel not in item["files"]:
                item["files"].append(rel)
            manifest_file.parent.mkdir(parents=True, exist_ok=True)
            manifest_file.write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
            made += 1
    except Stop as why:
        print(f"\nStopped after {made} clip(s): {why}\nRun the same command again later: it continues where it stopped.")
    except KeyboardInterrupt:
        print(f"\nStopped after {made} clip(s).")
    page = write_page(out_dir, manifest)
    print(f"\n{made} clip(s) made. Listen, then rename: {page}")


if __name__ == "__main__":
    main()
