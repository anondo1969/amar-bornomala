# Screens and input

## One layout everywhere

Every device shows the same thing: a small **top bar**, the **card** and the **menu button**.

- **Top bar:** logo and app name on the left (tapping them returns to the card and says the name), settings on the right. With the settings lock on, settings open only after a long press.
- **Card:** the letter on top, the picture in the middle as wide as the card, the word below. The word has two round buttons: বানান (spelling) and a speaker (say it again).
- **Menu button:** "সব বর্ণ, সংখ্যা, ছড়া ও খেলা" (all letters, numbers, rhymes and games), under the card, with four wooden blocks: অ, a book, ১ and the games.
- **A rhyme's verse (ছড়া):** upright, the text above the picture; sideways (on any screen, computers included), the picture on the left in a part of its own (a square as tall as the card allows; wider for a wide picture) and the text on the right, on as many lines as it needs. On a computer the picture's part is about 70 %; on a touch screen the card fills the width and the text has the rest. The text is the largest size at which the rhyme's longest verse fits (at most 34 px; `fitVerse` in `js/learn.js` measures it on hidden copies of the verses), the same on every verse. The picture is always whole.

The picture is always as large as possible without scrolling:

| Screen | What limits the picture | Example picture size |
|---|---|---|
| Phone, upright | the width: full card width | about 358 px on 390×844 |
| Phone or tablet, sideways | the height: the picture moves to the left, letter and word to the right; the card fills the width (a sideways phone is short, so the room goes to the letter and word, as on a rhyme's verse) | about 306 px on 844×390; about 544 px on 1024×768 |
| Tablet, upright | the height | about 612 px on 820×1180 |
| Desktop | the height; the card stays upright in the middle | about 536 px on 1440×900; about 644 px on 1920×1080 |

The spare space around the card holds a Nakshi Kantha frame on tablets and two landscape paintings on desktops (placeholders until the art exists; see [art-briefs.md](art-briefs.md)). In settings → মাপ (size), the letter and the word can be made larger or smaller; the picture adapts.

## The menu

A full-screen panel that slides in from the left. It has five sections:
- স্বরবর্ণ (vowels);
- ব্যঞ্জনবর্ণ (consonants);
- ০–৩০ (numbers 0 to 30);
- ৩১–১০০ (numbers 31 to 100, grouped in tens);
- খেলা (all games).

The grown-up settings and the about page are at the bottom. The current card is highlighted.

Going back is always easy:
- the big "কার্ডে ফিরি" (back to the card) button, which shows a thumbnail of the card;
- tapping any letter or number, which also jumps to it;
- Escape;
- the phone's back gesture or the browser's back button;
- a swipe to the left;
- tapping the logo.

## Input

| Input | What it does |
|---|---|
| Arrows at the picture's edges, or a sideways swipe on the picture | previous or next card in the same section |
| Tap on the picture or the word | says the card (letter, then word) |
| Tap on the letter | says the letter |
| বানান button | spells the word |
| Keyboard | ← → previous or next card; Tab, Enter and Space work everywhere; Escape closes the menu or a game |

Protections for small hands:
- a second tap within a quarter second of a card change is ignored;
- long, slow taps still count as taps;
- a swipe must be clearly sideways;
- the settings lock needs a long press;
- so does the menu lock, on the menu button (সব বর্ণ, সংখ্যা, ছড়া ও খেলা), if a family switches it on.

## Accessibility

- The menu is a real modal dialog: focus stays inside, Escape closes it, and focus returns to the menu button.
- Every control has an accessible name (the browser test checks this).
- Motion is reduced when the system asks for it.
