# আমার বর্ণমালা · Amar Bornomala · My Bangla Alphabet


![The og card](assets/img/og-card-nakshi.jpg)

A private, offline web app that teaches young children the Bangla alphabet, rhymes, and the numbers ০ (0) to ১০০ (100), in their own family's words, pictures and voices.

**Use it:** [mahbub.se/primer](https://mahbub.se/primer/). Free, no account, nothing leaves the device. Version 8.12.2.

| Phone, upright | Phone, sideways | Tablet, sideways |
|:---:|:---:|:---:|
| ![The চাঁদ card on a phone held upright](docs/images/phone-portrait.jpg) | ![The বাঘ card on a phone held sideways](docs/images/phone-sideways.jpg) | ![The অজগর card on a tablet held sideways, inside the kantha frame](docs/images/tablet-sideways.jpg) |

| iPad, upright | Computer |
|:---:|:---:|
| ![The অজগর card on an iPad held upright, inside the kantha frame](docs/images/ipad-portrait.jpg) | ![The মা card on a computer, with a painted landscape around it](docs/images/desktop.jpg) |

## What it is

Children of Bangladeshi families abroad usually hear Bangla first at home, in the speech of their own family. আমার বর্ণমালা teaches them its letters through that same speech. It comes ready to use, with watercolour pictures and a soft Bangladeshi Bangla voice, and a family can replace every word, picture, voice and sentence with its own. The alphabet stays the one everybody writes; the words, the faces and the voices become the family's.

## What it does

- **One big card at a time:** the letter, a picture and a word. Tap to hear it. **বানান** spells the word the way a teacher spells aloud in a Bangladeshi classroom: every letter and sign, with কার, ফলা, রেফ and যুক্তবর্ণ.
- **The whole alphabet and ১ to ১০০:** 11 vowels and 39 consonants, most with more than one word; the numbers in two parts, each with a colourful picture of exactly that many things.
- **ছড়া:** rhymes, one card per verse, each with its own painting, shown whole: the first is Sukumar Ray's বোম্বাগড়ের রাজা in 15 cards, with its title and author on the first card. New rhymes are added with one command ([docs/rhymes.md](docs/rhymes.md)). A family can also make rhymes of their own in settings (a name and a writer, and cards with their lines and their voice, a picture if they like), change or delete them, and choose the order of all rhymes in the menu.
- **Games:** listen and choose, picture and word, a mixed round, and **ছবিতে গুনে সংখ্যা মেলাই**: count the things in a number's picture and touch the number, in ten levels from ১–১০ to ৯১–১০০, and a final test, চূড়ান্ত, with all of ১–১০০. **শুনে সংখ্যা খুঁজি** has the same levels, by ear. The consonant games go row by row through the chart, in nine levels (ক খ গ ঘ ঙ … য র ল … ৎ ং ঃ ঁ) with three tiles each, and a final level with five from all 39; the vowel games offer pairs, or three of a group. A right answer turns green and earns praise, a wrong one turns pink with a gentle phrase, a hint picture helps after a miss, and the praise does not repeat until all of it has been heard. Below every game, one button opens the menu and another the settings.
- **Made by the family:** rename the app and give it the child's photo; add words, photos and meanings to any letter; record every letter, word, number and game sentence in a parent's or grandparent's voice. The voice studio records them one after another in one sitting.
- **Private and offline:** no account, no ads, no tracking. Photos and recordings stay on the device, and one backup file carries everything to another device. After the first visit it works without internet, and it can be installed like an app.
- **A welcome page and an about page** for new visitors and for search engines, with an optional video that loads from YouTube only when someone presses play. The welcome page, and settings → স্লেট, show the slate at a glance: a picture of it with numbered notes, upright on a phone. Plain lists of every card ([the alphabet](https://mahbub.se/primer/bangla-alphabet-list/), [the numbers](https://mahbub.se/primer/bangla-number-list/), [the rhymes](https://mahbub.se/primer/bangla-rhyme-list/)) and a sitemap help search engines find the pictures.
- **Every word on screen in one file:** `text/texts.json`, one section per place in the app.

## For families

| The welcome page | A card, as the family makes it | The voice studio |
|:---:|:---:|:---:|
| ![The welcome page](docs/screenshots/phone/01-first-launch.jpg) | ![Editing the কলম card: word, meaning, picture and voices](docs/screenshots/phone/16-settings-cards-c01.jpg) | ![The voice studio](docs/screenshots/phone/18-settings-voices-studio.jpg) |

1. **Open** [mahbub.se/primer](https://mahbub.se/primer/). The welcome page offers two ways in: start with the ready-made content, or make it your own first.
2. **Make it yours** in the settings (the gear at the top): **সাজাই** for the app's name and picture, **কার্ড** for each letter's words, pictures, meanings and voices, **ছড়া** for the rhymes' pictures and voices, your own rhymes and their order, **কণ্ঠ** for the voices and the game sentences, **খেলা** for the games, **ব্যাকআপ** for backups, **স্লেট** for the child's slate (what it shows, and how big: the letter and word, the rhymes' text, the tiles).
3. **Keep a backup** (ব্যাকআপ) after an evening of recording. The file is yours alone; restore it on a new phone, or send it to a grandparent so their voice can be added too.
4. **Install it** from the browser's menu ("Add to Home Screen"), so it opens like an app and works offline.

The full guide for families: [docs/customization-and-backup.md](docs/customization-and-backup.md).

## For developers

### Run it

The app is static files, but the microphone, the device storage and the offline cache need a secure origin, so serve the folder instead of opening `index.html` directly:

```bash
python3 -m http.server 8000     # or: npm start
# open http://localhost:8000/
```

Any static host works: GitHub Pages, Netlify, Cloudflare, or a sub-folder of another site (mahbub.se serves it at `/primer/`). `_headers` carries the security headers for hosts that read it.

### Project layout

```text
index.html     the welcome page, at the app's own address: the first page for new visitors and search engines
app.html       the child's app: the card, the menu, the games
settings.html  the grown-ups' settings: সাজাই · কার্ড · ছড়া · কণ্ঠ · খেলা · ব্যাকআপ · স্লেট
about.html     why and how, the author, contact
welcome.html   forwards old links to index.html
bangla-alphabet-list/ · bangla-number-list/ · bangla-rhyme-list/ · sitemap.xml
               every card as a plain page, for search engines (written by build_data.py; do not edit)
sw.js          the offline cache (raise RELEASE for every release) · manifest.webmanifest · _headers

text/texts.json  every word on screen, one section per place in the app (text/README.md)
data/          letters.json · numbers.json · rhymes.json · ui.json · spelling.json · sign-glyphs.json · files.json (made by build_data.py)
css/           base.css (colours, slate, blocks, the video, the slate at a glance) · child.css · settings.css · about.css · welcome.css · catalogue.css (the list pages)
js/            the pages:   main.js (app) · learn.js · quiz.js · quiz-engine.js · welcome.js · about.js · video.js
               the content: content.js · store.js · backup.js · zip.js · card-edit.js · settings-schema.js
               Bangla:      bn.js · spelling.js · numbers.js
               sound:       audio.js · media.js
               the screen:  dom.js · icons.js · picture.js · text.js · messages.js
js/settings/   page.js · ui.js · identity.js · cards.js · rhymes.js · voices.js · studio.js · games.js · backup.js · slate.js
assets/        audio/ · img/ · guide/ · icons/ · fonts/
scripts/       build_data.py (after any content change; catalogue.py writes the list pages) · rhymes.py (add and manage rhymes) · voice, picture and font tools
tests/         unit/ (node --test) · e2e/ (Playwright) · checks for pictures, spelling, voices and search data
docs/          RUNBOOK.md and topic guides · images/ · screenshots/
reference/     the original project report and mockups
```

How the modules fit together: [docs/architecture.md](docs/architecture.md).

### Content, texts, pictures and voices

- **Words:** `data/letters.json`. After any change, run `python3 scripts/build_data.py`; it fills in ids, spelling texts and file paths, and gives the offline cache a new version.
- **Pictures and voices** are files named after each card's id: `assets/img/words/c01-2.webp` and `assets/audio/words/c01-2.m4a` for card `c01-2`.
- **Rhymes:** one command adds a rhyme from a folder with its `poem.txt`, pictures and (optional) recordings: `python3 scripts/rhymes.py add ~/rhymes/khoka`. It also updates, reorders and removes rhymes; the guide is [docs/rhymes.md](docs/rhymes.md).
- **Texts on screen:** `text/texts.json`. Change the words freely; keep the keys and any `{placeholder}`.

Step by step, with every route for voices (Gemini, single takes, a family's own): [docs/RUNBOOK.md](docs/RUNBOOK.md), Parts 4 and 5.

### Tests

```bash
npm test                            # unit tests (node --test)
python3 tests/e2e/run.py            # the browser suite: drives the real app on a phone, tablet and desktop
python3 tests/e2e/subpath.py        # the app in a sub-folder, as on mahbub.se/primer
python3 tests/pictures_check.py     # pictures are found by their audio name
python3 tests/spelling_check.py     # every card shows its letter in full
python3 tests/voice_pipeline.py     # every clip the app can play has a voice
python3 tests/crawl_check.py        # sharing and search information is complete (share card, list pages, sitemap.xml)
```

The browser tests need `pip install playwright pillow` and `playwright install chromium`. What each one covers: [docs/testing.md](docs/testing.md).

### Publish a new version

1. Run `python3 scripts/build_data.py` and the tests.
2. Raise `RELEASE` in `sw.js` (and `version` in `package.json`), so installed copies fetch the new files.
3. Upload the folder. For mahbub.se, see [docs/deploy-mahbub-se.md](docs/deploy-mahbub-se.md).

## Documentation

| Guide | What is in it |
|---|---|
| [docs/RUNBOOK.md](docs/RUNBOOK.md) | everything, step by step: running, content, voices, spelling, settings, design, testing, publishing, troubleshooting |
| [docs/architecture.md](docs/architecture.md) | the code: pages, modules and how data flows |
| [docs/customization-and-backup.md](docs/customization-and-backup.md) | for families: making the app your own, and backups |
| [docs/content-and-audio.md](docs/content-and-audio.md), [docs/gemini-voice.md](docs/gemini-voice.md), [docs/voice.md](docs/voice.md) | words, pictures and the voices |
| [docs/rhymes.md](docs/rhymes.md) | ছড়া: adding, changing and removing rhymes with `scripts/rhymes.py` |
| [docs/art-briefs.md](docs/art-briefs.md), [docs/visual-guide.md](docs/visual-guide.md), [docs/responsive-and-input.md](docs/responsive-and-input.md) | the look, the art and every screen size |
| [docs/security-and-privacy.md](docs/security-and-privacy.md) | what stays on the device, and why the code is built that way |
| [docs/testing.md](docs/testing.md) | what the tests cover |
| [docs/deploy-mahbub-se.md](docs/deploy-mahbub-se.md) | publishing at mahbub.se/primer |
| [text/README.md](text/README.md) | changing the words on screen |
| [CHANGELOG.md](CHANGELOG.md) | every version |

## Credits

Made by Mahbub Ul Alam (আনন্দ), Stockholm, for his own child first. Most of the code was written with Claude (Anthropic), the ready-made pictures were made with ChatGPT (OpenAI) and the ready-made voices with Gemini (Google). The font is Noto Serif Bengali (SIL Open Font License 1.1, `assets/fonts/OFL.txt`).

## Research Paper

![The og card](assets/paper/paper-overview.svg)

### Citation:

Please acknowledge the following work in papers or derivative software:

Mahbub Ul Alam (2026). Amar Bornomala (My Bangla Alphabet): a family-voiced primer built with AI to explore the distance between standard and everyday Bangla in Bangladesh. [Preprint]. arXiv. [https://doi.org/10.48550/arXiv.2612.48362](https://doi.org/10.48550/arXiv.2612.48362)

```bibtex
@misc{alam2026primer,
  title         = {{Amar Bornomala (My Bangla Alphabet): a family-voiced primer built with AI to explore the distance between standard and everyday Bangla in Bangladesh}},
  author        = {Alam, Mahbub Ul},
  year          = {2026},
  month         = dec,
  howpublished  = {arXiv preprint arXiv:2612.48362},
  eprint        = {2612.48362},
  archivePrefix = {arXiv},
  primaryClass  = {cs.HC},
  doi           = {10.48550/arXiv.2612.48362},
  url           = {https://arxiv.org/abs/2612.48362},
  note          = {\url{https://doi.org/10.48550/arXiv.2612.48362}}
}
```

## License

MIT. Bundled third-party material: glyph outlines of ং ঃ ঁ and অ from GNU FreeSerif (GPL with the font exception, used as images).
