#!/usr/bin/env python3
"""Make the stock voice with a natural neural voice (female by default).

The bundled clips were made with eSpeak, a robotic placeholder. This script
regenerates every clip (letter names, all 94 words, their spellings, the
numbers, the test prompts and the vowel-sign names: 354 clips) with a modern
voice, cleans them (trim, even loudness) and rebuilds data/letters.json.

Engines
  edge    Microsoft neural voices through Edge's read-aloud service. Free, no
          key, needs internet. Default voice bn-BD-NabanitaNeural (female,
          Bangladesh); bn-IN-TanishaaNeural is the female Kolkata voice.
          Fine for a family app; for a public release use "azure" instead.
            pip install edge-tts
  azure   The same voices through Azure AI Speech (licensed for apps).
            export AZURE_SPEECH_KEY=... AZURE_SPEECH_REGION=westeurope
  parler  AI4Bharat Indic Parler-TTS, open (Apache 2.0), runs on your own
          machine; best on a GPU. Female Bangla speakers: Aditi, Rashmi, Riya.
            pip install git+https://github.com/huggingface/parler-tts.git soundfile
            (accept the model's terms on Hugging Face first)
  espeak  The old placeholder voice.

Examples
  python3 scripts/make_voice.py --out /tmp/voice-try --only letters,words   # listen first
  python3 scripts/make_voice.py                                             # replace the stock voice
  python3 scripts/make_voice.py --voice bn-IN-TanishaaNeural --rate -15%
  python3 scripts/make_voice.py --engine parler --speaker Aditi

Needs ffmpeg for the clean-up step.
"""
from __future__ import annotations

import argparse
import asyncio
import json
import math
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import urllib.request
import wave
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[1]
SETS = ["letters", "words", "spelling", "numbers", "ui", "signs"]
UI = {"listen-touch": "মন দিয়ে শোনো, তারপর ঠিকটা ছুঁয়ে দাও!", "spell": "ছবিটা দেখো, তারপর ঠিক শব্দটা বেছে নাও!", "well-done": "সাবাশ! খুব ভালো হয়েছে!", "try-again": "প্রায় হয়ে গেছে! আরেকবার চেষ্টা করো তো!", "again": "আরেকবার শোনো!"}
# every spelling part (কার, হসন্ত, ফলা, রেফ, the connectors -য়ে and যুক্ত, punctuation) and what its
# stock clip assets/audio/signs/<key>.m4a says; data/spelling.json is the list
SIGNS = {p["key"]: p["speak"] for p in json.loads((Path(__file__).resolve().parents[1] / "data/spelling.json").read_text(encoding="utf-8"))["parts"]}
# ffmpeg clean-up: trim quiet ends, a little air around the word, even loudness, AAC
CLEAN = ("silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.05,areverse,"
         "silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.08,areverse,"
         "adelay=60,apad=pad_dur=0.12,loudnorm=I=-18:TP=-2:LRA=7")


def plan(root: Path, only: set[str]) -> list[tuple[Path, str, str]]:
    """(output file, text to speak, set) for every clip."""
    letters = json.loads((root / "data/letters.json").read_text(encoding="utf-8"))
    numbers = json.loads((root / "data/numbers.json").read_text(encoding="utf-8"))
    jobs = []
    for card in letters:
        if "letters" in only:
            jobs.append((Path(f"assets/audio/letters/{card['id']}.m4a"), card["name"], "letters"))
        for w in card["words"]:
            stem = card["id"] if w["id"] == f'{card["id"]}-1' else w["id"]      # named by id, not position
            if "words" in only:
                jobs.append((Path(f"assets/audio/words/{stem}.m4a"), w["word"], "words"))
            if "spelling" in only:
                jobs.append((Path(f"assets/audio/spelling/{stem}.m4a"), w["spellingText"], "spelling"))
    if "numbers" in only:
        jobs += [(Path(f"assets/audio/numbers/{n['n']:03d}.m4a"), n["word"], "numbers") for n in numbers]
    if "ui" in only:
        ui = json.loads((root / "data/ui.json").read_text(encoding="utf-8")) if (root / "data/ui.json").is_file() else {}
        prompts = {**UI, **ui.get("prompts", {})}
        jobs += [(Path(f"assets/audio/ui/{k}.m4a"), t, "ui") for k, t in prompts.items()]
        jobs += [(Path(p["audio"]), p["text"], "ui") for p in ui.get("praise", [])]
        jobs.append((Path("assets/audio/ui/app-name.m4a"), "আমার বর্ণমালা", "ui"))     # said when the logo is tapped
    if "signs" in only:
        jobs += [(Path(f"assets/audio/signs/{k}.m4a"), t, "signs") for k, t in SIGNS.items()]
    return jobs


def clean(raw: Path, out: Path, tempo: float = 1.0) -> None:
    """Trim, even out and encode one clip. tempo < 1 slows speech down without changing its pitch."""
    out.parent.mkdir(parents=True, exist_ok=True)
    chain = (f"atempo={tempo:.3f}," if abs(tempo - 1) > 0.001 else "") + CLEAN
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(raw), "-af", chain, "-ac", "1", "-ar", "24000",
                    "-c:a", "aac", "-b:a", "64k", str(out)], check=True)


# ---- engines ------------------------------------------------------------------------

class Edge:
    def __init__(self, a):
        try:
            import edge_tts  # noqa: F401
        except ImportError:
            sys.exit("edge-tts is not installed: pip install edge-tts")
        self.voice, self.rate, self.pitch, self.workers = a.voice or "bn-BD-NabanitaNeural", a.rate, a.pitch, a.workers

    def run(self, jobs, synth):
        import edge_tts
        sem = asyncio.Semaphore(self.workers)

        async def one(text, raw):
            async with sem:
                for attempt in range(4):
                    try:
                        await edge_tts.Communicate(text, self.voice, rate=self.rate, pitch=self.pitch).save(str(raw))
                        return
                    except Exception as err:  # noqa: BLE001
                        if attempt == 3:
                            raise RuntimeError(f"edge-tts failed for {text!r}: {err}") from err
                        await asyncio.sleep(2 ** attempt)

        async def main():
            await asyncio.gather(*(one(text, raw) for text, raw in jobs))
        asyncio.run(main())


class Azure:
    def __init__(self, a):
        self.key, self.region = os.environ.get("AZURE_SPEECH_KEY"), os.environ.get("AZURE_SPEECH_REGION")
        if not self.key or not self.region:
            sys.exit("set AZURE_SPEECH_KEY and AZURE_SPEECH_REGION")
        self.voice, self.rate, self.pitch = a.voice or "bn-BD-NabanitaNeural", a.rate, a.pitch
        self.lang = "-".join(self.voice.split("-")[:2])

    def ssml(self, text):
        body = escape(text).replace(", ", ", <break time='280ms'/>")  # clearer pauses in spellings
        pitch = "default" if self.pitch in ("+0Hz", "0Hz", "+0%") else self.pitch
        return (f"<speak version='1.0' xml:lang='{self.lang}'><voice name='{self.voice}'>"
                f"<prosody rate='{self.rate}' pitch='{pitch}'>{body}</prosody></voice></speak>")

    def run(self, jobs, synth):
        url = f"https://{self.region}.tts.speech.microsoft.com/cognitiveservices/v1"
        for text, raw in jobs:
            req = urllib.request.Request(url, data=self.ssml(text).encode("utf-8"), headers={
                "Ocp-Apim-Subscription-Key": self.key, "Content-Type": "application/ssml+xml",
                "X-Microsoft-OutputFormat": "riff-24khz-16bit-mono-pcm", "User-Agent": "amar-borno-mala"})
            with urllib.request.urlopen(req, timeout=60) as r:
                raw.write_bytes(r.read())


class Parler:
    def __init__(self, a):
        try:
            import torch
            from parler_tts import ParlerTTSForConditionalGeneration
            from transformers import AutoTokenizer
        except ImportError:
            sys.exit("pip install git+https://github.com/huggingface/parler-tts.git soundfile")
        self.torch = torch
        self.device = "cuda:0" if torch.cuda.is_available() else "cpu"
        self.model = ParlerTTSForConditionalGeneration.from_pretrained("ai4bharat/indic-parler-tts").to(self.device)
        self.tok = AutoTokenizer.from_pretrained("ai4bharat/indic-parler-tts")
        self.dtok = AutoTokenizer.from_pretrained(self.model.config.text_encoder._name_or_path)
        speaker = a.speaker or "Aditi"
        self.description = (f"{speaker} speaks slowly and clearly with a warm, gentle, slightly high-pitched voice, "
                            "like a kind teacher talking to a small child. Very clear audio, very close recording, no background noise.")

    def run(self, jobs, synth):
        import soundfile as sf
        d = self.dtok(self.description, return_tensors="pt").to(self.device)
        for text, raw in jobs:
            p = self.tok(text, return_tensors="pt").to(self.device)
            with self.torch.no_grad():
                audio = self.model.generate(input_ids=d.input_ids, attention_mask=d.attention_mask,
                                            prompt_input_ids=p.input_ids, prompt_attention_mask=p.attention_mask)
            sf.write(str(raw), audio.cpu().numpy().squeeze(), self.model.config.sampling_rate)


class Espeak:
    def __init__(self, a):
        self.bin = shutil.which("espeak-ng") or shutil.which("espeak") or sys.exit("espeak-ng is not installed")
        self.voice = a.voice or "bn+f3"

    def run(self, jobs, synth):
        for text, raw in jobs:
            subprocess.run([self.bin, "-v", self.voice, "-s", "130", "-w", str(raw), text], check=True, stdout=subprocess.DEVNULL)


class Tone:
    """Self-test engine: a short tone per clip, to check the pipeline without any TTS."""
    def __init__(self, a):
        pass

    def run(self, jobs, synth):
        for text, raw in jobs:
            rate, n = 24000, 24000 * 3 // 5
            with wave.open(str(raw), "wb") as w:
                w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate)
                w.writeframes(b"".join(struct.pack("<h", int(9000 * math.sin(2 * math.pi * 330 * i / rate))) for i in range(n)))


ENGINES = {"edge": Edge, "azure": Azure, "parler": Parler, "espeak": Espeak, "tone": Tone}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--engine", choices=ENGINES, default="edge")
    ap.add_argument("--voice", help="voice name (edge/azure: bn-BD-NabanitaNeural, bn-IN-TanishaaNeural)")
    ap.add_argument("--speaker", help="parler speaker (Aditi, Rashmi, Riya)")
    ap.add_argument("--rate", default="-10%", help="speaking rate, e.g. -10%% (a little slower suits small children)")
    ap.add_argument("--pitch", default="+0Hz", help="pitch shift, e.g. +10Hz")
    ap.add_argument("--only", default=",".join(SETS), help=f"comma list of: {', '.join(SETS)}")
    ap.add_argument("--out", type=Path, help="write here instead of the app (to listen first)")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--dry-run", action="store_true", help="only list what would be made")
    a = ap.parse_args()
    only = {s.strip() for s in a.only.split(",") if s.strip()}
    if unknown := only - set(SETS):
        sys.exit(f"unknown set(s): {', '.join(unknown)}")
    jobs = plan(ROOT, only)
    print(f"{len(jobs)} clips: " + ", ".join(f"{s} {sum(1 for j in jobs if j[2] == s)}" for s in SETS if s in only))
    if a.dry_run:
        for out, text, _ in jobs[:12]:
            print(f"  {out}  ←  {text}")
        print("  ...")
        return
    if not shutil.which("ffmpeg"):
        sys.exit("ffmpeg is not installed")
    engine = ENGINES[a.engine](a)
    base = a.out or ROOT
    with tempfile.TemporaryDirectory() as tmp:
        raws = [(text, Path(tmp) / f"{i}.{'mp3' if a.engine == 'edge' else 'wav'}") for i, (_, text, _) in enumerate(jobs)]
        engine.run(raws, None)
        for (out, _, _), (_, raw) in zip(jobs, raws):
            clean(raw, base / out)
    print(f"wrote {len(jobs)} clips under {base}")
    if a.out is None:
        subprocess.run([sys.executable, str(ROOT / "scripts/build_data.py")], check=True)
        print("data/letters.json refreshed. Bump VERSION in sw.js so installed copies fetch the new voice.")
    else:
        print(f"listen, then copy {a.out}/assets/audio into the app (or run again without --out)")


if __name__ == "__main__":
    main()
