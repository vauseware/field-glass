# Dedication

Field Glass is dedicated to James E. Vause Jr. and James Edward Vause Sr.: one paragraph each, with rank, service and units, and for the grandfather his capture at Sidi Bou Zid with the 17th Field Artillery. The text is `DEDICATION` in `splash.js`; `dedication.cjs` checks it word for word, so change both together. A first visit to the start screen opens the dedication in the middle of the screen, in the war card's dress: it and its dimmed backdrop fade in over 1.5 s, hold 5 s and fade out over 2.5 s. Close (top right of the dialog) and Esc dismiss it at once. The browser keeps that it was seen, so later visits show none. A quiet **Dedication** button at the top right of the start screen reopens it, and then it stays until closed. "Sidi Bou Zid" in the text opens that battle on "Caught on the road".

## Sub-features

- `dd-first` opens `#dedication` (a modal `<dialog>` named "Dedication") on the first start screen visit, with focus on `.close` (`aria-label` "Close"), and stores `fieldglass.dedication` = `seen` in `localStorage` as it opens. Blocked storage shows it again next load.
- `dd-timing` fades it in, holds it and fades it out by itself. The hold is a fixed 5 s.
- `dd-close` closes it at once on Close or Esc, cancelling the pending fade and auto close; focus returns to what had it.
- `dd-reopen` reopens it from `#ded-open`, at full opacity, with no auto fade.
- `dd-link` closes it and opens `#sidi-bou-zid@1943-02-14T15:00`: the battle at 1500 hrs 14 Feb, drawer open on "Caught on the road".
- `dd-still` under `prefers-reduced-motion: reduce` shows and hides it with no fade, after the same hold.
- `dd-skip` never opens it by itself on a battle link or under `,warp`, and stores nothing then, so the first start screen visit still shows it.
- `DEDICATION` in `splash.js` holds the text, one array a paragraph; a `[text, href]` pair is a link.

## How to get to it (user POV)

- Open the page for the first time, or after clearing site data.
- Click Dedication at the top right of any war's start screen.

## Driving it with fg.sh

Preconditions:

- The baseline from `README.md` holds.

- **Journey.** Run `bash .claude/skills/verify-field-glass/fg.sh drive <dir> .claude/skills/verify-field-glass/journeys/dedication.cjs` (about 90 s: it waits out two full holds and a reopened dialog). Every line is `PASS`. `<dir>/dedication-1-revolution-hold.png` and `-2-ww2-hold.png` show it mid-hold, `-3-ww2-link.png` the Dedication button, `-4-ww2-reopened.png` and `-6-reopened-<war>.png` the reopened dialog in each war's dress, `-5-sidi-bou-zid.png` the chapter its link opens.

## Gotchas

- Every fresh browser profile is a first visit, and the modal makes the rest of the start screen inert. Journeys that open a start screen call `evaluateOnNewDocument` to store `fieldglass.dedication` = `seen` before each load; a battle link never shows it, so the others need not.
- This mini reports `prefers-reduced-motion: reduce` unless a journey emulates `no-preference`, so without it the fades never run.
- `shot.sh` and `fg.sh shot` use a fresh profile too. Add `,warp` to a start screen link (`#ww2,warp`) for a still frame without the dedication.
