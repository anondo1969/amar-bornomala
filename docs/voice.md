# Making the voice better

**Recommended: Google Gemini.** `scripts/gemini_voice.py` makes every clip with a natural female Bangla voice on Gemini's free tier. `scripts/gemini_add.py` adds new words and sentences in the same voice. Step-by-step guide: [gemini-voice.md](gemini-voice.md). The other options follow.

The bundled clips were made with eSpeak, a robotic placeholder. There are two good ways to replace them, and they can be combined.

## 1. A real, familiar voice (best for a small child)

Settings → কণ্ঠ → **কণ্ঠ-স্টুডিও**. The studio shows one thing to say at a time: letter names, all words, numbers, test prompts and vowel-sign names (260 items; pick any subset).

1. Tap the red button and speak.
2. Recording stops by itself about a second after you stop talking.
3. The studio plays the clip back and moves to the next item.

Spelling needs no separate recording: as soon as a word's letters or sign names are in your voice, its spelling is built from your recordings instead of the ready-made one. Doing everything takes roughly half an hour to forty minutes. You can stop at any point and continue later: “শুধু যেগুলো এখনও নিজের কণ্ঠে নেই” picks up where you left off.

Tips:
- Use a quiet room with soft furnishings.
- Keep the phone a hand-span from your mouth, always at the same distance.
- Speak slowly and warmly, as if to the child.
- Take a backup at the end.

The recordings stay on that device. To make them the **default voice for everyone** (for example when you host the app for relatives), export a backup and run:

```bash
python3 scripts/voice_from_backup.py amar-borno-mala-backup-YYYY-MM-DD.zip
```

It copies every recording of a stock item into `assets/audio/` (as AAC with even loudness) and rebuilds the data; your own added words stay personal. It accepts v6 and v7 backups.

## 2. A neural text-to-speech voice (female)

`scripts/make_voice.py` regenerates all 354 stock clips: 50 letter names, 94 words, 94 spellings, 100 numbers, 5 prompts and 11 sign names. It then trims them, evens their loudness and rebuilds the data. Try a sample into a separate folder first:

```bash
pip install edge-tts                      # plus ffmpeg
python3 scripts/make_voice.py --out /tmp/voice-try --only letters,words
python3 scripts/make_voice.py             # happy? replace the stock voice
```

| Engine | Voice | Notes |
|---|---|---|
| `edge` (default) | `bn-BD-NabanitaNeural`: female, Bangladesh. `bn-IN-TanishaaNeural`: female, West Bengal. | Microsoft neural voices through Edge's read-aloud service. Free, no key, needs internet. Fine for a family app; for a public release use `azure`. |
| `azure` | the same voices | Azure AI Speech, licensed for apps; set `AZURE_SPEECH_KEY` and `AZURE_SPEECH_REGION`. Adds short pauses inside spellings. |
| `parler` | `--speaker Aditi` (recommended female), `Rashmi`, `Riya` | AI4Bharat Indic Parler-TTS, open source (Apache 2.0), runs on your own machine; best on a GPU. Accept the model's terms on Hugging Face first. |
| `espeak` | `bn+f3` | the old placeholder, female variant |

Useful switches:
- `--rate -10%` (default): a little slower, which suits small children.
- `--pitch +10Hz`: slightly brighter.
- `--only letters,words,spelling,numbers,ui,signs`: make only some sets.

Neural voices sometimes read a lone letter oddly (ঙ, ঞ, ৎ, ং, ঃ, ঁ are the usual suspects). Listen to the letter names and re-record any odd ones in the studio.

After replacing the stock voice, bump `VERSION` in `sw.js` so installed copies fetch the new files.

## Which to choose

For a child learning at home, a parent's or grandparent's voice wins: children attend more to a familiar voice. A neural voice is the quick way to make the default sound natural for everyone, and is good for the 39 alternative words that have no stock clip yet. A good combination is to generate everything with `edge` or `parler`, then re-record the letter names in the studio.
