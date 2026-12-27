# Words, pictures and voices

## The letters and their words

The first word of each letter is the main word; the others are the alternatives from the project report. ‡ marks the words that have no stock voice clip yet. The list is generated from `scripts/build_data.py`; edit it there and run the script.

| Letter | Name the voice says | Words |
|---|---|---|
| অ | স্বরে অ | অজগর (python) |
| আ | স্বরে আ | আম (mango) |
| ই | হ্রস্ব ই | ইঁদুর (mouse) · ইট (brick) ‡ |
| ঈ | দীর্ঘ ঈ | ঈগল (eagle) |
| উ | হ্রস্ব উ | উট (camel) |
| ঊ | দীর্ঘ ঊ | ঊষা (dawn) |
| ঋ | ঋ | ঋষি (sage) · ঋতু (season) ‡ |
| এ | এ | একতারা (one-string lute) · এক (one) |
| ঐ | ঐ | ঐরাবত (the great elephant of legend) · ঐ (that one (pointing)) |
| ও | ও | ওল (elephant-foot yam) · ওড়না (scarf) ‡ |
| ঔ | ঔ | ঔষধ (medicine) |
| ক | ক | কলা (banana) · কলম (pen) ‡ |
| খ | খ | খরগোশ (rabbit) · খই (puffed rice) ‡ |
| গ | গ | গরু (cow) · গাছ (tree) ‡ |
| ঘ | ঘ | ঘড়ি (clock) · ঘর (house) ‡ |
| ঙ | উঙ | ব্যাঙ (frog) · আঙুল (finger) ‡ |
| চ | চ | চশমা (glasses) · চক (chalk) ‡ |
| ছ | ছ | ছাতা (umbrella) · ছাগল (goat) ‡ |
| জ | বর্গীয় জ | জাহাজ (ship) · জবা (hibiscus) ‡ |
| ঝ | ঝ | ঝড় (storm) · ঝুড়ি (basket) ‡ |
| ঞ | ইঞ | ইঞ্জিন (engine) · মিঞা (man (older spelling)) ‡ |
| ট | ট | টমেটো (tomato) · টব (flower pot) ‡ |
| ঠ | ঠ | ঠোঁট (lips) · ঠেলাগাড়ি (handcart) ‡ |
| ড | ড | ডিম (egg) · ডাব (green coconut) ‡ |
| ঢ | ঢ | ঢোল (drum) · ঢেউ (wave) ‡ |
| ণ | মূর্ধন্য ণ | হরিণ (deer) · বাণ (arrow) ‡ |
| ত | ত | তরমুজ (watermelon) · তারা (star) ‡ |
| থ | থ | থালা (plate) · থলি (bag) ‡ |
| দ | দ | দই (yogurt) · দরজা (door) ‡ |
| ধ | ধ | ধান (paddy) · ধনুক (bow) ‡ |
| ন | দন্ত্য ন | নৌকা (boat) · নদী (river) ‡ |
| প | প | পাখি (bird) · পাতা (leaf) ‡ |
| ফ | ফ | ফুল (flower) · ফল (fruit) ‡ |
| ব | ব | বই (book) · বাঘ (tiger) ‡ |
| ভ | ভ | ভালুক (bear) · ভাত (rice) ‡ |
| ম | ম | মাছ (fish) · মা (mother) ‡ |
| য | অন্তঃস্থ য | যমজ (twins) · যব (barley) ‡ |
| র | র | রাজা (king) · রকেট (rocket) ‡ |
| ল | ল | লেবু (lemon) · লাটিম (spinning top) ‡ |
| শ | তালব্য শ | শিয়াল (jackal) · শাপলা (water lily) ‡ |
| ষ | মূর্ধন্য ষ | ষাঁড় (bull) · ষোলো (sixteen) |
| স | দন্ত্য স | সিংহ (lion) · সাপ (snake) ‡ |
| হ | হ | হাঁস (duck) · হাতি (elephant) ‡ |
| ড় | ড-য়ে শূন্য ড় | ঘোড়া (horse) · পাহাড় (hill) ‡ |
| ঢ় | ঢ-য়ে শূন্য ঢ় | আষাঢ় (first month of the rains) · গাঢ় (deep (colour)) ‡ |
| য় | অন্তঃস্থ অ | ময়ূর (peacock) · টিয়া (parrot) ‡ |
| ৎ | খণ্ড ত | উৎসব (festival) · শরৎ (autumn) ‡ |
| ং | অনুস্বার | রং (colour) · সিংহ (lion) |
| ঃ | বিসর্গ | দুঃখ (sadness) · উঃ (ouch) ‡ |
| ঁ | চন্দ্রবিন্দু | চাঁদ (moon) · হাঁস (duck) |

Notes shown to grown-ups in the card editor flag the unusual choices: ঊষা (abstract), ঋষি (religious tone; ঋতু is offered), ঐরাবত (legend), ঐ (a pointing word), মিঞা (older spelling of মিয়া), গাঢ় (an adjective), উঃ and দুঃখ (feelings), এক and ষোলো (numbers). A grown-up can hide any of them.

## Pictures

Word pictures are image files named **exactly like the word's audio file, without the extension**:

| Audio | Picture |
|---|---|
| `assets/audio/words/c01.m4a` (কলা, the main word of ক) | `assets/img/words/c01.png` |
| `assets/audio/words/c01-2.m4a` (কলম, its alternative) | `assets/img/words/c01-2.jpg` |
| `assets/audio/numbers/014.m4a` | `assets/img/numbers/014.svg` |

Rules:
- Any of `.svg`, `.png`, `.jpg`, `.jpeg` or `.webp` works, in any letter case. If two files share a name, `.svg` wins, then `.png`.
- Run `python3 scripts/build_data.py` after adding pictures. It wires them into `data/letters.json` and `data/numbers.json`, and updates `assets/img/words/README.md`, a checklist of every file name with the ones already added. It also gives `sw.js` a new cache version, so installed copies fetch the new pictures, even ones replaced under the same name.
- **Until a word has its own picture, it shows the stock picture** (`assets/img/stock-child.svg`). In the picture test, a word without a picture is also spoken, so the question can still be answered. Settings → কার্ড marks these words ("ছবি বাকি").
- A number without a picture keeps its counting drawing (ten-frames or rods).
- Pictures are shown whole on a light card, never cropped, so any shape works; square-ish looks best.
- A grown-up's photo in the app (Settings → কার্ড) still replaces the stock picture of that one word on that device.

## What plays when

| Action | Sound |
|---|---|
| Tap the slate or a block | letter name, 250 ms pause, word |
| “বানান শুনি” | the word's spelling only |
| Picture and word test, right answer | spelling, pause, word |
| Listening test | prompt (first question), then the letter or number |

For every clip the app uses, in order: the grown-up's recording, the stock clip, then (for word clips only) an on-device Bangla voice if the device has one and the switch is on.

## How spelling is spoken

A word's spelling uses, in order: its own spelling recording, its stock spelling clip (the 50 main words have one), or a spelling built on the spot. The built spelling reads the word in writing order: each letter by its name (the letter card's voice, including the grown-up's own recording), and each vowel sign or hasanta by its name from `assets/audio/signs/`. So কলম is “ক, ল, ম”, মা is “ম, আ-কার”, নদী is “দন্ত্য ন, দ, ঈ-কার”.

The sign names were cut from the stock spelling clips by `scripts/build_sign_audio.py`: it splits each clip at its pauses, aligns the pieces to the spelling text, and keeps one clean copy of each name. ঈ-কার, ঋ-কার and ঐ-কার appear in no stock word, so they are joined from the vowel's letter clip and the “কার” half of আ-কার. Every sign name can be re-recorded in settings → কণ্ঠ.

## Adding or changing stock words

1. Edit `VOWELS` / `CONSONANTS` in `scripts/build_data.py` (word and English meaning). Its picture is the file named like its audio (see Pictures above).
2. `python3 scripts/build_data.py` rewrites `data/letters.json` and checks the counts.
3. `python3 scripts/build_audio.py` (eSpeak NG and ffmpeg) writes only the missing clips.
4. If the stock voice was regenerated with `--force`, run `python3 scripts/build_sign_audio.py` again.

The stock voice is a placeholder from eSpeak. To replace it with a family voice or a natural female neural voice, see [voice.md](voice.md).
