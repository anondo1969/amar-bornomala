// Number helpers. amountLayout() is pure (tested in Node); amountSVG() turns
// a layout into chalk-style SVG for the slate.

const BN_DIGITS = '০১২৩৪৫৬৭৮৯';

export function toBanglaDigits(value) {
  return String(value).replace(/\d/g, (d) => BN_DIGITS[Number(d)]);
}

export const VIEW_W = 360;
export const VIEW_H = 150;

/**
 * Up to 30: ten-frames (two rows of five, one frame per ten).
 * From 31: rods of ten plus loose unit squares.
 */
export function amountLayout(n) {
  const count = Math.max(0, Math.min(100, Math.floor(Number(n) || 0)));
  if (count <= 30) {
    const frames = Math.max(1, Math.ceil(count / 10));
    const fw = 100, fh = 56, gap = 14;
    const total = frames * fw + (frames - 1) * gap;
    const startX = (VIEW_W - total) / 2;
    const y = (VIEW_H - fh) / 2;
    const out = [];
    for (let f = 0; f < frames; f++) {
      const x = startX + f * (fw + gap);
      const filled = Math.max(0, Math.min(10, count - f * 10));
      const dots = [];
      for (let i = 0; i < filled; i++) {
        const col = i % 5, row = Math.floor(i / 5);
        dots.push({ cx: x + (col + 0.5) * (fw / 5), cy: y + (row + 0.5) * (fh / 2) });
      }
      out.push({ x, y, w: fw, h: fh, dots });
    }
    return { kind: 'frames', count, frames: out };
  }
  const tens = Math.floor(count / 10), ones = count % 10;
  const rodW = 11, rodH = 110, gap = 7, unit = 12, unitGap = 5;
  const rodsWidth = tens * (rodW + gap) - gap;
  const unitCols = ones > 5 ? 2 : 1;
  const unitsWidth = ones ? unitCols * unit + (unitCols - 1) * unitGap : 0;
  const total = rodsWidth + (ones ? 22 + unitsWidth : 0);
  const x0 = (VIEW_W - total) / 2, y0 = (VIEW_H - rodH) / 2;
  const rods = [];
  for (let r = 0; r < tens; r++) rods.push({ x: x0 + r * (rodW + gap), y: y0, w: rodW, h: rodH });
  const units = [];
  const ux = x0 + rodsWidth + 22;
  for (let i = 0; i < ones; i++) {
    const col = unitCols === 2 ? i % 2 : 0;
    const row = unitCols === 2 ? Math.floor(i / 2) : i;
    units.push({ x: ux + col * (unit + unitGap), y: y0 + rodH - (row + 1) * (unit + unitGap) + unitGap, w: unit, h: unit });
  }
  return { kind: 'rods', count, rods, units };
}

const NS = 'http://www.w3.org/2000/svg';
function el(name, attrs) {
  const node = document.createElementNS(NS, name);
  for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, String(v));
  return node;
}

/** The part of the drawing area actually used, plus a small margin, so the drawing fills its box. */
export function amountBounds(layout, margin = 8) {
  const boxes = layout.kind === 'frames' ? layout.frames : [...layout.rods, ...layout.units];
  if (!boxes.length) return { x: 0, y: 0, w: VIEW_W, h: VIEW_H };
  const x0 = Math.min(...boxes.map((b) => b.x)), y0 = Math.min(...boxes.map((b) => b.y));
  const x1 = Math.max(...boxes.map((b) => b.x + b.w)), y1 = Math.max(...boxes.map((b) => b.y + b.h));
  return { x: x0 - margin, y: y0 - margin, w: x1 - x0 + 2 * margin, h: y1 - y0 + 2 * margin };
}

export function amountSVG(n, { label = null } = {}) {
  const layout = amountLayout(n);
  const b = amountBounds(layout);
  const svg = el('svg', { viewBox: `${b.x} ${b.y} ${b.w} ${b.h}`, class: 'amount-svg' });
  if (label) { svg.setAttribute('role', 'img'); svg.setAttribute('aria-label', label); }
  else svg.setAttribute('aria-hidden', 'true');
  const g = el('g', { class: 'chalk-lines' });
  if (layout.kind === 'frames') {
    for (const f of layout.frames) {
      g.append(el('rect', { x: f.x, y: f.y, width: f.w, height: f.h, rx: 4, class: 'chalk-stroke' }));
      for (let c = 1; c < 5; c++) {
        const x = f.x + (c * f.w) / 5;
        g.append(el('line', { x1: x, y1: f.y, x2: x, y2: f.y + f.h, class: 'chalk-thin' }));
      }
      g.append(el('line', { x1: f.x, y1: f.y + f.h / 2, x2: f.x + f.w, y2: f.y + f.h / 2, class: 'chalk-thin' }));
      for (const d of f.dots) g.append(el('circle', { cx: d.cx, cy: d.cy, r: 7, class: 'chalk-fill' }));
    }
  } else {
    for (const r of layout.rods) {
      g.append(el('rect', { x: r.x, y: r.y, width: r.w, height: r.h, rx: 2, class: 'chalk-stroke chalk-tint' }));
      for (let i = 1; i < 10; i++) {
        const y = r.y + (i * r.h) / 10;
        g.append(el('line', { x1: r.x, y1: y, x2: r.x + r.w, y2: y, class: 'chalk-thin' }));
      }
    }
    for (const u of layout.units) g.append(el('rect', { x: u.x, y: u.y, width: u.w, height: u.h, rx: 2, class: 'chalk-stroke chalk-tint' }));
  }
  svg.append(g);
  return svg;
}


