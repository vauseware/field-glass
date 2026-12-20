// Map effects only use the class and size of the piece.
import { isShip } from '../sound.js';
import { crewDress, troop } from './troops.js';

export function pieceKind(u,war) {
  const name = u.name ?? '';
  if (u.type === 'armor') {
    if (/armou?red cars?\b/i.test(name)) return 'car';
    if (war === 'ww1') {
      if (/Mark V/i.test(name)) return 'landship';
      if (/Schneider|Saint-Chamond|Whippet/i.test(name)) return 'assault';
      return 'light';
    }
    if (/Tiger|Panther|Mark VI/i.test(name)) return 'heavy';
    return /light tank/i.test(name) ? 'light' : 'tank';
  }
  if (u.type !== 'artillery' || isShip(u)) return null;
  if (/railway gun/i.test(name)) return 'rail';
  if (/rocket brigade/i.test(name)) return 'rocket';
  if (/Widerstandsnest|casemate/i.test(name)) return 'bunker';
  if (war==='ww1' || war==='ww2') return /155\s*mm|heavy|8-inch/i.test(name) ? 'howitzer' : 'field';
  return /siege|heavy|(?:18|24|30|32|42|64|100)-pound|(?:8|10|13)-inch/i.test(name) ? 'siege' : 'cannon';
}

const big = new Set(['heavy','siege','howitzer','rail','bunker']);
export const largePiece = kind => big.has(kind);

// Use the crew's army for dress and markings. Equipment can be imported
// or captured, and a coalition can field several armies on one side.
function crewArmy(side,name,war) {
  if (side==='axis') return /Centauro|Italian/i.test(name)?'italian':'german';
  if (side==='allied') {
    if (/French 75|African Artillery/i.test(name)) return 'french';
    if (/Armoured Brigade|^Gore Force|^Nickforce/i.test(name)) return 'british';
    return 'american';
  }
  if (war==='ww1' && /^French[- ]/i.test(name)) return 'french';
  return side==='de'?'german':side==='us'?'american':side;
}

function vehicle(name,army,war,desert) {
  if (war==='ww1') {
    if (/armoured car/i.test(name)) return 'austin';
    if (/Whippet|\(Light\) Tank Battalion/i.test(name)) return 'whippet';
    if (/Mark V/i.test(name)) return 'mark-v';
    if (/Schneider/i.test(name)) return 'schneider';
    if (/Saint-Chamond/i.test(name)) return 'saint-chamond';
    return 'renault-ft';
  }
  if (/armou?red car/i.test(name)) return army==='german'?'scout-car':'armoured-car';
  if (army==='german') {
    if (/Tiger(?!s left)|Mark VI\b/i.test(name)) return 'tiger';
    if (/Panther|Mark V\b/i.test(name)) return 'panther';
    if (/captured French/i.test(name)) return /light/i.test(name)?'french-light':'char-b';
    if (/assault gun|tank destroyer/i.test(name)) return 'assault-gun';
    if (/self-propelled/i.test(name)) return 'panzerjaeger';
    return desert || /Mark III/i.test(name)?'panzer-iii':'panzer-iv';
  }
  if (army==='italian') return 'm14';
  if (/Valentine|26th Armoured Brigade/i.test(name)) return 'valentine';
  if (/M18/i.test(name)) return 'hellcat';
  if (/tank destroyer battalion/i.test(name) && desert) return 'gun-halftrack';
  if (/\bDD tanks/i.test(name)) return 'sherman-dd';
  if (/light tank/i.test(name) && !/medium|Sherman/i.test(name)) return 'stuart';
  return 'sherman';
}

function gun(name,army,war,kind) {
  if (['rail','rocket','bunker'].includes(kind)) return kind;
  if (war==='ww1') return army==='german'?'field-77':'field-75';
  if (war==='ww2') {
    if (/Armored (Field Artillery|FA)|\bM7s?\b/i.test(name)) return 'priest';
    if (/self-propelled/i.test(name)) return 'sp-gun';
    if (/\b88s?\b/.test(name)) return 'flak-88';
    if (/6-pounder|57[- ]mm/i.test(name)) return 'anti-tank';
    if (/French 75/i.test(name)) return 'field-75';
    if (/pack|75[- ]mm|Airlanding Light/i.test(name)) return 'pack';
    if (kind==='howitzer') return 'heavy-howitzer';
    return army==='british'?'25-pounder':'howitzer';
  }
  if (/Parrott/i.test(name)) return 'parrott';
  if (/\brifle[sd]?\b/i.test(name) && !/James rifles/i.test(name)) return 'rifle';
  if (/carronade/i.test(name) && !/18-pounder/i.test(name)) return 'carronade';
  if (/^Two howitzers/i.test(name)) return 'short-howitzer';
  if (/\b(light|brass) 24-pounders/i.test(name)) return 'heavy-bronze';
  if (kind==='siege') return 'siege';
  if (/iron /i.test(name)) return 'iron';
  if (/\b3-pounder/i.test(name) && !/6-pounder/i.test(name)) return 'light-gun';
  return war==='civil-war'?'napoleon':'field-bronze';
}

export function crewKit(u,war,battle,kind=pieceKind(u,war)) {
  if (!kind) return null;
  const name=u.name || '', army=crewArmy(u.side,name,war);
  const desert=war==='ww2' && /Tunisia|Libya|Egypt|North Africa/i.test(battle.place);
  const tank=u.type==='armor';
  const model=tank?vehicle(name,army,war,desert):gun(name,army,war,kind);
  const garrison=/naval gun|sailors|marine battery|water battery|Mound Battery|Baratarians/i.test(name);
  const vehicleCard=tank || model==='priest' || model==='sp-gun';
  const dress=crewDress(u,war,battle,army,tank && model!=='gun-halftrack',desert);
  return {model,army,war,desert,dress,vehicleCard,garrison};
}

// Side elevations, 168 by 108. The muzzle is local to the tube so the
// firing flash follows its angle and length on every carriage.
const ink='#252320', iron='#495052', brass='#bc8737', paper='#fff3ce';
const shade='#18141b63', shine='#fff4c761', leather='#894629';
export function cardPiece(g,k,state,color,halo) {
  const {model,army,desert,war,dress}=k;
  const german=army==='german', british=army==='british', french=army==='french';
  const early=war==='ww1', modern=dress.modern;
  const base=desert && (german || british || army==='italian')?'#ca9e60':
    german?(early?'#798172':'#b59c68'):french?'#79908a':british?'#827649':'#73774d';
  const camo=(german && !desert && !early) || (early && (french || model==='renault-ft'));
  g.save();
  g.lineCap=g.lineJoin='round';
  function path(d,fill,line=ink,w=2) {
    const p=new Path2D(d);
    if (fill) {g.fillStyle=fill;g.fill(p);}
    if (line) {g.strokeStyle=line;g.lineWidth=w;g.stroke(p);}
  }
  const pen=(d,c=ink,w=1.6)=>path(d,null,c,w);
  const paint=(d,c)=>path(d,c,null);
  function dot(x,y,r,c,line,w=1.6) {
    g.beginPath();g.arc(x,y,r,0,2*Math.PI);
    if (c) {g.fillStyle=c;g.fill();}
    if (line) {g.lineWidth=w;g.strokeStyle=line;g.stroke();}
  }
  function wash(c,y,h) {
    const grad=g.createLinearGradient(0,y,0,y+h);
    grad.addColorStop(0,paper);grad.addColorStop(.16,c);
    grad.addColorStop(.54,c);grad.addColorStop(1,ink);
    return grad;
  }
  function plate(d,y,h,c=base) {
    paint(d,wash(c,y,h*1.3));
    if (camo) {
      g.save();g.clip(new Path2D(d));
      paint('M18 21L48 27Q27 46 57 50L43 74L22 74Q42 54 18 48ZM74 23Q67 39 83 44T94 71L113 71Q115 49 92 43L87 20Z',early?'#dcb36b':'#515936');
      paint('M59 28Q49 43 69 45T66 77H53Q71 58 57 52T46 24ZM108 24L118 62L133 68Z','#89452ec9');
      g.restore();
    }
    pen(d,ink,2.2);
  }
  function rivets(x,y,n,step) {
    for (let i=0;i<n;i++,x+=step) {
      dot(x,y,1.4,ink);dot(x-.35,y-.65,.8,paper);
    }
  }
  function crew(x,y,scale) {
    g.save();g.translate(x-50*scale,y);g.scale(scale,scale);
    troop(g,dress);g.restore();
  }
  function flash(x,y) {
    if (state!=='firing' && state!=='skirmish') return;
    g.save();g.translate(x,y);g.scale(.82,.82);
    dot(10,-5,7,'#95897366');dot(14,-10,5,'#aa967e55');
    path('M0 0L7 -9L7 -4L18 -6L12 0L17 5L8 3L7 9Z','#ffad28','#af4116',1.5);
    paint('M0 0L8 -3L6 0L11 2Z',paper);
    g.restore();
  }

  function wheel(x,y,r,spoked=false) {
    g.save();g.translate(x,y);
    const wood=modern?base:british?'#829399':french?'#77804a':war==='civil-war'?'#737647':'#987343';
    if (spoked) {
      dot(0,0,r,null,ink,6);dot(0,0,r,null,wood,2.7);
      for (let i=0;i<14;i++) {
        g.rotate(Math.PI/7);
        pen('M0 -4V-'+(r-2),ink,3.8);
        pen('M0 -4V-'+(r-2),wood,2.2);
      }
      dot(0,0,8,wash(wood,-8,16),ink);
    } else {
      dot(0,0,r,'#343331',ink);
      dot(0,0,r*.7,wash(base,-r,r*2.4),ink);
      dot(0,0,r*.5,null,shade,1.5);
      for (let i=0;i<6;i++) {
        g.rotate(Math.PI/3);dot(0,r*.47,r*.115,ink);
      }
    }
    const hub=spoked?4:r*.26;
    dot(0,0,hub,iron,ink,1.3);dot(-1,-1,hub*.55,shine);
    g.restore();
  }

  function gunner() {
    crew(31,4,.71);
    path('M11 68L40 63L44 95H32L25 83L20 96H7Z',dress.coat);
    path('M11 67L40 64V71L10 75Z',dress.belt);
    path('M16 47Q7 46 9 56L16 70L43 60L40 51L25 57Z',dress.coat);
    pen('M12 52L18 63L35 57',shine,2.5);
    path('M31 54L39 50L43 60L35 63Z',dress.trim);
    if (!modern && model!=='rocket') {
      const staff=war==='civil-war'?'M30 76Q59 46 70 43':'M30 71L62 33L70 41';
      pen(staff,ink,war==='civil-war'?2:4);
      if (war!=='civil-war') {
        pen(staff,'#c28e58',1.8);
        dot(70,41,2.7,'#e77529',ink,1);
      }
      if (british) pen('M32 55L35 63M35 54L38 61','#ecc255',1.6);
    }
    path('M40 53L47 48L53 50L52 56L42 60Z','#db9863',ink,1.4);
  }
  function cannon() {
    const large=model==='siege' || model==='heavy-bronze', short=model==='short-howitzer' || model==='carronade';
    const rifle=model==='parrott' || model==='rifle';
    const bronze=!rifle && model!=='siege' && model!=='iron';
    const c=bronze?brass:iron, carriage=british?'#849598':french?'#6f7846':war==='civil-war'?'#747847':'#976539';
    const r=large?29:model==='light-gun'?22:26;
    const len=short?54:model==='light-gun'?69:88, size=large?12:rifle?7:9;
    const angle=short?-.36:large?-.18:-.12;
    gunner();
    path('M4 88L40 71L64 51L99 48L104 65L54 80L21 97H5Z',wash(carriage,51,56));
    pen('M11 90L47 76L66 57H90',shine,3);
    pen('M17 84L24 95M47 68L54 79M57 60L65 76',ink,4);
    rivets(10,92,2,5);
    g.save();g.translate(60,53);g.rotate(angle);
    dot(-1,0,5,c,ink);
    g.scale(len/96,size/10);
    path('M4 -7L9 -11L33 -10L86 -6L95 -8V8L86 6L33 10L9 11L4 7Z',wash(c,-11,22));
    if (model==='parrott') path('M4 -13H29V13H4Z',wash('#34383d',-13,26));
    for (const x of rifle?[91]:[9,14,34,55,88,94]) {
      const h=x<35?11:x<56?9:8;
      pen('M'+x+' -'+h+'v'+(2*h),ink,3);
      pen('M'+x+' -'+h+'v'+(2*h-3),c,1.5);
    }
    pen('M8 -7L93 -4',bronze?'#ffe596':shine,2);
    pen('M96 -7V7',ink,3);
    g.scale(96/len,10/size);
    flash(len,0);
    g.restore();
    path('M61 54H93L98 67H58Z',carriage);
    rivets(65,59,4,9);
    if ((large && k.garrison) || model==='carronade') {
      path('M30 82H48V72H61V62H75V56H109L118 88H30Z',wash(carriage,56,49));
      pen('M49 80H110M70 69H109M64 63L64 85M99 57L104 84',ink,2.5);
      rivets(52,76,5,13);
      for (const x of [43,102]) {
        dot(x,87,11,carriage,ink,3);dot(x,87,4,iron,ink);
      }
    } else {
      if (large) {
        path('M36 75L60 56H99V69L38 86Z',carriage);
        rivets(48,75,3,6);
      }
      wheel(large?90:84,96-r,r,true);
    }
    if (rifle) {
      for (const x of [120,131]) {
        path('M'+x+' 96v-12l4 -6l4 6v12Z',iron);
        pen('M'+x+' 92h8',brass,2);
      }
    } else {
      for (const [x,y] of [[124,94],[133,94],[128,86]]) dot(x,y,4.4,wash(iron,y-5,9),ink,1);
    }
  }

  function fieldGun() {
    const flak=model==='flak-88', pack=model==='pack', heavy=model==='heavy-howitzer';
    const vintage=early || model==='field-75';
    const antiTank=model==='anti-tank', platform=model==='25-pounder';
    const r=pack?16:vintage?26:21;
    const y=flak?39:pack?60:antiTank?55:49;
    const end=pack?125:heavy?141:platform || model==='field-77'?135:149;
    gunner();
    path('M6 93L56 69L67 48L92 49L86 75L21 98H5Z',wash(base,48,65));
    pen('M14 94L64 74L73 51',shine,3);
    pen('M11 88L16 98M34 80L38 90',ink,3);
    g.save();g.translate(58,y);
    g.rotate(heavy?-.32:pack?-.29:antiTank?0:vintage?-.075:-.16);
    const bore=heavy?7:flak?5:antiTank?3:4;
    path('M0 -9H33L40 0L30 11H4Z',wash(iron,-9,20));
    path('M11 1H70L65 11H13Z',wash(base,1,12));
    pen('M19 6H62',ink,2);
    tube(19,0,end-58,bore,heavy);
    g.restore();
    if (antiTank) {
      plate('M72 38H89L94 62L87 74H72Z',38,36);
      rivets(76,43,3,5);
      pen('M74 52H88',ink,2);
    } else if (!pack) {
      plate(flak?'M78 20H91V70H72Z':'M81 33H94L88 72H73Z',flak?20:33,47);
      pen('M86 36L82 58',shine,2);
      rivets(79,63,2,5);
    }
    dot(57,63,8,null,ink,2.4);
    pen('M50 63H64M57 56V70',ink,2);
    if (flak) {
      path('M67 54H86L91 86L115 89L120 97H35L41 90L62 84Z',wash(base,54,51));
      rivets(49,92,6,11);
    } else wheel(79,97-r,r,vintage);
    if (platform) {
      path('M38 96L50 91H110L121 96L110 100H50Z',base);
      pen('M52 96H106',ink,1);
    }
    for (const x of platform?[123,131,139]:[111,119,127]) {
      path('M'+x+' 96v-15l3 -8l3 8v15Z',brass,ink,1.4);
      pen('M'+(x+1)+' 82h4',ink,3);
    }
  }

  function emplacement() {
    if (model==='rocket') {
      gunner();
      pen('M47 97L81 41L108 96M81 41L77 96',ink,5);
      pen('M47 97L81 41L108 96',leather,2.7);
      pen('M19 74L136 15',ink,5);pen('M19 74L136 15','#bd8c54',2);
      path('M94 29L128 12L143 12L132 21L99 39Z',wash('#ad4331',14,29));
      flash(143,14);
    } else if (model==='rail') {
      crew(27,11,.62);
      pen('M4 98H158',iron,4);
      for (const x of [21,39,111,129]) wheel(x,88,9);
      plate('M7 66H144V80H7Z',66,14);
      rivets(13,73,13,10);
      plate('M42 65L62 37H85L103 65Z',37,34);
      g.save();g.translate(43,55);g.rotate(-.33);
      tube(0,0,111,7,false);
      path('M0 -13H48V13H0Z',wash(base,-13,27));
      rivets(6,5,5,9);
      g.restore();
      dot(74,47,8,iron,ink);
    } else {
      path('M5 96L15 31L119 29L126 96Z',wash('#a59b80',25,100));
      path('M21 47L110 45L114 73H17Z','#302f26');
      crew(41,39,.52);
      path('M11 72H121L127 97H5Z',wash('#968d74',68,61));
      path('M7 43L12 21L120 19L129 43Z','#b4ab95');
      pen('M11 39L124 37M20 87L84 86',shade,3);
      tube(73,58,148,5,false);
      dot(80,59,13,base,ink);
      rivets(21,28,8,12);
    }
  }

  function tube(x,y,end,r,brake) {
    const d='M'+x+' '+y+'H'+end;
    pen(d,ink,r*2+3);
    pen(d,base,r*2);
    pen('M'+x+' '+(y-r*.52)+'H'+end,shine,1.8);
    pen('M'+end+' '+(y-r)+'v'+(2*r),ink,3);
    if (brake) {
      g.save();g.translate(end,y);
      path('M-10 -6H2V6H-10L-13 2V-2Z',wash(base,-6,13));
      pen('M-6 -2V2M-2 -2V2',ink,2);
      g.restore();
    }
    flash(end+2,y);
  }

  function marking(x,y,size) {
    g.save();g.translate(x,y);g.scale(size/20,size/20);
    if (german) {
      for (const [c,w] of [[paper,9],[ink,5]]) {
        g.lineCap='butt';pen('M-10 0H10M0 -10V10',c,w);
      }
    } else if (early && british) {
      pen('M-5 -8V8M5 -8V8',paper,5);
      pen('M0 -8V8','#b63723',5);
    } else if (french) {
      dot(0,0,9,'#b33925');dot(0,0,6,paper);dot(0,0,3,'#265384');
    } else if (british) {
      path('M-9 -7H9V7H-9Z','#a92f22',paper,1.4);
      pen('M-3 -7V7M3 -7V7',paper,3);
    } else if (army==='italian') {
      pen('M-9 0H9','#a52f22',11);pen('M-3 -5V5M3 -5V5',paper,2);
    } else if (!early) {
      paint('M0 -10L2 -3L10 -3L4 1L6 9L0 4L-6 9L-4 1L-10 -3L-2 -3Z',paper);
    }
    g.restore();
  }
  function tread(d) {
    path(d,'#403d35',ink,8);
    g.setLineDash([2,4]);pen(d,'#82796b',5);g.setLineDash([]);
  }
  function tracks(x,w,n,paired=false) {
    g.save();g.translate(x,0);g.scale(w/112,1);
    tread('M7 63H105Q117 66 107 79L96 93H16L3 78Q-4 66 7 63Z');
    wheel(10,73,8);wheel(102,73,8);
    const step=74/(n-1);
    for (let i=0;i<n;i++) wheel(19+i*step,84,Math.min(11,step*.56));
    if (paired) {
      for (let i=0;i<n;i+=2) {
        g.save();g.translate(19+(i+.5)*step,0);
        path('M-10 67H10L6 80H-6Z',wash(base,67,16));
        pen('M-5 71H5M-4 75H4',ink,1.5);
        g.restore();
      }
    }
    g.restore();
  }

  function landship() {
    crew(86,0,.44);
    plate('M24 60L33 36H62V30H110V56Z',30,35);
    rivets(69,36,5,8);
    tread('M11 56L110 41Q149 30 141 52L110 88L94 94H42L9 72Q1 65 11 56Z');
    plate('M13 61L121 46L136 47L103 84L91 89H43L14 70Z',46,46);
    for (const x of [20,125]) dot(x,x===20?66:54,6,iron,ink);
    pen('M41 80L94 80L114 57M38 62L37 77',ink,2.5);
    rivets(47,85,8,6);
    marking(105,63,20);
    tube(81,63,140,3,false);
    plate('M45 57L78 52L91 57V74L80 79H45Z',52,28);
    path('M77 53L90 58V74L77 78Z',shade);
    path('M53 60H69V74H53Z',base,ink,1.4);
    pen('M56 64H66',ink,3);
    rivets(49,76,4,8);
  }

  function earlyTank() {
    if (model==='mark-v') return landship();
    if (model==='renault-ft') {
      crew(77,0,.425);
      path('M8 96L24 66H49V79H28L22 96Z',iron);
      plate('M27 64L50 49H95L126 70L101 92H40Z',49,45);
      tracks(35,90,8);
      wheel(119,69,19);
      pen('M35 66L52 59H98M61 58H97L116 50',ink,4);
      plate('M49 49L59 30L91 29L102 42L96 54H49Z',29,26);
      rivets(55,49,6,7);
      tube(94,41,127,3.5,false);
      path('M90 35L102 36V47L90 50Z',iron);
      marking(74,40,15);
      return;
    }
    if (model==='whippet') {
      crew(47,0,.46);
      tracks(13,129,11);
      plate('M14 64V42L27 35H70L79 43V54H129L139 69L111 81L26 80Z',35,50);
      pen('M16 66L73 54V38M28 41V61M49 38V58',ink);
      rivets(27,73,11,9);
      for (let x=92;x<120;x+=5) pen('M'+x+' 59l3 8',ink,2);
      marking(122,66,16);
      tube(65,45,100,2,false);
      dot(66,45,6,iron,ink);
      return;
    }
    const long=model==='saint-chamond';
    crew(53,2,.54);
    tracks(long?34:20,long?76:94,8);
    plate(long?'M7 38L119 36L131 65L108 74L22 73L5 61Z':
      'M16 39L98 37L134 60L107 76H20Z',36,40);
    path('M34 40H54V72H34Z',shade,ink,1.5);
    rivets(24,68,10,9);
    pen('M39 46H47M81 46H96',ink,4);
    marking(69,55,21);
    tube(long?119:98,56,long?148:126,4,false);
    dot(long?119:98,56,9,iron,ink);
  }

  function cars() {
    const half=model==='gun-halftrack', austin=model==='austin';
    crew(54,1,.5);
    if (half) tracks(10,74,4);
    plate('M10 54H119L135 66V79H10Z',54,29);
    if (!half) wheel(32,81,16);
    if (model==='scout-car') {wheel(61,83,13);wheel(88,83,13);}
    wheel(115,81,16);
    if (half) {
      tube(65,40,148,3.5,false);
      plate('M10 45H67L73 27H85L91 54L81 69H12Z',27,43);
    } else {
      plate('M23 54L34 31H82L99 56Z',31,26);
      tube(83,42,austin?113:134,2.6,false);
      plate(austin?'M26 34Q30 29 48 31V57H26ZM48 34Q62 27 84 33V57H48Z':
        'M30 47L41 33H79L87 43L81 55H32Z',30,28);
    }
    pen('M96 59H124M15 59H46',shine,3);
    rivets(93,62,5,7);
    marking(63,half?56:44,17);
  }

  function charB() {
    crew(74,0,.45);
    tread('M9 59L18 50H121Q140 54 125 78L109 93H29L10 75Z');
    plate('M15 60L24 55H119L121 67L104 84H27Z',55,34);
    rivets(33,89,12,6);
    path('M21 62H51V76H25Z',shade);
    for (let x=25;x<=45;x+=5) pen('M'+x+' 64l3 10',ink,2);
    dot(83,70,11,base,ink);dot(83,70,4,iron,ink);
    tube(93,41,134,3,false);
    plate('M47 55L55 32L82 30L103 43L95 54Z',30,24);
    marking(72,43,17);
    path('M111 66H137V74H107Z',iron);
  }

  function tank() {
    const tiger=model==='tiger', panther=model==='panther', assault=model==='assault-gun';
    const open=['priest','sp-gun','panzerjaeger'].includes(model);
    const sherman=model.startsWith('sherman'), hellcat=model==='hellcat';
    const small=['stuart','french-light','m14'].includes(model);
    const valentine=model==='valentine';
    const long=tiger || panther || model==='panzer-iv' || assault || hellcat;
    const muzzle=long?148:small || valentine?126:open?135:141;
    const bore=tiger?4.7:small?2.6:3.6;
    // The aerial, commander and hatch sit behind the turret lip.
    pen('M29 55L19 11',ink,1.4);
    crew(small?64:54,0,.44);
    if (!open && !hellcat) {
      path(small?'M48 36V30H76V36Z':'M38 34V28H68V34Z',wash(base,28,9));
      pen(small?'M49 30L42 18':'M39 28L31 15',ink,4);
    }
    const wheels=tiger || panther?8:hellcat?5:small && model!=='m14'?4:
      model==='m14' || model==='panzer-iv'?8:6;
    tracks(small?19:9,small?96:115,wheels,sherman || model==='priest' || model==='stuart' || model==='m14');
    plate(panther?'M7 57L14 47H103L135 64L121 69H9Z':
      sherman?'M9 67L14 49H97L124 65L121 72H12Z':
      small?'M17 69L22 51H94L117 65L111 71Z':'M7 51H109L129 64L122 70H9Z',48,25);
    if (model==='sherman-dd') {
      path('M3 53L24 49L94 51L129 56L132 65H7Z','#887957');
      pen('M6 57L119 61M36 51V64M92 51V64',ink,2);
    }
    const y=assault?50:42;
    tube(83,y,muzzle,bore,long && !hellcat);
    if (open) {
      plate('M13 34H71L86 27L100 54L88 64H18Z',29,38);
      pen('M25 38L26 57M72 36L79 58',ink);
    } else if (valentine) {
      plate('M30 50L35 36L49 31H74L81 37V54H34Z',31,26);
      path('M70 34H86V50H70Z',wash(base,34,18));
      rivets(38,51,5,6);
    } else if (tiger) {
      plate('M19 35L44 31H90V55H20Z',31,26);
      path('M85 30H99L102 53H86Z',wash(base,30,26));
      pen('M34 35V53M22 44H32',ink);
      dot(72,43,7,base,ink);
    } else if (panther || assault || hellcat) {
      plate(assault?'M20 57L33 36H79L98 56Z':hellcat?'M19 33L81 32L99 42L86 52H36Z':
        'M29 49L39 30H76L92 49L88 53H33Z',30,25);
      dot(89,y,9,wash(base,y-9,19),ink);
    } else if (sherman || model==='french-light') {
      plate(sherman?'M30 50Q20 34 45 31L69 30Q91 30 94 47L83 54H34Z':
        'M42 52Q36 34 59 33Q79 31 91 48L83 54Z',30,26);
      path('M79 34L90 35L96 48L83 51Z',wash(base,34,19));
    } else {
      plate(small?'M40 53L45 34L79 32L90 49L83 55Z':
        'M21 37L36 35L41 31H79L93 46L82 54H31Z',31,26);
      rivets(small?48:37,50,5,7);
      path('M81 34H90L95 47L85 50Z',wash(base,34,18));
    }
    marking(small?63:52,assault?46:42,assault?14:18);
    pen(small?'M16 68H117':'M5 67H128',ink,4);
    pen(small?'M16 67H117':'M5 66H128',base,2);
    rivets(27,62,9,9);
    // Stowed kit and front lamp.
    path('M16 54L38 53L40 62H16Z',wash('#9c8053',53,10),ink,1.5);
    pen('M22 54V62M33 54V62',ink,2);
    dot(small?102:111,59,3,paper,ink);
  }

  g.fillStyle='#39200e30';
  g.beginPath();g.ellipse(73,97,68,4,0,0,Math.PI*2);g.fill();
  if (['rail','rocket','bunker'].includes(model)) emplacement();
  else if (model==='char-b') charB();
  else if (!modern) cannon();
  else if (!k.vehicleCard) fieldGun();
  else if (['austin','armoured-car','scout-car','gun-halftrack'].includes(model)) cars();
  else if (early) earlyTank();
  else tank();
  if (state==='surrender') {
    pen('M19 92L140 13',halo,7);pen('M19 92L140 13',ink,3);
  } else if (state==='rout') {
    g.setLineDash([10,6]);pen('M46 103H122',color,4);
  }
  g.restore();
}
