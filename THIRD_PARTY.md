# Third-party material and trademarks

[LICENSE](LICENSE) (MIT) covers Field Glass's code and its own text and images: the battle narratives and
captions, the docs and ADRs, and the screenshots. It does not cover the material below. Each item keeps its own
licence, and you must follow that licence when you copy or change it.

Each battle's `sources` in `battles/<id>/battle.json` gives the full credit line, and the app shows it in the
**Sources** dialog. Keep those lines when you fork or redistribute a battle.

## Terrain

| Data | Used in | Licence | Credit |
| --- | --- | --- | --- |
| [USGS 3DEP](https://www.usgs.gov/3d-elevation-program) elevation, 10 m | `terrain.json` and `band.json` for every battle in the United States | Public domain (US federal government work) | "USGS 3DEP" requested, not required |
| [Copernicus GLO-30 DSM](https://registry.opendata.aws/copernicus-dem/), 30 m, via AWS Open Data | `terrain.json` and `band.json` for every battle outside the United States | Copernicus DEM licence (ESA): free use, credit required | "Produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved" (the `source` field in each `terrain.json`) |

`tools/fetch_terrain.py` writes the credit into `terrain.json`. A battle that uses Copernicus terrain must repeat
it in its `sources`.

## Map data

| Data | Used in | Licence | Credit |
| --- | --- | --- | --- |
| [OpenStreetMap](https://www.openstreetmap.org/copyright) positions of monuments, roads, churches, bridges and other landmarks | `battle.json` for every battle except bunker-hill, cowpens and trenton-princeton | [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) | "© OpenStreetMap contributors" |
| National Library of Scotland, [British First World War Trench Maps](https://maps.nls.uk/ww1/trenches/), sheets 57D.SE and 62D.NE (1916) | front lines in `battles/somme/battle.json` | CC BY, as NLS publishes them | "National Library of Scotland" |
| Land Information Ontario, [Lot Fabric Improved](https://geohub.lio.gov.on.ca/) | the road of 1813 round the bend of the Thames in `battles/thames/battle.json` | [Open Government Licence - Ontario](https://www.ontario.ca/page/open-government-licence-ontario) | "Contains information licensed under the Open Government Licence - Ontario" |
| National Park Service maps, markers and tour stops | positions in many US battles | Public domain where the work is by the US government | As each battle's `sources` gives it |

Field Glass takes a few dozen OSM positions per battle and redraws them, which we read as an insubstantial
extract under the ODbL. If you build a larger database from OSM, the ODbL share-alike terms apply to it.

## Cited sources

Each battle also cites books, official histories, Wikipedia and the Historical Marker Database for facts: times,
strengths, orders of battle and marker positions. Field Glass states those facts in its own words and does not
intend to reproduce their text. Wikipedia text is CC BY-SA 4.0; if you find any copied into a caption, open an
issue.

## Fonts

The page loads these fonts from [Google Fonts](https://fonts.google.com) at runtime. None are stored in this
repo. All are under the [SIL Open Font License 1.1](https://openfontlicense.org).

Archivo Narrow, Cardo, Courier Prime, Crimson Pro, IM Fell DW Pica, IM Fell English, IM Fell English SC,
Old Standard TT, Oswald, Playfair Display SC, Stardos Stencil.

## Sound

[docs/specs/battle-sound.md](docs/specs/battle-sound.md) allows only CC0, public domain, CC BY and CC BY-SA clips,
from freesound, Wikimedia Commons and the USC collection on archive.org.

The audition tool in `tools/sound-audition/` holds 401 third-party recordings, as MP3 previews or trims. It is a
research tool and does not deploy with the app. Each folder's `manifest.json` is the credit for each clip: file,
title, author, source page, licence, and any trim or cut in its `note`. Keep the manifest with the clips when you
copy them.

| Folder | Clips | Licences |
| --- | --- | --- |
| `tools/sound-audition/refs/` | 36 | CC0 1.0 (22), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) (10), [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/) (4) |
| `tools/sound-audition/refs2/`, `tools/sound-audition/refs3/` | 73 | CC0 1.0 (47), CC BY 4.0 (16), CC BY 3.0 (4), [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/) (5), public domain (1) |
| `tools/sound-audition/refs4/` | 9 | CC0 1.0 (5), public domain (2), CC BY 4.0 (1), [CC BY 2.0](https://creativecommons.org/licenses/by/2.0/) (1) |
| `tools/sound-audition/refs5/` | 14 | CC0 1.0 (12), CC BY 3.0 (2) |
| `tools/sound-audition/refs6/` | 18 | public domain (7), CC0 1.0 (6), CC BY 4.0 (2), CC BY 3.0 (2), CC BY 2.0 (1) |
| `tools/sound-audition/refs7/` | 147 | CC0 1.0 (86), CC BY 4.0 (22), CC BY 3.0 (21), public domain (8), CC BY-SA 3.0 (7), [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) (3) |
| `tools/sound-audition/refs8/` | 81 | CC0 1.0 (45), CC BY 4.0 (15), public domain (11), CC BY 3.0 (5), CC BY-SA 4.0 (5) |
| `tools/sound-audition/refs9/` | 23 | CC0 1.0 (18), public domain (3), CC BY 4.0 (2) |

The CC BY-SA 3.0 clips are by Beeld en Geluid and LouiseBrown1981. The public-domain clips are a United States Army recording and, in `refs4/`, two
salutes their Commons uploaders released to the public domain. In `refs6/` they are United States military videos
and a 1952 US Army film. Seven `refs6/` clips are copies of earlier clips, filed under the German gun rows.
In `refs7/` the CC BY-SA clips are by Discott, Graham Richter, Holger Weinandt, Helge Klaus Rieder, Ixfd64, Leismann O,
MKFI and geni, all from Wikimedia Commons. The public-domain clips are a US Army Signal Corps film, a 1940s Japanese
newsreel (Nampo hodo), and recordings by the US National Park Service, Cape Hatteras National Seashore and Andrew
Krizhanovsky. Some `refs7/` clips are labelled stand-ins: their `equipment` field names the recording and the sound it
stands in for.
In `refs8/` the CC BY-SA clips are by Adrian Valentine, Xiengyod, Chris Light, Addshore and Don Ramey Logan, all from
Wikimedia Commons. The public-domain clips are US and Brazilian military and NATO videos and Commons uploads their
authors released to the public domain. Most `refs8/` clips are labelled stand-ins, marked `standIn` in the manifest;
its `sources.json` gives each clip's source page, author and licence.
`refs9/` holds the sound studio's downloads. Its public-domain clips are the US National Park Service's "Musket Fire"
and "Battle Sounds" ("Sound recording courtesy of the National Park Service."), and a drum cadence from Wikimedia
Commons released to the public domain. Its CC BY 4.0 clips are by chripei and richardemoore, from Freesound.

The library the app plays, `sounds/<era>/`, credits each take in that folder's `manifest.json` (source, title,
author, licence), and the app's Sources dialog lists the CC BY takes a battle can play.

A new clip needs a manifest entry with the same fields before it merges. A clip under CC BY-SA stays CC BY-SA after
editing, and so does any mix built from it. Keep such mixes in their own files, not inside MIT code. Sound that
ships in the app gets the same credit in the app.

## Music

The music the app plays, `music/`, is recorded period music only, never AI-generated ([ADR-0042](docs/adr/0042-period-music.md)).
Each recording's performance is free, not only its tune: all ten are US military bands' own work, which is public
domain in the US, and the Old Guard Fife and Drum Corps also released its album as CC0. `music/manifest.json` gives each
piece's source page, download, licence, the span cut from it and the gain; `tools/make_music.py` remakes the files
from the originals.

| File | Recording (source page) | Tune | Performer | Licence |
| --- | --- | --- | --- | --- |
| `music/revolution-march.m4a` | [Camp duty: Reveille, Drum Call, Slow Scotch, Quick Scotch, Yankee Doodle](https://commons.wikimedia.org/wiki/File:The_United_States_Army_Old_Guard_Fife_and_Drum_Corps_-_09_-_Reveille_VariationDrum_CallSlow_ScotchQuick_ScotchYankee_DoodleMont.ogg) | Fife and drum camp duty of the Continental Army, 18th century, traditional | U.S. Army Old Guard Fife and Drum Corps, album Celebrating 50 Years (2010) | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/): US Army work (public domain), released CC0 on the Free Music Archive |
| `music/revolution-aftermath.m4a` | [Lowlands Away (fife feature)](https://commons.wikimedia.org/wiki/File:The_United_States_Army_Old_Guard_Fife_and_Drum_Corps_-_04_-_Fife_Feature_Lowlands_AwayTrenton_from_the_George_Washington_Show.ogg) | Lowlands Away, traditional air | U.S. Army Old Guard Fife and Drum Corps, album Celebrating 50 Years (2010) | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/): US Army work (public domain), released CC0 on the Free Music Archive |
| `music/war-of-1812-march.m4a` | [The President's March](https://commons.wikimedia.org/wiki/File:The_United_States_Army_Old_Guard_Fife_and_Drum_Corps_-_03_-_The_Presidents_March.ogg) | Philip Phile, 1789: the tune of Hail, Columbia (1798) | U.S. Army Old Guard Fife and Drum Corps, album Celebrating 50 Years (2010) | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/): US Army work (public domain), released CC0 on the Free Music Archive |
| `music/war-of-1812-aftermath.m4a` | [The Star-Spangled Banner (fife and drum)](https://commons.wikimedia.org/wiki/File:The_United_States_Army_Old_Guard_Fife_and_Drum_Corps_-_02_-_United_States_National_Anthem_The_Star_Spangled_Banner.ogg) | Francis Scott Key's words of 1814, written at the bombardment of Baltimore, to John Stafford Smith's tune | U.S. Army Old Guard Fife and Drum Corps, album Celebrating 50 Years (2010) | Public domain: US Army work (PD-USGov-Military-Army) |
| `music/civil-war-march.m4a` | [When Johnny Comes Marching Home](https://commons.wikimedia.org/wiki/File:When_Johnny_Comes_Marching_Home,_U.S._Military_Academy_Band.flac) | Patrick Gilmore, 1863 | U.S. Military Academy Band, 1990 | Public domain: US Army work (PD-USGov-Military-Army) |
| `music/civil-war-aftermath.m4a` | [Taps](https://commons.wikimedia.org/wiki/File:Taps_on_bugle.ogg) | Daniel Butterfield, 1862, first sounded at Harrison's Landing, Virginia | U.S. Army Band, bugle, date not given | Public domain: US Army work (PD-USGov-Military-Army) |
| `music/ww1-march.m4a` | [The U.S. Field Artillery](https://commons.wikimedia.org/wiki/File:The_United_States_Field_Artillery_-_U.S._Marine_Band.ogg) | John Philip Sousa, 1917, on Edmund Gruber's The Caissons Go Rolling Along | U.S. Marine Band, 18 January 2004, live, George Mason University | Public domain: US Marine Corps work (PD-USGov-Military-Marines) |
| `music/ww1-aftermath.m4a` | [Last Post](https://commons.wikimedia.org/wiki/File:Last_Post_bugle_call.ogg) | British Army bugle call, 18th century | Sgt. Codie Lynn Williams, U.S. Marine Corps, bugle, 2012 | Public domain: US Marine Corps work (PD-USGov-Military-Marines) |
| `music/ww2-march.m4a` | [Colonel Bogey](https://commons.wikimedia.org/wiki/File:ColonelBogey.ogg) | Kenneth Alford (F. J. Ricketts), 1914 | U.S. Coast Guard Band, album The Coast Guard Remembers World War II | Public domain: US Coast Guard work (PD-USGov-Military) |
| `music/ww2-aftermath.m4a` | [Eternal Father, Strong to Save (the Navy Hymn)](https://commons.wikimedia.org/wiki/File:Eternal_Father,_Strong_to_Save_-_U.S._Marine_Band.ogg) | John Bacchus Dykes, 1861 | U.S. Marine Band, 2005 | Public domain: US Marine Corps work (PD-USGov-Military-Marines) |

A new piece needs a manifest entry with the same fields, and a performance (not only a tune) that is public domain,
CC0, CC BY or CC BY-SA, before it merges.

## Code

| Library | Used in | Licence | Credit |
| --- | --- | --- | --- |
| [three.js](https://threejs.org/) r171 | `vendor/three/`, loaded only by immersive mode's 3D view (`view3d.js`) | MIT (`vendor/three/LICENSE`) | "Copyright © 2010-2024 three.js authors" |

## Trademarks

These are not licensed under MIT or any other licence in this repo. You may use the names to say truthfully what a
fork is based on, but not to brand a fork or imply endorsement.

| Mark | Owner | Files |
| --- | --- | --- |
| Field Glass name and its field-glass icon | Dave Vause | `favicon.svg`, `apple-touch-icon.png` |
| Vauseware and Vause Consulting names and logos | Vause Consulting | None in this repo |

A fork that ships publicly should replace `favicon.svg` and `apple-touch-icon.png` and use another name.
