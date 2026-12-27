#!/usr/bin/env python3
"""ছড়া recitation with Google Gemini TTS: one recording per verse, read in a soft, soothing voice for
small children, in standard Bangladeshi Bangla.

The verses come from the same poem.txt as scripts/rhymes.py (numbered verses, or stanzas under
শিরোনাম: and লেখক:; see docs/rhymes.md), and every verse gets the file name the app expects, so the
recordings go straight into the app:

    export GEMINI_API_KEY=...                                    # never paste the key into code or chat
    python3 scripts/rhyme_voice.py ~/rhymes/khokon                # female voice → ~/rhymes/khokon-female/01.wav …
    python3 scripts/rhyme_voice.py ~/rhymes/khokon --voice male   # male voice   → ~/rhymes/khokon-male/01.wav …
    python3 scripts/rhyme_voice.py ~/rhymes/khokon --audition     # verse 1 in a few voices → ~/rhymes/khokon-female-audition/
    python3 scripts/rhymes.py update r02 ~/rhymes/khokon-female   # then the app's rhyme r02 gets these voices

For a rhyme that is not in the app yet: add it first (python3 scripts/rhymes.py add ~/rhymes/khokon),
then update it with the voice folder as above. Or write the voices into the rhyme's own folder
(--out ~/rhymes/khokon) before adding it: add takes poem.txt, pictures and recordings together.

Options:
    --voice female|male        who reads (default female)
    --prebuilt NAME            a Gemini prebuilt voice instead of a designed one (remembered for this reader)
    --redesign                 design a new voice for this reader; the old one is forgotten
    --mood gentle|lullaby|playful|cheerful   how the rhyme is read (default gentle)
    --note "..."               anything more for the reading, in English ("a little faster", "very sleepy")
    --announce                 the first verse starts with the rhyme's title and author
    --no-pauses                no short pause at the end of each line
    --verses 1,3-5             only these verses (with --force they are made again)
    --takes N                  N takes of every verse, each a full set in take1/, take2/ … (default 1)
    --out FOLDER               where the files go (default: beside the rhyme's folder, <name>-female or <name>-male)
    --force                    make again what already exists
    --rpm N                    requests per minute (default 8, free-tier friendly)

The voice stays the same from rhyme to rhyme:
* --voice female uses, in this order: the voice chosen earlier for rhymes (--prebuilt or --redesign);
  else the app's own Gemini voice from scripts/gemini_voice.py, so the rhymes sound like the letters;
  else it designs one. --voice male uses its earlier voice, or designs one. The choices are kept in
  build/gemini/rhyme-voices.json.
* Voice design carries what lasts: a warm, soft woman's or man's voice with a natural Dhaka accent
  (bn-BD). Every verse gets the same reading note (speech_metadata): soothing and smiling, the rhyme's
  beat kept clearly, slow and clear, with a short pause at each line end (<short pause>, a 3.8 feature).

Re-running skips verses already made (--force redoes them), so a run that stops at the daily limit can
simply be started again. Offline self-test (no key, no network, tones instead of speech):
    TTS_FAKE=1 python3 scripts/rhyme_voice.py ~/rhymes/khokon --out /tmp/khokon-voice
"""
from __future__ import annotations

import argparse
import array
import base64
import io
import json
import math
import os
import re
import sys
import time
import urllib.error
import urllib.request
import wave
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from rhymes import read_poem, numbered, SOUNDS  # noqa: E402  the same poem.txt rules and file names as rhymes.py

ROOT = HERE.parent
API = "https://generativelanguage.googleapis.com/v1beta"
MODEL = "gemini-3.8-flash-tts"
FAKE = os.environ.get("TTS_FAKE") == "1" or os.environ.get("GEMINI_FAKE") == "1"
STATE = ROOT / "build/gemini/rhyme-voices.json"          # the voices chosen for rhymes
APP_STATE = ROOT / "build/gemini/state.json"             # scripts/gemini_voice.py: the app's own voice

# What lasts goes into the designed voice: who reads, timbre, accent.
DESIGNS = {
    "female": ("A warm, soothing young Bangladeshi woman in her late twenties with a soft, sweet and gentle voice, like a "
               "loving mother or a kind preschool teacher reciting Bangla rhymes to small children. Clear standard "
               "Bangladeshi Bangla with a natural Dhaka accent; every sound crisp and easy for a little child to follow."),
    "male": ("A warm, soothing Bangladeshi man in his early thirties with a soft, calm and kind voice, gentle rather than "
             "deep, like a loving father or a friendly preschool teacher reciting Bangla rhymes to small children. Clear "
             "standard Bangladeshi Bangla with a natural Dhaka accent; every sound crisp and easy for a little child to follow."),
}
# Prebuilt voices that sound soft and kind; they carry no accent of their own, so the reading note adds it.
PREBUILT = {"female": ["Sulafat", "Achernar", "Vindemiatrix", "Despina"],
            "male": ["Achird", "Algieba", "Umbriel", "Iapetus"]}
ACCENT = "a soft, kind voice speaking standard Bangladeshi Bangla with a natural Dhaka accent"
# How a rhyme is read: the same note for every verse.
READING = ("reciting a Bangla children's rhyme (chhora) to a small child: soothing, warm and smiling; keep the rhyme's "
           "beat and rhythm clearly, with a gentle sing-song lilt but not singing; slow and unhurried, every word clear "
           "and easy to follow; a short pause at the end of each line; soft, never loud or dramatic")
MOODS = {
    "gentle": "calm and tender",
    "lullaby": "a bedtime lullaby: very soft, slow and dreamy, the ends of the lines drawn out gently",
    "playful": "playful and amused, with a twinkle in the voice, as if sharing a funny secret, still gentle",
    "cheerful": "bright and cheerful, light and bouncy, still gentle",
}


# ---- API (the same requests as scripts/gemini_voice.py) ------------------------------------------

class ApiError(Exception):
    def __init__(self, code: int, message: str, retry_after: float | None = None, daily: bool = False):
        super().__init__(f"HTTP {code}: {message}" if code else message)
        self.code, self.retry_after, self.daily = code, retry_after, daily


def http(method: str, path: str, key: str, body: dict | None = None) -> dict:
    if FAKE:
        return fake_response(path, body)
    req = urllib.request.Request(
        f"{API}/{path}", method=method,
        data=json.dumps(body).encode("utf-8") if body is not None else None,
        headers={"x-goog-api-key": key, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        text = e.read().decode("utf-8", "replace")
        try:
            err = json.loads(text).get("error", {})
        except ValueError:
            err = {}
        message = err.get("message") or text[:300]
        retry, daily = None, "per day" in message.lower() or "PerDay" in text
        for d in err.get("details", []) or []:
            m = re.match(r"([\d.]+)s", str(d.get("retryDelay", "")))
            retry = float(m.group(1)) if m else retry
        raise ApiError(e.code, message, retry, daily) from None
    except urllib.error.URLError as e:
        raise ApiError(0, f"network: {e.reason}") from None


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


def wav_bytes(rate: int, samples) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(array.array("h", samples).tobytes())
    return buf.getvalue()


def to_wav(data: bytes, rate: int = 24000) -> bytes:
    """Gemini 3.8 returns a WAV file; older TTS models return raw 16-bit 24 kHz PCM."""
    return data if data[:4] == b"RIFF" else wav_bytes(rate, array.array("h", data[: len(data) // 2 * 2]))


def seconds(wav: bytes) -> float:
    with wave.open(io.BytesIO(wav)) as w:
        return w.getnframes() / w.getframerate()


def synthesize(key: str, model: str, voice: str, text: str, style: str) -> bytes:
    item = {"type": "text", "text": text}
    if model.startswith("gemini-3.8"):
        item["annotations"] = [{"type": "speech_metadata", "style": style}]   # the text is read verbatim
    else:
        item["text"] = f"Say the following in {style}: {text}"
    body = {
        "model": model,
        "input": [{"type": "user_input", "content": [item]}],
        "response_format": {"type": "audio"},
        "generation_config": {"speech_config": [{"voice": voice}]},
    }
    audio = find_audio(http("POST", "interactions", key, body))
    if not audio:
        raise ApiError(0, "the response had no audio")
    return to_wav(base64.b64decode(audio["data"]))


def design(key: str, model: str, gender: str, pacer) -> str:
    body = {"store": True, "voice": {
        "model": model, "type": "prompted", "display_name": f"ছড়া {gender}",
        "gender": gender, "language_code": "bn-BD", "prompted": {"input": DESIGNS[gender]}}}
    resp = call(lambda: http("POST", "voices", key, body), pacer)
    vid = resp.get("id") or str(resp.get("name", "")).split("/")[-1]
    if not vid:
        raise ApiError(0, f"no voice id came back (response keys: {', '.join(resp)})")
    return vid


class Pacer:
    """Keeps requests under a requests-per-minute budget."""
    def __init__(self, rpm: float):
        self.gap, self.last = 60.0 / max(rpm, 0.1), 0.0

    def wait(self) -> None:
        sleep = self.last + self.gap - time.monotonic()
        if sleep > 0 and not FAKE:
            time.sleep(sleep)
        self.last = time.monotonic()


def call(fn, pacer: Pacer, tries: int = 6):
    """Retries network errors, server errors and per-minute rate limits; anything else is raised."""
    for attempt in range(tries):
        pacer.wait()
        try:
            return fn()
        except ApiError as e:
            if not (e.code == 0 or e.code >= 500 or (e.code == 429 and not e.daily)):
                raise
            delay = e.retry_after or min(90, 10 * 2 ** attempt)
            print(f"    {e}; trying again in {delay:.0f} s")
            if not FAKE:
                time.sleep(delay)
    raise ApiError(429, f"still failing after {tries} tries")


# ---- offline stand-in ------------------------------------------------------------------------

_fake_ids = 0


def fake_response(path: str, body: dict) -> dict:
    global _fake_ids
    if path == "voices":
        _fake_ids += 1
        return {"id": f"voice_fake{_fake_ids}"}
    rate = 24000
    text = body["input"][0]["content"][0]["text"]
    length = 0.6 + 0.07 * len(text)                          # about as long as the verse would take
    tone = [int(6000 * math.sin(2 * math.pi * 220 * t / rate)) for t in range(int(rate * length))]
    return {"outputs": [{"type": "audio", "data": base64.b64encode(wav_bytes(rate, tone)).decode()}]}


# ---- the rhyme -------------------------------------------------------------------------------

def spoken(lines: list[str], model: str, pauses: bool, title: str | None = None, author: str | None = None) -> str:
    """A verse as sent: its lines, a short pause after each (3.8 models); with --announce the first
    verse starts with the title and the author."""
    tags = pauses and model.startswith("gemini-3.8")
    body = (" <short pause> " if tags else "\n").join(lines)
    if title:
        end = lambda s: s if re.search(r"[।?!,;:]$", s) else s + "।"   # noqa: E731  a calm full stop
        head = end(title) + (f" {end(author)}" if author else "")
        body = head + (" <long pause> " if tags else "\n\n") + body
    return body


def reading(mood: str, note: str | None, n: int, total: int, prebuilt: bool) -> str:
    parts = ([ACCENT] if prebuilt else []) + [READING, MOODS[mood]]
    if total > 1 and n == total:
        parts.append("this is the rhyme's last verse: let it end softly")
    if note:
        parts.append(note)
    return "; ".join(parts)


def pick(spec: str | None, total: int) -> list[int]:
    if not spec:
        return list(range(1, total + 1))
    chosen = set()
    for part in spec.replace(" ", "").split(","):
        m = re.fullmatch(r"(\d+)(?:-(\d+))?", part)
        if not m:
            sys.exit(f"--verses: cannot read “{part}” (example: 1,3-5)")
        lo, hi = int(m.group(1)), int(m.group(2) or m.group(1))
        if not 1 <= lo <= hi <= total:
            sys.exit(f"--verses: the rhyme has verses 1–{total}")
        chosen.update(range(lo, hi + 1))
    return sorted(chosen)


# ---- the voice -------------------------------------------------------------------------------

def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}


def app_voice() -> tuple[str, bool] | None:
    """The app's own Gemini voice (scripts/gemini_voice.py), if one was chosen: (voice, prebuilt?)."""
    state = load(APP_STATE)
    voice = state.get("voice")
    if not voice:
        return None
    designed = {d.get("id") for d in state.get("designed", [])}
    return voice, voice not in designed


def choose_voice(a, key: str, state: dict, pacer: Pacer, save) -> tuple[str, bool, str]:
    """(voice, prebuilt?, where it comes from) for the chosen reader, designing one if needed."""
    if a.prebuilt:
        state[a.voice] = {"id": a.prebuilt, "prebuilt": True}
        save()
        return a.prebuilt, True, "prebuilt, chosen with --prebuilt"
    mine = state.get(a.voice)
    if mine and not a.redesign:
        return mine["id"], bool(mine.get("prebuilt")), "the voice chosen earlier for rhymes"
    if a.voice == "female" and not a.redesign and (app := app_voice()):
        return app[0], app[1], "the app's own voice (scripts/gemini_voice.py)"
    if not a.model.startswith("gemini-3.8"):
        sys.exit("Voice design needs a Gemini 3.8 TTS model; add --prebuilt NAME for other models.")
    vid = design(key, a.model, a.voice, pacer)
    state[a.voice] = {"id": vid, "prebuilt": False, "model": a.model, "description": DESIGNS[a.voice]}
    save()
    return vid, False, "designed now"


# ---- run -------------------------------------------------------------------------------------

def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folder", type=Path, help="the rhyme's folder, with its poem.txt")
    ap.add_argument("--voice", choices=sorted(DESIGNS), default="female", help="who reads (default female)")
    ap.add_argument("--prebuilt", help="a Gemini prebuilt voice, e.g. " + ", ".join(PREBUILT["female"][:2] + PREBUILT["male"][:2]))
    ap.add_argument("--redesign", action="store_true", help="design a new voice for this reader")
    ap.add_argument("--mood", choices=list(MOODS), default="gentle")
    ap.add_argument("--note", help="more for the reading note, in English")
    ap.add_argument("--announce", action="store_true", help="the first verse starts with the title and the author")
    ap.add_argument("--no-pauses", dest="pauses", action="store_false", help="no short pause at each line end")
    ap.add_argument("--verses", help="only these verses, e.g. 1,3-5")
    ap.add_argument("--takes", type=int, default=1, help="takes of every verse (default 1)")
    ap.add_argument("--audition", action="store_true", help="the first verse in a few voices, to choose one")
    ap.add_argument("--out", type=Path, help="where the files go (default: beside the rhyme's folder)")
    ap.add_argument("--force", action="store_true", help="make again what already exists")
    ap.add_argument("--model", default=MODEL)
    ap.add_argument("--rpm", type=float, default=8, help="requests per minute (default 8, free-tier friendly)")
    a = ap.parse_args()

    folder = a.folder.expanduser().resolve()
    title, author, verses, notes = read_poem(folder)
    for note in notes:
        print(f"  note: {note}")
    total = len(verses)
    key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY") or ""
    if not key and not FAKE:
        sys.exit("Set GEMINI_API_KEY first (the same key scripts/gemini_voice.py uses).")
    out = (a.out.expanduser() if a.out else folder.parent / f"{folder.name}-{a.voice}").resolve()
    out.mkdir(parents=True, exist_ok=True)
    state, manifest_file = load(STATE), out / "manifest.json"
    manifest = load(manifest_file)

    def save() -> None:
        STATE.parent.mkdir(parents=True, exist_ok=True)
        STATE.write_text(json.dumps(state, ensure_ascii=False, indent=1), encoding="utf-8")
        manifest_file.write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")

    pacer, made = Pacer(a.rpm), 0
    try:
        voice, prebuilt, where = choose_voice(a, key, state, pacer, save)
        print(f"“{title}”{f' ({author})' if author else ''}: {total} verse(s), {a.voice} voice {voice} ({where}), "
              f"model {a.model}, mood {a.mood}")

        def make(path: Path, n: int, who: str, is_prebuilt: bool) -> None:
            nonlocal made
            lines = verses[n - 1]
            text = spoken(lines, a.model, a.pauses, *((title, author) if a.announce and n == 1 else (None, None)))
            style = reading(a.mood, a.note, n, total, is_prebuilt)
            wav = call(lambda: synthesize(key, a.model, who, text, style), pacer)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(wav)
            manifest[os.path.relpath(path, out)] = {
                "verse": n, "text": text, "voice": who, "model": a.model, "reading": style,
                "pauses": a.pauses, "seconds": round(seconds(wav), 1)}
            save()
            made += 1
            print(f"  {os.path.relpath(path, out)}  ({seconds(wav):.1f} s)  {' / '.join(lines)[:60]}")

        if a.audition:                                   # the first verse in the chosen voice and a few soft ones
            n = pick(a.verses, total)[0]
            label = "app-voice" if "app's" in where else voice if prebuilt else f"{a.voice}-designed"
            candidates = [(label, voice, prebuilt)] + [(name, name, True) for name in PREBUILT[a.voice] if name != voice]
            listen = out.parent / f"{out.name}-audition"   # beside the voices: rhymes.py update never sees them
            for label, who, is_prebuilt in candidates:
                path = listen / f"{label}.wav"
                if path.is_file() and not a.force:
                    print(f"  {path.name} exists, skipped")
                    continue
                make(path, n, who, is_prebuilt)
            save()
            print(f"\nListen in {listen}. To keep {voice}: run again without --audition. "
                  f"For another: add --prebuilt NAME (remembered), or --redesign for a new designed voice.")
            return 0

        digits = max(2, len(str(total)))
        for take in range(1, a.takes + 1):
            where_to = out if a.takes == 1 else out / f"take{take}"
            where_to.mkdir(parents=True, exist_ok=True)
            others, _ = numbered(where_to, SOUNDS, total)  # recordings already there, by verse number
            for n in pick(a.verses, total):
                path = where_to / f"{n:0{digits}d}.wav"
                if n in others and others[n] != path:
                    print(f"  verse {n}: {others[n].name} is already there, skipped (it would be a second file for that verse)")
                    continue
                if path.is_file() and not a.force:
                    print(f"  {path.relative_to(out)} exists, skipped")
                    continue
                make(path, n, voice, prebuilt)
    except ApiError as e:
        save()
        print(f"\nStopped: {e}")
        if e.daily:
            print("That is the daily request limit (it resets at midnight Pacific time). "
                  "Finished verses are kept: run the same command again later.")
        elif e.code in (400, 401, 403):
            print("Check the key (GEMINI_API_KEY) and that this model is available to it.")
        return 2
    save()
    folders = [out] if a.takes == 1 else [out / f"take{t}" for t in range(1, a.takes + 1)]
    print(f"\n{made} new recording(s) in {out}  (details in manifest.json)")
    print("Listen, then give them to the app:  python3 scripts/rhymes.py update <rhyme id> " + str(folders[0]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
