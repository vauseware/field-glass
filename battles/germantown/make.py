# Builds battles/germantown/battle.json and resamples terrain.json once. Run from the repo root: python3 battles/germantown/make.py
# Local metres from 40.0500N 75.1750W (x east, y north). The 9 km square holds Germantown Road from the top of Chestnut
# Hill (-2827,3009) through Mount Airy, the Chew house (-632,-381) and Market Square (206,-1737) to the lower town; the
# Wissahickon gorge and its mouth on the Schuylkill, where Armstrong came down the Ridge road; the Limekiln road and
# Luken's Mill, where Greene came in; and the Old York road on the east edge. Places are kept in latitude and longitude
# and converted once. Every fact is from the research note on issue #174, which read its sources through search
# summaries; the strengths below division level are derived from the column totals and good to about a third.
import json, math, re
HERE = "battles/germantown/"
LAT0, LON0 = 40.05, -75.175
KX, KY = 111320 * math.cos(math.radians(LAT0)), 111320  # tools/fetch_terrain.py's metres per degree
def M(lat, lon): return (round((lon - LON0) * KX), round((lat - LAT0) * KY))

# ---- terrain: undo the export's north-south squeeze ----
# The 3DEP service widened the request's latitude span to keep square pixels in degrees, so the fetched rows span
# ±HALF/cos(lat) metres north-south, not ±HALF. Checked against 49 of the service's own point values: a mean error of
# 10.9 m as fetched and 0.5 m after this resample. The rows are resampled once, linearly, and the file marked.
T = json.load(open(HERE + "terrain.json"))
COLS, SP = T["cols"], T["spacing"]; HALF = COLS * SP / 2
RESAMPLED = "rows resampled to true north-south metres by battles/germantown/make.py (the export spans ±HALF/cos(lat))"
if T.get("resampled") != RESAMPLED:
    S, Z0, out = 1 / math.cos(math.radians(T["origin"]["lat"])), T["z"], []
    for r in range(COLS):
        f = (HALF - (HALF - (r + 0.5) * SP) / S) / SP - 0.5; r0 = max(0, min(COLS - 2, math.floor(f))); w = f - r0
        out += [round(Z0[r0 * COLS + c] * (1 - w) + Z0[(r0 + 1) * COLS + c] * w, 2) for c in range(COLS)]
    T["z"], T["resampled"] = out, RESAMPLED
    json.dump(T, open(HERE + "terrain.json", "w"))
WATER = 5.5  # the Schuylkill is 3.3 m in the grid; nothing else in the frame is below 9 m
def z(x, y):
    c, r = int((x + HALF) / SP), int((HALF - y) / SP)
    return T["z"][r * COLS + c] if 0 <= c < COLS and 0 <= r < COLS else 999
def wet(p): return z(*p) <= WATER

# ---- geography: places ----
PLACES = {
    'chestnut_hill': (40.07703, -75.20818),  # Germantown Ave at Bethlehem Pike
    'allen': (40.06194, -75.19167),          # the Lutheran Seminary on the site of Allen's house, Mount Airy; 200 m
    'cliveden': (40.04658, -75.18242),       # the marker in front of the Chew house
    'market': (40.03440, -75.17258),         # the Market Square marker
    'grumblethorpe': (40.03197, -75.16835),  # Agnew's quarters
    'york_5501': (40.03722, -75.14450),      # the Old York Road marker at 5501
}
P = {k: M(*v) for k, v in PLACES.items()}
CH, ALLEN, CLIV, MS, GRUM = P['chestnut_hill'], P['allen'], P['cliveden'], P['market'], P['grumblethorpe']
BILLMEYER = (-700, -280)   # 6505 Germantown Ave, a block up the avenue from the Chew house
BRETHREN = (-800, -150)    # the Church of the Brethren site north of Sharpnack Street, where Nash was struck
LUKENS = (1384, -1474)     # the DEM's Wingohocking 1.2 km from Market Square, "three quarters of a mile along Church Lane"
VANDERIN = (-2486, -3746)  # the DEM's Wissahickon 300 m above its mouth, where the Ridge road crosses

# ---- geography: lines ----
# Creeks: D8 flow paths on the resampled grid (priority-flood fill), every fourth cell. The Wingohocking has been in a
# sewer since 1879 to about 1928; its valley is still in the grid.
WISSAHICKON = [(-4331, 3319), (-4219, 3049), (-4106, 2779), (-4264, 2509), (-4129, 2239), (-3904, 1969), (-3971, 1721), (-4084, 1496), (-3971, 1226), (-3836, 956),
               (-3679, 686), (-3634, 416), (-3409, 146), (-3296, -124), (-3139, -394), (-3161, -664), (-3049, -934), (-2936, -1204), (-2711, -1474), (-2531, -1699),
               (-2284, -1541), (-2149, -1766), (-2036, -2014), (-1969, -2284), (-1834, -2509), (-1564, -2509), (-1699, -2779), (-1946, -2981), (-2149, -3251), (-2261, -3521),
               (-2486, -3746), (-2689, -3904), (-2711, -3971)]
CRESHEIM = [(-956, 3431), (-821, 3161), (-934, 2891), (-1114, 2621), (-1316, 2396), (-1474, 2149), (-1721, 1924), (-1969, 1676), (-2149, 1474), (-2239, 1204), (-2284, 934),
            (-2351, 664), (-2621, 461), (-2891, 394), (-3161, 281), (-3341, 101)]
WINGOHOCKING = [(-1024, 1204), (-776, 1339), (-506, 1159), (-259, 956), (-101, 686), (-34, 416), (101, 169), (259, -101), (371, -371), (506, -641), (461, -911), (461, -1181),
                (574, -1406), (844, -1451), (1114, -1429), LUKENS, (1654, -1496), (1654, -1744), (1721, -2014), (1856, -2284), (2036, -2554), (2171, -2824), (2441, -2959),
                (2711, -2959), (2981, -3004), (3251, -3229), (3499, -3296), (3769, -3296), (4039, -3499), (4219, -3769), (4421, -3949), (4489, -3971)]
# Roads: Germantown Road through its anchors; the rest placed from the note's descriptions, 300 to 400 m.
GT_NW, GT_SE, BETH_N, LIME_N, YORK_N = (-4500, 4250), (2659, -4500), (-2550, 4500), (1150, 4500), (4100, 4500)
GERMANTOWN = [GT_NW, CH, ALLEN, CLIV, MS, GRUM, GT_SE]
BETHLEHEM = [CH, (-2650, 3800), BETH_N]
LIMEKILN = [LIME_N, (1250, 1500), LUKENS]
YORK = [YORK_N, (3300, 1500), P['york_5501'], (2300, -4500)]
CHURCH = [MS, (800, -1560), LUKENS, (2000, -1460), P['york_5501']]
SCHOOL = [MS, (-2300, -3650)]
RIDGE = [(-4500, -1900), (-3600, -2700), (-2900, -3450), VANDERIN, (-2000, -4100), (-1700, -4500)]
def label_on(pts, i, off=90):  # a label beside segment i of a line, along it, `off` metres to its right-hand side
    a, b = pts[i], pts[i + 1]; d = math.dist(a, b); ux, uy = (b[0] - a[0]) / d, (b[1] - a[1]) / d
    if ux < 0: ux, uy, off = -ux, -uy, -off
    m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    return dict(at=[round(m[0] + off * uy), round(m[1] - off * ux)], rot=round(math.degrees(math.atan2(uy, ux))))
def strip(a, b, side, near=70, far=330):  # a field beside the road from a to b, on its left (side 1) or right (side -1)
    d = math.dist(a, b); nx, ny = -(b[1] - a[1]) / d * side, (b[0] - a[0]) / d * side
    return [(round(a[0] + nx * near), round(a[1] + ny * near)), (round(b[0] + nx * near), round(b[1] + ny * near)),
            (round(b[0] + nx * far), round(b[1] + ny * far)), (round(a[0] + nx * far), round(a[1] + ny * far))]
FIELDS = [strip(p, q, s) for p, q in ((ALLEN, CLIV), (CLIV, MS), (MS, GRUM)) for s in (1, -1)] + [strip(CH, ALLEN, s, 70, 260) for s in (1, -1)]
features = [
    dict(type="creek", name="Wissahickon Creek", pts=WISSAHICKON, **label_on(WISSAHICKON, 12, -110)),
    dict(type="creek", name="Cresheim Creek", pts=CRESHEIM, **label_on(CRESHEIM, 7, 90)),
    dict(type="creek", name="Wingohocking Creek (in a sewer since 1879)", pts=WINGOHOCKING, **label_on(WINGOHOCKING, 22, 110)),
    dict(type="road", name="Germantown Road", pts=GERMANTOWN, **label_on(GERMANTOWN, 2, -120)),
    dict(type="road", name="Bethlehem road", pts=BETHLEHEM), dict(type="road", name="Limekiln road", pts=LIMEKILN, **label_on(LIMEKILN, 0, 110)),
    dict(type="road", name="Old York road", pts=YORK, **label_on(YORK, 0, 110)), dict(type="road", name="Church Lane", pts=CHURCH, **label_on(CHURCH, 3, -90)),
    dict(type="road", name="School House Lane", pts=SCHOOL, **label_on(SCHOOL, 0, 90)), dict(type="road", name="Ridge road", pts=RIDGE, **label_on(RIDGE, 0, 110)),
    dict(name="Chestnut Hill", at=[CH[0] + 260, CH[1] + 40]), dict(name="Mount Airy, Allen's house (about here)", at=[ALLEN[0] - 120, ALLEN[1] + 110]),
    dict(name="the Chew house", at=[CLIV[0] + 170, CLIV[1] - 40]), dict(name="Billmeyer house", at=[BILLMEYER[0] - 190, BILLMEYER[1] + 30]),
    dict(name="Market Square", at=[MS[0] + 190, MS[1] - 30]), dict(name="Grumblethorpe", at=[GRUM[0] + 190, GRUM[1] - 40]),
    dict(name="Luken's Mill (about here)", at=[LUKENS[0] + 30, LUKENS[1] - 110]), dict(name="Vanderin's mill (about here)", at=[VANDERIN[0] + 330, VANDERIN[1] + 30]),
    dict(name="to Whitemarsh Church and the Skippack road", at=[BETH_N[0] + 60, BETH_N[1] - 300], rot=-80),
    dict(name="to Philadelphia, 6 miles", at=[GT_SE[0] - 420, GT_SE[1] + 420], rot=-50),
    dict(name="Schuylkill River", at=[-3800, -3130], rot=-41),
]
for f in features:
    if f.get("name") and "at" in f and f["name"] != "Schuylkill River": assert not wet(f["at"]), (f["name"], f["at"], "a label in the water")
assert wet((-3800, -3130)), "the river's name is on land"

# ---- order of battle: (id, side, short, name, commander, type, strength, extra) ----
# Totals: about 11,000 Americans (8,000 regulars, 3,000 militia, 200 horse) and about 9,000 British and Hessians. The
# strengths of Sullivan's and Greene's divisions and Armstrong's militia are the order of battle's; the rest are shared
# out of the totals and good to about a third either way.
OOB = [
    # the right column, Sullivan's, with Washington: down the Bethlehem road to Chestnut Hill and Germantown Road
    ("conway", "american", "Conway", "Conway's brigade, at the head of the right column; one of its regiments and one of the 2nd Maryland Brigade went ahead against the picket at Allen's house", "Brig. Gen. Thomas Conway", "infantry", 800, {}),
    ("md1", "american", "1st Md.", "1st Maryland Brigade of Sullivan's division: the 1st, 3rd and 7th Maryland", "Col. John Hoskins Stone", "infantry", 500, {}),
    ("md2", "american", "2nd Md.", "2nd Maryland Brigade of Sullivan's division", "Maj. Gen. John Sullivan (division)", "infantry", 500, {}),
    ("pa1", "american", "Wayne", "Wayne's division, its first Pennsylvania brigade, on Sullivan's left", "Brig. Gen. Anthony Wayne", "infantry", 500, {}),
    ("pa2", "american", "Wayne (2)", "Wayne's division, its second Pennsylvania brigade", "Brig. Gen. Anthony Wayne", "infantry", 500, {}),
    ("nash", "american", "Nash", "North Carolina brigade, Stirling's reserve; Nash was struck by a cannonball in the retreat and died three days later", "Brig. Gen. Francis Nash", "infantry", 900, {}),
    ("maxwell", "american", "Maxwell", "New Jersey brigade, Stirling's reserve, sent to storm the Chew house", "Brig. Gen. William Maxwell", "infantry", 700, {}),
    ("knox", "american", "Knox", "Knox's four 3-pounders before the Chew house; Proctor's and McClanachan's batteries joined them", "Brig. Gen. Henry Knox", "artillery", 60, dict(guns=4)),
    ("horse", "american", "Light horse", "Continental light dragoons, about 200; McLane's light horse scattered the pickets at the front", "", "cavalry", 200, {}),
    # the left column, Greene's: down the Limekiln road to Luken's Mill
    ("mcdougall", "american", "McDougall", "McDougall's brigade, at the head of the left column, then on its left", "Brig. Gen. Alexander McDougall", "infantry", 900, {}),
    ("greene", "american", "Greene", "Greene's division, the centre of the left column", "Maj. Gen. Nathanael Greene", "infantry", 1100, {}),
    ("va9", "american", "9th Va.", "9th Virginia, of Greene's division: it reached Market Square and about 400 were taken on Kelly's Hill", "Col. George Mathews (captured)", "infantry", 400, {}),
    ("woodford", "american", "Woodford", "Woodford's brigade of Stephen's division, which turned on the Chew house from the east", "Brig. Gen. William Woodford", "infantry", 600, {}),
    ("scott", "american", "Scott", "Scott's brigade of Stephen's division, on the right of the left column", "Brig. Gen. Charles Scott", "infantry", 600, {}),
    # the militia on the flanks
    ("armstrong", "american", "Armstrong", "Pennsylvania militia, with guns, down the Ridge road", "Maj. Gen. John Armstrong", "militia", 1500, {}),
    ("smallwood", "american", "Smallwood", "Maryland militia, down the Old York road", "Brig. Gen. William Smallwood", "militia", 900, {}),
    ("forman", "american", "Forman", "New Jersey militia, with Smallwood", "Brig. Gen. David Forman", "militia", 600, {}),
    # Howe's army at Germantown: the outposts at the head of the village
    ("li2", "british", "2nd Light Inf.", "2nd Light Infantry battalion, posted at the head of the village, its picket at Allen's house; 73 casualties, the most of any British unit", "", "light_infantry", 500, {}),
    ("r40", "british", "40th", "40th Foot, camped by the Chew house, less the six companies Musgrave put into it", "Lt. Col. Thomas Musgrave", "infantry", 180, {}),
    ("chew", "british", "40th, Chew house", "Six companies of the 40th Foot in the Chew house, about 120 (at most 200); they lost 2 killed and 26 wounded", "Lt. Col. Thomas Musgrave", "infantry", 120, {}),
    # the right wing, Grant's, along Church Lane
    ("li1", "british", "1st Light Inf.", "1st Light Infantry battalion, its pickets behind hasty fieldworks at Luken's Mill", "", "light_infantry", 500, {}),
    ("bde1", "british", "1st Brigade", "1st Brigade, Grant's right wing", "Maj. Gen. James Grant", "infantry", 1000, {}),
    ("bde2", "british", "2nd Brigade", "2nd Brigade, Grant's right wing; Grant struck Sullivan's left with its 5th and 55th Foot", "Maj. Gen. James Grant", "infantry", 900, {}),
    ("guards", "british", "Guards", "Brigade of Guards, on the far right next to the Queen's Rangers", "Brig. Gen. Edward Mathew", "infantry", 1000, {}),
    ("rangers", "british", "Queen's Rangers", "Queen's American Rangers, on the far right", "", "light_infantry", 400, {}),
    # the left wing, Knyphausen's, along School House Lane
    ("bde4", "british", "4th Brigade", "4th Brigade of Knyphausen's left wing; Agnew was killed almost as soon as it came into action", "Brig. Gen. James Agnew (killed)", "infantry", 1100, {}),
    ("bde3", "british", "3rd Brigade", "3rd Brigade of Knyphausen's left wing; with the 4th, seven British battalions", "Maj. Gen. Charles Grey", "infantry", 1000, {}),
    ("hessians", "british", "Hessians", "Hessian brigade, three battalions, Knyphausen's left wing", "Maj. Gen. von Stirn", "infantry", 1500, {}),
    ("jagers", "british", "Jägers", "Hessian jägers, at the Ridge road and School House Lane", "", "light_infantry", 400, {}),
    # from Philadelphia
    ("grenadiers", "british", "Grenadiers", "Grenadiers from Philadelphia: Cornwallis ordered three battalions up when he heard the firing, came up himself for the end, but the battalions came too late", "Lt. Gen. Lord Cornwallis", "infantry", 1500, {}),
]
BASE = {row[0]: row for row in OOB}

# ---- movement ----
def sec(t): h, m, *s = map(int, t.split(':')); return h * 3600 + m * 60 + (s[0] if s else 0)
def fmt(s): s = int(round(s)); return f"{s // 3600:02d}:{s % 3600 // 60:02d}" + (f":{s % 60:02d}" if s % 60 else "")
def plus(t, mins): return fmt(sec(t) + mins * 60)
def K(t, p, **kw): return dict(t=t, x=round(p[0]), y=round(p[1]), **kw)
def heading(a, b): return round(math.degrees(math.atan2(b[0] - a[0], b[1] - a[1])) % 360)
KEYS = {}
def carried(id, f): return next((k[f] for k in reversed(KEYS.get(id, [])) if f in k), {"state": "line", "strength": BASE[id][6]}.get(f))
def keys(id, ks):  # every leg starts where the unit stands, unless it is coming out of hiding
    have = KEYS.setdefault(id, [])
    if have and ks:
        a, b = have[-1], ks[0]
        assert carried(id, "state") == "hidden" or (a["x"], a["y"]) == (b["x"], b["y"]), (id, a["t"], b["t"], "a leg must start where the unit stands")
        if a["t"] == b["t"]: a.update({k: v for k, v in b.items() if k != "t"}); ks = ks[1:]
    have += ks
def last(id): k = KEYS[id][-1]; return (k["x"], k["y"])
def at(id, t, **kw): keys(id, [K(t, last(id), **kw)])  # a change in place
START, END = "04:00", "11:00"
CAMP = {  # 04:00: the outposts at the head of the village, the camp along the lanes facing north-west, the jägers at the Ridge road
    "li2": ((-1300, 1150), 330), "r40": ((-450, -230), 330), "chew": ((-430, -300), 330),
    "li1": ((1384, -1330), 0), "bde1": ((950, -1720), 330), "bde2": ((520, -1880), 330), "guards": ((1850, -1700), 330), "rangers": ((2450, -1250), 30),
    "bde4": ((-113, -1978), 323), "bde3": ((-593, -2339), 323), "hessians": ((-1152, -2760), 323), "jagers": ((-2250, -3550), 290),
}
for id, (p, h) in CAMP.items(): keys(id, [K(START, p, h=h, state="line")])
ENTRY = {  # where each column comes onto the map
    **{id: BETH_N for id in ("conway", "md1", "md2", "pa1", "pa2", "nash", "maxwell", "knox", "horse")},
    **{id: LIME_N for id in ("mcdougall", "greene", "va9", "woodford", "scott")},
    "armstrong": RIDGE[0], "smallwood": YORK_N, "forman": YORK_N, "grenadiers": GT_SE,
}
for id, p in ENTRY.items(): keys(id, [K(START, p, h=180, state="hidden")])
for id in KEYS: at(id, END)

# ---- assemble ----
assert set(KEYS) == set(BASE), set(KEYS) ^ set(BASE)
def ahead(p, h, fwd, right):  # a point fwd metres ahead of p on heading h and right metres to its right
    r = math.radians(h); return (p[0] + fwd * math.sin(r) + right * math.cos(r), p[1] + fwd * math.cos(r) - right * math.sin(r))
def frontage(type, extra, state, men):  # about how wide sim.js draws the unit, for the on-land check
    if type == "artillery": return extra.get("guns", 1) * 14
    if state == "column": return 8
    if state == "rout": return max(10, men * 0.25)
    if state == "skirmish": return max(10, men * 2.5)
    return max(4, men / extra.get("ranks", 2) * (1.0 if type == "cavalry" else 0.7))
units = []
TOP = {"infantry": 6, "light_infantry": 6, "militia": 6, "artillery": 6, "cavalry": 15}  # km/h, the fastest any leg may go
for id, side, short, name, commander, type, strength, extra in OOB:
    ks, state, h = KEYS[id], None, None
    for a, b in zip(ks, ks[1:]):
        state, h = a.get("state", state), a.get("h", h)
        assert sec(b["t"]) > sec(a["t"]), (id, a["t"], b["t"])
        if state == "hidden": continue
        moved = (a["x"], a["y"]) != (b["x"], b["y"])
        assert not (moved and sec(b["t"]) - sec(a["t"]) > 3 * 3600), (id, a["t"], b["t"], "a march leg over three hours")
        kmh = math.dist((a["x"], a["y"]), (b["x"], b["y"])) / (sec(b["t"]) - sec(a["t"])) * 3.6
        assert kmh <= TOP[type], (id, a["t"], b["t"], f"{kmh:.1f} km/h")
        for f in (i / 20 for i in range(1, 20)):
            assert not wet((a["x"] + f * (b["x"] - a["x"]), a["y"] + f * (b["y"] - a["y"]))), (id, a["t"], b["t"], "a leg through the water")
    state, h, men = None, None, strength
    for k in ks:  # the centre and both ends of the front stay on land at every key
        state, h, men = k.get("state", state), k.get("h", h), k.get("strength", men)
        if state == "hidden": continue
        F = frontage(type, extra, state, men)
        for off in (0, -F / 2, F / 2): assert not wet(ahead((k["x"], k["y"]), h, 0, off)), (id, k["t"], (k["x"], k["y"]), state, off, "afloat")
    units.append(dict(id=id, side=side, name=name, short=short, commander=commander, type=type, strength=strength, keys=ks, **extra))
events = []

SOURCES = [
    "George Washington, General Orders for attacking Germantown, 3 October 1777 (Founders Online; the Command Post Games transcription): the four columns and their roads, the pickets at Allen's house, Luken's Mill and Vanderin's mill, 'within two miles of the enemy's pickets ... by two OClock', 'precisely at five OClock, with charged bayonets and without firing'.",
    "Washington to Hancock, 5 October 1777, with the Founders Online notes and the Varick transcript (Library of Congress): Greene's attack 'about three Quarters of an Hour after that from the Right'; the struck sentence on a fog 'which prevented our seeing more than Fifty Yards'; Sullivan to Weare, 25 October, on reaching Chestnut Hill at daybreak and the two regiments sent against the picket.",
    "Wikipedia, 'Battle of Germantown' and 'Battle of Germantown order of battle', and the articles on Henry Monckton, Sir George Osborn, Francis Nash and du Plessis: the totals, the division strengths, the losses, the Guards and Rangers on the right, the pursuit.",
    "American History Central, 'Battle of Germantown, 1777'; Revolutionary War Journal, 'Battle of Germantown' and 'Cliveden House'; Warfare History Network; the American Battlefield Trust's Germantown map; Mount Vernon's Digital Encyclopedia; Edward J. Lowell, <i>The Hessians</i> (1884), on Cornwallis's grenadiers.",
    "Lancashire Infantry Museum, 'Fighting Fortieth': Howe to Germain, 10 October 1777, on the encampment line and the 2nd Light Infantry and 40th at the head of the village; Musgrave's six companies; the light infantry's 73 casualties.",
    "Places from the Historical Marker Project and the Historical Marker Database (the Chew house, Market Square, Grumblethorpe, Old York Road, the Church of the Brethren site), the 1901 plaque on the Billmeyer house, and Wikipedia's coordinates for the Lutheran Seminary at Mount Airy and Wissahickon station. The Philadelphia Water Department's history of the Wingohocking.",
    "Terrain: " + T["source"] + ", 10 m, sampled to 22.5 m. The export's rows spanned 1.31 times the frame north-south; make.py resamples them, checked against the service's own point values. Creeks are flow paths on that grid. Sunrise and the moon from the NOAA and Meeus formulae for Germantown, local mean time.",
    "What is reconstructed: every source was read through search summaries, not in full. Strengths below division level are shared out of the totals. Inside the battle only 'about sunrise' at Mount Airy, Greene's 'three Quarters of an Hour' later and a retreat 'approximately 8:30' are times the sources give; the rest are placed from the order of events and marching distances. The Limekiln, York, Ridge and lane lines, Luken's Mill, Vanderin's mill and the British brigades' order along the lanes are placed, 300 to 400 m, not found on a period map. Sullivan's road is the Bethlehem road to Chestnut Hill, as the secondary accounts have it; the orders say 'Monatany road'.",
]
battle = dict(
    id="germantown", name="Battle of Germantown", date="1777-10-04", dateText="4 October 1777", place="Germantown, north-west of Philadelphia, Pennsylvania",
    origin=dict(lat=LAT0, lon=LON0), extent=9000, start=START, end=END, sunrise="06:00", sunset="17:37", speed=60, menPerDot=10, water=WATER,
    terrainExaggeration=2, contourInterval=4, trees=dict(density=0.0004), fields=FIELDS, wind=dict(x=0.3, y=-0.2), view=dict(x=-300, y=0, width=9000),
    sides=dict(american=dict(name="Americans (Washington)", color="#1f55c4", light="#4a83e6", dark="#122c66"),
               british=dict(name="British and Hessians (Howe)", color="#c02a1f", light="#e2584a", dark="#5e1510")),
    features=features, units=units, events=events, sources=SOURCES,
)
json.dump(battle, open(HERE + "battle.json", "w"), indent=1)
print(len(units), "units,", len(events), "events,", sum(u["strength"] for u in units if u["side"] == "american"), "Americans,", sum(u["strength"] for u in units if u["side"] == "british"), "British")
