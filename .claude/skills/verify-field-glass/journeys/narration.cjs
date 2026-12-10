// Narration (docs/specs/narration.md): the first chapter read as the opening ends, the caption turned by the voice,
// pause and resume, a label click reading its chapter, the clock held at a chapter's end until its line ends and the
// next chapter read after it, Follow off letting the clock run on, a scrub stopping the line, the Narration slider at
// zero, the last chapter held at the battle's end, ,warp silent and an unnarrated battle silent. Then, for every battle
// with an audio manifest: its first line, an opening that waits for its lines, and a joined chapter waiting for the line
// before it while the clock runs on. A battle that starts before its first chapter reads that chapter as the opening ends.
// Every battle may be narrated, so the silent check withholds Antietam's manifest when no battle lacks one.
// The main run uses Antietam, the narrated battle that every war's rewrite keeps. The other battles are found by their
// manifest, so the journey does not go stale when a war's audio is removed or made again.
// Run: bash fg.sh drive <dir> journeys/narration.cjs
const puppeteer = require('puppeteer-core');
const [exe, base, dir] = process.argv.slice(2);
const ok = (c, m) => console.log(`${c ? 'PASS' : 'FAIL'} ${m}`);
const skip = m => console.log(`SKIP ${m}`);
const wait = ms => new Promise(r => setTimeout(r, ms));
const MAIN = 'antietam';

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
  const play = async () => { // a bare link opens on the cover: a click on the map runs the opening
    await p.mouse.click(720, 600);
    await p.waitForFunction(() => document.querySelector('#opening').hidden, { timeout: 30000 });
  };
  // A chapter's label is clicked by its place in the list, never by its text: one title may end another ("Concord" and
  // "On to Concord" at Lexington and Concord). The rows are the battle's events in order; day headings are not rows.
  const label = i => p.evaluate(i => { document.querySelector('#top').classList.add('open'); document.querySelectorAll('#chapter-list .ch')[i].querySelector('button').click(); }, i);
  const setSpeed = s => p.$eval('#speed', (el, s) => { el.value = String(s); el.dispatchEvent(new Event('change', { bubbles: true })); }, s);
  // The clock has stopped: two reads half a second apart give the same time.
  const held = () => p.waitForFunction(() => new Promise(r => { const a = fg.state(); setTimeout(() => { const b = fg.state(); r(b.playing && b.speaking && b.t === a.t); }, 500); }), { timeout: 60000, polling: 1000 });

  // Every battle with battles/<id>/audio/manifest.json is narrated; the first without one is the silent check.
  await open(MAIN); // the page's own origin, so it can fetch the battles
  const found = await p.evaluate(async base => {
    const ids = (await (await fetch(`${base}battles/index.json`)).json()).map(b => b.id), narrated = [], silent = [];
    for (const id of ids) {
      const r = await fetch(`${base}battles/${id}/audio/manifest.json`);
      if (!r.ok) { silent.push(id); continue; }
      const m = await r.json(), b = await (await fetch(`${base}battles/${id}/battle.json`)).json();
      narrated.push({ id, chapters: b.events.map((e, i) => ({ title: e.title, joined: !!e.joined, line: !!m.chapters[i]?.file })) });
    }
    return { narrated, silent };
  }, base);
  ok(found.narrated.some(n => n.id === MAIN), `${MAIN} has an audio manifest (narrated: ${found.narrated.map(n => n.id).join(', ')})`);
  const mainChapters = found.narrated.find(n => n.id === MAIN)?.chapters ?? [];
  const chapter = title => { const i = mainChapters.findIndex(ch => ch.title === title); if (i < 0) throw new Error(`${MAIN} has no chapter "${title}"`); return i; };

  // The hurry after a line (ADR-0035): Antietam's first line is 29 s in a chapter about 107 s on screen, so once the line
  // and its beat are over the clock runs at up to 4× the chapter's speed, and the next line starts about 20 s after it.
  await open(MAIN); await play();
  await wait(5000); const r0 = await st();
  ok(r0.voice === 0 && r0.speaking && r0.pace === r0.speed, `no hurry while the line is read (pace ${r0.pace}×, speed ${r0.speed}×)`);
  await p.waitForFunction(() => !fg.state().speaking, { timeout: 60000, polling: 100 }); const ended = Date.now();
  await wait(3000); const r1 = await st();
  const cue = await p.evaluate(() => ({ on: document.querySelector('#clock-box').classList.contains('lapsing'), text: document.querySelector('#clock-box .speed').dataset.lapse }));
  ok(r1.voice === 0 && r1.pace > r1.speed * 1.5 && r1.pace <= r1.speed * 4.01, `after the line the clock hurries (pace ${Math.round(r1.pace)}× on a ${r1.speed}× chapter)`);
  ok(cue.on && cue.text.startsWith('»'), `the speed under the clock reads the hurry ("${cue.text}")`);
  await p.screenshot({ path: `${dir}/narration-0-hurry.png` });
  await p.waitForFunction(() => fg.state().voice === 1 && fg.state().speaking, { timeout: 60000, polling: 100 }); const gap = (Date.now() - ended) / 1000;
  ok(gap <= 22, `the next line starts ${gap.toFixed(1)} s after the line before (within 20 s and the beat's slack)`);
  const r2 = await st();
  ok(r2.pace === r2.speed, `the next chapter is read at its own pace (pace ${r2.pace}×, speed ${r2.speed}×)`);

  // Antietam's first line is 29 s and its first chapter about 107 s on screen.
  await open(MAIN); await play();
  await wait(300); const a = await st();
  ok(a.voice === 0 && a.speaking, `the first chapter is read as the opening ends (voice ${a.voice}, "${a.cap}")`);
  ok(a.pages > 1 && a.page === 0, `the caption starts on page 1 of ${a.pages}`);
  await wait(3000);
  await p.click('#play'); const c = await st(); await wait(1000); const d = await st();
  ok(!c.playing && !c.speaking && c.voice === 0 && d.t === c.t, 'Pause stops the voice and the clock; the line is kept');
  await p.click('#play'); await wait(500); const e = await st();
  ok(e.playing && e.speaking && e.voice === 0, 'Play resumes the same line');
  await wait(17000); const e2 = await st();
  ok(e2.voice === 0 && e2.page > 0, `the caption turns with the voice: page ${e2.page + 1} of ${e2.pages} about 21 s into a 29 s line`);

  // "Hooker attacks" is half an hour of battle and a 23 s line. At 600× the chapter is over in 3 s, so the clock must hold.
  await label(chapter('Hooker attacks')); await wait(500); const g = await st();
  ok(g.follow && g.speaking && g.cap === 'Hooker attacks' && g.voice === 3, `a label click reads its chapter from the start (voice ${g.voice}, "${g.cap}")`);
  await setSpeed(600); await held(); const h = await st();
  ok(h.voice === 3 && h.cap === 'Hooker attacks', `the clock holds at the end of "${h.cap}" while its line plays, at 600×`);
  ok(h.pages > 1 && h.page < h.pages - 1, `the caption is on page ${h.page + 1} of ${h.pages} while the voice reads it, though the clock has reached the chapter's end`);
  await p.screenshot({ path: `${dir}/narration-1-held.png` });
  // When the line ends the clock goes on at once into "The Cornfield", whose line starts as play reaches it.
  await p.waitForFunction(() => fg.state().voice !== 3, { timeout: 30000 }); await wait(300); const h3 = await st();
  ok(h3.t > h.t && h3.voice === 4 && h3.speaking && h3.cap === 'The Cornfield', `when the line ends the clock goes on (+${Math.round(h3.t - h.t)} s of battle time), and the next chapter is read as play reaches it (voice ${h3.voice}, "${h3.cap}")`);

  // Follow off: the clock runs past the held line, and the next chapter cuts it off.
  await label(chapter('Greene to the Dunker Church')); await wait(300); await setSpeed(600); await held(); const f0 = await st();
  await p.keyboard.press('f'); await wait(1500); const f = await st();
  ok(f0.voice === 8 && !f.follow && f.t > f0.t && f.cap !== f0.cap && f.voice !== 8, `with Follow off the clock runs on past the line, and the next chapter cuts it off ("${f.cap}", voice ${f.voice})`);

  await p.$eval('#scrub', el => { el.value = String(+el.min + (+el.max - +el.min) * 0.3); el.dispatchEvent(new Event('input', { bubbles: true })); });
  await wait(200); const i = await st();
  ok(i.voice === null && !i.speaking, `dragging the scrubber stops the voice and reads nothing ("${i.cap}")`);

  await p.$eval('#vol-narration', el => { el.value = '0'; el.dispatchEvent(new Event('input', { bubbles: true })); });
  await label(chapter('Bloody Lane')); await wait(300); const j0 = await st(); await wait(2000); const j = await st();
  ok(!j.speaking && j.t > j0.t, `with the Narration slider at zero nothing is read and the clock runs (+${Math.round(j.t - j0.t)} s of battle time in 2 s)`);
  await p.$eval('#vol-narration', el => { el.value = '80'; el.dispatchEvent(new Event('input', { bubbles: true })); });

  // The hold keeps the clock one step short of the end while the last line plays, so wait for the clock to stop, not to reach the end.
  await label(chapter('The last brigade over')); await wait(300); await setSpeed(600); await held();
  const k = await st(); const end = await p.$eval('#scrub', el => +el.max);
  ok(k.playing && k.speaking && k.cap === 'The last brigade over' && end - k.t < 300, `the last chapter holds play open at the battle's end while its line plays (clock held ${Math.round(end - k.t)} s short of the end)`);
  await p.waitForFunction(() => !fg.state().speaking, { timeout: 60000 }); await wait(500); const k2 = await st();
  ok(!k2.playing && k2.t >= end, `when the last line ends, play stops at the battle's end (t ${Math.round(k2.t)} of ${end})`);

  await open(`${MAIN},play,warp`); await wait(1500); const l = await st();
  ok(l.voice === null && !l.speaking, ',warp screenshot runs never speak');

  let waited = false, joinedRun = false;
  for (const { id, chapters } of found.narrated) {
    await open(id); await play();
    await wait(1500); const v = await st();
    ok(v.voice === 0 && v.speaking, `${id}: the first chapter is read as the opening ends ("${v.cap}")`);
    if (id === MAIN) {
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
    if (v.preroll > 0) {
      // An opening line longer than its chapter: the clock waits on the first frame, then runs without a stop.
      waited = true;
      if (chapters[1]?.joined && chapters[1].line) ok(v.queued[0] === 1, `${id}: the opening waits for the line joined to it too ("${chapters[1].title}" queued)`);
      await wait(2000); const w = await st();
      if (w.preroll > 0) ok(w.t === v.t, `${id}: the map stands still while the opening waits (${Math.round(w.preroll)} s still to wait)`);
      await p.waitForFunction(() => fg.state().preroll <= 0, { timeout: 120000, polling: 200 });
      const ts = []; for (let n = 0; n < 10; n++) { ts.push((await st()).t); await wait(1000); }
      const stalls = ts.slice(1).filter((x, n) => x === ts[n]).length;
      ok(stalls === 0, `${id}: after the wait the map runs on without a stop (${stalls} still seconds in 10)`);
    }
    // A joined chapter after the opening: its line waits for the line before it, while the clock runs on.
    const jn = chapters.findIndex((ch, n) => n > 1 && ch.joined && ch.line && chapters[n - 1].line && !chapters[n - 1].joined);
    if (jn < 0) continue;
    joinedRun = true;
    const before = chapters[jn - 1].title, after = chapters[jn].title;
    await label(jn - 1); await wait(500); const q0 = await st();
    ok(q0.voice === jn - 1 && q0.speaking && q0.cap === before, `${id}: a label click reads "${before}" (voice ${q0.voice})`);
    await p.waitForFunction(() => fg.state().queued.length > 0, { timeout: 60000 }); await wait(300); const q1 = await st(); await wait(1500); const q2 = await st();
    ok(q1.voice === jn - 1 && q1.speaking && q1.queued[0] === jn, `${id}: entering the joined chapter does not cut the line before it: it waits (voice ${q1.voice}, queued ${q1.queued})`);
    ok(q2.t > q1.t && q2.voice === jn - 1, `${id}: the map does not wait: the clock runs on into "${after}" while the line before ends (+${Math.round(q2.t - q1.t)} s of battle time in 1.5 s)`);
    ok(q1.cap === before && q2.cap === before, `${id}: the caption stays with the voice until the joined line starts ("${q2.cap}")`);
    await p.screenshot({ path: `${dir}/narration-2-joined-${id}.png` });
    await p.waitForFunction(n => fg.state().voice === n, { timeout: 60000 }, jn); await wait(300); const q3 = await st();
    // A chapter joined to this one may already wait behind it, so only this chapter must have left the queue.
    ok(q3.speaking && q3.queued.every(n => n > jn) && q3.cap === after, `${id}: when the line before ends, the joined chapter's line starts and its caption comes up ("${q3.cap}", queued ${q3.queued})`);
  }
  if (!waited) skip('no narrated battle has an opening that waits for its lines');
  if (!joinedRun) skip('no narrated battle has a joined chapter after its opening');

  const quiet = found.silent[0] ?? MAIN;
  if (!found.silent.length) { // a 404 for the manifest is what the page gets for a battle not yet narrated
    await p.setRequestInterception(true);
    p.on('request', r => (r.url().endsWith(`battles/${quiet}/audio/manifest.json`) ? r.respond({ status: 404, body: '' }) : r.continue()));
  }
  await open(quiet); await play();
  await wait(300); const m = await st(); await wait(2000); const n = await st();
  ok(m.voice === null && n.t > m.t, `a battle with no narration plays silent and its clock runs (${quiet}${found.silent.length ? '' : ', its manifest withheld'})`);

  ok(!errs.length, `no page errors${errs.length ? ': ' + errs.join(' | ') : ''}`);
  await br.close();
})().catch(e => { console.log(`FAIL journey threw: ${e.message}`); process.exit(1); });
