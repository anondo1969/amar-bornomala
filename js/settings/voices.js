// "কণ্ঠ": every voice in the app, in folding sections: letters (the letter studio), words and
// numbers (recorded in the card section), spelling (nothing to record), the spelling signs,
// the right and wrong answers' words, the end of a game, the other game sentences, the name.
import { h } from '../dom.js';
import { UI_CLIPS, SIGN_CLIPS, NAME_CLIP, NAME_STOCK, DEFAULT_BRANDING, cleanSentence } from '../settings-schema.js';
import { GROUPS, SIGN_GLYPHS, signGlyph } from '../spelling.js';
import { spellingParts, spellingTextOf } from '../bn.js';
import { audioRow, toggleRow, button, bn } from './ui.js';
import { renderStudio } from './studio.js';
import { icon } from '../icons.js';

import { T } from '../text.js';
const WHERE = {
  'listen-touch': T('settings-voices.shonar_khelar_shurute_bole'),
  count: T('settings-voices.gonar_khelar_shurute_bole'),
  spell: T('settings-voices.chhobi_shobd_khelar_shurute'),
  'well-done': T('settings-voices.khela_sheshe_bole_shesher'),
  'try-again': T('settings-voices.bhul_uttore_bole_proshner'),
  again: T('settings-voices.abar_shuni_chapole_bole'),
};

/** One game sentence: its words, as the games show them, and its voice. */
function sentenceRow(ctx, { key, text, stockText, changed, where, stock, save }) {
  const own = !!ctx.clips[key];
  const input = h('input', { type: 'text', class: 'text-input sentence-input', lang: 'bn', maxlength: '80', value: text, 'aria-label': T('settings-voices.khelay_je_lekha_dekhabe') });
  const saveText = async () => {
    const t = cleanSentence(input.value);
    if (!t) { ctx.toast(T('settings-voices.banglay_80_okshorer_modhye'), 'error'); input.focus(); return; }
    if (t === text) { ctx.toast(T('settings-voices.lekha_ager_motoi_achhe')); return; }
    await save(t === stockText ? null : t);
    await ctx.refresh();
    if (t === stockText) ctx.toast(T('settings-voices.mul_lekha_phirechhe'));
    else ctx.toast(own ? T('settings-voices.lekha_rakha_holo_konthotio') : T('settings-voices.lekha_rakha_holo_notun'));
  };
  input.addEventListener('keydown', (e) => { if (e.key === 'Enter') saveText(); });
  const back = async () => { await save(null); await ctx.refresh(); ctx.toast(T('settings-voices.mul_lekha_phirechhe')); };
  return h('div', { class: ['sentence', changed && 'is-changed'] },
    h('div', { class: 'sentence-head' },
      h('small', { class: 'sentence-where' }, where),
      changed ? h('span', { class: 'tag tag-own' }, T('settings-voices.lekha_bodolano')) : null,
      changed && !own ? h('span', { class: 'tag tag-warn' }, T('settings-voices.notun_lekhar_rekording_nei')) : null),
    h('div', { class: 'sentence-edit' }, input,
      button(T('settings-voices.lekha_rakhi'), { iconName: 'check', small: true, primary: true, onClick: saveText }),
      changed ? button(T('settings-voices.mul_lekha'), { iconName: 'reset', small: true, onClick: back }) : null),
    changed ? h('small', { class: 'field-help' }, T('settings-voices.mul_lekha_2', { stockText })) : null,
    audioRow(ctx, {
      label: T('settings-voices.konth'), own,
      play: () => ctx.audio.preview(own ? ctx.clips[key] : changed ? null : stock, text),
      save: async (blob) => { await ctx.store.setClip(key, blob); await ctx.refresh(); },
      reset: async () => { await ctx.store.setClip(key, null); await ctx.refresh(); },
    }));
}

// which sections are open: kept across the page's refreshes after every save
const OPEN = new Set(['letters']);

/** A section that folds: its title, how much is in the family's own voice, and its content. */
function group(key, title, status, lead, ...content) {
  const d = h('details', { class: 'voice-group', dataset: { group: key }, open: OPEN.has(key) || null },
    h('summary', {}, h('span', { class: 'voice-group-title' }, title), status ? h('span', { class: 'voice-group-status' }, status) : null),
    h('div', { class: 'voice-group-body' }, lead ? h('p', { class: 'section-lead' }, lead) : null, ...content));
  d.addEventListener('toggle', () => { if (d.open) OPEN.add(key); else OPEN.delete(key); });
  return d;
}
const ownOf = (done, total) => T('settings-voices.nijer_konthe', { done: bn(done), total: bn(total) });

/** One of the game's word lists (right, wrong, end of game): each item's words and its voice. */
function listRows(ctx, list, where) {
  return h('div', { class: 'sentence-list' }, (ctx.ui[list] || []).map((p) => sentenceRow(ctx, {
    key: p.id, text: p.text, stockText: p.stockText, changed: p.changed, where, stock: p.audio,
    save: (t) => ctx.store.saveUiText({ [list]: { [p.id]: t } }),
  })));
}

export function renderVoices(ctx, arg) {
  if (arg === 'studio') return renderStudio(ctx);
  const signRow = (key, def) => audioRow(ctx, {
    label: def.label,
    hint: SIGN_GLYPHS[def.key] ? h('span', { class: 'hint-glyph' }, T('settings-voices.chihn'), signGlyph(def.key)) : def.group === 'punct' ? T('settings-voices.chihn_2', { sign: def.sign }) : (def.group === 'connector' ? T('settings-voices.songjog') : ''),
    own: !!ctx.clips[key],
    play: () => ctx.audio.preview(ctx.clips[key] || def.stock, def.speak || def.label),
    save: async (blob) => { await ctx.store.setClip(key, blob); await ctx.refresh(); },
    reset: async () => { await ctx.store.setClip(key, null); await ctx.refresh(); },
  });
  const m = ctx.model;
  const letters = m.letters;
  const words = letters.flatMap((c) => c.allWords.filter((w) => w.word));
  const signs = Object.keys(SIGN_CLIPS);
  const countOwn = (items) => items.filter((p) => ctx.clips[p.id]).length;
  const PROMPTS_IN_USE = ['listen-touch', 'spell', 'count', 'again'];
  return h('div', { class: 'panels voices-page' },
    h('p', { class: 'voices-intro' }, T('settings-voices.je_bhagoti_bodolate_chan')),
    group('letters', T('settings-voices.borner_konth'), ownOf(letters.filter((c) => c.ownLetterVoice).length, letters.length),
      T('settings-voices.50ti_borner_nam_nijer'),
      h('a', { class: 'btn btn-primary btn-big', href: '#voices/studio' }, icon('mic', { size: 22 }), h('span', {}, T('settings-voices.borner_konth_studio_khuli')))),
    group('words', T('settings-voices.shobd_ar_songkhyar_konth'), ownOf(words.filter((w) => w.ownVoice).length, words.length),
      T('settings-voices.shobder_konth_rekord_korun'),
      h('a', { class: 'btn btn-primary', href: '#cards' }, icon('cards', { size: 20 }), h('span', {}, T('settings-voices.kard_bhage_jai'))),
      deviceVoice(ctx)),
    group('spelling', T('settings-voices.banan'), null,
      T('settings-voices.banan_alada_kore_rekord'),
      ...spellingSwitches(ctx)),
    group('signs', T('settings-voices.bananer_chihn'), ownOf(signs.filter((k) => ctx.clips[k]).length, signs.length),
      T('settings-voices.kar_hosont_phola_reph'),
      ...signGroups(signRow)),
    group('right', T('settings-voices.thik_uttorer_shobd'), ownOf(countOwn(ctx.ui.right || []), (ctx.ui.right || []).length),
      T('settings-voices.protiti_thik_uttore_egulor'),
      listRows(ctx, 'right', T('settings-voices.thik_uttore_elomelo_krome'))),
    group('wrong', T('settings-voices.bhul_uttorer_kotha'), ownOf(countOwn(ctx.ui.wrong || []), (ctx.ui.wrong || []).length),
      T('settings-voices.bhul_uttore_egulor_ekoti'),
      listRows(ctx, 'wrong', T('settings-voices.bhul_uttore_elomelo_krome'))),
    group('praise', T('settings-voices.khela_shesher_kotha'), ownOf(countOwn(ctx.ui.praise || []), (ctx.ui.praise || []).length),
      T('settings-voices.khela_shesh_hole_egulor'),
      listRows(ctx, 'praise', T('settings-voices.khela_sheshe_elomelo_krome'))),
    group('prompts', T('settings-voices.khelar_ony_kotha'), ownOf(PROMPTS_IN_USE.filter((k) => ctx.clips[k]).length, PROMPTS_IN_USE.length),
      T('settings-voices.khelar_shurute_ar_abar'),
      h('div', { class: 'sentence-list' }, PROMPTS_IN_USE.map((key) => sentenceRow(ctx, {
        key, text: ctx.ui.prompts[key], stockText: ctx.ui.stockPrompts[key], changed: ctx.ui.changed[key],
        where: WHERE[key], stock: UI_CLIPS[key].stock, save: (t) => ctx.store.saveUiText({ prompts: { [key]: t } }),
      })))),
    group('name', T('settings-voices.oyaper_nam'), ctx.clips[NAME_CLIP] ? T('settings-voices.nijer_konthe_2') : null,
      T('settings-voices.logo_ba_nam_chhule'),
      audioRow(ctx, {
        label: ctx.branding.title, own: !!ctx.clips[NAME_CLIP],
        play: () => ctx.audio.preview(ctx.clips[NAME_CLIP] || (ctx.branding.title === DEFAULT_BRANDING.title ? NAME_STOCK : null), ctx.branding.title),
        save: async (blob) => { await ctx.store.setClip(NAME_CLIP, blob); await ctx.refresh(); },
        reset: async () => { await ctx.store.setClip(NAME_CLIP, null); await ctx.refresh(); },
      })));
}

/** The device's own Bangla voice for words and numbers without a recording, and which voice this device has. */
function deviceVoice(ctx) {
  const found = h('small', { class: 'field-help voice-status' }, T('settings-voices.ei_dibhaise_bangla_konth'));
  ctx.audio.findVoice().then((v) => { found.textContent = v ? T('settings-voices.paoya_gechhe', { name: v.name }) : T('settings-voices.ei_dibhaise_kono_bangla'); });
  return h('div', { class: 'field' },
    toggleRow({
      label: T('settings-voices.konth_chhara_shobde_dibhaiser'), help: T('settings-voices.je_shobder_rekording_nei'), checked: ctx.settings.speechFallback,
      onChange: async (v) => { await ctx.store.saveSettings({ speechFallback: v }); await ctx.refresh(true); ctx.toast(T('settings-voices.rakha_holo')); },
    }),
    found);
}

/** The spelling switches and words to try. */
function spellingSwitches(ctx) {
  const nameOf = (v) => ctx.model.letterByChar.get(v)?.name || v;
  const spokenOf = (k) => SIGN_CLIPS[`sign-${k}`]?.speak || SIGN_CLIPS[`sign-${k}`]?.label || k;   // as the app says them
  const example = (on) => spellingTextOf(spellingParts(T('settings-voices.klant'), { connectors: on }), nameOf, spokenOf);
  const tryWords = [T('settings-voices.kola'), T('settings-voices.nodi'), T('settings-voices.byang'), T('settings-voices.injin'), T('settings-voices.klant'), T('settings-voices.korm')].map((text) => {
    const word = ctx.model.letters.flatMap((c) => c.allWords).find((w) => w.word === text)
      || { word: text, ownSpelling: false, spelling: null };
    return button(text, { iconName: 'speaker', small: true, onClick: () => ctx.audio.playSpelling(word, ctx.model) });
  });
  return [
    toggleRow({
      label: T('settings-voices.banane_amar_rekord_kora'),
      help: T('settings-voices.chalu_thakole_kono_shobde'),
      checked: ctx.settings.ownPartsInSpelling !== false,
      onChange: async (v) => { await ctx.store.saveSettings({ ownPartsInSpelling: v }); await ctx.refresh(true); ctx.toast(T('settings-voices.rakha_holo')); },
    }),
    toggleRow({
      label: T('settings-voices.banane_songjog_byobohar_kori'), checked: ctx.settings.spellConnectors !== false,
      help: T('settings-voices.chalu_bondh_phola_reph', { on: example(true), off: example(false) }),
      onChange: async (v) => { await ctx.store.saveSettings({ spellConnectors: v }); await ctx.refresh(true); ctx.toast(T('settings-voices.rakha_holo')); },
    }),
    h('div', { class: 'btn-row try-spelling' }, h('span', { class: 'field-label' }, T('settings-voices.shune_dekhi')), tryWords),
  ];
}

/** The sign rows, grouped as কার, হসন্ত, ফলা, রেফ, সংযোগ, বিরামচিহ্ন. */
function signGroups(signRow) {
  return GROUPS.map(([g, title]) => {
    const rows = Object.entries(SIGN_CLIPS).filter(([, d]) => d.group === g);
    return rows.length ? h('div', { class: 'sign-group' }, h('h3', { class: 'sign-group-title' }, title),
      h('div', { class: 'audio-list' }, rows.map(([k, d]) => signRow(k, d)))) : null;
  });
}
