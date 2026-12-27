# অআকখ: a first Bangla alphabet app

Project report and plan, v0.1. Draft for review, 25 September 2026.
Mockups: five boards in `mockups/`, described in section 12.

## 1. The idea

A small, private web app that teaches a young child the Bangla alphabet and the numbers up to ১০০.

The screen has two halves. On top sits a slate that shows one card at a time: the letter, a picture, and a word that uses the letter, in that order. Below it sits a keyboard of wooden blocks carrying the same letters. Tapping the slate or any block says the letter, pauses, and says the word. Four buttons at the bottom of the keyboard start short tests: numbers, numbers and letters together, letters, and spelling.

Every card ships with a stock picture and a stock voice. A parent can replace any of them with a family photo or their own recorded voice, and can even change the word. That is the reason the app is fully client-side: static files, no server, no accounts, and no network calls once it has loaded. Personal photos and recordings never leave the device.

## 2. Scope

| In v1 | Later (Part 6) | Not planned |
|---|---|---|
| 11 vowels and 39 consonants, one card each | Vowel signs (কার) as their own module | Accounts, cloud sync, analytics |
| Numbers in two parts: ১ to ৩০, then ৩০ to ১০০ | Tracing letters with a finger (হাতেখড়ি) | Ads or purchases |
| Letter, then word, on every tap | A short rhyme (ছড়া) per letter | Conjuncts (যুক্তবর্ণ) as lessons |
| The four tests | Child profiles and a progress view | Anything that needs the internet to run |
| Parents' corner: own photo, voice and word per card | Printable flashcards | |
| Works offline, installable, one-file backup | | |

## 3. Who it is for, and how it should feel

The child is roughly three to six: a pre-reader or an early reader who taps with a whole finger and listens more than reads. The parent is the curator who sets it up, records the voice, and hands over the tablet.

| Principle | What it means in the app |
|---|---|
| Audio first | Every card, block and test question speaks. No screen needs reading to use. |
| One thing at a time | The slate shows a single card. No menus, no text blocks in child mode. |
| Big and forgiving | Child targets are at least 56 px. A new tap stops the sound that is playing, so rapid tapping never piles up noise. |
| No failure states | No timers, no red crosses, no scores. A wrong answer wobbles and waits. |
| Matches the real chart | Keyboard rows follow the বর্গ rows of the printed alphabet chart, so the screen agrees with the wall chart and the school book. |
| Private by design | Media stays on the device. After the first load the app works in airplane mode. |

## 4. Content

### 4.1 The alphabet: 11 + 39

The app follows the set taught in Bangladeshi primary books. The 11 vowels (স্বরবর্ণ) are অ আ ই ঈ উ ঊ ঋ এ ঐ ও ঔ. The 39 consonants (ব্যঞ্জনবর্ণ) keep the chart order: the five বর্গ rows (ক to ঙ, চ to ঞ, ট to ণ, ত to ন, প to ম), then য র ল শ ষ স হ, then ড় ঢ় য় ৎ ং ঃ ঁ. Some primers, older and West Bengal ones especially, also print ক্ষ at the end; it can be an optional extra card.

### 4.2 Letter names matter

In modern Bangla several letters sound the same, so children tell them apart by their traditional names. The letter clip should use the name for these letters and the plain sound for all the others.

| Letters | What the child hears |
|---|---|
| অ আ | স্বরে অ, স্বরে আ |
| ই ঈ | হ্রস্ব ই, দীর্ঘ ঈ |
| উ ঊ | হ্রস্ব উ, দীর্ঘ ঊ |
| জ য | বর্গীয় জ, অন্তঃস্থ য |
| ন ণ | দন্ত্য ন, মূর্ধন্য ণ |
| শ ষ স | তালব্য শ, মূর্ধন্য ষ, দন্ত্য স |
| ড় ঢ় য় | ড-য়ে শূন্য ড়, ঢ-য়ে শূন্য ঢ়, অন্তঃস্থ অ |
| ৎ ং ঃ ঁ | খণ্ড ত, অনুস্বার, বিসর্গ, চন্দ্রবিন্দু |
| ঙ ঞ | উঙ, ইঞ (these two vary most between regions and families) |

Families say these names differently, which is one more reason every letter clip can be re-recorded by the parent.

### 4.3 Choosing the words

The rules for the default words: nouns first; things a small child has seen or can picture; one clear picture each; standard spelling; the letter easy to spot inside the word (not buried in a conjunct) wherever possible; no word used twice. Words that differ between households, such as জল and পানি, are avoided as defaults.

Ten letters never begin a word: ঙ ঞ ণ ড় ঢ় য় ৎ and the three signs ং ঃ ঁ. Their card uses a word where the letter lives (হরিণ, ব্যাঙ, ময়ূর, চাঁদ) and the slate lights the letter up inside the word. The same highlight runs on every card, so the child always sees which part of the word the letter is.

The full list, with meanings, picture ideas and alternatives, is in Appendix A. Six words are flagged for your call:

| Word | Why it is flagged | Option |
|---|---|---|
| ঊষা (dawn) | Abstract for a small child | No better everyday ঊ noun; keep with a sunrise picture |
| ঋষি (sage) | Religious flavour for some families | ঋতু (season) |
| ঐরাবত (the great elephant of legend) | No everyday noun starts with ঐ | ঐ with a pointing picture |
| ওল (elephant-foot yam) | Few children know it | ওড়না (scarf) |
| ইঞ্জিন (engine) | ঞ hides inside the conjunct ঞ্জ | মিঞা, which shows ঞ alone but is an older spelling |
| দুঃখ (sadness) | A sad picture on a learning card | উঃ! (ouch), an interjection |

A parent can change any word inside the app, so these are defaults rather than permanent decisions.

### 4.4 Numbers, in two parts

Every Bangla number from ১ to ১০০ has its own irregular name: ৪৭ is সাতচল্লিশ and ৯৯ is নিরানব্বই. Unlike English, the names cannot be built from parts, so every number needs its own card and its own clip. The two parts follow your brief: Part 1 is ১ to ৩০ (30 cards) and Part 2 is ৩০ to ১০০ (71 cards, with ৩০ repeated as the bridge between the parts).

A number card works like a letter card: the Bangla numeral on top, the amount drawn in chalk, the number word below. Up to ৩০ the drawing is a set of ten-frames (two rows of five dots, one full frame per ten). From ৩০ on it switches to rods of ten plus loose ones, the way children count sticks in bundles. Both are generated in code, so the numbers need no image files at all; a parent can still swap in a photo, such as five real mangoes for ৫.

Spellings follow Bangladeshi school books (Appendix B). Some families say কুড়ি for ২০ or তিরিশ for ৩০, and the number word and its clip are editable like everything else. For children who also meet English digits, a setting can show 14 under ১৪ (off by default).

## 5. The app, screen by screen

### 5.1 Map

```mermaid
flowchart TD
  L["Learn tabs: অ আ / ক খ / ১-৩০ / ৩০-১০০"] --> S["Slate: letter, picture, word"]
  L --> K["Wooden-block keyboard"]
  K --> T["Four test buttons"]
  T --> T1["সংখ্যা: numbers"]
  T --> T2["মিশ্র: numbers and letters"]
  T --> T3["বর্ণ: letters"]
  T --> T4["বানান: spelling"]
  L -. "hold the gear for 3 s" .-> P["Parents' corner"]
  P --> P1["Edit a card: word, photo, two sounds"]
  P --> P2["Test settings"]
  P --> P3["Backup and restore"]
```

### 5.2 The learn screen

Four tabs sit at the top: অ আ (vowels), ক খ (consonants), ১-৩০ and ৩০-১০০. They are labelled with sample characters and colours, so a child who cannot read yet can still find them. A faint gear on the right leads to the parents' corner.

The slate fills the middle. It is the only dark surface on the screen, so the eye always lands on the letter. Below it, the keyboard of wooden blocks shows the letters of the current tab. Tapping a block moves the slate to that card and plays it; tapping the slate replays it.

| Moment | What happens |
|---|---|
| Tap on a block or the slate | The block presses down, the slate shows that card, and any sound still playing stops |
| Start | The letter clip plays, for example মূর্ধন্য ণ |
| Clip end plus 250 ms | The word clip plays (হরিণ) and the letter glows inside the word |
| Swipe, or the ‹ › arrows | Next or previous card, which plays automatically |

On a tablet in landscape, the slate moves to the left and the whole chart fits on the right (board 05).

### 5.3 Keyboards

| Tab | Layout | Why |
|---|---|---|
| অ আ | 11 blocks, four per row | All visible, and large |
| ক খ | Five per row: the five বর্গ rows, then য র ল শ ষ স হ, then ড় ঢ় য় ৎ ং ঃ ঁ, with one colour per group | Mirrors the printed chart; colour helps the child find a row. On phones the last rows scroll |
| ১-৩০ | Five per row, with a small gap after every ten | Fits one phone screen, and the tens are visible |
| ৩০-১০০ | Tens chips (৩০ to ৯০), then ten big blocks for the chosen ten; ১০০ joins the ৯০s | 71 keys do not fit a phone, and choosing the tens first quietly teaches place value |

Every keyboard ends with the same row of four test buttons. They are drawn as tiny slates, because every test happens on the slate.

### 5.4 The four tests

| Button | Question | How the child answers | Draws from |
|---|---|---|---|
| সংখ্যা (numbers) | A number is spoken; its drawing can appear as a hint | Tap one of four number tiles | The number part visited last (default ১-৩০) |
| মিশ্র (numbers and letters) | A letter or a number is spoken | Four tiles mixing letters and numerals | Everything seen so far |
| বর্ণ (letters) | A letter name is spoken; the card's picture appears after a miss | Tap one of four letter tiles | The letter tab visited last (default vowels) |
| বানান (spelling) | The picture shows and the word is spoken | Fill the boxes in order from shuffled tiles (the word's letters plus two extras) | Spell-ready words (Appendix A and C) |

A round is ten questions, or five words for spelling, with no timer. The mixed test also trains telling letters and numerals apart, which young children often confuse. For older children a setting swaps the four tiles for the full keyboard.

### 5.5 Spelling, in more detail

A word is split into boxes, one per letter the child has to find. In v1 the test only uses words made entirely of full letters, so every box is exactly one block on the keyboard. Twelve of the fifty card words qualify (আম, অজগর, ঈগল, উট, ওল, ঔষধ, ঝড়, দই, বই, যমজ, উৎসব, রং), and Appendix C adds a small bank of extra words.

Later, words with vowel signs join. Each box then holds one written block of the word (an অক্ষর), shown in faint chalk with its vowel sign already drawn; the child supplies the letter and the box turns solid. For কলা the boxes are ক and লা, and the child finds ক and ল. Words with conjuncts, such as ব্যাঙ and ইঞ্জিন, either stay out or show the conjunct box already filled.

One rendering fact shapes this design. Browsers colour a whole cluster, not part of one: in our Chromium test, colouring only the ঁ inside চাঁদ had no effect, and greying only the া of লা did nothing either. So highlights and helper boxes always work on whole blocks.

### 5.6 Feedback and rewards

A right answer gets a soft chime, the tile pops, and the item's own sound plays again. A wrong one gets a gentle wobble and a quiet sound; the tile stays, and after two misses the right tile glows. Used tiles in spelling leave an empty socket, so the child sees progress without counting. Each round ends with সাবাশ! and stars, never a score. The parent can see a simple tally in the parents' corner.

### 5.7 Parents' corner

It opens after holding the gear for three seconds. For each card the parent can change the word, take or choose a photo, record or upload the letter clip and the word clip, and reset any of these to the stock version. Badges on each card show what is personal: a camera for an own photo, a microphone for an own voice.

Recording is tap to start, with a short countdown, and it stops by itself after four seconds. Leading and trailing silence is trimmed and loudness is evened out, so the letter and the word play at the same level with no dead air between them. Photos are cropped square, resized to about 768 px and re-saved on the device, which also strips the location data a phone photo carries.

Settings cover tiles or full keyboard in tests, round length, English digits on number cards, and which letters appear. Backup is one file out and one file in.

## 6. Privacy by architecture

Private here means that the parent's content never leaves the device. It does not mean the code must be hidden: the app can live on any static host, even a public one, while the photos and recordings live only in that browser on that device.

| What | Where it lives | Does it leave the device? |
|---|---|---|
| App code, stock pictures, stock voice, font | Static files, cached for offline use | No: downloaded once |
| Parent's photos, recordings and edited words | Browser storage (IndexedDB) on this device | Only inside a backup file the parent exports |
| Settings and test tallies | Browser storage | Same as above |

The rules that keep it that way: no analytics; no third-party requests at runtime (fonts, pictures and code are bundled, never loaded from a CDN); no links out of child mode; the microphone is on only while recording.

Keeping the data safe matters just as much, because browsers can clear site storage. The app asks for persistent storage on the first save. Safari 17 and later exempt an origin from eviction when its storage is persistent; Chromium browsers grant or refuse without asking; Firefox shows a prompt. Safari also deletes a website's script-writable storage after seven days of Safari use without a visit, while a web app added to the Home Screen keeps its own clock that resets whenever it is used. So on iPhone and iPad the parent installs the app to the Home Screen, and the app suggests a fresh backup after a batch of changes.

## 7. Technical design

### 7.1 Stack

Plain HTML, CSS and JavaScript modules: no framework and no build step. The only vendored library is a small zip writer for backups (fflate, MIT). The app runs from any static host. The microphone and the service worker both need a secure origin (https, or localhost during development), so opening the file by double-clicking it is not enough.

### 7.2 Files

```text
okkh/
├── index.html
├── manifest.webmanifest
├── sw.js                  offline cache
├── css/app.css
├── js/
│   ├── main.js            boot, tabs, modes
│   ├── content.js         stock JSON plus parent overrides make the cards
│   ├── store.js           IndexedDB, persistent storage, backup and restore
│   ├── audio.js           letter, pause, word; a new tap cancels
│   ├── bn.js              Bangla tokenizer, blocks, highlight
│   ├── slate.js           card rendering and number drawings (SVG)
│   ├── keyboard.js        blocks, tabs, test row
│   ├── quiz.js            the four tests
│   ├── parents.js         gate, card editor, settings
│   └── media.js           camera and upload, crop, recorder, trim
├── data/letters.json
├── data/numbers.json
├── assets/img/            stock pictures (SVG)
├── assets/audio/          letters/, words/, numbers/, ui/
├── assets/fonts/          one Bangla family (woff2)
└── vendor/fflate.min.js
```

### 7.3 Data model

Stock content is plain JSON. One letter card:

```json
{
  "id": "c15",
  "set": "consonant",
  "group": "ট-বর্গ",
  "letter": "ণ",
  "name": "মূর্ধন্য ণ",
  "word": "হরিণ",
  "meaning": "deer",
  "image": "assets/img/c15.svg",
  "audio": { "letter": "assets/audio/letters/c15.m4a", "word": "assets/audio/words/c15.m4a" }
}
```

A parent's changes are stored separately, one record per card, holding only the fields that changed:

```js
// IndexedDB store "cards"
{ id: "c25", word: "মা", image: Blob, wordAudio: Blob, updated: 1790000000000 }
```

At load the app lays each override over its stock card, and reset simply deletes a field. Number cards use the same shape (id, numeral, word, audio, part), with the drawing generated.

### 7.4 Audio

Playback uses the Web Audio API with decoded buffers cached per card, which gives exact timing for letter, pause, word and a fast start. The audio context is unlocked on the first tap, as iOS requires, and a new tap stops the current sequence. Stock clips are AAC in `.m4a`, which plays everywhere.

Each browser records in its own format (Opus in WebM or Ogg, or AAC in MP4), and a recording made on an Android phone may not play on an iPhone after a restore. So recordings and uploaded files are decoded once at save, trimmed, evened out and stored as small mono WAV at 16 kHz, about 32 KB per second. That plays in every browser and survives moving a backup between devices.

### 7.5 Bangla text handling

All text is stored in Unicode NFC. ড় ঢ় য় are composition exclusions, so under NFC they stay as a base letter plus nukta (ড + ়), and the tokenizer treats that pair as a single letter. The keyboard emits exactly the same sequences, so comparisons in the spelling test are exact.

A small tokenizer splits a word into letters and attached marks (vowel signs, hasanta, nukta), groups them into written blocks for highlighting and spelling, and classifies each word as plain (full letters only), signs (vowel signs, no conjuncts) or conjunct. It deliberately does not rely on `Intl.Segmenter`, whose handling of Bangla conjuncts depends on the Unicode version inside each browser.

Standalone ং ঃ ঁ are marks that normally sit on a letter, so browsers draw a dotted circle under them when they stand alone. The keys and the slate draw them bare, the way the printed chart does. Two ways to do that: small SVG glyphs for those three, or a font subset that drops the dotted-circle glyph (verified here in Chromium, whose HarfBuzz shaper only inserts the circle if the font has one; Safari shapes text differently and needs its own check). The page declares `lang="bn"` and bundles its font, so shaping looks the same on every device.

### 7.6 Offline, install and backup

The service worker caches the app shell and all stock assets on first load, and a version number in `sw.js` controls updates. The web manifest makes the app installable, full screen, with its own icon. A backup is a single `.zip` containing a `manifest.json` and the media files; restoring can merge or replace.

### 7.7 Testing

| Device | Browser | What to check |
|---|---|---|
| iPhone and iPad, iOS 17 or later | Safari, and the Home Screen app | Audio unlock, recording, storage persistence, Bangla shaping, offline |
| Android phone or tablet | Chrome | The same, plus camera capture |
| Laptop | Chrome, Firefox, Safari | Layout, keyboard focus, backup and restore |

Automated checks cover the tokenizer on every card word, the number drawings (the dot count equals the number), and merging stock cards with overrides.

## 8. Stock assets

### 8.1 Pictures

For v1, open-licensed emoji art bundled as SVG files: Microsoft's Fluent Emoji Flat set is MIT licensed and has about 3,000 icons. Nearly every card word has a match (🥭 আম, 🦌 হরিণ, 🪘 ঢোল, 🌾 ধান, ⛵ নৌকা, 🌙 চাঁদ). A few need custom art: একতারা, ওল, and a two-baby picture for যমজ. The mockups use emoji as stand-ins.

Later, one custom illustration set drawn by one hand, in the spirit of the classic Bengali picture books: flat shapes, warm paper colours, a little texture, so every card looks like a page of the same book.

### 8.2 Voice

| Set | Clips |
|---|---|
| Letter names | 50 |
| Card words | 50 |
| Numbers ১ to ১০০ | 100 |
| Prompts and praise (শোনো, আবার শোনো, সাবাশ!, দারুণ!, আবার চেষ্টা করো, ছবির নাম বানাও and a few more) | about 15 |
| Sound effects (chime, soft miss, pop) | 3 |
| Total | about 218 |

At around a second each, the whole set stays under 2 MB.

The recommended path is to build the recorder (Part 3) early and use it to record the stock set in one calm session: same room, same distance from the phone, same voice. Then export and drop the files into `assets/audio`. A warm, familiar voice suits a small child better than any synthetic one. If a placeholder set is needed sooner, an open Bangla text-to-speech model such as AI4Bharat's Indic Parler-TTS (listed as Apache 2.0; confirm on the model card) can generate it once, offline, at build time.

### 8.3 Font

The letters on the slate and blocks should match the shapes in the child's school book, so the display face should be plain and textbook-like; candidates are Noto Serif Bengali, Tiro Bangla and Hind Siliguri, all under the SIL Open Font License. The interface can use a rounder face such as Baloo Da 2. Both are bundled as woff2 files. The mockups use FreeSerif as a stand-in.

## 9. The build, in parts

| Part | Goal | Includes | Done when | Size |
|---|---|---|---|---|
| 0. Content and look | Freeze what the app says and shows | Approve Appendix A and B, letter names, font, picture set, recording script | One sample card approved on a real phone | Small |
| 1. Learn the letters | The core loop works | Shell, tabs, slate, blocks, letter then word, highlight, swipe, stock pictures, placeholder audio | All 50 cards play correctly on a phone and a tablet | Medium |
| 2. Numbers | Both number parts | ১-৩০ and ৩০-১০০ cards, generated drawings, both number keyboards | Every number is two taps away; drawings pass their tests | Small |
| 3. Parents' corner and storage | Personal content, kept safe | Gate, card editor, photo, recorder, upload, trim, IndexedDB overrides, reset, backup and restore, persistent storage | A parent personalises a card, exports, wipes, restores and gets it all back. The stock voice is recorded with it | Large |
| 4. Tests | The four buttons | Question engine, tiles, spelling boxes for plain words, feedback, stars, settings | A child finishes a round of each test with no dead ends | Medium |
| 5. Offline and polish | Ready for daily use | Service worker, manifest, final voice and pictures, performance, accessibility, device testing | Works in airplane mode after the first load, on iPhone (Home Screen) and Android | Medium |
| 6. Later | Grow with the child | Vowel-sign module and spelling helpers, tracing, rhymes, profiles, progress view, printable cards | Chosen once v1 is in daily use | Open |

Parts 1 and 2 are independent. Part 3 deliberately comes before the tests, because it is also the tool that records the stock voice.

## 10. Risks

| Risk | Mitigation |
|---|---|
| iOS clears the site's storage and the family's media is lost | Home Screen install, persistent storage request, backup nudge after edits |
| Sound does not start on iPhone | Unlock audio on the first tap; Web Audio buffers |
| A recording from one browser will not play in another | Store trimmed WAV, never the raw recording |
| Microphone blocked | Serve over https (or localhost); a clear message in the parents' corner |
| Bangla renders differently across devices | Bundled font, whole-block highlights, a test over every card word |
| Standalone signs show a dotted circle | SVG glyphs or a font subset without the circle |
| Rapid tapping makes noise | A new tap cancels the current sequence, plus a 150 ms debounce |
| Photos fill the storage | Resize to about 768 px before saving; show usage |
| The child wanders into settings | Three-second hold on the gear; no links out of child mode |
| A default word does not suit the family | Every word is editable, and the defaults avoid household-specific words |

## 11. Decisions for you

| # | Question | My default |
|---|---|---|
| 1 | Alphabet set | 11 + 39 as in Bangladeshi school books; ক্ষ as an optional card, off |
| 2 | Letter clip: traditional name or plain sound | Names for the sound-alike letters (table 4.2), plain sound for the rest |
| 3 | Range of part 2 | ৩০ to ১০০, with ৩০ repeated as the bridge |
| 4 | English digits under the numbers | Off, available as a setting |
| 5 | The six flagged words (4.3) | Keep as defaults; all editable |
| 6 | Stock voice | Recorded by you with the app's own recorder; TTS only as a placeholder |
| 7 | Stock pictures | Fluent Emoji Flat now, a custom set later |
| 8 | Main device | Phone portrait and tablet landscape, both first-class |
| 9 | Test difficulty | Four tiles, ten questions, no timer |
| 10 | Standalone ং ঃ ঁ | Drawn bare, as on the printed chart |
| 11 | Name | অআকখ as the working title; alternatives হাতেখড়ি and বর্ণমালা |

## 12. Mockups

The visual idea is a slate and wooden blocks. The slate is the stage and the only dark surface, so the letter always wins the eye. The blocks look physical and pressable, and their letters take the colour of their বর্গ row, as on printed charts. The four test buttons are tiny slates. The boards themselves are laid out in the Pocket Field Note style; the app has its own look. Pictures are emoji stand-ins and the font is a stand-in.

Board 01, learning the letters on a phone: vowels with আম, consonants with হরিণ and the chart keyboard.

![Learn the letters](mockups/01-learn-letters.png)

Board 02, the two number parts: ১৪ with ten-frames, ৪৭ with rods of ten and the tens chips.

![Learn the numbers](mockups/02-learn-numbers.png)

Board 03, the tests: the mixed test, spelling অজগর, and the end of a round.

![Tests](mockups/03-tests.png)

Board 04, the parents' corner: the card list with badges, and editing ম into মা with a family photo and a recording in progress.

![Parents' corner](mockups/04-parents-corner.png)

Board 05, a tablet in landscape: the slate on the left and the full chart on the right, including the three signs drawn without dotted circles.

![Tablet](mockups/05-tablet.png)

## Appendix A: Letters and words

"Spelling" says when the word can join the spelling test: v1 (full letters only), later (needs the vowel-sign helpers), or conjunct.

### Vowels (স্বরবর্ণ)

| Letter | Said as | Word | Meaning | Picture | Spelling | Alternative |
|---|---|---|---|---|---|---|
| অ | স্বরে অ | অজগর | python | 🐍 | v1 | |
| আ | স্বরে আ | আম | mango | 🥭 | v1 | |
| ই | হ্রস্ব ই | ইঁদুর | mouse | 🐭 | later | ইট (brick) |
| ঈ | দীর্ঘ ঈ | ঈগল | eagle | 🦅 | v1 | |
| উ | হ্রস্ব উ | উট | camel | 🐪 | v1 | |
| ঊ | দীর্ঘ ঊ | ঊষা | dawn | 🌅 | later | |
| ঋ | ঋ | ঋষি | sage | 🧘 | later | ঋতু (season) |
| এ | এ | একতারা | one-string lute | custom (🪕 stand-in) | later | এক (one) |
| ঐ | ঐ | ঐরাবত | great elephant of legend | 🐘 | later | ঐ ("that one", pointing) |
| ও | ও | ওল | elephant-foot yam | custom (🍠 stand-in) | v1 | ওড়না (scarf) |
| ঔ | ঔ | ঔষধ | medicine | 💊 | v1 | |

### Consonants (ব্যঞ্জনবর্ণ)

| Letter | Said as | Word | Meaning | Picture | Spelling | Alternative |
|---|---|---|---|---|---|---|
| ক | ক | কলা | banana | 🍌 | later | কলম (pen, v1) |
| খ | খ | খরগোশ | rabbit | 🐇 | later | খই (puffed rice, v1) |
| গ | গ | গরু | cow | 🐄 | later | গাছ (tree) |
| ঘ | ঘ | ঘড়ি | clock | ⏰ | later | ঘর (house, v1) |
| ঙ | উঙ | ব্যাঙ | frog | 🐸 | conjunct | আঙুল (finger) |
| চ | চ | চশমা | glasses | 👓 | later | চক (chalk, v1) |
| ছ | ছ | ছাতা | umbrella | ☂️ | later | ছাগল (goat) |
| জ | বর্গীয় জ | জাহাজ | ship | 🚢 | later | জবা (hibiscus) |
| ঝ | ঝ | ঝড় | storm | ⛈️ | v1 | ঝুড়ি (basket) |
| ঞ | ইঞ | ইঞ্জিন | engine | 🚂 | conjunct | মিঞা (older spelling) |
| ট | ট | টমেটো | tomato | 🍅 | later | টব (flower pot, v1) |
| ঠ | ঠ | ঠোঁট | lips | 👄 | later | ঠেলাগাড়ি (handcart) |
| ড | ড | ডিম | egg | 🥚 | later | ডাব (green coconut) |
| ঢ | ঢ | ঢোল | drum | 🪘 | later | ঢেউ (wave) |
| ণ | মূর্ধন্য ণ | হরিণ | deer | 🦌 | later | বাণ (arrow) |
| ত | ত | তরমুজ | watermelon | 🍉 | later | তারা (star) |
| থ | থ | থালা | plate | 🍽️ | later | থলে (bag) |
| দ | দ | দই | yogurt | 🥣 | v1 | দরজা (door) |
| ধ | ধ | ধান | paddy | 🌾 | later | ধনুক (bow) |
| ন | দন্ত্য ন | নৌকা | boat | ⛵ | later | নদী (river) |
| প | প | পাখি | bird | 🐦 | later | পাতা (leaf) |
| ফ | ফ | ফুল | flower | 🌸 | later | ফল (fruit, v1) |
| ব | ব | বই | book | 📖 | v1 | বাঘ (tiger) |
| ভ | ভ | ভালুক | bear | 🐻 | later | ভাত (rice) |
| ম | ম | মাছ | fish | 🐟 | later | মা (mother, with a family photo) |
| য | অন্তঃস্থ য | যমজ | twins | custom (👶👶) | v1 | যব (barley) |
| র | র | রাজা | king | 🤴 | later | রকেট (rocket) |
| ল | ল | লেবু | lemon | 🍋 | later | লাটিম (spinning top) |
| শ | তালব্য শ | শিয়াল | jackal | 🦊 | later | শাপলা (water lily) |
| ষ | মূর্ধন্য ষ | ষাঁড় | bull | 🐂 | later | ষোলো (sixteen) |
| স | দন্ত্য স | সিংহ | lion | 🦁 | later | সাপ (snake) |
| হ | হ | হাঁস | duck | 🦆 | later | হাতি (elephant) |
| ড় | ড-য়ে শূন্য ড় | ঘোড়া | horse | 🐎 | later | পাহাড় (hill) |
| ঢ় | ঢ-য়ে শূন্য ঢ় | আষাঢ় | first month of the rains | 🌧️ | later | গাঢ় (deep, an adjective) |
| য় | অন্তঃস্থ অ | ময়ূর | peacock | 🦚 | later | টিয়া (parrot) |
| ৎ | খণ্ড ত | উৎসব | festival | 🎈 | v1 | শরৎ (autumn, v1) |
| ং | অনুস্বার | রং | colour | 🎨 | v1 | সিংহ (lion) |
| ঃ | বিসর্গ | দুঃখ | sadness | 😢 | later | উঃ! (ouch, v1) |
| ঁ | চন্দ্রবিন্দু | চাঁদ | moon | 🌙 | later | হাঁস (duck) |

## Appendix B: Numbers ১ to ১০০

Rows follow the number keyboards: five per row, and in part 2, two rows per ten.

{{NUMBERS}}

## Appendix C: Extra spell-ready words

All of these use full letters only, so they work in the v1 spelling test. Each needs a picture and a clip; the ones marked custom have no emoji match.

| Word | Meaning | Picture |
|---|---|---|
| বল | ball | ⚽ |
| কলম | pen | 🖊️ |
| ঘর | house | 🏠 |
| মই | ladder | 🪜 |
| ফল | fruit | 🍎 |
| বরফ | ice | 🧊 |
| টব | flower pot | 🪴 |
| মগ | mug | ☕ |
| শহর | city | 🏙️ |
| মটর | peas | 🫛 |
| বক | heron | custom |
| খই | puffed rice | custom |
| কদম | kadam flower | custom |
| চক | chalk | custom |
| এক, ছয়, আট, নয়, দশ | one, six, eight, nine, ten | number drawings |

## Appendix D: References

WebKit, "Updates to Storage Policy" (2023): https://webkit.org/blog/14403/updates-to-storage-policy/

WebKit, "WebKit Features in Safari 17.0", on persistent storage and eviction: https://webkit.org/blog/14445/webkit-features-in-safari-17-0/

MDN, "Storage quotas and eviction criteria": https://developer.mozilla.org/en-US/docs/Web/API/Storage_API/Storage_quotas_and_eviction_criteria

WebKit, "Full Third-Party Cookie Blocking and More" (2020), the seven-day cap and Home Screen apps: https://webkit.org/blog/10218/full-third-party-cookie-blocking-and-more/

Microsoft Fluent Emoji (MIT): https://github.com/microsoft/fluentui-emoji

Indic Parler-TTS by AI4Bharat, licence as listed at https://tts.ai/voices/indic-parler/ (confirm on the model card before use)

Public-domain primers, a possible source for rhymes in Part 6: বর্ণপরিচয় by Ishwar Chandra Vidyasagar (1855) and হাসিখুশি by Jogindranath Sarkar (1897).
