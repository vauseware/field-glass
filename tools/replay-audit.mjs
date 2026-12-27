// The replay sheet: what the map shows against what the narrator says, second by second, as the page plays it.
//
//   npm run audit:replay -- tarawa            named battles
//   npm run audit:replay -- ww2               every battle of a war: revolution, war-of-1812, civil-war, ww1, ww2
//   npm run audit:replay                      every battle
//   npm run audit:replay -- --flags ww2       only the chapters with something to read, and the counts
//   npm run --silent audit:replay -- --ids ww2    only the battle ids of the scope, on one line, for the other tools
//
// Per chapter, in the order the replay shows them: each sentence of the line at the second it is spoken (the audio
// manifest's `marks`), each cue and scripted sound at its words, and each action the map shows start (sim.js actions)
// at the second the clock passes it (sim.js replaySheet, the same clock the page runs). Above them the pace: the
// clock's rate, and how far the fastest unit in Follow's frame moves, as a share of the frame each second. Units only:
// the craft and men of a landing, aircraft and the fall of shot are not measured.
//
// A line that starts with ? is something to read, not a failure. The tool cannot tell a fault from a choice:
//   racing   a unit crosses more of the frame in a second than narration.json `audit.maxCross`
//   uneven   units move at least `audit.unevenPace` times faster in one part of the chapter than is usual in it
//   early    the map shows a unit act in this chapter, and only the next chapter's line names it
//   late     the map shows a unit act in this chapter, and only the line before names it
//   no take  a scripted sound that has no take yet
// Exit 0 always, 2 for a name it does not know. See .claude/skills/replay-audit/SKILL.md for how to read the sheet.

import { readFileSync, existsSync } from 'node:fs';
import { normalizeBattle, actions, replaySheet, sentences } from '../sim.js';
import { WARS } from '../splash.js';

const read = p => JSON.parse(readFileSync(p, 'utf8')), A = read('narration.json').audit;
const pad = n => String(n).padStart(2, '0');
const clock = t => { const d = ((Math.round(t) % 86400) + 86400) % 86400; return `${pad(Math.floor(d / 3600))}:${pad(Math.floor(d / 60) % 60)}:${pad(d % 60)}`; };
const pct = x => `${(x * 100).toFixed(x < 0.0995 ? 1 : 0)}%`;
const ENTRY = new Set(['arrives', 'forms up', 'lvt landing', 'boat landing', 'para drop', 'glider drop']); // a unit coming onto the map: a line that names the unit tells it
const FIGHT = new Set(['charge', 'retreat', 'rout', 'surrender']); // told only by a cue for that unit in that state
const MOVING = 0.005; // a share of the frame a second: under this a viewer sees no movement

// The words a line would use for a unit: its map label, and the surname of each commander.
function names(u) {
  const out = new Set(u.short && /[A-Za-z]{4}/.test(u.short) ? [u.short] : []);
  for (const c of (u.commander ?? '').split(';')) {
    const w = c.replace(/\(.*?\)/g, '').trim().split(/\s+/).filter(x => !/^(Jr|Sr|II|III|IV)\.?,?$/.test(x)).pop()?.replace(/[^A-Za-z'’-]/g, '');
    if (w && w.length >= 4) out.add(w);
  }
  return [...out];
}
const says = (text, word) => new RegExp(`(?<![A-Za-z])${word.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}(?![A-Za-z])`).test(text);

export function sheetOf(id) {
  const b = normalizeBattle(read(`battles/${id}/battle.json`)), path = `battles/${id}/audio/manifest.json`;
  const lines = existsSync(path) ? read(path).chapters : null, sheet = replaySheet(b, lines), byId = new Map(b.units.map(u => [u.id, u]));
  const text = b.events.map(ev => ev.narration ?? ev.text ?? '');
  const cued = (i, id, state) => (b.events[i]?.cues ?? []).some(c => c.unit === id && (!state || c.state === state));
  const told = (i, id, state) => i >= 0 && i < b.events.length && (cued(i, id, state) || (!state && names(byId.get(id)).some(w => says(text[i], w))));
  const chapters = b.events.map((ev, i) => {
    const c = sheet.chapters[i], line = lines?.[i], rows = [], flags = [], speed = ev.speed ?? b.speed ?? 10;
    const parts = sentences(text[i]);
    (line?.marks ?? [0]).forEach((s, j) => rows.push({ s, kind: 'says', text: line?.marks ? parts[j] ?? '' : text[i] }));
    (ev.cues ?? []).forEach((cue, k) => {
      const s = line?.cues?.[k]?.at === cue.at ? line.cues[k].s : null;
      rows.push({ s, kind: cue.take || cue.sound ? 'sound' : 'cue', text: `"${cue.at}"${cue.t == null ? '' : ` → ${clock(cue.t)}`}${cue.unit ? ` ${cue.unit}${cue.state ? ` ${cue.state}` : ''}` : ''}${cue.sound ? `: ${cue.sound}, ${cue.take ?? 'NO TAKE'}` : ''}` });
      if (cue.sound && !cue.take) flags.push(`no take: "${cue.at}": ${cue.sound}`);
    });
    return { i, ev, c, line, rows, flags, speed };
  });
  for (const a of actions(b)) {
    const now = sheet.shows(a.t), ch = now == null ? null : chapters.findLast(x => x.c.start <= now) ?? chapters[0];
    if (!ch) continue;
    const s = now - ch.c.start, who = a.units.map(id => byId.get(id)?.short ?? id).join(', '), until = a.until != null && a.until !== a.t ? `, to ${clock(a.until)}` : '';
    const what = a.kind.endsWith('landing') ? `${a.kind} "${a.name}": ${a.craft} craft${a.reef ? ' stop at the reef and the men wade' : ''}; ${who}`
      : a.units.length && !a.name ? `${who} ${a.kind}${a.metres ? ` ${a.metres} m` : ''}` : `${a.kind}${a.count > 1 ? ` ×${a.count}` : ''}${a.name ? ` "${a.name}"` : ''}${who ? `; ${who}` : ''}`;
    ch.rows.push({ s, t: a.t, kind: 'shows', text: `${what}${until}${ch.line && s > ch.line.seconds ? '  (after the line)' : ''}` });
    if (!ENTRY.has(a.kind) && !FIGHT.has(a.kind)) continue;
    const state = FIGHT.has(a.kind) ? a.kind : null;
    for (const id of a.units) {
      if (told(ch.i, id)) continue;
      const short = byId.get(id)?.short ?? id;
      if (told(ch.i + 1, id, state)) ch.flags.push(`early: ${short} ${a.kind} here at ${clock(a.t)}; the line that names it is the next, ${ch.i + 2}. ${b.events[ch.i + 1].title}`);
      else if (told(ch.i - 1, id, state)) ch.flags.push(`late: ${short} ${a.kind} here at ${clock(a.t)}; the line that names it is the one before, ${ch.i}. ${b.events[ch.i - 1].title}`);
    }
  }
  for (const ch of chapters) {
    ch.rows.sort((p, q) => (p.s ?? Infinity) - (q.s ?? Infinity) || (p.kind === 'says' ? -1 : 0));
    const moving = ch.c.pace.filter(p => p.share >= MOVING), over = moving.filter(p => p.share > A.maxCross);
    if (over.length) {
      const w = over.reduce((p, q) => (q.share > p.share ? q : p));
      ch.flags.push(`racing: ${byId.get(w.unit)?.short ?? w.unit} crosses ${pct(w.share)} of the frame a second at ${w.s.toFixed(0)} s (clock ${Math.round(w.rate)}×, ${w.said ? 'while the line is read' : 'after the line'}); ${over.length} s over ${pct(A.maxCross)}, ${over.filter(p => p.said).length} of them in the line`);
    }
    if (moving.length >= 6) {
      const sorted = moving.map(p => p.share).sort((p, q) => p - q), mid = sorted[sorted.length >> 1], top = moving.reduce((p, q) => (q.share > p.share ? q : p));
      if (top.share >= A.unevenPace * mid && top.share > A.maxCross / 2) ch.flags.push(`uneven: the fastest unit crosses ${pct(top.share)} of the frame a second at ${top.s.toFixed(0)} s (${byId.get(top.unit)?.short ?? top.unit}); the chapter's usual is ${pct(mid)}`);
    }
  }
  return { b, chapters, total: sheet.total };
}

// The pace in at most `cols` columns: the clock's rate, and the most of the frame a unit crosses in a second.
function paceLines(ch, cols = 12) {
  const p = ch.c.pace, n = Math.max(1, Math.ceil(p.length / cols)), head = [], rate = [], share = [];
  for (let k = 0; k < p.length; k += n) {
    const part = p.slice(k, k + n);
    head.push(`${Math.round(part[0].s)}${part[0].said ? '' : '·'}`); // · marks a column after the line has ended
    rate.push(`${Math.round(part.reduce((s, q) => s + q.rate, 0) / part.length)}`);
    share.push((Math.max(...part.map(q => q.share)) * 100).toFixed(1));
  }
  const row = (label, cells) => `     ${label.padEnd(12)}${cells.map(c => c.padStart(7)).join('')}`;
  return [row('second', head), row('clock ×', rate), row('frame %', share)];
}

if (process.argv[1]?.endsWith('replay-audit.mjs')) {
  const args = process.argv.slice(2), flagsOnly = args.includes('--flags'), named = args.filter(a => !a.startsWith('--') && a !== 'all');
  const index = read('battles/index.json'), ids = new Set();
  for (const a of named) {
    const war = WARS.find(w => w.id === a);
    if (war) index.filter(e => e.war === war.war).forEach(e => ids.add(e.id));
    else if (index.some(e => e.id === a)) ids.add(a);
    else { console.error(`Not a battle in battles/index.json or a war (${WARS.map(w => w.id).join(', ')}): ${a}`); process.exit(2); }
  }
  if (args.includes('--ids')) { console.log(index.filter(e => !ids.size || ids.has(e.id)).map(e => e.id).join(' ')); process.exit(0); }
  const count = {};
  let battles = 0;
  for (const e of index) {
    if (ids.size && !ids.has(e.id)) continue;
    const { b, chapters, total } = sheetOf(e.id), flagged = chapters.filter(ch => ch.flags.length);
    battles++;
    console.log(`\n${e.name} (${e.id}): ${chapters.length} chapters, ${Math.round(total)} s, ${flagged.length} with something to read`);
    for (const ch of flagsOnly ? flagged : chapters) {
      const line = ch.line ? `line ${ch.line.seconds.toFixed(1)} s, ` : '', next = b.events[ch.i + 1]?.t ?? b.endT;
      console.log(`\n  ${ch.i + 1}. ${ch.ev.title}   ${clock(ch.ev.t)} → ${clock(next)}   ${line}on screen ${(ch.c.end - ch.c.start).toFixed(1)} s, chapter speed ${ch.speed}×${ch.ev.joined ? ', joined' : ''}`);
      if (!flagsOnly) {
        for (const l of paceLines(ch)) console.log(l);
        for (const r of ch.rows) console.log(`    ${r.s == null ? '    ?  ' : `${r.s.toFixed(1).padStart(5)} s`}  ${(r.t == null ? '' : clock(r.t)).padEnd(8)}  ${r.kind.padEnd(5)}  ${r.text}`);
      }
      for (const f of ch.flags) { console.log(`   ? ${f}`); const k = f.split(':')[0]; count[k] = (count[k] ?? 0) + 1; }
    }
  }
  console.log(`\nreplay audit: ${battles} battle(s); to read: ${Object.entries(count).map(([k, n]) => `${n} ${k}`).join(', ') || 'nothing'}`);
}
