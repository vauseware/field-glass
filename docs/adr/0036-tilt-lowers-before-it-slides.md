# ADR-0036: The tilted view lowers its tilt near the map's edge before it slides back

**Status:** accepted, 2026-12-10

## Context

Immersive mode tilts the view 50° off overhead and looks north (ADR-0028). It never shows past the map's edge
(ADR-0030): where it would, `tiltFit` slides the camera back. The tilted view reaches about 2.3 times as far ahead of
the point it looks at as the flat Follow frame reaches above its centre. So when the action is near the north edge,
the slide is large, and the action sits high and far off in the window. Follow seems to lose it. Units come within 5%
of the north edge in 24 battles (#304).

A lower tilt reaches less far ahead: about 1.7 times at 40° and 1.4 times at 30°. It also reaches less far east, west
and south. Turning the heading was weighed in #304 and not taken: only a near-full turn helps, and it turns the skins'
names and symbols upside down and lights the hills from below. Ground beyond the map's edge is #307.

## Decision

- **Near the edge the view lowers its tilt first, then slides.** `tiltAim` in `sim.js` gives the highest tilt, from
  the full 50° down to a floor of 30°, at which the 2D camera keeps to the map without moving. A camera that keeps to
  the map at 50° keeps 50°. Where even the floor does not fit, the tilt is the floor and `tiltFit` slides the camera
  as ADR-0030 says. That slide is shorter than the slide at 50°, because a lower tilt reaches less far.
- **The floor is 30°,** as #306 decided. At 30° the blocks and the relief still read as 3D, and the view reaches 1.4
  times as far ahead as the flat frame, not 2.3 times. Over all 47 battles the floor is reached, and the lower tilts
  are used, on about a fifth of Follow's frames.
- **A view too big for the map is handled as before.** Where `tiltFit` must bring the camera closer at 50°, the aim is
  50°, so the opening shot's widest view does not flatten. While the tilt shown is still on its way back up to 50°,
  `tiltShow` brings such a camera as close as 50° would, so a lower tilt never makes it slide further.
- **The tilt follows the 2D camera, eased.** The aim is worked out from the 2D camera, which Follow already eases and
  holds (ADR-0016, ADR-0018). So a unit on the edge does not pump the tilt: it pumps the tilt no more than it pumps
  Follow's frame. `easeTilt` moves the tilt shown as the aim moves, and closes any gap to it at 4 times the gap a
  second. Its speed is never more than 12° a second, and its speed changes by no more than 48° a second each second.
  Where the aim jumps (the view stops or starts being too big for the map, or the window changes shape), the tilt
  gathers speed, travels and slows down. It slows into the floor and the full tilt and never passes them.
- **A tilt jolt is a change in the tilt's speed of more than 2° a second within one 30th of a second** (60° a second
  each second). The ease cannot make one: its limit is 48°.
- **The tilt in and out scales the eased tilt.** The view's angle is the eased tilt times how far immersive mode has
  tilted in (0 to 1). Blocks rise with the same amount as before. When the view is back overhead, the ease forgets
  its state, so the next tilt in starts from its aim.
- **A drag, a pinch or the wheel starts from the camera and the tilt shown.** As ADR-0030 has it, the 2D camera first
  takes the shown camera's place. The tilt is not reset: it eases on from where it is.
- **Everything else follows the 3D camera.** Blocks, their shadows, names placed by `project`, story-link rings and
  arrows, the card and the other overlays all read the one three.js camera. None needed a change. A block keeps its
  height in metres, so at a lower tilt its sides show a little less.
- **The 2D camera does not change.** Follow, the opening shot and story-link flights move it as before. The opening
  shot's formal check (ADR-0009) is about the 2D camera and still passes.

What this changes in ADR-0030: "The tilted view shows the nearest camera whose whole view lands on the map" now
applies at the tilt the view has eased to, not at 50°. The slide comes after the tilt is lowered. The rest of
ADR-0030 stands.

## Consequences

- `node tools/motion-audit.mjs --tilted` measures this over every battle at 1536 × 830. On 2026-12-10, over 47
  battles and 2,011,621 Follow frames:
  - 484,168 frames keep to the map at the floor. Before this change 182,543 of them showed a camera more than 1 m from
    Follow's. Now 8,921 do (1.8%), all while the tilt shown is still easing toward its aim: at its aim, the camera
    shown is Follow's. A tilt that eases and never jumps cannot avoid these. The largest is 4.3 km, at Kasserine and at Bastogne.
  - The largest slide stays 14,077 m (Kasserine, a view too big for the map). 261 frames slide more than 1 m further
    than before, by 49 m at most, all at 50° with a view too big for the map. The tilt does not cause them. The view eases
    the height it looks at toward the ground under the camera it shows, and that camera's path now differs from
    before, so the two heights differ a little.
  - No tilt jolts. The tilt is below 50° on 23% of frames, never below 30°, and never faster than 12° a second.
- Near the north edge the action sits near the middle of the window. In the PR's stills, Saratoga's slide falls
  from 521 m to 11 m, and the Somme's from 1,583 m to none at 41°. Bastogne's falls from 3,516 m to 1,362 m: there
  the floor still does not fit.
- The view changes its angle by itself during play, slowly. Dave judges the feel; the floor and the rates are
  constants in `app.js` and `sim.js`.
- Ground beyond the map's edge (#307) would let the view keep more tilt near the edge. When it lands, the floor and
  this ADR are to be looked at again.
- `immersive-edge.cjs` checks it in the page: the tilt stays between 30° and 50°, never changes faster than 12° a
  second, and between the two shows Follow's own camera.
