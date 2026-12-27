/* Portrait or landscape, and a repair for a frozen viewport.

   The orientation the CSS uses comes from the data-orientation attribute on <html>, set
   here from the visual viewport — the measure that always follows the screen. It is not
   a media query because of a bug in Chrome (and Firefox and Edge) on iOS; Safari is fine:
   when the device is turned, those browsers can keep laying the page out with the width
   and height it had when it was opened — innerWidth, the media queries and the vh units
   stay frozen, so the page keeps the orientation it started in (Chromium bugs 40916309
   and 348963675).

   While the layout's shape disagrees with the screen's real shape, this script also gives
   the full-screen surfaces (.screen, .overlay, the menu) the screen's real size in pixels
   (html.ori-fix with --ori-w and --ori-h), so every container query and every percentage
   inside them still computes from the true size. On browsers without the bug the two
   always agree, so the repair never engages and only the attribute is set. */
(() => {
  'use strict';
  const root = document.documentElement;
  const vv = window.visualViewport;
  const realW = () => (vv ? vv.width : window.innerWidth);
  const realH = () => (vv ? vv.height : window.innerHeight);

  let lastOri = '';
  let lastFrozen = null;
  let lastW = 0;
  let lastH = 0;

  const update = () => {
    const w = realW();
    const h = realH();
    const ori = w > h ? 'landscape' : 'portrait';
    if (ori !== lastOri) { lastOri = ori; root.dataset.orientation = ori; }
    // frozen: the layout viewport (innerWidth/innerHeight) has another shape than the screen
    const frozen = (window.innerWidth > window.innerHeight) !== (w > h);
    if (frozen !== lastFrozen) { lastFrozen = frozen; root.classList.toggle('ori-fix', frozen); }
    if (frozen && (w !== lastW || h !== lastH)) {
      lastW = w; lastH = h;
      root.style.setProperty('--ori-w', `${w}px`);
      root.style.setProperty('--ori-h', `${h}px`);
    }
  };

  update();
  for (const wait of [150, 600, 1500]) setTimeout(update, wait);   // a freeze can appear late
  addEventListener('resize', update);
  addEventListener('orientationchange', update);                   // older WebKit's signal
  if (vv) vv.addEventListener('resize', update);
  if (screen.orientation) screen.orientation.addEventListener('change', update);
  addEventListener('pageshow', update);
  setInterval(update, 1000);   // the events are unreliable exactly where the bug lives
})();
