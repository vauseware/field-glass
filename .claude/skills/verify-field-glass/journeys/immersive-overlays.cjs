// Immersive mode keeps its overlays (#299, ADR-0033): the unit card with depth, the clock, Settings from a gear beside
// Leave immersive and from s, the chapter title on its paper band above the caption, and a quieter caption strip on solid
// paper that follows the Captions switch. Follow still frames the whole window: fg.state().clear is the window in every
// case. Per skin at 1536x830 a still with the card, clock, caption and chapter title, then on Cowpens: Settings open,
// 3D turned off from inside immersive mode (it tilts back at once), Captions off and on, the README's Kings Mountain still,
// and a still at 1366x768.
// Needs the GPU. Run: bash fg.sh drive <dir> journeys/immersive-overlays.cjs
const puppeteer = require('puppeteer-core');
const [exe, base, dir] = process.argv.slice(2);
const ok = (c, m) => console.log(`${c ? 'PASS' : 'FAIL'} ${m}`);
const wait = ms => new Promise(r => setTimeout(r, ms));
const LAPTOP = { width: 1536, height: 830, deviceScaleFactor: 1.25 }, SMALL = { width: 1366, height: 768, deviceScaleFactor: 1 };
const SKINS = ['cowpens@07:31', 'new-orleans@1815-01-08T07:31', 'first-manassas@10:16', 'somme@1916-07-01T07:31', 'kasserine@1943-02-19T07:31'];

(async () => {
  const animated = await require('./animated.cjs')(base);
  const br = await puppeteer.launch({ executablePath: exe, headless: 'shell', args: ['--no-sandbox', '--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist'] });
  const p = await br.newPage(); await p.setViewport(LAPTOP);
  await p.evaluateOnNewDocument(() => { try { localStorage.setItem('fieldglass.dedication', 'seen'); } catch {} });
  const errs = []; p.on('pageerror', e => errs.push(e.message));
  await p.emulateMediaFeatures([{ name: 'prefers-reduced-motion', value: 'no-preference' }]);
  const shot = n => p.screenshot({ path: `${dir}/overlays-${n}.png` });
  const open = async hash => {
    await p.goto('about:blank'); await p.goto(animated(hash), { waitUntil: 'domcontentloaded' });
    await p.waitForFunction(() => window.fg && document.querySelector('#splash').hidden && document.querySelector('#title').textContent !== 'Loading…', { timeout: 60000 });
    await p.evaluate(() => document.fonts.ready);
  };
  const tilted = v => p.waitForFunction(v => fg.three().tilt === v, { timeout: 15000 }, v).then(() => true, () => false);
  const box = sel => p.evaluate(sel => { const r = document.querySelector(sel)?.getBoundingClientRect() ?? { left: 0, top: 0, right: 0, bottom: 0 }; return { l: r.left, t: r.top, r: r.right, b: r.bottom }; }, sel);
  const meets = (a, b) => a.l < b.r && a.r > b.l && a.t < b.b && a.b > b.t;
  const shows = sels => p.evaluate(sels => Object.fromEntries(sels.map(s => [s, !!document.querySelector(s)?.checkVisibility({ visibilityProperty: true, opacityProperty: true })])), sels);
  const clear = async () => {
    const s = await p.evaluate(() => ({ c: fg.state().clear, W: innerWidth, H: innerHeight }));
    return { ...s, whole: s.c.l === 0 && s.c.t === 0 && s.c.r === s.W && s.c.b === s.H, say: `{l ${s.c.l}, t ${s.c.t}, r ${s.c.r}, b ${s.c.b}} in ${s.W}x${s.H}` };
  };
  // A real click on the unit standing nearest the middle of the tilted view.
  const clickUnit = async id => {
    const ids = (await (await fetch(`${base}battles/${id}/battle.json`)).json()).units.map(u => u.id);
    const at = await p.evaluate(ids => ids.map(id => [id, fg.at(id)]).filter(([, a]) => a && a[0] > 300 && a[0] < innerWidth - 300 && a[1] > 200 && a[1] < innerHeight - 200)
      .sort((a, b) => Math.hypot(a[1][0] - innerWidth / 2, a[1][1] - innerHeight / 2) - Math.hypot(b[1][0] - innerWidth / 2, b[1][1] - innerHeight / 2)), ids);
    for (const [, [x, y]] of at.slice(0, 6)) {
      await p.mouse.click(x, y + 6); await wait(150);
      const got = await p.evaluate(() => fg.state().selected);
      if (got) return { id: got, at: [x, y] };
    }
    return { id: null };
  };
  const look = () => p.evaluate(() => {
    const cs = s => getComputedStyle(document.querySelector(s)), card = cs('#card'), cap = cs('#caption');
    return { transform: card.transform, filter: card.filter, capBg: cap.backgroundColor, capText: parseFloat(getComputedStyle(document.querySelector('#cap-text > p') ?? document.querySelector('#cap-text')).fontSize), capImg: cap.backgroundImage, capWidth: document.querySelector('#caption').offsetWidth };
  });

  // 1: per skin, in immersive mode in 3D: the overlays show, Follow frames the whole window, and nothing collides
  for (const hash of SKINS) {
    const id = hash.split('@')[0];
    await open(`${hash},play,warp,title`);
    const flat = await look();
    await p.keyboard.press('i');
    ok(await tilted(1), `${id}: i tilts the view`);
    await p.evaluate(() => document.querySelector('#play').click()); // pause, so the unit stands still under the pointer
    const picked = await clickUnit(id); await wait(700);
    const c = await clear(), s = await shows(['#clock-box', '#card', '#caption', '#chapter-title', '#immersive-exit', '#immersive-gear', '#top', '#bar']), l = await look();
    ok(c.whole, `${id}: Follow's clear rect is the whole window with the overlays up: ${c.say}`);
    ok(picked.id && s['#card'], `${id}: a click on ${picked.id} at ${picked.at?.map(Math.round)} shows its card`);
    ok(s['#clock-box'] && s['#caption'] && s['#chapter-title'] && s['#immersive-exit'] && s['#immersive-gear'] && !s['#top'] && !s['#bar'],
      `${id}: clock ${s['#clock-box']}, caption ${s['#caption']}, chapter title ${s['#chapter-title']}, Leave immersive ${s['#immersive-exit']} and its gear ${s['#immersive-gear']} show; the drawer ${s['#top']} and the bar ${s['#bar']} do not`);
    ok(/matrix3d/.test(l.transform) && /drop-shadow/.test(l.filter), `${id}: the card has depth: ${l.transform.slice(0, 40)}…, ${(l.filter.match(/drop-shadow/g) || []).length} drop shadows`);
    const alpha = l.capBg.match(/rgba?\(([^)]+)\)/)?.[1].split(',').map(Number)[3] ?? 1;
    ok((alpha === 1 || l.capImg !== 'none') && l.capText < flat.capText && l.capWidth < flat.capWidth, `${id}: the caption is quieter: opaque (colour alpha ${alpha}, image ${l.capImg === 'none' ? 'none' : 'a solid gradient'}), ${l.capText} px text (${flat.capText} on the flat map), ${l.capWidth} px wide (${flat.capWidth})`);
    const [clk, ext, gear, cap, ttl, crd] = await Promise.all(['#clock-box', '#immersive-exit', '#immersive-gear', '#caption', '#chapter-title span', '#card'].map(box));
    ok(!meets(clk, ext) && !meets(clk, gear), `${id}: the clock (${Math.round(clk.l)}..${Math.round(clk.r)}) clear of Leave immersive (${Math.round(ext.l)}..${Math.round(ext.r)}) and the gear (${Math.round(gear.l)}..${Math.round(gear.r)})`);
    ok(ttl.b <= cap.t && cap.t - ttl.b < 30, `${id}: the chapter title sits just above the caption (${Math.round(cap.t - ttl.b)} px between)`);
    const off = [['the caption', cap], ['the clock', clk], ['Leave immersive', ext], ['the gear', gear]].filter(([, b]) => meets(crd, b)).map(([n]) => n);
    ok(crd.b - crd.t > 40 && !off.length, `${id}: the card ${off.length ? 'MEETS ' + off.join(', ') : 'keeps off the caption, the clock and the corner controls'}: it is ${Math.round(crd.r - crd.l)}x${Math.round(crd.b - crd.t)} at ${Math.round(crd.l)},${Math.round(crd.t)}`);
    await shot(`${id}`);
  }

  // 2: Cowpens: the gear and s open Settings; the keys list s; Settings keeps clear of the corner controls and the clock
  await open('cowpens@07:31,play,warp,title');
  await p.keyboard.press('i'); await tilted(1);
  await p.evaluate(() => document.querySelector('#play').click());
  await clickUnit('cowpens'); await wait(500);
  await p.click('#immersive-gear'); await wait(200);
  let st = await p.evaluate(() => ({ open: !document.querySelector('#settings').hidden, shows: document.querySelector('#settings').checkVisibility({ visibilityProperty: true }), exp: document.querySelector('#immersive-gear').getAttribute('aria-expanded') }));
  const [set, ext, clk] = await Promise.all(['#settings', '#immersive-exit', '#clock-box'].map(box));
  const c2 = await clear();
  ok(st.open && st.shows && st.exp === 'true', `the gear opens Settings (open ${st.open}, shows ${st.shows}, aria-expanded ${st.exp})`);
  ok(!meets(set, ext) && !meets(set, clk) && c2.whole, `Settings at ${Math.round(set.l)},${Math.round(set.t)} clear of Leave immersive and the clock; the clear rect is still ${c2.say}`);
  await shot('settings');
  await p.click('#immersive-gear'); await wait(100);
  const shut1 = await p.$eval('#settings', s => s.hidden);
  await p.evaluate(() => document.activeElement?.blur());
  await p.keyboard.press('s'); await wait(100); const sOpen = await p.$eval('#settings', s => !s.hidden);
  await p.keyboard.press('s'); await wait(100); const sShut = await p.$eval('#settings', s => s.hidden);
  ok(shut1 && sOpen && sShut, `the gear again shuts it (${shut1}); s opens it (${sOpen}) and s shuts it (${sShut})`);
  await p.keyboard.press('k'); await wait(100);
  const keys = await p.$eval('#keys-list', l => l.textContent); await p.keyboard.press('k');
  ok(/S\s*Settings/.test(keys), `the shortcuts list S for Settings`);

  // 3: 3D off from inside immersive mode tilts back at once; the card keeps its depth, the clear rect stays the window
  await p.keyboard.press('s'); await wait(100);
  await p.click('#settings label:has(#three-d)'); await wait(250);
  const mid = (await p.evaluate(() => fg.three())).tilt;
  ok(mid < 1 && mid > 0, `0.25 s after 3D goes off the view is already tilting back (${mid.toFixed(2)})`);
  ok(await tilted(0), 'and reaches overhead');
  const c3 = await clear(), l3 = await look(), s3 = await shows(['#card', '#clock-box', '#caption']);
  ok(c3.whole && s3['#card'] && s3['#clock-box'] && s3['#caption'] && /matrix3d/.test(l3.transform), `with 3D off the card (with depth), clock and caption still show; the clear rect is ${c3.say}`);
  await p.keyboard.press('s'); await wait(200); await shot('3d-off');
  await p.keyboard.press('s'); await wait(100);
  await p.click('#settings label:has(#three-d)'); ok(await tilted(1), '3D back on tilts the view in again');

  // 4: the Captions switch hides and shows the strip in immersive mode, and the title drops to where the bar was
  await p.click('#settings label:has(#captions)'); await wait(200);
  const capOff = await shows(['#caption']), ttlOff = await box('#chapter-title span');
  await p.click('#settings label:has(#captions)'); await wait(200);
  const capOn = await shows(['#caption']);
  ok(!capOff['#caption'] && capOn['#caption'] && ttlOff.b > (await box('#caption')).t, `Captions off hides the strip (${capOff['#caption']}) and the title moves down to ${Math.round(ttlOff.b)}; on shows it again (${capOn['#caption']})`);
  await p.keyboard.press('s');

  // 5: Esc leaves; the layout comes back as it was, with the card still on its unit
  await p.keyboard.press('Escape'); await wait(100);
  const back = await p.evaluate(() => ({ on: document.body.classList.contains('immersive'), card: document.querySelector('#card').classList.contains('show'), tr: getComputedStyle(document.querySelector('#card')).transform }));
  ok(!back.on && back.card && !/matrix3d/.test(back.tr), `Esc leaves immersive mode; the card stays, flat again (${back.tr.slice(0, 24)}…)`);

  // 6: the README's still (docs/screenshots/kings-mountain-immersive-3d.jpg)
  await open('kings-mountain@15:20,play,warp,title');
  await p.keyboard.press('i'); await tilted(1);
  await p.evaluate(() => document.querySelector('#play').click());
  await clickUnit('kings-mountain'); await wait(700); await p.mouse.move(LAPTOP.width / 2, LAPTOP.height / 2); await wait(3500);
  await shot('kings-mountain');

  // 7: the smaller laptop: the same corner, clock and caption, and a still
  await p.setViewport(SMALL);
  await open('cowpens@07:31,play,warp,title');
  await p.keyboard.press('i'); await tilted(1);
  await p.evaluate(() => document.querySelector('#play').click());
  await clickUnit('cowpens'); await wait(700);
  const [k1, e1, g1] = await Promise.all(['#clock-box', '#immersive-exit', '#immersive-gear'].map(box)), c6 = await clear();
  ok(!meets(k1, e1) && !meets(k1, g1) && c6.whole, `1366x768: the clock clear of the corner controls; the clear rect is ${c6.say}`);
  await shot('cowpens-1366');

  ok(!errs.length, `no page errors${errs.length ? ': ' + errs.join(' | ') : ''}`);
  await br.close();
})().catch(e => { console.log('FAIL ' + e.message); process.exit(1); });
