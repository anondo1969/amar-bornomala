// A video on a page: a poster first, and YouTube's player only after the visitor presses play, so
// opening the page sends nothing to YouTube. The privacy-enhanced address (youtube-nocookie.com) sets no
// cookies until the video plays. In the HTML (index.html, about.html, settings.html):
//   <div class="video-box" data-video="the YouTube id">
//     <button type="button" class="video-facade" data-action="play-video"> …the poster… </button>
//   </div>
// The page's security policy must allow it: frame-src https://www.youtube-nocookie.com.
import { T } from './text.js';

export function setupVideos(root = document) {
  for (const box of root.querySelectorAll('.video-box[data-video]')) {
    const id = box.dataset.video;
    const play = box.querySelector('[data-action="play-video"]');
    if (!play || !/^[\w-]{11}$/.test(id)) continue;
    play.addEventListener('click', () => {
      if (!navigator.onLine) {
        const note = box.querySelector('.video-note');
        if (note) note.textContent = T('first-launch.video_offline');
        return;
      }
      const frame = document.createElement('iframe');
      frame.src = `https://www.youtube-nocookie.com/embed/${id}?autoplay=1&rel=0&playsinline=1`;
      frame.title = T('first-launch.video_title');
      frame.allow = 'autoplay; encrypted-media; picture-in-picture; fullscreen';
      frame.allowFullscreen = true;
      frame.referrerPolicy = 'strict-origin-when-cross-origin';   // YouTube will not play without the site's address (its Error 153)
      box.replaceChildren(frame);
    });
  }
}
