// Personal media, processed entirely on this device.
//
// Photos:     decoded, centre-cropped to a square, resized to 768 px and
//             re-encoded (WebP, or JPEG where WebP encoding is missing).
//             Re-encoding drops every piece of metadata, including the GPS
//             position a phone photo usually carries.
// Recordings: decoded, mixed to mono, trimmed at the quiet ends, evened out
//             and stored as 16 kHz mono WAV, which every browser can play,
//             so a backup made on one phone plays on any other.

import { AppError } from './messages.js';

const MAX_IMAGE_BYTES = 40 * 1024 * 1024;
const MAX_AUDIO_BYTES = 25 * 1024 * 1024;
const RATE = 16000;

// ---- photos ------------------------------------------------------------------

function canvasBlob(canvas, type, quality) {
  return new Promise((resolve) => canvas.toBlob((b) => resolve(b), type, quality));
}

async function decodeImage(file) {
  if (globalThis.createImageBitmap) {
    try { return await createImageBitmap(file, { imageOrientation: 'from-image' }); } catch { /* try <img> */ }
  }
  const url = URL.createObjectURL(file);
  try {
    const img = new Image();
    img.decoding = 'async';
    img.src = url;
    await img.decode();
    return img;
  } catch {
    throw new AppError('image-decode');
  } finally {
    URL.revokeObjectURL(url);
  }
}

export async function prepareImage(file, size = 768) {
  if (!(file instanceof Blob)) throw new AppError('image-type');
  if (file.type && !file.type.startsWith('image/')) throw new AppError('image-type');
  if (file.size > MAX_IMAGE_BYTES) throw new AppError('image-big');
  const source = await decodeImage(file);
  const w = source.width, h = source.height;
  if (!w || !h) throw new AppError('image-decode');
  const side = Math.min(w, h);
  const canvas = document.createElement('canvas');
  canvas.width = size;
  canvas.height = size;
  const ctx = canvas.getContext('2d', { alpha: false });
  ctx.fillStyle = '#f7f2e4';
  ctx.fillRect(0, 0, size, size);
  ctx.imageSmoothingQuality = 'high';
  ctx.drawImage(source, (w - side) / 2, (h - side) / 2, side, side, 0, 0, size, size);
  source.close?.();
  let blob = await canvasBlob(canvas, 'image/webp', 0.84);
  if (!blob || blob.type !== 'image/webp') blob = await canvasBlob(canvas, 'image/jpeg', 0.86);
  if (!blob) throw new AppError('image-decode');
  return blob;
}

/**
 * A picture that is shown whole (a rhyme's picture): never cropped, only made smaller when its
 * longer side is over `max` px, and re-encoded like the photos (no metadata, no GPS position).
 */
export async function preparePicture(file, max = 1600) {
  if (!(file instanceof Blob)) throw new AppError('image-type');
  if (file.type && !file.type.startsWith('image/')) throw new AppError('image-type');
  if (file.size > MAX_IMAGE_BYTES) throw new AppError('image-big');
  const source = await decodeImage(file);
  const w = source.width, h = source.height;
  if (!w || !h) throw new AppError('image-decode');
  const scale = Math.min(1, max / Math.max(w, h));
  const canvas = document.createElement('canvas');
  canvas.width = Math.max(1, Math.round(w * scale));
  canvas.height = Math.max(1, Math.round(h * scale));
  const ctx = canvas.getContext('2d', { alpha: false });
  ctx.fillStyle = '#f7f2e4';
  ctx.fillRect(0, 0, canvas.width, canvas.height);
  ctx.imageSmoothingQuality = 'high';
  ctx.drawImage(source, 0, 0, canvas.width, canvas.height);
  source.close?.();
  let blob = await canvasBlob(canvas, 'image/webp', 0.84);
  if (!blob || blob.type !== 'image/webp') blob = await canvasBlob(canvas, 'image/jpeg', 0.86);
  if (!blob) throw new AppError('image-decode');
  return blob;
}

/** A picture restored from a backup, re-encoded on this device: a rhyme card's picture (id r01-03, or
 *  u01-02 for the family's own rhymes) is kept whole like when it was chosen; every other photo is cut square as before. */
export const cleanRestoredImage = (blob, id) => (/^[ru]\d{2,3}-\d{2,3}$/.test(id || '') ? preparePicture(blob) : prepareImage(blob));

// ---- audio -------------------------------------------------------------------

async function decodeAudio(bytes) {
  const Offline = globalThis.OfflineAudioContext || globalThis.webkitOfflineAudioContext;
  if (Offline) {
    try {
      const ctx = new Offline(1, 1, 44100);
      return await ctx.decodeAudioData(bytes.slice(0));
    } catch { /* fall back to a live context */ }
  }
  const Ctx = globalThis.AudioContext || globalThis.webkitAudioContext;
  const ctx = new Ctx();
  try { return await ctx.decodeAudioData(bytes.slice(0)); } finally { ctx.close?.().catch(() => {}); }
}

function toMono(buffer) {
  const out = new Float32Array(buffer.length);
  for (let c = 0; c < buffer.numberOfChannels; c++) {
    const data = buffer.getChannelData(c);
    for (let i = 0; i < data.length; i++) out[i] += data[i] / buffer.numberOfChannels;
  }
  return out;
}

/**
 * Trim quiet ends using 20 ms windows: speech starts where the loudness first
 * reaches 12 % of the loudest window (and at least a small floor), so breath
 * and room noise before and after are cut. Then even out the level.
 */
export function trimAndNormalize(samples, rate) {
  const win = Math.max(1, Math.round(rate * 0.02));
  const n = Math.floor(samples.length / win);
  if (!n) throw new AppError('audio-short');
  const rms = new Float32Array(n);
  let loudest = 0;
  for (let w = 0; w < n; w++) {
    let sum = 0;
    for (let i = w * win; i < (w + 1) * win; i++) sum += samples[i] * samples[i];
    rms[w] = Math.sqrt(sum / win);
    loudest = Math.max(loudest, rms[w]);
  }
  if (loudest < 0.004) throw new AppError('audio-silent');
  const gate = Math.max(0.008, loudest * 0.12);
  let first = 0;
  while (first < n && rms[first] < gate) first++;
  let last = n - 1;
  while (last > first && rms[last] < gate) last--;
  const pad = Math.round(rate * 0.06);
  const start = Math.max(0, first * win - pad);
  const end = Math.min(samples.length, (last + 1) * win + pad);
  const cut = samples.slice(start, end);
  let peak = 0;
  for (const x of cut) peak = Math.max(peak, Math.abs(x));
  const gain = Math.min(8, 0.89 / Math.max(peak, 1e-4));
  for (let i = 0; i < cut.length; i++) cut[i] *= gain;
  return cut;
}

export function resample(samples, from, to = RATE) {
  if (from === to) return samples;
  const len = Math.max(1, Math.round((samples.length * to) / from));
  const out = new Float32Array(len);
  const ratio = from / to;
  // average over the source span when shrinking, a simple low-pass that avoids hiss
  const span = Math.max(1, Math.floor(ratio));
  for (let i = 0; i < len; i++) {
    const p = i * ratio;
    const a = Math.floor(p);
    let sum = 0, count = 0;
    for (let k = 0; k < span && a + k < samples.length; k++) { sum += samples[a + k]; count++; }
    out[i] = count ? sum / count : 0;
  }
  return out;
}

export function encodeWav(samples, rate = RATE) {
  const buffer = new ArrayBuffer(44 + samples.length * 2);
  const v = new DataView(buffer);
  const text = (o, s) => { for (let i = 0; i < s.length; i++) v.setUint8(o + i, s.charCodeAt(i)); };
  text(0, 'RIFF'); v.setUint32(4, 36 + samples.length * 2, true); text(8, 'WAVE');
  text(12, 'fmt '); v.setUint32(16, 16, true); v.setUint16(20, 1, true); v.setUint16(22, 1, true);
  v.setUint32(24, rate, true); v.setUint32(28, rate * 2, true); v.setUint16(32, 2, true); v.setUint16(34, 16, true);
  text(36, 'data'); v.setUint32(40, samples.length * 2, true);
  let o = 44;
  for (const x of samples) {
    const y = Math.max(-1, Math.min(1, x));
    v.setInt16(o, y < 0 ? y * 0x8000 : y * 0x7fff, true);
    o += 2;
  }
  return new Blob([buffer], { type: 'audio/wav' });
}

/** Any recording or audio file → trimmed, levelled 16 kHz mono WAV. */
export async function processAudio(blob, { maxSeconds = 8 } = {}) {
  if (!(blob instanceof Blob) || !blob.size) throw new AppError('audio-decode');
  if (blob.size > MAX_AUDIO_BYTES) throw new AppError('audio-long');
  let decoded;
  try { decoded = await decodeAudio(await blob.arrayBuffer()); } catch { throw new AppError('audio-decode'); }
  const cut = trimAndNormalize(toMono(decoded), decoded.sampleRate);
  const seconds = cut.length / decoded.sampleRate;
  if (seconds < 0.15) throw new AppError('audio-short');
  if (seconds > maxSeconds) throw new AppError('audio-long');
  return encodeWav(resample(cut, decoded.sampleRate, RATE), RATE);
}

// ---- recording ---------------------------------------------------------------

function pickMime() {
  if (!globalThis.MediaRecorder?.isTypeSupported) return '';
  // Apple's WebKit records AAC in MP4 natively and decodes it reliably; the others prefer Opus
  const apple = /Apple/.test(globalThis.navigator?.vendor || '');
  const order = apple ? ['audio/mp4', 'audio/webm;codecs=opus', 'audio/webm'] : ['audio/webm;codecs=opus', 'audio/ogg;codecs=opus', 'audio/mp4', 'audio/webm'];
  return order.find((t) => MediaRecorder.isTypeSupported(t)) || '';
}

// The microphone, asked for in steps: the first request is the clean one; if a browser cannot start
// with it (WebKit sometimes cannot), the plain ones follow. Permission and missing-device answers
// are final: asking differently would not help.
const MIC_REQUESTS = [
  { audio: { channelCount: 1, echoCancellation: true, noiseSuppression: true } },
  { audio: true },
  { audio: { echoCancellation: false } },
];
const FINAL_ERRORS = new Set(['NotAllowedError', 'SecurityError', 'NotFoundError', 'NotSupportedError']);

/**
 * Open the microphone. On WebKit (Safari, every iPhone and iPad browser, DuckDuckGo) the page's
 * audio session is "playback" (sounds play through the iPhone's silent switch, see audio.js), and
 * a playback session cannot record: switch it to "play-and-record" first. `restore()` switches it
 * back once the recording is over. Rejects with the browser's own error.
 */
export async function openMic() {
  const session = globalThis.navigator?.audioSession;
  const before = session?.type;
  const setType = (type) => { try { if (session && type && session.type !== type) session.type = type; } catch { /* not supported */ } };
  setType('play-and-record');
  const restore = () => setType(before);
  let last;
  for (const [i, constraints] of MIC_REQUESTS.entries()) {
    try {
      return { stream: await navigator.mediaDevices.getUserMedia(constraints), restore };
    } catch (err) {
      last = err;
      if (FINAL_ERRORS.has(err?.name)) break;
      if (i < MIC_REQUESTS.length - 1) await new Promise((r) => setTimeout(r, 150));   // let the audio session settle
    }
  }
  restore();
  throw last;
}

/** Whether the website itself forbids the microphone (a Permissions-Policy header). Only Chrome can tell; elsewhere: false. */
function siteBlocksMic() {
  const policy = document.permissionsPolicy || document.featurePolicy;
  try { return typeof policy?.allowsFeature === 'function' ? !policy.allowsFeature('microphone') : false; } catch { return false; }
}

/**
 * Start recording from the microphone. Returns {stop, cancel, result} where
 * `result` resolves with the processed WAV Blob. Recording stops by itself
 * after `maxMs`. `onLevel(0..1)` drives a level meter; `onTick(msLeft)` a timer.
 * With `stopOnSilence`, it also stops about 0.8 s after the speaker falls quiet.
 */
export async function startRecording({ maxMs = 4000, onLevel, onTick, stopOnSilence = false } = {}) {
  if (!globalThis.isSecureContext) throw new AppError('mic-insecure');
  if (!navigator.mediaDevices?.getUserMedia || !globalThis.MediaRecorder) throw new AppError('mic-none');
  if (siteBlocksMic()) throw new AppError('mic-site');               // the website forbids it: no device setting can help
  let stream, restore;
  try {
    ({ stream, restore } = await openMic());
  } catch (err) {
    if (err?.name === 'NotAllowedError' || err?.name === 'SecurityError') throw new AppError(siteBlocksMic() ? 'mic-site' : 'mic-denied');
    if (err?.name === 'NotSupportedError') throw new AppError(siteBlocksMic() ? 'mic-site' : 'mic-none');   // Chrome's answer to a Permissions-Policy block
    if (err?.name === 'NotFoundError' || err?.name === 'OverconstrainedError') throw new AppError('mic-none');
    if (err?.name === 'NotReadableError' || err?.name === 'AbortError') throw new AppError('mic-busy', err.name);
    throw new AppError('mic-failed', err?.name || String(err));
  }
  const mime = pickMime();
  let recorder;
  try {
    recorder = new MediaRecorder(stream, mime ? { mimeType: mime } : undefined);
  } catch {
    try { recorder = new MediaRecorder(stream); }                    // a format the browser only claimed to support
    catch (err) { stream.getTracks().forEach((t) => t.stop()); restore(); throw new AppError('mic-failed', err?.name || 'MediaRecorder'); }
  }
  const chunks = [];
  let meterCtx = null, raf = 0, tick = 0, timeout = 0, cancelled = false;
  const cleanup = () => {
    cancelAnimationFrame(raf);
    clearInterval(tick);
    clearTimeout(timeout);
    stream.getTracks().forEach((t) => t.stop());
    meterCtx?.close?.().catch(() => {});
    restore();                                                       // WebKit: back to "playback"
  };
  recorder.ondataavailable = (e) => { if (e.data?.size) chunks.push(e.data); };
  function stop() { if (recorder.state === 'recording') recorder.stop(); }
  const stopped = new Promise((resolve, reject) => {
    recorder.onstop = resolve;
    recorder.onerror = () => reject(new AppError('record-failed'));
  });

  if (onLevel || stopOnSilence) {
    let heard = 0, quietSince = 0;
    try {
      const Ctx = globalThis.AudioContext || globalThis.webkitAudioContext;
      meterCtx = new Ctx();
      if (meterCtx.state === 'suspended') meterCtx.resume?.().catch(() => {});   // iOS starts it suspended
      const analyser = meterCtx.createAnalyser();
      analyser.fftSize = 512;
      meterCtx.createMediaStreamSource(stream).connect(analyser);
      const data = new Uint8Array(analyser.fftSize);
      const loop = () => {
        analyser.getByteTimeDomainData(data);
        let peak = 0;
        for (const x of data) peak = Math.max(peak, Math.abs(x - 128));
        const level = Math.min(1, peak / 90);
        onLevel?.(level);
        if (stopOnSilence) {
          const now = performance.now();
          if (level > 0.14) { heard++; quietSince = 0; }
          else if (heard > 4 && level < 0.06) {
            quietSince = quietSince || now;
            if (now - quietSince > 800) { stop(); return; }
          }
        }
        raf = requestAnimationFrame(loop);
      };
      loop();
    } catch { /* the meter is optional */ }
  }

  try { recorder.start(100); }
  catch {
    try { recorder.start(); }                                      // a browser without time slices
    catch (err) { cleanup(); throw new AppError('mic-failed', err?.name || 'start'); }
  }
  const started = performance.now();
  if (onTick) tick = setInterval(() => onTick(Math.max(0, maxMs - (performance.now() - started))), 100);
  timeout = setTimeout(stop, maxMs);

  const result = (async () => {
    try {
      await stopped;
    } finally {
      cleanup();
    }
    if (cancelled) throw new AppError('cancelled');
    const raw = new Blob(chunks, { type: recorder.mimeType || mime || 'audio/webm' });
    return processAudio(raw, { maxSeconds: Math.max(8, maxMs / 1000 + 1) });      // a long recording (a verse) may be long
  })();

  return {
    stop,
    cancel() { cancelled = true; stop(); },
    result,
  };
}
