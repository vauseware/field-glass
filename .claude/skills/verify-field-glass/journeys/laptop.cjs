// The target laptop: no page scroll, every control on screen, text 16 px or more (the bar's K and L key caps 12 px or more,
// ADR-0023), hit targets 44 px or more, and a canvas
// backed at the full device pixel ratio. Runs the start screen and one battle per skin at each viewport, each with the
// drawer open (its start time), closed, and with Settings open; the title chip and the clock never meet.
// Run: bash fg.sh drive <dir> journeys/laptop.cjs [battle ids, comma separated]
const puppeteer = require('puppeteer-core');
const [exe, base, dir, ids = 'cowpens,new-orleans,first-manassas,somme,sidi-bou-zid'] = process.argv.slice(2);
const atStart = async (base, id) => `${id}@${(await (await fetch(`${base}battles/${id}/battle.json`)).json()).start.replace(' ', 'T')}`; // a bare link opens on the cover; its start time opens paused with the drawer open
const ok = (c, m) => console.log(`${c ? 'PASS' : 'FAIL'} ${m}`);
const VIEWS = [{ width: 1536, height: 830, deviceScaleFactor: 1.25 }, { width: 1280, height: 700, deviceScaleFactor: 1.5 }];
const MIN_TEXT = 16, MIN_HIT = 44;
// The bar's K and L key caps are a 13 px cap over a 12 px word, chosen to give the scrubber room (ADR-0023).
const MIN_KEYS = 12;

const audit = (MIN_TEXT, MIN_HIT, MIN_KEYS) => {
  const W = innerWidth, H = innerHeight, de = document.documentElement;
  const splash = document.querySelector('#splash:not([hidden])'); // while it is up, the battle's controls lie unused behind it
  const inside = (r, el) => { // not scrolled out of a scrolling box, such as a row below the fold of the chapter list
    for (let a = el.parentElement; a && a !== document.body; a = a.parentElement) {
      if (getComputedStyle(a).overflowY === 'visible') continue;
      const b = a.getBoundingClientRect(); if (r.top < b.top - 0.5 || r.bottom > b.bottom + 0.5) return false;
    }
    return true;
  };
  const shown = el => { const r = el.getBoundingClientRect(), cs = getComputedStyle(el);
    return r.width > 0 && r.height > 0 && cs.visibility !== 'hidden' && cs.pointerEvents !== 'none' && !el.closest('[hidden]') && (!splash || splash.contains(el)) && inside(r, el); };
  const name = el => el.id ? `#${el.id}` : `${el.tagName.toLowerCase()}${el.className && typeof el.className === 'string' ? '.' + el.className.trim().split(/\s+/)[0] : ''}`;
  const small = new Map();
  const tw = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  for (let n; (n = tw.nextNode());) {
    const el = n.parentElement, t = n.textContent.trim();
    if (!t || !el || !shown(el) || el.closest('script,style,option')) continue;
    const px = parseFloat(getComputedStyle(el).fontSize);
    if (px < (el.closest('#bar .keys') ? MIN_KEYS : MIN_TEXT) - 0.01) { const k = `${name(el)} ${px}px`; if (!small.has(k)) small.set(k, t.slice(0, 30)); }
  }
  // A unit's name in the story (`inText`) is as tall as its line of text (ADR-0019), so the 44 px rule leaves it out; it
  // must still be on screen and uncovered.
  const hits = [...document.querySelectorAll('button, select, input:not([type=checkbox]), a[href], summary, [role=button], #splash .row, .switch')].filter(shown).map(el => {
    const r = el.getBoundingClientRect();
    const over = [[0.5, 0.5], [0.25, 0.25], [0.75, 0.25], [0.25, 0.75], [0.75, 0.75]].map(([fx, fy]) => document.elementFromPoint(r.left + r.width * fx, r.top + r.height * fy))
      .find(t => t && !el.contains(t) && !t.contains(el));
    return { el: name(el), w: Math.round(r.width), h: Math.round(r.height), inText: el.matches('.unit-link'), off: r.left < 0 || r.top < 0 || r.right > W + 0.5 || r.bottom > H + 0.5, hid: over ? name(over) : null };
  });
  // #fx holds soft ambient textures, stretched on purpose
  const cv = [...document.querySelectorAll('canvas')].filter(c => shown(c) && !c.closest('#fx')).map(c => ({ el: name(c), want: Math.round(c.clientWidth * devicePixelRatio), have: c.width }));
  return { scroll: [de.scrollWidth - W, de.scrollHeight - H], small: [...small].map(([k, t]) => `${k} "${t}"`),
    tiny: hits.filter(h => !h.inText && (h.w < MIN_HIT || h.h < MIN_HIT)).map(h => `${h.el} ${h.w}x${h.h}`), off: hits.filter(h => h.off).map(h => h.el), covered: hits.filter(h => h.hid).map(h => `${h.el} under ${h.hid}`),
    canvases: cv.map(c => `${c.el} ${c.have}/${c.want}`), blurry: cv.filter(c => Math.abs(c.want - c.have) > 1).map(c => `${c.el} ${c.have} for ${c.want}`) };
};

(async () => {
  const br = await puppeteer.launch({ executablePath: exe, headless: 'shell', args: ['--no-sandbox'] });
  const p = await br.newPage();
  await p.evaluateOnNewDocument(() => { try { localStorage.setItem('fieldglass.dedication', 'seen'); } catch {} }); // a fresh profile is a first visit; dedication.cjs owns the overlay
  const errs = []; p.on('pageerror', e => errs.push(e.message));
  const report = (tag, a) => {
    ok(a.scroll[0] <= 0 && a.scroll[1] <= 0, `${tag}: no page scroll (overflow ${a.scroll.join(' x ')} px)`);
    ok(!a.off.length, `${tag}: every control on screen${a.off.length ? ': ' + a.off.join(', ') : ''}`);
    ok(!a.covered.length, `${tag}: no control covered at its centre${a.covered.length ? ': ' + a.covered.join(', ') : ''}`);
    ok(!a.small.length, `${tag}: text ${MIN_TEXT} px or more, the key caps ${MIN_KEYS} px or more${a.small.length ? ': ' + a.small.join('; ') : ''}`);
    ok(!a.tiny.length, `${tag}: hit targets ${MIN_HIT} px or more${a.tiny.length ? ': ' + a.tiny.join(', ') : ''}`);
    ok(a.canvases.length && !a.blurry.length, `${tag}: canvas at full DPR (${a.canvases.join(', ') || 'none found'})`);
  };
  for (const v of VIEWS) {
    await p.setViewport(v); const vt = `${v.width}x${v.height}@${v.deviceScaleFactor}`;
    await p.goto(`${base}#civil-war`, { waitUntil: 'networkidle0' }); await new Promise(r => setTimeout(r, 1500));
    for (const war of await p.$$eval('.tl-war', bs => bs.map(b => b.dataset.war))) {
      await p.click(`.tl-war[data-war="${war}"]`); await new Promise(r => setTimeout(r, 600));
      await p.screenshot({ path: `${dir}/laptop-${vt}-start-${war}.png` });
      const fit = await p.evaluate(() => {
        const s = document.querySelector('#splash'), tl = s.querySelector('.timeline').getBoundingClientRect().top;
        // a row scrolled out of the card's list is clipped there, so only its part in view counts
        const list = s.querySelector('.card .list'), lb = list ? list.getBoundingClientRect().bottom : Infinity;
        const end = el => el.classList.contains('row') ? Math.min(el.getBoundingClientRect().bottom, lb) : el.getBoundingClientRect().bottom;
        const under = [...s.querySelectorAll('.card, .card .row, .card .foot')].filter(el => end(el) > tl + 0.5)
          .map(el => `${el.className} "${el.textContent.trim().slice(0, 24)}" ends ${Math.round(end(el) - tl)} px under`);
        const rows = [...s.querySelectorAll('.card .row')], seen = rows.filter(el => el.getBoundingClientRect().bottom <= lb + 0.5).length;
        return { scroll: s.scrollHeight - s.clientHeight, under, rows: rows.length, seen, more: list ? list.scrollHeight - list.clientHeight : 0 };
      });
      ok(fit.scroll <= 0, `${vt} start screen ${war}: the splash does not scroll (overflow ${fit.scroll} px)`);
      ok(!fit.under.length, `${vt} start screen ${war}: no row or foot line under the timeline${fit.under.length ? ': ' + fit.under.join('; ') : ''}`);
      if (fit.rows) console.log(`INFO ${vt} start screen ${war}: ${fit.seen} of ${fit.rows} rows in view${fit.more > 0 ? `, the list scrolls ${fit.more} px` : ''}`);
      if (fit.more > 0) { // the rows below the fold scroll up into the card with the wheel, still clear of the timeline
        const lb = await p.$eval('#splash .card .list', l => { const r = l.getBoundingClientRect(); return { x: r.left + r.width / 2, y: r.top + r.height / 2 }; });
        await p.mouse.move(lb.x, lb.y); await p.mouse.wheel({ deltaY: 600 }); await new Promise(r => setTimeout(r, 500));
        const last = await p.evaluate(() => { const s = document.querySelector('#splash'), l = s.querySelector('.card .list'), r = l.lastElementChild.getBoundingClientRect();
          return { name: l.lastElementChild.textContent.trim().slice(0, 24), gap: Math.round(l.getBoundingClientRect().bottom - r.bottom), tl: Math.round(s.querySelector('.timeline').getBoundingClientRect().top - r.bottom), at: l.scrollTop }; });
        await p.screenshot({ path: `${dir}/laptop-${vt}-start-${war}-scrolled.png` });
        ok(last.gap >= -0.5 && last.tl >= 0, `${vt} start screen ${war}: the wheel scrolls the list ${last.at} px and "${last.name}" comes into view, ${last.tl} px above the timeline`);
      }
      report(`${vt} start screen ${war}`, await p.evaluate(audit, MIN_TEXT, MIN_HIT, MIN_KEYS));
    }
    for (const id of ids.split(',')) {
      await p.goto(`${base}#${await atStart(base, id)}`, { waitUntil: 'networkidle0' });
      const t0 = Date.now();
      await p.waitForFunction(() => document.querySelector('#splash').hidden && document.querySelector('#title').textContent !== 'Loading…', { timeout: 60000 });
      await new Promise(r => setTimeout(r, 1500));
      await p.screenshot({ path: `${dir}/laptop-${vt}-${id}.png` });
      report(`${vt} ${id}, drawer open (opened in ${Date.now() - t0} ms)`, await p.evaluate(audit, MIN_TEXT, MIN_HIT, MIN_KEYS));
      await p.click('#top-close'); await new Promise(r => setTimeout(r, 300));
      const meet = await p.evaluate(() => { const a = document.querySelector('#top').getBoundingClientRect(), b = document.querySelector('#clock-box').getBoundingClientRect(); return { gap: Math.round(b.left - a.right) }; });
      ok(meet.gap > 0, `${vt} ${id}: the title chip ends ${meet.gap} px before the clock`);
      await p.screenshot({ path: `${dir}/laptop-${vt}-${id}-closed.png` });
      report(`${vt} ${id}, drawer closed`, await p.evaluate(audit, MIN_TEXT, MIN_HIT, MIN_KEYS));
      await p.click('#settings-btn'); await new Promise(r => setTimeout(r, 300));
      await p.screenshot({ path: `${dir}/laptop-${vt}-${id}-settings.png` });
      report(`${vt} ${id}, Settings open`, await p.evaluate(audit, MIN_TEXT, MIN_HIT, MIN_KEYS));
    }
  }
  ok(!errs.length, `no page errors${errs.length ? ': ' + errs.join(' | ') : ''}`);
  await br.close();
})();
