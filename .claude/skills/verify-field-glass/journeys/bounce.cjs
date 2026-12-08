// Bounce the battle sound to a file, so the mix can be heard off this headless machine and measured with ffmpeg.
// Plays the battle from a moment and records the master for some seconds into <dir>/bounce-<id>.webm (Opus, 256 kbit/s).
// Run: [MIX='{"guns":-60}'] bash fg.sh drive <dir> journeys/bounce.cjs <battle@moment> [seconds, default 45] [name]
const puppeteer = require('puppeteer-core');
const fs = require('node:fs');
const [exe, base, dir, at = 'sidi-bou-zid@1943-02-14T09:55', secs = '45', name = at.split('@')[0]] = process.argv.slice(2);

(async () => {
  const br = await puppeteer.launch({ executablePath: exe, headless: 'shell', args: ['--no-sandbox', '--autoplay-policy=no-user-gesture-required'] });
  const p = await br.newPage(); await p.setViewport({ width: 1536, height: 830 });
  if (process.env.MIX) await p.evaluateOnNewDocument(m => localStorage.setItem('fieldglass.mix', m), process.env.MIX); // fader levels, as ?mixer keeps them
  await p.goto(`${base}?sound#${at}`, { waitUntil: 'domcontentloaded', timeout: 60000 });
  await p.waitForFunction(() => document.querySelector('#splash').hidden && document.querySelector('#title').textContent !== 'Loading…' && window.fg, { timeout: 90000 });
  await p.click('#play');
  await p.waitForFunction(() => fg.sound().loaded > 0, { timeout: 30000 });
  const b64 = await p.evaluate(s => fg.record(s), +secs);
  const out = `${dir}/bounce-${name}.webm`;
  fs.writeFileSync(out, Buffer.from(b64, 'base64'));
  const s = await p.evaluate(() => fg.sound());
  console.log(`PASS bounced ${secs} s to ${out}: ${s.log.length} plays (${[...new Set(s.log.map(e => e.take))].join(', ')})${s.gaps.length ? `; silent: ${s.gaps.join(', ')}` : ''}`);
  await br.close();
})().catch(e => { console.log('FAIL ' + e.message); process.exit(1); });
