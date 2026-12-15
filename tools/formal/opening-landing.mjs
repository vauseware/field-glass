// Formal property: the opening shot lands on the frame the first playing Follow step uses.
// ADR-0009: "The opening lands on the frame play uses, so the camera does not jump when Follow takes over."
//
// Both sides run the code the page runs (sim.js followBox and lookAhead), so there is no mirror to keep in step.
// Opening side, as app.js startOpening does it: with the clock still, Follow steps until the framed box settles.
// Play side: try one step at base pace, the loading frame and the narrated clock, then step Follow.
// The property: that first step keeps the box the opening settled on, at a 60 Hz frame and at the 0.1 s frame cap.
//
// Scope: the framed box at battle start. Not the fit into the panel clear-rect, not reduced-motion beats, not
// seek/skip of the opening.
//
// Run from repo root: node tools/formal/opening-landing.mjs
// Exit 0 only when every battle's boxes match within 1 m. Findings are failures, not soft warnings.

import { existsSync, readFileSync } from 'node:fs';
import { normalizeBattle, followBox, lookAhead, advance, chapterClock, defaultSpeed } from '../../sim.js';

const EPS = 1; // metres; actionBox is in world metres
const index = JSON.parse(readFileSync('battles/index.json', 'utf8'));
const findings = [];

function boxKey(bx) {
  if (!bx) return null;
  return { x0: bx.x0, y0: bx.y0, x1: bx.x1, y1: bx.y1 };
}

function sameBox(a, c) {
  if (!a && !c) return true;
  if (!a || !c) return false;
  return ['x0', 'y0', 'x1', 'y1'].every(k => Math.abs(a[k] - c[k]) < EPS);
}

function describe(bx) {
  if (!bx) return 'null (nothing to frame)';
  const w = (bx.x1 - bx.x0).toFixed(0), h = (bx.y1 - bx.y0).toFixed(0);
  const cx = ((bx.x0 + bx.x1) / 2).toFixed(0), cy = ((bx.y0 + bx.y1) / 2).toFixed(0);
  return `${w}×${h} m centred (${cx}, ${cy})`;
}

for (const entry of index) {
  const b = normalizeBattle(JSON.parse(readFileSync(`battles/${entry.id}/battle.json`, 'utf8')));
  const t = b.startT;
  const speed = b.events[0]?.speed ?? defaultSpeed(b);
  const file = `battles/${entry.id}/audio/manifest.json`;
  const line = existsSync(file) && JSON.parse(readFileSync(file, 'utf8')).chapters[0];
  const lapseOn = true; // opening and first Play leave Time-lapse on

  const state = {};
  for (let i = 0; i < 400; i++) followBox(state, b, t, lookAhead(b, t, speed, lapseOn), 0.1);
  const openingBox = boxKey(state.box);

  for (const dt of [1 / 60, 0.1]) {
    const [next, lapsing] = advance(b, t, dt, speed, lapseOn);
    // Test silent playback, the still frame while audio loads and the first
    // step on the recording's own clock.
    const clocks = [next, t];
    if (line) clocks.push(chapterClock(b, 0, line).at(dt)[0]);
    for (const [i, t1] of clocks.entries()) {
      const play = { box: state.box, slack: state.slack };
      const playBox = boxKey(followBox(play, b, t1, lookAhead(b, t1, speed, lapseOn), dt));
      const tag = `dt=${dt.toFixed(3)}, lapsing=${lapsing}${['', ', waiting for audio', ', narrated'][i]}`;
      if (sameBox(openingBox, playBox)) { console.log(`${entry.id}: ok (${tag})`); continue; }
      findings.push({ id: entry.id, dt, lapsing, held: i === 1, openingBox, playBox });
      console.log(`${entry.id}: FAIL (${tag})`);
      console.log(`  first play sets lapsing=${lapsing} and moves the clock ${(t1 - t).toFixed(1)} s`);
      console.log(`  opening settles on ${describe(openingBox)}`);
      console.log(`  first play frames  ${describe(playBox)}`);
      console.log(`  harm: the title ease lands on the opening box, then Follow moves to the play box`);
    }
  }
}

if (findings.length) {
  console.log(`\n${findings.length} battle(s) break ADR-0009 opening-landing.`);
  console.log('Do not weaken this check. The opening must settle Follow with the calls the first playing step makes.');
  process.exit(1);
}
console.log('\nopening-landing: ok');
