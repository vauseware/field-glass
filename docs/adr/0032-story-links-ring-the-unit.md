# ADR-0032: A unit's name in the story rings the unit where it stands

**Status:** accepted, 2026-12-09. Supersedes the flight in ADR-0019: its "A click" and "The flight" points, and the
check of the flight in its last point. The rest of ADR-0019 stands.

## Context

ADR-0019 made a unit's name in the story a link. A click turned Follow action off, opened the unit's card and eased
the camera to the unit, zoomed in until its body was about 120 px long. Dave asked in issue #298 for the opposite: a
click should point the unit out where it stands, with a glowing, slowly pulsing ring in each war skin's style, and
should not zoom in or turn Follow action off.

The flight cost the viewer the story. Follow framed the action the chapter is about, and one click on a name threw
that frame away. To get it back the viewer had to find the Follow switch or press `f`.

The page already had a ring: the selected unit's, a plain rectangle in the skin's two `ring` colours, pulsing about
once in 2 s.

## Decision

Dave chose these on 2026-12-09 (issue #298, "Decisions" comment).

- **A click opens the card and rings the unit. The camera does not move,** and Follow action stays as it was, on or
  off. The flight (`flyTo` and its camera state) is gone.
- **One ring.** The selected unit's ring is the ring, restyled for every selection. It keeps its shape, a rectangle
  round the body. It glows in the skin's line colour and pulses slowly, once in 3 s. Under reduced motion it holds
  steady at the top of the pulse.
- **Each skin sets its colours and how strong the glow is.** The skin's `ring` is `[halo, line, glow]`: the halo,
  the line, and the blur of the glow in px. The four paper maps take 12 and the Second World War's dark map takes 16.
  The shape stays one shape for every skin. A skin hook that drew its own ring was not needed for the look Dave chose.
- **How long it holds.** A ring from a story link holds until the chapter changes, another name is clicked, or the
  map is clicked. A chapter change also closes the card the link opened. A click on another unit moves the card and
  the ring to that unit, as before. A card opened by a click on the map keeps today's rules: it closes by its [×], Esc,
  or when its unit leaves the field.
- **The flat map draws the ring over the units,** after them and before the smoke and names. In a crowd, such as the
  Cornfield at Antietam, a ring drawn before the units was mostly hidden under its neighbours.
- **An arrow points to a unit out of sight.** While the ringed unit stands off the window or under a panel (the
  chip, the clock, the caption strip or the bar), a small arrow, in the ring's colours and glow, points to it. It sits
  26 px inside the window's edge, on the line from the clear rect's centre to the unit, or at the clear rect's edge
  when a panel covers that spot. It goes when the unit comes into sight. A unit
  that is in sight but outside the clear rect, such as one beside the clock, gets no arrow: its ring shows it.
- **The tilted view** (ADR-0028) draws the ring on its ground canvas, so it lies on the ground under the unit's block.
  The arrow is a mark on the window, so it is drawn on the map's own canvas, from where the unit stands in the tilted
  view (`v3.project`). When the tilted view cannot place the unit, because it is out of sight, the flat map's
  position gives the way to point.

## Consequences

- A click on a name never moves the camera. To look closer, the viewer zooms or drags, as for any unit.
- With Follow action on, the ringed unit can leave the frame as the battle moves on. The arrow then shows the way to
  it, and the card waits at the edge of the clear rect, as it did before for a unit off screen.
- The ring is drawn on the ground canvas in the tilted view, so a unit's block stands over part of it. The ring is
  wider than the block, so its edge still shows all round.
- `fg.state()` gives `linked` (the card came from a story link) and `arrow` (where the arrow is, or null) for the
  journeys. It no longer gives `flying`.
- `unit-links.cjs` in the verify skill checks that a click leaves the camera and Follow as they were, with Follow on
  and off, playing and paused; that the ring holds and goes by the rules above; the arrow, flat and tilted; the steady
  ring under reduced motion; and each skin's ring.
