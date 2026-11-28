# ADR-0025: Amphibious landings, reefs and naval gunfire are timed map features

**Status:** accepted, 2026-11-27

## Context

Issue #171. Tarawa (Betio) and Iwo Jima cannot be told honestly if Marine battalions simply appear on the sand. At
Tarawa the first waves rode LVTs (amtracs) straight across the coral reef onto the beach, while later waves in landing
craft (LCVPs and LCMs) hung up on the reef edge and the men waded hundreds of yards through chest-deep water under
fire. Both landings — and inland coastal fights such as Sugar Loaf — were covered by pre-landing naval bombardments and
later calls for fire from ships offshore. First-class `ship` units already exist (ADR-0024), so transports and
fire-support ships can lie off the coast, but a ship firing only flashes at its own hull.

The issue asked three questions:

1. Are LVTs units (like armor) or feature craft (like drop transports)?
2. How is the reef modelled: a polygon, a depth, a tide table?
3. Is naval gunfire a feature on a target, or fire from a `ship` unit?

## Decision

- **Landing craft and LVTs are a cosmetic `landing` feature, following ADR-0011's `drop` pattern.**
  - One feature type `landing` with `kind: lvt | boat`, `zone` (the beach polygon), `h` (run-in heading), `craft`
    (whole number of vehicles or boats), `units`, `from` (wave launch), `until` (last craft at beach or reef), and
    optional `run` (run-in distance in metres, default 1,200) and `reef` (boolean override).
  - Infantry riding in LVTs or boats stay regular `infantry` units — units keep one immutable `type`, and the map does
    not fill with dozens of extra clickable boat counters. Armed amphibian vehicles fighting inland as tanks use the
    existing `armor` type.
  - As in ADR-0011, the unit's keys own its landing: each listed unit stays `hidden` until its first visible key at or
    after `until`, and any strength lost between the hidden key and that key leaves fallen markers in the water along
    the wading path (for hung boats) or at the beach edge. A unit belongs to at most one `drop` or `landing`.
  - Unlike Dakota transports, landing craft move at ~2.5 m/s, close to ground pace, so `landingAt(f, t)` is pure in
    battle time `t` with zero per-frame allocations. Scrubbing and screenshot links are exact. Time-lapse holds over
    the whole `[from, formed]` span.
- **A reef is a `reef` polygon feature (`poly`, optional `from` and `until`).**
  - Copernicus GLO-30 sets all ocean cells to 0 m and has no bathymetry, so the engine cannot read water depth from
    `terrain.json`.
  - Static `reef` polygons bake into the map layer over water; timed `reef` polygons appear and block boats only during
    `[from, until)`, matching Omaha Beach's timed `water` tide polygons.
  - During `planLanding`, each craft's run-in segment is intersected against every active `reef` polygon. A `boat`
    stops where its path first enters a reef (state `2`, slightly broached with surf breaking round its bow), and its
    men wade across the lagoon to `zone` (`wading = 1`, drawn with water ripples) before walking to their formed dots.
    An `lvt` crosses the reef to `zone` (`reef` defaults to `false` for `lvt`, `true` for `boat`). A later boat wave
    crossing a static reef on a rising tide sets `reef: false`, keeping the coral visible on the photo while letting
    boats over it.
- **Naval gunfire is a timed `gunfire` feature on the shore target.**
  - A `ship` unit's `firing` state flashes at the ship, which may lie off-map or out of frame when the camera follows
    the beach. `gunfire` puts the impacts on shore: `at` + `spread` (default 150 m) or a `zone` polygon, `from`, `until`,
    and optional `h` (incoming shell heading), `ship` (id of a `ship` unit whose live position aims the incoming
    streaks), and `rate` (salvo pace multiplier, default 1).
  - `gunfireAt(f, t, clock)` generates clustered salvos deterministically inside the target during `[from, until)` and
    returns `null` outside it. It works both paused (`clock = 0`) and playing, while `app.js` emits drifting smoke
    plumes from the active burst points during play.
  - Like `airstrike` and `ship` firing, `gunfire` slows time-lapse at `from` and `until` (`+300 s`) but does not hold
    it across a multi-hour pre-landing bombardment.
- **One hook and a clean hook for battle sound.**
  - `landing` and `gunfire` reuse `f.air` and `skin.air(ctx, V, f, clock, D)` — no new clock, and skins without `air`
    compute and draw nothing. Only `ww2` draws landings and naval gunfire; every skin handles `reef` in `feature()` so
    `?theme=` previews never draw a reef as an earthwork.
  - `landingAt(f, t)` and `gunfireAt(f, t, clock)` are DOM-free exports in `sim.js` that future battle sound (#135 /
    #179) can read for craft, wading and naval-gun cues.
- **Legend swatches.** `ww2` adds swatches and descriptions for `reef`, `landing` (worded for whichever of `lvt` and
  `boat` the battle uses) and `gunfire`, shown only when the battle uses them.

## Consequences

- Existing airborne drops (`para` and `glider`, ADR-0011 / 0013) and all 30 existing battles are unchanged; every
  running time in `battles/index.json` stays the same.
- `npm run check` validates `reef` polygons (corners on map, `from < until`), `landing` features (`kind`, `zone`,
  integer `craft >= 1`, `run > 0`, `from < until`, units hidden at start and forming at or after `until`), and `gunfire`
  features (`from < until`, `at` or `zone` on map, positive `spread` and `rate`, valid `ship` unit id).
- Grounded boats stay on the reef until their wave's last unit has formed, as gliders stay on the zone in ADR-0011.

## Deferred

- **Migrating Omaha Beach's landing craft.** Omaha's LCVPs and LCIs stay timed `ship` hull polygons for now.
- **WW2 naval-gun and landing-craft sound recordings.** Left to the sound work under #135 / #179, using `gunfireAt`
  and `landingAt`.
- **Other skins' `air` hooks** for landings or naval gunfire (for example Civil War shore bombardment at Fort Fisher).
