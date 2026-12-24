# Dedication

Field Glass is dedicated to J. E. Vause Jr. and J. E. Vause Sr. Each rank appears below the name. The grandfather’s dates follow his name, and “Later served with” starts a new line. A wider gap separates the two tributes. On the first visit the dedication opens over the start screen. Close and Esc dismiss it at once. **Dedication** reopens it until closed. "Sidi Bou Zid" opens that battle on "Frühlingswind".

## Sub-features

- `dd-first` opens `#dedication` (a modal `<dialog>` named "Dedication") on the first start screen visit, with focus on `.close` (`aria-label` "Close"), and stores `fieldglass.dedication` = `seen` in `localStorage` as it opens. Blocked storage shows it again next load.
- `dd-timing` fades the dialog and backdrop in over 1.5 s, holds for 30 s and fades out over 2.5 s.
- `dd-close` closes it at once on Close or Esc, cancelling the pending fade and auto close; focus returns to what had it.
- `dd-reopen` fades it in from `#ded-open` and leaves it open until dismissed.
- Revolution shows dark red on cream. If the browser blocks the march, **Play music** starts it in one click.
- `dd-link` closes it and opens `#sidi-bou-zid`: the battle at 0400 hrs 14 Feb, cover showing the start of "Frühlingswind".
- `dd-still` under `prefers-reduced-motion: reduce` shows and hides it with no fade, after the same hold.
- `dd-skip` never opens it by itself on a battle link or under `,warp`, and stores nothing then, so the first start screen visit still shows it.
- `DEDICATION` in `credits/dedication.js` holds one array per paragraph. A `[text, href]` pair is a link. Update the matching text in `dedication.cjs` when the wording changes.

## How to get to it (user POV)

- Open the page for the first time, or after clearing site data.
- Click Dedication at the top right of any war's start screen.

## Driving it with fg.sh

Preconditions:

- The baseline from `README.md` holds.

- **Journey.** Run `bash .claude/skills/verify-field-glass/fg.sh drive <dir> .claude/skills/verify-field-glass/journeys/dedication.cjs` (about two minutes). Every line is `PASS`. `<dir>/dedication-1-revolution-hold.png` and `-2-ww2-hold.png` show the first visit, `-3-ww2-link.png` the Dedication button, `-4-ww2-reopened.png` and `-6-reopened-<war>.png` the reopened dialog, `-5-sidi-bou-zid.png` the battle cover its link opens and `-7-ww2-compact.png` the 1280×700 layout.

## Gotchas

- Every fresh browser profile is a first visit, and the modal makes the rest of the start screen inert. Journeys that open a start screen call `evaluateOnNewDocument` to store `fieldglass.dedication` = `seen` before each load; a battle link never shows it, so the others need not.
- This mini reports `prefers-reduced-motion: reduce` unless a journey emulates `no-preference`, so without it the fades never run.
- `shot.sh` and `fg.sh shot` use a fresh profile too. Add `,warp` to a start screen link (`#ww2,warp`) for a still frame without the dedication.
