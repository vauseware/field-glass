// Self-check for sim.js plus validation of every battle in battles/index.json. Run: npm run check
import { readFileSync, writeFileSync, existsSync, statSync } from 'node:fs';
import assert from 'node:assert/strict';
import { normalizeBattle, validate, unitAt, lerpAngle, dots, parseTime, fmtTime, activity, advance, playTime, actionBox, tracks, shape, dropAt, lookAhead, followBox, easeCam,
  captionPage, sentences, paginate, timeOfDay, nearest, storyLinks, linkTarget } from '../sim.js';
import { WARS } from '../splash.js';
import { ERAS, listen, poolFor, SYNTHS, ONE_SHOTS, LOOPS, LONG } from '../sound.js';

const u = { id: 'x', side: 'a', type: 'infantry', strength: 100, keys: [
  { t: '07:00', x: 0, y: 0, h: 350 },
  { t: '07:10', x: 100, y: 0, h: 10, strength: 50, state: 'firing' },
  { t: '07:20', state: 'hidden' },
] };
const b = normalizeBattle({ start: '07:00', end: '08:00', menPerDot: 10, units: [u] });
const mid = unitAt(u, parseTime('07:05'));
assert.equal(unitAt(u, parseTime('06:59')), null, 'hidden before first key');
assert.deepEqual([mid.x, mid.h, mid.strength, mid.state], [50, 10, 75, 'line'], 'midpoint interpolation; the turn is done');
assert.equal(unitAt(u, parseTime('07:00:25')).h, 0, 'half way through the 50 s turn, through north');
assert.equal(unitAt(u, parseTime('07:10')).state, 'firing');
assert.equal(unitAt(u, parseTime('07:15')).fire, 1);
assert.equal(unitAt(u, parseTime('07:21')), null, 'hidden after hidden key');
assert.equal(dots(u, unitAt(u, parseTime('07:00')), 10).length, 20, 'ten dots');
assert.equal(b.fallen.length, 5, 'one marker per 10 men lost');
assert.deepEqual(tracks(u), [[parseTime('07:00'), 0, 0, parseTime('07:10'), 100, 0, parseTime('07:20'), 100, 0]], 'track ends where the unit was last seen');
assert.deepEqual(tracks({ keys: [{ t: 1, x: 0, y: 0, state: 'hidden' }, { t: 2, x: 5, y: 0, state: 'line' }, { t: 3, x: 9, y: 0, state: 'hidden' }, { t: 4, x: 1, y: 1, state: 'hidden' }, { t: 5, x: 2, y: 2, state: 'line' }] }),
  [[2, 5, 0, 3, 9, 0], [5, 2, 2]], 'a hidden spell splits the track');
assert.equal(lerpAngle(350, 10, 0.5), 0, 'heading wraps through north');
assert.equal(parseTime('1781-10-14T20:00') - parseTime('1781-10-13 20:00'), 86400, 'dated times');
assert.equal(fmtTime(parseTime('1781-10-14 20:05')), '14 Oct, 8:05 PM', 'dated clock');
assert.deepEqual(activity(b, parseTime('07:05')), [true, parseTime('07:20')], 'moving then firing is one active span');
assert.deepEqual(activity(b, parseTime('06:50')), [false, parseTime('06:58:30')], 'quiet until 90 s before the move');
assert.deepEqual(activity(b, parseTime('07:30')), [false, Infinity], 'quiet after the last key');
const cb = normalizeBattle({ start: '07:00', end: '08:00', extent: 2000, menPerDot: 10, units: [
  { id: 'm', type: 'infantry', strength: 100, keys: [{ t: '07:00', x: 300, y: 0, state: 'column' }, { t: '07:10', x: 600, y: 0 }] },
  { id: 'idle', type: 'infantry', strength: 100, keys: [{ t: '07:00', x: -900, y: 0 }, { t: '08:00', x: -900, y: 0 }] },
  { id: 'stand', type: 'infantry', strength: 100, keys: [{ t: '07:00', x: -900, y: 500, h: 120, state: 'firing' }, { t: '07:13', h: 290, state: 'retreat' }] },
], events: [{ t: '07:00', at: [0, 0], view: 400 }, { t: '07:10', at: [600, 0], view: 400 }] });
const stand = cb.units[2];
assert.equal(unitAt(stand, parseTime('07:12')).h, 120, 'a standing line keeps facing the enemy until it turns to go');
assert.equal(unitAt(stand, parseTime('07:12:35')).h, 205, 'and turns in the last 50 s before the key');
const box = (t, ahead) => actionBox(cb, parseTime(t), ahead, 0);
assert.equal(box('07:01', 0).x0, -200, 'chapter focus framed; idle unit left out');
assert.ok(box('07:01', 0).x1 >= 330 && box('07:01', 120).x1 >= 390, 'marching unit framed now and where it will be');
const [pre, at] = [actionBox(cb, parseTime('07:10') - 0.01, 60, 0), box('07:10', 60)];
assert.ok(['x0', 'y0', 'x1', 'y1'].every(k => Math.abs(pre[k] - at[k]) < 1), 'no jump at the chapter boundary');
const tanks = { id: 't', side: 'a', type: 'armor', strength: 17, keys: [{ t: '07:00', x: 0, y: 0, state: 'column' }, { t: '07:10', state: 'line' }, { t: '07:20', strength: 12 }] };
const tb = normalizeBattle({ start: '07:00', end: '08:00', menPerDot: 20, units: [tanks] });
assert.equal(dots(tanks, unitAt(tanks, parseTime('07:10')), 20).length, 34, 'armor: a dot per tank whatever menPerDot is');
assert.deepEqual([shape(tanks, unitAt(tanks, parseTime('07:00')), 20).F, shape(tanks, unitAt(tanks, parseTime('07:10')), 20).F], [4, 850], 'armor: one tank wide in column, 50 m a tank in line');
assert.equal(tb.fallen.length, 5, 'armor: a marker per tank lost');
assert.deepEqual(validate(normalizeBattle({ id: 'v', name: 'v', date: 'd', place: 'p', origin: {}, extent: 1000, start: '07:00', end: '08:00', sides: {}, units: [],
  features: [{ type: 'airstrike', name: 'Stukas', at: [0, 0], from: '07:10' }] })), ['airstrike Stukas needs at, from and until'], 'an air strike needs its times');
assert.deepEqual(normalizeBattle({ start: '07:00', end: '08:00', units: [], features: [{ type: 'airstrike', at: [0, 0], from: '07:10', until: '07:20' }] }).features[0].air,
  [parseTime('07:10'), parseTime('07:20')], 'the air hook flies an air strike from its from to its until');

const T = parseTime, ZONE_RADIUS = 400, para = (keys = [{ t: '13:00', x: 0, y: 0, state: 'hidden' }, { t: '14:00', x: 200, y: 0, h: 90, strength: 80, state: 'line' }]) =>
  ({ id: 'para', side: 'a', type: 'infantry', strength: 100, keys });
const dropBattle = (drop = {}, units = [para()], more = []) => normalizeBattle({ id: 'd', name: 'd', date: '1944-09-17', place: 'p', origin: {}, extent: 4000,
  start: '13:00', end: '15:00', menPerDot: 10, wind: { x: 1, y: 0 }, sides: { a: {} }, units,
  features: [{ type: 'drop', kind: 'para', name: 'test', zone: [[0, -ZONE_RADIUS], [ZONE_RADIUS, 0], [0, ZONE_RADIUS], [-ZONE_RADIUS, 0]], h: 90, from: '13:30', until: '13:40', craft: 10, units: ['para'], ...drop }, ...more] });
const db = dropBattle(), df = db.features[0], pu = db.units[0];
const ground = (t, clock) => { const D = dropAt(df, T(t), clock); return [...D.canopies.slice(0, D.nCanopy * 3), ...D.chutes.slice(0, D.nChute * 2), ...D.men.slice(0, D.nMen * 2)]; };
const toDots = (D, dd) => D.men.slice(0, D.nMen * 2).reduce((s, v, i) => s + Math.abs(v - dd[i]), 0);
const formedDots = dots(pu, unitAt(pu, T('14:00')), 10);
assert.deepEqual(validate(db), [], 'a well-formed drop');
assert.equal(dropAt(df, T('13:28'), 0), null, 'nothing before the first canopy');
assert.ok(dropAt(df, T('13:35'), 0).nCanopy > 0 && dropAt(df, T('13:35'), 0).nCraft > 0, 'canopies and transports over the zone mid-drop');
assert.deepEqual(ground('13:38', 3), ground('13:38', 7), 'canopies, chutes and men are pure in battle time');
assert.notDeepEqual([...dropAt(df, T('13:38'), 3).craft], [...dropAt(df, T('13:38'), 7).craft], 'only the transports fly on the clock');
const down = dropAt(df, T('13:50'), 0);
assert.ok(down.nChute === 10 && [...down.chutes.slice(0, 20)].every((v, i, a) => i % 2 || Math.abs(v) + Math.abs(a[i + 1]) <= ZONE_RADIUS), 'all ten dots of men come down inside the zone');
assert.equal(down.nMen, 8, 'eight dots of men walk in: 80 of the 100 formed, two dots were lost on the drop');
assert.ok(toDots(dropAt(df, T('13:42'), 0), formedDots) > toDots(dropAt(df, T('13:52'), 0), formedDots), 'the men close on their places in the unit');
assert.ok(toDots(dropAt(df, T('14:00') - 0.01, 0), formedDots) < 8 * 2, 'each man is at his own dot as the unit forms');
const rallied = dropAt(df, T('14:00'), 0, 60);
assert.ok(!rallied?.nMen && !rallied?.nChute && !rallied?.nCanopy && unitAt(pu, T('14:00') - 0.01) === null && unitAt(pu, T('14:00')), 'the unit takes over from its men at the rally key');
assert.ok(db.fallen.length === 2 && db.fallen.every(m => Math.abs(m.x) + Math.abs(m.y) <= ZONE_RADIUS && m.t >= T('13:30') && m.t <= T('13:40')), 'a fallen marker where and when each lost dot came down');
assert.deepEqual(df.air, [T('13:30') - 90, T('14:00')], 'the air hook draws from the first canopy until the unit has formed and the transports have flown out');
assert.equal(activity(db, T('13:50'))[0], true, 'the rally is active: time-lapse waits for it');
const offMap = (x, y) => Math.max(Math.abs(x), Math.abs(y)) > db.extent / 2;
for (let c = 0, prev = null; c < 60; c += 0.05) {
  const D = dropAt(df, T('13:35'), c, 60), cur = [...D.craft.slice(0, D.nCraft * 3)];
  for (let v = 0; prev && v < D.nCraft; v++) {
    const [x0, y0, x1, y1] = [prev[3 * v], prev[3 * v + 1], cur[3 * v], cur[3 * v + 1]];
    assert.ok(Math.hypot(x1 - x0, y1 - y0) < 100 || (offMap(x0, y0) && offMap(x1, y1)), `a transport leaves the map before it starts its next pass, not at (${x0.toFixed(0)}, ${y0.toFixed(0)})`);
  }
  prev = cur;
}
assert.ok(dropAt(df, T('13:40') + 30, 0, 60).nCraft > 0, 'transports already on their pass fly on after the last man is down');
assert.equal(dropAt(df, T('13:59'), 0, 60).nCraft, 0, 'and no transport starts a new pass');
const gf = dropBattle({ kind: 'glider', craft: 4 }).features[0], count = (t, k) => dropAt(gf, T(t), 0, 60)[k];
assert.ok(count('13:35', 'nGlider') > 0 && count('13:50', 'nGlider') === 4 && count('13:50', 'nMen') === 8 && count('13:50', 'nCanopy') === 0, 'gliders come down and their men get out');
assert.equal(dropAt(gf, T('13:59'), 0, 60).nGlider, 4, 'the gliders stand until the unit has formed');
const flying = D => [[...D.craft.slice(0, D.nCraft * 3)].filter((_, i) => i % 3 < 2), [...D.gliders.slice(0, D.nGlider * 4)].filter((_, i, a) => i % 4 < 2 && a[i - (i % 4) + 3] > 0)];
const drift = (a, b) => { const d = []; for (let i = 0; i < a.length; i += 2) { let m = Infinity; for (let j = 0; j < b.length; j += 2) m = Math.min(m, Math.hypot(a[i] - b[j], a[i + 1] - b[j + 1])); d.push(m); } return d.sort((p, q) => p - q)[d.length >> 1]; };
for (const rate of [10, 60]) {
  let t = T('13:30');
  while (t < T('13:40') && !flying(dropAt(gf, t, 0, rate))[1].length) t += 5;
  const dt = 0.05, [ca, ga] = flying(dropAt(gf, t, 0, rate)), [cb, gb] = flying(dropAt(gf, t + rate * dt, dt, rate)), pace = drift(ga, gb) / drift(ca, cb);
  assert.ok(ga.length && pace > 0.75 && pace < 1.25, `a landing glider crosses the map at the transports' pace at ${rate}x, not ${pace.toFixed(2)} times it`);
}
const problems = (drop, units, more) => validate(dropBattle(drop, units, more));
assert.deepEqual(problems({ units: ['para', 'nobody'] }), ['drop test: no unit nobody'], 'a drop names units that exist');
assert.deepEqual(problems({}, [para()], [{ type: 'drop', kind: 'para', name: 'again', zone: [[0, 0], [100, 0], [0, 100]], h: 0, from: '13:30', until: '13:40', craft: 1, units: ['para'] }]),
  ['drop again: para is already in drop test'], 'a unit is in one drop');
assert.deepEqual(problems({}, [para([{ t: '13:00', x: 0, y: 0, state: 'line' }, { t: '14:00', x: 200, y: 0 }])]), ['drop test: para is on the map when the drop starts'], 'hidden when the drop starts');
assert.deepEqual(problems({}, [para([{ t: '13:00', x: 0, y: 0, state: 'hidden' }])]), ['drop test: para never forms up'], 'forms up after the drop');
assert.deepEqual(problems({}, [para([{ t: '13:00', x: 0, y: 0, state: 'hidden' }, { t: '13:35', x: 200, y: 0, state: 'line' }, { t: '13:45', state: 'hidden' }, { t: '14:00', state: 'line' }])]),
  ['drop test: para forms up at 1:35 PM, before the last of the drop is down at 1:40 PM'], 'not on the map until the last of the drop is down');
assert.deepEqual(problems({ zone: [[0, 0], [100, 0]] }), ['drop test needs a zone of three or more corners'], 'a zone is a polygon');
assert.deepEqual(problems({ zone: [[0, 0], [2500, 0], [0, 100]] }), ['drop test: zone corner off map (2500, 0)'], 'a zone on the map');
assert.deepEqual(problems({ kind: 'balloon', until: '13:20', craft: 0 }), ['drop test: kind must be para or glider', 'drop test needs from before until', 'drop test needs craft'], 'a kind, its times and its aircraft');
const pb = normalizeBattle({ start: '07:00', end: '09:00', speed: 10, lapse: 60, units: [{ id: 'p', type: 'infantry', strength: 100, keys: [
  { t: '07:00', x: 0, y: 0 }, { t: '07:20', x: 0, y: 0 }, { t: '07:30', x: 100, y: 0 }, { t: '07:40', x: 100, y: 0 }] }],
  events: [{ t: '07:00', at: [0, 0], view: 400 }, { t: '07:50', at: [0, 0], view: 400, speed: 20 }, { t: '08:30', at: [0, 0], view: 400 }] });
const [e0, e1, e2] = pb.events, w = [60, 120, 60];
assert.equal(captionPage(pb, e0, e0.t, w), 0, 'page 0 at the chapter start');
assert.equal(captionPage(pb, e0, e1.t - 0.01, w), 2, 'the last page just before the next chapter');
assert.equal(captionPage(pb, e2, pb.endT - 0.01, [30, 30]), 1, 'the last chapter turns to its last page before the end');
assert.equal(captionPage(pb, e0, e0.t + 600, [80]), 0, 'one page is always page 0');
for (const [ev, end] of [[e0, e1.t], [e1, e2.t]]) {
  let last = 0;
  for (let x = ev.t; x < end; x += 5) { const p = captionPage(pb, ev, x, w); assert.ok(p >= last, `never falls (at ${x - ev.t} s)`); last = p; }
  const per = [0, 0, 0], sp = ev.speed ?? 10;
  for (let x = ev.t; x < end; [x] = advance(pb, x, 1 / 30, sp, true)) per[captionPage(pb, ev, x, w)]++; // real steps each page shows, as playTime counts them
  const n = per.reduce((a, c) => a + c);
  assert.ok(per.every((c, i) => Math.abs(c - (n * w[i]) / 240) <= 1), `each page's share of the chapter's playing time is its share of the characters (${per} of ${n} steps)`);
}
assert.deepEqual(sentences('Maj. Gen. S. D. Lee opened fire. Brig. Gen. Hood advanced; he was stopped. The U.S. Army held at 7.30 p.m. Then it rained... Night fell.'),
  ['Maj. Gen. S. D. Lee opened fire.', 'Brig. Gen. Hood advanced; he was stopped.', 'The U.S. Army held at 7.30 p.m. Then it rained... Night fell.'], 'sentences keep names, ranks, initialisms and ellipses whole');
assert.deepEqual(sentences('“Hold!” he cried. ‘Fire,’ said Col. Smith. 3,000 men fell.'), ['“Hold!” he cried.', '‘Fire,’ said Col. Smith.', '3,000 men fell.'], 'a sentence may end in a quote or open with one or a figure');
const fit60 = s => s.length <= 60;
assert.deepEqual(paginate('The first line holds here. The second line follows it. And then a third one comes.', fit60),
  ['The first line holds here. The second line follows it.', 'And then a third one comes.'], 'pages pack whole sentences');
const long = 'The brigade crossed the creek under fire and went on up the slope; the guns on the ridge tore it apart. They fell back.';
assert.deepEqual(paginate(long, fit60), ['The brigade crossed the creek under fire and went on up the slope;', 'the guns on the ridge tore it apart. They fell back.'], 'a sentence too long breaks after its semicolon');
assert.ok(paginate('A sentence that runs well past sixty characters with no semicolon at all in it. Short.', fit60).length === 2, 'a clause too long keeps a page to itself');
for (const pages of [paginate('First sentence is long enough to stand alone here. Tiny. Then a long one that fills the rest of a page well.', fit60),
  paginate('A fairly long opening sentence of some length. It ends. Final short bit.', fit60)])
  assert.ok(pages.every(p => p.length >= 25 && fit60(p)), `no page under 25 characters when a neighbour has room (${JSON.stringify(pages)})`);
assert.deepEqual([timeOfDay(parseTime('06:30')), timeOfDay(parseTime('08:00')), timeOfDay(parseTime('1862-09-17 12:05')), timeOfDay(parseTime('00:00'))], ['6:30 AM', '8 AM', '12:05 PM', '12 AM'], 'the default time of day');
assert.deepEqual([nearest([10, 50, 53], 52, 12), nearest([10, 50], 30, 12), nearest([], 5, 12), nearest([10, 50], 62, 12)], [2, -1, -1, 1], 'the nearest tick within 12 px');
const named = short => ({ short }), lu = ['Tyndale', '7th', '7th U.S.', '17th FA', '17th FA', 'King\'s', 'Law'].map(named), cut = storyLinks({ units: lu });
const linksIn = s => cut(s).map(g => (typeof g === 'string' ? g : [g.text, g.units.length]));
assert.deepEqual(linksIn('Tyndale\'s men pass the 7th U.S. Infantry.'), [['Tyndale', 1], '\'s men pass the ', ['7th U.S.', 1], ' Infantry.'], 'a name is a link, its possessive outside it; the longest name wins');
assert.deepEqual(linksIn('The 17th FA fires.'), ['The ', ['17th FA', 2], ' fires.'], 'a name two units share carries both');
assert.deepEqual(linksIn('Law and the 7th halt; tyndale, Tyndales and McTyndale are no one.'), ['Law and the 7th halt; tyndale, Tyndales and McTyndale are no one.'], 'no link for a name under 4 characters, in another case, or inside a word');
assert.deepEqual(linksIn('King\'s Bridge'), [['King\'s', 1], ' Bridge'], 'a name is matched wherever it stands, a place name too');
assert.deepEqual([storyLinks({ units: [] })('Nobody.'), cut('')], [['Nobody.'], []], 'no names, no links');
assert.equal(cut('17th FA')[0].units[1], lu[4], 'the units keep their data order');
const far = { pose: { x: 900, y: 0 } }, near = { pose: { x: 10, y: 0 } };
assert.deepEqual([linkTarget([{ pose: null }, far, near], [0, 0]), linkTarget([{ pose: null }, far, near]), linkTarget([{ pose: null }], [0, 0])], [near, far, null],
  'a shared name stands for the unit on the field nearest the chapter\'s focus, or the first on the field without one');
const thin = { id: 'thin', side: 'a', type: 'infantry', strength: 400, keys: [{ t: '07:00', x: 0, y: 0, state: 'column' }, { t: '07:10', x: 0, y: 300 }, { t: '07:20', state: 'firing' }, { t: '07:40', strength: 200 }, { t: '07:50', state: 'rout' }] };
const fb = normalizeBattle({ start: '07:00', end: '08:00', extent: 2000, speed: 10, menPerDot: 10, units: [thin], events: [{ t: '07:00', at: [0, 0], view: 400 }] });
const local = t => dots(thin, { ...unitAt(thin, T(t)), x: 0, y: 0, h: 0 }, 10), frontage = t => shape(thin, unitAt(thin, T(t)), 10).F;
const hop = (a, c) => { let m = 0; for (let i = 0; i < Math.min(a.length, c.length); i += 2) m = Math.max(m, Math.hypot(a[i] - c[i], a[i + 1] - c[i + 1])); return m; };
for (let s = 0, was = local('07:20'); s < 1200; s++) {
  const now = dots(thin, { ...unitAt(thin, T('07:20') + s), x: 0, y: 0, h: 0 }, 10);
  assert.ok(hop(was, now) < 0.5, `a line that loses men closes up without a dot jumping (${hop(was, now).toFixed(1)} m at ${s} s)`);
  was = now;
}
assert.deepEqual([frontage('07:18'), frontage('07:20')], [8, 140], 'a column until its last minute, a line at the key that records it');
assert.ok(frontage('07:19:30') > 60 && frontage('07:19:30') < 90, 'half deployed half a minute before');
assert.ok(hop(local('07:19:29'), local('07:19:30')) < 6, 'the dots walk from the column to the line');
assert.deepEqual([unitAt(thin, T('07:19:30')).state, unitAt(thin, T('07:19:30')).x, unitAt(thin, T('07:05')).y], ['column', 0, 150], 'the state and the position are still the record');
assert.equal(frontage('07:50'), 70, 'a line still, at the key where it breaks');
assert.ok(unitAt(thin, T('07:50:30')).from === 'firing' && unitAt(thin, T('07:51:30')).from == null, 'it breaks over the minute after');
const quiet = normalizeBattle({ start: '07:00', end: '09:00', speed: 10, lapse: 60, extent: 2000, units: [{ id: 'q', type: 'infantry', strength: 100, keys: [{ t: '07:00', x: 0, y: 0 }, { t: '08:00', x: 0, y: 0 }, { t: '08:10', x: 300, y: 0 }] }] });
assert.equal(lookAhead(quiet, T('08:05'), 10, true), 40, 'four seconds of play at the playing speed');
assert.equal(lookAhead(quiet, T('07:00'), 10, true), 240, 'at the lapse rate through a quiet stretch');
assert.equal(lookAhead(quiet, T('07:58'), 10, true), 30 + 35, 'and across the end of one: half a second hurried, the rest played');
for (let t = T('07:55'); t < T('08:02'); t++) assert.ok(Math.abs(lookAhead(quiet, t + 1, 10, true) - lookAhead(quiet, t, 10, true)) <= 60, 'the look-ahead never jumps as the time-lapse cuts out');
const held = {}, frame = t => followBox(held, cb, T(t), 60, 1 / 30), first = frame('07:01');
assert.ok(first.x1 > box('07:01', 60).x1 + 30 && frame('07:01:30') === first, 'Follow frames the action with a margin and holds the frame while the action stays inside');
assert.notEqual(frame('07:09:30'), first, 'and frames afresh when the action leaves it');
const camA = { x: 0, y: 0, zoom: 1 }, spring = {};
easeCam(spring, camA, { x: 100, y: 0, zoom: 1 }, 1 / 60);
assert.ok(camA.x > 0 && camA.x < 0.1, `the camera starts from rest, not at full speed (${camA.x.toFixed(3)} m in the first frame)`);
for (let i = 0; i < 600; i++) easeCam(spring, camA, { x: 100, y: 0, zoom: 2 }, 1 / 60);
assert.ok(Math.abs(camA.x - 100) < 0.01 && Math.abs(camA.zoom - 2) < 0.001, 'and settles on its aim');
const camB = { x: 0, y: 0, zoom: 1 }, camC = { x: 0, y: 0, zoom: 1 }, stiff = {}, soft = {};
for (let i = 0; i < 60; i++) { easeCam(stiff, camB, { x: 100, y: 0, zoom: 1 }, 1 / 60, 6); easeCam(soft, camC, { x: 100, y: 0, zoom: 1 }, 1 / 60); }
assert.ok(camB.x > 98 && camB.x <= 100 && camC.x < 70, `a stiffer spring is there in a second, without passing its aim (${camB.x.toFixed(1)} m against ${camC.x.toFixed(1)} m)`);
console.log('sim.js: ok');

// sound.js: what the mix hears, and which takes a cue resolves to.
{
  const sb = normalizeBattle({ start: '07:00', end: '08:00', menPerDot: 10, sides: { a: {}, b: {} }, sound: { kit: { a: 'us', b: 'de' } }, units: [
    { id: 'line', side: 'a', type: 'infantry', strength: 500, keys: [{ t: '07:00', x: -100, y: 0, state: 'firing' }] },
    { id: 'guns', side: 'b', type: 'artillery', strength: 20, keys: [{ t: '07:00', x: 100, y: 0, state: 'firing' }] },
    { id: 'horse', side: 'a', type: 'cavalry', strength: 300, keys: [{ t: '07:00', x: 0, y: 0, state: 'line' }, { t: '07:10', state: 'charge' }, { t: '07:20', x: 500, y: 0 }] },
  ] });
  const view = { sx: x => x + 500, sy: y => 300 - y, W: 1000, H: 600 }, last = new Map();
  const hear = t => { for (const u of sb.units) u.pose = unitAt(u, T(t)); return listen(sb, 'percussion', T(t), sb.units, view, last); };
  const a = hear('07:05'), cues = a.shots.map(s => s.cue).sort();
  assert.deepEqual(cues, ['gun', 'volley'], `a firing line and a firing battery are heard as volley and gun (${cues})`);
  assert.ok(a.shots.find(s => s.cue === 'volley').pan < 0 && a.shots.find(s => s.cue === 'gun').pan > 0, 'each pans to its side of the screen');
  assert.equal(a.loops.length, 0, 'a standing squadron makes no sound');
  const b = hear('07:12');
  assert.ok(b.loops.some(l => l.cue === 'hooves') && b.once.some(o => o.cue === 'bugle'), 'a charge brings hooves and the bugle, once');
  assert.ok(!hear('07:13').once.length, 'and the bugle does not sound again while the charge goes on');
  const ww = listen(sb, 'ww2', T('07:05'), sb.units, view, new Map());
  assert.ok(ww.shots.some(s => s.cue === 'mg' && s.kit === 'us') && ww.shots.some(s => s.cue === 'heavy'), 'in the World Wars a firing line adds the machine gun of its kit, and guns their shell bursts');
  const far = listen(sb, 'percussion', T('07:05'), sb.units, { ...view, sx: x => x + 5000 }, new Map());
  assert.ok(far.shots.every(s => s.w < a.shots.find(q => q.cue === s.cue).w && s.d > 1), 'off screen, a fight is heard faintly and far');
  const lib = { common: [{ cue: 'field', file: 'c.m4a' }], ww2: [{ cue: 'volley', kit: 'us', file: 'u.m4a' }, { cue: 'heavy', file: 'h.m4a' }, { cue: 'field', file: 'w.m4a' }] };
  assert.deepEqual(poolFor(lib, 'ww2', 'volley', 'us').map(m => m.file), ['u.m4a'], 'a kit plays its own takes');
  assert.deepEqual(poolFor(lib, 'ww2', 'volley', 'de'), [], 'and never another nation\'s rifle');
  assert.deepEqual(poolFor(lib, 'ww2', 'heavy', 'de').map(m => m.file), ['h.m4a'], 'a cue with no kit takes falls back to the era');
  assert.deepEqual(poolFor(lib, 'flintlock', 'field', null).map(m => m.file), ['c.m4a'], 'and an era without the cue to common');
}
console.log('sound.js: ok');

// The sound library (docs/specs/battle-sound.md): every take is there, allowed, short and small; synths are real generators;
// the World Wars play recordings only. Gaps in a kit's pools are listed, not failed: the library is built out as recordings are found.
let bad = 0;
{
  const LICENCE = /^(own|CC0-1\.0|PD|CC-BY-\d\.\d|CC-BY-SA-\d\.\d)$/, eras = ['common', ...new Set(Object.values(ERAS))], gaps = [];
  for (const era of eras) {
    const path = `sounds/${era}/manifest.json`, problems = [];
    if (!existsSync(path)) { console.log(`sounds/${era}: no manifest`); continue; }
    const m = JSON.parse(readFileSync(path, 'utf8'));
    for (const e of m) {
      const name = e.file ?? `synth ${e.synth}`;
      if (![...ONE_SHOTS, ...LOOPS, 'field', 'march', 'drum', 'advance', 'wheels', 'fallback', 'cheer'].includes(e.cue)) problems.push(`${name}: unknown cue ${e.cue}`);
      if (e.synth) {
        if (!SYNTHS[e.synth]) problems.push(`synth ${e.synth}: no generator of that name in sound.js`);
        if (era === 'great-war' || era === 'ww2') problems.push(`synth ${e.synth}: the World Wars play recordings only`);
        continue;
      }
      if (!existsSync(`sounds/${era}/${e.file}`)) { problems.push(`${e.file}: missing`); continue; }
      if (!LICENCE.test(e.licence ?? '')) problems.push(`${e.file}: licence ${e.licence} not allowed`);
      const long = LONG.has(e.cue), kb = statSync(`sounds/${era}/${e.file}`).size / 1024;
      if (e.seconds > (long ? 30 : 10) + 0.05) problems.push(`${e.file}: ${e.seconds} s, over ${long ? 30 : 10} s`);
      if (kb > (long ? 500 : 200)) problems.push(`${e.file}: ${kb.toFixed(0)} KB, over ${long ? 500 : 200} KB`);
      if ((era === 'great-war' || era === 'ww2') && e.kit && !e.equipment) problems.push(`${e.file}: a kit's take names its equipment`);
    }
    console.log(`sounds/${era}: ${m.length} takes${problems.length ? '' : ', ok'}`);
    for (const p of problems) console.log('  ! ' + p);
    bad += problems.length;
  }
  const lib = Object.fromEntries(eras.filter(e => existsSync(`sounds/${e}/manifest.json`)).map(e => [e, JSON.parse(readFileSync(`sounds/${e}/manifest.json`, 'utf8'))]));
  for (const entry of JSON.parse(readFileSync('battles/index.json', 'utf8'))) {
    const era = ERAS[entry.war];
    if (era !== 'great-war' && era !== 'ww2') continue;
    const b = JSON.parse(readFileSync(`battles/${entry.id}/battle.json`, 'utf8')), kit = b.sound?.kit ?? {};
    for (const side of Object.keys(b.sides)) if (!kit[side]) { console.log(`  ! ${entry.id}: side ${side} has no sound kit`); bad++; }
    for (const k of new Set(Object.values(kit))) for (const cue of ['volley', 'mg', 'gun'])
      if (!poolFor(lib, era, cue, k).length) gaps.push(`${entry.id} ${k} ${cue}`);
  }
  if (gaps.length) console.log(`sound gaps, silent until a recording is found: ${gaps.join(', ')}`);
}

const index = JSON.parse(readFileSync('battles/index.json', 'utf8'));
for (const entry of index) {
  const { id } = entry;
  const dir = `battles/${id}`;
  const battle = normalizeBattle(JSON.parse(readFileSync(`${dir}/battle.json`, 'utf8')));
  const terrain = existsSync(`${dir}/terrain.json`) ? JSON.parse(readFileSync(`${dir}/terrain.json`, 'utf8')) : null;
  const problems = validate(battle, terrain);
  if (!terrain) problems.push('no terrain.json (run tools/fetch_terrain.py)');
  if (!WARS.some(w => w.war === entry.war)) problems.push(`war "${entry.war}" has no entry in WARS (splash.js), so the start screen would not list it`);
  console.log(`${id}: ${battle.units.length} units, ${battle.events.length} events, ${battle.fallen.length} casualty markers${problems.length ? '' : ', ok'}`);
  for (const p of problems) console.log('  ! ' + p);
  bad += problems.length;
  entry.runtime = playTime(battle); // shown on the start screen; kept here so the page need not load every battle
}
index.sort((a, c) => a.date.localeCompare(c.date)); // date order, so battles built in parallel insert at different lines
writeFileSync('battles/index.json', JSON.stringify(index, null, 1) + '\n');
console.log('runtimes (s): ' + index.map(e => `${e.id} ${e.runtime}`).join(', '));
process.exit(bad ? 1 : 0);
