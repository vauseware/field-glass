// Battle sound, the overhead mix (docs/specs/battle-sound.md): silent until Play, the Stukas over Sidi Bou Zid heard as a
// Ju 87 and nothing else, the American guns by calibre and the German guns silent (no recording yet), sources panned and
// muffled for the observer's height, nothing while paused, the speaker and `m`, a mute that survives a reload, and the
// battle ducking under narration. Reads what played through fg.sound(), webdriver only.
// Run: bash fg.sh drive <dir> journeys/sound.cjs
const puppeteer = require('puppeteer-core');
const [exe, base, dir] = process.argv.slice(2);
const ok = (c, m) => console.log(`${c ? 'PASS' : 'FAIL'} ${m}`);
const wait = ms => new Promise(r => setTimeout(r, ms));

(async () => {
  const br = await puppeteer.launch({ executablePath: exe, headless: 'shell', args: ['--no-sandbox', '--autoplay-policy=no-user-gesture-required'] });
  const p = await br.newPage(); await p.setViewport({ width: 1536, height: 830 });
  const errs = []; p.on('pageerror', e => errs.push(e.message));
  const snd = () => p.evaluate(() => fg.sound());
  const open = async hash => {
    await p.goto(`${base}${hash}`, { waitUntil: 'networkidle0' });
    await p.waitForFunction(() => document.querySelector('#splash').hidden && document.querySelector('#title').textContent !== 'Loading…' && window.fg, { timeout: 60000 });
  };

  await open('#sidi-bou-zid@1943-02-14T09:50');
  let s = await snd();
  ok(s && s.state === 'none' && !s.log.length, `before Play there is no audio context (${s?.state})`);
  await p.click('#play');
  await p.waitForFunction(() => fg.sound().loaded > 0, { timeout: 30000 }).catch(() => {});
  await p.waitForFunction(() => fg.sound().log.some(e => e.layer === 'air'), { timeout: 60000 }).catch(() => {});
  await wait(8000);
  s = await snd();
  const air = s.log.filter(e => e.layer === 'air'), guns = s.log.filter(e => e.layer === 'guns');
  ok(s.state === 'running' && s.loaded > 0, `Play starts the context and loads the takes (${s.state}, ${s.loaded} takes)`);
  ok(air.length && air.every(e => e.take === 'air-3.m4a'), `the Stukas are heard as the Ju 87 and nothing else (${[...new Set(air.map(e => e.take))].join(', ') || 'none'})`);
  ok(guns.length && guns.every(e => ['gun-2.m4a', 'gun-4.m4a', 'gun-6.m4a'].includes(e.take)), `the American guns and tanks are heard by calibre (${[...new Set(guns.map(e => e.take))].join(', ') || 'none'})`);
  ok(s.gaps.some(g => /^gun de/.test(g)), `the German guns are silent, with no recording yet (${s.gaps.join('; ')})`);
  ok(s.log.every(e => Math.abs(e.pan) <= 0.8 && e.cutoff >= 450 && e.cutoff <= 9000), `every source is panned and muffled for the observer's height (cutoffs ${[...new Set(s.log.map(e => e.cutoff))].join(', ')} Hz)`);
  const g = guns.map(e => e.rate);
  ok(new Set(g).size === g.length, 'no two gun shots share a rate: each is varied');
  await p.screenshot({ path: `${dir}/sound-sidi-bou-zid.png` });

  await p.click('#play'); await wait(500); const n0 = (await snd()).log.length; await wait(3000); const paused = await snd();
  ok(paused.log.length === n0 && paused.battle < 0.05, `paused, nothing new plays and the battle bus is down (${paused.log.length - n0} plays, bus ${paused.battle.toFixed(3)})`);
  await p.click('#play');
  const before = (await snd()).master;
  await p.evaluate(() => document.activeElement?.blur()); await p.keyboard.press('m'); await wait(600);
  const muted = await snd(), pressed = await p.$eval('#sound-btn', b => b.getAttribute('aria-pressed'));
  ok(before > 0.1 && muted.master < 0.01 && pressed === 'true', `m mutes: master ${before.toFixed(2)} to ${muted.master.toFixed(3)}, speaker pressed`);
  await open('#sidi-bou-zid@1943-02-14T09:50');
  ok(await p.$eval('#sound-btn', b => b.getAttribute('aria-pressed')) === 'true', 'the mute survives a reload');
  await p.click('#sound-btn');
  const bar = await p.evaluate(() => { const b = document.querySelector('#bar').getBoundingClientRect(), s = document.querySelector('#sound-btn').getBoundingClientRect(); return { h: b.height, inside: s.top >= b.top && s.bottom <= b.bottom && s.width >= 44 }; });
  ok(bar.inside && bar.h < 80, `the speaker sits in the bar, which does not wrap (bar ${bar.h} px tall)`);

  await open('#fort-fisher');
  await p.click('#play');
  await p.waitForFunction(() => fg.sound().duck !== null && fg.sound().duck < 0.3, { timeout: 90000 }).catch(() => {});
  const d = await snd();
  ok(d.duck !== null && d.duck < 0.3, `the battle ducks while the narrator reads (duck gain ${d.duck?.toFixed(3)})`);
  ok(!errs.length, `no page errors${errs.length ? ': ' + errs.join(' | ') : ''}`);
  await br.close();
})().catch(e => { console.log('FAIL ' + e.message); process.exit(1); });
