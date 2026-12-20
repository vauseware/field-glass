# Unit links

A unit's short name in a chapter's story is a link, in the caption and in the open row of the drawer's chapter list. It reads as the story's text with a dotted underline. A click, or Enter or Space with the keyboard's focus on it, opens the unit's card and rings the unit where it stands. The camera does not move and Follow stays as it was. See ADR-0019 and ADR-0032.

## Sub-features

- `ul-match` links a unit's `short` name of four characters or more, as a whole word, case-sensitive, the longest name first; a possessive's "'s" stays outside the link (`storyLinks` in `sim.js`, checked by `npm run check`).
- `ul-caption` is `#cap-text > p:not([hidden]) .unit-link`, the names on the caption page that shows; `ul-drawer` is `#chapter-list .ch.on .unit-link`, the names in the open row's story.
- `ul-click` opens `#card` on the unit and rings it, Follow on or off, playing or paused; the camera stays where it was. `fg.state()` gives `linked` (the card came from a story link), `arrow`, `clear` (the clear rect) and `selected` (the unit's id).
- `#card-head` shows the illustration, short name and unit type. Troop emblems pair period headgear with a branch symbol. Mounted cavalry show crossed sabres and a horseshoe. Ships show their profile and class or type, including ships recorded as batteries. `#card-details` holds the full name, commander when recorded and side. `#card-live` keeps strength and state in view when the details scroll.
- `ul-keys` reaches a name with Tab, shows the page's focus ring, and points the unit out on Enter or Space; Space on a name does not start play.
- `ul-hold` keeps the ring through play until the chapter changes, another name is clicked, or the bare map is clicked. A chapter change and a click on the bare map also close the card the link opened.
- `ul-arrow` puts a small arrow 26 px inside the window's edge (the clear rect's edge where the margin covers that spot), pointing to the ringed unit, while the unit is off the window or under the margin. A unit in sight gets none. `fg.state().arrow` is where it is, or null.
- `ul-ring` is the one ring: a steady circle in the sheet's own ink, drawn over the units round the chosen one. It does not pulse. Only the narrator's ring moves (`narration.md`).
- `ul-off` makes a name whose units are all off the field a `disabled` button with no underline: Tab skips it and a click does nothing. It is a link again once a unit is on the field.
- `ul-shared` sends a name several units share to the one on the field nearest the current chapter's focus (`at`); with no `at`, to the first on the field (`linkTarget` in `sim.js`).
- `ul-paging` keeps the caption's pages as plain text gives them.
- `ul-dress` gives a name the story's face, size, case and colour on every sheet, with no button dress, the same width as plain text; a hover draws the underline solid in the sheet's accent.

## How to get to it (user POV)

- Open a battle at a chapter whose caption names a unit, such as `#cowpens@07:30`, and click an underlined name in the caption.
- Open the drawer with Chapters and click an underlined name in the open chapter's story.
- Press Tab until a name has the focus ring, then Enter or Space.

## Driving it with fg.sh

Preconditions:

- The baseline from `README.md` holds.

- **Sheet cards.** Run `bash .claude/skills/verify-field-glass/fg.sh drive <dir> .claude/skills/verify-field-glass/journeys/sheet-cards.cjs`. Compare the five branch emblems and three cavalry cards at Cowpens, the German headgear in 1914 and 1918 and both armies at Tarawa. Compare the gun carriages at Chancellorsville, the Mark V and Whippet at Amiens and the Sherman and Tiger at Sidi Bou Zid. Compare the monitors at Fort Fisher and the destroyers at Tarawa and Omaha. Check that the schooner Carolina counts men and McCook counts ships. The 82nd at Celles is armoured reconnaissance. Check Graham’s brigade in `atlas-graham.png` and compare `situation-g1ar.png` with `withdrawing.png` after a step forward. `unit-card.cjs` checks the card's place: off its unit on a leader line, clear of the units round it, the margin and the bar.

- **Whole journey.** Run `bash .claude/skills/verify-field-glass/fg.sh drive <dir> .claude/skills/verify-field-glass/journeys/unit-links.cjs`. Every line is `PASS`. `<dir>/unit-links-1-caption-click.png` shows Howard's light infantry ringed with its card, `-3-focus.png` the focus ring, `-4-drawer-click.png` a click in the drawer, `-5-off-field.png` and `-5-on-field.png` Tarleton's name as text and then as a link, `-7-map-click.png` the card closed by a click on the map, `-8-arrow.png` the arrow to a unit under the margin, `-9-ring.png` the ring, and `-11-<sheet>-ring.png`, `-11-<sheet>-caption.png` and `-11-<sheet>-drawer.png` each sheet's ring and names (folio, admiralty, atlas, trench, situation).
- **A caption that names units, for each sheet.** `cowpens@07:03`, `chippawa@17:30`, `antietam@1862-09-17T06:30`, `somme@1916-07-01T09:08` and `bastogne@1944-12-18T23:00`. The caption shows the narration script, so a name in the drawer's reference text may not be in the caption.
- **A name off the field.** `cowpens@06:52`: "Tarleton" is disabled, "Ogilvie" is a link. Tarleton rides on at 7:58:30, half a minute into "Tarleton's last charge", so step forward before you read his name there.
- **A shared name.** `bastogne@1944-12-19T14:00`: "Ryerson" names two units, and the second is nearer the focus.

## Gotchas

- An `@time` link opens with the drawer open and Follow on. Wait until the camera holds still for 30 frames before reading it, or the move you measure is Follow's.
- To see whether the ring is drawn, read the `#map` canvas round the unit with the unit chosen and with none, paused with Follow off.
- Near a map's edge a drag stops at the edge. Zoom in before dragging a unit off screen, and start the drag on bare map, not on the card.
- After a click the pointer rests on the name, so it shows its hover dress in the screenshot.
- A name is a button and never wraps. To compare its width with plain text, give the plain text `white-space: nowrap`.
- The first card a page opens loads a bold face, and the caption re-pages when it arrives. The same pages keep their elements, so a handle to a name stays good.
- The caption turns its pages as the battle plays, or with the voice on a narrated battle. Drive the links paused.
- A mouse click leaves focus on the name, a button, so Space then points to it again instead of playing. Blur first.
