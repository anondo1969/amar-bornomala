# ছড়া: adding and managing rhymes

This guide is for whoever maintains the app. The app's rhymes are added, changed and removed with one command, `scripts/rhymes.py`. Families cannot change their text or delete them: in the app (Settings → ছড়া) they can give a verse their own picture and their own voice, and move the rhymes in the menu; the text size is under Settings → স্লেট. Since 8.12 a family can also make rhymes of their own in the app ([9](#9-what-families-can-change)); those live on their device, not in `data/rhymes.json`.

Each rhyme is shown as a series of cards, one card per verse: the verse's text above its picture (beside it on a sideways phone or tablet), the picture always whole, never cut. The first card also shows the rhyme's title and author.

## In short

```bash
python3 scripts/rhymes.py new ~/rhymes/khoka             # 1. a folder with a poem.txt to fill in
#                                                         # 2. write the rhyme in poem.txt; put the pictures next to it:
#                                                         #    1.png, 2.png … (and recordings 1.m4a … if you have them)
python3 scripts/rhymes.py add ~/rhymes/khoka --dry-run   # 3. see how it is read, without changing anything
python3 scripts/rhymes.py add ~/rhymes/khoka             # 4. add it
npm start                                                 # 5. look at it: http://localhost:8000, menu → ছড়া
#                                                         # 6. publish as usual (commit and push)
```

Run every command from the app's folder.

## What you need, once

- **Python 3**, as for the other scripts.
- **Pillow**, for the pictures: `pip install pillow` (or `python3 -m pip install --user pillow`).
- **ffmpeg**, for recordings: `brew install ffmpeg` on a Mac, `apt install ffmpeg` on Linux. A rhyme without recordings does not need it.

## 1. The rhyme's folder

Prepare each rhyme as one folder, anywhere on your computer. Keep it **outside** the app's folder: everything under `assets/` is published.

```text
khoka/
  poem.txt        the title, the author and the verses
  1.png           the picture of verse 1
  2.jpg           the picture of verse 2
  …
  1.m4a           optional: the recording of verse 1
  3.wav           optional: the recording of verse 3
```

- **Pictures:** png, jpg, jpeg, webp, gif, bmp or tif, any size and any shape (upright, square, wide). They are shown whole, so nothing in them is ever cut off. Their resolution is kept.
- **Recordings** (optional): m4a, mp3, wav, ogg, opus, webm, aac, flac, aif or caf. A verse without a recording plays a short two-note chime until it has one.
- **Names:** the **last number in a file's name** says which verse it belongs to: `3.png`, `03.png`, `৩.png`, `verse-3.png` and `khoka 3.jpg` all belong to verse 3. A file whose name has no number, or a number with no verse (`IMG_2041.jpg`), is left out, and the command says so. Two files for the same verse (`3.png` and `3.jpg`) stop the command.

## 2. poem.txt

Write the rhyme as it is printed. Each verse becomes one card.

**Numbered form** (the one used for বোম্বাগড়ের রাজা): a line with only a number starts a verse.

```text
১
বোম্বাগড়ের রাজা
সুকুমার রায়

কেউ কি জান সদাই কেন বোম্বাগড়ের রাজা—
ছবির ফ্রেমে বাঁধিয়ে রাখে আমসত্ত্ব ভাজা?

২
রানীর মাথায় অষ্টপ্রহর কেন বালিশ বাঁধা?
```

**With headers**, which is the clearest way, and works with both forms:

```text
শিরোনাম: খোকা ঘুমালো
লেখক: লোকছড়া

১
খোকা ঘুমালো পাড়া জুড়ালো
বর্গী এল দেশে

২
বুলবুলিতে ধান খেয়েছে খাজনা দেব কিসে?
```

**Stanza form:** without any numbers, verses are separated by blank lines.

The rules:

- **Verse numbers:** a line with only a number (`১`, `2`, `৩.`, `(৪)`) starts a verse, and everything under it until the next number belongs to it. Blank lines inside a verse do not matter. The numbers are only markers: the cards are numbered ১, ২, ৩ … in the order of the file, and the command notes it if the numbers in the file skip or repeat.
- **Title and author:** from `শিরোনাম:` and `লেখক:` lines (also `title:`, `author:` or `কবি:`). Without them, the first line of the file is the title and the second the author.
- **No known author:** write `লেখক: লোকছড়া`, or an empty `লেখক:`, so that the first line of the verse is not taken for the author.
- **Comments:** lines that start with `#` are left out.
- **Limits:** a verse can have up to 8 lines, and a line up to 200 characters. A longer verse is better split into two cards, each with its own picture.
- **The text is kept exactly as written:** `’` apostrophes, `‘ ’` quotes, the poem's own dashes, and invisible joiners such as the ZWNJ in ট্যাঁক্‌ঘড়ি. Only extra spaces are evened out. It is stored in Unicode NFC, like all the app's Bangla.

`python3 scripts/rhymes.py new <folder>` makes a folder with a `poem.txt` that shows this layout.

## 3. Adding a rhyme

```bash
python3 scripts/rhymes.py add ~/rhymes/khoka --dry-run      # check first
python3 scripts/rhymes.py add ~/rhymes/khoka
```

The command:

1. reads `poem.txt` and matches the pictures and recordings to the verses. It shows every verse with what it found, and notes files it left out.
2. gives the rhyme the next free id: `r02`, `r03` and so on. An id is never given twice, not even after a rhyme is removed.
3. turns each picture into WebP at its own resolution (quality 80; a picture that is already WebP is kept as it is): `assets/rhymes/r02/r02-01.webp`. It also makes a small copy, 400 px on its longer side, for the menu and the settings: `r02-01.thumb.webp`.
4. turns each recording into the stock clips' standard (AAC, mono, 24 kHz, the quiet ends trimmed, even loudness): `assets/rhymes/r02/r02-01.m4a`.
5. writes the rhyme into `data/rhymes.json`, last in the menu.
6. runs `scripts/build_data.py`. That fills in the file paths and the pictures' sizes, points verses without a recording to the chime, writes `data/files.json` (a fingerprint of every file) and gives the offline copy a new version.

Options:

| Option | What it does |
|---|---|
| `--dry-run` | only shows what would be added |
| `--position 1` | its place in the menu (1 = first); the default is last |
| `--allow-missing-pictures` | adds it even if some verses have no picture (they show the app's own picture) |
| `--force` | adds it even if a rhyme with the same title exists |

Without `--allow-missing-pictures`, a verse without a picture stops the command, so a mistyped file name is caught.

## 4. Looking at it before you publish

```bash
npm start            # or: python3 -m http.server 8000
```

Open http://localhost:8000/, then the menu (সব বর্ণ, সংখ্যা, ছড়া ও খেলা) → **ছড়া**.

- **Menu with one rhyme:** the ছড়া section shows its verses.
- **Menu with several rhymes:** it shows a cover for each (its first picture, title and author). A cover opens the rhyme at its first verse. The rhyme on the slate, or the one last opened, is shown with its verses above the covers.
- **On the slate:** the arrows and swipes stay inside one rhyme (১ / ১২ … ১২ / ১২, then round again).
- **Sideways** (a phone or tablet turned, or a computer's wide window): the picture sits on the left, as tall as the card allows, and the verse on the right, on as many lines as it needs.
  - **On a computer** the picture's part is about 70 %, so the paintings beside the card stay in view.
  - **On a phone or tablet** the card fills the screen's width and the text has the rest. A sideways phone is short, so the picture cannot grow; the text grows instead.
  - **The text's size** is the largest at which the rhyme's longest verse fits (at most 34 px), the same on every verse of the rhyme. The app tries it on hidden copies of the verses, so it allows for where the lines wrap. Settings → স্লেট → ছড়ার লেখার মাপ makes it smaller, or bigger only as far as it still fits.
  - **On a short screen** (a phone) the verse's number and the speaker sit beside the text, not in a row above it.
- **Settings → ছড়া:** with several rhymes, it lists them; a rhyme shows its verses, and a verse opens its page.

In the terminal:

```bash
python3 scripts/rhymes.py list             # every rhyme: verses, pictures, voices, size
python3 scripts/rhymes.py list --verses    # … and every verse
python3 scripts/rhymes.py check            # problems: missing pictures, stray files, wrong ids …
```

## 5. Publishing

Commit and push as usual. The publishing workflow runs `build_data.py` and `export_web.py` (see [deploy-mahbub-se.md](deploy-mahbub-se.md)).

- **No version to raise:** you do not need to change `RELEASE` in `sw.js` (only code changes need that). The content version changes by itself.
- **What families download:** their devices fetch the new rhyme's files the next time they open the app with internet. Everything that did not change is taken from their offline copy instead of being downloaded again: `data/files.json` tells the app which files are new.
- **For search engines:** `build_data.py` also rewrites `bangla-rhyme-list/` (every rhyme with its title and author, and each verse's picture with its lines below) and `sitemap.xml`, so a new rhyme's pictures can be found too ([deploy-mahbub-se.md](deploy-mahbub-se.md#search-engines-the-list-pages-and-sitemapxml)). A removed rhyme leaves them.

## 6. Changing a rhyme

```bash
python3 scripts/rhymes.py update r02 <folder>
```

It replaces what the folder has, and nothing else:

- **`poem.txt`:** the title, the author and the verses. If the number of verses changes, the verses at the end are removed (with their files) or added. A `poem.txt` with only the `শিরোনাম:` and `লেখক:` lines changes just those.
- **Numbered pictures:** those verses' pictures.
- **Numbered recordings:** those verses' voices; those verses no longer play the chime.

Families' own pictures and voices belong to a verse's id: `r02-03` is the third verse. If you put a new verse in the middle, every verse after it moves up one id, and a family's recording of the old third verse would play on the new third verse. So add new verses at the end, or check with the families that use their own voices.

Use `--dry-run` to see the change first.

## 7. The voices

The verses of বোম্বাগড়ের রাজা play the chime (`assets/rhymes/placeholder.m4a`) until they have a voice. Four ways to give them one:

1. **Record anywhere** (a phone's voice memo app gives `.m4a`), name the files by verse (`1.m4a` … `15.m4a`), put them in a folder, and run:
   ```bash
   python3 scripts/rhymes.py update r01 ~/recordings/bombagor
   ```
   A folder with only some recordings changes only those verses.
2. **Record in the app**, on any device: Settings → ছড়া → a verse → **রেকর্ড** (up to 5 minutes; the page links to the next verse, so a whole rhyme can be recorded in one go). These stay on that device. To make them the voice for everyone, export a backup (Settings → ব্যাকআপ) and run:
   ```bash
   python3 scripts/voice_from_backup.py amar-borno-mala-backup-YYYY-MM-DD.zip
   ```
   It copies every verse recording into its rhyme's folder (and every other recording to its place) and rebuilds the data.
3. **By hand:** save a clip as `assets/rhymes/r01/r01-03.m4a` (AAC, mono; see the audio standard in [RUNBOOK.md, 5.2](RUNBOOK.md#52-the-audio-standard)), then run `python3 scripts/build_data.py`.

4. **With Gemini:** a soft, soothing reading for small children, in Bangladeshi Bangla, from the same `poem.txt`:
   ```bash
   export GEMINI_API_KEY=...                                     # never put the key in a file
   python3 scripts/rhyme_voice.py ~/rhymes/bombagor              # a woman's voice → ~/rhymes/bombagor-female/01.wav …
   python3 scripts/rhyme_voice.py ~/rhymes/bombagor --voice male # a man's voice   → ~/rhymes/bombagor-male/
   python3 scripts/rhymes.py update r01 ~/rhymes/bombagor-female # the verses get these voices
   ```
   `--audition` reads the first verse in a few voices to choose from, `--mood` sets the reading (gentle, lullaby, playful, cheerful), and `--verses 3,5 --force` makes single verses again. The voice is remembered, so every rhyme sounds the same. All options are at the top of the script; `TTS_FAKE=1` tries it without a key.

To bring the chime back for a verse, delete its `.m4a` file and run `build_data.py`.

## 8. Order, removing, checking

```bash
python3 scripts/rhymes.py move r03 1       # r03 first in the menu
python3 scripts/rhymes.py remove r02       # asks first; add --yes to skip the question
python3 scripts/rhymes.py check --fix      # also remakes small pictures that are missing or out of date
```

- **What `remove` does:** it deletes `assets/rhymes/r02/` and leaves a small marker in `data/rhymes.json`: `{"id": "r02", "retired": "2026-11-17", "title_was": "…"}`. The app does not show it.
- **Keep the marker:** it makes sure `r02` is never given to another rhyme, because a family's own recordings of the old verses must never play on new ones.
- **`check --fix`:** use it after replacing a picture by hand (`assets/rhymes/r01/r01-03.webp`), so its small copy is made again.

## 9. What families can change

In Settings → ছড়া, a family can:

- give a verse its own picture (taken or chosen; kept whole, made smaller only above 1600 pixels);
- give a verse its own voice (recorded or from a file, up to 5 minutes);
- **make rhymes of their own** (নতুন ছড়া বানাই): a name and a writer (both needed; a button writes লোকছড়া for a rhyme whose writer is unknown), and up to 30 cards, each with its lines (up to 6 lines of 60 characters; any language), its voice (needed; recorded or from a file, up to 5 minutes) and a picture (if they like). They can change their rhymes in the same editor, and delete them after a warning they must confirm;
- **set the order** of all rhymes in the menu, the app's and their own (ছড়ার ক্রম বদলাই; the setting `rhymeOrder`).

In Settings → স্লেট → ছড়ার লেখার মাপ, right after the card sizes, they set the size of the verses' text on the slate (70–160 %; a bigger text makes the picture smaller, never cut).

They cannot change the text of the app's rhymes, add or remove their verses, or delete them. Their pictures, voices and own rhymes stay on their device and travel in their backups. When you update a rhyme, their own pictures and voices stay with the verse ids, as described in [6](#6-changing-a-rhyme).

**A family's own rhymes** are records `u01`, `u02` … in the device's storage (their cards are `u01-01`, `u01-02` …, by place), so they never meet the app's ids (`r01` …). A card of theirs without its own picture shows `assets/rhymes/own-rhyme.webp` (1200 × 1500, 4:5) and `own-rhyme.thumb.webp` (320 × 400) on the tiles; replace both under the same names to change it, then run `build_data.py`. Their rhymes are not on the public list page (`bangla-rhyme-list/`), which shows the app's rhymes only.

## 10. Size and the offline copy

Every device keeps every rhyme for offline use. A picture of about 1100 × 1400 pixels is 0.5–0.7 MB as WebP, so a rhyme of 15 verses is about 9–10 MB; recordings and small pictures add little.

- **On the first visit,** the rhymes are fetched in the background, a few files at a time. The app can be used meanwhile, and nothing waits for them.
- **On later visits,** only new or changed files are fetched.

Pictures are kept at the resolution you give. To make a rhyme lighter, make the pictures smaller before you add it; about 900 pixels wide still looks sharp on a phone.

## 11. Where everything is

| Path | What it is |
|---|---|
| `scripts/rhymes.py` | the command: `new`, `add`, `update`, `move`, `remove`, `list`, `check` |
| `scripts/rhyme_voice.py` | a Gemini reading of every verse, in the file names `rhymes.py` takes |
| `data/rhymes.json` | the rhymes, in menu order: title, author, verses (their lines), and the files that `build_data.py` filled in |
| `assets/rhymes/r01/` | one rhyme's files: `r01-03.webp` (picture), `r01-03.thumb.webp` (small copy), `r01-03.m4a` (voice, if any) |
| `assets/rhymes/placeholder.m4a` | the chime played by a verse without a voice |
| `data/files.json` | every file's fingerprint, written by `build_data.py`, so an update downloads only what changed |
| `scripts/build_data.py` | fills in `data/rhymes.json`, writes `data/files.json`, stamps `sw.js`, rewrites `bangla-rhyme-list/` and `sitemap.xml` (`scripts/catalogue.py`) |
| `js/content.js` | `cleanRhymes` reads the rhymes; `verseCard` makes a verse's card (the family's picture and voice on top) |
| `js/learn.js` | the slate and the ছড়া menu |
| `js/settings/rhymes.js` | Settings → ছড়া (and `versePreview`, also used by ছড়ার লেখার মাপ in `js/settings/slate.js`) |
| `tests/rhymes_check.py` | checks the whole path: the command, the app, the settings and the offline update |

A verse in `data/rhymes.json`, as `build_data.py` writes it:

```json
{
  "id": "r01-01", "n": 1, "numeral": "১",
  "lines": ["কেউ কি জান সদাই কেন বোম্বাগড়ের রাজা—", "ছবির ফ্রেমে বাঁধিয়ে রাখে আমসত্ত্ব ভাজা?"],
  "image": "assets/rhymes/r01/r01-01.webp", "width": 1122, "height": 1402,
  "thumb": "assets/rhymes/r01/r01-01.thumb.webp",
  "audio": "assets/rhymes/placeholder.m4a", "placeholder": true
}
```

You can correct a typo in a verse's `lines` (or a title) directly in this file and then run `build_data.py`; for anything with files, use the command.

Ids go up to `r999`, and each rhyme can have up to 999 verses.

## 12. When something goes wrong

| Message or symptom | What to do |
|---|---|
| `no picture for verse 3` | name the pictures by verse number (`3.png`), or add `--allow-missing-pictures` |
| `two files for verse 2` | keep one of them (for example `2.png` or `2.jpg`) |
| `the rhyme needs a title` | add a line `শিরোনাম: …` to `poem.txt` |
| The author is wrong (the first line of the verse became the author) | add `লেখক: …` (or an empty `লেখক:`) |
| `verse 4 has 10 lines` | split it into two verses, each with its own picture |
| `pictures need Pillow` | `pip install pillow` |
| `recordings need ffmpeg` | install ffmpeg, or add the rhyme without recordings |
| A verse shows the app's own picture | its picture is missing: `python3 scripts/rhymes.py list --verses` |
| `check` reports `assets/img/rhymes/` or `assets/audio/rhymes/` | the places used by 8.5.0: delete both folders |
| A phone still shows the old rhyme after publishing | it updates in the background on the next visit with internet; open the app once more |
