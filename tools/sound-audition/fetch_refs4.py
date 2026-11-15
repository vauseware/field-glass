#!/usr/bin/env python3
"""Find and fetch freely licensed recordings of real WW1 and WW2 equipment: fourth pass.

The third pass found no audio file for these rows on freesound, Commons or the USC library.
This pass adds Commons video, whose sound track is cut out, and new freesound queries.

  python3 -I fetch_refs4.py search [row ...]        run every query in ROWS, cache to candidates4.json
  python3 -I fetch_refs4.py q <fs|commons|archive> "<query>"   one ad-hoc query, printed, not cached
  python3 -I fetch_refs4.py show <row> [regex] [all]  print cached candidates for a row
  python3 -I fetch_refs4.py info <source> <id>      print full text of one candidate
  python3 -I fetch_refs4.py fetch                   download PICKS into refs4/, convert, write manifest
  python3 -I fetch_refs4.py verify                  re-check refs4/ against its manifest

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
REFS = os.path.join(HERE, "refs4")
ORIG = os.path.join(REFS, "orig")
CANDIDATES = os.path.join(HERE, "candidates4.json")
PRIOR_MANIFEST = os.path.join(HERE, "refs", "manifest.json")
PRIOR_MANIFEST2 = os.path.join(HERE, "refs2", "manifest.json")
PRIOR_MANIFEST3 = os.path.join(HERE, "refs3", "manifest.json")
SOURCES = os.path.join(REFS, "sources.json")
UA = "sound-ref-fetch/0.4"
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

# row: (era, nation, family, freesound queries, commons queries)
ROWS = {
    "DE2": ("ww2", "DE", "mg",
            ["mg 42 firing", "mg42 burst", "mg3 firing", "mg3 burst", "mg 3 bundeswehr", "mg1 machine gun", "m53 sarac", "sarac",
             "mg 74 firing", "german mg range", "1200 rpm machine gun", "fast machine gun burst", "belt fed 7.62 burst",
             "maschinengewehr schiessen", "schiessplatz mg", "truppenuebungsplatz"],
            ["MG 42", "MG42", "MG 34", "MG3", "MG 3", "Maschinengewehr", "Bundeswehr MG3", "MG3 firing", "MG 3 schießen",
             "machine gun Bundeswehr", "German soldiers machine gun range", "MG 74", "Zastava M53", "MG 51"]),
    "DE4": ("ww2", "DE", "field-gun",
            ["pak 40 firing", "88 flak firing", "flak 36 firing", "anti tank gun firing", "antitank gun shot", "field howitzer firing",
             "105mm howitzer shot", "leichte feldhaubitze", "feldhaubitze", "haubitze", "kanone schuss", "geschuetz", "salutschuss",
             "artillery gun shot outdoor", "bofors firing"],
            ["8.8 cm Flak", "Flak 36", "Flak 18", "Pak 40", "Pak 38", "leFH 18", "Feldhaubitze", "88 mm gun firing", "anti-tank gun firing",
             "Haubitze schießen", "Geschütz feuert", "Salutschuss", "howitzer firing", "artillery live fire"]),
    "DE5": ("ww2", "DE", "rocket",
            ["nebelwerfer firing", "rocket launcher salvo", "mlrs launch", "mlrs salvo", "grad launch", "bm-21", "grad salvo",
             "rocket artillery launch", "rocket battery firing", "himars launch distant", "raketenwerfer"],
            ["Nebelwerfer", "Wurfgranate", "Katyusha firing", "BM-13", "BM-21 Grad firing", "multiple rocket launcher firing",
             "rocket artillery firing", "Raketenwerfer", "MLRS firing", "LARS Raketenwerfer"]),
    "W2": ("great-war", "UK", "mg",
           ["vickers machine gun firing", "vickers 303 burst", "303 machine gun", "water cooled machine gun firing", "m1917 browning firing",
            "browning water cooled", "slow machine gun burst", "heavy machine gun slow", "tripod machine gun burst", "old machine gun firing"],
           ["Vickers machine gun", "Vickers gun firing", "Vickers MMG", "Vickers .303", "M1917 Browning machine gun", "water-cooled machine gun",
            "machine gun firing First World War", "Vickers gun demonstration"]),
    "W3": ("great-war", "UK", "mg",
           ["lewis gun burst", "lewis automatic rifle", "pan magazine machine gun", "light machine gun 303", "bren burst distant",
            "light machine gun burst outdoor", "lmg burst distant", "dp-28", "degtyaryov"],
           ["Lewis gun", "Lewis gun firing", "Lewis automatic machine gun", "Lewis light machine gun", "DP-28 firing", "Degtyaryov machine gun"]),
    "W4": ("great-war", "UK", "field-gun",
           ["gun salute", "royal gun salute", "kings troop", "saluting gun", "minute gun", "noon gun", "one o'clock gun", "remembrance gun",
            "ceremonial gun fire", "field gun salute", "13 pounder", "18 pounder", "qf gun", "saluting battery", "gun salute distant",
            "cannon salute distant", "21 gun salute"],
           ["King's Troop", "King's Troop Royal Horse Artillery", "13-pounder", "18-pounder", "QF 13-pounder", "QF 18-pounder", "gun salute",
            "royal gun salute", "41-gun salute", "62-gun salute", "21-gun salute", "One O'Clock Gun", "saluting battery", "minute gun"]),
    "W7": ("great-war", "FR", "mg",
           ["hotchkiss firing", "hotchkiss machine gun firing", "chauchat firing", "benet mercie", "strip fed machine gun",
            "french machine gun", "mitrailleuse tir", "fusil mitrailleur tir", "fm 24/29", "chatellerault", "aa-52", "slow light machine gun",
            "bar browning automatic rifle", "browning automatic rifle", "m1918 bar"],
           ["Hotchkiss machine gun", "Hotchkiss M1914", "Hotchkiss Mle 1914", "Chauchat", "mitrailleuse", "mitrailleuse Hotchkiss",
            "fusil-mitrailleur", "FM 24/29", "Browning Automatic Rifle", "M1918 BAR firing"]),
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
    ("DE2", 1, "commons", "File:Maschinengewehr 42.ogv", "MG 42, 1943 US Army training film on enemy weapons",
     True, "unknown", None, FILM + " The whole 163 s film."),
    ("DE2", 2, "commons", "File:Mg 34.ogv", "MG 34, 1943 US Army training film on enemy weapons, first part",
     True, "unknown", (0, 180), FILM),
    ("DE2", 3, "commons", "File:Mg 34.ogv", "MG 34, 1943 US Army training film on enemy weapons, second part",
     True, "unknown", (180, 261.1), FILM + " A level scan found its sharpest transients at about 14 and 24 s into this part."),
    ("DE4", 1, "commons", "File:Salutt festningen.ogv", "M101 105 mm howitzer, gun salute, for the leFH 18 10.5 cm",
     False, None, None, "Trondheim, Norway, 4 Dec 2005, a royal birth salute; filmed and released to the public domain by the "
     "Commons user. The M101 is the US 105 mm field howitzer of WW2, the same class as the German leFH 18. Salute charges. "
     "Camera microphone, so expect wind and onlookers."),
    ("DE5", 1, "commons", "File:Ukr bm-21 hrad firing.webm", "BM-21 Grad salvo, for the Nebelwerfer",
     False, None, None, "Ukrainian 156th Mechanized Brigade on training, 2025, from Operational Command West. The BM-21 is the "
     "post-war successor of the Soviet Katyusha, the Nebelwerfer's opposite number. Modern rockets: the nearest real "
     "relative found, not WW2."),
    ("W4", 1, "commons", "File:Kunnialaukaukset Lippujuhlan päivä 2014 4.webm",
     "Russian 76.2 mm M1902 field gun, seven-gun salute, for the 18-pounder", False, None, None,
     "Reenactors of an artillery guild, Finnish Flag Day, Lappeenranta, 4 Jun 2014; public domain. The M1902 is a quick-firing "
     "field gun of the same generation as the 18-pounder and 13-pounder. Sound track of the 480p transcode, since the original "
     "is over the size limit. Ceremony, so a crowd and commands may be audible."),
    ("W4", 2, "commons", "File:21-gun salute on top of Edinburgh Castle.webm",
     "British 105 mm L118 light gun, 21-gun salute, Edinburgh Castle", False, None, None,
     "Prince Charles' birthday salute, 14 Nov 2015, from Flickr. Gun not named in the description; Edinburgh Castle salutes "
     "use the L118 (assumed). A modern British gun, not a WW1 one. Crowd likely."),
    ("W7", 1, "freesound", "675657", "Browning Automatic Rifle M1918", False, "unknown", None,
     "USC Cinema / Sunset Editorial film library (via craigsmith). The BAR reached US troops in France in 1918, beside the "
     "Chauchat; exact for late-war US, a stand-in for the French Chauchat and Hotchkiss. Recording date and place unknown."),
    ("W7", 2, "freesound", "486042", "Browning Automatic Rifle M1918, large", False, "unknown", None,
     "USC Cinema / Sunset Editorial film library (via craigsmith); the card calls it 'Large Browning automatic rifle. "
     "Machine gun.' Same notes as W7-1."),
]

# Commons transcodes for originals over MAX_BYTES. Same file, re-encoded by Commons.
DOWNLOAD_OVERRIDE = {
    "File:Kunnialaukaukset Lippujuhlan päivä 2014 4.webm":
        "https://upload.wikimedia.org/wikipedia/commons/transcoded/4/43/Kunnialaukaukset_Lippujuhlan_p%C3%A4iv%C3%A4_2014_4.webm/"
        "Kunnialaukaukset_Lippujuhlan_p%C3%A4iv%C3%A4_2014_4.webm.480p.vp9.webm",
}

# Per-row notes for the README: what the search turned up when nothing was kept, or why picks are stand-ins.
SEARCH_NOTES = {
    "DE2": "Freesound still has only layered or game MG 42 audio. Found on Commons: the 1943 US Army films on the MG 42 and MG 34, "
           "real guns, narrated.",
    "DE4": "No German gun on freesound or Commons. Modern howitzers on Commons (M777, D-30, 2S1, Msta) skipped for the M101, the WW2 "
           "105 mm. USC '37mm anti-tank gun' (438508) skipped: a man speaks throughout.",
    "DE5": "No Nebelwerfer or Katyusha. Kept one BM-21 Grad. The DVIDS BM-21 b-roll is over the size limit; HIMARS and M270 skipped as "
           "further from the Nebelwerfer.",
    "W2": "Nothing. 'Vickers' still matches only birdsong recordings by a recordist named Vickers and modern assault rifles.",
    "W3": "Nothing. No Lewis gun or DP-28 audio on freesound or Commons.",
    "W4": "No 13- or 18-pounder. Kept a 76.2 mm M1902 of the same generation and an Edinburgh Castle salute. freesound 43783 (US "
          "Veterans Day 21-gun salute) skipped again: parade noise, gun not named. Many Commons salutes are from modern guns abroad.",
    "W7": "No Chauchat or Hotchkiss. Kept two USC recordings of the BAR, the US Army's 1918 automatic rifle. Most 'bar' hits were pubs.",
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
    """source:id of a manifest entry from refs2/, refs3/ or refs4/, read from its page URL."""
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
    for path in (PRIOR_MANIFEST2, PRIOR_MANIFEST3):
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
        if c["hard"]:
            sys.exit("content or incoming rule words in %s %s: %s" % (source, cid, c["hard"]))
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
