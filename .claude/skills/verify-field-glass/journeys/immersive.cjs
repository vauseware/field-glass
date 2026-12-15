// Immersive mode (#124): in by the button or i, out by Leave immersive, i or Esc; the drawer, its list's scroll, Settings
// and the unit card exactly as they were after; i ignored in the speed menu; play and the clock untouched; focus and the
// live region; the drawer and the bar hide while the clock, the card, Settings and the caption stay (ADR-0033); the way
// out fades after 3 s idle and returns on a move, at once under reduced motion.
// Then, per skin at 1536x830: the closed chip with the bar, the open drawer, and immersive mode; and per skin at both laptop
// sizes, the way out clear of the scale in the bottom corner, awake and idle.
// Run: bash fg.sh drive <dir> journeys/immersive.cjs
const puppeteer = require('puppeteer-core');
const [exe, base, dir] = process.argv.slice(2);
const atStart = async (base, id) => `${id}@${(await (await fetch(`${base}battles/${id}/battle.json`)).json()).start.replace(' ', 'T')}`; // a bare link opens on the cover; its start time opens paused with the drawer open
const ok = (c, m) => console.log(`${c ? 'PASS' : 'FAIL'} ${m}`);
const wait = ms => new Promise(r => setTimeout(r, ms));
const LAPTOP = { width: 1536, height: 830, deviceScaleFactor: 1.25 };
const SKINS = ['cowpens', 'new-orleans', 'first-manassas', 'somme', 'kasserine'];
const SMALL = { width: 1280, height: 700, deviceScaleFactor: 1.5 };
// The w x h each skin asks freeCorner (themes/paint.js) for its scale; the Second World War sheet draws none.
const SCALE = { cowpens: [190, 230], 'new-orleans': [190, 230], 'first-manassas': [250, 150], somme: [240, 90] };

(async () => {
  const br = await puppeteer.launch({ executablePath: exe, headless: 'shell', args: ['--no-sandbox', '--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist'] }); // the GPU: immersive mode is 3D (ADR-0028), and software WebGL is too slow to time a fade against
  const p = await br.newPage(); await p.setViewport(LAPTOP);
  await p.evaluateOnNewDocument(() => { try { localStorage.setItem('fieldglass.dedication', 'seen'); } catch {} }); // a fresh profile is a first visit; dedication.cjs owns the overlay
  const errs = []; p.on('pageerror', e => errs.push(e.message));
  await p.emulateMediaFeatures([{ name: 'prefers-reduced-motion', value: 'no-preference' }]);
  const shot = n => p.screenshot({ path: `${dir}/immersive-${n}.png` });
  const frames = n => p.evaluate(n => new Promise(r => { const f = () => (--n ? requestAnimationFrame(f) : r()); requestAnimationFrame(f); }), n);
  // This journey exercises the animated player's manual clock controls.
  const { classicThemeFor } = await import('../../../../themes.js');
  const battles = require('../../../../battles/index.json');
  const open = async hash => {
    const theme = '?theme=' + classicThemeFor(battles.find(b => b.id === hash.split(/[@,]/)[0])).id;
    await p.goto('about:blank'); await p.goto(`${base}${theme}#${hash}`, { waitUntil: 'networkidle0' });
    await p.waitForFunction(() => window.fg && document.querySelector('#splash').hidden && document.querySelector('#title').textContent !== 'Loading…', { timeout: 60000 });
    await p.evaluate(() => document.fonts.ready); await frames(3);
  };
  const layout = () => p.evaluate(() => ({ drawer: document.querySelector('#top').classList.contains('open'), scroll: document.querySelector('#chapter-list').scrollTop,
    settings: !document.querySelector('#settings').hidden, card: document.querySelector('#card').classList.contains('show') ? document.querySelector('#card-name').textContent : null }));
  const mode = () => p.evaluate(() => {
    const vis = el => el.checkVisibility({ visibilityProperty: true }), exit = document.querySelector('#immersive-exit');
    return { on: document.body.classList.contains('immersive'), focus: document.activeElement?.id || document.activeElement?.tagName, say: document.querySelector('#immersive-say').textContent,
      exit: vis(exit), opacity: +getComputedStyle(exit).opacity, panels: [...document.querySelectorAll('.panel, #chapter-title')].filter(vis).map(el => el.id) };
  });
  const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);
  const fmt = l => `drawer ${l.drawer ? 'open' : 'shut'}, list at ${l.scroll} px, Settings ${l.settings ? 'open' : 'shut'}, card ${l.card ? `"${l.card}"` : 'none'}`;

  // 1: the drawer open, its list scrolled, Settings open and a unit card; in by the button and out by Esc restores each
  await open('cowpens@07:45,select=howard');
  const list = await p.$eval('#chapter-list', l => { const r = l.getBoundingClientRect(); return { x: r.left + r.width / 2, y: r.top + r.height / 2 }; });
  await p.mouse.move(list.x, list.y); await p.mouse.wheel({ deltaY: 130 }); await wait(400);
  await p.click('#settings-btn'); await frames(2);
  const before = await layout(); await shot('1-before');
  await p.click('#immersive-btn'); await frames(2);
  const in1 = await mode(), mid1 = await layout();
  const map = await p.evaluate(() => { // what a click lands on across the window: never the hidden drawer or bar
    const hits = new Set();
    for (let y = 5; y < innerHeight; y += 40) for (let x = 5; x < innerWidth; x += 40) { const el = document.elementFromPoint(x, y); hits.add(el?.closest('#top, #bar, #hover, #tick-tip')?.id ?? 'map or overlay'); }
    return [...hits];
  });
  const FLOAT = ['clock-box', 'card', 'settings', 'caption', 'chapter-title'], hidden = ['top', 'bar', 'hover', 'tick-tip'];
  await shot('1-in');
  ok(before.drawer && before.scroll > 0 && before.settings && before.card, `before: ${fmt(before)}`);
  ok(in1.on && !in1.panels.some(id => hidden.includes(id)) && ['clock-box', 'card', 'settings', 'caption'].every(id => in1.panels.includes(id)) && in1.exit && map.every(h => h === 'map or overlay'),
    `the Immersive button hides the drawer and the bar, and keeps ${in1.panels.join(', ')}; a click anywhere lands on ${map.join(' or ')}`);
  ok(in1.focus === 'immersive-exit' && in1.say === 'Immersive mode. Press I or Esc to leave.', `focus moves to #${in1.focus}; the live region says "${in1.say}"`);
  ok(same(mid1, before), `in immersion the hidden layout is untouched: ${fmt(mid1)}`);
  await p.keyboard.press('Escape'); await frames(2);
  const out1 = await mode(), after1 = await layout(); await shot('1-after');
  ok(!out1.on && !out1.exit && same(after1, before) && out1.focus === 'immersive-btn' && out1.say === 'Immersive mode off.',
    `Esc leaves first, before Settings: ${fmt(after1)}; focus back on #${out1.focus}; the live region says "${out1.say}"`);

  // 2: in by i, out by i; in by i, out by Leave immersive; each restores the same layout
  await p.keyboard.press('i'); await frames(2); const in2 = await mode();
  await p.keyboard.press('i'); await frames(2); const out2 = await mode(), after2 = await layout();
  ok(in2.on && in2.focus === 'immersive-exit' && !out2.on && out2.focus === 'immersive-btn' && same(after2, before), `i enters (${in2.on}) and i leaves (${!out2.on}): ${fmt(after2)}`);
  await p.keyboard.press('i'); await frames(2); const in3 = await mode();
  await p.click('#immersive-exit'); await frames(2); const out3 = await mode(), after3 = await layout();
  ok(in3.on && !out3.on && out3.focus === 'immersive-btn' && same(after3, before), `i enters, Leave immersive leaves (${!out3.on}): ${fmt(after3)}`);

  // 3: i is ignored while the speed menu has focus
  await p.focus('#speed'); await p.keyboard.press('i'); await frames(2);
  const sp = await mode(), spv = await p.$eval('#speed', s => s.value);
  ok(!sp.on, `i with #speed focused leaves immersive mode off (${sp.on}); the speed stays ${spv}×`);

  // 4: play runs on through every toggle, and the clock keeps advancing
  await p.keyboard.press('Escape'); await p.keyboard.press('Escape'); await p.click('#play'); await wait(500);
  const ticks = [], speed0 = await p.$eval('#speed', s => s.value);
  const read = async how => { const s = await p.evaluate(() => fg.state()); ticks.push({ how, playing: s.playing, t: s.t }); };
  await read('playing');
  for (const how of ['button', 'i', 'Esc', 'i', 'Leave immersive']) {
    if (how === 'button') await p.click('#immersive-btn'); else if (how === 'Leave immersive') await p.click('#immersive-exit');
    else await p.keyboard.press(how === 'Esc' ? 'Escape' : 'i');
    await read(how); await wait(400);
  }
  await read('after');
  const speed1 = await p.$eval('#speed', s => s.value);
  ok(ticks.every(k => k.playing) && ticks.every((k, i) => !i || k.t > ticks[i - 1].t) && speed1 === speed0,
    `playing through button, i, Esc, i and Leave immersive: playing ${ticks.map(k => k.playing).join(',')}; t ${ticks.map(k => k.t.toFixed(0)).join(' < ')}; speed ${speed0}× then ${speed1}×`);
  await p.click('#play');

  // 5: the way out fades to 0.2 after 3 s without a pointer or key, and comes back on a move; at once under reduced motion
  await p.click('#immersive-btn'); await p.mouse.move(700, 400); await wait(1000); const f0 = await mode(); // off the button, which a hover keeps opaque
  await wait(3200); const f1 = await mode(); await shot('5-idle');
  await p.mouse.move(720, 410); await wait(800); const f2 = await mode();
  const tr = await p.$eval('#immersive-exit', b => getComputedStyle(b).transitionDuration);
  ok(f0.opacity === 1 && Math.abs(f1.opacity - 0.2) < 0.01 && f2.opacity === 1, `the way out is at ${f0.opacity} after 1 s, ${f1.opacity} after 4.2 s idle, ${f2.opacity} after a pointer move (transition ${tr})`);
  await p.keyboard.press('Escape');
  await p.emulateMediaFeatures([{ name: 'prefers-reduced-motion', value: 'reduce' }]);
  await p.evaluate(() => document.activeElement?.blur()); // Esc left a keyboard focus ring, which keeps the way out opaque (step 6)
  await p.click('#immersive-btn'); await p.mouse.move(700, 400); await wait(3300);
  const r0 = await p.$eval('#immersive-exit', b => ({ tr: getComputedStyle(b).transitionDuration, op: +getComputedStyle(b).opacity }));
  await p.mouse.move(600, 300); await frames(2);
  const r1 = await p.$eval('#immersive-exit', b => +getComputedStyle(b).opacity);
  ok(r0.tr === '0s' && Math.abs(r0.op - 0.2) < 0.01 && r1 === 1, `reduced motion: no transition (${r0.tr}); ${r0.op} when idle, ${r1} on the very next frame after a move`);
  await p.keyboard.press('Escape');
  await p.emulateMediaFeatures([{ name: 'prefers-reduced-motion', value: 'no-preference' }]);

  // 6: a keyboard user's focus ring on the way out, and it stays opaque while focused
  await p.keyboard.press('i'); await wait(3500);
  const kf = await p.$eval('#immersive-exit', b => ({ fv: b.matches(':focus-visible'), outline: getComputedStyle(b).outlineStyle, op: +getComputedStyle(b).opacity }));
  await shot('6-focus');
  ok(kf.fv && kf.outline !== 'none' && kf.op === 1, `entered by i, the way out shows its focus ring (${kf.outline}) and stays at ${kf.op} after 3.5 s idle`);
  await p.keyboard.press('Escape');

  // 7: per skin, the closed chip with the bar, the open drawer, and immersive mode
  for (const id of SKINS) {
    await open(await atStart(base, id)); await wait(600);
    await shot(`${id}-open`);
    await p.click('#top-close'); await frames(2); await wait(300); await shot(`${id}-closed`);
    await p.click('#immersive-btn'); await frames(2); await wait(300);
    const s = await mode(); await shot(`${id}-immersive`);
    ok(s.on && s.panels.every(id => FLOAT.includes(id)) && s.exit, `${id}: immersive mode leaves the map, Leave immersive and ${s.panels.join(', ')}`);
    await p.keyboard.press('Escape');
  }

  // 8: per skin and laptop size, the way out never meets either corner freeCorner may give the scale, awake or idle. In
  // immersive mode no panel shows, so the corners are the window's bottom right less 24 x 14 px, or less 10 x 0 px.
  for (const v of [LAPTOP, SMALL]) {
    await p.setViewport(v);
    for (const id of SKINS) {
      await open(`${id},play`); await p.click('#immersive-btn'); await p.mouse.move(v.width / 2, v.height / 2);
      const meets = [];
      for (const when of ['awake', 'idle']) {
        await wait(when === 'idle' ? 3600 : 400);
        const e = await p.$eval('#immersive-exit', b => { const r = b.getBoundingClientRect(); return { l: r.left, t: r.top, r: r.right, b: r.bottom, idle: b.classList.contains('idle') }; });
        const [w, h] = SCALE[id] ?? [0, 0];
        const hit = [[v.width - 24, v.height - 14], [v.width - 10, v.height]].some(([r, b]) => w && e.l < r && e.r > r - w && e.t < b && e.b > b - h);
        meets.push(`${when} (idle ${e.idle}) at ${Math.round(e.l)},${Math.round(e.t)} to ${Math.round(e.r)},${Math.round(e.b)}${hit ? ' MEETS the scale' : ''}`);
      }
      if (v === SMALL) await shot(`${id}-scale-${v.width}`);
      ok(!meets.some(m => m.includes('MEETS')), `${v.width}x${v.height} ${id}: Leave immersive ${SCALE[id] ? `clear of the ${SCALE[id].join('x')} scale` : '(no scale on this sheet)'}: ${meets.join('; ')}`);
      await p.keyboard.press('Escape');
    }
  }

  ok(!errs.length, `no page errors${errs.length ? ': ' + errs.join(' | ') : ''}`);
  await br.close();
})().catch(e => { console.log('FAIL ' + e.message); process.exit(1); });
