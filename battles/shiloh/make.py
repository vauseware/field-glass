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
# the road by the church and the Western Corinth Road to Fraley Field; south of that it is drawn straight to the forks
# and on to the south edge, where Polk and Breckinridge come on and the army goes off [note 3.1, 3.7].
R_PL = way("roads", 19500606)[0]  # Pittsburg Landing Road, (1930, 1753) to the Hamburg and Savannah road (482, 2208)
R_CONF = way("roads", 19500469)[0]  # (-816, 311) to (1343, 1796)
CORINTH = chain([P['landing'], (2040, 1680)], R_PL[:5], R_CONF, *way("roads", 19491095), *way("roads", 965745295), *way("roads", 965745294),
               *way("roads", 19493189), [(-1277, -1557), (-1450, -2200), P['forks'], (-1950, -3480)])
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
    line("creek", "Dill Branch", DILL, at=[1600, 1140], rot=0), line("creek", "Shiloh Branch", SHILOH_BR, at=[-1950, -350], rot=20),
    line("creek", "Locust Grove Branch (traced from the ground)", LOCUST, at=[1200, LOCUST[len(LOCUST) // 2][1] - 90], rot=0),
    line("road", "Corinth road", CORINTH, at=[-1500, -2300], rot=70), line("road", "Eastern Corinth road", EAST_CORINTH, at=[-120, -2000], rot=70),
    line("road", "Hamburg and Purdy road", HAMBURG_PURDY, at=[-1900, 620], rot=20), line("road", "Hamburg and Savannah road (the River road)", HAMBURG_SAV, at=[1180, -480], rot=70),
    line("road", "Bark road", BARK, at=[-1000, -2700], rot=5), line("road", "the Sunken Road", SUNKEN, at=[700, 20], rot=38),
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
    label("the crossroads", P['crossroads'], dy=-60, dx=-150), label("the Hornets' Nest", P['hornets_nest'], dy=40, dx=110),
    label("Peach Orchard", P['peach_orchard'], dy=-60), label("Bloody Pond", P['bloody_pond'], dy=-55, dx=40),
    label("Hell's Hollow (about here)", P['hells_hollow'], dy=60, dx=-150), label("W. Manse George cabin", P['george_cabin'], dy=45, dx=-80),
    label("Johnston dies", P['johnston_fell'], dy=-20, dx=150, **{"from": A("14:30")}),
    label("W. H. L. Wallace falls", P['whlw_fell'], dy=55, dx=-40, **{"from": A("16:30")}),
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
    ("powell", "union", "Powell", "Powell's patrol: three companies of the 25th Missouri and two of the 12th Michigan, out of Peabody's brigade", "Maj. Powell (mortally wounded in the afternoon)", "infantry", 250, dict(loose=True)),
    ("peabody", "union", "Peabody", "1st Brigade, Prentiss's division: 21st and 25th Missouri, 16th Wisconsin, 12th Michigan", "Col. Everett Peabody (killed)", "infantry", 2540, {}),
    ("miller", "union", "Miller", "2nd Brigade, Prentiss's division: 18th Missouri, 61st Illinois and, on the field, the 18th Wisconsin", "Col. Madison Miller (captured)", "infantry", 2509, {}),
    ("prentiss", "union", "Prentiss", "Prentiss's line on the Sunken Road: the men of Peabody's and Miller's brigades who rallied, and the 23rd Missouri, which joined them about half past nine, about 1,000 men", "Brig. Gen. Benjamin M. Prentiss (captured)", "infantry", 1000, {}),
    ("a_pren", "union", "Prentiss's guns", "Prentiss's batteries: Hickenlooper's 5th Ohio, six guns, and Munch's 1st Minnesota", "Brig. Gen. Benjamin M. Prentiss", "artillery", 250, dict(guns=4)),
    ("a_siege", "union", "siege guns", "The siege guns at the centre of Grant's last line: Madison's B/2nd Illinois and Silfversparre's H/1st Illinois, four 20-pounder Parrotts", "Webster", "artillery", 150, dict(guns=4)),
    ("a_reserve", "union", "Webster's batteries", "The unassigned batteries at the landing: Margraf's 8th Ohio, Bouton's I/1st Illinois and Powell's F/2nd Illinois", "Webster", "artillery", 300, dict(guns=6)),
    # Army of the Ohio, Buell
    ("ammen", "union", "Ammen", "10th Brigade, Nelson's division: 6th and 24th Ohio, 36th Indiana", "Col. Jacob Ammen", "infantry", 1876, {}),
    ("hazen", "union", "Hazen", "19th Brigade, Nelson's division: 6th Kentucky, 9th Indiana, 41st Ohio", "Col. William B. Hazen", "infantry", 1761, {}),
    ("bruce", "union", "Bruce", "22nd Brigade, Nelson's division: 1st, 2nd and 20th Kentucky", "Col. Sanders D. Bruce", "infantry", 1898, {}),
    ("boyle", "union", "Boyle", "11th Brigade, Crittenden's division: 19th and 59th Ohio, 9th and 13th Kentucky", "Brig. Gen. Jeremiah T. Boyle", "infantry", 2179, {}),
    ("ws_smith", "union", "W. S. Smith", "14th Brigade, Crittenden's division: 13th Ohio, 11th and 26th Kentucky, with the 14th Wisconsin attached", "Col. William Sooy Smith", "infantry", 1900, {}),
    ("a_mend", "union", "Mendenhall", "Mendenhall's H and M, 4th U.S. Artillery, of Crittenden's division, lent to Nelson on the 7th", "Mendenhall", "artillery", 164, dict(guns=4)),
    ("a_bart", "union", "Bartlett", "Bartlett's G/1st Ohio Artillery, of Crittenden's division", "Bartlett", "artillery", 82, dict(guns=2)),
    ("rousseau", "union", "Rousseau", "4th Brigade, McCook's division: 1st battalions of the 15th, 16th and 19th U.S.; 1st Ohio, 6th Indiana, 5th Kentucky; the 15th Michigan attached", "Brig. Gen. Lovell H. Rousseau", "infantry", 3207, {}),
    ("kirk", "union", "Kirk", "5th Brigade, McCook's division: 77th Pennsylvania, 29th and 30th Indiana, 34th Illinois", "Col. Edward N. Kirk (wounded)", "infantry", 2721, {}),
    ("gibson_u", "union", "W. H. Gibson", "6th Brigade, McCook's division: 15th and 49th Ohio, 32nd and 39th Indiana", "Col. William H. Gibson", "infantry", 3074, {}),
    ("a_terr", "union", "Terrill", "Terrill's H/5th U.S. Artillery, of McCook's division, lent to Nelson", "Terrill", "artillery", 116, dict(guns=2)),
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
    ("ca_gage", "confederate", "Gage", "Gage's battery, with Chalmers", "Gage", "artillery", 80, dict(guns=2)),
    ("ca_bragg", "confederate", "Bragg's guns", "Bragg's corps batteries: the 5th Company, Washington Artillery, Ketchum's, Robertson's and Girardey's", "Maj. Gen. Braxton Bragg", "artillery", 320, dict(guns=6)),
    ("shaver", "confederate", "Shaver", "1st Brigade, Hardee's corps (Hindman's): 2nd, 6th and 7th Arkansas, 3rd Confederate", "Col. R. G. Shaver, for Brig. Gen. Thomas C. Hindman", "infantry", 2360, {}),
    ("cleburne", "confederate", "Cleburne", "2nd Brigade, Hardee's corps: 15th Arkansas, 6th Mississippi, 2nd (Bate's), 5th (35th), 23rd and 24th Tennessee", "Brig. Gen. Patrick R. Cleburne", "infantry", 2789, {}),
    ("wood", "confederate", "Wood", "3rd Brigade, Hardee's corps: 16th Alabama, 8th Arkansas, 9th Arkansas battalion, 27th, 44th and 55th Tennessee", "Brig. Gen. Sterling A. M. Wood", "infantry", 2208, {}),
    ("hardcastle", "confederate", "Hardcastle", "3rd Mississippi battalion, Wood's skirmishers in front of Fraley Field", "Hardcastle", "infantry", 300, dict(loose=True)),
    ("ca_hardee", "confederate", "Hardee's guns", "Hardee's corps batteries: Swett's, Miller's, Harper's, and Shoup's battalion (Trigg's, Calvert's, Hubbard's)", "Maj. Gen. William J. Hardee (wounded)", "artillery", 480, dict(guns=8)),
    ("trabue", "confederate", "Trabue", "1st Brigade, Breckinridge's Reserve Corps: 3rd, 4th, 5th and 6th Kentucky, 4th Alabama battalion, 31st Alabama, Crew's Tennessee battalion", "Col. Robert P. Trabue", "infantry", 2691, {}),
    ("bowen", "confederate", "Bowen", "2nd Brigade, Breckinridge's Reserve Corps: 9th and 10th Arkansas, 2nd Confederate, 1st Missouri", "Brig. Gen. John S. Bowen (wounded), Col. John D. Martin", "infantry", 1744, {}),
    ("statham", "confederate", "Statham", "3rd Brigade, Breckinridge's Reserve Corps: 15th and 22nd Mississippi, 19th, 20th, 28th and 45th Tennessee", "Col. W. S. Statham", "infantry", 3079, {}),
    ("ca_breck", "confederate", "Breckinridge's guns", "Breckinridge's batteries: Cobb's, Byrne's, Hudson's and Rutledge's", "Brig. Gen. John C. Breckinridge", "artillery", 320, dict(guns=6)),
    ("ca_rug1", "confederate", "Ruggles's guns", "Ruggles's gun line on the west side of Duncan Field, the north half: the corps batteries massed", "Brig. Gen. Daniel Ruggles", "artillery", 520, dict(guns=8)),
    ("ca_rug2", "confederate", "Ruggles's guns", "Ruggles's gun line on the west side of Duncan Field, the south half", "Brig. Gen. Daniel Ruggles", "artillery", 520, dict(guns=8)),
    ("wharton", "confederate", "Wharton", "Wharton's 8th Texas (Texas Rangers), on the left", "Wharton", "cavalry", 1000, {}),
    ("forrest", "confederate", "Forrest", "Forrest's Tennessee cavalry regiment, at the Lick Creek fords", "Forrest", "cavalry", 1000, {}),
    ("clanton", "confederate", "Clanton", "Clanton's 1st Alabama, on the right front", "Clanton", "cavalry", 800, {}),
]
for row in OOB:  # a brigade fought in two lines of regiments, each two deep: drawn four deep, so the crowded plateau reads
    if row[5] == "infantry" and not row[7].get("loose"): row[7].setdefault("ranks", 4)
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
# Places the note gives only as metres (3.1 to 3.7) are kept as metres; they are the note's [DERIVED] placements.
def along(line, a, b):  # the stretch of a road between the points on it nearest a and b
    def proj(p):
        best = None
        for i, (u, v) in enumerate(zip(line, line[1:])):
            dx, dy = v[0] - u[0], v[1] - u[1]; f = max(0, min(1, ((p[0] - u[0]) * dx + (p[1] - u[1]) * dy) / (dx * dx + dy * dy or 1)))
            q = (u[0] + f * dx, u[1] + f * dy)
            if best is None or math.dist(p, q) < best[0]: best = (math.dist(p, q), i + f, q)
        return best[1], best[2]
    (sa, qa), (sb, qb) = proj(a), proj(b)
    mid = [line[i] for i in range(math.floor(min(sa, sb)) + 1, math.ceil(max(sa, sb)))]
    return [qa] + (mid if sa <= sb else mid[::-1]) + [qb]
EDGE_S = (-1950, -3480)  # where the Corinth road leaves the map for Corinth [note 3.1]
EDGE_SE = (-420, -3480)  # south of the Bark road at the Gladden road
NORTH_IN = P['lw_entry']  # Lew Wallace's road at the Snake Creek bottom, about here
LANDING_UP = (2150, 1600)  # where Buell's men come up from the boats [note 6.3]
UP_CORINTH = along(CORINTH, EDGE_S, (-1239, -1371))  # the Corinth road from the south edge to the woods south of Rhea Field
CORINTH_TO_CHURCH = along(CORINTH, EDGE_S, P['church'])
BARK_EAST = along(BARK, P['forks'], P['bark_x_gladden'])
GLADDEN_N = along(EAST_CORINTH, P['bark_x_gladden'], (121, -1237))
def enter(id, t, path, kmh=3.5, h=None, state="line"):  # come on at the first point of path, in column, and march along it
    appear(id, t, path[0], heading(path[0], path[1]))
    return walk(id, plus(t, 1), path[1:], h=h, state=state, kmh=kmh)

# ---- 6 April, first light: Fraley Field [note 3.2] ----
# Powell's five companies left Peabody's camp at 3 by the Reconnoitering road; at 4:55 they are fired on part way
# across Fraley Field by Hardcastle's battalion and trade fire for an hour from the east side of the field.
KEYS["powell"][0]["state"] = "column"
go("powell", A("04:31"), A("04:55"), [(-1330, -1525)], h=245, state="skirmish")
at("hardcastle", A("04:55"), state="skirmish")
at("powell", A("06:30"), state="line"); fall_back("powell", A("06:31"), A("07:05"), [(-700, -1250)], h=215, state="skirmish")
go("powell", A("07:06"), A("07:25"), [(-470, -1170)], h=215); hide("powell", A("07:30"))  # back in Peabody's line on the ridge
hide("hardcastle", A("06:40"))  # Wood's line passes through its skirmishers

# ---- 06:30: the lines step off [note 3.2]; Hardee's four brigades in front, Bragg's five 730 m behind ----
# Cleburne on the left comes against Sherman's camps across Shiloh Branch; his brigade splits on the stream, and the
# 6th Mississippi and 23rd Tennessee go into Rhea Field three times against the 53rd Ohio and Waterhouse's battery.
go("cleburne", A("06:30"), A("07:15"), [(-1750, -1300), (-1350, -1000)], h=40, state="firing", moving="line")
for t0 in ("08:08", "08:20", "08:32"):
    charge("cleburne", A(t0), plus(A(t0), 6), (-1150, -820), h=40)
    fall_back("cleburne", plus(A(t0), 7), plus(A(t0), 11), [(-1350, -1000)], h=40, state="firing")
charge("cleburne", A("09:30"), A("09:55"), (-1050, -480), h=30)
go("cleburne", A("10:00"), A("10:30"), [(-1150, -200)], h=20, state="line")
charge("cleburne", A("11:00"), A("11:15"), (-1150, 230), h=10); at("cleburne", A("11:30"), state="line")
lose("cleburne", A("07:15"), A("10:00"), 500); lose("cleburne", A("11:00"), A("11:30"), 200)
go("cleburne", A("13:45"), A("14:30"), [(-750, 850)], h=30); at("cleburne", A("14:31"), state="line")
# Wood, with Shaver, against Peabody's ridge; at 9 the camps; at 11 Wood breaks Marsh and takes Burrows's battery
go("wood", A("06:30"), A("07:30"), [(-1200, -1700), (-820, -1440)], h=40, state="firing", moving="line")
charge("wood", A("08:30"), A("08:45"), (-560, -1130), h=40); charge("wood", A("09:00"), A("09:12"), (-420, -860), h=30, state="line")
go("wood", A("09:30"), A("10:30"), [(-350, -250)], h=0)
charge("wood", A("11:00"), A("11:12"), (-470, 240), h=350); at("wood", A("11:20"), state="line")
go("wood", A("11:25"), A("11:45"), [(-60, 160)], h=70, state="firing"); at("wood", A("12:15"), state="line")
lose("wood", A("07:30"), A("09:12"), 300); lose("wood", A("11:00"), A("12:00"), 160)
# Shaver fires on Moore's 21st Missouri from the west side of Seay Field, then attacks Peabody's ridge; Hardee orders a
# charge, Peabody is shot dead, and at 9 the camps go. At 11 Shaver breaks Hare; at half past eleven he leads about
# 3,500 men at the Sunken Road between the two Corinth roads and stalls at the edge of the field.
go("shaver", A("06:30"), A("06:50"), [(-1260, -1810)], h=60, state="firing", moving="line"); at("shaver", A("07:15"), state="line")
go("shaver", A("07:35"), A("07:45"), [(-700, -1460)], h=30, state="firing", moving="line")
charge("shaver", A("08:30"), A("08:45"), (-520, -1220), h=30); charge("shaver", A("09:00"), A("09:15"), (-300, -930), h=20, state="line")
go("shaver", A("09:30"), A("10:30"), [(-200, -250)], h=0)
charge("shaver", A("11:00"), A("11:10"), (-230, 160), h=0); at("shaver", A("11:15"), state="line")
go("shaver", A("11:16"), A("11:28"), [(90, 90)], h=60)
charge("shaver", A("11:30"), A("11:40"), (290, 140), h=50); fall_back("shaver", A("11:45"), A("12:00"), [(90, 90)], h=50)
lose("shaver", A("06:50"), A("09:15"), 300); lose("shaver", A("11:00"), A("12:00"), 120)
# Gladden comes up the Gladden road to Spain Field at 8 and falls into disorder in the swampy ground under Miller's fire;
# about half past eight a shell takes Gladden's arm and Adams takes the brigade. At 9 Prentiss's camps are lost.
go("gladden", A("06:30"), A("08:00"), [(-300, -2300), (190, -1720)], h=15, state="firing", moving="line")
charge("gladden", A("09:00"), A("09:15"), (420, -1150), h=15, state="line")
go("gladden", A("09:30"), A("10:00"), [(800, -820)], h=15, state="firing"); at("gladden", A("10:30"), state="line")
lose("gladden", A("08:00"), A("09:15"), 380); lose("gladden", A("10:00"), A("10:30"), 60)
# Bragg's line follows: Pond on the left toward Owl Creek, Anderson up the Corinth road, Gibson, Jackson, Chalmers
go("pond", A("06:30"), A("08:30"), [(-2400, -1000)], h=20, moving="line")
go("pond", A("09:30"), A("10:30"), [(-2150, -150)], h=30)
go("anderson", A("06:30"), A("08:15"), [(-1700, -1900), (-1300, -1150)], h=30, moving="line")
charge("anderson", A("08:30"), A("08:45"), (-1180, -700), h=20); at("anderson", A("09:25"), state="firing")
charge("anderson", A("09:30"), A("09:50"), (-1100, -380), h=20); go("anderson", A("10:00"), A("10:30"), [(-950, -150)], h=10)
charge("anderson", A("11:00"), A("11:15"), (-960, 110), h=10); at("anderson", A("11:30"), state="line")
lose("anderson", A("08:30"), A("10:00"), 160); lose("anderson", A("11:00"), A("11:30"), 60)
go("gibson_r", A("06:30"), A("09:00"), [(-900, -2200), (-250, -1550)], h=20, moving="line")
go("gibson_r", A("10:30"), A("11:30"), [(280, -260)], h=30)
go("jackson", A("06:30"), A("08:45"), [(-500, -2500), (-60, -1760)], h=15, moving="line")
go("chalmers", A("06:30"), A("08:30"), [(150, -2600), (540, -1720)], h=10, state="firing", moving="line")
charge("chalmers", A("09:00"), A("09:15"), (620, -1220), h=10, state="line")
lose("chalmers", A("08:30"), A("09:15"), 80)
go("jackson", A("09:00"), A("09:20"), [(300, -1300)], h=15)
# 9:30: told by Lockett that a Union "division" stands on the far left, Johnston sends Jackson and Chalmers round to the
# right, toward Lick Creek; they are formed with a battery by 10 and attack Stuart at 11 on the line from McCuller's
# Field to Larkin Bell Field. The 71st Ohio breaks at once; the 55th Illinois and 54th Ohio hold the ridge behind
# their camps until about 2.
BARK_RIGHT = along(BARK, (904, -2577), (1505, -2141))  # the stretch of the Bark road they march along, east toward Lick Creek
go("chalmers", A("09:30"), A("10:15"), BARK_RIGHT + [(2000, -1500)], h=0)
go("jackson", A("09:30"), A("10:15"), BARK_RIGHT + [(1450, -1420)], h=5)
charge("chalmers", A("11:16"), A("11:30"), (2000, -1220), h=0); go("chalmers", A("11:35"), A("11:55"), [(1950, -900)], h=350, state="firing")
charge("jackson", A("11:16"), A("11:30"), (1450, -1080), h=5); at("jackson", A("11:40"), state="line")
lose("chalmers", A("11:15"), A("14:30"), 140); lose("jackson", A("11:15"), A("11:40"), 80)
# Polk's corps comes up the Corinth road in column; its head passes Beauregard at the forks at 7:04. Russell goes
# through Rhea Field at a quarter to nine and Johnson after him, once Polk's battery has unlimbered there at 9.
enter("russell", A("06:51"), UP_CORINTH, kmh=3.6, h=20)
enter("stewart", A("07:00"), UP_CORINTH[:-1] + [(-1350, -1300)], kmh=3.6, h=20)
enter("johnson", A("07:08"), UP_CORINTH[:-1] + [(-1450, -1250)], kmh=3.6, h=20)
enter("stephens", A("07:15"), UP_CORINTH[:-1] + [(-1150, -1550)], kmh=3.0, h=25)  # Cheatham's reserve, behind Wood
enter("ca_polk", A("07:20"), UP_CORINTH[:-1] + [(-1200, -1250)], kmh=3.6, h=20)
go("russell", A("08:15"), A("08:44"), [(-1100, -1010)], h=20)
charge("russell", A("08:45"), A("09:00"), (-960, -760), h=20); at("russell", A("09:28"), state="firing")
charge("russell", A("09:30"), A("09:50"), (-960, -460), h=20)
go("russell", A("10:00"), A("10:20"), [(-800, -260)], h=330, state="firing")  # the 12th and 13th Tennessee swing round Hildebrand's left
charge("russell", A("11:00"), A("11:15"), (-790, 100), h=10); at("russell", A("11:30"), state="line")
lose("russell", A("08:45"), A("10:40"), 300); lose("russell", A("11:00"), A("11:30"), 70)
go("ca_polk", A("08:40"), A("09:00"), [(-980, -800)], h=20, state="firing"); at("ca_polk", A("10:00"), state="line")
go("ca_polk", A("10:30"), A("11:00"), [(-700, -60)], h=10, state="firing"); at("ca_polk", A("12:30"), state="line")
go("johnson", A("08:50"), A("09:10"), [(-1080, -950)], h=20)
charge("johnson", A("09:15"), A("09:30"), (-980, -650), h=20); at("johnson", A("10:00"), state="line")
go("johnson", A("10:00"), A("10:30"), [(-1020, -240)], h=10)
charge("johnson", A("11:00"), A("11:15"), (-1080, 60), h=10); at("johnson", A("11:30"), state="line")  # Johnson is wounded near the church about 11
lose("johnson", A("09:15"), A("10:00"), 300); lose("johnson", A("11:00"), A("11:30"), 120)
go("stewart", A("09:00"), A("09:40"), [(-700, -700)], h=20); go("stewart", A("10:30"), A("10:50"), [(-450, -260)], h=20)
charge("stewart", A("11:00"), A("11:10"), (-300, 20), h=20)  # the 4th Tennessee takes a gun of McAllister's battery in Review Field
go("stewart", A("11:30"), A("11:45"), [(-10, 40)], h=60, state="firing"); at("stewart", A("12:10"), state="line")
lose("stewart", A("11:00"), A("12:10"), 220)
# Cheatham sends Stephens across Duncan Field at the Sunken Road about half past ten; it gets half way and is driven back.
# It comes up behind Wood once Prentiss's camps are taken, to the west edge of the field.
go("stephens", A("09:30"), A("10:00"), [(-700, -700)], h=25); go("stephens", A("10:01"), A("10:28"), [(-350, -250), (-20, 180)], h=60)
charge("stephens", A("10:33"), A("10:41"), (150, 330), h=60); fall_back("stephens", A("10:42"), A("10:55"), [(-20, 180)], h=60)
lose("stephens", A("10:30"), A("11:00"), 120)
# Hardee's and Bragg's guns
go("ca_hardee", A("06:40"), A("07:40"), [(-760, -1380)], h=30, state="firing"); at("ca_hardee", A("09:00"), state="line")  # Swett's battery on Shaver's right
go("ca_hardee", A("09:30"), A("10:15"), [(-430, -330)], h=10, state="firing"); at("ca_hardee", A("11:15"), state="line")
go("ca_bragg", A("07:00"), A("09:00"), [(-900, -1600)], h=25); go("ca_bragg", A("09:30"), A("10:30"), [(-250, -650)], h=20, state="firing"); at("ca_bragg", A("12:00"), state="line")
go("ca_gage", A("06:30"), A("08:30"), [(150, -2650), (490, -1790)], h=10, state="firing")
go("ca_gage", A("09:30"), A("10:15"), BARK_RIGHT + [(1900, -1600)], h=0); at("ca_gage", A("11:15"), state="firing")
go("ca_gage", A("11:35"), A("11:55"), [(1880, -1000)], h=350, state="firing"); at("ca_gage", A("14:15"), state="line")
# the cavalry: Clanton on the right front, Forrest at the Lick Creek fords, Wharton on the left [note 3.1]
go("clanton", A("06:30"), A("07:30"), [(900, -2450)], h=20); go("clanton", A("09:40"), A("10:30"), [(2200, -1750)], h=0)
go("wharton", A("06:30"), A("08:00"), [(-2700, -800)], h=20); go("wharton", A("11:00"), A("12:00"), [(-2300, 400)], h=40)

# ---- the Union camps: Prentiss's division [note 3.2] ----
# Miller forms 300 yards in front of his camp on the south side of Spain Field at 6 (Reed). Peabody forms the 25th
# Missouri and 12th Michigan on a slight ridge south of his camps about half past seven, and is back on his camp line
# about 8. Both camps are lost at 9, and the two brigades stream north; about a thousand men rally with the 23rd
# Missouri on Hurlbut's right, on the Sunken Road. The rest go back to the landing.
go("miller", A("06:00"), A("06:30"), [(300, -1500)], h=200)
fire("miller", A("08:00"), A("09:00"))
rout("miller", A("09:01"), A("09:25"), [(560, -400)], h=20); hide("miller", A("09:30"))
lose("miller", A("08:00"), A("09:00"), 200); lose("miller", A("09:00"), A("09:25"), 250)
go("peabody", A("07:05"), A("07:30"), [(-450, -1150)], h=215, state="firing")
fall_back("peabody", A("07:45"), A("07:58"), [(-360, -900)], h=215, state="firing")
rout("peabody", A("09:01"), A("10:00"), [(100, -300), (900, 900), (1500, 1450)], h=40); hide("peabody", A("10:05"))
lose("peabody", A("07:30"), A("09:00"), 340); lose("peabody", A("09:00"), A("09:40"), 381)
go("a_pren", A("06:30"), A("07:00"), [(250, -1250)], h=200); fire("a_pren", A("07:30"), A("09:00"))
fall_back("a_pren", A("09:01"), A("09:30"), [(720, -160)], h=225); lose("a_pren", A("08:30"), A("09:00"), 40)
appear("prentiss", A("09:30"), (650, -60), 225, state="line")

# ---- Sherman's camps: Rhea Field, the church [note 3.2, 3.3] ----
# At 7 Sherman rides to the 53rd Ohio's line in Rhea Field and is hit in the hand. The camps hold until the general
# attack at half past nine; at 10 Russell's Tennesseans turn Hildebrand's left, the 57th and 77th Ohio break, and
# Sherman orders his division back to the Hamburg and Purdy road.
go("hildebrand", A("06:45"), A("07:00"), [(-930, -630)], h=200, state="firing")
fall_back("hildebrand", A("09:30"), A("09:45"), [(-950, -320)], h=200, state="firing")
rout("hildebrand", A("10:03"), A("10:20"), [(-1000, 380)], h=180); at("hildebrand", A("10:30"), state="line")
lose("hildebrand", A("07:00"), A("10:00"), 250); lose("hildebrand", A("10:00"), A("10:20"), 60)
go("buckland", A("07:10"), A("07:30"), [(-1400, -280)], h=190); fire("buckland", A("08:00"), A("10:00"))
fall_back("buckland", A("10:05"), A("10:30"), [(-1200, 420)], h=190)
lose("buckland", A("08:00"), A("10:00"), 120)
go("mcdowell", A("07:10"), A("07:30"), [(-1900, 150)], h=190)
go("mcdowell", A("10:00"), A("10:30"), [(-1600, 360)], h=210)
fire("a_sher", A("07:00"), A("10:00")); fall_back("a_sher", A("10:05"), A("10:30"), [(-900, 400)], h=190)
lose("a_sher", A("09:30"), A("10:00"), 20)
# McClernand's brigades come forward: Raith behind Hildebrand; Hare, Marsh and Veatch to the Hamburg and Purdy road
go("raith", A("08:00"), A("08:30"), [(-800, -100)], h=190); fire("raith", A("09:30"), A("10:30"))
fall_back("raith", A("10:31"), A("10:45"), [(-835, 240)], h=190); lose("raith", A("09:30"), A("10:30"), 120)
walk("hare", A("08:00"), [(-250, 1000), (-250, 260)], h=190)
go("marsh", A("10:00"), A("10:30"), [(-520, 330)], h=190)
walk("veatch", A("08:00"), [(500, 1100), (-300, 900), (-500, 560)], h=190)  # Veatch is already on the march to Sherman at 8
go("a_mcc", A("08:30"), A("09:00"), [(-420, 160)], h=190); fire("a_mcc", A("10:00"), A("11:10"))

# ---- 10:30 to 11:30: the second line breaks [note 3.3] ----
# Behr's battery gallops through Buckland and is abandoned. At 11 the attack comes in: Wood breaks Marsh, Shaver
# breaks Hare, Raith is shot in the leg. By 11:20 the Confederates hold the Hamburg and Purdy road; McDowell, cut off
# at Ben Howell Field by Pond, goes back north and joins McClernand at half past eleven.
fire("buckland", A("11:00"), A("11:20")); fire("hildebrand", A("11:00"), A("11:20")); fire("raith", A("11:00"), A("11:15"))
fire("marsh", A("11:00"), A("11:10")); fire("hare", A("11:00"), A("11:10")); fire("veatch", A("11:00"), A("11:20"))
lose("buckland", A("11:00"), A("11:20"), 40); lose("hildebrand", A("11:00"), A("11:20"), 20); lose("raith", A("11:00"), A("11:15"), 150)
lose("marsh", A("11:00"), A("11:10"), 230); lose("hare", A("11:00"), A("11:10"), 200); lose("veatch", A("11:00"), A("11:20"), 150)
rout("marsh", A("11:11"), A("11:50"), [(0, 1250)], h=200); rout("hare", A("11:11"), A("11:50"), [(100, 1320)], h=200)
fall_back("raith", A("11:16"), A("12:00"), [(-150, 1350)], h=200); fall_back("veatch", A("11:21"), A("12:00"), [(-300, 1180)], h=200)
fall_back("buckland", A("11:21"), A("12:00"), [(-500, 1450)], h=200); fall_back("hildebrand", A("11:21"), A("12:00"), [(-650, 1550)], h=200)
fall_back("a_sher", A("11:15"), A("12:00"), [(-600, 1400)], h=200); fall_back("a_mcc", A("11:11"), A("12:00"), [(-100, 1350)], h=200)
lose("a_mcc", A("11:00"), A("11:10"), 30)
go("pond", A("10:31"), A("11:15"), [(-1640, 250)], h=40, state="firing")
fire("mcdowell", A("11:00"), A("11:20")); lose("mcdowell", A("11:00"), A("11:20"), 150)
fall_back("mcdowell", A("11:21"), A("11:45"), [(-1100, 950)], h=200); go("mcdowell", A("11:46"), A("12:10"), [(-800, 1500)], h=200)
at("pond", A("11:30"), state="line"); go("pond", A("11:31"), A("12:30"), [(-1350, 850)], h=40)
lose("pond", A("11:15"), A("11:30"), 60)

# ---- the Sunken Road forms [note 3.3] ----
# W. H. L. Wallace has Tuttle and Sweeny on the road by 9 and in position behind a brush-covered fence at 10: Tuttle's
# four Iowa regiments along the Sunken Road east of Duncan Field, Sweeny's 58th and 7th Illinois on his right.
# Hurlbut's three brigades are under arms at 8: Williams goes to the south side of the Peach Orchard field and back to
# its north side after half past nine, Lauman to the Sunken Road on his right. McArthur forms on Hurlbut's left, east
# of the Peach Orchard, about half past ten.
go("tuttle", A("09:00"), A("10:00"), [(1000, 1300), (650, 600), (420, 180)], h=225)
go("sweeny", A("09:00"), A("09:50"), [(700, 1300), (300, 700), (250, 420)], h=235)
go("a_whlw", A("09:05"), A("10:00"), [(1000, 1300), (500, 500), (470, 340)], h=225)
walk("williams", A("08:30"), [(950, 0), (950, -480)], h=180); go("williams", A("09:45"), A("10:00"), [(1000, -230)], h=190)
walk("lauman", A("08:30"), [(1200, 300), (760, -250)], h=210)
walk("a_hurl", A("08:35"), [(1100, 300), (1080, -140)], h=200)
walk("mcarthur", A("09:35"), [(900, 1200), (1150, 200), (1250, -330)], h=190)
fire("stuart", A("07:00"), A("07:01")); go("stuart", A("07:30"), A("08:00"), [(1750, -1050)], h=190)
fire("a_hurl", A("09:30"), A("15:00")); fire("a_pren", A("10:00"), A("16:00")); fire("a_whlw", A("10:00"), A("16:30"))
fire("sweeny", A("10:30"), A("11:00")); fire("tuttle", A("10:30"), A("11:00"))
lose("sweeny", A("10:30"), A("11:00"), 60); lose("tuttle", A("10:30"), A("11:00"), 20)
# Stuart: the 71st Ohio breaks at once, and the 55th Illinois and 54th Ohio hold a ridge 400 m north until about 2
fire("stuart", A("11:15"), A("11:21")); fall_back("stuart", A("11:22"), A("11:45"), [(1750, -560)], h=190, state="firing")
at("stuart", A("14:04"), state="line"); fall_back("stuart", A("14:05"), A("15:15"), [(1950, 300), (1950, 1000)], h=0)
go("stuart", A("15:16"), A("15:50"), [(1850, 1500), (1880, 1730)], h=200)
lose("stuart", A("11:15"), A("11:45"), 200); lose("stuart", A("11:45"), A("14:15"), 280)

# ---- noon to half past two: Jones Field, the Hornets' Nest, the Peach Orchard [note 3.3, 3.4] ----
# Trabue passes the church about half past eleven and comes up on the left; Bowen and Statham, sent round to the right,
# form south of the Peach Orchard, Bowen under Johnston's personal direction.
enter("trabue", A("09:40"), CORINTH_TO_CHURCH, kmh=3.0)
go("trabue", A("11:30"), A("12:00"), [(-1100, 520)], h=20, state="firing")
GLADDEN_PATH = UP_CORINTH[:2] + BARK_EAST[1:] + GLADDEN_N[1:]
enter("bowen", A("09:00"), [EDGE_S] + along(CORINTH, EDGE_S, P['forks'])[1:] + BARK_EAST[1:] + GLADDEN_N[1:] + [(550, -1050), (950, -880)], kmh=3.0, h=15)
enter("statham", A("09:10"), [EDGE_S] + along(CORINTH, EDGE_S, P['forks'])[1:] + BARK_EAST[1:] + GLADDEN_N[1:] + [(450, -1100), (750, -850)], kmh=3.0, h=15)
enter("ca_breck", A("09:20"), [EDGE_S] + along(CORINTH, EDGE_S, P['forks'])[1:] + BARK_EAST[1:] + GLADDEN_N[1:] + [(450, -1200), (850, -1000)], kmh=3.0, h=15)
# Bragg sends Gibson at the Sunken Road through a thicket at noon; he goes in four times, the last at 2. In the second
# the leaves catch fire. Grant visits Prentiss at a quarter past twelve: "maintain that position at all hazards".
for t0 in ("12:00", "12:30", "13:00", "14:00"):
    charge("gibson_r", A(t0), plus(A(t0), 10), (470, -30), h=40)
    fall_back("gibson_r", plus(A(t0), 16), plus(A(t0), 25), [(280, -260)], h=40)
lose("gibson_r", A("12:00"), A("14:25"), 560)
for id in ("tuttle", "prentiss", "sweeny"): fire(id, A("11:30"), A("14:30"))
lose("tuttle", A("11:30"), A("14:30"), 90); lose("prentiss", A("11:30"), A("14:30"), 180); lose("sweeny", A("11:30"), A("14:30"), 240)
fire("lauman", A("12:00"), A("15:00")); lose("lauman", A("12:00"), A("15:00"), 200)
# Sherman and McClernand counter-attack from Jones Field at half past twelve and halt at Woolf Field; McClernand retakes
# his 2nd Brigade's camp and takes Cobb's Kentucky battery. Trabue, Anderson, Johnson and Stewart hold them.
for id, p in (("buckland", (-650, 830)), ("hildebrand", (-760, 900)), ("mcdowell", (-880, 880)), ("a_sher", (-700, 1000)),
              ("hare", (-250, 650)), ("marsh", (-440, 600)), ("raith", (-100, 700)), ("veatch", (-330, 760)), ("a_mcc", (-300, 950))):
    go(id, A("12:30"), A("12:41"), [p], h=200, state="firing", moving="line"); at(id, A("14:00"), state="line")
for id, p in (("anderson", (-760, 380)), ("johnson", (-930, 430)), ("stewart", (-470, 330)), ("russell", (-650, 300))):
    go(id, A("12:10"), A("12:30"), [p], h=20, state="firing"); at(id, A("13:45"), state="line")
for id, n in (("buckland", 30), ("hildebrand", 10), ("mcdowell", 140), ("hare", 100), ("marsh", 80), ("raith", 60), ("veatch", 150), ("trabue", 260),
              ("anderson", 80), ("johnson", 140), ("stewart", 80), ("russell", 100)):
    lose(id, A("12:30"), A("14:00"), n)
at("trabue", A("13:45"), state="line")
# Bowen and Jackson push McArthur to the north-east corner of the Peach Orchard at half past twelve
go("jackson", A("12:00"), A("12:20"), [(1320, -680)], h=330, state="firing")
go("bowen", A("12:10"), A("12:28"), [(1150, -700)], h=10, state="firing")
fire("mcarthur", A("12:30"), A("12:45")); fall_back("mcarthur", A("12:46"), A("13:00"), [(1150, -200)], h=170, state="firing")
fire("williams", A("12:30"), A("14:30"))
go("ca_breck", A("12:00"), A("12:30"), [(900, -700)], h=10, state="firing"); at("ca_breck", A("16:30"), state="line")
# Two o'clock: Stephens, Statham, Bowen, Jackson and Chalmers go in together, Johnston, Breckinridge and Governor Harris
# leading. Stephens is driven back; Statham pushes Hurlbut; Bowen and Jackson break Stuart's men and turn McArthur.
go("stephens", A("12:30"), A("13:45"), [(300, -450), (850, -700)], h=20)
charge("stephens", A("14:00"), A("14:10"), (910, -500), h=20); fall_back("stephens", A("14:12"), A("14:25"), [(850, -700)], h=20)
charge("statham", A("14:00"), A("14:15"), (920, -560), h=15)
charge("bowen", A("14:00"), A("14:15"), (1230, -420), h=10); charge("jackson", A("14:00"), A("14:15"), (1380, -400), h=10)
charge("chalmers", A("14:15"), A("14:30"), (1850, -560), h=350, state="line")
lose("statham", A("14:00"), A("14:45"), 250); lose("bowen", A("12:30"), A("14:15"), 220); lose("jackson", A("12:30"), A("14:15"), 160)
lose("stephens", A("14:00"), A("14:25"), 100); lose("williams", A("12:30"), A("14:30"), 300); lose("mcarthur", A("12:30"), A("14:30"), 300)
fall_back("mcarthur", A("14:16"), A("14:45"), [(1150, 120)], h=190)
# Sherman and McClernand, near breaking, fall back to Jones Field; at half past two McClernand crosses Tilghman Branch
for id, p in (("buckland", (-500, 1450)), ("hildebrand", (-650, 1550)), ("mcdowell", (-800, 1550)), ("a_sher", (-600, 1400)),
              ("hare", (100, 1300)), ("marsh", (0, 1230)), ("raith", (-150, 1350)), ("veatch", (-300, 1180)), ("a_mcc", (-100, 1350))):
    fall_back(id, A("14:01"), A("14:30"), [p], h=200)
for id, p in (("hare", (360, 1300)), ("marsh", (260, 1430)), ("raith", (320, 1560)), ("veatch", (200, 1220)), ("a_mcc", (400, 1450))):
    go(id, A("14:31"), A("15:00"), [p], h=250)
for id, p in (("buckland", (300, 1700)), ("hildebrand", (250, 1800)), ("mcdowell", (220, 1900)), ("a_sher", (420, 1650))):
    go(id, A("14:40"), A("15:15"), [p], h=250)
for id, p in (("anderson", (-450, 950)), ("johnson", (-650, 1000)), ("stewart", (-250, 750)), ("russell", (-850, 1050)), ("trabue", (-1050, 1200))):
    go(id, A("14:00"), A("14:40"), [p], h=20, moving="line")

# ---- half past two: Johnston dies; Maney breaks the Peach Orchard line [note 3.4] ----
# Johnston is hit behind the right knee and dies in a gully about half past two. Maney takes the 1st, 9th and 19th
# Tennessee across the Peach Orchard and breaks the line; Williams's brigade under Pugh goes back.
charge("stephens", A("14:36"), A("14:46"), (1000, -170), h=20)
charge("statham", A("14:30"), A("14:45"), (950, -300), h=15)
charge("shaver", A("14:30"), A("14:40"), (330, 130), h=50); fall_back("shaver", A("14:42"), A("14:55"), [(90, 90)], h=50)
lose("shaver", A("14:30"), A("14:55"), 100)
fall_back("williams", A("14:44"), A("14:56"), [(974, 90)], h=190, state="firing"); at("williams", A("15:00"), state="line")
lose("williams", A("14:30"), A("15:00"), 100)

# ---- 3 to half past 4: Hurlbut gives way; the guns gather at Duncan Field [note 3.4] ----
# Anderson's attack about 3 is the eighth and last by infantry at the Sunken Road. Ruggles reaches Duncan Field about
# 3, and the guns are massed on its west side from half past three; Hurlbut's troops have gone, and at 4 Prentiss
# swings his line back to face east. Hurlbut is at the siege guns at 4.
go("anderson", A("14:41"), A("14:58"), [(100, 250)], h=70)
charge("anderson", A("15:00"), A("15:10"), (300, 260), h=70); fall_back("anderson", A("15:12"), A("15:25"), [(100, 250)], h=70)
lose("anderson", A("15:00"), A("15:25"), 80); fire("tuttle", A("15:00"), A("15:25")); fire("sweeny", A("15:00"), A("15:25"))
for id, p in (("williams", (850, 750)), ("lauman", (900, 700)), ("mcarthur", (1150, 750)), ("a_hurl", (1050, 800))):
    fall_back(id, A("15:01") if id != "williams" else A("15:01"), A("15:30"), [p], h=200)
for id, p in (("williams", (1180, 1790)), ("lauman", (1000, 1820)), ("mcarthur", (1350, 1770)), ("a_hurl", (1090, 1800))):
    fall_back(id, A("15:31"), A("16:00"), [p], h=200)
lose("a_hurl", A("14:30"), A("15:30"), 94); lose("lauman", A("15:00"), A("15:30"), 100); lose("mcarthur", A("15:00"), A("15:30"), 80)
for id, p in (("ca_polk", (60, 160)), ("ca_hardee", (60, 420)), ("ca_bragg", (40, 300))):
    go(id, A("15:44"), A("16:00"), [p], h=80); hide(id, A("16:02"))
appear("ca_rug1", A("16:02"), (45, 430), 85, state="line"); appear("ca_rug2", A("16:02"), (60, 190), 75, state="line")
fire("ca_rug1", A("16:05"), A("17:20")); fire("ca_rug2", A("16:05"), A("17:20"))
go("statham", A("15:00"), A("15:30"), [(950, 60)], h=330, state="firing"); at("statham", A("16:00"), state="line")
go("stephens", A("15:15"), A("16:00"), [(900, 260)], h=300, state="firing"); at("stephens", A("16:20"), state="line")
go("gladden", A("15:00"), A("15:40"), [(980, -250)], h=0); go("bowen", A("15:00"), A("16:00"), [(1250, 250)], h=0)
go("jackson", A("15:00"), A("16:30"), [(1400, 400)], h=0); go("chalmers", A("14:40"), A("16:30"), [(1900, 300)], h=0)
go("ca_gage", A("14:40"), A("16:30"), [(1850, 200)], h=0)
at("prentiss", A("16:00"), h=120, state="firing")
# the gunboats: Tyler a mile above the landing from 9:25, firing on the batteries on the Union left from 2:50 to 3:50;
# at 4 Lexington joins her three-quarters of a mile above the landing and they silence a battery in thirty minutes
go("tyler", A("09:25"), A("09:45"), [(2400, 0)], h=180); fire("tyler", A("14:50"), A("15:50"), fire=0.5)
go("tyler", A("15:51"), A("16:00"), [(2330, 400)], h=200, state="firing"); at("tyler", A("16:30"), state="line")
appear("lexington", A("15:30"), (2440, 3400), 180); go("lexington", A("15:31"), A("16:00"), [(2440, 2200), (2330, 560)], h=200, state="firing"); at("lexington", A("16:30"), state="line")

# ---- half past 4: the Hornets' Nest breaks; Pond's blue coats [note 3.4] ----
# A general attack strikes the Sunken Road; Sweeny's regiments go first; W. H. L. Wallace orders his division out and
# is shot through the head. Four of his regiments never get the order. On the far left Pond and Wharton charge the line
# east of Tilghman Branch and are driven off; Pond's Louisianans, in blue, are fired on by their own side.
for id, p in (("shaver", (330, 120)), ("wood", (200, 340)), ("gibson_r", (480, -20)), ("anderson", (290, 260))):
    charge(id, A("16:34"), A("16:45"), p, h=60)
for id, n in (("shaver", 0), ("wood", 100), ("gibson_r", 0), ("anderson", 0)): lose(id, A("16:30"), A("16:45"), n)
fire("tuttle", A("16:30"), A("17:00")); fire("prentiss", A("16:30"), A("17:00"))
lose("tuttle", A("16:30"), A("17:00"), 72); lose("prentiss", A("16:30"), A("17:00"), 120); lose("sweeny", A("16:00"), A("16:30"), 328)
fire("sweeny", A("16:00"), A("16:30"))
fall_back("sweeny", A("16:38"), A("17:20"), [(700, 640)], h=225); fall_back("a_whlw", A("16:38"), A("17:10"), [(1440, 1770)], h=200)
fall_back("a_pren", A("16:15"), A("16:45"), [(1760, 1740)], h=200)
go("pond", A("14:00"), A("15:30"), [(-1000, 1300), (-200, 1380)], h=80); go("wharton", A("14:00"), A("16:10"), [(-1000, 1650), (-260, 1520)], h=80)
charge("pond", A("16:30"), A("16:40"), (120, 1370), h=80); fall_back("pond", A("16:42"), A("17:00"), [(-220, 1450)], h=80)
charge("wharton", A("16:30"), A("16:40"), (100, 1480), h=80); fall_back("wharton", A("16:42"), A("17:00"), [(-500, 1700)], h=80)
lose("pond", A("16:30"), A("17:00"), 360)
for id in ("hare", "marsh", "raith", "veatch"): fire(id, A("16:30"), A("16:45"))
lose("hare", A("16:30"), A("16:45"), 0)

# ---- 5 to half past 5: Hell's Hollow [note 3.4] ----
# Prentiss orders a retreat at 5; Tuttle gets the 2nd and 7th Iowa out. At half past five the Confederate wings close
# behind the line in Hell's Hollow, and Prentiss gives up with about 2,200 men. The escaped regiments go on to the
# landing; the missing are drawn off as they march away as prisoners.
fall_back("tuttle", A("17:01"), A("17:25"), [(700, 560)], h=45); fall_back("prentiss", A("17:01"), A("17:25"), [(760, 520)], h=45)
for id, t in (("tuttle", "17:35"), ("sweeny", "17:35"), ("prentiss", "17:37")): at(id, A(t), state="surrender")
for id, p in (("shaver", (560, 380)), ("wood", (520, 640)), ("gibson_r", (650, 340)), ("stephens", (900, 520)), ("statham", (920, 420)), ("gladden", (980, 300)), ("anderson", (440, 500))):
    go(id, A("17:15"), A("17:33"), [p], h=heading(p, P['hells_hollow']), state="firing", moving="charge"); at(id, A("17:40"), state="line")
for id, p in (("tuttle", (1980, 1700)), ("sweeny", (1530, 1760))):
    hide(id, A("17:50")); appear(id, A("17:51"), p, 200, state="line")
lose("tuttle", A("17:50"), A("17:51"), 676); lose("sweeny", A("17:50"), A("17:51"), 619)
hide("prentiss", A("19:00"))
# Sherman and McClernand on the Hamburg and Savannah road at 5: the north arm of Grant's last line
for id, p in (("hare", (720, 1960)), ("marsh", (660, 2060)), ("raith", (600, 2160)), ("veatch", (800, 1860)), ("a_mcc", (660, 2240)),
              ("buckland", (620, 2330)), ("hildebrand", (570, 2420)), ("mcdowell", (520, 2510)), ("a_sher", (600, 2280))):
    go(id, A("17:00"), A("17:30"), [p], h=250)
go("a_reserve", A("16:30"), A("17:00"), [(1270, 1780)], h=200)

# ---- 6: the last line and Dill Branch [note 3.4] ----
# Webster has 52 guns along the north rim of Dill Branch. At 5:35 both gunboats open off the ravine's mouth. Chalmers
# and Jackson go down into Dill Branch and up its north side into the guns and the shells, and come back; Jackson's
# men have no cartridges. Nelson has about 600 men in line west of the river, in front of the log house.
go("tyler", A("17:20"), A("17:35"), [(2300, 1110)], h=200, state="firing"); at("tyler", A("18:25"), state="line")
go("lexington", A("17:20"), A("17:35"), [(2270, 920)], h=200, state="firing"); at("lexington", A("18:10"), state="line")
for id in ("a_siege", "a_reserve", "a_hurl", "a_whlw", "a_pren", "a_mcc", "a_sher"): fire(id, A("17:30"), A("18:30"))
go("chalmers", A("17:00"), A("17:45"), [(1800, 940)], h=0); go("ca_gage", A("17:00"), A("17:45"), [(1750, 880)], h=0, state="firing")
go("jackson", A("17:00"), A("17:45"), [(1435, 975)], h=0)
go("gladden", A("17:41"), A("17:59"), [(1150, 950)], h=0, state="firing"); go("anderson", A("17:41"), A("17:59"), [(1050, 1000)], h=0, state="firing")
go("bowen", A("17:00"), A("17:45"), [(1560, 740)], h=0)
go("trabue", A("15:30"), A("18:00"), [(300, 900), (900, 800), (1700, 770), (1950, 760)], h=0)
charge("chalmers", A("18:06"), A("18:13"), (1800, 1150), h=0); charge("jackson", A("18:06"), A("18:13"), (1450, 1140), h=0)
rout("chalmers", A("18:14"), A("18:30"), [(1800, 900)], h=180); rout("jackson", A("18:14"), A("18:30"), [(1430, 900)], h=180)
lose("chalmers", A("18:00"), A("18:30"), 120); lose("jackson", A("18:00"), A("18:30"), 140)
for id in ("gladden", "anderson", "ca_gage"): at(id, A("18:15"), state="line")
lose("gladden", A("17:45"), A("18:15"), 160); lose("anderson", A("17:45"), A("18:15"), 0)
for id in ("ca_rug1", "ca_rug2"): hide(id, A("18:05"))
for id in ("ca_polk", "ca_hardee", "ca_bragg"): appear(id, A("18:05"), (50, 300), 200, state="column")
appear("ammen", A("17:45"), LANDING_UP, 270, state="column"); go("ammen", A("17:46"), A("18:00"), [(1900, 1620)], h=200, state="firing"); at("ammen", A("18:25"), state="line")
reset("ammen", A("17:45"), 600); lose("ammen", A("18:00"), A("18:25"), 10)
fire("tuttle", A("18:00"), A("18:20")); fire("sweeny", A("18:00"), A("18:20"))

# ---- the night [note 3.6] ----
# Shortly after 6 Beauregard calls off the fighting. Lew Wallace's division comes down the River road about a quarter
# past seven and bivouacs facing west on the Hamburg and Savannah road. All of Nelson's division is across by 9:
# Ammen on the bluffs 300 yards forward, Bruce between, Hazen on the right south of the siege guns. Crittenden is
# ashore by 11 along the Corinth road behind Nelson. Rain from 10. The Confederates: Hardee's men south of Sarah Bell's
# field, Chalmers in Stuart's camps, Breckinridge in the centre, Bragg in the west around Sherman's camps, Polk back
# near his bivouac of 5 April; Pond did not get the word and stays west of Tilghman Branch; Trabue in McDowell's camps.
for id, p, h in (("smith_ml", (300, 2150), 230), ("thayer", (330, 2420), 230), ("whittlesey", (380, 2700), 250), ("a_lw", (420, 2250), 250)):
    appear(id, A("18:45"), NORTH_IN, 160); go(id, A("18:46"), A("19:45"), [(390, 2540), p], h=h)
appear("bruce", A("18:30"), LANDING_UP, 270); go("bruce", A("18:31"), A("19:15"), [(1650, 1500)], h=200)
appear("hazen", A("20:30"), LANDING_UP, 270); go("hazen", A("20:31"), A("21:00"), [(1300, 1560)], h=200)
go("ammen", A("20:45"), A("21:00"), [(2000, 1450)], h=200); reset("ammen", A("21:00"), 1876)
appear("boyle", A("21:00"), LANDING_UP, 270); go("boyle", A("21:01"), A("21:30"), [(1200, 1830)], h=200)
appear("ws_smith", A("22:30"), LANDING_UP, 270); go("ws_smith", A("22:31"), A("22:55"), [(1550, 1640)], h=200)
appear("a_mend", A("22:00"), LANDING_UP, 270); go("a_mend", A("22:01"), A("22:25"), [(1250, 1700)], h=200)
appear("a_bart", A("22:15"), LANDING_UP, 270); go("a_bart", A("22:16"), A("22:40"), [(1400, 1680)], h=200)
NIGHT = {  # where each Confederate brigade lies on the night of the 6th
    "russell": (-1600, -2480), "stewart": (-1850, -2560), "johnson": (-1500, -2700), "stephens": (-1900, -2850), "ca_polk": (-1700, -2650),
    "cleburne": (-1150, -250), "anderson": (-1000, -330), "gibson_r": (-1300, -420), "ca_bragg": (-300, 1950),
    "wood": (600, -800), "shaver": (780, -880), "gladden": (950, -700), "jackson": (950, -960), "chalmers": (1540, -760), "ca_gage": (1480, -820), "ca_hardee": (700, -1000),
    "bowen": (300, -480), "statham": (480, -600), "ca_breck": (400, -700), "trabue": (-1900, 250), "pond": (-190, 2050),
    "wharton": (-1300, 1500), "clanton": (1900, -1700), "forrest": (1800, -2100),
}
for id, p in NIGHT.items():
    if math.dist(last(id), p) > 20: walk(id, A("18:40") if id not in ("pond",) else A("18:00"), dense([last(id), p], 800)[1:], h=heading(last(id), p) if id in ("russell", "stewart", "johnson", "stephens", "ca_polk") else 20, kmh=3.0)
# the gunboats through the night: Tyler a shell every 10 minutes from 9 to 1, then Lexington, back from Crump's, a
# shell every 15 minutes from 1 to 5, immediately above the landing
fire("tyler", A("21:00"), B("01:00"), fire=0.05)
go("lexington", A("19:59"), A("20:20"), [(2440, 2200), (2440, 3400)], h=0); hide("lexington", A("20:25"))
appear("lexington", B("00:40"), (2440, 3400), 180); go("lexington", B("00:41"), B("01:00"), [(2440, 2200), (2380, 1450)], h=180, state="firing")
at("lexington", B("01:00"), fire=0.05); at("lexington", B("05:00"), state="line")
# Illustrative centres [INF] for the batteries on the left, then Dill
# Branch and the ground south of the ravine through the night [note 3.4].
for id in ("tyler", "lexington"):
    for key in KEYS[id]:
        if key.get("state") != "firing": continue
        t = key["t"]
        key["aim"] = ((1850, -650) if t < A("16:00") else (1850, 200) if t < A("17:35")
                      else (1650, 970) if t < A("21:00") else (1450, 650))
go("tyler", B("01:01"), B("01:15"), [(2400, 1570)], h=0)

# ---- 4 a.m. on the 7th: the strength each brigade has on Monday morning [note 4] ----
# Beauregard claimed fewer than 20,000 men in line on Sunday night: each Confederate brigade starts Monday at about 45%
# of its strength, except Cleburne's 800, Wood's 650 and Gladden's 224, which are recorded. Grant's five divisions lost
# 10,648 and left up to 10,000 stragglers under the bluff: each brigade starts at about half its present.
MONDAY = {id: round(BASE[id][6] * 0.45) for id in ("russell", "stewart", "johnson", "stephens", "gibson_r", "anderson", "pond", "chalmers", "jackson", "shaver", "trabue", "bowen", "statham")}
MONDAY.update(cleburne=800, wood=650, gladden=224)
MONDAY.update({id: round(BASE[id][6] / 2) for id in ("hare", "marsh", "raith", "tuttle", "mcarthur", "sweeny", "williams", "veatch", "lauman", "mcdowell", "stuart", "hildebrand", "buckland")})
def lost_by(id, t): return sum(n for a, b, n in LOSS.get(id, []) if sec(b) <= sec(t))
for id, n in MONDAY.items():
    left = BASE[id][6] - lost_by(id, B("04:00"))
    n = min(n, left); MONDAY[id] = n
    hide(id, B("04:00")); appear(id, B("04:01"), last(id), carried(id, "h"), state="line"); reset(id, B("04:01"), n)
appear("rousseau", B("05:00"), LANDING_UP, 270); appear("a_terr", B("05:00"), LANDING_UP, 270)

# ==== 7 APRIL ====
# 5: Nelson's three brigades advance south from Dill Branch against pickets; at 7 he halts at Cloud Field for
# Crittenden, whose two brigades come up on his right. At daylight Lew Wallace's batteries open on Ketchum's battery
# across Tilghman Branch, and at half past six Wallace crosses: Smith from Perry Field, Thayer in echelon behind,
# Whittlesey on the right toward Owl Creek. Pond gives way and is sent to the rear.
go("ammen", B("05:03"), B("07:00"), [(1900, 1100), (1600, 700)], h=200, moving="line")
go("bruce", B("05:03"), B("07:00"), [(1500, 1100), (1250, 760)], h=200, moving="line")
go("hazen", B("05:03"), B("07:00"), [(1200, 1200), (950, 860)], h=200, moving="line")
go("boyle", B("05:10"), B("07:00"), [(700, 870)], h=210); go("ws_smith", B("05:10"), B("07:00"), [(1000, 1300), (520, 980)], h=210)
go("a_terr", B("05:01"), B("06:30"), [(1300, 720)], h=200); go("a_mend", B("05:30"), B("07:00"), [(1100, 760)], h=200)
go("a_bart", B("06:00"), B("07:00"), [(600, 950)], h=210)
fire("a_lw", B("05:40"), B("06:30")); fire("ca_bragg", B("05:40"), B("06:30")); fire("pond", B("06:00"), B("06:30"))
go("smith_ml", B("06:30"), B("08:00"), [(150, 1950), (-300, 1650)], h=220, moving="line"); go("thayer", B("06:40"), B("08:00"), [(150, 2200), (-100, 1950)], h=220, moving="line")
go("whittlesey", B("06:30"), B("08:00"), [(100, 2500), (-450, 2250)], h=220, moving="line"); go("a_lw", B("06:40"), B("08:00"), [(150, 2100), (-100, 1800)], h=220)
fall_back("pond", B("06:45"), B("07:30"), [(-900, 650)], h=20); fall_back("ca_bragg", B("06:45"), B("07:30"), [(-850, 550)], h=20)
lose("pond", B("06:00"), B("06:30"), 60)
# Confederates come up to the line Hardee, Breckinridge, Polk and Bragg hold from Owl Creek to Lick Creek by half past ten
for id, p in (("russell", (-980, 1150)), ("stewart", (680, -520)), ("stephens", (730, -680)), ("ca_polk", (-700, 700))):
    walk(id, B("05:30"), dense([last(id), p], 900)[1:], h=30, kmh=2.5)
for id, p in (("cleburne", (-480, 800)), ("shaver", (-430, 840)), ("anderson", (-210, 330)), ("trabue", (0, 200)), ("statham", (220, 60)),
              ("bowen", (360, -130)), ("jackson", (1050, -800)), ("chalmers", (1560, -940)), ("gladden", (1300, -880)), ("ca_hardee", (450, -450)), ("ca_breck", (150, -100))):
    walk(id, B("05:30") if id not in ("cleburne", "shaver") else B("06:00"), dense([last(id), p], 900)[1:], h=30, kmh=2.5)
# 8: Wood's 650 men and Gibson counter-attack Wallace at the south end of Jones Field until Sherman comes up. Nelson is
# in Wicker Field under artillery and musketry from Sarah Bell's field and fights at long range for an hour and a half.
walk("wood", B("05:00"), [(-200, 400), (-420, 1250)], h=20, kmh=2.5); walk("gibson_r", B("05:00"), [(-700, 600), (-250, 1250)], h=20, kmh=2.5)
charge("wood", B("08:00"), B("08:10"), (-330, 1470), h=20); charge("gibson_r", B("08:00"), B("08:10"), (-180, 1440), h=20)
fire("smith_ml", B("08:00"), B("09:00")); lose("smith_ml", B("08:00"), B("09:00"), 60)
fall_back("wood", B("09:00"), B("09:30"), [(-950, 1100)], h=30, state="firing"); fall_back("gibson_r", B("09:00"), B("09:30"), [(-380, 870)], h=30, state="firing")
lose("wood", B("08:00"), B("09:30"), 100); lose("gibson_r", B("08:00"), B("09:30"), 60)
for id, p in (("ammen", (1700, 100)), ("bruce", (1320, 110)), ("hazen", (1000, 160)), ("a_mend", (1150, 230)), ("a_terr", (1250, 250))):
    go(id, B("07:20"), B("08:00"), [p], h=200, state="firing"); at(id, B("09:30"), state="line")
for id in ("stewart", "stephens", "bowen", "jackson", "gladden", "ca_hardee", "ca_breck", "statham"): fire(id, B("08:00"), B("09:30"))
lose("bruce", B("08:00"), B("09:30"), 40); lose("hazen", B("08:00"), B("09:30"), 80); lose("stephens", B("08:00"), B("09:30"), 40); lose("stewart", B("08:00"), B("09:30"), 40)
# McCook: Rousseau forms on Crittenden's right in front of the 3rd Iowa camp about 8, Kirk behind him; at 9 Rousseau
# fights Trabue until about 11. Hardee takes the Confederate right, Breckinridge the centre, Polk and Bragg the left.
go("rousseau", B("07:15"), B("08:00"), [(1400, 1500), (700, 700)], h=210)  # waits at the landing for Crittenden to come up
appear("kirk", B("08:03"), LANDING_UP, 270); walk("kirk", B("08:04"), [(1400, 1500), (780, 820)], h=210)
go("rousseau", B("09:00"), B("09:30"), [(300, 600)], h=210, state="firing", moving="line"); fire("trabue", B("09:30"), B("11:00")); fire("anderson", B("09:30"), B("11:00"))
lose("rousseau", B("09:30"), B("11:00"), 160); lose("trabue", B("09:30"), B("11:00"), 120); lose("anderson", B("09:30"), B("11:00"), 40)
# 10 to 10:30: Buell's line goes forward, Nelson to the north end of Sarah Bell's field and Crittenden to the Sunken
# Road; Grant's army moves forward en masse, McClernand on Sherman's left and Hurlbut on McClernand's
for id, p in (("ammen", (2020, -500)), ("bruce", (1700, -320)), ("hazen", (1350, -10)), ("ws_smith", (800, 290)), ("boyle", (650, 350)), ("a_bart", (700, 450)), ("a_terr", (1500, -150))):
    go(id, B("10:00"), B("10:30"), [p], h=210, moving="line")
fire("boyle", B("10:30"), B("11:00")); fire("ws_smith", B("10:30"), B("11:00")); fire("statham", B("10:30"), B("11:00")); fire("bowen", B("10:30"), B("11:00"))
lose("boyle", B("10:30"), B("11:00"), 100); lose("statham", B("10:30"), B("11:00"), 90); lose("bowen", B("10:30"), B("11:00"), 60)
GRANT_1030 = (("veatch", (560, 950)), ("hare", (450, 1000)), ("williams", (360, 1040)), ("raith", (270, 1080)), ("marsh", (170, 1120)),
              ("lauman", (330, 1210)), ("buckland", (180, 1420)), ("mcdowell", (60, 1560)), ("hildebrand", (-30, 1660)), ("stuart", (-120, 1770)),
              ("a_mcc", (450, 1150)), ("a_sher", (100, 1650)))
for id, p in GRANT_1030: walk(id, B("08:30"), [p], h=230, kmh=2.0, moving="line")
walk("tuttle", B("08:30"), [(2000, 1300), (2050, -350)], h=200, kmh=3.0)  # the 2nd Iowa goes to Ammen
# 10:30: Bragg orders Cleburne to attack; his 800 are routed, and only 58 of the 15th Arkansas rally
charge("cleburne", B("10:30"), B("10:40"), (-350, 1100), h=20); rout("cleburne", B("10:41"), B("11:00"), [(-700, 450)], h=200)
lose("cleburne", B("10:30"), B("11:00"), 343)
# 11: Bruce and Ammen charge across Sarah Bell's field to the Davis wheat field; Hazen's 41st Ohio takes and spikes a
# battery, holds it a few minutes and comes back in disorder to Wicker Field. Hardee's counter-attack with Moore's
# makeshift brigade walks into Ammen's fire; Ammen, checked near the river, is reinforced by the 2nd Iowa.
charge("bruce", B("11:00"), B("11:20"), (900, -600), h=230); charge("hazen", B("11:00"), B("11:12"), (1000, -450), h=210)
rout("hazen", B("11:20"), B("11:40"), [(974, 60)], h=30); fire("ammen", B("11:00"), B("11:40")); fire("tuttle", B("11:00"), B("11:40"))
charge("jackson", B("11:21"), B("11:27"), (1450, -650), h=60); rout("jackson", B("11:28"), B("11:45"), [(1000, -1000)], h=230)
for id, n in (("bruce", 120), ("hazen", 220), ("ammen", 60), ("jackson", 164), ("stephens", 60), ("stewart", 50), ("bowen", 40)):
    lose(id, B("11:00"), B("11:40"), n)
fall_back("stephens", B("11:30"), B("11:44"), [(500, -950)], h=30); fall_back("stewart", B("11:30"), B("11:44"), [(300, -800)], h=30)
fall_back("bowen", B("11:30"), B("11:44"), [(0, -500)], h=30); fall_back("statham", B("11:30"), B("11:44"), [(-150, -250)], h=30)
fall_back("trabue", B("11:01"), B("11:30"), [(-300, -100)], h=30, state="firing"); fall_back("anderson", B("11:01"), B("11:30"), [(-500, 150)], h=30)
fall_back("bruce", B("11:40"), B("12:00"), [(1150, 20)], h=210)
go("rousseau", B("11:01"), B("11:30"), [(50, 320)], h=230, state="firing", moving="line")
# Noon: Crittenden follows Trabue to the Hamburg and Purdy road and is shelled back to Duncan Field. McCook's whole
# division is up; Kirk relieves Rousseau behind Water Oaks Pond. Cheatham, come up from his bivouac, stops Sherman and
# McClernand south of Jones Field with Shaver, and Bragg forms a line at Water Oaks Pond.
go("boyle", B("11:05"), B("11:40"), [(250, -380)], h=210, state="firing", moving="line"); go("ws_smith", B("11:05"), B("11:40"), [(450, -420)], h=210, state="firing", moving="line")
fall_back("boyle", B("11:45"), B("12:15"), [(450, 230)], h=210); fall_back("ws_smith", B("11:45"), B("12:15"), [(620, 180)], h=210)
lose("boyle", B("11:05"), B("12:15"), 100); lose("ws_smith", B("11:05"), B("12:15"), 192)
enter("johnson", B("10:30"), [(-1500, -2700)] + along(CORINTH, (-1450, -2200), P['church'])[1:] + [(-750, 400), (-560, 880)], kmh=3.5, h=30)
go("kirk", B("11:30"), B("12:00"), [(-400, 520)], h=240); go("rousseau", B("12:00"), B("12:20"), [(150, 520)], h=240)
appear("gibson_u", B("12:00"), LANDING_UP, 270); walk("gibson_u", B("12:01"), [(1300, 1500), (600, 500), (-150, 450)], h=250)
for id, p in (("russell", (-900, 280)), ("wood", (-820, 230)), ("anderson", (-600, 330)), ("gibson_r", (-480, 380)), ("pond", (-1050, -50)), ("ca_bragg", (-750, 150)), ("ca_polk", (-650, 200))):
    go(id, B("11:40"), B("12:30"), [p], h=40)
go("cleburne", B("11:30"), B("12:20"), [(-760, 180)], h=40)
for id in ("johnson", "shaver"): fire(id, B("12:00"), B("13:30"))
# Noon to 2: Wallace, Sherman and McClernand fight Bragg's line for two hours; Beauregard leads units in himself
for id, p in (("smith_ml", (-700, 1000)), ("thayer", (-900, 1100)), ("whittlesey", (-450, 1000)), ("a_lw", (-650, 1250))):  # Whittlesey is moved from Owl Creek to the left
    go(id, B("11:00"), B("12:00"), [p], h=200, state="firing", moving="line"); at(id, B("14:00"), state="line")
for id, p in (("veatch", (300, 700)), ("hare", (100, 750)), ("williams", (-50, 800)), ("raith", (-200, 850)), ("marsh", (-350, 900)),
              ("lauman", (-500, 980)), ("buckland", (-650, 1050)), ("mcdowell", (-800, 1150)), ("hildebrand", (-900, 1250)), ("stuart", (-1000, 1350)),
              ("a_mcc", (-100, 950)), ("a_sher", (-700, 1300))):
    go(id, B("11:00"), B("12:00"), [p], h=210, state="firing", moving="line"); at(id, B("14:00"), state="line")
for id, n in (("smith_ml", 60), ("thayer", 60), ("whittlesey", 35), ("veatch", 130), ("hare", 110), ("williams", 127), ("raith", 105), ("marsh", 115),
              ("lauman", 88), ("buckland", 63), ("mcdowell", 131), ("hildebrand", 16), ("stuart", 70), ("russell", 139), ("wood", 85), ("anderson", 14),
              ("gibson_r", 62), ("johnson", 180), ("shaver", 173), ("ca_bragg", 0)):
    lose(id, B("12:00"), B("14:00"), n)
for id in ("russell", "anderson", "gibson_r", "cleburne", "ca_bragg", "ca_polk"): fire(id, B("12:30"), B("14:00"))
fire("wood", B("12:30"), B("13:25"))
# 1: Ammen reaches Stuart's camp, is driven out, and retakes it at 2. Beauregard begins to prepare the withdrawal.
go("ammen", B("12:30"), B("13:00"), [(1560, -760)], h=210, state="firing")
charge("chalmers", B("13:05"), B("13:15"), (1550, -800), h=0); fall_back("ammen", B("13:15"), B("13:30"), [(1700, -560)], h=210, state="firing")
charge("ammen", B("14:00"), B("14:12"), (1540, -760), h=210); fall_back("chalmers", B("14:00"), B("14:15"), [(1450, -1150)], h=0)
lose("chalmers", B("13:05"), B("14:15"), 105); lose("ammen", B("13:00"), B("14:15"), 60); lose("gladden", B("12:30"), B("14:00"), 100)
go("bruce", B("12:30"), B("14:00"), [(1100, -720)], h=210, state="firing", moving="line"); go("hazen", B("12:30"), B("14:00"), [(820, -700)], h=210, state="firing", moving="line")
go("boyle", B("13:00"), B("14:00"), [(450, -480)], h=210, state="firing", moving="line"); go("ws_smith", B("13:00"), B("14:00"), [(265, -429)], h=210, state="firing", moving="line")
go("a_mend", B("12:00"), B("14:00"), [(950, -500)], h=210, state="firing"); go("a_bart", B("12:00"), B("14:00"), [(500, -300)], h=210, state="firing")
go("a_terr", B("12:00"), B("14:00"), [(1300, -600)], h=210, state="firing")
# 1:30: McCook comes west from Duncan Field along the Corinth road into the flank of Bragg's line. Wood's brigade
# charges through Water Oaks Pond and is pushed back across it; the 34th Illinois goes directly through the pond.
charge("wood", B("13:40"), B("13:43"), (-650, 430), h=40); fall_back("wood", B("13:44"), B("13:55"), [(-820, 230)], h=40)
charge("kirk", B("13:45"), B("14:00"), (-700, 330), h=250); go("gibson_u", B("13:33"), B("14:00"), [(-500, 250)], h=250, state="firing")
go("rousseau", B("13:33"), B("14:00"), [(-560, 470)], h=250, state="firing")
lose("wood", B("13:30"), B("14:00"), 0); lose("kirk", B("13:30"), B("14:30"), 346); lose("gibson_u", B("13:30"), B("14:30"), 247); lose("rousseau", B("13:30"), B("14:30"), 151)
# 2: Beauregard orders the retreat; Breckinridge forms the rear guard near the church. Wood's Union division lands and
# only Wagner's brigade is engaged, for a few minutes. Half past two: Union troops cross the Hamburg and Purdy road;
# Beauregard leads Pond's brigade in a last charge, and the 38th Tennessee charges at the church to cover the retreat.
charge("pond", B("14:30"), B("14:40"), (-900, 260), h=40); fall_back("pond", B("14:42"), B("15:00"), [(-1100, -300)], h=200)
lose("pond", B("14:30"), B("15:00"), 114)
for id, p in (("trabue", (-1000, -330)), ("statham", (-850, -420)), ("bowen", (-1150, -450))):
    go(id, B("14:00"), B("14:45"), [p], h=40)
appear("wagner", B("14:00"), LANDING_UP, 270); walk("wagner", B("14:01"), [(1300, 1500), (600, 500), (200, 330)], h=230, kmh=3.0)
RETREAT_W = along(CORINTH, P['church'], EDGE_S)  # the Corinth road past the church
RETREAT_C = along(EAST_CORINTH, P['hp_x_ec'], P['bark_x_gladden']) + [EDGE_SE]  # past Spain Field to the Bark road
RETREAT_E = [(1000, -1500), (300, -2300)] + along(EAST_CORINTH, (-100, -2500), P['bark_x_gladden'])[1:] + [EDGE_SE]  # Chalmers by Locust Grove Branch
def withdraw(id, t, route, kmh=3.0):  # retreat onto the route at its nearest point and off the south edge
    i = min(range(len(route)), key=lambda j: math.dist(last(id), route[j]))
    walk(id, t, [route[i]] + route[i + 1:], moving="retreat", state="column", kmh=kmh); hide(id, plus(KEYS[id][-1]["t"], 2))
for id in ("russell", "wood", "anderson", "gibson_r", "cleburne", "johnson", "shaver", "pond", "ca_bragg", "ca_polk", "wharton"):
    withdraw(id, B("14:31") if id != "pond" else B("15:01"), RETREAT_W)
for id in ("stewart", "stephens", "ca_hardee", "ca_breck"): withdraw(id, B("14:31"), RETREAT_C)
for id in ("chalmers", "jackson", "gladden", "ca_gage", "clanton", "forrest"): withdraw(id, B("14:31"), RETREAT_E)
# Breckinridge's rear guard: south of Shiloh Branch by 4, at the forks of the Bark and Corinth roads for the night
for id, p, q in (("trabue", (-1100, -900), (-1650, -2700)), ("statham", (-950, -1000), (-1550, -2650)), ("bowen", (-1250, -950), (-1800, -2650))):
    go(id, B("15:00"), B("16:00"), [p], h=20); go(id, B("16:01"), B("17:00"), [q], h=20)
lose("trabue", B("14:30"), B("16:00"), 120); lose("statham", B("14:30"), B("16:00"), 119)
# The Union line crosses the Hamburg and Purdy road at half past two, and by 4 the Union divisions are back in their
# camps and halt there; Lew Wallace is beyond Shiloh Branch. Buell's divisions halt south of the road.
CAMP = {"mcdowell": (-1900, 250), "buckland": (-1450, -150), "hildebrand": (-880, -480), "a_sher": (-900, -200), "raith": (-600, 150),
        "marsh": (-455, 557), "hare": (-300, 1650), "a_mcc": (-350, 720), "veatch": P['veatch_hq'], "williams": (850, 750), "lauman": (1434, 678),
        "stuart": P['stuart_hq'], "tuttle": P['tuttle_hq']}
for id, p in list(CAMP.items()) + [("mcarthur", P['mcarthur_hq']), ("sweeny", P['sweeny_hq'])]: go(id, B("14:30"), B("16:00"), [p], h=200)
for id, p in (("smith_ml", (-1700, -500)), ("thayer", (-1900, -300)), ("whittlesey", (-1550, -700)), ("a_lw", (-1700, -250))):
    go(id, B("14:30"), B("16:00"), [p], h=200)
for id, p in (("ammen", (1600, -1150)), ("bruce", (1100, -1150)), ("hazen", (750, -1050)), ("boyle", (450, -950)), ("ws_smith", (150, -800)),
              ("rousseau", (-600, -150)), ("kirk", (-800, 0)), ("gibson_u", (-450, -150)), ("a_mend", (900, -900)), ("a_bart", (300, -700)), ("a_terr", (1300, -1000))):
    go(id, B("14:30"), B("15:30"), [p], h=210, moving="line")
fire("wagner", plus(KEYS["wagner"][-1]["t"], 2), plus(KEYS["wagner"][-1]["t"], 10)); lose("wagner", plus(KEYS["wagner"][-1]["t"], 2), plus(KEYS["wagner"][-1]["t"], 10), 4)
hide("lexington", B("08:00"))  # off with the wounded to the hospital boats
# Gage's battery is not separately recorded on the 7th; it goes with Chalmers.

# the rest of each brigade's losses, over the hours it was hardest pressed, so each total is the note's (2.1 to 2.3)
for id, t0, t1, n in (
        ("hare", A("13:30"), A("14:30"), 170), ("marsh", A("13:30"), A("14:30"), 160), ("raith", A("13:30"), A("14:30"), 100), ("a_mcc", A("13:30"), A("14:00"), 10),
        ("veatch", A("13:30"), A("14:30"), 200), ("mcdowell", A("13:30"), A("14:30"), 230), ("buckland", A("13:30"), A("14:30"), 60), ("a_sher", A("11:00"), A("11:20"), 10),
        ("mcarthur", A("14:16"), A("14:45"), 200), ("a_whlw", A("10:00"), A("16:30"), 63), ("williams", A("10:00"), A("12:30"), 160), ("lauman", A("15:01"), A("15:30"), 70),
        ("stewart", A("09:00"), A("09:40"), 127), ("stephens", A("14:30"), A("14:45"), 171), ("gladden", A("10:00"), A("10:30"), 129), ("jackson", A("14:15"), A("14:30"), 100),
        ("trabue", A("17:30"), A("18:00"), 100), ("bowen", A("14:15"), A("14:45"), 200), ("statham", A("15:00"), A("16:00"), 200),
        ("smith_ml", B("12:00"), B("14:00"), 12), ("thayer", B("12:00"), B("14:00"), 62), ("a_lw", B("05:40"), B("06:30"), 6),
        ("hazen", B("12:30"), B("14:00"), 106), ("bruce", B("12:30"), B("14:00"), 18), ("boyle", B("13:00"), B("14:00"), 63),
        ("a_mend", B("08:00"), B("09:30"), 6), ("a_bart", B("10:30"), B("11:00"), 2), ("a_terr", B("08:00"), B("09:30"), 14),
        ("trabue", B("11:01"), B("11:30"), 200), ("bowen", B("13:00"), B("14:00"), 104), ("statham", B("12:00"), B("14:00"), 150)):
    lose(id, t0, t1, n)

# Each brigade's killed, wounded and missing over both days, from the Staff Ride Handbook's appendices (Bruce's from
# the Official Records); every unit's losses above add up to its row [note 2.1 to 2.3]
ROW = dict(hare=580, marsh=585, raith=535, a_mcc=40, tuttle=858, mcarthur=580, sweeny=1247, a_whlw=63, smith_ml=132, thayer=122, whittlesey=35, a_lw=6,
           williams=687, veatch=630, lauman=458, a_hurl=94, mcdowell=651, stuart=550, hildebrand=356, buckland=313, a_sher=30, peabody=721, miller=450,
           ammen=130, hazen=406, bruce=178, boyle=263, ws_smith=192, a_mend=6, a_bart=2, rousseau=311, kirk=346, gibson_u=247, a_terr=14, wagner=4,
           russell=609, stewart=517, johnson=740, stephens=491, gibson_r=682, anderson=434, pond=594, gladden=829, chalmers=445, jackson=644, shaver=693,
           cleburne=1043, wood=745, trabue=800, bowen=624, statham=809)
SHORT = {id: n - sum(x for _, _, x in LOSS.get(id, [])) for id, n in ROW.items()}
assert not any(SHORT.values()), ({k: v for k, v in SHORT.items() if v}, "losses that do not add up to the note's")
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

# ==== CHAPTERS: (time, title, text, camera centre, metres across, playback speed, when) ====
# `when` holds a clock time the sources record. Quotation marks only round words the note quotes. Where the clocks
# differ the story says "about"; Johnston's wound, the gunboats and the Sunken Road follow the note's cautions (6.3).
CHAPTERS = [
    (A("04:30"), "Pittsburg Landing", "Sunday 6 April 1862. Five divisions of Grant's Army of the Tennessee, 39,830 men present for duty, lie in their camps on the plateau above Pittsburg Landing, with the Tennessee River behind them and Owl, Snake and Lick creeks round the rest. Nobody has dug a trench. Grant is at Savannah, eight miles down the river, and Lew Wallace's division is camped from Crump's Landing to Adamsville, off this map. In the woods to the south Albert Sidney Johnston's Army of the Mississippi, 43,968 men, has formed across the Corinth road in four lines: Hardee in front, Bragg 800 yards behind, Polk and Breckinridge in column behind them.", (0, 0), 7000, 30, "before dawn"),
    (A("04:55"), "First shots in Fraley Field", "Major Powell's patrol, five companies of the 25th Missouri and 12th Michigan, left Peabody's camp at 3. At 4:55 by Reed, a quarter to five by the Staff Ride Handbook, it is fired on part way across Fraley Field by Hardcastle's 3rd Mississippi battalion, the skirmishers in front of Wood's brigade. The two trade fire for an hour from the east side of the field, in the twilight before a 5:40 sunrise. About half past five Johnston orders the general advance: 'Tonight, we will water our horses in the Tennessee River.'", (-1400, -1550), 1600, 120, "4:55 AM"),
    (A("06:30"), "The lines step off", "At half past six Powell sees cavalry on his left and pulls back, and the general Confederate advance begins. Hardee's line of four brigades, Cleburne, Wood, Shaver and Gladden, 2.8 km from end to end, comes north through the woods; Bragg's five follow. Colonel Moore takes the 21st Missouri out to meet Powell and crosses Seay Field, where Shaver's brigade fires on him from the west side; Moore is wounded and falls back. At 7:04 the head of Polk's column passes Beauregard's headquarters at the forks of the Bark road.", (-1300, -1900), 3600, 60, "6:30 AM"),
    (A("07:30"), "Peabody's ridge", "Peabody forms the 25th Missouri and 12th Michigan on a slight ridge south of his camps, and Shaver and the right of Wood's brigade come at him, Swett's battery up on Shaver's right. Miller has his brigade on the south side of Spain Field. About 8, by Reed, Peabody is back on his camp line.", (-450, -1250), 2200, 60, "about 7:30"),
    (A("08:00"), "Rhea Field", "About 7 Sherman rode to the 53rd Ohio's line in Rhea Field as Cleburne's right attacked; his orderly was killed and he was hit in the hand. Cleburne's brigade splits on the stream, and the 6th Mississippi and 23rd Tennessee go into the field three times against the 53rd Ohio and Waterhouse's battery and are thrown back each time; the 6th Mississippi loses 300 of its 425. West of the church Buckland throws back Cleburne's left. Anderson attacks up the Corinth road at half past eight, Russell through Rhea Field at a quarter to nine.", (-1100, -650), 2000, 60, "about 8 AM"),
    (A("09:00"), "Spain Field", "Gladden reached Spain Field at 8 and fell into disorder in the swampy ground under Miller's fire. About half past eight a shell nearly took off Gladden's left arm and Adams took the brigade; Chalmers came up on its right, and on Miller's left the 15th Michigan stood with no cartridges. Hardee ordered a charge on Peabody, who, wounded four times, was shot dead on his horse. At 9 both camps are lost and Prentiss's division is 'shattered and streaming north'; Hickenlooper loses two guns. Johnston rides into Miller's camp and takes a tin cup as his share of the spoils. Grant reaches the landing from Savannah.", (150, -1100), 2400, 60, "9 AM"),
    (A("10:00"), "Shiloh Church", "In Rhea Field the 53rd Ohio had already gone for Lost Field when its colonel called 'Retreat and save yourselves!' At half past nine Anderson, Russell and Cleburne attacked together. Russell's 12th and 13th Tennessee swing round Hildebrand's left, and the 57th Ohio, then the 77th, break. Waterhouse loses three guns by Reed, four by the Staff Ride Handbook. At 10 Sherman orders his division back to the Hamburg and Purdy road, and Raith, posted behind Hildebrand, holds the Confederates for a time.", (-950, -200), 2200, 60, "10 AM"),
    (A("10:30"), "The Sunken Road", "W. H. L. Wallace had Tuttle and Sweeny on the road by 9, and at 10 they were in position behind a brush-covered fence: Tuttle's four Iowa regiments along the Sunken Road east of Duncan Field, Sweeny's 58th and 7th Illinois on his right. Prentiss's survivors fill the gap to Hurlbut; the 23rd Missouri joined him about half past nine to make about 1,000 men. At half past ten Cheatham sends Stephens's brigade across Duncan Field at the road. It gets half way and is driven back. On Hurlbut's left McArthur forms east of the Peach Orchard.", (350, 100), 2000, 30, "10:30 AM"),
    (A("11:00"), "The crossroads", "Sherman and McClernand have made a second line on the Hamburg and Purdy road while the Confederate attack stalled for about 30 minutes in the plundered camps; Behr's battery galloped through Buckland's men and was lost. At 11 Anderson, Cleburne, Russell and Johnson attack Sherman and McClernand's right, Shaver and Wood McClernand's left. Stewart with the 4th Tennessee takes a gun of McAllister's battery in Review Field. Wood breaks Marsh and takes Burrows's battery, Shaver breaks Hare, and Raith is shot in the leg and left behind. Bushrod Johnson is wounded near the church.", (-650, 250), 2200, 30, "11 AM"),
    (A("11:15"), "Stuart on the far left", "At half past nine Bragg's engineer Lockett told Johnston that a Union 'division' stood on the far left, and Johnston sent Jackson and Chalmers round to the right by the Bark road; they have been formed with a battery since 10. About a quarter past eleven they attack Stuart's brigade, alone on the far left, on the line from McCuller's Field to Larkin Bell Field. The 71st Ohio breaks at once. The 55th Illinois and 54th Ohio fall back to a ridge behind their camps and hold it until about 2.", (1700, -1050), 2000, 60, "about 11:15"),
    (A("12:15"), "Grant at the Sunken Road", "By 11:20 the Confederates held the Hamburg and Purdy road, and McDowell, cut off at Ben Howell Field by Pond, had gone back north. At half past eleven about 3,500 men of Shaver's brigade and parts of Cleburne's, Wood's and Stewart's attacked the Sunken Road and stalled at the edge of the field. At noon Bragg sent Gibson's brigade at it through a thicket, and it was blasted at close range. At a quarter past twelve Grant visits Prentiss and tells him to 'maintain that position at all hazards'. Gibson will go in four times; in the second the leaves catch fire and wounded men burn.", (420, 50), 1700, 30, "12:15 PM"),
    (A("12:30"), "The counter-attack from Jones Field", "McDowell joined McClernand at half past eleven, and the two divisions formed again in Jones Field. At half past twelve, noon by Reed, Sherman and McClernand counter-attack, drive the Confederates out of Marsh's camp and halt at Woolf Field; McClernand retakes his 2nd Brigade's camp and takes Cobb's Kentucky battery. Trabue, who passed the church about half past eleven, Anderson, Johnson and Stewart hold them there. At the Sunken Road Gibson's third attack goes in at 1, and Major Powell of the dawn patrol is mortally wounded. Buell lands about 1, by the Staff Ride Handbook, and meets Grant.", (-650, 700), 2600, 60, "12:30 PM"),
    (A("14:00"), "The Peach Orchard", "Bowen and Jackson pushed McArthur to the north-east corner of the Peach Orchard at half past twelve. About half past one Breckinridge told Johnston his men would not charge, and Johnston rode along Bowen's line touching the bayonets with his tin cup. At 2 Stephens, Statham, Bowen, Jackson and Chalmers attack together, Johnston, Breckinridge and Governor Harris leading. Stephens is driven back; Statham pushes Hurlbut; Bowen and Jackson break Stuart's men and turn McArthur. Gibson's fourth attack fails. Sherman and McClernand, near breaking, fall back to Jones Field.", (1150, -600), 2200, 30, "2 PM"),
    (A("14:30"), "Johnston dies", "About a quarter past two Harris saw Johnston reel in the saddle. He was hit behind the right knee by a ball of unknown origin; when, no one knows. Carried to the cover of a gully, he dies about half past two. Maney takes the 1st, 9th and 19th Tennessee across the Peach Orchard and breaks the line, and Williams's brigade, under Pugh, goes back. Stuart's brigade, out of ammunition, has been ordered off. Shaver attacks the Sunken Road and is repulsed, and McClernand crosses Tilghman Branch to the Cavalry Field line. At the landing Grant tells Webster to lay out a last line.", (1000, -300), 2600, 30, "2:30 PM"),
    (A("15:30"), "The guns gather at Duncan Field", "Hurlbut fell back about 3 to Wicker Field and then to his camps, and Anderson's attack on the Sunken Road, the eighth and last by infantry, failed. At the crossroads Beauregard learns that he commands. Ruggles reached Duncan Field about 3, and from half past three officers mass guns on its west side. With Hurlbut gone, Prentiss's left flank is open. From 2:50 to 3:50 the gunboat Tyler, a mile above the landing, fires on the batteries on the Union left.", (950, 250), 3600, 60, "3:30 PM"),
    (A("16:30"), "The Hornets' Nest breaks", "At 4 Prentiss swung his line back to face east, Hurlbut reached the siege guns, and Lexington joined Tyler three-quarters of a mile above the landing. By half past four more than fifty guns stand on the west side of Duncan Field, and a general attack strikes the Sunken Road. Sweeny's regiments go first. W. H. L. Wallace orders his division out and is shot through the head; four of his regiments never get the order. On the far left Pond and Wharton charge the line east of Tilghman Branch and are driven off; Pond's Louisianans, in blue, are fired on by their own side.", (700, 700), 4000, 30, "4:30 PM"),
    (A("17:30"), "Hell's Hollow", "Prentiss ordered a retreat at 5, and Tuttle got the 2nd and 7th Iowa out. At half past five the Confederate wings close behind the line in Hell's Hollow. The 14th Iowa and 18th Missouri give up first, then the 23rd Missouri, the 58th Illinois and the 8th and 12th Iowa, and Prentiss gives his sword to Colonel Rankin of the 9th Mississippi: approximately 2,200 men. The Sunken Road line has bought Grant valuable time.", (700, 520), 1600, 30, "5:30 PM"),
    (A("18:00"), "The last line and Dill Branch", "Webster has 52 guns in line along the north rim of Dill Branch, the siege guns at its centre, and Sherman and McClernand hold the Hamburg and Savannah road. Ammen's brigade of Nelson's division has begun to cross: about 600 men stand in front of the log house. At 5:35 both gunboats open off the mouth of the ravine. Chalmers and Jackson go down into Dill Branch and up its north side into the guns and the shells, and come back; Jackson's men have no cartridges. Bragg said the shells 'passed over'; Lieutenant Colonel Venable of the 5th Tennessee found them 'unbearable'. Shortly after 6 Beauregard calls off the fighting. Bragg: 'My God, my God, it is too late!'", (1500, 1250), 2400, 30, "6 PM"),
    (A("19:15"), "Rain, and Buell's boats", "Lew Wallace's division, which marched at noon by the wrong road and was turned round at 2, comes down the River road and bivouacs facing west. By 9 all of Nelson's division is across, Crittenden's by 11, and up to 10,000 Union stragglers crowd under the bluff. Tyler throws a shell every ten minutes toward the Confederate right. At 10 the rain comes down in torrents. Beauregard sleeps in Sherman's tent by the church, and Pond, who did not get the word, stays west of Tilghman Branch. Forrest's scouts, in captured blue overcoats, watch Buell's men land; no general will hear the report. Grant spends the night under a tree by the landing. Sherman remembered saying: 'Well, Grant, we've had the devil's own day, haven't we?' 'Yes ... lick 'em tomorrow though.'", (700, 1300), 4800, 300, "7:15 PM"),
    (B("05:00"), "Nelson advances", "Monday 7 April. The first of McCook's division landed about 4. At 5 Nelson's three brigades advance south from Dill Branch against pickets, half past five by Reed; at 7 Nelson halts at Cloud Field for Crittenden's two brigades to come up on his right. At daylight Lew Wallace's batteries open on Ketchum's battery across Tilghman Branch, and Grant orders him to attack.", (1100, 1200), 2800, 60, "5 AM"),
    (B("06:30"), "Lew Wallace crosses Tilghman Branch", "At half past six Wallace crosses Tilghman Branch: Smith from Perry Field, Thayer in echelon behind, Whittlesey on the right toward Owl Creek. Pond gives way and is sent to the rear.", (-50, 1950), 2200, 60, "6:30 AM"),
    (B("08:00"), "Wicker Field", "Nelson is in Wicker Field under artillery and musketry from Sarah Bell's field, and fights at long range for an hour and a half; Mendenhall's battery is lent to him. Rousseau's brigade of McCook's division forms on Crittenden's right in front of the 3rd Iowa's camp, Kirk behind him. In Jones Field Wood's 650 men and Gibson counter-attack Lew Wallace until Sherman comes up. The Confederate brigades are fragments mixed across the corps, each a few hundred men under whoever is present: Hardee has the right, Breckinridge the centre south of the Corinth road, Polk and Bragg the left. At half past ten Bragg orders Cleburne's 800 to attack; they are routed, and only 58 of the 15th Arkansas rally.", (400, 650), 3600, 60, "8 AM"),
    (B("11:00"), "Sarah Bell's field", "At 10 Buell's line went forward, Nelson to the north end of Sarah Bell's field and Crittenden to the Sunken Road, and at half past ten Grant's army moved forward en masse. At 11 Bruce and Ammen charge across Sarah Bell's field. Hazen's 41st Ohio takes and spikes a battery, holds it a few minutes and comes back in disorder to Wicker Field. Hardee's counter-attack, a makeshift brigade under Colonel Moore of the 2nd Texas, walks into Ammen's fire without skirmishers, and the 2nd Iowa comes up to Ammen near the river. Trabue, fighting Rousseau since 9, falls back.", (1050, -350), 2800, 60, "11 AM"),
    (B("13:30"), "Water Oaks Pond", "At noon the Confederates were out of Sarah Bell's field. Crittenden followed Trabue to the Hamburg and Purdy road and was shelled back to Duncan Field. Cheatham, come up from his bivouac, stopped Sherman and McClernand south of Jones Field with Shaver, and Bragg formed a line at Water Oaks Pond; for two hours Wallace, Sherman and McClernand fight it, Beauregard leading units in himself. At half past one McCook comes west from Duncan Field along the Corinth road into the flank of the line. Wood's brigade charges through the pond and is pushed back across it, and the 34th Illinois goes directly through the pond.", (-600, 450), 2200, 30, "1:30 PM"),
    (B("14:30"), "The retreat", "About 2 Beauregard ordered the retreat; a staff officer had likened the army to 'a lump of sugar thoroughly soaked with water'. Breckinridge forms the rear guard near the church. At half past two Union troops cross the Hamburg and Purdy road; Beauregard leads Pond's brigade in a last charge, and the 38th Tennessee charges at the church to cover the retreat. The army goes by three roads: the Corinth road past the church, the Eastern Corinth road past Spain Field, and Chalmers by Locust Grove Branch to the Bark road. Wood's Union division has landed, and only Wagner's brigade is engaged, for a few minutes.", (-600, -600), 4200, 120, "2:30 PM"),
    (B("17:00"), "The field abandoned", "The two days cost the Union 13,047 killed, wounded and missing, 10,944 of them in Grant's army, and the Confederates 10,699: 23,746 in all. Fallen Timbers, on the 8th, is off this map. By 4 Beauregard was across Shiloh Branch, Lew Wallace beyond it, and the Union divisions back in their camps, where they halted. By 5 the Confederates have abandoned the field, and Breckinridge's rear guard is at the forks of the Bark and Corinth roads for the night. Grant's army sleeps in the camps it was driven from on Sunday morning.", (0, 0), 7000, 60, "5 PM"),
]
# Each chapter as the narrator speaks it (docs/specs/narration.md, Period scripts): a spoken documentary story in the
# grave, unhurried voice of a Civil War veteran speaking from memory, grounded in the battle's record without reciting
# every brigade roster or footnote from `text`.
# Chapters whose line waits for the line before to end, so it is not cut off (docs/specs/narration.md, The line and
# its chapter). Their title and caption wait with it; the map does not.
JOINED = set()
# Chapters whose script is cut to fit its time on screen: it may leave a fact out, and never adds one.
BRIEF = set()

NARRATION = {
    "Pittsburg Landing": "Before dawn on Sunday, the sixth of April, five divisions of Grant's army lay in their camps on the plateau above Pittsburg Landing, with the Tennessee River at their backs and creeks round the rest. Nobody had dug a trench. Grant himself was at Savannah, eight miles down the river. In the woods to the south, Albert Sidney Johnston had nearly forty-four thousand men formed across the Corinth road in four lines, one behind another.",
    "First shots in Fraley Field": "A little before five, a Union patrol under Major Powell, sent out from Peabody's camp in the dark, ran into Hardcastle's Mississippi battalion in Fraley Field. The two traded fire for an hour in the twilight. About half past five, Johnston ordered the general advance: \"Tonight, we will water our horses in the Tennessee River.\"",
    "The lines step off": "At half past six, the whole Confederate army came north through the woods: Hardee's four brigades in a line the better part of two miles long, and Bragg's five behind them. Colonel Moore took the Twenty-first Missouri out to help Powell, and was wounded in Seay Field and fell back.",
    "Peabody's ridge": "Peabody formed two regiments on a slight ridge south of his camps, and Shaver's brigade came at him. By about eight, he was driven back onto his camp line.",
    "Rhea Field": "Near Shiloh Church, Sherman rode to his line in Rhea Field about seven as Cleburne attacked; his orderly was killed, and he was hit in the hand. Cleburne's brigade split on a stream. Three times, the Sixth Mississippi and the Twenty-third Tennessee went into the field against the Fifty-third Ohio and Waterhouse's battery, and three times they were thrown back. The Sixth Mississippi lost three hundred of its four hundred and twenty-five.",
    "Spain Field": "On Prentiss's front, Gladden's brigade fell into disorder in the swampy ground of Spain Field, and a shell nearly took off Gladden's arm. But Hardee ordered a charge, and Peabody, wounded four times, was shot dead on his horse. By nine o'clock both camps were lost, and Prentiss's division was streaming north. Johnston rode into a captured camp and took a tin cup as his share of the spoils. At the landing, Grant came up the river from Savannah.",
    "Shiloh Church": "At half past nine, three Confederate brigades struck Sherman's line together, and his regiments by the church began to break. At ten, Sherman ordered his division back to the Hamburg and Purdy road.",
    "The Sunken Road": "In the centre, W. H. L. Wallace posted his men behind a brush-covered fence along a farm road—the Sunken Road—with Prentiss's survivors, about a thousand men, holding the gap on their left. At half past ten, Stephens's brigade came across the open ground of Duncan Field. It got halfway, and was driven back. It was the first of eight attacks by infantry on that road.",
    "The crossroads": "Sherman and McClernand made a second line on the Hamburg and Purdy road, while the Confederate attack stalled for half an hour in the plundered camps. At eleven it came on again, and broke the line.",
    "Stuart on the far left": "Bragg's engineer told Johnston that a Union \"division\" stood on the far left. It was one brigade, Stuart's, alone. Johnston sent Jackson and Chalmers round by the Bark road to meet it, and about a quarter past eleven they struck. Stuart's men fell back to a ridge behind their camps and held it until about two.",
    "Grant at the Sunken Road": "At noon, Bragg sent Gibson's brigade at the Sunken Road through a thicket, and it was blasted at close range. A quarter of an hour later, Grant rode to Prentiss and told him to \"maintain that position at all hazards.\" Gibson would go in four times.",
    "The counter-attack from Jones Field": "Behind the broken Union right, Sherman and McClernand formed again in Jones Field, and at half past twelve they struck back, as far as Woolf Field, where they were held. At the Sunken Road the leaves had caught fire, and wounded men burned. Major Powell, whose patrol had fired the first shots at dawn, was mortally wounded there. About one o'clock, Buell landed and met Grant.",
    "The Peach Orchard": "On the Union left, by the Peach Orchard, Breckinridge told Johnston his men would not charge. Johnston rode along the line, touching the bayonets with his tin cup. At two o'clock five brigades went in together, Johnston and Breckinridge leading, and Stuart's men broke.",
    "Johnston dies": "About a quarter past two, Governor Harris saw Johnston reel in the saddle. A ball had struck him behind the right knee; no one knows whose, or when. Carried to the cover of a gully, he died about half past two. Maney's three Tennessee regiments broke the line across the Peach Orchard, and the Union left went back. At the landing, Grant told Webster to lay out a last line.",
    "The guns gather at Duncan Field": "Hurlbut fell back, and the eighth and last infantry attack on the Sunken Road failed. At the crossroads, Beauregard learned that the army was now his. Where the infantry could not carry the road, Confederate officers began to mass guns on the west side of Duncan Field. With Hurlbut gone, Prentiss's left lay open.",
    "The Hornets' Nest breaks": "At four, Prentiss swung his line back to face east. By half past four, more than fifty guns stood on the west side of Duncan Field, and a general attack struck the Sunken Road. W. H. L. Wallace ordered his division out and was shot through the head. Four of his regiments never got the order.",
    "Hell's Hollow": "Prentiss ordered a retreat at five, and two Iowa regiments got out. At half past five, the Confederate wings closed behind the rest in Hell's Hollow, and regiment after regiment gave up. Prentiss handed his sword to Colonel Rankin of the Ninth Mississippi—and with it, about twenty-two hundred men. Their stand on the Sunken Road had bought Grant time.",
    "The last line and Dill Branch": "Along the north rim of Dill Branch, Webster now had fifty-two guns in line, the big siege guns at the centre. The first of Buell's men, about six hundred of Ammen's brigade, stood in front of the log house, and both gunboats opened from the mouth of the ravine. Chalmers and Jackson went down into Dill Branch and up its far side, into the guns and the shells, and came back. Jackson's men had no cartridges left. Shortly after six, Beauregard called off the fighting. Bragg said: \"My God, my God, it is too late!\"",
    "Rain, and Buell's boats": "All night, Buell's army came over the river: Nelson's division by nine, Crittenden's by eleven. Forrest's scouts, in captured blue overcoats, watched them land; no general would hear the report. At ten the rain came down in torrents. Grant spent the night under a tree by the landing. Sherman remembered saying: \"Well, Grant, we've had the devil's own day, haven't we?\" \"Yes... lick 'em tomorrow though.\"",
    "Nelson advances": "Monday, the seventh of April. At five in the morning, Nelson's fresh brigades went forward from Dill Branch, Crittenden's coming up on his right. At daylight, Lew Wallace's division, which had marched the day before by the wrong road, opened its batteries across Tilghman Branch, and Grant ordered him to attack. This time, it was the Union army that came on.",
    "Lew Wallace crosses Tilghman Branch": "At half past six, Lew Wallace crossed Tilghman Branch with three brigades, and Pond's Confederates gave way before him.",
    "Wicker Field": "In Wicker Field, Nelson's men fought at long range for an hour and a half, and McCook's division came up on Crittenden's right. After Sunday's fighting, the Confederate brigades were fragments mixed across the corps, each a few hundred men under whoever was present. At half past ten, Bragg ordered Cleburne's eight hundred to attack. They were routed. Only fifty-eight men of the Fifteenth Arkansas rallied.",
    "Sarah Bell's field": "About ten, Buell's line went forward, and half an hour later Grant's whole army moved with it. At eleven, Ammen's and Bruce's brigades charged across Sarah Bell's field. A Union regiment took a battery, spiked it, held it a few minutes, and was driven back. A makeshift Confederate brigade counter-attacked with no skirmishers out, and walked straight into Ammen's fire. By noon the Confederates were out of the field.",
    "Water Oaks Pond": "Bragg made a stand at Water Oaks Pond. For two hours Grant's divisions fought that line, Beauregard leading units in himself. At half past one, McCook's division came west along the Corinth road into its flank. Wood's brigade charged through the pond, and was pushed back across it.",
    "The retreat": "About two, Beauregard ordered the retreat. One of his staff had likened the army to \"a lump of sugar thoroughly soaked with water.\" Breckinridge formed the rear guard near the church, and the army went off by three roads to the south.",
    "The field abandoned": "By five, the Confederates had abandoned the field. That night, Grant's army slept in the camps it had been driven from on Sunday morning.",
}
assert set(NARRATION) == {c[1] for c in CHAPTERS}, "every chapter has a narration script, and no script lacks a chapter"
assert JOINED <= set(NARRATION) and BRIEF <= set(NARRATION), "a joined or brief title that is not a chapter"
# Cues (ADR-0038): words of a chapter's line tied to the moment of the action they name, a sound, or both, in the order
# they are spoken. `at` is the words, and the cue's moment is the first of them. `t` is the time of the action, a key of
# `unit` above: while the line is read, the clock follows the voice to it. `sound` says what is heard, and `take` is the
# percussion or common library take that stands in for it until Dave auditions it.
# Moved to the narrator's order, all reconstructed moves between recorded times (see sources): on the 6th 07:35-08:43, 10:03-10:05, 10:33-10:55, 11:16-11:22, 12:16, 12:30-12:41, 14:04-14:56, 15:31-16:05, 16:34-16:40, 17:15-17:37, 18:06-18:14, 21:00; on the 7th 05:03-05:10, 06:45, 08:03, 11:21-11:44, 13:33-13:44.
P_ = "percussion/"
def cue(at_, t=None, unit=None, state=None, sound=None, take=None):
    c = dict(at=at_, t=fmt(sec(t)) if t else None, unit=unit, state=state, sound=sound, take=take + ".m4a" if take else None)
    return {k: v for k, v in c.items() if v is not None}
CUES = {
    "First shots in Fraley Field": [cue("ran into", A("04:55"), "powell", "skirmish"),
                                    cue("traded fire", A("04:56"), "hardcastle", "skirmish", sound="scattered rifle shots across the field, in the twilight", take=P_ + "scatter-3")],
    "The lines step off": [cue("came north", A("06:30"), "wood", "line"),
                           cue("wounded in Seay Field", A("06:50"), "shaver", "firing", sound="a brigade's musketry from the edge of the field", take="common/volley-5")],
    "Peabody's ridge": [cue("came at him", A("07:35"), "shaver", "line"), cue("driven back", A("07:45"), "peabody", "retreat")],
    "Rhea Field": [cue("Three times", A("08:08"), "cleburne", "charge"),
                   cue("Waterhouse's battery", A("08:27"), "a_sher", "firing", sound="a battery firing into the field", take=P_ + "gun-4"),
                   cue("thrown back", A("08:39"), "cleburne", "retreat", sound="the 53rd Ohio's volleys", take="common/volley-4")],
    "Spain Field": [cue("a shell nearly took off", sound="a shell bursting over the brigade", take="percussion/heavy-2"),
                    cue("ordered a charge", A("09:00"), "shaver", "charge"),
                    cue("shot dead", A("09:00:30"), "peabody", "firing", sound="a shot", take=P_ + "scatter-1"),
                    cue("both camps were lost", A("09:01"), "peabody", "rout"), cue("streaming north", A("09:10"), "miller", "rout")],
    "Shiloh Church": [cue("struck Sherman's line", A("10:01"), "raith", "firing", sound="three brigades' musketry at the church", take="common/volley-4"),
                      cue("began to break", A("10:03"), "hildebrand", "rout"), cue("ordered his division back", A("10:05"), "buckland", "retreat")],
    "The Sunken Road": [cue("Stephens's brigade came across", A("10:33"), "stephens", "charge"),
                        cue("driven back", A("10:42"), "stephens", "retreat", sound="volleys from behind the fence", take="common/volley-7")],
    "The crossroads": [cue("came on again", A("11:00"), "wood", "charge"),
                       cue("broke the line", A("11:01"), "wood", "charge", sound="musketry along the Hamburg and Purdy road", take="common/volley-5")],
    "Stuart on the far left": [cue("they struck", A("11:16"), "chalmers", "charge", sound="musketry on the far left, off by Lick Creek", take="common/volley-1"),
                               cue("fell back", A("11:22"), "stuart", "retreat")],
    "Grant at the Sunken Road": [cue("blasted at close range", A("12:16"), "gibson_r", "retreat", sound="volleys at close range", take="common/volley-7")],
    "The counter-attack from Jones Field": [cue("struck back", A("12:30"), "buckland", "line"),
                                            cue("were held", A("12:41"), "buckland", "firing", sound="two divisions' musketry", take="common/volley-4")],
    "The Peach Orchard": [cue("five brigades went in together", A("14:00"), "statham", "charge"),
                          cue("Stuart's men broke", A("14:05"), "stuart", "retreat", sound="musketry as the line breaks", take="common/volley-7")],
    "Johnston dies": [cue("Maney's three Tennessee regiments", A("14:36"), "stephens", "charge", sound="three regiments' volleys in the orchard", take="common/volley-5"),
                      cue("went back", A("14:44"), "williams", "retreat")],
    "The guns gather at Duncan Field": [cue("fell back", A("15:31"), "lauman", "retreat"), cue("mass guns", A("15:44"), "ca_polk", "column")],
    "The Hornets' Nest breaks": [cue("fifty guns", A("16:31"), "ca_rug1", "firing", sound="more than fifty guns firing together", take=P_ + "gun-5"),
                                 cue("struck the Sunken Road", A("16:34"), "shaver", "charge", sound="a general attack's musketry", take="common/volley-5"),
                                 cue("ordered his division out", A("16:38"), "sweeny", "retreat"),
                                 cue("shot through the head", A("16:40"), "a_whlw", "retreat", sound="a shot", take=P_ + "scatter-2")],
    "Hell's Hollow": [cue("closed behind", A("17:33"), "shaver", "firing", sound="musketry closing in on the hollow", take="common/volley-4"),
                      cue("gave up", A("17:35"), "tuttle", "surrender"), cue("handed his sword", A("17:37"), "prentiss", "surrender")],
    "The last line and Dill Branch": [cue("the big siege guns", A("18:01"), "a_siege", "firing", sound="20-pounder Parrotts firing", take="percussion/gun-6"),
                                      cue("both gunboats opened", A("18:04"), "tyler", "firing", sound="the gunboats' heavy guns", take=P_ + "heavy-2"),
                                      cue("went down into Dill Branch", A("18:06"), "chalmers", "charge"),
                                      cue("into the guns", A("18:10"), "a_siege", "firing", sound="the guns on the rim firing into the ravine", take=P_ + "gun-6"),
                                      cue("came back", A("18:14"), "chalmers", "rout")],
    "Rain, and Buell's boats": [cue("by nine", A("20:30"), "hazen", "column"), cue("by eleven", A("21:00"), "boyle", "column"),
                                cue("the rain came down in torrents", sound="rain coming down in torrents", take="percussion/rain-1")],
    "Nelson advances": [cue("went forward from Dill Branch", B("05:03"), "ammen", "line"), cue("Crittenden's coming up", B("05:10"), "boyle", "column"),
                        cue("opened its batteries", B("05:40"), "a_lw", "firing", sound="batteries opening across the branch", take=P_ + "gun-4")],
    "Lew Wallace crosses Tilghman Branch": [cue("crossed Tilghman Branch", B("06:30"), "smith_ml", "line"), cue("gave way", B("06:45"), "pond", "retreat")],
    "Wicker Field": [cue("fought at long range", B("08:01"), "bruce", "firing", sound="musketry and guns at long range", take="common/volley-1"),
                     cue("McCook's division came up", B("08:03"), "kirk", "column")],
    "Sarah Bell's field": [cue("charged across Sarah Bell's field", B("11:00"), "bruce", "charge"),
                           cue("took a battery", B("11:12"), "hazen", "firing", sound="musketry at the battery", take="common/volley-7"),
                           cue("driven back", B("11:20"), "hazen", "rout"), cue("counter-attacked", B("11:21"), "jackson", "charge"),
                           cue("walked straight into", B("11:28"), "jackson", "rout", sound="Ammen's volleys", take="common/volley-4"),
                           cue("out of the field", B("11:44"), "stephens", "line")],
    "Water Oaks Pond": [cue("came west", B("13:33"), "gibson_u", "column"),
                        cue("Wood's brigade charged", B("13:40"), "wood", "charge", sound="musketry at the pond", take="common/volley-5"),
                        cue("pushed back", B("13:44"), "wood", "retreat")],
    "The retreat": [cue("ordered the retreat", B("14:31"), "russell", "retreat"), cue("formed the rear guard", B("14:45"), "trabue", "line"),
                    cue("went off by three roads", B("14:50"), "chalmers", "retreat")],
}
assert set(CUES) <= set(NARRATION), "cues for a chapter that is not one"
events = [dict(t=t, title=a, text=b, narration=NARRATION[a], **({"joined": True} if a in JOINED else {}), **({"brief": True} if a in BRIEF else {}),
               at=list(at_), view=v, speed=s, **({"when": w} if w else {}), **({"cues": CUES[a]} if a in CUES else {})) for t, a, b, at_, v, s, w in CHAPTERS]
for e in events:  # without `when` the card speaks the nearest hour (app.js chapterWhen), so it must be near the frame's clock
    s = sec(e["t"]) % 86400; hh = [n % 12 or 12 for n in (int(s // 3600), int(s // 3600) + 1)]; num = re.search(r"\d+", e.get("when", ""))
    assert not num or int(num[0]) in hh, (e["t"], e["when"], "the card's hour is not the frame's")
    assert "when" in e or abs(s - math.floor(s / 3600 + 0.5) * 3600) <= 15 * 60, (e["t"], e["title"], "give it a when")
    assert e["speed"] in (1, 2, 5, 10, 20, 30, 60, 120, 300, 600, 1800, 3600, 7200), (e["title"], e["speed"], "not a speed the menu offers (sim.js SPEEDS)")
    assert on_map(e["at"], 500 if e["view"] < 2 * HALF_EXTENT else -1), (e["title"], e["at"])
assert [sec(e["t"]) for e in events] == sorted(sec(e["t"]) for e in events)

OUTCOME = {"result": "Union victory: on the second day the Confederates gave up the field and withdrew down the Corinth road", "losses": [
    ["union", "13,047: 1,754 killed, 8,408 wounded, 2,885 missing. Grant's Army of the Tennessee 10,944 of them, Buell's Army of the Ohio 2,103. W. H. L. Wallace mortally wounded; Prentiss and about 2,200 men taken in Hell's Hollow; Sherman wounded in the hand."],
    ["confederate", "10,699: 1,728 killed, 8,012 wounded, 959 missing. Albert Sidney Johnston killed; Gladden mortally wounded; Hardee, Bowen and Bushrod Johnson among the wounded. The return leaves out the cavalry and the 47th Tennessee."]],
    "note": "One modern estimate puts the losses near 14,500 Union and 12,000 Confederate. 23,746 killed, wounded and missing in all. The sources' clocks disagree by up to an hour, and the story says 'about' where they do."}
SOURCES = [
    "Jeffrey J. Gudmens and the Staff Ride Team, <i>Staff Ride Handbook for the Battle of Shiloh, 6-7 April 1862</i> (Fort Leavenworth: Combat Studies Institute Press, 2005), <a href='https://www.govinfo.gov/content/pkg/GOVPUB-D110-PURL-LPS59543/pdf/GOVPUB-D110-PURL-LPS59543.pdf' target='_blank'>govinfo.gov</a>: the stands and their times, the sketch maps, both orders of battle with strengths and losses, and the quotations.",
    "D. W. Reed, <i>The Battle of Shiloh and the Organizations Engaged</i> (Shiloh National Military Park Commission, 1902, revised 1909), <a href='https://archive.org/details/battleofshilohor00reed' target='_blank'>archive.org</a>: the position and time of each division and brigade from the park's tablets. Read through a summariser; its times and numbers are as that gave them.",
    "<i>The War of the Rebellion: Official Records</i>, Series I, Vol. 10, Part 1 (1884), pp. 98 to 135: the Union return of casualties, the field returns and Grant's report. <i>Official Records of the Union and Confederate Navies</i>, Series I, Vol. 22: the reports of Lt. William Gwin of the Tyler and Lt. James W. Shirk of the Lexington, for the gunboats' stations and times.",
    "American Battlefield Trust, five Shiloh maps by Steven Stanley, used to place lines between the anchors, not reproduced. Wikipedia, 'Battle of Shiloh' and its orders of battle (read 28 November 2026), for times from Larry J. Daniel, <i>Shiloh</i> (1997), and O. Edward Cunningham, <i>Shiloh and the Western Campaign of 1862</i> (2009). National Park Service, Shiloh National Military Park.",
    "Places and ground: OpenStreetMap contributors (ODbL) for the headquarters monuments, the fields the park keeps open on their 1862 lines, the roads, the creeks and the ponds; Locust Grove Branch is traced from the ground. Terrain: " + T["source"] + ", 10 m, sampled to 17.5 m; the Tennessee is at today's regulated level. Sunrise 5:40 and sunset 6:25 from the NOAA formulae, local mean time.",
    "What is reconstructed: the Union camps and the Confederate lines of 5 April, placed from the headquarters monuments and Reed's words to 200 or 250 m; Polk's and Bragg's brigade strengths, split from their division totals; the moves between recorded times, and Monday's Confederate line, whose brigades were fragments mixed across the corps; Monday's strengths, about 45% of Sunday's for the Confederates (Cleburne's 800, Wood's 650 and Gladden's 224 are recorded) and half for Grant's five divisions; the rallied line Prentiss held from half past nine, drawn as one unit of about 1,000; the 21st Missouri's sortie and the 81st Ohio, not drawn apart; the batteries grouped by division and corps, and the strengths the sources do not give: Prentiss's batteries 250, the siege guns 150, Webster's batteries 300, each gunboat 100, each Confederate corps's guns 320 to 480 and Ruggles's massed line 520 in each half, Gage's battery 80, and the cavalry, Wharton's and Forrest's 1,000 each and Clanton's 800; the gunboats drawn as batteries on the water.",
]

battle = dict(
    id="shiloh", name="Shiloh", date="1862-04-06", dateText="6 and 7 April 1862",
    place="Pittsburg Landing, on the Tennessee River, Tennessee",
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
