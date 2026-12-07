# ADR-0030: The tilted view keeps to the map

**Status:** accepted, 2026-12-06

## Context

Immersive mode tilts the view 50° off overhead (ADR-0028). Dave looked at it on 2026-12-06 and said: "maps needs to be
expanded in Immersive Mode so they reach the edge of the viewport". Bare paper showed between the map's edge and the
edge of the window.

The cause is the shape of the tilted view, not the size of a canvas or a texture. The 3D ground is the battle's map
square and nothing more. ADR-0028 put the 3D camera at the same point and distance as the 2D camera. From there the
tilted view takes in more ground than the flat one: in a 1536 by 830 window its far edge is 1.47 times as wide and it
reaches 1.73 times as deep, most of that to the north. So a camera that is in bounds on the flat map looks past the
edge when tilted. Measured in headless Chrome before this change:

- On the opening shot's whole field, the map was a slab in the middle of the window with paper on every side.
- On an ordinary Follow frame (Cowpens at 07:30, Gettysburg on 3 July at 15:20) paper showed in one or both top corners.
- Only a close frame, well inside the map, had no gap.

The flat map already has a rule for this. Follow never frames wider than the map filling the window, and crops a box
that is too big "rather than showing bare edges" (`followAim`). The tilted view had no such rule.

## Decision

- **The tilted view shows the nearest camera whose whole view lands on the map.** `tiltFit` in `sim.js` takes the 2D
  camera and gives that camera back. If the view is wider or deeper than the map, it comes closer until it fits.
  Then it slides until its four corners are over the map. A camera that already keeps to the map is not changed.
- **The 2D camera is not touched.** Follow, the opening shot and a story link's flight move it as before, and the
  flat map shows it as before. Only the 3D camera in `view3d.js` takes the fitted one. The rule of ADR-0028 now reads:
  the 3D camera looks at the same point from the same distance, where that view keeps to the map.
- **The rule comes in with the tilt.** While the view tilts in or out, the camera shown is a blend of the 2D camera
  and the fitted one, by how far the view has tilted. Overhead it is the 2D camera, so the change from the flat map
  is still one smooth move. At the full tilt it is the fitted camera.
- **A drag or a zoom starts from the camera shown.** When the viewer drags, pinches or turns the wheel in the tilted
  view, the 2D camera first takes the fitted camera's place. So the first of the move is never lost in the gap
  between the two, and zooming out stops where the map still fills the window.
- **The ground's rise and fall is allowed for.** The view must be over the map at the height of the lowest ground on
  the map's rim and at the height of the highest. A ray that is over the map at both meets the ground before it
  leaves the map. The view also stays half a ground cell inside the edge.

Three other ways were weighed and not taken:

- **Ground beyond the map that wears the skin's margin.** The 3D view would then match the flat map zoomed right out:
  a sheet on a table. That still shows paper to the edge of the window, which is what Dave asked to be rid of.
- **Real ground and map beyond the map's edge.** This needs a wider `terrain.json` for each of the 47 battles, a
  wider baked layer in each of the five skins, and features drawn out to the new edge. It is the only way to see the
  whole field tilted with ground to the horizon. It is a large change and a later decision.
- **Mirrored or stretched ground at the edge.** It would draw country that is not there (ADR-0001).

## Consequences

- At the full tilt the map reaches every edge of the window, at every camera the app can reach: Follow, the opening
  shot, a flight, a drag and the wheel. Checked on all 47 battles at their widest frame.
- The tilted view never shows the whole field. At its widest, the far edge of the view spans the map from west to
  east and the view takes in about half of the map's area. That is 2.7 to 3.5 times closer than the whole map on the
  flat view in a 1536 by 830 window; higher ground on the rim brings it closer.
- A Follow frame wider than that is cropped. Units on the flanks, mostly to the south-east and south-west, can be out
  of view. A drag or the flat map shows them. The opening shot's first beat shows the widest tilted view, not the
  whole field.
- At the widest view the camera cannot pan east or west, because the far edge already spans the map.
- The wall at the map's edge (ADR-0028) now shows only while the view tilts.
- Overhead, nothing changes: the flat map and immersive mode with **3D in immersive mode** off still show the skin's
  margin when zoomed right out.
- The opening shot's formal check (ADR-0009) is not affected. It proves a property of the 2D camera.
- No more ground or texture is drawn. The cost is one small search for the distance on a frame that does not fit.
