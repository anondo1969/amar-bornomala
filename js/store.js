// Local storage for everything personal: card changes, app identity, voice
// clips, settings and tallies. Nothing here ever leaves the device except
// inside a backup file the grown-up exports.
//
// Database "okkh-v1" (the name is kept so earlier installs keep their data).
//   version 1  (app v6 and earlier)  one word per letter card:
//              {id, word?, imageBlob?, letterAudioBlob?, wordAudioBlob?,
//               spellingAudioBlob?, numberAudioBlob?}
//   version 2  (app v7) letters can have several words:
//     letter card  letterAudioBlob            own recording of the letter
//                  words[wordId]              own photo / word clip / spelling clip
//                                             for a stock word {imageBlob, audioBlob, spellingBlob}
//                  customWords[]              the grown-up's own words
//                                             {id, word, imageBlob, audioBlob, spellingBlob}
//                  primary                    id of the word shown first
//                  hidden[]                   ids of words the child does not see
//     number card  word, imageBlob, numberAudioBlob
//     verse        imageBlob, audioBlob        a verse of the app's rhymes (r01-03): own picture
//                                             and recording; its text is fixed
//     own rhyme    title, author, created,    a family's own rhyme (u01, from app 8.12): its name,
//                  verses[]                   writer and cards {lines, audioBlob, imageBlob};
//                                             a card's id is its place: u01-01, u01-02 ...
//   meta store     settings, branding, uiAudio (prompt and sign-name clips),
//                  tallies, onboardingComplete

import { cleanWord, cleanMeaning } from './bn.js';
import { sanitizeSettings, sanitizeTallies, sanitizeBrandingSizes, DEFAULT_BRANDING, isClipKey, sanitizeUiText } from './settings-schema.js';

const DB_NAME = 'okkh-v1';
const DB_VERSION = 2;
const RETURNING = 'amar-borno-mala-returning';   // also in js/returning.js

/**
 * The quick mark that this device has finished the welcome (the record itself is onboardingComplete).
 * js/returning.js reads it while the welcome page's head is read, so a returning visitor goes on to
 * the app before the page draws anything; IndexedDB would answer too late for that.
 */
export function markReturning(on) {
  try {
    if (on) localStorage.setItem(RETURNING, '1');
    else localStorage.removeItem(RETURNING);
  } catch { /* no storage: the welcome page's own check decides */ }
}

export const isLetterId = (id) => typeof id === 'string' && /^[vc]\d\d$/.test(id);
export const isNumberId = (id) => typeof id === 'string' && /^n\d{3}$/.test(id);
export const isVerseId = (id) => typeof id === 'string' && /^r\d{2,3}-\d{2,3}$/.test(id);     // a verse of a rhyme (ছড়া)
export const isOwnRhymeId = (id) => typeof id === 'string' && /^u\d{2,3}$/.test(id);          // a family's own rhyme: u01, u02 ...
export const isOwnVerseId = (id) => typeof id === 'string' && /^u\d{2,3}-\d{2,3}$/.test(id); // one of its cards: u01-01 ...

/** What a family's own rhyme may hold, in characters and cards; the settings page shows the same limits. */
export const OWN_RHYME = Object.freeze({ title: 50, author: 50, cards: 30, lines: 6, line: 60, rhymes: 100 });

/** How many of the family's own cards one letter can bring in a backup, or have after merging one. */
export const OWN_CARDS_PER_LETTER = 100;

/**
 * A line of a family's own rhyme, or its name or writer: any language, the spaces tidied, at most `max`
 * characters, no < > or control characters. Returns '' for nothing and null for text that is not acceptable.
 */
export function cleanRhymeText(value, max) {
  if (typeof value !== 'string') return null;
  const text = value.normalize('NFC').replace(/\s+/g, ' ').trim();
  if (!text) return '';
  if ([...text].length > max || /[<>\u0000-\u001f\u007f]/.test(text)) return null;
  return text;
}
const isBlob = (v) => typeof Blob !== 'undefined' && v instanceof Blob;

const WORD_MEDIA = ['imageBlob', 'audioBlob', 'spellingBlob'];

/**
 * Upgrade a version 1 letter record. Version 1 only stored `word` when the
 * grown-up had changed it, so a stored word becomes their own word (and the
 * card's first word), taking the photo and recordings with it. Media without
 * a changed word belongs to the stock main word. Safe to run on v2 records.
 */
export function migrateCardRecord(record) {
  if (!record || !isLetterId(record.id)) return record;
  if (Array.isArray(record.hidden)) {
    // 7.x hid words; now there is one default card and deleted stock cards can come back
    const stock = record.hidden.filter((id) => typeof id === 'string' && /^[vc]\d\d-\d+$/.test(id) && id !== record.primary);
    record = { ...record, removed: [...new Set([...(record.removed || []), ...stock])] };
    delete record.hidden;
  }
  const legacy = ['word', 'imageBlob', 'wordAudioBlob', 'spellingAudioBlob'];
  if (!legacy.some((k) => Object.hasOwn(record, k))) return record;
  const rec = { ...record };
  const media = {};
  if (isBlob(rec.imageBlob)) media.imageBlob = rec.imageBlob;
  if (isBlob(rec.wordAudioBlob)) media.audioBlob = rec.wordAudioBlob;
  if (isBlob(rec.spellingAudioBlob)) media.spellingBlob = rec.spellingAudioBlob;
  for (const k of legacy) delete rec[k];
  if (typeof record.word === 'string' && record.word.trim()) {
    const id = `${rec.id}-u1`;
    const others = (Array.isArray(rec.customWords) ? rec.customWords : []).filter((w) => w?.id !== id);
    rec.customWords = [...others, { id, word: record.word.trim(), ...media }];
    rec.primary = id;
  } else if (Object.keys(media).length) {
    const main = `${rec.id}-1`;
    rec.words = { ...(rec.words || {}), [main]: { ...(rec.words?.[main] || {}), ...media } };
  }
  return rec;
}

function cleanMedia(src) {
  const out = {};
  for (const k of WORD_MEDIA) if (isBlob(src?.[k])) out[k] = src[k];
  return out;
}

/**
 * Keep only known, well-formed parts of a card record. Returns null when
 * nothing personal is left, so the record can be deleted.
 */
export function compactCardRecord(record) {
  if (!record || typeof record.id !== 'string') return null;
  if (isOwnRhymeId(record.id)) return compactOwnRhyme(record);
  if (!(isLetterId(record.id) || isNumberId(record.id) || isVerseId(record.id))) return null;
  const out = { id: record.id };
  if (Number.isFinite(record.updated)) out.updated = record.updated;
  if (isVerseId(record.id)) {                       // a verse: only its picture and its recording (the text is fixed)
    if (isBlob(record.imageBlob)) out.imageBlob = record.imageBlob;
    if (isBlob(record.audioBlob)) out.audioBlob = record.audioBlob;
  } else if (isNumberId(record.id)) {
    if (typeof record.word === 'string' && record.word) out.word = record.word;
    if (isBlob(record.imageBlob)) out.imageBlob = record.imageBlob;
    if (isBlob(record.numberAudioBlob)) out.numberAudioBlob = record.numberAudioBlob;
  } else {
    if (isBlob(record.letterAudioBlob)) out.letterAudioBlob = record.letterAudioBlob;
    const text = (v) => (v === '' ? '' : cleanWord(v));          // '' = the text was cleared
    const note = (v) => cleanMeaning(v);
    const words = {};
    for (const [id, w] of Object.entries(record.words || {})) {
      if (!/^[vc]\d\d-\d+$/.test(id) || !id.startsWith(`${record.id}-`) || !w || typeof w !== 'object') continue;
      const clean = cleanMedia(w);
      if (typeof w.word === 'string' && text(w.word) !== null) clean.word = text(w.word);
      if (typeof w.meaning === 'string' && note(w.meaning) !== null) clean.meaning = note(w.meaning);
      if (w.noImage === true) clean.noImage = true;
      if (Object.keys(clean).length) words[id] = clean;
    }
    if (Object.keys(words).length) out.words = words;
    const custom = [];
    for (const w of Array.isArray(record.customWords) ? record.customWords : []) {
      if (!w || typeof w.id !== 'string' || !w.id.startsWith(`${record.id}-u`) || custom.some((x) => x.id === w.id)) continue;
      const word = typeof w.word === 'string' ? text(w.word) : '';
      if (word === null) continue;
      const entry = { id: w.id, word, ...cleanMedia(w) };
      if (typeof w.meaning === 'string' && note(w.meaning)) entry.meaning = note(w.meaning);
      custom.push(entry);
    }
    if (custom.length) out.customWords = custom;
    const known = (id) => typeof id === 'string' && id.startsWith(`${record.id}-`);
    if (known(record.primary)) out.primary = record.primary;   // any card can be the default: the stock default is the data's first word, not "-1"
    const removed = [...new Set((Array.isArray(record.removed) ? record.removed : []).filter((id) => known(id) && /^[vc]\d\d-\d+$/.test(id)))];
    if (removed.length) out.removed = removed.filter((id) => id !== out.primary);
    if (!out.removed?.length) delete out.removed;
    const order = [...new Set((Array.isArray(record.order) ? record.order : []).filter(known))];
    if (order.length) out.order = order;
  }
  const meaningful = Object.keys(out).filter((k) => k !== 'id' && k !== 'updated');
  return meaningful.length ? out : null;
}

/**
 * A family's own rhyme: its name (needed), its writer and its cards, each with one or more lines, its
 * recording and its picture (if given). The settings page asks for the writer (and for every card's voice);
 * a rhyme without them, say from a backup edited by hand, is still kept, so its lines are not lost. Lines
 * that are not acceptable text are left out, and so is a card without lines; a rhyme without a name or
 * without cards is nothing (null).
 */
function compactOwnRhyme(record) {
  const title = cleanRhymeText(record.title, OWN_RHYME.title);
  if (!title) return null;
  const out = { id: record.id };
  if (Number.isFinite(record.updated)) out.updated = record.updated;
  if (Number.isFinite(record.created)) out.created = record.created;
  out.title = title;
  const author = cleanRhymeText(record.author, OWN_RHYME.author);
  if (author) out.author = author;
  const verses = [];
  for (const v of Array.isArray(record.verses) ? record.verses : []) {
    if (!v || typeof v !== 'object' || verses.length >= OWN_RHYME.cards) continue;
    const lines = (Array.isArray(v.lines) ? v.lines : []).map((l) => cleanRhymeText(l, OWN_RHYME.line)).filter(Boolean).slice(0, OWN_RHYME.lines);
    if (!lines.length) continue;
    const verse = { lines };
    if (isBlob(v.audioBlob)) verse.audioBlob = v.audioBlob;
    if (isBlob(v.imageBlob)) verse.imageBlob = v.imageBlob;
    verses.push(verse);
  }
  if (!verses.length) return null;
  out.verses = verses;
  return out;
}

/** The id for a new rhyme of the family's own: one past the highest in use (u01, u02 ... u999). */
export function nextOwnRhymeId(ids) {
  const used = new Set([...ids].filter(isOwnRhymeId).map((id) => Number(id.slice(1))));
  const top = Math.max(0, ...used);
  const free = top < 999 ? top + 1 : [...Array(999).keys()].map((i) => i + 1).find((n) => !used.has(n));
  if (!free) throw new Error('too many rhymes');
  return `u${String(free).padStart(2, '0')}`;
}

/** Next free id for a grown-up's own word on card `cardId`: c25-u1, c25-u2 ... */
export function nextCustomWordId(record, cardId) {
  const used = new Set((record?.customWords || []).map((w) => w.id));
  for (let n = 1; n < 1000; n++) if (!used.has(`${cardId}-u${n}`)) return `${cardId}-u${n}`;
  throw new Error('too many words on one card');
}

// Records hold Blobs, which must be kept by reference; copy the containers only.
export function cloneRecord(record) {
  const copy = { ...record };
  if (record.words) copy.words = Object.fromEntries(Object.entries(record.words).map(([k, v]) => [k, { ...v }]));
  if (record.customWords) copy.customWords = record.customWords.map((w) => ({ ...w }));
  if (record.order) copy.order = [...record.order];
  if (record.removed) copy.removed = [...record.removed];
  if (record.hidden) copy.hidden = [...record.hidden];
  if (Array.isArray(record.verses)) copy.verses = record.verses.map((v) => ({ ...v, lines: [...(v?.lines || [])] }));
  return copy;
}

function promisify(request) {
  return new Promise((resolve, reject) => {
    request.onsuccess = () => resolve(request.result);
    request.onerror = () => reject(request.error);
  });
}

function done(tx) {
  return new Promise((resolve, reject) => {
    tx.oncomplete = () => resolve();
    tx.onabort = () => reject(tx.error || new Error('Storage transaction aborted'));
    tx.onerror = () => reject(tx.error);
  });
}

export class Store {
  constructor() { this.db = null; }

  async open() {
    if (!('indexedDB' in globalThis)) throw new Error('IndexedDB is not available in this browser.');
    this.db = await new Promise((resolve, reject) => {
      const req = indexedDB.open(DB_NAME, DB_VERSION);
      req.onupgradeneeded = (event) => {
        const db = req.result;
        if (!db.objectStoreNames.contains('cards')) db.createObjectStore('cards', { keyPath: 'id' });
        if (!db.objectStoreNames.contains('meta')) db.createObjectStore('meta', { keyPath: 'key' });
        if (event.oldVersion >= 1 && event.oldVersion < 2) {
          const cards = req.transaction.objectStore('cards');
          cards.openCursor().onsuccess = (e) => {
            const cursor = e.target.result;
            if (!cursor) return;
            const next = compactCardRecord(migrateCardRecord(cursor.value));
            if (next) cursor.update(next); else cursor.delete();
            cursor.continue();
          };
        }
      };
      req.onblocked = () => reject(new Error('Another tab still has the old version open. Close it and reload.'));
      req.onsuccess = () => {
        const db = req.result;
        db.onversionchange = () => db.close();
        resolve(db);
      };
      req.onerror = () => reject(req.error);
    });
    return this;
  }

  // ---- cards ---------------------------------------------------------------

  async getAllCardRecords() {
    const tx = this.db.transaction('cards');
    const rows = await promisify(tx.objectStore('cards').getAll());
    return rows.map((r) => compactCardRecord(migrateCardRecord(r))).filter(Boolean);
  }

  async getCardRecord(id) {
    const tx = this.db.transaction('cards');
    const row = await promisify(tx.objectStore('cards').get(id));
    return row ? compactCardRecord(migrateCardRecord(row)) : null;
  }

  /**
   * Read-modify-write one card inside a single transaction, so two quick
   * edits cannot overwrite each other. `mutate` receives a copy (or a fresh
   * {id}) and must be synchronous.
   */
  async updateCard(id, mutate) {
    const tx = this.db.transaction('cards', 'readwrite');
    const cards = tx.objectStore('cards');
    let result = null;
    const get = cards.get(id);
    get.onsuccess = () => {
      const current = get.result ? migrateCardRecord(get.result) : { id };
      const copy = cloneRecord(current);
      const draft = mutate(copy) || copy; // edits usually change the copy in place
      draft.id = id;
      draft.updated = Date.now();
      result = compactCardRecord(draft);
      if (result) cards.put(result); else cards.delete(id);
    };
    await done(tx);
    return result;
  }

  async putCardRecord(record) {
    const clean = compactCardRecord(migrateCardRecord(record));
    const tx = this.db.transaction('cards', 'readwrite');
    if (clean) tx.objectStore('cards').put(clean); else tx.objectStore('cards').delete(record.id);
    await done(tx);
    return clean;
  }

  async deleteCard(id) {
    const tx = this.db.transaction('cards', 'readwrite');
    tx.objectStore('cards').delete(id);
    await done(tx);
  }

  // ---- meta ----------------------------------------------------------------

  async getMeta(key, fallback = null) {
    const tx = this.db.transaction('meta');
    const row = await promisify(tx.objectStore('meta').get(key));
    return row?.value ?? fallback;
  }

  async setMeta(key, value) {
    const tx = this.db.transaction('meta', 'readwrite');
    tx.objectStore('meta').put({ key, value });
    await done(tx);
    return value;
  }

  async deleteMeta(key) {
    const tx = this.db.transaction('meta', 'readwrite');
    tx.objectStore('meta').delete(key);
    await done(tx);
  }

  async getSettings() { return sanitizeSettings(await this.getMeta('settings', {})); }

  async saveSettings(patch) {
    const next = sanitizeSettings({ ...(await this.getSettings()), ...patch });
    await this.setMeta('settings', next);
    return next;
  }

  /** Identity: title, title and image sizes, optional own image. */
  async getBranding() {
    const saved = (await this.getMeta('branding', {})) || {};
    return {
      ...DEFAULT_BRANDING,
      ...(typeof saved.title === 'string' && saved.title.trim() ? { title: saved.title.trim() } : {}),
      ...sanitizeBrandingSizes(saved),
      ...(isBlob(saved.imageBlob) ? { imageBlob: saved.imageBlob } : {}),
    };
  }

  /** Patch the identity; a null or undefined value removes that field. */
  async saveBranding(patch) {
    const saved = { ...((await this.getMeta('branding', {})) || {}) };
    for (const [key, value] of Object.entries(patch)) {
      if (value === undefined || value === null) delete saved[key]; else saved[key] = value;
    }
    const clean = {
      ...(typeof saved.title === 'string' && saved.title ? { title: saved.title } : {}),
      ...sanitizeBrandingSizes(saved),
      ...(isBlob(saved.imageBlob) ? { imageBlob: saved.imageBlob } : {}),
    };
    if (Object.keys(clean).length) await this.setMeta('branding', clean); else await this.deleteMeta('branding');
    return this.getBranding();
  }

  /** Own recordings of prompts and sign names: {key: Blob}. */
  async getClips() {
    const saved = (await this.getMeta('uiAudio', {})) || {};
    return Object.fromEntries(Object.entries(saved).filter(([k, v]) => isClipKey(k) && isBlob(v)));
  }

  /** The family's own wording of the game sentences. */
  async getUiText() {
    return sanitizeUiText(await this.getMeta('uiText', {}));
  }

  /** patch: { prompts: { key: text | null }, praise: { id: text | null } }; null returns to the stock wording. */
  async saveUiText(patch) {
    const current = await this.getUiText();
    for (const group of ['prompts', 'praise', 'right', 'wrong']) {
      for (const [key, value] of Object.entries(patch?.[group] || {})) {
        if (value === null) delete current[group][key]; else current[group][key] = value;
      }
    }
    const clean = sanitizeUiText(current);
    await this.setMeta('uiText', clean);
    return clean;
  }

  async setClip(key, blob) {
    if (!isClipKey(key)) throw new Error(`unknown clip ${key}`);
    const clips = await this.getClips();
    if (isBlob(blob)) clips[key] = blob; else delete clips[key];
    await this.setMeta('uiAudio', clips);
    return clips;
  }

  async getTallies() { return sanitizeTallies(await this.getMeta('tallies', {})); }

  async addTally(type, { questions = 0, hints = 0 } = {}) {
    const tallies = await this.getTallies();
    const row = tallies[type] || { rounds: 0, questions: 0, hints: 0 };
    tallies[type] = { rounds: row.rounds + 1, questions: row.questions + questions, hints: row.hints + hints };
    await this.setMeta('tallies', sanitizeTallies(tallies));
  }

  /** Remove every personal change on this device (keeps the first-run choice). */
  async clearAll({ keepOnboarding = true } = {}) {
    const onboarding = keepOnboarding ? await this.getMeta('onboardingComplete', false) : false;
    const tx = this.db.transaction(['cards', 'meta'], 'readwrite');
    tx.objectStore('cards').clear();
    tx.objectStore('meta').clear();
    if (onboarding) tx.objectStore('meta').put({ key: 'onboardingComplete', value: true });
    await done(tx);
  }
}
