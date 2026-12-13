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
# Bragg "in the woods a mile east of the Dyer field by early afternoon" on the 20th: a mile east of the field's middle
BRAGG_PM = (-1250 + 1609, 0)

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
# The skin draws a building's square under the name of every label it takes for a house or mill (themes/civil-war.js):
# 10 to 13 sheet pixels below the name's centre, at s = 2 on a 3072 px sheet of this 9 km map, so about 71 m south of
# `at`. A house's name stands that far north of the house, so the square falls on the note's place.
SHEET_M = 2 * EDGE / 3072; HOUSE_DROP = round((10 * 2 + 3 * math.sqrt(2)) * SHEET_M)
def house(name, k): p = P[k] if isinstance(k, str) else k; return dict(name=name, at=[p[0], p[1] + HOUSE_DROP], house=list(p))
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
    dict(type="trench", name="the ditch", pts=DITCH, at=[-900, -1580]),
    dict(type="smoke", at=list(POE), rate=0.8, spread=25, **{"from": f"{D20} 10:00", "until": f"{D20} 15:00"}),
    house("McDonald house", 'mcdonald'), house("Kelly house", 'kelly'), lbl("Kelly field", (-340, 1750), 0, 0),
    house("Poe house (about here)", POE), house("Brotherton house", 'brotherton'),
    house("Dyer house", 'dyer'), lbl("Dyer field", (-1230, 650)), house("Snodgrass house", 'snodgrass'),
    lbl("Horseshoe Ridge", (HILL2[0] - 40, HILL2[1] + 190)), lbl("Hill 1", HILL1, 60, -70), lbl("Hill 2", HILL2, -20, -115), lbl("Hill 3", HILL3, 0, -90),
    house("Vittetoe house", 'vittetoe'), lbl("Bloody Pond", 'bloody_pond', -130, -70),
    lbl("Widow Glenn's", 'widow_glenn', -330, -40), house("Viniard house", 'viniard'),
    house("Lee and Gordon's Mills", 'mills'),
    # The headquarters show only while they stood there (note §1.1, §3.4, §3.5): Rosecrans at Widow Glenn's from 11:30
    # on the 19th, then on the knoll by the Dyer field on the 20th until he was swept off it about noon. When he moved
    # in the night is not recorded; the replay takes six on the 20th. Bragg by Thedford's Ford at night, and a mile east
    # of the Dyer field by early afternoon on the 20th; the replay takes dusk on the 19th, eight on the 20th, when he
    # reached Hill, and one o'clock.
    dict(lbl("Rosecrans's headquarters", 'widow_glenn', 0, 150), **{"from": f"{D19} 11:30", "until": f"{D20} 06:00"}),
    dict(lbl("Rosecrans's headquarters (about here)", KNOLL, -350, -100), **{"from": f"{D20} 06:00", "until": f"{D20} 12:00"}),
    lbl("Winfrey field", (1000, 870)), lbl("Brock field", (275, -170)), house("Jay's Mill", 'jays_mill'),
    lbl("Reed's Bridge", 'reeds_bridge', 0, -100), lbl("Alexander's Bridge", 'alexanders_bridge', 0, -100),
    house("Alexander house (about here)", 'alexander'),
    lbl("Dalton's Ford (about here)", DALTON, -450, -120), lbl("Thedford's Ford (about here)", THEDFORD, 150, -300),
    dict(lbl("Bragg's headquarters (about here)", BRAGG_HQ, 380, 130), **{"from": f"{D19} 18:00", "until": f"{D20} 08:00"}),
    dict(lbl("Bragg's headquarters (about here)", BRAGG_PM), **{"from": f"{D20} 13:00"}),
    dict(name="to Rossville", at=[N_LFR[0] + 230, N_LFR[1] - 80], rot=-90), dict(name="to McFarland's Gap", at=[W_MCFARLAND[0] + 330, W_MCFARLAND[1] + 50]),
    dict(name="to Crawfish Spring", at=[S_CRAWFISH[0] - 330, S_CRAWFISH[1] + 80]),
    dict(name="Missionary Ridge", at=[-3500, -300], rot=-60),
]
HOUSE_RE = re.compile(r"farm|house|court|church|meeting|mill|tavern|store|hall", re.I)  # the skin's test for a building
for f in features:
    if "at" in f and not f.get("type") and HOUSE_RE.search(f.get("name", "")):
        p = f.pop("house", None)
        assert p and math.dist((f["at"][0], f["at"][1] - HOUSE_DROP), p) < 1, (f["name"], "a building drawn away from its place")
for f in features:
    if "at" in f: assert on_map(f["at"], 40), (f.get("name"), "a label off the map")
    if f.get("name") and "at" in f and f.get("type") not in ("creek",) and f["name"] != "Lee and Gordon's Mills":  # the mills stand on the creek
        assert dist_line(f["at"], CREEK) > 40, (f["name"], "a label on the creek")
# The skin bakes labels into the map layer at a size fixed for the whole sheet: about 49 m a letter and 100 m high on
# this 9 km map, measured on the shots. Level labels must not overlap one another.
def label_box(f): w = len(f["name"]) * 25; return (f["at"][0] - w, f["at"][1] - 52, f["at"][0] + w, f["at"][1] + 52)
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
    ("jbeatty", "union", "John Beatty", "John Beatty's brigade of Negley's division: 104th Illinois, 42nd, 88th Indiana, 15th Kentucky", "Brig. Gen. John Beatty", "infantry", 1198, {}),
    ("stanley", "union", "Stanley", "Stanley's brigade of Negley's division: 19th Illinois, 11th Michigan, 18th Ohio", "Col. Timothy R. Stanley (wounded), then Col. William L. Stoughton", "infantry", 1200, {}),
    ("sirwell", "union", "Sirwell", "Sirwell's brigade of Negley's division: 37th Indiana, 21st, 74th Ohio, 78th Pennsylvania; the 21st Ohio carried Colt revolving rifles, and from 11:20 on the 20th it is the one regiment shown, on Horseshoe Ridge", "Col. William Sirwell", "infantry", 1600, {}),
    ("negley_art", "union", "Negley's guns", "Negley's batteries: Bridges's Illinois, G and M 1st Ohio", "Negley", "artillery", 300, G(3)),
    # Brannan's division
    ("connell", "union", "Connell", "Connell's brigade of Brannan's division: 82nd Indiana, 17th, 31st Ohio", "Col. John M. Connell", "infantry", 1338, {}),
    ("croxton", "union", "Croxton", "Croxton's brigade of Brannan's division: 10th, 74th Indiana, 4th, 10th Kentucky, 14th Ohio", "Col. John T. Croxton (wounded on the 20th), then Col. William H. Hays", "infantry", 2279, {}),
    ("vanderveer", "union", "Van Derveer", "Van Derveer's brigade of Brannan's division: 87th Indiana, 2nd Minnesota, 9th, 35th Ohio", "Col. Ferdinand Van Derveer", "infantry", 1788, {}),
    ("brannan_art", "union", "Brannan's guns", "Brannan's batteries: D 1st Michigan (Church), C 1st Ohio, I 4th US (Smith)", "Brannan", "artillery", 300, G(3)),
    # Reynolds's division
    ("wilder", "union", "Wilder", "Wilder's mounted infantry of Reynolds's division: 92nd, 98th, 123rd Illinois, 17th, 72nd Indiana, with Spencer rifles, and Lilly's 18th Indiana Battery", "Col. John T. Wilder", "infantry", 2000, {}),
    ("eking", "union", "Edward King", "Edward King's brigade of Reynolds's division: 68th, 75th, 101st Indiana, 105th Ohio", "Col. Edward A. King (killed on the 20th), then Col. Milton S. Robinson", "infantry", 1600, {}),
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
    ("sbeatty", "union", "Samuel Beatty", "Samuel Beatty's brigade of Van Cleve's division: 79th Indiana, 9th, 17th Kentucky, 19th Ohio", "Brig. Gen. Samuel Beatty", "infantry", 1384, {}),
    ("dick", "union", "Dick", "Dick's brigade of Van Cleve's division: 44th, 86th Indiana, 13th, 59th Ohio", "Col. George F. Dick", "infantry", 1122, {}),
    ("barnes", "union", "Barnes", "Barnes's brigade of Van Cleve's division: 35th Indiana, 8th, 21st Kentucky, 51st, 99th Ohio", "Col. Sidney M. Barnes", "infantry", 1240, {}),
    ("vc_art", "union", "Van Cleve's guns", "Van Cleve's batteries: 7th Indiana, 26th Pennsylvania, 3rd Wisconsin", "Van Cleve", "artillery", 300, G(3)),
    # Reserve Corps, Granger: Steedman's division
    ("whitaker", "union", "Whitaker", "Whitaker's brigade of Steedman's division: 96th, 115th Illinois, 84th Indiana, 40th Ohio, with the 22nd Michigan and 89th Ohio attached", "Brig. Gen. Walter C. Whitaker", "infantry", 2677, {}),
    ("mitchell", "union", "Mitchell", "Mitchell's brigade of Steedman's division: 78th Illinois, 98th, 113th, 121st Ohio", "Col. John G. Mitchell", "infantry", 1236, {}),
    ("steedman_art", "union", "Steedman's guns", "Steedman's batteries: 18th Ohio, M 1st Illinois", "Steedman", "artillery", 200, G(2)),
    # Army of Tennessee, Bragg. Cheatham's division of Polk's corps
    ("jackson", "confederate", "Jackson", "Jackson's brigade of Cheatham's division: 2nd/1st, 5th Georgia, 2nd Georgia Sharpshooters, 5th, 8th Mississippi", "Brig. Gen. John K. Jackson", "infantry", 1285, {}),
    ("psmith", "confederate", "Preston Smith", "Preston Smith's brigade of Cheatham's division: 11th, 12th-47th, 13th-154th, 29th Tennessee", "Brig. Gen. Preston Smith (killed on the 19th), then Col. Alfred J. Vaughan", "infantry", 1500, {}),
    ("maney", "confederate", "Maney", "Maney's brigade of Cheatham's division: 1st-27th, 4th, 6th-9th Tennessee, 24th Tennessee Sharpshooters", "Brig. Gen. George Maney", "infantry", 1177, {}),
    ("wright", "confederate", "Wright", "Wright's brigade of Cheatham's division: 8th, 16th, 28th, 38th, 51st-52nd Tennessee", "Brig. Gen. Marcus J. Wright", "infantry", 1252, {}),
    ("strahl", "confederate", "Strahl", "Strahl's brigade of Cheatham's division: 4th-5th, 19th, 24th, 31st, 33rd Tennessee", "Brig. Gen. Otho F. Strahl", "infantry", 1149, {}),
    ("cheatham_art", "confederate", "Cheatham's guns", "Cheatham's batteries under Maj. Melancthon Smith: Carnes's, Scogin's, Scott's, Smith's, Stanford's", "Maj. Melancthon Smith", "artillery", 500, G(5)),
    # Cleburne's division of Hill's corps
    ("lpolk", "confederate", "Lucius Polk", "Lucius Polk's brigade of Cleburne's division: 1st Arkansas, 3rd-5th Confederate, 2nd, 35th, 48th Tennessee", "Brig. Gen. Lucius E. Polk", "infantry", 1350, {}),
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
    ("jkelly", "confederate", "John Kelly", "Kelly's brigade of Preston's division: 5th Kentucky, 58th North Carolina, 63rd Virginia", "Col. John H. Kelly", "infantry", 876, {}),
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
def regroup(id, t, n):  # a change of strength that is not a loss: hidden for a second, so no casualty markers are left
    s = carried(id, "state"); keys(id, [K(t, last(id), state="hidden"), K(fmt(sec(t) + 1), last(id), state=s, strength=n)])
def off(id, t0, *pts, kmh=3.5, state="column"):  # marches off the map and goes out of sight at the edge
    t = walk(id, t0, *pts, kmh=kmh, state=state); hide(id, plus(t, 1))

SIRWELL_21OH = 539  # the 21st Ohio's strength, the one regiment of Sirwell's on Horseshoe Ridge [OR1 McMahan p. 388]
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

# ======== 19 September ========
# Positions between the recorded times are inferred, from the note's places at the times it gives; its places are ±150 m
# unless it says wider. The reports' clocks differ by up to an hour, and the replay keeps the staff ride handbook's.
WG = P['widow_glenn']
GK_N = [(-1480, -587), (-1295, -458), (-1102, -337), (-1033, 60), (-1067, 169), (-938, 869)]  # Glenn-Kelly Road north from Widow Glenn's
def up_lfr(a, b): return road('lafayette', a, b)

# ---- Jay's Mill, 07:30. Before sunrise Davidson's cavalry chased Dan McCook's pickets from the spring at the mill ----
mv("davidson", A("07:08"), A("07:33"), (1750, 1250), h=270, state="firing")
# Brannan marches east: Croxton to the woods west of Jay's Mill, Van Derveer north to McDonald's and out the Reed's
# Bridge Road with Connell behind him
walk("croxton", A("06:56"), (-89, 1941), (600, 1500), (1500, 1250), h=90)
walk("vanderveer", A("07:31"), P['mcdonald_x'], *road('reeds', P['mcdonald_x'], (1500, 2120)), h=110)
walk("connell", A("07:36"), (-494, 2242), P['mcdonald_x'], *road('reeds', P['mcdonald_x'], (1100, 2280)), h=110)
walk("brannan_art", A("07:40"), (-494, 2242), P['mcdonald_x'], *road('reeds', P['mcdonald_x'], (850, 2370)), h=110)
fight("croxton", A("07:30"), A("09:05"), 150, h=90); fight("davidson", A("07:30"), A("09:00"), 30, state="firing", h=270)
back("davidson", A("09:00"), A("09:30"), (2250, 900), h=300)
# ---- 09:00: Wilson's brigade comes up onto Croxton's right; Forrest takes Dibrell and Ector against Van Derveer ----
walk("wilson", A("08:30"), (1810, -20), (1700, 600), (1450, 950), h=330)
charge("wilson", A("09:00"), A("09:20"), (1330, 1090), h=330)
back("croxton", A("09:21"), A("09:36"), (1250, 1250), h=180, state="firing")
enter("dibrell", A("09:00"), (2600, 1750), 270); walk("dibrell", A("09:00"), (2250, 1900), (1850, 2020), h=270, state="firing", kmh=4)
fight("dibrell", A("09:30"), A("10:15"), 60, state="firing"); back("dibrell", A("10:15"), A("10:40"), (2250, 1700), h=270)
enter("armstrong", A("09:00"), (2650, 1400), 270); walk("armstrong", A("09:00"), (2500, 1450), h=270, kmh=4)
walk("ector", A("08:40"), (1810, -20), (2056, 812), (2199, 1387), (1950, 1830), h=290)
charge("ector", A("09:35"), A("09:50"), (1720, 1960), h=290); fight("ector", A("09:50"), A("10:20"), 220)
back("ector", A("10:20"), A("10:50"), (2150, 1350), h=290)
fight("vanderveer", A("09:30"), A("10:20"), 120, h=90); fight("connell", A("09:40"), A("10:20"), 30, h=90)
# Baird goes in from the Kelly field: King left, Scribner right, Starkweather behind. Scribner drives Wilson; King takes
# Croxton's place facing south-east, and Croxton goes back for ammunition.
walk("king", A("09:22"), (300, 1450), (1250, 1320), h=135, kmh=5)
SCRIBNER_UP = walk("scribner", A("09:22"), (400, 950), (1150, 840), h=150, kmh=5.5)
walk("starkweather", A("09:24"), (400, 1050), (950, 1030), h=120)
walk("baird_art", A("09:25"), (400, 1100), (750, 1150), h=120, state="firing")
fight("wilson", A("09:20"), A("09:39"), 80)
charge("scribner", SCRIBNER_UP, A("09:48"), (1430, 700), h=160); fight("scribner", A("09:48"), A("10:00"), 60)
back("wilson", A("09:39"), A("10:09"), (1650, 250), h=330, loss=150)
back("croxton", A("09:45"), A("10:15"), (600, 1700), h=110, moving="column")
fight("king", A("09:45"), A("11:30"), 40, h=135, state="firing")
# ---- 11:30: Liddell's division comes north through the Winfrey field and breaks Baird's three brigades in turn ----
walk("govan", A("10:55"), (1810, -20), (1150, 300), h=0)
walk("walthall", A("11:00"), (2000, 0), (1550, 450), h=0)
walk("liddell_art", A("11:05"), (1810, -20), (1550, 150), h=330); fight("liddell_art", A("11:30"), A("12:15"), 0)
charge("govan", A("11:30"), A("11:36"), (1330, 640), h=20)
charge("walthall", A("11:30"), A("11:47"), (1480, 1250), h=330)
fight("scribner", A("11:32"), A("11:37"), 250, h=200)
rout("scribner", A("11:37"), A("12:20"), (400, 1000), (-750, 1000), h=90, loss=150)
fight("baird_art", A("11:30"), A("11:40"), 60); back("baird_art", A("11:40"), A("12:20"), (-650, 1150), h=90)
charge("govan", A("11:37"), A("11:43"), (1100, 950), h=330)
fight("starkweather", A("11:39"), A("11:44"), 150, h=150)
rout("starkweather", A("11:44"), A("12:30"), (-750, 1200), h=90, loss=150)
fight("king", A("11:44"), A("11:48"), 250, h=150)
rout("king", A("11:48"), A("12:15"), (1350, 1950), (950, 2330), h=90, loss=200)
charge("walthall", A("11:47"), A("11:53"), (1400, 1780), h=0)
stand("vanderveer", A("11:52"), h=180, state="firing"); fight("vanderveer", A("11:52"), A("12:20"), 250, h=180)
mv("connell", A("11:42"), A("11:52"), (1150, 1980), h=180, state="firing"); fight("connell", A("11:52"), A("12:20"), 130)
fight("walthall", A("11:53"), A("11:58"), 280); back("walthall", A("11:58"), A("12:28"), (1600, 350), h=0, loss=100)
charge("croxton", A("11:54"), A("12:04"), (900, 1350), h=140)
charge("govan", A("11:44"), A("11:50"), (1150, 1150), h=0); fight("govan", A("11:50"), A("11:58"), 200, h=320)
back("govan", A("11:58"), A("12:30"), (1350, 150), h=0, loss=100)
charge("croxton", A("12:05"), A("12:20"), (980, 900), h=170)
# ---- 12:00 to 13:00: Cheatham comes up past Walker's left; Johnson's division comes in beside Baird ----
for id, p, t in (("wright", (650, -1700), "09:00"), ("psmith", (850, -1800), "09:05"), ("jackson", (1050, -1900), "09:10"),
                 ("strahl", (800, -2050), "09:15"), ("maney", (1000, -2150), "09:20"), ("cheatham_art", (700, -1950), "09:25")):
    appear(id, A(t), p, 0)
# The creek loops west to about x 1140 below Alexander's Bridge, where there is no ford; the brigades that come north
# on its west bank keep west of the loop, as Cleburne's route does.
WEST_OF_LOOP = (1000, -1250)
walk("wright", A("10:45"), (700, -550), h=320)
walk("psmith", A("10:50"), (1000, -400), h=320)
walk("jackson", A("10:55"), WEST_OF_LOOP, (1300, -250), h=320)
walk("strahl", A("11:00"), (950, -750), h=320)
walk("maney", A("11:05"), WEST_OF_LOOP, (1300, -600), h=320)
walk("cheatham_art", A("11:10"), (950, -300), h=300); fight("cheatham_art", A("13:04"), A("13:15"), 0)
# Cheatham closes up behind Walker's left, then goes in at about one
mv("jackson", A("12:40"), A("13:04"), (1150, 250), h=320); charge("jackson", A("13:04"), A("13:12"), (1050, 620), h=320)
mv("psmith", A("12:40"), A("13:04"), (800, -50), h=310); charge("psmith", A("13:04"), A("13:12"), (550, 330), h=310)
mv("wright", A("12:40"), A("13:04"), (500, -300), h=290); charge("wright", A("13:04"), A("13:12"), (300, -60), h=290)
mv("strahl", A("12:45"), A("13:15"), (820, -100), h=310)
mv("maney", A("12:45"), A("13:15"), (1150, 250), h=320)
fight("croxton", A("13:12"), A("13:20"), 300, h=160); back("croxton", A("13:20"), A("13:50"), (400, 1550), h=330, loss=100)
# Johnson's division from Crawfish Spring by Widow Glenn's and the Glenn-Kelly Road to the Kelly field, about noon
for id, t, p in (("baldwin", "10:00", (-400, 1450)), ("willich", "10:06", (-430, 1250)), ("dodge", "10:12", (-520, 1350)), ("johnson_art", "10:18", (-560, 1180))):
    enter(id, A(t), S_CRAWFISH, 30); walk(id, A(t), WG, *GK_N, p, h=90)
walk("baldwin", A("12:42"), (450, 1050), h=110)
walk("willich", A("12:44"), (550, 760), h=110)
walk("dodge", A("12:47"), (300, 560), h=130)
walk("johnson_art", A("12:52"), (-60, 900), h=110)
fight("baldwin", A("13:10"), A("14:45"), 150); fight("willich", A("13:10"), A("14:45"), 200); fight("dodge", A("13:12"), A("14:45"), 100)
fight("jackson", A("13:12"), A("14:00"), 350)
# Palmer, called from the mills, comes up the road and attacks south-east from near the Poe field, Hazen left, Cruft, Grose right
walk("hazen", A("11:25"), *up_lfr(last("hazen"), (-573, 426)), (-300, 600), (150, 450), h=120, kmh=4)
walk("cruft", A("11:20"), *up_lfr(last("cruft"), (-606, 185)), (100, 150), h=110, kmh=4)
walk("grose", A("11:15"), *up_lfr(last("grose"), (-630, -150)), (50, -150), h=100, kmh=4)
walk("palmer_art", A("11:30"), *up_lfr(last("palmer_art"), (-590, 300)), (-300, 300), h=100, kmh=4)
fight("hazen", A("12:30"), A("15:00"), 300); fight("cruft", A("12:35"), A("16:00"), 150); fight("grose", A("12:40"), A("15:45"), 200)
fight("psmith", A("12:35"), A("15:00"), 250); fight("wright", A("12:35"), A("13:40"), 150)
# ---- 13:00 to 14:00: Van Cleve forms on Grose's right; Carnes's battery goes in on Wright's left and is taken ----
walk("sbeatty", A("12:21"), *up_lfr(last("sbeatty"), (-640, -250)), (-100, -230), h=90, kmh=3.8)
VAN_CLEVE_UP = walk("dick", A("12:29"), *up_lfr(last("dick"), (-620, 100)), (-150, 100), h=90, kmh=3.8)
walk("vc_art", A("12:32"), *up_lfr(last("vc_art"), (-630, -100)), (-400, -60), h=90, kmh=3.8); fight("vc_art", A("14:00"), A("15:35"), 0)
mv("cheatham_art", A("13:20"), A("13:32"), (150, -330), h=280, state="firing"); fight("cheatham_art", A("13:32"), A("13:50"), 60)
charge("sbeatty", A("13:40"), A("13:52"), (80, -300), h=100); back("sbeatty", A("13:58"), A("14:10"), (-100, -230), h=90, moving="column")
back("cheatham_art", A("13:50"), A("14:15"), (800, -400), h=280, loss=20)
back("wright", A("13:50"), A("14:15"), (700, -450), h=290, loss=100)
fight("sbeatty", A("14:10"), A("15:33"), 120); fight("dick", A("14:00"), A("15:35"), 80)
# Barnes, ordered up at half past one, to a wood three-quarters of a mile to Van Cleve's right
walk("barnes", A("13:30"), *up_lfr(last("barnes"), (-680, -1600)), (-350, -1150), h=90)
# ---- 14:00: Maney relieves Jackson and holds forty-five minutes; Johnson's division, Dibrell on Maney's right ----
mv("maney", A("13:45"), A("14:00"), (1000, 650), h=320, state="firing")
back("jackson", A("14:00"), A("14:25"), (1300, 200), h=320, loss=40)
mv("dibrell", A("13:30"), A("14:00"), (1450, 720), h=290, state="firing")
fight("maney", A("14:00"), A("14:45"), 250)
charge("baldwin", A("14:45"), A("15:05"), (800, 800), h=110); charge("willich", A("14:45"), A("15:05"), (650, 500), h=120)
charge("dodge", A("14:45"), A("15:05"), (500, 250), h=130)
back("maney", A("14:45"), A("15:10"), (1350, 300), h=320, loss=80)
back("dibrell", A("14:50"), A("15:20"), (1750, 300), h=300, loss=20)
fight("baldwin", A("15:05"), A("16:00"), 60); fight("willich", A("15:05"), A("16:00"), 60); fight("dodge", A("15:05"), A("16:00"), 40)
# Stewart, sent north from Thedford's Ford near noon, forms behind Strahl and attacks west along the Brotherton Road:
# Clayton first for near an hour, then Brown
walk("brown", A("06:00"), (700, -2450), h=0); walk("bate", A("06:05"), (1050, -2450), h=0); walk("stewart_art", A("06:10"), (900, -2700), h=0)
walk("clayton", A("12:00"), (900, -1500), (950, -300), (960, 60), h=270)
walk("brown", A("12:10"), (950, -1500), (1050, -300), (1080, 0), h=270)
walk("bate", A("12:20"), (1050, -1500), WEST_OF_LOOP, (1150, -500), (1100, -250), h=270)
walk("stewart_art", A("12:15"), (950, -1600), (900, -500), (650, -150), h=270)
charge("clayton", A("14:05"), A("14:25"), (150, 100), h=270); fight("clayton", A("14:25"), A("14:50"), 350)
back("clayton", A("14:50"), A("15:10"), (350, 130), h=270, loss=40)
mv("brown", A("14:30"), A("14:50"), (450, 120), h=270); charge("brown", A("14:50"), A("15:05"), (150, 150), h=270)
fight("brown", A("15:05"), A("15:35"), 200)
# ---- 14:00: Davis's division, up from Crawfish Spring by Widow Glenn's, goes east over the road north of Viniard's ----
for id, t in (("heg", "12:15"), ("carlin", "12:21"), ("davis_art", "12:27")): enter(id, A(t), S_CRAWFISH, 30)
walk("heg", A("12:15"), WG, (-900, -950), h=90)
walk("carlin", A("12:21"), WG, (-1000, -1300), h=90)
walk("davis_art", A("12:27"), WG, (-1000, -1150), (-720, -1230), h=90)
mv("heg", A("14:14"), A("14:24"), (-350, -1050), h=100, state="firing")
mv("carlin", A("14:15"), A("14:26"), (-400, -1400), h=90, state="firing")
mv("gregg", A("14:04"), A("14:24"), (-150, -1150), h=290, state="firing")
fight("heg", A("14:24"), A("15:00"), 250, h=100); fight("gregg", A("14:24"), A("15:00"), 250)
fight("carlin", A("14:26"), A("15:30"), 120, h=90, state="firing")
# Reynolds came up the Crawfish Spring road in the morning and took post north-east of Widow Glenn's; at two he goes to
# Palmer's support: Turchin relieves Hazen at three, King goes in on Van Cleve's right, the guns to the Brotherton ridge
for id, t, p in (("eking", "08:00", (-1400, -700)), ("turchin", "08:06", (-1300, -800)), ("reynolds_art", "08:12", (-1500, -650))):
    enter(id, A(t), S_CRAWFISH, 30); walk(id, A(t), WG, p, h=60)
walk("reynolds_art", A("14:10"), (-1102, -337), (-1033, 60), (-750, 300), h=90)
walk("turchin", A("14:20"), (-1102, -337), (-1033, 60), (-606, 185), (150, 450), h=120)
walk("eking", A("14:22"), (-1033, 60), (-606, 185), (-150, -450), h=110)
back("hazen", A("15:00"), A("15:20"), (-300, 600), (-450, 700), h=90, moving="column")
fight("turchin", A("15:00"), A("16:00"), 80)
fight("eking", A("15:05"), A("15:40"), 150, h=100)
# ---- 15:00 to 16:00: Bushrod Johnson attacks west. Gregg drives Heg over the road; two of McNair's regiments go into
# the Glenn field and are thrown back by Wilder's flank fire and Lilly's guns ----
charge("gregg", A("15:02"), A("15:25"), (-640, -1050), h=270); fight("gregg", A("15:25"), A("16:00"), 200)
back("heg", A("15:06"), A("15:25"), (-950, -1000), h=90, loss=150, state="firing")
MCNAIR_UP = walk("mcnair", A("15:00"), (-250, -1150), h=270, kmh=4)
charge("mcnair", MCNAIR_UP, A("15:19"), (-850, -900), h=280)
fight("wilder", A("15:18"), A("16:50"), 50, h=40)
fight("mcnair", A("15:19"), A("15:20"), 150)
rout("mcnair", A("15:20"), A("15:45"), (-300, -950), h=270, loss=60)
mv("fulton", A("15:00"), A("15:40"), (-300, -600), h=290, state="firing")
charge("fulton", A("15:45"), A("16:05"), (-700, -350), (-760, -110), h=0)
walk("bj_art", A("14:20"), (-50, -1100), h=270, state="firing")
# Wood leaves Lee and Gordon's Mills: Buell forms north of the Viniard house, Harker goes on up the road and two
# regiments fire into Fulton's rear
walk("buell", A("14:30"), *up_lfr(last("buell"), (-673, -1381)), (-650, -1260), h=90)
walk("harker", A("15:00"), *up_lfr(last("harker"), (-645, -560)), (-680, -480), h=0, kmh=4)
walk("wood_art", A("14:40"), *up_lfr(last("wood_art"), (-680, -1600)), (-850, -1480), h=80)
fight("harker", A("16:05"), A("16:25"), 40, h=0)
fight("fulton", A("16:05"), A("16:15"), 120)
rout("fulton", A("16:15"), A("16:45"), (-100, -350), h=270, loss=60)
# Bate breaks Van Cleve; Clayton, rearmed, gets into the Dyer field; Stewart's men are beyond the road
# Bate closes up behind Stewart's other brigades, then goes in about half past three
walk("bate", A("15:05"), (200, -240), h=270, kmh=4)
charge("bate", A("15:30"), A("15:33"), (-50, -235), h=270); charge("bate", A("15:33"), A("15:55"), (-750, -150), h=270)
rout("sbeatty", A("15:33"), A("16:04"), (-760, 230), (-1400, 450), h=270, loss=80)
rout("dick", A("15:35"), A("16:05"), (-780, 330), (-1350, 250), h=270, loss=80)
back("vc_art", A("15:35"), A("16:00"), (-1300, 350), h=90, loss=20)
back("eking", A("15:40"), A("16:00"), (-780, 280), h=90, loss=60, state="firing")
charge("clayton", A("15:30"), A("15:45"), (-600, 300), (-1050, 320), h=270)
charge("brown", A("15:35"), A("16:00"), (-860, 150), h=270)
fight("bate", A("15:55"), A("16:45"), 350); fight("brown", A("16:00"), A("16:45"), 100); fight("clayton", A("15:45"), A("16:40"), 150)
# ---- 15:30 to 17:00: Law's division at Viniard's. Robertson and Benning drive Carlin and Buell out of the field to the
# ditch, where Wilder's Spencers and Lilly's canister stop them. Trigg goes in on Robertson's left, toward the cornfield.
charge("robertson", A("15:30"), A("15:48"), (-400, -1250), h=255); charge("robertson", A("15:48"), A("15:56"), (-780, -1380), h=270)
charge("benning", A("15:30"), A("15:56"), (-500, -1050), (-780, -1150), h=265)
fight("carlin", A("15:30"), A("15:50"), 200); rout("carlin", A("15:50"), A("16:12"), (-1150, -1400), h=90, loss=80)
fight("buell", A("15:30"), A("15:50"), 150); back("buell", A("15:50"), A("16:12"), (-1050, -1150), h=90, loss=100)
fight("robertson", A("15:56"), A("16:45"), 250); fight("benning", A("15:56"), A("16:45"), 250)
mv("trigg", A("15:15"), A("15:45"), (-350, -1650), h=300, state="firing"); fight("trigg", A("15:45"), A("17:00"), 120)
fight("barnes", A("15:30"), A("16:00"), 150, h=100); back("barnes", A("16:00"), A("16:15"), (-600, -1050), h=90, loss=40)
fight("davis_art", A("14:15"), A("15:30"), 15); fight("davis_art", A("16:30"), A("17:30"), 15); fight("wood_art", A("15:20"), A("16:50"), 20)
# Davis and Wood counter-attack several times; Heg is mortally wounded
charge("carlin", A("16:45"), A("17:00"), (-620, -1400), h=90); fight("carlin", A("17:00"), A("17:30"), 120)
charge("heg", A("16:45"), A("17:00"), (-650, -1000), h=90); fight("heg", A("17:00"), A("17:30"), 200)
charge("buell", A("16:45"), A("17:00"), (-700, -1250), h=90); fight("buell", A("17:00"), A("17:30"), 100)
# ---- 16:00 to 17:00: Law's brigade drives Grose and Cruft; Turchin and Cruft strike back into its flank ----
charge("sheffield", A("15:40"), A("16:00"), (60, -220), h=320)
back("grose", A("15:45"), A("16:05"), (-350, 300), h=60, loss=150)
fight("sheffield", A("16:00"), A("16:30"), 200)
mv("turchin", A("16:00"), A("16:25"), (100, -50), h=200, state="firing"); fight("turchin", A("16:25"), A("17:00"), 150)
mv("cruft", A("16:00"), A("16:20"), (-100, -40), h=220, state="firing"); fight("cruft", A("16:20"), A("17:00"), 80)
back("sheffield", A("16:30"), A("17:00"), (400, -450), h=320, loss=100)
walk("turchin", A("17:00"), (-300, 600), (-430, 1150), h=90); walk("cruft", A("17:05"), (-300, 600), (-300, 1300), h=90)
# Negley, from Glass's Mill, arrives at 16:25 and forms behind the gap; the note gives him no attack. Brannan, marched
# south from the left about three, and Reynolds close on Stewart's flanks, and Stewart goes back east of the road
for id, t in (("jbeatty", "15:00"), ("stanley", "14:58"), ("sirwell", "15:10"), ("negley_art", "15:15")): enter(id, A(t), S_CRAWFISH, 30)
walk("jbeatty", A("15:00"), WG, (-1480, -587), (-1102, -337), (-900, 60), h=60)
walk("stanley", A("14:58"), WG, (-1480, -587), (-1102, -337), (-1020, -60), h=50)
walk("sirwell", A("15:10"), WG, (-1480, -587), (-1200, -300), h=50)
walk("negley_art", A("15:15"), WG, (-1480, -587), (-1260, -400), h=50, state="firing")
walk("vanderveer", A("15:00"), (-89, 1941), (-500, 1100), (-450, 680), h=180)
walk("connell", A("15:05"), (-89, 1941), (-560, 1100), (-700, 720), h=180)
walk("croxton", A("15:10"), (-300, 1100), (-330, 820), h=180)
walk("brannan_art", A("15:15"), (-89, 1941), (-500, 1200), (-560, 870), h=180)
walk("king", A("14:30"), (-200, 2000), (-700, 1300), h=90)
charge("vanderveer", A("16:31"), A("16:45"), (-560, 360), h=200); fight("vanderveer", A("16:45"), A("17:15"), 200)
charge("connell", A("16:31"), A("16:45"), (-760, 440), h=190); fight("connell", A("16:45"), A("17:15"), 80)
charge("croxton", A("16:31"), A("16:45"), (-320, 470), h=180); fight("croxton", A("16:45"), A("17:15"), 150)
charge("eking", A("16:31"), A("16:50"), (-600, -100), h=80); fight("eking", A("16:50"), A("17:15"), 80)
fight("reynolds_art", A("14:50"), A("17:00"), 20); fight("palmer_art", A("12:40"), A("14:20"), 30); fight("negley_art", A("16:25"), A("17:15"), 0)
back("clayton", A("16:40"), A("17:50"), (300, 0), h=270, loss=50)
back("brown", A("16:45"), A("17:30"), (100, 200), h=270, loss=50)
back("bate", A("16:45"), A("17:50"), (100, -200), h=270, loss=100)
fight("stewart_art", A("14:00"), A("16:00"), 20); fight("bj_art", A("14:40"), A("16:30"), 20)
# ---- 16:30 to 18:00: Sheridan comes up from the mills. Bradley drives the enemy over the road and retakes the 8th
# Indiana's guns; Laiboldt follows at half past four; Lytle stays at the mills. Robertson is recalled about sunset. ----
for id, t, p in (("bradley", "15:20", (-1460, -3700)), ("laiboldt", "15:20", (-1520, -3800)), ("lytle", "15:20", (-1560, -3600)), ("sheridan_art", "15:25", (-1600, -3750))):
    appear(id, A(t), p, 30, state="column")
walk("bradley", A("15:25"), *up_lfr((-1460, -3660), (-690, -1560)), h=90, kmh=4)
walk("sheridan_art", A("15:30"), *up_lfr((-1460, -3660), (-760, -1900)), (-900, -1650), h=80, kmh=4)
charge("bradley", A("16:05"), A("16:25"), (-350, -1320), h=90); fight("bradley", A("16:25"), A("17:30"), 300)
back("robertson", A("16:45"), A("17:15"), (-350, -1200), h=255, loss=100); back("benning", A("16:45"), A("17:15"), (-300, -1000), h=255, loss=100)
walk("laiboldt", A("16:30"), *up_lfr((-1460, -3660), (-760, -1900)), (-900, -1850), h=80, kmh=4); fight("laiboldt", A("17:15"), A("17:45"), 30)
stand("lytle", A("15:30"), h=90, state="line")
fight("sheridan_art", A("16:15"), A("17:45"), 10)
back("robertson", A("17:50"), A("18:20"), (150, -900), h=270); back("benning", A("17:50"), A("18:20"), (300, -650), h=270)
back("trigg", A("17:30"), A("18:00"), (0, -1700), h=300)
# Hindman's division, over Hunt's Ford about three, forms on Hood's left
for id, t, p in (("deas", "14:40", (150, -2850)), ("manigault", "14:45", (250, -2850)), ("anderson", "14:50", (420, -3000)), ("hindman_art", "14:55", (200, -2900))):
    appear(id, A(t), p, 0, state="column")
walk("deas", A("14:45"), (200, -1750), h=290); walk("manigault", A("14:50"), DALTON, (350, -2000), h=290)
walk("anderson", A("14:55"), DALTON, (500, -1850), h=290); walk("hindman_art", A("15:00"), (450, -1650), h=290)
# Johnson re-forms about 600 yards east of the road behind log works
walk("fulton", A("17:00"), (-50, 150), h=270); walk("gregg", A("16:30"), (-100, -400), (50, 0), h=270)
walk("mcnair", A("16:30"), (-50, 350), h=270); walk("bj_art", A("17:00"), (200, 250), h=270)
# ---- 16:30 to 18:00: Cleburne crosses Thedford's Ford and forms behind Liddell and Cheatham, his right near Jay's Mill ----
CLEBURNE_IN = [THEDFORD, (950, -2000), (1000, -1250), (1300, -500), (1650, 300)]
for id, t, p in (("lpolk", "16:00", (1650, 1250)), ("swood", "16:08", (1600, 800)), ("deshler", "16:16", (1550, 350)), ("cleburne_art", "16:24", (1750, 700))):
    enter(id, A(t), (1000, -3200), 0); walk(id, A(t), *CLEBURNE_IN, p, h=270, kmh=3.8)
# Johnson and Baird draw together round the Winfrey field: Baird's three brigades rallied west of the road come back
# out to Johnson's left
walk("scribner", A("15:20"), (300, 1150), (850, 1100), h=110)
walk("starkweather", A("15:25"), (300, 1300), (650, 1300), h=100)
walk("king", A("15:30"), (100, 1450), (450, 1450), h=100)
walk("baird_art", A("15:35"), (150, 1250), h=100)
# ---- 18:00 to 21:00: Cleburne's attack at sunset, Jackson and Smith of Cheatham's on his left ----
# Lucius Polk lost "about 610 (60, 350 and 200 in three fights)": this one, the works on the morning of the 20th and
# the assault at dusk on the 20th; his falls are those figures, so the scaling below leaves them as they are.
charge("lpolk", A("18:04"), A("18:25"), (800, 1350), h=270); fight("lpolk", A("18:25"), A("19:30"), 60)
charge("swood", A("18:04"), A("18:25"), (950, 950), h=270); fight("swood", A("18:25"), A("19:30"), 150)
charge("deshler", A("18:04"), A("18:25"), (1000, 580), h=280); fight("deshler", A("18:25"), A("19:30"), 60)
fight("cleburne_art", A("18:04"), A("19:30"), 10)
charge("jackson", A("18:04"), A("18:25"), (850, 650), h=300); fight("jackson", A("18:25"), A("19:30"), 80)
mv("psmith", A("15:00"), A("15:30"), (900, 200), h=300)
charge("psmith", A("18:04"), A("18:25"), (600, 380), h=300); fight("psmith", A("18:25"), A("19:30"), 150)
for id, loss in (("baldwin", 300), ("willich", 150), ("dodge", 350), ("scribner", 100), ("starkweather", 100), ("king", 50)):
    fight(id, A("18:25"), A("19:30"), loss)
fight("baird_art", A("18:25"), A("19:30"), 20); fight("johnson_art", A("13:10"), A("14:45"), 15); fight("johnson_art", A("18:25"), A("19:30"), 15)
# Johnson and Baird go back into the Kelly field line; Cleburne holds the Winfrey field. Polk halts a mile and a quarter on.
charge("lpolk", A("19:30"), A("20:45"), (350, 1450), h=270, state="line")
charge("swood", A("19:30"), A("20:45"), (350, 1050), h=270, state="line")
charge("deshler", A("19:30"), A("20:45"), (450, 650), h=270, state="line")
charge("jackson", A("19:30"), A("20:30"), (700, 600), h=280, state="line")
charge("psmith", A("19:30"), A("20:30"), (500, 350), h=280, state="line")

# ---- the night. Breckinridge crosses Alexander's Bridge and bivouacs a mile and a half beyond it; the Union army
# closes on the Kelly field and builds its breastworks from three to daylight; Davis moves at three ----
for id, t, p in (("helm", "21:30", (1250, 450)), ("stovall", "21:36", (1330, 600)), ("adams", "21:42", (1400, 760)), ("breck_art", "21:48", (1480, 520))):
    enter(id, A(t), (2400, -1150), 300); walk(id, A(t), (2008, -521), (1810, -20), p, h=280, kmh=3)
NIGHT = {  # the 20th's lines at the breastworks, the note's places at nine
    "dodge": (-300, 2050), "king": (-130, 1950), "scribner": (-60, 1800), "starkweather": (-130, 1650), "baird_art": (-250, 1850),
    "baldwin": (-200, 1500), "willich": (-420, 1500), "johnson_art": (-350, 1650),
    "cruft": (-270, 1330), "hazen": (-340, 1180), "grose": (-450, 1250), "palmer_art": (-400, 1350),
    "turchin": (-450, 1030), "eking": (-570, 930), "reynolds_art": (-600, 1080),
    "croxton": (-680, 800), "connell": (-690, 580), "vanderveer": (-900, 800), "brannan_art": (-820, 680),
    "jbeatty": (-850, 520), "stanley": (-880, 330), "sirwell": (-900, 120), "negley_art": (-1000, 320),
}
H20 = {"dodge": 60, "king": 60, "turchin": 110, "eking": 150}
for i, (id, p) in enumerate(NIGHT.items()):
    t0 = A("19:45") if id in ("baldwin", "willich", "dodge", "scribner", "starkweather", "king", "baird_art", "johnson_art") else A("20:00")
    walk(id, plus(t0, i % 5), p, h=H20.get(id, 90))
# The rest of the Union army goes to its places for the 20th in the night: Wood to the reserve by the Dyer field,
# Van Cleve's two brigades and his guns to the ridge west of it, Davis to a wooded hill north of the Crawfish Spring road
# at three, Sheridan round Widow Glenn's, Wilder to the slope a quarter mile south of it
for id, t, p in (("barnes", "19:00", (-1300, -250)), ("harker", "19:05", (-1250, -50)), ("buell", "19:10", (-1350, 120)), ("wood_art", "19:15", (-1400, -120)),
                 ("sbeatty", "19:20", (-1650, 350)), ("dick", "19:25", (-1650, 150)), ("vc_art", "19:30", (-1560, 520)),
                 ("lytle", "20:00", (-1650, -950)), ("laiboldt", "20:10", (-1500, -700)), ("bradley", "20:15", (-1800, -800)), ("sheridan_art", "20:20", (-1600, -830))):
    walk(id, A(t), p, h=90)
walk("wilder", A("20:30"), (-1800, -1350), h=90)
for id, t, p in (("carlin", "03:00", (-1450, -1300)), ("heg", "03:05", (-1550, -1200)), ("davis_art", "03:10", (-1600, -1350))):
    walk(id, B(t), p, h=60)
# The Confederate army sleeps where it fought; Johnson's, Law's and Hindman's men, and Stewart's, take their places for
# the 20th in the night
for id, t, p in (("sheffield", "21:00", (350, 250)), ("robertson", "21:05", (500, 100)), ("benning", "21:10", (500, 400))):
    walk(id, A(t), p, h=270)
walk("brown", A("21:00"), (-50, 600), h=270); walk("bate", A("21:05"), (50, 850), h=225); walk("clayton", A("21:10"), (150, 600), h=270)
walk("stewart_art", A("21:15"), (300, 700), h=270)
walk("deas", A("21:00"), (-100, -400), h=270); walk("manigault", A("21:05"), (-150, -900), h=270)
walk("anderson", A("21:10"), (150, -650), h=270); walk("hindman_art", A("21:15"), (100, -400), h=270)
walk("trigg", A("21:00"), (-250, -1500), h=280); walk("jkelly", A("21:05"), (-100, -1900), h=280); walk("gracie", A("21:10"), (0, -2200), h=280)
walk("preston_art", A("21:15"), (100, -1800), h=280); walk("williams_art", A("21:20"), (-100, -1300), h=280)
for id, p in (("maney", (950, 400)), ("wright", (700, 300)), ("strahl", (850, 250)), ("cheatham_art", (1000, 550))):
    walk(id, A("20:40"), p, h=300)
for id, p in (("govan", (1350, 200)), ("walthall", (1600, 400)), ("ector", (1750, 900)), ("wilson", (1700, 500)),
              ("walker_art", (1900, 300)), ("liddell_art", (1700, 150))):
    walk(id, A("20:50"), p, h=300)
walk("davidson", A("21:00"), (2300, 1450), h=300); walk("dibrell", A("21:05"), (2300, 1700), h=300); walk("armstrong", A("21:10"), (2450, 1650), h=300)
# Kershaw's and Humphreys's brigades come on the field at one to two in the morning
for id, t, p in (("kershaw", "01:00", (1300, -100)), ("humphreys", "01:10", (1250, -350))):
    enter(id, B(t), (2400, -1150), 300); walk(id, B(t), (2008, -521), p, h=280, kmh=3)

# ======== 20 September ========
# Gist's brigade reaches Alexander's Bridge about sunrise; Walker's corps moves to the right from about six
enter("gist", B("06:00"), (2400, -1150), 300); walk("gist", B("06:00"), (2008, -521), (1810, -20), (1400, 900), (1100, 1850), h=270)
for id, p, t in (("ector", (1100, 2100), "06:00"), ("wilson", (1250, 1950), "06:05"), ("govan", (1350, 2150), "06:10"),
                 ("walthall", (1350, 1800), "06:15"), ("walker_art", (1500, 2000), "06:20"), ("liddell_art", (1500, 1850), "06:25")):
    walk(id, B(t), p, h=270)
# Forrest's three brigades go north of the Reed's Bridge Road on Breckinridge's right
walk("armstrong", B("07:00"), (700, 3100), h=270, kmh=6); walk("dibrell", B("07:05"), (1000, 2800), h=270, kmh=6)
walk("davidson", B("07:10"), (1250, 3050), h=270, kmh=6)
# Breckinridge forms facing west, 700 yards east of the works, his right across the Reed's Bridge Road
walk("helm", B("07:45"), (550, 1950), h=270, kmh=3); walk("stovall", B("07:45"), (550, 2250), h=270, kmh=3)
walk("adams", B("07:45"), (550, 2550), h=270, kmh=3); walk("breck_art", B("07:50"), (750, 2250), h=270, kmh=3, state="firing")
# Cleburne on his left; Deshler put on Bate's right about nine
walk("lpolk", B("08:00"), (550, 1600), h=270); walk("swood", B("08:05"), (500, 1250), h=270)
walk("deshler", B("08:30"), (450, 950), h=270); walk("cleburne_art", B("08:10"), (700, 1300), h=270)
walk("jackson", B("08:00"), (900, 700), h=280); walk("psmith", B("08:05"), (750, 500), h=280)
# At 06:30 Rosecrans orders Negley to Thomas's left; Negley sends John Beatty's brigade, which reaches Baird about seven
# and is pushed out toward the McDonald house, Bridges's guns with it. Wood comes down to relieve Negley.
walk("jbeatty", B("06:45"), (-938, 869), (-703, 1763), (-494, 2242), (-400, 2520), h=45, kmh=5)
walk("negley_art", B("06:47"), (-938, 869), (-703, 1763), (-450, 2330), h=45, kmh=5)
walk("stanley", B("08:40"), (-938, 869), (-703, 1763), (-750, 2000), h=0)
walk("sirwell", B("08:45"), (-1100, 600), (-1300, 850), h=180)
for id, p, t in (("barnes", (-850, 520), "08:40"), ("harker", (-880, 330), "08:45"), ("buell", (-900, 120), "08:50"), ("wood_art", (-1000, 300), "08:55")):
    walk(id, B(t), p, h=90)
# Kershaw is ordered into reserve behind Hood at nine, Humphreys on his left about ten
walk("kershaw", B("09:00"), (800, 200), h=270); walk("humphreys", B("09:30"), (800, 0), h=270)
# Davis "near 10 a.m." into the timber on Wood's right
walk("carlin", B("09:35"), (-1150, -600), (-950, -150), h=90); walk("heg", B("09:40"), (-1250, -600), (-1150, -150), h=90)
walk("davis_art", B("09:40"), (-1250, -700), (-1100, -300), h=90)
# ---- 09:30: Breckinridge attacks. Helm's left regiments come in just north of the breastworks and are raked by King's
# regulars and Scribner; Helm falls and his brigade goes back 200 yards. Stovall and Adams break Beatty's thin line at
# the McDonald house, reach the road and wheel south. ----
charge("helm", B("09:30"), B("09:37"), (-20, 2010), h=270); fight("helm", B("09:37"), B("10:30"), 300)
back("helm", B("10:30"), B("10:45"), (180, 2000), h=270, loss=120)
fight("king", B("09:37"), B("10:45"), 60, h=60); fight("scribner", B("09:37"), B("10:45"), 40, h=90)
charge("stovall", B("09:30"), B("09:41"), (-300, 2500), h=270); fight("jbeatty", B("09:41"), B("09:50"), 80)
fight("negley_art", B("09:30"), B("09:50"), 30)
rout("jbeatty", B("09:50"), B("10:20"), (-700, 1900), h=90, loss=80)
back("negley_art", B("09:50"), B("10:20"), (-750, 1700), h=90, moving="column")
charge("stovall", B("09:57"), B("10:12"), (-400, 2150), h=180)
charge("adams", B("09:30"), B("09:54"), (-445, 2780), h=270); charge("adams", B("09:57"), B("10:12"), (-750, 2330), h=180)
mv("breck_art", B("09:50"), B("10:20"), (100, 2600), h=270, state="firing"); fight("breck_art", B("10:20"), B("10:50"), 0)
# Van Derveer, called from the reserve, comes into the field north of Kelly's house, wheels left and charges a quarter
# mile into the woods, Willich and part of Grose with him; Stanley meets Adams west of the road, and Adams is taken
VANDERVEER_IN = walk("vanderveer", B("09:55:24"), (-700, 1300), (-480, 1600), h=0)
charge("vanderveer", B("10:12"), B("10:20"), (-380, 2120), (-250, 2330), h=20)
charge("willich", B("10:12"), B("10:22"), (-330, 2000), h=20); charge("grose", B("10:12"), B("10:22"), (-560, 1950), h=10)
fight("stovall", B("10:12"), B("10:19"), 150); back("stovall", B("10:19"), B("10:45"), (550, 2250), h=270, loss=100)
fight("vanderveer", B("10:20"), B("10:45"), 200)
charge("stanley", B("10:12"), B("10:18"), (-750, 2160), h=0); fight("stanley", B("10:18"), B("10:45"), 60)
fight("adams", B("10:12"), B("10:19"), 200); back("adams", B("10:19"), B("10:50"), (-430, 2850), (550, 2550), h=270, loss=100)
back("vanderveer", B("10:50"), B("11:10"), (-450, 1950), h=60, moving="column")
back("willich", B("10:45"), B("11:00"), (-420, 1650), h=60, moving="column"); back("grose", B("10:45"), B("11:00"), (-500, 1700), h=60, moving="column")
# ---- 10:00 to 12:00: Cleburne attacks the works. Polk is checked within 175 yards; Wood crosses the open ground near
# Poe's house and loses five hundred in minutes; Deshler holds a low ridge 200 yards out until half past one. ----
charge("lpolk", B("10:00"), B("10:15"), (0, 1700), h=270); fight("lpolk", B("10:15"), B("11:00"), 350)
back("lpolk", B("11:00"), B("11:15"), (300, 1650), h=270)
charge("swood", B("10:00"), B("10:20"), (-250, 900), h=250); fight("swood", B("10:20"), B("10:30"), 400)
back("swood", B("10:30"), B("10:45"), (150, 950), h=250, loss=50)
charge("deshler", B("10:00"), B("10:15"), (-100, 1250), h=280); fight("deshler", B("10:15"), B("13:30"), 300)
fight("cleburne_art", B("10:00"), B("12:00"), 20)
for id in ("cruft", "hazen", "baldwin", "starkweather", "turchin"): fight(id, B("10:05"), B("12:00"), 40)
# Govan attacks the Union left round the north end, forces Van Derveer back, and is run off by Grose, Willich, Stanley and
# Barnes, come up from Wood's line
charge("govan", B("11:00"), B("11:20"), (-300, 2400), h=260)
back("vanderveer", B("11:20"), B("11:30"), (-550, 1760), h=60, loss=60)
charge("grose", B("11:20"), B("11:35"), (-480, 2180), h=20); charge("willich", B("11:20"), B("11:35"), (-300, 2230), h=20)
charge("stanley", B("11:15"), B("11:30"), (-600, 2330), h=60)
fight("govan", B("11:20"), B("11:45"), 350); back("govan", B("11:45"), B("12:15"), (600, 2300), h=270, loss=100)
back("grose", B("11:45"), B("12:15"), (-450, 1300), h=90, moving="column"); back("willich", B("11:45"), B("12:10"), (-420, 1650), h=90, moving="column")
# Gist's brigade under Colquitt goes in about noon where Helm did, and Colquitt falls; Walthall attacks on its left
charge("gist", B("11:45"), B("12:05"), (-20, 2000), h=270); fight("gist", B("12:05"), B("12:35"), 300)
back("gist", B("12:35"), B("12:55"), (400, 2000), h=270, loss=30)
charge("walthall", B("12:00"), B("12:20"), (0, 1820), h=270); fight("walthall", B("12:20"), B("12:40"), 250)
back("walthall", B("12:40"), B("13:00"), (500, 1850), h=270, loss=50)
fight("king", B("11:50"), B("12:40"), 40); fight("scribner", B("12:00"), B("12:40"), 30); fight("dodge", B("11:50"), B("12:40"), 40)
back("deshler", B("13:30"), B("13:50"), (300, 1200), h=280, loss=58)
# ---- 10:45: the order to Wood, "close up on Reynolds as fast as possible, and support him". Brannan stands between
# them, so Wood pulls out and marches north behind Brannan, Barnes and Harker first, Buell last. ----
walk("barnes", B("11:00"), (-938, 869), (-703, 1763), (-550, 2100), h=45, kmh=4)
fight("barnes", B("11:25"), B("11:45"), 30)
walk("harker", B("11:02"), (-1000, 700), h=0, kmh=4, state="column")
mv("buell", B("11:08"), B("11:20"), (-950, 330), h=0, state="column", moving="column")
walk("wood_art", B("11:10"), (-1050, 450), h=0, kmh=4, state="column")
# Stewart attacks into the Poe field on Bragg's direct order, Wood's brigade with him; his left crosses the road
charge("brown", B("11:00"), B("11:12"), (-540, 620), h=270); fight("brown", B("11:12"), B("11:25"), 200)
back("brown", B("11:25"), B("11:45"), (0, 600), h=270, loss=50)
charge("bate", B("11:00"), B("11:12"), (-350, 960), h=260); fight("bate", B("11:12"), B("11:25"), 150)
back("bate", B("11:25"), B("11:45"), (100, 850), h=225, loss=50)
charge("clayton", B("11:02"), B("11:15"), (-300, 650), h=270); fight("clayton", B("11:15"), B("11:25"), 150)
back("clayton", B("11:25"), B("11:45"), (150, 600), h=270, loss=40)
charge("swood", B("11:00"), B("11:15"), (-300, 800), h=260); fight("swood", B("11:15"), B("11:25"), 150)
back("swood", B("11:25"), B("11:45"), (250, 1000), h=260, loss=40)
fight("croxton", B("11:00"), B("11:20"), 50); fight("eking", B("11:00"), B("11:25"), 60, h=120)
# ---- 11:10: Longstreet's column steps off: three divisions, eight brigades, five lines deep. Johnson goes over the
# road past the Brotherton cabin and into the gap; McNair pushes through Connell's fire; Fulton and Sugg rout Buell as
# he files out; Connell's brigade breaks and Church's guns are lost. Benning veers north and stalls in the Poe field. ----
charge("mcnair", B("11:10"), B("11:25"), (-600, 420), h=270); fight("mcnair", B("11:25"), B("11:30"), 120)
charge("mcnair", B("11:30"), B("11:45"), (-1100, 460), h=270); charge("mcnair", B("11:45"), B("11:55"), (-1450, 500), h=270)
charge("fulton", B("11:10"), B("11:23"), (-640, 190), h=270); charge("fulton", B("11:23"), B("11:45"), (-1150, 200), h=270)
charge("fulton", B("11:45"), B("11:57"), (-1550, 220), h=270)
charge("gregg", B("11:12"), B("11:27"), (-620, 50), h=270); charge("gregg", B("11:27"), B("11:45"), (-1150, 100), h=270)
fight("buell", B("11:23"), B("11:28"), 250)
rout("buell", B("11:28"), B("12:00"), (-1300, 700), (-1400, 1200), h=0, loss=150)
fight("connell", B("11:15"), B("11:25"), 150); rout("connell", B("11:25"), B("12:00"), (-1000, 900), (-1450, 1200), (-1640, 1270), h=180, loss=120)
fight("brannan_art", B("11:20"), B("11:30"), 80); back("brannan_art", B("11:30"), B("12:05"), (-1100, 1000), (-1600, 1420), h=180, moving="rout")
back("croxton", B("11:30"), B("12:05"), (-1000, 1050), (-1580, 1320), h=180, loss=200)
back("wood_art", B("11:25"), B("12:00"), (-1350, 1100), (-1400, 1560), h=180, loss=40, moving="rout")
mv("sheffield", B("11:15"), B("11:30"), (-600, 260), h=270, state="charge", moving="charge"); charge("sheffield", B("11:30"), B("11:50"), (-1150, 350), h=270)
mv("robertson", B("11:17"), B("11:32"), (-600, 120), h=270, state="charge", moving="charge"); charge("robertson", B("11:32"), B("11:52"), (-1150, 250), h=270)
charge("benning", B("11:15"), B("11:35"), (-200, 450), (-500, 500), h=330); fight("benning", B("11:35"), B("12:30"), 150)
fight("croxton", B("12:05"), B("12:10"), 0, after="line")
# ---- 11:20 to 12:00: Hindman on Johnson's left. Deas and Anderson strike Carlin and Martin as Davis moves into Wood's
# place, and both break. Laiboldt, sent in in column across the south Dyer field, is broken. Lytle, come from Widow
# Glenn's, stands on the hill at the south-west of the Dyer field and is killed. ----
charge("deas", B("11:20"), B("11:35"), (-700, -300), h=270); charge("deas", B("11:35"), B("11:50"), (-1000, -200), h=270)
charge("anderson", B("11:25"), B("11:40"), (-650, -450), h=270); charge("anderson", B("11:40"), B("12:00"), (-1150, -400), h=270)
charge("manigault", B("11:20"), B("11:35"), (-650, -900), h=270); charge("manigault", B("11:35"), B("11:42"), (-1250, -900), h=270)
mv("hindman_art", B("11:30"), B("11:45"), (-550, -400), h=270, state="firing"); fight("hindman_art", B("11:45"), B("13:00"), 10)
mv("carlin", B("11:20"), B("11:32"), (-900, 150), h=90, state="firing"); fight("carlin", B("11:32"), B("11:36"), 200)
mv("heg", B("11:22"), B("11:35"), (-1100, 0), h=90, state="firing"); fight("heg", B("11:35"), B("11:38"), 150)
fight("davis_art", B("11:30"), B("11:45"), 40)
walk("laiboldt", B("11:30"), (-1300, -250), (-1150, -60), h=60, state="column"); fight("laiboldt", B("11:45"), B("11:52"), 200)
LYTLE_STANDS = walk("lytle", B("11:30"), (-1650, -360), h=90, kmh=5); fight("lytle", LYTLE_STANDS, B("12:05"), 300)
mv("bradley", B("11:35"), B("11:45"), (-1600, -520), h=60, state="firing"); fight("bradley", B("11:45"), B("11:58"), 120)
fight("sheridan_art", B("11:40"), B("12:00"), 40)
fight("deas", B("11:50"), B("12:00"), 150); charge("deas", B("12:00"), B("12:15"), (-1500, -320), h=270); fight("deas", B("12:15"), B("12:30"), 150)
fight("anderson", B("12:00"), B("12:15"), 60)
# The right goes west over the ridge to the Dry Valley road and north toward McFarland's Gap, off the map
DRY_OUT = road('dry_valley', (-1890, 499), W_DRY)
rout("carlin", B("11:36"), B("12:12"), (-1600, 100), (-1890, 499), h=320, loss=100); off("carlin", B("12:12"), *DRY_OUT, kmh=4)
rout("heg", B("11:38"), B("12:15"), (-1700, 0), (-1890, 470), h=320, loss=80); off("heg", B("12:15"), *DRY_OUT, kmh=4)
rout("davis_art", B("11:45"), B("12:15"), (-1700, -300), (-1900, 430), h=320); off("davis_art", B("12:15"), *DRY_OUT, kmh=4)
rout("laiboldt", B("11:52"), B("12:22"), (-1700, -100), (-1890, 499), h=320, loss=80); off("laiboldt", B("12:22"), *DRY_OUT, kmh=4)
rout("lytle", B("12:05"), B("12:35"), (-1880, -100), (-1900, 450), h=330, loss=100); off("lytle", B("12:35"), *DRY_OUT, kmh=4)
rout("bradley", B("11:58"), B("12:25"), (-1900, -300), (-1950, 450), h=330, loss=80); off("bradley", B("12:25"), *DRY_OUT, kmh=4)
back("sheridan_art", B("12:00"), B("12:25"), (-1880, -200), (-1920, 470), h=330, moving="rout"); off("sheridan_art", B("12:25"), *DRY_OUT, kmh=4)
# Manigault's three left regiments, crossing the Widow Glenn field, are struck by Wilder and driven back over the road.
# Dana stops Wilder's charge into Longstreet's flank, and he leaves about four for Chattanooga Valley.
mv("wilder", B("11:36"), B("11:43"), (-1700, -1100), h=45, state="firing"); fight("manigault", B("11:42"), B("11:44:30"), 250)
rout("manigault", B("11:44:30"), B("12:15"), (-650, -1000), (-300, -900), h=270, loss=100)
fight("wilder", B("11:43"), B("12:20"), 30)
off("wilder", B("16:00"), (-2600, -1150), (-4440, -1250), kmh=5.5)
# ---- 11:45 to 12:15: Johnson is on the ridge west of the Dyer field a few minutes before noon. Sugg, Law's brigade
# and Robertson wheel north up the field and take the guns on its west side; Van Cleve's two brigades, marching for
# Thomas, are run over; Rosecrans is swept off his knoll and rides for McFarland's Gap. ----
# Johnson is on the ridge a few minutes before noon; the wheel north up the field comes after it
charge("gregg", B("11:45"), B("11:57"), (-1450, 250), h=270); charge("gregg", B("12:16"), B("12:26"), (-1450, 600), h=0)
charge("sheffield", B("12:16"), B("12:24"), (-1300, 760), h=0); charge("robertson", B("12:16"), B("12:24"), (-1250, 560), h=0)
walk("sbeatty", B("11:30"), (-1550, 650), h=0, state="column"); walk("dick", B("11:32"), (-1500, 430), h=0, state="column")
fight("sbeatty", B("12:18"), B("12:22"), 120); back("sbeatty", B("12:22"), B("12:47"), (-1700, 1000), (-1540, 1360), h=180, loss=60)
fight("dick", B("12:18"), B("12:22"), 120); rout("dick", B("12:22"), B("12:52"), (-2000, 650), (-2134, 856), h=300, loss=60)
off("dick", B("12:52"), *road('dry_valley', (-2134, 856), W_DRY), kmh=4)
fight("vc_art", B("12:16"), B("12:20"), 80); back("vc_art", B("12:20"), B("12:50"), (-2000, 700), (-2134, 856), h=300, moving="rout")
off("vc_art", B("12:50"), *road('dry_valley', (-2134, 856), W_DRY), kmh=4)
fight("gregg", B("12:26"), B("12:33"), 80); fight("sheffield", B("12:24"), B("12:33"), 60); fight("robertson", B("12:24"), B("12:33"), 60)
# ---- 12:00 to 13:00: Harker, halted as he left the Dyer field, forms across its north end and counter-attacks; Law's
# and Johnson's men break back over the field and Hood is shot. Kershaw comes up through the gap and charges across
# the field, and Harker falls back over the spur to Snodgrass Hill. ----
mv("harker", B("11:40"), B("11:50"), (-1250, 900), h=180, state="line")
charge("harker", B("12:28"), B("12:32"), (-1250, 700), h=180)
back("sheffield", B("12:33"), B("12:53"), (-900, 450), h=270, loss=120); back("robertson", B("12:33"), B("12:53"), (-850, 300), h=270, loss=100)
back("gregg", B("12:33"), B("12:50"), (-1150, 400), h=270, loss=60)
back("harker", B("12:50"), B("13:00"), (-1250, 900), h=180, state="firing")
walk("kershaw", B("11:00"), (-600, 200), (-1100, 250), h=0); walk("humphreys", B("11:05"), (-600, 50), (-1000, 150), h=0)
charge("kershaw", B("13:08"), B("13:16"), (-1300, 1000), h=0)
back("harker", B("13:12"), B("13:25"), (-1300, 1420), h=170, loss=80, state="firing")
mv("humphreys", B("12:50"), B("13:05"), (-1050, 1000), h=0); fight("humphreys", B("13:05"), B("13:20"), 100)
# ---- 12:00 to 13:30: Horseshoe Ridge fills. Brannan swings his right back to the ridge with what is left of Connell
# and Croxton; Harker in the Snodgrass yard with part of Buell; Stanley's brigade under Stoughton, Samuel Beatty's men
# and Sirwell's 21st Ohio extend the line west over the hills. Negley gathers the guns behind the hill and takes them
# off toward McFarland's Gap about half past one. ----
walk("stanley", B("11:45"), (-1000, 1700), (HILL1[0] + 20, HILL1[1] + 10), h=180)
# Only the 21st Ohio of Sirwell's brigade, 539 men, went to the ridge (note §3.5); the other three regiments went with
# Negley. From here the unit is that regiment.
regroup("sirwell", B("11:20"), SIRWELL_21OH)
walk("sirwell", fmt(sec(B("11:20")) + 1), (-1600, 1100), (HILL3[0] + 80, HILL3[1] - 10), h=180)
walk("buell", B("12:00"), (-1340, 1530), h=180)
walk("wood_art", B("12:05"), (-1380, 1580), h=180); fight("wood_art", B("13:05"), B("13:45"), 10)
walk("negley_art", B("11:45"), (-1100, 1750), (-1400, 1720), h=180)
off("negley_art", B("13:30"), (-1300, 2300), (-1300, 2870), *road('mcfarland', (-1300, 2870), W_MCFARLAND))
fight("brannan_art", B("13:05"), B("13:45"), 30)
# ---- 13:00: Kershaw assaults three times up the slope from the ravine, falls back 250 yards and stays pinned;
# Humphreys finds the hill entrenched and is let off ----
charge("kershaw", B("13:16"), B("13:19"), (-1350, 1200), h=0); fight("kershaw", B("13:19"), B("13:26"), 250)
back("kershaw", B("13:26"), B("13:30"), (-1350, 980), h=0, loss=80, state="firing"); fight("kershaw", B("13:30"), B("14:30"), 75)
for id in ("harker", "stanley", "croxton", "connell", "sbeatty"): fight(id, B("13:05"), B("13:45"), 40)
# ---- 13:30 to 14:00: Granger marches from McAfee's Church about eleven with Steedman's two brigades, down the road
# under Forrest's guns, then west of it past the Cloud house and down through the Snodgrass field ----
STEEDMAN_IN = [(-800, 4440), (-950, 3400), (-1054, 2836), (-1200, 1900), (-1700, 1600)]
enter("whitaker", B("12:45"), STEEDMAN_IN[0], 190); walk("whitaker", B("12:45"), *STEEDMAN_IN[1:], (-1960, 1520), h=180, kmh=4)
enter("mitchell", B("12:52"), STEEDMAN_IN[0], 190); walk("mitchell", B("12:52"), *STEEDMAN_IN[1:], (-2120, 1430), h=180, kmh=4)
enter("steedman_art", B("12:58"), STEEDMAN_IN[0], 190); walk("steedman_art", B("12:58"), *STEEDMAN_IN[1:], (-1880, 1530), h=180, kmh=4); fight("steedman_art", B("14:05"), B("14:40"), 0)
fight("armstrong", B("12:00"), B("13:00"), 10, state="firing"); fight("dibrell", B("12:00"), B("13:00"), 10, state="firing")
# ---- 14:00: Bushrod Johnson, from the ridge near Vittetoe's, attacks the west end of the ridge, Sugg right, Fulton
# left, McNair behind. Fulton gains the crest and is turning Brannan's flank when Steedman's brigades come over the top,
# Whitaker left and Mitchell right, and throw him back. ----
walk("gregg", B("13:05"), (-1700, 500), (-1850, 920), h=10)
walk("fulton", B("13:00"), (-2100, 650), (-2150, 920), h=20)
walk("mcnair", B("13:10"), (-2000, 760), h=20)
walk("bj_art", B("13:00"), (-600, 300), (-1950, 650), h=20)
walk("hindman_art", B("13:05"), (-1900, 450), (-2100, 700), h=20)
charge("fulton", B("13:57"), B("14:00"), (-2080, 1180), h=20); charge("gregg", B("14:00"), B("14:10"), (-1850, 1150), h=10)
charge("whitaker", B("14:05"), B("14:20"), (HILL3[0] - 20, HILL3[1] + 10), h=180); charge("mitchell", B("14:05"), B("14:20"), (SPUR_W[0], SPUR_W[1] + 20), h=190)
fight("fulton", B("14:00"), B("14:20"), 150); back("fulton", B("14:20"), B("14:35"), (-2150, 880), h=20, loss=40)
fight("gregg", B("14:10"), B("14:30"), 150); back("gregg", B("14:30"), B("14:45"), (-1850, 900), h=10, loss=30)
fight("whitaker", B("14:20"), B("14:40"), 450); fight("mitchell", B("14:20"), B("14:40"), 150)
fight("sirwell", B("13:55"), B("14:30"), 30)
# ---- 14:00 to 15:00: a lull on the left wing. Van Derveer, hearing the firing, leaves the Kelly field and goes in
# between Brannan and Steedman; Hazen comes over from Palmer about three to Harker's support. ----
walk("vanderveer", B("14:06"), (-1000, 1700), (-1350, 1650), (-1600, 1500), (-1770, 1260), h=180)
walk("hazen", B("14:45"), (-700, 1400), (-1220, 1480), h=150)
# ---- 15:00 to 16:00: Anderson comes up on Kershaw's left and attacks; Deas and Manigault swing right onto Johnson's
# left at half past three; all go in again a little after four and fail ----
walk("anderson", B("14:35"), (-1300, 300), (-1560, 950), h=0)
charge("anderson", B("15:09"), B("15:12"), (-1580, 1170), h=0); fight("anderson", B("15:12"), B("15:15"), 150)
back("anderson", B("15:15"), B("15:25"), (-1560, 950), h=0, loss=30)
walk("deas", B("15:05"), (-2000, 300), (-2300, 850), h=20)
walk("manigault", B("14:40"), (-1500, -300), (-2000, 300), (-2450, 780), h=20)
for id, p in (("anderson", (-1580, 1170)), ("deas", (-2250, 1100)), ("manigault", (-2380, 1000)), ("fulton", (-2100, 1130)), ("gregg", (-1850, 1130))):
    q = last(id); charge(id, B("16:05"), B("16:18"), p, h=15); fight(id, B("16:18"), B("16:40"), 120 if id != "manigault" else 80)
    back(id, B("16:40"), B("16:52"), q, h=15, loss=30)
for id in ("bj_art", "hindman_art"): fight(id, B("13:57"), B("14:40"), 0); fight(id, B("16:05"), B("16:40"), 0)
fight("kershaw", B("16:05"), B("16:40"), 75)
for id in ("whitaker", "mitchell", "vanderveer", "sirwell", "stanley", "connell", "croxton", "sbeatty", "harker", "hazen"):
    fight(id, B("15:00"), B("16:40"), 60 if id in ("whitaker", "vanderveer") else 15 if id == "sirwell" else 30)
# ---- 16:30 to 18:00: Preston, ordered forward from near the Brotherton cabin, assaults: Gracie on the right against
# Hill 1, Harker, Hazen and Stanley; Kelly on the left between Hills 2 and 3. Trigg, held back until half past two,
# follows. Longstreet came back from Bragg about three and ordered Preston up. ----
walk("gracie", B("14:50"), (-300, -1000), (-550, 150), h=300)
walk("jkelly", B("14:55"), (-400, -1000), (-650, 0), h=300)
walk("trigg", B("14:30"), (-500, -600), (-700, -150), h=300)
walk("preston_art", B("14:50"), (-500, -500), (-900, 300), h=330)
walk("gracie", B("16:00"), (-1050, 450), (-1250, 1050), h=330)
walk("jkelly", B("16:00"), (-1200, 450), (-1700, 1000), h=0)
walk("trigg", B("16:10"), (-1300, 500), (-1850, 880), h=10)
charge("gracie", B("16:32"), B("16:37"), (-1420, 1220), h=330); fight("gracie", B("16:37"), B("18:00"), 725)
charge("jkelly", B("16:32"), B("16:40"), (-1760, 1160), h=0); fight("jkelly", B("16:40"), B("18:30"), 300)
for id, loss in (("harker", 100), ("hazen", 120), ("stanley", 60), ("vanderveer", 120), ("whitaker", 150), ("croxton", 60), ("connell", 40), ("sirwell", 20)):
    fight(id, B("16:40"), B("18:00"), loss)
fight("preston_art", B("16:00"), B("18:00"), 10)
for id in ("brannan_art", "wood_art", "steedman_art"): fight(id, B("16:40"), B("18:00"), 30 if id == "brannan_art" else 10)
# Williams's guns: "Buckner's battery of 12 guns raked the enemy line"; placed at the south end of the Poe field, firing
# north into the Kelly field salient [inferred]
walk("williams_art", B("12:15"), (-300, -500), (-450, 470), h=0, state="firing"); fight("williams_art", B("13:00"), B("13:50"), 10)
# ---- 16:00 to 18:00: Polk orders a general advance; the right wing goes in. Thomas orders the withdrawal: Reynolds
# goes first, north up the road, and Turchin clears Liddell's men from across it; Palmer, Johnson and Baird follow
# across the Kelly field and the road under fire, west through the woods to the McFarland's Gap road. ----
walk("govan", B("16:39"), (-600, 2600), h=200); walk("walthall", B("16:40"), (-650, 2400), h=200)
walk("turchin", B("17:02"), (-540, 1700), (-520, 2100), h=0, kmh=4.5)
charge("turchin", B("17:17"), B("17:22"), (-560, 2430), h=0); fight("turchin", B("17:22"), B("17:32"), 60)
back("govan", B("17:25"), B("17:45"), (-100, 2800), h=200, loss=200); back("walthall", B("17:30"), B("17:45"), (-200, 2600), h=200, loss=100)
walk("eking", B("17:05"), (-560, 1700), (-560, 2330), h=0, kmh=4)
TO_GAP = [(-900, 2600), (-1054, 2836)] + road('mcfarland', (-1054, 2836), W_MCFARLAND)
off("turchin", B("17:40"), *TO_GAP); off("eking", B("17:45"), *TO_GAP); off("reynolds_art", B("17:10"), (-600, 1700), *TO_GAP)
THRU_WOODS = [(-700, 1700), (-1000, 2100)] + TO_GAP[1:]
for id, t, loss in (("grose", "17:17", 50), ("cruft", "17:19", 50), ("palmer_art", "17:20", 20), ("barnes", "17:22", 40),
                    ("baldwin", "17:30", 80), ("willich", "17:32", 60), ("johnson_art", "17:35", 20), ("dodge", "17:40", 80),
                    ("jbeatty", "17:40", 60), ("starkweather", "17:45", 150), ("scribner", "17:48", 200), ("king", "17:50", 250), ("baird_art", "17:52", 20)):
    stand(id, B(t), strength=carried(id, "strength") - loss); off(id, plus(B(t), 1), *THRU_WOODS)
charge("lpolk", B("16:30"), B("16:50"), (-150, 1700), h=270); charge("lpolk", B("17:20"), B("17:50"), (-480, 1750), h=270, loss=200)
charge("jackson", B("17:00"), B("17:20"), (-250, 1300), h=270); charge("jackson", B("17:20"), B("17:50"), (-520, 1400), h=270)
charge("adams", B("17:00"), B("17:30"), (-300, 2350), h=270); charge("adams", B("17:30"), B("17:55"), (-555, 2320), h=270)
charge("stovall", B("17:00"), B("17:40"), (-400, 2000), h=270); charge("helm", B("17:00"), B("17:40"), (-250, 1880), h=270)
charge("swood", B("17:00"), B("17:40"), (-350, 1100), h=270); charge("deshler", B("17:00"), B("17:40"), (-200, 1350), h=270)
charge("brown", B("17:00"), B("17:40"), (-300, 760), h=270); charge("clayton", B("17:00"), B("17:40"), (-420, 600), h=270)
charge("bate", B("17:00"), B("17:40"), (-250, 960), h=270)
charge("gist", B("17:00"), B("17:40"), (-150, 2050), h=270); charge("walthall", B("17:50"), B("18:10"), (-500, 2550), h=270)
charge("govan", B("17:50"), B("18:10"), (-450, 2750), h=240)
mv("armstrong", B("17:00"), B("17:40"), (-150, 3050), h=270, state="firing"); mv("dibrell", B("17:00"), B("17:40"), (100, 2850), h=270, state="firing")
# ---- 18:00 to 19:30: Steedman, out of ammunition, withdraws; the 22nd Michigan and 89th Ohio stay on the hill. Trigg
# comes round Kelly's left up a ravine in the dusk and takes them and the 21st Ohio. Thomas orders Wood and Van Derveer
# off about seven. ----
RIDGE_OUT = [(-1500, 2300), (-1700, 2900)] + road('mcfarland', (-1700, 2900), W_MCFARLAND)
stand("whitaker", B("18:16"), strength=carried("whitaker", "strength") - 300); off("whitaker", B("18:17"), (-1950, 1700), *RIDGE_OUT)
off("mitchell", B("18:30"), (-2100, 1700), *RIDGE_OUT); off("steedman_art", B("18:18"), *RIDGE_OUT)
charge("trigg", B("18:28"), B("18:36"), (-1950, 1150), (HILL3[0] + 20, HILL3[1] - 30), h=0); fight("trigg", B("18:36"), B("19:05"), 60)
# The note gives no count for the capture. The replay takes the brigade's 142 missing in the revised return as the
# regiment's men taken here, and its 124 killed and wounded as lost on the ridge before it.
fight("sirwell", B("18:00"), B("18:55"), 59); stand("sirwell", B("18:55"), strength=carried("sirwell", "strength") - 142)
off("sirwell", B("18:56"), (-1800, 1700), *RIDGE_OUT)
for id, t in (("vanderveer", "19:00"), ("harker", "19:02"), ("hazen", "19:04"), ("buell", "19:06"), ("wood_art", "19:08"), ("stanley", "19:10"),
              ("sbeatty", "19:12"), ("connell", "19:14"), ("croxton", "19:16"), ("brannan_art", "19:20")):
    off(id, B(t), (last(id)[0], last(id)[1] + 400), *RIDGE_OUT)
# The firing stops between half past seven and eight: every unit still in action stands down where it is
for id in BASE:
    if carried(id, "state") in ("firing", "charge") and sec(KEYS[id][-1]["t"]) < sec(B("19:40")): stand(id, B("19:40"), state="line")
# Johnson draws back 250 yards on the ridge nearly eight; the Army of Tennessee sleeps where it fought
for id in ("fulton", "gregg", "mcnair"): back(id, B("19:45"), B("19:55"), (last(id)[0], last(id)[1] - 230), h=20)


# ---- losses: each brigade's falls above are scaled so that its total over both days is the figure the note gives.
# Union brigades from the revised return (OR vol. 30 part 1, pp. 171-178); Confederate from the brigade and division
# reports. Stovall is Breckinridge's 1,240 less Helm and Adams; Govan and Walthall share Liddell's 1,402; Manigault is
# Hindman's 1,850 less Anderson and Deas; Trigg is Preston's 1,336 less Gracie and Kelly; Humphreys is McLaws's 640 on
# the 20th less Kershaw. The rest are the replay's own, spread over the fights the note describes, and stated nowhere.
# Sirwell's is not scaled: his brigade's 266 (29 killed, 95 wounded, 142 missing) are set above on the 21st Ohio alone.
LOSS = {
    "scribner": 732, "starkweather": 606, "king": 839, "jbeatty": 310, "stanley": 215, "connell": 442, "croxton": 938,
    "vanderveer": 810, "wilder": 125, "eking": 484, "turchin": 343, "carlin": 651, "heg": 696, "willich": 535, "dodge": 536, "baldwin": 568,
    "lytle": 460, "laiboldt": 389, "bradley": 517, "buell": 651, "harker": 392, "cruft": 290, "hazen": 500, "grose": 517, "sbeatty": 331,
    "dick": 279, "barnes": 299, "whitaker": 1326, "mitchell": 461,
    "jackson": 490, "deshler": 418, "swood": 776, "lpolk": 610, "helm": 471, "adams": 429, "stovall": 340, "gist": 336, "wilson": 605,
    "ector": 536, "govan": 701, "walthall": 701, "anderson": 558, "deas": 745, "manigault": 547, "brown": 480, "bate": 593, "clayton": 634,
    "gracie": 725, "jkelly": 323, "trigg": 288, "fulton": 400, "gregg": 611, "kershaw": 504, "humphreys": 136,
}
assert SIRWELL_21OH - [k["strength"] for k in KEYS["sirwell"] if "strength" in k][-1] == 29 + 95 + 142
# Where the note gives a brigade's strength on the morning of the 20th as well, each day's falls are scaled to that day's
# loss: Fulton 869 "(556 on the 20th)", Gregg 1,352 "(848)", Bate 1,085 "(735 on the 20th)" [note §2.2]. Brown's
# "1,210 (729 on the 20th)" is not used: it leaves 481 lost on the 19th against his 480 for both days, and Brown attacked
# twice on the 20th and was wounded, so his split stays the replay's.
DAY20 = {"fulton": 556, "gregg": 848, "bate": 735}
def scale(ks, s0, s1, total, t0=None, t1=None):  # scale the falls between t0 and t1, from s0 there, to `total`
    span = [k for k in ks if "strength" in k and (t0 is None or sec(k["t"]) >= sec(t0)) and (t1 is None or sec(k["t"]) < sec(t1))]
    have = s0 - span[-1]["strength"] if span else 0
    assert have > 0, (id, t0, t1, "no loss to scale")
    for k in span: k["strength"] = s1 - round((s0 - k["strength"]) * total / have)
for id, total in LOSS.items():
    s0, ks = BASE[id][6], KEYS[id]
    if id in DAY20:
        m = DAY20[id]; raw20 = [k["strength"] for k in ks if "strength" in k and sec(k["t"]) < sec(B("06:00"))][-1]
        scale(ks, raw20, m, total - (s0 - m), t0=B("06:00")); scale(ks, s0, s0, s0 - m, t1=B("06:00"))
        assert [k["strength"] for k in ks if "strength" in k and sec(k["t"]) < sec(B("06:00"))][-1] == m, id
    else: scale(ks, s0, s0, total)
    assert s0 - [k["strength"] for k in ks if "strength" in k][-1] == total, id

# ---- assemble and check ----
# Deeper formations where the record has a brigade in several lines: Longstreet's column, eight brigades on a
# two-brigade front; King's regulars "in four lines behind low breastworks"; Hazen and Cruft in two lines and Grose in
# double column; Van Derveer "in two lines, closed en masse"; Harker in two lines in the Snodgrass yard. It also keeps
# eleven brigades inside the Kelly field line from drawing four times its length.
RANKS = {id: 4 for id in ("mcnair", "fulton", "gregg", "sheffield", "robertson", "benning", "kershaw", "humphreys",
                          "king", "hazen", "cruft", "grose", "vanderveer", "harker")}
# The same on Horseshoe Ridge, where eleven Confederate brigades close on eight Union ones along 800 m of crest
RANKS.update({id: 4 for id in ("whitaker", "mitchell", "connell", "croxton", "stanley", "sbeatty", "sirwell", "buell",
                               "gracie", "jkelly", "trigg", "anderson", "deas", "manigault")})
# The creek is "deep, steep-banked", fordable only at the named fords (note §1.3): a leg may cross it only within 300 m of
# a ford, a bridge or the mills, the note's error on the fords.
CROSSINGS = [DALTON, THEDFORD, P['alexanders_bridge'], P['reeds_bridge'], P['mills']]
def cuts(a, b, c, d):  # where segment a-b crosses segment c-d, or None
    r, q = (b[0] - a[0], b[1] - a[1]), (d[0] - c[0], d[1] - c[1]); den = r[0] * q[1] - r[1] * q[0]
    if not den: return None
    t, u = ((c[0] - a[0]) * q[1] - (c[1] - a[1]) * q[0]) / den, ((c[0] - a[0]) * r[1] - (c[1] - a[1]) * r[0]) / den
    return (a[0] + t * r[0], a[1] + t * r[1]) if 0 <= t <= 1 and 0 <= u <= 1 else None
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
        for c, d in zip(CREEK, CREEK[1:]):
            x = moved and cuts((a["x"], a["y"]), (b["x"], b["y"]), c, d)
            assert not x or min(math.dist(x, f) for f in CROSSINGS) <= 300, (id, a["t"], b["t"], tuple(map(round, x)), "over the creek away from a ford")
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
    units.append(dict(id=id, side=side, name=name, short=short, commander=commander, type=type, strength=strength, keys=ks, **extra, **({"ranks": RANKS[id]} if id in RANKS else {})))

# Chapters: (time, title, text, camera centre, metres across, playback speed, clock time the sources record or None).
# Each is at a time the note records; where the reports' clocks differ by up to an hour, the staff ride handbook's.
CHAPTERS = [
    (A("06:00"), "The armies in the woods", "Bragg's army came over West Chickamauga Creek yesterday and in the night. Bushrod Johnson's column, with Forrest, drove Minty's cavalry over Reed's Bridge and was across about four; Wilder held Alexander's Bridge and fell back toward the Viniard farm at five. In the night Thomas marched the XIV Corps from Crawfish Spring past Widow Glenn's to the Kelly farm, the head of his column there about daylight. Dan McCook's brigade, at the Reed's Bridge Road at dark, took 22 prisoners of McNair's brigade. The field is forest with farms cut into it, and no one in it can see far. Bragg has crossed the creek to bring the Union army to battle. The question is whether that army can hold its line in these woods, and Thomas's corps stands first in the way.", [300, -300], 8000, 300, "6 AM"),
    (A("07:30"), "Jay's Mill", "Before sunrise a scout of the 1st Georgia Cavalry found Dan McCook's men at the spring by Jay's Mill, and Davidson's brigade chased them into the woods. McCook was gone by seven, telling Thomas that one Confederate brigade was cut off west of the creek. Brannan marches east to take it. About half past seven Croxton meets Davidson's dismounted troopers in the woods west of the mill. Van Derveer goes north to McDonald's and out the Reed's Bridge Road, Connell behind him.", [1100, 1700], 3200, 60, "about 7:30 AM"),
    (A("09:00"), "Baird goes in", "About nine Walker sends Wilson's brigade up the Alexander's Bridge and Jay's Mill Roads onto Croxton's right, and Croxton gives ground several hundred yards. Forrest takes Ector's brigade, without Walker's knowledge, and Dibrell's dismounted troopers against Van Derveer on the Reed's Bridge Road; both attacks fail. Baird comes out of the Kelly field with two brigades abreast and one behind. King's regulars take Croxton's place facing south-east, Scribner comes up on Croxton's right and drives Wilson, and Croxton goes back for ammunition.", [1300, 1400], 2800, 120, "about 9 AM"),
    (A("11:30"), "Liddell breaks Baird", "Liddell's division, Govan on the left and Walthall on the right, comes north across the Brotherton Road and through the Winfrey field. It breaks Scribner, who loses Van Pelt's six Parrotts, then Starkweather, then King's regulars, who lose Burnham's Battery H. Scribner and Starkweather run back over the LaFayette Road. King's men run through Van Derveer's line on the Reed's Bridge Road; Van Derveer and Connell stop Walthall, the 9th Ohio retakes Battery H, and Croxton comes back on Govan's flank. Liddell goes back across the Brotherton Road. Liddell put his attack at a quarter past twelve; the 2nd Minnesota's watch, an hour ahead, put the end of the fight at half past eleven.", [1150, 1300], 2600, 30, "about 11:30 AM"),
    (A("13:00"), "The Winfrey and Brock fields", "Cheatham's division, across Dalton's Ford since seven, passes Walker's left and attacks north-west: Wright on the left, Preston Smith in the centre, Jackson on the right, Strahl and Maney behind. Jackson drives Croxton near the Winfrey farm. Johnson's division, which left Crawfish Spring about sunrise, reached the Kelly field about noon and goes in beside Baird, Baldwin on the left and Willich on the right, Dodge behind. Palmer's division, called from the mills about noon, attacks south-east from near the Poe field in echelon, Hazen, Cruft and Grose, and engages about half past twelve. Van Cleve forms on Grose's right; his 79th Indiana takes Carnes's battery, sent in on Wright's left with no support, and Wright falls back.", [500, 450], 3200, 30, "about 1 PM"),
    (A("14:00"), "The Brotherton Road and Viniard's", "Maney relieves Jackson about two, Dibrell's troopers on his right, and holds only forty-five minutes before Johnson's division drives him and retakes the Winfrey field. Stewart, sent north from Thedford's Ford near noon, attacks west along the Brotherton Road: Clayton first, near an hour, losing nearly 400 men, then Brown. To the south Davis's division, up from Crawfish Spring by Widow Glenn's, goes east over the LaFayette Road north of Viniard's, Heg on the left and Carlin on the right, and Heg meets Gregg's brigade of Bushrod Johnson's division. Davis put the first contact at half past twelve and Johnson at two.", [-50, -450], 3400, 30, "about 2 PM"),
    (A("15:00"), "Bushrod Johnson crosses the road", "Turchin relieves Hazen about three, and Edward King's brigade goes in on Van Cleve's right; the 75th Indiana stays with Harris's and Swallow's batteries on the ridge over the road in the Brotherton field. Bushrod Johnson's division attacks west. Gregg drives Heg across the LaFayette Road and is badly wounded. The 39th North Carolina and 25th Arkansas of McNair's brigade pass Gregg's left 200 yards into the Glenn field and are thrown back by Wilder's flank fire and Lilly's guns. Wood leaves Lee and Gordon's Mills at three, Buell to form north of the Viniard house and Harker to go on up the road.", [-700, -1500], 4400, 30, "3 PM"),
    (A("15:30"), "Bate breaks Van Cleve", "Bate goes in about half past three and breaks Van Cleve, whose men and Hazen's stand a moment behind Reynolds's guns on the Brotherton ridge before they are driven west. Clayton, rearmed, gets into the Dyer field, and Stewart's men are 200 or 300 yards beyond the road; at 4:25 Garfield writes of a gap in the line. Fulton crosses the road south of Stewart and swings north against Van Cleve's right, until two of Harker's regiments fire into his rear and drive him back over the road. At Viniard's, Robertson's Texans and Benning's Georgians drive Carlin and Buell out of the field to the ditch, where Wilder's Spencers and Lilly's canister, about 200 rounds at 70 to 350 yards, stop them. Trigg goes in on Robertson's left.", [-600, -650], 3400, 30, "about 3:30 PM"),
    (A("16:30"), "The gap is closed", "Negley arrives from Glass's Mill at 4:25. Brannan, marched south from the left about three, and Reynolds close on Stewart's flanks, and Stewart goes back east of the road. Sheffield's brigade drives back Grose and Cruft, and Turchin and Cruft strike back into its flank. Sheridan comes up from the mills: Bradley drives the enemy back across the road and retakes the 8th Indiana Battery, and Bradley is wounded twice. Davis and Wood counter-attack at Viniard's several times, and Heg is mortally wounded. Robertson is recalled about sunset. Hindman's division, over Hunt's Ford about three, forms on Hood's left.", [-500, -500], 3800, 60, "4:30 PM"),
    (A("18:00"), "Cleburne at sunset", "Cleburne crossed Thedford's Ford late in the afternoon and formed behind Liddell and Cheatham, his right near Jay's Mill. After sunset he attacks west, Jackson and Preston Smith of Cheatham's on his left, and strikes Johnson and Baird round the Winfrey field under a half moon. Baldwin is killed leading the 6th Indiana; two of Baird's brigades fire into each other; Dodge loses most of the 77th Pennsylvania and half the 79th Illinois; Preston Smith rides into Dodge's line and is shot. Willich has a written order to fall back at half past six. Lucius Polk's brigade halts nearly nine, and the fight closes between nine and ten. Johnson and Baird go back into the Kelly field line, and Cleburne holds the Winfrey field.", [900, 1050], 2800, 120, "6 PM"),
    (A("23:00"), "The night", "Breckinridge, up from Glass's Mill, crossed Alexander's Bridge near sunset and bivouacs a mile and a half beyond it. Longstreet reached Bragg about eleven, and Bragg divides his army into two wings, Polk's on the right and Longstreet's on the left. Polk's order for an attack at daylight, written at half past eleven, never reaches Hill. Rosecrans holds a council at Widow Glenn's, and his orders go out at a quarter to midnight. The night falls into the 30s. From three to daylight Thomas's men build a breastwork of logs and rails round the Kelly field. Kershaw's and Humphreys's brigades come on the field between one and two.", [0, 600], 8000, 600, "11 PM"),
    (B("06:30"), "Fog and frost", "A heavy frost, and a heavy fog over the field, thickest near the creek and thickened by smoke from the burning woods; it is gone by midmorning. Bragg ordered the attack for day dawn. At 6:30 Rosecrans orders Negley to Thomas's left, and at 6:35 McCook to fill Negley's place. Negley cannot leave until he is relieved and sends John Beatty's brigade, which reaches Baird about seven and is pushed out toward the McDonald house. Wood's division comes down to relieve him. Hill reads Polk's order at 7:25 while his men draw rations, and Bragg rides up about eight.", [-500, 1300], 4200, 300, "6:30 AM"),
    (B("09:30"), "Breckinridge attacks", "Breckinridge advances at half past nine, Adams on the right, Stovall in the centre, Helm on the left; the reports put it anywhere from half past eight to ten. Helm's three left regiments pass just north of the breastworks and are raked by King's regulars and Scribner's brigade. Helm is mortally wounded, two charges fail, and his brigade falls back 200 yards. Stovall and Adams go on, break John Beatty's thin line at the McDonald house, where Bridges loses two guns, reach the LaFayette Road and wheel south, Adams west of it and Stovall east.", [0, 2250], 2400, 30, "9:30 AM"),
    (B("10:10"), "Stovall in the Kelly field", "Stovall brushes past the Federal left and reaches the north edge of the Kelly field. Van Derveer, called from the reserve, comes into the field north of Kelly's house facing east, wheels left and charges over a quarter of a mile into the woods, Willich and part of Grose's brigade with him; the fight lasts perhaps fifteen or twenty minutes. West of the road Stanley's brigade meets Adams, who is wounded and taken. Cleburne attacks the works about ten: Lucius Polk is checked within 175 yards, Wood crosses the open ground near Poe's house and loses five hundred men in minutes, and Deshler holds a low ridge 200 yards out. Breckinridge is back where he started about eleven. Then Govan comes round the Union left and is run off by Grose, Willich, Stanley and Barnes; about noon Gist's brigade goes in where Helm did and Colquitt falls within thirty minutes, and Walthall attacks on its left and is repulsed.", [-200, 1700], 3200, 30, "about 10 AM"),
    (B("10:45"), "The order to Wood", "Rosecrans is stripping his right for Thomas: at 10:10 McCook to withdraw the right, at 10:30 Sheridan to Thomas, at 10:45 Van Cleve. Brannan, asked for, stays, but a staff officer tells Rosecrans he has gone. Major Frank Bond writes to Wood about 10:45: 'The general commanding directs that you close up on Reynolds as fast as possible, and support him.' Wood has it about eleven. Brannan stands between him and Reynolds, so Wood pulls his division out of the line and marches north behind Brannan, Barnes and Harker first, Buell last.", [-750, 600], 2600, 20, "10:45 AM"),
    (B("11:10"), "Longstreet's column", "Stewart, on Bragg's direct order, attacked into the Poe field about eleven, Wood's brigade of Cleburne's with him; his left briefly crossed the road before he was thrown back, Brown wounded. At ten minutes past eleven Longstreet's column steps off, three divisions and eight brigades five lines deep, some 10,000 to 11,000 men. Bushrod Johnson's division goes 600 yards through the woods, over the LaFayette Road past the Brotherton cabin and into the gap. McNair meets Connell's fire and pushes through; Fulton and Sugg rout Buell as he files out; Connell's brigade breaks, and Church's battery loses its guns. Benning, in the second line, veers north onto Brannan's flank and stalls at the south end of the Poe field for the day.", [-650, 250], 2400, 20, "11:10 AM"),
    (B("11:30"), "Hindman, Lytle and Wilder", "Hindman advances on Johnson's left about 11:20. Deas and Anderson strike Carlin and Martin as Davis moves to fill Wood's place, and both brigades break. Laiboldt, sent in at half past eleven in column across the south Dyer field, is broken. Lytle, come from Widow Glenn's, makes a stand on the hill at the south-west of the Dyer field and is killed; Walworth is driven from the woods to the south. Manigault's three left regiments, crossing the Widow Glenn field, are struck by Wilder and the 39th Indiana and driven back across the road, and Trigg does not come up on Manigault's left.", [-1200, -500], 2600, 20, "11:30 AM"),
    (B("12:15"), "The Dyer field", "Johnson's line was on the ridge west of the Dyer field a few minutes before noon. Sugg's, Perry's and Robertson's brigades wheel north up the field and take the Union guns on its west side, fifteen of the twenty-six cannon on the ridge. Van Cleve's two brigades, marching for Thomas, are run over: Dick's is overwhelmed and Samuel Beatty's forced back. Rosecrans is swept off his knoll and rides by the Dry Valley road for McFarland's Gap and Chattanooga, McCook and Crittenden after him, and Davis's and Sheridan's men go west over the ridge. Harker, halted as he left the Dyer field, forms across its north end and counter-attacks about half past twelve, and Law's and Johnson's men break back over the field. Hood, riding to rally them, is shot in the right thigh.", [-1350, 600], 2400, 30, "about 12:15 PM"),
    (B("13:00"), "Kershaw against Snodgrass Hill", "Kershaw, called forward about eleven, came up through the gap and charges across the 800 yards of the Dyer field, and Harker falls back over the spur to Snodgrass Hill about one. Horseshoe Ridge has filled since noon: Brannan swung his right back half a mile to it with what is left of Connell's and Croxton's brigades, Harker stands in two lines in the Snodgrass yard with part of Buell's, and Stanley's brigade, Samuel Beatty's men and the 21st Ohio with its Colt rifles extend the line west over the hills. Kershaw's brigade goes three times up the slope from the ravine, falls back 250 yards and stays pinned. Humphreys finds the hill entrenched and is let off. Negley gathers some fifty guns behind the hill and takes them off toward McFarland's Gap about half past one.", [-1450, 1200], 2200, 60, "1 PM"),
    (B("13:55"), "Steedman on the ridge", "Granger heard the guns at McAfee's Church at half past ten and marched about eleven with Steedman's two brigades, down the LaFayette Road under Forrest's guns for two miles, then west of it past the Cloud house. He reports to Thomas between one and three by the reports, about two by the handbook's reckoning, and brings 95,000 rounds. Bushrod Johnson, from the ridge near Vittetoe's, attacks the west end of the ridge a few minutes before two, Sugg on the right, Fulton on the left, McNair behind. Fulton gains the crest and is turning Brannan's flank when Steedman's brigades, Whitaker on the left and Mitchell on the right, come over the top and throw him back in twenty minutes. Steedman holds Hill 3 and the spur west of it until sunset.", [-1950, 1250], 2000, 20, "about 2 PM"),
    (B("15:00"), "Bragg refuses Longstreet", "A lull on the left wing; about two Longstreet and Buckner had lunch. Bragg calls Longstreet to him and refuses him troops from Polk's wing, and Longstreet is back about three and orders Preston up. Van Derveer left the Kelly field on hearing the firing about two and went in between Brannan and Steedman at half past; Hazen comes over from Palmer about three to Harker's support. Anderson's brigade comes up on Kershaw's left about three and attacks; Deas and Manigault swing right onto Johnson's left at half past three, and all go in again a little after four and fail. Garfield reaches Thomas from Rossville about four with Rosecrans's leave to fall back.", [-1750, 800], 3000, 60, "3 PM"),
    (B("16:30"), "Gracie and Kelly", "Preston's division, ordered forward from near the Brotherton cabin about four, assaults about half past: Gracie on the right against Hill 1 and Harker's, Hazen's and Stanley's brigades, John Kelly on the left between Hills 2 and 3 against Van Derveer and Whitaker. Gracie gets a hold on the crest and loses 725 of his 2,003 men in an hour and a half. Trigg follows.", [-1550, 1200], 1800, 30, "4:30 PM"),
    (B("17:00"), "Thomas withdraws", "Polk ordered a general advance at half past three, and the right wing goes in between four and five. Thomas orders the withdrawal from the Kelly field: Grose has the order at a quarter to five, Palmer about five, Cruft at 5:12, and Thomas's report sends it at half past five. Reynolds goes first, north up the LaFayette Road, and Thomas points at Liddell's men across it: 'There, they are; clear them out.' Turchin charges, Edward King's brigade behind him, and takes over 200 prisoners. Palmer, Johnson and Baird follow across the Kelly field and the road under fire and west through the woods to the McFarland's Gap road, and Baird loses many prisoners. Lucius Polk's brigade takes the first line of works and reaches the road a little before dark; Gibson halts about 70 yards west of it. The right of the army is gone; Thomas has held his part of the line all day and now brings it off.", [-450, 1950], 2800, 30, "about 5 PM"),
    (B("18:15"), "Trigg in the dusk", "The sun set at six. Steedman, out of ammunition, withdraws, and Mitchell is ordered to Rossville at half past six; the 22nd Michigan and 89th Ohio stay on the hill. Trigg, held back until half past two, comes round John Kelly's left up a ravine to the top of the hill in the dusk and takes them, and the 21st Ohio, left to hold with 'cold steel', gives up about seven. The 35th Ohio fires the last volley after dark. Thomas's order to Wood and Van Derveer to withdraw reaches them about seven. 'It was moonlight when the last fire ceased.'", [-1800, 1350], 2000, 60, "after sunset"),
    (B("19:30"), "The road to Rossville", "The firing stops between half past seven and eight by Hindman's watch, at seven by Boynton's. Wood, Brannan and Steedman march north-west to the McFarland's Gap road and Rossville; Palmer is there at 8:40, Wood about ten and Brannan about midnight. Bushrod Johnson draws back 250 yards on the ridge near eight. The Army of Tennessee sleeps where it fought, and Liddell's scouts find the Union army gone at ten.", [-2200, 2500], 4500, 120, "7:30 PM"),
    (B("21:00"), "The field is Bragg's", "The Union army has lost 16,170 men: 1,657 killed, 9,756 wounded and 4,757 missing. The Confederate army has lost 18,454: 2,312 killed, 14,674 wounded and 1,468 missing. Lytle, Heg, Baldwin and Edward King are killed or mortally wounded on the Union side, and Helm, Deshler, Preston Smith and Colquitt on the Confederate; ten Confederate generals are killed or wounded, Hood losing his leg. Bragg claims over 8,000 prisoners and 51 guns; Rosecrans reports 36 lost. The siege of Chattanooga follows.", [-300, 300], 8500, 60, "9 PM"),
]
# Each chapter as the narrator speaks it (docs/specs/narration.md, Period scripts): a spoken documentary story in the
# grave, unhurried voice of a Civil War veteran speaking from memory, grounded in the battle's record without reciting
# every brigade roster or footnote from `text`.
# Chapters whose line waits for the line before to end, so it is not cut off (docs/specs/narration.md, The line and
# its chapter). Their title and caption wait with it; the map does not.
JOINED = set()
# Chapters whose script is cut to fit its time on screen. It may leave facts out, never add one.
BRIEF = {"The night", "Fog and frost"}

NARRATION = {
    "The armies in the woods": "Bragg had brought his army over Chickamauga Creek to force the Union army to battle. In the night, Thomas marched his corps north to the Kelly farm, to stand first in the way. The field was forest with farms cut into it, and no one in it could see far.",
    "Jay's Mill": "At dawn, Thomas heard that one Confederate brigade was cut off west of the creek, and sent Brannan's division east to take it. About half past seven, Croxton's brigade met Davidson's dismounted troopers in the woods west of Jay's Mill. The fight that followed spread brigade by brigade through the trees.",
    "Baird goes in": "About nine, Walker sent an infantry brigade onto Croxton's flank, and Croxton gave ground. Baird's division came out of the Kelly field and drove it back.",
    "Liddell breaks Baird": "Then Liddell's division came north through the Winfrey field and broke Baird's brigades one after another; two of them ran back over the LaFayette Road. Van Derveer and Connell stopped Liddell, Croxton came back on his flank, and Liddell went back the way he had come.",
    "The Winfrey and Brock fields": "About one, Cheatham's division came in on Walker's left and attacked to the north-west. Johnson's division went in beside Baird, and Palmer's came in from the south, then Van Cleve's. Each side was bringing up division after division, and putting each in where the firing was.",
    "The Brotherton Road and Viniard's": "Johnson drove Maney back and retook the Winfrey field. Stewart's division attacked west along the Brotherton Road; Clayton's brigade went first, and lost nearly four hundred men in about an hour. To the south, Davis's division went east over the LaFayette Road near Viniard's, and met Bushrod Johnson's division.",
    "Bushrod Johnson crosses the road": "About three, Bushrod Johnson attacked west. Gregg drove Heg back across the LaFayette Road and was badly wounded. Two of McNair's regiments pushed into the Glenn field, and were thrown back by Wilder's fire from the flank.",
    "Bate breaks Van Cleve": "About half past three, Bate broke Van Cleve's line, and Stewart's men got two or three hundred yards beyond the road, into the Dyer field. At twenty-five past four, Garfield wrote of a gap in the line. At Viniard's, Robertson's Texans and Benning's Georgians drove the Union brigades out of the field to a ditch, where Wilder's Spencers and Lilly's canister stopped them.",
    "The gap is closed": "Brannan and Reynolds closed on Stewart's flanks, and Stewart went back east of the road. At Viniard's, Union counter-attacks went in several times, and Heg was mortally wounded. By sunset the gap was closed.",
    "Cleburne at sunset": "After sunset, Cleburne's division attacked west under a half moon, and struck Johnson and Baird round the Winfrey field. In the dark, two of Baird's brigades fired into each other. Preston Smith rode into a Union line and was shot. The fight closed between nine and ten, and the Union divisions went back to the Kelly field.",
    "The night": "That night, Longstreet reached Bragg. From three until daylight, Thomas's men built a breastwork of logs and rails round the Kelly field.",
    "Fog and frost": "Dawn came with a heavy frost, and fog. Bragg had ordered the attack for day dawn, but Hill did not read Polk's order until twenty-five past seven. Rosecrans, meanwhile, began shifting troops toward Thomas on the left.",
    "Breckinridge attacks": "At half past nine, Breckinridge attacked the north end of the Union line. Helm's brigade struck the breastworks and was raked, and Helm was mortally wounded. But Breckinridge's other two brigades went past the end of the works, broke the thin line at the McDonald house, reached the LaFayette Road, and wheeled south behind Thomas.",
    "Stovall in the Kelly field": "Van Derveer, called up from the reserve, came into the Kelly field, wheeled, and charged over a quarter of a mile into the woods, and the Confederates who had got round the flank were driven off. Cleburne attacked the works about ten; one of his brigades lost five hundred men in minutes crossing the open ground. One after another, the attacks on Thomas failed.",
    "The order to Wood": "To feed Thomas, Rosecrans was stripping his right. A staff officer told him that Brannan's division had gone from the line; it had not. So the order went to Wood: \"The general commanding directs that you close up on Reynolds as fast as possible, and support him.\" Brannan stood between them. To obey, Wood pulled his whole division out of the line and marched north behind Brannan.",
    "Longstreet's column": "At ten minutes past eleven, Longstreet's column stepped off: eight brigades five lines deep, some ten or eleven thousand men. Bushrod Johnson's division went six hundred yards through the woods, across the LaFayette Road by the Brotherton cabin, and straight into the gap Wood had just left. Wood's last brigade was routed as it filed out.",
    "Hindman, Lytle and Wilder": "On Johnson's left, Hindman's division struck the Union brigades moving to fill Wood's place, and broke them. Lytle made a stand on a hill at the edge of the Dyer field, and was killed. Only Wilder's brigade, striking from the south, drove part of Hindman's line back across the road.",
    "The Dyer field": "Johnson's brigades wheeled north up the Dyer field and took fifteen of the twenty-six Union guns on the ridge. Rosecrans was swept off his knoll and rode for Chattanooga, two of his corps commanders after him. Harker's brigade turned at the north end of the field and struck back. Hood, riding to rally his men, was shot in the right thigh.",
    "Kershaw against Snodgrass Hill": "Since noon, what was left of the Union right had been gathering on Horseshoe Ridge and Snodgrass Hill, Brannan swinging his line back half a mile to it. Kershaw charged across the Dyer field, went three times up the slope from the ravine, and stayed pinned below the crest.",
    "Steedman on the ridge": "Granger had heard the guns at McAfee's Church at half past ten, and marched toward them with Steedman's two brigades. About two, he reported to Thomas, and brought ninety-five thousand rounds. A few minutes before two, Bushrod Johnson attacked the west end of the ridge, and Fulton gained the crest and began to turn Brannan's flank. Steedman's brigades came over the top and threw him back in twenty minutes.",
    "Bragg refuses Longstreet": "Bragg called Longstreet to him, and refused him troops from Polk's wing. All afternoon, Longstreet's brigades went up the ridge again, and failed. About four, Garfield reached Thomas with Rosecrans's leave to fall back.",
    "Gracie and Kelly": "About half past four, Preston's fresh division assaulted the ridge. Gracie's brigade got a hold on the crest, and lost seven hundred and twenty-five of its two thousand and three men in an hour and a half.",
    "Thomas withdraws": "About five, Thomas began to bring his part of the army off. Reynolds went first, north up the LaFayette Road. Thomas pointed at Liddell's men across it: \"There, they are; clear them out.\" Turchin charged and took over two hundred prisoners. The other divisions followed across the Kelly field under fire, and west through the woods toward McFarland's Gap. The right of the army was gone. Thomas had held his part of the line all day, and now he brought it off.",
    "Trigg in the dusk": "The sun set at six. Steedman, out of ammunition, drew off, and three regiments were left on the hill. In the dusk, Trigg came up a ravine to the top and took them. The Twenty-first Ohio, left to hold with \"cold steel,\" gave up about seven. \"It was moonlight when the last fire ceased.\"",
    "The road to Rossville": "Thomas's divisions marched north-west by McFarland's Gap to Rossville, the last of them about midnight. The Army of Tennessee slept where it fought, and at ten its scouts found the Union army gone.",
    "The field is Bragg's": "The field was Bragg's. The siege of Chattanooga followed.",
}
assert set(NARRATION) == {c[1] for c in CHAPTERS}, "every chapter has a narration script, and no script lacks a chapter"
# Cues (ADR-0038): words of a chapter's line tied to the moment of the action they name, a sound, or both, in the order
# they are spoken. `at` is the words, and the cue's moment is the first of them. `t` is the time of the action, a key of
# `unit` above: while the line is read, the clock follows the voice to it. `sound` says what is heard, and `take` is the
# library take that stands in for it until Dave auditions it. A sound with no take is on the search list.
# Hours moved to the narrator's order, all reconstructed (sources, "What is reconstructed": positions between the
# recorded times are inferred). The 19th: Croxton's contact 07:33, Van Derveer off 07:31, Croxton's give 09:21, Baird
# out 09:22, Liddell's attack 11:30-11:58, Cheatham in 13:04, Johnson 13:10, Van Cleve off 12:21, Clayton 14:05, Davis
# over the road 14:14, Gregg 15:02, McNair 15:12-15:20, Bate 15:30, Clayton in the Dyer field 15:45, Robertson at the
# ditch 15:56, the Viniard counter-attacks 16:45, Cleburne 18:04-18:25. The 20th: Beatty off 06:45, Breckinridge's
# brigades 09:37-09:57, Van Derveer 10:11-10:20, Buell's rout 11:28, Carlin's 11:36, Manigault's 11:44, the wheel up the
# Dyer field 12:16, Harker 12:28, Kershaw 13:08, Anderson 15:09, Gracie 16:32, Turchin off 17:02, Grose off 17:18,
# Steedman off 18:17, Trigg 18:28, the 21st Ohio 18:55; "Steedman on the ridge" opens at 13:55 for the attack "a few
# minutes before two".
def cue(at_, t=None, unit=None, state=None, sound=None, take=None):
    c = dict(at=at_, t=fmt(sec(t)) if t else None, unit=unit, state=state, sound=sound, take=None if not take else take if take.endswith(".m4a") else (take if "/" in take else "percussion/" + take) + ".m4a")
    return {k: v for k, v in c.items() if v is not None}
CUES = {
    "Jay's Mill": [cue("sent Brannan's division east", A("07:31"), "vanderveer", "column"),
                   cue("met Davidson's dismounted troopers", A("07:33:15"), "croxton", "firing", sound="rifles and carbines scattered through the woods", take="scatter-3")],
    "Baird goes in": [cue("onto Croxton's flank", A("09:20"), "wilson", "firing", sound="Wilson's brigade firing into Croxton's flank", take="common/volley-5.m4a"),
                      cue("Croxton gave ground", A("09:21"), "croxton", "retreat"), cue("Baird's division came out", A("09:22"), "scribner", "column"),
                      cue("drove it back", A("09:39"), "wilson", "retreat")],
    "Liddell breaks Baird": [cue("broke Baird's brigades", A("11:37"), "scribner", "rout"), cue("ran back over the LaFayette Road", A("11:44"), "starkweather", "rout"),
                             cue("stopped Liddell", A("11:52"), "vanderveer", "firing", sound="two brigades firing into Walthall's line", take="common/volley-7"),
                             cue("Croxton came back on his flank", A("11:54"), "croxton", "charge"), cue("Liddell went back the way", A("11:58"), "govan", "retreat")],
    "The Winfrey and Brock fields": [cue("attacked to the north-west", A("13:04"), "jackson", "charge", sound="Cheatham's brigades opening fire as they go in", take="common/volley-4"),
                                     cue("went in beside Baird", A("13:10"), "baldwin", "firing"), cue("then Van Cleve's", A("13:16:18"), "sbeatty", "line"),
                                     cue("where the firing was", sound="firing near and far through the woods", take="common/volley-1")],
    "The Brotherton Road and Viniard's": [cue("attacked west along", A("14:05"), "clayton", "charge"), cue("went east over the LaFayette Road", A("14:18"), "heg", "column"),
                                          cue("met Bushrod Johnson's division", A("14:24"), "heg", "firing", sound="Heg's and Gregg's brigades firing at close range", take="common/volley-7")],
    "Bushrod Johnson crosses the road": [cue("Bushrod Johnson attacked west", A("15:02"), "gregg", "charge"),
                                         cue("Gregg drove Heg back", A("15:06"), "heg", "retreat", sound="Gregg's brigade firing as it drives Heg", take="common/volley-5"),
                                         cue("pushed into the Glenn field", A("15:17"), "mcnair", "charge"), cue("were thrown back", A("15:20"), "mcnair", "rout"),
                                         cue("Wilder's fire from the flank", A("15:20:30"), "wilder", "firing", sound="Spencer repeating rifles in rapid fire", take="scatter-4")],
    "Bate breaks Van Cleve": [cue("Bate broke Van Cleve's line", A("15:33"), "sbeatty", "rout", sound="Bate's volley into Van Cleve's line", take="common/volley-4"),
                              cue("into the Dyer field", A("15:45"), "clayton", "firing"), cue("drove the Union brigades", A("15:50"), "carlin", "rout"),
                              cue("Wilder's Spencers", A("15:56"), "wilder", "firing", sound="Spencer repeating rifles in rapid fire", take="scatter-3"),
                              cue("Lilly's canister", A("15:56:30"), "wilder", "firing", sound="Lilly's guns firing canister", take="gun-4"),
                              cue("stopped them", A("15:57"), "robertson", "firing")],
    "The gap is closed": [cue("closed on Stewart's flanks", A("16:31"), "vanderveer", "charge"), cue("went back east of the road", A("16:40"), "clayton", "retreat"),
                          cue("counter-attacks went in", A("16:45"), "carlin", "charge", sound="musketry as the counter-attacks go in", take="common/volley-4")],
    "Cleburne at sunset": [cue("attacked west under a half moon", A("18:04"), "lpolk", "charge"),
                           cue("struck Johnson and Baird", A("18:25"), "lpolk", "firing", sound="Cleburne's line firing in the dusk", take="common/volley-7"),
                           cue("fired into each other", A("18:35"), "starkweather", "firing", sound="two brigades firing into each other in the dark", take="common/volley-5"),
                           cue("was shot", unit="psmith", sound="a single shot in the dark", take="scatter-1"),
                           cue("went back to the Kelly field", A("19:45"), "baldwin", "column")],
    "Fog and frost": [cue("began shifting troops", B("06:45"), "jbeatty", "column")],
    "Breckinridge attacks": [cue("Breckinridge attacked the north end", B("09:31"), "helm", "charge"), cue("struck the breastworks", B("09:37"), "helm", "firing"),
                             cue("was raked", B("09:38"), "king", "firing", sound="the regulars' volleys from behind the breastworks", take="common/volley-7"),
                             cue("broke the thin line", B("09:50"), "jbeatty", "rout", sound="musketry at the McDonald house", take="common/volley-4"),
                             cue("reached the LaFayette Road", B("09:54"), "adams", "firing"), cue("wheeled south", B("09:57"), "stovall", "charge")],
    "Stovall in the Kelly field": [cue("came into the Kelly field", B("10:11:01"), "vanderveer", "line"), cue("charged over a quarter", B("10:12"), "vanderveer", "charge"),
                                   cue("were driven off", B("10:19"), "stovall", "retreat", sound="Van Derveer's volleys in the woods", take="common/volley-7"),
                                   cue("Cleburne attacked the works", B("10:20"), "swood", "firing", sound="rifles and cannon along the works", take="common/volley-1"),
                                   cue("attacks on Thomas failed", B("10:30"), "swood", "retreat")],
    "The order to Wood": [cue("pulled his whole division", B("11:00"), "barnes", "column"), cue("marched north behind Brannan", B("11:02"), "harker", "column")],
    "Longstreet's column": [cue("stepped off", B("11:10"), "mcnair", "charge"), cue("across the LaFayette Road", B("11:23"), "fulton", "charge"),
                            cue("straight into the gap", B("11:25"), "fulton", "charge"),
                            cue("was routed", B("11:28"), "buell", "rout", sound="volleys into Buell's column as it files out", take="common/volley-5")],
    "Hindman, Lytle and Wilder": [cue("struck the Union brigades", B("11:32"), "carlin", "firing", sound="Hindman's brigades firing as they strike", take="common/volley-4"),
                                  cue("broke them", B("11:36"), "carlin", "rout"), cue("made a stand", B("11:37:05"), "lytle", "firing"),
                                  cue("striking from the south", B("11:43"), "wilder", "firing", sound="Spencer repeating rifles in rapid fire", take="scatter-4"),
                                  cue("drove part of Hindman's line back", B("11:44:30"), "manigault", "rout")],
    "The Dyer field": [cue("wheeled north up the Dyer field", B("12:16"), "gregg", "charge"),
                       cue("took fifteen", B("12:20"), "vc_art", "rout", sound="the Union guns' last rounds before they are taken", take="gun-5"),
                       cue("turned at the north end", B("12:28"), "harker", "charge"),
                       cue("struck back", B("12:32"), "harker", "firing", sound="Harker's volley into Law's and Johnson's men", take="common/volley-4"),
                       cue("was shot", unit="sheffield", sound="a single shot", take="scatter-1")],
    "Kershaw against Snodgrass Hill": [cue("Kershaw charged across", B("13:08"), "kershaw", "charge"),
                                       cue("went three times up the slope", B("13:16"), "kershaw", "charge", sound="volleys from the crest down the slope", take="common/volley-7"),
                                       cue("pinned below the crest", B("13:30"), "kershaw", "firing")],
    "Steedman on the ridge": [cue("heard the guns", sound="the battle's guns heard from miles off", take="heavy-3"),
                              cue("attacked the west end", B("13:57"), "fulton", "charge"),
                              cue("Fulton gained the crest", B("14:00"), "fulton", "firing", sound="musketry on the crest", take="common/volley-5"),
                              cue("came over the top", B("14:05"), "whitaker", "charge", sound="Steedman's brigades firing as they come over the top", take="common/volley-4")],
    "Bragg refuses Longstreet": [cue("went up the ridge again", B("15:09"), "anderson", "charge", sound="rifles and cannon on the ridge", take="common/volley-1"),
                                 cue("and failed", B("15:15"), "anderson", "retreat")],
    "Gracie and Kelly": [cue("assaulted the ridge", B("16:32"), "gracie", "charge"),
                         cue("got a hold on the crest", B("16:37"), "gracie", "firing", sound="Gracie's brigade firing on the crest", take="common/volley-4")],
    "Thomas withdraws": [cue("Reynolds went first", B("17:02"), "turchin", "column"),
                         cue("Turchin charged", B("17:17"), "turchin", "charge", sound="Turchin's brigade firing as it charges", take="common/volley-7"),
                         cue("followed across the Kelly field", B("17:18"), "grose", "column"),
                         cue("under fire", unit="grose", sound="scattered fire on the columns crossing the field", take="scatter-3")],
    "Trigg in the dusk": [cue("drew off", B("18:17"), "whitaker", "column"), cue("Trigg came up a ravine", B("18:28"), "trigg", "charge"),
                          cue("took them", B("18:36"), "trigg", "firing", sound="Trigg's volley on the hilltop", take="common/volley-5"),
                          cue("gave up about seven", B("18:55"), "sirwell", "line"),
                          cue("the last fire ceased", sound="the last scattered shots", take="scatter-2")],
}
assert set(CUES) <= set(NARRATION), set(CUES) - set(NARRATION)
events = [dict(t=t, title=a, text=b, narration=NARRATION[a], **({"joined": True} if a in JOINED else {}), **({"brief": True} if a in BRIEF else {}),
               at=at_, view=v, speed=s, **({"when": w} if w else {}), **({"cues": CUES[a]} if a in CUES else {})) for t, a, b, at_, v, s, w in CHAPTERS]
for e in events:  # without `when` the card speaks the nearest hour (app.js chapterWhen), so it must be near the frame's clock
    s = sec(e["t"]) % 86400; hh = [n % 12 or 12 for n in (int(s // 3600), int(s // 3600) + 1)]; num = re.search(r"\d+", e.get("when", ""))
    assert not num or int(num[0]) in hh, (e["t"], e["when"], "the card's hour is not the frame's")
    assert "when" in e or abs(s - math.floor(s / 3600 + 0.5) * 3600) <= 15 * 60, (e["t"], e["title"], "give it a when")
    assert e["speed"] in (1, 2, 5, 10, 20, 30, 60, 120, 300, 600, 1800, 3600, 7200), (e["title"], e["speed"], "not a speed the menu offers (sim.js SPEEDS)")
    assert on_map(e["at"]), (e["title"], "a chapter framed off the map")

battle = dict(
    id="chickamauga", name="Chickamauga", date="1863-09-19", dateText="19 to 20 September 1863", place="West Chickamauga Creek",
    origin=dict(lat=LAT0, lon=LON0), extent=2 * EDGE, start=START, end=END, sunrise="05:45", sunset="18:01", speed=60, lapse=7200, menPerDot=20,
    terrainExaggeration=2, contourInterval=3, smoke=1.2, trees=dict(density=0.0004), fields=FIELDS, wind=dict(x=0.4, y=0.2), view=dict(x=-300, y=300, width=8500),
    # Bachelder's convention, Union blue and Confederate red
    sides=dict(union=dict(name="Union (Rosecrans)", color="#2c4f96", light="#6f8fca", dark="#16294f"),
               confederate=dict(name="Confederate (Bragg)", color="#b23a2e", light="#d77a6c", dark="#5c1a14")),
    # The handbook's appendix D: smoke from the burning woods on the 19th, and "a heavy fog" on the 20th, gone by midmorning
    tints=[dict(color="rgba(170,170,166,0.18)", **{"from": A("12:00"), "until": A("18:30")}),
           dict(color="rgba(214,216,218,0.42)", **{"from": B("05:15"), "until": B("09:30")})],
    features=features, units=units, events=events,
    outcome={"result": "Confederate victory: Longstreet breaks the Union right, Thomas holds Horseshoe Ridge until dark, and the Union army withdraws to Rossville", "losses": [
        ["union", "16,170 by the revised return: 1,657 killed, 9,756 wounded, 4,757 missing; 15,851 in Rosecrans's first return. Lytle killed, and Heg, Baldwin and Edward King, colonels commanding brigades; Starkweather, Bradley, Croxton and Stanley wounded. Rosecrans reported 36 guns lost."],
        ["confederate", "18,454: 2,312 killed, 14,674 wounded, 1,468 missing. Helm, Deshler and Preston Smith killed or mortally wounded, and Colquitt; Hood, who lost his leg, Gregg, McNair, Brown and Adams, captured, among the wounded. Bragg claimed over 8,000 prisoners and 51 guns."]],
        "note": "About 62,000 Union and 67,300 Confederate troops by the staff ride handbook's count, Longstreet's men included. Croxton's brigade lost 938, King's regulars 839 of 1,513, Gracie's 725 of 2,003 in an hour and a half, and Whitaker's 1,326 of 2,677."},
    sources=[
        "<i>The War of the Rebellion: Official Records of the Union and Confederate Armies</i>, Series I, vol. 30, parts 1 and 2 (Washington, 1890), read in the Internet Archive's text: the reports of Rosecrans, Thomas, Baird, Brannan, Reynolds, Wood, Palmer, Van Cleve, Granger, Sheridan, Davis and their brigade commanders; of Bragg, Polk, Hill, Cleburne, Breckinridge, Walker, Liddell, Longstreet, Hindman, Stewart, Preston, Bushrod Johnson, Kershaw and theirs; the strengths, the clock times and the casualty returns.",
        "William Glenn Robertson, Edward P. Shanahan, John I. Boxberger and George E. Knapp, <i>Staff Ride Handbook for the Battle of Chickamauga, 18-20 September 1863</i> (Combat Studies Institute, 1992): the stands of both days with their times, the armies' strengths, the guns, the weather and the moon. Where the reports' clocks differ, the replay keeps the handbook's.",
        "Edward P. Shanahan, <i>Chickamauga Staff Ride Briefing Book</i> (Office of Army Reserve History, 1993, printing of 2003): the narrative of both days and the casualty table.",
        "Wikipedia, 'Battle of Chickamauga' and its Union and Confederate orders of battle (read 28 November 2026), which follow the <i>Official Records</i> and Cozzens, Woodworth, Robertson and Tucker; American Battlefield Trust, 'Chickamauga', for the armies' strengths and losses. Cozzens, Powell's <i>Maps of Chickamauga</i>, the park commission's atlas of 1901 and the War Department tablets on the field were not consulted.",
        "Terrain: USGS 3DEP elevation at 10 m, sampled to 22.5 m. Houses, bridges, the mills, the road junctions and the line of West Chickamauga Creek from OpenStreetMap (ODbL); the creek is traced along the DEM's trench through those points. Fort Oglethorpe, the park's tour roads and the modern subdivisions are not drawn. Sunrise and sunset from the NOAA solar formulae, local mean time.",
        "What is reconstructed: the fields are boxes from the road junctions and the reports' words, within about 150 m, in a forest that covered the rest of the field; positions between the recorded times are inferred, as are the routes through the woods. Fourteen Union and thirteen Confederate brigade strengths are estimates within about 15 per cent, from the division totals; each division's batteries are drawn as one unit, a gun for a battery. Thedford's and Dalton's Fords, the Alexander and Poe houses and both commanders' headquarters are placed from words. Brannan's line on the 20th is put on Poe Road, west of the LaFayette Road. Horseshoe Ridge's three hills are the DEM's crests, numbered east to west. Williams's guns are placed at the south end of the Poe field, firing into the Kelly field salient. Brigade losses are spread across each day's fights.",
    ],
)
json.dump(battle, open(HERE + "battle.json", "w"), indent=1)
print(len(units), "units,", len(events), "events,", len(features), "features,", len(FIELDS), "fields,",
      sum(u["strength"] for u in units if u["side"] == "union"), "Union,", sum(u["strength"] for u in units if u["side"] == "confederate"), "Confederate")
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
