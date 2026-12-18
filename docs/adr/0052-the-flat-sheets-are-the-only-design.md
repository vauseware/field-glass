# ADR-0052 — The flat sheets are the only design

**Status:** accepted, 2026-12-17.

## Context

[ADR-0047](0047-selected-war-maps.md) gave every ordinary link its war's flat,
north-up sheet. The animated per-war skins stayed behind `?theme=<id>`, with
immersive mode, the tilted 3D view and three.js. Dave has used the sheets since
and decided to keep them alone. The old player was two thirds of `app.js` and
most of `index.html`'s CSS, and each change had to be checked in both designs.
A code freeze is due early in the week of 2026-12-21.

## Decision

Remove the animated player. The sheets draw every battle.

- The skins go: `themes/revolution.js`, `civil-war.js`, `war-of-1812.js`,
  `ww1.js`, `ww2.js` and `marks.js`, their CSS and their web fonts. A
  `?theme=` query is ignored.
- Immersive mode goes, with the tilted view (`view3d.js`), `vendor/three`, each
  battle's `band.json`, the `I` key and the `,immersive` flag.
- The controls that did nothing on a sheet go: the Time-lapse switch and the
  `T` key, the speed select, the centred chapter title and its `,title` flag.
  Quiet stretches are always hurried, and each chapter sets its own pace
  ([ADR-0050](0050-automatic-replay-pace.md)).
- What only a skin drew goes: smoke, muzzle flashes, the men of a unit as
  dots, casualty markers, tracks, night, and the aircraft and craft of a drop
  or a landing. `sim.js` loses the Follow camera of the old player, the tilt
  and band maths, and those per-frame plans.
- `tools/motion-audit.mjs`, `tools/formal/`, and the skills `war-skin` and
  `formal-verify-opening-landing` go: they checked the old camera and skins.

`sim.js` still plans a drop and a landing. Validation, the pace of the replay
and battle sound read those plans. The paired studies (`?study=a|b`) stay, as
[ADR-0046](0046-paired-map-studies.md) and ADR-0047 left them.

## Consequences

This supersedes the skin ADRs (0002 to 0008, 0014 to 0018, 0020), the opening
move (0009), chapter titles (0010), immersive mode and the tilted view (0028,
0030, 0031, 0033, 0036, 0037), and the parts of ADR-0011, ADR-0024, ADR-0025
and ADR-0026 that say how a skin draws a drop, a ship, a landing or a cave.
Those ADRs stay as the record.

The battle data is unchanged. Some fields now have no reader: `smoke`, a
side's colours, `wind`, `palette`, `contourInterval`, an event's `when`, a
gunfire feature's `salvo`. The README marks them. They stay in the 47 battles
until someone decides to strip them.

Two things the old player did for battle sound have no source on a sheet, as
before this change: naval gunfire salvos (`sound.js` `cue`) and the clock that
times an air strike's passes. Battle sound is left as it was for the freeze.

Old links still open their battle. A link with `,title` or `,immersive` opens
it at its start, because the flag no longer parses.
