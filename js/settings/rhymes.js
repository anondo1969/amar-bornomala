// "ছড়া": the rhymes in the child's ছড়া menu, one card per verse.
//   The app's rhymes (data/rhymes.json, added by the app's maintainer with scripts/rhymes.py,
//   docs/rhymes.md): their text is the rhyme as printed and never changes, and they can never be
//   deleted. A family can give a verse its own picture (shown whole, never cut) and read it in their
//   own voice.
//   The family's own rhymes (from 8.12): made here, with a name and a writer (both needed; লোকছড়া is one
//   tap away for a rhyme whose writer is unknown), and cards, each with its lines and their voice (both
//   needed) and a picture if they like (without one, the own-rhyme picture, content.js). They can change
//   them, or delete them after a clear warning.
//   The order of all the rhymes in the menu, the app's and their own, is theirs too (the setting rhymeOrder).
// (The size of the verses' text on the child's slate is under "স্লেট".)
// Addressable like the cards: settings.html#rhymes (the list), #rhymes/r02 (an app rhyme's verses),
// #rhymes/r02-03 (one verse), #rhymes/new (a new rhyme), #rhymes/u01 and #rhymes/u01-02 (a family's
// own rhyme, in its editor, at that card), #rhymes/order (the order).
import { h, mount } from '../dom.js';
import { icon } from '../icons.js';
import { pictureNode } from '../picture.js';
import { cardChanges, OWN_RHYME_PICTURE } from '../content.js';
import { preparePicture } from '../media.js';
import { OWN_RHYME, cleanRhymeText, compactCardRecord, nextOwnRhymeId } from '../store.js';
import { section, button, photoPicker, audioRow, ask, bn } from './ui.js';

import { T } from '../text.js';

const MAX_RECORDING_MS = 300000;      // 5 minutes, a verse read slowly, with its rhythm

/** A small slate like the child's: the verse (the rhyme's title and author on the first one) above its picture.
 *  Also the preview of the verses' text size, under "স্লেট" (slate.js). */
export function versePreview(card) {
  return h('div', { class: 'mini-verse' },
    card.first ? h('div', { class: 'mini-verse-head', lang: 'bn' }, h('strong', {}, card.title), card.author ? h('span', {}, card.author) : null) : null,
    h('div', { class: 'mini-verse-text', lang: 'bn' }, card.lines.map((line) => h('span', {}, line))),
    h('div', { class: 'mini-verse-picture' }, pictureNode(card.picture, { alt: '' })));
}

// ---- what the page keeps while it is open ------------------------------------------------------------

// A rhyme being made or changed, by key: 'new' or the rhyme's id. Going to another section and back keeps
// it; a draft with changes is named on the list, and closing the page with one asks first.
const drafts = new Map();
let cardKeys = 0;            // each card of a draft has its own key, so its fields keep their place when cards move
let justSaved = null;        // the list marks the rhyme just kept
let focusNext = null;        // after the page is drawn again: the control to put the keyboard back on

globalThis.addEventListener?.('beforeunload', (event) => {
  if ([...drafts.values()].some((d) => d.changed)) { event.preventDefault(); event.returnValue = ''; }
});

/** Put the keyboard back where it was once the page has been drawn again. */
function refocus(root) {
  requestAnimationFrame(() => {
    if (!root.isConnected || !focusNext) return;
    const el = root.querySelector(`[data-focus="${focusNext}"]`);
    focusNext = null;
    if (!el) return;
    el.focus({ preventScroll: true });
    el.scrollIntoView({ block: 'nearest' });
  });
}

// ---- the page ------------------------------------------------------------------------------------------

export function renderRhymes(ctx, arg) {
  const rhymes = ctx.model.rhymes || [];
  if (arg === 'new') return rhymeEditor(ctx, 'new');
  if (arg === 'order') return orderPage(ctx);
  if (arg) {
    const card = ctx.model.cards.get(arg);
    if (card?.kind === 'verse') return card.ownRhyme ? rhymeEditor(ctx, card.rhymeId, card.n) : verseEditor(ctx, card);
    const rhyme = rhymes.find((r) => r.id === arg);
    if (rhyme?.own || drafts.get(arg)?.changed) return rhymeEditor(ctx, arg);
    if (rhyme) {
      return h('div', { class: 'panels' },
        h('div', { class: 'editor-head' },
          h('a', { class: 'btn btn-small', href: '#rhymes' }, icon('chevronLeft', { size: 18 }), h('span', {}, T('settings-rhymes.sob_chhora'))),
          h('h2', { lang: 'bn' }, rhyme.title)),
        versesSection(rhyme));
    }
  }
  if (!rhymes.length) {
    return h('div', { class: 'panels' }, section(T('settings-rhymes.chhorar_chhobi_o_konth'), null,
      h('p', { class: 'empty' }, T('settings-rhymes.ekhono_kono_chhora_nei')),
      h('div', { class: 'btn-row' }, newRhymeLink())));
  }
  const saved = justSaved;
  justSaved = null;
  const list = rhymeList();
  if (saved) {
    requestAnimationFrame(() => {
      const row = list.querySelector(`.rhyme-row[data-rhyme="${saved}"]`);
      if (row?.isConnected) row.scrollIntoView({ block: 'center' });
    });
  }
  return h('div', { class: 'panels' }, list);

  /** Every rhyme in the menu's order, with its first picture, its title and author, and how much of it is the family's own. */
  function rhymeList() {
    const pending = [...drafts.entries()].filter(([, d]) => d.changed);
    return section(T('settings-rhymes.chhoragulo'), T('settings-rhymes.ekti_chhora_bechhe_nin'),
      h('div', { class: 'btn-row rhyme-tools' },
        newRhymeLink(),
        rhymes.length > 1 ? h('a', { class: 'btn', href: '#rhymes/order' }, icon('swap', { size: 20 }), h('span', {}, T('settings-rhymes.chhorar_krom_bodlai'))) : null),
      pending.map(([key, d]) => h('p', { class: 'note-box draft-note' }, icon('pencil', { size: 18 }),
        h('span', {}, key === 'new' ? T('settings-rhymes.notun_chhorati_ekhono_rakha') : T('settings-rhymes.chhorar_bodol_ekhono_rakha', { title: d.savedTitle })),
        h('a', { class: 'btn btn-small', href: `#rhymes/${key}` }, T('settings-rhymes.abar_khuli')))),
      h('div', { class: 'rhyme-list' }, rhymes.map((r) => (r.own ? ownRow(r, saved) : stockRow(r)))));
  }
}

const newRhymeLink = () => h('a', { class: 'btn btn-primary', href: '#rhymes/new' }, icon('plus', { size: 20 }), h('span', {}, T('settings-rhymes.notun_chhora_banai')));

/** One of the app's rhymes on the list (as before 8.12). */
function stockRow(r) {
  const voices = r.verses.filter((v) => v.ownVoice).length;
  const photos = r.verses.filter((v) => v.ownPhoto).length;
  const waiting = r.verses.filter((v) => v.placeholderVoice).length;
  const meta = [T('settings-rhymes.ti_ongsho', { count: bn(r.verses.length) }),
    voices ? T('settings-rhymes.ti_nijer_konthe', { count: bn(voices) }) : null,
    photos ? T('settings-rhymes.ti_nijer_chhobi', { count: bn(photos) }) : null].filter(Boolean).join(' · ');
  return h('a', { class: ['rhyme-row', (voices || photos) && 'changed'], href: `#rhymes/${r.id}`, dataset: { rhyme: r.id }, 'aria-label': T('settings-rhymes.chhora_bodlai', { title: r.title }) },
    h('span', { class: 'rhyme-row-pic' }, pictureNode(r.verses[0].tile, { size: 'thumb' })),
    h('span', { class: 'rhyme-row-text' },
      h('strong', { lang: 'bn' }, r.title), r.author ? h('small', { lang: 'bn' }, r.author) : null,
      h('small', { class: 'rhyme-row-meta' }, meta, waiting ? h('i', { class: 'dot-warn', title: T('settings-rhymes.konth_baki') }) : null)),
    icon('chevronRight', { size: 20 }));
}

/** One of the family's own rhymes on the list: it opens in its editor. */
function ownRow(r, saved) {
  const waiting = r.verses.filter((v) => v.placeholderVoice).length;
  return h('a', { class: ['rhyme-row', 'own-rhyme', r.id === saved && 'just-saved'], href: `#rhymes/${r.id}`, dataset: { rhyme: r.id }, 'aria-label': T('settings-rhymes.nijer_chhora_bodlai', { title: r.title }) },
    h('span', { class: 'rhyme-row-pic' }, pictureNode(r.verses[0].tile, { size: 'thumb' })),
    h('span', { class: 'rhyme-row-text' },
      h('strong', {}, r.title), r.author ? h('small', {}, r.author) : null,
      h('small', { class: 'rhyme-row-meta' },
        h('span', { class: 'tag tag-own' }, T('settings-rhymes.nijer_chhora')), T('settings-rhymes.ti_ongsho', { count: bn(r.verses.length) }),
        waiting ? h('i', { class: 'dot-warn', title: T('settings-rhymes.konth_baki') }) : null)),
    icon('pencil', { size: 20 }));
}

/** One of the app's rhymes: a tile per verse, to change its picture or record it. */
function versesSection(r) {
  const waiting = r.verses.filter((v) => v.placeholderVoice).length;
  return section(r.title, r.author ? T('settings-rhymes.likhechhen', { author: r.author }) : null,
    h('p', { class: 'note-box' }, icon('info', { size: 18 }), h('span', {}, T('settings-rhymes.ekti_ongsho_bechhe_nin'))),
    h('p', { class: 'note-box note-stock' }, icon('lock', { size: 18 }), h('span', {}, T('settings-rhymes.oyaper_chhora_muchha_jay_na'))),
    waiting ? h('p', { class: 'note-box note-voice' }, icon('mic', { size: 18 }),
      h('span', {}, T('settings-rhymes.ti_onsher_konth_nei', { count: bn(waiting) }))) : null,
    h('div', { class: 'card-grid verse-grid' }, r.verses.map((v) => {
      const ch = cardChanges(v);
      return h('a', { class: ['card-tile', 'verse-tile', ch.any && 'changed'], href: `#rhymes/${v.id}`, 'aria-label': T('settings-rhymes.ongsho_bodlai', { numeral: v.numeral }) },
        h('span', { class: 'tile-glyph numeral' }, v.numeral),
        h('span', { class: 'tile-pic' }, pictureNode(v.tile, { size: 'thumb' })),
        h('span', { class: 'tile-verse', lang: 'bn' }, v.lines[0]),
        h('span', { class: 'tile-badges', 'aria-hidden': 'true' },
          ch.photo ? icon('camera', { size: 14 }) : null,
          ch.voice ? icon('mic', { size: 14 }) : null,
          v.placeholderVoice ? h('i', { class: 'dot-warn', title: T('settings-rhymes.konth_baki') }) : null));
    })));
}

/** One verse of the app's rhymes: its text (fixed), its picture and its voice; the verse before and after, for recording in one go. */
function verseEditor(ctx, card) {
  const verses = ctx.model.rhymes.find((r) => r.id === card.rhymeId)?.verses || [card];
  const back = `#rhymes/${card.rhymeId}`;
  const at = verses.indexOf(card);
  const prev = verses[at - 1], next = verses[at + 1];
  const update = async (mutate, message) => {
    await ctx.store.updateCard(card.id, mutate);
    await ctx.refresh();
    if (message) ctx.toast(message);
  };
  return h('div', { class: 'panels editor' },
    h('div', { class: 'editor-head' },
      h('a', { class: 'btn btn-small', href: back }, icon('chevronLeft', { size: 18 }), h('span', {}, T('settings-rhymes.sob_ongsho'))),
      h('h2', { lang: 'bn' }, T('settings-rhymes.chhora_ongsho', { title: card.title, numeral: card.numeral })),
      button(T('settings-rhymes.ongshoti_shuni'), { iconName: 'speaker', small: true, onClick: () => ctx.audio.playVerse(card) })),
    h('div', { class: 'editor-grid verse-editor' },
      h('div', { class: 'editor-preview' }, versePreview(card)),
      h('div', { class: 'editor-fields' },
        section(T('settings-rhymes.lekha'), T('settings-rhymes.lekha_bodlano_jay_na'),
          h('blockquote', { class: 'verse-quote', lang: 'bn' }, card.lines.map((line) => h('span', {}, line)))),
        section(T('settings-rhymes.chhobi'), T('settings-rhymes.chhobi_purota_dekhabe'), photoPicker(ctx, {
          own: card.ownPhoto,
          prepare: (file) => preparePicture(file),
          save: (blob) => update((r) => { r.imageBlob = blob; }),
          reset: () => update((r) => { delete r.imageBlob; }),
        })),
        section(T('settings-rhymes.konth'), T('settings-rhymes.dhire_chhondo_rekhe_porun'), audioRow(ctx, {
          label: card.lines[0], own: card.ownVoice, missing: card.placeholderVoice, maxMs: MAX_RECORDING_MS,
          play: () => ctx.audio.playVerse(card),
          save: (blob) => update((r) => { r.audioBlob = blob; }),
          reset: () => update((r) => { delete r.audioBlob; }),
        })),
        prev || next ? h('div', { class: 'btn-row verse-nav' },
          prev ? h('a', { class: 'btn', href: `#rhymes/${prev.id}` }, icon('chevronLeft', { size: 18 }), h('span', {}, T('settings-rhymes.ager_ongsho', { numeral: prev.numeral }))) : null,
          next ? h('a', { class: 'btn', href: `#rhymes/${next.id}` }, h('span', {}, T('settings-rhymes.porer_ongsho', { numeral: next.numeral })), icon('chevronRight', { size: 18 })) : null) : null)));
}

// ---- the order of the rhymes in the menu ---------------------------------------------------------------

/** Every rhyme, the app's and the family's own, in the menu's order; the arrows move one up or down and keep it at once. */
function orderPage(ctx) {
  const rhymes = ctx.model.rhymes;
  const status = h('p', { class: 'sr-only', role: 'status' });
  const move = async (i, by) => {
    const j = i + by;
    if (j < 0 || j >= rhymes.length) return;
    const ids = rhymes.map((r) => r.id);
    [ids[i], ids[j]] = [ids[j], ids[i]];
    const r = rhymes[i];
    focusNext = `${arrowAfter(by, j, rhymes.length)}-${r.id}`;
    await ctx.store.saveSettings({ rhymeOrder: ids });
    await ctx.refresh();
    const live = document.querySelector('.order-page [role="status"]');
    if (live) live.textContent = T('settings-rhymes.ekhon_nombore', { title: r.title, n: bn(j + 1) });
  };
  const reset = async () => {
    await ctx.store.saveSettings({ rhymeOrder: [] });
    await ctx.refresh();
    ctx.toast(T('settings-rhymes.oyaper_krom_phirechhe'));
  };
  const root = h('div', { class: 'panels order-page' },
    h('div', { class: 'editor-head' },
      h('a', { class: 'btn btn-small', href: '#rhymes' }, icon('chevronLeft', { size: 18 }), h('span', {}, T('settings-rhymes.sob_chhora'))),
      h('h2', {}, T('settings-rhymes.chhorar_krom'))),
    section(T('settings-rhymes.menute_ei_krome'), T('settings-rhymes.tir_chepe_sorai'),
      h('ol', { class: 'order-list' }, rhymes.map((r, i) => h('li', { class: ['order-row', r.own && 'own-rhyme'], dataset: { rhyme: r.id } },
        h('span', { class: 'order-n', 'aria-hidden': 'true' }, bn(i + 1)),
        h('span', { class: 'rhyme-row-pic' }, pictureNode(r.verses[0].tile, { size: 'thumb' })),
        h('span', { class: 'rhyme-row-text' },
          h('strong', {}, r.title), r.author ? h('small', {}, r.author) : null,
          r.own ? h('small', { class: 'rhyme-row-meta' }, h('span', { class: 'tag tag-own' }, T('settings-rhymes.nijer_chhora'))) : null),
        h('span', { class: 'order-btns' },
          withFocus(button('', { iconName: 'arrowUp', small: true, ariaLabel: T('settings-rhymes.opore_sorai', { title: r.title }), disabled: i === 0, onClick: () => move(i, -1) }), `up-${r.id}`),
          withFocus(button('', { iconName: 'arrowDown', small: true, ariaLabel: T('settings-rhymes.niche_sorai', { title: r.title }), disabled: i === rhymes.length - 1, onClick: () => move(i, 1) }), `down-${r.id}`))))),
      ctx.settings.rhymeOrder?.length ? h('div', { class: 'btn-row' }, button(T('settings-rhymes.oyaper_krome_phiri'), { iconName: 'reset', onClick: reset })) : null,
      status));
  refocus(root);
  return root;
}

const withFocus = (el, key) => { el.dataset.focus = key; return el; };

/** After a move to place `to` of `count`: the same arrow keeps the keyboard, unless the move reached the end (it is then off). */
const arrowAfter = (by, to, count) => {
  const end = (by < 0 && to === 0) || (by > 0 && to === count - 1);
  return (by < 0) !== end ? 'up' : 'down';
};

// ---- a family's own rhyme: one page to make or change it -----------------------------------------------

const newCard = (from = {}) => ({ key: ++cardKeys, text: from.text || '', audioBlob: from.audioBlob || null, imageBlob: from.imageBlob || null });

/** A fresh draft: of the stored rhyme `key`, or empty with one card for 'new'. Null for a rhyme that is not there. */
function startDraft(ctx, key) {
  if (key === 'new') return { id: null, created: 0, savedTitle: '', title: '', author: '', changed: false, cards: [newCard()] };
  const rhyme = ctx.model.rhymes.find((r) => r.id === key && r.own);
  if (!rhyme) return null;
  return {
    id: rhyme.id, created: rhyme.created, savedTitle: rhyme.title, title: rhyme.title, author: rhyme.author || '', changed: false,
    cards: rhyme.verses.map((v) => newCard({ text: v.lines.join('\n'), audioBlob: v.audio instanceof Blob ? v.audio : null, imageBlob: v.ownPhoto ? v.picture.blob : null })),
  };
}

const linesOf = (text) => text.split('\n').map((l) => cleanRhymeText(l, OWN_RHYME.line));

/** What keeps a draft from being kept: [{at, text}], `at` naming the field (title, author, text-<card>, voice-<card>). */
function problemsOf(draft) {
  const out = [];
  const title = cleanRhymeText(draft.title, OWN_RHYME.title);
  if (title === '') out.push({ at: 'title', text: T('settings-rhymes.nam_likhun') });
  else if (title === null) out.push({ at: 'title', text: T('settings-rhymes.nam_thik_nei', { max: bn(OWN_RHYME.title) }) });
  const author = cleanRhymeText(draft.author, OWN_RHYME.author);
  if (author === '') out.push({ at: 'author', text: T('settings-rhymes.lekhok_likhun', { lokchhora: T('settings-rhymes.lokchhora') }) });
  else if (author === null) out.push({ at: 'author', text: T('settings-rhymes.lekhok_thik_nei', { max: bn(OWN_RHYME.author) }) });
  draft.cards.forEach((c, i) => {
    const numeral = bn(i + 1);
    const lines = linesOf(c.text);
    const kept = lines.filter(Boolean);
    if (lines.includes(null)) out.push({ at: `text-${c.key}`, text: T('settings-rhymes.choron_thik_nei', { numeral, max: bn(OWN_RHYME.line) }) });
    else if (!kept.length) out.push({ at: `text-${c.key}`, text: T('settings-rhymes.choron_likhun', { numeral }) });
    else if (kept.length > OWN_RHYME.lines) out.push({ at: `text-${c.key}`, text: T('settings-rhymes.choron_beshi', { numeral, max: bn(OWN_RHYME.lines) }) });
    if (!c.audioBlob) out.push({ at: `voice-${c.key}`, text: T('settings-rhymes.konth_din', { numeral }) });
  });
  return out;
}

/**
 * Make or change a family's own rhyme: its name and writer, then its cards, each with its lines, voice and
 * picture and a preview like the child's slate; cards can be added, moved and removed. Nothing is stored
 * until "ছড়াটি রাখি", and only when the rhyme has its name and writer and every card its lines and its voice.
 */
function rhymeEditor(ctx, key, atCard = 0) {
  if (!drafts.get(key)?.changed) {                    // an untouched draft follows the stored rhyme
    const fresh = startDraft(ctx, key);
    if (!fresh) { drafts.delete(key); location.hash = '#rhymes'; return h('div', { class: 'panels' }); }
    drafts.set(key, fresh);
  }
  const draft = drafts.get(key);
  const stored = draft.id ? ctx.model.rhymes.find((r) => r.id === draft.id && r.own) : null;
  const touch = () => { draft.changed = true; };
  const previews = [];
  const errorBox = h('div', { class: 'form-errors', role: 'alert', hidden: true });

  // a field with a problem: marked, and its own message under it
  const fieldError = (at) => h('small', { class: 'field-error', dataset: { errorFor: at }, hidden: true });
  const clear = (at) => {
    const root = errorBox.closest('.rhyme-editor');
    root?.querySelector(`[data-at="${at}"]`)?.classList.remove('invalid');
    root?.querySelector(`[data-at="${at}"]`)?.removeAttribute('aria-invalid');
    const msg = root?.querySelector(`[data-error-for="${at}"]`);
    if (msg) msg.hidden = true;
  };

  const titleInput = h('input', { type: 'text', class: 'text-input', maxlength: String(OWN_RHYME.title), value: draft.title, autocomplete: 'off', dataset: { at: 'title', focus: 'title' } });
  titleInput.addEventListener('input', () => { draft.title = titleInput.value; touch(); previews[0]?.(); clear('title'); });
  const authorInput = h('input', { type: 'text', class: 'text-input', maxlength: String(OWN_RHYME.author), value: draft.author, autocomplete: 'off', dataset: { at: 'author' } });
  authorInput.addEventListener('input', () => { draft.author = authorInput.value; touch(); previews[0]?.(); clear('author'); });
  const folk = button(T('settings-rhymes.lokchhora'), { small: true, onClick: () => {      // a rhyme whose writer is unknown
    authorInput.value = T('settings-rhymes.lokchhora');
    authorInput.dispatchEvent(new Event('input'));
    authorInput.focus();
  } });

  const rerender = (focus) => { focusNext = focus; ctx.rerender(); };

  const cardPanel = (c, i) => {
    const numeral = bn(i + 1);
    const preview = h('div', { class: 'editor-preview' });
    const paint = () => {
      const lines = c.text.split('\n').map((l) => l.replace(/\s+/g, ' ').trim()).filter(Boolean);
      mount(preview, versePreview({
        first: i === 0, title: draft.title.trim() || T('settings-rhymes.notun_chhora'), author: draft.author.trim(), lines: lines.length ? lines : ['…'],
        picture: c.imageBlob ? { kind: 'photo', blob: c.imageBlob } : { kind: 'image', src: OWN_RHYME_PICTURE, placeholder: true },
      }));
    };
    previews[i] = paint;
    paint();

    const area = h('textarea', { class: 'text-input verse-input', rows: '4', 'aria-label': T('settings-rhymes.karder_choron', { numeral }), dataset: { at: `text-${c.key}`, focus: `text-${c.key}` } });
    area.value = c.text;
    area.addEventListener('input', () => { c.text = area.value; touch(); paint(); clear(`text-${c.key}`); });

    const voiceSlot = h('div', { class: 'voice-slot', dataset: { at: `voice-${c.key}` } });
    const paintVoice = () => mount(voiceSlot, audioRow(ctx, {
      label: T('settings-rhymes.karder_konth', { numeral }), own: !!c.audioBlob, missing: !c.audioBlob, maxMs: MAX_RECORDING_MS,
      play: () => (c.audioBlob ? ctx.audio.preview(c.audioBlob) : ctx.toast(T('settings-rhymes.ekhono_konth_deoya_hoyni'))),
      save: async (blob) => {
        c.audioBlob = blob;
        touch();
        if (voiceSlot.isConnected) { paintVoice(); clear(`voice-${c.key}`); } else ctx.rerender();       // the page was drawn again while recording
      },
    }));
    paintVoice();

    const picSlot = h('div', {});
    const setPicture = async (blob) => { c.imageBlob = blob; touch(); paintPicture(); paint(); };
    const paintPicture = () => mount(picSlot, photoPicker(ctx, {
      own: !!c.imageBlob, prepare: (file) => preparePicture(file), save: setPicture, reset: () => setPicture(null),
      savedText: T('settings-rhymes.chhobi_neoya_holo'), resetLabel: T('settings-rhymes.dipholt_chhobite_phiri'), resetText: T('settings-rhymes.dipholt_chhobi_phirechhe'),
    }));
    paintPicture();

    const moveBy = (by) => {
      const j = i + by;
      [draft.cards[i], draft.cards[j]] = [draft.cards[j], draft.cards[i]];
      touch();
      rerender(`${arrowAfter(by, j, draft.cards.length)}-${c.key}`);
    };
    const remove = async () => {
      if (c.text.trim() || c.audioBlob || c.imageBlob) {
        const sure = await ask(ctx.dialog, {
          title: T('settings-rhymes.kard_muchhe_pheloben', { numeral }), text: T('settings-rhymes.karder_choron_konth_chhobi_bad'),
          options: [{ value: true, label: T('settings-rhymes.kardti_muchhe_pheli'), danger: true }, { value: false, label: T('settings-rhymes.thak_kard_thakuk'), primary: true }],
        });
        if (!sure) return;
      }
      draft.cards.splice(i, 1);
      touch();
      rerender(draft.cards[i] ? `text-${draft.cards[i].key}` : 'add');
    };
    const one = draft.cards.length === 1;
    return h('section', { class: 'panel rhyme-card', dataset: { card: String(i + 1) } },
      h('header', { class: 'panel-head rhyme-card-head' },
        h('h2', {}, T('settings-rhymes.kard_n', { numeral })),
        h('span', { class: 'btn-row' },
          withFocus(button('', { iconName: 'arrowUp', small: true, ariaLabel: T('settings-rhymes.kard_opore_sorai', { numeral }), disabled: i === 0, onClick: () => moveBy(-1) }), `up-${c.key}`),
          withFocus(button('', { iconName: 'arrowDown', small: true, ariaLabel: T('settings-rhymes.kard_niche_sorai', { numeral }), disabled: i === draft.cards.length - 1, onClick: () => moveBy(1) }), `down-${c.key}`),
          button(T('settings-rhymes.kardti_muchhi'), { iconName: 'trash', small: true, danger: true, disabled: one, onClick: remove }))),
      h('div', { class: 'editor-grid' },
        preview,
        h('div', { class: 'editor-fields' },
          h('label', { class: 'field' },
            h('span', { class: 'field-label' }, T('settings-rhymes.lekha')),
            h('small', { class: 'field-help' }, T('settings-rhymes.protiti_choron_alada_line', { lines: bn(OWN_RHYME.lines), chars: bn(OWN_RHYME.line) })),
            area, fieldError(`text-${c.key}`)),
          h('div', { class: 'field' },
            h('span', { class: 'field-label' }, T('settings-rhymes.konth')),
            h('small', { class: 'field-help' }, T('settings-rhymes.konth_lagbei')),
            voiceSlot, fieldError(`voice-${c.key}`)),
          h('div', { class: 'field' },
            h('span', { class: 'field-label' }, T('settings-rhymes.chhobi_ichchhe_hole')),
            h('small', { class: 'field-help' }, T('settings-rhymes.chhobi_na_dile')),
            picSlot))));
  };

  const addCard = () => {
    if (draft.cards.length >= OWN_RHYME.cards) { ctx.toast(T('settings-rhymes.sorbochcho_kard', { count: bn(OWN_RHYME.cards) }), 'error'); return; }
    const c = newCard();
    draft.cards.push(c);
    touch();
    rerender(`text-${c.key}`);
  };

  let saving = false;
  const save = async () => {
    if (saving) return;
    const root = errorBox.closest('.rhyme-editor');
    const problems = problemsOf(draft);
    for (const el of root.querySelectorAll('.invalid')) { el.classList.remove('invalid'); el.removeAttribute('aria-invalid'); }
    for (const el of root.querySelectorAll('.field-error')) el.hidden = true;
    if (problems.length) {
      for (const p of problems) {
        const field = root.querySelector(`[data-at="${p.at}"]`);
        field?.classList.add('invalid');
        if (field?.matches('input, textarea')) field.setAttribute('aria-invalid', 'true');
        const msg = root.querySelector(`[data-error-for="${p.at}"]`);
        if (msg) { msg.textContent = p.text; msg.hidden = false; }
      }
      mount(errorBox, h('strong', {}, T('settings-rhymes.rakhar_age_thik_korun')), h('ul', {}, problems.map((p) => h('li', {}, p.text))));
      errorBox.hidden = false;
      const first = root.querySelector(`[data-at="${problems[0].at}"]`);
      first?.scrollIntoView({ block: 'center' });
      const buttons = first?.querySelectorAll('button') || [];                  // a voice: its record button
      (first?.matches('input, textarea') ? first : buttons[1] || buttons[0])?.focus({ preventScroll: true });
      ctx.toast(problems[0].text, 'error');
      return;
    }
    if (!draft.id && ctx.model.rhymes.filter((r) => r.own).length >= OWN_RHYME.rhymes) {
      ctx.toast(T('settings-rhymes.sorbochcho_chhora', { count: bn(OWN_RHYME.rhymes) }), 'error');
      return;
    }
    const record = {
      id: draft.id || nextOwnRhymeId(ctx.model.rhymes.map((r) => r.id)),
      created: draft.created || Date.now(),
      updated: Date.now(),
      title: cleanRhymeText(draft.title, OWN_RHYME.title),
      author: cleanRhymeText(draft.author, OWN_RHYME.author),
      verses: draft.cards.map((c) => ({ lines: linesOf(c.text).filter(Boolean), audioBlob: c.audioBlob, ...(c.imageBlob ? { imageBlob: c.imageBlob } : {}) })),
    };
    if (!compactCardRecord(record)) return;          // (cannot happen after the checks; never store a rhyme that would be emptied)
    saving = true;
    try {
      await ctx.store.putCardRecord(record);
    } catch (err) {
      saving = false;
      ctx.toast(String(err?.message || err), 'error');
      return;
    }
    drafts.delete(key);
    justSaved = record.id;
    await ctx.refresh(true);
    ctx.toast(draft.id ? T('settings-rhymes.chhorar_bodol_rakha_holo') : T('settings-rhymes.chhorati_rakha_holo'));
    location.hash = '#rhymes';
  };

  const cancel = async () => {
    if (draft.changed) {
      const sure = await ask(ctx.dialog, {
        title: T('settings-rhymes.bodol_phele_deben'), text: T('settings-rhymes.ja_likhechhen_rakha_hoyni'),
        options: [{ value: true, label: T('settings-rhymes.phele_dii'), danger: true }, { value: false, label: T('settings-rhymes.phire_giye_likhi'), primary: true }],
      });
      if (!sure) return;
    }
    drafts.delete(key);
    location.hash = '#rhymes';
  };

  const danger = stored ? section(T('settings-rhymes.chhorati_muchhe_phela'), T('settings-rhymes.muchhle_chirotore'),
    h('div', { class: 'btn-row' }, button(T('settings-rhymes.chhorati_muchhe_pheli'), { iconName: 'trash', danger: true, onClick: () => deleteRhyme(ctx, stored) }))) : null;
  danger?.classList.add('danger-panel');
  const root = h('div', { class: 'panels editor rhyme-editor' },
    h('div', { class: 'editor-head' },
      h('a', { class: 'btn btn-small', href: '#rhymes' }, icon('chevronLeft', { size: 18 }), h('span', {}, T('settings-rhymes.sob_chhora'))),
      h('h2', {}, draft.id ? draft.savedTitle : T('settings-rhymes.notun_chhora'))),
    section(T('settings-rhymes.nam_o_lekhok'), T('settings-rhymes.nam_ar_lekhok_lagbe'),
      h('label', { class: 'field' }, h('span', { class: 'field-label' }, T('settings-rhymes.chhorar_nam')), titleInput, fieldError('title')),
      h('label', { class: 'field' }, h('span', { class: 'field-label' }, T('settings-rhymes.lekhok')), authorInput, fieldError('author')),
      h('div', { class: 'suggest-row' }, h('small', { class: 'field-help' }, T('settings-rhymes.lekhok_jana_na_thakle')), folk)),
    draft.cards.map(cardPanel),
    h('div', { class: 'btn-row add-rhyme-card' },
      withFocus(button(T('settings-rhymes.notun_kard_jog_kori'), { iconName: 'plus', onClick: addCard }), 'add')),
    h('div', { class: 'panel save-panel' },
      errorBox,
      h('div', { class: 'btn-row' },
        button(T('settings-rhymes.chhorati_rakhi'), { iconName: 'check', primary: true, onClick: save }),
        button(T('settings-rhymes.batil'), { iconName: 'close', onClick: cancel }))),
    danger);
  if (!focusNext && atCard > 1) {
    requestAnimationFrame(() => root.querySelector(`.rhyme-card[data-card="${atCard}"]`)?.scrollIntoView({ block: 'start' }));
  }
  refocus(root);
  return root;
}

/**
 * Delete a family's own rhyme, after a warning that cannot be passed by one careless tap: the dialog says
 * what goes for good, the delete button works only once "I understand" is ticked, and "keep it" has the keyboard.
 */
async function deleteRhyme(ctx, rhyme) {
  const sure = await new Promise((resolve) => {
    const dialog = ctx.dialog;
    const tick = h('input', { type: 'checkbox' });
    const remove = button(T('settings-rhymes.hyan_muchhe_pheli'), { iconName: 'trash', danger: true, disabled: true, onClick: () => { dialog.close(); resolve(true); } });
    const keep = button(T('settings-rhymes.na_rekhe_dii'), { primary: true, onClick: () => { dialog.close(); resolve(false); } });
    tick.addEventListener('change', () => { remove.disabled = !tick.checked; });
    mount(dialog, h('form', { method: 'dialog', class: 'dialog-body delete-rhyme' },
      h('h2', {}, T('settings-rhymes.chhorati_muchhe_pheloben', { title: rhyme.title })),
      h('p', { class: 'note-box note-danger' }, icon('alert', { size: 18 }), h('span', {}, T('settings-rhymes.sabdhan_chirotore_muchhe', { count: bn(rhyme.verses.length) }))),
      h('label', { class: 'check-chip confirm-check' }, tick, h('span', {}, T('settings-rhymes.ami_bujhechhi'))),
      h('div', { class: 'btn-row dialog-actions' }, remove, keep)));
    dialog.addEventListener('close', () => resolve(false), { once: true });
    dialog.showModal();
    keep.focus();
  });
  if (!sure) return;
  await ctx.store.deleteCard(rhyme.id);
  const order = ctx.settings.rhymeOrder || [];
  if (order.includes(rhyme.id)) await ctx.store.saveSettings({ rhymeOrder: order.filter((id) => id !== rhyme.id) });
  drafts.delete(rhyme.id);
  await ctx.refresh(true);
  ctx.toast(T('settings-rhymes.muchhe_phela_holo', { title: rhyme.title }));
  location.hash = '#rhymes';
}
