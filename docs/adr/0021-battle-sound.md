# ADR-0021: Battle sound, built from the library we have

**Status:** accepted, 2026-11-14

## Context

The replay was silent. `docs/specs/battle-sound.md` says what it should sound like and issue #135 tracks the work. Four
audition passes (`tools/sound-audition/`) filled the library in `sounds/` with the takes Dave chose by ear. On
2026-11-14 he closed the auditions and asked for the build with what we have: the fire cues, horses and aircraft are
recorded; the marching, drums, cheers and wagons he will make in Logic are not; several World War kits still have no
rifle, machine gun or gun of their own.

## Decision

- **One module.** `sound.js` holds the mix and the engine. `listen(b, era, t, units, view, last)` is pure: it turns the
  units' poses and the camera into one-shot cues, loop cues and once-only cues, each with a weight, a pan and a
  distance. `tools/check.mjs` tests it. `app.js` calls the engine once a frame in one of three modes: `play`, `opening`
  (the bed fading up, no battle) or `still` (paused or scrubbing: silent).
- **What is heard.** Infantry firing in line is `volley`; skirmishing, firing below half or cavalry firing is
  `scatter`. Artillery firing is `gun`, and armour too in the World Wars, where every firing gun also adds a `heavy`
  shell burst and a firing line adds the `mg` of its kit. Cavalry moving or charging is `hooves`. A charge sounds the
  `bugle` once as it begins: the cavalry's in the black-powder wars, the infantry's whistle in the First World War. An
  active airstrike is `air` with `heavy` bombs; a drop's transports over the zone are `transport`. Off screen counts a
  quarter.
- **The observer's ear.** Every source passes a lowpass from 5 kHz at the centre of the view down to 1.4 kHz at a
  corner and beyond, and sends 15 to 60% to one shared reverb. It pans by its place across the screen. Each one-shot
  plays within 5% of its natural rate and 2 dB of its level, never the take it played last.
- **Sparse.** At most 4 one-shots at once and 3 loops besides the bed. A cue waits 1.5 s after it plays, then plays
  again at up to 0.6 a second as more of it is in view. The bed layers `common`'s wind (files and the synth) under the
  era's far rumble at a third of full level. Loops are two takes crossfading over 2 s, never `loop = true`. These are
  first guesses to set by ear.
- **Synths** are the audition page's recipes, ported: `wind`, `rumble`, `cannon`, `shell` and `scatter`, rendered
  three takes ahead in an `OfflineAudioContext` and re-rendered as each is used, so no two plays match.
- **Kits.** Each World War `battle.json` maps its sides to kits in `sound.kit`, written by its `make.py`. Two needed a
  call, made here: Kasserine's `allied` is `us` (mostly US II Corps) and `axis` is `de`; Arnhem's `polish` is `uk`, since
  the brigade carried British weapons.
- **Gaps are silent, not failures.** A World War `volley`, `mg` or `gun` resolves to its kit's takes, then the era's
  with no kit, never another nation's. Where none exist (`ww2` `de` machine guns and guns, the French rifle in the First
  World War) that fire is silent. `npm run check` lists the gaps and passes; the spec had it fail, but that would block
  the build until recordings no one has found turn up.
- **The control.** A speaker button on the bar, after Settings, and the `m` key mute and unmute; the state is
  `fieldglass.sound` (`on` or `off`). The level is the Sound slider already in Settings (`fieldglass.volume`), not a
  slider that slides out of the speaker as the spec drew it; raising it unmutes. Sound starts on at 60%. The bar's
  scrubber is 58 px narrower for the new button: the chrome journey now asks for 822 px at 1536 x 830 and 572 px at
  1280 x 700.
- **Loading.** The manifests load with the battle, so Sources can credit every CC BY take the battle can play before
  any sound. The `AudioContext` starts and the takes load on the first Play or the opening shot, since browsers allow
  sound only after a gesture.
- **Ducking.** The engine has a `duck` gain between the battle and the master, ready for narration (issue #88): about
  12 dB down over 150 ms and back over 600 ms. Nothing calls it yet.

## Not built

The movement cues `march`, `drum`, `advance`, `wheels` and `fallback`, and `cheer`, have no takes; the mix does not ask
for them. Horses do not change gait with speed. Tanks are silent on the move (Dave left the Sherman undecided).
Vehicles have no din in the bed. Music is undecided. A ship or battery feature has no firing times, so it plays no
`heavy` of its own; its guns are heard through the artillery units beside it.

## Consequences

- A battle needs nothing new to sound: units, states, fire and features already say what to play. A World War battle
  needs only its `sound.kit`.
- Adding a take is an audition pick and an export; the page reads the manifests as they are.
- `journeys/sound.cjs` checks silence before Play and while paused, the main line at Cowpens, stereo placement, the
  distance filter, varied rates, no repeated take, the 1.5 s gap, mute by `m`, the slider, a mute that survives a
  reload, the speaker inside a bar that does not wrap at 1280 x 700, Arnhem's transports and the credits in Sources.
