# Battle playback

A battle link with a time opens paused at that moment with its map, the drawer (title, sides, outcome, chapters, Sources) and the caption strip. The bar at the foot holds All battles, the K and L key caps (ADR-0023), Play and the scrubber across the chapter ticks. The clock card in the top right corner has two columns: the clock with the Speed menu under it, and Follow action over Time-lapse (ADR-0018, ADR-0020). The clock and the caption follow the battle's time. With Follow on, each chapter sets its own speed, and on a narrated battle the clock holds at a chapter's end until its line ends (`narration.md`).

## Sub-features

- `pb-play` starts and pauses the clock with the Play button or Space. Play closes the drawer. Play at the battle's end starts it again from the start. Pause also pauses a narrated line, and Play resumes it.
- `pb-scrub` seeks with the scrubber; the caption changes to that moment's chapter. A seek shows no chapter title and reads no line.
- `pb-step` steps forward and back with the arrow keys: 30 s, or 1/240 of a long battle.
- `pb-speed` sets the speed from the Speed menu. With Follow on, the next chapter puts back its own speed. While time-lapse runs fast, the speed reads `» N×`.
- `pb-toggles` turns Follow action (`f`, or its switch on the clock card), Time-lapse (`t`) and Chapter titles (`c`, see `chapters.md`) on and off.
- `pb-legend` opens the Legend dialog with the skin's key, from "L legend" on the bar or `l`.
- `pb-sources` opens the Sources dialog listing the battle's sources.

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
- **Speed.** Choose the last option in `#speed`. Its value is that option. The options are `SPEEDS` in `sim.js` up to 120, plus each larger speed `s` when the battle lasts at least `120·s` seconds: Cowpens offers `1` to `120`, a long battle more.
- **Follow and Time-lapse.** With focus on `#play`, press `f` and `t`. `fg.state().follow` and `#lapse.checked` flip.
- **A steady camera.** `journeys/motion.cjs <id> <time> [secs] [tag]` plays that stretch with Follow on and reads `fg.state().cam` every frame. It passes when the zoom turns round at most once and the view jolts at most twice. It saves `motion-<tag>-NNN.png` every half second and `motion-<tag>.json`. For every battle at once, without a browser, run `node tools/motion-audit.mjs` (ADR-0016).
- **Modifier keys.** The journey checks that Cmd, Ctrl and Alt presses are left to the browser.
- **Legend.** With the drawer shut by Play, `#home`, `#keys-label` and `#legend-label` are on the bar, and there is no Legend button. Click `#legend-label`. `#legend-dlg` is open and `#legend-list` has entries. Press Escape to close it. Blur, then press `l`: it opens; `L` closes it.
- **Sources.** Click `#info-btn` to open the drawer, then `#src-btn`. `#sources` is open and `#src-list` has entries.

## Gotchas

- `#clock` shows minutes only, so a few seconds of play may not change it. Compare `#scrub`'s value in seconds.
- After a click, focus stays on that button. The arrow keys, `f`, `t` and `c` still reach the app, but Space clicks the button itself rather than going through the app's key handler. Blur before Space, or a passing check proves the wrong path. Focus in an input or select (`#speed`, `#scrub`) swallows every key, so after choosing a speed, move focus before pressing keys.
- The canvas animates with requestAnimationFrame, which runs in puppeteer but not under `shot.sh`'s virtual time. Use a `warp` link for still frames (see `screenshot-links.md`).
- A battle defaults to a speed above 1×, so a short wait can cover a minute or more of battle time.
