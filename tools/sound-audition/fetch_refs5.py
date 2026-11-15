#!/usr/bin/env python3
"""Find and fetch freely licensed recordings for the overhead mix: fifth pass.

The overhead mix (docs/specs/battle-sound.md) needs exact aircraft, naval guns in both eras and the
biggest explosions. Pass 4's rows (German guns, MG 42, Vickers, Lewis, Hotchkiss) are not searched again.

  python3 -I fetch_refs5.py search [row ...]        run every query in ROWS, cache to candidates5.json
  python3 -I fetch_refs5.py q <fs|commons|archive> "<query>"   one ad-hoc query, printed, not cached
  python3 -I fetch_refs5.py show <row> [regex] [all]  print cached candidates for a row
  python3 -I fetch_refs5.py info <source> <id>      print full text of one candidate
  python3 -I fetch_refs5.py fetch                   download PICKS into refs5/, convert, write manifest
  python3 -I fetch_refs5.py verify                  re-check refs5/ against its manifest

Standard library only. The freesound key is read from ~/.config/freesound/api_key and
sent only as an Authorization header to freesound.org API URLs.
"""
import html
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
REFS = os.path.join(HERE, "refs5")
ORIG = os.path.join(REFS, "orig")
CANDIDATES = os.path.join(HERE, "candidates5.json")
PRIOR_MANIFEST = os.path.join(HERE, "refs", "manifest.json")
PRIOR_MANIFEST2 = os.path.join(HERE, "refs2", "manifest.json")
PRIOR_MANIFEST3 = os.path.join(HERE, "refs3", "manifest.json")
PRIOR_MANIFEST4 = os.path.join(HERE, "refs4", "manifest.json")
SOURCES = os.path.join(REFS, "sources.json")
UA = "sound-ref-fetch/0.5"
FS_API = "https://freesound.org/apiv2"
FS_FIELDS = "id,name,username,license,duration,previews,tags,description,avg_rating,num_downloads,url"
COMMONS_API = "https://commons.wikimedia.org/w/api.php"
MAX_BYTES = 120 * 1024 * 1024
MAX_SECONDS = 180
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
# TY, J88, N2 and X1 are new.
ROWS = {
    "TY": ("ww2", "UK", "air: Hawker Typhoon",
           ["hawker typhoon", "typhoon flyby", "napier sabre", "hawker tempest", "tempest flyby", "sleeve valve engine",
            "sabre engine", "h-24 engine"],
           ["Hawker Typhoon", "Hawker Tempest", "Napier Sabre", "Hawker Tempest flypast", "Hawker Typhoon engine run"]),
    "J88": ("ww2", "DE", "air: Junkers Ju 88",
           ["junkers ju 88", "ju 88", "ju88", "jumo 211", "heinkel 111", "he 111", "casa 2.111", "german bomber engine",
            "twin engine bomber flyby", "junkers jumo"],
           ["Junkers Ju 88", "Heinkel He 111", "CASA 2.111", "Junkers Jumo 211", "Jumo 211 engine"]),
    "A2": ("ww2", "DE", "air: Junkers Ju 87",
           ["stuka", "ju 87", "ju87", "junkers 87", "jericho trumpet", "stuka siren", "stuka dive", "dive bomber",
            "jumo 211 run"],
           ["Junkers Ju 87", "Stuka", "Ju 87 Stuka", "Junkers Ju 87 engine", "Jericho trumpet"]),
    "A4": ("ww2", "UK", "transport: glider tugs",
           ["short stirling", "stirling bomber", "handley page halifax", "halifax bomber", "halifax flypast",
            "armstrong whitworth albemarle", "bristol hercules", "hercules engine", "radial engine bomber flyby",
            "four engine radial flyby", "lancaster flypast", "merlin bomber flyby", "bbmf lancaster"],
           ["Short Stirling", "Handley Page Halifax", "Halifax bomber", "Armstrong Whitworth Albemarle", "Bristol Hercules engine",
            "Avro Lancaster flypast", "Lancaster bomber flypast", "Lancaster engine run"]),
    "A1": ("ww2", "US", "transport: C-47",
           ["c-47 flyby", "c47 flyby", "c-47 overhead", "dakota flypast", "dakota flyby", "dc-3 flyby", "dc3 flyby",
            "dc-3 overhead", "skytrain", "r-1830 twin wasp", "twin wasp", "dc-3 passing", "dakota overhead"],
           ["Douglas C-47", "C-47 Skytrain flyover", "Douglas Dakota flypast", "Douglas DC-3 flyby", "DC-3 flypast",
            "Pratt & Whitney R-1830"]),
    "A5": ("ww2", "DE", "air: Bf 109 and Fw 190",
           ["bf 109 flyby", "bf109", "me 109", "messerschmitt", "hispano buchon", "buchon flyby", "fw 190 flyby",
            "fw190", "focke wulf", "daimler benz 605", "db 605", "bmw 801"],
           ["Messerschmitt Bf 109", "Hispano Buchón", "Bf 109 flypast", "Focke-Wulf Fw 190", "Fw 190 flypast", "Daimler-Benz DB 605"]),
    "A3": ("ww2", "US", "air: P-47",
           ["p-47 flyby", "p47", "thunderbolt flyby", "p-47 thunderbolt", "r-2800", "double wasp", "p-47 overhead"],
           ["Republic P-47 Thunderbolt", "P-47 Thunderbolt flypast", "P-47 Thunderbolt flyby", "Pratt & Whitney R-2800"]),
    "US7": ("ww2", "US", "naval gun",
           ["naval gun firing", "battleship guns", "battleship firing", "5 inch gun", "5 inch 38", "naval gunfire",
            "destroyer gun firing", "naval bombardment", "uss iowa", "16 inch gun", "ship gun salute", "warship gun firing",
            "naval gun distant", "deck gun firing", "uss texas", "uss massachusetts"],
           ["USS Iowa firing", "USS New Jersey firing", "USS Missouri firing", "16-inch gun firing", "naval gunfire support",
            "5-inch/38 caliber gun", "Mark 45 gun firing", "naval bombardment", "destroyer firing guns", "battleship broadside"]),
    "N2": ("flintlock, percussion", "", "naval gun, black powder",
           ["ship cannon", "broadside", "uss constitution", "tall ship cannon", "ship cannon salute", "carronade",
            "naval cannon", "pirate ship cannon", "frigate cannon", "cannon salute ship", "black powder cannon ship",
            "man of war cannon"],
           ["USS Constitution gun salute", "USS Constitution firing", "broadside cannon", "tall ship cannon fire",
            "carronade firing", "ship cannon salute", "HMS Victory cannon", "frigate firing cannon"]),
    "X1": ("all", "", "big explosion: mines, bombs, magazines",
           ["distant explosion", "quarry blast", "quarry blast distant", "demolition explosion", "large explosion distant",
            "bomb explosion distant", "controlled demolition", "mining blast", "rock blasting", "explosion far away",
            "detonation distant", "huge explosion distant", "blasting quarry"],
           ["quarry blast", "controlled explosion", "demolition explosion", "bomb disposal detonation", "large explosion",
            "controlled detonation", "explosive demolition", "mine blast"]),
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
# The third pass scanned these items for every row here and kept nothing, so this pass does not repeat it.
ARCHIVE_ROWS = {}

CROSS_REFS = {}

USC_NOTE = ("USC Cinema / Sunset Editorial film sound-effects library (optical/35 mm mag transfers, likely 1940s-60s), "
            "original WAV from archive.org. Library card text from the freesound copy (craigsmith %s). Recording date and place unknown.")

# archive.org USC file -> the same clip on freesound (craigsmith), whose description carries the library card text.
ARCHIVE_DESC = {}

BG = "Netherlands Institute for Sound and Vision (Beeld en Geluid) effects archive via Commons; date not given."
YLE = "Finnish Broadcasting Company (Yle) sound-effects archive."

# (row, n, source, id, equipment, exact, distance or None to derive from text, best_span, note)
# best_span is None, or (start, end) in seconds: the part of the source that is cut out and kept.
# A source longer than MAX_SECONDS must have one.
FILM = ("War Department Film Bulletin, 1943, US Army Signal Corps (archive.org EnemyWeapons, via Commons, CC0). "
        "A narrated training film: the sound track is the whole span, narration and all. Dave to find a firing span with "
        "no speech and give its times, so a later pass can cut it.")
PICKS = [
    ("A2", 1, "commons", "File:Ju 87 Stuka attack.ogv", "Junkers Ju 87 Stuka, attacking ships, 1940 film", True, "unknown", None,
     "1940 footage from the US National Archives (archive.org gov.archives.arc.44317, via Commons, CC0). Wartime film: the sound "
     "may have been added after, and may carry music or narration. Dave to judge by ear."),
    ("A4", 1, "freesound", "162240", "Avro Lancaster (BBMF) flypast, for the Halifax glider tugs", False, None, None,
     "Farnborough, from the crowd in Long Valley, Zoom H2. Merlin engines, as the Halifax II and V had. Some crowd reaction."),
    ("A5", 1, "commons", "File:Messerschmitt BF 109 E-3 (Emil) and Focke Wulf 190 A-5 make a fly-by at Paine Field USA Aug 2011 with sound.ogv",
     "Messerschmitt Bf 109 E-3 (W.Nr. 1342) and Focke-Wulf Fw 190 A-5, fly-by", True, None, None,
     "Flying Heritage Collection aircraft, Paine Field, Washington, Aug 2011, filmed by John Veit, CC0. Both types in one "
     "video: a span with one type alone is needed per aircraft."),
    ("A5", 2, "freesound", "145365", "Focke-Wulf Fw 190, low flyby", True, None, None,
     "Flying Legends airshow, Duxford; recordist removed background noise in Audacity. Close to the camera."),
    ("A3", 1, "commons", "File:Republic Aviation - P-47D Thunderbolt fly-by at Paine Field USA May 2010.ogv",
     "Republic P-47D Thunderbolt 'Tallahassee Lassie', fly-by", True, None, None,
     "Paine Field, Washington, May 2010, filmed by John Veit, CC0. P-47 alone."),
    ("A3", 2, "commons", "File:Republic Aviation - P-47D Thunderbolt start-up and fly-by at Paine Field USA Aug 2011 with sound.ogv",
     "Republic P-47D Thunderbolt, start-up and fly-by", True, None, None,
     "Paine Field, Washington, Aug 2011, filmed by John Veit, CC0. The fly-by is the part wanted, not the start-up."),
    ("US7", 1, "freesound", "184728", "Mark 45 5-inch gun on a US Navy ship, for the 5-inch/38 of 1944 destroyers", False, None, None,
     "Extracted by qubodup from a US government video, public domain. A modern 5-inch/54 recorded on board: close, and a "
     "stand-in for the 5-inch/38 of the destroyers off Omaha. Its tags (fps, kill) are the uploader's, not its content."),
    ("US7", 2, "commons", "File:Torpedo and 5\" Gun Exercise aboard USS Curtis Wilbur (DDG 54).webm",
     "Mark 45 5-inch gun, USS Curtis Wilbur, for the 5-inch/38", False, None, None,
     "Philippine Sea, 12 Mar 2019, US Navy video. Modern 5-inch/54 on a destroyer, filmed on board; the torpedo launch is "
     "part of the clip. Stand-in, as N1-1."),
    ("X1", 1, "commons", "File:FliegerbombensprengungMuenchen2012.ogv", "250 kg WWII aerial bomb, detonated in place, from 300 m",
     True, "distant", None, "Schwabing, Munich, 28 Aug 2012, 21:54; a German-found American bomb blown up by the bomb squad, filmed "
     "from 300 m by Simon Aschenbrenner. A real WWII bomb: for bombs under the air strikes and a shell burst far off. "
     "Onlookers likely."),
    ("X1", 2, "freesound", "165808", "4 kg TNT, land-mine demolition", True, None, None,
     "Cambodia, camcorder. A real charge; for a mine or a heavy shell. Debris falls after."),
    ("X1", 3, "freesound", "125937", "Brick factory demolished with explosives", False, None, None,
     "Merrimack Street, Lawrence, Massachusetts. Charges and the collapse: for the biggest blasts, such as the Somme mines."),
    ("X1", 4, "freesound", "768370", "Power-plant chimney demolition, heard across a town", False, None, None,
     "Czestochowa, Poland, 16 Nov 2024, 07:50, field recording. Distant; cars may be audible."),
    ("X1", 5, "freesound", "768369", "Power-plant chimney demolition, second take", False, None, None, "As X1-4."),
    ("X1", 6, "freesound", "483278", "Huge explosion with debris, muffled", False, None, None,
     "USC Cinema / Sunset Editorial film library (via craigsmith). Card: 'Huge explosion with clattering wood. Somewhat "
     "muffled. Demolition.'"),
]

# Commons transcodes for originals over MAX_BYTES. Same file, re-encoded by Commons.
DOWNLOAD_OVERRIDE = {
}

# Per-row notes for the README: what the search turned up when nothing was kept, or why picks are stand-ins.
# Rule words read and judged by hand: they are only in the uploader's tags and do not describe the recording.
TAGS_ONLY = {
    ("freesound", "184728"): ("kill", "killing"),  # tagged for first-person-shooter games; the clip is a real Navy gun
}

SEARCH_NOTES = {
    "TY": "Nothing. Every 'Typhoon' hit is the Eurofighter or a storm; no Napier Sabre, Typhoon or Tempest audio on freesound or Commons.",
    "J88": "Nothing. No Ju 88, He 111, CASA 2.111 or Jumo 211 audio.",
    "A2": "One 1940 film of Stukas. The freesound Stuka sirens are sound effects or the MGM film siren, so skipped.",
    "A4": "No Stirling, Halifax or Albemarle. Kept a BBMF Lancaster flypast, the stand-in Dave allowed for the Halifax tugs.",
    "A1": "No new C-47 in flight: only a museum C-47 and 'Skytrain' trains.",
    "A5": "Flying Heritage Collection's Bf 109 E-3 and Fw 190 A-5 together, and a Duxford Fw 190. The Hahnweide Bf 109 skipped: "
          "type of engine not given.",
    "A3": "Two P-47D fly-bys by John Veit at Paine Field; his other P-47 videos fly it with other types.",
    "US7": "No WW2 naval gun. Kept two modern 5-inch/54 recordings as stand-ins; the USS Missouri 16-inch is filmed inside a turret.",
    "N2": "Nothing real: pirate-game effects and a mixed 'Long Tom' file. Black-powder ship guns need another source.",
    "X1": "The Wyndford tower-block demolition (Commons) has a silent sound track, so it is out. A real 250 kg WWII bomb detonated in Munich, and real demolition blasts. Many 'distant explosion' uploads are made from "
          "other noises and were skipped.",
}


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


def archive_item(identifier):
    """Candidates for every audio original in one archive.org item whose metadata carries an accepted licence URL."""
    meta = get_json("https://archive.org/metadata/" + urllib.parse.quote(identifier), {})
    time.sleep(1.0)
    if not meta.get("files"):
        sys.exit("archive.org returned no file list for " + identifier)
    md = meta.get("metadata") or {}
    lic = licence_of(md.get("licenseurl") if isinstance(md.get("licenseurl"), str) else "")
    if not lic:
        return []
    text = "collection: " + str(md.get("collection")) + " || uploader: " + str(md.get("uploader"))
    out = []
    for f in meta.get("files", []):
        if f.get("source") != "original" or not re.search(r"\.(mp3|wav|flac|ogg|m4a|aiff?)$", f.get("name", ""), re.I):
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


def archive_row(row):
    items, pattern = ARCHIVE_ROWS.get(row, ([], None))
    out = []
    for ident in items:
        if ident not in ARCHIVE_CACHE:
            ARCHIVE_CACHE[ident] = archive_item(ident)
        out += [c for c in ARCHIVE_CACHE[ident] if re.search(pattern, c["id"].split("/", 1)[1], re.I)]
    return out


def entry_key(e):
    """source:id of a manifest entry from refs2/ to refs5/, read from its page URL."""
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
    for path in (PRIOR_MANIFEST2, PRIOR_MANIFEST3, PRIOR_MANIFEST4):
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
        if only and row not in only:
            continue
        found = {}
        n = {"freesound": 0, "commons": 0, "archive": 0}
        for src, queries, fn in (("freesound", fsq, lambda q: fs_search(q, key)), ("commons", cq, commons_search), ("archive", aq, archive_row)):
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
        print("%-4s freesound=%d commons=%d archive=%d passing_content=%d" % (row, n["freesound"], n["commons"], n["archive"], clean_n))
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
            ARCHIVE_CACHE[identifier] = archive_item(identifier)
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
        if source == "archive":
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
        if c.get("duration") and c["duration"] > MAX_SECONDS and not best_span:
            sys.exit("longer than %d s and no span to cut: %s %s" % (MAX_SECONDS, source, cid))
        distance = distance or distance_of(c["title"] + " " + c["text"])
        name = "%s-%d-%s%s.mp3" % (row, n, source, slug(source, cid))
        ext = os.path.splitext(urllib.parse.urlparse(c["download"]).path)[1].lower() or ".bin"
        orig = os.path.join(ORIG, "%s-%s%s" % (row, slug(source, cid), ext))
        if not (os.path.exists(orig) and os.path.getsize(orig) > 0):
            download(DOWNLOAD_OVERRIDE.get(cid, c["download"]), orig)
            time.sleep(1.0)
        dest = os.path.join(REFS, name)
        cut = ["-ss", "%.2f" % best_span[0], "-to", "%.2f" % best_span[1]] if best_span else []
        r = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", orig] + cut + ["-vn", "-map", "0:a:0", "-map_metadata", "-1",
                            "-c:a", "libmp3lame", "-q:a", "2", dest], capture_output=True, text=True, timeout=300)
        if r.returncode != 0:
            sys.exit("ffmpeg failed on %s: %s" % (orig, r.stderr[-300:]))
        pr = probe(dest)
        if pr["duration"] > MAX_SECONDS + 1:
            sys.exit("converted file longer than %d s: %s" % (MAX_SECONDS, name))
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
    entries = sorted(entries, key=lambda e: (list(ROWS).index(e["row"]), DISTANCE_RANK[e["distance"]], e["file"]))
    lines = [
        "# Audition recordings, fourth pass: World War rows that had no clip",
        "",
        "The third pass found no audio file for these rows. This pass searched Wikimedia Commons video as well as audio,",
        "and ran new freesound queries. Nobody has listened to these clips yet; they were chosen from titles,",
        "descriptions and a level check only.",
        "",
        "A clip from a video is its sound track, cut to the span given in its note and converted to MP3 (libmp3lame -q:a 2).",
        "Freesound files are HQ MP3 previews re-encoded. Originals as downloaded are in `orig/`.",
        "`distance` comes from the description (distant, medium, close, unknown); it is not a measurement.",
        "Anything describing incoming fire was rejected in code. `exact` is yes when the recording is the equipment the row names.",
        "",
        "| File | Row | Distance | Equipment | Exact | Licence | Seconds | Author | Page | Note |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for e in entries:
        lic = "[%s](%s)" % (e["licence"], licence_urls[e["file"]])
        lines.append("| %s | %s | %s | %s | %s | %s | %.1f | %s | %s | %s |" % (
            e["file"], e["row"], e["distance"], cell(e["equipment"]), "yes" if e["exact"] else "no", lic, e["duration_s"],
            cell(e["author"]), e["page"], cell(e["note"])))
    lines += ["", "## Searched, per row", "", "Every row ran its freesound and Commons (audio and video) queries below.", ""]
    for row, (era, nation, family, fsq, cq) in ROWS.items():
        got = sum(1 for e in entries if e["row"] == row)
        lines.append("### %s (%s %s %s): %d new" % (row, era, nation, family, got))
        lines.append("")
        if row in SEARCH_NOTES:
            lines.append(SEARCH_NOTES[row])
            lines.append("")
        lines.append("- freesound: " + "; ".join(fsq))
        lines.append("- Commons: " + "; ".join(cq))
        if row in ARCHIVE_ROWS:
            lines.append("- archive.org file-name pattern: `%s`" % ARCHIVE_ROWS[row][1])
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
        dup = entry_key(e) in skip
        ok = bool(pr and pr["codec"] == "mp3" and "mp3" in pr["format"] and abs(pr["duration"] - e["duration_s"]) < 0.05
                  and lic and not hard and e["file"] in sources and not dup
                  and e["distance"] in DISTANCE_RANK and e["duration_s"] <= MAX_SECONDS + 1)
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
        fn = {"fs": lambda q: fs_search(q, read_key()), "commons": commons_search, "archive": archive_row}[a[1]]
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
    elif cmd == "fetch":
        cmd_fetch()
    elif cmd == "verify":
        cmd_verify()
    else:
        sys.exit(__doc__)
