// "কার্ড": every letter and number, and an editor for a letter's cards.
// A letter has any number of cards (a word with its picture, meaning and
// voices). The grown-up can add cards, edit or clear any text, meaning or
// picture, reorder them, choose the default (the one card the child's main
// screen shows and the games use), delete any card except the default, and
// bring deleted stock cards back. The rules live in ../card-edit.js.
import { h, mount } from '../dom.js';
import { icon } from '../icons.js';
import { pictureNode, glyphNode } from '../picture.js';
import { highlightBlocks, cleanWord, cleanMeaning, containsLetterFully, spellingPlan } from '../bn.js';
import { cardChanges } from '../content.js';
import { nextCustomWordId } from '../store.js';
import { prepareImage } from '../media.js';
import { errorText } from '../messages.js';
import * as edit from '../card-edit.js';
import { section, button, audioRow, photoPicker, bn, ask, miniCard } from './ui.js';
import { T } from '../text.js';
const FILTERS = [
  ['vowels', T('settings-cards.sboroborn')], ['consonants', T('settings-cards.byonjonoborn')], ['numbers1', T('settings-cards.1_30')], ['numbers2', T('settings-cards.31_100')],
  ['changed', T('settings-cards.bodolano')], ['silent', T('settings-cards.konth_baki')], ['nopic', T('settings-cards.chhobi_baki')],
];

export const cardsState = { filter: 'vowels', open: new Set(), focus: null };

function listFor(model, filter) {
  const letters = model.letters, numbers = model.numbers;
  switch (filter) {
    case 'consonants': return letters.filter((c) => c.part === 'consonant');
    case 'numbers1': return numbers.filter((c) => c.n <= 30);
    case 'numbers2': return numbers.filter((c) => c.n >= 31);
    case 'changed': return [...letters, ...numbers].filter((c) => cardChanges(c).any);
    case 'silent': return letters.filter((c) => c.allWords.some((w) => w.word && !w.audio));
    case 'nopic': return letters.filter((c) => c.allWords.some((w) => w.picture.placeholder));
    default: return letters.filter((c) => c.part === 'vowel');
  }
}

/** Under a card's বানানের কণ্ঠ: what its বানান button plays. A recording of its own that the setting leaves out says so. */
function spellingHint(w, plan) {
  const what = ({ own: '', stock: T('settings-cards.toiri_kora_banan_rekording'), parts: T('settings-cards.aponar_rekord_kora_born') })[plan.mode === 'parts' && !plan.own ? 'plain' : plan.mode] ?? T('settings-cards.born_ar_kar_chihner');
  return w.ownSpelling && plan.mode !== 'own' ? T('settings-cards.bondho_thakay_ei_rekording', { setting: T('settings-voices.banane_amar_rekord_kora'), hint: what }) : what;
}

const tag = (text, kind = '') => h('span', { class: ['tag', kind && `tag-${kind}`] }, text);
const wordBlocks = (word, letter) => highlightBlocks(word || '', letter).map((b) => h('span', { class: b.hit ? 'hit' : null }, b.text));

export function renderCards(ctx, cardId) {
  if (cardId) {
    const card = ctx.model.cards.get(cardId);
    if (card) return card.kind === 'letter' ? letterEditor(ctx, card) : numberEditor(ctx, card);
  }
  const list = listFor(ctx.model, cardsState.filter);
  const filters = h('div', { class: 'filter-chips', role: 'group', 'aria-label': T('settings-cards.kon_kard_dekhaben') },
    FILTERS.map(([key, label]) => {
      const b = h('button', { type: 'button', class: ['chip', key === cardsState.filter && 'active'], 'aria-pressed': String(key === cardsState.filter) }, label);
      b.addEventListener('click', () => { cardsState.filter = key; ctx.rerender(); });
      return b;
    }));
  const silentWords = ctx.model.letters.reduce((n, c) => n + c.allWords.filter((w) => w.word && !w.audio).length, 0);
  const noPicture = ctx.model.letters.reduce((n, c) => n + c.allWords.filter((w) => w.picture.placeholder).length, 0);
  const grid = h('div', { class: 'card-grid' }, list.map((c) => {
    const ch = cardChanges(c);
    const main = c.kind === 'letter' ? c.main : null;
    return h('a', { class: ['card-tile', ch.any && 'changed'], href: `#cards/${c.id}`, 'aria-label': T('settings-cards.sompadona', { name: c.kind === 'letter' ? c.name : c.numeral }) },
      h('span', { class: ['tile-glyph', c.kind === 'letter' ? `row-${c.row}` : 'key-num'] }, c.kind === 'letter' ? glyphNode(c.letter) : c.numeral),
      h('span', { class: 'tile-pic' }, pictureNode(c.kind === 'letter' ? main.picture : c.picture, { size: 'thumb' })),
      h('span', { class: 'tile-word', lang: 'bn' }, (c.kind === 'letter' ? main.word : c.word) || '—'),
      c.kind === 'letter' && c.allWords.length > 1 ? h('span', { class: 'tile-count' }, T('settings-cards.ti_kard', { count: bn(c.allWords.length) })) : null,
      h('span', { class: 'tile-badges', 'aria-hidden': 'true' },
        ch.photo ? icon('camera', { size: 14 }) : null,
        ch.voice ? icon('mic', { size: 14 }) : null,
        ch.own || ch.text || ch.word ? icon('pencil', { size: 14 }) : null,
        ch.main ? icon('star', { size: 14 }) : null,
        ch.removed ? icon('trash', { size: 14 }) : null,
        c.kind === 'letter' && c.allWords.some((w) => w.word && !w.audio) ? h('i', { class: 'dot-warn', title: T('settings-cards.konth_baki') }) : null,
        c.kind === 'letter' && c.allWords.some((w) => w.picture.placeholder) ? h('i', { class: 'dot-pic', title: T('settings-cards.chhobi_baki') }) : null));
  }));
  return h('div', { class: 'panels' },
    section(T('settings-cards.kard_bodolan'), T('settings-cards.je_born_ba_songkhyati'),
      filters,
      silentWords ? h('p', { class: 'note-box' }, icon('info', { size: 18 }),
        h('span', {}, T('settings-cards.ti_karder_ekhonoo_rekord', { silentWords: bn(silentWords) }))) : null,
      noPicture ? h('p', { class: 'note-box note-pic' }, icon('image', { size: 18 }),
        h('span', {}, T('settings-cards.ti_karder_ekhonoo_nijosb', { noPicture: bn(noPicture) }))) : null,
      list.length ? grid : h('p', { class: 'empty' }, T('settings-cards.ekhane_ekhon_kono_kard'))));
}

function editorHeader(ctx, title, play) {
  return h('div', { class: 'editor-head' },
    h('a', { class: 'btn btn-small', href: '#cards' }, icon('chevronLeft', { size: 18 }), h('span', {}, T('settings-cards.sob_kard'))),
    h('h2', {}, title),
    button(T('settings-cards.dipholt_kard_shuni'), { iconName: 'speaker', small: true, onClick: play }));
}

/** A text field with save, clear and (for stock cards) back-to-original buttons. */
function textField(ctx, { label, value, stock, placeholder, max, lang, clean, bad, save, help }) {
  const input = h('input', { type: 'text', class: 'text-input', lang: lang || null, maxlength: String(max), value: value || '', placeholder: placeholder || null, 'aria-label': label });
  const keep = async () => {
    const v = input.value.trim() ? clean(input.value) : '';
    if (v === null) { ctx.toast(bad, 'error'); input.focus(); return; }
    if (v === (value || '')) { ctx.toast(T('settings-cards.ager_motoi_achhe')); return; }
    await save(v);
  };
  input.addEventListener('keydown', (e) => { if (e.key === 'Enter') keep(); });
  return h('div', { class: 'field' },
    h('span', { class: 'field-label' }, label),
    h('div', { class: 'sentence-edit' }, input,
      button(T('settings-cards.rakhi'), { iconName: 'check', small: true, primary: true, onClick: keep }),
      value ? button(T('settings-cards.muchhi'), { iconName: 'trash', small: true, onClick: () => save('') }) : null,
      stock !== undefined && stock !== (value || '') ? button(stock ? T('settings-cards.mul_lekha') : T('settings-cards.mul'), { iconName: 'reset', small: true, onClick: () => save(stock) }) : null),
    stock !== undefined && stock !== (value || '') ? h('small', { class: 'field-help' }, T('settings-cards.mul_2', { stock: stock || T('settings-cards.khali') })) : null,
    help ? h('small', { class: 'field-help' }, help) : null);
}

function letterEditor(ctx, card) {
  const update = async (mutate, message) => {
    await ctx.store.updateCard(card.id, (r) => { mutate(r); });
    await ctx.refresh();
    if (message) ctx.toast(message);
  };
  const focus = card.allWords.find((w) => w.id === cardsState.focus) || card.main;
  const total = card.allWords.length;

  const cardItem = (w, index) => {
    const isDefault = w.id === card.mainId;
    const blocked = edit.deleteBlockedReason(card, w.id);
    const moveBy = (delta) => {   // whichever card ends up first is the default: say so when that changes
      const first = index + delta === 0 ? w : index === 0 ? card.allWords[1] : null;
      return update((r) => edit.move(r, card, w.id, delta), first ? T('settings-cards.ekhon_dipholt_shishur_patay', { word: first.word || T('settings-cards.ei_kard') }) : '');
    };
    const plan = spellingPlan(w, ctx.model, ctx.clips, ctx.settings.ownPartsInSpelling !== false, ctx.settings.spellConnectors !== false);
    const summary = h('summary', { class: 'word-summary' },
      h('span', { class: 'word-thumb' }, pictureNode(w.picture, { size: 'thumb' })),
      h('span', { class: 'word-main' },
        h('span', { class: 'word-text', lang: 'bn' }, w.word ? wordBlocks(w.word, card.letter) : h('span', { class: 'muted-text' }, T('settings-cards.lekha_nei'))),
        h('span', { class: 'word-tags' },
          isDefault ? tag(T('settings-cards.dipholt'), 'main') : null,
          tag(w.source === 'custom' ? T('settings-cards.nijer_kard') : T('settings-cards.stok')),
          w.textChanged ? tag(T('settings-cards.lekha_bodolano'), 'own') : null,
          w.ownPhoto ? tag(T('settings-cards.nijer_chhobi'), 'own') : null,
          w.picture.placeholder ? tag(T('settings-cards.chhobi_nei'), 'pic') : null,
          w.ownVoice ? tag(T('settings-cards.nijer_konth'), 'own') : null,
          w.word && !w.audio ? tag(T('settings-cards.konth_nei'), 'warn') : null),
        w.meaning ? h('small', { class: 'word-note' }, w.meaning) : null),
      h('span', { class: 'word-pos', 'aria-label': T('settings-cards.nombor', { index: bn(index + 1) }) }, `${bn(index + 1)}/${bn(total)}`),
      icon('chevronRight', { size: 20, className: 'chev' }));

    const actions = h('div', { class: 'btn-row' },
      button(isDefault ? T('settings-cards.dipholt') : T('settings-cards.dipholt_kori'), { iconName: 'star', small: true, primary: !isDefault, disabled: isDefault,
        onClick: () => update((r) => edit.setDefault(r, card, w.id), T('settings-cards.ekhon_dipholt_shishur_patay', { word: w.word || T('settings-cards.ei_kard') })) }),
      button(T('settings-cards.opore'), { iconName: 'chevronLeft', small: true, disabled: index === 0, ariaLabel: T('settings-cards.kardoti_opore_sorai'), onClick: () => moveBy(-1) }),
      button(T('settings-cards.niche'), { iconName: 'chevronRight', small: true, disabled: index === total - 1, ariaLabel: T('settings-cards.kardoti_niche_sorai'), onClick: () => moveBy(1) }),
      button(T('settings-cards.kard_muchhi'), { iconName: 'trash', small: true, danger: true, disabled: !!blocked,
        onClick: async () => {
          const ok = await ask(ctx.dialog, { title: T('settings-cards.muchhoben', { word: w.word || T('settings-cards.ei_kard') }), text: w.source === 'stock' ? T('settings-cards.stok_kard_pore_muchhe') : T('settings-cards.ei_karder_chhobi_ar'), options: [{ value: false, label: T('settings-cards.thak') }, { value: true, label: T('settings-cards.muchhe_pheli'), danger: true }] });
          if (ok) await update((r) => edit.deleteCard(r, card, w.id), T('settings-cards.kardoti_muchhe_phela_holo'));
        } }));
    const body = h('div', { class: 'word-body' },
      actions,
      blocked ? h('small', { class: 'field-help delete-rule' }, blocked) : null,
      textField(ctx, {
        label: T('settings-cards.lekha_shobd'), value: w.word, stock: w.source === 'stock' ? w.stockText : undefined, placeholder: T('settings-cards.jemon_kola'), max: 24, lang: 'bn',
        clean: (v) => { const t = cleanWord(v); return t && containsLetterFully(t, card.letter) ? t : null; },
        bad: T('settings-cards.shobde_bornoti_puro_rupe', { letter: card.letter }),
        help: w.source === 'stock' ? T('settings-cards.lekha_bodolale_stok_konth') : null,
        save: (v) => update((r) => edit.setText(r, card, w.id, v), v ? T('settings-cards.lekha_rakha_holo') : T('settings-cards.lekha_muchhe_phela_holo')),
      }),
      h('div', { class: ['word-voice', !!w.word && !w.audio && 'needs-voice'] },
        !!w.word && !w.audio ? h('p', { class: 'note-box note-voice' }, icon('mic', { size: 18 }),
          h('span', {}, T('settings-cards.ei_shobder_nijer_konth'))) : null,
        audioRow(ctx, {
        label: T('settings-cards.shobder_konth'), own: w.ownVoice, missing: !!w.word && !w.audio,
        play: () => ctx.audio.playWord(w),
        save: (blob) => update((r) => setWordMedia(r, w, 'audioBlob', blob)),
        reset: () => update((r) => setWordMedia(r, w, 'audioBlob', null)),
      })),
      textField(ctx, {
        label: T('settings-cards.orth_boroder_jony'), value: w.meaning, stock: w.source === 'stock' ? w.stockMeaning : undefined, placeholder: T('settings-cards.jemon_banana'), max: 60,
        clean: cleanMeaning, bad: T('settings-cards.60_okshorer_modhye_sadharon'),
        save: (v) => update((r) => edit.setMeaning(r, card, w.id, v), v ? T('settings-cards.orth_rakha_holo') : T('settings-cards.orth_muchhe_phela_holo')),
      }),
      h('div', { class: 'field' }, h('span', { class: 'field-label' }, T('settings-cards.chhobi')),
        h('div', { class: 'btn-row' },
          photoPicker(ctx, {
            own: w.ownPhoto,
            save: (blob) => update((r) => setWordMedia(r, w, 'imageBlob', blob)),
            reset: () => update((r) => setWordMedia(r, w, 'imageBlob', null)),
          }),
          !w.ownPhoto && w.hasStockPicture && !w.noImage ? button(T('settings-cards.chhobi_muchhi'), { iconName: 'trash', small: true, onClick: () => update((r) => edit.removePicture(r, card, w.id), T('settings-cards.chhobi_muchhe_phela_holo')) }) : null,
          w.noImage ? button(T('settings-cards.stok_chhobi_phiriye_ani'), { iconName: 'reset', small: true, onClick: () => update((r) => edit.restorePicture(r, card, w.id), T('settings-cards.stok_chhobi_phirechhe')) }) : null)),
      w.word ? audioRow(ctx, {
        label: T('settings-cards.bananer_konth'), own: w.ownSpelling, maxMs: 8000,
        hint: spellingHint(w, plan),
        play: () => (w.ownSpelling ? ctx.audio.preview(w.spelling) : ctx.audio.playSpelling(w, ctx.model)),   // the card's own recording plays itself, even while spellings leave it out
        save: (blob) => update((r) => setWordMedia(r, w, 'spellingBlob', blob)),
        reset: () => update((r) => setWordMedia(r, w, 'spellingBlob', null)),
      }) : null);
    const item = h('details', { class: ['word-item', isDefault && 'is-default'], open: cardsState.open.has(w.id) }, summary, body);
    item.addEventListener('toggle', () => {
      if (item.open) { cardsState.open.add(w.id); cardsState.focus = w.id; } else cardsState.open.delete(w.id);
    });
    return item;
  };

  const removed = card.removedWords.length ? section(T('settings-cards.muchhe_phela_stok_kard'), T('settings-cards.chaile_phiriye_anun_phirole'),
    h('div', { class: 'word-list' }, card.removedWords.map((w) => h('div', { class: 'removed-item' },
      h('span', { class: 'word-thumb' }, pictureNode(w.picture, { size: 'thumb' })),
      h('span', { class: 'word-text', lang: 'bn' }, w.word || T('settings-cards.lekha_nei')),
      button(T('settings-cards.phiriye_ani'), { iconName: 'reset', small: true, onClick: () => update((r) => edit.restoreCard(r, w.id), T('settings-cards.kardoti_phirechhe')) }))))) : null;

  return h('div', { class: 'panels editor' },
    editorHeader(ctx, T('settings-cards.born', { letter: card.letter }), () => ctx.audio.playLetterCard(card, card.main)),
    h('div', { class: 'editor-grid' },
      h('div', { class: 'editor-preview' },
        miniCard(glyphNode(card.letter), pictureNode(focus.picture, { alt: focus.word || '' }), wordBlocks(focus.word, card.letter)),
        h('p', { class: 'field-help' }, focus.id === card.mainId ? T('settings-cards.eti_dipholt_kard_shishur') : T('settings-cards.pribhiute_khola_kardoti_shishur'))),
      h('div', { class: 'editor-fields' },
        section(T('settings-cards.borner_konth'), null, audioRow(ctx, {
          label: card.name, own: card.ownLetterVoice,
          play: () => ctx.audio.playLetter(card),
          save: (blob) => update((r) => { r.letterAudioBlob = blob; }),
          reset: () => update((r) => { delete r.letterAudioBlob; }),
        })),
        section(T('settings-cards.kardogulo', { total: bn(total) }), T('settings-cards.dipholt_kardotii_shishur_patay'),
          h('div', { class: 'word-list' }, card.allWords.map(cardItem)),
          addCardForm(ctx, card)),
        removed)));
}

function addCardForm(ctx, card) {
  const word = h('input', { type: 'text', class: 'text-input', lang: 'bn', maxlength: '24', placeholder: T('settings-cards.shobd_jate_achhe', { letter: card.letter }), 'aria-label': T('settings-cards.notun_karder_lekha') });
  const meaning = h('input', { type: 'text', class: 'text-input', maxlength: '60', placeholder: T('settings-cards.orth_ichchhe_hole'), 'aria-label': T('settings-cards.notun_karder_orth') });
  const status = h('span', { class: 'inline-status', role: 'status' });
  let photo = null;
  let voice = null;
  const file = h('input', { type: 'file', accept: 'image/*', hidden: true });
  file.addEventListener('change', async () => {
    const f = file.files?.[0];
    file.value = '';
    if (!f) return;
    status.textContent = T('settings-cards.chhobi_thik_kora_hochchhe');
    try { photo = await prepareImage(f); status.textContent = T('settings-cards.chhobi_neoya_holo'); } catch (err) { photo = null; status.textContent = errorText(err); }
  });
  const voiceSlot = h('div', { class: 'add-voice' });
  const paintVoice = () => mount(voiceSlot, audioRow(ctx, {
    label: T('settings-cards.shobder_konth_ichchhe_hole'), own: !!voice,
    hint: voice ? T('settings-cards.kard_jog_korole_ei') : T('settings-cards.shobdoti_sposht_kore_ekobar'),
    play: () => (voice ? ctx.audio.preview(voice) : ctx.toast(T('settings-cards.ekhonoo_rekord_kora_hoyoni'))),
    save: async (blob) => { voice = blob; paintVoice(); },
    reset: async () => { voice = null; paintVoice(); },
  }));
  paintVoice();
  const makeDefault = h('input', { type: 'checkbox', class: 'switch-input' });
  const add = async () => {
    const t = cleanWord(word.value);
    const m = cleanMeaning(meaning.value);
    if (!t) { ctx.toast(T('settings-cards.shudhu_bangla_okshore_ekoti'), 'error'); word.focus(); return; }
    if (!containsLetterFully(t, card.letter)) {
      ctx.toast(T('settings-cards.shobde_bornoti_puro_rupe_2', { letter: card.letter }), 'error'); word.focus(); return;
    }
    if (m === null) { ctx.toast(T('settings-cards.orth_60_okshorer_modhye'), 'error'); return; }
    if (card.allWords.some((w) => w.word === t)) { ctx.toast(T('settings-cards.ei_lekhar_kard_agei'), 'error'); return; }
    let id = null;
    await ctx.store.updateCard(card.id, (r) => {
      id = nextCustomWordId(r, card.id);
      edit.addCard(r, card, id, { word: t, meaning: m, imageBlob: photo, makeDefault: makeDefault.checked });
      if (voice) r.customWords.find((x) => x.id === id).audioBlob = voice;
    });
    cardsState.open.add(id);
    cardsState.focus = id;
    await ctx.refresh();
    ctx.toast(`${makeDefault.checked ? T('settings-cards.notun_kard_jog_holo') : T('settings-cards.notun_kard_jog_holo_2')}${voice ? T('settings-cards.konthosoh') : T('settings-cards.ebar_kardotite_shobder_konth')}`);
    document.querySelector(`.word-item[open] .needs-voice`)?.scrollIntoView({ block: 'center', behavior: 'smooth' });
  };
  return h('div', { class: 'add-card' },
    h('h3', {}, T('settings-cards.notun_kard')),
    h('small', { class: 'field-help' }, T('settings-cards.shobde_bornoti_puro_rupe_3', { letter: card.letter })),
    h('div', { class: 'add-card-fields' }, word, meaning),
    h('div', { class: 'btn-row' },
      button(T('settings-cards.chhobi_bachhi_ichchhe_hole'), { iconName: 'image', small: true, onClick: () => file.click() }), file, status),
    voiceSlot,
    h('label', { class: 'field toggle-field' }, h('span', { class: 'toggle-text' }, h('span', { class: 'field-label' }, T('settings-cards.etike_dipholt_kori')), h('small', {}, T('settings-cards.shishur_patay_tokhon_ei'))), makeDefault, h('span', { class: 'switch', 'aria-hidden': 'true' })),
    h('div', { class: 'btn-row' }, button(T('settings-cards.kard_jog_kori'), { iconName: 'plus', primary: true, onClick: add })));
}

/** Change a card's own photo or recording (stock and own cards store them differently). */
export function setWordMedia(r, w, field, blob) {
  if (w.source === 'custom') {
    const own = (r.customWords || []).find((x) => x.id === w.id);
    if (!own) return;
    if (blob) own[field] = blob; else delete own[field];
    return;
  }
  r.words = r.words || {};
  const media = { ...(r.words[w.id] || {}) };
  if (blob) media[field] = blob; else delete media[field];
  if (field === 'imageBlob' && blob) delete media.noImage;
  r.words[w.id] = media;
}

function numberEditor(ctx, card) {
  const update = async (mutate, message) => {
    await ctx.store.updateCard(card.id, mutate);
    await ctx.refresh();
    if (message) ctx.toast(message);
  };
  const input = h('input', { type: 'text', class: 'text-input', lang: 'bn', maxlength: '24', value: card.word, 'aria-label': T('settings-cards.songkhyar_shobd') });
  const save = async () => {
    const word = cleanWord(input.value);
    if (!word) { ctx.toast(T('settings-cards.shudhu_bangla_okshore_likhun'), 'error'); return; }
    await update((r) => { if (word === card.stockWord) delete r.word; else r.word = word; }, word === card.stockWord ? T('settings-cards.mul_shobd_phirechhe') : T('settings-cards.shobdoti_rakha_holo_ebar'));
  };
  return h('div', { class: 'panels editor' },
    editorHeader(ctx, T('settings-cards.songkhya', { numeral: card.numeral }), () => ctx.audio.playNumberCard(card)),
    h('div', { class: 'editor-grid' },
      h('div', { class: 'editor-preview' }, miniCard(h('span', { class: 'numeral' }, card.numeral), pictureNode(card.picture, { alt: card.word }), card.word)),
      h('div', { class: 'editor-fields' },
        section(T('settings-cards.shobd'), T('settings-cards.jemon_keu_20_ke'),
          h('label', { class: 'field' }, h('span', { class: 'field-label' }, T('settings-cards.mul_shobd', { stockWord: card.stockWord })), input),
          h('div', { class: 'btn-row' },
            button(T('settings-cards.shobd_rakhi'), { iconName: 'check', primary: true, onClick: save }),
            card.wordChanged ? button(T('settings-cards.mul_shobde_phiri'), { iconName: 'reset', onClick: () => update((r) => { delete r.word; }, T('settings-cards.mul_shobd_phirechhe')) }) : null)),
        section(T('settings-cards.chhobi'), T('settings-cards.na_dile_gune_dekhar'), photoPicker(ctx, {
          own: card.ownPhoto,
          save: (blob) => update((r) => { r.imageBlob = blob; }),
          reset: () => update((r) => { delete r.imageBlob; }),
        })),
        section(T('settings-cards.songkhyar_konth'), null, audioRow(ctx, {
          label: card.word, own: card.ownVoice, missing: !card.audio,
          play: () => ctx.audio.playNumberCard(card),
          save: (blob) => update((r) => { r.numberAudioBlob = blob; }),
          reset: () => update((r) => { delete r.numberAudioBlob; }),
        })))));
}
