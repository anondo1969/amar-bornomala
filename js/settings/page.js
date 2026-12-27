// The grown-ups' settings page: one place for identity, cards, sizes,
// voices, test rules and backup. Sections are addressable: settings.html#cards,
// settings.html#cards/c25, #rhymes, #rhymes/r01-03, #rhymes/new, #rhymes/u01, #rhymes/order, #voices, #games, #backup, #slate (older links #tests and #display still work).
import { h, mount } from '../dom.js';
import { icon, fillIcons } from '../icons.js';
import { setupVideos } from '../video.js';
import { Store } from '../store.js';
import { loadStock, readFamily, applyFamily } from '../content.js';
import { AudioManager } from '../audio.js';
import { makeToast, SECTIONS } from './ui.js';
import { renderIdentity } from './identity.js';
import { renderCards } from './cards.js';
import { renderRhymes } from './rhymes.js';
import { renderSlate } from './slate.js';
import { renderVoices } from './voices.js';
import { renderGames } from './games.js';
import { renderBackup } from './backup.js';

import { T } from '../text.js';
// the sections (their addresses, names and icons: ui.js), each with what draws it
const RENDER = { identity: renderIdentity, cards: renderCards, rhymes: renderRhymes, voices: renderVoices, games: renderGames, backup: renderBackup, slate: renderSlate };
const VIEWS = SECTIONS.map((s) => ({ ...s, render: RENDER[s.key] }));

const main = document.getElementById('gu-main');
const nav = document.getElementById('gu-nav');
const channel = 'BroadcastChannel' in globalThis ? new BroadcastChannel('amar-borno-mala') : null;

const ctx = {
  store: new Store(),
  audio: new AudioManager(),
  stock: null, model: null, settings: null, branding: null, clips: {},
  toast: makeToast(document.getElementById('toast')),
  dialog: document.getElementById('dialog'),
  async refresh(quiet = false) {
    Object.assign(this, await readFamily(this.store, this.stock));
    applyFamily(this, this.audio);
    channel?.postMessage('changed');
    if (!quiet) this.rerender();
  },
  rerender() { route(false); },
};

function parseHash() {
  const [asked, arg] = decodeURIComponent(location.hash.slice(1)).split('/');
  const view = { display: 'slate', tests: 'games' }[asked] || asked;   // older links: #display (once "মাপ") and #tests
  return { view: VIEWS.some((v) => v.key === view) ? view : 'identity', arg: arg || null };
}

function route(scroll = true) {
  const { view, arg } = parseHash();
  for (const a of nav.querySelectorAll('a')) {
    const on = a.dataset.view === view;
    a.classList.toggle('active', on);
    if (on) a.setAttribute('aria-current', 'page'); else a.removeAttribute('aria-current');
  }
  const openDetails = [...main.querySelectorAll('details[open]')].length;
  const y = scrollY;
  mount(main, VIEWS.find((v) => v.key === view).render(ctx, arg));
  document.title = T('settings.setings', { label: VIEWS.find((v) => v.key === view).label, title: ctx.branding.title });
  if (scroll) { scrollTo(0, 0); main.focus({ preventScroll: true }); } else if (openDetails || y) scrollTo(0, y);
}

async function boot() {
  mount(nav, VIEWS.map((v) => h('a', { href: `#${v.key}`, dataset: { view: v.key } }, icon(v.icon, { size: 20 }), h('span', {}, v.label))));
  try {
    await ctx.store.open();
    ctx.stock = await loadStock();
    await ctx.refresh(true);
    route();
    addEventListener('hashchange', () => route(true));
    document.addEventListener('pointerdown', () => ctx.audio.unlock(), { once: true, capture: true });
    document.documentElement.dataset.ready = 'true';
  } catch (err) {
    console.error(err);
    mount(main, h('section', { class: 'panel' }, h('h2', {}, T('settings.setings_khola_gel_na')), h('p', {}, T('settings.patati_https_ba_localhost')), h('pre', {}, String(err?.message || err))));
  }
}

boot();

fillIcons();      // the video's play icon
setupVideos();
