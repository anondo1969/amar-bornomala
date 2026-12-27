# Security and privacy

## What the app promises

- No account, no analytics, no ads, no third-party requests.
- After the first visit it runs with the network off.
- Personal pictures, recordings, words and settings stay in this browser's IndexedDB. They leave the device only inside a backup file the grown-up creates.
- Photos are decoded and re-encoded on the device, which removes location and other metadata.
- The microphone is on only while a recording is running.

## Threats and what stops them

| Threat | Protection |
|---|---|
| Script inside a word, title or backup (stored XSS) | text is only ever set with `textContent`; no HTML sinks in the code; CSP `script-src 'self'` with no inline script; Trusted Types required |
| A crafted backup with wrong ids, types or sizes | `backup.js` accepts only real card ids, Bangla-only text, WebP/JPEG/PNG and WAV files checked by their first bytes, capped sizes; settings and tallies are sanitized; the rest is skipped and counted |
| A backup that is not what it claims (ZIP tricks) | `zip.js` checks bounds and CRC32, refuses encrypted entries, ignores odd names, caps entry count and size, and stops decompression at the declared size |
| An SVG or HTML file posing as a photo | only WebP/JPEG/PNG signatures are accepted, and restored photos are re-encoded |
| Absurd settings from a backup (a million questions, a 5,000 px letter) | `sanitizeSettings()` clamps every value to its allowed range or list |
| Framing or clickjacking | `frame-ancestors 'none'` in `_headers` (hosts that support it) |
| Losing the family's data | persistent-storage request, backup nudges, “Home Screen” advice for iPhone and iPad |
| A child wandering into settings | optional two-second hold on the settings button |

## Headers

Every page sets this policy in a `<meta>` tag:

```text
default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' blob:; media-src 'self' blob:;
font-src 'self'; connect-src 'self'; worker-src 'self'; manifest-src 'self'; object-src 'none';
base-uri 'none'; form-action 'none'; require-trusted-types-for 'script'; trusted-types amar-sw
```

`_headers` repeats it with `frame-ancestors 'none'` and adds `X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer`, a Permissions-Policy (microphone and camera for this site only) and `Cross-Origin-Opener-Policy: same-origin`. GitHub Pages cannot set headers; the meta policy still applies there.

## Keeping data safe

Browsers may clear a site's storage. The app asks for persistent storage; Safari 17 and later exempt a persistent site from eviction, Chromium browsers decide on their own, Firefox asks the user. Safari can also delete a website's storage after seven days of Safari use without a visit; a web app added to the Home Screen keeps its own clock. On iPhone and iPad, add the app to the Home Screen, and keep a recent backup.

## On-device voice

For words without a clip, the app may use the device's speech synthesis, but only voices marked as local (`localService`), so no text is sent to a speech server. The switch is in settings → খেলা.
