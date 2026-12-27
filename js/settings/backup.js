// "ব্যাকআপ": export and restore, persistent storage, erase. (How often each game was played is under "খেলা".)
import { h } from '../dom.js';
import { exportBackup, importBackup, cardIds } from '../backup.js';
import { cleanRestoredImage } from '../media.js';
import { errorText } from '../messages.js';
import { section, button, bn, ask, downloadBlob } from './ui.js';

import { T } from '../text.js';
const KB = (n) => (n < 1024 * 1024 ? `${bn(Math.max(1, Math.round(n / 1024)))} KB` : `${bn((n / 1024 / 1024).toFixed(1))} MB`);

export function renderBackup(ctx) {
  const status = h('p', { class: 'inline-status', role: 'status' });
  const shareSlot = h('span');
  const make = async () => {
    status.textContent = T('settings-backup.byakoap_toiri_hochchhe');
    try {
      const { blob, name } = await exportBackup(ctx.store);
      downloadBlob(blob, name);
      status.textContent = T('settings-backup.toiri_hoyechhe_nirapod_jayogay', { name, size: KB(blob.size) });
      const file = new File([blob], name, { type: 'application/zip' });
      if (navigator.canShare?.({ files: [file] })) {
        // Some browsers (Chrome on a computer, for one) say they can share a file and then refuse: the file is
        // saved again instead, and the line below says so. A share sheet closed by the person is not a refusal.
        const share = () => navigator.share({ files: [file], title: name }).catch((err) => {
          if (err?.name === 'AbortError') return;
          downloadBlob(blob, name);
          status.textContent = T('settings-backup.share_hoyni_download');
        });
        shareSlot.replaceChildren(button(T('settings-backup.sheyar_ba_sebh_kori'), { iconName: 'share', onClick: share }));
      }
    } catch (err) {
      status.textContent = errorText(err);
    }
  };
  const input = h('input', { type: 'file', accept: '.zip,application/zip', hidden: true });
  input.addEventListener('change', async () => {
    const file = input.files?.[0];
    input.value = '';
    if (!file) return;
    const mode = await ask(ctx.dialog, {
      title: T('settings-backup.byakoap_phiriye_ani'),
      text: T('settings-backup.sob_bodole_dii_ei'),
      options: [{ value: 'merge', label: T('settings-backup.mishiye_nii') }, { value: 'replace', label: T('settings-backup.sob_bodole_dii'), primary: true }],
    });
    if (!mode) return;
    status.textContent = T('settings-backup.byakoap_pora_hochchhe');
    try {
      const report = await importBackup(file, ctx.store, cardIds(ctx.stock), { mode, cleanImage: cleanRestoredImage });   // a verse's picture stays whole
      await ctx.refresh(true);
      const skipped = report.skipped.length ? T('settings-backup.ti_jinis_bad_gechhe', { count: bn(report.skipped.length) }) : '';
      ctx.toast(T('settings-backup.ti_kard_ar_ti', { cards: bn(report.cards), clips: bn(report.clips), skipped }));
      ctx.rerender();
    } catch (err) {
      status.textContent = errorText(err);
    }
  });

  const storageText = h('p', { class: 'field-help' }, T('settings-backup.jayogar_hisab_dekha_hochchhe'));
  const persistBtn = button(T('settings-backup.sthayi_songrokshon_chai'), { iconName: 'lock', small: true, onClick: async () => {
    const ok = await navigator.storage?.persist?.().catch(() => false);
    ctx.toast(ok ? T('settings-backup.braujar_sthayi_songrokshon_diyec') : T('settings-backup.braujar_ekhon_sthayi_songrokshon'), ok ? 'ok' : 'error');
    ctx.rerender();
  } });
  (async () => {
    const persisted = await navigator.storage?.persisted?.().catch(() => false);
    const est = await navigator.storage?.estimate?.().catch(() => null);
    storageText.textContent = `${persisted ? T('settings-backup.sthayi_songrokshon_chalu') : T('settings-backup.sthayi_songrokshon_ekhonoo_nishc')}${est?.usage ? T('settings-backup.ei_oyap_ekhon_pray', { usage: KB(est.usage) }) : ''}`;
    persistBtn.hidden = !!persisted;
  })();

  return h('div', { class: 'panels' },
    section(T('settings-backup.purn_byakoap'), T('settings-backup.nam_chhobi_shobd_sob'),
      h('div', { class: 'split' },
        h('img', { class: 'guide-art', src: 'assets/guide/backup-bundle.svg', alt: '' }),
        h('div', { class: 'fields' },
          h('div', { class: 'btn-row' }, button(T('settings-backup.purn_byakoap_banai'), { iconName: 'download', primary: true, onClick: make }), shareSlot),
          h('div', { class: 'btn-row' }, button(T('settings-backup.byakoap_theke_phiriye_ani'), { iconName: 'upload', onClick: () => input.click() }), input),
          status))),
    section(T('settings-backup.ei_dibhaise_jayoga'), T('settings-backup.braujar_kokhono_kokhono_purono'),
      storageText, h('div', { class: 'btn-row' }, persistBtn)),
    section(T('settings-backup.sob_muchhe_phela'), T('settings-backup.ei_dibhaiser_sob_nijer'),
      h('div', { class: 'btn-row' }, button(T('settings-backup.sob_byoktigot_bodol_muchhe'), {
        iconName: 'trash', danger: true,
        onClick: async () => {
          const ok = await ask(ctx.dialog, { title: T('settings-backup.sob_muchhe_pheloben'), text: T('settings-backup.eti_pherano_jabe_na'), options: [{ value: false, label: T('settings-backup.thak') }, { value: true, label: T('settings-backup.sob_muchhe_pheli'), danger: true }] });
          if (!ok) return;
          await ctx.store.clearAll({ keepOnboarding: true });
          await ctx.refresh();
          ctx.toast(T('settings-backup.sob_byoktigot_bodol_muchhe_2'));
        },
      }))));
}
