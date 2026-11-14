# ADR-0019: Key labels by the clock, [×] closers, an icon Settings, and the way out at the top

**Status:** accepted, 2026-11-14

## Context

Dave's father watches on a laptop without help. He does not hover to find out what a control does, so a key he is
never told about is a key he never uses. ADR-0015 left the Legend as a word on the bar, a text **Close** on the drawer
and the dialogs, and **Leave immersive** at the bottom right. In immersive mode the bar is hidden, so each skin's
yardage scale drops to the window's bottom right corner (`freeCorner` in `themes/paint.js`), and the way out sat on
it. Issue #134 asked for five fixes.

## Decision

- **Labels under the clock.** A panel, `#hints`, sits under the clock card, right-aligned with it: "press K for
  keyboard shortcuts" (`#keys-label`) over "press L for Legend" (`#legend-label`). Each is a button with the key in a
  key cap; a click does what the key does. The panel takes each skin's dress, the clock card's own on the Civil War
  and War of 1812 sheets. It carries `data-clear`, so the camera frames the map below it, and immersive mode hides
  it with the other panels. `#corner` stacks the clock card and the labels; it takes no pointer itself.
- **One table of keys.** `SHORTCUTS` in `app.js` holds every key the page answers: its key, its label, what it does
  and how to run it. The keydown handler finds the row; the shortcuts panel lists the rows. A new key is one row.
  Letter keys match with or without Shift. The guards are as before: Esc runs anywhere and closes one layer a
  press, the other keys wait for a battle and leave fields and a focused button's Space alone, and `i` is ignored
  while a dialog is open.
- **The shortcuts panel** is `#keys-dlg`, a modal dialog like the Legend. `k` or its label opens it, and `k` again
  closes it. `l` opens and closes the Legend the same way. Opening one dialog closes another.
- **No Legend button.** `#legend-btn` leaves the bar. The bar reads All battles, a hairline rule, Play, the scrubber,
  Settings, Full screen and Immersive.
- **[×] closes every panel.** One rule, `.x`, makes a 44 px square button with a ×, named for what it closes: "Close
  the details" on the drawer, "Close the legend", "Close the sources" and "Close the shortcuts" on the dialogs, and
  "Close the unit card". A dialog's [×] sits in its top right corner and comes first, so it takes the focus when the
  dialog opens. Esc still closes each one. The dedication keeps its own [×].
- **Settings is a gear.** `#settings-btn` is icon only, a mask glyph like All battles and Full screen, so each skin's
  ink fills it. It keeps `aria-label="Settings"`, `aria-expanded` and `aria-controls`.
- **The way out sits top right,** where the clock card was, 16 px in from the right and 14 px down. The skins draw
  their scales and roses in a bottom corner and nothing in the top right, so it never meets them.

What this changes in ADR-0015:

- The bar loses Legend; the Legend opens from its label under the clock or `l`.
- The drawer's Close and the dialogs' Close become [×].
- Settings loses its word.
- Leave immersive moves from the bottom right to the top right.

## Consequences

- The labels add a panel to the chrome: with the drawer closed it covers 23.7% of a 1536 x 830 window on Antietam at
  8 AM, up from 21.8%. `chrome.cjs` allows 24%, up from 22%. The bar is full width either way, so dropping Legend
  and the word Settings gives no area back; it widens the scrubber instead.
- The way out now covers the Second World War sheet's top right grid figures while it shows. They are only figures;
  the scales stay clear in every skin at 1536 x 830 and 1280 x 700 (`immersive.cjs`).
- Every key but Esc now ignores a press with Cmd, Ctrl or Alt held, so a browser shortcut such as Cmd+L or Cmd+T
  does only what the browser does.
