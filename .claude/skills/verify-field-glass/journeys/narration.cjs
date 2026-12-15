// Check the automatic map clock on every opening, across joined lines and at the final word.
// Use the animated player for its manual speed, Follow and caption controls.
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
  const open = async (hash, theme = '') => {
    await p.goto('about:blank'); // a new hash for the same battle would not reload it
    await p.goto(`${base}${theme}#${hash}`, { waitUntil: 'domcontentloaded' });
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

  // Long quiet stretch after speech, then a new chapter. Moving the map must leave the
  // pacing alone. This stretch used to run for over a minute after the last word.
  await open('meuse-argonne@1918-09-29T10:56');
  await p.click('#play');
  await p.waitForFunction(() => fg.state().voice === 22 && fg.state().at > 1);
  await p.mouse.move(870, 460); await p.mouse.wheel({ deltaY: -100 });
  await p.mouse.down(); await p.mouse.move(960, 480, { steps: 8 }); await p.mouse.up(); await p.mouse.move(10, 10);
  await p.keyboard.press('t');
  const zoomed = await st();
  ok(!zoomed.follow && zoomed.speaking, 'zoom and drag leave the voice playing');
  await p.waitForFunction(() => !fg.state().speaking);
  const ended = Date.now(), lastWord = await st();
  ok(lastWord.voice === 22 && lastWord.at >= 24.3, 'the full line finishes in chapter 23');
  await p.screenshot({ path: `${dir}/narration-0-hurry.png` });
  await p.waitForFunction(() => fg.state().voice === 23 && fg.state().speaking);
  const gap = (Date.now() - ended) / 1000;
  ok(gap > 11 && gap < 13, `Meuse-Argonne gap after a manual zoom and pan is ${gap.toFixed(1)} s`);

  // Chickamauga's last chapter has no battle time left.
  await open('chickamauga@1863-09-20T21:00'); await p.click('#play');
  await p.waitForFunction(() => fg.state().speaking);
  ok((await st()).voice === 25, 'a direct link to the closing note reads it');
  await open('chickamauga@1863-09-20T19:30'); await p.click('#play');
  await p.waitForFunction(() => fg.state().voice === 25 && fg.state().at > 1, { timeout: 45000 });
  await p.click('#play');
  const note = await st();
  ok(!note.playing && !(await p.$('body.complete')), 'the closing note can pause at the final time');
  await p.screenshot({ path: `${dir}/closing-note.png` });
  await p.click('#play'); await p.waitForSelector('body.complete');
  const done = await st();
  ok(!done.playing && done.voice === 25 && done.at >= 4.3, 'the note finishes before Replay');
  await p.click('#play'); await p.waitForFunction(() => fg.state().speaking);
  ok((await st()).voice === 0, 'Replay begins with the first line');

  await open(MAIN, '?theme=civil-war'); await play();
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

  let joinedRun = false;
  for (const { id, chapters } of found.narrated) {
    await open(id);
    await p.keyboard.press('Space'); await p.keyboard.press('Shift'); // skip the cover and title
    await p.waitForFunction(() => fg.state().speaking && fg.state().at > 0.25);
    const v = await st();
    ok(v.voice === 0 && v.speaking, `${id}: the first chapter is read as the opening ends ("${v.cap}")`);
    if (id === MAIN) {
      const [cap, drawer] = await p.evaluate(() => [document.querySelector('#cap-text').textContent, document.querySelector('#chapter-list .ch p').textContent]);
      ok(cap.includes('thirty-seven thousand six hundred') && !cap.includes("Longstreet's command crossed"), 'Antietam captions show the narration');
      ok(drawer.includes("Longstreet's command crossed"), 'Antietam keeps the reference text in Chapters');
    }
    if (!chapters[1]?.joined) continue;
    joinedRun = true;
    await wait(1200);
    ok((await st()).t > v.t, id + ' opening moves while the first line plays');
    await p.waitForFunction(() => fg.state().voice === 1 && fg.state().speaking);
    const joined = await st();
    ok(joined.cap === chapters[1].title && joined.t > v.t, id + ' the joined title follows the first recording');
    await p.screenshot({ path: `${dir}/narration-2-joined-${id}.png` });
  }
  if (!joinedRun) skip('no joined opening');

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
