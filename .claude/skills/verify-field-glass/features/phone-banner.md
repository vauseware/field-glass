# Phone banner

Phones are out of scope (ADR-0012). A window 640 px wide or less shows a banner at the top, over the start screen or a battle, in the skin's panel dress: "Field Glass is made for a desktop or laptop. Open it there for the full view and sound." **Continue anyway** hides it, and the browser keeps that choice. Wider windows never show it.

## Sub-features

- `pb-show` shows `#phone` at load when `innerWidth <= 640` and the choice is not stored.
- `pb-continue` hides it on `#phone-ok` and stores `phone-banner` = `dismissed` in `localStorage`. Blocked storage shows it again next load.
- `pb-warp` never shows it on a `,warp` screenshot link.

## How to get to it (user POV)

- Open the page, or a battle link, in a window 640 px wide or less.

## Driving it with fg.sh

Preconditions:

- The baseline from `README.md` holds.

- **Journey.** Run `bash .claude/skills/verify-field-glass/fg.sh drive <dir> .claude/skills/verify-field-glass/journeys/phone-banner.cjs`. At 390 x 844 it shows on the start screen and on `#sidi-bou-zid`, Continue anyway hides it, and it stays hidden on reload. It never shows on `#cowpens@07:30,play,warp` or at 1536 x 830.

## Gotchas

- The width and the hash are read once at load. Resizing a desktop window does not show or hide it, and a banner showing on the start screen stays up into a battle opened from the list.
- `#phone` is a `.panel` that immersive mode does not keep, so it hides there; unlike the other panels it stays visible during the opening shot.
- A first visit's dedication covers it. The journey stores `fieldglass.dedication` = `seen` first.
- This is the only phone check ADR-0012 allows. Do not add other phone viewports.
