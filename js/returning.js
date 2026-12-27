// The welcome page's first step, read while its <head> is read: a returning visitor goes straight on
// to the app before anything of this page is drawn. The app's own record of that (IndexedDB) answers
// too late to stop the page from showing, so the app also keeps a quick mark in localStorage
// (markReturning in js/store.js, the same key). Without the mark, welcome.js decides from the record,
// as before, and sets the mark for next time. "?welcome" shows the page anyway.
(() => {
  try {
    if (localStorage.getItem('amar-borno-mala-returning') !== '1' || new URLSearchParams(location.search).has('welcome')) return;
    const root = document.documentElement;
    root.classList.add('forwarding');                                // draw nothing meanwhile (css/welcome.css)
    setTimeout(() => root.classList.remove('forwarding'), 4000);    // a very slow network: show the page after all
    location.replace(`app.html${location.hash}`);
  } catch { /* no storage: welcome.js decides */ }
})();
