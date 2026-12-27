// A small ZIP writer and a defensive reader for backup files.
//
// Backups hold already-compressed media (WebP, WAV is small), so the writer
// stores entries without compression. The reader also accepts "deflate"
// entries, because a grown-up may unzip a backup and zip it again with their
// computer; it decompresses with the browser's DecompressionStream and stops
// at fixed size limits, so a "zip bomb" cannot fill memory. Encrypted
// entries, entries pointing outside the file and bad checksums are refused;
// entries with unusual names are skipped (a backup never references them).

import { AppError } from './messages.js';

const enc = new TextEncoder();
const dec = new TextDecoder('utf-8', { fatal: true });

const CRC_TABLE = (() => {
  const t = new Uint32Array(256);
  for (let n = 0; n < 256; n++) {
    let c = n;
    for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1;
    t[n] = c >>> 0;
  }
  return t;
})();

export function crc32(bytes) {
  let c = 0xffffffff;
  for (let i = 0; i < bytes.length; i++) c = CRC_TABLE[(c ^ bytes[i]) & 255] ^ (c >>> 8);
  return (c ^ 0xffffffff) >>> 0;
}

export const LIMITS = Object.freeze({
  maxEntries: 2000,
  maxEntryBytes: 30 * 1024 * 1024,
  maxTotalBytes: 400 * 1024 * 1024,
});

/** Names like "media/c25-u1-photo.webp": no absolute paths, no "..", plain characters. */
export function isSafeEntryName(name) {
  return typeof name === 'string' && name.length > 0 && name.length <= 200
    && /^[A-Za-z0-9._-]+(\/[A-Za-z0-9._-]+)*$/.test(name)
    && !name.split('/').some((part) => part === '.' || part === '..');
}

function dosDateTime(date = new Date()) {
  const y = Math.max(1980, date.getFullYear());
  return {
    date: ((y - 1980) << 9) | ((date.getMonth() + 1) << 5) | date.getDate(),
    time: (date.getHours() << 11) | (date.getMinutes() << 5) | Math.floor(date.getSeconds() / 2),
  };
}

async function bytesOf(value) {
  if (value instanceof Uint8Array) return value;
  if (value instanceof Blob) return new Uint8Array(await value.arrayBuffer());
  if (typeof value === 'string') return enc.encode(value);
  throw new TypeError('ZIP entries must be strings, Uint8Arrays or Blobs');
}

/** entries: [[name, string | Uint8Array | Blob], ...] → Blob (application/zip) */
export async function makeZip(entries) {
  const local = [];
  const central = [];
  let offset = 0;
  const now = dosDateTime();
  const seen = new Set();
  for (const [name, value] of entries) {
    if (!isSafeEntryName(name)) throw new Error(`unsafe ZIP entry name: ${name}`);
    if (seen.has(name)) throw new Error(`duplicate ZIP entry: ${name}`);
    seen.add(name);
    const nameBytes = enc.encode(name);
    const data = await bytesOf(value);
    const crc = crc32(data);
    const h = new Uint8Array(30);
    const hv = new DataView(h.buffer);
    hv.setUint32(0, 0x04034b50, true); hv.setUint16(4, 20, true); hv.setUint16(6, 0x800, true); hv.setUint16(8, 0, true);
    hv.setUint16(10, now.time, true); hv.setUint16(12, now.date, true); hv.setUint32(14, crc, true);
    hv.setUint32(18, data.length, true); hv.setUint32(22, data.length, true); hv.setUint16(26, nameBytes.length, true); hv.setUint16(28, 0, true);
    local.push(h, nameBytes, data);
    const c = new Uint8Array(46);
    const cv = new DataView(c.buffer);
    cv.setUint32(0, 0x02014b50, true); cv.setUint16(4, 20, true); cv.setUint16(6, 20, true); cv.setUint16(8, 0x800, true);
    cv.setUint16(10, 0, true); cv.setUint16(12, now.time, true); cv.setUint16(14, now.date, true); cv.setUint32(16, crc, true);
    cv.setUint32(20, data.length, true); cv.setUint32(24, data.length, true); cv.setUint16(28, nameBytes.length, true);
    cv.setUint32(42, offset, true);
    central.push(c, nameBytes);
    offset += h.length + nameBytes.length + data.length;
  }
  const cdSize = central.reduce((n, p) => n + p.length, 0);
  const end = new Uint8Array(22);
  const ev = new DataView(end.buffer);
  ev.setUint32(0, 0x06054b50, true); ev.setUint16(8, entries.length, true); ev.setUint16(10, entries.length, true);
  ev.setUint32(12, cdSize, true); ev.setUint32(16, offset, true);
  return new Blob([...local, ...central, end], { type: 'application/zip' });
}

async function inflateRaw(data, expected, limits) {
  if (typeof DecompressionStream === 'undefined') throw new AppError('backup-not-zip', 'this browser cannot unpack compressed ZIP entries');
  const reader = new Blob([data]).stream().pipeThrough(new DecompressionStream('deflate-raw')).getReader();
  const chunks = [];
  let total = 0;
  for (;;) {
    let step;
    try { step = await reader.read(); } catch { throw new AppError('backup-not-zip', 'damaged compressed entry'); }
    if (step.done) break;
    total += step.value.length;
    if (total > Math.min(expected, limits.maxEntryBytes)) {
      await reader.cancel().catch(() => {});
      throw new AppError('backup-big', 'entry grows past its declared size');
    }
    chunks.push(step.value);
  }
  const out = new Uint8Array(total);
  let o = 0;
  for (const c of chunks) { out.set(c, o); o += c.length; }
  return out;
}

/** Read a backup ZIP. Returns Map(name → Uint8Array). Throws AppError('backup-not-zip' | 'backup-big'). */
export async function readZip(blob, limits = LIMITS) {
  if (!(blob instanceof Blob)) throw new AppError('backup-not-zip');
  if (blob.size > limits.maxTotalBytes + 1024 * 1024) throw new AppError('backup-big');
  const bytes = new Uint8Array(await blob.arrayBuffer());
  const v = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
  const bad = (why) => new AppError('backup-not-zip', why);
  if (bytes.length < 22) throw bad('too small');
  let eocd = -1;
  for (let i = bytes.length - 22; i >= Math.max(0, bytes.length - 22 - 65535); i--) {
    if (v.getUint32(i, true) === 0x06054b50) { eocd = i; break; }
  }
  if (eocd < 0) throw bad('no end record');
  const count = v.getUint16(eocd + 10, true);
  const cdSize = v.getUint32(eocd + 12, true);
  const cdOffset = v.getUint32(eocd + 16, true);
  if (count > limits.maxEntries) throw new AppError('backup-big', 'too many entries');
  if (cdOffset + cdSize > eocd) throw bad('directory out of range');
  const out = new Map();
  let total = 0;
  let p = cdOffset;
  for (let i = 0; i < count; i++) {
    if (p + 46 > eocd || v.getUint32(p, true) !== 0x02014b50) throw bad('bad directory entry');
    const flags = v.getUint16(p + 8, true);
    const method = v.getUint16(p + 10, true);
    const crc = v.getUint32(p + 16, true);
    const packed = v.getUint32(p + 20, true);
    const size = v.getUint32(p + 24, true);
    const nameLen = v.getUint16(p + 28, true);
    const extraLen = v.getUint16(p + 30, true);
    const commentLen = v.getUint16(p + 32, true);
    const localOffset = v.getUint32(p + 42, true);
    if (p + 46 + nameLen > eocd) throw bad('name out of range');
    let name;
    try { name = dec.decode(bytes.subarray(p + 46, p + 46 + nameLen)); } catch { throw bad('name is not UTF-8'); }
    p += 46 + nameLen + extraLen + commentLen;
    if (name.endsWith('/')) continue; // folder entries carry nothing
    if (!isSafeEntryName(name) || out.has(name)) continue; // never referenced by a backup
    if (flags & 0x1) throw bad('encrypted entry');
    if (method !== 0 && method !== 8) throw bad(`unsupported compression ${method}`);
    if (method === 0 && packed !== size) throw bad('size mismatch');
    if (size > limits.maxEntryBytes) throw new AppError('backup-big', name);
    total += size;
    if (total > limits.maxTotalBytes) throw new AppError('backup-big', 'total size');
    if (localOffset + 30 > bytes.length || v.getUint32(localOffset, true) !== 0x04034b50) throw bad('bad local header');
    const start = localOffset + 30 + v.getUint16(localOffset + 26, true) + v.getUint16(localOffset + 28, true);
    if (start + packed > cdOffset) throw bad('data out of range');
    const raw = bytes.subarray(start, start + packed);
    const data = method === 0 ? raw.slice() : await inflateRaw(raw, size, limits);
    if (data.length !== size) throw bad(`size mismatch in ${name}`);
    if (crc32(data) !== crc) throw bad(`checksum mismatch in ${name}`);
    out.set(name, data);
  }
  return out;
}
