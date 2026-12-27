Noto Serif Bengali (optional, recommended)
==========================================

The app asks for "Noto Serif Bengali" in this order: a copy installed on the
device, then these files, then the device's own Bangla font:

    assets/fonts/NotoSerifBengali-Regular.woff2   (or .ttf)
    assets/fonts/NotoSerifBengali-Bold.woff2      (or .ttf)

Easiest: run the script (downloads the official files, keeps only the Bangla
part, writes WOFF2 when brotli is installed, fetches the licence):

    pip install fonttools brotli
    python3 scripts/fetch_font.py

Or download by hand from the official sources:

    Noto project (direct files):
      https://notofonts.github.io/bengali/fonts/NotoSerifBengali/hinted/ttf/NotoSerifBengali-Regular.ttf
      https://notofonts.github.io/bengali/fonts/NotoSerifBengali/hinted/ttf/NotoSerifBengali-Bold.ttf
      (all formats: https://notofonts.github.io/bengali/)
    Google Fonts (zip):
      https://fonts.google.com/noto/specimen/Noto+Serif+Bengali   ("Get font")

then either copy the two .ttf files here, or let the script shrink them:

    python3 scripts/fetch_font.py --from ~/Downloads/Noto_Serif_Bengali.zip

Licence: SIL Open Font License 1.1. Keep OFL.txt next to the font files.
