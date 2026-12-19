// Watch the map canvas. A displaced sign must never be the source of fire.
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
      const proto=CanvasRenderingContext2D.prototype, {fillRect,drawImage}=proto;
      proto.fillRect=function(...args) {
        if (this.canvas.id==='map' && args[3]===innerHeight) window.field={};
        return fillRect.apply(this,args);
      };
      proto.drawImage=function(image,...args) {
        const kind=image.dataset?.fieldFire || image.dataset?.ordnance;
        if (this.canvas.id==='map' && kind) {
          const pt=this.getTransform().transformPoint({x:args[0]+args[2]/2,y:args[1]+args[3]/2});
          (field[kind] ??= []).push([pt.x,pt.y]);
        }
        return drawImage.call(this,image,...args);
      };
    });
    const read=()=>p.evaluate(()=>field);
    const shot=name=>p.screenshot({path:dir+'/fire-'+name+'.png'});
    async function open(link,name,...marks) {
      await p.goto('about:blank');
      await p.goto(base+'#'+link+',warp');
      await p.waitForFunction(()=>window.field && document.querySelector('output')?.value);
      const frame=await read();
      ok(marks.every(k=>frame[k]?.length),name+' shows '+Object.keys(frame).join(', '));
      await shot(name);
    }
    await open('sidi-bou-zid@1943-02-14T10:05','armour','tank','heavy','flash','powder','shell');
    const first=await read();
    const source=await p.evaluate(()=>fg.rings().find(u=>u.id==='h1ar'));
    const dist=([x,y])=>Math.hypot(x-source.x,y-source.y);
    ok(first.flash.some(pt=>dist(pt)<source.r+8),'the first flash comes from H Company');
    await p.click('#play');
    await p.waitForFunction(()=>field.impact?.length && field.smoke?.length);
    await shot('burst');
    await p.click('#play');
    const frozen=await read();
    await new Promise(r=>setTimeout(r,500));
    ok(JSON.stringify(frozen)===JSON.stringify(await read()),'pause holds the fire');
    await shot('pause');
    await p.$eval('#scrub',el=>{
      el.value=Date.parse('1943-02-14T04:00Z')/1000;
      el.dispatchEvent(new Event('input'));
    });
    await p.waitForFunction(()=>!field.flash && !field.shell && !field.powder && !field.smoke);
    ok(true,'a seek back before the action clears the bursts');
    await shot('quiet');
    await open('new-orleans@1815-01-01T09:20','duel','cannon','flash','shell');
    await open('amiens@10:40','rail','rail','landship');
    await open('yorktown@1781-10-16T15:00','siege','siege','flash');
    await open('bunker-hill@1775-06-17T16:11','ranks','volley','wisp');
    await p.click('#legend-label');
    ok(await p.$eval('#legend-list',el=>el.textContent.includes('flashes and smoke')),'Legend explains the flashes');
    await shot('legend');
    await open('thames@16:07','mounted','wisp');
    await p.click('#play');
    await p.waitForFunction(()=>field.carbine?.length);
    const riders=await p.evaluate(()=>fg.rings().filter(u=>u.id==='umr1' || u.id==='umr2'));
    const mounted=await read();
    ok(mounted.carbine.some(([x,y])=>riders.some(u=>Math.hypot(x-u.x,y-u.y)<35)),'flash beside the mounted volunteers');
    await shot('carbine');
    await motion('reduce');
    await open('new-orleans@1815-01-01T09:20','still','shell');
    await p.click('#play');
    await p.waitForFunction(()=>fg.state().playing);
    const still=await read();
    await new Promise(r=>setTimeout(r,500));
    ok(JSON.stringify(still.shell)===JSON.stringify((await read()).shell),'reduced motion holds the shots while the clock runs');
    await shot('reduce');
  } finally {await browser.close();}
})().catch(e=>{console.log('FAIL',e);process.exit(1);});
