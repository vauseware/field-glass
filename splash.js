// The start screen: one screen per war, chosen on a timeline of the years along its foot. Each war draws its own
// backdrop in the dress of its maps; a war with no battles yet shows an in-preparation card. See
// docs/adr/0005-start-screen-per-war-timeline.md. WARS stays importable in node: tools/check.mjs checks every battle's war.
import { renderDedication } from './credits/dedication.js';
import { normalizeBattle, unitAt, fmtTime } from './sim.js';
import { sheetFor, sheetPalette } from './themes/sheets.js';

// In date order. `war` is the index.json "war" string; ids match the wars in themes.js.
// `sample` is the battle a war with no battles yet draws its backdrop from.
export const WARS = [
  { id: 'revolution', name: 'American Revolution', years: '1775–1783', from: 1775, to: 1783, war: 'American Revolutionary War' },
  { id: 'war-of-1812', name: 'War of 1812', years: '1812–1815', from: 1812, to: 1815, war: 'War of 1812' },
  { id: 'civil-war', name: 'Civil War', years: '1861–1865', from: 1861, to: 1865, war: 'Civil War' },
  { id: 'ww1', name: 'The Great War', years: '1914–1918', from: 1914, to: 1918, war: 'World War I', sample: 'yorktown' },
  { id: 'ww2', name: 'Second World War', years: '1939–1945', from: 1939, to: 1945, war: 'World War II' },
];

const load = id => Promise.all([fetch(`battles/${id}/battle.json`).then(r => r.json()), fetch(`battles/${id}/terrain.json`).then(r => r.json())])
  .then(([raw, T]) => ({ b: normalizeBattle(raw), T }));
// Favor chapters with both sides engaged and enough movement to see at full-map scale.
// Keep the excerpt inside the chapter, even when the next one is days away.
export function previewSpan(b) {
  let best = null;
  for (const [i, ev] of b.events.entries()) {
    const start = ev.t, end = Math.min(b.events[i + 1]?.t ?? b.endT, start + 3600, b.endT);
    if (!ev.at || end <= start) continue;
    const engaged = new Set();
    let travel = 0;
    for (const u of b.units) {
      const p = unitAt(u, start), q = unitAt(u, end);
      if (!p || !q) continue;
      if (p.fire || p.state === 'charge') engaged.add(u.side);
      travel += Math.min(.15, Math.hypot(p.x - q.x, p.y - q.y) / b.extent);
    }
    const score = travel * (engaged.size > 1 ? 2 : 1);
    if (!best || score > best.score) best = { start, end, score };
  }
  return best ?? { start: b.startT, end: b.endT };
}

const DURATION = 18;

// Bake the terrain once. Only the selected war draws frames.
async function preparePlate(war, id, dpr) {
  const { b, T } = await load(id);
  const skin = sheetFor(war), { start, end } = previewSpan(b);
  skin.overprint(b);
  const sheet = skin.build(b, T, dpr);
  return (cv, seconds, seek) => {
    const g = cv.getContext('2d'), W = cv.clientWidth, H = cv.clientHeight;
    g.setTransform(dpr, 0, 0, dpr, 0, 0);
    const t = start + (end - start) * seconds / DURATION;
    for (const u of b.units) u.pose = unitAt(u, t);
    const safe = { l:0, t:0, r:W, b:H };
    const z = skin.fit(b, safe, W, H).zoom;
    const sx = x => W/2 + x*z, sy = y => H/2 - y*z, half = b.extent/2;
    skin.plot(g, { B:b, sheet, t, W, H, safe, sx, sy, z, clock:seconds, seek },
      { l:sx(-half), r:sx(half), t:sy(half), b:sy(-half) }, null, null, 0);
    return b.name + '  ·  ' + fmtTime(t);
  };
}

// ---------- the screen ----------

const Y0 = 1770, Y1 = 1950; // the timeline's span, ruled every ten years
const fmt = s => (s < 90 ? `${s} s` : `${Math.round(s / 60)} min`);
const FOOT = 'Choose a battle to begin the replay.';
// list: battles/index.json, in date order. war: the id to open on. open(id): play that battle. onWar(id): the war on
// show, each time it changes (app.js plays its march).
export function showSplash(list, war, open, onWar, { autoDedicate = true } = {}) {
  const el = document.querySelector('#splash'), cv = el.querySelector('#plan'), card = el.querySelector('.card'), axis = el.querySelector('.tl-axis');
  const battles = w => list.filter(e => e.war === w.war), plan = new URLSearchParams(location.search).get('plan');
  const pick = new Map(WARS.map(w => { const bs = battles(w); return [w, (bs.find(e => e.id === plan) ?? bs[Math.floor(Math.random() * bs.length)])?.id]; })); // ?plan=<id> for screenshots
  const drawn = new Map(); // One sheet per war at the current pixel ratio.
  const label = el.querySelector('.plate-name');
  const count = w => { const n = battles(w).length; return n ? `${n} battle${n > 1 ? 's' : ''}` : 'in preparation'; };
  const pc = y => ((y - Y0) / (Y1 - Y0)) * 100;
  axis.innerHTML = '<div class="tl-rule"></div>' + [1800, 1850, 1900].map(y => `<span class="tl-yr" style="left:${pc(y)}%">${y}</span>`).join('')
    + WARS.map(w => `<span class="tl-span" style="left:${pc(w.from)}%;width:${pc(w.to) - pc(w.from)}%"></span>`).join('')
    + WARS.map(w => `<button class="tl-war" data-war="${w.id}"><b>${w.name}</b><small>${w.years}, ${count(w)}</small></button>`).join('');

  const toggle = el.querySelector('#preview-toggle'), caption = el.querySelector('.preview small');
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  let paused = reduced.matches, paint, elapsed = 0, seek = 0, last = 0, frame;
  function draw() {
    const name = paint(cv, elapsed, seek);
    if (label.textContent !== name) label.textContent = name;
  }
  function animate(now) {
    if (el.hidden || paused || !paint) return;
    frame = requestAnimationFrame(animate);
    if (document.hidden || el.querySelector('#dedication').open) { last = 0; return; }
    if (!last) last = now;
    if (now - last < 1000 / 24) return;
    elapsed += Math.min(now - last, 200) / 1000;
    // A rewind must clear the shots still in flight on the cached sheet.
    if (elapsed >= DURATION) { elapsed -= DURATION; seek++; }
    last = now;
    draw();
  }
  function playback() {
    cancelAnimationFrame(frame);
    toggle.ariaLabel = paused ? 'Play preview' : 'Pause preview';
    last = 0;
    if (!paused && paint) frame = requestAnimationFrame(animate);
  }
  toggle.onclick = () => { paused = !paused; playback(); };
  reduced.onchange = () => { paused = reduced.matches; playback(); };

  async function backdrop() {
    const w = WARS.find(x => x.id === war);
    const W = cv.clientWidth, H = cv.clientHeight, r = Math.min(2, devicePixelRatio || 1);
    const key = `${war} ${W}x${H}@${r}`;
    if (!W || !H || cv.dataset.key === key || el.hidden) return;
    cancelAnimationFrame(frame);
    paint = null;
    toggle.hidden = caption.hidden = true;
    cv.dataset.key = key; cv.width = Math.round(W*r); cv.height = Math.round(H*r);
    label.textContent = '';
    if (drawn.get(w)?.dpr !== r) {
      drawn.set(w, { dpr:r, ready:preparePlate(war, pick.get(w) ?? w.sample, r) });
    }
    const plate = drawn.get(w);
    try {
      const ready = await plate.ready;
      if (cv.dataset.key !== key || el.hidden) return;
      paint = ready;
      draw();
      toggle.hidden = caption.hidden = false;
      playback();
    } catch (err) {
      console.warn('Map preview unavailable', err);
      if (drawn.get(w) === plate) drawn.delete(w);
    }
  }
  function render() {
    const w = WARS.find(x => x.id === war), bs = battles(w);
    el.className = `war-${war}`;
    const a = sheetPalette(war);
    for (const k of ['rail','paper','accent','ink']) document.body.style.setProperty('--plate-'+k, a[k]);
    for (const link of el.querySelectorAll('#about-link, .ded .about')) link.href = `about/?war=${war}`;
    el.querySelector('#credits-link').href = `credits/?war=${war}`;
    card.innerHTML = `<p class="tag">${w.name}</p><p class="years">${w.years} &nbsp; · &nbsp; ${count(w)}</p>` + (bs.length
      ? `<nav class="list" aria-label="Battles">${bs.map(b => `<button class="row" data-id="${b.id}"><span>${b.name}</span><i></i><span class="rt">${b.runtime ? fmt(b.runtime) : ''}</span></button>`).join('')}</nav><p class="foot">${FOOT}</p>`
      : `<div class="rule2"></div><div class="empty"><p class="lead">The first battles are in preparation.</p><p>They will be listed here, each with its running time, when they are ready.</p>
        <div class="go">${WARS.filter(o => battles(o).length).map(o => `<button data-war="${o.id}">See the battles of ${the(o)}</button>`).join('')}</div></div><p class="foot">${w.note ?? ''}</p>`);
    for (const b of axis.querySelectorAll('.tl-war')) b.setAttribute('aria-pressed', b.dataset.war === war);
    backdrop(); showMore(); onWar?.(war);
  }
  function showMore() {
    const l = card.querySelector('.list');
    if (!l) return;
    const more = l.scrollHeight > l.scrollTop + l.clientHeight + 2;
    l.classList.toggle('more', more);
    card.querySelector('.foot').textContent = more ? 'Scroll for more battles ↓' : FOOT;
  }
  card.addEventListener('scroll', showMore, true);
  el.onclick = e => {
    const b = e.target.closest('button');
    if (b?.dataset.war) {
      if (war !== b.dataset.war) { elapsed = 0; seek++; }
      war = b.dataset.war;
      history.replaceState(null, '', `#${war}`);
      render();
    }
    else if (b?.dataset.id) { cancelAnimationFrame(frame); paint = null; drawn.clear(); open(b.dataset.id); }
  };
  let rt; addEventListener('resize', () => { clearTimeout(rt); rt = setTimeout(() => { if (!el.hidden) { backdrop(); showMore(); } }, 150); });
  el.hidden = false;
  render();
  dedicate(el.querySelector('#dedication'), el.querySelector('#ded-open'), autoDedicate);
}

// Only the first visit closes the dedication automatically. Reopen it to read at your own pace.
// Under ,warp (screenshots) it never opens by itself.
function dedicate(dlg, opener, autoDedicate) {
  const KEY = 'fieldglass.dedication', IN = 1500, HOLD = 30000, OUT = 2500;
  const text = dlg.querySelector('.text');
  renderDedication(text);
  const fade = (from, to, ms) => Promise.all([undefined, '::backdrop'].map(pseudoElement => dlg.animate({ opacity: [from, to] }, { duration: ms, pseudoElement, fill: 'forwards' }).finished));
  let timer;
  dlg.addEventListener('close', () => { clearTimeout(timer); dlg.getAnimations({ subtree: true }).forEach(a => a.cancel()); });
  dlg.querySelector('.close').onclick = () => dlg.close();
  text.onclick = e => { if (e.target.closest('a')) dlg.close(); };
  function show() {
    const motion = !matchMedia('(prefers-reduced-motion: reduce)').matches;
    dlg.showModal();
    if (motion) fade(0, 1, IN).catch(() => {});
    return motion;
  }
  opener.onclick = show;
  if (!autoDedicate || /,warp\b/.test(location.hash)) return;
  let seen = false;
  try { seen = localStorage.getItem(KEY) === 'seen'; localStorage.setItem(KEY, 'seen'); } catch {}
  if (seen) return;
  const motion = show();
  timer = setTimeout(() => (motion ? fade(1, 0, OUT) : Promise.resolve()).then(() => dlg.close(), () => {}), (motion ? IN : 0) + HOLD);
}
