// A small, hand-drawn 24×24 stroke icon set. Icons are built with
// createElementNS, so they need no image files and inherit currentColor.

const NS = 'http://www.w3.org/2000/svg';

function gearPath() {
  const pts = [];
  for (let i = 0; i < 8; i++) {
    const a0 = (2 * Math.PI * i) / 8;
    for (const [da, r] of [[-0.27, 7.6], [-0.15, 10.2], [0.15, 10.2], [0.27, 7.6]]) {
      const a = a0 + da;
      pts.push(`${(12 + r * Math.cos(a)).toFixed(2)} ${(12 + r * Math.sin(a)).toFixed(2)}`);
    }
  }
  return `M${pts.join(' L')} Z`;
}

// Each entry: list of [d, filled?]
const ICONS = {
  speaker: [['M4 9.5v5h3.5L13 19V5L7.5 9.5H4z', true], ['M16.3 8.7a4.6 4.6 0 0 1 0 6.6'], ['M18.9 6.1a8.3 8.3 0 0 1 0 11.8']],
  gear: [[gearPath()], ['M15.1 12a3.1 3.1 0 1 1-6.2 0 3.1 3.1 0 0 1 6.2 0z']],
  close: [['M6.5 6.5l11 11M17.5 6.5l-11 11']],
  chevronLeft: [['M15 5l-7 7 7 7']],
  chevronRight: [['M9 5l7 7-7 7']],
  star: [['M12 2.6l2.85 6 6.55.8-4.83 4.5 1.25 6.5L12 17.2l-5.82 3.2 1.25-6.5L2.6 9.4l6.55-.8z', true]],
  starOutline: [['M12 2.6l2.85 6 6.55.8-4.83 4.5 1.25 6.5L12 17.2l-5.82 3.2 1.25-6.5L2.6 9.4l6.55-.8z']],
  camera: [['M4 8.5h3.2l1.8-2.5h6l1.8 2.5H20V19H4z'], ['M15.4 13.3a3.4 3.4 0 1 1-6.8 0 3.4 3.4 0 0 1 6.8 0z']],
  image: [['M3.5 5h17v14h-17z'], ['M10.7 10a1.7 1.7 0 1 1-3.4 0 1.7 1.7 0 0 1 3.4 0z'], ['M5 17l4.5-4.5 3 3 2.5-2.5L20 17']],
  mic: [['M9 6a3 3 0 0 1 6 0v5a3 3 0 0 1-6 0z'], ['M5.5 11a6.5 6.5 0 0 0 13 0M12 17.5V21M8.5 21h7']],
  play: [['M8 5.5v13l10.5-6.5z', true]],
  stop: [['M7 7h10v10H7z', true]],
  record: [['M18 12a6 6 0 1 1-12 0 6 6 0 0 1 12 0z', true]],
  upload: [['M12 15.5V4.5M7.5 9l4.5-4.5L16.5 9M4.5 16v3.5h15V16']],
  download: [['M12 4.5v11M7.5 11l4.5 4.5 4.5-4.5M4.5 16v3.5h15V16']],
  reset: [['M4.5 12a7.5 7.5 0 1 0 2.2-5.3'], ['M4.5 4.5v5h5']],
  again: [['M19.5 12a7.5 7.5 0 1 1-2.2-5.3'], ['M19.5 4.5v5h-5']],
  lock: [['M5 10.5h14V20H5z'], ['M8 10.5V8a4 4 0 0 1 8 0v2.5']],
  check: [['M5 12.5l4.5 4.5L19 7.5']],
  eye: [['M2.5 12S6 5.5 12 5.5 21.5 12 21.5 12 18 18.5 12 18.5 2.5 12 2.5 12z'], ['M15 12a3 3 0 1 1-6 0 3 3 0 0 1 6 0z']],
  eyeOff: [['M3 3l18 18'], ['M10.6 5.6A9.8 9.8 0 0 1 12 5.5c6 0 9.5 6.5 9.5 6.5a17 17 0 0 1-2.6 3.4M6.6 6.7C3.9 8.4 2.5 12 2.5 12S6 18.5 12 18.5a9.4 9.4 0 0 0 4.3-1']],
  plus: [['M12 5v14M5 12h14']],
  trash: [['M4.5 7h15M9.5 7V4.5h5V7M6.5 7l1 13h9l1-13']],
  share: [['M12 15V3.5M8 7.5l4-4 4 4M6 11H4.5v9h15v-9H18']],
  book: [['M4 5.5c3-1 6-1 8 1 2-2 5-2 8-1v13c-3-1-6-1-8 1-2-2-5-2-8-1z'], ['M12 6.5v13']],
  globe: [['M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0z'], ['M3 12h18M12 3c2.5 2.6 3.7 5.6 3.7 9s-1.2 6.4-3.7 9c-2.5-2.6-3.7-5.6-3.7-9S9.5 5.6 12 3z']],
  info: [['M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0z'], ['M12 11v6M12 7.5v.5']],
  alert: [['M12 3.5l9.5 16.5h-19z'], ['M12 10v4.5M12 17v.5']],
  pencil: [['M4 20l1-4.5L16 4.5l3.5 3.5-11 11z'], ['M13.5 7l3.5 3.5']],
  arrowRight: [['M5 12h14M13 6l6 6-6 6']],
  heart: [['M12 20s-7.5-4.6-7.5-10A4.3 4.3 0 0 1 12 7.4 4.3 4.3 0 0 1 19.5 10c0 5.4-7.5 10-7.5 10z']],
  arrowLeft: [['M19 12H5M11 6l-6 6 6 6']],
  arrowUp: [['M12 19V5M6 11l6-6 6 6']],
  arrowDown: [['M12 5v14M6 13l6 6 6-6']],
  ear: [['M7.5 9.5a4.5 4.5 0 1 1 9 0c0 2.4-1.7 3.3-2.7 4.6-.9 1.2-.7 2.9-1.9 3.9-1.2 1-3.2.8-4.1-.6'], ['M10.3 9.9a2 2 0 0 1 3.7-1']],
  waves: [['M4 12h1M8 8.5v7M12 5v14M16 8.5v7M20 11v2']],
  swap: [['M4.5 8.5h14l-3.5-3.5'], ['M19.5 15.5h-14l3.5 3.5']],
  sparkle: [['M12 3.2l1.9 5.6 5.6 1.9-5.6 1.9L12 18.2l-1.9-5.6-5.6-1.9 5.6-1.9z', true], ['M18.5 15.5l.7 1.8 1.8.7-1.8.7-.7 1.8-.7-1.8-1.8-.7 1.8-.7z', true]],
  cards: [['M8.5 4.5h10a1.5 1.5 0 0 1 1.5 1.5v10a1.5 1.5 0 0 1-1.5 1.5h-10A1.5 1.5 0 0 1 7 16V6a1.5 1.5 0 0 1 1.5-1.5z'], ['M4 8v10.5A1.5 1.5 0 0 0 5.5 20H16']],
  // counting: four dots on a card, like a die
  count: [['M5.5 4h13A1.5 1.5 0 0 1 20 5.5v13a1.5 1.5 0 0 1-1.5 1.5h-13A1.5 1.5 0 0 1 4 18.5v-13A1.5 1.5 0 0 1 5.5 4z'],
    ['M10.8 9a1.8 1.8 0 1 1-3.6 0 1.8 1.8 0 0 1 3.6 0zM16.8 9a1.8 1.8 0 1 1-3.6 0 1.8 1.8 0 0 1 3.6 0zM10.8 15a1.8 1.8 0 1 1-3.6 0 1.8 1.8 0 0 1 3.6 0zM16.8 15a1.8 1.8 0 1 1-3.6 0 1.8 1.8 0 0 1 3.6 0z', true]],
  // a school slate: its hanging string, the wooden frame (a filled band around the board) and a chalk mark
  slate: [['M8.5 6.4 12 3 15.5 6.4'], ['M4 6.4h16a2 2 0 0 1 2 2v11a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2v-11a2 2 0 0 1 2-2zM5.4 9.2v9.4h13.2V9.2z', true], ['M7.6 14.6c1.1-1.6 2.2-1.6 3.3 0s2.2 1.6 3.3 0']],
  gamepad: [['M7.5 8.5h9a4 4 0 0 1 3.9 4.8l-.7 3.4a2 2 0 0 1-3.4 1L14.2 16H9.8l-2.1 1.7a2 2 0 0 1-3.4-1l-.7-3.4A4 4 0 0 1 7.5 8.5z'], ['M8 11.2v3.2M6.4 12.8h3.2'], ['M16.8 12.2v.2M15.2 14.2v.2']],
  archive: [['M3.5 5h17v4.5h-17z'], ['M5 9.5v9.5h14V9.5'], ['M10 13h4']],
  palette: [['M12 3.5a8.5 8.5 0 1 0 0 17c1.5 0 2-1.1 1.6-2.1-.5-1.3.4-2.4 1.8-2.4h2.1a3 3 0 0 0 3-3c0-5.3-3.8-9.5-8.5-9.5z'], ['M7.6 11.2v.1M9.8 7.6v.1M14.2 7.6v.1M16.6 11v.1']],
  home: [['M4 11l8-6.5 8 6.5'], ['M6 9.8v9.7h12V9.8']],
  hand: [['M8.5 11.5V5.8a1.5 1.5 0 0 1 3 0v4.7M11.5 10.5V4.5a1.5 1.5 0 0 1 3 0v6M14.5 10.5V6a1.5 1.5 0 0 1 3 0v7.5c0 3.9-2.6 6.5-6 6.5-2.6 0-4-1.2-5.3-3.2l-2.1-3.3a1.4 1.4 0 0 1 2.3-1.6l1.6 2.1']],
  pictureWord: [['M3.5 4.5h9v8h-9z'], ['M5 11l2.2-2.6 1.6 1.8 1.4-1.4 1.8 2.2'], ['M15 7.5h6M15 11h4.5M3.5 16.5h17M3.5 19.5h11']],
};

/**
 * Build an icon. Decorative by default (aria-hidden); pass `label` to make
 * it announce itself when it is the only content of a control.
 */
export function icon(name, { size = 24, label = null, className = '' } = {}) {
  const spec = ICONS[name];
  if (!spec) throw new Error(`Unknown icon: ${name}`);
  const svg = document.createElementNS(NS, 'svg');
  svg.setAttribute('viewBox', '0 0 24 24');
  svg.setAttribute('width', String(size));
  svg.setAttribute('height', String(size));
  svg.setAttribute('class', `icon icon-${name} ${className}`.trim());
  svg.setAttribute('fill', 'none');
  svg.setAttribute('stroke', 'currentColor');
  svg.setAttribute('stroke-width', '2');
  svg.setAttribute('stroke-linecap', 'round');
  svg.setAttribute('stroke-linejoin', 'round');
  if (label) {
    svg.setAttribute('role', 'img');
    svg.setAttribute('aria-label', label);
  } else {
    svg.setAttribute('aria-hidden', 'true');
    svg.setAttribute('focusable', 'false');
  }
  for (const [d, filled] of spec) {
    const path = document.createElementNS(NS, 'path');
    path.setAttribute('d', d);
    if (filled) {
      path.setAttribute('fill', 'currentColor');
      path.setAttribute('stroke', 'none');
    }
    svg.append(path);
  }
  return svg;
}

/** Draw the icons a page marks in its HTML: <span data-icon="play" data-size="30"></span>. */
export function fillIcons(root = document) {
  for (const el of root.querySelectorAll('[data-icon]')) {
    if (!el.querySelector('svg')) el.append(icon(el.dataset.icon, { size: Number(el.dataset.size) || 22 }));
  }
}
