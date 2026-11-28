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
    dict(name="the Chew house", at=[CLIV[0] + 210, CLIV[1] - 90]), dict(name="Billmeyer house", at=[BILLMEYER[0] - 190, BILLMEYER[1] + 30]),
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
    ("pa2", "american", "Wayne's 2nd", "Wayne's division, its second Pennsylvania brigade", "Brig. Gen. Anthony Wayne", "infantry", 500, {}),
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
def march(t0, t1, pts, state="column", **kw):  # keys along a path, times spread by distance; heading follows the path
    pts = [p for i, p in enumerate(pts) if i == 0 or math.dist(p, pts[i - 1]) > 5]
    d = [0]
    for a, b in zip(pts, pts[1:]): d.append(d[-1] + math.dist(a, b))
    out = []
    for i, p in enumerate(pts):
        h = heading(p, pts[i + 1]) if i + 1 < len(pts) else out[-1]["h"]
        out.append(K(fmt(sec(t0) + (sec(t1) - sec(t0)) * d[i] / d[-1]), p, h=h, **(dict(state=state, **kw) if i == 0 else {})))
    return out
def go(id, t0, t1, pts, h, state="line", moving="column", **kw):  # from where it stands along pts, arriving at t1
    keys(id, march(t0, t1, [last(id)] + pts, moving)[:-1] + [K(t1, pts[-1], h=h, state=state, **kw)])
def walk(id, t0, pts, h, state="line", moving="column", kmh=4.0, **kw):  # go() at a pace, arriving when the distance says
    pts = [last(id)] + pts; d = sum(math.dist(a, b) for a, b in zip(pts, pts[1:]))
    go(id, t0, fmt(sec(t0) + d / (kmh / 3.6)), pts[1:], h, state, moving, **kw)
def along(line, a, b):  # the stretch of a road between the points on it nearest a and b
    def proj(p):
        best = None
        for i, (u, v) in enumerate(zip(line, line[1:])):
            dx, dy = v[0] - u[0], v[1] - u[1]; t = max(0, min(1, ((p[0] - u[0]) * dx + (p[1] - u[1]) * dy) / (dx * dx + dy * dy or 1)))
            q = (u[0] + t * dx, u[1] + t * dy)
            if best is None or math.dist(p, q) < best[0]: best = (math.dist(p, q), i + t, q)
        return best[1], best[2]
    (sa, qa), (sb, qb) = proj(a), proj(b)
    mid = [line[i] for i in range(math.floor(min(sa, sb)) + 1, math.ceil(max(sa, sb)))]
    return [qa] + (mid if sa <= sb else mid[::-1]) + [qb]
def appear(id, t): keys(id, [K(t, ENTRY[id], h=180, state="column")])
def leave(id, t0, pts, edge, kmh=4.5, moving="retreat"):  # back along pts to the map edge at a pace, then gone
    walk(id, t0, pts + [edge], heading(pts[-1], edge) if pts else 0, state="column", moving=moving, kmh=kmh)
    keys(id, [K(plus(KEYS[id][-1]["t"], 1), edge, state="hidden")])
def fight(id, t, *steps):  # a run of changes in place: (minutes after t, fields)
    for mins, kw in steps: at(id, plus(t, mins), **kw)
UP_GT = lambda p: along(GERMANTOWN, p, CH)[1:] + along(BETHLEHEM, CH, BETH_N)[1:-1]  # up Germantown Road and out by the Bethlehem road
UP_LIME = lambda p: along(LIMEKILN, p, LIME_N)[1:-1]
ABOVE_ALLEN = (round(ALLEN[0] + (CH[0] - ALLEN[0]) * 0.1), round(ALLEN[1] + (CH[1] - ALLEN[1]) * 0.1))  # 220 m up the road from Allen's house
DOWN_BETH = along(BETHLEHEM, BETH_N, CH)[1:]

# ---- the right column: the head at Chestnut Hill at daybreak, the picket at Allen's house about sunrise ----
for i, id in enumerate(("conway", "md1", "md2", "pa1", "pa2", "nash", "maxwell", "knox", "horse")):  # six minutes apart, an hour from the edge to Chestnut Hill
    t = plus("04:30", 6 * i); appear(id, t); go(id, plus(t, 1), plus(t, 60), DOWN_BETH, 150, state="column")
# Conway's brigade goes ahead to Mount Airy and falls on the picket, then files off right to take the British left
go("conway", "05:31", "05:55", [ABOVE_ALLEN], 140, state="line")
fight("conway", "05:55", (5, dict(state="charge")), (10, dict(state="firing")), (25, dict(strength=780)))
go("conway", "06:30", "07:10", [(-1900, 600), (-1900, -300)], 150, moving="line")
go("conway", "07:15", "07:45", [(-1600, -1000)], 140, state="firing", moving="line")
fight("conway", "07:45", (15, dict(strength=760)), (40, dict(strength=730)))
# Sullivan's division deploys west of the road and Wayne's east of it, and both press down past the Chew house
for id, t0, spot, adv, front, fire in (("md1", "05:37", (-1650, 1200), (-1300, 300), (-800, -1100), (-1150, -450)), ("md2", "05:43", (-1850, 1400), (-1450, 450), (-1150, -1150), (-1350, -350))):
    walk(id, plus(t0, 1), along(GERMANTOWN, CH, ALLEN)[1:-1] + [spot], 150)
    fight(id, "06:20", (0, dict(state="firing")), (8, dict(state="line")))
    go(id, "06:30", "06:50", [adv], 150, moving="line"); go(id, "06:51", "07:10", [fire], 150, moving="line"); go(id, "07:11", "07:35", [front], 140, state="firing", moving="line")
    fight(id, "07:35", (25, dict(strength=470)), (50, dict(strength=440)))
for id, t0, spot, adv, push, back, kmh in (("pa1", "05:49", (-1150, 1250), (-250, -400), (300, -1000), (-50, -550), 4.8), ("pa2", "05:55", (-950, 1350), (-50, -250), (500, -850), (150, -450), 4.6)):
    walk(id, plus(t0, 1), along(GERMANTOWN, CH, ALLEN)[1:-1] + [spot], 150, kmh=kmh)
    go(id, "06:35", "07:05", [adv], 150, moving="line"); go(id, "07:06", "07:30", [push], 150, state="firing", moving="line")
    at(id, "07:38", strength=480)
    go(id, "07:40", "07:50", [back], 60, state="firing")  # Wayne hears the guns at the Chew house behind him and turns back
    fight(id, "07:50", (10, dict(state="rout", strength=450)))  # Stephen's men fire into them in the fog
# Stirling's reserve, Knox's guns and the horse come up behind; Washington with them to the Chew house
walk("nash", "06:01", along(GERMANTOWN, CH, CLIV)[1:-1] + [(-1000, 100)], 150, kmh=4.6)
walk("maxwell", "06:07", along(GERMANTOWN, CH, CLIV)[1:-1] + [(-760, 0)], 161, kmh=4.6)
walk("knox", "06:13", along(GERMANTOWN, CH, CLIV)[1:-1] + [(-900, -170)], 128, kmh=5.0)
walk("horse", "06:19", along(GERMANTOWN, CH, ALLEN)[1:-1] + [(-1700, 1650)], 150, kmh=5.0)
# Maxwell's assaults on the house, about ten over two hours, under the 3-pounders' fire
assert sec(KEYS["maxwell"][-1]["t"]) < sec("07:00") and sec(KEYS["knox"][-1]["t"]) < sec("07:05")
n = 700
for i, t in enumerate(("07:00", "07:20", "07:40", "08:00")):
    n -= 22
    go("maxwell", t, plus(t, 5), [(-680, -290)], 161, state="charge", moving="charge"); at("maxwell", plus(t, 8), state="firing", strength=n)
    go("maxwell", plus(t, 10), plus(t, 15), [(-760, 0)], 161, state="line", moving="retreat")
fight("knox", "07:05", (0, dict(state="firing")), (75, dict(strength=55)), (85, dict(state="line")))
fight("nash", "07:00", (0, dict(state="line")))

# ---- the left column: Luken's Mill three quarters of an hour after the right ----
for id, t0, t1, top in (("mcdougall", "05:00", "06:40", (1330, -1050)), ("greene", "05:06", "06:50", (1300, -900)), ("va9", "05:10", "06:55", (1250, -1000)),
                        ("woodford", "05:16", "07:00", (1200, -850)), ("scott", "05:22", "07:06", (1250, -800))):
    appear(id, t0); go(id, plus(t0, 1), t1, along(LIMEKILN, LIME_N, top)[1:-1] + [top], 180, state="column")
fight("mcdougall", "06:40", (5, dict(state="charge")), (12, dict(state="firing", strength=890)))
go("mcdougall", "07:00", "07:25", [(1900, -950)], 160, state="firing", moving="line")
fight("mcdougall", "07:25", (35, dict(strength=870)), (60, dict(strength=850)))
go("greene", "07:00", "07:20", [(800, -1150)], 200, state="firing", moving="line")
fight("greene", "07:20", (40, dict(strength=1070)), (65, dict(strength=1040)))
go("va9", "07:05", "07:35", [(550, -1330)], 220, state="firing", moving="line"); go("va9", "07:56", "08:10", [(300, -1550)], 230, state="firing", moving="charge")
fight("va9", "08:10", (10, dict(strength=380)), (20, dict(state="surrender")))  # surrounded at Kelly's Hill, about 400 taken with Mathews
keys("va9", [K("09:30", last("va9"), state="hidden")])
go("woodford", "07:05", "07:35", [(-250, -200)], 250, state="firing", moving="column")  # Stephen's right brigade turns on the Chew house
fight("woodford", "07:35", (40, dict(strength=575)))
go("scott", "07:10", "07:45", [(450, -150)], 240, state="line")  # and his other brigade drifts right in the fog onto Wayne
fight("scott", "07:45", (5, dict(state="firing")), (15, dict(state="line", strength=575)))

# ---- the militia on the flanks ----
appear("armstrong", "05:00"); walk("armstrong", "05:01", along(RIDGE, RIDGE[0], (-2900, -3450))[1:], 120, kmh=3.0)
fight("armstrong", "06:15", (0, dict(state="firing")), (165, dict(state="line", strength=1490)))
for id, t0, t1, spot, h in (("smallwood", "06:45", "08:15", (2650, -550), 220), ("forman", "06:52", "08:20", (3000, -300), 220)):
    appear(id, t0); go(id, plus(t0, 1), t1, along(YORK, YORK_N, (2940, 0))[1:] + [spot], h, state="firing")
fight("smallwood", "08:15", (20, dict(strength=890)))
fight("forman", "08:20", (20, dict(strength=595)))

# ---- Howe's army ----
# The light infantry at Mount Airy fights, runs short of ammunition and falls back down the street under the 40th's cover;
# Musgrave puts six companies into the Chew house as the rest go by
fight("li2", "06:00", (0, dict(state="firing")), (25, dict(strength=470)))
go("li2", "06:30", "07:00", [(-300, -800)], 150, moving="retreat"); go("li2", "07:01", "07:15", [(100, -1450)], 330)
for id in ("r40", "chew"): go(id, "06:08", "06:22", [(-950 + 50 * (id == "chew"), 600 + 20 * (id == "chew"))], 330); at(id, "06:25", state="firing")
go("r40", "06:35", "06:52", [(-500, -450)], 150, moving="retreat"); go("r40", "06:53", "07:12", [(150, -1450)], 330)
go("chew", "06:35", "06:48", [CLIV], 0, state="firing", moving="retreat")
fight("chew", "06:48", (90, dict(strength=105)), (132, dict(strength=92, state="line")))
# the right wing stands to and meets Greene: the pickets driven from Luken's Mill, the brigades and Guards along Church Lane,
# the Rangers onto McDougall's flank and then against Smallwood
fight("li1", "06:45", (0, dict(state="firing")), (8, dict(strength=485)))
go("li1", "06:55", "07:10", [(1150, -1650)], 0, moving="retreat"); fight("li1", "07:30", (0, dict(state="firing")), (55, dict(strength=465)))
go("bde1", "07:10", "07:25", [(850, -1480)], 350, state="firing"); fight("bde1", "07:25", (60, dict(strength=950)))
go("guards", "07:10", "07:25", [(1900, -1300)], 0, state="firing"); fight("guards", "07:25", (60, dict(strength=960)))
go("rangers", "07:35", "07:50", [(2300, -850)], 270, state="firing")
fight("rangers", "07:50", (20, dict(state="line", h=45)), (25, dict(state="firing", strength=385)), (50, dict(state="line", strength=370)))
# the 3rd and 4th Brigades come across from the left wing and up the street; Agnew falls; Grant strikes Sullivan's left
go("bde4", "07:15", "07:45", [(-60, -1700), (-150, -1250)], 330, state="firing"); fight("bde4", "07:45", (15, dict(strength=1050)), (45, dict(strength=1010)))
go("bde3", "07:15", "07:50", [(-450, -1350)], 330, state="firing"); fight("bde3", "07:50", (40, dict(strength=940)))
go("bde2", "07:25", "07:50", [(250, -1050)], 320, state="firing"); fight("bde2", "07:55", (35, dict(strength=820)))
fight("jagers", "06:15", (0, dict(state="firing")))
go("jagers", "06:40", "06:50", [(-2100, -3850)], 290, moving="retreat"); fight("jagers", "07:00", (0, dict(state="firing")), (120, dict(state="line", strength=390)))

# ---- 08:30: the retreat. Greene's column goes back up the Limekiln road, Sullivan's up Germantown Road ----
for id, t0, via in (("conway", "08:30", [(-1900, 0)]), ("md1", "08:30", [(-1150, -200)]), ("md2", "08:32", [(-1350, 200)]), ("pa2", "08:05", [(-450, -100)]),
                    ("maxwell", "08:35", []), ("knox", "08:36", [])):
    leave(id, t0, via + UP_GT(via[-1] if via else last(id)), BETH_N, kmh=4.6)
go("nash", "08:31", "08:40", [BRETHREN], 150, state="firing", moving="line")  # Nash's brigade holds by the road while the others go by; Nash is struck there
fight("nash", "08:40", (10, dict(strength=860)))
leave("nash", "08:56", UP_GT(BRETHREN), BETH_N)
for id, t0 in (("mcdougall", "08:30"), ("greene", "08:30"), ("woodford", "08:25"), ("scott", "08:30")):
    leave(id, t0, [(1250, -400)] + UP_LIME((1250, -400)), LIME_N, kmh=4.6)
leave("armstrong", "09:10", along(RIDGE, (-2900, -3450), RIDGE[0])[1:-1], RIDGE[0], kmh=3.5, moving="column")
for id, t0 in (("smallwood", "08:45"), ("forman", "08:48")): leave(id, t0, along(YORK, last(id), YORK_N)[1:-1], YORK_N, kmh=4.6)
# Wayne's rear guard and the horse stand at Chestnut Hill while the rest go by
walk("pa1", "08:05", [(-450, -100)] + along(GERMANTOWN, (-450, -100), CH)[1:-1] + [(-2650, 2800)], 150, state="line", moving="retreat", kmh=4.8)
fight("pa1", KEYS["pa1"][-1]["t"], (20, dict(state="firing")))
walk("horse", "09:20", [(-2550, 2950)], 150)
fight("pa1", "10:00", (25, dict(strength=440)))
leave("pa1", "10:30", DOWN_BETH[::-1][1:-1], BETH_N, kmh=5.0, moving="column"); leave("horse", "10:30", DOWN_BETH[::-1][1:-1], BETH_N, kmh=8.0, moving="column")
# ---- the British come up the street; Grant's men relieve the Chew house; Cornwallis comes up from Philadelphia ----
go("bde2", "08:40", "09:00", [(-500, -330)], 330); go("bde2", "09:10", "09:50", [(-1200, 900)], 330)
for id in ("r40",): go(id, "08:45", "09:05", [(-560, -330)], 330)
go("bde4", "08:40", "09:15", [(-350, -500)], 330)
go("bde3", "08:40", "09:30", [(-1150, 200)], 330); go("bde3", "09:31", "10:05", [(-1650, 1400)], 330)
go("hessians", "08:45", "09:20", [(-1300, -2000)], 330)
go("bde1", "08:40", "09:15", [(1000, -700)], 0)
go("li1", "08:40", "09:45", [(1300, -1000), (1250, 1000)], 0)
go("guards", "08:40", "09:20", [(1700, -400)], 0)
go("li2", "08:40", "09:15", [(-500, -200)], 330); go("li2", "09:16", "09:55", [(-1350, 1200)], 330); go("li2", "09:56", "10:15", [(-2300, 2400)], 320, state="firing")
fight("li2", "10:15", (15, dict(strength=427, state="line")))
appear("grenadiers", "08:25"); walk("grenadiers", "08:26", along(GERMANTOWN, GT_SE, ALLEN)[1:-1] + [(-1150, 1250)], 330, kmh=5.5)
for id in KEYS:
    if KEYS[id][-1]["t"] != END and carried(id, "state") != "hidden": at(id, END)
    elif KEYS[id][-1]["t"] != END: keys(id, [K(END, last(id))])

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

# ---- chapters: (time, title, text, camera centre, metres across, playback speed, when) ----
# `when` holds what a source says of the time; without one the card gives the nearest hour. The sources give three
# times inside the battle: about sunrise at Mount Airy, Greene three quarters of an hour later, and the retreat about
# half past eight. The rest are placed from the order of events and the marching distances.
CHAPTERS = [
    ("04:00", "Four columns in the dark", "Howe's army, about 9,000 men, is camped across Germantown along School House Lane and Church Lane, facing north-west, with the 2nd Light Infantry and the 40th Foot out at the head of the village. Washington has marched through a moonless night with about 11,000, 3,000 of them militia, to strike it from four roads at once: Sullivan down Germantown Road, Greene by the Limekiln road against Luken's Mill, Armstrong's Pennsylvania militia down the Ridge road by the Wissahickon, and Smallwood and Forman by the Old York road. His orders were to halt within two miles of the pickets by two and attack them precisely at five, with charged bayonets and without firing. The columns are late.", (0, 300), 9000, 120, "before dawn"),
    ("05:30", "Chestnut Hill", "The right column reaches Chestnut Hill at daybreak, Sullivan wrote: Conway's brigade at its head, then Sullivan's two Maryland brigades and Wayne's division, with Stirling's reserve, Nash's and Maxwell's brigades, behind. Washington rides with it. A regiment of Conway's and one of the 2nd Maryland Brigade go on ahead toward the picket at Allen's house on Mount Airy.", (-2300, 2500), 3200, 60, "at daybreak"),
    ("06:00", "Mount Airy", "About sunrise the picket at Allen's house is attacked; it fires two cannon and runs. The 2nd Light Infantry stands and fights until its ammunition runs short, and the 40th Foot comes up from the Chew house to cover it. Sullivan's division forms west of the road and Wayne's on its left, and they drive the British down the street. Then a thick low fog blanks out the sun, and the smoke thickens it.", (-1500, 1100), 3000, 30, "about sunrise"),
    ("06:45", "Luken's Mill", "Greene's column, on the longer road and delayed by a countermarch, strikes the pickets at Luken's Mill about three quarters of an hour after Sullivan, by Washington's account. It drives the 1st Light Infantry's pickets out of their hasty fieldworks and goes on with Stephen's division on the right, Greene's own in the centre and McDougall's brigade on the left.", (1350, -1100), 2600, 30, "three quarters of an hour later"),
    ("07:00", "The Chew house", "As the 40th fell back, Musgrave put six of its companies, about 120 men, into Benjamin Chew's stone house, barricaded the doors and posted marksmen at the upper windows. The column has gone past it. Washington, coming up with the reserve, confers in front of the Billmeyer house and orders it taken. Maxwell's brigade makes the assaults, about ten in two hours by one account; Knox's four 3-pounders, beyond musket range, break the door and the windows but not the walls. Officers try to set the house on fire.", (-500, -350), 2200, 20, None),
    ("07:45", "In the fog", "In a fog that lets no one see more than fifty yards, Wayne's division, pressing on east of the street, hears the guns at the Chew house behind it and turns back. Woodford's brigade of Stephen's division has turned toward the same firing and is shooting at the house from the east. Stephen's men, drifting right, come on Wayne's flank and rear and open fire; Wayne's men fire back, and break. Sullivan's men are running short of ammunition.", (0, -500), 2400, 20, None),
    ("08:15", "Market Square", "Grey and Agnew have brought the 3rd and 4th Brigades, seven battalions, across from the left wing and up the street; Agnew is killed almost as soon as he comes into action. Grant strikes Sullivan's left with the 5th and 55th. In Greene's attack the 9th Virginia gets as far as Market Square, the centre of the British line, and is cut off. On the left McDougall is held up in rough ground and the Queen's Rangers fall on his flank. Smallwood's and Forman's militia, late on the York road, reach the Guards and the Rangers and soon go back.", (900, -1000), 4400, 30, None),
    ("08:30", "The retreat", "Greene orders a general retreat about half past eight, and the right column goes back up the street the way it came. The 9th Virginia is surrounded on Kelly's Hill and about 400 are taken with Colonel Mathews. Nash's North Carolinians hold by the road while Sullivan's and Wayne's men go by, and a cannonball strikes Nash; he dies three days later. The 40th still holds the Chew house.", (-200, -300), 4200, 60, "about half past eight"),
    ("09:00", "Cornwallis comes up", "Grant's men reach the Chew house and relieve Musgrave's companies, who lost 2 killed and 26 wounded in it. Cornwallis heard the firing in Philadelphia and ordered three battalions of grenadiers up; he comes himself for the end, the battalions too late. On the far right Armstrong's militia cannonaded the jägers across the Wissahickon at Vanderin's mill and drove them back over the bridge, but did not cross; now they go back up the Ridge road.", (-400, -1800), 5200, 60, None),
    ("10:00", "The pursuit", "The British follow up the street behind the retreat. Wayne forms a rear guard, and his guns and a detachment of dragoons check the pursuit; the fog covers the rest. The army goes on to Pennypacker's Mill, some twenty miles, by night. Washington lost 152 killed, 521 wounded and 438 taken, Howe 71 killed, 448 wounded and 14 missing. Washington blamed the fog and the Chew house.", (-1900, 1800), 4600, 120, None),
]
events = [dict(t=t, title=a, text=b, at=list(at), view=v, speed=s, **({"when": w} if w else {})) for t, a, b, at, v, s, w in CHAPTERS]
for e in events:  # without `when` the card speaks the nearest hour (app.js chapterWhen), so it must be near the frame's clock
    s = sec(e["t"]); hh = [n % 12 or 12 for n in (s // 3600, s // 3600 + 1)]; num = re.findall(r"\d+", e.get("when", ""))
    assert not num or int(num[0]) in hh, (e["t"], e["when"], "the card's hour is not the frame's")
    assert "when" in e or abs(s - math.floor(s / 3600 + 0.5) * 3600) <= 15 * 60, (e["t"], e["title"], "give it a when")
    assert e["speed"] in (1, 2, 5, 10, 20, 30, 60, 120, 300, 600, 1800, 3600, 7200), (e["title"], e["speed"], "not a speed the menu offers (sim.js SPEEDS)")
assert [sec(e["t"]) for e in events] == sorted(sec(e["t"]) for e in events)
TINTS = [dict(color="rgba(222,224,226,0.45)", **{"from": "05:55", "until": "10:00"})]  # the fog, from just after sunrise; when it lifted is not recorded
OUTCOME = {"result": "Washington's attack was driven off and Howe held Germantown", "losses": [
    ["american", "152 killed, 521 wounded and 438 captured by the order of battle's count; other accounts have 400 captured. Howe claimed about 300 killed, 600 wounded and near 400 prisoners. About 400 of the captured were the 9th Virginia."],
    ["british", "71 killed, 448 wounded and 14 missing; another count has 70 killed and 451 wounded. The 2nd Light Infantry lost 73, the most of any unit, and the garrison of the Chew house 2 killed and 26 wounded. Brig. Gen. Agnew was killed."]],
    "note": "The sources give three times inside the battle: about sunrise at Mount Airy, Greene three quarters of an hour later, and the retreat about half past eight. The rest are placed. The strengths below division level are shared out of the totals."}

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
    terrainExaggeration=2, contourInterval=4, trees=dict(density=0.00015), fields=FIELDS, wind=dict(x=0.3, y=-0.2), view=dict(x=-300, y=0, width=9000),
    sides=dict(american=dict(name="Americans (Washington)", color="#1f55c4", light="#4a83e6", dark="#122c66"),
               british=dict(name="British and Hessians (Howe)", color="#c02a1f", light="#e2584a", dark="#5e1510")),
    features=features, units=units, events=events, tints=TINTS, outcome=OUTCOME, sources=SOURCES,
)
json.dump(battle, open(HERE + "battle.json", "w"), indent=1)
print(len(units), "units,", len(events), "events,", sum(u["strength"] for u in units if u["side"] == "american"), "Americans,", sum(u["strength"] for u in units if u["side"] == "british"), "British")
# Which units each chapter's frame holds at its moment, so a caption never names a unit the camera leaves out.
def where(u, t):
    ks = [k for k in u["keys"] if sec(k["t"]) <= sec(t)]; nxt = [k for k in u["keys"] if sec(k["t"]) > sec(t)]
    if not ks or carried_state(u, t) == "hidden": return None
    k = ks[-1]
    if nxt and (k["x"], k["y"]) != (nxt[0]["x"], nxt[0]["y"]):
        f = (sec(t) - sec(k["t"])) / (sec(nxt[0]["t"]) - sec(k["t"])); return (k["x"] + f * (nxt[0]["x"] - k["x"]), k["y"] + f * (nxt[0]["y"] - k["y"]))
    return (k["x"], k["y"])
def carried_state(u, t): return next((k["state"] for k in reversed(u["keys"]) if sec(k["t"]) <= sec(t) and "state" in k), None)
for e in events:
    r = e["view"] / 2; inside = [u["id"] for u in units if (p := where(u, e["t"])) and abs(p[0] - e["at"][0]) <= r and abs(p[1] - e["at"][1]) <= r]
    print(f"{e['t']} {e['title']}: {' '.join(inside)}")
