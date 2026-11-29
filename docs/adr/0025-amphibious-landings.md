# ADR-0025: Amphibious landings are a cosmetic feature; a reef stops boats; naval gunfire falls on a target

**Status:** accepted, 2026-11-28

## Context

Issue #171. Tarawa and the Iwo Jima landing cannot be told if men simply appear on the sand. At Tarawa the boats hung on
the reef and the men waded in, and both landings were covered by naval gunfire. Omaha Beach draws its LCVPs as hull
polygons for a few minutes either side of each touchdown, and its companies appear at the water's edge.

The issue asked three questions:

1. Are LVTs units, like armor, or feature craft, like drop transports?
2. How is the reef modelled: a polygon, a depth, a tide table?
3. Is naval gunfire a feature on a target, or fire from a `ship` unit?

## Decision

- **A landing is one `landing` feature per wave, cosmetic as a drop is (ADR-0011).** `kind` is `lvt` or `boat`. `beach`
  is a polygon across the waterline, `h` the heading of the run-in, `craft` how many, `from` and `until` the first and
  last craft in, and `units` the units they carry. `knots` sets the craft's speed; an LVT makes 4 by default and a boat 8.
- **The unit's keys own where and when it has formed,** as for a drop. Each unit stays `hidden` until its first visible
  key at or after `until`, and is in one drop or landing at most. Losses on the way in are a loss at that key. The men
  lost fall in the water as they wade, or on the beach as they land.
- **LVTs are feature craft, not units.** They carry men to the beach and leave the story there. A battle whose amtracs
  fought as a unit, as armored LVT(A)s did, can make that unit `armor`.
- **`sim.js` plans each craft once and the frame is pure in battle time.** A craft runs in on `h` from the map edge, or
  3 km out at most, at its speed, and stops where its track first meets the beach. A boat stops sooner, at the seaward
  edge of a reef that stands when it arrives. Its men get out over the next minute, wade to the beach at half a metre a
  second, and walk to their places in the formed unit. A boat lies 90 s, backs off 60 m and runs out the way it came.
  An LVT stands on the beach until its last unit has formed. `landingAt(f, t)` is the one public read: a reused frame of
  typed buffers in world metres, as `dropAt` is. Units, `unitAt`, `dots` and `actionBox` are unchanged.
- **`f.sea = [t0, t1)`** runs from the first craft starting its run-in to the last boat out of sight or the last unit
  formed. `app.js` draws the skin's `landing` hook over that span, under the units and their labels. Time-lapse holds
  over it, as it does over a drop.
- **A reef is a `reef` polygon on the feature clock.** It is the reef flat: drawn on the map, and while it stands
  (`from` to `until`) a boat cannot cross it. An LVT can. The tide is the battle's data, as Omaha's water polygons are:
  a reef that the rising tide floats boats over ends with `until`, and a battle can give one reef polygon per stage of
  the tide. No depth or tide table is modelled.
- **Naval gunfire is a `gunfire` feature on its target,** with `at`, `spread`, `from`, `until` and `salvo` (shells to a
  salvo, 4 by default). It names no ship, because the ships often lie off the map: Tarawa's battleships fired from miles
  out. A ship on the map shows its own flashes when its keys say `firing` (ADR-0024). While gunfire lasts, a salvo bursts
  every second or so of play round an aim point inside `spread`: its shells together, each a gun's flash and a column of
  dust. An air strike's bombs come two or three a second, one at a time, and a battery's flashes stand at its guns.
- **Sound has a hook.** Each salvo dispatches `fieldglass:cue` on `window` with `{ kind: 'salvo', x, y, shells }`.
  Nothing listens yet.
- **Only the Second World War skin draws landings now.** Each craft is drawn in plan inside its side's chinagraph, as a
  ship's hull is, at least 12 px long: an LVT a box on its tracks, a boat square at the ramp and the transom. Under way it
  trails a wake. On the reef the surf breaks over its ramp. A man in the water wears a pale ring. A reef is pale coral
  under the print's dark sea, with the surf white along its edge. `npm run check` fails a battle with a landing whose
  skin has no `landing` hook. The other skins draw a reef as shoal water, so a `?theme=` preview shows no fort.
- **The legend** gains Amphibious landing, Reef and Naval gunfire rows when the battle uses them.
- **A test fixture stands in for a battle.** `tools/fixtures/landing/make.py` builds an invented atoll with an LVT
  wave, a boat wave on the reef, ships and gunfire. `npm run check` tests `sim.js` on it, and
  `tools/fixtures/stage.sh` stages a copy of the site with it for screenshots. It is never in `battles/` or `dist/`.

**Rejected: LVTs as units.** A unit is a formation of men that fights. Making the craft units would mean either a unit
for each wave of craft that carries no men, or men who are hidden inside a unit that moves, with the rally written twice.
The drop already solved the same problem, and its pattern costs no new hot path.

**Rejected: gunfire as fire from a ship unit.** It needs the ship on the map and a bearing to the target, and it cannot
show the bombardment of a target the ships lie miles off.

## Consequences

- A battle times each landed unit's appearance from its forming up on the beach, not its touchdown. `validate` fails a
  unit that forms before its last men could wade ashore at a metre a second.
- Where the sources give no run-in heading, craft count or forming-up time, the battle's `make.py` marks its choice
  `[INF]` or `[DERIVED]`.
- The craft leave the beach when the wave's last unit has formed, not when the real ones were cleared or knocked out.
- A salvo's bursts are random in real time, as an air strike's bombs are, so a still may catch only dust between them.
- Omaha Beach keeps its LCVP hull polygons and its companies at the water's edge. Moving it to landings would change
  its timings and its narration's fit.

## Deferred

- **Craft knocked out on the run-in or stranded on the reef,** and LVTs shuttling men in from boats on the reef, as at
  Tarawa from the second wave on.
- **A landing in another skin.** Each gets a `landing` hook when its war needs one.
- **Omaha Beach's LCVPs and LCIs as landings.**
- **The sound of naval gunfire,** which the follow-up to #135 can hang on `fieldglass:cue`.
