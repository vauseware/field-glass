# Audition recordings, seventh pass: silent and thin pools across every war

`npm run audit:sound` shows silent and thin sound pools in every war. This pass looked for takes for 30 rows: Japanese
small arms, big explosions, the aircraft the battles name (including types newly named for the unnamed air strikes at
Saint-Mihiel, Kasserine, Tarawa, Bastogne and Iwo Jima), black-powder guns and volleys, the thin WW2 and WW1 gun and rifle
rows, and horses at the gallop. Dave asked to fill every pool as well as can be done, so labelled stand-ins are
used where no recording of the real thing was found. The `Stand-in` column says which.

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

Clips marked *Carried over* are earlier picks, filed again under a new row and levelled the same way. Their credit is
the earlier entry's.

| File | Row | Distance | What it is | Stand-in | Licence | Seconds | Author | Source | Notes |
|---|---|---|---|---|---|---|---|---|---|
| JP1-4-freesound438570.mp3 | JP1 | distant | Low, muffled rifle shots in the distance, rifle not named | yes | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 13.2 | craigsmith | https://freesound.org/s/438570/ | USC Cinema / Sunset Editorial film sound-effects library via craigsmith (likely 1940s-60s optical track); date and place unknown. |
| JP1-5-freesound438573.mp3 | JP1 | distant | Single rifle blast in the distance, rifle not named | yes | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 8.8 | craigsmith | https://freesound.org/s/438573/ | USC Cinema / Sunset Editorial film sound-effects library via craigsmith (likely 1940s-60s optical track); date and place unknown. |
| JP1-6-freesound675658.mp3 | JP1 | distant | Distant rifle shot with long reverb, rifle not named | yes | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 4.9 | craigsmith | https://freesound.org/s/675658/ | USC Cinema / Sunset Editorial film sound-effects library via craigsmith (likely 1940s-60s optical track); date and place unknown. |
| JP1-7-freesound675661.mp3 | JP1 | medium | Rifle shot in the mountains with reverb, rifle not named | yes | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 3.2 | craigsmith | https://freesound.org/s/675661/ | USC Cinema / Sunset Editorial film sound-effects library via craigsmith (likely 1940s-60s optical track); date and place unknown. |
| JP1-1-freesound675660.mp3 | JP1 | unknown | Japanese rifle shot (type not named, likely Arisaka), with birds | no | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 15.6 | craigsmith | https://freesound.org/s/675660/ | USC Cinema / Sunset Editorial film sound-effects library via craigsmith (likely 1940s-60s optical track); date and place unknown. |
| JP1-8-freesound438582.mp3 | JP1 | unknown | Heavy rifle cracks, steady rhythm, rifle not named | yes | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 14.1 | craigsmith | https://freesound.org/s/438582/ | USC Cinema / Sunset Editorial film sound-effects library via craigsmith (likely 1940s-60s optical track); date and place unknown. |
| JP1-2-commonsenemy-weapons-japanese-army-restricted-w.mp3 | JP1 | close | Captured Japanese small arms firing, 1940s training film | no | [Public domain](https://commons.wikimedia.org/wiki/File:%22_ENEMY_WEAPONS_--_JAPANESE_ARMY_%22_RESTRICTED_WWII_INFANTRY_TRAINING_FILM_NAMBU_MACHINEGUN_11854.webm) | 30.0 | Signal Corps | https://commons.wikimedia.org/wiki/File:%22_ENEMY_WEAPONS_--_JAPANESE_ARMY_%22_RESTRICTED_WWII_INFANTRY_TRAINING_FILM_NAMBU_MACHINEGUN_11854.webm | 'Enemy Weapons: Japanese Army', a restricted WWII US Army Signal Corps training film (Commons, public domain). It demonstrates captured Japanese weapons firing, with narration over much of it. This span has single shots with the quietest voice band in the film, so it is likely rifle fire. Span chosen by a level scan (fetch_refs7.py scan): sharp onsets with quiet between them. Not heard; Dave to judge by ear. Cut here: 120.00 to 150.00 s of the original. |
| JP1-3-commonsenemy-weapons-japanese-army-restricted-w.mp3 | JP1 | close | Captured Japanese small arms firing, 1940s training film, second span | no | [Public domain](https://commons.wikimedia.org/wiki/File:%22_ENEMY_WEAPONS_--_JAPANESE_ARMY_%22_RESTRICTED_WWII_INFANTRY_TRAINING_FILM_NAMBU_MACHINEGUN_11854.webm) | 30.0 | Signal Corps | https://commons.wikimedia.org/wiki/File:%22_ENEMY_WEAPONS_--_JAPANESE_ARMY_%22_RESTRICTED_WWII_INFANTRY_TRAINING_FILM_NAMBU_MACHINEGUN_11854.webm | 'Enemy Weapons: Japanese Army', a restricted WWII US Army Signal Corps training film (Commons, public domain). It demonstrates captured Japanese weapons firing, with narration over much of it. Span chosen by a level scan (fetch_refs7.py scan): sharp onsets with quiet between them. Not heard; Dave to judge by ear. Cut here: 360.00 to 390.00 s of the original. |
| JP2-5-freesound854635.mp3 | JP2 | distant | Distant machine gun firing, probably M240 | yes | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 1.2 | qubodup | https://freesound.org/s/854635/ | qubodup, from a US government B-roll (public domain). |
| JP2-4-freesound675598.mp3 | JP2 | medium | Machine gun fire, not close, dull; gun not named | yes | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 14.7 | craigsmith | https://freesound.org/s/675598/ | USC Cinema / Sunset Editorial film sound-effects library via craigsmith (likely 1940s-60s optical track); date and place unknown. |
| JP2-1-commonsenemy-weapons-japanese-army-restricted-w.mp3 | JP2 | close | Captured Japanese machine guns firing (Nambu), 1940s training film | no | [Public domain](https://commons.wikimedia.org/wiki/File:%22_ENEMY_WEAPONS_--_JAPANESE_ARMY_%22_RESTRICTED_WWII_INFANTRY_TRAINING_FILM_NAMBU_MACHINEGUN_11854.webm) | 30.0 | Signal Corps | https://commons.wikimedia.org/wiki/File:%22_ENEMY_WEAPONS_--_JAPANESE_ARMY_%22_RESTRICTED_WWII_INFANTRY_TRAINING_FILM_NAMBU_MACHINEGUN_11854.webm | 'Enemy Weapons: Japanese Army', a restricted WWII US Army Signal Corps training film (Commons, public domain). It demonstrates captured Japanese weapons firing, with narration over much of it. The span with the most onsets, likely bursts. Span chosen by a level scan (fetch_refs7.py scan): sharp onsets with quiet between them. Not heard; Dave to judge by ear. Cut here: 315.20 to 345.20 s of the original. |
| JP2-2-commonsenemy-weapons-japanese-army-restricted-w.mp3 | JP2 | close | Captured Japanese machine guns firing (Nambu), 1940s training film, second span | no | [Public domain](https://commons.wikimedia.org/wiki/File:%22_ENEMY_WEAPONS_--_JAPANESE_ARMY_%22_RESTRICTED_WWII_INFANTRY_TRAINING_FILM_NAMBU_MACHINEGUN_11854.webm) | 30.0 | Signal Corps | https://commons.wikimedia.org/wiki/File:%22_ENEMY_WEAPONS_--_JAPANESE_ARMY_%22_RESTRICTED_WWII_INFANTRY_TRAINING_FILM_NAMBU_MACHINEGUN_11854.webm | 'Enemy Weapons: Japanese Army', a restricted WWII US Army Signal Corps training film (Commons, public domain). It demonstrates captured Japanese weapons firing, with narration over much of it. Span chosen by a level scan (fetch_refs7.py scan): sharp onsets with quiet between them. Not heard; Dave to judge by ear. Cut here: 551.60 to 581.60 s of the original. |
| JP2-3-commonsnampo-hodo-7.mp3 | JP2 | close | Japanese newsreel, 1942, with Type 99 light and Type 92 heavy machine guns in shot | no | [Public domain](https://commons.wikimedia.org/wiki/File:Nampo_hodo_(7).webm) | 30.0 | Nippon Eigasha Djawa (producer) | https://commons.wikimedia.org/wiki/File:Nampo_hodo_(7).webm | Nampo hodo No. 7 (Southern Area News), Nippon Eigasha, 1942 (Commons, public domain in Japan and the US). The only real Type 92 and Type 99 sound found, but the newsreel has narration and music over most of it; this span has the most shots. Likely unusable for the no-voices rule; Dave to judge. Span chosen by a level scan (fetch_refs7.py scan): sharp onsets with quiet between them. Not heard; Dave to judge by ear. Cut here: 438.00 to 468.00 s of the original. |
| JP2-6-from-refs2-UK2-1-freesound675590.mp3 | JP2 | unknown | Bren gun with canyon echo, for the Type 96 and Type 99 light machine guns | yes | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | 6.4 | craigsmith | https://freesound.org/s/675590/ | Carried over. Same clip as refs2 UK2-1 (USC film library via craigsmith). The Bren and the Type 96/99 were both magazine-fed light machine guns. |
| JP2-7-from-refs2-UK2-2-freesound675591.mp3 | JP2 | unknown | Distant Bren gun, for the Type 96 and Type 99 light machine guns | yes | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | 21.4 | craigsmith | https://freesound.org/s/675591/ | Carried over. Same clip as refs2 UK2-2 (USC film library via craigsmith). |
| X2-2-freesound35643.mp3 | X2 | distant | Explosion heard through thick fog, Vale of Belvoir, about 1988 | yes | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | 5.6 | sandyrb | https://freesound.org/s/35643/ | sandyrb: 'a recording of an actual explosion' in Leicestershire, UK. Type of charge not given. |
| X2-3-freesound438538.mp3 | X2 | distant | Bomb exploding in the distance, massive burst and echo | yes | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 30.0 | craigsmith | https://freesound.org/s/438538/ | USC Cinema / Sunset Editorial film sound-effects library via craigsmith (likely 1940s-60s optical track); date and place unknown. Span chosen by a level scan (fetch_refs7.py scan): sharp onsets with quiet between them. Not heard; Dave to judge by ear. Cut here: 1.40 to 31.40 s of the original. |
| X2-4-freesound675609.mp3 | X2 | distant | Bombardment with distant explosions | yes | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 30.0 | craigsmith | https://freesound.org/s/675609/ | USC Cinema / Sunset Editorial film sound-effects library via craigsmith (likely 1940s-60s optical track); date and place unknown. The quieter of the two busy spans. Span chosen by a level scan (fetch_refs7.py scan): sharp onsets with quiet between them. Not heard; Dave to judge by ear. Cut here: 25.90 to 55.90 s of the original. |
| X2-5-freesound196633.mp3 | X2 | distant | Demolition of a block of flats, Hull, 2013: a distant block, then a near one | yes | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | 19.0 | Sonic-ranger | https://freesound.org/s/196633/ | Sonic-ranger, Orchard Park flats, 11 Aug 2013, Zoom H4n. The near blast is a little distorted. Children laugh after it, so the cut ends early; listen for them at the end. Span chosen by a level scan (fetch_refs7.py scan): sharp onsets with quiet between them. Not heard; Dave to judge by ear. Cut here: 12.00 to 31.00 s of the original. |
| X2-7-freesound98852.mp3 | X2 | distant | Implosion of a six-storey building, Greensboro NC, 23 May 2005 | yes | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | 30.0 | the_toilet_guy | https://freesound.org/s/98852/ | the_toilet_guy, minidisc. Spectators were present: the voice band is busy, so listen for talk. Span chosen by a level scan (fetch_refs7.py scan): sharp onsets with quiet between them. Not heard; Dave to judge by ear. Cut here: 108.00 to 138.00 s of the original. |
| X2-8-commonssprengung-kraftwerk-ensdorf-2024-06-30-o.mp3 | X2 | distant | Demolition of the Ensdorf power station chimney and boiler house, Saarland, 30 Jun 2024 | yes | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0) | 30.0 | Leismann O | https://commons.wikimedia.org/wiki/File:Sprengung_Kraftwerk_Ensdorf_2024-06-30_(Original_Audio).webm | Leismann O, CC BY-SA 4.0, original sound. A string of cutting charges, then the collapse. Spectators may be heard. Sound track of Commons' transcode, as the original is over the size limit. Span chosen by a level scan (fetch_refs7.py scan): sharp onsets with quiet between them. Not heard; Dave to judge by ear. Cut here: 53.30 to 83.30 s of the original. |
| X2-1-commonsuxo-detonation-video-10-23-2020.mp3 | X2 | unknown | Unexploded ordnance destroyed on the beach, Cape Hatteras, 2020 | yes | [Public domain](https://commons.wikimedia.org/wiki/File:UXO_Detonation_Video_10-23-2020.webm) | 7.4 | Cape Hatteras National Seashore | https://commons.wikimedia.org/wiki/File:UXO_Detonation_Video_10-23-2020.webm | Cape Hatteras National Seashore (US National Park Service), 23 Oct 2020, public domain. Old ordnance washed up on the beach, blown in place by an EOD team: the nearest thing found to an old bomb going off. |
| X2-10-freesound73005.mp3 | X2 | unknown | Controlled explosion in a railway cutting | yes | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | 3.8 | Benboncan | https://freesound.org/s/73005/ | Benboncan, stereo field recording, CC BY 4.0. Edited by the recordist. |
| X2-6-freesound584594.mp3 | X2 | unknown | Quarry blast | yes | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | 12.1 | tosha73 | https://freesound.org/s/584594/ | tosha73. The quarry's warning siren sounds before the blast, so the cut starts after it. Span chosen by a level scan (fetch_refs7.py scan): sharp onsets with quiet between them. Not heard; Dave to judge by ear. Cut here: 47.00 to 59.12 s of the original. |
| X2-9-freesound162261.mp3 | X2 | unknown | Mine-clearing line charge (MCLC) detonation, Helmand, Afghanistan | yes | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 2.3 | qubodup | https://freesound.org/s/162261/ | qubodup, from US government B-roll (public domain), Operation Black Sand. A long line of explosive going off at once. |
| A2-1-freesound128542.mp3 | A2 | unknown | Junkers Ju 52 overhead in rain: stand-in for the Ju 87 (no recording of one exists) | yes | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | 30.0 | reinsamba | https://freesound.org/s/128542/ | reinsamba. A three-engine Junkers, not a Stuka: the nearest German wartime type found. Span chosen by level (the loudest 30 s), not by ear. Cut here: 17.65 to 47.65 s of the original. |
| A2-2-freesound256042.mp3 | A2 | unknown | Junkers Ju 52 taking off and climbing away: stand-in for the Ju 87 | yes | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | 30.0 | YleArkisto | https://freesound.org/s/256042/ | Yle Archive (Finnish broadcaster's sound archive), CC BY 4.0. A 1936 Ju 52. Span chosen by level (the loudest 30 s), not by ear. Cut here: 2.25 to 32.25 s of the original. |
| A2-3-freesound254511.mp3 | A2 | unknown | Old aeroplane dives and passes low (a 1939 VL Viima biplane trainer): stand-in for the Ju 87 dive | yes | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | 30.0 | YleArkisto | https://freesound.org/s/254511/ | Yle Archive (Finnish broadcaster's sound archive), analogue tape, CC BY 4.0. Span chosen by level (the loudest 30 s), not by ear. Cut here: 2.80 to 32.80 s of the original. |
| A3-3-commonsrepublic-aviation-p-47d-thunderbolt-and-.mp3 | A3 | unknown | P-47D Thunderbolt and Hurricane fly-by, Paine Field, May 2012 | no | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/deed.en) | 30.0 | John Veit | https://commons.wikimedia.org/wiki/File:Republic_Aviation_-_P-47D_Thunderbolt_and_Hawker_Hurricane_Mk.XIIA_make_a_fly-by_at_Paine_Field_USA_May_2012.ogv | John Veit, CC0. Paine Field, Everett WA (Flying Heritage Collection days). Camera sound, not heard here: an air-show announcer or crowd may be in it; Dave to judge. Span chosen by level (the loudest 30 s), not by ear. Cut here: 31.20 to 61.20 s of the original. |
| A3-4-commonsp-51d-mustang-and-p-47d-thunderbolt-fly-.mp3 | A3 | unknown | P-51D and P-47D fly-by, Paine Field, Aug 2009 | no | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/deed.en) | 30.0 | John Veit | https://commons.wikimedia.org/wiki/File:P-51D_Mustang_and_P-47D_Thunderbolt_fly-by_Aug_2009_at_Paine_Field_USA.ogv | John Veit, CC0. Paine Field, Everett WA (Flying Heritage Collection days). Camera sound, not heard here: an air-show announcer or crowd may be in it; Dave to judge. Span chosen by level (the loudest 30 s), not by ear. Cut here: 42.40 to 72.40 s of the original. |
| A3-5-freesound143564.mp3 | A3 | unknown | A-1H Skyraider and P-47D Thunderbolt fly-by in formation | no | [CC BY 3.0](http://creativecommons.org/licenses/by/3.0/) | 15.8 | Fight2FlyPhoto | https://freesound.org/s/143564/ | Fight2FlyPhoto, air show, CC BY 3.0. |
| A3-1-commonsrepublic-p-47d-thunderbolt-ilyushin-il-2.mp3 | A3 | close | P-47D Thunderbolt and Il-2 fly-by, Paine Field, 2012 | no | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/deed.en) | 30.0 | John Veit | https://commons.wikimedia.org/wiki/File:Republic_P-47D_Thunderbolt_%26_Ilyushin_IL-2M3_Shturmovik_fly-by_-_Paine_Field_USA_-_Sept_15,_2012.ogv | John Veit, CC0. An Il-2 flies with it. Paine Field, Everett WA (Flying Heritage Collection days). Camera sound, not heard here: an air-show announcer or crowd may be in it; Dave to judge. Span chosen by level (the loudest 30 s), not by ear. Cut here: 11.25 to 41.25 s of the original. |
| A3-2-commonsrepublic-p-47d-thunderbolt-and-ilyusin-i.mp3 | A3 | close | P-47D Thunderbolt and Il-2 fly-by, Paine Field, 29 Sep 2012 | no | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/deed.en) | 30.0 | John Veit | https://commons.wikimedia.org/wiki/File:Republic_P-47D_Thunderbolt_-_and_-_Ilyusin_Il-2M3_Shturmovik_fly-by_@_Paine_Field_USA_09-29-2012.ogv | John Veit, CC0. Paine Field, Everett WA (Flying Heritage Collection days). Camera sound, not heard here: an air-show announcer or crowd may be in it; Dave to judge. Span chosen by level (the loudest 30 s), not by ear. Cut here: 36.90 to 66.90 s of the original. |
| A5-1-commonsrepublic-aviation-p-47d-thunderbolt-p-51.mp3 | A5 | unknown | Fw 190 A-5 with a P-47 and a P-51: start-up and fly-by, Paine Field, June 2012 | no | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/deed.en) | 30.0 | John Veit | https://commons.wikimedia.org/wiki/File:Republic_Aviation_-_P-47D_Thunderbolt_--_P-51_Mustang_--_Focke-Wulf_190_A-5_start-up_and_fly-by_at_Paine_Field_USA_June_2012.ogv | John Veit, CC0. Paine Field, Everett WA (Flying Heritage Collection days). Camera sound, not heard here: an air-show announcer or crowd may be in it; Dave to judge. Span chosen by level (the loudest 30 s), not by ear. Cut here: 13.60 to 43.60 s of the original. |
| A5-2-commonsrepublic-aviation-p-47d-thunderbolt-and-.mp3 | A5 | unknown | Bf 109 (likely a Buchon) with a P-47: start-up and fly-by, Paine Field, 2009 | no | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/deed.en) | 30.0 | John Veit | https://commons.wikimedia.org/wiki/File:Republic_Aviation_-_P-47D_Thunderbolt_and_Messerachmitt_ME_109_start-up_and_make_a_fly-by_at_Paine_Field_USA_2009_with_sound.ogv | John Veit, CC0. Paine Field, Everett WA (Flying Heritage Collection days). Camera sound, not heard here: an air-show announcer or crowd may be in it; Dave to judge. Span chosen by level (the loudest 30 s), not by ear. Cut here: 10.85 to 40.85 s of the original. |
| A5-4-freesound143563.mp3 | A5 | unknown | Fw 190 and Bf 109 taxiing | no | [CC BY 3.0](http://creativecommons.org/licenses/by/3.0/) | 30.0 | Fight2FlyPhoto | https://freesound.org/s/143563/ | Fight2FlyPhoto, air show, CC BY 3.0. On the ground, not in flight. |
| A5-5-freesound142898.mp3 | A5 | unknown | Bf 109 Daimler-Benz engine run-up | no | [CC BY 3.0](http://creativecommons.org/licenses/by/3.0/) | 30.0 | Fight2FlyPhoto | https://freesound.org/s/142898/ | Fight2FlyPhoto, CC BY 3.0. On the ground. Span chosen by level (the loudest 30 s), not by ear. Cut here: 39.30 to 69.30 s of the original. |
| A5-6-freesound143556.mp3 | A5 | unknown | Fw 190 A-5 with its BMW radial taxiing | no | [CC BY 3.0](http://creativecommons.org/licenses/by/3.0/) | 17.1 | Fight2FlyPhoto | https://freesound.org/s/143556/ | Fight2FlyPhoto, air show, CC BY 3.0. On the ground. |
| A5-3-commonshahnweide-vintage-air-show-2011-messersc.mp3 | A5 | close | Bf 109 display, Hahnweide air show, 2011 | no | [CC BY 3.0](https://creativecommons.org/licenses/by/3.0) | 30.0 | LEJ.approach/dvldi | https://commons.wikimedia.org/wiki/File:Hahnweide_Vintage_Air_Show_2011_-_Messerschmitt_Bf-109.ogv | LEJ.approach on YouTube, CC BY 3.0, via Commons. Air-show camera sound: the announcer or music may be in it; Dave to judge. Span chosen by level (the loudest 30 s), not by ear. Cut here: 0.15 to 30.15 s of the original. |
| A6-1-freesound437778.mp3 | A6 | unknown | Grumman TBF Avenger engine drone, fly-by: stand-in for the Wildcat and Hellcat | yes | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 13.0 | craigsmith | https://freesound.org/s/437778/ | USC Cinema / Sunset Editorial film sound-effects library via craigsmith (likely 1940s-60s optical track); date and place unknown. |
| A6-2-freesound803093.mp3 | A6 | unknown | Grumman Avenger passing by: stand-in for the Wildcat and Hellcat | yes | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | 18.4 | designerschoice | https://freesound.org/s/803093/ | designerschoice (Nicholas Judy), Military Aviation Museum, Virginia Beach, CC BY 4.0. |
| A6-3-commonsgrumman-tbf-avenger-at-hahnweide-air-sho.mp3 | A6 | unknown | Grumman TBF Avenger display, Hahnweide 2013: stand-in for the Wildcat and Hellcat | yes | [CC BY 3.0](https://creativecommons.org/licenses/by/3.0) | 30.0 | LEJ.approach/dvldi | https://commons.wikimedia.org/wiki/File:Grumman_TBF_Avenger_at_Hahnweide_Air_Show_2013.ogv | LEJ.approach on YouTube, CC BY 3.0, via Commons. Air-show camera sound: the announcer or music may be in it; Dave to judge. Span chosen by level (the loudest 30 s), not by ear. Cut here: 9.10 to 39.10 s of the original. |
| A6-4-commonshahnweide-vintage-air-show-2011-grumman-.mp3 | A6 | unknown | Grumman TBM-3 Avenger display, Hahnweide 2011: stand-in for the Wildcat and Hellcat | yes | [CC BY 3.0](https://creativecommons.org/licenses/by/3.0) | 30.0 | LEJ.approach/dvldi | https://commons.wikimedia.org/wiki/File:Hahnweide_Vintage_Air_Show_2011_-_Grumman_TBM-3_Avenger_(Sorry_For_The_Static_Prop_;)).ogv | LEJ.approach on YouTube, CC BY 3.0, via Commons. Air-show camera sound: the announcer or music may be in it; Dave to judge. Span chosen by level (the loudest 30 s), not by ear. Cut here: 119.15 to 149.15 s of the original. |
| A6-5-freesound437777.mp3 | A6 | unknown | WWII fighter squadron in formation, steady drone, types not named: stand-in for the Wildcat and Hellcat | yes | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 30.0 | craigsmith | https://freesound.org/s/437777/ | USC Cinema / Sunset Editorial film sound-effects library via craigsmith (likely 1940s-60s optical track); date and place unknown. Span chosen by level (the loudest 30 s), not by ear. Cut here: 0.05 to 30.05 s of the original. |
| A6-6-freesound437788.mp3 | A6 | unknown | Many WWII fighters overhead in formation, types not named: stand-in for the Wildcat and Hellcat | yes | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 30.0 | craigsmith | https://freesound.org/s/437788/ | USC Cinema / Sunset Editorial film sound-effects library via craigsmith (likely 1940s-60s optical track); date and place unknown. Span chosen by level (the loudest 30 s), not by ear. Cut here: 0.00 to 30.00 s of the original. |
| A7-1-commonschance-vought-f4u-corsair-at-hahnweide-a.mp3 | A7 | unknown | F4U Corsair display, Hahnweide 2013 | no | [CC BY 3.0](https://creativecommons.org/licenses/by/3.0) | 30.0 | LEJ.approach/dvldi | https://commons.wikimedia.org/wiki/File:Chance_Vought_F4U_Corsair_at_Hahnweide_Air_Show_2013.ogv | LEJ.approach on YouTube, CC BY 3.0, via Commons. Air-show camera sound: the announcer or music may be in it; Dave to judge. Span chosen by level (the loudest 30 s), not by ear. Cut here: 37.85 to 67.85 s of the original. |
| A7-2-freesound803094.mp3 | A7 | unknown | F4U Corsair passing by | no | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | 14.1 | designerschoice | https://freesound.org/s/803094/ | designerschoice (Nicholas Judy), Military Aviation Museum, Virginia Beach, CC BY 4.0. |
| A7-3-freesound803095.mp3 | A7 | unknown | F4U Corsair and A-1 Skyraider passing by | no | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | 12.3 | designerschoice | https://freesound.org/s/803095/ | designerschoice (Nicholas Judy), Military Aviation Museum, Virginia Beach, CC BY 4.0. |
| A7-4-freesound803096.mp3 | A7 | unknown | VF-17 fighter squadron passing by (VF-17 flew Corsairs) | no | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | 8.0 | designerschoice | https://freesound.org/s/803096/ | designerschoice (Nicholas Judy), Military Aviation Museum, Virginia Beach, CC BY 4.0. The aircraft type is not named; the museum flies a Corsair in VF-17 colours. |
| A7-5-commonsdouglas-a-1-skyraider-f-azhk-at-hahnweid.mp3 | A7 | unknown | Douglas A-1 Skyraider display, Hahnweide 2013: big-radial stand-in for the Corsair | yes | [CC BY 3.0](https://creativecommons.org/licenses/by/3.0) | 30.0 | LEJ.approach/dvldi | https://commons.wikimedia.org/wiki/File:Douglas_A-1_Skyraider_(F-AZHK)_at_Hahnweide_Air_Show_2013.ogv | LEJ.approach on YouTube, CC BY 3.0, via Commons. Air-show camera sound: the announcer or music may be in it; Dave to judge. Span chosen by level (the loudest 30 s), not by ear. Cut here: 42.75 to 72.75 s of the original. |
| A9-1-freesound437723.mp3 | A9 | unknown | Squadron of Fokker biplanes in steady level flight: stand-in for Breguet 14 and DH-9 bombers | yes | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 30.0 | craigsmith | https://freesound.org/s/437723/ | USC Cinema / Sunset Editorial film sound-effects library via craigsmith (likely 1940s-60s optical track); date and place unknown. Likely replica aircraft. Span chosen by level (the loudest 30 s), not by ear. Cut here: 21.00 to 51.00 s of the original. |
| A9-2-freesound437717.mp3 | A9 | unknown | Fokker biplane in steady flight: stand-in for the WW1 day bombers | yes | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 30.0 | craigsmith | https://freesound.org/s/437717/ | USC Cinema / Sunset Editorial film sound-effects library via craigsmith (likely 1940s-60s optical track); date and place unknown. Span chosen by level (the loudest 30 s), not by ear. Cut here: 0.45 to 30.45 s of the original. |
| A9-3-freesound437718.mp3 | A9 | unknown | Fokker biplane zooms by: stand-in for the WW1 day bombers | yes | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 30.0 | craigsmith | https://freesound.org/s/437718/ | USC Cinema / Sunset Editorial film sound-effects library via craigsmith (likely 1940s-60s optical track); date and place unknown. Span chosen by level (the loudest 30 s), not by ear. Cut here: 13.70 to 43.70 s of the original. |
| A9-4-freesound437719.mp3 | A9 | unknown | Fokker biplane zooms by, circles, dives: stand-in for the WW1 day bombers | yes | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 23.1 | craigsmith | https://freesound.org/s/437719/ | USC Cinema / Sunset Editorial film sound-effects library via craigsmith (likely 1940s-60s optical track); date and place unknown. |
| A9-5-freesound437720.mp3 | A9 | unknown | Fokker biplane zooms by, circles and dives: stand-in for the WW1 day bombers | yes | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 30.0 | craigsmith | https://freesound.org/s/437720/ | USC Cinema / Sunset Editorial film sound-effects library via craigsmith (likely 1940s-60s optical track); date and place unknown. Span chosen by level (the loudest 30 s), not by ear. Cut here: 12.45 to 42.45 s of the original. |
| A9-6-commonscurtiss-p-40c-tomahawk-and-curtiss-jn-4d.mp3 | A9 | unknown | Curtiss JN-4D Jenny (a real WW1 trainer, OX-5 engine) with a P-40C: stand-in for the WW1 day bombers | yes | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/deed.en) | 30.0 | John Veit | https://commons.wikimedia.org/wiki/File:Curtiss_P-40C_Tomahawk_and_Curtiss_JN-4d_Jenny_make_a_fly-by_at_Paine_Field_USA_Aug_2009.ogv | John Veit, CC0. The P-40 is in the same pass; Dave to judge which part to keep. Paine Field, Everett WA (Flying Heritage Collection days). Camera sound, not heard here: an air-show announcer or crowd may be in it; Dave to judge. Span chosen by level (the loudest 30 s), not by ear. Cut here: 10.90 to 40.90 s of the original. |
| A10-1-freesound142887.mp3 | A10 | unknown | B-25 Mitchell fly-by overhead: stand-in for the Ju 88 | yes | [CC BY 3.0](http://creativecommons.org/licenses/by/3.0/) | 30.0 | Fight2FlyPhoto | https://freesound.org/s/142887/ | Fight2FlyPhoto, CC BY 3.0. Span chosen by level (the loudest 30 s), not by ear. Cut here: 6.55 to 36.55 s of the original. |
| A10-2-freesound143559.mp3 | A10 | unknown | Two B-25 Mitchells taking off: stand-in for the Ju 88 | yes | [CC BY 3.0](http://creativecommons.org/licenses/by/3.0/) | 30.0 | Fight2FlyPhoto | https://freesound.org/s/143559/ | Fight2FlyPhoto, air show, CC BY 3.0. Span chosen by level (the loudest 30 s), not by ear. Cut here: 10.50 to 40.50 s of the original. |
| A10-3-freesound27155.mp3 | A10 | unknown | B-25 passing: stand-in for the Ju 88 | yes | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | 30.0 | Pooleside | https://freesound.org/s/27155/ | CC BY 4.0. Span chosen by level (the loudest 30 s), not by ear. Cut here: 5.40 to 35.40 s of the original. |
| A10-4-commonsb-25-mitchell-bomber-start-up-and-fly-by.mp3 | A10 | unknown | B-25 Mitchell start-up and fly-by, Paine Field 2011: stand-in for the Ju 88 | yes | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/deed.en) | 30.0 | author | https://commons.wikimedia.org/wiki/File:B-25_Mitchell_Bomber_start-up_and_fly-by_at_Paine_Field_USA_Sept_2011_with_sound.ogv | John Veit, CC0. Paine Field, Everett WA (Flying Heritage Collection days). Camera sound, not heard here: an air-show announcer or crowd may be in it; Dave to judge. Span chosen by level (the loudest 30 s), not by ear. Cut here: 39.85 to 69.85 s of the original. |
| A10-5-freesound437798.mp3 | A10 | unknown | B-25 taking off: stand-in for the Ju 88 | yes | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 30.0 | craigsmith | https://freesound.org/s/437798/ | USC Cinema / Sunset Editorial film sound-effects library via craigsmith (likely 1940s-60s optical track); date and place unknown. Span chosen by level (the loudest 30 s), not by ear. Cut here: 4.65 to 34.65 s of the original. |
| A10-6-freesound437800.mp3 | A10 | unknown | B-25 taking off, three times: stand-in for the Ju 88 | yes | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 30.0 | craigsmith | https://freesound.org/s/437800/ | USC Cinema / Sunset Editorial film sound-effects library via craigsmith (likely 1940s-60s optical track); date and place unknown. The recordist marks the third as best. Span chosen by level (the loudest 30 s), not by ear. Cut here: 18.65 to 48.65 s of the original. |
| A11-2-commonssupermarine-spitfire-and-curtiss-p-40c-t.mp3 | A11 | unknown | P-40C Tomahawk and Spitfire start-up and fly-by, Paine Field 2010 | no | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/deed.en) | 30.0 | John Veit | https://commons.wikimedia.org/wiki/File:Supermarine_Spitfire_and_Curtiss_P-40C_Tomahawk_start-up_and_fly-by_at_Paine_Field_USA_May_2010_with_sound.ogv | John Veit, CC0. Paine Field, Everett WA (Flying Heritage Collection days). Camera sound, not heard here: an air-show announcer or crowd may be in it; Dave to judge. Span chosen by level (the loudest 30 s), not by ear. Cut here: 49.25 to 79.25 s of the original. |
| A11-3-freesound142899.mp3 | A11 | unknown | P-40C Allison engine start-up on a cold morning | no | [CC BY 3.0](http://creativecommons.org/licenses/by/3.0/) | 30.0 | Fight2FlyPhoto | https://freesound.org/s/142899/ | Fight2FlyPhoto, CC BY 3.0. On the ground. Span chosen by level (the loudest 30 s), not by ear. Cut here: 16.25 to 46.25 s of the original. |
| A11-4-freesound437787.mp3 | A11 | unknown | P-51 Mustang flies by fast: stand-in for the P-40 | yes | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 30.0 | craigsmith | https://freesound.org/s/437787/ | USC Cinema / Sunset Editorial film sound-effects library via craigsmith (likely 1940s-60s optical track); date and place unknown. Span chosen by level (the loudest 30 s), not by ear. Cut here: 0.00 to 30.00 s of the original. |
| A11-5-freesound437765.mp3 | A11 | unknown | P-51 Mustang zooms by, heavy motor: stand-in for the P-40 | yes | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 30.0 | craigsmith | https://freesound.org/s/437765/ | USC Cinema / Sunset Editorial film sound-effects library via craigsmith (likely 1940s-60s optical track); date and place unknown. Span chosen by level (the loudest 30 s), not by ear. Cut here: 54.75 to 84.75 s of the original. |
| A11-1-commonscurtiss-p-40-warhawk-f-azku-at-hahnweide.mp3 | A11 | close | P-40 Warhawk F-AZKU display, Hahnweide 2013 | no | [CC BY 3.0](https://creativecommons.org/licenses/by/3.0) | 30.0 | LEJ.approach/dvldi | https://commons.wikimedia.org/wiki/File:Curtiss_P-40_Warhawk_(F-AZKU)_at_Hahnweide_Air_Show_2013.ogv | LEJ.approach on YouTube, CC BY 3.0, via Commons. Air-show camera sound: the announcer or music may be in it; Dave to judge. Span chosen by level (the loudest 30 s), not by ear. Cut here: 73.10 to 103.10 s of the original. |
| A8-1-commonshawker-hurricane-at-hahnweide-air-show-2.mp3 | A8 | distant | Hawker Hurricane display, Hahnweide 2013: stand-in for the Typhoon | yes | [CC BY 3.0](https://creativecommons.org/licenses/by/3.0) | 30.0 | LEJ.approach/dvldi | https://commons.wikimedia.org/wiki/File:Hawker_Hurricane_at_Hahnweide_Air_Show_2013.ogv | LEJ.approach on YouTube, CC BY 3.0, via Commons. Air-show camera sound: the announcer or music may be in it; Dave to judge. Span chosen by level (the loudest 30 s), not by ear. Cut here: 1.05 to 31.05 s of the original. |
| A8-2-commonshawker-hurricane-hc-465-tour-de-sky-oulu.mp3 | A8 | unknown | Hawker Hurricane HC-465, Oulu 2014: stand-in for the Typhoon | yes | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0) | 30.0 | MKFI | https://commons.wikimedia.org/wiki/File:Hawker_Hurricane_HC-465_Tour_de_Sky_Oulu_2014-08-09_07.webm | Finnish Hurricane HC-465, Tour de Sky, Oulu, 9 Aug 2014. CC BY-SA 4.0: a share-alike licence. Crowd may be heard. Span chosen by level (the loudest 30 s), not by ear. Cut here: 0.00 to 30.00 s of the original. |
| A8-3-commonshawker-hurricane-and-supermarine-spitfir.mp3 | A8 | unknown | Hurricane and Spitfire start-up and fly-by, Paine Field 2010: stand-in for the Typhoon | yes | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/deed.en) | 30.0 | John Veit | https://commons.wikimedia.org/wiki/File:Hawker_Hurricane_and_Supermarine_Spitfire_start-up_and_fly-by_at_Paine_Field_USA_Aug_2010_with_sound.ogv | John Veit, CC0. Paine Field, Everett WA (Flying Heritage Collection days). Camera sound, not heard here: an air-show announcer or crowd may be in it; Dave to judge. Span chosen by level (the loudest 30 s), not by ear. Cut here: 25.00 to 55.00 s of the original. |
| A8-4-commonshawker-hurricane-and-2-supermarine-spitf.mp3 | A8 | unknown | Hurricane and two Spitfires fly-by, Paine Field 2012: stand-in for the Typhoon | yes | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/deed.en) | 30.0 | 5shot | https://commons.wikimedia.org/wiki/File:Hawker_Hurricane_and_2_Supermarine_Spitfires_make_a_fly-by_at_Paine_Field,_WA_-_Aug_25,_2012.ogv | John Veit, CC0. Paine Field, Everett WA (Flying Heritage Collection days). Camera sound, not heard here: an air-show announcer or crowd may be in it; Dave to judge. Span chosen by level (the loudest 30 s), not by ear. Cut here: 46.20 to 76.20 s of the original. |
| A8-5-freesound276550.mp3 | A8 | unknown | Spitfire flying slowly overhead: stand-in for the Typhoon | yes | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | 30.0 | beerbelly38 | https://freesound.org/s/276550/ | beerbelly38, CC BY 4.0. Some birds. Span chosen by level (the loudest 30 s), not by ear. Cut here: 2.65 to 32.65 s of the original. |
| A8-7-freesound142901.mp3 | A8 | unknown | Two Spitfires (Mk Vc and Mk IXe) fly-by: stand-in for the Typhoon | yes | [CC BY 3.0](http://creativecommons.org/licenses/by/3.0/) | 30.0 | Fight2FlyPhoto | https://freesound.org/s/142901/ | Fight2FlyPhoto, CC BY 3.0. Span chosen by level (the loudest 30 s), not by ear. Cut here: 0.75 to 30.75 s of the original. |
| A8-6-freesound160242.mp3 | A8 | close | Spitfire flying by, close: stand-in for the Typhoon | yes | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 30.0 | beerbelly38 | https://freesound.org/s/160242/ | beerbelly38, CC0. Some birds. Span chosen by level (the loudest 30 s), not by ear. Cut here: 5.00 to 35.00 s of the original. |
| BP1-7-freesound675613.mp3 | BP1 | distant | Distant cannon fire | yes | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 30.0 | craigsmith | https://freesound.org/s/675613/ | USC Cinema / Sunset Editorial film sound-effects library via craigsmith (likely 1940s-60s optical track); date and place unknown. Span chosen by level (the loudest 30 s), not by ear. Cut here: 3.35 to 33.35 s of the original. |
| BP1-6-freesound675608.mp3 | BP1 | medium | Big cannon with reverb | yes | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 4.8 | craigsmith | https://freesound.org/s/675608/ | USC Cinema / Sunset Editorial film sound-effects library via craigsmith (likely 1940s-60s optical track); date and place unknown. |
| BP1-1-freesound28645.mp3 | BP1 | unknown | Saluting cannon fired from Kronborg Castle, Helsingør | yes | [CC BY 3.0](http://creativecommons.org/licenses/by/3.0/) | 30.0 | gim-audio | https://freesound.org/s/28645/ | gim-audio, FR2 and Sennheiser, CC BY 3.0. A sea fort's guns over the Sound. Span chosen by level (the loudest 30 s), not by ear. Cut here: 44.05 to 74.05 s of the original. |
| BP1-2-commonscape-town-noon-gun.mp3 | BP1 | unknown | Cape Town noon gun: an 18th-century muzzle-loader fired with black powder | yes | [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0) | 17.4 | Discott | https://commons.wikimedia.org/wiki/File:Cape_Town_Noon_Gun.ogv | Discott, CC BY-SA 3.0. One of the two 1794 guns on Signal Hill, fired daily. Share-alike licence. |
| BP1-3-commonscape-town-noon-gun-firing.mp3 | BP1 | unknown | Cape Town noon gun firing, second recording | yes | [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0) | 7.8 | Graham Richter | https://commons.wikimedia.org/wiki/File:Cape_Town_Noon_Gun_Firing.webm | Graham Richter, CC BY-SA 3.0. Share-alike licence. |
| BP1-4-commonsvideo-kanonensch-sse-preu-entag-festung-.mp3 | BP1 | unknown | Cannon fired at the Ehrenbreitstein fortress, Koblenz, Prussia day 2011 | yes | [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/de/deed.en) | 30.0 | Holger Weinandt | https://commons.wikimedia.org/wiki/File:Video_Kanonensch%C3%BCsse_Preu%C3%9Fentag_Festung_Ehrenbreitstein_Koblenz_2011.webm | Holger Weinand, CC BY-SA 3.0. Re-enactors' black-powder guns on a fortress. Spectators may be heard. Span chosen by level (the loudest 30 s), not by ear. Cut here: 0.45 to 30.45 s of the original. |
| BP1-5-commonsbourtange-kanone2010.mp3 | BP1 | unknown | Cannon fired at the Bourtange star fort, Netherlands, 2010 | yes | [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0) | 30.0 | Helge Klaus Rieder | https://commons.wikimedia.org/wiki/File:Bourtange-kanone2010.ogv | Helge Klaus Rieder, CC BY-SA 3.0. Re-enactment. Spectators may be heard. Span chosen by level (the loudest 30 s), not by ear. Cut here: 47.00 to 77.00 s of the original. |
| BP2-1-freesound675621.mp3 | BP2 | unknown | Many muskets firing | yes | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 30.0 | craigsmith | https://freesound.org/s/675621/ | USC Cinema / Sunset Editorial film sound-effects library via craigsmith (likely 1940s-60s optical track); date and place unknown. Span chosen by level (the loudest 30 s), not by ear. Cut here: 4.30 to 34.30 s of the original. |
| BP2-2-freesound675624.mp3 | BP2 | unknown | Muskets firing in battle | yes | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 30.0 | craigsmith | https://freesound.org/s/675624/ | USC Cinema / Sunset Editorial film sound-effects library via craigsmith (likely 1940s-60s optical track); date and place unknown. Span chosen by level (the loudest 30 s), not by ear. Cut here: 0.10 to 30.10 s of the original. |
| BP2-3-commonscivil-war-reenactment-battle-clip-3.mp3 | BP2 | unknown | Civil War re-enactment battle, rifle-musket fire | no | [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0) | 21.7 | Ixfd64 | https://commons.wikimedia.org/wiki/File:Civil_War_reenactment_battle_-_clip_3.ogv | Ixfd64, Henry Cowell Redwoods State Park, CC BY-SA 3.0. Re-enactors may shout; Dave to judge. |
| BP2-4-commonscivil-war-reenactment-battle-4.mp3 | BP2 | unknown | Civil War re-enactment battle, rifle-musket fire, second clip | no | [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0) | 26.6 | Ixfd64 | https://commons.wikimedia.org/wiki/File:Civil_War_reenactment_-_battle_4.ogv | Ixfd64, CC BY-SA 3.0. Re-enactors may shout; Dave to judge. |
| BP2-5-archivecowp-20200619123158-854x480.mp3 | BP2 | unknown | Musket firing demonstration, Cowpens National Battlefield | no | [Public domain](https://creativecommons.org/publicdomain/mark/1.0/) | 30.0 | NPS | https://archive.org/details/nps-video-cowp-musket-firing-demonstration | US National Park Service video, public domain. A ranger talks between shots: the span is the loudest 30 s, so likely the volley, but talk is likely in it. Dave to judge. Span chosen by level (the loudest 30 s), not by ear. Cut here: 26.10 to 56.10 s of the original. Sound track of a video. |
| BP2-6-freesound662875.mp3 | BP2 | unknown | Musket shots | no | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 8.9 | alppdcjr12 | https://freesound.org/s/662875/ | alppdcjr12, CC0. |
| BP3-1-freesound368270.mp3 | BP3 | unknown | 1860s cannon fired at a parade | no | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | 2.6 | daveincamas | https://freesound.org/s/368270/ | daveincamas, CC BY 4.0. A Civil War-era gun. |
| BP3-2-freesound368269.mp3 | BP3 | unknown | 1860s cannon fired at a parade, short | no | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | 1.1 | daveincamas | https://freesound.org/s/368269/ | daveincamas, CC BY 4.0. |
| BP3-3-freesound675612.mp3 | BP3 | unknown | Cannon shot | yes | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 4.8 | craigsmith | https://freesound.org/s/675612/ | USC Cinema / Sunset Editorial film sound-effects library via craigsmith (likely 1940s-60s optical track); date and place unknown. |
| BP3-4-commonsroscheiderhof-2011-kanonen.mp3 | BP3 | unknown | Re-enactors' field guns firing, Roscheiderhof museum, 2011 | no | [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0) | 30.0 | Helge Rieder | https://commons.wikimedia.org/wiki/File:Roscheiderhof-2011-kanonen.ogv | Helge Rieder, CC BY-SA 3.0. Spectators may be heard. Span chosen by level (the loudest 30 s), not by ear. Cut here: 124.70 to 154.70 s of the original. |
| BP3-5-commons300-years-battle-of-poltava.mp3 | BP3 | unknown | Battle of Poltava 300th-anniversary re-enactment, 2009: guns and muskets | no | [Public domain](https://commons.wikimedia.org/wiki/File:300_years_Battle_of_Poltava.ogv) | 30.0 | English: Andrew Krizhanovsky Русский: Андрей Крижановский | https://commons.wikimedia.org/wiki/File:300_years_Battle_of_Poltava.ogv | Andrew Krizhanovsky, public domain (released by the author). Commentary or crowd may be heard. Span chosen by level (the loudest 30 s), not by ear. Cut here: 108.65 to 138.65 s of the original. |
| BP3-6-freesound187767.mp3 | BP3 | unknown | Cannon shot from a US government video | yes | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 12.3 | qubodup | https://freesound.org/s/187767/ | qubodup, from a US government video (public domain). The gun is not named. |
| US5-1-freesound43783.mp3 | US5 | distant | 21-gun salute at a Veterans Day parade (US saluting guns, likely 105 mm or 75 mm) | yes | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | 30.0 | daveincamas | https://freesound.org/s/43783/ | daveincamas, CC BY 4.0. Parade: a band or crowd may follow the salute; the span is the loudest 30 s. Span chosen by level (the loudest 30 s), not by ear. Cut here: 5.55 to 35.55 s of the original. |
| US5-2-freesound161341.mp3 | US5 | unknown | US Army howitzer firing, calibre not named | yes | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 1.5 | qubodup | https://freesound.org/s/161341/ | qubodup, from a US Army video (public domain). Modern gun. |
| US5-3-freesound161342.mp3 | US5 | unknown | US Army howitzer firing, calibre not named, second shot | yes | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 1.0 | qubodup | https://freesound.org/s/161342/ | qubodup, from a US Army video (public domain). Modern gun. |
| UK3-1-commons25-pounder-firing-a-blank.mp3 | UK3 | unknown | Ordnance QF 25-pounder firing a blank, Royal Armouries, Fort Nelson | no | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0) | 10.5 | user:geni | https://commons.wikimedia.org/wiki/File:25_pounder_firing_a_blank.ogv | Geni, CC BY-SA 4.0 (share-alike). A museum demonstration; visitors may be heard. |
| UK3-2-freesound486024.mp3 | UK3 | unknown | Intense artillery fire, many guns: stand-in for a 25-pounder barrage | yes | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 30.0 | craigsmith | https://freesound.org/s/486024/ | USC Cinema / Sunset Editorial film sound-effects library via craigsmith (likely 1940s-60s optical track); date and place unknown. Library card: 'battle scene'; listen for shells landing near. Span chosen by level (the loudest 30 s), not by ear. Cut here: 0.75 to 30.75 s of the original. |
| UK4-1-freesound168707.mp3 | UK4 | unknown | Tank gun firing, modern, from a US government video: stand-in for British WW2 tank guns | yes | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 1.0 | qubodup | https://freesound.org/s/168707/ | qubodup, public domain source. Gun not named. |
| UK4-2-freesound67526.mp3 | UK4 | unknown | XM360 120 mm tank gun shot with echo: stand-in for British WW2 tank guns | yes | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 15.3 | qubodup | https://freesound.org/s/67526/ | qubodup, from US Army test video (public domain). Much heavier than a WW2 gun. |
| UK4-3-freesound67519.mp3 | UK4 | unknown | M1A1 Abrams 120 mm gun shot: stand-in for British WW2 tank guns | yes | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 1.1 | qubodup | https://freesound.org/s/67519/ | qubodup, from US military video (public domain). Much heavier than a WW2 gun. |
| US7-1-freesound675788.mp3 | US7 | unknown | Destroyer's horn blasts warning that the 5-inch guns will fire | no | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 24.1 | craigsmith | https://freesound.org/s/675788/ | USC Cinema / Sunset Editorial film sound-effects library via craigsmith (likely 1940s-60s optical track); date and place unknown. The title names the 5-inch guns; whether the shots follow the horn in this clip is not known. Dave to judge. |
| US7-2-freesound486025.mp3 | US7 | unknown | Large gun in rapid, rhythmic fire: stand-in for a naval 5-inch mount | yes | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 30.0 | craigsmith | https://freesound.org/s/486025/ | USC Cinema / Sunset Editorial film sound-effects library via craigsmith (likely 1940s-60s optical track); date and place unknown. Span chosen by level (the loudest 30 s), not by ear. Cut here: 36.30 to 66.30 s of the original. |
| DE1-2-freesound854202.mp3 | DE1 | medium | Volley of rifles on a range: stand-in for the 98k | yes | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 4.0 | qubodup | https://freesound.org/s/854202/ | qubodup, from a US Army video (Airmen and Sailors Train the Army Way, 2013; public domain). Modern rifles. |
| DE1-3-freesound854203.mp3 | DE1 | medium | Volley of rifles on a range, second: stand-in for the 98k | yes | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 2.6 | qubodup | https://freesound.org/s/854203/ | qubodup, from a US Army video (Airmen and Sailors Train the Army Way, 2013; public domain). Modern rifles. |
| DE1-4-freesound854205.mp3 | DE1 | medium | Volley of rifles on a range, fourth: stand-in for the 98k | yes | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 4.3 | qubodup | https://freesound.org/s/854205/ | qubodup, from a US Army video (Airmen and Sailors Train the Army Way, 2013; public domain). Modern rifles. |
| DE1-5-freesound854206.mp3 | DE1 | medium | Volley of rifles on a range, fifth: stand-in for the 98k | yes | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 3.3 | qubodup | https://freesound.org/s/854206/ | qubodup, from a US Army video (Airmen and Sailors Train the Army Way, 2013; public domain). Modern rifles. |
| DE1-1-freesound802672.mp3 | DE1 | unknown | Re-enactors' gun salute with blanks from early-20th-century rifles, revolvers and machine guns | yes | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 30.0 | Walking.With.Microphones | https://freesound.org/s/802672/ | Walking.With.M, CC0. Weapons not named; the rifles are likely bolt-actions of the period. Spectators may be heard. Span chosen by level (the loudest 30 s), not by ear. Cut here: 2.00 to 32.00 s of the original. |
| DE2-2-freesound568010.mp3 | DE2 | medium | M249 bursts on a range, about 2009: stand-in for the MG 42 and MG 34 | yes | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | 30.0 | Baelphazoar | https://freesound.org/s/568010/ | Baelphazoar, CC BY 4.0. Span chosen by level (the loudest 30 s), not by ear. Cut here: 4.75 to 34.75 s of the original. |
| DE2-3-freesound568008.mp3 | DE2 | medium | M249 short bursts on a range: stand-in for the MG 42 and MG 34 | yes | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | 9.6 | Baelphazoar | https://freesound.org/s/568008/ | Baelphazoar, CC BY 4.0. |
| DE2-4-freesound568009.mp3 | DE2 | medium | M249 short bursts on a range, second: stand-in for the MG 42 and MG 34 | yes | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | 14.3 | Baelphazoar | https://freesound.org/s/568009/ | Baelphazoar, CC BY 4.0. |
| DE2-1-freesound538302.mp3 | DE2 | unknown | M60 machine gun firing: stand-in for the MG 42 (the M60's feed was copied from it) | yes | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 9.6 | FranklinRook1984 | https://freesound.org/s/538302/ | FranklinRook19, CC0. Slower rate of fire than an MG 42. |
| W13-1-freesound399066.mp3 | W13 | distant | Tikka M65 bolt-action rifle shot at 100 m: stand-in for the Lebel | yes | [CC BY 3.0](http://creativecommons.org/licenses/by/3.0/) | 7.7 | fastson | https://freesound.org/s/399066/ | fastson, PCM-M10 and AT822, CC BY 3.0. A modern hunting rifle. |
| W13-2-freesound399065.mp3 | W13 | distant | Tikka M65 bolt-action rifle shot, second: stand-in for the Lebel | yes | [CC BY 3.0](http://creativecommons.org/licenses/by/3.0/) | 4.2 | fastson | https://freesound.org/s/399065/ | fastson, CC BY 3.0. |
| W13-3-freesound133797.mp3 | W13 | unknown | Rifle shot and reload ('fusil'), rifle not named: stand-in for the Lebel | yes | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | 16.6 | Julien Nicolas | https://freesound.org/s/133797/ | Julien Nicolas, CC BY 4.0. |
| W7-4-freesound161969.mp3 | W7 | medium | Single shots and bursts on a range: stand-in for the Chauchat | yes | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 1.9 | qubodup | https://freesound.org/s/161969/ | qubodup, from a US government video (public domain). |
| W7-5-freesound161968.mp3 | W7 | medium | Single shots and bursts on a range, second: stand-in for the Chauchat | yes | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 1.9 | qubodup | https://freesound.org/s/161968/ | qubodup, from a US government video (public domain). |
| W7-1-freesound834244.mp3 | W7 | unknown | Machine gun firing: stand-in for the Hotchkiss and Chauchat | yes | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 17.2 | barryshamir | https://freesound.org/s/834244/ | barryshamir, Zoom H5, CC0. Modern gun, not named. |
| W7-2-freesound834242.mp3 | W7 | unknown | Machine gun firing, second take: stand-in for the Hotchkiss and Chauchat | yes | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 16.6 | barryshamir | https://freesound.org/s/834242/ | barryshamir, Zoom H5, CC0. Modern gun, not named. |
| W7-3-freesound834245.mp3 | W7 | unknown | Short machine-gun burst: stand-in for the Chauchat | yes | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 1.4 | barryshamir | https://freesound.org/s/834245/ | barryshamir, Zoom H5, CC0. Modern gun, not named. |
| UK1-1-freesound431835.mp3 | UK1 | distant | Ruger rifle fired at a target 200 yards off, windy: stand-in for the Lee-Enfield | yes | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 7.5 | moosegravy | https://freesound.org/s/431835/ | moosegravy, RODE NTG-1, CC0. A modern rifle. |
| UK1-2-freesound431824.mp3 | UK1 | distant | Distant rifle shot with reverb: stand-in for the Lee-Enfield | yes | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 1.2 | moosegravy | https://freesound.org/s/431824/ | moosegravy, RODE NTG-1, CC0. |
| UK1-3-freesound52284.mp3 | UK1 | distant | High-powered rifle shot in the woods from long range: stand-in for the Lee-Enfield | yes | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 2.8 | trip2000 | https://freesound.org/s/52284/ | trip2000, CC0. |
| UK1-6-freesound486079.mp3 | UK1 | distant | Large rifle, single shots, for a distant perspective: stand-in for the Lee-Enfield | yes | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 16.0 | craigsmith | https://freesound.org/s/486079/ | USC Cinema / Sunset Editorial film sound-effects library via craigsmith (likely 1940s-60s optical track); date and place unknown. |
| UK1-4-freesound43756.mp3 | UK1 | medium | Remington 700 .308 rifle at an outdoor range: stand-in for the Lee-Enfield | yes | [CC BY 3.0](http://creativecommons.org/licenses/by/3.0/) | 9.5 | gezortenplotz | https://freesound.org/s/43756/ | gezortenplot, Zoom H4, CC BY 3.0. |
| UK1-5-freesound452154.mp3 | UK1 | unknown | Sako 85 hunting rifle shots: stand-in for the Lee-Enfield | yes | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 10.0 | bananplyte | https://freesound.org/s/452154/ | bananplyte, CC0. Noise-reduced by the recordist, so a little metallic. |
| W2-1-freesound255268.mp3 | W2 | unknown | Russian Maxim machine gun firing bursts, with echo: stand-in for the Vickers (a Maxim derivative) | yes | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | 30.0 | YleArkisto | https://freesound.org/s/255268/ | Yle Archive (Finnish broadcaster's sound archive), analogue Nagra tape, CC BY 4.0. Fired with a booster. Span chosen by level (the loudest 30 s), not by ear. Cut here: 21.15 to 51.15 s of the original. |
| W2-2-freesound486047.mp3 | W2 | unknown | Military heavy machine gun, rapid fire: stand-in for the Vickers | yes | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 17.9 | craigsmith | https://freesound.org/s/486047/ | USC Cinema / Sunset Editorial film sound-effects library via craigsmith (likely 1940s-60s optical track); date and place unknown. |
| W3-1-freesound675593.mp3 | W3 | unknown | Light machine gun from an optical film track: stand-in for the Lewis gun | yes | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 30.0 | craigsmith | https://freesound.org/s/675593/ | USC Cinema / Sunset Editorial film sound-effects library via craigsmith (likely 1940s-60s optical track); date and place unknown. Span chosen by level (the loudest 30 s), not by ear. Cut here: 2.15 to 32.15 s of the original. |
| W3-2-freesound834247.mp3 | W3 | unknown | Short burst from a light machine gun: stand-in for the Lewis gun | yes | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 3.4 | barryshamir | https://freesound.org/s/834247/ | barryshamir, Zoom H5, CC0. Modern gun, not named. |
| W3-3-freesound834233.mp3 | W3 | unknown | Two short bursts from a light machine gun: stand-in for the Lewis gun | yes | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 4.9 | barryshamir | https://freesound.org/s/834233/ | barryshamir, Zoom H5, CC0. Modern gun, not named. |
| W6-1-commons770-yards-shot-with-springfield-m1903.mp3 | W6 | distant | Springfield M1903 fired at 770 yards | no | [CC BY 3.0](https://creativecommons.org/licenses/by/3.0) | 30.0 | Manobras de Diversão | https://commons.wikimedia.org/wiki/File:770_yards_shot_with_Springfield_M1903.ogv | Manobras de Dissuasão on YouTube, CC BY 3.0, via Commons. A shooting video: the shooter likely talks; Dave to judge. Span chosen by level (the loudest 30 s), not by ear. Cut here: 29.65 to 59.65 s of the original. |
| W6-2-commonsspringfield-m1903-long-range-shooting.mp3 | W6 | distant | Springfield M1903, long-range shooting | no | [CC BY 3.0](https://creativecommons.org/licenses/by/3.0) | 30.0 | Manobras de Diversão | https://commons.wikimedia.org/wiki/File:Springfield_M1903_-_Long_range_shooting.ogv | Manobras de Dissuasão on YouTube, CC BY 3.0, via Commons. Talk is likely; the span is the loudest 30 s, chosen by level. Span chosen by level (the loudest 30 s), not by ear. Cut here: 79.85 to 109.85 s of the original. |
| W6-3-freesound675668.mp3 | W6 | medium | Rifle shots with reverb and noise, rifle not named: stand-in for the Springfield | yes | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 30.0 | craigsmith | https://freesound.org/s/675668/ | USC Cinema / Sunset Editorial film sound-effects library via craigsmith (likely 1940s-60s optical track); date and place unknown. Span chosen by level (the loudest 30 s), not by ear. Cut here: 28.35 to 58.35 s of the original. |
| W6-4-freesound675653.mp3 | W6 | unknown | .30-30 rifle shots: stand-in for the Springfield | yes | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 9.1 | craigsmith | https://freesound.org/s/675653/ | USC Cinema / Sunset Editorial film sound-effects library via craigsmith (likely 1940s-60s optical track); date and place unknown. |
| W5-2-freesound486033.mp3 | W5 | medium | Large gun fires, with reverb: stand-in for the French 75 | yes | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 13.5 | craigsmith | https://freesound.org/s/486033/ | USC Cinema / Sunset Editorial film sound-effects library via craigsmith (likely 1940s-60s optical track); date and place unknown. |
| W5-1-freesound486032.mp3 | W5 | unknown | Very large gun fires twice: stand-in for the French 75 | yes | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 9.6 | craigsmith | https://freesound.org/s/486032/ | USC Cinema / Sunset Editorial film sound-effects library via craigsmith (likely 1940s-60s optical track); date and place unknown. Heavier than a 75. |
| W14-1-freesound162258.mp3 | W14 | unknown | Mk 46 30 mm gun, single shot: stand-in for the Renault's 37 mm | yes | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 1.2 | qubodup | https://freesound.org/s/162258/ | qubodup, from a US government video (public domain). |
| W14-2-freesound854184.mp3 | W14 | unknown | 25 mm autocannon shot: stand-in for the Renault's 37 mm | yes | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 1.2 | qubodup | https://freesound.org/s/854184/ | qubodup, from US Marine Corps B-roll (public domain). |
| W14-3-freesound854185.mp3 | W14 | unknown | 25 mm autocannon shot, second: stand-in for the Renault's 37 mm | yes | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 1.1 | qubodup | https://freesound.org/s/854185/ | qubodup, from US Marine Corps B-roll (public domain). |
| HV-1-freesound437104.mp3 | HV | distant | Several horses galloping at a distance | no | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 30.0 | craigsmith | https://freesound.org/s/437104/ | USC Cinema / Sunset Editorial film sound-effects library via craigsmith (likely 1940s-60s optical track); date and place unknown. Looped by the library. Span chosen by level (the loudest 30 s), not by ear. Cut here: 0.25 to 30.25 s of the original. |
| HV-2-freesound479753.mp3 | HV | distant | Several horses gallop by and into the distance, hard ground | no | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 14.8 | craigsmith | https://freesound.org/s/479753/ | USC Cinema / Sunset Editorial film sound-effects library via craigsmith (likely 1940s-60s optical track); date and place unknown. |
| HV-6-freesound479755.mp3 | HV | distant | Horse gallops in from a distance and passes | no | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 23.0 | craigsmith | https://freesound.org/s/479755/ | USC Cinema / Sunset Editorial film sound-effects library via craigsmith (likely 1940s-60s optical track); date and place unknown. Some grunting and creaking. |
| HV-5-freesound479740.mp3 | HV | medium | One or two horses gallop by at medium speed, others faint behind | no | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 30.0 | craigsmith | https://freesound.org/s/479740/ | USC Cinema / Sunset Editorial film sound-effects library via craigsmith (likely 1940s-60s optical track); date and place unknown. Some snorting near the end. Span chosen by level (the loudest 30 s), not by ear. Cut here: 14.70 to 44.70 s of the original. |
| HV-3-commonssix-horses-galloping-by.mp3 | HV | unknown | Six horses galloping by | no | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/deed.en) | 25.1 | Freesound Community https://pixabay.com/users/freesound_community-46691455/ Bruno Auzet https://pixabay.com/sound-effects/nature-6-horses-gallopwav-14467/ | https://commons.wikimedia.org/wiki/File:Six_Horses_Galloping_By.ogg | Commons, CC0, copied there from Freesound; the original recordist is in the file's Commons page. |
| HV-7-freesound574315.mp3 | HV | unknown | Galloping horse in a race | no | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 30.0 | GiordanoFabricio | https://freesound.org/s/574315/ | GiordanoFabric, CC0. A competition: a crowd or announcer may be heard; Dave to judge. Span chosen by level (the loudest 30 s), not by ear. Cut here: 15.70 to 45.70 s of the original. |
| HV-4-freesound479742.mp3 | HV | close | One or two horses gallop by fast, hard ground | no | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) | 30.0 | craigsmith | https://freesound.org/s/479742/ | USC Cinema / Sunset Editorial film sound-effects library via craigsmith (likely 1940s-60s optical track); date and place unknown. Fairly close, with breathing. Span chosen by level (the loudest 30 s), not by ear. Cut here: 10.60 to 40.60 s of the original. |

## Searched, per row

Every row ran the freesound and Commons (audio and video) queries below, the archive.org full-text queries (items
that state a licence only), and a scan of the USC film sound-effects items on archive.org by file name.

### JP1 (ww2 JP volley: Arisaka Type 38 and Type 99 rifles, massed or distant): 8 new, 0 carried over

JP1 ran first, with a longer Commons list than the one below (more queries on Japanese army films and rifles). The Commons lists of every row were then cut to the queries that had found anything, as Commons is slow and rate-limited. No recording of an Arisaka was found apart from the training film and one USC clip.

- freesound: arisaka; type 99 rifle; type 38 rifle; japanese rifle; bolt action rifle volley; rifle volley distant; bolt action rifle distant; rifles firing distant; rifle range distant; volley fire rifles; mauser rifle distant; bolt action rifle shots; rifle salute volley
- Commons: Arisaka rifle firing; rifle volley salute; Lee-Enfield firing
- archive.org USC items, file-name pattern: `rifle|volley|japan`

### JP2 (ww2 JP mg: Type 96 and Type 99 light MG, Type 92 heavy MG): 5 new, 2 carried over

The only real Type 92, 96 and 99 sound is in the training film and a Japanese newsreel, both with voices over much of them.

- freesound: type 92 machine gun; type 96 machine gun; japanese machine gun; hotchkiss machine gun; machine gun distant; light machine gun distant; machine gun burst distant; bren gun; machine gun range; slow machine gun
- Commons: Type 92 heavy machine gun; Hotchkiss machine gun firing; Bren gun firing
- archive.org USC items, file-name pattern: `machine|japan|nambu`

### X2 (all eras  blast: WW1 and WW2 aerial bombs, Somme mines; demolition, quarry and ordnance-disposal stand-ins): 10 new, 0 carried over

No real WW1 mine or WW2 aerial bomb was found. Every clip is a real blast of another kind, labelled.

- freesound: bomb explosion distant; aerial bomb; bombing distant; big explosion distant; huge explosion; demolition explosion; quarry blast; mine blast; controlled detonation; explosive ordnance disposal; eod detonation; ordnance disposal; detonation distant; explosion far; blasting; building demolition; rock blasting; tnt explosion; large explosion; dynamite
- Commons: controlled detonation; explosive ordnance disposal detonation; World War II bomb detonated; B-52 bombing; quarry blast; Blindgänger Sprengung
- archive.org: bomb explosion; controlled detonation; demolition explosion
- archive.org USC items, file-name pattern: `bomb|explo|blast|dynamite|demoli`

Looked at and left out:

- commons `File:Boeing B-52.ogv`: the video has no sound track.
- commons `File:What a sea mine explosion looks like.webm`: narrated all through (voice band busy 93 %).

### A2 (ww2 DE air: Junkers Ju 87 Stuka): 3 new, 0 carried over

No Ju 87 flies today, and no recording of one was found. Two Junkers Ju 52 clips stand in.

- freesound: ju 87; ju87; stuka; junkers; stuka dive; stuka siren; jumo 211; jericho trumpet
- Commons: Junkers Ju 87

### A3 (ww2 US air: Republic P-47 Thunderbolt): 5 new, 0 carried over

- freesound: p-47; p47; thunderbolt; p-47 thunderbolt; r-2800; double wasp; republic p-47
- Commons: P-47 Thunderbolt

### A5 (ww2 DE air: Focke-Wulf Fw 190 (and Bf 109)): 6 new, 0 carried over

Three of the six are on the ground (taxiing and run-up), not in flight.

- freesound: fw 190; fw190; focke wulf; focke-wulf; bmw 801; bf 109; messerschmitt; buchon; me 109
- Commons: Fw 190; Messerschmitt Bf 109

### A6 (ww2 US air: Grumman F4F Wildcat (FM-2) and F6F Hellcat; radial stand-ins): 6 new, 0 carried over

No recording of a Wildcat or Hellcat was found. Grumman Avenger and squadron-formation stand-ins.

- freesound: wildcat; f4f; fm-2; fm2 wildcat; grumman; hellcat; f6f; avenger; tbm avenger; radial engine flyby; radial engine; warbird radial; t-6 texan; harvard flyby; warbird flyby
- Commons: F4F Wildcat; F6F Hellcat; TBM Avenger
- archive.org: Wildcat airplane; Hellcat flyby
- archive.org USC items, file-name pattern: `wildcat|hellcat|grumman|radial|prop|fighter`

### A7 (ww2 US air: Vought F4U Corsair; radial stand-ins): 5 new, 0 carried over

- freesound: corsair; f4u; f4u corsair; vought; fg-1d; corsair flyby; r-2800; double wasp; radial fighter; sea fury; bearcat
- Commons: F4U Corsair
- archive.org: Corsair flyby
- archive.org USC items, file-name pattern: `corsair|radial|prop|fighter`

### A9 (great-war  air: WW1 day bombers, Breguet 14 and DH-9; WW1 aero-engine stand-ins): 6 new, 0 carried over

No recording of a Breguet 14 or DH-9 was found. Fokker biplane (likely replica) and Curtiss Jenny stand-ins.

- freesound: breguet 14; breguet; dh9; dh-9; de havilland dh9; dh4; dh-4; liberty engine; ww1 aircraft; ww1 plane; biplane flyby; rotary engine; sopwith; se5a; bristol fighter; fokker d7; fokker dr1; shuttleworth; old warden; first world war aircraft; vintage biplane; le rhone; gnome rotary
- Commons: Shuttleworth Collection; World War I aircraft flying; Bristol F.2B Fighter

Looked at and left out:

- freesound `437722`: voices in English over the idle.
- freesound `437721`: mostly landing and taxiing to the microphone.

### A10 (ww2 DE air: Junkers Ju 88; twin-engine bomber stand-ins (B-25, He 111 / CASA 2.111, Mosquito)): 6 new, 0 carried over

No recording of a Ju 88, He 111 or CASA 2.111 was found. B-25 Mitchell stand-ins.

- freesound: ju 88; ju88; junkers; heinkel; he 111; casa 2.111; b-25; b25 mitchell; mitchell bomber; twin engine bomber; bomber flyby; a-26 invader; b-26 marauder; mosquito; bomber engine; bomber overhead
- Commons: Junkers Ju 88; CASA 2.111; B-25 Mitchell

### A11 (ww2 US air: Curtiss P-40 Warhawk (Allison V-1710); P-39 and Allison stand-ins): 5 new, 0 carried over

No P-39 recording was found. Two P-51 stand-ins (Merlin, not Allison) fill the row.

- freesound: p-40; p40; warhawk; kittyhawk; tomahawk p40; curtiss; p-39; airacobra; p-63; kingcobra; allison v-1710; allison engine; p-38; lightning p38
- Commons: P-40 Warhawk; P-39 Airacobra

Looked at and left out:

- commons `File:F-35A, P-51, and P-40 Taxiing (33633088268).webm`: CC BY-SA 2.0, not on the accept list, and a jet in it.
- commons `File:Winning Your Wings, 1942.webm`: a narrated recruiting film; not needed once the Hahnweide P-40 was found.

### A8 (ww2 UK air: Hawker Typhoon (Napier Sabre); Tempest, Sea Fury and Merlin stand-ins): 7 new, 0 carried over

No recording of a Typhoon, Tempest or Sea Fury was found (the Commons hits for 'Typhoon' are storms and the Eurofighter). Hawker Hurricane and Spitfire stand-ins.

- freesound: typhoon hawker; hawker typhoon; napier sabre; hawker tempest; tempest; sea fury; hawker sea fury; hawker hurricane; hurricane flyby; spitfire; spitfire flyby; merlin engine; griffon; mustang flyby; p-51 flyby; p51 mustang
- Commons: Hawker Typhoon; Hawker Sea Fury; Hawker Hurricane; Supermarine Spitfire flypast
- archive.org: Typhoon aircraft; Spitfire flyby
- archive.org USC items, file-name pattern: `typhoon|tempest|spitfire|hurricane|mustang|p.?51|fighter`

Looked at and left out:

- commons `File:Eurofighter Typhoon display at ILA Berlin Air Show 2012.ogv`: a jet, not the Hawker Typhoon.
- commons `File:Sea Fury - Monster 5 (cc-by) (freesound).mp3`: a sound-design 'monster' clip, not the aircraft.

### BP1 (black powder  heavy: black-powder ship and fort guns, flintlock and percussion): 7 new, 0 carried over

No recording of a warship's black-powder gun was found. Fort and saluting guns stand in.

- freesound: cannon salute; ship cannon; naval cannon; uss constitution; tall ship cannon; cannon fire ship; ship broadside; fort cannon; cannon firing; cannon shot distant; cannon distant; black powder cannon; civil war cannon; muzzle loading cannon; cannon boom; cannon harbour; cannon harbor; signal cannon; noon gun; one o'clock gun; parrott rifle; columbiad; carronade; kanone; kanonenschuss; salut kanone
- Commons: USS Constitution salute; USS Constitution underway; ship cannon salute; Fort McHenry cannon; noon gun; Castillo de San Marcos cannon firing
- archive.org: cannon salute; USS Constitution; cannon firing
- archive.org USC items, file-name pattern: `cannon|ship gun|naval`

Looked at and left out:

- archive `HornblowerCannonFiring/Hornblower cannon firing.mp4`: likely a feature-film clip (film sound is not allowed).
- freesound `634488`: the Nice noon cannon, with traffic and voices.
- freesound `388254`: a table slam and fireworks, not a gun.

### BP2 (black powder  volley: musket and rifle-musket volleys, massed, at distance): 6 new, 0 carried over

- freesound: musket volley; musket fire; muskets; musketry; black powder volley; reenactment volley; civil war volley; revolutionary war musket; flintlock; brown bess; springfield 1861; enfield 1853; rifle musket; muzzleloader; black powder rifle; musket distant; battle reenactment; skirmish muskets
- Commons: musket volley; Civil War reenactment; Revolutionary War reenactment; musketry demonstration
- archive.org: musket volley; musket firing
- archive.org USC items, file-name pattern: `musket|volley|flintlock|black ?powder`

### BP3 (black powder  gun: black-powder field guns, 6- and 12-pounders, at distance): 6 new, 0 carried over

- freesound: cannon; field cannon; civil war cannon; napoleon cannon; 12 pounder; 6 pounder; cannon fire distant; artillery reenactment; cannon reenactment; cannon blast; cannon shot; black powder cannon; mountain howitzer; kanone; canon; cannon battery; cannons firing
- Commons: Civil War cannon firing; living history artillery; reenactment cannon; Napoleonic artillery
- archive.org: cannon firing reenactment
- archive.org USC items, file-name pattern: `cannon`

Looked at and left out:

- commons `File:Canon firing mvi 3662.ogv`: CC BY-SA 2.0, not on the accept list.
- freesound `870741`: an air cannon from an effects shoot, not a gun.

### US5 (ww2 US gun: US 105 mm M2 howitzer and field guns): 3 new, 0 carried over

Little new: the earlier passes hold the best 105 mm takes (refs2 to refs4).

- freesound: 105mm howitzer; m101 howitzer; m2a1 howitzer; howitzer salute; salute battery; 75mm pack howitzer; pack howitzer; 155mm long tom; field artillery salute; howitzer firing
- Commons: M101 howitzer firing; 75mm pack howitzer salute; salute battery howitzer

### UK3 (ww2 UK gun: Ordnance QF 25-pounder): 2 new, 0 carried over

- freesound: 25 pounder; 25-pounder; 25 pdr; qf 25; royal artillery; gun salute london; royal salute; kings troop; 13 pounder; field gun salute
- Commons: 25-pounder firing; Royal Gun Salute; King's Troop Royal Horse Artillery

### UK4 (ww2 UK gun: British tank guns (QF 6-pounder, 75 mm, 17-pounder)): 3 new, 0 carried over

No recording of a British WW2 tank gun was found. The Tankfest videos on Commons show tanks driving, not firing.

- freesound: sherman firefly; churchill tank; cromwell tank; comet tank; 6 pounder; 17 pounder; tank gun firing; tank firing; centurion tank; tank shot
- Commons: Sherman Firefly firing; Centurion tank firing; Tankfest

### US7 (ww2 US heavy: US naval 5-inch guns and salvos): 2 new, 0 carried over

Few new clips: the hits for naval guns were mostly modern (Phalanx) or not guns, in a second freesound round too ('naval gun', 'ship cannon', 'warship gun salute', 'battleship guns', 'navy gun firing', 'salute ship').

- freesound: naval gun; 5 inch gun; 5-inch gun; battleship guns; destroyer gun; naval gunfire; ship gun firing; navy gun; deck gun; 16 inch guns; naval artillery
- Commons: 5-inch gun firing; USS Iowa firing; naval gunfire support; Mark 45 5-inch gun live fire

### DE1 (ww2 DE volley: Karabiner 98k and Gewehr 98): 5 new, 0 carried over

No recording of a 98k firing was found: the 98k hits are loading and reloading sounds.

- freesound: k98; kar98; mauser 98; mauser rifle; karabiner; gewehr 98; mauser; bolt action rifle volley; rifle salute
- Commons: Karabiner 98k firing; Mauser rifle firing

Looked at and left out:

- freesound `697590`: a spoken 'ready, aim, fire' over the volley.

### DE2 (ww2 DE mg: MG 42 and MG 34, distant): 4 new, 0 carried over

No recording of an MG 42 or MG 34 was found. Modern belt-fed stand-ins, all slower than the MG 42.

- freesound: mg42; mg 42; mg3; mg 3; mg34; mg 34; mg3 machine gun; maschinengewehr; konekivääri; m53 machine gun; machine gun distant; machine gun far
- Commons: MG3 firing; MG 42 firing

### W13 (great-war FR volley: Lebel and Berthier rifles): 3 new, 0 carried over

No recording of a Lebel or Berthier firing was found; the hits are bolt-cycling and loading sounds. Modern bolt-action stand-ins.

- freesound: lebel; lebel rifle; berthier; french rifle; fusil; fusil lebel; 8mm lebel; bolt action rifle
- Commons: Lebel rifle firing

### W7 (great-war FR,US mg: Chauchat and Hotchkiss): 5 new, 0 carried over

The first search found nothing: five freesound hits, none a machine gun. A second freesound round ('machine gun distant', 'light machine gun burst', 'machine gun bursts range', 'machine gun firing field recording', 'full auto rifle distant', 'machine gun echo') gave the modern stand-ins here.

- freesound: chauchat; hotchkiss; hotchkiss machine gun; m1914 hotchkiss; french machine gun; air cooled machine gun; machine gun slow
- Commons: Hotchkiss M1914 firing; Chauchat firing

### UK1 (both wars UK volley: Lee-Enfield): 6 new, 0 carried over

No Lee-Enfield firing was found: the hits are loading and case-ejection sounds, and Royal Enfield motorcycles. A second freesound round ('rifle shot distant', 'rifle shots range', 'rifle volley', 'rifle salute', 'gunshot rifle field recording', 'hunting rifle shot') gave the modern bolt-action stand-ins here.

- freesound: lee enfield; lee-enfield; smle; enfield no4; no 4 rifle; 303 rifle; .303; enfield rifle; mad minute
- Commons: Lee-Enfield firing; Lee-Enfield volley

### W2 (great-war UK mg: Vickers): 2 new, 0 carried over

No Vickers recording was found. One real Maxim, its parent design, from the Yle archive.

- freesound: vickers; vickers machine gun; vickers gun; water cooled machine gun; maxim; maxim gun; pkm distant
- Commons: Vickers machine gun; Maxim gun firing

Looked at and left out:

- freesound `564124`: a 'cinematic' effects clip of unknown make.

### W3 (great-war UK mg: Lewis gun): 3 new, 0 carried over

No Lewis gun recording was found (the hits are people named Lewis). Light machine gun stand-ins.

- freesound: lewis gun; lewis machine gun; lewis; bren; light machine gun; lmg burst
- Commons: Lewis gun firing

### W6 (great-war US volley: Springfield M1903): 4 new, 0 carried over

- freesound: springfield 1903; m1903; springfield rifle; 1903 springfield; 30-06 rifle; rifle salute; three volley; 21 gun salute rifles; volley salute
- Commons: M1903 Springfield; three-volley salute

### W5 (great-war FR gun: French 75 mm Mle 1897): 2 new, 0 carried over

No recording of a French 75 was found. A second freesound round ('artillery firing', 'field gun salute', 'howitzer firing', 'cannon salute', 'gun salute cannon', 'artillery distant') gave two heavier USC guns as stand-ins.

- freesound: french 75; canon de 75; 75mm field gun; 75 mm; 1897 field gun; soixante-quinze; canon 75; field gun
- Commons: Canon de 75 modèle 1897; French 75 firing

Looked at and left out:

- commons `File:US75FiringWWI.ogv`: 1918 film, so any sound track was added later: a film dub, not allowed.
- freesound `702245`: from a commercial sample pack; the gun and the recording are not described.

### W14 (great-war  gun: WW1 tank guns (6-pounder, Renault 37 mm), stand-ins): 3 new, 0 carried over

The one 37 mm gun recording (USC 438508) has a man speaking over it all through. A second freesound round ('cannon shot', 'anti tank gun', 'small cannon firing', 'tank gun', 'gun shot heavy', 'cannon fire field') gave 25 mm and 30 mm cannon stand-ins, the nearest calibre to the Renault's 37 mm.

- freesound: 6 pounder; 37mm; 37 mm gun; small cannon; tank gun; light tank gun; salute cannon small; signal cannon; renault ft
- Commons: 37mm gun firing; 6-pounder gun; Renault FT

Looked at and left out:

- freesound `438508`: a man speaks over the 37 mm gun all through.

### HV (common  hooves: many horses at the gallop, cavalry charge, distant): 7 new, 0 carried over

- freesound: horses galloping; horse gallop; herd galloping; galloping horses; horses running; cavalry charge; horses stampede; horse race; horse racing; wild horses; horses trotting group; polo horses; horses distant; hooves; galloping
- Commons: cavalry charge; horses galloping; Household Cavalry; horse race
- archive.org: horses galloping; cavalry charge
- archive.org USC items, file-name pattern: `gallop|horses|stampede|cavalry|herd`

Looked at and left out:

- freesound `479737`: men whooping as the horses pass.
- freesound `479785`: voices in the background.
- freesound `479714`: a man's voice all through.
- freesound `382026`: a modified effect, not a recording of horses.

