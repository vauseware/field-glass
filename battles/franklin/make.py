# Builds battles/franklin/battle.json and fills the modern quarry in terrain.json. Run from the repo root:
# python3 battles/franklin/make.py
# Local metres from 35.9070N 86.8700W (x east, y north). The 6 km square holds Winstead and Breezy Hills and the gap of
# the Columbia pike between them, the two miles of open plain, Privet Knob, Wagner's outpost line, the Carter house and
# the Union works, the town of Franklin in the bend of the Harpeth, Fort Granger and the north bank, Carnton, the three
# pikes and McGavock's Ford. The cavalry fight at Hughes's Ford is beyond the south-east corner and is not drawn.
# Every fact comes from the research note on issue #210 (docs/plans/research/franklin-research.md, not committed).
# The OpenStreetMap anchors are kept in latitude and longitude and converted once. The pikes, the railroad and the
# places the note derives from the reports' words are in the note's local metres. The note saw no map, so the trace of
# the works and every unit place is from the reports' words, ±60 to ±300 m.
import json, math, re, datetime as dt
HERE = "battles/franklin/"
LAT0, LON0 = 35.9070, -86.8700
KX, KY = 111320 * math.cos(math.radians(LAT0)), 111320  # tools/fetch_terrain.py's metres per degree
def M(lat, lon): return (round((lon - LON0) * KX), round((lat - LAT0) * KY))
EDGE = 3000
WATER = 189.5  # the Harpeth's surface is 186.8 to 189.4 m on the DEM; at 189.5 the channel is one piece, edge to edge

# ---- terrain: the modern quarry ----
# A quarry pit dug since the war lies in the south-west hills, down to 105 m in ground that stands at 220 to 300 m. The
# note asks for it to be filled, as Baltimore's modern earthworks are. Every cell in the box round the pit and its
# benches is filled from the ground round the box (a Laplace fill), so the hill keeps its slope. The work is done once
# on the fetched grid and marked in terrain.json, so the script can be rerun.
T = json.load(open(HERE + "terrain.json"))
COLS, SP = T["cols"], T["spacing"]; HALF = COLS * SP / 2
QUARRY = (-2700, -2100, -830, -140)  # x0, x1, y0, y1
FITTED = "1864 ground: the modern quarry pit in the south-west hills filled from the ground round it by battles/franklin/make.py"
def cell_xy(i): r, c = divmod(i, COLS); return -HALF + (c + 0.5) * SP, HALF - (r + 0.5) * SP
if T.get("fitted") != FITTED:
    assert "fitted" not in T, "terrain.json was fitted by an older make.py: refetch it with python3 tools/fetch_terrain.py 35.907 -86.870 3000 400 battles/franklin/terrain.json"
    Z = list(T["z"]); N = len(Z)
    def inside(i): x, y = cell_xy(i); return QUARRY[0] <= x <= QUARRY[1] and QUARRY[2] <= y <= QUARRY[3]
    fill = [i for i in range(N) if inside(i)]
    for i in fill: Z[i] = 250.0
    while True:  # each cell to the mean of its four neighbours, over-relaxed, until the surface settles
        moved = 0
        for i in fill:
            n = [Z[j] for j in (i - COLS, i + COLS, i - 1, i + 1)]
            v = Z[i] + 1.9 * (sum(n) / 4 - Z[i]); moved = max(moved, abs(v - Z[i])); Z[i] = v
        if moved < 0.001: break
    T["z"], T["fitted"] = [round(v, 2) for v in Z], FITTED
    json.dump(T, open(HERE + "terrain.json", "w"), separators=(",", ":"))
assert min(T["z"]) > 0.1, min(T["z"])  # the page draws exactly 0 as missing data; this ground is 184 to 319 m
def z(p):
    r, c = int((HALF - p[1]) / SP), int((p[0] + HALF) / SP)
    return T["z"][r * COLS + c] if 0 <= c < COLS and 0 <= r < COLS else -1
def on_map(p, m=0): return max(abs(p[0]), abs(p[1])) <= EDGE - m
def wet(p): return z(p) <= WATER
def on_land(p): return on_map(p) and not wet(p)

# ---- geography: places ----
PLACES = {  # OpenStreetMap, the ids in the note's table 1.2; buildings ±15 m
    'carter': (35.91706, -86.87354),       # Carter house, way 1117260523
    'lotz': (35.91777, -86.87268),         # Lotz house, way 1192598404
    'knoll': (35.91441, -86.86648),        # the knoll at the Lewisburg pike, Collins Farm, way 549974580
    'winstead': (35.88701, -86.88333),     # Winstead Hill summit, node 356783416
    'overlook': (35.88864, -86.87860),     # Winstead Hill overlook, node 10073069050
    'breezy': (35.88618, -86.87695),       # Breezy Hill summit, node 356789956
    'carnton': (35.90312, -86.85833),      # Carnton, node 153419957
    'granger': (35.92499, -86.86056),      # Figuers Bluff, node 356892533
    'square': (35.92506, -86.86889),       # the public square, from memory, ±100 [GK]
}
P = {k: M(*v) for k, v in PLACES.items()}
P.update({  # the note's places from the reports' words, in local metres
    'gin': (-235, 1005),        # Carter cotton gin, ±40
    'neely': (-640, -1750),     # Neely house, Hood's headquarters, ±300
    'privet': (-735, 75),       # Privet Knob, a knoll on the DEM, ±200
    'bostick': (-800, 720),     # Mrs Bostick's place, ±250
    'mcgavock': (1600, 100),    # McGavock's Ford, ±300
    'fort': (950, 2010),        # Fort Granger: the earthwork on the bluff top, 100 m east of the Figuers Bluff node, whose
                                # cell on the DEM is the river's edge
})
CARTER, GIN, NEELY, PRIVET, BOSTICK, FORD, FORT, SQUARE = P['carter'], P['gin'], P['neely'], P['privet'], P['bostick'], P['mcgavock'], P['fort'], P['square']

# ---- geography: lines (the note's section 1.3, OpenStreetMap samples in local metres) ----
COLUMBIA = [(-955, -2968), (-813, -2473), (-667, -1930), (-617, -1462), (-564, -957), (-500, -451), (-438, 61), (-378, 556), (-310, 1002), (-207, 1562), SQUARE]
LEWISBURG = [(56, 1534), (86, 1031), (215, 943), (728, 592), (1240, 209), (1497, 116), (1889, -226), (1878, -768), (1842, -1212), (1796, -1645), (1811, -2109), (1849, -2548), (2002, -2982)]
CARTERS_CREEK = [SQUARE, (-215, 1844), (-1101, 970), (-1586, 646), (-2025, 304), (-2498, 43), (-2942, -180)]
RAILROAD = [(-273, -2991), (27, -2456), (-85, -1970), (-162, -1462), (61, -901), (94, -424), (161, 64), (199, 577), (215, 943), (223, 1094), (391, 1562), (615, 2031), (640, 2130), (1088, 2535)]
# The square to the wagon bridge, and the Nashville pike north of it to the map's edge [INF: the note places the bridge
# "a little below" the railroad bridge, ±200, and Schofield's headquarters half a mile up the Nashville pike]
TO_BRIDGE = [SQUARE, (300, 2120), (480, 2190)]
NASHVILLE = [(480, 2300), (430, 2420), (420, 2990)]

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
    return [tuple(map(round, qa))] + (mid if sa <= sb else mid[::-1]) + [tuple(map(round, qb))]
def span(line):  # where a line crosses the river on the DEM: the wet stretch, carried 25 m onto each bank
    pts = []
    for a, b in zip(line, line[1:]):
        n = max(1, int(math.dist(a, b) / 5))
        pts += [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(n)]
    w = [i for i, p in enumerate(pts) if wet(p)]
    assert w, "the line never meets the water"
    i0, i1 = max(0, w[0] - 5), min(len(pts) - 1, w[-1] + 5)
    return [tuple(map(round, pts[i0])), tuple(map(round, pts[i1]))]
RR_BRIDGE = span(RAILROAD[-3:])                                  # where the railroad crosses the Harpeth
WAGON_BRIDGE = span([TO_BRIDGE[-1], NASHVILLE[0]])               # the county bridge's posts, planked
BRIDGES = [RR_BRIDGE, WAGON_BRIDGE]
def near_line(p, line, d):
    for (xa, ya), (xb, yb) in zip(line, line[1:]):
        dx, dy = xb - xa, yb - ya; t = max(0, min(1, ((p[0] - xa) * dx + (p[1] - ya) * dy) / (dx * dx + dy * dy or 1)))
        if math.hypot(p[0] - xa - t * dx, p[1] - ya - t * dy) <= d: return True
    return False
FORD_LINE = [(1560, 60), (1740, 190)]  # Croxton's crossing at McGavock's Ford
def crossing(p): return any(near_line(p, b, 40) for b in BRIDGES + [FORD_LINE])

def label_on(a, b, off=0):  # a label at the middle of a-b, along it, `off` metres to its left
    ux, uy = (b[0] - a[0]) / math.dist(a, b), (b[1] - a[1]) / math.dist(a, b)
    rot = math.degrees(math.atan2(-uy, ux)); rot = rot - 180 if rot > 90 else rot + 180 if rot < -90 else rot
    return dict(at=[round((a[0] + b[0]) / 2 - off * uy), round((a[1] + b[1]) / 2 + off * ux)], rot=round(rot))
def quad(x0, y0, x1, y1): return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]

# ---- the works (the note's section 1.4, ±60 m, ±200 m at the Carter's Creek pike and on Kimball's line) ----
# The main line east to west, with a gap the width of the road at the Columbia pike, left open for the wagons
WORKS_E = [(470, 900), (330, 870), (205, 890), (0, 950), (-235, 985), (-296, 1024)]
WORKS_W = [(-318, 1036), (-430, 1045), (-700, 1040), (-1040, 1030)]
KIMBALL = [(-1040, 1030), (-1000, 1150), (-950, 1700), (-750, 2200), (-520, 2550)]  # begun late and incomplete
RETRENCH = [(-298, 1088), (-440, 1090), (-560, 1095)]  # behind the gap, past the smoke-house, and Strickland's second line
OUTPOST = [(-900, 600), (-385, 530), (100, 600)]       # Wagner's barricade of rails and logs, its flanks refused, ±150
HEDGE = [(-100, 900), (450, 840)]                       # the Osage orange hedge, thinned to a palisade, ±80
FORT_POLY = [(895, 1945), (990, 1955), (1015, 2060), (925, 2075)]  # Fort Granger on the bluff, its long axis along the river [INF]

# ---- woods and fields ----
# The plain was open farmland. Trees are left on Winstead and Breezy Hills and the south-west hill mass, in the grove round
# Carnton, along the river banks and in the locust grove in front of Ruger's line; wood edges are ±200 m.
FIELDS = [
    [(-2950, -120), (-1400, -280), (-1350, -1500), (-950, -1680), (-500, -1600), (-150, -1500), (600, -1450), (850, -1300),
     (850, -100), (650, 500), (480, 760), (420, 960), (-420, 1010), (-700, 940), (-1000, 1000), (-1600, 660), (-2300, 280), (-2950, 30)],
    [(850, -1300), (1650, -1350), (1700, -700), (850, -700)],    # south of the Carnton grove
    [(850, -250), (1700, -300), (1500, 0), (1150, 220), (850, 420)],  # north of it, to the river
    [(-1000, 1060), (-420, 1060), (400, 1000), (150, 1450), (-150, 2050), (-700, 2150), (-950, 1700)],  # behind the works and the town
    quad(-2950, 300, -1700, 2400),                               # north of the Carter's Creek pike, before Kimball
    quad(1000, 1500, 2900, 2900),                                # the north bank beyond Fort Granger
]
LOCUST = [(-700, 930), (-420, 930), (-420, 1010), (-700, 1010)]  # the locust grove, cut for abatis

# ---- features ----
features = [
    dict(type="road", name="Columbia pike", pts=COLUMBIA, **label_on(COLUMBIA[4], COLUMBIA[5], -90)),
    dict(type="road", name="Lewisburg pike", pts=LEWISBURG, **label_on(LEWISBURG[8], LEWISBURG[9], -100)),
    dict(type="road", name="Carter's Creek pike", pts=CARTERS_CREEK, **label_on(CARTERS_CREEK[4], CARTERS_CREEK[5], 100)),
    dict(type="road", name="Nashville and Decatur Railroad", pts=RAILROAD, **label_on(RAILROAD[4], RAILROAD[5], 90)),
    dict(type="road", pts=TO_BRIDGE + NASHVILLE),
    dict(type="road", name="wagon bridge (about here)", pts=WAGON_BRIDGE, at=[WAGON_BRIDGE[0][0] - 250, WAGON_BRIDGE[0][1] + 50]),
    dict(type="works", pts=WORKS_E), dict(type="works", pts=WORKS_W), dict(type="works", pts=KIMBALL), dict(type="works", pts=RETRENCH),
    dict(type="fence", name="Wagner's outpost line", pts=OUTPOST, **label_on(OUTPOST[1], OUTPOST[2], -80)),
    dict(type="fence", name="Osage orange hedge (about here)", pts=HEDGE),
    dict(type="redoubt", poly=FORT_POLY),
    # the town burns about ten and is put out by midnight; the bridges are fired as the pickets cross
    dict(type="smoke", at=[150, 1900], rate=0.6, spread=120, **{"from": "1864-11-30 22:00", "until": "1864-12-01 00:00"}),
    dict(type="smoke", at=list(RR_BRIDGE[0]), rate=0.8, spread=40, **{"from": "1864-12-01 02:30", "until": "1864-12-01 03:00"}),
    dict(type="smoke", at=list(WAGON_BRIDGE[0]), rate=0.8, spread=40, **{"from": "1864-12-01 02:30", "until": "1864-12-01 03:00"}),
    # places
    dict(name="Franklin", at=[SQUARE[0] - 160, SQUARE[1] + 90]),
    dict(name="Carter house", at=[CARTER[0] - 150, CARTER[1] + 40]),
    dict(name="Carter cotton gin (about here)", at=[GIN[0] + 300, GIN[1] - 60]),
    dict(name="Lotz house", at=[P['lotz'][0] + 130, P['lotz'][1] + 30]),
    dict(name="Carnton, the McGavock house", at=[P['carnton'][0], P['carnton'][1] + 60]),
    dict(name="Fort Granger", at=[FORT[0] + 260, FORT[1] + 20]),
    dict(name="Winstead Hill", at=[P['winstead'][0], P['winstead'][1] + 90]),
    dict(name="Breezy Hill", at=[P['breezy'][0] + 180, P['breezy'][1] - 90]),
    dict(name="Neely house (about here)", at=[NEELY[0] + 230, NEELY[1]]),
    dict(name="Privet Knob (about here)", at=[PRIVET[0] - 60, PRIVET[1] - 90]),
    dict(name="Bostick place (about here)", at=[BOSTICK[0] - 120, BOSTICK[1] - 80]),
    dict(name="McGavock's Ford (about here)", at=[FORD[0] - 200, FORD[1] - 110]),
    dict(name="Harpeth River", at=[-200, 2480], rot=-20),
    dict(name="Harpeth River", at=[2150, -1150], rot=-80),
    dict(name="to Nashville", at=[560, 2870], rot=-85),
]
for f in features:
    if "at" in f and f.get("type") != "smoke" and "River" not in f.get("name", ""):
        assert on_land(f["at"]) and on_map(f["at"], 50), (f.get("name"), f["at"], "a label off the map or off the land")
# Labels on the screen are 15 px; with the whole 6 km sheet across a 1536 px window, about 30 m a letter.
def label_box(f): w = len(f["name"]) * 16; return (f["at"][0] - w, f["at"][1] - 30, f["at"][0] + w, f["at"][1] + 30)
FLAT = [f for f in features if f.get("name") and "at" in f and "rot" not in f and f.get("type") != "smoke"]
CLASH = [(a["name"], b["name"]) for i, a in enumerate(FLAT) for b in FLAT[i + 1:]
         if (lambda p, q: p[0] < q[2] and q[0] < p[2] and p[1] < q[3] and q[1] < p[3])(label_box(a), label_box(b))]
assert not CLASH, ("labels on labels", CLASH)

# ---- order of battle: (id, side, short, name, commander, type, strength, extra) ----
# Brigades. Only four strengths are recorded: Lane's 1,666, Cockrell's 696, the 100th Ohio's 250 and the 79th Illinois's
# 212. Every other figure is the note's estimate: for the Confederates each division's 10 December return plus its loss
# at Franklin, shared by the December returns; for the Union a share of Cox's corps totals. No caption states one.
# Batteries carry about 25 men a gun. `ranks` sets each line's depth so that its front is about the length the reports
# give it.
def G(n, men=None): return dict(guns=n)
OOB = [
    # Army of the Ohio, Schofield. XXIII Corps, Cox, commanding the line: Reilly's division, left to the Columbia pike
    ("stiles", "union", "Stiles", "Stiles's (Henderson's) brigade: 120th, 63rd, 128th Indiana in line, the 112th Illinois in reserve", "Col. Israel N. Stiles", "infantry", 1700, dict(ranks=6)),
    ("casement", "union", "Casement", "Casement's brigade: 65th Indiana, 65th Illinois, 124th Indiana in line, the 5th Tennessee in reserve", "Col. John S. Casement", "infantry", 1600, dict(ranks=3)),
    ("reilly", "union", "Reilly", "Reilly's brigade, the front line: the 100th Ohio on the pike, 250 men, and the 104th Ohio", "Brig. Gen. James W. Reilly", "infantry", 600, dict(ranks=2)),
    ("reilly2", "union", "Reilly's second line", "Reilly's brigade, the second line: 12th and 16th Kentucky, 8th Tennessee, and the new 175th Ohio behind them", "Brig. Gen. James W. Reilly", "infantry", 1500, dict(ranks=6)),
    # Ruger's division, the Columbia pike to the Carter's Creek pike
    ("strickland", "union", "Strickland", "Strickland's brigade, the front line: 50th Ohio on the pike, 72nd Illinois", "Col. Silas A. Strickland", "infantry", 1000, dict(ranks=3)),
    ("strickland2", "union", "Strickland's second line", "Strickland's brigade, the second line on the retrenchment: 44th Missouri, 183rd Ohio", "Col. Silas A. Strickland", "infantry", 1300, dict(ranks=4)),
    ("moore", "union", "Moore", "Moore's brigade, one thin line: 111th Ohio, 129th Indiana, 107th Illinois, 23rd Michigan, 118th Ohio, 80th Indiana, left to right", "Col. Orlando H. Moore", "infantry", 1900, dict(ranks=3)),
    # IV Corps, Stanley. Kimball's division, the Carter's Creek pike to the river below the town
    ("grose", "union", "Grose", "Grose's brigade of Kimball's division: 84th, 30th, 9th Indiana, 75th, 80th, 84th Illinois, 77th Pennsylvania", "Brig. Gen. William Grose", "infantry", 1700, dict(ranks=3)),
    ("kirby", "union", "Kirby", "Kirby's brigade of Kimball's division: 21st, 38th Illinois, 31st, 81st Indiana, 90th, 101st Ohio", "Col. Isaac M. Kirby", "infantry", 1700, dict(ranks=2)),
    ("whitaker", "union", "Whitaker", "Whitaker's brigade of Kimball's division: 35th Indiana, 21st, 23rd Kentucky, 40th, 45th, 51st Ohio, 96th Illinois", "Brig. Gen. Walter C. Whitaker", "infantry", 1700, dict(ranks=2)),
    # Wagner's division: two brigades on the outpost line, Opdycke's behind the Carter house
    ("lane", "union", "Lane", "Lane's brigade of Wagner's division, 1,666 on 29 November: 100th Illinois, 40th, 57th Indiana, 28th Kentucky, 26th, 97th Ohio", "Col. John Q. Lane", "infantry", 1666, dict(ranks=3)),
    ("conrad", "union", "Conrad", "Conrad's brigade of Wagner's division, about half of it recruits and drafted men: 15th Missouri, 51st, 79th, 42nd Illinois, 64th, 65th Ohio", "Col. Joseph Conrad", "infantry", 1800, dict(ranks=2)),
    ("opdycke", "union", "Opdycke", "Opdycke's brigade of Wagner's division: 36th, 44th, 73rd, 74th and 88th Illinois, 125th Ohio, 24th Wisconsin", "Col. Emerson Opdycke", "infantry", 1500, dict(ranks=6)),
    # Wood's division, north of the river
    ("beatty", "union", "Beatty", "Beatty's brigade of Wood's division (Knefler's in Wikipedia's list)", "Brig. Gen. Samuel Beatty", "infantry", 1500, dict(ranks=3)),
    ("streight", "union", "Streight", "Streight's brigade of Wood's division", "Col. Abel D. Streight", "infantry", 1500, dict(ranks=3)),
    ("post", "union", "Post", "Post's brigade of Wood's division", "Col. P. Sidney Post", "infantry", 1500, dict(ranks=3)),
    # The batteries, about four guns each on the day
    ("thomasson", "union", "1st Kentucky", "1st Kentucky Battery, in the works left of the Columbia pike", "Capt. Theodore S. Thomasson", "artillery", 100, G(4)),
    ("baldwin", "union", "6th Ohio", "6th Ohio Battery, the section at the cotton gin salient", "Lt. Aaron P. Baldwin", "artillery", 50, G(2)),
    ("baldwin2", "union", "6th Ohio", "6th Ohio Battery, the section left of the Lewisburg pike", "Lt. Aaron P. Baldwin", "artillery", 50, G(2)),
    ("burdick", "union", "20th Ohio", "20th Ohio Battery, by the Carter house", "Lt. John S. Burdick (mortally wounded)", "artillery", 100, G(4)),
    ("ziegler", "union", "Battery B", "Battery B, Pennsylvania Light Artillery, on Ruger's right at the Carter's Creek pike", "Capt. Jacob Ziegler", "artillery", 100, G(4)),
    ("canby", "union", "Battery M", "Battery M, 4th U.S. Artillery, on the knoll at the extreme left", "Lt. Samuel Canby", "artillery", 100, G(4)),
    ("marshall", "union", "Battery G", "Battery G, 1st Ohio Light Artillery, four guns by the railroad", "Capt. Alexander Marshall", "artillery", 100, G(4)),
    ("mitchell", "union", "Mitchell's section", "Mitchell's section of Battery G, 1st Ohio, out with Wagner on the outpost line", "Capt. Alexander Marshall", "artillery", 50, G(2)),
    ("white", "union", "Bridges' Illinois", "Bridges' Illinois Battery, in reserve by the pike", "Lt. Lyman A. White", "artillery", 100, G(4)),
    ("scovill", "union", "Battery A", "Battery A, 1st Ohio Light Artillery", "Lt. Charles W. Scovill (wounded)", "artillery", 100, G(4)),
    ("cockerill", "union", "Battery D", "Battery D, 1st Ohio Light Artillery, 3-inch rifles in Fort Granger", "Capt. Giles J. Cockerill", "artillery", 100, G(4)),
    # Wilson's cavalry: only Croxton's brigade is on the map
    ("croxton", "union", "Croxton", "Croxton's cavalry brigade: 8th Iowa, 4th Kentucky Mounted Infantry, 2nd Michigan, 1st Tennessee", "Brig. Gen. John T. Croxton", "cavalry", 1000, dict(ranks=4)),

    # Army of Tennessee, Hood. Stewart's Corps: Loring's division
    ("scott", "confederate", "Scott", "Scott's brigade of Loring's division", "Brig. Gen. Thomas M. Scott (wounded)", "infantry", 880, dict(ranks=4)),
    ("featherston", "confederate", "Featherston", "Featherston's brigade of Loring's division", "Brig. Gen. Winfield S. Featherston", "infantry", 1130, dict(ranks=4)),
    ("adams", "confederate", "Adams", "Adams's brigade of Loring's division", "Brig. Gen. John Adams (killed)", "infantry", 1380, dict(ranks=4)),
    # Walthall's division
    ("quarles", "confederate", "Quarles", "Quarles's brigade of Walthall's division", "Brig. Gen. William A. Quarles (wounded, captured)", "infantry", 680, dict(ranks=4)),
    ("reynolds", "confederate", "Reynolds", "Reynolds's brigade of Walthall's division", "Brig. Gen. Daniel H. Reynolds", "infantry", 430, dict(ranks=4)),
    ("shelley", "confederate", "Shelley", "Cantey's brigade of Walthall's division", "Brig. Gen. Charles M. Shelley", "infantry", 920, dict(ranks=4)),
    # French's division (Ector's brigade was guarding the pontoons)
    ("cockrell", "confederate", "Cockrell", "Cockrell's Missouri brigade of French's division, 696 in the fight", "Brig. Gen. Francis M. Cockrell (wounded)", "infantry", 696, dict(ranks=4)),
    ("sears", "confederate", "Sears", "Sears's brigade of French's division", "Brig. Gen. Claudius W. Sears", "infantry", 700, dict(ranks=4)),
    # Cheatham's Corps: Cleburne's division (Smith's brigade was guarding the trains)
    ("govan", "confederate", "Govan", "Govan's brigade of Cleburne's division", "Brig. Gen. Daniel C. Govan", "infantry", 1050, dict(ranks=4)),
    ("granbury", "confederate", "Granbury", "Granbury's Texas brigade of Cleburne's division", "Brig. Gen. Hiram B. Granbury (killed)", "infantry", 900, dict(ranks=4)),
    ("lowrey", "confederate", "Lowrey", "Lowrey's brigade of Cleburne's division", "Brig. Gen. Mark P. Lowrey", "infantry", 1050, dict(ranks=4)),
    # Brown's division
    ("gordon", "confederate", "Gordon", "Gordon's (Vaughan's) brigade of Brown's division", "Brig. Gen. George W. Gordon (captured)", "infantry", 900, dict(ranks=4)),
    ("gist", "confederate", "Gist", "Gist's brigade of Brown's division", "Brig. Gen. States Rights Gist (killed)", "infantry", 1150, dict(ranks=4)),
    ("strahl", "confederate", "Strahl", "Strahl's brigade of Brown's division", "Brig. Gen. Otho F. Strahl (killed)", "infantry", 800, dict(ranks=4)),
    ("jcarter", "confederate", "J. C. Carter", "Carter's (Maney's) brigade of Brown's division", "Brig. Gen. John C. Carter (mortally wounded)", "infantry", 850, dict(ranks=4)),
    # Bate's division
    ("hrjackson", "confederate", "H. R. Jackson", "Jackson's brigade of Bate's division", "Brig. Gen. Henry R. Jackson", "infantry", 880, dict(ranks=3)),
    ("tbsmith", "confederate", "T. B. Smith", "Tyler's brigade of Bate's division", "Brig. Gen. Thomas Benton Smith", "infantry", 650, dict(ranks=3)),
    ("bullock", "confederate", "Bullock", "Finley's brigade of Bate's division", "Col. Robert Bullock (wounded)", "infantry", 570, dict(ranks=3)),
    # Lee's Corps: Johnson's division, which came up after dark, and Clayton's, not engaged
    ("deas", "confederate", "Deas", "Deas's brigade of Johnson's division", "Brig. Gen. Zachariah C. Deas (wounded)", "infantry", 750, dict(ranks=3)),
    ("manigault", "confederate", "Manigault", "Manigault's brigade of Johnson's division", "Brig. Gen. Arthur M. Manigault (wounded)", "infantry", 750, dict(ranks=3)),
    ("sharp", "confederate", "Sharp", "Sharp's brigade of Johnson's division", "Brig. Gen. Jacob H. Sharp (wounded)", "infantry", 750, dict(ranks=3)),
    ("brantley", "confederate", "Brantley", "Brantley's brigade of Johnson's division", "Brig. Gen. William F. Brantley", "infantry", 750, dict(ranks=3)),
    ("clayton", "confederate", "Clayton", "Clayton's division: Stovall's, Gibson's and Holtzclaw's brigades, up after 24 miles and not engaged", "Maj. Gen. Henry D. Clayton", "infantry", 2000, dict(ranks=4)),
    # The two batteries that came up with the infantry
    ("guibor1", "confederate", "Guibor", "A section of Guibor's Missouri battery, between Loring and Walthall", "Capt. Henry Guibor", "artillery", 50, G(2)),
    ("guibor2", "confederate", "Guibor", "A section of Guibor's Missouri battery, between Walthall and French", "Capt. Henry Guibor", "artillery", 50, G(2)),
    ("guibor3", "confederate", "Guibor", "A section of Guibor's Missouri battery, between French and Cheatham", "Capt. Henry Guibor", "artillery", 50, G(2)),
    ("presstman", "confederate", "2nd battery", "A second battery of six guns (Presstman's; the name is uncertain), with Cheatham", "", "artillery", 150, G(6)),
    # Forrest's cavalry on the flanks, fighting on foot
    ("rucker", "confederate", "Rucker", "Rucker's brigade of Chalmers's division", "Col. Edmund W. Rucker", "cavalry", 800, dict(ranks=3)),
    ("biffle", "confederate", "Biffle", "Biffle's brigade, with part of Dibrell's, of Chalmers's division", "Col. Jacob B. Biffle", "cavalry", 700, dict(ranks=3)),
    ("buford", "confederate", "Buford", "Buford's division, Bell's and Crossland's brigades, dismounted between Loring's right and the river", "Brig. Gen. Abraham Buford", "cavalry", 1500, dict(ranks=4)),
]
BASE = {row[0]: row for row in OOB}
assert len(BASE) == len(OOB)
assert (sum(r[1] == "union" for r in OOB), sum(r[1] == "confederate" for r in OOB)) == (28, 30), "28 Union and 30 Confederate units"

# ---- times: 30 November to 1 December 1864, local mean time (UT - 5h47m) ----
UTC = dt.timezone.utc
T0 = dt.datetime(1864, 11, 30, tzinfo=UTC)
def sec(t): return (dt.datetime.strptime(t, "%Y-%m-%d %H:%M:%S" if t.count(":") == 2 else "%Y-%m-%d %H:%M").replace(tzinfo=UTC) - T0).total_seconds()
def fmt(s): s = round(s); return (T0 + dt.timedelta(seconds=s)).strftime("%Y-%m-%d %H:%M" + (":%S" if s % 60 else ""))
def plus(t, mins): return fmt(sec(t) + mins * 60)
def A(hm): return "1864-11-30 " + hm
def B(hm): return "1864-12-01 " + hm
START, END = A("15:00"), B("03:00")

# ---- movement ----
KEYS = {}
def K(t, p, **kw): return dict(t=t, x=round(p[0]), y=round(p[1]), **kw)
def heading(a, b): return round(math.degrees(math.atan2(b[0] - a[0], b[1] - a[1])) % 360)
def dv(h): r = math.radians(h); return (math.sin(r), math.cos(r))
def carried(id, f): return next((k[f] for k in reversed(KEYS.get(id, [])) if f in k), {"state": "line", "strength": BASE[id][6]}.get(f))
def keys(id, ks):  # every leg starts where the unit stands, unless it is coming out of hiding
    have = KEYS.setdefault(id, [])
    if have and ks:
        a, b = have[-1], ks[0]
        assert carried(id, "state") == "hidden" or (a["x"], a["y"]) == (b["x"], b["y"]), (id, a["t"], b["t"], "a leg must start where the unit stands")
        assert sec(b["t"]) >= sec(a["t"]), (id, a["t"], b["t"], "keys out of order")
        if a["t"] == b["t"]: a.update({k: v for k, v in b.items() if k != "t"}); ks = ks[1:]
        elif "h" in b and b["h"] != carried(id, "h") and sec(b["t"]) - sec(a["t"]) > 120 and (a["x"], a["y"]) == (b["x"], b["y"]):
            have.append(K(fmt(sec(b["t"]) - 60), (a["x"], a["y"])))  # wheel in the last minute, so a long halt stays quiet
    have += ks
def last(id): k = KEYS[id][-1]; return (k["x"], k["y"])
def appear(id, t, p, h, state="column", **kw): keys(id, [K(t, p, h=h, state=state, **kw)])
def stand(id, t, **kw): keys(id, [K(t, last(id), **kw)])
def hide(id, t): stand(id, t, state="hidden")
def on_pike(y):  # the point of the Columbia pike at a given y
    for a, b in zip(COLUMBIA, COLUMBIA[1:]):
        if a[1] <= y <= b[1]: f = (y - a[1]) / (b[1] - a[1]); return (round(a[0] + f * (b[0] - a[0])), y)
    raise ValueError(y)
def stewart(s, back=0):  # a place on Stewart's line of 15:30, from its right on the Lewisburg pike (s 0) to its left (s 1)
    x, y = 1850 - 1750 * s, -350 - 800 * s; bx, by = dv(335)
    return (round(x - back * bx), round(y - back * by))

# ---- the places at 15:00 (note 3.2) ----
OPEN = {
    # the Union line, left to right
    'stiles': ((385, 888), 170, "line"), 'canby': ((400, 920), 190, "line"), 'baldwin2': ((350, 880), 180, "line"),
    'marshall': ((250, 930), 190, "line"), 'casement': ((85, 920), 192, "line"),
    'reilly': ((-215, 998), 199, "line"), 'baldwin': (GIN, 190, "line"), 'thomasson': ((-280, 1025), 190, "line"),
    'reilly2': ((-218, 1083), 190, "line"),
    'strickland': ((-458, 1037), 180, "line"), 'strickland2': ((-433, 1092), 180, "line"), 'burdick': ((-370, 1075), 180, "line"),
    'moore': ((-825, 1036), 180, "line"), 'ziegler': ((-1020, 1050), 200, "line"),
    'grose': ((-980, 1360), 265, "line"), 'kirby': ((-880, 1850), 288, "line"), 'whitaker': ((-660, 2325), 302, "line"),
    'opdycke': ((-330, 1310), 180, "line"), 'white': ((-200, 1230), 180, "line"), 'scovill': ((-180, 1290), 180, "line"),
    'lane': ((-665, 564), 189, "line"), 'conrad': ((-140, 566), 172, "line"), 'mitchell': ((-390, 535), 180, "line"),
    'beatty': ((1000, 2250), 180, "line"), 'streight': ((300, 2650), 180, "line"), 'post': ((-200, 2800), 180, "line"),
    'cockerill': (FORT, 170, "line"), 'croxton': ((1800, -60), 160, "line"),
    # Stewart's Corps, forming in line from the Lewisburg pike towards the Columbia pike
    'scott': (stewart(0.09), 335, "line"), 'featherston': (stewart(0.25), 335, "line"), 'adams': (stewart(0.25, 150), 335, "line"),
    'quarles': (stewart(0.42), 335, "line"), 'reynolds': (stewart(0.58), 335, "line"), 'shelley': (stewart(0.5, 150), 335, "line"),
    'cockrell': (stewart(0.8), 335, "line"), 'sears': (stewart(0.8, 150), 335, "line"),
    'guibor1': (stewart(0.333), 335, "line"), 'guibor2': (stewart(0.667), 335, "line"), 'guibor3': ((50, -1220), 340, "line"),
    'buford': ((2050, -550), 330, "line"),
    # Cheatham's Corps, coming over Winstead Hill by the pike
    'govan': (on_pike(-1560), 0, "column"), 'granbury': (on_pike(-1680), 0, "column"), 'lowrey': (on_pike(-1800), 0, "column"),
    'gordon': (on_pike(-1920), 0, "column"), 'gist': (on_pike(-2040), 0, "column"), 'strahl': (on_pike(-2160), 0, "column"),
    'jcarter': (on_pike(-2280), 0, "column"), 'presstman': ((-610, -1700), 0, "line"),
    # Bate behind Winstead Hill, three miles from Franklin; Chalmers on the Carter's Creek pike since noon
    'hrjackson': ((-1300, -2600), 340, "column"), 'tbsmith': ((-1300, -2720), 340, "column"), 'bullock': ((-1300, -2840), 340, "column"),
    'rucker': ((-2300, 350), 50, "line"), 'biffle': ((-2300, 700), 50, "line"),
}
for id, *_ in OOB:
    if id in OPEN: p, h, s = OPEN[id]; appear(id, START, p, h, s)
    else: appear(id, START, COLUMBIA[0], 0, "hidden")  # Lee's divisions, on the pike south of the map

# ==== MOVEMENTS ====

for id in KEYS:
    if sec(KEYS[id][-1]["t"]) < sec(END): keys(id, [K(END, last(id))])

# ---- assemble and check ----
units = []
TOP = {"infantry": 6, "artillery": 6, "cavalry": 15}  # km/h, the fastest any leg may go
for id, side, short, name, commander, type, strength, extra in OOB:
    ks, state = KEYS[id], None
    for a, b in zip(ks, ks[1:]):
        state = a.get("state", state)
        assert sec(b["t"]) > sec(a["t"]), (id, a["t"], b["t"])
        if state == "hidden": continue
        moved = (a["x"], a["y"]) != (b["x"], b["y"])
        assert not (moved and sec(b["t"]) - sec(a["t"]) > 3 * 3600), (id, a["t"], b["t"], "a march leg over three hours")
        kmh = math.dist((a["x"], a["y"]), (b["x"], b["y"])) / (sec(b["t"]) - sec(a["t"])) * 3.6
        assert kmh <= TOP[type], (id, a["t"], b["t"], f"{kmh:.1f} km/h")
        for f in (i / 20 for i in range(1, 20)):  # a leg may cross the river only by a bridge or the ford
            q = (a["x"] + f * (b["x"] - a["x"]), a["y"] + f * (b["y"] - a["y"]))
            assert not wet(q) or crossing(q), (id, a["t"], b["t"], q, "a leg through the water")
    state = None
    for k in ks:
        state = k.get("state", state)
        assert state == "hidden" or on_land((k["x"], k["y"])), (id, k["t"], (k["x"], k["y"]), "off the map or off the land")
    units.append(dict(id=id, side=side, name=name, short=short, commander=commander, type=type, strength=strength, keys=ks, **extra))

# ==== CHAPTERS ====
events = []

battle = dict(
    id="franklin", name="Battle of Franklin", date="1864-11-30", dateText="30 November 1864", place="Franklin, Williamson County, Tennessee",
    origin=dict(lat=LAT0, lon=LON0), extent=2 * EDGE, start=START, end=END, sunrise="06:52", sunset="16:46", speed=60, menPerDot=10,
    water=WATER, terrainExaggeration=2, contourInterval=3, smoke=1.1, trees=dict(density=0.0004), fields=FIELDS,
    wind=dict(x=0.5, y=0.3), view=dict(x=0, y=0, width=6000),
    # Bachelder's convention, Union blue and Confederate red
    sides=dict(union=dict(name="Union (Schofield)", color="#2c4f96", light="#6f8fca", dark="#16294f"),
               confederate=dict(name="Confederate (Hood)", color="#b23a2e", light="#d77a6c", dark="#5c1a14")),
    features=features, units=units, events=events,
)
json.dump(battle, open(HERE + "battle.json", "w"), indent=1)
print(len(units), "units,", len(events), "events,", len(features), "features,",
      sum(u["strength"] for u in units if u["side"] == "union"), "Union,", sum(u["strength"] for u in units if u["side"] == "confederate"), "Confederate")
print("railroad bridge", RR_BRIDGE, "wagon bridge", WAGON_BRIDGE)
