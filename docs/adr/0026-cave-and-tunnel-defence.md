# ADR-0026: Cave and tunnel defence is a feature with mouths; the garrison keeps its own keys

**Status:** accepted, 2026-11-28

## Context

Issue #172. On Iwo Jima and at Sugar Loaf on the Shuri Line the defenders fought from caves and tunnels. The record
names their units but rarely says where each man was, and the attackers mostly saw only the fire. If Field Glass draws
only the Americans on the open slope, the hill looks empty and the cost does not read. Peleliu's Umurbrogol is the same
kind of fight.

The issue asked three questions:

1. Is this a new feature type, an extension of `works` or a redoubt, or a unit state?
2. How do we show fire from a mouth the camera cannot look into?
3. Does Peleliu need the same hook, and can this work leave it ready?

## Decision

- **A cave or tunnel position is a `cave` feature.** `side` is the side that holds it. `mouths` lists the openings, each
  `[x, y, h]`, with `h` the heading it fires on. `units` names the garrison the record puts in it, and `fire` lists the
  spans when it fired, each `{ from, until }`. `sealed` is when it was blown or burnt shut. `from` and `until` show it only
  between those times, as for any feature. A cave needs `units` or `fire`, so every one is tied to something the record
  names.
- **No gallery is drawn.** The record gives the mouths far more often than the tunnels between them, so the map shows
  the mouths only, and does not join them.
- **The garrison keeps its own keys.** A cave never moves, shows or hides a unit. A unit the record keeps underground
  stays `hidden`, and shows only from its first visible key. `validate` checks that each time a garrison unit comes into
  sight while its cave stands, it does so within 250 m of a mouth (`SORTIE_M`): a sortie comes out of the cave.
- **`caveAt(f, t)`** in `sim.js` is the one read: `quiet`, `firing` while a span of its fire runs, `sealed` from `sealed`
  on, or null outside `from` and `until`. It is pure in battle time.
- **Fire comes from the mouths.** While a cave fires and the clock runs, `app.js` throws muzzle flashes and a little dust
  from each mouth along its heading, two or three a second of play, as a firing unit's are. They carry the cave's side, so
  the WW2 skin's tracer flies from the mouth toward the slope it covers. A still has no flashes, so the skin also fans the
  field of fire out before a mouth that is firing.
- **Time-lapse** slows for a cave opening fire and for its sealing, as it does for a feature appearing. Its fire alone
  does not hold the time-lapse, as guns firing in place do not: Sugar Loaf's caves fired for days.
- **The WW2 skin draws a mouth as the interpreter marks it on a print:** the dark opening, ringed in the side's
  chinagraph on the hill side and open the way it fires, with short ticks for the slope it is cut into. It is a fixed
  size in pixels, as a unit's sign is, so it reads at Follow's range. Sealed, it is grey and struck through.
  `npm run check` fails a battle with a cave whose skin has no `cave` hook. A cave with `name` and `at` is labelled as a
  place name is.
- **The legend** gains a Cave or tunnel mouth row that says the garrison stays off the map until it comes out. A
  battle's story should say the same where the garrison is named, so a viewer does not look for a missing counter.
- **A test fixture stands in for a battle,** as for landings (ADR-0025). `tools/fixtures/caves/make.py` builds an
  invented ridge with caves on its forward slope, tunnels on a knoll on the flank, caves on the reverse slope, a garrison
  that never shows, one that sorties and goes back, and caves sealed by engineers.

**Rejected: an extension of `works` or `redoubt`.** Those are lines and polygons baked into the map layer with no side,
no fire and no garrison. A cave needs all three, and its look changes with time.

**Rejected: a unit state.** A unit in a `cave` state would be on the map, with a counter, a strength and a place, at
times the record does not give. That draws more than we know, and it breaks the rule that a hidden unit stays hidden.

## Consequences

- Peleliu needs nothing more: its caves are `cave` features, and its garrisons are hidden units.
- Where the sources give a cave's place but not the way it fired, the battle's `make.py` marks the heading `[INF]`.
- A cave's fire is cosmetic, as gunfire is. Losses it caused are the attackers' losses at their keys.
- Fire from a mouth does not show which unit inside fired. A cave with more than one garrison unit fires as one.

## Deferred

- **Story links to a hidden garrison.** A unit's name in the story is plain text while it is off the map (ADR-0019). It
  could move the camera to its cave instead.
- **A gallery the record does give,** drawn underground between its mouths.
- **A cave in another skin.** Each gets a `cave` hook when its war needs one.
- **Battle sound for cave fire,** which could hang on `fieldglass:cue` as naval gunfire does.
