// Every text the app shows lives in text/texts.json, one section per place in the app (see
// text/README.md). What a family words itself (game sentences, its app name, its cards) is the
// exception: that is data, kept in data/ and on the device.
//   In code:  T('games.saabash')   or, with a value,  T('settings-cards.x', { letter: 'ক' })
//   In HTML:  <span data-text="settings.page_back"></span>, and data-text-attr="aria-label:section.key"
//             for attributes (several: separated by ;)
// A {placeholder} is filled in by the app; **words** are shown bold.

/** Load a JSON file that sits next to the app (text/, data/): in the browser with fetch, and in
 *  Node (the unit tests) from the disk. `rel` is relative to this js/ folder. */
export async function loadJson(rel) {
  const url = new URL(rel, import.meta.url);
  if (typeof window === 'undefined' && url.protocol === 'file:') {
    const { readFile } = await import('node:fs/promises');
    return JSON.parse(await readFile(url, 'utf8'));
  }
  const res = await fetch(url);
  if (!res.ok) throw new Error(`${rel}: ${res.status}`);
  return res.json();
}

// loaded before any module that uses texts runs (a top-level await): the texts are ready at once
const TEXT = await loadJson('../text/texts.json').catch((err) => { console.warn('text/texts.json:', err); return {}; });

/** The text at "section.key", with its {placeholders} filled in. A missing text shows its key, so it is easy to spot. */
export function T(key, vars) {
  const dot = key.indexOf('.');
  const value = TEXT[key.slice(0, dot)]?.[key.slice(dot + 1)];
  if (typeof value !== 'string') {
    console.warn(`text missing: ${key}`);
    return key;
  }
  return vars ? value.replace(/\{(\w+)\}/g, (m, name) => (vars[name] ?? m)) : value;
}

/** Put a text into an element: **words** become bold (built with DOM nodes, never as HTML). */
export function setText(el, text) {
  el.textContent = '';
  for (const part of text.split(/(\*\*[^*]+\*\*)/)) {
    if (!part) continue;
    if (/^\*\*[^*]+\*\*$/.test(part)) {
      const b = document.createElement('strong');
      b.textContent = part.slice(2, -2);
      el.append(b);
    } else el.append(part);
  }
}

/** Fill a page's marked elements: data-text="section.key" and data-text-attr="attr:section.key; attr2:section.key2". */
export function fillPage(root = document) {
  for (const el of root.querySelectorAll('[data-text]')) setText(el, T(el.dataset.text));
  for (const el of root.querySelectorAll('[data-text-attr]')) {
    for (const pair of el.dataset.textAttr.split(';')) {
      const [attr, key] = pair.split(':').map((x) => x.trim());
      if (attr && key) el.setAttribute(attr, T(key));
    }
  }
}

if (typeof document !== 'undefined' && document.querySelectorAll) fillPage();
