// The games. Rules live in quiz-engine.js; this file draws them and handles taps.
// Every game answers the same way: a right answer turns green and says one of the
// "right" words; a wrong one turns pink (it stays, unless the grown-up switched that
// off) and says one of the "wrong" phrases. While a right answer is rewarded the
// tiles are locked, so a double tap can never skip a question. Play screens fill the
// screen exactly: nothing to scroll. Below every game screen, the menu and the settings
// are a tap away (each keeping its lock), so nobody has to go back to the slate first.

import { h, mount, flash, brandSrc, holdButton } from './dom.js';
import { icon } from './icons.js';
import { pictureNode, glyphNode } from './picture.js';
import { poolFor, optionsFor, roundTargets, pictureWordQuestion, roundLengthFor, gameWords, makeBag, COUNT_FINAL, countRange, LETTER_FINAL, consonantLevel, letterTiles } from './quiz-engine.js';
import { toBanglaDigits } from './numbers.js';

import { T } from './text.js';
const PINK_MS = 1200;            // when a wrong tile does not stay pink: back to normal after this long
const BAGS_KEY = 'amar-borno-mala-bags';   // the end-of-game sentences' order, kept across visits

const TITLES = {
  number: T('games.songkhyar_khela'),
  letter: { vowel: T('games.sboroborner_khela'), consonant: T('games.byonjonoborner_khela') },
  spelling: T('games.chhobi_shobd_milai'),
  mixed: T('games.born_songkhya_milai'),
  count: T('games.chhobite_gune_songkhya_melai'),
};

// Easy or hard, chosen after the level in the number games and straight away in the vowel games. The
// consonant games have levels only: the level is the whole choice.
const NUMBER_LEVELS = {
  easy: [T('games.sohoj'), T('games.pashapashi_duti_songkhya')],
  hard: [T('games.kothin'), T('games.jekono_panchti_songkhya')],
};
/** The vowel games' two choices; the hard one says how many letters of the group come each time (a setting). */
const vowelLevels = (settings) => {
  const n = letterTiles(settings);
  const each = n >= 6 ? T('games.protibar_doler_sob_born') : T('games.protibar_dol_theke_tti_born', { count: toBanglaDigits(n) });
  return {
    easy: [T('games.sohoj_joray_joray'), T('games.o_a_i_i')],
    hard: [T('games.kothin_bor_dole'), `${T('games.prothom_dol_o_a')} ${each}`],
  };
};

export class QuizView {
  constructor(root, app) {
    this.root = root;
    this.app = app;
    this.run = null;
    this.onKey = (e) => { if (e.key === 'Escape' && !this.root.hidden) this.close(); };
    document.addEventListener('keydown', this.onKey);
  }

  get audio() { return this.app.audio; }

  /** Open a test from the learn screen. The mixed test starts at once. The two number games (counting,
   *  and listening) first ask which of their ten levels (স্তর) or চূড়ান্ত, then easy or hard; the two
   *  consonant games ask only which of their nine levels or চূড়ান্ত; the vowel games ask easy or hard. */
  open({ type, category, level }) {
    this.audio.cancel();
    this.root.hidden = false;
    this.root.classList.remove('fit');
    document.body.classList.add('overlay-open');
    if (type === 'mixed') { this.start({ type, category: 'mixed', difficulty: 'mixed' }); return; }
    const numbers = type === 'count' || type === 'number';
    if (numbers && !level) { this.chooseNumberLevel(type); return; }
    if (!numbers && category === 'consonant') {
      if (level) this.start({ type, category, level });
      else this.chooseLetterLevel(type);
      return;
    }
    const levels = numbers ? NUMBER_LEVELS : vowelLevels(this.app.settings);
    const title = type === 'letter' ? TITLES.letter[category] : TITLES[type];
    const [lo, hi] = countRange(level);
    const [from, to, n] = [lo, hi, level].map((x) => toBanglaDigits(x));
    const note = type === 'spelling' ? h('p', { class: 'level-note' }, T('games.chhobi_dekhe_thik_shobdoti'))
      : numbers ? h('p', { class: 'level-note' }, level === COUNT_FINAL ? T('games.churanto_note', { from, to }) : T('games.stor_note', { n, from, to }))
        : null;
    const option = (difficulty) => h('button', { type: 'button', class: ['level', `level-${difficulty}`], dataset: { difficulty } },
      h('span', { class: 'level-mark', 'aria-hidden': 'true' }, difficulty === 'easy' ? T('games.1') : T('games.2')),
      h('strong', {}, levels[difficulty][0]),
      h('small', {}, levels[difficulty][1]));
    const levelsBox = h('div', { class: 'levels' }, option('easy'), option('hard'));
    levelsBox.addEventListener('click', (e) => {
      const b = e.target.closest('[data-difficulty]');
      if (b) this.start({ type, category, difficulty: b.dataset.difficulty, level });
    });
    mount(this.root, h('div', { class: 'quiz quiz-levels', role: 'dialog', 'aria-modal': 'true', 'aria-labelledby': 'quiz-title' },
      this.topBar(h('h1', { class: 'quiz-title', id: 'quiz-title' }, title)),
      h('section', { class: 'level-card' }, note, h('h2', {}, T('games.konota_khelobe')), levelsBox),
      this.footBar()));
    levelsBox.querySelector('button').focus();
  }

  /** The number games' ten levels (স্তর), each ten numbers (১–১০ … ৯১–১০০), and last চূড়ান্ত, the final test
   *  with all of them: the same for counting (`count`) and for listening (`number`). */
  chooseNumberLevel(type) {
    const stage = (level) => {
      const [from, to, n] = [...countRange(level), level].map((x) => toBanglaDigits(x));
      const final = level === COUNT_FINAL;
      return h('button', { type: 'button', class: ['level', 'stage', final && 'stage-final'], dataset: { level: String(level) } },
        h('strong', {}, final ? T('games.churanto') : T('games.stor', { n })),
        h('small', {}, final ? T('games.churanto_range', { from, to }) : T('games.stor_range', { from, to })));
    };
    this.chooseStage(TITLES[type], null, Array.from({ length: COUNT_FINAL }, (_, i) => stage(i + 1)),
      (level) => this.open({ type, category: type, level }));
  }

  /** The consonant games' nine levels (স্তর), each a row of the chart (ক খ গ ঘ ঙ … ৎ ং ঃ ঁ), and last
   *  চূড়ান্ত, the final level with all of them. A level starts the game at once: it is the whole choice. */
  chooseLetterLevel(type) {
    const stage = (level) => {
      const final = level === LETTER_FINAL;
      const letters = final ? null : consonantLevel(this.app.model, level).map((c) => glyphNode(c.letter));
      return h('button', { type: 'button', class: ['level', 'stage', final && 'stage-final'], dataset: { level: String(level) } },
        h('strong', {}, final ? T('games.churanto') : T('games.stor', { n: toBanglaDigits(level) })),
        final ? h('small', {}, T('games.sob_byonjonoborn_sob_sheshe')) : h('span', { class: 'stage-letters' }, letters));
    };
    const note = type === 'spelling' ? h('p', { class: 'level-note' }, T('games.chhobi_dekhe_thik_shobdoti')) : null;
    this.chooseStage(type === 'letter' ? TITLES.letter.consonant : TITLES.spelling, note,
      Array.from({ length: LETTER_FINAL }, (_, i) => stage(i + 1)),
      (level) => this.open({ type, category: 'consonant', level }));
  }

  /** A grid of levels (স্তর), the final one last and across the whole width. */
  chooseStage(title, note, buttons, onPick) {
    const stages = h('div', { class: 'levels stages' }, buttons);
    stages.addEventListener('click', (e) => {
      const b = e.target.closest('[data-level]');
      if (b) onPick(Number(b.dataset.level));
    });
    mount(this.root, h('div', { class: 'quiz quiz-levels', role: 'dialog', 'aria-modal': 'true', 'aria-labelledby': 'quiz-title' },
      this.topBar(h('h1', { class: 'quiz-title', id: 'quiz-title' }, title)),
      h('section', { class: 'level-card' }, note, h('h2', {}, T('games.kon_stor_khelobe')), stages),
      this.footBar()));
    stages.querySelector('button').focus();
  }

  topBar(middle, right = null) {
    const close = h('button', { type: 'button', class: 'round-btn quiz-close', 'aria-label': T('games.khela_bondh_kori') }, icon('close', { size: 22 }));
    close.addEventListener('click', () => this.close());
    // the logo, as on the main screen: back to the card, and the app says its name
    const b = this.app.branding;
    const logo = h('button', { type: 'button', class: 'quiz-brand', 'aria-label': T('games.shurur_pata_oyaper_nam') },
      h('img', { src: brandSrc(b), alt: '' }));
    logo.addEventListener('click', () => this.app.home());
    return h('header', { class: 'quiz-top' }, logo, middle, right || h('span', { class: 'quiz-top-spacer' }), close);
  }

  /** Below every game screen, like the menu's foot: the menu on the left, opening at the games, and the
   *  settings on the right, at their games section (খেলা), so a grown-up need not go back to the slate
   *  first. Each keeps its lock (Settings → স্লেট): with it on, a tap only shows a hint, and a long
   *  press acts, as on the slate (holdButton, dom.js). */
  footBar() {
    const { settings } = this.app;
    const ring = () => h('span', { class: 'hold-ring', 'aria-hidden': 'true' });
    const menuHint = h('span', { class: 'hold-hint', role: 'status' });
    const menu = h('button', { type: 'button', class: ['quiz-foot-btn', 'quiz-menu', settings.menuLock && 'locked'] },
      icon('cards', { size: 24 }), h('span', {}, T('games.menu')), ring());
    holdButton(menu, menuHint, {
      locked: () => !!this.app.settings.menuLock, message: () => T('games.menute_jete_chepe_rakhun'), act: () => this.app.openMenu('games'), actOnClick: true,
    });
    const gearHint = h('span', { class: 'hold-hint', role: 'status' });
    const gear = h('a', { class: ['quiz-foot-btn', 'quiz-settings', settings.settingsLock && 'locked'], href: 'settings.html#games' },
      icon('gear', { size: 24 }), h('span', {}, T('games.oyap_setings')), ring());
    holdButton(gear, gearHint, {
      locked: () => !!this.app.settings.settingsLock, message: () => T('games.setings_menute_jete_chepe_rakhun'), act: () => { location.href = gear.href; },
    });
    return h('footer', { class: 'quiz-foot' },
      h('span', { class: 'hold-wrap' }, menu, menuHint), h('span', { class: 'hold-wrap hold-wrap-end' }, gear, gearHint));
  }

  close() {
    this.audio.cancel();
    this.root.classList.remove('fit');
    this.run = null;
    this.root.hidden = true;
    mount(this.root);
    document.body.classList.remove('overlay-open');
    this.app.onQuizClosed();
  }

  start({ type, category, difficulty, level }) {
    this.bags?.right.reset();                    // a new game: new bags for the right and wrong words
    this.bags?.wrong.reset();
    const { model, state, settings } = this.app;
    let pool = poolFor(type, { model, state, category, difficulty, level });
    if (type === 'spelling') pool = pool.filter((card) => gameWords(card, settings.gamesAllCards).length);
    if (!pool.length) { this.close(); return; }
    const length = roundLengthFor(type, settings);
    this.run = { type, category, difficulty, level, pool, targets: roundTargets(pool, length), index: 0, hints: 0, history: {} };
    this.ask();
  }

  // ---- one question -----------------------------------------------------------

  ask() {
    const run = this.run;
    if (!run) return;
    if (run.index >= run.targets.length) { this.finish(); return; }
    const { model, settings } = this.app;
    const target = run.targets[run.index];
    const options = optionsFor(target, run.pool, { model, settings, type: run.type, category: run.category, difficulty: run.difficulty, level: run.level, history: run.history, next: run.targets[run.index + 1] });
    run.locked = false;
    run.misses = 0;
    run.hinted = false;
    if (run.type === 'spelling') this.askPictureWord(target, options);
    else if (run.type === 'count') this.askCount(target, options);
    else this.askListening(target, options);
    const first = run.index === 0;
    if (run.type === 'count') { if (first) this.audio.playPrompt('count'); }   // the picture is the question
    else if (run.type === 'spelling') {
      // no picture for this word yet: say the word, so the question can still be answered
      const word = run.question?.target?.word;
      (async () => {
        if (first) await this.audio.playPrompt('spell');
        if (word?.picture?.placeholder && this.run === run && run.question?.target?.word === word) this.audio.playWord(word);
      })();
    }
    else this.audio.playQuestion(target, { prompt: first ? 'listen-touch' : null });
  }

  dots() {
    const run = this.run;
    return h('div', { class: 'quiz-dots', role: 'progressbar', 'aria-valuemin': '0', 'aria-valuemax': String(run.targets.length), 'aria-valuenow': String(run.index), 'aria-label': T('games.kotodur_holo') },
      run.targets.map((_, i) => h('i', { class: i < run.index ? 'done' : i === run.index ? 'now' : null })));
  }

  /** A play screen: the question (a slate) and the answer tiles, filling the screen with nothing to scroll,
   *  and below them the menu and the settings. */
  play(kind, dataset, question, answers, topRight) {
    this.root.classList.add('fit');
    mount(this.root, h('div', { class: ['quiz', 'quiz-play', `quiz-${kind}`], role: 'dialog', 'aria-modal': 'true', 'aria-label': T('games.khela'), dataset },
      this.topBar(this.dots(), topRight),
      h('div', { class: 'quiz-stage' },
        h('section', { class: 'slate quiz-slate quiz-question' }, h('div', { class: 'slate-frame' }, h('div', { class: 'slate-board' }, question))),
        answers),
      this.footBar()));
  }

  /** The answer tiles. Rows and columns come from the number of tiles, upright or sideways. */
  answerGrid(items, { words = false } = {}) {
    const cls = `answers-${Math.min(items.length, 6)}`;
    const grid = h('div', { class: ['answers', cls, words && 'answers-words'] }, items.map((it) => h('button', {
      type: 'button', class: ['key', 'answer', it.cls], dataset: { id: it.id }, lang: 'bn', 'aria-label': it.label,
    }, h('span', { class: 'face' }, it.face))));
    grid.addEventListener('click', (e) => {
      const b = e.target.closest('[data-id]');
      if (b) this.answer(b.dataset.id, b);
    });
    return grid;
  }

  askListening(target, options) {
    const run = this.run;
    run.question = { target, options };
    const again = h('button', { type: 'button', class: 'round-btn quiz-again', 'aria-label': T('games.abar_shuni') }, icon('speaker', { size: 22 }), h('span', {}, T('games.abar_shuni')));
    again.addEventListener('click', () => { this.tell('again'); this.audio.playQuestion(target, { prompt: 'again' }); });
    const big = h('button', { type: 'button', class: 'big-speaker', 'aria-label': T('games.proshnoti_abar_shuni') }, icon('speaker', { size: 64 }));
    big.addEventListener('click', () => this.audio.playQuestion(target));
    this.hintBox = h('div', { class: 'quiz-hint', 'aria-live': 'polite' });
    const answers = this.answerGrid(options.map((c) => ({
      id: c.id, label: c.kind === 'letter' ? c.name : c.numeral, cls: c.kind === 'letter' ? `row-${c.row}` : 'key-num',
      face: c.kind === 'letter' ? glyphNode(c.letter) : h('span', { class: 'glyph' }, c.numeral),
    })));
    this.play(run.type, { target: target.id }, [
      h('div', { class: 'question-main' }, big, this.hintBox),
      this.feedback = h('p', { class: 'quiz-feedback', 'aria-live': 'polite' }),
      h('p', { class: 'quiz-prompt' }, this.app.ui?.prompts?.['listen-touch'] || T('games.mon_diye_shono_taropor')),
    ], answers, again);
  }

  showHint(target) {
    if (!this.hintBox || this.hintBox.childElementCount) return;
    const picture = target.kind === 'letter' ? target.words[0].picture : target.picture;
    this.hintBox.append(pictureNode(picture, { alt: target.kind === 'letter' ? target.words[0].word : target.word, size: 'hint' }));
    this.hintBox.parentElement?.classList.add('has-hint');   // the sound button makes room: the picture is big
  }

  askPictureWord(target, optionCards) {
    const run = this.run;
    const q = pictureWordQuestion(target, optionCards, Math.random, this.app.settings.gamesAllCards);
    run.question = q;
    const answers = this.answerGrid(q.options.map((o) => ({ id: o.word.id, label: o.word.word, cls: 'word-answer', face: o.word.word })), { words: true });
    const placeholder = q.target.word.picture.placeholder;
    this.play('spelling', { target: q.target.word.id }, [
      h('div', { class: 'question-main' }, h('div', { class: 'quiz-picture' }, pictureNode(q.target.word.picture, { alt: T('games.chhobi') })),
        placeholder ? this.hearWordButton(q.target.word) : null),
      this.feedback = h('p', { class: 'quiz-feedback', 'aria-live': 'polite' }),
      h('p', { class: 'quiz-prompt' }, placeholder ? T('games.shono_taropor_thik_shobdota') : this.app.ui?.prompts?.spell || T('games.chhobita_dekho_taropor_thik')),
    ], answers, h('span', { class: 'quiz-badge' }, icon('pictureWord', { size: 20 }), h('span', {}, T('games.shobd_mil'))));
  }

  /** A counting question: the number's picture fills the slate, as big as it can be, because there is so
   *  much to count; the child counts and touches its number. Nothing covers the picture for long: the
   *  game's sentence and the right and wrong words show briefly over its foot, then fade (css/child.css);
   *  "আবার শুনি" at the top says the sentence again. */
  askCount(target, options) {
    const run = this.run;
    run.question = { target, options };
    const sentence = this.app.ui?.prompts?.count || T('app.chhobite_gune_dekho_taropor');
    const answers = this.answerGrid(options.map((c) => ({ id: c.id, label: c.numeral, cls: 'key-num', face: h('span', { class: 'glyph' }, c.numeral) })));
    const again = h('button', { type: 'button', class: 'round-btn quiz-again', 'aria-label': T('games.abar_shuni') }, icon('speaker', { size: 22 }), h('span', {}, T('games.abar_shuni')));
    again.addEventListener('click', () => { this.show(sentence); this.audio.playPrompt('count'); });
    this.play('count', { target: target.id }, [
      h('div', { class: 'question-main' }, h('div', { class: 'quiz-picture' }, pictureNode(target.picture, { alt: T('games.chhobi') }))),
      this.feedback = h('p', { class: 'quiz-feedback', 'aria-live': 'polite' }),
    ], answers, again);
    if (run.index === 0) this.show(sentence);                                  // said at the start, and shown briefly
  }

  /** Show a game sentence, in the family's words, under the question for a moment. */
  tell(key) { this.show(this.app.ui?.prompts?.[key] || ''); }

  show(text) {
    if (!this.feedback) return;
    const words = this.feedback;
    words.textContent = text || '';
    flash(words, 'pop');
    if (this.run?.type === 'count') {                     // over the picture: only for a moment, so nothing stays hidden
      clearTimeout(this.wordsTimer);
      this.wordsTimer = setTimeout(() => { words.textContent = ''; }, 2500);
    }
  }

  hearWordButton(word) {
    const b = h('button', { type: 'button', class: 'big-speaker small-speaker', 'aria-label': T('games.shobdoti_shuni') }, icon('speaker', { size: 40 }));
    b.addEventListener('click', () => this.audio.playWord(word));
    return b;
  }

  // ---- the words: as varied as possible ----------------------------------------------------
  /** The next word of a list from its shuffle bag: right and wrong start a new bag every game; the
   *  end-of-game sentences keep theirs, even across visits, so all ten come before any repeats. */
  draw(list) {
    if (!this.bags) {
      this.bags = { right: makeBag(), wrong: makeBag(), praise: makeBag() };
      try { this.bags.praise.restore(JSON.parse(localStorage.getItem(BAGS_KEY) || 'null')); } catch { /* a new order */ }
    }
    const item = this.bags[list].next(this.app.ui?.[list] || []);
    if (list === 'praise') {
      try { localStorage.setItem(BAGS_KEY, JSON.stringify(this.bags.praise.state())); } catch { /* not kept */ }
    }
    return item;
  }

  // ---- answers: the same in every game ----------------------------------------------------
  answer(id, button) {
    const run = this.run;
    if (!run || run.locked || button.classList.contains('correct')) return;   // a pink tile can be pressed again: a new phrase each time
    const target = run.question.target;
    const targetId = run.type === 'spelling' ? target.word.id : target.id;
    if (id === targetId) this.right(button, target);
    else this.wrong(button, target, targetId);
  }

  /** Right: green, one of the "right" words, then the next question. */
  async right(button, target) {
    const run = this.run;
    run.locked = true;
    button.classList.add('correct');
    flash(button, 'pop');
    const word = this.draw('right');
    this.show(word?.text);
    const played = await this.audio.playFeedback(word);
    if (!played) { this.audio.chime(); await new Promise((r) => setTimeout(r, 650)); }
    if (this.run === run) setTimeout(() => this.advance(), 250);
  }

  /** Wrong: pink (it stays, unless switched off), one of the "wrong" phrases, and after two tries the right tile glows (unless switched off). */
  wrong(button, target, targetId) {
    const run = this.run;
    run.misses++;
    button.classList.add('wrong');
    flash(button, 'wobble');
    if (this.app.settings.wrongStaysPink === false) {
      clearTimeout(button.pinkTimer);
      button.pinkTimer = setTimeout(() => button.classList.remove('wrong'), PINK_MS);
    }
    const phrase = this.draw('wrong');                          // never the same phrase twice in a row
    this.show(phrase?.text);
    this.audio.playFeedback(phrase).then((ok) => { if (!ok) this.audio.tone('soft'); });
    if (run.type !== 'spelling' && run.type !== 'count' && this.app.settings.hintPicture !== false) this.showHint(target);   // (picture games show it already) the hint can be switched off
    if (this.app.settings.hintGlow !== false && run.misses >= 2 && !run.hinted) {   // the glow can be switched off
      run.hinted = true;
      run.hints++;
      this.root.querySelector(`.answers [data-id="${targetId}"]`)?.classList.add('glow');
    }
  }

  advance() {
    if (!this.run) return;
    this.run.index++;
    this.ask();
  }

  // ---- end of round -----------------------------------------------------------

  finish() {
    const run = this.run;
    const ui = this.app.ui || {};
    const choice = this.draw('praise');                         // all ten come before any comes back
    const cheer = choice ? choice.text : (ui.prompts?.['well-done'] || T('games.sabash_khub_bhalo_hoyechhe'));
    this.app.addTally(run.type, { questions: run.targets.length, hints: run.hints });
    const sticker = { kind: 'image', src: brandSrc(this.app.branding) };   // every game ends on the app's own picture, the family's once set
    const again = h('button', { type: 'button', class: 'big-btn big-btn-slate' }, icon('again', { size: 26 }), h('span', {}, T('games.abar_kheli')));
    const back = h('button', { type: 'button', class: 'big-btn' }, icon('book', { size: 26 }), h('span', {}, T('games.shekhar_patay_phiri')));
    again.addEventListener('click', () => this.start(run));
    back.addEventListener('click', () => this.close());
    this.root.classList.add('fit');
    mount(this.root, h('div', { class: 'quiz quiz-play quiz-end', role: 'dialog', 'aria-modal': 'true', 'aria-labelledby': 'bravo' },
      this.topBar(h('span', { class: 'quiz-top-spacer' })),
      h('div', { class: 'quiz-stage' },
        h('section', { class: 'slate quiz-slate quiz-question' }, h('div', { class: 'slate-frame' }, h('div', { class: 'slate-board end-board' },
          h('div', { class: 'confetti', 'aria-hidden': 'true' }, Array.from({ length: 18 }, (_, i) => h('i', { class: `c${i % 6}` }))),
          h('p', { class: 'bravo', id: 'bravo' }, T('games.sabash')),
          h('div', { class: 'end-sticker' }, pictureNode(sticker, { alt: '' })),
          h('p', { class: 'quiz-cheer' }, cheer),
          h('p', { class: 'quiz-prompt' }, T('games.ti_proshnoi_shesh_arekobar', { count: toBanglaDigits(run.targets.length) }))))),
        h('div', { class: 'end-actions' }, again, back)),
      this.footBar()));
    again.focus();
    const said = choice
      ? this.audio.playPraise(choice).then((ok) => ok || this.audio.playPrompt('well-done'))
      : this.audio.playPrompt('well-done');
    said.then((played) => { if (!played) this.audio.chime(); });
  }
}
