// Battle replay logic with no DOM dependencies. Shared by app.js and tools/check.mjs.

export const SPEEDS = [1, 2, 5, 10, 20, 30, 60, 120, 300, 600, 1800, 3600, 7200];
export const STATES = ['hidden', 'column', 'line', 'skirmish', 'firing', 'charge', 'retreat', 'rout', 'surrender'];
export const TYPES = ['infantry', 'light_infantry', 'militia', 'riflemen', 'cavalry', 'artillery', 'armor', 'ship'];
export const STATE_TEXT = { column: 'in column', line: 'in line', skirmish: 'skirmishing', firing: 'firing', charge: 'charging', retreat: 'withdrawing', rout: 'routed', surrender: 'surrendered' };

// "HH:MM[:SS]" is seconds into the day. "YYYY-MM-DD HH:MM[:SS]" (a T also separates) is seconds since 1970,
// negative before it, so a battle that runs for weeks uses the same arithmetic. Numbers pass through.
export function parseTime(v) {
  if (typeof v === 'number') return v;
  const [date, clock] = String(v).includes('-') ? String(v).split(/[ T]/) : [null, String(v)];
  const [h, m = 0, s = 0] = clock.split(':').map(Number);
  let day = 0;
  if (date) { const [y, mo, d] = date.split('-').map(Number); day = Date.UTC(y, mo - 1, d) / 1000; }
  return day + h * 3600 + m * 60 + s;
}

export const mod = (a, n) => ((a % n) + n) % n;
export const MONTHS = 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split(' ');
// Hour, minute, and for a dated time its day and month index, for the skins' clocks.
export function clockParts(t) {
  const h = mod(Math.floor(t / 3600), 24), m = mod(Math.floor(t / 60), 60);
  if (Math.abs(t) < 366 * 86400) return { h, m, day: null, month: null };
  const d = new Date(t * 1000);
  return { h, m, day: d.getUTCDate(), month: d.getUTCMonth() };
}
export function fmtTime(t) {
  const { h, m, day, month } = clockParts(t), clock = `${h % 12 || 12}:${String(m).padStart(2, '0')} ${h < 12 ? 'AM' : 'PM'}`;
  return day == null ? clock : `${day} ${MONTHS[month]}, ${clock}`;
}

export function hash(s) {
  let h = 2166136261;
  for (let i = 0; i < s.length; i++) h = Math.imul(h ^ s.charCodeAt(i), 16777619);
  return h >>> 0;
}

export function mulberry32(seed) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = Math.imul(a ^ (a >>> 15), a | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

const lerp = (a, b, f) => a + (b - a) * f;
export function lerpAngle(a, b, f) {
  const d = ((b - a + 540) % 360) - 180;
  return (a + d * f + 360) % 360;
}
const angleGap = (a, b) => Math.abs(mod(b - a + 180, 360) - 180);

const fireLevel = s => (s === 'firing' ? 1 : s === 'skirmish' ? 0.3 : 0);

// Parse times, sort keys, carry missing key fields forward, precompute casualty markers.
export function normalizeBattle(b) {
  b.startT = parseTime(b.start);
  b.endT = parseTime(b.end);
  b.sunriseT = b.sunrise == null ? null : parseTime(b.sunrise);
  b.sunsetT = b.sunset == null ? null : parseTime(b.sunset);
  b.lapse ??= Math.min(7200, (b.speed ?? 10) * 6); // clock rate for quiet stretches when time-lapse is on
  b.menPerDot ??= 10;
  for (const f of [...(b.features ?? []), ...(b.tints ?? [])]) { if (f.from != null) f.from = parseTime(f.from); if (f.until != null) f.until = parseTime(f.until); }
  for (const u of b.units) {
    let x = 0, y = 0, h = 0, strength = u.strength, state = 'line';
    u.keys = (u.keys ?? []).map(k => ({ ...k, t: parseTime(k.t) })).sort((p, q) => p.t - q.t);
    for (const k of u.keys) {
      x = k.x ?? x; y = k.y ?? y; h = k.h ?? h; strength = k.strength ?? strength; state = k.state ?? state;
      Object.assign(k, { x, y, h, strength, state, fire: k.fire ?? fireLevel(state) });
    }
    // A key's facing is reached as late as possible, just before that key: a line keeps firing at the enemy until it turns
    // to go. A unit marching off along its new facing turns first, then marches.
    for (let i = 0; i + 1 < u.keys.length; i++) {
      const a = u.keys[i], c = u.keys[i + 1], m = (Math.atan2(c.x - a.x, c.y - a.y) * 180) / Math.PI;
      a.turnFirst = (a.x !== c.x || a.y !== c.y) && angleGap(c.h, m) < angleGap(a.h, m);
    }
  }
  b.events = (b.events ?? []).map(e => ({ ...e, t: parseTime(e.t) })).sort((p, q) => p.t - q.t);
  for (const { keys: k } of b.units) { // each key's `run`, the key that began its state, and `turn`, the key that ends it
    for (let i = 0; i < k.length; i++) k[i].run = i && k[i].state === k[i - 1].state ? k[i - 1].run : k[i];
    for (let i = k.length - 1, turn = null; i >= 0; i--) { k[i].turn = turn; if (k[i].run === k[i]) turn = k[i]; }
  }
  planAir(b);
  b.active = activeSpans(b);
  for (const u of b.units) planForms(b, u.keys);
  b.fallen = fallenMarkers(b);
  return b;
}

const BUSY = new Set(['skirmish', 'firing', 'charge', 'retreat', 'rout']);
// Stretches of battle time when something moves, fights, or appears, merged, with `lead` seconds in front
// so the time-lapse slows down before it happens. Guns or ships firing alone do not count: a siege
// bombardment runs for days.
function activeSpans(b, lead = 90) {
  const raw = [];
  for (const u of b.units) {
    const k = u.keys, busy = s => BUSY.has(s) && u.type !== 'artillery' && u.type !== 'ship';
    for (let i = 0; i + 1 < k.length; i++) {
      const a = k[i], c = k[i + 1];
      if (a.state === 'hidden') { if (c.state !== 'hidden') raw.push([c.t, c.t + 60]); continue; }
      if (a.x !== c.x || a.y !== c.y || a.h !== c.h || busy(a.state)) raw.push([a.t, c.t]);
    }
    if (k.length && busy(k[k.length - 1].state)) raw.push([k[k.length - 1].t, b.endT]);
  }
  for (const f of [...(b.features ?? []), ...(b.tints ?? [])]) { if (f.from != null) raw.push([f.from, f.from + 300]); if (f.until != null) raw.push([f.until, f.until + 300]); }
  for (const f of b.features ?? []) { const P = PLANS.get(f); if (P?.men || P?.waders) raw.push([P.t0, P.end]); }
  raw.sort((p, q) => p[0] - q[0]);
  const out = [];
  for (const [s, e] of raw) {
    const st = s - lead, last = out[out.length - 1];
    if (last && st <= last[1]) last[1] = Math.max(last[1], e); else out.push([st, e]);
  }
  return out;
}

// [busy, until]: whether t is inside an active span, and when that answer changes (Infinity after the last).
export function activity(b, t) {
  for (const [s, e] of b.active) { if (t < s) return [false, s]; if (t < e) return [true, e]; }
  return [false, Infinity];
}

// One playback step: dt real seconds at this speed, hurrying through quiet stretches when time-lapse is on but never
// past the start of the next action. Returns [new battle time, lapsing].
export function advance(b, t, dt, speed, lapse) {
  const [busy, until] = activity(b, t), lapsing = lapse && !busy && b.lapse > speed;
  let n = t + dt * (lapsing ? b.lapse : speed);
  if (lapsing && n > until) n = until;
  return [Math.min(n, b.endT), lapsing];
}
// How many battle seconds the clock will cover in the next `secs` real seconds of play: Follow looks that far ahead.
// It walks the same quiet and busy stretches advance() does, so it never jumps when the time-lapse cuts in or out.
export function lookAhead(b, t, speed, lapse, secs = 4) {
  let n = t;
  while (secs > 0 && n < b.endT) {
    const [busy, until] = activity(b, n), rate = lapse && !busy && b.lapse > speed ? b.lapse : speed, span = Math.min(until, b.endT) - n;
    if (rate * secs <= span) return n + rate * secs - t;
    secs -= span / rate; n += span;
  }
  return n - t + speed * secs;
}
export const defaultSpeed = b => (SPEEDS.includes(b.speed) ? b.speed : 10);

// Real seconds to play the whole battle as it opens: default speed, chapter speeds, Follow and Time-lapse on.
export function playTime(b, dt = 1 / 30) {
  let t = b.startT, cur, speed = defaultSpeed(b), secs = 0;
  while (t < b.endT) {
    const ev = eventAt(b, t);
    if (ev !== cur) { cur = ev; speed = ev?.speed ?? defaultSpeed(b); }
    [t] = advance(b, t, dt, speed, true);
    secs += dt;
  }
  return Math.round(secs);
}
// Real seconds each chapter lasts on screen, played the same way with no hold for a line, up to battle time `until`.
export function chapterSeconds(b, dt = 1 / 30, until = b.endT) {
  const out = b.events.map(() => 0);
  let t = b.startT, cur, speed = defaultSpeed(b);
  while (t < Math.min(until, b.endT)) {
    const ev = eventAt(b, t);
    if (ev !== cur) { cur = ev; speed = ev?.speed ?? defaultSpeed(b); }
    [t] = advance(b, t, dt, speed, true);
    if (ev) out[b.events.indexOf(ev)] += dt;
  }
  return out;
}

// ---------- the caption strip ----------

// Which page of a chapter's story shows at battle time t. The chapter's playing time, counted as playTime counts it
// (1/30 s steps of advance() at the chapter's speed, Time-lapse on), is shared among its pages by `weights`, their
// character counts. 0 at the chapter's start, the last page just before the next chapter, never falling as t rises.
// The viewer's own speed and switches do not change it: the page depends on the battle time alone.
export function captionPage(b, ev, t, weights) {
  const starts = pageStarts(b, ev, weights);
  let i = 0;
  while (i < starts.length && t >= starts[i]) i++;
  return i;
}

// The battle times at which pages 1..n-1 begin, worked out once per chapter and weights. The step grid starts at the
// chapter's start, so a chapter's pages do not depend on the chapters before it.
const STARTS = new WeakMap(); // ev -> { weights, key, starts }
export function pageStarts(b, ev, weights) {
  let m = STARTS.get(ev);
  if (m?.weights !== weights) { // a new array with the same counts reuses the work
    const key = weights.join(',');
    STARTS.set(ev, (m = { weights, key, starts: m?.key === key ? m.starts : startsOf(b, ev, weights) }));
  }
  return m.starts;
}
function startsOf(b, ev, weights, dt = 1 / 30) {
  const next = b.events[b.events.indexOf(ev) + 1], end = Math.min(b.endT, next?.t ?? b.endT), speed = ev.speed ?? defaultSpeed(b);
  if (weights.length < 2 || !(end > ev.t)) return [];
  const xs = [ev.t]; // the battle time after each step
  while (xs[xs.length - 1] < end) xs.push(advance(b, xs[xs.length - 1], dt, speed, true)[0]);
  const n = xs.length - 1, steps = n - 1 + (end - xs[n - 1]) / (xs[n] - xs[n - 1]); // the chapter's length in steps, to `end`
  const total = weights.reduce((a, w) => a + w, 0), out = [];
  let acc = 0;
  for (let k = 0; k + 1 < weights.length; k++) {
    acc += weights[k];
    const r = (steps * acc) / total, s = Math.floor(r); // 0 < r < steps, so the start lies before `end`
    out.push(xs[s] + (xs[s + 1] - xs[s]) * (r - s));
  }
  return out;
}

// A story cut into sentences. A full stop, ! or ? ends one only before a capital, a digit or an opening quote, and never
// after a single capital ("S. D. Lee"), a dotted initialism ("U.S.", "p.m.") or a rank or title ("Brig. Gen."); an
// ellipsis never ends one. A missed break only makes a page longer, so the rules err that way.
const ABBR = new Set(['Gen', 'Brig', 'Maj', 'Lt', 'Col', 'Capt', 'Sgt', 'Cpl', 'Pvt', 'Adm', 'Cdr', 'Gov', 'Pres', 'Sen', 'Hon', 'Rev', 'Dr',
  'Mr', 'Mrs', 'Messrs', 'St', 'Ft', 'Mt', 'No', 'Co', 'Jr', 'Sr', 'Bn', 'Regt', 'Div', 'Bde', 'Bty', 'vs', 'c']);
export function sentences(text) {
  const out = [], re = /([.!?]+)(['’”")\]]*)\s+(?=['‘“"(]?[A-Z0-9])/g;
  let from = 0, m;
  while ((m = re.exec(text))) {
    const word = text.slice(from, m.index).match(/(\S*)$/)[1].replace(/^[^A-Za-z0-9]+/, '');
    if (m[1].length > 1 || (m[1] === '.' && (/^[A-Z]$/.test(word) || /^(?:[A-Za-z]\.)+[A-Za-z]$/.test(word) || ABBR.has(word)))) continue;
    out.push(text.slice(from, m.index + m[0].trimEnd().length)); from = re.lastIndex;
  }
  if (from < text.length) out.push(text.slice(from).trim());
  return out.filter(Boolean);
}

// Whole sentences per page, as many as `fits` allows. A sentence that does not fit alone breaks after its semicolons;
// a clause that still does not fit keeps a page to itself (the strip grows, nothing is clipped). A page under `min`
// characters then joins a neighbour when the pair fits, or takes the last sentence of the page before.
export function paginate(text, fits, min = 25) {
  const units = sentences(text).flatMap(s => (fits(s) ? [s] : s.split(/(?<=;)\s+/))), say = p => p.join(' '), pages = [];
  for (const u of units) { const p = pages.at(-1); if (p && fits(say([...p, u]))) p.push(u); else pages.push([u]); }
  for (let j = 0; j < pages.length && pages.length > 1; j++) {
    const p = pages[j], prev = pages[j - 1], next = pages[j + 1];
    if (say(p).length >= min) continue;
    if (prev && fits(say([...prev, ...p]))) { prev.push(...p); pages.splice(j--, 1); }
    else if (next && fits(say([...p, ...next]))) { next.unshift(...p); pages.splice(j--, 1); }
    else if (prev?.length > 1 && say(prev.slice(0, -1)).length >= min && fits(say([prev.at(-1), ...p]))) p.unshift(prev.pop());
  }
  return pages.map(say);
}

// The unit names in a battle's stories (docs/adr/0019-story-unit-links.md). Returns a function that cuts a story into
// segments: a plain string, or { text, units } where a unit's `short` stands as a whole word, with every unit of that
// name in data order. Case counts, and the longest name wins. A name under 4 characters is never matched: "7th" would
// match inside "7th U.S. Infantry".
export function storyLinks(b) {
  const byName = Map.groupBy(b.units.filter(u => u.short?.length >= 4), u => u.short);
  const names = [...byName.keys()].sort((p, q) => q.length - p.length).map(s => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'));
  const re = names.length ? new RegExp(`(?<!\\w)(?:${names.join('|')})(?!\\w)`, 'g') : null;
  return text => {
    const out = [];
    let from = 0;
    for (const m of re ? text.matchAll(re) : []) {
      if (m.index > from) out.push(text.slice(from, m.index));
      out.push({ text: m[0], units: byName.get(m[0]) }); from = m.index + m[0].length;
    }
    if (from < text.length) out.push(text.slice(from));
    return out;
  };
}
// The unit a name stands for now: of those on the field (`pose` set), the nearest to the chapter's focus `at`, or the
// first when the chapter has none. Null when none is on the field.
export function linkTarget(units, at) {
  let best = null, bd = Infinity;
  for (const u of units) {
    if (!u.pose) continue;
    const d = at ? Math.hypot(u.pose.x - at[0], u.pose.y - at[1]) : 0;
    if (d < bd) { best = u; bd = d; }
  }
  return best;
}

// The time of day for the chapter list and the tick tip when a skin has no `time` hook: "6:30 AM", "8 AM".
export function timeOfDay(t) {
  const { h, m } = clockParts(t);
  return `${h % 12 || 12}${m ? `:${String(m).padStart(2, '0')}` : ''} ${h < 12 ? 'AM' : 'PM'}`;
}

// The index of the x in xs nearest to x, or -1 when none lies within `within`.
export function nearest(xs, x, within) {
  let best = -1, d = within;
  xs.forEach((v, i) => { if (Math.abs(v - x) <= d) { best = i; d = Math.abs(v - x); } });
  return best;
}

const TURN = 50; // battle seconds a formation takes to wheel to a new facing, at the start or end of a segment (see turnFirst)
const DEPLOY = 60; // battle seconds a formation takes to change shape, at the least
const BROKEN = new Set(['rout', 'surrender']);
const smooth01 = x => x * x * (3 - 2 * x);
// When each change of formation runs. A formation is complete at the key that records it, so the change runs before
// that key, from `formAt`; a unit breaks at its key, never before, so that change runs after it, to `until`, from the
// formation it `broke` from. Either takes DEPLOY battle seconds, or three real seconds at the rate the clock then runs
// if that is longer, so it reads at any speed; neither reaches past the keys that hold the unit in one state.
function planForms(b, k) {
  for (let i = 1; i < k.length; i++) {
    const c = k[i], was = k[i - 1].run;
    if (c.run !== c || c.state === 'hidden' || was.state === 'hidden') continue;
    const rate = activity(b, c.t - 1)[0] ? eventAt(b, c.t - 1)?.speed ?? defaultSpeed(b) : Math.max(b.lapse, defaultSpeed(b)), dep = Math.max(DEPLOY, 3 * rate);
    if (BROKEN.has(c.state)) { c.broke = was.state; c.until = Math.min(c.t + dep, c.turn?.t ?? Infinity); }
    else c.formAt = Math.max(was.until ?? was.t, c.t - dep);
  }
}
// Pose of a unit at battle time t, or null while hidden. State is a step function of the previous key. While the unit
// changes formation (planForms) the pose also carries `from`, `to` and `f`: the two states and how far it is between them.
export function unitAt(u, t) {
  const k = u.keys;
  if (!k.length || t < k[0].t) return null;
  let i = k.length - 1;
  while (i > 0 && k[i].t > t) i--;
  const a = k[i], c = k[i + 1];
  if (a.state === 'hidden') return null;
  const r = a.run, n = a.turn;
  const form = r.broke && t < r.until ? { from: r.broke, to: a.state, f: smooth01((t - r.t) / (r.until - r.t)) }
    : n?.formAt < t ? { from: a.state, to: n.state, f: smooth01((t - n.formAt) / (n.t - n.formAt)) } : null;
  if (!c || c.t <= a.t) return { x: a.x, y: a.y, h: a.h, strength: a.strength, state: a.state, fire: a.fire, moving: false, ...form };
  const f = (t - a.t) / (c.t - a.t), span = Math.min(c.t - a.t, TURN);
  const g = Math.min(1, Math.max(0, (a.turnFirst ? t - a.t : t - c.t + span) / span));
  return { x: lerp(a.x, c.x, f), y: lerp(a.y, c.y, f), h: lerpAngle(a.h, c.h, g * g * (3 - 2 * g)), strength: lerp(a.strength, c.strength, f), state: a.state, fire: a.fire,
    moving: a.x !== c.x || a.y !== c.y, ...form };
}

const grow = (bx, x0, y0, x1, y1) => (bx ? { x0: Math.min(bx.x0, x0), y0: Math.min(bx.y0, y0), x1: Math.max(bx.x1, x1), y1: Math.max(bx.y1, y1) } : { x0, y0, x1, y1 });
const focusBox = (b, ev) => { const r = (ev.view ?? b.extent * 0.6) / 2; return { x0: ev.at[0] - r, y0: ev.at[1] - r, x1: ev.at[0] + r, y1: ev.at[1] + r }; };
// World box {x0,y0,x1,y1} for the camera at t: the chapter's focus, sliding toward the next chapter's over the last `ahead`
// seconds before it, joined by every nearby unit that moves or fights at any time in the next `ahead` seconds, so marching columns
// stay in frame and the camera is already looking where they are going. Nearby is within half a focus width of the focus:
// the fight on another part of the field is another chapter's story. Null when there is nothing to frame. The focus
// stops at the map's edge (nothing happens off the sheet), and rides on the box as `core`: what Follow keeps clear of
// the panels when the whole box will not fit (followAim).
export function actionBox(b, t, ahead, pad = 30) {
  const ev = eventAt(b, t), nx = b.events.find(e => e.t > t && e.at);
  let fb = ev?.at ? focusBox(b, ev) : null;
  if (nx && nx.t - t < ahead) {
    const f = 1 - (nx.t - t) / ahead, nb = focusBox(b, nx);
    fb = fb ? { x0: lerp(fb.x0, nb.x0, f), y0: lerp(fb.y0, nb.y0, f), x1: lerp(fb.x1, nb.x1, f), y1: lerp(fb.y1, nb.y1, f) } : nb;
  }
  const e = b.extent / 2, on = v => Math.max(-e, Math.min(e, v));
  if (fb) fb = { x0: on(fb.x0), y0: on(fb.y0), x1: on(fb.x1), y1: on(fb.y1) };
  const reach = fb ? Math.max(fb.x1 - fb.x0, fb.y1 - fb.y0) / 2 : Infinity;
  let bx = fb;
  // Every stretch between two keys that overlaps the look-ahead, at the two ends of the overlap: a unit moves in a
  // straight line between keys, so the ends bound it, and no unit drops out of frame between samples.
  const until = t + ahead, pose = { x: 0, y: 0, strength: 0, state: '' };
  for (const u of b.units) for (let i = 0, k = u.keys; i < k.length && k[i].t <= until; i++) {
    const a = k[i], c = k[i + 1], end = c?.t ?? Infinity;
    if (end < t || a.state === 'hidden' || !((c && (a.x !== c.x || a.y !== c.y)) || BUSY.has(a.state))) continue;
    for (const at of [Math.max(t, a.t), Math.min(until, end)]) {
      const f = c && c.t > a.t ? (at - a.t) / (c.t - a.t) : 0;
      pose.x = c ? lerp(a.x, c.x, f) : a.x; pose.y = c ? lerp(a.y, c.y, f) : a.y; pose.strength = c ? lerp(a.strength, c.strength, f) : a.strength; pose.state = a.state;
      if (fb && Math.max(fb.x0 - pose.x, pose.x - fb.x1, fb.y0 - pose.y, pose.y - fb.y1) > reach) continue;
      const { F, ranks, rankD } = shape(u, pose, b.menPerDot), r = Math.max(F / 2, ranks * rankD);
      bx = grow(bx, pose.x - r, pose.y - r, pose.x + r, pose.y + r);
    }
  }
  return bx && { x0: bx.x0 - pad, y0: bx.y0 - pad, x1: bx.x1 + pad, y1: bx.y1 + pad, core: fb };
}

// Where Follow aims, { x, y, zoom }: the action box `bx` fitted into the clear rect `s` ({ l, t, r, b } in window pixels)
// of a W × H window. Along an axis where the box will not fit, the chapter's focus `core` (actionBox) is kept in the
// clear rect if it fits there, so a panel never covers it; the box's outskirts are what get cropped.
export function followAim(b, bx, s, W, H, core = bx.core) {
  const fit = Math.min((s.r - s.l) / (bx.x1 - bx.x0), (s.b - s.t) / (bx.y1 - bx.y0));
  // Never wider than the map filling the window: a box too big for that crops its outskirts rather than showing bare edges.
  const tz = Math.min(12, Math.max(Math.max(W, H) / b.extent, fit)), h = b.extent / 2;
  // Box centred in the clear rect, then slid, while it still fits there, to where the map fills the whole window.
  // A box that fits keeps to the clear rect, edge or not. A box too big for it keeps its focus there if that fits, then
  // gives way to the map filling the window, so the focus never shows bare paper beside it.
  const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v));
  const aim = (c, [lo, hi], [clo, chi], vlo, vhi) => {
    if (lo > hi) return clamp(clo <= chi ? clamp(c, clo, chi) : c, vlo, vhi);
    const a = Math.max(lo, vlo), d = Math.min(hi, vhi);
    return a <= d ? clamp(c, a, d) : clamp((vlo + vhi) / 2, lo, hi);
  };
  // The camera positions that hold [x0, x1] or [y0, y1] of a box inside the clear rect: empty (lo > hi) when it is too big.
  const holdX = q => (q ? [q.x1 - (s.r - W / 2) / tz, q.x0 + (W / 2 - s.l) / tz] : [1, 0]);
  const holdY = q => (q ? [q.y1 - (H / 2 - s.t) / tz, q.y0 + (s.b - H / 2) / tz] : [1, 0]);
  return {
    x: aim((bx.x0 + bx.x1) / 2 - ((s.l + s.r) / 2 - W / 2) / tz, holdX(bx), holdX(core), -h + W / 2 / tz, h - W / 2 / tz),
    y: aim((bx.y0 + bx.y1) / 2 + ((s.t + s.b) / 2 - H / 2) / tz, holdY(bx), holdY(core), -h + H / 2 / tz, h - H / 2 / tz),
    zoom: tz,
  };
}

// The box Follow frames at t: the action box with a margin round it, held still while the action stays inside. It is
// framed afresh when the action pokes out, or once the action has filled less than LOOSE of it for SETTLE real seconds,
// so a unit that comes and goes at the edge, or a look-ahead that shortens for a moment, never moves the camera.
// `state` is the camera's own memory between frames, {} to start; `state.core` is the focus to keep clear (followAim).
const MARGIN = 0.15, LOOSE = 0.55, SETTLE = 4;
export function followBox(state, b, t, ahead, dt) {
  const a = actionBox(b, t, ahead), h = state.box;
  if (!a) return null;
  state.core = a.core; // the focus as it is now, for followAim, while the box itself is held
  const w = a.x1 - a.x0, d = a.y1 - a.y0, inside = h && a.x0 >= h.x0 && a.y0 >= h.y0 && a.x1 <= h.x1 && a.y1 <= h.y1;
  state.slack = inside && Math.max(w / (h.x1 - h.x0), d / (h.y1 - h.y0)) < LOOSE ? (state.slack ?? 0) + dt : 0;
  if (!inside || state.slack >= SETTLE) {
    const m = MARGIN * Math.max(w, d);
    state.box = { x0: a.x0 - m, y0: a.y0 - m, x1: a.x1 + m, y1: a.y1 + m }; state.slack = 0;
  }
  return state.box;
}
// Move the camera toward an aim over dt real seconds, as a critically damped spring: it gathers speed and sheds it, so a
// new aim never jerks the view. The speed lives in `state` beside the held box. `stiff` is how hard the spring pulls:
// Follow's SPRING, or more for a move the viewer asked for.
const SPRING = 2.2;
export function easeCam(state, cam, aim, dt, stiff = SPRING) {
  const v = (state.v ??= { x: 0, y: 0, zoom: 0 }), e = Math.exp(-stiff * dt);
  const go = (at, to, k) => { const off = at - to, tmp = (v[k] + stiff * off) * dt; v[k] = (v[k] - stiff * tmp) * e; return to + (off + tmp) * e; };
  cam.x = go(cam.x, aim.x, 'x'); cam.y = go(cam.y, aim.y, 'y');
  cam.zoom = Math.exp(go(Math.log(cam.zoom), Math.log(aim.zoom), 'zoom'));
}

// An armor unit's strength counts vehicles and a ship unit's ships, not men: a dot for each and a casualty marker for
// each one lost.
export const perDot = (u, mpd) => (u.type === 'armor' || u.type === 'ship' ? 1 : mpd);
// A ship's length in metres; its beam is an eighth of it.
export const shipLength = u => u.length ?? 100;

// One state's footprint: dot count, ranks, frontage (m), rank depth (m), and `files`, the dots across the front. Files
// are ~0.7 m for foot, 1 m for horse; tanks keep about 50 m apart in line and 30 m nose to tail on a road. A formation
// that is `deep` keeps its files and grows or shrinks by the rank; any other keeps its ranks and changes by the file,
// where `files` follows the strength without rounding, so a line that loses men closes up smoothly. Ships keep in line
// ahead whatever their state, a beam wide, each a hull's length and four tenths of one astern of the ship before.
function footprint(u, s, men, mpd) {
  const nd = Math.max(1, Math.ceil(men / mpd)), n = Math.max(1, men / mpd);
  if (u.type === 'artillery') return { nd, ranks: 2, F: (u.guns ?? 1) * 14, rankD: 4, files: Math.max(1, n / 2) };
  if (u.type === 'ship') return { nd, ranks: nd, F: shipLength(u) / 8, rankD: shipLength(u) * 1.4, files: 1, deep: true };
  if (u.type === 'armor') {
    if (s === 'column') return { nd, ranks: nd, F: 4, rankD: 30, files: 1, deep: true };
    if (s === 'rout') return { nd, ranks: Math.ceil(nd / 3), F: n * 40, rankD: 40, files: 3, deep: true };
    return { nd, ranks: 1, F: Math.max(10, n * 50), rankD: 30, files: n };
  }
  if (s === 'column') return { nd, ranks: Math.ceil(nd / 4), F: 8, rankD: Math.max(1.5, mpd * 0.5), files: 4, deep: true };
  if (s === 'rout') return { nd, ranks: Math.ceil(nd / 6), F: Math.max(10, men * 0.25), rankD: 6, files: 6, deep: true };
  if (s === 'skirmish') return { nd, ranks: 1, F: Math.max(10, men * 2.5), rankD: 3, files: n };
  if (u.loose) return { nd, ranks: 1, F: Math.max(10, men * 1.5), rankD: 3, files: n }; // open order, as backwoods riflemen fought
  const cav = u.type === 'cavalry', r = u.ranks ?? 2;
  return { nd, ranks: r, F: Math.max(4, (men / r) * (cav ? 1.0 : 0.7)), rankD: cav ? 3 : 2, files: Math.max(1, n / r) };
}

// A unit's footprint at a pose: its state's, or part way between two while it changes formation.
export function shape(u, pose, mpd) {
  const men = Math.max(0, pose.strength), to = footprint(u, pose.to ?? pose.state, men, perDot(u, mpd));
  if (pose.from == null) return to;
  const o = footprint(u, pose.from, men, perDot(u, mpd));
  return { nd: to.nd, ranks: to.ranks, F: lerp(o.F, to.F, pose.f), rankD: lerp(o.ranks * o.rankD, to.ranks * to.rankD, pose.f) / to.ranks };
}

// How far a state scatters its dots (m). Stable per unit: the same dot always gets the same share of it.
const scatter = (u, s) => (s !== 'column' && (u.loose ? 3 : u.type === 'armor' ? 6 : 0)) || ({ rout: 8, skirmish: 2, charge: 1, retreat: 0.8 }[s] ?? 0.3);

// Dot positions [x0,y0,x1,y1,...] in world metres. Pose is the centre of the front rank. Each dot keeps its place as the
// unit loses men, and walks from its place in one formation to its place in the next while the unit changes.
export function dots(u, pose, mpd, out = []) {
  const men = Math.max(0, pose.strength), m = perDot(u, mpd), to = footprint(u, pose.to ?? pose.state, men, m), o = pose.from == null ? null : footprint(u, pose.from, men, m);
  const jt = scatter(u, pose.to ?? pose.state), jo = o && scatter(u, pose.from), f = pose.f;
  const rad = (pose.h * Math.PI) / 180, dx = Math.sin(rad), dy = Math.cos(rad), rnd = mulberry32(hash(u.id));
  // The last file of a line holds the odd men: it closes on the file beside it and never stands outside the frontage.
  const across = (s, i) => Math.min(s.F / 2, ((s.deep ? i % s.files : Math.floor(i / s.ranks)) - (s.files - 1) / 2) * (s.F / s.files));
  const back = (s, i) => -(s.deep ? Math.floor(i / s.files) : i % s.ranks) * s.rankD;
  for (let i = 0; i < to.nd; i++) {
    const ru = (rnd() - 0.5) * 2, rv = (rnd() - 0.5) * 2;
    let uu = across(to, i) + ru * jt, vv = back(to, i) + rv * jt;
    if (o) { uu = lerp(across(o, i) + ru * jo, uu, f); vv = lerp(back(o, i) + rv * jo, vv, f); }
    out.push(pose.x + uu * dy + vv * dx, pose.y - uu * dx + vv * dy);
  }
  return out;
}

// Casualty markers for the whole battle, sorted by time: one per menPerDot men (or per vehicle) lost between keys.
export function fallenMarkers(b) {
  const out = [], mpd = b.menPerDot;
  for (const u of b.units) {
    const rnd = mulberry32(hash(u.id) ^ 0x9e3779b9);
    for (let i = 0; i + 1 < u.keys.length; i++) {
      const a = u.keys[i], c = u.keys[i + 1];
      const m = perDot(u, mpd), n = Math.floor(a.strength / m) - Math.floor(c.strength / m);
      for (let j = 0; j < n; j++) {
        const t = a.t + rnd() * Math.max(1, c.t - a.t);
        const p = unitAt(u, t);
        if (!p) continue;
        const { F } = shape(u, p, mpd);
        const rad = (p.h * Math.PI) / 180, dx = Math.sin(rad), dy = Math.cos(rad);
        const uu = (rnd() - 0.5) * F, vv = 3 - rnd() * 8;
        out.push({ t, x: p.x + uu * dy + vv * dx, y: p.y - uu * dx + vv * dy, side: u.side });
      }
    }
  }
  out.push(...dropFallen(b));
  return out.sort((p, q) => p.t - q.t);
}

function dropFallen(b) {
  const out = [];
  for (const f of b.features ?? []) {
    const P = PLANS.get(f);
    if (P?.men) for (const g of P.groups) for (let i = g.i0; i < g.i1; i++) {
      const o = i * MAN.stride;
      if (P.men[o + MAN.lost]) out.push({ t: P.men[o + MAN.downAt], x: P.men[o + MAN.landX], y: P.men[o + MAN.landY], side: g.side });
    }
    if (P?.waders) for (const g of P.groups) for (let i = g.i0; i < g.i1; i++) {
      const o = i * WADER.stride;
      if (P.waders[o + WADER.lost]) out.push({ t: P.waders[o + WADER.shoreAt], x: P.waders[o + WADER.shoreX], y: P.waders[o + WADER.shoreY], side: g.side });
    }
  }
  return out;
}

// A drop is cosmetic: its units' keys alone say where and when each one has formed (docs/adr/0011-airborne-drops.md).
// Amphibious landings and naval gunfire follow the same pattern (docs/adr/0025-amphibious-assault.md).
const CANOPY_FALL_S = 90;
const GLIDER_APPROACH_M = 1500, GLIDER_APPROACH_MAX_S = 900;
const GLIDER_ROLL_M = 80, GLIDER_ROLL_S = 15;
const GLIDER_STOP_TO_EXIT_S = 30;
const GATHER_MIN_S = 90, GATHER_MAX_S = 240;
const WALK_M_PER_S = 1.2;
const DRIFT_DOWNWIND_M = 150, THROW_ALONG_TRACK_M = 60;
const STICK_LENGTH_M = 600;
const STREAM = { mPerRealS: 300, spacingM: 800, pastEdgeM: 600, reachM: 5000 };
const MAN = Object.freeze({ landX: 0, landY: 1, releaseX: 2, releaseY: 3, placeX: 4, placeY: 5, downAt: 6, setOffAt: 7, arriveAt: 8, formedAt: 9, lost: 10, stride: 11 });
const GLIDER = Object.freeze({ approachX: 0, approachY: 1, touchX: 2, touchY: 3, stopX: 4, stopY: 5, touchAt: 6, heading: 7, stride: 8 });
const CRAFT_SPEED_MPS = 2.5, WADE_M_PER_S = 0.6, LANDING_RUN_M = 1200;
const CRAFT = Object.freeze({ startX: 0, startY: 1, stopX: 2, stopY: 3, beachX: 4, beachY: 5, launchAt: 6, stopAt: 7, heading: 8, cant: 9, hung: 10, stride: 11 });
const WADER = Object.freeze({ startX: 0, startY: 1, shoreX: 2, shoreY: 3, placeX: 4, placeY: 5, exitAt: 6, shoreAt: 7, arriveAt: 8, formedAt: 9, lost: 10, hung: 11, stride: 12 });
const SALVO_PERIOD_S = 1.1, BURST_LIFE_S = 1.15, SALVO_STAGGER_S = 0.12, SALVO_SHELLS = 3, MAX_BURSTS = 48;
const PLANS = new WeakMap();

const inZone = (z, x, y) => {
  let c = false;
  for (let i = 0, j = z.length - 1; i < z.length; j = i++) { const [xi, yi] = z[i], [xj, yj] = z[j]; if (yi > y !== yj > y && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) c = !c; }
  return c;
};
// Earliest fraction s in [0, 1] where directed segment (sx, sy) -> (bx, by) enters polygon z, or null if it misses.
function firstReefHit(sx, sy, bx, by, z) {
  if (inZone(z, sx, sy)) return 0;
  const rx = bx - sx, ry = by - sy;
  let best = Infinity;
  for (let i = 0, n = z.length; i < n; i++) {
    const [ax, ay] = z[i], [cx, cy] = z[(i + 1) % n], ex = cx - ax, ey = cy - ay, den = rx * ey - ry * ex;
    if (Math.abs(den) < 1e-9) continue;
    const qx = ax - sx, qy = ay - sy, s = (qx * ey - qy * ex) / den, u = (qx * ry - qy * rx) / den;
    if (s >= 0 && s <= 1 && u >= 0 && u <= 1 && s < best) best = s;
  }
  return best <= 1 ? best : null;
}
const arrival = (setOffAt, formedAt, walkM, r) =>
  Math.max(setOffAt + 1, Math.min(formedAt, setOffAt + Math.max(walkM / WALK_M_PER_S, (formedAt - setOffAt) * (0.4 + 0.6 * r))));

function planAir(b) {
  const byId = new Map(b.units.map(u => [u.id, u])), taken = new Map(), half = b.extent / 2;
  const reefs = (b.features ?? []).filter(f => f.type === 'reef' && f.poly?.length >= 3);
  for (const f of b.features ?? []) {
    if (f.type === 'airstrike') f.air = [f.from, f.until];
    if (f.type === 'drop') planDrop(b, f, byId, taken, half);
    if (f.type === 'landing') planLanding(b, f, byId, taken, half, reefs);
    if (f.type === 'gunfire') planGunfire(b, f, byId, half);
  }
}

function planDrop(b, f, byId, taken, half) {
  const name = f.name ?? '', P = { problems: [] }, z = f.zone, para = f.kind === 'para', bad = s => P.problems.push(`drop ${name}${s}`);
  PLANS.set(f, P);
  if (!(z?.length >= 3)) bad(' needs a zone of three or more corners');
  else if (b.extent != null) for (const [x, y] of z) if (Math.abs(x) > half || Math.abs(y) > half) bad(`: zone corner off map (${x}, ${y})`);
  if (!para && f.kind !== 'glider') bad(': kind must be para or glider');
  if (!(f.from < f.until)) bad(' needs from before until');
  if (!(f.craft >= 1)) bad(' needs craft');
  if (P.problems.length) return;

  const groups = [];
  for (const id of f.units ?? []) {
    const u = byId.get(id);
    if (!u) { bad(`: no unit ${id}`); continue; }
    if (taken.has(id)) { bad(`: ${id} is already in ${taken.get(id)}`); continue; }
    taken.set(id, `drop ${name}`);
    const k = u.keys, at = k.findLastIndex(q => q.t <= f.from), ri = k.findIndex(q => q.t > f.from && q.state !== 'hidden');
    if (at >= 0 && k[at].state !== 'hidden') { bad(`: ${id} is on the map when the drop starts`); continue; }
    if (ri < 0) { bad(`: ${id} never forms up`); continue; }
    if (k[ri].t < f.until) { bad(`: ${id} forms up at ${fmtTime(k[ri].t)}, before the last of the drop is down at ${fmtTime(f.until)}`); continue; }
    const pose = unitAt(u, k[ri].t), m = perDot(u, b.menPerDot), dot = dots(u, pose, b.menPerDot);
    const lost = Math.max(0, Math.floor((ri ? k[ri - 1].strength : u.strength) / m) - Math.floor(pose.strength / m));
    groups.push({ side: u.side, tu: k[ri].t, dot, lost, n: dot.length / 2 + lost, i0: 0, i1: 0 });
  }

  const h = ((f.h ?? 0) * Math.PI) / 180, alongX = Math.sin(h), alongY = Math.cos(h), acrossX = alongY, acrossY = -alongX;
  const ox = z.reduce((s, p) => s + p[0], 0) / z.length, oy = z.reduce((s, p) => s + p[1], 0) / z.length;
  let aLo = Infinity, aHi = -Infinity, cLo = Infinity, cHi = -Infinity, x0 = Infinity, x1 = -Infinity, y0 = Infinity, y1 = -Infinity;
  for (const [x, y] of z) {
    const a = (x - ox) * alongX + (y - oy) * alongY, c = (x - ox) * acrossX + (y - oy) * acrossY;
    aLo = Math.min(aLo, a); aHi = Math.max(aHi, a); cLo = Math.min(cLo, c); cHi = Math.max(cHi, c);
    x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y);
  }
  const rnd = mulberry32(hash(`${name}|${f.from}`)), wl = Math.hypot(b.wind?.x ?? 0, b.wind?.y ?? 0), wx = wl && b.wind.x / wl, wy = wl && b.wind.y / wl;
  const pointInZone = propose => {
    for (let i = 0; i < 64; i++) { const p = i < 32 ? propose() : [x0 + rnd() * (x1 - x0), y0 + rnd() * (y1 - y0)]; if (inZone(z, p[0], p[1])) return p; }
    return [ox, oy];
  };
  const edge = s => { let d = Infinity; for (const [o, u] of [[ox, alongX * s], [oy, alongY * s]]) if (u) d = Math.min(d, ((u > 0 ? half : -half) - o) / u); return Math.min(d + STREAM.pastEdgeM, STREAM.reachM); };
  const back = edge(-1), track = back + edge(1), vics = Math.ceil(track / STREAM.spacingM);
  const nl = Math.max(1, Math.min(f.craft, Math.round((cHi - cLo) / 120))), lanes = Float64Array.from({ length: nl }, (_, i) => 0.8 * (cLo + ((cHi - cLo) * (i + 0.5)) / nl));
  const K = para ? 0 : f.craft, gl = new Float64Array(K * GLIDER.stride);
  for (let g = 0; g < K; g++) {
    const tk = f.from + ((g + rnd()) / K) * (f.until - f.from), [lx, ly] = pointInZone(() => [x0 + rnd() * (x1 - x0), y0 + rnd() * (y1 - y0)]);
    const gh = h + (rnd() - 0.5) * 0.7, gx = Math.sin(gh), gy = Math.cos(gh), side = (rnd() - 0.5) * 200, o = g * GLIDER.stride;
    gl[o + GLIDER.approachX] = lx - gx * GLIDER_APPROACH_M + acrossX * side; gl[o + GLIDER.approachY] = ly - gy * GLIDER_APPROACH_M + acrossY * side;
    gl[o + GLIDER.touchX] = lx; gl[o + GLIDER.touchY] = ly;
    gl[o + GLIDER.stopX] = lx + gx * GLIDER_ROLL_M; gl[o + GLIDER.stopY] = ly + gy * GLIDER_ROLL_M;
    gl[o + GLIDER.touchAt] = tk; gl[o + GLIDER.heading] = (gh * 180) / Math.PI;
  }
  const len = Math.min(STICK_LENGTH_M, aHi - aLo), sticks = Float64Array.from({ length: para ? f.craft : 0 }, () => aLo + rnd() * (aHi - aLo - len));
  const N = groups.reduce((s, g) => s + g.n, 0), men = new Float64Array(N * MAN.stride);
  let s = 0;
  for (const g of groups) {
    g.i0 = s;
    for (let j = 0, d = 0; j < g.n; j++, s++) {
      const slot = (s + rnd()) / N, lost = Math.floor(((j + 1) * g.lost) / g.n) > Math.floor((j * g.lost) / g.n);
      let lx, ly, rx, ry, tl;
      if (para) {
        const k = slot * f.craft, st = Math.floor(k), lane = lanes[st % nl] + (rnd() - 0.5) * 50, a0 = sticks[st] + (k - st) * len + (rnd() - 0.5) * 40;
        let tries = 0;
        [lx, ly] = pointInZone(() => { const a = tries++ ? aLo + rnd() * (aHi - aLo) : a0; return [ox + alongX * a + acrossX * lane, oy + alongY * a + acrossY * lane]; });
        tl = f.from + slot * (f.until - f.from);
        rx = lx - wx * DRIFT_DOWNWIND_M - alongX * THROW_ALONG_TRACK_M; ry = ly - wy * DRIFT_DOWNWIND_M - alongY * THROW_ALONG_TRACK_M;
      } else {
        const o = Math.floor(slot * K) * GLIDER.stride;
        lx = rx = gl[o + GLIDER.stopX] + (rnd() - 0.5) * 30; ly = ry = gl[o + GLIDER.stopY] + (rnd() - 0.5) * 30;
        tl = gl[o + GLIDER.touchAt] + GLIDER_ROLL_S + GLIDER_STOP_TO_EXIT_S + rnd() * 60;
      }
      const dx = lost ? lx : g.dot[2 * d], dy = lost ? ly : g.dot[2 * d + 1];
      if (!lost) d++;
      const tg = Math.max(tl, Math.min(tl + GATHER_MIN_S + rnd() * (GATHER_MAX_S - GATHER_MIN_S), (tl + g.tu) / 2));
      const ta = arrival(tg, g.tu, Math.hypot(dx - lx, dy - ly), rnd()), o = s * MAN.stride;
      men[o + MAN.landX] = lx; men[o + MAN.landY] = ly; men[o + MAN.releaseX] = rx; men[o + MAN.releaseY] = ry;
      men[o + MAN.placeX] = dx; men[o + MAN.placeY] = dy;
      men[o + MAN.downAt] = tl; men[o + MAN.setOffAt] = tg; men[o + MAN.arriveAt] = ta; men[o + MAN.formedAt] = g.tu; men[o + MAN.lost] = +lost;
    }
    g.i1 = s;
  }
  // Transports still on their pass when the last man is down fly it out, at the speed the chapter then plays.
  const formed = Math.max(f.until, ...groups.map(g => g.tu)), end = Math.max(formed, f.until + (track / STREAM.mPerRealS) * (eventAt(b, f.until)?.speed ?? defaultSpeed(b)));
  Object.assign(P, { para, until: f.until, t0: f.from - (para ? CANOPY_FALL_S : GLIDER_APPROACH_MAX_S), formed, end, ox, oy, alongX, alongY, acrossX, acrossY, h: f.h ?? 0,
    back, track, vics, lanes, nl, gl, k: K, men, groups,
    out: { kind: f.kind, craft: new Float32Array(vics * 3), nCraft: 0, canopies: new Float32Array(N * 3), nCanopy: 0, chutes: new Float32Array(N * 2), nChute: 0,
      gliders: new Float32Array(K * 4), nGlider: 0, men: new Float32Array(N * 2), nMen: 0 } });
  f.air = [P.t0, end];
}

// An amphibious landing: LVTs (amtracs) or landing craft (boats) running in along `h` toward `zone`. Boats stop at any
// active `reef` polygon on their track and their men wade ashore; LVTs cross the reef to the beach.
function planLanding(b, f, byId, taken, half, reefs) {
  const name = f.name ?? '', P = { problems: [] }, z = f.zone, lvt = f.kind === 'lvt', bad = s => P.problems.push(`landing ${name}${s}`);
  PLANS.set(f, P);
  if (!(z?.length >= 3)) bad(' needs a zone of three or more corners');
  else if (b.extent != null) for (const [x, y] of z) if (Math.abs(x) > half || Math.abs(y) > half) bad(`: zone corner off map (${x}, ${y})`);
  if (!lvt && f.kind !== 'boat') bad(': kind must be lvt or boat');
  if (!(f.from < f.until)) bad(' needs from before until');
  if (!(Number.isInteger(f.craft) && f.craft >= 1)) bad(' needs craft');
  if (f.run != null && !(f.run > 0)) bad(': run must be positive');
  if (P.problems.length) return;

  const groups = [];
  for (const id of f.units ?? []) {
    const u = byId.get(id);
    if (!u) { bad(`: no unit ${id}`); continue; }
    if (u.type === 'ship') { bad(`: ship ${id} cannot land as troops`); continue; }
    if (taken.has(id)) { bad(`: ${id} is already in ${taken.get(id)}`); continue; }
    taken.set(id, `landing ${name}`);
    const k = u.keys, at = k.findLastIndex(q => q.t <= f.from), ri = k.findIndex(q => q.t > f.from && q.state !== 'hidden');
    if (at >= 0 && k[at].state !== 'hidden') { bad(`: ${id} is on the map when the landing starts`); continue; }
    if (ri < 0) { bad(`: ${id} never forms up`); continue; }
    if (k[ri].t < f.until) { bad(`: ${id} forms up at ${fmtTime(k[ri].t)}, before the landing ends at ${fmtTime(f.until)}`); continue; }
    const pose = unitAt(u, k[ri].t), m = perDot(u, b.menPerDot), dot = dots(u, pose, b.menPerDot);
    const lost = Math.max(0, Math.floor((ri ? k[ri - 1].strength : u.strength) / m) - Math.floor(pose.strength / m));
    groups.push({ side: u.side, tu: k[ri].t, dot, lost, n: dot.length / 2 + lost, i0: 0, i1: 0 });
  }

  const h = ((f.h ?? 0) * Math.PI) / 180, alongX = Math.sin(h), alongY = Math.cos(h), acrossX = alongY, acrossY = -alongX;
  const ox = z.reduce((s, p) => s + p[0], 0) / z.length, oy = z.reduce((s, p) => s + p[1], 0) / z.length;
  let aLo = Infinity, aHi = -Infinity, cLo = Infinity, cHi = -Infinity, x0 = Infinity, x1 = -Infinity, y0 = Infinity, y1 = -Infinity;
  for (const [x, y] of z) {
    const a = (x - ox) * alongX + (y - oy) * alongY, c = (x - ox) * acrossX + (y - oy) * acrossY;
    aLo = Math.min(aLo, a); aHi = Math.max(aHi, a); cLo = Math.min(cLo, c); cHi = Math.max(cHi, c);
    x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y);
  }
  const rnd = mulberry32(hash(`landing|${name}|${f.from}`));
  const pointInZone = propose => {
    for (let i = 0; i < 64; i++) { const p = i < 32 ? propose() : [x0 + rnd() * (x1 - x0), y0 + rnd() * (y1 - y0)]; if (inZone(z, p[0], p[1])) return p; }
    return [ox, oy];
  };
  const run = f.run ?? LANDING_RUN_M, span = f.until - f.from, runS = Math.min(run / CRAFT_SPEED_MPS, span * 0.85), stagger = span - runS;
  const stopsOnReef = f.reef ?? !lvt;
  const activeReefs = stopsOnReef ? reefs.filter(r => (r.from == null || r.from <= f.until) && (r.until == null || r.until > f.from)) : [];
  const K = f.craft, cr = new Float64Array(K * CRAFT.stride);
  // Shuffled launch order so a wave's craft do not launch left-to-right across the beach.
  const order = Array.from({ length: K }, (_, i) => i);
  for (let i = K - 1; i > 0; i--) { const j = Math.floor(rnd() * (i + 1)); [order[i], order[j]] = [order[j], order[i]]; }
  for (let g = 0; g < K; g++) {
    const lane = cLo + ((g + 0.25 + 0.5 * rnd()) / K) * (cHi - cLo);
    const [bx, by] = pointInZone(() => {
      const a = aLo + (0.08 + 0.35 * rnd()) * (aHi - aLo);
      return [ox + alongX * a + acrossX * lane, oy + alongY * a + acrossY * lane];
    });
    const drift = (rnd() - 0.5) * 30, sx = bx - alongX * run + acrossX * drift, sy = by - alongY * run + acrossY * drift;
    const segLen = Math.hypot(bx - sx, by - sy) || 1;
    let bestHit = null;
    for (const r of activeReefs) { const hit = firstReefHit(sx, sy, bx, by, r.poly); if (hit != null && (bestHit == null || hit < bestHit)) bestHit = hit; }
    const hung = bestHit != null ? 1 : 0;
    const stopF = hung ? Math.min(0.95, bestHit + (6 + rnd() * 18) / segLen) : 1;
    const ex = sx + (bx - sx) * stopF, ey = sy + (by - sy) * stopF;
    const slot = K > 1 ? order[g] / (K - 1) : 0, launchAt = f.from + slot * stagger;
    const stopAt = launchAt + Math.max(1, runS * stopF), hdg = (Math.atan2(bx - sx, by - sy) * 180) / Math.PI;
    const cant = (rnd() < 0.5 ? -1 : 1) * (14 + rnd() * 16), o = g * CRAFT.stride;
    cr[o + CRAFT.startX] = sx; cr[o + CRAFT.startY] = sy; cr[o + CRAFT.stopX] = ex; cr[o + CRAFT.stopY] = ey;
    cr[o + CRAFT.beachX] = bx; cr[o + CRAFT.beachY] = by; cr[o + CRAFT.launchAt] = launchAt; cr[o + CRAFT.stopAt] = stopAt;
    cr[o + CRAFT.heading] = (hdg + 360) % 360; cr[o + CRAFT.cant] = cant; cr[o + CRAFT.hung] = hung;
  }

  const N = groups.reduce((s, g) => s + g.n, 0), waders = new Float64Array(N * WADER.stride);
  let s = 0;
  for (const g of groups) {
    g.i0 = s;
    for (let j = 0, d = 0; j < g.n; j++, s++) {
      const lost = Math.floor(((j + 1) * g.lost) / g.n) > Math.floor((j * g.lost) / g.n);
      const ci = Math.floor(((s + rnd()) / Math.max(1, N)) * K) % K, co = ci * CRAFT.stride;
      const hung = cr[co + CRAFT.hung], stopAt = cr[co + CRAFT.stopAt];
      const sx = cr[co + CRAFT.stopX] + (rnd() - 0.5) * 16, sy = cr[co + CRAFT.stopY] + (rnd() - 0.5) * 16;
      const bx = cr[co + CRAFT.beachX] + (rnd() - 0.5) * 18, by = cr[co + CRAFT.beachY] + (rnd() - 0.5) * 18;
      const dx = lost ? bx : g.dot[2 * d], dy = lost ? by : g.dot[2 * d + 1];
      if (!lost) d++;
      const exitAt = Math.min(g.tu - 1, stopAt + 12 + rnd() * 28), avail = Math.max(1, g.tu - exitAt);
      let shoreX = bx, shoreY = by, shoreAt = exitAt, arriveAt = g.tu;
      if (hung) {
        const wadeM = Math.hypot(bx - sx, by - sy), walkM = Math.hypot(dx - bx, dy - by);
        const tWade = wadeM / (WADE_M_PER_S * (0.85 + 0.3 * rnd())), tWalk = walkM / WALK_M_PER_S;
        const scale = tWade + tWalk > avail ? avail / (tWade + tWalk) : 1;
        shoreAt = Math.min(g.tu, exitAt + Math.max(1, tWade * scale));
        arriveAt = Math.min(g.tu, Math.max(shoreAt + 1, shoreAt + Math.max(tWalk * scale, (g.tu - shoreAt) * (0.35 + 0.65 * rnd()))));
        if (lost) { // falls in the water between reef and beach
          const rf = 0.15 + 0.75 * rnd();
          shoreX = lerp(sx, bx, rf); shoreY = lerp(sy, by, rf); shoreAt = lerp(exitAt, shoreAt, rf); arriveAt = shoreAt;
        }
      } else {
        shoreX = sx; shoreY = sy; shoreAt = exitAt;
        arriveAt = lost ? exitAt : arrival(exitAt, g.tu, Math.hypot(dx - sx, dy - sy), rnd());
      }
      const o = s * WADER.stride;
      waders[o + WADER.startX] = sx; waders[o + WADER.startY] = sy; waders[o + WADER.shoreX] = shoreX; waders[o + WADER.shoreY] = shoreY;
      waders[o + WADER.placeX] = dx; waders[o + WADER.placeY] = dy; waders[o + WADER.exitAt] = exitAt; waders[o + WADER.shoreAt] = shoreAt;
      waders[o + WADER.arriveAt] = arriveAt; waders[o + WADER.formedAt] = g.tu; waders[o + WADER.lost] = +lost; waders[o + WADER.hung] = hung;
    }
    g.i1 = s;
  }
  const formed = Math.max(f.until, ...groups.map(g => g.tu));
  Object.assign(P, { kind: f.kind, t0: f.from, until: f.until, formed, end: formed, cr, k: K, waders, groups,
    out: { kind: f.kind, craft: new Float32Array(K * 4), nCraft: 0, men: new Float32Array(N * 3), nMen: 0 } });
  f.air = [P.t0, P.end];
}

// Naval gunfire: heavy shells from ships offshore bursting on a shore target (`at`+`spread` or `zone`) between `from` and `until`.
function planGunfire(b, f, byId, half) {
  const name = f.name ?? '', P = { problems: [] }, bad = s => P.problems.push(`gunfire ${name}${s}`);
  PLANS.set(f, P);
  if (!(f.from < f.until)) bad(' needs from before until');
  if (!f.at && !f.zone) bad(' needs at or zone');
  if (f.at && b.extent != null && (Math.abs(f.at[0]) > half || Math.abs(f.at[1]) > half)) bad(`: target off map (${f.at[0]}, ${f.at[1]})`);
  if (f.zone) {
    if (!(f.zone.length >= 3)) bad(' needs a zone of three or more corners');
    else if (b.extent != null) for (const [x, y] of f.zone) if (Math.abs(x) > half || Math.abs(y) > half) bad(`: zone corner off map (${x}, ${y})`);
  }
  if (f.spread != null && !(f.spread > 0)) bad(': spread must be positive');
  if (f.rate != null && !(f.rate > 0)) bad(': rate must be positive');
  let ship = null;
  if (f.ship != null) {
    ship = byId.get(f.ship);
    if (!ship || ship.type !== 'ship') bad(`: no ship ${f.ship}`);
  }
  if (P.problems.length) return;
  let ox, oy, x0 = Infinity, x1 = -Infinity, y0 = Infinity, y1 = -Infinity, spread = f.spread ?? 150;
  if (f.zone) {
    ox = f.zone.reduce((s, p) => s + p[0], 0) / f.zone.length; oy = f.zone.reduce((s, p) => s + p[1], 0) / f.zone.length;
    for (const [x, y] of f.zone) { x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y); }
    spread = Math.max(40, Math.min(x1 - x0, y1 - y0) / 2);
  } else {
    [ox, oy] = f.at;
  }
  const seed = hash(`gunfire|${name}|${f.from}|${Math.round(ox)}|${Math.round(oy)}`);
  const phase = 0.35 + (mulberry32(seed)() * 0.55);
  const rate = f.rate ?? 1;
  Object.assign(P, { from: f.from, until: f.until, at: [ox, oy], zone: f.zone ?? null, x0, x1, y0, y1, spread, rate, h: f.h ?? NaN, ship, seed, phase,
    out: { bursts: new Float32Array(MAX_BURSTS * 6), nBurst: 0, rate, at: [ox, oy] } });
  f.air = [f.from, f.until];
}

/**
 * Drop `f` at battle time t, in world metres, or null outside f.air. Everything on or over the ground is pure in t; only
 * the transports fly on `clock` (real seconds of play), as an air strike's aircraft do. A glider flies its final approach at
 * the transports' pace on screen, so at `rate` battle seconds a real second it takes that many more battle seconds, up to
 * GLIDER_APPROACH_MAX_S. Writes into the plan's own frame and returns it: read it before the next call for the same drop.
 * @typedef {{ kind: 'para'|'glider',
 *   craft: Float32Array, nCraft: number,       // [x, y, h] the lead aircraft of each vic, until the last are out of sight
 *   canopies: Float32Array, nCanopy: number,   // [x, y, alt] a canopy in the air for each dot's men, alt 1 at release, 0 down
 *   chutes: Float32Array, nChute: number,      // [x, y] a canopy on the ground where its men came down
 *   gliders: Float32Array, nGlider: number,    // [x, y, h, alt] a glider on its final approach (alt > 0), rolling out or standing
 *   men: Float32Array, nMen: number }} DropFrame // [x, y] a dot's men on the ground, from where they came down to their place
 * @returns {DropFrame | null}
 */
export function dropAt(f, t, clock, rate) {
  const P = PLANS.get(f);
  if (!P?.out || !P.men || t < P.t0 || t >= P.end) return null;
  const D = P.out, m = P.men, gl = P.gl, pace = STREAM.mPerRealS, since = t > P.until ? (t - P.until) / rate : 0;
  D.nCraft = D.nCanopy = D.nChute = D.nGlider = D.nMen = 0;
  for (let v = 0; v < P.vics; v++) {
    const s = (clock * pace + (v * P.track) / P.vics) % P.track;
    if (since && s / pace <= since) continue;
    const d = s - P.back, c = P.lanes[Math.floor(((v + 0.5) / P.vics) * P.nl)], w = D.nCraft++ * 3;
    D.craft[w] = P.ox + P.alongX * d + P.acrossX * c; D.craft[w + 1] = P.oy + P.alongY * d + P.acrossY * c; D.craft[w + 2] = P.h;
  }
  if (t >= P.formed) return D;
  const glide = Math.min(GLIDER_APPROACH_MAX_S, (GLIDER_APPROACH_M / pace) * rate);
  for (let g = 0; g < P.k; g++) {
    const o = g * GLIDER.stride, tk = gl[o + GLIDER.touchAt];
    if (t < tk - glide) continue;
    const alt = t < tk ? (tk - t) / glide : 0, e = t < tk ? 0 : Math.min(1, (t - tk) / GLIDER_ROLL_S), w = D.nGlider++ * 4;
    const tx = gl[o + GLIDER.touchX], ty = gl[o + GLIDER.touchY];
    D.gliders[w] = alt ? tx + (gl[o + GLIDER.approachX] - tx) * alt : tx + (gl[o + GLIDER.stopX] - tx) * e;
    D.gliders[w + 1] = alt ? ty + (gl[o + GLIDER.approachY] - ty) * alt : ty + (gl[o + GLIDER.stopY] - ty) * e;
    D.gliders[w + 2] = gl[o + GLIDER.heading]; D.gliders[w + 3] = alt;
  }
  for (let gi = 0; gi < P.groups.length; gi++) {
    const g = P.groups[gi];
    if (!P.para && t >= g.tu) continue;
    for (let i = g.i0; i < g.i1; i++) {
      const o = i * MAN.stride, tl = m[o + MAN.downAt], lx = m[o + MAN.landX], ly = m[o + MAN.landY];
      if (P.para) {
        if (t < tl - CANOPY_FALL_S) continue;
        if (t < tl) {
          const alt = (tl - t) / CANOPY_FALL_S, w = D.nCanopy++ * 3;
          D.canopies[w] = lx + (m[o + MAN.releaseX] - lx) * alt; D.canopies[w + 1] = ly + (m[o + MAN.releaseY] - ly) * alt; D.canopies[w + 2] = alt;
          continue;
        }
        const w = D.nChute++ * 2;
        D.chutes[w] = lx; D.chutes[w + 1] = ly;
      } else if (t < tl) continue;
      if (m[o + MAN.lost] || t >= m[o + MAN.formedAt]) continue;
      const tg = m[o + MAN.setOffAt], ta = m[o + MAN.arriveAt], e = t <= tg ? 0 : t >= ta ? 1 : smooth01((t - tg) / (ta - tg)), w = D.nMen++ * 2;
      D.men[w] = lx + (m[o + MAN.placeX] - lx) * e; D.men[w + 1] = ly + (m[o + MAN.placeY] - ly) * e;
    }
  }
  return D;
}

/**
 * Amphibious landing `f` at battle time t, in world metres, or null outside f.air. Pure in t so scrubbing and
 * screenshot links agree. Writes into the plan's own frame and returns it; also the hook future battle sound reads.
 * @typedef {{ kind: 'lvt'|'boat',
 *   craft: Float32Array, nCraft: number, // [x, y, h, state] state: 0 running in, 1 beached, 2 hung on reef
 *   men: Float32Array, nMen: number }} LandingFrame // [x, y, wading] wading: 1 in water between reef and beach, 0 on land
 * @returns {LandingFrame | null}
 */
export function landingAt(f, t) {
  const P = PLANS.get(f);
  if (!P?.out || !P.waders || t < P.t0 || t >= P.end) return null;
  const D = P.out, cr = P.cr, m = P.waders;
  D.nCraft = D.nMen = 0;
  for (let g = 0; g < P.k; g++) {
    const o = g * CRAFT.stride, t0 = cr[o + CRAFT.launchAt], t1 = cr[o + CRAFT.stopAt];
    if (t < t0) continue;
    const moving = t < t1, e = moving ? (t - t0) / (t1 - t0) : 1, hung = cr[o + CRAFT.hung], w = D.nCraft++ * 4;
    D.craft[w] = lerp(cr[o + CRAFT.startX], cr[o + CRAFT.stopX], e);
    D.craft[w + 1] = lerp(cr[o + CRAFT.startY], cr[o + CRAFT.stopY], e);
    D.craft[w + 2] = moving || !hung ? cr[o + CRAFT.heading] : mod(cr[o + CRAFT.heading] + cr[o + CRAFT.cant], 360);
    D.craft[w + 3] = moving ? 0 : hung ? 2 : 1;
  }
  for (let gi = 0; gi < P.groups.length; gi++) {
    const g = P.groups[gi];
    if (t >= g.tu) continue;
    for (let i = g.i0; i < g.i1; i++) {
      const o = i * WADER.stride, te = m[o + WADER.exitAt], ts = m[o + WADER.shoreAt], ta = m[o + WADER.arriveAt], lost = m[o + WADER.lost];
      if (t < te || (lost && t >= ts)) continue;
      const w = D.nMen++ * 3;
      if (m[o + WADER.hung] && t < ts) {
        const e = (t - te) / Math.max(1, ts - te);
        D.men[w] = lerp(m[o + WADER.startX], m[o + WADER.shoreX], e);
        D.men[w + 1] = lerp(m[o + WADER.startY], m[o + WADER.shoreY], e);
        D.men[w + 2] = 1;
      } else {
        const e = t >= ta ? 1 : smooth01((t - ts) / Math.max(1, ta - ts));
        D.men[w] = lerp(m[o + WADER.shoreX], m[o + WADER.placeX], e);
        D.men[w + 1] = lerp(m[o + WADER.shoreY], m[o + WADER.placeY], e);
        D.men[w + 2] = 0;
      }
    }
  }
  return D;
}

/**
 * Naval gunfire `f` at battle time t and real seconds `clock`, in world metres, or null outside [from, until).
 * Works paused (clock = 0) and playing, and serves as the hook future battle sound reads.
 * @typedef {{ bursts: Float32Array, nBurst: number, rate: number, at: [number, number] }} GunfireFrame
 * // bursts stride 6: [x, y, h, age, life, size] — h is incoming shell compass heading (or NaN if vertical)
 * @returns {GunfireFrame | null}
 */
export function gunfireAt(f, t, clock = 0) {
  const P = PLANS.get(f);
  if (!P?.out || !P.out.bursts || t < P.from || t >= P.until) return null;
  const G = P.out, u = clock + (t - P.from) * 0.02 + P.phase, per = SALVO_PERIOD_S / P.rate;
  const idxHi = Math.floor(u / per), idxLo = Math.max(0, Math.floor((u - BURST_LIFE_S - (SALVO_SHELLS - 1) * SALVO_STAGGER_S) / per));
  const shipPose = P.ship ? unitAt(P.ship, t) : null;
  G.nBurst = 0;
  for (let idx = idxLo; idx <= idxHi; idx++) {
    const rnd = mulberry32(P.seed ^ Math.imul(idx + 1, 2654435761));
    let cx = P.at[0], cy = P.at[1];
    if (P.zone) {
      for (let k = 0; k < 32; k++) { const px = P.x0 + rnd() * (P.x1 - P.x0), py = P.y0 + rnd() * (P.y1 - P.y0); if (inZone(P.zone, px, py)) { cx = px; cy = py; break; } }
    } else {
      const a = rnd() * 6.283185, d = P.spread * Math.sqrt(rnd());
      cx += Math.cos(a) * d; cy += Math.sin(a) * d;
    }
    const cr = Math.min(55, P.spread * 0.35);
    for (let j = 0; j < SALVO_SHELLS; j++) {
      const a = rnd() * 6.283185, d = cr * Math.sqrt(rnd()), sz = 0.75 + rnd() * 0.5;
      const age = u - (idx * per + j * SALVO_STAGGER_S);
      if (age < 0 || age >= BURST_LIFE_S || G.nBurst >= MAX_BURSTS) continue;
      let bx = cx + Math.cos(a) * d, by = cy + Math.sin(a) * d;
      if (P.zone) { if (!inZone(P.zone, bx, by)) { bx = cx; by = cy; } }
      else { const dd = Math.hypot(bx - P.at[0], by - P.at[1]); if (dd > P.spread) { bx = P.at[0] + ((bx - P.at[0]) * P.spread) / dd; by = P.at[1] + ((by - P.at[1]) * P.spread) / dd; } }
      const hdg = shipPose ? mod((Math.atan2(bx - shipPose.x, by - shipPose.y) * 180) / Math.PI, 360) : P.h;
      const w = G.nBurst++ * 6;
      G.bursts[w] = bx; G.bursts[w + 1] = by; G.bursts[w + 2] = hdg; G.bursts[w + 3] = age; G.bursts[w + 4] = BURST_LIFE_S; G.bursts[w + 5] = sz;
    }
  }
  return G;
}

// Where a unit went, as runs of [t, x, y] vertices: positions are straight lines between keys, so the keys are the
// whole path. A hidden key ends a run where the unit was last seen; the next visible key starts another.
export function tracks(u) {
  const runs = [];
  let run = null;
  u.keys.forEach((k, i) => {
    const prev = u.keys[i - 1], seen = k.state !== 'hidden' || (prev && prev.state !== 'hidden');
    if (!seen) return;
    (run ??= runs[runs.push([]) - 1]).push(k.t, k.x, k.y);
    if (k.state === 'hidden') run = null;
  });
  return runs;
}

export function eventAt(b, t) {
  let e = null;
  for (const ev of b.events) { if (ev.t <= t) e = ev; else break; }
  return e;
}

// A terrain.json grid as the map reads it (themes/paint.js makeDem): a cell of 0 is a gap, filled with the lowest height
// there is, and sample(A, x, y) reads A, any grid of the terrain's shape, bilinearly at world metres on a map E across.
export function terrainGrid(T, E) {
  const { cols, rows, spacing } = T, clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v));
  let zmin = Infinity, zmax = -Infinity;
  for (const v of T.z) if (v) { if (v < zmin) zmin = v; if (v > zmax) zmax = v; }
  const sample = (A, x, y) => {
    const fc = clamp((x + E / 2) / spacing - 0.5, 0, cols - 1.001), fr = clamp((E / 2 - y) / spacing - 0.5, 0, rows - 1.001);
    const c = Math.floor(fc), r = Math.floor(fr), u = fc - c, v = fr - r, i = r * cols + c;
    return (A[i] * (1 - u) + A[i + 1] * u) * (1 - v) + (A[i + cols] * (1 - u) + A[i + cols + 1] * u) * v;
  };
  return { Z: Float32Array.from(T.z, v => v || zmin), zmin, zmax, sample };
}

// Data problems as strings; empty means valid. Call after normalizeBattle.
export function validate(b, terrain) {
  const p = [];
  for (const k of ['id', 'name', 'date', 'place', 'origin', 'extent', 'start', 'end', 'sides', 'units']) if (b[k] == null) p.push(`missing ${k}`);
  if (p.length) return p;
  const half = b.extent / 2, inMap = (x, y) => Math.abs(x) <= half && Math.abs(y) <= half;
  // A ship keeps to the water the map draws: the ground at or below `water`, or a water polygon standing at the time.
  const grid = terrain && b.units.some(u => u.type === 'ship') ? terrainGrid(terrain, b.extent) : null, pools = (b.features ?? []).filter(f => f.type === 'water' && f.poly);
  const afloat = (x, y, t) => (b.water != null && grid.sample(grid.Z, x, y) <= b.water) || pools.some(f => (f.from ?? -Infinity) <= t && t <= (f.until ?? Infinity) && inZone(f.poly, x, y));
  const ids = new Set();
  for (const u of b.units) {
    if (ids.has(u.id)) p.push(`duplicate unit id ${u.id}`);
    ids.add(u.id);
    if (!b.sides[u.side]) p.push(`${u.id}: unknown side ${u.side}`);
    if (!TYPES.includes(u.type)) p.push(`${u.id}: bad type ${u.type}`);
    if (!u.keys.length) p.push(`${u.id}: no keys`);
    for (const k of u.keys) {
      if (!STATES.includes(k.state)) p.push(`${u.id}@${fmtTime(k.t)}: bad state ${k.state}`);
      if (k.t < b.startT || k.t > b.endT) p.push(`${u.id}@${fmtTime(k.t)}: outside battle clock`);
      if (k.state !== 'hidden' && !inMap(k.x, k.y)) p.push(`${u.id}@${fmtTime(k.t)}: off map (${k.x}, ${k.y})`);
    }
    if (u.type !== 'ship') continue;
    if (![u.strength, ...u.keys.map(k => k.strength)].every(s => Number.isInteger(s) && s >= 0)) p.push(`${u.id}: a ship's strength counts whole ships`);
    else if (u.keys[0]?.strength < 1) p.push(`${u.id}: a ship unit starts with one ship or more`);
    for (const k of u.keys) {
      if (['skirmish', 'charge', 'rout'].includes(k.state)) p.push(`${u.id}@${fmtTime(k.t)}: a ship cannot ${k.state}`);
      if (grid && k.state !== 'hidden' && !afloat(k.x, k.y, k.t)) p.push(`${u.id}@${fmtTime(k.t)}: a ship on dry land (${k.x}, ${k.y})`);
    }
  }
  for (const f of [...(b.features ?? []), ...(b.tints ?? [])]) {
    for (const key of ['from', 'until']) {
      if (f[key] != null && (f[key] < b.startT || f[key] > b.endT)) p.push(`feature ${f.name ?? f.type ?? f.color}: ${key} outside battle clock`);
    }
    if (f.type === 'smoke' && !(f.at && f.rate > 0)) p.push(`smoke feature ${f.name ?? ''} needs at and rate`);
    if (f.type === 'airstrike' && !(f.at && f.from != null && f.until != null)) p.push(`airstrike ${f.name ?? ''} needs at, from and until`);
    if (f.type === 'reef') {
      const name = f.name ?? '';
      if (!(f.poly?.length >= 3)) p.push(`reef ${name} needs a poly of three or more corners`);
      else for (const [x, y] of f.poly) if (!inMap(x, y)) p.push(`reef ${name}: corner off map (${x}, ${y})`);
      if (f.from != null && f.until != null && !(f.from < f.until)) p.push(`reef ${name} needs from before until`);
    }
    if (f.type === 'drop' || f.type === 'landing' || f.type === 'gunfire') p.push(...(PLANS.get(f)?.problems ?? []));
  }
  for (const e of b.events) {
    if (e.t < b.startT || e.t > b.endT) p.push(`event "${e.title}": outside battle clock`);
    if (e.at && !inMap(e.at[0], e.at[1])) p.push(`event "${e.title}": focus off map`);
  }
  if (b.events[0]?.joined) p.push(`event "${b.events[0].title}": the first chapter has no line before it to join`);
  if (terrain) {
    if (terrain.z.length !== terrain.cols * terrain.rows) p.push('terrain: z length does not match cols*rows');
    if (Math.abs(terrain.cols * terrain.spacing - b.extent) > 1) p.push(`terrain: covers ${terrain.cols * terrain.spacing} m but battle extent is ${b.extent} m`);
  }
  return p;
}
