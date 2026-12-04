// Checks for a battle's narration (docs/specs/narration.md), run by tools/check.mjs. Returns a list of problems.
import { readFileSync, existsSync } from 'node:fs';
import { createHash } from 'node:crypto';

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

const MONTHS = 'January|February|March|April|May|June|July|August|September|October|November|December';
const MONTH_AFTER = new RegExp(`^(?:st|nd|rd|th)?(?:(?:,| and| to| or|-|–) ?\\d{1,2}(?:st|nd|rd|th)?)*(?: of)? (?:${MONTHS})\\b`), MONTH_BEFORE = new RegExp(`\\b(?:${MONTHS}) $`);

// A number in `text` is in `script` in digits or in words. Clock times count by their hour and minutes.
function numbersMissing(text, script) {
  const said = script.toLowerCase().replace(/[^a-z0-9\s-]/g, ' ').replace(/-/g, ' ').replace(/\s+/g, ' '); // "fifteen-thirty" is "fifteen thirty"
  const has = words => said.includes(words.replace(/-/g, ' ')) || said.includes(bare(words).replace(/-/g, ' '));
  const missing = [];
  for (const m of text.matchAll(/\b(\d{1,2})[:.](\d{2})\b|\b(\d[\d,]*)(st|nd|rd|th)?\b/g)) { // "5:30" and "5.30" are clock times
    if (m[1]) {
      const [h, min] = [+m[1] % 12 || 12, +m[2]];
      const minuteSaid = !min || has(under100(min)) || (min === 30 && said.includes('half')) || ([15, 45].includes(min) && said.includes('quarter'));
      if (!has(under100(h)) && !has(under100((h % 12) + 1)) || !minuteSaid) missing.push(m[0]);
      continue;
    }
    const n = +m[3].replace(/,/g, '');
    const slash = text[m.index - 1] === '/' || text[m.index + m[0].length] === '/'; // "A/505" is "A Company of the Five Hundred and Fifth"
    if (/^\d{3,4}$/.test(m[3])) { // three or four figures said in pairs: a year ("seventeen seventy-five"), a 24-hour time ("fifteen thirty", "twenty hundred"), a hill or a regiment ("eleven ninety-one", "nine seventy-four", "five oh first")
      const [hi, lo] = [Math.floor(n / 100), n % 100], low = lo ? (lo < 10 ? `oh ${ONES[lo]}` : under100(lo)) : 'hundred', pair = `${hi ? under100(hi) : ''} ${low}`.trim();
      if (has(m[4] ? ordinal(pair) : pair) || (slash && has(ordinal(pair)))) continue;
    }
    if (m[3].length === 4 && n > 1700 && n < 2000 && said.includes(m[3])) continue; // a year in digits
    // A day of the month ("9 August", "December 29") is said as an ordinal: "the ninth of August".
    const day = n >= 1 && n <= 31 && (MONTH_AFTER.test(text.slice(m.index + m[0].length)) || MONTH_BEFORE.test(text.slice(0, m.index)));
    const ok = said.includes(m[3].replace(/,/g, '')) || said.includes(m[3]) || sayings(n).some(w => has(m[4] ? ordinal(w) : w) || ((day || slash) && has(ordinal(w))));
    if (!ok) missing.push(m[0]);
  }
  return missing;
}

const ROMAN = { I: 1, V: 5, X: 10, L: 50 }; // "V Corps", "LXXXIV Corps"
// "one", "first" and "second" are left out: they are as often "one of the guns", "first light" and "a second time".
const COUNTS = [...ONES.slice(2), ...TENS.slice(2), 'hundred', 'thousand'];
const SPOKEN_NUMBERS = new Set([...COUNTS, ...COUNTS.map(ordinal), 'one', 'first', 'second']); // a capitalised one is a number, not a name
const NUMBER_WORD = new RegExp(`(?<= )(\\d[\\d,]*|(?:${TENS.slice(2).join('|')})-[a-z]+|${[...COUNTS, ...COUNTS.map(ordinal)].filter(w => w !== 'second').join('|')})(?= )`, 'g');

// A brief chapter's script may leave facts out but never add one: every number in `script` is said in `text`.
function numbersAdded(text, script) {
  const plain = s => ` ${s.toLowerCase().replace(/[^a-z0-9\s-]/g, ' ').replace(/\s+/g, ' ')} `;
  const forms = [...plain(text).matchAll(NUMBER_WORD)].map(m => m[1]);
  const digits = text.replace(/\b(\d+)\.(\d+)\b/g, '$1.$2 $1$2') // "8.8 cm" is said "eighty-eight"
    .replace(/\b[IVXL]+\b/g, r => String([...r].reduce((n, c, i) => { const v = ROMAN[c]; return n + (v < (ROMAN[r[i + 1]] ?? 0) ? -v : v); }, 0)));
  for (const m of digits.matchAll(/\b(\d{1,2})[:.](\d{2})\b|\b(\d[\d,]*)(st|nd|rd|th|s)?\b/g)) {
    if (m[1]) { const h = +m[1] % 12 || 12; forms.push(under100(+m[1]), under100(h), under100((h % 12) + 1), under100(+m[2]), under100(60 - +m[2])); continue; }
    const n = +m[3].replace(/,/g, '');
    forms.push(m[3], m[3].replace(/,/g, ''), `${under100(Math.floor(n / 100))} ${under100(n % 100)}`);
    for (const w of sayings(n)) forms.push(w, bare(w), ordinal(w), bare(ordinal(w)), `${w}s`);
  }
  let said = plain(script);
  for (const f of forms.filter(Boolean).sort((a, b) => b.length - a.length)) said = said.replace(new RegExp(`(?<= )${f.replace(/ /g, '\\s+')}(?= )`, 'g'), ' ');
  return [...said.matchAll(NUMBER_WORD)].map(m => m[1]);
}

const SLANG = new Set(['Boche', 'Hun', 'Huns', 'Jerry', 'Jerries', 'Kraut', 'Krauts', 'Yank', 'Yanks', 'Tommy', 'Tommies']); // quoted in a source, never said

const SAID_AS = [[/\bSaint\b/g, 'St'], [/\bLieutenant\b/g, 'Lt'], [/\bSergeant\b/g, 'Sgt'], [/\bCaptain\b/g, 'Capt'], [/\bBrigadier\b/g, 'Brig'],
  [/\bGeneral\b/g, 'Gen'], [/\bMajor\b/g, 'Maj'], [/\bColonel\b/g, 'Col'], [/\bUnited States\b/g, 'U.S'], [/\bPrivate\b/g, 'Pte'], [/\bDoctor\b/g, 'Dr'],
  [/\bNumber\b/g, 'No'], [/\bLight\b/g, 'Lgt'], [/\bInfantry\b/g, 'Infy'],
  [/\bSainte\b/g, 'Ste'], [/\bCompany\b/g, 'Coy'], [/\bBattalion\b/g, 'Bn'], [/\bHeadquarters\b/g, 'HQ'], [/\bFlight\b/g, 'Flt'], [/\bCorporal\b/g, 'Cpl']]; // a title or unit spelt out for the ear

// A capitalised name in `text`, not opening a sentence, is in `script`, its titles spelt out or not. Names that run together in `text` ("On Bunker
// Hill Putnam tries") count as said when each word of them is.
function namesMissing(text, script, numbers = new Set()) {
  const names = new Set();
  for (const m of text.matchAll(/(?<![.;:!?]\s|^|['‘"“])\b([A-Z][a-z]+(?:['’][a-z]+)*(?:\s[A-Z][a-z]+(?:['’][a-z]+)*)*)/g)) names.add(m[1].replace(/['’]s$/, ''));
  const short = s => SAID_AS.reduce((x, [word, abbr]) => x.replace(word, abbr), s).replace(/\.(?=\S)/g, ''), said = short(script); // "U.S" is "US"
  return [...names].map(n => n.split(' ').filter(w => !numbers.has(w.toLowerCase().replace(/['’]s$/, '').replace(/-.*/, ''))).join(' ')).filter(Boolean)
    .filter(n => !SLANG.has(n) && !said.includes(short(n)) && !short(n).split(' ').every(w => said.includes(w)));
}

export function spokenHash(...parts) { // as tools/narrate.py names a chapter's file
  return createHash('sha256').update(parts.join('\n')).digest('hex').slice(0, 16);
}

export function checkNarration(dir, raw, war) {
  const problems = [];
  for (const ev of raw.events ?? []) {
    if (!ev.narration) continue;
    if (ev.brief) {
      for (const n of numbersAdded(ev.text, ev.narration)) problems.push(`"${ev.title}": the brief narration says ${n}, which the text does not`);
      const titled = ev.text.replace(/\b[A-Z]{3,}\b/g, w => w[0] + w.slice(1).toLowerCase()); // "CANTIGNY" in a quoted journal
      for (const n of namesMissing(ev.narration, titled, SPOKEN_NUMBERS)) problems.push(`"${ev.title}": the brief narration names ${n}, which the text does not`);
      continue;
    }
    for (const n of numbersMissing(ev.text, ev.narration)) problems.push(`"${ev.title}": the narration does not say ${n}`);
    for (const n of namesMissing(ev.text, ev.narration)) problems.push(`"${ev.title}": the narration does not name ${n}`);
  }
  if (!existsSync(`${dir}/audio/manifest.json`)) return problems; // not narrated yet
  const config = JSON.parse(readFileSync('narration.json', 'utf8'));
  const voice = Object.values(config.voices).find(v => v.wars.includes(war));
  const manifest = JSON.parse(readFileSync(`${dir}/audio/manifest.json`, 'utf8'));
  if (!voice) return [...problems, `no voice in narration.json reads the ${war}`];
  if (manifest.chapters.length !== raw.events.length) problems.push(`audio/manifest.json lists ${manifest.chapters.length} chapters, the battle has ${raw.events.length}`);
  raw.events.forEach((ev, i) => {
    const line = manifest.chapters[i];
    const want = `${spokenHash(config.speechModel, voice.voiceId, voice.filter ?? '', config.encoding.version, ev.narration || ev.text)}.m4a`;
    if (!line) return;
    if (line.file !== want) problems.push(`"${ev.title}": its audio is for an older script, voice or encoding (run tools/narrate.py)`);
    else if (!existsSync(`${dir}/audio/${line.file}`)) problems.push(`"${ev.title}": audio/${line.file} is missing`);
  });
  return problems;
}
