// Battle sound, the overhead mix (docs/specs/battle-sound.md): silent until Play, all eight layers (aircraft, artillery,
// naval guns and salvos, big explosions for mines and air-strike bombs, massed small arms, and the held layers of
// ADR-0027: cavalry at the gallop, airborne transports and the far rumble), exact aircraft matching
// (Ju 87, P-47), American guns by calibre and German guns from their own stand-in takes, sources panned and muffled for the
// observer's height, Sources dialog credits every playable CC BY take, nothing while paused, the speaker and `m`, a mute
// that survives a reload, and the battle ducking under narration. Reads what played through fg.sound(), webdriver only.
// The mix is sparse and its events are chance (ADR-0029), so a short listen can hear nothing. The journey turns the
// mixer's budget up and its gaps down, and sets every rate to 1 (the ?mixer setting `fieldglass.mix`, kept in the
// browser), so every layer that may sound does. Then it waits for each sound it checks, not for a fixed time. The checks
// are about which takes play, never how often.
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
    await p.goto(`${base}${hash.startsWith('#') ? '?sound' : ''}${hash}`, { waitUntil: 'domcontentloaded', timeout: 60000 }); // ?sound: battle sound is held off without it
    await p.waitForFunction(() => document.querySelector('#splash').hidden && document.querySelector('#title').textContent !== 'Loading…' && window.fg, { timeout: 90000 });
  };
  // The take lists come from the manifests, so a new export or a parked take does not break the journey.
  let lib = null;
  const DENSE = { budget: 8, gapGuns: 0.5, gapNaval: 0.5, gapArms: 0.5, gapBlasts: 0.5, rateGuns: 1, rateNaval: 1, rateArms: 1, rateBlasts: 1 };
  const takes = (era, keep) => lib[era].filter(m => m.file && !m.parked && keep(m)).map(m => m.file);
  const srcText = () => p.evaluate(() => [...document.querySelectorAll('#src-sound-list li')].map(li => li.textContent));

  // 0. Battle sound is on by default, with no flag in the address: its controls work, and m turns it off and on.
  await open('?x#sidi-bou-zid@1943-02-14T09:50');
  await p.click('#play'); await wait(1500);
  const on = await p.evaluate(() => ({ s: !!fg.sound(), dis: ['#sound-btn', '#sound-on', '#vol-sound'].map(q => document.querySelector(q).disabled), on: document.querySelector('#sound-on').checked, label: document.querySelector('#sound-btn').getAttribute('aria-label') }));
  ok(on.s && !on.dis.some(Boolean) && on.on && on.label === 'Mute', `on by default: sound after Play (${on.s}), speaker, switch and slider enabled (disabled: ${on.dis.join(', ')}), switch on, speaker "${on.label}"`);
  await p.evaluate(() => document.activeElement?.blur()); await p.keyboard.press('m'); await wait(200);
  const offByM = await p.evaluate(() => [document.querySelector('#sound-on').checked, document.querySelector('#sound-btn').getAttribute('aria-label')]);
  await p.keyboard.press('m'); await wait(200);
  const onByM = await p.evaluate(() => [document.querySelector('#sound-on').checked, document.querySelector('#sound-btn').getAttribute('aria-label')]);
  ok(!offByM[0] && offByM[1] === 'Unmute' && onByM[0] && onByM[1] === 'Mute', `m turns it off and on again (${offByM.join(' ')} / ${onByM.join(' ')})`);
  await p.evaluate(m => localStorage.setItem('fieldglass.mix', JSON.stringify(m)), DENSE); // read as each page loads

  // 1. Sidi Bou Zid: aircraft (Ju 87), artillery by calibre (US) and the German field and tank guns, bombs under strikes, Sources credits, pause & mute
  await open('?sound&theme=ww2#sidi-bou-zid@1943-02-14T09:50');
  lib = await p.evaluate(async () => Object.fromEntries(await Promise.all(['common', 'flintlock', 'ww2'].map(async d => [d, await (await fetch(`sounds/${d}/manifest.json`)).json()]))));
  let s = await snd();
  ok(s && s.state === 'none' && !s.log.length, `before Play there is no audio context (${s?.state})`);
  const sbzCredits = await srcText();
  ok(sbzCredits.length > 0 && sbzCredits.every(t => /CC BY/.test(t)) && sbzCredits.some(t => t.includes('YleArkisto') && t.includes('CC BY 4.0')),
     `Sources credits Sidi Bou Zid's playable CC BY takes (${sbzCredits.length} lines)`);
  await p.click('#play');
  await p.waitForFunction(() => fg.sound().loaded > 0, { timeout: 30000 }).catch(() => {});
  const usGuns = takes('ww2', m => m.cue === 'gun' && m.kit === 'us'), deGuns = takes('ww2', m => m.cue === 'gun' && m.kit === 'de');
  // The German guns fire from the start; the American guns come in as the clock nears 10:30. Ten shots at least, for
  // the rate check. The Stukas strike from 10:00 to 11:00 and again from 11:25.
  await p.waitForFunction((us, de) => { const l = fg.sound().log, g = l.filter(e => e.layer === 'guns');
    return l.some(e => e.layer === 'air') && l.some(e => e.layer === 'blasts') && g.some(e => us.includes(e.take)) && g.some(e => de.includes(e.take)) && g.length >= 10; },
    { timeout: 90000, polling: 500 }, usGuns, deGuns).catch(() => {});
  s = await snd();
  const air = s.log.filter(e => e.layer === 'air'), guns = s.log.filter(e => e.layer === 'guns'), blasts = s.log.filter(e => e.layer === 'blasts');
  ok(s.state === 'running' && s.loaded > 0, `Play starts the context and loads the takes (${s.state}, ${s.loaded} takes)`);
  const ju87 = takes('ww2', m => m.cue === 'air' && m.aircraft === 'Ju 87');
  ok(air.length && air.every(e => ju87.includes(e.take)), `the Stukas are heard as the Ju 87 and nothing else (${[...new Set(air.map(e => e.take))].join(', ') || 'none'})`);
  ok(guns.length && guns.every(e => usGuns.includes(e.take) || deGuns.includes(e.take)), `the guns and tanks are heard from their own kit's takes (${[...new Set(guns.map(e => e.take))].join(', ') || 'none'})`);
  ok(guns.some(e => usGuns.includes(e.take)), `the American guns are heard by calibre (${[...new Set(guns.filter(e => usGuns.includes(e.take)).map(e => e.take))].join(', ') || 'none'})`);
  ok(guns.some(e => deGuns.includes(e.take)), `the German guns play their stand-in takes (${[...new Set(guns.filter(e => deGuns.includes(e.take)).map(e => e.take))].join(', ') || 'none'})`);
  const blastTakes = takes('common', m => m.cue === 'blast');
  ok(blasts.length && blasts.every(e => blastTakes.includes(e.take)), `bombs under the Stukas play common blast takes (${[...new Set(blasts.map(e => e.take))].join(', ') || 'none'})`);
  ok(!s.gaps.some(g => /^gun de/.test(g)), `no German gun is left silent (${s.gaps.join('; ') || 'no gaps'})`);
  ok(s.log.every(e => Math.abs(e.pan) <= 0.8 && e.cutoff >= 450 && e.cutoff <= 9000), `every source is panned and muffled for the observer's height (cutoffs ${[...new Set(s.log.map(e => e.cutoff))].join(', ')} Hz)`);
  // Each shot's rate is 1 ± 0.05 at four places: 1000 values, so in ten or more shots two may share one by chance. Each
  // shot is pitched afresh when the rates spread across the range and nearly all differ.
  const g = guns.slice(0, 40).map(e => e.rate), spread = g.length ? Math.max(...g) - Math.min(...g) : 0, distinct = new Set(g).size;
  ok(g.length >= 10 && distinct >= 0.8 * g.length && spread > 0.02 && g.every(r => Math.abs(r - 1) <= 0.0501),
     `each gun shot is pitched afresh: ${distinct} rates in ${g.length} shots, spread ${spread.toFixed(3)}`);
  await p.screenshot({ path: `${dir}/sound-sidi-bou-zid.png` });

  await p.click('#play'); await wait(500); const n0 = (await snd()).log.length; await wait(3000); const paused = await snd();
  ok(paused.log.length === n0 && paused.battle < 0.05, `paused, nothing new plays and the battle bus is down (${paused.log.length - n0} plays, bus ${paused.battle.toFixed(3)})`);
  await p.click('#play');
  const before = (await snd()).master;
  await p.evaluate(() => document.activeElement?.blur()); await p.keyboard.press('m'); await wait(600);
  const muted = await snd(), pressed = await p.$eval('#sound-btn', b => b.getAttribute('aria-pressed'));
  ok(before > 0.1 && muted.master < 0.01 && pressed === 'true', `m mutes: master ${before.toFixed(2)} to ${muted.master.toFixed(3)}, speaker pressed`);
  await open('?sound&theme=ww2#sidi-bou-zid@1943-02-14T09:50');
  ok(await p.$eval('#sound-btn', b => b.getAttribute('aria-pressed')) === 'true', 'the mute survives a reload');
  // The Battle sound switch in Settings is the same setting as the speaker and m.
  const sw = () => p.evaluate(() => ({ on: document.querySelector('#sound-on').checked, pressed: document.querySelector('#sound-btn').getAttribute('aria-pressed') }));
  ok((await sw()).on === false, 'muted, the Battle sound switch in Settings is off');
  await p.click('#play'); await p.click('#settings-btn'); await p.click('label:has(#sound-on)'); await wait(800);
  const swOn = await sw(), swOnSnd = await snd();
  await p.screenshot({ path: `${dir}/sound-switch-on.png` });
  ok(swOn.on && swOn.pressed === 'false' && swOnSnd.master > 0.1, `the switch turns sound on: speaker not pressed, master ${swOnSnd.master.toFixed(2)}`);
  await p.click('label:has(#sound-on)'); await wait(600);
  const swOff = await sw(), swOffSnd = await snd();
  ok(!swOff.on && swOff.pressed === 'true' && swOffSnd.master < 0.01, `the switch turns sound off: speaker pressed, master ${swOffSnd.master.toFixed(3)}`);
  await p.evaluate(() => document.activeElement?.blur()); await p.keyboard.press('m'); await wait(300);
  ok((await sw()).on, 'm turns the switch back on');
  await p.keyboard.press('m'); await p.click('#settings-btn'); await p.click('#play');
  await p.click('#sound-btn');
  const bar = await p.evaluate(() => { const b = document.querySelector('#bar').getBoundingClientRect(), s = document.querySelector('#sound-btn').getBoundingClientRect(); return { h: b.height, inside: s.top >= b.top && s.bottom <= b.bottom && s.width >= 44 }; });
  ok(bar.inside && bar.h < 80, `the speaker sits in the bar, which does not wrap (bar ${bar.h} px tall)`);

  // 2. Omaha Beach: US destroyers firing naval guns (ship units) + massed small arms
  await open('#omaha-beach@08:05');
  await p.click('#play');
  await p.waitForFunction(() => { const d = fg.sound(); return d.log.some(e => e.layer === 'naval') && d.log.some(e => e.layer === 'arms'); }, { timeout: 60000, polling: 500 }).catch(() => {});
  s = await snd();
  const omahaNaval = s.log.filter(e => e.layer === 'naval'), omahaArms = s.log.filter(e => e.layer === 'arms');
  const usNaval = takes('ww2', m => m.cue === 'heavy' && m.kit === 'us' && m.units?.includes('ship'));
  ok(omahaNaval.length && omahaNaval.every(e => usNaval.includes(e.take)), `Omaha destroyers fire the US naval guns (${[...new Set(omahaNaval.map(e => e.take))].join(', ') || 'none'})`);
  const usArms = takes('ww2', m => (m.cue === 'volley' || m.cue === 'mg') && (m.kit === 'us' || m.kit === 'de')); // both sides fire
  ok(omahaArms.length && omahaArms.every(e => usArms.includes(e.take)),
     `Omaha infantry plays massed/MG takes and never parked single rifle shots (${[...new Set(omahaArms.map(e => e.take))].join(', ') || 'none'})`);

  // 3. Tarawa: naval gunfire salvos via fieldglass:cue + Sources credits
  await open('#tarawa@1943-11-20T06:10');
  const tarawaCredits = await srcText();
  ok(!tarawaCredits.some(t => t.includes('juskiddink')), `Tarawa Sources credits no shell-burst take: its salvos are silent while its sounds are scripted (${tarawaCredits.length} lines)`);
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
  ok(mineBlasts.length > 0 && mineBlasts.every(e => blastTakes.includes(e.take)), `Somme Hawthorn Ridge mine triggers common blast takes at 07:20 (${[...new Set(mineBlasts.map(e => e.take))].join(', ') || 'none'})`);

  // 5. Bastogne: named P-47 strike on Marvie
  await open('#bastogne@1944-12-24T13:40');
  await p.click('#play');
  await p.waitForFunction(() => fg.sound().log.some(e => e.layer === 'air'), { timeout: 30000 }).catch(() => {});
  s = await snd();
  const p47 = s.log.filter(e => e.layer === 'air');
  const p47Takes = takes('ww2', m => m.cue === 'air' && m.aircraft === 'P-47');
  ok(p47.length > 0 && p47.every(e => p47Takes.includes(e.take)), `Bastogne P-47s play P-47 takes and nothing else (${[...new Set(p47.map(e => e.take))].join(', ') || 'none'})`);

  // 6. Cowpens: black-powder massed small arms
  await open('#cowpens@07:28');
  await p.click('#play');
  await p.waitForFunction(() => fg.sound().log.some(e => e.layer === 'arms'), { timeout: 30000 }).catch(() => {});
  s = await snd();
  const musket = s.log.filter(e => e.layer === 'arms');
  const muskets = takes('flintlock', m => m.cue === 'volley' || m.cue === 'mg');
  ok(musket.length > 0 && musket.every(e => muskets.includes(e.take)), `Cowpens infantry plays massed musket volleys only (${[...new Set(musket.map(e => e.take))].join(', ') || 'none'})`);

  // The held layers (ADR-0027): the cavalry charge is heard at the gallop.
  await open('#cowpens@07:22');
  await p.click('#play');
  await p.waitForFunction(() => fg.sound().log.some(e => e.layer === 'hooves'), { timeout: 30000 }).catch(() => {});
  s = await snd();
  const gallops = takes('common', m => m.cue === 'hooves'), hoof = s.log.filter(e => e.layer === 'hooves');
  ok(hoof.length > 0 && hoof.every(e => gallops.includes(e.take)) && s.held.some(k => k.startsWith('hooves|')), `Cowpens cavalry charging plays the gallops (${[...new Set(hoof.map(e => e.take))].join(', ') || 'none'})`);
  ok(s.log.filter(e => e.layer === 'rumble').length === 0, 'no far rumble before the World Wars');

  // Sainte-Mère-Église: the 505th's C-47s overhead, one stream for the side, and no transports once the drops are done.
  await open('#sainte-mere-eglise@1944-06-06T01:46');
  await p.click('#play');
  await p.waitForFunction(() => fg.sound().log.some(e => e.layer === 'transport'), { timeout: 30000 }).catch(() => {});
  s = await snd();
  const usTransports = lib.ww2.filter(m => m.cue === 'transport' && m.file && !m.parked && m.kit === 'us').map(m => m.file), tr = s.log.filter(e => e.layer === 'transport');
  ok(tr.length > 0 && tr.every(e => usTransports.includes(e.take)) && s.held.filter(k => k.startsWith('transport|')).length === 1, `the drops' transports are heard as the US C-47 takes, one stream (${[...new Set(tr.map(e => e.take))].join(', ') || 'none'})`);

  // Omaha Beach: the far rumble under fighting on screen.
  await open('#omaha-beach@07:40');
  await p.click('#play');
  await p.waitForFunction(() => fg.sound().log.some(e => e.layer === 'rumble'), { timeout: 30000 }).catch(() => {});
  s = await snd();
  const far = lib.ww2.filter(m => m.cue === 'field' && m.file && !m.parked).map(m => m.file), rb = s.log.filter(e => e.layer === 'rumble');
  ok(rb.length > 0 && rb.every(e => far.includes(e.take) && e.cutoff <= 700), `the far rumble plays distant-gun takes, dark (${[...new Set(rb.map(e => e.take))].join(', ') || 'none'})`);
  await p.click('#play'); await wait(800);
  ok((await snd()).held.length === 0, 'paused, the held layers stop');

  // 7. Narration ducking, on Antietam: the narrated battle every war's rewrite keeps
  await open('#antietam');
  await p.mouse.click(768, 600); // the cover: a click runs the opening, and the narrator reads as it ends
  await p.waitForFunction(() => fg.sound().duck !== null && fg.sound().duck < 0.3, { timeout: 90000 }).catch(() => {});
  const d = await snd();
  ok(d.duck !== null && d.duck < 0.3, `the battle ducks while the narrator reads (duck gain ${d.duck?.toFixed(3)})`);
  ok(!errs.length, `no page errors${errs.length ? ': ' + errs.join(' | ') : ''}`);
  await br.close();
})().catch(e => { console.log('FAIL ' + e.message); process.exit(1); });
