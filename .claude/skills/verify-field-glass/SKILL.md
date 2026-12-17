---
name: verify-field-glass
description: Drive the real Field Glass web page in headless Chrome on this Mac mini and capture proof. This is the verify step of every feature and bug fix that changes what the viewer sees, and it means fg.sh, not an IDE's browser or an interactive browser tool. Use before claiming a UI or battle change works, for PR screenshots, or when a change touches app.js, sim.js, splash.js, index.html, view3d.js, themes/ or a battle's data.
---

# Verify Field Glass

## When to run

A change is done when it is seen working on the real page, and not before. `npm run check` proves the data and the timeline logic. It does not show what the viewer sees. So every feature and every bug fix that can change the page ends with this skill, before you say it works and before you open or update its PR.

| The change touches | Run |
|---|---|
| `app.js`, `index.html`, `splash.js` | the journey for each feature it touches (the feature map names it), then `laptop.cjs` |
| `sim.js` | `npm run check`, then the row here for what the change drives: `playback.cjs` for formations and framing, `chrome.cjs` for caption pages, the Follow row below |
| `themes.js`, `themes/` | `laptop.cjs`, and a `shot` of one battle in each changed flat map or skin. An ordinary link shows the flat map. An animated skin needs its theme before the hash, as in `'?theme=ww2#guilford@14:03,play,warp'` |
| `view3d.js` | the immersive journeys |
| a battle's `make.py`, `battle.json` or `terrain.json` | `playback.cjs <id>`, `laptop.cjs <id>`, a `shot` of each changed chapter, and `npm run check` |
| `sound.js`, a sound manifest | `sound.cjs`, and the journey for the behaviour changed: `scripted-variety.cjs`, `far-fire.cjs`, `fades.cjs` or `sound-loads.cjs` |
| `music.js`, a music manifest | `music.cjs` |
| narration scripts, audio or cues | `narration.cjs`, `caption-timing.cjs`, `sync.cjs` |
| the opening shot, a battle's start time or chapter times | `opening.cjs`, and **formal-verify-opening-landing** (`node tools/formal/opening-landing.mjs`): it is a property check on every battle, and no journey replaces it |
| Follow or Time-lapse | `playback.cjs` for the framing, `motion.cjs` for a steady camera, and **formal-verify-opening-landing** |
| `tools/build.sh`, `updates.js` | `up <dir> dist`, then `updates.cjs` |

For a bug fix, show the bug first. Run the journey or take the shot on the unfixed code, keep that evidence, then fix and run it again. If no journey shows the bug, write the check that does (see Drive).

Nothing else stands in for this proof: not a passing check, not a reading of the diff, not a test of `sim.js`, and not a browser other than the one `fg.sh` drives.

## Contract

Field Glass is a static web page: `index.html` loads `app.js`, `splash.js` and the skins in `themes/`, and fetches `battles/index.json` plus each battle's `battle.json` and `terrain.json`. There is no backend, database or login. The only surface is the browser page, drawn on a canvas with HTML panels over it.

All commands below run from the repo root. The harness is `.claude/skills/verify-field-glass/fg.sh`; call it with `bash`. Every command takes a run folder `<dir>`. Make a new one outside the repo for each run, for example with `mktemp -d`. It holds the server's pid, port and log, and all evidence.

This machine is headless. Never use `file://` (blocked), interactive browser tools (Claude for Chrome, an IDE's own browser, computer use: they need a display or drive the wrong surface), or bare `node` (use `fg.sh drive`, which runs node through `npx`). `fg.sh` is the only allowed driver.

## Launch

```bash
F=.claude/skills/verify-field-glass
bash $F/fg.sh up <dir>          # serves the working tree; prints http://127.0.0.1:<port>/
bash $F/fg.sh up <dir> dist     # runs tools/build.sh and serves dist/, exactly what `npm run deploy` uploads
```

`up` picks a free port, starts `python3 -m http.server` bound to 127.0.0.1, and returns once `battles/index.json` answers. It is ready when it prints the URL. Running `up` twice on the same `<dir>` reuses the running server. Separate `<dir>`s give separate servers, so two runs never share an instance. Do not use `npm run serve`: it takes the fixed port 8000, which may belong to someone else.

## Doctor

```bash
bash $F/fg.sh doctor <dir>
```

Read-only. Exits non-zero unless every line says `ok`: the pid in `<dir>` is our `http.server` on our port, the page and `battles/index.json` answer, `splash.js` is served, and `chrome-headless-shell` exists. It also prints the commit being served and whether the working tree has uncommitted edits. Run it first, and again whenever a journey fails strangely.

## Drive

Journeys are puppeteer-core scripts in `journeys/`. Each prints one `PASS` or `FAIL` line per check and saves screenshots into `<dir>`.

```bash
bash $F/fg.sh drive <dir> $F/journeys/start-screen.cjs           # the war timeline, opening a battle, All battles, Back
bash $F/fg.sh drive <dir> $F/journeys/title-controls.cjs         # mute on the title and dedication, Credits, battle sources and the way back
bash $F/fg.sh drive <dir> $F/journeys/updates.cjs                # dist only, deploy notices, chapter reload and return visits
bash $F/fg.sh drive <dir> $F/journeys/playback.cjs [battle id]   # play, pause, Space, scrubber, arrow keys, read-only rate, framing, Legend by its label, l and L, Sources in the sidebar and Esc
bash $F/fg.sh drive <dir> $F/journeys/laptop.cjs [ids]           # the target laptop: 1536x830 at DPR 1.25 and 1280x700 at 1.5, every war's start screen (no row or foot line under the timeline; a list that scrolls in its card reaches its last row), one battle per skin, drawer open, closed and Settings open; no scroll, nothing covered, 16 px text (the K and L key caps 12 px, ADR-0023), 44 px targets (a unit's name in the story is as tall as its line), sharp canvas
bash $F/fg.sh drive <dir> $F/journeys/chrome.cjs                   # the bar and scrubber, coverage, the clock's place, Sources and Back to chapters in the animated drawer, ticks and their tip, every caption page, the volume sliders
bash $F/fg.sh drive <dir> $F/journeys/stacking.cjs                 # the unit hover tip and card stay on top of the caption strip and the tick tip
bash $F/fg.sh drive <dir> $F/journeys/sheet-cards.cjs              # every map's card on a laptop, long names, missing commanders, ships, armor and a change of state
bash $F/fg.sh drive <dir> $F/journeys/opening.cjs [ids] [clip]     # the opening shot: beats, what starts and skips it, reduced motion, dawn cap; field, title and landing shots
bash $F/fg.sh drive <dir> $F/journeys/chapters.cjs                 # the drawer and chapter list, Settings, Chapter titles and Captions kept; the chapter title: what shows it, its place, the opening, reduced motion
bash $F/fg.sh drive <dir> $F/journeys/unit-links.cjs               # unit names in the story as links: a click in the caption or the drawer, Tab with Enter or Space, the card and ring with no camera move (Follow on and off), what ends the ring, the arrow to a unit off screen, a name off the field, a shared name, a steady ring under reduced motion, the paging, each skin's dress and ring, the tilted view's ring and arrow; needs the GPU
bash $F/fg.sh drive <dir> $F/journeys/unit-card.cjs                # the unit card and its ring (ADR-0041): the card off its unit on a leader line, clear of the units round it and of the panels, at busy moments in five battles and tilted; the ring turns and breathes, and holds still under reduced motion; a click anywhere but the card, a unit or a name closes it, a drag does not; it holds its side through play; frosted glass; needs the GPU
bash $F/fg.sh drive <dir> $F/journeys/map-chapters.cjs           # all five sheets, scrolling Sources beside the map, elevation at the centre and pointer, legend, pan, zoom, fit, fullscreen and old links
bash $F/fg.sh drive <dir> $F/journeys/map-studies.cjs            # both designs per war, matched stills for the gallery
# Immersive journeys open the animated player with explicit ?theme= links.
# animated.cjs is a helper, not a journey: it builds the ?theme= link that opens a battle in its own animated skin.
bash $F/fg.sh drive <dir> $F/journeys/immersive.cjs                # immersive mode: in by the button or i, out by Leave immersive, i or Esc; drawer, list scroll, Settings and card restored; i ignored in #speed; play runs on; focus and live region; the way out fades after 3 s idle; each skin's closed chip, open drawer and immersive shot
bash $F/fg.sh drive <dir> $F/journeys/immersive-overlays.cjs       # immersive mode's overlays (ADR-0033): the card with depth, the clock clear of Leave immersive, Settings by its gear and s, 3D off tilting back at once, the chapter title over the quieter caption, the Captions switch; Follow's clear rect is the whole window throughout; a still per skin; needs the GPU
bash $F/fg.sh drive <dir> $F/journeys/immersive-3d.cjs             # immersive mode in 3D (ADR-0028): the tilt in and out, a click picks a unit, reduced motion, the Settings switch, a still per skin and one by night; the map reaches every edge of the window in each still, on the opening shot's whole field, zoomed right out and dragged to a corner (ADR-0030); needs the GPU
bash $F/fg.sh drive <dir> $F/journeys/immersive-edge.cjs [id@time ...] [tag]   # near the map's edge the tilted view lowers its tilt before it slides (ADR-0036): the tilt stays between 30° and 50°, changes at most 12° a second, and shows Follow's own camera between the two; the map still reaches every edge; a still per moment (Saratoga, the Somme, Bastogne, Cowpens). Run it with tag `before` on an older build for the before stills; needs the GPU
bash $F/fg.sh drive <dir> $F/journeys/immersive-band.cjs [id@time ...] [tag]   # a band of real ground round the map (ADR-0037): on a Follow frame at the map's edge in each pilot battle, the view holds the full tilt, shows Follow's own camera, and every edge of the window lands on the band short of its fade, some of it past the map's edge; a still per moment. Run it with tag `before` on an older build for the before stills; needs the GPU
bash $F/fg.sh drive <dir> $F/journeys/immersive-air.cjs [tag]      # what flies in the 3D view (ADR-0031): aircraft keep their shape over relief and their shadows lie on the ground; stills of Iwo Jima, Saint-Mihiel, Arnhem and Sainte-Mère-Église, flat, part tilted and tilted, with the aircraft held by fg.air; needs the GPU
bash $F/fg.sh drive <dir> $F/journeys/phone-banner.cjs             # the phone banner, ADR-0012's one phone check: shows at 390x844, Continue anyway hides it for good; never on ,warp or at 1536x830
bash $F/fg.sh drive <dir> $F/journeys/dedication.cjs              # the dedication: first visit fades in, holds, fades out; Close, Esc, focus; reload, cleared storage, the Dedication button, the Sidi Bou Zid link, reduced motion, ,warp; every war's dress
bash $F/fg.sh drive <dir> $F/journeys/music.cjs [ids]            # music (ADR-0042): the start screen's march per war, then on one battle per war: on by default, the cover silent, the approach in with the opening shot and ducked under the first line, the battle piece all but silent under the fighting, m mutes it, stopped by pause, the aftermath over the close
bash $F/fg.sh drive <dir> $F/journeys/narration.cjs               # automatic pace after a pan, closing note and replay, manual controls on animated Antietam, all openings and missing audio
bash $F/fg.sh drive <dir> $F/journeys/caption-timing.cjs          # the caption strip and the voice on Cowpens: each page turns at its sentence's mark; the strip fades when the line ends, keeps the clear rect and the chapter title, comes back with the next line; pause, slider at zero, scrub, reduced motion
bash $F/fg.sh drive <dir> $F/journeys/sound.cjs                  # battle sound (ADR-0027, ADR-0029, ADR-0038): on by default; Sidi Bou Zid's Stukas as the Ju 87, bombs, pan and filter, its scripted takes; pause, m, the switch, a mute kept on reload; no chance event of guns, ships or small arms while Sidi Bou Zid's guns, Omaha's destroyers and infantry and Cowpens' infantry fire, and none for the salvos Tarawa's bombardment sends in the ww2 skin; the Somme mine, Bastogne's P-47s, Cowpens' cavalry, the C-47s, the far rumble; the duck under narration. The bombs are chance, so it saves a dense mix in `fieldglass.mix` (budget 8, gaps 0.5 s, every rate 1), which would also make a chance layer that was not silent sound within seconds, and waits up to 90 s for each sound it checks; the expected takes come from the manifests and the battles' cues. Under 2 minutes
bash $F/fg.sh drive <dir> $F/journeys/sync.cjs [id] [chapters] [before]   # the map keeps to the narrator (ADR-0038): each cue's action starts within a second of its words, its unit is in its state then, each scripted take plays at its words and no chance event of guns, ships or small arms plays; reads the cue sheet from the working tree, so with tag `before` on an older build it prints the gaps and fails nothing
bash $F/fg.sh drive <dir> $F/journeys/scripted-variety.cjs [hold] # each scripted play varies (ADR-0043): Lexington and Concord's chapters 10 to 14 with ?sound; one take plays at its own rate (1 ± 3 %) and gain (± 1.5 dB, the log's `vary`) each time; a cue served with `hold` (15 s) plays at rate 1, as many voices as loopPlan works out, and sounds until the hold is up. About 2 minutes
bash $F/fg.sh drive <dir> $F/journeys/far-fire.cjs # the black-powder far rumble (ADR-0044): Lexington and Concord with ?sound and a flintlock `field` take served in; the rumble is held under Menotomy's fighting, dark and centred, and the march from Lechmere Point, where nothing fires, has none. About 1 minute
bash $F/fg.sh drive <dir> $F/journeys/sound-loads.cjs [ids] [tag] # what a battle fetches and credits: on Lexington and Concord, Belleau Wood and Omaha Beach, Play fetches each take once and none for the silent chance layers of a scripted battle (ADR-0038); Sources lists no sound line twice and none for a take the battle cannot play; a still of Sources per battle, named with the tag. Under a minute
bash $F/fg.sh drive <dir> $F/journeys/situation.cjs # Sidi Bou Zid (ADR-0045), all 18 chapters at five desktop sizes, fit, fixed margin, outcome, replay and scripted sound
bash $F/fg.sh drive <dir> $F/journeys/fades.cjs # end fades: Sidi Bou Zid with ?sound&theme=ww2; each aircraft pass and each scripted take played once fades out at its end (at most 1.5 s), the held layers and drone sweeps take none, and pausing stops the held sounds. About 1 minute
bash $F/fg.sh drive <dir> $F/journeys/motion.cjs <id> <time> [secs] [tag]   # a steady camera: plays a stretch with Follow on, records the camera every frame, counts zoom reversals and jolts; a frame every half second and the path as JSON
bash $F/fg.sh drive <dir> $F/journeys/bounce.cjs <battle@moment> [secs] [name]   # records the battle sound to <dir>/bounce-<name>.webm (45 s by default), to hear or measure the mix
```

`drive` writes the output to `<dir>/<journey>.log` and exits 1 if any line starts with `FAIL`. To prove something new, copy the closest journey, keep its `ok()` and `shot()` helpers, and drive the page the way a user would: click the real buttons and type real keys. Handles worth using are `#splash`, `.tl-war[data-war=<war id>]`, `.row[data-id=<battle id>]`, `#play` (its `aria-label` is `Play` or `Pause`), `#speed`, `#scrub`, `#clock`, `#cap-title`, `#home` (All battles, on the bar), `#legend-label` with `#legend-dlg` and `#keys-label` with `#keys-dlg` (the line on the bar; `l` and `k`), `.x` (each panel's [×]), `#src-btn` with `#sources` (in the drawer: `#info-btn` opens it, `#top-close` closes it), `#chapter-list`, `#settings-btn` with `#settings`, `#fullscreen-btn`, `#immersive-btn` with `#immersive-exit` and `#immersive-say`, `#follow`, `#lapse`, `#titles`, `#captions`, `#tick-tip`, `#chapter-title`, and `.unit-link` (a unit's name in `#cap-text` or in the open row of `#chapter-list`) with `#card` and `#card-name`. The feature files name more.

For a still frame of a moment in a battle, use a screenshot link (see `features/screenshot-links.md`):

```bash
bash $F/fg.sh shot <dir> '#cowpens@07:30,play,warp' cowpens-0730 [width=1440] [height=900]
```

## Evidence

Everything goes in `<dir>`: the journey logs, `start-screen-*.png`, `playback-<battle>-*.png`, `shot` PNGs, and `server.log`. A proof must:

- drive the user's path (clicks, keys, links), not call app functions from `page.evaluate`. Reading state with `evaluate` is fine.
- capture the action and the state it led to: a screenshot after each step that matters, and a `PASS` line that names the before and after values.
- for a battle data change, show the moment it affects, with a `shot` link at that time, and run `npm run check`, which validates every battle and rewrites the running times in `battles/index.json`.
- look at the screenshots. A `PASS` from a blank canvas is not proof.

To show Dave a shot, send the PNG with SendUserFile on Claude Code. On Codex or any other agent, give the PNG's full path in your reply. For a PR, use `bash ~/bin/pr-shot.sh <pr#> <png>...` with desktop shots only: phones are out of scope (ADR-0012).

## Cleanup

```bash
bash $F/fg.sh down <dir>
```

Stops only the server whose pid is in `<dir>`, and only if it is still our `http.server` on our port. The browser in each journey closes itself; `shot.sh` cleans up its own. `<dir>` and its evidence stay. `up <dir> dist` leaves `dist/` behind; it is gitignored and the next build replaces it.

## Feature map

`features/README.md` indexes the user-facing features with their entry points and proof. Read it before driving. This skill's files live at `.claude/skills/verify-field-glass/` for every agent. `.agents/skills/verify-field-glass` is a link to that folder, which is where Codex looks.

### Keeping the feature map current

A PR that changes what the viewer can see or do updates the map for that feature in the same PR: the feature file, its journey and its line under Drive. That is all such a PR owes the map.

A whole pass is separate work with a PR of its own. Do one when the map has drifted, or when Dave asks:

1. Find what changed since the last whole pass. `features/README.md` gives that commit under "Last whole pass". If it gives none, skip this step: step 2 reads every feature anyway.
   ```bash
   git log --oneline <commit>..HEAD -- index.html app.js sim.js splash.js themes.js themes view3d.js sound.js music.js updates.js
   ```
2. Read the source each feature file describes: its handles in `index.html`, its handlers and `SHORTCUTS` in `app.js`, the README section for it. Note each claim the source no longer supports, and each thing the viewer can do that no feature file covers.
3. Run `fg.sh up <dir>` and `fg.sh doctor <dir>`. Then drive every feature file's "Driving it with fg.sh" recipe on the live page, not only the ones you think changed.
4. When a recipe fails, look at its screenshots and decide whether the recipe or the page is wrong. If the page works and the recipe is stale, correct the recipe. If the page is wrong, that is a bug: report it, and do not rewrite the map to describe the bug as the behaviour.
5. Correct only what a run in this pass proved. Each corrected line needs a `PASS` line or a screenshot behind it. Leave a claim you could not drive as it is, and list it in the PR as not verified, with the command you ran and what it lacked.
6. A new feature gets a file that follows the "Feature entry contract" in `features/README.md`, a line in that index, a journey in `journeys/`, and a line under Drive above. Check also that every file in `journeys/` has a line under Drive.
7. Run `fg.sh down <dir>`.
8. If the pass corrected nothing, say so and open no PR. Otherwise open one PR that holds the corrections and nothing else. It does not change the app. It sets "Last whole pass" in `features/README.md` to the commit `doctor` reported. Its body names each corrected claim and the log or shot that proves it.
