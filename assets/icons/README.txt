Icon exports from the attached icon.png

The black mark is unchanged. Its original white surroundings are replaced by
uniform square white canvases; the mark is about 72% of the canvas width in
normal app icons and 60% in the maskable icons. Tiny favicons use 80–84% to
stay legible. All PNGs are opaque, without rounded corners or shadows.

Main files:
- favicon.ico: 16, 32, and 48 px in one file
- favicon-16x16.png, favicon-32x32.png, favicon-48x48.png: browser tabs
- apple-touch-icon.png: 180 x 180 px (iPhone/iPad home screen)
- android-chrome-192x192.png and android-chrome-512x512.png: PWA icons
- maskable-icon-192x192.png and maskable-icon-512x512.png: extra padded PWA icons
- icon-192.png and icon-512.png: convenient copies for common app paths
- other named sizes: optional exports for existing app configuration

Example HTML (adjust URLs to match where you put the files):
<link rel="icon" href="/favicon.ico" sizes="any">
<link rel="icon" type="image/png" sizes="32x32" href="/favicon-32x32.png">
<link rel="apple-touch-icon" sizes="180x180" href="/apple-touch-icon.png">

Example web app manifest icons array (adjust URLs if needed):
"icons": [
  {"src":"/android-chrome-192x192.png","sizes":"192x192","type":"image/png","purpose":"any"},
  {"src":"/android-chrome-512x512.png","sizes":"512x512","type":"image/png","purpose":"any"},
  {"src":"/maskable-icon-192x192.png","sizes":"192x192","type":"image/png","purpose":"maskable"},
  {"src":"/maskable-icon-512x512.png","sizes":"512x512","type":"image/png","purpose":"maskable"}
]
