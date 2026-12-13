// Music (ADR-0042): one or two recorded period pieces per war, from music/manifest.json. Every recording is public
// domain or CC0 in its performance as well as its tune; most are US military bands, whose work is the government's.
// No music is AI-generated (docs/specs/battle-sound.md).
//
// Each war has a `march` piece and may have an `aftermath` piece. The march plays through the opening shot and the
// quiet stretches, and drops well under the battle while anything fights. Once the last fighting is over and the story
// has reached its last chapter, the aftermath plays once, and then the music is done. The music always sits under the narrator: it ducks while a line is
// read. The Music slider in Settings sets the level. Paused, it fades out and waits where it stopped.
//
// Plain <audio> elements, not Web Audio: music needs no ear, no pan and no filter, and an element streams a long file
// rather than decoding it whole. The files load on the first Play, as the battle sound's do.

// The mood's level, as a share of the slider's. The battle level keeps the march under the guns and the volleys; the
// duck keeps it under the narrator's words.
export const LEVEL = { march: 1, battle: 0.2, aftermath: 1 };
export const DUCK = 0.25; // under a line being read: about 12 dB down, as the battle sound ducks
const FIGHT = new Set(['firing', 'skirmish', 'charge']);
const RISE = 1.5, FALL = 0.6; // seconds for a level to move about two thirds of the way: slow up, quicker down
const GAP = 3; // real seconds of quiet before the march goes round again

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

// What the music is doing this frame: 'march', 'battle', 'aftermath', or null for silence. `fighting` is whether any
// unit in the battle is fighting now (its pose's state, or fire). The cover is silent; the opening shot marches in.
// Paused, the music stops, except over the battle's last frame, where the aftermath plays on to its end.
export function mood(b, t, { opening = false, cover = false, playing = false, fighting = false, over = aftermathAt(b) } = {}) {
  if (cover) return null;
  if (opening) return 'march';
  if (!playing) return t >= b.endT ? 'aftermath' : null;
  if (t >= over) return 'aftermath';
  return fighting ? 'battle' : 'march';
}

// The element's volume for a mood: the slider (0 to 1), the mood's level, and the duck while the narrator speaks.
export const gainOf = (m, slider, speaking) => (m ? slider * LEVEL[m] * (speaking ? DUCK : 1) : 0);

// One step of the eased level: toward `to` from `from` over `dt` real seconds, rising slower than it falls.
export function ease(from, to, dt) {
  const k = 1 - Math.exp(-dt / (to > from ? RISE : FALL));
  const v = from + (to - from) * k;
  return Math.abs(to - v) < 0.002 ? to : v;
}

// The manifest's pieces for a war: { march, aftermath }, either of which may be missing.
export function piecesFor(lib, war) {
  const of = mood => lib?.find(m => m.war === war && m.mood === mood) ?? null;
  return { march: of('march'), aftermath: of('aftermath') };
}

export async function musicLibrary() {
  try { const r = await fetch('music/manifest.json'); return r.ok ? await r.json() : []; } catch { return []; }
}

// One battle's music. `pieces` from piecesFor. frame() is called once a frame with the mood and the target level;
// nothing loads until the first frame that wants music, which is after the first click.
export function musicFor(pieces, make = () => new Audio()) {
  const els = {}; // mood => { a: the element, v: its eased volume, done: an aftermath that has played out, wait: seconds to the march's next round }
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
  const play = e => { if (e.a.paused && !e.blocked) e.a.play().catch(() => { e.blocked = true; }); };
  return {
    // `m` the mood, `target` the level for it (gainOf), `dt` real seconds since the last frame.
    frame(m, target, dt) {
      const key = m === 'battle' ? 'march' : m; // the battle plays the march, lower
      for (const k of ['march', 'aftermath']) {
        const e = k === key ? el(k) : els[k];
        if (!e) continue;
        const want = k === key && !e.done ? target : 0;
        e.v = ease(e.v, want, dt);
        e.a.volume = Math.min(1, Math.max(0, e.v));
        if (want > 0) {
          if (e.wait > 0) { e.wait -= dt; if (e.wait <= 0) { e.a.currentTime = 0; play(e); } }
          else play(e);
        } else if (e.v === 0 && !e.a.paused) e.a.pause(); // faded out: wait where it stopped
      }
    },
    unblock() { for (const e of Object.values(els)) e.blocked = false; },
    // The clock jumped back before the battle's end: the aftermath may play again, from its start.
    rewind() { const e = els.aftermath; if (e) { e.done = false; e.a.pause(); e.a.currentTime = 0; e.v = 0; e.a.volume = 0; } },
    close() { for (const e of Object.values(els)) { e.a.pause(); e.a.removeAttribute('src'); e.a.load?.(); } },
    debug: () => Object.fromEntries(Object.entries(els).map(([k, e]) => [k, { volume: e.a.volume, paused: e.a.paused, time: e.a.currentTime, done: e.done, src: e.a.src }])),
  };
}
