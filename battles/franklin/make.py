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
    dict(type="fence", name="Wagner's outpost line", pts=OUTPOST, **label_on(OUTPOST[1], OUTPOST[2], -150)),
    dict(type="fence", name="Osage orange hedge (about here)", pts=HEDGE),
    dict(type="redoubt", poly=FORT_POLY),
    # the town burns about ten and is put out by midnight; the bridges are fired as the pickets cross
    dict(type="smoke", at=[150, 1900], rate=0.6, spread=120, **{"from": "1864-11-30 22:00", "until": "1864-12-01 00:00"}),
    dict(type="smoke", at=list(RR_BRIDGE[0]), rate=0.8, spread=40, **{"from": "1864-12-01 02:30", "until": "1864-12-01 03:00"}),
    dict(type="smoke", at=list(WAGON_BRIDGE[0]), rate=0.8, spread=40, **{"from": "1864-12-01 02:30", "until": "1864-12-01 03:00"}),
    # places
    dict(name="Franklin", at=[SQUARE[0] - 160, SQUARE[1] + 90]),
    dict(name="Carter house", at=[CARTER[0] - 150, CARTER[1] + 40]),
    dict(name="Carter cotton gin (about here)", at=[GIN[0] + 215, GIN[1] + 75]),
    dict(name="Lotz house", at=[P['lotz'][0] + 130, P['lotz'][1] + 30]),
    dict(name="Carnton, the McGavock house", at=[P['carnton'][0], P['carnton'][1] + 60]),
    dict(name="Fort Granger", at=[FORT[0] + 30, FORT[1] + 150]),
    dict(name="Winstead Hill", at=[P['winstead'][0], P['winstead'][1] + 90]),
    dict(name="Breezy Hill", at=[P['breezy'][0] + 180, P['breezy'][1] - 90]),
    dict(name="Neely house (about here)", at=[NEELY[0] + 230, NEELY[1]]),
    dict(name="Privet Knob (about here)", at=[PRIVET[0] - 60, PRIVET[1] - 90]),
    dict(name="Bostick place (about here)", at=[BOSTICK[0] - 200, BOSTICK[1] - 20]),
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
    ("croxton", "union", "Croxton", "Croxton's cavalry brigade: 8th Iowa, 4th Kentucky Mounted Infantry, 2nd Michigan, 1st Tennessee", "Croxton", "cavalry", 1000, dict(ranks=4)),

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
    ("granbury", "confederate", "Granbury", "Granbury's brigade of Cleburne's division", "Brig. Gen. Hiram B. Granbury (killed)", "infantry", 900, dict(ranks=4)),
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
    ("guibor1", "confederate", "Guibor", "A section of Guibor's Missouri battery, between Loring and Walthall", "Guibor", "artillery", 50, G(2)),
    ("guibor2", "confederate", "Guibor", "A section of Guibor's Missouri battery, between Walthall and French", "Guibor", "artillery", 50, G(2)),
    ("guibor3", "confederate", "Guibor", "A section of Guibor's Missouri battery, between French and Cheatham", "Guibor", "artillery", 50, G(2)),
    ("presstman", "confederate", "2nd battery", "A second battery of six guns (Presstman's; the name is uncertain), with Cheatham", "", "artillery", 150, G(6)),
    # Forrest's cavalry on the flanks, fighting on foot
    ("rucker", "confederate", "Rucker", "Rucker's brigade of Chalmers's division", "Rucker", "cavalry", 800, dict(ranks=3)),
    ("biffle", "confederate", "Biffle", "Biffle's brigade, with part of Dibrell's, of Chalmers's division", "Biffle", "cavalry", 700, dict(ranks=3)),
    ("buford", "confederate", "Buford", "Buford's division, Bell's and Crossland's brigades, dismounted between Loring's right and the river", "Buford", "cavalry", 1500, dict(ranks=4)),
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

def path_from(id, pts):
    out = [last(id)] + [tuple(p) for p in pts]
    return [p for i, p in enumerate(out) if i == 0 or math.dist(p, out[i - 1]) > 5]
def mv(id, t0, t1, *pts, h=None, state="line", moving="column", loss=0, **kw):  # from where it stands at t0 to the last point at t1, times spread by distance
    if loss: kw["strength"] = carried(id, "strength") - loss
    pts = path_from(id, pts)
    if len(pts) < 2: return stand(id, t1, state=state, **({"h": h} if h is not None else {}), **kw)
    d = [0]
    for a, b in zip(pts, pts[1:]): d.append(d[-1] + math.dist(a, b))
    ks = [K(t0, pts[0], h=heading(pts[0], pts[1]), state=moving)]
    for i in range(1, len(pts) - 1): ks.append(K(fmt(sec(t0) + (sec(t1) - sec(t0)) * d[i] / d[-1]), pts[i], h=heading(pts[i], pts[i + 1])))
    ks.append(K(t1, pts[-1], h=heading(pts[-2], pts[-1]) if h is None else h, state=state, **kw))
    keys(id, ks)
PACE = 3.6  # km/h, a column of foot on the road
def walk(id, t0, *pts, h=None, state="line", kmh=PACE, **kw):  # at a marching pace from t0; returns the arrival time
    pts = path_from(id, pts); t = sec(t0)
    ks = [K(t0, pts[0], h=heading(pts[0], pts[1]), state="column")]
    for i in range(1, len(pts)):
        t += math.dist(pts[i - 1], pts[i]) / (kmh / 3.6)
        ks.append(K(fmt(t), pts[i], h=heading(pts[i], pts[i + 1]) if i + 1 < len(pts) else (h if h is not None else heading(pts[i - 1], pts[i]))))
    ks[-1].update(state=state, **kw); keys(id, ks); return ks[-1]["t"]
def enter(id, t, p, *pts, h=None, state="line", kmh=PACE, **kw):  # comes on at p, hidden till then, and marches on
    appear(id, t, p, heading(p, pts[0]) if pts else 0)
    return walk(id, plus(t, 1), *pts, h=h, state=state, kmh=kmh, **kw) if pts else t
def fight(id, t0, t1, loss=0, h=None, after="line", state="firing"):  # firing from t0, or its arrival if later, to t1 where it stands, losing `loss` men
    t0 = max(t0, KEYS[id][-1]["t"], key=sec)
    stand(id, t0, state=state, **({"h": h} if h is not None else {})); stand(id, t1, state=after, strength=carried(id, "strength") - loss)
def charge(id, t0, t1, *pts, h=None, loss=0, state="firing"): mv(id, t0, t1, *pts, h=h, state=state, moving="charge", loss=loss)
def advance(id, t0, t1, *pts, h=None, state="line"): mv(id, t0, t1, *pts, h=h, state=state, moving="line")
def back(id, t0, t1, *pts, h=None, loss=0, state="line"): mv(id, t0, t1, *pts, h=h, state=state, moving="retreat", loss=loss)
def rout(id, t0, t1, *pts, h=None, loss=0, state="line"): mv(id, t0, t1, *pts, h=h, state=state, moving="rout", loss=loss)
def road(line, a, b): return along(line, a, b)[1:]
# The way out at midnight: by the pike or the Carter's Creek pike to the square and over the wagon bridge, or along the
# railroad and over its bridge; then north off the map for Nashville. Hidden on reaching the edge.
def over_wagon(id, t0, via=COLUMBIA):
    hide(id, plus(walk(id, t0, *road(via, last(id), SQUARE), TO_BRIDGE[1], *WAGON_BRIDGE, NASHVILLE[1], (420, 2950), state="column"), 1))
# The railroad north of the Lewisburg pike runs along the river's edge on the DEM, so the way to its bridge is through
# the town just west of it [INF]
RAIL_WAY = [(86, 1031), (56, 1534), (300, 1720), (520, 1960), RAILROAD[-3]]
def over_rail(id, t0):
    hide(id, plus(walk(id, t0, *RAIL_WAY, *RR_BRIDGE, (780, 2300), (720, 2600), (650, 2950), state="column"), 1))

# ---- 15:00 to 15:45: Bate's flank march, Cheatham forms, Croxton falls back (note 3.2, 3.3, 3.6) ----
# "About 3 o'clock" Cheatham sends Bate by the left flank round the hills to the Carter's Creek pike, to guide on the
# Bostick house; the route goes through the hollows north of the hill mass [INF]. He forms H. R. Jackson's brigade on
# the right and T. B. Smith's on the left, Bullock's in support, then moves Bullock's to the left beyond the pike.
BATE_ROUTE = [(-1500, -1200), (-1300, -300), (-1750, 330)]
walk("hrjackson", START, *BATE_ROUTE, (-1665, 265), h=52, kmh=2.6)
walk("tbsmith", plus(START, 5), *BATE_ROUTE, (-1835, 435), h=58, kmh=2.6)
walk("bullock", plus(START, 10), *BATE_ROUTE, (-1856, 244), h=52, kmh=2.6)
mv("bullock", A("16:33"), A("16:45"), (-1950, 640), h=55)
# Cheatham's two divisions come over Winstead Hill by the pike and form at its foot: Cleburne east of the pike, his
# left on it, Granbury's and Govan's in front and Lowrey's behind; Brown west of it, Gordon's on the pike and Gist's on
# his left, Strahl's behind Gordon and Carter's behind Gist (which of Cleburne's front brigades was by the pike is [GK])
CHEATHAM = {'govan': (-140, -1350), 'granbury': (-420, -1450), 'lowrey': (-280, -1560),
            'gordon': (-760, -1490), 'gist': (-1020, -1460), 'strahl': (-760, -1640), 'jcarter': (-1020, -1610)}
for i, (id, p) in enumerate(CHEATHAM.items()): mv(id, plus(START, 5 + 2 * i), A("15:38"), p, h=0)
# Croxton's cavalry, pressed by infantry since two, falls back down the Lewisburg pike; Buford's dismounted men drive
# his rear guard over McGavock's Ford, and he goes off east to the fight at Hughes's Ford
mv("buford", A("15:33"), A("15:53"), (1700, -20), h=320)
fight("buford", A("15:53"), A("16:15"))
back("croxton", A("15:36"), A("15:46"), FORD_LINE[0], h=40, state="retreat")
mv("croxton", A("15:47"), A("15:56"), FORD_LINE[1], h=80, state="column", moving="column")
walk("croxton", A("15:57"), (2300, 280), (2950, 350), state="column", kmh=8); hide("croxton", A("16:30"))
# Wood's division north of the river: Beatty's brigade is started for Hughes's Ford at 15:30 and sent instead to the
# left flank of the fort at 15:45
mv("beatty", A("15:30"), A("15:45"), (1250, 2200), h=90)
mv("beatty", A("15:46"), A("16:00"), (1100, 2000), h=180)
# Scovill takes his guns to the right of the pike with the 20th Ohio at 15:30
mv("scovill", A("15:30"), A("15:40"), (-400, 1110), h=180)

# ---- 15:45: the line steps off (note 3.3) ----
# Cleburne and Brown come straight up both sides of the pike, 1,950 m to the outpost in about 25 minutes
OUT = {'granbury': (-290, 430), 'govan': (0, 470), 'gordon': (-480, 420), 'gist': (-760, 470),
       'lowrey': (-170, 300), 'strahl': (-560, 300), 'jcarter': (-850, 330)}
for id, t in (('granbury', "16:08"), ('govan', "16:08"), ('gordon', "16:08"), ('gist', "16:10")):
    advance(id, A("15:45"), A(t), OUT[id], h=0); charge(id, A(t), plus(A(t), 2), (OUT[id][0], OUT[id][1] + 20), h=0)
for id, t in (('lowrey', "16:15"), ('strahl', "16:15"), ('jcarter', "16:16")): advance(id, A("15:46"), A(t), OUT[id], h=0)
# Stewart's Corps comes north-west down the funnel between the river and the pike, re-forming once on the way; the
# front closes from 1,900 m to about 750 m, a column of brigades. Shelley's brigade takes Reynolds's place in front
# when Reynolds goes round a brier thicket
STEWART = {  # (halfway, at the halt; the front of the works or the hedge; time there)
    'scott': ((900, 50), (400, 815), "16:20"), 'featherston': ((830, 150), (230, 830), "16:20"),
    'adams': ((800, 80), (90, 860), "16:30"), 'quarles': ((560, -100), (-40, 910), "16:28"),
    'shelley': ((520, -170), (-70, 870), "16:30"), 'reynolds': ((420, -80), (60, 760), "16:35"),
    'sears': ((350, 300), (-120, 860), "16:32"),
}
for id, (half, front, t) in STEWART.items():
    advance(id, A("15:45"), A("16:05"), half, h=320); stand(id, A("16:10"))
    charge(id, A("16:10"), A(t), front, h=340 if front[0] > 0 else 0, state="firing" if id != "reynolds" else "line")
advance("cockrell", A("15:45"), A("16:10"), (280, 430), h=330)  # French's left overlaps Conrad's left at the outpost
fight("cockrell", A("16:10"), A("16:20"), after="firing")
charge("cockrell", A("16:20"), A("16:27"), (-150, 925), h=350)
for id in ("guibor1", "guibor2", "guibor3"): fight(id, A("15:50"), A("16:20"))  # [INF] firing in support of the advance
# Johnson's division comes up the pike behind the gap, and Clayton's by half past four after a march of 24 miles
for i, (id, y) in enumerate((('deas', -2050), ('manigault', -2170), ('sharp', -2290), ('brantley', -2410))):
    enter(id, plus(A("15:45"), 4 * i), COLUMBIA[0], *road(COLUMBIA, COLUMBIA[0], on_pike(y)), h=0, state="column")
enter("clayton", A("16:05"), COLUMBIA[0], *road(COLUMBIA, COLUMBIA[0], on_pike(-1550)), h=0, state="column")
# The second battery goes up to the slope of Privet Knob, where Cheatham has his headquarters
walk("presstman", A("15:50"), *road(COLUMBIA, last("presstman"), on_pike(0)), (-650, 30), h=0)

# ---- 16:00 to 16:30: the guns open, the outpost breaks, the break at the Carter house (note 3.3, 3.4) ----
GUNS_OPEN, BREAK, CHASE, DIES = A("16:00:30"), A("16:16:40"), A("16:18"), A("21:01")  # the guns open, the outpost breaks, the chase, the firing dies
for id in ("thomasson", "baldwin", "baldwin2", "canby", "marshall", "burdick", "scovill"): stand(id, GUNS_OPEN, state="firing")
stand("cockerill", A("16:02"), state="firing")
fight("thomasson", GUNS_OPEN, A("16:20"))           # at 1,700 yards; then masked by the men running in
fight("mitchell", A("16:08"), BREAK)
fight("lane", A("16:10"), BREAK, loss=60, after="firing")
fight("conrad", A("16:10"), BREAK, loss=50, after="firing")
for id in ("granbury", "govan", "gordon", "gist"): fight(id, A("16:10"), CHASE, after="firing")
# After about a quarter of an hour both outpost brigades run for the works, the enemy among them; Lane's men are held
# up by the locust abatis. The section with Wagner comes in firing canister
rout("lane", BREAK, A("16:32"), (-560, 1040), (-480, 1330), loss=450, h=180, state="rout")
rout("conrad", BREAK, A("16:31"), (-200, 1000), (-130, 1330), loss=300, h=180, state="rout")
back("mitchell", BREAK, A("16:26"), (-290, 1060), loss=7, h=180, state="line")
charge("granbury", CHASE, A("16:30"), (-265, 968), h=0)
charge("govan", CHASE, A("16:30"), (-150, 945), h=10)
charge("gordon", CHASE, A("16:31"), (-312, 985), (-330, 1070), h=0)  # through the gap in the pike, to the Carter house yard
charge("gist", CHASE, A("16:31"), (-560, 1012), h=10)
charge("lowrey", A("16:22"), A("16:33"), (-200, 905), h=0)
charge("strahl", A("16:22"), A("16:34"), (-450, 1010), h=0)
charge("jcarter", A("16:22"), A("16:36"), (-650, 1012), h=10)
# The break: east of the pike the 100th Ohio's right is pushed back over the works and the 1st Kentucky's gunners are
# driven from their guns; west of it the 50th Ohio and 72nd Illinois fall back some fifty yards to the retrenchment,
# and the 20th Ohio's guns by the Carter house are overrun for a time
back("reilly", A("16:30:40"), A("16:32"), (-205, 1045), loss=30, h=199, state="firing")
stand("thomasson", A("16:31:30"), state="line", strength=93)
back("strickland", A("16:30:40"), A("16:33"), (-480, 1100), loss=120, h=180, state="firing")
fight("strickland2", A("16:31"), DIES, loss=273)
fight("burdick", GUNS_OPEN, A("16:32"), after="line"); stand("burdick", A("16:32:30"), strength=87)
# Opdycke's charge from behind the Carter house across the pike, and Reilly's second line into the breach east of it
charge("opdycke", A("16:33"), A("16:38"), (-330, 1095), h=180)
charge("reilly2", A("16:33:40"), A("16:38"), (-195, 1015), h=195)
charge("reilly", A("16:34"), A("16:38"), (-215, 998), h=199)
back("gordon", A("16:36"), A("16:44"), (-380, 1012), h=0, state="firing", loss=150)  # driven out of the yard to the outer ditch
fight("thomasson", A("16:40"), A("19:00"), loss=3)    # the guns retaken and worked by volunteers
fight("burdick", A("16:42"), DIES)
fight("mitchell", A("16:30"), A("19:00"))
# Brown's and Cleburne's brigades stay in the ditch of the main works until nine, the two lines in places a few rods
# apart; Cleburne's and French's men come at the salient by the gin again and again
for id, loss in (('granbury', 460), ('govan', 540), ('lowrey', 540), ('gordon', 150), ('gist', 360), ('strahl', 240), ('jcarter', 250)):
    fight(id, A("16:27"), DIES, loss=loss)
for id, loss in (('reilly', 89), ('reilly2', 114), ('strickland', 138), ('opdycke', 206), ('moore', 122)):
    fight(id, A("16:30"), DIES, loss=loss)
# Union guns on the left and in the fort; the rifles in Fort Granger fire until dark
fight("baldwin", GUNS_OPEN, A("20:00")); fight("baldwin2", GUNS_OPEN, A("20:00"))
fight("canby", GUNS_OPEN, A("20:00"), loss=9); fight("marshall", GUNS_OPEN, A("19:00"), loss=5)
fight("cockerill", A("16:02"), A("17:15")); fight("scovill", GUNS_OPEN, A("19:00"))
fight("ziegler", A("16:45"), A("19:00"))

# ---- 16:20 to 17:45: the Union left (note 3.5) ----
fight("stiles", A("16:20"), A("17:15"), loss=83)
fight("casement", A("16:20"), A("17:45"), loss=19)    # the firing kept up until dark
charge("adams", A("16:47"), A("16:49"), (90, 905), h=0)  # Adams rides at Casement's works
for id, loss, until in (('scott', 187, "17:15"), ('featherston', 352, "17:15"), ('reynolds', 102, "17:15"),
                        ('adams', 337, "17:45"), ('quarles', 286, "17:45"), ('shelley', 190, "17:45"),
                        ('cockrell', 419, "17:45"), ('sears', 233, "17:45")):
    fight(id, KEYS[id][-1]["t"], A(until), loss=loss, state="firing" if id != "reynolds" else "firing")
# At the end of an hour Stiles's front is clear: Loring's brigades go back to the outpost line
back("scott", A("17:15"), A("17:35"), (260, 600), h=340)
back("featherston", A("17:16"), A("17:36"), (90, 620), h=340)

# ---- 16:25 to 17:40: the Union right, Bate and Chalmers (note 3.6) ----
# Chalmers's whole line advances on foot at 4.30 against Kimball and comes within sixty yards; a line shows on the
# ridge before Kirby and Whitaker about sunset and two or three volleys send it back
advance("rucker", A("16:30"), A("16:48"), (-1180, 1480), h=80)
fight("rucker", A("16:48"), A("17:00"), loss=70)
back("rucker", A("17:00"), A("17:20"), (-1900, 1250), h=60)
advance("biffle", A("16:28"), A("16:46"), (-1180, 1950), h=100)
fight("biffle", A("16:46"), A("16:55"), loss=46)
back("biffle", A("16:55"), A("17:15"), (-2000, 1700), h=80)
fight("grose", A("16:45"), A("17:20"), loss=37)
fight("kirby", A("16:46"), A("17:00"), loss=14)
fight("whitaker", A("16:46"), A("17:01"), loss=9)
# Bate strikes about five, almost dark: his right passes Lane's empty barricade to the works where Gist's and Carter's
# men lie, his centre hits Moore, his left beyond the Carter's Creek pike laps Grose and stops 150 yards short. The
# right holds until morning; the left is driven back to the Bostick hill
advance("hrjackson", A("16:40"), A("16:57"), (-880, 800), h=52); charge("hrjackson", A("16:57"), A("17:02"), (-760, 995), h=20)
advance("tbsmith", A("16:40"), A("16:57"), (-1050, 820), h=58); charge("tbsmith", A("16:57"), A("17:02"), (-930, 1000), h=20)
advance("bullock", A("16:46"), A("16:59"), (-1350, 1000), h=55); charge("bullock", A("16:59"), A("17:04"), (-1140, 1200), h=80)
fight("hrjackson", A("17:02"), DIES, loss=130)
fight("tbsmith", A("17:00"), A("17:30"), loss=80, after="firing"); back("tbsmith", A("17:30"), A("17:45"), (-900, 720), loss=30, h=20)
fight("bullock", A("17:03"), A("17:20"), loss=50, after="firing"); back("bullock", A("17:20"), A("17:40"), (-1100, 760), loss=29, h=40)
# The second battery on the slope of Privet Knob, and later on the Bostick knoll
fight("presstman", A("16:20"), A("17:00"))
walk("presstman", A("17:00"), BOSTICK, h=20); fight("presstman", A("17:12"), A("19:00"))
# The outpost brigades re-form behind the centre and go back into the line: Conrad's rallied and fought until the end,
# and Lane's fought from the works
stand("lane", A("16:50"), state="line", h=180); mv("lane", A("16:55"), A("17:10"), (-640, 1110), h=180)
stand("conrad", A("16:50"), state="line", h=180); mv("conrad", A("16:55"), A("17:10"), (-120, 1120), h=195)
fight("lane", A("17:10"), DIES, loss=128)
fight("conrad", A("17:10"), DIES, loss=47)
# Clayton's division moves up at sundown behind Cheatham and halts just beyond musket range; Stovall's brigade holds
# the old outpost line
walk("clayton", A("16:46"), *road(COLUMBIA, last("clayton"), on_pike(400)), (-400, 470), h=0)

# ---- about 18:15 to 19:00: Johnson's division, about one hour after dark (note 3.4) ----
JOHNSON = {'deas': ((-450, 650), (-450, 975), 119), 'manigault': ((-630, 660), (-620, 980), 91),
           'sharp': ((-810, 670), (-800, 990), 120), 'brantley': ((-990, 680), (-960, 995), 237)}
for i, (id, (form, front, loss)) in enumerate(JOHNSON.items()):
    walk(id, plus(A("17:20"), 2 * i), *road(COLUMBIA, last(id), on_pike(300)), form, h=0, kmh=4)
    charge(id, A("18:46"), A("18:50"), front, h=0)
    fight(id, A("18:50"), A("18:52:30"), loss=loss, after="firing")
    back(id, A("18:52:30"), A("19:12"), form, h=0)

# ---- 19:00 to 03:00: the guns go over the river, and the army withdraws at midnight (note 3.4, 3.7) ----
for id in ("thomasson", "mitchell", "white", "scovill"): over_wagon(id, A("19:00"))
over_wagon("ziegler", A("19:00"), via=CARTERS_CREEK)
over_rail("marshall", A("19:00"))
for id in ("canby", "baldwin2", "baldwin"): over_rail(id, A("20:00"))
over_wagon("burdick", A("21:30"))
over_wagon("lane", A("23:00")); over_wagon("conrad", A("23:30"))
# At twelve: Cox's division by the railroad bridge, Ruger's by the wagon bridge; of the Fourth Corps Wagner's first,
# then Kimball's
for i, id in enumerate(("stiles", "casement", "reilly", "reilly2")): over_rail(id, plus(B("00:02"), 5 * i))
over_wagon("opdycke", B("00:02"))
for i, id in enumerate(("strickland2", "strickland", "moore")): over_wagon(id, plus(B("00:05"), 6 * i))
for i, id in enumerate(("grose", "kirby", "whitaker")): over_wagon(id, plus(B("00:40"), 10 * i), via=CARTERS_CREEK)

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

# Chapters: (time, title, text, camera centre, metres across, playback speed, clock time the sources record or None).
# The times are the officers' watches, which differ by up to an hour on when the blow fell and ran up to a quarter of an
# hour ahead of the sun; the note takes the times most reports share, each ±15 minutes.
CHAPTERS = [
    (A("15:00"), "Franklin, 3 PM", "Last night Schofield's army marched past Hood's at Spring Hill, and Cox's division reached Franklin an hour before dawn. The Harpeth is at its back with no wagon bridge: the railroad bridge has been planked, and a second bridge laid on the posts of the old county bridge. Schofield has ordered the army over the river at six if it is not attacked. Cox's men hold a line of works from the river round to the river below the town, and Wagner has left two brigades, Lane's and Conrad's, about a third of a mile in front of it. Two miles south, Hood's army is forming at the foot of Winstead Hill, and about three Cheatham sends Bate's division round by the left to the Carter's Creek pike. Whether Schofield can hold these works until his army is over the river is the question of the afternoon.", [0, 0], 6000, 60, "3 PM"),
    (A("15:30"), "Hold as long as possible", "About half past three the enemy comes on in three lines and drives in the pickets. Conrad asks whether he is to hold the outpost line. Wagner tells him to hold it as long as possible, and the sergeants are put behind the line with bayonets fixed to keep the men in place; about half of Conrad's brigade are recruits and drafted men. Opdycke would not stay out there: since about half past two his brigade has been massed 200 yards behind the Carter house.", [-400, 650], 2200, 30, "about 3.30 PM"),
    (A("15:45"), "The line steps off", "Hood's line advances, eighteen brigades on a front that runs from the Harpeth to near Privet Knob, nearly 20,000 men by one count. They have two miles of open ground to cross, and the defenders can see the whole of it. Bands are playing. It is a bright, warm afternoon with an hour of sun left. Cheatham's corps comes straight up both sides of the Columbia pike; Stewart's comes down between the pike and the river at a quick step.", [0, -400], 5000, 30, None),
    (A("16:00"), "The guns open", "At four the 1st Kentucky battery, beside the pike, opens with percussion shell on a column 1,700 yards out. The 6th Ohio and 20th Ohio open with it. Across the river, Battery D's rifles in Fort Granger take Stewart's lines in the flank, and Battery M on the knoll by the Lewisburg pike opens at shell range. Squeezed between the river and the pike, Stewart's front closes from more than a mile to under half a mile, and his divisions fall into a column of brigades.", [300, 0], 4000, 30, "4 PM"),
    (A("16:09"), "The outpost", "Cleburne's division strikes Conrad east of the pike and Brown's strikes Lane west of it, and Stewart's left overlaps Conrad's left. Conrad's men fire, and after the second volley the enemy falls back under a small hill, re-forms and comes on again; the 79th Illinois, 212 men, holds its fire to 150 yards. After about a quarter of an hour of firing both brigades break for the works, a third of a mile back, with the enemy among them, and each later says the other broke first. The men in the works cannot fire without hitting their own. Mitchell's section of Battery G comes in firing canister.", [-400, 650], 1500, 20, None),
    (A("16:30"), "The break at the Carter house", "The fugitives and Cleburne's and Brown's men pour through the gap left for the wagons in the pike and over the works on both sides of it. East of the pike the 1st Kentucky's gunners are driven from their four guns; west of it the 50th Ohio and 72nd Illinois fall back some fifty yards to the retrenchment by the Carter buildings, and the 20th Ohio's guns are overrun for a time. Opdycke's brigade charges from behind the Carter house across the pike, and Reilly's second line, the 12th and 16th Kentucky with the 8th Tennessee and the 175th Ohio, goes into the breach east of it. The fighting is hand to hand. Every Confederate inside the works east of the pike is killed or taken, Gordon among the prisoners, and the Kentucky battery's guns are worked again by volunteers.", [-320, 1060], 900, 10, "about 4.30 PM"),
    (A("16:45"), "The hedge and the railroad cut", "Loring's division comes against Stiles and Casement in three lines. The first is stopped at the Osage orange hedge, and part of the second reaches the 128th Indiana's works and plants a colour there; the bearer is killed. By the railroad cut the 120th Indiana is enfiladed. The guns on the knoll and in Fort Granger cross their fire on Stewart's men, and Scott is disabled by a shell. Walthall's line reaches the abatis just east of the pike, and Quarles is wounded. John Adams rides at Casement's works; his horse falls astride the parapet and he dies there. Casement's brigade loses 19 men. The sun sets at a quarter to five.", [200, 840], 1600, 20, None),
    (A("17:00"), "Bate on the Carter's Creek pike", "Bate's division has marched round the hills by the left, about a mile farther than Brown, and strikes about five, almost dark. His right passes Lane's empty barricade to the works where Gist's and Carter's men already lie, his centre hits Moore's thin line, and his left, beyond the Carter's Creek pike, laps round Kimball's line and stops 150 yards short. Two companies of the 183rd Ohio in Moore's centre give way, and Moore fills the gap. Colours are planted twice on the 23rd Michigan's works. Tod Carter, of T. B. Smith's staff, is shot about 500 feet from his father's house. To the north Chalmers's dismounted cavalry come within sixty yards of Kimball's works and go no farther.", [-950, 1050], 1800, 20, "about 5 PM"),
    (A("17:15"), "The cotton gin", "At the salient by the Carter cotton gin, Cleburne's division, and French's and Walthall's men on its right, come at the works again and again; the 100th Ohio, 250 men, counts six distinct charges. The 6th Ohio's two guns there fire some 550 rounds, and a gunner kills a man in the embrasure with an axe. Cleburne is killed a few rods from the works, and Granbury is killed too. Cockrell's Missouri brigade loses 419 of its 696 men. An hour after the fight began, Stiles's front is clear. It is dark. Six o'clock, the hour Schofield set for crossing the river, finds his army still fighting for its works.", [-200, 960], 900, 30, None),
    (A("18:45"), "Johnson's Division, in the dark", "S. D. Lee puts it about an hour after dark: Johnson's division comes up behind Cheatham's line and goes in west of the Carter house against Strickland's and Moore's works, Deas's, Manigault's, Sharp's and Brantley's brigades. Sharp's men take three stands of colours; Brantley's, under a severe enfilade, lose most. Deas and Manigault are wounded. It is thrown back after a single assault. In the ditch in front of the works Brown's division has no general officer left, and in places the two lines are three or four rods apart. The men in the ditch load and pass up muskets to those who fire.", [-600, 950], 1500, 30, None),
    (A("21:00"), "Nine o'clock", "About nine the firing dies. The Fourth Corps journal counted four vigorous assaults and six or seven weak attempts by seven; others counted eleven or thirteen. Most of the batteries have gone back over the river since seven. Cleburne, Adams, Gist, Granbury and Strahl are dead and Carter is dying; Brown, Cockrell, Deas, Manigault, Quarles, Scott and Sharp are wounded, and Gordon is a prisoner. Stanley was shot through the neck at the centre. Off the map to the east, Wilson's cavalry has driven Jackson's division back over the Harpeth by seven.", [-320, 1000], 2000, 60, "about 9 PM"),
    (B("00:00"), "Over the Harpeth", "At twelve the army leaves its works. Cox's division crosses by the railroad bridge and Ruger's by the wagon bridge below it; of the Fourth Corps, Wagner's division goes first and Kimball's after it. Skirmishers stay in the works an hour longer. The Union lost 2,326, nearly half of them missing, most from the two outpost brigades. Hood put his own loss at 4,500; Schofield, from the burials and the hospitals, at 6,252. The picket line is over by half past two and the bridges are fired, and by three every Union soldier is off the south bank. Wood's division waits on the north bank as the rear guard, and Schofield's column is inside the works at Nashville by noon. Schofield held his works until his army could cross.", [350, 1900], 3000, 60, "midnight"),
]
# Each chapter as the narrator speaks it (docs/specs/narration.md, Period scripts): a spoken documentary story in the
# grave, unhurried voice of a Civil War veteran speaking from memory, grounded in the battle's record without reciting
# every brigade roster or footnote from `text`.
# Chapters whose line waits for the line before to end, so it is not cut off (docs/specs/narration.md, The line and
# its chapter). Their title and caption wait with it; the map does not.
JOINED = set()
# Chapters whose script is cut to fit its time on screen; it may leave facts out and never adds one.
BRIEF = set()

NARRATION = {
    "Franklin, 3 PM": "The night before, Schofield's army had marched past Hood's at Spring Hill, and reached Franklin before dawn. Now the Harpeth lay at its back, with no wagon bridge, and Schofield ordered the army over the river at six if it was not attacked. His men held a line of works from the river round to the river, and two of Wagner's brigades stood a third of a mile out in front of it. Two miles south, Hood's army was forming.",
    "Hold as long as possible": "About half past three, Hood's lines came on and drove in the pickets. Conrad asked whether he was to hold the outpost line. Wagner told him to hold it as long as possible. Half of Conrad's brigade were recruits and drafted men, and sergeants stood behind the line with bayonets fixed to keep them in place.",
    "The line steps off": "Hood's line advanced: eighteen brigades, nearly twenty thousand men by one count, with two miles of open ground to cross, and the defenders could see the whole of it. Bands were playing. It was a bright, warm afternoon, with an hour of sun left.",
    "The guns open": "At four, the Union guns opened. From across the river, the rifles in Fort Granger took Stewart's lines in the flank. Squeezed between the river and the pike, his front closed from more than a mile to under half a mile.",
    "The outpost": "Cleburne's and Brown's divisions struck the two outpost brigades. After about a quarter of an hour of firing, both broke for the works a third of a mile back, with the Confederates among them. The men in the works could not fire without hitting their own.",
    "The break at the Carter house": "Fugitives and attackers poured together through the gap left in the works for the wagons on the pike, and over the works on both sides of it, and Union guns were overrun. Then Opdycke's brigade, massed behind the Carter house, charged across the pike, and Reilly's second line went into the breach east of it. The fighting was hand to hand. Every Confederate inside the works east of the pike was killed or taken.",
    "The hedge and the railroad cut": "Toward the river, Loring's division came on in three lines, and was stopped at an Osage orange hedge while the guns on the knoll and in Fort Granger crossed their fire on it. John Adams rode at the works; his horse fell astride the parapet, and he died there. The sun set at a quarter to five.",
    "Bate on the Carter's Creek pike": "West of the pike, Bate's division had marched round by the left, about a mile farther than Brown, and struck about five, almost dark. His left stopped a hundred and fifty yards short of the works. Tod Carter, a Confederate staff officer, was shot about five hundred feet from his father's house.",
    "The cotton gin": "At the salient by the Carter cotton gin, Cleburne's division and the brigades on its right came at the works again and again; one Ohio regiment counted six distinct charges. The Sixth Ohio battery's two guns there fired some five hundred and fifty rounds, and a gunner killed a man in the embrasure with an axe. Cleburne was killed a few rods from the works. Cockrell's Missouri brigade lost four hundred and nineteen of its six hundred and ninety-six men. Six o'clock, the hour Schofield had set for crossing the river, found his army still fighting for its works.",
    "Johnson's Division, in the dark": "About an hour after dark, Johnson's division came up and went in west of the Carter house. It was thrown back after a single assault. In the ditch in front of the works, the two lines lay in places three or four rods apart, and the men in the ditch loaded and passed up muskets to those who fired.",
    "Nine o'clock": "About nine, the firing died. Five Confederate generals lay dead, Cleburne among them, and a sixth was dying.",
    "Over the Harpeth": "At midnight, Schofield's army left its works and crossed the Harpeth. Nearly half its loss was missing, most of them from the two brigades left out in front. By three, every Union soldier was off the south bank, and the bridges were burning. By noon, the column was inside the works at Nashville. Schofield had held his works until his army could cross.",
}
assert set(NARRATION) == {c[1] for c in CHAPTERS}, "every chapter has a narration script, and no script lacks a chapter"
assert JOINED <= set(NARRATION) and BRIEF <= set(NARRATION), "a joined or brief title that is not a chapter"
# Cues (ADR-0038): words of a chapter's line tied to the moment of the action they name, a sound, or both, in the order
# they are spoken. `at` is the words, and the cue's moment is the first of them. `t` is the time of the action, a key of
# `unit` above: while the line is read, the clock follows the voice to it. `sound` says what is heard, and `take` is the
# library take that stands in for it until Dave auditions it.
# Moved to the narrator's order, all reconstructed minutes (see sources): Croxton driven in at 15:36; the guns at 16:00:30
# and Fort Granger at 16:02; "The outpost" from 16:09, the outpost's break at 16:16:40 and the chase from 16:18; the break
# at the Carter house and the counter-charge from 16:30 to 16:44; Adams's ride at 16:47; Bate's strike at 17:02 and his
# left at 17:04; Johnson's assault at 18:46 to 18:52:30; the firing dies at 21:01; the army leaves its works at 00:02.
def cue(at_, t=None, unit=None, state=None, sound=None, take=None):
    c = dict(at=at_, t=fmt(sec(t)) if t else None, unit=unit, state=state, sound=sound, take=None if take is None else (take if "/" in take else f"percussion/{take}") + ".m4a")
    return {k: v for k, v in c.items() if v is not None}
CUES = {
    "Hold as long as possible": [cue("drove in the pickets", A("15:36"), "croxton", "retreat")],
    "The line steps off": [cue("Hood's line advanced", A("15:45"), "granbury", "line"),
                           cue("Bands were playing", sound="regimental brass bands playing across the plain, far off", take="band-1")],
    "The guns open": [cue("Union guns opened", A("16:00:30"), "thomasson", "firing", sound="field guns opening with shell", take="gun-4"),
                      cue("rifles in Fort Granger", A("16:02"), "cockerill", "firing", sound="three-inch rifles firing from across the river", take="gun-5"),
                      cue("his front closed", A("16:05"), "scott", "line")],
    "The outpost": [cue("struck the two outpost brigades", A("16:10"), "granbury", "firing", sound="rifle-musket volleys at the outpost line", take="common/volley-7"),
                    cue("both broke", BREAK, "conrad", "rout"),
                    cue("with the Confederates among them", A("16:18"), "granbury", "charge")],
    "The break at the Carter house": [cue("poured together", A("16:30:20"), "gordon", "charge"),
                                      cue("Union guns were overrun", A("16:32"), "burdick", "line"),
                                      cue("charged across the pike", A("16:33"), "opdycke", "charge"),
                                      cue("Reilly's second line", A("16:33:40"), "reilly2", "charge"),
                                      cue("hand to hand", unit="opdycke", sound="hand-to-hand fighting at the works: shots, shouts and clubbed muskets", take="melee-1"),
                                      cue("Every Confederate inside", A("16:36"), "gordon", "retreat")],
    "The hedge and the railroad cut": [cue("the guns on the knoll", A("16:46"), "canby", "firing", sound="guns on two sides crossing their fire", take="gun-7"),
                                       cue("John Adams rode at the works", A("16:47"), "adams", "charge")],
    "Bate on the Carter's Creek pike": [cue("struck about five", A("17:02"), "hrjackson", "firing", sound="a division's volleys at the works", take="common/volley-5"),
                                        cue("His left stopped", A("17:04"), "bullock", "firing"),
                                        cue("was shot", A("17:06"), "tbsmith", "firing", sound="a single rifle shot", take="scatter-2")],
    "The cotton gin": [cue("came at the works", A("17:20"), "govan", "firing", sound="volleys at the works, over and over", take="common/volley-5"),
                       cue("fired some five hundred", A("17:35"), "baldwin", "firing", sound="two field guns firing canister at close range", take="gun-7"),
                       cue("Six o'clock", A("18:00"), "reilly", "firing")],
    "Johnson's Division, in the dark": [cue("came up", A("18:46"), "deas", "charge"),
                                        cue("went in west", unit="deas", sound="a brigade's volley in the dark", take="common/volley-4"),
                                        cue("thrown back", A("18:52:30"), "deas", "retreat"),
                                        cue("those who fired", A("18:58"), "gist", "firing", sound="muskets fired from a ditch, one after another", take="scatter-3")],
    "Nine o'clock": [cue("the firing died", DIES, "reilly", "line")],
    "Over the Harpeth": [cue("left its works", B("00:02"), "stiles", "column")],
}
assert set(CUES) <= set(NARRATION), set(CUES) - set(NARRATION)
events = [dict(t=t, title=a, text=b, narration=NARRATION[a], **({"joined": True} if a in JOINED else {}), **({"brief": True} if a in BRIEF else {}),
               at=at_, view=v, speed=s, **({"when": w} if w else {}), **({"cues": CUES[a]} if a in CUES else {})) for t, a, b, at_, v, s, w in CHAPTERS]
for e in events:  # without `when` the card speaks the nearest hour (app.js chapterWhen), so it must be near the frame's clock
    s = sec(e["t"]) % 86400; hh = [n % 12 or 12 for n in (int(s // 3600), int(s // 3600) + 1)]; num = re.search(r"\d+", e.get("when", ""))
    assert not num or int(num[0]) in hh, (e["t"], e["when"], "the card's hour is not the frame's")
    assert "when" in e or abs(s - math.floor(s / 3600 + 0.5) * 3600) <= 15 * 60, (e["t"], e["title"], "give it a when")
    assert e["speed"] in (1, 2, 5, 10, 20, 30, 60, 120, 300, 600, 1800, 3600, 7200), (e["title"], e["speed"], "not a speed the menu offers (sim.js SPEEDS)")
    assert on_land(e["at"]), (e["title"], "a chapter framed off the map")
assert len(events) == 12 and [sec(e["t"]) for e in events] == sorted(sec(e["t"]) for e in events)

OUTCOME = {"result": "Hood's assault failed; Schofield held his works until midnight and withdrew over the Harpeth to Nashville", "losses": [
    ["union", "2,326 by Schofield's return: 189 killed, 1,033 wounded, 1,104 missing, nearly half the loss, most of them from Lane's and Conrad's brigades. Modern work suggests the killed were undercounted. Stanley wounded."],
    ["confederate", "4,500 killed, wounded and prisoners by Hood's report; 6,252 by Schofield's count of 1,750 buried, 3,800 wounded in hospital and 702 prisoners; 4,220 killed and wounded by the army's medical director. Cleburne, Adams, Gist, Granbury and Strahl killed, Carter mortally wounded, Gordon captured; 33 colours taken."]],
    "note": "Most of the battle was fought in dusk and dark: the sun set at 4.46 by local time, with no moon. Hood used two batteries."}
SOURCES = [
    "U.S. War Department, <i>The War of the Rebellion: Official Records of the Union and Confederate Armies</i>, Series I, vol. 45, part 1 (Washington, 1894), read in the Internet Archive's text (<a href='https://archive.org/details/warofrebellionco0045unit_v9s6' target='_blank'>warofrebellionco0045unit_v9s6</a>): the reports of Schofield, Cox, Stanley, Wood, Wagner, Opdycke, Lane, Conrad, Ruger, Moore, Strickland, Reilly, Casement, Stiles, Bridges and the batteries, Wilson, Croxton and Hatch; Hood, Stewart, Loring, Walthall, French, S. D. Lee, Johnson, Bate, Capers, Forrest and Chalmers; the Fourth Corps journal and the returns of 6 November and 10 December.",
    "Jacob D. Cox, <a href='https://archive.org/details/battleoffranklin00coxj' target='_blank'><i>The Battle of Franklin, Tennessee, November 30, 1864: A Monograph</i></a> (New York, 1897): the ground, the works, the cotton gin, the hedge and the abatis, the batteries' places, each regiment's place in the line, and the night.",
    "Wikipedia, <a href='https://en.wikipedia.org/wiki/Battle_of_Franklin' target='_blank'>Battle of Franklin</a>, <a href='https://en.wikipedia.org/wiki/Franklin_Union_order_of_battle' target='_blank'>Franklin Union order of battle</a> and <a href='https://en.wikipedia.org/wiki/Franklin_Confederate_order_of_battle' target='_blank'>Franklin Confederate order of battle</a> (read 29 November 2026), which follow Jacobson and Rupp, Sword and Welcher: the brigade losses, the generals and the medical director's count.",
    "American Battlefield Trust, <a href='https://www.battlefields.org/learn/civil-war/battles/franklin' target='_blank'>Franklin</a> and <a href='https://www.battlefields.org/learn/articles/10-facts-battle-franklin' target='_blank'>10 Facts: The Battle of Franklin</a>: Opdycke's place, the cotton gin's foundation and Tod Carter.",
    "Terrain: " + T["source"] + ", 10 m, sampled to 15 m. A modern quarry pit in the south-west hills is filled from the ground round it; the Harpeth is drawn where the DEM's channel lies at or below 189.5 m. Places from OpenStreetMap contributors (ODbL): the Carter and Lotz houses, the knoll at the Collins farm, Winstead and Breezy Hills, Carnton, Figuers Bluff, the three pikes and the railroad. Sunrise and sunset from the NOAA solar formulae for the place and date, local mean time.",
    "What is reconstructed: no map of the battle was read, so the trace of the works and every unit's place are from the reports' words with OpenStreetMap and the DEM, within 60 to 300 m; the works at the Carter's Creek pike, Kimball's line and the Union left between the railroad cut and the river are the weakest. Only Lane's 1,666, Cockrell's 696, the 100th Ohio's 250 and the 79th Illinois's 212 are recorded strengths; the rest are estimates, and Cleburne's and Brown's losses are estimated at a third to a half. The watches disagree by an hour on when the blow fell; the times most reports share are used, each within a quarter of an hour, and Johnson's attack is placed from 'about one hour after dark'. Bate's route round the hills, the Confederate brigade order in Cleburne's and Loring's divisions, the firing of Guibor's sections in support of the advance, the routes to the two bridges and the Nashville pike north of the river are inferred. Guibor's battery is drawn as three sections and Battery G's section with Wagner apart from the rest. Fort Granger stands on the bluff top, 100 m east of the OpenStreetMap node. The second Confederate battery's name, Presstman's, is uncertain. The cavalry fight at Hughes's Ford, beyond the map's south-east corner, is told but not drawn.",
]

battle = dict(
    id="franklin", name="Battle of Franklin", date="1864-11-30", dateText="30 November 1864", place="Franklin, Tennessee",
    origin=dict(lat=LAT0, lon=LON0), extent=2 * EDGE, start=START, end=END, sunrise="06:52", sunset="16:46", speed=60, menPerDot=10,
    water=WATER, terrainExaggeration=2, contourInterval=3, smoke=1.1, trees=dict(density=0.0004), fields=FIELDS,
    wind=dict(x=0.5, y=0.3), view=dict(x=0, y=0, width=6000),
    # Bachelder's convention, Union blue and Confederate red
    sides=dict(union=dict(name="Union (Schofield)", color="#2c4f96", light="#6f8fca", dark="#16294f"),
               confederate=dict(name="Confederate (Hood)", color="#b23a2e", light="#d77a6c", dark="#5c1a14")),
    features=features, units=units, events=events, outcome=OUTCOME, sources=SOURCES,
)
json.dump(battle, open(HERE + "battle.json", "w"), indent=1)
print(len(units), "units,", len(events), "events,", len(features), "features,",
      sum(u["strength"] for u in units if u["side"] == "union"), "Union,", sum(u["strength"] for u in units if u["side"] == "confederate"), "Confederate")
print("railroad bridge", RR_BRIDGE, "wagon bridge", WAGON_BRIDGE)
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
