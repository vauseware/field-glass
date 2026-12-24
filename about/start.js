import { tooSmall } from './viewport.js';

function readAbout() {
  const about = new URL('about/', location.href);
  about.hash = new URLSearchParams({ search: location.search, hash: location.hash });
  location.replace(about);
}

if (tooSmall.matches) readAbout();
else {
  tooSmall.addEventListener('change', readAbout, { once:true });
  import('../app.js').catch(error => {
    document.querySelector('#loading p').textContent = 'Could not start Field Glass. Reload to try again.';
    console.error(error);
  });
}
