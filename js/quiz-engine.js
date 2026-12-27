// Test logic, without any DOM. Tested in tests/unit/logic.test.mjs.
//
// Tests:
//   number    listen, then touch the number     the counting game's levels and answers (below), by ear
//   letter    listen, then touch the letter     vowels: easy or hard; consonants: nine levels and চূড়ান্ত
//   spelling  see a picture, touch its word     the same letter groups as the listening game
//   mixed     listen: a letter or a number      everything visited so far
//   count     count the things in a picture,    ten levels of ten numbers (১–১০ … ৯১–১০০), and
//             then touch their number           চূড়ান্ত, the final test, with all of ১–১০০;
//                                               easy: two neighbours, hard: five of the level
//
// Letter groups (the same rule for letter and picture–word tests):
//   vowels, easy           pairs অ–আ, ই–ঈ, উ–ঊ, এ–ঐ, ও–ঔ; ঋ comes with one other vowel
//   vowels, hard           two groups, অ আ ই ঈ উ and ঊ ঋ এ ঐ ও ঔ: `letterChoices` letters of the group (3 by default)
//   consonants, স্তর ১–৯    one level each: ক–ঙ, চ–ঞ, ট–ণ, ত–ন, প–ম, য র ল, শ ষ স হ, ড় ঢ় য়, ৎ ং ঃ ঁ
//                          (5, 5, 5, 5, 5, 3, 4, 3, 4 letters): `letterChoices` letters of the level (3 by default)
//   consonants, চূড়ান্ত      the final level: five random choices from all 39
// Never more tiles than a group has letters.

export const SOUND_ALIKE = [['ই', 'ঈ'], ['উ', 'ঊ'], ['জ', 'য'], ['ন', 'ণ'], ['শ', 'ষ', 'স']];

export function shuffle(list, rng = Math.random) {
  const a = [...list];
  for (let i = a.length - 1; i > 0; i--) {
    const j = Math.floor(rng() * (i + 1));
    [a[i], a[j]] = [a[j], a[i]];
  }
  return a;
}

export const sample = (list, n, rng = Math.random) => shuffle(list, rng).slice(0, Math.max(0, n));
export const pick = (list, rng = Math.random) => list[Math.floor(rng() * list.length)];

/**
 * A shuffle bag for the game's words: every item comes once, in a random order, before any item
 * comes back, and never the same item twice in a row, even when the bag is refilled.
 * next(items) takes the current list (a family may have changed it since); reset() starts a new
 * bag but remembers the last item, so a new game does not open with it; state() and restore()
 * let the order survive a reload.
 */
export function makeBag(rng = Math.random) {
  let order = [];
  let last = null;
  return {
    next(items) {
      if (!items?.length) return null;
      const byId = new Map(items.map((x) => [x.id, x]));
      order = order.filter((id) => byId.has(id));
      if (!order.length) {
        order = shuffle([...byId.keys()], rng);
        const end = order.length - 1;                              // items are drawn from the end
        if (end > 0 && order[end] === last) [order[0], order[end]] = [order[end], order[0]];
      }
      last = order.pop();
      return byId.get(last);
    },
    reset() { order = []; },
    state() { return { order: [...order], last }; },
    restore(saved) {
      if (!saved || !Array.isArray(saved.order)) return;
      order = saved.order.filter((id) => typeof id === 'string');
      last = typeof saved.last === 'string' ? saved.last : null;
    },
  };
}

/** The counting game's levels, which the listening number game shares: level 1 is ১–১০ … level 10 is ৯১–১০০,
 *  and level 11, চূড়ান্ত (the final test, best played last), has every number from ১ to ১০০, with the same easy
 *  and hard rules. */
export const COUNT_LEVELS = 10;
export const COUNT_FINAL = COUNT_LEVELS + 1;
export function countRange(level) {
  const l = Math.min(COUNT_FINAL, Math.max(1, Math.round(Number(level)) || 1));
  return l === COUNT_FINAL ? [1, 100] : [(l - 1) * 10 + 1, l * 10];
}

/** The consonant games' levels (স্তর), in chart order. They differ in size on purpose: each is a
 *  row of the chart a child learns together. After them comes চূড়ান্ত, the final level, with all 39. */
export const CONSONANT_LEVELS = Object.freeze([
  ['ক', 'খ', 'গ', 'ঘ', 'ঙ'], ['চ', 'ছ', 'জ', 'ঝ', 'ঞ'], ['ট', 'ঠ', 'ড', 'ঢ', 'ণ'], ['ত', 'থ', 'দ', 'ধ', 'ন'], ['প', 'ফ', 'ব', 'ভ', 'ম'],
  ['য', 'র', 'ল'], ['শ', 'ষ', 'স', 'হ'], ['ড়', 'ঢ়', 'য়'], ['ৎ', 'ং', 'ঃ', 'ঁ'],
].map((level) => Object.freeze(level.map((x) => x.normalize('NFC')))));
export const LETTER_FINAL = CONSONANT_LEVELS.length + 1;          // 10: চূড়ান্ত
export const FINAL_TILES = 5;                                      // the final level always offers five letters
export const LETTER_TILES = 3;                                     // the other letter groups: three, unless a grown-up chose more

/** A consonant level from 1 to চূড়ান্ত (anything else is held to the nearest). */
export const letterLevel = (level) => Math.min(LETTER_FINAL, Math.max(1, Math.round(Number(level)) || 1));

/** The consonants of a level, in chart order; চূড়ান্ত has all of them. */
export function consonantLevel(model, level) {
  const consonants = model.letters.filter((c) => c.part === 'consonant');
  const l = letterLevel(level);
  if (l === LETTER_FINAL) return consonants;
  const letters = new Set(CONSONANT_LEVELS[l - 1]);
  return consonants.filter((c) => letters.has(c.letter.normalize('NFC')));
}

/** The cards a test draws its questions from. ০ (শূন্য) is a card only: no test asks for it or offers it. */
export function poolFor(type, { model, state, category, level }) {
  const vowels = model.letters.filter((c) => c.part === 'vowel');
  const consonants = model.letters.filter((c) => c.part === 'consonant');
  const numbers = (hard) => model.numbers.filter((c) => (hard ? c.n >= 31 : c.n >= 1 && c.n <= 30));
  switch (type) {
    case 'letter':
    case 'spelling':
      return category === 'vowel' ? vowels : consonantLevel(model, level);
    case 'number':                                       // the listening number game has the counting game's levels
    case 'count': {
      const [lo, hi] = countRange(level);
      return model.numbers.filter((c) => c.n >= lo && c.n <= hi);
    }
    case 'mixed': {
      const letters = [];
      if (state.visited.has('vowels')) letters.push(...vowels);
      if (state.visited.has('consonants')) letters.push(...consonants);
      if (!letters.length) letters.push(...vowels);
      return [...letters, ...numbers(state.lastNumberPart === 2)];
    }
    default:
      return [];
  }
}

/** A vowel's group (see the table at the top): its pair (easy) or its half of the vowels (hard).
 *  Consonants have no groups of their own: their level is the group (`consonantLevel`). */
export function groupFor(target, { model, category, difficulty, rng = Math.random }) {
  if (target.kind !== 'letter' || category !== 'vowel') return null;
  const vowels = model.letters.filter((c) => c.part === 'vowel');
  const i = vowels.findIndex((c) => c.id === target.id);
  if (difficulty === 'hard') return i < 5 ? vowels.slice(0, 5) : vowels.slice(5);
  const pairs = [[0, 1], [2, 3], [4, 5], [6], [7, 8], [9, 10]];
  const pair = pairs.find((g) => g.includes(i)) || [i];
  if (pair.length === 1) return [target, pick(vowels.filter((c) => c.id !== target.id), rng)];
  return pair.map((k) => vowels[k]);
}

/** How many letters a vowel's hard group or a consonant level offers: the grown-up's choice, three by default. */
export const letterTiles = (settings = {}) => Math.max(2, Math.round(Number(settings.letterChoices)) || LETTER_TILES);

const keyOf = (c) => (c.kind === 'letter' ? `L${c.letter}` : `N${c.n}`);

function withoutSoundAlike(target, candidates) {
  const group = SOUND_ALIKE.find((g) => g.includes(target.letter));
  return group ? candidates.filter((c) => !group.includes(c.letter)) : candidates;
}

/**
 * The answer cards for one question. Letter and picture–word tests use the letter group (`letterOptions`);
 * the listening number test answers like the counting game (`countOptions`); the mixed test offers
 * `settings.choices` random cards, always letters and numbers mixed.
 */
export function optionsFor(target, pool, { model, settings = {}, type, category, difficulty, level, rng = Math.random, history = {}, next }) {
  if (type === 'count' || type === 'number') return countOptions(target, pool, { difficulty, rng, history, next });
  if (type === 'letter' || type === 'spelling') return letterOptions(target, pool, { model, settings, type, category, difficulty, level, rng, history });
  const count = Math.max(2, settings.choices || 4);
  const others = pool.filter((c) => keyOf(c) !== keyOf(target));
  if (type === 'mixed') {
    const other = others.filter((c) => c.kind !== target.kind);
    const same = others.filter((c) => c.kind === target.kind);
    const nOther = Math.min(other.length, Math.ceil((count - 1) / 2));
    const picked = [...sample(other, nOther, rng), ...sample(same, count - 1 - nOther, rng)];
    return shuffle([target, ...picked], rng);
  }
  return shuffle([target, ...sample(others, count - 1, rng)], rng);
}

/**
 * The answer letters for a listening or picture–word question (see the table at the top):
 *   vowels, easy          the target's pair
 *   vowels, hard          `letterTiles` of the target's group: three by default
 *   consonants, স্তর ১–৯   `letterTiles` of the level: three by default
 *   consonants, চূড়ান্ত    five from all 39; in the listening game without similar-sounding letters
 *                         (জ/য, ন/ণ, শ/ষ/স) unless a grown-up allows them
 * A level's own letters all come, sound-alike or not: শ ষ স হ is a level of its own. Never more tiles
 * than the group has; the letters offered least so far in the round come first (`history`, one per
 * round), so a round does not keep offering the same ones; the order is random.
 */
export function letterOptions(target, pool, { model, settings = {}, type, category, difficulty, level, rng = Math.random, history = {} }) {
  if (category === 'vowel') {
    const group = groupFor(target, { model, category, difficulty, rng });
    return difficulty === 'hard' ? leastOffered(target, group, letterTiles(settings), history, rng) : shuffle(group, rng);
  }
  if (letterLevel(level) !== LETTER_FINAL) return leastOffered(target, pool, letterTiles(settings), history, rng);
  let candidates = pool.filter((c) => c.id !== target.id);
  if (type === 'letter' && !settings.soundAlikeDistractors) candidates = withoutSoundAlike(target, candidates);
  return leastOffered(target, [target, ...candidates], FINAL_TILES, history, rng);
}

/** `n` cards of `group` (never more than it has), the target among them, in a random order; the cards
 *  offered least so far (`history.shown`) come first. */
function leastOffered(target, group, n, history, rng) {
  const shown = history.shown || (history.shown = new Map());
  const others = shuffle(group.filter((c) => c.id !== target.id), rng)
    .sort((a, b) => (shown.get(a.id) || 0) - (shown.get(b.id) || 0));       // a stable sort: still random among equals
  const options = shuffle([target, ...others.slice(0, Math.max(1, n) - 1)], rng);
  for (const c of options) shown.set(c.id, (shown.get(c.id) || 0) + 1);
  return options;
}

/**
 * The answers for a counting question, and for the listening number game, which has the same levels and answers.
 *   easy  two neighbouring numbers, the smaller first (৪, ৫): the target and the number just below or
 *         above it, whichever fits the level, by chance. The same pair does not come twice in a row,
 *         unless it cannot be helped: with `next` (the next question's number) known, a pair the next
 *         number cannot avoid (the first and last of a level have only one) is left for it.
 *   hard  five of the level's numbers in a random order, the target among them; the numbers offered
 *         least so far in the round come first, so a round does not keep offering the same ones.
 * `history` belongs to one round: it remembers the last pair and how often each number was offered.
 */
export function countOptions(target, pool, { difficulty, rng = Math.random, history = {}, next = null } = {}) {
  const byN = new Map(pool.map((c) => [c.n, c]));
  if (difficulty === 'easy') {
    const pairsOf = (c) => [c.n - 1, c.n].filter((lo) => byN.has(lo) && byN.has(lo + 1));   // a pair by its lower number
    const pairs = pairsOf(target);
    if (!pairs.length) return [target];
    const nextOnly = next && pairsOf(next).length === 1 ? pairsOf(next)[0] : null;      // the pair the next number must have
    const best = pairs.filter((lo) => lo !== history.lastPair && lo !== nextOnly);
    const fresh = pairs.filter((lo) => lo !== history.lastPair);
    const lo = pick(best.length ? best : fresh.length ? fresh : pairs, rng);
    history.lastPair = lo;
    return [byN.get(lo), byN.get(lo + 1)];
  }
  const shown = history.shown || (history.shown = new Map());
  const others = shuffle(pool.filter((c) => c.id !== target.id), rng)
    .sort((a, b) => (shown.get(a.n) || 0) - (shown.get(b.n) || 0));       // a stable sort: still random among equals
  const options = shuffle([target, ...others.slice(0, 4)], rng);
  for (const c of options) shown.set(c.n, (shown.get(c.n) || 0) + 1);
  return options;
}

/**
 * Questions for a round: the pool shuffled like a deck of cards, so nothing
 * repeats until every card has been asked, and never the same card twice in a row.
 */
export function roundTargets(pool, length, rng = Math.random) {
  const out = [];
  let deck = [];
  while (out.length < length && pool.length) {
    if (!deck.length) deck = shuffle(pool, rng);
    const last = out[out.length - 1];
    let i = deck.findIndex((c) => !last || c.id !== last.id || pool.length === 1);
    if (i < 0) { deck = shuffle(pool, rng); continue; }
    out.push(deck.splice(i, 1)[0]);
  }
  return out;
}

/**
 * The cards of a letter the games may use: only its default card, or all of
 * them when the grown-up allows it in settings. A card without a word is left out.
 */
export function gameWords(card, allCards = false) {
  return (allCards ? card.words : [card.words[0]]).filter((w) => w.word);
}

/**
 * A picture–word question: the target shows one of its game cards, every
 * option letter offers one word, and no two options read the same.
 */
export function pictureWordQuestion(target, optionCards, rng = Math.random, allCards = false) {
  const own = gameWords(target, allCards);
  const targetWord = pick(own.length ? own : target.words, rng);
  const used = new Set([targetWord.word]);
  const options = [];
  for (const card of optionCards) {
    if (card.id === target.id) { options.push({ card, word: targetWord }); continue; }
    const choices = shuffle(gameWords(card, allCards), rng).filter((w) => !used.has(w.word));
    if (!choices.length) continue;
    used.add(choices[0].word);
    options.push({ card, word: choices[0] });
  }
  return { target: { card: target, word: targetWord }, options };
}

export const roundLengthFor = (type, settings) => (type === 'spelling' ? settings.spellingRoundLength : settings.roundLength);
