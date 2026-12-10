# ADR-0037: The tilted view shows a coarse band of real ground round the map

**Status:** accepted, 2026-12-10

## Context

Immersive mode's tilted view never shows past the map's edge (ADR-0030). Near the edge it lowers its tilt to as little
as 30° (ADR-0036), and where that still looks past the edge it slides away from Follow's camera. So action at the
map's edge can never sit where Follow put it: there is no ground beyond the edge to put round it. ADR-0030 named "real
ground and map beyond the map's edge" as a later decision. It weighed a wider `terrain.json` and a wider baked layer
for every battle, and called that a large change. #307 asked for a cheaper form.

Each battle's `terrain.json` covers exactly its map square. `validate` and many `make.py` files depend on that, and
each skin bakes its map onto one image of that square. In 19 battles the `features` already run past the edge
(Gettysburg's roads by up to 3.7 km).

## Decision

- **A separate, coarse file, for the tilted view only.** `battles/<id>/band.json` is a grid in `terrain.json`'s own
  format, fetched by `tools/fetch_terrain.py` from the same source, on the battle's `origin`, 256 cells a side. It is
  wider than the map and centred on it. `terrain.json`, the baked map, every `make.py` and the flat map do not change.
  A battle without the file looks and behaves exactly as before.
- **`validate` checks it.** It fails a band whose `origin` is missing or not the map's (the origin is what centres it),
  whose grid is not square, has fewer than 2 cells a side, a spacing of 0 or less, or a height that is not a number, or
  which is not wider than the map by two of its cells a side. `npm run check` also fails one of 1 MB
  or more, and sets `band: true` on the battle's entry in `battles/index.json`. The page fetches the file only for a
  battle with that flag, and only when it first builds the tilted view.
- **The band is a ring of mesh that meets the map's rim vertex for vertex.** `bandGround` in `sim.js` builds its grid,
  and `view3d.js` and the motion audit both use it. Its lines are the map mesh's own across the map and up to 64 even
  steps across the band on each side, less the cells over the map. So the two meshes
  share every vertex on the rim: no crack and no step. Within three band cells of the edge the band's height is eased
  onto the map's height at the nearest point of the edge, so a small difference between the two grids never shows as a
  cliff. Water at or below the battle's `water` lies flat, as on the map, and is not eased. The shared rim vertices share
  one normal, so the light does not change at the seam. Off the map, the height of the ground for picking a point, for
  the height the camera looks at and for the rim heights `tiltFit` allows for is the mesh's own triangles, so what the
  view draws and what it measures are one surface.
- **The band is plain relief in the skin's colours, and the lines the data already has.** `bandLayer` in
  `themes/paint.js` draws one canvas over the band: each cell coloured by the skin's new `band` hook from its height (as
  a share of the map's own range, so the colours match at the edge), its hillshade and the water level, and the water
  in the skin's water colour. Over that, the skin's own `feature` draws the static lines of the battle's features that
  run past the map's edge, at the width they have on the map (the hook's `scale`, where a skin bakes its features at
  another scale, as the Civil War survey does). No woods, fields, towns or contours: the data has none
  out there (ADR-0001). Each skin chooses its colours (ADR-0002). Four reuse their map's relief recipe; the Civil War
  survey tones its sheet a third of the way to its fields' wash, because its maps are mostly fields and plain relief
  beside them read as a hard white edge.
- **The band fades to the skin's paper at its outer edge, and the fade replaces the wall.** The outer quarter of the
  band's width on each side fades to `paper`. A battle with a band has no wall at the map's edge: the map's rim is the
  band's inner edge, and the band's outer edge is paper. The band also comes in with the tilt, from paper overhead, so
  the change from the flat map, whose margin is the skin's, is still one smooth move.
- **`tiltFit` keeps the view over the band, short of the fade.** `tiltKeep` in `sim.js` gives the side of the square
  the view keeps to: the band less its fade, or the map without a band. `view3d.js` passes it to `tiltFit`, `tiltAim`
  and `tiltShow` where it passed the map's extent. The rise and fall of the ground on that square's rim is allowed for
  as ADR-0030 has it, with the rim of the band (`bandGround`). Nothing else in those functions changes.
- **The band's width is measured per battle.** It is the least that lets every Follow frame keep the full tilt and
  Follow's own camera in `node tools/motion-audit.mjs --tilted`, which now reads `band.json`. Half the map's width on
  each side, as #307 suggested, was not quite enough for Saratoga and Gettysburg, whose high ground on the band's rim
  brings the view in. The five pilots use a band 2.15 times the map's width (Bastogne 1.9 times): 0.575 and 0.45 of the
  map's width on each side.
- **Five pilots, one per war:** Saratoga, Lundy's Lane, Gettysburg, the Somme and Bastogne. The other 42 battles get a
  band in a rollout issue after this.
- **The 2D camera does not change.** Follow, `clampCam` and `followAim` still keep the flat frame on the map. The band
  lets the tilted view show that frame as it is.

What this changes in earlier ADRs:

- **ADR-0028**: "The field ends in a wall at its edge" holds only for a battle without a band. With one, the band ends
  in a fade to paper, and there is no wall.
- **ADR-0030**: "The tilted view shows the nearest camera whose whole view lands on the map" reads "on the map, or on
  its band short of the fade" for a battle with a band. The rest stands, including the blend of the 2D and the fitted
  camera as the view tilts, and the drag that starts from the camera shown.
- **ADR-0036**: the floor and the rates are unchanged. In a battle with a band wide enough, `tiltAim` gives the full
  tilt on every Follow frame, so the floor is not reached. ADR-0036 asked for the floor to be looked at again when the
  band lands: it stays, for the 42 battles without a band.

## Consequences

- `node tools/motion-audit.mjs --tilted` at 1536 × 830, on 2026-12-10:
  - In the five pilots, over 316,134 Follow frames, no frame slides and none lowers its tilt: the camera shown is
    Follow's own at 50° on every frame. Before, the full tilt would have slid 22,562 of Saratoga's 25,370 frames,
    35,247 of Lundy's Lane's 39,067, 64,133 of Gettysburg's 94,138, 37,042 of the Somme's 91,132 and 30,259 of
    Bastogne's 66,427. The tilt was lowered on 7% to 45% of each battle's frames, and the camera shown was still up to
    1,394 m (Saratoga), 1,714 m (Lundy's Lane), 2,466 m (Gettysburg), 6,724 m (the Somme) and 4,724 m (Bastogne) from
    Follow's.
  - With each pilot's kept square 3% smaller, still no frame slides. So the widths have a small margin, not a large one.
  - In the other 42 battles every number, and every frame named under the table, is the same as before.
- In the page (`immersive-band.cjs`), on a Follow frame at the map's edge in each pilot, the view holds 50°, the camera
  shown is within 0.1 m of Follow's, and every point of the window's border lands on the band short of its fade. On
  the build before this change the same frames showed a camera 1.1 km (Saratoga) to 5.0 km (the Somme) from Follow's,
  and Bastogne's tilt was at the floor.
- `bash tools/bench.sh 'gettysburg@1863-07-03T15:20,warp,immersive'` measures the tilted view's frame. On the Mac mini's
  GPU it went from 5.66 to 5.86 ms (4% more), and at 1 July 10:30 from 5.00 to 4.66 ms, where the band lets the view
  stand further back over less detailed ground. The ring adds about 82,000 cells to Gettysburg's 65,536, and one
  2048-px canvas drawn once.
- Each band file is 355 to 394 kB.
- The band shows what the map does not: country with no woods, fields or towns, where the map has them. So the map's
  edge is visible as a change of detail. That is the record's edge, and it is meant to show (ADR-0001).
- The band's colours depend on the map's own height range. Ground far above or below it takes the top or the bottom of
  the skin's ramp.
- Water in the band is all ground at or below the battle's `water` level. Where a battle sets that level to flatten a
  river in a gorge, lower ground beyond the map would be drawn as water too. None of the pilots has such ground, but a
  rollout must look at each battle's band. Where water in the band meets dry ground on the map's rim, the triangle
  between them slopes: the water is not eased up to the map.
- A new skin needs a `band` hook only if a battle in its war gets a band.
