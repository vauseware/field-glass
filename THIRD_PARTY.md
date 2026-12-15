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

## Period map in the documentation

[HQ Twelfth Army Group situation map, 12 August 1944](https://www.loc.gov/item/2004629106/).
Allied Forces, Army Group, 12th, Engineer Section. Library of Congress, Geography and Map Division,
World War II Military Situation Maps, image `g5701s.ict21068`. US government publication.
The Library lists no known US copyright protection or other restrictions. The unaltered scan in
`docs/screenshots/sidi-bou-zid/1944-08-12.jpg` appears only in the design comparison.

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

The audition tool in `tools/sound-audition/` holds 463 third-party recordings, as MP3 previews or trims. It is a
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
| `tools/sound-audition/refs9/` | 85 | CC0 1.0 (65), public domain (10), CC BY 4.0 (8), CC BY 3.0 (1), CC BY-SA 3.0 (1) |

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
and "Battle Sounds" ("Sound recording courtesy of the National Park Service."), National Park Service musket
demonstrations filmed at Manassas, Kennesaw Mountain, Valley Forge, Fort Stanwix and Palo Alto, a drum cadence,
Andrew Krizhanovsky's Poltava reenactment, and the United States Air Force Concert Band playing Claudio S. Grafulla's
"Washington Grays", from Wikimedia Commons. Its CC BY 4.0 clips are by chripei, richardemoore, nofeedbak, J8054,
ztitchez, skowix, YleArkisto and aaronsiler, from Freesound. Its CC BY 3.0 clip is rafowell's M3 half-track at Fort MacArthur, and
its CC BY-SA 3.0 clip is Corpse Reviver's matchlock demonstration, both from Wikimedia Commons. "6 shots" is Dave Vause's edit of julujanus's CC0 chimney demolition, cut, repeated and given an echo by hand in Logic.
One more `refs9/` clip, the parley drum beat, is by Dave Vause, made by hand in Logic with no AI. It is not
third-party and is not counted above.

The library the app plays, `sounds/<era>/`, credits each take in that folder's `manifest.json` (source, title,
author, licence), and the app's Sources dialog lists the CC BY takes a battle can play. It also names the maker of each
take a person made for Field Glass (licence `own`, with an author), such as Dave Vause's own recordings.

A new clip needs a manifest entry with the same fields before it merges. A clip under CC BY-SA stays CC BY-SA after
editing, and so does any mix built from it. Keep such mixes in their own files, not inside MIT code. Sound that
ships in the app gets the same credit in the app.

## Music

The music the app plays, `music/`, is recorded music only, never AI-generated ([ADR-0042](docs/adr/0042-period-music.md)).
Each recording's performance is free, not only its tune. The start screen's period marches are US military bands' own
work, which is public domain in the US, and the Old Guard Fife and Drum Corps also released its album as CC0. The
battles' orchestral pieces are Musopen's 2012 recordings, which Musopen released into the public domain, of
compositions long out of copyright. `music/manifest.json` gives each piece's source page, download, licence, the span
cut from it and the gain; `tools/make_music.py` remakes the files from the originals.

| File | Recording (source page) | Tune | Performer | Licence |
| --- | --- | --- | --- | --- |
| `music/revolution-march.m4a` | [Camp duty: Reveille, Drum Call, Slow Scotch, Quick Scotch, Yankee Doodle](https://commons.wikimedia.org/wiki/File:The_United_States_Army_Old_Guard_Fife_and_Drum_Corps_-_09_-_Reveille_VariationDrum_CallSlow_ScotchQuick_ScotchYankee_DoodleMont.ogg) | Fife and drum camp duty of the Continental Army, 18th century, traditional | U.S. Army Old Guard Fife and Drum Corps, album Celebrating 50 Years (2010) | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/): US Army work (public domain), released CC0 on the Free Music Archive |
| `music/war-of-1812-march.m4a` | [The President's March](https://commons.wikimedia.org/wiki/File:The_United_States_Army_Old_Guard_Fife_and_Drum_Corps_-_03_-_The_Presidents_March.ogg) | Philip Phile, 1789: the tune of Hail, Columbia (1798) | U.S. Army Old Guard Fife and Drum Corps, album Celebrating 50 Years (2010) | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/): US Army work (public domain), released CC0 on the Free Music Archive |
| `music/civil-war-march.m4a` | [When Johnny Comes Marching Home](https://commons.wikimedia.org/wiki/File:When_Johnny_Comes_Marching_Home,_U.S._Military_Academy_Band.flac) | Patrick Gilmore, 1863 | U.S. Military Academy Band, 1990 | Public domain: US Army work (PD-USGov-Military-Army) |
| `music/ww1-march.m4a` | [The U.S. Field Artillery](https://commons.wikimedia.org/wiki/File:The_United_States_Field_Artillery_-_U.S._Marine_Band.ogg) | John Philip Sousa, 1917, on Edmund Gruber's The Caissons Go Rolling Along | U.S. Marine Band, 18 January 2004, live, George Mason University | Public domain: US Marine Corps work (PD-USGov-Military-Marines) |
| `music/ww2-march.m4a` | [Colonel Bogey](https://commons.wikimedia.org/wiki/File:ColonelBogey.ogg) | Kenneth Alford (F. J. Ricketts), 1914 | U.S. Coast Guard Band, album The Coast Guard Remembers World War II | Public domain: US Coast Guard work (PD-USGov-Military) |
| `music/approach-dvorak-lento.m4a` | [String Quartet No. 12 in F major, Op. 96 'American': II. Lento](https://commons.wikimedia.org/wiki/File%3ADvo%C5%99%C3%A1k_-_String_Quartet_No._12_in_F_major%2C_Op._96_%27American%27_-_II._Lento_%28Musopen_String_Quartet%29.flac) | Antonín Dvořák, 1893 | Musopen String Quartet (Musopen's 2012 recordings) | Public domain: Musopen released its recordings into the public domain (Commons: PD-author); the composition is out of copyright |
| `music/approach-brahms-3.m4a` | [Symphony No. 3 in F major, Op. 90: III. Poco allegretto](https://commons.wikimedia.org/wiki/File%3ABrahms_-_Symphony_No._3_in_F_major%2C_Op._90_-_III._Poco_allegretto_%28Musopen_Symphony%29.flac) | Johannes Brahms, 1883 | Musopen Symphony (Musopen's 2012 orchestral recordings) | Public domain: Musopen released its recordings into the public domain (Commons: PD-author); the composition is out of copyright |
| `music/battle-brahms-1.m4a` | [Symphony No. 1 in C minor, Op. 68: I. Un poco sostenuto (opening)](https://commons.wikimedia.org/wiki/File%3ABrahms_-_Symphony_No._1_in_C_minor%2C_Op._68_-_I._Un_poco_sostenuto_-_Allegro_-_Meno_allegro_%28Musopen_Symphony%29.flac) | Johannes Brahms, 1876 | Musopen Symphony (Musopen's 2012 orchestral recordings) | Public domain: Musopen released its recordings into the public domain (Commons: PD-author); the composition is out of copyright |
| `music/battle-coriolan.m4a` | [Coriolan Overture, Op. 62 (first part)](https://commons.wikimedia.org/wiki/File%3ABeethoven_-_Coriolan_Overture%2C_Op._62_%28Musopen_Symphony%29.flac) | Ludwig van Beethoven, 1807 | Musopen Symphony (Musopen's 2012 orchestral recordings) | Public domain: Musopen released its recordings into the public domain (Commons: PD-author); the composition is out of copyright |
| `music/aftermath-aase.m4a` | [Peer Gynt Suite No. 1, Op. 46: II. The Death of Åse](https://commons.wikimedia.org/wiki/File%3AGrieg_-_Peer_Gynt_Suite_No._1%2C_Op._46_-_II._The_Death_of_Aase_%28Musopen_Symphony%29.flac) | Edvard Grieg, 1875 | Musopen Symphony (Musopen's 2012 orchestral recordings) | Public domain: Musopen released its recordings into the public domain (Commons: PD-author); the composition is out of copyright |
| `music/aftermath-eroica.m4a` | [Symphony No. 3 in E flat major, Op. 55 'Eroica': II. Marcia funebre (first part)](https://commons.wikimedia.org/wiki/File%3ABeethoven_-_Symphony_No._3_in_E_flat_major%2C_Op._55_%27Eroica%27_-_II._Marcia_funebre._Adagio_assai_%28Musopen_Symphony%29.flac) | Ludwig van Beethoven, 1804 | Musopen Symphony (Musopen's 2012 orchestral recordings) | Public domain: Musopen released its recordings into the public domain (Commons: PD-author); the composition is out of copyright |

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
