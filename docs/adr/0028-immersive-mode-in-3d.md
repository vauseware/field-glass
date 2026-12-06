# ADR-0028: Immersive mode tilts the view and stands the units up

**Status:** accepted, 2026-12-06

## Context

Immersive mode (ADR-0015) hides every panel and leaves only the map, seen from straight overhead. Dave asked on
2026-12-06 for it to go further: the view shifts from overhead to a lower angle, and the terrain and the units take
on a 3D quality, drawn with three.js. He set four limits:

- Each war's skin keeps its look and feel.
- The skin's own objects get the 3D treatment. No new set of models replaces them.
- Follow the action still decides what the view shows.
- The angled view lives in the existing immersive mode.

Every battle already ships its elevation (`terrain.json`), and each skin already bakes its whole map into one layer.
But the page is Canvas 2D with no framework (AGENTS.md), five skins draw their units as flat map symbols (ADR-0017),
and the camera, the opening shot (ADR-0009) and Follow (ADR-0016, ADR-0018) all reason about a flat map.

A spike on 2026-12-06 (`view3d.js`, behind `?3d`) tried the cheapest build that meets the four limits. It rendered
Cowpens, Kings Mountain, Gettysburg and Omaha Beach in three skins at 60 frames a second in headless Chrome on the
Mac mini's GPU. No skin's code changed.

## Decision

- **The 3D view is a second way to show the same frame, not a second renderer.** `app.js` draws the frame it always
  draws, in three parts, onto three square canvases that look straight down: the ground, the units, and what floats
  over them (smoke, names, aircraft, muzzle flashes). `view3d.js` puts those canvases into a three.js scene. A skin
  draws once and never knows which view shows it. The skin hook contract in `themes.js` does not change.
- **The ground is the skin's map, draped over the elevation.** The mesh is the battle's `terrain.json`, at most 256
  cells a side. Near the action it wears the live ground canvas. Further out it wears the skin's baked layer. The
  field ends in a wall at its edge, so it reads as a table and not a floating sheet.
- **A unit is a solid block with the skin's own drawing as its top.** The unit canvas repeats at rising heights, and
  the lower copies are darkened as the block's sides. The block casts a shadow to the south-east, because the skins'
  hillshade is lit from the north-west. A block is about 9 px tall at the middle of the view at any zoom. It is a map
  symbol with thickness. Its height says nothing about the unit, and no figures, horses or guns are modelled: the
  sources do not give that detail (ADR-0001).
- **Heights are exaggerated 3 times, the same for every battle.** At true scale most fields look flat from a low
  angle: Cowpens rises 33 m across 2 km. One fixed factor keeps the battles comparable. The legend says so in immersive
  mode's own words: "Heights are drawn 3 times too tall."
- **The 2D camera stays in charge.** Follow, the opening shot, a story link's flight and a drag all move the 2D
  camera as they do now. The 3D camera looks at the same point from the same distance, from the south, 50° off
  overhead. North stays up the screen. The view never rotates, so a name or a compass rose never needs to turn.
- **Entering immersive mode tilts the view over 1.6 s, and leaving tilts it back.** The blocks rise as the view
  tilts, so the change from the flat map is one smooth move. Under reduced motion both change at once.
- **Immersive mode is 3D by default, with a switch.** Settings gets **3D in immersive mode**, on by default and kept
  in `localStorage` with the other preferences. With it off, or where the browser has no WebGL, immersive mode is the
  overhead view of ADR-0015, unchanged.
- **three.js is vendored, not bundled.** `vendor/three/` holds the two ES module files of one release and its
  licence, listed in `THIRD_PARTY.md`. The page imports it only when the 3D view first opens, so a visitor who never
  enters immersive mode never downloads it. There is still no build step for the page. This is the one library the
  page loads; another needs its own ADR.

What this changes in earlier ADRs:

- **ADR-0015** said immersive mode is CSS only and changes nothing but the panels. It now also changes the view. The
  rest stands: play runs on, and leaving restores every panel as it was.
- **ADR-0017's marks** are drawn as before. They are now also the tops of blocks.

## Before it ships

The spike leaves these undone. Each is part of this decision, not a later option:

- **Names stand upright.** A name lying flat on tilted ground is hard to read. Names are drawn as cards that face the
  viewer, above their units.
- **A click picks a unit.** The pointer is cast onto the ground to find the unit under it, so the card and the story
  links work in the 3D view.
- **Night and weather reach the whole field.** The ground beyond the live canvas darkens and tints with the rest.
- **Units far from the action show.** The live canvases cover the whole ground the camera sees, out to the fog.
- **It is checked on a laptop with integrated graphics.** Below 30 frames a second there, the 3D view draws fewer
  block sides and smaller canvases before it is allowed to ship.
- **A journey covers it:** enter, tilt, play on, leave, and the switch off. The README documents the switch and shows
  a screenshot. The `?3d` flag goes.

## Consequences

- Every skin and every battle gets the 3D view at once, and a new skin or battle gets it for nothing. A new engine
  feature that draws through the skin hooks appears in it without more work. Ships, airborne drops, landings and caves
  already do.
- The 3D treatment is the same for every object: thickness. A ship is a ship-shaped slab and a tank a tank-shaped
  slab. A richer treatment for one kind of object, such as canopies that hang in the air, is a new decision.
- Aircraft, smoke and names share one floating canvas at one height. An air strike flies level with the smoke.
- The opening shot's formal check (ADR-0009) still holds, because it proves a property of the 2D camera. It says
  nothing about what the tilted view shows at the edges. The tilted view shows more ground to the north of the action
  and less to the south than the overhead view.
- Headless Chrome on the Mac mini renders WebGL on its GPU through puppeteer, so journeys can take 3D screenshots.
  `~/bin/shot.sh` cannot: it times out on the 3D view. `tools/bench.sh` measures only the 2D draw.
- The page gains about 700 kB of script (about 170 kB compressed), loaded on demand.
- Exaggerated height is a distortion the map did not have. The legend states it, and the overhead view stays the
  reference.
