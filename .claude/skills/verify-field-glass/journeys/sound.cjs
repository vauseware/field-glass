// Battle sound, the overhead mix (docs/specs/battle-sound.md): silent until Play, the layers that follow the map
// (aircraft, big explosions for mines and air-strike bombs, and the held layers of ADR-0027: cavalry at the gallop,
// airborne transports and the far rumble), exact aircraft matching (Ju 87, P-47), the scripted takes (ADR-0038), sources
// panned and muffled for the observer's height, Sources sidebar credits every playable CC BY take, nothing while paused,
// the speaker and `m`, a mute that survives a reload, and the battle ducking under narration. Reads what played through
// fg.sound(), webdriver only.
// Every battle has scripted sounds, and sound.js keeps the chance events of guns, ships and small arms silent in a
// scripted battle (`byScript`, ADR-0038). So the journey checks that none of them plays while the record has those
// units firing, that a naval gunfire salvo (`fieldglass:cue`) plays nothing, and that the scripted takes play. No
// battle plays the chance layers now, so no journey hears them: tools/check.mjs tests the takes they would pick
// (gunPool, navalPool, salvoPool, armsPool).
// The bombs under an air strike are still chance events (ADR-0029), so a short listen can hear none. The journey turns
// the mixer's budget up and its gaps down, and sets every rate to 1 (the ?mixer setting `fieldglass.mix`, kept in the
// browser): the bombs come soon, and a chance layer that was not silent would be heard within seconds. Then it waits
// for each sound it checks, not for a fixed time. The checks are about which takes play, never how often.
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
  // The chance layers a scripted battle keeps silent, and the real seconds of firing a check listens through: at rate 1
  // and a gap of half a second, a layer that was not silent would play several events in that time.
  const CHANCE = ['guns', 'naval', 'arms'], LISTEN = 10;
  const battle = () => `battles/${new URL(p.url()).hash.slice(1).split(/[@,]/)[0]}/battle.json`;
  // The takes the open battle's cues name (ADR-0038), as files.
  const cueTakes = () => p.evaluate(async f => [...new Set((await (await fetch(f)).json()).events.flatMap(e => (e.cues ?? []).map(c => c.take)).filter(Boolean).map(t => t.split('/')[1]))], battle());
  // How many units the record has firing now, by the layer their chance events would play on (sound.js listen). Armour
  // counts as guns: only the World Wars have it.
  const firing = () => p.evaluate(async f => {
    const [{ normalizeBattle, unitAt }, { isShip }] = await Promise.all([import('./sim.js'), import('./sound.js')]);
    const b = (window.fgRecord ??= normalizeBattle(await (await fetch(f)).json())), n = { guns: 0, naval: 0, arms: 0 }, t = fg.state().t;
    for (const u of b.units) { const q = unitAt(u, t); if (q && q.state !== 'surrender' && q.fire > 0) n[isShip(u) ? 'naval' : u.type === 'artillery' || u.type === 'armor' ? 'guns' : 'arms']++; }
    return n;
  }, battle());
  // Plays on until `done(sound, secs)` holds or `ms` are up. `secs` is the real seconds each chance layer's units were
  // firing, read every half second. Returns the sound and those seconds.
  const hear = async (done, ms) => {
    const secs = { guns: 0, naval: 0, arms: 0 }, end = Date.now() + ms; let d, last = Date.now();
    do {
      await wait(500);
      const f = await firing(), now = Date.now();
      for (const k of CHANCE) if (f[k]) secs[k] += (now - last) / 1000;
      last = now; d = await snd();
    } while (Date.now() < end && !done(d, secs));
    return [d, secs];
  };
  const played = (d, ...layers) => d.log.filter(e => layers.includes(e.layer)), names = list => [...new Set(list.map(e => e.take))].join(', ') || 'none';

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

  // 1. Sidi Bou Zid: aircraft (Ju 87), bombs under strikes, the scripted takes and no chance gunfire, Sources credits, pause & mute
  await open('?sound&theme=ww2#sidi-bou-zid@1943-02-14T09:50');
  lib = await p.evaluate(async () => Object.fromEntries(await Promise.all(['common', 'ww2'].map(async d => [d, await (await fetch(`sounds/${d}/manifest.json`)).json()]))));
  let s = await snd();
  ok(s && s.state === 'none' && !s.log.length, `before Play there is no audio context (${s?.state})`);
  const sbzCredits = await srcText();
  ok(sbzCredits.length > 0 && sbzCredits.every(t => /CC BY/.test(t)) && sbzCredits.some(t => t.includes('YleArkisto') && t.includes('CC BY 4.0')),
     `Sources credits Sidi Bou Zid's playable CC BY takes (${sbzCredits.length} lines)`);
  await p.click('#play');
  await p.waitForFunction(() => fg.sound().loaded > 0, { timeout: 30000 }).catch(() => {});
  const sbzTakes = await cueTakes();
  // The guns and tanks fire from the start, and the Stukas strike from 10:00 to 11:00 and again from 11:25. The first
  // scripted take comes with the narrator's words, a few seconds in.
  let fired;
  [s, fired] = await hear((d, f) => ['air', 'blasts', 'script'].every(l => played(d, l).length) && f.guns >= LISTEN, 90000);
  const air = played(s, 'air'), blasts = played(s, 'blasts');
  let script = played(s, 'script'), chance = played(s, ...CHANCE);
  ok(s.state === 'running' && s.loaded > 0, `Play starts the context and loads the takes (${s.state}, ${s.loaded} takes)`);
  const ju87 = takes('ww2', m => m.cue === 'air' && m.aircraft === 'Ju 87');
  ok(air.length && air.every(e => ju87.includes(e.take)), `the Stukas are heard as the Ju 87 and nothing else (${[...new Set(air.map(e => e.take))].join(', ') || 'none'})`);
  ok(fired.guns >= LISTEN && !chance.length, `the guns and tanks fire for ${fired.guns.toFixed(0)} s and no chance event of guns, ships or small arms plays: the battle is scripted (${chance.length} events: ${names(chance)})`);
  ok(script.length && script.every(e => sbzTakes.includes(e.take)), `the scripted takes play, each one a take the battle's cues name (${names(script)})`);
  const blastTakes = takes('common', m => m.cue === 'blast');
  ok(blasts.length && blasts.every(e => blastTakes.includes(e.take)), `bombs under the Stukas play common blast takes (${[...new Set(blasts.map(e => e.take))].join(', ') || 'none'})`);
  ok(!s.gaps.length, `no aircraft, bomb or scripted cue is left without a take (${s.gaps.join('; ') || 'no gaps'})`);
  ok(s.log.every(e => Math.abs(e.pan) <= 0.8 && e.cutoff >= 450 && e.cutoff <= 9000), `every source is panned and muffled for the observer's height (cutoffs ${[...new Set(s.log.map(e => e.cutoff))].join(', ')} Hz)`);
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

  // 2. Omaha Beach: the destroyers (ship units) and the infantry fire, and only the scripted takes are heard of them
  await open('#omaha-beach@08:05');
  const omahaTakes = await cueTakes();
  await p.click('#play');
  [s, fired] = await hear((d, f) => played(d, 'script').length && f.naval >= LISTEN && f.arms >= LISTEN, 60000);
  script = played(s, 'script'); chance = played(s, ...CHANCE);
  ok(fired.naval >= LISTEN && fired.arms >= LISTEN && !chance.length,
     `Omaha's destroyers fire for ${fired.naval.toFixed(0)} s and its infantry for ${fired.arms.toFixed(0)} s, and no chance event of guns, ships or small arms plays (${chance.length} events: ${names(chance)})`);
  ok(script.length && script.every(e => omahaTakes.includes(e.take)), `Omaha's scripted takes play, each one a take the battle's cues name (${names(script)})`);

  // 3. Tarawa: Sources credits, and naval gunfire salvos (fieldglass:cue) that play nothing in a scripted battle. The
  // ww2 skin draws the salvos and sends the cue; the situation sheet, Tarawa's default, draws none.
  await open('?sound&theme=ww2#tarawa@1943-11-20T06:10');
  const tarawaCredits = await srcText();
  ok(!tarawaCredits.some(t => t.includes('juskiddink')), `Tarawa Sources credits no shell-burst take: its salvos are silent while its sounds are scripted (${tarawaCredits.length} lines)`);
  // Count the salvos sent once the takes are in and the context runs: from then a salvo that was not silent would play.
  await p.evaluate(() => { window.fgSalvos = 0; addEventListener('fieldglass:cue', e => { const d = fg.sound(); if (e.detail?.kind === 'salvo' && d.state === 'running' && d.loaded > 0) window.fgSalvos++; }); });
  await p.click('#play');
  await p.waitForFunction(() => window.fgSalvos >= 5, { timeout: 30000, polling: 500 }).catch(() => {});
  const salvos = await p.evaluate(() => window.fgSalvos);
  s = await snd(); chance = played(s, ...CHANCE);
  ok(salvos >= 5 && !chance.length, `Tarawa's bombardment sends ${salvos} salvos (fieldglass:cue) and none plays a shell burst: the battle is scripted (${chance.length} events: ${names(chance)})`);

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

  // 6. Cowpens: the black-powder infantry fire, and only the scripted takes are heard of them
  await open('#cowpens@07:28');
  const cowpensTakes = await cueTakes();
  await p.click('#play');
  [s, fired] = await hear((d, f) => played(d, 'script').length && f.arms >= LISTEN, 60000);
  script = played(s, 'script'); chance = played(s, ...CHANCE);
  ok(fired.arms >= LISTEN && !chance.length && script.length && script.every(e => cowpensTakes.includes(e.take)),
     `Cowpens' infantry fire for ${fired.arms.toFixed(0)} s: the scripted takes play (${names(script)}) and no chance musket volley does (${chance.length} events: ${names(chance)})`);

  // The held layers (ADR-0027): the cavalry charge is heard at the gallop.
  await open('#cowpens@07:22');
  await p.click('#play');
  await p.waitForFunction(() => fg.sound().log.some(e => e.layer === 'hooves'), { timeout: 30000 }).catch(() => {});
  s = await snd();
  const gallops = takes('common', m => m.cue === 'hooves'), hoof = s.log.filter(e => e.layer === 'hooves');
  ok(hoof.length > 0 && hoof.every(e => gallops.includes(e.take)) && s.held.some(k => k.startsWith('hooves|')), `Cowpens cavalry charging plays the gallops (${[...new Set(hoof.map(e => e.take))].join(', ') || 'none'})`);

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
