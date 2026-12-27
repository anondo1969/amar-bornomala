#!/usr/bin/env python3
"""Give the whole app a soft, soothing female voice in Bangladeshi Bangla, with Google Gemini TTS.

Full walk-through: docs/gemini-voice.md. In short:

    export GEMINI_API_KEY=...                        # https://aistudio.google.com/apikey
    python3 scripts/gemini_voice.py design            # 3 soft Bangladeshi female voices for small children
    python3 scripts/gemini_voice.py use 1             # the one you liked best (listen first)
    python3 scripts/gemini_voice.py generate --batch 10
    python3 scripts/gemini_voice.py status
    python3 scripts/gemini_voice.py install           # replace the app's audio

How it sounds right for a small child:
* The voice: `design` asks Gemini's Voice design for a young Bangladeshi woman
  with a soft, warm voice and a standard Dhaka Bangla accent, speaking slowly
  and encouragingly (three variants: teacher, mother, elder sister). Google
  advises putting gender, age, timbre and accent into the designed voice.
* The delivery: every kind of clip gets its own short style: soft and
  soothing for letters and words, very slow for spellings, happy and excited
  for praise, gentle and kind for "try again" (see STYLES below).
* Spelling: letters are separated by real pauses (<short pause>), and each
  word ends with a দাঁড়ি so it is said calmly, not like a question.
* Still too fast? `install --tempo 0.9` slows every clip down without
  changing the pitch.

What it makes (the same list as scripts/make_voice.py): 50 letter names, every
word (94, plus any you added), their spellings, the numbers 1 to 100, the test
prompts and praise lines, and the 11 vowel-sign names.

* No Python packages needed: it calls the Gemini REST API directly. `install`
  needs ffmpeg.
* New clips wait in build/gemini/raw/ until you run `install`, so you can
  listen first. `install` backs up the current audio before replacing it.
* It paces its requests, waits when Google says "slow down", and stops cleanly
  at the free tier's daily limit. Run the same command again later: it skips
  everything already made and continues.
* The model, voice and style of the first `generate` run are remembered and
  reused by `generate`, `audition` and scripts/gemini_add.py, so everything
  keeps one voice.

Offline self-test (no key, no network, tones instead of speech):
    GEMINI_FAKE=1 python3 scripts/gemini_voice.py generate --only letters --root /tmp/copy-of-app
"""
from __future__ import annotations

import argparse
import array
from collections import deque
import base64
import datetime
import fnmatch
import io
import json
import math
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import wave
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from make_voice import plan, clean, SETS, SIGNS  # noqa: E402  the same clip list and clean-up as the other voice tools

ROOT = HERE.parent
API = "https://generativelanguage.googleapis.com/v1beta"
MODEL = "gemini-3.8-flash-tts"        # free tier, Google's highest-fidelity TTS (Sep 2026)
VOICE = "Achernar"                    # soft female prebuilt voice, used until you design one
FEMALE = ["Achernar", "Vindemiatrix", "Sulafat", "Aoede", "Kore", "Leda", "Despina", "Laomedeia",
          "Autonoe", "Callirrhoe", "Erinome", "Gacrux", "Pulcherrima", "Zephyr"]
# Permanent traits (female, age, timbre, Bangladeshi accent) go into a designed voice.
DESIGNS = [
    ("teacher", "A soft, soothing young Bangladeshi woman in her late twenties with a warm, gentle voice and a natural "
                "standard Dhaka Bangla accent, speaking slowly and clearly like a loving preschool teacher encouraging a small child."),
    ("mother", "A kind, calm Bangladeshi mother in her early thirties with a soft, light and tender voice and clear standard "
               "Bangladeshi Bangla pronunciation, speaking slowly and patiently to her little child."),
    ("apu", "A cheerful, gentle Bangladeshi elder sister in her early twenties with a sweet, soft, slightly high-pitched voice "
            "and a clean Dhaka Bangla accent, speaking slowly, warmly and encouragingly to a small child."),
]
# Short, situational delivery for each kind of clip; the designed voice carries the rest.
STYLES = {
    "letters": "soft, soothing and very clear, speaking slowly",
    "signs": "soft, soothing and very clear, speaking slowly",
    "words": "soft, warm and cheerful, speaking slowly and clearly",
    "numbers": "soft, warm and clear, speaking slowly",
    "spelling": "calm, soft and very clear, speaking very slowly",
    "prompt": "friendly, gentle and encouraging, speaking slowly",
    "praise": "very happy, excited and proud, bright and encouraging",
    "try-again": "gentle, kind and encouraging, speaking slowly",
}
SAMPLE = [("স্বরে অ", "letters"), ("অজগর", "words"), ("ক, ল, আ-কার", "spelling"), ("কলা", "words"), ("বাহ! দারুণ হয়েছে!", "ui")]
# Several clips per request keep a whole voice within a daily request limit (Tier 1 allows
# 100 requests a day for gemini-3.8-flash-tts). Items are separated by long pauses and cut apart
# afterwards; spellings and sentences have pauses of their own, so they get a double pause.
AUTO_BATCH = {"letters": 12, "words": 12, "numbers": 12, "signs": 11, "spelling": 6, "ui": 5}
LONG_GAP = {"spelling", "ui"}
LIMITS = {"spelling": (0.4, 20.0), "ui": (0.3, 7.0)}      # plausible clip length in seconds; others (0.15, 4.0)
FAKE = os.environ.get("GEMINI_FAKE") == "1"
FAKE_LIMIT = int(os.environ.get("GEMINI_FAKE_LIMIT", "0"))    # offline tests: pretend a daily limit
_fake_calls = 0


# ---- small audio helpers (standard library only) --------------------------------------

def read_pcm(wav_bytes: bytes) -> tuple[int, array.array]:
    with wave.open(io.BytesIO(wav_bytes)) as w:
        rate, channels, width, frames = w.getframerate(), w.getnchannels(), w.getsampwidth(), w.readframes(w.getnframes())
    if width != 2:
        raise ValueError("expected 16-bit audio")
    samples = array.array("h")
    samples.frombytes(frames)
    if channels > 1:
        samples = array.array("h", (sum(samples[i:i + channels]) // channels for i in range(0, len(samples), channels)))
    return rate, samples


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
    rate, samples = read_pcm(wav)
    return len(samples) / rate


def split_items(samples, rate: int, n: int):
    """Cut a batch recording into n clips at its n-1 longest pauses.

    Returns (start, end) sample spans, or None when the pauses between items are
    not clearly longer than every pause inside an item (then the batch is halved
    and asked again, so a clip is never cut in the wrong place)."""
    if n == 1:
        return [(0, len(samples))]
    win = rate // 100
    rms = []
    for i in range(0, len(samples) - win + 1, win):
        chunk = samples[i:i + win]
        rms.append(math.sqrt(sum(x * x for x in chunk) / win))
    if not rms:
        return None
    threshold = max(max(rms) * 0.06, 150)
    loud = [level > threshold for level in rms]
    if not any(loud):
        return None
    first, last = loud.index(True), len(loud) - 1 - loud[::-1].index(True)
    gaps, i = [], first
    while i <= last:
        if loud[i]:
            i += 1
            continue
        j = i
        while j <= last and not loud[j]:
            j += 1
        if j - i >= 12:                                   # pauses of 120 ms or more
            gaps.append((i, j))
        i = j
    if len(gaps) < n - 1:
        return None
    chosen = sorted(sorted(gaps, key=lambda g: g[1] - g[0], reverse=True)[:n - 1])
    shortest = min(g[1] - g[0] for g in chosen)
    inside = [g[1] - g[0] for g in gaps if g not in chosen]
    if shortest < 35 or (inside and shortest < 1.6 * max(inside)):
        return None
    bounds = [first] + [edge for g in chosen for edge in g] + [last + 1]
    pad = int(0.06 * rate)
    spans = []
    for k in range(n):
        a0, b0 = bounds[2 * k], bounds[2 * k + 1]
        if b0 - a0 < 12:
            return None
        spans.append((max(0, a0 * win - pad), min(len(samples), b0 * win + pad)))
    return spans


def fake_wav(text: str, rate: int = 24000) -> bytes:
    """Offline stand-in for the API: a tone per piece of text, silence for pause tags."""
    samples = array.array("h", [0] * int(rate * 0.1))
    for part in re.split(r"(<short pause>|<long pause>)", text):
        part = part.strip(" ,")
        if not part:
            continue
        if part == "<short pause>":
            samples.extend([0] * int(rate * 0.35))
        elif part == "<long pause>":
            samples.extend([0] * int(rate * 0.9))
        else:
            n = int(rate * min(2.0, 0.3 + 0.04 * len(part)))
            samples.extend(int(9000 * math.sin(2 * math.pi * 300 * t / rate)) for t in range(n))
    samples.extend([0] * int(rate * 0.1))
    return wav_bytes(rate, samples)


class RateLimited(Exception):
    def __init__(self, delay: float | None, daily: bool, message: str, limit: int | None = None):
        super().__init__(message)
        self.delay, self.daily, self.limit = delay, daily, limit


def api_key() -> str:
    key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY") or ""
    if not key and not FAKE:
        sys.exit("Set GEMINI_API_KEY first (create a key at https://aistudio.google.com/apikey).")
    return key


def http(method: str, path: str, key: str, body: dict | None = None, query: dict | None = None) -> dict:
    url = f"{API}/{path}" + (f"?{urllib.parse.urlencode(query, doseq=True)}" if query else "")
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(url, data=data, method=method, headers={
        "x-goog-api-key": key, "Content-Type": "application/json", "User-Agent": "amar-borno-mala-voice/7.2"})
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        text = e.read().decode("utf-8", "replace")
        try:
            err = json.loads(text).get("error", {})
        except ValueError:
            err = {"message": text[:300]}
        message = err.get("message", "") or text[:300]
        if e.code == 429:
            delay, daily = None, "per day" in message.lower() or "PerDay" in text
            for d in err.get("details", []) or []:
                if str(d.get("@type", "")).endswith("RetryInfo"):
                    m = re.match(r"([\d.]+)s", str(d.get("retryDelay", "")))
                    delay = float(m.group(1)) if m else delay
                for v in d.get("violations", []) or []:
                    daily = daily or "PerDay" in str(v.get("quotaId", ""))
            m = re.search(r"retry in\s+(?:(\d+)h)?\s*(?:(\d+)m)?\s*(?:([\d.]+)s)?", message)
            if m and any(m.groups()):
                delay = int(m.group(1) or 0) * 3600 + int(m.group(2) or 0) * 60 + float(m.group(3) or 0)
            m = re.search(r"limit:\s*(\d+)\s+requests per day", message)
            raise RateLimited(delay, daily, message, int(m.group(1)) if m else None)
        if e.code >= 500:
            raise TimeoutError(f"server error {e.code}: {message}")
        sys.exit(f"Gemini API error {e.code}: {message}")
    except urllib.error.URLError as e:
        raise TimeoutError(f"network: {e.reason}")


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
    """One TTS request. Returns WAV bytes."""
    if FAKE:
        global _fake_calls
        _fake_calls += 1
        if FAKE_LIMIT and _fake_calls > FAKE_LIMIT:
            _fake_calls = 0                                    # the pretend day starts again
            wait = float(os.environ.get("GEMINI_FAKE_RETRY", "2"))
            raise RateLimited(wait, True, f"Rate limit exceeded for model {model} (limit: {FAKE_LIMIT} requests per day "
                              f"on Tier 1). Please retry in {int(wait)}s", FAKE_LIMIT)
        return fake_wav(text)
    item = {"type": "text", "text": text}
    if style:
        if model.startswith("gemini-3.8"):
            # 3.8 models read `text` verbatim; delivery goes into speech_metadata
            item["annotations"] = [{"type": "speech_metadata", "style": style}]
        else:
            item["text"] = f"Say this in a {style} voice: {text}"
    body = {
        "model": model,
        "input": [{"type": "user_input", "content": [item]}],
        "response_format": {"type": "audio"},
        "generation_config": {"speech_config": [{"voice": voice}]},
    }
    audio = find_audio(http("POST", "interactions", key, body))
    if not audio:
        raise TimeoutError("the response had no audio")
    return to_wav(base64.b64decode(audio["data"]))


class Pacer:
    """Keeps requests under a requests-per-minute budget."""
    def __init__(self, rpm: float):
        self.gap = 60.0 / max(rpm, 0.1)
        self.last = 0.0

    def wait(self):
        sleep = self.last + self.gap - time.monotonic()
        if sleep > 0 and not FAKE:
            time.sleep(sleep)
        self.last = time.monotonic()


def call(fn, pacer: Pacer, tries: int = 6):
    """Run one request with pacing and retries. Raises RateLimited(daily=True) to stop for today."""
    for attempt in range(tries):
        pacer.wait()
        try:
            return fn()
        except RateLimited as r:
            if r.daily:
                raise
            delay = r.delay or min(90, 10 * 2 ** attempt)
            print(f"    Google asks to slow down: waiting {delay:.0f} s")
            time.sleep(delay)
        except TimeoutError as err:
            delay = min(60, 3 * 2 ** attempt)
            print(f"    {err}; trying again in {delay} s")
            time.sleep(delay)
    raise RateLimited(None, True, "still rate limited after several tries")


# ---- state -----------------------------------------------------------------------------

def work_dir(root: Path) -> Path:
    return root / "build/gemini"


def load_state(root: Path) -> dict:
    f = work_dir(root) / "state.json"
    state = json.loads(f.read_text(encoding="utf-8")) if f.is_file() else {}
    state.setdefault("done", {})
    state.setdefault("suspect", [])
    return state


def save_state(root: Path, state: dict) -> None:
    f = work_dir(root) / "state.json"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(state, ensure_ascii=False, indent=1), encoding="utf-8")


def settings(a, state: dict) -> tuple[str, str, str | None]:
    """Model, voice and style override: command line, else remembered, else defaults.
    A style of None means the per-clip STYLES."""
    model = getattr(a, "model", None) or state.get("model") or MODEL
    designed = [d["id"] for d in state.get("designed", [])]
    voice = getattr(a, "voice", None) or state.get("voice") or (designed[0] if designed else VOICE)
    style = getattr(a, "style", None) or state.get("style") or None
    return model, voice, style


def style_for(out, kind: str, override: str | None) -> str:
    """The delivery for one clip: soft for learning, happy for praise, gentle after a mistake."""
    if override:
        return override
    if kind == "ui":
        name = Path(out).stem
        if name == "app-name":
            return STYLES["words"]
        if name == "well-done" or name.startswith("praise"):
            return STYLES["praise"]
        return STYLES["try-again"] if name == "try-again" else STYLES["prompt"]
    return STYLES.get(kind, STYLES["words"])


def speakable(text: str, kind: str, model: str) -> str:
    """The text sent to the model. Spellings get a real pause between letters; a single
    letter, word or number ends with a দাঁড়ি so it is said calmly, not like a question."""
    tags = model.startswith("gemini-3.8")          # inline pause tags are a 3.8 feature
    if kind == "spelling":
        parts = [part.strip() for part in text.split(",") if part.strip()]
        return (", <short pause> " if tags else ", ").join(parts) + "।"
    if kind in ("letters", "words", "numbers", "signs") and not text.endswith(("।", "!", "?")):
        return text + "।"
    return text


def sample_text(model: str) -> str:
    """The app's own kind of speech, for auditions: a letter, a word, a spelling, praise."""
    gap = " <long pause> " if model.startswith("gemini-3.8") else " "
    return gap.join(speakable(text, kind, model) for text, kind in SAMPLE)


def batch_sizes(arg, model: str) -> dict:
    """Clips per request for each kind: 'auto' (default), a number, or 1 for one clip per request."""
    if not model.startswith("gemini-3.8"):          # pause tags, and so batching, need a 3.8 model
        return {k: 1 for k in SETS}
    if str(arg).lower() == "auto":
        return dict(AUTO_BATCH)
    n = max(1, int(arg))
    return {k: max(1, n // 2) if k in LONG_GAP else n for k in SETS}


def separator(kind: str) -> str:
    return " <long pause> <long pause> " if kind in LONG_GAP else " <long pause> "


def group_jobs(jobs: list, sizes: dict) -> list[list]:
    groups = []
    for job in jobs:
        if groups and groups[-1][0][2] == job[2] and len(groups[-1]) < sizes[job[2]]:
            groups[-1].append(job)
        else:
            groups.append([job])
    return groups


def _pacific_now():
    try:
        from zoneinfo import ZoneInfo
        return datetime.datetime.now(ZoneInfo("America/Los_Angeles"))
    except Exception:  # noqa: BLE001  (no time-zone data: close enough)
        return datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=-8)))


def usage_today(state: dict) -> dict:
    """Requests made today, counted per Pacific day as Google counts them."""
    usage = state.setdefault("usage", {})
    today = _pacific_now().date().isoformat()
    if usage.get("day") != today:
        usage.update(day=today, requests=0)
    return usage


def reset_note() -> str:
    """When the daily limit resets, in the user's own clock."""
    now = _pacific_now()
    midnight = (now + datetime.timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
    left = midnight - now
    local = midnight.astimezone()
    return f"at {local:%H:%M} your time (in {left.seconds // 3600} h {left.seconds % 3600 // 60} min)"


def raw_path(root: Path, out: Path) -> Path:
    """assets/audio/letters/v01.m4a → build/gemini/raw/letters/v01.wav"""
    return work_dir(root) / "raw" / out.relative_to("assets/audio").with_suffix(".wav")


def is_done(root: Path, state: dict, out: Path, text: str) -> bool:
    entry = state["done"].get(str(out))
    return bool(entry) and entry.get("text") == text and raw_path(root, out).is_file()


# ---- commands --------------------------------------------------------------------------

def cmd_voices(a) -> None:
    key = api_key()
    designed = load_state(a.root).get("designed", [])
    if designed:
        print("Your designed Bangladeshi voices:")
        for i, d in enumerate(designed, 1):
            print(f"  {i}. {d['id']}  ({d['label']})")
        print()
    print("Female prebuilt voices (work in every language):")
    print("  " + ", ".join(FEMALE))
    if FAKE:
        return
    try:
        resp = http("GET", "voices", key, query={"language_code": ["bn-BD", "bn-IN"], "gender": ["female"], "page_size": 200})
    except (TimeoutError, RateLimited) as err:
        print(f"\n(could not list the Voice Library: {err})")
        return
    voices = resp.get("voices") or []
    print(f"\nBangla voices in the Voice Library ({len(voices)}):")
    for v in voices:
        print(f"  {v.get('id', '?'):28} {v.get('display_name', ''):18} {v.get('language_code', ''):6} "
              f"{v.get('accent', '') or '':12} pitch={v.get('pitch', '')}  {v.get('description', '')}")
    if voices:
        print("\nUse a library voice by its id, e.g.  generate --voice <id>")


def cmd_design(a) -> None:
    """Create soft Bangladeshi female voices with Voice design and let you hear each one."""
    key = api_key()
    state = load_state(a.root)
    model = a.model or state.get("model") or MODEL
    if not model.startswith("gemini-3.8"):
        sys.exit("Voice design needs a Gemini 3.8 TTS model (gemini-3.8-flash-tts or gemini-3.8-flash-lite-tts).")
    designs = [("custom", a.description)] if a.description else DESIGNS
    out_dir = work_dir(a.root) / "audition"
    out_dir.mkdir(parents=True, exist_ok=True)
    pacer = Pacer(a.rpm)
    made = state.setdefault("designed", [])
    print(f"Designing {len(designs)} voice(s) on {model} (female, Bangladeshi Bangla)…")
    for label, description in designs:
        body = {"store": True, "voice": {
            "model": model, "type": "prompted", "display_name": f"Amar Borno Mala {label}",
            "gender": "female", "language_code": "bn-BD", "prompted": {"input": description}}}
        try:
            voice = ({"id": f"voice_fake{len(made) + 1}"} if FAKE else call(lambda: http("POST", "voices", key, body), pacer))
        except RateLimited as r:
            print(f"stopped: {r}")
            break
        vid = voice.get("id") or str(voice.get("name", "")).split("/")[-1]
        if not vid:
            print(f"  no voice id came back for {label}; response keys: {', '.join(voice)}")
            continue
        made.append({"id": vid, "label": label, "description": description})
        save_state(a.root, state)
        n = len(made)
        # hear it say the app's own kind of Bangla (the preview Google returns may be generic)
        wav = call(lambda: synthesize(key, model, vid, sample_text(model), STYLES["words"]), pacer)
        target = out_dir / f"design-{n}-{label}.wav"
        target.write_bytes(wav)
        print(f"  {n}. {vid}  ({label})\n     listen: {target}")
    print("\nListen to each, then pick one:  python3 scripts/gemini_voice.py use <number>")
    print("Not quite right? Describe your own:  design --description \"A soft, soothing Bangladeshi …\"")


def cmd_use(a) -> None:
    state = load_state(a.root)
    designed = state.get("designed", [])
    choice = a.voice.strip()
    if choice.isdigit():
        n = int(choice)
        if not 1 <= n <= len(designed):
            sys.exit(f"there are {len(designed)} designed voice(s); run `design` first or give a voice name")
        choice = designed[n - 1]["id"]
    if state.get("done") and state.get("voice") not in (None, choice):
        print("Note: clips made earlier used another voice. Run `generate --force` to remake them in this one.")
    state["voice"] = choice
    save_state(a.root, state)
    print(f"Using {choice}. Next:  python3 scripts/gemini_voice.py generate --batch 10")


def cmd_audition(a) -> None:
    key = api_key()
    state = load_state(a.root)
    model, _, style = settings(a, state)
    default = [d["id"] for d in state.get("designed", [])] + FEMALE[:4]
    voices = [v.strip() for v in (a.voices or ",".join(default)).split(",") if v.strip()]
    out_dir = work_dir(a.root) / "audition"
    out_dir.mkdir(parents=True, exist_ok=True)
    pacer = Pacer(a.rpm)
    text = a.text or sample_text(model)
    print(f"model {model}; sample: {text}")
    for voice in voices:
        try:
            wav = call(lambda: synthesize(key, model, voice, text, style or STYLES["words"]), pacer)
        except RateLimited as r:
            print(f"stopped: {r}")
            break
        target = out_dir / f"{voice}.wav"
        target.write_bytes(wav)
        print(f"  {target}  ({seconds(wav):.1f} s)")
    print("Listen, then:  generate --voice <the one you like>")


def select_jobs(a, state: dict) -> list:
    only = {s.strip() for s in a.only.split(",") if s.strip()}
    if unknown := only - set(SETS):
        sys.exit(f"unknown set(s): {', '.join(sorted(unknown))}; choose from {', '.join(SETS)}")
    jobs = plan(a.root, only)
    wanted = []
    for out, text, kind in jobs:
        short = str(out.relative_to("assets/audio").with_suffix(""))
        redo = any(fnmatch.fnmatch(short, pat) for pat in (a.redo or []))
        if a.redo and not redo:
            continue
        if a.force or redo or not is_done(a.root, state, out, text):
            wanted.append((out, text, kind))
    return wanted


def cmd_generate(a) -> int:
    key = api_key()
    state = load_state(a.root)
    model, voice, style = settings(a, state)
    if state.get("voice") and (state["voice"], state.get("model")) != (voice, model) and state["done"] and not a.force:
        print(f"Note: earlier clips used {state['voice']} / {state.get('model')}; new ones use {voice} / {model}.\n"
              "      Mixed voices sound odd: add --force to redo everything with the new voice.")
    state.update(model=model, voice=voice, style=style)
    jobs = select_jobs(a, state)
    jobs.sort(key=lambda job: SETS.index(job[2]))      # same kinds together, so they can share a request
    if not jobs:
        print("Nothing to do: every selected clip is already made (see `status`, or use --redo / --force).")
        return 0
    groups = group_jobs(jobs, batch_sizes(a.batch, model))
    usage = usage_today(state)
    known = f" of {usage['limit']}" if usage.get("limit") else ""
    print(f"{len(jobs)} clip(s) to make in about {len(groups)} request(s) with {voice} on {model} "
          f"(requests used today: {usage['requests']}{known})")
    if a.dry_run:
        for group in groups[:a.dry_run]:
            out, _, kind = group[0]
            said = separator(kind).join(speakable(t, k, model) for _, t, k in group)
            print(f"\n  [{style_for(out, kind, style)}]  {len(group)} clip(s)\n  {said}")
        print("\n(dry run: nothing was sent)")
        return 0
    pacer = Pacer(a.rpm)
    made, requests = 0, 0
    queue = deque(groups)

    def ask(text: str, how: str) -> bytes:
        nonlocal requests
        wav = call(lambda: synthesize(key, model, voice, text, how), pacer)
        requests += 1
        usage_today(state)["requests"] += 1
        return wav

    def keep(out: Path, text: str, wav: bytes, kind: str) -> None:
        target = raw_path(a.root, out)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(wav)
        length = seconds(wav)
        lo, hi = LIMITS.get(kind, (0.15, 4.0))
        suspect = not lo <= length <= hi
        state["done"][str(out)] = {"text": text, "voice": voice, "model": model, "seconds": round(length, 2)}
        state["suspect"] = sorted((set(state["suspect"]) - {str(out)}) | ({str(out)} if suspect else set()))
        print(f"  {'?' if suspect else '✓'} {out.relative_to('assets/audio')}  {text}  ({length:.1f} s)")

    try:
        while queue:
            if a.limit and requests >= a.limit:
                print(f"stopping after {requests} request(s) (--limit)")
                break
            group = queue.popleft()
            kind = group[0][2]
            how = style_for(group[0][0], kind, style)
            try:
                if len(group) == 1:
                    out, text, _ = group[0]
                    said = speakable(text, kind, model)
                    wav = ask(said, how)
                    lo, hi = LIMITS.get(kind, (0.15, 4.0))
                    if not lo <= seconds(wav) <= hi:        # one more try for an odd length
                        wav = ask(said, how)
                    keep(out, text, wav, kind)
                    made += 1
                else:
                    wav = ask(separator(kind).join(speakable(t, kind, model) for _, t, _ in group), how)
                    rate, samples = read_pcm(wav)
                    spans = split_items(samples, rate, len(group))
                    if spans is None:
                        half = len(group) // 2
                        print(f"    {len(group)} clips could not be cut apart safely; asking again as {half} + {len(group) - half}")
                        queue.appendleft(group[half:])
                        queue.appendleft(group[:half])
                        continue
                    for (out, text, k), (s0, s1) in zip(group, spans):
                        keep(out, text, wav_bytes(rate, samples[s0:s1]), k)
                        made += 1
                save_state(a.root, state)
            except RateLimited as r:
                if r.limit:
                    usage_today(state)["limit"] = r.limit
                if r.daily and a.wait and r.delay:
                    save_state(a.root, state)
                    margin = 3 if FAKE else 60
                    until = datetime.datetime.now() + datetime.timedelta(seconds=r.delay + margin)
                    print(f"\nDaily limit reached. Waiting until {until:%H:%M} (your time), then continuing. "
                          "Leave this window open; Ctrl+C stops safely.")
                    time.sleep(r.delay + margin)
                    queue.appendleft(group)
                    continue
                raise
    except RateLimited as r:
        save_state(a.root, state)
        left = sum(len(g) for g in queue) + len(group)
        print(f"\nStopped for now: {r}")
        print(f"{left} clip(s) still to make.")
        if r.daily:
            print(f"This is Google's daily request limit for {model}. It resets at midnight Pacific time, {reset_note()}.\n"
                  "Finished clips are kept. Then run the same command again, or start it now with --wait and leave it running.")
        return 2
    except KeyboardInterrupt:
        save_state(a.root, state)
        print("\nInterrupted; finished clips are kept. Run the same command to continue.")
        return 130
    save_state(a.root, state)
    print(f"\nMade {made} clip(s) in {requests} request(s). Listen in build/gemini/raw/, then run `install`.")
    if state["suspect"]:
        print(f"{len(state['suspect'])} clip(s) have an unusual length; check them (`status`) and redo with --redo.")
    return 0


def cmd_status(a) -> None:
    state = load_state(a.root)
    jobs = plan(a.root, set(SETS))
    usage = usage_today(state)
    limit = f" of {usage['limit']}" if usage.get("limit") else ""
    print(f"model {state.get('model', '-')}, voice {state.get('voice', '-')}")
    print(f"requests today: {usage['requests']}{limit}; the daily limit resets {reset_note()}\n")
    print("Made with Gemini (waiting in build/gemini/raw until `install`):")
    for kind in SETS:
        items = [j for j in jobs if j[2] == kind]
        done = sum(is_done(a.root, state, out, text) for out, text, _ in items)
        print(f"  {kind:9} {done:4} / {len(items):4} made")
    if state["suspect"]:
        print("\nUnusual length (listen, then redo with e.g.  generate --redo 'letters/v05'):")
        for s in state["suspect"]:
            print("  " + str(Path(s).relative_to("assets/audio").with_suffix("")))
    print_coverage(a.root)


def coverage(root: Path) -> list[tuple[str, int, int, list[str]]]:
    """What the app will actually play, straight from its data files:
    (group, clips present, clips needed, the missing ones)."""
    read = lambda rel, fallback: json.loads((root / rel).read_text(encoding="utf-8")) if (root / rel).is_file() else fallback  # noqa: E731
    letters, numbers, ui = read("data/letters.json", []), read("data/numbers.json", []), read("data/ui.json", {})
    rows = []

    def row(name, items):
        missing = [label for label, path in items if not path or not (root / path).is_file()]
        rows.append((name, len(items) - len(missing), len(items), missing))

    row("letter names", [(f"{c['letter']} {c['id']}", c.get("audio")) for c in letters])
    row("words", [(f"{w['word']} {w['id']}", w.get("audio")) for c in letters for w in c["words"]])
    row("spellings", [(f"{w['word']} {w['id']}", w.get("spelling")) for c in letters for w in c["words"]])
    row("numbers", [(f"{n['word']} {n['n']}", n.get("audio")) for n in numbers])
    row("test prompts", [(k, f"assets/audio/ui/{k}.m4a") for k in (ui.get("prompts") or {})])
    row("praise lines", [(p["text"], p.get("audio")) for p in ui.get("praise", [])])
    row("app name", [("আমার বর্ণমালা", "assets/audio/ui/app-name.m4a")])
    row("sign names", [(v, f"assets/audio/signs/{k}.m4a") for k, v in SIGNS.items()])
    return rows


def print_coverage(root: Path) -> bool:
    rows = coverage(root)
    print("\nWhat the app plays (from data/letters.json, numbers.json, ui.json):")
    for name, have, need, _ in rows:
        print(f"  {'✓' if have == need else '✗'} {name:13} {have:4} / {need}")
    missing = [(name, m) for name, _, _, miss in rows for m in miss]
    if missing:
        print(f"\n{len(missing)} clip(s) are still missing, for example:")
        for name, m in missing[:12]:
            print(f"    {name}: {m}")
        print("Run `generate` (it makes only what is missing), then `install` again.")
    else:
        print("  Every letter, word (all alternatives included), spelling, number and sentence has a voice.")
    return not missing


def bump_sw(root: Path) -> str | None:
    """Rebuild the data; that also gives sw.js a version that follows the actual files,
    so installed copies of the app fetch the new clips."""
    subprocess.run([sys.executable, str(root / "scripts/build_data.py")], check=True, stdout=subprocess.DEVNULL)
    m = re.search(r"const CONTENT = '([^']*)';", (root / "sw.js").read_text(encoding="utf-8"))
    return m.group(1) if m else None


def install_clip(raw: Path, out: Path, tempo: float = 1.0) -> None:
    clean(raw, out, tempo=tempo)


def cmd_install(a) -> int:
    if not shutil.which("ffmpeg"):
        sys.exit("ffmpeg is needed for install (apt install ffmpeg / brew install ffmpeg)")
    raw_dir = work_dir(a.root) / "raw"
    raws = sorted(raw_dir.rglob("*.wav")) if raw_dir.is_dir() else []
    if not raws:
        sys.exit("Nothing generated yet: run `generate` first.")
    audio = a.root / "assets/audio"
    if not a.no_backup:
        backup = a.root / "build" / f"audio-backup-{datetime.datetime.now():%Y%m%d-%H%M%S}"
        shutil.copytree(audio, backup)
        print(f"backed up the current audio to {backup.relative_to(a.root)}")
    for raw in raws:
        out = audio / raw.relative_to(raw_dir).with_suffix(".m4a")
        install_clip(raw, out, a.tempo)
    print(f"installed {len(raws)} clip(s) into assets/audio/" + (f" at {a.tempo:g}× speed" if a.tempo != 1 else ""))
    made_spelling = any((raw_dir / "spelling").glob("*.wav")) if (raw_dir / "spelling").is_dir() else False
    if not made_spelling and not a.keep_old_spelling:
        old = list((audio / "spelling").glob("*.m4a"))
        for f in old:
            f.unlink()
        if old:
            print(f"removed {len(old)} old spelling clip(s): the app now spells every word from the new "
                  "letter and sign names, so spelling uses the new voice too")
    subprocess.run([sys.executable, str(a.root / "scripts/build_data.py")], check=True)
    state = load_state(a.root)
    pending = [out for out, text, _ in plan(a.root, set(SETS)) if not is_done(a.root, state, out, text)]
    if pending:
        print(f"note: {len(pending)} clip(s) are not made yet and keep their old voice (see `status`)")
    if not a.no_bump:
        version = bump_sw(a.root)
        print(f"offline cache version is now {version}: installed copies of the app will fetch the new voice")
    complete = print_coverage(a.root)
    print("\nDone. Start the app (python3 -m http.server 8000) and listen.")
    return 0 if complete and not pending else 3


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", type=Path, default=ROOT, help=argparse.SUPPRESS)
    sub = ap.add_subparsers(dest="cmd", required=True)

    def common(p):
        p.add_argument("--model", help=f"TTS model (default {MODEL}; gemini-2.5-pro-preview-tts needs a paid key)")
        p.add_argument("--voice", help=f"voice name or id (default: the one chosen with `use`, else your first designed voice, else {VOICE})")
        p.add_argument("--style", help="one delivery for every clip, instead of the soft per-clip styles")
        p.add_argument("--rpm", type=float, default=20,
                       help="requests per minute to stay under (default 20; use 8 on the free tier)")

    sub.add_parser("voices", help="list your designed voices, female prebuilt voices and Bangla library voices")
    p = sub.add_parser("design", help="create soft Bangladeshi female voices for small children (Voice design)")
    p.add_argument("--description", help="your own 1-2 sentence description instead of the three built-in ones")
    p.add_argument("--model", help=f"a Gemini 3.8 TTS model (default {MODEL})")
    p.add_argument("--rpm", type=float, default=8)
    p = sub.add_parser("use", help="choose the voice for everything: a number from `design`, or a voice name or id")
    p.add_argument("voice")
    p = sub.add_parser("audition", help="the same sample sentence in several voices, to choose by ear")
    common(p)
    p.add_argument("--voices", help=f"comma list (default {', '.join(FEMALE[:8])})")
    p.add_argument("--text", help="your own sample sentence (default: a letter, a word, a spelling and praise)")
    p = sub.add_parser("generate", help="make the clips (resumes; skips what is done)")
    common(p)
    p.add_argument("--only", default=",".join(SETS), help=f"comma list of: {', '.join(SETS)}")
    p.add_argument("--batch", default="auto",
                   help="clips per request: 'auto' (default: 12 words, 6 spellings or 5 sentences), a number, or 1 for one clip per request")
    p.add_argument("--wait", action="store_true", help="at the daily limit, wait for the reset and carry on instead of stopping")
    p.add_argument("--limit", type=int, default=0, help="stop after this many requests")
    p.add_argument("--redo", action="append", help="make these again, e.g. 'letters/v05' or 'words/c1*' (repeatable)")
    p.add_argument("--force", action="store_true", help="make everything again")
    p.add_argument("--dry-run", nargs="?", type=int, const=12, default=0, metavar="N",
                   help="only show the first N requests exactly as they would be sent")
    sub.add_parser("status", help="what is made, what is left, what sounds odd")
    p = sub.add_parser("install", help="clean the new clips and put them into the app")
    p.add_argument("--no-backup", action="store_true", help="do not keep a copy of the current audio")
    p.add_argument("--no-bump", action="store_true", help="do not refresh the offline cache version in sw.js")
    p.add_argument("--keep-old-spelling", action="store_true", help="keep old spelling clips when no new ones were made")
    p.add_argument("--tempo", type=float, default=1.0, help="speed factor, e.g. 0.9 for a little slower (0.7 to 1.2)")
    a = ap.parse_args()
    a.root = a.root.resolve()
    if not 0.7 <= getattr(a, "tempo", 1.0) <= 1.2:
        sys.exit("--tempo must be between 0.7 and 1.2")
    return {"voices": cmd_voices, "design": cmd_design, "use": cmd_use, "audition": cmd_audition, "generate": cmd_generate,
            "status": cmd_status, "install": cmd_install}[a.cmd](a) or 0


if __name__ == "__main__":
    sys.exit(main())
