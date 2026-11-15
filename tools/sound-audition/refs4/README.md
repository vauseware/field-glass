# Audition recordings, fourth pass: World War rows that had no clip

The third pass found no audio file for these rows. This pass searched Wikimedia Commons video as well as audio,
and ran new freesound queries. Nobody has listened to these clips yet; they were chosen from titles,
descriptions and a level check only.

A clip from a video is its sound track, cut to the span given in its note and converted to MP3 (libmp3lame -q:a 2).
Freesound files are HQ MP3 previews re-encoded. Originals as downloaded are in `orig/`.
`distance` comes from the description (distant, medium, close, unknown); it is not a measurement.
Anything describing incoming fire was rejected in code. `exact` is yes when the recording is the equipment the row names.

| File | Row | Distance | Equipment | Exact | Licence | Seconds | Author | Page | Note |
|---|---|---|---|---|---|---|---|---|---|
| DE2-1-commonsmaschinengewehr-42.mp3 | DE2 | unknown | MG 42, 1943 US Army training film on enemy weapons | yes | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/deed.en) | 163.1 | U.S. Army Signal Corps | https://commons.wikimedia.org/wiki/File:Maschinengewehr_42.ogv | War Department Film Bulletin, 1943, US Army Signal Corps (archive.org EnemyWeapons, via Commons, CC0). A narrated training film: the sound track is the whole span, narration and all. Dave to find a firing span with no speech and give its times, so a later pass can cut it. The whole 163 s film. |
| DE2-2-commonsmg-34.mp3 | DE2 | unknown | MG 34, 1943 US Army training film on enemy weapons, first part | yes | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/deed.en) | 180.0 | U.S. Army Signal Corps | https://commons.wikimedia.org/wiki/File:Mg_34.ogv | War Department Film Bulletin, 1943, US Army Signal Corps (archive.org EnemyWeapons, via Commons, CC0). A narrated training film: the sound track is the whole span, narration and all. Dave to find a firing span with no speech and give its times, so a later pass can cut it. Cut here: 0.00 to 180.00 s of the original. |
| DE2-3-commonsmg-34.mp3 | DE2 | unknown | MG 34, 1943 US Army training film on enemy weapons, second part | yes | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/deed.en) | 81.0 | U.S. Army Signal Corps | https://commons.wikimedia.org/wiki/File:Mg_34.ogv | War Department Film Bulletin, 1943, US Army Signal Corps (archive.org EnemyWeapons, via Commons, CC0). A narrated training film: the sound track is the whole span, narration and all. Dave to find a firing span with no speech and give its times, so a later pass can cut it. A level scan found its sharpest transients at about 14 and 24 s into this part. Cut here: 180.00 to 261.10 s of the original. |
| DE4-1-commonssalutt-festningen.mp3 | DE4 | unknown | M101 105 mm howitzer, gun salute, for the leFH 18 10.5 cm | no | [Public domain](https://commons.wikimedia.org/wiki/File:Salutt_festningen.ogv) | 29.5 | Video shot and released into the public domain by User:Kallemax . | https://commons.wikimedia.org/wiki/File:Salutt_festningen.ogv | Trondheim, Norway, 4 Dec 2005, a royal birth salute; filmed and released to the public domain by the Commons user. The M101 is the US 105 mm field howitzer of WW2, the same class as the German leFH 18. Salute charges. Camera microphone, so expect wind and onlookers. |
| DE5-1-commonsukr-bm-21-hrad-firing.mp3 | DE5 | unknown | BM-21 Grad salvo, for the Nebelwerfer | no | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0) | 15.5 | Operational Command West | https://commons.wikimedia.org/wiki/File:Ukr_bm-21_hrad_firing.webm | Ukrainian 156th Mechanized Brigade on training, 2025, from Operational Command West. The BM-21 is the post-war successor of the Soviet Katyusha, the Nebelwerfer's opposite number. Modern rockets: the nearest real relative found, not WW2. |
| W4-1-commonskunnialaukaukset-lippujuhlan-p-iv-2014-4.mp3 | W4 | unknown | Russian 76.2 mm M1902 field gun, seven-gun salute, for the 18-pounder | no | [Public domain](https://commons.wikimedia.org/wiki/File:Kunnialaukaukset_Lippujuhlan_p%C3%A4iv%C3%A4_2014_4.webm) | 93.1 | MKFI | https://commons.wikimedia.org/wiki/File:Kunnialaukaukset_Lippujuhlan_p%C3%A4iv%C3%A4_2014_4.webm | Reenactors of an artillery guild, Finnish Flag Day, Lappeenranta, 4 Jun 2014; public domain. The M1902 is a quick-firing field gun of the same generation as the 18-pounder and 13-pounder. Sound track of the 480p transcode, since the original is over the size limit. Ceremony, so a crowd and commands may be audible. |
| W4-2-commons21-gun-salute-on-top-of-edinburgh-castle.mp3 | W4 | unknown | British 105 mm L118 light gun, 21-gun salute, Edinburgh Castle | no | [CC BY 2.0](https://creativecommons.org/licenses/by/2.0) | 35.2 | Caitlin Bonnar | https://commons.wikimedia.org/wiki/File:21-gun_salute_on_top_of_Edinburgh_Castle.webm | Prince Charles' birthday salute, 14 Nov 2015, from Flickr. Gun not named in the description; Edinburgh Castle salutes use the L118 (assumed). A modern British gun, not a WW1 one. Crowd likely. |
| W7-1-freesound675657.mp3 | W7 | unknown | Browning Automatic Rifle M1918 | no | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 6.2 | craigsmith | https://freesound.org/s/675657/ | USC Cinema / Sunset Editorial film library (via craigsmith). The BAR reached US troops in France in 1918, beside the Chauchat; exact for late-war US, a stand-in for the French Chauchat and Hotchkiss. Recording date and place unknown. |
| W7-2-freesound486042.mp3 | W7 | unknown | Browning Automatic Rifle M1918, large | no | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 12.0 | craigsmith | https://freesound.org/s/486042/ | USC Cinema / Sunset Editorial film library (via craigsmith); the card calls it 'Large Browning automatic rifle. Machine gun.' Same notes as W7-1. |

## Searched, per row

Every row ran its freesound and Commons (audio and video) queries below.

### DE2 (ww2 DE mg): 3 new

Freesound still has only layered or game MG 42 audio. Found on Commons: the 1943 US Army films on the MG 42 and MG 34, real guns, narrated.

- freesound: mg 42 firing; mg42 burst; mg3 firing; mg3 burst; mg 3 bundeswehr; mg1 machine gun; m53 sarac; sarac; mg 74 firing; german mg range; 1200 rpm machine gun; fast machine gun burst; belt fed 7.62 burst; maschinengewehr schiessen; schiessplatz mg; truppenuebungsplatz
- Commons: MG 42; MG42; MG 34; MG3; MG 3; Maschinengewehr; Bundeswehr MG3; MG3 firing; MG 3 schießen; machine gun Bundeswehr; German soldiers machine gun range; MG 74; Zastava M53; MG 51

### DE4 (ww2 DE field-gun): 1 new

No German gun on freesound or Commons. Modern howitzers on Commons (M777, D-30, 2S1, Msta) skipped for the M101, the WW2 105 mm. USC '37mm anti-tank gun' (438508) skipped: a man speaks throughout.

- freesound: pak 40 firing; 88 flak firing; flak 36 firing; anti tank gun firing; antitank gun shot; field howitzer firing; 105mm howitzer shot; leichte feldhaubitze; feldhaubitze; haubitze; kanone schuss; geschuetz; salutschuss; artillery gun shot outdoor; bofors firing
- Commons: 8.8 cm Flak; Flak 36; Flak 18; Pak 40; Pak 38; leFH 18; Feldhaubitze; 88 mm gun firing; anti-tank gun firing; Haubitze schießen; Geschütz feuert; Salutschuss; howitzer firing; artillery live fire

### DE5 (ww2 DE rocket): 1 new

No Nebelwerfer or Katyusha. Kept one BM-21 Grad. The DVIDS BM-21 b-roll is over the size limit; HIMARS and M270 skipped as further from the Nebelwerfer.

- freesound: nebelwerfer firing; rocket launcher salvo; mlrs launch; mlrs salvo; grad launch; bm-21; grad salvo; rocket artillery launch; rocket battery firing; himars launch distant; raketenwerfer
- Commons: Nebelwerfer; Wurfgranate; Katyusha firing; BM-13; BM-21 Grad firing; multiple rocket launcher firing; rocket artillery firing; Raketenwerfer; MLRS firing; LARS Raketenwerfer

### W2 (great-war UK mg): 0 new

Nothing. 'Vickers' still matches only birdsong recordings by a recordist named Vickers and modern assault rifles.

- freesound: vickers machine gun firing; vickers 303 burst; 303 machine gun; water cooled machine gun firing; m1917 browning firing; browning water cooled; slow machine gun burst; heavy machine gun slow; tripod machine gun burst; old machine gun firing
- Commons: Vickers machine gun; Vickers gun firing; Vickers MMG; Vickers .303; M1917 Browning machine gun; water-cooled machine gun; machine gun firing First World War; Vickers gun demonstration

### W3 (great-war UK mg): 0 new

Nothing. No Lewis gun or DP-28 audio on freesound or Commons.

- freesound: lewis gun burst; lewis automatic rifle; pan magazine machine gun; light machine gun 303; bren burst distant; light machine gun burst outdoor; lmg burst distant; dp-28; degtyaryov
- Commons: Lewis gun; Lewis gun firing; Lewis automatic machine gun; Lewis light machine gun; DP-28 firing; Degtyaryov machine gun

### W4 (great-war UK field-gun): 2 new

No 13- or 18-pounder. Kept a 76.2 mm M1902 of the same generation and an Edinburgh Castle salute. freesound 43783 (US Veterans Day 21-gun salute) skipped again: parade noise, gun not named. Many Commons salutes are from modern guns abroad.

- freesound: gun salute; royal gun salute; kings troop; saluting gun; minute gun; noon gun; one o'clock gun; remembrance gun; ceremonial gun fire; field gun salute; 13 pounder; 18 pounder; qf gun; saluting battery; gun salute distant; cannon salute distant; 21 gun salute
- Commons: King's Troop; King's Troop Royal Horse Artillery; 13-pounder; 18-pounder; QF 13-pounder; QF 18-pounder; gun salute; royal gun salute; 41-gun salute; 62-gun salute; 21-gun salute; One O'Clock Gun; saluting battery; minute gun

### W7 (great-war FR mg): 2 new

No Chauchat or Hotchkiss. Kept two USC recordings of the BAR, the US Army's 1918 automatic rifle. Most 'bar' hits were pubs.

- freesound: hotchkiss firing; hotchkiss machine gun firing; chauchat firing; benet mercie; strip fed machine gun; french machine gun; mitrailleuse tir; fusil mitrailleur tir; fm 24/29; chatellerault; aa-52; slow light machine gun; bar browning automatic rifle; browning automatic rifle; m1918 bar
- Commons: Hotchkiss machine gun; Hotchkiss M1914; Hotchkiss Mle 1914; Chauchat; mitrailleuse; mitrailleuse Hotchkiss; fusil-mitrailleur; FM 24/29; Browning Automatic Rifle; M1918 BAR firing

