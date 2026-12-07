// Narration (docs/specs/narration.md): the first chapter read as the opening ends, the opening waiting on its first frame for
// the opening lines and then running without a stop, the clock held until a line finishes,
// a label click reading its chapter and the next chapter read after it, a joined chapter waiting for the line before it
// while the clock runs on, pause and resume, Follow off and the Narration
// slider at zero letting the clock run, a scrub stopping the line, ,warp and an unnarrated battle silent; the first
// line of every other narrated battle.
// Run: bash fg.sh drive <dir> journeys/narration.cjs
const puppeteer = require('puppeteer-core');
const [exe, base, dir] = process.argv.slice(2);
const ok = (c, m) => console.log(`${c ? 'PASS' : 'FAIL'} ${m}`);
const wait = ms => new Promise(r => setTimeout(r, ms));

(async () => {
  const br = await puppeteer.launch({ executablePath: exe, headless: 'shell', args: ['--no-sandbox', '--autoplay-policy=no-user-gesture-required'] });
  const p = await br.newPage(); await p.setViewport({ width: 1440, height: 900 });
  const errs = []; p.on('pageerror', e => errs.push(e.message));
  const st = () => p.evaluate(() => { const pips = [...document.querySelectorAll('#cap-pips i')];
    return { ...fg.state(), cap: document.querySelector('#cap-title').textContent, page: pips.findIndex(i => i.classList.contains('on')), pages: pips.length }; });
  const open = async hash => {
    await p.goto('about:blank'); // a new hash for the same battle would not reload it
    await p.goto(`${base}#${hash}`, { waitUntil: 'networkidle0' });
    await p.waitForFunction(() => window.fg && document.querySelector('#title').textContent !== 'Loading…', { timeout: 60000 });
  };
  const label = title => p.evaluate(t => { document.querySelector('#top').classList.add('open'); [...document.querySelectorAll('#chapter-list .ch button')].find(b => b.textContent.endsWith(t)).click(); }, title);

  await open('fort-fisher');
  await p.click('#play');
  await p.waitForFunction(() => document.querySelector('#opening').hidden, { timeout: 30000 });
  await wait(300); const a = await st(); await wait(4000); const b = await st();
  ok(a.voice === 0 && a.speaking, `the first chapter is read as the opening ends (voice ${a.voice}, "${a.cap}")`);
  ok(b.speaking && b.voice === 0 && b.cap === a.cap, `the clock holds in "${b.cap}" while its 37 s line plays (${Math.round(b.t - a.t)} s of battle time in 4 s)`);
  await p.screenshot({ path: `${dir}/narration-1-held.png` });
  ok(b.pages > 1 && b.page === 0, `the caption stays on page 1 of ${b.pages} while the voice reads it, though the clock has reached the chapter's end`);

  await p.click('#play'); const c = await st(); await wait(1000); const d = await st();
  ok(!c.playing && !c.speaking && c.voice === 0 && d.t === c.t, 'Pause stops the voice and the clock; the line is kept');
  await p.click('#play'); await wait(500); const e = await st();
  ok(e.playing && e.speaking && e.voice === 0, 'Play resumes the same line');
  await wait(22000); const e2 = await st();
  ok(e2.voice === 0 && e2.page > 0, `the caption turns with the voice: page ${e2.page + 1} of ${e2.pages} about 26 s into a 37 s line`);
  ok(a.preroll > 60 && a.queued[0] === 1, `the opening waits on its first frame for both opening lines (${Math.round(a.preroll)} s; "Christmas 1864" queued)`);
  await p.waitForFunction(() => fg.state().voice === 1, { timeout: 30000 }); await wait(300); const e3 = await st();
  ok(e3.speaking && e3.cap === 'Christmas 1864' && e3.t === a.t, `"Christmas 1864" is read straight after, its caption up, and the map has not moved (t ${e3.t === a.t ? 'unchanged' : `+${Math.round(e3.t - a.t)} s`})`);

  await p.keyboard.press('f'); await wait(2500); const f = await st();
  ok(!f.follow && f.t > e.t && f.cap !== e.cap, `with Follow off the clock runs on past the line ("${f.cap}")`);

  await label('Sunset'); await wait(500); const g = await st();
  ok(g.follow && g.speaking && g.cap === 'Sunset' && g.voice === 15, `a label click reads its chapter from the start (voice ${g.voice}, "${g.cap}")`);
  await wait(10500); const h = await st(); await wait(1000); const h2 = await st();
  ok(!h.speaking && h2.t > h.t, `when Sunset's 9 s line ends the clock goes on (+${Math.round(h2.t - h.t)} s of battle time in 1 s)`);
  await p.waitForFunction(() => document.querySelector('#cap-title').textContent === 'Abbott', { timeout: 90000 }); await wait(300); const h3 = await st();
  ok(h3.voice === 16 && h3.speaking, `the next chapter is read as play reaches it (voice ${h3.voice}, "${h3.cap}")`);

  // "The landing" is joined to "The fleet returns", whose 27 s line outlasts its 8 s chapter.
  await label('The fleet returns'); await wait(500); const q0 = await st();
  ok(q0.voice === 2 && q0.speaking && q0.cap === 'The fleet returns', `a label click reads "The fleet returns" (voice ${q0.voice})`);
  await p.waitForFunction(() => fg.state().queued.length > 0, { timeout: 30000 }); await wait(300); const q1 = await st(); await wait(1500); const q2 = await st();
  ok(q1.voice === 2 && q1.speaking && q1.queued[0] === 3, `entering the joined chapter does not cut the line before it: it waits (voice ${q1.voice}, queued ${q1.queued})`);
  ok(q2.t > q1.t && q2.voice === 2, `the map does not wait: the clock runs on into "The landing" while the line before ends (+${Math.round(q2.t - q1.t)} s of battle time in 1.5 s)`);
  ok(q1.cap === 'The fleet returns' && q2.cap === 'The fleet returns', `the caption stays with the voice until the joined line starts ("${q2.cap}")`);
  await p.screenshot({ path: `${dir}/narration-2-joined.png` });
  await p.waitForFunction(() => fg.state().voice === 3, { timeout: 40000 }); await wait(300); const q3 = await st();
  ok(q3.speaking && !q3.queued.length && q3.cap === 'The landing', `when the line before ends, the joined chapter's line starts and its caption comes up ("${q3.cap}")`);

  await p.$eval('#scrub', el => { el.value = String(+el.min + (+el.max - +el.min) * 0.3); el.dispatchEvent(new Event('input', { bubbles: true })); });
  await wait(200); const i = await st();
  ok(i.voice === null && !i.speaking, `dragging the scrubber stops the voice and reads nothing ("${i.cap}")`);

  await p.$eval('#vol-narration', el => { el.value = '0'; el.dispatchEvent(new Event('input', { bubbles: true })); });
  await label('The signal'); await wait(300); const j0 = await st(); await wait(2000); const j = await st();
  ok(!j.speaking && j.t > j0.t, `with the Narration slider at zero nothing is read and the clock runs (+${Math.round(j.t - j0.t)} s of battle time in 2 s)`);
  await p.$eval('#vol-narration', el => { el.value = '80'; el.dispatchEvent(new Event('input', { bubbles: true })); });

  // The hold keeps the clock one step short of the end while the last line plays, so wait for the clock to stop, not to reach the end.
  await label('Surrender');
  await p.waitForFunction(() => new Promise(r => { const a = fg.state(); setTimeout(() => { const b = fg.state(); r(b.playing && b.speaking && b.t === a.t); }, 500); }), { timeout: 60000, polling: 1000 });
  const k = await st(); const end = await p.$eval('#scrub', el => +el.max);
  ok(k.playing && k.speaking && k.cap === 'Surrender' && end - k.t < 300, `the last chapter holds play open at the battle's end while its line plays (clock held ${Math.round(end - k.t)} s short of the end)`);
  await p.waitForFunction(() => !fg.state().speaking, { timeout: 60000 }); await wait(500); const k2 = await st();
  ok(!k2.playing && k2.t >= end, `when the last line ends, play stops at the battle's end (t ${Math.round(k2.t)} of ${end})`);

  await open('fort-fisher,play,warp'); await wait(1500); const l = await st();
  ok(l.voice === null && !l.speaking, ',warp screenshot runs never speak');

  for (const id of ['bunker-hill', 'cantigny', 'omaha-beach', 'antietam']) {
    await open(id); await p.click('#play');
    await p.waitForFunction(() => document.querySelector('#opening').hidden, { timeout: 30000 });
    await wait(1500); const v = await st();
    ok(v.voice === 0 && v.speaking, `${id}: the first chapter is read as the opening ends ("${v.cap}")`);
    if (id === 'antietam') {
      const capAndDrawer = await p.evaluate(() => ({
        cap: [...document.querySelectorAll('#cap-text p')].map(n => n.textContent).join(' '),
        drawer: document.querySelector('#chapter-list .ch p')?.textContent ?? '',
      }));
      ok(capAndDrawer.cap.includes('thirty-seven thousand six hundred') && !capAndDrawer.cap.includes('Longstreet\'s command crossed'),
        'antietam: the live caption strip displays the spoken narration, not the reference text');
      ok(capAndDrawer.drawer.includes('Longstreet\'s command crossed'),
        'antietam: the info drawer keeps the full reference text');
      await p.screenshot({ path: `${dir}/narration-3-antietam-caption.png` });
    }
    if (id !== 'omaha-beach') continue;
    // "Low water" runs 53 s in a 7 s chapter: the clock waits first, then runs into "The DD tanks" without stopping.
    await p.waitForFunction(() => fg.state().preroll <= 0, { timeout: 70000, polling: 200 });
    const ts = []; for (let k = 0; k < 10; k++) { ts.push((await st()).t); await wait(1000); }
    const w = await st(), stalls = ts.slice(1).filter((x, k) => x === ts[k]).length;
    ok(ts[0] - v.t <= 5, `omaha-beach: the map stood still while it waited (+${Math.round(ts[0] - v.t)} s of battle time)`);
    ok(stalls === 0 && w.voice === 1, `omaha-beach: after the wait the map runs on into "${w.cap}" without a stop (${stalls} still seconds in 10)`);
  }

  await open('cowpens'); await p.click('#play');
  await p.waitForFunction(() => document.querySelector('#opening').hidden, { timeout: 30000 });
  await wait(300); const m = await st(); await wait(2000); const n = await st();
  ok(m.voice === null && n.t > m.t, 'a battle with no narration plays silent and its clock runs');

  ok(!errs.length, `no page errors${errs.length ? ': ' + errs.join(' | ') : ''}`);
  await br.close();
})().catch(e => { console.log(`FAIL journey threw: ${e.message}`); process.exit(1); });
