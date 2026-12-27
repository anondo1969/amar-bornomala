// Audio playback. Every sequence (letter, pause, word; spelling, word; a
// prompt then a question) runs under a token, and a new tap cancels whatever
// is playing, so rapid tapping never piles sounds on top of each other.
//
// Sources are either a URL of a bundled clip or a Blob recorded by a grown-up.
// Words without any clip can use an on-device Bangla voice (speech synthesis,
// local voices only, never a network voice), and words without a spelling
// clip are spelled from letter-name clips plus vowel-sign names.

import { partDef } from './spelling.js';
import { DEFAULT_BRANDING, NAME_CLIP, NAME_STOCK, SIGN_CLIPS, UI_CLIPS } from './settings-schema.js';
import { spellingPlan } from './bn.js';

const GAP_AFTER_LETTER = 250;
const GAP_IN_SPELLING = 350;
const GAP_JOINED = 90;          // ms around the connector -য়ে: "ক-য়ে ল-ফলা" sounds joined
const GAP_BETWEEN_WORDS = 700;   // ms at a space between words // a clear, calm pause between letters for small children
const GAP_BEFORE_WORD = 260;

export class AudioManager {
  constructor() {
    this.ctx = null;
    this.urlCache = new Map();
    this.blobCache = new WeakMap();
    this.sources = new Set();
    this.token = 0;
    this.clips = {};
    this.speechEnabled = true;
    this.voice = undefined; // undefined: not looked up yet; null: none on this device
  }

  /** Own recordings of prompts and sign names ({key: Blob}). */
  setClips(clips = {}) { this.clips = { ...clips }; }
  setUiText(ui) { this.ui = ui || null; }
  setSpeechFallback(on) { this.speechEnabled = !!on; }
  setOwnPartsInSpelling(on) { this.ownPartsInSpelling = on !== false; }
  setSpellConnectors(on) { this.spellConnectors = on !== false; }

  clipSource(key) {
    return this.clips[key] || UI_CLIPS[key]?.stock || SIGN_CLIPS[key]?.stock || null;
  }

  /**
   * Create or resume the audio context. Call it synchronously inside a tap
   * or click handler: iOS only allows starting audio from a user gesture.
   */
  unlock() {
    if (!this.ctx) {
      const Ctx = globalThis.AudioContext || globalThis.webkitAudioContext;
      if (!Ctx) return Promise.resolve();
      this.ctx = new Ctx();
      // Play through the iPhone's silent switch, like a media app.
      try { if (navigator.audioSession) navigator.audioSession.type = 'playback'; } catch { /* not supported */ }
    }
    return this.ctx.state === 'suspended' ? this.ctx.resume().catch(() => {}) : Promise.resolve();
  }

  cancel() {
    this.token++;
    for (const source of this.sources) { try { source.stop(); } catch { /* already stopped */ } }
    this.sources.clear();
    try { globalThis.speechSynthesis?.cancel(); } catch { /* no speech */ }
  }

  /** A new sequence: cancel what is playing, unlock, return the new token. */
  begin() {
    this.cancel();
    this.unlock();
    return this.token;
  }

  alive(token) { return token === this.token; }

  async decode(source) {
    await this.unlock();
    if (!this.ctx) throw new Error('Web Audio is not available');
    const cache = source instanceof Blob ? this.blobCache : this.urlCache;
    if (cache.has(source)) return cache.get(source);
    const bytes = source instanceof Blob
      ? source.arrayBuffer()
      : fetch(source).then((r) => { if (!r.ok) throw new Error(`Missing audio: ${source}`); return r.arrayBuffer(); });
    const promise = bytes.then((b) => this.ctx.decodeAudioData(b.slice(0)));
    cache.set(source, promise);
    // A failed load must not stay cached: the file may arrive later (offline cache, new recording).
    promise.catch(() => cache.delete(source));
    return promise;
  }

  /** Play one clip. Resolves true when it played to the end. */
  async playSource(source, token = this.token) {
    if (!source) return false;
    let buffer;
    try { buffer = await this.decode(source); } catch (err) { console.warn(err?.message || err); return false; }
    if (!this.alive(token)) return false;
    return new Promise((resolve) => {
      const node = this.ctx.createBufferSource();
      node.buffer = buffer;
      node.connect(this.ctx.destination);
      this.sources.add(node);
      node.onended = () => { this.sources.delete(node); resolve(this.alive(token)); };
      node.start();
    });
  }

  wait(ms, token = this.token) {
    return new Promise((resolve) => setTimeout(() => resolve(this.alive(token)), ms));
  }

  // ---- on-device voice ------------------------------------------------------

  async findVoice() {
    if (this.voice !== undefined) return this.voice;
    const synth = globalThis.speechSynthesis;
    if (!synth) return (this.voice = null);
    let voices = synth.getVoices();
    if (!voices.length) {
      await new Promise((resolve) => {
        const timer = setTimeout(resolve, 800);
        synth.addEventListener?.('voiceschanged', () => { clearTimeout(timer); resolve(); }, { once: true });
      });
      voices = synth.getVoices();
    }
    const bangla = voices.filter((v) => /^bn\b/i.test(v.lang) && v.localService);
    this.voice = bangla.find((v) => /BD/i.test(v.lang)) || bangla[0] || null;
    return this.voice;
  }

  /** Speak `text` with a local Bangla voice, if the setting allows and one exists. */
  async say(text, token = this.token) {
    if (!this.speechEnabled || !text) return false;
    const voice = await this.findVoice();
    if (!voice || !this.alive(token)) return false;
    return new Promise((resolve) => {
      const u = new SpeechSynthesisUtterance(text);
      u.voice = voice;
      u.lang = voice.lang;
      u.rate = 0.8;
      u.onend = () => resolve(this.alive(token));
      u.onerror = () => resolve(false);
      globalThis.speechSynthesis.speak(u);
    });
  }

  /** A clip if there is one, otherwise the on-device voice. */
  async playOrSay(source, text, token) {
    if (source && await this.playSource(source, token)) return true;
    if (!this.alive(token)) return false;
    return this.say(text, token);
  }

  // ---- sequences -------------------------------------------------------------

  /** Letter card: letter, short pause, word (the word lights up while it plays). */
  async playLetterCard(card, word, { onWordStart, onWordEnd } = {}) {
    const token = this.begin();
    await this.playSource(card.letterAudio, token);
    if (!await this.wait(GAP_AFTER_LETTER, token)) return;
    onWordStart?.();
    try { await this.playOrSay(word.audio, word.word, token); } finally { onWordEnd?.(); }
  }

  async playNumberCard(card) {
    const token = this.begin();
    await this.playOrSay(card.audio, card.word, token);
  }

  /** A rhyme's verse: its recording, or the device's voice reading the lines. The text lights up while it plays. */
  async playVerse(card, { onStart, onEnd } = {}) {
    const token = this.begin();
    onStart?.();
    try { await this.playOrSay(card.audio, card.lines.join(' '), token); } finally { onEnd?.(); }
  }

  async playLetter(card) {
    const token = this.begin();
    await this.playSource(card.letterAudio, token);
  }

  async playWord(word) {
    const token = this.begin();
    await this.playOrSay(word.audio, word.word, token);
  }

  /** Play any source on its own (the grown-ups' preview buttons). */
  async preview(source, text = '') {
    const token = this.begin();
    await this.playOrSay(source, text, token);
  }

  /**
   * Spell a word: its own or stock spelling clip, otherwise letter by letter
   * from the letter clips (the grown-up's own letter recordings included) and
   * the vowel-sign names. With the family's recordings switched off for spelling
   * (ownPartsInSpelling), only the app's own clips play, whatever was recorded.
   */
  async spell(word, model, token) {
    const useOwn = this.ownPartsInSpelling !== false;
    const plan = spellingPlan(word, model, this.clips, useOwn, this.spellConnectors !== false);
    if (plan.mode !== 'parts') return this.playSource(plan.clip, token);
    const parts = plan.parts;
    for (let i = 0; i < parts.length; i++) {
      const p = parts[i];
      if (p.kind === 'gap') { if (!await this.wait(GAP_BETWEEN_WORDS, token)) return false; continue; }
      const joined = p.joins || parts[i - 1]?.joins;
      if (i && parts[i - 1].kind !== 'gap' && !await this.wait(joined ? GAP_JOINED : GAP_IN_SPELLING, token)) return false;
      if (p.kind === 'letter') {
        const card = model.letterByChar.get(p.value);
        await this.playOrSay(useOwn ? card?.letterAudio : card?.stockLetterAudio, card?.name || p.value, token);
      } else {
        const def = partDef(p.key);
        await this.playOrSay((useOwn && this.clips[`sign-${p.key}`]) || def?.stock || null, def?.speak || def?.label || '', token);
      }
      if (!this.alive(token)) return false;
    }
    return true;
  }

  /** One spelling part by itself: the family's recording, else the stock clip. */
  async playPart(key) {
    const token = this.begin();
    const def = partDef(key);
    await this.playOrSay(this.clips[`sign-${key}`] || def?.stock || null, def?.speak || def?.label || '', token);
  }

  async playSpelling(word, model) {
    const token = this.begin();
    await this.spell(word, model, token);
  }

  /** The picture–word test's reward: spelling, then the whole word. */
  async playSpellingThenWord(word, model) {
    const token = this.begin();
    await this.spell(word, model, token);
    if (!await this.wait(GAP_BEFORE_WORD, token)) return;
    await this.playOrSay(word.audio, word.word, token);
  }

  /** Play one bundled clip on its own. */
  async playClip(source) {
    const token = this.begin();
    return this.playSource(source, token);
  }

  async playPrompt(key) {
    const token = this.begin();
    return this.sayPrompt(key, token);
  }

  /**
   * A game sentence: the family's recording; if its words were changed and not
   * recorded yet, the device's Bangla voice reads the new words (the stock
   * recording says the old ones); otherwise the stock recording.
   */
  async sayPrompt(key, token) {
    if (this.clips[key]) return this.playSource(this.clips[key], token);
    if (this.ui?.changed?.[key]) return this.say(this.ui.prompts[key], token);
    if (await this.playSource(UI_CLIPS[key]?.stock || null, token)) return true;
    return this.alive(token) ? this.say(this.ui?.prompts?.[key], token) : false;   // no stock recording yet: the device's voice
  }

  /** The app's name (tapping the logo): the family's recording; the stock clip for
   *  the stock name; otherwise the device voice reads the name as it is now. */
  async playName(title) {
    const token = this.begin();
    if (this.clips[NAME_CLIP]) return this.playSource(this.clips[NAME_CLIP], token);
    const name = title || DEFAULT_BRANDING.title;
    if (name === DEFAULT_BRANDING.title && await this.playSource(NAME_STOCK, token)) return true;
    return this.say(name, token);
  }

  /** A praise line at the end of a round, by the same rule. */
  /**
   * A right or wrong answer's word: the family's recording, else the stock clip. Never the
   * device voice: after every tap it would be slow and robotic. False when there is nothing.
   */
  async playFeedback(p) {
    if (!p) return false;
    const token = this.begin();
    if (this.clips[p.id]) return this.playSource(this.clips[p.id], token);
    if (p.changed) return false;
    return this.playSource(p.audio, token);
  }

  async playPraise(p) {
    const token = this.begin();
    if (this.clips[p.id]) return this.playSource(this.clips[p.id], token);
    if (p.changed) return this.say(p.text, token);
    return this.playSource(p.audio, token);
  }

  /** A listening question: optional prompt, then the letter or number. */
  async playQuestion(card, { prompt = null } = {}) {
    const token = this.begin();
    if (prompt) {
      await this.sayPrompt(prompt, token);
      if (!await this.wait(150, token)) return;
    }
    if (card.kind === 'letter') await this.playSource(card.letterAudio, token);
    else await this.playOrSay(card.audio, card.word, token);
  }

  /** Small synthesized sounds for taps; no files needed. */
  tone(kind = 'chime') {
    this.unlock().then(() => {
      if (!this.ctx) return;
      const now = this.ctx.currentTime;
      const osc = this.ctx.createOscillator();
      const gain = this.ctx.createGain();
      osc.type = 'sine';
      const freq = kind === 'pop' ? 620 : kind === 'soft' ? 330 : 520;
      osc.frequency.setValueAtTime(freq, now);
      if (kind === 'chime') osc.frequency.exponentialRampToValueAtTime(780, now + 0.16);
      if (kind === 'soft') osc.frequency.exponentialRampToValueAtTime(247, now + 0.2);   // a gentle "oops" for a wrong answer
      gain.gain.setValueAtTime(0.0001, now);
      gain.gain.exponentialRampToValueAtTime(0.07, now + 0.01);
      gain.gain.exponentialRampToValueAtTime(0.0001, now + 0.22);
      osc.connect(gain).connect(this.ctx.destination);
      osc.start(now);
      osc.stop(now + 0.24);
    }).catch(() => {});
  }

  chime() { this.tone('chime'); }
  pop() { this.tone('pop'); }
}
