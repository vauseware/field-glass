# Unit links

A unit's short name in a chapter's story is a link, in the caption strip and in the open row of the drawer's chapter list. It reads as the story's text with a dotted underline. A click, or Enter or Space with the keyboard's focus on it, turns Follow action off, eases the camera until the unit sits at the centre of the clear rect, and opens the unit's card. The camera holds where the unit stood. See ADR-0019.

## Sub-features

- `ul-match` links a unit's `short` name of four characters or more, as a whole word, case-sensitive, the longest name first; a possessive's "'s" stays outside the link (`storyLinks` in `sim.js`, checked by `npm run check`).
- `ul-caption` is `#cap-text > p:not([hidden]) .unit-link`, the names on the caption page that shows; `ul-drawer` is `#chapter-list .ch.on .unit-link`, the names in the open row's story.
- `ul-click` turns Follow off, opens `#card` on the unit and flies the camera: the unit lands within 3 px of the clear rect's centre, zoomed in until its body is about 120 px long, never out and never past zoom 12. Near a map edge the aim is clamped to the map. `fg.state()` gives `flying`, `clear` (the clear rect) and `selected` (the unit's id).
- `ul-keys` reaches a name with Tab, shows the page's focus ring, and flies on Enter or Space; Space on a name does not start play.
- `ul-hold` keeps the camera where the unit stood while the battle plays on. A drag, the wheel, a pinch, or Follow turned back on (its switch, `f` or a chapter row) ends a flight. A seek does not.
- `ul-off` makes a name whose units are all off the field a `disabled` button with no underline: Tab skips it and a click does nothing. It is a link again once a unit is on the field.
- `ul-shared` sends a name several units share to the one on the field nearest the current chapter's focus (`at`); with no `at`, to the first on the field (`linkTarget` in `sim.js`).
- `ul-still` cuts to the unit under reduced motion, with no flight.
- `ul-paging` keeps the caption's pages as plain text gives them.
- `ul-dress` gives a name the story's face, size, case and colour in every skin, with no button dress, the same width as plain text; a hover draws the underline solid in the skin's accent.

## How to get to it (user POV)

- Open a battle at a chapter that names a unit, such as `#antietam@1862-09-17T08:00`, and click an underlined name in the caption strip.
- Open the drawer with the info button and click an underlined name in the open chapter's story.
- Press Tab until a name has the focus ring, then Enter or Space.

## Driving it with fg.sh

Preconditions:

- The baseline from `README.md` holds.

- **Whole journey.** Run `bash .claude/skills/verify-field-glass/fg.sh drive <dir> .claude/skills/verify-field-glass/journeys/unit-links.cjs`. Every line is `PASS`. `<dir>/unit-links-1-caption-click.png` shows Tyndale's brigade at the centre of the clear rect with its card, `-2-focus.png` the focus ring, `-3-drawer-click.png` a click in the drawer, `-4-off-field.png` and `-4-on-field.png` Tarleton's name as text and then as a link, `-6-drag.png` a flight a drag ended, and `-9-<skin>-caption.png` and `-9-<skin>-drawer.png` each skin's names, the drawer's first one hovered.
- **A chapter with a name on its first page for each skin.** `cowpens@07:03`, `chippawa@17:30`, `antietam@1862-09-17T08:00`, `somme@1916-07-01T09:08` and `bastogne@1944-12-18T23:00`.
- **A name off the field.** `cowpens@06:52`: "Tarleton" is disabled, "Ogilvie" is a link.
- **A shared name.** `bastogne@1944-12-19T14:00`: "Ryerson" names two units, and the second is nearer the focus.

## Gotchas

- A bare or `@time` link opens with the drawer open and Follow on. Wait about 1.5 s for Follow to settle before reading the camera, or the move you measure is Follow's.
- Wait for `fg.state().flying` to be false before reading where the unit landed. A flight takes a second or two.
- After a click the pointer rests on the name, so it shows its hover dress in the screenshot.
- A name is a button and never wraps. To compare its width with plain text, give the plain text `white-space: nowrap`.
- The first card a page opens loads a bold face, and the caption re-pages when it arrives. The same pages keep their elements, so a handle to a name stays good.
- The caption turns its pages as the battle plays, or with the voice on a narrated battle. Drive the links paused.
- A mouse click leaves focus on the name, a button, so Space then flies to it again instead of playing. Blur first.
- With Follow off after a click, a narrated line no longer holds the clock, and it is cut off when play enters the next chapter.
