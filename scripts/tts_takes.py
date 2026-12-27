#!/usr/bin/env python3
"""Make a few clear takes of any Bangla text with Google's Gemini TTS, as m4a, to listen and pick.

For fixing single clips without the full voice pipeline:

    export GEMINI_API_KEY=...                         # the same key as for gemini_voice.py
    python3 scripts/tts_takes.py --list               # the numbered lines, with suggested file names
    python3 scripts/tts_takes.py                      # every line in LINES below, 3 takes each
    open build/takes/index.html                       # listen and pick (any browser)
    python3 scripts/tts_takes.py --only 4,5 --more 2  # two more takes of lines 4 and 5
    python3 scripts/tts_takes.py --file lines.txt     # one text per line, instead of LINES

Each take asks for the same voice, with a slightly different clarity hint, so they differ:
take 1 is delivered like the app's other clips, and later ones stress a complete, clear
ending (for words like আম and ডাব, whose last sound gets lost). Running again only fills in
missing takes, so it also continues after Google's daily limit. Delete a line's folder
in build/takes to start that line over.

The page suggests where a take belongs (from data/*.json) when the text matches a word,
spelling, number, letter or sign name; copy the chosen take-N.m4a there and rename it.
It uses the voice and model chosen for scripts/gemini_voice.py (build/gemini/state.json)
when present. Needs ffmpeg. The raw WAV of every take is kept in its raw/ folder.
"""
import argparse
import array
import base64
import hashlib
import html
import io
import json
import os
import re
import shutil
import subprocess
import sys
import time
import unicodedata
import urllib.error
import urllib.request
import wave
from pathlib import Path

# ---- the texts: one per line (edit freely) ---------------------------------------------------------
LINES = [
    "আম",
    "আম্\u200c",                    # with a visible হসন্ত
    "আআম",
    "ডাব\u200d্",                   # as typed: ZWJ + হসন্ত
    "ডাব",
    "ভাল্লুক",
    "হ্রস্ব ই, চন্দ্রবিন্দু, দ, হ্রস্ব উ-কার, র",
    "ঋ, মূর্ধন্য ষ, হ্রস্ব ই-কার",
    "ঋ, ত, হ্রস্ব উ-কার",
    "গ, র, উ-কার",
    "ঘ, ড-য়ে শূন্য ড়, হ্রস্ব ই-কার",
    "ম, ই-কার, ঞ, আ-কার",
    "দ, হ্রস্ব ই",
    "প, আ-কার, খ, হ্রস্ব ই-কার",
    "ফ, হ্রস্ব উ-কার, ল",
    "ভ, আ-কার, ল, ল, যুক্ত, ক",
    "র, আ-কার, দন্ত্য ন, দীর্ঘ ঈ",
    "দন্ত্য স, আ-কার, প",
    "স্বরে আ, মূর্ধন্য ষ, আ-কার, ঢ-য়ে শূন্য ঢ়",
    "চ, আ-কার, চন্দ্রবিন্দু, দ",
    "রেফ্\u200c",                    # with a visible হসন্ত
    "রেফ",
    "আঠারো",
    "আটাশ",
    "আটাশি",
    "একশো",
]

API = "https://generativelanguage.googleapis.com/v1beta"
MODEL = "gemini-3.8-flash-tts"
VOICE = "Achernar"
# the delivery of the app's own clips (scripts/gemini_voice.py), by kind of text
STYLES = {
    "letters": "soft, soothing and very clear, speaking slowly",
    "signs": "soft, soothing and very clear, speaking slowly",
    "words": "soft, warm and cheerful, speaking slowly and clearly",
    "numbers": "soft, warm and clear, speaking slowly",
    "spelling": "calm, soft and very clear, speaking very slowly",
    "instruction": "friendly, gentle and encouraging, speaking slowly, A kind, calm Bangladeshi mother in her early thirties with a soft, light and tender voice and clear standard "
               "Bangladeshi Bangla pronunciation, speaking slowly and patiently to her little child."
}
# added to the style for take 1, 2, 3, … (repeating), so the takes differ in a useful way
CLEAR = [
    "",
    ", friendly, gentle and encouraging, speaking slowly, A kind, calm Bangladeshi mother in her early thirties with a soft, light and tender voice and clear standard "
               "Bangladeshi Bangla pronunciation, speaking slowly and patiently to her little child. pronouncing every sound fully, including the last consonant",
    ", friendly, gentle and encouraging, speaking slowly, A kind, calm Bangladeshi mother in her early thirties with a soft, light and tender voice and clear standard "
               "Bangladeshi Bangla pronunciation, speaking slowly and patiently to her little child. a little slower, with a clear and complete ending on the final sound",
    ", friendly, gentle and encouraging, speaking slowly, A kind, calm Bangladeshi mother in her early thirties with a soft, light and tender voice and clear standard "
               "Bangladeshi Bangla pronunciation, speaking slowly and patiently to her little child. articulating each consonant distinctly and letting the last sound finish gently",
]
# ffmpeg clean-up like the app's clips, but gentler at the end so soft final sounds (ম, ব) stay
TRIM = ("silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.05,areverse,"
        "silenceremove=start_periods=1:start_threshold=-60dB:start_silence=0.25,areverse,")
FINISH = "adelay=60,apad=pad_dur=0.15,loudnorm=I=-18:TP=-2:LRA=7"
FAKE = os.environ.get("TAKES_FAKE") == "1"          # testing without a key: a tone instead of speech
ZW = {"\u200c", "\u200d"}
NUMBER_ALIASES = {"একশো": 100, "একশ": 100, "আটাশি": 88}


class Stop(Exception):
    """Google's daily limit: stop for today."""


# ---- audio ------------------------------------------------------------------------------------------

def to_wav(data: bytes, rate: int = 24000) -> bytes:
    """Gemini 3.8 returns a WAV file; older TTS models return raw 16-bit 24 kHz PCM."""
    if data[:4] == b"RIFF":
        return data
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(data[: len(data) // 2 * 2])
    return buf.getvalue()


def fake_wav(text: str, rate: int = 24000) -> bytes:
    import math
    n = int(rate * min(3.0, 0.4 + 0.08 * len(text)))
    tone = array.array("h", (int(6000 * math.sin(2 * math.pi * 330 * i / rate)) for i in range(n)))
    return to_wav(tone.tobytes(), rate)


def encode(raw: Path, out: Path, trim: bool) -> None:
    chain = (TRIM if trim else "") + FINISH
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(raw), "-af", chain, "-ac", "1", "-ar", "24000",
                    "-c:a", "aac", "-b:a", "64k", str(out)], check=True)


# ---- Google -----------------------------------------------------------------------------------------

def find_audio(obj):
    """The last {"type": "audio", "data": ...} block anywhere in a response."""
    found = None
    if isinstance(obj, dict):
        if obj.get("type") == "audio" and isinstance(obj.get("data"), str):
            found = obj
        for value in obj.values():
            found = find_audio(value) or found
    elif isinstance(obj, list):
        for value in obj:
            found = find_audio(value) or found
    return found


def synthesize(key: str, model: str, voice: str, text: str, style: str) -> bytes:
    if FAKE:
        return fake_wav(text)
    item = {"type": "text", "text": text}
    if model.startswith("gemini-3.8"):
        item["annotations"] = [{"type": "speech_metadata", "style": style}]   # the text itself is read verbatim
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
            text_ = e.read().decode("utf-8", "replace")
            message = text_[:400]
            try:
                message = json.loads(text_).get("error", {}).get("message", message)
            except ValueError:
                pass
            if e.code == 429:
                if "per day" in message.lower() or "PerDay" in text_:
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


# ---- names: where a take could go --------------------------------------------------------------------

def norm(text: str) -> str:
    t = "".join(c for c in unicodedata.normalize("NFC", text) if c not in ZW).strip()
    t = re.sub(r"(হ্রস্ব|দীর্ঘ)\s+(?=\S+-কার)", "", t)            # "হ্রস্ব উ-কার" and "উ-কার" are the same part
    t = re.sub(r"\s*,\s*", ", ", t)
    return t.rstrip("্").strip()


def clip_name(path: str | None, card_id: str, kind: str) -> str:
    """The card's own path, or the one the app would use: c01-1 → c01, c01-2 → c01-2."""
    if path:
        return path
    base = card_id[:-2] if card_id.endswith("-1") else card_id
    return f"assets/audio/{kind}/{base}.m4a"


def load_names(root: Path) -> dict:
    """Normalized text → (kind, [suggested paths]), from the app's data files."""
    names: dict[str, tuple[str, list]] = {}

    def add(text, kind, path):
        if text and path:
            k, paths = names.setdefault(norm(text), (kind, []))
            if path not in paths:
                paths.append(path)

    read = lambda name: json.loads((root / "data" / name).read_text(encoding="utf-8")) if (root / "data" / name).is_file() else None  # noqa: E731
    for letter in read("letters.json") or []:
        add(letter.get("name"), "letters", letter.get("audio"))
        for w in letter.get("words", []):
            add(w.get("word"), "words", clip_name(w.get("audio"), w.get("id", ""), "words"))
            add(w.get("spellingText"), "spelling", clip_name(w.get("spelling"), w.get("id", ""), "spelling"))
    for n in read("numbers.json") or []:
        add(n.get("word"), "numbers", n.get("audio"))
    for p in (read("spelling.json") or {}).get("parts", []):
        for text in (p.get("speak"), p.get("label")):
            add(text, "signs", f"assets/audio/signs/{p['key']}.m4a")
    return names


def classify(text: str, names: dict) -> tuple[str, list]:
    key = norm(text)
    if key in names:
        return names[key]
    loose = re.sub(r"(.)\1+", r"\1", key)                             # "আআম" → "আম"
    if loose in names:
        kind, paths = names[loose]
        return kind, paths
    if "," in text:
        return "spelling", []
    if key in NUMBER_ALIASES:                                         # other ways of saying a number
        return "numbers", [f"assets/audio/numbers/{NUMBER_ALIASES[key]:03d}.m4a"]
    return "words", []


# ---- the listening page ---------------------------------------------------------------------------------

def write_page(out_dir: Path, entries: list) -> Path:
    rows = []
    for e in entries:
        takes = "".join(
            f'<div class="take"><span>take {t["n"]}</span><audio controls preload="none" src="{html.escape(t["file"])}"></audio>'
            f'<code>{html.escape(t["file"])}</code><small>{html.escape(t["hint"])}</small></div>' for t in e["takes"])
        where = "".join(f"<code>{html.escape(p)}</code>" for p in e["suggest"]) or "<em>no match in data/*.json: name it yourself</em>"
        rows.append(f'<section><h2><b>{e["n"]}</b> <span lang="bn">{html.escape(e["text"])}</span> <i>{e["kind"]}</i></h2>'
                    f'<p class="to">copy the best take to: {where}</p>{takes or "<p><em>no takes yet</em></p>"}</section>')
    page = out_dir / "index.html"
    page.write_text(f"""<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Takes</title>
<style>
body {{ font: 15px/1.5 system-ui, sans-serif; margin: 24px auto; max-width: 980px; padding: 0 16px; background: #f6f1e4; color: #222; }}
h1 {{ font-size: 1.4rem; }} section {{ background: #fff; border-radius: 12px; padding: 12px 16px; margin: 12px 0; box-shadow: 0 1px 3px #0002; }}
h2 {{ font-size: 1.25rem; margin: 0 0 4px; }} h2 b {{ color: #9a6a39; margin-right: 6px; }} h2 i {{ font-size: .8rem; color: #777; font-style: normal; margin-left: 8px; }}
[lang=bn] {{ font-family: "Noto Serif Bengali", "Kohinoor Bangla", "Nirmala UI", serif; }}
.to {{ margin: 0 0 8px; color: #555; }} code {{ background: #f1ece0; border-radius: 6px; padding: 1px 6px; margin-right: 6px; font-size: .85rem; }}
.take {{ display: flex; align-items: center; gap: 10px; flex-wrap: wrap; margin: 4px 0; }} .take span {{ width: 48px; color: #555; }}
.take audio {{ height: 34px; }} .take small {{ color: #888; }}
</style>
<h1>Takes: listen, pick, copy</h1>
<p>Each line has its takes below. Copy the one you like to the suggested place (rename <code>take-N.m4a</code>).
More takes: <code>python3 scripts/tts_takes.py --only 4 --more 2</code></p>
{''.join(rows)}
""", encoding="utf-8")
    return page


# ---- main ------------------------------------------------------------------------------------------------

def main():
    here = Path(__file__).resolve().parent
    default_root = here.parent if (here.parent / "data").is_dir() else Path.cwd()
    p = argparse.ArgumentParser(description="Clear takes of Bangla texts with Gemini TTS, as m4a.")
    p.add_argument("--list", action="store_true", help="show the numbered lines and suggested names, then stop")
    p.add_argument("--only", help="line numbers, e.g. 4,5 or 7-9")
    p.add_argument("--takes", type=int, default=3, help="takes each line should have (default 3)")
    p.add_argument("--more", type=int, default=0, help="add this many new takes to the chosen lines")
    p.add_argument("--file", help="a text file with one text per line, instead of LINES")
    p.add_argument("--kind", choices=sorted(STYLES), help="treat every chosen line as this kind of text")
    p.add_argument("--voice", help="a voice name or designed voice id (default: the one gemini_voice.py uses)")
    p.add_argument("--model", help=f"the TTS model (default: gemini_voice.py's choice, else {MODEL})")
    p.add_argument("--no-trim", action="store_true", help="keep the silence at both ends (only even out the loudness)")
    p.add_argument("--out", help="where to put the takes (default build/takes)")
    p.add_argument("--rpm", type=float, default=8, help="requests per minute (default 8)")
    p.add_argument("--root", default=str(default_root), help="the app folder, for data/*.json and the chosen voice")
    a = p.parse_args()

    root = Path(a.root).resolve()
    lines = [t.strip() for t in (Path(a.file).read_text(encoding="utf-8").splitlines() if a.file else LINES)]
    lines = [t for t in lines if t and not t.startswith("#")]
    chosen = set()
    for part in (a.only or "").split(","):
        if "-" in part.strip():
            lo, hi = part.split("-")
            chosen.update(range(int(lo), int(hi) + 1))
        elif part.strip():
            chosen.add(int(part))
    names = load_names(root)
    out_dir = Path(a.out).resolve() if a.out else root / "build" / "takes"
    manifest_file = out_dir / "takes.json"
    manifest = json.loads(manifest_file.read_text(encoding="utf-8")) if manifest_file.is_file() else {}

    entries = []
    for n, text in enumerate(lines, 1):
        kind, suggest = classify(text, names)
        kind = a.kind if a.kind and (not chosen or n in chosen) else kind
        slug = re.sub(r"[\s,]+", "_", "".join(c for c in unicodedata.normalize("NFC", text) if c not in ZW)).strip("_")[:28]
        folder = f"{slug}-{hashlib.sha1(text.encode('utf-8')).hexdigest()[:6]}"
        takes = sorted(manifest.get(folder, {}).get("takes", []), key=lambda t: t["n"])
        takes = [t for t in takes if (out_dir / t["file"]).is_file()]
        entries.append({"n": n, "text": text, "kind": kind, "suggest": suggest, "folder": folder, "takes": takes})

    if a.list:
        for e in entries:
            print(f"{e['n']:>3}  {e['text']:<42} {e['kind']:<9} {len(e['takes'])} take(s)  → {', '.join(e['suggest']) or '(name it yourself)'}")
        return

    todo = []
    for e in entries:
        if chosen and e["n"] not in chosen:
            continue
        start = (e["takes"][-1]["n"] if e["takes"] else 0) + 1              # new takes never overwrite old ones
        count = a.more if a.more else max(0, a.takes - len(e["takes"]))
        todo += [(e, k) for k in range(start, start + count)]
    if not todo:
        print(f"Nothing to do: every chosen line has its takes. Listen: {write_page(out_dir, entries)}")
        print("For more: --more 2 (optionally with --only 4,5).")
        return
    if not shutil.which("ffmpeg"):
        sys.exit("ffmpeg is needed (brew install ffmpeg / apt install ffmpeg)")
    key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY") or ""
    if not key and not FAKE:
        sys.exit("Set GEMINI_API_KEY first (the same key as for gemini_voice.py).")
    state_file = root / "build/gemini/state.json"
    state = json.loads(state_file.read_text(encoding="utf-8")) if state_file.is_file() else {}
    designed = [d["id"] for d in state.get("designed", [])]
    model = a.model or state.get("model") or MODEL
    voice = a.voice or state.get("voice") or (designed[0] if designed else VOICE)
    print(f"{len(todo)} take(s) to make with {model}, voice {voice}, into {out_dir}")

    gap, last, made = 60.0 / max(a.rpm, 0.1), 0.0, 0
    try:
        for e, k in todo:
            hint = CLEAR[(k - 1) % len(CLEAR)]
            style = STYLES[e["kind"]] + hint
            folder = out_dir / e["folder"]
            (folder / "raw").mkdir(parents=True, exist_ok=True)
            sleep = last + gap - time.monotonic()
            if sleep > 0 and not FAKE:
                time.sleep(sleep)
            last = time.monotonic()
            print(f"  {e['n']:>3} {e['text']}  take {k}")
            raw = folder / "raw" / f"take-{k}.wav"
            raw.write_bytes(synthesize(key, model, voice, e["text"], style))
            encode(raw, folder / f"take-{k}.m4a", trim=not a.no_trim)
            e["takes"].append({"n": k, "file": f"{e['folder']}/take-{k}.m4a", "hint": hint.strip(", ") or "like the app's other clips"})
            manifest[e["folder"]] = {"text": e["text"], "kind": e["kind"], "takes": e["takes"]}
            manifest_file.parent.mkdir(parents=True, exist_ok=True)
            manifest_file.write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
            made += 1
    except Stop as why:
        print(f"\nStopped after {made} take(s): {why}\nRun the same command again later: it continues where it stopped.")
    except KeyboardInterrupt:
        print(f"\nStopped after {made} take(s).")
    page = write_page(out_dir, entries)
    print(f"\n{made} take(s) made. Listen and pick: {page}")


if __name__ == "__main__":
    main()
