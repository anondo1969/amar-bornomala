# আমার বর্ণমালা: the complete runbook

*Version 8.0 · October 2026 · for anyone who has to work on this app, including you in a few years' time*

This one document explains the whole project from the beginning: what the app is, how to run it, how it is built, how to change words, pictures and voices, how to test it, how to make a new version and how to publish it. It assumes you remember nothing. Read it in order the first time; later, jump in through the index below.

Everything in it was checked against the code of version 8.0. Where an older document in `docs/` says something different, this runbook is right.

---

## Where to start

| If you want to… | Read |
|---|---|
| understand what this project is | [Part 1](#part-1-the-big-picture) |
| get it running on your computer | [Part 2](#part-2-getting-set-up-from-zero) |
| come back after a long break | [Appendix A: coming back after a long break](#appendix-a-coming-back-after-a-long-break) |
| add or change a word or picture | [Part 4](#part-4-content-letters-words-numbers-pictures) |
| fix or make voices | [Part 5](#part-5-voices) |
| understand how spelling (বানান) is spoken | [Part 6](#part-6-spelling-বানান-in-depth) |
| help a family use the settings | [Part 7](#part-7-using-the-app-as-a-family) |
| check that nothing broke | [Part 9](#part-9-testing) |
| make and publish a new version | [Part 10](#part-10-making-a-new-version) and [Part 11](#part-11-publishing) |
| fix something that went wrong | [Part 13](#part-13-troubleshooting) |
| look up a command, script, setting or file | [Part 14](#part-14-reference) |

**Contents**

1. [The big picture](#part-1-the-big-picture)
2. [Getting set up from zero](#part-2-getting-set-up-from-zero)
3. [Inside the app](#part-3-inside-the-app)
4. [Content: letters, words, numbers, pictures](#part-4-content-letters-words-numbers-pictures)
5. [Voices](#part-5-voices)
6. [Spelling (বানান) in depth](#part-6-spelling-বানান-in-depth)
7. [Using the app as a family](#part-7-using-the-app-as-a-family)
8. [Look and feel: fonts, icons, frame, landscapes, glyphs](#part-8-look-and-feel)
9. [Testing](#part-9-testing)
10. [Making a new version](#part-10-making-a-new-version)
11. [Publishing](#part-11-publishing)
12. [Privacy and security](#part-12-privacy-and-security)
13. [Troubleshooting](#part-13-troubleshooting)
14. [Reference](#part-14-reference)
- [Appendix A: coming back after a long break](#appendix-a-coming-back-after-a-long-break)
- [Appendix B: the older documents](#appendix-b-the-older-documents)

**How commands are written here**

- Every command is run **in a terminal, inside the app folder** (`amar-borno-mala/`), unless the text says otherwise. To get there: `cd path/to/amar-borno-mala`.
- `python3` means Python 3.10 or newer. On Windows it may be called `python`.
- Words in CAPITALS inside a command are placeholders you replace, for example `YOUR-KEY`.
- A line starting with `#` inside a code block is a comment: it explains, it does not run.

---

# Part 1: The big picture

## 1.1 What the app is

**আমার বর্ণমালা** ("My Alphabet", folder name `amar-borno-mala`) is a small web app that teaches young children the Bangla alphabet and the numbers ১ to ১০০.

- A **card** fills the screen: a big letter at the top, a picture in the middle and a word at the bottom (অ, a python, অজগর).
- Tapping the card **says** the letter and the word; the **বানান** button spells the word aloud.
- Arrows or a swipe move to the next card. A **menu** holds every letter, every number, the **games** (short listening and picture tests), and, for older children, the কার, ফলা, যুক্তবর্ণ and বিরামচিহ্ন.
- A **grown-ups' area** (settings) lets a family replace any picture with their own photo, record every sound in their own voice, add their own words, change what the games say, and move everything to another device in one **backup** file.

It was made by a father for his own child, in the diaspora, and is published for other families at `mahbub.se/primer`.

## 1.2 The three promises (why things are built the way they are)

Almost every design decision follows from three promises. When you are unsure how to change something, ask which promise it touches.

1. **Private.** No accounts, no analytics, no ads, no third-party requests. A family's photos, recordings and words stay in their own browser. They leave the device only inside a backup file the grown-up makes. *Consequence:* there is no server and no database of users; everything personal lives in the browser's IndexedDB.
2. **Offline.** After the first visit the app works with the network off. *Consequence:* a service worker (`sw.js`) keeps a copy of every file; publishing a new version must change its cache version so installed copies update.
3. **The family is the author.** Every word, picture, sound, sentence, even the app's name can be replaced by the family. The shipped files ("stock") are only a good starting point. *Consequence:* the app always has two layers, the stock files and the family's changes, and one module (`content.js`) combines them.

AI (Google Gemini) was used only **while making** the stock voice and pictures. The running app never talks to any AI service.

## 1.3 How it works, in one picture

```
   Stock files (shipped with the app)            The family's changes (this browser only)
   ─────────────────────────────────             ────────────────────────────────────────
   data/letters.json   words, meanings            IndexedDB database "okkh-v1"
   data/numbers.json   number words               photos, recordings, own words,
   data/ui.json        game sentences             order, default card, settings
   data/spelling.json  spelling parts                        │
   assets/audio/…      stock voices                          │
   assets/img/…        stock pictures                        │
                │                                            │
                └──────────────►  js/content.js  ◄───────────┘
                                  combines both into "cards"
                                        │
                   ┌────────────────────┴───────────────────┐
                   ▼                                        ▼
            index.html (child page)                 settings.html (grown-ups)
            card, menu, games                       changes go back into IndexedDB
```

Two ideas to keep in mind:

- **Stock files are never changed by the app.** A family's change is stored beside them. "Back to stock" is always possible.
- **What the child hears** is always chosen in this order: the family's recording, else the stock recording, else (for words only, and only if switched on) the device's own Bangla text-to-speech voice.

## 1.4 Words you will meet

**Bangla writing** (needed for the spelling and menu features)

| Term | Meaning | Example |
|---|---|---|
| বর্ণ | a letter | ক |
| স্বরবর্ণ | a vowel letter (11 in the app) | অ আ ই … ঔ |
| ব্যঞ্জনবর্ণ | a consonant letter (39 in the app, including ৎ ং ঃ ঁ) | ক খ গ … |
| কার (vowel sign) | the vowel written as a mark attached to a consonant | া in কা is আ-কার |
| হসন্ত | the mark ্ that removes a consonant's vowel | ক্ |
| ফলা | a consonant written in a reduced form under or after another | ্য in ব্য is য-ফলা |
| রেফ | র written as a small stroke on top of the next consonant | র্ম |
| যুক্তবর্ণ | a conjunct: two or more consonants written together | ন্ত, ক্ষ, ঞ্জ |
| বিরামচিহ্ন | punctuation marks | । , ? ! |
| বানান | spelling, said aloud letter by letter | কলা: "ক, ল, আ-কার" |
| letter name | how a letter is called when spelling | ন is "দন্ত্য ন", য় is "অন্তঃস্থ অ" |

**The app**

| Term | Meaning |
|---|---|
| card | one letter or number with a word, a picture and voices. A letter can have many cards. |
| default card | the one card of a letter that the main screen shows first and the games use: always the first card in the letter's list |
| stock | what ships with the app: files in `data/` and `assets/` |
| own / family | what a family added or recorded in their browser |
| clip | one sound file (`.m4a`), for example the word কলা |
| spelling parts | the named pieces of a spelling other than letters: কার, হসন্ত, ফলা, রেফ, the two connectors, punctuation (listed in `data/spelling.json`) |
| connectors | two optional little words used when spelling aloud: "-য়ে" (ক-য়ে ল-ফলা) and "যুক্ত" (ন, ত, যুক্ত) |
| card id | a fixed name for each card, for example `c01-1` (see [4.3](#43-card-ids-and-file-names-the-most-important-rule)) |
| voice studio (কণ্ঠ-স্টুডিও) | the part of settings where a family records everything in one sitting |
| backup | one `.zip` file holding all of a family's changes |

**The tools**

| Term | Meaning |
|---|---|
| static site | a website made only of files; no server-side program. This app is one. |
| service worker | a small script (`sw.js`) the browser runs in the background; it keeps the app's files for offline use |
| IndexedDB | a database inside the browser; this app's family data lives there |
| cache version | the name of the service worker's file store: `RELEASE` (set by hand) plus `CONTENT` (set by `build_data.py`). Changing it makes installed copies download the new files. |
| Python | runs the helper scripts in `scripts/` and the tests |
| Node.js | runs the unit tests |
| ffmpeg | converts and cleans audio files |
| Playwright | drives a real browser for the browser tests |
| Gemini TTS | Google's text-to-speech, used to make the stock voice |
| Cloudflare Workers | the service that serves mahbub.se, and the app at mahbub.se/primer |

---

# Part 2: Getting set up from zero

## 2.1 What you need

| Tool | Needed for | Install (macOS) | Install (Debian/Ubuntu) | Check |
|---|---|---|---|---|
| a modern browser | using the app | Chrome, Safari, Firefox or Edge | | |
| Python 3.10+ | running the app locally, all scripts, browser tests | `brew install python` | `sudo apt install python3` | `python3 --version` |
| ffmpeg | anything that makes or converts sound | `brew install ffmpeg` | `sudo apt install ffmpeg` | `ffmpeg -version` |
| Node.js 18+ | unit tests and the syntax check | `brew install node` | `sudo apt install nodejs` | `node --version` |
| Playwright + Pillow | browser tests and screenshots | `pip install playwright pillow` then `python3 -m playwright install chromium` | same | `python3 -c "import playwright"` |
| git | publishing, version history | `brew install git` | `sudo apt install git` | `git --version` |
| fontTools + brotli | only for downloading the font or redrawing sign glyphs | `pip install fonttools brotli` | same | |
| a Gemini API key | only for making new stock voices | <https://aistudio.google.com/apikey> | | |

Only **a browser and Python** are needed to run the app. Everything else is for changing it.

> **If `pip install` refuses** ("externally managed environment" on newer systems), either use `pip install --user …`, or make a virtual environment once: `python3 -m venv .venv && source .venv/bin/activate`, then `pip install …`.

## 2.2 Get the code

You will have the app either as a **zip** (for example `amar-borno-mala-v7.9.0.zip`) or as a **git repository**.

```bash
# from a zip
unzip amar-borno-mala-v7.9.0.zip          # makes the folder amar-borno-mala/
cd amar-borno-mala

# or from GitHub (if the app has its own repository)
git clone git@github.com:anondo1969/amar-borno-mala.git
cd amar-borno-mala
```

> **Your own pictures, voices and fonts may not be in a zip made elsewhere.** The zips built during development did not contain your final pictures (`assets/img/words/*.webp`), the two landscape paintings (`assets/img/bg/`), the Gemini voice files or the font files. Keep your working folder as the master copy, and copy those folders over when you unpack a new version (see [Part 10](#part-10-making-a-new-version)).

## 2.3 Run it on your computer

The app must be **served**, not opened by double-clicking `index.html`: the microphone, the database and the offline cache only work on `https://` or on `localhost`.

```bash
python3 -m http.server 8000        # or: npm start
```

Open <http://localhost:8000/> in a browser. To stop the server, press **Ctrl+C** in the terminal.

What you should see:

1. **The first time only:** the **welcome page**, at the app's own address (`index.html`, so `/primer/`). It shows the app's card, the first choice **প্রথমবারের মতন এই অ্যাপ পরখ করছি** (the ready-made content), the slate at a glance (a picture of the slate with numbered notes), the banner, the video and the second choice **নিজের মতো সাজাই** (open settings, or restore a backup), then "কীভাবে সাজাবেন" and "যা আলাদা". After a choice, the app (`app.html`) opens; from then on the app's address goes straight to it on that device. Add `?welcome` to the address to see the welcome page anyway ([7.8](#78-the-welcome-page)).
2. **The main screen:** the logo and name at the top left, a gear (settings) at the top right, the card for অ in the middle, and the wooden button **সব বর্ণ ও খেলা** (the menu) below.

> Using a phone on the same Wi-Fi? `http://YOUR-COMPUTER-IP:8000/` opens the app, but without `https` the phone blocks the microphone and the offline cache. Test those features on `localhost` or on the published site.

## 2.4 A ten-minute tour

Do this once; it makes the rest of this runbook concrete.

1. **Tap the picture.** You hear the letter, a short pause, then the word. The letter lights up inside the word.
2. **Tap বানান.** The word is spelled aloud.
3. **Use the arrows** at the picture's edges (or swipe) to go to আ, ই, …
4. **The "আরেকটি শব্দ" button** (two arrows and dots, top right of the card) appears when a letter has more than one card: it shows the letter's other cards.
5. **Open the menu** (সব বর্ণ, সংখ্যা, ছড়া ও খেলা). (If the menu lock is on, hold the button for 2.5 seconds.) On a phone it shows one section at a time; **সব ভাগ** shows all sections as big buttons. The tabs across the top are স্বরবর্ণ, ব্যঞ্জনবর্ণ, ১–৩০, ৩১–১০০, খেলা, and then, for older children, কার, ফলা, যুক্তবর্ণ, বিরামচিহ্ন. A tap on a letter or number goes to its card. A tap in the last four tabs only plays the sound, and the menu stays open. Under each কার, ফলা, রেফ and যুক্তবর্ণ a small **example word** is written, with the part that shows the sign tinted (নদী); it is for a grown-up to read aloud and is not played. **কার্ডে ফিরি** (top left) goes back.
6. **Play a game** from the খেলা section. Try one round: a right answer turns green and says a short praise word; a wrong one turns pink and says a gentle phrase. At the end comes a praise line with the app's own picture (yours, once you have set one in সাজাই). Below every game screen, **অ্যাপ মেনু** (left) opens the menu at its games and **অ্যাপ সেটিংস** (right) opens Settings → খেলা; the logo and the cross go back to the slate.
7. **Tap the logo or the name.** You are back on the main screen, and the app says its name.
8. **Open settings** with the gear. (If the settings lock is on, hold the gear for 2.5 seconds.) Look at the seven sections: সাজাই, কার্ড, ছড়া, কণ্ঠ, খেলা, ব্যাকআপ, স্লেট. At the foot of the page (and of the about page), **অ্যাপ মেনু**, between the other two buttons, opens the slate with its menu open.
9. In **কার্ড**, open the letter ক. You see its cards with their words, meanings, pictures and voices.
10. In **কণ্ঠ**, find **কণ্ঠ-স্টুডিও** (the voice studio) and the section **বানানের চিহ্ন** (all spelling parts).

## 2.5 One-time extras

- **The font.** The app is designed for *Noto Serif Bengali*. Without it, the browser's own Bangla font is used, which works but looks different. To add it:

  ```bash
  pip install fonttools brotli
  python3 scripts/fetch_font.py                       # downloads it into assets/fonts/
  # or, if you downloaded the font family yourself:
  python3 scripts/fetch_font.py --from ~/Downloads/Noto_Serif_Bengali.zip
  ```

- **The browser tests** need Playwright once: `pip install playwright pillow && python3 -m playwright install chromium`.
- **A Gemini key**, only when you will make voices ([Part 5](#part-5-voices)).

---

# Part 3: Inside the app

Read this part when you need to change code, or want to understand why something behaves as it does. For content, voices and publishing you can skip it.

## 3.1 The folder map

```text
amar-borno-mala/
├── index.html              the welcome page, at the app's own address (/primer/): new visitors and search engines
├── app.html                the child's app: card, menu, games
├── settings.html           the grown-ups' page (seven sections)
├── about.html              about the app, for other families
├── welcome.html            forwards old links to index.html
├── text/texts.json         every word the app shows, one section per place in the app (4.11)
├── manifest.webmanifest    makes it installable ("Add to Home Screen")
├── sw.js                   the service worker: offline copies, cache versions
├── _headers                security headers, for hosts that read this file
├── css/                    base.css (colours, slate, blocks, the video) · child.css · settings.css · about.css · welcome.css
├── js/                     the app's code (plain JavaScript modules, no build step)
│   └── settings/           the settings page's sections
├── data/                   letters.json · numbers.json · ui.json · spelling.json · sign-glyphs.json (+ extra-words.json)
├── assets/
│   ├── audio/              letters/ words/ spelling/ numbers/ ui/ signs/   (all .m4a)
│   ├── img/                logo.webp (built-in picture) · words/ (card pictures) · numbers/
│   │                       signs/ (ং ঃ ঁ shapes) · bg/ (desktop landscapes) · frame/ (tablet kantha frame)
│   ├── icons/              app icons for the home screen
│   ├── fonts/              Noto Serif Bengali (.woff2 and .ttf, with its licence)
│   └── guide/              pictures used by the welcome, about and settings pages
├── scripts/                helper programs (Python) for content, voices, glyphs, the share card, export
│   └── fonts/              Poppins, Latin letters only, for the address in the guide picture (not published)
├── tests/                  unit tests (Node), browser tests (Playwright), checks (Python)
├── docs/                   documentation (this runbook first), images/ and screenshots/
├── reference/              the original project report and mockups (history, not used by the app)
├── .github/workflows/      publish-primer.yml: optional automatic publishing
├── build/                  scratch space made by scripts (Gemini clips, takes, backups); never published
├── package.json            short names for common commands (npm test, npm start, …)
├── README.md               the overview, with screenshots
└── CHANGELOG.md            what changed in every version
```

**What a browser actually needs** is only: the five `.html` pages, `manifest.webmanifest`, `sw.js`, and the folders `css/`, `js/`, `data/`, `text/`, `assets/`. `scripts/export_web.py` copies exactly those ([Part 11](#part-11-publishing)).

## 3.2 The pages

| Page | Who | What |
|---|---|---|
| `index.html` | a new visitor, search engines | the welcome page, at the app's own address (`/primer/`): the app's card, the slate at a glance, the banner, the video, the two choices and the about page's sections. Returning visitors are sent on to `app.html`. It carries the app's search and sharing information. ([7.8](#78-the-welcome-page)) |
| `app.html` | the child | the card, the menu, the games. Code starts in `js/main.js`. |
| `settings.html` | grown-ups | everything a family can change. Code starts in `js/settings/page.js`. Sections have addresses: `#identity`, `#cards` (`#cards/c25` opens one letter), `#voices` (`#voices/studio` opens the studio), `#games`, `#backup`, `#slate` (older links to `#tests` and `#display` still work). |
| `about.html` | other families | what the app is and why. Its words are in `text/texts.json`, section `about`; your own "কেন বানানো" and "যিনি বানিয়েছেন" are `why_text_…` and `author_text` there. |
| `welcome.html` | old links | the welcome page's former address: it forwards to `/primer/` (an instant refresh, which search engines treat as a permanent redirect) |

## 3.3 The code, file by file

All code is plain JavaScript modules (`import`/`export`), loaded directly by the browser. There is no build step: edit a file, reload the page. 32 modules, each with one job; `docs/architecture.md` shows how they fit together.

**The pages**

| File | Job |
|---|---|
| `js/main.js` | the app's brain: which card is showing, which of a letter's cards, moving between cards, the menu, the first-visit hand-off, the keyboard, the tablet frame |
| `js/learn.js` | draws the main screen and the menu (built once, then updated in place) |
| `js/quiz.js` / `js/quiz-engine.js` | the game screens, with the menu and settings buttons below them / the game rules (pure, unit-tested) |
| `js/welcome.js` | makes the welcome page work: its buttons (found by `data-action`), and returning visitors on to the app when `js/returning.js` could not |
| `js/returning.js` | read in the welcome page's `<head>`: a returning visitor goes on to the app before the page draws, by a quick mark in `localStorage` |
| `js/about.js` | the family's name and picture on the about page |
| `js/video.js` | a video's poster, and YouTube's player only after "play" (used by the welcome and about pages) |

**Content and storage**

| File | Job |
|---|---|
| `js/content.js` | loads the stock data and combines it with the family's changes into "cards" (the only place the two layers meet); `readFamily()` and `applyFamily()` read the family's state and apply it, for the app and the settings page alike |
| `js/store.js` | the IndexedDB database: reading, writing, upgrading old records |
| `js/card-edit.js` | the rules for editing a letter's cards (add, delete, reorder, set default); pure, unit-tested |
| `js/backup.js` / `js/zip.js` | making and reading backup files / a small, defensive ZIP reader and writer |
| `js/settings-schema.js` | everything a family can change: every setting with its default and allowed values, the checks for anything that comes in, the size settings turned into CSS values, and the game sentences (stock or the family's wording) |

**Bangla, spelling and sound**

| File | Job |
|---|---|
| `js/bn.js` | Bangla text: splitting words, written blocks, the spelling engine (`spellingParts`), the full-letter rule, input checks, and how "বানান" sounds for a word (`spellingPlan`: own recording, built from parts, or the stock clip) |
| `js/spelling.js` | loads `data/spelling.json` (the spelling parts, their groups, the menu's 57 যুক্তবর্ণ with example words) and `data/sign-glyphs.json` (the কার, ফলা, রেফ and হসন্ত shapes) before any module uses them |
| `js/numbers.js` | Bangla digits and the counting drawings (ten-frames and rods) |
| `js/audio.js` | plays every sound, in the right order, and stops a sound when another starts; the device-voice fallback |
| `js/media.js` | photos (decoded, cropped, resized on the device) and recording (level meter, trimming, WAV) |

**The screen**

| File | Job |
|---|---|
| `js/text.js` | loads `text/texts.json` before any screen is drawn; `T('section.key')` gives a text, and HTML elements marked `data-text` are filled in ([4.11](#411-the-apps-texts-texttextsjson)); also `loadJson()` for the files next to the app |
| `js/dom.js` | builds page elements safely (never from HTML text); addresses for the family's own pictures; `brandSrc()` gives the app picture to show (the family's, or the built-in one); `holdButton()`, the long press of a locked settings or menu button |
| `js/icons.js` | the hand-drawn icon set; `fillIcons()` draws the icons a page marks with `data-icon` |
| `js/picture.js` | pictures and letter glyphs on cards |
| `js/messages.js` | errors the app can explain (`AppError`), and their sentences |

**The settings page** (`js/settings/`): `page.js` (the page and its sections), `ui.js` (shared building blocks: rows, recorder, photo picker; and `SECTIONS`, the sections' addresses, names and icons for the side menu and the links to them), `identity.js` (সাজাই, with the steps of কীভাবে সাজাবেন), `cards.js` (কার্ড: the card editor), `rhymes.js` (ছড়া: the list of rhymes in the menu's order; each verse's picture and voice; the family's own rhymes, made, changed and deleted in one editor; the order of all rhymes), `voices.js` (কণ্ঠ), `studio.js` (the voice studio), `games.js` (খেলা), `backup.js` (ব্যাকআপ), `slate.js` (স্লেট).

## 3.4 How the data flows

1. When a page opens, `content.js` loads `data/letters.json`, `numbers.json`, `ui.json` and `spelling.json`.
2. It reads the family's records from IndexedDB (`store.js`).
3. It combines them into cards. For each card it has already decided which picture, which word clip and which spelling clip to use, so the screens never have to merge anything.
4. When a grown-up changes something in settings, the change goes into IndexedDB (`store.updateCard()`), and a message ("changed") tells any open child page to reload its cards.

## 3.5 Where family data is stored

In the browser's **IndexedDB**, database **`okkh-v1`** (the name comes from an early version), schema version **2**.

| Store | Key | Holds |
|---|---|---|
| `cards` | a card id: `v01`, `c25`, `n020`, `r01-03`, `u01` | a letter's own voice; per word: own text, meaning, picture, word and spelling recordings; the family's own words; the order; the default card; deleted stock cards. A number's own word, picture and voice. A verse of the app's rhymes (`r01-03`): its own picture and voice. A rhyme of the family's own (`u01`, from 8.12): its name, writer, when it was made, and its cards, each with its lines, voice and picture (a card's id is its place: `u01-02`). |
| `meta` | a name | `settings`, `branding` (the app's name, sizes, main picture, name voice), `uiAudio` (recordings of game sentences and spelling parts), `uiText` (the family's wording of game sentences), `tallies`, whether the first launch is done |

You can look inside: open the page, then the browser's developer tools → **Application** (Chrome) or **Storage** (Firefox) → **IndexedDB** → `okkh-v1`.

## 3.6 What plays when

| Action | What you hear |
|---|---|
| tap the picture or the word | the letter's name, a short pause, the word |
| tap the big letter | the letter's name |
| বানান | the word's spelling |
| a tile in the কার, ফলা, বিরামচিহ্ন menus | that part's name |
| a tile in the যুক্তবর্ণ menu | its spelling: "ক, দন্ত্য ত, যুক্ত" |
| logo or name | the app's name |
| a game question | the prompt (first question), then the letter or number; the picture game shows a picture, and so does the counting game (the number's picture: the child counts the things in it). In the counting game the picture fills the slate, shown whole, with nothing around it; its sentence and the right and wrong words show briefly over the picture's foot and fade, and "আবার শুনি" at the top says the sentence again |
| the counting game, **ছবিতে গুনে সংখ্যা মেলাই** | first one of ten **স্তর** (স্তর ১: ১–১০ … স্তর ১০: ৯১–১০০) or **চূড়ান্ত**, the final test with every number from ১ to ১০০ (last in the grid, the whole width, best played at the end; same rules), then **সহজ**: two neighbouring numbers, the smaller first (৪, ৫), a different pair each time unless a number has only one; or **কঠিন**: five of the level's numbers, mixed up, the ones offered least so far first. Questions are dealt like cards, so no number comes back before all ten have come. Everything else (green, pink, the glow, praise, the end) is as in every game |
| the listening number game, **শুনে সংখ্যা খুঁজি** | exactly the counting game's levels and answers, by ear: one of ten **স্তর** or **চূড়ান্ত**, then **সহজ** (two neighbouring numbers, the smaller first) or **কঠিন** (five of the level's numbers). The number is said, not shown |
| the consonant games, **শুনে ব্যঞ্জনবর্ণ খুঁজি** and **ছবি–শব্দ মিলাই: ব্যঞ্জনবর্ণ** | first one of nine **স্তর**, each a row of the chart, of different sizes on purpose: ১ ক খ গ ঘ ঙ, ২ চ ছ জ ঝ ঞ, ৩ ট ঠ ড ঢ ণ, ৪ ত থ দ ধ ন, ৫ প ফ ব ভ ম, ৬ য র ল, ৭ শ ষ স হ, ৮ ড় ঢ় য়, ৯ ৎ ং ঃ ঁ; or **চূড়ান্ত**, the hard final level with all 39. No সহজ or কঠিন: the level starts the game. স্তর ১–৯ offer three letters (or words) of the level each time, or as many as **বর্ণের খেলায় প্রত্যেকবার কয়টি করে অপশন থাকবে?** says, never more than the level has (য র ল and ড় ঢ় য় always all three); চূড়ান্ত offers five from all 39, mixed, and in the listening game no letters that sound alike (জ/য, ন/ণ, শ/ষ/স) unless a setting allows them. The letters offered least so far in the round come first. Questions per round: as in every listening or picture game |
| the vowel games, **শুনে স্বরবর্ণ খুঁজি** and **ছবি–শব্দ মিলাই: স্বরবর্ণ** | **সহজ**: pairs (অ–আ, ই–ঈ, উ–ঊ, এ–ঐ, ও–ঔ; ঋ with one other vowel). **কঠিন**: the two groups অ আ ই ঈ উ and ঊ ঋ এ ঐ ও ঔ, three of the answer's group each time (or as many as **বর্ণের খেলায় প্রত্যেকবার কয়টি করে অপশন থাকবে?** says; ৬ shows the whole group) |
| a **right** answer (every game) | the tile turns **green**, one of the 15 **right words** (a chime until they are recorded). The words come from a shuffle bag: in one game all 15 come before any repeats, and never the same one twice in a row |
| a **wrong** answer (every game) | the tile turns **pink** and stays pink (a setting lets it fade), one of the 15 **wrong phrases** from their own shuffle bag (a soft tone until they are recorded); pressing a pink tile again says a different phrase each time; in listening games the answer's picture appears, big, as a hint; after two wrong tries the right tile glows. Settings can switch off the hint picture and the glow (then the right tile never glows until it is pressed) |
| the end of a game | one of the 10 **end-of-game sentences**, with a big picture; all ten come, game after game (even across visits), before any repeats |

For **every** sound the app uses this order:

1. the family's own recording;
2. the stock clip in `assets/audio/`;
3. only for words and changed sentences, and only if the switch "ডিভাইসের বাংলা কণ্ঠ" is on: the device's own Bangla voice. Only voices that run on the device are used, never an online one. These can sound robotic, which is why a missing clip should be filled ([Part 5](#part-5-voices)). The right and wrong words never use the device voice: after every tap it would be slow.

Spelling has its own decision, explained in [Part 6](#part-6-spelling-বানান-in-depth).

## 3.7 Offline: the service worker

`sw.js` keeps a copy of the app in the browser:

- **On install:** it copies the pages, code and styles, and, by reading the data files, every stock picture and clip. It then copies the spelling-part clips and optional files (fonts, frame, landscapes) one by one, so a missing optional file never blocks it.
- **Pages** are fetched **network first**, so a new version arrives when online; offline, the saved copy is used.
- **Everything else** is **cache first**: fast, and offline-safe.
- **Its store has a version:** `VERSION = RELEASE + CONTENT`.
  - `RELEASE` (for example `amar-borno-mala-7.9.0`) is changed **by hand** when code changes.
  - `CONTENT` (a short hash) is changed **automatically** by `scripts/build_data.py` whenever the data, the texts or any file in `assets/` changes (card pictures, sounds, the desktop paintings, the tablet frame, icons, fonts), even a file replaced under the same name.

  A new version means installed copies download everything again and drop the old copy.
- **Hosts with "pretty URLs"** (Cloudflare: `settings.html` becomes `settings`): the worker stores clean copies of redirected pages, and offline it also looks for `settings.html` when asked for `settings`.

## 3.8 Rules the code always follows

- **No text is ever inserted as HTML.** Words from families or backups are set with `textContent` only (`js/dom.js`). A strict security policy (CSP) with Trusted Types makes any mistake fail loudly.
- **Screens are built once and updated in place,** so taps and animations stay smooth.
- **Highlights cover a whole written block** (চাঁ in চাঁদ), because colouring part of a Bangla cluster is unreliable.
- **Pure logic lives in pure modules** (`quiz-engine.js`, `card-edit.js`, `spelling.js`, `bn.js`, `content.js`, `settings-schema.js`), so the unit tests can check it without a browser.

## 3.9 Screens and layouts

The same three pieces everywhere: a small **top bar**, the **card**, the **menu button**. The picture is always as large as the screen allows without scrolling.

| Screen | Layout | Around the card |
|---|---|---|
| phone, upright | letter, picture (full card width), word | plain background |
| phone or tablet, sideways | picture on the left, letter and word on the right | plain background |
| tablet (touch; at least 700 px one way and 480 px the other, upright or sideways) | as upright phone, bigger; sideways like a sideways phone | a Nakshi Kantha frame (`assets/img/frame/`) |
| desktop (mouse, 1024 px wide or more) | the card stays upright in the middle | two landscape paintings (`assets/img/bg/left-1080.webp`, `right-1080.webp`) on the paper colour `#EFE7D2` |

| Phone, upright | Phone, sideways | Tablet, sideways |
|:---:|:---:|:---:|
| ![The চাঁদ card on a phone held upright](images/phone-portrait.jpg) | ![The বাঘ card on a phone held sideways](images/phone-sideways.jpg) | ![The অজগর card on a tablet held sideways, in the kantha frame](images/tablet-sideways.jpg) |

| iPad, upright | Computer |
|:---:|:---:|
| ![The অজগর card on an iPad held upright, in the kantha frame](images/ipad-portrait.jpg) | ![The মা card on a computer, between the landscape paintings](images/desktop.jpg) |

Protections for small hands: a second tap within a quarter second of a card change is ignored; long, slow taps still count; the arrows are big.

**The card's sizes** (upright screens): the letter and the word take the height they need (the letter at most 45 % of it, the word at most 22 %), and the picture gets the rest, at most the card's width. Held sideways, the card keeps a thin edge below its wooden frame, so the whole frame stays on screen on every phone. A safety net checks after every draw, resize and return to the page that the card is really on screen; if it is not (a browser quirk), the page uses the standard letter and word sizes, so a child never sees an empty screen. So when a family makes the letter or the word bigger (Settings → স্লেট), the picture gets smaller, and the other way round. The logo and the app's name have fixed sizes. The numbers behind this are the card's tuning knobs ([8.6](#86-tuning-the-sizes)).

**The menu** never scrolls sideways: on wide screens its section buttons wrap into rows; on phones and short sideways screens it shows one level at a time (all sections as big buttons, or one section with **সব ভাগ** above it).

**The games** fill the screen exactly, upright or sideways, with nothing to scroll: the question (sound button or picture) on one side, the answer tiles on the other, every size a share of the space.

---

# Part 4: Content: letters, words, numbers, pictures

## 4.1 The content files

| File | What it holds | Edit by hand? |
|---|---|---|
| `data/letters.json` | the 50 letters, each with its name, its voice, and its cards (word, meaning, picture, voices, spelling text) | **yes: this is the source of all words.** Then run `build_data.py`. |
| `data/numbers.json` | ০ to ১০০: numeral, number word, voice, picture | the number words, if needed. Then run `build_data.py`. |
| `data/rhymes.json` | the rhymes (ছড়া): each with its title, author and verses (the lines as printed, one card per verse), and each verse's picture, its small copy, its size and its voice | **with `scripts/rhymes.py`** ([4.7b](#47b-rhymes-ছড়া), [rhymes.md](rhymes.md)); a typo in a line can be fixed by hand, then run `build_data.py` |
| `data/files.json` | every file in `assets/` with a fingerprint of its content, so an update downloads only what changed | no: written by `build_data.py` |
| `data/ui.json` | the five game sentences (prompts) and the praise lines | yes (or with `gemini_add.py`) |
| `data/spelling.json` | the spelling parts: কার, হসন্ত, ফলা, রেফ, connectors, punctuation | rarely (see [4.9](#49-the-spelling-parts-dataspellingjson)) |
| `data/sign-glyphs.json` | the shapes of কার, ফলা, রেফ and হসন্ত drawn on their own | no: made by `scripts/make_sign_glyphs.py` ([6.6](#66-the-sign-shapes-no-dotted-circles)) |
| `data/extra-words.json` | optional: words waiting to be added (used by `gemini_add.py`) | optional; `build_data.py` copies them into `letters.json` once, after which the file can be deleted |

**Rule of thumb:** after editing any data file, or adding or replacing any picture or sound, run

```bash
python3 scripts/build_data.py
```

It fills in everything that can be worked out (paths, spelling texts, new ids), checks the content, and gives the offline cache a new version.

## 4.2 `data/letters.json`, explained

It is a list of 50 letters. One letter, shortened:

```json
{
  "id": "v02",                              // the letter's fixed id (v01–v11 vowels, c01–c39 consonants)
  "part": "vowel",                          // vowel or consonant
  "group": "স্বরবর্ণ",
  "letter": "আ",                             // the letter itself
  "name": "স্বরে আ",                          // what the voice says for this letter, also used in spellings
  "audio": "assets/audio/letters/v02.m4a",  // the letter's voice (filled in by build_data.py)
  "words": [                                // the letter's cards, in order; the FIRST is the default
    {
      "id": "v02-1",                        // the card's fixed id (filled in if missing)
      "word": "আম",                          // the word the child sees
      "meaning": "mango",                   // a note for grown-ups (English or Bangla)
      "image": "assets/img/words/v02.webp", // the picture (filled in by build_data.py)
      "audio": "assets/audio/words/v02.m4a",        // the word's voice (filled in)
      "spelling": "assets/audio/spelling/v02.m4a",  // the spelling's voice (filled in)
      "spellingText": "স্বরে আ, ম"           // what the spelling voice says (filled in, from the word): the spoken names, like হ্রস্ব ই-কার; never "যুক্ত", since the ready-made spelling plays only with connectors off
    }
  ]
}
```

(JSON itself allows no comments; they are only here to explain.) Some cards also have a `"note"`: a remark shown to grown-ups in the card editor, for example why a word is unusual.

**What you write by hand:** `word`, `meaning`, `note`, and the **order** of cards. Everything else is filled in by `build_data.py`. The paths are filled in only when the file exists; a card without a picture shows the app's picture (the built-in one, or the family's own once they set one) (`assets/img/logo.webp`) and is marked `"placeholder": true`.

## 4.3 Card ids and file names: the most important rule

Every card has a **fixed id**, and every file of a card is **named after its id, never after its position**. This is what lets you reorder cards without breaking anything.

| Card id | What it is | Its files |
|---|---|---|
| `c01` | the letter ক | `assets/audio/letters/c01.m4a` |
| `c01-1` | ক's first stock card (কলা) | `words/c01.m4a`, `spelling/c01.m4a`, `img/words/c01.webp` (the `-1` is dropped; `c01-1.*` also works) |
| `c01-2` | ক's second card (কলম) | `words/c01-2.m4a`, `spelling/c01-2.m4a`, `img/words/c01-2.webp` |
| `c01-3` | a card you added | `…/c01-3.*` |
| `n018` | the number ১৮ | `assets/audio/numbers/018.m4a`, `assets/img/numbers/018.webp` |

- **Letter ids:** `v01`–`v11` for the vowels (অ … ঔ), `c01`–`c39` for the consonants (ক … ঁ, including ৎ ং ঃ ঁ).
- **Pictures** may be `.webp`, `.png`, `.jpg`, `.jpeg` or `.svg`. If two exist for the same card, `.svg` wins, then `.png`.
- **Cards a family adds inside the app** get ids like `c25-u1`. They live only in that browser and in its backups, never in the files.

## 4.4 Add a new word, step by step

Example: add **কাক** (crow) as a new card for ক.

1. **Open `data/letters.json`** in a text editor, and find the letter ক (`"letter": "ক"`, id `c01`).
2. **Add the card** at the end of its `"words"` list. Only the word and the meaning are needed:

   ```json
   { "word": "কাক", "meaning": "crow" }
   ```

   Mind the comma between cards. To make it the default, put it first in the list instead.
3. **Run the builder:**

   ```bash
   python3 scripts/build_data.py
   ```

   It gives the card the next free id (here `c01-3`), writes its spelling text ("ক, আ-কার, ক"), and fills in whatever files exist. It warns if the word does not contain its letter in full form.
4. **Add its picture:** save it as `assets/img/words/c01-3.webp` (see [4.6](#46-pictures) for size and format).
5. **Add its voices:** the word clip `assets/audio/words/c01-3.m4a` and the spelling clip `assets/audio/spelling/c01-3.m4a`. The quickest ways ([Part 5](#part-5-voices)):
   - Gemini: `python3 scripts/gemini_voice.py generate --only words,spelling`, then `install`. It makes only what is missing.
   - Or make takes and pick: put `কাক` and `ক, আ-কার, ক` in `scripts/tts_takes.py`, run it, and copy the best takes to those two names.
   - Or leave it: the spelling is then built from the letter and part voices, and the word falls back to the device voice (if switched on).
6. **Run the builder again,** so the new files are wired in and the cache version changes: `python3 scripts/build_data.py`.
7. **Check it:** start the app (`python3 -m http.server 8000`), open ক, and use "আরেকটি শব্দ" to reach কাক. Tap it and tap বানান.

> **The one-command alternative:** `python3 scripts/gemini_add.py word ক কাক --meaning crow --image ~/Pictures/crow.png`. It adds the word (through `data/extra-words.json`), copies the picture to the right name, and makes both clips in the same Gemini voice. Then run `python3 scripts/build_data.py`.

## 4.5 Change, reorder or remove words

- **Change a word:** edit `"word"`, then run `build_data.py`. The spelling text is rewritten. **The old voice clips still say the old word:** replace `words/<id>.m4a` and `spelling/<id>.m4a` (Gemini `generate --redo 'words/c01-2' --redo 'spelling/c01-2'`, or takes).
- **Change the default:** move the card to the first place in its `"words"` list. This is the default for new families; a family can choose its own in settings. The ids keep their numbers when you move cards (`c10-2` may come before `c10-1`), and any card can still be chosen as the default in settings.
- **Reorder:** move the cards in the list. The ids and files stay, so nothing breaks.
- **Remove a card:** delete its object from the list, and, if you like, its files. Run `build_data.py`.
- **Change a letter's name** (what the voice says, for example "উঙ"): edit `"name"`, then remake `letters/<id>.m4a`. The spelling texts that use this name are rewritten by `build_data.py`; their clips must be remade too.

## 4.6 Pictures

- **Format:** WebP is best (small). PNG, JPEG and SVG also work.
- **Shape and size:** square, **1080 × 1080 px** (the stock pictures are 1080 × 1080 WebP, a few hundred KB each). Pictures are shown whole, never cropped, so other shapes work but leave margins.
- **Name:** exactly the card's file name ([4.3](#43-card-ids-and-file-names-the-most-important-rule)): `assets/img/words/c01-3.webp`.
- **Convert and resize** a picture to 1080 px WebP, either with Pillow (Python):

  ```bash
  pip install pillow
  python3 - <<'PY'
  from PIL import Image
  im = Image.open("/path/to/picture.png").convert("RGB")
  im.thumbnail((1080, 1080))                                   # keeps the shape, at most 1080 px
  im.save("assets/img/words/c01-3.webp", quality=82, method=6)
  PY
  ```

  or with Google's `cwebp` (`brew install webp`): `cwebp -q 82 -resize 1080 0 picture.png -o assets/img/words/c01-3.webp`.
- **After adding pictures,** run `build_data.py`. It updates `assets/img/words/README.md`, a checklist of every expected file name with the ones already there.
- **The built-in picture** (`assets/img/logo.webp`, the watercolour child) shows for every card without a picture. It is also the app's default logo. Once a family gives the app its own picture (Settings → সাজাই), that one shows instead, for those cards and at the end of every game.

## 4.7 Numbers

- `data/numbers.json` has one entry per number: `{"id": "n018", "n": 18, "numeral": "১৮", "word": "আঠারো", "audio": "assets/audio/numbers/018.m4a"}` (and `"image"` when a picture exists).
- **Number words** follow Bangladeshi schoolbook forms (for example একশত for ১০০). To change one, edit `"word"`, run `build_data.py`, and remake its clip `numbers/NNN.m4a`.
- **Pictures:** every number has one, `assets/img/numbers/000.webp` … `100.webp`: 1080 × 1080 WebP of about 150 KB, showing exactly as many things as the number (১৮ shows eighteen of something). `build_data.py` finds them by name and writes their paths into `"image"`. A number without a picture falls back to the app's chalk drawing: ten-frames for ১–৩০, rods of ten plus units for ৩১–১০০. A family's own photo (Settings → কার্ড) wins over both. To replace a picture, keep its name; the offline version updates by itself.
- **০ (শূন্য)** is the first card of সংখ্যা ০–৩০ (`n000`; ০–৩০ in Settings → কার্ড too), on a row of its own in the menu, so the rows stay ১–৫, ৬–১০ … (১–১০ … on a wider screen); its card counts ০ / ৩০, and ১ still counts ১ / ৩০. Its picture (`000.webp`) is the river of ১ without the boat: no boat is zero, one boat is one. It is a card only: the games never ask for it or offer it (`poolFor` in `js/quiz-engine.js`), so their texts still say ১–৩০ and ১ থেকে ১০০. The number list page shows it first: ০ to ১০০.
- **The sound of ০ is a placeholder for now:** `assets/audio/numbers/000.m4a` is a copy of the rhymes' chime (`assets/rhymes/placeholder.m4a`). To give it its voice, put the recording in its place under the same name (`gemini_voice.py` and `tts_takes.py` suggest that name for শূন্য), then run `build_data.py`.

## 4.7b Rhymes (ছড়া)

Rhymes are added, changed and removed with one command, `scripts/rhymes.py`; the full guide is [rhymes.md](rhymes.md). In short:

```bash
python3 scripts/rhymes.py new ~/rhymes/khoka      # a folder with a poem.txt to fill in; put the pictures 1.png, 2.png … next to it
python3 scripts/rhymes.py add ~/rhymes/khoka      # converts everything, writes data/rhymes.json, runs build_data.py
python3 scripts/rhymes.py list                    # also: update, move, remove, check
```

- `data/rhymes.json` lists the rhymes in menu order: title, author and verses (one card each). Each rhyme's files are in one folder named by its id: `assets/rhymes/r01/r01-03.webp` (the picture, at its own resolution), `r01-03.thumb.webp` (a small copy for the menu and the settings) and `r01-03.m4a` (the voice, if any).
- A verse without a voice plays `assets/rhymes/placeholder.m4a`, a short chime. The verses of বোম্বাগড়ের রাজা do, until their readings are recorded ([rhymes.md, 7](rhymes.md#7-the-voices)).
- The text is never changed in the app: families can change only a verse's picture and voice (Settings → ছড়া). The app's rhymes can never be deleted in the app; a family can only move them in the menu.
- A removed rhyme leaves a marker in `data/rhymes.json`, so its id is never given again.
- **A family's own rhymes** (from 8.12) are not files: they are made in Settings → ছড়া → নতুন ছড়া বানাই and kept on the device (and in its backups) as records `u01`, `u02` … ([7.2](#72-the-seven-sections)). A card of theirs without a picture of its own shows `assets/rhymes/own-rhyme.webp` (1200 × 1500, 4:5 like most rhyme pictures) and, on the menu's tiles, `assets/rhymes/own-rhyme.thumb.webp` (320 × 400). To change that picture, replace both files under the same names (WebP), then run `build_data.py`, so installed copies fetch them.
- **The order** of all rhymes in the menu, the app's and the family's own, is the setting `rhymeOrder` ([14.3](#143-all-settings)). Without it, the app's rhymes come in the order of `data/rhymes.json`, then the family's own as they were made.

## 4.8 Game words and sentences (`data/ui.json`)

`data/ui.json` holds what the games say, as four parts:

| Part | How many | When it is said | Stock clips |
|---|---|---|---|
| `prompts` | `listen-touch`, `spell`, `again` (and `well-done`, `try-again`, kept as fallbacks) | the start of a listening game; the start of the picture game; after "আবার শুনি". The counting game's prompt, `count` ("ছবিতে গুনে দেখো, তারপর ঠিক সংখ্যাটা বেছে নাও!"), has its words in `text/texts.json` (`app.chhobite_gune_dekho_taropor`) and needs no line here | `assets/audio/ui/<key>.m4a` |
| `right` | 15 | after each right answer, one at random | `assets/audio/ui/right-1.m4a` … `right-15.m4a` |
| `wrong` | 15 | after each wrong answer, one at random | `assets/audio/ui/wrong-1.m4a` … `wrong-15.m4a` |
| `praise` | 10 | at the end of a game, one at random | `assets/audio/ui/praise-1.m4a` … `praise-10.m4a` |

Each item of the three lists is `{ "id": "right-3", "text": "বাহ!", "audio": "assets/audio/ui/right-3.m4a" }`.

**The texts that ship are placeholders:** sensible, but meant to be replaced. To change them:

1. Edit the texts in `data/ui.json` (keep the ids and the number of items).
2. Make their clips, for example with `scripts/gemini_batch.py` ([5.10](#510-route-e-many-clips-by-category-gemini_batchpy)): a `[right]` list of 15 lines gives `right-01.m4a` … `right-15.m4a`, to be renamed `assets/audio/ui/right-1.m4a` … `right-15.m4a`; likewise `[wrong]` → `wrong-N.m4a` and `[end]` → `praise-N.m4a`.
3. Run `python3 scripts/build_data.py`.

Until a clip exists, a right answer plays a short chime and a wrong one a soft tone. A family can also reword and record every item in Settings → কণ্ঠ, without touching the files.

The app's own name has a separate clip: `assets/audio/ui/app-name.m4a` (it says "আমার বর্ণমালা").

## 4.9 The spelling parts (`data/spelling.json`)

A list of 36 parts: 10 কার, হসন্ত, 7 ফলা, রেফ, the connectors "-য়ে" and "যুক্ত", and 15 punctuation marks. Each has:

- `key`: the file name, `assets/audio/signs/<key>.m4a`;
- `group`: `kar`, `hasanta`, `phola`, `reph`, `connector` or `punct`;
- `chars`: the characters it stands for;
- `label`: how it is written in spelling texts and in settings, for example "ই-কার";
- `speak`: what its stock clip says, for example "হ্রস্ব ই-কার";
- `example` (কার, ফলা and রেফ only): a word shown small under the sign in the menu, for example নদী for ঈ-কার. It must contain the sign (a unit test checks).

The menu's যুক্তবর্ণ and their example words (ছক্কা, ডাক্তার, শিক্ষক, …) are `conjuncts` in the same file, and the groups' names (কার-চিহ্ন, ফলা, …) are `groups`. The unit test checks that every example contains its part.

`data/spelling.json` is the only place for all of this: there is no copy in the code. Then make the clips for any new or renamed part (Part 5).

## 4.10 What `build_data.py` does and tells you

```bash
python3 scripts/build_data.py
```

**What it does:**

- Reads `data/letters.json` and keeps your words, meanings, notes and order. Only if the file does not exist does it create one from a built-in list.
- Gives new cards an id: the next free `cNN-N`.
- Copies any words from `data/extra-words.json` in, once.
- Writes every card's spelling text from its word, without connectors ([Part 6](#part-6-spelling-বানান-in-depth)).
- Finds each card's picture, word clip and spelling clip by the card's id, and writes their paths; it does the same for letters and numbers.
- Refreshes `assets/img/words/README.md` (the picture checklist).
- Writes the list pages (`bangla-alphabet-list/`, `bangla-number-list/`, `bangla-rhyme-list/`) and `sitemap.xml`: every card as a plain page, for search engines ([8.5](#85-the-share-card-and-the-crawl-information)). Do not edit them by hand.
- Computes the content hash and writes it into `sw.js` as `CONTENT`, so installed copies update.

**What it prints:**

```text
card pictures: 94 found, 0 showing the built-in picture (list: assets/img/words/README.md); number pictures: 0
cards with a voice: 100; waiting for one: 0
cards with a spelling voice: 100; spelled from letter and sign names: 0
list pages (scripts/catalogue.py): bangla-alphabet-list/ (98 pictures); bangla-number-list/ (100 pictures); bangla-rhyme-list/ (52 pictures); sitemap.xml (5 pages, 266 pictures)
offline cache version: 3f9c2a71d0
```

**Warnings to act on:**
- *"these cards do not contain their letter in full form"*: a word does not contain its own letter, or contains it only as a কার, ফলা or রেফ (for example প্রজাপতি under র). Fix the word or move it to the right letter.
- *Counts that look wrong*: check the file names against [4.3](#43-card-ids-and-file-names-the-most-important-rule).


## 4.11 The app's texts (`text/texts.json`)

Every word the app shows, except what a family can change, is in one file, `text/texts.json`, in one section per place in the app (`card-and-menu`, `games`, `settings-cards`, `about`, …). The code only names the texts, so changing a word never means touching code. `text/README.md` lists the sections.

1. **Find** the words, for example with your editor's search, and change only the part after the colon: `"kard_jog_kori": "কার্ড যোগ করি"`. The key (Bangla in Latin letters) is how the code finds the text: leave it.
2. **Keep** every `{placeholder}` (the app fills it in) and use the curly quotes “ ” inside a text. `**words**` are shown bold.
3. **Look:** reload the page.
4. **Publish** as usual. The publishing workflow runs `build_data.py`, which includes the texts in the offline version, so phones fetch the new words. Without the workflow, run `python3 scripts/build_data.py` before publishing.

`npm test` checks that every text the code or a page asks for exists, that no placeholder is lost, that nothing in the file is left unused, and that no display text has crept into the code.

Elsewhere, on purpose:
- words families change: `data/ui.json`, and Settings;
- card and number words: `data/letters.json`, `data/numbers.json`;
- the spelling parts' names, their examples and the menu's যুক্তবর্ণ: `data/spelling.json` (4.9);
- a few messages that must show when scripts cannot run (in `app.html`, and "খোলা হচ্ছে…" in `settings.html`), and the pages' titles in their `<head>`.

---

# Part 5: Voices

## 5.1 Where sounds come from

| Source | Made with | Lives in | Who hears it |
|---|---|---|---|
| **stock voice** | Google Gemini TTS: a designed, soft Bangladeshi female voice (`scripts/gemini_voice.py`) | `assets/audio/` | everyone, unless replaced |
| **family recordings** | the app itself: settings, card editor or voice studio | that browser (IndexedDB), and its backups | that family |
| **device voice** | the phone's or computer's own Bangla text-to-speech | nowhere (spoken live) | only when a word or changed sentence has no clip, and the switch is on |
| older stock voices | eSpeak placeholders (`build_audio.py`) or other neural voices (`make_voice.py`) | `assets/audio/` | replaced by Gemini; kept as options |

Order of use: family recording → stock clip → device voice ([3.6](#36-what-plays-when)).

## 5.2 The audio standard

Every stock clip is:

- **`.m4a` (AAC)**, **mono**, **24 kHz**, **64 kb/s**;
- **trimmed** at the quiet ends, with a little silence added back before and after;
- **loudness-evened** to about −18 LUFS, so no clip is suddenly loud or quiet.

The scripts do this for you with ffmpeg. If you make a clip another way, convert it the same way:

```bash
ffmpeg -i input.wav -af "silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.05,areverse,silenceremove=start_periods=1:start_threshold=-60dB:start_silence=0.25,areverse,adelay=60,apad=pad_dur=0.15,loudnorm=I=-18:TP=-2:LRA=7" -ac 1 -ar 24000 -c:a aac -b:a 64k output.m4a
```

## 5.3 Where each clip goes

| Folder in `assets/audio/` | Files | Example |
|---|---|---|
| `letters/` | one per letter: `v01`–`v11`, `c01`–`c39` | `c01.m4a` says "ক" |
| `words/` | one per card, named by card id ([4.3](#43-card-ids-and-file-names-the-most-important-rule)) | `c01.m4a` কলা, `c01-2.m4a` কলম |
| `spelling/` | one per card, same names as `words/` | `c01.m4a` "ক, ল, আ-কার" |
| `numbers/` | `001`–`100` | `018.m4a` আঠারো |
| `ui/` | `listen-touch`, `spell`, `well-done`, `try-again`, `again`, `praise-1`…, `app-name`, and `count` (the counting game's prompt: still to be made, see below) | |
| `signs/` | one per spelling part, by its `key` in `data/spelling.json` | `aa.m4a` আ-কার, `ja-phola.m4a`, `reph.m4a`, `ye.m4a`, `jukto.m4a`, `dari.m4a` |

**The counting game's prompt, `assets/audio/ui/count.m4a`, is not recorded yet.** Until it is, the game shows its sentence and the device's Bangla voice reads it where there is one (or a family's own recording, Settings → কণ্ঠ → খেলার অন্য কথা). To make the stock clip, say "ছবিতে গুনে দেখো, তারপর ঠিক সংখ্যাটা বেছে নাও!" with any of the usual routes: `tts_takes.py` (Gemini, a few takes to pick from), `gemini_batch.py` under `[prompt]`, or a family recording made the stock voice with `voice_from_backup.py`. Save it as `assets/audio/ui/count.m4a`; the offline copy picks it up by itself, and no code changes.

After adding or replacing clips by hand, run `python3 scripts/build_data.py`.

## 5.4 Route A: the whole stock voice with Gemini

Use this to make or remake **many** clips in one consistent voice. The full reference is `docs/gemini-voice.md`; this is the path that works.

**Before you start** (once):

1. Get an API key at <https://aistudio.google.com/apikey> (**Create API key**; a free project works). Keep it private: never put it in a file of the app or in git.
2. In the terminal you will use:

   ```bash
   export GEMINI_API_KEY="YOUR-KEY"        # macOS/Linux. Windows PowerShell: $env:GEMINI_API_KEY = "YOUR-KEY"
   ```

3. You need Python 3.10+ and ffmpeg. No Python packages.

**The steps:**

```bash
# 1. Design three voices (teacher, mother, older sister), all soft Bangladeshi women. Listen to the samples it makes.
python3 scripts/gemini_voice.py design
python3 scripts/gemini_voice.py voices              # lists your designed voices and prebuilt ones

# 2. Choose one voice for everything (by its number from `design`, or by name or id).
python3 scripts/gemini_voice.py use 1

# 3. See what would be sent, without sending (optional).
python3 scripts/gemini_voice.py generate --dry-run 3

# 4. Make the clips. Several clips go in one request, about 40 requests for the whole app.
python3 scripts/gemini_voice.py generate
#    only some sets:   --only letters,words,spelling,numbers,ui,signs
#    wait out the daily limit instead of stopping:   --wait

# 5. Check what is made, and which clips have an odd length (worth a listen).
python3 scripts/gemini_voice.py status

# 6. Remake particular clips (patterns are folder/name, * allowed).
python3 scripts/gemini_voice.py generate --redo 'letters/c05' --redo 'words/c10*'

# 7. Put them into the app. It first backs up assets/audio/ to build/audio-backup-DATE/.
python3 scripts/gemini_voice.py install
#    a little slower for small children:  install --tempo 0.9
```

**Good to know:**

- **The model** is `gemini-3.8-flash-tts`. The choice of voice and model is remembered in `build/gemini/state.json`, together with every clip made and the exact text it said. **If a text changes** (say, a spelling), `generate` remakes only that clip.
- **The daily limit.** Tier 1 allows **100 requests a day** for this model. `generate` stops cleanly at the limit and tells you when it resets. Run the same command again after that and it continues. Nothing finished is lost; Ctrl+C is safe too.
- **Where new clips wait:** in `build/gemini/raw/`, until `install`. So you can listen first.
- **What `install` does:**
  1. backs up the current audio;
  2. cleans every clip (see [5.2](#52-the-audio-standard)) and writes it into `assets/audio/`;
  3. rebuilds `data/letters.json`;
  4. changes the cache version.

  It ends with a table of what the app will play, and a ✗ for anything missing.
- **Undo `install`:** copy the backup folder back over `assets/audio/`, then run `python3 scripts/build_data.py`.
- **Listen especially to** ঋ, ঙ (উঙ), ঞ (ইঞ), ৎ (খণ্ড ত), অনুস্বার, বিসর্গ, চন্দ্রবিন্দু, and a few spellings. A clip that stays odd can be fixed with takes ([5.6](#56-route-c-fix-single-clips-with-takes-listen-and-pick)) or recorded in the studio.
- **Test the whole pipeline without a key:** `python3 tests/voice_pipeline.py` (tones instead of speech, on a copy of the app).

## 5.5 Route B: add words or sentences later, in the same voice

```bash
python3 scripts/gemini_add.py word ক কাক --meaning crow --image ~/Pictures/crow.png
python3 scripts/gemini_add.py words my-words.csv          # columns: letter,word,meaning[,image,note]
python3 scripts/gemini_add.py prompt well-done "সাবাশ! খুব ভালো হয়েছে!"
python3 scripts/gemini_add.py praise "দারুণ খেলেছ!" "তুমি তো একদম পাকা খেলোয়াড়!"
python3 scripts/gemini_add.py list                       # what you added
python3 scripts/gemini_add.py remove c01-3               # a word you added, or praise-2
```

- **What it does:** each word gets its word clip and its spelling clip in the remembered voice.
- **`--no-audio`:** adds the word now; voice it later with `gemini_voice.py generate --only words,spelling`.
- **Afterwards:** run `python3 scripts/build_data.py`.

## 5.6 Route C: fix single clips with takes (listen and pick)

For a handful of clips that sound unclear (for example a final ম in আম, or ব in ডাব), use `scripts/tts_takes.py`. It is standalone: it does not touch the app's files.

1. **Put your texts** in the `LINES` list at the top of the script, one per line: a word, a spelling ("ক, ল, আ-কার"), a number word or a part name. Or put them in a text file and use `--file lines.txt`.
2. **Run it:**

   ```bash
   export GEMINI_API_KEY="YOUR-KEY"
   python3 scripts/tts_takes.py --list              # the numbered lines, and where each would go
   python3 scripts/tts_takes.py                     # 3 takes of every line
   ```

3. **Listen:** open `build/takes/index.html` in a browser. Every line shows its takes with players, and **"copy the best take to:"** with the file it belongs to (found in `data/*.json`).
4. **Want more choices?** `python3 scripts/tts_takes.py --only 4,5 --more 2` adds two new takes to lines 4 and 5; old takes are kept.
5. **Copy** the best `take-N.m4a` to its place (for example `assets/audio/words/v02.m4a`), then run `python3 scripts/build_data.py`.

**Why the takes differ:**
- **Delivery:** take 1 is said like the app's other clips; takes 2 and 3 ask for every sound, especially the last consonant, to be pronounced fully.
- **Trimming:** the script trims the end of each clip more gently than the main pipeline, so soft endings stay.
- **Variants help:** to get a clearer ending, try spelling the word differently, for example আম্‌ (with a visible হসন্ত).

**Limits:** each take is one request, and the 100-a-day limit is shared with everything else. A run stopped by the limit continues when you run it again. `--no-trim` keeps the silence at both ends.

## 5.7 Route D: a family voice

**In the app** (no tools needed): Settings → কণ্ঠ → **বর্ণের কণ্ঠ-স্টুডিও** (the letter studio). It shows one letter name at a time, and if you tick them, the spelling signs; by default only what is still missing. **Words and numbers are recorded in the card section** (Settings → কার্ড), where the word's picture and letter are in view, so the right word is recorded on the right card. Game words and sentences are recorded in their own sections of Settings → কণ্ঠ.

1. Tap the red button and speak.
2. Recording stops by itself about a second after you stop.
3. It plays the clip back and moves on.

The letters take about ten minutes, and you can stop at any time.

**Tips for recording:** a quiet room with soft furnishings; the phone a hand-span from your mouth, always at the same distance; speak slowly and warmly; take a backup at the end.

**Make a family's recordings the stock voice for everyone** (for example before publishing):

```bash
python3 scripts/voice_from_backup.py amar-borno-mala-backup-YYYY-MM-DD.zip
```

- **What it copies:** every recording of a stock item (letters, stock words, spellings, numbers, sentences, spelling parts) goes into `assets/audio/`, cleaned to the standard.
- **What stays personal:** the family's own added words.
- **Afterwards:** it rebuilds the data. It reads backups from v6 and v7.

## 5.8 Older voice tools

| Script | What it does | When you would use it |
|---|---|---|
| `scripts/make_voice.py` | remakes the stock clips with another neural voice: `--engine edge` (Microsoft, `bn-BD-NabanitaNeural` by default; free, needs `pip install edge-tts`), `azure` (the same voices, licensed; needs `AZURE_SPEECH_KEY`), `parler` (AI4Bharat Indic Parler-TTS, open, runs on your machine), `espeak` | if Gemini is unavailable. Try first: `python3 scripts/make_voice.py --out /tmp/voice-try --only letters,words`. |
| `scripts/build_audio.py` | makes robotic placeholder clips with eSpeak NG, only where clips are missing | never, unless starting from nothing |
| `scripts/build_sign_audio.py` | cuts the older 11 sign names (আ-কার … হসন্ত) out of stock spelling clips (needs numpy) | historical; today all 36 parts come from `gemini_voice.py generate --only signs` |

## 5.9 Is every sound there?

```bash
python3 scripts/gemini_voice.py status
```

It ends with what the app will play:

```text
What the app plays (from data/letters.json, numbers.json, ui.json):
  ✓ letter names    50 / 50
  ✓ words          100 / 100
  ✓ spellings      100 / 100
  ✓ numbers        100 / 100
  ✓ test prompts     5 / 5
  ✓ praise lines     5 / 5
  ✓ sign names      36 / 36
```

`python3 scripts/build_data.py` also prints how many cards have a voice and a spelling voice. In the app, Settings → কার্ড marks cards whose voice is missing.


## 5.10 Route E: many clips by category (`gemini_batch.py`)

The simplest way to make many new clips in the app's own voice, for example the right and wrong words, the end-of-game sentences, or new card words. It does not change the app: it makes clips with short names, you listen, and you rename the good ones into place.

1. **Write the texts** in a file, under `[category]` headings, one item per line. Start from the example:

   ```bash
   python3 scripts/gemini_batch.py --example > lines.txt    # every category, with the current game words
   ```

   The categories, each with the delivery the app's own clips use: `letter`, `sign`, `word`, `number`, `spelling`, `prompt`, `right`, `wrong`, `end`, and `rhyme` (a children's rhyme, to hear how Gemini reads one; a blank line starts the next rhyme; not used by the app).
2. **Choose the voice.** `python3 scripts/gemini_batch.py voices` lists the voices you designed with `gemini_voice.py` and marks the chosen one; the script uses the chosen one unless you pass `--voice 1` (a designed voice's number) or a voice name.
3. **Make them:**

   ```bash
   export GEMINI_API_KEY="YOUR-KEY"
   python3 scripts/gemini_batch.py lines.txt                       # everything in the file
   python3 scripts/gemini_batch.py lines.txt --only right,wrong    # some categories
   python3 scripts/gemini_batch.py lines.txt --only end --takes 3  # three takes of each, to choose from
   ```

   Files go to `build/batch/<category>/<category>-01.m4a`, `-02`, … (with takes: `-01-t1.m4a`, `-t2`, …). Running again makes only what is missing, so it also continues after the daily limit; a changed text is made again.
4. **Listen and rename:** open `build/batch/index.html`. Every item shows its players and, after the arrow, **exactly where it goes in the app**:

   | Category | Rename `…-NN.m4a` to |
   |---|---|
   | `right` | `assets/audio/ui/right-N.m4a` (N = 1 … 15, the line's position) |
   | `wrong` | `assets/audio/ui/wrong-N.m4a` |
   | `end` | `assets/audio/ui/praise-N.m4a` |
   | `prompt` | `assets/audio/ui/listen-touch.m4a`, `spell.m4a`, `again.m4a`, `count.m4a` |
   | `letter`, `word`, `spelling`, `number`, `sign` | the card's or part's name ([4.3](#43-card-ids-and-file-names-the-most-important-rule), [5.3](#53-where-each-clip-goes)) |

5. **Finish:** `python3 scripts/build_data.py`.

---

# Part 6: Spelling (বানান) in depth

## 6.1 How children spell aloud, and how the app does it

A Bangla spelling is said as a list: each letter by its **name**, and each sign by **its** name. The app follows the way children learn it in Bangladesh:

| What is written | How it is said | Example |
|---|---|---|
| a letter | its name | ন → "দন্ত্য ন" |
| a কার (vowel sign) | its name, straight after the letter, **no connector** | কা → "ক, আ-কার" |
| a ফলা | with the connector **"-য়ে"** | ব্য → "ব-য়ে য-ফলা" |
| a রেফ | "-য়ে রেফ", said **after** the letter it sits on | র্ম → "ম-য়ে রেফ" |
| a visible হসন্ত (at the end) | "-য়ে হসন্ত" | বাক্ → "…, ক-য়ে হসন্ত" |
| a যুক্তবর্ণ | its letters, then **"যুক্ত"** | ন্ত → "দন্ত্য ন, ত, যুক্ত" |
| a হসন্ত inside a যুক্তবর্ণ | **never said** | ইঞ্জিন has no "হসন্ত" |
| punctuation | its name | - → "হাইফেন" |

**Examples** (with connectors, as the app says them):

| Word | Spelling |
|---|---|
| কলা | ক, ল, আ-কার |
| ক্লান্ত | ক-য়ে ল-ফলা, আ-কার, দন্ত্য ন, ত, যুক্ত |
| ব্যাঙ | ব-য়ে য-ফলা, আ-কার, উঙ |
| ইঞ্জিন | হ্রস্ব ই, ইঞ, বর্গীয় জ, যুক্ত, ই-কার, দন্ত্য ন |
| কর্ম | ক, ম-য়ে রেফ |

## 6.2 Connectors on or off

Settings → কণ্ঠ → বানানের চিহ্ন → **"বানানে সংযোগ ব্যবহার করি"** (on by default). Switched off, the same words are:

- ক্লান্ত → "ক, ল-ফলা, আ-কার, দন্ত্য ন, ত";
- ব্যাঙ → "ব, য-ফলা, আ-কার, উঙ".

**The spelling texts stored in `data/letters.json` are always written without connectors** (that is what the stock spelling clips say).

## 6.3 Which spelling plays

For a word, the app uses the first that applies:

1. **the word's own spelling recording** (made in the card editor);
2. **built from parts**, if the family recorded any letter or part this word uses;
3. **built from parts**, if connectors are on and the word needs one (a ফলা, রেফ, visible হসন্ত or যুক্তবর্ণ), because the stock clip has no connectors;
4. **the stock spelling clip**, if there is one;
5. otherwise **built from parts**.

"Built from parts" plays each letter's voice and each part's voice in order, with short pauses. The pauses around "-য়ে" are shorter, so "ক-য়ে" sounds joined. Every part uses the family's recording if there is one, else the stock clip in `assets/audio/signs/`.

**With "বানানে আমার রেকর্ড করা কণ্ঠ ব্যবহার করি" off** (Settings → কণ্ঠ), no family recording is used in a spelling: steps 1 and 2 are skipped, and "built from parts" plays only the stock letter and part clips. A stock card plays its stock spelling clip (or its stock parts, step 3); a family's own card, or a stock card whose text was changed, plays the stock letters and parts. The recordings stay saved and are used again when the setting is turned back on. In the card editor, the বানানের কণ্ঠ row's play button still plays the card's own recording, and its note says it is left out while the setting is off.

## 6.4 Special cases, as the app decides them

- **Doubled consonants** (ম্ম, ন্ন, ল্ল) and **ম্ব** count as যুক্তবর্ণ, not ফলা: সম্মান → "…, ম, ম, যুক্ত, …".
- **Three-letter clusters:** a ফলা at the end of a যুক্তবর্ণ comes after "যুক্ত". মন্ত্র → "ম, দন্ত্য ন, ত, যুক্ত-য়ে র-ফলা".
- **র‍্য** (র, zero-width joiner, য): র with য-ফলা, not a রেফ.
- **ং ঃ ঁ ৎ** are letters of the alphabet and are said by their names (অনুস্বার, বিসর্গ, চন্দ্রবিন্দু, খণ্ড ত).
- **Digits and Latin letters** are not spelled.

## 6.5 The full-letter rule for cards

A card's word must contain **its letter in full form**: as a letter of its own, or inside a যুক্তবর্ণ. It is not enough for the letter to appear only as a কার, ফলা or রেফ.

- ইঞ্জিন is fine for ঞ, because ঞ is part of the যুক্তবর্ণ ঞ্জ.
- প্রজাপতি is **not** allowed for র: its র is only a র-ফলা.
- কলা is **not** allowed for আ: its আ is only an আ-কার.

The settings page refuses such words, and `build_data.py` warns about them. This prevents mistakes and misuse.

## 6.6 The sign shapes (no dotted circles)

A কার, ফলা, রেফ or হসন্ত written alone is drawn by browsers on a dotted circle (◌). So the app shows them as small SVG drawings instead: menu tiles, menu tabs and the settings rows. The shapes come from the app's own font:

```bash
python3 scripts/make_sign_glyphs.py                       # uses assets/fonts/NotoSerifBengali-Regular.ttf
python3 scripts/make_sign_glyphs.py /path/to/NotoSerifBengali-Regular.ttf
```

- **The output:** it writes `data/sign-glyphs.json` (about 9 KB), which `js/spelling.js` loads.
- **When to run it:** only after changing the font, or after adding a কার or ফলা.
- **ম, ল, ন, ণ-ফলা:** these exist in the font only inside conjunct shapes, so they are drawn as small letters placed low.
- **The three letter signs ং ঃ ঁ** have their own shapes in `assets/img/signs/`, made by `scripts/build_signs.py`.

## 6.7 Where the spelling rules live (for changing them)

The rules exist **twice**, and must stay identical:

| Where | Used for |
|---|---|
| `js/bn.js` → `spellingParts()` and `spellingTextOf()` | the app (what it says, and the full-letter rule) |
| `scripts/build_data.py` → `spelling_parts()` and `spelling_text()` | the spelling texts written into `data/letters.json` |

To change a rule:

1. Change both files.
2. Update the expected results in `tests/spelling-cases.json`: 26 words, with and without connectors.
3. Run `node --test tests/unit/*.test.mjs` and `python3 tests/spelling_check.py`. Both compare against the same cases.
4. Run `build_data.py`. Then remake the spelling clips whose text changed: `gemini_voice.py generate --only spelling` remakes exactly those.

---

# Part 7: Using the app as a family

## 7.1 Opening settings

Tap the **gear** at the top right, or, in a game, **অ্যাপ সেটিংস** at the bottom right, which opens খেলা. If **the settings lock** is on (Settings → স্লেট), the button must be **held for 2.5 seconds**, so a small child cannot wander in. The menu lock works the same way for the menu buttons, on the slate and below the games. The address of the settings page is `settings.html` (`settings.html#games` opens খেলা).

## 7.2 The seven sections

| Section | What you can do |
|---|---|
| **সাজাই** (identity) | the app's Bangla name (a warning appears when it is too long for a small phone), the main picture (camera or gallery), **"নাম বলার কণ্ঠ"**: record the name in your voice. The logo's and name's sizes are fixed. |
| **কার্ড** (cards) | every letter and number. Filters show vowels, consonants, numbers, changed cards, cards without a voice, and cards without a picture. Tap a letter to open its editor ([7.3](#73-the-card-editor-step-by-step)). |
| **ছড়া** (rhymes) | every rhyme, in the menu's order. **The app's rhymes:** a verse's own picture (kept whole) and voice; their text is fixed and they cannot be deleted. **নতুন ছড়া বানাই:** a rhyme of your own: its name and writer (both needed; for a rhyme whose writer is unknown, the button **লোকছড়া** writes that), then its cards, each with its lines (one per line, up to 6 of 60 characters), its voice (needed: record it, or upload a file; up to 5 minutes) and a picture (if you like; without one, the own-rhyme picture). Each card shows a preview like the slate; cards can be added (up to 30), moved and removed. Nothing is kept until **ছড়াটি রাখি**, and only when the rhyme has its name and writer and every card its lines and voice; what is missing is listed and marked. Tap one of your rhymes on the list to change it the same way, or to delete it: **ছড়াটি মুছে ফেলি** asks first, and its delete button only works once **আমি বুঝেছি** is ticked. **ছড়ার ক্রম বদলাই:** move any rhyme up or down in the menu (kept at once); **অ্যাপের ক্রমে ফিরি** goes back to the app's order. |
| **কণ্ঠ** (voices) | folding sections, each with how much is in your own voice: **বর্ণের কণ্ঠ** (the letter studio), **শব্দ আর সংখ্যার কণ্ঠ** (where and why: in the card section; and **"কণ্ঠ ছাড়া শব্দে ডিভাইসের বাংলা কণ্ঠ"**, the device's own voice for words without a recording, with the name of this device's Bangla voice), **বানান** (nothing to record; its switches), **বানানের চিহ্ন**, **ঠিক উত্তরের শব্দ** (15), **ভুল উত্তরের কথা** (15), **খেলা শেষের কথা** (10), **খেলার অন্য কথা**, **অ্যাপের নাম** |
| **খেলা** (games) | how many tiles in the letter games (vowels' কঠিন and the consonant levels ১–৯; three by default) and in the mixed game (four by default), questions per round, **"ভুল টাইল গোলাপি থাকে"** (a wrong tile stays pink; on by default), **"দুবার ভুল হলে ঠিক টাইল জ্বলে ওঠে"** (the right tile glows after two wrong tries; on by default; off: it never glows), **"ভুল হলে ছবি দিয়ে সাহায্য"** (listening games show the answer's picture, big, after a wrong answer; on by default), similar-sounding letters in the consonants' চূড়ান্ত, **"খেলায় অন্য কার্ডগুলোও"** (games use every card); at the bottom, **"কতবার খেলা হলো"**: how often each game was played, counted on this device only |
| **ব্যাকআপ** (backup) | make a backup, restore one, ask for persistent storage, erase everything |
| **স্লেট** (the child's slate) | first **বর্ণমালার স্লেট**: **"বর্ণমালার স্লেটে একই বর্ণের অন্য শব্দ"** (the button for a letter's other cards), English digits under the Bangla ones, and **"সেটিংস বাটনে তালা"** (the settings lock). Then the sizes: the big letter and the word, 70–170 % (bigger text, smaller picture, and the other way round; when the two add up to 250 % or more, a warning shows how long words get cut with "…" on small phones); with a live preview. Then **ছড়ার লেখার মাপ**: the rhymes' text on the slate, 70–160 %, with the first verse as a preview (bigger text, smaller picture; sideways, bigger only as far as it fits). Last, **টাইলের মাপ**: the size of the tiles in the menu and in the games: "অটো" follows the screen (its slider is locked), "নিজের মাপ" up to 170 % (bigger tiles, more rows) |

## 7.3 The card editor, step by step

Settings → কার্ড → a letter (for example ক). You see its cards in order. The **default** card is marked: it is the one on the main screen and, by default, the only one in games.

| To… | Do this |
|---|---|
| change a word | the **লেখা** field → **রাখি**. The word must contain the letter in full form ([6.5](#65-the-full-letter-rule-for-cards)). A changed word retires the stock voice, so record the new one (the voice row turns yellow). |
| record a word's voice | **শব্দের কণ্ঠ**, right under the word: **রেকর্ড** (or **ফাইল** to upload). Recording stops by itself after 4 seconds (8 for a spelling). |
| record a spelling | **বানানের কণ্ঠ** |
| change the meaning | **অর্থ** (a note for grown-ups; the child does not see it) |
| change the picture | **ছবি তুলি** (camera) or **ছবি বাছি** (gallery); **ছবি মুছি** deletes it; **স্টক ছবি ফিরিয়ে আনি** undoes that |
| choose what the child sees | **ডিফল্ট করি** (the card moves to the top), or move a card to the top: the first card is always the default |
| change the order | **ওপরে** / **নিচে**: whichever card ends up first is the default |
| delete a card | **কার্ড মুছি**. The default (and so a letter's only card) cannot be deleted: move another card to the top first. Deleted stock cards wait under **মুছে ফেলা স্টক কার্ড** and can be brought back; a family's own deleted card is gone. |
| add a card | **নতুন কার্ড**: the word (with the letter in full form), an optional meaning, an optional picture (without one, the app's picture shows: the built-in one, or the family's own), and optionally its voice, recorded right in the form. **এটিকে ডিফল্ট করি** makes it the default. |

**Numbers** (১–১০০) take their own word (for example কুড়ি for ২০), photo and voice. A changed number word retires the stock clip.

## 7.4 Game words and sentences

Settings → কণ্ঠ has a section for each list the games use (see [4.8](#48-game-words-and-sentences-datauijson)): **ঠিক উত্তরের শব্দ** (15, after a right answer), **ভুল উত্তরের কথা** (15, after a wrong one), **খেলা শেষের কথা** (10, at the end), and **খেলার অন্য কথা** (the prompts). For each item: type new words → **লেখা রাখি** (Bangla, up to 80 characters), **মূল লেখা** to go back; and record or upload its voice. A changed item's stock clip no longer plays (it says the old words): record the new ones. Until then, a right or wrong answer plays its chime or soft tone.

## 7.5 Backups: the family's safety net

Everything a family changes lives **only in that browser**. A browser can lose it (a cleared history, a new phone, Safari's clean-up of sites not visited for a while). **Make a backup after every big change.**

- **Make one:** Settings → ব্যাকআপ → backup. You get `amar-borno-mala-backup-YYYY-MM-DD.zip`. Keep it somewhere safe (cloud drive, email to yourself).
- **Restore:** Settings → ব্যাকআপ → **ব্যাকআপ থেকে ফিরিয়ে আনি** (or on the first-launch screen), then choose:
  - **সব বদলে দিই**: replace everything personal on this device with the backup;
  - **মিশিয়ে নিই**: take cards from the backup unless this device's copy is newer, and keep this device's settings. The family's own cards of a letter are kept from both sides: the newer version of the letter stays (its app cards' pictures and voices, default, order, deleted cards, letter voice), and the other side's own cards are added to it, under the next free id if theirs is taken (`c23-u1` → `c23-u2`); a card with the same word is not doubled.
- **Move to a new phone:** backup on the old one → send the file to the new one → open the app there → restore.
- **What is inside:**

  ```text
  amar-borno-mala-backup-YYYY-MM-DD.zip
  ├── customization.json      everything that changed, with references into media/
  ├── manifest.json           the same, for older versions of the app
  ├── README.txt
  └── media/                  photos (.webp) and recordings (.wav), e.g. c25-1-photo.webp, c25-u1-word.wav, clip-well-done.wav
  ```

  It holds the name, sizes and main picture, all settings and tallies (the rhymes' order too), the wording and voices of the game sentences, the spelling-part recordings, and per letter: its voice, default, order, deleted stock cards, own cards, and every card's text, meaning, picture and voices; per verse of the app's rhymes its own picture and voice; and the family's own rhymes, whole (`u01-02-verse.wav`, `u01-02-photo.webp`). Backups from all older versions are accepted. Anything invalid in a backup is skipped and counted, never run.
- **Own cards, own rhymes and মিশিয়ে নিই:** no own card or rhyme is lost by merging, but a card or rhyme deleted on one device comes back when a backup that still has it is merged; delete it again. A rhyme from the backup that is the same rhyme as one on this device (made at the same moment) is taken if it is newer; a different rhyme that happens to have the same id (made on another device) is added under a new id, so both are kept. An app older than 8.12 restoring the file skips the family's own rhymes.
- **On iPhone and iPad:** add the app to the Home Screen (Share → Add to Home Screen). Home Screen web apps are protected from Safari's automatic clean-up.

## 7.6 Recording on phones and tablets

Recording needs three things: the page on `https` (the published site is), the **website** allowing the microphone, and the **device** allowing the browser to use it. When recording is refused, the app says which of the two is the problem and shows the steps for the device in use, under the row where "রেকর্ড" was pressed.

- **iPad / iPhone, Safari:** tap **ᴀA** (or the page icon) at the left of the address bar → **Website Settings** → **Microphone** → **Allow**. If there is no prompt at all: the **Settings** app → (on newer iOS **Apps** →) **Safari** → **Microphone** → **Ask** or **Allow**. Reopen the page.
- **iPad / iPhone, Chrome** (all iOS browsers use Apple's engine and the phone's own switch): the **Settings** app → (newer iOS: **Apps** →) **Chrome** → switch **Microphone** on. Close Chrome fully (swipe it away), reopen the page, press **রেকর্ড**, and allow when asked.
- **Android (Google Pixel), Chrome:** tap the icon at the left of the address → **Permissions** → **Microphone** → on. If it stays blocked: the phone's **Settings** → **Apps** → **Chrome** → **Permissions** → **Microphone** → **Allow only while using the app**. Reopen the page. (An app added to the Home Screen shares Chrome's permission.)
- **A computer:** click the icon at the left of the address → allow the microphone. On a Mac, if it still fails: **System Settings** → **Privacy & Security** → **Microphone** → switch the browser on.
- **iPhone and iPad (and Safari, DuckDuckGo):** these use Apple's engine, WebKit. The app sets the page's audio session to "playback" so its sounds play even with the silent switch on, and switches it to "play-and-record" while recording (fixed in 7.12.6; before, every iPhone and iPad browser said "মাইক্রোফোন এখন অন্য কোথাও ব্যবহার হচ্ছে"). If a microphone error ever shows a technical name in brackets, send that name to the developer.
- **If it fails on every device:** the website may forbid the microphone with a `Permissions-Policy` header. Chrome then shows "এই ওয়েবসাইট নিজেই মাইক্রোফোন বন্ধ রেখেছে". Check and fix it as described in `docs/deploy-mahbub-se.md` (troubleshooting).

## 7.7 The main screen's extras

- **"আরেকটি শব্দ"** (⇄ with dots, top right of the card): shows the letter's other cards, in order, then back to the default. ↑ and ↓ do the same on a keyboard. It can be switched off (Settings → খেলা).
- **The logo or the name:** back to the main screen, card unchanged, and the app says its name.
- **The menu's last four tabs** (কার, ফলা, যুক্তবর্ণ, বিরামচিহ্ন) are for older children: a tap plays the sound, and the menu stays open. Each কার, ফলা, রেফ and যুক্তবর্ণ shows a small example word (the part that shows the sign is tinted). It is not played: a grown-up can read it aloud and talk about it.


## 7.8 The welcome page

The welcome page is the app's own address (`index.html`, so `/primer/`). A new visitor, and every search engine, sees it there with no redirect; after the visitor chooses, the app (`app.html`) opens, and from then on that device goes straight on to it. It does so before the welcome page draws anything: `js/returning.js`, in the page's `<head>`, reads a quick mark the app keeps in `localStorage` (`markReturning` in `js/store.js`), because the app's own storage (IndexedDB) answers too late to stop the page showing. To see the welcome page on a device that has already chosen (for example to look at your edits), add `?welcome`: `mahbub.se/primer/?welcome`. The page is also a good link to send to other families. (Before 7.15 it was `welcome.html`, reached by a script redirect that search engines would not follow; that address now forwards here.)

It is built like the about page, so it is easy to change:
- **Layout:** the HTML in `index.html`. Move, remove or copy sections, for example from `about.html`.
- **Words:** in `text/texts.json`. The sections it shares with the about page use the about page's texts (the `about` section), so changing them there changes both pages. To give this page its own words for a section, add new keys to the `first-launch` section and use them in its `data-text`.
- **Buttons and links** work by their `data-action`, wherever they are: `start` (the ready-made content), `customize` (settings), `restore` (a backup file, with the hidden `restore-file` input). `data-icon="…"` puts an icon in (any name from `js/icons.js`). A link with `data-action="start"` (the app's card, the picture and the banner) waits until the choice is remembered, then opens the app.
- **The slate at a glance:** after the app's card and the first choice, `assets/guide/app-tour.svg`, and on a phone (up to 700 px wide) the upright `assets/guide/app-tour-phone.svg`, chosen by the `<picture>` in the page. Both come from `scripts/make_app_tour.py`: change the notes there and run it again. In settings, the স্লেট section shows the same picture at its top, and no other section does. The whole picture opens the slate.
- **The app's card** (`.hero-card`) opens the slate too: its name is a link whose area is stretched over the whole card (`css/about.css`), on the about page as well.
- **The two choices** are blocks of their own (`.welcome-choice`). The first (`.welcome-default`) is clickable as a whole: its button's area is stretched over the block (`css/welcome.css`).

Styles: `css/about.css` and `css/welcome.css`. `npm test` checks that every text the page asks for exists.

---

# Part 8: Look and feel

## 8.1 The font

The app is designed for **Noto Serif Bengali** (Regular and Bold), under the SIL Open Font License. The stylesheet tries, in order:

1. a copy installed on the device;
2. `assets/fonts/NotoSerifBengali-{Regular,Bold}.woff2` (or `.ttf`);
3. the device's own Bangla font.

Put the files in place with `python3 scripts/fetch_font.py` ([2.5](#25-one-time-extras)). If you change the font, also redraw the sign shapes: `python3 scripts/make_sign_glyphs.py`.

## 8.2 The built-in picture and the app icons

- **The built-in picture:** `assets/img/logo.webp`, a watercolour child, 512 × 512. It is the app's default logo, the picture of every card that has none, and the picture at the end of a game; a family's own app picture (সাজাই) takes its place in all three. To change it, save a square WebP under the same name and run `build_data.py`.
- **The home-screen icons:** in `assets/icons/`:
  - `icon-192.png`, `icon-512.png`: the plain icons;
  - `icon-maskable-512.png`, `icon-maskable.svg`: with a safe margin for round masks;
  - `apple-touch-icon.png`: for iPhone and iPad;
  - `icon.svg`.

  `scripts/build_art.py` drew the original set (a child with a slate). To make icons from the watercolour logo instead:

  ```bash
  python3 - <<'PY'
  from PIL import Image
  logo = Image.open("assets/img/logo.webp").convert("RGB")
  for size in (192, 512):
      logo.resize((size, size), Image.LANCZOS).save(f"assets/icons/icon-{size}.png")
  logo.resize((180, 180), Image.LANCZOS).save("assets/icons/apple-touch-icon.png")
  # maskable: the logo at 80 % on the app's green, so round masks do not cut it
  bg = Image.new("RGB", (512, 512), (39, 53, 47))
  bg.paste(logo.resize((410, 410), Image.LANCZOS), (51, 51))
  bg.save("assets/icons/icon-maskable-512.png")
  PY
  ```

## 8.3 Around the card: the tablet frame and the desktop landscapes

Both are optional. Without the files, tablets show a simple stitched border and desktops the plain paper colour. The full art briefs are in `docs/art-briefs.md`.

| Where | Files | Size | Notes |
|---|---|---|---|
| tablet | `assets/img/frame/kantha-frame.svg` | 384 × 384, a 9-slice (three by three cells of 128 px) | Nakshi Kantha running stitch in madder red and indigo |
| tablet | `assets/img/frame/kalka-corner.svg` | 256 × 256 | one corner motif pointing inward; mirrored for the other corners |
| tablet | `assets/img/frame/kantha-field.svg` | 256 × 256, seamless | the cream field `#F6EEDC` |
| desktop | `assets/img/bg/left-1080.webp`, `right-1080.webp` | 1080 × 1440 | river and boats on the left, village and pond on the right; the inner 35 % fades into the paper colour `#EFE7D2`, because that colour fills the middle |

After adding or replacing them, run `build_data.py` (the cache version changes).

## 8.4 The sign shapes

- **কার, ফলা, রেফ, হসন্ত:** `data/sign-glyphs.json`, drawn from the font by `scripts/make_sign_glyphs.py` ([6.6](#66-the-sign-shapes-no-dotted-circles)).
- **ং ঃ ঁ** (letters of the alphabet): `assets/img/signs/anusvar.svg`, `bisorgo.svg`, `chandrabindu.svg`, drawn by `scripts/build_signs.py`.
- **The chalk texture** of the slate: `assets/img/chalk-noise.png`.

## 8.5 The share card and the crawl information

When someone shares the app's link (WhatsApp, Facebook, X, LinkedIn, Slack), the preview shows a **share card**: `assets/img/og-card.jpg`.
- **What it shows:** 1200 × 630, in the app's own style. A slate card with a wooden frame holds আ, the stock picture and **আ**মার; beside it are the three wooden blocks, আমার বর্ণমালা · *My Alphabet*, a tagline in Bangla and English, and the address.
- **Remaking it** after changing the name, the picture or the address:

  ```bash
  python3 scripts/make_og_card.py                           # needs Playwright (Part 9.2)
  python3 scripts/make_og_card.py --url example.org/alphabet  # another address on the card
  ```

  It keeps the file under 300 KB, because WhatsApp skips larger preview pictures.
- **The crawl information** is in `index.html`'s `<head>`:
  - title and description;
  - canonical address;
  - Open Graph and X/Twitter tags;
  - structured data (a free educational `WebApplication`).

  **Its addresses are absolute** (`https://mahbub.se/primer/…`), because crawlers need them. If the app is published somewhere else, change them there.
- **The list pages and `sitemap.xml`:** the app draws its cards with JavaScript, so `build_data.py` (with `scripts/catalogue.py`) also writes every card as a plain page: `bangla-alphabet-list/` (স্বরবর্ণ, then ব্যঞ্জনবর্ণ, every card of a letter in the app's order), `bangla-number-list/` (০ to ১০০) and `bangla-rhyme-list/` (each rhyme's title and author, then its verses). Each card is its picture with its text below; each page begins and ends with the app's card from the about page and three buttons: the app, its settings and কেনো এই অ্যাপ?. `sitemap.xml` lists these, the welcome page and the about page, with their pictures. Links to the lists sit at the bottom of the welcome and about pages. The site's address is taken from `index.html`'s canonical link. Telling Google about the sitemap is a one-time step: [deploy-mahbub-se.md](deploy-mahbub-se.md#search-engines-the-list-pages-and-sitemapxml).
- **Settings** says `noindex`: it has nothing to find in a search.
- **Checking it:** `python3 tests/crawl_check.py`. On the live site, paste the link into a chat with yourself, or use Facebook's Sharing Debugger.


## 8.6 Tuning the sizes

All the sizes that matter are named "tuning knobs" at two places in `css/child.css`. Change a number, reload the page, look. Nothing else needs to change.

**The card** (in the `.screen { … }` block near the top):

| Knob | Now | What it does |
|---|---|---|
| `--letter-row0` | `clamp(72px, 13svh, 160px)` | the letter's row at 100 % where height is short (tablets, computers). Bigger: a bigger letter and a smaller picture there. The middle value is the share of the screen's height. |
| `--letter-width` | `.50` | the letter at 100 % on phones, as a share of the card's width. `.56` makes letters about 12 % bigger on phones. |
| `--letter-cap` | `200px` | the letter's largest size at 100 %. |
| `--word-row0` | `clamp(60px, 9svh, 104px)` | the word's row at 100 %. |
| `--word-width` | `.13` | the word at 100 %, as a share of the card's width. |
| `--word-cap` | `68px` | the word's largest size at 100 %. |

The family's letter and word settings (Settings → স্লেট) multiply these.

**The games** (in the `.quiz-play { … }` block, "the games"):

| Knob | Now | What it does |
|---|---|---|
| `--answers-share` | `46 %` (× the tile size, at most 70 %) | upright screens: the share of the height for the answer tiles |
| `--answers-share-l` | `50 %` (at most 66 %) | sideways screens: the share of the width for the answer tiles |
| `--tile-glyph` | `64` | a letter or number on a tile, in % of the tile's height |
| `--tile-glyph-w` | `72` | … and at most this % of the tile's width |
| `--word-glyph` | `34` | a word on a tile (picture game), in % of the tile's height |
| `--speaker` | `62` | the big sound button, in % of the smaller side of the space left for it |
| `--picture` | `96` | the picture of the picture game, in % of the height left for it |
| `.quiz-count` (its own rule block) | answers `34 %` upright, `40 %` sideways | the counting game: a smaller answer area (numeral tiles need less), and a picture with no mat that fills the slate (`100cqmin`, shown whole) |
| `--end-picture` | `96` | the picture at the end of a game, in % of the height left for it |
| `--hint` | `92` | the hint picture after a wrong answer, in % of the height left for it (the sound button shrinks to make room) |

"Left for it" means the slate minus its sentences: pictures and the sound button are measured from that space, so they can never cover the words, whatever the screen. The family's tile size (টাইলের মাপ) makes the answer area bigger still. Everything is a share of the space, so no value can make a game screen scroll; if something looks cramped, lower a share rather than raising a pixel size.

---

# Part 9: Testing

## 9.1 Why and when

The tests are a safety net: they drive the real app and check the rules, so you can change things without fear.

| You changed | Run at least |
|---|---|
| only content (words, pictures, clips) | `build_data.py`, `tests/spelling_check.py`, `tests/pictures_check.py` |
| code | everything below |
| before publishing a new version | everything below |

## 9.2 Setting up (once)

```bash
node --version                                         # Node 18 or newer
pip install playwright pillow
python3 -m playwright install chromium                 # the browser the tests drive
```

## 9.3 The test suites

| Command | Time | What it proves |
|---|---|---|
| `npm run check` | seconds | every JavaScript file is valid (syntax) |
| `node --test tests/unit/*.test.mjs` (or `npm test`) | seconds | 62 tests of the pure rules (including that every word the app and the list pages show is in `text/`, with its placeholders, and nothing there is unused) (including the game-word lists, and that every menu example word really shows its sign): games, card editing (default, order, delete, restore), the content model, backups (including hostile ones), the spelling engine on 26 words with and without connectors, the full-letter rule, the parts list matching `data/spelling.json`, a glyph for every sign, settings checks, the voice studio's items, the family's own rhymes (their records, the menu's order, backups, merging), merging a letter with both devices' own cards |
| `python3 tests/spelling_check.py` | seconds | the content builder spells the same 26 words exactly like the app; every card contains its letter |
| `python3 tests/pictures_check.py` | seconds | pictures are found by their card's name, fall back to the built-in picture, and load over HTTP |
| `python3 tests/voice_pipeline.py` | ~1 min | the whole Gemini pipeline on a copy of the app, offline (tones instead of speech): every clip made, installed, wired into the data, and playable |
| `python3 tests/e2e/run.py` | ~10 min | 43 checks in a real browser (list below) |
| `python3 tests/e2e/subpath.py` | ~30 s | the app published at `/primer/` next to another website, served like Cloudflare: works online and offline, the website is untouched, the list pages and `sitemap.xml` are there and their links work |
| `python3 tests/crawl_check.py` | seconds | `index.html` has complete sharing and search information; every page's share card exists, has the declared size and is under 300 KB; settings says `noindex`; the list pages and `sitemap.xml` are complete, and every picture the sitemap names exists |
| `python3 tests/e2e/screens.py` | ~3 min | not a test: screenshots of every page on phone, tablet, desktop and landscape, into `docs/screenshots/`, and the five device pictures of the README and this runbook, into `docs/images/` |

`python3 tests/e2e/run.py --shots` also refreshes the screenshots used in the README.

## 9.4 The 43 browser checks

1. first launch: the welcome page at the app's address (with the about sections), shown once, its first choice clickable as a whole; a returning visitor goes on to the app before it draws; ?welcome and old links
2. video: nothing from YouTube before play; then the privacy-enhanced player, allowed by the security policy; the poster on the about page too
3. the slate at a glance: after the app's card on the welcome page, and in settings only at the top of স্লেট; upright on a phone and wide on a computer; it, the app's card and the banner open the slate (the card and the banner on the about page too); the welcome page's two choices are blocks of their own
4. the family's app picture: shown for a card without a picture, and at the end of a game
5. main screen: only the card; arrows and swipe move between cards
6. menu: opens, closes (button, Escape, back), letters jump to their card
7. locks: with the menu lock and the settings lock on, a tap only shows a hint; a 2.5-second hold (pointer or Enter) opens the menu or settings; the switch is in স্লেট
8. numbers: ০, then ১–৩০, and ৩১–১০০ (grouped in tens) from the menu
9. ছড়া: a card per verse from the menu, the title and author on the first, the picture whole in its own shape; the arrows stay in the rhyme
10. ছড়া sideways: on a computer the picture's part about 70 %; on phones (Pixel 9a too) the card fills the width and the text is as big as fits, the same on every verse; the book on the menu button; the guide pictures; সাজাই's steps link to their sections
11. logo and name: back to the start screen, say the name, card unchanged
12. tests: from the menu; a double tap advances once; end screen
13. tests: picture–word round uses the default cards
14. tests: mixed test mixes; the listening number game has the counting game's levels (স্তর ৪: ৩১–৪০, five numbers in hard; two neighbours in easy); Escape closes
15. tests: consonant games: nine levels and চূড়ান্ত, no easy or hard; three tiles of the level (য র ল all three), five of all 39 in চূড়ান্ত; the picture game too; vowels' hard game three tiles; the tile setting changes both
16. tests: counting game: ten levels and চূড়ান্ত; easy offers two neighbours, smaller first; hard offers five of the level; whole rounds
17. games: below every game screen, the menu (it opens at the games) and the settings (at খেলা); with their locks on, a tap only shows a hint, and a long press acts without pressing what opens under the finger
18. menu links: অ্যাপ মেনু at the foot of the settings and about pages, between the slate and the other page, opens the slate with its menu open (the address without `#menu`); back closes the menu, then returns to the page; on a phone the three buttons are one under another, equally wide
19. settings: title validation, own main picture, own voice for the app's name
20. settings: add a card as default (it goes to the top), record it, delete a stock card, reorder (the first card is the default), edit a meaning
21. child page shows the new default card with its photo
22. settings → ছড়া: a verse's own picture (kept whole) and voice; the text cannot be changed; the text size, under স্লেট right after the card sizes
23. settings → ছড়া: a rhyme of the family's own with two cards (sample text, the default picture, the fake microphone's tone as the voice, and লোকছড়া as the writer, from its button): nothing is kept until the name, the writer, the lines and every voice are there, and what is missing is marked; it shows in the same ছড়া menu after the app's rhymes, with the default picture, and its lines light up while its recording plays; the order: moved to the top, an app rhyme moved down, the menu follows, then the app's order again; a change is kept only with ছড়াটি রাখি (leaving keeps the draft, and the list says so); the app's rhymes have no delete; deleting asks, Enter keeps it, and the delete button works only once "I understand" is ticked
24. main screen: a letter's other cards; spelling connectors on and off
25. menu: কার, ফলা, যুক্তবর্ণ and বিরামচিহ্ন play without leaving, with example words; ৪০'s picture fits
26. settings: voice rows for prompts, praise and every spelling part; test settings save; the play counts at the bottom of খেলা
27. spelling: a recorded আ-কার is used in কলা
28. games: green with a right word, pink with a wrong phrase; pink stays, a big hint picture, and the right tile glows after two misses, each unless switched off; nothing to scroll
29. recording: works when the page's audio session is set for playback (iPhone, iPad, Safari)
30. settings: reworded game sentences show in the games
31. voice studio: one tap records, stops by itself, moves on
32. backup: default, order, deleted cards, meanings and the name's voice travel; so do a rhyme of the family's own (its lines, voice and picture) and the rhymes' order
33. backup: when the browser refuses to share, the button saves the file again and says so
34. offline: works with the network off after the first visit
35. backup: restore on a fresh browser brings the cards back as they were; the family's own rhyme comes back first in the menu, its picture whole
36. backup: on another device whose ব has its own card বেলুন (c23-u1 there too), মিশিয়ে নিই keeps it and adds the backup's own card বাবা as c23-u2, with its voice; this device's newer ব keeps its default and its app cards
37. backup: a v6 backup restores from the first-launch screen
38. security: a hostile backup is skipped, nothing runs
39. tablet, desktop and landscape phone layouts (sideways, the card fills the width)
40. sizes: letter and word settings change the card (a bigger text, a smaller picture); a warning for cut words; logo and name are fixed; the auto size locks its slider; a safety net against an empty screen; the frame stays on screen sideways; no game sentence covers a picture sideways
41. accessibility: every visible control has a name
42. list pages: স্বরবর্ণ then ব্যঞ্জনবর্ণ with every card of a letter in order, the numbers ০ to ১০০, a section per rhyme with its verses; every card's text below its picture; all pictures load, with alt text and their real sizes; sitemap.xml names each page's pictures; the links at the bottom of the welcome and about pages
43. no page errors, CSP or Trusted Types violations

## 9.5 When a test fails

- The browser test prints one line per check, and at the end `N passed, M failed`. A failed line names the check and the reason (for example `Locator expected to be visible`). Read the reason, fix, and run it again.
- **"Executable doesn't exist"** or **"No module named playwright"**: do the setup in [9.2](#92-setting-up-once).
- **A test that times out once** may be a slow computer: run it again. If it fails the same way twice, it is real.
- The unit tests name the file and the assertion that failed, with **expected** and **actual** values.

---

# Part 10: Making a new version

## 10.1 Version numbers

- **The version** is `MAJOR.MINOR.PATCH`, for example `7.9.0`. It appears in two places, which must match:
  - `sw.js`: `const RELEASE = 'amar-borno-mala-7.9.0';`
  - `package.json`: `"version": "7.9.0"`
- **Change it when code changes.** Content-only changes (words, pictures, clips, or any other file in `assets/`, the paintings and the frame too) do not need a new version number: `build_data.py` changes the cache's `CONTENT` part by itself, and installed copies still update.
- **Record every version** in `CHANGELOG.md` (newest first), and, for notable ones, in README's "New in" list.

## 10.2 The release checklist

1. **Work in your master folder** (the one with your own pictures, voices and fonts).
2. **Make the changes.**
3. **Rebuild the content:** `python3 scripts/build_data.py`. Read its output ([4.10](#410-what-build_datapy-does-and-tells-you)).
4. **If code changed:** raise the version in `sw.js` (`RELEASE`) and `package.json`. Add an entry at the top of `CHANGELOG.md`.
5. **Run the tests:** `npm run check`, `npm test`, `python3 tests/spelling_check.py`, `python3 tests/pictures_check.py`, `python3 tests/e2e/run.py`, `python3 tests/e2e/subpath.py`.
6. **Try it by hand:** `python3 -m http.server 8000`, open the app, tap through a few cards, a game, settings.
7. **Publish it** ([Part 11](#part-11-publishing)).
8. **Keep a copy:** zip the master folder (below) and store it safely, or commit it to git.

## 10.3 Zipping a version

```bash
cd ..                                   # the folder that contains amar-borno-mala/
zip -r amar-borno-mala-v7.9.0.zip amar-borno-mala -x "amar-borno-mala/build/*" "amar-borno-mala/.venv/*" "amar-borno-mala/node_modules/*" "*/__pycache__/*" "amar-borno-mala/.git/*"
```

`build/` is scratch space: the Gemini working files, takes and audio backups. It is not needed to run the app, but **keep `build/gemini/state.json`** somewhere if you want later voice runs to reuse the same designed voice.

## 10.4 Unpacking a newer version without losing your own files

A zip made elsewhere (for example by an assistant) may contain **older copies** of your data and no copies of your pictures, voices and fonts. When you unpack one:

1. Unpack it **next to** your master folder, not over it.
2. **Copy your own files from the master into it:**
   - `data/letters.json`, `data/numbers.json`, `data/ui.json`, if you edited them;
   - `assets/audio/`;
   - `assets/img/words/`, `assets/img/numbers/`, `assets/img/bg/`, `assets/img/frame/`, `assets/img/logo.webp`;
   - `assets/fonts/`;
   - `build/gemini/state.json`.
3. Run `python3 scripts/build_data.py` and the tests.
4. When all is well, the new folder becomes your master.

An **update zip** (a zip with only the changed code files, for example `amar-borno-mala-v7.9.0-update.zip`) is safer: unzip it **from the folder that contains `amar-borno-mala/`**, so its files land in the right places, not in `amar-borno-mala/amar-borno-mala/`. Check with `ls amar-borno-mala/amar-borno-mala` (it should not exist).

---

# Part 11: Publishing

## 11.1 Any web host

The app is a static site, so any web host works, with one condition: **it must be served over `https`**. The microphone, the database and the offline copy require it.

- Upload exactly the files a browser needs. `python3 scripts/export_web.py TARGET-FOLDER` copies them into a folder of your choice.
- Hosts that read a `_headers` file (Cloudflare, Netlify) can use the app's `_headers` for extra security headers. GitHub Pages cannot set headers, but the security policy inside each page still applies.

## 11.2 mahbub.se/primer (the real setup)

mahbub.se is served by **Cloudflare Workers** (a Worker named `anon`), from the private GitHub repository **`anondo1969/anon`**. A push to its `main` branch deploys the site. The app lives there as a folder `primer/`; nothing else of the site is touched. The complete guide is **`docs/deploy-mahbub-se.md`**; the everyday steps:

```bash
# once: have both folders side by side
cd ~/code && ls                                   # amar-borno-mala  anon

# every time you publish
cd ~/code/amar-borno-mala
python3 scripts/build_data.py                     # check the content; new cache version
python3 scripts/export_web.py ../anon/primer      # copy only the web files; an exact mirror
cd ../anon
git add primer
git commit -m "primer: update"
git push                                          # Cloudflare deploys in a minute or two
```

Then open <https://mahbub.se/primer/> and check a card, a sound, settings, and (on a phone) that it works in airplane mode after one visit.

- **`export_web.py` is safe:** it only overwrites a folder it created itself (it leaves a `.primer-export` mark there).
- **Undo:** delete `primer/` from the `anon` repository, and the line `Sitemap: https://mahbub.se/primer/sitemap.xml` from its `robots.txt`, then commit and push.
- **Headers:** a `/primer/*` block in `anon/_headers` adds security headers ([deploy guide, step 5](deploy-mahbub-se.md)).
- **Search engines and link previews:** mahbub.se's `robots.txt` already lets them read all of `/primer/`: Cloudflare's managed part blocks only AI crawlers and a few others, and the site's own `anon/robots.txt` allows everything. The app needs one more line there, `Sitemap: https://mahbub.se/primer/sitemap.xml`, and the sitemap submitted once in Google Search Console ([deploy guide](deploy-mahbub-se.md#robotstxt-who-may-read-the-site), [8.5](#85-the-share-card-and-the-crawl-information)). If previews show no picture, Cloudflare's bot protection may be blocking the preview bots (see the deploy guide).

## 11.3 Automatic publishing (optional)

If the app has its own GitHub repository, `.github/workflows/publish-primer.yml` publishes on every push to `main`, or with **Actions → Publish to mahbub.se/primer → Run workflow**. It does the export and the push to `anon` for you. It needs one secret in the app's repository:

1. GitHub → **Settings** → **Developer settings** → **Personal access tokens** → **Fine-grained tokens** → **Generate new token**.
2. **Repository access:** only `anondo1969/anon`. **Permissions:** Contents, read and write.
3. In the app's repository: **Settings** → **Secrets and variables** → **Actions** → **New repository secret**, named `SITE_REPO_TOKEN`.

Without the secret the workflow does nothing and says so. Tokens expire: renew them.

---

# Part 12: Privacy and security

**The promises:**
- No account, no analytics, no ads, no third-party requests; after the first visit it runs with the network off.
- Personal pictures, recordings, words and settings stay in the browser's IndexedDB, and leave it only in a backup the grown-up makes.
- Photos are decoded and re-encoded on the device, which removes their location and other hidden data.
- The microphone is on only while a recording runs.
- The device voice is used only if it runs on the device (never an online voice).

**How the code keeps them:**

| Risk | Protection |
|---|---|
| a script hidden in a word, a name or a backup | text is only ever set as text, never as HTML; a strict security policy (`script-src 'self'`, no inline scripts) with Trusted Types |
| a crafted backup | only real card ids, Bangla text, real WebP/JPEG/PNG and WAV files (checked by their first bytes), size limits; everything else skipped and counted |
| ZIP tricks | the ZIP reader checks bounds and checksums, refuses encrypted entries, limits count and size |
| absurd settings from a backup | every setting is clamped to its allowed values |
| being shown inside another site | `frame-ancestors 'none'` / `X-Frame-Options: DENY` where headers are set |
| losing a family's data | persistent-storage request, backup reminders, Home Screen advice for iPhone and iPad |
| a child in the settings | the optional settings lock (hold 2.5 s) |

**Keys and secrets:** the Gemini key and the GitHub token belong only in your terminal and in GitHub's secrets, never in a file of the app.

---

# Part 13: Troubleshooting

| What you see | Why | What to do |
|---|---|---|
| The published app still shows the old version | installed copies update on the next online visit, after the new service worker is installed | open it online, close it, open it again. Make sure `build_data.py` ran before exporting, and that `RELEASE` was raised if code changed. |
| A word sounds robotic | its clip is missing, so the device voice speaks | make the clip ([Part 5](#part-5-voices)) or record it; `gemini_voice.py status` and `build_data.py` show what is missing |
| The last sound of a word is unclear (আম, ডাব) | the voice swallowed it, or trimming cut it | make takes with `scripts/tts_takes.py`, including variants such as আম্‌; pick the clearest ([5.6](#56-route-c-fix-single-clips-with-takes-listen-and-pick)) |
| A spelling says the wrong thing | the stock clip was made from an older text | run `build_data.py`, then `gemini_voice.py generate --only spelling` (it remakes only changed texts) and `install` |
| `gemini_voice.py generate` says "Nothing to do" | everything is already made, or you are running old scripts | check: `python3 -c "import sys; sys.path.insert(0, 'scripts'); import make_voice; print(len(make_voice.SIGNS))"` should print **36**; if not, the new scripts are not in this folder ([10.4](#104-unpacking-a-newer-version-without-losing-your-own-files)) |
| "Stopped for now … requests per day" | Gemini's daily limit (100) | run the same command after the reset time it prints, or use `--wait` |
| "Set GEMINI_API_KEY first" | the key is not set in this terminal | `export GEMINI_API_KEY="YOUR-KEY"` in the same window |
| "ffmpeg is needed" | ffmpeg is not installed | `brew install ffmpeg` / `sudo apt install ffmpeg` |
| A picture does not show | the file name does not match the card id, or `build_data.py` was not run | check [4.3](#43-card-ids-and-file-names-the-most-important-rule); run `build_data.py`; see `assets/img/words/README.md` |
| Recording does nothing, or no microphone prompt | the page is not on `https` or `localhost`; the device or browser refused; or the website forbids the microphone | the app now shows the steps for the device under the row; for every device at once, check the website's `Permissions-Policy` header ([7.6](#76-recording-on-phones-and-tablets)) |
| The gear does not open settings | the settings lock is on | hold the gear for 2.5 seconds |
| A new card's word is refused | the full-letter rule | the word must contain the letter itself, not only its কার, ফলা or রেফ ([6.5](#65-the-full-letter-rule-for-cards)) |
| A family's changes are gone | the browser cleared the site's data, or it is another browser or device | restore the latest backup; on iPhone/iPad add the app to the Home Screen; make backups regularly |
| Dotted circles (◌) around signs | `data/sign-glyphs.json` is missing or old | `python3 scripts/make_sign_glyphs.py` |
| The desktop shows no landscapes, or the tablet no frame | the art files are missing | add them ([8.3](#83-around-the-card-the-tablet-frame-and-the-desktop-landscapes)); the plain look is the intended fallback |
| `python3 -m http.server` says the address is in use | another server is running on 8000 | stop it, or use another port: `python3 -m http.server 8080` |
| The browser tests cannot start a browser | Playwright is not set up | [9.2](#92-setting-up-once) |
| A long word ends in "…" on the card | the letter and word sizes are big for a small phone (the settings warn from letter % + word % = 250) | make the word, or the big letter, a little smaller in Settings → স্লেট |
| The main screen is empty (only its background) | the card was drawn off screen or with no size, a browser quirk with very large sizes | since 7.12.3 the page repairs itself: it scrolls back and uses the standard letter and word sizes. If it still happens, lower the sizes in Settings → স্লেট and tell the developer the phone and browser version |
| A shared link shows no picture | Cloudflare's bot protection blocks the preview bot, or the platform cached an old preview | see "Link previews work" in the deploy guide's robots.txt section; refresh the preview with Facebook's Sharing Debugger |
| mahbub.se/primer shows the site's 404 page | the files are not deployed, or `.assetsignore` hides them | see the troubleshooting table in `docs/deploy-mahbub-se.md` |
| Files landed in `amar-borno-mala/amar-borno-mala/` | an update zip was unpacked inside the folder | move the inner files up one level, then delete the inner folder |

---

# Part 14: Reference

## 14.1 Command cheat sheet

```bash
# run
python3 -m http.server 8000                                   # open http://localhost:8000/

# content
python3 scripts/build_data.py                                 # after ANY change to data, pictures or clips
python3 scripts/fetch_font.py                                 # the font (needs: pip install fonttools brotli)

# voices: the whole app (Gemini)
export GEMINI_API_KEY="YOUR-KEY"
python3 scripts/gemini_voice.py design | voices | use 1 | audition
python3 scripts/gemini_voice.py generate [--only letters,words,spelling,numbers,ui,signs] [--redo 'words/c01*'] [--wait] [--dry-run 3]
python3 scripts/gemini_voice.py status
python3 scripts/gemini_voice.py install [--tempo 0.9]

# voices: a few words or sentences
python3 scripts/gemini_add.py word ক কাক --meaning crow [--image FILE] [--no-audio]
python3 scripts/gemini_add.py prompt well-done "…"   |   praise "…"   |   list   |   remove ID
python3 scripts/tts_takes.py [--list] [--only 4,5] [--more 2] [--file lines.txt]    # then open build/takes/index.html
python3 scripts/gemini_batch.py voices | --example | lines.txt [--only right,wrong] [--takes 3] [--voice 1]   # then build/batch/index.html

# voices: other
python3 scripts/voice_from_backup.py BACKUP.zip               # a family's recordings become the stock voice
python3 scripts/make_voice.py --out /tmp/try --only letters   # other neural voices (edge, azure, parler)

# shapes and the share card
python3 scripts/make_sign_glyphs.py                           # কার/ফলা/রেফ/হসন্ত shapes from the font
python3 scripts/make_og_card.py                               # assets/img/og-card.jpg, the picture shown with shared links
python3 scripts/make_app_tour.py                              # assets/guide/app-tour.svg and app-tour-phone.svg, the slate with numbered notes

# tests
npm run check && npm test
python3 tests/spelling_check.py && python3 tests/pictures_check.py
python3 tests/e2e/run.py && python3 tests/e2e/subpath.py
python3 tests/voice_pipeline.py && python3 tests/crawl_check.py
python3 tests/e2e/screens.py                                  # screenshots

# publish to mahbub.se/primer
python3 scripts/export_web.py ../anon/primer && cd ../anon && git add primer && git commit -m "primer: update" && git push
```

## 14.2 All scripts

| Script | What it does | Needs |
|---|---|---|
| `build_data.py` | fills in and checks all content; new cache version; the list pages and `sitemap.xml` (with `catalogue.py`) | Python |
| `rhymes.py` | adds, updates, moves, removes and checks the rhymes ([rhymes.md](rhymes.md)) | Pillow, ffmpeg |
| `rhyme_voice.py` | a Gemini reading of every verse of a rhyme, for `rhymes.py update` | key |
| `gemini_voice.py` | the whole stock voice with Gemini: design, use, generate, status, install | key, ffmpeg |
| `gemini_add.py` | adds words, prompts and praise, voiced the same way | key, ffmpeg |
| `tts_takes.py` | several takes of any text, to listen and pick | key, ffmpeg |
| `gemini_batch.py` | many clips by category (letter, word, right, wrong, end, rhyme, …) in the chosen voice, with a page that shows where each belongs | key, ffmpeg |
| `voice_from_backup.py` | a family's recordings become the stock voice | ffmpeg |
| `make_voice.py` | the stock voice with other neural engines | ffmpeg, engine-specific packages |
| `build_audio.py` | eSpeak placeholder clips for missing ones | eSpeak NG, ffmpeg |
| `build_sign_audio.py` | the older 11 sign names cut from spelling clips | ffmpeg, numpy |
| `export_web.py` | copies only the web files into another folder (for publishing) | Python |
| `fetch_font.py` | downloads Noto Serif Bengali into `assets/fonts/` | fonttools, brotli |
| `make_sign_glyphs.py` | draws the sign shapes into `data/sign-glyphs.json` | fonttools, the font |
| `build_signs.py` | draws ং ঃ ঁ into `assets/img/signs/` | Python |
| `make_og_card.py` | draws the share card `assets/img/og-card.jpg` | Playwright |
| `make_app_tour.py` | the guide pictures of the slate on a phone (`docs/images/app-tour-shot.jpg`) with numbered notes: `assets/guide/app-tour.svg` (wide: the notes beside the phone) and `assets/guide/app-tour-phone.svg` (upright: the notes under it, large enough to read on a phone), shown on the welcome page and in settings → স্লেট; it also writes their sizes into `index.html` and `js/settings/slate.js`. Under the title, the app's address from `index.html`'s canonical link, set in Poppins (`scripts/fonts`). The notes' words, the places they mark and where their numbers sit are at the top of the script; change them and run it again | Pillow, fontTools |
| `build_art.py` | drew the original identity picture and icons | Python |

## 14.3 All settings

| Setting (key) | Default | Where | What it does |
|---|---|---|---|
| `displayMode`, `displayScale` | auto, 100 | স্লেট | the whole screen's size |
| `letterScale`, `wordScale` | 100, 100 | স্লেট | the big letter and the word on the card, 70–170 % (the picture makes room) |
| `cardScale`, `letterFontSize`, `wordFontSize`, `cardImageWidth`, `cardImageHeight` | 100, 104, 50, 150, 104 | (older size settings, still honoured) | |
| `letterChoices` | 3 | খেলা | tiles in the letter games (listening and picture): the vowels' কঠিন groups and the consonant levels ১–৯: 3, 4, 5 or 6, never more than a group has (the consonants' চূড়ান্ত always has five) |
| `choices` | 4 | খেলা | tiles in the mixed letter and number game: 3, 4 or 6 (the number games take theirs from the level: two in সহজ, five in কঠিন) |
| `roundLength` | 10 | খেলা | questions per listening or counting round, every level: 5, 10 or 15 |
| `spellingRoundLength` | 5 | খেলা | questions per picture round, every level: 3, 5 or 8 |
| `soundAlikeDistractors` | off | খেলা | similar-sounding letters (জ/য, ন/ণ, শ/ষ/স) together in the listening game's চূড়ান্ত; a level's own letters always come together |
| `englishDigits` | off | স্লেট | English digits under the Bangla ones |
| `gamesAllCards` | off | খেলা | games use every card, not only defaults |
| `wrongStaysPink` | on | খেলা | a wrong tile stays pink (easier for small children); off: it fades back |
| `hintGlow` | on | খেলা | after two wrong tries the right tile glows; off: it never glows until pressed |
| `hintPicture` | on | খেলা | listening games: a wrong answer shows the answer's picture, big; off: no picture |
| `mainOtherCards` | on | স্লেট | the "আরেকটি শব্দ" button on the main screen |
| `spellConnectors` | on | কণ্ঠ → বানানের চিহ্ন | spell with "-য়ে" and "যুক্ত" |
| `ownPartsInSpelling` | on | কণ্ঠ → বানানের চিহ্ন | spellings use the family's recordings: a card's own spelling, letters and parts (off: the stock voice only) |
| `speechFallback` | on | কণ্ঠ → শব্দ আর সংখ্যার কণ্ঠ | the device's own Bangla voice for words without a clip |
| `settingsLock` | off | স্লেট | settings open only after holding a settings button for 2.5 s: the gear, অ্যাপ সেটিংস in the menu, and অ্যাপ সেটিংস below the games |
| `menuLock` | off | স্লেট | the menu opens only after holding its button for 2.5 s: on the slate, and মেনু below the games |
| `rhymeOrder` | (empty) | ছড়া → ছড়ার ক্রম বদলাই | the rhymes' order in the menu: rhyme ids, the app's (`r01` …) and the family's own (`u01` …), up to 300; rhymes it does not name come after (the app's in their order, then the family's own as they were made); empty: the app's order |

Settings are checked when loaded: anything outside the allowed values is replaced by the nearest allowed value or the default.

## 14.4 Files you edit and files that are generated

| Edit by hand | Generated or filled in (do not edit by hand) |
|---|---|
| `data/letters.json`: words, meanings, notes, order | in `letters.json`: `id` (if missing), `audio`, `spelling`, `image`, `placeholder`, `spellingText` |
| `data/numbers.json`: number words | in `numbers.json`: `audio`, `image` |
| `data/ui.json`, `data/spelling.json`, `text/texts.json` | `assets/img/words/README.md` (picture checklist) |
| pictures, clips, fonts, art in `assets/` | `CONTENT` in `sw.js` (by `build_data.py`) |
| code in `js/`, `css/`, the `.html` pages | `data/sign-glyphs.json` (by `make_sign_glyphs.py`) |
| `RELEASE` in `sw.js`, `version` in `package.json` | everything in `build/` |
| `CHANGELOG.md`, `README.md`, `docs/` | `docs/screenshots/` (by the screenshot scripts) |

## 14.5 Version history in brief

| Version | Main change |
|---|---|
| 7.0 | rebuilt from v6: more words, spelling for every word, strict security, one settings page, tests |
| 7.1 | the voice studio; other neural voices; the font |
| 7.2 | the stock voice with Google Gemini; adding words later |
| 7.3 | a designed soft Bangladeshi voice; new game sentences and praise |
| 7.4 | pictures as files named like their clips |
| 7.5 | game sentences can be reworded in settings |
| 7.6 | one card on the screen with a slide-in menu; many cards per letter; the frame and landscapes; `letters.json` becomes the source |
| 7.7 | spelling with ফলা, রেফ, যুক্তবর্ণ and connectors; all spelling parts recordable; the full-letter rule; other cards on the main screen |
| 7.8 | menu sections for কার, ফলা, যুক্তবর্ণ, বিরামচিহ্ন; clean sign shapes; the number-picture fix |
| 7.9 | publishing at mahbub.se/primer; the desktop and tablet line fixes; this runbook |
| 7.10 | example words under the কার, ফলা, রেফ and যুক্তবর্ণ in the menu |
| 7.11 | the share card for links; crawl information in `index.html` |
| 7.11.1 | the size settings work on every screen; the tablet frame when sideways; clearer microphone help |
| 8.12 | a family's own rhymes, made in settings (text and voice needed, a picture if they like), changed and deleted; the order of all rhymes in the menu |
| 8.0 | a code review: one text file (`text/texts.json`), 32 modules instead of 40 with nothing repeated, the sign shapes as data; the game's end shows the family's own picture; README and runbook rewritten with screenshots |
| 7.15 | the welcome page is the app's own address (`index.html`, `/primer/`) and the app is `app.html`: search engines index the app with no redirect |
| 7.14 | the welcome page (`welcome.html`), easy to arrange, sharing the about page's texts |
| 7.13.1 | the menu button: a games block, and "সব বর্ণ, সংখ্যা ও খেলা" |
| 7.13 | every word the app shows in `text/*.json`; the spelling data only in `data/spelling.json` |
| 7.12.6 | recording on iPhone, iPad, Safari and DuckDuckGo |
| 7.12.5 | game words from shuffle bags (hardly any repeats); a pink tile can be pressed again; game pictures never cover sentences; settings sections as big buttons |
| 7.12.4 | the wooden frame stays on screen sideways; a warning when big sizes cut long words |
| 7.12.3 | a safety net against an empty main screen; the auto size locks its slider |
| 7.12.2 | a bigger hint picture after a wrong answer, and a setting to switch it off |
| 7.12.1 | a setting to switch off the right tile's glow after two wrong tries |
| 7.12 | the same answers in every game (green and a right word, pink and a wrong phrase), 10 end sentences, games that fit the screen; a card whose picture makes room for bigger text; fixed logo and name; a two-level menu on phones; the voice page in folding sections; `gemini_batch.py` |

The full list is in `CHANGELOG.md`.

---

# Appendix A: coming back after a long break

Work through this list, in order, the first day you come back.

1. **Find your master folder:** the one with your own pictures (`assets/img/words/*.webp`) and voices (`assets/audio/…`), not a zip. If you only have zips, see [10.4](#104-unpacking-a-newer-version-without-losing-your-own-files).
2. **See which version it is:** `grep RELEASE sw.js` and the top of `CHANGELOG.md`.
3. **Check your tools:** `python3 --version`, `ffmpeg -version`, `node --version` ([2.1](#21-what-you-need)).
4. **Run it:** `python3 -m http.server 8000`, open <http://localhost:8000/>, and do the ten-minute tour ([2.4](#24-a-ten-minute-tour)).
5. **Run the builder** and read its counts: `python3 scripts/build_data.py`.
6. **Run the tests:** `npm test`, `python3 tests/spelling_check.py`, `python3 tests/e2e/run.py` ([Part 9](#part-9-testing)). If they pass, the app is healthy.
7. **For voice work,** set the key and check the remembered voice: `export GEMINI_API_KEY=…`, then `python3 scripts/gemini_voice.py status`. It prints the model and voice in use. If `build/gemini/state.json` is gone, choose a voice again with `design` and `use`.
8. **Make your change** with the recipe in this runbook.
9. **Publish** ([11.2](#112-mahbubseprimer-the-real-setup)), then check <https://mahbub.se/primer/> on a phone.
10. **Keep a copy** of the master folder (zip it or commit it).

---

# Appendix B: the older documents

These documents in `docs/` go deeper into single topics. They were written version by version, so a few passages are older than this runbook. **Where they disagree, this runbook is right.** The main known differences:
- the word list now lives in `data/letters.json`, not in `scripts/build_data.py`;
- the stock voice is Gemini, not eSpeak;
- there are 36 spelling parts, not 11.

| Document | About |
|---|---|
| `docs/deploy-mahbub-se.md` | publishing at mahbub.se/primer, in full, with a Safespring/nginx appendix |
| `docs/gemini-voice.md` | the Gemini voice pipeline, in full (17 sections) |
| `docs/voice.md` | the voice options compared; the studio |
| `docs/content-and-audio.md` | the original word list with meanings and notes; how clips were cut |
| `docs/customization-and-backup.md` | everything a family can change; the backup format |
| `docs/architecture.md` | the code's structure (short) |
| `docs/responsive-and-input.md` | screen sizes and input |
| `docs/security-and-privacy.md` | the security model |
| `docs/testing.md` | the tests |
| `docs/art-briefs.md` | exact specifications for the kantha frame and the landscapes |
| `docs/visual-guide.md` and `docs/screenshots/` | pictures of every page |
| `reference/` | the original project report and mockups |
