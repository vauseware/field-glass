// The battle chrome: the scrubber's width and the bar's height, the clear rect right of the margin and above the bar,
// the clock at the head of the margin, the Follow switch beside it, the k and l keys as one line on the bar and the
// shortcuts panel, a [×] and Esc on every panel, Settings as an icon, a tick a chapter with the tip that names it, every
// caption page fitting the margin, and the volume sliders by pointer, keys and reload.
// Run: bash fg.sh drive <dir> journeys/chrome.cjs
const puppeteer = require('puppeteer-core');
const [exe, base, dir] = process.argv.slice(2);
const atStart = async (base, id) => `${id}@${(await (await fetch(`${base}battles/${id}/battle.json`)).json()).start.replace(' ', 'T')}`; // a bare link opens on the cover; its start time opens paused with the drawer open
const ok = (c, m) => console.log(`${c ? 'PASS' : 'FAIL'} ${m}`);
const LAPTOP = { width: 1536, height: 830, deviceScaleFactor: 1.25 }, SMALL = { width: 1280, height: 700, deviceScaleFactor: 1.5 };
const vt = v => `${v.width}x${v.height}`;
const TICKS = ['sidi-bou-zid', 'new-orleans', 'antietam', 'somme'];

(async () => {
  const br = await puppeteer.launch({ executablePath: exe, headless: 'shell', args: ['--no-sandbox'] });
  const p = await br.newPage(); await p.setViewport(LAPTOP);
  await p.evaluateOnNewDocument(() => { try { localStorage.setItem('fieldglass.dedication', 'seen'); } catch {} }); // a fresh profile is a first visit; dedication.cjs owns the overlay
  const errs = []; p.on('pageerror', e => errs.push(e.message));
  await p.emulateMediaFeatures([{ name: 'prefers-reduced-motion', value: 'reduce' }]); // page turns and fades land at once
  const shot = n => p.screenshot({ path: `${dir}/chrome-${n}.png` });
  const frames = n => p.evaluate(n => new Promise(r => { const f = () => (--n ? requestAnimationFrame(f) : r()); requestAnimationFrame(f); }), n);
  const open = async hash => {
    await p.goto('about:blank'); await p.goto(`${base}#${hash}`, { waitUntil: 'domcontentloaded' });
    await p.waitForFunction(() => window.fg && document.querySelector('#splash').hidden && document.querySelector('#title').textContent !== 'Loading…', { timeout: 60000 });
    await p.evaluate(() => document.fonts.ready); await frames(3);
  };
  const titles = () => p.$$eval('#chapter-list .ch > button', bs => bs.map(b => b.lastChild.textContent)); // in the page's order, by time
  const row = async i => (await p.$$('#chapter-list .ch > button'))[i].click();
  const box = sel => p.$eval(sel, el => { const r = el.getBoundingClientRect(); return { l: r.left, t: r.top, r: r.right, b: r.bottom, w: r.width, h: r.height }; });

  // 1-3: the scrubber, the bar, the clear rect and the clock's place
  for (const v of [LAPTOP, SMALL]) {
    await p.setViewport(v);
    await open('antietam@1862-09-17T08:00'); await p.click('#top-close'); await frames(3); await new Promise(r => setTimeout(r, 600));
    const scrub = await box('#scrub'), bar = await box('#bar'), clock = await box('#clock-box'), margin = await box('#top'), cap = await box('#caption');
    const need = v.width === 1536 ? 800 : 545; // the speaker (battle sound) costs the scrubber its 44 px and a gap
    ok(scrub.w >= need && bar.h <= 60, `${vt(v)}: the scrubber is ${Math.round(scrub.w)} px wide (at least ${need}), the bar ${bar.h} px high (at most 60)`);
    ok(clock.l >= 0 && clock.t >= 0 && clock.r <= margin.r + 0.5 && clock.b <= cap.t, `${vt(v)}: the clock sits at the head of the margin (${Math.round(clock.l)} to ${Math.round(clock.r)} of ${Math.round(margin.r)} px, down to ${Math.round(clock.b)}), above the caption (from ${Math.round(cap.t)})`);
    const sw = await p.evaluate(() => { const f = document.querySelector('#follow'); return { onClock: !!f.closest('#clock-box'), label: f.closest('label').textContent.trim(), on: f.checked, role: f.getAttribute('role'), key: f.getAttribute('aria-keyshortcuts') }; });
    const swBox = await box('label:has(#follow)'); sw.h = Math.round(swBox.h);
    ok(sw.onClock && sw.label === 'Follow' && sw.role === 'switch' && sw.key === 'F' && sw.on && sw.h >= 44 && swBox.r <= clock.r + 0.5,
      `${vt(v)}: "${sw.label}" is a switch on the clock (${sw.onClock}, role ${sw.role}, key ${sw.key}), ${sw.h} px high, inside it (${Math.round(swBox.r)} of ${Math.round(clock.r)} px), on by default (${sw.on})`);
    const clear = await p.evaluate(() => fg.state().clear), pct = 100 * (1 - ((clear.r - clear.l) * (clear.b - clear.t)) / (v.width * v.height));
    await shot(`1-antietam-0800-${vt(v)}`);
    ok(Math.abs(clear.l - margin.r) < 1 && clear.t === 0 && clear.r === v.width && Math.abs(clear.b - bar.t) < 1 && cap.r <= margin.r + 0.5 && cap.b <= bar.t,
      `${vt(v)} Antietam at 8 AM, drawer closed: the clear rect is the window right of the margin (${Math.round(clear.l)} px) and above the bar (${Math.round(clear.b)} px), and the caption lies in the margin; the margin and the bar take ${pct.toFixed(1)}% of the window`);
  }

  // 3a: a click on the Follow switch turns it off and on, as f does, even with the switch focused
  await p.setViewport(LAPTOP);
  await open('antietam@1862-09-17T08:00,play');
  const fol = () => p.evaluate(() => fg.state().follow);
  const f0 = await fol(); await p.click('label:has(#follow)'); const f1 = await fol(); await shot('3a-follow'); await p.click('label:has(#follow)'); const f2 = await fol();
  await p.keyboard.press('f'); const f3 = await fol(); await p.keyboard.press('f'); const f4 = await fol();
  ok(f0 && !f1 && f2 && !f3 && f4, `a click on the Follow switch turns Follow off (${!f1}) and on again (${f2}); f with the switch focused does the same (${!f3}, ${f4})`);

  // 3b: the margin's head is the title and the Chapters button; it opens the drawer over the margin, with Chapters, Details and Sources at its head
  await p.setViewport(LAPTOP);
  await open('antietam@1862-09-17T08:00'); await p.click('#top-close'); await frames(2);
  const chip = await p.evaluate(() => ({ kids: [...document.querySelectorAll('#top .top-head > *')].filter(el => el.checkVisibility()).map(el => el.id || el.tagName.toLowerCase()),
    name: document.querySelector('#info-btn').getAttribute('aria-label'), text: document.querySelector('#info-btn').textContent.trim(), exp: document.querySelector('#info-btn').getAttribute('aria-expanded') }));
  await p.click('#info-btn'); await frames(2);
  const closedW = (await box('#top')).w;
  const drawer = await p.evaluate(() => ({ w: document.querySelector('#top').getBoundingClientRect().width, menu: [...document.querySelectorAll('#top .chapter-menu button')].map(b => b.textContent),
    pressed: [...document.querySelectorAll('#top .chapter-menu button')].map(b => b.getAttribute('aria-pressed')).join(), clear: fg.state().clear.l,
    exp: document.querySelector('#info-btn').getAttribute('aria-expanded'), focus: document.activeElement.id }));
  await shot('3b-drawer');
  ok(chip.kids.join() === 'div,info-btn' && chip.name === 'Details and chapters' && chip.text === 'Chapters' && chip.exp === 'false',
    `the margin's head holds the title and #info-btn (${chip.kids.join(', ')}; "${chip.text}", named "${chip.name}", aria-expanded ${chip.exp})`);
  ok(Math.abs(drawer.w - closedW) < 1 && Math.abs(drawer.clear - drawer.w) < 1 && drawer.menu.join() === 'Chapters,Details,Sources' && drawer.pressed === 'true,false,false' && drawer.exp === 'true' && drawer.focus === 'top-close',
    `the button opens the drawer over the margin, ${Math.round(drawer.w)} px wide as the margin is (${Math.round(closedW)}), so the map does not move (clear rect from ${Math.round(drawer.clear)} px); aria-expanded ${drawer.exp}, focus on #${drawer.focus}; its menu reads ${drawer.menu.join(', ')} with Chapters chosen (${drawer.pressed})`);

  // 3c: Full screen on the bar, after Settings: its name and pressed state follow the browser's full screen
  await p.click('#top-close'); await frames(2);
  const fsBtn = () => p.$eval('#fullscreen-btn', b => ({ label: b.getAttribute('aria-label'), pressed: b.getAttribute('aria-pressed'), fs: !!document.fullscreenElement, hidden: b.hidden,
    after: b.previousElementSibling.id, calls: window.fsCalls ?? 0 }));
  await p.evaluate(() => { const rq = Element.prototype.requestFullscreen; Element.prototype.requestFullscreen = function (...a) { window.fsCalls = (window.fsCalls ?? 0) + 1; return rq.apply(this, a); }; });
  const fs0 = await fsBtn();
  await p.click('#fullscreen-btn'); await new Promise(r => setTimeout(r, 600)); const fs1 = await fsBtn(); await shot('3c-fullscreen');
  await p.click('#fullscreen-btn'); await new Promise(r => setTimeout(r, 600)); const fs2 = await fsBtn();
  ok(!fs0.hidden && fs0.after === 'sound-btn' && fs0.label === 'Full screen' && fs0.pressed === 'false', `#fullscreen-btn shows after #${fs0.after}, named "${fs0.label}", aria-pressed ${fs0.pressed}`);
  if (fs1.fs) ok(fs1.label === 'Exit full screen' && fs1.pressed === 'true' && !fs2.fs && fs2.label === 'Full screen' && fs2.pressed === 'false',
    `a click goes full screen ("${fs1.label}", aria-pressed ${fs1.pressed}); a second click leaves it (full screen ${fs2.fs}, "${fs2.label}", aria-pressed ${fs2.pressed})`);
  else ok(fs1.calls === 1 && fs1.label === 'Full screen' && fs1.pressed === 'false',
    `headless refused full screen, so only the request is proven: a click called requestFullscreen ${fs1.calls} time(s), and the button still reads "${fs1.label}", aria-pressed ${fs1.pressed}`);

  // 3d: the k and l line on the bar, the shortcuts panel, a [×] on every panel, and Settings as an icon
  await open('antietam@1862-09-17T08:00'); await p.click('#top-close'); await frames(2);
  const blur = () => p.evaluate(() => document.activeElement?.blur());
  const isOpen = sel => p.$eval(sel, el => el.tagName === 'DIALOG' ? el.open : el.classList.contains('open'));
  const fpsVisible = () => p.$eval('#fps', el => el.getClientRects().length > 0);
  ok(!await fpsVisible(), 'FPS starts hidden');
  await p.keyboard.down('p'); await p.keyboard.down('p'); await p.keyboard.up('p');
  await p.waitForFunction(() => /^[1-9]\d* FPS$/.test(document.querySelector('#fps').textContent));
  const rate = await p.$eval('#fps', el => el.textContent);
  ok(await fpsVisible(), `holding P shows ${rate} while paused`);
  await shot('fps');
  await p.keyboard.press('P');
  ok(!await fpsVisible(), 'P again hides FPS');
  await shot('fps-off');
  const labels = await p.evaluate(() => ['#keys-label', '#legend-label'].map(s => { const b = document.querySelector(s), r = b.getBoundingClientRect(), cs = getComputedStyle(b);
    const cap = b.querySelector('kbd'), cr = cap.getBoundingClientRect(), word = b.textContent.slice(cap.textContent.length).trim();
    return { id: b.id, text: `${cap.textContent} ${word}`, capPx: parseFloat(getComputedStyle(cap).fontSize), capOver: cr.top + cr.height / 2 < r.top + r.height / 2, name: b.getAttribute('aria-label'), popup: b.getAttribute('aria-haspopup'), onBar: !!b.closest('#bar'),
      px: parseFloat(cs.fontSize), h: Math.round(r.height), top: Math.round(r.top), bare: cs.borderTopWidth === '0px' && cs.backgroundImage === 'none' && cs.backgroundColor === 'rgba(0, 0, 0, 0)' }; }));
  const line = await p.evaluate(() => { const k = document.querySelector('#bar .keys'); return { width: Math.round(k.getBoundingClientRect().width), after: k.previousElementSibling.id, before: k.nextElementSibling.className }; });
  line.text = labels.map(l => l.text).join(', ');
  ok(line.text === 'K keys, L legend' && line.after === 'home' && line.before === 'rule' && line.width <= 96 && labels.every(l => l.onBar && l.top === labels[0].top && l.capOver && l.capPx >= 13 && l.px >= 12 && l.h >= 44 && l.bare && l.popup === 'dialog')
    && labels.map(l => l.name).join() === 'Keyboard shortcuts (k),Legend (l)',
    `"${line.text}" sits on the bar after #${line.after}, before the .${line.before}, ${line.width} px wide: ${labels.map(l => `#${l.id} "${l.name}" cap ${l.capPx} px over a ${l.px} px word ${l.capOver}, ${l.h} px high, top ${l.top}, no button dress ${l.bare}`).join('; ')}`);
  await p.click('#keys-label'); await frames(2);
  const keys = await p.evaluate(() => ({ open: document.querySelector('#keys-dlg').open, rows: [...document.querySelectorAll('#keys-list dt')].map(d => d.textContent),
    does: [...document.querySelectorAll('#keys-list dd')].map(d => d.textContent) }));
  await shot('3d-keys');
  const WANT = ['Space', '←', '→', 'F', 'P', 'M', 'S', 'L', 'K', 'Esc'];
  ok(keys.open && keys.rows.join() === WANT.join() && keys.does.length === WANT.length && keys.does.every(Boolean),
    `"K keys" opens #keys-dlg listing ${keys.rows.join(' ')}, each with what it does`);
  await p.click('#keys-dlg .x'); await frames(2); const kx = await isOpen('#keys-dlg');
  await blur(); await p.keyboard.press('k'); await frames(2); const k1 = await isOpen('#keys-dlg');
  await p.keyboard.press('Escape'); await frames(2); const k2 = await isOpen('#keys-dlg');
  await blur(); await p.keyboard.press('K'); await frames(2); const k3 = await isOpen('#keys-dlg'); await p.keyboard.press('k'); await frames(2); const k4 = await isOpen('#keys-dlg');
  ok(!kx && k1 && !k2 && k3 && !k4, `[×] closes the shortcuts (open ${kx}); k opens them (${k1}), Esc closes them (open ${k2}); K with Shift opens (${k3}) and k again closes (open ${k4})`);
  const closes = [];
  for (const [what, sel, opener] of [['the legend', '#legend-dlg', '#legend-label'], ['the details', '#top', '#info-btn']]) {
    for (const how of ['[×]', 'Esc']) {
      await p.click(opener); await frames(2); const was = await isOpen(sel);
      if (sel === '#top') {
        await p.click('#src-btn');
        ok(await p.$eval('#top #sources', el => el.offsetHeight && el.scrollHeight > el.clientHeight &&
          !document.querySelector('dialog[open]') && !document.querySelector('#chapter-list').offsetHeight),
          'Sources scrolls in the drawer');
        if (how === '[×]') {
          await shot('sources');
          await p.click('.chapter-menu button:first-child');
          ok(await p.$eval('#chapter-list', el => el.offsetHeight && document.querySelector('#sources').hidden),
            'Chapters restores the list');
        }
      }
      const x = await p.$eval(`${sel} .x`, b => { const r = b.getBoundingClientRect(); return { w: Math.round(r.width), h: Math.round(r.height), label: b.getAttribute('aria-label'), text: b.textContent }; });
      if (how === '[×]') await p.click(`${sel} .x`); else await p.keyboard.press('Escape');
      await frames(2); closes.push({ what, how, was, now: await isOpen(sel), ...x });
    }
  }
  ok(closes.every(c => c.was && !c.now && c.w === 44 && c.h === 44 && c.label === `Close ${c.what}` && c.text === '×'),
    `every panel opens and closes by [×] and by Esc: ${closes.map(c => `${c.what} by ${c.how} (${c.was ? 'open' : 'shut'} then ${c.now ? 'open' : 'shut'}, ${c.w}x${c.h} "${c.label}")`).join('; ')}`);
  const gear = () => p.$eval('#settings-btn', b => { const r = b.getBoundingClientRect(), g = getComputedStyle(b, '::before');
    return { text: b.textContent.trim(), label: b.getAttribute('aria-label'), exp: b.getAttribute('aria-expanded'), ctl: b.getAttribute('aria-controls'), w: Math.round(r.width), h: Math.round(r.height),
      mask: /svg/.test(g.maskImage || g.webkitMaskImage), ink: g.backgroundColor === getComputedStyle(b).color }; });
  const g0 = await gear(); await p.click('#settings-btn'); await frames(2); const g1 = await gear(); await shot('3d-settings'); await p.click('#settings-btn'); await frames(2);
  ok(!g0.text && g0.label === 'Settings' && g0.ctl === 'settings' && g0.exp === 'false' && g1.exp === 'true' && g0.w === 44 && g0.h === 44 && g0.mask && g0.ink,
    `#settings-btn is a ${g0.w}x${g0.h} icon in the button's own ink (mask ${g0.mask}, ink ${g0.ink}) with no text, named "${g0.label}", aria-controls ${g0.ctl}, aria-expanded ${g0.exp} then ${g1.exp}`);

  // 4: a tick a chapter, no labels over the map, and the tip on a tick names it
  for (const id of TICKS) {
    await open(await atStart(base, id)); const names = await titles(), n = names.length;
    await p.click('#top-close'); await frames(2);
    const st = await p.evaluate(() => {
      const bar = document.querySelector('#bar').getBoundingClientRect(), m = document.querySelector('#marks').getBoundingClientRect();
      return { buttons: document.querySelectorAll('#marks button, #marks [tabindex]').length, ticks: document.querySelectorAll('#marks i').length, rows: document.querySelectorAll('#chapter-list .ch').length,
        inBar: m.top >= bar.top && m.bottom <= bar.bottom && m.left >= bar.left && m.right <= bar.right };
    });
    const events = await p.evaluate(id => fetch(`battles/${id}/battle.json`).then(r => r.json()).then(b => b.events.length), id);
    ok(!st.buttons && st.inBar && st.ticks === events && st.rows === events, `${id}: ${st.ticks} ticks and ${st.rows} rows for ${events} chapters in battle.json, ticks inside the bar (${st.inBar}), none a control (${st.buttons})`);
    const xs = await p.$$eval('#marks i', is => is.map(i => { const r = i.getBoundingClientRect(); return (r.left + r.right) / 2; }));
    const sc = await box('#scrub'), y = (sc.t + sc.b) / 2;
    let pick = [0, n >> 1, n - 1];
    if (id === 'somme') { // its dense run: every tick closer than 12 px to the next
      const dense = xs.map((x, i) => i).filter(i => (i > 0 && xs[i] - xs[i - 1] < 12) || (i + 1 < n && xs[i + 1] - xs[i] < 12));
      pick = [...new Set([...pick, ...dense])];
    }
    const bad = [];
    for (const i of pick) {
      await p.mouse.move(xs[i], y); await frames(1);
      const tip = await p.evaluate(bar => { const t = document.querySelector('#tick-tip'), r = t.getBoundingClientRect(); return { hidden: t.hidden, text: t.textContent, bottom: r.bottom, bar }; }, (await box('#bar')).t);
      if (tip.hidden || !tip.text.startsWith(names[i]) || tip.text.length <= names[i].length || tip.bottom > tip.bar) bad.push(`${i}: "${tip.text}"${tip.hidden ? ' hidden' : ''}`);
    }
    if (id === 'somme') { await p.mouse.move(xs[pick.at(-1)], y); await frames(1); await shot('4-somme-tip'); }
    else if (id === 'antietam') { await p.mouse.move(xs[n >> 1], y); await frames(1); await shot('4-antietam-tip'); }
    ok(!bad.length, `${id}: the pointer on ${pick.length} ticks shows each one's name and time above the bar${bad.length ? '; wrong at ' + bad.join(', ') : ''}`);
    await p.mouse.move(sc.l + 40, sc.t - 120); await frames(1);
    ok(await p.$eval('#tick-tip', t => t.hidden), `${id}: the tip goes when the pointer leaves the scrubber`);
  }

  // 5: every page of every chapter fits the caption in the margin, unclipped, at both sizes. A page is whole sentences
  // that fit six lines (app.js pageCaption); one sentence too long for that stands alone.
  for (const v of [LAPTOP, SMALL]) {
    await p.setViewport(v);
    for (const id of TICKS) {
      await open(await atStart(base, id));
      const n = (await titles()).length, bad = [];
      let pages = 0, chapters = 0, grown = 0;
      for (let i = 0; i < n; i++) {
        if (!(await p.$eval('#top', t => t.classList.contains('open')))) await p.click('#info-btn');
        await row(i); await frames(2);
        await p.click('#top-close'); await frames(2);
        const r = await p.evaluate(async () => {
          const { sentences } = await import('./sim.js');
          const cap = document.querySelector('#caption'), ps = [...document.querySelectorAll('#cap-text > p')], was = ps.map(q => q.hidden), out = [];
          const line = ps.length && parseFloat(getComputedStyle(ps[0]).lineHeight);
          ps.forEach((q, k) => { ps.forEach((o, j) => (o.hidden = j !== k)); const c = cap.getBoundingClientRect(), e = q.getBoundingClientRect();
            out.push({ len: q.textContent.length, clause: sentences(q.textContent).length === 1 && !/;\s/.test(q.textContent), lines: Math.round(q.offsetHeight / line), clipped: cap.scrollHeight > cap.clientHeight + 1 || e.bottom > c.bottom || e.top < c.top || q.scrollWidth > q.clientWidth + 1 }); });
          ps.forEach((q, j) => (q.hidden = was[j]));
          return { title: document.querySelector('#cap-title').textContent, out };
        });
        chapters++; pages += r.out.length;
        r.out.forEach((q, k) => { if (q.lines > 6 && q.clause) grown++; if (q.clipped || (q.lines > 6 && !q.clause) || (r.out.length > 1 && q.len < 25)) bad.push(`"${r.title}" page ${k + 1}/${r.out.length}: ${q.len} chars, ${q.lines} lines${q.clipped ? ', clipped' : ''}`); });
      }
      ok(!bad.length && chapters === n, `${vt(v)} ${id}: ${pages} pages over ${chapters} chapters fit the margin unclipped in six lines (${grown} grow past it, each one clause with no semicolon), none under 25 characters${bad.length ? '; but ' + bad.slice(0, 6).join('; ') : ''}`);
    }
  }
  await p.setViewport(LAPTOP);

  // 6: the volume sliders, by pointer, by keys, and kept on reload
  await p.goto(base, { waitUntil: 'networkidle0' }); await p.evaluate(() => localStorage.clear());
  await open('cowpens@07:45'); await p.click('#settings-btn'); await frames(2);
  const held = await p.evaluate(() => ['#vol-sound', '#sound-on', '#sound-btn'].map(s => document.querySelector(s).disabled));
  ok(!held.some(Boolean), `battle sound is on by default: the Sound slider, the Battle sound switch and the speaker work (disabled: ${held.join(', ')})`);
  // The sliders themselves are checked with ?sound, which lets the Sound slider move.
  await p.goto('about:blank'); await p.goto(`${base}?sound#cowpens@07:45`, { waitUntil: 'networkidle0' });
  await p.waitForFunction(() => document.querySelector('#title').textContent !== 'Loading…', { timeout: 60000 });
  await p.click('#settings-btn'); await frames(2);
  const ids = ['#vol-sound', '#vol-music', '#vol-narration'], got = {};
  const start = await p.evaluate(ids => ids.map(s => +document.querySelector(s).value), ids);
  for (const s of ids) {
    const r = await box(s), th = 16; // the knob's width: the value runs from its half-width in from each end
    await p.mouse.click(r.l + th / 2 + 0.25 * (r.w - th), (r.t + r.b) / 2); await frames(1);
    const a = await p.$eval(s, el => +el.value);
    await p.keyboard.press('ArrowRight'); await p.keyboard.press('ArrowRight'); await p.keyboard.press('ArrowRight'); await frames(1);
    got[s] = [a, await p.$eval(s, el => +el.value)];
  }
  await shot('6-settings');
  ok(ids.every(s => Math.abs(got[s][0] - 25) <= 2 && got[s][1] === got[s][0] + 3), `the sliders start at ${start.join(', ')}; a click at a quarter of each gives ${ids.map(s => got[s][0]).join(', ')}, and three ArrowRight presses ${ids.map(s => got[s][1]).join(', ')}`);
  await p.reload({ waitUntil: 'networkidle0' }); await p.waitForFunction(() => document.querySelector('#title').textContent !== 'Loading…', { timeout: 60000 });
  const kept = await p.evaluate(ids => ({ vals: ids.map(s => +document.querySelector(s).value), stored: JSON.parse(localStorage.getItem('fieldglass.volume')) }), ids);
  ok(ids.every((s, i) => kept.vals[i] === got[s][1]) && kept.stored.sound === got['#vol-sound'][1] && kept.stored.music === got['#vol-music'][1] && kept.stored.narration === got['#vol-narration'][1],
    `after a reload the sliders read ${kept.vals.join(', ')}, and fieldglass.volume holds ${JSON.stringify(kept.stored)}`);
  await p.evaluate(() => localStorage.clear());

  ok(!errs.length, `no page errors${errs.length ? ': ' + errs.join(' | ') : ''}`);
  await br.close();
})().catch(e => { console.log('FAIL ' + e.message); process.exit(1); });
