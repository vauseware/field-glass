# ADR-0024: Ships are a unit type of their own

**Status:** accepted, 2026-11-27

## Context

Issue #170. A ship on the map was an `artillery` unit standing in the sea, drawn as a battery's guns, often over a
`ship` hull polygon in `features`. Omaha Beach drew its seven destroyers as 60-man batteries offshore. Fort Fisher's
monitors and gunboats, Bunker Hill's men-of-war and New Orleans's Carolina and Louisiana are drawn the same way. The
Pacific battles planned for Christmas (Tarawa, Iwo Jima, Sugar Loaf) need transports and fire-support ships that read
as ships, not as gun blocks in the water.

The issue asked three questions:

1. Is a ship unit one ship or a group, and what does its `strength` count?
2. Which skins draw a hull?
3. How do a ship's heading, movement and loss show?

## Decision

- **A ship unit is a group of ships in line ahead, and `strength` counts ships.** It counts them as armor's counts
  vehicles: one dot per ship whatever `menPerDot` is, a fallen marker for each ship lost, and "1 ship" or "3 ships" on
  the card. The line keeps its shape in every state: one beam wide (an eighth of `length`, which defaults to 100 m),
  each ship a length and four tenths of one astern of the ship before. `guns` sets the rate of fire, as for artillery.
- **A ship holds six states:** `hidden`, `line` (on station or at anchor), `column` (under way), `firing`, `retreat`
  (withdrawing) and `surrender` (struck). `validate` rejects `skirmish`, `charge` and `rout`, and a strength that is
  not a whole number of ships or starts below one.
- **A ship keeps to the water the map draws.** Given terrain, `validate` rejects a visible key that is neither on
  ground at or below `water` nor inside a `water` polygon standing at the key's time. The polygon's `from` and `until`
  both count, because Omaha's last tide polygon ends at 23:59, the minute of every destroyer's last key. The DEM is sampled
  as the map samples it, through `terrainGrid` in `sim.js`, which `makeDem` now uses too.
- **Only ships are checked against the land.** The same check on every unit flagged units in five battles (Bunker
  Hill, Trenton, Monmouth, Yorktown and New Orleans) that each battle's own `make.py` passes with its tides, boat
  crossings and bridges. Land stays each `make.py`'s job.
- **The heading is the bow.** The lead ship's bow is the unit's position, and the line runs astern of it.
- **A ship firing is paced as guns are.** Firing where it lies, it never holds the time-lapse. Its flashes come from
  along its hulls, and its smoke drifts on the wind alone, because the data does not say which side its broadside
  bears.
- **A skin draws ships with its own `ship(ctx, U)` hook.** `app.js` falls back to `unit` only for a `?theme=`
  preview, and `npm run check` fails a battle with ships whose skin has no `ship` hook. `marks.hullPlan` lays the hulls
  down the unit's body, each at least the skin's shortest hull in pixels, and thins a line whose hulls would overlap,
  as `vehicles` thins tanks.
- **Only the Second World War skin draws hulls now.** Each ship is a hull in plan, pointed at the bow and drawn in to
  a transom, dark on the print inside its side's chinagraph, with its deckhouse and a gun forward and aft filled in. A
  hull is at least 28 px long, so a lone destroyer reads at map scale. Following ADR-0017's grammar, a ship under way
  (in column, withdrawing or moving) trails a wake of two spreading lines, broken when it withdraws, and a struck ship
  is grey and crossed out. It draws no specks of men. Its counter sits astern, clear of the hull and the wake whichever
  way it heads. The legend gains a Ships row drawn by the hook.
- **Omaha Beach's destroyers are the first ship units.** Each is one 106 m ship lying along the shore on station. Carmick
  and Doyle run in and out bow first. The eleven destroyer hull polygons are gone; the landing craft keep theirs.

## Consequences

- Omaha Beach still plays in 1,049 s.
- Fort Fisher, Bunker Hill and New Orleans keep their artillery-typed ships and draw exactly as before. Their skins
  have no `ship` hook, so `npm run check` would fail them if they were migrated now.
- The card says "1 man" and "1 vehicle" where it said "1 men" and "1 vehicles".
- A ship's counter can sit further astern than a land unit's. It clears the hull and the wake, and when the ship
  lies east and west it moves a further half of its own width astern.
- A fallen marker for a lost ship falls by the lead ship's bow, as markers for any unit fall along its front, not by
  the ship that was lost.
- The Second World War start screen draws a ship with the bracket and arrow it draws for every unit (`splash.js`).

## Deferred

- **Hulls in the older skins.** The Revolution, War of 1812, Civil War and Great War skins get `ship` hooks later, each
  picked from rendered options as ADR-0017's symbols were. Then Fort Fisher (New Ironsides, the monitors, Brooklyn and
  the gunboats), Bunker Hill (Lively, Somerset, Falcon, Glasgow, Symmetry and the floating batteries) and New Orleans
  (Carolina and Louisiana) become ship units.
- **A ship beached or run aground.** The afloat check rejects one today.
- **Line abreast** and any formation but line ahead.
- **Landing craft** as units: Omaha's LCVPs and LCIs stay hull features, which a separate issue covers.
- **A sinking drawn as such.** A ship sunk is its unit's strength falling, with a fallen marker.
