// "খেলা": the game rules, and at the bottom how often each game was played (counted on this device only).
// (What the slate shows is under "স্লেট", the device voice under "কণ্ঠ".)
import { h } from '../dom.js';
import { section, choiceRow, toggleRow, bn } from './ui.js';

import { T } from '../text.js';
const TYPE_NAMES = { letter: T('settings-games.shune_born_khuji'), spelling: T('settings-games.chhobi_shobd_milai'), number: T('settings-games.shune_songkhya_khuji'), mixed: T('settings-games.born_songkhya_milai'), count: T('settings-games.chhobite_gune_songkhya_melai') };

export function renderGames(ctx) {
  const s = ctx.settings;
  const save = async (patch) => { await ctx.store.saveSettings(patch); await ctx.refresh(true); ctx.toast(T('settings-games.rakha_holo')); };
  const tallyRows = h('tbody');
  ctx.store.getTallies().then((t) => {
    for (const [type, name] of Object.entries(TYPE_NAMES)) {
      const r = t[type] || { rounds: 0, questions: 0, hints: 0 };
      tallyRows.append(h('tr', {}, h('th', { scope: 'row' }, name), h('td', {}, bn(r.rounds)), h('td', {}, bn(r.questions)), h('td', {}, bn(r.hints))));
    }
  });
  return h('div', { class: 'panels' },
    section(T('settings-games.khelar_niyom'), T('settings-games.sboroborner_khelay_shurutei'),
      // letter games: the vowels' hard groups and the consonant levels ১–৯ (the final level always has five)
      choiceRow({ label: T('settings-games.borner_khelay_koyoti_tail'), help: T('settings-games.sboroborner_kothin_khelay_ar'), name: 'letterChoices', value: s.letterChoices, options: [3, 4, 5, 6].map((n) => [n, bn(n)]), onChange: (v) => save({ letterChoices: v }) }),
      // the mixed letter and number game (the number games take their tiles from the level)
      choiceRow({ label: T('settings-games.born_songkhyar_khelay_koyoti_tail'), help: T('settings-games.shudhu_shune_born_songkhya'), name: 'choices', value: s.choices, options: [3, 4, 6].map((n) => [n, bn(n)]), onChange: (v) => save({ choices: v }) }),
      choiceRow({ label: T('settings-games.proti_khelay_proshn'), help: T('settings-games.shune_born_khuji_shune_songkhya'), name: 'roundLength', value: s.roundLength, options: [5, 10, 15].map((n) => [n, bn(n)]), onChange: (v) => save({ roundLength: v }) }),
      choiceRow({ label: T('settings-games.chhobi_shobd_khelay_proshn'), help: T('settings-games.chhobi_shobd_milai_sob_stor'), name: 'spellingRoundLength', value: s.spellingRoundLength, options: [3, 5, 8].map((n) => [n, bn(n)]), onChange: (v) => save({ spellingRoundLength: v }) }),
      toggleRow({ label: T('settings-games.khelay_ony_kardoguloo'), help: T('settings-games.bondh_thakole_khelay_protiti'), checked: s.gamesAllCards, onChange: (v) => save({ gamesAllCards: v }) }),
      toggleRow({ label: T('settings-games.bhul_tail_golapi_thake'), help: T('settings-games.chalu_chhotoder_jony_sohoj'), checked: s.wrongStaysPink !== false, onChange: (v) => save({ wrongStaysPink: v }) }),
      toggleRow({ label: T('settings-games.dubar_bhul_hole_thik'), help: T('settings-games.chalu_chhotoder_jony_sohoj_2'), checked: s.hintGlow !== false, onChange: (v) => save({ hintGlow: v }) }),
      toggleRow({ label: T('settings-games.bhul_hole_chhobi_diye'), help: T('settings-games.chalu_chhotoder_jony_sohoj_3'), checked: s.hintPicture !== false, onChange: (v) => save({ hintPicture: v }) }),
      toggleRow({ label: T('settings-games.churanto_storer_kachhakachhi'), help: T('settings-games.chalu_thakle_j_y'), checked: s.soundAlikeDistractors, onChange: (v) => save({ soundAlikeDistractors: v }) })),
    section(T('settings-games.kotobar_khela_holo'), T('settings-games.shudhu_ei_dibhaise_gona'),
      h('div', { class: 'table-wrap' }, h('table', { class: 'tally' },
        h('thead', {}, h('tr', {}, h('th', {}, T('settings-games.khela')), h('th', {}, T('settings-games.bar')), h('th', {}, T('settings-games.proshn')), h('th', {}, T('settings-games.sahajy')))),
        tallyRows))));
}
