// Follow the marks printed on the real map from a broadside to the target.
const puppeteer = require('puppeteer-core');
const [exe,base,dir] = process.argv.slice(2);
const ok = (c,m) => console.log((c?'PASS ':'FAIL ')+m);
(async () => {
  const browser = await puppeteer.launch({executablePath:exe,headless:'shell'});
  try {
    const p = await browser.newPage();
    await p.setViewport({width:1440,height:900});
    const motion = value => p.emulateMediaFeatures([{name:'prefers-reduced-motion',value}]);
    await motion('no-preference');
    p.on('pageerror',e=>ok(false,e.message));
    await p.evaluateOnNewDocument(()=>{
      const proto = CanvasRenderingContext2D.prototype;
      const {fillRect,drawImage} = proto;
      proto.fillRect = function (...args) {
        if (this.canvas.id==='map' && args[3]===innerHeight) window.volley = {};
        return fillRect.apply(this,args);
      };
      proto.drawImage = function (image,...args) {
        const kind = image.dataset?.salvo;
        if (this.canvas.id==='map' && kind) {
          const point = this.getTransform().transformPoint({x:args[0]+args[2]/2,y:args[1]+args[3]/2});
          (volley[kind] ??= []).push([point.x,point.y]);
        }
        return drawImage.call(this,image,...args);
      };
    });
    const read = () => p.evaluate(()=>volley);
    const shot = name => p.screenshot({path:dir+'/guns-'+name+'.png'});
    async function open(link,name,...marks) {
      await p.goto('about:blank');
      await p.goto(base+'#'+link+',warp');
      await p.waitForFunction(()=>window.fg && window.volley && document.querySelector('output')?.value);
      const frame = await read();
      const counts = Object.entries(frame).map(([k,v])=>k+' '+v.length).join(', ');
      ok(marks.every(k=>frame[k]?.length),name+' '+counts);
      await shot(name);
    }
    // Lively opens alone. The next broadside is several seconds away.
    await open('bunker-hill@1775-06-17T04:06','lively','flash','shell');
    const first = await read();
    const [ship,works] = await p.evaluate(()=>['lively','prescott'].map(id=>fg.rings().find(u=>u.id===id)));
    const near = ([x,y],u)=>Math.hypot(x-u.x,y-u.y);
    ok(near(first.flash[0],ship)<ship.r+12,'the first flash is at Lively');
    await p.click('#play');
    await p.waitForFunction(()=>volley.shell?.length>=2 && !volley.flash);
    const air = await read();
    ok(near(air.shell[0],works)<near(first.shell[0],works),'shot closes on the redoubt');
    await shot('crossing');
    await p.waitForFunction(()=>volley.impact?.length);
    const burst = await read();
    ok(burst.impact.some(pt=>near(pt,works)<90),'burst near the redoubt');
    await shot('burst');
    await p.click('#play');
    const paused = await read();
    await new Promise(r=>setTimeout(r,500));
    ok(paused.smoke && JSON.stringify(await read())===JSON.stringify(paused),'pause holds the smoke');
    await shot('smoke');
    await p.$eval('#scrub',el=>{
      el.value=Date.parse('1775-06-17T03:55Z')/1000;
      el.dispatchEvent(new Event('input'));
    });
    await p.waitForFunction(()=>!Object.keys(volley).length);
    ok(true,'seeking before the first broadside clears the shot and the burst');
    await shot('quiet');
    await open('omaha-beach@10:36','omaha','flash','shell','smoke');
    await p.click('#legend-label');
    ok(await p.$eval('#legend-list',el=>el.textContent.includes('Naval salvo')),'Legend explains the salvo');
    await shot('legend');
    await p.keyboard.press('Escape');
    await motion('reduce');
    await p.click('#play');
    await p.waitForFunction(()=>fg.state().playing);
    const still = await read();
    await new Promise(r=>setTimeout(r,550));
    ok(JSON.stringify(await read())===JSON.stringify(still),'reduced motion holds the salvo on station');
    await p.click('#play');
    await motion('no-preference');
    await open('tarawa@1943-11-20T08:28','lagoon','flash','shell','impact');
    await open('fort-fisher@1865-01-13T09:00','fort','flash','shell','smoke');
    await open('iwo-jima@1945-02-19T08:59','offshore','impact','smoke');
    const area = await read();
    ok(!area.flash && !area.shell,'off-map guns show only their fall of shot');
    await open('omaha-beach@06:28','cease');
    ok(!Object.keys(await read()).length,'no fire between the two bombardments');
  } finally {await browser.close();}
})().catch(e=>{console.error('FAIL',e);process.exitCode=1;});
