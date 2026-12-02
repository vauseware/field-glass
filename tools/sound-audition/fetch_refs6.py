#!/usr/bin/env python3
"""Find and fetch freely licensed recordings for the German WW2 guns: sixth pass.

`npm run audit:sound` shows the ww2 German field guns and tank guns silent in every WW2 battle with
German guns. No recording of a real leFH 18, sFH 18, 7.5 cm KwK 40 or 8.8 cm KwK 36 turned up in
passes 3 and 4. This pass runs one short new search for real German guns, then collects labelled
stand-ins by calibre: 105 mm and 155 mm howitzers for the field guns (row DE4), and 75 mm to 105 mm
tank guns for the tank guns (row DE6, new).

  python3 -I fetch_refs6.py search [row ...]        run every query in ROWS, cache to candidates6.json
  python3 -I fetch_refs6.py q <fs|commons|archive|ia> "<query>"   one ad-hoc query, printed, not cached
  python3 -I fetch_refs6.py show <row> [regex] [all]  print cached candidates for a row
  python3 -I fetch_refs6.py info <source> <id>      print full text of one candidate
  python3 -I fetch_refs6.py pull                    download the originals of PICKS into refs6/orig/, uncut
  python3 -I fetch_refs6.py scan <file> ...         level scan: sharp onsets, and the 30 s spans with the most
  python3 -I fetch_refs6.py fetch                   download PICKS into refs6/, convert, write manifest
  python3 -I fetch_refs6.py verify                  re-check refs6/ against its manifest

Standard library only. The freesound key is read from ~/.config/freesound/api_key and
sent only as an Authorization header to freesound.org API URLs.
"""
import html
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
REFS = os.path.join(HERE, "refs6")
ORIG = os.path.join(REFS, "orig")
CANDIDATES = os.path.join(HERE, "candidates6.json")
PRIOR_MANIFEST = os.path.join(HERE, "refs", "manifest.json")
PRIOR_MANIFEST2 = os.path.join(HERE, "refs2", "manifest.json")
PRIOR_MANIFEST3 = os.path.join(HERE, "refs3", "manifest.json")
PRIOR_MANIFEST4 = os.path.join(HERE, "refs4", "manifest.json")
PRIOR_MANIFEST5 = os.path.join(HERE, "refs5", "manifest.json")
SOURCES = os.path.join(REFS, "sources.json")
UA = "sound-ref-fetch/0.6"
FS_API = "https://freesound.org/apiv2"
FS_FIELDS = "id,name,username,license,duration,previews,tags,description,avg_rating,num_downloads,url"
COMMONS_API = "https://commons.wikimedia.org/w/api.php"
MAX_BYTES = 120 * 1024 * 1024
MAX_SECONDS = 180
# Every clip kept in this pass is at most this long; a longer source names the span to cut (see PICKS).
CLIP_SECONDS = 30
# A Commons video may run longer than a clip; a pick from one must name the span to cut (see PICKS).
MAX_SOURCE_SECONDS = 1800
DOWNLOAD_HOSTS = ("freesound.org", "upload.wikimedia.org", "archive.org")

# Accept list. Anything that matches none of these is rejected.
LICENCE_URLS = [
    (re.compile(r"^https?://creativecommons\.org/publicdomain/zero/1\.0/?"), "CC0 1.0"),
    (re.compile(r"^https?://creativecommons\.org/publicdomain/mark/1\.0/?"), "Public domain"),
    (re.compile(r"^https?://creativecommons\.org/licenses/by/(\d\.\d)(/[a-z]+)?/?"), "CC BY %s"),
    (re.compile(r"^https?://creativecommons\.org/licenses/by-sa/(\d\.\d)(/[a-z]+)?/?"), "CC BY-SA %s"),
]
PD_SHORT = re.compile(r"^(public domain|cc0|pd([- ].*)?)$", re.I)

HARD = [
    "scream", "screams", "screaming", "agony", "pain", "wounded", "dying", "death", "moan", "moans",
    "moaning", "groan", "groans", "groaning", "cry", "cries", "crying", "gore", "injured",
    "synth", "synthesized", "synthesised", "synthesizer", "synthesis", "synthetic", "generated",
    "designed", "sound design", "sound-design", "sounddesign", "layered", "layers", "sfx", "game", "games",
    "videogame", "video game", "gamedev", "daw", "vst", "airsoft", "toy", "announcer", "commentary",
    "commentator", "pa system", "tannoy", "loudspeaker", "music", "conversation", "talking", "simulated",
    "simulation", "fake", "remix", "foley", "film dub", "dubbed", "made in", "created in", "created with",
    "fl studio", "ableton", "audacity generated", "ai",
    "deaths", "dead", "kill", "killed", "killing", "screamed", "yelling", "shout", "shouts", "pa", "narrator", "narration",
    "created from", "created by", "mixed together", "mixed in", "slowed", "pitch shifted", "pitched down", "amplified using",
    "processed in", "with enough effects", "funny noises", "reverb added", "added reverb", "chatter", "commands", "command voices",
]
# The observer is never in the fight: nothing that arrives at, passes or hits near the listener.
INCOMING = [
    "incoming", "whine", "whines", "whining", "whiz", "whizz", "whizzing", "whizzes", "ricochet", "ricochets", "ricocheting",
    "supersonic", "receiving end", "under fire", "hit nearby", "hits nearby", "fall nearby", "falls nearby", "whistle",
    "whistles", "whistling", "bullets passing", "bullet passing", "bullets fly", "bullet fly", "bullets flying", "bullet flyby",
    "bullet fly-by", "bullet fly by", "fly over", "flies over", "files over", "zoom past", "zooms past", "shells zoom", "bullet flybys", "shell flyby", "shell fly-by", "shells fly", "shell flies", "flies overhead",
    "fly overhead", "shells overhead", "shell overhead", "shell in flight", "crack overhead", "bullet crack", "bullet impacts",
    "bullet impact", "bullet hits", "near miss", "near misses", "fly by and explode",
]
SOFT = ["film", "movie", "blank", "blanks", "reenactment", "re-enactment", "airshow", "air show", "crowd",
        "voices", "speech", "processed", "mixed", "edited", "newsreel", "museum", "replica"]


def word_re(words):
    return re.compile(r"(?<![a-z0-9])(" + "|".join(re.escape(w) for w in words) + r")(?![a-z0-9])")


HARD_RE = word_re(HARD + INCOMING)
SOFT_RE = word_re(SOFT)

DISTANT_RE = re.compile(r"(?<![a-z])(distant|distance|far|far away|faraway|far-off|far off|afar|from (a|the) distance|across (the|a) "
                        r"(valley|range|field|lake|bay|water)|heard from shore|from shore|from the shore|"
                        r"\d{3,}\s?(m|metres|meters|yards|yds|km)|\d+\s?(km|kilometres|kilometers|miles))(?![a-z])")
MEDIUM_RE = re.compile(r"(?<![a-z])(medium|mid[- ]distance|not close|some distance|echo|echoes|echoing|natural reverb|reverb|"
                       r"valley|range|\d{2}\s?(m|metres|meters|yards))(?![a-z])")
CLOSE_RE = re.compile(r"(?<![a-z])(close|close-up|closeup|close up|near|up close|onboard|on board|interior|inside|indoors|"
                      r"\d\s?(m|metres|meters))(?![a-z])")


def distance_of(text):
    """Perspective from the description only: distant, medium, close or unknown."""
    t = (text or "").lower()
    if DISTANT_RE.search(t):
        return "distant"
    if re.search(r"(?<![a-z])(indoor|indoors|inside|interior)(?![a-z])", t):
        return "close"
    if MEDIUM_RE.search(t):
        return "medium"
    if CLOSE_RE.search(t):
        return "close"
    return "unknown"

# row: (era, nation, family, freesound queries, commons queries). Row ids match the audition page (index.html WWROWS);
# DE6 is new. Each row starts with the search for the real German gun, then the stand-ins by calibre.
ROWS = {
    "DE4": ("ww2", "DE", "field-gun: leFH 18 10.5 cm, sFH 18 15 cm",
            ["user:YleArkisto haupitsi", "user:YleArkisto tykki", "user:YleArkisto kenttähaupitsi", "user:YleArkisto kenttätykki",
             "user:YleArkisto ammunta", "105 H 33", "150 H 40", "kenttähaupitsi", "haupitsi", "tykki laukaus",
             "105mm howitzer", "105 mm howitzer", "m101 howitzer", "m102 howitzer", "m119 howitzer", "155mm howitzer",
             "155 mm howitzer", "m114 howitzer", "m198 howitzer", "m777", "howitzer firing distant", "artillery firing distant",
             "artillery range distant", "howitzer", "user:YleArkisto cannon", "user:YleArkisto artillery", "user:YleArkisto howitzer",
             "user:YleArkisto tykistö", "user:YleArkisto field gun", "user:YleArkisto war", "howitzer distant", "artillery distant",
             "105mm", "155mm", "m119", "artillery range", "artillery practice"],
            ["leichte Feldhaubitze 18", "schwere Feldhaubitze 18", "10.5 cm leFH 18", "15 cm sFH 18", "105 H 33", "150 H 40",
             "haupitsi ammunta", "M101 howitzer firing", "M102 howitzer firing", "M119 howitzer firing", "M114 howitzer",
             "M198 howitzer firing", "M777 howitzer firing", "105mm howitzer live fire", "155mm howitzer live fire",
             "artillery live fire exercise", "howitzer fire mission", "M119A3", "M119 howitzer", "M102 howitzer", "105mm howitzer",
             "howitzer salute", "M101A1", "M198 howitzer", "M114 howitzer", "D-30 howitzer", "field artillery live fire",
             "artillery salute"]),
    "DE6": ("ww2", "DE", "tank-gun: 7.5 cm KwK 40, 8.8 cm KwK 36",
            ["tank gun firing", "tank gun distant", "tank firing distant", "tank cannon", "tank shot", "tank main gun",
             "75mm tank gun", "76mm tank gun", "90mm tank gun", "105mm tank gun", "sherman firing", "m4 sherman firing",
             "leopard 1 firing", "m60 tank firing", "t-55 firing", "centurion tank firing", "panssarivaunu",
             "user:YleArkisto panssarivaunu", "user:YleArkisto panssarintorjuntatykki", "anti tank gun firing", "panzer schuss",
             "kampfpanzer schiessen", "user:YleArkisto tank", "tank gun", "tank cannon distant", "tank firing range", "90mm",
             "105mm gun", "leopard tank", "stridsvagn", "pansarvärnskanon", "m60 patton", "tank shots", "tank fire", "panzer kanone",
             "75mm", "75 mm gun", "pack howitzer", "anti-tank gun", "salute battery"],
            ["tank gun firing", "Sherman tank firing", "M4 Sherman live fire", "Leopard 1 firing", "M60 Patton firing",
             "T-55 firing", "Centurion tank firing", "M1128 Mobile Gun System firing", "Stryker MGS live fire",
             "M10 Booker firing", "105mm tank gun", "90mm gun firing", "Kampfpanzer schießen", "tank live fire exercise",
             "Mobile Gun System", "M1128", "Leopard 1 tank", "Centauro", "M60 tank", "M48 Patton", "Sherman tank", "AMX-13",
             "Stingray light tank", "M8 Armored Gun System", "tank gunnery", "Bradley 25mm", "Rooikat", "Panzer", "Tankfest",
             "Fuji Firepower Review", "Type 74 tank", "Type 16 maneuver combat vehicle", "M41 Walker Bulldog", "M24 Chaffee",
             "Kanonenjagdpanzer", "Ikv 91", "Stridsvagn", "tank firing", "tank shooting", "live fire tank", "Leopard 1A5",
             "Centurion tank", "M60A3", "Wochenschau Panzer", "Tiger tank", "Panzer IV", "Sturmgeschütz", "M4 Sherman firing",
             "tank destroyer", "M10 tank destroyer", "M36 Jackson", "75mm tank gun", "tank gunnery 1944", "Armored Force", "M24 tank",
             "Jagdpanzer", "Leopard 1 firing", "Taistelunäytös Lippujuhlan päivä 2014", "Stug III", "Parola tank museum",
             "M116 howitzer", "75mm pack howitzer", "pack howitzer salute", "salute battery", "Presidential Salute Battery",
             "3-inch gun salute"]),
}

# archive.org full-text search returns mostly music and talk, so it is limited to the USC film
# sound-effects collection (CC0), whose item descriptions list every file name.
ARCHIVE_COLLECTION = "usc-sound-effect-archive"
# Items in that collection whose file names name weapons or armour. Each row lists files of these items
# whose name matches its pattern. Item listing came from the collection's advancedsearch on 2026-11-14.
ARCHIVE_GUN_ITEMS = ["Red_Library_Guns_Artillery", "Red_Library_Guns_Machine", "Red_Library_Guns_Misc", "GOLD_TAPE_33_Explosions_and_War",
                     "GOLD_TAPE_35_Gun_Shots", "SSE_Library_GUNS", "SSE_Library_AMBIENCE", "Red_Library_Ambience_1",
                     "Red_Library_Ambience_2", "Red_Library_Ambience_3", "SSE_Library_BOATS"]
ARCHIVE_VEHICLE_ITEMS = ["GOLD_TAPE_15_Tanks_Bulldozers", "SSE_Library_VEHICLES"]
USC_ITEMS = set(ARCHIVE_GUN_ITEMS + ARCHIVE_VEHICLE_ITEMS)
# The third pass scanned these items for DE4 and kept nothing; scanned again with the stand-in patterns.
ARCHIVE_ROWS = {
    "DE4": (ARCHIVE_GUN_ITEMS, r"howitzer|artillery|105|155|large gun|field gun"),
    "DE6": (ARCHIVE_GUN_ITEMS + ARCHIVE_VEHICLE_ITEMS, r"tank|75mm|76mm|90mm|anti.?tank|large gun"),
}
# archive.org free-text queries (advancedsearch), kept only where the item states an accepted licence URL.
IA_QUERIES = {
    "DE4": ["howitzer firing", "105mm howitzer", "155mm howitzer", "artillery live fire", "haupitsi"],
    "DE6": ["tank gun firing", "tank firing", "tank live fire", "90mm gun"],
}

CROSS_REFS = {}

USC_NOTE = ("USC Cinema / Sunset Editorial film sound-effects library (optical/35 mm mag transfers, likely 1940s-60s), "
            "original WAV from archive.org. Library card text from the freesound copy (craigsmith %s). Recording date and place unknown.")

# archive.org USC file -> the same clip on freesound (craigsmith), whose description carries the library card text.
ARCHIVE_DESC = {}

BG = "Netherlands Institute for Sound and Vision (Beeld en Geluid) effects archive via Commons; date not given."
YLE = "Finnish Broadcasting Company (Yle) sound-effects archive."

# (row, n, source, id, equipment, exact, distance or None to derive from text, best_span, note)
# best_span is None, or (start, end) in seconds: the part of the source that is cut out and kept.
# A source longer than CLIP_SECONDS must have one.
FILM = ("War Department Film Bulletin, 1943, US Army Signal Corps (archive.org EnemyWeapons, via Commons, CC0). "
        "A narrated training film: the sound track is the whole span, narration and all. Dave to find a firing span with "
        "no speech and give its times, so a later pass can cut it.")
DVIDS = "US government video, public domain, via DVIDS and Commons."
SCAN = ("Span chosen by a level scan (fetch_refs6.py scan): sharp onsets with quiet between them. Not heard; Dave to judge by ear.")
PICKS = [
    # DE4: field guns. No real leFH 18 or sFH 18 was found; every pick is a stand-in by calibre.
    ("DE4", 1, "commons", "File:152 mm howitzer D-20.webm", "Soviet 152 mm D-20 gun-howitzer, three shots, for the sFH 18 15 cm", False, "unknown",
     (44.5, 73.5), "Iraqi Security Forces fire on ISIS positions near the Iraqi-Syrian border, 15 Jun 2018. " + DVIDS + " The nearest "
     "calibre found to the sFH 18 (149 mm). Outgoing fire only, quiet between shots. " + SCAN),
    ("DE4", 2, "commons", "File:Croatian artillery units fire artillery.webm", "Soviet 122 mm D-30 howitzers, Croatian battery, two shots, for the "
     "leFH 18 and sFH 18", False, None, (15.0, 42.0), "Slunj, Croatia, 22 May 2021, exercise Defender Europe. " + DVIDS + " A 122 mm "
     "howitzer, between the leFH 18 and the sFH 18 in size. Two shots with long decays over a quiet range. " + SCAN),
    ("DE4", 3, "commons", "File:Artillery Battery Barrage • U.S.-ROK Marines Live-Fire.webm",
     "155 mm battery barrage, US M777A2 and ROK KH179 howitzers, for the sFH 18", False, "unknown", (167.0, 197.0),
     "Sanseori Range, South Korea, 15 Mar 2016, exercise Ssang Yong. US Marine Corps video, public domain. A battery firing about "
     "every five seconds: the nearest thing found to a German battery in action. Voices may be heard between shots. " + SCAN),
    ("DE4", 4, "commons", "File:French soldiers conduct a live fire mission with CAESAR howitzers (2018-03-05).webm",
     "155 mm CAESAR howitzers, French battery, for the sFH 18", False, None, (14.0, 34.0),
     "Grafenwoehr, Germany, 5 Mar 2018, exercise Dynamic Front. " + DVIDS + " A modern long 155 mm barrel on a truck: sharper than "
     "the sFH 18. Later in the video, 60 to 75 s, a steady mid-band sound suggests talk, so it is left out. " + SCAN),
    ("DE4", 5, "commons", "File:3-29 FAR live fire B-Roll.webm", "155 mm M109A6 Paladin firing, for the sFH 18", False, "unknown", (50.0, 80.0),
     "Adazi, Latvia, 26 Jul 2022, 3rd Battalion 29th Field Artillery. " + DVIDS + " B-roll, so natural sound. A self-propelled gun: "
     "its engine idles under the shots, and the shots are less clear in the level scan than in the other videos. " + SCAN),
    ("DE4", 6, "commons", "File:M777 in action in Afghanistan.ogv", "155 mm M777 howitzer, one shot, Afghanistan, for the sFH 18", False, "close",
     None, "Logar Province, Afghanistan, 21 Mar 2009, filmed by Jonathan Mallard (Flickr, CC BY 2.0). Camera near the gun. The shot is at "
     "about 22 s; a voice may call before it. The same footage is on Commons as 'M777 Light Towed Howitzer In operation.ogv' "
     "(CC BY-SA 3.0); this copy has the looser licence."),
    ("DE4", 7, "freesound", "757938", "155 mm M777 howitzer, one shot, Ukraine, for the sFH 18", False, None, None,
     "Recorded by tadaizm of a Ukrainian Armed Forces M777. Place and distance not given."),
    ("DE4", 8, "freesound", "67516", "Howitzer shots, type not named", False, None, None,
     "qubodup, made from US military video, public domain. Gun type and calibre not named."),
    # DE6: tank guns. No 7.5 cm KwK 40 or 8.8 cm KwK 36 was found; the nearest calibres found stand in.
    ("DE6", 1, "commons", "File:Artillery Salute George HW Bush.ogv", "US 3-inch (76.2 mm) M5 anti-tank gun, one salute shot, for the 7.5 cm KwK 40",
     False, None, None, "Joint Base Myer-Henderson Hall, Dec 2018, the Presidential Salute Battery (3rd US Infantry), whose guns are WW2 "
     "M5 3-inch anti-tank guns. US Army video, public domain. A high-velocity gun of the KwK 40's size and age, firing a blank salute "
     "charge. The Army Band was at the event; the level scan shows no music, but listen for it."),
    ("DE6", 2, "commons", "File:M48 Patton.webm", "90 mm M41 gun, M48 tank, one shot, 1952 US Army film, for the 8.8 cm KwK 36", False, None,
     (344.5, 352.0), "'Land Battleship: M48' (1952), US Army film, public domain. A 90 mm tank gun of the early 1950s, close in calibre "
     "and age to the 8.8 cm KwK 36. The film is narrated throughout; this 7.5 s span is the one loud low boom the level scan found, "
     "between two narrated lines, so narration may clip its ends. Sound track of Commons' 360p transcode, as the original is "
     "over the size limit. " + SCAN),
    ("DE6", 3, "commons", "File:U.S. Tanks Shoot for the First Time in Estonia During Live-Fire Demonstration.webm",
     "120 mm M1A2 Abrams tanks firing across a range, larger than the 8.8 cm KwK 36", False, "distant", (4.0, 31.5),
     "Estonia, 30 Apr 2016, 3rd Infantry Division, by SSG Cody Harding (US Army, YouTube, CC BY 3.0). Two shots, at about 26 and "
     "30 s, heard from the spectators' stand. A 120 mm smoothbore, louder and deeper than any German WW2 gun. Commons still "
     "marks this file 'License review needed (video)': check the licence holds before it ships."),
    ("DE6", 4, "freesound", "189344", "Tank shots on a training range, tank type not named", False, "unknown", (0.0, 30.0),
     "qubodup, from a US government video, public domain. Six clean shots with quiet between. The tank is not named; a modern US "
     "range makes the 120 mm M1 Abrams likely, larger than any German WW2 gun."),
    ("DE6", 5, "commons", "File:Merkava III Showoff.ogv", "120 mm Merkava III tank, one shot, close, larger than the 8.8 cm KwK 36", False, "close",
     (0.0, 9.5), "Israel, 2006, filmed by Matanya (CC BY 3.0). The main-gun shot at about 1.5 s; the cut ends before the machine gun "
     "and smoke grenades that follow. Close, so the observer switch matters here."),
]

# Clips already in an earlier pass, copied into this pass under the German row so they can be picked for the German kit.
# (row, n, earlier folder, earlier file, equipment, note). The copy is byte for byte; its credit is the earlier entry's.
CARRIED = [
    ("DE4", 9, "refs2", "US5-1-freesound486029-t.mp3", "US 105 mm howitzer firing twice, for the leFH 18 10.5 cm",
     "Same clip as refs2 US5-1 (USC film library via craigsmith). The US 105 mm M2 was the leFH 18's counterpart."),
    ("DE4", 10, "refs2", "W12-2-freesound486030-t.mp3", "US 155 mm howitzer firing several times, for the sFH 18 15 cm",
     "Same clip as refs2 W12-2 (USC film library via craigsmith). Shells burst downrange in the background, far from the observer."),
    ("DE4", 11, "refs3", "US5-3-freesound332934.mp3", "155 mm field gun, two shots with a long echo, Finland 1957, for the sFH 18 15 cm",
     "Same clip as refs3 US5-3 (YleArkisto, Rovajarvi range, 1957, Nagra tape). Yle's archive has no German gun by name."),
    ("DE6", 6, "refs2", "US4-1-freesound486031-t.mp3", "US 75 mm gun firing three times, for the 7.5 cm KwK 40",
     "Same clip as refs2 US4-1 (USC film library via craigsmith). The Sherman's 75 mm M3 was the KwK 40's opposite number."),
    ("DE6", 7, "refs2", "W10-1-freesound332935.mp3", "76 mm field gun, single shots, Finland 1958, for the 7.5 cm KwK 40",
     "Same clip as refs2 W10-1 (YleArkisto, Niinisalo, 1958, Nagra tape). A field gun of the KwK 40's calibre, not a tank gun."),
]
LICENCE_LINKS = {
    "CC0 1.0": "https://creativecommons.org/publicdomain/zero/1.0/",
    "CC BY 4.0": "https://creativecommons.org/licenses/by/4.0/",
    "CC BY 3.0": "https://creativecommons.org/licenses/by/3.0/",
}

# Commons originals over MAX_BYTES: the sound track is taken from Commons' own transcode of the same file.
TRANSCODE = {
    "File:M48 Patton.webm",
}
TRANSCODE_KEYS = ["480p.vp9.webm", "360p.vp9.webm", "360p.mpeg4.mov", "240p.vp9.webm"]

# Per-row notes for the README: what the search turned up when nothing was kept, or why picks are stand-ins.
# Rule words read and judged by hand: they are only in the uploader's tags and do not describe the recording.
TAGS_ONLY = {
}

SEARCH_NOTES = {
    "DE4": "No real German field gun. YleArkisto (Finnish Broadcasting Company) has four gun recordings on freesound: a 76 mm "
           "and a 155 mm field gun (already in refs2 W10-1 and refs3 US5-3), a Russian 305 mm Obukhov coast gun (1997) and a 1966 "
           "mix of front-line artillery (refs3 W10-2). None names a German gun, and none of 'haupitsi', 'kenttähaupitsi', '105 H 33' "
           "or '150 H 40' found anything. Commons has no leFH 18 or sFH 18 recording. Stand-ins by calibre: 122 mm and 152 mm "
           "Soviet howitzers and 155 mm modern ones from US government video, plus three earlier clips carried over. No M101, M102, "
           "M114 or M198 recording turned up beyond refs4 DE4-1 (the Trondheim M101 salute, still on this card from refs4).",
    "DE6": "No real German tank gun. The only real German WW2 vehicle found, the Finnish StuG III Ausf. G in the 2014 Flag Day "
           "reenactment at Lappeenranta (Commons, public domain, files 16 and 17), drives past without firing; its engine and "
           "tracks may suit row DE3. No 75 mm or 76 mm tank gun on freesound or Commons. Stand-ins: a WW2 3-inch (76.2 mm) M5 "
           "anti-tank gun firing a salute, one 90 mm shot from a 1952 film, three modern 120 mm recordings for the heavier "
           "sound, and two earlier clips carried over (the USC 75 mm gun and Yle's 76 mm field gun).",
}

# Looked at, downloaded or scanned, and left out. (row, source, id, reason)
DROPPED = [
    ("DE4", "commons", "File:National Guard Live Fires Hawkeye.webm",
     "105 mm M119 barrel on a truck. The level scan shows steady speech-band sound from 6 s to 120 s: an interview over the shots."),
    ("DE4", "commons", "File:M777 Light Towed Howitzer In operation.ogv", "The same footage as DE4-6, under CC BY-SA."),
    ("DE4", "commons", "File:Training with the Dutch and Lithuanian artillery (2020-10-06).webm", "PzH 2000; enough 155 mm already."),
    ("DE4", "commons", "File:Best In Show zLkUcAOJpr0.webm", "US Army feature video; music likely."),
    ("DE4", "commons", "File:A Day in the Life of a Cannon Crewmember WBaGD-yUvSU.webm", "US Army feature video; music likely."),
    ("DE4", "commons", "File:D-30 howitzer.webm", "Russian Ministry of Defence video; its videos often carry music. DE4-2 covers the D-30."),
    ("DE4", "archive", "gov.archives.arc.17914", "'Firing 155mm Howitzer', a 26-minute narrated training film; too long to scan for a clean span this pass."),
    ("DE6", "commons", "File:Brazilian M60A3 TTS Live fire.webm", "105 mm, but the 6 s track has no shot peak and is mid-band heavy, like intercom audio."),
    ("DE6", "commons", "File:Type 74 tanks vuren hun 10,5 cm-kanonnen af in dag 2 van de Schiet Oefeningen Fuji, -23 augustus 2012 a.webm",
     "105 mm L7. The track is steady wind rumble at -12 dBFS; no shot stands out."),
    ("DE6", "commons", "File:TR-85M1 - Romanian Tanks.ogv", "100 mm. A tank engine near the camera, then an interview from 115 s; no clear shot."),
    ("DE6", "commons", "File:M60 Tank - King of Armor (1966).webm", "105 mm. Narrated for all 28 minutes; no boom louder than the voice."),
    ("DE6", "commons", "File:US M60A1 Tank.webm", "105 mm. Narrated throughout."),
    ("DE6", "commons", "File:Taistelunäytös Lippujuhlan päivä 2014 16 Stug IIIG.webm", "Real StuG III G, but it does not fire; engine and crowd."),
    ("DE6", "commons", "File:Taistelunäytös Lippujuhlan päivä 2014 17 Stug IIIG.webm", "As above."),
    ("DE6", "commons", "File:Strong Europe Tank Challenge 2017 Poland.ogv", "Leopard 2A5, 120 mm; 454 MB, and 120 mm is covered by DE6-3 to DE6-5."),
    ("DE6", "freesound", "438508", "USC 37 mm anti-tank gun: a man speaks throughout (also skipped in refs4)."),
    ("DE6", "freesound", "127845", "'Tank fire Mixed': made from other sounds."),
]

def read_key():
    with open(os.path.expanduser("~/.config/freesound/api_key"), encoding="utf-8") as f:
        return f.read().strip()


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise urllib.error.HTTPError(req.full_url, code, "redirect refused: " + newurl, headers, fp)


FS_OPENER = urllib.request.build_opener(NoRedirect)


REFUSED = set()


def get_json(url, params, headers=None, opener=None):
    full = url + "?" + urllib.parse.urlencode(params)
    h = {"User-Agent": UA}
    h.update(headers or {})
    req = urllib.request.Request(full, headers=h)
    for attempt in range(3):
        try:
            with (opener or urllib.request.build_opener()).open(req, timeout=60) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            body = e.read(600).decode("utf-8", "replace")
            if e.code == 429 and "wikimedia" in url:
                if attempt < 2:
                    time.sleep(90)
                    continue
                print("commons keeps refusing (429); skipping it for the rest of this run")
                REFUSED.add("commons")
                return {}
            if (e.code >= 500 or e.code == 429) and attempt < 2:
                time.sleep(15 * (attempt + 1))
                continue
            sys.exit("HTTP %s on %s\n%s" % (e.code, url, body))
        except (urllib.error.URLError, TimeoutError) as e:
            if attempt == 2:
                sys.exit("network failure on %s: %s" % (url, e))
            time.sleep(5)


def clean(s):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html.unescape(s or ""))).strip()


def licence_of(url, short=""):
    """Return (short name, url) for an accepted licence, else None."""
    url = (url or "").strip()
    short = clean(short)
    if re.search(r"(?<![a-z])(nc|nd)(?![a-z])|sampling|gfdl|fair use", (url + " " + short).lower()):
        return None
    for rx, name in LICENCE_URLS:
        m = rx.match(url)
        if m:
            return ((name % m.group(1)) if "%s" in name else name, url)
    if not url and PD_SHORT.match(short):
        return (short, "")
    return None


def flags(text):
    t = text.lower()
    return sorted(set(HARD_RE.findall(t))), sorted(set(SOFT_RE.findall(t)))


def cand(source, cid, title, author, lic, duration, page, download, text, size=None):
    hard, soft = flags(title + " " + text)
    return {"source": source, "id": str(cid), "title": title, "author": author, "licence": lic[0], "licence_url": lic[1],
            "duration": duration, "page": page, "download": download, "text": text, "hard": hard, "soft": soft, "size": size}


def fs_to_cand(s):
    lic = licence_of(s.get("license"))
    if not lic:
        return None
    text = " ".join(s.get("tags") or []) + " || " + clean(s.get("description"))
    return cand("freesound", s["id"], s["name"], s["username"], lic, s.get("duration"),
                "https://freesound.org/s/%s/" % s["id"], s["previews"]["preview-hq-mp3"], text)


def fs_search(q, key):
    flt = 'duration:[1 TO %d] license:("Creative Commons 0" OR "Attribution")' % MAX_SECONDS
    m = re.match(r"user:(\S+)\s*(.*)", q)
    if m:
        flt += " username:" + m.group(1)
        q = m.group(2)
    data = get_json(FS_API + "/search/text/", {"query": q, "filter": flt, "fields": FS_FIELDS, "page_size": 50, "sort": "score"},
                    {"Authorization": "Token " + key}, FS_OPENER)
    time.sleep(1.1)
    return [c for c in (fs_to_cand(s) for s in data.get("results", [])) if c]


def fs_one(sid, key):
    s = get_json(FS_API + "/sounds/%s/" % sid, {"fields": FS_FIELDS}, {"Authorization": "Token " + key}, FS_OPENER)
    time.sleep(1.1)
    return fs_to_cand(s)


def commons_info(titles):
    out = []
    if "commons" in REFUSED:
        return out
    for i in range(0, len(titles), 40):
        data = get_json(COMMONS_API, {"action": "query", "format": "json", "formatversion": "2", "titles": "|".join(titles[i:i + 40]),
                                      "prop": "imageinfo", "iiprop": "url|extmetadata|size|mime"})
        time.sleep(4.0)
        for p in data.get("query", {}).get("pages", []):
            ii = (p.get("imageinfo") or [None])[0]
            mime = ii.get("mime", "") if ii else ""
            if not (mime.startswith("audio/") or mime.startswith("video/") or mime == "application/ogg"):
                continue
            if (ii.get("duration") or 0) > MAX_SOURCE_SECONDS:
                continue
            em = ii.get("extmetadata") or {}
            v = lambda k: (em.get(k) or {}).get("value", "")
            lic = licence_of(v("LicenseUrl"), v("LicenseShortName"))
            if not lic:
                continue
            if not lic[1]:
                lic = (lic[0], ii.get("descriptionurl", ""))
            text = clean(v("ImageDescription")) + " || cats: " + clean(v("Categories")) + " || credit: " + clean(v("Credit")) \
                + " || date: " + clean(v("DateTimeOriginal")) + " || media: " + mime
            if re.search(r"pronunciation|lingua libre|spoken wikipedia|wiktionary|wikiwoordenboek", text + p["title"], re.I):
                continue
            out.append(cand("commons", p["title"], p["title"], clean(v("Artist")), lic, ii.get("duration"),
                            ii.get("descriptionurl"), ii.get("url"), text, ii.get("size")))
    return out


def commons_search(q):
    if "commons" in REFUSED:
        return []
    data = get_json(COMMONS_API, {"action": "query", "format": "json", "formatversion": "2", "list": "search", "srnamespace": "6",
                                  "srsearch": q + " filetype:audio|video", "srlimit": "40"})
    time.sleep(4.0)
    titles = [r["title"] for r in data.get("query", {}).get("search", [])]
    return commons_info(titles) if titles else []


def archive_item(identifier, video=False):
    """Candidates for every audio original in one archive.org item whose metadata carries an accepted licence URL."""
    meta = get_json("https://archive.org/metadata/" + urllib.parse.quote(identifier), {})
    time.sleep(1.0)
    if not meta.get("files"):
        if video:
            return []
        sys.exit("archive.org returned no file list for " + identifier)
    md = meta.get("metadata") or {}
    lic = licence_of(md.get("licenseurl") if isinstance(md.get("licenseurl"), str) else "")
    if not lic:
        return []
    text = "collection: " + str(md.get("collection")) + " || uploader: " + str(md.get("uploader")) \
        + " || " + clean(str(md.get("description")))[:1500]
    out = []
    for f in meta.get("files", []):
        if f.get("source") != "original" or not re.search(r"\.(mp3|wav|flac|ogg|m4a|aiff?" + ("|mp4|ogv|webm|mpe?g" if video else "") + r")$", f.get("name", ""), re.I):
            continue
        try:
            dur = float(f.get("length")) if ":" not in str(f.get("length")) else None
        except (TypeError, ValueError):
            dur = None
        out.append(cand("archive", identifier + "/" + f["name"], clean(str(md.get("title"))) + " / " + f["name"],
                        clean(str(md.get("creator"))), lic, dur, "https://archive.org/details/" + identifier,
                        "https://archive.org/download/%s/%s" % (urllib.parse.quote(identifier), urllib.parse.quote(f["name"])),
                        text, int(f["size"]) if str(f.get("size", "")).isdigit() else None))
    return out


ARCHIVE_CACHE = {}


def ia_search(q):
    """archive.org items matching q that state a licence URL; each item's audio originals as candidates."""
    data = get_json("https://archive.org/advancedsearch.php", {
        "q": "(%s) AND mediatype:(audio OR movies) AND licenseurl:*" % q, "fl[]": "identifier", "rows": "15", "output": "json"})
    time.sleep(1.0)
    out = []
    for d in data.get("response", {}).get("docs", []):
        ident = d["identifier"]
        if ident not in ARCHIVE_CACHE:
            ARCHIVE_CACHE[ident] = archive_item(ident, video=True)
        out += ARCHIVE_CACHE[ident]
    return out


def archive_row(row):
    items, pattern = ARCHIVE_ROWS.get(row, ([], None))
    out = []
    for ident in items:
        if ident not in ARCHIVE_CACHE:
            ARCHIVE_CACHE[ident] = archive_item(ident)
        out += [c for c in ARCHIVE_CACHE[ident] if re.search(pattern, c["id"].split("/", 1)[1], re.I)]
    return out


def entry_key(e):
    """source:id of a manifest entry from refs2/ to refs6/, read from its page URL."""
    m = re.search(r"freesound\.org/s/(\d+)/", e["page"])
    if m:
        return "freesound:" + m.group(1)
    m = re.search(r"commons\.wikimedia\.org/wiki/(File:.+)$", e["page"])
    if m:
        return "commons:" + urllib.parse.unquote(m.group(1)).replace("_", " ")
    return "archive:" + e["title"]


def prior_ids():
    """Keys (source:id) already downloaded in an earlier pass."""
    keys = set()
    with open(PRIOR_MANIFEST, encoding="utf-8") as f:
        keys |= {"freesound:%s" % e["freesound_id"] for e in json.load(f)}
    for path in (PRIOR_MANIFEST2, PRIOR_MANIFEST3, PRIOR_MANIFEST4, PRIOR_MANIFEST5):
        with open(path, encoding="utf-8") as f:
            m = json.load(f)
        keys |= {entry_key(e) for e in (m["files"] if isinstance(m, dict) else m)}
    return keys


def line(c):
    mark = "R" if c["hard"] else " "
    dur = "%.0fs" % c["duration"] if c.get("duration") else "?s"
    return "%s %s:%s | %s | %s | %s | by %s%s%s | %s" % (
        mark, c["source"][:2], c["id"], c["licence"], dur, c["title"][:70], (c["author"] or "")[:18],
        (" | HARD " + ",".join(c["hard"])) if c["hard"] else "", (" | soft " + ",".join(c["soft"])) if c["soft"] else "",
        c["text"][:170])


def cmd_search(only):
    key = read_key()
    skip = prior_ids()
    try:
        with open(CANDIDATES, encoding="utf-8") as f:
            out = json.load(f)
    except FileNotFoundError:
        out = {}
    for row, (era, nation, family, fsq, cq) in ROWS.items():
        aq = [row] if row in ARCHIVE_ROWS else []
        iq = IA_QUERIES.get(row, [])
        if only and row not in only:
            continue
        found = {}
        n = {"freesound": 0, "commons": 0, "archive": 0, "ia": 0}
        for src, queries, fn in (("freesound", fsq, lambda q: fs_search(q, key)), ("commons", cq, commons_search), ("archive", aq, archive_row), ("ia", iq, ia_search)):
            for q in queries:
                for c in fn(q):
                    k = c["source"] + ":" + c["id"]
                    if k in skip:
                        continue
                    if k not in found:
                        c["queries"] = [q]
                        found[k] = c
                        n[src] += 1
                    else:
                        found[k]["queries"].append(q)
        out[row] = list(found.values())
        clean_n = sum(1 for c in found.values() if not c["hard"])
        print("%-4s freesound=%d commons=%d archive=%d ia=%d passing_content=%d" % (row, n["freesound"], n["commons"], n["archive"], n["ia"], clean_n))
        with open(CANDIDATES, "w", encoding="utf-8") as f:
            json.dump(out, f, indent=1)


def cmd_show(row, pattern=None, show_all=False):
    with open(CANDIDATES, encoding="utf-8") as f:
        cands = json.load(f)[row]
    shown = [c for c in cands if (show_all or not c["hard"]) and (not pattern or re.search(pattern, c["title"] + " " + c["text"], re.I))]
    print("%s: %d cached, %d shown" % (row, len(cands), len(shown)))
    for c in shown:
        print(line(c))


def lookup(source, cid, key=None):
    if source == "freesound":
        return fs_one(cid, key or read_key())
    if source == "commons":
        r = commons_info([cid])
        return r[0] if r else None
    if source == "archive":
        identifier, name = cid.split("/", 1)
        if identifier not in ARCHIVE_CACHE:
            ARCHIVE_CACHE[identifier] = archive_item(identifier, video=identifier not in USC_ITEMS)
        for c in ARCHIVE_CACHE[identifier]:
            if c["id"] == cid:
                return c
    return None


def download(url, dest):
    p = urllib.parse.urlparse(url)
    host = p.hostname or ""
    if p.scheme != "https" or not any(host == h or host.endswith("." + h) for h in DOWNLOAD_HOSTS):
        sys.exit("refusing download host: %s" % host)
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=300) as r:
                final = urllib.parse.urlparse(r.geturl()).hostname or ""
                if not any(final == h or final.endswith("." + h) for h in DOWNLOAD_HOSTS):
                    sys.exit("redirected to refused host: %s" % final)
                data = r.read(MAX_BYTES + 1)
            break
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            if attempt == 3:
                sys.exit("download failed %s: %s" % (url, e))
            time.sleep(10 * (attempt + 1))
    if not data or len(data) > MAX_BYTES:
        sys.exit("empty or too large: %s" % url)
    with open(dest, "wb") as f:
        f.write(data)


def fetch_original(cid, c, orig):
    if cid not in TRANSCODE:
        download(c["download"], orig)
        return
    data = get_json(COMMONS_API, {"action": "query", "format": "json", "formatversion": "2", "titles": cid, "prop": "videoinfo",
                                  "viprop": "derivatives"})
    derivs = {d.get("transcodekey"): d["src"] for p in data.get("query", {}).get("pages", []) for d in (p.get("videoinfo") or [{}])[0].get("derivatives", [])}
    for key in TRANSCODE_KEYS:
        if key in derivs:
            download(derivs[key], orig)
            return
    sys.exit("no Commons transcode found for " + cid)


def orig_path(row, source, cid, c):
    ext = ".transcode" if cid in TRANSCODE else (os.path.splitext(urllib.parse.urlparse(c["download"]).path)[1].lower() or ".bin")
    return os.path.join(ORIG, "%s-%s%s" % (row, slug(source, cid), ext))


def cmd_pull():
    """Download the originals of PICKS into orig/, with no cutting, so spans can be chosen."""
    key = read_key()
    os.makedirs(ORIG, exist_ok=True)
    for row, n, source, cid, *_ in PICKS:
        c = lookup(source, cid, key)
        if not c:
            sys.exit("licence not accepted or not found: %s %s" % (source, cid))
        orig = orig_path(row, source, cid, c)
        if not (os.path.exists(orig) and os.path.getsize(orig) > 0):
            fetch_original(cid, c, orig)
            time.sleep(1.0)
        print("%s-%d %.1fs %s" % (row, n, probe(orig)["duration"], os.path.basename(orig)))


def cmd_scan(path, top=8, span=CLIP_SECONDS):
    """Level scan of one file: sharp onsets (a jump of 15 dB or more over the second before, in 50 ms windows),
    and the spans of `span` seconds with the most of them. It finds gun shots by level only; it cannot tell
    a shot from a door slam or hear speech."""
    import array
    rate, win = 8000, 400
    r = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", path, "-vn", "-map", "0:a:0", "-ac", "1", "-ar", str(rate),
                        "-f", "s16le", "-"], capture_output=True, timeout=600)
    a = array.array("h", r.stdout)
    rms = []
    for i in range(0, len(a) - win, win):
        seg = a[i:i + win]
        rms.append((sum(x * x for x in seg) / win) ** 0.5 + 1.0)
    import math
    db = [20 * math.log10(x / 32768) for x in rms]
    onsets = []
    for i in range(20, len(db)):
        before = sorted(db[i - 20:i])[10]
        if db[i] - before >= 15 and db[i] > -40 and (not onsets or i * 0.05 - onsets[-1][0] > 0.8):
            onsets.append((i * 0.05, db[i], db[i] - before))
    print("%s: %.1f s, %d onsets" % (os.path.basename(path), len(db) * 0.05, len(onsets)))
    for t, lvl, jump in onsets:
        print("  %7.2f s  %5.1f dBFS  +%4.1f dB" % (t, lvl, jump))
    best = []
    for t0, *_ in onsets:
        start = max(0.0, t0 - 1.5)
        inside = [o for o in onsets if start <= o[0] < start + span - 3]
        best.append((len(inside), sum(o[2] for o in inside), start))
    best.sort(reverse=True)
    seen = []
    for k, score, start in best:
        if all(abs(start - s0) >= span for s0 in seen):
            seen.append(start)
            print("  span %.1f-%.1f: %d onsets" % (start, start + span, k))
        if len(seen) >= top:
            break


def probe(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=format_name,duration:stream=codec_name,codec_type",
                        "-of", "json", path], capture_output=True, text=True, timeout=60)
    if r.returncode != 0:
        return None
    j = json.loads(r.stdout)
    audio = [s for s in j.get("streams", []) if s.get("codec_type") == "audio"]
    return {"format": j.get("format", {}).get("format_name"), "codec": audio[0]["codec_name"] if audio else None,
            "duration": float(j.get("format", {}).get("duration") or 0)}


def slug(source, cid):
    if source == "freesound":
        return cid
    base = cid.split("/")[-1] if source == "archive" else re.sub(r"^File:", "", cid)
    base = re.sub(r"\.[A-Za-z0-9]{2,4}$", "", base)
    return re.sub(r"[^a-z0-9]+", "-", base.lower()).strip("-")[:40]


DISTANCE_RANK = {"distant": 0, "medium": 1, "unknown": 2, "close": 3}


def cmd_fetch():
    key = read_key()
    os.makedirs(ORIG, exist_ok=True)
    skip = prior_ids()
    entries, sources, licence_urls = [], {}, {}
    for row, n, source, cid, equipment, exact, distance, best_span, note in PICKS:
        era, nation, family = ROWS[row][:3]
        if source + ":" + cid in skip:
            sys.exit("already downloaded in an earlier pass: %s %s" % (source, cid))
        c = lookup(source, cid, key)
        if not c:
            sys.exit("licence not accepted or not found: %s %s" % (source, cid))
        if source == "archive" and cid.split("/", 1)[0] in USC_ITEMS:
            # archive.org file names are terse; the same USC clip on freesound (craigsmith) carries the library card text.
            mirror = ARCHIVE_DESC.get(cid)
            if not mirror:
                sys.exit("archive pick has no freesound description mirror: " + cid)
            if "freesound:" + mirror in skip:
                sys.exit("archive pick is the same clip as freesound %s, already downloaded" % mirror)
            m = lookup("freesound", mirror, key)
            stem = os.path.splitext(cid.split("/")[-1])[0].replace("_CS_USC", "").lower()
            if not m or not (m["title"].lower().startswith(stem[:12]) or stem[:12] in m["title"].lower()
                             or re.sub(r"^[a-z]+_", "", stem.split("/")[-1])[:20] in m["title"].lower()):
                sys.exit("mirror %s does not match %s (%s)" % (mirror, cid, m and m["title"]))
            c["text"] += " || freesound mirror %s: %s || %s" % (mirror, m["title"], m["text"])
            c["hard"], c["soft"] = flags(c["title"] + " " + c["text"])
        hard = [w for w in c["hard"] if w not in TAGS_ONLY.get((source, cid), ())]
        if hard:
            sys.exit("content or incoming rule words in %s %s: %s" % (source, cid, hard))
        if c.get("duration") and c["duration"] > CLIP_SECONDS + 1 and not best_span:
            sys.exit("longer than %d s and no span to cut: %s %s" % (CLIP_SECONDS, source, cid))
        distance = distance or distance_of(c["title"] + " " + c["text"])
        name = "%s-%d-%s%s.mp3" % (row, n, source, slug(source, cid))
        orig = orig_path(row, source, cid, c)
        if not (os.path.exists(orig) and os.path.getsize(orig) > 0):
            fetch_original(cid, c, orig)
            time.sleep(1.0)
        dest = os.path.join(REFS, name)
        cut = ["-ss", "%.2f" % best_span[0], "-to", "%.2f" % best_span[1]] if best_span else []
        r = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", orig] + cut + ["-vn", "-map", "0:a:0", "-map_metadata", "-1",
                            "-c:a", "libmp3lame", "-q:a", "2", dest], capture_output=True, text=True, timeout=300)
        if r.returncode != 0:
            sys.exit("ffmpeg failed on %s: %s" % (orig, r.stderr[-300:]))
        pr = probe(dest)
        if pr["duration"] > CLIP_SECONDS + 1:
            sys.exit("converted file longer than %d s: %s" % (CLIP_SECONDS, name))
        if best_span:
            note += " Cut here: %.2f to %.2f s of the original." % tuple(best_span)
        if c["download"].lower().endswith((".webm", ".ogv", ".mp4", ".mpg", ".mpeg")):
            note += " Sound track of a video."
        entries.append({
            "row": row, "era": era, "nation": nation, "family": family, "equipment": equipment, "exact": exact,
            "page": c["page"], "title": c["title"], "author": c["author"], "licence": c["licence"],
            "duration_s": round(pr["duration"], 2), "file": name, "note": note, "distance": distance,
        })
        licence_urls[name] = c["licence_url"]
        sources[name] = c["title"] + " || " + c["text"]
        print("ok %s %.1fs %s %s" % (name, pr["duration"], c["licence"], distance))
    for row, n, d, fname, equipment, note in CARRIED:
        era, nation, family = ROWS[row][:3]
        with open(os.path.join(HERE, d, "manifest.json"), encoding="utf-8") as f:
            m = json.load(f)
        prior = [e for e in (m["files"] if isinstance(m, dict) else m) if e["file"] == fname]
        if len(prior) != 1:
            sys.exit("carried clip not in %s/manifest.json: %s" % (d, fname))
        e0 = prior[0]
        name = "%s-%d-from-%s-%s" % (row, n, d, fname)
        shutil.copyfile(os.path.join(HERE, d, fname), os.path.join(REFS, name))
        entries.append({
            "row": row, "era": era, "nation": nation, "family": family, "equipment": equipment, "exact": False,
            "page": e0["page"], "title": e0["title"], "author": e0["author"], "licence": e0["licence"],
            "duration_s": round(probe(os.path.join(REFS, name))["duration"], 2), "file": name,
            "note": "Carried over. " + note, "distance": e0.get("distance") if e0.get("distance") in DISTANCE_RANK else "unknown",
            "carried_from": d + "/" + fname,
        })
        licence_urls[name] = LICENCE_LINKS[e0["licence"]]
        sources[name] = "carried from %s/%s || %s" % (d, fname, e0.get("note", ""))
        print("ok %s (carried)" % name)
    with open(os.path.join(REFS, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(entries, f, indent=2, ensure_ascii=False)
        f.write("\n")
    with open(SOURCES, "w", encoding="utf-8") as f:
        json.dump(sources, f, indent=1, ensure_ascii=False)
        f.write("\n")
    write_readme(entries, licence_urls)
    cmd_verify()


def write_readme(entries, licence_urls):
    cell = lambda s: str(s).replace("|", "/")
    entries = sorted(entries, key=lambda e: (list(ROWS).index(e["row"]), "carried_from" in e, DISTANCE_RANK[e["distance"]], e["file"]))
    lines = [
        "# Audition recordings, sixth pass: German WW2 field guns and tank guns",
        "",
        "`npm run audit:sound` shows the ww2 German field guns and tank guns silent (0 of 6 takes) in Sidi Bou Zid, Kasserine,",
        "Omaha Beach, Sainte-Mere-Eglise, Arnhem and Bastogne. Passes 3 and 4 found no recording of a German WW2 gun. This pass",
        "ran one more search for one, found none, and collected stand-ins by calibre for two rows:",
        "",
        "- `DE4`, field guns: the 10.5 cm leFH 18 and the 15 cm sFH 18. Stand-ins: 105 mm to 155 mm howitzers.",
        "- `DE6` (new), tank guns: the 7.5 cm KwK 40 and the 8.8 cm KwK 36. Stand-ins: 75 mm to 90 mm guns, and 120 mm for weight.",
        "",
        "Every clip here is a stand-in. Nobody has listened to them yet. They were chosen from titles, descriptions and a level",
        "scan, which finds sharp onsets and steady speech-band sound but cannot hear. Dave to judge each by ear.",
        "",
        "A clip from a video is its sound track, cut to the span in its note and converted to MP3 (libmp3lame -q:a 2). No new clip",
        "is longer than 30 s. Freesound files are HQ MP3 previews re-encoded. Originals as downloaded stay in `orig/`, which git",
        "ignores. `distance` comes from the description (distant, medium, close, unknown), or is set by hand where the",
        "description's words name a place ('range', 'valley') rather than a distance; it is not a measurement. Anything",
        "describing incoming fire was rejected in code.",
        "",
        "Clips marked *Carried over* are byte-for-byte copies of earlier picks, filed under the German row so they can be",
        "picked for the German kit. Their credit is the earlier entry's, and they keep their earlier length (up to 37 s). `refs4/DE4-1-commonssalutt-festningen.mp3` (an M101",
        "105 mm salute) is already a DE4 clip, so the page shows it on the same card without a copy.",
        "",
        "| File | Row | Distance | What it is | Stand-in | Licence | Seconds | Author | Source | Notes |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for e in entries:
        lic = "[%s](%s)" % (e["licence"], licence_urls[e["file"]])
        lines.append("| %s | %s | %s | %s | %s | %s | %.1f | %s | %s | %s |" % (
            e["file"], e["row"], e["distance"], cell(e["equipment"]), "no" if e["exact"] else "yes", lic, e["duration_s"],
            cell(e["author"]), e["page"], cell(e["note"])))
    lines += ["", "## Searched, per row", "",
              "Every row ran the freesound and Commons (audio and video) queries below, the archive.org full-text queries (items",
              "that state a licence only), and a scan of the USC film sound-effects items on archive.org by file name.", ""]
    for row, (era, nation, family, fsq, cq) in ROWS.items():
        got = sum(1 for e in entries if e["row"] == row and "carried_from" not in e)
        carried = sum(1 for e in entries if e["row"] == row and "carried_from" in e)
        lines.append("### %s (%s %s %s): %d new, %d carried over" % (row, era, nation, family, got, carried))
        lines.append("")
        if row in SEARCH_NOTES:
            lines.append(SEARCH_NOTES[row])
            lines.append("")
        lines.append("- freesound: " + "; ".join(fsq))
        lines.append("- Commons: " + "; ".join(cq))
        if row in IA_QUERIES:
            lines.append("- archive.org: " + "; ".join(IA_QUERIES[row]))
        if row in ARCHIVE_ROWS:
            lines.append("- archive.org USC items, file-name pattern: `%s`" % ARCHIVE_ROWS[row][1])
        lines.append("")
        dropped = [d for d in DROPPED if d[0] == row]
        if dropped:
            lines.append("Looked at and left out:")
            lines.append("")
            for _, src, cid, why in dropped:
                lines.append("- %s `%s`: %s" % (src, cid, why))
            lines.append("")
    with open(os.path.join(REFS, "README.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def cmd_verify():
    with open(os.path.join(REFS, "manifest.json"), encoding="utf-8") as f:
        entries = json.load(f)
    with open(SOURCES, encoding="utf-8") as f:
        sources = json.load(f)
    skip = prior_ids()
    bad = 0
    for e in entries:
        path = os.path.join(REFS, e["file"])
        pr = probe(path) if os.path.exists(path) and os.path.getsize(path) > 0 else None
        lic = re.match(r"^(CC0 1\.0|Public domain|CC BY \d\.\d|CC BY-SA \d\.\d)$", e["licence"])
        hard, _ = flags(e["title"] + " " + e["equipment"] + " " + sources.get(e["file"], ""))
        k = entry_key(e).split(":", 1)
        hard = [w for w in hard if w not in TAGS_ONLY.get((k[0], k[1]), ())]
        carried = e.get("carried_from")
        if carried:
            src = os.path.join(HERE, carried)
            dup = not (os.path.exists(src) and open(src, "rb").read() == open(path, "rb").read())
        else:
            dup = entry_key(e) in skip
        ok = bool(pr and pr["codec"] == "mp3" and "mp3" in pr["format"] and abs(pr["duration"] - e["duration_s"]) < 0.05
                  and lic and not hard and e["file"] in sources and not dup
                  and e["distance"] in DISTANCE_RANK and (e["duration_s"] <= CLIP_SECONDS + 1 or bool(carried)))
        if not ok:
            bad += 1
            print("FAIL", e["file"], pr, bool(lic), hard, "dup" if dup else "")
    key = read_key()
    leaked = []
    for root, _, files in os.walk(HERE):
        for fn in files:
            p = os.path.join(root, fn)
            if os.path.getsize(p) < 5 * 1024 * 1024 and not p.endswith((".mp3", ".png", ".wav")):
                with open(p, "rb") as f:
                    if key.encode() in f.read():
                        leaked.append(p)
    counts = {}
    for e in entries:
        counts[e["row"]] = counts.get(e["row"], 0) + 1
    print("verify: %d files, %d failures, key found in %d files, counts=%s" % (len(entries), bad, len(leaked), json.dumps(counts)))
    for p in leaked:
        print("KEY LEAK", p)
    if bad or leaked:
        sys.exit(1)


if __name__ == "__main__":
    a = sys.argv[1:]
    cmd = a[0] if a else ""
    if cmd == "search":
        cmd_search(a[1:])
    elif cmd == "q":
        fn = {"fs": lambda q: fs_search(q, read_key()), "commons": commons_search, "archive": archive_row, "ia": ia_search}[a[1]]
        for c in fn(a[2]):
            if len(a) > 3 or not c["hard"]:
                print(line(c))
    elif cmd == "show":
        cmd_show(a[1], a[2] if len(a) > 2 and a[2] != "all" else None, a[-1] == "all")
    elif cmd == "info":
        print(json.dumps(lookup(a[1], a[2]), indent=1, ensure_ascii=False))
    elif cmd == "brief":
        key = read_key()
        for cid in a[2:]:
            c = lookup(a[1], cid, key)
            print("%s | %s | %ss | %s | %s | HARD %s soft %s\n   %s" % (cid, c["licence"], c["duration"], c["title"], c["author"],
                                                                     c["hard"], c["soft"], c["text"][:700]) if c else cid + " REJECTED")
    elif cmd == "pull":
        cmd_pull()
    elif cmd == "scan":
        for path in a[1:]:
            cmd_scan(path)
    elif cmd == "fetch":
        cmd_fetch()
    elif cmd == "verify":
        cmd_verify()
    else:
        sys.exit(__doc__)
