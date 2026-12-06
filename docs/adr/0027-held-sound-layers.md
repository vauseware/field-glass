# ADR-0027: Cavalry charges, airborne transports and the far rumble are held sound layers

**Status:** accepted, 2026-12-06

## Context

The overhead mix (docs/specs/battle-sound.md) had five layers: aircraft, artillery, naval guns, big explosions and
small arms. `npm run audit:sound` listed eight wants that the map shows but no layer played: cavalry charges in every
war that has them, and the transports and glider tugs over the airborne drops at Sainte-Mère-Église, Bastogne and
Arnhem. The seventh audition pass gave the library gallops (`sounds/common/hooves`) and transport takes, and the World
War eras already had recordings of distant guns (`field`). Dave asked on 2026-12-06 for these three layers to go in
together.

The five layers so far play one-shots: a volley, a gun or a bomb, each picked and fired at a rate. A charge, a stream
of transports and the rumble of a front are not events. They are a sound that goes on while something lasts.

## Decision

- **Three new layers, each with its own fader on `?mixer`:** `hooves`, `transport` and `rumble`. They join `LAYERS` in
  `sound.js` and are set in dB like the others: hooves +2, transport +4, rumble −3. These were set by measuring a
  solo bounce of each layer against the layers already there. Alone, a Cowpens charge measures about −31 LUFS, against
  −29 for its small arms. The Sainte-Mère-Église transports measure −27 LUFS, against −24 for an air strike. The Omaha
  rumble measures −37 LUFS, about 12 dB under its guns.
- **A held layer plays one take after another, never a loop.** Each new take fades in over the last for 2 s (`XF`), as
  the last one nears its end. Its level follows the action each frame. When the action stops, it fades out over about
  3 s and then stops. AAC pads the ends of a file, so `loop = true` would click: this is the same reason the drone
  sweeps of an air strike read fresh spans.
- **Hooves: a cavalry unit while its pose is `charge`.** All the charging cavalry of one side is heard as one held
  take, blended to their weighted place and distance, so two sides charging keep their stereo places. A charge off
  screen is heard at a quarter weight, as small arms are. Cavalry in line or column is not heard: horses at the walk
  stay out, as the overhead mix says.
- **Transports: a drop while its aircraft are in the air.** That is `f.air` from `sim.js`, from the run-in before the
  first man is down until the last transport has flown out, which is when the skin draws them. Every drop of one side
  in the air at once is one stream: one held take for the kit, not one per drop. Gliders' tugs and paratroop
  transports play the same takes, the kit's own (C-47s for the US, the labelled Lancaster for the British Halifax
  tugs), else the era's takes with no kit. They are heard as aircraft, from half the distance.
- **Rumble: the World Wars only, while fighting is on screen.** Its level follows the weight of the guns, ships and
  small arms firing in view (`listen()` returns it as `fight`), up to full at 1.5. Fire off screen adds nothing, so a
  quiet stretch in view is still quiet. It plays the era's recordings of distant guns (`field`), dark (700 Hz) and with
  more reverb, centred. The black-powder eras have only the audition page's synth rumble, and no synth plays in the mix,
  so they have no rumble.
- **The audit counts all three as live layers.** `needs()` lists the far rumble for every World War battle, so a thin
  `field` pool shows.

## Consequences

- The audit's "no layer yet" rows go from 8 to 0. The thin count goes from 35 to 45, because those 8 rows and the two
  new rumble rows now count their takes. The rumble has two takes, one of them a labelled stand-in (distant thunder for
  far guns), and the British transports have one.
- `fg.sound()` lists the held layers that are running (`held`), so the journeys can check them. `sound.cjs` checks a
  Cowpens charge, the Sainte-Mère-Église transports and the Omaha rumble.
- Pausing, scrubbing and the opening shot stop the held layers at once, as they end an air strike.
- A held layer is built for sounds that last. Other sounds that last, such as engines or a field bed of wind, would use
  it too. But each is a new decision under the overhead mix, not a default.
