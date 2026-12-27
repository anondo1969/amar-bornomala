import { T } from './text.js';
// Editing a letter's cards: pure changes to its personal record, so the
// rules can be tested in Node. A letter has any number of cards (stock
// words plus the family's own); the first card in its list is the default,
// shown first on the main screen and used by the games. `card` is the model's letter card
// (content.js), `r` a writable copy of the letter's record (store.js).

/** Can this card be deleted? The default can't (so neither can a letter's only card). */
export function canDelete(card, wordId) {
  return wordId !== card.mainId && card.allWords.length > 1;
}

/** Why a card can't be deleted, in the words the settings page shows. */
export function deleteBlockedReason(card, wordId) {
  if (card.allWords.length <= 1) return T('settings-cards.ekotimatr_kard_mochha_jay');
  if (wordId === card.mainId) return T('settings-cards.dipholt_kard_mochha_jay');
  return '';
}

const find = (card, id) => card.allWords.find((w) => w.id === id) || card.removedWords?.find((w) => w.id === id);

function stockChanges(r, id) {
  r.words = r.words || {};
  r.words[id] = { ...(r.words[id] || {}) };
  return r.words[id];
}

function ownWord(r, id) {
  return (r.customWords || []).find((w) => w.id === id);
}

/** The words, pictures and meanings a grown-up can change or clear. */
export function setText(r, card, id, text) {
  const w = find(card, id);
  if (!w) return;
  if (w.source === 'custom') { const own = ownWord(r, id); if (own) own.word = text; return; }
  const ch = stockChanges(r, id);
  if (text === w.stockText) delete ch.word; else ch.word = text;
}

export function setMeaning(r, card, id, meaning) {
  const w = find(card, id);
  if (!w) return;
  if (w.source === 'custom') { const own = ownWord(r, id); if (own) { if (meaning) own.meaning = meaning; else delete own.meaning; } return; }
  const ch = stockChanges(r, id);
  if (meaning === w.stockMeaning) delete ch.meaning; else ch.meaning = meaning;
}

/** Take the picture away: first the family's own photo, then the stock picture. */
export function removePicture(r, card, id) {
  const w = find(card, id);
  if (!w) return;
  const target = w.source === 'custom' ? ownWord(r, id) : stockChanges(r, id);
  if (!target) return;
  if (target.imageBlob) { delete target.imageBlob; return; }
  if (w.source === 'stock' && w.hasStockPicture) target.noImage = true;
}

/** Bring the stock picture back after it was taken away. */
export function restorePicture(r, card, id) {
  const w = find(card, id);
  if (w?.source === 'stock') delete stockChanges(r, id).noImage;
}

/** Keep a letter's order. Its first card is the default. The natural order (the data's, then the
 *  family's own cards) needs nothing stored, so moving a card away and back leaves the letter unchanged. */
function setOrder(r, natural, ids) {
  if (ids.length === natural.length && ids.every((id, i) => id === natural[i])) {
    delete r.order;
    delete r.primary;
  } else {
    r.order = ids;
    r.primary = ids[0];
  }
}

/** Make a card the default: it moves to the top of the list. */
export function setDefault(r, card, id) {
  const ids = card.allWords.map((w) => w.id);
  if (ids.includes(id)) setOrder(r, card.naturalOrder, [id, ...ids.filter((x) => x !== id)]);
}

/** Move a card up (-1) or down (+1). Whichever card ends up first is the default. */
export function move(r, card, id, delta) {
  const ids = card.allWords.map((w) => w.id);
  const i = ids.indexOf(id);
  const j = i + delta;
  if (i < 0 || j < 0 || j >= ids.length) return false;
  [ids[i], ids[j]] = [ids[j], ids[i]];
  setOrder(r, card.naturalOrder, ids);
  return true;
}

/** Delete a card (never the default). Stock cards can be brought back later. */
export function deleteCard(r, card, id) {
  if (!canDelete(card, id)) return false;
  const w = find(card, id);
  if (!w) return false;
  if (w.source === 'custom') r.customWords = (r.customWords || []).filter((x) => x.id !== id);
  else r.removed = [...new Set([...(r.removed || []), id])];
  setOrder(r, card.naturalOrder.filter((x) => x !== id), card.allWords.map((x) => x.id).filter((x) => x !== id));
  return true;
}

export function restoreCard(r, id) {
  r.removed = (r.removed || []).filter((x) => x !== id);
}

/** Add the family's own card (text, meaning and picture are all optional). */
export function addCard(r, card, id, { word = '', meaning = '', imageBlob = null, makeDefault = false } = {}) {
  const entry = { id, word };
  if (meaning) entry.meaning = meaning;
  if (imageBlob) entry.imageBlob = imageBlob;
  r.customWords = [...(r.customWords || []), entry];
  const ids = card.allWords.map((w) => w.id);
  setOrder(r, [...card.naturalOrder, id], makeDefault ? [id, ...ids] : [...ids, id]);   // a new default goes to the top
  return id;
}
