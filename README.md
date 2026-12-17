# Field Glass

A browser app that replays historical battles from the written record. Regiment-sized units follow
keyframed timelines on real terrain; the viewer pans, zooms and scrubs time. Nothing is simulated
that would change the outcome. Built for a laptop with integrated graphics.

![The start screen](docs/screenshots/start-screen.png)

Choose a war on the timeline along the foot of the start screen. The list gives the running time
of each battle. Beside it is a chapter from a battle picked at random, drawn on the same map
you'll see when you play. On your first visit, the dedication stays visible for 30 seconds before
it fades out. Press Esc or click × to close it early. Click Dedication to read it at your own pace.
Click **Sidi Bou Zid** in the dedication to open the battle at its start.

Click the speaker beside **Credits** or press **M** to mute the march. The speaker also appears
on the dedication. The browser remembers this setting for music and battle sound across wars and
reloads. Narration has its own volume in Settings.

**Credits** opens [the full credits page](credits/index.html). It lists the people, recordings,
maps, terrain, type and software behind Field Glass. Expand a battle under **Battle sources** to
read its references. **All battles** returns to the war you were browsing.

`npm run check` measures each running time with the same chapter clock the player uses, writes it to `battles/index.json`, and fails if a battle's `war` has
no entry in `WARS` (`splash.js`). `#ww2` opens the start screen on a war (`revolution`, `war-of-1812`, `civil-war`, `ww1`, `ww2`); a
bare URL opens the Revolution. A link with a battle in it (`#cowpens`) skips the start screen, and All battles
returns to that battle's war. `?plan=yorktown` picks Yorktown for the Revolution's preview. See
[ADR-0005](docs/adr/0005-start-screen-per-war-timeline.md).

## What Changed

When an update is ready, **What Changed** lists the changes and offers **Reload**. The battle keeps
playing until you choose. Reload starts the chapter on screen again and keeps a paused battle paused.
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
toggle it. Picking a chapter turns it back on. The sidebar always shows the chapter title
and account during replay, regardless of the animated player’s caption and title settings.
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

## Earlier animated views

An explicit `?theme=` takes precedence over the map selection. For example,
`?theme=revolution#cowpens` opens the animated player shown below, including its tilted view.
Only that player has Immersive mode. The flat maps ignore the `,immersive` flag in older links
and still open at the requested time.

![Cowpens, the main line engaged](docs/screenshots/cowpens-main-line.jpg)
![Kings Mountain, the columns close round the ridge](docs/screenshots/kings-mountain-noose.jpg)
![Guilford Courthouse, the first line](docs/screenshots/guilford-first-line.jpg)
![The Waxhaws, the charge](docs/screenshots/waxhaws-charge.jpg)
![Yorktown, the night of 14 October](docs/screenshots/yorktown-redoubts.jpg)
![Bunker Hill, the first assault](docs/screenshots/bunker-hill-first-assault.jpg)
![Princeton, the orchard](docs/screenshots/princeton-orchard.jpg)

`battles/index.json` lists every battle, in date order; the start screen shows them by war.

## Run locally

```
npm run serve      # python3 -m http.server 8000
open http://localhost:8000/#cowpens
npm run check      # validates every battle and self-checks sim.js
```

[CONTRIBUTING.md](CONTRIBUTING.md) covers checking a change and sending a pull request.

## Deploy

`npm run deploy` copies the page, `credits/`, `app.js`, `sim.js`, `splash.js`, the skins and each battle's `battle.json`, `terrain.json`,
`band.json` where it has one and narration audio into `dist/` (`tools/build.sh`) and uploads it as the Worker `fieldglass`, served at https://fieldglass.vause.io/.
The vause.io zone redirects only the bare domain and www to vauseware.com.

For each change viewers will notice, append a short line to [changes.txt](changes.txt). Name the
battle or war where it helps. Keep old lines in place so readers who missed several updates see all
the new ones. A build without new notes still offers Reload.

The build hashes the files it ships and the notes. It writes the same ID and notes to the page and
`version.json`. Visible tabs check that file every three minutes and on return to the tab or window.
The unbuilt page skips these checks. See [ADR-0049](docs/adr/0049-deploy-notices.md).

Static files only. `index.html` is the shell, `app.js` runs the camera, the clock and the panels, the skins in
`themes/` draw, `sim.js` is the DOM-free timeline logic. `#cowpens@07:45` opens a battle paused at a time of day
(`#yorktown@1781-10-14T20:00` for a dated one); `#cowpens@07:45,play` starts it playing. A bare `#cowpens` opens on
the cover, below. `,warp` pre-runs five seconds of frames, which is how headless screenshots see smoke and the camera;
`,warp,title` also holds the chapter title on screen; `,select=howard` opens a unit's card; `,legend` opens the legend.

## Animated player

The following describes the earlier player available through `?theme=`.

A battle started from its beginning opens like a television programme: the whole map with every unit in place and
no panels, the battle's name over its date fading in and out, then a four-second ease in to the frame Follow
action gives the first chapter. The panels fade back as the camera settles, and only then does the clock start.
It runs once per load, from the start screen or from the cover. A bare link such as `#cowpens` opens on the cover:
the opening held at its title over the whole map, with "Click to begin" under the date and the drawer shut. Browsers
let a page play sound only after a click or a key, so the cover waits for one. The first click, or any key but Esc,
runs the opening on from the title with narration and sound, and does nothing else. Back and Forward into a battle
reload its bare link, so they show the cover too. A link with a time or a flag goes straight to the battle, and Play
there never runs the opening. During the opening any click, key, scroll or drag cuts to the landing. A battle that
opens before sunrise keeps its night wash at dawn under the title. Under reduced motion the title holds still and the
camera cuts. Each skin dresses the title. `,opening` on a link holds the opening at its title, for screenshots. See
[ADR-0009](docs/adr/0009-opening-shot.md) and [ADR-0034](docs/adr/0034-click-to-start-cover.md).

![Cowpens, the opening shot's title](docs/screenshots/cowpens-opening.jpg)

The chrome keeps to the edges of the map (see [ADR-0014](docs/adr/0014-battle-chrome-lower-third.md) and
[ADR-0015](docs/adr/0015-info-drawer-and-immersive-mode.md) and [ADR-0021](docs/adr/0021-key-labels-closers-and-the-way-out.md)).
The bar docks to the foot: **All battles** (a house), the line "K = shortcuts, L = legend", then Play, the scrubber, **Settings** (a gear), **Sound** (a speaker), **Full screen**
and **Immersive**. A tick above the groove marks each chapter, the current one taller in
the skin's accent, and the pointer on the scrubber names the nearest chapter and its time in a tip just above the bar;
a click still seeks. The battle's title sits in a chip at the top left. Its info button opens a 460 px drawer down the
left edge with the place and date, the sides, **Outcome** (the result and each side's losses, `outcome` in `make.py`),
the chapter list, the hint line, and **Sources**. Sources shows references and sound credits
in the drawer. Choose **Back to chapters** to return to the list. The list gives each chapter's time of
day and name, under day headings for a battle of more than one day; a click jumps there and turns Follow back on, and
the current row opens to its whole story. Its **[×]**, Esc and Play close the drawer. An `@time` link opens with it
open, a bare link and `,play` with it shut, and `,outcome` opens it on the Outcome. Every panel closes with a [×] and with Esc.

**Immersive** (key `i`) hides the drawer and the bar and gives the map the whole window; play runs on. The clock,
a clicked unit's card, Settings, the chapter title and the caption strip stay, floating over the map: Follow still
frames the action over the whole window, and the card keeps clear of the clock and the caption. The card is the
skin's own, leaned back a little on a thicker edge with a shadow under it. The caption strip is quieter: smaller type,
a narrower strip at the foot of the window, on the skin's paper made solid, and it follows the Captions switch. The
chapter title shows on its paper band just above it. **Leave immersive** at the top left, `i` or Esc brings the panels
back exactly as they were. The gear beside it, or `s`, opens Settings under them. The two buttons fade after 3 s
without a pointer or key and return on either; the rest stays. See
[ADR-0033](docs/adr/0033-immersive-mode-keeps-its-overlays.md).

In immersive mode the view tilts from overhead to 50° over 1.6 s, as seen from the south with north still up, and
tilts back on leaving ([ADR-0028](docs/adr/0028-immersive-mode-in-3d.md)). The skin's map lies over the real ground,
with heights drawn 3 times too tall, and each unit stands up from it as a solid block with the skin's own drawing on
top. Unit names stand upright. An aircraft, a glider in the air or an open canopy flies level above the highest ground
it crosses and keeps its shape, while its shadow lies on the ground and follows the relief
([ADR-0031](docs/adr/0031-what-flies-keeps-its-shape.md)). Follow, a drag, the wheel and a click on a unit work as on the flat map.
A battle with a `band.json` has a band of real ground round its map, in the tilted view only. The band is the skin's
plain relief of the country round the map, with its water, and the lines of the battle's own roads and streams that
already run past the map's edge. Nothing else is drawn on it. It fades to the skin's paper at its outer edge, and the
view keeps to the band inside that fade, so Follow's own camera shows at the full tilt even when the action is at the
map's edge ([ADR-0037](docs/adr/0037-a-band-of-real-ground-round-the-map.md)). Saratoga, Lundy's Lane, Gettysburg, the
Somme and Bastogne have one. Without a band the tilted view
never looks past the map's edge. Near the edge it first lowers its tilt, down to 30°, so Follow keeps action near the
edge close to the middle of the window. The tilt eases down and back up, at most 12° a second, and never jumps
([ADR-0036](docs/adr/0036-tilt-lowers-before-it-slides.md)). Where 30° still looks past the edge, or the view is too big
for the map, it comes closer or slides until the map fills the window to every edge
([ADR-0030](docs/adr/0030-tilted-view-keeps-to-the-map.md)). So its widest view shows about half of the map, the
wheel zooms out no further, and a Follow frame wider than that is cropped. The skin's scale
and sheet furniture are not shown, because a scale is true only on a flat map. **3D in immersive mode** in Settings
turns this off (`fieldglass.3d`), and immersive mode then stays overhead; turned off inside immersive mode, the view tilts back at once. So does it in a browser without WebGL, and
under reduced motion the view changes at once. `view3d.js` draws it with [three.js](https://threejs.org/), which the
page loads from `vendor/three/` only when immersive mode first needs it. The view draws fewer block sides, then
smaller canvases, if frames run slower than 30 a second.

![Kings Mountain in immersive mode](docs/screenshots/kings-mountain-immersive-3d.jpg)

On the bar, a K key cap over "keys" and an L key cap over "legend" name the two keys that open the dialogs; a click on
either does the same. **Legend** lists only the symbols the battle uses. The keys, as the shortcuts panel
lists them from `SHORTCUTS` in `app.js`:

| Key | Does |
| --- | --- |
| Space | Play or pause |
| ← → | Step back or forward 30 s, or a 240th of a long battle |
| `f` | Follow action on or off |
| `t` | Time-lapse on or off |
| `c` | Chapter titles on or off |
| `m` | Sound and music on or off |
| `s` | Settings open or closed |
| `i` | Immersive mode on or off |
| `l` | The Legend |
| `k` | The keyboard shortcuts |
| Esc | Close the top panel, or leave immersive mode |

The caption strip centred above the bar shows the chapter's approximate hour and its name, then the narration script
(`narration`, or `text` when a chapter has none) a page at a time—three lines of whole sentences with a dot for each
page—while the drawer's chapter list keeps the full reference `text`. The pages turn on the battle clock, each
getting its share of the chapter's playing time by its length (`captionPage` in `sim.js`), so scrubbing back shows the
earlier page. While a narrated chapter is read aloud, the pages turn with the voice instead: a page turns as the narrator
starts its first sentence, at that sentence's mark in the line's `audio/manifest.json` (`pageTimes` in `sim.js`). A
sentence too long for three lines breaks at a semicolon, or else the strip grows. When a chapter's line ends and no
joined line waits for it, the strip fades out over 1 s (at once with reduced motion) and comes back with the next line
or chapter. It keeps its place while it is out, so the chapter title and Follow's framing do not move. A chapter with
no audio, and every chapter with Narration at zero, keeps its strip until the next chapter. A battle that starts before
its first chapter shows that chapter's strip and title, and reads its line, as the opening shot ends: the time before
the chapter counts as the chapter's.

A click on a unit opens its card: its name, commander, side and type, and its strength and state as the battle runs.
The unit wears a ring, a circle round its whole body in the skin's colours, like the marker under the player a sports
game hands you: it breathes once in 3 s and three arcs turn round it once in 8 s. Under reduced motion it holds still.
The card stands off the unit, joined to its ring by a leader line, on whichever side covers least of the unit, the
units round it, their names and the chapter's spot, and it keeps off the panels. It steps farther out to clear a crowd,
and keeps its side while the battle plays unless another side is clearly better. The card is frosted glass: the skin's
paper, partly clear, over the map blurred behind it. A click anywhere but the card, a unit or a name in the story closes
it, as do its [×] and Esc; a drag or a pinch of the map does not, and nor do immersive mode's buttons, Settings or full
screen, which change only how the moment is seen. A click on another unit hands the card on. See
[ADR-0041](docs/adr/0041-the-card-stands-off-its-unit.md).

A unit's name in the story, in the caption or in the drawer's open chapter, is a link with a dotted underline. A click,
or Tab and Enter, opens the unit's card and rings the unit where it stands. The camera does not move, and Follow action
stays on or off as it was. The ring holds until the chapter changes, another name is clicked or the map is clicked; a
chapter change also closes the card. While the unit is off the window or under a panel, a small arrow at the window's edge points to it. A name whose unit
is not on the field is plain text. See [ADR-0019](docs/adr/0019-story-unit-links.md) and
[ADR-0032](docs/adr/0032-story-links-ring-the-unit.md).

The clock sits in the top right corner with the skin's dial, the time over its date, the speed under the time, and to
the right two switches, **Follow action** and under it **Time-lapse** (see [ADR-0018](docs/adr/0018-follow-action-on-the-clock.md)
and [ADR-0020](docs/adr/0020-speed-under-the-clock.md)). At default settings the animated view
uses the same chapter clock as the flat maps. The speed reads `»` and the rate while the clock
hurries. Selecting another speed or turning off Follow or Time-lapse returns control to the viewer.
With Follow on, the clock still waits for the voice at a chapter boundary. Joined chapters queue
their lines in order. The next chapter restores its own speed. A scrub or arrow key stops the line.
See [ADR-0038](docs/adr/0038-the-clock-follows-the-voice.md) for timed words and sound.

**Settings** holds **Chapter titles**
(key `c`), **Captions**, **3D in immersive mode** and **Battle sound**, and three volume sliders, Sound, Music and Narration (`localStorage` key
`fieldglass.volume`). Narration sets the level of the voice that reads a narrated battle; at zero nothing is read.
Sound sets the level of the battle sound. The Battle sound switch, the speaker on the bar and `m` all turn battle sound and music off and on for every battle, and stay in step (`fieldglass.sound`). Both are on by default. Music sets the level of the music, all of it recorded and public domain or CC0 in the performance as well as the tune (`music/manifest.json`, credited in [THIRD_PARTY.md](THIRD_PARTY.md)). The start screen plays a period march for the war on show. A battle plays an orchestral score shared by every war, one piece per mood picked by the battle: the approach through the opening shot and the quiet stretches, the battle piece all but silent while anything fights, and, once the last fighting is over and the story is in its last chapter, the aftermath piece once over the close. The score is kept very low, so that it never clashes with the battle sound. Music always ducks under the narrator, and stops while play is paused. See [ADR-0042](docs/adr/0042-period-music.md) and `music.js`. Battle sound is heard as from above the field, in eight layers: aircraft (matched to the type each air strike names), artillery, naval guns (ship fire and naval gunfire salvos), big explosions (mines and bombs under air strikes), massed small arms, cavalry charging at the gallop, airborne transports and glider tugs while they fly, and a far rumble while fighting is on screen: distant guns in the World Wars, distant musketry and cannon in the black-powder wars (`sound.js`, `docs/specs/battle-sound.md`, [ADR-0027](docs/adr/0027-held-sound-layers.md), [ADR-0044](docs/adr/0044-the-black-powder-wars-have-a-far-rumble.md)). The mix is sparse: at most three sounds at once, and each layer makes one event at a time from where the fighting is loudest, never one sound per shot ([ADR-0029](docs/adr/0029-sparse-representative-mix.md)). A battle whose `cues` name takes has scripted sounds as its base layer instead: each take plays once as the narrator speaks its cue's words, heard from the cue's unit, and does not duck under the voice. In such a battle the chance events of guns, ships and small arms are silent; with no line read, a cue that has a time sounds as the clock passes it ([ADR-0038](docs/adr/0038-the-clock-follows-the-voice.md)). Every battle has cues. Every take that plays to its end fades out over the last quarter of what is heard, at most 1.5 s, so no sound stops dead; the held layers cross-fade instead. Add `?mixer` to the address for a fader per layer, and a slider for the sound budget, each layer's gap and rate, and small arms on or off. The browser keeps
Chapter titles and Captions for every battle (`fieldglass.titles`, `fieldglass.captions`). When play runs into a
chapter, a row is clicked or the page opens, the chapter's name fades in just above the strip, or the bar with
Captions off, on a soft band of the skin's paper: 0.6 s in, 2 s held, 1 s out on the page's clock. A drag of the
scrubber or an arrow key shows none, nor does the opening shot, which shows the chapter's name once as it ends or is
skipped. See [ADR-0010](docs/adr/0010-chapter-titles.md), and [ADR-0014](docs/adr/0014-battle-chrome-lower-third.md),
which turned ADR-0010's Chapters checkbox for the labels into the Chapter titles switch.
Every unit carries its name when there is
room; labels that would overlap are dropped, biggest unit first.

## Animated skins

Each war gets its own look, a skin (`themes.js`, with the drawing in `themes/`). A skin owns the terrain baked into
the map layer, how units, fire, the fallen and the night are drawn, what shows beyond the map edge, the ambient layers
over the map, the clock, the legend's swatches and the panels' dress (`body.theme-<id>` in `index.html`). A battle
wears the skin its `theme` field names; with none, a battle dated 1812 to 1815 wears the War of 1812 skin, 1861 to
1865 the Civil War skin, 1914 to 1918 the Great War skin, 1939 to 1945 the Second World War skin, and any other
the Revolution skin. `?theme=ww2` in a link
(`index.html?theme=ww2#guilford@14:03`) shows a battle in another skin; the skin may recolour the sides for it. The
Second World War skin paints them olive drab against field grey, and the Civil War skin Union blue against Confederate
red.

Every skin tells the same states apart in its own hand (`themes/marks.js`): a unit standing, on the march, charging,
withdrawing, routed and broken into pieces, or surrendered. See `docs/adr/0017-unit-symbols.md`.

The Revolution skin is an engraved and hand-coloured plan on laid paper. Hachures shade the slopes, woods
are clumped engraved canopies, fields are ruled with furrows, fences zig-zag, creeks and shores are water-lined, and a
compass rose and scale of yards sit in a free corner. Each unit's path is engraved behind it as the battle plays, the
last quarter hour darker than the rest. At night an umber dark falls over the map and a candle lights its middle. The
scrubber is ruled as a scale of hours. Drifting cloud shadows, paper grain and the candle are page layers the browser
composites, so the map canvas never redraws them. The clock's dial is a brass watch with a cream face and blued hands.
A unit is a washed block with an inked point on its front rank; horse are cut corner to corner, the rear half inked.

The Second World War skin (`ww2`) is a reconnaissance photo mosaic on a lamp-lit operations table. The ground is a
sortie's overlapping prints, each a touch askew and differently exposed, its white border captioned only with the place,
the battle's date and the print's number (no invented sortie or camera that could pass for a record):
grey-green relief, bright ploughed fields, dark woods of tree crowns throwing their shadows, hedgerows along the fence
lines. Each unit is a painted counter with its name stencilled on it, behind a chinagraph line along its front that
carries the staff's sign for its arm (a crossed box for infantry, an oval in the box for armor, a dot for artillery, a
slash for horse) and an arrow only while it moves; its men are dark specks on the print. Armor draws a tank for each
vehicle, turned the way the unit faces, and its counter carries a tank before the name. A ship unit draws each ship's
hull in plan, its bow the way it heads and its deckhouse filled in, with a wake astern while it is under way. Fire throws dust and a little smoke, a quarter of what black
powder makes. An air strike is a flight of three dive bombers crossing the target, their shadows on the ground below,
and bombs bursting round it. An amphibious landing's craft are drawn in plan in the side's chinagraph, an LVT a box on its
tracks and a boat square at the ramp, with a wake while under way and the surf over the ramp of a boat hung on a reef; a
man wading wears a pale ring. A reef is pale coral with the surf breaking white along its edge. A cave or tunnel mouth is a
dark opening ringed in its side's chinagraph on the hill side and open the way it fires, its field of fire fanned out
before it while it fires, grey and struck through once sealed. The last side listed draws in red and the others in
yellow, unless a side sets `wax` (and `tracer`) in `battle.json`. A hollow chinagraph arrow shows where each sizeable unit
has come from since the chapter before, a dashed 1 km grid is numbered with its UTM kilometres in the window's margins,
and every fifth round is a tracer. Night falls blue-black with the counters and fire still lit. The story is a yellow
teleprinter tape in capitals whose last page ends STOP, and the clock is a red, yellow and blue sector dial beside a
24-hour clock. The lamp
swaying over the table is a page layer. See `docs/adr/0004-wwii-skin-before-its-battle.md`.

![The Second World War skin previewed on Guilford Courthouse](docs/screenshots/ww2-guilford.jpg)

The Civil War skin (`civil-war`) is a topographical engineer's survey after Hotchkiss and Bachelder: brown contours in
feet with every fifth heavier and figured, woods edged in scallops, red-ochre roads, Prussian-blue streams widening
downstream, worm fences, and a black square for each named building. A regiment is a block in its side's colour, its
front rank heavier, flying its side's own colours (swallow-tailed for cavalry, who also carry a slash); a battery is a
row of guns; small crosses mark the fallen. A meridian arrow and a scale of feet sit in a free corner. Colour a Civil War
battle's sides Union blue and Confederate red in `battle.json`, as Bachelder did. Night falls blue-grey and a lantern
lights the sheet. The panels are ruled linen and the bar and clock blue cloth with a gilt rule, the dial a gilt-rimmed watch, as on the start screen, whose
backdrop is drawn from the same ground. See `docs/adr/0006-civil-war-skin.md`.

![The Civil War skin previewed on Guilford Courthouse](docs/screenshots/civil-war-guilford.jpg)

The War of 1812 skin (`war-of-1812`) is a coastal chart with a blue paper back, as Blunt and the Admiralty sold them:
navy ink on cream, the land washed yellow along its shore, white water lined inside the coast and figured with
soundings in fathoms, hills as short hachures, woods as the chart's tree sign, rhumb lines fanning from a sixteen-point
rose, and a graduated border with the blue backing beyond. A unit is a block in its side's colour under a navy rule;
standing, it flies a flag whose cut names its arm, and on the move a point takes the flag's place. A pecked line marks where it has been. Under a `?theme=` preview the first side is blue
and the last red. The clock's dial is a chronometer, white with navy hands in a brass ring, and the bar and clock
sit on the chart's blue backing. The start screen draws the war's backdrop from the same ground. See
`docs/adr/0007-war-of-1812-skin.md`.

![The War of 1812 skin previewed on Fort Fisher](docs/screenshots/war-of-1812-fort-fisher.jpg)

The Great War skin (`ww1`) is a 1:10,000 trench map, as the Ordnance Survey and the AEF printed them: cream
paper, brown contours with every fourth heavier, woods as ring-on-stalk tree signs, and a squared grid of 1000-yard
squares numbered 1 to 36 inside lettered 6000-yard squares. Every trench and work is red, stepped into fire bays and
traverses, with wire as crosses before it. A unit is a tint of ruled lines in its side's colour behind a heavy
rule, printed solid in a charge, and armor is a tank for each vehicle; a dashed line marks where it has been. An air strike is a flight of three biplane bombers crossing the target, their shadows on the map below, and bombs bursting round it. A "SCALE 1:10,000" bar in yards sits in a free corner, the clock reads as the war diaries
wrote it (2.15 p.m.) beside a trench watch with luminous hands, and at night a star shell drifts over the field. Under a `?theme=` preview the first side is
blue and the last red. The start screen draws the war's backdrop from the same ground, on Yorktown's siege works. See
`docs/adr/0008-first-world-war-skin.md`.

![The Great War skin previewed on Fort Fisher](docs/screenshots/ww1-fort-fisher.jpg)

`,bench` on a link measures the cost of a frame; `bash tools/bench.sh 'guilford@14:02,play,warp'` runs it in headless
Chrome and prints milliseconds per frame and the time the layer took to build. `,immersive` before it
(`'?theme=civil-war#gettysburg@1863-07-03T15:20,warp,immersive'`) opens the battle in immersive mode, already tilted, and the bench then
measures the tilted view's frame, its WebGL work included.

**Follow action** (on by default, key `f`, on the clock card) frames the chapter's focus and every unit near it that moves or fights
in the next four seconds of play, with a margin round them. It holds that frame until the action leaves it or has shrunk
well inside it for four seconds, so a unit at the edge does not move the camera. `node tools/motion-audit.mjs` plays
every battle and counts what would make the view unsteady: camera jolts and zoom reversals, dots that jump inside a
unit, and formations that snap.

**Time-lapse** (on by default, key `t`) hurries through stretches where nothing moves: the clock runs
at the battle's `lapse` rate until 90 seconds before the next movement, appearance or fight. A siege
bombardment does not count as movement, so Yorktown's days of gunnery pass in seconds. Nor do guns or ships firing
from where they stand. Naval gunfire counts only as it starts and stops, and a cave only as it opens fire and as it is
sealed.

A cave or tunnel defence is drawn as its mouths, not its garrison. While a cave fires, muzzle flashes and a little dust
come from each mouth along the way it fires, and tracer where the skin draws it. The units the record puts in it keep
their own keys, so a garrison the record keeps underground stays off the map, and one that comes out does so at a mouth.
The legend says so; a battle's story should say so too where it names the garrison. See
[ADR-0026](docs/adr/0026-cave-and-tunnel-defence.md).

Naval gunfire bursts in salvos while it lasts: every second or so of play, a few shells together round an aim point
near its target, each a gun's flash and a column of dust. Each salvo dispatches a `fieldglass:cue` event on `window`
with `{ kind: 'salvo', x, y, shells }` in world metres, for battle sound to hear. See
[ADR-0025](docs/adr/0025-amphibious-landings.md).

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
3. Optionally, fetch a band of real ground round the map for immersive mode's tilted view (see `band.json` below).
4. `npm run check`.

### band.json

A coarse elevation grid of the country round the map, for immersive mode's tilted view only
([ADR-0037](docs/adr/0037-a-band-of-real-ground-round-the-map.md)). It has the fields of `terrain.json`: `origin`
(`lat`, `lon`), `spacing` in metres, `cols`, `rows`, `source` and `z`, row-major, north row first, in metres above sea
level. Fetch it with the same tool, from the same source as `terrain.json`, on the battle's own `origin`, 256 cells a
side: `python3 tools/fetch_terrain.py [--copernicus] LAT LON HALF_METRES 256 battles/<id>/band.json`. `npm run check`
fails a band whose `origin` is not the map's, which is what centres it on the map, whose grid is not square, or which is
not wider than `extent` by two of its cells a side. It also fails one of 1 MB or more. It sets `band: true` on the
battle's entry in `battles/index.json`, so the page fetches `band.json` only for a battle that has one, and only when
the tilted view is first built. Choose HALF_METRES as the least that keeps `node tools/motion-audit.mjs --tilted <id>`
at 0 in its `edge` and `lowered %` columns. The outer quarter of the band's width on each side is its fade, which the
view does not show at the full tilt. The pilots use 1.075 times `extent` (0.95 for Bastogne).

### battle.json

Coordinates are metres from `origin` (the lat/lon at the map centre): x east, y north. Headings are
compass degrees. Times are the local clock, `HH:MM`, or `YYYY-MM-DD HH:MM` for a battle that runs more
than a day; one battle uses one form throughout.

| field | meaning |
|---|---|
| `extent` | map width and height in metres, centred on `origin` |
| `theme` | the skin (`themes.js`): `revolution`, `war-of-1812`, `civil-war`, `ww1` or `ww2`; by default the skin of the war the battle's date falls in, and `revolution` outside every war |
| `start`, `end`, `sunrise`, `sunset` | battle clock; the map is tinted before sunrise and, if `sunset` is given, every night |
| `speed`, `lapse` | default playback multiplier, and the multiplier for quiet stretches under time-lapse (default `speed × 6`) |
| `water` | elevation in metres at or below which the DEM is drawn as water (rivers are flattened to about 0) |
| `menPerDot` | men per drawn dot (5 for a small battle, 10 or 20 for a large one) |
| `smoke` | scales the smoke from firing units on top of the skin's own amount (default 1; 0 for none); muzzle flashes are unchanged |
| `sides` | `{ id: { name, color, light, dark, wax?, tracer? } }`; `wax` and `tracer` (`[r, g, b]`) are a side's chinagraph and tracer colours in the `ww2` skin |
| `units[]` | `id, side, name, short?, commander, type, strength, guns?, loose?, ranks?, length?, keys[]`; `short` is the map label; `loose` keeps a unit in open order; `ranks` defaults to 2; `length` is a ship's length in metres (default 100) |
| `keys[]` | `{ t, x, y, h, state, strength }`; omitted fields carry forward from the previous key |
| `events[]` | `{ t, title, text, at: [x, y], view, speed, when }` chapters; `text` is the full reference record shown in the drawer's chapter list; the story gives `t` to the nearest hour ("About 3 PM") unless `when` holds a time the sources record; `at` and `view` (metres across) steer the auto-camera; `speed` sets the base playback rate for that chapter (each chapter resets to the battle's `speed`); `narration` is the script read aloud and shown in the live caption strip, when it is not `text`; `joined: true` makes the chapter's line wait for the line before it to end, and its title and caption wait with it (docs/specs/narration.md); `cues` is a list of `{ at, t, unit, state, sound, take, shift, hold }` in the order their words are spoken ([ADR-0038](docs/adr/0038-the-clock-follows-the-voice.md)): `at` is words that stand once in the chapter's line, and the cue's moment is the first of them; `t` is the battle time of the action they name, inside the chapter and never before the cue ahead of it; `unit` is the unit that acts, which must be on the map at `t` and, with `state`, in that state then; `sound` says what is heard and `take` names the library take that plays for it, as `<era or common>/<file>.m4a`; a `sound` with no `take` is on the search list; `shift` moves a take that many seconds after its words, or before them when negative, 5 at the most, and does not move the clock ([ADR-0039](docs/adr/0039-a-scripted-sound-may-lead-or-trail-its-words.md)); `hold` keeps a take sounding that many seconds, 120 at the most, by playing it round with each repeat fading into the next, and fades it out at the end ([ADR-0040](docs/adr/0040-a-scripted-sound-may-be-held.md)). A cue needs `t`, `sound` or both. `npm run cues:narration` writes the second each cue is spoken at into the audio manifest, and `npm run audit:sync` prints the cue sheet |
| `features[]` | `{ type: road|creek|fence|works|trench, name, pts }` lines, `{ type: redoubt|battery|ship|camp|water, poly }` polygons (`water` draws a shoreline the modern ground no longer shows), `{ type: smoke, at, rate, spread }` a burning town or ship, `{ type: airstrike, at, spread, h, from, until, aircraft? }` aircraft bombing round `at` (radius `spread` m, flying on heading `h`; `aircraft` names the exact aircraft type for battle sound), cosmetic like smoke, `{ type: drop, kind: para|glider, zone, h, craft, units, from, until }` an airborne landing (`zone` is the polygon where the men came down, `h` the run-in heading, `craft` the aircraft or gliders, `from` and `until` the first and last man or glider down; each of `units` must stay `hidden` until its first visible key at or after `until`, where it has formed, and is in one drop only; the skin's `air` hook draws the transports, canopies or gliders and the men walking in, in layers, so immersive mode can lay what is on the ground on the ground ([ADR-0031](docs/adr/0031-what-flies-keeps-its-shape.md)); [ADR-0011](docs/adr/0011-airborne-drops.md), [ADR-0013](docs/adr/0013-gliders-at-the-transports-pace.md)), `{ type: landing, kind: lvt|boat, beach, h, craft, units, from, until, knots? }` an amphibious landing (`beach` is a polygon across the waterline where the craft come in, `h` the run-in heading, `craft` how many, `from` and `until` the first and last craft in, `knots` their speed, 4 for an LVT and 8 for a boat by default; each craft runs in on `h` and stops at the beach, or, for a boat, at the seaward edge of a standing `reef`; its men wade in and walk to their unit; each of `units` must stay `hidden` until its first visible key at or after `until`, where it has formed, late enough for its men to wade ashore at 1 m/s, and is in one drop or landing only; the skin's `landing` hook draws it; [ADR-0025](docs/adr/0025-amphibious-landings.md)), `{ type: reef, poly }` the reef flat, which a boat cannot cross while it stands (`from` and `until` follow the tide) and an LVT can, `{ type: gunfire, at, spread, from, until, salvo? }` naval gunfire bursting in salvos of `salvo` shells (default 4) within `spread` m of `at`, cosmetic like an air strike, `{ type: cave, side, mouths, units?, fire?, sealed? }` a cave or tunnel position (`mouths` are `[x, y, h]`, `h` the way each fires; `units` the garrison the record names; `fire` the spans it fired, each `{ from, until }`; `sealed` when it was blown or burnt shut; it needs `units` or `fire`; each time a garrison unit comes into sight while the cave stands it must be within 250 m of a mouth; the skin's `cave` hook draws it; [ADR-0026](docs/adr/0026-cave-and-tunnel-defence.md)), or `{ name, at, rot }` labels; `from` and `until` show a feature only between those times, which is how siege lines get dug |
| `tints[]` | `{ from, until, color }` weather washes over the whole map, such as a snowstorm, fading in and out over ten minutes |
| `trees` | `density` in trees per square metre; `clear` is a list of polygons left bare, such as a summit |
| `fields` | polygons of cleared farmland, tinted lighter and kept free of trees |
| `sound` | `{ kit: { <side>: <kit> } }`, mapping each side of a World War battle to its sound library kit (`us`, `uk`, `fr`, `de`, `jp`) |
| `sources[]` | shown under Sources in the sidebar |

Unit types: `infantry`, `light_infantry`, `militia`, `riflemen`, `cavalry`, `artillery`, `armor`, `ship`.
An `armor` unit's `strength` counts vehicles, not men: one dot per vehicle whatever `menPerDot` is, about
50 m apart in line and 30 m apart in column, and a casualty marker for each vehicle lost.
A `ship` unit's `strength` counts ships: a whole number, one or more at its first key, and a casualty marker for each
ship lost. Its ships keep in line ahead in every state, the leader's bow at the unit's position and heading `h`, each
ship a length and four tenths of one astern of the ship before. `guns` sets its rate of fire, as for artillery.
A ship may be `hidden`, `line` (on station or at anchor), `column` (under way), `firing`, `retreat` (withdrawing) or
`surrender` (struck), and never `skirmish`, `charge` or `rout`. `npm run check` fails a ship whose visible key is off
the water the map draws: ground at or below `water`, or a `water` polygon standing at that time. It also fails a battle
with ships whose skin has no `ship` hook; only `ww2` has one so far. See [ADR-0024](docs/adr/0024-ship-units.md).
States: `hidden`, `column`, `line`, `skirmish`, `firing`, `charge`, `retreat`, `rout`, `surrender`.
A `firing` or `skirmish` state makes the unit smoke; a falling `strength` leaves casualty markers.
Positions between keys are straight-line interpolation, so add keys where a unit follows a road.
A unit changes formation over a minute of battle time, or three seconds of play if that is longer: its dots walk from
their places in one formation to their places in the next. The change is complete at the key that records the new
state; a `rout` or `surrender` starts at its key. See `docs/adr/0016-steady-follow-and-formation-changes.md`.

## Licence

The code and Field Glass's own text and images are under the [MIT licence](LICENSE), copyright Dave Vause.
Terrain, map data, fonts and sound recordings from others keep their own licences, and the Field Glass, Vauseware and Vause
Consulting names and icons are trademarks, not MIT: see [THIRD_PARTY.md](THIRD_PARTY.md). Contributions are
welcome under the DCO in [CONTRIBUTING.md](CONTRIBUTING.md); please follow the
[Code of Conduct](CODE_OF_CONDUCT.md) and report security problems as [SECURITY.md](SECURITY.md) describes.
