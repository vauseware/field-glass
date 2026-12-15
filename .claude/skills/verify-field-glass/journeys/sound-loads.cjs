// A battle fetches and credits only the takes it can play. In a battle with scripted sounds (ADR-0038) the chance
// events of guns, ships and small arms are silent, so the only gun, ship and small-arms takes it may fetch are the ones
// its cues name. The held layers, aircraft and big explosions still follow the map, so their pools load whole.
// Reads the fetches off the network and the lines off the Sources dialog, and saves a still of the dialog per battle.
// Run: bash fg.sh drive <dir> journeys/sound-loads.cjs [battle ids] [tag]
const puppeteer = require('puppeteer-core');
const [exe, base, dir, ...rest] = process.argv.slice(2);
const ok = (c, m) => console.log(`${c ? 'PASS' : 'FAIL'} ${m}`);
const wait = ms => new Promise(r => setTimeout(r, ms));
const json = async path => (await fetch(base + path)).json();
const ERAS = { 'American Revolutionary War': 'flintlock', 'War of 1812': 'flintlock', 'Civil War': 'percussion', 'World War I': 'great-war', 'World War II': 'ww2' };
const FOLLOWS_MAP = new Set(['air', 'blast', 'hooves', 'transport', 'field']); // the cues of the layers a scripted battle still plays by chance or holds

(async () => {
  const br = await puppeteer.launch({ executablePath: exe, headless: 'shell', args: ['--no-sandbox', '--autoplay-policy=no-user-gesture-required'] });
  const p = await br.newPage(); await p.setViewport({ width: 1536, height: 830 });
  const errs = []; p.on('pageerror', e => errs.push(e.message));
  const fetched = [];
  p.on('response', r => { const m = r.url().match(/\/sounds\/([^/]+\/[^/?]+\.m4a)/); if (m && r.ok()) fetched.push({ key: m[1], bytes: Number(r.headers()['content-length']) || 0 }); });
  const index = await json('battles/index.json'), common = await json('sounds/common/manifest.json');
  const known = rest.filter(a => index.some(e => e.id === a)), tag = rest.find(a => !known.includes(a)) ?? ''; // a word that is no battle tags the stills
  const ids = known.length ? known : ['lexington-concord', 'belleau-wood', 'omaha-beach'];

  for (const id of ids) {
    const b = await json(`battles/${id}/battle.json`), era = ERAS[index.find(e => e.id === id).war];
    const takes = new Map([...common.map(m => [`common/${m.file}`, m]), ...(await json(`sounds/${era}/manifest.json`)).map(m => [`${era}/${m.file}`, m])]);
    const cued = new Set(b.events.flatMap(e => (e.cues ?? []).map(c => c.take).filter(Boolean)));
    const canSound = key => cued.has(key) || FOLLOWS_MAP.has(takes.get(key)?.cue);

    fetched.length = 0;
    await p.goto('about:blank');
    await p.goto(`${base}?x#${id}@${b.start.replace(' ', 'T')}`, { waitUntil: 'domcontentloaded', timeout: 60000 });
    await p.waitForFunction(() => document.querySelector('#splash').hidden && document.querySelector('#title').textContent !== 'Loading…' && window.fg, { timeout: 90000 });

    await p.click('#src-btn');
    const lines = await p.$$eval('#src-sound-list li', l => l.map(li => li.textContent));
    await p.$eval('#src-sounds', s => s.scrollIntoView());
    await p.screenshot({ path: `${dir}/sound-loads-${id}${tag ? `-${tag}` : ''}.png` });
    const twice = lines.filter((t, i) => lines.indexOf(t) !== i);
    ok(!twice.length, `${id}: Sources lists no sound line twice (${lines.length} lines${twice.length ? `; twice: ${twice.join(' | ')}` : ''})`);
    // A line names its take's title and author. It is owed only when a take with both can sound in this battle.
    const owed = t => [...takes].some(([key, m]) => m.title && t.startsWith(`${m.title} by ${m.author}`) && canSound(key));
    const unheard = lines.filter(t => !owed(t));
    ok(!unheard.length, `${id}: every sound line in Sources is for a take the battle can play (${unheard.length} of ${lines.length} are not${unheard.length ? `, the first: ${unheard[0]}` : ''})`);
    await p.keyboard.press('Escape');

    await p.click('#play');
    await p.waitForFunction(() => fg.sound()?.loaded > 0, { timeout: 30000 }).catch(() => {});
    for (let n = -1; n !== fetched.length;) { n = fetched.length; await wait(1500); } // until no new take has come for 1.5 s
    const silent = fetched.filter(f => !canSound(f.key)), kb = l => Math.round(l.reduce((s, f) => s + f.bytes, 0) / 1024);
    const copies = fetched.filter((f, i) => fetched.findIndex(g => g.key === f.key) !== i);
    ok(fetched.length > 0 && !copies.length, `${id}: Play fetches each take once (${fetched.length} takes, ${kb(fetched)} KB)`);
    ok(!silent.length, `${id}: every take fetched can sound (${silent.length} takes, ${kb(silent)} KB, are for the silent chance layers${silent.length ? `: ${silent.map(f => f.key).join(', ')}` : ''})`);
  }
  ok(!errs.length, `no page errors (${errs.join('; ')})`);
  await br.close();
})();
