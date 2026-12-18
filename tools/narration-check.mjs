// Checks for a battle's narration (docs/specs/narration.md), run by tools/check.mjs and tools/narration-audit.mjs.
import { readFileSync, existsSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { sentences } from '../sim.js';

const ONES = ['zero', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten', 'eleven', 'twelve', 'thirteen',
  'fourteen', 'fifteen', 'sixteen', 'seventeen', 'eighteen', 'nineteen'];
const TENS = ['', '', 'twenty', 'thirty', 'forty', 'fifty', 'sixty', 'seventy', 'eighty', 'ninety'];
const ORD = { one: 'first', two: 'second', three: 'third', five: 'fifth', eight: 'eighth', nine: 'ninth', twelve: 'twelfth' };

function under100(n) { return n < 20 ? ONES[n] : TENS[Math.floor(n / 10)] + (n % 10 ? '-' + ONES[n % 10] : ''); }
function under1000(n) {
  const h = Math.floor(n / 100), r = n % 100;
  return [h ? `${ONES[h]} hundred` : '', r ? (h ? 'and ' : '') + under100(r) : ''].filter(Boolean).join(' ');
}
// Every way a number may be said: 1,494 as "one thousand four hundred and ninety-four" or "fourteen hundred and ninety-four".
function sayings(n) {
  if (n < 1000) return [under1000(n)];
  const out = [`${under1000(Math.floor(n / 1000))} thousand${n % 1000 ? (n % 1000 < 100 ? ' and ' : ' ') + under1000(n % 1000) : ''}`];
  if (n < 10000 && Math.floor(n / 100) % 10) out.push(`${under100(Math.floor(n / 100))} hundred${n % 100 ? ' and ' + under100(n % 100) : ''}`);
  return out;
}
const ordinal = s => s.replace(/(\w+)$/, w => ORD[w] ?? (w.endsWith('y') ? w.slice(0, -1) + 'ieth' : w + 'th'));
const bare = s => s.replace(/^one (hundred|thousand)/, '$1'); // "a hundred and fifty" says it too

const ROMAN = { I: 1, V: 5, X: 10, L: 50 }; // "V Corps", "LXXXIV Corps", "Mark IVs"
// "one", "first" and "second" are left out: they are as often "one of the guns", "first light" and "a second time".
const COUNTS = [...ONES.slice(2), ...TENS.slice(2), 'hundred', 'thousand'];
const SPOKEN_NUMBERS = new Set([...COUNTS, ...COUNTS.map(ordinal), 'one', 'first', 'second']); // a capitalised one is a number, not a name
const COMPOUND = `(?:${TENS.slice(2).join('|')})-(?:${ONES.slice(1, 10).map(w => `${w}|${ordinal(w)}`).join('|')})`;
const NUMBER_WORD = new RegExp(`(?<= )(\\d[\\d,]*|${COMPOUND}|${[...COUNTS, ...COUNTS.map(ordinal)].filter(w => w !== 'second').join('|')})(?= )`, 'g');

const escRe = s => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');

// One-way number grounding: every number in `script` must be grounded in `corpus` (the battle's own data).
// `script` may omit numbers freely so the narrator is never forced to recite rosters or casualty returns.
function numbersAdded(corpus, script) {
  const plain = s => ` ${s.toLowerCase().replace(/[^a-z0-9\s-]/g, ' ').replace(/-/g, ' ').replace(/\s+/g, ' ')} `;
  const forms = [...plain(corpus).matchAll(NUMBER_WORD)].map(m => m[1]);
  const digits = corpus.replace(/(\d(?:st|nd|rd|th|d)?)(?=-)/gi, '$1 ') // "13-year-old", "20th-century"
    .replace(/\b(\d+)\.(\d+)\b/g, '$1.$2 $1$2') // "8.8 cm" is said "eighty-eight"
    .replace(/\b([IVXL]+)(s)?\b/g, (_, r, s) => {
      const v = [...r].reduce((n, c, i) => { const d = ROMAN[c]; return n + (d < (ROMAN[r[i + 1]] ?? 0) ? -d : d); }, 0);
      return `${v}${s ?? ''}`;
    });
  for (const m of digits.matchAll(/\b(\d{1,2})[:.](\d{2})\b|\b(\d[\d,]*)(st|nd|rd|th|d|s)?\b/g)) {
    if (m[1]) {
      const h = +m[1] % 12 || 12;
      forms.push(under100(+m[1]), under100(h), under100((h % 12) + 1), under100(+m[2]), under100(60 - +m[2]));
      continue;
    }
    const n = +m[3].replace(/,/g, '');
    if (n > 999999) continue;
    forms.push(m[3], m[3].replace(/,/g, ''));
    if (n >= 100 && n < 10000) { // pairs: "seventeen seventy-five", "eleven ninety-one", "five oh first", "hundred and fifty-fives"
      const hi = Math.floor(n / 100), lo = n % 100;
      const pair = `${hi ? under100(hi) : ''} ${lo ? (lo < 10 ? `oh ${ONES[lo]}` : under100(lo)) : 'hundred'}`.trim();
      forms.push(pair, ordinal(pair));
      if (lo) forms.push(under100(lo), ordinal(under100(lo)), `${under100(lo)}s`, `hundred and ${under100(lo)}s`);
    }
    if (n >= 1000) { // rounded thousands: 12,410 supports "twelve thousand", 37,600 supports "thirty-seven thousand"
      const th = Math.floor(n / 1000) * 1000;
      for (const w of sayings(th)) forms.push(w, bare(w));
    }
    for (const w of sayings(n)) forms.push(w, bare(w), ordinal(w), bare(ordinal(w)), `${w}s`);
  }
  let said = plain(script);
  const normForms = [...new Set(forms.filter(Boolean).map(f => f.replace(/-/g, ' ')))].sort((a, b) => b.length - a.length);
  for (const f of normForms) said = said.replace(new RegExp(`(?<= )${escRe(f).replace(/ /g, '\\s+')}(?= )`, 'g'), ' ');
  return [...said.matchAll(NUMBER_WORD)].map(m => m[1]);
}

const SLANG = new Set(['Boche', 'Hun', 'Huns', 'Jerry', 'Jerries', 'Kraut', 'Krauts', 'Yank', 'Yanks', 'Tommy', 'Tommies']); // quoted in a source, never said

const SAID_AS = [
  [/\bSaint\b/g, 'St'], [/\bLieutenant\b/g, 'Lt'], [/\bSergeant\b/g, 'Sgt'], [/\bCaptain\b/g, 'Capt'], [/\bBrigadier\b/g, 'Brig'],
  [/\bGenerals?\b/g, 'Gen'], [/\bMajors?\b/g, 'Maj'], [/\bColonels?\b/g, 'Col'], [/\bUnited States\b/g, 'U.S'],
  [/\bPrivate First Class\b/g, 'Pfc'], [/\bFirst Class\b/g, 'Pfc'], [/\bPrivate\b/g, 'Pte'], [/\bDoctor\b/g, 'Dr'],
  [/\bNumber\b/g, 'No'], [/\bLight\b/g, 'Lgt'], [/\bInfantry Regiments?\b/g, 'IR'], [/\bField Artillery Regiments?\b/g, 'FAR'],
  [/\bInfantry\b/g, 'Infy'], [/\bSainte\b/g, 'Ste'], [/\bCompany\b/g, 'Coy'], [/\bBattalion\b/g, 'Bn'],
  [/\bHeadquarters\b/g, 'HQ'], [/\bFlight\b/g, 'Flt'], [/\bCorporal\b/g, 'Cpl'], [/\bAdmiral\b/g, 'Adm'],
  [/\bDrop Zone\b/g, 'DZ'], [/\bLanding Zone\b/g, 'LZ'], [/\bLanding Team\b/g, 'LT'], [/\bReconnaissance\b/g, 'Recce'],
  [/\bSquadron\b/g, 'Sqn'], [/\bTactical\b/g, 'Tac'], [/\bRoyal Horse Artillery\b/g, 'R.H.A.'], [/\bMark Star\b/g, 'Mark'],
]; // a title or unit spelt out for the ear

const SKIP_WORD = new Set(['Ones', 'Twos', 'Threes', 'Fours', 'Fives', 'Sixes', 'Sevens', 'Eights', 'Nines', 'Tens', 'Command', 'Zone', 'Team', 'And', 'At', 'The', 'Star',
  'Coy', 'Bn', 'Regiment', 'Regiments', 'Brigade', 'Brigades', 'Division', 'Divisions', 'Corps', 'Army']);
const CW_SYNONYMS = { Federal: 'Union', Federals: 'Union' };

// One-way name grounding: every capitalised name in `script` (not opening a sentence) must be grounded in `corpus`.
function namesAdded(script, corpus) {
  const names = new Set();
  for (const m of script.matchAll(/(?<![.;:!?]\s|^|['‘"“—])\b([A-Z][a-z]+(?:[A-Z][a-z]+)*(?:['’][a-z]+)*(?:\s[A-Z][a-z]+(?:[A-Z][a-z]+)*(?:['’][a-z]+)*)*)/g)) names.add(m[1].replace(/['’]s$/, ''));
  const short = s => SAID_AS.reduce((x, [word, abbr]) => x.replace(word, abbr), s).replace(/\bM['’](?=[A-Z])/g, 'Mc').replace(/\.(?=\S)/g, '');
  const hay = short(corpus);
  const hasWord = w => {
    const k = CW_SYNONYMS[w] ?? w;
    return hay.includes(k) || hay.toLowerCase().includes(k.toLowerCase()) && /^(Maj|Gen|Col|Capt|Lt|Sgt|Brig|Adm|Dr|Pfc|Pte|Cpl)$/.test(k) || (k.endsWith('s') && k.length > 3 && hay.includes(k.slice(0, -1)));
  };
  return [...names]
    .map(n => short(n).split(' ').filter(w => !SPOKEN_NUMBERS.has(w.toLowerCase().replace(/['’]s$/, '').replace(/-.*/, '')) && !SKIP_WORD.has(w)).join(' '))
    .filter(Boolean)
    .filter(n => !SLANG.has(n) && !hay.includes(n) && !n.split(' ').every(hasWord));
}

// The battle's own written record: titles, captions, features, units, sides, place and outcome card.
export function battleCorpus(raw) {
  const parts = [raw.name, raw.place, raw.dateText];
  for (const s of Object.values(raw.sides ?? {})) parts.push(s.name);
  if (raw.outcome) parts.push(raw.outcome.result, raw.outcome.note, ...(raw.outcome.losses ?? []).flat());
  for (const f of raw.features ?? []) parts.push(f.name);
  for (const u of raw.units ?? []) parts.push(u.name, u.short, u.commander);
  for (const ev of raw.events ?? []) parts.push(ev.title, ev.text);
  return parts.filter(Boolean).join(' ').replace(/\b[A-Z]{3,}\b/g, w => w[0] + w.slice(1).toLowerCase());
}

function spokenHash(...parts) {
  return createHash('sha256').update(parts.join('\n')).digest('hex').slice(0, 16);
}

export function narrationFile({ speechModel, encoding }, voice, script) {
  const source = spokenHash(speechModel, voice.voiceId, script);
  const chain = [voice.filter, encoding.sourceFilters?.[source]].filter(Boolean).join(',');
  return `${spokenHash(speechModel, voice.voiceId, chain, encoding.version, script)}.m4a`;
}

// Ear-level hygiene lint (docs/specs/narration.md, Period scripts): run via `npm run audit:narration -- --lint [ids]`.
const PRE_METRIC_WARS = new Set(['American Revolutionary War', 'War of 1812', 'Civil War']);
const LEAK_RULES = [
  ['map/source leak', /\b(this map|the map|off the map|on the map|this view|this replay|the replay|this plan|this sheet|drawn here|not drawn|not recorded|by guesswork|a guess|is inferred|by inference|a reconstruction|wikipedia|the park|park service|staff ride|handbook|modern writers|every tablet|by the tablet|A\.B\.M\.C\.|top right corner|sources read|the sources put)\b/i],
  ['formulaic stakes', /\b(the question was whether|the question is whether|the question:\s*can|was the question|was the whole question|is the question|question of the (?:day|afternoon|week)|it remained to be seen whether|it was now to be tried whether|it was yet to be proved whether)\b/i],
  ['TTS abbreviation', /\b(H\.L\.I\.|K\.O\.Y\.L\.I\.|H\.Q\.|A\.B\.M\.C\.|DAK|LVTs|DUKWs|KOSB|PIATs|DCLI|RCE|CCR|CCB|LST|[DEF]-[1-5])\b/],
];
const stripQuotes = s => s.replace(/["“][^"”]*["”]/g, ' ').replace(/(?<=^|[\s(,;:])'[^']*'(?=$|[\s.,;:!?)]|$)/g, ' ');

export function lintNarration(raw, war) {
  const findings = [];
  for (const ev of raw.events ?? []) {
    if (!ev.narration) continue;
    const n = ev.narration, unquoted = stripQuotes(n);
    for (const [kind, re] of LEAK_RULES) {
      const m = n.match(re);
      if (m) findings.push(`"${ev.title}": ${kind} ("${m[0]}")`);
    }
    if (PRE_METRIC_WARS.has(war)) {
      const m = n.match(/\b(metres?|kilometres?|meters?|kilometers?)\b/i);
      if (m) findings.push(`"${ev.title}": metric unit in ${war} ("${m[0]}")`);
    }
    const fp = unquoted.match(/\b(I|[Ww]e|[Oo]ur|us)\b/);
    if (fp) findings.push(`"${ev.title}": first-person pronoun outside quotes ("${fp[0]}")`);
    const side = unquoted.match(/\bthe enemy\b/i);
    if (side) findings.push(`"${ev.title}": side taken outside quotes ("${side[0]}")`);
  }
  return findings;
}

export function checkNarration(dir, raw, war) {
  const problems = [];
  const corpus = battleCorpus(raw);
  for (const ev of raw.events ?? []) {
    if (!ev.narration) continue;
    for (const n of numbersAdded(corpus, ev.narration)) problems.push(`"${ev.title}": the narration says ${n}, which the battle's record does not`);
    for (const n of namesAdded(ev.narration, corpus)) problems.push(`"${ev.title}": the narration names ${n}, which the battle's record does not`);
  }
  if (!existsSync(`${dir}/audio/manifest.json`)) return problems; // not narrated yet
  const config = JSON.parse(readFileSync('narration.json', 'utf8'));
  const voice = Object.values(config.voices).find(v => v.wars.includes(war));
  const manifest = JSON.parse(readFileSync(`${dir}/audio/manifest.json`, 'utf8'));
  if (!voice) return [...problems, `no voice in narration.json reads the ${war}`];
  if (manifest.chapters.length !== raw.events.length) problems.push(`audio/manifest.json lists ${manifest.chapters.length} chapters, the battle has ${raw.events.length}`);
  raw.events.forEach((ev, i) => {
    const line = manifest.chapters[i];
    const want = narrationFile(config, voice, ev.narration || ev.text);
    if (!line) return;
    if (line.file !== want) problems.push(`"${ev.title}": its audio is for an older script, voice or encoding (run tools/narrate.py)`);
    else if (!existsSync(`${dir}/audio/${line.file}`)) problems.push(`"${ev.title}": audio/${line.file} is missing`);
    else problems.push(...marksProblems(ev, line), ...cueProblems(ev, line));
  });
  return problems;
}

// A line's `cues` give the second each of the chapter's cues is spoken at, so the clock and the scripted sounds follow
// the voice (ADR-0038, tools/narration-cues.mjs): one per cue, in order, each for the same words, rising inside the line.
export function cueProblems(ev, line) {
  const want = ev.cues ?? [], have = line.cues ?? [], fix = '(run npm run cues:narration)';
  if (want.length !== have.length || want.some((c, k) => have[k].at !== c.at)) return [`"${ev.title}": its line's cue moments are not those of its ${want.length} cues ${fix}`];
  if (have.some((x, k) => !(x.s >= (k ? have[k - 1].s : 0) && x.s < line.seconds))) return [`"${ev.title}": its cue moments do not rise inside the line's ${line.seconds} s ${fix}`];
  return [];
}

// A line's `marks` start its sentences, so the caption strip turns with the voice (tools/narration-marks.mjs).
export function marksProblems(ev, line) {
  const n = sentences(ev.narration || ev.text).length, m = line.marks, fix = '(run npm run marks:narration)';
  if (!Array.isArray(m) || m.length !== n) return [`"${ev.title}": its line has ${Array.isArray(m) ? m.length : 'no'} marks for ${n} sentences ${fix}`];
  if (m.some((x, k) => !(x >= (k ? m[k - 1] + 0.01 : 0) && x < line.seconds))) return [`"${ev.title}": its marks do not rise from 0 to inside the line's ${line.seconds} s ${fix}`];
  return [];
}
