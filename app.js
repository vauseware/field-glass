import { ringOf, cardSpot, leader, SPEEDS, STATE_TEXT, MONTHS, normalizeBattle, resumeTime, unitAt, shape, dots, dropAt, airGround, landingAt, eventAt, followBox, followAim, easeCam, lookAhead, advance, defaultSpeed, fmtTime, parseTime, mod, clockParts,
  captionPage, paginate, pageTimes, timeOfDay, nearest, storyLinks, linkTarget, chapterBox, chapterClock, shipLength, caveAt } from './sim.js';
import { themeFor, classicThemeFor } from './themes.js';
import { watchUpdates } from './updates.js';
import { WARS, showSplash } from './splash.js';
import { isStatic, canvas as newCanvas } from './themes/paint.js';
import { ERAS, soundFor, library, credits } from './sound.js';
import { musicFor, musicLibrary, piecesFor, startPieces, mood as musicMood, calmer, gainOf, aftermathAt, fightingNow } from './music.js';

const $ = s => document.querySelector(s);
const canvas = $('#map');
let ctx = canvas.getContext('2d'); // the 3D spike (view3d.js) points it at its own canvases for a frame
const ui = { play: $('#play'), speed: $('#speed'), scrub: $('#scrub'), clock: $('#clock'), follow: $('#follow'), bar: $('#bar'),
  top: $('#top'), title: $('#title'), sub: $('#sub'), legend: $('#legend'), caption: $('#caption'), capTitle: $('#cap-title'), capText: $('#cap-text'), capWhen: $('#cap-when'),
  hover: $('#hover'), sources: $('#sources'), srcBtn: $('#src-btn'), srcList: $('#src-list'), lapse: $('#lapse'),
  marks: $('#marks'), splash: $('#splash'), home: $('#home'), legendDlg: $('#legend-dlg'), legendList: $('#legend-list'),
  outcome: $('#outcome'), outResult: $('#out-result'), outBody: $('#out-body'),
  card: $('#card'), cardSwatch: $('#card-swatch'), cardTitle: $('#card-title'), cardKind: $('#card-kind'), cardClose: $('#card-close'),
  cardDetails: $('#card-details'), cardName: $('#card-name'), cardCmd: $('#card-cmd'), cardCmdLabel: $('#card-cmd-label'), cardSide: $('#card-side'),
  cardStrength: $('#card-strength'), cardState: $('#card-state'),
  fx: $('#fx'), fonts: $('#theme-fonts'), kicker: $('#kicker'), hours: $('#hours'), loading: $('#loading'),
  opening: $('#opening'), opName: $('#op-name'), opDate: $('#op-date'), chTitle: $('#chapter-title'),
  clockBox: $('#clock-box'), speedBox: $('#clock-box .speed'), infoBtn: $('#info-btn'), topClose: $('#top-close'), chCount: $('#ch-count'), chList: $('#chapter-list'),
  capPips: $('#cap-pips'), track: $('#track'), tickTip: $('#tick-tip'), settingsBtn: $('#settings-btn'), fullscreenBtn: $('#fullscreen-btn'),
  immersiveBtn: $('#immersive-btn'), immersiveExit: $('#immersive-exit'), immersiveGear: $('#immersive-gear'), immersiveSay: $('#immersive-say'), settings: $('#settings'), map3d: $('#map3d'), threeD: $('#three-d'), titles: $('#titles'), captions: $('#captions'),
  keysDlg: $('#keys-dlg'), keysList: $('#keys-list'), keysLabel: $('#keys-label'), legendLabel: $('#legend-label'), narrationVol: $('#vol-narration'), volMusic: $('#vol-music'),
  speakers: document.querySelectorAll('.speaker'), soundOn: $('#sound-on'), volSound: $('#vol-sound'), srcSounds: $('#src-sounds'), srcSoundList: $('#src-sound-list') };

let B = null, skin = null, sheet = null, buildMs = 0; // the battle, its skin (themes.js), what the skin built for it and how long that took
let t = 0, playing = false, speed = 10, curEvent = null, shownEvent = null;
// The chapter the story is on. The time before the first chapter is that chapter's (sim.js chapterSeconds): its line is
// read and its caption shown from the end of the opening shot, so the shot lands on the frame Follow keeps.
const story = () => curEvent ?? B?.events[0] ?? null;
let cam = { x: 0, y: 0, zoom: 0.5 }, framing = {}, lapsing = false; // framing: what Follow remembers between frames (sim.js followBox)
let timing = null, pace = 10, cuesAt = null; // chapter clock, current rate and the last time checked for sound cues
let quiet = false; // the scrubber or an arrow key moved the clock since the last frame: a chapter it lands in gets no title
let W = 0, H = 0, DPR = 1, last = performance.now();
let airClock = 0; // real seconds of play, which fly the aircraft of an air strike
const smoke = [], pops = [], placed = []; // placed: label boxes drawn this frame, so labels avoid each other
let popN = 0; // live muzzle flashes are pops[0..popN); the objects past it are kept for reuse
let mouse = null, selected = null, cardAt = null, cardSwap = 0; // cardAt: the card's eased screen position
let opening = null; // the opening shot while it runs, { e, wide, target, beats, hold, cover }
let snd = null; // the battle's sound (sound.js), silent until the first Play
let mus = null, over = Infinity, calm = calmer(); // the battle's music, the battle time the aftermath begins (music.js aftermathAt), and the hold on its battle piece
let startMus = null, splashWar = null; // the start screen's marches, and the war it shows
const musicLib = musicLibrary(); // the manifest only; the pieces load on the first frame that wants them

// ---------- loading ----------

async function loadBattle(id) {
  const war = list.find(e => e.id === id)?.war, era = ERAS[war];
  const [raw, terrain, spoken, lib] = await Promise.all([
    fetch(`battles/${id}/battle.json`).then(r => r.json()),
    fetch(`battles/${id}/terrain.json`).then(r => r.json()),
    fetch(`battles/${id}/audio/manifest.json`).then(r => (r.ok ? r.json() : null)).catch(() => null), // a battle not yet narrated has none
    library(era), // the sound manifests only; the takes load on the first Play
  ]);
  raw.events?.forEach((e, i) => { e.line = spoken?.chapters[i]; }); // the manifest lists chapters in battle.json's order
  const b = normalizeBattle(raw), args = new URLSearchParams(location.search);
  const theme = themeFor(b, args.get('theme'), args.get('study'));
  if (theme !== classicThemeFor(b)) theme.preview?.(b);
  ui.loading.hidden = false; // the layer takes a moment on a slow machine: parchment rather than a stale map
  await wearSkin(theme);
  setShortcuts(theme);
  theme.prepare?.(ui, b, showRow);
  await new Promise(r => { requestAnimationFrame(() => setTimeout(r)); setTimeout(r, 100); }); // let it paint; a hidden tab has no frames
  const t0 = performance.now();
  sheet = theme.build(b, terrain, DPR); skin = theme;
  v3?.dispose?.(); v3 = null; ground = terrain; // the 3D view is built when immersive mode first wants it
  buildMs = performance.now() - t0;
  theme.ambient(ui.fx, sheet); ui.fx.style.setProperty('--dark', 0); fxDark = 0;
  ui.loading.hidden = true;
  B = b;
  stopVoice();
  smoke.length = 0; curEvent = shownEvent = null; select(null);
  speed = SPEEDS.includes(b.speed) ? b.speed : 10;
  const dur = b.endT - b.startT;
  ui.speed.innerHTML = '';
  for (const s of SPEEDS) if (s <= 120 || dur / s >= 120) ui.speed.add(new Option(`${s}×`, s)); // the big speeds only when the battle lasts
  ui.speed.value = speed;
  ui.scrub.min = b.startT; ui.scrub.max = b.endT;
  ui.speedBox.dataset.lapse = `» ${b.lapse}×`;
  sizeClock();
  storyCut = storyLinks(b);
  buildChapters(b); buildLegend(b); layoutTrack();
  ui.title.textContent = b.name; ui.kicker.textContent = skin.kicker;
  ui.sub.textContent = `${b.place} · ${b.dateText ?? b.date}`;
  ui.legend.innerHTML = Object.values(b.sides).map(s => `<span><i style="background:${s.color}"></i>${s.name}</span>`).join('');
  const o = b.outcome;
  ui.outcome.hidden = !o;
  if (!skin.plot) ui.outcome.open = false;
  if (o) {
    ui.outResult.textContent = o.result;
    ui.outBody.innerHTML = o.losses.map(([s, text]) => {
      const ids = [].concat(s);
      return `<p><b>${ids.map(i => `<i style="background:${b.sides[i].color}"></i>`).join('')} ${ids.map(i => b.sides[i].name).join(' and ')}.</b> ${text}</p>`;
    }).join('') + (o.note ? `<p class="note">${o.note}</p>` : '');
  }
  ui.srcList.innerHTML = (b.sources ?? []).map(s => `<li>${s}</li>`).join('');
  snd?.close?.();
  snd = soundFor(b, era, lib, skin.briefing); hearPrefs();
  mus?.close(); mus = musicFor(piecesFor(await musicLib, b.id)); over = aftermathAt(b); calm = calmer();
  if (new URLSearchParams(location.search).has('mixer')) snd.mixer(document.body); // the layer faders, to set the mix by ear
  const credit = credits(lib, era, b, skin.briefing);
  ui.srcSounds.hidden = !credit.length;
  ui.srcSoundList.replaceChildren(...credit.map(m => { // manifest text, so as text, never markup
    const li = document.createElement('li'), a = document.createElement(m.source ? 'a' : 'span');
    a.textContent = m.title;
    if (m.source) { a.href = m.source; a.target = '_blank'; a.rel = 'noopener'; }
    const terms = m.licence === 'own' ? 'made for Field Glass' : m.licence.replace(/^CC-BY-SA-/, 'CC BY-SA ').replace(/^CC-BY-/, 'CC BY ');
    li.append(a, ` by ${m.author}, ${terms}${m.equipment ? `: ${m.equipment}${m.standIn ? ' (stand-in)' : ''}` : ''}.`);
    return li;
  }));
  const v = b.view ?? { x: 0, y: 0, width: b.extent };
  cam = { x: v.x, y: v.y, zoom: Math.min(W, H) / v.width }; framing = {};
  ui.follow.checked = ui.lapse.checked = true;
  clampCam();
  const [link, , at, play, pickId, warp, shotTitle, legend, outcome, shotOpening, immersed, bench] = location.hash.match(/^#([^@,]*)(?:@([^,]+))?(,play)?(?:,select=([^,]+))?(,warp)?(,title)?(,legend)?(,outcome)?(,opening)?(,immersive)?(,bench)?$/) ?? [];
  voice.off = !!warp;
  const saved = resume?.id === id ? resume : null;
  const run = saved ? saved.playing : !!play;
  seek(saved ? resumeTime(b, saved) : at ? parseTime(at) : b.startT, !!saved || !!at);
  if (saved?.playing) snd?.start();
  setPlaying(run); setDrawer(!run || !!outcome, !!outcome);
  if (!saved && link === `#${id}`) startOpening(true); // a bare link waits on the cover; any time or flag goes straight to the battle
  if (legend) ui.legendDlg.showModal(); // screenshots
  if (pickId) select(b.units.find(u => u.id === pickId) ?? null); // screenshots: the card open on this unit
  document.body.classList.toggle('nofade', !!warp); // screenshots: skip the caption and card fades, and the chapter title unless ,title holds it
  if (immersed && !skin.plot) { // screenshots and the bench: in immersive mode, already tilted (ADR-0028)
    setImmersive(true);
    if (ui.threeD.checked) { await build3d(); if (v3) tilt3 = 1; }
  }
  if (warp) { // five seconds of frames for screenshots, framed around the caption, with the card beside its unit
    await document.fonts.ready; rects = null; capWeights = null; // the Fell faces resize the panels
    step(0); updateHud();
    for (let i = 0; i < 300; i++) step(1 / 60);
    draw(); updateHud(); draw(); pointOut(); // twice, so the arrow and the card's leader line stand where the card does
    if (shotTitle) { showTitle(curEvent); ui.chTitle.classList.add('held'); }
  }
  if (shotOpening) { // screenshots: the opening held at its title
    await document.fonts.ready; rects = null; capWeights = null;
    startOpening(); opening.e = opening.hold = skin.plot ? opening.beats.titleIn + opening.beats.titleInFor : 3.2; step(0); draw();
  }
  if (bench) { // per-frame draw cost; tools/bench.sh. In the tilted view a frame is draw3d's, and it waits on WebGL too
    const gl = v3 && tilt3 ? ui.map3d.getContext('webgl2') ?? ui.map3d.getContext('webgl') : null;
    (await import('./tools/bench.js')).bench(gl ? `${skin.id} 3d` : skin.id, ctx, gl ? () => draw3d(1 / 60) : draw, buildMs, gl);
  }
  location.hash = id;
}

// Dress the page for a skin: its class on <body> for the chrome, its fonts, loaded before the layer draws with them.
async function wearSkin(theme) {
  document.body.className = document.body.className.replace(/\btheme-\S+/g, '').trim();
  document.body.classList.add(`theme-${theme.id}`);
  if (theme.fonts && ui.fonts.getAttribute('href') !== theme.fonts) {
    const loaded = new Promise(r => { ui.fonts.onload = ui.fonts.onerror = r; });
    ui.fonts.href = theme.fonts;
    await loaded;
  }
  await Promise.all(theme.faces.map(f => document.fonts.load(f).catch(() => {})));
}

// ---------- camera ----------

const w2sx = x => (x - cam.x) * cam.zoom + W / 2;
const w2sy = y => (cam.y - y) * cam.zoom + H / 2;

// Screen rects {l,t,r,b} the panels leave clear: each panel is cut away by trimming one side, every combination of trims
// giving one candidate. Measured only when a panel or the window changes. `clear` is the candidate in use; the camera moves it to whichever shows the action
// biggest, and a re-measure keeps the nearest new one, so a panel growing a few pixels never swings the view across.
let rects = null, clear = null;
const area = r => (r.r - r.l) * (r.b - r.t), gap = (r, c) => Math.abs(r.l - c.l) + Math.abs(r.t - c.t) + Math.abs(r.r - c.r) + Math.abs(r.b - c.b);
function safeRect() {
  if (!rects) {
    rects = measureSafe();
    clear = rects.reduce((a, r) => (clear ? gap(r, clear) < gap(a, clear) : area(r) > area(a)) ? r : a);
  }
  return clear;
}
function measureSafe() {
  const shows = el => el.checkVisibility({ visibilityProperty: true });
  const m = 10, panels = [...document.querySelectorAll('[data-clear]')].filter(el => shows(el) && (el !== ui.caption || captionShows())).map(el => el.getBoundingClientRect());
  V.avoid = panels.map(p => ({ l: p.left, t: p.top, r: p.right, b: p.bottom })); // for the skin's map furniture
  const out = [], bar = shows(ui.bar) ? ui.bar.getBoundingClientRect().top : H;
  const trim = (i, s) => {
    if (s.r - s.l < 80 || s.b - s.t < 80) return;
    if (i === panels.length) return out.push(s);
    const p = panels[i];
    if (p.right <= s.l || p.left >= s.r || p.bottom <= s.t || p.top >= s.b) return trim(i + 1, s);
    trim(i + 1, { ...s, t: p.bottom + m }); trim(i + 1, { ...s, b: p.top - m });
    trim(i + 1, { ...s, l: p.right + m }); trim(i + 1, { ...s, r: p.left - m });
  };
  if (skin?.plot) {
    const l = ui.top.offsetWidth;
    V.avoid = [{ l: 0, t: 0, r: l, b: bar }];
    return [{ l, t: 0, r: W, b: bar, bar }];
  }
  const whole = { l: 0, t: 0, r: W, b: H, bar };
  trim(0, whole);
  if (!out.length) out.push(whole);
  if (!immersive()) return out;
  return [whole]; // the clock, the caption and the way out float over the map: Follow frames the whole window under them (ADR-0033)
}
// A panel that changes size moves the clear rect and the chapter title; a caption strip that changes width re-pages.
let capWidth = 0;
const panelSizes = new ResizeObserver(es => {
  rects = null;
  for (const e of es) if (e.target === ui.caption && e.contentRect.width !== capWidth) { capWidth = e.contentRect.width; capWeights = null; }
  if (B) placeTitle();
});
for (const el of document.querySelectorAll('[data-clear]')) panelSizes.observe(el);
document.fonts.addEventListener('loadingdone', () => { rects = null; capWeights = null; }); // a face that arrives late rewraps the story

function boundedZoom(requested) {
  const s = safeRect();
  if (skin.zoom) return skin.zoom(B, s, requested);
  const whole = Math.min(s.r - s.l, s.b - s.t) / B.extent;
  return Math.min(12, Math.max(whole, requested));
}

// The map edge may come in as far as the clear rect's edge, so anything under a panel can be dragged out from under it.
// Zoomed out past that, the map sits centred in the clear rect.
function clampCam(c = cam) {
  c.zoom = boundedZoom(c.zoom);
  const h = B.extent / 2, z = c.zoom, s = safeRect();
  const fit = (v, lo, hi) => (lo > hi ? (lo + hi) / 2 : Math.max(lo, Math.min(hi, v)));
  c.x = fit(c.x, -h + (W / 2 - s.l) / z, h - (s.r - W / 2) / z);
  c.y = fit(c.y, -h + (s.b - H / 2) / z, h - (H / 2 - s.t) / z);
  return c;
}
function zoomAt(sx, sy, f) {
  const nz = boundedZoom(cam.zoom * f);
  const wx = cam.x + (sx - W / 2) / cam.zoom, wy = cam.y - (sy - H / 2) / cam.zoom;
  cam.zoom = nz; cam.x = wx - (sx - W / 2) / nz; cam.y = wy + (sy - H / 2) / nz;
  clampCam();
}
function userMoved() { ui.follow.checked = false; }

// The sheet holds the chapter steady, easing between chapters during play.
// A seek or a return from manual framing goes straight to the chosen passage.
function updateCamera(dt) {
  if (!ui.follow.checked) { framing = {}; return; } // Follow frames afresh when it comes back on
  if (skin.plot) {
    const ev = story(), jump = !framing.ev || still();
    if (framing.ev !== ev) {
      framing.ev = ev;
      framing.box = chapterBox(B, ev);
    }
    const aim = clampCam(skin.fit(B, safeRect(), W, H, framing.box));
    if (jump) {
      cam = aim;
      framing.v = null;
    } else {
      easeCam(framing, cam, aim, dt, 4);
      clampCam();
    }
    return;
  }
  const bx = followBox(framing, B, t, lookAhead(B, t, speed, ui.lapse.checked), dt);
  if (!bx) return;
  const fitZ = r => Math.min((r.r - r.l) / (bx.x1 - bx.x0), (r.b - r.t) / (bx.y1 - bx.y0));
  safeRect();
  const best = rects.reduce((a, r) => (fitZ(r) > fitZ(a) ? r : a));
  if (fitZ(best) > 1.1 * fitZ(clear)) clear = best;
  easeCam(framing, cam, followAim(B, bx, clear, W, H, framing.core), dt);
  clampCam();
}

// The unit whose drawn body is under a screen point, within a few pixels; the smallest wins where bodies overlap.
// In the tilted view the bodies are tried at the ground under the pointer, the names where they stand on the screen.
function pick(px, py) {
  const [mx, my] = flat(px, py);
  let best = null, bd = 8, ba = Infinity;
  for (const u of B.units) {
    const s = u.screen;
    if (!u.pose || !s) continue;
    const X = mx - s.x, Y = my - s.y, c = Math.cos(s.a), n = Math.sin(s.a);
    const lx = X * c + Y * n, ly = -X * n + Y * c; // into the body's frame: front edge at y = -2, ranks behind it
    const d = Math.hypot(Math.max(0, Math.abs(lx) - s.w / 2), Math.max(0, -2 - ly, ly - s.h - 1)), area = s.w * s.h;
    if (d < bd || (d === bd && area < ba)) { best = u; bd = d; ba = area; }
  }
  return best ?? B.units.find(u => u.pose && u.tag && px >= u.tag[0] && px <= u.tag[2] && py >= u.tag[1] && py <= u.tag[3]) ?? null; // or its name
}

// A press that moves less than 6 px is a click on a unit, not a drag, so it neither pans nor turns Follow off.
const ptrs = new Map();
let pinch = 0;
canvas.addEventListener('pointerdown', e => {
  for (const q of ptrs.values()) q.drag = true;
  ptrs.set(e.pointerId, { x: e.clientX, y: e.clientY, x0: e.clientX, y0: e.clientY, drag: ptrs.size > 0 });
  canvas.setPointerCapture(e.pointerId);
});
canvas.addEventListener('pointermove', e => {
  mouse = [e.clientX, e.clientY];
  const q = ptrs.get(e.pointerId);
  if (!q || (!q.drag && Math.hypot(e.clientX - q.x0, e.clientY - q.y0) < 6)) return;
  const px = q.x, py = q.y;
  Object.assign(q, { x: e.clientX, y: e.clientY, drag: true });
  if (ptrs.size === 1) {
    asSeen();
    cam.x -= (e.clientX - px) / cam.zoom; cam.y += (e.clientY - py) / cam.zoom;
    clampCam(); userMoved();
  } else if (ptrs.size === 2) {
    const [a, b] = [...ptrs.values()], d = Math.hypot(a.x - b.x, a.y - b.y);
    if (pinch) { asSeen(); zoomAt((a.x + b.x) / 2, (a.y + b.y) / 2, d / pinch); }
    pinch = d; userMoved();
  }
});
const up = e => {
  const q = ptrs.get(e.pointerId);
  ptrs.delete(e.pointerId); pinch = 0;
  if (e.type === 'pointerup' && q && !q.drag) select(pick(e.clientX, e.clientY)); // a unit takes the card; the bare map closes it (ADR-0041)
};
canvas.addEventListener('pointerup', up);
canvas.addEventListener('pointercancel', up);
canvas.addEventListener('pointerleave', () => { mouse = null; });
canvas.addEventListener('wheel', e => {
  e.preventDefault();
  asSeen();
  const delta = skin.plot ? Math.max(-250, Math.min(250, e.deltaY)) : e.deltaY;
  zoomAt(...flat(e.clientX, e.clientY), Math.exp(-delta * 0.0012));
  userMoved();
}, { passive: false });

// ---------- drawing ----------

function enterChapter(ev) {
  curEvent = ev;
  if (linked) select(null);
  if (skin.plot || ui.follow.checked) {
    speed = story()?.speed ?? defaultSpeed(B);
    ui.speed.value = speed;
  }
}
function finished() {
  return t >= B.endT && !voice.pending && (!voice.ev || voice.audio.ended) && (!timing || timing.elapsed >= timing.duration);
}

// Advance the clock, camera, unit poses and smoke by dt real seconds. Drawing reads the results.
function step(dt) {
  if (opening) return stepOpening(dt);
  if (playing) {
    const ev = story(), next = B.events[B.events.indexOf(ev) + 1];
    const guided = skin.plot || ui.follow.checked;
    const readingHere = voice.ev === ev && !voice.audio.ended;
    // A scrub, a failed audio request or a missing recording leaves a silent stretch.
    // Keep it moving under the same limits until the next line.
    if (!timing && skin.plot && ev && !voice.off && t < B.endT) {
      timing = { ev, elapsed: 0, silent: true, ...chapterClock(B, B.events.indexOf(ev), 0, t) };
    }
    if (timing && timing.ev === ev && guided && ui.lapse.checked && speed === (ev.speed ?? defaultSpeed(B))) {
      // The recording is the clock, even when a frame is late or the audio is buffering.
      // Count wall time only in the gap, or when playing the sheet with narration muted.
      if (readingHere) timing.elapsed = Math.min(voice.audio.currentTime, ev.line.seconds);
      else {
        if (voice.ev === ev && voice.audio.ended) timing.elapsed = Math.max(timing.elapsed, ev.line.seconds);
        timing.elapsed += dt;
      }
      const [at, rate] = timing.at(timing.elapsed);
      // The manifest rounds to hundredths. Wait for the media element to finish even
      // if its last sample falls just beyond a joined chapter's scheduled boundary.
      if (!readingHere || at < (next?.t ?? B.endT)) t = at;
      pace = rate;
      lapsing = false;
    } else {
      timing = null;
      const [at, lapse] = advance(B, t, dt, speed, ui.lapse.checked);
      const boundary = next?.t ?? B.endT;
      const hold = guided && reading() && at >= boundary && !next?.joined;
      if (!hold) t = Math.min(at, boundary);
      lapsing = lapse && !hold;
      pace = hold ? 0 : lapse ? B.lapse : speed;
    }
    let w = 0; // flashes age in real time; spent ones swap to the back of the pool
    for (let i = 0; i < popN; i++) { const q = pops[i]; q.age += dt; if (q.age < q.life) { pops[i] = pops[w]; pops[w++] = q; } }
    popN = w;
  }
  const ev = eventAt(B, t);
  if (ev !== curEvent) {
    const previous = story();
    enterChapter(ev);
    if (playing && ev !== previous) speak(ev);
  }
  // A battle can have a final chapter at endT. Start it before deciding play is over.
  if (playing && finished()) setPlaying(false);
  updateCamera(dt);
  for (const u of B.units) {
    const p = (u.pose = unitAt(u, t));
    if (!skin.plot && playing && p && p.fire > 0 && p.state !== 'surrender') emit(u, p, shape(u, p, B.menPerDot), dt);
  }
  if (skin.plot) return; // The plot shows recorded states directly, with no particle effects.
  if (playing) airClock += dt;
  if (playing) for (const f of B.features ?? []) if ((f.type === 'airstrike' || f.type === 'gunfire') && t >= f.from && t < f.until) (f.type === 'gunfire' ? salvos : bombs)(f, dt);
  if (playing) for (const f of B.features ?? []) if (f.type === 'cave' && caveAt(f, t) === 'firing') caveFire(f, dt);
  if (playing) for (const f of B.features ?? []) { // burning town or ship: a standing pall of smoke while the feature is active
    if (f.type !== 'smoke' || (f.from != null && t < f.from) || (f.until != null && t >= f.until)) continue;
    const wind = B.wind ?? { x: 0.8, y: 0.3 }, sp = f.spread ?? 60;
    let n = Math.floor(f.rate * dt + Math.random());
    while (n-- > 0 && smoke.length < 2500) smoke.push({ x: f.at[0] + (Math.random() - 0.5) * sp, y: f.at[1] + (Math.random() - 0.5) * sp,
      vx: wind.x * 2 + Math.random() - 0.5, vy: wind.y * 2 + Math.random() - 0.5, age: 0, life: 8 + Math.random() * 4, r0: 8, r1: 50, k: Math.random() });
  }
  if (!playing) return;
  let w = 0;
  for (const s of smoke) {
    s.age += dt;
    if (s.age >= s.life) continue;
    s.x += s.vx * dt; s.y += s.vy * dt;
    smoke[w++] = s;
  }
  smoke.length = w;
}

// ---------- the opening shot ----------

// The whole field, the battle's name over its date, then the camera closing in on the first chapter's frame; the clock
// waits until it lands (docs/adr/0009-opening-shot.md). Beats in real seconds: the title fades in at `titleIn` and out at
// `titleOut`, the camera eases from `ease` for `easeFor`, the panels fade back from `pageIn` and the clock starts at `end`.
// Under reduced motion the title holds still and the camera cuts.
const BEATS = {
  sheet: { titleIn: 0, titleInFor: 1, titleOut: 2.5, titleOutFor: 0.8, drift: 0, ease: 3.3, easeFor: 0, pageIn: 3.3, end: 3.8 },
  motion: { titleIn: 1, titleInFor: 1.2, titleOut: 4.2, titleOutFor: 1, drift: 0.03, ease: 5.2, easeFor: 4, pageIn: 8, end: 9.2 },
  still: { titleIn: 1, titleInFor: 0.4, titleOut: 3.6, titleOutFor: 0.4, drift: 0, ease: 4, easeFor: 0, pageIn: 4, end: 4 },
};
const ramp = x => Math.min(1, Math.max(0, x)), smooth = x => { const u = ramp(x); return u * u * (3 - 2 * u); };
const easeAt = ({ e, beats: b }) => (b.easeFor ? smooth((e - b.ease) / b.easeFor) : +(e >= b.ease));

// The target is where Follow settles for the first chapter, worked out now against the panels play will show.
// A bare link opens on the cover: the opening held at its title over the whole field, still and silent, with "Click to
// begin", since browsers allow sound only after a click or a key. That input runs the opening on from its title.
function startOpening(cover = false) {
  const from = opening?.e ?? 0; opening = null; // from the cover, on from where it holds
  setDrawer(false); // first, so the landing is worked out against the closed drawer and the strip as play shows it
  step(0); updateHud(0);
  for (let i = 0; i < (skin.plot ? 1 : 400); i++) updateCamera(0.1);
  const beats = BEATS[matchMedia('(prefers-reduced-motion: reduce)').matches ? 'still' : skin.plot ? 'sheet' : 'motion'];
  opening = { e: from, wide: skin.plot ? skin.fit(B, safeRect(), W, H) : { x: 0, y: 0, zoom: Math.min(W, H) / B.extent }, target: { ...cam }, beats, cover };
  ui.opName.textContent = B.name; ui.opDate.textContent = B.dateText ?? B.date;
  ui.opening.hidden = false; document.body.classList.add('opening'); document.body.classList.toggle('cover', cover); showTitle(null);
  if (cover) opening.e = opening.hold = beats.titleIn + beats.titleInFor;
  else { snd?.start(); setPlaying(true); }
  stepOpening(0);
}
function stepOpening(dt) {
  const o = opening, b = o.beats;
  o.e = Math.min(o.hold ?? Infinity, o.e + dt);
  if (o.e >= b.end) return endOpening();
  const u = easeAt(o), mix = (p, q) => p + (q - p) * u;
  cam = { x: mix(o.wide.x, o.target.x), y: mix(o.wide.y, o.target.y), zoom: Math.exp(mix(Math.log(o.wide.zoom), Math.log(o.target.zoom))) };
  const a = Math.min(ramp((o.e - b.titleIn) / b.titleInFor), 1 - ramp((o.e - b.titleOut) / b.titleOutFor));
  ui.opening.style.opacity = a.toFixed(3);
  ui.opening.style.transform = `translate(-50%, -50%) scale(${(1 + b.drift * (1 - ramp((o.e - b.titleIn) / (b.titleOut + b.titleOutFor - b.titleIn)))).toFixed(4)})`;
  document.body.classList.toggle('opening', o.e < b.pageIn);
}
// Any input ends it at once: the camera cuts to its target, the page comes back, and the input then does what it does.
function endOpening() {
  cam = { ...opening.target }; framing.v = null; opening = null;
  ui.opening.hidden = true; document.body.classList.remove('opening');
  showTitle(story());
  if (playing) speak(story());
}

// ---------- narration ----------

// One recording per chapter. A faster manual speed in the animated view can still
// enter a joined chapter early. Its words wait in the queue until the previous line ends.
const voice = { audio: new Audio(), ev: null, queue: [], pending: false, off: false }; // ev: the chapter being read; queue: joined chapters waiting for it; off: ,warp screenshots
const level = () => +ui.narrationVol.value / 100;
const speaking = () => !!voice.ev && !voice.audio.paused && !voice.audio.ended && level() > 0;
const reading = () => speaking() || (voice.queue.length > 0 && level() > 0);
function stopVoice() { voice.audio.pause(); voice.ev = null; voice.queue = []; voice.pending = false; timing = null; }
function readLine(ev) {
  voice.ev = ev;
  voice.audio.src = `battles/${B.id}/audio/${ev.line.file}`;
  voice.audio.volume = level();
  voice.audio.play().catch(() => { if (voice.ev === ev) stopVoice(); }); // blocked or missing: play on without it, and without the lines waiting for it
}
function speak(ev) {
  if (voice.queue.includes(ev)) return;
  if (ev?.joined && ev.line && voice.ev && !voice.audio.ended) return void voice.queue.push(ev);
  stopVoice();
  if (!ev?.line || voice.off || opening) return;
  if (skin.plot || (level() && ui.follow.checked && ui.lapse.checked)) {
    timing = { ev, elapsed: 0, ...chapterClock(B, B.events.indexOf(ev), ev.line, t) };
  }
  if (level()) readLine(ev);
}
voice.audio.addEventListener('ended', () => { const next = voice.queue.shift(); if (next && level()) readLine(next); });
// The scripted sounds (ADR-0038). A cue with a take sounds as its words are spoken. When no line is read (the Narration
// slider at zero, or a chapter with no file) a cue that has a time sounds as the clock passes it instead, so the battle
// keeps its base layer of sound. `heard` holds the cues sounded since the clock last jumped (seek): none sounds twice. A cue is heard from its unit, or from the middle of the view.
const heard = new Set();
function soundCue(c) {
  const u = c.unit && B.units.find(x => x.id === c.unit), p = u?.pose;
  snd?.script(c, p ? { x: p.x, y: p.y } : null, { sx: w2sx, sy: w2sy, W, H });
}
function hearCues(prev) {
  const ev = voice.ev, a = voice.audio;
  if (ev && !a.paused && level() > 0) ev.cues?.forEach((c, k) => {
    const said = ev.line?.cues?.[k]?.at === c.at ? ev.line.cues[k].s : null, s = said == null ? null : Math.max(0, said + (c.shift ?? 0)); // the take sounds `shift` seconds from its words (ADR-0039)
    if (c.take && s != null && !heard.has(c) && a.currentTime >= s && a.currentTime - s < 1) { heard.add(c); soundCue(c); } // within a second of its words, or not at all
  });
  if (prev == null || !(t > prev)) return; // the clock did not run on: a jump or a pause
  for (const e of B.events) for (const c of e.cues ?? []) {
    if (c.take && c.t != null && c.t > prev && c.t <= t && !heard.has(c) && !(speaking() && voice.ev === e)) { heard.add(c); soundCue(c); }
  }
}
ui.narrationVol.addEventListener('input', () => { voice.audio.volume = level(); });
// While a line is read, the battle sound ducks under it (sound.js duck), and comes back when the line ends or stops.
for (const ev of ['playing', 'pause', 'ended', 'emptied']) voice.audio.addEventListener(ev, () => snd?.duck(!voice.audio.paused && !voice.audio.ended));
// The caption page the voice has reached: the last page whose start (capTimes, from the line's sentence marks) the line
// has passed. The clock holds for the voice, so paging by battle time would show the last page while the first is read.
function voicePage() {
  const elapsed = voice.ev ? voice.audio.currentTime : timing.elapsed;
  let i = 0;
  while (i + 1 < capTimes.length && capTimes[i + 1] <= elapsed) i++;
  return i;
}
for (const type of ['pointerdown', 'keydown', 'wheel']) addEventListener(type, e => {
  if (e.target.closest?.('#updates') || (e.key === 'Escape' && !$('#updates').hidden)) return;
  if (!opening?.cover) { if (opening) endOpening(); return; }
  e.stopPropagation(); // the cover takes the input whole, so it opens nothing and pauses nothing
  if (type !== 'wheel' && e.key !== 'Escape') startOpening(); // a scroll or Esc does not let a page start sound
}, { capture: true });

// The frame, back to front: the layer and what lies beyond it, the skin's underlay, the features that come and go, the
// fallen, the units and the ring round the one on the card, smoke, names, the skin's furniture, night and weather, then
// muzzle flashes, which glow through it all.
const V = { B: null, sheet: null, t: 0, W: 0, H: 0, z: 1, sx: w2sx, sy: w2sy, safe: null, avoid: [], dark: 0 };
// `part` is for the 3D view, which wants the frame on four canvases: 1 the ground, with the shadows of what flies and
// what has come down from it, 2 the units, 3 what floats over them, 4 what flies (ADR-0031).
let unitLabels = [];
const flying = []; // the air strikes and drops under way this frame, each followed by its drop's frame (null for a strike)
function flights() {
  flying.length = 0;
  for (const f of B.features ?? []) if (skin.air && f.air && t >= f.air[0] && t < f.air[1]) flying.push(f, f.type === 'drop' ? dropAt(f, t, airClock, pace) : null);
}
function drawAir(layer = 0) { for (let i = 0; i < flying.length; i += 2) skin.air(ctx, V, flying[i], airClock, flying[i + 1], layer); } // the skin's layers: themes.js
function draw(part = 0) {
  ctx.setTransform(DPR, 0, 0, DPR, 0, 0);
  if (part) ctx.clearRect(0, 0, W, H);
  const half = B.extent / 2, r = { l: w2sx(-half), t: w2sy(half), r: w2sx(half), b: w2sy(-half) };
  Object.assign(V, { B, sheet, t, W, H, z: cam.zoom, safe: safeRect() });
  if (skin.plot) return skin.plot(ctx, V, r, selected, voice.ev, voice.audio.currentTime);
  if (part < 2) drawGround(r);
  if (part === 1) { drawRing(); drawAir(1); }
  if (part === 0 || part === 2) unitLabels = drawUnits();
  if (!part) drawRing();
  if (part === 1 || part === 2) return;
  if (part === 4) return drawAir(2);
  drawSmoke();
  if (!part) { // the 3D view stands the names up itself, and the skin's furniture belongs to the screen, not the ground
    drawLabels(unitLabels);
    flights(); drawAir();
    skin.over?.(ctx, V);
  }
  drawPops();
}
function drawGround(r) {
  ctx.imageSmoothingEnabled = true;
  ctx.drawImage(sheet.layer, r.l, r.t, r.r - r.l, r.b - r.t);
  skin.surround(ctx, r, V);
  skin.under?.(ctx, V);
  drawFeatures(); drawFallen();
  drawNight(); // the ground darkens; the regiments stay readable above it
  for (const f of B.features ?? []) if (skin.cave && f.type === 'cave') { const s = caveAt(f, t); if (s) skin.cave(ctx, V, f, s); } // under a garrison coming out
  for (const f of B.features ?? []) if (skin.landing && f.sea && t >= f.sea[0] && t < f.sea[1]) skin.landing(ctx, V, f, landingAt(f, t)); // under the units and their labels
}

// Immersive mode in 3D (docs/adr/0028-immersive-mode-in-3d.md, view3d.js): the frame goes onto the view's canvases,
// drawn with the camera it hands back, and the view drapes them over the ground and stands the units up. What flies
// goes onto a canvas of its own, which the view holds level above the highest ground it crosses. The names are
// then drawn upright on the map's own canvas, which lies over the view and is otherwise clear. Returns false while the
// view is overhead and off, and the frame is drawn flat as ever.
const TALL = 3, TILT = 50, FLOOR = 30; // how many times the heights are exaggerated; degrees off overhead, and the least near the map's edge (ADR-0036)
let v3 = null, ground = null, tilt3 = 0; // the view (false: no WebGL, or it is still loading), the battle's terrain.json, and 0 overhead to 1 fully tilted
const peaks = new WeakMap(); // an air feature => the highest ground it flies over, as the view's mesh has it
async function build3d() {
  v3 = false;
  // A battle with a band of real ground round its map (index.json `band`, ADR-0037) loads it now: only the tilted view
  // shows it. One that fails to load leaves the view as it is without one.
  const band = list.find(e => e.id === B.id)?.band ? fetch(`battles/${B.id}/band.json`).then(r => r.json()).catch(() => null) : null;
  try { v3 = (await import('./view3d.js')).make(ui.map3d, B, ground, sheet, skin, { ex: TALL, tilt: TILT, floor: FLOOR, band: await band }); }
  catch { ui.threeD.checked = false; ui.threeD.disabled = true; } // no WebGL here: immersive mode stays overhead
}
function draw3d(dt) {
  const want = !skin.plot && immersive() && ui.threeD.checked ? 1 : 0;
  if (want && v3 === null) build3d();
  if (!v3) return false;
  tilt3 = matchMedia('(prefers-reduced-motion: reduce)').matches ? want : Math.max(0, Math.min(1, tilt3 + (want ? dt : -dt) / 1.6));
  ui.map3d.classList.toggle('on', tilt3 > 0);
  if (!tilt3) { v3.rest(); return false; }
  safeRect(); // measured against the real window, before the sizes below stand in for it
  flights();
  let sky = null;
  for (let i = 0; i < flying.length; i += 2) {
    const f = flying[i];
    if (!peaks.has(f)) peaks.set(f, v3.peak(airGround(f)));
    sky = Math.max(sky ?? -Infinity, peaks.get(f));
  }
  v3.fly(sky);
  const keep = [ctx, W, H, DPR, cam], tc = v3.aim(cam, W, H, smooth(tilt3), dt), size = v3.size;
  cam = tc; W = H = size; DPR = 1;
  for (const part of sky == null ? [1, 2, 3] : [1, 2, 3, 4]) { ctx = v3.ctx[part - 1]; draw(part); }
  [ctx, W, H, DPR, cam] = keep;
  v3.render();
  // Back in the window's own terms: each body where the flat map has it, for the card and for pointing (see `flat`),
  // and each name at the spot above its unit as the tilted view shows it.
  const k = cam.zoom / tc.zoom;
  for (const u of B.units) if (u.pose && u.screen) Object.assign(u.screen, { x: w2sx(u.pose.x), y: w2sy(u.pose.y), w: u.screen.w * k, h: u.screen.h * k });
  ctx.setTransform(DPR, 0, 0, DPR, 0, 0); ctx.clearRect(0, 0, W, H);
  placed.length = 0;
  drawLabels(unitLabels.filter(l => {
    const at = v3.project(tc.x + (l.x - size / 2) / tc.zoom, tc.y - (l.y - size / 2) / tc.zoom);
    if (at) { l.x = at[0]; l.y = at[1] - 6; l.size = Math.min(17, 12 + v3.cam.zoom * 3); }
    return at;
  }));
  return true;
}
// A point of the window as the flat map would have it: in the tilted view, the ground under the pointer.
const flat = (mx, my) => { if (!v3 || !tilt3) return [mx, my]; const [x, y] = v3.ground(mx, my); return [w2sx(x), w2sy(y)]; };
// The tilted view keeps to the map (ADR-0030), so it may show a closer camera than `cam`. A drag or a zoom starts from
// the camera the viewer sees, or the first of it would be lost between the two.
function asSeen() { if (v3 && tilt3) cam = v3.fit(cam); }

// Features that come and go (siegeworks dug, ships burnt) and every place name; the rest are baked into the layer.
function drawFeatures() {
  const k = Math.max(0.7, (cam.zoom * B.extent) / sheet.layer.width);
  placed.length = 0;
  for (const f of B.features ?? []) {
    if ((f.from != null && t < f.from) || (f.until != null && t >= f.until)) continue;
    const pts = f.pts ?? f.poly;
    if (pts && !isStatic(f)) skin.feature(ctx, f.type, pts.map(([x, y]) => [w2sx(x), w2sy(y)]), k, !!f.poly);
    if (f.name && f.at && !f.air && f.type !== 'gunfire') {
      const x = w2sx(f.at[0]), y = w2sy(f.at[1]);
      if (x < -300 || x > W + 300 || y < -60 || y > H + 60) continue;
      const w = skin.placeName(ctx, f, x, y) + 6;
      if (!f.rot) placed.push([x - w / 2, y - 9, x + w / 2, y + 9]);
    }
  }
}

function drawFallen() {
  const d = Math.max(2.5, Math.min(6, 1.6 * cam.zoom)), { color, mark } = skin.fallen;
  ctx.lineWidth = 1; ctx.globalAlpha = 0.65;
  for (const [side, s] of Object.entries(B.sides)) {
    ctx.beginPath();
    for (const f of B.fallen) {
      if (f.t > t) break;
      if (f.side === side) mark(ctx, w2sx(f.x), w2sy(f.y), d);
    }
    ctx.strokeStyle = color(s); ctx.stroke();
  }
  ctx.globalAlpha = 1;
}

// Each unit as the skin draws it, from the geometry worked out here: U is the body on screen, front edge at y = -2 in its
// own frame and ranks running back to y = h + 1. Returns the labels each unit offers, for drawLabels to thin.
const dotBuf = [];
function drawUnits() {
  const z = cam.zoom, mpd = B.menPerDot, labels = [];
  for (const u of B.units) {
    const p = u.pose;
    u.tag = null;
    if (!p) continue;
    const sh = shape(u, p, mpd), { ranks, F, rankD } = sh, ext = Math.max(F, ranks * rankD) * z + 40;
    const { x: sx, y: sy, w: wPx, h: hPx } = (u.screen = body(p, sh)); // the body as drawn, for pointing and the card
    if (sx < -ext || sy < -ext || sx > W + ext || sy > H + ext) continue;
    dotBuf.length = 0;
    if (F * z >= 24) { const pts = dots(u, p, mpd, dotBuf); for (let i = 0; i < pts.length; i += 2) { pts[i] = w2sx(pts[i]); pts[i + 1] = w2sy(pts[i + 1]); } }
    const U = { u, p, side: B.sides[u.side], x: sx, y: sy, a: u.screen.a, w: wPx, h: hPx, z, dots: dotBuf.length ? dotBuf : null,
      type: u.type, gone: p.state === 'surrender', rout: p.state === 'rout', go: p.moving || p.state === 'column', mil: u.type === 'militia' || u.type === 'riflemen',
      cav: u.type === 'cavalry', art: u.type === 'artillery', guns: u.guns ?? 1 };
    drawer(u.type)(ctx, U);
    // Every unit offers a label just above its topmost corner (a marching column is narrow but long); a skin may move it.
    const s = Math.sin(U.a), c = Math.cos(U.a), top = -Math.abs((wPx / 2) * s) + Math.min(-2 * c, (hPx + 1) * c);
    const l = { u, U, text: u.short ?? u.name, x: sx, y: sy + top - 11, size: Math.min(17, 12 + z * 3), men: p.strength };
    skin.label.place?.(l);
    labels.push(l);
  }
  return labels;
}

// The skin's hook for a unit of this type: its ship hook for ships, where it has one (a ?theme= preview may not).
const drawer = type => (type === 'ship' ? skin.ship ?? skin.unit : skin.unit);

// A unit's body on screen: the middle of its front edge, its width and depth, never below a few pixels, and its heading.
const body = (p, { F, ranks, rankD }) => ({ x: w2sx(p.x), y: w2sy(p.y), w: Math.max(16, F * cam.zoom), h: Math.max(7, ranks * rankD * cam.zoom), a: (p.h * Math.PI) / 180 });

// The ring round the unit on the card, so it is easy to find, like the marker under the player a sports game hands
// you: a circle round the whole body in the skin's halo and line, a soft glow inside it, and three arcs just outside
// that turn slowly, once in 8 s, while the whole ring breathes once in 3 s. Under reduced motion it holds still at the
// top of the breath (ADR-0041). The flat map draws it over the units, so a crowd does not hide it; the tilted view
// draws it on the ground, under the unit, where it lies flat like a marker on the pitch.
const PULSE = 3000, TURN = 8000; // ms
const still = () => matchMedia('(prefers-reduced-motion: reduce)').matches;
const ringPulse = () => (still() ? 1 : 0.5 + 0.5 * Math.cos((2 * Math.PI * performance.now()) / PULSE));
function drawRing() {
  const u = selected, p = u?.pose;
  if (!p) return;
  const { x, y, r } = ringOf(body(p, shape(u, p, B.menPerDot))), [halo, line, glow] = skin.ring, k = ringPulse();
  const R = r * (still() ? 1.04 : 1 + 0.04 * k), spin = still() ? 0 : (2 * Math.PI * performance.now()) / TURN, TAU = 2 * Math.PI;
  ctx.save(); ctx.translate(x, y);
  const fill = ctx.createRadialGradient(0, 0, R * 0.55, 0, 0, R); // a soft glow inside the ring, clear over the unit's middle
  fill.addColorStop(0, 'rgba(0,0,0,0)'); fill.addColorStop(1, line);
  ctx.globalAlpha = 0.12 + 0.14 * k; ctx.fillStyle = fill; ctx.beginPath(); ctx.arc(0, 0, R, 0, TAU); ctx.fill();
  const circle = (rad, a0 = 0, a1 = TAU) => { ctx.beginPath(); ctx.arc(0, 0, rad, a0, a1); ctx.stroke(); };
  ctx.globalAlpha = 1; ctx.lineCap = 'round';
  ctx.shadowColor = line; ctx.shadowBlur = glow * (0.5 + 0.5 * k); // the glow, breathing
  ctx.lineWidth = 6; ctx.strokeStyle = halo; circle(R);
  ctx.lineWidth = 2.5; ctx.strokeStyle = line; circle(R);
  ctx.shadowBlur = 0;
  for (let i = 0; i < 3; i++) { // the three turning arcs, a little outside the ring
    const a0 = spin + (i * TAU) / 3, a1 = a0 + TAU / 5;
    ctx.lineWidth = 7; ctx.strokeStyle = halo; circle(R + 6, a0, a1);
    ctx.lineWidth = 3.5; ctx.strokeStyle = line; circle(R + 6, a0, a1);
  }
  ctx.restore();
}
// The leader from the ring to the card, while both show: a line in the ring's halo and colour from the ring's edge to
// the card's nearest point, with a dot where it leaves the ring. It is a mark on the window, drawn on the map's own
// canvas, from where the ring stands on the window (the tilted view's place for it there).
function drawLeader() {
  const c = cardRing && !arrowAt && ui.card.classList.contains('show') && ui.card.checkVisibility({ visibilityProperty: true }) && ui.card.getBoundingClientRect();
  if (!c) return;
  const ring = { ...cardRing, r: cardRing.r * 1.04 + (v3 && tilt3 ? 0 : 2) }, { from, to, len } = leader(ring, c.left, c.top, c.width, c.height);
  if (len < 6) return;
  const [halo, line] = skin.ring;
  ctx.save(); ctx.setTransform(DPR, 0, 0, DPR, 0, 0); ctx.globalAlpha = parseFloat(getComputedStyle(ui.card).opacity) || 0; ctx.lineCap = 'round';
  const path = () => { ctx.beginPath(); ctx.moveTo(...from); ctx.lineTo(...to); ctx.stroke(); };
  ctx.lineWidth = 5; ctx.strokeStyle = halo; path();
  ctx.lineWidth = 2; ctx.strokeStyle = line; path();
  ctx.beginPath(); ctx.arc(...from, 4.5, 0, 2 * Math.PI); ctx.fillStyle = halo; ctx.fill();
  ctx.beginPath(); ctx.arc(...from, 3, 0, 2 * Math.PI); ctx.fillStyle = line; ctx.fill();
  ctx.restore();
}
// While the unit on the card is off the window or under a panel, a small arrow points to it, in the ring's colours. It
// sits M px inside the window's edge, on the line from the clear rect's centre to the unit, or at the clear rect's edge
// when that spot is under a panel. `at` is where the unit stands in the window, or null when the tilted view cannot
// place it; `from` is then where the flat map would have it, which gives the way to point. The card waits at the clear
// rect's edge, so an arrow that would fall under it slides along its edge to just past it. Returns where the arrow is,
// or null for none.
function drawArrow(at, from) {
  const S = safeRect(), [x, y] = at ?? from, M = 26, [halo, line, glow] = skin.ring; // safeRect first: it measures V.avoid, the panels that show
  const under = (px, py, m = 0) => V.avoid.some(r => px >= r.l - m && px <= r.r + m && py >= r.t - m && py <= r.b + m);
  if (at && x >= 0 && x <= W && y >= 0 && y <= H && !under(x, y)) return null; // in sight
  const cx = (S.l + S.r) / 2, cy = (S.t + S.b) / 2, dx = x - cx, dy = y - cy;
  const meet = E => { // where the line meets E's edge, M px in, and whether that edge is a side
    const kx = Math.max(0, dx > 0 ? E.r - M - cx : cx - E.l - M) / Math.abs(dx || 1e-9), ky = Math.max(0, dy > 0 ? E.b - M - cy : cy - E.t - M) / Math.abs(dy || 1e-9), k = Math.min(kx, ky);
    return [cx + dx * k, cy + dy * k, kx < ky];
  };
  let E = { l: 0, t: 0, r: W, b: H }, [ax, ay, side] = meet(E);
  if (under(ax, ay, M)) [ax, ay, side] = meet(E = S);
  const c = ui.card.classList.contains('show') && ui.card.checkVisibility({ visibilityProperty: true }) && ui.card.getBoundingClientRect();
  if (c && ax > c.left - M && ax < c.right + M && ay > c.top - M && ay < c.bottom + M) {
    const [v, lo, hi, a, b] = side ? [ay, E.t, E.b, c.top - M, c.bottom + M] : [ax, E.l, E.r, c.left - M, c.right + M]; // along a side edge, or the top or bottom
    const to = [a, b].filter(w => w >= lo + M && w <= hi - M).sort((p, q) => Math.abs(p - v) - Math.abs(q - v))[0];
    if (to != null) { if (side) ay = to; else ax = to; }
  }
  ctx.save(); ctx.translate(ax, ay); ctx.rotate(Math.atan2(y - ay, x - ax));
  ctx.beginPath(); ctx.moveTo(13, 0); ctx.lineTo(-8, -10); ctx.lineTo(-3, 0); ctx.lineTo(-8, 10); ctx.closePath();
  ctx.shadowColor = line; ctx.shadowBlur = glow * (0.4 + 0.6 * ringPulse()); ctx.lineJoin = 'round';
  ctx.lineWidth = 5; ctx.strokeStyle = halo; ctx.stroke();
  ctx.fillStyle = line; ctx.fill();
  ctx.restore();
  return [ax, ay];
}
let arrowAt = null; // where the arrow is, for journeys
function pointOut() {
  const p = selected?.pose, flatAt = p && [w2sx(p.x), w2sy(p.y)];
  arrowAt = p ? drawArrow(v3 && tilt3 ? v3.project(p.x, p.y) : flatAt, flatAt) : null;
  drawLeader();
}

// Bigger units get their label first; a label that would overlap one already placed is dropped this frame.
function drawLabels(labels) {
  for (const l of labels.sort((a, b) => b.men - a.men)) {
    const [w, h] = skin.label.measure(ctx, l), r = [l.x - w / 2, l.y - h / 2, l.x + w / 2, l.y + h / 2];
    if (placed.some(q => r[0] < q[2] && r[2] > q[0] && r[1] < q[3] && r[3] > q[1])) continue;
    placed.push(r); l.u.tag = r;
    skin.label.draw(ctx, l);
  }
}

// A firing unit's flashes and smoke. A tank fires its gun now and then, flashing like a field piece; the skin's smoke
// `rate` and the battle's `smoke` thin the smoke (smokeless powder) but never the flashes. A ship fires as a battery from
// anywhere along its hulls, and as the data does not say which side its broadside bears, its smoke drifts on the wind alone.
function emit(u, p, { F, nd, ranks, rankD }, dt) {
  const ship = u.type === 'ship', guns = ship || u.type === 'artillery', art = guns || u.type === 'armor', wind = B.wind ?? { x: 0.8, y: 0.3 }, life = sheet.smoke.life;
  const rate = p.fire * (guns ? (u.guns ?? 1) * 0.5 : nd * (art ? 0.12 : 0.35)), thin = (sheet.smoke.rate ?? 1) * (B.smoke ?? 1), push = ship ? 0 : 1.2;
  let n = Math.floor(rate * dt + Math.random());
  const rad = (p.h * Math.PI) / 180, dx = Math.sin(rad), dy = Math.cos(rad);
  while (n-- > 0) {
    const uu = (Math.random() - 0.5) * F, vv = ship ? -(Math.floor(Math.random() * ranks) * rankD + Math.random() * shipLength(u)) : 2;
    const x = p.x + uu * dy + vv * dx, y = p.y - uu * dx + vv * dy;
    if (smoke.length < 2500 && Math.random() < thin) smoke.push({ x, y, vx: wind.x + dx * push + Math.random() - 0.5, vy: wind.y + dy * push + Math.random() - 0.5,
      age: 0, life: (art ? 4.5 : 2.4 + Math.random() * 1.6) * life, r0: art ? 4 : 2, r1: art ? 22 : 11, k: Math.random() });
    if (popN < 400) { // a musket pops for a tenth of a second or so; a gun's flash is bigger and lasts longer
      const q = (pops[popN++] ??= {});
      q.x = x; q.y = y; q.age = 0; q.side = u.side; q.dx = dx; q.dy = dy; q.art = art; q.k = Math.random(); // dx, dy: the line of fire, north up
      q.life = art ? 0.18 + Math.random() * 0.1 : 0.08 + Math.random() * 0.12;
      q.r = art ? 11 + Math.random() * 7 : 3.5 + Math.random() * 3; // glow radius in pixels; the white core is a fifth of it
    }
  }
}

// An air strike's bombs: two or three a second of play burst within `spread` of the target, each a big flash and a
// column of dust. The skin flies the aircraft (air).
function bombs(f, dt) {
  const wind = B.wind ?? { x: 0.8, y: 0.3 }, sp = f.spread ?? 150;
  let n = Math.floor(2.5 * dt + Math.random());
  while (n-- > 0) {
    const a = Math.random() * 2 * Math.PI, d = sp * Math.sqrt(Math.random()), x = f.at[0] + Math.cos(a) * d, y = f.at[1] + Math.sin(a) * d;
    for (let i = 0; i < 4 && smoke.length < 2500; i++) smoke.push({ x: x + (Math.random() - 0.5) * 20, y: y + (Math.random() - 0.5) * 20, vx: wind.x * 2 + Math.random() - 0.5,
      vy: wind.y * 2 + Math.random() - 0.5, age: 0, life: (5 + Math.random() * 3) * sheet.smoke.life, r0: 12, r1: 60, k: Math.random() });
    if (popN < 400) {
      const q = (pops[popN++] ??= {});
      Object.assign(q, { x, y, age: 0, side: null, dx: 0, dy: 1, art: true, k: Math.random(), life: 0.3 + Math.random() * 0.15, r: 24 + Math.random() * 10 });
    }
  }
}

// Naval gunfire (docs/adr/0025-amphibious-landings.md): a salvo every second or so of play while it lasts, its shells
// bursting together round an aim point within `spread` of the target, each a gun's flash and a tall column of dust and
// smoke. Each salvo sends a `fieldglass:cue` event on window, { kind: 'salvo', x, y, shells }, for battle sound to hear.
const salvoWait = new WeakMap();
function salvos(f, dt) {
  const wait = (salvoWait.get(f) ?? Math.random()) - dt;
  if (wait > 0) return void salvoWait.set(f, wait);
  salvoWait.set(f, 0.9 + Math.random() * 0.7);
  const wind = B.wind ?? { x: 0.8, y: 0.3 }, sp = f.spread ?? 150, shells = f.salvo ?? 4;
  const a = Math.random() * 2 * Math.PI, d = sp * Math.sqrt(Math.random()), ax = f.at[0] + Math.cos(a) * d, ay = f.at[1] + Math.sin(a) * d;
  for (let i = 0; i < shells; i++) {
    const x = ax + (Math.random() - 0.5) * Math.min(80, sp * 0.4), y = ay + (Math.random() - 0.5) * Math.min(80, sp * 0.4);
    for (let j = 0; j < 6 && smoke.length < 2500; j++) smoke.push({ x: x + (Math.random() - 0.5) * 14, y: y + (Math.random() - 0.5) * 14, vx: wind.x * 1.5 + Math.random() - 0.5,
      vy: wind.y * 1.5 + Math.random() - 0.5, age: 0, life: (4 + Math.random() * 3) * sheet.smoke.life, r0: 10, r1: 45, k: Math.random() });
    if (popN < 400) Object.assign((pops[popN++] ??= {}), { x, y, age: 0, side: null, dx: 0, dy: 1, art: true, k: Math.random(), life: 0.5 + Math.random() * 0.2, r: 20 + Math.random() * 8 });
  }
  dispatchEvent(new CustomEvent('fieldglass:cue', { detail: { kind: 'salvo', x: ax, y: ay, shells } }));
}

// Fire from a cave's mouths (docs/adr/0026-cave-and-tunnel-defence.md): each mouth a weapon firing out along its heading,
// a flash at the mouth now and then, every fifth round a tracer where the skin draws one, and a little dust. The garrison
// stays off the map, so this is all the viewer sees of it.
function caveFire(f, dt) {
  const wind = B.wind ?? { x: 0.8, y: 0.3 }, thin = (sheet.smoke.rate ?? 1) * (B.smoke ?? 1);
  for (const [mx, my, mh] of f.mouths) {
    let n = Math.floor(2.5 * dt + Math.random());
    while (n-- > 0) {
      const a = ((mh + (Math.random() - 0.5) * 40) * Math.PI) / 180, dx = Math.sin(a), dy = Math.cos(a), x = mx + dx * 4, y = my + dy * 4;
      if (smoke.length < 2500 && Math.random() < thin) smoke.push({ x, y, vx: wind.x + dx + Math.random() - 0.5, vy: wind.y + dy + Math.random() - 0.5, age: 0,
        life: 2.4 * sheet.smoke.life, r0: 2, r1: 9, k: Math.random() });
      if (popN < 400) Object.assign((pops[popN++] ??= {}), { x, y, age: 0, side: f.side, dx, dy, art: false, k: Math.random(), life: 0.08 + Math.random() * 0.12, r: 4 + Math.random() * 3 });
    }
  }
}

function drawPops() {
  if (!playing || !popN) return;
  const s = Math.min(2, Math.max(0.8, Math.sqrt(cam.zoom))); // a little bigger close up, never lost far out
  skin.fire?.(ctx, V, pops, popN); // what else the skin's fire draws, such as tracer
  ctx.globalCompositeOperation = V.dark > 0.25 ? 'lighter' : 'source-over'; // added light washes out on paper by day
  for (let i = 0; i < popN; i++) {
    const q = pops[i], f = q.age / q.life, r = q.r * s * (1 - 0.4 * f);
    ctx.globalAlpha = 1 - f * f;
    ctx.drawImage(sheet.flash, w2sx(q.x) - r, w2sy(q.y) - r, 2 * r, 2 * r);
  }
  ctx.globalAlpha = 1; ctx.globalCompositeOperation = 'source-over';
}

function drawSmoke() {
  const z = cam.zoom, { sprites, alpha, grow } = sheet.smoke, n = sprites.length;
  for (const s of smoke) {
    const f = s.age / s.life, r = (s.r0 + (s.r1 - s.r0) * Math.sqrt(f)) * z * grow;
    if (r < 0.8) continue;
    ctx.globalAlpha = alpha * (1 - f);
    ctx.drawImage(sprites[(s.k * n) | 0], w2sx(s.x) - r, w2sy(s.y) - r, 2 * r, 2 * r);
  }
  ctx.globalAlpha = 1;
}

// Night from about 45 minutes before sunrise, and after sunset when the battle gives one: the skin's dark multiplied
// over the map. The ambient layers hear of it through --dark (clouds thin, a candle or lamp takes over).
let fxDark = 0;
function drawNight() {
  let dark = 0;
  if (B.sunriseT != null) {
    const tod = mod(t, 86400);
    dark = ramp((B.sunriseT - tod) / 2800);
    if (B.sunsetT != null) dark = Math.max(dark, ramp((tod - B.sunsetT) / 2800));
  }
  if (opening && dark > 0.35) dark = 0.35 + (dark - 0.35) * easeAt(opening); // dawn under the title, so the field reads; true dark by the landing
  V.dark = dark;
  if (Math.abs(dark - fxDark) > 0.02 || (dark === 0) !== (fxDark === 0)) { fxDark = dark; ui.fx.style.setProperty('--dark', dark.toFixed(2)); }
  if (dark > 0) {
    ctx.globalCompositeOperation = 'multiply';
    ctx.fillStyle = `rgb(${skin.night.map(v => Math.round(255 - (255 - v) * dark)).join(',')})`; ctx.fillRect(0, 0, W, H);
    ctx.globalCompositeOperation = 'source-over';
  }
  for (const f of B.tints ?? []) { // weather: a timed wash over the map, fading in and out over ten minutes
    const a = Math.min(1, (t - f.from) / 600, (f.until - t) / 600);
    if (a <= 0) continue;
    ctx.globalAlpha = a; ctx.fillStyle = f.color; ctx.fillRect(0, 0, W, H); ctx.globalAlpha = 1;
  }
}

// ---------- the timeline and legend ----------

// A tick a chapter above the groove (CSS places them by --f) and a row a chapter in the drawer's list, under day headings
// when the battle runs over more than one day. A row's click jumps there and turns Follow back on; the drawer stays open.
let tickXs = []; // each tick's screen x, for the tip; measured when the track changes size
const frac = t => Math.min(1, Math.max(0, (t - B.startT) / (B.endT - B.startT)));
const dayOf = t => { const { day, month } = clockParts(t); return day == null ? '' : `${day} ${MONTHS[month]}`; };
function buildChapters(b) {
  const time = skin.time ?? timeOfDay, multi = new Set(b.events.map(ev => dayOf(ev.t))).size > 1, rows = [];
  let day = null;
  rowLinks.length = 0;
  for (const ev of b.events) {
    if (multi && dayOf(ev.t) !== day) rows.push(Object.assign(document.createElement('h3'), { className: 'day', textContent: (day = dayOf(ev.t)) }));
    const row = document.createElement('div'), go = document.createElement('button'), when = document.createElement('span'), story = document.createElement('p');
    row.className = 'ch'; when.className = 'time'; when.textContent = time(ev.t); story.append(...storyNodes(ev.text, rowLinks));
    go.append(when, ev.title); go.onclick = () => { ui.follow.checked = true; seek(ev.t, true); if (playing) speak(ev); };
    row.append(go, story); rows.push(row);
  }
  ui.chList.replaceChildren(...rows); ui.chList.scrollTop = 0;
  ui.marks.replaceChildren(...b.events.map(ev => { const i = document.createElement('i'); i.style.setProperty('--f', frac(ev.t).toFixed(5)); return i; }));
  markOn();
}
// A story as nodes: its text, with a button for each unit's name in it (docs/adr/0019-story-unit-links.md). A click opens
// the card on the unit the name stands for now, and its ring points it out where it stands (ADR-0032). `into` collects
// the buttons with their units, for linkStates.
let storyCut = null; // the battle's stories cut into text and names (sim.js storyLinks)
const rowLinks = [], capLinks = []; // the name buttons in the chapter list and in the caption strip
function storyNodes(text, into) {
  return storyCut(text).map(s => {
    if (typeof s === 'string') return s;
    const el = Object.assign(document.createElement('button'), { className: 'unit-link', textContent: s.text });
    el.onclick = () => { const u = linkTarget(s.units, curEvent?.at); if (u) select(u, true); };
    into?.push({ el, units: s.units });
    return el;
  });
}
// A name whose units are all off the field is plain text until one comes back. Written only when it changes.
function linkStates(list) {
  for (const l of list) { const off = !linkTarget(l.units); if (l.el.disabled !== off) l.el.disabled = off; }
}
// The current chapter's tick, row and count; the list scrolls to the row when the drawer is open.
function markOn(ev = curEvent) {
  const i = B.events.indexOf(ev), n = B.events.length;
  [...ui.marks.children].forEach((m, j) => m.classList.toggle('on', j === i));
  ui.chList.querySelectorAll('.ch').forEach((r, j) => {
    r.classList.toggle('on', j === i);
    if (j === i) r.firstChild.setAttribute('aria-current', 'step');
    else r.firstChild.removeAttribute('aria-current');
  });
  ui.chCount.innerHTML = i < 0 ? `${n} chapters` : `Chapters <em>${i + 1} of ${n}</em>`;
  if (skin.chapters && i >= 0) {
    ui.chCount.firstChild.textContent = 'Chapter ';
    ui.chCount.style.setProperty('--read-pct', ((i + 1) / n * 100) + '%');
  }
  if (ui.top.classList.contains('open')) showRow();
}
function showRow() {
  const r = ui.chList.querySelector('.ch.on'), L = ui.chList, head = L.querySelector('.day')?.offsetHeight ?? 0;
  if (!r || L.hidden) return;
  if (skin.chapters) {
    const prev = r.previousElementSibling;
    const room = L.clientHeight - head - r.offsetHeight;
    const top = prev?.classList.contains('ch') && room > prev.offsetHeight + 32 ? prev.offsetTop : r.offsetTop;
    L.scrollTop = Math.max(0, top - head);
    return;
  }
  if (r.offsetTop - head < L.scrollTop) L.scrollTop = r.offsetTop - head;
  else if (r.offsetTop + r.offsetHeight > L.scrollTop + L.clientHeight) L.scrollTop = Math.min(r.offsetTop - head, r.offsetTop + r.offsetHeight - L.clientHeight);
}
function layoutTrack() {
  const r = ui.scrub.getBoundingClientRect(), th = parseFloat(getComputedStyle(ui.track).getPropertyValue('--thumb'));
  tickXs = B.events.map(ev => r.left + th / 2 + frac(ev.t) * (r.width - th));
  layoutHours(r.width - th, B.endT - B.startT, th);
  placeTitle();
}
// The pointer over the scrubber names the nearest chapter within 12 px. Hover only: a click seeks as it always has.
ui.scrub.addEventListener('pointermove', e => {
  const i = nearest(tickXs, e.clientX, 12), tip = ui.tickTip;
  if (i < 0) { tip.hidden = true; return; }
  if (!tip.hidden && tip.dataset.i === String(i)) return;
  const ev = B.events[i], day = new Set(B.events.map(e => dayOf(e.t))).size > 1 ? `${dayOf(ev.t)}, ` : '';
  const when = document.createElement('small'); when.textContent = day + (skin.time ?? timeOfDay)(ev.t);
  tip.replaceChildren(ev.title, when); tip.dataset.i = i; tip.hidden = false;
  tip.style.left = `${tickXs[i]}px`; tip.style.setProperty('--f', frac(ev.t).toFixed(4));
});
ui.scrub.addEventListener('pointerleave', () => { ui.tickTip.hidden = true; });

// The chapter title: the name fading in just above the caption strip, or the bar when no strip shows, on the page's clock
// (index.html). Centred in the map less 48 px each side, narrowed past a panel that reaches down level with it, such as the
// open drawer. Showing one restarts its animation; null clears it.
function placeTitle() {
  const el = ui.chTitle, box = e => e.getBoundingClientRect();
  const bottom = box(captionShows() ? ui.caption : ui.bar).top - 14, top = bottom - el.offsetHeight;
  let l = 48, r = W - 48;
  for (const p of [ui.top, ui.clockBox, ui.settings].filter(e => e.checkVisibility({ visibilityProperty: true })).map(box)) {
    if (p.bottom <= top || p.top >= bottom) continue;
    if (p.left + p.right < W) l = Math.max(l, p.right + 24); else r = Math.min(r, p.left - 24);
  }
  Object.assign(el.style, { bottom: `${H - bottom}px`, left: `${(l + r) / 2}px`, maxWidth: `${Math.max(0, r - l)}px` });
}
function showTitle(ev) {
  const el = ui.chTitle;
  el.classList.remove('run', 'held');
  if (!ev) return;
  el.firstChild.textContent = ev.title; placeTitle();
  void el.offsetWidth; // a reflow between, so the animation starts again
  el.classList.add('run');
}

// The scale of hours under the scrubber, for a skin that rules one: alternate inked and blank segments of a round number
// of hours (or days) at least 40 px wide, named every 70 px or so. --seg and --seg0 size and place the segments.
function layoutHours(tw, dur, th) {
  ui.hours.replaceChildren();
  if (!skin.hours) return;
  const unit = [900, 1800, 3600, 7200, 10800, 21600, 43200, 86400, 172800, 604800].find(u => (tw * u) / dur >= 40) ?? 604800;
  const seg = (tw * unit) / dur, first = Math.ceil(B.startT / unit) * unit;
  let named = unit * Math.ceil(70 / seg); // a name every 70 px or so, on the hour
  if (named < 3600) named = 3600; else if (named < 86400) named = Math.ceil(named / 3600) * 3600;
  ui.scrub.style.setProperty('--seg', `${seg.toFixed(2)}px`);
  ui.scrub.style.setProperty('--seg0', `${(th / 2 + ((first - B.startT) / dur) * tw).toFixed(2)}px`);
  for (let tb = first; tb <= B.endT; tb += unit) {
    if (mod(tb, named)) continue;
    const el = document.createElement('span');
    el.textContent = skin.hours(tb); el.style.left = `${((tb - B.startT) / dur) * tw}px`;
    ui.hours.append(el);
  }
}

// Each legend row's words. A skin rewords the rows its drawing changes (legend.text).
const LEGEND_TEXT = {
  infantry: b => `Infantry. Each pale dot is ${b.menPerDot} men; the rows are ranks.`,
  facing: () => 'The point on the front rank shows which way a unit faces.',
  militia: () => 'Militia and riflemen: the lighter shade, in a broken outline.',
  column: () => 'A column on the march: narrow and long.',
  cavalry: () => 'Cavalry: taller dots, a mounted man each.',
  artillery: () => 'Artillery, with its guns.',
  armor: () => 'Armor: a mark for each vehicle.',
  ships: () => 'Ships: a hull for each ship, its bow the way it heads; a wake when under way.',
  airstrike: () => 'Air attack: bombs bursting round the target.',
  drop: b => `Airborne landing: aircraft over the zone, a canopy for every ${b.menPerDot} men or a glider each, and the men making for their unit.`,
  landing: b => `Amphibious landing: landing craft running in, a boat stopped on the reef, and the men wading ashore, a mark for every ${b.menPerDot} men.`,
  reef: () => 'Reef: a boat cannot cross it while it stands; an LVT can.',
  gunfire: () => 'Naval gunfire: salvos from the ships offshore bursting on the shore.',
  cave: () => 'Cave or tunnel mouth, and its fire. Its garrison stays off the map until it comes out.',
  skirmish: () => 'Skirmishers and open order: a chain of small pieces, one thin rank.',
  charge: () => 'A charge: the point doubled.',
  retreat: () => 'Withdrawing: the point hollow.',
  rout: () => 'Broken and running: the body in pieces.',
  surrender: () => 'Surrendered: an empty grey frame.',
  fallen: b => `Where men fell: a mark for every ${b.menPerDot} men a unit lost, in that side’s colour.`,
  fire: () => 'Muzzle flashes, and powder smoke drifting downwind from units firing.',
  redoubt: () => 'Redoubt or battery: an earthwork fort.',
  works: () => 'Fortified line of earthworks.',
  trench: () => 'Siege trench: the parallels and the approaches between them.',
  camp: () => 'Camp.', ship: () => 'Ship.', road: () => 'Road.', creek: () => 'Creek or stream.', fence: () => 'Fence.',
  water: () => 'Water.', field: () => 'Open field or cleared ground.', woods: () => 'Woods.',
  contours: (b, sheet) => `Contour lines every ${sheet.iv} m (${Math.round(sheet.iv * 3.28)} ft) of height.`,
};
const FEATURE_SWATCH = { // where each feature sits in its 64 × 28 swatch
  road: [[4, 16], [30, 13], [60, 15]], creek: [[4, 18], [24, 12], [44, 16], [60, 11]], fence: [[4, 14], [60, 14]], works: [[4, 18], [24, 10], [60, 14]], trench: [[4, 10], [30, 18], [60, 14]],
  redoubt: [[14, 23], [14, 9], [26, 5], [38, 5], [50, 9], [50, 23]], camp: [[6, 6], [58, 6], [58, 22], [6, 22]], ship: [[6, 10], [54, 10], [60, 16], [50, 22], [10, 22]],
  reef: [[0, 6], [40, 3], [64, 8], [64, 24], [36, 21], [0, 25]],
};

// A 64 × 28 swatch drawn by the skin on its own ground, at twice the pixels for sharp screens.
function swatch(draw) {
  const c = newCanvas(128, 56), g = c.getContext('2d');
  c.style.width = '64px'; c.style.height = '28px';
  g.scale(2, 2); g.fillStyle = skin.paper; g.fillRect(0, 0, 64, 28);
  draw(g);
  return c;
}
// A unit drawn by the skin exactly as the map draws one, front edge 2 px ahead of (x, y), `files` × `ranks` men. It
// faces up the swatch, or to the right (`east`) where the mark on its front is too long to fit above it.
function unitSwatch(side, { w = 50, h = 9, x = 32, y = 12, files = 9, ranks = 2, type = 'infantry', state = 'line', mil = false, east = false, strength = 100 } = {}) {
  const top = (skin.legend.rise?.(w) ?? 0) + 1; // room for what the skin stands on the front of a unit this wide
  if (!east && y < top) { y = top; h = Math.min(h, 25 - y); }
  return swatch(g => {
    const d = [];
    for (let r = 0; r < ranks; r++) for (let f = 0; f < files; f++) {
      const across = (w / files) * (f + 0.5) - w / 2, back = ((h + 3) / ranks) * (r + 0.5) - 2;
      d.push(east ? x - back : x + across, east ? y + across : y + back);
    }
    drawer(type)(g, { u: { id: 'legend', type, name: '' }, p: { state, h: 0, strength }, side, x, y, a: east ? Math.PI / 2 : 0, w, h, z: 1, dots: d,
      type, gone: state === 'surrender', rout: state === 'rout', go: state === 'column', mil, cav: type === 'cavalry', art: type === 'artillery', guns: 3 });
  });
}

// Only the symbols this battle uses, each drawn by the skin.
function buildLegend(b) {
  if (skin.key) {
    ui.legendList.replaceChildren(...skin.key(b).flatMap(([draw, text]) => {
      const mark = document.createElement('div'), words = document.createElement('div');
      mark.append(swatch(draw)); words.textContent = text;
      return [mark, words];
    }));
    return;
  }
  const sides = Object.values(b.sides), s0 = sides[0], L = skin.legend, say = (k, ...a) => (L.text?.[k] ?? LEGEND_TEXT[k])(b, sheet, ...a);
  const types = new Set(b.units.map(u => u.type)), states = new Set(b.units.flatMap(u => u.keys.map(k => k.state)));
  const feats = new Set((b.features ?? []).map(f => (f.type === 'battery' ? 'redoubt' : f.type)));
  const rows = [
    ...sides.map(s => [swatch(g => { g.fillStyle = s.color; g.beginPath(); g.roundRect(4, 4, 56, 20, 3); g.fill(); }), s.name]),
    [unitSwatch(s0), say('infantry')],
    [unitSwatch(s0, { w: 26, files: 5, y: 15 }), say('facing')],
    (types.has('militia') || types.has('riflemen')) && [unitSwatch(s0, { mil: true }), say('militia')],
    states.has('column') && [unitSwatch(s0, { w: 10, h: 14, y: 12, files: 2, ranks: 5, state: 'column' }), say('column')],
    types.has('cavalry') && [unitSwatch(s0, { h: 11, type: 'cavalry', files: 8 }), say('cavalry')],
    types.has('artillery') && [unitSwatch(s0, { w: 42, h: 5, y: 16, files: 6, ranks: 1, type: 'artillery' }), say('artillery')],
    types.has('armor') && [unitSwatch(s0, { w: 24, h: 6, x: 44, y: 14, files: 2, ranks: 1, type: 'armor', east: true }), say('armor')],
    types.has('ship') && [unitSwatch(s0, { w: 4, h: 22, x: 50, y: 14, files: 1, ranks: 1, type: 'ship', state: 'column', east: true, strength: 1 }), say('ships')],
    (states.has('skirmish') || b.units.some(u => u.loose)) && [unitSwatch(s0, { h: 4, files: 7, ranks: 1, state: 'skirmish' }), say('skirmish')],
    ...['charge', 'retreat'].filter(k => states.has(k)).map(k => [unitSwatch(s0, { w: 22, h: 5, x: 14, y: 14, files: 4, ranks: 1, state: k, east: true }), say(k)]),
    states.has('rout') && [unitSwatch(s0, { state: 'rout' }), say('rout')],
    states.has('surrender') && [unitSwatch(s0, { state: 'surrender' }), say('surrender')],
    [swatch(g => {
      const pts = [[8, 6], [20, 18], [31, 9], [44, 20], [55, 7], [15, 22], [38, 5], [50, 15], [26, 14]];
      g.lineWidth = 1; g.globalAlpha = 0.75;
      sides.forEach((s, i) => { g.beginPath(); pts.forEach(([x, y], j) => j % sides.length === i && skin.fallen.mark(g, x, y, 4)); g.strokeStyle = skin.fallen.color(s); g.stroke(); });
      g.globalAlpha = 1;
    }), say('fallen')],
    [swatch(g => {
      skin.unit(g, { u: { id: 'legend', type: 'infantry' }, p: { state: 'firing', h: 0, strength: 60 }, side: s0, x: 22, y: 20, a: 0, w: 24, h: 4, z: 1, dots: null, type: 'infantry', guns: 1 });
      sheet.smoke.sprites.forEach((sp, i) => { g.globalAlpha = sheet.smoke.alpha * (0.9 - i * 0.15); g.drawImage(sp, 22 + i * 9, 1 + (3 - i) * 2, 14 + i * 5, 14 + i * 5); });
      g.globalAlpha = 1; g.drawImage(sheet.flash, 14, 9, 14, 14);
    }), say('fire')],
    ...(L.extra?.(b, sheet) ?? []).map(([draw, text]) => [swatch(g => draw(g, s0, sheet)), text]),
    ...['redoubt', 'works', 'trench', 'camp', 'ship', 'reef', 'road', 'creek', 'fence'].filter(k => feats.has(k)).map(k =>
      [swatch(g => skin.feature(g, k, FEATURE_SWATCH[k], 0.8, ['redoubt', 'camp', 'ship', 'reef'].includes(k))), say(k)]),
    (b.water != null || feats.has('water')) && [swatch(g => L.swatch.water(g, sheet)), say('water')],
    feats.has('airstrike') && L.swatch.airstrike && [swatch(g => L.swatch.airstrike(g, sheet)), say('airstrike')],
    feats.has('drop') && L.swatch.drop && [swatch(g => L.swatch.drop(g, sheet)), say('drop')],
    feats.has('landing') && L.swatch.landing && [swatch(g => L.swatch.landing(g, sheet, s0)), say('landing')],
    feats.has('cave') && L.swatch.cave && [swatch(g => L.swatch.cave(g, sheet, b.sides[b.features.find(f => f.type === 'cave').side] ?? s0)), say('cave')],
    feats.has('gunfire') && [swatch(g => { // a salvo bursting: three flashes in their dust
      for (const [x, y, r] of [[20, 15, 16], [33, 10, 18], [44, 17, 15]]) { g.globalAlpha = sheet.smoke.alpha; g.drawImage(sheet.smoke.sprites[x % 4], x - r * 0.8, y - r, r * 1.6, r * 1.6); g.globalAlpha = 1; g.drawImage(sheet.flash, x - r / 2, y - r / 2, r, r); }
    }), say('gunfire')],
    b.fields?.length && [swatch(g => L.swatch.field(g, sheet)), say('field')],
    b.trees?.density && [swatch(g => L.swatch.woods(g, sheet)), say('woods')],
    [swatch(g => L.swatch.contours(g, sheet)), `${say('contours')} In immersive mode the heights are drawn ${TALL} times too tall.`], // ADR-0028
  ];
  ui.legendList.replaceChildren(...rows.filter(Boolean).flatMap(([sw, text]) => {
    const a = document.createElement('div'), t = document.createElement('div');
    a.append(sw); t.textContent = text;
    return [a, t];
  }));
}

// ---------- hud and controls ----------

let clockShown = '';
function showClock(at) {
  const [main, small] = skin.clock(at, B), s = small ? `${main}<small>${small}</small>` : main;
  if (s !== clockShown) ui.clock.innerHTML = clockShown = s;
}
function updateHud(dt) {
  const hurried = playing && pace > speed * 1.05, lapseText = `» ${Math.round(pace)}×`;
  if (ui.speedBox.dataset.lapse !== lapseText) ui.speedBox.dataset.lapse = lapseText;
  skin.rate?.(playing || timing ? pace : speed, playing);
  showClock(t); ui.clockBox.classList.toggle('lapsing', playing && (lapsing || hurried));
  ui.scrub.value = t; ui.scrub.style.setProperty('--p', `${frac(t) * 100}%`);
  // The caption and title follow the voice: a joined chapter is announced when its line starts. The map does not wait.
  const ev = voice.ev && !voice.audio.ended ? voice.ev : story(), turned = ev !== shownEvent;
  if (turned) {
    shownEvent = ev;
    ui.capTitle.textContent = ev?.title ?? '';
    ui.capWhen.textContent = !ev ? '' : skin.when?.(ev, B) ?? chapterWhen(ev); // a skin may word the time its own way
    ui.caption.classList.toggle('show', !!ev); rects = null; capWeights = null;
    markOn(ev);
  }
  if (!capWeights) pageCaption(ev);
  if (ev) turnPage(voice.ev === ev || (timing?.ev === ev && !timing.silent) ? voicePage() : captionPage(B, ev, t, capWeights));
  // A line read to its end, with no joined line waiting, fades the strip out (#292) until the next line or chapter. It
  // keeps `show`, so the clear rect, the chapter title and Follow's framing stay where they are.
  const done = !!ev && voice.ev === ev && voice.audio.ended && level() > 0;
  if (done !== ui.caption.classList.contains('done')) ui.caption.classList.toggle('done', done);
  const inert = done && !skin.plot;
  if (ui.caption.inert !== inert) ui.caption.inert = inert;
  const complete = !playing && finished();
  if (skin.plot && document.body.classList.contains('complete') !== complete) {
    document.body.classList.toggle('complete', complete);
    ui.play.setAttribute('aria-label', complete ? 'Replay' : playing ? 'Pause' : 'Play');
  }
  linkStates(capLinks); linkStates(rowLinks);
  if (turned && !quiet && !opening) showTitle(ev);
  quiet = false;
  const under = mouse && !ptrs.size ? pick(mouse[0], mouse[1]) : null, best = under !== selected && under;
  if (canvas.style.cursor !== (under ? 'pointer' : '')) canvas.style.cursor = under ? 'pointer' : '';
  ui.hover.hidden = !best;
  if (best) { // tooltip beside the cursor, flipped to the left near the right edge
    ui.hover.style.left = mouse[0] + 360 > W ? `${mouse[0] - 360}px` : `${mouse[0] + 20}px`;
    const above = skin.plot && mouse[1] > H * .52;
    ui.hover.style.top = `${above ? mouse[1] - 16 : Math.min(mouse[1] + 20, H - 160)}px`;
    ui.hover.style.translate = above ? '0 -100%' : '';
  }
  if (best) ui.hover.innerHTML = `<b>${best.name}</b><br>${best.commander ? best.commander + '<br>' : ''}${B.sides[best.side].name} · ${best.type.replace('_', ' ')}<br>${strengthText(best)} · ${STATE_TEXT[best.pose.state] ?? ''}`;
  placeCard(dt);
}

// ---------- unit card ----------

const NOUN = { armor: ['vehicle', 'vehicles'], ship: ['ship', 'ships'] }; // what a unit's strength counts, by type: men unless named here
const count = new Intl.NumberFormat('en-US');
const strengthText = (u, n = Math.round(u.pose.strength)) => {
  const [one, many] = NOUN[u.type] ?? ['man', 'men'];
  return `${count.format(n)} ${n === 1 ? one : many}`;
};
let cardSide = 0, cardStrength, cardState;
function updateCard(u) {
  if (!u.pose) return;
  const n = Math.round(u.pose.strength);
  if (cardStrength !== n) {
    cardStrength = n;
    ui.cardStrength.textContent = strengthText(u, n);
  }
  if (cardState !== u.pose.state) {
    cardState = u.pose.state;
    ui.cardState.textContent = STATE_TEXT[cardState] ?? '';
    skin.cardMark?.(ui.cardSwatch, B.sides[u.side].color, u.type, cardState);
  }
}
function fillCard(u) {
  const side = B.sides[u.side];
  if (!skin.cardMark) ui.cardSwatch.style.background = u.type === 'militia' || u.type === 'riflemen' ? side.light ?? side.color : side.color;
  ui.cardTitle.textContent = u.short || u.name;
  ui.cardKind.textContent = u.type.replace('_', ' ');
  ui.cardName.textContent = u.name;
  ui.cardName.hidden = ui.cardTitle.textContent === u.name;
  ui.cardCmd.textContent = u.commander ?? '';
  ui.cardCmd.hidden = ui.cardCmdLabel.hidden = !u.commander;
  ui.cardSide.textContent = side.name;
  ui.cardDetails.scrollTop = 0;
  cardStrength = cardState = null;
  updateCard(u);
}
// Click a unit to open its card, or hand the card on to another unit: the old details fade and slide out, the new ones in,
// while the card glides across to its new unit. A card a name in the story opened (`linked`) also closes when the
// chapter changes (ADR-0032); every card closes on a click anywhere but the card, a unit or a name (ADR-0041).
let linked = false;
function select(u, link = false) {
  linked = !!u && link;
  if (u === selected) return;
  const was = selected;
  selected = u; clearTimeout(cardSwap);
  ui.card.classList.toggle('show', !!u);
  ui.card.inert = !u;
  if (!u) return;
  if (!was) { ui.card.classList.remove('swap'); fillCard(u); cardAt = null; return; }
  ui.card.classList.add('swap');
  cardSwap = setTimeout(() => { if (selected) fillCard(selected); ui.card.classList.remove('swap'); }, 110);
}
ui.cardClose.onclick = () => select(null);
// A click anywhere else closes the card, whichever way it was opened (ADR-0041): on the drawer, the bar, the clock, the
// caption or their buttons. A click on the card keeps it, a unit's name in the story hands it on, and the map has its
// own rule above: a unit takes the card, the bare map closes it, and a drag or a pinch leaves it. The controls that
// change only how the same moment is seen keep it too: immersive mode's way in and out (ADR-0033 keeps the card across
// it), Settings and its gear, and full screen.
const keepsCard = () => [ui.card, ui.settings, ui.settingsBtn, ui.immersiveGear, ui.immersiveBtn, ui.immersiveExit, ui.fullscreenBtn];
addEventListener('pointerdown', e => {
  if (selected && e.isPrimary && e.target !== canvas && !keepsCard().some(el => el.contains(e.target)) && !e.target.closest?.('.unit-link')) select(null);
}, { capture: true });

// The card stands off its unit on a leader line, on whichever of eight sides covers least of the unit, the units near
// it, their names and the action, inside the clear rect, and eases after it (sim.js cardSpot, ADR-0041). In the tilted
// view it stands off the unit where the view shows it.
const seenBody = u => { // a unit's body where the window shows it, flat or tilted
  const s = u.screen;
  if (!s || !(v3 && tilt3)) return s;
  const at = v3.project(u.pose.x, u.pose.y), k = (v3.cam?.zoom ?? cam.zoom) / cam.zoom;
  return at && { ...s, x: at[0], y: at[1], w: s.w * k, h: s.h * k };
};
const BUSY = new Set(['firing', 'skirmish', 'charge', 'rout', 'retreat']);
function keepOff(u) { // what the card should not cover, beside its own unit: every other unit and its name, and the chapter's spot
  const out = [], ev = curEvent;
  for (const o of B.units) {
    if (o === u || !o.pose) continue;
    const s = seenBody(o);
    if (!s) continue;
    const r = ringOf(s), w = (o.pose.moving || BUSY.has(o.pose.state) ? 14 : 7); // the action costs twice what a quiet unit does
    out.push({ l: r.x - r.r, t: r.y - r.r, r: r.x + r.r, b: r.y + r.r, w });
    if (o.tag && !(v3 && tilt3)) out.push({ l: o.tag[0], t: o.tag[1], r: o.tag[2], b: o.tag[3], w: 4 });
  }
  if (ev?.at) {
    const at = v3 && tilt3 ? v3.project(ev.at[0], ev.at[1]) : [w2sx(ev.at[0]), w2sy(ev.at[1])];
    if (at) out.push({ l: at[0] - 50, t: at[1] - 50, r: at[0] + 50, b: at[1] + 50, w: 3 });
  }
  if (u.tag && !(v3 && tilt3)) out.push({ l: u.tag[0], t: u.tag[1], r: u.tag[2], b: u.tag[3], w: 20 }); // its own name too
  return out;
}
let cardRing = null; // the ring the card stands off, on the window, for the leader line
function placeCard(dt) {
  const u = selected;
  cardRing = null;
  if (!u) return;
  if (!u.pose) return select(null); // gone from the field
  const s = seenBody(u);
  if (!s) return;
  if (!ui.card.classList.contains('swap')) updateCard(u);
  const cardSize = [ui.card.offsetWidth, ui.card.offsetHeight]; // as laid out now: the faces load late, and a long name wraps
  // Its room is the window above the bar; the panels in it (the drawer, the clock, the caption, immersive mode's way
  // out) are kept off as the dearest thing to cover, dearer than the unit, so the card may sit anywhere the map shows,
  // such as under the clock, and not only in the one rect the camera frames into.
  const S = safeRect(), room = { l: 8, t: 8, r: W - 8, b: Math.min(H, S.bar ?? H) - 8 }; // safeRect first: it measures V.avoid
  const off = keepOff(u).concat(V.avoid.filter(q => q.t < room.b).map(q => ({ l: q.l - 10, t: q.t - 10, r: q.r + 10, b: q.b + 10, w: 100 })));
  const ring = (cardRing = ringOf(s)), spot = cardSpot(ring, cardSize, room, off, cardAt ? cardSide : null);
  cardSide = spot.side;
  const target = [spot.x, spot.y], k = cardAt && dt ? 1 - Math.exp(-dt * 8) : 1;
  cardAt = cardAt ? [cardAt[0] + (target[0] - cardAt[0]) * k, cardAt[1] + (target[1] - cardAt[1]) * k] : target;
  ui.card.style.translate = `${cardAt[0].toFixed(1)}px ${cardAt[1].toFixed(1)}px`; // immersive mode adds its tilt as a transform (index.html)
}

// "About 3 PM", or "26 Dec, about noon": times between recorded moments are estimates, so the story gives the nearest hour.
// A chapter whose time the sources record carries it as `when` ("8:00 AM", "about 3:30 PM").
function chapterWhen(ev) {
  const h = Math.round(ev.t / 3600), hh = mod(h, 24), d = fmtTime(ev.when ? ev.t : h * 3600);
  const when = ev.when ?? `about ${hh === 0 ? 'midnight' : hh === 12 ? 'noon' : `${hh % 12} ${hh < 12 ? 'AM' : 'PM'}`}`;
  return d.includes(', ') ? `${d.split(', ')[0]}, ${when}` : when[0].toUpperCase() + when.slice(1);
}
// The caption strip shows what the narrator speaks (`narration`, or `text` when there is none), cut into pages of whole
// sentences that fit three lines, measured on the real element so the skin's face, case and suffix count. The drawer's
// chapter list keeps the full reference `text`. Run when the chapter or the strip's width changes, never per frame. The
// strip is held at its tallest page, so a page turn never moves the clear rect.
let capWeights = null, capTimes = []; // the pages' character counts, null to re-page on the next frame; when each page starts in the line
const captionShows = () => ui.caption.classList.contains('show') && ui.captions.checked;
function pageCaption(ev) {
  const probe = document.createElement('p'), was = [...ui.capText.children];
  ui.capText.style.minHeight = ''; ui.capText.append(probe); // the probe is the last child, as the last page is
  const max = (skin.plot ? 6 : 3) * parseFloat(getComputedStyle(probe).lineHeight) + 1, h = s => { probe.replaceChildren(...storyNodes(s)); return probe.offsetHeight; };
  const pages = ev ? paginate(ev.narration || ev.text, s => h(s) <= max) : [], tall = Math.max(0, ...pages.map(h));
  probe.remove();
  if (pages.length !== was.length || pages.some((s, i) => s !== was[i].textContent)) { // the same pages keep their nodes, so a focused name keeps the focus
    capLinks.length = 0;
    ui.capText.replaceChildren(...pages.map((s, i) => { const p = Object.assign(document.createElement('p'), { hidden: i > 0 }); p.append(...storyNodes(s, capLinks)); return p; }));
    ui.capPips.replaceChildren(...pages.map((_, i) => Object.assign(document.createElement('i'), { className: i ? '' : 'on' })));
  }
  ui.capText.style.minHeight = `${tall}px`;
  capWeights = pages.map(s => s.length); rects = null;
  capTimes = ev?.line ? pageTimes(ev.narration || ev.text, pages, ev.line.marks, ev.line.seconds) : [];
}
function turnPage(i) {
  const p = ui.capText.children[i];
  if (!p?.hidden) return;
  for (const q of ui.capText.children) q.hidden = q !== p;
  [...ui.capPips.children].forEach((d, j) => d.classList.toggle('on', j === i));
}

// The drawer: the chip's info button opens it, Close and Esc close it, and so does Play when play starts. Instant, so a
// measure straight after sees the final layout.
function setDrawer(v, outcome = false) {
  ui.top.classList.toggle('open', v); ui.infoBtn.setAttribute('aria-expanded', v);
  rects = null; capWeights = null;
  if (!B) return;
  placeTitle();
  if (!v) {
    if (ui.top.contains(document.activeElement)) ui.infoBtn.focus();
  } else if (skin.chapters) skin.chapters(outcome);
  else {
    if (outcome) ui.outcome.open = true;
    showSources(false);
  }
}
// The animated drawer has one button where the sheets have a menu.
function showSources(open) {
  ui.sources.hidden = !open;
  ui.srcBtn.textContent = open ? 'Back to chapters' : 'Sources';
  ui.srcBtn.setAttribute('aria-expanded', open);
  if (!open) showRow();
}
ui.srcBtn.onclick = () => showSources(ui.sources.hidden);
ui.infoBtn.onclick = () => { setDrawer(true); ui.topClose.focus(); };
ui.topClose.onclick = () => setDrawer(false);
function setSettings(v) { ui.settings.hidden = !v; for (const b of [ui.settingsBtn, ui.immersiveGear]) b.setAttribute('aria-expanded', v); placeTitle(); }
ui.settingsBtn.onclick = ui.immersiveGear.onclick = () => setSettings(ui.settings.hidden);
addEventListener('pointerdown', e => { // a click elsewhere closes Settings, but not one that enters or leaves immersive mode, which keeps them open
  if (ui.settings.checkVisibility({ visibilityProperty: true }) && ![ui.settings, ui.settingsBtn, ui.immersiveGear, ui.immersiveBtn, ui.immersiveExit].some(el => el.contains(e.target))) setSettings(false);
}, { capture: true });
ui.captions.addEventListener('change', () => { rects = null; capWeights = null; placeTitle(); });
// Immersive mode (#124, ADR-0033): body.immersive hides the drawer and the bar in CSS and nothing else changes, so leaving
// restores the layout exactly and play runs on. The camera frames the action over the whole window while it lasts, under
// the clock, the card, Settings and the caption, which float over the map. The way out and its gear fade when idle.
const immersive = () => document.body.classList.contains('immersive');
let idleTimer = 0;
const idle = v => { for (const b of [ui.immersiveExit, ui.immersiveGear]) b.classList.toggle('idle', v); };
function wake() { idle(false); clearTimeout(idleTimer); idleTimer = setTimeout(() => idle(true), 3000); }
function setImmersive(v) {
  if (skin?.plot) return;
  document.body.classList.toggle('immersive', v);
  rects = null; capWeights = null; placeTitle(); // the caption's type changes size, so it re-pages
  ui.immersiveSay.textContent = v ? 'Immersive mode. Press I or Esc to leave.' : 'Immersive mode off.';
  if (v) { wake(); ui.immersiveExit.focus(); } else { clearTimeout(idleTimer); ui.immersiveBtn.focus(); }
}
ui.immersiveBtn.onclick = () => setImmersive(true);
ui.immersiveExit.onclick = () => setImmersive(false);
for (const type of ['pointermove', 'pointerdown', 'keydown']) addEventListener(type, () => { if (immersive()) wake(); }, { capture: true });
// Full screen: the browser holds the state; the button only reads it.
ui.fullscreenBtn.hidden = !document.fullscreenEnabled;
ui.fullscreenBtn.onclick = () => (document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen()).catch(() => {});
addEventListener('fullscreenchange', () => {
  const on = !!document.fullscreenElement;
  ui.fullscreenBtn.setAttribute('aria-pressed', on); ui.fullscreenBtn.setAttribute('aria-label', on ? 'Exit full screen' : 'Full screen');
});

// The settings the browser keeps for every battle. An element's markup value is its default, replaced at boot by a stored
// one. Storage may be blocked, so every read and write is inside try. Elements sharing a key with data-field store one
// JSON object of them all, so the stored object is always whole.
function bindPrefs() {
  const byKey = Map.groupBy(document.querySelectorAll('[data-pref]'), el => el.dataset.pref);
  for (const [key, els] of byKey) {
    let raw = null;
    try { raw = localStorage.getItem(key); } catch {}
    const fields = !!els[0].dataset.field, fill = el => el.style.setProperty('--p', `${el.value}%`);
    let stored = null;
    if (fields) try { stored = JSON.parse(raw); } catch {}
    for (const el of els) {
      if (!fields) { if (raw === 'on' || raw === 'off') el.checked = raw === 'on'; }
      else { const n = stored?.[el.dataset.field]; if (Number.isInteger(n) && n >= 0 && n <= 100) el.value = n; fill(el); }
      el.addEventListener(fields ? 'input' : 'change', () => {
        if (fields) fill(el);
        const v = fields ? JSON.stringify(Object.fromEntries(els.map(e => [e.dataset.field, +e.value]))) : el.checked ? 'on' : 'off';
        try { localStorage.setItem(key, v); } catch {}
      });
    }
  }
}
bindPrefs();

// Sound: the speakers, `m` and the Battle sound switch in Settings turn battle sound and music off and on
// for every battle; the Sound and Music sliders in Settings set their levels. On is stored as fieldglass.sound, the
// levels with the other volumes in fieldglass.volume.
let soundOn = true;
try { soundOn = localStorage.getItem('fieldglass.sound') !== 'off'; } catch {}
const musicLevel = () => (soundOn ? +ui.volMusic.value / 100 : 0);
function hearPrefs() {
  const label = soundOn ? 'Mute' : 'Unmute';
  for (const button of ui.speakers) {
    button.setAttribute('aria-pressed', !soundOn);
    button.setAttribute('aria-label', label);
    button.title = label + ' music and battle sound (M)';
  }
  if (!soundOn) { startMus?.silence(); mus?.silence(); }
  ui.soundOn.checked = soundOn;
  snd?.set(soundOn && +ui.volSound.value > 0, +ui.volSound.value / 100);
}
function setSound(on) { soundOn = on; try { localStorage.setItem('fieldglass.sound', on ? 'on' : 'off'); } catch {} if (on) snd?.start(); hearPrefs(); }
for (const button of ui.speakers) button.onclick = () => setSound(!soundOn);
ui.soundOn.addEventListener('change', () => setSound(ui.soundOn.checked));
ui.volSound.addEventListener('input', () => { if (+ui.volSound.value > 0 && !soundOn) { soundOn = true; try { localStorage.setItem('fieldglass.sound', 'on'); } catch {} } hearPrefs(); });
for (const ev of ['pointerdown', 'keydown']) addEventListener(ev, () => { snd?.resume(); mus?.unblock(); startMus?.unblock(); }, { capture: true });
addEventListener('fieldglass:cue', e => { if (!opening && playing && !quiet) snd?.cue(e.detail, { sx: w2sx, sy: w2sy, W, H }); });
hearPrefs();

// Phones are out of scope (ADR-0012), so a narrow window says so until Continue anyway, which the browser keeps. Read
// before loadBattle settles the hash, so a ,warp screenshot never shows it.
{
  const el = $('#phone');
  let dismissed = false;
  try { dismissed = localStorage.getItem('phone-banner') === 'dismissed'; } catch {}
  el.hidden = dismissed || innerWidth > 640 || /,warp\b/.test(location.hash);
  $('#phone-ok').onclick = () => { el.hidden = true; try { localStorage.setItem('phone-banner', 'dismissed'); } catch {} };
}

const nudge = () => Math.max(30, (B.endT - B.startT) / 240); // arrow keys: 30 s, or 1/240 of a long battle
function setPlaying(v) {
  playing = v; ui.play.textContent = v ? '❚❚' : '▶'; ui.play.setAttribute('aria-label', v ? 'Pause' : 'Play');
  if (!v) voice.audio.pause(); // the line waits where it stopped
  else if (voice.ev && !voice.audio.ended) voice.audio.play().catch(() => {}); // a seek stops the voice, so a line left is this chapter's, or one a joined chapter waits for
  else if (!timing && (t === B.startT || t === curEvent?.t)) speak(story()); // at a chapter's start, as a label click leaves it
}
function seek(v, chapter = false) {
  t = Math.max(B.startT, Math.min(B.endT, v));
  if (skin.plot) framing = {};
  smoke.length = 0; popN = 0; stopVoice(); heard.clear(); cuesAt = null;
  if (t < over) mus?.rewind();
  enterChapter(eventAt(B, t));
  // Choosing a closing note while paused leaves Play ready to read it. A scrub to
  // the end, on the other hand, still offers Replay.
  voice.pending = chapter && curEvent?.t === B.endT && !!curEvent.line && !voice.off;
  pace = speed;
}

ui.play.onclick = () => {
  snd?.start(); // browsers allow sound only after a gesture
  if (!playing) setDrawer(false);
  if (!playing && finished()) seek(B.startT);
  setPlaying(!playing);
};
ui.speed.onchange = () => { speed = +ui.speed.value; };
ui.scrub.oninput = () => { quiet = true; seek(+ui.scrub.value); };
const dialogOpen = () => !!document.querySelector('dialog[open]');
function toggleDialog(d) {
  if (d.open) return d.close();
  document.querySelector('dialog[open]')?.close();
  d.showModal();
}
function closeLayer() { // one layer a press, innermost first; a dialog closes itself
  if (dialogOpen()) return;
  if (!$('#updates').hidden) return $('#updates-close').click();
  if (immersive()) return setImmersive(false);
  if (!ui.settings.hidden) return setSettings(false);
  if (ui.top.classList.contains('open')) return setDrawer(false);
  if (selected) return select(null);
}
// Every key the page answers, in the order the shortcuts panel lists them. A key marked anywhere runs before a battle
// loads and inside a field; the rest wait for the battle and leave a field's own keys alone.
// A sheet can replace the description or drop the key from both the panel and the keyboard handler.
const SHORTCUTS = [
  { key: ' ', label: 'Space', does: 'Play or pause', run: e => { e.preventDefault(); ui.play.click(); } },
  { key: 'ArrowLeft', label: '←', does: 'Step back 30 seconds, or a 240th of a long battle', run: () => { quiet = true; seek(t - nudge()); } },
  { key: 'ArrowRight', label: '→', does: 'Step forward 30 seconds, or a 240th of a long battle', run: () => { quiet = true; seek(t + nudge()); } },
  { key: 'f', label: 'F', sheet: 'Follow the action on or off', does: 'Follow action on or off', run: () => ui.follow.click() },
  { key: 't', label: 'T', sheet: false, does: 'Time-lapse on or off', run: () => ui.lapse.click() },
  { key: 'c', label: 'C', sheet: false, does: 'Chapter titles on or off', run: () => ui.titles.click() },
  { key: 'm', label: 'M', does: 'Sound and music on or off', splash: true, run: e => { if (!e.repeat) setSound(!soundOn); } },
  { key: 's', label: 'S', does: 'Settings: open or close', run: () => dialogOpen() || setSettings(ui.settings.hidden) },
  { key: 'i', label: 'I', sheet: false, does: 'Immersive mode: the map takes the whole window, or back again', run: () => dialogOpen() || setImmersive(!immersive()) },
  { key: 'l', label: 'L', does: 'The Legend: what each symbol on the map means', run: () => toggleDialog(ui.legendDlg) },
  { key: 'k', label: 'K', does: 'These keyboard shortcuts', run: () => toggleDialog(ui.keysDlg) },
  { key: 'Escape', label: 'Esc', sheet: 'Close the top panel', does: 'Close the top panel, or leave immersive mode', run: closeLayer, anywhere: true },
];
let shortcuts = SHORTCUTS;
function setShortcuts(theme) {
  shortcuts = theme.plot ? SHORTCUTS.filter(s => s.sheet !== false) : SHORTCUTS;
  ui.keysList.innerHTML = shortcuts.map(s =>
    `<dt><kbd>${s.label}</kbd></dt><dd>${theme.plot ? (s.sheet ?? s.does) : s.does}</dd>`).join('');
}
ui.keysLabel.onclick = () => toggleDialog(ui.keysDlg);
ui.legendLabel.onclick = () => toggleDialog(ui.legendDlg);
addEventListener('keydown', e => {
  const s = shortcuts.find(s => s.key === (e.key.length === 1 ? e.key.toLowerCase() : e.key));
  if (skin?.plot && e.key === 'Escape' && ui.settings.contains(e.target)) {
    setSettings(false);
    ui.settingsBtn.focus();
    return;
  }
  const field = ['INPUT', 'SELECT'].includes(e.target.tagName);
  const followKey = skin?.plot && e.target === ui.follow && s?.key === 'f';
  if (!s || !s.anywhere && ((!B && !s.splash) || e.metaKey || e.ctrlKey || e.altKey || (field && !followKey) || (e.target.tagName === 'BUTTON' && e.code === 'Space'))) return;
  s.run(e);
});

function resize() {
  if (skin?.plot) framing = {};
  DPR = Math.min(2, devicePixelRatio || 1);
  W = innerWidth; H = innerHeight;
  canvas.width = W * DPR; canvas.height = H * DPR; rects = null;
  canvas.style.width = W + 'px'; canvas.style.height = H + 'px';
}
// Old-style figures differ in width, so the clock is held at the width of the widest time it can show; otherwise every tick nudges the scrubber.
function sizeClock() {
  let w = 0; ui.clock.style.width = '';
  for (let d = B.startT; d < B.endT + 86400; d += 86400) for (const h of [0, 10, 12, 15, 20, 22]) { // each day of the battle, round the clock
    showClock(d - mod(d, 86400) + h * 3600 + 3480);
    w = Math.max(w, ui.clock.offsetWidth);
  }
  ui.clock.style.width = `${w + 4}px`;
}
addEventListener('resize', () => { resize(); if (opening?.cover) startOpening(true); else if (opening) endOpening(); if (B) { clampCam(); sizeClock(); } if (selected) fillCard(selected); });
new ResizeObserver(() => B && layoutTrack()).observe(ui.track);
resize();

function currentMood() {
  if (voice.off) return null;
  const mood = musicMood(B, t, { opening: !!opening && !opening.cover, cover: !!opening?.cover, playing, fighting: fightingNow(B, t), over });
  return skin.briefing && !opening && mood !== 'aftermath' ? null : mood;
}
function frame(now) {
  const dt = Math.min(0.1, (now - last) / 1000);
  last = now;
  if (B) {
    const scrubbed = quiet; // read before updateHud clears it: a jump of the clock is silent until play goes on
    step(dt); if (!draw3d(dt)) draw();
    pointOut();
    updateHud(dt);
    snd?.frame(!opening && playing && !scrubbed ? 'play' : 'still', t, B.units, { sx: w2sx, sy: w2sy, W, H, clock: airClock }, dt);
    if (snd && !opening && playing && !scrubbed) hearCues(cuesAt);
    cuesAt = !opening && playing && !scrubbed ? t : null;
    if (mus) { // the approach, the battle piece under the fighting, the aftermath once it is over; always under the narrator (music.js)
      const score = calm(currentMood(), dt);
      mus.frame(score, gainOf(score, musicLevel(), speaking()), dt);
    }
  }
  if (startMus) { // the start screen's march for the war on show, faded out once a battle opens
    const on = !ui.splash.hidden && !voice.off;
    startMus.frame(on ? splashWar : null, gainOf(on ? 'start' : null, musicLevel(), false), dt);
  }
  requestAnimationFrame(frame);
}

for (const s of SPEEDS) ui.speed.add(new Option(`${s}×`, s));
const list = (await (await fetch('battles/index.json')).json()).sort((a, b) => a.date.localeCompare(b.date));
const named = () => location.hash.slice(1).split(/[@,]/)[0]; // a battle, a war (#ww2) or nothing (the Revolution)
// Capture the chapter on screen at the click. A joined line may still be speaking while the map moves on.
const resume = watchUpdates(() => {
  const ev = shownEvent ?? story();
  if (!ev || opening?.cover) return null;
  return { id: B.id, title: ev.title, t: ev.t, playing };
});
if (list.some(b => b.id === named())) await loadBattle(named());
else {
  musicLib?.then(lib => { startMus = musicFor(startPieces(lib, WARS)); });
  showSplash(list, WARS.some(w => w.id === named()) ? named() : WARS[0].id, async id => {
    ui.splash.hidden = true;
    await loadBattle(id); startOpening(); // loadBattle puts the battle in the hash
  }, war => { splashWar = war; });
}
// The battles and the war lists are hashes of one page, so All battles, Back and Forward change only the hash: load what it names.
addEventListener('hashchange', () => { if (named() !== B?.id) location.reload(); });
ui.home.onclick = () => { location.hash = WARS.find(w => w.war === list.find(e => e.id === B.id).war).id; };
requestAnimationFrame(frame);
if (navigator.webdriver) window.fg = { // journeys only: read the camera, the clock, the clear rect and the unit on the card, and hold the opening at a moment for a frame
  state: () => ({ cam: { ...cam }, t, playing, voice: voice.ev ? B.events.indexOf(voice.ev) : null, queued: voice.queue.map(ev => B.events.indexOf(ev)), pace, speed, speaking: speaking(), at: voice.audio.currentTime, follow: ui.follow.checked, clear: { ...safeRect() }, selected: selected?.id ?? null, linked, arrow: arrowAt, card: cardRing && { ring: { ...cardRing }, side: cardSide }, opening: opening && { e: opening.e, wide: opening.wide, target: opening.target, cover: opening.cover } }),
  hold: e => { if (opening) opening.hold = opening.e = e; },
  rings: () => B.units.filter(u => u.pose && u.screen).map(u => { const s = seenBody(u); return s && { id: u.id, ...ringOf(s), tag: u.tag }; }).filter(Boolean), // every unit's ring on the window, for the card's journey (ADR-0041)
  three: () => ({ tilt: tilt3, built: !!v3, level: v3 ? v3.level : null, on: ui.map3d.classList.contains('on'), cam: v3?.cam ? { ...v3.cam } : null, angle: v3 ? v3.angle : null, keep: v3 ? v3.keep : null }), // immersive mode in 3D (ADR-0028), the camera it shows (ADR-0030), its tilt in degrees (ADR-0036) and the side of the square it keeps to, the map or its band (ADR-0037)
  ground: (mx, my) => (v3 ? v3.ground(mx, my) : null), // the map under a point of the window in the tilted view, in metres
  at: id => { const u = B.units.find(u => u.id === id); return u?.pose && v3 ? v3.project(u.pose.x, u.pose.y) : null; }, // where a unit stands in the tilted view
  sound: () => snd?.debug() ?? null,
  music: () => mus && { ...mus.debug(), mood: currentMood(), over },
  startMusic: () => startMus && { ...startMus.debug(), war: splashWar },
  air: s => { airClock = s; }, // put the aircraft of an air strike or a drop at a moment of their pass, for a still
  record: secs => new Promise(done => { // the mix for `secs` seconds, as base64 webm
    const rec = new MediaRecorder(snd.stream(), { mimeType: 'audio/webm;codecs=opus', audioBitsPerSecond: 256000 }), parts = [];
    rec.ondataavailable = e => parts.push(e.data);
    rec.onstop = async () => { const b = new Uint8Array(await new Blob(parts).arrayBuffer()); let s = ''; for (let i = 0; i < b.length; i += 32768) s += String.fromCharCode(...b.subarray(i, i + 32768)); done(btoa(s)); };
    rec.start(); setTimeout(() => rec.stop(), secs * 1000);
  }),
};
