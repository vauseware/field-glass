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
        if (this.canvas.id === 'map' && args[3] === innerHeight) window.flight = { planes: [], flashes: 0, marks: {} };
        return fillRect.apply(this, args);
      };
      proto.drawImage = function (...args) {
        const kind = args[0]?.dataset?.aircraft;
        if (this.canvas.id === 'map' && kind) {
          flight.marks[kind] = (flight.marks[kind] || 0) + 1;
          const { e, f } = this.getTransform();
          if (kind === 'bomber' || kind === 'biplane') flight.planes.push([e, f]);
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
    async function open(link, name, ...marks) {
      await page.goto('about:blank');
      await page.goto(base + link + ',warp');
      await page.waitForFunction(() => window.fg && window.flight && document.querySelector('output')?.value);
      const frame = await read();
      ok(marks.every(k => frame.marks[k]) && (frame.flashes > 0) === !!frame.planes.length,
        name + ': ' + JSON.stringify(frame));
      await shot(name);
    }
    await open('#sidi-bou-zid@1943-02-14T10:30', 'stuka', 'bomber');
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
    // The old pass reset around x=540 while still on the sheet. Follow the lead past its edge.
    await page.waitForFunction(() => flight.planes.some(([x]) => x < fg.state().clear.l));
    const edge = await read();
    ok(edge.planes.some(([x]) => x < 460), 'flight exits at the sidebar ' + JSON.stringify(edge.planes));
    await shot('exit');
    await page.waitForFunction(() => flight.flashes && flight.planes.some(([x]) => x > 800));
    await page.click('#play');
    ok((await read()).planes.length >= 3, 'another flight crosses the target');
    const zoom = await page.evaluate(() => fg.state().cam.zoom);
    await page.mouse.move(818, 575);
    await page.mouse.wheel({ deltaY: -180 });
    await page.waitForFunction(z => fg.state().cam.zoom > z, {}, zoom);
    ok((await read()).planes.length >= 3, 'flight stays on the zoomed map');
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
    await open('#sidi-bou-zid@1943-02-14T10:59:30','last-run','bomber');
    await page.click('#play');
    await page.waitForFunction(() => fg.state().t > Date.parse('1943-02-14T11:00Z') / 1000 + 10);
    const tail = await read();
    ok(!tail.flashes && tail.planes.length >= 3, 'bombs stop but the last flight carries on ' + JSON.stringify(tail));
    await shot('tail');
    await page.waitForFunction(() => !flight.planes.length);
    ok(true,'last flight clears the map');
    await open('#saint-mihiel@1918-09-12T15:05', 'biplanes', 'biplane');
    await open('#arnhem@1944-09-17T13:55', 'drop-transport','transport','canopy','trooper');
    await page.mouse.move(838,410);
    for (let i = 0; i < 5; i++) await page.mouse.wheel({deltaY:-150});
    await page.waitForFunction(() => !fg.state().follow);
    await page.mouse.move(380,100);
    await shot('canopies');
    await open('#arnhem@1944-09-17T14:30', 'rally','trooper');
    await open('#arnhem@1944-09-17T13:10', 'drop-glider','transport','glider','trooper');
    await open('?study=b#arnhem@1944-09-17T13:10', 'contact','transport','glider','trooper');
    await open('#sainte-mere-eglise@1944-06-06T01:49', 'normandy','transport','trooper');
  } finally { await browser.close(); }
})();
