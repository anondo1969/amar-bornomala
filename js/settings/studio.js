// বর্ণের কণ্ঠ-স্টুডিও: record the letter names (and the spelling signs) in one sitting. It shows one
// thing to say at a time, records with one tap, stops by itself when the
// speaker falls quiet, saves, and moves on. Everything is stored exactly as
// the card editor stores it, so it can be checked and changed there later.
import { h } from '../dom.js';
import { icon } from '../icons.js';
import { pictureNode } from '../picture.js';
import { UI_CLIPS, SIGN_CLIPS } from '../settings-schema.js';
import { GROUPS } from '../spelling.js';
import { startRecording } from '../media.js';
import { errorText, micHelp } from '../messages.js';
import { setWordMedia } from './cards.js';
import { section, button, bn } from './ui.js';

import { T } from '../text.js';
// the letter studio: the letter names, and if wanted the spelling signs. Words and numbers are
// recorded in the card section (their picture and letter in view), game words in their own sections.
const SETS = [['letter', T('settings-studio.borner_nam')], ['sign', T('settings-studio.bananer_chihn')]];

const state = { keys: null, index: 0, sets: new Set(['letter']), onlyMissing: true, autoNext: true, recording: null };

/** Every recordable item, in teaching order. Pure: model and clips in, plain items out. */
export function studioItems(model, clips, ui = {}) {
  const items = [];
  for (const card of model.letters) {
    items.push({ key: `L:${card.id}`, kind: 'letter', text: card.name, hint: T('settings-studio.borner_nam'), cardId: card.id, own: card.ownLetterVoice, source: card.letterAudio });
  }
  for (const card of model.letters) {
    for (const w of card.allWords) {
      if (!w.word) continue;                              // a card without a word has nothing to say
      items.push({ key: `W:${card.id}:${w.id}`, kind: 'word', text: w.word, hint: T('settings-studio.shobd', { letter: card.letter }), cardId: card.id, word: w, own: w.ownVoice, source: w.audio, picture: w.picture });
    }
  }
  for (const card of model.numbers) {
    items.push({ key: `N:${card.id}`, kind: 'number', text: card.word, hint: T('settings-studio.songkhya', { numeral: card.numeral }), cardId: card.id, own: card.ownVoice, source: card.audio });
  }
  for (const [key, def] of Object.entries(UI_CLIPS)) {
    items.push({ key: `P:${key}`, kind: 'prompt', text: ui.prompts?.[key] || def.label, hint: def.use, clipKey: key, own: !!clips[key], source: clips[key] || (ui.changed?.[key] ? null : def.stock) });
  }
  if (ui.appName) {
    items.push({ key: 'A:app-name', kind: 'prompt', text: ui.appName, hint: T('settings-studio.oyaper_nam_logo_chhule'), clipKey: 'app-name', own: !!clips['app-name'], source: clips['app-name'] || null });
  }
  for (const p of ui.praise || []) {
    items.push({ key: `R:${p.id}`, kind: 'praise', text: p.text, hint: T('settings-studio.khela_shesher_proshongsa'), clipKey: p.id, own: !!clips[p.id], source: clips[p.id] || (p.changed ? null : p.audio) });
  }
  for (const [key, def] of Object.entries(SIGN_CLIPS)) {
    items.push({ key: `S:${key}`, kind: 'sign', text: def.speak || def.label, hint: T('settings-studio.bananer_chihn_2', { group: (GROUPS.find(([g]) => g === def.group) || [])[1] || '' }), clipKey: key, own: !!clips[key], source: clips[key] || def.stock });
  }
  return items;
}

async function saveItem(ctx, item, blob) {
  if (item.kind === 'letter') await ctx.store.updateCard(item.cardId, (r) => { r.letterAudioBlob = blob; });
  else if (item.kind === 'word') await ctx.store.updateCard(item.cardId, (r) => setWordMedia(r, item.word, 'audioBlob', blob));
  else if (item.kind === 'number') await ctx.store.updateCard(item.cardId, (r) => { r.numberAudioBlob = blob; });
  else await ctx.store.setClip(item.clipKey, blob);
  await ctx.refresh(true);
}

function setup(ctx) {
  const all = studioItems(ctx.model, ctx.clips, ctx.ui);
  const counts = Object.fromEntries(SETS.map(([k]) => [k, all.filter((i) => i.kind === k)]));
  const choose = SETS.map(([kind, label]) => {
    const input = h('input', { type: 'checkbox', checked: state.sets.has(kind) });
    input.addEventListener('change', () => { if (input.checked) state.sets.add(kind); else state.sets.delete(kind); });
    const done = counts[kind].filter((i) => i.own).length;
    return h('label', { class: 'check-chip' }, input, h('span', {}, `${label} (${bn(counts[kind].length)})`),
      done ? h('small', {}, T('settings-studio.ti_nijer', { done: bn(done) })) : null);
  });
  const missing = h('input', { type: 'checkbox', class: 'switch-input', checked: state.onlyMissing });
  missing.addEventListener('change', () => { state.onlyMissing = missing.checked; });
  const start = button(T('settings-studio.shuru_kori'), {
    iconName: 'mic', primary: true,
    onClick: () => {
      const keys = all.filter((i) => state.sets.has(i.kind) && (!state.onlyMissing || !i.own)).map((i) => i.key);
      if (!keys.length) { ctx.toast(T('settings-studio.bechhe_neoya_sobokichhui_itimodh'), 'ok'); return; }
      state.keys = keys;
      state.index = 0;
      ctx.rerender();
    },
  });
  return h('div', { class: 'panels studio' },
    h('div', { class: 'editor-head' }, h('a', { class: 'btn btn-small', href: '#voices' }, icon('chevronLeft', { size: 18 }), h('span', {}, T('settings-studio.konth'))), h('h2', {}, T('settings-studio.borner_konth_studio'))),
    section(T('settings-studio.ki_ki_rekord_koroben'), T('settings-studio.borner_nam_ek_bosay'),
      h('div', { class: 'check-chips' }, choose),
      h('label', { class: 'field toggle-field' }, h('span', { class: 'toggle-text' }, h('span', { class: 'field-label' }, T('settings-studio.shudhu_jegulo_ekhonoo_nijer')), h('small', {}, T('settings-studio.bondh_korole_ager_rekordingo'))), missing, h('span', { class: 'switch', 'aria-hidden': 'true' })),
      h('div', { class: 'btn-row' }, start)),
    section(T('settings-studio.bhalo_rekordingyer_jony'), null,
      h('ul', { class: 'tips' },
        h('li', {}, T('settings-studio.chupochap_ghore_bosun_pakha')),
        h('li', {}, T('settings-studio.phonoti_mukh_theke_ek')),
        h('li', {}, T('settings-studio.dhire_sposht_hasimukhe_bolun')),
        h('li', {}, T('settings-studio.ekobare_na_parole_somosya')),
        h('li', {}, T('settings-studio.sheshe_byakoap_nin_jate')))));
}

function session(ctx) {
  const all = new Map(studioItems(ctx.model, ctx.clips, ctx.ui).map((i) => [i.key, i]));
  const keys = state.keys.filter((k) => all.has(k));
  if (state.index >= keys.length) return finished(ctx, keys.map((k) => all.get(k)));
  const item = all.get(keys[state.index]);
  const status = h('p', { class: 'inline-status', role: 'status' });
  const meter = h('span', { class: 'meter meter-big' }, h('i'));
  const go = (delta) => { state.index = Math.max(0, Math.min(keys.length, state.index + delta)); ctx.rerender(); };
  const recBtn = button(T('settings-studio.rekord'), { iconName: 'record', primary: true, onClick: () => toggle() });
  recBtn.classList.add('studio-rec');

  async function toggle() {
    if (state.recording) { state.recording.stop(); return; }
    ctx.audio.cancel();
    let rec;
    try {
      rec = await startRecording({
        maxMs: item.kind === 'word' || item.kind === 'number' ? 5000 : 4000,
        stopOnSilence: true,
        onLevel: (v) => meter.style.setProperty('--level', v.toFixed(2)),
      });
    } catch (err) { status.textContent = err?.code === 'mic-denied' ? `${errorText(err)} ${micHelp()}` : errorText(err); return; }
    state.recording = rec;
    card.classList.add('recording');
    recBtn.lastChild.textContent = T('settings-studio.thamai');
    status.textContent = T('settings-studio.bolun');
    try {
      const blob = await rec.result;
      status.textContent = T('settings-studio.rakha_hochchhe');
      await saveItem(ctx, item, blob);
      state.recording = null;
      if (state.autoNext) { await ctx.audio.preview(blob); go(1); } else ctx.rerender();
    } catch (err) {
      state.recording = null;
      card.classList.remove('recording');
      recBtn.lastChild.textContent = T('settings-studio.rekord');
      status.textContent = err?.code === 'cancelled' ? '' : errorText(err);
    }
  }

  const auto = h('input', { type: 'checkbox', class: 'switch-input', checked: state.autoNext });
  auto.addEventListener('change', () => { state.autoNext = auto.checked; });
  const card = h('div', { class: ['studio-card', item.own && 'is-own'] },
    h('div', { class: 'studio-meta' },
      h('span', { class: 'tag' }, item.hint),
      item.own ? h('span', { class: 'tag tag-own' }, T('settings-studio.nijer_konth_achhe')) : h('span', { class: 'tag tag-warn' }, T('settings-studio.stok_konth'))),
    item.picture ? h('div', { class: 'studio-pic' }, pictureNode(item.picture, { alt: '' })) : null,
    h('p', { class: 'studio-text', lang: 'bn' }, item.text),
    meter,
    h('div', { class: 'btn-row studio-actions' },
      button(T('settings-studio.shuni'), { iconName: 'play', onClick: () => ctx.audio.preview(item.source, item.text) }),
      recBtn,
      button(T('settings-studio.bad_dii'), { iconName: 'chevronRight', onClick: () => go(1) })),
    status);
  const onKey = (e) => {
    if (!document.body.contains(card)) { document.removeEventListener('keydown', onKey); return; }
    if (e.target.closest('input, textarea')) return;
    if (e.key === ' ') { e.preventDefault(); toggle(); }
    else if (e.key === 'ArrowRight' && !state.recording) go(1);
    else if (e.key === 'ArrowLeft' && !state.recording) go(-1);
  };
  document.addEventListener('keydown', onKey);
  const pct = Math.round((state.index / keys.length) * 100);
  return h('div', { class: 'panels studio' },
    h('div', { class: 'editor-head' },
      h('a', { class: 'btn btn-small', href: '#voices' }, icon('chevronLeft', { size: 18 }), h('span', {}, T('settings-studio.konth'))),
      h('h2', {}, T('settings-studio.borner_konth_studio')),
      button(T('settings-studio.thami'), { small: true, onClick: () => { state.keys = null; ctx.rerender(); } })),
    h('div', { class: 'studio-progress', role: 'progressbar', 'aria-valuemin': '0', 'aria-valuemax': String(keys.length), 'aria-valuenow': String(state.index) },
      h('span', {}, `${bn(state.index + 1)} / ${bn(keys.length)}`), h('span', { class: 'bar' }, h('i', { style: { width: `${pct}%` } }))),
    card,
    h('div', { class: 'btn-row studio-nav' },
      button(T('settings-studio.agerota'), { iconName: 'chevronLeft', small: true, disabled: state.index === 0, onClick: () => go(-1) }),
      h('label', { class: 'field toggle-field studio-auto' }, h('span', { class: 'toggle-text' }, h('span', { class: 'field-label' }, T('settings-studio.rekorder_por_nije_thekei'))), auto, h('span', { class: 'switch', 'aria-hidden': 'true' }))),
    h('p', { class: 'field-help' }, T('settings-studio.kiborde_spes_chapole_rekord')));
}

function finished(ctx, items) {
  const own = items.filter((i) => i.own).length;
  return h('div', { class: 'panels studio' },
    section(T('settings-studio.shesh_holo'), T('settings-studio.tir_modhye_ti_ekhon', { count: bn(items.length), own: bn(own) }),
      h('div', { class: 'btn-row' },
        h('a', { class: 'btn btn-primary', href: '#backup' }, icon('download', { size: 20 }), h('span', {}, T('settings-studio.byakoap_nii'))),
        button(T('settings-studio.abar_dekhi'), { iconName: 'again', onClick: () => { state.index = 0; ctx.rerender(); } }),
        button(T('settings-studio.studio_bondh_kori'), { onClick: () => { state.keys = null; location.hash = '#voices'; } })),
      h('p', { class: 'field-help' }, T('settings-studio.ei_konthoke_oyaper_stok'))));
}

export function renderStudio(ctx) {
  return state.keys ? session(ctx) : setup(ctx);
}
