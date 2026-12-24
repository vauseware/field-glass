// The story page's moving parts: the slider over nine versions of the app, the before-and-after wipe, the charts and tables,
// and the zoom view for every picture.
import { openExternalInNewTab } from '../links.js';

openExternalInNewTab();
const $ = (id) => document.getElementById(id);
const from = new URLSearchParams(location.search).get('war');
if (from) {
  $('back').hash = $('open').hash = encodeURIComponent(from);
  $('credits').search = new URLSearchParams({ war: from });
}

// One entry per version: tick, date, heading, text. plates/cowpens-<n>.webp is its picture, counted from 1.
const B = [
  [
    'Oct 12',
    'October 12',
    'The first evening',
    'A dark panel in each corner and a map in plain shaded relief. It isn’t much to look at, but the units, their names and the story are all here already.',
  ],
  [
    'Oct 13',
    'October 13',
    'A way to find your place',
    'Every chapter gets a mark on the timeline and a label slanting up over the map. There is a legend, and time-lapse for the quiet hours.',
  ],
  [
    'Oct 17',
    'October 17',
    'Parchment and ink',
    'The panels take on the look of the new start screen. The outcome and losses appear, and the drop-down of battles goes.',
  ],
  [
    'Oct 17',
    'October 17, that night',
    'An engraved plan',
    'The ground itself changes. Hachures, woods, a compass rose and a scale of yards make it a map from the 1780s.',
  ],
  [
    'Nov 10',
    'November 10',
    'The lower third',
    'The story moves to a caption along the foot. The slanting labels go, and the clock moves to the corner.',
  ],
  [
    'Dec 10',
    'December 10',
    'The view from the hill',
    'Immersive mode tilts the ground and stands the regiments up. It lasts eleven days.',
  ],
  [
    'Dec 13',
    'December 13',
    'The last of the old design',
    'Two months of polish: narration timed to the action, marches, a score and period sound. This is the version I replaced the next day.',
  ],
  [
    'Dec 14',
    'December 14',
    'The Astra 6.3 redesign',
    'One flat sheet, north up. The story moves off the battlefield and into a margin of its own.',
  ],
  [
    'Dec 24',
    'December 24',
    'The present',
    'Hachures, tree crowns, unit signs and gunfire on one engraved sheet, with the account beside it. The camera frames each chapter and then holds still.',
  ],
];
$('ticks').innerHTML = B.map((b) => `<span>${b[0]}</span>`).join('');

const show = (i) => {
  const b = B[i];
  $('pic').src = `plates/cowpens-${i + 1}.webp`;
  $('pic').alt = `Cowpens at 7:31 AM: ${b[2]}, ${b[1]}`;
  $('d').textContent = `${b[1]} · ${i + 1} of 9`;
  $('t').textContent = b[2];
  $('x').textContent = b[3];
  $('when').value = i;
  $('when').setAttribute('aria-valuetext', b[1] + ', ' + b[2]);
  $('prev').disabled = i == 0;
  $('next').disabled = i == 8;
  [...$('ticks').children].forEach((s, k) => (s.className = k == i ? 'on' : ''));
};
$('when').oninput = (e) => show(+e.target.value);
$('prev').onclick = () => show(Math.max(0, $('when').value - 1));
$('next').onclick = () => show(Math.min(8, +$('when').value + 1));
show(0);
addEventListener('load', () =>
  B.forEach((b, i) => {
    new Image().src = `plates/cowpens-${i + 1}.webp`;
  }),
);

// Commits on main per day (month-day), October 12 to December 24, 2026.
const C = {
  '10-12': 8,
  '10-13': 5,
  '10-17': 46,
  '10-18': 28,
  '10-22': 2,
  '10-23': 22,
  '10-24': 44,
  '10-25': 44,
  '10-26': 2,
  '11-07': 21,
  '11-08': 26,
  '11-09': 2,
  '11-10': 8,
  '11-13': 6,
  '11-14': 104,
  '11-15': 27,
  '11-16': 6,
  '11-26': 41,
  '11-27': 25,
  '11-28': 95,
  '11-29': 103,
  '11-30': 6,
  '12-01': 1,
  '12-02': 13,
  '12-04': 7,
  '12-05': 15,
  '12-06': 31,
  '12-07': 117,
  '12-08': 7,
  '12-09': 26,
  '12-10': 18,
  '12-11': 22,
  '12-12': 6,
  '12-13': 17,
  '12-14': 28,
  '12-15': 13,
  '12-17': 18,
  '12-18': 70,
  '12-19': 9,
  '12-20': 9,
  '12-21': 4,
  '12-23': 1,
  '12-24': 33,
};
let h = '';
for (let i = 0; i < 74; i++) {
  const d = new Date(2026, 9, 12 + i),
    k = String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0'),
    n = C[k] || 0;
  h += `<i class="${k == '12-14' ? 'r' : ''}" style="height:${(n / 117) * 100}%" title="${['October', 'November', 'December'][d.getMonth() - 9]} ${d.getDate()}: ${n} commits"></i>`;
}
$('days').innerHTML = h;
$('lab').innerHTML =
  `<span style="left:0">Oct 12</span><span style="left:${(20 / 74) * 100}%">Nov</span><span style="left:${(50 / 74) * 100}%">Dec</span><span class="r" style="right:${(10 / 74) * 100}%;top:27px">Redesign, Dec 14</span><span style="right:0">Dec 24</span>`;

// One labelled bar, w percent wide.
const bar = (l, v, w, r) =>
  `<div class="bar ${r ? 'r' : ''}"><b style="font:inherit;margin:0">${l}</b><span style="--w:${w}%">${v}</span></div>`;
$('sync').innerHTML =
  [
    ['“The regulars fired”', 22.5],
    ['“Fire, for God’s sake”', 18.7],
    ['“broke back toward the town”', 13.1],
  ]
    .map(
      ([q, s]) =>
        `<div><b>${q}</b>${bar('Before', s + ' s late', (s / 22.5) * 70)}${bar('After', '0.02 s', 0.1, 1)}</div>`,
    )
    .join('') +
  '<figcaption>How long after the narrator’s words the map showed the action, at the North Bridge in Lexington and Concord. Measured on the real page, before and after December 10.</figcaption>';
$('tok').innerHTML =
  `<div><b>Tokens by assistant</b>${bar('Claude', '6.35 billion', 70)}${bar('Codex', '540 million', (70 * 0.54) / 6.35)}${bar('Grok', '15 million', 0.2)}${bar('Gemini', 'used, but no count logged', 0)}</div><figcaption>A minimum. Thirteen Claude cloud sessions and all Cursor use could not be counted. Claude’s share is 5.59 billion on my own machines and 0.76 billion in the cloud.</figcaption>`;
$('astra').innerHTML =
  [
    ['Original redesign and ten prototypes', 49.2, 1],
    ['Aircraft, ships, landings, artillery, effects and unit cards', 94.3],
    ['Map readability, highlighting, terrain and themed cards', 45.1],
    ['Sidebar, controls, chapter framing and navigation', 27],
    ['Dedication, credits, loading and mobile', 18.6],
    ['Replay pacing and fixes after the redesign', 16.6],
    ['Remaining polish and mixed sessions', 14],
  ]
    .map(
      ([l, n, r]) =>
        `<div class="work ${r ? 'r' : ''}" style="--w:${(n / 94.3) * 100}%"><span>${l}</span><b>${n == 14 ? 'about 14' : n.toFixed(1)}M</b></div>`,
    )
    .join('') +
  '<figcaption>Astra 6.3 tokens by design work, December 14 to 24. These are Codex’s own estimates. Automated review agents used about 60 million more, for some 325 million in all. This is a separate count from the project total further down, so the two should not be added.</figcaption>';
$('speed').innerHTML = [
  ['Ordinary view', 0.56, 0.16],
  ['Full-screen view (3D before, flat after)', 5.41, 0.23],
]
  .map(
    ([t, a, b]) =>
      `<div><b>${t}</b>${bar('Before', a + ' ms', (a / 5.41) * 70)}${bar('After', b + ' ms', (b / 5.41) * 70, 1)}</div>`,
  )
  .join('');

// The wipe: battle, picture before, picture now, caption.
const W = [
  [
    'Sidi Bou Zid',
    'before-sidi-bou-zid',
    'after-sidi-bou-zid',
    'Sidi Bou Zid, February 14, 1943, about 07:45. Recon photographs on an operations table give way to the situation map. The hills at Lessouda and Ksaira stay on the sheet together.',
  ],
  [
    'Cowpens',
    'cowpens-7',
    'cowpens-9',
    'Cowpens, January 17, 1781, 7:31 AM. The engraved plan becomes the engraved folio, with signs in place of drawn ranks and dashed trails showing where each unit came from.',
  ],
  [
    'Chippawa',
    'before-chippawa',
    'after-chippawa',
    'Chippawa, July 5, 1814, 5:31 PM. The coastal chart becomes the navigator’s chart, and the Niagara River finally looks like water.',
  ],
  [
    'Gettysburg',
    'before-gettysburg',
    'after-gettysburg',
    'Gettysburg, July 2, 1863, just after 5 PM. The engineer’s survey becomes the relief atlas. The high ground at the Round Tops stands out in gold.',
  ],
  [
    'The Somme',
    'before-somme',
    'after-somme',
    'The Somme, July 1, 1916, about 07:40. The trench map becomes the trench sheet, and battalions that were heaped together can be told apart.',
  ],
];
$('tabs').innerHTML = W.map((w, i) => `<button class="btn" id="w${i}">${w[0]}</button>`).join('');
const cut = (v) => {
  $('cut').value = v;
  $('wipe').style.setProperty('--x', v + '%');
};
const war = (i) => {
  const w = W[i];
  $('before').src = `plates/${w[1]}.webp`;
  $('after').src = `plates/${w[2]}.webp`;
  $('before').alt = w[0] + ' before the redesign';
  $('after').alt = w[0] + ' today';
  $('cap').textContent = w[3];
  W.forEach((_, k) => $('w' + k).setAttribute('aria-pressed', k == i));
  cut(50);
};
W.forEach((_, i) => ($('w' + i).onclick = () => war(i)));
$('cut').oninput = (e) => cut(e.target.value);
war(0);

$('ten').innerHTML = [
  ['guilford', 'The engraved folio', 'The engineer’s wash', 0, 'Guilford Courthouse'],
  ['queenston-heights', 'The navigator’s chart', 'The illustrated dispatch', 0, 'Queenston Heights'],
  ['gettysburg', 'The relief atlas', 'The field sketch', 1, 'Gettysburg'],
  ['somme', 'The trench sheet', 'The engineer’s blue', 0, 'The Somme'],
  ['sidi-bou-zid', 'The situation map', 'The contact print', 0, 'Sidi Bou Zid'],
]
  .map(
    ([b, y, n, s, p]) =>
      `<div><figure class="yes"><img loading="lazy" width="960" height="600" src="plates/study-${b}-${s ? 'b' : 'a'}.webp" alt="${p}, chosen design"><figcaption>${y}, chosen</figcaption></figure><figure class="no"><img loading="lazy" width="960" height="600" src="plates/study-${b}-${s ? 'a' : 'b'}.webp" alt="${p}, design not chosen"><figcaption>${n}</figcaption></figure></div>`,
  )
  .join('');

// The decisions: date, title, reason, what became of it, ADR file, and 1 for the redesign.
const R = 'https://github.com/vauseware/field-glass/blob/main/docs/adr/';
$('adr').innerHTML = [
  [
    'Oct 12',
    'Replay the record, never simulate',
    'Accuracy comes first, and a battle must always end the way it did. It also makes a new battle a matter of research.',
    'Stands',
    '0001-replay-not-simulation',
  ],
  [
    'Oct 17',
    'Give each war its own look',
    'I wanted each battle to look like a map from its own time.',
    'Idea kept, skins replaced',
    '0002-per-war-skins',
  ],
  [
    'Oct 18',
    'Choose a war on a timeline',
    'One screen per war, set in its own type and paper, instead of one long list.',
    'Stands, redrawn',
    '0005-start-screen-per-war-timeline',
  ],
  [
    'Nov 8',
    'Leave phones out',
    'I was fitting each feature twice. A phone needs its own design, and that can wait until after Christmas.',
    'Stands',
    '0012-phones-out-of-scope',
  ],
  [
    'Nov 10',
    'Put the story in a lower third',
    'The top panels covered too much of the map.',
    'Replaced Dec 14',
    '0014-battle-chrome-lower-third',
  ],
  [
    'Dec 6',
    'Tilt the map into 3D',
    'Terrain explains a battle, so I wanted you to see it rise.',
    'Removed Dec 17',
    '0028-immersive-mode-in-3d',
  ],
  [
    'Dec 7',
    'Play a few telling sounds, not every shot',
    'The full mix was repetitive and often a din.',
    'Stands',
    '0029-sparse-representative-mix',
  ],
  [
    'Dec 10',
    'Script each battle like a film, and let the clock follow the voice',
    'Cues tie the narrator’s words to the action and the sound, so all three land together.',
    'Extended Dec 14',
    '0038-the-clock-follows-the-voice',
  ],
  [
    'Dec 13',
    'Marches on the start screen, a quiet score in battle',
    'Each war is introduced by its own music. In battle the score stays under the narrator.',
    'Stands',
    '0042-period-music',
  ],
  [
    'Dec 14',
    'Adopt five flat maps with the account beside them',
    'The reader can follow the story and check a place on the map without losing the clock. This is the Astra 6.3 redesign.',
    'In use now',
    '0047-selected-war-maps',
    1,
  ],
  [
    'Dec 14',
    'Let the replay set its own pace',
    'Speed menus go. The clock waits for the narrator and hurries through quiet ground.',
    'Stands',
    '0050-automatic-replay-pace',
  ],
  [
    'Dec 14',
    'Frame each chapter, then hold still',
    'Showing the whole field crowded the units. One frame per chapter is close and steady.',
    'Stands',
    '0051-follow-the-chapter',
  ],
  [
    'Dec 17',
    'Keep only the new maps',
    'Two designs meant checking every change twice, days before a code freeze.',
    'Stands',
    '0052-the-flat-sheets-are-the-only-design',
  ],
  [
    'Dec 18',
    'Bring back the aircraft',
    'They came too close to false evidence, so I left them off the first flat maps. They returned as illustration, clearly tied to the record.',
    'Stands',
    '0053-aircraft-on-the-sheets',
  ],
]
  .map(
    (r) =>
      `<tr class="${r[5] ? 'key' : ''}"><td>${r[0]}</td><td><a href="${R + r[4]}.md">${r[1]}</a></td><td>${r[2]}</td><td class="${/Repl|Remo/.test(r[3]) ? 'gone' : ''}">${r[3]}</td></tr>`,
  )
  .join('');

// The zoom view. `set` is the pictures Back and Next step through: [plate name, caption, what else to do on the way].
// The zoom and the place on the map are kept from one picture to the next, so the same spot can be compared.
const big = $('big'),
  stage = $('stage'),
  MAX = 6;
let set = [],
  at = 0,
  z = 1,
  x = 0,
  y = 0,
  hold = null;

const place = () => {
  // Keep the picture over the stage: it can never be dragged out of sight.
  x = Math.min(0, Math.max(stage.clientWidth * (1 - z), x));
  y = Math.min(0, Math.max(stage.clientHeight * (1 - z), y));
  big.style.transform = `translate(${x}px,${y}px) scale(${z})`;
  $('zfit').textContent = Math.round(z * 100) + '%';
  $('zout').disabled = z == 1;
  $('zin').disabled = z == MAX;
};
// Zoom to n, holding still the point (px, py) of the stage. The middle by default.
const zoomTo = (n, px = stage.clientWidth / 2, py = stage.clientHeight / 2) => {
  n = Math.min(MAX, Math.max(1, n));
  x = px - ((px - x) * n) / z;
  y = py - ((py - y) * n) / z;
  z = n;
  place();
};
const turn = (i) => {
  if (!set[i]) return;
  at = i;
  const [name, cap, also] = set[i];
  also?.();
  // The page's own picture shows at once, and the sharper one takes over when it arrives.
  big.src = `plates/${name}.webp`;
  big.alt = $('zcap').textContent = cap;
  const sharp = new Image();
  sharp.src = `plates/large/${name}.webp`;
  sharp.decode().then(
    () => at == i && set[i]?.[0] == name && (big.src = sharp.src),
    () => {},
  );
  $('zprev').hidden = $('znext').hidden = set.length == 1;
  $('zprev').disabled = i == 0;
  $('znext').disabled = i == set.length - 1;
};
const openZoom = (pictures, i = 0) => {
  set = pictures;
  $('zoom').showModal();
  z = 1;
  place();
  turn(i);
};

const plate = (img) => img.getAttribute('src').match(/plates\/(.+)\.webp/)[1];
document.querySelectorAll('figure img').forEach((img) => {
  const b = document.createElement('button');
  b.className = 'zoom';
  b.type = 'button';
  img.replaceWith(b);
  b.append(img);
  // The button takes its name from the picture's alt text.
  b.title = 'Zoom in';
  b.onclick = () =>
    img.id == 'pic'
      ? openZoom(
          B.map((v, i) => [`cowpens-${i + 1}`, `${v[1]}: ${v[2]} · ${i + 1} of 9`, () => show(i)]),
          +$('when').value,
        )
      : openZoom([[plate(img), img.closest('figure').querySelector('figcaption')?.textContent || img.alt]]);
});
const pair = (i) =>
  openZoom(
    ['before', 'after'].map((id) => [plate($(id)), $(id).alt]),
    i,
  );
$('zbefore').onclick = () => pair(0);
$('zafter').onclick = () => pair(1);

$('zprev').onclick = () => turn(at - 1);
$('znext').onclick = () => turn(at + 1);
$('zin').onclick = () => zoomTo(z * 1.5);
$('zout').onclick = () => zoomTo(z / 1.5);
$('zfit').onclick = () => zoomTo(1);
$('zclose').onclick = () => $('zoom').close();
addEventListener('resize', () => $('zoom').open && place());

stage.addEventListener(
  'wheel',
  (e) => {
    e.preventDefault();
    const r = stage.getBoundingClientRect();
    // A trackpad pinch arrives as a wheel with ctrlKey set and small steps.
    zoomTo(
      z * Math.exp(-e.deltaY * (e.deltaMode ? 0.05 : e.ctrlKey ? 0.01 : 0.002)),
      e.clientX - r.left,
      e.clientY - r.top,
    );
  },
  { passive: false },
);
stage.onpointerdown = (e) => {
  if (e.button || hold) return;
  stage.setPointerCapture(e.pointerId);
  hold = { id: e.pointerId, px: e.clientX, py: e.clientY, x, y, moved: false };
};
stage.onpointermove = (e) => {
  if (hold?.id != e.pointerId) return;
  const dx = e.clientX - hold.px,
    dy = e.clientY - hold.py;
  if (!hold.moved && Math.hypot(dx, dy) < 5) return;
  hold.moved = true;
  stage.classList.add('drag');
  x = hold.x + dx;
  y = hold.y + dy;
  place();
};
stage.onpointerup = stage.onpointercancel = (e) => {
  if (hold?.id != e.pointerId) return;
  const click = e.type == 'pointerup' && !hold.moved;
  hold = null;
  stage.classList.remove('drag');
  // A click zooms in on that spot, and a click when zoomed goes back to the whole picture.
  const r = stage.getBoundingClientRect();
  if (click) zoomTo(z > 1 ? 1 : 2.5, e.clientX - r.left, e.clientY - r.top);
};
$('zoom').addEventListener('keydown', (e) => {
  if (e.metaKey || e.ctrlKey || e.altKey) return;
  const step = { ArrowLeft: [80, 0], ArrowRight: [-80, 0], ArrowUp: [0, 80], ArrowDown: [0, -80] }[e.key];
  if (e.key == '+' || e.key == '=') zoomTo(z * 1.5);
  else if (e.key == '-') zoomTo(z / 1.5);
  else if (e.key == '0') zoomTo(1);
  else if (step) {
    x += step[0];
    y += step[1];
    place();
  } else return;
  e.preventDefault();
});
