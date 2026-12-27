// The about page: the family's own app name and picture, when they have set them, and the video.
import { Store } from './store.js';
import { T } from './text.js';
import { brandSrc } from './dom.js';
import { fillIcons } from './icons.js';
import { setupVideos } from './video.js';

fillIcons();
setupVideos();
try {
  const b = await (await new Store().open()).getBranding();
  document.getElementById('about-title').textContent = b.title;
  document.title = T('about.oyap_somporke', { title: b.title });
  if (b.imageBlob) document.getElementById('about-image').src = brandSrc(b);
} catch { /* the stock name and picture stay */ }
