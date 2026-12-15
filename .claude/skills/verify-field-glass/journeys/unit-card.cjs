// The unit card and its ring (ADR-0041): a click on a unit opens its card off the unit on a leader line, covering
// neither the unit nor the units round it where there is room; the ring is a circle round the whole body that turns
// and breathes, and holds still under reduced motion; a click anywhere but the card, a unit or a name closes the card,
// and a drag of the map does not; the card is frosted glass. Busy moments in five battles, flat and tilted, are
// measured and shot.
// Run: bash fg.sh drive <dir> journeys/unit-card.cjs
const puppeteer = require('puppeteer-core');
const [exe, base, dir] = process.argv.slice(2);
const ok = (c, m) => console.log(`${c ? 'PASS' : 'FAIL'} ${m}`);
const LAPTOP = { width: 1536, height: 830, deviceScaleFactor: 1.25 };
const LEX = 'lexington-concord@1775-04-19T05:00'; // Lexington Green: Parker's company on the Green, Parsons and Pole coming up the road
const BUSY = [ // battle, the unit to open, and a name for the shot
  ['lexington-concord@1775-04-19T05:00', 'lexington', 'lexington-green'],
  ['lexington-concord@1775-04-19T09:30', 'laurie', 'north-bridge'],
  ['lexington-concord@1775-04-19T16:30', 'r23', 'menotomy'],
  ['lexington-concord@1775-04-19T14:25', 'guns', 'percy'],
  ['antietam@1862-09-17T06:30', 'hartsuff', 'antietam'],
  ['somme@1916-07-01T07:40', 'rif1', 'somme'],
  ['bastogne@1944-12-18T23:00', 'desobry_t', 'bastogne'],
  ['chippawa@17:30', null, 'chippawa'],
];

(async () => {
  const animated = await require('./animated.cjs')(base); // glass and the tilted view belong to the animated player
  const br = await puppeteer.launch({ executablePath: exe, headless: 'shell', args: ['--no-sandbox', '--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist'] });
  const p = await br.newPage(); await p.setViewport(LAPTOP);
  await p.evaluateOnNewDocument(() => { try { localStorage.setItem('fieldglass.dedication', 'seen'); } catch {} });
  const errs = []; p.on('pageerror', e => errs.push(e.message));
  await p.emulateMediaFeatures([{ name: 'prefers-reduced-motion', value: 'no-preference' }]); // headless Chrome asks for reduced motion unless told otherwise
  const frames = n => p.evaluate(n => new Promise(r => { const f = () => (--n ? requestAnimationFrame(f) : r()); requestAnimationFrame(f); }), n);
  const open = async hash => {
    await p.goto('about:blank'); await p.goto(animated(hash), { waitUntil: 'networkidle0' });
    await p.waitForFunction(() => window.fg && document.querySelector('#splash').hidden && document.querySelector('#title').textContent !== 'Loading…', { timeout: 60000 });
    await p.evaluate(() => document.fonts.ready); await frames(10); await settle();
  };
  // Follow eases onto the chapter; wait until the camera has held still for 30 frames.
  const settle = () => p.waitForFunction(() => {
    const c = fg.state().cam, k = `${c.x.toFixed(2)},${c.y.toFixed(2)},${c.zoom.toFixed(5)}`;
    if (window.camKey !== k) { window.camKey = k; window.camSame = 0; return false; }
    return ++window.camSame >= 30;
  }, { polling: 'raf', timeout: 20000 }).catch(() => console.log('note: the camera did not settle in 20 s'));
  const st = () => p.evaluate(() => {
    const s = fg.state(), c = document.querySelector('#card'), r = c.getBoundingClientRect();
    return { selected: s.selected, linked: s.linked, playing: s.playing, arrow: s.arrow, ring: s.card?.ring ?? null, side: s.card?.side ?? null,
      show: c.classList.contains('show'), box: { l: r.left, t: r.top, r: r.right, b: r.bottom }, rings: fg.rings(), clear: s.clear,
      glass: getComputedStyle(c).backdropFilter, bg: getComputedStyle(c).backgroundImage };
  });
  const over = (a, b) => Math.max(0, Math.min(a.r, b.r) - Math.max(a.l, b.l)) * Math.max(0, Math.min(a.b, b.b) - Math.max(a.t, b.t));
  const ringBox = g => ({ l: g.x - g.r, t: g.y - g.r, r: g.x + g.r, b: g.y + g.r });
  const ringOf = (s, id) => s.rings.find(g => g.id === id);
  const clickUnit = async id => { const g = ringOf(await st(), id); await p.mouse.click(g.x, g.y); await frames(30); return g; };
  // A spot on the bare map: inside the clear rect, away from every ring, name and the card.
  const bare = async () => {
    const s = await st(), keep = [...s.rings.map(g => ringBox({ ...g, r: g.r + 30 })), ...s.rings.filter(g => g.tag).map(g => ({ l: g.tag[0] - 20, t: g.tag[1] - 20, r: g.tag[2] + 20, b: g.tag[3] + 20 })), s.box];
    for (let y = s.clear.t + 40; y < s.clear.b - 40; y += 23) for (let x = s.clear.l + 40; x < s.clear.r - 40; x += 23)
      if (!keep.some(k => x >= k.l && x <= k.r && y >= k.t && y <= k.b)) return [x, y];
    return null;
  };
  const near = a => (({ l, t, r, b }) => Math.round(Math.max(0, l - a.ring.x - a.ring.r, a.ring.x - a.ring.r - r, t - a.ring.y - a.ring.r, a.ring.y - a.ring.r - b)))(a.box);

  // 1: Lexington Green, Parker's company opened by a click on it.
  await open(LEX);
  await clickUnit('lexington');
  let s = await st();
  const others = s.rings.filter(g => g.id !== 'lexington'), cov = others.map(g => [g.id, over(s.box, ringBox(g))]).filter(([, a]) => a > 0);
  ok(s.show && s.selected === 'lexington', `a click on Parker's company opens its card (${s.selected})`);
  ok(over(s.box, ringBox(s.ring)) === 0, `the card covers none of Parker's ring (card ${Object.values(s.box).map(Math.round)}, ring at ${Math.round(s.ring.x)},${Math.round(s.ring.y)} r ${Math.round(s.ring.r)})`);
  ok(!cov.length, `nor any unit near it (${others.length} units in sight; covered: ${cov.map(([i, a]) => `${i} ${Math.round(a)} px²`).join(', ') || 'none'})`);
  ok(near(s) >= 20 && near(s) <= 260, `it stands ${near(s)} px off the ring, joined by its leader (side ${s.side})`);
  ok(s.glass.includes('blur') && s.bg.includes('gradient'), `the card is frosted glass (backdrop-filter ${s.glass})`);
  const card0 = s.box;
  await frames(60); s = await st();
  ok(Math.abs(s.box.l - card0.l) < 2 && Math.abs(s.box.t - card0.t) < 2, `paused, the card holds its place (moved ${Math.round(Math.hypot(s.box.l - card0.l, s.box.t - card0.t))} px, side ${s.side})`);
  await p.screenshot({ path: `${dir}/unit-card-lexington-click.png` });

  // 2: the ring turns and breathes; under reduced motion it holds still. Follow goes off first (the f key, as a click
  // would close the card), so the camera holds still to the pixel.
  await p.keyboard.press('f'); await frames(30);
  const camAt = () => p.evaluate(() => JSON.stringify(fg.state().cam)), cam0 = await camAt();
  const ringShot = async () => { const g = (await st()).ring, m = g.r + 16; return (await p.screenshot({ clip: { x: g.x - m, y: g.y - m, width: 2 * m, height: 2 * m }, encoding: 'base64' })); };
  const a1 = await ringShot(); await new Promise(r => setTimeout(r, 700)); const a2 = await ringShot();
  ok(a1 !== a2, 'the ring moves while the map is still (two looks 0.7 s apart differ)');
  await p.emulateMediaFeatures([{ name: 'prefers-reduced-motion', value: 'reduce' }]); await frames(5);
  const b1 = await ringShot(); await new Promise(r => setTimeout(r, 700)); const b2 = await ringShot();
  ok(b1 === b2, 'under reduced motion the ring holds still (two looks 0.7 s apart match)');
  ok(cam0 === await camAt(), 'the camera held still through both looks');
  await p.emulateMediaFeatures([{ name: 'prefers-reduced-motion', value: 'no-preference' }]);
  await p.keyboard.press('f'); await frames(5);

  // 3: what closes the card and what keeps it.
  await p.click('#card-kind'); await frames(10); s = await st();
  ok(s.show && s.selected === 'lexington', 'a click on the card keeps it');
  const spot = await bare();
  if (spot) { await p.mouse.move(spot[0], spot[1]); await p.mouse.down(); await p.mouse.move(spot[0] + 60, spot[1] + 30, { steps: 6 }); await p.mouse.up(); await frames(10); }
  s = await st(); ok(spot && s.show, `a drag of the map keeps it (from ${spot})`);
  const spot2 = await bare(); await p.mouse.click(...spot2); await frames(10); s = await st();
  ok(!s.show && s.selected === null, `a click on the bare map at ${spot2} closes a card opened from the map`);
  await clickUnit('lexington'); await p.click('#chapter-list .ch.on'); await frames(10); s = await st();
  ok(!s.show, 'a click on the drawer closes it');
  await clickUnit('lexington'); await p.click('#clock-box'); await frames(10); s = await st();
  ok(!s.show, 'a click on the clock closes it');
  await clickUnit('lexington'); await p.click('#settings-btn'); await frames(10); s = await st();
  ok(s.show, 'a click on the Settings gear keeps it: Settings changes how the moment is seen, not the moment');
  await p.click('#settings label:has(#captions)'); await frames(5); await p.click('#settings label:has(#captions)'); await frames(5); s = await st();
  ok(s.show, 'and so does a switch in Settings');
  await p.keyboard.press('s'); await frames(5);
  await p.click('#play'); await frames(10); s = await st();
  ok(!s.show && s.playing, 'a click on Play closes it, and plays');
  await p.click('#play'); await frames(5);
  await open(LEX); await clickUnit('lexington'); await clickUnit('parsons'); s = await st();
  ok(s.show && s.selected === 'parsons', 'a click on another unit hands the card on (Parsons)');
  const name = await p.evaluateHandle(() => [...document.querySelectorAll('#cap-text > p:not([hidden]) .unit-link, #chapter-list .ch.on .unit-link')].find(b => b.textContent.startsWith('Parker') && b.checkVisibility()));
  if (name.asElement()) { await name.asElement().click(); await frames(20); s = await st(); ok(s.show && s.selected === 'lexington' && s.linked, `a click on "Parker" in the story hands the card to his company (${s.selected})`); }
  else ok(false, 'no "Parker" link in the story to click');
  const drawer = await p.evaluate(() => document.querySelector('#top').classList.contains('open'));
  await p.keyboard.press('Escape'); await frames(5); s = await st();
  if (drawer) { ok(s.show, 'with the drawer open, Esc closes the drawer first and keeps the card'); await p.keyboard.press('Escape'); await frames(5); s = await st(); }
  ok(!s.show, 'Esc closes the card');

  // 3b: playing, the card follows its unit and does not hop from side to side.
  await open(`${LEX},select=lexington`); await p.keyboard.press(' ');
  const sides = [];
  for (let i = 0; i < 25; i++) { await new Promise(r => setTimeout(r, 200)); const q = await st(); if (q.show) sides.push(q.side); }
  await p.keyboard.press(' ');
  const hops = sides.filter((v, i) => i && v !== sides[i - 1]).length;
  ok(sides.length > 20 && hops <= 2, `playing for 5 s, the card changes side ${hops} time${hops === 1 ? '' : 's'} (${[...new Set(sides)].join(', ')})`);

  // 4: busy moments: the card never covers its own unit, and how much of the others it covers.
  for (const [hash, id, n] of BUSY) {
    await open(`${hash}${id ? `,select=${id}` : ''}`);
    if (!id) { const r = (await st()).rings.sort((a, b) => b.r - a.r).find(g => g.x > 500 && g.x < 1300 && g.y > 100 && g.y < 600); if (r) await clickUnit(r.id); }
    await frames(40); s = await st();
    if (!s.show) { ok(false, `${n}: no card`); continue; }
    const panels = await p.evaluate(() => [...document.querySelectorAll('[data-clear]')].filter(el => el.checkVisibility({ visibilityProperty: true }) && (el.id !== 'caption' || el.classList.contains('show'))).map(el => { const r = el.getBoundingClientRect(); return { id: el.id, l: r.left, t: r.top, r: r.right, b: r.bottom }; }));
    const onPanel = panels.filter(q => over(s.box, q) > 0).map(q => q.id);
    ok(!onPanel.length, `${n}: the card keeps off the panels${onPanel.length ? ` (it covers ${onPanel.join(', ')})` : ''}`);
    const mine = over(s.box, ringBox(s.ring)), cover = s.rings.filter(g => g.id !== s.selected).map(g => over(s.box, ringBox(g))).filter(a => a > 0);
    ok(mine === 0 || s.arrow, `${n}: the card covers none of ${s.selected}'s ring, ${near(s)} px off it (side ${s.side}); it covers ${cover.length} other unit${cover.length === 1 ? '' : 's'} (${Math.round(cover.reduce((a, b) => a + b, 0))} px²)`);
    await p.screenshot({ path: `${dir}/unit-card-${n}.png` });
  }

  // 5: tilted: the card stands off the unit where the tilted view shows it.
  await open('lexington-concord@1775-04-19T09:30,select=laurie,immersive');
  await frames(90); s = await st();
  const at = await p.evaluate(() => fg.at('laurie'));
  ok(s.show && at && !(at[0] >= s.box.l && at[0] <= s.box.r && at[1] >= s.box.t && at[1] <= s.box.b), `tilted, the card stands off Laurie's companies where the view shows them (${at?.map(Math.round)}; card ${Object.values(s.box).map(Math.round)})`);
  await p.screenshot({ path: `${dir}/unit-card-immersive.png` });

  ok(!errs.length, `no page errors${errs.length ? ': ' + errs.join(' | ') : ''}`);
  await br.close();
})();
