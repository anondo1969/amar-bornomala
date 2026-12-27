// The child page: loads stock content and personal changes, then runs the
// learning screen, the tests and the first-launch choice.
import { Store, markReturning } from './store.js';
import { readFamily, applyFamily, loadStock } from './content.js';
import { AudioManager } from './audio.js';
import { LearnView } from './learn.js';
import { QuizView } from './quiz.js';
import { isTypingTarget } from './dom.js';

// Links from earlier versions (index.html#cards) now live on the settings page.
const OLD_LINKS = { customize: 'identity', identity: 'identity', cards: 'cards', backup: 'backup', settings: 'identity' };
const TAB_KEYS = ['vowels', 'consonants', 'numbers1', 'numbers2', 'rhymes'];

const store = new Store();
const audio = new AudioManager();
let learn = null;
let quiz = null;

const tabOf = (card) => (card.kind === 'verse' ? 'rhymes' : card.kind === 'letter' ? (card.part === 'vowel' ? 'vowels' : 'consonants') : card.n <= 30 ? 'numbers1' : 'numbers2');

const app = {
  audio,
  stock: null,
  model: null,
  settings: null,
  branding: null,
  ui: null,
  version: 0,
  verseRun: 0,
  state: {
    tab: 'vowels',
    selected: { vowels: 'v01', consonants: 'c01', numbers1: 'n001', numbers2: 'n031', rhymes: null },   // rhymes: the first verse of the first rhyme
    visited: new Set(['vowels']),
    lastLetterPart: 'vowel',
    lastNumberPart: 1,
    wordAt: new Map(),          // letter id → which of its cards is showing (0 = the default)
  },

  list(tab = this.state.tab) {
    const m = this.model;
    if (tab === 'rhymes') {                          // the verses of one rhyme: the arrows stay inside it
      const at = m.cards.get(this.state.selected.rhymes);
      return (m.rhymes.find((r) => r.id === at?.rhymeId) || m.rhymes[0])?.verses || [];
    }
    if (tab === 'vowels') return m.letters.filter((c) => c.part === 'vowel');
    if (tab === 'consonants') return m.letters.filter((c) => c.part === 'consonant');
    if (tab === 'numbers1') return m.numbers.filter((c) => c.n <= 30);
    return m.numbers.filter((c) => c.n >= 31);
  },
  current() {
    const list = this.list();
    return list.find((c) => c.id === this.state.selected[this.state.tab]) || list[0];
  },
  /** The card shown for a letter: its default, unless the child moved on to another one. */
  currentWord(card) {
    const i = this.settings.mainOtherCards === false ? 0 : this.state.wordAt.get(card.id) || 0;
    return card.words[i] || card.words[0];
  },
  /** "আরেকটি শব্দ": the letter's next card, then back to the default. */
  nextWord() {
    const card = this.current();
    if (card?.kind !== 'letter' || card.words.length < 2 || this.settings.mainOtherCards === false) return;
    audio.unlock();
    this.state.wordAt.set(card.id, ((this.state.wordAt.get(card.id) || 0) + 1) % card.words.length);
    learn.render();
    this.play();
  },
  /** From the menu: show this card (its section follows) and say it. */
  selectCard(id) {
    const card = this.model.cards.get(id);
    if (!card) return;
    audio.unlock();
    const s = this.state;
    const tab = tabOf(card);
    s.tab = tab;
    s.selected[tab] = id;
    s.wordAt.delete(id);
    s.visited.add(tab);
    if (card.kind === 'letter') s.lastLetterPart = card.part;
    else if (card.kind === 'number') s.lastNumberPart = card.n <= 30 ? 1 : 2;
    learn.closeMenu();
    learn.render();
    this.play();
  },
  step(delta) {
    audio.unlock();
    const list = this.list();
    if (!list.length) return;
    const i = Math.max(0, list.indexOf(this.current()));
    const next = list[(i + delta + list.length) % list.length];
    this.state.selected[this.state.tab] = next.id;
    this.state.wordAt.delete(next.id);
    learn.render();
    this.play();
  },
  play() {
    const card = this.current();
    if (!card) return;
    audio.unlock();
    if (card.kind === 'number') { audio.playNumberCard(card); return; }
    if (card.kind === 'verse') {                       // a rhyme's verse: its lines light up while it is read
      const run = ++this.verseRun;
      audio.playVerse(card, { onStart: () => learn.speaking(true), onEnd: () => { if (run === this.verseRun) learn.speaking(false); } });
      return;
    }
    const word = this.currentWord(card);
    if (!word.word && !word.audio) { audio.playLetter(card); return; }       // a card without a word: just the letter
    audio.playLetterCard(card, word, { onWordStart: () => learn.speaking(true), onWordEnd: () => learn.speaking(false) });
  },
  playLetter() {
    const card = this.current();
    audio.unlock();
    if (card?.kind === 'letter') audio.playLetter(card); else if (card?.kind === 'verse') this.play(); else if (card) audio.playNumberCard(card);
  },
  /** Menu tiles for older children: say a কার, ফলা, রেফ, হসন্ত or punctuation mark. */
  playPart(key) {
    audio.unlock();
    audio.playPart(key);
  },
  /** Menu tiles for older children: spell a যুক্তবর্ণ from its letters. */
  playConjunct(text) {
    audio.unlock();
    audio.playSpelling({ word: text, ownSpelling: false, spelling: null }, this.model);
  },
  spell() {
    const card = this.current();
    if (card?.kind === 'letter' && this.currentWord(card).word) { audio.unlock(); audio.playSpelling(this.currentWord(card), this.model); }
  },
  /** The logo or the app name: back to the main screen, as it was, and say the app's name. */
  home() {
    audio.unlock();
    if (!document.getElementById('quiz-root').hidden) quiz.close();
    learn.closeMenu();
    audio.playName(this.branding.title);
  },
  /** A game's menu button: the game closes and the menu opens, at the games. */
  openMenu(section) {
    audio.unlock();
    if (!document.getElementById('quiz-root').hidden) quiz.close();
    learn.openMenu(section);
  },
  startTest(spec) {
    audio.unlock();
    quiz.open(spec);
  },
  onQuizClosed() {
    learn.render();
    learn.menuBtn.focus({ preventScroll: true });
  },
  addTally(type, stats) {
    store.addTally(type, stats).catch((err) => console.warn('tally not saved', err));
  },
};

async function refresh() {
  Object.assign(app, await readFamily(store, app.stock));   // the cards, settings, name, recordings, sentences
  app.version++;
  applyFamily(app, audio);
  document.title = app.branding.title;
}

function onKey(e) {
  const overlay = !document.getElementById('quiz-root').hidden || learn?.menuOpen;
  if (overlay || isTypingTarget(e.target) || e.altKey || e.ctrlKey || e.metaKey) return;
  const keys = { ArrowRight: () => app.step(1), ArrowLeft: () => app.step(-1), ArrowDown: () => app.nextWord(), ArrowUp: () => app.nextWord() };
  if (keys[e.key]) { e.preventDefault(); keys[e.key](); }
}

/** Optional decorations: the tablet's kantha frame is used once its files exist. */
async function detectArt() {
  // the same tablets as the frame in css/child.css: 700 px one way and 480 px the other, upright or sideways
  if (!matchMedia('(hover: none) and (pointer: coarse) and (min-width: 700px) and (min-height: 480px), (hover: none) and (pointer: coarse) and (min-height: 700px) and (min-width: 480px)').matches) return;
  const has = async (url) => {
    try { const r = await fetch(url); return r.ok && (r.headers.get('content-type') || '').startsWith('image/'); } catch { return false; }
  };
  const root = document.documentElement;
  const [frame, corner, field] = await Promise.all(['kantha-frame.svg', 'kalka-corner.svg', 'kantha-field.svg'].map((f) => has(`assets/img/frame/${f}`)));
  root.classList.toggle('has-frame-art', frame);
  root.classList.toggle('has-field-art', field);
  if (corner) {
    root.classList.add('has-corner-art');
    for (const pos of ['tl', 'tr', 'bl', 'br']) document.body.append(Object.assign(document.createElement('span'), { className: `corner corner-${pos}` }));
  }
}

function fatal(err) {
  console.error(err);
  const box = document.getElementById('fatal');
  box.hidden = false;
  box.querySelector('pre').textContent = String(err?.message || err);
}

async function boot() {
  const oldLink = location.hash.slice(1);
  if (oldLink && Object.hasOwn(OLD_LINKS, oldLink)) {
    location.replace(`settings.html#${OLD_LINKS[oldLink]}`);
    return;
  }
  try {
    await store.open();
    // a new device starts on the welcome page (index.html, the app's own address); afterwards, straight on the card
    if (!(await store.getMeta('onboardingComplete', false))) {
      markReturning(false);                     // (a mark left without its record, say after site data was cleared)
      location.replace('./');
      return;
    }
    markReturning(true);                        // the welcome page then sends this device on before it draws
    app.stock = await loadStock();
    await refresh();
    learn = new LearnView(document.getElementById('learn-root'), app);
    quiz = new QuizView(document.getElementById('quiz-root'), app);
    learn.render();
    document.addEventListener('keydown', onKey);
    document.addEventListener('visibilitychange', () => { if (document.hidden) audio.cancel(); });
    // Back from settings (page restored from the back/forward cache) or changed in another tab.
    const reload = () => refresh().then(() => learn.render());
    addEventListener('pageshow', (e) => { if (e.persisted) reload(); });
    if ('BroadcastChannel' in globalThis) new BroadcastChannel('amar-borno-mala').onmessage = reload;
    if ('serviceWorker' in navigator && globalThis.isSecureContext) {
      // With Trusted Types enforced (see the CSP), the worker URL has to come from a named policy.
      const url = globalThis.trustedTypes
        ? trustedTypes.createPolicy('amar-sw', { createScriptURL: (u) => { if (u !== 'sw.js') throw new Error('unexpected worker'); return u; } }).createScriptURL('sw.js')
        : 'sw.js';
      navigator.serviceWorker.register(url).catch((err) => console.warn('offline cache not available', err));
    }
    detectArt();
    // অ্যাপ মেনু on the settings and about pages (app.html#menu): the slate opens with its menu open, at the current
    // card's section. The address loses #menu first, so going back from the menu stays on the slate.
    if (location.hash === '#menu') {
      history.replaceState(history.state, '', location.pathname + location.search);
      learn.openMenu();
    }
    document.documentElement.dataset.ready = 'true';
  } catch (err) {
    fatal(err);
  }
}

boot();
