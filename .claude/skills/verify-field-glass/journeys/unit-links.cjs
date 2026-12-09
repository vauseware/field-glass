// Unit names in the story as links (ADR-0019): a click on a name in the caption strip or the drawer's chapter story flies
// the camera to the unit and opens its card; Tab with Enter or Space does the same; Follow goes off and the camera
// holds where the unit stood; a name whose unit is off the field is plain text; a shared name stands for the unit
// nearest the chapter's focus; a drag or Follow coming on ends the flight; reduced motion cuts; the caption pages as
// plain text pages it; each skin shows a name as text with a dotted underline.
// Run: bash fg.sh drive <dir> journeys/unit-links.cjs
const puppeteer = require('puppeteer-core');
const [exe, base, dir] = process.argv.slice(2);
const atStart = async (base, id) => `${id}@${(await (await fetch(`${base}battles/${id}/battle.json`)).json()).start.replace(' ', 'T')}`; // a bare link opens on the cover; its start time opens paused with the drawer open
const ok = (c, m) => console.log(`${c ? 'PASS' : 'FAIL'} ${m}`);
const wait = ms => new Promise(r => setTimeout(r, ms));
const LAPTOP = { width: 1536, height: 830, deviceScaleFactor: 1.25 }, SMALL = { width: 1280, height: 700, deviceScaleFactor: 1.5 };
const vt = v => `${v.width}x${v.height}`;
const ANTIETAM = 'antietam@1862-09-17T08:00'; // "Greene to the Dunker Church": Tyndale and Stainrook on its first page
const SKINS = [['revolution', 'cowpens@07:03', 'Tarleton deploys'], ['war-of-1812', 'chippawa@17:30', 'The charge'], ['civil-war', ANTIETAM, 'Greene to the Dunker Church'],
  ['ww1', 'somme@1916-07-01T09:08', 'The Newfoundlanders'], ['ww2', 'bastogne@1944-12-18T23:00', 'Noville']];
const PAGED = ['antietam', 'bastogne'];

(async () => {
  const br = await puppeteer.launch({ executablePath: exe, headless: 'shell', args: ['--no-sandbox'] });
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
    await wait(1500); // Follow settles on the chapter, so a move after this is the link's
  };
  const row = async i => (await p.$$('#chapter-list .ch > button'))[i].click();
  const SCOPE = { caption: '#cap-text > p:not([hidden]) .unit-link', drawer: '#chapter-list .ch.on .unit-link' };
  const link = async (scope, name) => (await p.evaluateHandle((sel, name) => [...document.querySelectorAll(sel)].find(b => b.textContent === name), SCOPE[scope], name)).asElement();
  const links = scope => p.$$eval(SCOPE[scope], bs => bs.map(b => { const cs = getComputedStyle(b); return { text: b.textContent, off: b.disabled, line: cs.textDecorationLine, cursor: cs.cursor, plain: cs.color === getComputedStyle(b.parentElement).color }; }));
  const arrive = () => p.waitForFunction(() => !fg.state().flying, { polling: 'raf', timeout: 10000 });
  const flying = () => p.evaluate(() => fg.state().flying);
  // The unit on the card, where its record puts it on screen (sim.js, worked out here), and the clear rect's centre.
  const where = () => p.evaluate(async () => {
    const sim = await import('./sim.js'), s = fg.state(), id = location.hash.slice(1).split(/[@,]/)[0];
    const b = ((window.jb ??= {})[id] ??= sim.normalizeBattle(await (await fetch(`battles/${id}/battle.json`)).json()));
    const u = b.units.find(u => u.id === s.selected), q = u && sim.unitAt(u, s.t), c = s.clear, cx = (c.l + c.r) / 2, cy = (c.t + c.b) / 2;
    const x = q && (q.x - s.cam.x) * s.cam.zoom + innerWidth / 2, y = q && (s.cam.y - q.y) * s.cam.zoom + innerHeight / 2, sh = q && sim.shape(u, q, b.menPerDot);
    const shows = el => { const cs = getComputedStyle(el); return cs.visibility !== 'hidden' && +cs.opacity > 0; };
    const under = !q ? [] : [...document.querySelectorAll('[data-clear]')].filter(el => { const r = el.getBoundingClientRect(); return shows(el) && x >= r.left && x <= r.right && y >= r.top && y <= r.bottom; }).map(el => '#' + el.id);
    return { id: s.selected, name: u?.name, short: u?.short, card: document.querySelector('#card').classList.contains('show') ? document.querySelector('#card-name').textContent : null,
      follow: s.follow, flying: s.flying, playing: s.playing, t: s.t, cam: s.cam, zoom: +s.cam.zoom.toFixed(3), off: q ? +Math.hypot(x - cx, y - cy).toFixed(1) : null,
      at: q && [Math.round(x), Math.round(y)], centre: [Math.round(cx), Math.round(cy)], clearL: Math.round(c.l), body: sh && Math.round(Math.max(sh.F, sh.ranks * sh.rankD) * s.cam.zoom), under,
      drawer: document.querySelector('#top').classList.contains('open'), drawerR: Math.round(document.querySelector('#top').getBoundingClientRect().right) };
  });
  const record = () => p.evaluate(() => { window.frec = []; const f = () => { const s = fg.state(); frec.push({ now: performance.now(), x: s.cam.x, y: s.cam.y, z: s.cam.zoom, fly: s.flying }); requestAnimationFrame(f); }; requestAnimationFrame(f); });
  const flown = () => p.evaluate(() => { const F = frec.filter(r => r.fly); return { n: F.length, secs: F.length ? +((F.at(-1).now - F[0].now) / 1000).toFixed(2) : 0 }; });
  const landed = (a, name, was) => a.short === name && a.card === a.name && !a.follow && !a.flying && a.off <= 3 && !a.under.length && a.zoom >= was.zoom - 0.001 && (a.zoom === was.zoom || a.zoom === 12 || Math.abs(a.body - 120) <= 2);
  const says = (a, was) => `the card reads "${a.card}" (was ${was.card}), Follow ${was.follow} > ${a.follow}, the unit at ${a.at} is ${a.off} px from the clear rect's centre ${a.centre}${was.off == null ? '' : ` (was ${was.off} px)`}, under ${a.under.join(' ') || 'no panel'}, zoom ${was.zoom} > ${a.zoom}, its body ${a.body} px long`;
  await p.goto(base, { waitUntil: 'networkidle0' }); await p.evaluate(() => localStorage.clear());

  // 1: a click on a name in the caption flies to the unit and opens its card; the camera then holds
  await open(ANTIETAM, false);
  const a0 = await where(), capLinks = await links('caption');
  await record(); await (await link('caption', 'Tyndale')).click();
  const fly1 = await flying(); await arrive(); await wait(300);
  const a1 = await where(), f1 = await flown(); await shot('1-caption-click');
  ok(capLinks.some(l => l.text === 'Tyndale' && !l.off) && a0.card === null && a0.follow && fly1 && landed(a1, 'Tyndale', a0) && f1.n >= 20 && f1.secs < 3,
    `Antietam at 8 AM, a click on "Tyndale" in the caption (links ${capLinks.map(l => l.text).join(', ')}): ${says(a1, a0)}; the camera eased over ${f1.n} frames in ${f1.secs} s`);
  await p.click('#play'); await wait(1500); await p.click('#play'); await frames(2);
  const a1b = await where();
  ok(a1b.t > a1.t && a1b.cam.x === a1.cam.x && a1b.cam.y === a1.cam.y && a1b.cam.zoom === a1.cam.zoom && !a1b.follow && a1b.card === a1.card,
    `1.5 s of play moves the clock ${Math.round(a1b.t - a1.t)} s and the camera not at all (${a1.cam.x.toFixed(1)}, ${a1.cam.y.toFixed(1)} before and after): it holds where the unit stood, now ${a1b.off} px away, Follow ${a1b.follow}, the card still "${a1b.card}"`);

  // 2: Tab reaches a name; Enter and Space fly to it, and Space does not start play
  await open(ANTIETAM, false);
  const b0 = await where();
  const focused = () => p.evaluate(() => { const el = document.activeElement, cs = getComputedStyle(el); return { link: el.matches('#cap-text .unit-link'), text: el.textContent, ring: `${cs.outlineWidth} ${cs.outlineStyle}` }; });
  let tabs = 0, f2 = await focused();
  while (!f2.link && tabs < 30) { await p.keyboard.press('Tab'); tabs++; f2 = await focused(); }
  await shot('2-focus');
  await p.keyboard.press('Enter'); const fly2 = await flying(); await arrive(); await wait(300);
  const b1 = await where();
  ok(f2.link && f2.ring === '2px solid' && fly2 && landed(b1, f2.text, b0), `${tabs} Tab presses from the info button focus "${f2.text}" in the caption with the page's ring (${f2.ring}); Enter: ${says(b1, b0)}`);
  await p.keyboard.press('Tab'); const f2b = await focused();
  await p.keyboard.press('Space'); const fly2b = await flying(); await arrive(); await wait(300);
  const b2 = await where(); await shot('2-space');
  ok(f2b.link && f2b.text !== f2.text && fly2b && landed(b2, f2b.text, b1) && !b2.playing, `Tab again focuses "${f2b.text}"; Space: ${says(b2, b1)}; play stays off (${b2.playing})`);

  // 3: a name in the drawer's chapter story, with the drawer open
  await open(ANTIETAM);
  const c0 = await where();
  await (await link('drawer', 'Stainrook')).click(); const fly3 = await flying(); await arrive(); await wait(300);
  const c1 = await where(); await shot('3-drawer-click');
  ok(c0.drawer && c1.drawer && fly3 && landed(c1, 'Stainrook', c0) && c1.clearL >= c1.drawerR && c1.at[0] > c1.drawerR,
    `the drawer open (${c1.drawer}), a click on "Stainrook" in the open row's story: ${says(c1, c0)}; the clear rect starts at ${c1.clearL}, right of the drawer (${c1.drawerR}), which stays open`);

  // 4: a name whose unit is off the field is plain text and no control; it is a link again when the unit is on the field
  await open('cowpens@06:52');
  const d0 = [...(await links('drawer')), ...(await links('caption'))], gone = d0.filter(l => l.text === 'Tarleton'), here = d0.filter(l => l.text === 'Ogilvie');
  const seen = new Set();
  for (let i = 0; i < 60; i++) { await p.keyboard.press('Tab'); const f = await p.evaluate(() => (document.activeElement.matches('.unit-link') ? document.activeElement.textContent : null)); if (f) seen.add(f); }
  const box = await (await link('drawer', 'Tarleton')).boundingBox();
  await p.mouse.click(box.x + box.width / 2, box.y + box.height / 2); await frames(3);
  const d1 = await where(); await shot('4-off-field');
  ok(gone.length && gone.every(l => l.off && l.line === 'none' && l.cursor === 'default' && l.plain) && here.length && here.every(l => !l.off && l.line === 'underline' && l.cursor === 'pointer') && seen.has('Ogilvie') && !seen.has('Tarleton') && d1.card === null && d1.follow,
    `Cowpens at 6:52, Tarleton not yet on the field: ${gone.length} "Tarleton" disabled (${gone.every(l => l.off)}), no underline (${gone[0]?.line}), cursor ${gone[0]?.cursor}, the text's colour (${gone[0]?.plain}); "Ogilvie" a link (${here[0]?.line}, ${here[0]?.cursor}); 60 Tab presses focus ${[...seen].join(', ')}, never Tarleton; a click on "Tarleton" opens no card (${d1.card}) and leaves Follow ${d1.follow}`);
  await row(12); await wait(1500);
  const d2 = (await links('drawer')).find(l => l.text === 'Tarleton'), d3 = await where();
  await (await link('drawer', 'Tarleton')).click(); await arrive(); await wait(300);
  const d4 = await where(); await shot('4-on-field');
  ok(d2 && !d2.off && d2.line === 'underline' && landed(d4, 'Tarleton', d3), `at "${await p.$eval('#cap-title', e => e.textContent)}" Tarleton is on the field and his name is a link (disabled ${d2?.off}, ${d2?.line}); a click: ${says(d4, d3)}`);

  // 5: a name two units share stands for the one nearest the chapter's focus
  await open('bastogne@1944-12-19T14:00');
  const e0 = await p.evaluate(async name => {
    const sim = await import('./sim.js'), s = fg.state(), b = sim.normalizeBattle(await (await fetch('battles/bastogne/battle.json')).json()), ev = sim.eventAt(b, s.t);
    return { title: ev.title, us: b.units.filter(u => u.short === name).map(u => { const q = sim.unitAt(u, s.t); return { id: u.id, name: u.name, d: q ? Math.round(Math.hypot(q.x - ev.at[0], q.y - ev.at[1])) : null }; }) };
  }, 'Ryerson');
  const near = e0.us.filter(u => u.d != null).sort((a, b) => a.d - b.d)[0], e00 = await where();
  await (await link('drawer', 'Ryerson')).click(); await arrive(); await wait(300);
  const e1 = await where(); await shot('5-shared-name');
  ok(e0.us.length === 2 && near.id !== e0.us[0].id && e1.id === near.id && landed(e1, 'Ryerson', e00),
    `Bastogne, "${e0.title}": "Ryerson" names ${e0.us.map(u => `${u.name} (${u.d} m from the focus)`).join(' and ')}; a click opens the card on "${e1.card}", the nearer and the second in the data`);

  // 6: a drag during the flight ends it, and so does Follow coming on
  await open(ANTIETAM, false);
  await (await link('caption', 'Tyndale')).click(); await arrive(); // away first, so the next flight has far to go
  const g0 = await where();
  await (await link('caption', 'Stainrook')).click(); await frames(3);
  const mid = await where(), mx = mid.centre[0] + 200, my = mid.centre[1] - 150;
  await p.mouse.move(mx, my); await p.mouse.down();
  for (let i = 1; i <= 5; i++) await p.mouse.move(mx + 30 * i, my);
  await p.mouse.up();
  const g1 = await where(); await record(); await wait(700);
  const still = await p.evaluate(() => new Set(frec.map(r => `${r.x},${r.y},${r.z}`)).size), g2 = await where(); await shot('6-drag');
  ok(mid.flying && mid.short === 'Stainrook' && !g1.flying && still === 1 && g2.off > 40 && !g2.follow && g2.card === g2.name,
    `a click on "Stainrook" from Tyndale (${g0.off} px off centre): flying after 3 frames (${mid.flying}), ${mid.off} px to go; a 150 px drag ends the flight (flying ${g1.flying}); over the next 0.7 s the camera takes ${still} position, the unit left ${g2.off} px from the centre, Follow ${g2.follow}, the card "${g2.card}"`);
  await (await link('caption', 'Tyndale')).click(); await frames(3); const h0 = await where();
  await p.keyboard.press('f'); await frames(3); const h1 = await where();
  ok(h0.flying && !h0.follow && !h1.flying && h1.follow, `a click on "Tyndale": flying (${h0.flying}), Follow ${h0.follow}; f turns Follow on (${h1.follow}) and ends the flight (flying ${h1.flying})`);

  // 7: reduced motion cuts to the unit
  await p.emulateMediaFeatures([{ name: 'prefers-reduced-motion', value: 'reduce' }]);
  await open(ANTIETAM, false);
  const r0 = await where();
  await (await link('caption', 'Tyndale')).click();
  const r1 = await where();
  ok(landed(r1, 'Tyndale', r0), `reduced motion, a click on "Tyndale": no flight (flying ${r1.flying}); at once ${says(r1, r0)}`);
  await p.emulateMediaFeatures([{ name: 'prefers-reduced-motion', value: 'no-preference' }]);

  // 8: the caption pages as plain text pages it, which is how origin/main paged before names were buttons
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
          const max = 3 * parseFloat(getComputedStyle(probe).lineHeight) + 1, plain = paginate(document.querySelector('#chapter-list .ch.on > p').textContent, s => { probe.textContent = s; return probe.offsetHeight <= max; });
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

  // 9: each skin shows a name as its story's text with a dotted underline, as wide as plain text; a hover inks it solid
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
    await shot(`9-${skin}-drawer`); // before the measuring, which moves the text under the pointer for a moment
    const hot = (await dress('drawer')).find(l => l.hover);
    await p.mouse.move(700, 300); await p.click('#top-close'); await frames(3); await wait(500);
    const cap = await dress('caption'); await shot(`9-${skin}-caption`);
    const plain = l => !l.differs.length && l.bare && l.line === 'underline dotted' && Math.abs(l.wide) < 0.05, odd = [...cap, ...cold].filter(l => !plain(l));
    ok(st.skin === skin && st.title === title && cap.length && cold.length && !odd.length && hot && hot.line === 'underline solid' && hot.color === hot.accent,
      `${skin}, "${st.title}": ${cap.length} names on the caption page (${cap.map(l => l.text).join(', ')}) and ${cold.length} in the open row, each in the story's face, size, case and colour, with no button dress, ${cap[0]?.line}, ${cap[0]?.wide} px wider than plain text${odd.length ? '; but ' + JSON.stringify(odd) : ''}; hovered, "${hot?.text}" is ${hot?.line} in ${hot?.color} (accent ${hot?.accent})`);
  }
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
