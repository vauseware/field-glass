# ADR-0029: The battle mix is sparse: a few telling sounds, not one per shot

**Status:** accepted, 2026-12-07

## Context

All eight layers of the overhead mix were deployed on 2026-12-06. Dave listened to several battles on 2026-12-07 and
said the sound was poor: repetitive, with voices in some takes, and often a din. He wants representative sounds that
make a battle more immersive, not one sound for every shot fired.

The mix made that din. Each layer grouped its firing units by side and by take pool, and each group fired by itself.
Its rate grew with the weight firing: from 0.12 events a second up to 0.7 for small arms, and up to 0.8 for guns. Each
group waited only 1.5 s to 2.5 s before its next event. A layer could play 2 or 3 events at once, and the layers did
not count each other, so guns, ships, small arms, bombs and the held layers could all play together. A pool picked
at random and avoided only the take it played last, so a pool of four takes often played the same two in turn.

## Decision

- **A budget of sounds at once.** At most `budget` sounds play at once: 3 by default. Each one-shot event counts,
  each held layer counts while it sounds, and each air strike counts. The held layers and the aircraft claim their
  places first. The events fill what is left, so a charge under the far rumble leaves room for one event.
- **One event at a time per layer, from one place.** Guns, naval guns, small arms and bombs each make one event at a
  time, whatever the number of units firing. The event is heard from one of the three loudest firing units, picked by
  loudness (`representative`), so it comes from where the fighting is loudest.
- **A gap and a fixed rate per layer.** After an event, a layer waits its gap: guns 4 s, naval guns 5 s, small arms
  7 s and bombs 5 s. After the gap, the chance of the next event each second is the layer's rate (guns 0.3, naval 0.25,
  small arms 0.15, bombs 0.25). The strongest unit's weight scales the rate, up to 1. The number of units firing does
  not change it (`eventRate`). On average a busy layer sounds about every 7 s to 14 s.
- **A shuffle-bag per pool.** Every take of a pool plays once, in a shuffled order, before any take plays again, and
  a new round never starts with the take that ended the last round (`shuffleBag`). A take that is already sounding
  on another stream is skipped for now, so two streams never play the same take at once.
- **The held beds sit lower.** Their faders drop: hooves from +2 to −2 dB, transports from +4 to 0 dB and the rumble
  from −3 to −9 dB. They are a bed under the events, not a wall.
- **Small arms can be switched off.** `smallArms` is 1 or 0. Dave is not yet sure about small arms. With 0 the layer
  plays nothing, and the bounces compare the two.
- **All the tunables are in one place.** `SPARSE` in `sound.js` holds the budget, gaps, rates and the small-arms
  switch. `?mixer` shows a slider for each one, and keeps a change in `localStorage` (`fieldglass.mix`) with the
  faders.
- **Unchanged:** a layer sounds only while the map shows its action, the ear model, the aircraft timing, and the
  mines. Mines are scripted moments, so they skip the gap and the budget. At most 2 fire together, staggered.

## Consequences

- A busy minute has far fewer events, and quiet comes between them. `tools/check.mjs` tests that the budget is kept,
  the gap is kept, fifty batteries make no more events than one, and the shuffle-bag plays every take before any
  repeat.
- When the held layers and aircraft fill the budget, no events play. With the default budget of 3, a drop under an
  air strike with the far rumble leaves no room for guns. This is on purpose: there are few sounds at a time.
- Opposing sides no longer each keep a stream. One event comes from the loudest place, so the stereo picture moves
  with the fighting.
- The 2026-12-07 bounces (main, sparse, and sparse with no small arms) are the measurements these defaults were set
  against. Each is 60 s from a busy moment. At Omaha Beach (07:40) the sounds played fell from 50 to 17, and the share
  of the minute that is quiet (more than 8 LU under the bounce's own loudness) rose from 30% to 63%. At the Somme
  (1 July, 07:27) the sounds fell from 25 to 13, and the quiet share rose from 37% to 67%. At Cowpens (07:22) the
  sounds fell from 18 to 12. The gallop is held through the whole minute there, so the quiet share rose only from 5% to
  14%. The events are random, so one minute differs from the next: a second sparse bounce of the Somme, after the
  voice hunt, played 14 sounds and was quiet for 42% of the minute.
