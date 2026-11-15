# ADR-0019: Key labels on the bar, [×] closers, an icon Settings, and the way out at the top

**Status:** accepted, 2026-11-14

## Context

Dave's father watches on a laptop without help. He does not hover to find out what a control does, so a key he is
never told about is a key he never uses. ADR-0015 left the Legend as a word on the bar, a text **Close** on the drawer
and the dialogs, and **Leave immersive** at the bottom right. In immersive mode the bar is hidden, so each skin's
yardage scale drops to the window's bottom right corner (`freeCorner` in `themes/paint.js`), and the way out sat on
it. Issue #134 asked for five fixes.

## Decision

- **Labels on the bar.** One line of small text, `#bar .keys`, sits after All battles: "K = shortcuts, L = legend".
  Each half is a button, `#keys-label` and `#legend-label`, with the key in a key cap; a click does what the key
  does. Each is named for what it opens, "Keyboard shortcuts (k)" and "Legend (l)". The line is 16 px in the
  skin's muted ink with no border or fill until hovered, and each half is 44 px high. No skin dresses them as
  buttons: the rule names both ids, so it outranks every skin's `#bar button`. A first try put the labels in a
  panel of their own under the clock card; Dave found a whole panel too much for two labels.
- **One table of keys.** `SHORTCUTS` in `app.js` holds every key the page answers: its key, its label, what it does
  and how to run it. The keydown handler finds the row; the shortcuts panel lists the rows. A new key is one row.
  Letter keys match with or without Shift. The guards are as before: Esc runs anywhere and closes one layer a
  press, the other keys wait for a battle and leave fields and a focused button's Space alone, and `i` is ignored
  while a dialog is open.
- **The shortcuts panel** is `#keys-dlg`, a modal dialog like the Legend. `k` or its label opens it, and `k` again
  closes it. `l` opens and closes the Legend the same way. Opening one dialog closes another.
- **No Legend button.** `#legend-btn` leaves the bar. The bar reads All battles, the K and L line, a hairline rule,
  Play, the scrubber, Settings, Full screen and Immersive.
- **[×] closes every panel.** One rule, `.x`, makes a 44 px square button with a ×, named for what it closes: "Close
  the details" on the drawer, "Close the legend", "Close the sources" and "Close the shortcuts" on the dialogs, and
  "Close the unit card". A dialog's [×] sits in its top right corner and comes first, so it takes the focus when the
  dialog opens. Esc still closes each one. The dedication keeps its own [×].
- **Settings is a gear.** `#settings-btn` is icon only, a mask glyph like All battles and Full screen, so each skin's
  ink fills it. It keeps `aria-label="Settings"`, `aria-expanded` and `aria-controls`.
- **The way out sits top right,** where the clock card was, 16 px in from the right and 14 px down. The skins draw
  their scales and roses in a bottom corner and nothing in the top right, so it never meets them.

What this changes in ADR-0015:

- The bar's Legend button becomes the line's "L = legend", and `l` opens it too.
- The drawer's Close and the dialogs' Close become [×].
- Settings loses its word.
- Leave immersive moves from the bottom right to the top right.

## Consequences

- The labels live on the bar, which is full width either way, so the chrome still covers 21.8% of a 1536 x 830
  window on Antietam at 8 AM with the drawer closed, under the 22% limit (`chrome.cjs`).
- The line takes room from the scrubber. On Antietam it is 866 px wide at 1536 x 830 and 610 px at 1280 x 700;
  `chrome.cjs` now asks for 850 and 590, down from 880 and 630. The Second World War sheet sets the line in
  capitals and is widest: 800 and 544 px.
- The way out now covers the Second World War sheet's top right grid figures while it shows. They are only figures;
  the scales stay clear in every skin at 1536 x 830 and 1280 x 700 (`immersive.cjs`).
- Every key but Esc now ignores a press with Cmd, Ctrl or Alt held, so a browser shortcut such as Cmd+L or Cmd+T
  does only what the browser does.
