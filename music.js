// Music (ADR-0042): recorded music from music/manifest.json. Every recording is public domain or CC0 in its
// performance as well as its tune. No music is AI-generated (docs/specs/battle-sound.md).
//
// The start screen plays a period march for the war on show: fifes and drums, a field band, a bugle march. A battle
// plays orchestral music, shared by every war and chosen per battle, in the manner of a documentary score. Its
// `approach` piece plays low through the opening shot and the quiet stretches. Its `battle` piece takes over, all but
// silent, while anything fights, and holds a little after the fighting stops so a lull does not swap the pieces back
// and forth. Once the last fighting is over and the story has reached its last chapter, the `aftermath` piece plays
// once, and then the music is done. A piece that fades out waits where it stopped and goes on from there when it comes back. The music
// always sits under the narrator: it ducks while a line is read. The Music slider in Settings sets the level.
//
// Plain <audio> elements, not Web Audio: music needs no ear, no pan and no filter, and an element streams a long file
// rather than decoding it whole. Nothing loads until a frame wants it, which is after the first click.
import { hash, mulberry32 } from './sim.js';

// The mood's level, as a share of the slider's. The score is a quiet bed, never a feature: low in the calm stretches,
// all but gone while anything fights, so it never clashes with the battle sound. The start screen has nothing to clash
// with, so its march is fuller. The duck keeps the music under the narrator's words.
export const LEVEL = { start: 0.6, approach: 0.3, battle: 0.05, aftermath: 0.4 };
export const MOODS = ['approach', 'battle', 'aftermath'];
export const DUCK = 0.25; // under a line being read: about 12 dB down, as the battle sound ducks
export const CALM = 12; // real seconds without fighting before the battle piece gives way to the approach again
const FIGHT = new Set(['firing', 'skirmish', 'charge']);
const RISE = 1.5, FALL = 0.6; // seconds for a level to move about two thirds of the way: slow up, quicker down
const GAP = 3; // real seconds of quiet before a piece goes round again

// The last moment anything fights: a unit firing, skirmishing or charging, a gun or ship firing, an air strike or a
// naval bombardment. From then on the battle is over, and the aftermath plays.
export function lastFight(b) {
  let end = -Infinity;
  for (const u of b.units ?? []) {
    const k = u.keys ?? [];
    for (let i = 0; i < k.length; i++) if (FIGHT.has(k[i].state) || k[i].fire > 0) end = Math.max(end, k[i + 1]?.t ?? b.endT);
  }
  for (const f of b.features ?? []) if ((f.type === 'airstrike' || f.type === 'gunfire') && f.until != null) end = Math.max(end, f.until);
  return Math.min(end, b.endT);
}

// When the aftermath begins: once the last fighting is over and the story has reached its last chapter, which is most
// often the count or the night after. Where the fighting runs to the battle's end, the aftermath plays over its last
// frame.
export function aftermathAt(b) {
  return Math.min(b.endT, Math.max(lastFight(b), b.events?.at(-1)?.t ?? -Infinity));
}

// Whether anything fights at battle time t: a unit's pose (sim.js unitAt, which app.js sets each frame) firing,
// skirmishing or charging, or an air strike or bombardment under way.
export function fightingNow(b, t) {
  for (const u of b.units ?? []) { const p = u.pose; if (p && p.state !== 'surrender' && (FIGHT.has(p.state) || p.fire > 0)) return true; }
  return (b.features ?? []).some(f => (f.type === 'airstrike' || f.type === 'gunfire') && t >= f.from && t < f.until);
}

// What a battle's music is doing this frame: 'approach', 'battle', 'aftermath', or null for silence. `fighting` is
// whether any unit in the battle is fighting now. The cover is silent; the opening shot plays the approach. Paused, the
// music stops, except over the battle's last frame, where the aftermath plays on to its end.
export function mood(b, t, { opening = false, cover = false, playing = false, fighting = false, over = aftermathAt(b) } = {}) {
  if (cover) return null;
  if (opening) return 'approach';
  if (!playing) return t >= b.endT ? 'aftermath' : null;
  if (t >= over) return 'aftermath';
  return fighting ? 'battle' : 'approach';
}

// Holds the battle piece CALM real seconds after the fighting stops, so a lull between volleys does not swap the
// pieces. The returned function takes the mood from mood() and the real seconds since the last frame, and gives the
// mood to play.
export function calmer(secs = CALM) {
  let left = 0;
  return (m, dt) => {
    if (m === 'battle') { left = secs; return m; }
    if (m === 'approach' && (left -= dt) > 0) return 'battle';
    left = 0;
    return m;
  };
}

// The element's volume for a mood: the slider (0 to 1), the mood's level, and the duck while the narrator speaks.
export const gainOf = (m, slider, speaking) => (m ? slider * (LEVEL[m] ?? 1) * (speaking ? DUCK : 1) : 0);

// One step of the eased level: toward `to` from `from` over `dt` real seconds, rising slower than it falls.
export function ease(from, to, dt) {
  const k = 1 - Math.exp(-dt / (to > from ? RISE : FALL));
  const v = from + (to - from) * k;
  return Math.abs(to - v) < 0.002 ? to : v;
}

// A battle's pieces: { approach, battle, aftermath }, each picked from its mood's pool by the battle's id, so a battle
// always has the same music and neighbouring battles mostly differ. Any may be missing.
export function piecesFor(lib, id) {
  const out = {};
  for (const m of MOODS) {
    const pool = (lib ?? []).filter(e => e.mood === m);
    out[m] = pool.length ? pool[Math.floor(mulberry32(hash(`${id} ${m}`))() * pool.length)] : null; // the hash's low bits follow the id's letters too closely to pick from
  }
  return out;
}

// The start screen's pieces: { <war id>: its march }. `wars` is splash.js WARS.
export function startPieces(lib, wars) {
  return Object.fromEntries(wars.map(w => [w.id, (lib ?? []).find(e => e.mood === 'start' && e.war === w.war) ?? null]));
}

export async function musicLibrary() {
  try { const r = await fetch('music/manifest.json'); return r.ok ? await r.json() : []; } catch { return []; }
}

// A set of pieces, one element each, at most one heard at a time. `pieces` maps a key (a mood, or a war on the start
// screen) to its manifest entry. frame(key, target, dt) is called once a frame: the key's piece eases to `target`
// (gainOf), and every other piece fades out and waits where it stopped. The aftermath plays once; every other piece
// goes round again after a short gap.
export function musicFor(pieces, make = () => new Audio()) {
  const els = {}; // key => { a: the element, v: its eased volume, done: an aftermath that has played out, wait: seconds to the next round }
  const el = key => {
    const p = pieces[key];
    if (!p) return null;
    if (!els[key]) {
      const a = make();
      a.preload = 'auto'; a.src = `music/${p.file}`; a.volume = 0;
      const e = (els[key] = { a, v: 0, done: false, wait: 0, blocked: false });
      a.addEventListener('ended', () => { if (key === 'aftermath') e.done = true; else e.wait = GAP; });
    }
    return els[key];
  };
  // A browser that refuses to play before a click refuses each try: wait for the next click or key (unblock).
  const play = e => {
    if (e.a.paused && !e.blocked) e.a.play().catch(err => {
      e.blocked = err?.name === 'NotAllowedError' ? 'autoplay' : 'failed';
    });
  };
  return {
    // `key` the piece to hear, or null for none; `target` its level; `dt` real seconds since the last frame.
    frame(key, target, dt) {
      if (key) el(key);
      for (const [k, e] of Object.entries(els)) {
        const want = k === key && !e.done ? target : 0;
        e.v = ease(e.v, want, dt);
        e.a.volume = Math.min(1, Math.max(0, e.v));
        if (want > 0) {
          if (e.wait > 0) { e.wait -= dt; if (e.wait <= 0) { e.a.currentTime = 0; play(e); } }
          else play(e);
        } else if (e.v === 0 && !e.a.paused) e.a.pause(); // faded out: wait where it stopped
      }
    },
    needsGesture(key) { return els[key]?.blocked === 'autoplay'; },
    unblock() { for (const e of Object.values(els)) e.blocked = false; },
    // A mute cuts even a march still fading out from the previous war.
    silence() { for (const e of Object.values(els)) { e.v = e.a.volume = 0; e.a.pause(); } },
    // The clock jumped back before the aftermath: it may play again, from its start.
    rewind() { const e = els.aftermath; if (e) { e.done = false; e.a.pause(); e.a.currentTime = 0; e.v = 0; e.a.volume = 0; } },
    close() { for (const e of Object.values(els)) { e.a.pause(); e.a.removeAttribute('src'); e.a.load?.(); } },
    debug: () => Object.fromEntries(Object.entries(els).map(([k, e]) => [k, { volume: e.a.volume, paused: e.a.paused, time: e.a.currentTime, done: e.done, src: e.a.src }])),
  };
}
