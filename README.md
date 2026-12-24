# Field Glass

A browser app that replays historical battles from the written record. Regiment-sized units follow
keyframed timelines on real terrain while a narrator reads the account. You pan, zoom and scrub time.
Nothing is simulated that would change the outcome. It is built for a laptop with integrated graphics.

Play it at https://fieldglass.vause.io.

![The start screen](docs/screenshots/start-screen.png)

## The start screen

A compass covers the page until the battle list or the first map frame is ready. Choose a war on the
timeline along the foot of the screen. The list gives each battle's running time. Beside it, the map loops an
18-second excerpt from a battle picked at random. Gunfire resets when the excerpt loops. The clock follows the units. The preview adds
no narration or battle sound to the march. Use the button beside the caption to pause or play.
The map waits while the dedication is open. With reduced motion it starts paused.

[About](about/index.html) opens Dave Vause’s foreword about making the atlas for his father for Christmas 2026.
**About the Atlas** follows the foreword. It recommends a desktop, laptop or tablet,
explains how the battles are reconstructed and shows
all five maps, illustrations from the unit cards and the British advance at Cowpens.
**All battles** returns to the selected war.

![About Field Glass](docs/screenshots/about.png)

The atlas redirects to **About** when the window is 640 pixels wide or less. On touch-first
devices it also redirects when the window is 500 pixels tall or less. You can read the foreword
and illustrated guide and follow the Credits link. A notice replaces the navigation bar. The **Copy link** and **Share**
icons use the original atlas address, including the battle and replay time. Share appears when
the browser supports it. If copying fails, the notice displays the address for manual copying.
When the window has enough room, the original atlas link opens.

The dedication uses initials for both men. On your first visit on a wider screen, it fades in,
stays for 30 seconds, then fades out.
**Dedication** fades it in again and leaves it open until you press Esc or click ×. Reduced motion skips
the fades. The **Sidi Bou Zid** link opens that battle at its start.
**About Field Glass** at the bottom opens the foreword and illustrated guide.

![The dedication](docs/screenshots/dedication.png)

The march starts with the dedication. If your browser blocks autoplay, click **Play music** on the dedication.

The speaker beside **Credits**, the speaker on the dedication and **M** mute all audio.
The browser remembers that choice across wars and reloads.

**Credits** opens [the credits page](credits/index.html): the full dedication, dated 12/25/2026, under the
byline, then the people, recordings, maps, terrain, type and software behind Field Glass. Expand a battle
under **Battle sources** to read its references. [Release notes](credits/#releases) lists the ten latest
tagged releases, newest first. A GitHub icon in the sidebar links to the source. **All battles** returns
to the war you were browsing.

**How it was made** in the Credits sidebar opens [the story of the project](story/index.html), told by Dave. A slider shows
one minute of Cowpens in nine versions of the app. A second slider wipes between the old and new maps of five
battles. Every picture opens in a zoom view: click or scroll to zoom, drag to move. The page also lists the main design decisions and the tokens spent. Its figures stop at December 24, 2026.

![How it was made](docs/screenshots/story.jpg)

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
<img src="docs/screenshots/gettysburg.jpg" width="49%" alt="Gettysburg on the relief atlas at 5:04 PM on 2 July, Rose Woods and the Wheatfield">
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
A link to another site, here or on the credits page, opens in a new tab, so the replay keeps its place.

A link with a time opens with Chapters open. A bare link and `,play` open with it shut, and `,outcome`
opens Details at the Outcome. Play closes Chapters.

### Unit cards

Click a unit, or its name in the account or the Chapters list, to open its card. The heading shows
the short name from the map. The icon pairs headgear from the army and period with a symbol
for the unit type. Infantry have crossed long guns, light infantry a bugle, riflemen a target
and militia a powder horn. Mounted cavalry have crossed sabres and a horseshoe. A carbine
replaces one sabre for dismounted cavalry. Armoured reconnaissance has binoculars.

Artillery and armour cards show the gun or vehicle. A flash at the muzzle shows when it fires.
Where a unit had several models or the record leaves the model open, the card shows one
typical of its army and period. The icons represent the formation and its role. They do not
establish the exact equipment carried that day.

Ships appear in profile with the rig, ensign and armament of their navy and period.
The heading gives the class or type. When a ship fires, its guns flash on the card.
A ship recorded as a battery still counts crewmen. Other ships count hulls.
See [ADR-0062](docs/adr/0062-ship-cards.md).

Below the heading are the description (scroll a long one), the commander when known and the side.
The bottom line tracks strength and state as the replay runs. Each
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

The bar runs along the foot of the window. From the left it holds **All battles** (a house), a
? key cap over "keys", an L key cap over "legend", Play, the scrubber, **Settings** (a gear),
**Sound** (a speaker) and **Full screen**. A tick above the scrubber marks each chapter, and the
current chapter's tick is taller. Point at the scrubber to see the nearest chapter's title and
time in a tip above the bar. A click on the scrubber seeks. A scale of hours, or of days for a
long battle, runs under it.

The Legend shows this battle's sides and unit types in the map's own signs, the marks for its features,
and reading tips. The keys, from `SHORTCUTS` in `app.js`:

| Key | Does |
| --- | --- |
| Space | Play or pause, including on the time and volume sliders. On a focused button or switch, Space activates that control. |
| K | Play or pause with any replay control focused |
| ← → | Step back or forward 30 seconds, or a 240th of a long battle |
| F | Follow the action on or off |
| P | Show or hide frames per second (FPS) at the top left of the map |
| M | Mute or unmute all audio |
| S | Settings open or closed |
| L | The Legend |
| ? | The keyboard shortcuts |
| Esc | Close the top panel |

The FPS counter starts hidden. It counts map redraws, even while paused. Esc closes one layer per press:
a dialog, then What Changed, Settings, Chapters and the unit card.

### Settings and sound

[**Settings**](docs/screenshots/settings.jpg) has three volume sliders for **Battle sounds**, **Music** and **Narration**.
The speaker on the bar and **M** mute or unmute all three. You can adjust the mix while muted.
The browser remembers the levels (`fieldglass.volume`) and mute setting (`fieldglass.sound`) across
battles. Audio starts on. At Narration zero nothing is read, and the timing stays the same.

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

**Land fire.** The bar under a firing unit flashes gold. Infantry and cavalry fire in short
volleys. Look for muzzle flashes along the firing edge and smoke drifting away. Black powder
leaves a thicker cloud. Fire starts at the recorded position even when a leader moves the sign.

Tank rounds fly low. Artillery shells arc higher. Their shadows follow the ground. Shots follow
the recorded facing. Bursts illustrate the estimated range. They do not record hits. Where the
range is unknown the trace fades. Pause holds the action. Reduced motion shows a still volley.
See [ADR-0058](docs/adr/0058-land-fire.md) and [ADR-0059](docs/adr/0059-land-signs-and-cards.md).

**Crowds.** Where units crowd together, the map tries a smaller sign at the recorded position. A solid
line joins a displaced sign to a dot at that position. Point at a group or pause to see more signs, and
zoom in to separate the rest. Click the sign, dot or name to open the card. The selected unit, and the one the
narrator points out, get a full sign at the recorded position. See
[ADR-0056](docs/adr/0056-crowded-unit-signs.md).

**Labels.** Unit names take space before place names, and a short line may join a name to its sign.
The map marks estimated locations with ≈ before the place name. When every location is approximate,
the map prints one note beside the scale instead.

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

Choose **Report a problem** at the bottom of the Chapters sidebar.
If the list or map fails to load, choose **Report a problem** on the error screen.
Pick a category, describe what you noticed, and leave
an email address if you want a reply. The form pauses the replay. The report includes the battle,
chapter, selected unit, a link to the replay time, and your browser, operating system and window size.
If sending fails, the form keeps your text. Close the form and press Play to continue.

## What Changed

When an update is ready, **What Changed** lists the changes and offers **Reload**. The battle plays on
until you choose. Reload restarts the chapter on screen and keeps a paused battle paused. **Last 10
releases** opens the release notes in a new tab. × or Esc dismisses that update for the tab.

When the atlas opens after an update, the panel lists changes since your last visit, newest first. It
skips first visits, the update you just accepted and updates with no notes. The browser keeps the last build and note count in
`fieldglass.version`. If storage is blocked, open tabs still get the reload prompt.

## Develop

You need Python 3 to serve the page and Node to run the check. `file://` does not work, because the page
fetches its battle files.

```
npm run serve      # python3 -m http.server 8000
open http://localhost:8000/#cowpens
npm run check      # validates every battle and self-checks sim.js
```

[docs/developing.md](docs/developing.md) covers how the code fits together, the links and their flags,
adding a battle, the `battle.json` format and deploying.

## Licence

The code and Field Glass's own text and images are under the [MIT licence](LICENSE), copyright Dave Vause.
Terrain, map data, fonts and sound recordings from others keep their own licences, and the Field Glass,
Vauseware and Vause Consulting names and icons are trademarks, not MIT: see [THIRD_PARTY.md](THIRD_PARTY.md).
You may fork it: keep the licence and the credit lines, and give your fork a name of its own.

The repo takes issues, not pull requests. The most useful issue corrects the historical record: a unit in
the wrong place, a wrong time or name, or a missing source. Give the source that says otherwise. Issues
and discussions follow the [Code of Conduct](CODE_OF_CONDUCT.md). Report security problems privately, as
[SECURITY.md](SECURITY.md) describes.
