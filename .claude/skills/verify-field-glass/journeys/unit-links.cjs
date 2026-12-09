// Unit names in the story as links (ADR-0019, ADR-0032): a click on a name in the caption strip or the drawer's chapter
// story opens the unit's card and rings the unit where it stands, with no camera move, Follow on or off; Tab with Enter
// or Space does the same; a name whose unit is off the field is plain text; a shared name stands for the unit nearest
// the chapter's focus; the ring holds through play until the chapter changes, another name is clicked or the map is
// clicked; an arrow at the clear rect's edge points to a unit off screen; reduced motion holds the ring steady; the
// caption pages as plain text pages it; each skin shows a name as text with a dotted underline, and its ring; the tilted
// view lays the ring on the ground and points the arrow from where the unit stands in it.
// Run: bash fg.sh drive <dir> journeys/unit-links.cjs
const puppeteer = require('puppeteer-core');
const [exe, base, dir] = process.argv.slice(2);
const atStart = async (base, id) => `${id}@${(await (await fetch(`${base}battles/${id}/battle.json`)).json()).start.replace(' ', 'T')}`; // a bare link opens on the cover; its start time opens paused with the drawer open
const ok = (c, m) => console.log(`${c ? 'PASS' : 'FAIL'} ${m}`);
const wait = ms => new Promise(r => setTimeout(r, ms));
const LAPTOP = { width: 1536, height: 830, deviceScaleFactor: 1.25 }, SMALL = { width: 1280, height: 700, deviceScaleFactor: 1.5 };
const vt = v => `${v.width}x${v.height}`;
const ANTIETAM = 'antietam@1862-09-17T08:00'; // "Greene to the Dunker Church": Tyndale and Stainrook in the drawer's story
const COWPENS = 'cowpens@07:30'; // "The main line": Howard and the Virginians on the caption's first page
const SKINS = [['revolution', 'cowpens@07:03', 'Tarleton deploys'], ['war-of-1812', 'chippawa@17:30', 'The charge'], ['civil-war', 'antietam@1862-09-17T06:30', 'Starke at the Pike fence'],
  ['ww1', 'somme@1916-07-01T09:08', 'The Newfoundlanders'], ['ww2', 'bastogne@1944-12-18T23:00', 'Noville']];
const PAGED = ['antietam', 'bastogne'];

(async () => {
  const br = await puppeteer.launch({ executablePath: exe, headless: 'shell', args: ['--no-sandbox', '--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist'] }); // the GPU for the tilted view (10)
  const p = await br.newPage(); await p.setViewport(LAPTOP);
  await p.evaluateOnNewDocument(() => { try { localStorage.setItem('fieldglass.dedication', 'seen'); } catch {} }); // a fresh profile is a first visit; dedication.cjs owns the overlay
  const errs = []; p.on('pageerror', e => errs.push(e.message));
  await p.emulateMediaFeatures([{ name: 'prefers-reduced-motion', value: 'no-preference' }]);
  const shot = n => p.screenshot({ path: `${dir}/unit-links-${n}.png` });
  const frames = n => p.evaluate(n => new Promise(r => { const f = () => (--n ? requestAnimationFrame(f) : r()); requestAnimationFrame(f); }), n);
  const open = async (hash, drawer = true) => {
    await p.goto('about:blank'); await p.goto(`${base}#${hash}`, { waitUntil: 'networkidle0' });
    await p.waitForFunction(() => window.fg && document.querySelector('#splash').hidden && document.querySelector('#title').textContent !== 'Loading…', { timeout: 60000 });
    await p.evaluate(() => document.fonts.ready); await frames(3);
    if (!drawer) { await p.click('#top-close'); await frames(2); }
    await settle();
  };
  // Follow eases onto the chapter; wait until the camera has held still for 30 frames, so a move after this is the link's.
  const settle = () => p.waitForFunction(() => {
    const c = fg.state().cam, k = `${c.x.toFixed(2)},${c.y.toFixed(2)},${c.zoom.toFixed(5)}`;
    if (window.camKey !== k) { window.camKey = k; window.camSame = 0; return false; }
    return ++window.camSame >= 30;
  }, { polling: 'raf', timeout: 20000 }).catch(() => console.log('note: the camera did not settle in 20 s'));
  const row = async i => (await p.$$('#chapter-list .ch > button'))[i].click();
  const SCOPE = { caption: '#cap-text > p:not([hidden]) .unit-link', drawer: '#chapter-list .ch.on .unit-link' };
  const link = async (scope, name) => (await p.evaluateHandle((sel, name) => [...document.querySelectorAll(sel)].find(b => b.textContent === name), SCOPE[scope], name)).asElement();
  const links = scope => p.$$eval(SCOPE[scope], bs => bs.map(b => { const cs = getComputedStyle(b); return { text: b.textContent, off: b.disabled, line: cs.textDecorationLine, cursor: cs.cursor, plain: cs.color === getComputedStyle(b.parentElement).color }; }));
  // The unit on the card, where its record puts it on the flat map's screen (sim.js, worked out here), and whether that
  // is inside the clear rect.
  const where = () => p.evaluate(async () => {
    const sim = await import('./sim.js'), s = fg.state(), id = location.hash.slice(1).split(/[@,]/)[0];
    const b = ((window.jb ??= {})[id] ??= sim.normalizeBattle(await (await fetch(`battles/${id}/battle.json`)).json()));
    const u = b.units.find(u => u.id === s.selected), q = u && sim.unitAt(u, s.t), c = s.clear;
    const x = q && (q.x - s.cam.x) * s.cam.zoom + innerWidth / 2, y = q && (s.cam.y - q.y) * s.cam.zoom + innerHeight / 2;
    return { id: s.selected, name: u?.name, short: u?.short, card: document.querySelector('#card').classList.contains('show') ? document.querySelector('#card-name').textContent : null,
      follow: s.follow, linked: s.linked, playing: s.playing, t: s.t, cam: s.cam, at: q && [Math.round(x), Math.round(y)], clear: c,
      inView: !!q && x >= c.l && x <= c.r && y >= c.t && y <= c.b, arrow: s.arrow && s.arrow.map(Math.round),
      seen: !!q && x >= 0 && x <= innerWidth && y >= 0 && y <= innerHeight && ![...document.querySelectorAll('[data-clear]')] // in the window and under no panel that shows
        .filter(el => el.checkVisibility({ visibilityProperty: true }) && (el.id !== 'caption' || (el.classList.contains('show') && document.querySelector('#captions').checked)))
        .some(el => { const r = el.getBoundingClientRect(); return x >= r.left && x <= r.right && y >= r.top && y <= r.bottom; }),
      box: (r => [r.left, r.top, r.right, r.bottom].map(Math.round))(document.querySelector('#card').getBoundingClientRect()),
      chapter: document.querySelector('#cap-title').textContent, drawer: document.querySelector('#top').classList.contains('open') };
  });
  // How far the camera moved between two readings, in screen px at the later zoom, and by what factor it zoomed.
  const moved = (a, b) => ({ px: +(Math.hypot(b.cam.x - a.cam.x, b.cam.y - a.cam.y) * b.cam.zoom).toFixed(2), zoom: +(b.cam.zoom / a.cam.zoom).toFixed(4) });
  const still = (a, b) => { const m = moved(a, b); return m.px < 0.5 && m.zoom === 1; };
  // A name's click points the unit out: its card, a ring from the story, Follow as it was, and the camera where it was.
  const pointed = (a, name, was) => a.short === name && a.card === a.name && a.linked && a.follow === was.follow && still(was, a);
  const says = (a, was) => { const m = moved(was, a); return `the card reads "${a.card}" (was ${was.card}), ringed from the story (${a.linked}), Follow ${was.follow} > ${a.follow}, the camera moved ${m.px} px and zoomed x${m.zoom}, the unit at ${a.at} ${a.inView ? 'inside' : 'outside'} the clear rect, arrow ${a.arrow ?? 'none'}`; };
  // A spot inside the clear rect at least 70 px from every unit on the field, for a click on the bare map: the leftmost
  // such spot, or with `right` the rightmost, so a drag from it has room to run the other way.
  const bare = (right = false) => p.evaluate(async right => {
    const sim = await import('./sim.js'), s = fg.state(), id = location.hash.slice(1).split(/[@,]/)[0], b = window.jb[id], c = s.clear;
    const pts = b.units.map(u => sim.unitAt(u, s.t)).filter(q => q && q.state !== 'hidden').map(q => [(q.x - s.cam.x) * s.cam.zoom + innerWidth / 2, (s.cam.y - q.y) * s.cam.zoom + innerHeight / 2]);
    const xs = []; for (let x = c.l + 40; x < c.r - 40; x += 20) xs.push(x);
    for (const x of right ? xs.reverse() : xs) for (let y = c.t + 40; y < c.b - 40; y += 20) if (pts.every(([u, v]) => Math.hypot(u - x, v - y) > 70)) return [x, y];
    return null;
  }, right);
  const drag = async (x, y, dx, dy) => { await p.mouse.move(x, y); await p.mouse.down(); for (let i = 1; i <= 8; i++) await p.mouse.move(x + (dx * i) / 8, y + (dy * i) / 8); await p.mouse.up(); await frames(3); };
  await p.goto(base, { waitUntil: 'networkidle0' }); await p.evaluate(() => localStorage.clear());

  // 1: with Follow on and paused, a click on a name in the caption opens the card and rings the unit; the camera stays
  await open(COWPENS, false);
  const a0 = await where(), capLinks = await links('caption');
  await (await link('caption', 'Howard')).click(); await frames(3);
  const a1 = await where(); await wait(1000);
  const a2 = await where(); await shot('1-caption-click');
  ok(capLinks.some(l => l.text === 'Howard' && !l.off) && a0.card === null && a0.follow && pointed(a1, 'Howard', a0) && pointed(a2, 'Howard', a0) && a2.inView && !a2.arrow,
    `Cowpens at 7:30, Follow on, a click on "Howard" in the caption (links ${capLinks.map(l => l.text).join(', ')}): ${says(a1, a0)}; a second later ${says(a2, a0)}`);

  // 2: while the battle plays with Follow on, a click on another name moves the ring and does not jolt Follow's camera
  await p.click('#play'); await wait(800);
  await p.evaluate(() => { window.frec = []; const f = () => { const s = fg.state(); frec.push({ x: s.cam.x, y: s.cam.y, z: s.cam.zoom, sel: s.selected }); requestAnimationFrame(f); }; requestAnimationFrame(f); });
  await wait(500); const b0 = await where();
  const name2 = (await links('caption')).find(l => !l.off && l.text !== 'Howard')?.text;
  if (name2) await (await link('caption', name2)).click();
  await wait(1200);
  const b1 = await where(), steps = await p.evaluate(() => {
    const d = frec.slice(1).map((r, i) => ({ px: Math.hypot(r.x - frec[i].x, r.y - frec[i].y) * r.z, zf: Math.abs(Math.log(r.z / frec[i].z)), sel: r.sel !== frec[i].sel }));
    const at = d.findIndex(r => r.sel), before = d.slice(0, at), after = d.slice(at, at + 20), big = a => Math.max(0, ...a.map(r => r.px)), zb = a => Math.max(0, ...a.map(r => r.zf));
    return { at, before: +big(before).toFixed(2), after: +big(after).toFixed(2), zBefore: +zb(before).toFixed(4), zAfter: +zb(after).toFixed(4) };
  });
  await p.click('#play'); await frames(2); await shot('2-while-playing');
  ok(name2 && steps.at > 0 && b1.short === name2 && b1.card === b1.name && b1.linked && b1.follow && b1.chapter === b0.chapter && steps.after <= Math.max(2, 1.5 * steps.before) && steps.zAfter <= Math.max(0.002, 1.5 * steps.zBefore),
    `playing with Follow on, a click on "${name2}" moves the ring from ${b0.short} to ${b1.short} (card "${b1.card}", Follow ${b1.follow}, still "${b1.chapter}"): the camera's biggest step a frame is ${steps.before} px before the click and ${steps.after} px in the 20 frames after, its biggest zoom step ${steps.zBefore} before and ${steps.zAfter} after`);

  // 3: Tab reaches a name; Enter and Space point it out, and Space does not start play
  await open(COWPENS, false);
  const c0 = await where();
  const focused = () => p.evaluate(() => { const el = document.activeElement, cs = getComputedStyle(el); return { link: el.matches('#cap-text .unit-link'), text: el.textContent, ring: `${cs.outlineWidth} ${cs.outlineStyle}` }; });
  let tabs = 0, f2 = await focused();
  while (!f2.link && tabs < 30) { await p.keyboard.press('Tab'); tabs++; f2 = await focused(); }
  await shot('3-focus');
  await p.keyboard.press('Enter'); await wait(500);
  const c1 = await where();
  ok(f2.link && f2.ring === '2px solid' && pointed(c1, f2.text, c0), `${tabs} Tab presses from the info button focus "${f2.text}" in the caption with the page's ring (${f2.ring}); Enter: ${says(c1, c0)}`);
  await p.keyboard.press('Tab'); const f2b = await focused();
  await p.keyboard.press('Space'); await wait(500);
  const c2 = await where(); await shot('3-space');
  ok(f2b.link && f2b.text !== f2.text && pointed(c2, f2b.text, c1) && !c2.playing, `Tab again focuses "${f2b.text}"; Space moves the ring to it: ${says(c2, c1)}; play stays off (${c2.playing})`);

  // 4: a name in the drawer's chapter story, with the drawer open
  await open(ANTIETAM);
  const d0 = await where();
  await (await link('drawer', 'Stainrook')).click(); await wait(500);
  const d1 = await where(); await shot('4-drawer-click');
  ok(d0.drawer && d1.drawer && pointed(d1, 'Stainrook', d0), `the drawer open (${d1.drawer}), a click on "Stainrook" in the open row's story: ${says(d1, d0)}; the drawer stays open`);

  // 5: a name whose unit is off the field is plain text and no control; it is a link again when the unit is on the field
  await open('cowpens@06:52');
  const e0 = [...(await links('drawer')), ...(await links('caption'))], gone = e0.filter(l => l.text === 'Tarleton'), here = e0.filter(l => l.text === 'Ogilvie');
  const seen = new Set();
  for (let i = 0; i < 60; i++) { await p.keyboard.press('Tab'); const f = await p.evaluate(() => (document.activeElement.matches('.unit-link') ? document.activeElement.textContent : null)); if (f) seen.add(f); }
  const box = await (await link('drawer', 'Tarleton')).boundingBox();
  await p.mouse.click(box.x + box.width / 2, box.y + box.height / 2); await frames(3);
  const e1 = await where(); await shot('5-off-field');
  ok(gone.length && gone.every(l => l.off && l.line === 'none' && l.cursor === 'default' && l.plain) && here.length && here.every(l => !l.off && l.line === 'underline' && l.cursor === 'pointer') && seen.has('Ogilvie') && !seen.has('Tarleton') && e1.card === null && e1.follow,
    `Cowpens at 6:52, Tarleton not yet on the field: ${gone.length} "Tarleton" disabled (${gone.every(l => l.off)}), no underline (${gone[0]?.line}), cursor ${gone[0]?.cursor}, the text's colour (${gone[0]?.plain}); "Ogilvie" a link (${here[0]?.line}, ${here[0]?.cursor}); 60 Tab presses focus ${[...seen].join(', ')}, never Tarleton; a click on "Tarleton" opens no card (${e1.card}) and leaves Follow ${e1.follow}`);
  await row(12); await wait(300); await settle();
  const e2 = (await links('drawer')).find(l => l.text === 'Tarleton'), e3 = await where();
  await (await link('drawer', 'Tarleton')).click(); await wait(500);
  const e4 = await where(); await shot('5-on-field');
  ok(e2 && !e2.off && e2.line === 'underline' && pointed(e4, 'Tarleton', e3), `at "${e4.chapter}" Tarleton is on the field and his name is a link (disabled ${e2?.off}, ${e2?.line}); a click: ${says(e4, e3)}`);

  // 6: a name two units share stands for the one nearest the chapter's focus
  await open('bastogne@1944-12-19T14:00');
  const g0 = await p.evaluate(async name => {
    const sim = await import('./sim.js'), s = fg.state(), b = sim.normalizeBattle(await (await fetch('battles/bastogne/battle.json')).json()), ev = sim.eventAt(b, s.t);
    return { title: ev.title, us: b.units.filter(u => u.short === name).map(u => { const q = sim.unitAt(u, s.t); return { id: u.id, name: u.name, d: q ? Math.round(Math.hypot(q.x - ev.at[0], q.y - ev.at[1])) : null }; }) };
  }, 'Ryerson');
  const near = g0.us.filter(u => u.d != null).sort((a, b) => a.d - b.d)[0], g00 = await where();
  await (await link('drawer', 'Ryerson')).click(); await wait(500);
  const g1 = await where(); await shot('6-shared-name');
  ok(g0.us.length === 2 && near.id !== g0.us[0].id && g1.id === near.id && pointed(g1, 'Ryerson', g00),
    `Bastogne, "${g0.title}": "Ryerson" names ${g0.us.map(u => `${u.name} (${u.d} m from the focus)`).join(' and ')}; a click opens the card on "${g1.card}", the nearer and the second in the data`);

  // 7: the ring holds until the map is clicked or the chapter changes; with Follow off a click points the same way
  await open(COWPENS, false);
  await (await link('caption', 'Howard')).click(); await wait(300);
  const h0 = await where(), spot = await bare();
  if (spot) await p.mouse.click(...spot);
  await frames(3);
  const h1 = await where(); await shot('7-map-click');
  ok(h0.linked && h0.card && spot && h1.card === null && !h1.linked && still(h0, h1), `a click on the bare map at ${spot?.map(Math.round)} closes the card a story link opened ("${h0.card}" > ${h1.card}) and leaves the camera (${moved(h0, h1).px} px)`);
  await p.keyboard.press('f'); await wait(300);
  const k0 = await where();
  await (await link('caption', 'Howard')).click(); await wait(1000);
  const k1 = await where(); await shot('7-follow-off');
  ok(!k0.follow && pointed(k1, 'Howard', k0), `Follow off (f), a click on "Howard": ${says(k1, k0)}`);
  await p.click('#info-btn'); await frames(2);
  const i0 = await p.$$eval('#chapter-list .ch', rs => rs.findIndex(r => r.classList.contains('on')));
  await row(i0 + 1); await frames(3);
  const k2 = await where(); await shot('7-next-chapter');
  ok(k1.linked && k2.chapter !== k1.chapter && k2.card === null && !k2.linked && k2.id === null, `the next chapter's row ("${k1.chapter}" > "${k2.chapter}") closes the card the link opened (${k2.card}) and its ring (selected ${k2.id})`);

  // 8: an arrow at the window's edge points to the ringed unit when it is off the window, and goes when it is back;
  // a unit in sight but outside the clear rect, beside a panel, gets none
  await open(COWPENS, false);
  await (await link('caption', 'Howard')).click(); await wait(300);
  const z0 = await where();
  await p.mouse.move(...z0.at); for (let i = 0; i < 4; i++) { await p.mouse.wheel({ deltaY: -400 }); await frames(2); } // in close, so the map has room to pan
  const n0 = await where(), cx = (n0.clear.l + n0.clear.r) / 2; // each drag starts on bare map, clear of the card
  const dx = n0.at[0] < cx ? -1 : 1; // drag the unit out past the nearer side edge
  const side = dx > 0 ? LAPTOP.width - n0.clear.r : n0.clear.l; // the strip between the clear rect and the window's edge
  if (side > 60) { // drag the unit into that strip, in sight beside a panel
    const by = dx > 0 ? n0.clear.r + side / 2 - n0.at[0] : n0.at[0] - side / 2, [sx, sy] = await bare(dx < 0);
    await drag(sx, sy, dx * by, 0); await wait(300);
    const m1 = await where();
    if (!m1.inView && m1.seen) ok(!m1.arrow, `"${n0.short}" dragged to ${m1.at}, outside the clear rect (x ${Math.round(m1.clear.l)} to ${Math.round(m1.clear.r)}) but in sight, has no arrow (${m1.arrow})`);
    else console.log(`note: the strip beside the clear rect put "${n0.short}" at ${m1.at} (in the clear rect ${m1.inView}, in sight ${m1.seen}); the in-sight check did not run`);
    await drag(sx + dx * by, sy, -dx * by, 0); await wait(300);
  } else console.log(`note: the clear rect reaches within ${Math.round(side)} px of the window's edge; the in-sight check did not run`);
  let far = 0; // past the window's edge, in drags that each start on bare map and keep the pointer in the window
  for (let i = 0, m = await where(); i < 4 && m.seen; i++, m = await where()) {
    const [bx, by] = await bare(dx < 0), by2 = Math.min(dx > 0 ? LAPTOP.width - 20 - bx : bx - 20, dx > 0 ? LAPTOP.width - m.at[0] + 120 : m.at[0] + 120);
    await drag(bx, by, dx * by2, 0); await wait(300); far += by2;
  }
  const n1 = await where(); await shot('8-arrow');
  const edge = n1.arrow && (dx > 0 ? LAPTOP.width - n1.arrow[0] : n1.arrow[0]), [bl, bt, br2, bb] = n1.box; // the window's edge, as no panel stands there
  const clearOfCard = n1.arrow && !(n1.arrow[0] > bl - 12 && n1.arrow[0] < br2 + 12 && n1.arrow[1] > bt - 12 && n1.arrow[1] < bb + 12);
  ok(!n0.arrow && n1.card === n0.card && !n1.seen && n1.arrow && edge >= 0 && edge <= 40 && Math.sign(n1.at[0] - n1.arrow[0]) === dx && clearOfCard,
    `a ${Math.round(far)} px drag takes "${n0.short}" from ${n0.at} to ${n1.at}, off the window; the card stays ("${n1.card}", at ${n1.box}), and an arrow at ${n1.arrow} sits ${edge?.toFixed(0)} px in from the window's ${dx > 0 ? 'right' : 'left'} edge, pointing to the unit, clear of the card (${clearOfCard})`);
  for (let left = far; left > 0;) { const [bx, by] = await bare(dx > 0), d = Math.min(left, dx > 0 ? bx - 20 : LAPTOP.width - 20 - bx); await drag(bx, by, -dx * d, 0); await wait(300); left -= d; }
  const n2 = await where(); await shot('8-back');
  ok(n2.inView && !n2.arrow && n2.card === n0.card, `dragged back, the unit at ${n2.at} is in view and the arrow is gone (${n2.arrow})`);

  // 9: the ring pulses slowly; under reduced motion it holds steady
  const pulse = async () => { // the map canvas round the unit, read twice 1.5 s apart: the panels and the skin's ambient layers are left out
    const a = await where(), grab = () => p.evaluate(([x, y]) => {
      const c = document.querySelector('#map'), k = c.width / innerWidth, d = c.getContext('2d').getImageData((x - 70) * k, (y - 70) * k, 140 * k, 140 * k).data;
      let h = 0; for (let i = 0; i < d.length; i++) h = (h * 31 + d[i]) | 0; return h;
    }, a.at);
    const A = await grab(); await wait(1500); return A !== (await grab());
  };
  await open(COWPENS, false);
  await p.keyboard.press('f'); // Follow off, so the camera holds exactly still: its spring keeps creeping by a hair
  await (await link('caption', 'Howard')).click(); await wait(3000); // the layer re-engraves a moment after the camera stops
  const beats = await pulse();
  await p.emulateMediaFeatures([{ name: 'prefers-reduced-motion', value: 'reduce' }]);
  await open(COWPENS, false);
  await p.keyboard.press('f'); // Follow off, so the camera holds exactly still: its spring keeps creeping by a hair
  await (await link('caption', 'Howard')).click(); await wait(3000); // the layer re-engraves a moment after the camera stops
  const steady = !(await pulse()), r1 = await where(); await shot('9-steady');
  ok(beats && steady && r1.linked, `paused, the ring round "${r1.short}" changes over 1.5 s, half a pulse (${beats}); under reduced motion it holds steady (${steady})`);
  await p.emulateMediaFeatures([{ name: 'prefers-reduced-motion', value: 'no-preference' }]);

  // 10: the caption pages as plain text pages it, which is how origin/main paged before names were buttons. The caption
  // shows the narration script where a chapter has one, so its own words are paged as plain text and compared
  for (const v of [LAPTOP, SMALL]) {
    await p.setViewport(v);
    for (const id of PAGED) {
      await open(await atStart(base, id));
      const n = (await p.$$('#chapter-list .ch > button')).length, bad = [], counts = { open: [], closed: [] };
      let withLinks = 0;
      for (let i = 0; i < n; i++) for (const drawer of ['open', 'closed']) {
        if (drawer === 'open') { if (!(await p.$eval('#top', t => t.classList.contains('open')))) await p.click('#info-btn'); await row(i); } else await p.click('#top-close');
        await frames(2);
        const r = await p.evaluate(async () => {
          const { paginate } = await import('./sim.js'), strip = document.querySelector('#cap-text'), shown = [...strip.children].map(q => q.textContent), probe = document.createElement('p');
          strip.append(probe); // the last child, as origin/main's probe was
          const max = 3 * parseFloat(getComputedStyle(probe).lineHeight) + 1, plain = paginate(shown.join(' '), s => { probe.textContent = s; return probe.offsetHeight <= max; });
          probe.remove();
          return { shown, plain, links: strip.querySelectorAll('.unit-link').length, title: document.querySelector('#cap-title').textContent };
        });
        counts[drawer].push(`${r.plain.length}>${r.shown.length}`); if (r.links && drawer === 'closed') withLinks++;
        if (JSON.stringify(r.shown) !== JSON.stringify(r.plain)) bad.push(`"${r.title}" drawer ${drawer}: ${r.plain.length} pages as plain text, ${r.shown.length} shown`);
      }
      ok(!bad.length && counts.closed.length === n && withLinks > 0, `${vt(v)} ${id}: all ${n} chapters (${withLinks} with names) page as plain text does, drawer closed (plain>shown ${counts.closed.join(' ')}) and open (${counts.open.join(' ')})${bad.length ? '; but ' + bad.slice(0, 4).join('; ') : ''}`);
    }
  }
  await p.setViewport(LAPTOP);

  // 11: each skin shows a name as its story's text with a dotted underline, as wide as plain text; a hover inks it solid;
  // a click on a caption name rings its unit in the skin's colours, or points the arrow to it
  const dress = scope => p.$$eval(SCOPE[scope], bs => bs.filter(b => !b.disabled).map(b => {
    const cs = getComputedStyle(b), ps = getComputedStyle(b.parentElement), ink = document.createElement('i'), span = document.createElement('span');
    ink.style.color = 'var(--accent)'; span.textContent = b.textContent; span.style.whiteSpace = 'nowrap'; b.after(span, ink); // the same words as plain text, on one line as the button is
    const out = { text: b.textContent, differs: ['fontFamily', 'fontSize', 'fontWeight', 'fontStyle', 'lineHeight', 'letterSpacing', 'textTransform', 'color'].filter(k => cs[k] !== ps[k]),
      bare: cs.backgroundImage === 'none' && cs.backgroundColor === 'rgba(0, 0, 0, 0)' && cs.borderTopWidth === '0px' && cs.boxShadow === 'none' && cs.paddingLeft === '0px' && cs.paddingTop === '0px' && cs.minHeight === '0px',
      line: `${cs.textDecorationLine} ${cs.textDecorationStyle}`, color: cs.color, accent: getComputedStyle(ink).color, wide: +(b.getBoundingClientRect().width - span.getBoundingClientRect().width).toFixed(2), hover: b.matches(':hover') };
    span.remove(); ink.remove();
    return out;
  }));
  for (const [skin, hash, title] of SKINS) {
    await open(hash);
    const st = await p.evaluate(() => ({ skin: document.body.className.match(/theme-(\S+)/)?.[1], title: document.querySelector('#cap-title').textContent }));
    const el = (await p.$$(SCOPE.drawer + ':enabled'))[0], bx = el && await el.boundingBox();
    const cold = await dress('drawer');
    if (bx) { await p.mouse.move(bx.x + bx.width / 2, bx.y - 40); await p.mouse.move(bx.x + bx.width / 2, bx.y + bx.height / 2, { steps: 4 }); } // onto the name in steps: one jump after a fresh load may not hover
    await frames(2);
    await shot(`11-${skin}-drawer`); // before the measuring, which moves the text under the pointer for a moment
    const hot = (await dress('drawer')).find(l => l.hover);
    await p.mouse.move(700, 300); await p.click('#top-close'); await frames(3); await wait(500);
    const cap = await dress('caption'); await shot(`11-${skin}-caption`);
    const plain = l => !l.differs.length && l.bare && l.line === 'underline dotted' && Math.abs(l.wide) < 0.05, odd = [...cap, ...cold].filter(l => !plain(l));
    ok(st.skin === skin && st.title === title && cap.length && cold.length && !odd.length && hot && hot.line === 'underline solid' && hot.color === hot.accent,
      `${skin}, "${st.title}": ${cap.length} names on the caption page (${cap.map(l => l.text).join(', ')}) and ${cold.length} in the open row, each in the story's face, size, case and colour, with no button dress, ${cap[0]?.line}, ${cap[0]?.wide} px wider than plain text${odd.length ? '; but ' + JSON.stringify(odd) : ''}; hovered, "${hot?.text}" is ${hot?.line} in ${hot?.color} (accent ${hot?.accent})`);
    const first = cap.find(l => !l.off);
    if (first) await (await link('caption', first.text)).click();
    await wait(600);
    const rg = await where(); await shot(`11-${skin}-ring`);
    ok(first && rg.short === first.text && rg.linked && (rg.seen ? !rg.arrow : !!rg.arrow), `${skin}: a click on "${first?.text}" rings ${rg.name} at ${rg.at} (${rg.seen ? 'in sight, no arrow' : `out of sight, the arrow at ${rg.arrow}`}); see unit-links-11-${skin}-ring.png`);
  }
  // 12: immersive mode's tilted view lays the ring on the ground under the unit, and points the arrow from where the unit
  // stands in that view
  await open('cowpens@07:30', false);
  await (await link('caption', 'Howard')).click(); await wait(300);
  await p.keyboard.press('i');
  const tilted = await p.waitForFunction(() => fg.three().tilt === 1, { timeout: 15000 }).then(() => true, () => false); await wait(500);
  const t0 = await p.evaluate(() => ({ s: fg.state(), at: fg.at(fg.state().selected) })); await shot('12-tilted');
  ok(tilted && t0.s.selected === 'howard' && t0.s.linked && t0.at && !t0.s.arrow,
    `immersive mode tilts the view (${tilted}); the ring stays on "${t0.s.selected}" (from the story ${t0.s.linked}), which stands at ${t0.at?.map(Math.round)} in the tilted view, with no arrow (${t0.s.arrow})`);
  const h = t0.at.map(Math.round);
  await p.mouse.move(...h); for (let i = 0; i < 4; i++) { await p.mouse.wheel({ deltaY: -400 }); await frames(2); } // in close, so the map has room to pan
  await drag(200, 700, 1100, 0); await wait(500);
  const t1 = await p.evaluate(() => ({ s: fg.state(), at: fg.at(fg.state().selected) })); await shot('12-tilted-arrow');
  ok(t1.s.selected === 'howard' && t1.s.arrow && t1.s.arrow[0] > 768 && (!t1.at || t1.at[0] > LAPTOP.width),
    `a 1100 px drag right takes Howard out of the tilted view (${t1.at ? t1.at.map(Math.round) : 'out of sight'}); an arrow at ${t1.s.arrow?.map(Math.round)} points right, toward it`);
  await p.keyboard.press('Escape'); await frames(2);

  const brk = await p.evaluate(() => { // for the ADR: whether a name of two words breaks across lines as plain text does
    const rects = tag => {
      const q = document.createElement('p'), e = document.createElement(tag), w = document.createElement('span');
      e.className = 'unit-link'; e.textContent = 'Texas Brigade'; w.textContent = 'aaaa Texas'; q.style.textAlign = 'left'; q.append(w); document.querySelector('#cap-text').append(q);
      q.style.width = `${w.getBoundingClientRect().width + 6}px`; w.replaceWith('aaaa ', e);
      const n = e.getClientRects().length; q.remove(); return n;
    };
    return { button: rects('button'), span: rects('span') };
  });
  console.log(`note a two-word name where the line ends between its words: ${brk.button} line box(es) as a button, ${brk.span} as plain text`);

  ok(!errs.length, `no page errors${errs.length ? ': ' + errs.join(' | ') : ''}`);
  await br.close();
})().catch(e => { console.log('FAIL ' + e.message); process.exit(1); });
