# Customization and backup

Everything a grown-up changes is kept in this browser on this device, in IndexedDB. The stock files are never modified; “স্টকে ফিরি” always brings the original back.

## First launch

The first visit on a device opens the welcome page, at the app's own address (`index.html`, `/primer/`): the about page's introduction and sections, and two paths: **নিজের মতো সাজাই** (open settings, or restore a full backup) or **ডিফল্ট দিয়ে শুরু করি**. After either, the app (`app.html`) opens, and from then on the app's address goes straight to it on that device (`?welcome` shows the welcome page anyway). Its layout is the HTML; its words are in `text/texts.json`, in the `first-launch` section and, for the sections it shares with the about page, the `about` section. A video can sit above the last buttons: it shows a poster, and loads from YouTube only when someone presses play.

## Settings sections (`settings.html`)

| Section | What it changes |
|---|---|
| সাজাই `#identity` | the app's Bangla name and its size; the main picture (camera or gallery) and its size; **কীভাবে সাজাবেন**, nine steps with a picture each: a step done in another section links there (the first two, the name and the picture, are on this page) |
| কার্ড `#cards` | every card; `#cards/c25` opens one card directly. The "ছবি বাকি" filter shows words still on the stock picture. |
| ছড়া `#rhymes` | the rhymes, in the menu's order. The app's rhymes: for each verse its own picture (kept whole, never cut) and its own voice (up to 5 minutes); `#rhymes/r02` opens one, `#rhymes/r01-03` one verse, with links to the verse before and after. Verses that still play the chime (no voice yet) are marked. Their text is the rhyme as printed and cannot be changed, and they cannot be deleted ([rhymes.md](rhymes.md)). **The family's own rhymes** (8.12): **নতুন ছড়া বানাই** (`#rhymes/new`) makes one: a name and a writer (both needed; the button লোকছড়া for a rhyme whose writer is unknown), and cards, each with its lines and voice (both needed) and a picture if you like; `#rhymes/u01` changes one or deletes it (after a warning with "I understand" to tick). **ছড়ার ক্রম বদলাই** (`#rhymes/order`) moves any rhyme up or down in the menu. |
| কণ্ঠ `#voices` | every voice in folding sections, each showing how much is in the family's own voice: the letters (the **বর্ণের কণ্ঠ-স্টুডিও**, `#voices/studio`, records the letter names and, if wanted, the spelling signs in one sitting), words and numbers (recorded in the card section, where the picture and letter are in view), spelling (nothing to record), the spelling signs, the 15 right-answer words, the 15 wrong-answer phrases, the 10 end-of-game sentences, the other game sentences, and the app's name; and the switch for the device's own Bangla voice, for words without a recording |
| খেলা `#games` | answer mode, number of tiles, questions per round, whether a wrong tile stays pink (on by default), whether the right tile glows after two wrong tries (on by default; off: it never glows), whether listening games show the answer's picture after a wrong answer (on by default), sound-alike letters in hard tests, whether games use every card; at the bottom, **কতবার খেলা হলো**: how often each game was played (counted on this device only, never sent anywhere) |
| ব্যাকআপ `#backup` | backup, restore, persistent storage, erase |
| স্লেট `#slate` | what the child's slate shows (a letter's other cards, English digits under the Bangla ones, the settings lock and the menu lock), then its sizes: letter and word size on the card, with a live preview; **ছড়ার লেখার মাপ**, the rhymes' text on the slate (70–160 %, with the first verse as a preview); and **টাইলের মাপ**, the tiles in the menu and the games (auto, or your own size) |

## A letter's cards

A letter can have any number of **cards**: a word with its picture, meaning and voices. One of them is the **default**:
- it is the only card the child's main screen shows;
- by default, it is the only one the games use.

The first card in a letter's list is its default. The first time, that is the letter's first stock card.

In Settings → কার্ড → a letter:

| You want to | How |
|---|---|
| choose what the child sees | open a card, "ডিফল্ট করি" (it moves to the top), or move a card to the top |
| change the order | "ওপরে" / "নিচে": whichever card ends up first is the default |
| change or clear the word | the "লেখা" field: "রাখি" to save, "মুছি" to clear, "মূল লেখা" for the original. A changed word retires the stock recording, so record the new one. |
| change or clear the meaning | the "অর্থ" field (a note for grown-ups; not shown to the child) |
| replace or delete the picture | "ছবি তুলি" / "ছবি বাছি" to replace, "ছবি মুছি" to delete; "স্টক ছবি ফিরিয়ে আনি" undoes a deleted stock picture |
| record voices | "শব্দের কণ্ঠ" and "বানানের কণ্ঠ" |
| add a card | "নতুন কার্ড": text, meaning and picture are all optional (but give at least text or a picture); "এটিকে ডিফল্ট করি" puts it at the top, as the default, at once |
| delete a card | "কার্ড মুছি" |

**Deleting a card:**
- **The default can't be deleted,** and therefore neither can a letter's only card. Move another card to the top first.
- **Deleted stock cards** appear under "মুছে ফেলা স্টক কার্ড" and can be brought back.
- **A deleted card of your own** is gone, with its picture and recordings.

**Games:** Settings → খেলা → "খেলায় অন্য কার্ডগুলোও" lets the picture–word game use every card, not only the defaults. Cards without text are never asked.

**Spelling:** a card with no spelling recording is spelled from the letter voices and the vowel-sign names. Recording the letters in your own voice therefore also changes the spelling voice.

Number cards take their own word (for example কুড়ি for ২০), photo and recording. A changed number word stops the stock clip, which says the old word.

## Spelling parts and connectors

"বানান" is spoken as letter names plus the names of the other parts of Bangla writing, which are listed in `data/spelling.json`:
- কার;
- হসন্ত;
- ফলা (য, র, ব, ম, ল, ন, ণ);
- রেফ;
- two connectors;
- punctuation.

The rules:
- **কার** follow the letter directly: "ক, আ-কার".
- **ফলা, রেফ and a visible হসন্ত** take "-য়ে": "ক-য়ে ল-ফলা", "ম-য়ে রেফ", "ক-য়ে হসন্ত". A রেফ is said after the letter it sits on.
- **A যুক্তবর্ণ** lists its letters and then "যুক্ত": "ন, ত, যুক্ত". A হসন্ত inside it is never said.
- **Without connectors** (switch in Settings → কণ্ঠ → বানানের চিহ্ন): "ক, ল-ফলা, আ-কার, দন্ত্য ন, ত".

Every part, including the connectors, can be recorded in the family's voice. A word's own spelling recording always wins. Otherwise:
- **Parts you have recorded:** if you recorded any letter or part the word uses, the spelling is built from parts.
- **Connectors needed:** it is also built from parts when connectors are on and the word needs them, because the ready-made spelling clip has no connectors.
- **Otherwise:** the ready-made clip plays.

## The main screen and a letter's cards

The main screen shows each letter's default card. A small button on the card ("আরেকটি শব্দ", with dots) lets the child see the letter's other cards. Settings → স্লেট can switch it off.

## Menu sections for older children

After খেলা, the menu has four sections:
- **কার**;
- **ফলা**, with রেফ and হসন্ত;
- **যুক্তবর্ণ**, a list of 57 common conjuncts in `data/spelling.json`, `conjuncts`;
- **বিরামচিহ্ন**.

A tap plays the sound and the menu stays open. Under each কার, ফলা, রেফ and যুক্তবর্ণ a small example word is written (নদী, ব্যাঙ, সূর্য, ডাক্তার), with the part that shows the sign tinted. It is not played: it is for a grown-up to read aloud. The examples are the `example` fields in `data/spelling.json` and its `conjuncts` list. The signs are drawn as SVG glyphs taken from the app's font (`data/sign-glyphs.json`; regenerate with `python3 scripts/make_sign_glyphs.py` if the font changes), so no dotted circle appears. Each কার, ফলা, রেফ, হসন্ত and punctuation tile plays the family's recording if there is one (Settings → কণ্ঠ → বানানের চিহ্ন), otherwise the stock clip. A যুক্তবর্ণ spells itself from its letters, with "যুক্ত" at the end when connectors are on.

## Adding a card

- **The word must contain the card's letter in full form:** a letter of its own or part of a যুক্তবর্ণ, not only a কার, ফলা or রেফ. For example, প্রজাপতি cannot be a card for র, because its র is only a র-ফলা. This prevents mistakes and misuse.
- **The picture is optional:** without one, the app's picture shows: your own app picture once you have set one in সাজাই, otherwise the built-in one.
- **The word's voice can be recorded right in the form.** Otherwise the new card opens with its voice row highlighted, with a link to the voice studio.

## The app's name

Tapping the logo or the name (on the main screen, in the menu or in a game) returns to the main screen, with the card unchanged, and says the app's name. Settings → সাজাই → "নাম বলার কণ্ঠ" records your own. Without a recording:
- if the name is still "আমার বর্ণমালা", the stock clip plays;
- if you changed the name, the device's Bangla voice reads it.

## Game sentences

Settings → কণ্ঠ lists every word and sentence the games say and show:

| Words | Where they appear |
|---|---|
| start of a listening game | spoken, and written under the question |
| start of the picture game | spoken, and written under the picture |
| after "আবার শুনি" | spoken, and written under the question |
| the 15 right-answer words | one at random after each right answer (the tile turns green), written under the question |
| the 15 wrong-answer phrases | one at random after each wrong answer (the tile turns pink), written under the question |
| the 10 end-of-game sentences | one at random at the end of a game, spoken and written under the big picture |

The texts that ship with the app are placeholders, meant to be replaced (in `data/ui.json` for everyone, or here for one family). Until the right and wrong words have recordings, a right answer plays a short chime and a wrong one a soft tone: they never use the device's robotic voice.

For each sentence:
- **Words:** type new words, then "লেখা রাখি". Bangla, up to 80 characters, with ordinary punctuation. "মূল লেখা" brings the original back.
- **Voice:** play, record, upload, or go back to stock.

**Changing the words retires the stock recording**, because it would say the old sentence. Until you record the new words, the device's Bangla voice reads them, if the device has one. The card is marked "নতুন লেখার রেকর্ডিং নেই". The voice studio no longer records sentences; record them here. It always showed the current words.

The wording is stored on the device, travels in backups (`uiText` in `customization.json`), and is checked on restore like everything else.

## Recording

“রেকর্ড” asks for the microphone (first time only), shows a level meter and a countdown, and stops by itself after 4 seconds (8 for spelling). You can also stop it or cancel it. The clip is trimmed at the quiet ends, evened out and stored as 16 kHz mono WAV. Recording needs HTTPS or `localhost`.

## Backup file

```text
amar-borno-mala-backup-YYYY-MM-DD.zip
├── customization.json      what changed, with references into media/
├── manifest.json           the same, for older builds
├── README.txt
└── media/
    ├── app-main-image.webp
    ├── c25-letter.wav
    ├── c25-1-photo.webp        own photo for a stock word
    ├── c25-u1-word.wav         own word c25-u1: recording
    ├── c25-u1-spelling.wav
    ├── n020-number.wav
    ├── r01-03-photo.webp       own picture for a verse of a rhyme (ছড়া)
    ├── r01-03-verse.wav        own reading of that verse
    ├── u01-02-verse.wav        card 2 of the family's own rhyme u01: its voice
    ├── u01-02-photo.webp       … and its picture, if it has one
    └── clip-well-done.wav      prompt or sign-name recording
```

Format 7 stores:
- the name and sizes, and the main picture;
- all settings and tallies;
- the wording of the game sentences, and their recordings (praise lines included);
- per letter: the letter voice, the default card, the order, deleted stock cards, your own cards, and every card's text, meaning, picture and recordings;
- per verse of a rhyme: its own picture and its own recording (never its text, which is fixed); an older app restoring the file skips them;
- the family's own rhymes (8.12): each as an entry of `cards` with its id (`u01`), name, writer, when it was made, and its cards (lines, recording, picture); the rhymes' order is among the settings. An app older than 8.12 skips these rhymes as unknown cards, so the format stays 7;
- the voice for the app's name.

## Restoring

“ব্যাকআপ থেকে ফিরিয়ে আনি” asks how:

- **সব বদলে দিই** replaces everything personal on this device with the backup.
- **মিশিয়ে নিই** takes cards from the backup unless this device's copy is newer, and keeps this device's settings. A letter keeps the family's own cards of both: the newer version of the letter stays as it is, and the other's own cards are added to it (under the next free id when theirs is taken; a card with the same word is not doubled). A card deleted on one device can come back this way, from a backup that still has it. A rhyme of the family's own that is a different rhyme from the one with the same id on this device (made on another device) is added under a new id, so both are kept.

Accepted: `amar-borno-mala-backup` formats 1 to 7 and `okkh-backup`. A backup unzipped and zipped again by a computer still restores. Anything invalid is skipped and counted; see [security-and-privacy.md](security-and-privacy.md).

## About page

`about.html` explains the app for other families. Its words are in the `about` section of `text/texts.json`: write your own “কেন বানানো” in `why_text_…` and “যিনি বানিয়েছেন” in `author_text`. All the app's other words are in that file too (see `text/README.md`).
