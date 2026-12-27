// Bangla text rules: letters, written blocks, spelling parts, and (at the end) how "spell it" sounds
// for a word. Pure functions, no DOM; tested in tests/unit/logic.test.mjs.
//
// Vocabulary:
//   letter unit  one keyboard letter plus the marks attached to it (vowel
//                sign, hasanta, nukta, ZWJ/ZWNJ). "কা" is one unit.
//   block        one written cluster (অক্ষর); conjuncts and signs stay
//                together. "ব্যাঙ" is two blocks: "ব্যা" and "ঙ".

import { KAR_KEY, PHOLA_KEY, PUNCT_KEY } from './spelling.js';

export const NUKTA = '\u09BC';
export const HASANTA = '\u09CD';
const ZWJ = '\u200D';
const ZWNJ = '\u200C';
export const VOWEL_SIGNS = new Set(['া', 'ি', 'ী', 'ু', 'ূ', 'ৃ', 'ৄ', 'ে', 'ৈ', 'ো', 'ৌ', 'ৗ']);
/** ং ঃ ঁ: letters of the chart that are written as marks. */
export const SIGNS = new Set(['ং', 'ঃ', 'ঁ']);
/** Independent vowel → its vowel sign (কার). */
export const VOWEL_TO_SIGN = new Map([['আ', 'া'], ['ই', 'ি'], ['ঈ', 'ী'], ['উ', 'ু'], ['ঊ', 'ূ'], ['ঋ', 'ৃ'], ['এ', 'ে'], ['ঐ', 'ৈ'], ['ও', 'ো'], ['ঔ', 'ৌ']]);

export function normalizeBn(value = '') {
  return String(value).normalize('NFC');
}

function isBase(ch) {
  const cp = ch.codePointAt(0);
  // independent vowels and consonants, khanda ta, and the nukta letters
  return (cp >= 0x0985 && cp <= 0x09B9) || cp === 0x09CE || cp === 0x09DC || cp === 0x09DD || cp === 0x09DF || cp === 0x09F0 || cp === 0x09F1;
}

/** Strip attached marks from a unit, keeping the nukta: "কা" → "ক", "ড়ি" → "ড়". */
export function baseOf(unit) {
  return [...normalizeBn(unit)].filter((ch) => isBase(ch) || ch === NUKTA || SIGNS.has(ch)).join('');
}

/** Split a word into letter units (spaces and punctuation are dropped). */
export function splitLetterUnits(word = '') {
  const chars = [...normalizeBn(word)];
  const out = [];
  for (let i = 0; i < chars.length; i++) {
    const ch = chars[i];
    if (VOWEL_SIGNS.has(ch) || ch === HASANTA || ch === ZWJ || ch === ZWNJ || ch === NUKTA) {
      if (out.length) out[out.length - 1] += ch;
      continue;
    }
    if (SIGNS.has(ch)) { out.push(ch); continue; }
    if (isBase(ch)) {
      let unit = ch;
      if (chars[i + 1] === NUKTA) unit += chars[++i];
      out.push(unit);
    }
  }
  return out;
}


/**
 * The spoken spelling of a word, in reading order: letters by name, vowel
 * signs and hasanta by name. "কলা" → ক, ল, া   "ব্যাঙ" → ব, ্, য, া, ঙ
 */
export function spellingTokens(word = '') {
  const out = [];
  for (const unit of splitLetterUnits(word)) {
    const chars = [...unit];
    let base = '';
    for (const ch of chars) {
      if (isBase(ch) || ch === NUKTA || SIGNS.has(ch)) base += ch;
    }
    if (base) out.push({ type: 'letter', value: normalizeBn(base) });
    for (const ch of chars) {
      if (VOWEL_SIGNS.has(ch) || ch === HASANTA) out.push({ type: 'sign', value: ch });
    }
  }
  return out;
}

const CONSONANT = /[\u0995-\u09B9\u09DC\u09DD\u09DF]/u;
const VOWEL_LETTER = /[\u0985-\u0994]/u;

/**
 * A word as spoken spelling parts, the way children spell aloud:
 *   { kind: 'letter', value }      a letter, said by its name (conjunct members too)
 *   { kind: 'sign', key, joins? }  a কার, ফলা, রেফ, হসন্ত, connector or punctuation mark
 *   { kind: 'gap' }                a space between words
 * কার follow the letter directly. A ফলা, রেফ or visible হসন্ত takes the connector
 * "-য়ে" ("ক-য়ে ল-ফলা"); a যুক্তবর্ণ lists its letters and then "যুক্ত" (ন্ত: "ন, ত, যুক্ত").
 * Without connectors: "ক, ল-ফলা" and "ন, ত". A হসন্ত inside a যুক্তবর্ণ is never said.
 * Doubled consonants (ন্ন, ম্ম) and ম্ব count as যুক্তবর্ণ, not ফলা.
 */
export function spellingParts(word = '', { connectors = true } = {}) {
  const ch = [...normalizeBn(word)];
  const out = [];
  const isCons = (c) => !!c && CONSONANT.test(c);
  const unitAt = (i) => (ch[i + 1] === NUKTA ? [ch[i] + NUKTA, i + 2] : [ch[i], i + 1]);
  const sign = (key, joins = false) => ({ kind: 'sign', key, ...(joins ? { joins: true } : {}) });
  let i = 0;
  while (i < ch.length) {
    const c = ch[i];
    if (c === ZWJ || c === ZWNJ) { i++; continue; }
    if (/\s/u.test(c)) { if (out.length && out[out.length - 1].kind !== 'gap') out.push({ kind: 'gap' }); i++; continue; }
    if (isCons(c)) {
      let [unit, j] = unitAt(i);
      let reph = false;
      if (unit === 'র' && ch[j] === HASANTA && isCons(ch[j + 1])) { reph = true; [unit, j] = unitAt(j + 1); }
      const members = [unit];
      let visible = false;
      for (;;) {
        if (ch[j] === ZWJ && ch[j + 1] === HASANTA && isCons(ch[j + 2])) j += 1;       // র‍্য and similar
        if (ch[j] !== HASANTA) break;
        if (isCons(ch[j + 1])) { const [u, k] = unitAt(j + 1); members.push(u); j = k; continue; }
        visible = true; j += 1; if (ch[j] === ZWNJ) j += 1;
        break;
      }
      const tail = [];
      while (members.length > 1) {
        const last = members[members.length - 1], prev = members[members.length - 2];
        if (!PHOLA_KEY[last] || last === prev || (last === 'ব' && prev === 'ম')) break;
        tail.unshift(members.pop());
      }
      for (const m of members) out.push({ kind: 'letter', value: m });
      if (members.length > 1 && connectors) out.push(sign('jukto'));
      for (const t of tail) { if (connectors) out.push(sign('ye', true)); out.push(sign(PHOLA_KEY[t])); }
      if (reph) { if (connectors) out.push(sign('ye', true)); out.push(sign('reph')); }
      if (visible) { if (connectors) out.push(sign('ye', true)); out.push(sign('hasanta')); }
      i = j;
      while (i < ch.length && KAR_KEY[ch[i]]) out.push(sign(KAR_KEY[ch[i++]]));
      continue;
    }
    if (VOWEL_LETTER.test(c) || SIGNS.has(c) || c === 'ৎ') { out.push({ kind: 'letter', value: c }); i++; continue; }
    if (KAR_KEY[c]) { out.push(sign(KAR_KEY[c])); i++; continue; }
    if (c === HASANTA) { out.push(sign('hasanta')); i++; continue; }
    if (PUNCT_KEY[c]) { out.push(sign(PUNCT_KEY[c])); i++; continue; }
    i++;                                             // digits, Latin letters and the like are not spelled
  }
  while (out.length && out[out.length - 1].kind === 'gap') out.pop();
  return out;
}

/** Spoken parts as text: "ক-য়ে ল-ফলা, আ-কার, দন্ত্য ন, দন্ত্য ত, যুক্ত". */
export function spellingTextOf(parts, nameOf, labelOf) {
  let text = '';
  let joined = false;
  for (const p of parts) {
    if (p.kind === 'gap') { text += '; '; joined = false; continue; }
    const t = p.kind === 'letter' ? nameOf(p.value) : labelOf(p.key);
    if (p.joins) { text += `-${String(t).replace(/^-/, '')}`; joined = true; continue; }
    text += joined ? ` ${t}` : (text && !text.endsWith('; ') ? `, ${t}` : t);
    joined = false;
  }
  return text;
}

/**
 * Whether a word contains the letter in its full form: as a letter of its own or inside a
 * যুক্তবর্ণ, but not only as a কার, ফলা or রেফ. New and changed card words must pass this.
 */
export function containsLetterFully(word, letter) {
  const target = normalizeBn(letter);
  return spellingParts(word, { connectors: false }).some((p) => p.kind === 'letter' && p.value === target);
}

/**
 * How a word could be spelled with the chart letters:
 *   full      only chart letters
 *   sign      has vowel signs but no conjuncts
 *   conjunct  has a conjunct (hasanta)
 */
export function spellingClass(word = '') {
  const text = normalizeBn(word);
  if (text.includes(HASANTA)) return 'conjunct';
  if ([...text].some((ch) => VOWEL_SIGNS.has(ch))) return 'sign';
  return 'full';
}

/** Split a word into written blocks for display and highlighting. */
export function splitWrittenBlocks(word = '') {
  const chars = [...normalizeBn(word)];
  const blocks = [];
  let current = '';
  let joinNext = false;
  const flush = () => { if (current) { blocks.push(current); current = ''; } };
  for (const ch of chars) {
    if (VOWEL_SIGNS.has(ch) || ch === NUKTA || ch === ZWJ || ch === ZWNJ || SIGNS.has(ch)) {
      current += ch;
      continue;
    }
    if (ch === HASANTA) { current += ch; joinNext = true; continue; }
    if (isBase(ch)) {
      if (current && !joinNext) flush();
      current += ch;
      joinNext = false;
      continue;
    }
    flush();
    blocks.push(ch);
    joinNext = false;
  }
  flush();
  return blocks;
}

/** Does a written block contain the chart letter `letter`? ("ড়া" contains ড়, not ড.) */
export function blockHasLetter(block, letter) {
  const target = normalizeBn(letter);
  return splitLetterUnits(block).some((unit) => baseOf(unit) === target);
}

/**
 * Blocks of `word`, each flagged when it shows `letter`. A vowel card also
 * lights the block carrying its vowel sign (কার) when the word writes the
 * vowel as a sign, e.g. আ in মা.
 */
export function highlightBlocks(word, letter) {
  const blocks = splitWrittenBlocks(word);
  const target = normalizeBn(letter || '');
  const hits = blocks.map((b) => !!target && blockHasLetter(b, target));
  if (!hits.some(Boolean) && VOWEL_TO_SIGN.has(target)) {
    const sign = VOWEL_TO_SIGN.get(target);
    blocks.forEach((b, i) => { if ([...normalizeBn(b)].includes(sign)) hits[i] = true; });
  }
  return blocks.map((text, i) => ({ text, hit: hits[i] }));
}

/** Written blocks of a word, marking those containing `piece` (a কার, ফলা, রেফ or যুক্তবর্ণ): ডা · ক্তা · র. */
export function markBlocks(word, piece) {
  const target = normalizeBn(piece || '');
  return splitWrittenBlocks(word).map((text) => ({ text, hit: !!target && normalizeBn(text).includes(target) }));
}

const BANGLA_RANGE = /[\u0980-\u09FF]/u;
// Bangla letters and marks, spaces, and a little punctuation.
const WORD_CHARS = /^[\u0980-\u09FF\u200C\u200D \-'’]+$/u;
const TITLE_CHARS = /^[\u0980-\u09FF\u200C\u200D \-'’।!?–—,]+$/u;

function tidy(value) {
  return normalizeBn(String(value ?? ''))
    .replace(/[\u0000-\u001F\u007F-\u009F\u2028\u2029]/gu, '')
    .replace(/\s+/gu, ' ')
    .trim();
}

export const WORD_MAX = 24;
export const TITLE_MAX = 40;

/** A card word: Bangla only, 1 to 24 characters. Returns null when invalid. */
export function cleanWord(value) {
  const text = tidy(value);
  if (!text || [...text].length > WORD_MAX) return null;
  if (!BANGLA_RANGE.test(text) || !WORD_CHARS.test(text)) return null;
  return text;
}

/** A card's meaning: a short plain note in any language, up to 60 characters. '' clears it; null if invalid. */
export function cleanMeaning(value) {
  if (typeof value !== 'string') return null;
  const text = value.normalize('NFC').replace(/\s+/g, ' ').trim();
  if (!text) return '';
  if ([...text].length > 60 || /[<>\u0000-\u001f\u007f]/.test(text)) return null;
  return text;
}

/** The app title: Bangla only, up to 40 characters. Returns null when invalid. */
export function cleanTitle(value) {
  const text = tidy(value);
  if (!text || [...text].length > TITLE_MAX) return null;
  if (!BANGLA_RANGE.test(text) || !TITLE_CHARS.test(text)) return null;
  return text;
}

// ---- how "spell it" sounds for a word: the audio manager plays it, the settings page explains it ----

/**
 * Returns { mode, parts, own, clip }:
 *   'own'   the word's own spelling recording (made in the card editor), in `clip`
 *   'parts' built from letter names, কার, ফলা, রেফ, হসন্ত, connectors and punctuation,
 *           in reading order; `own` counts how many of those parts are family recordings
 *   'stock' the ready-made spelling recording that ships with the app, in `clip`
 * Recorded parts win over the ready-made recording. The ready-made recording has no
 * connectors, so when connectors are on, a word that needs them (a ফলা, রেফ, visible হসন্ত
 * or যুক্তবর্ণ) is built from parts.
 * `useOwn` off (Settings → কণ্ঠ: বানানে আমার রেকর্ড করা কণ্ঠ ব্যবহার করি) uses no family
 * recording at all: not the word's own spelling, not a recorded letter or sign. The word is
 * spelled by its ready-made recording, or from the app's own letter and sign clips (audio.js),
 * and `own` is 0.
 */
export function spellingPlan(word, model, clips = {}, useOwn = true, connectors = true) {
  if (word.ownSpelling && useOwn) return { mode: 'own', parts: [], own: 0, clip: word.spelling };
  const parts = spellingParts(word.word, { connectors });
  const own = useOwn ? parts.filter((p) => (p.kind === 'letter'
    ? model.letterByChar.get(p.value)?.ownLetterVoice
    : p.kind === 'sign' && !!clips[`sign-${p.key}`])).length : 0;
  const needsConnectors = parts.some((p) => p.key === 'ye' || p.key === 'jukto');
  const stock = word.ownSpelling ? word.stockSpelling : word.spelling;   // the family's own recording is set aside
  if (own || needsConnectors) return { mode: 'parts', parts, own };
  if (stock) return { mode: 'stock', parts, own, clip: stock };
  return { mode: 'parts', parts, own };
}
