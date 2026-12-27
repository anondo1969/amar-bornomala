# Testing

*The runbook ([RUNBOOK.md](RUNBOOK.md), Part 9) has the same information in context.*

## Unit tests

```bash
npm test          # node --test tests/unit/*.test.mjs  (Node 20+)
```

`tests/unit/logic.test.mjs` (62 tests) covers the pure modules:

- content counts and Unicode NFC;
- spelling tokens;
- highlight rules (ড vs ড়, য vs য়, conjuncts, vowel signs);
- input validation;
- merging own words, first word, hidden words and photos;
- number words;
- v6 migration;
- settings sanitizing;
- ZIP round trip and damaged archives;
- backup round trip;
- v6 backups;
- a hostile backup;
- the easy and hard test groups;
- the games' levels: the consonants' nine levels of their own sizes and চূড়ান্ত (three letters of the level by default, never more than it has; five of all 39 in চূড়ান্ত, without sound-alike letters unless allowed), three letters of the group in the vowels' hard game, and the counting game's levels and answers in the listening number game;
- ০ (শূন্য) is a card only: no test asks for it or offers it;
- no-repeat rounds;
- distinct picture-test options;
- the voice studio's item list;
- which spelling plays (own recording, recorded parts, ready-made clip), and that with the family's recordings switched off for spelling only the app's clips play;
- every word has a picture file or the stock picture, never an emoji;
- the game sentences: accepted wording, the family's words merged over the stock ones, backups;
- the family's own rhymes: their ids and text, what a stored rhyme keeps (bad lines, empty cards, too many cards), their place in the menu after the app's rhymes and in the family's order (the app's rhymes unchanged), the order setting, a backup round trip, a hostile backup, and merging a backup that has a different rhyme under the same id;
- merging a letter: both devices' own cards kept, a taken id renumbered, the same word not doubled, the newer letter's default, order and app cards kept, at most 100 own cards (also the most a backup brings for one letter);
- the texts: every word the pages, the code and the list pages (`scripts/catalogue.py`) show is in `text/texts.json`, with its placeholders, and nothing there is left unused.

## Browser test

```bash
pip install playwright pillow && playwright install chromium
python3 tests/e2e/run.py            # add --shots to refresh docs/screenshots/
```

`tests/e2e/run.py` serves the folder on localhost and drives the real app in headless Chromium with a fake microphone. The 23 checks (see the list printed by the test):

1. the first-launch choice appears once;
2. tabs, blocks, alternative words (tap again, “আরেকটি শব্দ”), highlight, sign glyphs;
3. both number parts and the range chips;
4. a listening round: a double tap advances one question only, and the round reaches the end screen;
5. a picture and word round: a wrong word turns red;
6. the mixed test mixes letters and numbers, the listening number game has the counting game's levels (স্তর ৪ is ৩১–৪০), and Escape closes; the consonant games have nine levels and চূড়ান্ত, with three tiles of the level (five of all 39 in চূড়ান্ত), and the tile setting changes them and the vowels' hard game;
7. below every game screen, the menu (opening at the games) and the settings (opening at খেলা); with their locks on, a tap only shows a hint and a long press acts, and letting go presses nothing that opened under the finger;
7b. অ্যাপ মেনু at the foot of the settings and about pages, between the slate and the other page: it opens the slate with its menu open; back closes the menu, then returns to the page; on a phone the three buttons are one under another, equally wide;
8. title validation and an own main picture;
9. the card editor: add a word, make it first, add a photo, record in the browser, hide a word, upload a letter recording;
10. the child page shows those changes;
11. 21 voice rows, and test settings save;
12. game sentences reworded in settings are what the tests show (start, wrong answer, end screen), and can go back;
13. spelling uses a recorded আ-কার in কলা, and the switch turns that off;
13b. a rhyme of the family's own, two cards with sample text, the default picture, the fake microphone's tone and the suggested লোকছড়া as its writer: kept only when complete, shown in the ছড়া menu, moved in the order (with the app's rhymes), changed, and deleted only after its warning; the app's rhymes cannot be deleted;
14. the voice studio: one tap records, stops by itself, saves and moves on;
15. backup export (checks the ZIP's contents);
16. offline: reload with the network off;
17. restore on a fresh browser;
18. a v6 backup restored from the first-launch screen;
19. a hostile backup: script-bearing text, fake image, unknown ids and absurd settings are skipped, and nothing runs;
20. tablet and desktop put the slate beside the board;
21. every visible control has an accessible name;
22. the list pages, on a phone and a computer: every letter's cards in the app's order under স্বরবর্ণ and ব্যঞ্জনবর্ণ, the numbers ০ to ১০০, every rhyme with its title, author and verses; every picture loads, with alt text and its real proportions, and every card's text is below its picture; nothing is wider than the screen; `sitemap.xml` names each list's pictures; the welcome and about pages end with the three links;
23. no page errors and no CSP or Trusted Types violations on any page.

## Limits

The open-source Chromium used by Playwright cannot decode AAC, so the stock `.m4a` clips are not heard in the browser test. Recorded WAV clips are, and the playback paths are the same. Check sound on a real phone before a release, especially iOS Safari, where the silent switch and audio unlocking behave differently.

## Pictures

```bash
python3 tests/pictures_check.py
```

This adds sample pictures to a throwaway copy of the app:
- `c01.png`, `c01-2.JPG` and `v02.jpeg`;
- `c28.svg` next to `c28.png`;
- a broken `c13.png`;
- a number picture `014.png`.

It then runs the builder and opens the app to check that:
- each picture is found by its audio name, and `.svg` wins over `.png`;
- the broken file falls back to the stock picture, as does every other word;
- ১৪ shows its picture and ৭ keeps its counting drawing;
- the offline cache version changes when a picture is added or replaced.

## Rhymes

```bash
python3 tests/rhymes_check.py
```

On a throwaway copy of the app, this runs the whole rhyme framework (`scripts/rhymes.py`, see [rhymes.md](rhymes.md)). The copy keeps only the app's first rhyme, so the check works however many rhymes the app has:

- **poem.txt:** both forms are read (numbered verses with the title and author as the first lines, and stanzas under `শিরোনাম:` and `লেখক:`), and a rhyme with a verse that has no picture is refused.
- **Adding:** a second rhyme is added from pictures made on the fly (upright, wide and square, one named with a Bangla digit) and one recording. The check covers `data/rhymes.json`, the files in its folder (`assets/rhymes/r02/` when the first rhyme is `r01`), the small pictures, the shared chime and the audio standard.
- **Offline update:** the offline copy is updated, and the new rhyme's files are downloaded while not one unchanged file is.
- **In the app:** the ছড়া menu shows a cover per rhyme, and a cover opens its rhyme. The arrows stay in the rhyme, and the wide picture is whole. Settings → ছড়া lists both rhymes and marks the verses without a voice.
- **Managing:** `move`, `update`, `remove` and `add` again (a removed rhyme's id is never given again), then `check` and `list`.

Needs Pillow, ffmpeg and Playwright.

## Publishing in a sub-folder

```bash
python3 tests/e2e/subpath.py
```

This exports the app into `<tmp>/site/primer` next to a stand-in website, and serves both the way Cloudflare Workers does: 307 redirects for `/primer` and `*.html`, and the site's own 404 page. It checks that:
- the website at `/` is untouched;
- the app runs at `/primer/`;
- the offline cache covers `/primer/` only and holds no redirected responses;
- the list pages and `sitemap.xml` are published, and the lists' pictures and links work from `/primer/`;
- the app, settings and about pages open offline.

## Sharing and search

```bash
python3 tests/crawl_check.py
```

This checks that `index.html` has a title, description, canonical address, Open Graph and X/Twitter tags and valid structured data. For every page with a share card (`index.html`, `app.html`, `about.html`, `settings.html`), it checks that the card exists, has the size the page declares, and is under 300 KB. It also checks:
- that `settings.html` says `noindex`;
- the list pages `build_data.py` writes (`bangla-alphabet-list/`, `bangla-number-list/`, `bangla-rhyme-list/`): each has its own canonical address, a title and a description, and may be indexed;
- `sitemap.xml`: valid XML that lists the welcome page, the about page and the three lists, with at most 1000 pictures per page, none twice, and every one a file in the app.

## Spelling

```bash
python3 tests/spelling_check.py
```

`tests/spelling-cases.json` holds 26 words with their spelling, with and without connectors, as the app produces it. This checks that the content builder spells them identically, and that every card in `data/letters.json` contains its letter in full form.

## Voice pipeline

```bash
python3 tests/voice_pipeline.py
```

This runs the Gemini scripts for real on a throwaway copy of the app, with tones instead of speech (no key, no network): design, use, generate every set, install, then add a word. It then proves four things:
- every letter, word (all alternatives and added words), spelling, number, prompt, praise line and sign name has a clip in the app's data;
- all of them are served over HTTP;
- in the app, alternative words fetch their own word clip and spelling clip;
- the added word does too.

## Scripts

The Python scripts have offline self-checks:

- `python3 scripts/make_voice.py --dry-run` lists the 354 clips.
- `python3 scripts/make_voice.py --engine tone --out /tmp/t` runs the whole clean-up pipeline without a speech engine.
- `python3 scripts/voice_from_backup.py BACKUP.zip --dry-run` shows which recordings would become stock.
- `python3 scripts/fetch_font.py --from FONT.zip --out /tmp/f` tests the font path without downloading.
- `GEMINI_FAKE=1 python3 scripts/gemini_voice.py generate --only letters --batch 10` (on a copy of the app) runs the Gemini workflow with tones instead of speech: batching, cutting, resume, `status` and `install`. The same variable works for `scripts/gemini_add.py`.

## Screenshots

```bash
python3 tests/e2e/screens.py
```

This photographs every child page and every settings page on a phone (390×844), a tablet (820×1180) and a desktop (1440×900), plus the landscape layouts. The images go to `docs/screenshots/<device>/`, with contact sheets `docs/screenshots/sheet-*.jpg`. It also makes the five device pictures at the top of the README and in the runbook (`docs/images/phone-portrait.jpg` and the others): one card on each kind of screen, listed in `PICTURES` in the script.
