// Offline cache. On install it stores the app shell and every stock picture
// and clip listed in the content files, so the app works without a network
// after the first visit. Pages are fetched network-first (updates arrive when
// online), everything else cache-first. Only same-origin GET requests are
// handled; nothing personal passes through here (it lives in IndexedDB).

const RELEASE = 'amar-borno-mala-8.12.2';
// Written by scripts/build_data.py: it changes whenever data, pictures or audio change,
// so installed copies fetch the new files.
const CONTENT = '591aaf2db0';
const VERSION = `${RELEASE}-${CONTENT}`;

const SHELL = [
  './', 'index.html', 'app.html', 'welcome.html', 'settings.html', 'about.html', 'manifest.webmanifest',
  'css/base.css', 'css/child.css', 'css/settings.css', 'css/about.css', 'css/welcome.css',
  'js/about.js', 'js/audio.js', 'js/backup.js', 'js/bn.js', 'js/card-edit.js', 'js/content.js',
  'js/dom.js', 'js/icons.js', 'js/learn.js', 'js/main.js', 'js/media.js', 'js/messages.js',
  'js/numbers.js', 'js/picture.js', 'js/quiz-engine.js', 'js/quiz.js', 'js/returning.js', 'js/rotation-fix.js', 'js/settings-schema.js', 'js/spelling.js',
  'js/store.js', 'js/text.js', 'js/video.js', 'js/welcome.js', 'js/zip.js',
  'js/settings/backup.js', 'js/settings/cards.js', 'js/settings/games.js', 'js/settings/identity.js', 'js/settings/page.js', 'js/settings/rhymes.js', 'js/settings/slate.js',
  'js/settings/studio.js', 'js/settings/ui.js', 'js/settings/voices.js',
  'data/letters.json', 'data/numbers.json', 'data/rhymes.json', 'data/ui.json', 'data/spelling.json', 'data/sign-glyphs.json',
  'text/texts.json',
  'assets/img/logo.webp', 'assets/img/chalk-noise.png', 'assets/img/og-card-nakshi.jpg', 'assets/img/amar-bornomala-banner.webp',
  'assets/rhymes/own-rhyme.webp', 'assets/rhymes/own-rhyme.thumb.webp',      // a family's own rhyme card without its own picture
  'assets/img/signs/anusvar.svg', 'assets/img/signs/bisorgo.svg', 'assets/img/signs/chandrabindu.svg',
  'assets/icons/icon-192.png', 'assets/icons/icon-512.png', 'assets/icons/apple-touch-icon.png',
  'assets/guide/custom-title.svg', 'assets/guide/custom-photo.svg', 'assets/guide/custom-card.svg',
  'assets/guide/record-browser.svg', 'assets/guide/backup-bundle.svg', 'assets/guide/restore-bundle.svg',
  'assets/guide/private-backup.svg', 'assets/guide/rhymes.svg', 'assets/guide/slate.svg', 'assets/guide/games.svg',
  'assets/guide/app-tour.svg', 'assets/guide/app-tour-phone.svg',
  'assets/audio/ui/listen-touch.m4a', 'assets/audio/ui/spell.m4a', 'assets/audio/ui/well-done.m4a',
  'assets/paper/paper-overview-phone.svg',  'assets/paper/paper-overview.svg',
  'assets/audio/ui/try-again.m4a', 'assets/audio/ui/again.m4a',
  ...['aa', 'i', 'ii', 'u', 'uu', 'ri', 'e', 'oi', 'o', 'ou', 'hasanta'].map((k) => `assets/audio/signs/${k}.m4a`),
];
const OPTIONAL = [...['woff2', 'ttf'].flatMap((ext) => ['Regular', 'Bold'].map((w) => `assets/fonts/NotoSerifBengali-${w}.${ext}`)),
  'assets/audio/ui/app-name.m4a', 'assets/audio/ui/count.m4a',   // count: the counting game's prompt, once it is recorded
  ...['kantha-frame.svg', 'kalka-corner.svg', 'kantha-field.svg'].map((f) => `assets/img/frame/${f}`),
  ...['left', 'right'].flatMap((side) => [`assets/img/bg/${side}-1080.webp`, `assets/img/bg/${side}-1350.webp`])];

async function contentFiles(cache) {
  const files = [];
  const read = async (url) => (await cache.match(url))?.json();
  for (const card of (await read('data/letters.json')) || []) {
    files.push(card.audio);
    for (const w of card.words) files.push(w.audio, w.spelling, w.image);
  }
  for (const n of (await read('data/numbers.json')) || []) files.push(n.audio, n.image);
  // praise lines (data/ui.json) are added one by one in install, so a missing clip cannot block it;
  // the rhymes too (addRhymes), since there can be many
  return [...new Set(files.filter(Boolean))];
}

// Some hosts redirect page names (Cloudflare: /primer/index.html → /primer/, settings.html → settings).
// A redirected response cannot answer a page load, so the cache keeps a clean copy instead.
const clean = async (res) => (res && res.redirected
  ? new Response(await res.blob(), { status: res.status, statusText: res.statusText, headers: res.headers })
  : res);

// While installing, every file is asked from the server (a browser may keep a copy in its own HTTP cache for a
// while: on GitHub Pages for ten minutes). Otherwise a new offline copy could be filled with yesterday's data.
const FRESH = { cache: 'no-cache' };

const readJson = async (cache, url) => {
  try { const res = await cache.match(url); return res ? await res.json() : null; } catch { return null; }
};

/**
 * What can be taken from the previous offline copy instead of downloaded again. data/files.json (written by
 * scripts/build_data.py) gives every file in assets/ a fingerprint of its content; a file whose fingerprint
 * did not change is copied over from the old copy. So adding a rhyme, or a new picture or voice, downloads
 * only that, not every picture of the app again. Returns url → the old response, or null.
 */
async function reusable(cache) {
  const none = async () => null;
  try {
    await addOne(cache, 'data/files.json');
    const now = await readJson(cache, 'data/files.json');
    if (!now) return none;
    for (const key of await caches.keys()) {
      if (key === VERSION || !key.startsWith('amar-borno-mala-')) continue;
      const old = await caches.open(key);
      const before = await readJson(old, 'data/files.json');
      if (before) return async (url) => (now[url] && now[url] === before[url] ? (await old.match(url)) || null : null);
    }
  } catch { /* no fingerprints: everything is downloaded */ }
  return none;
}

/** Like cache.addAll (all or nothing), but stores clean copies of redirected responses, and keeps unchanged files. */
async function addAllClean(cache, urls, reuse = async () => null) {
  const got = await Promise.all(urls.map(async (url) => {
    const kept = await reuse(url);
    if (kept) return [url, kept];
    const res = await fetch(url, FRESH);
    if (!res.ok) throw new TypeError(`offline cache: ${url} answered ${res.status}`);
    return [url, await clean(res)];
  }));
  await Promise.all(got.map(([url, res]) => cache.put(url, res)));
}
const addOne = async (cache, url, reuse = async () => null) => {
  const kept = await reuse(url);
  if (kept) { await cache.put(url, kept); return; }
  const res = await fetch(url, FRESH);
  if (res.ok) await cache.put(url, await clean(res));
};

/**
 * The rhymes' files (ছড়া, data/rhymes.json), as many as there are: their small pictures and voices first,
 * then the pictures, a few at a time. None can block the install; a file that cannot be fetched now is
 * kept the first time it is shown (the fetch handler below).
 */
async function addRhymes(cache, reuse) {
  const rhymes = ((await readJson(cache, 'data/rhymes.json')) || []).filter((r) => Array.isArray(r?.verses));
  const of = (key) => rhymes.flatMap((r) => r.verses.map((v) => v?.[key]));
  const queue = [...new Set([...of('thumb'), ...of('audio'), ...of('image')].filter((u) => typeof u === 'string' && u))];
  const worker = async () => {
    for (let url = queue.shift(); url; url = queue.shift()) await addOne(cache, url, reuse).catch(() => {});
  };
  await Promise.all(Array.from({ length: 6 }, worker));
}

self.addEventListener('install', (event) => {
  event.waitUntil((async () => {
    const cache = await caches.open(VERSION);
    const reuse = await reusable(cache);               // unchanged pictures and sounds come from the old copy
    await addAllClean(cache, SHELL, reuse);            // (the code, the pages and the data are always fetched)
    await addAllClean(cache, await contentFiles(cache), reuse);
    const praise = ((await readJson(cache, 'data/ui.json')) || {}).praise || [];
    await Promise.all(praise.map((p) => addOne(cache, p.audio, reuse).catch(() => {})));
    // every spelling part's stock clip: new parts may not be recorded yet, so none can block install
    const parts = ((await readJson(cache, 'data/spelling.json')) || {}).parts || [];
    await Promise.all(parts.map((p) => addOne(cache, `assets/audio/signs/${p.key}.m4a`, reuse).catch(() => {})));
    await addRhymes(cache, reuse);
    await Promise.all(OPTIONAL.map((url) => addOne(cache, url, reuse).catch(() => {})));
    await self.skipWaiting();
  })());
});

self.addEventListener('activate', (event) => {
  event.waitUntil((async () => {
    for (const key of await caches.keys()) if (key !== VERSION) await caches.delete(key);
    await self.clients.claim();
  })());
});

self.addEventListener('fetch', (event) => {
  const req = event.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  if (url.origin !== self.location.origin) return;
  if (req.mode === 'navigate') {
    event.respondWith((async () => {
      try {
        const fresh = await fetch(req);
        if (fresh.ok) (await caches.open(VERSION)).put(req, await clean(fresh.clone()));
        return fresh;
      } catch {
        // pretty URLs (Cloudflare: /primer/settings) match the precached settings.html
        const named = url.pathname.endsWith('/') ? `${url.pathname}index.html` : `${url.pathname}.html`;
        return clean((await caches.match(req, { ignoreSearch: true })) || (await caches.match(named))
          || (await caches.match('./')) || (await caches.match('index.html')));
      }
    })());
    return;
  }
  event.respondWith((async () => {
    const hit = await caches.match(req, { ignoreSearch: true });
    if (hit) return hit;
    const res = await fetch(req);
    if (res.ok && res.type === 'basic') (await caches.open(VERSION)).put(req, res.clone());
    return res;
  })());
});
