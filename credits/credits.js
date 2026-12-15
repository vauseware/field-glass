import { rose } from '../themes/war-of-1812.js';
import { ERAS } from '../sound.js';

const $ = s => document.querySelector(s);
const compass = rose(2);
compass.setAttribute('aria-hidden', 'true');
$('header').append(compass);
const war = new URLSearchParams(location.search).get('war');
if (war) $('#back').hash = encodeURIComponent(war);

function tag(name, ...children) {
  const el = document.createElement(name);
  el.append(...children);
  return el;
}
function link(title, href) {
  const a = tag('a', title);
  a.href = href;
  return a;
}
async function load(el, path, render) {
  const status = tag('p', 'Loading…');
  el.append(status);
  try {
    const res = await fetch('../' + path);
    if (!res.ok) throw new Error(path);
    render(await res.json());
    status.remove();
  } catch {
    status.textContent = 'These credits could not load. Reload the page to try again.';
  }
}

function licence(id) {
  if (id === 'own') return tag('span', 'Made for Field Glass');
  if (id === 'PD') return tag('span', 'Public domain');
  if (id === 'CC0-1.0') return link('CC0 1.0', 'https://creativecommons.org/publicdomain/zero/1.0/');
  const [, type, version] = id.match(/^CC-(BY(?:-SA)?)-([\d.]+)$/);
  return link(`CC ${type} ${version}`, `https://creativecommons.org/licenses/${type.toLowerCase()}/${version}/`);
}
function recording(m, byline) {
  const terms = licence(m.licence);
  terms.className = 'terms';
  return tag('li', m.source ? link(m.title, m.source) : tag('span', m.title), tag('small', byline), terms);
}
function records(rows) {
  const list = tag('ul', ...rows);
  list.className = 'records';
  return list;
}

load($('#pieces'), 'music/manifest.json', pieces => {
  for (const [mood, title] of Object.entries({ start:'Marches', approach:'Approach', battle:'Battle', aftermath:'Aftermath' })) {
    const rows = pieces.filter(m => m.mood === mood).map(m => recording(m,
      [m.war, m.tune, m.performer, m.war && m.recorded].filter(Boolean).join(' · ')));
    $('#pieces').append(tag('h3', title), records(rows));
  }
});

// A recording can supply several cuts. Credit it once per collection, with its author and terms.
for (const era of new Set(['common', ...Object.values(ERAS)])) {
  const wars = Object.keys(ERAS).filter(w => ERAS[w] === era);
  const summary = tag('summary', wars.join(' and ') || 'Shared recordings');
  const group = tag('details', summary);
  $('#recordings').append(group);
  load(group, `sounds/${era}/manifest.json`, takes => {
    const unique = new Map();
    for (const m of takes) if (m.file) unique.set(JSON.stringify([m.source, m.title, m.author, m.licence]), m);
    const sorted = [...unique.values()].sort((a,b) => a.author.localeCompare(b.author));
    summary.append(` (${sorted.length})`);
    group.append(records(sorted.map(m => recording(m, m.author))));
  });
}

// Fetch the full battle only when the reader asks for its references.
load($('#battles'), 'battles/index.json', battles => {
  for (const war of new Set(battles.map(b => b.war))) {
    $('#battles').append(tag('h3', war));
    for (const b of battles.filter(b => b.war === war)) {
      const group = tag('details', tag('summary', b.name));
      group.addEventListener('toggle', () => {
        if (!group.open || group.childElementCount > 1) return;
        load(group, `battles/${b.id}/battle.json`, battle => {
          // The same authored HTML (including book titles and links) as the player's Sources dialog.
          const list = tag('ol');
          list.innerHTML = battle.sources.map(s => `<li>${s}</li>`).join('');
          group.append(list);
        });
      });
      $('#battles').append(group);
    }
  }
});
