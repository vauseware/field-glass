// Draws link-preview.jpg, the 1200 x 630 card that Facebook, Messages, Slack and others show for a link to the site.
// The map is a real frame of the replay: the first line at Guilford Courthouse. Run from the repo root:
//   F=.claude/skills/verify-field-glass/fg.sh; bash $F up <dir>; bash $F drive <dir> tools/link-preview.cjs
// It writes <dir>/link-preview.jpg. Look at it, then copy it to the repo root.
const puppeteer = require('puppeteer-core');
const { readFileSync } = require('node:fs');
const [exe, base, dir] = process.argv.slice(2);
const MOMENT = '#guilford@14:02,play,warp';
const CLIP = { x: 516, y: 112, width: 546, height: 462 }; // CSS pixels: the two lines, clear of the page's panels

setTimeout(() => { console.log('FAIL timed out'); process.exit(1); }, 30000).unref();

(async () => {
  const browser = await puppeteer.launch({ executablePath: exe, headless: 'shell' });
  try {
    const page = await browser.newPage();
    await page.setViewport({ width: 1100, height: 720, deviceScaleFactor: 3 });
    await page.goto(base + MOMENT);
    await page.waitForFunction(() => window.fg && document.querySelector('output')?.value, { timeout: 15000 });
    await page.evaluate(async () => {
      await document.fonts.ready;
      document.querySelector('#play').click();
      await new Promise(r => setTimeout(r, 400));
    });
    // Without captureBeyondViewport: false, a clip resizes the page and the capture never returns.
    const map = await page.screenshot({ clip: CLIP, captureBeyondViewport: false, encoding: 'base64' });

    const icon = readFileSync(__dirname + '/../favicon.svg', 'base64');
    const card = await browser.newPage();
    await card.setViewport({ width: 1200, height: 630, deviceScaleFactor: 1 });
    await card.setContent(`<!doctype html><style>
      * { box-sizing: border-box; margin: 0; }
      body { width: 1200px; height: 630px; display: grid; grid-template-columns: 456px 744px; overflow: hidden; background: #45201e; font-family: Georgia, serif; }
      div { padding: 0 30px 0 52px; display: flex; flex-direction: column; justify-content: center; border-right: 6px solid #8a6040; color: #f8efdb; }
      div img { width: 124px; height: 124px; }
      h1 { margin-top: 26px; font-size: 76px; font-weight: 400; line-height: 1; letter-spacing: -0.03em; white-space: nowrap; }
      p { margin-top: 24px; font-size: 34px; line-height: 1.25; font-style: italic; }
      small { margin-top: 28px; font: bold 23px/1.4 Arial, sans-serif; letter-spacing: 0.03em; color: #ffd37a; }
      #map { width: 744px; height: 630px; }
    </style><div><img src="data:image/svg+xml;base64,${icon}"><h1>Field Glass</h1><p>An interactive atlas of military history</p>
      <small>American Revolution<br>to World War II</small></div><img id="map" src="data:image/png;base64,${map}">`, { waitUntil: 'load' });
    await card.screenshot({ path: dir + '/link-preview.jpg', type: 'jpeg', quality: 88 });
    console.log('PASS wrote ' + dir + '/link-preview.jpg');
  } finally { await browser.close(); }
})().catch(e => { console.log('FAIL', e); process.exit(1); });
