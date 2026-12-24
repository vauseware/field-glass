// Step the preview in eighths of a second so the last frame lands on the restart.
const puppeteer = require('puppeteer-core');
const [exe, base, dir] = process.argv.slice(2);
(async () => {
  const browser = await puppeteer.launch({ executablePath:exe, headless:'shell', args:['--no-sandbox'] });
  try {
    const p = await browser.newPage();
    await p.setViewport({ width:1440, height:900 });
    await p.emulateMediaFeatures([{ name:'prefers-reduced-motion', value:'no-preference' }]);
    await p.evaluateOnNewDocument(() => {
      localStorage.setItem('fieldglass.dedication', 'seen');
      const raf = window.requestAnimationFrame.bind(window);
      window.requestAnimationFrame = cb => {
        if (cb.name !== 'animate') return raf(cb);
        window.stepPreview = cb;
        return 0;
      };
    });
    for (const link of ['iwo-jima#ww2', 'saratoga#revolution']) {
      await p.goto(base + '?plan=' + link);
      await p.waitForSelector('#preview-toggle', { visible:true });
      const same = await p.evaluate(() => {
        const cv = document.querySelector('#plan');
        const start = cv.toDataURL();
        const label = document.querySelector('.plate-name');
        const first = label.textContent;
        let moved = false;
        for (let i=0; i<=144; i++) {
          window.stepPreview(1000 + i*125);
          if (label.textContent !== first) moved = true;
        }
        return moved && label.textContent === first && start === cv.toDataURL();
      });
      await p.screenshot({ path:dir + '/loop-' + link.split('#')[0] + '.png' });
      console.log((same ? 'PASS' : 'FAIL') + ' preview returns to its first frame at ' + link);
      if (!same) process.exitCode = 1;
    }
  } finally { await browser.close(); }
})();
