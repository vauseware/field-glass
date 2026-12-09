# ADR-0032: Immersive mode keeps the card, the clock, Settings, chapter titles and captions

**Status:** accepted, 2026-12-09

## Context

ADR-0015 made immersive mode "only the map": one CSS rule hid every panel and the chapter title. ADR-0028 then tilted
the view and stood the units up. Dave watched it and asked for more than the map (#299):

> clicking on a unit in Immersive mode shows its card with a 3D treatment of the theme's card style. Immersive mode
> should show the clock. Immersive mode should have settings card and chapter titles. Immersive mode should show
> captions, though less prominent perhaps on an opaque background.

A click on a unit already chose it, but its card did not show. Settings opened only from the gear on the bar, which
immersive mode hides, and no key opened it. The clock card would meet **Leave immersive**, which sat in the clock's
corner (ADR-0021).

Dave decided the open questions on 2026-12-09, in the issue's "Decisions" comment. The card is the skin's own DOM card
with depth, not a card drawn in the 3D scene.

## Decision

- **What stays.** In immersive mode the clock card, the unit card, Settings, the caption strip and the chapter title
  show. The drawer, the bar, the hover tip and the tick tip hide, as before. The rule names what stays, so a new panel
  hides by default.
- **They float.** The overlays do not count in Follow's framing. `measureSafe` gives the camera the whole window in
  immersive mode, as before, so the opening shot's landing (ADR-0009) and the tilted view's fit (ADR-0030) do not
  change. A journey reads `fg.state().clear` with every overlay up and finds the whole window.
- **The card keeps off the other overlays.** The same measure gives the card the biggest room that is clear of the
  clock, the caption and the corner controls. In the tilted view the card rides beside the unit where the view shows
  it, not where the flat map has it.
- **The card has depth.** It is the skin's own card, leaned back 12° in perspective like the ground, on a thicker edge
  (three 2 px steps in a dark shade of the skin's rule) with a soft shadow under it. It looks the same with 3D in
  immersive mode on or off. The lean is a CSS `transform`. `placeCard` moves the card with the `translate` property, so
  the two compose.
- **The way out moves to the top left,** where the title chip sits outside immersive mode. The clock keeps its corner.
  A gear for Settings sits beside **Leave immersive**, and Settings opens under the two of them. Both buttons fade
  after 3 s idle as the way out did (ADR-0015). The overlays do not fade.
- **A key for Settings.** `s` opens and closes Settings anywhere in a battle, and `SHORTCUTS` lists it. Turning
  **3D in immersive mode** off from inside immersive mode starts the tilt back at once.
- **Quieter captions.** In immersive mode the strip sits at the foot of the window, 720 px wide at most, not 900. Its
  text is 17 px, not 20, and its head line 16 px; the Second World War sheet, already at 17 px, goes to 16. Its
  background is the skin's panel paper made solid: `--panel-bg` where the skin sets one, else `--paper-solid`. It
  follows the **Captions** switch as before.
- **Chapter titles** keep the skin's paper band and sit just above the caption strip, or above where the bar was when
  Captions is off.
- **Esc** still leaves immersive mode before it closes Settings, the drawer or the card, and leaving still restores
  every panel as it was. A click on the gear or on **Leave immersive** does not close an open Settings.

What this changes in earlier ADRs:

- **ADR-0015** said immersive mode hides every panel and leaves only the map. It now keeps the overlays above. Its
  framing rule stands: Follow frames the whole window.
- **ADR-0021** put the way out at the top right. It is now at the top left, with a gear beside it.
- **ADR-0028**'s "a click on a unit works as on the flat map" now also shows the card.

## Consequences

- The overlays cover some of the map. At 1536 x 830 the clock takes the top right corner and the caption about the
  foot's middle half. Follow frames under them, so a unit at the foot of a Follow frame can sit under the caption. A
  drag, the Captions switch or leaving immersive mode shows it.
- With the overlays off the camera's rect, a card can no longer cover the caption or the clock, but it can cover the
  chapter title for the 3.6 s it shows.
- The skins' bottom-corner scales and roses now avoid the clock and the caption when 3D is off (`V.avoid` keeps the
  overlays that show).
- A viewer who knew **Leave immersive** at the top right finds it at the top left.
- `immersive-overlays.cjs` checks all of this in every skin, with 3D on and off.
