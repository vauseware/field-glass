#!/usr/bin/env python3
"""Find and fetch freely licensed recordings for the thinnest sound pools: eighth pass.

`npm run audit:sound` on 2026-12-06 shows 17 pools with only 1 or 2 takes (issue #249). This pass searches each one: the
gallop (HV), French small arms (W13, W7), French tank guns (W15), the far rumble of guns (RU), US and British field guns
(US5, UK3), the Ju 87 (A2), US naval guns (US7) and the shell bursts of a naval salvo (NS), US small arms (US1, US2), the
Wildcat and Hellcat (A6), and the transports and glider tugs (A1, A4, A12). Labelled stand-ins are fine (Dave, 2026-12-05).
Every clip is levelled as in pass 7 (see LEVEL_LUFS).

  python3 -I fetch_refs8.py search [row ...]        run every query in ROWS, cache to candidates8.json
  python3 -I fetch_refs8.py q <fs|commons|archive|ia> "<query>"   one ad-hoc query, printed, not cached
  python3 -I fetch_refs8.py show <row> [regex] [all]  print cached candidates for a row
  python3 -I fetch_refs8.py info <source> <id>      print full text of one candidate
  python3 -I fetch_refs8.py brief <source> <id> ... one line per candidate
  python3 -I fetch_refs8.py pull [row ...]          download the originals of PICKS into refs8/orig/, uncut
  python3 -I fetch_refs8.py scan <file> ...         level scan: sharp onsets, and the 30 s spans with the most
  python3 -I fetch_refs8.py fetch                   download PICKS into refs8/, cut, level, convert, write manifest
  python3 -I fetch_refs8.py verify                  re-check refs8/ against its manifest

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
REFS = os.path.join(HERE, "refs8")
ORIG = os.path.join(REFS, "orig")
CANDIDATES = os.path.join(HERE, "candidates8.json")
PRIOR_MANIFEST = os.path.join(HERE, "refs", "manifest.json")
PRIOR_MANIFEST2 = os.path.join(HERE, "refs2", "manifest.json")
PRIOR_MANIFEST3 = os.path.join(HERE, "refs3", "manifest.json")
PRIOR_MANIFEST4 = os.path.join(HERE, "refs4", "manifest.json")
PRIOR_MANIFEST5 = os.path.join(HERE, "refs5", "manifest.json")
PRIOR_MANIFEST6 = os.path.join(HERE, "refs6", "manifest.json")
PRIOR_MANIFEST7 = os.path.join(HERE, "refs7", "manifest.json")
SOURCES = os.path.join(REFS, "sources.json")
UA = "sound-ref-fetch/0.8"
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
    "aigenerated", "ai-generated", "ai generated", "stableaudio", "stable audio", "elevenlabs", "generative", "text to audio", "text-to-audio",
    "deaths", "dead", "kill", "killed", "killing", "screamed", "yelling", "shout", "shouts", "pa", "narrator", "narration",
    "created from", "created by", "mixed together", "mixed in", "slowed", "pitch shifted", "pitched down", "amplified using",
    "distress", "distressed", "panic", "panicked", "processed in", "with enough effects", "funny noises", "reverb added", "added reverb", "chatter", "commands", "command voices",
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
        "voices", "speech", "processed", "mixed", "edited", "newsreel", "museum", "replica",
        "neigh", "neighs", "neighing", "whinny", "whinnies", "snort", "traffic", "car", "cars", "highway", "jet", "jets", "talk", "voice", "music"]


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

# row: (era, nation, family, freesound queries, commons queries). Row ids match the audition page (index.html WWROWS).
# New rows this pass: W15 (French tank guns), RU (far rumble), NS (naval shell bursts), A12 (RAF Dakotas). The rest add
# takes to existing rows.
WW2, WW1 = "ww2", "great-war"
ROWS = {
    "HV": ("common", "", "hooves: many horses at the gallop, cavalry charge, heard from a distance",
           ["horses galloping", "galloping horses", "horse gallop", "herd galloping", "horses running", "cavalry", "cavalry charge",
            "horse herd", "stampede", "horses stampede", "horse race", "racecourse", "horse racing", "galloping", "hoofbeats",
            "hooves", "polo", "steeplechase", "rodeo horses", "wild horses running", "mounted police horses"],
           ["cavalry charge", "horses galloping", "horse race", "Household Cavalry", "stampede", "Garde républicaine"]),
    "W13": (WW1, "FR", "volley: Lebel and Berthier rifles, massed or distant fire",
            ["lebel", "berthier", "french rifle", "fusil", "fusillade", "rifle volley", "volley fire", "rifle salute",
             "rifles distant", "gunfire distant", "shooting range distant", "rifle range", "gunshots distant", "firing squad",
             "honor guard volley", "21 gun salute", "rifle shots echo", "hunting shots distant", "battue", "tir"],
            ["Lebel rifle firing", "salve d'honneur", "rifle volley salute", "firing range rifles"]),
    "W7": (WW1, "FR,US", "mg: Chauchat and Hotchkiss, distant",
           ["chauchat", "hotchkiss", "machine gun distant", "machine gun far", "machine gun echo", "machine gun range",
            "automatic fire distant", "gunfire distant", "firefight distant", "mitrailleuse", "machine gun bursts", "automatic rifle",
            "bar m1918", "browning automatic rifle", "full auto distant", "military exercise gunfire", "shooting range automatic"],
           ["Hotchkiss machine gun", "Chauchat", "machine gun firing range", "live fire exercise machine gun"]),
    "W15": (WW1, "FR", "gun: French tank guns, Schneider CA1 short 75 mm and Saint-Chamond 75 mm; 75 mm stand-ins",
            ["schneider", "saint chamond", "75mm", "75 mm gun", "french 75", "field gun", "cannon shot", "tank gun", "tank firing",
             "tank shot", "gun salute", "artillery shot", "howitzer", "pack howitzer", "cannon distant", "artillery distant"],
            ["Schneider CA1", "Saint-Chamond tank", "75 mm gun firing", "tank firing live fire", "pack howitzer firing"]),
    "RU": ("both wars", "", "field: the far rumble of guns, heard from miles away; distant thunder stand-ins",
           ["distant artillery", "artillery distant", "distant guns", "distant explosions", "far explosions", "artillery rumble",
            "bombardment distant", "distant bombardment", "distant war", "war ambience distant", "military exercise distant",
            "artillery range", "distant thunder", "thunder rumble", "rumble distant", "thunder far", "heavy rumble",
            "fireworks distant", "distant booms", "booms"],
           ["distant artillery", "artillery live fire exercise", "distant thunder", "bombardment"]),
    "US5": (WW2, "US", "gun: US field guns, 105 mm M2 and M3, 155 mm M1, 75 mm pack howitzer",
            ["155mm", "155 mm", "m198", "m114 howitzer", "m777", "paladin", "howitzer", "howitzer firing", "105mm", "105 mm",
             "m101", "m119", "pack howitzer", "75mm pack howitzer", "artillery firing", "artillery live fire", "artillery battery",
             "artillery salute", "salute battery", "21 gun salute", "cannon salute", "field gun", "artillery range"],
            ["155mm howitzer firing", "M198 howitzer", "M777 howitzer live fire", "M114 howitzer", "M101 howitzer", "M119 howitzer",
             "pack howitzer salute", "salute battery"]),
    "A2": (WW2, "DE", "air: Junkers Ju 87 Stuka; Ju 52 and inverted-V12 stand-ins",
           ["ju 87", "ju87", "stuka", "junkers", "ju 52", "ju52", "tante ju", "jumo", "dive bomber", "stuka siren",
            "bf 108", "buchon", "daimler benz", "db605", "warbird dive", "aircraft dive"],
           ["Junkers Ju 87", "Junkers Ju 52", "Ju 52 flyover", "Stuka"]),
    "US7": (WW2, "US", "heavy: US naval guns, 5-inch, 6-inch, 8-inch, 14- and 16-inch, firing",
            ["naval gun", "naval guns", "navy gun", "5 inch", "five inch", "battleship", "warship", "destroyer", "cruiser",
             "ship cannon", "naval artillery", "naval salute", "gun salute ship", "deck gun", "uss", "mark 45", "76mm",
             "oto melara", "bofors", "naval gunfire"],
            ["5-inch gun live fire", "Mark 45 gun firing", "naval gunfire", "battleship guns firing", "USS Iowa 16-inch",
             "destroyer gunnery exercise", "naval gun salute"]),
    "NS": (WW2, "", "heavy: naval shell bursts on shore, heard from a distance; quarry, demolition and range-impact stand-ins",
           ["explosion distant", "distant explosion", "distant explosions", "explosions far", "artillery impacts",
            "impacts distant", "shell explosion", "bombardment", "quarry blast", "quarry explosion", "blasting", "mine blast",
            "demolition", "detonation", "controlled detonation", "explosion echo", "explosion valley", "big explosion",
            "explosive", "dynamite"],
           ["artillery impact", "bombardment live fire", "controlled detonation", "quarry blast", "naval gunfire support"]),
    "UK3": (WW2, "UK", "gun: British field guns, 25-pounder, 75 mm pack howitzer, 6-pounder; stand-ins",
            ["25 pounder", "25-pounder", "25pdr", "royal artillery", "gun salute", "royal salute", "kings troop", "hyde park salute",
             "tower of london salute", "13 pounder", "6 pounder", "field gun", "pack howitzer", "l118", "light gun", "105mm light gun",
             "salute cannon", "cannon salute", "howitzer", "gun salute london", "artillery salute"],
            ["25-pounder", "Royal salute Hyde Park", "King's Troop Royal Horse Artillery", "L118 light gun", "gun salute",
             "Tower of London gun salute"]),
    "A4": (WW2, "UK", "transport: RAF glider tugs and transports, Halifax, Stirling, Albemarle, Dakota; four-engine stand-ins",
           ["lancaster", "avro lancaster", "halifax", "stirling", "bomber", "four engine", "4 engine", "b-17", "b17", "flying fortress",
            "b-24", "liberator", "b-29", "superfortress", "dc-4", "dc-6", "dc-7", "constellation", "merlin", "bristol hercules",
            "radial bomber", "bomber flyby", "bomber overhead", "bbmf"],
           ["Avro Lancaster", "Boeing B-17 Flying Fortress", "B-24 Liberator", "Battle of Britain Memorial Flight", "Lancaster flypast",
            "B-17 flyby"]),
    "A12": (WW2, "UK", "transport: RAF Dakota (C-47) transports over Arnhem",
            ["dakota", "dc-3", "dc3", "c-47", "c47", "skytrain", "douglas dc", "twin engine", "twin engine prop", "propeller plane",
             "old propeller plane", "piston airliner", "radial engine", "pratt whitney", "r-1830", "twin wasp", "li-2", "c-53"],
            ["Douglas DC-3", "C-47 Skytrain", "Dakota flypast", "DC-3 flyby", "Douglas C-47"]),
    "A1": (WW2, "US", "transport: Douglas C-47 Skytrain transports and glider tugs",
           ["c-47", "c47", "skytrain", "dakota", "dc-3", "dc3", "douglas", "twin engine", "twin engine prop", "propeller plane overhead",
            "radial engine", "r-1830", "twin wasp", "paratroop", "paratroopers", "airborne", "d-day squadron", "daks over normandy",
            "li-2", "c-53"],
           ["C-47 Skytrain", "Douglas C-47", "Daks over Normandy", "D-Day Squadron", "Douglas DC-3", "paratroopers C-47"]),
    "US1": (WW2, "US", "volley: M1 Garand and US rifles, massed or distant fire",
            ["m1 garand", "garand", "m1 rifle", "m1 carbine", "springfield", "rifle volley", "volley", "rifle salute", "21 gun salute",
             "three volley salute", "honor guard", "rifles distant", "gunfire distant", "shooting range", "rifle range",
             "gunfight distant", "firefight", "battle ambience", "war ambience", "military exercise", "shots echo"],
            ["M1 Garand", "rifle volley salute", "three-volley salute", "live fire exercise rifles", "firing range"]),
    "US2": (WW2, "US", "mg: Browning M1919 and M2 machine guns, distant",
            ["browning", "m1919", "m2 browning", "50 cal", ".50 cal", "50 caliber", "m2hb", "ma deuce", "30 cal", "machine gun",
             "machine gun distant", "machine gun far", "machine gun echo", "machine gun range", "m60", "m240", "automatic fire distant",
             "firefight distant", "bar m1918", "browning automatic rifle"],
            ["M2 Browning machine gun", "M1919 Browning", "machine gun live fire", ".50 caliber machine gun", "M240 live fire"]),
    "A6": (WW2, "US", "air: Grumman F4F Wildcat (FM-2) and F6F Hellcat; radial and Grumman stand-ins",
           ["wildcat", "f4f", "fm-2", "fm2", "hellcat", "f6f", "bearcat", "f8f", "grumman", "avenger", "tbm", "tbf",
            "radial engine", "radial", "r-2800", "r-1830", "wright cyclone", "warbird", "warbird flyby", "t-6", "texan", "harvard",
            "t-28", "trojan", "skyraider", "corsair", "sea fury", "yak-11", "radial fighter", "zero"],
           ["F4F Wildcat", "FM-2 Wildcat", "F6F Hellcat", "F8F Bearcat", "TBM Avenger", "Grumman", "North American T-6 Texan",
            "North American Harvard"]),
}

# archive.org: the USC film sound-effects items, scanned by file name, and free-text queries kept only where the item
# states an accepted licence URL.
ARCHIVE_GUN_ITEMS = ["Red_Library_Guns_Artillery", "Red_Library_Guns_Machine", "Red_Library_Guns_Misc", "GOLD_TAPE_33_Explosions_and_War",
                     "Red_Library_Explosions", "SSE_Library_EXPLOSIONS",
                     "GOLD_TAPE_35_Gun_Shots", "SSE_Library_GUNS", "SSE_Library_AMBIENCE", "Red_Library_Ambience_1",
                     "Red_Library_Ambience_2", "Red_Library_Ambience_3", "SSE_Library_BOATS"]
ARCHIVE_VEHICLE_ITEMS = ["GOLD_TAPE_15_Tanks_Bulldozers", "SSE_Library_VEHICLES"]
ARCHIVE_ANIMAL_ITEMS = ["Red_Library_Animals_Horses_1", "Red_Library_Animals_Horses_2", "Red_Library_Animals_Horses_3",
                        "Red_Library_Animals_Horses_4", "GOLD_TAPE_38_Horses", "SSE_Library_ANIMALS"]
ARCHIVE_AIR_ITEMS = ["Red_Library_Aircraft_Props", "Red_Library_Aircraft_Misc", "SSE_Library_AIRCRAFT", "GOLD_TAPE_04_Aircraft-WWII_Fighters",
                     "GOLD_TAPE_01_02_Aircraft-Biplanes", "GOLD_TAPE_05_06_Aircraft-2_Engine_Props"]
USC_ITEMS = set(ARCHIVE_GUN_ITEMS + ARCHIVE_VEHICLE_ITEMS + ARCHIVE_ANIMAL_ITEMS + ARCHIVE_AIR_ITEMS)
ARCHIVE_ROWS = {
    "HV": (ARCHIVE_ANIMAL_ITEMS, r"gallop|horses|stampede|cavalry|herd|run"),
    "W13": (ARCHIVE_GUN_ITEMS, r"rifle|volley|battle|war|gunfire|distant"),
    "W7": (ARCHIVE_GUN_ITEMS, r"machine|automatic|battle|war|distant"),
    "US1": (ARCHIVE_GUN_ITEMS, r"rifle|volley|battle|war|gunfire|distant|garand"),
    "US2": (ARCHIVE_GUN_ITEMS, r"machine|automatic|battle|war|distant|browning|50"),
    "W15": (ARCHIVE_GUN_ITEMS + ARCHIVE_VEHICLE_ITEMS, r"cannon|tank|gun|artill|howitz|75"),
    "US5": (ARCHIVE_GUN_ITEMS, r"cannon|artill|howitz|155|105|battery"),
    "UK3": (ARCHIVE_GUN_ITEMS, r"cannon|artill|howitz|salute|battery"),
    "RU": (ARCHIVE_GUN_ITEMS, r"distant|rumble|barrage|bombard|thunder|war|battle"),
    "NS": (ARCHIVE_GUN_ITEMS, r"explo|blast|bomb|impact|shell|distant"),
    "US7": (ARCHIVE_GUN_ITEMS, r"naval|ship|navy|deck|battleship|cannon"),
    "A2": (ARCHIVE_AIR_ITEMS, r"stuka|junkers|dive|german|ju"),
    "A6": (ARCHIVE_AIR_ITEMS, r"wildcat|hellcat|grumman|radial|navy|fighter|prop"),
    "A1": (ARCHIVE_AIR_ITEMS, r"c-?47|dc-?3|dakota|twin|2 engine|transport|cargo"),
    "A12": (ARCHIVE_AIR_ITEMS, r"c-?47|dc-?3|dakota|twin|2 engine|transport|cargo"),
    "A4": (ARCHIVE_AIR_ITEMS, r"b-?17|b-?24|b-?29|lancaster|bomber|4 engine|four"),
}
IA_QUERIES = {
    "HV": ["horses galloping", "cavalry charge"],
    "RU": ["distant artillery", "distant thunder"],
    "US7": ["naval gunfire", "battleship guns"],
    "A1": ["C-47 flyby", "Dakota aircraft"], "A12": ["DC-3 flyby"], "A4": ["Lancaster bomber flyby", "B-17 flyby"],
    "A6": ["Wildcat airplane", "Hellcat flyby"], "A2": ["Ju 52 flyby"],
}


USC = "USC Cinema / Sunset Editorial film sound-effects library via craigsmith (likely 1940s-60s optical track); date and place unknown."
SCAN = "Span chosen by a level scan (fetch_refs8.py scan): sharp onsets with quiet between them. Not heard; Dave to judge by ear."

# archive.org USC file -> the same clip on freesound (craigsmith), whose description carries the library card text.
ARCHIVE_DESC = {
    # archive.org USC file -> the same clip on freesound (craigsmith), whose card carries the library text.
    "GOLD_TAPE_05_06_Aircraft-2_Engine_Props/G06-02_2 Engine Prop Overhead.wav": "437820",
    "GOLD_TAPE_05_06_Aircraft-2_Engine_Props/G06-09_2 Engine Prop Overhead Medium.wav": "437827",
    "GOLD_TAPE_05_06_Aircraft-2_Engine_Props/G05-12_2 Engine Prop Flies By.wav": "437809",
    "GOLD_TAPE_05_06_Aircraft-2_Engine_Props/G05-16_2 Engine Prop Flies By.wav": "437813",
    "GOLD_TAPE_05_06_Aircraft-2_Engine_Props/G06-10_2 Engine Prop Fly Away.wav": "437828",
    "Red_Library_Guns_Machine/R12-01-Large Machine Gun.wav": "486041",
    "Red_Library_Guns_Machine/R12-10-Large Machine Gun.wav": "486045",
    "Red_Library_Guns_Machine/R12-17-Machine Gun Battle.wav": "486048",
}

# (row, n, source, id, equipment, exact, distance or None to derive from text, best_span, note)
# best_span is None, "auto" or (start, end) in seconds: the part of the source that is cut out and kept.
# A source longer than CLIP_SECONDS must have one. `exact` False marks a labelled stand-in.
PICKS = [
    # W13: French rifles. No Lebel or Berthier firing was found; massed and distant rifle fire stands in.
    ("W13", 1, "freesound", "170478", "WW2 re-enactment battle heard from inside a wood, rifles and machine guns, for massed WW1 rifle fire",
     False, "distant", "auto", "Recorded in Kent, 2012, by Cheeseheadburger (Schoeps CMIT). Blanks at a re-enactment."),
    ("W13", 2, "freesound", "701540", "Group of riflemen firing rapidly at a range, for a Lebel volley", False, None, (0.0, 30.0),
     "Beaver Dam Rock Pile, Oregon. Its card says muffled speech is at the very end, which the cut leaves out."),
    ("W13", 3, "freesound", "384689", "Succession of distant rifle shots in a forest, for scattered Lebel fire", False, "distant", None,
     "Field recording by dobroide, 2017; the gaps between shots were cut out by the recordist."),
    ("W13", 4, "freesound", "85571", "Distant gunshots across an open field, rifle not named, for distant Lebel fire", False, "distant", None,
     "Field recording by nmscher; place and date not given."),
    ("W13", 5, "freesound", "529858", "Distant gunfire, weapons not named, for distant Lebel fire", False, "distant", None,
     "By Airborne80; place and date not given."),
    ("W13", 6, "freesound", "855242", "Rifles and machine guns at a training camp, heard from a distance, for distant WW1 fire", False,
     "distant", None, "Extracted by qubodup from a NATO Channel b-roll of a training camp in Poland, 2025 (normalised in Audacity)."),
    # W7: Chauchat and Hotchkiss. None found firing; modern machine guns at a distance stand in.
    ("W7", 1, "freesound", "345169", "Thai army exercise on a range: machine guns and rifles at a distance, for WW1 machine-gun fire",
     False, "distant", "auto", "Bangkok, recorded by LG (Sony PCM-D50) on a range where infantry and light armour practised an assault."),
    ("W7", 2, "freesound", "855243", "Machine guns at a training camp, heard from a distance, for the Hotchkiss", False, "distant", None,
     "Extracted by qubodup from a NATO Channel b-roll of a training camp in Poland, 2025 (normalised in Audacity)."),
    ("W7", 3, "freesound", "855244", "Machine guns at a training camp, heard from a distance, second clip, for the Hotchkiss", False,
     "distant", None, "Same source as W7-2."),
    ("W7", 4, "freesound", "486049", "Machine gun, very rapid bursts, gun not named, for the Hotchkiss", False, "medium", None,
     USC + " Its card says fairly close."),
    ("W7", 5, "freesound", "482122", "Machine-gun burst from a US military video, gun not named, for the Chauchat", False, None, None,
     "Extracted by qubodup from a public-domain US military video."),
    # W15: French tank guns. No Schneider or Saint-Chamond 75 mm was found; modern tank guns and saluting guns stand in.
    ("W15", 1, "commons", "File:Brazilian M60A3 TTS Live fire.webm", "Brazilian Army M60A3 tank firing its 105 mm gun, for the Schneider's 75 mm",
     False, None, None, "Brazilian Army video, public domain, via Commons. Sound track of a short clip; a heavier gun than the 75 mm."),
    ("W15", 2, "commons", "File:TR-85M1 - Romanian Tanks.ogv", "Romanian TR-85M1 tanks firing live rounds on a range, for the Saint-Chamond's 75 mm",
     False, None, (125.1, 155.1), "US Army video (DVIDS), public domain, via Commons, 2014. The span with the most shots; voices may be under it."),
    ("W15", 3, "freesound", "171475", "Distant artillery and M40 recoilless rifle (Ontos), mixed, for a WW1 tank gun far off", False, "distant", None,
     "2887679652, CC BY 4.0. Edited from field recordings."),
    ("W15", 4, "commons", "File:2nd Tanks during a field exercise on Camp Lejeune (13-03-2020).webm",
     "US Marine tanks firing in a field exercise, Camp Lejeune 2020, for a WW1 tank gun", False, None, (7.7, 37.6),
     "US Marine Corps video, public domain, via Commons. Two shots in the span; engines and voices may be under them."),
    ("W15", 5, "freesound", "67524", "XM360 tank cannon shot with its echo, for a WW1 tank gun", False, None, None,
     "Cut by qubodup from a public-domain US Army video of the XM360 120 mm gun."),
    # RU: the far rumble of guns. One real night exercise heard from behind a hill; the rest are distant explosions and dry thunder.
    ("RU", 1, "freesound", "64647", "Night military exercise heard from about 300 m behind a hill: heavy machine guns, mortars, explosions",
     True, "distant", "auto", "Recorded by juskiddink in woods, December; a light aircraft circles overhead in it."),
    ("RU", 2, "freesound", "438693", "Twenty-six distant explosions, muffled booms and rumbles with echo, for far guns", False, "distant", "auto",
     USC),
    ("RU", 3, "freesound", "717845", "Dry, rolling distant thunder, low rumbles, for far guns", False, "distant", "auto",
     "Toronto, 2023-04-05, by TRP (EM272 mics), recorded under a roof."),
    ("RU", 4, "freesound", "572443", "Distant rolling thunder, a few rain drips, for far guns", False, "distant", "auto",
     "Toronto, 2018-08-06, by TRP (spaced EM172 mics)."),
    ("RU", 5, "freesound", "238743", "Distant thunder over a suburb, for far guns", False, "distant", "auto",
     "Pécel, Hungary, 2014-05-26, by csengeri (Sony recorder)."),
    # US5: US field guns. Little on freesound; modern 155 mm and 105 mm howitzers on Commons stand in for the M1 and M2.
    ("US5", 1, "commons", "File:First live-fire on Oahu dDnMoL3F1ew.webm", "US Army M777 155 mm howitzers firing, Oahu, for the 155 mm M1",
     False, None, (0.9, 30.9), "US Army video on YouTube, CC BY 3.0, via Commons. Four shots in the span; voices may be under them."),
    ("US5", 2, "commons", "File:US Marine Artillery during Iraq Invasion March 26 2003.ogv",
     "US Marine M198 155 mm howitzers firing, Iraq 2003, for the 155 mm M1", False, None, (46.8, 71.8),
     "US Marine Corps video, public domain, via Commons. Outgoing fire from the battery. Few clear shots; voices may be under them."),
    ("US5", 3, "commons", "File:A live fire exercise of the ROK Marine Corps K9 battery.webm",
     "South Korean Marine K9 155 mm self-propelled howitzers firing, for the 155 mm M1", False, None, (17.7, 47.7),
     "KBS video on YouTube, CC BY 3.0, via Commons. A reporter may speak under the shots."),
    ("US5", 4, "commons", "File:Training with the Dutch and Lithuanian artillery (2020-10-06).webm",
     "Dutch PzH 2000 155 mm howitzers firing on a range, for the 155 mm M1", False, None, (0.5, 30.4),
     "NATO Channel video, public domain, via Commons. Five shots in the span."),
    ("US5", 5, "commons", "File:National Guard Live Fires Hawkeye.webm", "US Army Hawkeye 105 mm howitzer firing, for the 105 mm M2",
     False, None, (85.2, 115.2), "US Army National Guard video, public domain, via Commons. An officer is interviewed in it; the span was picked for its shots, so Dave to hear whether his voice is under them."),
    # A2: Ju 87. None flies and no recording was found. A Ju 52 (the other Junkers in the air today) and WW2 dives stand in.
    ("A2", 1, "commons", "File:Hahnweide Vintage Air Show 2011 - Junkers Ju-52 HB-HOS.ogv",
     "Junkers Ju 52 HB-HOS display, Hahnweide 2011, for the Ju 87", False, None, "auto",
     "LEJ.approach on YouTube, CC BY 3.0, via Commons. Air-show camera sound: an announcer or crowd may be in it; Dave to judge."),
    ("A2", 2, "freesound", "437773", "WWII fighters peeling off from formation, for Ju 87s rolling into their dive", False, None, None, USC),
    ("A2", 3, "freesound", "437774", "WWII fighters peeling off from formation, longer take, for Ju 87s rolling into their dive", False, None,
     "auto", USC),
    ("A2", 4, "freesound", "437776", "WWII fighter engine pop and dive, for a Ju 87 dive", False, None, "auto", USC),
    ("A2", 5, "freesound", "675745", "Small fighter, prop motor sputters, dive manoeuvre, for a Ju 87 dive", False, None, "auto", USC),
    # US7: US naval guns. A PT boat's gun and a heavy gun ashore, labelled.
    ("US7", 1, "freesound", "675585", "PT boat firing its gun, for a ship's gun", False, None, None, USC),
    ("US7", 2, "freesound", "486037", "Large artillery gun firing, four takes, for a ship's 5-inch gun", False, None, None,
     USC + " Its card says the shell bursts close after each shot."),
    # NS: shell bursts of a naval salvo, heard ashore from a distance. Real mortar impacts and film-library bombardments stand in.
    ("NS", 1, "freesound", "426165", "M224 mortar bomb bursting about 900 m away, for a naval shell burst", False, "distant", None,
     "Recorded by Nanashi roughly 900 m from the impact."),
    ("NS", 2, "freesound", "426167", "M224 mortar bomb bursting about 900 m away, second, for a naval shell burst", False, "distant", None,
     "Same session as NS-1."),
    ("NS", 3, "freesound", "483286", "Eleven large explosions, bombs, dynamite or shells, for a naval salvo landing", False, None, "auto", USC),
    ("NS", 4, "freesound", "674900", "Cluster of explosions at medium distance, for a salvo landing", False, "medium", None, USC),
    ("NS", 5, "freesound", "674890", "One explosion, bomb or shell, for a naval shell burst", False, None, None, USC),
    ("NS", 6, "freesound", "675134", "Bombardment, explosions only, for a naval bombardment ashore", False, None, "auto", USC),
    # UK3: British field guns. No 25-pounder firing was found; saluting batteries and 105 mm howitzers stand in.
    ("UK3", 1, "commons", "File:Bangladesh Army OTO Melara Mod 56 105 mm pack howitzer firing.webm",
     "Bangladesh Army OTO Melara 105 mm pack howitzer firing, for the 75 mm pack howitzers at Arnhem", False, None, (11.5, 41.5),
     "Adrian Valentine, CC BY-SA 4.0, via Commons."),
    ("UK3", 2, "commons", "File:The 1st Artillery Battalion fired a 21-gun salute for Princess Bejaratana Rajasuda's royal cremation ceremony.webm",
     "Royal Thai Army 1st Artillery Battalion firing a 21-gun salute, Bangkok, for a field gun", False, None, (207.9, 237.9),
     "Xiengyod, CC BY-SA 4.0, via Commons."),
    ("UK3", 3, "commons", "File:National Guard Live Fires Hawkeye.webm", "US Army Hawkeye 105 mm howitzer firing, for the 25-pounder",
     False, None, (85.2, 115.2), "US Army National Guard video, public domain, via Commons. The same span as US5-5."),
    # A4: RAF glider tugs. No Halifax, Stirling or Albemarle flies; four-engine bombers stand in.
    ("A4", 1, "freesound", "162239", "Avro Lancaster of the BBMF taking off overhead, for a Halifax or Stirling tug", False, None, None,
     "Long Valley, England, by surrey_film. A crowd was there; Dave to hear whether it shows."),
    ("A4", 2, "freesound", "391516", "B-24 Liberator 'Witchcraft' flying overhead, for a Halifax or Stirling tug", False, None, None,
     "Field recording by relwin."),
    ("A4", 3, "freesound", "391515", "B-17 Flying Fortress 'Nine O Nine' flying by at a distance, for a Halifax or Stirling tug", False,
     "distant", None, "Field recording by relwin."),
    ("A4", 4, "commons", "File:Fly-by 2017-08-04 071.ogv", "Team fly-by of the Wings of Freedom Tour (B-17, B-24 and others), for a stream of tugs",
     False, None, "auto", "Chris Light, Valparaiso, Indiana, 2017, CC BY-SA 4.0, via Commons. Camera sound; a crowd may be in it."),
    ("A4", 5, "commons", "File:English Riviera Airshow 2025 PXL 001.webm", "Avro Lancaster display, English Riviera Airshow 2025, for a Halifax tug",
     False, None, None, "Addshore, CC BY-SA 4.0, via Commons. Phone camera sound at an air show; an announcer may be in it."),
    # A12: RAF Dakota transports. One DC-3 in flight; other twin-engine pistons stand in. Cabin and ground clips were left out.
    ("A12", 1, "commons", "File:AIRSHOW Helsinki Kaivopuisto 2017 (part 3-7) 4K \u2022 Douglas DC-3 and Airbus A350.webm", "Douglas DC-3 OH-LCH in flight over Helsinki",
     True, None, "auto", "Kauko Helavuo, 2017, CC BY 3.0, via Commons. An Airbus A350 and a crowd are in the same video."),
    ("A12", 2, "freesound", "22348", "B-25 Mitchell passing low overhead, for a Dakota", False, None, None,
     "Pooleside, CC BY 4.0. Twin-engine WWII bomber."),
    ("A12", 3, "freesound", "276492", "Two-propeller cargo or bomber aeroplane in flight, for a Dakota", False, None, None,
     "Blahoslav, CC0. Type unknown."),
    ("A12", 4, "freesound", "535873", "Prop plane with big engines passing directly overhead, for a Dakota", False, None, None,
     "PostProdDog, CC0. Type unknown."),
    ("A12", 5, "freesound", "132277", "Propeller aircraft, maybe a Hercules, over a Scottish glen at night, for a distant Dakota", False, "distant", None,
     "inchadney, CC0. Turboprop, if it is a Hercules."),
    # A1: US C-47s. Every new C-47 clip found is on the ground; the USC tape's unnamed twin-engine passes stand in.
    ("A1", 1, "archive", "GOLD_TAPE_05_06_Aircraft-2_Engine_Props/G06-02_2 Engine Prop Overhead.wav", "Twin-engine propeller plane overhead, for a C-47", False, None, None,
     "USC Sound Effects Archive (Gold tape 05-06), CC0, via the Internet Archive. Same tape as the C-47 clips; type not named."),
    ("A1", 2, "archive", "GOLD_TAPE_05_06_Aircraft-2_Engine_Props/G06-09_2 Engine Prop Overhead Medium.wav", "Twin-engine propeller plane overhead at medium height, for a C-47", False, None, None,
     "USC Sound Effects Archive (Gold tape 05-06), CC0, via the Internet Archive. Same tape as the C-47 clips; type not named."),
    ("A1", 3, "archive", "GOLD_TAPE_05_06_Aircraft-2_Engine_Props/G05-12_2 Engine Prop Flies By.wav", "Twin-engine propeller plane flying by, for a C-47", False, None, None,
     "USC Sound Effects Archive (Gold tape 05-06), CC0, via the Internet Archive. Same tape as the C-47 clips; type not named."),
    ("A1", 4, "archive", "GOLD_TAPE_05_06_Aircraft-2_Engine_Props/G05-16_2 Engine Prop Flies By.wav", "Twin-engine propeller plane flying by, for a C-47", False, None, None,
     "USC Sound Effects Archive (Gold tape 05-06), CC0, via the Internet Archive. Same tape as the C-47 clips; type not named."),
    ("A1", 5, "archive", "GOLD_TAPE_05_06_Aircraft-2_Engine_Props/G06-10_2 Engine Prop Fly Away.wav", "Twin-engine propeller plane flying away, for a C-47 leaving the drop zone", False, "distant", None,
     "USC Sound Effects Archive (Gold tape 05-06), CC0, via the Internet Archive. Same tape as the C-47 clips; type not named."),
    # US1: US rifles. No new recording of massed M1 Garand fire was found. Massed modern rifles on ranges and a WW2 re-enactment
    # stand in. Single close shots were left out.
    ("US1", 1, "commons", "File:U.S. Marines and Singapore Armed Forces Rifle and Machine Gun Range (B-Roll).ogv",
     "US Marines and Singapore soldiers firing rifles and machine guns on a range, for massed US rifle fire", False, None, (95.8, 125.8),
     "1st Marine Division video, public domain, via Commons. B-roll, so no narrator; range voices may be in it."),
    ("US1", 2, "freesound", "863729", "Six soldiers firing HK416 rifles on a mountain range, heard from 40 m, for massed M1 Garand fire",
     False, "medium", (23.9, 53.9), "AugustSandberg, CC BY 4.0. An instructor speaks before and after the firing; this span is the first round of fire."),
    ("US1", 3, "freesound", "205588", "Machine guns, rifles and grenade launchers at several distances, from US Government video, for a US firefight",
     False, None, (23.5, 53.5), "Extracted by qubodup from public-domain US Government video."),
    ("US1", 4, "freesound", "170478", "WW2 re-enactment battle heard from inside a wood, rifles and machine guns, for a US firefight far off",
     False, "distant", "auto", "Recorded in Kent, 2012, by Cheeseheadburger (Schoeps CMIT). Blanks at a re-enactment. The same clip as W13-1."),
    # US2: Browning machine guns. One M2 range video and one M2 in combat; the rest are unnamed heavy machine guns and an M240.
    ("US2", 1, "commons", "File:M2 browning.webm", "US Army M2 .50-calibre machine guns on a live-fire range, Grafenwoehr", True, None, (2.3, 32.3),
     "US Army video, public domain, via Commons. Range voices may be in it."),
    ("US2", 2, "freesound", "339976", "Peshmerga Browning M2 .50-calibre firing in combat at Telskuf, Iraq", True, None, None,
     "ikbenraar, CC0. A short clip."),
    ("US2", 3, "archive", "Red_Library_Guns_Machine/R12-01-Large Machine Gun.wav", "Large machine gun firing long bursts, for a Browning M2", False, None, (101.4, 131.4),
     "USC Sound Effects Archive (Red Library), CC0, via the Internet Archive. Gun not named."),
    ("US2", 4, "archive", "Red_Library_Guns_Machine/R12-10-Large Machine Gun.wav", "Large machine gun firing, for a Browning M2", False, None, (7.0, 37.0),
     "USC Sound Effects Archive (Red Library), CC0, via the Internet Archive. Gun not named."),
    ("US2", 5, "archive", "Red_Library_Guns_Machine/R12-17-Machine Gun Battle.wav", "Several machine guns in a battle, for Brownings in a firefight", False, None, None,
     "USC Sound Effects Archive (Red Library), CC0, via the Internet Archive. A film library battle; shouts may be in it."),
    ("US2", 6, "commons", "File:M240G Live Fire Prime Cuts.ogv", "US Marines firing M240G machine guns on a range, for a Browning M1919", False, None, (60.0, 90.0),
     "US Marine Corps video, public domain, via Commons. Range voices may be in it."),
    # A6: F4F Wildcat and F6F Hellcat. Neither was found flying in a free recording. Later Grumman and R-2800/R-3350 types stand in
    # for the Hellcat; Texans and other radials stand in for the Wildcat.
    ("A6", 1, "commons", 'File:Grumman F7F-3 Tigercat and Grumman F8F-2A Bearcat take off and make a fly-by at Paine Field USA May 2012 with sound.ogv', 'Grumman F8F Bearcat and F7F Tigercat taking off and flying by, Paine Field 2012, for a Hellcat', False, None, "auto",
     'John Veit, CC0, via Commons. Both are later Grumman R-2800 fighters; the take-off is on the ground.'),
    ("A6", 2, "commons", 'File:Grumman F8F Bearcat Rare Bear at the 2014 Reno Air Races video Don Ramey Logan.ogv', "Grumman F8F Bearcat 'Rare Bear' racing at Reno 2014, for a Hellcat", False, None, "auto",
     'Don Ramey Logan, CC BY-SA 4.0, via Commons. A race-modified R-3350; an announcer may be in it.'),
    ("A6", 3, "freesound", '803092', 'Douglas AD-4 Skyraider passing by, for a Hellcat', False, None, None,
     'designerschoice (Nicholas Judy), CC BY 4.0. Phone recording; an R-3350 radial.'),
    ("A6", 4, "commons", 'File:P-51 Mustang - and - Grumman F&F-3 Tigercat fly-by @ Paine Field USA 09-29-2012.ogv', 'Grumman F7F Tigercat and P-51 Mustang flying by, Paine Field 2012, for a Hellcat', False, None, "auto",
     "John Veit, CC0, via Commons. The Tigercat has two R-2800s; the Mustang's V12 is in it too."),
    ("A6", 5, "commons", 'File:SNJ-5 Texan Tour de Sky 2014-08-09 07.webm', 'North American SNJ-5 Texan in US Navy colours flying, for a Wildcat', False, None, "auto",
     'MKFI, public domain, via Commons. A smaller R-1340 radial; an announcer may be in it.'),
    ("A6", 6, "commons", 'File:Fly-In-Walldürn 2026 VID 01.webm', 'North American T-6 Texan flying, Walldürn 2026, for a Wildcat', False, None, None,
     'Granpar, CC0, via Commons. A smaller R-1340 radial.'),
    ("A6", 7, "freesound", '191009', 'North American Texan, engine and flight, for a Wildcat', False, None, None,
     'f.ink, CC BY 3.0. A smaller R-1340 radial.'),
    ("A6", 8, "freesound", '437726', 'Radial-engine biplane zooming by fast, for a Wildcat', False, None, None,
     'craigsmith (USC Sound Effects Archive), CC0. Engine not named.'),
    # HV: horses at the gallop. Groups only; single horses and clips with voices or whooping were left out.
    ("HV", 1, "freesound", "479802", "Large team of horses running in from a distance and past", True, "medium", None, USC),
    ("HV", 2, "freesound", "479791", "Team of horses running in the distance, on hard ground", True, "distant", None, USC + " Looped in the source."),
    ("HV", 3, "freesound", "479793", "Far-away horses running, lo-fi", True, "distant", None, USC + " Distorted and low quality, per its card."),
    ("HV", 4, "freesound", "479746", "Group of horses running by at a fast, steady pace", True, None, None, USC),
    ("HV", 5, "freesound", "479806", "Team of horses running with tack jingling", True, None, None, USC),
    ("HV", 6, "freesound", "547967", "Herd of about a dozen horses running near the recorder, some neighing", True, "close", None,
     "Field recording by gurek; place and date not given."),
]

# Extra manifest fields per clip, by (row, n): `aircraft` (the type an air take plays for, as the battles name it; every
# air row clip needs one), `match` (a calibre a gun take is for, as sound.js gunPool reads it) and `kind` ("drone" for an
# air take that holds a steady drone). ROW_AIRCRAFT names the type for a row with only one.
ROW_AIRCRAFT = {"A2": "Ju 87"}
EXTRA = {
    ("US5", 1): {"match": "155 mm"}, ("US5", 2): {"match": "155 mm"}, ("US5", 3): {"match": "155 mm"}, ("US5", 4): {"match": "155 mm"},
    ("US5", 5): {"match": "105 mm"},
    ("A6", 1): {"aircraft": "F6F Hellcat"},
    ("A6", 2): {"aircraft": "F6F Hellcat"},
    ("A6", 3): {"aircraft": "F6F Hellcat"},
    ("A6", 4): {"aircraft": "F6F Hellcat"},
    ("A6", 5): {"aircraft": "F4F Wildcat"},
    ("A6", 6): {"aircraft": "F4F Wildcat"},
    ("A6", 7): {"aircraft": "F4F Wildcat"},
    ("A6", 8): {"aircraft": "F4F Wildcat"},
}

# The 17 pools of issue #249: (pool as `npm run audit:sound` names it, takes before, rows that feed it, which clips count).
ANY = lambda e: True
POOLS = [
    ("common: hooves charge", "2/6", ["HV"], ANY),
    ("great-war: arms fr", "2/6", ["W13", "W7"], ANY),
    ("great-war: guns tank fr", "2/6", ["W15"], ANY),
    ("great-war: rumble far guns", "2/6", ["RU"], ANY),
    ("ww2: guns field us (155 mm units)", "1/6", ["US5"], lambda e: e.get("match") == "155 mm"),
    ("ww2: air Ju 87", "1/6", ["A2"], ANY),
    ("ww2: naval us", "1/6", ["US7"], ANY),
    ("ww2: guns field uk", "1/6", ["UK3"], ANY),
    ("ww2: transport transports uk", "1/6", ["A4", "A12"], ANY),
    ("ww2: transport tugs uk", "1/6", ["A4", "A12"], ANY),
    ("ww2: arms us", "2/6", ["US1", "US2"], ANY),
    ("ww2: rumble far guns", "2/6", ["RU"], ANY),
    ("ww2: naval salvo", "2/6", ["NS"], ANY),
    ("ww2: air F6F Hellcat", "2/6", ["A6"], lambda e: e.get("aircraft") == "F6F Hellcat"),
    ("ww2: air F4F Wildcat", "2/6", ["A6"], lambda e: e.get("aircraft") == "F4F Wildcat"),
    ("ww2: transport transports us", "2/6", ["A1"], ANY),
    ("ww2: transport tugs us", "2/6", ["A1"], ANY),
]

# Clips already in an earlier pass, copied into this pass under a new row. (row, n, earlier folder, earlier file, equipment, note).
CARRIED = [
]
LICENCE_LINKS = {
    "CC0 1.0": "https://creativecommons.org/publicdomain/zero/1.0/",
    "CC BY 4.0": "https://creativecommons.org/licenses/by/4.0/",
    "CC BY 3.0": "https://creativecommons.org/licenses/by/3.0/",
    "CC BY-SA 3.0": "https://creativecommons.org/licenses/by-sa/3.0/",
    "CC BY-SA 4.0": "https://creativecommons.org/licenses/by-sa/4.0/",
    "Public domain": "https://creativecommons.org/publicdomain/mark/1.0/",
}

# A Commons original over MAX_BYTES is too big to download: its sound track is taken from Commons' own transcode of the
# same file instead.
TRANSCODE_KEYS = ["480p.vp9.webm", "360p.vp9.webm", "360p.mpeg4.mov", "240p.vp9.webm"]

# Rule words read and judged by hand: they are only in the uploader's tags, or are used in another sense, and do not
# describe the recording.
TAGS_ONLY = {
    # "Two engine propeller plane flies overhead": the aircraft passing, not a shell.
    ("archive", "GOLD_TAPE_05_06_Aircraft-2_Engine_Props/G06-02_2 Engine Prop Overhead.wav"): ("flies overhead",),
}

SEARCH_NOTES = {
    "W13": "No recording of a Lebel or any other WW1 French rifle was found. Re-enactment volleys and modern massed fire stand in.",
    "W7": "No recording of a Hotchkiss or Chauchat was found. Other machine guns, heard at a distance where possible, stand in.",
    "W15": "No Schneider CA1 or Saint-Chamond runs with its gun today, and no recording of a 75 mm tank gun was found. "
           "Modern tank guns and distant artillery stand in.",
    "RU": "Only one real distant gun recording was found (a night exercise behind a hill). Distant blasts and dry thunder stand in.",
    "US5": "No 155 mm Long Tom or M1 howitzer of the war was found firing. Modern 155 mm guns stand in for the 155 mm take; "
           "a 105 mm howitzer stands in for the rest.",
    "A2": "No Ju 87 flies today, and no recording of one was found. A Ju 52 and inverted-V12 and dive stand-ins are here.",
    "US7": "Only two new clips were found, both stand-ins. Freesound was searched for \"naval gun\", \"battleship\", \"deck gun\" and "
           "\"ship cannon fire\", and Commons for \"Mk 45 gun firing\", \"naval gunfire support\" and \"5-inch gun fires\", "
           "besides the row's own queries. Everything else had been used before, was under CC BY-SA 2.0 (Brazil's naval parade), "
           "or had speech over it (USS Winston S. Churchill's salute). The USC destroyer-horn clip (675788) "
           "had been used in an earlier pass.",
    "NS": "No recording of shells landing ashore from ships was found. Large distant explosions stand in.",
    "UK3": "No 25-pounder was found firing in a recording free of voices. Saluting guns and modern 105 mm howitzers stand in; "
           "the Hawkeye clip is the same span as US5's 105 mm take. "
           "Only three were found. Besides the row's own queries, freesound was searched for \"howitzer firing\", "
           "\"artillery battery firing\" and \"cannon salute\", and Commons for \"M119 howitzer\", \"105mm howitzer live fire\" "
           "and \"L119 light gun\". Every freesound hit had been used before; four Commons salutes had a band, crowd or speech "
           "over them.",
    "A4": "No Halifax, Stirling or Albemarle flies today. A Lancaster, a B-17 and a B-24 stand in.",
    "US1": "No new recording of massed M1 Garand fire was found; the Garand clips on freesound are handling and single shots. "
           "Massed modern rifles on ranges and a WW2 re-enactment stand in. The re-enactment is the same clip as W13-1.",
    "US2": "No recording of an M1919 was found. Two M2 clips are real; unnamed heavy machine guns and an M240 stand in.",
    "A6": "No F4F, FM-2 or F6F was found flying in a free recording. Bearcats, a Tigercat and a Skyraider stand in for the "
          "Hellcat; Texans and other radials stand in for the Wildcat.",
    "A1": "Every C-47 clip found that was not used before is on the ground (start, idle, landing). Unnamed twin-engine "
          "passes from the same USC tape stand in.",
    "A12": "The only Dakota recordings found in the air were a cabin recording (left out) and one air-show pass. "
           "Most C-47 clips on freesound are on the ground. Other twin-engine piston aircraft stand in.",
}

# Looked at, downloaded or scanned, and left out. (row, source, id, reason)
DROPPED = [
    ("W15", "freesound", "388254", "a table slam and fireworks, not a gun salute (the same finding as pass 7)."),
    ("US7", "freesound", "388256", "fireworks, not a gun salute."),
    ("US5", "commons", "File:1040vi0777 ARVN Arty (Artillery) (Reel 2 of 5).webm", "its sound track is silent."),
    ("US1", "commons", "File:Captured PPSh-41 SMG used by USMC along with M1 Garand in South Korea (September 1950).webm", "it has no sound track."),
    ("US7", "commons", "File:USS Winston S. Churchill commemorates the 20th anniversary of the attack on USS Cole rHoQF4raHho.webm", "speech over nearly all of it, and two clear shots."),
    ("UK3", "commons", "File:Militair ceremonieel aankomst Chinees staatshoofd op Schiphol DEF20140322.ogv", "a band and crowd over the whole track; no clear shots."),
    ("UK3", "commons", "File:A Day in the Life of a Cannon Crewmember WBaGD-yUvSU.webm", "one shot, and speech over most of it."),
    ("UK3", "commons", "File:Gun salute for Rama IX's Coronation Day 2009 at Sanam Luang.ogv", "a crowd or band over the whole track; no clear shots."),
    ("UK3", "commons", "File:118th FA Fires 19-Gun Salute.webm", "one clear shot, and a crowd or band over the rest."),
    ("A2", "freesound", "95746", "the original is 1.8 s long."),
    ("US1", "archive", "GOLD_TAPE_35_Gun_Shots/G35-01-Distant Rifle Shots.wav", "its library card names ricochets (incoming fire)."),
    ("US1", "archive", "GOLD_TAPE_35_Gun_Shots/G35-08-Rifle Shots in Distance.wav", "its library card names a whistle (incoming fire)."),
    ("US1", "archive", "Red_Library_Ambience_1/R05-24-Battle Scene.wav", "no freesound copy of its library card, and the voice band is busy through it."),
    ("W15", "commons", "File:Soldiers Complete Tank Live Fire Training NiulEmTbG 0.webm", "one shot in 76 s, and the voice band is busy for most of it."),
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
    """source:id of a manifest entry from refs2/ to refs8/, read from its page URL."""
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
    for path in (PRIOR_MANIFEST2, PRIOR_MANIFEST3, PRIOR_MANIFEST4, PRIOR_MANIFEST5, PRIOR_MANIFEST6, PRIOR_MANIFEST7):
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
    for attempt in range(6):
        try:
            with urllib.request.urlopen(req, timeout=300) as r:
                final = urllib.parse.urlparse(r.geturl()).hostname or ""
                if not any(final == h or final.endswith("." + h) for h in DOWNLOAD_HOSTS):
                    sys.exit("redirected to refused host: %s" % final)
                data = r.read(MAX_BYTES + 1)
            break
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            if attempt == 5:
                sys.exit("download failed %s: %s" % (url, e))
            # Wikimedia's upload host answers 429 under load; it asks for a slower client, so wait well past it.
            time.sleep(150 if getattr(e, "code", 0) == 429 else 10 * (attempt + 1))
    if not data or len(data) > MAX_BYTES:
        sys.exit("empty or too large: %s" % url)
    with open(dest, "wb") as f:
        f.write(data)


def transcoded(cid, c):
    return cid.startswith("File:") and (c.get("size") or 0) > MAX_BYTES


def fetch_original(cid, c, orig):
    if not transcoded(cid, c):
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
    ext = ".transcode" if transcoded(cid, c) else (os.path.splitext(urllib.parse.urlparse(c["download"]).path)[1].lower() or ".bin")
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
    # Loudest spans by mean energy: an aircraft's pass, where there are no sharp onsets to find.
    import math as _m
    n = int(25 / 0.05)
    if len(db) > n:
        e = [10 ** (d / 10) for d in db]
        sums, acc = [], sum(e[:n])
        for i in range(len(e) - n):
            sums.append((acc, i)); acc += e[i + n] - e[i]
        picked = []
        for v, i in sorted(sums, reverse=True):
            if all(abs(i - j) >= n for j in picked):
                picked.append(i)
                print("  loud %.1f-%.1f: %.1f dBFS mean, voice band busy %d%%" % (i * 0.05, i * 0.05 + 25, 10 * _m.log10(v / n),
                                                                               100 * busy(path, i * 0.05, i * 0.05 + 25)))
            if len(picked) >= 3:
                break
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
            print("  span %.1f-%.1f: %d onsets, voice band busy %d%%" % (start, start + span, k, 100 * busy(path, start, start + span)))
        if len(seen) >= top:
            break


def loudest_span(path, span=CLIP_SECONDS):
    """The loudest `span` seconds of a file by mean energy in 50 ms windows, or None when the file is no longer than that."""
    import array
    rate, win = 8000, 400
    r = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", path, "-vn", "-map", "0:a:0", "-ac", "1", "-ar", str(rate),
                        "-f", "s16le", "-"], capture_output=True, timeout=600)
    a = array.array("h", r.stdout)
    e = [sum(x * x for x in a[i:i + win]) / win for i in range(0, len(a) - win, win)]
    n = int(span / 0.05)
    if len(e) <= n + 2:
        return None
    acc = sum(e[:n]); best = (acc, 0)
    for i in range(len(e) - n):
        acc += e[i + n] - e[i]
        best = max(best, (acc, i + 1))
    t0 = round(best[1] * 0.05, 2)
    return (t0, t0 + span)


def busy(path, t0, t1):
    """Share of 50 ms windows in t0..t1 whose 300-3000 Hz level is within 12 dB of the span's loud end, outside a second
    after each sharp onset. Narration or talk keeps it high (over about 40 %); shots with quiet between keep it low. A
    rough sign only: it cannot hear words, and a long rumble or engine also reads as busy."""
    import array, math
    rate, win = 8000, 400
    r = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-ss", "%.2f" % t0, "-to", "%.2f" % t1, "-i", path, "-vn", "-map", "0:a:0",
                        "-ac", "1", "-ar", str(rate), "-af", "highpass=f=300,lowpass=f=3000", "-f", "s16le", "-"],
                       capture_output=True, timeout=300)
    a = array.array("h", r.stdout)
    db = [20 * math.log10(((sum(x * x for x in a[i:i + win]) / win) ** 0.5 + 1) / 32768) for i in range(0, len(a) - win, win)]
    if len(db) < 20:
        return 0.0
    loud = sorted(db)[int(len(db) * 0.95)]
    skip = set()
    for i in range(20, len(db)):
        if db[i] - sorted(db[i - 20:i])[10] >= 15:
            skip.update(range(i, i + 20))
    keep = [d for i, d in enumerate(db) if i not in skip]
    return sum(1 for d in keep if d > loud - 12 and d > -50) / max(1, len(keep))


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

# Levelling. Each clip gets one plain gain, never a limiter: towards LEVEL_LUFS integrated, stopped where the true peak
# of the encoded MP3 would pass PEAK_CEILING. A clip stopped by its peak is "peak-capped" and sounds quieter than the rest.
LEVEL_LUFS = -18.0
PEAK_CEILING = -1.0


def loudness(path):
    """(integrated LUFS, true peak dBTP) of one file, by ffmpeg's ebur128 filter."""
    r = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-i", path, "-vn", "-map", "0:a:0", "-af", "ebur128=peak=true",
                        "-f", "null", "-"], capture_output=True, text=True, timeout=600)
    tail = r.stderr[r.stderr.rfind("Summary:"):]
    i = re.search(r"I:\s+(-?[\d.]+|-inf) LUFS", tail)
    p = re.search(r"Peak:\s+(-?[\d.]+|-inf) dBFS", tail)
    if not (i and p):
        sys.exit("loudness not measured: %s\n%s" % (path, r.stderr[-400:]))
    f = lambda x: -99.0 if x == "-inf" else float(x)
    return f(i.group(1)), f(p.group(1))


def true_peak(path):
    return loudness(path)[1]


def level_to(src, dest, span):
    """Cut span from src to a WAV, level it with one gain, encode MP3 to dest, and measure the MP3 itself."""
    wav = dest + ".wav"
    cut = ["-ss", "%.2f" % span[0], "-to", "%.2f" % span[1]] if span else []
    r = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", src] + cut + ["-vn", "-map", "0:a:0", "-map_metadata", "-1",
                        "-c:a", "pcm_s24le", wav], capture_output=True, text=True, timeout=300)
    if r.returncode != 0:
        sys.exit("ffmpeg failed on %s: %s" % (src, r.stderr[-300:]))
    lufs, peak = loudness(wav)
    gain = min(LEVEL_LUFS - lufs, PEAK_CEILING - 0.5 - peak)
    for _ in range(6):
        r = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", wav, "-af", "volume=%.2fdB" % gain,
                            "-c:a", "libmp3lame", "-q:a", "2", dest], capture_output=True, text=True, timeout=300)
        if r.returncode != 0:
            sys.exit("ffmpeg failed on %s: %s" % (wav, r.stderr[-300:]))
        out_lufs, out_peak = loudness(dest)
        if out_peak <= PEAK_CEILING:
            break
        gain -= out_peak - PEAK_CEILING + 0.2
    else:
        sys.exit("true peak still over %.1f dBTP: %s" % (PEAK_CEILING, dest))
    os.remove(wav)
    capped = out_lufs < LEVEL_LUFS - 0.7
    print("   level %s: %.1f LUFS -> %.1f LUFS, gain %+.1f dB, true peak %.1f dBTP%s" % (
        os.path.basename(dest), lufs, out_lufs, gain, out_peak, " peak-capped" if capped else ""))
    return {"gain_db": round(gain, 2), "lufs": round(out_lufs, 1), "true_peak_dbtp": round(out_peak, 1), "peak_capped": capped}


def extra(row, n):
    """The clip's aircraft, match and kind fields. Every clip in an air row must name its aircraft."""
    x = dict(EXTRA.get((row, n), {}))
    if ROWS[row][2].startswith("air:"):
        x.setdefault("aircraft", ROW_AIRCRAFT.get(row))
        if not x["aircraft"]:
            sys.exit("%s-%d: name its aircraft in ROW_AIRCRAFT or EXTRA" % (row, n))
    return x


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
        auto = best_span == "auto" or (not best_span and c.get("duration") and c["duration"] > CLIP_SECONDS + 1)
        distance = distance or distance_of(c["title"] + " " + c["text"])
        name = "%s-%d-%s%s.mp3" % (row, n, source, slug(source, cid))
        orig = orig_path(row, source, cid, c)
        if not (os.path.exists(orig) and os.path.getsize(orig) > 0):
            # The same file may already be here under another row: use it rather than download it again.
            other = [q for q in (orig_path(r, source, cid, c) for r in ROWS) if os.path.exists(q) and os.path.getsize(q) > 0]
            if other:
                shutil.copyfile(other[0], orig)
            else:
                fetch_original(cid, c, orig)
                time.sleep(1.0)
        if auto:
            # No span chosen by ear: take the loudest 30 s by mean level, which for an aircraft is its pass.
            best_span = loudest_span(orig)
            if best_span:
                note += " Span chosen by level (the loudest %d s), not by ear." % CLIP_SECONDS
        dest = os.path.join(REFS, name)
        lv = level_to(orig, dest, best_span)
        pr = probe(dest)
        if pr["duration"] > CLIP_SECONDS + 1:
            sys.exit("converted file longer than %d s: %s" % (CLIP_SECONDS, name))
        if best_span:
            note += " Cut here: %.2f to %.2f s of the original." % tuple(best_span)
        if c["download"].lower().endswith((".webm", ".ogv", ".mp4", ".mpg", ".mpeg")):
            note += " Sound track of a video."
        entries.append({
            "row": row, "era": era, "nation": nation, "family": family, "equipment": equipment, "exact": exact,
            **({} if exact else {"standIn": True}), **extra(row, n),
            "page": c["page"], "title": c["title"], "author": c["author"], "licence": c["licence"],
            "duration_s": round(pr["duration"], 2), "file": name, "note": note, "distance": distance, **lv,
        })
        licence_urls[name] = c["licence_url"]
        sources[name] = {"url": c["page"], "author": c["author"], "licence": c["licence"], "licence_url": c["licence_url"],
                         "title": c["title"], "text": c["text"]}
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
        lv = level_to(os.path.join(HERE, d, fname), os.path.join(REFS, name), None)
        entries.append({
            "row": row, "era": era, "nation": nation, "family": family, "equipment": equipment, "exact": False,
            "standIn": True, **extra(row, n), "page": e0["page"], "title": e0["title"], "author": e0["author"], "licence": e0["licence"],
            "duration_s": round(probe(os.path.join(REFS, name))["duration"], 2), "file": name, **lv,
            "note": "Carried over. " + note, "distance": e0.get("distance") if e0.get("distance") in DISTANCE_RANK else "unknown",
            "carried_from": d + "/" + fname,
        })
        licence_urls[name] = LICENCE_LINKS[e0["licence"]]
        sources[name] = {"url": e0["page"], "author": e0["author"], "licence": e0["licence"], "licence_url": LICENCE_LINKS[e0["licence"]],
                         "title": e0["title"], "text": "carried from %s/%s || %s" % (d, fname, e0.get("note", ""))}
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
        "# Audition recordings, eighth pass: the pools with only one or two takes",
        "",
        "`npm run audit:sound` on 2026-12-06 showed 17 pools with only 1 or 2 takes, so the same recording repeats within a",
        "minute (issue #249). This pass looked for at least four new candidates for each. The table under *Pools* says which",
        "rows feed which pool and how many candidates each pool got. Labelled stand-ins are used where no recording of the",
        "real thing was found (Dave, 2026-12-05). The `Stand-in` column says which, and `equipment` says what the clip really is.",
        "",
        "Nobody has listened to these yet. They were chosen from titles, descriptions and a level scan, which finds sharp onsets",
        "and the loudest spans but cannot hear. The scan also gives a rough voice-band measure (`busy`), but an engine or a",
        "rumble reads as busy too, so it only flags spans to check. Notes say where voices, music or an announcer are likely.",
        "Dave to judge each by ear.",
        "",
        "A clip from a longer file is cut to the span in its note: chosen from the scan, or, where the note says so, the loudest",
        "30 s by mean level (for an aircraft, its pass). No clip is longer than 30 s. Each clip is levelled with one plain gain",
        "toward -18 LUFS, held down so the encoded MP3's true peak is at or below -1 dBTP; no limiter or compressor. The",
        "manifest gives each clip's gain, loudness and true peak. MP3 is libmp3lame -q:a 2. Originals stay in `orig/`, which git",
        "ignores. `distance` comes from the description, or is set by hand; it is not a measurement. Anything describing",
        "incoming fire, distress or AI-made sound was rejected in code.",
        "",
        "Each clip's source URL, author and licence are in `sources.json` as well, with the source's own description.",
        "",
    ] + ([
        "Clips marked *Carried over* are earlier picks, filed again under a new row and levelled the same way. Their credit is",
        "the earlier entry's.",
        "",
    ] if CARRIED else []) + [
        "## Pools",
        "",
        "| Pool (`npm run audit:sound`) | Takes before | Rows | New candidates |",
        "|---|---|---|---|",
    ]
    for pool, before, rows, test in POOLS:
        got = sum(1 for e in entries if e["row"] in rows and test(e))
        lines.append("| %s | %s | %s | %d%s |" % (pool, before, ", ".join(rows), got, "" if got >= 4 else " (see its row's note)"))
    lines += [
        "",
        "## Clips",
        "",
        "| File | Row | Distance | What it is | Stand-in | Aircraft | Licence | Seconds | Author | Source | Notes |",
        "|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for e in entries:
        lic = "[%s](%s)" % (e["licence"], licence_urls[e["file"]])
        lines.append("| %s | %s | %s | %s | %s | %s | %s | %.1f | %s | %s | %s |" % (
            e["file"], e["row"], e["distance"], cell(e["equipment"]), "no" if e["exact"] else "yes", e.get("aircraft", ""), lic,
            e["duration_s"], cell(e["author"]), e["page"], cell(e["note"])))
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
    # Output file -> (source, id) of its pick. An archive entry's own key is its title, not the file path TAGS_ONLY uses.
    pick_of = {"%s-%d-%s%s.mp3" % (row, n, source, slug(source, cid)): (source, cid) for row, n, source, cid, *_ in PICKS}
    bad = 0
    for e in entries:
        path = os.path.join(REFS, e["file"])
        pr = probe(path) if os.path.exists(path) and os.path.getsize(path) > 0 else None
        lic = re.match(r"^(CC0 1\.0|Public domain|CC BY \d\.\d|CC BY-SA \d\.\d)$", e["licence"])
        src_rec = sources.get(e["file"]) or {}
        hard, _ = flags(e["title"] + " " + e["equipment"] + " " + src_rec.get("text", ""))
        hard = [w for w in hard if w not in TAGS_ONLY.get(pick_of.get(e["file"]), ())]
        carried = e.get("carried_from")
        if carried:
            src = os.path.join(HERE, carried)
            dup = not os.path.exists(src)
        else:
            dup = entry_key(e) in skip
        ok = bool(pr and pr["codec"] == "mp3" and "mp3" in pr["format"] and abs(pr["duration"] - e["duration_s"]) < 0.05
                  and lic and not hard and not dup and src_rec.get("url") == e["page"] and src_rec.get("author") == e["author"]
                  and src_rec.get("licence") == e["licence"] and (not ROWS[e["row"]][2].startswith("air:") or e.get("aircraft"))
                  and e.get("standIn", False) == (not e["exact"])
                  and e["distance"] in DISTANCE_RANK and (e["duration_s"] <= CLIP_SECONDS + 1 or bool(carried)))
        tp = true_peak(path) if pr else 99
        if tp > PEAK_CEILING + 0.05:
            ok = False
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
