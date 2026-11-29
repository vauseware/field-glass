# Builds battles/shiloh/battle.json. Run from the repo root: python3 battles/shiloh/make.py
# Local metres from 35.1350N 88.3430W (x east, y north). The 7 km square holds the whole fight of 6 and 7 April 1862:
# Pittsburg Landing and its bluff on the Tennessee, every Union camp from Stuart's on Lick Creek to McDowell's at the
# Owl Creek bridge, Fraley Field where it began, the Confederate lines of 5 April and the forks of the Bark and Corinth
# roads. Every fact is from the research note on issue #205. Its anchors are OpenStreetMap features, kept here in
# latitude and longitude and converted once; the fields, roads, creeks and ponds are OpenStreetMap ways (osm.json, from
# fetch_osm.py; ODbL), picked by the ids the note gives. The Union camps and the Confederate lines of 5 April are the
# note's placements from the headquarters monuments and Reed's words, good to 200 or 250 m. Units are brigades.
# Clock times are local mean time; the sources' watches disagree by up to an hour, and the note's rule is followed:
# Reed for a brigade's own position times, the Staff Ride Handbook for chapter times.
import json, math, re, datetime as dt
HERE = "battles/shiloh/"
LAT0, LON0 = 35.135, -88.343
KX, KY = 111320 * math.cos(math.radians(LAT0)), 111320  # tools/fetch_terrain.py's metres per degree
def M(lat, lon): return (round((lon - LON0) * KX), round((lat - LAT0) * KY))
HALF_EXTENT = 3500
WATER = 109.5  # the Tennessee stands at 109.1 m in the DEM [note 1.3]

# ---- terrain ----
T = json.load(open(HERE + "terrain.json"))
COLS, SP = T["cols"], T["spacing"]; HALF = COLS * SP / 2
assert HALF == HALF_EXTENT, "terrain.json is not the battle's extent"
def z(x, y):
    c, r = int((x + HALF) / SP), int((HALF - y) / SP)
    return T["z"][r * COLS + c] if 0 <= c < COLS and 0 <= r < COLS else None
def on_map(p, margin=0): return max(map(abs, p)) < HALF_EXTENT - margin
def on_land(p): return on_map(p) and z(*p) is not None and z(*p) > WATER
def valley(seed, step, n, window=150, stop=None):  # follow a valley floor row by row (step in y) or column by column (step in x)
    pts = [seed]
    for _ in range(n):
        x, y = pts[-1]
        if step[1]: cands = [(z(xx, y + step[1]), (xx, y + step[1])) for xx in range(x - window, x + window + 1, 25)]
        else: cands = [(z(x + step[0], yy), (x + step[0], yy)) for yy in range(y - window, y + window + 1, 25)]
        cands = [c for c in cands if c[0] is not None]
        zz, p = min(cands)
        if stop and stop(zz, p): break
        pts.append(p)
    return pts
def thin(pts, every): return pts[::every] + ([pts[-1]] if (len(pts) - 1) % every else [])

# ---- the clock: 6 and 7 April 1862, local mean time ----
UTC = dt.timezone.utc
T0 = dt.datetime(1862, 4, 6, tzinfo=UTC)
def D(day, hm): return f"1862-04-{day:02d} {hm}"
def A(hm): return D(6, hm)  # Sunday
def B(hm): return D(7, hm)  # Monday
def sec(t): return (dt.datetime.strptime(t, "%Y-%m-%d %H:%M:%S" if t.count(":") == 2 else "%Y-%m-%d %H:%M").replace(tzinfo=UTC) - T0).total_seconds()
def fmt(s): s = round(s); return (T0 + dt.timedelta(seconds=s)).strftime("%Y-%m-%d %H:%M" + (":%S" if s % 60 else ""))
def plus(t, mins): return fmt(sec(t) + mins * 60)
START, END = A("04:30"), B("17:30")

# ---- places (WGS84), the note's anchor table (1.2): OpenStreetMap features ----
PLACES = {
    'landing': (35.14912, -88.31861), 'grant_hq': (35.15072, -88.32060), 'siege_guns': (35.15050, -88.32524),
    'whlw_hq': (35.15105, -88.32432), 'tuttle_hq': (35.15184, -88.32934), 'sweeny_hq': (35.15279, -88.33261),
    'mcarthur_hq': (35.15327, -88.33679), 'pl_x_hs': (35.15384, -88.33658), 'russian_tenant': (35.15670, -88.33840),
    'perry': (35.15367, -88.33860), 'mulberry': (35.15035, -88.33672), 'chamber': (35.15202, -88.33042),
    'veatch_hq': (35.14757, -88.33336), 'cavalry_field': (35.14700, -88.34021), 'jones': (35.14834, -88.34649),
    'oglesby_hq': (35.15080, -88.34631), 'sowell': (35.14772, -88.35208), 'crescent': (35.14218, -88.35376),
    'tilghman': (35.14895, -88.34182), 'mcclernand_hq': (35.14056, -88.34642), 'water_oaks': (35.13841, -88.35047),
    'crossroads': (35.13740, -88.35217), 'sherman_hq': (35.13530, -88.35307), 'church': (35.13398, -88.35473),
    'oh70': (35.13308, -88.35642), 'mcdowell_hq': (35.13855, -88.36015), 'ben_howell': (35.13890, -88.35962),
    'owl_bridge': (35.14135, -88.37052), 'rhea': (35.12793, -88.35326), 'oh53': (35.12897, -88.35316),
    'lost_field': (35.13141, -88.34710), 'review': (35.13541, -88.34599), 'duncan': (35.13743, -88.34041),
    'ruggles': (35.13777, -88.34253), 'hornets_nest': (35.13775, -88.33796), 'sunken_w': (35.13705, -88.33711),
    'sunken_hs': (35.13267, -88.33127), 'whlw_fell': (35.13880, -88.33753), 'hells_hollow': (35.14019, -88.33493),
    'hurlbut_hq': (35.14217, -88.33217), 'iowa3_camp': (35.14122, -88.33530), 'cloud': (35.14138, -88.33103),
    'wicker': (35.13552, -88.33230), 'bloody_pond': (35.13344, -88.33208), 'george_cabin': (35.13214, -88.33360),
    'peach_orchard': (35.13192, -88.33201), 'sarah_bell': (35.13043, -88.33278), 'johnston_fell': (35.13010, -88.32965),
    'davis_wheat': (35.13090, -88.33828), 'barnes': (35.12982, -88.34151), 'hp_x_ec': (35.13115, -88.34009),
    'hp_x_hs': (35.12848, -88.32807), 'stuart_hq': (35.12819, -88.32610), 'mccullers': (35.12463, -88.32041),
    'peabody_hq': (35.12727, -88.34675), 'prentiss_hq': (35.12627, -88.33774), 'spain': (35.12253, -88.34008),
    'gladden_marker': (35.12214, -88.34186), 'fraley': (35.12098, -88.35695), 'seay': (35.11958, -88.35570),
    'woods_field': (35.11861, -88.36193), 'widow_howell': (35.12286, -88.36868),
    'bark_x_gladden': (35.10946, -88.34778), 'dill_mouth': (35.14490, -88.31931),
    # [DERIVED] in the note, to 200 or 250 m: label "about here"
    'forks': (35.1099, -88.3617), 'east_bank': (35.149, -88.313), 'lw_entry': (35.166, -88.341),
}
P = {k: M(*v) for k, v in PLACES.items()}
def off(p, dx, dy): return (round(p[0] + dx), round(p[1] + dy))
assert math.dist(P['landing'], (2221, 1572)) < 3 and math.dist(P['church'], (-1068, -114)) < 3, "the anchors are the note's"

# ---- OpenStreetMap (ODbL): the fields, roads, creeks and ponds the note names, by way id ----
O = json.load(open(HERE + "osm.json"))
def way(kind, *ids):  # the ways' runs, in the order given
    out = []
    for i in ids:
        runs = [r["pts"] for r in O[kind] if r["id"] == i]
        assert runs, (kind, i, "a way the note names is not in osm.json")
        out += runs
    return out
def chain(*runs):  # join runs end to end, each turned to start where the last ended
    pts = [tuple(p) for p in runs[0]]
    for i, r in enumerate(runs[1:]):
        r = [tuple(p) for p in r]
        if i == 0 and min(math.dist(pts[0], r[0]), math.dist(pts[0], r[-1])) < min(math.dist(pts[-1], r[0]), math.dist(pts[-1], r[-1])): pts = pts[::-1]
        if math.dist(pts[-1], r[-1]) < math.dist(pts[-1], r[0]): r = r[::-1]
        pts += r[1:] if math.dist(pts[-1], r[0]) < 30 else r
    return pts
FIELD_IDS = {  # the note's list (1.5); Lost Field is a node, and Woolf Field has no polygon
    765771103: "Fraley Field", 765771102: "Seay Field", 965668159: "Wood's Field", 965671381: "Widow Howell Field",
    765771097: "Rhea Field", 965672108: "Spain Field", 765759508: "Barnes Field", 765759509: "Davis wheat field",
    765759511: "Sarah Bell's field", 965916329: "Peach Orchard", 965671384: "Larkin Bell Field", 965671387: "McCuller's Field",
    765759510: "Wicker Field", 765759506: "Duncan Field", 765759505: "Review Field", 765771107: "Ben Howell Field",
    765771090: "Crescent Field", 765771088: "Sowell Field", 765763356: "Jones Field", 765771092: "Cavalry Field",
    765771093: "Mulberry Field", 765771095: "Perry Field", 765771106: "Russian Tenant Field", 765771094: "Chamber Field",
    765763349: "Cloud Field", 765763348: "Stacy Field",
}
FIELDS = [[tuple(p) for p in f["poly"]] for f in O["fields"] if f["id"] in FIELD_IDS]
assert len(FIELDS) == len(FIELD_IDS), "a field the note names is missing from osm.json"
def centre(poly):
    a = sum(poly[i][0] * poly[i - 1][1] - poly[i - 1][0] * poly[i][1] for i in range(len(poly))) / 2
    return (round(sum((poly[i][0] + poly[i - 1][0]) * (poly[i][0] * poly[i - 1][1] - poly[i - 1][0] * poly[i][1]) for i in range(len(poly))) / (6 * a)),
            round(sum((poly[i][1] + poly[i - 1][1]) * (poly[i][0] * poly[i - 1][1] - poly[i - 1][0] * poly[i][1]) for i in range(len(poly))) / (6 * a)))
FIELD_AT = {FIELD_IDS[f["id"]]: centre([tuple(p) for p in f["poly"]]) for f in O["fields"] if f["id"] in FIELD_IDS}
POND = {f["id"]: [tuple(p) for p in f["poly"]] for f in O["ponds"]}

# The roads, with the 1862 names Reed and the Staff Ride Handbook use [note 1.4]. The Corinth road is the park's
# Pittsburg Landing Road from the landing, its "Confederate Road" past the north edge of Duncan Field to the crossroads,
# the road by the church and the Western Corinth Road to Fraley Field; south of that it is drawn straight to the forks.
R_PL = way("roads", 19500606)[0]  # Pittsburg Landing Road, (1930, 1753) to the Hamburg and Savannah road (482, 2208)
R_CONF = way("roads", 19500469)[0]  # (-816, 311) to (1343, 1796)
CORINTH = chain([P['landing'], (2040, 1680)], R_PL[:5], R_CONF, *way("roads", 19491095), *way("roads", 965745295), *way("roads", 965745294),
               *way("roads", 19493189), [(-1277, -1557), (-1450, -2200), P['forks']])
EAST_CORINTH = chain(*way("roads", 132930965), *way("roads", 19494977), *way("roads", 132930985), *way("roads", 19496074))
HAMBURG_PURDY = chain(*way("roads", 219477668), *way("roads", 19543584), *way("roads", 19500088))
HAMBURG_SAV = chain(*way("roads", 19498958), *way("roads", 19498954), *way("roads", 19501005), *way("roads", 19493081)) + [(390, 2540), P['lw_entry']]
BARK = chain(*way("roads", 19500245), *way("roads", 132930922), *way("roads", 19500252)) + [tuple(p) for p in way("roads", 19498544)[0]]
SUNKEN = way("roads", 653664534)[0]  # the farm track from the east side of Duncan Field to the Peach Orchard
OWL = way("waters", 765826713)[0]
TILGHMAN = chain(*way("waters", 965668155), *way("waters", 965668156), *way("waters", 765826714))
DILL = way("waters", 765826715)[0]
SHILOH_BR = chain(*way("waters", 965745296), *way("waters", 965745297), *way("waters", 965745293), *way("waters", 965745299), *way("waters", 965745298), *way("waters", 965745301), *way("waters", 965745300))
LICK = way("waters", 558298159)[0]
SNAKE = way("waters", 558625083)[0]
# Locust Grove Branch [note 1.3]: no OpenStreetMap way; traced down the DEM from below Spain Field east to Lick Creek
LOCUST = thin(valley((450, -1525), (25, 0), 80, window=125, stop=lambda zz, p: p[0] > 2400), 6)

def label(name, p, dy=0, dx=0, **kw): return dict(name=name, at=[round(p[0] + dx), round(p[1] + dy)], **kw)
def line(type, name, pts, **kw): return dict(type=type, name=name, pts=[[round(x), round(y)] for x, y in pts], **kw)
def quad(c, w, h, rot=0):  # a rectangle w by h metres centred on c, its long side turned rot degrees from east
    co, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    return [[round(c[0] + co * dx - s * dy), round(c[1] + s * dx + co * dy)] for dx, dy in [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]]
def hull(c, L=50, W=12, rot=90):  # a steamboat's hull in plan, bow toward rot (degrees from east, anticlockwise)
    co, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    return [[round(c[0] + co * dx - s * dy), round(c[1] + s * dx + co * dy)] for dx, dy in [(-L / 2, -W / 2), (L / 2 - 8, -W / 2), (L / 2, 0), (L / 2 - 8, W / 2), (-L / 2, W / 2)]]

# The Union camps where 3.1 puts each brigade, drawn until the camp is overrun and again once it is taken back on the
# 7th [note 3.7: "the Union divisions are back in their camps and halt there" by 4 p.m.]
CAMPS = [  # (name, centre, lost, retaken)
    ("McDowell's camp", (-1900, 250), A("11:20"), B("16:00")), ("Buckland's camp", (-1450, -150), A("10:00"), B("16:00")),
    ("Hildebrand's camps", (-850, -350), A("10:00"), B("16:00")), ("the 53rd Ohio's camp", P['oh53'], A("09:30"), B("16:00")),
    ("Raith's camp", (-600, 150), A("11:00"), B("16:00")), ("Marsh's camp, Woolf Field (about here)", (-455, 557), A("11:15"), B("16:00")),
    ("Hare's camp", (-300, 1650), None, None), ("Peabody's camp", P['peabody_hq'], A("09:00"), B("16:00")),
    ("Miller's camp", (450, -1100), A("09:00"), B("16:00")), ("Stuart's camp", P['stuart_hq'], A("14:15"), B("14:00")),
    ("Williams's camp", (850, 750), A("17:00"), B("12:00")), ("Lauman's camp", (1434, 678), A("17:00"), B("12:00")),
    ("Veatch's camp", P['veatch_hq'], None, None), ("Tuttle's camp", P['tuttle_hq'], None, None),
    ("Sweeny's camp", P['sweeny_hq'], None, None), ("McArthur's camp", P['mcarthur_hq'], None, None),
]
features = []
for name, c, lost, back in CAMPS:
    poly = quad(c, 320, 140, 0)
    features.append(dict(type="camp", poly=poly, **({"until": lost} if lost else {})))
    if back: features.append(dict(type="camp", poly=poly, **{"from": back}))
features += [
    line("creek", "Owl Creek", OWL, at=[-2050, 1250], rot=40), line("creek", "Snake Creek", SNAKE, at=[1800, 3200], rot=-60),
    line("creek", "Lick Creek", LICK, at=[2750, -1500], rot=0), line("creek", "Tilghman Branch", TILGHMAN, at=[-60, 1700], rot=80),
    line("creek", "Dill Branch", DILL, at=[1750, 1050], rot=0), line("creek", "Shiloh Branch", SHILOH_BR, at=[-1950, -350], rot=20),
    line("creek", "Locust Grove Branch (traced from the ground)", LOCUST, at=[1200, LOCUST[len(LOCUST) // 2][1] - 90], rot=0),
    line("road", "Corinth road", CORINTH, at=[-1500, -2300], rot=70), line("road", "Eastern Corinth road", EAST_CORINTH, at=[-120, -2000], rot=70),
    line("road", "Hamburg and Purdy road", HAMBURG_PURDY, at=[-1900, 620], rot=20), line("road", "Hamburg and Savannah road (the River road)", HAMBURG_SAV, at=[1180, -480], rot=70),
    line("road", "Bark road", BARK, at=[-1000, -2700], rot=5), line("road", "the Sunken Road", SUNKEN, at=[870, -80], rot=38),
    line("road", "Reconnoitering road", way("roads", 19502196)[0], at=[-900, -1350], rot=35), line("road", "Peabody road", way("roads", 19499015)[0]),
    line("road", "Brown's Landing road", chain(*way("roads", 19497836), *way("roads", 765826722))),
    line("road", "Pittsburg Landing road", R_PL),
    line("fence", "the brush fence on the east edge of Duncan Field", [(258, 470), (300, 300), (330, 160)]),
    dict(type="water", poly=[list(p) for p in POND[653668350]]), dict(type="water", poly=[list(p) for p in POND[653725322]]),
]
# Steamboats at the landing all through, and the gunboats on their stations [note 3.5]; the gunboats themselves are
# batteries on the water (`artillery` units), as Fort Fisher draws its fleet, since the Civil War skin has no ship hook.
for i, y in enumerate((1480, 1540, 1610, 1680)): features.append(dict(type="ship", poly=hull((2275 + 8 * (i % 2), y), 46, 11, 90 if i % 2 else 270)))
GUNBOAT_STATIONS = [  # (unit, where, from, until), along the channel from the landing [note 3.5]
    ("tyler", (2400, 1570), START, A("09:25")), ("tyler", (2400, 0), A("09:45"), A("15:50")), ("tyler", (2330, 400), A("16:00"), A("17:20")),
    ("tyler", (2300, 1110), A("17:35"), B("00:55")), ("tyler", (2400, 1570), B("01:15"), END),
    ("lexington", (2330, 560), A("16:00"), A("17:20")), ("lexington", (2270, 920), A("17:35"), A("20:00")),
    ("lexington", (2380, 1450), B("01:00"), B("07:55")),
]
for id, c, t0, t1 in GUNBOAT_STATIONS: features.append(dict(type="ship", poly=hull(c, 55, 13, 90), **{"from": t0, "until": t1}))
features += [
    label("Pittsburg Landing", P['landing'], dy=-95, dx=-170), label("Grant's headquarters", P['grant_hq'], dy=70),
    label("the siege guns", P['siege_guns'], dy=-70), label("Shiloh Church", P['church'], dy=-70),
    label("the crossroads", P['crossroads'], dy=70, dx=-60), label("the Hornets' Nest", P['hornets_nest'], dy=40, dx=110),
    label("Peach Orchard", P['peach_orchard'], dy=-60), label("Bloody Pond", P['bloody_pond'], dy=-55, dx=40),
    label("Hell's Hollow (about here)", P['hells_hollow'], dy=60), label("W. Manse George cabin", P['george_cabin'], dy=-55, dx=-60),
    label("Johnston mortally wounded", P['johnston_fell'], dy=-60), label("W. H. L. Wallace falls", P['whlw_fell'], dy=55, dx=-40),
    label("Water Oaks Pond", P['water_oaks'], dy=-55), label("Woolf Field (about here)", (-455, 557), dy=-40, dx=-150),
    label("Lost Field", P['lost_field'], dy=-45), label("forks of the Bark and Corinth roads (about here)", P['forks'], dy=-80),
    label("Hardee's line, night of 5 April (about here)", (-1500, -2020), dy=-110, rot=25), label("Bragg's line, night of 5 April (about here)", (-1200, -2750), dy=-110, rot=25),
    label("to Corinth, 22 miles", (-1900, -3350), rot=70), label("Lew Wallace's road from Crump's Landing (about here)", P['lw_entry'], dy=-160, dx=280, rot=-75),
    label("Tennessee River", (2400, -200), rot=80), label("mouth of Dill Branch", P['dill_mouth'], dy=-70, dx=-80),
    label("east bank: Buell's men come down to be ferried", P['east_bank'], dy=-200, dx=250, rot=85),
    label("Fraley Field", FIELD_AT["Fraley Field"], dy=-40), label("Seay Field", FIELD_AT["Seay Field"], dy=-40),
    label("Rhea Field", FIELD_AT["Rhea Field"], dy=-40), label("Spain Field", FIELD_AT["Spain Field"], dy=-40),
    label("Duncan Field", FIELD_AT["Duncan Field"], dy=-30), label("Review Field", FIELD_AT["Review Field"], dy=-30),
    label("Sarah Bell's field", FIELD_AT["Sarah Bell's field"], dy=-60), label("Davis wheat field", FIELD_AT["Davis wheat field"], dy=-40),
    label("Wicker Field", FIELD_AT["Wicker Field"], dy=-30), label("Jones Field", FIELD_AT["Jones Field"], dy=-40),
    label("Cavalry Field", FIELD_AT["Cavalry Field"], dy=-40), label("Perry Field", FIELD_AT["Perry Field"], dy=-40),
    label("Cloud Field", FIELD_AT["Cloud Field"], dy=-40), label("Ben Howell Field", FIELD_AT["Ben Howell Field"], dy=-40),
    label("McCuller's Field", FIELD_AT["McCuller's Field"], dy=-40), label("Larkin Bell Field", FIELD_AT["Larkin Bell Field"], dy=-40),
    label("Crescent Field", FIELD_AT["Crescent Field"], dy=-40), label("Wood's Field", FIELD_AT["Wood's Field"], dy=-40),
]
bad = [f["name"] for f in features if "at" in f and f.get("name") and "River" not in f["name"] and not on_land(f["at"])]
assert not bad, (bad, "labels off the map or in the river")
for f in features:
    for p in f.get("pts", []): assert on_map(p, -1), (f.get("name"), p, "a line off the map")

# ---- order of battle: (id, side, short, name, commander, type, strength, extra) [note 2] ----
# Strengths: Union "present" and the Confederate Hardee and Breckinridge brigades from the Staff Ride Handbook's
# appendices; Polk's and Bragg's brigades are the note's split of their division totals; the artillery is grouped.
OOB = [
    # Army of the Tennessee, Grant
    ("hare", "union", "Hare", "1st Brigade, McClernand's division: 8th and 18th Illinois, 11th and 13th Iowa", "Col. Abraham M. Hare (wounded), Col. Marcellus M. Crocker", "infantry", 2214, {}),
    ("marsh", "union", "Marsh", "2nd Brigade, McClernand's division: 11th, 20th, 45th and 48th Illinois", "Col. C. Carroll Marsh", "infantry", 1847, {}),
    ("raith", "union", "Raith", "3rd Brigade, McClernand's division: 17th, 29th, 43rd and 49th Illinois", "Col. Julius Raith (mortally wounded), Lt. Col. Enos P. Wood", "infantry", 2153, {}),
    ("a_mcc", "union", "McClernand's guns", "McClernand's batteries: McAllister's D/1st Illinois, Schwartz's E/2nd Illinois, Dresser's D/2nd Illinois and Burrows's 14th Ohio, with the division's cavalry", "Maj. Gen. John A. McClernand", "artillery", 727, dict(guns=8)),
    ("tuttle", "union", "Tuttle", "1st Brigade, W. H. L. Wallace's division: 2nd, 7th, 12th and 14th Iowa", "Col. James M. Tuttle", "infantry", 1804, {}),
    ("mcarthur", "union", "McArthur", "2nd Brigade, W. H. L. Wallace's division: 9th and 12th Illinois, 81st Ohio, 13th and 14th Missouri (Birge's sharpshooters)", "Brig. Gen. John McArthur (wounded), Col. Thomas Morton", "infantry", 2548, {}),
    ("sweeny", "union", "Sweeny", "3rd Brigade, W. H. L. Wallace's division: 8th Iowa, 7th, 50th, 52nd, 57th and 58th Illinois", "Col. Thomas W. Sweeny (wounded), Col. Silas D. Baldwin", "infantry", 3571, {}),
    ("a_whlw", "union", "Wallace's guns", "W. H. L. Wallace's batteries: Willard's A/1st Illinois; Richardson's D, Welker's H and Stone's K, 1st Missouri", "Brig. Gen. W. H. L. Wallace (mortally wounded)", "artillery", 485, dict(guns=8)),
    ("smith_ml", "union", "M. L. Smith", "1st Brigade, Lew Wallace's division: 8th Missouri, 11th and 24th Indiana", "Col. Morgan L. Smith", "infantry", 1998, {}),
    ("thayer", "union", "Thayer", "2nd Brigade, Lew Wallace's division: 1st Nebraska, 23rd Indiana and 58th Ohio; the 68th Ohio stayed with the baggage", "Col. John M. Thayer", "infantry", 1786, {}),
    ("whittlesey", "union", "Whittlesey", "3rd Brigade, Lew Wallace's division: 20th, 76th and 78th Ohio; the 56th Ohio stayed with the baggage", "Col. Charles Whittlesey", "infantry", 2016, {}),
    ("a_lw", "union", "Lew Wallace's guns", "Lew Wallace's batteries: Thompson's 9th Indiana and Thurber's I/1st Missouri", "Maj. Gen. Lew Wallace", "artillery", 789, dict(guns=4)),
    ("williams", "union", "Williams", "1st Brigade, Hurlbut's division: 3rd Iowa, 28th, 32nd and 41st Illinois", "Col. Nelson G. Williams (wounded), Col. Isaac C. Pugh", "infantry", 2407, {}),
    ("veatch", "union", "Veatch", "2nd Brigade, Hurlbut's division: 25th Indiana, 14th, 15th and 46th Illinois", "Col. James C. Veatch", "infantry", 2722, {}),
    ("lauman", "union", "Lauman", "3rd Brigade, Hurlbut's division: 31st and 44th Indiana, 17th and 25th Kentucky", "Brig. Gen. Jacob G. Lauman", "infantry", 1751, {}),
    ("a_hurl", "union", "Hurlbut's guns", "Hurlbut's batteries: Mann's Missouri, Ross's 2nd Michigan and Myers's 13th Ohio", "Brig. Gen. Stephen A. Hurlbut", "artillery", 945, dict(guns=6)),
    ("mcdowell", "union", "McDowell", "1st Brigade, Sherman's division: 6th Iowa, 46th Ohio, 40th Illinois, with Behr's 6th Indiana battery", "Col. John A. McDowell", "infantry", 1903, {}),
    ("stuart", "union", "Stuart", "2nd Brigade, Sherman's division: 55th Illinois, 54th and 71st Ohio, camped alone on the far left", "Col. David Stuart (wounded), Col. T. Kilby Smith", "infantry", 1939, {}),
    ("hildebrand", "union", "Hildebrand", "3rd Brigade, Sherman's division: 53rd, 57th and 77th Ohio", "Col. Jesse Hildebrand", "infantry", 1883, {}),
    ("buckland", "union", "Buckland", "4th Brigade, Sherman's division: 48th, 70th and 72nd Ohio", "Col. Ralph P. Buckland", "infantry", 2107, {}),
    ("a_sher", "union", "Sherman's guns", "Sherman's batteries: Barrett's (Taylor's) B/1st Illinois and Waterhouse's E/1st Illinois", "Brig. Gen. William T. Sherman (wounded)", "artillery", 771, dict(guns=4)),
    ("powell", "union", "Powell", "Powell's patrol: three companies of the 25th Missouri and two of the 12th Michigan, out of Peabody's brigade", "Maj. James E. Powell (mortally wounded in the afternoon)", "infantry", 250, dict(loose=True)),
    ("peabody", "union", "Peabody", "1st Brigade, Prentiss's division: 21st and 25th Missouri, 16th Wisconsin, 12th Michigan", "Col. Everett Peabody (killed)", "infantry", 2540, {}),
    ("miller", "union", "Miller", "2nd Brigade, Prentiss's division: 18th Missouri, 61st Illinois and, on the field, the 18th Wisconsin", "Col. Madison Miller (captured)", "infantry", 2509, {}),
    ("prentiss", "union", "Prentiss", "Prentiss's line on the Sunken Road: the 23rd Missouri, up from the landing about half past nine, and the men of Peabody's and Miller's brigades who rallied, 'about 1,000 men' by Reed", "Brig. Gen. Benjamin M. Prentiss (captured)", "infantry", 1000, {}),
    ("a_pren", "union", "Prentiss's guns", "Prentiss's batteries: Hickenlooper's 5th Ohio, six guns, and Munch's 1st Minnesota", "Brig. Gen. Benjamin M. Prentiss", "artillery", 250, dict(guns=4)),
    ("a_siege", "union", "siege guns", "The siege guns at the centre of Grant's last line: Madison's B/2nd Illinois and Silfversparre's H/1st Illinois, four 20-pounder Parrotts", "Col. Joseph D. Webster, Grant's chief of staff", "artillery", 150, dict(guns=4)),
    ("a_reserve", "union", "Webster's batteries", "The unassigned batteries at the landing: Margraf's 8th Ohio, Bouton's I/1st Illinois and Powell's F/2nd Illinois", "Col. Joseph D. Webster", "artillery", 300, dict(guns=6)),
    # Army of the Ohio, Buell
    ("ammen", "union", "Ammen", "10th Brigade, Nelson's division: 6th and 24th Ohio, 36th Indiana", "Col. Jacob Ammen", "infantry", 1876, {}),
    ("hazen", "union", "Hazen", "19th Brigade, Nelson's division: 6th Kentucky, 9th Indiana, 41st Ohio", "Col. William B. Hazen", "infantry", 1761, {}),
    ("bruce", "union", "Bruce", "22nd Brigade, Nelson's division: 1st, 2nd and 20th Kentucky", "Col. Sanders D. Bruce", "infantry", 1898, {}),
    ("boyle", "union", "Boyle", "11th Brigade, Crittenden's division: 19th and 59th Ohio, 9th and 13th Kentucky", "Brig. Gen. Jeremiah T. Boyle", "infantry", 2179, {}),
    ("ws_smith", "union", "W. S. Smith", "14th Brigade, Crittenden's division: 13th Ohio, 11th and 26th Kentucky, with the 14th Wisconsin attached", "Col. William Sooy Smith", "infantry", 1900, {}),
    ("a_mend", "union", "Mendenhall", "Mendenhall's H and M, 4th U.S. Artillery, of Crittenden's division, lent to Nelson on the 7th", "Capt. John Mendenhall", "artillery", 164, dict(guns=4)),
    ("a_bart", "union", "Bartlett", "Bartlett's G/1st Ohio Artillery, of Crittenden's division", "Capt. Joseph Bartlett", "artillery", 82, dict(guns=2)),
    ("rousseau", "union", "Rousseau", "4th Brigade, McCook's division: 1st battalions of the 15th, 16th and 19th U.S.; 1st Ohio, 6th Indiana, 5th Kentucky; the 15th Michigan attached", "Brig. Gen. Lovell H. Rousseau", "infantry", 3207, {}),
    ("kirk", "union", "Kirk", "5th Brigade, McCook's division: 77th Pennsylvania, 29th and 30th Indiana, 34th Illinois", "Col. Edward N. Kirk (wounded)", "infantry", 2721, {}),
    ("gibson_u", "union", "W. H. Gibson", "6th Brigade, McCook's division: 15th and 49th Ohio, 32nd and 39th Indiana", "Col. William H. Gibson", "infantry", 3074, {}),
    ("a_terr", "union", "Terrill", "Terrill's H/5th U.S. Artillery, of McCook's division, lent to Nelson", "Capt. William R. Terrill", "artillery", 116, dict(guns=2)),
    ("wagner", "union", "Wagner", "21st Brigade, Wood's division: 15th, 40th and 57th Indiana, 24th Kentucky", "Col. George D. Wagner", "infantry", 1723, {}),
    # the gunboats, drawn as batteries on the water
    ("tyler", "union", "Tyler", "USS Tyler, timber-clad side-wheel gunboat", "Lt. William Gwin", "artillery", 100, dict(guns=3)),
    ("lexington", "union", "Lexington", "USS Lexington, timber-clad side-wheel gunboat", "Lt. James W. Shirk", "artillery", 100, dict(guns=3)),
    # Army of the Mississippi, Johnston, then Beauregard
    ("russell", "confederate", "Russell", "1st Brigade, Clark's division, Polk's corps: 11th Louisiana, 12th, 13th and 22nd Tennessee", "Col. Robert M. Russell", "infantry", 2490, {}),
    ("stewart", "confederate", "Stewart", "2nd Brigade, Clark's division, Polk's corps: 13th Arkansas, 4th, 5th and 33rd Tennessee", "Brig. Gen. Alexander P. Stewart", "infantry", 2490, {}),
    ("johnson", "confederate", "B. R. Johnson", "1st Brigade, Cheatham's division, Polk's corps: Blythe's Mississippi, 2nd, 15th and 154th Tennessee", "Brig. Gen. Bushrod R. Johnson (wounded), Col. Preston Smith", "infantry", 1650, {}),
    ("stephens", "confederate", "Stephens", "2nd Brigade, Cheatham's division, Polk's corps: 7th Kentucky, 1st Tennessee battalion, 6th and 9th Tennessee", "Col. William H. Stephens, Col. George Maney", "infantry", 1380, {}),
    ("ca_polk", "confederate", "Polk's guns", "Polk's corps batteries: Bankhead's, Stanford's, Polk's and Smith's", "Maj. Gen. Leonidas Polk", "artillery", 320, dict(guns=6)),
    ("gibson_r", "confederate", "R. L. Gibson", "1st Brigade, Ruggles's division, Bragg's corps: 1st Arkansas, 4th, 13th and 19th Louisiana", "Col. Randall L. Gibson", "infantry", 2450, {}),
    ("anderson", "confederate", "Anderson", "2nd Brigade, Ruggles's division, Bragg's corps: 1st Florida battalion, 17th and 20th Louisiana, 9th Texas, Confederate Guards Response battalion", "Brig. Gen. J. Patton Anderson", "infantry", 2450, {}),
    ("pond", "confederate", "Pond", "3rd Brigade, Ruggles's division, Bragg's corps: 16th and 18th Louisiana, Crescent Regiment, Orleans Guard battalion, 38th Tennessee", "Col. Preston Pond Jr.", "infantry", 2770, {}),
    ("gladden", "confederate", "Gladden", "1st Brigade, Withers's division, Bragg's corps, lent to Hardee's line: 21st, 22nd, 25th and 26th Alabama, 1st Louisiana", "Brig. Gen. Adley H. Gladden (mortally wounded), Col. Daniel W. Adams (wounded), Col. Zach C. Deas (wounded)", "infantry", 2780, {}),
    ("chalmers", "confederate", "Chalmers", "2nd Brigade, Withers's division, Bragg's corps: 5th, 7th, 9th and 10th Mississippi, 52nd Tennessee", "Brig. Gen. James R. Chalmers", "infantry", 2780, {}),
    ("jackson", "confederate", "Jackson", "3rd Brigade, Withers's division, Bragg's corps: 17th, 18th and 19th Alabama, 2nd Texas; on the 7th Col. Moore's makeshift brigade", "Brig. Gen. John K. Jackson", "infantry", 2220, {}),
    ("ca_gage", "confederate", "Gage", "Gage's battery, with Chalmers", "Capt. Charles P. Gage", "artillery", 80, dict(guns=2)),
    ("ca_bragg", "confederate", "Bragg's guns", "Bragg's corps batteries: the 5th Company, Washington Artillery, Ketchum's, Robertson's and Girardey's", "Maj. Gen. Braxton Bragg", "artillery", 320, dict(guns=6)),
    ("shaver", "confederate", "Shaver", "1st Brigade, Hardee's corps (Hindman's): 2nd, 6th and 7th Arkansas, 3rd Confederate", "Col. R. G. Shaver, for Brig. Gen. Thomas C. Hindman", "infantry", 2360, {}),
    ("cleburne", "confederate", "Cleburne", "2nd Brigade, Hardee's corps: 15th Arkansas, 6th Mississippi, 2nd (Bate's), 5th (35th), 23rd and 24th Tennessee", "Brig. Gen. Patrick R. Cleburne", "infantry", 2789, {}),
    ("wood", "confederate", "Wood", "3rd Brigade, Hardee's corps: 16th Alabama, 8th Arkansas, 9th Arkansas battalion, 27th, 44th and 55th Tennessee", "Brig. Gen. Sterling A. M. Wood", "infantry", 2208, {}),
    ("hardcastle", "confederate", "Hardcastle", "3rd Mississippi battalion, Wood's skirmishers in front of Fraley Field", "Maj. Aaron B. Hardcastle", "infantry", 300, dict(loose=True)),
    ("ca_hardee", "confederate", "Hardee's guns", "Hardee's corps batteries: Swett's, Miller's, Harper's, and Shoup's battalion (Trigg's, Calvert's, Hubbard's)", "Maj. Gen. William J. Hardee (wounded)", "artillery", 480, dict(guns=8)),
    ("trabue", "confederate", "Trabue", "1st Brigade, Breckinridge's Reserve Corps: 3rd, 4th, 5th and 6th Kentucky, 4th Alabama battalion, 31st Alabama, Crew's Tennessee battalion", "Col. Robert P. Trabue", "infantry", 2691, {}),
    ("bowen", "confederate", "Bowen", "2nd Brigade, Breckinridge's Reserve Corps: 9th and 10th Arkansas, 2nd Confederate, 1st Missouri", "Brig. Gen. John S. Bowen (wounded), Col. John D. Martin", "infantry", 1744, {}),
    ("statham", "confederate", "Statham", "3rd Brigade, Breckinridge's Reserve Corps: 15th and 22nd Mississippi, 19th, 20th, 28th and 45th Tennessee", "Col. W. S. Statham", "infantry", 3079, {}),
    ("ca_breck", "confederate", "Breckinridge's guns", "Breckinridge's batteries: Cobb's, Byrne's, Hudson's and Rutledge's", "Brig. Gen. John C. Breckinridge", "artillery", 320, dict(guns=6)),
    ("ca_rug1", "confederate", "Ruggles's guns", "Ruggles's gun line on the west side of Duncan Field, the north half: the corps batteries massed", "Brig. Gen. Daniel Ruggles", "artillery", 520, dict(guns=8)),
    ("ca_rug2", "confederate", "Ruggles's guns", "Ruggles's gun line on the west side of Duncan Field, the south half", "Brig. Gen. Daniel Ruggles", "artillery", 520, dict(guns=8)),
    ("wharton", "confederate", "Wharton", "8th Texas Cavalry (Terry's Texas Rangers), on the left", "Col. John A. Wharton", "cavalry", 1000, {}),
    ("forrest", "confederate", "Forrest", "Forrest's Tennessee cavalry regiment, at the Lick Creek fords", "Col. Nathan Bedford Forrest", "cavalry", 1000, {}),
    ("clanton", "confederate", "Clanton", "1st Alabama Cavalry, on the right front", "Col. James H. Clanton", "cavalry", 800, {}),
]
BASE = {row[0]: row for row in OOB}
assert len(BASE) == len(OOB), "a duplicate unit id"
SHIPS = {"tyler", "lexington"}

# ---- movement ----
KEYS = {}
def K(t, p, **kw): return dict(t=t, x=round(p[0]), y=round(p[1]), **kw)
def carried(id, f): return next((k[f] for k in reversed(KEYS.get(id, [])) if f in k), None)
def keys(id, ks):  # every leg starts where the unit stands, unless it is coming out of hiding
    have = KEYS.setdefault(id, [])
    if have and ks:
        a, b = have[-1], ks[0]
        assert sec(b["t"]) >= sec(a["t"]), (id, a["t"], b["t"], "a key before the last one: the unit is still on its way")
        assert carried(id, "state") == "hidden" or (a["x"], a["y"]) == (b["x"], b["y"]), (id, a["t"], b["t"], "a leg must start where the unit stands")
        if a["t"] == b["t"]: a.update({k: v for k, v in b.items() if k != "t"}); ks = ks[1:]
    have += ks
def last(id): k = KEYS[id][-1]; return (k["x"], k["y"])
def heading(a, b): return round(math.degrees(math.atan2(b[0] - a[0], b[1] - a[1])) % 360)
def hold_until(id, t0):  # stand until the minute before t0, then turn and go
    if sec(t0) - sec(KEYS[id][-1]["t"]) > 120: keys(id, [K(plus(t0, -1), last(id))])
def at(id, t, **kw): hold_until(id, t); keys(id, [K(t, last(id), **kw)])  # a change in place
def hide(id, t): at(id, t, state="hidden")
def appear(id, t, p, h, state="column", **kw):
    if KEYS[id][-1]["t"] != t and sec(t) - sec(KEYS[id][-1]["t"]) > 60: keys(id, [K(plus(t, -1), last(id))])
    keys(id, [K(t, p, h=h, state=state, **kw)])
def dense(pts, step=600):  # no straight leg longer than `step`
    out = [pts[0]]
    for a, b in zip(pts, pts[1:]):
        n = max(1, math.ceil(math.dist(a, b) / step))
        out += [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(1, n + 1)]
    return [p for i, p in enumerate(out) if i == 0 or math.dist(p, out[i - 1]) > 5]
def go(id, t0, t1, pts, h=None, state="line", moving="column"):  # from where it stands along pts, arriving at t1
    hold_until(id, t0)
    pts = dense([last(id)] + list(pts)); d = [0]
    if len(pts) == 1: return at(id, t1, state=state, **({"h": h} if h is not None else {}))
    for a, b in zip(pts, pts[1:]): d.append(d[-1] + math.dist(a, b))
    ks = [K(fmt(sec(t0) + (sec(t1) - sec(t0)) * d[i] / d[-1]), p, h=heading(p, pts[i + 1]) if i + 1 < len(pts) else heading(pts[i - 1], p)) for i, p in enumerate(pts)]
    ks[0]["state"] = moving; ks[-1]["state"] = state
    if h is not None: ks[-1]["h"] = h
    keys(id, ks)
def walk(id, t0, pts, h=None, state="line", moving="column", kmh=3.0):  # go() at a pace; returns the arrival time
    L = sum(math.dist(a, b) for a, b in zip([last(id)] + list(pts), pts))
    t1 = fmt(sec(t0) + max(120, L / (kmh / 3.6))); go(id, t0, t1, pts, h=h, state=state, moving=moving); return t1
def fire(id, t0, t1, state="line", **kw): at(id, t0, state="firing", **kw); at(id, t1, state=state)
def charge(id, t0, t1, p, h=None, state="firing"): go(id, t0, t1, [p], h=h, state=state, moving="charge")
def fall_back(id, t0, t1, pts, h=None, state="line"): go(id, t0, t1, pts, h=h, state=state, moving="retreat")
def rout(id, t0, t1, pts, h=None, state="line"): go(id, t0, t1, pts, h=h, state=state, moving="rout")
LOSS = {}  # id: [(t0, t1, men)], losses falling evenly over each span; a span that starts hidden leaves no markers
RESET = {}  # id: [(t, men)], a strength set outright (stragglers, men who rallied) at a key where the unit comes back into sight
def lose(id, t0, t1, n): LOSS.setdefault(id, []).append((t0, t1, n))
def reset(id, t, n): RESET.setdefault(id, []).append((t, n))

# ---- 04:30 on 6 April: where everyone stands [note 3.1] ----
H_CS = 25  # the Confederate lines face north-north-east
START_AT = {
    # Union camps, facing south
    "mcdowell": ((-1900, 250), 200), "buckland": ((-1450, -150), 190), "hildebrand": ((-880, -480), 190), "a_sher": ((-900, -200), 190),
    "raith": ((-600, 150), 190), "marsh": ((-455, 557), 190), "hare": ((-300, 1650), 190), "a_mcc": ((-350, 720), 190),
    "veatch": (P['veatch_hq'], 200), "williams": ((850, 750), 200), "lauman": ((1434, 678), 200), "a_hurl": ((1050, 900), 200),
    "tuttle": (P['tuttle_hq'], 200), "sweeny": (P['sweeny_hq'], 200), "mcarthur": (P['mcarthur_hq'], 200), "a_whlw": ((1450, 1800), 200),
    "peabody": (P['peabody_hq'], 200), "miller": ((450, -1100), 200), "a_pren": ((300, -950), 200), "stuart": (P['stuart_hq'], 180),
    "a_siege": (P['siege_guns'], 200), "a_reserve": ((2030, 1660), 200), "tyler": ((2400, 1570), 0),
    "powell": ((-950, -1330), 235),
    # the Confederate lines of 5 April, about here
    "cleburne": ((-2320, -1690), H_CS), "wood": ((-1640, -2020), H_CS), "shaver": ((-1010, -2330), H_CS), "gladden": ((-420, -2620), H_CS),
    "hardcastle": ((-1520, -1640), 60), "ca_hardee": ((-1250, -2250), H_CS),
    "pond": ((-2650, -2340), H_CS), "anderson": ((-1970, -2670), H_CS), "gibson_r": ((-1340, -2980), H_CS), "jackson": ((-750, -3270), H_CS),
    "chalmers": ((-150, -3380), H_CS), "ca_gage": ((-200, -3420), H_CS), "ca_bragg": ((-1650, -2950), H_CS),
    "wharton": ((-2900, -1900), H_CS), "forrest": ((1800, -2100), 0), "clanton": ((300, -3000), H_CS),
}
for id in BASE:
    if id in START_AT: p, h = START_AT[id]; KEYS[id] = [K(START, p, h=h, state="line")]
    else: KEYS[id] = [K(START, (0, 0), h=0, state="hidden")]  # off the map: Polk, Breckinridge, Lew Wallace, Buell

# ==== MOVEMENTS ====

# ---- strengths: each unit's losses fall evenly over their span ----
def pose(id, t):
    ks = KEYS[id]; a = max((k for k in ks if sec(k["t"]) <= sec(t)), key=lambda k: sec(k["t"])); b = next((k for k in ks if sec(k["t"]) > sec(t)), None)
    if b is None: return (a["x"], a["y"])
    f = (sec(t) - sec(a["t"])) / (sec(b["t"]) - sec(a["t"])); return (a["x"] + f * (b["x"] - a["x"]), a["y"] + f * (b["y"] - a["y"]))
def state_at(id, t): return next((k["state"] for k in reversed(KEYS[id]) if sec(k["t"]) <= sec(t) and "state" in k), None)
for id in KEYS: KEYS[id].sort(key=lambda k: sec(k["t"]))
for id in BASE:
    spans = sorted((s for s in LOSS.get(id, []) if s[2]), key=lambda s: sec(s[0])); sets = sorted(RESET.get(id, []), key=lambda s: sec(s[0]))
    for t, n in sets: assert not any(sec(a) < sec(t) < sec(b) for a, b, _ in spans), (id, t, "a strength set inside a span of losses")
    have = {k["t"] for k in KEYS[id]}
    for t in [s[0] for s in spans] + [s[1] for s in spans] + [s[0] for s in sets]:
        if t not in have: KEYS[id].append(K(t, pose(id, t))); have.add(t)
    KEYS[id].sort(key=lambda k: sec(k["t"]))
    for k in KEYS[id]:
        s, cur = sec(k["t"]), BASE[id][6]
        for e in sorted([(sec(a), 0, a, b, n) for a, b, n in spans] + [(sec(t), 1, t, t, n) for t, n in sets]):
            if e[0] > s: break
            if e[1]: cur = e[4]
            else: cur -= round(e[4] * min(1, (s - sec(e[2])) / max(1, sec(e[3]) - sec(e[2]))))
        assert cur >= 0, (id, k["t"], cur)
        k["strength"] = cur
def strength(id, t): return next((k["strength"] for k in reversed(KEYS[id]) if sec(k["t"]) <= sec(t)), BASE[id][6])
assert set(KEYS) == set(BASE), set(KEYS) ^ set(BASE)
BUSY = {"skirmish", "firing", "charge", "retreat", "rout"}
for id in KEYS: assert state_at(id, END) not in BUSY, (id, state_at(id, END), "a last key busy holds time-lapse to the end")

# ---- assemble and check ----
for id in KEYS:
    if sec(KEYS[id][-1]["t"]) < sec(END): KEYS[id].append(K(END, last(id), strength=KEYS[id][-1]["strength"]))
TOP = {"infantry": 6, "artillery": 6, "cavalry": 15}  # km/h, the fastest any leg may go: foot at the double, horse at the gallop
units = []
for id, side, short, name, commander, type, strength0, extra in OOB:
    ks, state, h = KEYS[id], None, None
    for a, b in zip(ks, ks[1:]):
        state, h = a.get("state", state), a.get("h", h)
        assert sec(b["t"]) > sec(a["t"]), (id, a["t"], b["t"])
        if state == "hidden": continue
        moved = (a["x"], a["y"]) != (b["x"], b["y"])
        assert not (moved and sec(b["t"]) - sec(a["t"]) > 3 * 3600), (id, a["t"], b["t"], "a march leg over three hours")
        kmh = math.dist((a["x"], a["y"]), (b["x"], b["y"])) / (sec(b["t"]) - sec(a["t"])) * 3.6
        assert kmh <= (15 if id in SHIPS else TOP[type]), (id, a["t"], b["t"], f"{kmh:.1f} km/h")
    state, wet = None, []
    for k in ks:
        state = k.get("state", state)
        if state != "hidden" and on_land((k["x"], k["y"])) == (id in SHIPS): wet.append((k["t"], k["x"], k["y"]))
    assert not wet, (id, wet, "a unit in the river, or a gunboat ashore")
    for st in {k["state"] for k in ks if "state" in k} - {"hidden", "column", "rout", "surrender"}:  # sim.js footprint's frontages
        F = (strength0 * 2.5 if st == "skirmish" else strength0 * 1.5 if extra.get("loose") else strength0 / extra.get("ranks", 2) * (1.0 if type == "cavalry" else 0.7))
        assert F <= 1500 or type == "artillery", (id, st, f"{F:.0f} m wide: wider than a brigade's front")
    units.append(dict(id=id, side=side, name=name, short=short, commander=commander, type=type, strength=strength0, keys=ks, **extra))

# ==== CHAPTERS ====
events = []

OUTCOME = None
SOURCES = []

battle = dict(
    id="shiloh", name="Shiloh", date="1862-04-06", dateText="6 and 7 April 1862",
    place="Pittsburg Landing, on the Tennessee River, Hardin County, Tennessee",
    origin=dict(lat=LAT0, lon=LON0), extent=2 * HALF_EXTENT, start=START, end=END, sunrise="05:40", sunset="18:25", speed=60, lapse=7200, menPerDot=20,
    water=WATER, terrainExaggeration=2, contourInterval=5, trees=dict(density=0.0004), fields=[[list(p) for p in f] for f in FIELDS], wind=dict(x=0.5, y=0.3),
    view=dict(x=0, y=0, width=2 * HALF_EXTENT),
    # Bachelder's convention, Union blue and Confederate red
    sides=dict(union=dict(name="Union (Grant, Buell)", color="#2c4f96", light="#6f8fca", dark="#16294f"),
               confederate=dict(name="Confederate (Johnston, Beauregard)", color="#b23a2e", light="#d77a6c", dark="#5c1a14")),
    tints=[dict(color="rgba(140,148,158,0.35)", **{"from": A("22:00"), "until": B("05:00")})],  # "rain began to fall, and it came down in torrents"
    features=features, units=units, events=events, **({"outcome": OUTCOME} if OUTCOME else {}), sources=SOURCES,
)
json.dump(battle, open(HERE + "battle.json", "w"), indent=1, ensure_ascii=False)
print(len(units), "units (", ", ".join(f"{sum(u['side'] == s for u in units)} {s}" for s in battle["sides"]), "),", len(events), "chapters,", len(features), "features,", len(FIELDS), "fields")
# Which units each chapter's frame holds at its moment, so a caption never names a unit the camera leaves out.
def where(u, t):
    ks = [k for k in u["keys"] if sec(k["t"]) <= sec(t)]
    if not ks or next((k["state"] for k in reversed(ks) if "state" in k), None) == "hidden": return None
    k = ks[-1]; nxt = [k2 for k2 in u["keys"] if sec(k2["t"]) > sec(t)]
    if nxt and (k["x"], k["y"]) != (nxt[0]["x"], nxt[0]["y"]):
        f = (sec(t) - sec(k["t"])) / (sec(nxt[0]["t"]) - sec(k["t"])); return (k["x"] + f * (nxt[0]["x"] - k["x"]), k["y"] + f * (nxt[0]["y"] - k["y"]))
    return (k["x"], k["y"])
for e in events:
    r = e["view"] / 2; inside_ = [u["id"] for u in units if (p := where(u, e["t"])) and abs(p[0] - e["at"][0]) <= r and abs(p[1] - e["at"][1]) <= r]
    print(f"{e['t']} {e['title']}: {' '.join(inside_)}")
