// "সাজাই": the app's Bangla name and main picture, and how big they are.
import { h, blobUrl } from '../dom.js';
import { icon } from '../icons.js';
import { cleanTitle } from '../bn.js';
import { section, button, photoPicker, audioRow, SECTIONS } from './ui.js';

import { T } from '../text.js';
// কীভাবে সাজাবেন: the steps, each with its picture. A step done in another section links there (the
// fourth item: that section's address); the first two are done on this page, so they link nowhere.
const GUIDE = [
  ['custom-title.svg', T('settings-identity.bangla_nam_din'), T('settings-identity.nicher_ghore_nam_likhe')],
  ['custom-photo.svg', T('settings-identity.mul_chhobi_din'), T('settings-identity.kyamera_ba_gyalari_theke')],
  ['custom-card.svg', T('settings-identity.kard_bodolan'), T('settings-identity.kard_bhage_shobd_chhobi'), 'cards'],
  ['rhymes.svg', T('settings-identity.chhoray_chhobi_ar_konth'), T('settings-identity.chhora_menute_protiti_ongshe'), 'rhymes'],
  ['record-browser.svg', T('settings-identity.ekhanei_rekord'), T('settings-identity.rekord_chapun_maikrophoner_onumo'), 'voices'],
  ['slate.svg', T('settings-identity.slet_sajan'), T('settings-identity.slet_menute_borner_shobder_map'), 'slate'],
  ['games.svg', T('settings-identity.khelar_niyom_bachhun'), T('settings-identity.khela_menute_tail_proshn'), 'games'],
  ['backup-bundle.svg', T('settings-identity.ek_phaile_byakoap'), T('settings-identity.sob_bodol_ekoti_zip'), 'backup'],
  ['restore-bundle.svg', T('settings-identity.notun_phone_phiriye_anun'), T('settings-identity.ekoi_zip_bechhe_nilei'), 'backup'],   // restoring is in ব্যাকআপ too
];

/** One step of the guide. A step done in another section is a link to it, with that section's icon and
 *  name at its foot, as in the side menu. */
function guideStep([img, title, text, to]) {
  const body = [h('img', { src: `assets/guide/${img}`, alt: '', loading: 'lazy' }), h('strong', {}, title), h('span', {}, text)];
  const target = to && SECTIONS.find((s) => s.key === to);
  if (!target) return h('li', {}, body);
  return h('li', { class: 'guide-linked' }, h('a', { href: `#${target.key}` }, body,
    h('span', { class: 'guide-go' }, icon(target.icon, { size: 16 }), h('span', {}, target.label), icon('chevronRight', { size: 16 }))));
}

export function renderIdentity(ctx) {
  const b = ctx.branding;
  const previewImg = h('img', { src: b.imageBlob ? blobUrl(b.imageBlob) : b.imagePath, alt: '' });
  const previewTitle = h('span', { class: 'brand-title', lang: 'bn' }, b.title);
  const preview = h('div', { class: 'brand-preview' }, h('span', { class: 'brand-frame' }, previewImg), previewTitle);

  const input = h('input', { type: 'text', class: 'text-input', lang: 'bn', maxlength: '40', autocomplete: 'off', value: b.title, 'aria-label': T('settings-identity.oyaper_bangla_nam') });
  const warn = h('p', { class: 'note-box name-warning', role: 'status' });
  const checkLength = (title) => {
    const long = !!title && !titleFits(title);
    warn.hidden = !long;
    warn.textContent = long ? T('settings-identity.namoti_lomba_chhot_phone') : '';
    return !long;
  };
  checkLength(b.title);
  input.addEventListener('input', () => { previewTitle.textContent = input.value || b.title; checkLength(input.value.trim()); });
  const saveTitle = async () => {
    const title = cleanTitle(input.value);
    if (!title) { ctx.toast(T('settings-identity.shudhu_bangla_okshore_40'), 'error'); input.focus(); return; }
    await ctx.store.saveBranding({ title });
    await ctx.refresh();
    if (titleFits(title)) ctx.toast(T('settings-identity.namoti_rakha_holo'));
    else ctx.toast(T('settings-identity.namoti_rakha_holo_tobe'), 'error');
  };
  input.addEventListener('keydown', (e) => { if (e.key === 'Enter') saveTitle(); });

  return h('div', { class: 'panels' },
    section(T('settings-identity.oyaper_nam_o_mul'), T('settings-identity.shishur_patar_upore_je'),
      h('div', { class: 'split' },
        h('div', { class: 'preview-box' }, h('small', { class: 'kicker' }, T('settings-identity.shishur_patay_emon_dekhabe')), preview),
        h('div', { class: 'fields' },
          h('label', { class: 'field' }, h('span', { class: 'field-label' }, T('settings-identity.bangla_nam')), input),
          warn,
          h('div', { class: 'btn-row' },
            button(T('settings-identity.namoti_rakhi'), { iconName: 'check', primary: true, onClick: saveTitle }),
            button(T('settings-identity.amar_bornomala'), { iconName: 'reset', onClick: async () => { await ctx.store.saveBranding({ title: null }); await ctx.refresh(); ctx.toast(T('settings-identity.mul_nam_phirechhe')); } })),
          h('div', { class: 'field' }, h('span', { class: 'field-label' }, T('settings-identity.nam_bolar_konth')),
            audioRow(ctx, {
              label: b.title, hint: T('settings-identity.logo_ba_nam_chhule'), own: !!ctx.clips['app-name'],
              play: () => ctx.audio.playName(b.title),
              save: async (blob) => { await ctx.store.setClip('app-name', blob); await ctx.refresh(); },
              reset: async () => { await ctx.store.setClip('app-name', null); await ctx.refresh(); },
            }),
            h('small', { class: 'field-help' }, T('settings-identity.rekord_na_thakole_mul'))),
          h('div', { class: 'field' }, h('span', { class: 'field-label' }, T('settings-identity.mul_chhobi')),
            photoPicker(ctx, {
              own: !!b.imageBlob, selfie: true,
              save: async (blob) => { await ctx.store.saveBranding({ imageBlob: blob }); await ctx.refresh(); },
              reset: async () => { await ctx.store.saveBranding({ imageBlob: null }); await ctx.refresh(); },
            })),
          ))),
    section(T('settings-identity.kibhabe_sajaben'), T('settings-identity.chhoyoti_chhot_dhap_sobokichhu'),
      h('ol', { class: 'guide' }, GUIDE.map(guideStep))));
}

/**
 * Whether a name fits the top bar of a small phone. Measured, not counted: the bar leaves
 * about 8.5 times the name's font size for the name on every phone (measured at 360, 390
 * and 412 px wide), so the check works for any font and screen.
 */
function titleFits(title) {
  try {
    const ctx = document.createElement('canvas').getContext('2d');
    ctx.font = `700 100px ${getComputedStyle(document.body).fontFamily}`;
    return ctx.measureText(title).width / 100 <= 8.4;
  } catch { return true; }
}
