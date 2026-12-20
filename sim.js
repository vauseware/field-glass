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
// Hour, minute, and for a dated time its day and month index, for the sheets' clocks.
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

// Parse times, sort keys and carry missing key fields forward.
export function normalizeBattle(b) {
  b.startT = parseTime(b.start);
  b.endT = parseTime(b.end);
  b.sunriseT = b.sunrise == null ? null : parseTime(b.sunrise);
  b.sunsetT = b.sunset == null ? null : parseTime(b.sunset);
  b.lapse ??= Math.min(7200, (b.speed ?? 10) * 6); // clock rate for quiet stretches
  b.menPerDot ??= 10;
  for (const f of [...(b.features ?? []), ...(b.tints ?? [])]) { if (f.from != null) f.from = parseTime(f.from); if (f.until != null) f.until = parseTime(f.until); }
  for (const u of b.units) {
    let x = 0, y = 0, h = 0, strength = u.strength, state = 'line', aim;
    u.keys = (u.keys ?? []).map(k => ({ ...k, t: parseTime(k.t) })).sort((p, q) => p.t - q.t);
    for (const k of u.keys) {
      x = k.x ?? x; y = k.y ?? y; h = k.h ?? h; strength = k.strength ?? strength; state = k.state ?? state;
      Object.assign(k, { x, y, h, strength, state, fire: k.fire ?? fireLevel(state) });
      aim = k.aim ?? (k.fire > 0 ? aim : null);
      if (aim) k.aim = aim;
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
  for (const f of b.features ?? []) { const P = PLANS.get(f); if (P?.end != null) raw.push([P.t0, P.end]); } // a drop or a landing's run-in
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

// One playback step: dt real seconds at this speed, hurrying through quiet stretches when `lapse` is set (the page always sets it) but never
// past the start of the next action. Returns [new battle time, lapsing].
export function advance(b, t, dt, speed, lapse) {
  const [busy, until] = activity(b, t), lapsing = lapse && !busy && b.lapse > speed;
  let n = t + dt * (lapsing ? b.lapse : speed);
  if (lapsing && n > until) n = until;
  return [Math.min(n, b.endT), lapsing];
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

// At high rates one frame can span several sound cues. Show each distinct
// cue time once. The next frame still samples the original elapsed time.
export function soundFrame(ev, previous, target, heard) {
  for (const cue of ev.cues ?? []) {
    if (cue.take && cue.t != null && previous < cue.t && cue.t < target && !heard.has(cue)) return cue.t;
  }
  return target;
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
// The battle clock at each step of the replay, for the sheets below. `said` is the real second each recorded line
// starts at, `first` the real second each chapter comes on screen, `clockAt(now)` the battle time at a real second, and
// `passed(t)` the last real second the clock is at t or before it: an action starts as the clock goes past. `passed` is
// null when the battle ends first.
function traced(b, lines, follow = true, dt = 1 / 30) {
  const trace = [[0, b.startT]], first = [];
  let said = [];
  walk(b, (i, d, s) => { if (i >= 0) first[i] ??= s.now - d; trace.push([s.now, s.t]); said = s.said; }, dt, b.endT, lines, follow);
  const clockAt = now => trace[Math.min(trace.length - 1, Math.max(0, Math.floor(now / dt)))][1]; // the trace is one step apart, so the nearest step before is within dt
  const passed = t => { let lo = 0, hi = trace.length - 1; if (trace[hi][1] <= t) return null; while (lo < hi) { const m = (lo + hi) >> 1; if (trace[m][1] > t) hi = m; else lo = m + 1; } return trace[Math.max(0, lo - 1)][0]; };
  return { said, first, total: trace.at(-1)[0], clockAt, passed };
}
// The cue sheet's timing: for each cue that has a battle time and a moment in its line, how the map keeps to the voice
// as the battle plays (tools/sync-audit.mjs). `lines` are the audio manifest's entries. With `follow` false the clock
// keeps each chapter's pace, as it did before the clock followed the voice. Each row is { i, k, s, t, clock, late, pace }:
// the chapter and the cue, the battle clock as the words are spoken, the real seconds from the words to the action
// (negative when the map showed it first; null when the battle ends first), and the clock's rate in the stretch that
// leads to the words, as a multiple of the chapter's speed.
export function cueSheet(b, lines, follow = true, dt = 1 / 30) {
  const { said, clockAt, passed } = traced(b, lines, follow, dt);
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

// What the map shows start, in battle order, for the replay sheet (tools/replay-audit.mjs). Each row is
// { t, until, kind, units, name, count }. A unit `arrives`, or `forms up` when a drop or a landing brings it, `leaves`,
// takes a state a viewer sees (the state's name), or `moves`: sets off, after standing, on a march of 4% of the map's
// width or more, with `metres` and the time it stops. A dated feature gives one row from its `from` to its `until`; a
// landing's row says whether its craft stop at a reef, so that the men wade. Features alike in every field share a row.
const SEEN = new Set(['skirmish', 'firing', 'charge', 'retreat', 'rout', 'surrender']);
export function actions(b) {
  const out = [], carried = new Set(), alike = new Map(), still = (p, q) => p.x === q.x && p.y === q.y;
  for (const f of b.features ?? []) if (f.type === 'drop' || f.type === 'landing') for (const id of f.units ?? []) carried.add(id);
  for (const u of b.units) for (let i = 0, k = u.keys; i < k.length; i++) {
    const a = k[i - 1], c = k[i], was = a ? a.state : 'hidden';
    if (c.state === 'hidden') { if (was !== 'hidden') out.push({ t: c.t, kind: 'leaves', units: [u.id] }); continue; }
    if (was === 'hidden') { if (c.t > b.startT) out.push({ t: c.t, kind: carried.has(u.id) ? 'forms up' : 'arrives', units: [u.id] }); }
    else if (c.state !== was && SEEN.has(c.state)) out.push({ t: c.t, kind: c.state, units: [u.id] });
    if (!k[i + 1] || still(c, k[i + 1]) || (was !== 'hidden' && !still(a, c))) continue;
    let j = i, metres = 0;
    while (k[j + 1] && k[j].state !== 'hidden' && !still(k[j], k[j + 1])) { metres += Math.hypot(k[j + 1].x - k[j].x, k[j + 1].y - k[j].y); j++; }
    if (metres >= 0.04 * (b.extent ?? Infinity)) out.push({ t: c.t, until: k[j].t, kind: 'moves', units: [u.id], metres: Math.round(metres) });
  }
  const add = r => { const key = [r.kind, r.name, r.t, r.until, r.units].join('|'), same = alike.get(key); if (same) same.count++; else { alike.set(key, r); out.push(r); } };
  for (const f of b.features ?? []) {
    if (f.type === 'cave') {
      for (const s of f.fire) if (s.from != null) add({ t: s.from, until: s.until, kind: 'cave fires', name: f.name, units: [], count: 1 });
      if (f.sealed != null) add({ t: f.sealed, kind: 'cave sealed', name: f.name, units: [], count: 1 });
    }
    if (f.from == null && f.until == null) continue;
    const r = { t: f.from ?? f.until, until: f.from == null ? undefined : f.until, kind: f.type === 'drop' ? `${f.kind} drop` : f.type === 'landing' ? `${f.kind} landing` : `${f.type ?? 'name'}${f.from == null ? ' goes' : ''}`, name: f.name, units: f.units ?? [], count: 1 };
    if (f.type === 'landing') { const boats = PLANS.get(f)?.boats; r.craft = f.craft; r.reef = !!boats && boats.some((v, q) => q % BOAT.stride === BOAT.reef && v > 0); }
    add(r);
  }
  for (const f of b.tints ?? []) if (f.from != null) add({ t: f.from, until: f.until, kind: 'weather', name: f.name, units: [], count: 1 });
  return out.sort((p, q) => p.t - q.t);
}

// How each chapter plays with its recorded lines, for the replay sheet. `chapters[i]` is { start, end, frame, pace }:
// the real seconds the chapter is on screen from and to, the longer side of Follow's frame in metres, and one sample
// for each real second, { s, t, rate, unit, share, said }. `rate` is the battle seconds that pass in that second,
// `unit` the unit inside the frame that moves farthest in it, `share` how far, as a share of the frame, and `said`
// whether the line is still being read. `shows(t)` is the real second the map shows battle time t.
export function replaySheet(b, lines = null, dt = 1 / 30) {
  const { first, total, clockAt, passed } = traced(b, lines, true, dt), STEPS = 5;
  const chapters = b.events.map((ev, i) => {
    const start = first[i] ?? total, end = first.slice(i + 1).find(x => x != null) ?? total, box = chapterBox(b, ev), pace = [];
    const frame = box ? Math.max(box.x1 - box.x0, box.y1 - box.y0) : b.extent, seconds = typeof lines?.[i] === 'number' ? lines[i] : lines?.[i]?.seconds;
    const inside = p => !box || (p.x >= box.x0 && p.x <= box.x1 && p.y >= box.y0 && p.y <= box.y1);
    for (let n = start; end - n >= 0.25; n += 1) {
      const span = Math.min(1, end - n);
      let unit = null, far = 0;
      for (const u of b.units) {
        let p = unitAt(u, clockAt(n)), d = 0;
        for (let q = 1; p && q <= STEPS; q++) { const r = unitAt(u, clockAt(n + (span * q) / STEPS)); if (!r || !inside(r)) { d = 0; break; } d += Math.hypot(r.x - p.x, r.y - p.y); p = r; }
        if (d > far) { far = d; unit = u.id; }
      }
      pace.push({ s: n - start, t: clockAt(n), rate: (clockAt(n + span) - clockAt(n)) / span, unit, share: far / span / frame, said: seconds != null && n - start < seconds });
    }
    return { start, end, frame, pace };
  });
  return { chapters, total, shows: passed };
}

// ---------- the caption strip ----------

// Which page of a chapter's story shows at battle time t. The chapter's playing time, counted as playTime counts it
// (1/30 s steps of advance() at the chapter's speed, quiet stretches hurried), is shared among its pages by `weights`, their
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
  if (!c || c.t <= a.t) return { x: a.x, y: a.y, h: a.h, strength: a.strength, state: a.state, fire: a.fire, aim: a.aim, moving: false, ...form };
  const f = (t - a.t) / (c.t - a.t), span = Math.min(c.t - a.t, TURN);
  const g = Math.min(1, Math.max(0, (a.turnFirst ? t - a.t : t - c.t + span) / span));
  return { x: lerp(a.x, c.x, f), y: lerp(a.y, c.y, f), h: lerpAngle(a.h, c.h, g * g * (3 - 2 * g)), strength: lerp(a.strength, c.strength, f), state: a.state, fire: a.fire, aim: a.aim,
    moving: a.x !== c.x || a.y !== c.y, ...form };
}

const grow = (bx, x0, y0, x1, y1) => (bx ? { x0: Math.min(bx.x0, x0), y0: Math.min(bx.y0, y0), x1: Math.max(bx.x1, x1), y1: Math.max(bx.y1, y1) } : { x0, y0, x1, y1 });
const focusBox = (b, ev) => { const r = (ev.view ?? b.extent * 0.6) / 2; return { x0: ev.at[0] - r, y0: ev.at[1] - r, x1: ev.at[0] + r, y1: ev.at[1] + r }; };
// World box {x0,y0,x1,y1} for the camera at t: the chapter's focus, sliding toward the next chapter's over the last `ahead`
// seconds before it, joined by every nearby unit that moves or fights at any time in the next `ahead` seconds, so marching columns
// stay in frame and the camera is already looking where they are going. Nearby is within half a focus width of the focus:
// the fight on another part of the field is another chapter's story. Null when there is nothing to frame. The focus
// stops at the map's edge (nothing happens off the sheet).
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
  return bx && { x0: bx.x0 - pad, y0: bx.y0 - pad, x1: bx.x1 + pad, y1: bx.y1 + pad };
}

// The margin chapterBox leaves round the action.
const MARGIN = 0.15;
function withMargin(a) {
  const m = MARGIN * Math.max(a.x1 - a.x0, a.y1 - a.y0);
  return { x0: a.x0 - m, y0: a.y0 - m, x1: a.x1 + m, y1: a.y1 + m };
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
// SPRING, or more for a move the viewer asked for.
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

// The picture and the flyby pan share one pass. A seek opens just before the lead aircraft crosses.
export const AIR_PASS = 7; // seconds of play
export const airPhase = clock => clock / AIR_PASS + 0.46;
export const airReach = (f, zoom) => Math.max(280, (f.spread ?? 150) * 8 * zoom);

// A drop is cosmetic: its units' keys alone say where and when each one has formed (docs/adr/0011-airborne-drops.md).
const CANOPY_FALL_S = 90, GLIDER_APPROACH_MAX_S = 900; // how long before `from` a drop's first canopy or glider is in the air
const GATHER_MIN_S = 90;
const WALK_M_PER_S = 1.2;
const STREAM = { mPerRealS: 300, pastEdgeM: 600, reachM: 5000 };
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
    if (!Number.isInteger(f.craft) || f.craft < 1) bad(' needs craft');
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
      const formed = k[ri].t, pose = unitAt(u, formed), mpd = b.menPerDot ?? 10;
      const places = dots(u, pose, mpd), before = k[ri - 1]?.strength ?? u.strength;
      const lost = Math.max(0, Math.floor((before ?? pose.strength) / perDot(u, mpd)) - Math.floor(pose.strength / perDot(u, mpd)));
      groups.push({ formed, dots: places, lost, n: places.length / 2 + lost });
    }

    // Keep the replay and sound span independent of the illustrated flight paths.
    const h = ((f.h ?? 0) * Math.PI) / 180, alongX = Math.sin(h), alongY = Math.cos(h);
    const ox = z.reduce((s, p) => s + p[0], 0) / z.length, oy = z.reduce((s, p) => s + p[1], 0) / z.length;
    const edge = s => { let d = Infinity; for (const [o, u] of [[ox, alongX * s], [oy, alongY * s]]) if (u) d = Math.min(d, ((u > 0 ? half : -half) - o) / u); return Math.min(d + STREAM.pastEdgeM, STREAM.reachM); };
    const track = edge(-1) + edge(1);
    P.lift = planLift(b, f, groups, alongX, alongY);
    const end = Math.max(P.lift.formed, f.until + (track / STREAM.mPerRealS) * (eventAt(b, f.until)?.speed ?? defaultSpeed(b)));
    Object.assign(P, { t0: f.from - (para ? CANOPY_FALL_S : GLIDER_APPROACH_MAX_S), end });
    f.air = [P.t0, end];
  }
}

// One run stands for a group of aircraft. Plan it in battle time, so a seek puts
// the tug, the glider and its passengers at the same point in the landing.
function planLift(b, f, groups, dx, dy) {
  const random = mulberry32(hash(f.name + '|' + f.from)), para = f.kind === 'para';
  const span = f.until - f.from, count = Math.min(f.craft, Math.ceil(span / 120));
  const rate = eventAt(b, f.from)?.speed ?? defaultSpeed(b);
  const speed = Math.max(10, 750 / rate); // metres per battle second
  const zone = f.zone, xs = zone.map(p => p[0]), ys = zone.map(p => p[1]);
  const west = Math.min(...xs), east = Math.max(...xs), south = Math.min(...ys), north = Math.max(...ys);
  const wind = b.wind ?? { x: 0, y: 0 }, drift = 150 / (Math.hypot(wind.x, wind.y) || 1);
  const wx = drift * wind.x + dx * 60, wy = drift * wind.y + dy * 60;
  const runs = [], men = [];
  for (let i = 0; i < count; i++) {
    let x, y;
    for (let j = 0; j < 100; j++) {
      x = lerp(west, east, random()); y = lerp(south, north, random());
      if (inZone(zone, x, y)) break;
      if (j === 99) [x, y] = zone[0];
    }
    const down = f.from + span * (i + .5) / count;
    const turn = para ? 0 : (random() - .5) * .55;
    // A tug continues straight as its glider releases 1,500 m short of touchdown.
    runs.push({ x, y, dx, dy, speed, down, para, wx, wy, turn, release: down - (para ? CANOPY_FALL_S : 2000 / speed) });
  }
  const total = groups.reduce((n, g) => n + g.n, 0);
  let index = 0;
  for (const group of groups) {
    for (let j = 0, dot = 0; j < group.n; j++, index++) {
      const slot = (index + random()) * count / total, run = runs[Math.floor(slot)];
      const lost = Math.floor((j + 1) * group.lost / group.n) > Math.floor(j * group.lost / group.n);
      let x, y, down;
      if (para) {
        // Release a stick along the track. Keep the landing inside the recorded polygon.
        const dt = (slot % 1 - .5) * Math.min(span / count, 700 / speed);
        down = run.down + dt;
        const across = (random() - .5) * 180;
        x = run.x + dx * dt * speed + dy * across;
        y = run.y + dy * dt * speed - dx * across;
        if (!inZone(zone, x, y)) { x = run.x; y = run.y; }
      } else {
        const stop = flightAt(run, run.down + 15);
        x = stop.gx + (random() - .5) * 45;
        y = stop.gy + (random() - .5) * 45;
        down = run.down + 45 + random() * 45;
      }
      const start = Math.max(down, Math.min(down + GATHER_MIN_S + random() * 150, (down + group.formed) / 2));
      const tx = lost ? x : group.dots[dot++], ty = lost ? y : group.dots[dot++];
      const arrive = arrival(start, group.formed, Math.hypot(tx - x, ty - y), random());
      men.push({ run, down, x, y, tx, ty, start, arrive, lost, formed: group.formed });
    }
  }
  return { runs, men, formed: Math.max(f.until, ...groups.map(g => g.formed)) };
}

export const liftFor = f => PLANS.get(f)?.lift;

// A glider loses height and speed after release, then rolls 80 m to a stop.
// The tug stays on its original course. All distances are world metres.
export function flightAt(run, t) {
  const { x, y, dx, dy, wx, wy, para, speed, release, down } = run;
  const d = (t - release) * speed;
  if (para) return { x: x - wx + dx * d, y: y - wy + dy * d };
  const tow = d - 1500 + 620;
  const roll = Math.min(1, Math.max(0, (t - down) / 15));
  // A shallow curve away from the tow, tangent to the landing heading at touchdown.
  const progress = t >= down ? 1 : Math.max(0, d / 2000);
  const turn = run.turn * progress, taxi = 80 * roll * (2 - roll);
  const glide = t < down ? d - 1500 - progress ** 2 * 500 : taxi * Math.cos(turn);
  const across = Math.tan(run.turn) * 500 * progress ** 2 + taxi * Math.sin(turn);
  const offset = Math.tan(run.turn) * 500;
  return { x: x + dx * tow - dy * offset, y: y + dy * tow + dx * offset,
    gx: x + dx * glide + dy * (across - offset), gy: y + dy * glide - dx * (across - offset),
    attached: t < release, height: 1 - progress, turn };
}

export function trooperAt(m, t) {
  if (t < m.down) {
    if (!m.run.para || t < m.down - CANOPY_FALL_S) return null;
    const height = (m.down - t) / CANOPY_FALL_S, p = flightAt(m.run, m.down - CANOPY_FALL_S);
    return { x: lerp(m.x, p.x, height), y: lerp(m.y, p.y, height), height };
  }
  if (m.lost || t >= m.formed) return null;
  const e = t <= m.start ? 0 : t >= m.arrive ? 1 : smooth01((t - m.start) / (m.arrive - m.start));
  return { x: lerp(m.x, m.tx, e), y: lerp(m.y, m.ty, e), height: 0 };
}

// Cast a ray away from the north-west light used by the relief. Step through
// the DEM to find the first ridge it hits, then refine within that cell.
export function shadowDistance(dem, x, y, altitude) {
  const gap = d => altitude - d - dem.sample(dem.Z, x + d * .7071, y - d * .7071);
  let lo = Math.max(0, altitude - dem.zmax);
  if (gap(lo) <= 0) return lo;
  const step = dem.spacing / 2;
  let hi = lo + step;
  while (hi < altitude - dem.zmin && gap(hi) > 0) { lo = hi; hi += step; }
  for (let i = 0; i < 8; i++) {
    const mid = (lo + hi) / 2;
    if (gap(mid) > 0) lo = mid;
    else hi = mid;
  }
  return (lo + hi) / 2;
}

// An amphibious landing is cosmetic as a drop is: its units' keys alone say where and when each one has formed
// (docs/adr/0025-amphibious-landings.md). Each craft runs in on the landing's heading `h` and stops at the beach, or, for
// a boat, at the seaward edge of a reef standing at that time. Its men get out, wade to the beach if the craft stopped
// short of it, and walk to their places in the formed unit. An LVT crawls over a reef; a boat cannot.
const KNOT = 0.5144; // m/s
const CRAFT = { lvt: { knots: 4 }, boat: { knots: 8 } };
const RUN_M = 3000, RUN_PAST_EDGE_M = 200, SCAN_M = 5; // the run-in for replay pacing; how far past the map edge one starts; the scan step
const EXIT_S = 20, EXIT_SPREAD_S = 40; // men start to leave a craft this long after it stops, over this long
const UNLOAD_S = 90, BACK_M = 60, BACK_M_PER_S = 1; // a boat lies this long, backs off stern first, then turns and runs out
const WADE_M_PER_S = 0.5, WADE_MAX_M_PER_S = 1; // a man wading in chest-deep water under fire; the fastest the check allows
const LAND = Object.freeze({ exitX: 0, exitY: 1, shoreX: 2, shoreY: 3, placeX: 4, placeY: 5, exitAt: 6, ashoreAt: 7, setOffAt: 8, arriveAt: 9, goneAt: 10, stride: 11 });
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
    const simultaneous = f.from === f.until && f.from != null;
    if (!simultaneous && !(f.from < f.until)) bad(' needs from before until');
    if (!(Number.isInteger(f.craft) && f.craft >= 1)) bad(' needs craft, a whole number of one or more');
    if (typeof f.h !== 'number') bad(' needs h, the heading of the run-in');
    if (f.knots != null && !(Number.isFinite(f.knots) && f.knots > 0)) bad(' needs a positive speed in knots');
    if (P.problems.length) continue;

    // The beach in the run-in's frame: `a` along the heading, `c` across it, from the beach's middle.
    const h = (f.h * Math.PI) / 180, alongX = Math.sin(h), alongY = Math.cos(h), acrossX = alongY, acrossY = -alongX;
    const ox = z.reduce((s, p) => s + p[0], 0) / z.length, oy = z.reduce((s, p) => s + p[1], 0) / z.length, at = (a, c) => [ox + alongX * a + acrossX * c, oy + alongY * a + acrossY * c];
    let aLo = Infinity, aHi = -Infinity, cLo = Infinity, cHi = -Infinity;
    for (const [x, y] of z) { const a = (x - ox) * alongX + (y - oy) * alongY, c = (x - ox) * acrossX + (y - oy) * acrossY; aLo = Math.min(aLo, a); aHi = Math.max(aHi, a); cLo = Math.min(cLo, c); cHi = Math.max(cHi, c); }

    const groups = [];
    for (const id of f.units ?? []) {
      const u = byId.get(id);
      if (!u) { bad(`: no unit ${id}`); continue; }
      if (taken.has(id)) { bad(`: ${id} is already in ${taken.get(id)}`); continue; }
      taken.set(id, `landing ${name}`);
      const k = u.keys, at = k.findLastIndex(q => simultaneous ? q.t < f.from : q.t <= f.from), ri = k.findIndex(q => q.t >= f.from && q.state !== 'hidden');
      if (at >= 0 && k[at].state !== 'hidden') { bad(`: ${id} is on the map when the first craft lands`); continue; }
      if (ri < 0) { bad(`: ${id} never forms up`); continue; }
      if (k[ri].t < f.until) { bad(`: ${id} forms up at ${fmtTime(k[ri].t)}, before the last craft is in at ${fmtTime(f.until)}`); continue; }
      const pose = unitAt(u, k[ri].t), m = perDot(u, b.menPerDot);
      const lost = Math.max(0, Math.floor((ri ? k[ri - 1].strength : u.strength) / m) - Math.floor(pose.strength / m));
      const atRamp = k[ri].t === f.from;
      // When the sign marks touchdown it can be in the shallows. Move
      // only the men's rally point to the inland side of the beach.
      if (atRamp) {
        const a = (pose.x-ox)*alongX + (pose.y-oy)*alongY;
        const step = Math.max(0, aHi - (aHi-aLo)*.15 - a);
        pose.x += step*alongX;
        pose.y += step*alongY;
      }
      const dot = dots(u, pose, b.menPerDot), tu = atRamp ? f.from + 60 : k[ri].t;
      groups.push({ id, tu, dot, lost, n: dot.length / 2 + lost });
    }
    if (!groups.length) { if (!(f.units ?? []).length) bad(' needs units'); continue; }

    const toEdge = (x, y, dx, dy) => { let d = Infinity; for (const [o, v] of [[x, dx], [y, dy]]) if (v) d = Math.min(d, ((v > 0 ? half : -half) - o) / v); return Math.max(0, d); };
    const rnd = mulberry32(hash(`${name}|${f.from}`)), K = f.craft, speed = (f.knots ?? CRAFT[f.kind].knots) * KNOT, boats = new Float64Array(K * BOAT.stride);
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
      boats[o + BOAT.run] = toEdge(sx, sy, -alongX, -alongY) + RUN_PAST_EDGE_M;
    }

    // At a single recorded touchdown leave most of the minute for the rally.
    const firstExit = simultaneous ? 5 : EXIT_S, spread = simultaneous ? 20 : EXIT_SPREAD_S;
    const N = groups.reduce((s, g) => s + g.n, 0), men = new Float64Array(N * LAND.stride);
    let s = 0;
    for (const g of groups) {
      let late = -Infinity;
      for (let j = 0, d = 0; j < g.n; j++, s++) {
        const q = Math.min(K - 1, Math.floor(((s + rnd()) / N) * K)), ob = q * BOAT.stride, wade = boats[ob + BOAT.reef], lost = Math.floor(((j + 1) * g.lost) / g.n) > Math.floor((j * g.lost) / g.n);
        const ja = (rnd() - 0.5) * 6, jc = (rnd() - 0.5) * 8, ex = boats[ob + BOAT.stopX] + alongX * ja + acrossX * jc, ey = boats[ob + BOAT.stopY] + alongY * ja + acrossY * jc;
        const shx = ex + alongX * wade, shy = ey + alongY * wade, te = boats[ob + BOAT.stopAt] + firstExit + rnd() * spread;
        late = Math.max(late, te + wade / WADE_MAX_M_PER_S);
        const ta = te + Math.min(wade / WADE_M_PER_S, Math.max(0, g.tu - te) * 0.7), px = lost ? shx : g.dot[2 * d], py = lost ? shy : g.dot[2 * d + 1];
        if (!lost) d++;
        const tg = Math.max(ta, Math.min(ta + (simultaneous ? 6 : GATHER_MIN_S) * rnd(), (ta + g.tu) / 2)), tr = arrival(tg, g.tu, Math.hypot(px - shx, py - shy), rnd()), o = s * LAND.stride;
        // A man lost is shot down in the water on his way in, or on the beach just after he lands.
        const tl = lost ? (wade ? te + rnd() * (ta - te) : te + rnd() * 30) : g.tu;
        men[o + LAND.exitX] = ex; men[o + LAND.exitY] = ey; men[o + LAND.shoreX] = shx; men[o + LAND.shoreY] = shy; men[o + LAND.placeX] = px; men[o + LAND.placeY] = py;
        men[o + LAND.exitAt] = te; men[o + LAND.ashoreAt] = ta; men[o + LAND.setOffAt] = tg; men[o + LAND.arriveAt] = tr; men[o + LAND.goneAt] = tl;
      }
      if (late > g.tu) bad(`: ${g.id} forms up at ${fmtTime(g.tu)}, but its last men cannot be ashore before ${fmtTime(Math.ceil(late / 60) * 60)}`);
    }
    const formed = Math.max(f.until, ...groups.map(g => g.tu));
    let t0 = Infinity, end = formed, enter = Infinity, leave = formed;
    for (let q = 0; q < K; q++) {
      const o = q * BOAT.stride, tk = boats[o + BOAT.stopAt], travel = boats[o + BOAT.run] / speed, run = Math.min(travel, RUN_M / speed);
      enter = Math.min(enter, tk - travel);
      if (!lvt) leave = Math.max(leave, tk + UNLOAD_S + BACK_M / BACK_M_PER_S + travel);
      t0 = Math.min(t0, tk - run);
      if (!lvt) end = Math.max(end, tk + UNLOAD_S + BACK_M / BACK_M_PER_S + run);
    }
    // Extend only the drawing to the edge. Keep the existing replay pace.
    Object.assign(P, { boats, men, formed, speed, lvt, alongX, alongY, firstExit, spread });
    if (simultaneous) {
      P.surf = b.features.filter(q => q.type === 'water' && q.poly && !(f.from < q.from || f.from >= q.until));
    } else Object.assign(P, { t0, end });
    f.sea = [enter, leave];
  }
}

// A bow follows its lane to the sand or reef. Empty boats back off, turn in
// an arc and run out to sea. The tracked vehicles stay until their unit forms.
export function landingAt(f, t) {
  const p = PLANS.get(f);
  if (!p?.boats || t < f.sea[0] || t >= f.sea[1]) return null;
  const { boats, men, speed, alongX: dx, alongY: dy } = p;
  const craft = [], troops = [];
  for (let i = 0; i < boats.length; i += BOAT.stride) {
    const age = t - boats[i + BOAT.stopAt], run = boats[i + BOAT.run];
    if (age < -run / speed || (p.lvt && t >= p.formed)) continue;
    let distance = Math.max(0, -age * speed), turn = 0, across = 0;
    const leaving = !p.lvt && age >= UNLOAD_S;
    if (leaving) {
      const elapsed = age - UNLOAD_S, back = BACK_M / BACK_M_PER_S;
      if (elapsed < back) {
        distance = elapsed * BACK_M_PER_S;
        turn = smooth01(Math.max(0, elapsed / back * 2 - 1)) * Math.PI;
        across = 12 * Math.sin(turn);
      } else {
        distance = BACK_M + (elapsed - back) * speed;
        if (distance > run) continue;
        turn = Math.PI;
      }
    }
    const x = boats[i + BOAT.stopX] - dx * distance + dy * across;
    const y = boats[i + BOAT.stopY] - dy * distance - dx * across;
    const load = Math.max(0, Math.min(1, (p.firstExit + p.spread - age) / p.spread));
    craft.push({ x, y, heading: f.h * Math.PI / 180 + turn, age, load, leaving,
      reef: boats[i + BOAT.reef] > 0, wake: age < 0 || turn === Math.PI });
  }
  for (let i = 0; i < men.length; i += LAND.stride) {
    const exit = men[i + LAND.exitAt], ashore = men[i + LAND.ashoreAt];
    if (t < exit || t >= men[i + LAND.goneAt]) continue;
    const wet = t < ashore, start = men[i + LAND.setOffAt], end = men[i + LAND.arriveAt];
    const progress = wet ? (t-exit)/(ashore-exit) : t <= start ? 0 : t >= end ? 1 : smooth01((t-start)/(end-start));
    const a = i + (wet ? LAND.exitX : LAND.shoreX), b = i + (wet ? LAND.shoreX : LAND.placeX);
    const x = lerp(men[a],men[b],progress), y = lerp(men[a+1],men[b+1],progress);
    troops.push({ x, y, wet: wet || !!p.surf?.some(q => inZone(q.poly,x,y)) });
  }
  return { craft, troops };
}

// The record sets the firing intervals. Space representative salvos in
// seconds of play so a faster chapter does not turn them into a flicker.
export function navalFire(b, ships) {
  return { ships, areas: b.features.filter(f => f.type === 'gunfire'),
    water: b.features.filter(f => f.type === 'water' && f.poly), next: new Map(), rounds: [] };
}

export function salvosAt(plan, t, clock, seek, still = false, dem) {
  const { ships, areas, next } = plan;
  const reset = plan.seek !== seek || plan.still !== still;
  if (reset) {
    plan.seek = seek; plan.still = still;
    next.clear(); plan.rounds = [];
  }
  const now = still ? 0 : clock;
  const active = areas.filter(f => t >= f.from && t < f.until);
  const covered = new Set();
  const wet = (x,y) => (dem?.water != null && dem.sample(dem.Z,x,y) <= dem.water) ||
    plan.water.some(f => !(t < f.from || t >= f.until) && inZone(f.poly,x,y));
  let index = 0;
  function fire(source, at, spread, count, u) {
    const p = u?.pose;
    const delay = 4 + Math.min(6, (1/(p?.fire || 1)-1)*.7);
    const order = index++;
    let due = next.get(source);
    if (!due) {
      // A seek opens on a cross-section of the action. In continuous
      // play the first shot must wait for the start of the bombardment.
      const age = reset || still ? (u ? .07 + (order%6)*.41 : .12 + order%4*.27) : -order*.17;
      due = { time:now-age, n:0, seed:hash(u?.id ?? at.join(',')) };
      next.set(source,due);
    }
    if (now < due.time) return;
    // Keep each ship's offset after the opening volley. If a tab slept
    // through a salvo, resume with one new discharge.
    if (due.n && now-due.time > .25) due.time = now;
    const rnd = mulberry32(due.seed + due.n++);
    const flight = u ? .85 + Math.min(.75, Math.hypot(at[0]-p.x,at[1]-p.y)/3000) : 0;
    const bearing = rnd()*2*Math.PI, distance = rnd()*.5*spread;
    for (let i=0; i<count; i++) {
      // A coastal target circle may be mostly lagoon. Try the salvo's
      // cluster first, then the rest of the circle for a dry burst.
      let x, y;
      for (let j=0; j<48; j++) {
        const angle = rnd()*2*Math.PI, radius = Math.sqrt(rnd())*(j<4 ? .48 : 1)*spread;
        x = at[0] + (j<4 ? distance*Math.cos(bearing) : 0) + radius*Math.cos(angle);
        y = at[1] + (j<4 ? distance*Math.sin(bearing) : 0) + radius*Math.sin(angle);
        if (!wet(x,y)) break;
      }
      if (wet(x,y)) continue;
      const start = due.time + i*.115;
      plan.rounds.push({ source, u, i, x, y, start, hit:start+flight, drift:rnd()-.5 });
    }
    due.time += delay + rnd()*.85;
  }
  for (const u of ships) {
    const p = u.pose;
    if (!p?.aim || !(p.fire > 0)) { next.delete(u); continue; }
    const f = active.find(f => f.at[0] === p.aim[0] && f.at[1] === p.aim[1]);
    if (f) covered.add(f);
    fire(u,p.aim,f?.spread ?? 65,f?.salvo ?? Math.min(3,u.guns ?? 2),u);
  }
  for (const f of areas) {
    if (!active.includes(f) || covered.has(f)) next.delete(f);
    else fire(f,f.at,f.spread ?? 150,f.salvo ?? 4,null);
  }
  // Freeze each gun's world position at discharge. A ship moving under
  // fire cannot drag a shell with it. Cancel unshot rounds at cease fire.
  plan.rounds = plan.rounds.filter(r => {
    if (now-r.hit >= 2.2) return false;
    if (!r.launched) {
      if (!next.has(r.source)) return false;
      if (now >= r.start) {
        r.launched = true;
        if (r.u) r.origin = r.u.pose;
      }
    }
    return true;
  });
  return plan.rounds;
}

// A model represents a formation. Sample its fire in seconds of play.
// Only the recorded pose decides whether it can open fire.
export function fieldFire(b,vessels,modern) {
  return { units:b.units.filter(u => !vessels.has(u)), modern, extent:b.extent,
    water:b.features.filter(f => f.type==='water' && f.poly), next:new Map(), rounds:[] };
}

// The keys give a bearing, seldom a range. Use a facing line to estimate
// range only. Stay on the recorded bearing and fall short of the line.
// With no facing line the trace fades without marking an impact.
function landShot(plan,u,p,t,rnd,dem) {
  const a = p.h*Math.PI/180, dx = Math.sin(a), dy = Math.cos(a);
  const tank = u.type==='armor';
  const reach = tank ? 2200 : plan.modern ? 12500 : 2600;
  let range = Infinity;
  for (const v of plan.units) {
    const q = v.pose;
    if (!q || v.side===u.side || q.state==='surrender' || q.state==='rout' || q.strength<=0) continue;
    const x = q.x-p.x, y = q.y-p.y, along = x*dx+y*dy;
    if (along<30 || along>reach || along>=range || Math.abs(x*dy-y*dx)>along*.4) continue;
    if (angleGap(p.h,q.h) >= 115) range=along;
  }
  const d = Number.isFinite(range) ? range*(.85+.12*rnd()) : Math.min(reach*.6,plan.extent*.18);
  const x = p.x+dx*d, y = p.y+dy*d;
  const burst = Number.isFinite(range) && Math.max(Math.abs(x),Math.abs(y)) < plan.extent/2 &&
    !(dem?.water!=null && dem.sample(dem.Z,x,y)<=dem.water) &&
    !plan.water.some(f => !(t<f.from || t>=f.until) && inZone(f.poly,x,y));
  return { x,y,burst,direct:tank,flight:tank ? .44+Math.min(.32,d/4500) : .76+Math.min(.75,d/3400) };
}

export function dischargesAt(plan,t,clock,seek,still=false,dem) {
  const { next,modern } = plan;
  // In reduced motion the play clock stands still. Rebuild the same
  // phase on the current poses so a silent or hidden unit leaves no smoke.
  const reset = plan.seek!==seek || plan.still!==still || (still && plan.t!==t);
  if (reset) {
    plan.seek=seek; plan.still=still; plan.t=t;
    next.clear(); plan.rounds=[];
  }
  const now=still ? 0 : clock;
  let guns=0, ranks=0;
  for (const u of plan.units) {
    const p=u.pose;
    if (!(p?.fire>0) || p.strength<=0 || p.state==='surrender' || p.state==='rout') {
      next.delete(u);
      continue;
    }
    const gun = u.type==='armor' || u.type==='artillery';
    const order = gun ? guns++ : ranks++;
    let due=next.get(u);
    if (!due) {
      const seed=hash(u.id);
      const age = reset || still ? .05+(order%7)*(gun ? .31 : .22) : -(seed%400)/1000;
      due={ time:now-age, seed, n:0 };
      next.set(u,due);
    }
    if (now < due.time) continue;
    if (due.n && now-due.time>.25) due.time=now;
    const rnd=mulberry32(due.seed+due.n++);
    const shot=gun ? landShot(plan,u,p,t,rnd,dem) : null;
    const start=due.time, drift=rnd()-.5;
    due.last=start;
    if (gun) {
      plan.rounds.push({ u,start,drift,...shot,hit:start+shot.flight });
    } else {
      const count=u.type==='cavalry' || p.fire<.5 ? 3 : 5;
      for (let i=0;i<count;i++) {
        const at=start+i*(modern ? .083 : .041);
        const across=(i/(count-1)-.5)*20;
        plan.rounds.push({ u,start:at,hit:at,drift,across:drift<0 ? across : -across });
      }
    }
    const interval = gun ? (u.type==='armor' ? 2.1 : 3.25) : modern ? 1.2 : 2.65;
    due.time+=interval*(.86+rnd()*.45)/Math.sqrt(Math.max(.12,p.fire));
  }
  plan.rounds=plan.rounds.filter(r=>{
    if (now-r.hit >= (r.flight ? 2.2 : modern ? .94 : 1.85)) return false;
    if (!r.origin) {
      if (!next.has(r.u)) return false;
      if (now>=r.start) r.origin=r.u.pose;
    }
    return true;
  });
  return plan.rounds;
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
  const ids = new Set(), byId = new Map(b.units.map(u => [u.id, u]));
  for (const u of b.units) {
    if (ids.has(u.id)) p.push(`duplicate unit id ${u.id}`);
    ids.add(u.id);
    if (!b.sides[u.side]) p.push(`${u.id}: unknown side ${u.side}`);
    if (!TYPES.includes(u.type)) p.push(`${u.id}: bad type ${u.type}`);
    if (!u.keys.length) p.push(`${u.id}: no keys`);
    for (const k of u.keys) {
      if (k.aim != null && (!(k.fire > 0) || !Array.isArray(k.aim) || k.aim.length !== 2 ||
          !k.aim.every(Number.isFinite) || !inMap(...k.aim))) p.push(`${u.id}@${fmtTime(k.t)}: aim needs a firing key and a point on the map`);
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
      if (f.spread != null && (!Number.isFinite(f.spread) || f.spread <= 0)) p.push(`gunfire ${f.name ?? ''} needs a positive spread`);
      if (f.salvo != null && (!Number.isInteger(f.salvo) || f.salvo < 1)) p.push(`gunfire ${f.name ?? ''} needs a positive whole number of shells`);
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
  return p;
}

// A short leader can carry a crowded sign into open paper (ADR-0056).
// Try the same offset first so the sign travels with its unit.
const SHORT_LEAD = 35;
// Prefer either horizontal before placing a sign in the row above or below.
const nearSigns = [[35,0], [-35,0], [25,-25], [-25,-25], [25,25], [-25,25], [0,-35], [0,35]];
const expandedSigns = nearSigns.concat([50, 66].flatMap(r => Array.from({ length: 16 }, (_, i) =>
  [Math.round(r * Math.cos(i * Math.PI / 8)), Math.round(r * Math.sin(i * Math.PI / 8))])));

export function signOffset(x, y, fits, previous, expand) {
  function clear([dx, dy]) {
    return fits(x + dx, y + dy, 32, 26) && fits(x + dx * .55, y + dy * .55, 3, 3);
  }
  // In play leave long leaders to the group under the pointer.
  if (previous && (expand || Math.round(Math.hypot(...previous)) <= SHORT_LEAD) && clear(previous)) return previous;
  return (expand ? expandedSigns : nearSigns).find(clear) ?? null;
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
