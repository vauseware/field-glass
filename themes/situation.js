// Sidi Bou Zid. The Army's situation sheet, ADR-0045. Keep the pale base and the
// darker overprint separate. Nothing on the plate supplies a new position.
import { clockParts, MONTHS, mulberry32, eventAt, unitAt } from '../sim.js';
import { canvas, makeDem, reliefCanvas, contours, stroke, clamp } from './paint.js';

const PAPER = '#efe3c6', INK = '#253b45', BLUE = '#124977', RED = '#9c3023';
const time = t => {
  const { h, m } = clockParts(t);
  return String(h).padStart(2, '0') + String(m).padStart(2, '0');
};
const date = t => {
  const { day, month } = clockParts(t);
  return day + ' ' + MONTHS[month].toUpperCase();
};

function prepare(ui, b) {
  b.sides.american.color = BLUE;
  b.sides.german.color = RED;
  prepareSheet(ui, b.events[0].narration.split('. ').at(-1));
  ui.caption.insertAdjacentHTML('afterend', '<div class="panel sides"><span>American</span><span>German</span></div>');
}

export function prepareSheet(ui, lead) {
  ui.settings.querySelector('h2').after(ui.speedBox, ui.clockBox.querySelector('.switches'));
  ui.threeD.disabled = true;
  for (const key of ui.keysList.querySelectorAll('kbd')) {
    if (key.textContent === 'F') key.parentElement.nextElementSibling.textContent = 'Fit the map or keep a manual view';
  }

  ui.infoBtn.textContent = 'Chapters';
  ui.opening.querySelector('#op-begin').textContent = 'Begin replay';
  ui.opDate.after(Object.assign(document.createElement('p'), { textContent: lead }));
  ui.follow.closest('label').querySelector('span').textContent = 'Keep map in view';
  ui.follow.closest('label').title = 'Fit the situation map to the window (F)';
  ui.caption.insertAdjacentHTML('afterend', '<button class="panel result">Outcome and losses →</button>');
  document.querySelector('.result').onclick = () => { ui.infoBtn.click(); ui.outcome.open = true; ui.outcome.scrollIntoView({ block: 'nearest' }); };
  ui.bar.querySelector('#play').title = 'Play or pause (Space)';
  ui.infoBtn.title = 'Details, chapters and sources';
  for (const button of ui.bar.querySelectorAll('button:not(#play)')) button.title = button.getAttribute('aria-label');
}

// Brown elevation lines and a light wash on steep ground. The contour strokes
// can be batched by level. The sheet never needs a copy for unit trails.
function build(b, terrain, dpr) {
  const dem = makeDem(b, terrain), size = 2160, k = size / b.extent;
  const layer = canvas(size, size), g = layer.getContext('2d'), rnd = mulberry32(1943);
  const wash = reliefCanvas(dem, (f, shade) => {
    const n = (shade - 0.707) * 136 + 8 * (rnd() - 0.5);
    return [243 + n - 58 * f, 232 + n - 39 * f, 202 + n - 27 * f];
  }, { shadeOnly: true });
  g.drawImage(wash, 0, 0, size, size);
  const sc = dem.spacing * k;
  for (let lv = Math.ceil(dem.zmin / 20) * 20; lv <= dem.zmax; lv += 20) {
    g.beginPath();
    contours(dem.Z, dem.cols, dem.rows, lv, (x, y, u, v) => {
      g.moveTo((x + .5) * sc, (y + .5) * sc); g.lineTo((u + .5) * sc, (v + .5) * sc);
    });
    g.strokeStyle = lv % 100 ? '#76503284' : '#71482cbe';
    g.lineWidth = lv % 100 ? 1.3 : 2.1;
    g.stroke();
  }
  for (const f of b.features) if (f.type === 'road') {
    const path = f.pts.map(([x, y]) => [size / 2 + x * k, size / 2 - y * k]);
    stroke(g, path, '#415a66', 7);
    stroke(g, path, '#faf0d7', 2.8);
  }
  for (let i = 0; i <= 36; i += 2) {
    const x = i * size / 36;
    g.beginPath(); g.moveTo(x, 0); g.lineTo(x, size); g.moveTo(0, x); g.lineTo(size, x);
    g.strokeStyle = i % 10 === 8 ? '#354d5c77' : '#354d5c4d'; g.lineWidth = 1.45; g.stroke();
  }
  // A fine stipple across the inks, made once. No shifting grain while reading.
  const grain = canvas(192, 192), gg = grain.getContext('2d'), pixels = gg.createImageData(192, 192);
  for (let i = 0; i < pixels.data.length; i += 4) {
    const n = rnd(); pixels.data.fill(n > .5 ? 255 : 40, i, i + 3); pixels.data[i + 3] = 28 * Math.abs(n - .5);
  }
  gg.putImageData(pixels, 0, 0);
  g.fillStyle = g.createPattern(grain, 'repeat'); g.fillRect(0, 0, size, size);
  return { layer, stamps: new Map(), dpr: Math.max(1.5, dpr) };
}

function mark(g, x, y, color, type, state) {
  const out = state === 'surrender', broken = state === 'rout', enemy = color === RED;
  g.save(); g.translate(x, y);
  g.lineWidth = 1.9; g.strokeStyle = out ? '#716c60' : color;
  g.fillStyle = out ? '#e0daca' : enemy ? '#f9e5cf' : '#e1ebea';
  g.fillRect(-11, -7, 22, 14);
  if (enemy && !out) {
    g.beginPath();
    for (let n = -10; n <= 10; n += 5) { g.moveTo(n, 6); g.lineTo(Math.min(10, n + 12), Math.max(-6, n - 4)); }
    g.moveTo(-10, 1); g.lineTo(-3, -6); g.moveTo(-10, -4); g.lineTo(-8, -6);
    g.lineWidth = .75; g.stroke(); g.lineWidth = 1.9;
  }
  if (broken) g.setLineDash([4, 3]);
  g.strokeRect(-11, -7, 22, 14); g.setLineDash([]);
  g.beginPath();
  if (out) { g.moveTo(-14, 9); g.lineTo(14, -9); }
  else if (type === 'armor') g.ellipse(0, 0, 8, 4.3, 0, 0, Math.PI * 2);
  else if (type === 'artillery') { g.arc(0, 0, 3.5, 0, Math.PI * 2); g.fillStyle = color; g.fill(); }
  else { g.moveTo(-11, -7); g.lineTo(11, 7); g.moveTo(-11, 7); g.lineTo(11, -7); }
  g.stroke();
  if (state === 'firing' || state === 'skirmish') {
    g.beginPath(); g.moveTo(-11, 11); g.lineTo(11, 11); g.lineWidth = 3; g.stroke();
  }
  g.restore();
}

// Make the small type and signs once at screen resolution. No enlargement
// of printed letters when the reader zooms in on a road.
function stamp(sheet, key, make) {
  if (!sheet.stamps.has(key)) {
    const k = sheet.dpr, g = canvas(1, 1).getContext('2d');
    const [w, h, draw] = make(g);
    g.canvas.width = Math.ceil(w * k); g.canvas.height = Math.ceil(h * k);
    g.scale(k, k); g.translate(w / 2, h / 2); draw(g);
    sheet.stamps.set(key, { image: g.canvas, w, h });
  }
  return sheet.stamps.get(key);
}
function print(g, a, x, y) { g.drawImage(a.image, Math.round(x - a.w / 2), Math.round(y - a.h / 2), a.w, a.h); }
function lettering(sheet, text, font, color) {
  return stamp(sheet, text + font + color, g => {
    g.font = font;
    return [Math.ceil(g.measureText(text).width) + 7, 30, ctx => {
      ctx.font = font; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
      ctx.lineJoin = 'round'; ctx.strokeStyle = sheet.art?.halo ?? '#f5e9cfea'; ctx.lineWidth = sheet.art ? 4.5 : 3.5;
      ctx.strokeText(text, 0, 1); ctx.fillStyle = color; ctx.fillText(text, 0, 1);
    }];
  });
}
function raid(g, x, y, r, ink = RED) {
  g.strokeStyle = ink; g.lineWidth = 2; g.setLineDash([5, 4]);
  g.beginPath(); g.arc(x, y, r, 0, 2 * Math.PI); g.stroke(); g.setLineDash([]);
}

// Keep the pass, hills and both entrances in frame. The southern column
// starts on the lower edge. Extra height takes in the north of the sheet.
function fit(b, s, W, H) {
  const h = s.b - s.t - 48, zoom = Math.min((s.r - s.l - 44) / b.extent, h / 32000);
  const south = Math.min(0, (h / zoom - b.extent) / 2);
  return { x: (W - s.r - s.l) / (2 * zoom), y: south + (s.t + s.b - H) / (2 * zoom), zoom };
}

// A pointing pencil follows the spoken words, independent of the sound
// effect's lead or delay. Nothing is pointed out during an unvoiced seek.
export function pointer(event, seconds) {
  const line = event?.line;
  const i = line?.cues?.findLastIndex(c => c.s != null && c.s <= seconds);
  if (!(i >= 0)) return null;
  const cue = event.cues?.[i], mark = line.cues[i], age = seconds - mark.s;
  // Never carry a point into a new sentence. In particular the next
  // sentence can name a man whose position is unknown.
  const until = line.marks?.find(s => s > mark.s) ?? line.seconds;
  const left = Math.min(4 - age, until - seconds);
  if (!cue?.unit || cue.at !== mark.at || left <= 0) return null;
  return { id: cue.unit, opacity: Math.min(1, age * 5, left * 2) };
}
function pencil(g, x, y, alpha) {
  g.save(); g.globalAlpha = alpha;
  g.beginPath(); g.ellipse(x, y, 21, 16, -.27, 0, 2 * Math.PI);
  g.strokeStyle = '#fff4ce'; g.lineWidth = 6; g.stroke();
  g.strokeStyle = '#333429'; g.lineWidth = 2; g.stroke(); g.restore();
}

// Keep each unit at its recorded point. If signs crowd, show a dot there
// and give the name to the first formation that fits. Zoom separates them.
function plot(g, V, r, selected, event, seconds) {
  const { B, sheet, t, sx, sy, z, safe: s } = V;
  const left = s.l, right = s.r, bottom = s.b;
  const art = sheet.art;
  g.fillStyle = art?.paper ?? PAPER; g.fillRect(left, 0, right - left, V.H);
  const l = Math.max(left + 12, r.l - 10), edge = Math.min(right - 12, r.r + 10);
  g.save(); g.beginPath(); g.rect(l, 12, edge - l, bottom - 24); g.clip();
  g.drawImage(sheet.layer, r.l, r.t, r.r - r.l, r.b - r.t);
  art?.details(g, V);
  const boxes = [], signs = [], names = [];
  const fits = (x, y, w, h) => x - w / 2 > l + 2 && x + w / 2 < edge - 2 && y - h / 2 > 13 && y + h / 2 < bottom - 13 &&
    !boxes.some(q => Math.abs(x - q.x) * 2 < w + q.w && Math.abs(y - q.y) * 2 < h + q.h);
  const reserve = (x, y, w, h) => boxes.push({ x, y, w, h });
  art?.reserve(reserve, l, edge, bottom);
  const ev = eventAt(B, t), point = selected ? null : pointer(event, seconds);
  // A pencil trace as far back as the last hour. Follow the actual bends
  // between keys. Stop at a hidden section and never project a route ahead.
  for (const u of B.units) {
    const p = u.pose;
    if (!p || !p.moving || p.state === 'surrender') continue;
    const path = [[sx(p.x), sy(p.y)]];
    for (let i = u.keys.length - 1; i >= 0; i--) {
      const key = u.keys[i];
      if (key.t >= t) continue;
      if (key.state === 'hidden') break;
      const q = key.t < t - 3600 ? unitAt(u, t - 3600) : key;
      path.push([sx(q.x), sy(q.y)]);
      if (key.t <= t - 3600) break;
    }
    stroke(g, path, B.sides[u.side].color, 2.3, .66, [6, 5]);
  }
  for (const u of B.units) {
    u.tag = null;
    if (!u.pose) continue;
    const p = u.pose, x = sx(p.x), y = sy(p.y), color = B.sides[u.side].color;
    u.screen = { x, y: y - 5, a: 0, w: 22, h: 11 };
    if (x < left || x > right || y < 0 || y > bottom) continue;
    const called = ev?.cues?.some(c => c.unit === u.id);
    signs.push({ u, x, y, color, rank: u === selected || point?.id === u.id ? 4 : called ? 3 : p.moving || p.fire ? 2 : p.state === 'surrender' ? 0 : 1 });
  }
  signs.sort((a, b) => b.rank - a.rank);
  for (const m of signs) {
    const { u, x, y, color } = m, p = u.pose;
    if (!fits(x, y, 26, 19) && m.rank < 4) {
      g.fillStyle = p.state === 'surrender' ? '#6b675c' : color; g.beginPath(); g.arc(x, y, 3.2, 0, 2 * Math.PI); g.fill();
      u.screen = { x, y, w: 6, h: 2, a: 0 };
      continue;
    }
    reserve(x, y, m.rank === 4 ? 47 : 28, m.rank === 4 ? 40 : p.moving ? 30 : 22);
    names.push(m);
    const sign = stamp(sheet, color + u.type + p.state, () => [32, 28, ctx => (art?.mark ?? mark)(ctx, 0, 0, color, u.type, p.state)]);
    print(g, sign, x, y);
    if (p.moving) {
      const a = p.h * Math.PI / 180;
      g.save(); g.translate(x, y); g.rotate(a);
      stroke(g, [[-4, -14], [0, -19], [4, -14]], color, 2.3);
      g.restore();
    }
  }
  if (point) {
    const m = signs.find(m => m.u.id === point.id);
    if (m) pencil(g, m.x, m.y, point.opacity);
  }
  if (selected?.pose) {
    const p = selected.pose;
    g.beginPath(); g.arc(sx(p.x), sy(p.y), 22, 0, Math.PI * 2);
    g.strokeStyle = PAPER; g.lineWidth = 5; g.stroke(); g.strokeStyle = INK; g.lineWidth = 2; g.stroke();
  }
  for (const f of B.features) {
    if ((f.type !== 'airstrike' && !(art && f.type === 'gunfire')) || t < f.from || t >= f.until) continue;
    const x = sx(f.at[0]), y = sy(f.at[1]), radius = f.spread * z;
    raid(g, x, y, radius, art?.alert);
    const label = lettering(sheet, f.type === 'gunfire' ? 'GUNFIRE' : 'AIR ATTACK', 'bold 13px Arial', art?.alert ?? RED), dx = radius + label.w / 2 + 5;
    for (const [X, Y] of [[x - dx, y], [x + dx, y], [x, y - radius - 13], [x, y + radius + 13]]) {
      if (!fits(X, Y, label.w, 18)) continue;
      print(g, label, X, Y); reserve(X, Y, label.w, 18); break;
    }
  }
  for (const f of B.features) {
    if (!f.name || !f.at || t < f.from || t >= f.until || f.type === 'airstrike' || (art && f.type === 'gunfire')) continue;
    const x = sx(f.at[0]), y = sy(f.at[1]);
    const hill = /^(Djebel|Eastern|Faïd Pass)/.test(f.name), town = f.name === B.name;
    const font = town ? 'bold 21px Georgia' : hill ? 'italic bold 17px Georgia' : f.rot || f.type ? 'italic 14px Georgia' : '16px Georgia';
    const label = art ? lettering(sheet, ...art.place(f, town)) : lettering(sheet, town ? f.name.toUpperCase() : f.name, font, hill ? '#714c2f' : INK);
    const w = label.w;
    if (f.rot) {
      const a = f.rot * Math.PI / (art ? -180 : 180), width = Math.abs(Math.cos(a)) * w + 16, h = Math.abs(Math.sin(a)) * w + 15;
      if (!fits(x, y, width, h)) continue;
      reserve(x, y, width, h);
      g.save(); g.translate(x, y); g.rotate(a); print(g, label, 0, 0); g.restore();
      continue;
    }
    if (x < left || x > right) continue;
    const X = clamp(x, l + w / 2 + 4, edge - w / 2 - 4);
    for (const dy of hill || town ? [0, -21, 21, -40, 40] : [0, -16, 16]) {
      if (!fits(X, y + dy, w, 19)) continue;
      reserve(X, y + dy, w, 19); print(g, label, X, y + dy); break;
    }
  }
  for (const { u, x, y, color, rank } of names) {
    const label = lettering(sheet, u.short, art?.type ?? 'bold 14px Arial', u.pose.state === 'surrender' ? art?.ink ?? '#645e54' : color);
    const w = label.w, d = w / 2 + (rank === 4 ? 26 : u.pose.moving ? 21 : 16), dyName = rank === 4 ? 32 : 28;
    for (const [dx, dy] of [[d, 0], [-d, 0], [0, -dyName], [0, dyName]]) {
      const X = x + dx, Y = y + dy;
      if (!fits(X, Y, w, 18)) continue;
      print(g, label, X, Y); reserve(X, Y, w, 18);
      u.tag = [X - w / 2, Y - 9, X + w / 2, Y + 9]; break;
    }
  }
  // Marginal rules and a scale that stays true through a manual zoom.
  g.restore();
  if (art) return art.margin(g, V, l, edge, bottom);
  g.strokeStyle = INK; g.lineWidth = 1;
  g.strokeRect(l + .5, 12.5, edge - l - 1, bottom - 25);
  g.strokeStyle = '#53646a99';
  g.strokeRect(l - 3.5, 8.5, edge - l + 7, bottom - 17);
  g.beginPath();
  for (let km = -18; km <= 18; km++) {
    const x = sx(km * 1000), y = sy(km * 1000), d = km % 2 ? 3 : 7;
    if (x >= l && x <= edge) {
      g.moveTo(x, 13); g.lineTo(x, 13 + d); g.moveTo(x, bottom - 13); g.lineTo(x, bottom - 13 - d);
    }
    if (y >= 13 && y <= bottom - 13) {
      g.moveTo(l, y); g.lineTo(l + d, y); g.moveTo(edge, y); g.lineTo(edge - d, y);
    }
  }
  g.stroke(); g.strokeStyle = INK;
  const metres = [5000, 2000, 1000, 500, 200, 100, 50, 20, 10].find(m => m * z < 156);
  const len = metres * z;
  g.fillStyle = INK;
  for (let i = 0; i < 5; i += 2) g.fillRect(l + 18 + len * i / 5, bottom - 36, len / 5, 5);
  g.strokeRect(l + 18, bottom - 36, len, 5);
  print(g, lettering(sheet, metres >= 1000 ? metres / 1000 + ' km' : metres + ' m', '14px Arial', INK), l + 43 + len, bottom - 34);
  const nx = edge - 28;
  g.save(); if (!left) g.translate(0, 62);
  print(g, lettering(sheet, 'N', 'bold 16px Georgia', INK), nx, 36);
  g.beginPath(); g.moveTo(nx, 49); g.lineTo(nx - 7, 82); g.lineTo(nx, 75); g.lineTo(nx + 7, 82); g.closePath(); g.stroke();
  g.beginPath(); g.moveTo(nx, 49); g.lineTo(nx - 7, 82); g.lineTo(nx, 75); g.fill(); g.restore();
}

function key(b) {
  const sign = (type, state, color = BLUE) => g => mark(g, 32, 13, color, type, state);
  return [
    [sign('infantry', 'line'), b.sides.american.name],
    [sign('infantry', 'line', RED), b.sides.german.name + ' · hatched'],
    [g => pencil(g, 32, 14, 1), 'The narrator is pointing out this unit'],
    [sign('infantry', 'line'), 'Infantry'],
    [sign('armor', 'line'), 'Armour'],
    [sign('artillery', 'line'), 'Artillery'],
    [sign('infantry', 'firing'), 'Firing or skirmishing'],
    [sign('infantry', 'rout'), 'Routed'],
    [sign('infantry', 'surrender'), 'Surrendered'],
    [g => stroke(g, [[27, 18], [32, 11], [37, 18]], BLUE, 2), 'Moving · the point shows facing'],
    [g => stroke(g, [[6, 20], [58, 8]], BLUE, 2, .7, [6, 5]), 'Movement in the past hour · reconstructed between positions'],
    [g => raid(g, 32, 14, 10), 'Air attack · approximate area'],
    [g => { g.fillStyle = BLUE; g.beginPath(); g.arc(32, 14, 3, 0, Math.PI * 2); g.fill(); }, 'Unit in a group · zoom for its sign'],
    [g => { stroke(g, [[6, 18], [58, 9]], INK, 4); stroke(g, [[6, 18], [58, 9]], PAPER, 2); }, 'Road · straight between recorded places'],
    [g => { for (const x of [12, 32, 52]) stroke(g, [[x, 0], [x, 28]], '#69777a', 1); }, 'Grid · 2 km squares'],
    [g => { for (const y of [6, 12, 18]) stroke(g, [[6, y], [25, y + 5], [58, y - 3]], '#895e36', 1); }, 'Contours · 20 m interval'],
  ];
}

export default {
  id: 'situation', briefing: true, paper: PAPER, ring: [PAPER, INK, 0], faces: [], kicker: 'Tunisia · February 1943',
  prepare, build, fit, plot, key, time, ambient() {},
  hours: t => clockParts(t).h ? time(t) : date(t),
  clock(t, b) {
    const hour = ((t % 86400) + 86400) % 86400;
    const night = hour < b.sunriseT || hour >= b.sunsetT;
    return [time(t) + ' <em>HRS</em>', '<span class="' + (night ? 'night' : '') + '">' + date(t) + ' 1943</span>'];
  },
  when: (e, b) => 'Chapter ' + String(b.events.indexOf(e) + 1).padStart(2, '0') + ' of ' + b.events.length,
};
