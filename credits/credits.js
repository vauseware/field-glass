import { renderDedication } from './dedication.js';
import { sprite } from '../themes/paint.js';
import { ERAS } from '../sound.js';
import { openExternalInNewTab } from '../links.js';

const $ = s => document.querySelector(s);
openExternalInNewTab();

renderDedication($('.dedication .text'), '../');

// The compass rose in the page's head: a ring of 32 points, the cardinals long, a fleur-de-lis for north.
const INK = '#1e2a38', PAPER = '#eee9d8';
function rose(dpr) {
  return sprite(Math.round(150 * dpr), g => {
    g.scale(dpr, dpr); const c = 75, R = 58; g.strokeStyle = INK; g.fillStyle = INK; g.lineWidth = 1;
    g.beginPath(); g.arc(c, c, R, 0, 7); g.stroke(); g.beginPath(); g.arc(c, c, R - 4, 0, 7); g.stroke();
    for (let i = 0; i < 32; i++) { const a = (i / 32) * 6.283; g.beginPath(); g.moveTo(c + Math.cos(a) * (R - 4), c + Math.sin(a) * (R - 4)); g.lineTo(c + Math.cos(a) * (R - (i % 4 ? 8 : 12)), c + Math.sin(a) * (R - (i % 4 ? 8 : 12))); g.stroke(); }
    const point = (a, len, w, solid) => {
      const tip = [c + Math.cos(a) * len, c + Math.sin(a) * len], l = [c + Math.cos(a - Math.PI / 2) * w, c + Math.sin(a - Math.PI / 2) * w], r = [c + Math.cos(a + Math.PI / 2) * w, c + Math.sin(a + Math.PI / 2) * w];
      g.beginPath(); g.moveTo(c, c); g.lineTo(...l); g.lineTo(...tip); g.closePath(); if (solid) g.fill(); else g.stroke();
      g.beginPath(); g.moveTo(c, c); g.lineTo(...r); g.lineTo(...tip); g.closePath(); if (solid) g.stroke(); else g.fill();
    };
    for (let i = 0; i < 8; i++) point(Math.PI / 8 + (i * Math.PI) / 4, R * 0.42, 3, i % 2 === 0);
    for (let i = 0; i < 4; i++) point(Math.PI / 4 + (i * Math.PI) / 2, R * 0.62, 5, true);
    for (let i = 0; i < 4; i++) point(-Math.PI / 2 + (i * Math.PI) / 2, R - 12, 7, true);
    g.beginPath(); g.moveTo(c, 2); g.bezierCurveTo(c - 7, 6, c - 7, 13, c, 13); g.bezierCurveTo(c + 7, 13, c + 7, 6, c, 2); g.fill();
    g.beginPath(); g.arc(c, c, 3, 0, 7); g.fillStyle = PAPER; g.fill(); g.stroke();
  });
}

const compass = rose(2);
compass.setAttribute('aria-hidden', 'true');
$('header').append(compass);
const war = new URLSearchParams(location.search).get('war');
if (war) {
  $('#back').hash = encodeURIComponent(war);
  $('#story').search = new URLSearchParams({ war });
}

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

const releases = $('#releases');
function showReleases() {
  if (location.hash !== '#releases' || releases.querySelector('p, ol')) return;
  load(releases, 'credits/releases.json', notes => {
    let day, list;
    for (const entry of notes) {
      const version = entry.split(' ')[0];
      const date = version.slice(1, 11).replaceAll('.', '-');
      if (date !== day) {
        day = date;
        list = tag('ol');
        list.className = 'records';
        const heading = new Date(date + 'T00:00:00').toLocaleDateString('en-US', { dateStyle: 'long' });
        releases.append(tag('h3', heading), list);
      }
      const note = entry.slice(version.length + 1).replace(/ \(PRs? #.*\)$/, '');
      list.append(tag('li', link(version, `https://github.com/vauseware/field-glass/tree/${version}`), tag('span', note)));
    }
  });
}
addEventListener('hashchange', showReleases);
showReleases();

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
