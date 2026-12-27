// Stock content plus personal records = the cards the app shows. At the end: the family's state,
// read from storage and applied to the audio and the look (readFamily, applyFamily), for both the app
// and the settings page. Everything except loadStock() and those two is pure and runs in Node for the
// unit tests.
//
// A letter has one or more cards (a word with its picture, meaning and
// voices). Stock cards come from data/letters.json. A grown-up can add their
// own, edit or clear any text, meaning or picture, reorder the cards, delete
// any card but the default, and choose the default: the one card the main
// screen shows and the games use.
//
// Rhymes (ছড়া) are the app's (data/rhymes.json: their text is fixed, a family can give a verse its own
// picture and voice) and, from 8.12, the family's own (made in Settings → ছড়া, stored as records u01 ...).
// The menu shows them all in one list, in the family's order (the setting rhymeOrder).

import { setSpellingParts } from './spelling.js';
import { spellingClass, normalizeBn } from './bn.js';
import { applyAppearance, effectiveUi } from './settings-schema.js';
import { sweepBlobUrls } from './dom.js';
import { isOwnRhymeId } from './store.js';

// Word pictures are image files named exactly like the word's audio file (assets/img/words/c01.png
// for words/c01.m4a); scripts/build_data.py finds them and writes their paths into the data. Until a
// word has one, it shows the app's built-in picture.
export const STOCK_PICTURE = 'assets/img/logo.webp';
export const PLACEHOLDER_PICTURE = STOCK_PICTURE;

// A card of the family's own rhyme without a picture of its own shows this one (4:5, like most of the
// rhymes' pictures; the thumb is the small copy for the menu and the settings' tiles).
export const OWN_RHYME_PICTURE = 'assets/rhymes/own-rhyme.webp';
export const OWN_RHYME_THUMB = 'assets/rhymes/own-rhyme.thumb.webp';
const OWN_RHYME_RATIO = 0.8;

export async function loadStock() {
  const [letters, numbers, ui, spelling, rhymes] = await Promise.all([
    getJson('data/letters.json'), getJson('data/numbers.json'), getJson('data/ui.json').catch(() => ({})),
    getJson('data/spelling.json').catch(() => null), getJson('data/rhymes.json').catch(() => []),
  ]);
  if (spelling?.parts) setSpellingParts(spelling.parts);                  // কার, ফলা, রেফ, হসন্ত, connectors, punctuation
  if (!Array.isArray(letters) || letters.length !== 50) throw new Error('data/letters.json looks damaged');
  if (!Array.isArray(numbers) || numbers.length !== 101) throw new Error('data/numbers.json looks damaged');   // ০ to ১০০
  return { letters, numbers, rhymes: cleanRhymes(rhymes), ui: cleanUi(ui) };
}

const RHYME_ID = /^r\d{2,3}$/;
const VERSE_ID = /^r\d{2,3}-\d{2,3}$/;
// a rhyme's files are in its own folder (assets/rhymes/r02/); a verse without a voice plays the shared chime
const RHYME_MEDIA = {
  image: /^assets\/rhymes\/r\d{2,3}\/[\w.-]+\.(webp|png|jpe?g|svg)$/i,
  audio: /^assets\/rhymes\/(r\d{2,3}\/[\w.-]+|placeholder)\.m4a$/,
};

/**
 * The rhymes (ছড়া, data/rhymes.json, made with scripts/rhymes.py): each with its title, author and
 * verses, one card per verse. Only well-formed entries are kept, so a damaged file shows fewer cards,
 * never a broken screen; a removed rhyme ({"id", "retired"}) has no title and is left out. A verse's
 * text is fixed: a family can change only its picture and its recording.
 */
export function cleanRhymes(raw) {
  const text = (v, max) => (typeof v === 'string' && v.trim() && v.length <= max ? v.trim() : null);
  const seen = new Set();
  const out = [];
  for (const r of Array.isArray(raw) ? raw : []) {
    if (!r || !RHYME_ID.test(r.id) || seen.has(r.id) || !text(r.title, 120)) continue;
    seen.add(r.id);
    const verses = [];
    for (const v of Array.isArray(r.verses) ? r.verses : []) {
      const lines = Array.isArray(v?.lines) ? v.lines.map((l) => text(l, 200)).filter(Boolean).slice(0, 8) : [];
      if (!VERSE_ID.test(v?.id) || !v.id.startsWith(`${r.id}-`) || seen.has(v.id) || !lines.length) continue;
      seen.add(v.id);
      const size = (n) => (Number.isFinite(n) && n > 0 && n < 20000 ? n : null);
      verses.push({
        id: v.id,
        n: verses.length + 1,
        numeral: text(v.numeral, 6) || String(verses.length + 1).replace(/\d/g, (d) => String.fromCharCode(0x09E6 + Number(d))),   // Bangla digits
        lines,
        image: RHYME_MEDIA.image.test(v.image || '') ? v.image : null,
        thumb: RHYME_MEDIA.image.test(v.thumb || '') ? v.thumb : null,     // a small copy for the menu and settings tiles
        width: size(v.width),
        height: size(v.height),
        audio: RHYME_MEDIA.audio.test(v.audio || '') ? v.audio : null,
        placeholder: v.placeholder === true,                                // the audio is the chime: no voice yet
      });
    }
    if (verses.length) out.push({ id: r.id, title: text(r.title, 120), author: text(r.author, 120) || '', verses });
  }
  return out;
}

/** Prompt sentences and extra praise lines (data/ui.json), with safe fallbacks. */
export function cleanUi(ui) {
  const prompts = {};
  for (const [k, v] of Object.entries(ui?.prompts || {})) if (typeof v === 'string' && v.length <= 80) prompts[k] = v;
  const list = (name) => (Array.isArray(ui?.[name]) ? ui[name] : [])
    .filter((p) => p && typeof p.text === 'string' && typeof p.audio === 'string' && /^assets\/audio\/ui\/[a-z0-9-]+\.m4a$/.test(p.audio))
    .slice(0, 30);
  return { prompts, praise: list('praise'), right: list('right'), wrong: list('wrong') };
}

async function getJson(url) {
  const res = await fetch(url);
  if (!res.ok) throw new Error(`Could not load ${url} (${res.status})`);
  return res.json();
}

const isBlob = (v) => typeof Blob !== 'undefined' && v instanceof Blob;

/** The picture a word shows until it has its own: the app's built-in picture, or the family's own app
 *  picture once they have set one (Settings → সাজাই). It stays marked as a placeholder either way. */
const placeholderPicture = (own) => ({ kind: 'image', src: PLACEHOLDER_PICTURE, ...(isBlob(own) ? { blob: own } : {}), placeholder: true });

/** The stock picture of a word: its image file, or the placeholder until one is added. */
function stockPicture(w, own) {
  if (typeof w.image === 'string' && w.image && !w.placeholder) return { kind: 'image', src: w.image, placeholder: false };
  return placeholderPicture(own);
}

function wordEntry(base, media) {
  const photo = isBlob(media?.imageBlob) ? media.imageBlob : null;
  const voice = isBlob(media?.audioBlob) ? media.audioBlob : null;
  const spell = isBlob(media?.spellingBlob) ? media.spellingBlob : null;
  return {
    ...base,
    picture: photo ? { kind: 'photo', blob: photo } : base.stockPicture,
    audio: voice || base.stockAudio,
    spelling: spell || base.stockSpelling,
    ownPhoto: !!photo,
    ownVoice: !!voice,
    ownSpelling: !!spell,
    spellingClass: base.word ? spellingClass(base.word) : null,
  };
}

/**
 * One letter card. `rec` is the letter's personal record, if any.
 *   allWords      every card of the letter, in the grown-up's order: the first card is the default
 *   words         the same list (the main screen and the games use words[0])
 *   naturalOrder  the ids in the data's order, then the family's own cards: an order like this is not stored
 *   removedWords  stock cards the grown-up deleted (they can be brought back)
 * A changed text retires the stock recordings, which say the old word. `own` is the family's app
 * picture, if any: it stands in for every missing picture.
 */
export function letterCard(stock, rec, own = null) {
  const o = rec || {};
  const removed = new Set(Array.isArray(o.removed) ? o.removed : []);
  const stockWords = stock.words.map((w) => {
    const ch = o.words?.[w.id] || {};
    const text = typeof ch.word === 'string' ? ch.word : w.word;
    const changed = text !== w.word;
    const hasStockPicture = typeof w.image === 'string' && !w.placeholder;
    return wordEntry({
      id: w.id,
      word: text,
      stockText: w.word,
      textChanged: changed,
      meaning: typeof ch.meaning === 'string' ? ch.meaning : w.meaning || '',
      stockMeaning: w.meaning || '',
      note: w.note || '',
      source: 'stock',
      hasStockPicture,
      noImage: !!ch.noImage,
      stockPicture: ch.noImage ? placeholderPicture(own) : stockPicture(w, own),
      stockAudio: changed ? null : w.audio || null,
      stockSpelling: changed ? null : w.spelling || null,
    }, ch);
  });
  const ownWords = (Array.isArray(o.customWords) ? o.customWords : []).map((w) => wordEntry({
    id: w.id,
    word: typeof w.word === 'string' ? w.word : '',
    stockText: '',
    textChanged: false,
    meaning: w.meaning || '',
    stockMeaning: '',
    note: '',
    source: 'custom',
    hasStockPicture: false,
    noImage: false,
    stockPicture: placeholderPicture(own),
    stockAudio: null,
    stockSpelling: null,
  }, w));
  let live = [...stockWords.filter((w) => !removed.has(w.id)), ...ownWords];
  if (!live.length) live = [stockWords[0]];                   // a letter never ends up without a card
  const pos = new Map((Array.isArray(o.order) ? o.order : []).map((id, i) => [id, i]));
  const natural = new Map(live.map((w, i) => [w.id, i]));
  const rank = (w) => (pos.has(w.id) ? pos.get(w.id) : 10000 + natural.get(w.id));
  const ordered = [...live].sort((a, b) => rank(a) - rank(b));
  const main = ordered.find((w) => w.id === o.primary) || ordered[0];
  const inOrder = [main, ...ordered.filter((w) => w !== main)];     // the first card is always the default (an older choice moves up)
  const letterVoice = isBlob(o.letterAudioBlob) ? o.letterAudioBlob : null;
  return {
    kind: 'letter',
    id: stock.id,
    part: stock.part,
    row: stock.row,
    group: stock.group,
    letter: stock.letter,
    name: stock.name,
    letterAudio: letterVoice || stock.audio || null,
    stockLetterAudio: stock.audio || null,
    ownLetterVoice: !!letterVoice,
    allWords: inOrder,
    words: inOrder,
    naturalOrder: live.map((w) => w.id),
    main,
    mainId: main.id,
    stockMainId: stock.words[0].id,
    removedWords: stockWords.filter((w) => removed.has(w.id) && live.includes(w) === false),
    ordered: Array.isArray(o.order) && o.order.length > 0,
    updated: Number.isFinite(o.updated) ? o.updated : 0,
  };
}

/** One number card. A changed number word never plays the stock clip, which says the old word. */
export function numberCard(stock, rec) {
  const o = rec || {};
  const word = typeof o.word === 'string' && o.word ? o.word : stock.word;
  const wordChanged = word !== stock.word;
  const photo = isBlob(o.imageBlob) ? o.imageBlob : null;
  const voice = isBlob(o.numberAudioBlob) ? o.numberAudioBlob : null;
  return {
    kind: 'number',
    id: stock.id,
    n: stock.n,
    part: stock.part,
    numeral: stock.numeral,
    word,
    stockWord: stock.word,
    picture: photo ? { kind: 'photo', blob: photo }
      : stock.image ? { kind: 'image', src: stock.image } : { kind: 'amount', n: stock.n },
    audio: voice || (wordChanged ? null : stock.audio || null),
    stockAudio: stock.audio || null,
    ownPhoto: !!photo,
    ownVoice: !!voice,
    wordChanged,
    updated: Number.isFinite(o.updated) ? o.updated : 0,
  };
}

/**
 * One verse of a rhyme (a ছড়া card): its lines (fixed), its picture and its recording. A family can
 * give it their own picture (shown whole, never cut) or their own voice; the text stays as printed.
 * The first verse of a rhyme also shows the rhyme's title and author.
 */
export function verseCard(rhyme, stock, rec, own = null) {
  const o = rec || {};
  const photo = isBlob(o.imageBlob) ? o.imageBlob : null;
  const voice = isBlob(o.audioBlob) ? o.audioBlob : null;
  const ratio = stock.width && stock.height ? stock.width / stock.height : null;
  return {
    kind: 'verse',
    id: stock.id,
    rhymeId: rhyme.id,
    ownRhyme: false,
    title: rhyme.title,
    author: rhyme.author,
    n: stock.n,
    numeral: stock.numeral,
    first: stock.n === 1,
    lines: stock.lines,
    text: stock.lines.join('\n'),
    picture: photo ? { kind: 'photo', blob: photo }
      : stock.image ? { kind: 'image', src: stock.image, ratio } : placeholderPicture(own),
    // the picture on menu and settings tiles: the small copy, so a long list of rhymes stays light
    tile: photo ? { kind: 'photo', blob: photo }
      : stock.thumb ? { kind: 'image', src: stock.thumb } : stock.image ? { kind: 'image', src: stock.image } : placeholderPicture(own),
    audio: voice || stock.audio || null,
    stockAudio: stock.audio || null,
    ownPhoto: !!photo,
    ownVoice: !!voice,
    placeholderVoice: !voice && (stock.placeholder || !stock.audio),       // only the chime (or nothing) to play
    updated: Number.isFinite(o.updated) ? o.updated : 0,
  };
}

const bnNumeral = (n) => String(n).replace(/\d/g, (d) => String.fromCharCode(0x09E6 + Number(d)));

/**
 * A rhyme of the family's own (a stored record, see store.js): its name, writer and cards. Every card
 * has the family's text and, as the settings page asks for it, their voice; its picture is their own or
 * the own-rhyme picture. A card's id is its place in the rhyme: u01-01, u01-02 ...
 */
export function ownRhyme(record) {
  const rhyme = {
    id: record.id, own: true, title: record.title, author: record.author || '',
    created: Number.isFinite(record.created) ? record.created : 0,
    updated: Number.isFinite(record.updated) ? record.updated : 0,
  };
  rhyme.verses = record.verses.map((v, i) => {
    const n = i + 1;
    const photo = isBlob(v.imageBlob) ? v.imageBlob : null;
    const voice = isBlob(v.audioBlob) ? v.audioBlob : null;
    return {
      kind: 'verse',
      id: `${record.id}-${String(n).padStart(2, '0')}`,
      rhymeId: record.id,
      ownRhyme: true,
      title: rhyme.title,
      author: rhyme.author,
      n,
      numeral: bnNumeral(n),
      first: n === 1,
      lines: v.lines,
      text: v.lines.join('\n'),
      picture: photo ? { kind: 'photo', blob: photo } : { kind: 'image', src: OWN_RHYME_PICTURE, ratio: OWN_RHYME_RATIO, placeholder: true },
      tile: photo ? { kind: 'photo', blob: photo } : { kind: 'image', src: OWN_RHYME_THUMB, placeholder: true },
      audio: voice,
      stockAudio: null,
      ownPhoto: !!photo,
      ownVoice: !!voice,
      placeholderVoice: !voice,                 // only when a backup brought the text without its recording
      updated: rhyme.updated,
    };
  });
  return rhyme;
}

/**
 * The rhymes in the family's order: those the order names first, as it names them; then the rest as they
 * were (the app's in their order, then the family's own as they were made).
 */
export function orderRhymes(rhymes, order = []) {
  const at = new Map((Array.isArray(order) ? order : []).map((id, i) => [id, i]));
  return rhymes.map((r, i) => [at.has(r.id) ? at.get(r.id) : 100000 + i, r]).sort((a, b) => a[0] - b[0]).map(([, r]) => r);
}

/** The whole model: every card with its personal changes applied. `order`: the rhymes' order (settings). */
export function buildModel(stock, records = [], { placeholder = null, order = [] } = {}) {
  const byId = new Map((records || []).filter((r) => r && r.id).map((r) => [r.id, r]));
  const letters = stock.letters.map((c) => letterCard(c, byId.get(c.id), placeholder));
  const numbers = stock.numbers.map((c) => numberCard(c, byId.get(c.id)));
  const stockRhymes = (stock.rhymes || []).map((r) => ({
    id: r.id, own: false, title: r.title, author: r.author, verses: r.verses.map((v) => verseCard(r, v, byId.get(v.id), placeholder)),
  }));
  const ownRhymes = [...byId.values()]
    .filter((r) => isOwnRhymeId(r.id) && typeof r.title === 'string' && Array.isArray(r.verses) && r.verses.length)
    .sort((a, b) => Number(a.id.slice(1)) - Number(b.id.slice(1)))
    .map(ownRhyme);
  const rhymes = orderRhymes([...stockRhymes, ...ownRhymes], order);
  const verses = rhymes.flatMap((r) => r.verses);
  const cards = new Map([...letters, ...numbers, ...verses].map((c) => [c.id, c]));
  const letterByChar = new Map(letters.map((c) => [normalizeBn(c.letter), c]));
  return { letters, numbers, rhymes, verses, cards, letterByChar };
}

/** What a grown-up has changed on a card, for badges and summaries. */
export function cardChanges(card) {
  if (card.kind === 'verse') return { any: card.ownPhoto || card.ownVoice, photo: card.ownPhoto, voice: card.ownVoice };
  if (card.kind === 'number') {
    return { any: card.wordChanged || card.ownPhoto || card.ownVoice, word: card.wordChanged, photo: card.ownPhoto, voice: card.ownVoice };
  }
  const w = card.allWords;
  const photo = w.some((x) => x.ownPhoto || x.noImage);
  const voice = card.ownLetterVoice || w.some((x) => x.ownVoice || x.ownSpelling);
  const own = w.some((x) => x.source === 'custom');
  const text = w.some((x) => x.textChanged || x.meaning !== x.stockMeaning);
  const removed = card.removedWords.length > 0;
  const main = card.mainId !== card.stockMainId || card.ordered;
  return { any: photo || voice || own || text || removed || main, photo, voice, own, text, removed, main };
}

/** Every Blob the current data references, so unused object URLs can be revoked. */
export function blobsInModel(model, branding) {
  const out = [];
  if (isBlob(branding?.imageBlob)) out.push(branding.imageBlob);
  for (const card of model.letters) {
    for (const w of card.allWords) if (w.picture.kind === 'photo') out.push(w.picture.blob);
  }
  for (const card of [...model.numbers, ...(model.verses || [])]) if (card.picture.kind === 'photo') out.push(card.picture.blob);
  return out;
}

// ---- the family's state: read once, applied to the audio and the page's look -------------------------

/** Everything a family has changed: the cards (model), settings, app name and picture (branding),
 *  own recordings (clips) and the game sentences as they worded them (ui). */
export async function readFamily(store, stock) {
  const [records, settings, branding, clips, uiText] = await Promise.all([
    store.getAllCardRecords(), store.getSettings(), store.getBranding(), store.getClips(), store.getUiText(),
  ]);
  const ui = { ...effectiveUi(stock.ui, uiText), appName: branding.title };
  // their app picture stands in for missing ones; the rhymes come in their order
  return { model: buildModel(stock, records, { placeholder: branding.imageBlob, order: settings.rhymeOrder }), settings, branding, clips, ui };
}

/** Bring the audio and the page's look in line with a family's state, and let go of pictures no longer shown. */
export function applyFamily(state, audio) {
  audio.setClips(state.clips);
  audio.setUiText(state.ui);
  audio.setSpeechFallback(state.settings.speechFallback);
  audio.setOwnPartsInSpelling(state.settings.ownPartsInSpelling);
  audio.setSpellConnectors(state.settings.spellConnectors);
  applyAppearance(state.settings, state.branding);
  sweepBlobUrls(blobsInModel(state.model, state.branding));
}
