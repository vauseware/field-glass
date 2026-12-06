#!/usr/bin/env python3
"""Find and fetch freely licensed recordings for the silent and thin sound pools: seventh pass.

`npm run audit:sound` on 2026-12-05 shows nine silent pools and 33 thin ones. This pass searches every one: Japanese
small arms (JP1, JP2), big explosions (X2), aircraft by type (A2, A3, A5 to A8), black-powder naval, small-arms and
field-gun fire (BP1 to BP3), the thin World War rows, and horses at the gallop (HV). Labelled stand-ins are fine where
no exact recording exists (Dave, 2026-12-05). Unlike earlier passes, every clip is levelled here (see LEVEL_LUFS).

  python3 -I fetch_refs7.py search [row ...]        run every query in ROWS, cache to candidates7.json
  python3 -I fetch_refs7.py q <fs|commons|archive|ia> "<query>"   one ad-hoc query, printed, not cached
  python3 -I fetch_refs7.py show <row> [regex] [all]  print cached candidates for a row
  python3 -I fetch_refs7.py info <source> <id>      print full text of one candidate
  python3 -I fetch_refs7.py brief <source> <id> ... one line per candidate
  python3 -I fetch_refs7.py pull [row ...]          download the originals of PICKS into refs7/orig/, uncut
  python3 -I fetch_refs7.py scan <file> ...         level scan: sharp onsets, and the 30 s spans with the most
  python3 -I fetch_refs7.py fetch                   download PICKS into refs7/, cut, level, convert, write manifest
  python3 -I fetch_refs7.py verify                  re-check refs7/ against its manifest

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
REFS = os.path.join(HERE, "refs7")
ORIG = os.path.join(REFS, "orig")
CANDIDATES = os.path.join(HERE, "candidates7.json")
PRIOR_MANIFEST = os.path.join(HERE, "refs", "manifest.json")
PRIOR_MANIFEST2 = os.path.join(HERE, "refs2", "manifest.json")
PRIOR_MANIFEST3 = os.path.join(HERE, "refs3", "manifest.json")
PRIOR_MANIFEST4 = os.path.join(HERE, "refs4", "manifest.json")
PRIOR_MANIFEST5 = os.path.join(HERE, "refs5", "manifest.json")
PRIOR_MANIFEST6 = os.path.join(HERE, "refs6", "manifest.json")
SOURCES = os.path.join(REFS, "sources.json")
UA = "sound-ref-fetch/0.7"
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

# row: (era, nation, family, freesound queries, commons queries). Row ids match the audition page (index.html WWROWS);

# row: (era, nation, family, freesound queries, commons queries). Row ids match the audition page (index.html WWROWS).
# New rows this pass: JP1, JP2, X2, A6, A7, A8, BP1, BP2, BP3, UK4, W13, W14, HV. The rest add takes to existing rows.
WW2, WW1, BP = "ww2", "great-war", "black powder"
ROWS = {
    "JP1": (WW2, "JP", "volley: Arisaka Type 38 and Type 99 rifles, massed or distant",
            ["arisaka", "type 99 rifle", "type 38 rifle", "japanese rifle", "bolt action rifle volley", "rifle volley distant",
             "bolt action rifle distant", "rifles firing distant", "rifle range distant", "volley fire rifles", "mauser rifle distant",
             "bolt action rifle shots", "rifle salute volley"],
            ["Arisaka rifle firing", "rifle volley salute", "Lee-Enfield firing"]),
    "JP2": (WW2, "JP", "mg: Type 96 and Type 99 light MG, Type 92 heavy MG",
            ["type 92 machine gun", "type 96 machine gun", "japanese machine gun", "hotchkiss machine gun", "machine gun distant",
             "light machine gun distant", "machine gun burst distant", "bren gun", "machine gun range", "slow machine gun"],
            ["Type 92 heavy machine gun", "Hotchkiss machine gun firing", "Bren gun firing"]),
    "X2": ("all eras", "", "blast: WW1 and WW2 aerial bombs, Somme mines; demolition, quarry and ordnance-disposal stand-ins",
           ["bomb explosion distant", "aerial bomb", "bombing distant", "big explosion distant", "huge explosion", "demolition explosion",
            "quarry blast", "mine blast", "controlled detonation", "explosive ordnance disposal", "eod detonation", "ordnance disposal",
            "detonation distant", "explosion far", "blasting", "building demolition", "rock blasting", "tnt explosion",
            "large explosion", "dynamite"],
           ["controlled detonation", "explosive ordnance disposal detonation", "World War II bomb detonated", "B-52 bombing", "quarry blast", "Blindgänger Sprengung"]),
    "A2": (WW2, "DE", "air: Junkers Ju 87 Stuka",
           ["ju 87", "ju87", "stuka", "junkers", "stuka dive", "stuka siren", "jumo 211", "jericho trumpet"],
           ["Junkers Ju 87"]),
    "A3": (WW2, "US", "air: Republic P-47 Thunderbolt",
           ["p-47", "p47", "thunderbolt", "p-47 thunderbolt", "r-2800", "double wasp", "republic p-47"],
           ["P-47 Thunderbolt"]),
    "A5": (WW2, "DE", "air: Focke-Wulf Fw 190 (and Bf 109)",
           ["fw 190", "fw190", "focke wulf", "focke-wulf", "bmw 801", "bf 109", "messerschmitt", "buchon", "me 109"],
           ["Fw 190", "Messerschmitt Bf 109"]),
    "A6": (WW2, "US", "air: Grumman F4F Wildcat (FM-2) and F6F Hellcat; radial stand-ins",
           ["wildcat", "f4f", "fm-2", "fm2 wildcat", "grumman", "hellcat", "f6f", "avenger", "tbm avenger", "radial engine flyby",
            "radial engine", "warbird radial", "t-6 texan", "harvard flyby", "warbird flyby"],
           ["F4F Wildcat", "F6F Hellcat", "TBM Avenger"]),
    "A7": (WW2, "US", "air: Vought F4U Corsair; radial stand-ins",
           ["corsair", "f4u", "f4u corsair", "vought", "fg-1d", "corsair flyby", "r-2800", "double wasp", "radial fighter",
            "sea fury", "bearcat"],
           ["F4U Corsair"]),
    "A9": (WW1, "", "air: WW1 day bombers, Breguet 14 and DH-9; WW1 aero-engine stand-ins",
           ["breguet 14", "breguet", "dh9", "dh-9", "de havilland dh9", "dh4", "dh-4", "liberty engine", "ww1 aircraft",
            "ww1 plane", "biplane flyby", "rotary engine", "sopwith", "se5a", "bristol fighter", "fokker d7", "fokker dr1",
            "shuttleworth", "old warden", "first world war aircraft", "vintage biplane", "le rhone", "gnome rotary"],
           ["Shuttleworth Collection", "World War I aircraft flying", "Bristol F.2B Fighter"]),
    "A10": (WW2, "DE", "air: Junkers Ju 88; twin-engine bomber stand-ins (B-25, He 111 / CASA 2.111, Mosquito)",
            ["ju 88", "ju88", "junkers", "heinkel", "he 111", "casa 2.111", "b-25", "b25 mitchell", "mitchell bomber",
             "twin engine bomber", "bomber flyby", "a-26 invader", "b-26 marauder", "mosquito", "bomber engine", "bomber overhead"],
            ["Junkers Ju 88", "CASA 2.111", "B-25 Mitchell"]),
    "A11": (WW2, "US", "air: Curtiss P-40 Warhawk (Allison V-1710); P-39 and Allison stand-ins",
            ["p-40", "p40", "warhawk", "kittyhawk", "tomahawk p40", "curtiss", "p-39", "airacobra", "p-63", "kingcobra",
             "allison v-1710", "allison engine", "p-38", "lightning p38"],
            ["P-40 Warhawk", "P-39 Airacobra"]),
    "A8": ("ww2", "UK", "air: Hawker Typhoon (Napier Sabre); Tempest, Sea Fury and Merlin stand-ins",
           ["typhoon hawker", "hawker typhoon", "napier sabre", "hawker tempest", "tempest", "sea fury", "hawker sea fury",
            "hawker hurricane", "hurricane flyby", "spitfire", "spitfire flyby", "merlin engine", "griffon", "mustang flyby",
            "p-51 flyby", "p51 mustang"],
           ["Hawker Typhoon", "Hawker Sea Fury", "Hawker Hurricane", "Supermarine Spitfire flypast"]),
    "BP1": (BP, "", "heavy: black-powder ship and fort guns, flintlock and percussion",
            ["cannon salute", "ship cannon", "naval cannon", "uss constitution", "tall ship cannon", "cannon fire ship", "ship broadside",
             "fort cannon", "cannon firing", "cannon shot distant", "cannon distant", "black powder cannon", "civil war cannon",
             "muzzle loading cannon", "cannon boom", "cannon harbour", "cannon harbor", "signal cannon", "noon gun", "one o'clock gun",
             "parrott rifle", "columbiad", "carronade", "kanone", "kanonenschuss", "salut kanone"],
            ["USS Constitution salute", "USS Constitution underway", "ship cannon salute", "Fort McHenry cannon", "noon gun", "Castillo de San Marcos cannon firing"]),
    "BP2": (BP, "", "volley: musket and rifle-musket volleys, massed, at distance",
            ["musket volley", "musket fire", "muskets", "musketry", "black powder volley", "reenactment volley", "civil war volley",
             "revolutionary war musket", "flintlock", "brown bess", "springfield 1861", "enfield 1853", "rifle musket",
             "muzzleloader", "black powder rifle", "musket distant", "battle reenactment", "skirmish muskets"],
            ["musket volley", "Civil War reenactment", "Revolutionary War reenactment", "musketry demonstration"]),
    "BP3": (BP, "", "gun: black-powder field guns, 6- and 12-pounders, at distance",
            ["cannon", "field cannon", "civil war cannon", "napoleon cannon", "12 pounder", "6 pounder", "cannon fire distant",
             "artillery reenactment", "cannon reenactment", "cannon blast", "cannon shot", "black powder cannon", "mountain howitzer",
             "kanone", "canon", "cannon battery", "cannons firing"],
            ["Civil War cannon firing", "living history artillery", "reenactment cannon", "Napoleonic artillery"]),
    "US5": (WW2, "US", "gun: US 105 mm M2 howitzer and field guns",
            ["105mm howitzer", "m101 howitzer", "m2a1 howitzer", "howitzer salute", "salute battery", "75mm pack howitzer",
             "pack howitzer", "155mm long tom", "field artillery salute", "howitzer firing"],
            ["M101 howitzer firing", "75mm pack howitzer salute", "salute battery howitzer"]),
    "UK3": (WW2, "UK", "gun: Ordnance QF 25-pounder",
            ["25 pounder", "25-pounder", "25 pdr", "qf 25", "royal artillery", "gun salute london", "royal salute", "kings troop",
             "13 pounder", "field gun salute"],
            ["25-pounder firing", "Royal Gun Salute", "King's Troop Royal Horse Artillery"]),
    "UK4": (WW2, "UK", "gun: British tank guns (QF 6-pounder, 75 mm, 17-pounder)",
            ["sherman firefly", "churchill tank", "cromwell tank", "comet tank", "6 pounder", "17 pounder", "tank gun firing",
             "tank firing", "centurion tank", "tank shot"],
            ["Sherman Firefly firing", "Centurion tank firing", "Tankfest"]),
    "US7": (WW2, "US", "heavy: US naval 5-inch guns and salvos",
            ["naval gun", "5 inch gun", "5-inch gun", "battleship guns", "destroyer gun", "naval gunfire", "ship gun firing",
             "navy gun", "deck gun", "16 inch guns", "naval artillery"],
            ["5-inch gun firing", "USS Iowa firing", "naval gunfire support", "Mark 45 5-inch gun live fire"]),
    "DE1": (WW2, "DE", "volley: Karabiner 98k and Gewehr 98",
            ["k98", "kar98", "mauser 98", "mauser rifle", "karabiner", "gewehr 98", "mauser", "bolt action rifle volley", "rifle salute"],
            ["Karabiner 98k firing", "Mauser rifle firing"]),
    "DE2": (WW2, "DE", "mg: MG 42 and MG 34, distant",
            ["mg42", "mg 42", "mg3", "mg 3", "mg34", "mg 34", "mg3 machine gun", "maschinengewehr", "konekivääri", "m53 machine gun",
             "machine gun distant", "machine gun far"],
            ["MG3 firing", "MG 42 firing"]),
    "W13": (WW1, "FR", "volley: Lebel and Berthier rifles",
            ["lebel", "lebel rifle", "berthier", "french rifle", "fusil", "fusil lebel", "8mm lebel", "bolt action rifle"],
            ["Lebel rifle firing"]),
    "W7": (WW1, "FR,US", "mg: Chauchat and Hotchkiss",
           ["chauchat", "hotchkiss", "hotchkiss machine gun", "m1914 hotchkiss", "french machine gun", "air cooled machine gun",
            "machine gun slow"],
           ["Hotchkiss M1914 firing", "Chauchat firing"]),
    "UK1": ("both wars", "UK", "volley: Lee-Enfield",
            ["lee enfield", "lee-enfield", "smle", "enfield no4", "no 4 rifle", "303 rifle", ".303", "enfield rifle", "mad minute"],
            ["Lee-Enfield firing", "Lee-Enfield volley"]),
    "W2": (WW1, "UK", "mg: Vickers",
           ["vickers", "vickers machine gun", "vickers gun", "water cooled machine gun", "maxim", "maxim gun", "pkm distant"],
           ["Vickers machine gun", "Maxim gun firing"]),
    "W3": (WW1, "UK", "mg: Lewis gun",
           ["lewis gun", "lewis machine gun", "lewis", "bren", "light machine gun", "lmg burst"],
           ["Lewis gun firing"]),
    "W6": (WW1, "US", "volley: Springfield M1903",
           ["springfield 1903", "m1903", "springfield rifle", "1903 springfield", "30-06 rifle", "rifle salute", "three volley",
            "21 gun salute rifles", "volley salute"],
           ["M1903 Springfield", "three-volley salute"]),
    "W5": (WW1, "FR", "gun: French 75 mm Mle 1897",
           ["french 75", "canon de 75", "75mm field gun", "75 mm", "1897 field gun", "soixante-quinze", "canon 75", "field gun"],
           ["Canon de 75 modèle 1897", "French 75 firing"]),
    "W14": (WW1, "", "gun: WW1 tank guns (6-pounder, Renault 37 mm), stand-ins",
            ["6 pounder", "37mm", "37 mm gun", "small cannon", "tank gun", "light tank gun", "salute cannon small",
             "signal cannon", "renault ft"],
            ["37mm gun firing", "6-pounder gun", "Renault FT"]),
    "HV": ("common", "", "hooves: many horses at the gallop, cavalry charge, distant",
           ["horses galloping", "horse gallop", "herd galloping", "galloping horses", "horses running", "cavalry charge",
            "horses stampede", "horse race", "horse racing", "wild horses", "horses trotting group", "polo horses",
            "horses distant", "hooves", "galloping"],
           ["cavalry charge", "horses galloping", "Household Cavalry", "horse race"]),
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
    "X2": (ARCHIVE_GUN_ITEMS, r"bomb|explo|blast|dynamite|demoli"),
    "BP1": (ARCHIVE_GUN_ITEMS, r"cannon|ship gun|naval"),
    "BP2": (ARCHIVE_GUN_ITEMS, r"musket|volley|flintlock|black ?powder"),
    "BP3": (ARCHIVE_GUN_ITEMS, r"cannon"),
    "HV": (ARCHIVE_ANIMAL_ITEMS, r"gallop|horses|stampede|cavalry|herd"),
    "A6": (ARCHIVE_AIR_ITEMS, r"wildcat|hellcat|grumman|radial|prop|fighter"),
    "A7": (ARCHIVE_AIR_ITEMS, r"corsair|radial|prop|fighter"),
    "A8": (ARCHIVE_AIR_ITEMS, r"typhoon|tempest|spitfire|hurricane|mustang|p.?51|fighter"),
    "JP1": (ARCHIVE_GUN_ITEMS, r"rifle|volley|japan"),
    "JP2": (ARCHIVE_GUN_ITEMS, r"machine|japan|nambu"),
}
IA_QUERIES = {
    "X2": ["bomb explosion", "controlled detonation", "demolition explosion"],
    "BP1": ["cannon salute", "USS Constitution", "cannon firing"],
    "BP2": ["musket volley", "musket firing"],
    "BP3": ["cannon firing reenactment"],
    "HV": ["horses galloping", "cavalry charge"],
    "A6": ["Wildcat airplane", "Hellcat flyby"], "A7": ["Corsair flyby"], "A8": ["Typhoon aircraft", "Spitfire flyby"],
}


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
SCAN = ("Span chosen by a level scan (fetch_refs7.py scan): sharp onsets with quiet between them. Not heard; Dave to judge by ear.")
USC = "USC Cinema / Sunset Editorial film sound-effects library via craigsmith (likely 1940s-60s optical track); date and place unknown."
JFILM = ("'Enemy Weapons: Japanese Army', a restricted WWII US Army Signal Corps training film (Commons, public domain). It "
         "demonstrates captured Japanese weapons firing, with narration over much of it. ")
VEIT = ("Paine Field, Everett WA (Flying Heritage Collection days). Camera sound, not heard here: an air-show announcer or crowd "
        "may be in it; Dave to judge.")
HAHN = ("LEJ.approach on YouTube, CC BY 3.0, via Commons. Air-show camera sound: the announcer or music may be in it; Dave "
        "to judge.")
PICKS = [
    # JP1: Japanese rifles. One real Japanese rifle (USC, type not named) and the training film; the rest are distant bolt-action stand-ins.
    ("JP1", 1, "freesound", "675660", "Japanese rifle shot (type not named, likely Arisaka), with birds", True, None, None, USC),
    ("JP1", 2, "commons", 'File:" ENEMY WEAPONS -- JAPANESE ARMY " RESTRICTED WWII INFANTRY TRAINING FILM NAMBU MACHINEGUN 11854.webm',
     "Captured Japanese small arms firing, 1940s training film", True, None, (120.0, 150.0), JFILM + "This span has single shots with the "
     "quietest voice band in the film, so it is likely rifle fire. " + SCAN),
    ("JP1", 3, "commons", 'File:" ENEMY WEAPONS -- JAPANESE ARMY " RESTRICTED WWII INFANTRY TRAINING FILM NAMBU MACHINEGUN 11854.webm',
     "Captured Japanese small arms firing, 1940s training film, second span", True, None, (360.0, 390.0), JFILM + SCAN),
    ("JP1", 4, "freesound", "438570", "Low, muffled rifle shots in the distance, rifle not named", False, "distant", None, USC),
    ("JP1", 5, "freesound", "438573", "Single rifle blast in the distance, rifle not named", False, "distant", None, USC),
    ("JP1", 6, "freesound", "675658", "Distant rifle shot with long reverb, rifle not named", False, "distant", None, USC),
    ("JP1", 7, "freesound", "675661", "Rifle shot in the mountains with reverb, rifle not named", False, "medium", None, USC),
    ("JP1", 8, "freesound", "438582", "Heavy rifle cracks, steady rhythm, rifle not named", False, None, None, USC),
    # JP2: Japanese machine guns. Two real sources, both with voices likely; Bren stand-ins (the Type 96 and 99 were of the same
    # magazine-fed type) and a slow machine gun for the Hotchkiss-derived Type 92.
    ("JP2", 1, "commons", 'File:" ENEMY WEAPONS -- JAPANESE ARMY " RESTRICTED WWII INFANTRY TRAINING FILM NAMBU MACHINEGUN 11854.webm',
     "Captured Japanese machine guns firing (Nambu), 1940s training film", True, None, (315.2, 345.2), JFILM + "The span with the most "
     "onsets, likely bursts. " + SCAN),
    ("JP2", 2, "commons", 'File:" ENEMY WEAPONS -- JAPANESE ARMY " RESTRICTED WWII INFANTRY TRAINING FILM NAMBU MACHINEGUN 11854.webm',
     "Captured Japanese machine guns firing (Nambu), 1940s training film, second span", True, None, (551.6, 581.6), JFILM + SCAN),
    ("JP2", 3, "commons", "File:Nampo hodo (7).webm", "Japanese newsreel, 1942, with Type 99 light and Type 92 heavy machine guns in shot",
     True, None, (438.0, 468.0), "Nampo hodo No. 7 (Southern Area News), Nippon Eigasha, 1942 (Commons, public domain in Japan and the US). "
     "The only real Type 92 and Type 99 sound found, but the newsreel has narration and music over most of it; this span has "
     "the most shots. Likely unusable for the no-voices rule; Dave to judge. " + SCAN),
    ("JP2", 4, "freesound", "675598", "Machine gun fire, not close, dull; gun not named", False, "medium", None, USC),
    ("JP2", 5, "freesound", "854635", "Distant machine gun firing, probably M240", False, "distant", None,
     "qubodup, from a US government B-roll (public domain)."),
    # X2: big explosions. No real WW1 mine or WW2 aerial bomb going off was found; these are real blasts, labelled.
    ("X2", 1, "commons", "File:UXO Detonation Video 10-23-2020.webm", "Unexploded ordnance destroyed on the beach, Cape Hatteras, 2020",
     False, None, None, "Cape Hatteras National Seashore (US National Park Service), 23 Oct 2020, public domain. Old ordnance washed up "
     "on the beach, blown in place by an EOD team: the nearest thing found to an old bomb going off."),
    ("X2", 2, "freesound", "35643", "Explosion heard through thick fog, Vale of Belvoir, about 1988", False, "distant", None,
     "sandyrb: 'a recording of an actual explosion' in Leicestershire, UK. Type of charge not given."),
    ("X2", 3, "freesound", "438538", "Bomb exploding in the distance, massive burst and echo", False, "distant", (1.4, 31.4), USC + " " + SCAN),
    ("X2", 4, "freesound", "675609", "Bombardment with distant explosions", False, "distant", (25.9, 55.9), USC + " The quieter of the two "
     "busy spans. " + SCAN),
    ("X2", 5, "freesound", "196633", "Demolition of a block of flats, Hull, 2013: a distant block, then a near one", False, None, (12.0, 31.0),
     "Sonic-ranger, Orchard Park flats, 11 Aug 2013, Zoom H4n. The near blast is a little distorted. Children laugh after it, so "
     "the cut ends early; listen for them at the end. " + SCAN),
    ("X2", 6, "freesound", "584594", "Quarry blast", False, None, (47.0, 59.12),
     "tosha73. The quarry's warning siren sounds before the blast, so the cut starts after it. " + SCAN),
    ("X2", 7, "freesound", "98852", "Implosion of a six-storey building, Greensboro NC, 23 May 2005", False, "distant", (108.0, 138.0),
     "the_toilet_guy, minidisc. Spectators were present: the voice band is busy, so listen for talk. " + SCAN),
    ("X2", 8, "commons", "File:Sprengung Kraftwerk Ensdorf 2024-06-30 (Original Audio).webm",
     "Demolition of the Ensdorf power station chimney and boiler house, Saarland, 30 Jun 2024", False, "distant", (53.3, 83.3),
     "Leismann O, CC BY-SA 4.0, original sound. A string of cutting charges, then the collapse. Spectators may be heard. Sound "
     "track of Commons' transcode, as the original is over the size limit. " + SCAN),
    ("X2", 9, "freesound", "162261", "Mine-clearing line charge (MCLC) detonation, Helmand, Afghanistan", False, None, None,
     "qubodup, from US government B-roll (public domain), Operation Black Sand. A long line of explosive going off at once."),
    ("X2", 10, "freesound", "73005", "Controlled explosion in a railway cutting", False, None, None,
     "Benboncan, stereo field recording, CC BY 4.0. Edited by the recordist."),
    # A2: Ju 87. No Ju 87 flies today and no recording of one was found. Junkers Ju 52 stand-ins, labelled.
    ("A2", 1, "freesound", "128542", "Junkers Ju 52 overhead in rain: stand-in for the Ju 87 (no recording of one exists)", False, None,
     "auto", "reinsamba. A three-engine Junkers, not a Stuka: the nearest German wartime type found."),
    ("A2", 2, "freesound", "256042", "Junkers Ju 52 taking off and climbing away: stand-in for the Ju 87", False, None, "auto",
     "Yle Archive (Finnish broadcaster's sound archive), CC BY 4.0. A 1936 Ju 52."),
    # A3: P-47. John Veit's Paine Field videos (CC0); each pass mixes the P-47 with another type.
    ("A3", 1, "commons", "File:Republic P-47D Thunderbolt & Ilyushin IL-2M3 Shturmovik fly-by - Paine Field USA - Sept 15, 2012.ogv",
     "P-47D Thunderbolt and Il-2 fly-by, Paine Field, 2012", True, None, "auto", "John Veit, CC0. An Il-2 flies with it. " + VEIT),
    ("A3", 2, "commons", "File:Republic P-47D Thunderbolt - and - Ilyusin Il-2M3 Shturmovik fly-by @ Paine Field USA 09-29-2012.ogv",
     "P-47D Thunderbolt and Il-2 fly-by, Paine Field, 29 Sep 2012", True, None, "auto", "John Veit, CC0. " + VEIT),
    ("A3", 3, "commons", "File:Republic Aviation - P-47D Thunderbolt and Hawker Hurricane Mk.XIIA make a fly-by at Paine Field USA May 2012.ogv",
     "P-47D Thunderbolt and Hurricane fly-by, Paine Field, May 2012", True, None, "auto", "John Veit, CC0. " + VEIT),
    ("A3", 4, "commons", "File:P-51D Mustang and P-47D Thunderbolt fly-by Aug 2009 at Paine Field USA.ogv",
     "P-51D and P-47D fly-by, Paine Field, Aug 2009", True, None, "auto", "John Veit, CC0. " + VEIT),
    ("A3", 5, "freesound", "143564", "A-1H Skyraider and P-47D Thunderbolt fly-by in formation", True, None, None,
     "Fight2FlyPhoto, air show, CC BY 3.0."),
    # A5: Bf 109 and Fw 190.
    ("A5", 1, "commons", "File:Republic Aviation - P-47D Thunderbolt -- P-51 Mustang -- Focke-Wulf 190 A-5 start-up and fly-by at Paine Field USA June 2012.ogv",
     "Fw 190 A-5 with a P-47 and a P-51: start-up and fly-by, Paine Field, June 2012", True, None, "auto", "John Veit, CC0. " + VEIT),
    ("A5", 2, "commons", "File:Republic Aviation - P-47D Thunderbolt and Messerachmitt ME 109 start-up and make a fly-by at Paine Field USA 2009 with sound.ogv",
     "Bf 109 (likely a Buchon) with a P-47: start-up and fly-by, Paine Field, 2009", True, None, "auto", "John Veit, CC0. " + VEIT),
    ("A5", 3, "commons", "File:Hahnweide Vintage Air Show 2011 - Messerschmitt Bf-109.ogv", "Bf 109 display, Hahnweide air show, 2011",
     True, None, "auto", HAHN),
    ("A5", 4, "freesound", "143563", "Fw 190 and Bf 109 taxiing", True, None, None, "Fight2FlyPhoto, air show, CC BY 3.0. On the ground, "
     "not in flight."),
    ("A5", 5, "freesound", "142898", "Bf 109 Daimler-Benz engine run-up", True, None, "auto", "Fight2FlyPhoto, CC BY 3.0. On the ground."),
    ("A5", 6, "freesound", "143556", "Fw 190 A-5 with its BMW radial taxiing", True, None, None, "Fight2FlyPhoto, air show, CC BY 3.0. "
     "On the ground."),
    # A6: Wildcat and Hellcat. None found. Grumman radial stand-ins: the TBF Avenger (Wright R-2600), and the P-47's R-2800,
    # the Hellcat's own engine.
    ("A6", 1, "freesound", "437778", "Grumman TBF Avenger engine drone, fly-by: stand-in for the Wildcat and Hellcat", False, None, None, USC),
    ("A6", 2, "freesound", "803093", "Grumman Avenger passing by: stand-in for the Wildcat and Hellcat", False, None, None,
     "designerschoice (Nicholas Judy), Military Aviation Museum, Virginia Beach, CC BY 4.0."),
    ("A6", 3, "commons", "File:Grumman TBF Avenger at Hahnweide Air Show 2013.ogv", "Grumman TBF Avenger display, Hahnweide 2013: "
     "stand-in for the Wildcat and Hellcat", False, None, "auto", HAHN),
    ("A6", 4, "commons", "File:Hahnweide Vintage Air Show 2011 - Grumman TBM-3 Avenger (Sorry For The Static Prop ;)).ogv",
     "Grumman TBM-3 Avenger display, Hahnweide 2011: stand-in for the Wildcat and Hellcat", False, None, "auto", HAHN),
    ("A6", 5, "freesound", "437777", "WWII fighter squadron in formation, steady drone, types not named: stand-in for the Wildcat and Hellcat", False, None, None, USC),
    ("A6", 6, "freesound", "437788", "Many WWII fighters overhead in formation, types not named: stand-in for the Wildcat and Hellcat", False, None, "auto", USC),
    # A7: Corsair.
    ("A7", 1, "commons", "File:Chance Vought F4U Corsair at Hahnweide Air Show 2013.ogv", "F4U Corsair display, Hahnweide 2013", True, None,
     "auto", HAHN),
    ("A7", 2, "freesound", "803094", "F4U Corsair passing by", True, None, None,
     "designerschoice (Nicholas Judy), Military Aviation Museum, Virginia Beach, CC BY 4.0."),
    ("A7", 3, "freesound", "803095", "F4U Corsair and A-1 Skyraider passing by", True, None, None,
     "designerschoice (Nicholas Judy), Military Aviation Museum, Virginia Beach, CC BY 4.0."),
    ("A7", 4, "freesound", "803096", "VF-17 fighter squadron passing by (VF-17 flew Corsairs)", True, None, None,
     "designerschoice (Nicholas Judy), Military Aviation Museum, Virginia Beach, CC BY 4.0. The aircraft type is not named; the "
     "museum flies a Corsair in VF-17 colours."),
    ("A7", 5, "commons", "File:Douglas A-1 Skyraider (F-AZHK) at Hahnweide Air Show 2013.ogv", "Douglas A-1 Skyraider display, Hahnweide "
     "2013: big-radial stand-in for the Corsair", False, None, "auto", HAHN),
    # A8: Typhoon. No Typhoon, Tempest or Sea Fury recording was found. Hawker Hurricane and Spitfire stand-ins, labelled.
    ("A8", 1, "commons", "File:Hawker Hurricane at Hahnweide Air Show 2013.ogv", "Hawker Hurricane display, Hahnweide 2013: stand-in "
     "for the Typhoon", False, None, "auto", HAHN),
    ("A8", 2, "commons", "File:Hawker Hurricane HC-465 Tour de Sky Oulu 2014-08-09 07.webm", "Hawker Hurricane HC-465, Oulu 2014: "
     "stand-in for the Typhoon", False, None, "auto", "Finnish Hurricane HC-465, Tour de Sky, Oulu, 9 Aug 2014. CC BY-SA 4.0: a "
     "share-alike licence. Crowd may be heard."),
    ("A8", 3, "commons", "File:Hawker Hurricane and Supermarine Spitfire start-up and fly-by at Paine Field USA Aug 2010 with sound.ogv",
     "Hurricane and Spitfire start-up and fly-by, Paine Field 2010: stand-in for the Typhoon", False, None, "auto", "John Veit, CC0. " + VEIT),
    ("A8", 4, "commons", "File:Hawker Hurricane and 2 Supermarine Spitfires make a fly-by at Paine Field, WA - Aug 25, 2012.ogv",
     "Hurricane and two Spitfires fly-by, Paine Field 2012: stand-in for the Typhoon", False, None, "auto", "John Veit, CC0. " + VEIT),
    ("A8", 5, "freesound", "276550", "Spitfire flying slowly overhead: stand-in for the Typhoon", False, None, "auto",
     "beerbelly38, CC BY 4.0. Some birds."),
    ("A8", 6, "freesound", "160242", "Spitfire flying by, close: stand-in for the Typhoon", False, None, "auto", "beerbelly38, CC0. Some birds."),
    ("A8", 7, "freesound", "142901", "Two Spitfires (Mk Vc and Mk IXe) fly-by: stand-in for the Typhoon", False, None, "auto",
     "Fight2FlyPhoto, CC BY 3.0."),
    # A9: WW1 day bombers. No Breguet 14 or DH-9 recording was found. Fokker biplane (replica) stand-ins, labelled.
    ("A9", 1, "freesound", "437723", "Squadron of Fokker biplanes in steady level flight: stand-in for Breguet 14 and DH-9 bombers", False,
     None, "auto", USC + " Likely replica aircraft."),
    ("A9", 2, "freesound", "437717", "Fokker biplane in steady flight: stand-in for the WW1 day bombers", False, None, "auto", USC),
    ("A9", 3, "freesound", "437718", "Fokker biplane zooms by: stand-in for the WW1 day bombers", False, None, "auto", USC),
    ("A9", 4, "freesound", "437719", "Fokker biplane zooms by, circles, dives: stand-in for the WW1 day bombers", False, None, None, USC),
    ("A9", 5, "freesound", "437720", "Fokker biplane zooms by, circles and dives: stand-in for the WW1 day bombers", False, None, "auto", USC),
    ("A9", 6, "commons", "File:Curtiss P-40C Tomahawk and Curtiss JN-4d Jenny make a fly-by at Paine Field USA Aug 2009.ogv",
     "Curtiss JN-4D Jenny (a real WW1 trainer, OX-5 engine) with a P-40C: stand-in for the WW1 day bombers", False, None, "auto",
     "John Veit, CC0. The P-40 is in the same pass; Dave to judge which part to keep. " + VEIT),
    # A10: Ju 88. None found. Twin-engine bomber stand-ins (B-25 Mitchell), labelled.
    ("A10", 1, "freesound", "142887", "B-25 Mitchell fly-by overhead: stand-in for the Ju 88", False, None, "auto", "Fight2FlyPhoto, CC BY 3.0."),
    ("A10", 2, "freesound", "143559", "Two B-25 Mitchells taking off: stand-in for the Ju 88", False, None, "auto", "Fight2FlyPhoto, air show, "
     "CC BY 3.0."),
    ("A10", 3, "freesound", "27155", "B-25 passing: stand-in for the Ju 88", False, None, "auto", "CC BY 4.0."),
    ("A10", 4, "commons", "File:B-25 Mitchell Bomber start-up and fly-by at Paine Field USA Sept 2011 with sound.ogv",
     "B-25 Mitchell start-up and fly-by, Paine Field 2011: stand-in for the Ju 88", False, None, "auto", "John Veit, CC0. " + VEIT),
    ("A10", 5, "freesound", "437798", "B-25 taking off: stand-in for the Ju 88", False, None, "auto", USC),
    ("A10", 6, "freesound", "437800", "B-25 taking off, three times: stand-in for the Ju 88", False, None, "auto", USC + " The recordist "
     "marks the third as best."),
    # A11: P-40.
    ("A11", 1, "commons", "File:Curtiss P-40 Warhawk (F-AZKU) at Hahnweide Air Show 2013.ogv", "P-40 Warhawk F-AZKU display, Hahnweide 2013",
     True, None, "auto", HAHN),
    ("A11", 2, "commons", "File:Supermarine Spitfire and Curtiss P-40C Tomahawk start-up and fly-by at Paine Field USA May 2010 with sound.ogv",
     "P-40C Tomahawk and Spitfire start-up and fly-by, Paine Field 2010", True, None, "auto", "John Veit, CC0. " + VEIT),
    ("A11", 3, "freesound", "142899", "P-40C Allison engine start-up on a cold morning", True, None, "auto", "Fight2FlyPhoto, CC BY 3.0. "
     "On the ground."),
    ("A11", 4, "freesound", "437787", "P-51 Mustang flies by fast: stand-in for the P-40", False, None, "auto", USC),
    ("A11", 5, "freesound", "437765", "P-51 Mustang zooms by, heavy motor: stand-in for the P-40", False, None, "auto", USC),
    # BP1: black-powder ship and fort guns. No warship gun was found; these are muzzle-loaders fired with black powder from forts and
    # saluting batteries, the nearest sound to a ship's broadside heard from shore.
    ("BP1", 1, "freesound", "28645", "Saluting cannon fired from Kronborg Castle, Helsingør", False, None, "auto",
     "gim-audio, FR2 and Sennheiser, CC BY 3.0. A sea fort's guns over the Sound."),
    ("BP1", 2, "commons", "File:Cape Town Noon Gun.ogv", "Cape Town noon gun: an 18th-century muzzle-loader fired with black powder",
     False, None, None, "Discott, CC BY-SA 3.0. One of the two 1794 guns on Signal Hill, fired daily. Share-alike licence."),
    ("BP1", 3, "commons", "File:Cape Town Noon Gun Firing.webm", "Cape Town noon gun firing, second recording", False, None, None,
     "Graham Richter, CC BY-SA 3.0. Share-alike licence."),
    ("BP1", 4, "commons", "File:Video Kanonenschüsse Preußentag Festung Ehrenbreitstein Koblenz 2011.webm",
     "Cannon fired at the Ehrenbreitstein fortress, Koblenz, Prussia day 2011", False, None, "auto",
     "Holger Weinand, CC BY-SA 3.0. Re-enactors' black-powder guns on a fortress. Spectators may be heard."),
    ("BP1", 5, "commons", "File:Bourtange-kanone2010.ogv", "Cannon fired at the Bourtange star fort, Netherlands, 2010", False, None, "auto",
     "Helge Klaus Rieder, CC BY-SA 3.0. Re-enactment. Spectators may be heard."),
    ("BP1", 6, "freesound", "675608", "Big cannon with reverb", False, None, None, USC),
    ("BP1", 7, "freesound", "675613", "Distant cannon fire", False, "distant", "auto", USC),
    # BP2: musket and rifle-musket volleys.
    ("BP2", 1, "freesound", "675621", "Many muskets firing", False, None, "auto", USC),
    ("BP2", 2, "freesound", "675624", "Muskets firing in battle", False, None, "auto", USC),
    ("BP2", 3, "commons", "File:Civil War reenactment battle - clip 3.ogv", "Civil War re-enactment battle, rifle-musket fire",
     True, None, None, "Ixfd64, Henry Cowell Redwoods State Park, CC BY-SA 3.0. Re-enactors may shout; Dave to judge."),
    ("BP2", 4, "commons", "File:Civil War reenactment - battle 4.ogv", "Civil War re-enactment battle, rifle-musket fire, second clip",
     True, None, None, "Ixfd64, CC BY-SA 3.0. Re-enactors may shout; Dave to judge."),
    ("BP2", 5, "archive", "nps-video-cowp-musket-firing-demonstration/cowp-20200619123158_854x480.mp4",
     "Musket firing demonstration, Cowpens National Battlefield", True, None, "auto",
     "US National Park Service video, public domain. A ranger talks between shots: the span is the loudest 30 s, so likely the "
     "volley, but talk is likely in it. Dave to judge."),
    ("BP2", 6, "freesound", "662875", "Musket shots", True, None, None, "alppdcjr12, CC0."),
    # BP3: black-powder field guns.
    ("BP3", 1, "freesound", "368270", "1860s cannon fired at a parade", True, None, None, "daveincamas, CC BY 4.0. A Civil War-era gun."),
    ("BP3", 2, "freesound", "368269", "1860s cannon fired at a parade, short", True, None, None, "daveincamas, CC BY 4.0."),
    ("BP3", 3, "freesound", "675612", "Cannon shot", False, None, None, USC),
    ("BP3", 4, "commons", "File:Roscheiderhof-2011-kanonen.ogv", "Re-enactors' field guns firing, Roscheiderhof museum, 2011", True, None,
     "auto", "Helge Rieder, CC BY-SA 3.0. Spectators may be heard."),
    ("BP3", 5, "commons", "File:300 years Battle of Poltava.ogv", "Battle of Poltava 300th-anniversary re-enactment, 2009: guns and muskets",
     True, None, "auto", "Andrew Krizhanovsky, public domain (released by the author). Commentary or crowd may be heard."),
    ("BP3", 6, "freesound", "187767", "Cannon shot from a US government video", False, None, None,
     "qubodup, from a US government video (public domain). The gun is not named."),
    # US5: US 105 mm. Little new: earlier passes hold the best 105 mm takes.
    ("US5", 1, "freesound", "43783", "21-gun salute at a Veterans Day parade (US saluting guns, likely 105 mm or 75 mm)", False, None, "auto",
     "daveincamas, CC BY 4.0. Parade: a band or crowd may follow the salute; the span is the loudest 30 s."),
    ("US5", 2, "freesound", "161341", "US Army howitzer firing, calibre not named", False, None, None,
     "qubodup, from a US Army video (public domain). Modern gun."),
    ("US5", 3, "freesound", "161342", "US Army howitzer firing, calibre not named, second shot", False, None, None,
     "qubodup, from a US Army video (public domain). Modern gun."),
    # UK3: 25-pounder.
    ("UK3", 1, "commons", "File:25 pounder firing a blank.ogv", "Ordnance QF 25-pounder firing a blank, Royal Armouries, Fort Nelson", True,
     None, None, "Geni, CC BY-SA 4.0 (share-alike). A museum demonstration; visitors may be heard."),
    # UK4: British tank guns. None found; modern tank-gun stand-ins from US government video, heavier than a 6-pounder or 75 mm.
    ("UK4", 1, "freesound", "168707", "Tank gun firing, modern, from a US government video: stand-in for British WW2 tank guns", False, None,
     None, "qubodup, public domain source. Gun not named."),
    ("UK4", 2, "freesound", "67526", "XM360 120 mm tank gun shot with echo: stand-in for British WW2 tank guns", False, None, None,
     "qubodup, from US Army test video (public domain). Much heavier than a WW2 gun."),
    ("UK4", 3, "freesound", "67519", "M1A1 Abrams 120 mm gun shot: stand-in for British WW2 tank guns", False, None, None,
     "qubodup, from US military video (public domain). Much heavier than a WW2 gun."),
    # US7: US naval 5-inch.
    ("US7", 1, "freesound", "675788", "Destroyer's horn blasts warning that the 5-inch guns will fire", True, None, None, USC + " The title "
     "names the 5-inch guns; whether the shots follow the horn in this clip is not known. Dave to judge."),
    # DE1: Kar 98k. No firing recording of a 98k was found (only loading sounds). Bolt and service-rifle volley stand-ins.
    ("DE1", 1, "freesound", "802672", "Re-enactors' gun salute with blanks from early-20th-century rifles, revolvers and machine guns", False,
     None, "auto", "Walking.With.M, CC0. Weapons not named; the rifles are likely bolt-actions of the period. Spectators may be heard."),
    ("DE1", 2, "freesound", "854202", "Volley of rifles on a range: stand-in for the 98k", False, None, None, "qubodup, from a US Army video (Airmen and Sailors Train the Army Way, 2013; public domain). Modern rifles."),
    ("DE1", 3, "freesound", "854203", "Volley of rifles on a range, second: stand-in for the 98k", False, None, None, "qubodup, from a US Army video (Airmen and Sailors Train the Army Way, 2013; public domain). Modern rifles."),
    ("DE1", 4, "freesound", "854205", "Volley of rifles on a range, fourth: stand-in for the 98k", False, None, None, "qubodup, from a US Army video (Airmen and Sailors Train the Army Way, 2013; public domain). Modern rifles."),
    ("DE1", 5, "freesound", "854206", "Volley of rifles on a range, fifth: stand-in for the 98k", False, None, None, "qubodup, from a US Army video (Airmen and Sailors Train the Army Way, 2013; public domain). Modern rifles."),
    # DE2: MG 42 and MG 34. None found. Belt-fed stand-ins: the M60, whose feed was copied from the MG 42, and the M249.
    ("DE2", 1, "freesound", "538302", "M60 machine gun firing: stand-in for the MG 42 (the M60's feed was copied from it)", False, None, None,
     "FranklinRook19, CC0. Slower rate of fire than an MG 42."),
    ("DE2", 2, "freesound", "568010", "M249 bursts on a range, about 2009: stand-in for the MG 42 and MG 34", False, None, "auto",
     "Baelphazoar, CC BY 4.0."),
    ("DE2", 3, "freesound", "568008", "M249 short bursts on a range: stand-in for the MG 42 and MG 34", False, None, None, "Baelphazoar, CC BY 4.0."),
    ("DE2", 4, "freesound", "568009", "M249 short bursts on a range, second: stand-in for the MG 42 and MG 34", False, None, None,
     "Baelphazoar, CC BY 4.0."),
    # W13: Lebel and Berthier. None found; bolt-action rifle stand-ins.
    ("W13", 1, "freesound", "399066", "Tikka M65 bolt-action rifle shot at 100 m: stand-in for the Lebel", False, None, None,
     "fastson, PCM-M10 and AT822, CC BY 3.0. A modern hunting rifle."),
    ("W13", 2, "freesound", "399065", "Tikka M65 bolt-action rifle shot, second: stand-in for the Lebel", False, None, None,
     "fastson, CC BY 3.0."),
    ("W13", 3, "freesound", "133797", "Rifle shot and reload ('fusil'), rifle not named: stand-in for the Lebel", False, None, None,
     "Julien Nicolas, CC BY 4.0."),
    # W2: Vickers. The Vickers was a refined Maxim; a real Russian Maxim from the Yle archive stands in.
    ("W2", 1, "freesound", "255268", "Russian Maxim machine gun firing bursts, with echo: stand-in for the Vickers (a Maxim derivative)", False,
     None, "auto", "Yle Archive (Finnish broadcaster's sound archive), analogue Nagra tape, CC BY 4.0. Fired with a booster."),
    # W3: Lewis gun. None found; light machine gun stand-ins.
    ("W3", 1, "freesound", "675593", "Light machine gun from an optical film track: stand-in for the Lewis gun", False, None, "auto", USC),
    ("W3", 2, "freesound", "834247", "Short burst from a light machine gun: stand-in for the Lewis gun", False, None, None,
     "barryshamir, Zoom H5, CC0. Modern gun, not named."),
    ("W3", 3, "freesound", "834233", "Two short bursts from a light machine gun: stand-in for the Lewis gun", False, None, None,
     "barryshamir, Zoom H5, CC0. Modern gun, not named."),
    # W6: Springfield M1903.
    ("W6", 1, "commons", "File:770 yards shot with Springfield M1903.ogv", "Springfield M1903 fired at 770 yards", True, None, "auto",
     "Manobras de Dissuasão on YouTube, CC BY 3.0, via Commons. A shooting video: the shooter likely talks; Dave to judge."),
    ("W6", 2, "commons", "File:Springfield M1903 - Long range shooting.ogv", "Springfield M1903, long-range shooting", True, None, "auto",
     "Manobras de Dissuasão on YouTube, CC BY 3.0, via Commons. Talk is likely; the span is the loudest 30 s, chosen by level."),
    ("W6", 3, "freesound", "675668", "Rifle shots with reverb and noise, rifle not named: stand-in for the Springfield", False, None, "auto",
     USC),
    ("W6", 4, "freesound", "675653", ".30-30 rifle shots: stand-in for the Springfield", False, None, None, USC),
    # HV: horses at the gallop. Groups and distance first; no neighing or distress, and clips with voices left out.
    ("HV", 1, "freesound", "437104", "Several horses galloping at a distance", True, "distant", "auto", USC + " Looped by the library."),
    ("HV", 2, "freesound", "479753", "Several horses gallop by and into the distance, hard ground", True, None, None, USC),
    ("HV", 3, "commons", "File:Six Horses Galloping By.ogg", "Six horses galloping by", True, None, None,
     "Commons, CC0, copied there from Freesound; the original recordist is in the file's Commons page."),
    ("HV", 4, "freesound", "479742", "One or two horses gallop by fast, hard ground", True, None, "auto", USC + " Fairly close, with breathing."),
    ("HV", 5, "freesound", "479740", "One or two horses gallop by at medium speed, others faint behind", True, None, "auto", USC +
     " Some snorting near the end."),
    ("HV", 6, "freesound", "479755", "Horse gallops in from a distance and passes", True, "distant", None, USC + " Some grunting and creaking."),
    ("HV", 7, "freesound", "574315", "Galloping horse in a race", True, None, "auto",
     "GiordanoFabric, CC0. A competition: a crowd or announcer may be heard; Dave to judge."),
    # Second round, after Dave asked to fill every pool as well as can be done: labelled stand-ins for the rows left empty or thin.
    ("A2", 3, "freesound", "254511", "Old aeroplane dives and passes low (a 1939 VL Viima biplane trainer): stand-in for the Ju 87 dive",
     False, None, "auto", "Yle Archive (Finnish broadcaster's sound archive), analogue tape, CC BY 4.0."),
    ("UK3", 2, "freesound", "486024", "Intense artillery fire, many guns: stand-in for a 25-pounder barrage", False, None, "auto",
     USC + " Library card: 'battle scene'; listen for shells landing near."),
    ("US7", 2, "freesound", "486025", "Large gun in rapid, rhythmic fire: stand-in for a naval 5-inch mount", False, None, "auto", USC),
    ("W2", 2, "freesound", "486047", "Military heavy machine gun, rapid fire: stand-in for the Vickers", False, None, None, USC),
    ("W7", 1, "freesound", "834244", "Machine gun firing: stand-in for the Hotchkiss and Chauchat", False, None, None,
     "barryshamir, Zoom H5, CC0. Modern gun, not named."),
    ("W7", 2, "freesound", "834242", "Machine gun firing, second take: stand-in for the Hotchkiss and Chauchat", False, None, None,
     "barryshamir, Zoom H5, CC0. Modern gun, not named."),
    ("W7", 3, "freesound", "834245", "Short machine-gun burst: stand-in for the Chauchat", False, None, None,
     "barryshamir, Zoom H5, CC0. Modern gun, not named."),
    ("W7", 4, "freesound", "161969", "Single shots and bursts on a range: stand-in for the Chauchat", False, None, None,
     "qubodup, from a US government video (public domain)."),
    ("W7", 5, "freesound", "161968", "Single shots and bursts on a range, second: stand-in for the Chauchat", False, None, None,
     "qubodup, from a US government video (public domain)."),
    ("UK1", 1, "freesound", "431835", "Ruger rifle fired at a target 200 yards off, windy: stand-in for the Lee-Enfield", False, None, None,
     "moosegravy, RODE NTG-1, CC0. A modern rifle."),
    ("UK1", 2, "freesound", "431824", "Distant rifle shot with reverb: stand-in for the Lee-Enfield", False, "distant", None,
     "moosegravy, RODE NTG-1, CC0."),
    ("UK1", 3, "freesound", "52284", "High-powered rifle shot in the woods from long range: stand-in for the Lee-Enfield", False, "distant",
     None, "trip2000, CC0."),
    ("UK1", 4, "freesound", "43756", "Remington 700 .308 rifle at an outdoor range: stand-in for the Lee-Enfield", False, None, None,
     "gezortenplot, Zoom H4, CC BY 3.0."),
    ("UK1", 5, "freesound", "452154", "Sako 85 hunting rifle shots: stand-in for the Lee-Enfield", False, None, None,
     "bananplyte, CC0. Noise-reduced by the recordist, so a little metallic."),
    ("UK1", 6, "freesound", "486079", "Large rifle, single shots, for a distant perspective: stand-in for the Lee-Enfield", False, None, None,
     USC),
    ("W5", 1, "freesound", "486032", "Very large gun fires twice: stand-in for the French 75", False, None, None, USC + " Heavier than a 75."),
    ("W5", 2, "freesound", "486033", "Large gun fires, with reverb: stand-in for the French 75", False, None, None, USC),
    ("W14", 1, "freesound", "162258", "Mk 46 30 mm gun, single shot: stand-in for the Renault's 37 mm", False, None, None,
     "qubodup, from a US government video (public domain)."),
    ("W14", 2, "freesound", "854184", "25 mm autocannon shot: stand-in for the Renault's 37 mm", False, None, None,
     "qubodup, from US Marine Corps B-roll (public domain)."),
    ("W14", 3, "freesound", "854185", "25 mm autocannon shot, second: stand-in for the Renault's 37 mm", False, None, None,
     "qubodup, from US Marine Corps B-roll (public domain)."),
]

# Clips already in an earlier pass, copied into this pass under a new row. (row, n, earlier folder, earlier file, equipment, note).
CARRIED = [
    ("JP2", 6, "refs2", "UK2-1-freesound675590.mp3", "Bren gun with canyon echo, for the Type 96 and Type 99 light machine guns",
     "Same clip as refs2 UK2-1 (USC film library via craigsmith). The Bren and the Type 96/99 were both magazine-fed light machine guns."),
    ("JP2", 7, "refs2", "UK2-2-freesound675591.mp3", "Distant Bren gun, for the Type 96 and Type 99 light machine guns",
     "Same clip as refs2 UK2-2 (USC film library via craigsmith)."),
]
LICENCE_LINKS = {
    "CC0 1.0": "https://creativecommons.org/publicdomain/zero/1.0/",
    "CC BY 4.0": "https://creativecommons.org/licenses/by/4.0/",
    "CC BY 3.0": "https://creativecommons.org/licenses/by/3.0/",
    "CC BY-SA 3.0": "https://creativecommons.org/licenses/by-sa/3.0/",
    "CC BY-SA 4.0": "https://creativecommons.org/licenses/by-sa/4.0/",
    "Public domain": "https://creativecommons.org/publicdomain/mark/1.0/",
}

# Commons originals over MAX_BYTES: the sound track is taken from Commons' own transcode of the same file.
TRANSCODE = {"File:Sprengung Kraftwerk Ensdorf 2024-06-30 (Original Audio).webm",
             "File:Grumman TBF Avenger at Hahnweide Air Show 2013.ogv",
             "File:Hahnweide Vintage Air Show 2011 - Grumman TBM-3 Avenger (Sorry For The Static Prop ;)).ogv",
             "File:Hawker Hurricane at Hahnweide Air Show 2013.ogv",
             "File:Curtiss P-40 Warhawk (F-AZKU) at Hahnweide Air Show 2013.ogv",
             "File:Douglas A-1 Skyraider (F-AZHK) at Hahnweide Air Show 2013.ogv",
             "File:Roscheiderhof-2011-kanonen.ogv", "File:300 years Battle of Poltava.ogv",
             "File:Springfield M1903 - Long range shooting.ogv"}
TRANSCODE_KEYS = ["480p.vp9.webm", "360p.vp9.webm", "360p.mpeg4.mov", "240p.vp9.webm"]

# Rule words read and judged by hand: they are only in the uploader's tags, or are used in another sense, and do not
# describe the recording.
TAGS_ONLY = {
    # "This type was designed by Grumman": the aircraft's design, not sound design.
    ("commons", "File:Hahnweide Vintage Air Show 2011 - Grumman TBM-3 Avenger (Sorry For The Static Prop ;)).ogv"): ("designed",),
}

SEARCH_NOTES = {
    "JP1": "JP1 ran first, with a longer Commons list than the one below (more queries on Japanese army films and rifles). "
           "The Commons lists of every row were then cut to the queries that had found anything, as Commons is slow and "
           "rate-limited. No recording of an Arisaka was found apart from the training film and one USC clip.",
    "JP2": "The only real Type 92, 96 and 99 sound is in the training film and a Japanese newsreel, both with voices over much "
           "of them.",
    "X2": "No real WW1 mine or WW2 aerial bomb was found. Every clip is a real blast of another kind, labelled.",
    "A2": "No Ju 87 flies today, and no recording of one was found. Two Junkers Ju 52 clips stand in.",
    "A5": "Three of the six are on the ground (taxiing and run-up), not in flight.",
    "A6": "No recording of a Wildcat or Hellcat was found. Grumman Avenger and squadron-formation stand-ins.",
    "A8": "No recording of a Typhoon, Tempest or Sea Fury was found (the Commons hits for 'Typhoon' are storms and the Eurofighter). "
          "Hawker Hurricane and Spitfire stand-ins.",
    "A9": "No recording of a Breguet 14 or DH-9 was found. Fokker biplane (likely replica) and Curtiss Jenny stand-ins.",
    "A10": "No recording of a Ju 88, He 111 or CASA 2.111 was found. B-25 Mitchell stand-ins.",
    "A11": "No P-39 recording was found. Two P-51 stand-ins (Merlin, not Allison) fill the row.",
    "BP1": "No recording of a warship's black-powder gun was found. Fort and saluting guns stand in.",
    "UK4": "No recording of a British WW2 tank gun was found. The Tankfest videos on Commons show tanks driving, not firing.",
    "US7": "Few new clips: the hits for naval guns were mostly modern (Phalanx) or not guns, in a second freesound round too ('naval gun', 'ship cannon', 'warship gun salute', 'battleship guns', 'navy gun firing', 'salute ship').",
    "DE1": "No recording of a 98k firing was found: the 98k hits are loading and reloading sounds.",
    "DE2": "No recording of an MG 42 or MG 34 was found. Modern belt-fed stand-ins, all slower than the MG 42.",
    "W13": "No recording of a Lebel or Berthier firing was found; the hits are bolt-cycling and loading sounds. Modern bolt-action stand-ins.",
    "W7": "The first search found nothing: five freesound hits, none a machine gun. A second freesound round ('machine gun "
          "distant', 'light machine gun burst', 'machine gun bursts range', 'machine gun firing field recording', 'full auto "
          "rifle distant', 'machine gun echo') gave the modern stand-ins here.",
    "UK1": "No Lee-Enfield firing was found: the hits are loading and case-ejection sounds, and Royal Enfield motorcycles. A second freesound round ('rifle shot distant', 'rifle shots range', 'rifle volley', 'rifle salute', 'gunshot rifle field recording', 'hunting rifle shot') gave the modern bolt-action stand-ins here.",
    "W3": "No Lewis gun recording was found (the hits are people named Lewis). Light machine gun stand-ins.",
    "W2": "No Vickers recording was found. One real Maxim, its parent design, from the Yle archive.",
    "W5": "No recording of a French 75 was found. A second freesound round ('artillery firing', 'field gun salute', 'howitzer firing', 'cannon salute', 'gun salute cannon', 'artillery distant') gave two heavier USC guns as stand-ins.",
    "W14": "The one 37 mm gun recording (USC 438508) has a man speaking over it all through. A second freesound round ('cannon shot', 'anti tank gun', 'small cannon firing', 'tank gun', 'gun shot heavy', 'cannon fire field') gave 25 mm and 30 mm cannon stand-ins, the nearest calibre to the Renault's 37 mm.",
    "US5": "Little new: the earlier passes hold the best 105 mm takes (refs2 to refs4).",
}

# Looked at, downloaded or scanned, and left out. (row, source, id, reason)
DROPPED = [
    ("X2", "commons", "File:Boeing B-52.ogv", "the video has no sound track."),
    ("X2", "commons", "File:What a sea mine explosion looks like.webm", "narrated all through (voice band busy 93 %)."),
    ("A8", "commons", "File:Eurofighter Typhoon display at ILA Berlin Air Show 2012.ogv", "a jet, not the Hawker Typhoon."),
    ("A8", "commons", "File:Sea Fury - Monster 5 (cc-by) (freesound).mp3", "a sound-design 'monster' clip, not the aircraft."),
    ("A9", "freesound", "437722", "voices in English over the idle."),
    ("A9", "freesound", "437721", "mostly landing and taxiing to the microphone."),
    ("A11", "commons", "File:F-35A, P-51, and P-40 Taxiing (33633088268).webm", "CC BY-SA 2.0, not on the accept list, and a jet in it."),
    ("A11", "commons", "File:Winning Your Wings, 1942.webm", "a narrated recruiting film; not needed once the Hahnweide P-40 was found."),
    ("BP1", "archive", "HornblowerCannonFiring/Hornblower cannon firing.mp4", "likely a feature-film clip (film sound is not allowed)."),
    ("BP1", "freesound", "634488", "the Nice noon cannon, with traffic and voices."),
    ("BP1", "freesound", "388254", "a table slam and fireworks, not a gun."),
    ("BP3", "commons", "File:Canon firing mvi 3662.ogv", "CC BY-SA 2.0, not on the accept list."),
    ("W5", "commons", "File:US75FiringWWI.ogv", "1918 film, so any sound track was added later: a film dub, not allowed."),
    ("W5", "freesound", "702245", "from a commercial sample pack; the gun and the recording are not described."),
    ("DE1", "freesound", "697590", "a spoken 'ready, aim, fire' over the volley."),
    ("W2", "freesound", "564124", "a 'cinematic' effects clip of unknown make."),
    ("W14", "freesound", "438508", "a man speaks over the 37 mm gun all through."),
    ("HV", "freesound", "479737", "men whooping as the horses pass."),
    ("HV", "freesound", "479785", "voices in the background."),
    ("HV", "freesound", "479714", "a man's voice all through."),
    ("HV", "freesound", "382026", "a modified effect, not a recording of horses."),
    ("BP3", "freesound", "870741", "an air cannon from an effects shoot, not a gun."),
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
    """source:id of a manifest entry from refs2/ to refs7/, read from its page URL."""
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
    for path in (PRIOR_MANIFEST2, PRIOR_MANIFEST3, PRIOR_MANIFEST4, PRIOR_MANIFEST5, PRIOR_MANIFEST6):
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
            "page": c["page"], "title": c["title"], "author": c["author"], "licence": c["licence"],
            "duration_s": round(pr["duration"], 2), "file": name, "note": note, "distance": distance, **lv,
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
        lv = level_to(os.path.join(HERE, d, fname), os.path.join(REFS, name), None)
        entries.append({
            "row": row, "era": era, "nation": nation, "family": family, "equipment": equipment, "exact": False,
            "page": e0["page"], "title": e0["title"], "author": e0["author"], "licence": e0["licence"],
            "duration_s": round(probe(os.path.join(REFS, name))["duration"], 2), "file": name, **lv,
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
        "# Audition recordings, seventh pass: silent and thin pools across every war",
        "",
        "`npm run audit:sound` shows silent and thin sound pools in every war. This pass looked for takes for 30 rows: Japanese",
        "small arms, big explosions, the aircraft the battles name (including types newly named for the unnamed air strikes at",
        "Saint-Mihiel, Kasserine, Tarawa, Bastogne and Iwo Jima), black-powder guns and volleys, the thin WW2 and WW1 gun and rifle",
        "rows, and horses at the gallop. Dave asked to fill every pool as well as can be done, so labelled stand-ins are",
        "used where no recording of the real thing was found. The `Stand-in` column says which.",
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
        "Clips marked *Carried over* are earlier picks, filed again under a new row and levelled the same way. Their credit is",
        "the earlier entry's.",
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
            dup = not os.path.exists(src)
        else:
            dup = entry_key(e) in skip
        ok = bool(pr and pr["codec"] == "mp3" and "mp3" in pr["format"] and abs(pr["duration"] - e["duration_s"]) < 0.05
                  and lic and not hard and e["file"] in sources and not dup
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
