// A link off the site opens in a new tab, so the reader keeps their place in the replay or the credits.
// One listener on the document covers links in the markup, in battle sources set as HTML, and links made later.
export function openExternalInNewTab(root = document) {
  root.addEventListener('click', e => {
    const a = e.target.closest?.('a[href]');
    if (!a || a.target || a.origin === location.origin || !/^https?:$/.test(a.protocol)) return;
    a.target = '_blank';
    a.relList.add('noopener');
  });
}
