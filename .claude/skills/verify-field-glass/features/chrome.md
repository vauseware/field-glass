# Chrome

The pieces round the map: a bar docked to the foot with All battles, a line naming the K and L keys, Play, the scrubber, Settings, Sound, Full screen and Immersive; a tick a chapter above the groove with a tip naming the chapter under the pointer; the story as a caption strip above the bar, a page at a time; the clock, speed, Time-lapse and Follow action switches in the top right corner with each skin's dial; a shortcuts panel; a [×] on the drawer, each dialog and the unit card; three volume sliders in Settings, which all act live (Music only with `?music` or `?sound`, ADR-0042). With the drawer closed they cover at most 22% of a 1536 x 830 window. Immersive mode hides them all and leaves only the map and the way out at the top right.

## Sub-features

- `cr-bar` is 58 px high and full width: `#home` (a house, named All battles), the `cr-keys` line, a hairline rule, `#play`, the scrubber, `#settings-btn` (a gear, icon only, named Settings, with `aria-expanded` and `aria-controls`), `#sound-btn` (a speaker, icon only, Mute/Unmute, `m`; disabled and named "Battle sound is off for now" while battle sound is held off, that is without `?sound`), `#fullscreen-btn` and `#immersive-btn`. The scrubber is at least 800 px wide at 1536 x 830 and 545 px at 1280 x 700.
- `cr-fullscreen` is `#fullscreen-btn`, icon only: a click asks for full screen or leaves it; its `aria-label` ("Full screen" or "Exit full screen") and `aria-pressed` follow `document.fullscreenElement`. Hidden when `document.fullscreenEnabled` is false.
- `cr-immersive` is `body.immersive`, from `#immersive-btn` or `i`: the drawer, the bar, the hover tip and the tick tip hidden with `visibility`, so leaving restores the layout as it was. The clock, the unit card (tilted, on a thicker edge), Settings, a quieter caption strip and the chapter title stay over the map, and Follow still frames the whole window (ADR-0033). `#immersive-exit` (Leave immersive) and `#immersive-gear` (Settings) sit in `#immersive-ctl` at the top left, clear of the clock; `i` or Esc leaves, and `s` opens Settings. The way out and its gear fade to 0.2 after 3 s idle. `#immersive-say` is the polite live region.
- `cr-ticks` draws one `#marks i` a chapter at the knob's centre for its time (`--f`, `--thumb`); the current one is taller in the accent. Ticks are not controls.
- `cr-tip` shows `#tick-tip` with the nearest chapter's name and time when the pointer is within 12 px of a tick on the scrubber, and hides it when the pointer leaves. A click seeks as before.
- `cr-caption` shows the chapter's time and name on one line and its story in pages of whole sentences, three lines each, turned by the battle clock (`captionPage` in `sim.js`), or, while narration reads the chapter, by the voice's progress through the line (`voicePage` in `app.js`), with a dot a page. Unit names in the story are links (`unit-links.md`). A sentence too long for three lines breaks at a semicolon, else the strip grows. The Second World War tape ends its last page STOP.
- `cr-clock` is `#clock-box`, in the right 40% of the window: the skin's dial, the time over its date, `#speed` under the time, and to the right a column of two switches: `#follow` (Follow action) over `#lapse` (Time-lapse), so the speed sits level with Time-lapse. The card stays above the caption strip. While time-lapse runs the speed reads `» <lapse>×`.
- `cr-keys` is `#bar .keys`, after `#home` and no more than 96 px wide: `#keys-label` (a K key cap over the word "keys", named "Keyboard shortcuts (k)") and `#legend-label` (an L key cap over "legend", named "Legend (l)"), both `aria-haspopup="dialog"`, the cap 13 px or more over a word of 12 px or more, 44 px high, on the same top, with no skin's button dress (ADR-0023). A click does what the key does. `k` or `#keys-label` opens `#keys-dlg`, which lists every row of `SHORTCUTS` in `app.js` (`#keys-list`); `k` again closes it.
- `cr-close` is `.x`: a 44 px [×] named "Close …" on the drawer (`#top-close`), the Legend, Sources and shortcuts dialogs, and the unit card. Settings has none: the gear, Esc or a click outside closes it. Esc closes one layer a press: an open dialog, then immersive mode, then Settings, then the drawer, then the unit card. Opening one dialog closes any other.
- `cr-volume` is `#vol-sound`, `#vol-music` and `#vol-narration`, 0 to 100, starting at 60, 40 and 80, kept as `fieldglass.volume` JSON. Sound sets the battle sound level live (`sound.js`), and is disabled without `?sound` while battle sound is held off; Music sets the music's level live (`music.js`), and with neither `?music` nor `?sound` no music plays; Narration sets the voice's level live, and at 0 nothing is read and the clock never holds (`narration.md`).
- Keys pressed with Cmd, Ctrl or Alt go to the browser, and every key is ignored while focus is in an input or select (`#speed`, `#scrub`, a slider).

## How to get to it (user POV)

- Open any battle and press Play.
- Run the pointer along the scrubber.
- Click Settings and move a slider.
- Click Full screen, or Immersive (or press `i`), and Leave immersive (or `i`, or Esc).
- Click "K keys" on the bar (or press `k`), then its [×].

## Driving it with fg.sh

Preconditions:

- The baseline from `README.md` holds.

- **Whole journey.** Run `bash .claude/skills/verify-field-glass/fg.sh drive <dir> .claude/skills/verify-field-glass/journeys/chrome.cjs`. Every line is `PASS`. It measures the scrubber, the bar and the coverage on Antietam at 8 AM, the clock's place at both laptop sizes, hovers ticks on Sidi Bou Zid, New Orleans, Antietam and every tick of the Somme's dense run, pages every chapter of those four at both sizes with the drawer open and closed, checks the chip and the 460 px drawer, toggles Full screen, opens the shortcuts and every dialog and closes each by [×] and Esc, reads the gear, and drives the sliders. `<dir>/chrome-4-somme-tip.png` shows the tip where the Somme's chapters bunch.
- **Immersive mode.** Run `bash .claude/skills/verify-field-glass/fg.sh drive <dir> .claude/skills/verify-field-glass/journeys/immersive.cjs`. Every line is `PASS`. `<dir>/immersive-<battle>-closed.png`, `-open.png` and `-immersive.png` show each skin's chip and bar, drawer and immersive mode. It also checks, per skin at 1536 x 830 and 1280 x 700, awake and idle, that Leave immersive never meets either corner `freeCorner` may give the scale; `-scale-1280.png` shows each.
- **The tilt near the edge.** Run `fg.sh drive <dir> .claude/skills/verify-field-glass/journeys/immersive-edge.cjs`. Every line is `PASS`; `INFO` lines give the tilt and the slide where the tilt is at the floor or the full tilt. `<dir>/immersive-edge-<battle>-after.png` shows each moment settled. For the before stills, serve an older build (`git archive` it into a scratch folder and run that folder's `fg.sh up`) and drive this journey with the tag `before`. `node tools/motion-audit.mjs --tilted` measures the same over every battle (ADR-0036).
- **Immersive overlays.** Run `fg.sh drive <dir> .claude/skills/verify-field-glass/journeys/immersive-overlays.cjs`. Every line is `PASS`. `<dir>/overlays-<battle>.png` shows each skin in the tilted view with the card, clock, caption and chapter title, `overlays-settings.png` Settings open, and `overlays-3d-off.png` the same overhead. Each check prints `fg.state().clear`, which must be the whole window.
- **Still frame.** Run `fg.sh shot <dir> '#somme@1916-07-01T07:33,play,warp' somme-strip 1536 830` for the WW1 strip on its second page.

## Gotchas

- On a battle with no narration, or one being dragged or scrubbed, the page showing depends on the battle time only, not the speed: scrub back and the earlier page shows. While a line is read, the page follows the voice, and with Follow on the clock holds at the chapter's end until the line ends.
- `laptop.cjs` and `stacking.cjs` test the chrome too: no scroll, nothing covered, 16 px text (the K and L key caps 12 px, ADR-0023), 44 px targets, and the unit tip and card above the caption strip and tick tip.
- The strip is held at its tallest page for the chapter, so a short last page leaves space under it.
- After a click on Immersive the pointer rests on Leave immersive, and a hover keeps it opaque. Move the pointer away before timing the fade. A keyboard focus ring keeps it opaque too.
- Headless Chrome grants full screen and grows the page to the screen's size; a screenshot then is 1920 px wide.
- `page.mouse.move` onto a tick needs the tick's centre from `#marks i`'s rect and the scrubber's vertical middle; the tip ignores the pointer anywhere else.
