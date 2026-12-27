// Backup and restore: one ZIP file holding everything personal.
//
//   amar-borno-mala-backup-YYYY-MM-DD.zip
//   ├── customization.json   what was changed, with references into media/
//   ├── manifest.json        the same JSON, for older app versions
//   ├── README.txt           what the file is and how to restore it
//   └── media/               photos (WebP/JPEG/PNG) and recordings (WAV)
//
// Restoring treats the file as untrusted: every id must be a real card (or a
// well-formed id of a family's own rhyme, u01 ...), every word must be Bangla
// text, a rhyme's own lines acceptable text, every media file must really be an
// image or a WAV recording (checked by its first bytes, not by its name), and
// sizes are capped. Anything that fails is skipped and counted, never stored.
// Backups from app v6 (format 6 and older) and from okkh are accepted. A family's
// own rhymes (8.12) are entries in "cards" too; an older app skips them as
// unknown cards, so the format number stays 7.
// Merging (মিশিয়ে নিই) never loses the family's own cards or rhymes: both
// devices' own cards of a letter are kept (mergeLetter), and so are two
// different rhymes that have the same id.

import { makeZip, readZip } from './zip.js';
import { AppError } from './messages.js';
import { cleanWord, cleanMeaning, cleanTitle } from './bn.js';
import { sanitizeSettings, sanitizeTallies, sanitizeBrandingSizes, isClipKey, sanitizeUiText } from './settings-schema.js';
import { migrateCardRecord, compactCardRecord, cloneRecord, isLetterId, isNumberId, isVerseId, isOwnRhymeId, cleanRhymeText, nextOwnRhymeId, OWN_RHYME, OWN_CARDS_PER_LETTER } from './store.js';

import { T } from './text.js';
export const FORMAT = 'amar-borno-mala-backup';
export const VERSION = 7;
const MAX_IMAGE = 8 * 1024 * 1024;
const MAX_AUDIO = 10 * 1024 * 1024;

// ---- file type sniffing -------------------------------------------------------

const ascii = (b, from, to) => String.fromCharCode(...b.subarray(from, to));

/** The real type of an image by its first bytes, or null. SVG is never accepted. */
export function sniffImage(bytes) {
  if (bytes.length > 12 && ascii(bytes, 0, 4) === 'RIFF' && ascii(bytes, 8, 12) === 'WEBP') return 'image/webp';
  if (bytes.length > 3 && bytes[0] === 0xff && bytes[1] === 0xd8 && bytes[2] === 0xff) return 'image/jpeg';
  if (bytes.length > 8 && bytes[0] === 0x89 && ascii(bytes, 1, 4) === 'PNG') return 'image/png';
  return null;
}

/** True for a PCM WAV file (what the app records and stores). */
export function sniffWav(bytes) {
  return bytes.length > 44 && ascii(bytes, 0, 4) === 'RIFF' && ascii(bytes, 8, 12) === 'WAVE';
}

const extOf = (type) => ({ 'image/webp': 'webp', 'image/jpeg': 'jpg', 'image/png': 'png' }[type] || 'bin');
const ownVerseId = (rhymeId, i) => `${rhymeId}-${String(i + 1).padStart(2, '0')}`;      // a card of a family's own rhyme: its place

// ---- writing ------------------------------------------------------------------

/**
 * Build the ZIP entries from a snapshot of the store:
 * {records, settings, tallies, branding, clips}. Pure apart from Blob sizes.
 */
export function backupEntries({ records, settings, tallies, branding, clips, uiText }, { now = new Date(), appVersion = '7' } = {}) {
  const media = [];
  const ref = (blob, file) => { media.push([file, blob]); return { file, type: blob.type || 'application/octet-stream' }; };
  const image = (blob, base) => ref(blob, `media/${base}.${extOf(blob.type)}`);
  const wav = (blob, base) => ref(blob, `media/${base}.wav`);

  const cards = [];
  for (const r of records) {
    const card = { id: r.id, updated: r.updated || 0 };
    if (isOwnRhymeId(r.id)) {                         // a family's own rhyme: its name, writer and cards
      card.created = r.created || 0;
      card.title = r.title;
      if (r.author) card.author = r.author;
      card.verses = r.verses.map((v, i) => {
        const out = { lines: [...v.lines] };
        if (v.audioBlob) out.audio = wav(v.audioBlob, `${ownVerseId(r.id, i)}-verse`);
        if (v.imageBlob) out.image = image(v.imageBlob, `${ownVerseId(r.id, i)}-photo`);
        return out;
      });
    } else if (isVerseId(r.id)) {
      if (r.imageBlob) card.image = image(r.imageBlob, `${r.id}-photo`);
      if (r.audioBlob) card.audio = wav(r.audioBlob, `${r.id}-verse`);
    } else if (isNumberId(r.id)) {
      if (r.word) card.word = r.word;
      if (r.imageBlob) card.image = image(r.imageBlob, `${r.id}-photo`);
      if (r.numberAudioBlob) card.audio = wav(r.numberAudioBlob, `${r.id}-number`);
    } else {
      if (r.letterAudioBlob) card.letterAudio = wav(r.letterAudioBlob, `${r.id}-letter`);
      if (r.primary) card.primary = r.primary;
      if (r.order?.length) card.order = [...r.order];
      if (r.removed?.length) card.removed = [...r.removed];
      const wordMedia = (w, id) => {
        const out = {};
        if (typeof w.word === 'string') out.word = w.word;
        if (typeof w.meaning === 'string') out.meaning = w.meaning;
        if (w.noImage) out.noImage = true;
        if (w.imageBlob) out.image = image(w.imageBlob, `${id}-photo`);
        if (w.audioBlob) out.audio = wav(w.audioBlob, `${id}-word`);
        if (w.spellingBlob) out.spelling = wav(w.spellingBlob, `${id}-spelling`);
        return out;
      };
      if (r.words) card.words = Object.fromEntries(Object.entries(r.words).map(([id, w]) => [id, wordMedia(w, id)]));
      if (r.customWords?.length) card.customWords = r.customWords.map((w) => ({ id: w.id, ...wordMedia(w, w.id) }));
    }
    cards.push(card);
  }
  const clipRefs = {};
  for (const [key, blob] of Object.entries(clips || {})) if (blob) clipRefs[key] = wav(blob, `clip-${key}`);
  const brand = { title: branding.title, titleFontSize: branding.titleFontSize, imageSize: branding.imageSize };
  if (branding.imageBlob) brand.image = image(branding.imageBlob, 'app-main-image');

  const manifest = {
    format: FORMAT,
    version: VERSION,
    created: now.toISOString(),
    app: `amar-borno-mala ${appVersion}`,
    settings,
    tallies,
    branding: brand,
    clips: clipRefs,
    uiText: sanitizeUiText(uiText),
    cards,
  };
  const json = JSON.stringify(manifest, null, 2);
  const readme = [
    T('settings-backup.amar_bornomala_purn_byakoap'),
    '',
    T('settings-backup.ei_zip_phailoti_jemon'),
    T('settings-backup.customization_json_nam_map'),
    T('settings-backup.media_nijer_chhobi_o'),
    '',
    T('settings-backup.phiriye_anote_oyap_setings'),
    T('settings-backup.othoba_prothomobar_kholar_porday'),
    '',
    T('settings-backup.toiri_phoromyat', { date: now.toISOString(), version: VERSION }),
    '',
  ].join('\n');
  return [['customization.json', json], ['manifest.json', json], ['README.txt', readme], ...media];
}

export async function exportBackup(store, options) {
  const snapshot = {
    records: await store.getAllCardRecords(),
    settings: await store.getSettings(),
    tallies: await store.getTallies(),
    branding: await store.getBranding(),
    clips: await store.getClips(),
    uiText: await store.getUiText(),
  };
  const zip = await makeZip(backupEntries(snapshot, options));
  const stamp = (options?.now || new Date()).toISOString().slice(0, 10);
  return { blob: zip, name: `amar-borno-mala-backup-${stamp}.zip` };
}

// ---- reading --------------------------------------------------------------------

/** Find customization.json (or manifest.json), also inside one wrapping folder. */
function findManifest(files) {
  for (const name of ['customization.json', 'manifest.json']) if (files.has(name)) return { name, prefix: '' };
  const nested = [...files.keys()].filter((n) => /^[^/]+\/(customization|manifest)\.json$/.test(n));
  if (nested.length) {
    const pick = nested.find((n) => n.endsWith('customization.json')) || nested[0];
    return { name: pick, prefix: pick.slice(0, pick.indexOf('/') + 1) };
  }
  return null;
}

/**
 * Turn the files of a backup into clean records, without touching storage.
 * `ids` is the set of real card ids. Returns {plan, report}; report counts
 * what was restored and lists what was skipped and why.
 */
export function parseBackupFiles(files, ids) {
  const found = findManifest(files);
  if (!found) throw new AppError('backup-no-manifest');
  let manifest;
  try { manifest = JSON.parse(new TextDecoder('utf-8', { fatal: true }).decode(files.get(found.name))); } catch { throw new AppError('backup-bad-manifest'); }
  if (!manifest || typeof manifest !== 'object' || Array.isArray(manifest)) throw new AppError('backup-bad-manifest');
  const legacyOkkh = manifest.format === 'okkh-backup';
  if (manifest.format !== FORMAT && !legacyOkkh) throw new AppError('backup-wrong-format');
  const version = Number(manifest.version) || 1;
  if (!legacyOkkh && version > VERSION) throw new AppError('backup-newer');

  const skipped = [];
  const skip = (what, why) => skipped.push(`${what}: ${why}`);
  const media = (entry, kind, what) => {
    if (!entry) return null;
    const file = typeof entry === 'object' ? entry.file : null;
    if (typeof file !== 'string') { skip(what, 'no file'); return null; }
    const bytes = files.get(found.prefix + file) || files.get(file);
    if (!bytes) { skip(what, 'file missing'); return null; }
    if (kind === 'image') {
      const type = sniffImage(bytes);
      if (!type) { skip(what, 'not a photo'); return null; }
      if (bytes.length > MAX_IMAGE) { skip(what, 'photo too large'); return null; }
      return new Blob([bytes], { type });
    }
    if (!sniffWav(bytes)) { skip(what, 'not a WAV recording'); return null; }
    if (bytes.length > MAX_AUDIO) { skip(what, 'recording too long'); return null; }
    return new Blob([bytes], { type: 'audio/wav' });
  };

  const records = [];
  const seen = new Set();
  let ownRhymes = 0;
  for (const raw of Array.isArray(manifest.cards) ? manifest.cards : []) {
    const id = raw?.id;
    if (typeof id !== 'string' || !(ids.has(id) || isOwnRhymeId(id)) || seen.has(id)) { skip(`card ${String(id).slice(0, 20)}`, 'unknown card'); continue; }
    seen.add(id);
    const updated = Number.isFinite(Number(raw.updated)) ? Math.max(0, Number(raw.updated)) : 0;
    let rec;
    if (isOwnRhymeId(id)) {                           // a family's own rhyme: its name, writer, and each card's lines, recording and picture
      if (++ownRhymes > OWN_RHYME.rhymes) { skip(id, 'too many rhymes'); continue; }
      const title = cleanRhymeText(raw.title, OWN_RHYME.title);
      if (!title) { skip(`${id} name`, 'not acceptable text'); continue; }
      rec = { id, updated, title };
      if (Number.isFinite(Number(raw.created)) && Number(raw.created) > 0) rec.created = Number(raw.created);
      if (raw.author !== undefined) {
        const author = cleanRhymeText(raw.author, OWN_RHYME.author);
        if (author) rec.author = author; else if (author === null) skip(`${id} writer`, 'not acceptable text');
      }
      rec.verses = [];
      const verses = Array.isArray(raw.verses) ? raw.verses : [];
      if (verses.length > OWN_RHYME.cards) skip(id, 'too many cards');
      verses.slice(0, OWN_RHYME.cards).forEach((v, i) => {
        const vid = ownVerseId(id, i);
        const lines = (Array.isArray(v?.lines) ? v.lines : []).map((l) => cleanRhymeText(l, OWN_RHYME.line));
        if (lines.some((l) => l === null)) skip(`${vid} text`, 'not acceptable text');
        const kept = lines.filter(Boolean);
        if (kept.length > OWN_RHYME.lines) skip(`${vid} text`, 'too many lines');
        if (!kept.length) { skip(vid, 'no text'); return; }
        const verse = { lines: kept.slice(0, OWN_RHYME.lines) };
        const aud = media(v.audio, 'audio', `${vid} recording`); if (aud) verse.audioBlob = aud;
        const img = media(v.image, 'image', `${vid} photo`); if (img) verse.imageBlob = img;
        rec.verses.push(verse);
      });
      if (!rec.verses.length) { skip(id, 'no cards'); continue; }
    } else if (isVerseId(id)) {                       // a verse: its picture and its recording only
      rec = { id, updated };
      const img = media(raw.image, 'image', `${id} photo`); if (img) rec.imageBlob = img;
      const aud = media(raw.audio, 'audio', `${id} recording`); if (aud) rec.audioBlob = aud;
    } else if (version <= 6 || legacyOkkh) {
      // one word per card: {word, imageBlob, letterAudioBlob, wordAudioBlob, spellingAudioBlob, numberAudioBlob}
      rec = { id, updated };
      if (Object.hasOwn(raw, 'word')) {
        const word = cleanWord(raw.word);
        if (word) rec.word = word; else skip(`${id} word`, 'not Bangla text');
      }
      const field = (name, kind) => { const b = media(raw[name], kind, `${id} ${name}`); if (b) rec[name] = b; };
      field('imageBlob', 'image');
      field('letterAudioBlob', 'audio');
      field('wordAudioBlob', 'audio');
      field('spellingAudioBlob', 'audio');
      field('numberAudioBlob', 'audio');
      if (isNumberId(id)) rec = { id, updated, word: rec.word, imageBlob: rec.imageBlob, numberAudioBlob: rec.numberAudioBlob };
      rec = migrateCardRecord(rec);
    } else if (isNumberId(id)) {
      rec = { id, updated };
      if (Object.hasOwn(raw, 'word')) {
        const word = cleanWord(raw.word);
        if (word) rec.word = word; else skip(`${id} word`, 'not Bangla text');
      }
      const img = media(raw.image, 'image', `${id} photo`); if (img) rec.imageBlob = img;
      const aud = media(raw.audio, 'audio', `${id} recording`); if (aud) rec.numberAudioBlob = aud;
    } else {
      rec = { id, updated };
      const letterAudio = media(raw.letterAudio, 'audio', `${id} letter recording`);
      if (letterAudio) rec.letterAudioBlob = letterAudio;
      const wordMedia = (w, wid) => {
        const out = {};
        if (typeof w?.word === 'string') out.word = w.word === '' ? '' : cleanWord(w.word) ?? undefined;
        if (typeof w?.meaning === 'string') out.meaning = cleanMeaning(w.meaning) ?? undefined;
        if (w?.noImage === true) out.noImage = true;
        for (const k of Object.keys(out)) if (out[k] === undefined) { delete out[k]; skip(`${wid} text`, 'not acceptable text'); }
        const img = media(w?.image, 'image', `${wid} photo`); if (img) out.imageBlob = img;
        const aud = media(w?.audio, 'audio', `${wid} recording`); if (aud) out.audioBlob = aud;
        const sp = media(w?.spelling, 'audio', `${wid} spelling`); if (sp) out.spellingBlob = sp;
        return out;
      };
      if (raw.words && typeof raw.words === 'object') {
        rec.words = {};
        for (const [wid, w] of Object.entries(raw.words)) rec.words[wid] = wordMedia(w, wid);
      }
      if (Array.isArray(raw.customWords)) {
        rec.customWords = [];
        if (raw.customWords.length > OWN_CARDS_PER_LETTER) skip(`${id} own cards`, 'too many cards');
        for (const w of raw.customWords.slice(0, OWN_CARDS_PER_LETTER)) {
          const word = w?.word === '' || w?.word === undefined ? '' : cleanWord(w?.word);
          if (word === null || typeof w?.id !== 'string') { skip(`${id} own word`, 'not Bangla text'); continue; }
          rec.customWords.push({ ...wordMedia(w, w.id), id: w.id, word });
        }
      }
      if (typeof raw.primary === 'string') rec.primary = raw.primary;
      if (Array.isArray(raw.order)) rec.order = raw.order.filter((x) => typeof x === 'string').slice(0, OWN_CARDS_PER_LETTER + 50);
      if (Array.isArray(raw.removed)) rec.removed = raw.removed.filter((x) => typeof x === 'string').slice(0, 50);
      if (Array.isArray(raw.hidden)) rec.hidden = raw.hidden.filter((x) => typeof x === 'string').slice(0, 50);   // 7.x backups
    }
    const clean = compactCardRecord(migrateCardRecord(rec));
    if (clean) records.push(clean);
  }

  // identity
  const b = manifest.branding && typeof manifest.branding === 'object' ? manifest.branding : {};
  const branding = { ...sanitizeBrandingSizes(b) };
  if (Object.hasOwn(b, 'title')) {
    const title = cleanTitle(b.title);
    if (title) branding.title = title; else skip('app title', 'not Bangla text');
  }
  const brandImage = media(b.image, 'image', 'app image');
  if (brandImage) branding.imageBlob = brandImage;

  // prompt and sign-name recordings (v7 "clips", v6 "uiAudio")
  const clips = {};
  const clipRefs = (manifest.clips && typeof manifest.clips === 'object') ? manifest.clips
    : (manifest.uiAudio && typeof manifest.uiAudio === 'object') ? manifest.uiAudio : {};
  for (const [key, entry] of Object.entries(clipRefs)) {
    if (!isClipKey(key)) { skip(`clip ${key.slice(0, 20)}`, 'unknown clip'); continue; }
    const blob = media(entry, 'audio', `clip ${key}`);
    if (blob) clips[key] = blob;
  }

  const plan = {
    records,
    branding,
    clips,
    uiText: manifest.uiText ? sanitizeUiText(manifest.uiText) : null,
    settings: manifest.settings ? sanitizeSettings(manifest.settings) : null,
    tallies: manifest.tallies ? sanitizeTallies(manifest.tallies) : null,
  };
  return { plan, report: { cards: records.length, clips: Object.keys(clips).length, skipped, version } };
}

/**
 * মিশিয়ে নিই for one letter that both this device and the backup have changed. The newer version of the
 * letter stays as it is: its app cards' text, meanings, pictures and voices, the default card, the order,
 * deleted app cards and the letter's own voice. The family's own cards of the other version are added after
 * its cards, so neither device's own cards are lost:
 *   - a card counts as already there when the letter has an own card with the same word (a card without a
 *     word: with the same id), so a card is never doubled;
 *   - a card whose id is taken here (both devices made their own c23-u1) comes in under the next free id;
 *   - at most OWN_CARDS_PER_LETTER own cards; any more are counted as skipped.
 * A card deleted on one device can come back this way, from a backup that still has it.
 * Returns {record, added, skipped, changed}: `changed` is false when this device's version stays as it was.
 */
export function mergeLetter(mine, theirs) {
  const theirsWins = !(mine.updated && theirs.updated && mine.updated > theirs.updated);   // as for every card: the backup's, unless this device's is newer
  const [base, other] = theirsWins ? [theirs, mine] : [mine, theirs];
  const out = cloneRecord(base);
  out.customWords = out.customWords || [];
  const same = (w) => (w.word ? `word:${w.word}` : `id:${w.id}`);
  const have = new Set(out.customWords.map(same));
  const taken = new Set([...out.customWords.map((w) => w.id), ...(out.order || []), out.primary].filter(Boolean));
  const freeId = () => {
    for (let n = 1; n < 1000; n++) if (!taken.has(`${out.id}-u${n}`)) return `${out.id}-u${n}`;
    return null;
  };
  let added = 0, skipped = 0;
  for (const w of other.customWords || []) {
    if (have.has(same(w))) continue;
    const id = taken.has(w.id) ? freeId() : w.id;
    if (!id || out.customWords.length >= OWN_CARDS_PER_LETTER) { skipped++; continue; }
    out.customWords.push({ ...w, id });
    taken.add(id);
    have.add(same(w));
    added++;
  }
  const updated = Math.max(mine.updated || 0, theirs.updated || 0);
  if (updated) out.updated = updated;
  return { record: out, added, skipped, changed: theirsWins || added > 0 };
}

/**
 * Restore a backup file into the store.
 *   mode "replace": everything personal on this device is replaced
 *   mode "merge":   cards are taken from the backup unless this device's copy is newer; a letter keeps both
 *                   devices' own cards (mergeLetter), and a different rhyme with a taken id gets a new one
 * `cleanImage` (optional) re-encodes restored photos on the device.
 */
export async function importBackup(file, store, ids, { mode = 'replace', cleanImage = null } = {}) {
  const files = await readZip(file);
  const { plan, report } = parseBackupFiles(files, ids);

  if (cleanImage) {
    const redo = async (blob, id) => { try { return await cleanImage(blob, id); } catch { return null; } };
    for (const r of plan.records) {
      if (r.imageBlob) r.imageBlob = await redo(r.imageBlob, r.id) || undefined;     // the id: a verse's picture is kept whole
      for (const [i, v] of (r.verses || []).entries()) if (v.imageBlob) v.imageBlob = await redo(v.imageBlob, ownVerseId(r.id, i)) || undefined;
      for (const w of Object.values(r.words || {})) if (w.imageBlob) w.imageBlob = await redo(w.imageBlob) || undefined;
      for (const w of r.customWords || []) if (w.imageBlob) w.imageBlob = await redo(w.imageBlob) || undefined;
    }
    if (plan.branding.imageBlob) plan.branding.imageBlob = await redo(plan.branding.imageBlob) || undefined;
  }

  if (mode === 'replace') await store.clearAll({ keepOnboarding: true });
  let written = 0;
  const inUse = mode === 'merge' ? (await store.getAllCardRecords()).map((x) => x.id) : [];
  for (let r of plan.records) {
    if (mode === 'merge') {
      const current = await store.getCardRecord(r.id);
      if (current && isOwnRhymeId(r.id) && current.created !== r.created) {
        r = { ...r, id: nextOwnRhymeId([...inUse, ...plan.records.map((x) => x.id)]) };   // another rhyme with the same id on this device: both are kept
        inUse.push(r.id);
      } else if (current && isLetterId(r.id)) {
        const merged = mergeLetter(current, r);                                         // both devices' own cards of the letter
        for (let i = 0; i < merged.skipped; i++) report.skipped.push(`${r.id} own card: too many cards`);
        if (!merged.changed) continue;
        r = merged.record;
      } else if (current?.updated && r.updated && current.updated > r.updated) continue;
    }
    await store.putCardRecord(r);
    written++;
  }
  if (mode === 'replace') {
    if (Object.keys(plan.branding).length) await store.saveBranding(plan.branding);
    for (const [key, blob] of Object.entries(plan.clips)) await store.setClip(key, blob);
    if (plan.settings) await store.setMeta('settings', plan.settings);
    await store.setMeta('uiText', plan.uiText || { prompts: {}, praise: {}, right: {}, wrong: {} });
    if (plan.tallies) await store.setMeta('tallies', plan.tallies);
  } else {
    if (Object.keys(plan.branding).length) await store.saveBranding(plan.branding);
    for (const [key, blob] of Object.entries(plan.clips)) await store.setClip(key, blob);
    if (plan.uiText) {
      const mine = await store.getUiText();                // this device's own wording stays
      const merged = {};
      for (const g of ['prompts', 'praise', 'right', 'wrong']) merged[g] = { ...plan.uiText[g], ...mine[g] };
      await store.setMeta('uiText', sanitizeUiText(merged));
    }
  }
  return { ...report, cards: written };
}

/** Every real card id, for validating a backup. */
export function cardIds(stock) {
  return new Set([...stock.letters.map((c) => c.id), ...stock.numbers.map((c) => c.id),
    ...(stock.rhymes || []).flatMap((r) => r.verses.map((v) => v.id))]);
}

