// Only a deployed page has a build stamp. The notes are in the shell too, so a
// returning visitor reads about the page they got even if another deploy lands.
export function watchUpdates(resume, { showHistory = true } = {}) {
  const stamp = document.querySelector('#build');
  if (!stamp || /,warp\b/.test(location.hash)) return;
  const loaded = JSON.parse(stamp.textContent);
  const panel = document.querySelector('#updates'), reload = panel.querySelector('#reload');
  let offered = null, dismissed = null;
  function show(version, since, pending) {
    const notes = version.changes.slice(since).reverse();
    if (!notes.length) {
      if (!pending) return; // Nothing to tell a returning visitor.
      notes.push('This update has no release notes.');
    }
    offered = pending ? version.build : null;
    reload.hidden = !pending;
    panel.querySelector('small').textContent = pending ? 'Update available' : 'Since your last visit';
    panel.querySelector('ul').replaceChildren(...notes.map(note => {
      const li = document.createElement('li');
      li.textContent = note;
      return li;
    }));
    panel.hidden = false;
  }
  panel.querySelector('#updates-close').onclick = () => {
    dismissed = offered;
    panel.hidden = true;
  };
  reload.onclick = () => {
    history.replaceState({ update: offered, resume: resume() }, '');
    location.reload();
  };
  const saved = history.state;
  if (saved?.update) history.replaceState(null, '');
  const key = 'fieldglass.version';
  try {
    // The dedication marks visits that predate build stamps.
    let previous;
    try { previous = JSON.parse(localStorage.getItem(key)); } catch {}
    const returning = previous ? previous.build !== loaded.build : localStorage.getItem('fieldglass.dedication') === 'seen';
    if (showHistory && returning && saved?.update !== loaded.build) show(loaded, previous?.count ?? 0, false);
    localStorage.setItem(key, JSON.stringify({ build: loaded.build, count: loaded.changes.length }));
  } catch {} // Storage can be blocked. Open tabs can still get updates.

  let checking = false;
  async function check() {
    if (document.hidden || checking) return;
    checking = true;
    try {
      const response = await fetch('version.json', { cache: 'no-store', signal: AbortSignal.timeout(15000) });
      if (!response.ok) return;
      const next = await response.json();
      if (typeof next?.build !== 'string' || !next.build || !Array.isArray(next.changes) ||
          !next.changes.every(note => typeof note === 'string')) return;
      if (next.build === loaded.build) {
        if (offered) panel.hidden = true;
        offered = dismissed = null;
      } else if (next.build !== dismissed && next.build !== offered) show(next, loaded.changes.length, true);
    } catch {} // Offline or an incomplete response. Try again on the next poll.
    finally { checking = false; }
  }
  addEventListener('focus', check);
  document.addEventListener('visibilitychange', check);
  setInterval(check, 3 * 60 * 1000);
  return saved?.resume;
}
