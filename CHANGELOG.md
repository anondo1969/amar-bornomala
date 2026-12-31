# Changelog

## 8.12.2 (2026-12-31)

Added research paper info.

## 8.12.1 (2026-12-14)

The app's menu is one tap away from settings and the about page, and is named the same everywhere.

- **অ্যাপ মেনু at the foot of the settings and about pages,** between the two buttons that were there: বর্ণমালার স্লেটে ফিরি, **অ্যাপ মেনু**, কেনো এই অ্যাপ? on the settings page, and আমার বর্ণমালার স্লেটে যাই, **অ্যাপ মেনু**, অ্যাপ সেটিংস on the about page. It opens the slate with its menu open, at the current card's section (its icon is the cards of the menu's own সব ভাগ button). Back closes the menu, and back again returns to the page.
  - **On a phone** (up to 640 px wide, where the three do not fit in one row) the three buttons stand one under another, each as wide as the others, so none is left alone on a line (`.stack-narrow` in `css/base.css`).
  - **In the code:** the link is `app.html#menu`; `boot` in `js/main.js` opens the menu and takes `#menu` out of the address first, so that a reload or going back does not open it again.
- **The games' menu button is now অ্যাপ মেনু** (before: মেনু), like the new buttons. It still opens the menu at its games, and keeps its lock.
- **Texts:** two new, `settings.page_menu_link` and `about.last_menu_link` (both অ্যাপ মেনু), and one reworded, `games.menu` (মেনু → অ্যাপ মেনু). All are in `text/texts.json`, to reword freely.
- **A new version (8.12.1),** so installed copies fetch the new pages, code and texts.
- **Docs:** the runbook (trying the app, the browser checks) and `docs/testing.md`.
- **Tests:** a new browser check (43): on a phone, the settings and about pages end with the three buttons in order, with their icons, one under another and equally wide; অ্যাপ মেনু opens the slate with its menu open and without `#menu` in the address; back closes the menu, and back again returns to the page. The games' check now reads অ্যাপ মেনু on their menu button (from `text/texts.json`, as before).

## 8.12.0 (2026-12-13)

A family can now make rhymes of their own, and put all the rhymes in the order they like.

- **The app's ten rhymes are as they were.** Their text, pictures, voices, cards and settings pages work exactly as before. They can never be deleted: no button anywhere deletes them, and their pages in Settings → ছড়া now say so in one line (`settings-rhymes.oyaper_chhora_muchha_jay_na`). The only new thing a family can do with them is move them in the menu.
- **Settings → ছড়া → নতুন ছড়া বানাই: a rhyme of your own.** One page, in the style of the other settings:
  - **ছড়ার নাম ও লেখক:** both are needed (each up to 50 characters), and both show on the rhyme's first card, like the app's rhymes. For a rhyme whose writer is unknown, one that came down by word of mouth, a button under the field writes **লোকছড়া**, as the app's own folk rhymes say.
  - **A panel per card (কার্ড ১, কার্ড ২ …):** its **চরণ** (one line per line of the rhyme, up to 6 lines of up to 60 characters; any language, as the family writes it), its **কণ্ঠ** (needed: record it in the browser or upload a file, up to five minutes, as for the app's verses) and its **ছবি** (optional; taken or chosen, kept whole like a verse's picture). Beside the fields, a preview like the child's slate follows what is typed.
  - **Cards can be added** (নতুন কার্ড যোগ করি, up to 30), **moved** up or down and **removed** (a card with something in it asks first; a rhyme keeps at least one card).
  - **Nothing is stored until ছড়াটি রাখি,** and only when the rhyme has its name and writer and every card its lines and its voice. Otherwise the page lists what is missing, marks each field with its own message, and puts the cursor on the first one. **বাতিল** throws the changes away (it asks first when there are any).
  - **Nothing is lost by wandering off:** going to another section keeps what was typed and recorded while the settings page is open, and the list of rhymes says which rhyme has changes not yet kept, with আবার খুলি. Closing or reloading the page with such changes asks first.
  - **Without a picture of its own,** a card shows the new own-rhyme picture: `assets/rhymes/own-rhyme.webp` (1200 × 1500, 4:5 like most rhyme pictures; an open book with a little song) and `own-rhyme.thumb.webp` (320 × 400) on the tiles. It is a placeholder: replace both files under the same names, then run `build_data.py`. Both are in the offline copy.
- **The same ছড়া menu for all rhymes.** A family's rhyme gets a cover like the app's rhymes and plays like them: its cards in order, the arrows inside the rhyme, its lines lit while the family's recording plays, the picture whole. In Settings → ছড়া it is on the same list, marked নিজের ছড়া, and opens in its editor.
- **Changing and deleting a rhyme of your own.** A tap on it on the list opens the same editor with everything in place. At the bottom, **ছড়াটি মুছে ফেলি** asks in a dialog that says what goes for good (its cards, lines, voice and pictures, from this device; only a backup can bring it back). The delete button there works only once **আমি বুঝেছি: ছড়াটি চিরতরে মুছে যাবে** is ticked, and **না, রেখে দিই** has the keyboard, so a stray tap or Enter keeps the rhyme.
- **ছড়ার ক্রম বদলাই: the order of all rhymes in the menu,** the app's and the family's own alike. One row per rhyme with its place and two arrows; each move is kept at once, and the keyboard stays on the moved rhyme. **অ্যাপের ক্রমে ফিরি** goes back to the app's order: the app's rhymes as they come, then the family's own as they were made. The new setting is `rhymeOrder` (a list of rhyme ids; ids that no longer exist do no harm).
- **মিশিয়ে নিই keeps both devices' own cards of a letter.** Until now, merging a backup took a letter whole from whichever side had changed it last, so the other side's own cards of that letter were lost (two parents each adding a card to ব kept only one). Now the newer version of the letter still decides its app cards' pictures and voices, the default card, the order, deleted app cards and the letter's voice, but the own cards of the other side are added to it, after its cards:
  - **a clashing id gets the next free one:** both phones' first own card of ব is `c23-u1`; the one coming in becomes `c23-u2` (an id that the order or the default still names counts as taken);
  - **a card is never doubled:** an own card with the same word as one already there is the same card;
  - **the help text says so** (`settings-backup.sob_bodole_dii_ei`, which also no longer says that মিশিয়ে নিই only fills in what is not personal);
  - **the one cost:** an own card deleted on one device comes back when a backup that still has it is merged; delete it again;
  - **more own cards per letter in a backup:** up to 100 (before: 20, and any more were dropped without a word); more are counted as skipped. Numbers have no own cards and work as before.
  - In the code: `mergeLetter` in `js/backup.js`, `OWN_CARDS_PER_LETTER` in `js/store.js`.
- **Backups** carry the family's rhymes whole (each as an entry of `cards` with its name, writer, cards, `u01-02-verse.wav` and `u01-02-photo.webp`) and the order (with the settings, restored by সব বদলে দিই). **মিশিয়ে নিই** keeps both when a backup brings a different rhyme under an id this device already uses (made on another device): it comes in under a new id. Everything is checked like the rest of a backup: names and lines must be acceptable text, recordings real WAV files, pictures real pictures (restored whole, not cut square), at most 30 cards and 100 rhymes. (A rhyme without a writer or a voice, say from a file edited by hand, still comes back with its lines; the editor asks for them when it is next changed.) The format stays 7: an older app skips these rhymes as unknown cards. The erase-everything warning and the backup's description now name the rhymes too (`settings-backup.ei_dibhaiser_sob_nijer`, `nam_chhobi_shobd_sob`).
- **In the code:** a rhyme of the family's own is a record `u01`, `u02` … in the `cards` store, with its cards by place (`u01-01` …), so it never meets the app's ids (`js/store.js`: `isOwnRhymeId`, `cleanRhymeText`, `OWN_RHYME`, `nextOwnRhymeId`, and `compactCardRecord`, which keeps only well-formed parts). The model puts all rhymes in one list in the family's order (`js/content.js`: `ownRhyme`, `orderRhymes`, `OWN_RHYME_PICTURE`). The settings page is `js/settings/rhymes.js` (the editor, the order page and the delete dialog); `photoPicker` (`js/settings/ui.js`) can now word its messages for a picture kept later, and the icons have `arrowUp` and `arrowDown`. A note's icon is no longer squeezed by a long note.
- **Texts:** 70 new texts in `settings-rhymes` (the list's two buttons, the editor, its checks and messages, the order page and the delete dialog), and three reworded backup texts: the two above and the restore dialog's help (`sob_bodole_dii_ei`). All are in `text/texts.json`, to reword freely.
- **A new version (8.12.0),** so installed copies fetch the new code, texts and picture.
- **Docs:** the runbook (the seven settings sections, where family data is stored, rhymes, backups, the settings table with `rhymeOrder`, the tests), `docs/rhymes.md`, `docs/customization-and-backup.md`, `docs/testing.md`, `docs/architecture.md` and the README.
- **Tests:** nine new unit tests (62): the family's rhymes' ids and text, what a stored rhyme keeps; their place in the one list after the app's rhymes and in the family's order, with the app's rhymes unchanged; the order setting; a backup round trip; a hostile backup; merging a backup with a different rhyme under the same id; merging a letter with both devices' own cards (by itself and through a restore); a letter bringing up to 100 own cards. Two new browser checks (42). One makes a small rhyme of two cards with sample text, the default picture, the fake microphone's tone as its voice and the suggested লোকছড়া as its writer: nothing is kept until it is complete; it shows and plays in the ছড়া menu; it is moved to the top of the order with an app rhyme moved too, and back; it is changed (kept only with ছড়াটি রাখি); the app's rhymes have no delete; and it is deleted only after the warning is confirmed. The other merges a backup into another device whose ব has its own card under the same id: both own cards stay, the incoming one as c23-u2 with its voice. The backup checks now carry a rhyme of the family's own and the order to a fresh browser.

## 8.11.0 (2026-12-12)

Tried out with a child: the games now go in smaller steps.

- **The consonant games have levels, like the counting game.** শুনে ব্যঞ্জনবর্ণ খুঁজি and ছবি–শব্দ মিলাই: ব্যঞ্জনবর্ণ first ask which of nine **স্তর** to play. Each is a row of the chart, and they differ in size on purpose:
  - ১ ক খ গ ঘ ঙ, ২ চ ছ জ ঝ ঞ, ৩ ট ঠ ড ঢ ণ, ৪ ত থ দ ধ ন, ৫ প ফ ব ভ ম, ৬ য র ল, ৭ শ ষ স হ, ৮ ড় ঢ় য়, ৯ ৎ ং ঃ ঁ;
  - and last **চূড়ান্ত স্তর**, the hard final level, with all 39 mixed.
  - **No সহজ or কঠিন any more:** the level is the whole choice and starts the game. The grid looks like the counting game's: each level shows its letters under its number (ং ঃ ঁ drawn without a dotted circle), and চূড়ান্ত comes last, across the width. In the picture game the grid keeps the game's short note at the top.
  - **Three tiles in স্তর ১–৯,** all from the level: letters in the listening game, their words in the picture game. য র ল and ড় ঢ় য় always show all three. A level's own letters all come, even those that sound alike (শ ষ স হ is a level of its own). The letters offered least so far in the round come first, so every letter of a level gets its turn.
  - **Five tiles in চূড়ান্ত,** from all 39, as the old কঠিন did (with four by default). In the listening game, letters that sound alike (জ/য, ন/ণ, শ/ষ/স) still stay apart unless a setting allows them.
  - **As many questions as before:** প্রতি খেলায় প্রশ্ন (১০) and ছবি–শব্দ খেলায় প্রশ্ন (৫), in every level.
  - The rules are in `js/quiz-engine.js` (`CONSONANT_LEVELS`, `consonantLevel`, `letterOptions`), the grid in `js/quiz.js` (`chooseLetterLevel`).
- **শুনে সংখ্যা খুঁজি has the counting game's levels and answers.** First one of ten স্তর (১–১০ … ৯১–১০০) or চূড়ান্ত (১–১০০), then সহজ: two neighbouring numbers, the smaller first; or কঠিন: five of the level's numbers. These are exactly the rules of ছবিতে গুনে সংখ্যা মিলাই; only the number is heard instead of counted. Its line in the menu now says so: দশটি স্তর আর চূড়ান্ত খেলা, ১ থেকে ১০০ পর্যন্ত.
  - **The পুরো কিবোর্ড answer is gone,** with the old সহজ (১–৩০) and কঠিন (৩১–১০০). Its setting, সংখ্যার খেলায় উত্তর, is no longer in settings, and a stored or restored `quizMode` is simply dropped.
- **The vowel games' কঠিন: three tiles by default.** The two groups stay as they were (অ আ ই ঈ উ and ঊ ঋ এ ঐ ও ঔ), but each question now offers three letters of the answer's group instead of all five or six. The choice says so: প্রতিবার দল থেকে ৩টি বর্ণ। সহজ (pairs) is unchanged, and so is শুনে বর্ণ–সংখ্যা মিলাই.
- **Settings → খেলা:**
  - **বর্ণের খেলায় প্রত্যেকবার কয়টি করে অপশন থাকবে?** (new, `letterChoices`: ৩, ৪, ৫ or ৬, three by default): how many tiles the vowels' কঠিন and the consonant levels ১–৯ offer, in the listening and the picture game alike. Never more than a group has: ৬ shows a vowel group whole, as before. চূড়ান্ত always has five.
  - **বর্ণ–সংখ্যার খেলায় প্রত্যেকবার কয়টি করে অপশন থাকবে?** (before: কয়টি টাইল?, `choices`, four by default) now counts only for শুনে বর্ণ–সংখ্যা মিলাই. Its help says that the number games take their tiles from the level.
  - **সংখ্যার খেলায় উত্তর** (বড় টাইল / পুরো কিবোর্ড) is gone.
  - **প্রতি খেলায় প্রশ্ন** and **ছবি–শব্দ খেলায় প্রশ্ন** now say which games they count: every listening and counting game, and the picture game, in every level.
  - **ব্যঞ্জনবর্ণের চূড়ান্ত স্তরে কাছাকাছি শব্দের বর্ণ** (before: কঠিন খেলায় কাছাকাছি শব্দের বর্ণ) is named for the only place it applies. Its help no longer lists ই/ঈ and উ/ঊ, which it never changed.
  - The section's help explains the levels.
  - The changed texts are in `text/texts.json`: new or reworded `settings-games.sboroborner_khelay_shurutei`, `borner_khelay_koyoti_tail`, `sboroborner_kothin_khelay_ar`, `born_songkhyar_khelay_koyoti_tail`, `shudhu_shune_born_songkhya`, `shune_born_khuji_shune_songkhya`, `chhobi_shobd_milai_sob_stor`, `churanto_storer_kachhakachhi`, `chalu_thakle_j_y`; `games.protibar_dol_theke_tti_born`, `protibar_doler_sob_born`, `sob_byonjonoborn_sob_sheshe`; `card-and-menu.shune_doshti_stor_1_theke_100`. The texts of the old সহজ and কঠিন choices and of the keyboard setting are removed.
- **Below every game, the menu and the settings.** Until now the logo (or the cross) was the only way out of a game, and it led back to the slate. Now every game screen (the levels, সহজ or কঠিন, each question and the end) has two white buttons at its foot, like the menu's own: **মেনু** on the left opens the menu at its games, and **অ্যাপ সেটিংস** on the right opens Settings → খেলা. On a level list they stay in view while it scrolls.
  - **Both keep their locks** (Settings → স্লেট): with a lock on, a tap only shows a hint, and a press of 2.5 seconds acts, as on the slate. The two switches' help texts now say that the games' buttons are locked too (`settings-slate.chalu_thakole_setings_khulote`, `chalu_thakole_menu_khulote`). The buttons' words are new texts: `games.menu`, `oyap_setings`, `menute_jete_chepe_rakhun`, `setings_menute_jete_chepe_rakhun`.
  - **A long press no longer presses what opens under the finger.** When a lock's long press opens the menu, the finger is still down, and letting go could press whatever is now under it: the menu's own settings button sits just where a game's menu button is. That one click is now dropped, for the slate's buttons too.
  - The cross at the end of a game now sits at the right of the top bar, as on every other game screen.
  - In the code: `footBar` in `js/quiz.js`, `openMenu` in `js/main.js`; the long press moved from `js/learn.js` to `holdButton` in `js/dom.js`, so every locked button shares it.
- **A new version (8.11.0),** so installed copies fetch the new code and texts.
- **Docs:** the runbook's tour (2.4), game rules (3.6), opening settings (7.1), the settings table (14.3, with the menu lock) and the test lists; the README.
- **Tests:** five new unit tests (53): the consonant levels' sizes and order, every consonant once; three tiles of a level by default, more when chosen, never more than a level has, offered evenly, in both games; চূড়ান্ত's five, without sound-alike letters unless allowed; the vowels' কঠিন with three, or the whole group; the listening number game with the counting game's levels and answers. Two new browser checks (40): one plays the consonant levels in both games and the vowels' কঠিন and changes the tile setting; the other uses the menu and settings buttons below the games, with and without their locks, and holds the menu button by finger. The number check now plays স্তর ৪ in কঠিন and স্তর ১ in সহজ.

## 8.10.3 (2026-11-29)

- **With "বানানে আমার রেকর্ড করা কণ্ঠ ব্যবহার করি" off, every spelling is in the app's voice.** Before, switching it off only worked for the app's own cards, which then played their ready-made spelling recording. Three kinds of card are always spelled sign by sign, and they still used the family's recorded letters and signs: a card the family added, an app card whose text was changed, and a word with যুক্ত or -য়ে while "বানানে সংযোগ" is on. A card's own spelling recording (its বানানের কণ্ঠ) also played whatever the setting.
  - **Now, with it off,** no family recording is used in a spelling. An app card plays its ready-made spelling recording (or the app's letters and signs, when it is spelled sign by sign), and every other card joins the app's letter and sign clips. On the main screen, in the games and in settings alike (`spellingPlan` in `js/bn.js`, `spell` in `js/audio.js`).
  - **The recordings stay saved** and are used again when the setting is turned back on. With it on, the default, nothing changes.
  - **The setting's name and help text say so:** it is now বানানে আমার রেকর্ড করা কণ্ঠ ব্যবহার করি (before: বানানে আমার রেকর্ড করা বর্ণ আর চিহ্ন ব্যবহার করি), and the help text explains a card's own বানানের কণ্ঠ and what off does (`text/texts.json`).
  - **In the card editor,** the শুনি button of বানানের কণ্ঠ always plays the card's own recording, so it can be checked while the setting is off; its note then says that this recording is left out, and what plays instead (`js/settings/cards.js`, the new text `settings-cards.bondho_thakay_ei_rekording`).
- **A new version (8.10.3),** so installed copies fetch the new code and texts.
- **Tests:** a new unit test spells every kind of card through the app's own player with the setting on and off: on, the family's recordings; off, only the app's clips (48 unit tests). The test of which spelling plays also checks that with the setting off, not even a card's own spelling recording is used.

## 8.10.2 (2026-11-25)

- **A ০ (শূন্য) card, just before ১.** Its picture is the river of ১ without the boat (`assets/img/numbers/000.webp`, 1080 × 1080 WebP like the other numbers), so ০ to ১ is easy to explain: no boat is zero, one boat is one.
  - **Where it is:** the first card of the first number section, now called সংখ্যা ০–৩০ (০–৩০ in Settings → কার্ড too); the arrows and swipes go from ০ to ১. In the menu it has a row of its own, so the rows of ১–৩০ stay as they were: ১–৫, ৬–১০ … on a phone, ১–১০, ১১–২০, ২১–৩০ on a wider screen (`css/child.css`). The small count at the top of a card still matches its number: ০ / ৩০ on ০, ১ / ৩০ on ১ (`js/learn.js`).
  - **A card only:** no game asks for ০ or offers it as an answer (শুনে সংখ্যা খুঁজি, the mixed test, the counting game: `poolFor` in `js/quiz-engine.js`), so the games' texts still say ১–৩০ and ১ থেকে ১০০.
  - **The number list page** for search engines shows ০ before ১, and its title, heading and texts now say ০ থেকে ১০০ (0 to 100 in English). The new labels and texts are in `text/texts.json`.
  - **Like every number,** a family can change its word, picture and voice in Settings → কার্ড → ০–৩০, and record it in the voice studio.
  - **Its sound is a placeholder for now:** `assets/audio/numbers/000.m4a` is a copy of the rhymes' chime (`assets/rhymes/placeholder.m4a`). To give ০ its voice, put the recording in its place under the same name and run `scripts/build_data.py` ([RUNBOOK 4.7](docs/RUNBOOK.md#47-numbers)).
  - **The data:** `scripts/build_data.py` writes ০ first in `data/numbers.json` (`n000`, শূন্য), which now has 101 numbers, and the app expects 101 (`js/content.js`). The picture checklist (`assets/img/words/README.md`) counts the number pictures from the data.
- **A new version (8.10.2),** so installed copies fetch the new card, code and styles.
- **Tests:** a new unit test: no game asks for ০ or offers it, in any test, level or answer mode (47 unit tests). The browser check of the numbers opens ০ from the menu (on a row of its own, its picture, ০ / ৩০, then ১ with ১ / ৩০) and checks that ১৪ still shows ১৪ / ৩০. The content test, the voice studio's count, the list-page check and `tests/pictures_check.py` know that ০ comes first.

## 8.10.0 (2026-11-21)

- **The slate at a glance, on the welcome page and in settings.** The guide picture of the slate with its numbered notes (`assets/guide/app-tour.svg`, made by `scripts/make_app_tour.py`) is now in two places:
  - **the welcome page:** after the app's card and the first choice, as large as the page allows;
  - **settings → স্লেট:** at the top of the section, before its settings (`js/settings/slate.js`). No other section of the settings shows it.
  - **On a phone** (up to 700 px wide) the pages show the upright picture instead (`app-tour-phone.svg`, chosen by a `<picture>` in the page), across the phone's whole width, so its notes are large enough to read. Each device downloads only the one it shows; both are in the offline copy.
  - **Eight notes now, the app's name and picture first** (অ্যাপের নাম ও ছবি): a tap on the logo or the name says the app's name. A ring goes round the logo and the name, with ১ below it; the other notes are now ২ to ৮, and ৫ is now আগের আর পরের কার্ড.
  - **Its title is এক নজরে আমার বর্ণমালার স্লেট,** and the small line আমার বর্ণমালা above it is gone. Under the title, the app's address: অ্যাপ লিংক: https://mahbub.se/primer/, the address in Poppins (its Latin letters; Noto Serif Bengali has none) in the pages' link green. It is real text, so a search engine that reads the picture reads it too, and a link when the picture is opened by itself. The address comes from the canonical link in `index.html`; Poppins (OFL) is kept, Latin letters only, in `scripts/fonts`, which is not published.
  - **Each note now explains itself in a sentence or two.** The script breaks each text into even lines that fit its box (between words only; `NB` keeps “অ্যাপ সেটিংস” and (স্লাইড করলে) together), and each box is as tall as its text. So the pictures are taller: the wide one is 1700 × 2092, with the title across the top and the phone centred beside the notes, and the upright one is 988 × 4644. Their sizes are written in `index.html` and `js/settings/slate.js`, so the pages keep their room while they load, and the script now updates them there itself whenever it draws the pictures anew.
  - **The whole picture is a link to the slate.** Its background is now exactly the pages' paper colour, so it shows no edge of its own. Its alt text is in `text/texts.json` (`first-launch.app_tour_alt`).
- **The app's card opens the slate,** on the welcome and about pages. Its name is a link, and the link's area is stretched over the whole card, so a tap anywhere on the card opens the slate. On hover the card gets a soft green edge; with the keyboard, the focus ring goes round the whole card.
- **The banner opens the slate too,** on the welcome and about pages, instead of the YouTube video. The video stays just below it.
- **On the welcome page** the card, the picture and the banner start the app as the start buttons do: the choice is remembered first, so the app stays open (`js/welcome.js`). On the about page and in settings they are plain links to `app.html`, like the other links to the app there: a device that has never chosen on the welcome page still goes to the welcome page first.
- **The welcome page's two choices are two blocks of their own.** The title বাংলা বর্ণমালার জগতে স্বাগতম! and the block around the choices are gone; its text (`first-launch.shuru_korar_age_ekoti`) is removed from `text/texts.json`. Each choice now has a large title beside its icon, larger text and large buttons: নিজের মতো সাজাই and আগের ব্যাকআপ ফিরিয়ে আনি are as large as the first choice's button. On a phone each button goes across its block. The first choice is still clickable as a whole.
- **The about page** has no picture of the slate, as before.
- **The picture generator** writes each picture's size into it (`width` and `height`), paints its background in the pages' paper colour (`#F7F3EA`), and makes exactly the same files on every run (the fonts keep their own date), so running it again without changes does not make phones download the pictures again.
- **A new version (8.10.0),** so installed copies fetch the new pages and styles.
- **Docs:** fresh screenshots (`docs/screenshots/`) and device pictures (`docs/images/`) of this version. `tests/e2e/screens.py` now makes the five device pictures too, so one command refreshes every picture in the documents.
- **Tests:** a new browser check. On the welcome page the picture comes after the app's card: upright on a phone and across its width, wide on a computer, never stretched, and the width and height written in the page are the picture's own. The picture, the card (a tap on its text) and the banner each start the app on a new device. On the about page the card and the banner are links to the slate, and there is no picture. In settings every section is opened in turn, and only স্লেট shows the picture, at the top of its contents: below the menu on a phone and beside it on a computer, upright on a phone and wide there. The welcome page's two choices are blocks of their own, with large words and buttons of one size. That makes 38 browser checks. The accessibility check now also counts a picture's alt text as the name of its link, as browsers and screen readers do.

## 8.9.3 (2026-11-20)

- **The welcome page's first choice is clickable as a whole.** Anywhere on the card প্রথমবারের মতন এই অ্যাপ পরখ করছি (its icon, title, text or button) starts the app, as its button does. The button's area is stretched over the card in `css/welcome.css`, so it is still one button for keyboards and screen readers. On hover the card's edge darkens a little. The second choice has two buttons, so it stays as it is.
- **Tests:** the first-launch browser check starts the app by clicking the card's text.

## 8.9.2 (2026-11-20)

- **A returning visitor no longer sees the welcome page flash by.** At `/primer/`, the welcome page used to draw itself first, then sent a returning visitor on to the app: its check (`js/welcome.js`) runs at the end of the page and asks the app's storage (IndexedDB), which answers only after the page has drawn. On a slow connection the welcome page stayed visible for a moment.
  - **Now `js/returning.js`,** a tiny plain script in the welcome page's `<head>`, sends a returning visitor on before anything is drawn. Meanwhile the page stays blank (`.forwarding` in `css/welcome.css`); if the network is very slow, the page shows itself after 4 seconds.
  - **It reads a quick mark in `localStorage`** (`amar-borno-mala-returning`, written by `markReturning` in `js/store.js`). The welcome page sets it when the visitor chooses, and the app sets it whenever it opens. A device from an earlier version gets it on its next visit, so it may see the flash once more. If the mark is ever there without the app's record (site data partly cleared), the app removes it and shows the welcome page, so it can never go round in a loop.
  - **`?welcome`** still shows the welcome page, and a link with a `#` keeps it on the way to the app.
  - **Not the manifest's `start_url`:** it already opens the app (`app.html`) for a copy added to the home screen. A visit to `/primer/` in the browser never reads it.
  - **Not an inline script:** the page's security policy allows only the app's own script files, and an inline script could not read IndexedDB in time either. A small file of its own keeps the policy as strict as it was.
- **Tests:** the first-launch browser check now holds `js/welcome.js` back for 1.5 seconds, as a slow network would, and checks that a returning visitor reaches the app with the welcome page never drawn. It also checks that a device without the mark still goes on to the app and gets the mark. Without `js/returning.js` the check fails.

## 8.9.1 (2026-11-20)

- **The list pages begin and end like the about page.** At the top and at the bottom of each list page:
  - **the app's own card,** as at the top of the about page: its picture, বাংলা বর্ণ আর সংখ্যা শেখার ব্যক্তিগত অ্যাপ, the name আমার বর্ণমালা in the about page's large bold title, and its lead;
  - **three buttons,** as in the app's menu: আমার বর্ণমালার স্লেটে যাই, অ্যাপ সেটিংস and কেনো এই অ্যাপ? (the about page);
  - **the links to the three lists,** all centred. At the bottom they replace the line আমার বর্ণমালা অ্যাপটি খুলুন, whose text (`catalogue.open_app`) is gone.
  - **The same look as the about page:** the card's words are the about page's own, its look comes from `css/about.css` (whose title style now also covers `.about-name`, since a list page's `h1` is the list's own), and the three icons are drawn into the page as `js/icons.js` draws them. The card keeps the about page's width (824 px) and is left-aligned inside.
- **A new version for the styles:** the list pages' look is in `css/about.css` and `css/catalogue.css`. Installed copies keep both in their offline store until the version changes, so a browser that had opened a list page kept the old styles: a centred, grey card at the bottom and a small app name. Raising the version makes every browser fetch the new ones.
- **Tests:** the browser check for the list pages also checks the card and its three buttons, with their icons, at the top and the bottom; the sub-folder test checks where the three buttons lead.

## 8.9.0 (2026-11-20)

- **Every card as a plain list, for search engines:** three new pages, written by `scripts/build_data.py` from the data (`scripts/catalogue.py`), so they follow every change:
  - **`/primer/bangla-alphabet-list/`:** স্বরবর্ণ, then ব্যঞ্জনবর্ণ; under each letter, all its cards in the app's order.
  - **`/primer/bangla-number-list/`:** ১ to ১০০, with no parts.
  - **`/primer/bangla-rhyme-list/`:** a section per rhyme, with its title and its author below it, then a card per verse.
  - **A card there** is its picture with the card's text below it: the word and its English meaning, the number and its word, or the verse's lines. The picture's alt text says the same, and its size is written in, so the page does not jump while loading.
  - **How they are made:** plain HTML with no script, the app's own picture files (nothing extra to publish) and `css/catalogue.css`. Their words are in `text/texts.json` (`catalogue`). Families' own pictures and words are never in them.
- **`sitemap.xml`:** the welcome page, the about page and the three lists, each with the pictures it shows (266 now), as an image sitemap for Google. It takes the site's address from the canonical link in `index.html`. To use it, add `Sitemap: https://mahbub.se/primer/sitemap.xml` to the website's own `robots.txt` and submit it in Google Search Console ([deploy-mahbub-se.md](docs/deploy-mahbub-se.md#search-engines-the-list-pages-and-sitemapxml)).
- **Links to the lists:** at the very bottom of the welcome and about pages, small and quiet: বর্ণের তালিকা · সংখ্যার তালিকা · ছড়ার তালিকা (`.catalogue-links` in `css/about.css`).
- **Publishing:** `export_web.py` copies the three pages and `sitemap.xml`. It no longer publishes notes (`.md` files) from the app's folders: only `README.md` was skipped before, so an old copy of the runbook in `js/` was online.
- **Search details:**
  - `app.html` declared its share picture as 1800 × 630; it is 1800 × 945, as the other pages say.
  - Settings now asks search engines not to list it (`noindex`); its links are still followed.
- **Deploy guide: mahbub.se's `robots.txt` as it is now.** Cloudflare's managed part comes first (content signals; AI training crawlers and AI assistants' fetchers blocked), then the website's own file, which allows everything and names both sitemaps. No `Allow: /primer/` line is needed any more; the guide and the runbook said so from an older `robots.txt`. New troubleshooting rows cover Search Console's "Couldn't fetch" and "Blocked by robots.txt".
- **Docs:** `scripts/rhyme_voice.py` (the Gemini reading of every verse) is now described in `docs/rhymes.md` ([7](docs/rhymes.md#7-the-voices)) and in the runbook's list of scripts, with `rhymes.py`.
- **Tests:**
  - **A new browser check** opens the three lists on a phone and a computer. It checks every letter's cards in order, the numbers in order and every rhyme's verses. Every picture must load, with alt text and its real proportions, and every card's text must sit below its picture. Nothing may be wider than the screen, the sitemap must name the same pictures, and the welcome and about pages must end with the three links.
  - **`tests/crawl_check.py`** also checks the share picture of every page against the size it declares, that settings says `noindex`, and the list pages and `sitemap.xml`: their addresses, and that every picture named exists.
  - **`tests/e2e/subpath.py`** checks that the lists and `sitemap.xml` are published at `/primer/`, and that their pictures and links work there. Its offline check also accepts `/primer/app.html`: offline, a returning visitor is sent on to `app.html`, which comes straight from the offline copy (online, Cloudflare turns it into `/primer/app`). The check expected only `/primer/app` and failed although the app opened.
  - **The unit test for texts** also reads `scripts/catalogue.py`, so every text the list pages use exists, and none is left unused.
  - **The rhyme unit tests follow the data:** they check every rhyme's verses (picture, small copy, voice or chime, NFC text), and বোম্বাগড়ের রাজা's own details only where it is. They expected it as the only rhyme, at `r01`, so three of them failed with ten rhymes.
  - **The rhyme browser checks follow the data:** with several rhymes the menu shows a cover per rhyme, so the checks reach a verse through its rhyme's cover (`pick` in `tests/e2e/run.py`). The wide picture is the widest in the data, not verse 6 of `r01`, and Settings → ছড়া opens at the rhyme; with several rhymes, the list must mark the changed one. With ten rhymes, three checks failed, and five more after them, because the menu stayed open.
  - **`tests/rhymes_check.py`** starts from a copy that keeps only the app's first rhyme, and uses the ids the new rhymes really get, so it works however many rhymes the app has. Its offline check compares with what the old offline copy really held: the shared chime is new to it when the first rhyme has all its voices.

## 8.8.0 (2026-11-19)

- Provided Gemini generated voices for all rhymes. Final proof-reading done. This is the final version.

## 8.7.5 (2026-11-18)

- **ছড়ার লেখার মাপ moves to স্লেট:** the size of the rhymes' text on the slate (70–160 %, with the first verse as a preview, and আগের মাপে ফিরি) is now in Settings → স্লেট, right after কার্ডের বর্ণ আর শব্দের মাপ, with the app's other sizes. Settings → ছড়া keeps each verse's picture and voice. The section shows only when the app has rhymes.
  - **Texts:** its four texts moved from `settings-rhymes` to `settings-slate` (same keys). Its two others (মাপ রাখা হলো, আগের মাপে ফিরি) were the same words as the স্লেট page's own, which it now uses.
  - **Code:** the section is in `js/settings/slate.js`; its preview is `versePreview` from `js/settings/rhymes.js`, the same small slate as each verse's page.
- **Tests:** the ছড়া settings check sets the text size under স্লেট, checks that its section comes right after the card sizes, and that ছড়া no longer has a slider. The sizes check presses the card sizes' own আগের মাপে ফিরি, since স্লেট now has two.

## 8.7.4 (2026-11-18)

- **কতবার খেলা হলো moves to খেলা:** the table of how often each game was played (rounds, questions, help) is now at the bottom of Settings → খেলা, under the game rules, instead of under ব্যাকআপ. Its words are unchanged, including the note that the counting happens only on this device and is never sent anywhere. Its texts moved with it, from `settings-backup` to `settings-games` (same keys).
- **Tests:** the খেলা settings check also checks that the table is the last section there, with a row per game, and that ব্যাকআপ no longer has it.

## 8.7.3 (2026-11-18)

- **Letter and number cards fill the width sideways, like a rhyme's verse.** On a phone or tablet turned sideways the card now spans the screen (on a Pixel 9a: 770 px of 818, was about 550). The picture was already as tall as the screen allows, so the letter, the word and the menu button have the rest of the width. A bigger letter or word setting still takes room from the picture first (`--side-min`). Computers and upright screens are unchanged.
- **কীভাবে সাজাবেন: the two buttons under the steps are gone** (কার্ড বদলাই, ব্যাকআপ): the steps' own links go to the same sections. Their texts are removed from `settings-identity`.
- **A new picture for ছড়া** (`assets/guide/rhymes.svg`, in the welcome and about pages and in সাজাই):
  - **The top:** an illustration of লিচু চোর, whole and as big as it can be (the full width, in its own shape, no crop).
  - **Below it:** three lines of the poem with its source (“ও বাবা মড়াত করে / পড়েছি সরাত জোরে। / পড়বি পড় মালীর ঘাড়েই,” লিচু চোর: কাজী নজরুল ইসলাম), and নিজস্ব ছবি and নিজস্ব কণ্ঠ, larger, without the small notes.
  - **Its shape:** 640 × 655, taller than the other guide pictures (640 × 420), so the illustration keeps its full height. The picture inside is 960 px wide, sharp on phones, and the file is 222 KB.
- **Tests:** the landscape phone check also checks that the letter card fills the width.

## 8.7.2 (2026-11-18)

- **ছড়া on a sideways phone: the card fills the width, and the text is as big as fits.** On a Google Pixel 9a turned sideways (about 818 × 331 px in Chrome), the card was about 520 px wide, with about 150 px empty on each side, and the text was 17 px. One verse of বোম্বাগড়ের রাজা did not even fit. The picture was already as tall as the screen allows, so the room now goes to the text:
  - **On touch screens** (phones and tablets) the card fills the screen's width; the text has all the room beside the picture. On computers the picture keeps about 70 %, so the paintings beside the card stay in view.
  - **The text's size** is the largest at which the rhyme's longest verse fits beside the picture, at most 34 px, and the same on every verse of the rhyme (the verse beside its widest picture decides). How many lines a verse takes depends on where its lines wrap, so `fitVerse` (`js/learn.js`) tries the size on hidden copies of the rhyme's verses, in the same place and with the same styles, and gives it to the card as `--vfit`. It measures again when the text's part changes size (the phone turned, a picture of another shape) and once the Bangla font has loaded.
  - **On a short screen** (a phone) the verse's number and the speaker sit beside the text, not in a row above it, so the text gets that height too.
  - **Settings → ছড়া → লেখার মাপ** still makes the text smaller, or bigger as far as it still fits.
  - **Measured on the Pixel 9a's size:** বোম্বাগড়ের রাজা 23 px (was 17 px), a short folk rhyme 28 px, nothing cut off. On an 844 × 390 phone: 23 px and 34 px. Upright phones, letters and numbers are unchanged.
- **Tests:** the sideways ছড়া check now also runs at the Pixel 9a's size. On phones it checks that the card fills the width, that the text is at least 20 px and fits, and that the verse beside the wide picture has the same text size.

## 8.7.1 (2026-11-18)

- **কীভাবে সাজাবেন links to the sections:** in Settings → সাজাই, every step done in another section is now a link there. The whole step is the link, and its foot shows that section's icon and name, as in the side menu.
  - **The links:** কার্ড বদলান → কার্ড, ছড়ায় ছবি আর কণ্ঠ → ছড়া, এখানেই রেকর্ড করি → কণ্ঠ, স্লেট সাজান → স্লেট, খেলার নিয়ম বাছুন → খেলা, and both backup steps (এক ফাইলে সব ব্যাকআপ, নতুন ফোনে ব্যাকআপ ফিরিয়ে আনুন) → ব্যাকআপ.
  - **The first two steps** (the name and the main picture) are done on সাজাই itself, so they stay as they were.
  - **One list of sections:** their addresses, names and icons now live in `js/settings/ui.js` (`SECTIONS`). The side menu (`page.js`) and the steps' links both read it, so a section's name or icon changes in one place.
- **Tests:** the browser check for the guide pictures also checks the links: which steps link where, that each names its section as the side menu does, and that কণ্ঠ and ব্যাকআপ open from them at their top.

## 8.7.0 (2026-11-18)

- **A book on the menu button:** its wooden blocks are now অ, a book (the rhymes), ১ and the games, instead of অ, ক, ১ and the games.
- **ছড়া sideways: the picture keeps its part.** On every sideways screen the verse sits beside its picture, so the picture is as tall as the card allows. That includes phones and tablets, and also computers and iPads with a keyboard, where the text used to sit above the picture and leave it short.
  - **The picture's part is fixed** at about 70 % of the card: a square as tall as the card allows. Only a wide picture makes it wider, so that picture keeps its full height.
  - **The text has the other 30 %,** on as many lines as it needs. It gets at least 240 px, since the menu button sits under it. The verse's number and the speaker sit above the text.
  - **Letters and numbers** keep their layout.
- **Guide pictures for ছড়া, স্লেট and খেলা:** `assets/guide/rhymes.svg`, `slate.svg` and `games.svg`, drawn like the other guide pictures, with the app's slate and an embedded Bangla font.
  - **The welcome and about pages:** their steps for making the app your own gain ছড়া (`about.step_rhymes_title`, `about.step_rhymes_text`).
  - **Settings → সাজাই:** কীভাবে সাজাবেন now has nine steps: name, picture, cards, ছড়া, recording, স্লেট, খেলা, backup and restore. The new texts are in `settings-identity`, and the line above the steps now says নয়টি.
  - **Offline:** the three pictures are in the offline list.
- **Tests:** a new browser check covers:
  - the book block on the menu button;
  - the sideways verse on a computer and on a phone: the picture's part is about 70 % (on a phone a little less, because of the text's minimum), the text beside it, an upright picture at full height;
  - the guide pictures: every one shows on the welcome page (five) and in সাজাই (nine).
  - **A steadier ছড়া check:** the rhyme checks wait for a picture by asking the page from the test (`picture_loaded`), not with `wait_for_function`. Its later polls run `eval` inside the page, which the app's CSP and Trusted Types block, so the check failed whenever a picture took a moment to load.


## 8.6.0 (2026-11-17)

- **The menu button says it all:** **সব বর্ণ, সংখ্যা, ছড়া ও খেলা** (`card-and-menu.sob_born_songkhya_o_khela`). The menu's name for screen readers, and the menu lock's switch and help in Settings → স্লেট, say the same.
- **Rhymes are now added with one command.** Prepare a rhyme as a folder (`poem.txt`, then pictures `1.png`, `2.png` … and, if you have them, recordings `1.m4a` …), then run `python3 scripts/rhymes.py add <folder>` (or `npm run rhymes -- add <folder>`). The command:
  - reads `poem.txt` in either of two forms. One has numbered verses, as you sent বোম্বাগড়ের রাজা, with the title and author as the first lines or under `শিরোনাম:` and `লেখক:`. The other has stanzas separated by blank lines.
  - matches pictures and recordings by the number in their names (Bangla digits too). It refuses a rhyme with a verse that has no picture, and notes files it left out.
  - turns pictures into WebP at their own resolution, with a small copy (400 px) for the menu and the settings.
  - turns recordings into the stock standard: AAC, mono, 24 kHz, trimmed, even loudness.
  - gives the rhyme the next free id and runs `build_data.py`.

  `update` replaces a rhyme's text, pictures or voices with whatever a folder holds; for example, a folder of recordings replaces the chime with your voice. `move` changes the menu order, `remove` takes a rhyme out, and `list` and `check` (`--fix`) show what is there. `new` makes a folder with a `poem.txt` to fill in, and `--dry-run` shows what would happen. The guide is [docs/rhymes.md](docs/rhymes.md).
- **One folder per rhyme:** `assets/rhymes/r01/` holds `r01-03.webp` (the picture), `r01-03.thumb.webp` (the small copy) and `r01-03.m4a` (the voice, once there is one). A verse without a voice plays one shared chime, `assets/rhymes/placeholder.m4a`, instead of a copy of it per verse, so the app and `rhymes.py list` know which verses still wait for a voice. Families see those verses marked in Settings → ছড়া, with a line saying how many have no voice yet. বোম্বাগড়ের রাজা was added again with the command itself, from your poem and pictures. **Delete `assets/img/rhymes/` and `assets/audio/rhymes/`** if you copied 8.5.0 in; `rhymes.py check` reports them.
- **Ready for many rhymes:**
  - **Menu:** with more than one rhyme, the ছড়া section shows a cover per rhyme (its first picture, title and author) that opens it at its first verse. The rhyme on the slate, or the one last opened, is shown with its verses above the covers.
  - **Settings → ছড়া:** with more than one rhyme, it lists them, each with its number of verses and how much of it is the family's own. A rhyme shows its verses (`#rhymes/r02`), and a verse its page (`#rhymes/r02-03`).
  - **Tiles:** they use the small copies, so a long list stays light.
  - **Ids:** they go up to `r999`, and a rhyme can have up to 999 verses.
  - **Removed rhymes:** one leaves a marker (`{"id": "r02", "retired": …}`), so its id is never given again. A family's recordings of the old verses can never play on a new rhyme.
- **Offline updates download only what is new:**
  - **Fingerprints:** `build_data.py` now writes `data/files.json`, a fingerprint of every file in `assets/`. A new offline copy takes every unchanged picture and sound from the old copy instead of downloading it again. Adding a rhyme, or replacing one picture, now downloads just that on every family's device, not the whole app again.
  - **Rhyme files:** they are fetched six at a time, small pictures and voices first, and none can block the install.
  - **Fresh files:** while installing, the offline copy now asks the server for every file (`cache: 'no-cache'`), so a browser's own short-lived copy (ten minutes on GitHub Pages) can no longer slip yesterday's data into it.
- **Voices from a backup:** `scripts/voice_from_backup.py` puts a verse's recording in its rhyme's folder.
- **Tests:** a new `tests/rhymes_check.py` (`npm run test:rhymes`) runs the whole path on a throwaway copy:
  - both `poem.txt` forms;
  - a refused rhyme;
  - adding a rhyme with upright, wide and square pictures and one recording;
  - the offline update: 7 new files downloaded, none of the unchanged ones;
  - two rhymes in the menu and the settings;
  - move, update, remove, add again, check and list.

  The unit tests cover the new paths, the chime flag, the small pictures, removed rhymes and three-digit ids.


## 8.5.0 (2026-11-17)

- **A new menu: ছড়া.** Rhymes, one card per verse, like the letter and number cards. The first is Sukumar Ray's **বোম্বাগড়ের রাজা** (আবোল তাবোল, 1923, public domain) in 15 cards, each with its own painting. In the menu, ছড়া sits between সংখ্যা ৩১–১০০ and খেলা (a book icon); it shows the rhyme's title and author and a tile per verse (its picture and number). On the slate the verse is read aloud when the card opens, and again on a tap on the text or the picture or on the speaker; the lines light up while it plays. The arrows and swipes move within the rhyme (১ / ১৫ … ১৫ / ১৫, then round again).
- **The picture is always whole.** A verse's picture is never cropped: the card takes the picture's own shape (upright, square or wide), as big as the screen allows. The text sits above the picture on an upright screen and beside it on a sideways phone or tablet, as on the letter cards; the text and the picture sit together in the middle of the slate. The first verse also shows the rhyme's title (chalk yellow) and author, above a dashed chalk line.
- **Settings → ছড়া** (after কার্ড): the size of the rhymes' text on the slate (70–160 %, with a preview; a bigger text makes the picture smaller, never cut), and for each verse its own picture and voice. The text is the rhyme as printed and cannot be changed. A family's picture is kept whole (only made smaller above 1600 pixels), unlike a word's photo, which is cut square. A recording may be up to 20 seconds. Each verse page links to the verse before and after, to record a whole rhyme in one go. Own pictures and voices travel in backups like everything else; an older app restoring such a backup simply skips the verses.
- **Files:** `data/rhymes.json` (the rhymes: title, author, verses with their lines), `assets/img/rhymes/r01-01.webp` … `r01-15.webp` (the paintings: the PNGs at the same resolution, 1122 × 1402, one 1536 × 1024 and one 1254 × 1254, WebP quality 80: 62 MB → 8.6 MB), and `assets/audio/rhymes/r01-01.m4a` … `r01-15.m4a`, **placeholders** (a short two-note chime) until the real readings are recorded. Record them in Settings → ছড়া, or drop your own `.m4a` files in under the same names; `scripts/voice_from_backup.py` now also turns verse recordings from a backup into these stock files. `scripts/build_data.py` fills in each verse's picture, its size and its recording from the files, checks the ids, and counts `data/rhymes.json` in the offline cache version. To add a rhyme: add it to `data/rhymes.json` (id `r02`, verses `r02-01` …), put its pictures and recordings in the two folders under the verse ids, and run `python3 scripts/build_data.py`.
- **Code:** a new card kind `verse` (`js/content.js`: `cleanRhymes`, `verseCard`; the model has `rhymes` and `verses`), a new tab `rhymes` (`js/main.js`; the arrows stay within one rhyme), the verse block and the ছড়া section (`js/learn.js`), `playVerse` (`js/audio.js`), the setting `verseScale` (`--verse-scale`), `js/settings/rhymes.js`, verse records (`isVerseId`, only `imageBlob` and `audioBlob`) in the store and in backups, `preparePicture` in `js/media.js` (a picture kept whole; `cleanRestoredImage` keeps a verse's picture whole when a backup is restored, in settings or on the welcome page), and longer recordings where a row allows them. The new texts are `card-and-menu.chhora`, `settings.chhora` and a new section `settings-rhymes`. The offline list has `data/rhymes.json`, `js/settings/rhymes.js` and every verse's picture and recording.
- **Tests:** six unit tests (the rhyme data; damaged entries dropped; verse cards with own picture and voice; records keep only picture and voice; the backup round trip; the text size) and two browser checks (the cards from the menu: title and author on the first, the picture whole in its own shape, upright and wide, the arrows within the rhyme; and Settings → ছড়া: an own picture kept 480 × 360, an own voice, no text field, the text size on the slate).


## 8.4.9 (2026-11-01)

- **Turning an iPad in Chrome now turns the page, for real.** Chrome (like Firefox and Edge) on iOS can keep laying the page out with the width and height it had when the page was opened — innerWidth, the media queries and the vh units stay frozen, so the card kept the orientation it started in until a reload; Safari was fine (Chromium bugs 40916309 and 348963675). Portrait or landscape now comes from a `data-orientation` attribute on <html>, set by `js/rotation-fix.js` from the visual viewport, the measure that always follows the screen; and while the layout's shape disagrees with the screen, the full-screen surfaces (.screen, the overlays, the menu) get the screen's real size in pixels, so every container query and percentage inside them is still right. On browsers without the bug the two always agree, so only the attribute is set and nothing else changes. The orientation media queries in `css/child.css` became attribute selectors; the tablet frame and the desktop paintings keep their media queries (on an iPad they answer the same in both orientations).
- **The settings page shows the version** at the very bottom (সংস্করণ ৮.৪.৯).
## 8.4.5 (2026-10-25)

- **A lock for the menu, like the one for settings.** Settings → স্লেট has a new switch under the settings lock: **সব বর্ণ, সংখ্যা ও খেলা বাটনে তালা দেই** (`settings-slate.menu_batone_tala`, help `settings-slate.chalu_thakole_menu_khulote`). With it on, the wooden menu button under the card opens the menu only after a 2.5-second press, exactly like the locked gear: a ring fills around the button while it is held, and a tap only shows, above the button, “মেনুতে যেতে বাটনটি আড়াই সেকেন্ড চেপে রাখুন।” (`card-and-menu.menute_jete_chepe_rakhun`). Holding Enter or Space works too. It is off by default (`menuLock` in `js/settings-schema.js`) and travels in backups with the other settings.
- **Code:** the settings lock's press-and-hold in `js/learn.js` became one shared `bindHold`, now used by both settings buttons and the menu button, so the two locks cannot drift apart. A key held down to open the menu keeps repeating after it opens; the menu now ignores those repeats, so they cannot press its back button and close it again.
- **Tests:** a unit test for the new setting, and a browser check that switches both locks on and checks a tap (hint, nothing opens), a hold with the mouse and with Enter (the menu opens), the locked gear (a tap stays, a hold opens settings), the new switch in স্লেট, and both locks off again.


## 8.3.12 (2026-10-21)
 
- **"শেয়ার বা সেভ করি" always does something.** Some browsers (Chrome on a computer, for one) say they can share a file and then refuse, and the button did nothing at all. Now, when sharing is refused, it saves the backup again and says so (`settings-backup.share_hoyni_download`); a share sheet the person closes is left at that. After "পূর্ণ ব্যাকআপ বানাই", the line also says the file is in the downloads folder. A browser check plays both cases.


## 8.3.1 (2026-10-18)

- **চূড়ান্ত, the counting game's final test:** an eleventh level after স্তর ১০, with every number from ১ to ১০০ and the same rules (সহজ: two neighbouring numbers, the smaller first; কঠিন: five numbers, mixed up). It sits last in the level grid, the whole width, in the slate's colours, so it reads as the end of the road; it is not locked. Its texts are `games.churanto`, `games.churanto_range` and `games.churanto_note`; the menu's line under the game now says দশটি স্তর আর চূড়ান্ত.
- **The counting picture as big as the slate allows.** Counting needs every thing visible, so the picture is shown whole, with no mat, filling the slate: on an upright phone it grew from about 230 to 333 pixels across (twice the area), on a tablet to 669, on a computer to 766. The sentence line under it is gone: "আবার শুনি" at the top (as in the listening games) says it again, and the sentence and the right and wrong words now show over the picture's foot for a moment and fade, so nothing hides a thing to count for long (cleared by the game, so it also works with reduced motion). The answer tiles, numerals only, take less room (34 % upright, 40 % sideways). The badge "গুনে দেখি" made way for the button; its text left `text/texts.json`.


## 8.3.0 (2026-10-18)

- **A new game: ছবিতে গুনে সংখ্যা মেলাই.** The child counts the things in a number's picture and touches its number. It has ten levels (**স্তর ১**: ১–১০ … **স্তর ১০**: ৯১–১০০), and each level two ways to play: **সহজ**, two neighbouring numbers with the smaller first (৪, ৫), a different pair each time unless a number has only one (the game looks one question ahead to keep it so); and **কঠিন**, five of the level's numbers, mixed up, the ones offered least so far first. Questions are dealt like cards: no number comes back before all ten have come. Everything else is as in every game: green and pink, the glow after two misses, the right and wrong words, praise, the end screen, the round length setting, and the play counts on the ব্যাকআপ page. It is in the menu under সংখ্যার খেলা, with a counting icon (four dots on a card).
- **Its prompt** ("ছবিতে গুনে দেখো, তারপর ঠিক সংখ্যাটা বেছে নাও!") can be reworded and recorded in Settings → কণ্ঠ like the others. Its stock recording (`assets/audio/ui/count.m4a`) is still to be made (see the runbook, 5.3); until then the device's Bangla voice reads it where there is one. Any prompt without a stock recording now falls back to the device's voice, as words always did.
- **Code:** the rules are in `js/quiz-engine.js` (`countRange`, `countOptions`) and the screens in `js/quiz.js` (the level grid, the counting question); `count` was added to the play counts, the voice page, the icons and the offline list (as optional). The new texts (14) are in `text/texts.json`; `data/ui.json` is unchanged.
- **Tests:** three unit tests for the rules (levels; easy pairs over 400 rounds; hard fives evenly offered), a browser check that plays a whole সহজ round at স্তর ৩ and a whole কঠিন round at স্তর ১০, and two older checks that counted the prompts by hand now follow the code and the data.


## 8.2.0 (2026-10-18)

- **A colourful picture for every number:** `assets/img/numbers/001.webp` … `100.webp`, each showing exactly as many things as its number. They came as 1254-pixel PNGs (272 MB) and are now 1080 × 1080 WebP like the word pictures, about 150 KB each, 14 MB in all. The two that were not square (৮১ and ১০০) were padded with their own background colour rather than cropped, so not one strawberry or raindrop was lost. `build_data.py` found them by name; no code changed. The chalk counting drawing remains for any number without a picture.
- **The settings text for numbers** says so: without the family's own photo, the app's own picture shows (`settings-cards.na_dile_gune_dekhar`).
- **The browser check** for number pictures follows the data: it checks a number's counting drawing if one has no picture, otherwise ৪০'s picture. The pictures check no longer assumes numbers have no pictures: ১৪ gets its test picture, ৭ none, and every other number must keep the picture it has.


## 8.1.1 (2026-10-18)

- **The settings menu in its final order:** সাজাই, কার্ড, কণ্ঠ, খেলা, ব্যাকআপ, স্লেট.
- **স্লেট has a slate for its icon:** a school slate with its wooden frame, its hanging string and a chalk mark (`slate` in `js/icons.js`); the old sliders icon is gone.
- **টাইলের মাপ:** the setting once called মেনু আর খেলার মাপ is named for what it changes, the tiles in the menu and in the games, and its help line says so.
- **Tidy names:** the two settings files are now `js/settings/slate.js` and `js/settings/games.js`, with the addresses `#slate` and `#games`; older links (`#display`, `#tests`) still open them.
- **The screenshot script** (`tests/e2e/screens.py`) reads the game's end button from `text/texts.json` (its fixed copy no longer matched the author's wording), and the docs screenshots were taken again with the final menu.


## 8.1.0 (2026-10-18)

- **Settings → স্লেট.** The sizes section (মাপ) became **স্লেট**, the one place for the child's slate: first what it shows (**বর্ণমালার স্লেট**: a letter's other cards, English digits under the Bangla ones, the settings lock), then its sizes. Those switches used to sit at the bottom of খেলা, which now holds only the game rules. The switch for the device's own Bangla voice moved to কণ্ঠ → শব্দ আর সংখ্যার কণ্ঠ, beside the voices it stands in for. The menu keeps its six buttons; old links to `#display` open স্লেট (`#slate`).
- **The author's texts:** many edits throughout `text/texts.json`, and the new `about.last_app_link`. The section `settings-sizes` is now `settings-slate`, and the moved switches' texts moved with them, word for word.
- **The about page** has the author's new link back to the slate at its end, and his signature; the link's button is centred like the welcome page's last buttons (their two rules moved from `welcome.css` to `about.css`, which both pages load).
- **Tests** follow the new places, and a browser check confirms the device-voice switch is under কণ্ঠ.


## 8.0.4 (2026-10-14)

- **A replaced picture always reaches installed copies.** The offline cache's content version (`CONTENT` in `sw.js`, stamped by `scripts/build_data.py`) now covers every file in `assets/`: the desktop paintings (`assets/img/bg/`), and with them the tablet frame, the guide pictures, the sign shapes, the chalk texture, the icons and the fonts, which had the same gap. Before, only card pictures, number pictures, sounds and the logo counted, so a painting replaced under the same name stayed old on devices that already had the app, until the release number changed. READMEs and hidden files (`.DS_Store`) do not count.


## 8.0.3 (2026-10-14)

- **The first card in a letter's list is always its default.** Before, once a card had been made the default ("ডিফল্ট করি", or "এটিকে ডিফল্ট করি" when adding it), moving cards with "ওপরে" and "নিচে" no longer changed the default, and the default was not necessarily first in the list. Now:
  - whichever card ends up first after "ওপরে" or "নিচে" is the default, and the editor says so;
  - "ডিফল্ট করি" moves the card to the top, and a new card added as the default goes to the top;
  - a default chosen in an older version moves to the top, so no family loses its choice;
  - moving a card away and back stores nothing, so the letter still counts as unchanged.
  The rules are in `js/card-edit.js` (one helper, `setOrder()`), and the model always lists the default first (`js/content.js`).
- **Settings → কার্ড explains the three ways to choose a default** (the text `je_born_ba_songkhyati`, as written by the author).
- **Tests:** a unit test for the rule, the editing-rules test rewritten for it, and the browser check now moves a card to the top and confirms it becomes the default.


## 8.0.2 (2026-10-14)

- **The family's app picture stands in for missing pictures.** Once a family gives the app its own picture (Settings → সাজাই), every card without a picture shows it instead of the built-in one: their own cards without a photo, stock cards still waiting for theirs, and stock cards whose picture they removed. The card still counts as having no picture (the "ছবি নেই" tag and the "ছবি বাকি" filter work as before). One place makes these stand-in pictures (`placeholderPicture()` in `js/content.js`), and `readFamily()` hands it the family's picture.
- **Every game ends on the app's own picture,** the family's once set. The listen-and-touch-the-letter and mixed games used to end on a random card's picture; the picture-and-word game already ended on the app picture. The list of cards a round had seen, kept only for that, is gone.
- **Tests:** a unit test for the stand-in picture, and a browser check, in its own fresh device, that a card without a picture and the end of a game both show the family's app picture.


## 8.0.1 (2026-10-13)

- **Any stock card can be the default again.** Choosing a stock card as a letter's default in Settings → কার্ড did nothing when its id ended in `-1` and another word came first in `data/letters.json` (ইঞ্জিন for ঞ, বই for ব, মাছ for ম). The card store dropped such a choice, assuming `-1` was always the stock default. The stock default is the first word in the data, so the store now keeps any chosen default (`js/store.js`). Custom cards were never affected. A unit test covers it.
- **Spoken names wherever a part's name is said.** The spelling texts the voices read (`spellingText` in `data/letters.json`) now use the spoken names from `data/spelling.json` (হ্রস্ব ই-কার, দীর্ঘ ঈ-কার) instead of the short labels (ই-কার): one line in `scripts/build_data.py` (`PART_LABEL`, line 130). The menu's যুক্তবর্ণ tiles (read aloud by a screen reader) and the spoken-spelling example on the voice page use them too. The sign sounds' device-voice fallback, the voice studio and `make_voice.py` already did. `tests/spelling_check.py` names each expected part as it is said before comparing, so the builder is checked against the same hand-checked spellings as the app.


## 8.0.0 (2026-10-13)

A final code review: the same app, with code that is smaller, clearer and easier to change.

- **The game's end screen shows the family's own app picture** when none of the cards just played has a picture (before, the built-in logo).
- **One text file.** The 14 files in `text/` became `text/texts.json`: one section per place in the app, 548 texts. The code asks for a text exactly as before (`T('section.key')`), so no key changed.
- **32 modules instead of 40, nothing repeated:**
  - merged where they belong: the spelling parts and the sign shapes into `spelling.js`; how a word is spelled aloud into `bn.js`; the look and the game sentences into `settings-schema.js`; the error type into `messages.js`; picture addresses into `dom.js`; the built-in picture into `content.js`; the JSON loader into `text.js`;
  - removed: `platform.js` (nothing used it), ten unused functions, and unused imports in ten files;
  - written once instead of several times: reading the family's state at start-up (`readFamily`, `applyFamily`: the app and the settings page each had a copy), the video (`js/video.js`: the welcome, about and settings pages each had a copy), the icons drawn from the HTML (`fillIcons`) and the app picture to show (`brandSrc`: three copies);
  - the modules that load files at start-up import one way only, so loading can never stall in a cycle.
- **The sign shapes are data:** `scripts/make_sign_glyphs.py` writes `data/sign-glyphs.json` instead of a JavaScript file.
- **Styles:** the video's and the icons' styles moved to `base.css`, so the about and settings pages no longer load `welcome.css`; the video box is now `.video-box` on every page; an unused rule went.
- **The offline list** in `sw.js` is rebuilt from the files that exist, grouped by kind.
- **The welcome page is lighter:** its backup tools (`backup.js`, `zip.js`, `media.js`, the card model) load only when a family restores a backup, so a new visitor downloads less and a returning visitor moves on to the app sooner.
- **Tests:**
  - the pictures check starts from a controlled state in its own copy, so a family's real pictures can no longer make it fail;
  - the video check also covers the about and settings pages (the play icon is drawn, no script errors); the about page had no browser check before;
  - the sub-folder test waits for each page to really arrive before going on, offline too (it could catch the welcome page's hand-off to the app mid-way);
  - all suites pass: 33 unit tests, 29 browser checks, and the sub-folder, pictures, spelling, voice and search checks.
- **Docs:** a new README with screenshots from real devices (`docs/images/`), a new architecture guide and `text/README.md`, and the runbook brought up to date: the folder map, the code tour, the texts, the screens with screenshots, and the browser checks listed from the suite itself.

## 7.15.0 (2026-10-06)

- **Search engines can index the app.** Google reported "Redirect error" for `/primer`. A new visitor, which a search engine always is, went through a chain:
  - a server redirect (`/primer` to `/primer/`);
  - a *script* redirect from the app to `welcome.html`;
  - another server redirect (to `/primer/welcome`).

  Google's crawler does not finish such a chain.
- **The welcome page is now the app's own address:** `index.html`, so `/primer/`. New visitors and search engines see it there directly, with no redirect, and it carries the app's search and sharing information: title, description, structured data, and canonical `https://mahbub.se/primer/`.
- **The app itself is `app.html` (`/primer/app`).** The welcome page's buttons lead there, as do the back links of the settings and about pages and the installed app's start page.
- **Returning visitors** opening `/primer/` go straight on to the app, as before. `?welcome` (`mahbub.se/primer/?welcome`) shows the welcome page anyway, for example to look at your edits.
- **`welcome.html` forwards old links to `/primer/`** with an instant refresh, which search engines treat as a permanent redirect.
- Tests:
  - the browser tests read the family's texts (`text/*.json`) and cards (`data/*.json`) as the app does, so rewording a text or reordering cards never breaks them; the unit tests count the words in the data instead of a fixed number;
  - the first-launch check covers the welcome page at the app's address, returning visitors, `?welcome` and the old address;
  - the sub-folder test checks Cloudflare-style addresses (`/primer/`, then `/primer/app`).


## 7.14.0 (2026-10-01)

- **A welcome page, `welcome.html`,** replaces the first-launch overlay that was built in code. A new device opens on it before the card. After the visitor's choice, the app opens straight on its card on that device. The page also works as a link to send to other families.
  - **What it shows:** the about page's introduction, then the choices: নিজের মতো সাজাই (settings, or restore a backup) or ডিফল্ট দিয়ে শুরু করি. Then the about page's "কীভাবে সাজাবেন" and "যা আলাদা", and a last start button.
  - **Easy to arrange:** it is built like `about.html` (same styles, plus `css/welcome.css`).
  - **Words:** the sections it shares with the about page use `text/about.json`, so one edit changes both pages. Its own words are in `text/first-launch.json`.
  - **Buttons** work by `data-action` (`start`, `customize`, `restore`) wherever they are placed, and `data-icon` adds an icon.
- `about.html` follows the family's new arrangement (seven facts: cards, recording, games, spelling, private, offline, settings).
- Tests:
  - the first-launch check now looks for the welcome page, and the sub-folder test checks a new visitor lands on `/primer/welcome` (as served by Cloudflare);
  - backup restore is tested from the welcome page;
  - the text guard covers `welcome.html`.
- Runbook 7.8 explains the page.


## 7.13.1 (2026-10-01)

- **The menu button says what it holds:** "সব বর্ণ, সংখ্যা ও খেলা", with a fourth wooden block after অ ক ১, the games icon in purple. The text is `sob_born_songkhya_o_khela` in `text/card-and-menu.json`.
- **The button fits at any width.** Its blocks, words and spacing grow and shrink together with the button, so everything stays on one line from a laptop down to a phone held sideways. The words never go below 13 px; in the narrowest case (a small phone held sideways) they wrap neatly onto two lines instead.


## 7.13.0 (2026-10-01)

- **Every word the app shows now lives in `text/`, one JSON file per place**, so changing a word never means touching code:
  - the child's card and menu, the first launch, the games, the messages, the about page;
  - each settings section.

  That is 506 texts from 17 modules, plus the settings header and the whole about page.
  - The code only names them: `T('games.saabash')`. The pages mark elements with `data-text`.
  - The keys are the Bangla in Latin letters (`kard_jog_kori`), so a text is easy to find. Values keep `{placeholders}` the app fills in. `**words**` are shown bold.
- **The about page's own texts** ("কেন বানানো", "যিনি বানিয়েছেন") are `why_text` and `author_text` in `text/about.json`.
- **`data/spelling.json` is the only place for the spelling data.** It now also holds the groups' names and the menu's 57 যুক্তবর্ণ with their example words. The 280-line copy in `js/spelling-parts.js` is gone, so there is nothing to keep in step.
- Texts and spelling data are part of the offline version (`build_data.py`), so an edited word reaches every phone, and they are published with the app (`export_web.py`). Before, editing `data/spelling.json` alone did not update installed copies.
- What stays in code is logic only: single letters and signs the spelling engine and the games work with. Four messages also stay in the pages, because they must show when scripts cannot run.
- A new unit test guards it all:
  - no words to read in the code;
  - every text the code or a page asks for exists, with its placeholders;
  - nothing in `text/` is left unused.
- `text/README.md` lists the files and how to edit them; runbook 4.11.


## 7.12.6 (2026-09-30)

- **Fixed: recording failed on every iPhone and iPad browser (Safari, Chrome, Firefox), on Safari, and on DuckDuckGo for Mac**, with "মাইক্রোফোন এখন অন্য কোথাও ব্যবহার হচ্ছে।"
  - All of these use Apple's engine, WebKit. To let sounds play even with the iPhone's silent switch on, the app sets the page's audio session to "playback" (`navigator.audioSession`, a WebKit-only feature). A playback session cannot use the microphone, so WebKit refused to start recording. Chrome, Firefox and Edge on other systems have no such setting, which is why they worked.
  - The recorder now switches the session to "play-and-record" just before asking for the microphone, and back to "playback" when the recording is over, so the silent-switch behaviour stays.
- **Sturdier recording everywhere:**
  - if the clean microphone request cannot start, the plain ones follow (default, then without echo cancellation);
  - Apple's engine records in its native MP4;
  - a format the browser only claimed to support falls back to its default;
  - the level meter is resumed on iOS, where it starts paused.
- **Microphone errors name the browser's answer** when it is not one the app knows, for example "মাইক্রোফোন চালু করা গেল না … (InvalidStateError)", so a remaining problem can be looked up from a screenshot.
- Tests:
  - a unit test with a stand-in WebKit that refuses to record in a playback session, which also covers the fallbacks, a refused permission and an unknown error;
  - a new browser check that recreates the iPhone situation inside Chrome: after a sound has played, a voice row records and saves.


## 7.12.5 (2026-09-30)

- **Game words as varied as possible.** The right words, wrong phrases and end-of-game sentences were picked at random each time. With 15 right words and 10 questions, 98% of games repeated a word (simulated over 2000 games).
  - They now come from shuffle bags: every word once, in a random order, before any comes back, and never the same word twice in a row.
  - The right and wrong words start a new bag every game, so there are no repeats in a game until all 15 were heard.
  - The end-of-game sentences keep one bag across games and visits, so all ten come before any repeats.
- **A pink tile can be pressed again.** Each press wobbles it, counts as a try, and says a different wrong phrase; after two tries the right tile glows, as before.
- **Fixed: a sentence could cover the picture** (the end-of-game picture on a Pixel held sideways).
  - Pictures and the sound button are now measured from the space left for them after the sentences, so they can never cover words.
  - Swept on 9 screen shapes at two menu sizes, through the question, the hint after a wrong answer, and the end of both kinds of game: no overlap anywhere, and nothing outside the slate.
  - The game tuning knobs keep their names; their values now mean a share of that space (runbook 8.6).
- **Settings sections look like the child menu's sections.**
  - On phones and tablets they are big buttons in a grid, icon above name, with nothing to scroll sideways.
  - On wide screens they stay stacked on the left.
- Tests: a unit test for the shuffle bag; the browser checks now press a pink tile twice, and look for overlaps on a sideways phone.


## 7.12.4 (2026-09-30)

- **Fixed: held sideways, the bottom of the wooden frame fell off the screen** (seen on a Pixel 9). The frame is drawn outside the card, and sideways the card ran to the very bottom. The sideways layout now keeps a thin edge below it, as tall as the frame. A sweep of 12 screen shapes (phones and tablets upright and sideways, laptops) at 4 letter and word size combinations found the whole frame and the menu button on screen every time.
- **A warning for cut words.** With big letter and word sizes, a long word can end in "…" on a small phone, for example অজগর → অজ…. Measured with all 94 words of the app on a 360 px phone, the first word is cut once letter % + word % reaches 250; a bigger letter counts because it narrows the card.
  - From there, Settings → মাপ shows a warning, with the family's own longest word cut the way the card would show it.
  - The fix it suggests is a smaller word or letter.
  - The warning updates while the sliders move.
- Tests: the size check now also covers the warning and the sideways frame on a Pixel 9-sized screen.


## 7.12.3 (2026-09-30)

- **A safety net against an empty main screen.** A family reported an empty screen, only its background, after setting "মেনু আর খেলার মাপ" to 170%. It could not be reproduced: the same settings, the real sliders and 126 combinations of letter, word and menu sizes on seven screen sizes all draw correctly in the test browser. So the page now guards against it whatever the cause:
  - after every draw, resize, turn and return to the page, it checks that the card is really on screen;
  - a page pushed out of place is put back;
  - if the card is still not visible, it uses the standard letter and word sizes and logs a warning.
- **Hard limits in the card's formula:** the letter's row takes at most 45% of the height and the word's row at most 22%, and the picture can never be negative. Nothing changes in the normal range; at the extremes (170% on a small phone) the picture keeps more room.
- **Fixed: in "অটো" the custom size slider could still be moved,** and moving it quietly switched the mode to custom. In auto mode the slider is now greyed out and locked.
- Tests: the size check now also covers the locked slider and the safety net.


## 7.12.2 (2026-09-30)

- **The hint picture is much bigger.** After a wrong answer, the listening games show the answer's picture, for example অজগর for অ. It used to be a fixed 118 × 84 px, easy for small children to miss. Now it takes most of the question area:
  - about 186 px on a phone, 374 px on a sideways tablet, 415 px on a laptop;
  - the sound button shrinks to make room, below on a tall area and beside on a wide one;
  - it pops in with a yellow ring.

  Its size is a new tuning knob, `--hint` in `css/child.css` (runbook 8.6).
- **New setting "ভুল হলে ছবি দিয়ে সাহায্য"** (Settings → খেলা, on by default). Off: no hint picture, whatever happens. It works just like the glow setting of 7.12.1.
- The browser check for game answers now also checks the hint picture: big by default, absent when switched off.


## 7.12.1 (2026-09-30)

- **New setting "দুবার ভুল হলে ঠিক টাইল জ্বলে ওঠে"** (Settings → খেলা, on by default).
  - **On:** as before, after two wrong tries the right tile glows.
  - **Off:** the right tile never glows, however many wrong tries, until it is pressed. No "help" is then counted in the tallies.
- The browser check for game answers now also covers the glow: it glows after two misses by default, and never when switched off.


## 7.12.0 (2026-09-29)

- **Every game answers the same way:**
  - **a right answer** turns the tile green and says one of **15 right words**, at random;
  - **a wrong answer** turns it pink and says one of **15 wrong phrases**; after two wrong tries the right tile glows;
  - **the pink stays** by default (easier for small children), and **"ভুল টাইল গোলাপি থাকে"** in Settings → খেলা lets it fade back instead;
  - **the end of a game** says one of **10 sentences**, under a big picture.
  - The listening and picture games used to differ: a silent red word, a spoken sentence without a colour, a repeated letter, a spelling.
- **The game words are placeholders, and they're customisable:**
  - they live in `data/ui.json`: `right` (15), `wrong` (15) and `praise` (10), with stock clips `assets/audio/ui/right-N.m4a`, `wrong-N.m4a`, `praise-N.m4a`;
  - families can reword and record every one in Settings → কণ্ঠ, and backups carry them;
  - until a clip exists, a right answer plays a chime and a wrong one a soft tone, never the device's robotic voice.
- **The games fit the screen:**
  - every game screen fills the screen exactly, upright or sideways, with nothing to scroll;
  - the question sits on one side, with the big sound button or a much bigger picture, and the answer tiles on the other;
  - the letters and words on the tiles grow with them; the text is small;
  - the end screen shows a big picture and big buttons;
  - named tuning knobs in `css/child.css` set every share (runbook 8.6).
- **The card's sizes:**
  - the letter and the word take the height they need, and the picture gets the rest: bigger text, a smaller picture, and the other way round;
  - letters and numbers are a little bigger by default;
  - the letter and word settings now go from 70 to 170%;
  - a number like ১০০ and a long word never overflow;
  - card tuning knobs are in `css/child.css`.
- **The logo and the app's name have fixed sizes again.** Their sliders are gone, and a warning appears when a name is too long for the top bar of a small phone.
- **The menu never scrolls sideways:**
  - on wide screens the section buttons wrap into rows;
  - on phones and short sideways screens it shows one level at a time: all sections as big buttons, or one section with **সব ভাগ** above it;
  - "Menu and game size" now goes up to 170%, and the menu's grids make more rows as tiles grow.
- **The voice page is restructured** into folding sections, each showing how much is in the family's own voice: letters, words and numbers, spelling, spelling signs, right words, wrong phrases, end sentences, other game sentences, the app's name.
  - **Words and numbers:** the page explains why they're recorded in the card section (the right word, with its picture and letter), with a button there.
  - **Spelling:** it says plainly that nothing needs recording.
- **The voice studio is now "বর্ণের কণ্ঠ-স্টুডিও":** the letter names, and if wanted the spelling signs. Words and numbers are recorded in the card section.
- **New `scripts/gemini_batch.py`:** it merges `gemini_voice.py` (the chosen designed voice, the delivery per kind of clip) with `tts_takes.py` (short names, optional takes, a listening page).
  - It takes a file of `[category]` lists: letter, sign, word, number, spelling, prompt, right, wrong, end, and a new **rhyme** category, to hear how Gemini reads a children's rhyme.
  - It writes `build/batch/<category>/<category>-NN.m4a`, and its page shows the exact app name to rename each one to.
  - `voices` lists the designed voices; `--voice 1` picks one.
- **Tests:**
  - a browser check for right and wrong answers, the pink setting and fit-to-screen games;
  - the size check now expects fixed logo and name, and that a bigger letter shrinks the picture;
  - a unit test for the game-word lists;
  - the other scripts that open the menu follow the two-level menu.


## 7.11.1 (2026-09-29)

- **Fixed: the size settings now work on every screen.** Measured on the child page before the fix:
  - on phones, none of the four settings changed anything;
  - on laptops, the logo and name did not change;
  - on tablets, the word, logo and name barely changed.

  The causes:
  - the letter and word settings only raised a *minimum* size that phones never reach, while fixed caps held them back;
  - the logo and name were clamped to the top bar's height.

  Each setting is now a factor on the automatic size:
  - the letter's and word's limits scale with the setting;
  - the logo and name scale from their responsive size, and the bar grows to fit them;
  - a smaller letter always shrinks, and a bigger one grows as far as its row allows.

  At 100% everything looks exactly as before. At 130% or 80% the sizes follow on phone, tablet and laptop: the letter reaches 120–130%, the word about 130%, and the logo and name the exact ratio of the chosen size.
- **Fixed: the tablet's kantha frame now stays when a tablet is held sideways.** It needed 700 px in both directions, and a sideways tablet's visible height is usually less. The rule is now at least 700 px one way and 480 px the other, which covers every tablet and never a phone.
- **Clearer microphone help:**
  - when recording is refused, the steps for the device in use (iPad/iPhone with Safari or Chrome, Android, computer) now stay under the row, and in the voice studio's status line;
  - a website that forbids the microphone with a `Permissions-Policy` header is recognised in Chrome. Chrome reports it as `NotSupportedError`, which the app used to misreport as "the microphone is in use elsewhere". It is now named as a website problem.
- The "menu and game size" setting also applies to the menu on short screens (sideways phones).
- Tests: a browser check measures the four size settings on a phone and a laptop, and checks the frame on a sideways tablet (and its absence on a sideways phone). A unit test checks the microphone help for iPad, iPhone, Chrome on iOS, Android and computers.


## 7.11.0 (2026-09-28)

- **Share card:** `assets/img/og-card.jpg` (1200 × 630, 109 KB) is shown when someone shares the app's link on WhatsApp, Facebook, X, LinkedIn or Slack. It is drawn in the app's own style:
  - a slate card with a wooden frame, holding আ, the stock watercolour picture and **আ**মার;
  - the three wooden letter blocks;
  - the name আমার বর্ণমালা with *My Alphabet*;
  - a tagline in Bangla and English, three small tags (offline, private, familiar voices), and the address.

  `scripts/make_og_card.py` remakes it, for example after changing the name or the address. It keeps the file under the 300 KB that WhatsApp accepts.
- **Crawl information in `index.html`:**
  - a clearer title and description;
  - a canonical address;
  - `robots` (index, large image previews);
  - Open Graph and X/Twitter card tags, with the card's size and alt text, and Bangla as the main language with English as an alternate;
  - structured data describing a free educational web app.

  The addresses are absolute (`https://mahbub.se/primer/`), as crawlers require.
- **Deploy guide:** to let search engines and link previews see the app, add `Allow: /primer/` to the site's `robots.txt`. It also covers Cloudflare's bot protection, and how to refresh a cached preview.
- **Small corrections:**
  - the settings-lock help says the real hold time (আড়াই সেকেন্ড, 2.5 seconds);
  - the about page's feature list describes the app as it is now (several cards per letter with the "আরেকটি শব্দ" button, spelling with ফলা, রেফ and যুক্তবর্ণ, the menu sections for older children).
- **`tests/crawl_check.py`** checks the sharing and search information, and the card's size and weight.


## 7.10.0 (2026-09-28)

- **Example words in the menu:** under every কার, ফলা, রেফ and যুক্তবর্ণ, a small everyday word shows the sign in use. The written block that shows it is tinted in the sign's colour: ন**দী**, **ব্যা**ঙ, সূ**র্য**, ডা**ক্তা**র. The word is not spelled or played. It is for a grown-up to read aloud, so the tiles stay simple for a child.
  - The examples for কার, ফলা and রেফ are the new `example` field in `data/spelling.json`. The যুক্তবর্ণ list, with its examples, moved to `js/spelling-parts.js` (`CONJUNCTS`).
  - Examples were chosen to be everyday words for children, without regionally or religiously marked choices. হসন্ত and punctuation have none.
  - Three very rare conjuncts (ঞ্ছ, ব্জ, শ্ছ) gave way to doubled letters children meet often: ন্ন (কান্না), ম্ম (সম্মান), ল্ল (পল্লী). There are still 57.
- The যুক্তবর্ণ grid has 4 columns on phones (7 on wider screens), so every example fits its tile.
- Tests: a unit test checks that every example contains its sign or যুক্তবর্ণ, and that the spelling engine agrees. The browser test checks the examples and their tint.


## 7.9.1 (2026-09-28)

- **`docs/RUNBOOK.md`: one runbook for everything.** It compiles all documents and scripts into one guide, written for a newcomer, or for a returning author who remembers nothing:
  - the big picture and a glossary;
  - setup from zero;
  - how the code works;
  - content (the card-id naming rule, adding words, pictures, numbers, sentences);
  - every way to make or fix voices;
  - spelling in depth;
  - a tour of the settings for families;
  - look and feel;
  - testing;
  - a release checklist that protects your own files;
  - publishing at mahbub.se/primer;
  - privacy;
  - troubleshooting by symptom;
  - a reference of every command, script, setting and file;
  - a checklist for coming back after a long break.
- **`scripts/tts_takes.py`:** several takes of any Bangla text with Gemini TTS, as m4a. It trims the ends of clips gently so soft final sounds stay, and makes a listening page that suggests where each take belongs. Re-runs continue after the daily limit.
- **Corrections:**
  - the spelling examples name ত as the app does ("ত", not "দন্ত্য ত");
  - the deploy guide notes that the gear opens settings with a tap unless the settings lock is on;
  - the README now describes `data/letters.json` as the source of words, and Gemini as the stock voice.


## 7.9.0 (2026-09-28)

### Publishing at mahbub.se/primer
- **Guide:** `docs/deploy-mahbub-se.md`, a step-by-step guide to publishing the app at `mahbub.se/primer` without changing the rest of the website. The site is served by Cloudflare Workers from the `anondo1969/anon` repository; the guide adds an appendix for an nginx server on Safespring.
- **`scripts/export_web.py`** copies only the files a browser needs into another site's folder, for example `../anon/primer`. Each run makes an exact mirror, and it only ever overwrites a folder it created itself.
- **`.github/workflows/publish-primer.yml`** (optional) publishes automatically from the app's own repository into the website's `primer/` folder once a `SITE_REPO_TOKEN` secret is set. Without the secret it does nothing.
- **Offline cache and "pretty URLs":** hosts such as Cloudflare redirect `index.html` to `./` and `settings.html` to `settings`. The offline cache used to store those redirected responses, which a browser refuses for page loads. It now stores clean copies, and offline page loads also find `settings` via `settings.html`.
- **`tests/e2e/subpath.py`** checks the whole setup. It serves the exported app at `/primer/` next to a stand-in website, with Cloudflare's redirects and 404 page, then checks the app online and offline, the offline cache's scope, and that the website is untouched.

### Fixes
- **Desktop:** a light-blue band behind the header and a thin two-coloured stripe between the card and the menu button came from placeholder gradients painted under the landscape paintings. The paintings now sit on the paper colour they fade into, with nothing else behind the card.
- **Tablets:** a thin vertical line could appear in the picture after tapping an arrow. It was the keyboard-focus outline of the full-height tap area. The focus ring is now drawn around the round arrow itself.


## 7.8.0 (2026-09-28)

- **Four menu sections for older children,** after খেলা:
  - **কার:** 10 tiles.
  - **ফলা:** 7 ফলা, with রেফ and হসন্ত.
  - **যুক্তবর্ণ:** 57 common conjuncts.
  - **বিরামচিহ্ন:** 15 marks.

  A tap plays the sound (the family's recording if there is one) and the menu stays open. A যুক্তবর্ণ spells itself from its letters, for example "ক, ত, যুক্ত", following the connector setting.
- **Signs as clean glyphs:** কার, ফলা, রেফ and হসন্ত are drawn as SVG glyphs, both in the menu and in Settings → কণ্ঠ → বানানের চিহ্ন. Before, the browser put them on a dotted circle (◌).
  - The shapes come from the app's own font (Noto Serif Bengali), via `scripts/make_sign_glyphs.py` → `js/sign-glyphs.js` (9 KB).
  - ো and ৌ show their two parts side by side.
  - ম, ল, ন and ণ-ফলা, which the font has only inside conjunct shapes, are drawn at subscript size.
- **Fixed: number pictures with tall drawings** (৪০ and other numbers drawn mostly as ten-rods) overflowed the picture and were cut off. The drawing now fits its box in both directions.
- 27 unit tests (a glyph for every sign) and 25 browser checks, including the new sections, no dotted circles in the menu or settings, and the number-picture fit.


## 7.7.0 (2026-09-28)

### Spelling that understands ফলা, রেফ and যুক্তবর্ণ
- **Spelling now follows the way children spell aloud:**
  - কার follow the letter directly;
  - a ফলা, রেফ or visible হসন্ত takes the connector "-য়ে";
  - a যুক্তবর্ণ lists its letters and then "যুক্ত";
  - a হসন্ত inside a যুক্তবর্ণ is never said.

  For example, ক্লান্ত is spelled "ক-য়ে ল-ফলা, আ-কার, দন্ত্য ন, ত, যুক্ত". With connectors switched off it is "ক, ল-ফলা, আ-কার, দন্ত্য ন, ত".
- **One list of spelling parts, `data/spelling.json`:**
  - 10 কার;
  - হসন্ত;
  - 7 ফলা (য, র, ব, ম, ল, ন, ণ);
  - রেফ;
  - the connectors -য়ে and যুক্ত;
  - 15 standard punctuation marks.

  The app, the voice studio and the voice scripts all read it. Each part has a stock clip (`assets/audio/signs/<key>.m4a`, made by `gemini_voice.py`) and can be recorded in the family's voice.
- **Settings → কণ্ঠ → বানানের চিহ্ন** gathers every part in one section, grouped, with a switch for the connectors and words to try.
- **Stored spelling texts** in `data/letters.json` keep their form, without connectors. Only ব্যাঙ and ইঞ্জিন change: their হসন্ত in the middle is gone. With connectors on, words that need them are spelled from parts, because the stored whole-word clip has no connectors.
- Doubled consonants (ম্ম, ন্ন) and ম্ব count as যুক্তবর্ণ rather than ফলা.

### Cards
- **A letter's other cards on the main screen:** a small button on the card cycles through them (↑/↓ on a keyboard). It can be switched off under Settings → খেলা → শিশুর পাতা.
- **The letter rule:** a new or changed card word must contain the card's letter in full form, as a letter of its own or inside a যুক্তবর্ণ, not only as a কার, ফলা or রেফ. Every stock card passes this.
- **Easier voices for new words:** the new-card form can record the word's voice straight away. The picture is optional; without one, the app's built-in picture shows. On every card the word's voice now sits right under the word, highlighted when missing, with a link to the voice studio.

### Tests
- 26 unit tests, including the spelling cases, the letter rule and the check that the two copies of the parts list are identical.
- `tests/spelling_check.py` checks that the content builder spells exactly like the app.
- 24 browser checks, including other cards, connectors on and off, and the letter rule.


## 7.6.0 (2026-09-27)

### One card on the screen
- **The child's screen is only the card**, the same on phone, tablet and desktop:
  - a small top bar: the logo and name on the left, settings on the right;
  - the card: the letter on top, the picture as wide as the card (no separate box), the word below;
  - a "সব বর্ণ ও খেলা" (all letters and games) button underneath.
- **The picture is as large as the screen allows.** It takes the full card width on phones and the free height on tablets and desktops. Phones and tablets held sideways put the picture on the left and the letter and word on the right.
- **Moving between cards:** large arrows at the picture's edges and sideways swipes. Tapping the picture or the word says the card, and tapping the letter says the letter. A second tap right after a card changes is ignored, so a quick double tap never skips a card.
- **Everything else is in one full-screen menu that slides in from the left:**
  - every vowel, consonant and number (31–100 grouped in tens);
  - all the games;
  - settings and the about page.

  A big "কার্ডে ফিরি" (back to the card) button shows a thumbnail of the current card. The menu also closes with Escape, the back gesture, a swipe to the left, or by tapping any letter (which jumps to that card).
- **The logo or the app name** returns to the card from the menu or a game, keeping exactly the card that was there, and says the app's name. The name's voice can be recorded in settings (সাজাই and কণ্ঠ) or generated with the Gemini scripts; until then, the device voice says the name.
- **Around the card:**
  - tablets get a Nakshi Kantha frame;
  - desktops get two Bangladeshi landscape paintings.

  Both show placeholders until the art exists; see [docs/art-briefs.md](docs/art-briefs.md) for exact sizes and file names.
- The spell button says "বানান"; number drawings fill the picture square.

### Cards
- **Any number of cards per letter.** Each card has a word, a meaning, a picture and voices, in an order the grown-up sets with ↑ and ↓.
- **One default card per letter**, chosen by the grown-up. It is the only card on the main screen.
- **Editing:** add a card (optionally as the new default), or edit or clear its word, meaning and picture.
- **Deleting:** any card except the default can be deleted. The only card of a letter can't be deleted either; make another card the default first. Deleted stock cards can be brought back.
- **Games use only the default cards,** unless "খেলায় অন্য কার্ডগুলোও" (other cards in the games too) is turned on in Settings → খেলা.
- **Backups and migration:** backups carry the default, the order, deleted cards, the edited words and meanings, and the name's voice. Words hidden in 7.x become deleted stock cards, which can still be brought back.

### Other
- Your peacock is the picture for ময়ূর (`assets/img/words/c35.webp`, WebP, 1080 px).
- `tests/e2e/screens.py` photographs every page on a phone, a tablet and a desktop (plus landscape) and assembles contact sheets. The unit tests (22) and the browser test (23 checks) cover the new screen and the card rules; the voice and picture pipeline tests use the new menu.


## 7.5.0 (2026-09-26)

- **Game sentences can be reworded in settings,** next to their voice (Settings → কণ্ঠ → খেলার কথা): the five prompts and a new **প্রশংসার কথা** section for the five praise lines. Each has:
  - an edit field and a button back to the original words;
  - a note of where the sentence appears;
  - play, record, upload and back-to-stock for its voice.
- **The games show the words as you wrote them:**
  - the start of a listening test and of the picture test;
  - the praise on the end screen;
  - now also "try again" (under the question after a wrong answer) and "listen again" (after "আবার শুনি"), which used to be only spoken.
- **Changed words retire the stock recording,** which says the old sentence. Your own recording plays if there is one; otherwise the device's Bangla voice reads the new words.
- Praise lines can have their own recordings (in settings and in the voice studio). The studio shows the current wording.
- The wording is stored on the device and carried in backups. Restores check it: only Bangla sentences of up to 80 characters for known sentences are accepted.
- New pure module `js/ui-text.js`. The unit tests check the wording rules, backups and the studio; the browser test rewords sentences and checks what the tests show.


## 7.4.0 (2026-09-26)

### Pictures come from image files
- Every word picture is an image file named exactly like the word's audio file, without the extension:
  - `assets/img/words/c01.png` for `words/c01.m4a` (কলা);
  - `c01-2.jpg` for কলম;
  - `.svg`, `.png`, `.jpg`, `.jpeg` or `.webp`, in any letter case.
- Numbers work the same way in `assets/img/numbers/` (`014.png`) and otherwise keep their counting drawing.
- No emoji anymore, and the seven drawn pictures are gone. **Until a word has its own picture it shows the stock picture** (`assets/img/stock-child.svg`); a missing or broken file does the same.
- `scripts/build_data.py` finds the pictures and writes `assets/img/words/README.md`: a checklist of every file name, showing which are added.
- The picture test says the word aloud when the word has no picture yet, with a button to hear it again, so it keeps working until the pictures arrive.
- Settings → কার্ড: a "ছবি বাকি" filter, a blue dot on cards that still need pictures, a "ছবি নেই" tag on words, and a note on where the files go. The size preview shows the real picture of আম.
- `gemini_add.py word … --image FILE` saves the picture under the word's audio name; `--emoji` is gone.

### Offline cache follows the files
- `sw.js` now has a content version that `scripts/build_data.py` stamps from the data, pictures and audio. Installed copies fetch new files automatically, even a picture replaced under the same name. The Gemini scripts use the same stamp.

### Tests
- New `tests/pictures_check.py`; a unit check that no word uses an emoji.


## 7.3.3 (2026-09-26)

- **Recorded sign names and letters are now used in spellings.** "বানান শুনি" used to play a word's ready-made spelling recording whenever one existed. That is the 50 main words, and all 94 after the Gemini install, so sign names and letters recorded in settings were never heard. The order is now:
  1. the word's own spelling recording;
  2. if you recorded any letter or sign name that the word uses, the spelling is built from the parts (your recordings, stock for the rest);
  3. the ready-made recording;
  4. the stock parts.
- **Settings → কণ্ঠ → বানানের কার-চিহ্ন** explains this, has a switch to go back to the ready-made recordings, and has four words to try it on (কলা, পাখি, নদী, ঘোড়া). The card editor says where each word's spelling will come from.
- New pure module `js/spelling.js` with a unit test. The browser test records আ-কার and checks that কলা is then spelled from ক, ল and the recording, and from the ready-made clip with the switch off.
- Removed two unused files (`js/settings/app.js`, `js/settings/backup-view.js`).


## 7.3.2 (2026-09-26)

- **Fits Google's daily limit.** Tier 1 allows only 100 requests a day for `gemini-3.8-flash-tts`, so the one-clip-per-request default of 7.3.1 stopped after about 90 clips. `generate` now puts several clips into each request by default (`--batch auto`):
  - 12 letters, words, numbers or sign names, separated by a long pause;
  - 6 spellings or 5 sentences, separated by a double long pause.

  The whole voice now takes about 40 requests. A run that stopped at 89 clips finishes the other 270 in 33.
- **A safer cut.** A batch is cut at its longest pauses only when they are clearly longer than every pause inside a word or spelling. Otherwise it is asked again in halves, never cut in the wrong place.
- **An accurate message at the daily limit:** which limit was hit, when it resets on your clock, and that finished clips are kept. `generate --wait` waits for the reset and continues by itself; `status` shows the requests used today.
- `tests/voice_pipeline.py` now reproduces a run stopped by the daily limit and checks that the rest finishes in under 45 requests with every clip voiced. `GEMINI_FAKE_LIMIT` simulates a limit offline.


## 7.3.1 (2026-09-26)

- **Every word gets a voice, checked.** `gemini_voice.py status` and `install` now report what the app will actually play, read from its data files: letter names, all words (every alternative and added word), spellings, numbers, prompts, praise lines and sign names. `install` names anything still missing and exits with an error.
- **New `tests/voice_pipeline.py`:** runs design, use, generate, install and an added word on a copy of the app (offline, with tones). It then checks that all 94 words and their spellings are voiced, that all 361 clips load over HTTP, and that alternatives (কলম, মিঞা) and an added word (কাক) fetch their own clips in the app.
- **Defaults for a paid key:** every clip is its own request (the most natural sound) at 20 requests a minute. Batching (`--batch 10 --rpm 8`) remains for the free tier.


## 7.3.0 (2026-09-26)

A voice made for small children in Bangladesh.

### Voice (scripts/gemini_voice.py)
- `design` creates three soft, female, Bangladeshi Bangla voices with Gemini Voice design (`bn-BD`, `gender: female`): a preschool teacher, a mother and an elder sister (আপু). Each one is auditioned with the app's own kind of speech. `use N` picks one, and `--description` designs your own.
- Every kind of clip gets its own short delivery style:
  - soft and soothing for letters and words;
  - very slow and calm for spellings;
  - very happy and excited for praise;
  - gentle and kind after a wrong answer.
- Spellings are sent with a real pause between letters (`<short pause>`). Single letters, words and numbers end with a দাঁড়ি, so they sound calm rather than like a question.
- `generate --dry-run` shows the requests word for word; `install --tempo 0.9` slows every clip without changing the pitch.
- Clips of the same kind are grouped, so batching works across sets: everything takes about 131 requests.
- The fallback voice is now Achernar (soft).

### Words and sentences
- New spoken prompts in everyday Bangladeshi Bangla, and five praise lines chosen at random at the end of a round (`data/ui.json`). The chosen line is also shown on the end screen.
- The on-screen test prompts match the spoken ones.
- ১০০ is now একশত (Bangladeshi textbook form; was একশো) and থ's second word is থলি (was থলে).
- Spellings the app builds itself pause 0.35 s between letters (was 0.14 s).


## 7.2.0 (2026-09-26)

### Added
- `scripts/gemini_voice.py`: the whole stock voice from Google Gemini TTS (default `gemini-3.8-flash-tts`, free tier; `gemini-2.5-pro-preview-tts` works with a paid key).
  - `voices` lists female voices, including Bangla ones from the Voice Library; `audition` lets you hear several.
  - `generate` resumes where it stopped, paces requests, waits on rate limits, stops cleanly at the daily limit, and can put several single words in one request (`--batch`).
  - `status` shows progress and odd clips; `install` backs up and replaces the audio, rebuilds the data and bumps the offline cache.
  - No Python packages needed; offline self-test with `GEMINI_FAKE=1`.
- `scripts/gemini_add.py`: add words to any letter (one at a time or from a CSV), change the spoken test prompts, add praise lines, list and remove, all in the remembered voice.
- `data/ui.json` (prompt sentences and praise lines) and optional `data/extra-words.json` (added words), merged by `scripts/build_data.py`.
- The end of a round picks a random praise line when `data/ui.json` has any; settings and the voice studio show the current prompt sentences.
- `docs/gemini-voice.md`: step-by-step guide.

### Changed
- The service worker caches `data/ui.json` and praise clips (a missing praise clip cannot block the offline cache).
- Service worker version 7.2.0.


## 7.1.0 (2026-09-26)

### Added
- কণ্ঠ-স্টুডিও (settings → কণ্ঠ): guided recording of letter names, words, numbers, prompts and sign names, one tap each, with automatic stop after the speaker falls quiet, playback and auto-advance; resumable; keyboard shortcuts (Space, ← →).
- The recorder can stop on silence (`startRecording({ stopOnSilence: true })`).
- `scripts/make_voice.py`: regenerates all 354 stock clips with a neural voice. Engines:
  - `edge` (default `bn-BD-NabanitaNeural`, female);
  - `azure` (same voices, licensed API);
  - `parler` (AI4Bharat Indic Parler-TTS, female speakers Aditi, Rashmi, Riya);
  - `espeak`.
  It trims each clip, evens its loudness, rebuilds the data, and can try out a sample with `--out`.
- `scripts/voice_from_backup.py`: turns a backup's recordings into the stock voice (v6 and v7 backups).
- `scripts/fetch_font.py`: downloads official Noto Serif Bengali Regular and Bold, keeps the Bangla part, writes WOFF2 (or TTF) and the licence; also works from a downloaded zip.
- `docs/voice.md`.

### Changed
- Noto Serif Bengali is declared as Regular and Bold faces (installed copy, WOFF2, TTF); the service worker caches whichever font files exist.
- Service worker version 7.1.0.

### Not included
- The font files and a new recorded voice: the build environment had no internet access. The scripts above produce both in a minute on a connected machine; direct download links are in `assets/fonts/README.txt`.


## 7.0.0 (2026-09-26)

A rebuild of v6 that keeps all of its learning flows and changes how they are made.

### Security
- Card words, the app title and restored backup content were inserted with `innerHTML` in v6, so a crafted backup (or a typed word) could run script. Every view now builds DOM nodes with `textContent`; no HTML parser touches user or backup data.
- A strict Content-Security-Policy on every page (`script-src 'self'`, no inline script or style, `object-src 'none'`, `base-uri 'none'`) plus Trusted Types (`require-trusted-types-for 'script'`), so an HTML string sink cannot be used even by mistake. The service worker is registered through a named policy.
- Backup restore validates everything: card ids must exist, words and titles must be Bangla text, pictures must really be WebP/JPEG/PNG and recordings WAV (checked by their first bytes, not the name), sizes are capped, settings and tallies are clamped to their allowed values, and anything else is skipped and counted. Restored photos are re-encoded on the device.
- The ZIP reader checks bounds, checksums, entry names and total size, refuses encrypted entries, and stops decompression at the declared size (no “zip bombs”).
- Word and title inputs accept Bangla only (max 24 and 40 characters).
- `_headers` adds `frame-ancestors 'none'`, `nosniff`, `no-referrer` and a Permissions-Policy for hosts that support it.

### Fixed
- Tapping the correct answer twice advanced two questions.
- The “no repeated question” check started only from the third question; rounds are now drawn like a shuffled deck.
- The ড card highlighted ড় in ঘোড়া, and য highlighted য় (substring matching); highlighting now compares letters.
- A failed audio load stayed cached until reload.
- The iPhone silent switch muted all sound (the app now uses the “playback” audio session).
- Test buttons used 🔤/🔢 emoji, which show Latin “abc/1234”; the slate counter used Latin digits.
- ং ঃ ঁ relied on a no-break-space trick and showed dotted circles on some systems; they are now drawn from glyph outlines.
- Every tap rebuilt the whole screen, which dropped keyboard focus and cut the press animation; the screen is now updated in place.
- Object URLs of personal pictures were never released.
- A recording could not be stopped early; recordings are now trimmed with a windowed loudness gate instead of a single-sample threshold.
- Records written while a word was being changed could overwrite each other; card edits now run in one IndexedDB transaction.

### Added
- All alternative words from the project report: 94 words on 50 letters, with notes on unusual ones (ঐ, উঃ, গাঢ়, মিঞা).
- Repeated taps on a letter (or “আরেকটি শব্দ”) cycle its words; the picture and word test draws from all words.
- Grown-ups can add their own words, choose the first word, hide words, and give every word its own photo, word recording and spelling recording.
- Spelling for any word from letter voices plus vowel-sign names (`assets/audio/signs/`, cut from the stock spelling clips by `scripts/build_sign_audio.py`); the sign names can be re-recorded.
- On-device Bangla voice for words without a clip (local voices only), with a switch.
- Optional settings lock: hold the settings button for two seconds.
- “কণ্ঠ বাকি” and “বদলানো” filters in the card list; a merge option on restore; share button for backups where supported; persistent-storage request.
- New stock picture (child with a slate) and slate app icons, including a maskable icon; hand-drawn pictures for একতারা, ওল, চক, যব, লাটিম, গাঢ়, শরৎ.
- Unit tests (14) and an end-to-end browser test (18 steps).

### Changed
- One settings page with six sections replaces the v6 settings page plus the separate grown-ups overlay; old `index.html#customize|#cards|#backup` links redirect.
- Backup format 7 (multi-word cards, prompt and sign-name clips). Formats 1 to 6 and `okkh-backup` still restore.
- IndexedDB schema 2, migrated automatically from v6 data.
- Recordings and uploads are stored as 16 kHz mono WAV.
- Code split into small modules with one job each; stylesheets split into base, child, settings and about.
