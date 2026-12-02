// What each battle shows that has no sound, and how deep each sound pool is. Run: node tools/sound-audit.mjs [ids] [--target n]
// A pool with no takes is silent on screen. A pool under the target repeats. "no layer" is an action the map shows
// that the mix does not play yet. See docs/specs/battle-sound.md.
import { readFileSync, existsSync } from 'node:fs';
import { ERAS, needs } from '../sound.js';

const args = process.argv.slice(2), ti = args.indexOf('--target');
const target = ti >= 0 ? Number(args.splice(ti, 2)[1]) : 6, only = new Set(args);
const lib = {};
for (const era of ['common', ...new Set(Object.values(ERAS))]) {
  const p = `sounds/${era}/manifest.json`;
  lib[era] = existsSync(p) ? JSON.parse(readFileSync(p, 'utf8')) : [];
}
const wars = new Map();
for (const e of JSON.parse(readFileSync('battles/index.json', 'utf8'))) {
  if (only.size && !only.has(e.id)) continue;
  const b = JSON.parse(readFileSync(`battles/${e.id}/battle.json`, 'utf8'));
  const rows = wars.get(e.war) ?? wars.set(e.war, new Map()).get(e.war);
  for (const w of needs(lib, ERAS[e.war], b)) {
    const k = `${w.layer} ${w.key}`, r = rows.get(k) ?? rows.set(k, { ...w, battles: [] }).get(k);
    r.takes = Math.min(r.takes, w.takes); r.battles.push(e.id);
  }
}
let silent = 0, thin = 0, unplayed = 0;
for (const [war, rows] of wars) {
  console.log(`\n${war} (${ERAS[war]})`);
  const list = [...rows.values()].sort((a, c) => (a.live === c.live ? a.takes - c.takes : a.live ? -1 : 1));
  for (const r of list) {
    const tag = !r.live ? 'no layer' : r.takes === 0 ? 'SILENT' : r.takes < target ? 'thin' : 'ok';
    if (tag === 'SILENT') silent++; else if (tag === 'thin') thin++; else if (tag === 'no layer') unplayed++;
    console.log(`  ${tag.padEnd(8)} ${String(r.takes).padStart(2)}/${target}  ${`${r.layer} ${r.key}`.padEnd(30)} ${r.battles.join(', ')}`);
  }
}
console.log(`\n${silent} silent, ${thin} thin (under ${target} takes), ${unplayed} shown with no layer yet`);
