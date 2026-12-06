const video = document.querySelector('#demo');
const play = document.querySelector('[data-play]');
const chapters = Array.from(document.querySelectorAll('[data-time]'));

play.hidden = false;
function updateChapter() {
  const active = chapters.findLast((chapter) => Number(chapter.dataset.time) <= video.currentTime);
  for (const chapter of chapters) {
    if (chapter === active) chapter.setAttribute('aria-current', 'true');
    else chapter.removeAttribute('aria-current');
  }
}

function showPosterControl() {
  play.hidden = !video.paused || (video.currentTime > 0 && !video.ended) || Boolean(video.error);
}

function start() {
  video.play().catch(showPosterControl);
}

play.addEventListener('click', () => {
  if (video.ended) video.currentTime = 0;
  start();
});
video.addEventListener('play', () => {
  if (document.activeElement === play) video.focus({ preventScroll: true });
  showPosterControl();
});
for (const event of ['pause', 'ended', 'seeked', 'error']) {
  video.addEventListener(event, showPosterControl);
}
for (const event of ['loadedmetadata', 'timeupdate', 'seeked']) {
  video.addEventListener(event, updateChapter);
}
for (const chapter of chapters) {
  chapter.addEventListener('click', (event) => {
    if (event.defaultPrevented || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey || video.error) return;
    try {
      video.currentTime = Number(chapter.dataset.time);
    } catch {
      return; // Keep the direct media-fragment link as a fallback.
    }
    event.preventDefault();
    updateChapter();
    start();
  });
}
updateChapter();
