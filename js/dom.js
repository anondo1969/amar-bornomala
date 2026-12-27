// Small DOM helpers. All text goes through textContent or attributes, never
// through an HTML parser, so words typed by a parent or read from a backup
// file can never become markup. Also here: object URLs for the family's own
// pictures (blobUrl, sweepBlobUrls) and the app picture to show (brandSrc).

/**
 * Create an element.
 *   h('button', {class: 'key', onClick: fn, 'aria-label': 'ক'}, 'ক')
 * Props: class (string or array), dataset (object), style (CSS custom
 * properties or properties, applied through CSSOM), on<Event> handlers,
 * text, boolean attributes (true adds, false/null skips), other attributes.
 */
export function h(tag, props = {}, ...children) {
  const el = document.createElement(tag);
  applyProps(el, props);
  appendChildren(el, children);
  return el;
}

export function applyProps(el, props = {}) {
  for (const [key, value] of Object.entries(props || {})) {
    if (value === undefined || value === null || value === false) continue;
    if (key === 'class') {
      el.className = Array.isArray(value) ? value.filter(Boolean).join(' ') : String(value);
    } else if (key === 'dataset') {
      for (const [k, v] of Object.entries(value)) if (v !== undefined && v !== null) el.dataset[k] = String(v);
    } else if (key === 'style') {
      for (const [k, v] of Object.entries(value)) el.style.setProperty(k, String(v));
    } else if (key === 'text') {
      el.textContent = String(value);
    } else if (key.startsWith('on') && typeof value === 'function') {
      el.addEventListener(key.slice(2).toLowerCase(), value);
    } else if (value === true) {
      el.setAttribute(key, '');
    } else {
      el.setAttribute(key, String(value));
    }
  }
  return el;
}

export function appendChildren(el, children) {
  for (const child of children.flat(Infinity)) {
    if (child === undefined || child === null || child === false) continue;
    el.append(child instanceof Node ? child : String(child));
  }
  return el;
}

/** Replace all children of `el`. */
export function mount(el, ...children) {
  el.replaceChildren();
  return appendChildren(el, children);
}

export const $ = (selector, root = document) => root.querySelector(selector);
export const $$ = (selector, root = document) => [...root.querySelectorAll(selector)];

/** Restart a CSS animation class on an element. */
export function flash(el, className) {
  if (!el) return;
  el.classList.remove(className);
  void el.offsetWidth; // force reflow so the animation restarts
  el.classList.add(className);
}

export function isTypingTarget(target) {
  return !!target?.closest?.('input, textarea, select, [contenteditable="true"]');
}

// ---- Object URLs for personal pictures ----
// Object URLs for personal pictures. A URL keeps its Blob alive until it is
// revoked, so the app keeps one URL per Blob and revokes the ones that are
// no longer part of the current data after every refresh.

const urls = new Map();

/** A stable object URL for `blob` (null when there is no blob). */
export function blobUrl(blob) {
  if (!(blob instanceof Blob)) return null;
  let url = urls.get(blob);
  if (!url) {
    url = URL.createObjectURL(blob);
    urls.set(blob, url);
  }
  return url;
}

/** Revoke every URL whose Blob is not in `keep` (an iterable of Blobs). */
export function sweepBlobUrls(keep) {
  const alive = new Set(keep);
  for (const [blob, url] of urls) {
    if (!alive.has(blob)) {
      URL.revokeObjectURL(url);
      urls.delete(blob);
    }
  }
}

/** The family's app picture, or the stock one: for the top bars, the welcome and about pages and a game's end. */
export const brandSrc = (branding) => (branding?.imageBlob ? blobUrl(branding.imageBlob) : branding?.imagePath);

// ---- The two locks (Settings → স্লেট): a long press ----

const HOLD_MS = 2500;      // settings lock and menu lock: hold this long (css/child.css fills the ring in the same 2.5 s)

/** A button that acts at once, or, with its lock on, only after a long press (HOLD_MS). The settings
 *  buttons and the menu buttons, on the slate, in the menu and below the games, share it, so the two
 *  locks behave alike everywhere. `message` gives the hint's text. A link follows its address on a tap
 *  by itself; a button acts on a tap only with `actOnClick`. */
export function holdButton(btn, hint, { locked, message, act, actOnClick = false }) {
  let timer = 0, actedAt = -Infinity;
  const cancel = () => { clearTimeout(timer); timer = 0; btn.classList.remove('holding'); };
  const start = (pointer) => {
    if (!locked() || timer) return;
    btn.classList.add('holding');
    timer = setTimeout(() => {
      cancel();
      actedAt = performance.now();
      if (pointer) ignoreRelease();
      act();
    }, HOLD_MS);
  };
  btn.addEventListener('click', (e) => {
    if (performance.now() - actedAt < 800) { e.preventDefault(); return; }   // the long press has just acted
    if (!locked()) { if (actOnClick) act(); return; }
    e.preventDefault();
    hint.textContent = message();
    hint.classList.add('show');
    clearTimeout(hint.timer);
    hint.timer = setTimeout(() => hint.classList.remove('show'), 2400);
  });
  btn.addEventListener('pointerdown', (e) => { if (e.isPrimary && e.button === 0) start(true); });
  for (const ev of ['pointerup', 'pointerleave', 'pointercancel']) btn.addEventListener(ev, cancel);
  btn.addEventListener('keydown', (e) => { if ((e.key === 'Enter' || e.key === ' ') && !e.repeat) { if (locked()) e.preventDefault(); start(false); } });
  btn.addEventListener('keyup', cancel);
  btn.addEventListener('contextmenu', (e) => { if (locked()) e.preventDefault(); });
}

/** When a long press acts, the finger (or the mouse button) is still down, and what it acted on has
 *  changed: the menu has opened over it, or the game has closed under it. Letting go can still make a
 *  click on whatever is there now (the menu's own settings button sits where a game's menu button
 *  was). That one click is dropped: the first click after the hold, if it comes right after the
 *  release. The next touch, press or key is a new action and counts as usual. */
function ignoreRelease() {
  let timer = 0;
  const events = { click: drop, pointerdown: stop, keydown: stop, pointerup: released, pointercancel: released };
  function stop() {
    clearTimeout(timer);
    for (const [ev, fn] of Object.entries(events)) document.removeEventListener(ev, fn, true);
  }
  function drop(e) { e.preventDefault(); e.stopImmediatePropagation(); stop(); }
  function released() { clearTimeout(timer); timer = setTimeout(stop, 400); }   // the release's click comes at once, if at all
  for (const [ev, fn] of Object.entries(events)) document.addEventListener(ev, fn, true);
}
