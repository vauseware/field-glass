import { tooSmall } from './viewport.js';

const $ = selector => document.querySelector(selector);
const notice = $('#phone');
// Only restore the query and fragment. The destination is always our atlas.
const replay = new URLSearchParams(location.hash.slice(1));
const atlas = new URL('../', location.href);
atlas.search = replay.get('search') || '';
atlas.hash = replay.get('hash') || '';

const sources = $('#sources');
const credits = sources.href;
function fitPage() {
  if (!tooSmall.matches && replay.has('search')) return location.replace(atlas);
  notice.hidden = !tooSmall.matches;
  if (tooSmall.matches) sources.removeAttribute('href');
  else sources.href = credits;
}
fitPage();
tooSmall.addEventListener('change', fitPage);

const noticeStatus = notice.querySelector('[role=status]'), copyField = notice.querySelector('input');
const shareLink = $('#share-link');
shareLink.hidden = typeof navigator.share !== 'function';
shareLink.onclick = async () => {
  noticeStatus.textContent = '';
  copyField.hidden = true;
  try {
    await navigator.share({ title: 'Field Glass', url: atlas.href });
  } catch (error) {
    if (error.name !== 'AbortError') noticeStatus.textContent = 'Sharing failed. Use Copy link instead.';
  }
};
$('#copy-link').onclick = async () => {
  try {
    await navigator.clipboard.writeText(atlas.href);
    copyField.hidden = true;
    noticeStatus.textContent = 'Link copied.';
  } catch {
    noticeStatus.textContent = 'Select and copy the link below.';
    copyField.value = atlas.href;
    copyField.hidden = false;
    copyField.focus();
    copyField.select();
  }
};
