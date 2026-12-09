# Opening shot

A battle started from its beginning opens on the whole map with every unit in its starting place and no panels, clock or bar; the drawer closes first. The battle's name over its date fades in, holds and fades out. The camera then eases in over four seconds to the frame Follow action gives the first chapter, the panels fade back as it settles, and only then does the clock start. At the landing the first chapter's title shows, and on a narrated battle its line starts; neither shows nor plays during the opening. A battle that opens before sunrise keeps its night wash at a dawn level until the ease begins.

## Sub-features

- `os-start` runs the opening when a battle is chosen on the start screen, and on the first click or key on a bare link's cover.
- `os-cover` opens a bare link such as `#cowpens` on the cover: the opening held at its title (`e` 2.2, or 1.4 under reduced motion) over the whole map, with "Click to begin" under the date, the drawer shut, paused and silent. Browsers allow sound only after a click or a key, so the cover waits for one. A click or any key but Esc runs the opening on from the title, with sound and narration; the input does nothing else, so Space plays rather than pausing. A scroll or Esc leaves the cover up. A resize rebuilds it. Back and Forward into a battle reload its bare link, so they land on the cover too.
- `os-not` skips it for a link with a time or a flag (`#cowpens@07:45`, `,play`, `,warp`): Play there never runs it, even at the start. It runs once per load.
- `os-skip` ends a running opening on any pointerdown, key or wheel, and on a resize: the camera cuts to the landing, the page comes back, and the input then does what it does. Space therefore ends the opening and then pauses, which also pauses the line that just started.
- `os-voice` starts the first chapter's line at the landing on a narrated battle; with Follow on the clock can then hold at that chapter's end until the line ends. `narration.cjs` checks it, and `formal-verify-opening-landing` checks the landing with that hold.
- `os-still` under `prefers-reduced-motion: reduce` holds the field 1 s and the title 3 s, then cuts to the landing with no ease.
- `os-dawn` caps the night wash at 0.35 until the ease begins, then lets it reach its true value by the landing.
- `os-dress` dresses the title per skin under `body.theme-<id> #opening`.
- `os-link` holds the opening at its title for a screenshot: `#cowpens,opening`.

## How to get to it (user POV)

- Choose a battle on the start screen.
- Open `#cowpens`, then click the map or press a key.

## Driving it with fg.sh

Preconditions:

- The baseline from `README.md` holds.

- **Whole journey.** Run `bash .claude/skills/verify-field-glass/fg.sh drive <dir> .claude/skills/verify-field-glass/journeys/opening.cjs [ids] [clip]`. Every line is `PASS`. `<dir>/opening-cover-cowpens.png` and `opening-<id>-cover.png` show the cover; `opening-<id>-field.png`, `-title.png` and `-landing.png` show the three beats at 1536x830. With `clip`, `<dir>/clip/f000.jpg` to `f150.jpg` are 15 fps frames of the first battle's opening; `ffmpeg -framerate 15 -i <dir>/clip/f%03d.jpg -pix_fmt yuv420p out.mp4` makes the clip.
- **Title still.** Run `fg.sh shot <dir> '#sidi-bou-zid,opening' sbz-title 1536 830`. The map fills the window's height with no panels, and "SIDI BOU ZID" sits over "14 TO 17 FEBRUARY 1943" on a dark band.
- **State.** Under puppeteer, `navigator.webdriver` is true and the page exposes `window.fg`: `fg.state()` returns `{ cam, t, playing, voice, speaking, follow, clear, selected, linked, arrow, opening }`, where `opening` is `{ e, wide, target, cover }` or `null`, and `fg.hold(e)` holds a running opening at `e` seconds.

## Gotchas

- This mini has Reduce motion on (`defaults read com.apple.universalaccess reduceMotion` prints 1), so headless Chrome reports `prefers-reduced-motion: reduce` and runs the still opening unless a journey calls `page.emulateMediaFeatures` with `no-preference`.
- `requestAnimationFrame` runs in real time under puppeteer, so the opening moves on between two screenshots. Read `fg.state()` in the same `evaluate` as what you check against it, or hold it with `fg.hold(e)`.
- `fg.hold` stops the opening's clock, not the panels' 1.2 s CSS fade. To hold that too, pause `document.getAnimations()` and set their `currentTime`, as the journey's clip does.
- A bare link opens on the cover, with the panels hidden: `#play` and the drawer cannot be reached. Click the map (`page.mouse.click`) to run the opening, and wait for `#opening` to hide before checking the clock. A check that needs the paused open with the drawer uses the battle's start time instead, such as `#cowpens@06:40` (`start` in `battle.json`, with `T` for its space).
- `narration.cjs` launches Chrome with `--autoplay-policy=no-user-gesture-required`, so it cannot show that the cover's click is what lets the narrator speak. `opening.cjs` runs without that flag and checks it.
