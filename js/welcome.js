// The welcome page (index.html: the app's own address, /primer/): the first page for new visitors
// and for search engines. Returning visitors go straight on to the app (app.html); "?welcome" in
// the address shows this page anyway. It is also a page you can send as a link. Its layout is the HTML and its words are in text/texts.json ('first-launch' and 'about');
// this file only makes it work. Buttons and links are found by data-action: "start" (the ready-made
// content: the start buttons, and the app's card, the picture of the slate and the banner, which are
// links to app.html), "customize" (settings), "restore" (a backup file). After any of them, the app
// opens on its card on this device; the welcome page stays reachable as a link.
import { Store, markReturning } from './store.js';
import { T } from './text.js';
import { fillIcons } from './icons.js';
import { setupVideos } from './video.js';
import { brandSrc } from './dom.js';

fillIcons();
setupVideos();
const status = document.querySelector('.welcome-status');
const store = await new Store().open().catch(() => null);   // a browser without storage still lets the visitor in

// a returning visitor goes straight on to the app ("?welcome" shows this page anyway). Usually
// js/returning.js has already sent them on, before this page was drawn; this is for a device
// without its quick mark yet (one from before 8.9.2), which gets it now.
const returning = store ? await store.getMeta('onboardingComplete', false).catch(() => false) : false;
if (returning) markReturning(true);
if (returning && !new URLSearchParams(location.search).has('welcome')) {
  location.replace(`app.html${location.hash}`);
  await new Promise(() => {});                                 // the page is leaving: stop here
}

/** Remember on this device that the welcome was seen, then go on. */
async function done(to) {
  try { await store?.setMeta('onboardingComplete', true); markReturning(true); } catch { /* not remembered: the welcome comes again */ }
  location.replace(to);
}

// a link to the slate waits too: the app opens only once the choice is remembered (else it would send the visitor back here)
for (const b of document.querySelectorAll('[data-action="start"]')) b.addEventListener('click', (e) => { e.preventDefault(); done('app.html'); });
for (const a of document.querySelectorAll('[data-action="customize"]')) {
  a.addEventListener('click', (e) => { e.preventDefault(); done(a.getAttribute('href') || 'settings.html#identity'); });
}
const file = document.querySelector('[data-action="restore-file"]');
for (const b of document.querySelectorAll('[data-action="restore"]')) b.addEventListener('click', () => file?.click());
file?.addEventListener('change', async () => {
  const f = file.files?.[0];
  file.value = '';
  if (!f || !store) return;
  if (status) status.textContent = T('first-launch.byakoap_pora_hochchhe');
  // the backup tools load only now: the welcome page itself stays light, and a returning visitor moves on sooner
  const [{ importBackup, cardIds }, { loadStock }, { cleanRestoredImage }, { errorText }] = await Promise.all([
    import('./backup.js'), import('./content.js'), import('./media.js'), import('./messages.js'),
  ]);
  try {
    await importBackup(f, store, cardIds(await loadStock()), { mode: 'replace', cleanImage: cleanRestoredImage });   // a rhyme's picture stays whole
    await done('app.html');
  } catch (err) {
    if (status) status.textContent = errorText(err);
  }
});

// the family's own name and picture, once they have set them
try {
  const b = await store?.getBranding();
  if (b?.title) document.getElementById('welcome-title').textContent = b.title;
  if (b?.imageBlob) document.getElementById('welcome-image').src = brandSrc(b);
} catch { /* the stock name and picture stay */ }
document.documentElement.dataset.ready = 'true';
