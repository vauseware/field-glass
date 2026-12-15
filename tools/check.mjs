// Self-check for sim.js plus validation of every battle in battles/index.json. Run: npm run check
import { readFileSync, writeFileSync, existsSync, statSync } from 'node:fs';
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { normalizeBattle, resumeTime, validate, unitAt, lerpAngle, dots, parseTime, fmtTime, activity, advance, playTime, actionBox, tracks, shape, dropAt, landingAt, caveAt, lookAhead, followBox, easeCam, tiltFit, tiltAim, tiltShow, easeTilt, TILT_RATE, TILT_ACC, tiltKeep, bandGround, BAND_FADE, BAND_BLEND,
  captionPage, sentences, paginate, pageTimes, timeOfDay, nearest, storyLinks, linkTarget, PACING, chapterBox, chapterClock, chapterSeconds, cuePlace, anchors, cueSheet } from '../sim.js';
import { WARS } from '../splash.js';
import { SPARSE, soundFor, briefingCue, shuffleBag, representative, eventRate, director, ERAS, ear, listen, gunPool, airPool, navalPool, salvoPool, blastPool, armsPool, hoovesPool, transportPool, rumblePool, credits, playable, needs, audit, doppler, LONG, loopPlan, vary, VARY, tailFade, LAYERS } from '../sound.js';
import { themeFor, classicThemeFor } from '../themes.js';
import { pointer } from '../themes/situation.js';
import { mood as musicMood, calmer, CALM, MOODS, gainOf, LEVEL, DUCK, ease, lastFight, aftermathAt, fightingNow, piecesFor, startPieces, musicFor } from '../music.js';
import { checkNarration, lintNarration, marksProblems } from './narration-check.mjs';
import { pair } from './narration-marks.mjs';
import { checkBattleLoop } from './battle-loop-check.mjs';
import { checkSkills, outside, format } from './skills-check.mjs';
import { auditBattle, library as syncLibrary } from './sync-audit.mjs';
import { airGround, inZone, ringOf, cardSpot, leader, CARD_LEAD } from '../sim.js';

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
const edited = { startT: 0, events: [{ t: 10, title: 'First' }, { t: 30, title: 'Next' }] };
assert.equal(resumeTime(edited, { title: 'Next', t: 20 }), 30, 'follow a chapter whose start moved');
assert.equal(resumeTime(edited, { title: 'Old title', t: 20 }), 10, 'fall back to the chapter at that time');
assert.equal(resumeTime(edited, { title: 'Removed', t: 0 }), 0, 'fall back to the start before all chapters');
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
const ships = (type = 'ship') => ({ id: 's', side: 'a', type, strength: 3, length: 120, guns: 4, keys: [{ t: '07:00', x: 0, y: 0, h: 90, state: 'column' }, { t: '07:10', x: 1000, y: 0, state: 'firing' }, { t: '07:20', strength: 1 }] });
const sb = normalizeBattle({ start: '07:00', end: '08:00', menPerDot: 20, units: [ships()] }), [squadron] = sb.units;
const lineAhead = t => { const { ranks, F, rankD } = shape(squadron, unitAt(squadron, parseTime(t)), 20); return [ranks, F, Math.round(ranks * rankD)]; };
assert.deepEqual([lineAhead('07:05'), lineAhead('07:10')], [[3, 15, 504], [3, 15, 504]], 'ships: three in line ahead under way or firing, a beam wide, each a length and four tenths astern of the one before');
assert.equal(sb.fallen.length, 2, 'ships: a marker per ship lost');
const firingHolds = type => activity(normalizeBattle({ start: '07:00', end: '08:00', units: [ships(type)] }), parseTime('07:15'))[0];
assert.deepEqual([firingHolds('ship'), firingHolds('infantry')], [false, true], 'a ship firing in place does not hold the time-lapse, as a line of foot would');
const sea = { cols: 10, rows: 10, spacing: 100, z: Array.from({ length: 100 }, (_, i) => (i % 10 < 5 ? 1 : 20)) }; // the west half under water, the east half 20 m up
const shipProblems = (keys, more = {}) => validate(normalizeBattle({ id: 'f', name: 'f', date: '1944-06-06', place: 'p', origin: {}, extent: 1000, start: '07:00', end: '08:00', water: 2,
  sides: { a: {} }, units: [{ id: 'dd', side: 'a', type: 'ship', strength: 1, keys, ...more }],
  features: [{ type: 'water', name: 'flood', poly: [[200, -100], [400, -100], [400, 100], [200, 100]], from: '07:00', until: '07:30' }] }), sea);
assert.deepEqual(shipProblems([{ t: '07:00', x: -300, y: 0, h: 90, state: 'line' }, { t: '07:20', x: -300, y: 300, state: 'column' }, { t: '07:40', state: 'hidden' }]), [], 'a ship afloat');
assert.deepEqual(shipProblems([{ t: '07:00', x: -300, y: 0, state: 'line' }, { t: '07:10', x: 300, y: 300 }]), ['dd@7:10 AM: a ship on dry land (300, 300)'], 'a ship on dry land');
assert.deepEqual(shipProblems([{ t: '07:00', x: -300, y: 0 }, { t: '07:30', x: 300, y: 0 }, { t: '07:31' }]), ['dd@7:31 AM: a ship on dry land (300, 0)'],
  'a water polygon floats a ship up to and at its until, and not after');
assert.deepEqual(shipProblems([{ t: '07:00', x: -300, y: 0, state: 'firing' }, { t: '07:10', state: 'rout' }]), ['dd@7:10 AM: a ship cannot rout'], 'a ship does not rout');
assert.deepEqual([shipProblems([{ t: '07:00', x: -300, y: 0 }], { strength: 1.5 }), shipProblems([{ t: '07:00', x: -300, y: 0, strength: 0 }])],
  [['dd: a ship\'s strength counts whole ships'], ['dd: a ship unit starts with one ship or more']], 'a ship unit counts whole ships, one or more at the start');
assert.deepEqual(shipProblems([]), ['dd: no keys'], 'a ship unit needs keys');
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

// What flies keeps its shape (ADR-0031). Immersive mode holds the aircraft level, clear of the highest ground they fly
// over: an air strike's run through its target on its heading, and a drop's zone.
{
  const run = airGround({ type: 'airstrike', at: [100, -50], spread: 100, h: 90 }), xs = run.filter((_, i) => i % 2 === 0), ys = run.filter((_, i) => i % 2);
  assert.ok(ys.every(y => Math.abs(y + 50) < 1e-9) && Math.abs(xs[0] + 700) < 1e-9 && Math.abs(xs.at(-1) - 900) < 1e-9, 'a strike heading east is read along its run, 8 spreads each side of the target');
  assert.ok(xs.every((x, i) => !i || (x - xs[i - 1] > 0 && x - xs[i - 1] <= 50 + 1e-9)), 'at points no more than a step apart');
  const north = airGround({ type: 'airstrike', at: [0, 0], spread: 100, h: 0 });
  assert.ok(north.every((v, i) => i % 2 || Math.abs(v) < 1e-9) && Math.abs(north[1] + 800) < 1e-9 && Math.abs(north.at(-1) - 800) < 1e-9, 'a heading of 0 runs north');
  const zone = airGround(df), corners = df.zone.length * 2;
  assert.deepEqual(zone.slice(0, corners), df.zone.flat(), "a drop's zone is read at its corners");
  assert.ok(zone.length > corners + 100 && zone.slice(corners).every((v, i, a) => i % 2 || inZone(df.zone, v, a[i + 1])), 'and at points all over it, none outside');
  assert.deepEqual(airGround({ type: 'smoke' }), [], 'what is neither flies over nothing');
}
// A skin's air hook draws in layers, so the 3D view can lay the shadows, the spent chutes, the landed gliders and the men
// on the ground and hold the aircraft above it: layer 1 then layer 2 must draw what layer 0 draws, no more and no less.
{
  const inked = (skin, f, D, layer, dark = 0) => { // every stroke and fill the hook makes: its style, its transform and its path
    const out = [], st = {}, stack = [];
    let path = [], tf = [];
    const mark = kind => out.push(JSON.stringify([kind, kind === 'stroke' ? [st.strokeStyle, st.lineWidth] : st.fillStyle, tf, path]));
    const ctx = new Proxy({}, {
      set: (_, k, v) => { st[k] = v; return true; },
      get: (_, k) => (...a) => {
        if (k === 'beginPath') path = [];
        else if (k === 'save') stack.push(tf);
        else if (k === 'restore') tf = stack.pop();
        else if (k === 'translate' || k === 'rotate') tf = [...tf, k, ...a];
        else if (k === 'stroke' || k === 'fill') mark(k);
        else if (k === 'fillRect') { path = a; mark('fillRect'); path = []; }
        else path = [...path, k, ...a];
      },
    });
    skin.air(ctx, { sx: x => x * 0.4 + 700, sy: y => 400 - y * 0.4, z: 0.4, dark, W: 1400, H: 800, B: db }, f, 3, D, layer);
    return out;
  };
  const strike = { type: 'airstrike', at: [0, 0], spread: 150, h: 60 }, cases = [['an air strike', strike, null, 0]];
  for (const [name, f, at] of [['a parachute drop', df, '13:35'], ['a parachute drop on the ground', df, '13:50'], ['a glider landing', gf, '13:35'], ['gliders on the ground', gf, '13:50']])
    for (const dark of [0, 1]) cases.push([`${name}${dark ? ' by night' : ''}`, f, T(at), dark]);
  for (const skin of [classicThemeFor({ date: '1944-09-17' }), classicThemeFor({ date: '1918-09-12' })]) for (const [name, f, at, dark] of cases) {
    const layer = n => inked(skin, f, at == null ? null : dropAt(f, at, 3, 60), n, dark), [all, down, up] = [0, 1, 2].map(layer);
    assert.deepEqual([...down, ...up].sort(), [...all].sort(), `${skin.id}: ${name} in two layers is what it is in one`);
    if (!all.length) continue; // this skin does not draw it
    const styles = a => new Set(a.map(s => [JSON.parse(s)[1]].flat()[0])); // the colours
    if (f === strike) assert.ok(styles(down).size === 1 && up.length > down.length && !styles(up).has([...styles(down)][0]), `${skin.id}: an air strike's shadows lie on the ground in their one shade, and nothing that flies wears it`);
    else if (at === T('13:50')) assert.ok(down.filter(s => s.startsWith('["fillRect"')).length === 8 && !up.some(s => s.startsWith('["fillRect"')), `${skin.id}: the men of ${name} walk on the ground`);
  }
  const ww2 = classicThemeFor({ date: '1944-09-17' }), parts = n => inked(ww2, gf, dropAt(gf, T('13:59'), 3, 60), n).length;
  assert.ok(dropAt(gf, T('13:59'), 3, 60).nCraft === 0 && parts(1) > 0 && parts(1) === parts(0) && parts(2) === 0, 'ww2: gliders that have landed, and their shadows, lie on the ground once the tugs have gone');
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
// The chapter clock fits the recording, then spends more time on movement than on still ground.
assert.equal(PACING.beat, JSON.parse(readFileSync('narration.json', 'utf8')).audit.beat);
const hb = normalizeBattle({ start: '07:00', end: '09:00', speed: 10, units: [{ id: 'm', type: 'infantry', strength: 100, keys: [{ t: '07:00', x: 0, y: 0 }, { t: '09:00', x: 1000, y: 0 }] }],
  events: [{ t: '07:00', at: [0, 0], view: 400 }, { t: '08:00', at: [0, 0], view: 400, speed: 60 }, { t: '08:40', at: [0, 0], view: 400, speed: 60 }] });
const hLines = [20, 10, 25], paced = chapterSeconds(hb), hurried = chapterSeconds(hb, 1 / 30, hb.endT, hLines);
assert.deepEqual(paced.map(Math.round), [360, 40, 20], 'no lines, no hurry: each chapter at its own pace');
assert.deepEqual(hurried.map(Math.round), [32, 18, 26], 'compress long chapters and stretch the last to its line plus the beat');
const slow = chapterClock(hb, 2, 25);
assert.ok(slow.at(24)[0] < slow.at(25)[0] && slow.at(25)[0] < hb.endT, 'the map keeps moving through the last word');
assert.ok(playTime(hb, hLines) < playTime(hb), 'the battle plays shorter with its lines');
// Equal battle times, but the second half covers the entire map. Make room for it even
// when the usual gap would be shorter. The cubic can peak at 1.5 times the average rate.
const crossing = normalizeBattle({ start: 0, end: 7200, extent: 1000, speed: 10, lapse: 600,
  units: [{ id: 'm', type: 'infantry', strength: 100, keys: [{ t: 0, x: 0, y: 0 }, { t: 3600 }, { t: 7200, x: 1000 }] }],
  events: [{ t: 0 }, { t: 7200 }] });
const travel = chapterClock(crossing, 0, 1);
assert.ok(travel.at(travel.duration / 2)[0] > 3600, 'the quiet half passes faster');
for (let w = 0; w < travel.duration; w += 0.01) {
  const [t, rate] = travel.at(w);
  if (t >= 3600) assert.ok(rate <= 1.5 * 3600 / PACING.crossing + 1e-6, 'the fastest unit limits the clock');
}
assert.equal(chapterClock(crossing, 1, 5).duration, 5, 'a chapter starting at the end is read in full');
assert.equal(Math.round(chapterSeconds(crossing, 0.1, crossing.endT, [1, 5])[1]), 5);
// The first 90 seconds after the words are quiet, then a unit moves. Even with
// a high lapse rate, one frame must still show the start of the action.
const brief = normalizeBattle({ start: 0, end: 7200, extent: 1000, speed: 120, lapse: 7200,
  units: [{ id: 'm', type: 'infantry', strength: 100, keys: [{ t: 0, x: 0, y: 0 }, { t: 480 }, { t: 7200, x: 500 }] }],
  events: [{ t: 0, cues: [{ at: 'start', t: 300 }] }] });
const cueClock = chapterClock(brief, 0, { seconds: 6, cues: [{ at: 'start', s: 2.58 }] });
assert.equal(cueClock.at(2.58)[0], 300);
assert.ok(cueClock.at(2.58 + 1 / 60)[0] <= 305, 'a brief lapse never swallows the start of the cue');
const jb = normalizeBattle({ start: '07:00', end: '09:00', speed: 10, units: [{ id: 'm', type: 'infantry', strength: 100, keys: [{ t: '07:00', x: 0, y: 0 }, { t: '09:00', x: 1000, y: 0 }] }],
  events: [{ t: '07:00', at: [0, 0], view: 400, speed: 60 }, { t: '07:01', at: [0, 0], view: 400, speed: 60, joined: true }, { t: '08:00', at: [0, 0], view: 400 }] });
const jSecs = chapterSeconds(jb, 1 / 30, jb.endT, [5, 10, null]);
assert.deepEqual(jSecs.slice(0, 2).map(Math.round), [5, 20], 'a joined line can start as soon as the previous one finishes');
assert.deepEqual(sentences('Maj. Gen. S. D. Lee opened fire. Brig. Gen. Hood advanced; he was stopped. The U.S. Army held at 7.30 p.m. Then it rained... Night fell.'),
  ['Maj. Gen. S. D. Lee opened fire.', 'Brig. Gen. Hood advanced; he was stopped.', 'The U.S. Army held at 7.30 p.m. Then it rained... Night fell.'], 'sentences keep names, ranks, initialisms and ellipses whole');
assert.deepEqual(sentences('“Hold!” he cried. ‘Fire,’ said Col. Smith. 3,000 men fell.'), ['“Hold!” he cried.', '‘Fire,’ said Col. Smith.', '3,000 men fell.'], 'a sentence may end in a quote or open with one or a figure');
const fit60 = s => s.length <= 60;
assert.deepEqual(paginate('The first line holds here. The second line follows it. And then a third one comes.', fit60),
  ['The first line holds here. The second line follows it.', 'And then a third one comes.'], 'pages pack whole sentences');
const long = 'The brigade crossed the creek under fire and went on up the slope; the guns on the ridge tore it apart. They fell back.';
assert.deepEqual(paginate(long, fit60), ['The brigade crossed the creek under fire and went on up the slope;', 'the guns on the ridge tore it apart. They fell back.'], 'a sentence too long breaks after its semicolon');
assert.ok(paginate('A sentence that runs well past sixty characters with no semicolon at all in it. Short.', fit60).length === 2, 'a clause too long keeps a page to itself');
{ // the clock follows the voice (ADR-0038): a cue ties words of a line to a moment of the battle
  const said = 'They came on. The regulars fired. "Fire, for God\'s sake, fire!"';
  assert.equal(cuePlace(said, 'fired'), said.indexOf('fired'), 'a cue stands where its words do');
  assert.equal(cuePlace(said, 'fire'), said.lastIndexOf('fire'), 'whole words only: "fire" is not the start of "fired", and case counts');
  assert.equal(cuePlace(said, 'Fire, for God'), said.indexOf('Fire,'), 'a cue may open inside a quotation');
  assert.equal(cuePlace('A shot, then a shot.', 'shot'), -1, 'words that come twice name no one moment');
  assert.equal(cuePlace(said, 'retired'), -1, 'words the line does not have');
  const cued = { cues: [{ at: 'a', t: 5 }, { at: 'b', sound: 'x' }, { at: 'c', t: 9 }] };
  assert.deepEqual(anchors(cued, { cues: [{ at: 'a', s: 1 }, { at: 'b', s: 2 }, { at: 'c', s: 3 }] }), [{ s: 1, t: 5 }, { s: 3, t: 9 }], 'the anchors are the cues with a time and a moment');
  assert.deepEqual(anchors(cued, { cues: [{ at: 'a', s: 1 }, { at: 'b', s: 2 }, { at: 'other', s: 3 }] }), [{ s: 1, t: 5 }], 'a moment for other words is not used');
  assert.deepEqual(anchors(cued, { seconds: 9 }), [], 'no moments, no anchors');
  const fb = normalizeBattle({ start: '07:00', end: '09:00', speed: 10, units: [{ id: 'm', type: 'infantry', strength: 100, keys: [{ t: '07:00', x: 0, y: 0 }, { t: '09:00', x: 1000, y: 0 }] }],
    events: [{ t: '07:00', at: [0, 0], view: 400, narration: 'One. Two fired. Three ran.', cues: [{ at: 'fired', t: '07:10' }, { at: 'ran', t: '07:12' }] }, { t: '08:00', at: [0, 0], view: 400 }] });
  const fl = [{ seconds: 30, cues: [{ at: 'fired', s: 10 }, { at: 'ran', s: 25 }] }, null], [f1, f2] = cueSheet(fb, fl), [w1] = cueSheet(fb, fl, false);
  assert.ok(Math.abs(f1.late) < 0.1 && Math.abs(f2.late) < 0.1, `each action starts as its words are spoken (${f1.late.toFixed(2)} s, ${f2.late.toFixed(2)} s)`);
  assert.ok(Math.abs(f1.pace - 6) < 0.1 && Math.abs(f2.pace - 0.8) < 0.1, `the clock runs at 6 times the chapter's speed to the first, then at 0.8 (${f1.pace.toFixed(2)}, ${f2.pace.toFixed(2)})`);
  assert.ok(w1.late > 20, `at the chapter's own pace the action comes long after the words (${w1.late.toFixed(1)} s)`);
  const clock = chapterClock(fb, 0, fl[0]);
  assert.equal(clock.at(10)[0], T('07:10'));
  assert.equal(clock.at(25)[0], T('07:12'));
  const cueErr = (cues, ...want) => assert.deepEqual(validate(normalizeBattle({ id: 'v', name: 'v', date: 'd', place: 'p', origin: {}, extent: 1000, start: '07:00', end: '09:00', sides: { a: {} },
    units: [{ id: 'm', side: 'a', name: 'm', type: 'infantry', strength: 100, keys: [{ t: '07:05', x: 0, y: 0, state: 'line' }, { t: '07:10', x: 0, y: 0, state: 'firing' }, { t: '09:00', x: 0, y: 0, state: 'line' }] }],
    events: [{ t: '07:00', title: 'One', text: 't', narration: 'They came on. The regulars fired. Then they ran.', at: [0, 0], view: 400, cues }, { t: '08:00', title: 'Two', text: 't', at: [0, 0], view: 400 }] })), want, want.join('; ') || 'well-formed cues');
  cueErr([{ at: 'came on', t: '07:06', unit: 'm', state: 'line' }, { at: 'fired', t: '07:10', unit: 'm', state: 'firing', sound: 'a volley', take: 'flintlock/volley-4.m4a' }, { at: 'ran', sound: 'men running' }]);
  cueErr([{ at: 'charged', t: '07:10' }], 'event "One" cue "charged": its words must stand once in the chapter\'s line, as whole words');
  cueErr([{ at: 'fired', t: '07:10' }, { at: 'came on', t: '07:12' }], 'event "One" cue "came on": cues go in the order their words are spoken');
  cueErr([{ at: 'came on', t: '07:12' }, { at: 'fired', t: '07:10' }], 'event "One" cue "fired": its time is before the cue ahead of it, so the clock cannot follow the voice');
  cueErr([{ at: 'fired', t: '08:10' }], 'event "One" cue "fired": its time is outside the chapter');
  cueErr([{ at: 'came on', t: '07:00' }]); // a cue with no take may stand on the chapter's start
  cueErr([{ at: 'came on', t: '07:00', sound: 'a volley', take: 'flintlock/volley-4.m4a' }], 'event "One" cue "came on": a cue with a take must come after the chapter\'s start, or it sounds between two lines');
  cueErr([{ at: 'fired' }], 'event "One" cue "fired": needs a time (t), a sound, or both');
  cueErr([{ at: 'fired', take: 'flintlock/volley-4.m4a' }], 'event "One" cue "fired": needs a time (t), a sound, or both', 'event "One" cue "fired": a take needs the sound it stands for');
  cueErr([{ at: 'fired', sound: 'a volley', take: 'volley-4' }], 'event "One" cue "fired": take must be "<era or common>/<file>.m4a"');
  cueErr([{ at: 'fired', sound: 'a volley', take: 'flintlock/volley-4.m4a', shift: -0.4 }]); // the take sounds 0.4 s before its words (ADR-0039)
  cueErr([{ at: 'fired', sound: 'a volley', shift: 1 }], 'event "One" cue "fired": shift is the seconds a take sounds after its words (before them when negative), at most 5 either way');
  cueErr([{ at: 'fired', sound: 'a volley', take: 'flintlock/volley-4.m4a', shift: 9 }], 'event "One" cue "fired": shift is the seconds a take sounds after its words (before them when negative), at most 5 either way');
  cueErr([{ at: 'fired', sound: 'drums', take: 'flintlock/volley-4.m4a', hold: 20 }]); // the take goes round for 20 s (ADR-0040)
  cueErr([{ at: 'fired', sound: 'drums', hold: 20 }], 'event "One" cue "fired": hold is the seconds its take goes on sounding, repeating as it must, at most 120, and needs a take');
  cueErr([{ at: 'fired', sound: 'drums', take: 'flintlock/volley-4.m4a', hold: 500 }], 'event "One" cue "fired": hold is the seconds its take goes on sounding, repeating as it must, at most 120, and needs a take');
  {
    // A held sound's voices: the take once from its start, then repeats from inside its fade, each rising as the last falls.
    const plan = loopPlan(5, { loop: 1 }, 20);
    assert.deepEqual(plan.map(v => +v.at.toFixed(2)), [0, 3.95, 7.85, 11.75, 15.65], 'a repeat comes in an overlap before the body ends');
    assert.deepEqual([plan[0].offset, plan[1].offset, plan[0].rise, plan[1].rise], [0, 0.05, 0, 1], 'the first plays its own fade in; a repeat skips it and rises over the overlap');
    assert.deepEqual(plan[0].fall.map(x => +x.toFixed(2)), [3.95, 4.95], 'a voice falls as the next rises');
    assert.deepEqual(plan.at(-1).fall.map(x => +x.toFixed(2)), [19.7, 20], 'the last fades out at the hold');
    assert.deepEqual(loopPlan(5, {}, 3), [{ at: 0, offset: 0, rise: 0, fall: [2.7, 3] }], 'a hold shorter than the take cuts it short with a fade');
    assert.deepEqual(loopPlan(5, {}, 5), [{ at: 0, offset: 0, rise: 0, fall: null }], 'a hold of the take\'s own length plays it once');
    assert.ok(loopPlan(6, { fade: [1.5, 2], loop: 0.8 }, 30).slice(1).every(v => v.offset === 1.5), 'a repeat starts after a long fade in');
  }
  {
    // Each play of a scripted take varies (ADR-0043): rate 1 ± 3 %, gain ± 1.5 dB; a held one keeps rate 1 for loopPlan.
    const dB = g => 20 * Math.log10(g), lo = vary(() => 0), hi = vary(() => 1 - 1e-12);
    assert.deepEqual([+lo.rate.toFixed(6), +dB(lo.gain).toFixed(6), +hi.rate.toFixed(6), +dB(hi.gain).toFixed(6)], [1 - VARY.rate, -VARY.dB, 1 + VARY.rate, VARY.dB], 'the variation reaches its bounds and no further');
    assert.deepEqual([VARY.rate, VARY.dB], [0.03, 1.5], 'a scripted take varies by 3 % in rate and 1.5 dB in gain');
    const plays = Array.from({ length: 2000 }, () => vary()), held = Array.from({ length: 200 }, () => vary(Math.random, true));
    assert.ok(plays.every(v => Math.abs(v.rate - 1) <= VARY.rate && Math.abs(dB(v.gain)) <= VARY.dB), 'every play stays inside the bounds');
    assert.ok(new Set(plays.map(v => v.rate)).size > 1000 && new Set(plays.map(v => v.gain)).size > 1000, 'plays differ from one another');
    assert.ok(held.every(v => v.rate === 1 && Math.abs(dB(v.gain)) <= VARY.dB) && new Set(held.map(v => v.gain)).size > 100, 'a held sound varies its gain only, so its repeats keep the timing loopPlan works out');
    // Every take that plays to its end fades out (Dave, 2026-12-14): the last quarter of what is heard, at most 1.5 s.
    assert.deepEqual([tailFade(0), tailFade(0.4), tailFade(3), tailFade(6), tailFade(30)], [0, 0.1, 0.75, 1.5, 1.5], 'the end fade is a quarter of the take, at most 1.5 s');
    // Aircraft sit near the scripted sounds every battle plays, not 14 dB over them (Dave, 2026-12-14).
    assert.ok(LAYERS.air - LAYERS.script <= 6, `the aircraft fader is ${LAYERS.air - LAYERS.script} dB over the scripted sounds; at most 6`);
  }
  cueErr([{ at: 'fired', t: '07:08', unit: 'm', state: 'firing' }], 'event "One" cue "fired": m is line then, not firing');
  cueErr([{ at: 'fired', t: '07:02', unit: 'm' }], 'event "One" cue "fired": m is not on the map then');
  cueErr([{ at: 'fired', t: '07:10', unit: 'x' }], 'event "One" cue "fired": unknown unit x');
}
{ // the time before the first chapter is the first chapter's, as its line is read from the end of the opening shot
  const lb = normalizeBattle({ start: '07:00', end: '08:00', speed: 60, lapse: 60, units: [], events: [{ t: '07:10', at: [0, 0], view: 400 }, { t: '07:40', at: [0, 0], view: 400 }] });
  assert.deepEqual(chapterSeconds(lb).map(Math.round), [40, 20], 'the ten minutes before the first chapter are counted in its time on screen');
  const early = chapterSeconds(lb, 1 / 30, lb.endT, [10, null])[0] - 10;
  assert.ok(Math.abs(early - PACING.quiet) < 0.05, 'the first line counts from the start of playback');
}
{ // the strip turns with the voice (#293): a page starts at its first sentence's mark
  const script = 'One two three. Four five six; seven eight nine. Ten.', pages = ['One two three.', 'Four five six;', 'seven eight nine. Ten.'];
  assert.deepEqual(pageTimes(script, pages, [0.1, 2, 6], 8), [0.1, 2, 2 + (15 / 33) * 4], 'a page that opens a sentence starts at its mark; one after a semicolon at its share of the sentence');
  assert.deepEqual(pageTimes(script, pages, undefined, 8), [0, (15 / 53) * 8, (30 / 53) * 8], 'with no marks a page starts at its share of the line');
  assert.deepEqual(pageTimes(script, pages, [0, 1], 8), pageTimes(script, pages, undefined, 8), 'marks that do not match the sentences are not used');
}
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

// Immersive mode's tilted view keeps to the map (ADR-0030). `seen` casts the view's four corner rays, as the 3D camera
// does, and gives where each lands on a level: [east, north] in metres.
const DEG = Math.PI / 180, LAP = [1536, 830], TILT = { a: 50 * DEG, fov: 30 * DEG };
const seen = (c, [W, H], { a, fov, look = 0 }, level) => {
  const T = Math.tan(fov / 2), d = H / c.zoom / (2 * T), eye = [c.x, c.y - d * Math.sin(a), look + d * Math.cos(a)];
  const fwd = [0, Math.sin(a), -Math.cos(a)], right = [1, 0, 0], up = [0, Math.cos(a), Math.sin(a)];
  return [[-1, -1], [1, -1], [-1, 1], [1, 1]].map(([sx, sy]) => {
    const ray = fwd.map((f, i) => f + sx * (W / H) * T * right[i] + sy * T * up[i]), k = (eye[2] - level) / -ray[2];
    return [eye[0] + ray[0] * k, eye[1] + ray[1] * k];
  });
};
const onMap = (c, win, o, E, levels = [0]) => levels.every(l => seen(c, win, o, l).every(([x, y]) => Math.abs(x) <= E / 2 + 1e-6 && Math.abs(y) <= E / 2 + 1e-6));
const whole = { x: 0, y: 0, zoom: 830 / 2000 }, close = { x: 120, y: -80, zoom: 5 };
assert.ok(!onMap(whole, LAP, TILT, 2000), 'tilted, a camera that shows the whole map looks past its edge');
const fitted = tiltFit(whole, ...LAP, 2000, TILT), reach = Math.max(...seen(fitted, LAP, TILT, 0).map(([x]) => x));
assert.ok(onMap(fitted, LAP, TILT, 2000) && fitted.zoom > whole.zoom, `tiltFit moves it closer until the view keeps to the map (zoom ${whole.zoom.toFixed(3)} to ${fitted.zoom.toFixed(3)})`);
assert.ok(Math.abs(reach - 1000) < 0.01, `and no closer than that: the far edge spans the map (${reach.toFixed(2)} m of 1000)`);
assert.deepEqual(tiltFit(close, ...LAP, 2000, TILT), close, 'a camera whose view is on the map stays as it is');
assert.deepEqual(tiltFit(fitted, ...LAP, 2000, TILT), fitted, 'and so does one already fitted');
for (const [x, y] of [[990, 990], [-990, -990], [990, -990], [-990, 990], [0, 990], [-990, 0]]) {
  const c = tiltFit({ x, y, zoom: 5 }, ...LAP, 2000, TILT);
  assert.ok(c.zoom === 5 && onMap(c, LAP, TILT, 2000), `a close camera at the map's edge (${x}, ${y}) is slid onto the map and comes no closer`);
}
const tall = tiltFit(whole, 600, 900, 2000, TILT);
assert.ok(onMap(tall, [600, 900], TILT, 2000) && Math.max(...seen(tall, [600, 900], TILT, 0).map(([, y]) => y)) - Math.min(...seen(tall, [600, 900], TILT, 0).map(([, y]) => y)) > 1999.9, 'in a tall window the depth of the view sets the distance');
const flatFit = tiltFit(whole, ...LAP, 2000, { a: 0, fov: 30 * DEG });
assert.ok(Math.abs(flatFit.zoom - 1536 / 2000) < 1e-6, 'overhead it is the map filling the window');
const hilly = { ...TILT, look: 150, lo: 0, hi: 240 }, onHill = tiltFit(whole, ...LAP, 2000, hilly);
assert.ok(onMap(onHill, LAP, hilly, 2000, [0, 240]) && onHill.zoom > fitted.zoom, 'over a rim that rises and falls the view is over the map at the lowest and at the highest rim, so it comes closer still');
assert.ok(onMap(tiltFit(whole, ...LAP, 2000, { ...TILT, inset: 10 }), LAP, TILT, 1980), 'an inset keeps the view that far inside the edge');
assert.equal(tiltFit({ x: 0, y: 0, zoom: 12 }, ...LAP, 40, TILT).zoom, 12, 'a camera as close as the app allows is never moved closer');

// Near the map's edge the tilted view lowers its tilt before it slides (ADR-0036). tiltAim gives the tilt; easeTilt
// eases the tilt shown toward it.
const EDGE = { ...TILT, floor: 30 * DEG }, still = (c, a) => { const f = tiltFit(c, ...LAP, 2000, { ...EDGE, a }); return f.x === c.x && f.y === c.y && f.zoom === c.zoom; };
assert.equal(tiltAim(close, ...LAP, 2000, EDGE), EDGE.a, 'a camera that keeps to the map at the full tilt keeps the full tilt');
assert.ok(still(close, EDGE.a), 'and does not move');
const north = { x: 0, y: 700, zoom: 2 }, northA = tiltAim(north, ...LAP, 2000, EDGE);
assert.ok(!still(north, EDGE.a), 'the full tilt would slide a camera near the north edge');
assert.ok(northA < EDGE.a - DEG && northA >= EDGE.floor, `so it gets a lower tilt, no lower than the floor (${(northA / DEG).toFixed(1)}°)`);
assert.ok(still(north, northA) && onMap(north, LAP, { ...TILT, a: northA }, 2000), 'at which it does not move, and its whole view is over the map');
assert.ok(!still(north, northA + 0.5 * DEG), 'and it is the highest such tilt');
for (const [x, y] of [[0, 990], [990, 990], [-990, 0], [0, -990]]) {
  const c = { x, y, zoom: 5 }, a = tiltAim(c, ...LAP, 2000, EDGE), now = tiltFit(c, ...LAP, 2000, { ...EDGE, a }), then = tiltFit(c, ...LAP, 2000, EDGE);
  assert.ok(a === EDGE.floor && !still(c, a), `a camera at the edge (${x}, ${y}) that does not fit at the floor gets the floor`);
  assert.ok(now.zoom === 5 && Math.hypot(now.x - x, now.y - y) <= Math.hypot(then.x - x, then.y - y) + 1e-9 && onMap(now, LAP, { ...TILT, a }, 2000), 'and slides no further than at the full tilt, onto the map');
}
assert.equal(tiltAim(whole, ...LAP, 2000, EDGE), EDGE.a, 'a camera too big for the map keeps the full tilt');
assert.deepEqual(tiltShow(whole, ...LAP, 2000, EDGE, tiltAim(whole, ...LAP, 2000, EDGE)), fitted, 'and gets the camera tiltFit gave it before');
for (const c of [whole, { x: 300, y: 600, zoom: 0.45 }]) for (const a of [35, 40, 45].map(d => d * DEG)) {
  const now = tiltShow(c, ...LAP, 2000, EDGE, a), then = tiltFit(c, ...LAP, 2000, EDGE);
  assert.ok(now.zoom === then.zoom && Math.hypot(now.x - c.x, now.y - c.y) <= Math.hypot(then.x - c.x, then.y - c.y) + 1e-9 && onMap(now, LAP, { ...TILT, a }, 2000),
    `while the tilt shown is below the full tilt (${a / DEG}°), a camera too big for the map comes as close as at the full tilt and slides no further`);
}
{
  const st = {}, dt = 1 / 60, trail = [];
  easeTilt(st, EDGE.a, dt, EDGE.floor, EDGE.a);
  for (let i = 0; i < 240; i++) trail.push(easeTilt(st, EDGE.floor, dt, EDGE.floor, EDGE.a)); // the aim jumps 20° down
  const speeds = trail.map((a, i) => (a - (i ? trail[i - 1] : EDGE.a)) / dt);
  assert.ok(Math.abs(trail[0] - EDGE.a) <= TILT_ACC * dt * dt + 1e-12, `when the aim jumps, the tilt shown does not (${((EDGE.a - trail[0]) / DEG).toFixed(4)}° in the first frame)`);
  assert.ok(speeds.every(v => Math.abs(v) <= TILT_RATE + 1e-9) && speeds.every((v, i) => !i || Math.abs(v - speeds[i - 1]) <= TILT_ACC * dt + 1e-9), 'it moves no faster than TILT_RATE and gathers its speed no faster than TILT_ACC');
  assert.ok(trail.every(a => a >= EDGE.floor) && Math.abs(trail.at(-1) - EDGE.floor) < 0.01 * DEG, `and comes to rest on the floor without passing it, in ${(trail.findIndex(a => a - EDGE.floor < 0.1 * DEG) * dt).toFixed(1)} s`);
  let worst = 0;
  for (let i = 0; i < 300; i++) { const aim = EDGE.floor + 8 * (1 - Math.cos(i / 60)) * DEG; worst = Math.max(worst, Math.abs(easeTilt(st, aim, dt, EDGE.floor, EDGE.a) - aim)); }
  assert.ok(worst < 0.2 * DEG, `it follows an aim that moves smoothly closely (${(worst / DEG).toFixed(3)}° behind at most)`);
  const moving = { ...st }, held = easeTilt(st, EDGE.floor + 10 * DEG, 0, EDGE.floor, EDGE.a);
  assert.ok(held === moving.a && st.v === moving.v, 'a frame with no time passed leaves the tilt and its speed as they were');
}

// A band of real ground round the map (ADR-0037): the tilted view keeps to the band inside its fade, not to the map.
{
  const E = 2000, band = { origin: { lat: 40, lon: -77 }, cols: 100, rows: 100, spacing: 42, z: new Array(10000).fill(100) }, K = tiltKeep(E, band); // 4200 m a side
  assert.equal(tiltKeep(E, null), E, 'without a band the tilted view keeps to the map');
  assert.ok(Math.abs(K - (4200 - 2200 * BAND_FADE)) < 1e-9, `with one it keeps to the band inside its fade (${K} m)`);
  // Follow's frames as followAim leaves them, the map filling the window or closer, at its corners and its north edge.
  for (const zoom of [1536 / E, 1, 2, 5]) for (const [sx, sy] of [[1, 1], [-1, 1], [0, 1], [1, -1], [-1, -1]]) {
    const c = { x: sx * Math.max(0, E / 2 - 768 / zoom), y: sy * Math.max(0, E / 2 - 415 / zoom), zoom };
    if (zoom >= 1) assert.notDeepEqual(tiltFit(c, ...LAP, E, TILT), c, `without a band the full tilt slides Follow's frame at (${c.x.toFixed(0)}, ${c.y.toFixed(0)}) at ${zoom.toFixed(2)} px a metre`);
    assert.deepEqual(tiltFit(c, ...LAP, K, TILT), c, `with a band that frame stays where Follow put it (${c.x.toFixed(0)}, ${c.y.toFixed(0)}, ${zoom.toFixed(2)} px a metre)`);
    assert.ok(tiltAim(c, ...LAP, K, EDGE) === EDGE.a && onMap(c, LAP, TILT, K), 'at the full tilt, its whole view over the band short of the fade');
  }
  // The band's ground: the map's at its edge, the band's own three cells out, and its rim's heights for tiltFit.
  const terrain = { origin: band.origin, cols: 10, rows: 10, spacing: 200, z: new Array(100).fill(50) }, b = { extent: E, water: null };
  const g = bandGround(b, terrain, band, 3, (x, y) => x / 100), out = BAND_BLEND * band.spacing;
  assert.ok(g.height(500, 200) === 5 && g.height(1000, 0) === 10, 'on the map the height is the map mesh\'s');
  assert.ok(Math.abs(g.height(1000.01, 300) - 10) < 0.01, 'just past the edge the band meets the map without a step');
  assert.ok(g.height(1000 + 2 * out, 300) === 150 && g.height(-1000 - 2 * out, 0) === 150, `and well past ${out} m out it is the band's own, 50 m over the map's lowest ground, 3 times`);
  for (const x of [1000.5, 1010, 1050, 1100, 1300]) { // the height is the mesh's: on every grid line through x it lies on the straight line between vertices
    const j = g.xs.findIndex(v => v > x) - 1, i = g.ys.indexOf(g.ys.find(v => v < 300)) - 1, u = (x - g.xs[j]) / (g.xs[j + 1] - g.xs[j]), a = i * g.xs.length + j;
    assert.ok(Math.abs(g.height(x, g.ys[i]) - (g.H[a] + u * (g.H[a + 1] - g.H[a]))) < 1e-9, `the band's height at ${x} m is the mesh's own`);
  }
  assert.ok(g.lo === 150 && g.hi === 150 && g.keep === K, "the rim tiltFit keeps to is the band's");
  {
    const wet = bandGround({ extent: E, water: 120 }, terrain, band, 3, () => 0);
    assert.ok([2000, 1500, 1050, -1050].every(x => wet.height(x, 0) === 210), 'water in the band lies flat at the battle\'s water level, within the blend of the seam too');
  }
  // validate: a band must share the map's origin, which centres it on the map, and be wider than the map.
  const raw = JSON.parse(readFileSync('battles/gettysburg/battle.json', 'utf8')), gb = normalizeBattle(structuredClone(raw)), gt = JSON.parse(readFileSync('battles/gettysburg/terrain.json', 'utf8'));
  const gband = JSON.parse(readFileSync('battles/gettysburg/band.json', 'utf8')), bandProblems = x => validate(gb, gt, x).filter(p => p.startsWith('band:'));
  assert.deepEqual(bandProblems(gband), [], "Gettysburg's band is valid");
  assert.equal(bandProblems({ ...gband, origin: { ...gband.origin, lat: gband.origin.lat + 0.01 } }).length, 1, 'a band with another origin is not');
  assert.equal(bandProblems({ ...gband, spacing: gb.extent / gband.cols }).length, 1, 'nor is one no wider than the map');
  assert.equal(bandProblems({ ...gband, rows: gband.rows - 1 }).length, 2, 'nor one whose grid is not square');
  assert.equal(bandProblems({ ...gband, origin: {} }).length, 1, 'nor one with no origin');
  assert.ok(bandProblems({ origin: gband.origin, cols: 0, rows: 0, spacing: -10000, z: [] }).length >= 1, 'nor one with no cells');
  assert.equal(bandProblems({ ...gband, z: [null, ...gband.z.slice(1)] }).length, 1, 'nor one with a gap in its heights');
}

// Amphibious landings, reefs and naval gunfire, on the invented atoll in tools/fixtures/landing (ADR-0025)
const FIX = 'tools/fixtures/landing', fixRaw = JSON.parse(readFileSync(`${FIX}/battle.json`, 'utf8')), fixDem = JSON.parse(readFileSync(`${FIX}/terrain.json`, 'utf8'));
const atoll = (edit = r => r) => normalizeBattle(edit(structuredClone(fixRaw))), fx = atoll(), [, lvtWave, boatWave] = fx.features;
const shoreY = x => -150 - 0.00025 * x * x, REEF_EDGE = 650; // the fixture's north shore, and its reef's seaward edge out from it
const craftAt = (f, t) => { const D = landingAt(f, T(t)), out = []; for (let i = 0; D && i < D.nCraft; i++) out.push({ x: D.craft[4 * i], y: D.craft[4 * i + 1], st: D.craft[4 * i + 3] }); return out; };
const menAt = (f, t) => { const D = landingAt(f, T(t)), out = []; for (let i = 0; D && i < D.nMen; i++) out.push({ x: D.men[3 * i], y: D.men[3 * i + 1], wet: D.men[3 * i + 2] }); return out; };
assert.deepEqual(validate(fx, fixDem), [], 'the landing fixture is valid');
assert.ok(classicThemeFor(fixRaw).landing, 'the skin the fixture wears draws landings');
assert.ok(craftAt(lvtWave, '09:01').length > 10 && craftAt(lvtWave, '09:01').every(c => c.st === 0 && c.y > shoreY(c.x) + REEF_EDGE), 'LVTs on the run-in, still outside the reef');
assert.ok(craftAt(lvtWave, '09:20').every(c => c.st === 1 && Math.abs(c.y - shoreY(c.x)) < 30) && craftAt(lvtWave, '09:20').length === 30, 'every LVT crawls over the reef and stands on the beach');
assert.ok(menAt(lvtWave, '09:20').length > 0 && menAt(lvtWave, '09:20').every(m => !m.wet), 'the LVTs\' men get out dry on the beach');
const onReef = craftAt(boatWave, '09:47').filter(c => c.st === 1);
assert.ok(onReef.length > 0 && onReef.every(c => Math.abs(c.y - shoreY(c.x) - REEF_EDGE) < 8), `boats stopped short of the beach, on the reef's edge (${onReef.length} of them)`);
assert.ok(craftAt(boatWave, '09:55').every(c => c.st === 2) && craftAt(boatWave, '09:55').length > 0, 'the boats back off and run out once their men are out');
const wading = menAt(boatWave, '09:55').filter(m => m.wet);
assert.ok(wading.length > 5 && wading.every(m => m.y > shoreY(m.x) + 10 && m.y < shoreY(m.x) + REEF_EDGE + 10), `men in the water between the reef and the beach (${wading.length} dots)`);
assert.deepEqual(menAt(boatWave, '10:01'), menAt(boatWave, '10:01'), 'a landing is pure in battle time');
const b1 = fx.units.find(u => u.id === 'b1');
assert.ok(menAt(boatWave, '10:19:59').length > 0 && !menAt(boatWave, '10:20').length && !unitAt(b1, T('10:20') - 1) && unitAt(b1, T('10:20')), 'the unit takes over from its men at its key');
assert.equal(landingAt(boatWave, boatWave.sea[1]), null, 'nothing once the boats are gone and the units formed');
const lostAtSea = fx.fallen.filter(m => m.t > T('09:40') && m.t < T('10:20') && m.side === 'blue');
assert.ok(lostAtSea.length === 7 && lostAtSea.every(m => m.y > shoreY(m.x) + 10), `the men lost on the reef fall in the water (${lostAtSea.length} markers)`);
assert.ok(activity(fx, T('09:36'))[0], 'the boats\' run-in holds the time-lapse');
const highTide = atoll(r => { r.features[0].until = '09:00'; return r; }), [, , floated] = highTide.features;
assert.ok(menAt(floated, '09:55').every(m => !m.wet) && craftAt(floated, '09:47').filter(c => c.st === 1).every(c => Math.abs(c.y - shoreY(c.x)) < 30), 'once the reef no longer stands, the boats run in to the beach');
const landErr = (edit, ...want) => assert.deepEqual(validate(atoll(edit), fixDem), want, want.join('; '));
const second = r => r.features[2];
landErr(r => { Object.assign(second(r), { kind: 'raft', craft: 0, h: null, until: '09:30' }); return r; },
  'landing Second wave: kind must be lvt or boat', 'landing Second wave needs from before until', 'landing Second wave needs craft, a whole number of one or more', 'landing Second wave needs h, the heading of the run-in');
landErr(r => { second(r).craft = 2.5; return r; }, 'landing Second wave needs craft, a whole number of one or more');
landErr(r => { delete second(r).craft; return r; }, 'landing Second wave needs craft, a whole number of one or more');
landErr(r => { second(r).beach = [[0, 0], [100, 0]]; return r; }, 'landing Second wave needs a beach of three or more corners');
landErr(r => { second(r).beach[0] = [-1600, 0]; return r; }, 'landing Second wave: beach corner off map (-1600, 0)');
landErr(r => { r.features[0].poly[0] = [0, 1700]; return r; }, 'reef Reef: polygon corner off map (0, 1700)');
landErr(r => { second(r).units = ['b1', 'nobody', 'a1']; return r; }, 'landing Second wave: no unit nobody', 'landing Second wave: a1 is already in landing First wave');
landErr(r => { r.units.find(u => u.id === 'b2').keys[0].state = 'line'; return r; }, 'landing Second wave: b2 is on the map when the first craft lands');
landErr(r => { r.units.find(u => u.id === 'b2').keys[1].t = '09:45'; return r; }, 'landing Second wave: b2 forms up at 9:45 AM, before the last craft is in at 9:48 AM');
landErr(r => { for (const id of ['b1', 'b2']) r.units.find(u => u.id === id).keys[1].t = '09:55'; return r; },
  'landing Second wave: b1 forms up at 9:55 AM, but its last men cannot be ashore before 9:59 AM', 'landing Second wave: b2 forms up at 9:55 AM, but its last men cannot be ashore before 9:59 AM');
landErr(r => { delete r.features[3].until; return r; }, 'gunfire Bombardment needs at, from and until');
landErr(r => { r.features[3].until = '06:10'; return r; }, 'gunfire Bombardment needs from before until');
landErr(r => { r.features[3].at = [0, -1600]; return r; }, 'gunfire Bombardment: target off map (0, -1600)');

// Cave and tunnel defence, on the invented ridge in tools/fixtures/caves (ADR-0026)
const CAV = 'tools/fixtures/caves', cavRaw = JSON.parse(readFileSync(`${CAV}/battle.json`, 'utf8')), cavDem = JSON.parse(readFileSync(`${CAV}/terrain.json`, 'utf8'));
const ridgeFix = (edit = r => r) => normalizeBattle(edit(structuredClone(cavRaw))), rf = ridgeFix(), [, ridgeCaves, knollTunnels, reverseSlope] = rf.features;
const garrison = id => rf.units.find(x => x.id === id);
assert.deepEqual(validate(rf, cavDem), [], 'the caves fixture is valid');
assert.ok(classicThemeFor(cavRaw).cave, 'the skin the fixture wears draws caves');
assert.deepEqual(['07:10', '07:20', '08:50', '09:30', '09:50', '10:59'].map(t => caveAt(ridgeCaves, T(t))), ['quiet', 'firing', 'quiet', 'firing', 'sealed', 'sealed'],
  'a cave is quiet, fires while a span of its fire runs, and is sealed from then on');
assert.deepEqual([caveAt(reverseSlope, T('10:20')), caveAt({ ...reverseSlope, from: T('08:00'), until: T('10:30') }, T('07:59')), caveAt({ ...reverseSlope, until: T('10:30') }, T('10:30'))],
  ['firing', null, null], 'a cave shows only between its from and until');
const hiddenThrough = (u, t0, t1) => { for (let t = T(t0); t < T(t1); t += 30) if (unitAt(u, t)) return false; return true; };
assert.ok(hiddenThrough(garrison('rg'), '07:00', '11:00'), 'a garrison the record keeps hidden stays hidden while its caves fire and after they are sealed');
assert.ok(hiddenThrough(garrison('kg'), '07:00', '10:15') && unitAt(garrison('kg'), T('10:15')) && !unitAt(garrison('kg'), T('10:57')),
  'the knoll garrison shows only from its first visible key, and goes back underground at its hidden key');
const quietCave = normalizeBattle({ start: '07:00', end: '10:00', speed: 10, lapse: 600, units: [],
  features: [{ type: 'cave', side: 'red', mouths: [[0, 0, 0]], fire: [{ from: '07:30', until: '09:30' }], sealed: '09:40' }] });
assert.deepEqual([activity(quietCave, T('07:29'))[0], activity(quietCave, T('08:30'))[0], activity(quietCave, T('09:41'))[0]], [true, false, true],
  'a cave opening fire or sealed holds the time-lapse, as a feature appearing does; its fire alone does not, as guns firing in place do not');
const caveErr = (edit, ...want) => assert.deepEqual(validate(ridgeFix(edit), cavDem), want, want.join('; '));
const ridge = r => r.features[1];
caveErr(r => { Object.assign(r.features[3], { side: 'green', mouths: [] }); return r; }, 'cave Reverse slope: unknown side green', 'cave Reverse slope needs mouths, each [x, y, h]');
caveErr(r => { ridge(r).mouths = [[0, 0], [0, 1300, 180]]; return r; }, 'cave Ridge caves: a mouth is [x, y, h], not [0,0]', 'cave Ridge caves: mouth off map (0, 1300)');
caveErr(r => { Object.assign(r.features[3], { fire: [] }); return r; }, 'cave Reverse slope needs units or fire: the garrison the record names, or when it fired');
caveErr(r => { ridge(r).fire[0].until = '07:10'; return r; }, 'cave Ridge caves: each fire needs from before until');
caveErr(r => { ridge(r).fire[1].until = '09:55'; return r; },
  'cave Ridge caves: fire from 9:00 AM to 9:55 AM runs outside the cave\'s time (shown from 7:00 AM, sealed or gone at 9:50 AM)');
caveErr(r => { ridge(r).sealed = '06:00'; return r; }, 'cave Ridge caves: sealed at 6:00 AM, outside its own time',
  'cave Ridge caves: fire from 7:20 AM to 8:40 AM runs outside the cave\'s time (shown from 7:00 AM, sealed or gone at 6:00 AM)',
  'cave Ridge caves: fire from 9:00 AM to 9:45 AM runs outside the cave\'s time (shown from 7:00 AM, sealed or gone at 6:00 AM)');
caveErr(r => { ridge(r).units = ['rg', 'nobody', 'a']; return r; }, 'cave Ridge caves: no unit nobody', 'cave Ridge caves: a is on side blue, not red');
caveErr(r => { r.units.find(x => x.id === 'kg').keys[1].x = 200; return r; }, 'cave Knoll tunnels: kg comes out at 10:15 AM 420 m from the nearest mouth, more than 250 m');
console.log('sim.js: ok');

// sound.js: the overhead ear, what the mix hears, and which takes a gun or an aircraft resolves to.
{
  const near = ear(0, 3000), far = ear(0, 30000), edge = ear(2000, 3000), plane = ear(0, 30000, true);
  assert.ok(near.gain > far.gain && near.cutoff > far.cutoff && near.wet < far.wet, `zoomed out, the field is further below: quieter, darker, wetter (${near.cutoff.toFixed(0)} Hz against ${far.cutoff.toFixed(0)} Hz)`);
  assert.ok(edge.cutoff < near.cutoff, 'a source off to the side is further than one under the listener');
  assert.ok(plane.gain > far.gain && plane.cutoff > far.cutoff, 'aircraft fly up near the listener, so they are heard closer than the ground');
  assert.ok(far.wet <= 0.2 && near.wet <= 0.1, `the reverb stays a touch: ${near.wet.toFixed(2)} near, ${far.wet.toFixed(2)} far`);
  const come = doppler(-700, 300), over = doppler(0, 300), gone = doppler(700, 300);
  assert.ok(come.rate > 1.2 && over.rate === 1 && gone.rate < 0.85, `an aircraft's pitch falls as it goes by (${come.rate.toFixed(2)}, 1, ${gone.rate.toFixed(2)})`);
  assert.ok(over.near === 1 && come.near < 0.5 && gone.near < 0.5, 'and it is loudest as it crosses');
  const sb = normalizeBattle({ start: '07:00', end: '08:00', menPerDot: 10, sides: { a: {}, b: {} }, sound: { kit: { a: 'us', b: 'de' } }, units: [
    { id: 'line', side: 'a', type: 'infantry', strength: 500, keys: [{ t: '07:00', x: -100, y: 0, state: 'firing' }] },
    { id: 'guns', side: 'b', type: 'artillery', strength: 20, keys: [{ t: '07:00', x: 100, y: 0, state: 'firing' }] },
    { id: 'howitzers', side: 'a', type: 'artillery', name: 'A battalion, 155 mm howitzers', strength: 12, keys: [{ t: '07:00', x: -300, y: 0, state: 'firing' }] },
    { id: 'glider105', side: 'a', type: 'artillery', name: '320th Glider FA: 105-mm howitzers', strength: 12, keys: [{ t: '07:00', x: -200, y: 0, state: 'line' }] },
    { id: 'ship', side: 'a', type: 'artillery', name: 'USS Doyle, destroyer', strength: 4, keys: [{ t: '07:00', x: 0, y: -200, state: 'firing' }] },
    { id: 'dd', side: 'a', type: 'ship', name: 'USS Ringgold', strength: 1, guns: 5, keys: [{ t: '07:00', x: -200, y: -200, state: 'firing' }] },
    { id: 'tanks', side: 'a', type: 'armor', strength: 15, keys: [{ t: '07:00', x: 0, y: 100, state: 'firing' }] },
  ], features: [
    { type: 'airstrike', name: 'Stukas', aircraft: 'Ju 87', at: [400, 0], spread: 500, h: 90, from: '07:10', until: '07:20' },
    { type: 'works', name: 'Lochnagar mine', pts: [[100, 0], [120, 0], [110, 20], [100, 0]], from: '07:28' },
    { type: 'works', name: 'Far mine', pts: [[900, 0], [920, 0], [910, 20], [900, 0]], from: '07:28' },
    { type: 'cave', name: 'Ridge cave', side: 'b', mouths: [[200, 0, 180]], fire: [{ from: '07:12', until: '07:18' }] },
    { type: 'gunfire', name: 'Bombardment', at: [0, 0], spread: 200, from: '07:05', until: '07:09' },
  ] });
  const view = { sx: x => x * 0.5 + 500, sy: y => 300 - y * 0.5, W: 1000, H: 600 };
  const hear = (t, era = 'ww2', extra = {}) => { for (const u of sb.units) u.pose = unitAt(u, T(t)); return listen(sb, era, T(t), sb.units, { ...view, ...extra }); };
  const a = hear('07:05'), ids = a.guns.map(g => g.unit.id).sort();
  assert.deepEqual(ids, ['guns', 'howitzers', 'tanks'], `guns and, in the World Wars, tanks are heard in guns (${ids})`);
  assert.deepEqual(a.naval.map(n => n.unit.id).sort(), ['dd', 'ship'], 'both ship-typed units and naval-named artillery are heard in naval');
  assert.deepEqual(a.arms.map(x => x.unit.id), ['line'], 'firing infantry is heard in arms, not guns or naval');
  assert.ok(a.guns.find(g => g.unit.id === 'howitzers').pan < 0 && a.guns.find(g => g.unit.id === 'guns').pan > 0, 'each gun pans to its side of the screen');
  assert.equal(a.air.length, 0, 'no aircraft before the strike');
  assert.deepEqual(hear('07:05', 'percussion').guns.map(g => g.unit.id).sort(), ['guns', 'howitzers'], 'before the World Wars a tank is not heard firing');
  const s = hear('07:15');
  assert.ok(s.air.length === 1 && s.air[0].aircraft === 'Ju 87' && s.air[0].pan > 0, 'the strike is heard as its aircraft, where it is');
  assert.ok(s.bombs.length === 1 && s.bombs[0].r > s.air[0].r, 'bombs under an air strike are heard from the ground, further than the aircraft above');
  const wide = listen(sb, 'ww2', T('07:15'), sb.units, { sx: x => x * 0.05 + 500, sy: y => 300 - y * 0.05, W: 1000, H: 600 });
  assert.ok(wide.bombs[0].cutoff < wide.air[0].cutoff, 'zoomed out, the bombs on the ground are darker than the aircraft above');
  assert.equal(s.arms.length, 2, 'a firing cave joins small arms while its fire span runs');
  assert.equal(hear('07:28', 'ww2', { prevT: null }).mines.length, 0, 'mines do not fire without a previous frame time');
  assert.equal(hear('07:28', 'ww2', { prevT: T('07:10') }).mines.length, 0, 'mines do not fire across a seek jump');
  const m = hear('07:28', 'ww2', { prevT: T('07:27:55') }).mines;
  assert.deepEqual(m.map(x => x.f.name), ['Lochnagar mine', 'Far mine'], 'mines fire when playback crosses their time, nearest first');
  assert.equal(hear('07:28:05', 'ww2', { prevT: T('07:28') }).mines.length, 0, 'and not again on the next frame');
  const lib = {
    common: [{ cue: 'blast', file: 'blast-1.m4a', licence: 'CC-BY-3.0', source: 'https://x/b', title: 'B', author: 'A' },
      { cue: 'hooves', file: 'gallop.m4a', licence: 'CC0-1.0' }, { cue: 'hooves', file: 'walk.m4a', parked: 'at the walk', licence: 'CC0-1.0' }],
    ww2: [
      { cue: 'gun', kit: 'us', units: ['artillery'], match: '155 mm', file: '155.m4a', licence: 'CC-BY-4.0', source: 'https://x/155', title: '155', author: 'A' },
      { cue: 'gun', kit: 'us', units: ['artillery'], match: '105 mm', file: '105.m4a', licence: 'CC0-1.0' },
      { cue: 'gun', kit: 'us', units: ['armor'], file: '75.m4a', licence: 'CC0-1.0' },
      { cue: 'gun', kit: 'us', file: 'close.m4a', parked: 'recorded close', licence: 'CC0-1.0' },
      { cue: 'heavy', kit: 'us', units: ['ship'], file: 'naval.m4a', licence: 'CC0-1.0' },
      { cue: 'heavy', file: 'burst.m4a', licence: 'CC-BY-4.0', source: 'https://x/s', title: 'S', author: 'A' },
      { cue: 'volley', kit: 'us', file: 'v-us.m4a', licence: 'CC0-1.0' },
      { cue: 'volley', kit: 'us', file: 'v-close.m4a', parked: 'one rifle, recorded close', licence: 'CC0-1.0' },
      { cue: 'volley', kit: 'de', file: 'v-de.m4a', licence: 'CC-BY-4.0', source: 'https://x/v', title: 'V', author: 'A' },
      { cue: 'mg', kit: 'us', file: 'mg-us.m4a', licence: 'CC0-1.0' },
      { cue: 'air', aircraft: 'Ju 87', kind: 'drone', file: 'ju87.m4a', licence: 'CC0-1.0' },
      { cue: 'air', aircraft: 'Bf 109', kind: 'pass', file: 'bf109.m4a', licence: 'CC-BY-3.0', source: 'https://x/bf', title: 'Bf', author: 'A' },
      { cue: 'transport', kit: 'us', file: 'c47.m4a', licence: 'CC0-1.0' },
      { cue: 'transport', file: 'tug.m4a', licence: 'CC0-1.0' },
      { cue: 'field', file: 'far-guns.m4a', licence: 'CC0-1.0' },
    ],
  };
  const files = (u, kit) => gunPool(lib, 'ww2', sb.units.find(x => x.id === u), kit).map(m => m.file);
  assert.deepEqual(files('howitzers', 'us'), ['155.m4a'], 'a gun whose name gives its calibre plays that calibre');
  assert.deepEqual(files('glider105', 'us'), ['105.m4a'], 'hyphenated calibres ("105-mm") match space-separated patterns ("105 mm")');
  assert.deepEqual(files('guns', 'us'), ['155.m4a', '105.m4a'], 'a gun with no calibre plays any take for its type, and never a parked one');
  assert.deepEqual(files('tanks', 'us'), ['75.m4a'], 'a tank plays the tank gun');
  assert.deepEqual(files('guns', 'de'), [], "and a German gun never plays an American one");
  assert.deepEqual(navalPool(lib, 'ww2', 'us').map(m => m.file), ['naval.m4a'], 'a US ship plays the US naval gun');
  assert.deepEqual(navalPool(lib, 'ww2', 'de'), [], 'a ship with no naval take of its own is silent');
  assert.deepEqual(salvoPool(lib, 'ww2').map(m => m.file), ['burst.m4a'], 'salvoPool picks kitless shell bursts and leaves ship guns out');
  assert.deepEqual(blastPool(lib).map(m => m.file), ['blast-1.m4a'], 'blastPool reads common blast takes');
  assert.deepEqual(armsPool(lib, 'ww2', 'us').map(m => m.file), ['v-us.m4a', 'mg-us.m4a'], 'armsPool combines unparked volley and mg takes for the kit');
  assert.deepEqual(armsPool(lib, 'ww2', 'jp'), [], 'small arms never fall back to another nation');
  assert.deepEqual(airPool(lib, 'ww2', 'Ju 87').map(m => m.file), ['ju87.m4a'], 'an aircraft plays its own type');
  assert.deepEqual([airPool(lib, 'ww2', 'Typhoon'), airPool(lib, 'ww2', null)], [[], []], 'an aircraft with no recording of its type, or no type, is silent');
  assert.deepEqual(credits(lib, 'ww2', sb).map(m => m.file).sort(), ['155.m4a', 'blast-1.m4a', 'burst.m4a', 'v-de.m4a'], 'credits lists every playable CC BY take across all layers and leaves unplayed takes (Bf 109) out');
  // A battle with scripted sounds (ADR-0038) plays no chance event of guns, ships or small arms, so of their takes it
  // loads and credits only the ones its cues name. The held layers, aircraft and big explosions still follow the map.
  {
    const cued = { ...sb, events: [{ cues: [{ take: 'ww2/v-us.m4a' }, { take: 'ww2/v-de.m4a' }] }] };
    const chance = m => ['gun', 'heavy', 'volley', 'mg'].includes(m.cue), loads = (b, keep) => playable(lib, 'ww2', b).map(x => x.m).filter(keep).map(m => m.file);
    assert.deepEqual(loads(cued, chance), ['v-us.m4a', 'v-de.m4a'], 'a scripted battle loads the gun, ship and small-arms takes its cues name, and no other');
    assert.ok(loads(sb, m => !chance(m)).length > 0, 'the battle under test has held layers, aircraft or explosions');
    assert.deepEqual(loads(cued, m => !chance(m)), loads(sb, m => !chance(m)), 'and every take of the layers that still follow the map');
    assert.deepEqual(credits(lib, 'ww2', cued).map(m => m.file).sort(), ['blast-1.m4a', 'v-de.m4a'], 'Sources credits what a scripted battle can play, not the silent pools');
  }
  {
    const by = { licence: 'CC-BY-4.0', source: 'https://x/r', title: 'R', author: 'A' };
    const cuts = { common: [], ww2: [{ cue: 'field', file: 'r-1.m4a', ...by, equipment: 'far guns' }, { cue: 'field', file: 'r-2.m4a', ...by, equipment: 'far guns' }, { cue: 'field', file: 'r-3.m4a', ...by, equipment: 'far guns, nearer' }] };
    assert.deepEqual(credits(cuts, 'ww2', sb).map(m => m.file), ['r-1.m4a', 'r-3.m4a'], 'Sources lists a line once when two takes read the same, and keeps a take that says something else');
  }
  const quietB = normalizeBattle({ start: '07:00', end: '08:00', sides: { a: {} }, sound: { kit: { a: 'us' } }, units: [{ id: 't', side: 'a', type: 'armor', strength: 5, keys: [{ t: '07:00', x: 0, y: 0 }] }] });
  assert.deepEqual(credits(lib, 'ww2', quietB), [], 'a battle with only CC0 playable takes shows no CC BY credits');
  const made = { ...lib, common: [...lib.common, { cue: 'blast', file: 'blast-own.m4a', licence: 'own', source: '', title: 'Mine', author: 'Dave Vause' },
    { cue: 'blast', file: 'blast-synth.m4a', licence: 'own', source: '', title: 'Rendered', author: 'Field Glass' }] };
  assert.deepEqual(credits(made, 'ww2', sb).map(m => m.file).sort(), ['155.m4a', 'blast-1.m4a', 'blast-own.m4a', 'burst.m4a', 'v-de.m4a'],
    "credits also names a take a person made for Field Glass, and leaves out the sound studio's own renders");
  const want = Object.fromEntries(needs(lib, 'ww2', sb).map(w => [`${w.layer} ${w.key}`, [w.takes, w.live]]));
  assert.deepEqual([want['guns field us'], want['guns field de'], want['guns tank us']], [[1, true], [0, true], [1, true]], 'needs counts the takes each gun resolves to, the fewest for its pool, and a German gun with none is silent');
  assert.deepEqual([want['naval us'], want['naval salvo'], want['air Ju 87'], want['blasts mines']], [[1, true], [1, true], [1, true], [1, true]], 'needs covers ships, salvos, aircraft and mines');
  const drop = normalizeBattle({ start: '07:00', end: '08:00', extent: 4000, sides: { a: {} }, sound: { kit: { a: 'us' } }, units: [
    { id: 'para', side: 'a', type: 'infantry', strength: 100, keys: [{ t: '07:00', state: 'hidden' }, { t: '07:30', x: 0, y: 0 }] },
    { id: 'horse', side: 'a', type: 'cavalry', strength: 100, keys: [{ t: '07:00', x: 0, y: 0, state: 'charge' }] },
  ], features: [{ type: 'drop', kind: 'para', zone: [[0, 0], [10, 0], [10, 10]], h: 0, craft: 3, units: ['para'], from: '07:10', until: '07:20' }] });
  const dw = Object.fromEntries(needs(lib, 'ww2', drop).map(w => [`${w.layer} ${w.key}`, [w.takes, w.live]]));
  assert.deepEqual([dw['hooves charge'], dw['transport transports us'], dw['rumble far guns']], [[1, true], [1, true], [1, true]], 'a cavalry charge, a drop and the far rumble are wants a layer plays (ADR-0027)');
  assert.deepEqual(needs(lib, 'ww2', drop).filter(w => !w.live), [], 'no want is left without a layer');
  assert.deepEqual(hoovesPool(lib).map(m => m.file), ['gallop.m4a'], 'a charge plays the unparked gallops');
  assert.deepEqual([transportPool(lib, 'ww2', 'us').map(m => m.file), transportPool(lib, 'ww2', 'uk').map(m => m.file)], [['c47.m4a'], ['tug.m4a']], 'a drop plays its kit\'s transports, else the era\'s kitless ones');
  const powder = { percussion: [{ cue: 'field', file: 'far-fire.m4a' }, { cue: 'field', synth: 'rumble' }, { cue: 'field', file: 'gone.m4a', parked: 'no' }] };
  assert.deepEqual([rumblePool(lib, 'ww2').map(m => m.file), rumblePool(powder, 'percussion').map(m => m.file)], [['far-guns.m4a'], ['far-fire.m4a']], 'the far rumble plays recorded distant fire in every era, never a synth or a parked take (ADR-0044)');
  const line = normalizeBattle({ start: '07:00', end: '08:00', sides: { a: {} }, units: [{ id: 'reg', side: 'a', type: 'infantry', strength: 300, keys: [{ t: '07:00', x: 0, y: 0, state: 'firing' }] }] });
  const pw = Object.fromEntries(needs(powder, 'percussion', line).map(w => [`${w.layer} ${w.key}`, w.takes]));
  assert.equal(pw['rumble far fire'], 1, 'a black-powder battle wants the far fire, and the audit counts its takes (ADR-0044)');
  assert.ok(playable(powder, 'percussion', line).some(x => x.m.file === 'far-fire.m4a'), 'a black-powder battle loads its far fire');
  assert.ok(playable(lib, 'ww2', drop).some(x => x.m.file === 'c47.m4a') && playable(lib, 'ww2', drop).some(x => x.m.file === 'gallop.m4a'), 'the transports and gallops a battle can play are loaded with it');
  const hearD = t => { for (const u of drop.units) u.pose = unitAt(u, t); return listen(drop, 'ww2', t, drop.units, view); };
  const df = drop.features[0], inAir = hearD(T('07:15')), after = hearD(df.air[1] + 1);
  assert.ok(inAir.transports.length === 1 && inAir.transports[0].kit === 'us' && inAir.transports[0].kind === 'para', 'the transports are heard while the drop is in the air, as their side\'s kit');
  assert.ok(df.air[0] < T('07:10') && df.air[1] > T('07:20') && after.transports.length === 0 && hearD(df.air[1] - 1).transports.length === 1, 'from the run-in, before the first man is down, until the last transport has flown out');
  assert.ok(inAir.hooves.length === 1 && inAir.hooves[0].side === 'a', 'a charging cavalry unit is heard at the gallop');
  const still = normalizeBattle({ start: '07:00', end: '08:00', sides: { a: {} }, units: [{ id: 'horse', side: 'a', type: 'cavalry', strength: 100, keys: [{ t: '07:00', x: 0, y: 0, state: 'line' }] }] });
  for (const u of still.units) u.pose = unitAt(u, T('07:10'));
  assert.equal(listen(still, 'ww2', T('07:10'), still.units, view).hooves.length, 0, 'cavalry standing in line is not heard');
  assert.ok(a.fight > 0 && inAir.fight === 0, `the far rumble follows the fighting on screen (${a.fight.toFixed(2)}), and nothing firing is no rumble`);
  for (const u of sb.units) u.pose = unitAt(u, T('07:05'));
  const away = listen(sb, 'ww2', T('07:05'), sb.units, { ...view, sx: x => x * 0.5 + 5000 });
  assert.equal(away.fight, 0, 'fighting off screen is no rumble: a quiet stretch in view is quiet');
  const rows = audit(lib, [{ id: 'sb', war: 'World War II', b: sb }, { id: 'drop', war: 'World War II', b: drop }]).get('World War II');
  const row = k => rows.find(r => `${r.layer} ${r.key}` === k);
  assert.deepEqual([row('arms us').battles, row('guns field de').battles], [['sb', 'drop'], ['sb']], 'audit lists every battle that wants a pool');
  assert.ok(rows[0].takes === 0 && rows.every((r, i) => !i || r.takes >= rows[i - 1].takes), 'audit puts silent pools first, then the thinnest');
}
// The sparse mix (ADR-0029): a budget of sounds at once, a gap between a layer's events, a rate that does not grow
// with the units firing, and a shuffle-bag so no take comes round again before most of its pool has played.
{
  let seed = 7;
  const rng = () => ((seed = (seed * 1103515245 + 12345) % 2147483648) / 2147483648);
  const pool = ['a', 'b', 'c', 'd', 'e'], bag = shuffleBag(rng), drawn = Array.from({ length: 50 }, () => bag(pool));
  for (let r = 0; r < 10; r++) assert.equal(new Set(drawn.slice(r * 5, r * 5 + 5)).size, 5, 'every take of a pool plays once before any plays again');
  assert.ok(drawn.every((m, i) => !i || m !== drawn[i - 1]), 'and never twice running, not even across a new round');
  const busy = shuffleBag(rng), first = busy(pool, m => m !== 'c');
  assert.equal(first, 'c', 'a take sounding on another stream is passed over');
  assert.equal(busy(['x'], () => true), null, 'and with every take busy there is no event');
  const units = n => Array.from({ length: n }, (_, i) => ({ id: i, w: 0.8, gain: 0.5 + i / (2 * n) }));
  assert.equal(eventRate(0.3, units(1)), eventRate(0.3, units(50)), 'fifty units firing are no more often heard than one');
  assert.equal(eventRate(0.3, []), 0, 'and nothing firing is no event');
  const crowd = units(50), top = new Set(crowd.slice().sort((a, b) => b.gain - a.gain).slice(0, 3));
  assert.ok(Array.from({ length: 200 }, () => representative(crowd, rng)).every(s => top.has(s)), 'an event is heard from one of the three loudest units');
  assert.equal(representative([], rng), null, 'with no source there is no event');
  const tune = { ...SPARSE }, d = director(() => tune);
  assert.ok(d.may('guns', 0, 0) && !d.may('guns', 0, SPARSE.budget), `no event starts while ${SPARSE.budget} sounds play, held layers included`);
  d.fired('guns', 10);
  assert.ok(!d.may('guns', 10 + SPARSE.gapGuns - 0.1, 0) && d.may('guns', 10 + SPARSE.gapGuns, 0) && d.may('arms', 10, 0), 'a layer waits its own gap; other layers do not wait on it');
  // A busy hour of guns: events only through the director, each 3 s long, under a held bed. The budget is never broken,
  // the gap always kept, and fifty batteries make no more events than one.
  const run = n => {
    const dd = director(() => tune), list = units(n), starts = [];
    let playing = [];
    for (let t = 0; t < 600; t += 1 / 30) {
      playing = playing.filter(e => e > t);
      const sounding = playing.length + 1; // the held bed
      assert.ok(sounding <= SPARSE.budget, `at most ${SPARSE.budget} sounds at once`);
      if (dd.may('guns', t, sounding) && rng() < eventRate(tune.rateGuns, list) / 30) { starts.push(t); playing.push(t + 3); dd.fired('guns', t); }
    }
    return starts;
  };
  const one = run(1), fifty = run(50);
  assert.ok(fifty.every((t, i) => !i || t - fifty[i - 1] >= SPARSE.gapGuns - 1e-9), 'events of a layer keep their gap');
  assert.ok(fifty.length <= 600 / SPARSE.gapGuns && fifty.length < one.length * 1.3 + 5, `fifty batteries make about as many events as one (${fifty.length} against ${one.length} in ten minutes)`);
  assert.ok(Object.keys(SPARSE).every(k => Number.isFinite(SPARSE[k])), 'every tunable is a number the mixer can set');
}
// The engine under a fake Web Audio whose AudioParam throws as Chrome's does: an automation that starts inside a
// setValueCurveAtTime throws, and cancelAndHoldAtTime(t) leaves a curve that starts at exactly t in place. The audio
// clock can stand still for a frame or two under load. A strike that ends then, on the tick its drone sweep starts,
// once threw out of frame() and stopped the page's render loop (2026-12-10, sound.cjs).
{
  const param = () => {
    let curves = [];
    const inside = (t, call) => { const c = curves.find(c => t >= c.t && t < c.t + c.d); if (c) throw new Error(`${call}(${t}) overlaps setValueCurveAtTime(${c.t}, ${c.d})`); };
    return {
      value: 0,
      setTargetAtTime(v, t) { inside(t, 'setTargetAtTime'); },
      setValueAtTime(v, t) { inside(t, 'setValueAtTime'); },
      setValueCurveAtTime(v, t, d) { curves.push({ t, d }); },
      cancelAndHoldAtTime(t) { curves = curves.filter(c => c.t <= t).map(c => (c.t < t ? { t: c.t, d: Math.min(c.d, t - c.t) } : c)); },
    };
  };
  const node = extra => ({ connect() {}, addEventListener() {}, start() {}, stop() {}, ...extra });
  class FakeContext {
    constructor() { this.currentTime = 30; this.sampleRate = 8000; this.state = 'running'; this.destination = node(); }
    resume() {} close() {}
    createGain() { return node({ gain: param() }); }
    createConvolver() { return node(); }
    createBiquadFilter() { return node({ frequency: param(), Q: param() }); }
    createStereoPanner() { return node({ pan: param() }); }
    createBufferSource() { return node({ playbackRate: param() }); }
    createBuffer(ch, n) { return { getChannelData: () => new Float32Array(n) }; }
    async decodeAudioData() { return { duration: 20 }; }
  }
  const was = { AudioContext: globalThis.AudioContext, fetch: globalThis.fetch };
  globalThis.AudioContext = FakeContext;
  globalThis.fetch = async () => ({ ok: true, arrayBuffer: async () => new ArrayBuffer(0) });
  try {
    const lib = { common: [], ww2: [{ cue: 'air', file: 'stuka.m4a', aircraft: 'Ju 87', kind: 'drone' }] };
    const b = { units: [], features: [{ type: 'airstrike', name: 'Stukas', aircraft: 'Ju 87', at: [0, 0], from: 100, until: 200 }] };
    const view = { sx: x => x, sy: y => y, W: 1000, H: 800, clock: 0 };
    for (const [mode, t] of [['play', 250], ['still', 150]]) { // the strike runs out, or Pause
      const s = soundFor(b, 'ww2', lib);
      await s.start();
      s.frame('play', 150, [], view, 1 / 60); // the first sweep starts on this tick
      assert.equal(s.debug().strikes, 1, 'the strike is heard');
      assert.doesNotThrow(() => s.frame(mode, t, [], view, 1 / 60), `${mode === 'play' ? 'a strike that ends' : 'a pause'} on the tick its sweep starts does not throw`);
      assert.equal(s.debug().strikes, 0, 'and the strike is over');
    }
  } finally { Object.assign(globalThis, was); }
}
console.log('sound.js: ok');

// narration-check.mjs: one-way grounding against the battle's record, plus ear-leak lint (docs/specs/narration.md, Period scripts).
{
  const said = (text, narration, extra = {}) => checkNarration('battles/no-such-battle', { events: [{ title: 'T', text, narration }], ...extra }, 'War of 1812');
  assert.deepEqual(said('Brock dies on 13 October.', 'Brock died upon the thirteenth of October.'), [], 'a day of the month may be said as an ordinal');
  assert.deepEqual(said('Shelled since December 29.', 'Shelled since the twenty-ninth of December.'), [], 'a day after its month may be said as an ordinal');
  assert.deepEqual(said('On 9 August a treaty.', 'Upon the ninth of August a treaty.'), [], '"ninth" says 9');
  assert.equal(said('Brock dies on 13 October.', 'Brock died upon the twelfth of October.').length, 1, 'a wrong day still fails');
  assert.equal(said('About 9 men fell.', 'About forty men fell.').length, 1, 'an invented number still fails');
  assert.equal(said('Hooker crossed the creek.', 'Hooker met Napoleon at the creek.').length, 1, 'an invented name still fails');
  assert.deepEqual(said('Phelps, Patrick, Hofmann and Gibbon advanced with 8,600 men.', 'Gibbon led the advance.'), [], 'narration may omit rosters and figures that text keeps');
  assert.deepEqual(said('Hooker crossed the creek.', 'McClellan sent Hooker across the creek; twelve thousand men fell.', {
    sides: { union: { name: 'Union (McClellan)' } }, outcome: { losses: [['union', '12,410 killed and wounded']] },
  }), [], 'narration may draw names and rounded thousands from the battle\'s sides and outcome card');
  assert.deepEqual(said('The grenadiers and part of No. 1 company.', 'The grenadiers and part of Number One company.'), [], '"Number" says No.');
  assert.deepEqual(said('Shot, by Pte. David King.', 'Shot, by Private David King.'), [], '"Private" says Pte.');
  assert.deepEqual(said('Dr Bull is found dead.', 'Doctor Bull was found dead.'), [], '"Doctor" says Dr');
  assert.deepEqual(said("Percy sends 'the Grenadiers and Lgt Infy' back.", "Percy sent the Grenadiers and Light Infantry back."), [], '"Light Infantry" says Lgt Infy');
  assert.deepEqual(said('The 39th US Infantry forms.', 'The Thirty-ninth United States Infantry formed.'), [], '"United States" says US');
  assert.deepEqual(said('The 23d Marines land.', 'The Twenty-third Marines land.'), [], 'American military ordinals like 23d match twenty-third');
  assert.deepEqual(said('Sibret was captured about 2000.', 'Sibret was captured about twenty hundred.'), [], 'a 24-hour time may be said in pairs');
  assert.deepEqual(said('The attack goes in at 1530.', 'The attack goes in at fifteen-thirty.'), [], 'a hyphen or a space between the pairs');
  assert.deepEqual(said('Relieved at 0930.', 'Relieved at nine-thirty.'), [], 'a leading zero is not said');
  assert.deepEqual(said('Hill 1191 holds.', 'Hill eleven ninety-one holds.'), [], 'a hill number may be said in pairs');
  assert.deepEqual(said('The 1057th Grenadiers attack.', 'The Ten Fifty-seventh Grenadiers attack.'), [], 'a four-figure regiment may be said in pairs');
  assert.ok(said('Hill 1191 holds.', 'Hill eleven ninety-two holds.').length > 0, 'a wrong pair still fails');
  assert.deepEqual(said('Hill 974 and the 501st.', 'Hill nine seventy-four and the Five-oh-first.'), [], 'three figures may be said in pairs');
  assert.deepEqual(said('A/505 holds.', 'A Company of the Five-oh-fifth holds.'), [], 'a number beside a slash may be said as an ordinal in pairs');
  assert.deepEqual(said('Relieved on 21 and 22 June.', 'Relieved upon the twenty-first and twenty-second of June.'), [], 'two days before one month');
  assert.deepEqual(said('The attack went in at 5.30.', 'The attack went in at half past five.'), [], 'a time written with a dot is a clock time');
  assert.equal(said('The attack went in at 5.30.', 'The attack went in at half past seven.').length, 1, 'a wrong dotted time still fails');
  assert.deepEqual(said('A/505 holds the bridge.', 'A Company of the Five Hundred and Fifth holds the bridge.'), [], 'a number beside a slash may be said as its ordinal');
  assert.deepEqual(said('Ste-Mère-Église, R Coy and Bn HQ; Flt. Lt. Lord; Cpl. James Day.', 'Sainte-Mère-Église, R Company and Battalion HQ; Flight Lieutenant Lord; Corporal James Day.'), [], 'Sainte, Company, Battalion, Flight and Corporal');

  const lint = (narration, war = 'Civil War') => lintNarration({ events: [{ title: 'T', text: '', narration }] }, war);
  assert.deepEqual(lint("Lee held the ridge until dark. A courier cried, 'We are holding on; no enemy is past the bridge.'"), [], 'clean narration and quoted speech pass lint');
  assert.ok(lint('Wikipedia puts them off this map, as the replay draws it.').length >= 1, 'map and source leaks fail lint');
  assert.ok(lint('The question was whether Lee could hold the line.').length === 1, 'formulaic stakes fail lint');
  assert.ok(lint('It remained to be seen whether the militia would stand.', 'War of 1812').length === 1, '"it remained to be seen" fails lint');
  assert.ok(lint('They marched seven kilometres.', 'War of 1812').length === 1, 'metric units fail lint in pre-metric wars');
  assert.deepEqual(lint('They marched seven kilometres.', 'World War I'), [], 'metric units are allowed in the World Wars');
  assert.ok(lint('We watched the enemy fall back.').length === 2, 'first-person pronouns and "the enemy" outside quotes fail lint');
  assert.ok(lint('The DAK attacks between E-1 and E-3.', 'World War II').length === 1, 'raw TTS abbreviations fail lint');
  const ev = { title: 'T', text: 'Hooker came on. The line broke.' };
  assert.deepEqual(marksProblems(ev, { seconds: 5, marks: [0, 2.4] }), [], 'a mark for each sentence, rising inside the line');
  assert.equal(marksProblems(ev, { seconds: 5 }).length, 1, 'a line with no marks fails');
  assert.equal(marksProblems(ev, { seconds: 5, marks: [0] }).length, 1, 'too few marks fail');
  assert.equal(marksProblems(ev, { seconds: 5, marks: [2, 1] }).length, 1, 'marks that fall fail');
  assert.equal(marksProblems(ev, { seconds: 5, marks: [0, 5.2] }).length, 1, 'a mark past the line\'s end fails');
  // narration-marks.mjs pairs the sentence breaks with the pauses, in order, with the clause marks taking their own pauses.
  const script = 'About eight, the brigade went in and broke; Paxton fell. Rodes passed the second line. Ruger was relieved.';
  const gap = (from, to) => ({ from, to });
  assert.deepEqual(pair(script, 10, [gap(0, 0.1), gap(1.0, 1.3), gap(3.3, 3.8), gap(4.6, 5.2), gap(7.0, 7.6), gap(9.7, 10)]),
    { marks: [0.1, 5.2, 7.6], fallbacks: 0 }, 'a sentence starts after the pause at its full stop, not the one at a semicolon before it');
  const none = pair(script, 10, []);
  assert.ok(none.fallbacks === 2 && none.marks[0] === 0 && none.marks[1] < none.marks[2] && none.marks[2] < 10, 'with no pauses the breaks fall back to the characters');
}
console.log('narration-check.mjs: ok');

// The sound library (docs/specs/battle-sound.md): every take is there, allowed, short and small; a parked take says why;
// an aircraft take names its type and how it plays. Gaps are listed, not failed: the mix is built up as recordings are found.
// No battle may play two takes that are one recording, byte for byte: it would fetch and credit the recording twice, and
// a cue could name the copy as if it were another take. Copies no battle plays together are counted, not failed.
let bad = 0;
{
  const LICENCE = /^(own|CC0-1\.0|PD|CC-BY-\d\.\d|CC-BY-SA-\d\.\d)$/, eras = ['common', ...new Set(Object.values(ERAS))], gaps = [], lib = {};
  const sum = new Map(), name = new Map(), heard = new Set(); // per take: its file's hash, its "<dir>/<file>", and whether any battle plays it
  for (const era of eras) {
    const path = `sounds/${era}/manifest.json`, problems = [];
    if (!existsSync(path)) { console.log(`sounds/${era}: no manifest`); continue; }
    const m = (lib[era] = JSON.parse(readFileSync(path, 'utf8')));
    for (const e of m) {
      if (e.synth) continue; // the audition page's generators: no layer of the mix plays one
      if (!existsSync(`sounds/${era}/${e.file}`)) { problems.push(`${e.file}: missing`); continue; }
      if (!LICENCE.test(e.licence ?? '')) problems.push(`${e.file}: licence ${e.licence} not allowed`);
      const long = LONG.has(e.cue), kb = statSync(`sounds/${era}/${e.file}`).size / 1024;
      sum.set(e, createHash('sha256').update(readFileSync(`sounds/${era}/${e.file}`)).digest('hex')); name.set(e, `${era}/${e.file}`);
      if (e.seconds > (long ? 30 : 10) + 0.05) problems.push(`${e.file}: ${e.seconds} s, over ${long ? 30 : 10} s`);
      if (kb > (long ? 500 : 200)) problems.push(`${e.file}: ${kb.toFixed(0)} KB, over ${long ? 500 : 200} KB`);
      if ('fade' in e && !(Array.isArray(e.fade) && e.fade.length === 2 && e.fade.every(x => x > 0 && x <= e.seconds / 2 + 0.01))) problems.push(`${e.file}: fade is [in, out] in seconds, each at most half the take`);
      if ('loop' in e && !(e.loop > 0 && e.loop <= e.seconds / 2 + 0.01)) problems.push(`${e.file}: loop is the seconds a repeat overlaps the last, at most half the take`);
      if ('parked' in e && !(typeof e.parked === 'string' && e.parked)) problems.push(`${e.file}: a parked take says why`);
      if (e.cue === 'air' && !e.parked && !(e.aircraft && ['pass', 'drone'].includes(e.kind))) problems.push(`${e.file}: an aircraft take names its aircraft and its kind (pass or drone)`);
      if (e.kind === 'pass' && !(e.peak >= 0 && e.peak <= e.seconds)) problems.push(`${e.file}: a pass gives the second it is loudest (peak)`);
    }
    console.log(`sounds/${era}: ${m.length} takes, ${m.filter(e => e.parked).length} parked${problems.length ? '' : ', ok'}`);
    for (const p of problems) console.log('  ! ' + p);
    bad += problems.length;
  }
  for (const entry of JSON.parse(readFileSync('battles/index.json', 'utf8'))) {
    const era = ERAS[entry.war], b = JSON.parse(readFileSync(`battles/${entry.id}/battle.json`, 'utf8'));
    if (era === 'great-war' || era === 'ww2') {
      const kit = b.sound?.kit ?? {}, missing = Object.keys(b.sides ?? {}).filter(s => !kit[s]);
      if (missing.length) { console.log(`  ! ${entry.id}: missing sound.kit for side(s): ${missing.join(', ')}`); bad++; }
    }
    for (const m of credits(lib, era, b)) { // a take made for Field Glass has no page to link to
      if (!(m.title && m.author && (m.licence === 'own' || (m.source && /^CC-BY/.test(m.licence ?? ''))))) {
        console.log(`  ! ${entry.id}: sound credit ${m.file} missing source, title, author or licence`); bad++;
      }
    }
    const first = new Map();
    for (const { m } of playable(lib, era, b)) {
      heard.add(m);
      const twin = first.get(sum.get(m));
      if (twin) { console.log(`  ! ${entry.id}: ${name.get(twin)} and ${name.get(m)} are one recording; cue one of them and park the other`); bad++; } else first.set(sum.get(m), m);
    }
    for (const f of b.features ?? []) if (f.type === 'airstrike' && !airPool(lib, era, f.aircraft).length) gaps.push(`${entry.id} "${f.name}"${f.aircraft ? ` (${f.aircraft})` : ''}`);
  }
  if (gaps.length) console.log(`air strikes with no recording of their aircraft, silent until one is found: ${gaps.join(', ')}`);
  const bySum = new Map(); for (const [m, h] of sum) bySum.set(h, [...(bySum.get(h) ?? []), m]);
  const copies = [...bySum.values()].filter(g => g.length > 1), both = copies.filter(g => g.filter(m => heard.has(m)).length > 1);
  console.log(`sounds: ${copies.length} recordings are filed more than once (${copies.flat().length} files); ${both.length} play from more than one copy, in different battles${both.length ? `: ${both.map(g => g.filter(m => heard.has(m)).map(m => name.get(m)).join(' = ')).join(', ')}` : ''}`);
}
// Music (ADR-0042): recorded pieces only, public domain or CC0 in the performance as well as the tune, each with its
// source and licence; a march for every war's start screen; a pool for each battle mood; and when each plays.
{
  const path = 'music/manifest.json', m = JSON.parse(readFileSync(path, 'utf8')), problems = [], seen = new Set();
  const LICENCE = /^(CC0-1\.0|PD|CC-BY-\d\.\d|CC-BY-SA-\d\.\d)$/;
  for (const e of m) {
    const at = `music/${e.file}`;
    if (!existsSync(at)) { problems.push(`${e.file}: missing`); continue; }
    if (!LICENCE.test(e.licence ?? '')) problems.push(`${e.file}: licence ${e.licence} not allowed`);
    for (const k of ['title', 'tune', 'performer', 'recorded', 'source', 'download', 'why']) if (!e[k]) problems.push(`${e.file}: no ${k}`);
    if (e.mood === 'start') {
      if (!WARS.some(w => w.war === e.war)) problems.push(`${e.file}: war "${e.war}" is not in WARS (splash.js)`);
      if (seen.has(e.war)) problems.push(`${e.file}: a second start-screen march for ${e.war}`);
      seen.add(e.war);
    } else if (!MOODS.includes(e.mood)) problems.push(`${e.file}: mood is start, ${MOODS.join(', ')}`);
    else if (e.war) problems.push(`${e.file}: a battle piece serves every war, so has no war`);
    if (seen.has(e.file)) problems.push(`${e.file}: listed twice`);
    seen.add(e.file);
    if (!(e.seconds > 0 && e.seconds <= 480)) problems.push(`${e.file}: ${e.seconds} s, over 480 s`);
    if (statSync(at).size > 6 * 1024 * 1024) problems.push(`${e.file}: over 6 MB`);
    if (!(Array.isArray(e.trim) && e.trim.length === 2 && e.trim[0] >= 0 && e.trim[1] > e.trim[0])) problems.push(`${e.file}: trim is [from, to] in seconds of the source`);
    if (!(Array.isArray(e.fade) && e.fade.length === 2 && e.fade.every(x => x > 0 && x <= e.seconds / 2))) problems.push(`${e.file}: fade is [in, out] in seconds, each at most half the piece`);
    if (!(e.truePeak <= -1)) problems.push(`${e.file}: true peak ${e.truePeak} dBTP, over -1 (tools/make_music.py)`);
  }
  for (const w of WARS) if (!seen.has(w.war)) problems.push(`${w.war}: no start-screen march`);
  for (const mo of MOODS) if (!m.some(e => e.mood === mo)) problems.push(`no ${mo} piece for the battles`);
  console.log(`music: ${m.filter(e => e.mood === 'start').length} start-screen marches, ${m.filter(e => e.mood !== 'start').length} battle pieces${problems.length ? '' : ', ok'}`);
  for (const p of problems) console.log('  ! ' + p);
  bad += problems.length;

  // When each plays. The approach comes in with the opening shot and the battle piece takes over while anything fights;
  // the aftermath begins once the fighting is over and the story is in its last chapter; paused, nothing plays, except
  // over the battle's end.
  const mb = normalizeBattle({ start: '07:00', end: '09:00', units: [{ id: 'a', side: 'a', type: 'infantry', strength: 100, keys: [
    { t: '07:00', x: 0, y: 0 }, { t: '07:30', state: 'firing' }, { t: '08:00', state: 'line' }] }],
    events: [{ t: '07:00', title: 'One', text: '.' }, { t: '08:30', title: 'After', text: '.' }] });
  assert.equal(lastFight(mb), parseTime('08:00'), 'the fighting ends with the last key that fires');
  assert.equal(aftermathAt(mb), parseTime('08:30'), 'the aftermath waits for the last chapter');
  assert.equal(aftermathAt({ ...mb, events: [mb.events[0]] }), parseTime('08:00'), 'or for the fighting to end, when that is later');
  const at = (t, o) => musicMood(mb, parseTime(t), o);
  assert.equal(at('07:00', { cover: true, opening: true }), null, 'the cover is silent');
  assert.equal(at('07:00', { opening: true }), 'approach', 'the opening shot has the approach');
  assert.equal(at('07:10', { playing: true }), 'approach', 'so does a quiet stretch');
  assert.equal(at('07:40', { playing: true, fighting: true }), 'battle', 'fighting has the battle piece');
  assert.equal(at('07:40', { playing: false, fighting: true }), null, 'paused, it stops');
  assert.equal(at('08:40', { playing: true }), 'aftermath', 'the last chapter after the fighting has the aftermath');
  assert.equal(at('09:00', { playing: false }), 'aftermath', 'which plays on over the battle\'s last frame');
  for (const u of mb.units) u.pose = unitAt(u, parseTime('07:40'));
  assert.ok(fightingNow(mb, parseTime('07:40')), 'a unit firing is fighting');
  for (const u of mb.units) u.pose = unitAt(u, parseTime('08:10'));
  assert.ok(!fightingNow(mb, parseTime('08:10')), 'a unit in line is not');
  const calm = calmer(CALM);
  assert.equal(calm('battle', 0.1), 'battle');
  assert.equal(calm('approach', CALM - 1), 'battle', 'a lull shorter than CALM keeps the battle piece');
  assert.equal(calm('approach', 0.1), 'battle');
  assert.equal(calm('approach', 2), 'approach', 'a longer one gives way to the approach');
  assert.equal(calm('battle', 0.1), 'battle'); assert.equal(calm('aftermath', 0.1), 'aftermath', 'the aftermath is never held off');
  assert.ok(gainOf('battle', 0.4, false) < gainOf('approach', 0.4, false) && gainOf('approach', 0.4, true) === 0.4 * LEVEL.approach * DUCK && gainOf(null, 1, false) === 0, 'under the battle, under the narrator, and silent with no mood');
  let v = 0; for (let i = 0; i < 600; i++) v = ease(v, 0.4, 1 / 60);
  assert.equal(v, 0.4, 'the level eases all the way to its target');
  const ids = JSON.parse(readFileSync('battles/index.json', 'utf8')).map(e => e.id), picks = ids.map(id => piecesFor(m, id));
  assert.ok(picks.every(p => MOODS.every(mo => p[mo]?.mood === mo)), 'every battle has a piece for every mood');
  assert.deepEqual(piecesFor(m, ids[0]), piecesFor(m, ids[0]), 'a battle always has the same pieces');
  for (const mo of MOODS) {
    const pool = m.filter(e => e.mood === mo), used = new Set(picks.map(p => p[mo].file));
    if (pool.length > 1) assert.ok(used.size > 1, `the battles do not all share one ${mo} piece`);
  }
  const sp = startPieces(m, WARS);
  assert.ok(WARS.every(w => sp[w.id]?.mood === 'start' && sp[w.id].war === w.war), 'every war has its start-screen march');

  // The player, with a stand-in for <audio>: the approach plays, the battle piece takes over and the approach waits
  // where it stopped, the aftermath plays once, a rewind lets it play again, and a refused play waits for a click.
  const made = [];
  const fake = () => { const a = { paused: true, volume: 1, currentTime: 0, src: '', on: {}, refuse: false,
    play() { if (a.refuse) return Promise.reject(new Error('no gesture')); a.paused = false; return Promise.resolve(); }, pause() { a.paused = true; },
    addEventListener(k, f) { a.on[k] = f; }, removeAttribute() {}, load() {} }; made.push(a); return a; };
  const pieces = piecesFor(m, 'cowpens'), mu = musicFor(pieces, fake);
  for (let i = 0; i < 120; i++) mu.frame('approach', 0.4, 1 / 60);
  let d = mu.debug();
  assert.ok(!d.approach.paused && d.approach.volume > 0.2 && !d.battle && !d.aftermath, `the approach plays and rises (${d.approach.volume.toFixed(2)}); nothing else has loaded`);
  made[0].currentTime = 42;
  for (let i = 0; i < 300; i++) mu.frame('battle', gainOf('battle', 0.4, false), 1 / 60);
  d = mu.debug();
  assert.ok(d.approach.paused && d.approach.volume === 0 && d.approach.time === 42 && !d.battle.paused && d.battle.volume > 0.015, 'the battle piece takes over, all but silent; the approach fades out and waits where it stopped');
  mu.frame('approach', 0.4, 1 / 60);
  mu.silence();
  assert.ok(made.every(a => a.paused && !a.volume), 'mute stops both sides of a crossfade immediately');
  mu.frame('approach', 0.4, 1 / 60);
  assert.ok(!made[0].paused && made[0].currentTime === 42 && made[1].paused, 'only the selected piece resumes from its previous position');
  for (let i = 0; i < 600; i++) mu.frame('aftermath', 0.4, 1 / 60);
  d = mu.debug();
  assert.ok(d.battle.paused && !d.aftermath.paused && d.aftermath.volume > 0.3, 'the aftermath takes over');
  made[2].on.ended(); made[2].paused = true;
  for (let i = 0; i < 300; i++) mu.frame('aftermath', 0.4, 1 / 60);
  assert.ok(mu.debug().aftermath.paused && mu.debug().aftermath.done, 'the aftermath plays once');
  mu.rewind();
  for (let i = 0; i < 30; i++) mu.frame('aftermath', 0.4, 1 / 60);
  assert.ok(!mu.debug().aftermath.paused, 'after a jump back it may play again');
  made[0].on.ended(); made[0].paused = true;
  for (let i = 0; i < 60; i++) mu.frame('approach', 0.4, 1 / 60);
  assert.ok(made[0].paused, 'a piece that ends waits a moment');
  for (let i = 0; i < 200; i++) mu.frame('approach', 0.4, 1 / 60);
  assert.ok(!made[0].paused && made[0].currentTime === 0, 'then goes round again from its start');
  const shy = musicFor(pieces, () => { const a = fake(); a.refuse = true; return a; });
  shy.frame('approach', 0.4, 1 / 60); await Promise.resolve(); await Promise.resolve();
  const tries = made.at(-1); let calls = 0; const real = tries.play; tries.play = () => { calls++; return real(); };
  for (let i = 0; i < 30; i++) shy.frame('approach', 0.4, 1 / 60);
  assert.equal(calls, 0, 'a refused play is not tried again every frame');
  tries.refuse = false; shy.unblock(); shy.frame('approach', 0.4, 1 / 60);
  assert.ok(calls === 1 && !tries.paused, 'a click lets it play');
  console.log('music.js: ok');
}
// The unit card's place (ADR-0041): a circle round the whole body, and the card off it on a leader line, never on it.
{
  const s = { x: 500, y: 300, w: 60, h: 20, a: Math.PI / 4 }, g = ringOf(s), mid = (s.h - 1) / 2;
  for (const [lx, ly] of [[-30, -2], [30, -2], [-30, 21], [30, 21]]) { // the body's corners, in its own frame
    const X = s.x + lx * Math.cos(s.a) - ly * Math.sin(s.a), Y = s.y + lx * Math.sin(s.a) + ly * Math.cos(s.a);
    assert.ok(Math.hypot(X - g.x, Y - g.y) < g.r, `the ring takes in the body's corner ${lx}, ${ly}`);
  }
  assert.ok(Math.abs(g.x - (s.x - Math.sin(s.a) * mid)) < 1e-9 && Math.abs(g.y - (s.y + Math.cos(s.a) * mid)) < 1e-9, 'the ring sits on the body\'s middle');
  assert.equal(ringOf({ x: 0, y: 0, w: 4, h: 3, a: 0 }).r, 18, 'a small unit still gets a ring big enough to see');
  const room = { l: 0, t: 0, r: 1200, b: 800 }, size = [320, 160], ring = { x: 600, y: 400, r: 30 };
  const coverOf = (c, q) => Math.max(0, Math.min(c.x + 320, q.r) - Math.max(c.x, q.l)) * Math.max(0, Math.min(c.y + 160, q.b) - Math.max(c.y, q.t));
  const box = r => ({ l: r.x - r.r, t: r.y - r.r, r: r.x + r.r, b: r.y + r.r });
  const free = cardSpot(ring, size, room);
  assert.equal(free.side, 0, 'with nothing in the way the card stands east of its unit');
  assert.equal(coverOf(free, box(ring)), 0, 'and covers none of the ring');
  assert.ok(Math.abs(free.lead.len - CARD_LEAD[0]) < 1e-9, 'with the nearest leader');
  const crowd = [{ l: 640, t: 250, r: 1100, b: 560, w: 7 }]; // units east of it
  const off = cardSpot(ring, size, room, crowd);
  assert.notEqual(off.side, 0, 'units to the east send the card to another side');
  assert.equal(coverOf(off, crowd[0]) + coverOf(off, box(ring)), 0, 'where it covers neither them nor its own unit');
  const edge = cardSpot({ x: 1180, y: 400, r: 30 }, size, room);
  assert.ok(edge.x >= room.l && edge.x + 320 <= room.r && edge.y >= room.t && edge.y + 160 <= room.b, 'the card stays inside the room');
  assert.equal(coverOf(edge, box({ x: 1180, y: 400, r: 30 })), 0, 'at the room\'s edge it turns to a side with space, off its unit');
  const tied = { l: 0, t: 0, r: 1200, b: 800 }, west = cardSpot(ring, size, tied, [], 4);
  assert.equal(west.side, 4, 'the side in use keeps the card while no other side is clearly better');
  assert.equal(cardSpot(ring, size, tied, [{ l: 0, t: 300, r: 560, b: 520, w: 7 }], 4).side === 4, false, 'but units arriving there move it');
  const hemmed = [{ l: 0, t: 0, r: 560, b: 800, w: 7 }, { l: 640, t: 0, r: 860, b: 800, w: 7 }]; // units all along its west, and a line just east of it
  const far = cardSpot(ring, size, room, hemmed);
  assert.ok(far.lead.len > CARD_LEAD[0], 'hemmed in by units close by, the card steps farther out on a longer leader');
  const l = leader({ x: 0, y: 0, r: 10 }, 30, -5, 50, 10);
  assert.deepEqual([l.from, l.to, l.len], [[10, 0], [30, 0], 20], 'the leader runs from the ring\'s edge to the card\'s nearest point');
}

// The briefing (ADR-0045) is confined to this sheet. Each recorded point
// fits at the target laptop sizes, including the southern entrance.
{
  const b = normalizeBattle(JSON.parse(readFileSync('battles/sidi-bou-zid/battle.json', 'utf8')));
  const line = JSON.parse(readFileSync('battles/sidi-bou-zid/audio/manifest.json', 'utf8')).chapters[8];
  const account = { ...b.events[8], line };
  assert.equal(pointer(account, 15)?.id, 'strag');
  assert.equal(pointer(account, line.marks.at(-1)), null, 'the capture record gives no battery or position');
  const sheet = themeFor(b);
  assert.equal(sheet.id, 'situation');
  const shelled = chapterBox(b, b.events[3]);
  const distant = unitAt(b.units.find(u => u.id === 'garty'), b.events[3].cues[0].t);
  assert.ok(shelled.x0 < distant.x && distant.x < shelled.x1 && shelled.y0 < distant.y && distant.y < shelled.y1,
    'the chapter keeps the named unit in view beyond the local action');
  assert.equal(themeFor(b, 'ww2').id, 'ww2');
  assert.equal(themeFor({ ...b, id: 'kasserine' }).design, 'situation');
  assert.ok(sheet.briefing && !themeFor({ ...b, id: 'kasserine' }).briefing);
  for (const [date, design, pick] of [['1775','folio','a'], ['1812','admiralty','a'], ['1861','atlas','b'], ['1914','trench','a'], ['1943','situation','a']]) {
    assert.equal(themeFor({date}).design, design);
    assert.equal(themeFor({date}, null, pick).design, design);
    assert.notEqual(themeFor({date}, null, pick === 'a' ? 'b' : 'a').design, design);
  }
  for (const [W, H, l] of [[1280, 700, 410], [1536, 830, 492], [1440, 900, 0]]) {
    const bottom = l ? H - 58 : H;
    const cam = sheet.fit(b, { l, t: 0, r: W, b: bottom }, W, H);
    for (const u of b.units) for (const k of u.keys) if (k.state !== 'hidden') {
      const x = (k.x - cam.x) * cam.zoom + W / 2, y = (cam.y - k.y) * cam.zoom + H / 2;
      assert.ok(x >= l + 12 && x <= W - 12 && y >= 12 && y <= bottom - 12, u.id);
    }
  }
  const air = { file: 'air-39.m4a', cue: 'air' };
  const west = briefingCue(-5000, b.extent, air), east = briefingCue(5000, b.extent, air);
  assert.ok(west.pan < 0 && east.pan === -west.pan);
  assert.equal(east.limit, 8);
  assert.equal(briefingCue(0, b.extent, { cue: 'engine' }).limit, Infinity);
}

const index = JSON.parse(readFileSync('battles/index.json', 'utf8'));
for (const entry of index) {
  const { id } = entry;
  const dir = `battles/${id}`;
  const raw = JSON.parse(readFileSync(`${dir}/battle.json`, 'utf8'));
  const battle = normalizeBattle(structuredClone(raw));
  const terrain = existsSync(`${dir}/terrain.json`) ? JSON.parse(readFileSync(`${dir}/terrain.json`, 'utf8')) : null;
  const band = existsSync(`${dir}/band.json`) ? JSON.parse(readFileSync(`${dir}/band.json`, 'utf8')) : null; // ADR-0037
  const problems = validate(battle, terrain, band);
  if (!terrain) problems.push('no terrain.json (run tools/fetch_terrain.py)');
  if (band && statSync(`${dir}/band.json`).size >= 1e6) problems.push('band.json is 1 MB or more: fetch it with fewer cells');
  if (band) entry.band = true; else delete entry.band; // the page loads band.json only for a battle that has one
  problems.push(...checkNarration(dir, raw, entry.war));
  if (raw.events.some(e => e.cues?.length)) problems.push(...auditBattle(id, entry.war, syncLibrary(ERAS[entry.war])).finds.map(f => `sync: ${f}`)); // each action within narration.json audit.maxSync of its words, each take in the library (ADR-0038)
  const skin = classicThemeFor(raw); // the animated view still draws individual craft and cave mouths
  assert.ok(themeFor(raw).plot && themeFor(raw).design, id + ' has a map sheet');
  if (battle.units.some(u => u.type === 'ship') && !skin.ship) problems.push(`ship units, but the ${skin.id} skin draws no ship (its ship hook in themes/${skin.id}.js)`);
  if (battle.features?.some(f => f.type === 'landing') && !skin.landing) problems.push(`a landing, but the ${skin.id} skin draws no landing craft (its landing hook in themes/${skin.id}.js)`);
  if (battle.features?.some(f => f.type === 'cave') && !skin.cave) problems.push(`a cave, but the ${skin.id} skin draws no cave mouths (its cave hook in themes/${skin.id}.js)`);
  if (!WARS.some(w => w.war === entry.war)) problems.push(`war "${entry.war}" has no entry in WARS (splash.js), so the start screen would not list it`);
  console.log(`${id}: ${battle.units.length} units, ${battle.events.length} events, ${battle.fallen.length} casualty markers${problems.length ? '' : ', ok'}`);
  for (const p of problems) console.log('  ! ' + p);
  bad += problems.length;
  const manifest = existsSync(`${dir}/audio/manifest.json`) ? JSON.parse(readFileSync(`${dir}/audio/manifest.json`, 'utf8')) : null;
  entry.runtime = playTime(battle, manifest?.chapters);
  manifest?.chapters.forEach((line, i) => {
    if (!line) return;
    const clock = chapterClock(battle, i, line), end = battle.events[i + 1]?.t ?? battle.endT;
    const name = id + ' chapter ' + (i + 1);
    assert.ok(clock.duration >= line.seconds, name + ' has room for the whole recording');
    let prev = i ? battle.events[i].t : battle.startT;
    for (let frame = 0; frame < clock.duration * 30; frame++) {
      const [t, rate] = clock.at(frame / 30);
      assert.ok(t >= prev && t <= end && rate >= 0, name + ' clock runs forward inside the chapter');
      if (frame / 30 < line.seconds && battle.events[i].t !== end) assert.ok(t < end, name + ' never leaves during speech');
      prev = t;
    }
    assert.equal(clock.at(clock.duration)[0], end, name + ' lands on the boundary');
  });
}
index.sort((a, c) => a.date.localeCompare(c.date)); // date order, so battles built in parallel insert at different lines
writeFileSync('battles/index.json', JSON.stringify(index, null, 1) + '\n');
console.log('runtimes (s): ' + index.map(e => `${e.id} ${e.runtime}`).join(', '));
// skills-check.mjs: the skills name no skill, plugin or agent from outside the repo, and Claude Code and Codex both load them (#346).
{
  const own = new Set(['battle-start', 'battle-loop']);
  const names = (text, markdown = true) => outside(text, { own, scripts: new Set(['audit:narration']), markdown }).length;
  assert.ok(names('/poteto-mode\nFollow battle-pipeline.'), 'an outside mode command is a dependency');
  assert.equal(names('Write the body with /vstack:issue.'), 2, 'a plugin skill is named twice over: the plugin and its plugin:skill form');
  assert.equal(names('Then run /engineering:code-review on it.'), 1, 'a plugin skill of a plugin the check has never heard of');
  assert.equal(names('Then run /some-skill. Or $some-skill in Codex.'), 2, 'a /name or $name that is not a skill in the repo');
  assert.equal(names('Use `interrogate` on the contested calls.'), 1, 'an outside skill with a plain word for a name, written as a name');
  assert.equal(names('The bakeoff goes to **arena**. In Codex, $interrogate the result.'), 2, 'the same in bold, and after a $');
  assert.equal(names('Review the diff with `engineering:code-review`.'), 1, 'a plugin skill with no slash');
  assert.equal(names('Follow principle-exhaust-the-design-space and the technical-writing skill.'), 1, 'outside names in their hyphenated form');
  assert.equal(names('Prove It Works on the real page.'), 1, 'an outside principle by its title');
  assert.equal(names('Start with /battle-start, or $battle-start in Codex. The workflow is /battle-loop.'), 0, "the repo's own skills and workflows");
  for (const clean of ['Read how the engine works, then interrogate the note.', 'python3 -m http.server 8000  # then /tools/sound-review/: hear every sound',
    '`npm run audit:narration -- --fit saratoga`', 'bash $F/fg.sh up <dir>   # prints http://127.0.0.1:<port>/', 'bash ~/bin/pr-shot.sh <pr#> <png>...',
    "`fg.sh shot <dir> '#cowpens@07:30,play,warp' <name>`", 'Research and/or Build (claude.ai/code), PR <url> / issue #N', '`<dir>/<journey>.log`, `about:blank`',
    'Run the journey again to prove it works on the real page.', 'Make a run folder with `mktemp -d`, or use /tmp.', '`audit:narration` is the npm script.', 'Use `$F` and `$d` in the loop.'])
    assert.equal(names(clean), 0, 'not an outside skill: ' + clean);
  assert.equal(names("const page = await get('/battles/index.json'); if (/\\/sound/.test(url)) wait('/play');", false), 0, 'code is not read for /name commands');
  assert.equal(names('// It needs no pstack.', false), 1, 'code is still read for the outside names');
  const skill = (head, folder = 'a-skill') => format(`---\n${head}\n---\n\n# A skill\n`, folder).length;
  assert.equal(skill('name: a-skill\ndescription: Do a thing. Use when the thing needs doing, for "a thing" or b/c.'), 0, 'a skill both agents load');
  assert.equal(skill('name: other\ndescription: Do a thing.'), 1, "a name that is not the folder's");
  assert.equal(skill('name: a-skill\ndescription: Do a thing. Note: it is slow.'), 1, 'a colon and a space end a plain YAML string');
  assert.equal(skill('name: a-skill\ndescription: Do a thing for <id>.'), 1, 'Codex refuses < and > in a description');
  assert.equal(skill('name: a-skill\ndescription: Do a thing.\nmodel: opus'), 1, 'a key Codex does not take');
  assert.equal(skill('name: a-skill\ndescription: >\n  Do a thing.'), 3, 'a folded description: not plain, not one line, and it keeps the >');
  assert.equal(skill('name: a-skill\ndescription: Do a thing:'), 1, 'a colon at the end is not a plain YAML string');
  assert.equal(skill('name: A_Skill\ndescription: Do a thing.', 'A_Skill'), 1, 'a name that is not lowercase and hyphens');
  assert.equal(format('# A skill\n', 'a-skill').length, 1, 'no frontmatter');
  const { skills, problems } = checkSkills();
  console.log(`skills: ${skills.length} in .claude/skills/${problems.length ? '' : ', ok'}`);
  for (const p of problems) console.log('  ! ' + p);
  bad += problems.length;
}
console.log(`battle-loop dry run: ${await checkBattleLoop()} agent calls, ok`);
process.exit(bad ? 1 : 0);
