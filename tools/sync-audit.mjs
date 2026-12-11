// The cue sheet: how closely the map keeps to the narrator, and the sounds scripted with the narration (ADR-0038).
//
//   npm run audit:sync [-- battle ids]      every battle with cues when none are named
//   npm run audit:sync -- --free [ids]      also as the clock ran before it followed the voice, to show what the cues fix
//
// Per cue, in the order its words are spoken: the second of its line the words come at (the audio manifest's `cues`,
// from tools/narration-cues.mjs), the battle clock at that moment as the page plays (default and chapter speeds, Follow
// and Time-lapse on, sim.js cueSheet), the time of the action the words name, and the real seconds between the words and
// the action. `pace` is the clock's rate on the way to the words, as a multiple of the chapter's speed.
// Then the scripted sounds: the take each cue plays, and the sounds that have no take yet (the search list).
//
// Limits are narration.json `audit`: `maxSync`, the most real seconds between the words and the action, and `maxFollow`,
// the fastest the clock may run to keep up, as a multiple of the chapter's speed. Exit 0 when nothing passes a limit and
// every take is in the library, 1 with each finding listed.

import { readFileSync, existsSync } from 'node:fs';
import { pathToFileURL } from 'node:url';
import { normalizeBattle, cueSheet } from '../sim.js';
import { ERAS, takeOf } from '../sound.js';

const A = JSON.parse(readFileSync('narration.json', 'utf8')).audit;
const read = p => JSON.parse(readFileSync(p, 'utf8'));
const clock = t => { const d = ((Math.round(t) % 86400) + 86400) % 86400, p = n => String(n).padStart(2, '0'); return `${p(Math.floor(d / 3600))}:${p(Math.floor(d / 60) % 60)}:${p(d % 60)}`; }; // the time of day
const secs = x => (x == null ? '   never' : `${x >= 0 ? '+' : '−'}${Math.abs(x).toFixed(1).padStart(5)} s`);

// One battle's cue sheet and its findings. `lib` is { common, <era> } as sound.js library() gives it.
export function auditBattle(id, war, lib, free = false) {
  const raw = read(`battles/${id}/battle.json`), b = normalizeBattle(structuredClone(raw)), era = ERAS[war];
  const lines = existsSync(`battles/${id}/audio/manifest.json`) ? read(`battles/${id}/audio/manifest.json`).chapters : [];
  const led = cueSheet(b, lines), was = free ? cueSheet(b, lines, false) : [], finds = [], rows = [], wants = [];
  b.events.forEach((ev, i) => (ev.cues ?? []).forEach((c, k) => {
    const name = `${id} ${i + 1}. ${ev.title} "${c.at}"`, s = lines[i]?.cues?.[k]?.at === c.at ? lines[i].cues[k].s : null;
    const r = led.find(x => x.i === i && x.k === k), w = was.find(x => x.i === i && x.k === k);
    if (lines[i] && s == null) finds.push(`${name}: no moment in the audio manifest; run npm run cues:narration -- ${id}`);
    // The first line is read while the clock still waits at the battle's start, and the clock does not follow the voice
    // in that wait (ADR-0009). cueSheet does not model the wait, so a time it reports there is not what the page shows.
    if (i === 0 && c.t != null && b.events[0].t > b.startT) finds.push(`${name}: the first line is read while the clock waits at the battle's start, so a time here cannot be followed; drop the time, or start the first chapter at the battle's start`);
    if (c.t != null && r) {
      if (r.late == null || Math.abs(r.late) > A.maxSync) finds.push(`${name}: the map shows it ${r.late == null ? 'never' : `${Math.abs(r.late).toFixed(1)} s ${r.late > 0 ? 'after' : 'before'} the words`} (limit ${A.maxSync} s)`);
      if (r.pace > A.maxFollow) finds.push(`${name}: the clock runs ${r.pace.toFixed(1)} times the chapter's speed to keep up (limit ${A.maxFollow})`);
    }
    if (c.take) {
      const m = takeOf(lib, era, c.take);
      if (!m) finds.push(`${name}: ${c.take} is not a take this battle can play (sounds/${era} or sounds/common, with a file, not parked)`);
    } else if (c.sound) wants.push({ i, at: c.at, sound: c.sound });
    rows.push({ i, title: ev.title, at: c.at, s, t: c.t ?? null, unit: c.unit, state: c.state, sound: c.sound, take: c.take, late: r?.late, pace: r?.pace, clock: r?.clock, wasLate: w?.late });
  }));
  return { rows, finds, wants };
}

export function library(era) {
  const get = d => (existsSync(`sounds/${d}/manifest.json`) ? read(`sounds/${d}/manifest.json`) : []);
  return { common: get('common'), [era]: get(era) };
}

if (import.meta.url === pathToFileURL(process.argv[1]).href) {
  const args = process.argv.slice(2), free = args.includes('--free'), named = args.filter(a => !a.startsWith('--'));
  const index = read('battles/index.json'), unknown = named.filter(id => !index.some(e => e.id === id));
  if (unknown.length) { console.error(`Not in battles/index.json: ${unknown.join(', ')}`); process.exit(2); }
  let bad = 0, cues = 0, battles = 0;
  for (const e of index) {
    if (named.length ? !named.includes(e.id) : !read(`battles/${e.id}/battle.json`).events.some(ev => ev.cues?.length)) continue;
    const { rows, finds, wants } = auditBattle(e.id, e.war, library(ERAS[e.war]), free);
    battles++; cues += rows.length;
    console.log(`\n${e.name} (${e.id}): ${rows.length} cues, ${rows.filter(r => r.t != null).length} with a time, ${rows.filter(r => r.take).length} with a take`);
    let ch = -1;
    for (const r of rows) {
      if (r.i !== ch) { ch = r.i; console.log(`\n  ${r.i + 1}. ${r.title}`); }
      const when = r.s == null ? '   ?  ' : `${r.s.toFixed(1).padStart(5)} s`;
      const sync = r.t == null ? ''.padEnd(free ? 49 : 34) : `${clock(r.clock)} → ${clock(r.t)} ${secs(r.late)}${free ? `  (was ${secs(r.wasLate)})` : ''} ${r.pace == null ? '' : `${r.pace.toFixed(1)}×`.padStart(5)}`;
      console.log(`    ${when}  ${`"${r.at}"`.padEnd(34)} ${sync}  ${[r.unit && `${r.unit}${r.state ? ` ${r.state}` : ''}`, r.take ?? (r.sound ? 'NO TAKE' : null)].filter(Boolean).join('  ')}`);
    }
    if (wants.length) {
      console.log('\n  Sounds with no take yet (the search list):');
      for (const w of wants) console.log(`    ${w.i + 1}. "${w.at}": ${w.sound}`);
    }
    for (const f of finds) console.log(`  ! ${f}`);
    bad += finds.length;
  }
  console.log(`\nsync audit: ${cues} cues in ${battles} battle(s); ${bad ? `${bad} finding(s)` : 'ok'}`);
  process.exit(bad ? 1 : 0);
}
