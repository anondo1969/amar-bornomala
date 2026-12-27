// The child's screen: a small top bar (logo and name, settings), ONE card
// (letter on top, the picture as wide as the card, the word below) and a
// menu button. Everything else (every letter and number, the games, the
// settings and the about page) lives in a full-screen menu that slides in
// from the left, so a small child can't wander off by accident. Arrows and
// swipes move between cards; tapping the card says it.
//
// The DOM is built once and updated in place, so nothing flickers.

import { h, mount, flash, brandSrc, holdButton } from './dom.js';
import { icon } from './icons.js';
import { highlightBlocks, markBlocks, spellingParts, spellingTextOf, splitWrittenBlocks } from './bn.js';
import { SIGN_CLIPS, CONJUNCTS, partDef, pieceOf, signGlyph } from './spelling.js';
import { toBanglaDigits } from './numbers.js';
import { pictureNode, glyphNode } from './picture.js';

import { T } from './text.js';
export const TABS = [
  { key: 'vowels', label: T('card-and-menu.sboroborn'), glyph: T('card-and-menu.o') },
  { key: 'consonants', label: T('card-and-menu.byonjonoborn'), glyph: T('card-and-menu.k') },
  { key: 'numbers1', label: T('card-and-menu.songkhya_1_30'), glyph: T('card-and-menu.1') },
  { key: 'numbers2', label: T('card-and-menu.songkhya_31_100'), glyph: T('card-and-menu.50') },
];
// For older children: a tap plays the sound and the menu stays open.
const ADVANCED = [
  { key: 'kar', label: T('card-and-menu.kar'), sign: 'aa' },
  { key: 'phola', label: T('card-and-menu.phola'), sign: 'ja-phola' },
  { key: 'jukto', label: T('card-and-menu.juktoborn'), glyph: T('card-and-menu.kt') },
  { key: 'punct', label: T('card-and-menu.biramochihn'), glyph: '।' },
];
// ছড়া: the rhymes, one card per verse (shown only when data/rhymes.json has any)
const RHYMES = { key: 'rhymes', label: T('card-and-menu.chhora'), iconName: 'book' };
const SECTIONS = [...TABS, RHYMES, { key: 'games', label: T('card-and-menu.khela'), iconName: 'gamepad' }, ...ADVANCED];



const GAMES = [
  { title: T('card-and-menu.borner_khela'), items: [
    { type: 'letter', category: 'vowel', iconName: 'ear', label: T('card-and-menu.shune_sboroborn_khuji'), sub: T('card-and-menu.shune_thik_bornoti_chhoya') },
    { type: 'letter', category: 'consonant', iconName: 'ear', label: T('card-and-menu.shune_byonjonoborn_khuji'), sub: T('card-and-menu.shune_thik_bornoti_chhoya') },
    { type: 'spelling', category: 'vowel', iconName: 'pictureWord', label: T('card-and-menu.chhobi_shobd_milai_sboroborn'), sub: T('card-and-menu.chhobi_dekhe_shobd_bechhe') },
    { type: 'spelling', category: 'consonant', iconName: 'pictureWord', label: T('card-and-menu.chhobi_shobd_milai_byonjonoborn'), sub: T('card-and-menu.chhobi_dekhe_shobd_bechhe') },
  ] },
  { title: T('card-and-menu.songkhyar_khela'), items: [
    { type: 'number', category: 'number', iconName: 'ear', label: T('card-and-menu.shune_songkhya_khuji'), sub: T('card-and-menu.shune_doshti_stor_1_theke_100') },
    { type: 'count', category: 'count', iconName: 'count', label: T('card-and-menu.chhobite_gune_songkhya_melai'), sub: T('card-and-menu.doshti_stor_1_theke_100') },
    { type: 'mixed', category: 'mixed', glyphs: [T('card-and-menu.o'), T('card-and-menu.1')], label: T('card-and-menu.born_songkhya_milai'), sub: T('card-and-menu.born_ar_songkhya_ekosongge') },
  ] },
];

const SETTLE_MS = 260;     // right after the card changes, a second tap was meant for the old card

// the menu button's wooden blocks: a letter, a book (the rhymes), a number, and the games
const blocksIcon = () => h('span', { class: 'blocks', 'aria-hidden': 'true' }, h('i', {}, T('card-and-menu.o')),
  h('i', { class: 'block-rhymes' }, icon('book', { size: 18 })), h('i', {}, T('card-and-menu.1')),
  h('i', { class: 'block-games' }, icon('gamepad', { size: 18 })));

/** An example word under a sign, small, with the block that shows the sign tinted. Read, not played. */
const example = (word, piece) => h('span', { class: 'part-example', lang: 'bn', 'aria-hidden': 'true' },
  markBlocks(word, piece).map((blk) => (blk.hit ? h('b', {}, blk.text) : blk.text)));

/** A verse's text as its card shows it: the rhyme's title and author (on the first verse), and the lines. */
const verseHead = (v) => (v.first ? [h('span', { class: 'verse-title', lang: 'bn' }, v.title),
  v.author ? h('span', { class: 'verse-author', lang: 'bn' }, v.author) : null] : null);
const verseLines = (v) => v.lines.map((line) => h('span', { class: 'verse-line' }, line));

export class LearnView {
  constructor(root, app) {
    // the safety net also runs when the screen changes (turning, resizing, coming back)
    addEventListener('resize', () => this.checkVisible());
    addEventListener('pageshow', () => this.checkVisible());
    document.addEventListener('visibilitychange', () => { if (!document.hidden) this.checkVisible(); });
    this.root = root;
    this.app = app;
    this.section = null;
    this.ratios = new Map();             // a verse's picture: width / height, once known
    this.changedAt = -Infinity;          // no card change yet: the first tap always counts
    this.build();
    this.bind();
  }

  // ---- building ---------------------------------------------------------------

  brandButton(extra) {
    const img = h('img', { alt: '', draggable: 'false' });
    const title = h('span', { class: 'brand-title' });
    const btn = h('button', { type: 'button', class: ['brand', extra], 'aria-label': T('card-and-menu.shurur_pata_oyaper_nam') },
      h('span', { class: 'brand-frame' }, img), title);
    return { btn, img, title };
  }

  settingsLink(cls, label) {
    return h('a', { class: ['settings-btn', cls], href: 'settings.html', 'aria-label': T('card-and-menu.boroder_setings') },
      icon('gear', { size: 26 }), label ? h('span', { class: 'settings-label' }, label) : null,
      h('span', { class: 'hold-ring', 'aria-hidden': 'true' }));
  }

  build() {
    this.brand = this.brandButton();
    this.settingsBtn = this.settingsLink('top-settings');
    this.holdHint = h('span', { class: 'hold-hint', role: 'status' });
    const top = h('header', { class: 'topbar' }, this.brand.btn, h('span', { class: 'settings-wrap' }, this.settingsBtn, this.holdHint));

    this.count = h('span', { class: 'card-count', 'aria-hidden': 'true' });
    this.glyph = h('span', { class: 'card-glyph' });
    this.latin = h('span', { class: 'card-latin', 'aria-hidden': 'true' });
    this.letterBtn = h('button', { type: 'button', class: 'card-letter-btn' }, this.glyph, this.latin);
    this.moreDots = h('span', { class: 'more-dots', 'aria-hidden': 'true' });
    this.moreBtn = h('button', { type: 'button', class: 'card-more', 'aria-label': T('card-and-menu.ei_borner_arekoti_shobd') }, icon('swap', { size: 18 }), this.moreDots);
    this.letterRow = h('div', { class: 'card-letter' }, this.count, this.letterBtn, this.moreBtn);

    this.pictureSlot = h('div', { class: 'card-picture-slot' });
    this.prevBtn = h('button', { type: 'button', class: 'edge edge-prev', 'aria-label': T('card-and-menu.ager_kard') }, h('span', { class: 'edge-dot' }, icon('chevronLeft', { size: 34 })));
    this.nextBtn = h('button', { type: 'button', class: 'edge edge-next', 'aria-label': T('card-and-menu.porer_kard') }, h('span', { class: 'edge-dot' }, icon('chevronRight', { size: 34 })));
    this.picture = h('div', { class: 'card-picture' }, this.pictureSlot, this.prevBtn, this.nextBtn);

    this.spellBtn = h('button', { type: 'button', class: 'round-btn spell-btn', 'aria-label': T('card-and-menu.banan_shuni') }, h('span', { class: 'spell-glyph', 'aria-hidden': 'true' }, T('card-and-menu.banan')));
    this.word = h('button', { type: 'button', class: 'card-word-text', lang: 'bn' });
    this.sayBtn = h('button', { type: 'button', class: 'round-btn say-btn', 'aria-label': T('card-and-menu.abar_shuni') }, icon('speaker', { size: 30 }));
    this.wordRow = h('div', { class: 'card-word' }, this.spellBtn, this.word, this.sayBtn);

    // a rhyme's verse (ছড়া): its number, the rhyme's title and author on the first verse, the lines (a tap reads them)
    this.verseCount = h('span', { class: 'verse-count', 'aria-hidden': 'true' });
    this.verseHead = h('span', { class: 'verse-head' });
    this.verseLines = h('span', { class: 'verse-lines' });
    this.verseText = h('button', { type: 'button', class: 'verse-text', lang: 'bn' }, this.verseLines);
    this.verseSay = h('button', { type: 'button', class: 'round-btn verse-say', 'aria-label': T('card-and-menu.abar_shuni') }, icon('speaker', { size: 26 }));
    this.verseRow = h('div', { class: 'card-verse' }, this.verseCount, this.verseHead, this.verseSay, this.verseText);

    this.menuBtn = h('button', { type: 'button', class: 'menu-trigger', 'aria-haspopup': 'dialog' },
      blocksIcon(), h('span', { class: 'menu-trigger-text' }, T('card-and-menu.sob_born_songkhya_o_khela')), icon('chevronRight', { size: 26 }),
      h('span', { class: 'hold-ring', 'aria-hidden': 'true' }));
    this.menuBtnHint = h('span', { class: 'hold-hint trigger-hint', role: 'status' });   // with the menu lock on: "hold the button"

    this.column = h('div', { class: 'column' }, top, h('div', { class: 'card-bg', 'aria-hidden': 'true' }),
      this.letterRow, this.verseRow, this.picture, this.wordRow, this.menuBtn, this.menuBtnHint);
    this.screen = h('div', { class: 'screen' }, this.column);
    this.menu = this.buildMenu();
    mount(this.root, this.screen, this.menu);
    // sideways, a verse's text is sized to its part of the card (fitVerse): again whenever that part changes
    // size (the phone turned, a picture of another shape) and once the Bangla font has loaded
    if ('ResizeObserver' in globalThis) new ResizeObserver(() => this.queueVerseFit()).observe(this.verseRow);
    const refit = () => { this.fitKey = null; this.queueVerseFit(); };
    document.fonts?.ready.then(refit);
    document.fonts?.addEventListener?.('loadingdone', refit);
  }

  buildMenu() {
    this.backThumb = h('span', { class: 'back-thumb', 'aria-hidden': 'true' });
    this.backBtn = h('button', { type: 'button', class: 'back-to-card', autofocus: true },
      icon('arrowLeft', { size: 28 }), this.backThumb, h('span', { class: 'back-text' }, T('card-and-menu.karde_phiri')));
    this.menuBrand = this.brandButton('brand-small');
    const sections = SECTIONS.filter((s) => s.key !== 'rhymes' || this.app.model.rhymes?.length);
    this.menuTabs = h('div', { class: 'menu-tabs', role: 'tablist', 'aria-label': T('card-and-menu.ki_dekhobe') }, sections.map((s) => {
      const b = h('button', { type: 'button', role: 'tab', class: 'menu-tab', dataset: { section: s.key } },
        s.iconName ? icon(s.iconName, { size: 24 }) : h('span', { class: 'tab-glyph' }, s.sign ? signGlyph(s.sign) : s.glyph), h('span', { class: 'tab-label' }, s.label));
      b.addEventListener('click', () => this.showSection(s.key));
      return b;
    }));
    // narrow screens show one level at a time: all sections as big buttons, or one section with "সব ভাগ" to go back
    this.sectionTitle = h('h2', { class: 'section-title' });
    this.sectionsBtn = h('button', { type: 'button', class: 'sections-btn', 'aria-label': T('card-and-menu.sob_bhag_dekhi') }, icon('cards', { size: 24 }), h('span', {}, T('card-and-menu.sob_bhag')));
    this.sectionsBtn.addEventListener('click', () => { this.menu.dataset.view = 'home'; this.menuTabs.scrollTop = 0; this.menuTabs.querySelector('.active')?.focus(); });
    this.sectionBar = h('div', { class: 'section-bar' }, this.sectionsBtn, this.sectionTitle);
    this.menuBody = h('div', { class: 'menu-body', role: 'tabpanel' });
    this.menuSettings = this.settingsLink('menu-foot-btn', T('card-and-menu.boroder_setings'));
    this.menuHint = h('span', { class: 'hold-hint', role: 'status' });
    const about = h('a', { class: 'menu-foot-btn', href: 'about.html' }, icon('info', { size: 24 }), h('span', {}, T('card-and-menu.oyap_somporke')));
    this.menuInner = h('div', { class: 'menu-inner' },
      h('header', { class: 'menu-top' }, this.backBtn, this.menuBrand.btn),
      this.menuTabs, this.sectionBar, this.menuBody,
      h('footer', { class: 'menu-foot' }, h('span', { class: 'settings-wrap' }, this.menuSettings, this.menuHint), about));
    return h('dialog', { class: 'menu', 'aria-label': T('card-and-menu.sob_born_songkhya_ar') }, this.menuInner);
  }

  // ---- events -------------------------------------------------------------------

  settled() { return performance.now() - this.changedAt > SETTLE_MS; }

  bind() {
    const a = this.app;
    this.brand.btn.addEventListener('click', () => a.home());
    this.menuBrand.btn.addEventListener('click', () => a.home());
    this.backBtn.addEventListener('click', () => this.closeMenu());
    this.letterBtn.addEventListener('click', () => { if (this.settled()) a.playLetter(); });
    this.word.addEventListener('click', () => { if (this.settled()) a.play(); });
    this.sayBtn.addEventListener('click', () => a.play());
    this.spellBtn.addEventListener('click', () => a.spell());
    this.moreBtn.addEventListener('click', () => { if (this.settled()) a.nextWord(); });
    this.verseText.addEventListener('click', () => { if (this.settled()) a.play(); });
    this.verseSay.addEventListener('click', () => a.play());

    // the picture: a tap says the card, a sideways swipe (anywhere, even over an arrow) moves on
    let down = null;
    let swiped = false;
    this.picture.addEventListener('pointerdown', (e) => {
      if (e.isPrimary) down = { x: e.clientX, y: e.clientY };
    });
    this.picture.addEventListener('pointerup', (e) => {
      if (!down) return;
      const dx = e.clientX - down.x, dy = e.clientY - down.y;
      down = null;
      if (Math.abs(dx) >= Math.max(48, this.picture.clientWidth * 0.12) && Math.abs(dx) > 1.5 * Math.abs(dy)) {
        swiped = true;                                   // the click that follows is not an arrow tap
        setTimeout(() => { swiped = false; }, 0);
        a.step(dx < 0 ? 1 : -1);
      } else if (!e.target.closest('.edge') && Math.hypot(dx, dy) < 24 && this.settled()) {
        a.play();
      }
    });
    this.picture.addEventListener('pointercancel', () => { down = null; });
    this.prevBtn.addEventListener('click', () => { if (!swiped && this.settled()) a.step(-1); });
    this.nextBtn.addEventListener('click', () => { if (!swiped && this.settled()) a.step(1); });

    // the menu: Escape, the back button/gesture, "কার্ডে ফিরি" or a swipe to the left close it
    this.menu.addEventListener('close', () => {
      if (history.state?.abmMenu) history.back();
      this.menuBtn.focus({ preventScroll: true });
    });
    addEventListener('popstate', () => { if (this.menu.open) this.menu.close(); });
    let from = null;
    this.menuInner.addEventListener('pointerdown', (e) => { from = e.isPrimary ? { x: e.clientX, y: e.clientY } : null; });
    this.menuInner.addEventListener('pointerup', (e) => {
      if (!from) return;
      const dx = e.clientX - from.x, dy = e.clientY - from.y;
      from = null;
      if (dx < -90 && Math.abs(dx) > 2 * Math.abs(dy)) this.closeMenu();
    });

    this.bindSettings(this.settingsBtn, this.holdHint);
    this.bindSettings(this.menuSettings, this.menuHint);
    holdButton(this.menuBtn, this.menuBtnHint, {
      locked: () => !!this.app.settings.menuLock, message: () => T('card-and-menu.menute_jete_chepe_rakhun'), act: () => this.openMenu(), actOnClick: true,
    });
    // a key held down to open the menu keeps repeating once the menu is open: the repeats must not press its buttons
    this.menu.addEventListener('keydown', (e) => { if (e.repeat && (e.key === 'Enter' || e.key === ' ')) e.preventDefault(); }, true);
  }

  /** Settings open at once, or, with the settings lock on, only after a long press (holdButton, dom.js). */
  bindSettings(btn, hint) {
    holdButton(btn, hint, { locked: () => !!this.app.settings.settingsLock, message: () => T('card-and-menu.borora_batonoti_chepe_dhore'), act: () => { location.href = btn.href; } });
  }

  // ---- the menu -------------------------------------------------------------------

  openMenu(section) {
    if (this.menu.open) return;
    this.app.audio.cancel();
    this.renderMenuHead();
    const s = this.app.settings;
    this.menu.classList.toggle('big-keys', (s.displayMode === 'custom' ? s.displayScale : 100) >= 130);   // big tiles: numbers in rows of five
    this.showSection(section || this.app.state.tab);
    this.menu.showModal();
    history.pushState({ abmMenu: true }, '');
    this.menuBody.querySelector('.key.current')?.scrollIntoView({ block: 'center' });
  }

  closeMenu() {
    if (this.menu.open) this.menu.close();
  }

  get menuOpen() { return this.menu.open; }

  renderMenuHead() {
    const card = this.app.current();
    const pic = card.kind === 'letter' ? card.words[0].picture : card.kind === 'verse' ? card.tile : card.picture;
    mount(this.backThumb, pictureNode(pic, { size: 'thumb' }),
      h('span', { class: 'back-glyph' }, card.kind === 'letter' ? glyphNode(card.letter) : card.numeral));
    this.paintBrand(this.menuBrand);
  }

  /**
   * A safety net, so a child never sees an empty screen: after every draw, resize and return
   * to the page, check that the card is really on screen. A page pushed out of place is put
   * back; if the card is still not visible, use the standard letter and word sizes.
   */
  checkVisible() {
    requestAnimationFrame(() => {
      const page = document.scrollingElement;
      if (page && (page.scrollTop || page.scrollLeft)) page.scrollTo(0, 0);
      const col = this.root.querySelector('.column');
      if (!col || document.hidden) return;
      const r = col.getBoundingClientRect();
      const onScreen = r.width > 120 && r.height > 200 && r.top < innerHeight - 80 && r.bottom > 80 && r.left < innerWidth - 60 && r.right > 60;
      if (!onScreen && !document.documentElement.classList.contains('safe-sizes')) {
        console.warn('the card was not on screen; using the standard sizes', { width: r.width, height: r.height, top: r.top, left: r.left });
        document.documentElement.classList.add('safe-sizes');
      }
    });
  }

  showSection(key) {
    this.section = key;
    this.menu.dataset.view = 'section';
    const s = SECTIONS.find((x) => x.key === key);
    if (s) mount(this.sectionTitle, s.iconName ? icon(s.iconName, { size: 22 }) : h('span', { class: 'tab-glyph' }, s.sign ? signGlyph(s.sign) : s.glyph), h('span', {}, s.label));
    for (const t of this.menuTabs.children) {
      const on = t.dataset.section === key;
      t.classList.toggle('active', on);
      t.setAttribute('aria-selected', String(on));
    }
    const a = this.app;
    if (key === 'games') { mount(this.menuBody, this.gamesView()); return; }
    if (key === 'rhymes') { mount(this.menuBody, this.rhymesView()); return; }
    if (key === 'jukto') { mount(this.menuBody, this.conjunctsView()); return; }
    if (ADVANCED.some((s) => s.key === key)) { mount(this.menuBody, this.partsView(key)); return; }
    const current = a.current();
    const tile = (c) => {
      const b = h('button', {
        type: 'button', class: ['key', c.kind === 'letter' ? `row-${c.row}` : 'key-num', c.id === current?.id && 'current'],
        dataset: { id: c.id }, 'aria-label': c.kind === 'letter' ? c.name : c.word,
      }, c.kind === 'letter' ? glyphNode(c.letter) : c.numeral);
      b.addEventListener('click', () => a.selectCard(c.id));
      return b;
    };
    const list = a.list(key);
    if (key === 'numbers2') {
      const groups = [];
      for (let from = 31; from <= 100; from += 10) {
        const part = list.filter((c) => c.n >= from && c.n <= Math.min(from + 9, 100));
        groups.push(h('section', { class: 'num-group' },
          h('h2', {}, `${toBanglaDigits(from)}–${toBanglaDigits(Math.min(from + 9, 100))}`),
          h('div', { class: 'menu-grid grid-numbers' }, part.map(tile))));
      }
      mount(this.menuBody, groups);
      return;
    }
    mount(this.menuBody, h('div', { class: ['menu-grid', `grid-${key}`] }, list.map(tile)));
  }

  /** কার, ফলা (with রেফ and হসন্ত) or বিরামচিহ্ন: each tile says its name. */
  partsView(key) {
    const groups = key === 'phola' ? [['phola', T('card-and-menu.phola')], ['reph', T('card-and-menu.reph')], ['hasanta', T('card-and-menu.hosont')]] : [[key, null]];
    const tile = (d) => {
      const b = h('button', { type: 'button', class: ['key', 'key-part', `part-${d.group}`], dataset: { part: d.key }, 'aria-label': d.example ? T('card-and-menu.jemon', { label: d.label, example: d.example }) : d.label },
        h('span', { class: 'part-glyph', lang: 'bn' }, signGlyph(d.key) || d.sign), h('span', { class: 'part-label' }, d.label),
        d.example ? example(d.example, pieceOf(d)) : null);
      b.addEventListener('click', () => { flash(b, 'pop'); this.app.playPart(d.key); });
      return b;
    };
    return groups.map(([group, title]) => {
      const parts = Object.values(SIGN_CLIPS).filter((d) => d.group === group);
      return parts.length ? h('section', { class: 'num-group' }, title && groups.length > 1 ? h('h2', {}, title) : null,
        h('div', { class: 'menu-grid grid-parts' }, parts.map(tile))) : null;
    });
  }

  /** যুক্তবর্ণ: each tile spells itself ("ক, দন্ত্য ত, যুক্ত"). */
  conjunctsView() {
    const a = this.app;
    const nameOf = (v) => a.model.letterByChar.get(v)?.name || v;
    return h('div', { class: 'menu-grid grid-conjuncts' }, CONJUNCTS.map(({ text: cj, example: word }) => {
      const said = spellingTextOf(spellingParts(cj, { connectors: a.settings.spellConnectors !== false }), nameOf, (k) => partDef(k)?.speak || partDef(k)?.label || k);   // as said aloud
      const b = h('button', { type: 'button', class: ['key', 'key-conjunct'], dataset: { conjunct: cj }, lang: 'bn', 'aria-label': T('card-and-menu.jemon_2', { cj, said, word }), title: `${said} · ${word}` },
        h('span', { class: 'conj-glyph' }, cj), example(word, cj));
      b.addEventListener('click', () => { flash(b, 'pop'); a.playConjunct(cj); });
      return b;
    }));
  }

  /**
   * ছড়া. With one rhyme: its verses. With several: the rhyme on the slate (or the one last opened)
   * with its verses first, then every rhyme as a cover (its first picture, title and author) that
   * opens it at its first verse. Tiles use the small copies of the pictures, so many rhymes stay light.
   */
  rhymesView() {
    const a = this.app;
    const rhymes = a.model.rhymes;
    const current = a.current();
    const last = a.model.cards.get(a.state.selected.rhymes);
    const open = rhymes.length === 1 ? rhymes[0] : rhymes.find((r) => r.id === last?.rhymeId);
    const verses = (r) => h('section', { class: 'num-group rhyme-group' },
      h('h2', { class: 'rhyme-name' }, h('span', { lang: 'bn' }, r.title), r.author ? h('small', { lang: 'bn' }, r.author) : null),
      h('div', { class: 'menu-grid grid-verses' }, r.verses.map((v) => {
        const b = h('button', { type: 'button', class: ['key', 'key-verse', v.id === current?.id && 'current'], dataset: { id: v.id }, 'aria-label': v.lines.join(' ') },
          h('span', { class: 'verse-thumb' }, pictureNode(v.tile, { size: 'thumb' })), h('span', { class: 'verse-num' }, v.numeral));
        b.addEventListener('click', () => a.selectCard(v.id));
        return b;
      })));
    if (rhymes.length === 1) return verses(rhymes[0]);
    const covers = h('section', { class: 'num-group rhyme-covers' },
      h('h2', {}, T('card-and-menu.sob_chhora')),
      h('div', { class: 'menu-grid grid-rhymes' }, rhymes.map((r) => {
        const b = h('button', { type: 'button', class: ['key', 'key-rhyme', r === open && 'open'], dataset: { rhyme: r.id }, 'aria-label': [r.title, r.author].filter(Boolean).join(', ') },
          h('span', { class: 'verse-thumb' }, pictureNode(r.verses[0].tile, { size: 'thumb' })),
          h('span', { class: 'rhyme-cover-text', lang: 'bn' }, h('strong', {}, r.title), r.author ? h('small', {}, r.author) : null));
        b.addEventListener('click', () => a.selectCard(r.verses[0].id));
        return b;
      })));
    return open ? [verses(open), covers] : covers;
  }

  gamesView() {
    return h('div', { class: 'games' }, GAMES.map((group) => h('section', { class: 'game-group' },
      h('h2', {}, group.title),
      h('div', { class: 'game-list' }, group.items.map((spec) => {
        const b = h('button', { type: 'button', class: 'game-btn', dataset: { game: `${spec.type}-${spec.category}` } },
          h('span', { class: 'game-icon' }, spec.iconName ? icon(spec.iconName, { size: 30 }) : spec.glyphs.map((g) => h('b', {}, g))),
          h('span', { class: 'game-text' }, h('strong', {}, spec.label), h('small', {}, spec.sub)));
        b.addEventListener('click', () => { this.closeMenu(); this.app.startTest(spec); });
        return b;
      })))));
  }

  // ---- updates --------------------------------------------------------------------

  paintBrand(target) {
    const b = this.app.branding;
    const src = brandSrc(b);
    if (target.img.getAttribute('src') !== src) target.img.src = src;
    target.title.textContent = b.title;
  }

  /** Bring the screen in line with the app state. */
  render() {
    this.checkVisible();                          // after this draw: is the card really on screen?
    const a = this.app;
    const card = a.current();
    if (!card) return;
    this.paintBrand(this.brand);
    const word = card.kind === 'letter' ? a.currentWord(card) : null;    // the default card, or another one the child chose
    const fresh = card.id !== this.shownId || a.version !== this.shownVersion || word?.id !== this.shownWordId;
    const text = word ? word.word : card.word;

    if (card.kind === 'letter') mount(this.glyph, glyphNode(card.letter));
    else mount(this.glyph, card.numeral);
    this.letterBtn.style.setProperty('--chars', String(card.kind === 'letter' ? 1 : [...card.numeral].length));
    this.latin.textContent = card.kind === 'number' && a.settings.englishDigits ? String(card.n) : '';
    this.letterBtn.setAttribute('aria-label', card.kind === 'letter' ? T('card-and-menu.bornoti_shuni', { name: card.name }) : T('card-and-menu.songkhyati_shuni', { numeral: card.numeral }));
    this.screen.dataset.kind = card.kind;
    this.screen.dataset.row = card.kind === 'letter' ? String(card.row) : card.kind === 'verse' ? 'verse' : 'num';
    const list = a.list();
    const zero = list[0]?.kind === 'number' && list[0].n === 0 ? 1 : 0;   // ০ comes before ১: ১ still shows ১ / ৩০, and ০ shows ০ / ৩০
    this.count.textContent = `${toBanglaDigits(list.indexOf(card) + 1 - zero)} / ${toBanglaDigits(list.length - zero)}`;

    if (fresh) {
      mount(this.pictureSlot, pictureNode(word ? word.picture : card.picture, { alt: text || '' }));
      if (this.shownId && (card.id !== this.shownId || word?.id !== this.shownWordId)) { flash(this.picture, 'card-in'); this.changedAt = performance.now(); }
    }
    if (card.kind === 'verse') this.renderVerse(card, list, fresh);
    if (word) mount(this.word, highlightBlocks(text || '', card.letter).map((b) => h('span', { class: b.hit ? 'hit' : null }, b.text)));
    else mount(this.word, text);
    this.word.style.setProperty('--wchars', String(Math.max(3, splitWrittenBlocks(text || '').length)));
    this.word.hidden = !text;
    this.word.setAttribute('aria-label', text ? T('card-and-menu.shuni', { text }) : '');
    this.spellBtn.hidden = !(word && text);
    for (const btn of [this.settingsBtn, this.menuSettings]) btn.classList.toggle('locked', !!a.settings.settingsLock);
    this.menuBtn.classList.toggle('locked', !!a.settings.menuLock);
    const others = card.kind === 'letter' && a.settings.mainOtherCards !== false && card.words.length > 1;
    this.moreBtn.hidden = !others;
    if (others) mount(this.moreDots, card.words.map((w) => h('i', { class: w === word ? 'on' : null })));
    this.shownId = card.id;
    this.shownWordId = word?.id;
    this.shownVersion = a.version;
    if (this.menu.open) this.renderMenuHead();
  }

  /** A rhyme's verse: its number in the rhyme, the title and author on the first verse, the lines. */
  renderVerse(card, list, fresh) {
    this.verseCount.textContent = `${toBanglaDigits(list.indexOf(card) + 1)} / ${toBanglaDigits(list.length)}`;
    this.verseRow.classList.toggle('first', card.first);
    mount(this.verseHead, verseHead(card));
    mount(this.verseLines, verseLines(card));
    this.verseText.setAttribute('aria-label', T('card-and-menu.shuni', { text: card.lines.join(' ') }));
    if (!fresh) { this.fitVerse(); return; }
    this.verseText.classList.remove('speaking');
    // the picture is shown whole, so the card takes its shape: known from the data, or measured once it has loaded
    const set = (r) => {
      if (!(r > 0 && r < 10)) return;
      this.ratios.set(card.id, r);
      this.screen.style.setProperty('--ar', r.toFixed(4));
    };
    set(card.picture.ratio || this.ratios.get(card.id) || 0.8);
    const img = this.pictureSlot.querySelector('img');
    const measure = () => { if (img.naturalWidth && img.naturalHeight && this.app.current()?.id === card.id) set(img.naturalWidth / img.naturalHeight); };
    if (img) { if (img.complete) measure(); else img.addEventListener('load', measure, { once: true }); }
    this.fitVerse();
  }

  queueVerseFit() {
    cancelAnimationFrame(this.fitFrame);
    this.fitFrame = requestAnimationFrame(() => this.fitVerse());
  }

  /**
   * Sideways, the text's part of a verse card has a fixed size (child.css), and the text is as big as the
   * rhyme's longest verse allows in it, the same on every verse of the rhyme. How many lines a verse
   * takes depends on where its lines wrap, so the size is tried here on hidden copies of the rhyme's
   * verses, in the same place and with the same styles. The result is --vfit; child.css keeps the text
   * at most 34 px and applies the grown-ups' size (Settings → স্লেট → ছড়ার লেখার মাপ), never past what fits.
   */
  fitVerse() {
    const card = this.app.current();
    if (card?.kind !== 'verse' || document.documentElement.dataset.orientation !== 'landscape') return;
    const verses = this.app.list().filter((v) => v.kind === 'verse' && v.rhymeId === card.rhymeId);
    // the text's part is narrowest beside the rhyme's widest picture: its size there holds for every verse
    const shown = this.screen.style.getPropertyValue('--ar');
    const widest = Math.max(...verses.map((v) => this.ratios.get(v.id) || v.picture?.ratio || .8)).toFixed(4);
    if (widest !== shown) this.screen.style.setProperty('--ar', widest);
    const width = this.verseRow.offsetWidth, height = this.verseRow.offsetHeight;
    if (widest !== shown) this.screen.style.setProperty('--ar', shown);
    const key = [card.rhymeId, width, height, this.screen.clientHeight].join();
    if (!width || !height || key === this.fitKey) return;
    this.fitKey = key;
    const copies = verses.map((v, i) => h('div', { class: ['card-verse', v.first && 'first'], style: { margin: '0' } },
      h('span', { class: 'verse-count' }, `${toBanglaDigits(i + 1)} / ${toBanglaDigits(verses.length)}`),
      h('span', { class: 'verse-head' }, verseHead(v)),
      h('button', { type: 'button', class: 'round-btn verse-say', tabindex: '-1' }),
      h('button', { type: 'button', class: 'verse-text', lang: 'bn', tabindex: '-1' }, h('span', { class: 'verse-lines' }, verseLines(v)))));
    const trial = h('div', { class: 'verse-trial', 'aria-hidden': 'true', style: { width: `${width}px` } }, copies);
    this.column.append(trial);
    const fits = (px) => {
      trial.style.setProperty('--vt', `${px}px`);
      return copies.every((c) => c.offsetHeight <= height + .5 && c.scrollWidth <= c.clientWidth + 1);
    };
    let size = 12;                                          // the smallest: below it the text scrolls
    if (fits(size)) {
      for (let big = 56; big - size > .5;) { const mid = (size + big) / 2; if (fits(mid)) size = mid; else big = mid; }
    }
    trial.remove();
    this.screen.style.setProperty('--vfit', `${size.toFixed(1)}px`);
  }

  speaking(on) {
    this.word.classList.toggle('speaking', on);
    this.verseText.classList.toggle('speaking', on);
  }
}
