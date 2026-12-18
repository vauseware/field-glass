# Field Glass

A browser app that replays historical battles from the written record. Regiment-sized units follow
keyframed timelines on real terrain while a narrator reads the account. You pan, zoom and scrub time.
Nothing is simulated that would change the outcome. It is built for a laptop with integrated graphics.

Play it at https://fieldglass.vause.io.

![The start screen](docs/screenshots/start-screen.png)

## The start screen

A compass covers the page until the battle list or the first map frame is ready. Choose a war on the
timeline along the foot of the screen. The list gives each battle's running time. Beside it is a
chapter from a random battle, drawn on the map you'll see when you play.

On your first visit the dedication shows for 30 seconds, then fades. Esc or × closes it early, and
**Dedication** opens it again. Its **Sidi Bou Zid** link opens that battle at its start.

The speaker beside **Credits**, and on the dedication, mutes the march; so does **M**. The browser
remembers this for music and battle sound across wars and reloads. Narration has its own volume in
Settings.

**Credits** opens [the credits page](credits/index.html): the full dedication, dated 12/25/2026, under the
byline, then the people, recordings, maps, terrain, type and software behind Field Glass. Expand a battle
under **Battle sources** to read its references. [Release notes](credits/#releases) lists the ten latest
tagged releases, newest first. A GitHub icon in the sidebar links to the source. **All battles** returns
to the war you were browsing.

## Playing a battle

### The cover and the opening

![The cover of Cowpens](docs/screenshots/cowpens-cover.jpg)

A battle opens on its cover: the whole map, with the battle's name, date and place and **Begin replay**.
The other panels are hidden. Browsers play sound only after a click or a key, so the cover waits for
one. The first click, or any key but Esc, starts the opening and does nothing else.

The opening holds the title, fades it, and cuts to the first chapter's frame. The panels return, the
clock starts and the narrator reads the first line. If the battle starts before its first chapter, that
chapter's title shows and its line is read as the opening ends. Any click, key or scroll cuts to the
end of the opening.

The opening runs once per load, from the cover or from the start screen. Back and Forward into a
battle reload its bare link, so they show the cover too. A link with a time or a flag skips the cover,
and Play never runs the opening there. See [ADR-0009](docs/adr/0009-opening-shot.md) and
[ADR-0034](docs/adr/0034-click-to-start-cover.md).

### The maps

Each war has its own north-up map.

| War | Map | What to look for |
| --- | --- | --- |
| Revolution | [The engraved folio](docs/map-studies/guilford-a.webp) | Short strokes run downhill. Close rows mark steeper slopes. |
| War of 1812 | [The navigator’s chart](docs/map-studies/queenston-heights-a.webp) | Compass lines give bearings. Dashed trails show past movement. |
| Civil War | [The relief atlas](docs/map-studies/gettysburg-b.webp) | Read the ridges in gold and the lower ground in green. |
| First World War | [The trench sheet](docs/map-studies/somme-a.webp) | Trace the contours against the grid. |
| Second World War | [The situation map](docs/map-studies/sidi-bou-zid-a.webp) | Read the unit signs against the terrain. Press L for the key. |

Cowpens, Chippawa, Gettysburg and the Somme, with Chapters closed. The Second World War's map is under
[the account](#the-account).

<p>
<img src="docs/screenshots/cowpens.jpg" width="49%" alt="Cowpens on the engraved folio at 7:30 AM, the main line">
<img src="docs/screenshots/chippawa.jpg" width="49%" alt="Chippawa on the navigator's chart at 5:30 PM, the charge">
<img src="docs/screenshots/gettysburg.jpg" width="49%" alt="Gettysburg on the relief atlas at 5:02 PM on 2 July, Rose Woods and the Wheatfield">
<img src="docs/screenshots/somme.jpg" width="49%" alt="The Somme on the trench sheet at 07:40 on 1 July, Serre and the copses">
</p>

The [comparison gallery](docs/map-studies/index.html) pairs two designs for each war at the same
moments. Enlarge a view and use the arrow keys to compare them. To play either design, put `?study=a`
or `?study=b` before the hash: `?study=b#sidi-bou-zid`. See [the sources](docs/adr/0046-paired-map-studies.md),
[the selection](docs/adr/0047-selected-war-maps.md) and [Sidi Bou Zid's period map](docs/sidi-bou-zid.md).

### The clock and Follow

The sidebar starts with the date, a sun or moon, the time and the replay speed. A cloud marks a
recorded weather interval.

The replay sets its own pace. It follows the narrator through each timed action and lets every line
finish, the closing note included. Between lines it hurries through quiet stretches and gives moving
units more time. Panning, zooming and muting the narrator do not change the timing. See
[ADR-0050](docs/adr/0050-automatic-replay-pace.md).

**Follow the action** starts on. As each chapter begins, the map moves to its action and holds steady
while you read. Drag to pan; scroll or pinch to zoom, up to 10 times the scale of the whole map.
Moving the map turns Follow off. The **Follow** switch beside the clock shows On or Off; click it or
press F. Picking a chapter turns Follow back on. The sidebar always shows the chapter's title and
account. See [ADR-0051](docs/adr/0051-follow-the-chapter.md).

Full screen keeps the account and controls beside the map.

Point at the map to see the **elevation profile** below the account: a west–east line through the
pointer, even when zoomed in, with a dot at the pointer's height in metres. Off the map it shows the
map's centre line. The profile exaggerates height and uses the modern terrain grid. It shows in windows
taller than 650 pixels with Chapters closed. See [ADR-0048](docs/adr/0048-elevation-on-the-sheets.md).

### The account

![The Chapters panel at Sidi Bou Zid](docs/screenshots/chapters.jpg)

Under the clock the sidebar shows the chapter's number and title, then the narration script
(`narration`, or `text` when a chapter has none) a page at a time. A page holds whole sentences in at
most six lines, and a dot marks each page. A sentence too long for a page breaks at a semicolon.

A page turns as the narrator starts its first sentence, at that sentence's mark in the line's
`audio/manifest.json` (`pageTimes` in `sim.js`). The marks still apply with Narration at zero. A chapter
with no recording, or one reached by a scrub, turns its pages on the battle clock instead, giving each
page a share of the chapter by its length (`captionPage` in `sim.js`), so scrubbing back shows the earlier page. A joined chapter's title and
text wait until its line starts.

A fine ring in the map's colours briefly marks the unit the narrator describes. It pulses or turns
slowly with the voice, and holds still on pause or under reduced motion. A selected unit takes
priority until you close its card.

**Chapters** shows the full reference `text` beside the map. The highlight and count follow the replay;
pick a title to jump to it. [List only](docs/screenshots/chapter-list.jpg) hides the passage so more
titles fit, and Show text brings it back. A battle of more than one day lists its chapters by day.
**Details** shows the forces, outcome and losses, and the link at the end of the replay jumps to the
Outcome. **Sources** scrolls the references and sound credits in the sidebar while the map stays in view.

A link with a time opens with Chapters open. A bare link and `,play` open with it shut, and `,outcome`
opens Details at the Outcome. Play closes Chapters.

### Unit cards

Click a unit, or its name in the account or the Chapters list, to open its card. The heading matches
the unit's sign and short name on the map. Below it are the description (scroll a long one), the
commander when known and the side. The bottom line tracks strength and state as the replay runs. Each
card uses its map's colours and type. Point at a unit for a tip with its name, commander, side, type,
strength and state.

A unit's name in the text has a dotted underline. A click, or Tab and Enter, opens the card and rings
the unit where it stands. The map does not move and Follow keeps its setting. A card opened from a name
closes when the chapter changes. The name of a unit not on the field is plain text. See
[ADR-0019](docs/adr/0019-story-unit-links.md) and [ADR-0032](docs/adr/0032-story-links-ring-the-unit.md).

The card stands off its unit on a leader line, on whichever side covers least of the unit, its
neighbours, their names and the chapter's focus, and off the sidebar. It keeps that side while the
battle plays unless another is clearly better. When the unit is off the window or under the sidebar,
an arrow at the window's edge points to it.

A click on another unit hands the card on. A click anywhere else but the card or a name closes it, as do
× and Esc. Dragging or pinching the map does not, nor does opening Chapters, Report, Settings or full
screen. The card closes when its unit leaves the field. See
[ADR-0041](docs/adr/0041-the-card-stands-off-its-unit.md).

### The bar and the keys

The bar along the foot of the window holds, from the left: **All battles** (a house), a K key cap over
"keys" for the shortcuts, an L key cap over "legend" for the Legend, Play, the scrubber, **Settings** (a gear),
**Sound** (a speaker) and **Full screen**. A tick above the scrubber marks each chapter, the current one
taller. Point at the scrubber for the nearest chapter's title and time; click to seek. A scale of hours,
or of days for a long battle, runs under it. At the end, Play becomes Replay.

The Legend shows this battle's sides and unit types in the map's own signs, the marks for its features,
and reading tips. The keys, from `SHORTCUTS` in `app.js`:

| Key | Does |
| --- | --- |
| Space | Play or pause |
| ← → | Step back or forward 30 seconds, or a 240th of a long battle |
| F | Follow the action on or off |
| P | Show or hide frames per second (FPS) at the top left of the map |
| M | Sound and music on or off |
| S | Settings open or closed |
| L | The Legend |
| K | The keyboard shortcuts |
| Esc | Close the top panel |

The FPS counter starts hidden. It counts map redraws, even while paused. Esc closes one layer per press:
a dialog, then What Changed, Settings, Chapters and the unit card.

### Settings and sound

**Settings** holds the **Battle sound** switch and three volumes: Sound (battle sound), Music and Narration. The
browser keeps the volumes for every battle (`fieldglass.volume` in `localStorage`; the old
`fieldglass.titles` and `fieldglass.captions` keys are ignored). The switch, the speaker on the bar and
M all turn battle sound and music on and off together, for every battle (`fieldglass.sound`). Both
start on. At Narration zero nothing is read, and the timing stays the same.

**Music** is all recorded, and public domain or CC0 in both performance and tune (`music/manifest.json`,
credited in [THIRD_PARTY.md](THIRD_PARTY.md)). The start screen plays a period march for the war on
show. A battle plays a low orchestral score shared by every war, one piece per mood: the approach
through the opening and quiet stretches, the battle piece (all but silent while anything fights), and
the aftermath once the fighting is over and the account is in its last chapter. Music ducks under the
narrator and stops on pause. See [ADR-0042](docs/adr/0042-period-music.md) and `music.js`.

**Battle sound** is heard as from above the field. Every battle has `cues`. A cue that names a take
plays it once as the narrator speaks the cue's words, from the cue's unit, without ducking. In a battle whose cues name takes, the chance events of guns, ships and small arms are silent.
At Narration zero the replay lands on each timed sound cue for one frame, and the chapter clock catches
up on the next ([ADR-0038](docs/adr/0038-the-clock-follows-the-voice.md)). At Sidi Bou Zid the music
opens and closes the replay, a distant field sounds while fighting lasts, and sounds keep their stereo
position when you move the map.

Under the scripted sounds run eight layers (`sound.js`, `docs/specs/battle-sound.md`,
[ADR-0027](docs/adr/0027-held-sound-layers.md)):

- aircraft, matched to the type each air strike names
- artillery
- naval guns
- big explosions: mines, and bombs under air strikes
- massed small arms
- cavalry charging at the gallop
- airborne transports and glider tugs while they fly
- a far rumble while fighting is on screen: distant guns in the World Wars, distant musketry and cannon
  in the black-powder wars ([ADR-0044](docs/adr/0044-the-black-powder-wars-have-a-far-rumble.md))

The mix is sparse: at most three sounds at once, and each layer plays one event at a time from where
the fighting is loudest, never one sound per shot ([ADR-0029](docs/adr/0029-sparse-representative-mix.md)).
A take that plays to its end fades over the last quarter heard, at most 1.5 s, so no sound stops dead;
held layers cross-fade instead.

## What the map draws

**Units.** A unit has one sign, whatever its strength, and its point shows its facing. A dashed track
shows up to an hour of past movement. A bar under the sign marks firing or skirmishing; a dashed bar
marks a rout. A surrendered unit is grey and struck through. Units appear where and when their keys put
them.

**Crowds.** Where units crowd together, the map tries a smaller sign at the recorded position. A solid
line joins a displaced sign to a dot at that position. Point at a group or pause to see more signs, and
zoom in to separate the rest. Click the sign, dot or name to open the card. The selected unit, and the one the
narrator points out, get a full sign at the recorded position. See
[ADR-0056](docs/adr/0056-crowded-unit-signs.md).

**Labels.** Unit names take space before place names, and a short line may join a name to its sign.
When every place is marked “about here”, the map prints one note beside the scale.

**Air strikes and naval gunfire** are a dashed circle round the target, lettered AIR ATTACK or GUNFIRE
while they last. Aircraft cross the circle on the attack heading, bombs burst inside it and leave smoke,
and the last flight flies on off the map. Under reduced motion the strike stays over the target.

**Ships** show their bows, decks and wakes; zoom in for sails, funnels and gun mounts. A coloured rim
marks the side. A ship's guns turn to the shore, and each discharge flashes and puffs smoke. Bright
shell tracks lead to the salvo's burst and dust. If the guns are off the map, only the bursts show.
Pause holds the shells in flight; reduced motion shows a still salvo. See
[ADR-0055](docs/adr/0055-landings-and-ships.md) and [ADR-0057](docs/adr/0057-naval-salvos.md).

**Airborne drops.** A dashed outline marks the drop zone while troops arrive. Transports release strings
of parachutes that drift with the wind. Gliders leave their tugs, turn, land and roll to a stop. Shadows
follow the relief and meet the craft as they land. Small dots show the men gathering, and the unit sign
takes over at the recorded time and place. One aircraft represents a group. Pause holds the
picture. See [ADR-0011](docs/adr/0011-airborne-drops.md) and
[ADR-0054](docs/adr/0054-flights-and-landings.md).

**Amphibious landings.** A dashed outline marks the beach while troops arrive. Landing craft come in from the map's edge.
Tracked vehicles cross a reef; boats stop at its edge while the tide is out. White rings mark groups
wading ashore, and the men gather into their units on the beach. Where the record puts a company at the
waterline at touchdown, its sign appears as the ramps go down and the men form up on the sand over the
next minute. Empty boats back away and head out to sea. See
[ADR-0025](docs/adr/0025-amphibious-landings.md).

The paths, heights and scatter of aircraft, the hulls and wakes of ships, and the aim points and timing
of individual rounds illustrate the recorded action.

**Fires.** A burning town or ship is a grey disc while it burns.

**Caves and tunnels** are drawn as their mouths, not their garrison. A mouth changes colour while the
cave fires and is crossed once it is sealed. Garrison units keep their own keys, so a garrison the
record keeps underground stays off the map, and one that comes out does so at a mouth. The Legend says
so, and the account should say so where it names the garrison. See
[ADR-0026](docs/adr/0026-cave-and-tunnel-defence.md).

**Quiet stretches.** A quiet stretch runs at the battle's `lapse` rate until 90 seconds before the next
movement, appearance or fight; the chapter's `speed` applies from there, and the chapter clock fits both
to the narrator's line. A siege bombardment does not count as movement, so Yorktown's days of gunnery
pass in seconds. Nor do guns or ships firing from where they stand. Naval gunfire counts only as it
starts and stops, and a cave only as it opens fire and as it is sealed.

## Report a problem

Choose **Report** on the start screen or beside Sources in Chapters, or **Report a problem** on the
error screen when the list or map fails to load. Pick a category, describe what you noticed, and leave
an email address if you want a reply. The form pauses the replay. The report includes the battle,
chapter, selected unit, a link to the replay time, and your browser, operating system and window size;
from the start screen it links to the current war. If sending fails, the form keeps your text. Close
the form and press Play to continue.

## What Changed

When an update is ready, **What Changed** lists the changes and offers **Reload**. The battle plays on
until you choose. Reload restarts the chapter on screen and keeps a paused battle paused. **Last 10
releases** opens the release notes in a new tab. × or Esc dismisses that update for the tab.

On your next visit after an update, the panel lists the changes since your last visit, newest first. It
skips first visits and the update you just accepted. The browser keeps the last build and note count in
`fieldglass.version`. If storage is blocked, open tabs still get the reload prompt.

## Run locally

```
npm run serve      # python3 -m http.server 8000
open http://localhost:8000/#cowpens
npm run check      # validates every battle and self-checks sim.js
```

`npm run check` also measures each battle's running time with the player's chapter clock, writes it to
`battles/index.json`, and fails a battle whose `war` has no entry in `WARS` (`splash.js`).

[CONTRIBUTING.md](CONTRIBUTING.md) covers checking a change, reporting an error in the record and
forking the repo. The repo takes issues, not pull requests.

To repair a saved narration take, put an FFmpeg filter in `narration.json` under
`encoding.sourceFilters`, keyed by the original MP3's name without `.mp3`. The encoder applies it after
the voice filter and gives the result a new filename. Lexington Green, for example, fades to silence
after “hurt” to remove a burst at the end of its take.

## How it fits together

The replay is static files; only problem reports need the Worker (`worker.js`). `index.html` is the
shell. `app.js` runs the camera, the clock and the panels. `themes.js` picks a battle's sheet, and
`themes/` holds the five sheets and their paired studies. `sim.js` is the timeline logic and has no DOM.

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
| `,opening` | Holds the opening at its title, for screenshots |
| `,bench` | Measures the cost of a frame |

Flags in another order do not match, and the battle opens paused at its start. Once a battle loads, the
address becomes its bare link.

Other links:

| Link | Does |
| --- | --- |
| bare URL | The start screen on the Revolution |
| `#ww2` | The start screen on a war: `revolution`, `war-of-1812`, `civil-war`, `ww1` or `ww2` ([ADR-0005](docs/adr/0005-start-screen-per-war-timeline.md)) |
| `?plan=yorktown` | Picks Yorktown for the Revolution's preview |
| `?study=a`, `?study=b` | Plays a war's paired study instead of its map |
| `?mixer` | A fader per sound layer, and sliders for the sound budget, each layer's gap and rate, and small arms on or off |

A battle link skips the start screen, and All battles then returns to that battle's war.

Every battle plays on its war's map; the earlier animated views, Immersive mode and its tilted view are
gone. An old `?theme=` is ignored, and an old link ending in `,immersive` or `,title` opens the battle
paused at its start. See [ADR-0052](docs/adr/0052-the-flat-sheets-are-the-only-design.md).

`bash tools/bench.sh 'guilford@14:02,play,warp'` runs `,bench` in headless Chrome and prints
milliseconds per frame and how long the map layer took to build. Start the link with a query to measure
a paired study: `'?study=b#guilford@14:02,play,warp'`.

`tools/fixtures/` holds test fixtures, not battles. `landing/make.py` builds an invented atoll with an
LVT wave, a boat wave on the reef, ships and naval gunfire. `caves/make.py` builds an invented ridge held
from caves and tunnels, with a garrison that never shows, one that sorties, and caves sealed.
`npm run check` tests `sim.js` on both. `bash tools/fixtures/stage.sh <dir>` copies the site into `<dir>`
with the fixtures listed as battles, for screenshots of `#landing-fixture` and `#caves-fixture`.

## Add a battle

1. Add `battles/<id>/battle.json` and list it in `battles/index.json` with `id`, `name`, `date` (ISO)
   and `war`. `npm run check` keeps the list in date order; the start screen groups it by war. Each
   battle is generated by its `make.py`, the easier way to write a timeline: edit it, run it, check.
2. Fetch terrain: `python3 tools/fetch_terrain.py LAT LON HALF_METRES COLS battles/<id>/terrain.json`.
   HALF_METRES is half of `extent`. US battlefields come from USGS 3DEP at 10 m. Elsewhere add
   `--copernicus` for the Copernicus GLO-30 surface model at 30 m, and put its licence credit (the
   `source` in terrain.json) in the battle's `sources`.
3. `npm run check`.

### battle.json

Coordinates are metres from `origin` (the lat/lon at the map centre): x east, y north. Headings are
compass degrees. Times are the local clock, `HH:MM`, or `YYYY-MM-DD HH:MM` for a battle of more than a
day; a battle uses one form throughout. Positions between keys are straight lines, so add keys where a
unit follows a road.

Fields marked **not drawn** were read by the earlier animated views. The battles still carry them.

| field | meaning |
|---|---|
| `extent` | map width and height in metres, centred on `origin` |
| `theme` | the war whose map draws the battle (`themes.js`): `revolution`, `war-of-1812`, `civil-war`, `ww1` or `ww2`; by default the war the date falls in, else `revolution` |
| `start`, `end`, `sunrise`, `sunset` | battle clock; the clock shows a moon before `sunrise` and, if `sunset` is given, every night |
| `speed`, `lapse` | the base replay rate, and the rate for quiet stretches (default `speed × 6`, at most 7200); the chapter clock fits both to the narrator ([ADR-0050](docs/adr/0050-automatic-replay-pace.md)) |
| `water` | elevation in metres at or below which the DEM is drawn as water (rivers are flattened to about 0) |
| `menPerDot` | men per dot of a unit's footprint (5 for a small battle, 10 or 20 for a large one). Troops landing by air or sea appear in groups until they form up. The footprint also sizes Follow's frame and guides landings |
| `wind` | optional map vector `{x, y}`: the direction of parachute drift |
| `smoke` | scaled the smoke from firing units; **not drawn** |
| `sides` | `{ id: { name, color, light, dark, wax?, tracer? } }`; the maps show `name` and `id` in each side's own colours, the first side blue and the last red; `color`, `light`, `dark`, `wax` and `tracer` are **not drawn** |
| `units[]` | `id, side, name, short, commander, type, strength, guns?, loose?, ranks?, length?, keys[]`; `short` is the map label; `loose` and `ranks` shape the footprint; `length` (metres, default 100) also sizes a ship; `guns` is its number of guns, which weighs its fire in the battle sound |
| `keys[]` | `{ t, x, y, h, state, strength, aim? }`; omitted fields carry forward from the previous key. A firing ship's `aim` is a shore point `[x, y]`, held until the ship changes aim or stops firing |
| `events[]` | the chapters, `{ t, title, text, at: [x, y], view, speed, when, narration?, joined?, cues? }`: see below |
| `features[]` | lines, polygons, labels and dated actions: see below |
| `tints[]` | `{ from, until, color }` a recorded weather interval, such as a snowstorm; the clock shows a cloud from `from` to `until`; `color` is **not drawn** |
| `trees` | `density` in trees per square metre; `clear` lists polygons left bare, such as a summit |
| `fields` | polygons of cleared farmland, tinted lighter and kept free of trees |
| `sound` | `{ kit: { <side>: <kit> } }` maps each side of a World War battle to a sound kit (`us`, `uk`, `fr`, `de`, `jp`) |
| `sources[]` | shown under Sources in the sidebar |

**Unit types:** `infantry`, `light_infantry`, `militia`, `riflemen`, `cavalry`, `artillery`, `armor`,
`ship`. An `armor` unit's `strength` counts vehicles. A `ship` unit's `strength` counts ships, a whole
number, at least one at its first key, and its `guns` weigh its fire as for artillery.

**States:** `hidden`, `column`, `line`, `skirmish`, `firing`, `charge`, `retreat`, `rout`, `surrender`.
A ship is never `skirmish`, `charge` or `rout`; for a ship, `line` is on station or at anchor, `column`
under way, `retreat` withdrawing and `surrender` struck. `npm run check` fails a ship whose visible key
is off the water the map draws: ground at or below `water`, or a `water` polygon standing then. Every
map draws ships with their own sign. See [ADR-0024](docs/adr/0024-ship-units.md).

#### Chapters (`events[]`)

| field | meaning |
|---|---|
| `t` | when the chapter starts |
| `title`, `text` | the title, and the full reference record shown in Chapters |
| `narration` | the script read aloud and shown in the account, when it is not `text` |
| `at`, `view` | the focus of Follow's frame, and its width in metres |
| `speed` | the chapter's base replay rate; each chapter resets to the battle's `speed` |
| `when` | a time the sources record, for the earlier views' caption; **not drawn** |
| `joined` | `true` makes the line wait for the line before it to end; the title and text wait with it (`docs/specs/narration.md`) |
| `cues` | `{ at, t, unit, state, sound, take, shift, hold }`, in the order their words are spoken ([ADR-0038](docs/adr/0038-the-clock-follows-the-voice.md)) |

A cue needs `t`, `sound` or both:

- `at`: words that occur once in the chapter's line; the cue's moment is the first of them.
- `t`: the battle time of the action they name, inside the chapter and never before the cue ahead.
- `unit`: the unit that acts. It must be on the map at `t` and, with `state`, in that state then.
- `sound`: what is heard. `take` names the library take that plays it, `<era or common>/<file>.m4a`; a
  `sound` with no `take` is on the search list.
- `shift`: plays the take that many seconds after its words, or before them when negative, 5 at most. It
  does not move the clock ([ADR-0039](docs/adr/0039-a-scripted-sound-may-lead-or-trail-its-words.md)).
- `hold`: keeps the take sounding that many seconds, 120 at most, each repeat fading into the next, and
  fades it out at the end ([ADR-0040](docs/adr/0040-a-scripted-sound-may-be-held.md)).

`npm run cues:narration` writes the second each cue is spoken at into the audio manifest, and
`npm run audit:sync` prints the cue sheet.

#### Features (`features[]`)

`from` and `until` on any feature show it only between those times; that is how siege lines get dug.

| type | shape | meaning |
|---|---|---|
| `road`, `creek`, `fence`, `works`, `trench` | `{ type, name, pts }` | lines |
| `redoubt`, `battery`, `ship`, `camp`, `water` | `{ type, poly }` | polygons; `water` draws a shoreline the modern ground no longer shows |
| (no type) | `{ name, at, rot }` | a place name |
| `smoke` | `{ type, at, rate, spread }` | a burning town or ship, drawn as a disc of radius `spread` m while its `from` and `until` last, and not at all without them; `rate` must be above 0 and is **not drawn** |
| `airstrike` | `{ type, at, spread, h, from, until, aircraft? }` | aircraft bombing within `spread` m of `at` on heading `h`; `aircraft` names the type for battle sound |
| `drop` | `{ type, kind: para\|glider, zone, h, craft, units, from, until }` | an airborne landing ([ADR-0011](docs/adr/0011-airborne-drops.md), [ADR-0013](docs/adr/0013-gliders-at-the-transports-pace.md)) |
| `landing` | `{ type, kind: lvt\|boat, beach, h, craft, units, from, until, knots? }` | an amphibious landing ([ADR-0025](docs/adr/0025-amphibious-landings.md)) |
| `reef` | `{ type, poly }` | a reef flat. A boat cannot cross it while it stands (`from` and `until` follow the tide); an LVT can |
| `gunfire` | `{ type, at, spread, from, until, salvo? }` | naval gunfire within `spread` m of `at`; `salvo` is shells per salvo, 4 by default. A ship firing at `at` uses this area and salvo size |
| `cave` | `{ type, side, mouths, units?, fire?, sealed? }` | a cave or tunnel position ([ADR-0026](docs/adr/0026-cave-and-tunnel-defence.md)) |

A **drop**: `zone` is the polygon where the men came down, `h` the run-in heading, `craft` the aircraft
or gliders, and `from` and `until` the first and last man or glider down. The map outlines `zone` from
`from` to `until` and shows the approach, landing and rally.

A **landing**: `beach` is a polygon across the waterline where the craft come in, `h` the run-in heading,
`craft` how many, `from` and `until` the first and last craft in, and `knots` their speed (4 for an LVT
and 8 for a boat by default). `sim.js` plans each craft's run on `h` to the beach, or for a boat to the
seaward edge of a standing `reef`, and its men wading in. The map outlines `beach` during the landing.
Set `from` and `until` equal for a single touchdown; a unit that appears at that instant gives its men
one minute to unload and gather.

Each unit in a drop or landing is in only one of them. It stays `hidden` until its first visible key at
or after `until`, where it has formed; for a landing, late enough for its men to wade ashore at 1 m/s.

A **cave**: `mouths` are `[x, y, h]`, `h` the way each fires; `units` is the garrison the record names;
`fire` lists the spans it fired, each `{ from, until }`; `sealed` is when it was blown or burnt shut. It
needs `units` or `fire`. Each time a garrison unit comes into sight while the cave stands, it must be
within 250 m of a mouth.

## Deploy

`npm run deploy` runs `tools/build.sh`, which copies into `dist/` the page, `credits/`, `app.js`,
`reports.js`, `updates.js`, `sim.js`, `splash.js`, `themes.js`, the sheets in `themes/`, `sound.js`,
`music.js`, the sound and music libraries, and each battle's `battle.json`, `terrain.json` and narration
audio. It uploads `dist/` as the Worker `fieldglass` at https://fieldglass.vause.io/. The vause.io zone
redirects only the bare domain and www to vauseware.com.

**Reports.** Before enabling them, set up
[Cloudflare Email Sending](https://developers.cloudflare.com/email-service/get-started/send-emails/) for
vause.io, verify the destination inbox, and set the Worker secret `REPORT_TO` to it. The Worker sends
from reports@vause.io and takes up to five reports a minute per IP at each Cloudflare location. The
local static server cannot send email; the reports journey mocks delivery.

**Change notes.** For each change viewers will notice, add a short line to [changes.txt](changes.txt),
naming the battle or war where it helps. Keep old lines, so readers who missed several updates see them
all. A build with no new notes still offers Reload.

**Release notes.** Fetch tags before building. The build takes the ten latest release tags reachable
from HEAD (`vYYYY.MM.DD`, with an optional numbered suffix) and their summaries for Credits. With fewer
than ten tags it keeps the snapshot in `credits/releases.json`; copy `dist/credits/releases.json` back
to that file to refresh the unbuilt page.

**Update checks.** The build hashes the files it ships and the notes, and writes the same ID and notes
to the page and `version.json`. Visible tabs check that file every three minutes and on return to the
tab or window. The unbuilt page skips these checks. See [ADR-0049](docs/adr/0049-deploy-notices.md).

## Licence

The code and Field Glass's own text and images are under the [MIT licence](LICENSE), copyright Dave Vause.
Terrain, map data, fonts and sound recordings from others keep their own licences, and the Field Glass,
Vauseware and Vause Consulting names and icons are trademarks, not MIT: see [THIRD_PARTY.md](THIRD_PARTY.md).
Forks are welcome; the repo takes issues, not pull requests ([CONTRIBUTING.md](CONTRIBUTING.md)). Please
follow the [Code of Conduct](CODE_OF_CONDUCT.md) and report security problems as
[SECURITY.md](SECURITY.md) describes.
