# অআকখ: a first Bangla alphabet app

Project report and plan, draft 0.1, 25 September 2026. Four mockup images sit next to this file in `mockups/` (section 12).

## 1. The idea

A small web app for a child's first meeting with Bangla letters and numbers. The screen has two halves. At the top, a slate shows one letter, its picture and its word, in that order. Below it, a keyboard of wooden blocks holds the same letters. A tap on either half says the letter, pauses for a breath, then says the word. Four buttons at the bottom of the keyboard start short tests: numbers, numbers and letters together, letters, and spelling.

The app ships with stock pictures and a stock voice, so it works on day one. A parent can replace any picture, any recording and even the word itself, with a family photo or their own voice. Because that content is personal, the app never uploads anything: it is a folder of static files, and everything personal stays in the browser on the device that holds it.

## 2. Scope

| In version 1 | Later | Not planned |
|---|---|---|
| 11 vowels and 39 consonants, each with a picture word | Vowel signs (কার) as their own lesson, then common conjuncts | Accounts, cloud sync, any server |
| Numbers in two parts: ১ to ৩০, then ৩০ to ১০০ | Tracing letters with a finger (হাতেখড়ি) | Ads, analytics, tracking of any kind |
| Slate and block keyboard; letter, pause, word | A short ছড়া (rhyme) on each card | Timers, lives, leaderboards |
| Four tests: সংখ্যা, মিশ্র, বর্ণ, বানান | Child profiles and a progress view for parents | App store builds (the web app installs to the home screen instead) |
| Grown-ups' corner: replace word, picture, voice; backup | Printable flashcards made from the same data | |
| Works offline after the first visit | More spelling words | |

## 3. Who it is for, and how it should feel

The child is three to six years old and does not read yet. The parent is the curator: they choose the words that fit their home, add photos and voices, and sit next to the child for the first sessions. Everything in the child's view must work without reading; everything in the parent's view can assume a reader.

| Principle | What it means in the app |
|---|---|
| Sound first | Every letter, number, word and instruction has audio. Nothing in the child's view needs reading. |
| One tap, one answer | A tap always does the same thing: letter, short pause, word. The child's view has no menus. |
| Big targets | At least 56 px for anything a child taps, 44 px in the grown-ups' corner. |
| Nothing punishes | No timers, no red crosses, no lost lives. A wrong tap wobbles and waits. |
| Grown-ups behind a door | Editing and settings open only after a three-second hold. The child's view has no links out of the app. |
| Familiar letterforms | Letters look like the ones in school books. Decoration never changes a letter's shape. |
| Private by construction | No network use after loading. Personal photos and recordings never leave the device. |

## 4. Content

### 4.1 The alphabet

The app uses the modern school set: 11 vowels (স্বরবর্ণ) and 39 consonants (ব্যঞ্জনবর্ণ), in chart order.

Vowels: অ আ ই ঈ উ ঊ ঋ এ ঐ ও ঔ

| Consonant row | Letters |
|---|---|
| ক-বর্গ | ক খ গ ঘ ঙ |
| চ-বর্গ | চ ছ জ ঝ ঞ |
| ট-বর্গ | ট ঠ ড ঢ ণ |
| ত-বর্গ | ত থ দ ধ ন |
| প-বর্গ | প ফ ব ভ ম |
| Row 6 | য র ল শ ষ স হ |
| Row 7 | ড় ঢ় য় ৎ  ং  ঃ  ঁ |

The block keyboard copies this layout, so the chart on the wall and the keyboard on the screen teach the same map. Older primers also list ক্ষ, and regional lists differ slightly; ক্ষ can be an optional extra card, off by default.

### 4.2 Letters need names, not only sounds

Several letters sound identical in modern Bangla. If the stock voice only says the sound, a child hears the same "i" for ই and ঈ and has no way to tell them apart. Classrooms solve this with traditional names, and the stock voice should use them for these letters:

| Letters | The voice says |
|---|---|
| অ, আ | স্বরে অ, স্বরে আ |
| ই, ঈ | হ্রস্ব ই, দীর্ঘ ঈ |
| উ, ঊ | হ্রস্ব উ, দীর্ঘ ঊ |
| জ, য | বর্গীয় জ, অন্তঃস্থ য |
| ন, ণ | দন্ত্য ন, মূর্ধন্য ণ |
| শ, ষ, স | তালব্য শ, মূর্ধন্য ষ, দন্ত্য স |
| ড়, ঢ়, য় | ড-য়ে শূন্য ড়, ঢ-য়ে শূন্য ঢ়, অন্তঃস্থ অ |
| ৎ | খণ্ড ত |
|  ং,  ঃ,  ঁ | অনুস্বার, বিসর্গ, চন্দ্রবিন্দু |
| ঙ, ঞ | উঙ, ইঞ (these two vary most by region) |

Names differ a little between families and schools, which is one more reason a parent can record their own.

### 4.3 Choosing the words

Each letter card has one word. The word is a noun a small child can picture, common in everyday speech, spelled the standard way, and comfortable in both Bangladeshi and West Bengal homes where possible (so no default that forces a choice such as জল against পানি). When a letter can start a word, its word starts with it.

Ten letters never start a word: ঙ ঞ ণ ড় ঢ় য় ৎ  ং  ঃ  ঁ. Their words carry the letter inside or at the end (ব্যাঙ, হরিণ, রং, চাঁদ), and the slate lights the letter up while the word is spoken. This turns the awkward letters into the most visual lesson on the chart.

The full list is in Appendix A, with an alternative next to many cards. Six defaults deserve a second look before any recording happens:

| Word | Why it is flagged | Option |
|---|---|---|
| ঊষা (dawn) | Abstract for a small child | Keep; the sunrise picture carries it |
| ঋষি (sage) | Religious flavour for some homes | ঋতু (season) |
| ঐরাবত (elephant of legend) | Mythic; children may learn it as the word for elephant | Keep, or use ঐ with a pointing hand |
| ওল (elephant-foot yam) | Few children know it | ওড়না (scarf) |
| ইঞ্জিন (engine) | ঞ hides inside the conjunct ঞ্জ | মিঞা shows ঞ plainly but is an older spelling |
| দুঃখ (sadness) | A sad face on a child's card | উঃ (ouch), a full-letter word |

Twelve of the fifty words are made only of full letters, so a child can spell them with the block keyboard alone: অজগর, আম, ঈগল, উট, ওল, ঔষধ, ঝড়, দই, বই, যমজ, উৎসব, রং. These carry the first version of the spelling test (section 5.5).

### 4.4 Numbers in two parts

Bangla has its own, irregular name for every number up to a hundred (একুশ, বাইশ, and so on to নিরানব্বই), so there is no shortcut: every number is its own card with its own recording. That makes the two-part split a good one. Part 1, ১ to ৩০, is about counting and the first names. Part 2, ৩০ to ১০০, is mostly about names and place value. ৩০ appears in both parts as a bridge.

A number card follows the same order as a letter card: the numeral, a picture of the amount, then the word. The pictures are generated by code rather than stored as files. Up to ৩০ they are ten-frames (two rows of five, where a full frame is one ten); from ৩০ on they are rods of ten plus loose units, like counting sticks tied in bundles.

Spellings follow common Bangladeshi textbook forms. A few differ in West Bengal usage (কুড়ি for ২০, তিরিশ for ৩০), and the parent can edit any number word. Western digits (14) can appear under the Bangla numeral as an option, off by default. The complete list is Appendix B.

## 5. The app, screen by screen

### 5.1 Map

```mermaid
flowchart TD
  K[Child view] ==> V[অ আ: vowels]
  K ==> C[ক খ: consonants]
  K ==> N1[১-৩০]
  K ==> N2[৩০-১০০]
  V & C & N1 & N2 ==> T{Four test buttons}
  T ==> T1[সংখ্যা]
  T ==> T2[মিশ্র: numbers and letters]
  T ==> T3[বর্ণ]
  T ==> T4[বানান]
  K -.->|hold the gear for 3 s| G[Grown-ups' corner]
  G ==> G1[Edit a card: word, picture, sounds]
  G ==> G2[Test settings]
  G ==> G3[Backup and restore]
```

### 5.2 The learn screen

Four tabs sit across the top: অ আ (vowels), ক খ (consonants), ১-৩০ and ৩০-১০০. Each keeps its own colour, so a child finds a part by sight. Below them is the slate: letter, picture, word, top to bottom, exactly as described in the brief. Below the slate is the block keyboard for the current part, and the four test buttons close the keyboard as its last row. A small gear in the corner leads to the grown-ups' corner.

What a single tap does:

| When | What happens |
|---|---|
| The tap | The block presses in; the slate switches to that card if needed. |
| Within 100 ms | The letter clip starts (for example দন্ত্য ন). |
| 300 ms after the letter ends | The word clip starts, and the letter inside the word glows. |
| When the word ends | The glow fades and the app waits. |
| Any new tap, at any time | The current sound stops at once and the new card starts. |

A swipe on the slate moves to the next or previous card. On a phone the app runs in portrait and the consonant chart scrolls after its five বর্গ rows while the test buttons stay pinned. On a tablet in landscape, the slate takes the left half and all 39 consonant blocks fit on the right without scrolling.

### 5.3 Keyboards

| Part | Layout | Notes |
|---|---|---|
| Vowels | 11 blocks, four per row | One colour for all vowels |
| Consonants | Five per row in chart order: the five বর্গ rows, then two rows for the rest | One colour per row group, like a wall chart |
| ১ to ৩০ | 30 blocks, five per row | A slightly wider gap after every ten |
| ৩০ to ১০০ | A row of tens chips (৩০ to ৯০), then ten blocks for the chosen tens | ১০০ sits with the nineties; this keeps keys large on a phone |
| Every part | The four test buttons as the last row | Always in the same place |

### 5.4 The four tests

| Button | What the child hears and sees | How the child answers | Draws from |
|---|---|---|---|
| সংখ্যা | A spoken number; its picture appears as a hint after a miss | Taps one of four number tiles | The number part used last (১ to ৩০ at first) |
| মিশ্র (numbers and letters) | A spoken letter name or number | Four tiles that mix letters and numerals | Both letter parts and the number part used last |
| বর্ণ | A spoken letter name; its picture appears as a hint after a miss | Taps one of four letter tiles | The letter part used last |
| বানান | The picture, and the word spoken | Fills boxes in order from four to six letter tiles | Words that are ready for spelling (section 5.5) |

A round is ten questions, or five words for spelling. Early rounds choose fair distractors rather than tricky ones: a child hearing দীর্ঘ ঈ will not see ই next to ঈ until a grown-up turns on sound-alike pairs. For older children, tests 1 to 3 can switch from four tiles to the full keyboard. The mixed test has a second job: it trains the difference between a letter and a numeral, which young children often mix up.

### 5.5 Spelling, step by step

A Bangla word is not always a row of full letters. Vowel signs (া ি ী ু and the rest) change shape and position, and conjuncts such as ঞ্জ fuse two letters into one shape. A child who is learning the alphabet has met neither yet, so spelling grows in three steps.

| Step | Example words | What the child does |
|---|---|---|
| Version 1: full letters | অজগর, আম, বই, দই, রং | Taps each letter into its box, in order |
| Later: vowel signs as helpers | কলা, গরু, মাছ | The vowel sign is already in its box, in grey; the child finds only the letters, so কলা is [ক] then [ল with া] |
| Later: conjuncts | ব্যাঙ, ইঞ্জিন | The conjunct box comes pre-filled, or the word is skipped |

The app sorts each word into a step automatically (section 7.5), so a parent's own word, such as মা, lands in the right step without any setup. The optional extra words in Appendix C are all full-letter words; adding them as cards (each with a picture and a voice) makes the first spelling rounds longer.

### 5.6 Feedback and rewards

A right answer gets a soft chime, the tile pops into place, and the item is spoken again. A wrong answer gets a small wobble and a quiet, low sound, nothing more. After two misses the right tile glows, so no round can get stuck, and the speaker button repeats the question at any time. A round ends with stars (never fewer than one) and a sticker for a small collection shelf. The child never sees a score; later, the grown-ups' corner can show which letters needed hints.

### 5.7 The grown-ups' corner

Holding the gear for three seconds fills a ring and opens the corner. It holds four things.

The card list shows every letter and number card with small badges for its own photo, own voice or changed word, so it is obvious what is personal and what is stock.

The card editor changes one card: the word (letter cards only; number words can be edited for dialect), the picture (camera or gallery, cropped square, with a button to go back to the stock picture), and the sounds. A letter card has two sounds, the letter and the word; a number card has one. Each sound can be recorded, uploaded from a file, played, or reset. A recording starts on a tap and stops on a second tap or after four seconds; silence at both ends is trimmed and loudness is evened out, then the clip plays back once so the parent can keep it or try again. A button plays the whole card, letter then word, as the child will hear it.

Test settings cover tiles or full keyboard, three, four or six choices, round length, sound-alike distractors, and Western digits under numerals.

Backup shows how much space the personal content uses and whether the browser has granted persistent storage, and offers two buttons: make a backup file, and restore from one.

## 6. Privacy by construction

The app is a folder of static files. After the first load it makes no network requests at all. Fonts, pictures and stock sounds are bundled with the app rather than fetched from a CDN, because even a font service would learn when the app is opened.

| Data | Where it lives | Does it leave the device? |
|---|---|---|
| App code, stock pictures, stock voice | The static files, then the browser's offline cache | No; it is downloaded once from wherever the app is hosted |
| Personal photos, recordings, changed words | IndexedDB in this browser on this device | Only inside a backup file the parent makes |
| Settings and test history | IndexedDB | Only inside a backup file |
| Backup file | Wherever the parent saves it | The parent decides |

The code can be hosted publicly (on GitHub Pages or any static host) without exposing anything personal: the code is public, the content is not. Photos are cropped and saved again on the device, which also drops the location data a phone stores inside photos. The microphone is used only while recording, after the browser's own permission prompt. There is no analytics and no error reporting that sends anything anywhere.

One honest limit: data kept in a browser can be cleared, by the person using it or, in some conditions, by the browser. Section 7.6 covers how the app defends against that.

## 7. Technical design

### 7.1 Stack

Plain HTML, CSS and JavaScript modules, with no framework and no build step. The app runs from any static host and will still be readable in ten years. The only planned dependency is a small zip library for backup files (fflate, MIT licensed), vendored into the repository rather than loaded from a CDN. The target is under 1.5 MB of code, fonts and pictures, plus about 1 MB of stock audio.

### 7.2 Files

```
okkh/
  index.html
  manifest.webmanifest
  sw.js                    offline cache
  css/app.css
  js/
    main.js                start-up, tabs, modes
    data.js                load stock JSON, merge personal overrides
    store.js               IndexedDB wrapper
    audio.js               Web Audio queue: letter, pause, word
    bn.js                  Bangla tokenizer, blocks, highlight, spelling step
    learn.js               slate and block keyboard
    numbers.js             number cards and generated pictures
    quiz.js                the four tests
    grownups.js            gate, card editor, settings, backup
    media.js               camera, upload, crop, recorder, trim
  data/letters.json
  data/numbers.json
  assets/img/              stock pictures (SVG)
  assets/audio/            letters/, words/, numbers/, ui/
  assets/fonts/            self-hosted WOFF2
  vendor/fflate.min.js
```

### 7.3 Data model

A stock letter card in `data/letters.json`:

```json
{
  "id": "c15",
  "part": "consonant",
  "row": 3,
  "letter": "ণ",
  "name": "মূর্ধন্য ণ",
  "word": "হরিণ",
  "meaning": "deer",
  "image": "assets/img/c15.svg",
  "audio": { "letter": "assets/audio/letters/c15.m4a", "word": "assets/audio/words/c15.m4a" }
}
```

A personal override in IndexedDB, keyed by the same id. Only the fields the parent changed are present; everything else falls back to the stock card:

```json
{
  "id": "c25",
  "word": "মা",
  "image": "<Blob image/webp, 768 x 768>",
  "wordAudio": { "blob": "<Blob audio/mp4>", "trimStart": 0.18, "trimEnd": 1.42, "gain": 1.6 },
  "updated": "2026-09-25T10:00:00Z"
}
```

A number card in `data/numbers.json`:

```json
{ "n": 47, "part": 2, "numeral": "৪৭", "word": "সাতচল্লিশ", "audio": "assets/audio/numbers/047.m4a" }
```

### 7.4 Audio

Playback uses the Web Audio API. Stock clips are decoded once and kept in memory, and a small queue plays letter, a 300 ms gap, then word, and cancels at once when a new tap arrives. The audio context is unlocked on the first tap, since iOS and Chrome only allow sound after a user gesture; nothing ever plays before that first tap.

Stock clips are mono AAC in `.m4a` at about 48 kbps, which plays on every target browser. Recordings keep the format the browser produced (Opus in WebM or Ogg on Chrome and Firefox, AAC in MP4 on Safari) with its type stored alongside. Trimming is stored as start and end offsets plus a gain value and applied at playback, so the original recording stays untouched and small, and no in-browser re-encoding is needed.

### 7.5 Bangla text handling

All text is stored in Unicode NFC. One trap: ড় ঢ় য় have single code points (U+09DC, U+09DD, U+09DF) that Unicode excludes from composition, so NFC turns them into a base letter plus the nukta sign (U+09BC). The tokenizer treats base plus nukta as one letter, and the keyboard emits the same two code points, so a typed answer always matches the stored word.

A small tokenizer in `bn.js` splits a word into letters (independent vowels, consonants with an optional nukta, ৎ,  ং,  ঃ,  ঁ) and helpers (vowel signs, the hasanta ্, ZWJ and ZWNJ). It also groups them into blocks (অক্ষর): a consonant cluster with its vowel sign and any  ং,  ঃ or  ঁ. From this, the spelling step follows directly. A word with no helpers is a full-letter word; vowel signs without a hasanta put it in the helper step; a hasanta between consonants makes it a conjunct word. The report's own Appendix A was checked with this rule.

Highlighting colours the whole block that holds the letter, never half of a conjunct, because splitting a conjunct across two styled elements can break its shape in some browsers. `Intl.Segmenter` is not used for this, because how it groups Bangla conjuncts depends on the Unicode version inside each browser. The standalone signs  ং  ঃ  ঁ on keys are drawn on a no-break space, so the font does not add a dotted circle under them. The page declares `lang="bn"`, so the right font and line breaking apply.

### 7.6 Offline, storage and backup

A service worker caches the app and all stock assets, so after the first visit the app works in airplane mode. A web app manifest lets it be added to the home screen and open full screen, without browser controls a child could tap.

The app asks for persistent storage with `navigator.storage.persist()` once, from a grown-up's tap in the corner and never on page load. Firefox shows a prompt for this, while Safari and Chromium decide silently based on how the site has been used ([MDN](https://developer.mozilla.org/en-US/docs/Web/API/Storage_API/Storage_quotas_and_eviction_criteria)). From Safari 17, an origin whose storage is persistent is exempt from eviction ([WebKit, Safari 17.0](https://webkit.org/blog/14445/webkit-features-in-safari-17-0/); [WebKit, storage policy](https://webkit.org/blog/14403/updates-to-storage-policy/)).

Safari has a second rule: it deletes a website's script-writable storage, IndexedDB included, after seven days of Safari use without the person interacting with the site. Web apps added to the home screen are not part of Safari and keep their own count of days of use ([WebKit, 2020](https://webkit.org/blog/10218/full-third-party-cookie-blocking-and-more/)). So on an iPhone or iPad the setup is: open the app once in Safari, add it to the Home Screen, and use it from there. Real-world reports of home-screen apps still losing data exist ([WebKit bug 237350](https://bugs.webkit.org/show_bug.cgi?id=237350)), which is why backup is a first-class feature rather than an afterthought.

A backup is one `.zip` file: a `manifest.json` with words, settings and trims, plus the original media files. Restoring merges card by card, newest change first. After every ten personal changes, the corner offers a gentle reminder to make a fresh backup.

### 7.7 Devices and browsers

| Device | Browser | Notes |
|---|---|---|
| iPhone, iPad (iOS 17 or later) | Safari, added to the Home Screen | Main target; records AAC in MP4 |
| Android phone or tablet | Chrome, installed | Records Opus in WebM |
| Laptop | Chrome, Firefox or Safari | Comfortable for a parent editing many cards |

Camera and microphone access need a secure page (HTTPS, or localhost during development). Opening `index.html` straight from disk is not supported: service workers do not run on `file://` pages, and browsers treat storage and permissions for local files inconsistently.

Every release gets the same short check on real devices: the first tap unlocks sound; rapid tapping never leaves two sounds playing; all fifty letter cards and a hundred number cards play in order; a recording made on an iPhone plays in Chrome after a backup round trip; the app opens in airplane mode; the persisted flag is set; and the ten never-first letters plus the conjunct words render correctly in the chosen font.

## 8. Stock assets

### 8.1 Pictures

Version 1 uses Fluent Emoji Flat, Microsoft's open emoji set released under the MIT license ([repository](https://github.com/microsoft/fluentui-emoji), [set listing](https://allsvgicons.com/pack/fluent-emoji-flat/)), bundled as SVG files. It covers nearly every card; four need a small custom drawing or a composition: একতারা, ওল, যমজ and ঋষি. Number pictures are generated, so they need no files at all.

Later, a custom illustration set by one hand would give the app its own face: flat, warm and confident, in the spirit of classic illustrated Bengali picture books (the mid-century Raduga and Progress editions are a good reference for that style). Only the files change; the code does not.

### 8.2 Voice

| Set | Clips |
|---|---|
| Letter names | 50 |
| Words | 50 |
| Numbers ১ to ১০০ | 100 |
| Instructions and praise (শোনো, তারপর ছোঁও; ছবির নাম বানাও; সাবাশ!; আবার চেষ্টা করো, and a few more) | about 15 |
| Total | about 215 short clips, roughly 1 MB as AAC |

The best stock voice is one warm adult voice recorded in one sitting, in one room, at one distance from the microphone. The recorder in the grown-ups' corner is built early (Part 3) and doubles as the tool for recording the stock set: record every card once, make a backup, and the backup's files become the stock audio in `assets/audio/`. A `recording-script.csv` lists every clip with its id and text, so nothing is missed.

If a human recording is not ready yet, a first pass can be generated offline with an open Bangla text-to-speech model such as AI4Bharat's Indic Parler-TTS, which is listed under the Apache 2.0 license ([listing](https://tts.ai/voices/indic-parler/); confirm on the model card before shipping), then replaced later. The browser's built-in speech is not a good base: many devices have no Bangla voice, and some browser voices are online services, which would break the privacy promise.

### 8.3 Fonts

The app bundles one Bangla family as self-hosted WOFF2 under the SIL Open Font License. The letters on the slate must look like the ones in the child's school books. Good candidates are Noto Serif Bengali, Tiro Bangla or Hind Siliguri for the letters, and a rounded face such as Baloo Da 2 for labels. The quickest test is to hold a school book next to the screen and compare অ, ঋ, ঞ and ক্ষ. The mockups use FreeSerif as a stand-in.

## 9. The build, in parts

| Part | Goal | Includes | Done when | Size |
|---|---|---|---|---|
| 0. Content and look | Agree what the app says and shows | Final word list, letter names, number spellings, font, picture set, recording script | Appendices A and B signed off; one card approved on a real phone | Small |
| 1. Learn the letters | The core loop works | Tabs, slate, block keyboards for vowels and consonants, letter then word audio, in-word highlight, swipe, stock pictures, placeholder audio, phone and tablet layouts | All 50 cards play correctly; a fast tap always cancels cleanly | Medium |
| 2. Numbers | Both number parts | Cards ১ to ৩০ and ৩০ to ১০০, generated ten-frames and rods, both number keyboards, tens chips | Every number reachable in two taps; generated pictures pass a count test | Small |
| 3. Grown-ups' corner | Personal content, stored safely | Hold-to-open gate, card editor, camera and upload, square crop, recorder with trim and loudness, IndexedDB overrides, reset, backup and restore, persistent storage request | A parent personalises a card, makes a backup, clears the browser, restores, and gets everything back; the stock voice is recorded with this tool | Large |
| 4. Tests | The four buttons work | Question engine, answer tiles, spelling boxes for full-letter words, feedback, stars and stickers, test settings | A ten-question round of each test runs with no dead ends | Medium |
| 5. Offline and polish | Ready for daily use | Service worker, manifest, install guidance, speed pass (sound within 100 ms), accessibility pass, device testing, final stock voice and pictures | A week of real use on an iPhone (from the Home Screen) and on Android Chrome, including airplane mode | Medium |
| 6. Later | Grow with the child | Vowel-sign lesson and helper spelling, tracing, ছড়া on each card, child profiles, progress view, printable flashcards | Chosen one at a time | Varies |

Part 3 comes before Part 4 on purpose. The recorder produces the real stock voice, so every test after that is built and checked with real audio instead of placeholders.

## 10. Risks, and how the design handles them

| Risk | How it is handled |
|---|---|
| The browser clears personal data (Safari's seven-day rule, low disk space, or someone clearing site data) | Home Screen install on iOS, a persistent storage request, backup files, and reminders to make them |
| Sound does not play on first load | Nothing plays before the first tap, and that tap unlocks audio |
| A recording made in one browser does not play in another | Keep the original file and its type; test Safari to Chrome and back; store trims as offsets instead of re-encoding |
| Bangla renders differently across devices | One bundled font, highlighting by whole blocks, and a render check of the tricky letters and conjunct words on each device |
| The microphone is blocked | Serve over HTTPS; explain the permission inside the grown-ups' corner, never in the child's view |
| Photos fill up storage | Resize to 768 px and compress, about 80 to 150 KB each |
| A child taps everything at once | Each tap cancels the sound before it; blocks ignore repeat taps within 150 ms |
| A child wanders into settings or out of the app | The three-second hold; no links in the child's view; full-screen display when installed |
| A default word does not fit a family's dialect or faith | Every word is editable; flagged defaults are listed in section 4.3; neutral defaults were chosen first |

## 11. Decisions needed before building

| # | Question | Default I would take |
|---|---|---|
| 1 | Alphabet: 11 plus 39, with ক্ষ as an optional extra card? | Yes, with ক্ষ switched off |
| 2 | Letter audio: traditional names for sound-alike letters, the plain sound for the rest? | Yes |
| 3 | Part 2 runs from ৩০ to ১০০, repeating ৩০ as a bridge? | Yes |
| 4 | Show Western digits (14) under Bangla numerals? | Off, with a switch |
| 5 | The six flagged words in section 4.3: keep or swap? | Keep for now; all are editable |
| 6 | Stock voice: record it yourselves with the app, or start from text-to-speech? | Record; text-to-speech only as a placeholder |
| 7 | Stock pictures: Fluent Emoji Flat now, custom illustrations later? | Yes |
| 8 | Main device: tablet, phone, or both? | Both, designed phone-first in portrait |
| 9 | Which age should the tests assume? | Four to six: four tiles, no timer |
| 10 | Name: অআকখ, হাতেখড়ি or বর্ণমালা? | অআকখ as the working title |

## 12. Mockups

The look proposed for the app is its own: a dark slate as the stage, wooden blocks as the instrument, and colour that encodes the rows of the chart. The dark slate keeps white letters at maximum contrast, and the warm blocks make the input half feel like a toy rather than a form. The board frames around the phones follow the Pocket Field Note style. In the mockups, pictures are Noto emoji and the Bangla font is a stand-in.

| File | What it shows |
|---|---|
| `mockups/01-learn-letters.png` | Vowels (আ, আম) and consonants (ণ inside হরিণ): tabs, slate, block keyboard in chart rows, test buttons, gear |
| `mockups/02-learn-numbers.png` | Part 1 with ১৪ as ten-frames and a 30-key grid; Part 2 with ৪৭ as rods, tens chips and ten keys |
| `mockups/03-tests.png` | The mixed test, the spelling test in progress (অজগর), and the end of a round |
| `mockups/04-grownups-corner.png` | The card list with personal badges, and one card being edited (মাছ becoming মা) while a recording runs |

![Learn the letters](mockups/01-learn-letters.png)

![Learn the numbers](mockups/02-learn-numbers.png)

![Four small tests](mockups/03-tests.png)

![The grown-ups' corner](mockups/04-grownups-corner.png)

## Appendix A: Letters and words

"Spelling step" is computed by the rule in section 7.5: full letters (ready for version 1), vowel sign (helper step), or conjunct.

| # | Letter | Stock voice says | Word | Meaning | Stock picture | Spelling step | Alternative |
|---|---|---|---|---|---|---|---|
| | **স্বরবর্ণ** | | | | | | |
| ১ | অ | স্বরে অ | অজগর | python | 🐍 | full letters |  |
| ২ | আ | স্বরে আ | আম | mango | 🥭 | full letters | আনারস (pineapple) |
| ৩ | ই | হ্রস্ব ই | ইঁদুর | mouse | 🐭 | vowel sign | ইট (brick), full |
| ৪ | ঈ | দীর্ঘ ঈ | ঈগল | eagle | 🦅 | full letters |  |
| ৫ | উ | হ্রস্ব উ | উট | camel | 🐪 | full letters |  |
| ৬ | ঊ | দীর্ঘ ঊ | ঊষা | dawn | 🌅 | vowel sign |  |
| ৭ | ঋ | ঋ | ঋষি | sage | 🧘 | vowel sign | ঋতু (season) |
| ৮ | এ | এ | একতারা | one-string lute | custom (🪕 stand-in) | vowel sign | এক (one), full |
| ৯ | ঐ | ঐ | ঐরাবত | elephant of legend | 🐘 | vowel sign |  |
| ১০ | ও | ও | ওল | elephant-foot yam | custom (🍠 stand-in) | full letters | ওড়না (scarf) |
| ১১ | ঔ | ঔ | ঔষধ | medicine | 💊 | full letters |  |
| | **ব্যঞ্জনবর্ণ** | | | | | | |
| ১২ | ক | ক | কলা | banana | 🍌 | vowel sign | কলম (pen), full |
| ১৩ | খ | খ | খরগোশ | rabbit | 🐇 | vowel sign | খই (puffed rice), full |
| ১৪ | গ | গ | গরু | cow | 🐄 | vowel sign |  |
| ১৫ | ঘ | ঘ | ঘড়ি | clock | ⏰ | vowel sign | ঘর (house), full |
| ১৬ | ঙ | উঙ | ব্যাঙ | frog | 🐸 | conjunct | আঙুল (finger) |
| ১৭ | চ | চ | চশমা | glasses | 👓 | vowel sign | চক (chalk), full |
| ১৮ | ছ | ছ | ছাতা | umbrella | ☂️ | vowel sign |  |
| ১৯ | জ | বর্গীয় জ | জাহাজ | ship | 🚢 | vowel sign | জবা (hibiscus) |
| ২০ | ঝ | ঝ | ঝড় | storm | ⛈️ | full letters | ঝুড়ি (basket) |
| ২১ | ঞ | ইঞ | ইঞ্জিন | engine | 🚂 | conjunct | মিঞা (older spelling) |
| ২২ | ট | ট | টমেটো | tomato | 🍅 | vowel sign | টব (flower pot), full |
| ২৩ | ঠ | ঠ | ঠোঁট | lips | 👄 | vowel sign |  |
| ২৪ | ড | ড | ডিম | egg | 🥚 | vowel sign | ডাব (green coconut) |
| ২৫ | ঢ | ঢ | ঢোল | drum | 🪘 | vowel sign |  |
| ২৬ | ণ | মূর্ধন্য ণ | হরিণ | deer | 🦌 | vowel sign |  |
| ২৭ | ত | ত | তরমুজ | watermelon | 🍉 | vowel sign | তারা (star) |
| ২৮ | থ | থ | থালা | plate | 🍽️ | vowel sign |  |
| ২৯ | দ | দ | দই | yogurt | 🥣 | full letters |  |
| ৩০ | ধ | ধ | ধান | paddy | 🌾 | vowel sign |  |
| ৩১ | ন | দন্ত্য ন | নৌকা | boat | ⛵ | vowel sign |  |
| ৩২ | প | প | পাখি | bird | 🐦 | vowel sign |  |
| ৩৩ | ফ | ফ | ফুল | flower | 🌸 | vowel sign | ফল (fruit), full |
| ৩৪ | ব | ব | বই | book | 📖 | full letters | বাঘ (tiger) |
| ৩৫ | ভ | ভ | ভালুক | bear | 🐻 | vowel sign |  |
| ৩৬ | ম | ম | মাছ | fish | 🐟 | vowel sign | মা (mother), with a family photo |
| ৩৭ | য | অন্তঃস্থ য | যমজ | twins | 👶👶 | full letters | যব (barley) |
| ৩৮ | র | র | রাজা | king | 🤴 | vowel sign | রকেট (rocket) |
| ৩৯ | ল | ল | লেবু | lemon | 🍋 | vowel sign | লাটিম (spinning top) |
| ৪০ | শ | তালব্য শ | শিয়াল | jackal | 🦊 | vowel sign | শাপলা (water lily) |
| ৪১ | ষ | মূর্ধন্য ষ | ষাঁড় | bull | 🐂 | vowel sign |  |
| ৪২ | স | দন্ত্য স | সিংহ | lion | 🦁 | vowel sign | সাপ (snake) |
| ৪৩ | হ | হ | হাঁস | duck | 🦆 | vowel sign | হাতি (elephant) |
| ৪৪ | ড় | ড-য়ে শূন্য ড় | ঘোড়া | horse | 🐎 | vowel sign | পাহাড় (hill) |
| ৪৫ | ঢ় | ঢ-য়ে শূন্য ঢ় | আষাঢ় | first month of the rains | 🌧️ | vowel sign |  |
| ৪৬ | য় | অন্তঃস্থ অ | ময়ূর | peacock | 🦚 | vowel sign | টিয়া (parrot) |
| ৪৭ | ৎ | খণ্ড ত | উৎসব | festival | 🎈 | full letters | শরৎ (autumn), full |
| ৪৮ |  ং | অনুস্বার | রং | colour | 🎨 | full letters |  |
| ৪৯ |  ঃ | বিসর্গ | দুঃখ | sadness | 😢 | vowel sign | উঃ (ouch), full |
| ৫০ |  ঁ | চন্দ্রবিন্দু | চাঁদ | moon | 🌙 | vowel sign |  |

## Appendix B: Numbers ১ to ১০০

| Part 1: ১ to ৩০ | | | | |
|---|---|---|---|---|
| ১ এক | ২ দুই | ৩ তিন | ৪ চার | ৫ পাঁচ |
| ৬ ছয় | ৭ সাত | ৮ আট | ৯ নয় | ১০ দশ |
| ১১ এগারো | ১২ বারো | ১৩ তেরো | ১৪ চৌদ্দ | ১৫ পনেরো |
| ১৬ ষোলো | ১৭ সতেরো | ১৮ আঠারো | ১৯ উনিশ | ২০ বিশ |
| ২১ একুশ | ২২ বাইশ | ২৩ তেইশ | ২৪ চব্বিশ | ২৫ পঁচিশ |
| ২৬ ছাব্বিশ | ২৭ সাতাশ | ২৮ আটাশ | ২৯ ঊনত্রিশ | ৩০ ত্রিশ |
| **Part 2: ৩০ to ১০০ (৩০ repeats as the bridge)** | | | | |
| ৩১ একত্রিশ | ৩২ বত্রিশ | ৩৩ তেত্রিশ | ৩৪ চৌত্রিশ | ৩৫ পঁয়ত্রিশ |
| ৩৬ ছত্রিশ | ৩৭ সাঁইত্রিশ | ৩৮ আটত্রিশ | ৩৯ ঊনচল্লিশ | ৪০ চল্লিশ |
| ৪১ একচল্লিশ | ৪২ বিয়াল্লিশ | ৪৩ তেতাল্লিশ | ৪৪ চুয়াল্লিশ | ৪৫ পঁয়তাল্লিশ |
| ৪৬ ছেচল্লিশ | ৪৭ সাতচল্লিশ | ৪৮ আটচল্লিশ | ৪৯ ঊনপঞ্চাশ | ৫০ পঞ্চাশ |
| ৫১ একান্ন | ৫২ বায়ান্ন | ৫৩ তিপ্পান্ন | ৫৪ চুয়ান্ন | ৫৫ পঞ্চান্ন |
| ৫৬ ছাপ্পান্ন | ৫৭ সাতান্ন | ৫৮ আটান্ন | ৫৯ ঊনষাট | ৬০ ষাট |
| ৬১ একষট্টি | ৬২ বাষট্টি | ৬৩ তেষট্টি | ৬৪ চৌষট্টি | ৬৫ পঁয়ষট্টি |
| ৬৬ ছেষট্টি | ৬৭ সাতষট্টি | ৬৮ আটষট্টি | ৬৯ ঊনসত্তর | ৭০ সত্তর |
| ৭১ একাত্তর | ৭২ বাহাত্তর | ৭৩ তিয়াত্তর | ৭৪ চুয়াত্তর | ৭৫ পঁচাত্তর |
| ৭৬ ছিয়াত্তর | ৭৭ সাতাত্তর | ৭৮ আটাত্তর | ৭৯ ঊনআশি | ৮০ আশি |
| ৮১ একাশি | ৮২ বিরাশি | ৮৩ তিরাশি | ৮৪ চুরাশি | ৮৫ পঁচাশি |
| ৮৬ ছিয়াশি | ৮৭ সাতাশি | ৮৮ অষ্টআশি | ৮৯ ঊননব্বই | ৯০ নব্বই |
| ৯১ একানব্বই | ৯২ বিরানব্বই | ৯৩ তিরানব্বই | ৯৪ চুরানব্বই | ৯৫ পঁচানব্বই |
| ৯৬ ছিয়ানব্বই | ৯৭ সাতানব্বই | ৯৮ আটানব্বই | ৯৯ নিরানব্বই | ১০০ একশো |

## Appendix C: Extra spelling words

All of these are made of full letters only, so they work in the first version of the spelling test once each has a picture and a voice. The five number words also enrich the mixed test.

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
| বন | forest | 🌳 |
| নখ | nail | 💅 |
| মটর | peas | 🫛 |
| এক | one | ১ |
| ছয় | six | ৬ |
| আট | eight | ৮ |
| নয় | nine | ৯ |
| দশ | ten | ১০ |

## Appendix D: Sources

WebKit, [Updates to Storage Policy](https://webkit.org/blog/14403/updates-to-storage-policy/) (2023), and [WebKit Features in Safari 17.0](https://webkit.org/blog/14445/webkit-features-in-safari-17-0/): quota, eviction, and the persistent-storage exemption.

WebKit, [Full Third-Party Cookie Blocking and More](https://webkit.org/blog/10218/full-third-party-cookie-blocking-and-more/) (2020): the seven-day cap on script-writable storage; and [bug 237350](https://bugs.webkit.org/show_bug.cgi?id=237350) for a real-world report from a home-screen app.

MDN, [Storage quotas and eviction criteria](https://developer.mozilla.org/en-US/docs/Web/API/Storage_API/Storage_quotas_and_eviction_criteria): how each browser handles `persist()`.

Microsoft, [Fluent Emoji](https://github.com/microsoft/fluentui-emoji): MIT-licensed emoji artwork.

AI4Bharat, Indic Parler-TTS, as [listed with an Apache 2.0 license](https://tts.ai/voices/indic-parler/): open Bangla text-to-speech for a placeholder voice.

For word and rhyme ideas: Vidyasagar's বর্ণপরিচয় (1855) and Jogindranath Sarkar's হাসিখুশি (1897), both long in the public domain.

*Letters first; the world follows.*
