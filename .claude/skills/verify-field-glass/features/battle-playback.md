# Battle playback

The page sets the pace of the replay and shows the current rate beside the clock. There is no speed control.
Dragging the map changes the framing and leaves the replay clock alone.

## Sub-features

- `pb-land-fire` flashes the bar under each firing land sign. The card shows the crew with its gun or vehicle. Muzzle flashes and smoke stay at the recorded point.
- `pb-salvo` shows ships firing and the shells bursting ashore. The bursts alone show fire from ships off the map.
- `pb-places` marks estimated places with ≈ on mixed maps. Check Long Island with map-chapters.cjs.
- `pb-signs` fits compact signs and short leaders in a crowd. Pause or point at a group to see more signs. Click a sign or its dot to open the card at the recorded point.
- `pb-sea` shows ships and landing craft. Boats stop at the reef or the sand. Tracked vehicles cross the reef. The men wade or walk into their units.
- `pb-air` shows the flight over an air attack or drop. The aircraft fly out past the edge. Shadows follow the ground. Gliders land and parachutes drift down. The men gather into their units. Pause holds the picture.
- `pb-play` starts and pauses the clock with the Play button, K or Space. Play closes the drawer. Play at the battle's end starts it again from the start. Pause also pauses a narrated line, and Play resumes it.
- `pb-scrub` seeks with the scrubber; the caption changes to that moment's chapter. A seek reads no line.
- `pb-step` steps forward and back with the arrow keys: 30 s, or 1/240 of a long battle.
- `pb-rate` is `.speed output` beside the clock. It reads the rate, ends in `×`, and is not a control.
- `pb-toggles` turns Follow the action on and off: `f`, or the Follow switch beside the clock.
- `pb-legend` opens the Legend dialog with the sheet's key, from "L legend" on the bar or `l`.
- `pb-sources` shows the references and sound credits in the sidebar. The map stays usable.

## How to get to it (user POV)

- Choose a battle on the start screen.
- Open a battle link such as `#cowpens@06:40`. A bare `#cowpens` opens on the cover (`opening-shot.md`), and a click there runs the opening and then play.
- Use the bar at the foot, the bar's and the drawer's buttons, or the keys Space, ←, →, `f`, `c`, `m`, `s`, `l`, `k`, `?` and Esc (`SHORTCUTS` in `app.js`).

## Driving it with fg.sh

Preconditions:

- The baseline from `README.md` holds.

- **Whole journey.** Run `bash .claude/skills/verify-field-glass/fg.sh drive <dir> .claude/skills/verify-field-glass/journeys/playback.cjs cowpens`. Every line is `PASS`, and `<dir>/playback-cowpens-*.png` show the cover, the midway seek, the Legend and the Sources.
- **Opens on the cover.** Load `#cowpens`. `body` has the class `cover`, `#play` has `aria-label="Play"`, and `#scrub` is at its `min`.
- **Play and pause.** Click the map. The cover runs the opening shot (`opening-shot.md`): wait for `#opening` to be hidden, then wait 3 s. The label is `Pause` and `#scrub`'s value has grown. Click again, and the value holds still.
- **Space.** Focus the scrubber. Space starts the clock and a second press pauses it. K toggles playback even on a focused switch or button.
- **Scrub.** Set `#scrub` halfway and fire `input`. `#clock` and `#cap-title` change to the chapter at that time.
- **Arrow keys.** Pause with `#play`, so focus stays on it, then press ArrowRight. `#scrub` moves forward by at least 30 s.
- **Follow the action.** Run `journeys/map-chapters.cjs`. Check the result and losses in Details, wheel limit, F and chapter jumps, and playback from Worth's Mill into the orchard.
- **Rate.** Check `.speed output`: it ends in `×`, and `.speed` holds no select, input or button. F flips `fg.state().follow`.
- **Crowded signs.** Run `journeys/formations.cjs`. Check the 13 names in `celles-1280.png` and `celles-1536.png`. The card rings the recorded position when the sign stands off it. Compare the paused and hover shots at Gettysburg and the Somme. In `fg.rings()`, `x,y` give the position and `callout` gives the displaced sign, if any.

- **Land fire.** Run `journeys/land-fire.cjs`. Check the gold bars and H Company's muzzle flash at Sidi Bou Zid, then pause and seek back. Compare the cards for the Tigers, the Grand American Battery and the railway gun with their map signs. Look for volleys at Bunker Hill and flashes on all six firing units at the Thames. Reduced motion holds the bars and shells.
- **Naval gunfire.** Run `journeys/gunfire.cjs`. Follow the first broadside from Lively to the redoubt, pause on the smoke and seek back before dawn. Compare the destroyers at Omaha Beach and Tarawa, the fleet at Fort Fisher and the bombardment from off the sheet at Iwo Jima.
- **Landings and ships.** Run `journeys/landings.cjs`. At Omaha Beach select McCook, watch the boats close the shore and seek across the first landing. At Tarawa check the white rings on the reef, the Legend and the men gathering on Red 1. Compare the tracked vehicles at Iwo Jima, ironclads at Fort Fisher and sailing ships at Bunker Hill.
- **Aircraft.** Run `journeys/aircraft.cjs`. Open `#sidi-bou-zid@1943-02-14T10:30,warp`, play, pause and check the Legend. Watch a flight clear the edge and another finish after the last burst. Compare the biplanes at Saint-Mihiel, both kinds of drop at Arnhem, and the Normandy parachutes. Zoom at Arnhem at 13:55 on 17 September to see the men below the canopies. At 14:45 the unit signs take over.
- **A steady camera.** `journeys/motion.cjs <id> <time> [secs] [tag]` plays that stretch with Follow on and reads `fg.state().cam` every frame. It passes when the zoom turns round at most once and the view jolts at most twice. It saves `motion-<tag>-NNN.png` every half second and `motion-<tag>.json`.
- **Modifier keys.** The journey checks that Cmd, Ctrl and Alt presses are left to the browser.
- **Legend.** With the drawer shut by Play, `#home`, `#keys-label` and `#legend-label` are on the bar, and there is no Legend button. Click `#legend-label`. `#legend-dlg` is open and `#legend-list` has entries. Press Escape to close it. Blur, then press `l`: it opens; `L` closes it.
- **Sources.** Click `#info-btn` to open the drawer, then `#src-btn`. `#top #sources` shows `#src-list` with no dialog open. Scroll the list, then choose Chapters. Esc closes the drawer from either view.

## Gotchas

- `#clock` shows minutes only, so a few seconds of play may not change it. Compare `#scrub`'s value in seconds.
- Space activates a focused button or switch. Arrow keys adjust a focused slider.
- The canvas animates with requestAnimationFrame, which runs in puppeteer but not under `shot.sh`'s virtual time. Use a `warp` link for still frames (see `screenshot-links.md`).
- A battle plays at a rate above 1×, so a short wait can cover a minute or more of battle time.
