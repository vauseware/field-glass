import { ringOf, cardSpot, leader, STATE_TEXT, MONTHS, normalizeBattle, resumeTime, unitAt, eventAt, easeCam, advance, defaultSpeed, parseTime, mod, clockParts,
  captionPage, paginate, pageTimes, nearest, storyLinks, linkTarget, chapterBox, chapterClock, soundFrame } from './sim.js';
import { themeFor } from './themes.js';
import { setupReports } from './reports.js';
import { watchUpdates } from './updates.js';
import { openExternalInNewTab } from './links.js';
import { WARS, showSplash } from './splash.js';
import { canvas as newCanvas } from './themes/paint.js';
import { ERAS, soundFor, library, credits } from './sound.js';
import { musicFor, musicLibrary, piecesFor, startPieces, mood as musicMood, calmer, gainOf, aftermathAt, fightingNow } from './music.js';

const $ = s => document.querySelector(s);
// Keep the notice up when a phone turns sideways.
const tooSmall = matchMedia('(max-width: 640px), (pointer: coarse) and (max-height: 500px)');
const notice = $('#phone');
notice.oncancel = e => e.preventDefault();
notice.onkeydown = e => e.stopPropagation();
const noticeStatus = notice.querySelector('[role=status]'), copyField = notice.querySelector('input');
const shareLink = $('#share-link');
shareLink.hidden = typeof navigator.share !== 'function';
shareLink.onclick = async () => {
  noticeStatus.textContent = '';
  copyField.hidden = true;
  try {
    await navigator.share({ title: 'Field Glass', url: location.href });
  } catch (error) {
    if (error.name !== 'AbortError') noticeStatus.textContent = 'Sharing failed. Use Copy link instead.';
  }
};
$('#copy-link').onclick = async () => {
  const url = location.href;
  try {
    await navigator.clipboard.writeText(url);
    copyField.hidden = true;
    noticeStatus.textContent = 'Link copied.';
  } catch {
    noticeStatus.textContent = 'Select and copy the link below.';
    copyField.value = url;
    copyField.hidden = false;
    copyField.focus();
    copyField.select();
  }
};
function fitNotice() {
  if (tooSmall.matches) {
    noticeStatus.textContent = '';
    copyField.hidden = true;
    notice.showModal();
  } else {
    notice.close();
  }
}
tooSmall.addEventListener('change', fitNotice);
if (tooSmall.matches) {
  fitNotice();
  await new Promise(resolve => tooSmall.addEventListener('change', resolve, { once:true }));
}
openExternalInNewTab();
const canvas = $('#map');
const ctx = canvas.getContext('2d');
const ui = { play: $('#play'), scrub: $('#scrub'), clock: $('#clock'), follow: $('#follow'), bar: $('#bar'),
  top: $('#top'), title: $('#title'), sub: $('#sub'), legend: $('#legend'), caption: $('#caption'), capTitle: $('#cap-title'), capText: $('#cap-text'), capWhen: $('#cap-when'),
  hover: $('#hover'), sources: $('#sources'), srcBtn: $('#src-btn'), srcList: $('#src-list'),
  marks: $('#marks'), splash: $('#splash'), home: $('#home'), legendDlg: $('#legend-dlg'), legendList: $('#legend-list'),
  outcome: $('#outcome'), outResult: $('#out-result'), outBody: $('#out-body'),
  card: $('#card'), cardSwatch: $('#card-swatch'), cardTitle: $('#card-title'), cardKind: $('#card-kind'), cardClose: $('#card-close'),
  cardDetails: $('#card-details'), cardName: $('#card-name'), cardCmd: $('#card-cmd'), cardCmdLabel: $('#card-cmd-label'), cardSide: $('#card-side'),
  cardStrength: $('#card-strength'), cardState: $('#card-state'),
  kicker: $('#kicker'), hours: $('#hours'), loading: $('#loading'),
  opening: $('#opening'), opName: $('#op-name'), opDate: $('#op-date'),
  clockBox: $('#clock-box'), speedBox: $('#clock-box .speed'), infoBtn: $('#info-btn'), topClose: $('#top-close'), chCount: $('#ch-count'), chList: $('#chapter-list'),
  capPips: $('#cap-pips'), track: $('#track'), tickTip: $('#tick-tip'), settingsBtn: $('#settings-btn'), fullscreenBtn: $('#fullscreen-btn'),
  settings: $('#settings'),
  keysDlg: $('#keys-dlg'), keysList: $('#keys-list'), keysLabel: $('#keys-label'), legendLabel: $('#legend-label'), narrationVol: $('#vol-narration'), volMusic: $('#vol-music'),
  speakers: document.querySelectorAll('.speaker'), volSound: $('#vol-sound'), srcSounds: $('#src-sounds'), srcSoundList: $('#src-sound-list') };

let B = null, skin = null, sheet = null, buildMs = 0; // the battle, its sheet (themes.js), what the sheet built for it and how long that took
let t = 0, playing = false, speed = 10, curEvent = null, shownEvent = null;
// The chapter the story is on. The time before the first chapter is that chapter's (sim.js chapterSeconds): its line is
// read and its caption shown from the end of the opening shot, so the shot lands on the frame Follow keeps.
const story = () => curEvent ?? B?.events[0] ?? null;
let cam = { x: 0, y: 0, zoom: 0.5 }, framing = {}; // framing: the chapter Follow frames, its box and the camera's speed between frames
let timing = null, pace = 10, cuesAt = null; // chapter clock, current rate and the last time checked for sound cues
let quiet = false; // the scrubber or an arrow key moved the clock since the last frame: battle sound waits for play to go on
let W = 0, H = 0, DPR = 1, last = performance.now();
let mouse = null, selected = null, cardAt = null, cardSwap = 0; // cardAt: the card's eased screen position
let opening = null; // the opening shot while it runs, { e, wide, target, beats, hold, cover }
let snd = null; // the battle's sound (sound.js), silent until the first Play
let mus = null, over = Infinity, calm = calmer(); // the battle's music, the battle time the aftermath begins (music.js aftermathAt), and the hold on its battle piece
let startMus = null, splashWar = null; // the start screen's marches, and the war it shows
const musicLib = musicLibrary(); // the manifest only; the pieces load on the first frame that wants them
const still = () => matchMedia('(prefers-reduced-motion: reduce)').matches;

// ---------- loading ----------

function loadFailed(error) {
  ui.loading.querySelector('p').textContent = 'Could not load Field Glass. Reload to try again.';
  $('#report-error').hidden = false;
  throw error;
}

let loadingId;
async function loadBattle(id) {
  loadingId = id;
  ui.loading.querySelector('p').textContent = 'Drawing the map…';
  ui.loading.hidden = false;
  const war = list.find(e => e.id === id)?.war, era = ERAS[war];
  const [raw, terrain, spoken, music, lib] = await Promise.all([
    fetch(`battles/${id}/battle.json`).then(r => r.json()),
    fetch(`battles/${id}/terrain.json`).then(r => r.json()),
    fetch(`battles/${id}/audio/manifest.json`).then(r => (r.ok ? r.json() : null)).catch(() => null), // a battle not yet narrated has none
    musicLib,
    library(era), // the sound manifests only; the takes load on the first Play
  ]);
  raw.events?.forEach((e, i) => { e.line = spoken?.chapters[i]; }); // the manifest lists chapters in battle.json's order
  const b = normalizeBattle(raw), theme = themeFor(b, new URLSearchParams(location.search).get('study'));
  document.body.classList.add(`theme-${theme.id}`); // the page wears the sheet's chrome (index.html)
  theme.prepare(ui, b, showRow);
  await new Promise(r => { requestAnimationFrame(() => setTimeout(r)); setTimeout(r, 100); }); // let it paint; a hidden tab has no frames
  const t0 = performance.now();
  sheet = theme.build(b, terrain, DPR); skin = theme;
  buildMs = performance.now() - t0;
  B = b;
  stopVoice();
  curEvent = shownEvent = null; select(null);
  speed = defaultSpeed(b);
  ui.scrub.min = b.startT; ui.scrub.max = b.endT;
  storyCut = storyLinks(b);
  buildChapters(b); buildLegend(b); layoutTrack();
  ui.title.textContent = b.name; ui.kicker.textContent = skin.kicker;
  ui.sub.textContent = `${b.place} · ${b.dateText ?? b.date}`;
  ui.legend.innerHTML = Object.values(b.sides).map(s => `<span><i style="background:${s.color}"></i>${s.name}</span>`).join('');
  const o = b.outcome;
  ui.outcome.hidden = !o;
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
  mus?.close(); mus = musicFor(piecesFor(music, b.id)); over = aftermathAt(b); calm = calmer();
  if (new URLSearchParams(location.search).has('mixer')) snd.mixer(document.body); // the layer faders, to set the mix by ear
  const credit = credits(lib, era, b, skin.briefing);
  ui.srcSounds.hidden = !credit.length;
  ui.srcSoundList.replaceChildren(...credit.map(m => { // manifest text, so as text, never markup
    const li = document.createElement('li'), a = document.createElement(m.source ? 'a' : 'span');
    a.textContent = m.title;
    if (m.source) a.href = m.source;
    const terms = m.licence === 'own' ? 'made for Field Glass' : m.licence.replace(/^CC-BY-SA-/, 'CC BY-SA ').replace(/^CC-BY-/, 'CC BY ');
    li.append(a, ` by ${m.author}, ${terms}${m.equipment ? `: ${m.equipment}${m.standIn ? ' (stand-in)' : ''}` : ''}.`);
    return li;
  }));
  const v = b.view ?? { x: 0, y: 0, width: b.extent };
  cam = { x: v.x, y: v.y, zoom: Math.min(W, H) / v.width }; framing = {};
  ui.follow.checked = true;
  clampCam();
  const [link, , at, play, pickId, warp, legend, outcome, shotOpening, bench] = location.hash.match(/^#([^@,]*)(?:@([^,]+))?(,play)?(?:,select=([^,]+))?(,warp)?(,legend)?(,outcome)?(,opening)?(,bench)?$/) ?? [];
  voice.off = !!warp;
  const saved = resume?.id === id ? resume : null;
  const run = saved ? saved.playing : !!play;
  seek(saved ? resumeTime(b, saved) : at ? parseTime(at) : b.startT, !!saved || !!at);
  if (saved?.playing) snd?.start();
  setPlaying(run); setDrawer(!run || !!outcome, !!outcome);
  if (!saved && link === `#${id}`) startOpening(true); // a bare link waits on the cover; any time or flag goes straight to the battle
  if (legend) ui.legendDlg.showModal(); // screenshots
  if (pickId) select(b.units.find(u => u.id === pickId) ?? null); // screenshots: the card open on this unit
  document.body.classList.toggle('nofade', !!warp); // screenshots: skip the caption and card fades
  if (warp) { // five seconds of frames for screenshots, with the card beside its unit
    await document.fonts.ready; clear = null; capWeights = null;
    step(0); updateHud();
    for (let i = 0; i < 300; i++) step(1 / 60);
    draw(); updateHud(); draw(); pointOut(); // twice, so the arrow and the card's leader line stand where the card does
  }
  if (shotOpening) { // screenshots: the opening held at its title
    await document.fonts.ready; clear = null; capWeights = null;
    startOpening(); opening.e = opening.hold = opening.beats.titleIn + opening.beats.titleInFor; step(0); draw();
  }
  if (bench) (await import('./tools/bench.js')).bench(skin.design, ctx, draw, buildMs); // per-frame draw cost; tools/bench.sh
  location.hash = id;
  requestAnimationFrame(() => { ui.loading.hidden = true; });
}

// ---------- camera ----------

const w2sx = x => (x - cam.x) * cam.zoom + W / 2;
const w2sy = y => (cam.y - y) * cam.zoom + H / 2;

// The clear rect {l, t, r, b}: the window right of the margin and above the bar, where the map shows. Measured only when
// a panel or the window changes.
let clear = null;
function safeRect() {
  if (!clear) {
    const l = ui.top.offsetWidth, bar = ui.bar.getBoundingClientRect().top;
    V.avoid = [{ l: 0, t: 0, r: l, b: bar }]; // the margin, for the card and the arrow
    clear = { l, t: 0, r: W, b: bar, bar };
  }
  return clear;
}
// A panel that changes size moves the clear rect; a caption that changes width re-pages.
let capWidth = 0;
const panelSizes = new ResizeObserver(es => {
  clear = null;
  for (const e of es) if (e.target === ui.caption && e.contentRect.width !== capWidth) { capWidth = e.contentRect.width; capWeights = null; }
});
for (const el of [ui.top, ui.caption, ui.bar]) panelSizes.observe(el);
document.fonts.addEventListener('loadingdone', () => { clear = null; capWeights = null; }); // a face that arrives late rewraps the story

const boundedZoom = requested => skin.zoom(B, safeRect(), requested);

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
}

// The unit whose sign is under a screen point, within a few pixels; the smallest wins where signs overlap.
function pick(mx, my) {
  let best = null, bd = 8, ba = Infinity;
  for (const u of B.units) {
    const s = u.screen;
    if (!u.pose || !s) continue;
    if (u.callout && Math.abs(mx - u.callout.x) <= 15 && Math.abs(my - u.callout.y) <= 11) return u;
    const X = mx - s.x, Y = my - s.y, c = Math.cos(s.a), n = Math.sin(s.a);
    const lx = X * c + Y * n, ly = -X * n + Y * c; // into the body's frame: front edge at y = -2, ranks behind it
    const d = Math.hypot(Math.max(0, Math.abs(lx) - s.w / 2), Math.max(0, -2 - ly, ly - s.h - 1)), area = s.w * s.h;
    if (d < bd || (d === bd && area < ba)) { best = u; bd = d; ba = area; }
  }
  if (bd === 0) return best;
  return B.units.find(u => u.pose && u.tag && mx >= u.tag[0] && mx <= u.tag[2] && my >= u.tag[1] && my <= u.tag[3]) ?? best;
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
    cam.x -= (e.clientX - px) / cam.zoom; cam.y += (e.clientY - py) / cam.zoom;
    clampCam(); userMoved();
  } else if (ptrs.size === 2) {
    const [a, b] = [...ptrs.values()], d = Math.hypot(a.x - b.x, a.y - b.y);
    if (pinch) zoomAt((a.x + b.x) / 2, (a.y + b.y) / 2, d / pinch);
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
  zoomAt(e.clientX, e.clientY, Math.exp(-Math.max(-250, Math.min(250, e.deltaY)) * 0.0012)); // a fast spin takes smaller steps
  userMoved();
}, { passive: false });

// ---------- the clock ----------

function enterChapter(ev) {
  curEvent = ev;
  if (linked) select(null);
  speed = story()?.speed ?? defaultSpeed(B);
}
function finished() {
  return t >= B.endT && !voice.pending && (!voice.ev || voice.audio.ended) && (!timing || timing.elapsed >= timing.duration);
}

// Advance the clock, the camera and the unit poses by dt real seconds. Drawing reads the results.
function step(dt) {
  if (opening) return stepOpening(dt);
  if (playing) {
    const ev = story(), next = B.events[B.events.indexOf(ev) + 1];
    const readingHere = voice.ev === ev && !voice.audio.ended;
    // A scrub, a failed audio request or a missing recording leaves a silent stretch.
    // Keep it moving under the same limits until the next line.
    if (!timing && ev && !voice.off && t < B.endT) {
      timing = { ev, elapsed: 0, silent: true, ...chapterClock(B, B.events.indexOf(ev), 0, t) };
    }
    if (timing && timing.ev === ev) {
      // The recording is the clock, even when a frame is late or the audio is buffering.
      // Count wall time only in the gap, or when playing with narration muted.
      if (readingHere) timing.elapsed = Math.min(voice.audio.currentTime, ev.line.seconds);
      else {
        if (voice.ev === ev && voice.audio.ended) timing.elapsed = Math.max(timing.elapsed, ev.line.seconds);
        timing.elapsed += dt;
      }
      const [at, rate] = timing.at(timing.elapsed);
      // The manifest rounds to hundredths. Wait for the media element to finish even
      // if its last sample falls just beyond a joined chapter's scheduled boundary.
      if (!readingHere || at < (next?.t ?? B.endT)) {
        t = cuesAt != null && !speaking() ? soundFrame(ev, t, at, heard) : at;
      }
      pace = rate;
    } else { // no line's clock to keep to (a ,warp screenshot): the chapter's speed, hurrying through the quiet stretches
      timing = null;
      const [at, lapse] = advance(B, t, dt, speed, true);
      const boundary = next?.t ?? B.endT;
      const hold = reading() && at >= boundary && !next?.joined;
      if (!hold) t = Math.min(at, boundary);
      pace = hold ? 0 : lapse ? B.lapse : speed;
    }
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
  for (const u of B.units) u.pose = unitAt(u, t);
}

// ---------- the opening ----------

// The battle's name over its date in the margin, beside the whole map; then the map cuts to the first chapter's frame
// and the clock starts. Beats in real seconds: the title fades in at `titleIn` and out at `titleOut`, the map cuts at
// `cut`, the panels come back at `pageIn` and the clock starts at `end`.
const BEATS = {
  sheet: { titleIn: 0, titleInFor: 1, titleOut: 2.5, titleOutFor: 0.8, cut: 3.3, pageIn: 3.3, end: 3.8 },
  still: { titleIn: 1, titleInFor: 0.4, titleOut: 3.6, titleOutFor: 0.4, cut: 4, pageIn: 4, end: 4 }, // under reduced motion
};
const ramp = x => Math.min(1, Math.max(0, x));

// The target is where Follow settles for the first chapter, worked out now against the panels play will show.
// A bare link opens on the cover: the opening held at its title over the whole map, still and silent, with "Begin
// replay", since browsers allow sound only after a click or a key. That input runs the opening on from its title.
function startOpening(cover = false) {
  const from = opening?.e ?? 0; opening = null; // from the cover, on from where it holds
  setDrawer(false); // first, so the landing is worked out against the closed drawer as play shows it
  step(0); updateHud(0);
  const beats = BEATS[still() ? 'still' : 'sheet'];
  opening = { e: from, wide: skin.fit(B, safeRect(), W, H), target: { ...cam }, beats, cover };
  ui.opName.textContent = B.name; ui.opDate.textContent = B.dateText ?? B.date;
  ui.opening.hidden = false; document.body.classList.add('opening'); document.body.classList.toggle('cover', cover);
  if (cover) opening.e = opening.hold = beats.titleIn + beats.titleInFor;
  else { snd?.start(); setPlaying(true); }
  stepOpening(0);
}
function stepOpening(dt) {
  const o = opening, b = o.beats;
  o.e = Math.min(o.hold ?? Infinity, o.e + dt);
  if (o.e >= b.end) return endOpening();
  cam = { ...(o.e >= b.cut ? o.target : o.wide) };
  ui.opening.style.opacity = Math.min(ramp((o.e - b.titleIn) / b.titleInFor), 1 - ramp((o.e - b.titleOut) / b.titleOutFor)).toFixed(3);
  document.body.classList.toggle('opening', o.e < b.pageIn);
}
// Any input ends it at once: the camera cuts to its target, the page comes back, and the input then does what it does.
function endOpening() {
  cam = { ...opening.target }; framing.v = null; opening = null;
  ui.opening.hidden = true; document.body.classList.remove('opening');
  if (playing) speak(story());
}

// ---------- narration ----------

// One recording per chapter. The map can enter a joined chapter while the line before it is still read.
// Its words wait in the queue until that line ends.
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
  timing = { ev, elapsed: 0, ...chapterClock(B, B.events.indexOf(ev), ev.line, t) };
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

// The frame: the sheet draws all of it (themes/situation.js plot). V is what it draws from: the battle, what the sheet
// built, the clock, the window, the scale and the screen place of a world point, the clear rect and the margin.
const V = { clock: 0, seek: 0, B: null, sheet: null, t: 0, W: 0, H: 0, z: 1, sx: w2sx, sy: w2sy, safe: null, avoid: [] };
function draw() {
  ctx.setTransform(DPR, 0, 0, DPR, 0, 0);
  const half = B.extent / 2, r = { l: w2sx(-half), t: w2sy(half), r: w2sx(half), b: w2sy(-half) };
  Object.assign(V, { B, sheet, t, W, H, z: cam.zoom, safe: safeRect(),
    paused: !playing && !opening, mouse: !opening ? mouse : null });
  skin.plot(ctx, V, r, selected, voice.ev, voice.audio.currentTime);
}

// The leader from the ring to the card, while both show: a line in the sheet's halo and ink from the ring's edge to
// the card's nearest point, with a dot where it leaves the ring. It is a mark on the window, drawn over the sheet.
function drawLeader() {
  const c = cardRing && !arrowAt && ui.card.classList.contains('show') && ui.card.checkVisibility({ visibilityProperty: true }) && ui.card.getBoundingClientRect();
  if (!c) return;
  const ring = { ...cardRing, r: cardRing.r * 1.04 + 2 }, { from, to, len } = leader(ring, c.left, c.top, c.width, c.height);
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
// While the unit on the card is off the window or under the margin, a small arrow points to it, in the ring's colours.
// It sits M px inside the window's edge, on the line from the clear rect's centre to the unit at (x, y), or at the clear
// rect's edge when that spot is under the margin. The card waits at the clear rect's edge, so an arrow that would fall
// under it slides along its edge to just past it. Returns where the arrow is, or null for none.
function drawArrow(x, y) {
  const S = safeRect(), M = 26, [halo, line] = skin.ring; // safeRect first: it measures V.avoid
  const under = (px, py, m = 0) => V.avoid.some(r => px >= r.l - m && px <= r.r + m && py >= r.t - m && py <= r.b + m);
  if (x >= 0 && x <= W && y >= 0 && y <= H && !under(x, y)) return null; // in sight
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
  ctx.lineJoin = 'round';
  ctx.lineWidth = 5; ctx.strokeStyle = halo; ctx.stroke();
  ctx.fillStyle = line; ctx.fill();
  ctx.restore();
  return [ax, ay];
}
let arrowAt = null; // where the arrow is, for journeys
function pointOut() {
  const p = selected?.pose;
  arrowAt = p ? drawArrow(w2sx(p.x), w2sy(p.y)) : null;
  drawLeader();
}

// ---------- the timeline and legend ----------

// A tick a chapter above the groove (CSS places them by --f) and a row a chapter in the drawer's list, under day headings
// when the battle runs over more than one day. A row's click jumps there and turns Follow back on; the drawer stays open.
let tickXs = []; // each tick's screen x, for the tip; measured when the track changes size
const frac = t => Math.min(1, Math.max(0, (t - B.startT) / (B.endT - B.startT)));
const dayOf = t => { const { day, month } = clockParts(t); return day == null ? '' : `${day} ${MONTHS[month]}`; };
function buildChapters(b) {
  const multi = new Set(b.events.map(ev => dayOf(ev.t))).size > 1, rows = [];
  let day = null;
  rowLinks.length = 0;
  for (const ev of b.events) {
    if (multi && dayOf(ev.t) !== day) rows.push(Object.assign(document.createElement('h3'), { className: 'day', textContent: (day = dayOf(ev.t)) }));
    const row = document.createElement('div'), go = document.createElement('button'), when = document.createElement('span'), story = document.createElement('p');
    row.className = 'ch'; when.className = 'time'; when.textContent = skin.time(ev.t); story.append(...storyNodes(ev.text, rowLinks));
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
  ui.chCount.innerHTML = i < 0 ? `${n} chapters` : `Chapter <em>${i + 1} of ${n}</em>`;
  if (i >= 0) ui.chCount.style.setProperty('--read-pct', ((i + 1) / n * 100) + '%');
  if (ui.top.classList.contains('open')) showRow();
}
// The current row near the top of the list, under the row before it where both fit.
function showRow() {
  const r = ui.chList.querySelector('.ch.on'), L = ui.chList, head = L.querySelector('.day')?.offsetHeight ?? 0;
  if (!r || L.hidden) return;
  const prev = r.previousElementSibling;
  const room = L.clientHeight - head - r.offsetHeight;
  const top = prev?.classList.contains('ch') && room > prev.offsetHeight + 32 ? prev.offsetTop : r.offsetTop;
  L.scrollTop = Math.max(0, top - head);
}
function layoutTrack() {
  const r = ui.scrub.getBoundingClientRect(), th = parseFloat(getComputedStyle(ui.track).getPropertyValue('--thumb'));
  tickXs = B.events.map(ev => r.left + th / 2 + frac(ev.t) * (r.width - th));
  layoutHours(r.width - th, B.endT - B.startT);
}
// The pointer over the scrubber names the nearest chapter within 12 px. Hover only: a click seeks as it always has.
ui.scrub.addEventListener('pointermove', e => {
  const i = nearest(tickXs, e.clientX, 12), tip = ui.tickTip;
  if (i < 0) { tip.hidden = true; return; }
  if (!tip.hidden && tip.dataset.i === String(i)) return;
  const ev = B.events[i], day = new Set(B.events.map(e => dayOf(e.t))).size > 1 ? `${dayOf(ev.t)}, ` : '';
  const when = document.createElement('small'); when.textContent = day + skin.time(ev.t);
  tip.replaceChildren(ev.title, when); tip.dataset.i = i; tip.hidden = false;
  tip.style.left = `${tickXs[i]}px`; tip.style.setProperty('--f', frac(ev.t).toFixed(4));
});
ui.scrub.addEventListener('pointerleave', () => { ui.tickTip.hidden = true; });

// The scale of hours under the scrubber: a name every 70 px or so, on a round number of hours (or days).
function layoutHours(tw, dur) {
  ui.hours.replaceChildren();
  const unit = [900, 1800, 3600, 7200, 10800, 21600, 43200, 86400, 172800, 604800].find(u => (tw * u) / dur >= 40) ?? 604800;
  const seg = (tw * unit) / dur, first = Math.ceil(B.startT / unit) * unit;
  let named = unit * Math.ceil(70 / seg);
  if (named < 3600) named = 3600; else if (named < 86400) named = Math.ceil(named / 3600) * 3600;
  for (let tb = first; tb <= B.endT; tb += unit) {
    if (mod(tb, named)) continue;
    const el = document.createElement('span');
    el.textContent = skin.hours(tb); el.style.left = `${((tb - B.startT) / dur) * tw}px`;
    ui.hours.append(el);
  }
}

// A 64 × 28 swatch drawn by the sheet on its own ground, at twice the pixels for sharp screens.
function swatch(draw) {
  const c = newCanvas(128, 56), g = c.getContext('2d');
  c.style.width = '64px'; c.style.height = '28px';
  g.scale(2, 2); g.fillStyle = skin.paper; g.fillRect(0, 0, 64, 28);
  draw(g);
  return c;
}

// The Legend: the sheet's own rows for this battle, a swatch and its words each.
function buildLegend(b) {
  ui.legendList.replaceChildren(...skin.key(b).flatMap(([draw, text]) => {
    const mark = document.createElement('div'), words = document.createElement('div');
    mark.append(swatch(draw)); words.textContent = text;
    return [mark, words];
  }));
}

// ---------- hud and controls ----------

let clockShown = '';
function showClock(at) {
  const s = skin.clock(at, B);
  if (s !== clockShown) ui.clock.innerHTML = clockShown = s;
}
function updateHud(dt) {
  skin.rate(playing || timing ? pace : speed, playing);
  showClock(t);
  ui.scrub.value = t; ui.scrub.style.setProperty('--p', `${frac(t) * 100}%`);
  // The caption follows the voice: a joined chapter is announced when its line starts. The map does not wait.
  const ev = voice.ev && !voice.audio.ended ? voice.ev : story(), turned = ev !== shownEvent;
  if (turned) {
    shownEvent = ev;
    ui.capTitle.textContent = ev?.title ?? '';
    ui.capWhen.textContent = ev ? skin.when(ev, B) : '';
    ui.caption.classList.toggle('show', !!ev); capWeights = null;
    markOn(ev);
  }
  if (!capWeights) pageCaption(ev);
  if (ev) turnPage(voice.ev === ev || (timing?.ev === ev && !timing.silent) ? voicePage() : captionPage(B, ev, t, capWeights));
  const complete = !playing && finished();
  if (document.body.classList.contains('complete') !== complete) {
    document.body.classList.toggle('complete', complete);
    ui.play.setAttribute('aria-label', complete ? 'Replay' : playing ? 'Pause' : 'Play');
  }
  linkStates(capLinks); linkStates(rowLinks);
  quiet = false;
  const under = mouse && !ptrs.size ? pick(mouse[0], mouse[1]) : null, best = under !== selected && under;
  if (canvas.style.cursor !== (under ? 'pointer' : '')) canvas.style.cursor = under ? 'pointer' : '';
  ui.hover.hidden = !best;
  if (best) { // tooltip beside the cursor, flipped to the left near the right edge and above the pointer low on the window
    const gap = B.units.some(u => u.callout && Math.hypot(u.callout.x - mouse[0], u.callout.y - mouse[1]) < 94) ? 96 : 20;
    ui.hover.style.left = mouse[0] + gap + 340 > W ? `${mouse[0] - gap - 340}px` : `${mouse[0] + gap}px`;
    const above = mouse[1] > H * .52;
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
    const label = skin.cardMark(ui.cardSwatch, B.sides[u.side].color, u, cardState);
    ui.cardKind.textContent = label ?? u.type.replace('_', ' ');
  }
}
function fillCard(u) {
  ui.cardTitle.textContent = u.short || u.name;
  ui.cardName.textContent = u.name;
  ui.cardName.hidden = ui.cardTitle.textContent === u.name;
  ui.cardCmd.textContent = u.commander ?? '';
  ui.cardCmd.hidden = ui.cardCmdLabel.hidden = !u.commander;
  ui.cardSide.textContent = B.sides[u.side].name;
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
// change only how the same moment is seen keep it too: Settings and its button, and full screen.
const keepsCard = () => [$('#report'), $('#report-open'), ui.infoBtn, ui.card, ui.settings, ui.settingsBtn, ui.fullscreenBtn];
addEventListener('pointerdown', e => {
  if (selected && e.isPrimary && e.target !== canvas && !keepsCard().some(el => el.contains(e.target)) && !e.target.closest?.('.unit-link')) select(null);
}, { capture: true });

// The card stands off its unit on a leader line, on whichever of eight sides covers least of the unit, the units near
// it, their names and the action, inside the clear rect, and eases after it (sim.js cardSpot, ADR-0041).
const BUSY = new Set(['firing', 'skirmish', 'charge', 'rout', 'retreat']);
function keepOff(u) { // what the card should not cover, beside its own unit: every other unit and its name, and the chapter's spot
  const out = [], ev = curEvent;
  for (const o of B.units) {
    if (o === u || !o.pose || !o.screen) continue;
    const r = ringOf(o.screen), w = (o.pose.moving || BUSY.has(o.pose.state) ? 14 : 7); // the action costs twice what a quiet unit does
    out.push({ l: r.x - r.r, t: r.y - r.r, r: r.x + r.r, b: r.y + r.r, w });
    if (o.callout) {
      const { x, y } = o.callout;
      out.push({ l: x - 16, t: y - 13, r: x + 16, b: y + 13, w });
    }
    if (o.tag) out.push({ l: o.tag[0], t: o.tag[1], r: o.tag[2], b: o.tag[3], w: 4 });
  }
  if (ev?.at) {
    const x = w2sx(ev.at[0]), y = w2sy(ev.at[1]);
    out.push({ l: x - 50, t: y - 50, r: x + 50, b: y + 50, w: 3 });
  }
  if (u.tag) out.push({ l: u.tag[0], t: u.tag[1], r: u.tag[2], b: u.tag[3], w: 20 }); // its own name too
  return out;
}
let cardRing = null; // the ring the card stands off, on the window, for the leader line
function placeCard(dt) {
  const u = selected;
  cardRing = null;
  if (!u) return;
  if (!u.pose) return select(null); // gone from the field
  const s = u.screen;
  if (!s) return;
  if (!ui.card.classList.contains('swap')) updateCard(u);
  const cardSize = [ui.card.offsetWidth, ui.card.offsetHeight]; // as laid out now: a long name wraps
  // Its room is the window above the bar; the margin is kept off as the dearest thing to cover, dearer than the unit.
  const S = safeRect(), room = { l: 8, t: 8, r: W - 8, b: Math.min(H, S.bar ?? H) - 8 }; // safeRect first: it measures V.avoid
  const off = keepOff(u).concat(V.avoid.filter(q => q.t < room.b).map(q => ({ l: q.l - 10, t: q.t - 10, r: q.r + 10, b: q.b + 10, w: 100 })));
  const ring = (cardRing = ringOf(s)), spot = cardSpot(ring, cardSize, room, off, cardAt ? cardSide : null);
  cardSide = spot.side;
  const target = [spot.x, spot.y], k = cardAt && dt ? 1 - Math.exp(-dt * 8) : 1;
  cardAt = cardAt ? [cardAt[0] + (target[0] - cardAt[0]) * k, cardAt[1] + (target[1] - cardAt[1]) * k] : target;
  ui.card.style.translate = `${cardAt[0].toFixed(1)}px ${cardAt[1].toFixed(1)}px`;
}

// The caption shows what the narrator speaks (`narration`, or `text` when there is none), cut into pages of whole
// sentences that fit six lines, measured on the real element so the sheet's type counts. The drawer's chapter list
// keeps the full reference `text`. Run when the chapter or the caption's width changes, never per frame. The caption
// is held at its tallest page, so a page turn never moves what is under it.
let capWeights = null, capTimes = []; // the pages' character counts, null to re-page on the next frame; when each page starts in the line
function pageCaption(ev) {
  const probe = document.createElement('p'), was = [...ui.capText.children];
  ui.capText.style.minHeight = ''; ui.capText.append(probe); // the probe is the last child, as the last page is
  const max = 6 * parseFloat(getComputedStyle(probe).lineHeight) + 1, h = s => { probe.replaceChildren(...storyNodes(s)); return probe.offsetHeight; };
  const pages = ev ? paginate(ev.narration || ev.text, s => h(s) <= max) : [], tall = Math.max(0, ...pages.map(h));
  probe.remove();
  if (pages.length !== was.length || pages.some((s, i) => s !== was[i].textContent)) { // the same pages keep their nodes, so a focused name keeps the focus
    capLinks.length = 0;
    ui.capText.replaceChildren(...pages.map((s, i) => { const p = Object.assign(document.createElement('p'), { hidden: i > 0 }); p.append(...storyNodes(s, capLinks)); return p; }));
    ui.capPips.replaceChildren(...pages.map((_, i) => Object.assign(document.createElement('i'), { className: i ? '' : 'on' })));
  }
  ui.capText.style.minHeight = `${tall}px`;
  capWeights = pages.map(s => s.length);
  capTimes = ev?.line ? pageTimes(ev.narration || ev.text, pages, ev.line.marks, ev.line.seconds) : [];
}
function turnPage(i) {
  const p = ui.capText.children[i];
  if (!p?.hidden) return;
  for (const q of ui.capText.children) q.hidden = q !== p;
  [...ui.capPips.children].forEach((d, j) => d.classList.toggle('on', j === i));
}

// The drawer: the Chapters button opens it, Close and Esc close it, and so does Play when play starts. Instant, so a
// measure straight after sees the final layout. Open, it shows the chapter list, or Details at the outcome.
function setDrawer(v, outcome = false) {
  ui.top.classList.toggle('open', v); ui.infoBtn.setAttribute('aria-expanded', v);
  clear = null; capWeights = null;
  if (!B) return;
  if (v) skin.chapters(outcome);
  else if (ui.top.contains(document.activeElement)) ui.infoBtn.focus();
}
ui.infoBtn.onclick = () => { setDrawer(true); ui.topClose.focus(); };
ui.topClose.onclick = () => setDrawer(false);
function setSettings(v) { ui.settings.hidden = !v; ui.settingsBtn.setAttribute('aria-expanded', v); }
ui.settingsBtn.onclick = () => setSettings(ui.settings.hidden);
addEventListener('pointerdown', e => { // a click elsewhere closes Settings
  if (ui.settings.checkVisibility({ visibilityProperty: true }) && ![ui.settings, ui.settingsBtn].some(el => el.contains(e.target))) setSettings(false);
}, { capture: true });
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

// Mute leaves the three saved volumes and the narration clock alone.
let soundOn = true;
try { soundOn = localStorage.getItem('fieldglass.sound') !== 'off'; } catch {}
const musicLevel = () => (soundOn ? +ui.volMusic.value / 100 : 0);
function hearPrefs() {
  const label = soundOn ? 'Mute' : 'Unmute';
  for (const button of ui.speakers) {
    button.setAttribute('aria-pressed', !soundOn);
    button.setAttribute('aria-label', label);
    button.title = label + ' all audio (M)';
  }
  if (!soundOn) { startMus?.silence(); mus?.silence(); }
  voice.audio.muted = !soundOn;
  snd?.set(soundOn && +ui.volSound.value > 0, +ui.volSound.value / 100);
}
function setSound(on) { soundOn = on; try { localStorage.setItem('fieldglass.sound', on ? 'on' : 'off'); } catch {} if (on) snd?.start(); hearPrefs(); }
const dedicationSpeaker = $('#dedication .speaker');
function offerMusic(play) {
  if (dedicationSpeaker.classList.contains('play') === play) return;
  dedicationSpeaker.classList.toggle('play', play);
  dedicationSpeaker.textContent = play ? 'Play music' : '';
  if (play) {
    dedicationSpeaker.removeAttribute('aria-pressed');
    dedicationSpeaker.setAttribute('aria-label', 'Play music');
    dedicationSpeaker.title = 'Play music';
  } else hearPrefs();
}
function resumeMarch() {
  if (!startMus || ui.splash.hidden) return;
  startMus.unblock();
  startMus.frame(splashWar, gainOf('start', musicLevel(), false), 0);
}
for (const button of ui.speakers) button.onclick = () => {
  if (button === dedicationSpeaker && button.classList.contains('play')) resumeMarch();
  else setSound(!soundOn);
};
ui.volSound.addEventListener('input', hearPrefs);
for (const ev of ['pointerdown', 'keydown']) addEventListener(ev, e => {
  if (notice.open) return;
  snd?.resume(); mus?.unblock();
  if (e.target !== dedicationSpeaker) resumeMarch();
}, { capture: true });
hearPrefs();

const nudge = () => Math.max(30, (B.endT - B.startT) / 240); // arrow keys: 30 s, or 1/240 of a long battle
function setPlaying(v) {
  playing = v; ui.play.textContent = v ? '❚❚' : '▶'; ui.play.setAttribute('aria-label', v ? 'Pause' : 'Play');
  if (!v) voice.audio.pause(); // the line waits where it stopped
  else if (voice.ev && !voice.audio.ended) voice.audio.play().catch(() => {}); // a seek stops the voice, so a line left is this chapter's, or one a joined chapter waits for
  else if (!timing && (t === B.startT || t === curEvent?.t)) speak(story()); // at a chapter's start, as a label click leaves it
}
function seek(v, chapter = false) {
  t = Math.max(B.startT, Math.min(B.endT, v));
  V.clock = 0; V.seek++;
  framing = {};
  stopVoice(); heard.clear(); cuesAt = null;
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
  if (!ui.settings.hidden) return setSettings(false);
  if (ui.top.classList.contains('open')) return setDrawer(false);
  if (selected) return select(null);
}
const fps = $('#fps');
let sampleStart = null, framesDrawn = 0;
function resetFps() {
  sampleStart = null;
  framesDrawn = 0;
  fps.textContent = '– FPS';
}
document.addEventListener('visibilitychange', resetFps);
function updateFps(now) {
  if (sampleStart === null) { sampleStart = now; return; }
  framesDrawn++;
  const elapsed = now - sampleStart;
  if (elapsed < 500) return;
  fps.textContent = Math.round(framesDrawn * 1000 / elapsed) + ' FPS';
  sampleStart = now;
  framesDrawn = 0;
}

function playbackKey(e) {
  e.preventDefault();
  if (!e.repeat) ui.play.click();
}

// The shortcuts panel lists these in order. Escape works even before a battle loads.
const SHORTCUTS = [
  { key: ' ', label: 'Space', does: 'Play or pause', run: playbackKey },
  { key: 'k', label: 'K', does: 'Play or pause with any replay control focused', run: playbackKey },
  { key: 'ArrowLeft', label: '←', does: 'Step back 30 seconds, or a 240th of a long battle', run: () => { quiet = true; seek(t - nudge()); } },
  { key: 'ArrowRight', label: '→', does: 'Step forward 30 seconds, or a 240th of a long battle', run: () => { quiet = true; seek(t + nudge()); } },
  { key: 'f', label: 'F', does: 'Follow the action on or off', run: () => ui.follow.click() },
  { key: 'p', label: 'P', does: 'Show or hide frame rate (FPS)', run: e => {
    if (e.repeat) return;
    fps.hidden = !fps.hidden;
    if (!fps.hidden) resetFps();
  } },
  { key: 'm', label: 'M', does: 'Mute or unmute all audio', splash: true, run: e => { if (!e.repeat) setSound(!soundOn); } },
  { key: 's', label: 'S', does: 'Settings: open or close', run: () => dialogOpen() || setSettings(ui.settings.hidden) },
  { key: 'l', label: 'L', does: 'The Legend: what each symbol on the map means', run: () => toggleDialog(ui.legendDlg) },
  { key: '?', label: '?', does: 'These keyboard shortcuts', run: e => { if (!e.repeat) toggleDialog(ui.keysDlg); } },
  { key: 'Escape', label: 'Esc', does: 'Close the top panel', run: closeLayer, anywhere: true },
];
ui.keysList.innerHTML = SHORTCUTS.map(s => `<dt><kbd>${s.label}</kbd></dt><dd>${s.does}</dd>`).join('');
ui.keysLabel.onclick = () => toggleDialog(ui.keysDlg);
ui.legendLabel.onclick = () => toggleDialog(ui.legendDlg);
addEventListener('keydown', e => {
  if (notice.open || !ui.loading.hidden) return;
  const s = SHORTCUTS.find(s => s.key === (e.key.length === 1 ? e.key.toLowerCase() : e.key));
  if (e.key === 'Escape' && ui.settings.contains(e.target)) { // from a control in Settings, back to its button
    setSettings(false);
    ui.settingsBtn.focus();
    return;
  }
  if (!s) return;
  if (!s.anywhere) {
    if ((!B && !s.splash) || e.metaKey || e.ctrlKey || e.altKey) return;
    if (e.target.isContentEditable || e.target.matches('textarea, select, input:not([type=range],[type=checkbox])')) return;
    if (s.run === playbackKey && dialogOpen()) return;
    if (s.key === ' ' && e.target.matches('button, input[type=checkbox]')) return;
    if (e.target.matches('input') && s.run !== playbackKey && s.key !== '?' && !(e.target === ui.follow && s.key === 'f')) return;
  }
  s.run(e);
});

function resize() {
  framing = {};
  DPR = Math.min(2, devicePixelRatio || 1);
  W = innerWidth; H = innerHeight;
  canvas.width = W * DPR; canvas.height = H * DPR; clear = null;
  canvas.style.width = W + 'px'; canvas.style.height = H + 'px';
}
addEventListener('resize', () => { resize(); if (opening?.cover) startOpening(true); else if (opening) endOpening(); if (B) clampCam(); if (selected) fillCard(selected); });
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
    if (playing && !opening && !scrubbed) V.clock += dt;
    step(dt); draw();
    if (!fps.hidden) updateFps(now);
    pointOut();
    updateHud(dt);
    snd?.frame(!opening && playing && !scrubbed ? 'play' : 'still', t, B.units, { sx: w2sx, sy: w2sy, W, H, clock: V.clock }, dt);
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
    offerMusic(on && musicLevel() > 0 && startMus.needsGesture(splashWar));
  }
  requestAnimationFrame(frame);
}

setupReports(() => {
  if (!ui.loading.hidden) return { location: 'Loading ' + (loadingId || 'Field Glass'), link: '#' + (loadingId || '') };
  setPlaying(false);
  const ev = shownEvent ?? story();
  const iso = new Date(Math.floor(t) * 1000).toISOString();
  const at = clockParts(t).day == null ? iso.slice(11, 19) : iso.slice(0, 19);
  const location = [B.name, B.dateText ?? B.date, at, ev && `Chapter ${B.events.indexOf(ev) + 1} · ${ev.title}`, selected?.name];
  return { location: location.filter(Boolean).join(' · '), link: `#${B.id}@${at}` + (selected ? ',select=' + selected.id : '') };
});

const list = (await fetch('battles/index.json').then(r => r.json()).catch(loadFailed)).sort((a, b) => a.date.localeCompare(b.date));
const named = () => location.hash.slice(1).split(/[@,]/)[0]; // a battle, a war (#ww2) or nothing (the Revolution)
// Capture the chapter on screen at the click. A joined line may still be speaking while the map moves on.
const resume = watchUpdates(() => {
  const ev = shownEvent ?? story();
  if (!ev || opening?.cover) return null;
  return { id: B.id, title: ev.title, t: ev.t, playing };
}, { showHistory: !tooSmall.matches });
if (list.some(b => b.id === named())) await loadBattle(named()).catch(loadFailed);
else {
  musicLib?.then(lib => { startMus = musicFor(startPieces(lib, WARS)); });
  ui.loading.hidden = true;
  showSplash(list, WARS.some(w => w.id === named()) ? named() : WARS[0].id, async id => {
    ui.splash.hidden = true;
    await loadBattle(id).catch(loadFailed); startOpening(); // loadBattle puts the battle in the hash
  }, war => { splashWar = war; }, { autoDedicate: !tooSmall.matches });
}
// The battles and the war lists are hashes of one page, so All battles, Back and Forward change only the hash: load what it names.
addEventListener('hashchange', () => { if (named() !== B?.id) location.reload(); });
ui.home.onclick = () => { location.hash = WARS.find(w => w.war === list.find(e => e.id === B.id).war).id; };
requestAnimationFrame(frame);
if (navigator.webdriver) window.fg = { // journeys only: read the camera, the clock, the clear rect and the unit on the card, and hold the opening at a moment for a frame
  state: () => ({ cam: { ...cam }, t, playing, voiceMuted: voice.audio.muted, voice: voice.ev ? B.events.indexOf(voice.ev) : null, queued: voice.queue.map(ev => B.events.indexOf(ev)), pace, speed, speaking: speaking(), at: voice.audio.currentTime, follow: ui.follow.checked, clear: { ...safeRect() }, selected: selected?.id ?? null, linked, arrow: arrowAt, card: cardRing && { ring: { ...cardRing }, side: cardSide }, opening: opening && { e: opening.e, wide: opening.wide, target: opening.target, cover: opening.cover } }),
  hold: e => { if (opening) opening.hold = opening.e = e; },
  rings: () => B.units.filter(u => u.pose && u.screen).map(u => ({ id: u.id, ...ringOf(u.screen),
    tag: u.tag, callout: u.callout, width: u.screen.w })), // the recorded point and the printed sign (ADR-0056)
  sound: () => snd?.debug() ?? null,
  music: () => mus && { ...mus.debug(), mood: currentMood(), over },
  startMusic: () => startMus && { ...startMus.debug(), war: splashWar },
  record: secs => new Promise(done => { // the mix for `secs` seconds, as base64 webm
    const rec = new MediaRecorder(snd.stream(), { mimeType: 'audio/webm;codecs=opus', audioBitsPerSecond: 256000 }), parts = [];
    rec.ondataavailable = e => parts.push(e.data);
    rec.onstop = async () => { const b = new Uint8Array(await new Blob(parts).arrayBuffer()); let s = ''; for (let i = 0; i < b.length; i += 32768) s += String.fromCharCode(...b.subarray(i, i + 32768)); done(btoa(s)); };
    rec.start(); setTimeout(() => rec.stop(), secs * 1000);
  }),
};
