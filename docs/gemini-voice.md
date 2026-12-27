# A soft Bangladeshi voice with Google Gemini: step by step

This guide gives every clip in আমার বর্ণমালা a **soft, soothing female voice in Bangladeshi Bangla**: slow and clear, encouraging, and happy when the child gets it right. It uses two scripts:

- `scripts/gemini_voice.py` designs the voice, makes every clip, and puts them into the app.
- `scripts/gemini_add.py` adds new words or sentences later, in the same voice.

Plan for about an hour of hands-on time. The whole voice takes about 40 requests, which fits in one day even on Tier 1, and costs a few kronor.

## 1. Which Gemini model

Google's pricing page (checked 26 September 2026):

| Model | Free tier | Notes |
|---|---|---|
| `gemini-3.8-flash-tts` (**default**) | yes | Google's highest-fidelity TTS; supports Bangla, Voice design, and pause tags |
| `gemini-3.8-flash-lite-tts` | yes | Faster and cheaper, a little less nuanced |
| `gemini-2.5-pro-preview-tts` ("Gemini Pro TTS") | **no** | Paid only, an older preview. It has no Voice design, so the Bangladeshi accent cannot be fixed as reliably. |

**If you pay anyway,** the app's whole voice is about 13 minutes of audio, which costs well under a dollar on any of these. Paying mainly buys speed and keeps your requests out of Google's training data.

**With a paid key** (billing or a prepaid balance in AI Studio):
- Requests are not used to improve Google's products.
- The whole voice is about 13 minutes of audio, roughly 20,000 audio tokens at $9 per million. That is about $0.20, a couple of kronor. Remaking everything with `--force` costs the same again.
- **Tier 1 still has a daily request limit:** 100 requests a day for `gemini-3.8-flash-tts`, reset at midnight Pacific time. That's why the script puts several clips into each request (section 9): the whole voice takes about 40 requests instead of 359.

**Free tier facts** (if you ever use a key without billing):
- Google may use free-tier requests to improve its products. Only the app's stock words and sentences are sent.
- Limits are shown per project at <https://aistudio.google.com/rate-limit>. The daily limit resets at midnight Pacific time.

## 2. How the voice is made right for a small child

| What you asked for | How the script does it |
|---|---|
| **Female** | The voice is designed as a woman (`gender: female`). If you skip design, the fallback is Achernar, a soft female studio voice. |
| **Soft and soothing** | The designed voice is described as soft, warm and gentle, and each learning clip is asked for "soft, soothing and very clear". |
| **Slow, clear pronunciation, encouraging** | Every clip is asked for "speaking slowly". Single letters, words and numbers end with a দাঁড়ি so they sound calm and sure, not like a question. `install --tempo 0.9` slows everything further if needed. |
| **Bangladeshi Bangla** | The voice is designed for `bn-BD` with "a natural standard Dhaka Bangla accent". Google's guidance is to put accent, gender and age into the designed voice rather than the per-clip style. The word forms follow Bangladeshi textbooks (see section 13). |
| **Spelling with nice pauses** | Letters are separated by a real pause: "ক, ‹short pause› ল, ‹short pause› আ-কার।", asked for "very slowly". When the app builds a spelling itself, it now leaves a 0.35-second pause between letters. |
| **Happy, exciting praise** | Praise is asked for "very happy, excited and proud". A wrong answer gets "gentle, kind and encouraging", never disappointed. |

The per-clip styles:

| Clips | Style sent with each request |
|---|---|
| letter names, sign names | soft, soothing and very clear, speaking slowly |
| words | soft, warm and cheerful, speaking slowly and clearly |
| numbers | soft, warm and clear, speaking slowly |
| spellings | calm, soft and very clear, speaking very slowly |
| শোনো / দেখো prompts | friendly, gentle and encouraging, speaking slowly |
| সাবাশ and praise lines | very happy, excited and proud, bright and encouraging |
| after a wrong answer | gentle, kind and encouraging, speaking slowly |

## 3. What gets made

| Set | Clips | Example |
|---|---|---|
| `letters` | 50 | স্বরে অ, দন্ত্য ন, চন্দ্রবিন্দু |
| `words` | 94: the 50 main words and all 44 alternatives (plus any you add) | কলা, কলম, মিঞা, লাটিম |
| `spelling` | 94: one for every word | ক, ল, আ-কার |
| `numbers` | 100 | এক … সাঁইত্রিশ … একশত |
| `ui` | 5 prompts and 5 praise lines | মন দিয়ে শোনো, তারপর ঠিকটা ছুঁয়ে দাও! |
| `signs` | 36: every part in `data/spelling.json` (কার, হসন্ত, ফলা, রেফ, the connectors -য়ে and যুক্ত, punctuation) | আ-কার, হ্রস্ব ই-কার, হসন্ত |

That is 359 clips.

**Every word in `data/letters.json` gets both a word clip and a spelling clip:**
- the main words;
- every alternative, including the 39 that are silent in the app today;
- any word you add later.

The list is read from the data files each time, so nothing can be left out. Section 11 shows how to check.

## 4. Get an API key

1. Open <https://aistudio.google.com/apikey>, sign in, and choose **Create API key**. A free project is fine.
2. Set the key in the terminal you will use:

   ```bash
   export GEMINI_API_KEY="paste-your-key-here"         # macOS, Linux
   ```

   ```powershell
   $env:GEMINI_API_KEY = "paste-your-key-here"         # Windows PowerShell
   ```

Keep the key private: never put it in the app's files or in git.

## 5. Prepare your computer

- **Python 3.10 or newer.** No packages are needed.
- **ffmpeg**: `brew install ffmpeg` (macOS), `sudo apt install ffmpeg` (Debian, Ubuntu), `winget install ffmpeg` (Windows).
- Open a terminal **in the app folder** (`amar-borno-mala/`) and run every command from there.

## 6. Design your Bangladeshi voice

```bash
python3 scripts/gemini_voice.py design
```

This creates three soft, female, Bangladeshi Bangla voices for small children with Gemini's Voice design:

1. **teacher**: a loving preschool teacher in her late twenties.
2. **mother**: a calm mother in her early thirties.
3. **apu**: a sweet elder sister in her early twenties, slightly higher-pitched.

Each one says the same sample in the app's own kind of speech: a letter, a word, a spelling with pauses, and a praise line. The samples are saved in `build/gemini/audition/design-1-teacher.wav` and so on.

Listen on the speaker your child will use, then choose one:

```bash
python3 scripts/gemini_voice.py use 1
```

Designed voices are saved in your Google project for a year. Everything later uses the chosen voice, including `gemini_add.py`.

**Not quite right?** Describe your own in one or two sentences, then listen and `use` it:

```bash
python3 scripts/gemini_voice.py design --description "A very soft, soothing young Bangladeshi woman with a sweet, gentle voice and a clear Dhaka Bangla accent, speaking slowly and lovingly to a three-year-old."
```

**Tips for the description:**
- Keep it to one or two sentences: long descriptions make the voice drift.
- Mention "Bangladeshi" and "Dhaka Bangla accent" if you hear a Kolkata accent.
- Add "very soft" or "slightly higher-pitched" to make it sound younger.

Prefer a studio voice instead? `python3 scripts/gemini_voice.py audition` plays your designed voices plus four soft female studio voices. Then choose one with, for example, `use Achernar`.

## 7. See exactly what will be sent

```bash
python3 scripts/gemini_voice.py generate --dry-run
```

This shows the first requests word for word, with their style, and sends nothing. For example:

```text
[calm, soft and very clear, speaking very slowly]
স্বরে অ, <short pause> বর্গীয় জ, <short pause> গ, <short pause> র।
```

## 8. Try a small sample first

```bash
python3 scripts/gemini_voice.py generate --only letters,ui
```

This makes the 50 letter names plus the prompts and praise lines. Listen to `build/gemini/raw/letters/` and `build/gemini/raw/ui/`.

If you want a change:
- **Another voice:** run `use 2`, then add `--force` to generate again.
- **One style for everything:** add `--style "..."`. Normally the per-clip styles above are better.

## 9. Generate everything

```bash
python3 scripts/gemini_voice.py generate
```

- **Several clips per request (default `--batch auto`):**
  - letters, words, numbers and sign names: up to 12 per request, with a long pause between them;
  - spellings and sentences, which have pauses of their own: 6 or 5 per request, with a double long pause.

  The recording is then cut at the long pauses. The cut is only made when those pauses are clearly longer than every pause inside a word or spelling. Otherwise the batch is asked again in two halves, so a clip is never cut in the wrong place. Everything comes to about 40 requests.
- **The daily limit:** Tier 1 allows 100 requests a day for this model. If a run reaches it, the script stops cleanly, says when the limit resets on your clock, and keeps everything finished. Run the same command after the reset. Or start with `--wait` and leave the window open: it waits for the reset and carries on by itself. `status` shows how many requests you have used today.
- **One clip per request** (`--batch 1`) is only worth it with a higher daily limit.
- **Slowing down:** the script also waits whenever Google says "slow down".
- **Stopping yourself:** Ctrl+C is safe; nothing finished is lost.

## 10. Check the result

```bash
python3 scripts/gemini_voice.py status
```

`status` shows what is made. It also lists clips with an unusual length, which are worth a listen.

To make particular clips again:

```bash
python3 scripts/gemini_voice.py generate --redo 'letters/c05' --redo 'words/c10*'
```

**Listen especially to:**
- ঋ, ঙ (উঙ), ঞ (ইঞ), ৎ (খণ্ড ত);
- the three signs (অনুস্বার, বিসর্গ, চন্দ্রবিন্দু);
- a few spellings.

If one letter still sounds off after a redo, record just that one yourself in the app (Settings → কণ্ঠ → কণ্ঠ-স্টুডিও).

## 11. Check that every word has a voice

`status` ends with what the app will actually play. It reads this straight from the app's data files after `install`:

```text
What the app plays (from data/letters.json, numbers.json, ui.json):
  ✓ letter names    50 / 50
  ✓ words           94 / 94
  ✓ spellings       94 / 94
  ✓ numbers        100 / 100
  ✓ test prompts     5 / 5
  ✓ praise lines     5 / 5
  ✓ sign names      11 / 11
  Every letter, word (all alternatives included), spelling, number and sentence has a voice.
```

`install` prints the same table at the end. If anything is still missing, it shows a ✗, names the missing clips, and exits with an error, so nothing silent slips through.

To see the whole pipeline work without a key (tones instead of speech), run `python3 tests/voice_pipeline.py`. It copies the app, runs design, use, generate, install and an added word, then checks four things:
- all 94 words and their spellings are wired into the data;
- all 361 clips load over HTTP;
- in the real app, the alternatives কলম and মিঞা play their own clips;
- the added word কাক does too.

## 12. Replace the current audio

```bash
python3 scripts/gemini_voice.py install
```

Add `--tempo 0.9` if the voice is still a little fast for your child. It slows every clip by 10 % without changing the pitch.

`install` does five things:

1. Backs up the current `assets/audio/` to `build/audio-backup-<date-time>/`.
2. Cleans each clip (trims silence, evens loudness, AAC `.m4a` at 24 kHz) and writes it over the old file.
3. If you made no spellings, removes the old robotic spelling clips, so the app spells with the new voice.
4. Rebuilds `data/letters.json`.
5. Changes `VERSION` in `sw.js`, so phones that already have the app download the new voice.

Where the files go:

| Folder in `assets/audio/` | Files |
|---|---|
| `letters/` | `v01.m4a` … `v11.m4a`, `c01.m4a` … `c39.m4a` |
| `words/` | `c01.m4a` (main word of ক), `c01-2.m4a` (its alternative), … |
| `spelling/` | the same names as `words/` |
| `numbers/` | `001.m4a` … `100.m4a` |
| `ui/` | `listen-touch`, `spell`, `well-done`, `try-again`, `again`, `praise-1` … `praise-5` (`.m4a`) |
| `signs/` | `aa`, `i`, `ii`, `u`, `uu`, `ri`, `e`, `oi`, `o`, `ou`, `hasanta` (`.m4a`) |

To **undo**, copy the backup folder back over `assets/audio/`, then run `python3 scripts/build_data.py`.

## 13. Try it, then publish

```bash
python3 -m http.server 8000
```

Open <http://localhost:8000/>. Try these:
- Tap a few letters, and tap the same letter again to hear its next word.
- Try **বানান শুনি**.
- Finish a test round: a different praise line is shown and spoken each time.
- If the app was already open, reload once or twice.

To publish, upload the whole folder to your web host, or commit and push.

## 14. The words and sentences

**Test prompts and praise lines** are in `data/ui.json`. They were written as everyday Bangladeshi Bangla, the way a teacher or parent in Dhaka talks to a small child, not translations:

| When | Sentence |
|---|---|
| a listening test starts | মন দিয়ে শোনো, তারপর ঠিকটা ছুঁয়ে দাও! |
| the picture test starts | ছবিটা দেখো, তারপর ঠিক শব্দটা বেছে নাও! |
| the child asks to hear it again | আরেকবার শোনো! |
| a wrong answer | প্রায় হয়ে গেছে! আরেকবার চেষ্টা করো তো! |
| end of a round (one at random) | সাবাশ! খুব ভালো হয়েছে! · বাহ! দারুণ হয়েছে! · চমৎকার! তুমি পেরেছ! · অসাধারণ! একদম ঠিক! · খুব ভালো! এভাবেই চালিয়ে যাও! · তুমি অনেক মন দিয়ে খেলেছ! সাবাশ! |

**Praise:**
- The praise lines value effort ("মন দিয়ে খেলেছ", "এভাবেই চালিয়ে যাও") as much as being right.
- The chosen line is also shown on the end screen.

**Bangladeshi word forms:**
- ১০০ is **একশত**, the form in Bangladeshi textbooks (one step before it was একশ); একশো is the West Bengal form.
- থ's second word is **থলি**, not the West Bengal থলে.

**Other choices already follow Bangladeshi use:**
- **Letter names:** উঙ, ইঞ, অন্তঃস্থ অ for য়, ড-য়ে শূন্য ড়.
- **Words:** লাটিম (not লাট্টু), শাপলা.
- **Numbers:** বিশ (not কুড়ি), সাঁইত্রিশ, ঊনচল্লিশ.

## 15. Adding words or sentences later

`scripts/gemini_add.py` uses the chosen voice and the same per-clip styles.

**Words:**

```bash
python3 scripts/gemini_add.py word ক কাক --meaning crow --image ~/Pictures/crow.png
python3 scripts/gemini_add.py words my-words.csv       # columns: letter,word,meaning,image
```

**Sentences:**

```bash
python3 scripts/gemini_add.py prompt try-again "উঁহু, আরেকবার দেখো তো!"
python3 scripts/gemini_add.py praise "দারুণ খেলেছ!" "তুমি তো একদম পাকা খেলোয়াড়!"
```

A new praise line gets the happy, excited style; a new `try-again` sentence gets the gentle one.

**Housekeeping:**

```bash
python3 scripts/gemini_add.py list
python3 scripts/gemini_add.py remove praise-6          # or a word id such as c01-3
```

## 16. Troubleshooting

| Problem | What to do |
|---|---|
| "Set GEMINI_API_KEY first" | Set the key in the same terminal window (step 4). |
| "Voice design needs a Gemini 3.8 TTS model" | Leave `--model` out, or use `gemini-3.8-flash-tts`. |
| The accent sounds like Kolkata | `design --description` with "Bangladeshi" and "Dhaka Bangla accent", then `use` it and `generate --force`. |
| The voice isn't soft enough | Try another designed voice (`use 2`, `use 3`), or design one with "very soft, sweet, gentle". |
| Too fast | Reinstall with `install --tempo 0.9` (or 0.85): no new requests needed. |
| Spelling pauses too short or long | The pause is `<short pause>`; for longer ones, set a style with `--style "... pausing clearly after every letter"` and `--redo 'spelling/*'`. |
| "Gemini API error 400 / 403" | Check the voice name or id; 2.5 Pro TTS needs billing. |
| "Google asks to slow down" | Nothing to do: it waits. If it happens a lot, add `--rpm 4`. |
| "Stopped for now … limit: 100 requests per day" | The daily request limit: run the same command after the reset time it prints, or use `generate --wait`. Finished clips are kept. |
| "Stopped for now" for another reason | Top up the prepaid balance if it ran out, then run the same command again. |
| `install` ends with ✗ lines | Those clips are missing: run `generate` (it makes only what is missing), then `install`. |
| "ffmpeg is needed" | Install ffmpeg (step 5). |

## 17. Command reference

`gemini_voice.py`

| Command | Options |
|---|---|
| `design` | `--description "…"`, `--model` |
| `use N or NAME` | (none) |
| `voices` | (none) |
| `audition` | `--voices a,b`, `--text "…"` |
| `generate` | `--only sets`, `--wait`, `--batch auto or N` (default auto), `--dry-run [N]`, `--redo pattern`, `--force`, `--limit N`, `--rpm N` (default 20), `--voice`, `--style`, `--model` |
| `status` | shows what is made, and what the app plays |
| `install` | `--tempo 0.9`, `--no-backup`, `--no-bump`, `--keep-old-spelling` |

`gemini_add.py`

| Command | Options |
|---|---|
| `word LETTER WORD` | `--meaning`, `--image FILE` (saved under the word's audio name), `--note`, `--no-audio` |
| `words FILE.csv` | (none) |
| `prompt KEY "TEXT"` | (none) |
| `praise "TEXT" …` | (none) |
| `list` | (none) |
| `remove ID` | (none) |

Offline self-test, with no key and no network (tones instead of speech), on a copy of the app:

```bash
GEMINI_FAKE=1 python3 scripts/gemini_voice.py design
```
