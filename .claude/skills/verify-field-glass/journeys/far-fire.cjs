// The black-powder wars have a far rumble (ADR-0044): on the real page, with ?sound, Lexington and Concord plays its
// Menotomy chapter, where the map shows fighting the whole time, and the far rumble sounds under it. The march from
// Lechmere Point, where nothing fires, has none. The journey serves the flintlock manifest with one `field` take
// added (a flintlock volley stands in for a far-fire recording), so it passes whatever `field` takes the library has.
// Run: bash fg.sh drive <dir> journeys/far-fire.cjs
const puppeteer = require('puppeteer-core');
const fs = require('fs'), path = require('path');
const [exe, base, dir] = process.argv.slice(2);
const ID = 'lexington-concord', FIGHT = 16, QUIET = 1; // Menotomy, and the march from Lechmere Point, by index
const ok = (c, m) => console.log(`${c ? 'PASS' : 'FAIL'} ${m}`);
const repo = path.resolve(__dirname, '../../../..');

(async () => {
  const lib = JSON.parse(fs.readFileSync(path.join(repo, 'sounds/flintlock/manifest.json'), 'utf8'));
  const stand = lib.find(m => m.cue === 'volley' && m.file && !m.parked);
  const take = 'far-fire-test.m4a';
  lib.push({ ...stand, cue: 'field', file: take });
  const pool = new Set(lib.filter(m => m.cue === 'field' && m.file && !m.parked).map(m => m.file));
  const br = await puppeteer.launch({ executablePath: exe, headless: 'shell', args: ['--no-sandbox', '--autoplay-policy=no-user-gesture-required'] });
  const p = await br.newPage(); await p.setViewport({ width: 1440, height: 900 });
  const errs = []; p.on('pageerror', e => errs.push(e.message));
  await p.setRequestInterception(true);
  p.on('request', r => {
    const u = r.url();
    if (u.endsWith('sounds/flintlock/manifest.json')) return r.respond({ status: 200, contentType: 'application/json', body: JSON.stringify(lib) });
    if (u.endsWith(`sounds/flintlock/${take}`)) return r.respond({ status: 200, contentType: 'audio/mp4', body: fs.readFileSync(path.join(repo, 'sounds/flintlock', stand.file)) });
    r.continue();
  });
  await p.goto(`${base}?sound#${ID}`, { waitUntil: 'networkidle0', timeout: 60000 });
  await p.waitForFunction(() => window.fg && document.querySelector('#title').textContent !== 'Loading…', { timeout: 60000 });
  await p.click('#play'); await p.waitForFunction(() => document.querySelector('#opening').hidden, { timeout: 30000 });
  await p.waitForFunction(() => fg.sound()?.loaded > 0, { timeout: 30000 });

  // Play a chapter for `secs` seconds of its narration, and sample every 250 ms whether the rumble is held.
  const hear = async (k, secs) => {
    await p.evaluate(k => { document.querySelector('#top').classList.add('open'); document.querySelectorAll('#chapter-list .ch')[k].querySelector('button').click(); }, k);
    await p.waitForFunction(k => fg.state().voice === k && fg.state().speaking, { timeout: 15000, polling: 50 }, k);
    return p.evaluate(async secs => {
      const from = fg.sound().log.length, out = [];
      for (let i = 0; i < secs * 4; i++) { out.push(fg.sound().held.includes('rumble')); await new Promise(r => setTimeout(r, 250)); }
      return { share: out.filter(Boolean).length / out.length, plays: fg.sound().log.slice(from).filter(e => e.layer === 'rumble') };
    }, secs);
  };
  const fight = await hear(FIGHT, 15);
  await p.screenshot({ path: `${dir}/far-fire.png` });
  const quiet = await hear(QUIET, 8);
  for (const e of fight.plays) console.log(`INFO rumble ${e.take} cutoff ${e.cutoff} pan ${e.pan} (each voice starts at gain 0 and rises to the rumble's level)`);

  ok(fight.plays.length > 0 && fight.plays.every(e => pool.has(e.take)), `Menotomy: the far rumble plays the flintlock field takes (${fight.plays.map(e => e.take).join(', ')})`);
  ok(fight.share > 0.6, `Menotomy: the rumble is held for ${Math.round(100 * fight.share)}% of 15 s of fighting`);
  ok(fight.plays.every(e => e.cutoff === 700 && e.pan === 0), 'it is dark (700 Hz) and centred, as the World Wars\' rumble is');
  ok(quiet.plays.length === 0, `the march from Lechmere Point, with nothing firing, starts no rumble (${quiet.plays.length} plays)`);
  ok(errs.length === 0, `no page errors${errs.length ? `: ${errs.join(' | ')}` : ''}`);
  await br.close();
})().catch(e => { console.log(`FAIL ${e.stack}`); process.exit(1); });
