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

// A deploy can move a chapter or rename it. Prefer the same title, then the chapter at the old time.
export function resumeTime(b, saved) {
  const matches = b.events.filter(e => e.title === saved.title);
  return (matches.length === 1 ? matches[0] : eventAt(b, saved.t))?.t ?? b.startT;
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
  b.events = (b.events ?? []).map(e => ({ ...e, t: parseTime(e.t), ...(e.cues ? { cues: e.cues.map(c => (c.t == null ? c : { ...c, t: parseTime(c.t) })) } : {}) })).sort((p, q) => p.t - q.t);
  for (const { keys: k } of b.units) { // each key's `run`, the key that began its state, and `turn`, the key that ends it
    for (let i = 0; i < k.length; i++) k[i].run = i && k[i].state === k[i - 1].state ? k[i - 1].run : k[i];
    for (let i = k.length - 1, turn = null; i >= 0; i--) { k[i].turn = turn; if (k[i].run === k[i]) turn = k[i]; }
  }
  const taken = new Map(); // unit id -> the drop or landing that brings it in
  planAir(b, taken); planSea(b, taken); planCaves(b);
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
  for (const f of b.features ?? []) { const P = PLANS.get(f); if (P?.men) raw.push([P.t0, P.end]); } // a drop or a landing's run-in
  for (const f of b.features ?? []) if (f.type === 'cave') for (const s of [...f.fire.map(q => q.from), f.sealed]) if (s != null) raw.push([s, s + 300]); // a cave opening fire or sealed, as a feature appearing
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

export const CUE_HOLD = 120; // the most seconds a cue's `hold` may keep its take sounding (ADR-0040)
export const CUE_SHIFT = 5; // the most seconds a cue's `shift` may move its take from its words (ADR-0039)
// The clock follows the voice (ADR-0038). A chapter's `cues` tie words of its line to moments of the battle. A cue's
// `at` is the words, `s` the second of the line they are spoken at (the audio manifest's `cues`, tools/narration-cues.mjs)
// and `t` the battle time of the action they name. The anchors of a line are its cues that have all three, in order.
export function anchors(ev, line = ev?.line) {
  return (ev?.cues ?? []).map((c, k) => ({ s: line?.cues?.[k]?.at === c.at ? line.cues[k].s : null, t: c.t })).filter(a => a.t != null && a.s != null);
}
// After the last timed words, allow a beat for the reader, a short gap on still ground and more
// time for movement. A unit crossing the whole fitted map needs at least 8 seconds on average.
// The movement limit takes priority over the gap target. Spoken cues keep their recorded times.
export const PACING = { beat: 1, quiet: 4, busy: 12, crossing: 8, fastest: 86400 };

// Split the remaining ground wherever a unit changes velocity or Time-lapse changes rate.
// The fastest visible unit sets the minimum duration of each stretch.
function stretches(b, start, end, speed) {
  const cuts = new Set([start, end]), moves = [];
  for (const { keys } of b.units) for (let i = 1; i < keys.length; i++) {
    const a = keys[i - 1], c = keys[i];
    if (a.t >= end || c.t <= start || a.state === 'hidden' || c.t <= a.t) continue;
    const v = Math.hypot(c.x - a.x, c.y - a.y) / (c.t - a.t);
    if (!v) continue;
    moves.push({ from: a.t, to: c.t, v });
    cuts.add(Math.max(start, a.t)).add(Math.min(end, c.t));
  }
  for (const span of b.active) for (const t of span) if (start < t && t < end) cuts.add(t);
  const parts = [];
  let from = start;
  for (const t of [...cuts].sort((a, c) => a - c)) {
    if (t <= from) continue;
    let fastest = 0;
    for (const m of moves) if (m.from <= from && m.to > from) fastest = Math.max(fastest, m.v);
    const busy = activity(b, from)[0], rate = busy ? speed : Math.max(speed, b.lapse);
    // Even an empty night gets time on screen. Allow at most a day
    // per second on average through long gaps between movements.
    const min = (t - from) * Math.max(1 / PACING.fastest, fastest * PACING.crossing / (b.extent ?? Infinity));
    parts.push({ t, busy, seconds: (t - from) / rate, min });
    from = t;
  }
  return parts;
}

// Build once per chapter. Each point pairs a second of the recording with a battle time.
// The player, runtimes and audits sample the same curve. A joined line needs no intervening beat.
export function chapterClock(b, i, line, start = i ? b.events[i].t : b.startT) {
  const ev = b.events[i], next = b.events[i + 1], end = next?.t ?? b.endT;
  const seconds = typeof line === 'number' ? line : line.seconds;
  const points = [{ s: 0, t: start }];
  for (const a of anchors(ev, line)) {
    if (a.s > points.at(-1).s && a.t >= start) points.push(a);
  }
  const last = points.at(-1), speech = seconds - last.s;
  const parts = stretches(b, last.t, end, ev.speed ?? defaultSpeed(b));
  // Give a short stretch immediately after a cue time to register. A quiet minute
  // between the words and the next movement could otherwise pass in a single frame.
  if (points.length > 1 && parts.length) {
    const first = parts[0];
    first.min = Math.max(first.min, Math.min(0.5, (first.t - last.t) / (ev.speed ?? defaultSpeed(b))));
  }
  const natural = parts.reduce((n, p) => n + p.seconds, 0);
  const busy = parts.reduce((n, p) => n + (p.busy ? p.seconds : 0), 0);
  const gap = Math.min(PACING.busy, PACING.quiet + busy / 10);
  const target = Math.max(speech + (next?.joined ? 0 : PACING.beat), Math.min(natural, speech + gap));
  // Share the available time in proportion to the original pace. When a unit needs more
  // time, take it from slower stretches first, down to each one's own movement limit.
  let lo = 0, hi = natural ? target / natural : 0;
  for (let n = 0; n < 24; n++) {
    const scale = (lo + hi) / 2;
    if (parts.reduce((s, p) => s + Math.max(p.min, p.seconds * scale), 0) > target) hi = scale;
    else lo = scale;
  }
  for (const p of parts) points.push({ t: p.t, s: points.at(-1).s + Math.max(p.min, p.seconds * hi) });
  // A closing note can begin at the very end of the battle.
  const duration = Math.max(seconds, points.at(-1).s);
  if (points.length === 1) points.push({ s: duration, t: end });

  // A monotone cubic through the points. Meet at the slower adjacent rate, so the clock
  // eases into and out of fast stretches and never reverses or overshoots a cue.
  const rates = points.slice(1).map(({ s, t }, j) => (t - points[j].t) / (s - points[j].s));
  const slopes = points.map((_, j) => Math.min(rates[j - 1] ?? rates[0], rates[j] ?? rates.at(-1)));
  function at(elapsed) {
    const j = points.findIndex(p => p.s > elapsed);
    if (j < 0) return [end, 0];
    const a = points[j - 1], c = points[j], span = c.s - a.s, x = (elapsed - a.s) / span;
    const v = slopes[j - 1], d = rates[j - 1], k = 3 * d - 2 * v - slopes[j], h = v + slopes[j] - 2 * d;
    return [a.t + span * x * (v + x * (k + x * h)), v + x * (2 * k + 3 * x * h)];
  }
  return { duration, at };
}

// Walk every chapter, including one that begins at endT. Without a line, measure the
// unadjusted time available to the script. Never step across the next chapter's start.
function walk(b, visit, dt, until = b.endT, lines = null, follow = true) {
  let t = b.startT, now = 0;
  const said = [];
  for (let i = 0; i < Math.max(1, b.events.length); i++) {
    const end = Math.min(until, b.events[i + 1]?.t ?? b.endT);
    const line = lines?.[i], start = now, clock = follow && line && chapterClock(b, i, line, t);
    if (line) said.push({ i, start });
    while (clock ? now - start < clock.duration : t < end) {
      now += dt;
      if (clock) [t] = clock.at(now - start);
      else [t] = advance(b, t, dt, eventAt(b, t)?.speed ?? defaultSpeed(b), true);
      t = Math.min(end, t);
      visit(b.events.length ? i : -1, dt, { now, t, said });
      if (t >= until && until < b.endT) return;
    }
  }
}
// Real seconds to play the whole battle with recorded lines when supplied.
export function playTime(b, lines = null, dt = 1 / 30) {
  let secs = 0;
  walk(b, () => { secs += dt; }, dt, b.endT, lines);
  return Math.round(secs);
}
// Real seconds each chapter lasts on screen, played the same way, up to battle time `until`. The time before the first
// chapter counts as the first chapter's: its line is read from the end of the opening shot.
export function chapterSeconds(b, dt = 1 / 30, until = b.endT, lines = null) {
  const out = b.events.map(() => 0);
  walk(b, i => { if (i >= 0) out[i] += dt; }, dt, until, lines);
  return out;
}
// The cue sheet's timing: for each cue that has a battle time and a moment in its line, how the map keeps to the voice
// as the battle plays (tools/sync-audit.mjs). `lines` are the audio manifest's entries. With `follow` false the clock
// keeps each chapter's pace, as it did before the clock followed the voice. Each row is { i, k, s, t, clock, late, pace }:
// the chapter and the cue, the battle clock as the words are spoken, the real seconds from the words to the action
// (negative when the map showed it first; null when the battle ends first), and the clock's rate in the stretch that
// leads to the words, as a multiple of the chapter's speed.
export function cueSheet(b, lines, follow = true, dt = 1 / 30) {
  const trace = [[0, b.startT]];
  let said = [];
  walk(b, (i, d, s) => { trace.push([s.now, s.t]); said = s.said; }, dt, b.endT, lines, follow);
  const clockAt = now => { // the trace is one step apart, so the nearest step before is within dt
    const j = Math.min(trace.length - 1, Math.max(0, Math.floor(now / dt)));
    return trace[j][1];
  };
  const passed = t => { let lo = 0, hi = trace.length - 1; if (trace[hi][1] <= t) return null; while (lo < hi) { const m = (lo + hi) >> 1; if (trace[m][1] > t) hi = m; else lo = m + 1; } return trace[Math.max(0, lo - 1)][0]; }; // the last moment the clock is at t or before it: the action starts as the clock goes past
  const out = [];
  for (const l of said) {
    const ev = b.events[l.i], speed = ev.speed ?? defaultSpeed(b);
    let from = l.start;
    (ev.cues ?? []).forEach((c, k) => {
      const s = lines[l.i]?.cues?.[k]?.at === c.at ? lines[l.i].cues[k].s : null;
      if (c.t == null || s == null) return;
      const word = l.start + s, hit = passed(c.t);
      out.push({ i: l.i, k, s, t: c.t, clock: clockAt(word), late: hit == null ? null : hit - word, pace: word > from ? (clockAt(word) - clockAt(from)) / (word - from) / speed : null });
      from = word;
    });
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

// Where a cue's words stand in its chapter's script (ADR-0038): the place of `at` in the script as the strip joins it
// (sentences joined by one space), or -1 unless the words are there exactly once, as whole words. Case counts.
export function cuePlace(script, at) {
  const text = sentences(script).join(' '), found = [];
  if (!at?.trim()) return -1;
  for (let i = text.indexOf(at); i >= 0; i = text.indexOf(at, i + 1)) {
    if (!/[\p{L}\p{N}]/u.test(text[i - 1] ?? ' ') && !/[\p{L}\p{N}]/u.test(text[i + at.length] ?? ' ')) found.push(i);
  }
  return found.length === 1 ? found[0] : -1;
}

// When each caption page starts in its chapter's line, in seconds, so the strip turns with the voice (#293). `marks`
// hold the start of each of the script's sentences (tools/narration-marks.mjs). A page that opens a sentence starts at
// that sentence's mark; one that opens after a semicolon inside it, at its share of the sentence's characters. With no
// marks the line counts as one sentence, so each page starts at its share of the line's characters.
export function pageTimes(script, pages, marks, seconds) {
  const cut = sentences(script), said = cut.length === marks?.length ? cut : [script], at = said === cut ? marks : [0];
  const ends = [...at.slice(1), seconds], from = [];
  let o = 0;
  for (const s of said) { from.push(o); o += s.length + 1; } // pages and sentences are both joined by one space
  o = 0;
  return pages.map(p => {
    let i = from.length - 1;
    while (from[i] > o) i--;
    const r = (o - from[i]) / (said[i].length + 1);
    o += p.length + 1;
    return at[i] + Math.min(r, 1) * (ends[i] - at[i]);
  });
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
function withMargin(a) {
  const m = MARGIN * Math.max(a.x1 - a.x0, a.y1 - a.y0);
  return { x0: a.x0 - m, y0: a.y0 - m, x1: a.x1 + m, y1: a.y1 + m };
}
export function followBox(state, b, t, ahead, dt) {
  const a = actionBox(b, t, ahead), h = state.box;
  if (!a) return null;
  state.core = a.core; // the focus as it is now, for followAim, while the box itself is held
  const w = a.x1 - a.x0, d = a.y1 - a.y0, inside = h && a.x0 >= h.x0 && a.y0 >= h.y0 && a.x1 <= h.x1 && a.y1 <= h.y1;
  state.slack = inside && Math.max(w / (h.x1 - h.x0), d / (h.y1 - h.y0)) < LOOSE ? (state.slack ?? 0) + dt : 0;
  if (!inside || state.slack >= SETTLE) {
    state.box = withMargin(a); state.slack = 0;
  }
  return state.box;
}
// The flat map holds one frame for the passage. Include nearby movement up to the
// chapter boundary, before actionBox starts sliding towards the next focus.
export function chapterBox(b, ev) {
  if (!ev) return null;
  const end = b.events[b.events.indexOf(ev) + 1]?.t ?? b.endT;
  let box = actionBox(b, ev.t, end - ev.t);
  // A named unit can be well outside the local action. Leave room for its ring.
  for (const cue of ev.cues ?? []) {
    if (!cue.unit) continue;
    const unit = b.units.find(u => u.id === cue.unit);
    const p = unit && unitAt(unit, cue.t ?? ev.t);
    if (p) box = grow(box, p.x, p.y, p.x, p.y);
  }
  return box && withMargin(box);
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

// Immersive mode's tilted view never looks past the map's edge (docs/adr/0030-tilted-view-keeps-to-the-map.md). This is
// the camera nearest to `cam` whose whole view lands on the map: closer in when the view is wider or deeper than the
// map, then slid until its four corners are over it. The view looks at (x, y) from the south, `a` radians off overhead
// (less than a right angle by half of `fov`), with `fov` radians from its top edge to its bottom edge. Heights are in
// metres as the view draws them: `look` is the height the camera looks at, `lo` and `hi` the lowest and the highest
// ground on the map's rim. A ray that is over the map at both of those heights meets the ground before it leaves the
// map, whatever the ground does between. `inset` keeps the view that many metres inside the edge. A camera as close
// as the app allows (12 px a metre) is never moved closer.
export function tiltFit(cam, W, H, E, { a, fov, look = 0, lo = 0, hi = 0, inset = 0 }) {
  const T = Math.tan(fov / 2), ca = Math.cos(a), sa = Math.sin(a), half = E / 2 - inset;
  // For each metre the camera stands over a level: half the width of the view's far edge there, and how far north of
  // the camera the far and the near edge land.
  const wide = ((W / H) * T) / (ca - T * sa), far = (sa + T * ca) / (ca - T * sa), near = (sa - T * ca) / (ca + T * sa);
  const view = d => { // from `d` metres away: half the widest reach east and west, and the reach north and south of (x, y)
    const up = [d * ca + look - lo, Math.max(0, d * ca + look - hi)], ns = up.flatMap(h => [far * h, near * h]);
    return { w: wide * up[0], n: Math.max(...ns) - d * sa, s: Math.min(...ns) - d * sa };
  };
  const fits = d => { const v = view(d); return v.w <= half && v.n - v.s <= 2 * half; };
  let d = H / cam.zoom / (2 * T), zoom = cam.zoom, ok = Math.min(d, H / 12 / (2 * T));
  if (ok < d && !fits(d)) { // both grow with the distance, so halve the gap down to the furthest distance that fits
    for (let i = 0; i < 40; i++) { const m = (ok + d) / 2; if (fits(m)) ok = m; else d = m; }
    d = ok; zoom = H / d / (2 * T);
  }
  const v = view(d), mid = (c, min, max) => (min > max ? (min + max) / 2 : Math.max(min, Math.min(max, c)));
  return { x: mid(cam.x, v.w - half, half - v.w), y: mid(cam.y, -half - v.s, half - v.n), zoom };
}

// A battle may have a band of real ground round its map, for the tilted view only (docs/adr/0037-a-band-of-real-ground-
// round-the-map.md). `band` is its band.json: a terrain.json grid centred on the map and wider than it. The outer
// BAND_FADE of the band's width on each side fades to the skin's paper, and the tilted view keeps to the square inside
// that fade. tiltKeep is that square's side in metres, to pass to tiltFit, tiltAim and tiltShow as their `E`. Without a
// band it is the map's.
export const BAND_FADE = 0.25;
export const bandSide = band => band.cols * band.spacing;
export const tiltKeep = (E, band) => (band ? bandSide(band) - (bandSide(band) - E) * BAND_FADE : E);
// The band's ground as the tilted view draws it, in the units of the view's mesh: metres above the map's lowest ground,
// times `ex`. It is a grid whose lines are the map mesh's own across the map (`nx` by `ny` cells) and k even steps across
// the band on each side, so its inner edge is the map's rim, vertex for vertex. `xs` run west to east and `ys` north to
// south; `H` holds each vertex's height. A vertex on the map takes `onMap`, the map mesh's height. One off it reads
// band.json bilinearly; within BAND_BLEND band cells of the map's edge it is eased onto `onMap` at the nearest point of
// the edge, so the two meet without a step. Water, ground at or below the battle's water level, lies flat at that level,
// as on the map, and is not eased. `height` is the ground at any point as the view's triangles have it: `onMap` on the
// map, and on the band the triangle of the grid's cell, split from its north-east corner to its south-west as the mesh
// is. `lo` and `hi` are the lowest and the highest corner of any cell the rim of the square the view keeps to crosses,
// for tiltFit: the triangles there lie between them.
export const BAND_BLEND = 3, BAND_STEPS = 64;
export function bandGround(b, terrain, band, ex, onMap, nx = 256, ny = 256) {
  const E = b.extent, S = bandSide(band), half = E / 2, w = (S - E) / 2, { zmin } = terrainGrid(terrain, E), g = terrainGrid(band, S), blend = BAND_BLEND * band.spacing;
  const k = Math.max(2, Math.min(BAND_STEPS, Math.round(w / band.spacing))), step = w / k;
  const lines = (n, s) => [...Array.from({ length: k }, (_, i) => -S / 2 + step * i), ...Array.from({ length: n + 1 }, (_, j) => -half + (E * j) / n), ...Array.from({ length: k + 1 }, (_, i) => half + step * i).slice(1)].map(v => v * s);
  const xs = lines(nx, 1), ys = lines(ny, -1), NX = xs.length, NY = ys.length, H = new Float64Array(NX * NY);
  const raw = (x, y) => { const z = g.sample(g.Z, x, y); return b.water != null && z <= b.water ? null : (z - zmin) * ex; };
  const wet = b.water == null ? 0 : (b.water - zmin) * ex;
  const at = (x, y) => {
    const cx = Math.max(-half, Math.min(half, x)), cy = Math.max(-half, Math.min(half, y));
    if (cx === x && cy === y) return onMap(x, y);
    const z = raw(x, y);
    if (z == null) return wet;
    const f = Math.min(1, Math.hypot(x - cx, y - cy) / blend), u = 1 - f * f * (3 - 2 * f), z0 = u ? raw(cx, cy) : 0;
    return z + (u ? (onMap(cx, cy) - (z0 ?? wet)) * u : 0);
  };
  for (let i = 0; i < NY; i++) for (let j = 0; j < NX; j++) H[i * NX + j] = at(xs[j], ys[i]);
  const find = (a, v, up) => { let l = 0, r = a.length - 2; while (l < r) { const m = (l + r + 1) >> 1; if (up ? a[m] <= v : a[m] >= v) l = m; else r = m - 1; } return l; };
  const height = (x, y) => {
    if (Math.abs(x) <= half && Math.abs(y) <= half) return onMap(x, y);
    const X = Math.max(xs[0], Math.min(xs[NX - 1], x)), Y = Math.min(ys[0], Math.max(ys[NY - 1], y)), j = find(xs, X, true), i = find(ys, Y, false);
    const u = (X - xs[j]) / (xs[j + 1] - xs[j]), v = (ys[i] - Y) / (ys[i] - ys[i + 1]), a = i * NX + j, c = a + NX; // u east, v south of the cell's north-west corner
    return u + v <= 1 ? H[a] + u * (H[a + 1] - H[a]) + v * (H[c] - H[a]) : H[c + 1] + (1 - u) * (H[c] - H[c + 1]) + (1 - v) * (H[a + 1] - H[c + 1]);
  };
  const K = tiltKeep(E, band) / 2;
  let lo = Infinity, hi = -Infinity;
  for (let i = 0; i < NY; i++) for (let j = 0; j < NX; j++) {
    if (Math.abs(Math.max(Math.abs(xs[j]), Math.abs(ys[i])) - K) > step) continue;
    lo = Math.min(lo, H[i * NX + j]); hi = Math.max(hi, H[i * NX + j]);
  }
  return { S, keep: 2 * K, k, xs, ys, H, height, lo, hi };
}

// Near the map's edge the tilted view lowers its tilt before it slides (docs/adr/0036-tilt-lowers-before-it-slides.md).
// This is the tilt, in radians, at which `cam` keeps to the map without moving: `o.a` where it already does, else the
// highest tilt down to `o.floor` that does, else the floor, where tiltFit then slides it less than at `o.a`. A view too
// big for the map at `o.a` keeps `o.a`, so tiltFit brings it closer as before. `o` is tiltFit's, with `floor`. A lower
// tilt reaches less far on every side, so the highest tilt that fits is found by halving.
export function tiltAim(cam, W, H, E, o) {
  const still = a => { const f = tiltFit(cam, W, H, E, { ...o, a }); return f.x === cam.x && f.y === cam.y && f.zoom === cam.zoom; };
  if (still(o.a) || tiltFit(cam, W, H, E, o).zoom !== cam.zoom) return o.a;
  if (!still(o.floor)) return o.floor;
  let lo = o.floor, hi = o.a;
  for (let i = 0; i < 24; i++) { const m = (lo + hi) / 2; if (still(m)) lo = m; else hi = m; }
  return lo;
}
// The camera the view shows for `cam` at the tilt `a`, where `o.a` is the full tilt. A camera too big for the map at the
// full tilt comes as close as the full tilt brings it, whatever tilt the view has eased to, so it never slides further
// than it would at the full tilt. Then tiltFit keeps it to the map at `a`.
export function tiltShow(cam, W, H, E, o, a) {
  const full = tiltFit(cam, W, H, E, o);
  return tiltFit(full.zoom === cam.zoom ? cam : { ...cam, zoom: full.zoom }, W, H, E, { ...o, a });
}
// The tilt shown for tiltAim's, after dt more seconds, in `state`. The aim follows the 2D camera, which Follow already
// eases and holds, so the tilt shown moves as the aim moves and closes any gap to it at TILT_CHASE times the gap a
// second. Its speed is never more than TILT_RATE radians a second, and it changes by no more than TILT_ACC radians a
// second each second. So where the aim jumps (the view stops or starts being too big for the map, the window changes
// shape), the tilt shown gathers speed, travels and slows down, and never jumps or jolts. It closes on `lo` and `hi`,
// the floor and the full tilt, as on its aim, so it never passes them. TILT_CHASE times TILT_RATE is TILT_ACC: it can
// always slow down as fast as the chase asks.
export const TILT_RATE = (12 * Math.PI) / 180, TILT_ACC = (48 * Math.PI) / 180, TILT_CHASE = 4;
export function easeTilt(state, aim, dt, lo = -Infinity, hi = Infinity) {
  if (state.a == null) return Object.assign(state, { a: aim, v: 0, aim }).a;
  if (!(dt > 0)) return state.a; // no time has passed: the aim's move is judged against the next frame's time
  const clamp = (v, m) => Math.max(-m, Math.min(m, v)), room = gap => TILT_CHASE * Math.max(0, gap);
  const chase = clamp((aim - state.aim) / dt + TILT_CHASE * (aim - state.a), TILT_RATE), want = Math.max(-room(state.a - lo), Math.min(room(hi - state.a), chase));
  state.v += clamp(want - state.v, TILT_ACC * dt);
  state.aim = aim; state.a = Math.max(lo, Math.min(hi, state.a + state.v * dt));
  return state.a;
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
  for (const f of b.features ?? []) if (f.type === 'landing') out.push(...(PLANS.get(f)?.fallen ?? []));
  return out.sort((p, q) => p.t - q.t);
}

function dropFallen(b) {
  const out = [];
  for (const f of b.features ?? []) {
    const P = PLANS.get(f), m = P?.men;
    if (m && f.type === 'drop') for (const g of P.groups) for (let i = g.i0; i < g.i1; i++) {
      const o = i * MAN.stride;
      if (m[o + MAN.lost]) out.push({ t: m[o + MAN.downAt], x: m[o + MAN.landX], y: m[o + MAN.landY], side: g.side });
    }
  }
  return out;
}

// A drop is cosmetic: its units' keys alone say where and when each one has formed (docs/adr/0011-airborne-drops.md).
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
const PLANS = new WeakMap();

export const inZone = (z, x, y) => { // is the point inside the polygon `z`
  let c = false;
  for (let i = 0, j = z.length - 1; i < z.length; j = i++) { const [xi, yi] = z[i], [xj, yj] = z[j]; if (yi > y !== yj > y && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) c = !c; }
  return c;
};
const arrival = (setOffAt, formedAt, walkM, r) =>
  Math.max(setOffAt + 1, Math.min(formedAt, setOffAt + Math.max(walkM / WALK_M_PER_S, (formedAt - setOffAt) * (0.4 + 0.6 * r))));

function planAir(b, taken) {
  const byId = new Map(b.units.map(u => [u.id, u])), half = b.extent / 2;
  for (const f of b.features ?? []) {
    if (f.type === 'airstrike') f.air = [f.from, f.until];
    if (f.type !== 'drop') continue;
    const name = f.name ?? '', P = { problems: [] }, z = f.zone, para = f.kind === 'para', bad = s => P.problems.push(`drop ${name}${s}`);
    PLANS.set(f, P);
    if (!(z?.length >= 3)) bad(' needs a zone of three or more corners');
    else if (b.extent != null) for (const [x, y] of z) if (Math.abs(x) > half || Math.abs(y) > half) bad(`: zone corner off map (${x}, ${y})`);
    if (!para && f.kind !== 'glider') bad(': kind must be para or glider');
    if (!(f.from < f.until)) bad(' needs from before until');
    if (!(f.craft >= 1)) bad(' needs craft');
    if (P.problems.length) continue;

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
  if (!P?.out || t < P.t0 || t >= P.end) return null;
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

// The ground an air feature flies over, as points [x, y, x, y, ...] in world metres, about `step` apart: an air strike's
// run through its target on its heading, as far each way as the skins fly it, and the zone of a drop. Immersive mode
// flies the aircraft level, clear of the highest of it (docs/adr/0031-what-flies-keeps-its-shape.md).
const AIR_RUN = 8; // a strike's run each side of its target, in spreads
export function airGround(f, step = 50) {
  const pts = [];
  if (f.zone) {
    const xs = f.zone.map(p => p[0]), ys = f.zone.map(p => p[1]), x1 = Math.max(...xs), y1 = Math.max(...ys);
    for (const [x, y] of f.zone) pts.push(x, y);
    for (let x = Math.min(...xs); x <= x1; x += step) for (let y = Math.min(...ys); y <= y1; y += step) if (inZone(f.zone, x, y)) pts.push(x, y);
  } else if (f.at) {
    const h = ((f.h ?? 0) * Math.PI) / 180, r = (f.spread ?? 150) * AIR_RUN, n = Math.ceil(r / step);
    for (let i = -n; i <= n; i++) pts.push(f.at[0] + (Math.sin(h) * r * i) / n, f.at[1] + (Math.cos(h) * r * i) / n);
  }
  return pts;
}

// An amphibious landing is cosmetic as a drop is: its units' keys alone say where and when each one has formed
// (docs/adr/0025-amphibious-landings.md). Each craft runs in on the landing's heading `h` and stops at the beach, or, for
// a boat, at the seaward edge of a reef standing at that time. Its men get out, wade to the beach if the craft stopped
// short of it, and walk to their places in the formed unit. An LVT crawls over a reef; a boat cannot.
const KNOT = 0.5144; // m/s
const CRAFT = { lvt: { knots: 4 }, boat: { knots: 8 } };
const RUN_M = 3000, RUN_PAST_EDGE_M = 200, SCAN_M = 5; // the longest run-in drawn; how far past the map edge one starts; the scan step
const EXIT_S = 20, EXIT_SPREAD_S = 40; // men start to leave a craft this long after it stops, over this long
const UNLOAD_S = 90, BACK_M = 60, BACK_M_PER_S = 1; // a boat lies this long, backs off stern first, then turns and runs out
const WADE_M_PER_S = 0.5, WADE_MAX_M_PER_S = 1; // a man wading in chest-deep water under fire; the fastest the check allows
const LAND = Object.freeze({ exitX: 0, exitY: 1, shoreX: 2, shoreY: 3, placeX: 4, placeY: 5, exitAt: 6, ashoreAt: 7, setOffAt: 8, arriveAt: 9, formedAt: 10, goneAt: 11, stride: 12 });
const BOAT = Object.freeze({ stopX: 0, stopY: 1, stopAt: 2, run: 3, reef: 4, stride: 5 });

function planSea(b, taken) {
  const byId = new Map(b.units.map(u => [u.id, u])), half = b.extent / 2, reefs = (b.features ?? []).filter(f => f.type === 'reef');
  const onMap = (poly, bad, what) => { if (!(poly?.length >= 3)) bad(` needs a ${what} of three or more corners`); else if (b.extent != null) for (const [x, y] of poly) if (Math.abs(x) > half || Math.abs(y) > half) bad(`: ${what} corner off map (${x}, ${y})`); };
  for (const f of reefs) { const P = { problems: [] }; PLANS.set(f, P); onMap(f.poly, s => P.problems.push(`reef ${f.name ?? ''}${s}`), 'polygon'); }
  for (const f of b.features ?? []) {
    if (f.type !== 'landing') continue;
    const name = f.name ?? '', P = { problems: [] }, z = f.beach, lvt = f.kind === 'lvt', bad = s => P.problems.push(`landing ${name}${s}`);
    PLANS.set(f, P);
    onMap(z, bad, 'beach');
    if (!lvt && f.kind !== 'boat') bad(': kind must be lvt or boat');
    if (!(f.from < f.until)) bad(' needs from before until');
    if (!(Number.isInteger(f.craft) && f.craft >= 1)) bad(' needs craft, a whole number of one or more');
    if (typeof f.h !== 'number') bad(' needs h, the heading of the run-in');
    if (P.problems.length) continue;

    const groups = [];
    for (const id of f.units ?? []) {
      const u = byId.get(id);
      if (!u) { bad(`: no unit ${id}`); continue; }
      if (taken.has(id)) { bad(`: ${id} is already in ${taken.get(id)}`); continue; }
      taken.set(id, `landing ${name}`);
      const k = u.keys, at = k.findLastIndex(q => q.t <= f.from), ri = k.findIndex(q => q.t > f.from && q.state !== 'hidden');
      if (at >= 0 && k[at].state !== 'hidden') { bad(`: ${id} is on the map when the first craft lands`); continue; }
      if (ri < 0) { bad(`: ${id} never forms up`); continue; }
      if (k[ri].t < f.until) { bad(`: ${id} forms up at ${fmtTime(k[ri].t)}, before the last craft is in at ${fmtTime(f.until)}`); continue; }
      const pose = unitAt(u, k[ri].t), m = perDot(u, b.menPerDot), dot = dots(u, pose, b.menPerDot);
      const lost = Math.max(0, Math.floor((ri ? k[ri - 1].strength : u.strength) / m) - Math.floor(pose.strength / m));
      groups.push({ id, side: u.side, tu: k[ri].t, dot, lost, n: dot.length / 2 + lost, i0: 0, i1: 0 });
    }
    if (!groups.length) { if (!(f.units ?? []).length) bad(' needs units'); continue; }

    // The beach in the run-in's frame: `a` along the heading, `c` across it, from the beach's middle.
    const h = (f.h * Math.PI) / 180, alongX = Math.sin(h), alongY = Math.cos(h), acrossX = alongY, acrossY = -alongX;
    const ox = z.reduce((s, p) => s + p[0], 0) / z.length, oy = z.reduce((s, p) => s + p[1], 0) / z.length, at = (a, c) => [ox + alongX * a + acrossX * c, oy + alongY * a + acrossY * c];
    let aLo = Infinity, aHi = -Infinity, cLo = Infinity, cHi = -Infinity;
    for (const [x, y] of z) { const a = (x - ox) * alongX + (y - oy) * alongY, c = (x - ox) * acrossX + (y - oy) * acrossY; aLo = Math.min(aLo, a); aHi = Math.max(aHi, a); cLo = Math.min(cLo, c); cHi = Math.max(cHi, c); }
    const toEdge = (x, y, dx, dy) => { let d = Infinity; for (const [o, v] of [[x, dx], [y, dy]]) if (v) d = Math.min(d, ((v > 0 ? half : -half) - o) / v); return Math.max(0, d); };
    const rnd = mulberry32(hash(`${name}|${f.from}`)), K = f.craft, speed = (f.knots ?? CRAFT[f.kind].knots) * KNOT, boats = new Float64Array(K * BOAT.stride), lanes = new Float64Array(K);
    for (let q = 0; q < K; q++) {
      const tk = f.from + rnd() * (f.until - f.from), w = (cHi - cLo) * 0.9, c = cLo + (cHi - cLo) * 0.05 + (w * (q + 0.5 + (rnd() - 0.5) * 0.6)) / K;
      const standing = lvt ? [] : reefs.filter(r => (r.from ?? -Infinity) <= tk && tk < (r.until ?? Infinity) && r.poly?.length >= 3);
      let beach = null, reef = null;
      for (let a = aLo - RUN_M; a <= aHi && beach == null; a += SCAN_M) {
        const [x, y] = at(a, c);
        if (reef == null && standing.some(r => inZone(r.poly, x, y))) reef = a;
        if (inZone(z, x, y)) beach = a;
      }
      beach ??= (aLo + aHi) / 2;
      const stop = reef != null && reef < beach ? reef : beach, [sx, sy] = at(stop, c), o = q * BOAT.stride;
      boats[o + BOAT.stopX] = sx; boats[o + BOAT.stopY] = sy; boats[o + BOAT.stopAt] = tk; boats[o + BOAT.reef] = stop < beach ? beach - stop : 0;
      boats[o + BOAT.run] = Math.min(RUN_M, toEdge(sx, sy, -alongX, -alongY) + RUN_PAST_EDGE_M);
      lanes[q] = c;
    }

    const N = groups.reduce((s, g) => s + g.n, 0), men = new Float64Array(N * LAND.stride), fallen = [];
    let s = 0;
    for (const g of groups) {
      g.i0 = s;
      let late = -Infinity;
      for (let j = 0, d = 0; j < g.n; j++, s++) {
        const q = Math.min(K - 1, Math.floor(((s + rnd()) / N) * K)), ob = q * BOAT.stride, wade = boats[ob + BOAT.reef], lost = Math.floor(((j + 1) * g.lost) / g.n) > Math.floor((j * g.lost) / g.n);
        const ja = (rnd() - 0.5) * 6, jc = (rnd() - 0.5) * 8, ex = boats[ob + BOAT.stopX] + alongX * ja + acrossX * jc, ey = boats[ob + BOAT.stopY] + alongY * ja + acrossY * jc;
        const shx = ex + alongX * wade, shy = ey + alongY * wade, te = boats[ob + BOAT.stopAt] + EXIT_S + rnd() * EXIT_SPREAD_S;
        late = Math.max(late, te + wade / WADE_MAX_M_PER_S);
        const ta = te + Math.min(wade / WADE_M_PER_S, Math.max(0, g.tu - te) * 0.7), px = lost ? shx : g.dot[2 * d], py = lost ? shy : g.dot[2 * d + 1];
        if (!lost) d++;
        const tg = Math.max(ta, Math.min(ta + GATHER_MIN_S * rnd(), (ta + g.tu) / 2)), tr = arrival(tg, g.tu, Math.hypot(px - shx, py - shy), rnd()), o = s * LAND.stride;
        // A man lost is shot down in the water on his way in, or on the beach just after he lands.
        const tl = lost ? (wade ? te + rnd() * (ta - te) : te + rnd() * 30) : g.tu;
        if (lost) { const e = ta > te ? Math.min(1, (tl - te) / (ta - te)) : 1; fallen.push({ t: tl, x: ex + (shx - ex) * e, y: ey + (shy - ey) * e, side: g.side }); }
        men[o + LAND.exitX] = ex; men[o + LAND.exitY] = ey; men[o + LAND.shoreX] = shx; men[o + LAND.shoreY] = shy; men[o + LAND.placeX] = px; men[o + LAND.placeY] = py;
        men[o + LAND.exitAt] = te; men[o + LAND.ashoreAt] = ta; men[o + LAND.setOffAt] = tg; men[o + LAND.arriveAt] = tr; men[o + LAND.formedAt] = g.tu; men[o + LAND.goneAt] = tl;
      }
      g.i1 = s;
      if (late > g.tu) bad(`: ${g.id} forms up at ${fmtTime(g.tu)}, but its last men cannot be ashore before ${fmtTime(Math.ceil(late / 60) * 60)}`);
    }
    const formed = Math.max(f.until, ...groups.map(g => g.tu));
    let t0 = Infinity, end = formed;
    for (let q = 0; q < K; q++) {
      const o = q * BOAT.stride, tk = boats[o + BOAT.stopAt], run = boats[o + BOAT.run] / speed;
      t0 = Math.min(t0, tk - run);
      if (!lvt) end = Math.max(end, tk + UNLOAD_S + BACK_M / BACK_M_PER_S + run);
    }
    Object.assign(P, { lvt, t0, end, formed, speed, h: f.h, alongX, alongY, k: K, boats, men, groups, fallen,
      out: { kind: f.kind, side: groups[0].side, craft: new Float32Array(K * 4), nCraft: 0, men: new Float32Array(N * 3), nMen: 0 } });
    f.sea = [t0, end];
  }
}

/**
 * Landing `f` at battle time t, in world metres, or null outside f.sea. Pure in t, so scrubbing and screenshot links work.
 * Writes into the plan's own frame and returns it: read it before the next call for the same landing.
 * @typedef {{ kind: 'lvt'|'boat', side: string,
 *   craft: Float32Array, nCraft: number, // [x, y, h, state] each craft: state 0 running in, 1 stopped (beached or on the reef), 2 running out
 *   men: Float32Array, nMen: number }} LandingFrame // [x, y, wet] a dot's men out of their craft: wet 1 wading, 0 on the beach
 * @returns {LandingFrame | null}
 */
export function landingAt(f, t) {
  const P = PLANS.get(f);
  if (!P?.out || t < P.t0 || t >= P.end) return null;
  const D = P.out, B = P.boats, m = P.men, v = P.speed;
  D.nCraft = D.nMen = 0;
  for (let q = 0; q < P.k; q++) {
    const o = q * BOAT.stride, tk = B[o + BOAT.stopAt], run = B[o + BOAT.run];
    if (t < tk - run / v) continue;
    let d = 0, h = P.h, st = 1; // d: metres back out to sea from where it stopped
    if (t < tk) { d = (tk - t) * v; st = 0; }
    else if (P.lvt) { if (t >= P.formed) continue; }
    else if (t >= tk + UNLOAD_S) {
      const e = t - tk - UNLOAD_S, back = BACK_M / BACK_M_PER_S;
      st = 2;
      if (e < back) d = e * BACK_M_PER_S; // stern first, off the reef or the sand
      else { d = BACK_M + (e - back) * v; h = (P.h + 180) % 360; if (d > run) continue; }
    }
    const w = D.nCraft++ * 4;
    D.craft[w] = B[o + BOAT.stopX] - P.alongX * d; D.craft[w + 1] = B[o + BOAT.stopY] - P.alongY * d; D.craft[w + 2] = h; D.craft[w + 3] = st;
  }
  for (const g of P.groups) {
    if (t >= g.tu) continue;
    for (let i = g.i0; i < g.i1; i++) {
      const o = i * LAND.stride, te = m[o + LAND.exitAt], ta = m[o + LAND.ashoreAt];
      if (t < te || t >= m[o + LAND.goneAt]) continue;
      const w = D.nMen++ * 3;
      if (t < ta) {
        const e = (t - te) / (ta - te);
        D.men[w] = m[o + LAND.exitX] + (m[o + LAND.shoreX] - m[o + LAND.exitX]) * e; D.men[w + 1] = m[o + LAND.exitY] + (m[o + LAND.shoreY] - m[o + LAND.exitY]) * e; D.men[w + 2] = 1;
        continue;
      }
      const tg = m[o + LAND.setOffAt], tr = m[o + LAND.arriveAt], e = t <= tg ? 0 : t >= tr ? 1 : smooth01((t - tg) / (tr - tg));
      D.men[w] = m[o + LAND.shoreX] + (m[o + LAND.placeX] - m[o + LAND.shoreX]) * e; D.men[w + 1] = m[o + LAND.shoreY] + (m[o + LAND.placeY] - m[o + LAND.shoreY]) * e; D.men[w + 2] = 0;
    }
  }
  return D;
}

// A cave or tunnel position is a feature, not a unit (docs/adr/0026-cave-and-tunnel-defence.md): the mouths it fights
// from, each [x, y, h] with h the way it fires; the side that holds it; the units the record puts in it; and the spans
// when it fires. It never moves or shows a unit. Its garrison keeps its own keys, hidden while it is underground, and a
// unit that comes out of it while it stands comes out within SORTIE_M of a mouth.
export const SORTIE_M = 250;
function planCaves(b) {
  for (const f of b.features ?? []) {
    if (f.type !== 'cave') continue;
    f.fire = (Array.isArray(f.fire) ? f.fire : []).map(s => ({ from: s.from == null ? null : parseTime(s.from), until: s.until == null ? null : parseTime(s.until) }));
    if (f.sealed != null) f.sealed = parseTime(f.sealed);
  }
}
// What a cave shows at battle time t: 'quiet', 'firing', 'sealed', or null outside its `from` and `until`.
export function caveAt(f, t) {
  if ((f.from != null && t < f.from) || (f.until != null && t >= f.until)) return null;
  if (f.sealed != null && t >= f.sealed) return 'sealed';
  return f.fire.some(s => s.from <= t && t < s.until) ? 'firing' : 'quiet';
}
function caveProblems(b, f, byId, inMap) {
  const p = [], name = `cave ${f.name ?? ''}`.trim(), isMouth = m => Array.isArray(m) && m.length === 3 && m.every(Number.isFinite);
  if (!b.sides[f.side]) p.push(`${name}: unknown side ${f.side}`);
  if (!(f.mouths?.length >= 1)) p.push(`${name} needs mouths, each [x, y, h]`);
  for (const m of f.mouths ?? []) {
    if (!isMouth(m)) p.push(`${name}: a mouth is [x, y, h], not ${JSON.stringify(m)}`);
    else if (!inMap(m[0], m[1])) p.push(`${name}: mouth off map (${m[0]}, ${m[1]})`);
  }
  if (!f.fire.length && !(f.units ?? []).length) p.push(`${name} needs units or fire: the garrison the record names, or when it fired`);
  const t0 = f.from ?? b.startT, t1 = Math.min(f.until ?? Infinity, f.sealed ?? Infinity, b.endT);
  if (f.sealed != null && (f.sealed < t0 || f.sealed > Math.min(f.until ?? Infinity, b.endT))) p.push(`${name}: sealed at ${fmtTime(f.sealed)}, outside its own time`);
  for (const s of f.fire) {
    if (s.from == null || s.until == null || !(s.from < s.until)) p.push(`${name}: each fire needs from before until`);
    else if (s.from < t0 || s.until > t1) p.push(`${name}: fire from ${fmtTime(s.from)} to ${fmtTime(s.until)} runs outside the cave's time (shown from ${fmtTime(t0)}, sealed or gone at ${fmtTime(t1)})`);
  }
  const mouths = (f.mouths ?? []).filter(isMouth);
  for (const id of f.units ?? []) {
    const u = byId.get(id);
    if (!u) { p.push(`${name}: no unit ${id}`); continue; }
    if (u.side !== f.side) p.push(`${name}: ${id} is on side ${u.side}, not ${f.side}`);
    u.keys.forEach((k, i) => { // each time the garrison comes into sight while the cave stands, it comes out of a mouth
      const appears = k.state !== 'hidden' && (i ? u.keys[i - 1].state === 'hidden' : k.t > b.startT);
      if (!appears || k.t < t0 || k.t >= t1 || !mouths.length) return;
      const d = Math.min(...mouths.map(m => Math.hypot(k.x - m[0], k.y - m[1])));
      if (d > SORTIE_M) p.push(`${name}: ${id} comes out at ${fmtTime(k.t)} ${Math.round(d)} m from the nearest mouth, more than ${SORTIE_M} m`);
    });
  }
  return p;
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

// Data problems as strings; empty means valid. Call after normalizeBattle. `band` is the battle's band.json, if it has
// one: it must share the map's origin, which centres it on the map, and be wider than the map by two of its cells a side.
export function validate(b, terrain, band = null) {
  const p = [];
  for (const k of ['id', 'name', 'date', 'place', 'origin', 'extent', 'start', 'end', 'sides', 'units']) if (b[k] == null) p.push(`missing ${k}`);
  if (p.length) return p;
  const half = b.extent / 2, inMap = (x, y) => Math.abs(x) <= half && Math.abs(y) <= half;
  // A ship keeps to the water the map draws: the ground at or below `water`, or a water polygon standing at the time.
  const grid = terrain && b.units.some(u => u.type === 'ship') ? terrainGrid(terrain, b.extent) : null, pools = (b.features ?? []).filter(f => f.type === 'water' && f.poly);
  const afloat = (x, y, t) => (b.water != null && grid.sample(grid.Z, x, y) <= b.water) || pools.some(f => (f.from ?? -Infinity) <= t && t <= (f.until ?? Infinity) && inZone(f.poly, x, y));
  const ids = new Set(), byId = new Map(b.units.map(u => [u.id, u]));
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
    if (f.type === 'gunfire') {
      if (!(f.at && f.from != null && f.until != null)) p.push(`gunfire ${f.name ?? ''} needs at, from and until`);
      else if (!(f.from < f.until)) p.push(`gunfire ${f.name ?? ''} needs from before until`);
      else if (!inMap(f.at[0], f.at[1])) p.push(`gunfire ${f.name ?? ''}: target off map (${f.at[0]}, ${f.at[1]})`);
    }
    if (['drop', 'landing', 'reef'].includes(f.type)) p.push(...(PLANS.get(f)?.problems ?? []));
    if (f.type === 'cave') p.push(...caveProblems(b, f, byId, inMap));
  }
  for (const e of b.events) {
    if (e.t < b.startT || e.t > b.endT) p.push(`event "${e.title}": outside battle clock`);
    if (e.at && !inMap(e.at[0], e.at[1])) p.push(`event "${e.title}": focus off map`);
  }
  if (b.events[0]?.joined) p.push(`event "${b.events[0].title}": the first chapter has no line before it to join`);
  b.events.forEach((e, i) => { // cues: words of the chapter's line tied to a moment of the battle, a sound, or both (ADR-0038)
    if (e.cues == null) return;
    if (!Array.isArray(e.cues)) return void p.push(`event "${e.title}": cues must be a list`);
    let n = i + 1;
    while (b.events[n]?.joined) n++;
    const script = e.narration || e.text || '', end = b.events[n]?.t ?? b.endT;
    let place = -1, time = e.t;
    for (const c of e.cues) {
      const name = `event "${e.title}" cue "${c?.at}"`, at = typeof c?.at === 'string' ? cuePlace(script, c.at) : -1;
      if (at < 0) { p.push(`${name}: its words must stand once in the chapter's line, as whole words`); continue; }
      if (at <= place) p.push(`${name}: cues go in the order their words are spoken`);
      place = at;
      if (c.t == null && !c.sound) p.push(`${name}: needs a time (t), a sound, or both`);
      if (c.take != null && !c.sound) p.push(`${name}: a take needs the sound it stands for`);
      if (c.take != null && !/^[a-z0-9-]+\/[\w.-]+\.m4a$/.test(c.take)) p.push(`${name}: take must be "<era or common>/<file>.m4a"`);
      if (c.shift != null && !(c.take != null && Number.isFinite(c.shift) && c.shift !== 0 && Math.abs(c.shift) <= CUE_SHIFT)) p.push(`${name}: shift is the seconds a take sounds after its words (before them when negative), at most ${CUE_SHIFT} either way`);
      if (c.hold != null && !(c.take != null && Number.isFinite(c.hold) && c.hold > 0 && c.hold <= CUE_HOLD)) p.push(`${name}: hold is the seconds its take goes on sounding, repeating as it must, at most ${CUE_HOLD}, and needs a take`);
      const u = c.unit == null ? null : byId.get(c.unit);
      if (c.unit != null && !u) p.push(`${name}: unknown unit ${c.unit}`);
      if (c.state != null && (!u || c.t == null)) p.push(`${name}: a state needs a unit and a time`);
      if (c.t == null) continue;
      if (!Number.isFinite(c.t) || c.t < e.t || c.t >= end) p.push(`${name}: its time is outside the chapter`);
      // At the chapter's own start the clock reaches the cue as the line before ends, before this line is read, and the
      // page would sound the take there by the clock. Set it a moment later, while this line is read.
      else if (c.take != null && c.t === e.t) p.push(`${name}: a cue with a take must come after the chapter's start, or it sounds between two lines`);
      else if (c.t < time) p.push(`${name}: its time is before the cue ahead of it, so the clock cannot follow the voice`);
      else time = c.t;
      if (u && Number.isFinite(c.t)) {
        const pose = unitAt(u, c.t);
        if (!pose) p.push(`${name}: ${c.unit} is not on the map then`);
        else if (c.state != null && pose.state !== c.state) p.push(`${name}: ${c.unit} is ${pose.state} then, not ${c.state}`);
      }
    }
  });
  if (terrain) {
    if (terrain.z.length !== terrain.cols * terrain.rows) p.push('terrain: z length does not match cols*rows');
    if (Math.abs(terrain.cols * terrain.spacing - b.extent) > 1) p.push(`terrain: covers ${terrain.cols * terrain.spacing} m but battle extent is ${b.extent} m`);
  }
  if (band) {
    const o = band.origin, at = terrain?.origin ?? b.origin, S = bandSide(band);
    if (![band.cols, band.rows].every(n => Number.isInteger(n) && n >= 2) || !(band.spacing > 0 && Number.isFinite(band.spacing))) p.push(`band: needs whole cols and rows of 2 or more and a spacing over 0 (${band.cols} by ${band.rows} at ${band.spacing} m)`);
    else if (band.z?.length !== band.cols * band.rows) p.push('band: z length does not match cols*rows');
    else if (!band.z.every(Number.isFinite)) p.push('band: z holds a value that is not a number');
    if (band.cols !== band.rows) p.push(`band: ${band.cols} by ${band.rows} cells, not square`);
    if (!o || !at || ![o.lat, o.lon, at.lat, at.lon].every(Number.isFinite) || Math.abs(o.lat - at.lat) > 1e-6 || Math.abs(o.lon - at.lon) > 1e-6) p.push(`band: origin ${o?.lat}, ${o?.lon} is not the map's ${at?.lat}, ${at?.lon}, so it is not centred on the map`);
    if (!(S >= b.extent + 4 * band.spacing)) p.push(`band: covers ${S} m, not wider than the map's ${b.extent} m by two of its cells a side`);
  }
  return p;
}

// ---------- the unit card's place (ADR-0041) ----------

// The ring round a unit's body on screen: a circle on the body's middle, wide enough to take in its corners. `s` is the
// body as app.js draws it: the middle of its front edge (x, y), its width w and depth h, and its heading a; its front
// edge is at y = -2 in its own frame and its ranks run back to y = h + 1.
export function ringOf(s) {
  const mid = (s.h - 1) / 2, c = Math.cos(s.a), n = Math.sin(s.a);
  return { x: s.x - n * mid, y: s.y + c * mid, r: Math.max(18, Math.hypot(s.w / 2, (s.h + 3) / 2) + 8) };
}

// The eight places the card may stand round its unit, east first and on round the compass.
export const CARD_SIDES = [[1, 0], [1, 1], [0, 1], [-1, 1], [-1, 0], [-1, -1], [0, -1], [1, -1]].map(([x, y]) => { const d = Math.hypot(x, y); return [x / d, y / d]; });
export const CARD_LEAD = [44, 120, 220, 340];
export const CARD_SLIDE = [0, -0.25, 0.25, -0.4, 0.4]; // how far, in card widths or heights, a card beside or above its unit may slide along that side to clear something // px of leader line between the ring and the card, before the card is pushed to fit: near first, farther out to clear a crowd

// Where the card stands beside its unit. `ring` is the unit's ring on screen ({x, y, r}), `size` the card's [w, h],
// `room` the rect it must keep inside ({l, t, r, b}), `avoid` the rects it should keep off, each {l, t, r, b, w} with
// w what a pixel of cover costs, and `prev` the side it stood on last frame, or null. Each of the eight sides, at each
// of the CARD_LEAD distances, puts the card's near corner or edge that far past the ring, slid along that side by each
// of the CARD_SLIDE amounts when the side is straight, then pushes it inside the room. A side scores what it covers
// (the ring, its arcs and glow at 40 a pixel, so the unit is never covered while another side is free), how far it was pushed or slid and how long
// its leader runs (dearer the longer it runs, so a far spot wins only to clear a crowd); a slight lean to the east and the south keeps the choice steady between equal sides, and the side
// already in use wins unless another is clearly better, so the card does not hop as units move. Returns the card's top
// left corner, its side, and the leader: from the ring's edge to the nearest point of the card.
export function cardSpot(ring, size, room, avoid = [], prev = null) {
  const [w, h] = size, fit = (v, lo, hi) => (hi < lo ? (lo + hi) / 2 : Math.max(lo, Math.min(hi, v)));
  const cover = (x, y, q) => Math.max(0, Math.min(x + w, q.r) - Math.max(x, q.l)) * Math.max(0, Math.min(y + h, q.b) - Math.max(y, q.t));
  const out = ring.r + 16, me = { l: ring.x - out, t: ring.y - out, r: ring.x + out, b: ring.y + out, w: 40 }; // the ring with its turning arcs and glow
  let best = null;
  CARD_SIDES.forEach(([dx, dy], i) => CARD_LEAD.forEach(far => (i % 2 ? [0] : CARD_SLIDE).forEach(slide => {
    const d = ring.r + far, ax = ring.x + dx * d, ay = ring.y + dy * d; // the near corner or edge's middle
    const x0 = ax - w / 2 + (Math.sign(Math.round(dx * 2)) * w) / 2 + (dx ? 0 : slide * w), y0 = ay - h / 2 + (Math.sign(Math.round(dy * 2)) * h) / 2 + (dy ? 0 : slide * h);
    const x = fit(x0, room.l, room.r - w), y = fit(y0, room.t, room.b - h);
    const lead = leader(ring, x, y, w, h);
    let score = cover(x, y, me) * me.w + Math.hypot(x - x0, y - y0) * 30 + lead.len * 20 + Math.max(0, lead.len - 60) ** 2 / 10 + Math.abs(slide) * (dx ? h : w) * 8 + (i % 2 ? 300 : 0) + (dx < 0 ? 200 : 0) + (dy < 0 ? 150 : 0);
    for (const q of avoid) score += cover(x, y, q) * q.w;
    if (i === prev) score = score * 0.8 - 1500;
    if (!best || score < best.score) best = { x, y, side: i, score, lead };
  })));
  return best;
}

// The leader from the ring's edge to the card's nearest point, and its length past the ring (0 when the card covers the
// ring's middle).
export function leader(ring, x, y, w, h) {
  const nx = Math.max(x, Math.min(x + w, ring.x)), ny = Math.max(y, Math.min(y + h, ring.y)), dx = nx - ring.x, dy = ny - ring.y, d = Math.hypot(dx, dy);
  if (d <= ring.r) return { from: [ring.x, ring.y], to: [nx, ny], len: 0 };
  return { from: [ring.x + (dx / d) * ring.r, ring.y + (dy / d) * ring.r], to: [nx, ny], len: d - ring.r };
}
