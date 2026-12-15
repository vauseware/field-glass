// The start screen: one screen per war, chosen on a timeline of the years along its foot. Each war draws its own
// backdrop in the dress of its maps; a war with no battles yet shows an in-preparation card. See
// docs/adr/0005-start-screen-per-war-timeline.md. WARS stays importable in node: tools/check.mjs checks every battle's war.
import { normalizeBattle, unitAt, fmtTime } from './sim.js';
import { sheetFor, sheetPalette } from './themes/sheets.js';

// In date order. `war` is the index.json "war" string; ids match the skins in themes.js where a war has one.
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
// The chapter with the most units in action on the weaker side: a moment when one side has broken reads as a one-sided plan.
// Guns and ships do not count toward the choice of chapter.
const GUNS = new Set(['artillery', 'ship']);
const busiest = b => {
  const busy = ev => Math.min(...Object.keys(b.sides).map(sd => b.units.filter(u => { const p = unitAt(u, ev.t); return u.side === sd && p && !GUNS.has(u.type) && ['firing', 'charge', 'skirmish'].includes(p.state); }).length));
  return b.events.reduce((best, e) => (e.at && busy(e) > busy(best) ? e : best), b.events.find(e => e.at) ?? b.events[0]);
};

// The opening plate is a real chapter on the same sheet as the replay.
// Paint it once, including timed features and the visible sides at that moment.
async function drawPlate(g, width, height, war, id, dpr) {
  const { b, T } = await load(id);
  const skin = sheetFor(war), t = busiest(b).t;
  skin.overprint(b);
  for (const u of b.units) u.pose = unitAt(u, t);
  const sheet = skin.build(b, T, dpr);
  const safe = { l:0, t:0, r:width, b:height };
  const z = skin.fit(b, safe, width, height).zoom;
  const sx = x => width/2 + x*z, sy = y => height/2 - y*z, half = b.extent/2;
  skin.plot(g, { B:b, sheet, t, W:width, H:height, safe, sx, sy, z },
    { l:sx(-half), r:sx(half), t:sy(half), b:sy(-half) }, null, null, 0);
  return b.name + '   ·   ' + fmtTime(t);
}

// ---------- the screen ----------

const Y0 = 1770, Y1 = 1950; // the timeline's span, ruled every ten years
const fmt = s => (s < 90 ? `${s} s` : `${Math.round(s / 60)} min`);
const FOOT = 'Choose a battle to begin the replay.';
// The dedication, one paragraph a line. A [text, href] pair is a link. No-break spaces keep each name and rank on one line.
const DEDICATION = [
  ['Dedicated to my father, James E. Vause Jr., Chief Warrant Officer 4, U.S. Army (Retired). 173rd Airborne Brigade, 82nd Airborne Division, 2nd Armored Cavalry Regiment, 10th Mountain Division.'],
  ['And to my grandfather, James E. Vause Sr., Master Sergeant, U.S. Army (1919–2000). Captured at ', ['Sidi Bou Zid', '#sidi-bou-zid@1943-02-14T15:00'],
    ', February 14, 1943, while serving with the 17th Field Artillery, and held as a prisoner of war until 1945. Later served with the 11th, 13th and 82nd Airborne Divisions, and in Korea.'],
];

// list: battles/index.json, in date order. war: the id to open on. open(id): play that battle. onWar(id): the war on
// show, each time it changes (app.js plays its march).
export function showSplash(list, war, open, onWar) {
  const el = document.querySelector('#splash'), cv = el.querySelector('#plan'), card = el.querySelector('.card'), axis = el.querySelector('.tl-axis');
  const battles = w => list.filter(e => e.war === w.war), plan = new URLSearchParams(location.search).get('plan');
  const pick = new Map(WARS.map(w => { const bs = battles(w); return [w, (bs.find(e => e.id === plan) ?? bs[Math.floor(Math.random() * bs.length)])?.id]; })); // ?plan=<id> for screenshots
  const drawn = new Map(); // one plate per war, replaced when the window changes size
  const label = el.querySelector('.plate-name');
  const count = w => { const n = battles(w).length; return n ? `${n} battle${n > 1 ? 's' : ''}` : 'in preparation'; };
  const pc = y => ((y - Y0) / (Y1 - Y0)) * 100;
  axis.innerHTML = '<div class="tl-rule"></div>' + [1800, 1850, 1900].map(y => `<span class="tl-yr" style="left:${pc(y)}%">${y}</span>`).join('')
    + WARS.map(w => `<span class="tl-span" style="left:${pc(w.from)}%;width:${pc(w.to) - pc(w.from)}%"></span>`).join('')
    + WARS.map(w => `<button class="tl-war" data-war="${w.id}"><b>${w.name}</b><small>${w.years}, ${count(w)}</small></button>`).join('');

  async function backdrop() {
    const w = WARS.find(x => x.id === war);
    const W = cv.clientWidth, H = cv.clientHeight, r = Math.min(2, devicePixelRatio || 1);
    const key = `${war} ${W}x${H}@${r}`;
    if (!W || !H || cv.dataset.key === key) return;
    cv.dataset.key = key; cv.width = Math.round(W*r); cv.height = Math.round(H*r);
    label.textContent = '';
    if (drawn.get(w)?.key !== key) {
      const canvas = document.createElement('canvas');
      canvas.width = cv.width; canvas.height = cv.height;
      const g = canvas.getContext('2d'); g.scale(r,r);
      drawn.set(w, { key, canvas, name:drawPlate(g, W, H, war, pick.get(w) ?? w.sample, r) });
    }
    const plate = drawn.get(w);
    try {
      const name = await plate.name;
      if (cv.dataset.key !== key || el.hidden) return;
      cv.getContext('2d').drawImage(plate.canvas, 0, 0);
      label.textContent = name;
    } catch (err) {
      console.warn('Map preview unavailable', err);
      drawn.delete(w);
    }
  }
  function render() {
    const w = WARS.find(x => x.id === war), bs = battles(w);
    el.className = `war-${war}`;
    const a = sheetPalette(war);
    for (const k of ['rail','paper','accent','ink']) document.body.style.setProperty('--plate-'+k, a[k]);
    card.innerHTML = `<div class="label"><img src="favicon.svg" alt=""><h1>Field Glass</h1></div><p class="tag">${w.name}</p><p class="years">${w.years} &nbsp; · &nbsp; ${count(w)}</p>` + (bs.length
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
    card.querySelector('.foot').textContent = more ? 'Scroll for more battles ↓' : FOOT;
  }
  card.addEventListener('scroll', showMore, true);
  el.onclick = e => {
    const b = e.target.closest('button');
    if (b?.dataset.war) { war = b.dataset.war; history.replaceState(null, '', `#${war}`); render(); }
    else if (b?.dataset.id) { drawn.clear(); open(b.dataset.id); }
  };
  let rt; addEventListener('resize', () => { clearTimeout(rt); rt = setTimeout(() => { if (!el.hidden) { backdrop(); showMore(); } }, 150); });
  el.hidden = false;
  render();
  dedicate(el.querySelector('#dedication'), el.querySelector('#ded-open'));
}

// A first visit opens the dedication by itself: it fades in, holds 5 s, then fades out. The browser keeps that it was seen. The top-right button reopens it, to stay until closed.
// Under ,warp (screenshots) it never opens by itself.
function dedicate(dlg, opener) {
  const KEY = 'fieldglass.dedication', IN = 1500, HOLD = 5000, OUT = 2500;
  const text = dlg.querySelector('.text');
  text.replaceChildren(...DEDICATION.map(line => {
    const p = document.createElement('p');
    p.append(...line.map(part => { if (typeof part === 'string') return part; const a = document.createElement('a'); [a.textContent, a.href] = part; return a; }));
    return p;
  }));
  const fade = (from, to, ms) => Promise.all([undefined, '::backdrop'].map(pseudoElement => dlg.animate({ opacity: [from, to] }, { duration: ms, pseudoElement, fill: 'forwards' }).finished));
  let timer;
  dlg.addEventListener('close', () => { clearTimeout(timer); dlg.getAnimations({ subtree: true }).forEach(a => a.cancel()); });
  dlg.querySelector('.close').onclick = () => dlg.close();
  text.onclick = e => { if (e.target.closest('a')) dlg.close(); };
  opener.onclick = () => dlg.showModal();
  if (/,warp\b/.test(location.hash)) return;
  let seen = false;
  try { seen = localStorage.getItem(KEY) === 'seen'; localStorage.setItem(KEY, 'seen'); } catch {}
  if (seen) return;
  const motion = !matchMedia('(prefers-reduced-motion: reduce)').matches;
  dlg.showModal();
  if (motion) fade(0, 1, IN).catch(() => {});
  timer = setTimeout(() => (motion ? fade(1, 0, OUT) : Promise.resolve()).then(() => dlg.close(), () => {}), (motion ? IN : 0) + HOLD);
}
