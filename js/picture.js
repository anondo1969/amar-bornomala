// Rendering helpers shared by the learn screen, the tests and the parents'
// corner: word pictures and letter glyphs.

import { h, blobUrl } from './dom.js';
import { amountSVG } from './numbers.js';
import { SIGNS } from './bn.js';
import { PLACEHOLDER_PICTURE } from './content.js';

/**
 * A word's picture.
 *   photo   the parent's own photo, shown as a small polaroid
 *   image   a picture file (svg, png, jpg, jpeg, webp), shown whole on a light card;
 *           `placeholder` marks the picture shown until a word has its own: the built-in one,
 *           or the family's app picture (`blob`) once they have set one
 *   amount  a chalk drawing of a number (ten-frames or rods)
 */
export function pictureNode(picture, { alt = '', size = '' } = {}) {
  const cls = (kind) => ['pic', `pic-${kind}`, size && `pic-${size}`];
  switch (picture?.kind) {
    case 'photo':
      return h('span', { class: cls('photo') },
        h('img', { src: blobUrl(picture.blob), alt, decoding: 'async', draggable: 'false' }));
    case 'image': {
      const img = h('img', { src: picture.blob ? blobUrl(picture.blob) : picture.src, alt, decoding: 'async', draggable: 'false' });   // blob: the family's app picture
      // a missing or broken file shows the stock picture instead of a broken-image icon
      img.addEventListener('error', () => { if (!img.src.endsWith(PLACEHOLDER_PICTURE)) img.src = PLACEHOLDER_PICTURE; }, { once: true });
      return h('span', { class: [...cls('sticker'), picture.placeholder && 'pic-placeholder'] }, img);
    }
    case 'amount':
      return h('span', { class: cls('chalk') }, amountSVG(picture.n, { label: alt || null }));
    default:
      return h('span', { class: cls('none'), 'aria-hidden': 'true' });
  }
}

const SIGN_NAMES = { 'ং': 'anusvar', 'ঃ': 'bisorgo', 'ঁ': 'chandrabindu' };

/**
 * A letter as it appears on a chart. ং ঃ ঁ are marks that sit on another
 * letter; drawn as text on their own they get a dotted circle, so they are
 * drawn from SVG outlines instead (a CSS mask, so they take the text colour).
 */
export function glyphNode(letter, { className = '' } = {}) {
  if (SIGNS.has(letter)) {
    return h('span', { class: ['glyph', 'sign-glyph', `sign-${SIGN_NAMES[letter]}`, className], role: 'img', 'aria-label': letter });
  }
  return h('span', { class: ['glyph', className], lang: 'bn' }, letter);
}

