# ADR-0031: What flies keeps its shape in immersive mode, and its shadow lies on the ground

**Status:** accepted, 2026-12-06

## Context

Immersive mode's tilted view (ADR-0028) drapes the frame over the battle's elevation. It put smoke, muzzle flashes
and everything the skin's `air` hook draws on one canvas, and floated that canvas a fixed height above the ground
mesh. ADR-0028 named the result: "Aircraft, smoke and names share one floating canvas at one height."

So an aircraft followed every hill and valley under it. Over the escarpment at Saint-Mihiel a bomber bent across
the slope like a decal, and each of the three in a flight had a different shape. Its shadow floated in the air beside
it. The men of an airborne drop, their spent chutes and their landed gliders floated above the ground too.

Dave asked on 2026-12-06 for two things. Aircraft must not morph to follow the terrain. Aircraft shadows must morph
to follow the terrain.

The skin draws an aircraft and its shadow in one `air` call, and a skin never knows which view shows it (ADR-0002,
ADR-0028). The view cannot tell a shadow from an aircraft in a finished canvas.

## Decision

- **The `air` hook draws in layers.** It takes a sixth argument, `layer`. 0 draws all of it, as before. 1 draws only
  what lies on the ground: shadows, spent chutes, landed gliders and the men walking in. 2 draws only what flies:
  aircraft, tugs and their tow ropes, gliders in the air and open canopies. Layer 1 then layer 2 must draw what layer 0
  draws. `tools/check.mjs` holds each skin to that. The skin is told which layer to draw, not which view it is in.
- **The flat map calls layer 0.** It draws what it drew before, call for call.
- **The 3D view gets a fourth canvas for what flies.** Layer 1 goes onto the ground canvas, so a shadow is draped
  over the relief and shaded with it. Layer 2 goes onto the fourth canvas. `view3d.js` shows that canvas on a level
  sheet, not on the ground mesh, so every aircraft has the shape the skin drew.
- **The sheet lies clear of the highest ground the aircraft cross.** `sim.js` `airGround` gives the ground an air
  feature flies over: an air strike's run through its target on its heading, 8 spreads each way, and a drop's zone.
  The sheet lies above the highest point of that ground, by 4 unit heights (about 36 px at the middle of the view).
  With several air features up at once, the highest one sets it. The gap between an aircraft and its shadow then
  grows over a valley and closes over a hill, which is what makes the aircraft read as flying.
- **The sheet rises as the view tilts.** Overhead it lies at the height the camera looks at, where the flat map has
  the aircraft. There is no jump on the way into immersive mode or out of it.
- **The sheet is drawn over everything.** A hill nearer the camera does not hide an aircraft or cut it in two. The
  aircraft is a symbol at a fixed size in pixels, as a unit's sign is, and a symbol half sunk in a hillside reads as
  a fault.
- **The fourth canvas costs nothing while nothing flies.** It is drawn and sent to the graphics card only on frames
  with an air strike or a drop under way.

**Rejected: a height for each aircraft.** Each canopy and glider has its own height in `sim.dropAt`, and a sheet has
one. Giving each object its own height means the view places every aircraft itself, with its own geometry. That is
the "richer treatment" ADR-0028 left for a new decision. It is not needed to stop the morphing.

**Rejected: the view finds the shadows itself.** The view could lay a copy of the aircraft canvas on the ground as a
shadow, as it does for the unit blocks. But the skin's own shadow would still fly beside the aircraft, and the men
and landed gliders would still float.

## Consequences

- An aircraft flies level, and higher above low ground than before. Past Mount Suribachi it is drawn well above the
  beach. Its shadow marks the place on the map it is over.
- A canopy or a glider stays at the sheet's height until it lands. On landing it leaves the sheet, and the chute, the
  glider or the man appears on the ground below it. Over flat ground that step is about 28 px on the screen.
- Aircraft hold their height above ground that is not in `airGround`: a transport's run in before the zone, a
  wingman's track beside the leader's. Where that ground is higher than the sheet, the aircraft is still drawn over
  it.
- The men of a drop now walk on the ground, under the unit blocks. In the flat map they still draw over the unit
  labels (ADR-0011).
- Smoke and muzzle flashes stay on the floating canvas, draped at their fixed height. Smoke rises from the ground, so
  it follows the ground.
- A third skin that draws aircraft must honour `layer`. One that ignores it draws everything twice in the 3D view,
  and the check fails it.
- While aircraft are up, the 3D view draws and uploads one more canvas of 2048 px a side. In headless Chrome on the
  Mac mini's GPU the view held 60 frames a second with it, also with the CPU slowed 6 times. It has not been measured
  on a laptop with integrated graphics. The view still steps its quality down below 30 frames a second (ADR-0028).
- In a window taller than it is wide, an aircraft far above the ground can leave the canvas at the bottom edge of the
  window before it leaves the window. Laptops, the target, are wider than tall.
- `tools/bench.sh` still measures only the flat draw, which did not change.
