# Field Glass

A browser app that replays historical battles from the written record. Regiment-sized units follow
keyframed timelines on real terrain; the viewer pans, zooms and scrubs time. Nothing is simulated
that would change the outcome. Built for a laptop with integrated graphics.

![The start screen](docs/screenshots/start-screen.png)

A compass covers the page until the battle list or the first map frame is ready.

Choose a war on the timeline along the foot of the start screen. The list gives the running time
of each battle. Beside it is a chapter from a battle picked at random, drawn on the same map
you'll see when you play. On your first visit, the dedication stays visible for 30 seconds before
it fades out. Press Esc or click × to close it early. Click Dedication to read it at your own pace.
Click **Sidi Bou Zid** in the dedication to open the battle at its start.

Click the speaker beside **Credits** or press **M** to mute the march. The speaker also appears
on the dedication. The browser remembers this setting for music and battle sound across wars and
reloads. Narration has its own volume in Settings.

**Credits** opens [the full credits page](credits/index.html). The full dedication, dated 12/25/2026, sits in its own centered section under the byline.
The page lists the people, recordings,
maps, terrain, type and software behind Field Glass. A GitHub icon in its sidebar links to the source. Expand a battle under **Battle sources** to
read its references. [Release notes](credits/#releases) shows the ten latest tagged releases, newest first.
**All battles** returns to the war you were browsing.

`npm run check` measures each running time with the same chapter clock the player uses, writes it to `battles/index.json`, and fails if a battle's `war` has
no entry in `WARS` (`splash.js`). `#ww2` opens the start screen on a war (`revolution`, `war-of-1812`, `civil-war`, `ww1`, `ww2`); a
bare URL opens the Revolution. A link with a battle in it (`#cowpens`) skips the start screen, and All battles
returns to that battle's war. `?plan=yorktown` picks Yorktown for the Revolution's preview. See
[ADR-0005](docs/adr/0005-start-screen-per-war-timeline.md).

## What Changed

When an update is ready, **What Changed** lists the changes and offers **Reload**. The battle keeps
playing until you choose. **Last 10 releases** opens Release notes in Credits in a new tab.
Reload starts the chapter on screen again and keeps a paused battle paused.
Close the notice with × or Esc to keep watching. The same update stays dismissed in that tab.

On your next visit after an update, the panel shows the changes since your last visit, newest first.
It skips first visits and the update you just accepted. The browser keeps the last build and note count
in `fieldglass.version`. If storage is blocked, open tabs still get the reload prompt.

## Reading the map

Open a battle and click or press Space to start. Each war has a north-up map.
The links below show the five designs in play.

| War | Map | What to look for |
| --- | --- | --- |
| Revolution | [The engraved folio](docs/map-studies/guilford-a.webp) | Short strokes run downhill. Close rows mark steeper slopes. |
| War of 1812 | [The navigator’s chart](docs/map-studies/queenston-heights-a.webp) | Compass lines give bearings. Dashed trails show past movement. |
| Civil War | [The relief atlas](docs/map-studies/gettysburg-b.webp) | Read the ridges in gold and the lower ground in green. |
| First World War | [The trench sheet](docs/map-studies/somme-a.webp) | Trace the contours against the grid. |
| Second World War | [The situation map](docs/map-studies/sidi-bou-zid-a.webp) | Read the unit signs against the terrain. Press L for the key. |

Below, one battle of each of the first four wars appears with Chapters closed: Cowpens, Chippawa,
Gettysburg and the Somme. The Second World War's map is under the Chapters panel further down.

<p>
<img src="docs/screenshots/cowpens.jpg" width="49%" alt="Cowpens on the engraved folio at 7:30 AM, the main line">
<img src="docs/screenshots/chippawa.jpg" width="49%" alt="Chippawa on the navigator's chart at 5:30 PM, the charge">
<img src="docs/screenshots/gettysburg.jpg" width="49%" alt="Gettysburg on the relief atlas at 5:04 PM on 2 July, Rose Woods and the Wheatfield">
<img src="docs/screenshots/somme.jpg" width="49%" alt="The Somme on the trench sheet at 07:40 on 1 July, Serre and the copses">
</p>

The sidebar starts with the date, a sun or moon, the time and the replay speed.
A cloud marks a recorded weather interval. The replay sets the pace.
It follows the narrator through each timed action and lets every line finish, including the
closing note. Between lines it speeds through quiet stretches and gives moving units more time.
Panning, zooming and muting the narrator keep the same timing.
Full screen keeps the account and controls beside the map. See [ADR-0050](docs/adr/0050-automatic-replay-pace.md).

**Follow the action** starts on. The cover shows the whole field. As each chapter begins,
the map moves to its action and holds steady while you read. Drag to pan or scroll or pinch
to zoom. The closest view is 10 times the scale of the whole map. Moving the map turns
Follow off. The **Follow** switch beside the clock shows On or Off. Click it or press F to
toggle it. Picking a chapter turns it back on. The sidebar always shows the chapter's title
and account.
See [ADR-0051](docs/adr/0051-follow-the-chapter.md).

Move the pointer over any map to see the **elevation profile** below the account.
It follows a line from the west edge to the east edge through the pointer, even when
you zoom in. The dot marks the height in metres. Leave the map to return to its centre.
The profile exaggerates height and uses the modern terrain grid. Close Chapters to see it
in windows taller than 650 pixels. Press L for the map key and reading tips. See [ADR-0048](docs/adr/0048-elevation-on-the-sheets.md).

A fine ring in the map’s colours briefly marks the unit the narrator describes. It pulses
or turns slowly with the voice and holds still on pause or under reduced motion.
Selecting a unit takes priority until you close its card.

Click a unit or its underlined name in the account to open its card. The heading
matches the sign and short name on the map. Below it are the full description,
the commander when known and the side. The bottom line tracks the unit’s strength
and state as the replay runs. Scroll a long description to read the rest.
Each card uses its map’s colours and type. Click × or press Esc to close it.

![The Chapters panel at Sidi Bou Zid](docs/screenshots/chapters.jpg)

Open Chapters to read the current passage beside the map. The highlight and count follow the
replay. Pick a title to jump to it. [List only](docs/screenshots/chapter-list.jpg) hides the passage
so more titles fit. Show text brings it back. Details shows the forces, outcome and losses
together. The link at the end of the replay jumps straight to Outcome. Choose **Sources**
to scroll through the references and sound credits in the sidebar while the map stays in view.

At Sidi Bou Zid the music opens and closes the replay. During the account you hear the scripted
sounds and a distant field while fighting lasts. Their stereo position stays put when you move
the map. See the [period map and comparison](docs/sidi-bou-zid.md).

The [comparison gallery](docs/map-studies/index.html) at `/docs/map-studies/` pairs two designs
for each war at the same moments. Enlarge a view and use the arrow keys to compare them.
Put `?study=a` or `?study=b` before the hash to play either one, for example
`?study=b#sidi-bou-zid`. See [the sources](docs/adr/0046-paired-map-studies.md) and
[the selection](docs/adr/0047-selected-war-maps.md).

Every battle plays on its war's map. The earlier animated views, Immersive mode and its tilted
view are removed. A `?theme=` in an older link is ignored. An older link that ends in
`,immersive` or `,title` opens the battle paused at its start. See
[ADR-0052](docs/adr/0052-the-flat-sheets-are-the-only-design.md).

## Report a problem

Choose **Report** on the start screen or beside Sources in Chapters. If the battle list or map
fails to load, choose **Report a problem** on the error screen. Pick a category and describe
what you noticed. Leave an email address if you want a reply.

Opening the form pauses the replay. The report includes the battle, chapter, selected unit,
a link to the replay time, and your browser, operating system and window size. On the start
screen it links to the current war. If sending fails, the form keeps your text for another try.
Close the form and press Play to continue.

## The cover and the opening

![The cover of Cowpens](docs/screenshots/cowpens-cover.jpg)

A bare link such as `#cowpens` opens on the cover. The cover shows the whole map, with the
battle's name, date and place and **Begin replay** beside it. The other panels are hidden.
Browsers let a page play sound only after a click or a key, so the cover waits for one. The first
click, or any key but Esc, starts the opening and does nothing else.

The opening holds the title for a moment and fades it. Then the map cuts to the first chapter's
frame, the panels return, the clock starts and the narrator reads the first line. A battle that
starts before its first chapter shows that chapter's title and reads its line as the opening ends.
Any click, key or scroll during the opening cuts to its end.

The opening runs once per load, from the cover or from a battle picked on the start screen. Back
and Forward into a battle reload its bare link, so they show the cover too. A link with a time or
a flag goes straight to the battle, and Play there never runs the opening. `,opening` on a link
holds the opening at its title, for screenshots. See [ADR-0009](docs/adr/0009-opening-shot.md)
and [ADR-0034](docs/adr/0034-click-to-start-cover.md).

## The bar and the keys

The bar runs along the foot of the window. From the left it holds **All battles** (a house), a
? key cap over "keys", an L key cap over "legend", Play, the scrubber, **Settings** (a gear),
**Sound** (a speaker) and **Full screen**. A tick above the scrubber marks each chapter, and the
current chapter's tick is taller. Point at the scrubber to see the nearest chapter's title and
time in a tip above the bar. A click on the scrubber seeks. A scale of hours, or of days for a
long battle, runs under it.

The key caps open the keyboard shortcuts and the Legend. The Legend shows this battle's sides and
unit types in the map's own signs, the marks for the features the battle has, and reading tips.
The keys, as the shortcuts panel lists them from `SHORTCUTS` in `app.js`:

| Key | Does |
| --- | --- |
| Space | Play or pause, including on the time and volume sliders. On a focused button or switch, Space activates that control. |
| K | Play or pause with any replay control focused |
| ← → | Step back or forward 30 seconds, or a 240th of a long battle |
| F | Follow the action on or off |
| P | Show or hide frames per second (FPS) at the top left of the map |
| M | Sound and music on or off |
| S | Settings open or closed |
| L | The Legend |
| ? | The keyboard shortcuts |
| Esc | Close the top panel |

The FPS counter starts hidden. It measures how often the map redraws, even while paused.

Esc closes one layer a press: a dialog, then What Changed, Settings, Chapters and the unit card.
At the end of the replay, Play becomes Replay and starts the battle again.

## The account

The sidebar shows the running account under the clock: the chapter's number, its title, then the
narration script (`narration`, or `text` when a chapter has none) a page at a time. A page holds
whole sentences in at most six lines, and a dot marks each page. A sentence too long for a page
breaks at a semicolon. The Chapters list keeps the full reference `text`.

While the narrator reads a chapter, a page turns as the narrator starts its first sentence, at
that sentence's mark in the line's `audio/manifest.json` (`pageTimes` in `sim.js`). The pages
turn at the same marks with Narration at zero. A chapter with no recording, or one reached by a
scrub, turns its pages on the battle clock. Each page then gets a share of the chapter's playing
time by its length (`captionPage` in `sim.js`), so scrubbing back shows the earlier page. A joined
chapter's title and text wait until its line starts.

A link with a time opens with Chapters open. A bare link and `,play` open with Chapters shut, and
`,outcome` opens Details at the Outcome. Play closes Chapters. A battle of more than one day
lists its chapters under day headings.

A unit's name in the account or in the Chapters list is a link with a dotted underline. A click,
or Tab and Enter, opens the unit's card and rings the unit where it stands. The map does not
move, and Follow stays on or off as it was. A card opened from a name closes when the chapter
changes. A name whose unit is not on the field is plain text. See
[ADR-0019](docs/adr/0019-story-unit-links.md) and
[ADR-0032](docs/adr/0032-story-links-ring-the-unit.md).

## The unit card

The card stands off its unit on a leader line. It takes whichever side covers least of the unit,
the units round it, their names and the chapter's focus, and it keeps off the sidebar. It keeps
its side while the battle plays unless another side is clearly better. While the unit is off the
window or under the sidebar, a small arrow at the window's edge points to it.

A click anywhere but the card, a unit or a name in the account closes the card, as do its × and
Esc. A drag or a pinch of the map does not close it, and nor do opening Chapters, Report, Settings or full screen. A click
on another unit hands the card on. The card closes when its unit leaves the field. See
[ADR-0041](docs/adr/0041-the-card-stands-off-its-unit.md).

Point at a unit to see its name, commander, side, type, strength and state in a tip beside the
pointer.

## Settings and sound

**Settings** holds the **Battle sound** switch and three volume sliders: Sound, Music and
Narration. The browser keeps the volumes for every battle (`localStorage` key `fieldglass.volume`).
It ignores the `fieldglass.titles` and `fieldglass.captions` keys that earlier versions stored.

Narration sets the level of the voice that reads a battle. At zero nothing is read, and the
replay keeps the same timing. Sound sets the level of the battle sound. The Battle sound switch,
the speaker on the bar and M all turn battle sound and music off and on for every battle, and
stay in step (`fieldglass.sound`). Both are on by default.

Music sets the level of the music. All of it is recorded, and public domain or CC0 in the
performance as well as the tune (`music/manifest.json`, credited in
[THIRD_PARTY.md](THIRD_PARTY.md)). The start screen plays a period march for the war on show. A
battle plays an orchestral score shared by every war, one piece per mood picked by the battle:
the approach through the opening and the quiet stretches, the battle piece all but silent while
anything fights, and the aftermath piece once the last fighting is over and the account is in its
last chapter. The score is kept very low, so that it never clashes with the battle sound. Music
always ducks under the narrator, and stops while play is paused. See
[ADR-0042](docs/adr/0042-period-music.md) and `music.js`.

Battle sound is heard as from above the field, in eight layers: aircraft (matched to the type each
air strike names), artillery, naval guns, big explosions (mines and bombs under air strikes),
massed small arms, cavalry charging at the gallop, airborne transports and glider tugs while they
fly, and a far rumble while fighting is on screen. The rumble is distant guns in the World Wars
and distant musketry and cannon in the black-powder wars (`sound.js`,
`docs/specs/battle-sound.md`, [ADR-0027](docs/adr/0027-held-sound-layers.md),
[ADR-0044](docs/adr/0044-the-black-powder-wars-have-a-far-rumble.md)). The mix is sparse: at most
three sounds at once, and each layer makes one event at a time from where the fighting is loudest,
never one sound per shot ([ADR-0029](docs/adr/0029-sparse-representative-mix.md)).

A battle whose `cues` name takes has scripted sounds as its base layer instead. Each take plays
once as the narrator speaks its cue's words, heard from the cue's unit, and does not duck under
the voice. In such a battle the chance events of guns, ships and small arms are silent. With
narration at zero, the replay lands on each timed sound cue for one frame. The chapter clock
keeps running, so the next frame catches up
([ADR-0038](docs/adr/0038-the-clock-follows-the-voice.md)). Every battle has cues. Every take that
plays to its end fades out over the last quarter of what is heard, at most 1.5 s, so no sound
stops dead. The held layers cross-fade instead. Add `?mixer` to the address for a fader per
layer, and a slider for the sound budget, each layer's gap and rate, and small arms on or off.

## What the map draws

A unit has one sign, whatever its strength. The point on a moving sign shows its facing.
A dashed track shows up to an hour of past movement. A bar under the sign marks firing or
skirmishing. A dashed bar marks a rout. A surrendered unit is grey and struck through.

Where units crowd together, the map tries a smaller sign at the recorded position. A solid
line joins a displaced sign to a dot at that position. **Point at a group or pause** to see
more signs. Zoom in to separate any remaining dots. Click the sign, dot or name to open
the card. The selected unit or the one the narrator points out gets a full sign at its
recorded position. See [ADR-0056](docs/adr/0056-crowded-unit-signs.md).

Unit names take space before place names. A short line can connect a name to its sign.
When every place is marked “about here”, the map prints one note beside the scale.

An air strike or naval gunfire is a dashed circle round its target, lettered AIR ATTACK or
GUNFIRE while it lasts. Aircraft cross the circle on the attack heading. Bombs burst inside it
and leave puffs of smoke. The last flight flies on past the edge of the map. With reduced motion
the strike stays over the target.

A ship's guns turn towards the shore. A flash and a puff of powder smoke mark each discharge.
Follow the bright shell tracks to see the salvo burst and the dust rise. If the guns are off
the map, only the bursts appear. Pause holds the shells in flight. With reduced motion the
map shows a still salvo. The aim points, paths and timing of individual rounds illustrate
the recorded bombardment. See [ADR-0057](docs/adr/0057-naval-salvos.md).

A dashed outline marks a drop zone or beach while troops arrive. Transports release strings of
parachutes that drift with the wind. Gliders leave their tugs, turn, touch down and roll to a stop.
The shadows follow the relief and meet the gliders and parachutes as they land. Small dots show
the men gathering into their units. The unit sign takes over at the recorded time and place.
One aircraft represents a group. The paths, heights and scatter illustrate the action.
Pause holds the picture. See [ADR-0054](docs/adr/0054-flights-and-landings.md).

Landing craft come in from the edge of the map. Tracked vehicles cross a reef. Boats stop
at its edge while the tide is out. White rings mark groups wading ashore. On the beach the
men gather into their units. Where the record puts a company at the waterline at touchdown,
its sign appears as the ramps go down. The men wade past it and form up on the sand over the next minute.
Empty boats back away, turn and head out to sea.

Ships show their bows, decks and wakes. Zoom in to see the sails, funnels and gun mounts.
A coloured rim marks the side. Click a ship unit to read its card. The hulls and wakes
illustrate the action. See [ADR-0055](docs/adr/0055-landings-and-ships.md).

Units appear where and when their keys put them. A burning town or ship is a grey disc while it burns.
See [ADR-0011](docs/adr/0011-airborne-drops.md) and
[ADR-0025](docs/adr/0025-amphibious-landings.md) for the records behind a drop and a landing.

A cave or tunnel defence is drawn as its mouths, not its garrison. A mouth changes colour while
the cave fires and is crossed once the cave is sealed. The units the record puts in the cave keep
their own keys. So a garrison the record keeps underground stays off the map, and one that comes
out does so at a mouth. The Legend says so, and a battle's account should say so too where it
names the garrison. See [ADR-0026](docs/adr/0026-cave-and-tunnel-defence.md).

The replay hurries through stretches where nothing moves. A quiet stretch runs at the battle's
`lapse` rate until 90 seconds before the next movement, appearance or fight, and the chapter's
`speed` applies from there. The chapter clock then fits both to the narrator's line
([ADR-0050](docs/adr/0050-automatic-replay-pace.md)). A siege bombardment does not count as
movement, so Yorktown's days of gunnery pass in seconds. Nor do guns or ships firing from where
they stand. Naval gunfire counts only as it starts and stops, and a cave only as it opens fire and
as it is sealed.

## Run locally

```
npm run serve      # python3 -m http.server 8000
open http://localhost:8000/#cowpens
npm run check      # validates every battle and self-checks sim.js
```

[CONTRIBUTING.md](CONTRIBUTING.md) covers checking a change, reporting an error in the record and forking the repo.
The repo takes issues, not pull requests.

To repair a saved narration take, put its FFmpeg filter in `narration.json` under
`encoding.sourceFilters`. Use the original MP3 filename without `.mp3` as the key.
The encoder applies the filter after the voice filter and gives the result a new filename.
Lexington Green fades to silence after “hurt” to remove a burst at the end of the take.

## Deploy

`npm run deploy` copies the page, `credits/`, `app.js`, `reports.js`, `updates.js`, `sim.js`, `splash.js`, `themes.js`, the
sheets in `themes/`, `sound.js`, `music.js`, the sound and music libraries and each battle's `battle.json`,
`terrain.json` and narration audio into `dist/` (`tools/build.sh`). It uploads `dist/` as the Worker `fieldglass`,
served at https://fieldglass.vause.io/.
The vause.io zone redirects only the bare domain and www to vauseware.com.

Before enabling reports, configure [Cloudflare Email Sending](https://developers.cloudflare.com/email-service/get-started/send-emails/)
for vause.io and verify the destination inbox. Set the Worker secret `REPORT_TO` to that address.
The Worker sends from reports@vause.io. It accepts up to five reports per minute per IP at each
Cloudflare location. The local static server cannot send email. The reports journey mocks delivery.

For each change viewers will notice, append a short line to [changes.txt](changes.txt). Name the
battle or war where it helps. Keep old lines in place so readers who missed several updates see all
the new ones. A build without new notes still offers Reload.

Fetch tags before building. The build takes the ten latest release tags reachable from HEAD
(`vYYYY.MM.DD` with an optional numbered suffix) and their summaries for Credits. With fewer
than ten tags it keeps the snapshot in `credits/releases.json`. Copy `dist/credits/releases.json`
back to that file to refresh the unbuilt page.

The build hashes the files it ships and the notes. It writes the same ID and notes to the page and
`version.json`. Visible tabs check that file every three minutes and on return to the tab or window.
The unbuilt page skips these checks. See [ADR-0049](docs/adr/0049-deploy-notices.md).

## How it fits together

The replay uses static files. Only problem reports need the Worker. `index.html` is the shell. `app.js` runs the camera, the clock and the panels.
`themes.js` picks a battle's sheet, and `themes/` holds the five sheets and their paired studies.
`sim.js` is the timeline logic and has no DOM.

## Links

A link names a battle and may add a time and flags, in this order:

```
#<id>[@time][,play][,select=<unit>][,warp][,legend][,outcome][,opening][,bench]
```

| Part | Does |
| --- | --- |
| `#cowpens` | Opens the battle on its cover |
| `@07:45` | Opens the battle paused at a time of day (`@1781-10-14T20:00` for a dated battle) |
| `,play` | Starts it playing |
| `,select=howard` | Opens that unit's card |
| `,warp` | Runs five seconds of frames before the first one shows, with no narration and no fades, for headless screenshots |
| `,legend` | Opens the Legend |
| `,outcome` | Opens Details at the Outcome |
| `,opening` | Holds the opening at its title |
| `,bench` | Measures the cost of a frame |

Flags in another order do not match, and the battle then opens paused at its start. Once a
battle loads, the page sets the address to the battle's bare link.

`bash tools/bench.sh 'guilford@14:02,play,warp'` runs `,bench` in headless Chrome. It prints
milliseconds per frame and the time the map layer took to build. A link that starts with a query
measures a paired study: `'?study=b#guilford@14:02,play,warp'`.

`tools/fixtures/` holds test fixtures, not battles: `landing/make.py` builds an invented atoll with an LVT wave, a boat
wave on the reef, ships and naval gunfire, and `caves/make.py` an invented ridge held from caves and tunnels, with a
garrison that never shows, one that sorties, and caves sealed. `npm run check` tests `sim.js` on both.
`bash tools/fixtures/stage.sh <dir>` copies the site into `<dir>` with the fixtures listed as battles, for screenshots
of `#landing-fixture` and `#caves-fixture`.

## Add a battle

1. Add `battles/<id>/battle.json` and list it in `battles/index.json` with `id`, `name`, `date`
   (ISO) and `war`; `npm run check` keeps the list in date order, and the start screen groups it by war. Each existing battle is
   generated by its `make.py`, which is the easier way to author a timeline: edit it, run it, check.
2. Fetch terrain: `python3 tools/fetch_terrain.py LAT LON HALF_METRES COLS battles/<id>/terrain.json`.
   HALF_METRES must be half of `extent` in battle.json. US battlefields come from USGS 3DEP at 10 m.
   Elsewhere add `--copernicus` for the Copernicus GLO-30 surface model at 30 m, and put its licence
   credit (the `source` in terrain.json) in the battle's `sources`.
3. `npm run check`.

### battle.json

Coordinates are metres from `origin` (the lat/lon at the map centre): x east, y north. Headings are
compass degrees. Times are the local clock, `HH:MM`, or `YYYY-MM-DD HH:MM` for a battle that runs more
than a day; one battle uses one form throughout.

The table marks a field **not drawn** where the earlier animated views read it and the maps do
not. The battles still carry those fields.

| field | meaning |
|---|---|
| `extent` | map width and height in metres, centred on `origin` |
| `theme` | the war whose map draws the battle (`themes.js`): `revolution`, `war-of-1812`, `civil-war`, `ww1` or `ww2`; by default the war the battle's date falls in, and `revolution` outside every war |
| `start`, `end`, `sunrise`, `sunset` | battle clock; the clock shows a moon before `sunrise` and, if `sunset` is given, every night |
| `speed`, `lapse` | the base replay rate, and the rate for quiet stretches (default `speed × 6`, at most 7200); the chapter clock fits both to the narrator ([ADR-0050](docs/adr/0050-automatic-replay-pace.md)) |
| `water` | elevation in metres at or below which the DEM is drawn as water (rivers are flattened to about 0) |
| `menPerDot` | men per dot of a unit's footprint (5 for a small battle, 10 or 20 for a large one); troops landing by air or sea appear in groups until they form up. The footprint also sizes Follow's frame and guides landings |
| `wind` | optional map vector `{x, y}` giving the direction of parachute drift |
| `smoke` | scaled the smoke from firing units; **not drawn** |
| `sides` | `{ id: { name, color, light, dark, wax?, tracer? } }`; the maps show `name` and the `id`, and print the sides in their own colours, the first side blue and the last red; `color`, `light`, `dark`, `wax` and `tracer` are **not drawn** |
| `units[]` | `id, side, name, short, commander, type, strength, guns?, loose?, ranks?, length?, keys[]`; `short` is the map label; `loose` and `ranks` shape a unit's footprint, and `length` (metres, default 100) also sizes a ship on the map; `guns` is its number of guns, which weighs its fire in the battle sound |
| `keys[]` | `{ t, x, y, h, state, strength, aim? }`; omitted fields carry forward from the previous key. A firing ship’s `aim` is a shore point `[x,y]` in metres. It lasts until the ship changes aim or stops firing |
| `events[]` | `{ t, title, text, at: [x, y], view, speed, when }` chapters; `text` is the full reference record shown in the Chapters list; `when` held a time the sources record for the earlier views' caption and is **not drawn**; `at` and `view` (metres across) are the focus of Follow's frame; `speed` sets the base replay rate for that chapter (each chapter resets to the battle's `speed`); `narration` is the script read aloud and shown in the account, when it is not `text`; `joined: true` makes the chapter's line wait for the line before it to end, and its title and text wait with it (docs/specs/narration.md); `cues` is a list of `{ at, t, unit, state, sound, take, shift, hold }` in the order their words are spoken ([ADR-0038](docs/adr/0038-the-clock-follows-the-voice.md)): `at` is words that stand once in the chapter's line, and the cue's moment is the first of them; `t` is the battle time of the action they name, inside the chapter and never before the cue ahead of it; `unit` is the unit that acts, which must be on the map at `t` and, with `state`, in that state then; `sound` says what is heard and `take` names the library take that plays for it, as `<era or common>/<file>.m4a`; a `sound` with no `take` is on the search list; `shift` moves a take that many seconds after its words, or before them when negative, 5 at the most, and does not move the clock ([ADR-0039](docs/adr/0039-a-scripted-sound-may-lead-or-trail-its-words.md)); `hold` keeps a take sounding that many seconds, 120 at the most, by playing it round with each repeat fading into the next, and fades it out at the end ([ADR-0040](docs/adr/0040-a-scripted-sound-may-be-held.md)). A cue needs `t`, `sound` or both. `npm run cues:narration` writes the second each cue is spoken at into the audio manifest, and `npm run audit:sync` prints the cue sheet |
| `features[]` | `{ type: road|creek|fence|works|trench, name, pts }` lines, `{ type: redoubt|battery|ship|camp|water, poly }` polygons (`water` draws a shoreline the modern ground no longer shows), `{ type: smoke, at, rate, spread }` a burning town or ship, drawn as a disc of radius `spread` m while its `from` and `until` last, and not at all when it has neither (`rate` must be above 0 and is **not drawn**), `{ type: airstrike, at, spread, h, from, until, aircraft? }` aircraft bombing round `at` (radius `spread` m; `h` is the heading the flight follows; `aircraft` names the exact aircraft type for battle sound), `{ type: drop, kind: para|glider, zone, h, craft, units, from, until }` an airborne landing (`zone` is the polygon where the men came down, `h` the run-in heading, `craft` the aircraft or gliders, `from` and `until` the first and last man or glider down; each of `units` must stay `hidden` until its first visible key at or after `until`, where it has formed, and is in one drop only; the map outlines `zone` from `from` to `until`, and shows the approach, landing and rally; [ADR-0011](docs/adr/0011-airborne-drops.md), [ADR-0013](docs/adr/0013-gliders-at-the-transports-pace.md)), `{ type: landing, kind: lvt|boat, beach, h, craft, units, from, until, knots? }` an amphibious landing (`beach` is a polygon across the waterline where the craft come in, `h` the run-in heading, `craft` how many, `from` and `until` the first and last craft in, `knots` their speed, 4 for an LVT and 8 for a boat by default; `sim.js` plans each craft's run on `h` to the beach, or, for a boat, to the seaward edge of a standing `reef`, and its men wading in; each of `units` must stay `hidden` until its first visible key at or after `until`, where it has formed, late enough for its men to wade ashore at 1 m/s, and is in one drop or landing only; the map outlines `beach` during the landing. Set `from` and `until` equal for a single touchdown. If a unit appears at that instant, its men have one minute to unload and gather; [ADR-0025](docs/adr/0025-amphibious-landings.md)), `{ type: reef, poly }` the reef flat, which a boat cannot cross while it stands (`from` and `until` follow the tide) and an LVT can, `{ type: gunfire, at, spread, from, until, salvo? }` naval gunfire within `spread` m of `at` (`salvo` is the number of shells in a salvo, 4 by default. A ship firing at `at` uses this area and salvo size), `{ type: cave, side, mouths, units?, fire?, sealed? }` a cave or tunnel position (`mouths` are `[x, y, h]`, `h` the way each fires; `units` the garrison the record names; `fire` the spans it fired, each `{ from, until }`; `sealed` when it was blown or burnt shut; it needs `units` or `fire`; each time a garrison unit comes into sight while the cave stands it must be within 250 m of a mouth; [ADR-0026](docs/adr/0026-cave-and-tunnel-defence.md)), or `{ name, at, rot }` labels; `from` and `until` show a feature only between those times, which is how siege lines get dug |
| `tints[]` | `{ from, until, color }` a recorded weather interval, such as a snowstorm; the clock shows a cloud from `from` to `until`; `color` is **not drawn** |
| `trees` | `density` in trees per square metre; `clear` is a list of polygons left bare, such as a summit |
| `fields` | polygons of cleared farmland, tinted lighter and kept free of trees |
| `sound` | `{ kit: { <side>: <kit> } }`, mapping each side of a World War battle to its sound library kit (`us`, `uk`, `fr`, `de`, `jp`) |
| `sources[]` | shown under Sources in the sidebar |

Unit types: `infantry`, `light_infantry`, `militia`, `riflemen`, `cavalry`, `artillery`, `armor`, `ship`.
An `armor` unit's `strength` counts vehicles, not men.
A `ship` unit's `strength` counts ships: a whole number, one or more at its first key. `guns` weighs its fire in
the battle sound, as for artillery.
A ship may be `hidden`, `line` (on station or at anchor), `column` (under way), `firing`, `retreat` (withdrawing) or
`surrender` (struck), and never `skirmish`, `charge` or `rout`. `npm run check` fails a ship whose visible key is off
the water the map draws: ground at or below `water`, or a `water` polygon standing at that time. Every map draws a
ship with its own ship sign. See [ADR-0024](docs/adr/0024-ship-units.md).
States: `hidden`, `column`, `line`, `skirmish`, `firing`, `charge`, `retreat`, `rout`, `surrender`.
The card shows a unit's state and its `strength` as the replay runs.
Positions between keys are straight-line interpolation, so add keys where a unit follows a road.

## Licence

The code and Field Glass's own text and images are under the [MIT licence](LICENSE), copyright Dave Vause.
Terrain, map data, fonts and sound recordings from others keep their own licences, and the Field Glass, Vauseware and Vause
Consulting names and icons are trademarks, not MIT: see [THIRD_PARTY.md](THIRD_PARTY.md). Forks are
welcome; the repo takes issues, not pull requests ([CONTRIBUTING.md](CONTRIBUTING.md)). Please follow the
[Code of Conduct](CODE_OF_CONDUCT.md) and report security problems as [SECURITY.md](SECURITY.md) describes.
