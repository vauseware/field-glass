// Shared controls, lettering and position plot for the five north-up sheets.
import { eventAt, unitAt } from '../sim.js';
import { canvas, stroke, clamp } from './paint.js';

export function prepareSheet(ui, lead) {
  ui.settings.querySelector('h2').after(ui.speedBox, ui.clockBox.querySelector('.switches'));
  ui.threeD.disabled = true;
  for (const key of ui.keysList.querySelectorAll('kbd')) {
    if (key.textContent === 'F') key.parentElement.nextElementSibling.textContent = 'Fit the map or keep a manual view';
  }

  ui.opening.querySelector('#op-begin').textContent = 'Begin replay';
  ui.opDate.after(Object.assign(document.createElement('p'), { textContent: lead }));
  ui.follow.closest('label').querySelector('span').textContent = 'Keep map in view';
  ui.follow.closest('label').title = 'Fit the map to the window (F)';
  ui.caption.insertAdjacentHTML('afterend', '<button class="panel result">Outcome and losses →</button>');
  ui.bar.querySelector('#play').title = 'Play or pause (Space)';
  ui.infoBtn.title = 'Details, chapters and sources';
  for (const button of ui.bar.querySelectorAll('button:not(#play)')) button.title = button.getAttribute('aria-label');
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
function lettering(sheet, text, font, color, spoken = false) {
  return stamp(sheet, text + font + color + spoken, g => {
    g.font = font;
    const w = Math.ceil(g.measureText(text).width) + (spoken ? 15 : 7);
    return [w, 30, ctx => {
      ctx.font = font; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
      if (spoken) {
        ctx.fillStyle = GOLD; ctx.strokeStyle = INK; ctx.lineWidth = 2;
        ctx.fillRect(1 - w / 2, -11, w - 2, 22);
        ctx.strokeRect(1 - w / 2, -11, w - 2, 22);
      } else {
        ctx.lineJoin = 'round'; ctx.strokeStyle = sheet.art.halo; ctx.lineWidth = 4.5;
        ctx.strokeText(text, 0, 1);
      }
      ctx.fillStyle = color; ctx.fillText(text, 0, 1);
    }];
  });
}
function raid(g, x, y, r, ink) {
  g.strokeStyle = ink; g.lineWidth = 2; g.setLineDash([5, 4]);
  g.beginPath(); g.arc(x, y, r, 0, 2 * Math.PI); g.stroke(); g.setLineDash([]);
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
// Dark edges keep the gold distinct on both paper and the darker prints.
const GOLD = '#ffda38', INK = '#211d14';
export function pencil(g, x, y, alpha = 1) {
  g.save(); g.globalAlpha = alpha;
  g.beginPath(); g.ellipse(x, y, 27, 24, -.27, 0, 2 * Math.PI);
  g.fillStyle = '#ffed9980'; g.fill();
  g.strokeStyle = INK; g.lineWidth = 10; g.stroke();
  g.strokeStyle = GOLD; g.lineWidth = 6; g.stroke();
  g.restore();
}

// Keep each unit at its recorded point. If signs crowd, show a dot there
// and give the name to the first formation that fits. Zoom separates them.
export function plot(g, V, r, selected, event, seconds) {
  const { B, sheet, t, sx, sy, z, safe: s } = V;
  const left = s.l, right = s.r, bottom = s.b;
  const art = sheet.art;
  g.fillStyle = art.paper; g.fillRect(left, 0, right - left, V.H);
  const l = Math.max(left + 12, r.l - 10), edge = Math.min(right - 12, r.r + 10);
  g.save(); g.beginPath(); g.rect(l, 12, edge - l, bottom - 24); g.clip();
  g.drawImage(sheet.layer, r.l, r.t, r.r - r.l, r.b - r.t);
  art.details(g, V);
  const boxes = [], signs = [], names = [];
  const fits = (x, y, w, h) => x - w / 2 > l + 2 && x + w / 2 < edge - 2 && y - h / 2 > 13 && y + h / 2 < bottom - 13 &&
    !boxes.some(q => Math.abs(x - q.x) * 2 < w + q.w && Math.abs(y - q.y) * 2 < h + q.h);
  const reserve = (x, y, w, h) => boxes.push({ x, y, w, h });
  art.reserve(reserve, l, edge, bottom);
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
  function drawSign({ u, x, y, color }) {
    const p = u.pose;
    const sign = stamp(sheet, color + u.type + p.state, () => [32, 28, ctx => art.mark(ctx, 0, 0, color, u.type, p.state)]);
    print(g, sign, x, y);
    if (p.moving) {
      const a = p.h * Math.PI / 180;
      g.save(); g.translate(x, y); g.rotate(a);
      stroke(g, [[-4, -14], [0, -19], [4, -14]], color, 2.3);
      g.restore();
    }
  }
  let spoken;
  for (const m of signs) {
    const { u, x, y, color } = m, p = u.pose;
    if (point?.id === u.id) {
      reserve(x, y, 66, 60);
      spoken = m;
      continue;
    }
    if (!fits(x, y, 26, 19) && m.rank < 4) {
      g.fillStyle = p.state === 'surrender' ? '#6b675c' : color; g.beginPath(); g.arc(x, y, 3.2, 0, 2 * Math.PI); g.fill();
      u.screen = { x, y, w: 6, h: 2, a: 0 };
      continue;
    }
    reserve(x, y, m.rank === 4 ? 47 : 28, m.rank === 4 ? 40 : p.moving ? 30 : 22);
    names.push(m);
    drawSign(m);
  }
  if (selected?.pose) {
    const p = selected.pose;
    g.beginPath(); g.arc(sx(p.x), sy(p.y), 22, 0, Math.PI * 2);
    g.strokeStyle = art.halo; g.lineWidth = 5; g.stroke(); g.strokeStyle = art.ink; g.lineWidth = 2; g.stroke();
  }
  function nameUnit(m) {
    const { u, x, y, color, rank } = m, lit = m === spoken;
    const ink = u.pose.state === 'surrender' ? art.ink : color;
    const label = lettering(sheet, u.short, art.type, lit ? INK : ink, lit);
    const w = label.w, h = lit ? 24 : 18;
    const d = w / 2 + (lit ? 36 : rank === 4 ? 26 : u.pose.moving ? 21 : 16);
    const dyName = lit ? 45 : rank === 4 ? 32 : 28;
    const positions = [[d, 0], [-d, 0], [0, -dyName], [0, dyName]];
    if (lit) positions.push([d, -12], [d, 12], [-d, -12], [-d, 12]);
    for (const [dx, dy] of positions) {
      const X = x + dx, Y = y + dy;
      if (!fits(X, Y, w, h)) continue;
      print(g, label, X, Y);
      reserve(X, Y, w, h);
      u.tag = [X - w / 2, Y - h / 2, X + w / 2, Y + h / 2]; break;
    }
  }
  // Draw over nearby dots and give the spoken name first choice of space.
  if (spoken) {
    pencil(g, spoken.x, spoken.y, point.opacity);
    drawSign(spoken);
    g.save(); g.globalAlpha = point.opacity; nameUnit(spoken); g.restore();
  }
  for (const f of B.features) {
    if ((f.type !== 'airstrike' && f.type !== 'gunfire') || t < f.from || t >= f.until) continue;
    const x = sx(f.at[0]), y = sy(f.at[1]), radius = f.spread * z;
    raid(g, x, y, radius, art.alert);
    const label = lettering(sheet, f.type === 'gunfire' ? 'GUNFIRE' : 'AIR ATTACK', 'bold 13px Arial', art.alert), dx = radius + label.w / 2 + 5;
    for (const [X, Y] of [[x - dx, y], [x + dx, y], [x, y - radius - 13], [x, y + radius + 13]]) {
      if (!fits(X, Y, label.w, 18)) continue;
      print(g, label, X, Y); reserve(X, Y, label.w, 18); break;
    }
  }
  for (const f of B.features) {
    if (!f.name || !f.at || t < f.from || t >= f.until || f.type === 'airstrike' || f.type === 'gunfire') continue;
    const x = sx(f.at[0]), y = sy(f.at[1]);
    const hill = /^(Djebel|Eastern|Faïd Pass)/.test(f.name), town = f.name === B.name;
    const label = lettering(sheet, ...art.place(f, town));
    const w = label.w;
    if (f.rot) {
      const a = -f.rot * Math.PI / 180, width = Math.abs(Math.cos(a)) * w + 16, h = Math.abs(Math.sin(a)) * w + 15;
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
  for (const m of names) nameUnit(m);
  // Marginal rules and a scale that stays true through a manual zoom.
  g.restore();
  art.margin(g, V, l, edge, bottom);
}

export const chapterNumber = (e, b) => 'Chapter ' + String(b.events.indexOf(e) + 1).padStart(2, '0') + ' of ' + b.events.length;
