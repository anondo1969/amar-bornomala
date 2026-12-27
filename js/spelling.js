// Spelling, apart from the letters: the vowel signs (কার), হসন্ত, ফলা, রেফ, the optional connectors
// (-য়ে, যুক্ত) and punctuation; their groups; the menu's যুক্তবর্ণ with example words; and the signs
// drawn on their own. data/spelling.json is the one place for the parts (the voice scripts read it
// too) and data/sign-glyphs.json holds the signs' outlines (made by scripts/make_sign_glyphs.py).
// Both load before any module that uses them runs. Every part can be recorded by the family
// ('sign-<key>' clips) and has a stock clip at assets/audio/signs/<key>.m4a.
import { loadJson } from './text.js';

const [SPELLING, GLYPHS] = await Promise.all([loadJson('../data/spelling.json'), loadJson('../data/sign-glyphs.json').catch(() => ({}))]);

/** The stock parts, as data/spelling.json lists them. */
export const DEFAULT_PARTS = SPELLING.parts;

/** The menu's যুক্তবর্ণ: common conjuncts for early readers, each with an everyday example word. */
export const CONJUNCTS = SPELLING.conjuncts || [];

/** The written piece of a part that its example shows: া, ্য, র্ … */
export const pieceOf = (part) => ({ phola: `্${part.chars}`, reph: 'র্', hasanta: '্' })[part.group] ?? part.chars;

/** The groups as [key, title], in the order the menu and the voice page show them. */
export const GROUPS = (SPELLING.groups || []).map((g) => [g.key, g.title]);

export const SIGN_CLIPS = {};       // 'sign-<key>' → { key, group, chars, label, speak, sign, stock }
export const SIGN_KEY_BY_CHAR = {}; // a vowel sign, হসন্ত or punctuation character → 'sign-<key>'
export const KAR_KEY = {};          // vowel sign → part key
export const PHOLA_KEY = {};        // consonant written as a ফলা → part key
export const PUNCT_KEY = {};        // punctuation character → part key

const glyph = (p) => ({ kar: `◌${p.chars}`, hasanta: '◌্', phola: `◌্${p.chars}`, reph: 'র্◌', connector: '', punct: [...p.chars].join(' ') })[p.group] ?? p.chars;

/** Replace the parts (from data/spelling.json); unknown groups and malformed entries are ignored. */
export function setSpellingParts(list) {
  const valid = (Array.isArray(list) ? list : []).filter((p) => p && /^[a-z][a-z-]{0,20}$/.test(p.key)
    && GROUPS.some(([g]) => g === p.group) && typeof p.label === 'string' && typeof p.speak === 'string');
  if (!valid.length) return;
  for (const o of [SIGN_CLIPS, SIGN_KEY_BY_CHAR, KAR_KEY, PHOLA_KEY, PUNCT_KEY]) for (const k of Object.keys(o)) delete o[k];
  for (const p of valid) {
    const chars = typeof p.chars === 'string' ? p.chars : '';
    SIGN_CLIPS[`sign-${p.key}`] = { ...p, chars, sign: glyph({ ...p, chars }), stock: `assets/audio/signs/${p.key}.m4a` };
    if (p.group === 'kar') for (const c of chars) { KAR_KEY[c] = p.key; SIGN_KEY_BY_CHAR[c] = `sign-${p.key}`; }
    if (p.group === 'hasanta') SIGN_KEY_BY_CHAR['্'] = `sign-${p.key}`;
    if (p.group === 'phola') for (const c of chars) PHOLA_KEY[c] = p.key;
    if (p.group === 'punct') for (const c of chars) { PUNCT_KEY[c] = p.key; SIGN_KEY_BY_CHAR[c] = `sign-${p.key}`; }
  }
}

export const partDef = (key) => SIGN_CLIPS[`sign-${key}`] || null;

setSpellingParts(DEFAULT_PARTS);

// ---- the signs drawn on their own: a sign written alone gets a dotted circle (◌) from the browser ----

/** Each sign's outline from the app's font, filled with currentColor. */
export const SIGN_GLYPHS = GLYPHS;

const NS = 'http://www.w3.org/2000/svg';

/** An <svg> for a sign part (e.g. 'aa', 'ja-phola', 'reph'), or null if there is none. */
export function signGlyph(key, { size = null, label = null } = {}) {
  const g = SIGN_GLYPHS[key];
  if (!g || typeof document === 'undefined') return null;
  const svg = document.createElementNS(NS, 'svg');
  svg.setAttribute('viewBox', g.vb.join(' '));
  svg.setAttribute('class', 'part-svg');
  if (size) svg.style.height = typeof size === 'number' ? `${size}px` : size;
  if (label) { svg.setAttribute('role', 'img'); svg.setAttribute('aria-label', label); } else svg.setAttribute('aria-hidden', 'true');
  const path = document.createElementNS(NS, 'path');
  path.setAttribute('d', g.d);
  path.setAttribute('fill', 'currentColor');
  svg.append(path);
  return svg;
}
