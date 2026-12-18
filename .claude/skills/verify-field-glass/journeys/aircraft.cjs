// Observe each frame's aircraft stamps and bomb flashes on the real map canvas.
const puppeteer = require('puppeteer-core');
const [exe, base, dir] = process.argv.slice(2);
const ok = (c, m) => console.log((c ? 'PASS ' : 'FAIL ') + m);
(async () => {
  const browser = await puppeteer.launch({ executablePath: exe, headless: 'shell' });
  try {
    const page = await browser.newPage();
    const motion = value => page.emulateMediaFeatures([{ name: 'prefers-reduced-motion', value }]);
    await motion('no-preference');
    await page.setViewport({ width: 1440, height: 900 });
    page.on('pageerror', e => ok(false, e.message));
    await page.evaluateOnNewDocument(() => {
      const proto = CanvasRenderingContext2D.prototype;
      const { drawImage, fillRect, fill } = proto;
      proto.fillRect = function (...args) {
        if (this.canvas.id === 'map' && args[3] === innerHeight) window.flight = { planes: [], flashes: 0 };
        return fillRect.apply(this, args);
      };
      proto.drawImage = function (...args) {
        if (this.canvas.id === 'map' && this.shadowOffsetX && args[3] === 40) {
          const { e, f } = this.getTransform();
          flight.planes.push([e, f]);
        }
        return drawImage.apply(this, args);
      };
      proto.fill = function (...args) {
        if (this.canvas.id === 'map' && this.fillStyle === '#fff1ae') flight.flashes++;
        return fill.apply(this, args);
      };
    });
    const shot = name => page.screenshot({ path: dir + '/air-' + name + '.png' });
    const read = () => page.evaluate(() => flight);
    async function open(link, name) {
      await page.goto('about:blank');
      await page.goto(base + link + ',warp');
      await page.waitForFunction(() => window.fg && window.flight && document.querySelector('output')?.value);
      const frame = await read();
      ok(frame.planes.length === 3 && (frame.flashes > 0) === !name.startsWith('drop'),
        name + ': ' + JSON.stringify(frame));
      await shot(name);
    }
    await open('#sidi-bou-zid@1943-02-14T10:30', 'stuka');
    await page.click('#play');
    await page.waitForFunction(() => fg.state().playing && flight.planes.length);
    const start = await read();
    await new Promise(resolve => setTimeout(resolve, 850));
    await page.click('#play');
    const end = await read();
    ok(end.planes[0]?.[0] < start.planes[0]?.[0], 'westward pass ' + JSON.stringify([start, end]));
    await shot('bombs');
    await new Promise(resolve => setTimeout(resolve, 350));
    ok(JSON.stringify(end) === JSON.stringify(await read()), 'pause holds the flight');
    await page.click('#play');
    await page.waitForFunction(() => !flight.flashes && flight.planes[0]?.[0] < 700);
    await page.waitForFunction(() => flight.flashes && flight.planes[0]?.[0] > 800);
    await page.click('#play');
    ok((await read()).planes.length === 3, 'another flight crosses the target');
    const zoom = await page.evaluate(() => fg.state().cam.zoom);
    await page.mouse.move(818, 575);
    await page.mouse.wheel({ deltaY: -180 });
    await page.waitForFunction(z => fg.state().cam.zoom > z, {}, zoom);
    ok((await read()).planes.length === 3, 'flight stays on the zoomed map');
    await shot('zoom');
    await motion('reduce');
    await page.waitForFunction(() => flight.flashes === 2);
    await page.click('#play');
    const still = await read();
    await new Promise(resolve => setTimeout(resolve, 650));
    ok(JSON.stringify(still) === JSON.stringify(await read()), 'reduced motion holds the flight during play');
    await page.click('#play');
    await motion('no-preference');
    await page.click('#legend-label');
    ok(await page.$eval('#legend-list', el => el.textContent.includes('Bombing run')), 'Legend explains the run');
    await shot('legend');
    await page.keyboard.press('Escape');
    await page.$eval('#scrub', el => {
      el.value = Date.parse('1943-02-14T11:00Z') / 1000;
      el.dispatchEvent(new Event('input'));
    });
    await page.waitForFunction(() => !flight.planes.length);
    ok(!(await read()).flashes, 'no aircraft or bursts at the end of the strike');
    await shot('after');
    await open('#saint-mihiel@1918-09-12T15:05', 'biplanes');
    await open('#arnhem@1944-09-17T13:55', 'drop-transport');
    await open('?study=b#arnhem@1944-09-17T13:10', 'drop-glider');
  } finally { await browser.close(); }
})();
