# Battle playback

The flat maps show the current rate beside the clock. Only the earlier animated views
(`?theme=`) offer speed and Time-lapse controls. Dragging a flat map changes framing
and leaves the replay clock alone.

## Sub-features

- `pb-play` starts and pauses the clock with the Play button or Space. Play closes the drawer. Play at the battle's end starts it again from the start. Pause also pauses a narrated line, and Play resumes it.
- `pb-scrub` seeks with the scrubber; the caption changes to that moment's chapter. A seek shows no chapter title and reads no line.
- `pb-step` steps forward and back with the arrow keys: 30 s, or 1/240 of a long battle.
- `pb-speed` in the animated view sets the speed from the Speed menu. With Follow on, the next chapter puts back its own speed. While time-lapse runs fast, the speed reads `» N×`.
- `pb-toggles` in the animated view turns Follow action (`f`, or its switch on the clock card), Time-lapse (`t`) and Chapter titles (`c`, see `chapters.md`) on and off.
- `pb-legend` opens the Legend dialog with the skin's key, from "L legend" on the bar or `l`.
- `pb-sources` shows the references and sound credits in the sidebar. The map stays usable.

## How to get to it (user POV)

- Choose a battle on the start screen.
- Open a battle link such as `#cowpens@06:40`. A bare `#cowpens` opens on the cover (`opening-shot.md`), and a click there runs the opening and then play.
- Use the bar at the foot, the clock's speed and switch, the bar's and the drawer's buttons, or the keys Space, ←, →, `f`, `t`, `c`, `i`, `l`, `k` and Esc (`SHORTCUTS` in `app.js`).

## Driving it with fg.sh

Preconditions:

- The baseline from `README.md` holds.

- **Whole journey.** Run `bash .claude/skills/verify-field-glass/fg.sh drive <dir> .claude/skills/verify-field-glass/journeys/playback.cjs cowpens`. Every line is `PASS`, and `<dir>/playback-cowpens-*.png` show the cover, the midway seek, the Legend and the Sources.
- **Opens on the cover.** Load `#cowpens`. `body` has the class `cover`, `#play` has `aria-label="Play"`, and `#scrub` is at its `min`.
- **Play and pause.** Click the map. The cover runs the opening shot (`opening-shot.md`): wait for `#opening` to be hidden, then wait 3 s. The label is `Pause` and `#scrub`'s value has grown. Click again, and the value holds still.
- **Space.** Blur the focused element, then press Space. Play toggles, and the value grows while playing.
- **Scrub.** Set `#scrub` halfway and fire `input`. `#clock` and `#cap-title` change to the chapter at that time.
- **Arrow keys.** Pause with `#play`, so focus stays on it, then press ArrowRight. `#scrub` moves forward by at least 30 s.
- **Follow the action.** Run `journeys/map-chapters.cjs` for the flat maps. Check the result and losses in Details, wheel limit, F and chapter jumps, and playback from Worth's Mill into the orchard.
- **Rate.** On a flat map check `.speed output`. F changes framing. T has no effect.
  The Settings and shortcuts panels should have no Time-lapse entry.
- **Animated view.** With `?theme=revolution#cowpens`, choose the last option in `#speed`.
  Focus Play. F and T flip `fg.state().follow` and `#lapse.checked`.

- **A steady camera.** `journeys/motion.cjs <id> <time> [secs] [tag]` plays that stretch with Follow on and reads `fg.state().cam` every frame. It passes when the zoom turns round at most once and the view jolts at most twice. It saves `motion-<tag>-NNN.png` every half second and `motion-<tag>.json`. For every battle at once, without a browser, run `node tools/motion-audit.mjs` (ADR-0016).
- **Modifier keys.** The journey checks that Cmd, Ctrl and Alt presses are left to the browser.
- **Legend.** With the drawer shut by Play, `#home`, `#keys-label` and `#legend-label` are on the bar, and there is no Legend button. Click `#legend-label`. `#legend-dlg` is open and `#legend-list` has entries. Press Escape to close it. Blur, then press `l`: it opens; `L` closes it.
- **Sources.** Click `#info-btn` to open the drawer, then `#src-btn`. `#top #sources` shows `#src-list` with no dialog open. Scroll the list, then choose Chapters. In the animated drawer, choose Back to chapters. Esc closes the drawer from either view.

## Gotchas

- `#clock` shows minutes only, so a few seconds of play may not change it. Compare `#scrub`'s value in seconds.
- After a click, focus stays on that button. The arrow keys, `f`, `t` and `c` still reach the app, but Space clicks the button itself rather than going through the app's key handler. Blur before Space, or a passing check proves the wrong path. Focus in an input or select (`#speed`, `#scrub`) swallows every key, so after choosing a speed, move focus before pressing keys.
- The canvas animates with requestAnimationFrame, which runs in puppeteer but not under `shot.sh`'s virtual time. Use a `warp` link for still frames (see `screenshot-links.md`).
- A battle defaults to a speed above 1×, so a short wait can cover a minute or more of battle time.
