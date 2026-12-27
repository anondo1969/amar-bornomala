# Architecture

A static site: plain ES modules, no build step and no framework. Everything runs in the browser, and nothing a family adds ever leaves the device.

## Pages

| Page | Address | Script | What it is |
|---|---|---|---|
| `index.html` | `/primer/` | `js/returning.js` · `js/welcome.js` | the welcome page: the first page for new visitors and search engines; returning visitors go straight on to the app before it draws (`?welcome` shows it anyway) |
| `app.html` | `/primer/app` | `js/main.js` | the child's app: the card, the menu, the games; a new visitor is sent to the welcome page first; `#menu` (অ্যাপ মেনু on the settings and about pages) opens it with its menu open |
| `settings.html` | `/primer/settings` | `js/settings/page.js` | the grown-ups' settings, seven sections addressed by `#identity`, `#cards`, `#cards/c25`, `#rhymes`, `#rhymes/r01-03`, `#rhymes/new`, `#rhymes/u01`, `#rhymes/order`, `#voices`, `#games`, `#backup`, `#slate` |
| `about.html` | `/primer/about` | `js/about.js` | why and how, the author, contact |
| `welcome.html` | | none | forwards old links to `/primer/` |
| `bangla-alphabet-list/`, `bangla-number-list/`, `bangla-rhyme-list/` | `/primer/bangla-alphabet-list/` … | none | every card as a plain page, for search engines: picture, then text; written by `build_data.py` (`scripts/catalogue.py`), styled by `css/catalogue.css` |

## Data flow

```mermaid
flowchart LR
  T["text/texts.json<br>every word on screen"] --> X["text.js<br>T('section.key')"]
  S["data/*.json<br>letters, numbers, game sentences,<br>spelling parts, sign outlines"] --> C["content.js<br>buildModel()"]
  I["IndexedDB (store.js)<br>the family's cards, settings,<br>name, picture and recordings"] --> F["content.js<br>readFamily() → applyFamily()"]
  C --> F
  F --> L["main.js · learn.js · quiz.js<br>the child's app"]
  F --> E["settings/*.js<br>the grown-ups' page"]
  E -- "store.updateCard()" --> I
  E -- "BroadcastChannel 'changed'" --> L
  I <--> B["backup.js + zip.js"]
```

`content.js` is the one place where stock content and the family's changes meet. `buildModel()` turns them into plain objects: cards with ordered, visible words, each with its picture, word clip and spelling clip already chosen, so no view merges anything itself. `readFamily()` reads everything a family has changed and builds that model; `applyFamily()` hands the result to the audio and to the page's look. The app and the settings page both use these two functions, so they always agree.

## Modules

| Group | File | Job |
|---|---|---|
| **pages** | `main.js` | the app's state (section, card, word per card), wiring, the first-visit hand-off, the tablet frame |
| | `learn.js` | the learning screen: built once, then updated in place |
| | `quiz.js` · `quiz-engine.js` | the game screens · the game rules (pure, unit-tested) |
| | `welcome.js` · `about.js` | the welcome page · the about page |
| | `returning.js` | a plain script in the welcome page's `<head>`: a returning visitor (the quick mark `markReturning` keeps in `localStorage`) goes on to the app before the page draws |
| | `video.js` | a video's poster, and YouTube's player only after "play" |
| **content** | `content.js` | stock + the family's records → cards (pure); the family's state, read and applied |
| | `store.js` | IndexedDB access, schema migration, record compaction |
| | `backup.js` · `zip.js` | the backup writer and its strict reader · a ZIP writer and a defensive ZIP reader |
| | `card-edit.js` | editing one letter's cards (pure, unit-tested) |
| | `settings-schema.js` | everything a family can change and how it is checked; settings → CSS custom properties; the games' sentences, stock or the family's own |
| **Bangla** | `bn.js` | letters, written blocks, highlights, spelling parts, input checks, and how "spell it" sounds for a word |
| | `spelling.js` | the spelling parts and groups (`data/spelling.json`) and the signs' outlines (`data/sign-glyphs.json`) |
| | `numbers.js` | Bangla digits and the counting drawings |
| **sound** | `audio.js` | playback with cancellation, prompts and sign names, spelling built from parts, the device's voice as a last resort |
| | `media.js` | photo clean-up, recording with a level meter, trimming and WAV encoding |
| **the screen** | `dom.js` | the safe element builder; object URLs for the family's pictures; the app picture to show (`brandSrc`) |
| | `icons.js` | the SVG icon set, and `fillIcons()` for icons marked in the HTML |
| | `picture.js` | word pictures and letter glyphs |
| | `text.js` | every text on screen (`T()`, `fillPage()`), and `loadJson()` for the files next to the app |
| | `messages.js` | the errors the app can explain (`AppError`) and their sentences |
| | `settings/*.js` | the seven settings sections (`identity`, `cards`, `rhymes`, `voices` with the `studio`, `games`, `backup`, `slate`) and their shared widgets (`ui.js`) |

### One rule for imports

`text.js` and `spelling.js` load their files before anything that imports them runs (a top-level `await`), so every text and every spelling part is ready at once. A module like that must never sit in an import cycle, or loading can stall. So imports run one way: `spelling.js` imports only `text.js`, `bn.js` imports `spelling.js`, and nothing those two import imports them back.

## Storage

IndexedDB database `okkh-v1` (the name is kept from earlier versions), schema 2.

| Store | Key | Holds |
|---|---|---|
| `cards` | card id (`v01`, `c25`, `n020`) | a letter: `letterAudioBlob`, `words[wordId]` {imageBlob, audioBlob, spellingBlob}, `customWords[]` {id, word, ...media}, `primary`, `hidden[]`; a number: `word`, `imageBlob`, `numberAudioBlob` |
| `meta` | name | `settings`, `branding` {title, sizes, imageBlob}, `uiAudio` {prompt and sign-name clips}, `tallies`, `onboardingComplete` |

Every record passes through `compactCardRecord()` on its way in and out, which keeps only known, well-formed fields. Schema 1 records (v6) are migrated by `migrateCardRecord()`: a changed word becomes the card's own first word, with its picture and recordings. Card edits use `store.updateCard(id, mutate)`, a read-modify-write inside one transaction.

## Rendering rules

- No `innerHTML`, `outerHTML`, `insertAdjacentHTML` or `document.write` anywhere; `dom.js` builds elements and sets text with `textContent`. The pages' Trusted Types policy makes any accidental use fail loudly.
- No display text in the code: every word on screen comes from `text/texts.json` through `T()` or `data-text`. A unit test enforces it.
- Screens are built once and updated in place, so focus and animations survive taps.
- Styles come only from the stylesheets; values that change (sizes, levels) are set as CSS custom properties, which the security policy allows.
- Colouring part of a Bangla cluster is unreliable across browsers, so a highlight always covers a whole written block (চাঁ in চাঁদ).

## Generated data

| File | Made by | When |
|---|---|---|
| `data/letters.json`, `data/numbers.json` (ids, spelling texts, picture and clip paths) | `scripts/build_data.py` | after any change to words, pictures or clips |
| `data/sign-glyphs.json` (the signs' outlines) | `scripts/make_sign_glyphs.py` | only if the font changes |
| `assets/img/words/README.md` (which pictures exist) | `scripts/build_data.py` | with the data |
| the `CONTENT` version in `sw.js` | `scripts/build_data.py` | with the data |
| the list pages and `sitemap.xml` | `scripts/build_data.py` (`scripts/catalogue.py`) | with the data |

## Offline

`sw.js` precaches the pages, code, data and texts (the `SHELL` list) and, by reading the data files, every stock picture and clip. Pages are fetched from the network first, so updates arrive when online; everything else comes from the cache first. Two versions decide when installed copies update: `RELEASE`, raised by hand for every release, and `CONTENT`, stamped by `build_data.py` whenever the data, the texts or any file in `assets/` changes (a file replaced under the same name too).
