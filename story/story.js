// The story page's moving parts: the slider over nine versions of the app, the before-and-after wipe, and the charts and tables.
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
    '12 Oct',
    '12 October',
    'The first evening',
    'A dark panel in each corner and a map in plain shaded relief. The units, their names and the story are all here already.',
  ],
  [
    '13 Oct',
    '13 October',
    'A way to find your place',
    'Every chapter gets a mark on the timeline and a label slanting up over the map. There is a legend, and time-lapse for the quiet hours.',
  ],
  [
    '17 Oct',
    '17 October',
    'Parchment and ink',
    'The panels take on the look of the new start screen. The outcome and losses appear, and the drop-down of battles goes.',
  ],
  [
    '17 Oct',
    '17 October, that night',
    'An engraved plan',
    'The ground itself changes. Hachures, woods, a compass rose and a scale of yards make it a map from the 1780s.',
  ],
  [
    '10 Nov',
    '10 November',
    'The lower third',
    'The story moves to a caption along the foot. The slanting labels go, and the clock moves to the corner.',
  ],
  [
    '10 Dec',
    '10 December',
    'The view from the hill',
    'Immersive mode tilts the ground and stands the regiments up. It is striking, and it lasts eleven days.',
  ],
  [
    '13 Dec',
    '13 December',
    'The last of the old design',
    'Two months of polish: narration timed to the action, marches, a score and period sound. This is the app the redesign replaced.',
  ],
  [
    '14 Dec',
    '14 December',
    'The Astra 6.3 redesign',
    'One flat sheet, north up. The story moves off the battlefield and into a margin of its own.',
  ],
  [
    '24 Dec',
    '24 December',
    'The present',
    'Hachures, tree crowns, unit signs and gunfire on one engraved sheet, with the account beside it. The camera frames each chapter and then holds still.',
  ],
];
$('ticks').innerHTML = B.map((b) => `<span>${b[0]}</span>`).join('');

const show = (i) => {
  const b = B[i];
  $('pic').src = `plates/cowpens-${i + 1}.webp`;
  $('pic').alt = `Cowpens at 7:31 AM: ${b[2]}, ${b[1]}`;
  $('d').textContent = b[1];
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
show(8);
addEventListener('load', () =>
  B.forEach((b, i) => {
    new Image().src = `plates/cowpens-${i + 1}.webp`;
  }),
);

// Commits on main per day (month-day), 12 October to 24 December 2026.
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
  '12-24': 31,
};
let h = '';
for (let i = 0; i < 74; i++) {
  const d = new Date(2026, 9, 12 + i),
    k = String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0'),
    n = C[k] || 0;
  h += `<i class="${k == '12-14' ? 'r' : ''}" style="height:${(n / 117) * 100}%" title="${d.getDate()} ${['October', 'November', 'December'][d.getMonth() - 9]}: ${n} commits"></i>`;
}
$('days').innerHTML = h;
$('lab').innerHTML =
  `<span style="left:0">12 Oct</span><span style="left:${(20 / 74) * 100}%">Nov</span><span style="left:${(50 / 74) * 100}%">Dec</span><span class="r" style="right:${(10 / 74) * 100}%;top:27px">Redesign, 14 Dec</span><span style="right:0">24 Dec</span>`;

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
  '<figcaption>How long after the narrator’s words the map showed the action, at the North Bridge in Lexington and Concord. Measured on the real page, before and after 10 December.</figcaption>';
$('tok').innerHTML =
  `<div><b>Tokens by assistant</b>${bar('Claude', '6.35 billion', 70)}${bar('Codex', '540 million', (70 * 0.54) / 6.35)}${bar('Grok', '15 million', 0.2)}${bar('Gemini', 'used, but no count logged', 0)}</div><figcaption>A minimum. Thirteen Claude cloud sessions and all Cursor use could not be counted. Claude’s share is 5.59 billion on Dave’s own machines and 0.76 billion in the cloud.</figcaption>`;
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
  '<figcaption>Astra 6.3 tokens by design work, 14 to 24 December. These are Codex’s estimates from its own sessions. Automated review agents used about 60 million more, for some 325 million in all. This is a separate count from the project total further down, so the two should not be added.</figcaption>';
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
    'Sidi Bou Zid, 14 February 1943, about 07:45. Recon photographs on an operations table give way to the situation map. The hills at Lessouda and Ksaira stay on the sheet together.',
  ],
  [
    'Cowpens',
    'cowpens-7',
    'cowpens-9',
    'Cowpens, 17 January 1781, 7:31 AM. The engraved plan becomes the engraved folio, with signs in place of drawn ranks and dashed trails showing where each unit came from.',
  ],
  [
    'Chippawa',
    'before-chippawa',
    'after-chippawa',
    'Chippawa, 5 July 1814, 5:31 PM. The coastal chart becomes the navigator’s chart, and the Niagara River finally looks like water.',
  ],
  [
    'Gettysburg',
    'before-gettysburg',
    'after-gettysburg',
    'Gettysburg, 2 July 1863, just after 5 PM. The engineer’s survey becomes the relief atlas. The high ground at the Round Tops stands out in gold.',
  ],
  [
    'The Somme',
    'before-somme',
    'after-somme',
    'The Somme, 1 July 1916, about 07:40. The trench map becomes the trench sheet, and battalions that were heaped together can be told apart.',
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
    '12 Oct',
    'Replay the record, never simulate',
    'Accuracy comes first, and one battle must always end one way. It also makes a new battle a matter of research.',
    'Stands',
    '0001-replay-not-simulation',
  ],
  [
    '17 Oct',
    'Give each war its own look',
    'A battle reads best on the maps of its own time.',
    'Idea kept, skins replaced',
    '0002-per-war-skins',
  ],
  [
    '18 Oct',
    'Choose a war on a timeline',
    'One screen per war, set in its own type and paper, instead of one long list.',
    'Stands, redrawn',
    '0005-start-screen-per-war-timeline',
  ],
  [
    '8 Nov',
    'Leave phones out',
    'Each feature was being fitted twice. A phone needs its own design, after Christmas.',
    'Stands',
    '0012-phones-out-of-scope',
  ],
  [
    '10 Nov',
    'Put the story in a lower third',
    'The top panels covered too much of the map.',
    'Replaced 14 Dec',
    '0014-battle-chrome-lower-third',
  ],
  [
    '6 Dec',
    'Tilt the map into 3D',
    'Terrain explains a battle, so let the viewer see it rise.',
    'Removed 17 Dec',
    '0028-immersive-mode-in-3d',
  ],
  [
    '7 Dec',
    'Play a few telling sounds, not every shot',
    'The full mix was repetitive and often a din.',
    'Stands',
    '0029-sparse-representative-mix',
  ],
  [
    '10 Dec',
    'Script each battle like a film, and let the clock follow the voice',
    'Cues tie the narrator’s words to the action and the sound, so all three land together.',
    'Extended 14 Dec',
    '0038-the-clock-follows-the-voice',
  ],
  [
    '13 Dec',
    'Marches on the start screen, a quiet score in battle',
    'Each war is introduced by its own music. In battle the score stays under the narrator.',
    'Stands',
    '0042-period-music',
  ],
  [
    '14 Dec',
    'Adopt five flat maps with the account beside them',
    'The reader can follow the story and check a place on the map without losing the clock. This is the Astra 6.3 redesign.',
    'In use now',
    '0047-selected-war-maps',
    1,
  ],
  [
    '14 Dec',
    'Let the replay set its own pace',
    'Speed menus go. The clock waits for the narrator and hurries through quiet ground.',
    'Stands',
    '0050-automatic-replay-pace',
  ],
  [
    '14 Dec',
    'Frame each chapter, then hold still',
    'Showing the whole field crowded the units. One frame per chapter is close and steady.',
    'Stands',
    '0051-follow-the-chapter',
  ],
  [
    '17 Dec',
    'Keep only the new maps',
    'Two designs meant checking every change twice, days before a code freeze.',
    'Stands',
    '0052-the-flat-sheets-are-the-only-design',
  ],
  [
    '18 Dec',
    'Bring back the aircraft',
    'The first flat maps left them out as too close to false evidence. They returned as illustration, clearly tied to the record.',
    'Stands',
    '0053-aircraft-on-the-sheets',
  ],
]
  .map(
    (r) =>
      `<tr class="${r[5] ? 'key' : ''}"><td>${r[0]}</td><td><a href="${R + r[4]}.md">${r[1]}</a></td><td>${r[2]}</td><td class="${/Repl|Remo/.test(r[3]) ? 'gone' : ''}">${r[3]}</td></tr>`,
  )
  .join('');
