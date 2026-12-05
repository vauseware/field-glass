// What each battle shows that has no sound, and how deep each sound pool is. Run: node tools/sound-audit.mjs [ids] [--target n]
// A pool with no takes is silent on screen. A pool under the target repeats. "no layer" is an action the map shows
// that the mix does not play yet. See docs/specs/battle-sound.md.
import { readFileSync, existsSync } from 'node:fs';
import { ERAS, audit } from '../sound.js';

const args = process.argv.slice(2), ti = args.indexOf('--target');
const target = ti >= 0 ? Number(args.splice(ti, 2)[1]) : 6, only = new Set(args);
const lib = {};
for (const era of ['common', ...new Set(Object.values(ERAS))]) {
  const p = `sounds/${era}/manifest.json`;
  lib[era] = existsSync(p) ? JSON.parse(readFileSync(p, 'utf8')) : [];
}
const battles = JSON.parse(readFileSync('battles/index.json', 'utf8')).filter(e => !only.size || only.has(e.id))
  .map(e => ({ id: e.id, war: e.war, b: JSON.parse(readFileSync(`battles/${e.id}/battle.json`, 'utf8')) }));
let silent = 0, thin = 0, unplayed = 0;
for (const [war, list] of audit(lib, battles)) {
  console.log(`\n${war} (${ERAS[war]})`);
  for (const r of list) {
    const tag = !r.live ? 'no layer' : r.takes === 0 ? 'SILENT' : r.takes < target ? 'thin' : 'ok';
    if (tag === 'SILENT') silent++; else if (tag === 'thin') thin++; else if (tag === 'no layer') unplayed++;
    console.log(`  ${tag.padEnd(8)} ${String(r.takes).padStart(2)}/${target}  ${`${r.layer} ${r.key}`.padEnd(30)} ${r.battles.join(', ')}`);
  }
}
console.log(`\n${silent} silent, ${thin} thin (under ${target} takes), ${unplayed} shown with no layer yet`);
