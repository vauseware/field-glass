// The chosen sheets and the alternatives linked from the comparison gallery.
// Both use the same recorded positions and clock.
import { prepareSheet, plot, chapterNumber, narrationRing } from './situation.js';
import { fleet, ship, shipKind, landingCraft } from './naval.js';
import { shipKit, shipCard } from './ship-cards.js';
import { troop, troopKit } from './troops.js';
import { pieceKind, crewKit, cardPiece, largePiece } from './ordnance.js';
import { aircraft, routes, canopy, strikeKind } from './aircraft.js';
import { ground, furniture } from './study-ground.js';
import { fieldFire, clockParts, MONTHS, fmtTime, mod } from '../sim.js';
import { canvas, stroke, polyPath } from './paint.js';

const pairs = {
  revolution: ['folio','survey'],
  'war-of-1812': ['admiralty','broadside'],
  'civil-war': ['sketch','atlas'],
  ww1: ['trench','blueprint'],
  ww2: ['situation','contact'],
};
const designs = {
  folio: {
    cue:{color:'#8b4826', double:true},
    name:'The engraved folio', mark:'rank', trees:'etch', hatch:true, light:65, lining:6,
    rail:'#46201f', accent:'#f5c879', paper:'#e7d5ae', ink:'#372417', halo:'#fff2d6',
    low:'#dbc49b', mid:'#f3e3bc', high:'#ffefc9', wood:'#555630', line:'#573617',
    sea:'#b5cac0', shore:'#365862', road:'#7a4c27', works:'#7f2014',
    lesson:'Short strokes run downhill. Close rows mark steeper ground.',
  },
  survey: {
    cue:{color:'#09605a', arcs:2},
    name:'The engineer’s wash', mark:'lozenge', trees:'wash', bands:true, light:118, contour:.5,
    rail:'#093e43', accent:'#96edd5', paper:'#cee3ce', ink:'#143d3d', halo:'#f8f5d8',
    low:'#76b5a8', mid:'#c2d7ac', high:'#fff4c9', wood:'#11625b', line:'#47736b',
    sea:'#6cb5c9', shore:'#175576', road:'#be5529', works:'#933511',
  },
  admiralty: {
    cue:{color:'#145571', arcs:4},
    name:'The navigator’s chart', mark:'pennant', hatch:true, light:56, lining:12,
    rail:'#102d50', accent:'#ffd37a', paper:'#efe8ce', ink:'#132f4a', halo:'#fff6db',
    low:'#f3e2bb', mid:'#f6eccc', high:'#dbc694', wood:'#919146', line:'#705332',
    sea:'#7ec3d3', shore:'#115978', road:'#755331', works:'#7a2b18',
    lesson:'The compass lines mark bearings. Dashed trails show past movement.',
  },
  broadside: {
    cue:{color:'#933c24', double:true},
    name:'The illustrated dispatch', mark:'seal', trees:'cut', bands:true, light:40,
    rail:'#f8e7bd', accent:'#a1250d', pale:true, paper:'#ead19c', ink:'#251a11', halo:'#ffefc9',
    low:'#c3a063', mid:'#efcf92', high:'#fff4cd', wood:'#513718', line:'#42220e',
    sea:'#9eafae', shore:'#1d303a', road:'#2d211b', works:'#a33113',
  },
  sketch: {
    cue:{color:'#82532b', arcs:3},
    name:'The field sketch', mark:'guidon', hatch:true, trees:'wash', light:82, lining:2,
    rail:'#ede2c6', accent:'#934021', pale:true, paper:'#d3bd96', ink:'#352b20', halo:'#fff2cf',
    low:'#d1b184', mid:'#ecd3a8', high:'#faebc7', wood:'#737343', line:'#493722',
    sea:'#a0bbb8', shore:'#315875', road:'#a3482b', works:'#412819',
    lesson:'Follow the rust roads. Their crossings show where routes meet.',
  },
  atlas: {
    cue:{color:'#16513f'},
    name:'The relief atlas', mark:'brigade', contour:.33, light:209, lining:7,
    rail:'#122f28', accent:'#f1cf7c', paper:'#dacca4', ink:'#242c1d', halo:'#fff5d8',
    low:'#54786a', mid:'#b7b978', high:'#ffe9b7', wood:'#314e2c', line:'#694513',
    sea:'#78b1bd', shore:'#1f485a', road:'#994226', works:'#603421',
  },
  trench: {
    cue:{color:'#474765', arcs:2},
    name:'The trench sheet', mark:'bar', contour:.84, light:90, gridInk:'#274b65', modern:true,
    rail:'#393e2c', accent:'#ffdb88', paper:'#dbd1af', ink:'#302e24', halo:'#fff6e3',
    low:'#c7c9a0', mid:'#e8ddbf', high:'#f9edd1', wood:'#667a43', line:'#946340',
    sea:'#84b8bb', shore:'#326e85', road:'#71593b', works:'#774235',
    lesson:'The heavy toothed lines mark works. Use the grid to judge distance.',
  },
  blueprint: {
    cue:{color:'#a6e4ef', double:true},
    name:'The engineer’s blue', mark:'disc', contour:1, light:58, gridInk:'#9ccfef', modern:true,
    rail:'#092343', accent:'#ffbd62', paper:'#102f56', ink:'#e2f5ff', halo:'#0b2f55', reverse:true,
    low:'#0a2748', mid:'#164879', high:'#2e6895', wood:'#67aace', line:'#89c2de',
    sea:'#092138', shore:'#c1e3ea', road:'#a2cce7', works:'#fff5c5',
  },
  situation: {
    cue:{color:'#116064', arcs:3},
    name:'The situation map', mark:'box', contour:.82, light:144, gridInk:'#314e60', modern:true,
    rail:'#142d36', accent:'#e2bb78', paper:'#efe3c6', ink:'#253b45', halo:'#f6ead1',
    low:'#f3e8ca', mid:'#d8c9bd', high:'#b9b3a9', wood:'#6e8059', line:'#76482a',
    sea:'#9ac4cf', shore:'#345772', road:'#415a66', works:'#6b3f22',
    lesson:'Read the contour lines together. Tight spacing means a steep slope.',
  },
  contact: {
    cue:{color:'#f0d4a6'},
    name:'The contact print', mark:'bracket', light:273, reverse:true, modern:true,
    rail:'#17191c', accent:'#f6dc55', paper:'#191a1e', ink:'#f9f8eb', halo:'#17191e',
    low:'#353639', mid:'#707375', high:'#d7d4c9', wood:'#121514', line:'#fbfaf3',
    sea:'#282d31', shore:'#c8c5bf', road:'#e8e0d5', works:'#ffd663',
  },
};

// Interior strokes help distinguish sides in a monochrome print. Signs stand for
// units, never head counts, precise fronts or the number of ships.
function painter(kind, a, colors) {
  return (g,x,y,color,type,state,vessel) => {
    g.save(); g.translate(x,y);
    const other = colors.indexOf(color) === 1, third = colors.indexOf(color) === 2;
    const out = state === 'surrender';
    const c = out ? '#77756a' : color, fg = a.reverse ? '#121c26' : '#fffae7';
    g.lineJoin='round'; g.lineWidth=1.6;
    const block = pts => {
      polyPath(g,pts); g.strokeStyle=a.halo; g.lineWidth=5; g.stroke();
      g.fillStyle=c; g.fill(); g.strokeStyle=c; g.lineWidth=.8; g.stroke();
    };
    const flag = kind === 'guidon' || kind === 'pennant';
    const round = kind === 'seal' || kind === 'disc';
    if (type === 'ship') {
      g.save(); g.rotate(Math.PI/2); g.scale(.38,.38);
      ship(g,vessel,c,a.halo); g.restore();
    } else if (flag) {
      stroke(g,[[-11,10],[-11,-10]],a.halo,5);
      stroke(g,[[-11,10],[-11,-10]],c,2.5);
      block([[-10,-8],[12,-8],[kind==='pennant'||other ? 6 : 12,-1],[12,6],[-10,6]]);
      g.translate(-2,-1);
    } else if (round) {
      g.beginPath(); g.arc(0,0,10,0,Math.PI*2);
      g.strokeStyle=a.halo; g.lineWidth=3.5; g.stroke(); g.fillStyle=c; g.fill();
      if (kind==='seal') {
        g.beginPath(); g.arc(0,0,8,0,2*Math.PI); g.strokeStyle=fg; g.lineWidth=.9; g.stroke();
      }
    } else if (kind==='lozenge') {
      block([[-14,0],[0,-10],[14,0],[0,10]]);
    } else if (kind==='box') {
      g.fillStyle=a.halo; g.fillRect(-15,-10,30,20);
      g.fillStyle=c; g.fillRect(-13,-8,26,16);
      if (other) stroke(g,[[-10,-7],[-10,7]],fg,1.5);
      if (third) {
        g.fillStyle=a.halo; g.fillRect(-14,-13,28,6);
        stroke(g,[[-12,-11],[12,-11]],c,2);
      }
    } else if (kind==='bracket') {
      g.fillStyle=a.halo; g.strokeStyle=c; g.lineWidth=2;
      g.fillRect(-12,-8,24,16); g.strokeRect(-11,-7,22,14);
      if (other) for (let i=-9; i<9; i+=4) stroke(g,[[i,6],[Math.min(10,i+12),Math.max(-6,i-4)]],c,1,.55);
      if (third) stroke(g,[[-11,-10],[11,-10]],c,2);
      g.fillStyle=a.halo; g.fillRect(-5,-9,10,18);
      for (const i of [-1,1]) stroke(g,[[15*i,0],[9*i,0]],c,1.7);
    } else {
      const h=kind==='rank' ? 5 : 7;
      block([[-13,-h],[13,-h],[13,h],[-13,h]]);
      if (kind==='brigade' || kind==='rank') {
        for (const i of [-10,-7,7,10]) stroke(g,[[i,-h+1],[i,h-1]],fg,1.2);
      } else {
        stroke(g,[[-10,-6],[-10,6]],fg,2); stroke(g,[[10,-6],[10,6]],fg,2);
      }
    }
    if (!out && type !== 'ship') {
      const open=kind==='box'||kind==='bracket', pen=kind==='bracket' ? c : fg;
      const stripe=kind==='box' && other;
      const w=stripe ? 7 : open ? 9 : 4, h=open ? 5 : 3.5;
      if (stripe) g.translate(2,0);
      g.fillStyle=g.strokeStyle=pen; g.lineWidth=2;
      if (type==='artillery' || type==='armor') {
        g.beginPath(); g.ellipse(0,0,type==='armor' ? w : 3,type==='armor' && kind==='box' ? 4 : 3,0,0,Math.PI*2);
        if (type==='armor') g.stroke(); else g.fill();
      } else if (type==='cavalry') {
        stroke(g,[[-w,h],[w,-h]],pen,2.3);
      } else if (open) {
        stroke(g,[[-w,-h],[w,h]],pen,1.9); stroke(g,[[-w,h],[w,-h]],pen,1.9);
      } else if (other) {
        stroke(g,[[-w,0],[w,0]],pen,2.4);
      } else if (third) {
        stroke(g,[[-w,h],[0,-h],[w,h]],pen,2);
      } else {
        for (const i of [-2,2]) stroke(g,[[i,-h],[i,h]],pen,2);
      }
      if (stripe) g.translate(-2,0);
    }
    if (out) {
      stroke(g,[[-12,9],[12,-9]],a.halo,4);
      stroke(g,[[-12,9],[12,-9]],a.ink,2);
    }
    if (state==='rout' || state==='firing' || state==='skirmish') {
      stroke(g,[[-10,11],[10,11]],a.halo,5);
      stroke(g,[[-10,11],[10,11]],c,3,1,state==='rout' ? [4,4] : null);
    }
    g.restore();
  };
}

// The ornaments sit outside the neatline. None marks a unit or a place.
function ornament(a) {
  const details = {
    folio:'M0 0C-6-19-24-16-24-7S-11-3-17-7M0 0C-15 13-34 12-45 0C-27 12-20 3-19 2M0 0Q-5 12 0 14Q5 12 0 0M-7 0L0-11 0 0Z',
    survey:'M0-14Q-7-6 0 5C-23-21-22 4-13 1Q-11-4 0 5L-6 10H0M-29-4Q-35 5-46 1',
    admiralty:'M0-9V12Q-15 6-15 0L-9 3M-15 0L-16 6M0-6H-8M0-9A3 3 0 0 1 0-15M-23-1Q-30-8-37-1T-51-1M-23 5Q-30-2-37 5T-51 5',
    sketch:'M0 0Q-35-8-58 1T-88 0Q-70-8-52 0T-30 0Q-33-6-38-2',
    atlas:'M0 12Q-25 0-47 1M-8 8Q-15-4-27-8Q-19 4-8 8M-21 4Q-35-8-46-7Q-39 1-21 4M-18 5Q-28 15-39 8Q-30 5-18 5M0-12L-3-5-11-5-5 0-7 7 0 3',
  };
  if (!details[a.id]) return '';
  return '<svg aria-hidden="true" class="ornament" viewBox="-180 -16 360 32" stroke="currentColor" fill="none">' +
    [1,-1].map(n=>'<g transform="scale('+n+' 1)"><path d="'+details[a.id]+'"/><path d="M-60 0H-178M-78 3H-165" opacity=".68"/><path fill="currentColor" d="M-53 0l-4-2-4 2 4 2Z"/></g>').join('')+'</svg>';
}

function vignette(g,a) {
  g.translate(32,14); g.scale(.42,.42);
  const line=(pts,w=1)=>stroke(g,pts,a.ink,w);
  g.strokeStyle=a.ink;
  g.beginPath(); g.arc(0,0,31,0,2*Math.PI); g.stroke(); g.clip();
  if (a.id==='folio') {
    for(let i=0;i<48;i++) {
      g.rotate(Math.PI/24);
      line([[0,10],[0,24+4*Math.sin(i/6)]],i%2 ? .8 : 1.5);
    }
  } else if(a.id==='situation') {
    for(let i=0;i<8;i++) {
      g.beginPath();g.ellipse(6-i*2,3+i,5+i*5,4+i*2.5,-.65,0,2*Math.PI);g.stroke();
    }
  } else if(a.id==='admiralty') {
    for(let i=0;i<16;i++) {
      g.rotate(Math.PI/8);
      line([[-3,0],[0,i%4 ? -15 : -28],[3,0]]);
    }
  } else if(a.id==='sketch') {
    for(const path of [[[-35,-13],[4,3],[17,5],[32,19]],[[-10,38],[4,3],[19,-34]]]) {
      line(path,4);stroke(g,path,a.paper,2);
    }
  } else {
    for(let i=-24;i<27;i+=12) {
      line([[i,-32],[i,32]],.6); line([[-32,i],[32,i]],.6);
    }
    const path=[[-27,-20],[-5,-8],[-11,6],[10,12],[18,31]];
    line(path,3); stroke(g,path,a.ink,7,1,[2,5]);
  }
}

function profile(container, a) {
  const chart = canvas(720, 98), g = chart.getContext('2d');
  const label = document.createElement('div'), heightText = document.createElement('em');
  label.append('Elevation  ·  W → E', heightText);
  container.append(label,chart);
  let pointer, previous;
  const map = document.getElementById('map');
  map.addEventListener('pointermove', e => { pointer = [e.clientX,e.clientY]; });
  map.addEventListener('pointerleave', () => { pointer = null; });
  return (dem, { sx, sy, z }) => {
    const x = pointer ? (pointer[0]-sx(0))/z : 0;
    const y = pointer ? (sy(0)-pointer[1])/z : 0;
    const here = pointer && Math.max(Math.abs(x),Math.abs(y)) < dem.E/2;
    const row = here ? y : 0, column = here ? x : 0;
    const key = here ? [Math.round(row),Math.round(column)].join() : 'centre';
    if (key === previous) return;
    previous = key;
    const height = u => dem.sample(dem.Z,u,row);
    const read = u => Math.round(height(u)) + ' m';
    heightText.textContent = (here ? 'Pointer' : 'Map centre') + '   ·   ' + read(column);
    const py = u => 89-77*(height(u)-dem.zmin)/(dem.zmax-dem.zmin||1);
    g.clearRect(0,0,720,98);
    for (let i=0;i<=12;i++) stroke(g,[[i*60,0],[i*60,98]],a.accent,1,.32);
    const pts = Array.from({length:361},(_,i)=>[2*i,py((i/360-.5)*dem.E)]);
    polyPath(g,[[0,98],...pts,[720,98]]); g.fillStyle=a.accent+'47'; g.fill();
    stroke(g,pts,a.accent,3);
    const px=720*(column/dem.E+.5);
    stroke(g,[[px,0],[px,98]],a.white,2);
    g.beginPath(); g.arc(px,py(column),7,0,Math.PI*2); g.fillStyle=a.white; g.fill();
  };
}

// Keep the clock and playback controls in place. The account and the
// reference material share the same margin, with one scroll area at a time.
function chapterPanel(ui, showRow) {
  const menu = document.createElement('div'), notes = document.createElement('section');
  menu.className = 'chapter-menu';
  notes.id = 'battle-notes';
  const list = document.createElement('button'), details = document.createElement('button');
  list.textContent = 'Chapters';
  details.textContent = 'Details';
  const views = [[list, ui.chList], [details, notes], [ui.srcBtn, ui.sources]];
  const footer = ui.srcBtn.parentElement;
  for (const [button, panel] of views) {
    button.setAttribute('aria-controls', panel.id);
    button.onclick = () => view(panel);
    menu.append(button);
  }
  footer.remove();
  const progress = document.createElement('div'), mode = document.createElement('button');
  progress.className = 'chapter-progress';
  mode.textContent = 'List only';
  mode.setAttribute('aria-controls', 'chapter-list');
  mode.onclick = () => {
    const compact = ui.chList.classList.toggle('compact');
    mode.textContent = compact ? 'Show text' : 'List only';
    showRow();
  };
  ui.chCount.before(menu, progress);
  progress.append(ui.chCount, mode);
  const heading = text => Object.assign(document.createElement('h2'), { textContent: text });
  const hint = document.getElementById('hint');
  // Details has its own scroll area. Give the result and losses a permanent heading.
  ui.outcome.remove();
  ui.outcome = document.createElement('section');
  ui.outcome.id = 'outcome';
  ui.outcome.tabIndex = -1;
  ui.outcome.append(heading('Outcome'), ui.outResult, ui.outBody);
  notes.append(heading('Place and date'), ui.sub, heading('Forces'), ui.legend, ui.outcome, hint);
  ui.chList.after(notes);
  function view(active) {
    for (const [button, panel] of views) {
      button.setAttribute('aria-pressed', panel === active);
      panel.hidden = panel !== active;
    }
    progress.hidden = ui.chList.hidden;
    if (!ui.chList.hidden) showRow();
  }
  function showOutcome() {
    view(notes);
    ui.outcome.focus({ preventScroll: true });
    notes.scrollTop = ui.outcome.offsetTop;
  }
  document.querySelector('.result').onclick = () => {
    ui.infoBtn.click();
    showOutcome();
  };
  view(ui.chList);
  return outcome => outcome ? showOutcome() : view(ui.chList);
}

function overprint(b,a) {
  const places=b.features.filter(f=>f.name && f.at && f.type!=='airstrike' && f.type!=='gunfire');
  a.approx=places.length>0 && places.every(f=>f.name.endsWith(' (about here)'));
  const sides=Object.values(b.sides);
  const palette = a.reverse ? ['#72f2ff','#ff977b','#ffef70','#d9bfff','#8bffac'] :
    ['#06497e','#a52016','#00614f','#693375','#663600'];
  const colors = sides.map((s,i)=>palette[i===0 ? 0 : i===sides.length-1 ? 1 : i+1]);
  a.mark = painter(a.mark,a,colors);
  sides.forEach((side,i) => { side.color=side.light=colors[i]; });
}

function setup(ui,b,a) {
  const body = document.body;
  body.dataset.study = a.id;
  if (a.pale) body.classList.add('light-sheet');
  if (a.modern) body.classList.add('modern-sheet');
  for (const [name, color] of Object.entries({navy:a.rail, gold:a.accent, white:a.white, 'map-ink':a.ink, 'map-halo':a.halo})) body.style.setProperty('--'+name,color);
  prepareSheet(ui, b.place);
  ui.opening.dataset.edition = a.name;
  const mast=ui.title.parentElement;
  mast.className='mast';
  mast.insertAdjacentHTML('beforeend',ornament(a));
  ui.opName.insertAdjacentHTML('beforebegin',ornament(a));
  if (mast.querySelector('.ornament')) new ResizeObserver(([e])=>{
    mast.classList.toggle('long',e.contentRect.height>parseFloat(getComputedStyle(ui.title).lineHeight)*1.5);
  }).observe(ui.title);
  const info = document.createElement('div');
  info.className='panel sides';
  const guide = document.createElement('aside');
  guide.className='guide';
  guide.setAttribute('aria-label','West–east elevation profile');
  guide.title='Move over the map to see the ground from west to east. Heights are exaggerated.';
  a.profile=profile(guide,a);
  info.append(guide);
  const group = document.createElement('div');
  group.className='army-key';
  const sides=Object.entries(b.sides);
  if (sides.length>3) body.classList.add('many-sides');
  sides.forEach(([id,side]) => {
    const item = document.createElement('div'), sign=canvas(68,52);
    const g=sign.getContext('2d'); g.scale(2,2);
    g.fillStyle=a.halo; g.fillRect(0,0,34,26);
    a.mark(g,17,13,side.color,'infantry','line');
    item.title=side.name;
    item.append(sign,({us:'US',japan:'Japanese',redstick:'Red Sticks'})[id] ?? id);
    group.append(item);
  });
  info.append(group);
  ui.caption.after(info);
  return ui.speedBox.querySelector('output');
}

function key(b,a) {
  const side=Object.values(b.sides)[0].color;
  const sign=(type,state='line',c=side) => g => a.mark(g,32,13,c,type,state);
  const rows=Object.values(b.sides).map(s=>[sign('infantry','line',s.color),s.name]);
  const types=new Set(b.units.map(u=>u.type));
  for (const [type,label] of Object.entries({armor:'Armour',artillery:'Artillery',cavalry:'Cavalry'})) {
    if (types.has(type)) rows.push([sign(type),label]);
  }
  const vessel = b.units.find(u => shipKind(u,a.war));
  if (vessel) rows.push([g => {
    g.translate(32,14); g.rotate(Math.PI/2); g.scale(.64,.64);
    ship(g,shipKind(vessel,a.war),b.sides[vessel.side].color,a.halo);
  },'Ship · bow shows heading']);
  rows.push([sign('infantry'),'Foot unit · one sign per formation, any strength'],
    [sign('infantry','firing'),'Firing or skirmishing · the bar flashes gold'],[sign('infantry','rout'),'Routed'],[sign('infantry','surrender'),'Surrendered'],
    [g => stroke(g,[[26,18],[32,11],[38,18]],side,2),'Moving · the point shows facing'],
    [g => stroke(g,[[6,20],[58,8]],side,2,.8,[6,5]),'Track · up to an hour of reconstructed movement'],
    [g => {
      stroke(g,[[9,13],[41,13]],side,1.5);
      g.beginPath(); g.arc(9,13,4,0,7); g.fillStyle=side; g.fill();
      a.mark(g,41,13,side,'infantry','line');
    },'Crowded units · the dot marks the position. Pause, point or zoom for signs.'],
    [g => {g.translate(32,14);g.scale(.48,.48);narrationRing(g,a,0,0);a.mark(g,0,0,side,'infantry','line');},'Unit named by the narrator'],
    [g => {stroke(g,[[7,19],[57,8]],a.road,4); stroke(g,[[7,19],[57,8]],a.halo,1.5);},'Road · approximate alignment']);
  const features = new Set(b.features.map(f => f.type));
  if (features.has('trench') || features.has('works')) rows.push([g => {
    stroke(g,[[5,18],[59,10]],a.works,3);
    stroke(g,[[5,18],[59,10]],a.works,6,1,[1.2,5]);
  },'Trench or fieldwork']);
  if (features.has('landing') || features.has('drop')) rows.push([g => {
    g.strokeStyle=a.alert; g.setLineDash([6,4]); g.strokeRect(12,5,40,18);
  },'Landing area while troops arrive']);
  if (features.has('gunfire') || features.has('airstrike')) rows.push([g => {
    g.strokeStyle=a.alert; g.setLineDash([5,4]); g.lineWidth=2;
    g.beginPath(); g.arc(32,14,11,0,Math.PI*2); g.stroke();
  },'Air attack or naval gunfire · approximate area']);
  if (vessel || features.has('gunfire')) rows.push([g => {
    stroke(g,[[12,20],[24,13],[36,10]],a.ink,3);
    stroke(g,[[12,20],[24,13],[36,10]],'#ffbd52',1.5);
    g.beginPath(); g.arc(37,10,3,0,2*Math.PI); g.fillStyle='#ff962f'; g.fill();
    for (let i=0; i<8; i++) stroke(g,[[51,16],[51+8*Math.sin(i*.785),16+8*Math.cos(i*.785)]],a.alert,1.6);
  },'Naval salvo · shell tracks and bursts ashore']);
  if (features.has('airstrike')) rows.push([g => {
    g.translate(32,14); g.scale(.78,.78); aircraft(g,a,strikeKind(a.war, b.features.find(f => f.type === 'airstrike')));
  },'Bombing run · bursts mark the target']);
  for (const kind of ['boat','lvt']) if (b.features.some(f => f.type === 'landing' && f.kind === kind)) rows.push([g => {
    g.translate(32,14); g.rotate(Math.PI/2); landingCraft(g,kind,8,false);
  },kind === 'boat' ? 'Landing boat · rings mark men wading' : 'Tracked landing vehicle · can cross a reef']);
  if (features.has('drop')) rows.push([g => {
    g.translate(32,14); g.scale(.78,.78); aircraft(g,a,'transport');
  },'Transports or gliders over the landing area']);
  if (b.features.some(f => f.kind === 'para')) rows.push([g => {
    g.translate(19,14); canopy(g); g.fillStyle=a.ink;
    for (const [x,y] of [[15,-4],[20,4],[25,-2],[30,3]]) g.fillRect(x,y,3,3);
  },'Parachutes · dots gather into their units']);
  if (features.has('cave')) rows.push([g => {
    g.fillStyle=a.ink; g.beginPath(); g.arc(32,17,6,Math.PI,Math.PI*2); g.fill();
  },'Cave mouth · crossed when sealed']);
  if (a.contour) rows.push([g => {for(const y of [5,12,19]) stroke(g,[[6,y],[25,y+5],[58,y]],a.line,1.5);},'Contours every '+a.iv+' m']);
  if (a.grid) rows.push([g => {for(const x of [12,32,52]) stroke(g,[[x,0],[x,28]],a.gridInk,1.5);},'Local grid · '+a.grid+' m squares']);
  if (a.lesson) {
    const gridOnly = a.id === 'trench' && !features.has('trench') && !features.has('works');
    rows.push([g => vignette(g,a), gridOnly ?
      'Read the local grid from the centre. Each square spans the same distance.' : a.lesson]);
  }
  rows.push([g => stroke(g,[[2,24],[24,5],[35,19],[58,12]],a.ink,2),'West–east section · move over the map to sample the terrain grid. Height exaggerated.']);
  return rows;
}

export const chosen = {
  revolution: 'folio', 'war-of-1812': 'admiralty', 'civil-war': 'atlas', ww1: 'trench', ww2: 'situation',
};

export function sheetPalette(war) {
  return designs[chosen[war]];
}

// Timed weather washes record an interval and a colour, with no condition name.
function skyIcon(t, b) {
  const tod = mod(t, 86400);
  const night = (b.sunriseT != null && tod < b.sunriseT) || (b.sunsetT != null && tod >= b.sunsetT);
  const weather = b.tints?.some(f => f.from <= t && t < f.until);
  const label = (night ? 'Night' : 'Day') + (weather ? ', weather overlay active' : '');
  const light = night
    ? '<path d="M18 3a13 13 0 1 0 11 17A13 13 0 0 1 18 3Z"/>'
    : '<circle cx="16" cy="16" r="7"/><path d="M16 2v4m0 20v4M2 16h4m20 0h4M6 6l3 3m14 14 3 3M6 26l3-3M23 9l3-3"/>';
  const cloud = '<path class="cloud" d="M11 29a5 5 0 0 1 0-10 7 7 0 0 1 13 1 4.5 4.5 0 0 1 1 9Z"/>';
  return `<svg class="sky" viewBox="0 0 32 32" role="img" aria-label="${label}">
    <g transform="${weather ? 'scale(.75)' : ''}">${light}</g>${weather ? cloud : ''}
  </svg>`;
}

export function sheetFor(war, study, battle) {
  const id = study === 'a' ? pairs[war][0] : study === 'b' ? pairs[war][1] : chosen[war];
  const a={id,war,...designs[id]};
  a.conflict=({revolution:'American Revolution','war-of-1812':'War of 1812','civil-war':'American Civil War',ww1:'First World War',ww2:'Second World War'})[war];
  a.white=a.pale ? '#2b211b' : '#fff7e7';
  a.alert=a.reverse ? '#ffbc74' : '#972711';
  a.type=id==='broadside' ? 'bold 16px Georgia' : 'bold 16px Arial';
  a.place=(f,town)=>{
    const hill=/^(Djebel|Eastern|Faïd Pass)/.test(f.name);
    const font = id==='contact' || id==='blueprint' ? 'bold 15px Courier New' :
      town || hill ? 'bold 18px Georgia' : f.rot || f.type || id==='survey' || id==='sketch' ? 'italic 16px Georgia' : '16px Georgia';
    // Keep other notes, such as "ruins" or "built over".
    const short=f.name.replace(/(?: \(about here\)|, about here| · about here)$/, '')
      .replace(/[,;]? about here\)$/, ')').replace('(about here; ', '(');
    const name=short===f.name || a.approx ? short : '≈ '+short;
    const ink=a.reverse || town ? a.ink : hill ? '#674323' : a.modern ? '#495455' : '#514b3b';
    return [town || id==='contact' ? name.toUpperCase() : name,font,ink];
  };
  furniture(a);
  let output, updated = -Infinity;
  const time=t=>a.modern ? [clockParts(t).h,clockParts(t).m].map(n=>String(n).padStart(2,'0')).join(':') : fmtTime(mod(t,86400));
  const date=(t,b)=>{
    const d=clockParts(t).day==null ? new Date(b.date+'T00:00:00Z') : new Date(t*1000);
    return d.getUTCDate()+' '+MONTHS[d.getUTCMonth()]+' '+d.getUTCFullYear();
  };
  return {
    id:'situation', design:id, plot, when:chapterNumber, paper:a.paper, ring:[a.halo,a.ink], kicker:a.name,
    overprint:b=>overprint(b,a),
    prepare(ui,b,showRow) {
      this.overprint(b);
      output=setup(ui,b,a);
      this.chapters=chapterPanel(ui,showRow);
    },
    build(b,T,dpr) {
      const navy=fleet(b,war);
      const field=fieldFire(b,navy.vessels,war==='ww1' || war==='ww2');
      const heavy=new Set(field.units.filter(u=>largePiece(pieceKind(u,war))));
      return { ...ground(b,T,dpr,a), ...navy, field, heavy, routes:routes(b,war),
        landings:b.features.filter(f => f.type === 'landing') };
    },
    zoom(b, s, requested) {
      const whole = Math.max(1, Math.min(s.r - s.l - 56, s.b - s.t - 44)) / b.extent;
      return Math.max(whole, Math.min(10 * whole, requested));
    },
    fit(b, s, W, H, box) {
      const scale = box ? Math.min((s.r - s.l - 56) / (box.x1 - box.x0), (s.b - s.t - 44) / (box.y1 - box.y0)) : 0;
      const zoom = this.zoom(b, s, scale);
      const x = box ? (box.x0 + box.x1) / 2 : 0, y = box ? (box.y0 + box.y1) / 2 : 0;
      return { x: x + (W - s.r - s.l) / (2 * zoom), y: y + (s.t + s.b - H) / (2 * zoom), zoom };
    },
    key:b=>key(b,a), time,
    cardMark(canvas, color, unit, state) {
      const kind = pieceKind(unit,war);
      const kit = troopKit(unit,war,battle);
      const w = kit ? 86 : 126, h = 80;
      canvas.width=w*2; canvas.height=h*2;
      const g = canvas.getContext('2d');
      g.scale(2,2);
      delete canvas.dataset.troop;
      delete canvas.dataset.ordnance;
      delete canvas.dataset.model;
      delete canvas.dataset.ship;
      if (kit) {
        canvas.dataset.troop=kit.mounted ? 'mounted' : 'foot';
        g.scale(w/112,h/104);
        return troop(g,kit);
      }
      if (kind) {
        canvas.dataset.ordnance=kind;
        const crew=crewKit(unit,war,battle,kind);
        canvas.dataset.model=crew.model;
        g.scale(w/168,h/108);
        return cardPiece(g,crew,state,color,a.halo);
      }
      const vessel = shipKit(unit,war);
      if (vessel) {
        canvas.dataset.ship=vessel.model;
        g.scale(w/224,h/140);
        shipCard(g,vessel,state);
        return vessel.label;
      }
    },
    hours(t) {
      const {h,day,month}=clockParts(t);
      return !h && day ? day+' '+MONTHS[month] : time(t);
    },
    clock(t, b) {
      return `<small>${date(t, b)}</small>${skyIcon(t, b)}<span class="time">${time(t)}</span>`;
    },
    rate(n, playing) {
      // Let the reader catch a changing number during an acceleration.
      const now = performance.now();
      if (playing && n && now - updated < 200) return;
      updated = now;
      const value=(n<1 ? +n.toFixed(1) : Math.round(n))+'×';
      if (output.value!==value) output.value=value;
    },
  };
}
