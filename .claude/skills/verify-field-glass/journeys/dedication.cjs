// The dedication (issue #106): a first visit fades it in over the start screen, holds it and fades it out by itself;
// Close and Esc dismiss it at once and focus returns; a reload or a battle link never shows it; cleared storage brings
// it back; the top-right Dedication button reopens it until closed; Sidi Bou Zid opens "Frühlingswind"; reduced
// motion shows and hides it with no fade; ,warp never shows it; every war dresses it legibly at the target laptop's sizes.
// Run: bash fg.sh drive <dir> journeys/dedication.cjs   (args from fg.sh: <chrome> <base url> <dir>)
const puppeteer = require('puppeteer-core');
const [exe, base, dir] = process.argv.slice(2);
const ok = (c, m) => console.log(`${c ? 'PASS' : 'FAIL'} ${m}`);
const LAPTOP = { width: 1536, height: 830, deviceScaleFactor: 1.25 };
const TEXT = [
  'Dedicated to my father, J. E. Vause Jr.,\nChief Warrant Officer 4, U.S. Army (Retired).',
  '173rd Airborne Brigade, 82nd Airborne Division, 2nd Armored Division, 55th Aviation Unit “Dragon Flight”, 2nd Armored Cavalry Regiment, 10th Mountain Division',
  'And to my grandfather, J. E. Vause Sr. (1919–2000),\nMaster Sergeant, U.S. Army.',
  'Captured at Sidi Bou Zid, February 14, 1943, while serving with the 17th Field Artillery, and held as a prisoner of war until 1945.\nLater served with the 11th, 13th and 82nd Airborne Divisions, and in Korea.',
];
const HOLD = 30000;
const wait = ms => new Promise(r => setTimeout(r, ms));

(async () => {
  const br = await puppeteer.launch({ executablePath: exe, headless: 'shell', args: ['--no-sandbox', '--autoplay-policy=document-user-activation-required'] });
  const p = await br.newPage(); await p.setViewport(LAPTOP);
  await p.emulateMediaFeatures([{ name: 'prefers-reduced-motion', value: 'no-preference' }]); // the host's own setting may ask for reduced motion
  const errs = []; p.on('pageerror', e => errs.push(e.message));
  const shot = n => p.screenshot({ path: `${dir}/dedication-${n}.png` });
  // Waiting for external fonts can miss the whole dedication. Start timing
  // when the page has put up the splash or loaded the linked battle.
  const open = async hash => {
    await p.goto('about:blank'); await p.goto(`${base}${hash}`, { waitUntil: 'domcontentloaded' });
    await p.waitForFunction(() => window.fg && (!document.querySelector('#splash').hidden || document.querySelector('#title').textContent !== 'Loading…'));
  };
  const forget = () => p.evaluate(() => localStorage.clear());
  const state = () => p.evaluate(() => {
    const d = document.querySelector('#dedication'), f = document.activeElement;
    return { open: d.open, op: +getComputedStyle(d).opacity, anims: d.getAnimations({ subtree: true }).length, name: d.getAttribute('aria-label'),
      focus: f?.getAttribute('aria-label') || f?.id || f?.tagName, text: [...d.querySelectorAll('.text p')].map(q => q.innerText.replace(/ /g, ' ')),
      stored: (() => { try { return localStorage.getItem('fieldglass.dedication'); } catch { return 'blocked'; } })() };
  });
  // Opacity, open and focus every frame, timed from the page's start, to read the fade in, the hold and the fade out.
  const record = () => p.evaluate(() => {
    window.drec = []; const d = document.querySelector('#dedication');
    const tick = () => { drec.push({ t: performance.now(), op: +getComputedStyle(d).opacity, open: d.open }); if (d.open) requestAnimationFrame(tick); };
    tick();
  });
  const phases = R => {
    const full = R.filter(r => r.open && r.op >= 0.99), shut = R.find(r => !r.open);
    return { fadeIn: full.length ? full[0].t - R[0].t : NaN, hold: full.length ? full.at(-1).t - full[0].t : NaN, fadeOut: full.length && shut ? shut.t - full.at(-1).t : NaN,
      total: shut ? shut.t - R[0].t : NaN, mid: R.filter(r => r.open && r.op > 0.1 && r.op < 0.9).length };
  };
  const s1 = n => (n / 1000).toFixed(1);

  await open('');
  await record();
  let s = await state();
  ok(s.open && s.name === 'Dedication' && s.focus === 'Close', `first visit opens the dialog "${s.name}" with focus on ${s.focus}`);
  ok(s.text.join('\n') === TEXT.join('\n'), `it reads both dedications in full: "${s.text.join(' / ')}"`);
  ok(s.stored === 'seen', `the browser keeps that it was seen (${s.stored})`);
  await wait(3000); await shot('1-revolution-hold');
  ok(await p.$eval('#dedication', d => getComputedStyle(d).backgroundColor === 'rgb(255, 247, 231)' &&
    getComputedStyle(d).color === 'rgb(70, 32, 31)' && d.querySelector('.speaker').ariaLabel === 'Play music'),
    'Revolution uses dark red on cream and offers Play music when autoplay is blocked');
  await p.click('#dedication .speaker');
  await p.waitForFunction(() => fg.startMusic().revolution.time > .1);
  ok(await p.$eval('#dedication', d => d.open && d.querySelector('.speaker').ariaLabel === 'Mute'), 'one click starts the march during the dedication');
  await p.waitForFunction(() => !document.querySelector('#dedication').open, { timeout: HOLD + 6000 });
  let ph = phases(await p.evaluate(() => drec));
  ok(ph.fadeIn >= 300 && ph.fadeIn <= 2000 && Math.abs(ph.hold - HOLD) <= 500 && ph.fadeOut >= 2200 && ph.fadeOut <= 3000 && ph.mid > 20,
    `it fades in (the last ${s1(ph.fadeIn)} s of 1.5 s seen after load), holds ${s1(ph.hold)} s, fades out over ${s1(ph.fadeOut)} s and closes by itself at ${s1(ph.total)} s (${ph.mid} part-faded frames)`);
  s = await state(); ok(!s.open, 'after the fade out the dialog is closed');

  await p.reload({ waitUntil: 'networkidle0' }); await wait(500); s = await state();
  ok(!s.open, `a reload shows no dedication (open ${s.open}, stored ${s.stored})`);

  await forget(); await open('#ww2'); await wait(3000); s = await state(); await shot('2-ww2-hold');
  ok(s.open && s.op === 1, `cleared storage brings it back, over the WW2 start screen (open ${s.open}, opacity ${s.op})`);
  await p.click('#dedication .close'); s = await state();
  ok(!s.open, `Close dismisses it at once (open ${s.open} straight after the click)`);
  await shot('3-ww2-link');

  await p.click('#ded-open'); await wait(300); s = await state();
  ok(s.open && s.op > 0 && s.op < 1 && s.focus === 'Close', `the Dedication button fades it in with focus on ${s.focus}`);
  await wait(1500);
  await shot('4-ww2-reopened');
  await wait(HOLD + 5000); s = await state();
  ok(s.open && s.op === 1, `reopened, it stays until closed (open ${s.open} after ${s1(HOLD + 5000)} s, opacity ${s.op})`);
  await p.keyboard.press('Escape'); s = await state();
  ok(!s.open && s.focus === 'ded-open', `Esc closes it and focus returns to ${s.focus}`);

  await p.click('#ded-open'); await wait(300);
  ok(await p.$eval('#dedication a', a => a.getAttribute('href')) === '#sidi-bou-zid', 'the dedication links to the start of Sidi Bou Zid');
  await Promise.all([p.waitForNavigation({ waitUntil: 'networkidle0' }).catch(() => {}), p.click('#dedication a')]);
  const up = await p.waitForFunction(() => document.querySelector('#splash').hidden && document.querySelector('#title').textContent !== 'Loading…' && document.querySelector('#chapter-list .ch.on'), { timeout: 60000 }).then(() => true, () => false);
  const ch = await p.evaluate(() => ({ hash: location.hash, on: document.querySelector('#chapter-list .ch.on')?.textContent, cover: document.body.classList.contains('cover'), dlg: document.querySelector('#dedication').open }));
  await shot('5-sidi-bou-zid');
  ok(up && await p.$('body.theme-situation') && ch.hash === '#sidi-bou-zid' && /^04:00Frühlingswind/.test(ch.on) && ch.cover && !ch.dlg, `Sidi Bou Zid opens on the cover at "${ch.on.slice(0, 18)}" (${ch.hash})`);

  await forget(); await open('#sidi-bou-zid');
  await p.waitForFunction(() => document.querySelector('#title').textContent !== 'Loading…', { timeout: 60000 });
  s = await state(); ok(!s.open && s.stored === null, `a link straight into a battle shows none and keeps it for the start screen (open ${s.open}, stored ${s.stored})`);
  await open('#ww2'); s = await state(); ok(s.open, `the next start screen visit then shows it (open ${s.open})`);

  await forget(); await open('#ww2,warp'); await wait(500); s = await state();
  ok(!s.open && s.stored === null, `a ,warp start screen never shows it (open ${s.open}, stored ${s.stored})`);
  await forget(); await open('#cowpens@07:30,play,warp'); s = await state();
  ok(!s.open && s.stored === null, `a ,warp battle never shows it (open ${s.open}, stored ${s.stored})`);

  await p.emulateMediaFeatures([{ name: 'prefers-reduced-motion', value: 'reduce' }]);
  await forget(); await open('#revolution'); await record(); s = await state();
  ok(s.open && s.op === 1 && !s.anims, `under reduced motion it shows at full opacity with no animation (opacity ${s.op}, ${s.anims} animations)`);
  await p.waitForFunction(() => !document.querySelector('#dedication').open, { timeout: HOLD + 6000 });
  ph = phases(await p.evaluate(() => drec));
  ok(!ph.mid && Math.abs(ph.hold - HOLD) <= 1000, `and hides by itself after ${s1(ph.total)} s with no fade (${ph.mid} part-faded frames)`);
  await p.emulateMediaFeatures([{ name: 'prefers-reduced-motion', value: 'no-preference' }]);

  const wars = await p.evaluate(() => import('./splash.js').then(m => m.WARS.map(w => w.id)));
  const button = () => p.evaluate(() => {
    const rgb = s => (s.match(/[\d.]+/g) ?? []).map(Number);
    const lum = c => { const [R, G, B] = c.slice(0, 3).map(x => { x /= 255; return x <= 0.03928 ? x / 12.92 : ((x + 0.055) / 1.055) ** 2.4; }); return 0.2126 * R + 0.7152 * G + 0.0722 * B; };
    const b = document.querySelector('#ded-open'), cs = getComputedStyle(b), r = b.getBoundingClientRect(), c = rgb(cs.backgroundColor);
    const bg = c.length === 3 || c[3] > 0.5 ? c : rgb(cs.backgroundImage.match(/rgba?\([^)]+\)/)?.[0] ?? '');
    const [hi, lo] = [lum(rgb(cs.color)), lum(bg)].sort((x, y) => y - x);
    return { w: Math.round(r.width), h: Math.round(r.height), on: r.left >= 0 && r.top >= 0 && r.right <= innerWidth && r.bottom <= innerHeight,
      clear: b.contains(document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2)), px: parseFloat(cs.fontSize), ratio: +((hi + 0.05) / (lo + 0.05)).toFixed(1) };
  });
  const look = () => p.evaluate(() => {
    const rgb = s => (s.match(/[\d.]+/g) ?? []).map(Number);
    const lum = c => { const [R, G, B] = c.slice(0, 3).map(x => { x /= 255; return x <= 0.03928 ? x / 12.92 : ((x + 0.055) / 1.055) ** 2.4; }); return 0.2126 * R + 0.7152 * G + 0.0722 * B; };
    const ratio = (a, b) => { const [hi, lo] = [lum(a), lum(b)].sort((x, y) => y - x); return +((hi + 0.05) / (lo + 0.05)).toFixed(1); };
    const box = el => { const r = el.getBoundingClientRect(); return { w: Math.round(r.width), h: Math.round(r.height), on: r.left >= 0 && r.top >= 0 && r.right <= innerWidth && r.bottom <= innerHeight }; };
    const d = document.querySelector('#dedication'), q = d.querySelector('.text p'), a = d.querySelector('a'), x = d.querySelector('.close');
    const bg = el => { const cs = getComputedStyle(el), c = rgb(cs.backgroundColor); return c.length === 3 || c[3] > 0.5 ? c : rgb(cs.backgroundImage.match(/rgba?\([^)]+\)/)?.[0] ?? ''); };
    const dbg = bg(d);
    const lines = [...d.querySelectorAll('.text p')].map(p => p.getBoundingClientRect());
    const gaps = lines.slice(1).map((p, i) => Math.round(p.top - lines[i].bottom));
    return { gaps, fits: d.scrollHeight <= d.clientHeight && d.scrollWidth <= d.clientWidth,
      px: parseFloat(getComputedStyle(q).fontSize), text: ratio(rgb(getComputedStyle(q).color), dbg), link: ratio(rgb(getComputedStyle(a).color), dbg), dlg: box(d), close: box(x) };
  });
  for (const v of [LAPTOP, { width: 1280, height: 700, deviceScaleFactor: 1.5 }]) {
    await p.setViewport(v); const vt = `${v.width}x${v.height}`;
    for (const war of wars) {
      await open(`#${war}`); const B = await button();
      await p.click('#ded-open'); await wait(1700);
      const L = await look();
      if (v === LAPTOP) await shot(`6-reopened-${war}`);
      else if (war === 'ww2') await shot('7-ww2-compact');
      const [first, between, last] = L.gaps;
      ok(L.fits && L.dlg.w > 640 && first > 0 && between >= 2 * first && first === last,
        `${vt} ${war}: ${L.dlg.w} px wide, fits without scrolling ${L.fits}, paragraph gaps ${L.gaps.join('/')} px`);
      ok(L.dlg.on && L.px >= 16 && L.text >= 4.5 && L.link >= 4.5 && L.close.w >= 44 && L.close.h >= 44,
        `${vt} ${war}: the dialog is on screen, ${L.px} px, contrast ${L.text}:1 (link ${L.link}:1), Close ${L.close.w}x${L.close.h}`);
      ok(B.on && B.clear && B.px >= 16 && B.h >= 44 && B.ratio >= 4.5, `${vt} ${war}: the Dedication button is on screen, uncovered, ${B.px} px, ${B.w}x${B.h}, contrast ${B.ratio}:1`);
      await p.keyboard.press('Escape');
    }
  }
  await Promise.all([p.waitForNavigation(), p.click('#credits-link')]);
  const tribute = await p.$$eval('.dedication .text p', ps => ps.map(q => q.textContent.replace(/ /g, ' ')));
  ok(tribute.join('\n') === TEXT.join('\n'), 'Credits shows the same dedication with both initials');
  await shot('credits');

  await open('#ww2');
  await p.click('#ded-open');
  await wait(1700);
  ok(await p.$eval('#dedication .about', a => {
    const r = a.getBoundingClientRect();
    return a.textContent === 'About Field Glass' && Math.abs(r.left + r.width / 2 - innerWidth / 2) < 1 &&
      r.top > document.querySelector('#dedication .text').getBoundingClientRect().bottom;
  }), 'About Field Glass is centered below the dedication');
  await Promise.all([p.waitForNavigation(), p.click('#dedication .about')]);
  ok(p.url() === base + 'about/?war=ww2', 'About opens with the selected war');
  ok(!errs.length, `no page errors${errs.length ? ': ' + errs.join(' | ') : ''}`);
  await br.close();
})().catch(e => { console.log('FAIL ' + e.message); process.exit(1); });
