// "স্লেট": the child's slate (বর্ণমালার স্লেট): first what it shows (a letter's other cards,
// English digits, the lock on the settings button), then its sizes. The picture always takes
// the most room it can (the full card width on phones, the free height on tablets and desktops);
// the letter and the word can be made bigger or smaller, the rhymes' text too (ছড়ার লেখার মাপ,
// with the first verse as its preview); the tiles in the menu and the games too. Above all of it, and in
// no other section, the slate at a glance.
import { h } from '../dom.js';
import { DEFAULT_SETTINGS, SETTING_RULES, appearanceVars } from '../settings-schema.js';
import { pictureNode, glyphNode } from '../picture.js';
import { highlightBlocks, splitWrittenBlocks } from '../bn.js';
import { section, button, rangeRow, choiceRow, toggleRow, miniCard } from './ui.js';
import { versePreview } from './rhymes.js';

import { T } from '../text.js';

// The slate at a glance: the picture of the slate with its numbered notes (scripts/make_app_tour.py), and on a
// phone the upright one, as on the welcome page. A tap opens the slate. That script writes the two pictures'
// sizes here when it draws them anew, so the section keeps their room while they load.
const TOUR = { wide: [1700, 2092], phone: [988, 4644] };

function slateAtAGlance() {
  const img = h('img', { width: TOUR.wide[0], height: TOUR.wide[1], decoding: 'async', alt: T('first-launch.app_tour_alt') });
  const picture = h('picture', {},
    h('source', { media: '(max-width: 700px)', srcset: 'assets/guide/app-tour-phone.svg', width: TOUR.phone[0], height: TOUR.phone[1] }), img);
  img.src = 'assets/guide/app-tour.svg';         // only once inside its <picture>: a phone then fetches only the upright one
  return h('a', { class: 'app-tour', href: 'app.html' }, picture);
}

export function renderSlate(ctx) {
  let draft = { ...ctx.settings };
  const aam = ctx.model.cards.get('v02');
  const w = aam.main;
  const preview = miniCard(glyphNode(aam.letter), pictureNode(w.picture, { alt: '' }),
    highlightBlocks(w.word || '', aam.letter).map((b) => h('span', { class: b.hit ? 'hit' : null }, b.text)));
  const verse = ctx.model.rhymes?.[0]?.verses[0];                 // the rhymes' text size: shown only when there are rhymes
  const versePic = verse ? versePreview(verse) : null;
  // Big sizes cut long words with "…" on small phones. Measured with every word of the app on a
  // 360 px phone: the first word is cut once the letter's and the word's percentages add up to 250
  // (a bigger letter narrows the card, so it counts too). The example is the family's longest word.
  const longest = ctx.model.letters.flatMap((c) => c.allWords.map((x) => x.word).filter(Boolean))
    .sort((a, b) => splitWrittenBlocks(b).length - splitWrittenBlocks(a).length)[0] || T('settings-slate.thelagari');
  const blocks = splitWrittenBlocks(longest);
  const cutLook = `${blocks.slice(0, Math.max(1, Math.ceil(blocks.length / 2))).join('')}…`;
  const warn = h('div', { class: 'note-box size-warning', role: 'status' },
    h('p', {}, T('settings-slate.et_bor_mape_chhot')),
    h('p', { class: 'cut-example', lang: 'bn' }, h('span', { class: 'cut-full' }, longest), h('span', { class: 'cut-arrow' }, ' → '), h('span', { class: 'cut-look' }, cutLook)),
    h('p', {}, T('settings-slate.thik_kora_sohoj_shobder')));
  const paint = () => {
    for (const box of [preview, versePic].filter(Boolean)) {
      for (const [k, v] of Object.entries(appearanceVars(draft, ctx.branding))) box.style.setProperty(k, v);
    }
    warn.hidden = (draft.letterScale ?? 100) + (draft.wordScale ?? 100) < 250;
  };
  paint();
  const save = async (patch) => { draft = { ...draft, ...patch }; paint(); await ctx.store.saveSettings(patch); await ctx.refresh(true); ctx.toast(T('settings-slate.map_rakha_holo')); };
  const slider = (key, label) => rangeRow({
    label, value: draft[key], ...SETTING_RULES[key], unit: '%',
    onInput: (v) => { draft = { ...draft, [key]: v }; paint(); },
    onChange: (v) => save({ [key]: v }),
  });
  const scale = rangeRow({ label: T('settings-slate.nijer_map'), value: draft.displayScale, ...SETTING_RULES.displayScale, unit: '%', onChange: (v) => save({ displayScale: v }) });
  // in "auto" the size follows the screen: the slider is shown but cannot be moved
  const setMode = (mode) => {
    const custom = mode === 'custom';
    scale.classList.toggle('muted', !custom);
    for (const el of scale.querySelectorAll('input, button')) el.disabled = !custom;
  };
  setMode(draft.displayMode);
  const s = ctx.settings;
  const keep = async (patch) => { await ctx.store.saveSettings(patch); await ctx.refresh(true); ctx.toast(T('settings-slate.rakha_holo')); };
  return h('div', { class: 'panels' },
    slateAtAGlance(),
    section(T('settings-slate.shishur_pata'), null,
      toggleRow({ label: T('settings-slate.mul_patay_ekoi_borner'), help: T('settings-slate.chalu_thakole_karde_ekoti'), checked: s.mainOtherCards !== false, onChange: (v) => keep({ mainOtherCards: v }) }),
      toggleRow({ label: T('settings-slate.bangla_songkhyar_niche_ingreji'), help: T('settings-slate.jemon_14_er_niche'), checked: s.englishDigits, onChange: (v) => keep({ englishDigits: v }) }),
      toggleRow({ label: T('settings-slate.setings_batone_tala'), help: T('settings-slate.chalu_thakole_setings_khulote'), checked: s.settingsLock, onChange: (v) => keep({ settingsLock: v }) }),
      toggleRow({ label: T('settings-slate.menu_batone_tala'), help: T('settings-slate.chalu_thakole_menu_khulote'), checked: s.menuLock, onChange: (v) => keep({ menuLock: v }) })),
    section(T('settings-slate.karder_lekha'), T('settings-slate.chhobi_sobosomoy_jotota_sombhob'),
      h('div', { class: 'split' },
        h('div', { class: 'preview-box preview-slate' }, h('small', { class: 'kicker' }, T('settings-slate.pribhiu')), preview),
        h('div', { class: 'fields' },
          slider('letterScale', T('settings-slate.bor_born')),
          slider('wordScale', T('settings-slate.shobd')),
          warn,
          h('div', { class: 'btn-row' }, button(T('settings-slate.ager_mape_phiri'), {
            iconName: 'reset',
            onClick: async () => { await save({ letterScale: DEFAULT_SETTINGS.letterScale, wordScale: DEFAULT_SETTINGS.wordScale }); ctx.rerender(); },
          }))))),
    versePic ? section(T('settings-slate.chhorar_lekhar_map'), T('settings-slate.lekha_boro_ba_chhoto'),
      h('div', { class: 'split' },
        h('div', { class: 'preview-box preview-verse' }, h('small', { class: 'kicker' }, T('settings-slate.porokh_korun')), versePic),
        h('div', { class: 'fields' },
          slider('verseScale', T('settings-slate.lekhar_map')),
          h('div', { class: 'btn-row' }, button(T('settings-slate.ager_mape_phiri'), {
            iconName: 'reset',
            onClick: async () => { await save({ verseScale: DEFAULT_SETTINGS.verseScale }); ctx.rerender(); },
          }))))) : null,
    section(T('settings-slate.menu_ar_khelar_map'), T('settings-slate.sob_borner_menu_khelar'),
      choiceRow({
        label: T('settings-slate.porda'), name: 'displayMode', value: draft.displayMode,
        options: [['auto', T('settings-slate.oto_porda_onujayi')], ['custom', T('settings-slate.nijer_map')]],
        onChange: (v) => { setMode(v); save({ displayMode: v }); },
      }),
      scale));
}
