# The app's texts

Every word the app shows on screen lives in one file, `text/texts.json`, in one section per place in the app. The code only names the texts (`T('games.saabash')`, or `data-text="games.saabash"` in a page), so changing a word never means touching code.

| Section | Where the words appear |
|---|---|
| `app` | the app's default name, and the game sentences' built-in fallbacks |
| `card-and-menu` | the child's main screen (the card) and the menu |
| `games` | the games: titles, levels, buttons, the end screen |
| `messages` | error messages and the microphone help |
| `first-launch` | the welcome page's own words, and the video's title and note |
| `about` | the about page (also shown on the welcome page), including your own "কেন বানানো" (`why_text_…`) and "যিনি বানিয়েছেন" (`author_text`) |
| `settings` | the settings page's header, menu and shared buttons |
| `settings-identity` | Settings → সাজাই |
| `settings-cards` | Settings → কার্ড |
| `settings-rhymes` | Settings → ছড়া: the rhymes' text size, and each verse's picture and voice |
| `settings-games` | Settings → খেলা |
| `settings-voices` | Settings → কণ্ঠ, including the switch for the device's own voice |
| `settings-studio` | the voice studio (কণ্ঠ-স্টুডিও) |
| `settings-backup` | Settings → ব্যাকআপ, and the note inside a backup file |
| `settings-slate` | Settings → স্লেট: what the child's slate shows, its card sizes and the tile size |

## Changing a text

1. Find the words, for example with your editor's search: `"kard_jog_kori": "কার্ড যোগ করি"`.
2. Change only the part after the colon, inside the quotes. The key before the colon (Bangla in Latin letters) is how the code finds it: leave it as it is.
3. Keep every `{placeholder}`: the app fills it in, for example `{letter}` becomes ক.
4. Inside a text, use the curly quotes “ ” (a plain `"` would end the text). `**words**` are shown bold.
5. Reload the page to see it. Before publishing, run `python3 scripts/build_data.py` (the publishing workflow does this for you): it gives the offline copy a new version, so phones fetch the new words.

`npm test` checks that every text the code or a page asks for exists, that no placeholder is lost, that no text here is left unused, and that no display text has crept into the code.

## Not here

- Words each family can change: the game words and sentences in `data/ui.json`, and, in Settings, their own app name, card words and sentences.
- Card words and number words: `data/letters.json`, `data/numbers.json`.
- The names of the spelling parts (আ-কার …), their example words, and the menu's যুক্তবর্ণ: `data/spelling.json`.
- A few messages in the pages themselves, because they must show when scripts cannot run: the two in `app.html` and "খোলা হচ্ছে…" in `settings.html`; and each page's title in its `<head>`.
