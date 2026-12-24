---
name: verify-field-glass
description: Drive the real Field Glass web page in headless Chrome on this Mac mini and capture proof. This is the verify step of every feature and bug fix that changes what the viewer sees, and it means fg.sh, not an IDE's browser or an interactive browser tool. Use before claiming a UI or battle change works, for PR screenshots, or when a change touches app.js, sim.js, splash.js, index.html, themes/ or a battle's data.
---

# Verify Field Glass

## When to run

A change is done when it is seen working on the real page, and not before. `npm run check` proves the data and the timeline logic. It does not show what the viewer sees. So every feature and every bug fix that can change the page ends with this skill, before you say it works and before you open or update its PR.

| The change touches | Run |
|---|---|
| `app.js`, `index.html`, `splash.js` | the journey for each feature it touches (the feature map names it), then `laptop.cjs` |
| `sim.js` | `npm run check`, then the row here for what the change drives: `playback.cjs` for framing, `chrome.cjs` for caption pages, the Follow row below |
| `themes.js`, `themes/` | `map-chapters.cjs`, `map-studies.cjs`, `sheet-cards.cjs`, `formations.cjs`, `laptop.cjs`, and a `shot` of one battle on each changed sheet. A link shows its war's sheet. A study needs `?study=a` or `?study=b` before the hash, as in `'?study=a#guilford@14:03,play,warp'` |
| a battle's `make.py`, `battle.json` or `terrain.json` | `playback.cjs <id>`, `laptop.cjs <id>`, a `shot` of each changed chapter, and `npm run check` |
| `sound.js`, a sound manifest | `sound.cjs`, and the journey for the behaviour changed: `scripted-variety.cjs`, `far-fire.cjs`, `fades.cjs` or `sound-loads.cjs` |
| `music.js`, a music manifest | `music.cjs` |
| narration scripts, audio or cues | `narration.cjs`, `caption-timing.cjs`, `sync.cjs` |
| the opening shot, a battle's start time or chapter times | `opening.cjs` |
| Follow | `playback.cjs` for the framing, `motion.cjs` for a steady camera |
| `tools/build.sh`, `updates.js` | `up <dir> dist`, then `updates.cjs` |

For a bug fix, show the bug first. Run the journey or take the shot on the unfixed code, keep that evidence, then fix and run it again. If no journey shows the bug, write the check that does (see Drive).

Nothing else stands in for this proof: not a passing check, not a reading of the diff, not a test of `sim.js`, and not a browser other than the one `fg.sh` drives.

## Contract

Field Glass is a static web page: `index.html` loads `app.js`, `splash.js` and the sheets in `themes/`, and fetches `battles/index.json` plus each battle's `battle.json` and `terrain.json`. Only problem reports need a Worker. The reports journey intercepts submissions. The only surface is the browser page, drawn on a canvas with HTML panels over it.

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
bash $F/fg.sh drive <dir> $F/journeys/reports.cjs                # No Report on the start screen, sidebar footer, pause, selected unit, retry, confirmation and failed loads
bash $F/fg.sh drive <dir> $F/journeys/loading.cjs                # first paint, opening a row and a direct battle link on a slow connection
bash $F/fg.sh drive <dir> $F/journeys/start-screen.cjs           # the timeline, battle links, All battles, Back, map preview, pause, reduced motion and About
bash $F/fg.sh drive <dir> $F/journeys/preview-loop.cjs         # gunfire resets when the preview loops
bash $F/fg.sh drive <dir> $F/journeys/title-controls.cjs         # mute on the title and dedication, the dated dedication in Credits, battle sources and the way back
bash $F/fg.sh drive <dir> $F/journeys/story.cjs                  # Credits to the story page and back, the version slider, the before-and-after wipe, pictures and three widths
bash $F/fg.sh drive <dir> $F/journeys/updates.cjs                # dist only, deploy notices, release notes in Credits, chapter reload and return visits
bash $F/fg.sh drive <dir> $F/journeys/aircraft.cjs             # bombing runs, exits, pause, seek, Legend, tows, parachutes and rallies
bash $F/fg.sh drive <dir> $F/journeys/land-fire.cjs           # land signs, gun and tank cards, firing bars, volleys, pause, seek and reduced motion
bash $F/fg.sh drive <dir> $F/journeys/gunfire.cjs             # naval guns, shell flight, bursts, smoke, pause, seek and reduced motion
bash $F/fg.sh drive <dir> $F/journeys/landings.cjs             # ships, landings, wading, rally, pause, seek, zoom and Legend
bash $F/fg.sh drive <dir> $F/journeys/playback.cjs [battle id]   # play, pause, K on controls, Space on the scrubber, arrow keys, read-only rate, framing, Legend by its label, l and L, Sources in the sidebar and Esc
bash $F/fg.sh drive <dir> $F/journeys/laptop.cjs [ids]           # the target laptop: 1536x830 at DPR 1.25 and 1280x700 at 1.5, every war's start screen (no row or foot line under the timeline; a list that scrolls in its card reaches its last row), one battle per sheet, drawer open, closed and Settings open; no scroll, nothing covered, 16 px text (the ? and L key caps 12 px, ADR-0023), 44 px targets (a unit's name in the story is as tall as its line), sharp canvas; the clock inside the margin
bash $F/fg.sh drive <dir> $F/journeys/chrome.cjs                   # the bar and scrubber, coverage, the clock at the head of the margin, Follow in Settings and by f, the clear rect, the margin and its drawer (Chapters, Details, Sources), the shortcut list, the FPS counter, ticks and their tip, every caption page, the three volume sliders
bash $F/fg.sh drive <dir> $F/journeys/stacking.cjs                 # the unit hover tip and card stay on top of the caption and the tick tip
bash $F/fg.sh drive <dir> $F/journeys/sheet-cards.cjs              # unit cards across armies and wars, branch emblems, guns and tanks, ship classes, long names and a change of state
bash $F/fg.sh drive <dir> $F/journeys/opening.cjs [ids] [clip]     # the opening shot on a sheet: the cover, the title, one cut to the whole map, the page back; what starts and skips it, reduced motion; stills and a clip
bash $F/fg.sh drive <dir> $F/journeys/chapters.cjs                 # the drawer and chapter list, Play and Esc, Settings, the account always shown (old stored choices and the c key ignored), blocked storage
bash $F/fg.sh drive <dir> $F/journeys/unit-links.cjs               # unit names in the story as links: a click in the caption or the drawer, Tab with Enter or Space, the card and ring with no camera move (Follow on and off), what ends the ring, the arrow to a unit off screen or under the margin, a name off the field, a shared name, a steady ring, the paging, each sheet's dress and ring
bash $F/fg.sh drive <dir> $F/journeys/unit-card.cjs                # the unit card and its ring (ADR-0041): the card off its unit on a leader line, clear of the units round it and of the panels, at busy moments in five battles; a click anywhere but the card, a unit or a name closes it, a drag does not; it holds its side through play
bash $F/fg.sh drive <dir> $F/journeys/map-chapters.cjs           # all five sheets: approximate place labels, the read-only rate, the chapter list, Details and Sources in the margin, elevation at the centre and pointer, legend, pan, zoom, fit, full screen, the outcome link and an old ?theme= link
bash $F/fg.sh drive <dir> $F/journeys/map-studies.cjs            # both designs per war, matched stills for the gallery
bash $F/fg.sh drive <dir> $F/journeys/formations.cjs             # compact signs, leaders, hover and selection at Celles, Gettysburg and the Somme
bash $F/fg.sh drive <dir> $F/journeys/phone-banner.cjs             # desktop split view: open About, share and copy at 640px wide, then check a touch pane at 500px and 501px tall
bash $F/fg.sh drive <dir> $F/journeys/dedication.cjs              # first visit and button fades, blocked autoplay, Revolution colors, timed close, Esc, focus, storage, Sidi Bou Zid, reduced motion, ,warp and every war's dress
bash $F/fg.sh drive <dir> $F/journeys/music.cjs [ids]            # music (ADR-0042): the start screen's march per war, then on one battle per war: on by default, the cover silent, the approach in with the opening shot and ducked under the first line, the battle piece all but silent under the fighting, m mutes it, stopped by pause, the aftermath over the close
bash $F/fg.sh drive <dir> $F/journeys/narration.cjs               # the voice sets the pace: the line with its chapter, pause and resume, a pan, the next chapter, the closing note and replay, the Narration slider and m, every battle's opening line, missing audio
bash $F/fg.sh drive <dir> $F/journeys/caption-timing.cjs          # the caption and the voice on Cowpens: each page turns at its sentence's mark; pause keeps the caption; the line's end keeps the last page, the box and the clear rect; the next chapter's caption; a row click, the Narration slider at zero, scrub
bash $F/fg.sh drive <dir> $F/journeys/sound.cjs                  # battle sound (ADR-0027, ADR-0029, ADR-0038): on by default; Sidi Bou Zid's scripted takes and far rumble, with no air or bomb layer on the briefing (ADR-0045); Kasserine's Stukas as the Ju 87 and their bombs; pause, M and the speaker muting all audio, a mute kept on reload; no chance event of guns, ships or small arms while Sidi Bou Zid's guns, Omaha's destroyers and infantry and Cowpens' infantry fire; Tarawa's credits; the Somme mine, Bastogne's P-47s, Cowpens' cavalry, the C-47s, the far rumble; the duck under narration. The bombs are chance, so it saves a dense mix in `fieldglass.mix` (budget 8, gaps 0.5 s, every rate 1), which would also make a chance layer that was not silent sound within seconds, and waits up to 90 s for each sound it checks; the expected takes come from the manifests and the battles' cues. Under 2 minutes
bash $F/fg.sh drive <dir> $F/journeys/sync.cjs [id] [chapters] [before]   # the map keeps to the narrator (ADR-0038): each cue's action starts within a second of its words, its unit is in its state then, each scripted take plays at its words and no chance event of guns, ships or small arms plays; reads the cue sheet from the working tree, so with tag `before` on an older build it prints the gaps and fails nothing
bash $F/fg.sh drive <dir> $F/journeys/scripted-variety.cjs [hold] # each scripted play varies (ADR-0043): Lexington and Concord's chapters 10 to 14 with ?sound; one take plays at its own rate (1 ± 3 %) and gain (± 1.5 dB, the log's `vary`) each time; a cue served with `hold` (15 s) plays at rate 1, as many voices as loopPlan works out, and sounds until the hold is up. About 2 minutes
bash $F/fg.sh drive <dir> $F/journeys/far-fire.cjs # the black-powder far rumble (ADR-0044): Lexington and Concord with ?sound and a flintlock `field` take served in; the rumble is held under Menotomy's fighting, dark and centred, and the march from Lechmere Point, where nothing fires, has none. About 1 minute
bash $F/fg.sh drive <dir> $F/journeys/sound-loads.cjs [ids] [tag] # what a battle fetches and credits: on Lexington and Concord, Belleau Wood and Omaha Beach, Play fetches each take once and none for the silent chance layers of a scripted battle (ADR-0038); Sources lists no sound line twice and none for a take the battle cannot play; a still of Sources per battle, named with the tag. Under a minute
bash $F/fg.sh drive <dir> $F/journeys/situation.cjs # Sidi Bou Zid (ADR-0045), all 18 chapters at five desktop sizes, fit, fixed margin, outcome, replay and scripted sound
bash $F/fg.sh drive <dir> $F/journeys/fades.cjs # end fades with ?sound: on Sidi Bou Zid each scripted take played once, and on Kasserine each aircraft pass, fades out at its end (at most 1.5 s), the held layers and drone sweeps take none, and pausing stops the held sounds. About 1 minute
bash $F/fg.sh drive <dir> $F/journeys/motion.cjs <id> <time> [secs] [tag]   # a steady camera: plays a stretch with Follow on, records the camera every frame, counts zoom reversals and jolts; a frame every half second and the path as JSON
bash $F/fg.sh drive <dir> $F/journeys/bounce.cjs <battle@moment> [secs] [name]   # records the battle sound to <dir>/bounce-<name>.webm (45 s by default), to hear or measure the mix
```

`drive` writes the output to `<dir>/<journey>.log` and exits 1 if any line starts with `FAIL`. To prove something new, copy the closest journey, keep its `ok()` and `shot()` helpers, and drive the page the way a user would: click the real buttons and type real keys. Handles worth using are `#splash`, `.tl-war[data-war=<war id>]`, `.row[data-id=<battle id>]`, `#play` (its `aria-label` is `Play` or `Pause`), `.speed output` (the read-only rate), `#scrub`, `#clock`, `#cap-title`, `#home` (All battles, on the bar), `#legend-label` with `#legend-dlg` and `#keys-label` with `#keys-dlg` (the line on the bar; `l` and `?`), `.x` (each panel's [×]), `#src-btn` with `#sources` (in the drawer: `#info-btn` opens it, `#top-close` closes it), `#chapter-list`, `#settings-btn` with `#settings`, `#fullscreen-btn`, `#follow`, `#titles`, `#captions`, `#tick-tip`, and `.unit-link` (a unit's name in `#cap-text` or in the open row of `#chapter-list`) with `#card` and `#card-name`. The feature files name more.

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
   git log --oneline <commit>..HEAD -- index.html app.js sim.js splash.js themes.js themes sound.js music.js updates.js
   ```
2. Read the source each feature file describes: its handles in `index.html`, its handlers and `SHORTCUTS` in `app.js`, the README section for it. Note each claim the source no longer supports, and each thing the viewer can do that no feature file covers.
3. Run `fg.sh up <dir>` and `fg.sh doctor <dir>`. Then drive every feature file's "Driving it with fg.sh" recipe on the live page, not only the ones you think changed.
4. When a recipe fails, look at its screenshots and decide whether the recipe or the page is wrong. If the page works and the recipe is stale, correct the recipe. If the page is wrong, that is a bug: report it, and do not rewrite the map to describe the bug as the behaviour.
5. Correct only what a run in this pass proved. Each corrected line needs a `PASS` line or a screenshot behind it. Leave a claim you could not drive as it is, and list it in the PR as not verified, with the command you ran and what it lacked.
6. A new feature gets a file that follows the "Feature entry contract" in `features/README.md`, a line in that index, a journey in `journeys/`, and a line under Drive above. Check also that every file in `journeys/` has a line under Drive.
7. Run `fg.sh down <dir>`.
8. If the pass corrected nothing, say so and open no PR. Otherwise open one PR that holds the corrections and nothing else. It does not change the app. It sets "Last whole pass" in `features/README.md` to the commit `doctor` reported. Its body names each corrected claim and the log or shot that proves it.
