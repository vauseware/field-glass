# Audition recordings, eighth pass: the pools with only one or two takes

`npm run audit:sound` on 2026-12-06 showed 17 pools with only 1 or 2 takes, so the same recording repeats within a
minute (issue #249). This pass looked for at least four new candidates for each. The table under *Pools* says which
rows feed which pool and how many candidates each pool got. Labelled stand-ins are used where no recording of the
real thing was found (Dave, 2026-12-05). The `Stand-in` column says which, and `equipment` says what the clip really is.

Nobody has listened to these yet. They were chosen from titles, descriptions and a level scan, which finds sharp onsets
and the loudest spans but cannot hear. The scan also gives a rough voice-band measure (`busy`), but an engine or a
rumble reads as busy too, so it only flags spans to check. Notes say where voices, music or an announcer are likely.
Dave to judge each by ear.

A clip from a longer file is cut to the span in its note: chosen from the scan, or, where the note says so, the loudest
30 s by mean level (for an aircraft, its pass). No clip is longer than 30 s. Each clip is levelled with one plain gain
toward -18 LUFS, held down so the encoded MP3's true peak is at or below -1 dBTP; no limiter or compressor. The
manifest gives each clip's gain, loudness and true peak. MP3 is libmp3lame -q:a 2. Originals stay in `orig/`, which git
ignores. `distance` comes from the description, or is set by hand; it is not a measurement. Anything describing
incoming fire, distress or AI-made sound was rejected in code.

Each clip's source URL, author and licence are in `sources.json` as well, with the source's own description.

## Pools

| Pool (`npm run audit:sound`) | Takes before | Rows | New candidates |
|---|---|---|---|
| common: hooves charge | 2/6 | HV | 6 |
| great-war: arms fr | 2/6 | W13, W7 | 11 |
| great-war: guns tank fr | 2/6 | W15 | 5 |
| great-war: rumble far guns | 2/6 | RU | 5 |
| ww2: guns field us (155 mm units) | 1/6 | US5 | 4 |
| ww2: air Ju 87 | 1/6 | A2 | 5 |
| ww2: naval us | 1/6 | US7 | 2 (see its row's note) |
| ww2: guns field uk | 1/6 | UK3 | 3 (see its row's note) |
| ww2: transport transports uk | 1/6 | A4, A12 | 10 |
| ww2: transport tugs uk | 1/6 | A4, A12 | 10 |
| ww2: arms us | 2/6 | US1, US2 | 10 |
| ww2: rumble far guns | 2/6 | RU | 5 |
| ww2: naval salvo | 2/6 | NS | 6 |
| ww2: air F6F Hellcat | 2/6 | A6 | 4 |
| ww2: air F4F Wildcat | 2/6 | A6 | 4 |
| ww2: transport transports us | 2/6 | A1 | 5 |
| ww2: transport tugs us | 2/6 | A1 | 5 |

## Clips

| File | Row | Distance | What it is | Stand-in | Aircraft | Licence | Seconds | Author | Source | Notes |
|---|---|---|---|---|---|---|---|---|---|---|
| HV-2-freesound479791.mp3 | HV | distant | Team of horses running in the distance, on hard ground | no |  | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 30.0 | craigsmith | https://freesound.org/s/479791/ | USC Cinema / Sunset Editorial film sound-effects library via craigsmith (likely 1940s-60s optical track); date and place unknown. Looped in the source. Span chosen by level (the loudest 30 s), not by ear. Cut here: 2.60 to 32.60 s of the original. |
| HV-3-freesound479793.mp3 | HV | distant | Far-away horses running, lo-fi | no |  | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 22.8 | craigsmith | https://freesound.org/s/479793/ | USC Cinema / Sunset Editorial film sound-effects library via craigsmith (likely 1940s-60s optical track); date and place unknown. Distorted and low quality, per its card. |
| HV-1-freesound479802.mp3 | HV | medium | Large team of horses running in from a distance and past | no |  | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 21.9 | craigsmith | https://freesound.org/s/479802/ | USC Cinema / Sunset Editorial film sound-effects library via craigsmith (likely 1940s-60s optical track); date and place unknown. |
| HV-4-freesound479746.mp3 | HV | unknown | Group of horses running by at a fast, steady pace | no |  | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 30.0 | craigsmith | https://freesound.org/s/479746/ | USC Cinema / Sunset Editorial film sound-effects library via craigsmith (likely 1940s-60s optical track); date and place unknown. Span chosen by level (the loudest 30 s), not by ear. Cut here: 2.70 to 32.70 s of the original. |
| HV-5-freesound479806.mp3 | HV | unknown | Team of horses running with tack jingling | no |  | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 30.0 | craigsmith | https://freesound.org/s/479806/ | USC Cinema / Sunset Editorial film sound-effects library via craigsmith (likely 1940s-60s optical track); date and place unknown. Span chosen by level (the loudest 30 s), not by ear. Cut here: 2.15 to 32.15 s of the original. |
| HV-6-freesound547967.mp3 | HV | close | Herd of about a dozen horses running near the recorder, some neighing | no |  | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 19.3 | gurek | https://freesound.org/s/547967/ | Field recording by gurek; place and date not given. |
| W13-1-freesound170478.mp3 | W13 | distant | WW2 re-enactment battle heard from inside a wood, rifles and machine guns, for massed WW1 rifle fire | yes |  | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | 30.0 | Cheeseheadburger | https://freesound.org/s/170478/ | Recorded in Kent, 2012, by Cheeseheadburger (Schoeps CMIT). Blanks at a re-enactment. Span chosen by level (the loudest 30 s), not by ear. Cut here: 0.00 to 30.00 s of the original. |
| W13-3-freesound384689.mp3 | W13 | distant | Succession of distant rifle shots in a forest, for scattered Lebel fire | yes |  | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | 25.0 | dobroide | https://freesound.org/s/384689/ | Field recording by dobroide, 2017; the gaps between shots were cut out by the recordist. |
| W13-4-freesound85571.mp3 | W13 | distant | Distant gunshots across an open field, rifle not named, for distant Lebel fire | yes |  | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 26.4 | nmscher | https://freesound.org/s/85571/ | Field recording by nmscher; place and date not given. |
| W13-5-freesound529858.mp3 | W13 | distant | Distant gunfire, weapons not named, for distant Lebel fire | yes |  | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | 15.0 | Airborne80 | https://freesound.org/s/529858/ | By Airborne80; place and date not given. |
| W13-6-freesound855242.mp3 | W13 | distant | Rifles and machine guns at a training camp, heard from a distance, for distant WW1 fire | yes |  | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 3.0 | qubodup | https://freesound.org/s/855242/ | Extracted by qubodup from a NATO Channel b-roll of a training camp in Poland, 2025 (normalised in Audacity). |
| W13-2-freesound701540.mp3 | W13 | medium | Group of riflemen firing rapidly at a range, for a Lebel volley | yes |  | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | 30.0 | MiriNewmanAudio | https://freesound.org/s/701540/ | Beaver Dam Rock Pile, Oregon. Its card says muffled speech is at the very end, which the cut leaves out. Cut here: 0.00 to 30.00 s of the original. |
| W7-1-freesound345169.mp3 | W7 | distant | Thai army exercise on a range: machine guns and rifles at a distance, for WW1 machine-gun fire | yes |  | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | 30.0 | LG | https://freesound.org/s/345169/ | Bangkok, recorded by LG (Sony PCM-D50) on a range where infantry and light armour practised an assault. Span chosen by level (the loudest 30 s), not by ear. Cut here: 1.55 to 31.55 s of the original. |
| W7-2-freesound855243.mp3 | W7 | distant | Machine guns at a training camp, heard from a distance, for the Hotchkiss | yes |  | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 2.2 | qubodup | https://freesound.org/s/855243/ | Extracted by qubodup from a NATO Channel b-roll of a training camp in Poland, 2025 (normalised in Audacity). |
| W7-3-freesound855244.mp3 | W7 | distant | Machine guns at a training camp, heard from a distance, second clip, for the Hotchkiss | yes |  | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 2.3 | qubodup | https://freesound.org/s/855244/ | Same source as W7-2. |
| W7-4-freesound486049.mp3 | W7 | medium | Machine gun, very rapid bursts, gun not named, for the Hotchkiss | yes |  | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 30.0 | craigsmith | https://freesound.org/s/486049/ | USC Cinema / Sunset Editorial film sound-effects library via craigsmith (likely 1940s-60s optical track); date and place unknown. Its card says fairly close. Span chosen by level (the loudest 30 s), not by ear. Cut here: 0.35 to 30.35 s of the original. |
| W7-5-freesound482122.mp3 | W7 | unknown | Machine-gun burst from a US military video, gun not named, for the Chauchat | yes |  | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 1.6 | qubodup | https://freesound.org/s/482122/ | Extracted by qubodup from a public-domain US military video. |
| W15-3-freesound171475.mp3 | W15 | distant | Distant artillery and M40 recoilless rifle (Ontos), mixed, for a WW1 tank gun far off | yes |  | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | 12.1 | 2887679652 | https://freesound.org/s/171475/ | 2887679652, CC BY 4.0. Edited from field recordings. |
| W15-2-commonstr-85m1-romanian-tanks.mp3 | W15 | medium | Romanian TR-85M1 tanks firing live rounds on a range, for the Saint-Chamond's 75 mm | yes |  | [Public domain](https://commons.wikimedia.org/wiki/File:TR-85M1_-_Romanian_Tanks.ogv) | 30.0 | Ellis McDaniels | https://commons.wikimedia.org/wiki/File:TR-85M1_-_Romanian_Tanks.ogv | US Army video (DVIDS), public domain, via Commons, 2014. The span with the most shots; voices may be under it. Cut here: 125.10 to 155.10 s of the original. |
| W15-1-commonsbrazilian-m60a3-tts-live-fire.mp3 | W15 | unknown | Brazilian Army M60A3 tank firing its 105 mm gun, for the Schneider's 75 mm | yes |  | [Public domain](https://commons.wikimedia.org/wiki/File:Brazilian_M60A3_TTS_Live_fire.webm) | 5.5 | Brazilian Army | https://commons.wikimedia.org/wiki/File:Brazilian_M60A3_TTS_Live_fire.webm | Brazilian Army video, public domain, via Commons. Sound track of a short clip; a heavier gun than the 75 mm. |
| W15-4-commons2nd-tanks-during-a-field-exercise-on-cam.mp3 | W15 | unknown | US Marine tanks firing in a field exercise, Camp Lejeune 2020, for a WW1 tank gun | yes |  | [Public domain](https://commons.wikimedia.org/wiki/File:2nd_Tanks_during_a_field_exercise_on_Camp_Lejeune_(13-03-2020).webm) | 29.9 | Cpl. Ashley McLaughlin | https://commons.wikimedia.org/wiki/File:2nd_Tanks_during_a_field_exercise_on_Camp_Lejeune_(13-03-2020).webm | US Marine Corps video, public domain, via Commons. Two shots in the span; engines and voices may be under them. Cut here: 7.70 to 37.60 s of the original. |
| W15-5-freesound67524.mp3 | W15 | unknown | XM360 tank cannon shot with its echo, for a WW1 tank gun | yes |  | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 3.5 | qubodup | https://freesound.org/s/67524/ | Cut by qubodup from a public-domain US Army video of the XM360 120 mm gun. |
| RU-1-freesound64647.mp3 | RU | distant | Night military exercise heard from about 300 m behind a hill: heavy machine guns, mortars, explosions | no |  | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | 30.0 | juskiddink | https://freesound.org/s/64647/ | Recorded by juskiddink in woods, December; a light aircraft circles overhead in it. Span chosen by level (the loudest 30 s), not by ear. Cut here: 38.85 to 68.85 s of the original. |
| RU-2-freesound438693.mp3 | RU | distant | Twenty-six distant explosions, muffled booms and rumbles with echo, for far guns | yes |  | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 30.0 | craigsmith | https://freesound.org/s/438693/ | USC Cinema / Sunset Editorial film sound-effects library via craigsmith (likely 1940s-60s optical track); date and place unknown. Span chosen by level (the loudest 30 s), not by ear. Cut here: 66.65 to 96.65 s of the original. |
| RU-3-freesound717845.mp3 | RU | distant | Dry, rolling distant thunder, low rumbles, for far guns | yes |  | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 30.0 | TRP | https://freesound.org/s/717845/ | Toronto, 2023-04-05, by TRP (EM272 mics), recorded under a roof. Span chosen by level (the loudest 30 s), not by ear. Cut here: 58.05 to 88.05 s of the original. |
| RU-4-freesound572443.mp3 | RU | distant | Distant rolling thunder, a few rain drips, for far guns | yes |  | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 30.0 | TRP | https://freesound.org/s/572443/ | Toronto, 2018-08-06, by TRP (spaced EM172 mics). Span chosen by level (the loudest 30 s), not by ear. Cut here: 32.35 to 62.35 s of the original. |
| RU-5-freesound238743.mp3 | RU | distant | Distant thunder over a suburb, for far guns | yes |  | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 30.0 | csengeri | https://freesound.org/s/238743/ | Pécel, Hungary, 2014-05-26, by csengeri (Sony recorder). Span chosen by level (the loudest 30 s), not by ear. Cut here: 4.70 to 34.70 s of the original. |
| US5-3-commonsa-live-fire-exercise-of-the-rok-marine-c.mp3 | US5 | medium | South Korean Marine K9 155 mm self-propelled howitzers firing, for the 155 mm M1 | yes |  | [CC BY 3.0](https://creativecommons.org/licenses/by/3.0) | 30.0 | KBS VIEW – theDEEP | https://commons.wikimedia.org/wiki/File:A_live_fire_exercise_of_the_ROK_Marine_Corps_K9_battery.webm | KBS video on YouTube, CC BY 3.0, via Commons. A reporter may speak under the shots. Cut here: 17.70 to 47.70 s of the original. |
| US5-1-commonsfirst-live-fire-on-oahu-ddnmol3f1ew.mp3 | US5 | unknown | US Army M777 155 mm howitzers firing, Oahu, for the 155 mm M1 | yes |  | [CC BY 3.0](https://creativecommons.org/licenses/by/3.0) | 30.0 | The U.S. Army | https://commons.wikimedia.org/wiki/File:First_live-fire_on_Oahu_dDnMoL3F1ew.webm | US Army video on YouTube, CC BY 3.0, via Commons. Four shots in the span; voices may be under them. Cut here: 0.90 to 30.90 s of the original. |
| US5-2-commonsus-marine-artillery-during-iraq-invasion.mp3 | US5 | unknown | US Marine M198 155 mm howitzers firing, Iraq 2003, for the 155 mm M1 | yes |  | [Public domain](https://commons.wikimedia.org/wiki/File:US_Marine_Artillery_during_Iraq_Invasion_March_26_2003.ogv) | 25.0 | First Lieutenant Mike Scotti | https://commons.wikimedia.org/wiki/File:US_Marine_Artillery_during_Iraq_Invasion_March_26_2003.ogv | US Marine Corps video, public domain, via Commons. Outgoing fire from the battery. Few clear shots; voices may be under them. Cut here: 46.80 to 71.80 s of the original. |
| US5-4-commonstraining-with-the-dutch-and-lithuanian-a.mp3 | US5 | unknown | Dutch PzH 2000 155 mm howitzers firing on a range, for the 155 mm M1 | yes |  | [Public domain](https://commons.wikimedia.org/wiki/File:Training_with_the_Dutch_and_Lithuanian_artillery_(2020-10-06).webm) | 29.9 | Natochannel | https://commons.wikimedia.org/wiki/File:Training_with_the_Dutch_and_Lithuanian_artillery_(2020-10-06).webm | NATO Channel video, public domain, via Commons. Five shots in the span. Cut here: 0.50 to 30.40 s of the original. |
| US5-5-commonsnational-guard-live-fires-hawkeye.mp3 | US5 | unknown | US Army Hawkeye 105 mm howitzer firing, for the 105 mm M2 | yes |  | [Public domain](https://commons.wikimedia.org/wiki/File:National_Guard_Live_Fires_Hawkeye.webm) | 30.0 | Maj. Wayne Clyne | https://commons.wikimedia.org/wiki/File:National_Guard_Live_Fires_Hawkeye.webm | US Army National Guard video, public domain, via Commons. An officer is interviewed in it; the span was picked for its shots, so Dave to hear whether his voice is under them. Cut here: 85.20 to 115.20 s of the original. |
| A2-2-freesound437773.mp3 | A2 | unknown | WWII fighters peeling off from formation, for Ju 87s rolling into their dive | yes | Ju 87 | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 22.6 | craigsmith | https://freesound.org/s/437773/ | USC Cinema / Sunset Editorial film sound-effects library via craigsmith (likely 1940s-60s optical track); date and place unknown. |
| A2-3-freesound437774.mp3 | A2 | unknown | WWII fighters peeling off from formation, longer take, for Ju 87s rolling into their dive | yes | Ju 87 | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 30.0 | craigsmith | https://freesound.org/s/437774/ | USC Cinema / Sunset Editorial film sound-effects library via craigsmith (likely 1940s-60s optical track); date and place unknown. Span chosen by level (the loudest 30 s), not by ear. Cut here: 0.00 to 30.00 s of the original. |
| A2-4-freesound437776.mp3 | A2 | unknown | WWII fighter engine pop and dive, for a Ju 87 dive | yes | Ju 87 | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 30.0 | craigsmith | https://freesound.org/s/437776/ | USC Cinema / Sunset Editorial film sound-effects library via craigsmith (likely 1940s-60s optical track); date and place unknown. Span chosen by level (the loudest 30 s), not by ear. Cut here: 3.90 to 33.90 s of the original. |
| A2-5-freesound675745.mp3 | A2 | unknown | Small fighter, prop motor sputters, dive manoeuvre, for a Ju 87 dive | yes | Ju 87 | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 30.0 | craigsmith | https://freesound.org/s/675745/ | USC Cinema / Sunset Editorial film sound-effects library via craigsmith (likely 1940s-60s optical track); date and place unknown. Span chosen by level (the loudest 30 s), not by ear. Cut here: 0.40 to 30.40 s of the original. |
| A2-1-commonshahnweide-vintage-air-show-2011-junkers-.mp3 | A2 | close | Junkers Ju 52 HB-HOS display, Hahnweide 2011, for the Ju 87 | yes | Ju 87 | [CC BY 3.0](https://creativecommons.org/licenses/by/3.0) | 30.0 | LEJ.approach/dvldi | https://commons.wikimedia.org/wiki/File:Hahnweide_Vintage_Air_Show_2011_-_Junkers_Ju-52_HB-HOS.ogv | LEJ.approach on YouTube, CC BY 3.0, via Commons. Air-show camera sound: an announcer or crowd may be in it; Dave to judge. Span chosen by level (the loudest 30 s), not by ear. Cut here: 201.25 to 231.25 s of the original. |
| US7-1-freesound675585.mp3 | US7 | unknown | PT boat firing its gun, for a ship's gun | yes |  | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 4.3 | craigsmith | https://freesound.org/s/675585/ | USC Cinema / Sunset Editorial film sound-effects library via craigsmith (likely 1940s-60s optical track); date and place unknown. |
| US7-2-freesound486037.mp3 | US7 | unknown | Large artillery gun firing, four takes, for a ship's 5-inch gun | yes |  | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 24.5 | craigsmith | https://freesound.org/s/486037/ | USC Cinema / Sunset Editorial film sound-effects library via craigsmith (likely 1940s-60s optical track); date and place unknown. Its card says the shell bursts close after each shot. |
| NS-1-freesound426165.mp3 | NS | distant | M224 mortar bomb bursting about 900 m away, for a naval shell burst | yes |  | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | 1.1 | Nanashi | https://freesound.org/s/426165/ | Recorded by Nanashi roughly 900 m from the impact. |
| NS-2-freesound426167.mp3 | NS | distant | M224 mortar bomb bursting about 900 m away, second, for a naval shell burst | yes |  | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | 2.0 | Nanashi | https://freesound.org/s/426167/ | Same session as NS-1. |
| NS-4-freesound674900.mp3 | NS | medium | Cluster of explosions at medium distance, for a salvo landing | yes |  | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 6.4 | craigsmith | https://freesound.org/s/674900/ | USC Cinema / Sunset Editorial film sound-effects library via craigsmith (likely 1940s-60s optical track); date and place unknown. |
| NS-3-freesound483286.mp3 | NS | unknown | Eleven large explosions, bombs, dynamite or shells, for a naval salvo landing | yes |  | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 30.0 | craigsmith | https://freesound.org/s/483286/ | USC Cinema / Sunset Editorial film sound-effects library via craigsmith (likely 1940s-60s optical track); date and place unknown. Span chosen by level (the loudest 30 s), not by ear. Cut here: 28.30 to 58.30 s of the original. |
| NS-5-freesound674890.mp3 | NS | unknown | One explosion, bomb or shell, for a naval shell burst | yes |  | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 6.4 | craigsmith | https://freesound.org/s/674890/ | USC Cinema / Sunset Editorial film sound-effects library via craigsmith (likely 1940s-60s optical track); date and place unknown. |
| NS-6-freesound675134.mp3 | NS | unknown | Bombardment, explosions only, for a naval bombardment ashore | yes |  | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 30.0 | craigsmith | https://freesound.org/s/675134/ | USC Cinema / Sunset Editorial film sound-effects library via craigsmith (likely 1940s-60s optical track); date and place unknown. Span chosen by level (the loudest 30 s), not by ear. Cut here: 21.60 to 51.60 s of the original. |
| UK3-1-commonsbangladesh-army-oto-melara-mod-56-105-mm.mp3 | UK3 | unknown | Bangladesh Army OTO Melara 105 mm pack howitzer firing, for the 75 mm pack howitzers at Arnhem | yes |  | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0) | 30.0 | Adrian Valentine | https://commons.wikimedia.org/wiki/File:Bangladesh_Army_OTO_Melara_Mod_56_105_mm_pack_howitzer_firing.webm | Adrian Valentine, CC BY-SA 4.0, via Commons. Cut here: 11.50 to 41.50 s of the original. |
| UK3-2-commonsthe-1st-artillery-battalion-fired-a-21-g.mp3 | UK3 | unknown | Royal Thai Army 1st Artillery Battalion firing a 21-gun salute, Bangkok, for a field gun | yes |  | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0) | 30.0 | Xiengyod~commonswiki | https://commons.wikimedia.org/wiki/File:The_1st_Artillery_Battalion_fired_a_21-gun_salute_for_Princess_Bejaratana_Rajasuda%27s_royal_cremation_ceremony.webm | Xiengyod, CC BY-SA 4.0, via Commons. Cut here: 207.90 to 237.90 s of the original. |
| UK3-3-commonsnational-guard-live-fires-hawkeye.mp3 | UK3 | unknown | US Army Hawkeye 105 mm howitzer firing, for the 25-pounder | yes |  | [Public domain](https://commons.wikimedia.org/wiki/File:National_Guard_Live_Fires_Hawkeye.webm) | 30.0 | Maj. Wayne Clyne | https://commons.wikimedia.org/wiki/File:National_Guard_Live_Fires_Hawkeye.webm | US Army National Guard video, public domain, via Commons. The same span as US5-5. Cut here: 85.20 to 115.20 s of the original. |
| A4-3-freesound391515.mp3 | A4 | distant | B-17 Flying Fortress 'Nine O Nine' flying by at a distance, for a Halifax or Stirling tug | yes |  | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | 23.2 | relwin | https://freesound.org/s/391515/ | Field recording by relwin. |
| A4-1-freesound162239.mp3 | A4 | medium | Avro Lancaster of the BBMF taking off overhead, for a Halifax or Stirling tug | yes |  | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 23.6 | surrey_film | https://freesound.org/s/162239/ | Long Valley, England, by surrey_film. A crowd was there; Dave to hear whether it shows. |
| A4-2-freesound391516.mp3 | A4 | unknown | B-24 Liberator 'Witchcraft' flying overhead, for a Halifax or Stirling tug | yes |  | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | 22.8 | relwin | https://freesound.org/s/391516/ | Field recording by relwin. |
| A4-4-commonsfly-by-2017-08-04-071.mp3 | A4 | unknown | Team fly-by of the Wings of Freedom Tour (B-17, B-24 and others), for a stream of tugs | yes |  | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0) | 30.0 | Chris Light | https://commons.wikimedia.org/wiki/File:Fly-by_2017-08-04_071.ogv | Chris Light, Valparaiso, Indiana, 2017, CC BY-SA 4.0, via Commons. Camera sound; a crowd may be in it. Span chosen by level (the loudest 30 s), not by ear. Cut here: 21.40 to 51.40 s of the original. |
| A4-5-commonsenglish-riviera-airshow-2025-pxl-001.mp3 | A4 | unknown | Avro Lancaster display, English Riviera Airshow 2025, for a Halifax tug | yes |  | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0) | 26.0 | Addshore | https://commons.wikimedia.org/wiki/File:English_Riviera_Airshow_2025_PXL_001.webm | Addshore, CC BY-SA 4.0, via Commons. Phone camera sound at an air show; an announcer may be in it. |
| A12-2-freesound22348.mp3 | A12 | distant | B-25 Mitchell passing low overhead, for a Dakota | yes |  | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | 30.0 | Pooleside | https://freesound.org/s/22348/ | Pooleside, CC BY 4.0. Twin-engine WWII bomber. Span chosen by level (the loudest 30 s), not by ear. Cut here: 5.40 to 35.40 s of the original. |
| A12-5-freesound132277.mp3 | A12 | distant | Propeller aircraft, maybe a Hercules, over a Scottish glen at night, for a distant Dakota | yes |  | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 30.0 | inchadney | https://freesound.org/s/132277/ | inchadney, CC0. Turboprop, if it is a Hercules. Span chosen by level (the loudest 30 s), not by ear. Cut here: 24.80 to 54.80 s of the original. |
| A12-1-commonsairshow-helsinki-kaivopuisto-2017-part-3.mp3 | A12 | unknown | Douglas DC-3 OH-LCH in flight over Helsinki | no |  | [CC BY 3.0](https://creativecommons.org/licenses/by/3.0) | 30.0 | Kauko Helavuo | https://commons.wikimedia.org/wiki/File:AIRSHOW_Helsinki_Kaivopuisto_2017_(part_3-7)_4K_%E2%80%A2_Douglas_DC-3_and_Airbus_A350.webm | Kauko Helavuo, 2017, CC BY 3.0, via Commons. An Airbus A350 and a crowd are in the same video. Span chosen by level (the loudest 30 s), not by ear. Cut here: 14.45 to 44.45 s of the original. |
| A12-3-freesound276492.mp3 | A12 | unknown | Two-propeller cargo or bomber aeroplane in flight, for a Dakota | yes |  | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 30.0 | Blahoslav | https://freesound.org/s/276492/ | Blahoslav, CC0. Type unknown. Span chosen by level (the loudest 30 s), not by ear. Cut here: 0.00 to 30.00 s of the original. |
| A12-4-freesound535873.mp3 | A12 | unknown | Prop plane with big engines passing directly overhead, for a Dakota | yes |  | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 30.0 | PostProdDog | https://freesound.org/s/535873/ | PostProdDog, CC0. Type unknown. Span chosen by level (the loudest 30 s), not by ear. Cut here: 7.50 to 37.50 s of the original. |
| A1-5-archiveg06-10-2-engine-prop-fly-away.mp3 | A1 | distant | Twin-engine propeller plane flying away, for a C-47 leaving the drop zone | yes |  | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | 30.0 | None | https://archive.org/details/GOLD_TAPE_05_06_Aircraft-2_Engine_Props | USC Sound Effects Archive (Gold tape 05-06), CC0, via the Internet Archive. Same tape as the C-47 clips; type not named. Span chosen by level (the loudest 30 s), not by ear. Cut here: 12.40 to 42.40 s of the original. |
| A1-1-archiveg06-02-2-engine-prop-overhead.mp3 | A1 | close | Twin-engine propeller plane overhead, for a C-47 | yes |  | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | 30.0 | None | https://archive.org/details/GOLD_TAPE_05_06_Aircraft-2_Engine_Props | USC Sound Effects Archive (Gold tape 05-06), CC0, via the Internet Archive. Same tape as the C-47 clips; type not named. Span chosen by level (the loudest 30 s), not by ear. Cut here: 3.70 to 33.70 s of the original. |
| A1-2-archiveg06-09-2-engine-prop-overhead-medium.mp3 | A1 | close | Twin-engine propeller plane overhead at medium height, for a C-47 | yes |  | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | 30.0 | None | https://archive.org/details/GOLD_TAPE_05_06_Aircraft-2_Engine_Props | USC Sound Effects Archive (Gold tape 05-06), CC0, via the Internet Archive. Same tape as the C-47 clips; type not named. Span chosen by level (the loudest 30 s), not by ear. Cut here: 15.35 to 45.35 s of the original. |
| A1-3-archiveg05-12-2-engine-prop-flies-by.mp3 | A1 | close | Twin-engine propeller plane flying by, for a C-47 | yes |  | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | 30.0 | None | https://archive.org/details/GOLD_TAPE_05_06_Aircraft-2_Engine_Props | USC Sound Effects Archive (Gold tape 05-06), CC0, via the Internet Archive. Same tape as the C-47 clips; type not named. Span chosen by level (the loudest 30 s), not by ear. Cut here: 18.45 to 48.45 s of the original. |
| A1-4-archiveg05-16-2-engine-prop-flies-by.mp3 | A1 | close | Twin-engine propeller plane flying by, for a C-47 | yes |  | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | 30.0 | None | https://archive.org/details/GOLD_TAPE_05_06_Aircraft-2_Engine_Props | USC Sound Effects Archive (Gold tape 05-06), CC0, via the Internet Archive. Same tape as the C-47 clips; type not named. Span chosen by level (the loudest 30 s), not by ear. Cut here: 3.95 to 33.95 s of the original. |
| US1-4-freesound170478.mp3 | US1 | distant | WW2 re-enactment battle heard from inside a wood, rifles and machine guns, for a US firefight far off | yes |  | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | 30.0 | Cheeseheadburger | https://freesound.org/s/170478/ | Recorded in Kent, 2012, by Cheeseheadburger (Schoeps CMIT). Blanks at a re-enactment. The same clip as W13-1. Span chosen by level (the loudest 30 s), not by ear. Cut here: 0.00 to 30.00 s of the original. |
| US1-1-commonsu-s-marines-and-singapore-armed-forces-r.mp3 | US1 | medium | US Marines and Singapore soldiers firing rifles and machine guns on a range, for massed US rifle fire | yes |  | [Public domain](https://commons.wikimedia.org/wiki/File:U.S._Marines_and_Singapore_Armed_Forces_Rifle_and_Machine_Gun_Range_(B-Roll).ogv) | 30.0 | 1st Marine Division - Combat Camera | https://commons.wikimedia.org/wiki/File:U.S._Marines_and_Singapore_Armed_Forces_Rifle_and_Machine_Gun_Range_(B-Roll).ogv | 1st Marine Division video, public domain, via Commons. B-roll, so no narrator; range voices may be in it. Cut here: 95.80 to 125.80 s of the original. |
| US1-2-freesound863729.mp3 | US1 | medium | Six soldiers firing HK416 rifles on a mountain range, heard from 40 m, for massed M1 Garand fire | yes |  | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | 30.0 | AugustSandberg | https://freesound.org/s/863729/ | AugustSandberg, CC BY 4.0. An instructor speaks before and after the firing; this span is the first round of fire. Cut here: 23.90 to 53.90 s of the original. |
| US1-3-freesound205588.mp3 | US1 | unknown | Machine guns, rifles and grenade launchers at several distances, from US Government video, for a US firefight | yes |  | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 30.0 | qubodup | https://freesound.org/s/205588/ | Extracted by qubodup from public-domain US Government video. Cut here: 23.50 to 53.50 s of the original. |
| US2-1-commonsm2-browning.mp3 | US2 | medium | US Army M2 .50-calibre machine guns on a live-fire range, Grafenwoehr | no |  | [Public domain](https://commons.wikimedia.org/wiki/File:M2_browning.webm) | 30.0 | Markus Rauchenberger | https://commons.wikimedia.org/wiki/File:M2_browning.webm | US Army video, public domain, via Commons. Range voices may be in it. Cut here: 2.30 to 32.30 s of the original. |
| US2-3-archiver12-01-large-machine-gun.mp3 | US2 | medium | Large machine gun firing long bursts, for a Browning M2 | yes |  | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | 30.0 | None | https://archive.org/details/Red_Library_Guns_Machine | USC Sound Effects Archive (Red Library), CC0, via the Internet Archive. Gun not named. Cut here: 101.40 to 131.40 s of the original. |
| US2-4-archiver12-10-large-machine-gun.mp3 | US2 | medium | Large machine gun firing, for a Browning M2 | yes |  | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | 30.0 | None | https://archive.org/details/Red_Library_Guns_Machine | USC Sound Effects Archive (Red Library), CC0, via the Internet Archive. Gun not named. Cut here: 7.00 to 37.00 s of the original. |
| US2-5-archiver12-17-machine-gun-battle.mp3 | US2 | medium | Several machine guns in a battle, for Brownings in a firefight | yes |  | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | 30.0 | None | https://archive.org/details/Red_Library_Guns_Machine | USC Sound Effects Archive (Red Library), CC0, via the Internet Archive. A film library battle; shouts may be in it. Span chosen by level (the loudest 30 s), not by ear. Cut here: 4.10 to 34.10 s of the original. |
| US2-6-commonsm240g-live-fire-prime-cuts.mp3 | US2 | medium | US Marines firing M240G machine guns on a range, for a Browning M1919 | yes |  | [Public domain](https://commons.wikimedia.org/wiki/File:M240G_Live_Fire_Prime_Cuts.ogv) | 30.0 | Manuel Serrano | https://commons.wikimedia.org/wiki/File:M240G_Live_Fire_Prime_Cuts.ogv | US Marine Corps video, public domain, via Commons. Range voices may be in it. Cut here: 60.00 to 90.00 s of the original. |
| US2-2-freesound339976.mp3 | US2 | close | Peshmerga Browning M2 .50-calibre firing in combat at Telskuf, Iraq | no |  | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 4.6 | ikbenraar | https://freesound.org/s/339976/ | ikbenraar, CC0. A short clip. |
| A6-1-commonsgrumman-f7f-3-tigercat-and-grumman-f8f-2.mp3 | A6 | unknown | Grumman F8F Bearcat and F7F Tigercat taking off and flying by, Paine Field 2012, for a Hellcat | yes | F6F Hellcat | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/deed.en) | 30.0 | John Veit | https://commons.wikimedia.org/wiki/File:Grumman_F7F-3_Tigercat_and_Grumman_F8F-2A_Bearcat_take_off_and_make_a_fly-by_at_Paine_Field_USA_May_2012_with_sound.ogv | John Veit, CC0, via Commons. Both are later Grumman R-2800 fighters; the take-off is on the ground. Span chosen by level (the loudest 30 s), not by ear. Cut here: 35.35 to 65.35 s of the original. |
| A6-2-commonsgrumman-f8f-bearcat-rare-bear-at-the-201.mp3 | A6 | unknown | Grumman F8F Bearcat 'Rare Bear' racing at Reno 2014, for a Hellcat | yes | F6F Hellcat | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0) | 30.0 | Don Ramey Logan | https://commons.wikimedia.org/wiki/File:Grumman_F8F_Bearcat_Rare_Bear_at_the_2014_Reno_Air_Races_video_Don_Ramey_Logan.ogv | Don Ramey Logan, CC BY-SA 4.0, via Commons. A race-modified R-3350; an announcer may be in it. Span chosen by level (the loudest 30 s), not by ear. Cut here: 42.50 to 72.50 s of the original. |
| A6-3-freesound803092.mp3 | A6 | unknown | Douglas AD-4 Skyraider passing by, for a Hellcat | yes | F6F Hellcat | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | 19.2 | designerschoice | https://freesound.org/s/803092/ | designerschoice (Nicholas Judy), CC BY 4.0. Phone recording; an R-3350 radial. |
| A6-4-commonsp-51-mustang-and-grumman-f-f-3-tigercat-.mp3 | A6 | unknown | Grumman F7F Tigercat and P-51 Mustang flying by, Paine Field 2012, for a Hellcat | yes | F6F Hellcat | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/deed.en) | 30.0 | John Veit | https://commons.wikimedia.org/wiki/File:P-51_Mustang_-_and_-_Grumman_F%26F-3_Tigercat_fly-by_@_Paine_Field_USA_09-29-2012.ogv | John Veit, CC0, via Commons. The Tigercat has two R-2800s; the Mustang's V12 is in it too. Span chosen by level (the loudest 30 s), not by ear. Cut here: 40.80 to 70.80 s of the original. |
| A6-5-commonssnj-5-texan-tour-de-sky-2014-08-09-07.mp3 | A6 | unknown | North American SNJ-5 Texan in US Navy colours flying, for a Wildcat | yes | F4F Wildcat | [Public domain](https://commons.wikimedia.org/wiki/File:SNJ-5_Texan_Tour_de_Sky_2014-08-09_07.webm) | 30.0 | MKFI | https://commons.wikimedia.org/wiki/File:SNJ-5_Texan_Tour_de_Sky_2014-08-09_07.webm | MKFI, public domain, via Commons. A smaller R-1340 radial; an announcer may be in it. Span chosen by level (the loudest 30 s), not by ear. Cut here: 0.00 to 30.00 s of the original. |
| A6-6-commonsfly-in-walld-rn-2026-vid-01.mp3 | A6 | unknown | North American T-6 Texan flying, Walldürn 2026, for a Wildcat | yes | F4F Wildcat | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/deed.en) | 21.9 | Granpar | https://commons.wikimedia.org/wiki/File:Fly-In-Walld%C3%BCrn_2026_VID_01.webm | Granpar, CC0, via Commons. A smaller R-1340 radial. |
| A6-7-freesound191009.mp3 | A6 | unknown | North American Texan, engine and flight, for a Wildcat | yes | F4F Wildcat | [CC BY 3.0](http://creativecommons.org/licenses/by/3.0/) | 30.0 | f.ink | https://freesound.org/s/191009/ | f.ink, CC BY 3.0. A smaller R-1340 radial. Span chosen by level (the loudest 30 s), not by ear. Cut here: 20.00 to 50.00 s of the original. |
| A6-8-freesound437726.mp3 | A6 | unknown | Radial-engine biplane zooming by fast, for a Wildcat | yes | F4F Wildcat | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 30.0 | craigsmith | https://freesound.org/s/437726/ | craigsmith (USC Sound Effects Archive), CC0. Engine not named. Span chosen by level (the loudest 30 s), not by ear. Cut here: 10.95 to 40.95 s of the original. |

## Searched, per row

Every row ran the freesound and Commons (audio and video) queries below, the archive.org full-text queries (items
that state a licence only), and a scan of the USC film sound-effects items on archive.org by file name.

### HV (common  hooves: many horses at the gallop, cavalry charge, heard from a distance): 6 new, 0 carried over

- freesound: horses galloping; galloping horses; horse gallop; herd galloping; horses running; cavalry; cavalry charge; horse herd; stampede; horses stampede; horse race; racecourse; horse racing; galloping; hoofbeats; hooves; polo; steeplechase; rodeo horses; wild horses running; mounted police horses
- Commons: cavalry charge; horses galloping; horse race; Household Cavalry; stampede; Garde républicaine
- archive.org: horses galloping; cavalry charge
- archive.org USC items, file-name pattern: `gallop|horses|stampede|cavalry|herd|run`

### W13 (great-war FR volley: Lebel and Berthier rifles, massed or distant fire): 6 new, 0 carried over

No recording of a Lebel or any other WW1 French rifle was found. Re-enactment volleys and modern massed fire stand in.

- freesound: lebel; berthier; french rifle; fusil; fusillade; rifle volley; volley fire; rifle salute; rifles distant; gunfire distant; shooting range distant; rifle range; gunshots distant; firing squad; honor guard volley; 21 gun salute; rifle shots echo; hunting shots distant; battue; tir
- Commons: Lebel rifle firing; salve d'honneur; rifle volley salute; firing range rifles
- archive.org USC items, file-name pattern: `rifle|volley|battle|war|gunfire|distant`

### W7 (great-war FR,US mg: Chauchat and Hotchkiss, distant): 5 new, 0 carried over

No recording of a Hotchkiss or Chauchat was found. Other machine guns, heard at a distance where possible, stand in.

- freesound: chauchat; hotchkiss; machine gun distant; machine gun far; machine gun echo; machine gun range; automatic fire distant; gunfire distant; firefight distant; mitrailleuse; machine gun bursts; automatic rifle; bar m1918; browning automatic rifle; full auto distant; military exercise gunfire; shooting range automatic
- Commons: Hotchkiss machine gun; Chauchat; machine gun firing range; live fire exercise machine gun
- archive.org USC items, file-name pattern: `machine|automatic|battle|war|distant`

### W15 (great-war FR gun: French tank guns, Schneider CA1 short 75 mm and Saint-Chamond 75 mm; 75 mm stand-ins): 5 new, 0 carried over

No Schneider CA1 or Saint-Chamond runs with its gun today, and no recording of a 75 mm tank gun was found. Modern tank guns and distant artillery stand in.

- freesound: schneider; saint chamond; 75mm; 75 mm gun; french 75; field gun; cannon shot; tank gun; tank firing; tank shot; gun salute; artillery shot; howitzer; pack howitzer; cannon distant; artillery distant
- Commons: Schneider CA1; Saint-Chamond tank; 75 mm gun firing; tank firing live fire; pack howitzer firing
- archive.org USC items, file-name pattern: `cannon|tank|gun|artill|howitz|75`

Looked at and left out:

- freesound `388254`: a table slam and fireworks, not a gun salute (the same finding as pass 7).
- commons `File:Soldiers Complete Tank Live Fire Training NiulEmTbG 0.webm`: one shot in 76 s, and the voice band is busy for most of it.

### RU (both wars  field: the far rumble of guns, heard from miles away; distant thunder stand-ins): 5 new, 0 carried over

Only one real distant gun recording was found (a night exercise behind a hill). Distant blasts and dry thunder stand in.

- freesound: distant artillery; artillery distant; distant guns; distant explosions; far explosions; artillery rumble; bombardment distant; distant bombardment; distant war; war ambience distant; military exercise distant; artillery range; distant thunder; thunder rumble; rumble distant; thunder far; heavy rumble; fireworks distant; distant booms; booms
- Commons: distant artillery; artillery live fire exercise; distant thunder; bombardment
- archive.org: distant artillery; distant thunder
- archive.org USC items, file-name pattern: `distant|rumble|barrage|bombard|thunder|war|battle`

### US5 (ww2 US gun: US field guns, 105 mm M2 and M3, 155 mm M1, 75 mm pack howitzer): 5 new, 0 carried over

No 155 mm Long Tom or M1 howitzer of the war was found firing. Modern 155 mm guns stand in for the 155 mm take; a 105 mm howitzer stands in for the rest.

- freesound: 155mm; 155 mm; m198; m114 howitzer; m777; paladin; howitzer; howitzer firing; 105mm; 105 mm; m101; m119; pack howitzer; 75mm pack howitzer; artillery firing; artillery live fire; artillery battery; artillery salute; salute battery; 21 gun salute; cannon salute; field gun; artillery range
- Commons: 155mm howitzer firing; M198 howitzer; M777 howitzer live fire; M114 howitzer; M101 howitzer; M119 howitzer; pack howitzer salute; salute battery
- archive.org USC items, file-name pattern: `cannon|artill|howitz|155|105|battery`

Looked at and left out:

- commons `File:1040vi0777 ARVN Arty (Artillery) (Reel 2 of 5).webm`: its sound track is silent.

### A2 (ww2 DE air: Junkers Ju 87 Stuka; Ju 52 and inverted-V12 stand-ins): 5 new, 0 carried over

No Ju 87 flies today, and no recording of one was found. A Ju 52 and inverted-V12 and dive stand-ins are here.

- freesound: ju 87; ju87; stuka; junkers; ju 52; ju52; tante ju; jumo; dive bomber; stuka siren; bf 108; buchon; daimler benz; db605; warbird dive; aircraft dive
- Commons: Junkers Ju 87; Junkers Ju 52; Ju 52 flyover; Stuka
- archive.org: Ju 52 flyby
- archive.org USC items, file-name pattern: `stuka|junkers|dive|german|ju`

Looked at and left out:

- freesound `95746`: the original is 1.8 s long.

### US7 (ww2 US heavy: US naval guns, 5-inch, 6-inch, 8-inch, 14- and 16-inch, firing): 2 new, 0 carried over

Only two new clips were found, both stand-ins. Freesound was searched for "naval gun", "battleship", "deck gun" and "ship cannon fire", and Commons for "Mk 45 gun firing", "naval gunfire support" and "5-inch gun fires", besides the row's own queries. Everything else had been used before, was under CC BY-SA 2.0 (Brazil's naval parade), or had speech over it (USS Winston S. Churchill's salute). The USC destroyer-horn clip (675788) had been used in an earlier pass.

- freesound: naval gun; naval guns; navy gun; 5 inch; five inch; battleship; warship; destroyer; cruiser; ship cannon; naval artillery; naval salute; gun salute ship; deck gun; uss; mark 45; 76mm; oto melara; bofors; naval gunfire
- Commons: 5-inch gun live fire; Mark 45 gun firing; naval gunfire; battleship guns firing; USS Iowa 16-inch; destroyer gunnery exercise; naval gun salute
- archive.org: naval gunfire; battleship guns
- archive.org USC items, file-name pattern: `naval|ship|navy|deck|battleship|cannon`

Looked at and left out:

- freesound `388256`: fireworks, not a gun salute.
- commons `File:USS Winston S. Churchill commemorates the 20th anniversary of the attack on USS Cole rHoQF4raHho.webm`: speech over nearly all of it, and two clear shots.

### NS (ww2  heavy: naval shell bursts on shore, heard from a distance; quarry, demolition and range-impact stand-ins): 6 new, 0 carried over

No recording of shells landing ashore from ships was found. Large distant explosions stand in.

- freesound: explosion distant; distant explosion; distant explosions; explosions far; artillery impacts; impacts distant; shell explosion; bombardment; quarry blast; quarry explosion; blasting; mine blast; demolition; detonation; controlled detonation; explosion echo; explosion valley; big explosion; explosive; dynamite
- Commons: artillery impact; bombardment live fire; controlled detonation; quarry blast; naval gunfire support
- archive.org USC items, file-name pattern: `explo|blast|bomb|impact|shell|distant`

### UK3 (ww2 UK gun: British field guns, 25-pounder, 75 mm pack howitzer, 6-pounder; stand-ins): 3 new, 0 carried over

No 25-pounder was found firing in a recording free of voices. Saluting guns and modern 105 mm howitzers stand in; the Hawkeye clip is the same span as US5's 105 mm take. Only three were found. Besides the row's own queries, freesound was searched for "howitzer firing", "artillery battery firing" and "cannon salute", and Commons for "M119 howitzer", "105mm howitzer live fire" and "L119 light gun". Every freesound hit had been used before; four Commons salutes had a band, crowd or speech over them.

- freesound: 25 pounder; 25-pounder; 25pdr; royal artillery; gun salute; royal salute; kings troop; hyde park salute; tower of london salute; 13 pounder; 6 pounder; field gun; pack howitzer; l118; light gun; 105mm light gun; salute cannon; cannon salute; howitzer; gun salute london; artillery salute
- Commons: 25-pounder; Royal salute Hyde Park; King's Troop Royal Horse Artillery; L118 light gun; gun salute; Tower of London gun salute
- archive.org USC items, file-name pattern: `cannon|artill|howitz|salute|battery`

Looked at and left out:

- commons `File:Militair ceremonieel aankomst Chinees staatshoofd op Schiphol DEF20140322.ogv`: a band and crowd over the whole track; no clear shots.
- commons `File:A Day in the Life of a Cannon Crewmember WBaGD-yUvSU.webm`: one shot, and speech over most of it.
- commons `File:Gun salute for Rama IX's Coronation Day 2009 at Sanam Luang.ogv`: a crowd or band over the whole track; no clear shots.
- commons `File:118th FA Fires 19-Gun Salute.webm`: one clear shot, and a crowd or band over the rest.

### A4 (ww2 UK transport: RAF glider tugs and transports, Halifax, Stirling, Albemarle, Dakota; four-engine stand-ins): 5 new, 0 carried over

No Halifax, Stirling or Albemarle flies today. A Lancaster, a B-17 and a B-24 stand in.

- freesound: lancaster; avro lancaster; halifax; stirling; bomber; four engine; 4 engine; b-17; b17; flying fortress; b-24; liberator; b-29; superfortress; dc-4; dc-6; dc-7; constellation; merlin; bristol hercules; radial bomber; bomber flyby; bomber overhead; bbmf
- Commons: Avro Lancaster; Boeing B-17 Flying Fortress; B-24 Liberator; Battle of Britain Memorial Flight; Lancaster flypast; B-17 flyby
- archive.org: Lancaster bomber flyby; B-17 flyby
- archive.org USC items, file-name pattern: `b-?17|b-?24|b-?29|lancaster|bomber|4 engine|four`

### A12 (ww2 UK transport: RAF Dakota (C-47) transports over Arnhem): 5 new, 0 carried over

The only Dakota recordings found in the air were a cabin recording (left out) and one air-show pass. Most C-47 clips on freesound are on the ground. Other twin-engine piston aircraft stand in.

- freesound: dakota; dc-3; dc3; c-47; c47; skytrain; douglas dc; twin engine; twin engine prop; propeller plane; old propeller plane; piston airliner; radial engine; pratt whitney; r-1830; twin wasp; li-2; c-53
- Commons: Douglas DC-3; C-47 Skytrain; Dakota flypast; DC-3 flyby; Douglas C-47
- archive.org: DC-3 flyby
- archive.org USC items, file-name pattern: `c-?47|dc-?3|dakota|twin|2 engine|transport|cargo`

### A1 (ww2 US transport: Douglas C-47 Skytrain transports and glider tugs): 5 new, 0 carried over

Every C-47 clip found that was not used before is on the ground (start, idle, landing). Unnamed twin-engine passes from the same USC tape stand in.

- freesound: c-47; c47; skytrain; dakota; dc-3; dc3; douglas; twin engine; twin engine prop; propeller plane overhead; radial engine; r-1830; twin wasp; paratroop; paratroopers; airborne; d-day squadron; daks over normandy; li-2; c-53
- Commons: C-47 Skytrain; Douglas C-47; Daks over Normandy; D-Day Squadron; Douglas DC-3; paratroopers C-47
- archive.org: C-47 flyby; Dakota aircraft
- archive.org USC items, file-name pattern: `c-?47|dc-?3|dakota|twin|2 engine|transport|cargo`

### US1 (ww2 US volley: M1 Garand and US rifles, massed or distant fire): 4 new, 0 carried over

No new recording of massed M1 Garand fire was found; the Garand clips on freesound are handling and single shots. Massed modern rifles on ranges and a WW2 re-enactment stand in. The re-enactment is the same clip as W13-1.

- freesound: m1 garand; garand; m1 rifle; m1 carbine; springfield; rifle volley; volley; rifle salute; 21 gun salute; three volley salute; honor guard; rifles distant; gunfire distant; shooting range; rifle range; gunfight distant; firefight; battle ambience; war ambience; military exercise; shots echo
- Commons: M1 Garand; rifle volley salute; three-volley salute; live fire exercise rifles; firing range
- archive.org USC items, file-name pattern: `rifle|volley|battle|war|gunfire|distant|garand`

Looked at and left out:

- commons `File:Captured PPSh-41 SMG used by USMC along with M1 Garand in South Korea (September 1950).webm`: it has no sound track.
- archive `GOLD_TAPE_35_Gun_Shots/G35-01-Distant Rifle Shots.wav`: its library card names ricochets (incoming fire).
- archive `GOLD_TAPE_35_Gun_Shots/G35-08-Rifle Shots in Distance.wav`: its library card names a whistle (incoming fire).
- archive `Red_Library_Ambience_1/R05-24-Battle Scene.wav`: no freesound copy of its library card, and the voice band is busy through it.

### US2 (ww2 US mg: Browning M1919 and M2 machine guns, distant): 6 new, 0 carried over

No recording of an M1919 was found. Two M2 clips are real; unnamed heavy machine guns and an M240 stand in.

- freesound: browning; m1919; m2 browning; 50 cal; .50 cal; 50 caliber; m2hb; ma deuce; 30 cal; machine gun; machine gun distant; machine gun far; machine gun echo; machine gun range; m60; m240; automatic fire distant; firefight distant; bar m1918; browning automatic rifle
- Commons: M2 Browning machine gun; M1919 Browning; machine gun live fire; .50 caliber machine gun; M240 live fire
- archive.org USC items, file-name pattern: `machine|automatic|battle|war|distant|browning|50`

### A6 (ww2 US air: Grumman F4F Wildcat (FM-2) and F6F Hellcat; radial and Grumman stand-ins): 8 new, 0 carried over

No F4F, FM-2 or F6F was found flying in a free recording. Bearcats, a Tigercat and a Skyraider stand in for the Hellcat; Texans and other radials stand in for the Wildcat.

- freesound: wildcat; f4f; fm-2; fm2; hellcat; f6f; bearcat; f8f; grumman; avenger; tbm; tbf; radial engine; radial; r-2800; r-1830; wright cyclone; warbird; warbird flyby; t-6; texan; harvard; t-28; trojan; skyraider; corsair; sea fury; yak-11; radial fighter; zero
- Commons: F4F Wildcat; FM-2 Wildcat; F6F Hellcat; F8F Bearcat; TBM Avenger; Grumman; North American T-6 Texan; North American Harvard
- archive.org: Wildcat airplane; Hellcat flyby
- archive.org USC items, file-name pattern: `wildcat|hellcat|grumman|radial|navy|fighter|prop`

