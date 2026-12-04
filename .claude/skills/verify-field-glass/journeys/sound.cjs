// Battle sound, the overhead mix (docs/specs/battle-sound.md): silent until Play, all five layers (aircraft, artillery,
// naval guns and salvos, big explosions for mines and air-strike bombs, and massed small arms), exact aircraft matching
// (Ju 87, P-47), American guns by calibre and German guns from their own stand-in takes, sources panned and muffled for the
// observer's height, Sources dialog credits every playable CC BY take, nothing while paused, the speaker and `m`, a mute
// that survives a reload, and the battle ducking under narration. Reads what played through fg.sound(), webdriver only.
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
    await p.goto('about:blank');
    await p.goto(`${base}${hash}`, { waitUntil: 'domcontentloaded', timeout: 60000 });
    await p.waitForFunction(() => document.querySelector('#splash').hidden && document.querySelector('#title').textContent !== 'Loading…' && window.fg, { timeout: 90000 });
  };
  const srcText = () => p.evaluate(() => [...document.querySelectorAll('#src-sound-list li')].map(li => li.textContent));

  // 1. Sidi Bou Zid: aircraft (Ju 87), artillery by calibre (US) and the German field and tank guns, bombs under strikes, Sources credits, pause & mute
  await open('#sidi-bou-zid@1943-02-14T09:50');
  let s = await snd();
  ok(s && s.state === 'none' && !s.log.length, `before Play there is no audio context (${s?.state})`);
  const sbzCredits = await srcText();
  ok(sbzCredits.some(t => t.includes('Simon Aschenbrenner') && t.includes('CC BY 3.0')) &&
     sbzCredits.some(t => t.includes('YleArkisto') && t.includes('CC BY 4.0')) &&
     sbzCredits.some(t => t.includes('Lubini') && t.includes('CC BY 4.0')),
     `Sources credits Sidi Bou Zid's playable CC BY takes (${sbzCredits.length} lines)`);
  await p.click('#play');
  await p.waitForFunction(() => fg.sound().loaded > 0, { timeout: 30000 }).catch(() => {});
  await p.waitForFunction(() => { const d = fg.sound(); return d.log.some(e => e.layer === 'air') && d.log.some(e => e.layer === 'blasts'); }, { timeout: 60000 }).catch(() => {});
  await wait(8000);
  s = await snd();
  const air = s.log.filter(e => e.layer === 'air'), guns = s.log.filter(e => e.layer === 'guns'), blasts = s.log.filter(e => e.layer === 'blasts');
  ok(s.state === 'running' && s.loaded > 0, `Play starts the context and loads the takes (${s.state}, ${s.loaded} takes)`);
  ok(air.length && air.every(e => e.take === 'air-3.m4a'), `the Stukas are heard as the Ju 87 and nothing else (${[...new Set(air.map(e => e.take))].join(', ') || 'none'})`);
  const usGuns = ['gun-2.m4a', 'gun-4.m4a', 'gun-6.m4a'], deGuns = Array.from({ length: 13 }, (_, i) => `gun-${i + 7}.m4a`); // DE4 field 7-13, DE6 tank 14-19
  ok(guns.length && guns.every(e => usGuns.includes(e.take) || deGuns.includes(e.take)), `the guns and tanks are heard from their own kit's takes (${[...new Set(guns.map(e => e.take))].join(', ') || 'none'})`);
  ok(guns.some(e => usGuns.includes(e.take)), `the American guns are heard by calibre (${[...new Set(guns.filter(e => usGuns.includes(e.take)).map(e => e.take))].join(', ') || 'none'})`);
  ok(guns.some(e => deGuns.includes(e.take)), `the German guns play their stand-in takes (${[...new Set(guns.filter(e => deGuns.includes(e.take)).map(e => e.take))].join(', ') || 'none'})`);
  ok(blasts.length && blasts.every(e => /^blast-[1-4]\.m4a$/.test(e.take)), `bombs under the Stukas play common blast takes (${[...new Set(blasts.map(e => e.take))].join(', ') || 'none'})`);
  ok(!s.gaps.some(g => /^gun de/.test(g)), `no German gun is left silent (${s.gaps.join('; ') || 'no gaps'})`);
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

  // 2. Omaha Beach: US destroyers firing naval guns (ship units) + massed small arms
  await open('#omaha-beach@08:05');
  await p.click('#play');
  await p.waitForFunction(() => { const d = fg.sound(); return d.log.some(e => e.layer === 'naval') && d.log.some(e => e.layer === 'arms'); }, { timeout: 45000 }).catch(() => {});
  s = await snd();
  const omahaNaval = s.log.filter(e => e.layer === 'naval'), omahaArms = s.log.filter(e => e.layer === 'arms');
  ok(omahaNaval.length && omahaNaval.every(e => ['heavy-3.m4a', 'heavy-4.m4a'].includes(e.take)), `Omaha destroyers fire the US naval guns (${[...new Set(omahaNaval.map(e => e.take))].join(', ') || 'none'})`);
  ok(omahaArms.length && omahaArms.every(e => ['volley-2.m4a', 'volley-3.m4a', 'volley-7.m4a', 'mg-3.m4a', 'mg-4.m4a', 'mg-5.m4a'].includes(e.take)),
     `Omaha infantry plays massed/MG takes and never parked single rifle shots (${[...new Set(omahaArms.map(e => e.take))].join(', ') || 'none'})`);

  // 3. Tarawa: naval gunfire salvos via fieldglass:cue + Sources credits
  await open('#tarawa@1943-11-20T06:10');
  const tarawaCredits = await srcText();
  ok(tarawaCredits.some(t => t.includes('juskiddink') && t.includes('CC BY 4.0')), `Tarawa Sources credits shell-burst CC BY takes (${tarawaCredits.length} lines)`);
  await p.click('#play');
  await p.waitForFunction(() => fg.sound().log.some(e => e.layer === 'naval' && /^heavy-[12]\.m4a$/.test(e.take)), { timeout: 30000 }).catch(() => {});
  s = await snd();
  const salvos = s.log.filter(e => e.layer === 'naval' && /^heavy-[12]\.m4a$/.test(e.take));
  ok(salvos.length > 0, `Tarawa naval gunfire salvos play shell-burst takes via fieldglass:cue (${[...new Set(salvos.map(e => e.take))].join(', ') || 'none'})`);

  // 4. Somme: Hawthorn Ridge mine detonation at 07:20
  await open('#somme@1916-07-01T07:19:50');
  await p.click('#play');
  await p.waitForFunction(() => fg.sound().log.some(e => e.layer === 'blasts'), { timeout: 30000 }).catch(() => {});
  s = await snd();
  const mineBlasts = s.log.filter(e => e.layer === 'blasts');
  ok(mineBlasts.length > 0 && mineBlasts.every(e => /^blast-[1-4]\.m4a$/.test(e.take)), `Somme Hawthorn Ridge mine triggers common blast takes at 07:20 (${[...new Set(mineBlasts.map(e => e.take))].join(', ') || 'none'})`);

  // 5. Bastogne: named P-47 strike on Marvie
  await open('#bastogne@1944-12-24T13:40');
  await p.click('#play');
  await p.waitForFunction(() => fg.sound().log.some(e => e.layer === 'air'), { timeout: 30000 }).catch(() => {});
  s = await snd();
  const p47 = s.log.filter(e => e.layer === 'air');
  ok(p47.length > 0 && p47.every(e => ['air-6.m4a', 'air-7.m4a'].includes(e.take)), `Bastogne P-47s play P-47 takes and nothing else (${[...new Set(p47.map(e => e.take))].join(', ') || 'none'})`);

  // 6. Cowpens: black-powder massed small arms
  await open('#cowpens@07:28');
  await p.click('#play');
  await p.waitForFunction(() => fg.sound().log.some(e => e.layer === 'arms'), { timeout: 30000 }).catch(() => {});
  s = await snd();
  const musket = s.log.filter(e => e.layer === 'arms');
  ok(musket.length > 0 && musket.every(e => ['volley-1.m4a', 'volley-2.m4a'].includes(e.take)), `Cowpens infantry plays massed musket volleys only (${[...new Set(musket.map(e => e.take))].join(', ') || 'none'})`);

  // 7. Fort Fisher: narration ducking
  await open('#fort-fisher');
  await p.click('#play');
  await p.waitForFunction(() => fg.sound().duck !== null && fg.sound().duck < 0.3, { timeout: 90000 }).catch(() => {});
  const d = await snd();
  ok(d.duck !== null && d.duck < 0.3, `the battle ducks while the narrator reads (duck gain ${d.duck?.toFixed(3)})`);
  ok(!errs.length, `no page errors${errs.length ? ': ' + errs.join(' | ') : ''}`);
  await br.close();
})().catch(e => { console.log('FAIL ' + e.message); process.exit(1); });
