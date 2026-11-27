# ADR-0024: Ship units

**Status:** accepted, 2026-11-27

## Context

Five battles put ships on the water: `yorktown`, `bunker-hill`, `new-orleans`, `fort-fisher` and `omaha-beach`.
Yorktown draws its ships as `ship` polygons only. The other four draw `ship` polygons too, and type their ships as
`artillery` units on the water. A frigate or a destroyer is drawn as a gun block. PR #157 matches these ships by name
to keep them out of its guns sound layer, because their type does not tell them from field guns.

The Pacific landings at Tarawa, Iwo Jima and Sugar Loaf need transports and fire-support ships lying off the beach
(issue #170). They have to read as hulls on the water, and their type has to tell them from artillery on land.

## Decision

- **`ship` is a unit type.** `sim.js` lists it in `TYPES`. Its `strength` counts ships, not men: 1 for a single
  ship, or the number of ships in a small division or screen. `perDot` is 1 for a ship, as it is for `armor`, so each
  ship is one hull whatever `menPerDot` is. Hulls sit about 160 m apart in line or column, and each ship lost leaves a
  casualty marker. Like `artillery`, a ship firing where it stands does not count as movement for the time-lapse.
- **A ship's marks follow the grammar of `docs/adr/0017-unit-symbols.md`.** `STATES` gains no names. A standing or
  `firing` ship lies still on the water. A `firing` ship shows muzzle flashes and smoke but no tracer. No ship has the
  frontage box of a unit on land. A ship in `column`, in a `charge`, in `retreat` or moving between keys trails a wake
  and carries the skin's arrow or point. A routed ship's hull is broken and canted. A ship that surrenders is a struck
  hull, grey or hollow.
- **Second World War.** `ww2` draws each ship from overhead as a warship's hull and superstructure, outlined in
  chinagraph in its side's colour. Under way it adds the wake and the arrow. Its counter carries a warship in side
  profile, as an armor counter carries a tank.
- **The other four skins.** `revolution`, `war-of-1812`, `civil-war` and `ww1` each draw a hull of the period in the
  skin's own hand, with helpers they share in `themes/marks.js`. No skin falls back to the block of a land unit.
- **The Legend tells a ship unit from a ship polygon.** A `shipUnit` row shows the skin's ship on its water fill, with
  a line of text. It is a row of its own, so the `ship` row that the polygon feature uses stays for the battles not
  yet migrated.
- **Ships on water, foot and horse on land.** `validate(b, terrain)` counts a `ship` key as on water when it is in a
  `terrain.json` cell at or below `water`, within 120 m of one, or inside a `water` polygon. It rejects a `ship` with
  no keys, with a `strength` of 0 or less, or with a key anywhere else on dry land. An `infantry`, `light_infantry`,
  `militia`, `riflemen` or `cavalry` unit in open water more than 120 m from land fails too. The 120 m margin
  covers a coast that the DEM blurs, a beach, a bridge or causeway, and a shore filled in since the battle, as at
  Bunker Hill and Yorktown.
- **`artillery` and `armor` are not checked for open water yet.** Four battles still put ships on the water as
  `artillery`, and at Omaha Beach the DD tanks, typed `armor`, swim ashore.

## Consequences

- The five ship battles are unchanged, so they draw as they do on `main`.
- `bunker-hill`, `new-orleans`, `fort-fisher` and `omaha-beach` can move their `artillery` ships and their `ship`
  polygons to `ship` units in a later change. When all four have moved, `artillery` can join the open-water check.

Out of scope:

- A naval battle in open ocean, such as Midway or Leyte Gulf.
- Landing craft and amphibious tractors (LVTs).
- Reefs, and men wading ashore.
- Naval gunfire drawn on the map where the shells land.
- Battle sound for ships.
