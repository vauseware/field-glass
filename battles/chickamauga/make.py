# Builds battles/chickamauga/battle.json. Run from the repo root: python3 battles/chickamauga/make.py
# Local metres from 34.9160N 85.2540W (x east, y north). The 9 km square holds Reed's Bridge and Jay's Mill in the east,
# Alexander's Bridge, the Winfrey and Brock fields, the whole LaFayette Road from Lee and Gordon's Mills past Viniard's,
# Brotherton's, Poe's, Kelly's and McDonald's, the Dyer field, Widow Glenn's, Snodgrass Hill and Horseshoe Ridge,
# Vittetoe's and the McFarland's Gap road to within 600 m of the north-west corner. Crawfish Spring, Glass's Mill, the
# Cloud house, McAfee's Church and Rossville are outside it. Every named place is kept in latitude and longitude below
# and converted once; they are OpenStreetMap points, as the research note gives them. The roads are the note's
# OpenStreetMap vertices in local metres. West Chickamauga Creek is traced from the DEM through the note's points on it.
# The fields are the note's boxes from the road junctions and the reports' words, within about 150 m; the rest of the
# frame is forest, as it was in 1863. Thedford's and Dalton's Fords, the Alexander house and Bragg's and Rosecrans's
# headquarters are placed from words and labelled "about here". Horseshoe Ridge's three hills are the DEM's crests between
# x -1350 and -1950, numbered east to west, as the note asks.
import json, math, re, heapq, datetime as dt
HERE = "battles/chickamauga/"
LAT0, LON0 = 34.9160, -85.2540
KX, KY = 111320 * math.cos(math.radians(LAT0)), 111320  # tools/fetch_terrain.py's metres per degree
def M(lat, lon): return (round((lon - LON0) * KX), round((lat - LAT0) * KY))
EDGE = 4500

# ---- terrain ----
T = json.load(open(HERE + "terrain.json"))
COLS, SP = T["cols"], T["spacing"]; HALF = COLS * SP / 2
assert min(T["z"]) > 0.1, min(T["z"])  # the page draws exactly 0 as missing data; 3DEP has no gaps here
def cell(x, y): return int((HALF - y) / SP), int((x + HALF) / SP)
def centre(r, c): return (-HALF + (c + 0.5) * SP, HALF - (r + 0.5) * SP)
def z(x, y):
    r, c = cell(x, y)
    return T["z"][r * COLS + c] if 0 <= c < COLS and 0 <= r < COLS else 999
def on_map(p, m=0): return max(abs(p[0]), abs(p[1])) <= EDGE - m

# ---- geography: places ----
PLACES = {
    # OpenStreetMap ways and nodes, the ids in the research note (buildings about 15 m, junctions about 10 m)
    'mcdonald': (34.94045, -85.25999), 'mcdonald_x': (34.94161, -85.25878), 'abr_lfr': (34.93616, -85.25942),
    'battle_line_ne': (34.93345, -85.25498), 'kelly': (34.92852, -85.25936), 'poe_n': (34.92432, -85.26054),
    'poe_s': (34.92042, -85.26093), 'brotherton': (34.91771, -85.26097), 'brotherton_rd': (34.91766, -85.26064),
    'dyer_glenn_kelly': (34.91752, -85.26571), 'dyer': (34.91792, -85.27003), 'snodgrass': (34.92923, -85.26834),
    'snodgrass_hill': (34.92785, -85.27051), 'vittetoe': (34.92230, -85.27718), 'bloody_pond': (34.91110, -85.27484),
    'widow_glenn': (34.90744, -85.27244), 'viniard': (34.90285, -85.26162), 'mills': (34.88352, -85.26674),
    'winfrey_x': (34.92297, -85.24454), 'jays_mill': (34.92848, -85.22989), 'reed_jay': (34.93079, -85.22875),
    'reeds_bridge': (34.92983, -85.21776), 'jay_abr': (34.91582, -85.23415), 'alexander': (34.91132, -85.23198),
    'alexanders_bridge': (34.90679, -85.22965),
}
P = {k: M(*v) for k, v in PLACES.items()}
# Placed from the reports' words, not mapped: Dalton's (Hunt's) Ford "a mile below Lee and Gordon's Mills", Thedford's
# Ford between it and Alexander's Bridge, Rosecrans's knoll "on the west side of the Dyer Field, just south of the Dyer
# Road", Bragg's headquarters by Thedford's Ford, and the Poe house beside Poe Road.
DALTON, THEDFORD, KNOLL, BRAGG_HQ, POE = (0, -2580), (1000, -2950), (-1550, 0), (1000, -2800), (-640, 700)

# Horseshoe Ridge: the DEM's three crests between x -1350 and -1950, numbered from east to west as the briefing book does.
def crest(x0, y0, r=60):
    best = max(((z(x, y), (x, y)) for x in range(x0 - r, x0 + r + 1, 10) for y in range(y0 - r, y0 + r + 1, 10)))
    return best[1]
HILL1, HILL2, HILL3 = crest(-1470, 1300), crest(-1630, 1240), crest(-1900, 1250)
assert HILL1[0] > HILL2[0] > HILL3[0] and all(z(*h) > 268 for h in (HILL1, HILL2, HILL3)), (HILL1, HILL2, HILL3)
SPUR_W = crest(-2150, 1170)  # the higher spur west of Hill 3 that Steedman's right held

# ---- geography: lines ----
def inside(x, y, poly):
    c = False
    for i in range(len(poly)):
        (xa, ya), (xb, yb) = poly[i], poly[i - 1]
        if (ya > y) != (yb > y) and x < xa + (xb - xa) * (y - ya) / (yb - ya): c = not c
    return c
def dist_line(p, line):
    best = 1e18
    for (xa, ya), (xb, yb) in zip(line, line[1:]):
        dx, dy = xb - xa, yb - ya; t = max(0, min(1, ((p[0] - xa) * dx + (p[1] - ya) * dy) / (dx * dx + dy * dy or 1)))
        best = min(best, math.hypot(p[0] - xa - t * dx, p[1] - ya - t * dy))
    return best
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
def label_on(a, b, off=0):  # a label at the middle of a-b, along it, `off` metres to its left
    ux, uy = (b[0] - a[0]) / math.dist(a, b), (b[1] - a[1]) / math.dist(a, b)
    rot = math.degrees(math.atan2(-uy, ux)); rot = rot - 180 if rot > 90 else rot + 180 if rot < -90 else rot
    return dict(at=[round((a[0] + b[0]) / 2 - off * uy), round((a[1] + b[1]) / 2 + off * ux)], rot=round(rot))
def label_near(line, p, off=0):  # a label along the stretch of a line nearest p
    i = min(range(len(line) - 1), key=lambda i: dist_line(p, line[i:i + 2]))
    a, b = line[i], line[i + 1]
    if math.dist(a, b) > 600:  # a long straight stretch: centre the label on p's foot
        ux, uy = (b[0] - a[0]) / math.dist(a, b), (b[1] - a[1]) / math.dist(a, b); t = (p[0] - a[0]) * ux + (p[1] - a[1]) * uy
        a, b = (a[0] + (t - 250) * ux, a[1] + (t - 250) * uy), (a[0] + (t + 250) * ux, a[1] + (t + 250) * uy)
    return label_on(a, b, off)

# West Chickamauga Creek: the cheapest way down the DEM between the note's points on it, a cell's cost rising steeply
# with its height above the creek's own level there, so the trace keeps to the trench. It enters at Lee and Gordon's
# Mills, runs east along y -2500 to -3000, turns north past Alexander's Bridge, swings out east and back to Reed's
# Bridge, and leaves by the north edge near x 3900.
def bed(a, b, pad=500):
    (r0, c0), (r1, c1) = cell(*a), cell(*b)
    rlo, rhi = max(0, min(r0, r1) - pad // 22), min(COLS - 1, max(r0, r1) + pad // 22)
    clo, chi = max(0, min(c0, c1) - pad // 22), min(COLS - 1, max(c0, c1) + pad // 22)
    lo = min(T["z"][r * COLS + c] for r in range(rlo, rhi + 1) for c in range(clo, chi + 1))
    cost = lambda r, c: 1 + (T["z"][r * COLS + c] - lo) ** 3
    D, prev, q = {(r0, c0): 0}, {}, [(0, (r0, c0))]
    while q:
        d, (r, c) = heapq.heappop(q)
        if (r, c) == (r1, c1): break
        if d > D[(r, c)]: continue
        for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
            rr, cc = r + dr, c + dc
            if rlo <= rr <= rhi and clo <= cc <= chi:
                nd = d + cost(rr, cc) * math.hypot(dr, dc)
                if nd < D.get((rr, cc), 1e30): D[(rr, cc)] = nd; prev[(rr, cc)] = (r, c); heapq.heappush(q, (nd, (rr, cc)))
    out, k = [], (r1, c1)
    while k != (r0, c0): out.append(k); k = prev[k]
    return [centre(*k) for k in [(r0, c0)] + out[::-1]]
def dp(pts, tol):  # Douglas-Peucker
    if len(pts) < 3: return pts
    (x0, y0), (x1, y1) = pts[0], pts[-1]; Ln = math.hypot(x1 - x0, y1 - y0) or 1
    dist = [abs((x1 - x0) * (y0 - y) - (x0 - x) * (y1 - y0)) / Ln for x, y in pts]
    k = max(range(len(pts)), key=dist.__getitem__)
    return [pts[0], pts[-1]] if dist[k] <= tol else dp(pts[:k + 1], tol)[:-1] + dp(pts[k:], tol)
def low(p, r=120):  # the lowest cell within r metres: the note's creek points are OSM vertices, the trench is the DEM's
    return min(((z(x, y), (x, y)) for x in range(p[0] - r, p[0] + r + 1, 11) for y in range(p[1] - r, p[1] + r + 1, 11) if on_map((x, y), 10)))[1]
CREEK_VIA = [low((-1000, -4480), 300), P['mills'], low((-220, -2612)), low((236, -2534)), low((744, -2980)), low((1291, -2872)),
             P['alexanders_bridge'], low((3500, 300), 200), P['reeds_bridge'], low((3900, 4480), 250)]
CREEK = []
for a, b in zip(CREEK_VIA, CREEK_VIA[1:]): CREEK += bed(a, b)[0 if not CREEK else 1:]
while True:  # cut any spur the trace runs out and back along
    i = next((i for i in range(2, len(CREEK)) if math.dist(CREEK[i], CREEK[i - 2]) < 1), None)
    if i is None: break
    del CREEK[i - 1:i + 1]
CREEK = [(CREEK[0][0], -EDGE)] + [(round(x), round(y)) for x, y in dp(CREEK, 12)] + [(CREEK[-1][0], EDGE)]

ROAD = {  # [OSM] vertices from the note, §1.3; the ends off the map are carried on to the edge along the last stretch
    'lafayette': [(-1600, -4500), (-1463, -3662), (-1334, -3421), (-799, -2088), (-671, -1705), (-673, -1381), (-606, 185), (-573, 426),
                  (-596, 925), (-494, 2242), (-436, 2848), (-438, 3213), (-440, 4500)],
    'reeds': [(-436, 2848), (1413, 2168), (2302, 1645), (3304, 1538)],
    'alexanders': [(-494, 2242), (-89, 1941), (863, 775), (1810, -20), (2008, -521), (2221, -1024)],
    'brotherton': [(-606, 185), (863, 775), (2199, 1387)],
    'jays_mill': [(2302, 1645), (2199, 1387), (2056, 812), (1810, -20)],
    'viniard_alexander': [(-673, -1381), (668, -1059), (2008, -521)],
    'glenn_viniard': [(-669, -1655), (-1130, -1440), (-1681, -952)],
    'glenn_kelly': [(-1480, -587), (-1295, -458), (-1102, -337), (-1033, 60), (-1067, 169), (-938, 869), (-703, 1763), (-494, 2242)],
    'dyer': [(-608, 250), (-1067, 169), (-1462, 214)],
    'vittetoe': [(-998, 1273), (-1497, 1034), (-2113, 700)],
    'dry_valley': [(-1642, -912), (-1511, -618), (-1651, -182), (-1890, 499), (-2134, 856), (-3340, 1734), (-4500, 2580)],
    'mcfarland': [(-436, 2848), (-1054, 2836), (-1888, 2965), (-2711, 3275), (-3932, 3734), (-4500, 3948)],
    'crawfish': [P['widow_glenn'], (-3254, -4500)],  # [INF] the road was not traced: a straight line toward Crawfish Spring
}
def road(name, a, b): return along(ROAD[name], a, b)[1:]
# Where the roads leave the map, 60 m inside the edge
def edge(name, end=-1):
    a, b = (ROAD[name][-2], ROAD[name][-1]) if end == -1 else (ROAD[name][1], ROAD[name][0])
    for f in range(1000, 0, -1):
        p = (a[0] + (b[0] - a[0]) * f / 1000, a[1] + (b[1] - a[1]) * f / 1000)
        if on_map(p, 60): return (round(p[0]), round(p[1]))
S_CRAWFISH, W_MCFARLAND, W_DRY, N_LFR, S_LFR = edge('crawfish'), edge('mcfarland'), edge('dry_valley'), edge('lafayette'), edge('lafayette', 0)

# ---- woods, fields and works ----
def quad(x0, y0, x1, y1): return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
FIELDS = [  # the note's boxes, §1.4, ±150 m; the park keeps its fields on the 1863 lines
    quad(-750, 2250, -150, 2750),                         # McDonald
    [(-560, 950), (-400, 950), (-220, 2150), (-490, 2150)],  # Kelly, widening to the north
    quad(-600, 491, -300, 925),                            # Poe
    quad(-900, 0, -640, 450), quad(-600, 0, -450, 450),    # Brotherton, both sides of the road
    quad(-1500, -350, -1050, 300), quad(-1450, 300, -1000, 1000),  # Dyer, south and north
    quad(-1424, 1411, -986, 1881),                         # Snodgrass [OSM]
    quad(100, -100, 450, 400),                             # Brock
    quad(800, 300, 1200, 800),                             # Winfrey
    quad(2050, 1250, 2350, 1500),                          # Jay's Mill
    quad(-670, -1750, -250, -1250), quad(-1000, -1700, -700, -1250),  # Viniard, east and west of the road
    quad(-1100, -1200, -700, -700),                        # Glenn
    quad(-1600, -1150, -1200, -700),                       # Widow Glenn's
    quad(1900, -900, 2300, -300),                          # Alexander's
]
D19, D20 = "1863-09-19", "1863-09-20"
THOMAS_WORKS = [P['poe_n'], (-315, 1433), P['battle_line_ne'], (-350, 2050)]  # Battle Line Road, bent back west at the north end
JOHNSON_WORKS = [(-50, -200), (-50, 500)]       # "temporary timber breastworks" 600 yards east of the road, ±200
BROTHERTON_WORKS = [(-930, 0), (-880, 600)]     # behind which Wood and Davis stood on the 20th
GLENN_WORKS = [(-1450, -1100), (-1800, -650)]   # Sheridan's, round Widow Glenn's
SNODGRASS_WORKS = [(HILL1[0] + 120, HILL1[1] + 40), HILL1, HILL2, HILL3]  # "hasty breastworks along the crest"
WILDER_FENCE = [(-1000, -1700), (-1000, -1250)]  # the rail barricade on the west edge of the Viniard field
DITCH = [(-900, -1250), (-800, -1550)]           # "which curved around in front of Wilder's position", ±150
def lbl(name, k, dx=0, dy=0): p = P[k] if isinstance(k, str) else k; return dict(name=name, at=[p[0] + dx, p[1] + dy])
features = [
    dict(type="creek", name="West Chickamauga Creek", pts=CREEK, **label_near(CREEK, (3600, 300), 120)),
    dict(type="road", name="LaFayette Road", pts=ROAD['lafayette'], **label_near(ROAD['lafayette'], (-750, -2150), -70)),
    dict(type="road", name="Reed's Bridge Road", pts=ROAD['reeds'], **label_near(ROAD['reeds'], (900, 2400), 60)),
    dict(type="road", name="Alexander's Bridge Road", pts=ROAD['alexanders'], **label_near(ROAD['alexanders'], (1300, 400), -60)),
    dict(type="road", name="Brotherton Road", pts=ROAD['brotherton'], **label_near(ROAD['brotherton'], (1600, 1150), -60)),
    dict(type="road", name="Jay's Mill Road", pts=ROAD['jays_mill'], **label_near(ROAD['jays_mill'], (2120, 1100), -60)),
    dict(type="road", name="Viniard-Alexander Road", pts=ROAD['viniard_alexander'], **label_near(ROAD['viniard_alexander'], (1300, -800), 60)),
    dict(type="road", pts=ROAD['glenn_viniard']), dict(type="road", pts=ROAD['glenn_kelly']), dict(type="road", pts=ROAD['dyer']),
    dict(type="road", pts=ROAD['vittetoe']),
    dict(type="road", name="Dry Valley road", pts=ROAD['dry_valley'], **label_near(ROAD['dry_valley'], (-2800, 1340), 60)),
    dict(type="road", name="McFarland's Gap road", pts=ROAD['mcfarland'], **label_near(ROAD['mcfarland'], (-2300, 3120), 60)),
    dict(type="road", pts=ROAD['crawfish']),
    dict(type="works", name="Thomas's breastworks", pts=THOMAS_WORKS, **{"from": f"{D20} 05:00"}, at=[0, 1300]),
    dict(type="works", pts=JOHNSON_WORKS, **{"from": f"{D19} 18:00"}),
    dict(type="works", pts=BROTHERTON_WORKS, **{"from": f"{D20} 07:00"}),
    dict(type="works", pts=GLENN_WORKS, **{"from": f"{D20} 07:00"}),
    dict(type="works", pts=SNODGRASS_WORKS, **{"from": f"{D20} 13:00"}),
    dict(type="fence", pts=WILDER_FENCE, **{"until": f"{D20} 06:00"}),
    dict(type="trench", name="the ditch", pts=DITCH, at=[-760, -1450]),
    dict(type="smoke", at=list(POE), rate=0.8, spread=25, **{"from": f"{D20} 10:00", "until": f"{D20} 15:00"}),
    lbl("McDonald house", 'mcdonald', -330, 60), lbl("Kelly house", 'kelly', -290, 0), lbl("Kelly field", (-340, 1750), 0, 0),
    lbl("Poe house (about here)", POE, -500, 40), lbl("Brotherton house", 'brotherton', -380, 80),
    lbl("Dyer house", 'dyer', 0, -90), lbl("Dyer field", (-1230, 650)), lbl("Snodgrass house", 'snodgrass', 130, 90),
    lbl("Horseshoe Ridge", (HILL2[0] - 40, HILL2[1] + 190)), lbl("Hill 1", HILL1, 60, -70), lbl("Hill 2", HILL2, 0, -90), lbl("Hill 3", HILL3, 0, -90),
    lbl("Vittetoe house", 'vittetoe', -60, -90), lbl("Bloody Pond", 'bloody_pond', -130, -70),
    lbl("Widow Glenn's", 'widow_glenn', -330, -40), lbl("Viniard house", 'viniard', 450, -40),
    lbl("Lee and Gordon's Mills", 'mills', 520, -40), lbl("Rosecrans's headquarters (about here)", KNOLL, -350, -100),
    lbl("Winfrey field", (1000, 870)), lbl("Brock field", (275, -170)), lbl("Jay's Mill", 'jays_mill', 300, -60),
    lbl("Reed's Bridge", 'reeds_bridge', 0, -100), lbl("Alexander's Bridge", 'alexanders_bridge', 0, -100),
    lbl("Alexander house (about here)", 'alexander', 520, 40),
    lbl("Dalton's Ford (about here)", DALTON, -450, -120), lbl("Thedford's Ford (about here)", THEDFORD, 150, -300),
    lbl("Bragg's headquarters (about here)", BRAGG_HQ, 380, 130),
    dict(name="to Rossville", at=[N_LFR[0] + 230, N_LFR[1] - 80], rot=-90), dict(name="to McFarland's Gap", at=[W_MCFARLAND[0] + 330, W_MCFARLAND[1] + 50]),
    dict(name="to Crawfish Spring", at=[S_CRAWFISH[0] - 330, S_CRAWFISH[1] + 80]),
    dict(name="Missionary Ridge", at=[-3500, -300], rot=-60),
]
for f in features:
    if "at" in f: assert on_map(f["at"], 40), (f.get("name"), "a label off the map")
    if f.get("name") and "at" in f and f.get("type") not in ("creek",): assert dist_line(f["at"], CREEK) > 40, (f["name"], "a label on the creek")
# The skin bakes labels into the map layer at a size fixed for the whole sheet: about 40 m a letter and 75 m high on a
# 9 km map (Gettysburg's 10 km measures 43 and 80). Level labels must not overlap one another.
def label_box(f): w = len(f["name"]) * 22; return (f["at"][0] - w, f["at"][1] - 42, f["at"][0] + w, f["at"][1] + 42)
FLAT = [f for f in features if f.get("name") and "at" in f and "rot" not in f and f.get("type") != "smoke"]
CLASH = [(a["name"], b["name"]) for i, a in enumerate(FLAT) for b in FLAT[i + 1:]
         if (lambda p, q: p[0] < q[2] and q[0] < p[2] and p[1] < q[3] and q[1] < p[3])(label_box(a), label_box(b))]
assert not CLASH, ("labels on labels", CLASH)

# ---- order of battle: (id, side, short, name, commander, type, strength, extra) ----
# Brigades, and each division's batteries as one unit drawn as a gun a battery, as at Gettysburg. Strengths are the
# brigade's or division's own report where the note gives one; the rest are the note's estimates (marked [INF] or
# [CALC] there, ±15 per cent), which no caption states as a count. A battery is taken as about 100 men, from the note's
# totals of about 3,300 Union and 3,200 Confederate gunners. Not drawn: Dan McCook's and Minty's brigades, Post's
# brigade with the trains, Wagner's at Chattanooga, Scott's cavalry at Red House Bridge, and Felix Robertson's reserve
# artillery, which the note did not find.
def G(n): return dict(guns=n)
OOB = [
    # Army of the Cumberland, Rosecrans. XIV Corps, Thomas: Baird's division
    ("scribner", "union", "Scribner", "Scribner's brigade of Baird's division: 38th Indiana, 2nd, 33rd, 94th Ohio, 10th Wisconsin", "Col. Benjamin F. Scribner", "infantry", 1879, {}),
    ("starkweather", "union", "Starkweather", "Starkweather's brigade of Baird's division: 24th Illinois, 79th Pennsylvania, 1st, 21st Wisconsin", "Brig. Gen. John C. Starkweather (wounded)", "infantry", 1600, {}),
    ("king", "union", "King", "King's brigade of regulars, Baird's division: 1st Battalions of the 15th, 16th, 18th and 19th US, 2nd Battalion 18th US", "Brig. Gen. John H. King", "infantry", 1513, {}),
    ("baird_art", "union", "Baird's guns", "Baird's batteries: 4th Indiana, A 1st Michigan (Van Pelt, killed), H 5th US (Burnham, mortally wounded)", "Baird", "artillery", 300, G(3)),
    # Negley's division
    ("jbeatty", "union", "J. Beatty", "John Beatty's brigade of Negley's division: 104th Illinois, 42nd, 88th Indiana, 15th Kentucky", "Brig. Gen. John Beatty", "infantry", 1198, {}),
    ("stanley", "union", "Stanley", "Stanley's brigade of Negley's division: 19th Illinois, 11th Michigan, 18th Ohio", "Col. Timothy R. Stanley (wounded), then Col. William L. Stoughton", "infantry", 1200, {}),
    ("sirwell", "union", "Sirwell", "Sirwell's brigade of Negley's division: 37th Indiana, 21st, 74th Ohio, 78th Pennsylvania; the 21st Ohio carried Colt revolving rifles", "Col. William Sirwell", "infantry", 1600, {}),
    ("negley_art", "union", "Negley's guns", "Negley's batteries: Bridges's Illinois, G and M 1st Ohio", "Negley", "artillery", 300, G(3)),
    # Brannan's division
    ("connell", "union", "Connell", "Connell's brigade of Brannan's division: 82nd Indiana, 17th, 31st Ohio", "Col. John M. Connell", "infantry", 1338, {}),
    ("croxton", "union", "Croxton", "Croxton's brigade of Brannan's division: 10th, 74th Indiana, 4th, 10th Kentucky, 14th Ohio", "Col. John T. Croxton (wounded on the 20th), then Col. William H. Hays", "infantry", 2279, {}),
    ("vanderveer", "union", "Van Derveer", "Van Derveer's brigade of Brannan's division: 87th Indiana, 2nd Minnesota, 9th, 35th Ohio", "Col. Ferdinand Van Derveer", "infantry", 1788, {}),
    ("brannan_art", "union", "Brannan's guns", "Brannan's batteries: D 1st Michigan (Church), C 1st Ohio, I 4th US (Smith)", "Brannan", "artillery", 300, G(3)),
    # Reynolds's division
    ("wilder", "union", "Wilder", "Wilder's mounted infantry of Reynolds's division: 92nd, 98th, 123rd Illinois, 17th, 72nd Indiana, with Spencer rifles, and Lilly's 18th Indiana Battery", "Col. John T. Wilder", "infantry", 2000, {}),
    ("eking", "union", "E. King", "Edward King's brigade of Reynolds's division: 68th, 75th, 101st Indiana, 105th Ohio", "Col. Edward A. King (killed on the 20th), then Col. Milton S. Robinson", "infantry", 1600, {}),
    ("turchin", "union", "Turchin", "Turchin's brigade of Reynolds's division: 18th Kentucky, 11th, 36th, 92nd Ohio", "Brig. Gen. John B. Turchin", "infantry", 1600, {}),
    ("reynolds_art", "union", "Reynolds's guns", "Reynolds's batteries: 19th Indiana (Harris), 21st Indiana (Andrew)", "Reynolds", "artillery", 200, G(2)),
    # XX Corps, McCook: Davis's division
    ("carlin", "union", "Carlin", "Carlin's brigade of Davis's division: 21st, 38th Illinois, 81st Indiana, 101st Ohio", "Brig. Gen. William P. Carlin", "infantry", 1215, {}),
    ("heg", "union", "Heg", "Heg's brigade of Davis's division: 25th, 35th Illinois, 8th Kansas, 15th Wisconsin", "Col. Hans C. Heg (mortally wounded on the 19th), then Col. John A. Martin", "infantry", 1218, {}),
    ("davis_art", "union", "Davis's guns", "Davis's batteries: 2nd Minnesota, 8th Wisconsin", "Davis", "artillery", 200, G(2)),
    # R. W. Johnson's division
    ("willich", "union", "Willich", "Willich's brigade of Johnson's division: 89th Illinois, 32nd Indiana, 15th, 49th Ohio", "Brig. Gen. August Willich", "infantry", 1600, {}),
    ("dodge", "union", "Dodge", "Dodge's brigade of Johnson's division: 79th Illinois, 29th, 30th Indiana, 77th Pennsylvania", "Col. Joseph B. Dodge", "infantry", 1130, {}),
    ("baldwin", "union", "Baldwin", "Baldwin's brigade of Johnson's division: 6th Indiana, 5th Kentucky, 1st, 93rd Ohio", "Col. Philemon P. Baldwin (killed on the 19th), then Col. William W. Berry", "infantry", 1600, {}),
    ("johnson_art", "union", "Johnson's guns", "Johnson's batteries: A 1st Ohio (Goodspeed), 20th Ohio, 5th Indiana", "R. W. Johnson", "artillery", 300, G(3)),
    # Sheridan's division
    ("lytle", "union", "Lytle", "Lytle's brigade of Sheridan's division: 36th, 88th Illinois, 21st Michigan, 24th Wisconsin", "Brig. Gen. William H. Lytle (killed on the 20th), then Col. Silas Miller", "infantry", 1330, {}),
    ("laiboldt", "union", "Laiboldt", "Laiboldt's brigade of Sheridan's division: 44th, 73rd Illinois, 2nd, 15th Missouri", "Col. Bernard Laiboldt", "infantry", 1330, {}),
    ("bradley", "union", "Bradley", "Bradley's brigade of Sheridan's division: 22nd, 27th, 42nd, 51st Illinois", "Col. Luther P. Bradley (wounded on the 19th), then Col. Nathan H. Walworth", "infantry", 1330, {}),
    ("sheridan_art", "union", "Sheridan's guns", "Sheridan's batteries: 11th Indiana, G 1st Missouri, C 1st Illinois", "Sheridan", "artillery", 300, G(3)),
    # XXI Corps, Crittenden: Wood's division
    ("buell", "union", "Buell", "Buell's brigade of Wood's division: 100th Illinois, 58th Indiana, 13th Michigan, 26th Ohio", "Col. George P. Buell", "infantry", 1445, {}),
    ("harker", "union", "Harker", "Harker's brigade of Wood's division: 3rd Kentucky, 64th, 65th, 125th Ohio", "Col. Charles G. Harker", "infantry", 1400, {}),
    ("wood_art", "union", "Wood's guns", "Wood's batteries: 8th Indiana (Estep), 6th Ohio (Bradley)", "Wood", "artillery", 200, G(2)),
    # Palmer's division
    ("cruft", "union", "Cruft", "Cruft's brigade of Palmer's division: 31st Indiana, 1st, 2nd Kentucky, 90th Ohio", "Brig. Gen. Charles Cruft", "infantry", 1280, {}),
    ("hazen", "union", "Hazen", "Hazen's brigade of Palmer's division: 9th Indiana, 6th Kentucky, 41st, 124th Ohio", "Brig. Gen. William B. Hazen", "infantry", 1467, {}),
    ("grose", "union", "Grose", "Grose's brigade of Palmer's division: 84th Illinois, 36th Indiana, 23rd Kentucky, 6th, 24th Ohio", "Col. William Grose", "infantry", 1685, {}),
    ("palmer_art", "union", "Palmer's guns", "Palmer's batteries: B and F 1st Ohio, H and M 4th US", "Palmer", "artillery", 400, G(4)),
    # Van Cleve's division
    ("sbeatty", "union", "S. Beatty", "Samuel Beatty's brigade of Van Cleve's division: 79th Indiana, 9th, 17th Kentucky, 19th Ohio", "Brig. Gen. Samuel Beatty", "infantry", 1384, {}),
    ("dick", "union", "Dick", "Dick's brigade of Van Cleve's division: 44th, 86th Indiana, 13th, 59th Ohio", "Col. George F. Dick", "infantry", 1122, {}),
    ("barnes", "union", "Barnes", "Barnes's brigade of Van Cleve's division: 35th Indiana, 8th, 21st Kentucky, 51st, 99th Ohio", "Col. Sidney M. Barnes", "infantry", 1240, {}),
    ("vc_art", "union", "Van Cleve's guns", "Van Cleve's batteries: 7th Indiana, 26th Pennsylvania, 3rd Wisconsin", "Van Cleve", "artillery", 300, G(3)),
    # Reserve Corps, Granger: Steedman's division
    ("whitaker", "union", "Whitaker", "Whitaker's brigade of Steedman's division: 96th, 115th Illinois, 84th Indiana, 40th Ohio, with the 22nd Michigan and 89th Ohio attached", "Brig. Gen. Walter C. Whitaker", "infantry", 2677, {}),
    ("mitchell", "union", "Mitchell", "Mitchell's brigade of Steedman's division: 78th Illinois, 98th, 113th, 121st Ohio", "Col. John G. Mitchell", "infantry", 1236, {}),
    ("steedman_art", "union", "Steedman's guns", "Steedman's batteries: 18th Ohio, M 1st Illinois", "Steedman", "artillery", 200, G(2)),
    # Army of Tennessee, Bragg. Cheatham's division of Polk's corps
    ("jackson", "confederate", "Jackson", "Jackson's brigade of Cheatham's division: 2nd/1st, 5th Georgia, 2nd Georgia Sharpshooters, 5th, 8th Mississippi", "Brig. Gen. John K. Jackson", "infantry", 1285, {}),
    ("psmith", "confederate", "P. Smith", "Preston Smith's brigade of Cheatham's division: 11th, 12th-47th, 13th-154th, 29th Tennessee", "Brig. Gen. Preston Smith (killed on the 19th), then Col. Alfred J. Vaughan", "infantry", 1500, {}),
    ("maney", "confederate", "Maney", "Maney's brigade of Cheatham's division: 1st-27th, 4th, 6th-9th Tennessee, 24th Tennessee Sharpshooters", "Brig. Gen. George Maney", "infantry", 1177, {}),
    ("wright", "confederate", "Wright", "Wright's brigade of Cheatham's division: 8th, 16th, 28th, 38th, 51st-52nd Tennessee", "Brig. Gen. Marcus J. Wright", "infantry", 1252, {}),
    ("strahl", "confederate", "Strahl", "Strahl's brigade of Cheatham's division: 4th-5th, 19th, 24th, 31st, 33rd Tennessee", "Brig. Gen. Otho F. Strahl", "infantry", 1149, {}),
    ("cheatham_art", "confederate", "Cheatham's guns", "Cheatham's batteries under Maj. Melancthon Smith: Carnes's, Scogin's, Scott's, Smith's, Stanford's", "Maj. Melancthon Smith", "artillery", 500, G(5)),
    # Cleburne's division of Hill's corps
    ("lpolk", "confederate", "L. Polk", "Lucius Polk's brigade of Cleburne's division: 1st Arkansas, 3rd-5th Confederate, 2nd, 35th, 48th Tennessee", "Brig. Gen. Lucius E. Polk", "infantry", 1350, {}),
    ("swood", "confederate", "S. A. M. Wood", "Wood's brigade of Cleburne's division: 16th, 33rd, 45th Alabama, 18th Alabama Battalion, 32nd-45th Mississippi", "Brig. Gen. S. A. M. Wood", "infantry", 1750, {}),
    ("deshler", "confederate", "Deshler", "Deshler's brigade of Cleburne's division: 19th-24th Arkansas, 6th-10th-15th Texas, 17th-18th-24th-25th Texas Cavalry (dismounted)", "Brig. Gen. James Deshler (killed on the 20th), then Col. Roger Q. Mills", "infantry", 1783, {}),
    ("cleburne_art", "confederate", "Cleburne's guns", "Cleburne's batteries under Maj. T. R. Hotchkiss: Calvert's (Key), Douglas's, Semple's", "Maj. T. R. Hotchkiss (wounded)", "artillery", 300, G(3)),
    # Breckinridge's division of Hill's corps
    ("helm", "confederate", "Helm", "Helm's Kentucky brigade of Breckinridge's division: 41st Alabama, 2nd, 4th, 6th, 9th Kentucky", "Brig. Gen. Benjamin H. Helm (mortally wounded on the 20th), then Col. Joseph H. Lewis", "infantry", 1413, {}),
    ("adams", "confederate", "Adams", "Adams's brigade of Breckinridge's division: 32nd Alabama, 13th-20th, 16th-25th, 19th Louisiana, 14th Louisiana Battalion", "Brig. Gen. Daniel W. Adams (wounded and captured on the 20th), then Col. Randall L. Gibson", "infantry", 1202, {}),
    ("stovall", "confederate", "Stovall", "Stovall's brigade of Breckinridge's division: 1st-3rd, 4th Florida, 47th Georgia, 60th North Carolina", "Brig. Gen. Marcellus A. Stovall", "infantry", 897, {}),
    ("breck_art", "confederate", "Breckinridge's guns", "Breckinridge's batteries under Maj. Rice E. Graves: Cobb's, Mebane's, Slocomb's", "Maj. Rice E. Graves (mortally wounded)", "artillery", 266, G(3)),
    # Walker's Reserve Corps: Walker's division (Gist on the 20th) and Liddell's division
    ("ector", "confederate", "Ector", "Ector's brigade of Walker's division: Stone's Alabama and Pound's Mississippi Sharpshooters, 29th North Carolina, 9th, 10th, 14th, 32nd Texas", "Brig. Gen. Matthew D. Ector", "infantry", 1050, {}),
    ("wilson", "confederate", "Wilson", "Wilson's brigade of Walker's division: 25th, 29th, 30th Georgia, 1st Georgia Sharpshooters, 4th Louisiana Battalion", "Col. Claudius C. Wilson", "infantry", 1200, {}),
    ("gist", "confederate", "Gist's", "Gist's brigade of Walker's division, up on the 20th: 46th Georgia, 8th Georgia Battalion, 24th South Carolina", "Col. Peyton H. Colquitt (killed), then Lt. Col. Leroy Napier", "infantry", 980, {}),
    ("walker_art", "confederate", "Walker's guns", "Howell's battery of Walker's division", "Walker", "artillery", 100, G(1)),
    ("govan", "confederate", "Govan", "Liddell's own brigade: 2nd-15th, 5th-13th, 6th-7th, 8th Arkansas, 1st Louisiana", "Col. Daniel C. Govan", "infantry", 1590, {}),
    ("walthall", "confederate", "Walthall", "Walthall's brigade of Liddell's division: 24th, 27th, 29th, 30th, 34th Mississippi", "Brig. Gen. Edward C. Walthall", "infantry", 1590, {}),
    ("liddell_art", "confederate", "Liddell's guns", "Liddell's batteries under Capt. Charles Swett: Fowler's, the Warren Light Artillery", "Capt. Charles Swett", "artillery", 200, G(2)),
    # Forrest's cavalry, dismounted for most of both days
    ("davidson", "confederate", "Davidson", "Davidson's cavalry brigade: 1st, 6th Georgia, 6th North Carolina, Rucker's Legion", "Brig. Gen. Henry B. Davidson", "cavalry", 1000, {}),
    ("dibrell", "confederate", "Dibrell", "Dibrell's cavalry brigade: 4th, 8th, 9th, 10th, 11th Tennessee", "Col. George G. Dibrell", "cavalry", 1200, {}),
    ("armstrong", "confederate", "Armstrong's", "Armstrong's cavalry brigade: 3rd Arkansas, 2nd Kentucky, 6th Tennessee", "Col. James T. Wheeler", "cavalry", 1000, {}),
    # Longstreet's Left Wing on the 20th. Hindman's division of Polk's corps
    ("anderson", "confederate", "Anderson", "Anderson's brigade of Hindman's division: 7th, 9th, 10th, 41st, 44th Mississippi", "Brig. Gen. Patton Anderson", "infantry", 1865, {}),
    ("deas", "confederate", "Deas", "Deas's brigade of Hindman's division: 19th, 22nd, 25th, 39th, 50th Alabama", "Brig. Gen. Zachariah C. Deas", "infantry", 1942, {}),
    ("manigault", "confederate", "Manigault", "Manigault's brigade of Hindman's division: 24th, 28th, 34th Alabama, 10th-19th South Carolina", "Brig. Gen. Arthur M. Manigault", "infantry", 1856, {}),
    ("hindman_art", "confederate", "Hindman's guns", "Hindman's batteries: Garrity's, Dent's, Waters's", "Hindman", "artillery", 300, G(3)),
    # Stewart's division of Buckner's corps
    ("bate", "confederate", "Bate", "Bate's brigade of Stewart's division: 58th Alabama, 37th Georgia, 4th Georgia Sharpshooters, 15th-37th, 20th Tennessee", "Brig. Gen. William B. Bate", "infantry", 1085, {}),
    ("brown", "confederate", "Brown", "Brown's brigade of Stewart's division: 18th, 26th, 32nd, 45th Tennessee, 23rd Tennessee Battalion", "Brig. Gen. John C. Brown (wounded on the 20th), then Col. Edmund C. Cook", "infantry", 1210, {}),
    ("clayton", "confederate", "Clayton", "Clayton's brigade of Stewart's division: 18th, 36th, 38th Alabama", "Brig. Gen. Henry D. Clayton", "infantry", 1450, {}),
    ("stewart_art", "confederate", "Stewart's guns", "Stewart's batteries under Maj. J. W. Eldridge: 1st Arkansas, Dawson's, the Eufaula Artillery", "Maj. J. W. Eldridge", "artillery", 300, G(3)),
    # Preston's division of Buckner's corps, and Buckner's reserve artillery
    ("gracie", "confederate", "Gracie", "Gracie's brigade of Preston's division: 43rd Alabama, Hilliard's Legion (four battalions), 63rd Tennessee", "Brig. Gen. Archibald Gracie", "infantry", 2003, {}),
    ("jkelly", "confederate", "Kelly", "Kelly's brigade of Preston's division: 5th Kentucky, 58th North Carolina, 63rd Virginia", "Col. John H. Kelly", "infantry", 876, {}),
    ("trigg", "confederate", "Trigg", "Trigg's brigade of Preston's division: 1st Florida Cavalry (dismounted), 6th, 7th Florida, 54th Virginia", "Col. Robert C. Trigg", "infantry", 1199, {}),
    ("preston_art", "confederate", "Leyden's guns", "Leyden's battalion, Preston's division artillery", "Leyden", "artillery", 400, G(4)),
    ("williams_art", "confederate", "Williams's guns", "Williams's battalion, Buckner's corps reserve artillery", "Williams", "artillery", 300, G(3)),
    # Bushrod Johnson's provisional division of Hood's corps
    ("fulton", "confederate", "Fulton", "Johnson's own brigade, under Fulton: 17th, 23rd, 25th, 44th Tennessee", "Col. John S. Fulton", "infantry", 869, {}),
    ("gregg", "confederate", "Gregg", "Gregg's brigade of Johnson's division: 3rd, 10th, 30th, 41st, 50th Tennessee, 1st Tennessee Battalion, 7th Texas", "Brig. Gen. John Gregg (wounded on the 19th), then Col. Cyrus A. Sugg", "infantry", 1352, {}),
    ("mcnair", "confederate", "McNair", "McNair's brigade of Johnson's division: 1st, 2nd Arkansas Mounted Rifles, 25th, 4th-31st Arkansas, 39th North Carolina", "Brig. Gen. Evander McNair (wounded on the 20th), then Col. David Coleman", "infantry", 1207, {}),
    ("bj_art", "confederate", "Johnson's guns", "Johnson's batteries: Everett's, Bledsoe's, Culpeper's", "B. R. Johnson", "artillery", 255, G(3)),
    # Hood's division under Law, and McLaws's two brigades under Kershaw, from Virginia; they brought no guns
    ("sheffield", "confederate", "Law's", "Law's Alabama brigade of Hood's division: 4th, 15th, 44th, 47th, 48th Alabama", "Col. James L. Sheffield on the 19th, Col. William F. Perry on the 20th", "infantry", 1330, {}),
    ("robertson", "confederate", "Robertson", "Robertson's Texas brigade of Hood's division: 3rd Arkansas, 1st, 4th, 5th Texas", "Brig. Gen. Jerome B. Robertson", "infantry", 1330, {}),
    ("benning", "confederate", "Benning", "Benning's Georgia brigade of Hood's division: 2nd, 15th, 17th, 20th Georgia", "Brig. Gen. Henry L. Benning", "infantry", 1330, {}),
    ("kershaw", "confederate", "Kershaw", "Kershaw's South Carolina brigade of McLaws's division: 2nd, 3rd, 7th, 8th, 15th South Carolina, 3rd South Carolina Battalion", "Brig. Gen. Joseph B. Kershaw", "infantry", 1850, {}),
    ("humphreys", "confederate", "Humphreys", "Humphreys's Mississippi brigade of McLaws's division: 13th, 17th, 18th, 21st Mississippi", "Brig. Gen. Benjamin G. Humphreys", "infantry", 1850, {}),
]
BASE = {row[0]: row for row in OOB}
assert len(BASE) == len(OOB)
assert (sum(r[1] == "union" for r in OOB), sum(r[1] == "confederate" for r in OOB)) == (41, 46), "41 Union and 46 Confederate units"

# ---- the clock: 19 and 20 September 1863, local mean time (UT - 5h41m) ----
UTC = dt.timezone.utc
T0 = dt.datetime(1863, 9, 19, tzinfo=UTC)
def sec(t): return (dt.datetime.strptime(t, "%Y-%m-%d %H:%M:%S" if t.count(":") == 2 else "%Y-%m-%d %H:%M").replace(tzinfo=UTC) - T0).total_seconds()
def fmt(s): s = round(s); return (T0 + dt.timedelta(seconds=s)).strftime("%Y-%m-%d %H:%M" + (":%S" if s % 60 else ""))
def plus(t, mins): return fmt(sec(t) + mins * 60)
def A(hm): return f"{D19} {hm}"
def B(hm): return f"{D20} {hm}"
START, END = A("06:00"), B("21:00")

# ---- movement ----
KEYS = {}
def K(t, p, **kw): return dict(t=t, x=round(p[0]), y=round(p[1]), **kw)
def heading(a, b): return round(math.degrees(math.atan2(b[0] - a[0], b[1] - a[1])) % 360)
def carried(id, f): return next((k[f] for k in reversed(KEYS.get(id, [])) if f in k), {"state": "line", "strength": BASE[id][6]}.get(f))
def keys(id, ks):  # every leg starts where the unit stands, unless it is coming out of hiding
    have = KEYS.setdefault(id, [])
    if have and ks:
        a, b = have[-1], ks[0]
        assert carried(id, "state") == "hidden" or (a["x"], a["y"]) == (b["x"], b["y"]), (id, a["t"], b["t"], "a leg must start where the unit stands")
        assert sec(b["t"]) >= sec(a["t"]), (id, a["t"], b["t"], "keys out of order")
        if a["t"] == b["t"]: a.update({k: v for k, v in b.items() if k != "t"}); ks = ks[1:]
        elif "h" in b and b["h"] != carried(id, "h") and sec(b["t"]) - sec(a["t"]) > 120:  # wheel in the last minute, so a long halt stays quiet
            have.append(K(fmt(sec(b["t"]) - 60), (a["x"], a["y"])))
    have += ks
def last(id): k = KEYS[id][-1]; return (k["x"], k["y"])
def appear(id, t, p, h, state="line", **kw): keys(id, [K(t, p, h=h, state=state, **kw)])
def path_from(id, pts):
    out = [last(id)] + [tuple(p) for p in pts]
    return [p for i, p in enumerate(out) if i == 0 or math.dist(p, out[i - 1]) > 5]
def stand(id, t, **kw): keys(id, [K(t, last(id), **kw)])
def hide(id, t): stand(id, t, state="hidden")
def lose(kw, id, loss):
    if loss: kw["strength"] = carried(id, "strength") - loss
    return kw
def mv(id, t0, t1, *pts, h=None, state="line", moving="column", loss=0, **kw):  # from where it stands at t0 to the last point at t1, times spread by distance
    lose(kw, id, loss); pts = path_from(id, pts)
    if len(pts) < 2: return stand(id, t1, state=state, **({"h": h} if h is not None else {}), **kw)
    d = [0]
    for a, b in zip(pts, pts[1:]): d.append(d[-1] + math.dist(a, b))
    ks = [K(t0, pts[0], h=heading(pts[0], pts[1]), state=moving)]
    for i in range(1, len(pts) - 1): ks.append(K(fmt(sec(t0) + (sec(t1) - sec(t0)) * d[i] / d[-1]), pts[i], h=heading(pts[i], pts[i + 1])))
    ks.append(K(t1, pts[-1], h=heading(pts[-2], pts[-1]) if h is None else h, state=state, **kw))
    keys(id, ks)
def walk(id, t0, *pts, h=None, state="line", kmh=3.5, loss=0, **kw):  # at a marching pace from t0; returns the arrival time
    lose(kw, id, loss); pts = path_from(id, pts); t = sec(t0)
    ks = [K(t0, pts[0], h=heading(pts[0], pts[1]), state="column")]
    for i in range(1, len(pts)):
        t += math.dist(pts[i - 1], pts[i]) / (kmh / 3.6)
        ks.append(K(fmt(t), pts[i], h=heading(pts[i], pts[i + 1]) if i + 1 < len(pts) else (h if h is not None else heading(pts[i - 1], pts[i]))))
    ks[-1].update(state=state, **kw); keys(id, ks); return ks[-1]["t"]
def fight(id, t0, t1, loss=0, h=None, after="line", state="firing"):  # firing from t0, or its arrival if later, to t1 where it stands, losing `loss` men
    t0 = max(t0, KEYS[id][-1]["t"], key=sec)
    stand(id, t0, state=state, **({"h": h} if h is not None else {})); stand(id, t1, state=after, strength=carried(id, "strength") - loss)
def charge(id, t0, t1, *pts, h=None, loss=0, state="firing"): mv(id, t0, t1, *pts, h=h, state=state, moving="charge", loss=loss)
def back(id, t0, t1, *pts, h=None, loss=0, state="line", moving="retreat"): mv(id, t0, t1, *pts, h=h, state=state, moving=moving, loss=loss)
def rout(id, t0, t1, *pts, h=None, loss=0, state="line"): mv(id, t0, t1, *pts, h=h, state=state, moving="rout", loss=loss)
def enter(id, t, at, h=0): appear(id, t, at, h, state="column")
def off(id, t0, *pts, kmh=3.5, state="column"):  # marches off the map and goes out of sight at the edge
    t = walk(id, t0, *pts, kmh=kmh, state=state); hide(id, plus(t, 1))

# ======== 19 September: where everyone is at six ========
AT_START = {
    "scribner": ((-430, 1050), 90), "starkweather": ((-450, 900), 90), "king": ((-400, 1250), 90), "baird_art": ((-520, 1050), 90),
    "vanderveer": ((-480, 2500), 90), "connell": ((-500, 2150), 90), "croxton": ((-500, 1850), 90), "brannan_art": ((-560, 2150), 90),
    "wilder": ((-1020, -1450), 90),
    # Wood at Lee and Gordon's Mills behind barricades. The note's (-1150, -3650) for Harker is on the creek as traced, so
    # he stands 200 m west, by the road.
    "buell": ((-1250, -3450), 90), "harker": ((-1380, -3600), 90), "wood_art": ((-1420, -3500), 90),
    "sbeatty": ((-1150, -3150), 90), "dick": ((-950, -2500), 90), "barnes": ((-1250, -3300), 90), "vc_art": ((-1250, -3050), 90),
    "cruft": ((-950, -2900), 90), "hazen": ((-850, -2650), 90), "grose": ((-800, -2350), 90), "palmer_art": ((-1000, -2700), 90),
    "davidson": ((2150, 1150), 300),
    "ector": ((1900, -300), 300), "wilson": ((1750, -600), 300), "govan": ((2050, -650), 300), "walthall": ((2200, -400), 300),
    "walker_art": ((1950, -500), 300), "liddell_art": ((2150, -600), 300),
    "sheffield": ((350, -450), 270), "robertson": ((350, -750), 270), "benning": ((500, -600), 270),
    "fulton": ((250, -1050), 270), "gregg": ((220, -1400), 270), "mcnair": ((550, -1250), 270), "bj_art": ((420, -1130), 270),
    # Preston in the bend of the creek near the Hall farm; the traced creek loops through the note's points, so the three
    # brigades stand a little clear of it
    "gracie": ((-20, -2100), 300), "jkelly": ((-250, -2300), 300), "trigg": ((250, -2150), 300), "preston_art": ((150, -1980), 300),
    "williams_art": ((-150, -2000), 300),
    # Stewart near Thedford's Ford: Clayton across since nightfall; Brown and Bate cross at dawn
    "clayton": ((850, -2550), 0), "brown": ((950, -3200), 0), "bate": ((1150, -3200), 0), "stewart_art": ((1050, -3250), 0),
}
for id in BASE:
    if id in AT_START: p, h = AT_START[id]; appear(id, START, p, h)
    else: appear(id, START, (0, 0), 0, state="hidden")

# @@MOVEMENTS@@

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
    state = None
    for i, k in enumerate(ks):
        state = k.get("state", state)
        if state == "hidden": continue
        assert on_map((k["x"], k["y"])), (id, k["t"], (k["x"], k["y"]), "off the map")
        # on land: the map has no water level, so the one water is the creek; a unit may cross it at a ford or bridge, but
        # never stands in it
        nxt = ks[i + 1] if i + 1 < len(ks) else None
        moving = nxt and (nxt["x"], nxt["y"]) != (k["x"], k["y"])
        assert moving or dist_line((k["x"], k["y"]), CREEK) > 30, (id, k["t"], (k["x"], k["y"]), "a unit standing in the creek")
    assert all(sec(START) <= sec(k["t"]) <= sec(END) for k in ks), (id, "a key outside the battle clock")
    units.append(dict(id=id, side=side, name=name, short=short, commander=commander, type=type, strength=strength, keys=ks, **extra))

# @@CHAPTERS@@
CHAPTERS = []
events = [dict(t=t, title=a, text=b, at=at_, view=v, speed=s, **({"when": w} if w else {})) for t, a, b, at_, v, s, w in CHAPTERS]
for e in events:  # without `when` the card speaks the nearest hour (app.js chapterWhen), so it must be near the frame's clock
    s = sec(e["t"]) % 86400; hh = [n % 12 or 12 for n in (int(s // 3600), int(s // 3600) + 1)]; num = re.search(r"\d+", e.get("when", ""))
    assert not num or int(num[0]) in hh, (e["t"], e["when"], "the card's hour is not the frame's")
    assert "when" in e or abs(s - math.floor(s / 3600 + 0.5) * 3600) <= 15 * 60, (e["t"], e["title"], "give it a when")
    assert e["speed"] in (1, 2, 5, 10, 20, 30, 60, 120, 300, 600, 1800, 3600, 7200), (e["title"], e["speed"], "not a speed the menu offers (sim.js SPEEDS)")
    assert on_map(e["at"]), (e["title"], "a chapter framed off the map")

battle = dict(
    id="chickamauga", name="Chickamauga", date="1863-09-19", dateText="19 to 20 September 1863", place="Chickamauga Creek, Walker County, Georgia",
    origin=dict(lat=LAT0, lon=LON0), extent=2 * EDGE, start=START, end=END, sunrise="05:45", sunset="18:01", speed=60, lapse=7200, menPerDot=20,
    terrainExaggeration=2, contourInterval=3, smoke=1.2, trees=dict(density=0.0004), fields=FIELDS, wind=dict(x=0.4, y=0.2), view=dict(x=-300, y=300, width=8500),
    # Bachelder's convention, Union blue and Confederate red
    sides=dict(union=dict(name="Union (Rosecrans)", color="#2c4f96", light="#6f8fca", dark="#16294f"),
               confederate=dict(name="Confederate (Bragg)", color="#b23a2e", light="#d77a6c", dark="#5c1a14")),
    # The handbook's appendix D: smoke from the burning woods on the 19th, and "a heavy fog" on the 20th, gone by midmorning
    tints=[dict(color="rgba(170,170,166,0.18)", **{"from": A("12:00"), "until": A("18:30")}),
           dict(color="rgba(214,216,218,0.42)", **{"from": B("05:15"), "until": B("09:30")})],
    features=features, units=units, events=events,
    sources=[],
)
json.dump(battle, open(HERE + "battle.json", "w"), indent=1)
print(len(units), "units,", len(events), "events,", len(features), "features,", len(FIELDS), "fields,",
      sum(u["strength"] for u in units if u["side"] == "union"), "Union,", sum(u["strength"] for u in units if u["side"] == "confederate"), "Confederate")
