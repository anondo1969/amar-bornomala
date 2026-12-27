# Word pictures

Put one picture per word in this folder, named **exactly like the word's audio file without the
extension** (the audio is in `assets/audio/words/`). Any of `.svg`, `.png`, `.jpg`, `.jpeg` or
`.webp` works. Then run `python3 scripts/build_data.py`, which wires them in and makes installed
copies of the app fetch them.

- `c01` is the main word of a letter (কলা for ক); `c01-2`, `c01-3` … are its other words.
- A word without a picture shows the app's built-in picture (`assets/img/logo.webp`) for now.
- Numbers work the same way in `assets/img/numbers/` (`000.png` … `100.png`); a number without
  a picture keeps its counting drawing.
- Square-ish pictures look best; they are shown whole (never cropped) on a light card.

**101 of 101 word pictures added; 101 of 101 number pictures.** This list is rewritten
by `scripts/build_data.py`.

| Letter | Word | Meaning | File name (+ .svg/.png/.jpg/.jpeg) | Added |
|---|---|---|---|---|
| অ | অজগর | python | `v01` | v01.webp |
| আ | আম | mango | `v02` | v02.webp |
| ই | ইঁদুর | mouse | `v03` | v03.webp |
| ই | ইট | brick | `v03-2` | v03-2.webp |
| ঈ | ঈগল | eagle | `v04` | v04.webp |
| উ | উট | camel | `v05` | v05.webp |
| ঊ | ঊষা | dawn | `v06` | v06.webp |
| ঋ | ঋতু | season | `v07-2` | v07-2.webp |
| ঋ | ঋষি | sage | `v07` | v07.webp |
| এ | এক | one | `v08-2` | v08-2.webp |
| এ | একতারা | one-string lute | `v08` | v08.webp |
| ঐ | ঐ | that one (pointing) | `v09-2` | v09-2.webp |
| ঐ | ঐরাবত | the great elephant of legend | `v09` | v09.webp |
| ও | ওড়না | scarf | `v10-2` | v10-2.webp |
| ও | ওল | elephant-foot yam | `v10` | v10.webp |
| ঔ | ঔষধ | medicine | `v11` | v11.webp |
| ক | কলা | banana | `c01` | c01.webp |
| ক | কলম | pen | `c01-2` | c01-2.webp |
| খ | খরগোশ | rabbit | `c02` | c02.webp |
| খ | খাট | bed | `c02-3` | c02-3.webp |
| খ | খই | puffed rice | `c02-2` | c02-2.webp |
| গ | গরু | cow | `c03` | c03.webp |
| গ | গাছ | tree | `c03-2` | c03-2.webp |
| গ | গাড়ি | car | `c03-3` | c03-3.webp |
| ঘ | ঘোড়া | horse | `c04-3` | c04-3.webp |
| ঘ | ঘড়ি | clock | `c04` | c04.webp |
| ঘ | ঘর | house | `c04-2` | c04-2.webp |
| ঙ | ব্যাঙ | frog | `c05` | c05.webp |
| ঙ | আঙুল | finger | `c05-2` | c05-2.webp |
| চ | চামচ | spoon | `c06-3` | c06-3.webp |
| চ | চশমা | glasses | `c06` | c06.webp |
| চ | চক | chalk | `c06-2` | c06-2.webp |
| ছ | ছাগল | goat | `c07-2` | c07-2.webp |
| ছ | ছাতা | umbrella | `c07` | c07.webp |
| জ | জাহাজ | ship | `c08` | c08.webp |
| জ | জবা | hibiscus | `c08-2` | c08-2.webp |
| ঝ | ঝুড়ি | basket | `c09-2` | c09-2.webp |
| ঝ | ঝড় | storm | `c09` | c09.webp |
| ঞ | মিঞা | man (older spelling), loving senior | `c10-2` | c10-2.webp |
| ঞ | ইঞ্জিন | engine | `c10` | c10.webp |
| ট | টমেটো | tomato | `c11` | c11.webp |
| ট | টব | flower pot | `c11-2` | c11-2.webp |
| ঠ | ঠোঁট | lips | `c12` | c12.webp |
| ঠ | ঠোঙা | paper cone (snack bag) | `c12-3` | c12-3.webp |
| ঠ | ঠেলাগাড়ি | handcart | `c12-2` | c12-2.webp |
| ড | ডিম | egg | `c13` | c13.webp |
| ড | ডাব | green coconut | `c13-2` | c13-2.webp |
| ঢ | ঢেউ | wave | `c14-2` | c14-2.webp |
| ঢ | ঢোল | drum | `c14` | c14.webp |
| ণ | হরিণ | deer | `c15` | c15.webp |
| ণ | বাণ | arrow | `c15-2` | c15-2.webp |
| ত | তরমুজ | watermelon | `c16` | c16.webp |
| ত | তারা | star | `c16-2` | c16-2.webp |
| থ | থালা | plate | `c17` | c17.webp |
| থ | থলি | bag | `c17-2` | c17-2.webp |
| দ | দরজা | door | `c18-2` | c18-2.webp |
| দ | দই | yogurt | `c18` | c18.webp |
| ধ | ধান | paddy | `c19` | c19.webp |
| ধ | ধনুক | bow | `c19-2` | c19-2.webp |
| ন | নদী | river | `c20-2` | c20-2.webp |
| ন | নৌকা | boat | `c20` | c20.webp |
| প | পাতা | leaf | `c21-2` | c21-2.webp |
| প | পাখি | bird | `c21` | c21.webp |
| ফ | ফুল | flower | `c22` | c22.webp |
| ফ | ফল | fruit | `c22-2` | c22-2.webp |
| ব | বাঘ | tiger | `c23-2` | c23-2.webp |
| ব | বই | book | `c23` | c23.webp |
| ভ | ভাত | rice | `c24-2` | c24-2.webp |
| ভ | ভাল্লুক | bear | `c24` | c24.webp |
| ম | মা | mother | `c25-2` | c25-2.webp |
| ম | মাছ | fish | `c25` | c25.webp |
| য | যমজ | twins | `c26` | c26.webp |
| য | যব | barley | `c26-2` | c26-2.webp |
| র | রানী | queen | `c27-3` | c27-3.webp |
| র | রাজা | king | `c27` | c27.webp |
| র | রকেট | rocket | `c27-2` | c27-2.webp |
| ল | লেবু | lemon | `c28` | c28.webp |
| ল | লাটিম | spinning top | `c28-2` | c28-2.webp |
| শ | শিয়াল | jackal | `c29` | c29.webp |
| শ | শামুক | snail | `c29-3` | c29-3.webp |
| শ | শাপলা | water lily | `c29-2` | c29-2.webp |
| ষ | ষাঁড় | bull | `c30` | c30.webp |
| ষ | ষোলো | sixteen | `c30-2` | c30-2.webp |
| স | সিংহ | lion | `c31` | c31.webp |
| স | সাপ | snake | `c31-2` | c31-2.webp |
| হ | হাতি | elephant | `c32-2` | c32-2.webp |
| হ | হাঁস | duck | `c32` | c32.webp |
| ড় | পাহাড় | hill | `c33-2` | c33-2.webp |
| ড় | ঘোড়া | horse | `c33` | c33.webp |
| ঢ় | আষাঢ় | first month of the rains | `c34` | c34.webp |
| ঢ় | গাঢ় | deep (colour) | `c34-2` | c34-2.webp |
| য় | ময়ূর | peacock | `c35` | c35.webp |
| য় | টিয়া | parrot | `c35-2` | c35-2.webp |
| ৎ | উৎসব | festival | `c36` | c36.webp |
| ৎ | শরৎ | autumn | `c36-2` | c36-2.webp |
| ং | রং | colour | `c37` | c37.webp |
| ং | সিংহ | lion | `c37-2` | c37-2.webp |
| ঃ | দুঃখ | sadness | `c38` | c38.webp |
| ঃ | উঃ | ouch | `c38-2` | c38-2.webp |
| ঁ | চাঁদ | moon | `c39` | c39.webp |
| ঁ | হাঁস | duck | `c39-2` | c39-2.webp |
