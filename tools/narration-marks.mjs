// The time each sentence of a narrated line starts, so the caption strip turns its pages with the voice (#293).
//
//   npm run marks:narration [-- battle ids]      every battle with an audio manifest when none are named
//
// For each line in battles/<id>/audio/manifest.json it finds the pauses in the .m4a with ffmpeg's silencedetect, pairs
// the script's sentence breaks (sim.js sentences, as the strip cuts them) with those pauses in order, and writes the
// start of each sentence, in seconds into the line, as that line's `marks`. No network and no credits: it reads only the
// encoded files. tools/narrate.py runs it after it writes a manifest.
//
// The pairing: every place the script may pause (each sentence break, comma, semicolon, colon and dash) is lined up in
// order with the pauses by dynamic programming, on a clock of voiced time, the speech with its pauses taken out. A stop
// pairs with the pause nearest its share of the characters, a sentence break preferring a long pause and a clause mark a
// short one, so a sentence starts after the pause at its full stop and not one at a semicolon before it. A sentence
// break with no pause near enough falls back to its share of the characters between the marks either side, and the tool
// names each line that needed it.
import { readFileSync, writeFileSync, existsSync } from 'node:fs';
import { spawnSync } from 'node:child_process';
import { pathToFileURL } from 'node:url';
import { sentences } from '../sim.js';

const NOISE = -32, MIN_PAUSE = 0.12; // dB and seconds: quieter and longer than this is a pause. The World War II voice's
// filter keeps most of its pauses above -40 dB, so a lower floor finds few in it.
const FAR = 0.25; // no stop pairs with a pause further away than a quarter of the speech
// Costs, in seconds of voiced time: leaving a sentence break or a clause mark with no pause; a pause with no mark, per
// second of it; a sentence break on a pause shorter than END_PAUSE, and a clause mark on one longer than CLAUSE_PAUSE,
// per second short or over. Set by measuring the marks against whisper's word times on all 955 lines (#293).
const SKIP_END = 2, SKIP_CLAUSE = 0.4, BREATH = 1.5, END_PAUSE = 0.45, END_SHORT = 4, CLAUSE_PAUSE = 0.5, CLAUSE_LONG = 4;

// Pauses in a file: [{ from, to }] in seconds, with the speech's start and end.
export function pauses(file) {
  const run = spawnSync('ffmpeg', ['-hide_banner', '-nostats', '-i', file, '-af', `silencedetect=noise=${NOISE}dB:d=${MIN_PAUSE}`, '-f', 'null', '-'], { encoding: 'utf8' });
  if (run.status) throw new Error(`ffmpeg could not read ${file}: ${run.stderr.trim().split('\n').at(-1)}`);
  const log = run.stderr;
  const spans = [];
  for (const m of log.matchAll(/silence_(start|end): ([\d.]+)/g)) {
    if (m[1] === 'start') spans.push({ from: +m[2], to: null });
    else if (spans.length) spans.at(-1).to = +m[2];
  }
  return spans;
}

// Where a reader may pause in `script`: after each comma, semicolon, colon or dash, and between sentences (`end`). `at`
// counts characters with the sentences joined by one space, as the strip joins them.
export function stops(script) {
  const out = [];
  let o = 0;
  for (const s of sentences(script)) {
    if (o) out.push({ at: o, end: true });
    for (const m of s.matchAll(/[,;:—–]['’”"]?(?=\s)|\s-\s|\.\.\./g)) out.push({ at: o + m.index + m[0].length, end: false });
    o += s.length + 1;
  }
  return { stops: out, length: o };
}

// Sentence starts for `script` read over `seconds`, given its pauses. Returns { marks, fallbacks }: fallbacks counts the
// sentence breaks that no pause took.
export function pair(script, seconds, spans) {
  const { stops: at, length } = stops(script);
  const lead = spans[0] && spans[0].from < 0.05 ? spans[0].to ?? 0 : 0;
  const tail = spans.at(-1) && (spans.at(-1).to === null || spans.at(-1).to >= seconds - 0.05) ? spans.at(-1).from : seconds;
  const gaps = spans.filter(p => p.to !== null && p.from > lead && p.to < tail).map(p => ({ ...p, dur: p.to - p.from }));
  // Both sides on one clock of voiced time, the speech with its pauses taken out, so the pauses before a break do not
  // push it late: a stop at its share of the characters, a pause at the speech before it.
  const voiced = Math.max(tail - lead - gaps.reduce((a, g) => a + g.dur, 0), 0.01);
  let held = 0;
  for (const g of gaps) { g.v = g.from - lead - held; held += g.dur; }
  for (const s of at) s.v = (s.at / length) * voiced;
  const n = at.length, m = gaps.length;
  const match = (s, g) => { const off = Math.abs(s.v - g.v); return off > FAR * voiced ? Infinity : off + (s.end ? END_SHORT * Math.max(0, END_PAUSE - g.dur) : CLAUSE_LONG * Math.max(0, g.dur - CLAUSE_PAUSE)); };
  const skipStop = s => (s.end ? SKIP_END : SKIP_CLAUSE), skipGap = g => BREATH * g.dur;
  // f[i][j]: the least cost of lining up the first i stops with the first j pauses, in order; how[i][j] the last move.
  const f = Array.from({ length: n + 1 }, () => new Array(m + 1).fill(Infinity)), how = f.map(r => r.map(() => ''));
  f[0][0] = 0;
  for (let i = 0; i <= n; i++) for (let j = 0; j <= m; j++) {
    if (i && j && f[i - 1][j - 1] + match(at[i - 1], gaps[j - 1]) < f[i][j]) [f[i][j], how[i][j]] = [f[i - 1][j - 1] + match(at[i - 1], gaps[j - 1]), 'pair'];
    if (i && f[i - 1][j] + skipStop(at[i - 1]) < f[i][j]) [f[i][j], how[i][j]] = [f[i - 1][j] + skipStop(at[i - 1]), 'stop'];
    if (j && f[i][j - 1] + skipGap(gaps[j - 1]) < f[i][j]) [f[i][j], how[i][j]] = [f[i][j - 1] + skipGap(gaps[j - 1]), 'gap'];
  }
  for (let i = n, j = m; i || j;) {
    const mv = how[i][j];
    if (mv === 'pair') at[i - 1].to = gaps[j - 1].to;
    if (mv !== 'gap') i--;
    if (mv !== 'stop') j--;
  }
  // A sentence break no pause took sits at its share of the characters between the marks either side of it.
  const ends = at.filter(s => s.end), marks = [lead, ...ends.map(s => s.to ?? null)], bound = [...marks, tail], offs = [0, ...ends.map(s => s.at), length];
  for (let k = 1; k < marks.length; k++) {
    if (marks[k] !== null) continue;
    let b = k + 1;
    while (bound[b] === null) b++;
    marks[k] = marks[k - 1] + ((offs[k] - offs[k - 1]) / (offs[b] - offs[k - 1])) * (bound[b] - marks[k - 1]);
  }
  return { marks: marks.map(x => Math.round(x * 100) / 100), fallbacks: ends.filter(s => s.to === undefined).length };
}

export function markBattle(id) {
  const dir = `battles/${id}`, manifest = JSON.parse(readFileSync(`${dir}/audio/manifest.json`, 'utf8'));
  const events = JSON.parse(readFileSync(`${dir}/battle.json`, 'utf8')).events, fell = [];
  manifest.chapters = manifest.chapters.map((line, i) => {
    if (!line) return line;
    const { marks, fallbacks } = pair(events[i].narration || events[i].text, line.seconds, pauses(`${dir}/audio/${line.file}`));
    if (fallbacks) fell.push(`${id} ${i + 1}. ${events[i].title}: ${fallbacks} of ${marks.length - 1} breaks by characters`);
    return { file: line.file, seconds: line.seconds, marks, ...(line.cues ? { cues: line.cues } : {}) }; // the cue moments are tools/narration-cues.mjs's
  });
  writeFileSync(`${dir}/audio/manifest.json`, JSON.stringify(manifest, null, 1) + '\n');
  return { lines: manifest.chapters.filter(Boolean).length, fell };
}

if (import.meta.url === pathToFileURL(process.argv[1]).href) {
  const named = process.argv.slice(2);
  const ids = named.length ? named : JSON.parse(readFileSync('battles/index.json', 'utf8')).map(b => b.id).filter(id => existsSync(`battles/${id}/audio/manifest.json`));
  let lines = 0;
  const fell = [];
  for (const id of ids) { const r = markBattle(id); lines += r.lines; fell.push(...r.fell); }
  for (const f of fell) console.log(f);
  console.log(`${lines} lines marked in ${ids.length} battles; ${fell.length} needed a break placed by characters.`);
}
