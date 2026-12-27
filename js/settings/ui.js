// Building blocks of the settings page: sections, rows, recorder, photo picker.
import { h, mount } from '../dom.js';
import { icon } from '../icons.js';
import { toBanglaDigits } from '../numbers.js';
import { prepareImage, startRecording, processAudio } from '../media.js';
import { errorText, micHelp } from '../messages.js';

import { T } from '../text.js';
export const bn = (n) => toBanglaDigits(n);

/** The settings' sections, in the side menu's order: each one's address (settings.html#key), name and
 *  icon. The side menu (page.js) and the links to a section (the steps in সাজাই) both take them from here. */
export const SECTIONS = [
  { key: 'identity', label: T('settings.sajai'), icon: 'palette' },
  { key: 'cards', label: T('settings.kard'), icon: 'cards' },
  { key: 'rhymes', label: T('settings.chhora'), icon: 'book' },
  { key: 'voices', label: T('settings.konth'), icon: 'waves' },
  { key: 'games', label: T('settings.khela'), icon: 'gamepad' },
  { key: 'backup', label: T('settings.byakoap'), icon: 'archive' },
  { key: 'slate', label: T('settings.slet'), icon: 'slate' },
];

export function section(title, lead, ...children) {
  return h('section', { class: 'panel' },
    h('header', { class: 'panel-head' }, h('h2', {}, title), lead ? h('p', {}, lead) : null),
    ...children);
}

export function button(label, { iconName, primary = false, danger = false, small = false, onClick, ariaLabel, disabled = false } = {}) {
  const b = h('button', {
    type: 'button', class: ['btn', primary && 'btn-primary', danger && 'btn-danger', small && 'btn-small'],
    'aria-label': ariaLabel || null, disabled,
  }, iconName ? icon(iconName, { size: small ? 18 : 20 }) : null, label ? h('span', {}, label) : null);
  if (onClick) b.addEventListener('click', onClick);
  return b;
}

/** A labelled slider. onInput fires while dragging (live preview), onChange when released (save). */
export function rangeRow({ label, value, min, max, step, unit = '', onInput, onChange }) {
  const out = h('output', { class: 'range-value' }, `${bn(value)}${unit}`);
  const input = h('input', { type: 'range', min, max, step, value, 'aria-label': label });
  input.addEventListener('input', () => { out.textContent = `${bn(input.value)}${unit}`; onInput?.(Number(input.value)); });
  input.addEventListener('change', () => onChange?.(Number(input.value)));
  return h('label', { class: 'field range-field' }, h('span', { class: 'field-label' }, label, out), input);
}

export function toggleRow({ label, help, checked, onChange }) {
  const input = h('input', { type: 'checkbox', class: 'switch-input', checked: !!checked });
  input.addEventListener('change', () => onChange(input.checked));
  return h('label', { class: 'field toggle-field' },
    h('span', { class: 'toggle-text' }, h('span', { class: 'field-label' }, label), help ? h('small', {}, help) : null),
    input, h('span', { class: 'switch', 'aria-hidden': 'true' }));
}

/** A row of choices shown as a segmented control (radio buttons). */
export function choiceRow({ label, help, name, value, options, onChange }) {
  const group = h('div', { class: 'segmented', role: 'radiogroup', 'aria-label': label },
    options.map(([v, text]) => {
      const input = h('input', { type: 'radio', name, value: String(v), checked: String(v) === String(value) });
      input.addEventListener('change', () => { if (input.checked) onChange(v); });
      return h('label', { class: 'seg' }, input, h('span', {}, text));
    }));
  return h('div', { class: 'field choice-field' }, h('span', { class: 'field-label' }, label), help ? h('small', { class: 'field-help' }, help) : null, group);
}

function hiddenFile(accept, capture, onFile) {
  const input = h('input', { type: 'file', accept, capture: capture || null, hidden: true });
  input.addEventListener('change', () => { const f = input.files?.[0]; input.value = ''; if (f) onFile(f); });
  return input;
}

/**
 * Take or choose a photo; it is cleaned and resized on the device before saving. `savedText`,
 * `resetLabel` and `resetText` say it otherwise where the picture is not kept at once, or where going
 * back means another picture than the app's (a family's own rhyme: kept when the rhyme is kept).
 */
export function photoPicker(ctx, {
  own, save, reset, selfie = false, busyText = T('settings.chhobi_thik_kora_hochchhe'), prepare = prepareImage,
  savedText = T('settings.chhobi_ei_dibhaise_rakha'), resetLabel = T('settings.stok_chhobite_phiri'), resetText = T('settings.stok_chhobi_phirechhe'),
}) {
  const status = h('span', { class: 'inline-status', role: 'status' });
  const handle = async (file) => {
    status.textContent = busyText;
    try {
      await save(await prepare(file));
      ctx.toast(savedText);
    } catch (err) {
      status.textContent = '';
      ctx.toast(errorText(err), 'error');
    }
  };
  const camera = hiddenFile('image/*', selfie ? 'user' : 'environment', handle);
  const gallery = hiddenFile('image/*', null, handle);
  return h('div', { class: 'btn-row' },
    button(T('settings.chhobi_tuli'), { iconName: 'camera', small: true, onClick: () => camera.click() }),
    button(T('settings.chhobi_bachhi'), { iconName: 'image', small: true, onClick: () => gallery.click() }),
    own ? button(resetLabel, { iconName: 'reset', small: true, onClick: async () => { await reset(); ctx.toast(resetText); } }) : null,
    camera, gallery, status);
}

/**
 * One recording: play, record in the browser, upload a file, back to stock.
 *   play()        plays the current sound (own or stock)
 *   save(blob)    stores a processed WAV
 *   reset()       removes the own recording (only shown when `own`)
 */
export function audioRow(ctx, { label, hint = '', own = false, missing = false, play, save, reset, maxMs = 4000 }) {
  const row = h('div', { class: ['audio-row', own && 'is-own', missing && 'is-missing'] });
  const info = h('div', { class: 'audio-info' },
    h('span', { class: 'audio-label' }, label),
    h('span', { class: 'audio-tags' },
      own ? h('span', { class: 'tag tag-own' }, T('settings.nijer_konth')) : null,
      missing ? h('span', { class: 'tag tag-warn' }, T('settings.konth_nei')) : null,
      hint ? h('small', {}, hint) : null));
  const upload = hiddenFile('audio/*', null, async (file) => {
    try { await save(await processAudio(file, { maxSeconds: Math.max(8, maxMs / 1000) })); ctx.toast(T('settings.odio_rakha_holo')); } catch (err) { ctx.toast(errorText(err), 'error'); }
  });
  const idle = () => mount(row, info, h('div', { class: 'btn-row' },
    button(T('settings.shuni'), { iconName: 'play', small: true, onClick: () => play() }),
    button(T('settings.rekord'), { iconName: 'record', small: true, onClick: record }),
    button(T('settings.phail'), { iconName: 'upload', small: true, onClick: () => upload.click() }),
    own && reset ? button(T('settings.stoke_phiri'), { iconName: 'reset', small: true, onClick: async () => { await reset(); ctx.toast(T('settings.stok_konth_phirechhe')); } }) : null,
    upload));
  async function record() {
    ctx.audio.cancel();
    const meter = h('span', { class: 'meter' }, h('i'));
    const time = h('span', { class: 'rec-time' }, '');
    let rec;
    try {
      rec = await startRecording({
        maxMs,
        onLevel: (v) => meter.style.setProperty('--level', v.toFixed(2)),
        onTick: (ms) => { time.textContent = T('settings.se', { seconds: bn((ms / 1000).toFixed(1)) }); },
      });
    } catch (err) {
      ctx.toast(errorText(err), 'error');
      if (err?.code === 'mic-denied' || err?.code === 'mic-site') {
        row.querySelector('.mic-help')?.remove();
        row.append(h('p', { class: 'note-box mic-help', role: 'note' }, err.code === 'mic-site' ? errorText(err) : micHelp()));
      }
      return;
    }
    row.querySelector('.mic-help')?.remove();
    row.classList.add('recording');
    mount(row, info, h('div', { class: 'rec-live' },
      h('span', { class: 'rec-dot', 'aria-hidden': 'true' }), h('span', { class: 'rec-text' }, T('settings.rekord_hochchhe')), meter, time,
      button(T('settings.thamai'), { iconName: 'stop', small: true, primary: true, onClick: () => rec.stop() }),
      button('', { iconName: 'close', small: true, ariaLabel: T('settings.rekording_batil'), onClick: () => rec.cancel() })));
    try {
      const blob = await rec.result;
      row.classList.remove('recording');
      await save(blob);
      ctx.toast(T('settings.rekording_rakha_holo'));
    } catch (err) {
      row.classList.remove('recording');
      idle();
      if (err?.code !== 'cancelled') ctx.toast(errorText(err), 'error');
    }
  }
  idle();
  return row;
}

// ---- toast and dialogs -------------------------------------------------------

export function makeToast(el) {
  let timer = 0;
  return (message, kind = 'ok') => {
    el.textContent = message;
    el.dataset.kind = kind;
    el.classList.add('show');
    clearTimeout(timer);
    timer = setTimeout(() => el.classList.remove('show'), kind === 'error' ? 5200 : 2800);
  };
}

/** A modal choice using <dialog>. Resolves with the chosen value, or null. */
export function ask(dialog, { title, text, options }) {
  return new Promise((resolve) => {
    const buttons = options.map((o) => button(o.label, {
      primary: o.primary, danger: o.danger,
      onClick: () => { dialog.close(); resolve(o.value); },
    }));
    mount(dialog, h('form', { method: 'dialog', class: 'dialog-body' },
      h('h2', {}, title), text ? h('p', {}, text) : null,
      h('div', { class: 'btn-row dialog-actions' }, buttons)));
    dialog.addEventListener('close', () => resolve(null), { once: true });
    dialog.showModal();
    buttons[buttons.length - 1]?.focus();
  });
}

export function downloadBlob(blob, name) {
  const a = h('a', { href: URL.createObjectURL(blob), download: name, hidden: true });
  document.body.append(a);
  a.click();
  setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 1500);
}

/** A small copy of the child's card (letter, picture, word) for previews. */
export function miniCard(glyph, picture, wordNodes) {
  return h('div', { class: 'mini-card' },
    h('div', { class: 'mini-letter' }, glyph),
    h('div', { class: 'mini-picture' }, picture),
    h('div', { class: 'mini-word', lang: 'bn' }, wordNodes));
}
