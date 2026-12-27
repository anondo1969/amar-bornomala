// Unit tests for the pure logic. Run: node --test tests/unit
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { spellingTokens, highlightBlocks, spellingClass, cleanWord, cleanTitle, splitWrittenBlocks, spellingPlan } from '../../js/bn.js';
import { buildModel, cardChanges, cleanRhymes, orderRhymes, OWN_RHYME_PICTURE, OWN_RHYME_THUMB } from '../../js/content.js';
import { migrateCardRecord, compactCardRecord, nextCustomWordId, isVerseId, isOwnRhymeId, isOwnVerseId, nextOwnRhymeId, cleanRhymeText, cloneRecord, OWN_RHYME, OWN_CARDS_PER_LETTER } from '../../js/store.js';
import { sanitizeSettings, sanitizeTallies, DEFAULT_SETTINGS, UI_CLIPS } from '../../js/settings-schema.js';
import { makeZip, readZip, crc32, isSafeEntryName } from '../../js/zip.js';
import { backupEntries, parseBackupFiles, importBackup, mergeLetter, sniffImage, sniffWav, cardIds } from '../../js/backup.js';
import { poolFor, optionsFor, groupFor, roundTargets, pictureWordQuestion, gameWords, countRange, countOptions, COUNT_LEVELS, COUNT_FINAL, CONSONANT_LEVELS, LETTER_FINAL, FINAL_TILES, consonantLevel, letterOptions, SOUND_ALIKE } from '../../js/quiz-engine.js';
import * as edit from '../../js/card-edit.js';
import { studioItems } from '../../js/settings/studio.js';
import { AudioManager } from '../../js/audio.js';
import { DEFAULT_PARTS, CONJUNCTS, partDef, pieceOf, SIGN_GLYPHS } from '../../js/spelling.js';
import { spellingParts, spellingTextOf, containsLetterFully, markBlocks } from '../../js/bn.js';
const SIGNS = DEFAULT_PARTS.length;
const CASES = JSON.parse(readFileSync(new URL('../spelling-cases.json', import.meta.url)));
import { cleanSentence, sanitizeUiText, effectiveUi } from '../../js/settings-schema.js';

const letters = JSON.parse(readFileSync(new URL('../../data/letters.json', import.meta.url)));
const WORDS = letters.reduce((n, c) => n + c.words.length, 0);              // as many as the data has: families add words
const numbers = JSON.parse(readFileSync(new URL('../../data/numbers.json', import.meta.url)));
const rhymes = cleanRhymes(JSON.parse(readFileSync(new URL('../../data/rhymes.json', import.meta.url))));
const stock = { letters, numbers, rhymes };
const uiStock = JSON.parse(readFileSync(new URL('../../data/ui.json', import.meta.url)));
const seq = (n) => { let i = 0; return () => ((i++ * 0.6180339887) % 1); };
const wav = () => { const b = new Uint8Array(64); b.set([82, 73, 70, 70], 0); b.set([87, 65, 86, 69], 8); return b; };
const png = () => { const b = new Uint8Array(32); b.set([0x89, 80, 78, 71, 13, 10, 26, 10]); return b; };

test('content: 11 vowels, 39 consonants, every letter has words, the numbers ০ to ১০০', () => {
  assert.equal(letters.filter((c) => c.part === 'vowel').length, 11);
  assert.equal(letters.filter((c) => c.part === 'consonant').length, 39);
  assert.ok(letters.every((c) => c.words.length >= 1));
  assert.ok(WORDS >= letters.length, 'at least one word per letter');
  assert.deepEqual(numbers.map((c) => c.n), Array.from({ length: 101 }, (_, i) => i), '০ first, then ১ to ১০০, in order');
  assert.deepEqual([numbers[0].id, numbers[0].numeral, numbers[0].word, numbers[0].part], ['n000', '০', 'শূন্য', 1], '০ (শূন্য) is among ১–৩০');
  assert.ok(letters.every((c) => c.letter === c.letter.normalize('NFC') && c.words.every((w) => w.word === w.word.normalize('NFC'))));
});

test('bn: spelling tokens follow reading order', () => {
  const v = (w) => spellingTokens(w).map((t) => t.value).join(' ');
  assert.equal(v('কলা'), 'ক ল া');
  assert.equal(v('ব্যাঙ'), 'ব ্ য া ঙ');
  assert.equal(v('ঘোড়া'), 'ঘ ো ড় া');
  assert.equal(v('চাঁদ'), 'চ া ঁ দ');
  assert.equal(spellingClass('অজগর'), 'full');
  assert.equal(spellingClass('কলা'), 'sign');
  assert.equal(spellingClass('ইঞ্জিন'), 'conjunct');
});

test('bn: highlight tells ড from ড় and য from য়, and lights vowel signs', () => {
  const hits = (w, l) => highlightBlocks(w, l).filter((b) => b.hit).map((b) => b.text).join('|');
  assert.equal(hits('ঘোড়া', 'ড'), '');
  assert.equal(hits('ঘোড়া', 'ড়'), 'ড়া');
  assert.equal(hits('ময়ূর', 'য'), '');
  assert.equal(hits('ময়ূর', 'য়'), 'য়ূ');
  assert.equal(hits('ইঞ্জিন', 'ঞ'), 'ঞ্জি');
  assert.equal(hits('মামা', 'আ'), 'মা|মা');
  assert.deepEqual(splitWrittenBlocks('ব্যাঙ'), ['ব্যা', 'ঙ']);
});

test('bn: word and title validation rejects markup and non-Bangla', () => {
  assert.equal(cleanWord('  মা '), 'মা');
  assert.equal(cleanWord('<img src=x onerror=alert(1)>'), null);
  assert.equal(cleanWord('abc'), null);
  assert.equal(cleanWord('ক'.repeat(30)), null);
  assert.equal(cleanTitle('আমাদের বর্ণমালা!'), 'আমাদের বর্ণমালা!');
  assert.equal(cleanTitle('<b>নাম</b>'), null);
});

test('cards: own cards, the chosen default, deleted cards and photos merge correctly', () => {
  const blob = new Blob(['x'], { type: 'image/webp' });
  const model = buildModel(stock, [{ id: 'c23', customWords: [{ id: 'c23-u1', word: 'বাবা', imageBlob: blob }], primary: 'c23-u1', removed: ['c23-2'] }]);
  const b = model.cards.get('c23');
  assert.deepEqual(b.words.map((w) => w.word), ['বাবা', 'বই'], 'the default first; the deleted stock card is gone');
  assert.equal(b.main.id, 'c23-u1');
  assert.equal(b.words[0].picture.kind, 'photo');
  assert.equal(b.words[0].audio, null);
  assert.deepEqual(b.removedWords.map((w) => w.word), ['বাঘ'], 'a deleted stock card can be brought back');
  const ch = cardChanges(b);
  assert.ok(ch.any && ch.own && ch.removed && ch.main);
  const one = buildModel(stock, [{ id: 'v01', removed: ['v01-1'] }]).cards.get('v01');
  assert.equal(one.words.length, 1, 'a letter never ends up without a card');
});

test('cards: order, clearing text, meaning and picture; a changed text retires the stock voice', () => {
  const rec = { id: 'c01', order: ['c01-2', 'c01-1'], words: { 'c01-1': { word: '', meaning: '', noImage: true }, 'c01-2': { word: 'কলমি' } } };
  const c = buildModel(stock, [rec]).cards.get('c01');
  assert.deepEqual(c.allWords.map((w) => w.id), ['c01-2', 'c01-1'], 'the grown-up\'s order');
  assert.equal(c.main.id, 'c01-2', 'without a chosen default, the first card in order is the default');
  const kola = c.allWords.find((w) => w.id === 'c01-1');
  assert.equal(kola.word, '');
  assert.equal(kola.meaning, '');
  assert.equal(kola.picture.placeholder, true);
  assert.equal(kola.spelling, null);
  const kolmi = c.main;
  assert.equal(kolmi.textChanged, true);
  assert.equal(kolmi.audio, null, 'the stock clip says কলম, not কলমি');
});

test('card editing rules: the default and a letter\'s only card cannot be deleted', () => {
  const base = buildModel(stock, []).cards.get('c01');
  assert.equal(edit.canDelete(base, base.mainId), false);
  assert.ok(edit.deleteBlockedReason(base, base.mainId).includes('ডিফল্ট'));
  const r = { id: 'c01' };
  assert.equal(edit.deleteCard(r, base, base.mainId), false, 'the default stays');
  assert.equal(edit.deleteCard(r, base, 'c01-2'), true);
  let c = buildModel(stock, [r]).cards.get('c01');
  assert.equal(c.allWords.length, 1);
  assert.ok(edit.deleteBlockedReason(c, c.mainId).includes('একটিমাত্র'), 'the only card cannot go');
  edit.restoreCard(r, 'c01-2');
  edit.addCard(r, buildModel(stock, [r]).cards.get('c01'), 'c01-u1', { word: 'কাক', makeDefault: true });
  c = buildModel(stock, [r]).cards.get('c01');
  assert.equal(c.main.word, 'কাক', 'a new card can become the default at once');
  assert.deepEqual(c.allWords.map((w) => w.word), ['কাক', 'কলা', 'কলম'], 'and goes to the top: the first card is the default');
  assert.equal(edit.move(r, c, 'c01-u1', 1), true);
  c = buildModel(stock, [r]).cards.get('c01');
  assert.deepEqual(c.allWords.map((w) => w.word), ['কলা', 'কাক', 'কলম']);
  assert.equal(c.main.word, 'কলা', 'moving the default down makes the new first card the default');
  assert.equal(edit.deleteCard(r, c, 'c01-1'), false, 'the first card is the default, so it cannot be deleted');
  assert.equal(edit.move(r, c, 'c01-u1', -1), true);
  c = buildModel(stock, [r]).cards.get('c01');
  assert.equal(c.main.word, 'কাক', 'moving a card to the top makes it the default');
  assert.equal(edit.deleteCard(r, c, 'c01-1'), true, 'the old default can go once another card is first');
  edit.setText(r, c, 'c01-2', 'কলমদানি');
  edit.setMeaning(r, c, 'c01-2', 'pen stand');
  c = buildModel(stock, [r]).cards.get('c01');
  const kalam = c.allWords.find((w) => w.id === 'c01-2');
  assert.equal(kalam.word, 'কলমদানি');
  assert.equal(kalam.meaning, 'pen stand');
  edit.setText(r, c, 'c01-2', kalam.stockText);
  c = buildModel(stock, [r]).cards.get('c01');
  assert.equal(c.allWords.find((w) => w.id === 'c01-2').textChanged, false, 'setting the original text removes the change');
});

test('games: only the default card of each letter unless the setting allows all', () => {
  const model = buildModel(stock, [{ id: 'c01', primary: 'c01-2' }]);
  const k = model.cards.get('c01');
  assert.deepEqual(gameWords(k).map((w) => w.word), ['কলম']);
  assert.deepEqual(gameWords(k, true).map((w) => w.word).sort(), ['কলম', 'কলা'].sort());
  const noText = buildModel(stock, [{ id: 'v02', words: { 'v02-1': { word: '' } } }]).cards.get('v02');
  assert.deepEqual(gameWords(noText), [], 'a card without a word is not asked in the picture game');
  const group = consonantLevel(model, 1);
  for (let i = 0; i < 12; i++) assert.equal(pictureWordQuestion(k, group, Math.random).target.word.word, 'কলম');
});

test('store: 7.x hidden words become deleted stock cards; the default is never deleted', () => {
  const rec = compactCardRecord(migrateCardRecord({ id: 'c23', hidden: ['c23-2', 'c23-1'], primary: 'c23-1' }));
  assert.deepEqual(rec.removed, ['c23-2']);
  assert.equal(rec.hidden, undefined);
  const kept = compactCardRecord({ id: 'c01', order: ['c01-2', 'x9-1'], removed: ['c01-2'], primary: 'c01-2', words: { 'c01-1': { word: '<b>', meaning: 'banana' } } });
  assert.deepEqual(kept.order, ['c01-2']);
  assert.equal(kept.removed, undefined, 'the default cannot be a deleted card');
  assert.deepEqual(kept.words['c01-1'], { meaning: 'banana' }, 'markup is not a word');
});

test('cards: any stock card can be the default, wherever it stands in the data', () => {
  // the stock default is the first word in data/letters.json, and a family can put any word first there
  const card = letters.find((c) => c.words.length >= 2 && c.words.some((w) => w.id === `${c.id}-1`));
  const one = card.words.find((w) => w.id === `${card.id}-1`);
  const st = { letters: letters.map((c) => (c === card ? { ...c, words: [...c.words.filter((w) => w !== one), one] } : c)), numbers };
  const before = buildModel(st, []).cards.get(card.id);
  assert.notEqual(before.mainId, one.id, 'another word is first in the data, so it is the stock default');
  const r = { id: card.id };
  edit.setDefault(r, before, one.id);
  const after = buildModel(st, [compactCardRecord(r)]).cards.get(card.id);
  assert.equal(after.mainId, one.id, `${one.id} stays the default once chosen`);
  edit.setDefault(r, after, before.mainId);
  assert.equal(cardChanges(buildModel(st, [compactCardRecord(r)]).cards.get(card.id)).main, false, 'choosing the stock default again counts as unchanged');
});

test('cards: a word without a picture shows the family\'s app picture once they have set one', () => {
  const own = new Blob(['their picture'], { type: 'image/webp' });
  const card = letters.find((c) => c.words.some((w) => w.image && !w.placeholder)) || letters[0];
  const records = [{ id: card.id, customWords: [{ id: `${card.id}-u1`, word: 'নতুন' }] }];
  const custom = (m) => m.cards.get(card.id).allWords.find((w) => w.source === 'custom');
  const withOwn = buildModel(stock, records, { placeholder: own });
  assert.equal(custom(withOwn).picture.blob, own, 'their own card, without a picture, shows their app picture');
  assert.equal(custom(withOwn).picture.placeholder, true, 'and still counts as having no picture');
  const pictured = withOwn.cards.get(card.id).allWords.find((w) => w.source === 'stock' && w.hasStockPicture);
  if (pictured) assert.equal(pictured.picture.blob, undefined, 'a card with its own picture keeps it');
  assert.equal(custom(buildModel(stock, records)).picture.blob, undefined, 'without one, the built-in picture');
});

test('cards: the first card in a letter\'s list is always its default', () => {
  const old = buildModel(stock, [{ id: 'c01', primary: 'c01-2' }]).cards.get('c01');
  assert.equal(old.allWords[0].id, 'c01-2', 'a default chosen in an older version moves to the top');
  const plain = buildModel(stock, []).cards.get('c01');
  const r = { id: 'c01' };
  edit.move(r, plain, 'c01-2', -1);
  const moved = buildModel(stock, [compactCardRecord(r)]).cards.get('c01');
  assert.equal(moved.mainId, 'c01-2', 'moved to the top, it is the default');
  edit.move(r, moved, 'c01-2', 1);
  assert.deepEqual(r, { id: 'c01' }, 'moved back: the natural order stores nothing');
  assert.equal(cardChanges(buildModel(stock, [compactCardRecord(r)]).cards.get('c01')).main, false, 'so the letter counts as unchanged');
  edit.setDefault(r, plain, 'c01-2');
  assert.deepEqual(buildModel(stock, [compactCardRecord(r)]).cards.get('c01').allWords.map((w) => w.id).slice(0, 2), ['c01-2', 'c01-1'], '"ডিফল্ট করি" moves the card to the top');
});

test('content: a changed number word never plays the old stock clip', () => {
  const n = buildModel(stock, [{ id: 'n020', word: 'কুড়ি' }]).cards.get('n020');
  assert.equal(n.word, 'কুড়ি');
  assert.equal(n.audio, null);
});

test('store: v6 records migrate without losing media', () => {
  const img = new Blob(['i']), voice = new Blob(['v']), spell = new Blob(['s']);
  const changed = compactCardRecord(migrateCardRecord({ id: 'c25', word: 'মামণি', imageBlob: img, wordAudioBlob: voice, spellingAudioBlob: spell }));
  assert.equal(changed.primary, 'c25-u1');
  assert.equal(changed.customWords[0].word, 'মামণি');
  assert.equal(changed.customWords[0].imageBlob, img);
  assert.equal(changed.customWords[0].spellingBlob, spell);
  const mediaOnly = compactCardRecord(migrateCardRecord({ id: 'c01', imageBlob: img }));
  assert.equal(mediaOnly.words['c01-1'].imageBlob, img);
  assert.equal(compactCardRecord({ id: 'c01', words: {} }), null);
  assert.equal(compactCardRecord({ id: '../x', word: 'মা' }), null);
  assert.equal(nextCustomWordId({ customWords: [{ id: 'c01-u1' }] }, 'c01'), 'c01-u2');
});

test('settings: hostile values are clamped or dropped', () => {
  const s = sanitizeSettings({ roundLength: 1e9, choices: 99, letterChoices: 40, letterFontSize: 5000, quizMode: 'keyboard', englishDigits: 'yes', displaySize: 'large' });
  assert.equal(s.roundLength, DEFAULT_SETTINGS.roundLength);
  assert.equal(s.choices, DEFAULT_SETTINGS.choices);
  assert.equal(s.letterChoices, 3, 'the letter games offer three tiles by default');
  assert.equal(s.letterFontSize, 150);
  assert.equal(Object.hasOwn(s, 'quizMode'), false, 'the keyboard answer mode is gone: an old value is dropped');
  assert.equal(s.englishDigits, false);
  assert.equal(s.displayMode, 'custom');
  assert.equal(s.displayScale, 120);
  assert.deepEqual(sanitizeTallies({ letter: { rounds: -5, questions: 'x', hints: 2.7 }, evil: {} }), { letter: { rounds: 0, questions: 0, hints: 2 } });
});

test('zip: round trip, checksum and hostile archives', async () => {
  const blob = await makeZip([['a.json', '{"x":1}'], ['media/b.wav', wav()]]);
  const files = await readZip(blob);
  assert.equal(new TextDecoder().decode(files.get('a.json')), '{"x":1}');
  assert.equal(crc32(new TextEncoder().encode('123456789')), 0xcbf43926);
  assert.equal(isSafeEntryName('../evil'), false);
  assert.equal(isSafeEntryName('media/ok-1.webp'), true);
  const bytes = new Uint8Array(await blob.arrayBuffer());
  bytes[40] ^= 0xff; // damage the first file's data
  await assert.rejects(readZip(new Blob([bytes])), /backup-not-zip/);
  await assert.rejects(readZip(new Blob([new Uint8Array(10)])), /backup-not-zip/);
});

test('backup: v7 round trip keeps words, media, clips and settings', async () => {
  const photo = new Blob([png()], { type: 'image/png' });
  const voice = new Blob([wav()], { type: 'audio/wav' });
  const entries = backupEntries({
    records: [{ id: 'c23', customWords: [{ id: 'c23-u1', word: 'বাবা', meaning: 'father', imageBlob: photo, audioBlob: voice }], primary: 'c23-u1', removed: ['c23-2'], order: ['c23-u1', 'c23-1'], words: { 'c23-1': { word: '', noImage: true } } }, { id: 'n020', word: 'কুড়ি', numberAudioBlob: voice }],
    settings: { ...DEFAULT_SETTINGS, roundLength: 15 }, tallies: {}, branding: { title: 'আমাদের বর্ণমালা', titleFontSize: 30, imageSize: 58 }, clips: { 'well-done': voice, 'praise-1': voice },
    uiText: { prompts: { spell: 'ছবিটা দেখো তো!' }, praise: { 'praise-1': 'দারুণ খেলেছ!' } },
  });
  const files = await readZip(await makeZip(entries));
  const { plan, report } = parseBackupFiles(files, cardIds(stock));
  assert.equal(report.skipped.length, 0);
  const c23 = plan.records.find((r) => r.id === 'c23');
  assert.equal(c23.customWords[0].word, 'বাবা');
  assert.equal(c23.customWords[0].imageBlob.type, 'image/png');
  assert.equal(c23.customWords[0].meaning, 'father');
  assert.deepEqual(c23.removed, ['c23-2']);
  assert.deepEqual(c23.order, ['c23-u1', 'c23-1']);
  assert.deepEqual(c23.words['c23-1'], { word: '', noImage: true });
  assert.equal(plan.branding.title, 'আমাদের বর্ণমালা');
  assert.equal(plan.settings.roundLength, 15);
  assert.ok(plan.clips['well-done']);
  assert.ok(plan.clips['praise-1'], 'a praise recording travels too');
  assert.equal(plan.uiText.prompts.spell, 'ছবিটা দেখো তো!');
  assert.equal(plan.uiText.praise['praise-1'], 'দারুণ খেলেছ!');
});

test('backup: v6 files are accepted and migrated', async () => {
  const manifest = { format: 'amar-borno-mala-backup', version: 6, cards: [{ id: 'c25', updated: 5, word: 'মামণি', wordAudioBlob: { file: 'media/c25-wordAudioBlob.wav', type: 'audio/wav' } }], uiAudio: { spell: { file: 'media/ui-spell.wav', type: 'audio/wav' } }, branding: { title: 'আমাদের বর্ণমালা' } };
  const files = await readZip(await makeZip([['customization.json', JSON.stringify(manifest)], ['media/c25-wordAudioBlob.wav', wav()], ['media/ui-spell.wav', wav()]]));
  const { plan } = parseBackupFiles(files, cardIds(stock));
  const c25 = plan.records.find((r) => r.id === 'c25');
  assert.equal(c25.primary, 'c25-u1');
  assert.equal(c25.customWords[0].word, 'মামণি');
  assert.ok(c25.customWords[0].audioBlob);
  assert.ok(plan.clips.spell);
});

test('backup: hostile content is skipped, never stored', async () => {
  const manifest = {
    format: 'amar-borno-mala-backup', version: 7,
    settings: { roundLength: 1e9 },
    uiText: { prompts: { spell: '<script>alert(1)</script>', nope: 'হ্যাঁ' }, praise: { 'praise-99x': 'দারুণ' } },
    branding: { title: '<img src=x onerror=alert(1)>', image: { file: 'media/fake.png' } },
    clips: { evil: { file: 'media/x.wav' } },
    cards: [
      { id: '../../etc/passwd', customWords: [] },
      { id: 'c01', customWords: [{ id: 'c01-u1', word: '<script>alert(1)</script>' }], words: { 'c01-1': { image: { file: 'media/fake.png' } } } },
    ],
  };
  const html = new TextEncoder().encode('<html><script>alert(1)</script></html>');
  const files = await readZip(await makeZip([['customization.json', JSON.stringify(manifest)], ['media/fake.png', html], ['media/x.wav', wav()]]));
  const { plan, report } = parseBackupFiles(files, cardIds(stock));
  assert.equal(plan.records.length, 0);
  assert.equal(plan.branding.title, undefined);
  assert.equal(plan.branding.imageBlob, undefined);
  assert.deepEqual(plan.clips, {});
  assert.equal(plan.settings.roundLength, DEFAULT_SETTINGS.roundLength);
  assert.deepEqual(plan.uiText, { prompts: {}, praise: {}, right: {}, wrong: {} }, 'hostile wording is dropped');
  assert.ok(report.skipped.length >= 5);
  assert.equal(sniffImage(html), null);
  assert.equal(sniffWav(wav()), true);
});

test('quiz: v6 difficulty groups', () => {
  const model = buildModel(stock, []);
  const v = (id) => model.cards.get(id);
  const names = (list) => list.map((c) => c.letter).join('');
  assert.equal(names(groupFor(v('v01'), { model, category: 'vowel', difficulty: 'easy' })), 'অআ');
  assert.equal(groupFor(v('v07'), { model, category: 'vowel', difficulty: 'easy', rng: seq() }).length, 2);
  assert.equal(names(groupFor(v('v03'), { model, category: 'vowel', difficulty: 'hard' })), 'অআইঈউ');
  assert.equal(names(groupFor(v('v08'), { model, category: 'vowel', difficulty: 'hard' })), 'ঊঋএঐওঔ');
  assert.equal(groupFor(v('c07'), { model, category: 'consonant' }), null, 'a consonant\'s group is its level');
  assert.equal(names(consonantLevel(model, 2)), 'চছজঝঞ');
  const state = { visited: new Set(['vowels']), lastNumberPart: 2 };
  assert.deepEqual(poolFor('number', { model, state, level: 4 }).map((c) => c.n), [31, 32, 33, 34, 35, 36, 37, 38, 39, 40], 'the listening number game: the counting game\'s levels');
  const mixed = poolFor('mixed', { model, state });
  const opts = optionsFor(mixed[0], mixed, { model, settings: DEFAULT_SETTINGS, type: 'mixed', rng: seq() });
  assert.ok(opts.some((c) => c.kind === 'letter') && opts.some((c) => c.kind === 'number'));
});

test('games: ০ (শূন্য) is a card only: no game asks for it or offers it', () => {
  const model = buildModel(stock, []);
  assert.equal(model.cards.get('n000').word, 'শূন্য', 'the card is there');
  const pools = [];
  for (const lastNumberPart of [1, 2]) pools.push(poolFor('mixed', { model, state: { visited: new Set(['vowels', 'consonants']), lastNumberPart } }));
  for (const type of ['count', 'number']) for (let level = 1; level <= COUNT_FINAL; level++) pools.push(poolFor(type, { model, state: {}, level }));
  for (const pool of pools) assert.ok(pool.length && pool.every((c) => c.kind !== 'number' || c.n >= 1), 'no ০ in any test');
  const first = poolFor('number', { model, state: {}, level: 1 });
  assert.deepEqual(first.map((c) => c.n), Array.from({ length: 10 }, (_, i) => i + 1), 'the listening game\'s first level: ১ to ১০');
  for (const difficulty of ['easy', 'hard']) {
    for (const target of first) {
      const options = optionsFor(target, first, { model, settings: DEFAULT_SETTINGS, type: 'number', difficulty, history: {} });
      assert.ok(options.every((c) => c.n >= 1 && c.n <= 10), 'the answers come from the level, never ০');
    }
  }
});

test('quiz: rounds do not repeat and picture options read differently', () => {
  const model = buildModel(stock, []);
  const pool = model.letters.filter((c) => c.part === 'consonant');
  const round = roundTargets(pool, 15, seq());
  assert.equal(new Set(round.map((c) => c.id)).size, 15);
  for (let i = 1; i < round.length; i++) assert.notEqual(round[i].id, round[i - 1].id);
  const small = roundTargets(pool.slice(0, 2), 6, seq());
  for (let i = 1; i < small.length; i++) assert.notEqual(small[i].id, small[i - 1].id);
  const group = consonantLevel(model, 1);
  const q = pictureWordQuestion(model.cards.get('c01'), group, seq());
  const texts = q.options.map((o) => o.word.word);
  assert.equal(new Set(texts).size, texts.length);
  assert.ok(q.options.some((o) => o.word.id === q.target.word.id));
});

test('voice studio: every recordable item once, own recordings flagged', () => {
  const voice = new Blob(['v'], { type: 'audio/wav' });
  const model = buildModel(stock, [{ id: 'c01', letterAudioBlob: voice, removed: ['c01-2'] }]);
  const items = studioItems(model, { 'well-done': voice });
  const visible = WORDS - (letters.find((c) => c.id === 'c01').words.some((w) => w.id === 'c01-2') ? 1 : 0);   // one card deleted above
  const PROMPTS = Object.keys(UI_CLIPS).length;
  assert.equal(items.length, 50 + visible + 101 + PROMPTS + SIGNS, 'letters, visible words, numbers (০ to ১০০), prompts, sign names');
  assert.equal(new Set(items.map((i) => i.key)).size, items.length);
  assert.equal(items.find((i) => i.key === 'L:c01').own, true);
  assert.equal(items.find((i) => i.key === 'P:well-done').own, true);
  assert.ok(!items.some((i) => i.key === 'W:c01:c01-2'), 'deleted cards are not recorded');
  const withPraise = studioItems(model, {}, effectiveUi(uiStock, { prompts: { spell: 'ছবিটা দেখো তো!' } }));
  assert.equal(withPraise.length, 50 + visible + 101 + PROMPTS + 10 + SIGNS, 'the ten end-of-game sentences can be recorded too');
  assert.equal(withPraise.find((i) => i.key === 'P:spell').text, 'ছবিটা দেখো তো!', 'the studio shows the current words');
  assert.equal(withPraise.find((i) => i.key === 'P:spell').source, null, 'the old stock recording is not offered for changed words');
});

test('spelling: recorded letters and sign names win over the ready-made recording', () => {
  const blob = new Blob(['v'], { type: 'audio/wav' });
  const plain = buildModel(stock, []);
  const kola = (m) => m.cards.get('c01').words.find((w) => w.word === 'কলা');
  assert.equal(spellingPlan(kola(plain), plain, {}).mode, 'stock', 'nothing recorded: the ready-made spelling');
  const sign = spellingPlan(kola(plain), plain, { 'sign-aa': blob });
  assert.equal(sign.mode, 'parts', 'recorded আ-কার: built from parts');
  assert.equal(sign.own, 1);
  assert.deepEqual(sign.parts.map((t) => t.value || t.key), ['ক', 'ল', 'aa']);
  assert.equal(spellingPlan(kola(plain), plain, { 'sign-aa': blob }, false).mode, 'stock', 'switch off: ready-made spelling');
  const withLetter = buildModel(stock, [{ id: 'c28', letterAudioBlob: blob }]);
  assert.equal(spellingPlan(kola(withLetter), withLetter, {}).mode, 'parts', 'recorded ল: built from parts');
  const withOwn = buildModel(stock, [{ id: 'c01', words: { 'c01-1': { spellingBlob: blob } } }]);
  assert.equal(spellingPlan(kola(withOwn), withOwn, { 'sign-aa': blob }).mode, 'own', 'own spelling recording first');
  assert.equal(spellingPlan(kola(withOwn), withOwn, { 'sign-aa': blob }, false).mode, 'stock', 'switch off: not even the own spelling recording');
  const mach = plain.cards.get('c25').words[0];
  assert.equal(spellingPlan(mach, plain, { 'sign-i': blob }).mode, 'stock', 'a word without the recorded sign keeps its recording');
});

test('spelling: with the family\'s recordings off (ownPartsInSpelling), only the app\'s voice plays, whatever was recorded', async () => {
  const family = (name) => Object.assign(new Blob([name], { type: 'audio/wav' }), { family: name });
  const model = buildModel(stock, [
    { id: 'c01', letterAudioBlob: family('c01'), words: { 'c01-1': { spellingBlob: family('c01-1 spelling') } }, customWords: [{ id: 'c01-u1', word: 'কাক' }] },
    { id: 'c10', letterAudioBlob: family('c10') },
    { id: 'v01', words: { 'v01-1': { word: 'অজগরটা' } } },
  ]);
  const am = new AudioManager();
  am.setClips({ 'sign-aa': family('aa'), 'sign-jukto': family('jukto') });
  am.setSpellConnectors(true);
  am.wait = async () => true;
  am.alive = () => true;
  let played = [];
  am.playSource = am.playOrSay = async (src) => { played.push(src?.family ? `own ${src.family}` : String(src).replace('assets/audio/', '')); return true; };
  const spell = async (cardId, text, on) => {
    am.setOwnPartsInSpelling(on);
    played = [];
    await am.spell(model.cards.get(cardId).allWords.find((w) => w.word === text), model, am.token);
    return played;
  };
  const kak = ['c01', 'কাক'], injin = ['c10', 'ইঞ্জিন'], changed = ['v01', 'অজগরটা'];
  // on (the default): the family's recordings
  assert.deepEqual(await spell('c01', 'কলা', true), ['own c01-1 spelling'], 'on: the card\'s own spelling recording');
  assert.deepEqual(await spell(...kak, true), ['own c01', 'own aa', 'own c01'], 'on: a family card with the family\'s letters and signs');
  assert.ok((await spell(...injin, true)).includes('own jukto'), 'on: the family\'s যুক্ত');
  // off: the app's own clips only
  assert.deepEqual(await spell('c01', 'কলা', false), ['spelling/c01.m4a'], 'off: the ready-made spelling, not the card\'s own recording');
  assert.deepEqual(await spell(...kak, false), ['letters/c01.m4a', 'signs/aa.m4a', 'letters/c01.m4a'], 'off: a family card from the app\'s letters and signs');
  for (const [cardId, text] of [injin, changed]) {
    const got = await spell(cardId, text, false);
    assert.ok(got.length > 3 && got.every((x) => x.startsWith('letters/') || x.startsWith('signs/')), `off: ${text} from the app's letters and signs: ${got}`);
  }
});

test('pictures: every word shows a picture file or the stock picture, never an emoji', () => {
  const words = letters.flatMap((c) => c.words);
  assert.ok(words.every((w) => typeof w.image === 'string' && /\.(svg|png|jpe?g|webp)$/i.test(w.image)));
  assert.ok(words.every((w) => !('emoji' in w) && !('amount' in w)));
  const model = buildModel(stock, []);
  const kola = model.cards.get('c01').words[0];
  assert.equal(kola.picture.kind, 'image');
  assert.equal(kola.picture.placeholder, !words.find((w) => w.id === 'c01-1').image.includes('/words/'));
});

test('game sentences: the family wording is checked, used, and retires the old stock recording', () => {
  assert.equal(cleanSentence('  খুব   ভালো!  '), 'খুব ভালো!');
  assert.equal(cleanSentence('মন দিয়ে শোনো, তারপর ঠিকটা ছুঁয়ে দাও!'), 'মন দিয়ে শোনো, তারপর ঠিকটা ছুঁয়ে দাও!');
  assert.equal(cleanSentence('<b>ভালো</b>'), null);
  assert.equal(cleanSentence('good job'), null);
  assert.equal(cleanSentence('ক'.repeat(81)), null);
  const ui = effectiveUi(uiStock, { prompts: { 'try-again': 'উঁহু, আরেকবার দেখো তো!', evil: 'হ্যাঁ' }, praise: { 'praise-2': 'দারুণ খেলেছ!', 'praise-x': 'না' } });
  assert.equal(ui.prompts['try-again'], 'উঁহু, আরেকবার দেখো তো!');
  assert.equal(ui.changed['try-again'], true);
  assert.equal(ui.changed['listen-touch'], false);
  assert.equal(ui.prompts['listen-touch'], uiStock.prompts['listen-touch']);
  const p2 = ui.praise.find((p) => p.id === 'praise-2');
  assert.equal(p2.text, 'দারুণ খেলেছ!');
  assert.equal(p2.changed, true);
  assert.equal(p2.stockText, uiStock.praise.find((p) => p.id === 'praise-2').text);
  assert.deepEqual(sanitizeUiText({ prompts: { evil: 'হ্যাঁ' }, praise: { 'praise-x': 'না' } }), { prompts: {}, praise: {}, right: {}, wrong: {} });
});

test('spelling parts: data/spelling.json and the built-in copy in the app are the same list', () => {
  const json = JSON.parse(readFileSync(new URL('../../data/spelling.json', import.meta.url)));
  assert.deepEqual(json.parts, DEFAULT_PARTS);
  assert.ok(['ye', 'jukto', 'reph', 'hasanta', 'ja-phola', 'dari'].every((k) => partDef(k)));
});

test('spelling: ফলা, রেফ, হসন্ত and যুক্তবর্ণ, with and without connectors', () => {
  const names = new Map(letters.map((c) => [c.letter.normalize('NFC'), c.name]));
  const say = (w, connectors) => spellingTextOf(spellingParts(w, { connectors }), (v) => names.get(v) || v, (k) => partDef(k).label);
  for (const c of CASES) {
    assert.equal(say(c.word, true), c.with, `${c.word} with connectors`);
    assert.equal(say(c.word, false), c.without, `${c.word} without connectors`);
  }
  assert.ok(!say('ইঞ্জিন', false).includes('হসন্ত'), 'no হসন্ত inside a যুক্তবর্ণ');
});

test('new card words must contain their letter in full form', () => {
  assert.equal(containsLetterFully('ক্লান্ত', 'ক'), true);
  assert.equal(containsLetterFully('ইঞ্জিন', 'ঞ'), true, 'inside a যুক্তবর্ণ is fine');
  assert.equal(containsLetterFully('প্রজাপতি', 'র'), false, 'র-ফলা is not the letter');
  assert.equal(containsLetterFully('কর্ম', 'র'), false, 'রেফ is not the letter');
  assert.equal(containsLetterFully('কলা', 'আ'), false, 'আ-কার is not the letter');
  assert.equal(containsLetterFully('ঘোড়া', 'ড়'), true);
  assert.equal(containsLetterFully('ঘোড়া', 'ড'), false, 'ড় is not ড');
  const bad = letters.flatMap((c) => c.words.filter((w) => w.word && !containsLetterFully(w.word, c.letter)).map((w) => `${c.letter}:${w.word}`));
  assert.deepEqual(bad, [], 'every stock card contains its own letter');
});

test('spelling plan: with connectors, a word that needs them is built from parts', () => {
  const plain = buildModel(stock, []);
  const byWord = (t) => plain.letters.flatMap((c) => c.words).find((w) => w.word === t);
  const bang = { ...byWord('ব্যাঙ'), spelling: 'assets/audio/spelling/c05.m4a' };
  assert.equal(spellingPlan(bang, plain, {}, true, true).mode, 'parts');
  assert.equal(spellingPlan(bang, plain, {}, true, false).mode, 'stock', 'without connectors the saved clip fits');
  const kola = { ...byWord('কলা'), spelling: 'assets/audio/spelling/c01.m4a' };
  assert.equal(spellingPlan(kola, plain, {}, true, true).mode, 'stock', 'কার need no connector');
});

test('every কার, ফলা, রেফ and হসন্ত has an SVG glyph (no dotted circle)', () => {
  const need = DEFAULT_PARTS.filter((p) => ['kar', 'phola', 'reph', 'hasanta'].includes(p.group)).map((p) => p.key);
  assert.deepEqual(need.filter((k) => !SIGN_GLYPHS[k]), []);
  for (const k of need) assert.ok(/^M/.test(SIGN_GLYPHS[k].d.trim()) && SIGN_GLYPHS[k].d.length > 20 && SIGN_GLYPHS[k].vb.length === 4, k);
});

test('menu examples: every কার, ফলা, রেফ and যুক্তবর্ণ has a word that really shows it', () => {
  const shown = DEFAULT_PARTS.filter((p) => ['kar', 'phola', 'reph'].includes(p.group));
  assert.deepEqual(shown.filter((p) => !p.example).map((p) => p.key), [], 'every কার, ফলা and রেফ has an example');
  for (const p of shown) {
    assert.ok(markBlocks(p.example, pieceOf(p)).some((b) => b.hit), `${p.example} shows ${p.label}`);
    if (p.group !== 'kar') assert.ok(spellingParts(p.example).some((x) => x.key === p.key), `${p.example} is spelled with ${p.label}`);
  }
  assert.equal(CONJUNCTS.length, 57);
  assert.equal(new Set(CONJUNCTS.map((c) => c.text)).size, 57, 'no conjunct twice');
  for (const c of CONJUNCTS) {
    assert.ok(spellingParts(c.text).some((x) => x.key === 'jukto'), `${c.text} is a যুক্তবর্ণ`);
    assert.ok(markBlocks(c.example, c.text).some((b) => b.hit), `${c.example} contains ${c.text}`);
  }
});

test('microphone help: the right steps for iPad, iPhone, Chrome on iOS, Android and computers', async () => {
  const { micHelp } = await import('../../js/messages.js');
  const ipadSafari = 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Safari/605.1.15';
  const ipadChrome = 'Mozilla/5.0 (iPad; CPU OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) CriOS/129.0 Mobile/15E148 Safari/604.1';
  const pixel = 'Mozilla/5.0 (Linux; Android 15; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/129.0 Mobile Safari/537.36';
  const mac = 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/129.0 Safari/537.36';
  const { T } = await import('../../js/text.js');                          // each device gets its own text, whatever its words
  assert.equal(micHelp(ipadSafari, 5), T('messages.iphone_ipad_e_safari'), 'an iPad (a touch "Mac") gets the Safari steps');
  assert.equal(micHelp(ipadChrome, 5), T('messages.iphone_ipad_e_chrome'), 'Chrome on iOS gets its own steps');
  assert.equal(micHelp(pixel, 5), T('messages.android_e_chrome_thikanar'));
  assert.equal(micHelp(mac, 0), T('messages.kompiutare_thikanar_ghorer_bayer'), 'a Mac without touch is a computer');
  assert.equal(new Set([ipadSafari, ipadChrome, pixel].map((ua) => micHelp(ua, 5)).concat(micHelp(mac, 0))).size, 4, 'four different texts');
});

test('game words: 10 end-of-game sentences, 15 right words, 15 wrong phrases, all editable and recordable', async () => {
  const { effectiveUi, cleanSentence } = await import('../../js/settings-schema.js');
  const { cleanUi } = await import('../../js/content.js');
  const { isClipKey } = await import('../../js/settings-schema.js');
  const ui = effectiveUi(cleanUi(JSON.parse(readFileSync(new URL('../../data/ui.json', import.meta.url)))), {});
  assert.equal(ui.praise.length, 10);
  assert.equal(ui.right.length, 15);
  assert.equal(ui.wrong.length, 15);
  for (const list of ['praise', 'right', 'wrong']) {
    for (const [i, p] of ui[list].entries()) {
      assert.equal(p.id, `${list}-${i + 1}`);
      assert.equal(p.audio, `assets/audio/ui/${list}-${i + 1}.m4a`);
      assert.ok(cleanSentence(p.text), `${p.id} is a valid sentence`);
      assert.ok(isClipKey(p.id), `${p.id} can be recorded`);
    }
  }
  const own = effectiveUi(cleanUi(JSON.parse(readFileSync(new URL('../../data/ui.json', import.meta.url)))), { right: { 'right-2': 'বেশ বেশ!' } });
  assert.equal(own.right[1].text, 'বেশ বেশ!');
  assert.ok(own.right[1].changed, 'a changed word retires its stock clip');
});

test('game words: a shuffle bag, every word before any repeat, never twice in a row', async () => {
  const { makeBag } = await import('../../js/quiz-engine.js');
  const items = Array.from({ length: 15 }, (_, i) => ({ id: `right-${i + 1}` }));
  const bag = makeBag();
  let prev = null;
  for (let game = 0; game < 300; game++) {
    bag.reset();                                                     // every game: a new bag
    const seen = new Set();
    for (let q = 0; q < 15; q++) {
      const x = bag.next(items);
      assert.ok(!seen.has(x.id), 'no repeat within a game until all 15 were heard');
      assert.notEqual(x.id, prev, 'never the same word twice in a row, even across games');
      seen.add(x.id); prev = x.id;
    }
  }
  const changed = items.slice(0, 5);                                 // a family removed ten words: only these come
  for (let i = 0; i < 20; i++) assert.ok(changed.includes(bag.next(changed)));
  const kept = makeBag(); kept.next(items); kept.next(items);
  const again = makeBag(); again.restore(JSON.parse(JSON.stringify(kept.state())));
  const rest = new Set(Array.from({ length: 13 }, () => again.next(items).id));
  assert.equal(rest.size, 13, 'a restored bag continues its order: the 13 not yet heard');
  assert.equal(makeBag().next([]), null);
});

test('microphone on iPhone and iPad (WebKit): the audio session is switched to play-and-record, then back', async () => {
  const { openMic } = await import('../../js/media.js');
  const fakeNavigator = (behaviour) => {
    const calls = [];
    const nav = {
      vendor: 'Apple Computer, Inc.',
      audioSession: { type: 'playback' },                               // as audio.js sets it, for the silent switch
      mediaDevices: { getUserMedia: async (constraints) => { calls.push(constraints); return behaviour(nav, constraints, calls); } },
    };
    Object.defineProperty(globalThis, 'navigator', { value: nav, configurable: true, writable: true });
    return { nav, calls };
  };
  const fail = (name) => { const e = new Error(name); e.name = name; throw e; };
  const stream = { getTracks: () => [] };
  // WebKit: a "playback" session cannot record
  let { nav, calls } = fakeNavigator((n) => (n.audioSession.type === 'play-and-record' ? stream : fail('NotReadableError')));
  const mic = await openMic();
  assert.equal(mic.stream, stream, 'recording starts');
  assert.equal(nav.audioSession.type, 'play-and-record');
  mic.restore();
  assert.equal(nav.audioSession.type, 'playback', 'afterwards, sounds play through the silent switch again');
  // a browser that cannot start with the clean request gets the plain one
  ({ nav, calls } = fakeNavigator((n, c) => (c.audio === true ? stream : fail('NotReadableError'))));
  assert.equal((await openMic()).stream, stream);
  assert.equal(calls.length, 2, 'the plain request came second');
  // permission refused: final, not asked again
  ({ nav, calls } = fakeNavigator(() => fail('NotAllowedError')));
  await assert.rejects(openMic(), { name: 'NotAllowedError' });
  assert.equal(calls.length, 1);
  assert.equal(nav.audioSession.type, 'playback', 'restored after a failure too');
  // an unknown failure keeps its name, for the message
  ({ nav, calls } = fakeNavigator(() => fail('InvalidStateError')));
  await assert.rejects(openMic(), { name: 'InvalidStateError' });
  assert.equal(calls.length, 3, 'every request was tried');
  delete globalThis.navigator;
});

test('texts: every word the app shows lives in text/texts.json; the code only names them', async () => {
  const { readdirSync, readFileSync, statSync } = await import('node:fs');
  const root = new URL('../../', import.meta.url);
  const read = (rel) => readFileSync(new URL(rel, root), 'utf8');
  const walk = (dir) => readdirSync(new URL(dir, root)).flatMap((f) => (statSync(new URL(dir + f, root)).isDirectory() ? walk(`${dir}${f}/`) : [dir + f]));
  const texts = Object.fromEntries(Object.entries(JSON.parse(read('text/texts.json'))).filter(([, v]) => typeof v === 'object'));
  const code = walk('js/').filter((f) => f.endsWith('.js'));
  // only spelling and game logic may hold Bangla: single characters and signs, never words to read
  const LOGIC = new Set(['js/bn.js', 'js/numbers.js', 'js/picture.js', 'js/quiz-engine.js', 'js/spelling.js']);
  // comments out, strings and regular expressions kept: a tiny tokenizer ('image/*' is not a comment)
  const strip = (src) => {
    let out = '', i = 0, quote = null, prev = '(';
    while (i < src.length) {
      const c = src[i], n = src[i + 1];
      if (quote) {
        out += c;
        if (c === '\\') { out += n ?? ''; i += 2; continue; }
        if (c === quote) quote = null;
        i++; continue;
      }
      if (c === '/' && n === '*') { const e = src.indexOf('*/', i + 2); i = e < 0 ? src.length : e + 2; continue; }
      if (c === '/' && n === '/') { const e = src.indexOf('\n', i); i = e < 0 ? src.length : e; continue; }
      if (c === '/' && '(,=:[!&|?{};+-'.includes(prev)) {            // a regular expression: copy it whole
        let j = i + 1, inClass = false;
        while (j < src.length && (src[j] !== '/' || inClass)) {
          if (src[j] === '\\') j++; else if (src[j] === '[') inClass = true; else if (src[j] === ']') inClass = false;
          j++;
        }
        out += src.slice(i, j + 1); i = j + 1; prev = 'x'; continue;
      }
      if (c === "'" || c === '"' || c === '`') quote = c;
      if (!/\s/.test(c)) prev = /[\w$)\]]/.test(c) ? 'x' : c;
      out += c; i++;
    }
    return out;
  };
  for (const f of code) {
    const lits = strip(read(f)).match(/'(?:[^'\\\n]|\\.)*'|"(?:[^"\\\n]|\\.)*"|`(?:[^`\\]|\\.)*`/g) || [];
    const bangla = lits.filter((x) => /[\u0980-\u09FF]/.test(x));
    if (!LOGIC.has(f)) assert.deepEqual(bangla, [], `${f}: display text belongs in text/texts.json`);
    else for (const x of bangla) assert.ok(!/[\u0980-\u09FF]\s+[\u0980-\u09FF]/.test(x), `${f}: ${x} looks like words: put it in text/texts.json`);
  }
  // every text the code or a page asks for exists, with its placeholders filled in
  const used = new Set();
  const split = (body) => { const out = []; let depth = 0, cur = '', q = null;
    for (const ch of body) {
      if (q) { if (ch === q) q = null; cur += ch; continue; }
      if (`'"\``.includes(ch)) q = ch;
      if ('([{'.includes(ch)) depth++; if (')]}'.includes(ch)) depth--;
      if (ch === ',' && depth === 0) { out.push(cur); cur = ''; } else cur += ch;
    }
    return [...out, cur].map((x) => x.trim()).filter(Boolean); };
  for (const f of code) {
    const src = strip(read(f));                                    // examples in comments are not calls
    for (const m of src.matchAll(/\bT\('([\w-]+)\.(\w+)'(\s*,\s*\{)?/g)) {
      const [, file, key] = m;
      const value = texts[file]?.[key];
      assert.equal(typeof value, 'string', `${f}: T('${file}.${key}') has no text in text/texts.json ('${file}' section)`);
      used.add(`${file}.${key}`);
      const need = [...value.matchAll(/\{(\w+)\}/g)].map((x) => x[1]);
      if (!m[3]) { assert.deepEqual(need, [], `${f}: ${file}.${key} needs ${need}`); continue; }
      let i = m.index + m[0].length, depth = 1;
      const startBody = i;
      while (depth) { const ch = src[i++]; if (ch === '{') depth++; else if (ch === '}') depth--; }
      const given = split(src.slice(startBody, i - 1)).map((x) => x.split(':')[0].trim());
      for (const name of need) assert.ok(given.includes(name), `${f}: ${file}.${key} needs {${name}}`);
    }
  }
  for (const page of ['index.html', 'app.html', 'welcome.html', 'settings.html', 'about.html']) {
    for (const m of read(page).matchAll(/data-text(?:-attr)?="([^"]+)"/g)) {
      for (const ref of m[1].split(';')) {
        const full = ref.includes(':') ? ref.split(':')[1].trim() : ref.trim();
        const [file, key] = [full.slice(0, full.indexOf('.')), full.slice(full.indexOf('.') + 1)];
        assert.equal(typeof texts[file]?.[key], 'string', `${page}: ${full} has no text`);
        used.add(full);
      }
    }
  }
  // the list pages (bangla-alphabet-list/ …) are written by scripts/catalogue.py, with the same T('section.key')
  for (const m of read('scripts/catalogue.py').matchAll(/\bT\((['"])([\w-]+)\.(\w+)\1\)/g)) {
    const [, , file, key] = m;
    assert.equal(typeof texts[file]?.[key], 'string', `scripts/catalogue.py: T('${file}.${key}') has no text in text/texts.json`);
    assert.deepEqual([...texts[file][key].matchAll(/\{(\w+)\}/g)], [], `scripts/catalogue.py: ${file}.${key} has a {placeholder}, which the list pages do not fill`);
    used.add(`${file}.${key}`);
  }
  // and nothing in the files is left over
  const unused = Object.entries(texts).flatMap(([file, doc]) => Object.keys(doc).filter((k) => !k.startsWith('_')).map((k) => `${file}.${k}`)).filter((k) => !used.has(k));
  assert.deepEqual(unused, [], 'texts nobody uses');
});

test('counting game: ten levels of ten numbers, and চূড়ান্ত with all of them', () => {
  assert.equal(COUNT_LEVELS, 10);
  assert.equal(COUNT_FINAL, 11);
  assert.deepEqual(countRange(1), [1, 10]);
  assert.deepEqual(countRange(10), [91, 100]);
  assert.deepEqual(countRange(11), [1, 100], 'চূড়ান্ত: every number');
  assert.deepEqual(countRange(99), [1, 100], 'a level past the last is held to চূড়ান্ত');
  assert.deepEqual(countRange(0), [1, 10], 'and one before the first to the first');
  const all = buildModel(stock, []);
  assert.equal(poolFor('count', { model: all, state: {}, level: COUNT_FINAL }).length, 100);
  const model = buildModel(stock, []);
  for (let level = 1; level <= 10; level++) {
    const pool = poolFor('count', { model, state: {}, level });
    assert.deepEqual(pool.map((c) => c.n), Array.from({ length: 10 }, (_, i) => (level - 1) * 10 + i + 1));
  }
});

test('counting game, easy: two neighbouring numbers, the smaller first, the same pair twice in a row only when unavoidable', () => {
  const model = buildModel(stock, []);
  let repeats = 0, questions = 0;
  for (let round = 0; round < 40; round++) for (let level = 1; level <= COUNT_FINAL; level++) {
    const pool = poolFor('count', { model, state: {}, level });
    const history = {};
    let last = null;
    const targets = roundTargets(pool, 15);
    targets.forEach((target, i) => {
      const [a, b, ...rest] = countOptions(target, pool, { difficulty: 'easy', history, next: targets[i + 1] });
      questions++;
      assert.equal(rest.length, 0);
      assert.equal(b.n, a.n + 1, 'neighbours, the smaller first');
      assert.ok(a.n === target.n || b.n === target.n, 'the counted number is one of them');
      assert.ok(pool.includes(a) && pool.includes(b), 'both from the level');
      if (a.n === last) {                                                  // allowed only when the number had no other pair
        repeats++;
        const own = [target.n - 1, target.n].filter((lo) => pool.some((c) => c.n === lo) && pool.some((c) => c.n === lo + 1));
        assert.equal(own.length, 1, `${target.n}: a repeated pair although another was possible`);
      }
      last = a.n;
    });
  }
  assert.ok(repeats / questions < 0.02, `repeated pairs stay rare: ${repeats} of ${questions}`);
});

test('counting game, hard: five different numbers of the level, in a random order, offered evenly', () => {
  const model = buildModel(stock, []);
  const pool = poolFor('count', { model, state: {}, level: 3 });
  const history = {};
  const seen = new Map();
  const orders = new Set();
  for (const target of roundTargets(pool, 10)) {
    const options = countOptions(target, pool, { difficulty: 'hard', history });
    assert.equal(options.length, 5);
    assert.equal(new Set(options.map((c) => c.n)).size, 5, 'five different numbers');
    assert.ok(options.includes(target), 'the counted number is among them');
    assert.ok(options.every((c) => c.n >= 21 && c.n <= 30), 'all from the level');
    for (const c of options) seen.set(c.n, (seen.get(c.n) || 0) + 1);
    orders.add(options.map((c) => c.n).join(','));
  }
  const counts = [...seen.values()];
  assert.equal(seen.size, 10, 'every number of the level is offered in a round of ten');
  assert.ok(Math.max(...counts) - Math.min(...counts) <= 2, `offered evenly: ${counts}`);
  assert.equal(orders.size, 10, 'no two questions offer the same numbers in the same order');
  const final = poolFor('count', { model, state: {}, level: COUNT_FINAL });
  const fh = {};
  for (const target of roundTargets(final, 15)) {
    const options = countOptions(target, final, { difficulty: 'hard', history: fh });
    assert.equal(new Set(options.map((c) => c.n)).size, 5);
    assert.ok(options.includes(target) && options.every((c) => c.n >= 1 && c.n <= 100), 'চূড়ান্ত: five from all of ১–১০০');
  }
});

test('consonant games: nine levels of their own sizes, every consonant once and in chart order, and চূড়ান্ত with all 39', () => {
  const model = buildModel(stock, []);
  const consonants = model.letters.filter((c) => c.part === 'consonant');
  assert.equal(LETTER_FINAL, 10, 'nine levels, then চূড়ান্ত');
  assert.deepEqual(CONSONANT_LEVELS.map((l) => l.length), [5, 5, 5, 5, 5, 3, 4, 3, 4], 'the sizes differ on purpose');
  const levels = Array.from({ length: 9 }, (_, i) => consonantLevel(model, i + 1));
  assert.deepEqual(levels.map((l) => l.map((c) => c.letter).join(' ')),
    ['ক খ গ ঘ ঙ', 'চ ছ জ ঝ ঞ', 'ট ঠ ড ঢ ণ', 'ত থ দ ধ ন', 'প ফ ব ভ ম', 'য র ল', 'শ ষ স হ', 'ড় ঢ় য়', 'ৎ ং ঃ ঁ'].map((x) => x.normalize('NFC')));
  assert.deepEqual(levels.flat().map((c) => c.id), consonants.map((c) => c.id), 'every consonant in exactly one level, in chart order');
  assert.equal(consonantLevel(model, LETTER_FINAL).length, 39, 'চূড়ান্ত: all of them');
  assert.deepEqual(poolFor('letter', { model, state: {}, category: 'consonant', level: 6 }), levels[5], 'the listening game asks only the level\'s letters');
  assert.deepEqual(poolFor('spelling', { model, state: {}, category: 'consonant', level: 8 }), levels[7], 'so does the picture game');
  assert.equal(poolFor('letter', { model, state: {}, category: 'consonant', level: 99 }).length, 39, 'a level past the last is held to চূড়ান্ত');
});

test('consonant games, স্তর ১–৯: three letters of the level by default, more when chosen, never more than the level has, offered evenly', () => {
  const model = buildModel(stock, []);
  for (const type of ['letter', 'spelling']) for (let level = 1; level < LETTER_FINAL; level++) {
    const pool = consonantLevel(model, level);
    for (const letterChoices of [3, 4, 5, 6]) {
      const settings = { ...DEFAULT_SETTINGS, letterChoices };
      const history = {};
      const seen = new Map();
      for (const target of roundTargets(pool, 15)) {
        const options = optionsFor(target, pool, { model, settings, type, category: 'consonant', level, history });
        assert.equal(options.length, Math.min(letterChoices, pool.length), `স্তর ${level}, ${letterChoices} chosen: ${options.length} tiles`);
        assert.equal(new Set(options.map((c) => c.id)).size, options.length, 'different letters');
        assert.ok(options.includes(target), 'the answer is among them');
        assert.ok(options.every((c) => pool.includes(c)), 'all from the level');
        for (const c of options) seen.set(c.id, (seen.get(c.id) || 0) + 1);
      }
      const counts = [...seen.values()];
      assert.equal(seen.size, pool.length, 'every letter of the level comes up');
      assert.ok(Math.max(...counts) - Math.min(...counts) <= 3, `offered evenly: ${counts}`);
    }
  }
  assert.equal(DEFAULT_SETTINGS.letterChoices, 3);
  const shosh = consonantLevel(model, 7);                                   // শ ষ স হ: the sound-alike letters are the level itself
  const options = optionsFor(shosh[0], shosh, { model, settings: { ...DEFAULT_SETTINGS, letterChoices: 4 }, type: 'letter', category: 'consonant', level: 7 });
  assert.equal(options.length, 4, 'a level\'s own sound-alike letters all come');
});

test('consonant games, চূড়ান্ত: five letters from all 39, mixed; similar-sounding letters stay apart in the listening game unless allowed', () => {
  const model = buildModel(stock, []);
  const all = consonantLevel(model, LETTER_FINAL);
  const alike = (a, b) => SOUND_ALIKE.some((g) => g.includes(a.letter) && g.includes(b.letter));
  for (const letterChoices of [3, 6]) {
    const history = {};
    for (const target of roundTargets(all, 40)) {
      const settings = { ...DEFAULT_SETTINGS, letterChoices };
      const options = optionsFor(target, all, { model, settings, type: 'letter', category: 'consonant', level: LETTER_FINAL, history });
      assert.equal(options.length, FINAL_TILES, 'always five, whatever the setting');
      assert.equal(new Set(options.map((c) => c.id)).size, 5);
      assert.ok(options.includes(target));
      assert.ok(!options.some((c) => c !== target && alike(c, target)), 'no letter that sounds like the answer');
    }
  }
  // with the setting on, they may come together: শ with ষ or স in some of 200 questions (by chance, a miss
  // in all of them has a probability of about 1 in 10^19; a round of 80 mixed questions could miss them)
  const sho = all.find((c) => c.letter === 'শ');
  let together = 0;
  for (let i = 0; i < 200; i++) {
    const allowed = optionsFor(sho, all, { model, settings: { ...DEFAULT_SETTINGS, soundAlikeDistractors: true }, type: 'letter', category: 'consonant', level: LETTER_FINAL, history: {} });
    if (allowed.some((c) => c !== sho && alike(c, sho))) together++;
  }
  assert.ok(together > 0, 'with the setting on, similar-sounding letters may come together');
  const picture = optionsFor(all[0], all, { model, settings: DEFAULT_SETTINGS, type: 'spelling', category: 'consonant', level: LETTER_FINAL });
  assert.equal(picture.length, FINAL_TILES, 'the picture game\'s final level: five too');
});

test('vowel games: easy offers the pair as before; hard offers three of the group by default, the whole group when six are chosen', () => {
  const model = buildModel(stock, []);
  const vowels = model.letters.filter((c) => c.part === 'vowel');
  for (const target of vowels) {
    const easy = optionsFor(target, vowels, { model, settings: DEFAULT_SETTINGS, type: 'letter', category: 'vowel', difficulty: 'easy' });
    assert.equal(easy.length, 2, 'easy: two, as before');
    const group = groupFor(target, { model, category: 'vowel', difficulty: 'hard' });
    for (const type of ['letter', 'spelling']) {
      const hard = optionsFor(target, vowels, { model, settings: DEFAULT_SETTINGS, type, category: 'vowel', difficulty: 'hard', history: {} });
      assert.equal(hard.length, 3, 'hard: three by default');
      assert.ok(hard.includes(target) && hard.every((c) => group.includes(c)), 'from the answer\'s own group');
      const whole = optionsFor(target, vowels, { model, settings: { ...DEFAULT_SETTINGS, letterChoices: 6 }, type, category: 'vowel', difficulty: 'hard', history: {} });
      assert.deepEqual(new Set(whole.map((c) => c.id)), new Set(group.map((c) => c.id)), 'six chosen: the whole group (five or six), as it used to be');
    }
  }
});

test('the listening number game has the counting game\'s levels and answers: easy two neighbours, the smaller first; hard five of the level', () => {
  const model = buildModel(stock, []);
  for (let level = 1; level <= COUNT_FINAL; level++) {
    const pool = poolFor('number', { model, state: {}, level });
    assert.deepEqual(pool, poolFor('count', { model, state: {}, level }), `স্তর ${level}: the same numbers as the counting game`);
    const history = {};
    const targets = roundTargets(pool, 10);
    targets.forEach((target, i) => {
      const [a, b, ...rest] = optionsFor(target, pool, { model, settings: DEFAULT_SETTINGS, type: 'number', difficulty: 'easy', history, next: targets[i + 1] });
      assert.equal(rest.length, 0);
      assert.equal(b.n, a.n + 1, 'two neighbours, the smaller first');
      assert.ok([a.n, b.n].includes(target.n));
    });
    const hard = {};
    for (const target of roundTargets(pool, 10)) {
      const options = optionsFor(target, pool, { model, settings: { ...DEFAULT_SETTINGS, choices: 3 }, type: 'number', difficulty: 'hard', history: hard });
      assert.equal(new Set(options.map((c) => c.n)).size, 5, 'five different numbers, whatever the mixed game\'s tile setting');
      assert.ok(options.includes(target) && options.every((c) => pool.includes(c)), 'all from the level');
    }
  }
});

test('settings: the menu lock is off by default and takes only true or false', () => {
  assert.equal(DEFAULT_SETTINGS.menuLock, false);
  assert.equal(sanitizeSettings({ menuLock: true }).menuLock, true);
  assert.equal(sanitizeSettings({ menuLock: 'yes' }).menuLock, false);
  assert.equal(sanitizeSettings({}).menuLock, false);
});

// ---- ছড়া: the rhymes, one card per verse -------------------------------------------------------

test('rhymes: every verse has its picture and small copy in its rhyme folder, and its voice or the chime; text in NFC; বোম্বাগড়ের রাজা as printed', () => {
  assert.ok(rhymes.length >= 1, 'the app comes with rhymes');
  for (const r of rhymes) {
    assert.ok(r.title && r.title === r.title.normalize('NFC'), `${r.id}: a title, in NFC`);
    assert.deepEqual(r.verses.map((v) => v.id), r.verses.map((_, i) => `${r.id}-${String(i + 1).padStart(2, '0')}`), `${r.id}: its verses in order`);
    assert.deepEqual(r.verses.map((v) => v.numeral).slice(0, 3), ['১', '২', '৩'].slice(0, r.verses.length));
    for (const v of r.verses) {
      assert.equal(v.image, `assets/rhymes/${r.id}/${v.id}.webp`);
      assert.equal(v.thumb, `assets/rhymes/${r.id}/${v.id}.thumb.webp`);
      assert.ok(v.audio === `assets/rhymes/${r.id}/${v.id}.m4a` || (v.audio === 'assets/rhymes/placeholder.m4a' && v.placeholder), `${v.id}: its voice, or the chime`);
      assert.ok(v.width > 0 && v.height > 0, `${v.id}: the picture's size is known`);
      assert.ok(v.lines.length && v.lines.every((l) => l === l.normalize('NFC')), `${v.id}: its lines, in NFC`);
    }
  }
  const raja = rhymes.find((r) => r.title === 'বোম্বাগড়ের রাজা'.normalize('NFC'));
  if (raja) {                                           // the app's first rhyme: as printed
    assert.equal(raja.author, 'সুকুমার রায়'.normalize('NFC'));
    assert.equal(raja.verses.length, 15);
    assert.equal(raja.verses[0].lines.length, 2, 'the first verse has two lines');
    assert.ok(raja.verses[7].lines[0].includes('‌'), 'ট্যাঁক্‌ঘড়ি keeps its ZWNJ');
  }
});

test('rhymes: damaged entries are dropped, never shown', () => {
  const ok = { id: 'r02', title: 'ছড়া', verses: [{ id: 'r02-01', lines: ['এক'] }] };
  const out = cleanRhymes([
    ok,
    { id: 'x1', title: 'ভুল', verses: [{ id: 'x1-01', lines: ['এক'] }] },                 // a bad rhyme id
    { id: 'r03', title: '', verses: [{ id: 'r03-01', lines: ['এক'] }] },                  // no title
    { id: 'r04', title: 'শূন্য', verses: [{ id: 'r04-01', lines: [] }, { id: 'r05-01', lines: ['অন্য ছড়ার'] }] },   // nothing left
    { id: 'r06', title: 'ছবি', verses: [{ id: 'r06-01', lines: ['এক'], image: 'https://evil.example/x.png', thumb: 'assets/img/rhymes/x.webp', audio: '../../secret.m4a' }] },
    { id: 'r07', retired: '2026-11-17', title_was: 'পুরোনো' },                               // removed: its id stays taken
    { id: 'r100', title: 'অনেক', verses: [{ id: 'r100-001', lines: ['এক'], image: 'assets/rhymes/r100/r100-001.webp', audio: 'assets/rhymes/placeholder.m4a', placeholder: true }] },
  ]);
  assert.deepEqual(out.map((r) => r.id), ['r02', 'r06', 'r100']);
  assert.equal(out[2].verses[0].image, 'assets/rhymes/r100/r100-001.webp', 'three-digit ids: room for many rhymes');
  assert.ok(out[2].verses[0].placeholder);
  assert.equal(out[1].verses[0].thumb, null, 'only small pictures from the rhyme folders');
  assert.equal(out[0].verses[0].numeral, '১', 'a missing number is written in Bangla digits');
  assert.equal(out[1].verses[0].image, null, 'only pictures from assets/img/rhymes');
  assert.equal(out[1].verses[0].audio, null, 'only recordings from assets/audio/rhymes');
  assert.deepEqual(cleanRhymes(null), []);
});

test('rhymes: verse cards in the model; the first shows the title; own picture and voice replace the stock ones', () => {
  const photo = new Blob([png()], { type: 'image/png' });
  const voice = new Blob([wav()], { type: 'audio/wav' });
  const r = rhymes.find((x) => x.verses.length >= 3);   // a rhyme with at least three verses
  const [v1, v2, v3] = r.verses;
  const model = buildModel(stock, [{ id: v3.id, imageBlob: photo, audioBlob: voice }]);
  assert.equal(model.verses.length, rhymes.reduce((n, x) => n + x.verses.length, 0));
  assert.equal(model.rhymes.find((x) => x.id === r.id).verses.length, r.verses.length);
  const first = model.cards.get(v1.id);
  assert.equal(first.kind, 'verse');
  assert.ok(first.first);
  assert.equal(first.title, r.title);
  assert.equal(first.author, r.author);
  assert.equal(first.picture.kind, 'image');
  assert.ok(Math.abs(first.picture.ratio - v1.width / v1.height) < 1e-6, 'the stock picture brings its shape');
  assert.equal(first.tile.src, v1.thumb, 'tiles show the small copy');
  assert.equal(first.audio, v1.audio);
  assert.equal(first.placeholderVoice, !!v1.placeholder, 'the chime is known as such');
  assert.ok(!model.cards.get(v2.id).first);
  const own = model.cards.get(v3.id);
  assert.equal(own.picture.kind, 'photo');
  assert.equal(own.audio, voice);
  assert.equal(own.tile.kind, 'photo', 'the family picture on the tiles too');
  assert.equal(own.placeholderVoice, false);
  assert.deepEqual(cardChanges(own), { any: true, photo: true, voice: true });
  assert.equal(cardChanges(first).any, false);
  assert.equal(own.lines.join(' '), v3.lines.join(' '), 'the text is the rhyme as printed');
});

test('rhymes: a verse keeps only its picture and recording; its text cannot be changed', () => {
  const photo = new Blob([png()], { type: 'image/png' });
  const voice = new Blob([wav()], { type: 'audio/wav' });
  assert.ok(isVerseId('r01-15') && isVerseId('r100-001') && !isVerseId('r01') && !isVerseId('r1-01') && !isVerseId('v01') && !isVerseId('r1000-01'));
  const rec = compactCardRecord({ id: 'r01-02', imageBlob: photo, audioBlob: voice, lines: ['অন্য লেখা'], word: 'বদল', numberAudioBlob: voice, updated: 7 });
  assert.deepEqual(Object.keys(rec).sort(), ['audioBlob', 'id', 'imageBlob', 'updated']);
  assert.equal(compactCardRecord({ id: 'r01-02', lines: ['অন্য লেখা'] }), null, 'nothing of its own: no record');
  const ids = cardIds(stock);
  assert.ok(rhymes.every((x) => x.verses.every((v) => ids.has(v.id))), 'every verse is a card');
});

test('rhymes: a verse picture and recording travel in a backup, and nothing else of it', async () => {
  const photo = new Blob([png()], { type: 'image/png' });
  const voice = new Blob([wav()], { type: 'audio/wav' });
  const entries = backupEntries({ records: [{ id: 'r01-05', imageBlob: photo, audioBlob: voice, updated: 3 }], settings: { ...DEFAULT_SETTINGS, verseScale: 130 }, tallies: {}, branding: {}, clips: {}, uiText: {} });
  const raw = entries.find(([name]) => name === 'customization.json')[1];
  const manifest = JSON.parse(typeof raw === 'string' ? raw : new TextDecoder().decode(raw));
  const card = manifest.cards.find((c) => c.id === 'r01-05');
  assert.equal(card.image.file, 'media/r01-05-photo.png');
  assert.equal(card.audio.file, 'media/r01-05-verse.wav');
  const files = await readZip(await makeZip(entries));
  const { plan, report } = parseBackupFiles(files, cardIds(stock));
  assert.equal(report.skipped.length, 0);
  const r = plan.records.find((x) => x.id === 'r01-05');
  assert.equal(r.imageBlob.type, 'image/png');
  assert.equal(r.audioBlob.type, 'audio/wav');
  assert.equal(plan.settings.verseScale, 130);
  // an older app (no rhymes) skips the verse instead of failing
  const older = parseBackupFiles(files, cardIds({ letters, numbers }));
  assert.ok(!older.plan.records.some((x) => x.id === 'r01-05'));
});

test('settings: the rhymes text size is 100 % by default, 70–160 %', () => {
  assert.equal(DEFAULT_SETTINGS.verseScale, 100);
  assert.equal(sanitizeSettings({ verseScale: 400 }).verseScale, 160);
  assert.equal(sanitizeSettings({ verseScale: 10 }).verseScale, 70);
  assert.equal(sanitizeSettings({ verseScale: 'big' }).verseScale, 100);
});

// ---- a family's own rhymes (8.12) --------------------------------------------------------------------

const ownRecord = (id, extra = {}) => ({
  id, created: 1000 + Number(id.slice(1)), updated: 2000, title: `ছড়া ${id}`, author: 'মা',
  verses: [
    { lines: ['আয় রে আয় টিয়ে', 'নায়ে ভরা দিয়ে'], audioBlob: new Blob([wav()], { type: 'audio/wav' }) },
    { lines: ['এক যে ছিল রাজা'], audioBlob: new Blob([wav()], { type: 'audio/wav' }), imageBlob: new Blob([png()], { type: 'image/png' }) },
  ],
  ...extra,
});

test('own rhymes: ids, text and the stored record', () => {
  assert.ok(isOwnRhymeId('u01') && isOwnRhymeId('u100') && !isOwnRhymeId('u1') && !isOwnRhymeId('r01') && !isOwnRhymeId('u01-01') && !isOwnRhymeId('u1000'));
  assert.ok(isOwnVerseId('u01-02') && !isOwnVerseId('r01-02') && !isOwnVerseId('u01'));
  assert.ok(!isVerseId('u01-01'), 'an own rhyme card is not an app verse');
  assert.equal(cleanRhymeText('  Twinkle,\t twinkle  ', 60), 'Twinkle, twinkle', 'any language; spaces tidied');
  assert.equal(cleanRhymeText('<b>x</b>', 60), null);
  assert.equal(cleanRhymeText('এক\u0007', 60), null);
  assert.equal(cleanRhymeText('ক'.repeat(61), 60), null);
  assert.equal(cleanRhymeText('   ', 60), '');
  const rec = compactCardRecord({
    ...ownRecord('u01'), junk: 1, imageBlob: new Blob([png()]),
    verses: [
      { lines: ['  এক  ', '', '<script>', 'দুই'], audioBlob: new Blob([wav()]), extra: 'x' },
      { lines: ['   '] },                                          // nothing left: the card goes
      { lines: Array.from({ length: 9 }, (_, i) => `চরণ ${i}`) },
    ],
  });
  assert.deepEqual(Object.keys(rec).sort(), ['author', 'created', 'id', 'title', 'updated', 'verses']);
  assert.equal(rec.verses.length, 2);
  assert.deepEqual(rec.verses[0].lines, ['এক', 'দুই'], 'bad lines are left out');
  assert.deepEqual(Object.keys(rec.verses[0]).sort(), ['audioBlob', 'lines']);
  assert.equal(rec.verses[1].lines.length, OWN_RHYME.lines, 'at most six lines on a card');
  assert.equal(compactCardRecord({ ...ownRecord('u02'), title: '' }), null, 'a rhyme needs its name');
  assert.equal(compactCardRecord({ ...ownRecord('u02'), verses: [{ lines: [''] }] }), null, 'and at least one card');
  assert.equal(compactCardRecord({ ...ownRecord('u02'), verses: Array.from({ length: 40 }, () => ({ lines: ['এক'] })) }).verses.length, OWN_RHYME.cards);
  const copy = cloneRecord(rec);
  copy.verses[0].lines.push('তিন');
  assert.equal(rec.verses[0].lines.length, 2, 'a copy does not change the original');
  assert.equal(nextOwnRhymeId([]), 'u01');
  assert.equal(nextOwnRhymeId(['c01', 'u01', 'u07', 'r03']), 'u08');
  assert.equal(nextOwnRhymeId(['u99']), 'u100');
});

test('own rhymes: in the one list, after the app\'s, in the family\'s order; the app\'s rhymes as they were', () => {
  const plain = buildModel(stock, []);
  const model = buildModel(stock, [ownRecord('u02'), ownRecord('u01')]);
  assert.deepEqual(model.rhymes.map((r) => r.id), [...rhymes.map((r) => r.id), 'u01', 'u02']);
  for (const r of rhymes) {
    const a = plain.rhymes.find((x) => x.id === r.id), b = model.rhymes.find((x) => x.id === r.id);
    assert.deepEqual(b.verses.map((v) => [v.id, v.text, v.picture.src, v.audio]), a.verses.map((v) => [v.id, v.text, v.picture.src, v.audio]), `${r.id} unchanged`);
    assert.equal(b.own, false);
  }
  const u01 = model.rhymes.find((r) => r.id === 'u01');
  assert.equal(u01.own, true);
  assert.deepEqual(u01.verses.map((v) => [v.id, v.numeral, v.first]), [['u01-01', '১', true], ['u01-02', '২', false]]);
  const [c1, c2] = u01.verses;
  assert.equal(c1.kind, 'verse');
  assert.equal(c1.title, 'ছড়া u01');
  assert.equal(c1.author, 'মা');
  assert.deepEqual(c1.lines, ['আয় রে আয় টিয়ে', 'নায়ে ভরা দিয়ে']);
  assert.deepEqual(c1.picture, { kind: 'image', src: OWN_RHYME_PICTURE, ratio: 0.8, placeholder: true }, 'no picture of its own: the own-rhyme picture, 4:5');
  assert.equal(c1.tile.src, OWN_RHYME_THUMB);
  assert.ok(c1.audio instanceof Blob && !c1.placeholderVoice && c1.ownRhyme);
  assert.equal(c2.picture.kind, 'photo');
  assert.equal(model.cards.get('u01-02'), c2, 'every card can be opened by its id');
  assert.equal(model.verses.length, plain.verses.length + 4);
  // the family's order: named rhymes first, as named; the rest after, as they were
  const ordered = buildModel(stock, [ownRecord('u01'), ownRecord('u02')], { order: ['u02', 'r03', 'gone', 'r01'] });
  assert.deepEqual(ordered.rhymes.map((r) => r.id), ['u02', 'r03', 'r01', ...rhymes.map((r) => r.id).filter((id) => id !== 'r01' && id !== 'r03'), 'u01']);
  assert.deepEqual(orderRhymes([{ id: 'r01' }, { id: 'r02' }], null).map((r) => r.id), ['r01', 'r02']);
  // a card whose recording did not come back from a backup still shows, and asks for a voice
  const noVoice = buildModel(stock, [{ ...ownRecord('u03'), verses: [{ lines: ['এক'] }] }]).cards.get('u03-01');
  assert.equal(noVoice.audio, null);
  assert.equal(noVoice.placeholderVoice, true);
});

test('settings: the rhymes\' order is a list of rhyme ids, each once', () => {
  assert.deepEqual(DEFAULT_SETTINGS.rhymeOrder, []);
  assert.ok(Object.isFrozen(DEFAULT_SETTINGS.rhymeOrder));
  assert.deepEqual(sanitizeSettings({}).rhymeOrder, []);
  assert.deepEqual(sanitizeSettings({ rhymeOrder: ['u01', 'r02', 'u01', 'x', 5, 'r1', '../', 'r100', 'c01'] }).rhymeOrder, ['u01', 'r02', 'r100']);
  assert.deepEqual(sanitizeSettings({ rhymeOrder: 'r01' }).rhymeOrder, []);
  assert.equal(sanitizeSettings({ rhymeOrder: Array.from({ length: 500 }, (_, i) => `u${100 + i}`) }).rhymeOrder.length, 300);
  const s = sanitizeSettings(null);
  s.rhymeOrder.push('r01');
  assert.deepEqual(sanitizeSettings(null).rhymeOrder, [], 'each answer has its own list');
});

test('own rhymes: travel in a backup with their recordings and pictures', async () => {
  const entries = backupEntries({ records: [ownRecord('u01')], settings: { ...DEFAULT_SETTINGS, rhymeOrder: ['u01', 'r02'] }, tallies: {}, branding: {}, clips: {}, uiText: {} });
  const names = entries.map(([name]) => name);
  assert.ok(names.includes('media/u01-01-verse.wav') && names.includes('media/u01-02-verse.wav') && names.includes('media/u01-02-photo.png'));
  const raw = entries.find(([name]) => name === 'customization.json')[1];
  const card = JSON.parse(raw).cards.find((c) => c.id === 'u01');
  assert.equal(card.title, 'ছড়া u01');
  assert.deepEqual(card.verses[0].lines, ['আয় রে আয় টিয়ে', 'নায়ে ভরা দিয়ে']);
  const files = await readZip(await makeZip(entries));
  const { plan, report } = parseBackupFiles(files, cardIds(stock));
  assert.equal(report.skipped.length, 0);
  const r = plan.records.find((x) => x.id === 'u01');
  assert.deepEqual([r.title, r.author, r.created, r.updated], ['ছড়া u01', 'মা', 1001, 2000]);
  assert.equal(r.verses.length, 2);
  assert.equal(r.verses[0].audioBlob.type, 'audio/wav');
  assert.equal(r.verses[0].imageBlob, undefined);
  assert.equal(r.verses[1].imageBlob.type, 'image/png');
  assert.deepEqual(plan.settings.rhymeOrder, ['u01', 'r02']);
});

test('own rhymes: a hostile backup cannot bring bad text, fake files or a flood of cards', async () => {
  const html = new TextEncoder().encode('<html><script>alert(1)</script></html>');
  const manifest = {
    format: 'amar-borno-mala-backup', version: 7,
    cards: [
      { id: 'u01', title: '<img src=x onerror=alert(1)>', verses: [{ lines: ['এক'] }] },                       // no acceptable name: skipped
      { id: 'u02', title: 'ভালো', author: 'x'.repeat(500), verses: [
        { lines: ['<script>alert(1)</script>', 'ঠিক আছে'], audio: { file: 'media/fake.wav' }, image: { file: 'media/fake.png' } },
        { lines: [] },
        ...Array.from({ length: 40 }, () => ({ lines: ['আবার'] })),
      ] },
      { id: 'u1', title: 'ভুল', verses: [{ lines: ['এক'] }] },                                               // not an id
      { id: 'u03', title: 'শূন্য', verses: 'none' },
    ],
  };
  const files = await readZip(await makeZip([['customization.json', JSON.stringify(manifest)], ['media/fake.png', html], ['media/fake.wav', html]]));
  const { plan, report } = parseBackupFiles(files, cardIds(stock));
  assert.deepEqual(plan.records.map((r) => r.id), ['u02']);
  const u02 = plan.records[0];
  assert.equal(u02.author, undefined, 'a writer too long is left out');
  assert.deepEqual(u02.verses[0].lines, ['ঠিক আছে']);
  assert.equal(u02.verses[0].audioBlob, undefined, 'not a WAV: not stored');
  assert.equal(u02.verses[0].imageBlob, undefined, 'not a picture: not stored');
  assert.equal(u02.verses.length, OWN_RHYME.cards - 1, 'at most 30 cards are read, and the empty one is dropped');
  assert.ok(report.skipped.length >= 7);
});

test('own rhymes: merging a backup keeps a different rhyme that has the same id', async () => {
  const db = new Map();
  const fake = {
    async getAllCardRecords() { return [...db.values()]; },
    async getCardRecord(id) { return db.get(id) || null; },
    async putCardRecord(r) { const c = compactCardRecord(r); if (c) db.set(c.id, c); return c; },
    async clearAll() { db.clear(); },
    async saveBranding() {}, async setClip() {}, async setMeta() {},
    async getUiText() { return { prompts: {}, praise: {}, right: {}, wrong: {} }; },
  };
  await fake.putCardRecord(ownRecord('u01', { title: 'এই ডিভাইসের', created: 5 }));
  const theirs = ownRecord('u01', { title: 'অন্য ডিভাইসের', created: 9, updated: 1 });
  const same = ownRecord('u02', { title: 'নতুন নাম', created: 1002, updated: 9999 });
  await fake.putCardRecord(ownRecord('u02', { title: 'পুরোনো নাম' }));
  const zip = await makeZip(backupEntries({ records: [theirs, same], settings: DEFAULT_SETTINGS, tallies: {}, branding: {}, clips: {}, uiText: {} }));
  await importBackup(zip, fake, cardIds(stock), { mode: 'merge' });
  const titles = Object.fromEntries([...db.values()].map((r) => [r.id, r.title]));
  assert.deepEqual(titles, { u01: 'এই ডিভাইসের', u02: 'নতুন নাম', u03: 'অন্য ডিভাইসের' }, 'the other device\'s u01 comes in as u03; the same rhyme (u02) is updated');
  await importBackup(zip, fake, cardIds(stock), { mode: 'replace' });
  assert.deepEqual([...db.keys()].sort(), ['u01', 'u02'], 'replace: the backup\'s rhymes, as they were');
});

// ---- merging a letter: both devices' own cards (8.12) --------------------------------------------------

const voiceOf = () => new Blob([wav()], { type: 'audio/wav' });

test('merge: a letter keeps both devices\' own cards; a taken id gets the next free one; the same word only once', () => {
  const mine = { id: 'c23', updated: 200, customWords: [{ id: 'c23-u1', word: 'বাবা', audioBlob: voiceOf() }], primary: 'c23-u1', words: { 'c23-1': { meaning: 'my note' } } };
  const theirs = { id: 'c23', updated: 100, customWords: [{ id: 'c23-u1', word: 'বেলুন' }, { id: 'c23-u2', word: 'বাবা' }], primary: 'c23-u2', removed: ['c23-2'], letterAudioBlob: voiceOf() };
  // this device's letter is newer: it stays as it is, and the other device's own card বেলুন comes in as c23-u2
  const a = mergeLetter(mine, theirs);
  assert.deepEqual(a.record.customWords.map((w) => [w.id, w.word]), [['c23-u1', 'বাবা'], ['c23-u2', 'বেলুন']]);
  assert.equal(a.record.customWords[0].audioBlob, mine.customWords[0].audioBlob, 'this device\'s card keeps its voice');
  assert.deepEqual([a.record.primary, a.record.removed, a.record.letterAudioBlob, a.record.words['c23-1'].meaning], ['c23-u1', undefined, undefined, 'my note'], 'the rest of the letter: the newer version');
  assert.deepEqual([a.added, a.skipped, a.changed, a.record.updated], [1, 0, true, 200]);
  assert.deepEqual(mine.customWords.map((w) => w.id), ['c23-u1'], 'the records given are not changed');
  // the backup's letter is newer: it stays as it is; this device's বাবা is the backup's বাবা, so nothing is added
  const b = mergeLetter({ ...mine, updated: 50 }, theirs);
  assert.deepEqual(b.record.customWords.map((w) => [w.id, w.word]), [['c23-u1', 'বেলুন'], ['c23-u2', 'বাবা']]);
  assert.deepEqual([b.record.primary, b.record.removed, b.added, b.changed, b.record.updated], ['c23-u2', ['c23-2'], 0, true, 100]);
  // nothing new on either side: this device's newer letter is left alone
  const c = mergeLetter(mine, { id: 'c23', updated: 10, customWords: [{ id: 'c23-u7', word: 'বাবা' }] });
  assert.equal(c.changed, false);
  // an id the order or the default still names is taken too; a card without a word is matched by its id
  const d = mergeLetter({ id: 'c23', updated: 1, customWords: [{ id: 'c23-u1', word: 'বল' }, { id: 'c23-u4', word: '' }] },
    { id: 'c23', updated: 9, customWords: [{ id: 'c23-u2', word: 'বেলুন' }], order: ['c23-u2', 'c23-u1', 'c23-1'] });
  assert.deepEqual(d.record.customWords.map((w) => [w.id, w.word]), [['c23-u2', 'বেলুন'], ['c23-u3', 'বল'], ['c23-u4', '']]);
  assert.ok(compactCardRecord(d.record), 'the merged letter is a valid record');
  // never more than the limit of own cards
  const many = (from, n) => Array.from({ length: n }, (_, i) => ({ id: `c23-u${from + i}`, word: `ব${String(from + i).replace(/\d/g, (x) => String.fromCharCode(0x09E6 + Number(x)))}` }));
  const e = mergeLetter({ id: 'c23', updated: 1, customWords: many(1, 95) }, { id: 'c23', updated: 2, customWords: many(200, 10) });
  assert.equal(e.record.customWords.length, OWN_CARDS_PER_LETTER);
  assert.deepEqual([e.added, e.skipped], [90, 5], 'the newer letter has 10; 90 of the other 95 fit');
});

test('merge: restoring a backup with মিশিয়ে নিই keeps both devices\' own cards of a letter', async () => {
  const db = new Map();
  const fake = {
    async getAllCardRecords() { return [...db.values()]; },
    async getCardRecord(id) { return db.get(id) || null; },
    async putCardRecord(r) { const c = compactCardRecord(r); if (c) db.set(c.id, c); return c; },
    async clearAll() { db.clear(); },
    async saveBranding() {}, async setClip() {}, async setMeta() {},
    async getUiText() { return { prompts: {}, praise: {}, right: {}, wrong: {} }; },
  };
  await fake.putCardRecord({ id: 'c23', updated: Date.now(), customWords: [{ id: 'c23-u1', word: 'বেলুন' }] });   // this device: its own বেলুন
  const other = [{ id: 'c23', updated: 1000, customWords: [{ id: 'c23-u1', word: 'বাবা', audioBlob: voiceOf() }], primary: 'c23-u1' },
    { id: 'c25', updated: 1000, customWords: [{ id: 'c25-u1', word: 'মা' }] }];
  const zip = await makeZip(backupEntries({ records: other, settings: DEFAULT_SETTINGS, tallies: {}, branding: {}, clips: {}, uiText: {} }));
  const report = await importBackup(zip, fake, cardIds(stock), { mode: 'merge' });
  assert.deepEqual(db.get('c23').customWords.map((w) => [w.id, w.word]), [['c23-u1', 'বেলুন'], ['c23-u2', 'বাবা']]);
  assert.equal(db.get('c23').customWords[1].audioBlob.type, 'audio/wav', 'the other device\'s card comes with its voice');
  assert.equal(db.get('c23').primary, undefined, 'this device\'s letter is newer: its default stays');
  assert.deepEqual(db.get('c25').customWords.map((w) => w.word), ['মা'], 'a letter only the backup changed comes in as it is');
  assert.equal(report.cards, 2);
  await importBackup(zip, fake, cardIds(stock), { mode: 'merge' });
  assert.equal(db.get('c23').customWords.length, 2, 'merging the same backup again adds nothing');
});

test('backup: a letter brings up to 100 own cards, and says when there were more', async () => {
  const words = (n) => Array.from({ length: n }, (_, i) => ({ id: `c23-u${i + 1}`, word: `বা${String(i + 1).replace(/\d/g, (x) => String.fromCharCode(0x09E6 + Number(x)))}` }));
  for (const [n, kept, skipped] of [[25, 25, 0], [120, 100, 1]]) {
    const manifest = { format: 'amar-borno-mala-backup', version: 7, cards: [{ id: 'c23', updated: 1, customWords: words(n) }] };
    const files = await readZip(await makeZip([['customization.json', JSON.stringify(manifest)]]));
    const { plan, report } = parseBackupFiles(files, cardIds(stock));
    assert.equal(plan.records[0].customWords.length, kept, `${n} own cards in the backup`);
    assert.equal(report.skipped.length, skipped);
  }
});
