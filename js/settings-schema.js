// Everything a family can change, and how it is checked: settings, the app's name and picture sizes,
// recordings' keys, the look (settings → CSS custom properties, at the end) and the games' sentences
// (the stock wording or the family's own, at the end). Everything read from storage or a backup file
// goes through the sanitize functions here, so an edited or hostile backup cannot set, say, a round of
// a million questions or a 5,000 px letter.

import { SIGN_CLIPS } from './spelling.js';
import { T } from './text.js';
export const DEFAULT_SETTINGS = Object.freeze({
  // whole child screen
  displayMode: 'auto',         // auto | custom
  displayScale: 100,           // percent, used when displayMode is custom
  // the learning card (slate)
  cardScale: 100,              // percent
  letterFontSize: 104,         // px at 100 %
  wordFontSize: 50,            // px at 100 %
  cardImageWidth: 150,         // px, the rectangular picture box
  cardImageHeight: 104,        // px
  // tests
  letterChoices: 3,            // 3 | 4 | 5 | 6: tiles in a vowel game's hard groups and the consonant levels ১–৯ (never more than a group has)
  choices: 4,                  // 3 | 4 | 6: tiles in the mixed letter and number game
  roundLength: 10,             // 5 | 10 | 15
  spellingRoundLength: 5,      // 3 | 5 | 8 (picture and word test)
  soundAlikeDistractors: false, // the consonants' final level may offer জ/য, ন/ণ, শ/ষ/স together
  englishDigits: false,
  gamesAllCards: false,        // games use every card of a letter, not only its default
  wrongStaysPink: true,        // a wrong answer stays pink (easier for small children)
  hintGlow: true,              // after two wrong tries the right tile glows; off: it never does
  hintPicture: true,           // listening games: a wrong answer shows the answer's picture, big; off: never
  mainOtherCards: true,        // the main screen offers the letter's other cards too
  spellConnectors: true,       // spell with the connectors -য়ে and যুক্ত
  letterScale: 100,            // percent: the big letter on the card (the picture sizes itself)
  wordScale: 100,              // percent: the word on the card
  verseScale: 100,             // percent: a rhyme's text on its card (Settings → স্লেট → ছড়ার লেখার মাপ)
  ownPartsInSpelling: true,   // the family's recordings are used in spellings: a card's own spelling, letters and sign names (off: the app's voice only)
  // behaviour
  speechFallback: true,        // an on-device Bangla voice for words that have no clip yet
  settingsLock: false,         // open settings only after holding the button
  menuLock: false,             // open the menu (সব বর্ণ, সংখ্যা ও খেলা) only after holding its button
  // the rhymes' order in the menu (Settings → ছড়া → ছড়ার ক্রম): rhyme ids, the app's (r01 ...) and the
  // family's own (u01 ...). Rhymes it does not name come after: the app's in their order, then the
  // family's own as they were made. Empty: the app's order.
  rhymeOrder: Object.freeze([]),
});

const RULES = {
  displayMode: { oneOf: ['auto', 'custom'] },
  displayScale: { min: 90, max: 170, step: 5 },
  cardScale: { min: 85, max: 140, step: 5 },
  letterFontSize: { min: 56, max: 150, step: 2 },
  wordFontSize: { min: 28, max: 72, step: 2 },
  cardImageWidth: { min: 90, max: 280, step: 5 },
  cardImageHeight: { min: 64, max: 220, step: 4 },
  letterChoices: { oneOf: [3, 4, 5, 6] },
  choices: { oneOf: [3, 4, 6] },
  roundLength: { oneOf: [5, 10, 15] },
  spellingRoundLength: { oneOf: [3, 5, 8] },
  soundAlikeDistractors: { bool: true },
  englishDigits: { bool: true },
  gamesAllCards: { bool: true },
  wrongStaysPink: { bool: true },
  hintGlow: { bool: true },
  hintPicture: { bool: true },
  mainOtherCards: { bool: true },
  spellConnectors: { bool: true },
  letterScale: { min: 70, max: 170, step: 5 },
  wordScale: { min: 70, max: 170, step: 5 },
  verseScale: { min: 70, max: 160, step: 5 },
  ownPartsInSpelling: { bool: true },
  speechFallback: { bool: true },
  settingsLock: { bool: true },
  menuLock: { bool: true },
};

export const SETTING_RULES = RULES;

const RHYME_ORDER_MAX = 300;

/** The rhymes' order: well-formed rhyme ids, each once. Ids of rhymes that no longer exist do no harm. */
export function cleanRhymeOrder(list) {
  if (!Array.isArray(list)) return [];
  return [...new Set(list.filter((id) => typeof id === 'string' && /^[ru]\d{2,3}$/.test(id)))].slice(0, RHYME_ORDER_MAX);
}

function clampStep(value, { min, max, step }) {
  if (value === null || value === '' || typeof value === 'boolean') return null;
  const n = Number(value);
  if (!Number.isFinite(n)) return null;
  const clamped = Math.max(min, Math.min(max, n));
  return Math.min(max, Math.round((clamped - min) / step) * step + min);
}

/** Older builds stored a named size (compact/comfortable/large/custom) and one square picture size. */
function upgradeLegacy(input) {
  const out = { ...input };
  if (!Object.hasOwn(out, 'displayMode') && typeof out.displaySize === 'string') {
    if (out.displaySize === 'auto') out.displayMode = 'auto';
    else {
      out.displayMode = 'custom';
      const named = { compact: 90, comfortable: 100, large: 120 }[out.displaySize];
      if (named && !Object.hasOwn(out, 'displayScale')) out.displayScale = named;
    }
  }
  if (!Object.hasOwn(out, 'cardImageWidth') && Number.isFinite(Number(out.cardImageSize))) {
    out.cardImageWidth = Math.max(140, Number(out.cardImageSize));
    out.cardImageHeight = Math.max(96, Number(out.cardImageSize));
  }
  return out;
}

export function sanitizeSettings(input) {
  const out = { ...DEFAULT_SETTINGS, rhymeOrder: [] };
  if (!input || typeof input !== 'object' || Array.isArray(input)) return out;
  const src = upgradeLegacy(input);
  if (Object.hasOwn(src, 'rhymeOrder')) out.rhymeOrder = cleanRhymeOrder(src.rhymeOrder);
  for (const [key, rule] of Object.entries(RULES)) {
    if (!Object.hasOwn(src, key)) continue;
    const value = src[key];
    if (rule.bool) {
      if (typeof value === 'boolean') out[key] = value;
    } else if (rule.oneOf) {
      const candidate = typeof rule.oneOf[0] === 'number' ? Number(value) : value;
      if (rule.oneOf.includes(candidate)) out[key] = candidate;
    } else {
      const n = clampStep(value, rule);
      if (n !== null) out[key] = n;
    }
  }
  return out;
}

export const DEFAULT_BRANDING = Object.freeze({
  title: T('app.amar_bornomala'),
  imagePath: 'assets/img/logo.webp',
  titleFontSize: 30,
  imageSize: 58,
});

export const BRANDING_RULES = {
  titleFontSize: { min: 22, max: 54, step: 1 },
  imageSize: { min: 44, max: 100, step: 2 },
};

/** Keep only well-formed size fields of a stored or restored identity. */
export function sanitizeBrandingSizes(input = {}) {
  const out = {};
  for (const [key, rule] of Object.entries(BRANDING_RULES)) {
    if (!input || !Object.hasOwn(input, key)) continue;
    const n = clampStep(input[key], rule);
    if (n !== null) out[key] = n;
  }
  return out;
}

export const TALLY_TYPES = ['number', 'mixed', 'letter', 'spelling', 'count'];

/** Keep only well-formed tally counters. */
export function sanitizeTallies(input) {
  const out = {};
  if (!input || typeof input !== 'object') return out;
  const n = (v) => (Number.isFinite(Number(v)) ? Math.max(0, Math.min(1e6, Math.floor(Number(v)))) : 0);
  for (const type of TALLY_TYPES) {
    const row = input[type];
    if (!row || typeof row !== 'object') continue;
    out[type] = { rounds: n(row.rounds), questions: n(row.questions), hints: n(row.hints) };
  }
  return out;
}

/** The prompts a grown-up can re-record. */
export const UI_CLIPS = Object.freeze({
  'listen-touch': { label: T('app.mon_diye_shono_taropor'), use: T('app.shonar_khelar_shurute'), stock: 'assets/audio/ui/listen-touch.m4a' },
  spell: { label: T('app.chhobita_dekho_taropor_thik'), use: T('app.chhobi_shobd_khelar_shurute'), stock: 'assets/audio/ui/spell.m4a' },
  'well-done': { label: T('app.sabash_khub_bhalo_hoyechhe'), use: T('app.khela_sheshe_proshongsa'), stock: 'assets/audio/ui/well-done.m4a' },
  'try-again': { label: T('app.pray_hoye_gechhe_arekobar'), use: T('app.shonar_khelay_bhul_hole'), stock: 'assets/audio/ui/try-again.m4a' },
  again: { label: T('app.arekobar_shono'), use: T('app.abar_shuni_chapole'), stock: 'assets/audio/ui/again.m4a' },
  count: { label: T('app.chhobite_gune_dekho_taropor'), use: T('app.gonar_khelar_shurute'), stock: 'assets/audio/ui/count.m4a' },   // the counting game
});

/** Vowel-sign names, used to spell any word that has no spelling recording. */
export { SIGN_CLIPS, SIGN_KEY_BY_CHAR } from './spelling.js';   // কার, ফলা, রেফ, হসন্ত, connectors, punctuation

export const NAME_CLIP = 'app-name';                        // the app's name, said when the logo is tapped
export const NAME_STOCK = 'assets/audio/ui/app-name.m4a';
export const isClipKey = (key) => Object.hasOwn(UI_CLIPS, key) || Object.hasOwn(SIGN_CLIPS, key) || key === NAME_CLIP || /^(praise|right|wrong)-[1-9]\d?$/.test(key);

// ---- the look: settings → CSS custom properties (the child page and the live previews) ----

export function appearanceVars(settings = DEFAULT_SETTINGS, branding = DEFAULT_BRANDING) {
  const s = { ...DEFAULT_SETTINGS, ...settings };
  const card = s.cardScale / 100;
  return {
    '--ui-scale': s.displayMode === 'custom' ? String(s.displayScale / 100) : '1',
    '--card-scale': String(card),
    '--letter-size': `${Math.round(s.letterFontSize * card)}px`,
    '--word-size': `${Math.round(s.wordFontSize * card)}px`,
    '--pic-w': `${Math.round(s.cardImageWidth * card)}px`,
    '--pic-h': `${Math.round(s.cardImageHeight * card)}px`,
    '--letter-scale': String((s.letterScale ?? 100) / 100),
    '--word-scale': String((s.wordScale ?? 100) / 100),
    '--verse-scale': String((s.verseScale ?? 100) / 100),
    // the logo and the name have fixed sizes: only the picture and the words are the family's
    '--brand-title-size': `${DEFAULT_BRANDING.titleFontSize}px`,
    '--brand-image-size': `${DEFAULT_BRANDING.imageSize}px`,
  };
}

/** Apply to an element (the document root by default) through CSSOM, which a strict CSP allows. */
export function applyAppearance(settings, branding, el = document.documentElement) {
  for (const [k, v] of Object.entries(appearanceVars(settings, branding))) el.style.setProperty(k, v);
  el.dataset.displayMode = settings?.displayMode === 'custom' ? 'custom' : 'auto';
}

// ---- the games' sentences: the stock wording (data/ui.json) or the family's own ----

/** The game's word lists: said at the end (praise), after a right answer, after a wrong one. */
export const LISTS = ['praise', 'right', 'wrong'];
export const LIST_ID = /^(praise|right|wrong)-([1-9]\d?)$/;
const ALLOWED = /^[\u0980-\u09FF\u0964\u0965\u200C\u200D\s.,!?;:'"‘’“”()\-–…]+$/u;
const LETTER = /[\u0985-\u09B9\u09CE\u09DC-\u09DF]/u;

/** A sentence a grown-up typed: Bangla with ordinary punctuation, up to 80 characters; otherwise null. */
export function cleanSentence(text) {
  if (typeof text !== 'string') return null;
  const t = text.normalize('NFC').replace(/\s+/g, ' ').trim();
  if (!t || t.length > 80 || !LETTER.test(t) || !ALLOWED.test(t)) return null;
  return t;
}

/** Keeps only known sentences with acceptable words (storage and backups go through this). */
export function sanitizeUiText(raw) {
  const out = { prompts: {} };
  for (const list of LISTS) out[list] = {};
  for (const [key, value] of Object.entries(raw?.prompts || {})) {
    const t = cleanSentence(value);
    if (Object.hasOwn(UI_CLIPS, key) && t) out.prompts[key] = t;
  }
  for (const list of LISTS) {
    for (const [id, value] of Object.entries(raw?.[list] || {})) {
      const t = cleanSentence(value);
      if (LIST_ID.exec(id)?.[1] === list && t) out[list][id] = t;
    }
  }
  return out;
}

/**
 * The sentences in use: the stock wording, with the family's own where they changed it.
 * `changed[key]` and `praise[i].changed` mark sentences whose stock recording says other words.
 */
export function effectiveUi(stockUi = {}, custom = {}) {
  const own = sanitizeUiText(custom);
  const prompts = {}, stockPrompts = {}, changed = {};
  for (const [key, def] of Object.entries(UI_CLIPS)) {
    stockPrompts[key] = stockUi?.prompts?.[key] || def.label;
    prompts[key] = own.prompts[key] || stockPrompts[key];
    changed[key] = prompts[key] !== stockPrompts[key];
  }
  const lists = {};
  for (const list of LISTS) {
    lists[list] = (stockUi?.[list] || []).map((p) => {
      const text = own[list][p.id] || p.text;
      return { ...p, text, stockText: p.text, changed: text !== p.text };
    });
  }
  return { prompts, stockPrompts, changed, ...lists };
}
