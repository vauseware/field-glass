# Builds battles/chancellorsville/battle.json. Run from the repo root: python3 battles/chancellorsville/make.py
# Local metres from 38.2940N 77.6615W (x east, y north). The 10 km square holds 2 and 3 May 1863: the whole of Jackson's
# march from Aldrich's round the south of the Union army to the Turnpike, the XI Corps' line from von Gilsa's angle to
# Dowdall's Tavern, Hazel Grove, Fairview, the Chancellorsville crossroads, Lee's line east of it on the Plank Road and the
# Turnpike, and Hooker's last line from Hunting Run round Chandler's to the Mineral Spring Road. The fight of 1 May east of
# the McGee house, Wilderness Tavern, Todd's Tavern, the fords and Fredericksburg are outside it.
# Every fact comes from the research note on issue #207 (docs/plans/research/chancellorsville-research.md, not committed).
# The anchors are the note's table 1.2, kept in latitude and longitude and converted once. The roads, the railroad bed,
# the streams and the works are the note's points, OpenStreetMap vertices it turned into metres from this origin (within
# about 5 m of this file's conversion), or places it read off the American Battlefield Trust maps or derived from the
# reports' words, within 100 to 400 m. Unit places are the note's, in local metres. The fields are the note's boxes. The
# five ponds in the frame are modern; with `water` unset the page draws them as ground, as the note asks.
import json, math, re, datetime as dt
HERE = "battles/chancellorsville/"
LAT0, LON0 = 38.2940, -77.6615
KX, KY = 111320 * math.cos(math.radians(LAT0)), 111320  # tools/fetch_terrain.py's metres per degree
def M(lat, lon): return (round((lon - LON0) * KX), round((lat - LAT0) * KY))
EDGE = 5000

# ---- terrain ----
T = json.load(open(HERE + "terrain.json"))
COLS, SP = T["cols"], T["spacing"]; HALF = COLS * SP / 2
assert min(T["z"]) > 0.1, min(T["z"])  # the page draws exactly 0 as missing data; this ground is 28 to 137 m
def z(x, y):
    r, c = int((HALF - y) / SP), int((x + HALF) / SP)
    return T["z"][r * COLS + c] if 0 <= c < COLS and 0 <= r < COLS else -1
def on_map(p, m=0): return max(abs(p[0]), abs(p[1])) <= EDGE - m
def on_land(p): return on_map(p) and z(*p) > 0.1

# ---- geography: places (the note's table 1.2) ----
PLACES = {
    'crossroads': (38.30828, -77.63422),  # the Turnpike, the Ely's Ford Road and the Plank Road meet
    'chancellor': (38.30884, -77.63480),  # the Chancellor house, about here (±80 m)
    'fairview': (38.30722, -77.64309),    # Fairview
    'hazel': (38.30366, -77.65145),       # Hazel Grove
    'furnace': (38.28868, -77.64821),     # Catharine Furnace ruins
    'wellford': (38.28456, -77.64832),    # the Wellford house, about here (±300 m)
    'cut': (38.28150, -77.64626),         # the Furnace Road crosses the unfinished railroad
    'chandler': (38.31720, -77.63737),    # the Bullock house site, Chandler's
    'decker': (38.29485, -77.62494),      # the Plank Road meets the Furnace Road
    'aldrich': (38.28573, -77.61532),     # the Plank Road meets the Catharpin Road (±100 m)
    'mclaws': (38.29831, -77.61821),      # the park's McLaws's Line node
    'mcgee': (38.30133, -77.61288),       # the A. McGee house, about here (±100 m)
    'slocum': (38.30381, -77.63951),      # the park's Slocum's Line node
    'monument': (38.31074, -77.64991),    # the Jackson monument
    'logworks': (38.31086, -77.65291),    # Slocum's log works cross the road, about here (±150 m)
    'ny154': (38.30991, -77.66625),       # the 154th New York monument, on the Buschbeck line
    'dowdall': (38.31019, -77.66677),     # Dowdall's Tavern, about here (±120 m)
    'church': (38.31170, -77.67064),      # Wilderness Church
    'fork': (38.31027, -77.67253),        # the Orange Plank Road leaves the Turnpike
    'hawkins': (38.31621, -77.67445),     # the Hawkins house, about here (±120 m)
    'talley': (38.31118, -77.68029),      # the Talley house, about here (±80 m)
    'angle': (38.31671, -77.68556),       # von Gilsa's angle, about here (±150 m)
    'burton': (38.30641, -77.68453),      # the Burton house, about here (±150 m)
    'firstline': (38.31887, -77.69095),   # Jackson's first line crosses the Turnpike, about here (±200 m)
    'luckett': (38.32008, -77.69817),     # Luckett's, about here (±300 m)
    'brock_pike': (38.32293, -77.70912),  # the Brock Road meets the Turnpike
    'brock_germanna': (38.31650, -77.70708),  # the Brock Road meets the Germanna Plank Road, about here (±200 m)
    'brock_plank': (38.30096, -77.70938), # the Brock Road meets the Orange Plank Road
    'woods_n': (38.28834, -77.69696),     # the woods road rejoins the Brock Road
    'woods_s': (38.26313, -77.67541),     # the woods road leaves the Brock Road
    'furnace_brock': (38.26713, -77.67449),  # the Furnace Road meets the Brock Road
}
P = {k: M(*v) for k, v in PLACES.items()}
P.update({'bullock': (896, 1867), 'hickman': (-2600, 1040), 'plank_alex': (-2616, 1039)})  # the note's metres
CROSS, FAIRVIEW, HAZEL, FURNACE, CHANDLER, DECKER, ALDRICH = P['crossroads'], P['fairview'], P['hazel'], P['furnace'], P['chandler'], P['decker'], P['aldrich']

# ---- geography: lines (the note's section 1.3, in metres from this origin) ----
TP = [(5000, 280), (4867, 352), (3102, 1299), CROSS, (2209, 1614), (721, 1873), (-542, 1775), P['fork'], (-1207, 1826), (-1624, 1946), (-2629, 2769), (-3795, 3118), P['brock_pike'], (-5000, 3360)]
PLW = [P['fork'], (-993, 1728), (-1566, 1381), (-2706, 1098), (-3161, 1071), (-3985, 914), P['brock_plank'], (-4634, 444), (-5000, 80)]
PLE = [CROSS, (2388, 1203), (2551, 767), DECKER, (3251, 35), ALDRICH, (4437, -1140), (4785, -1203), (5000, -1150)]
FURNACE_RD = [DECKER, (2805, 39), (2606, -245), (2097, -614), FURNACE]
FURNACE_S = [FURNACE, (1093, -893), (1215, -1217), (1378, -1451), (1377, -1628), (1187, -1863), (811, -2176), (633, -2579), (331, -2757), (163, -2991), (52, -3043), (-540, -2737), (-879, -2934), P['furnace_brock']]
WOODS_RD = [P['woods_s'], (-1571, -3398), (-2152, -2634), (-2275, -2448), (-2326, -2241), (-2458, -2098), (-2516, -1913), (-2486, -1822), (-2778, -1574), (-2647, -1359), (-2686, -1177), P['woods_n']]
BROCK = [(-625, -5000), (-613, -4453), (-792, -4066), (-1231, -3738), P['woods_s'], P['furnace_brock'], (-1150, -2857), (-1514, -2371), (-1664, -1701), (-1781, -1444), (-2302, -973), P['woods_n'], (-3174, -508), (-3496, -275), (-3599, -50), (-3874, 149), (-3964, 278), P['brock_plank'], (-4158, 961), (-4172, 1288), (-4092, 1543), (-4118, 2032), P['brock_germanna'], (-3967, 2594), P['brock_pike']]
ELYS = [CROSS, (2291, 2330), (2190, 2537), (1853, 2804), (1777, 2935), (1636, 3132), (1349, 3251), (1148, 3416), (1043, 3581), (799, 3733), (731, 3845), (694, 4116), (377, 4387), (-90, 5000)]
USFORD = [(1777, 2935), (1688, 3391), (1700, 3740), (1630, 3974), (1647, 4135), (1746, 4316), (2126, 4722), (2250, 5000)]
BULLOCK = [(2101, 2615), (1484, 2405), P['bullock']]
RIVER = [(2533, 1506), (3161, 1457), (3403, 1553), (3476, 1769), (3865, 2147), (4136, 2311), (4240, 2454), (4859, 2735), (5000, 2850)]
CATHARPIN = [ALDRICH, (3797, -977), (3529, -1294), (3419, -1713), (3307, -1904), (3327, -2413), (3114, -2948), (2597, -3474), (2192, -3783), (1864, -4167), (1381, -4465), (152, -4646), (-144, -4769), (-500, -5000)]
VISTA = [HAZEL, (616, 1134), (520, 1505), (584, 1708), (582, 1890)]  # the track from Hazel Grove to the Plank Road (±100 m)
SICKLES = [(1282, 755), (1259, 343), (1140, 93), FURNACE]  # the road from Hazel Grove to the furnace
MINERAL = [CHANDLER, (2842, 2915), (3213, 3326), (3683, 3621), (4105, 3867), (4600, 4200), (5000, 4500)]  # not in OSM (±200 m)
RAILROAD = [(5000, -1460), (4467, -1439), (2408, -1295), (-331, -1671), (-1372, -2129), (-1690, -2195), (-2007, -2151), (-2595, -1877), (-3801, -1291), (-4295, -1205), (-5000, -1400)]
CREEKS = {
    'scotts': [(-1830, 365), (-1349, 381), (-1137, -102), (-559, -27), (-125, 278), (357, 675), (644, 620), (1070, 284), (1212, 109), (1198, -185), (1345, -529), (1214, -767), (1211, -946), (1338, -1044), (1293, -1237), (1683, -1603), (1751, -1852), (2038, -1924), (2217, -2316), (2397, -2929), (2316, -3209), (2980, -3475), (3131, -3833), (3624, -3962), (3422, -4365), (3340, -5000)],
    'lewis': [(-3163, 1940), (-2310, 1718), (-1820, 1375), (-1471, 1371), (-1260, 1542), (-1020, 1376), (-683, 1284), (-292, 1090), (232, 948), (464, 659)],
    'hunting': [(-1211, 2184), (-806, 2245), (-693, 2645), (-373, 2864), (-109, 3170), (16, 3447), (108, 3797), (-14, 3997), (496, 4657), (700, 5000)],
    'little_hunting': [(1777, 2590), (1549, 2610), (1022, 2839), (920, 3289), (1010, 4261), (1119, 4371)],
    'lick': [(3779, -205), (4339, 57), (4802, 183), (5000, 230)],
    'ninemile': [(3204, 483), (3481, 866), (3474, 1139), (3753, 1367), (4073, 1479), (4313, 1786), (4658, 1880), (4932, 2262)],
    'brock_run': [(-2833, -1747), (-2208, -2275), (-1540, -2250), (-846, -2028), (-319, -1753), (271, -1534), (899, -1447), (1343, -1283)],
}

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
def edge(line, m=60, end=False):  # where a road leaves the map, `m` metres inside the edge (from its first or last end)
    line = line[::-1] if end else line
    for a, b in zip(line, line[1:]):
        if on_map(a, m) != on_map(b, m):
            lo, hi = (a, b) if on_map(a, m) else (b, a)
            for _ in range(30):
                mid = ((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2)
                lo, hi = (mid, hi) if on_map(mid, m) else (lo, mid)
            return (round(lo[0]), round(lo[1]))
    raise ValueError("the road stays on the map")
def label_on(a, b, off=0):  # a label at the middle of a-b, along it, `off` metres to its left
    ux, uy = (b[0] - a[0]) / math.dist(a, b), (b[1] - a[1]) / math.dist(a, b)
    rot = math.degrees(math.atan2(-uy, ux)); rot = rot - 180 if rot > 90 else rot + 180 if rot < -90 else rot
    return dict(at=[round((a[0] + b[0]) / 2 - off * uy), round((a[1] + b[1]) / 2 + off * ux)], rot=round(rot))
def quad(x0, y0, x1, y1): return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]

N_US, N_ELY, E_TP, W_TP, E_PLE, W_PLW = edge(USFORD, end=True), edge(ELYS, end=True), edge(TP), edge(TP, end=True), edge(PLE, end=True), edge(PLW, end=True)

# ---- woods and fields ----
# The whole frame was the Wilderness, second-growth forest and tangled undergrowth; the ten clearings are the note's
# boxes (table 1.4), ±150 m unless stated.
FIELDS = [
    quad(1450, 1050, 2900, 2100),    # the Chancellorsville and Fairview plain, ±200
    quad(1800, 2300, 2500, 2900),    # Chandler's
    quad(550, 750, 1150, 1300),      # Hazel Grove
    quad(-1400, 1500, -150, 2700),   # Dowdall's, the church and Hawkins's
    quad(-2150, 1750, -1400, 2300),  # Talley's
    quad(-2300, 1100, -1750, 1600),  # Burton's
    quad(-3300, 2700, -2700, 3050),  # Luckett's, ±300
    quad(900, -1200, 2300, -350),    # the furnace and Wellford's, ±300
    quad(3900, 550, 4500, 1100),     # McGee's
    quad(3800, -1150, 4300, -700),   # Aldrich's, ±300
]

# ---- times: 2 and 3 May 1863, local mean time ----
UTC = dt.timezone.utc
T0 = dt.datetime(1863, 5, 2, tzinfo=UTC)
def D(day, hm): return f"1863-05-{day:02d} {hm}"
def sec(t): return (dt.datetime.strptime(t, "%Y-%m-%d %H:%M:%S" if t.count(":") == 2 else "%Y-%m-%d %H:%M").replace(tzinfo=UTC) - T0).total_seconds()
def fmt(s): s = round(s); return (T0 + dt.timedelta(seconds=s)).strftime("%Y-%m-%d %H:%M" + (":%S" if s % 60 else ""))
def plus(t, mins): return fmt(sec(t) + mins * 60)
def A(hm): return D(2, hm)
def B(hm): return D(3, hm)
START, END = A("05:00"), B("13:00")

# ---- features ----
features = [
    dict(type="creek", name="Scott's Run", pts=CREEKS['scotts'], **label_on(CREEKS['scotts'][12], CREEKS['scotts'][14], 90)),
    dict(type="creek", name="Lewis Run", pts=CREEKS['lewis'], **label_on(CREEKS['lewis'][4], CREEKS['lewis'][6], -80)),
    dict(type="creek", name="Hunting Run", pts=CREEKS['hunting'], **label_on(CREEKS['hunting'][4], CREEKS['hunting'][6], 80)),
    dict(type="creek", pts=CREEKS['little_hunting']), dict(type="creek", pts=CREEKS['lick']), dict(type="creek", pts=CREEKS['ninemile']),
    dict(type="creek", pts=CREEKS['brock_run']),
    dict(type="trench", name="Unfinished railroad", pts=RAILROAD, **label_on(RAILROAD[2], RAILROAD[3], -110)),
    dict(type="road", name="Orange Turnpike", pts=TP, **label_on(TP[10], TP[11], 110)),
    dict(type="road", name="Orange Plank Road", pts=PLW, **label_on(PLW[3], PLW[4], -110)),
    dict(type="road", name="Orange Plank Road", pts=PLE, **label_on(PLE[3], PLE[5], 110)),
    dict(type="road", name="Furnace Road", pts=FURNACE_RD, **label_on(FURNACE_RD[2], FURNACE_RD[3], -100)),
    dict(type="road", pts=FURNACE_S),
    dict(type="road", name="Jackson's route", pts=WOODS_RD, **label_on(WOODS_RD[1], WOODS_RD[2], 110)),
    dict(type="road", name="Brock Road", pts=BROCK, **label_on(BROCK[13], BROCK[15], 110)),
    dict(type="road", name="Ely's Ford Road", pts=ELYS, **label_on(ELYS[8], ELYS[10], 110)),
    dict(type="road", pts=USFORD), dict(type="road", pts=BULLOCK), dict(type="road", pts=RIVER),
    dict(type="road", name="Catharpin Road", pts=CATHARPIN, **label_on(CATHARPIN[5], CATHARPIN[6], 110)),
    dict(type="road", pts=VISTA), dict(type="road", pts=SICKLES), dict(type="road", pts=MINERAL),
    # where the roads go
    dict(type="road", name="to United States Ford", pts=USFORD[-3:-1], **label_on(USFORD[-3], USFORD[-2], -110)),
    dict(type="road", name="to Fredericksburg", pts=TP[1:3], **label_on(TP[1], TP[2], 110)),
    dict(type="road", name="to Fredericksburg", pts=PLE[6:8], **label_on(PLE[6], PLE[7], -110)),
    dict(type="road", name="to Orange Court House", pts=PLW[6:8], **label_on(PLW[6], PLW[7], -110)),
    dict(type="road", name="to Todd's Tavern", pts=BROCK[1:3], **label_on(BROCK[1], BROCK[2], 110)),
    dict(name="to Wilderness Tavern", at=[-4560, 3480], rot=-10),
    dict(name="to Ely's Ford", at=[-40, 4700], rot=-52),
    # the works, as they were thrown up
    dict(type="works", pts=[(-400, 1790), (-963, 1820), (-1624, 1950), (-2000, 2280)]),  # the XI Corps' pits along the Turnpike
    dict(type="works", pts=[(-363, 2777), (-311, 2226), (-287, 1654)]),  # the Buschbeck line, a shallow shelter trench
    dict(type="works", pts=[(750, 2240), (750, 1920)]), dict(type="works", pts=[(750, 1830), (800, 1300)]),  # Slocum's log works, a gap at the road
    dict(type="works", pts=[(800, 1300), (1150, 1150), (1507, 788), (1919, 1091), (2260, 1169), (2500, 1150)]),  # the XII Corps line, facing south
    dict(type="works", pts=[(2650, 1150), (2850, 1350), (2900, 1950), (2800, 2400)]),  # Hancock's line, dug from 2:00 in the morning
    dict(type="works", pts=MINERAL[:5]),  # the V Corps line on the Mineral Spring Road
    dict(type="works", pts=[(2606, -245), (2805, 39), DECKER, (3577, 281), (3940, 573), (4243, 738), (4500, 1500)], **{"from": A("05:00")}),  # McLaws's and Anderson's works
    dict(type="works", pts=[(1300, 1900), (1380, 2450)], **{"from": A("21:00")}),  # Berry's log works
    dict(type="works", pts=[(1600, 1150), (1650, 1750)], **{"from": A("20:00")}),  # the gun pits at Fairview
    dict(type="works", pts=[(694, 4116), (1148, 3416), (1636, 3132), CHANDLER], **{"from": B("00:00")}),  # Hooker's last line
    # places
    dict(name="Chancellorsville", at=[CROSS[0] + 260, CROSS[1] - 170]),
    dict(name="Chancellor house", at=[P['chancellor'][0] - 40, P['chancellor'][1] + 60]),
    dict(name="Fairview house", at=[FAIRVIEW[0] + 60, FAIRVIEW[1] + 60]),
    dict(name="Hazel Grove", at=[HAZEL[0] + 20, HAZEL[1] - 190]),
    dict(name="Catharine Furnace", at=[FURNACE[0] + 330, FURNACE[1] + 40]),
    dict(name="Wellford house (about here)", at=list(P['wellford'])),
    dict(name="Chandler's house", at=[CHANDLER[0] + 120, CHANDLER[1] + 60]),
    dict(name="Dowdall's Tavern (about here)", at=[P['dowdall'][0] + 150, P['dowdall'][1] + 60]),
    dict(name="Wilderness Church", at=[P["church"][0] + 80, P["church"][1] + 150]),
    dict(name="Talley house (about here)", at=[P['talley'][0] - 60, P['talley'][1] + 60]),
    dict(name="Hawkins house (about here)", at=[P['hawkins'][0], P['hawkins'][1] + 60]),
    dict(name="Burton farm (about here)", at=[P['burton'][0], P['burton'][1] + 60]),
    dict(name="Luckett's (about here)", at=[P['luckett'][0], P['luckett'][1] + 160]),
    dict(name="Decker's", at=[DECKER[0] + 260, DECKER[1] - 120]),
    dict(name="Aldrich's", at=[ALDRICH[0] + 230, ALDRICH[1] + 120]),
    dict(name="McGee house (about here)", at=[P['mcgee'][0], P['mcgee'][1] + 60]),
    dict(name="Slocum's log works (about here)", at=[P['logworks'][0] - 60, P['logworks'][1] + 500]),
    dict(name="Mineral Spring Road (about here)", at=[3500, 3300], rot=-33),
]
for f in features:
    if "at" in f: assert on_land(f["at"]) and on_map(f["at"], 50), (f.get("name"), f["at"], "a label off the map or off the land")
# Labels on the screen are 15 px Old Standard; with the whole 10 km sheet across a 1440 px window, about 50 m a letter.
def label_box(f): w = len(f["name"]) * 27; return (f["at"][0] - w, f["at"][1] - 50, f["at"][0] + w, f["at"][1] + 50)
FLAT = [f for f in features if f.get("name") and "at" in f and "rot" not in f and f.get("type") != "smoke"]
CLASH = [(a["name"], b["name"]) for i, a in enumerate(FLAT) for b in FLAT[i + 1:]
         if (lambda p, q: p[0] < q[2] and q[0] < p[2] and p[1] < q[3] and q[1] < p[3])(label_box(a), label_box(b))]
assert not CLASH, ("labels on labels", CLASH)

# ---- order of battle: (id, side, short, name, commander, type, strength, extra) ----
# Brigades, as the reports and the maps give them. Strengths are the note's estimates, each corps's or division's
# infantry shared among its brigades by regiments (±25 per cent), except the five Bigelow's appendix gives (von Gilsa,
# Tyler, Allabach, Ramseur) and the cavalry; no caption states an estimate. The gun units draw a mark for about every
# battery; their men are estimates too.
def G(n): return dict(guns=n)
OOB = [
    # Army of the Potomac, Hooker. XI Corps, Howard
    ("vongilsa", "union", "von Gilsa", "Von Gilsa's brigade of Devens's division: 41st, 45th, 54th New York, 153rd Pennsylvania", "Col. Leopold von Gilsa", "infantry", 1470, {}),
    ("mclean", "union", "McLean", "McLean's brigade of Devens's division: 17th Connecticut, 25th, 55th, 75th, 107th Ohio", "Brig. Gen. Nathaniel C. McLean", "infantry", 2700, {}),
    ("buschbeck", "union", "Buschbeck", "Buschbeck's brigade of von Steinwehr's division: 29th, 154th New York, 27th, 73rd Pennsylvania", "Col. Adolphus Buschbeck", "infantry", 1600, {}),
    ("barlow", "union", "Barlow", "Barlow's brigade of von Steinwehr's division, the XI Corps' only reserve: 33rd Massachusetts, 134th, 136th New York, 73rd Ohio", "Brig. Gen. Francis C. Barlow", "infantry", 2250, {}),
    ("schimmelfennig", "union", "Schimmelfennig", "Schimmelfennig's brigade of Schurz's division: 82nd Illinois, 68th, 157th New York, 61st Ohio, 74th Pennsylvania", "Brig. Gen. Alexander Schimmelfennig", "infantry", 2300, {}),
    ("krzyzanowski", "union", "Krzyzanowski", "Krzyzanowski's brigade of Schurz's division: 58th, 119th New York, 75th Pennsylvania, 26th Wisconsin, and the 82nd Ohio", "Col. Wladimir Krzyzanowski", "infantry", 1850, {}),
    ("dieckmann", "union", "Dieckmann", "The 13th New York Battery with Devens: two guns at the angle on the Turnpike, four at Talley's", "Dieckmann", "artillery", 110, G(3)),
    ("dilger", "union", "Dilger", "Battery I, 1st Ohio Light Artillery, by Wilderness Church", "Dilger", "artillery", 110, G(3)),
    ("wiedrich", "union", "Wiedrich", "Battery I, 1st New York, and the XI Corps reserve under Schirmer: 2nd New York, 1st Ohio K, 1st West Virginia C, 24 guns", "Wiedrich; Lt. Col. Louis Schirmer", "artillery", 430, G(6)),
    # III Corps, Sickles
    ("graham", "union", "Graham", "Graham's brigade of Birney's division: 57th, 63rd, 68th, 105th, 114th, 141st Pennsylvania", "Brig. Gen. Charles K. Graham", "infantry", 2500, {}),
    ("ward", "union", "Ward", "Ward's brigade of Birney's division: 20th Indiana, 3rd, 4th Maine, 38th, 40th New York, 99th Pennsylvania", "Brig. Gen. J. H. Hobart Ward", "infantry", 2500, {}),
    ("hayman", "union", "Hayman", "Hayman's brigade of Birney's division: 17th Maine, 3rd, 5th Michigan, 1st, 37th New York", "Col. Samuel B. Hayman", "infantry", 2100, {}),
    ("carr", "union", "Carr", "Carr's brigade of Berry's division: 1st, 11th, 16th Massachusetts, 11th New Jersey, 26th Pennsylvania", "Brig. Gen. Joseph B. Carr; Col. William Blaisdell", "infantry", 2100, {}),
    ("revere", "union", "Revere", "The Excelsior Brigade, of Berry's division: 70th, 71st, 72nd, 73rd, 74th, 120th New York", "Brig. Gen. Joseph W. Revere", "infantry", 2500, {}),
    ("mott", "union", "Mott", "Mott's brigade of Berry's division: 5th, 6th, 7th, 8th New Jersey, 2nd New York, 115th Pennsylvania", "Brig. Gen. Gershom Mott (wounded); Col. William J. Sewell", "infantry", 2500, {}),
    ("franklin", "union", "Franklin", "Franklin's brigade of Whipple's division: 86th, 124th New York, 122nd Pennsylvania", "Col. Emlen Franklin", "infantry", 1300, {}),
    ("bowman", "union", "Bowman", "Bowman's brigade of Whipple's division: 12th New Hampshire, 84th, 110th Pennsylvania", "Col. Samuel M. Bowman", "infantry", 1300, {}),
    ("berdan", "union", "Berdan", "Berdan's brigade of Whipple's division: the 1st and 2nd U.S. Sharpshooters", "Col. Hiram Berdan", "riflemen", 900, {}),
    ("birneyguns", "union", "Birney's guns", "Birney's batteries: New Jersey B (Sims), 1st Rhode Island E (Jastram), 3rd U.S. F and K (Turnbull), 18 guns", "Capt. A. Judson Clark", "artillery", 320, G(3)),
    ("huntington", "union", "Huntington", "Whipple's batteries: the 10th and 11th New York and 1st Ohio H, 18 guns", "Huntington", "artillery", 320, G(3)),
    # XII Corps, Slocum
    ("knipe", "union", "Knipe", "Knipe's brigade of Williams's division: 5th Connecticut, 28th New York, 46th, 128th Pennsylvania", "Brig. Gen. Joseph F. Knipe", "infantry", 1500, {}),
    ("ross", "union", "Ross", "Ross's brigade of Williams's division: 20th Connecticut, 3rd Maryland, 123rd, 145th New York", "Col. Samuel Ross (wounded); Knipe", "infantry", 1900, {}),
    ("ruger", "union", "Ruger", "Ruger's brigade of Williams's division: 27th Indiana, 2nd Massachusetts, 13th New Jersey, 107th New York, 3rd Wisconsin", "Brig. Gen. Thomas H. Ruger", "infantry", 2300, {}),
    ("candy", "union", "Candy", "Candy's brigade of Geary's division: 5th, 7th, 29th, 66th Ohio, 28th, 147th Pennsylvania", "Col. Charles Candy", "infantry", 2700, {}),
    ("kane", "union", "Kane", "Kane's brigade of Geary's division: 29th, 109th, 111th, 124th, 125th Pennsylvania", "Brig. Gen. Thomas L. Kane", "infantry", 2250, {}),
    ("greene", "union", "Greene", "Greene's brigade of Geary's division: 60th, 78th, 102nd, 137th, 149th New York", "Brig. Gen. George S. Greene", "infantry", 2250, {}),
    ("best", "union", "Best", "The guns at Fairview: the XII Corps batteries and Berry's, and on the 3rd Sickles's too, 34 to 43 guns", "Capt. Clermont L. Best", "artillery", 700, G(8)),
    ("muhlenberg", "union", "Muhlenberg", "XII Corps batteries astride the Plank Road south of the Chancellor house", "Muhlenberg", "artillery", 220, G(3)),
    # II Corps, Couch
    ("caldwell", "union", "Caldwell", "Caldwell's brigade of Hancock's division, with Miles's picket line: 5th New Hampshire, 61st New York, 81st, 148th Pennsylvania", "Brig. Gen. John C. Caldwell", "infantry", 1400, {}),
    ("meagher", "union", "Meagher", "The Irish Brigade, of Hancock's division: 28th Massachusetts, 63rd, 69th, 88th New York, 116th Pennsylvania", "Brig. Gen. Thomas F. Meagher", "infantry", 900, {}),
    ("zook", "union", "Zook", "Zook's brigade of Hancock's division: 52nd, 57th, 66th New York, 140th Pennsylvania", "Brig. Gen. Samuel K. Zook", "infantry", 1400, {}),
    ("brooke", "union", "Brooke", "Brooke's brigade of Hancock's division: 27th Connecticut, 2nd Delaware, 64th New York, 53rd, 145th Pennsylvania", "Col. John R. Brooke", "infantry", 1750, {}),
    ("carroll", "union", "Carroll", "Carroll's brigade of French's division: 14th Indiana, 24th, 28th New Jersey, 4th, 8th Ohio, 7th West Virginia", "Col. Samuel S. Carroll", "infantry", 2100, {}),
    ("hays", "union", "Hays", "Hays's brigade of French's division: 14th Connecticut, 12th New Jersey, 108th New York, 130th Pennsylvania", "Brig. Gen. William Hays (captured 3 May)", "infantry", 1400, {}),
    ("albright", "union", "Albright", "Albright's brigade of French's division: 1st Delaware, 132nd Pennsylvania", "Col. Charles Albright", "infantry", 700, {}),
    ("comstock", "union", "II Corps guns", "II Corps batteries: 1st New York B (Pettit), 4th U.S. C, 1st U.S. I (Kirby), 4th U.S. A and others", "II Corps artillery", "artillery", 300, G(4)),
    # V Corps, Meade
    ("barnes", "union", "Barnes", "Barnes's brigade of Griffin's division: 2nd Maine, 18th, 22nd Massachusetts, 1st Michigan, 13th, 25th New York, 118th Pennsylvania", "Brig. Gen. James Barnes", "infantry", 2700, {}),
    ("mcquade", "union", "McQuade", "McQuade's brigade of Griffin's division: 9th, 32nd Massachusetts, 4th Michigan, 14th New York, 62nd Pennsylvania", "Col. James McQuade", "infantry", 2000, {}),
    ("stockton", "union", "Stockton", "Stockton's brigade of Griffin's division: 20th Maine, 16th Michigan, 12th, 17th, 44th New York, 83rd Pennsylvania", "Col. Thomas B. W. Stockton", "infantry", 2200, {}),
    ("ayres", "union", "Ayres", "Ayres's brigade of Sykes's division: battalions of the 3rd, 4th, 12th, 14th U.S.", "Brig. Gen. Romeyn B. Ayres", "infantry", 1300, {}),
    ("burbank", "union", "Burbank", "Burbank's brigade of Sykes's division: battalions of the 2nd, 6th, 7th, 10th, 11th, 17th U.S.", "Col. Sidney Burbank", "infantry", 1500, {}),
    ("orourke", "union", "O'Rorke", "O'Rorke's brigade of Sykes's division: 5th, 140th, 146th New York", "Col. Patrick H. O'Rorke", "infantry", 1500, {}),
    ("tyler", "union", "Tyler", "Tyler's brigade of Humphreys's division: 91st, 126th, 129th, 134th Pennsylvania", "Brig. Gen. Erastus B. Tyler", "infantry", 1711, {}),
    ("allabach", "union", "Allabach", "Allabach's brigade of Humphreys's division: 123rd, 131st, 133rd, 155th Pennsylvania", "Col. Peter H. Allabach", "infantry", 1973, {}),
    ("weed", "union", "Weed", "The V Corps artillery, 56 guns in line at Chandler's on the 3rd", "Capt. Stephen H. Weed", "artillery", 900, G(9)),
    # I Corps, Reynolds, which came up in the night and was never engaged
    ("wadsworth", "union", "Wadsworth", "Wadsworth's division of the I Corps: Phelps's, Cutler's, Paul's and Meredith's brigades, 19 regiments", "Brig. Gen. James S. Wadsworth", "infantry", 7700, {}),
    ("robinson", "union", "Robinson", "Robinson's division of the I Corps: Root's, Baxter's and Leonard's brigades, 13 regiments", "Brig. Gen. John C. Robinson", "infantry", 5250, {}),
    ("doubleday", "union", "Doubleday", "Doubleday's division of the I Corps: Rowley's and Stone's brigades, 7 regiments", "Maj. Gen. Abner Doubleday", "infantry", 2850, {}),
    # Pleasonton's cavalry
    ("huey", "union", "8th Pennsylvania Cavalry", "The 8th Pennsylvania Cavalry of Devin's brigade", "Maj. Pennock Huey", "cavalry", 300, {}),
    ("devin", "union", "Devin", "Devin's brigade, the 6th New York and 17th Pennsylvania Cavalry, with Martin's 6th New York Battery", "Col. Thomas C. Devin; Brig. Gen. Alfred Pleasonton", "cavalry", 720, {}),
    # Army of Northern Virginia, Lee. Second Corps, Jackson. Rodes's division
    ("oneal", "confederate", "O'Neal", "Rodes's Alabama brigade, of Rodes's division: 3rd, 5th, 6th, 12th, 26th Alabama", "Col. Edward A. O'Neal (wounded 3 May); Col. J. M. Hall", "infantry", 2200, {}),
    ("colquitt", "confederate", "Colquitt", "Colquitt's Georgia brigade of Rodes's division: 6th, 19th, 27th, 28th Georgia", "Brig. Gen. Alfred H. Colquitt", "infantry", 1750, {}),
    ("ga23", "confederate", "23rd Georgia", "The 23rd Georgia of Colquitt's brigade, left at the furnace to guard the column's flank", "Col. Emory F. Best", "infantry", 400, {}),
    ("ramseur", "confederate", "Ramseur", "Ramseur's North Carolina brigade of Rodes's division: 2nd, 4th, 14th, 30th North Carolina", "Brig. Gen. Stephen D. Ramseur", "infantry", 1509, {}),
    ("doles", "confederate", "Doles", "Doles's Georgia brigade of Rodes's division: 4th, 12th, 21st, 44th Georgia", "Brig. Gen. George Doles", "infantry", 1600, {}),
    ("iverson", "confederate", "Iverson", "Iverson's North Carolina brigade of Rodes's division: 5th, 12th, 20th, 23rd North Carolina", "Brig. Gen. Alfred Iverson", "infantry", 1800, {}),
    # Colston's (Trimble's) division
    ("paxton", "confederate", "Paxton", "The Stonewall Brigade, of Colston's division: 2nd, 4th, 5th, 27th, 33rd Virginia", "Brig. Gen. E. F. Paxton (killed 3 May); Col. J. H. S. Funk", "infantry", 1650, {}),
    ("jones", "confederate", "J. R. Jones", "Jones's Virginia brigade of Colston's division: 21st, 42nd, 44th, 48th, 50th Virginia", "Brig. Gen. John R. Jones; Col. T. S. Garnett (mortally wounded 3 May); Col. A. S. Vandeventer", "infantry", 1650, {}),
    ("warren", "confederate", "Warren", "Colston's brigade, of Colston's division: 1st, 3rd North Carolina, 10th, 23rd, 37th Virginia", "Col. E. T. H. Warren (wounded); Col. T. V. Williams (wounded); Lt. Col. H. A. Brown", "infantry", 1700, {}),
    ("nicholls", "confederate", "Nicholls", "Nicholls's Louisiana brigade of Colston's division: 1st, 2nd, 10th, 14th, 15th Louisiana", "Brig. Gen. Francis T. Nicholls (wounded 2 May); Col. J. M. Williams", "infantry", 1650, {}),
    # A. P. Hill's Light Division
    ("heth", "confederate", "Heth", "Heth's Virginia brigade of A. P. Hill's division: 40th, 47th, 55th Virginia, 22nd Virginia Battalion", "Brig. Gen. Henry Heth; Col. J. M. Brockenbrough", "infantry", 1500, {}),
    ("thomas", "confederate", "Thomas", "Thomas's Georgia brigade of A. P. Hill's division: 14th, 35th, 45th, 49th Georgia", "Brig. Gen. Edward L. Thomas", "infantry", 1650, {}),
    ("lane", "confederate", "Lane", "Lane's North Carolina brigade of A. P. Hill's division: 7th, 18th, 28th, 33rd, 37th North Carolina", "Brig. Gen. James H. Lane", "infantry", 2100, {}),
    ("mcgowan", "confederate", "McGowan", "McGowan's South Carolina brigade of A. P. Hill's division: 1st South Carolina, 1st South Carolina Rifles, 12th, 13th, 14th South Carolina", "Brig. Gen. Samuel McGowan (wounded 3 May); Col. O. E. Edwards; Col. A. Perrin", "infantry", 2100, {}),
    ("archer", "confederate", "Archer", "Archer's brigade of A. P. Hill's division: 13th Alabama, 5th Alabama Battalion, 1st, 7th, 14th Tennessee", "Brig. Gen. James J. Archer", "infantry", 1900, {}),
    ("pender", "confederate", "Pender", "Pender's North Carolina brigade of A. P. Hill's division: 13th, 16th, 22nd, 34th, 38th North Carolina", "Brig. Gen. William D. Pender (wounded)", "infantry", 2100, {}),
    # First Corps divisions under Lee. Anderson's division
    ("mahone", "confederate", "Mahone", "Mahone's Virginia brigade of Anderson's division: 6th, 12th, 16th, 41st, 61st Virginia", "Brig. Gen. William Mahone", "infantry", 1650, {}),
    ("posey", "confederate", "Posey", "Posey's Mississippi brigade of Anderson's division: 12th, 16th, 19th, 48th Mississippi", "Brig. Gen. Carnot Posey", "infantry", 1350, {}),
    ("wright", "confederate", "Wright", "Wright's Georgia brigade of Anderson's division: 3rd, 22nd, 48th Georgia, 2nd Georgia Battalion", "Brig. Gen. Ambrose R. Wright", "infantry", 1500, {}),
    ("perry", "confederate", "Perry", "Perry's Florida brigade of Anderson's division: 2nd, 5th, 8th Florida", "Brig. Gen. Edward A. Perry", "infantry", 750, {}),
    # McLaws's division
    ("wofford", "confederate", "Wofford", "Wofford's Georgia brigade of McLaws's division: 16th, 18th, 24th Georgia, Cobb's and Phillips's Legions", "Brig. Gen. William T. Wofford", "infantry", 2150, {}),
    ("semmes", "confederate", "Semmes", "Semmes's Georgia brigade of McLaws's division: 10th, 50th, 51st, 53rd Georgia", "Brig. Gen. Paul J. Semmes", "infantry", 1750, {}),
    ("kershaw", "confederate", "Kershaw", "Kershaw's South Carolina brigade of McLaws's division: 2nd, 3rd, 7th, 15th South Carolina, 3rd South Carolina Battalion", "Brig. Gen. Joseph B. Kershaw", "infantry", 2000, {}),
    # Stuart's cavalry
    ("va2", "confederate", "2nd Virginia Cavalry", "The 2nd Virginia Cavalry, of Fitzhugh Lee's brigade, at the head of Jackson's column", "Col. T. T. Munford", "cavalry", 350, {}),
    ("fitzlee", "confederate", "Fitzhugh Lee", "Fitzhugh Lee's cavalry brigade: the 1st, 5th and part of the 3rd Virginia", "Brig. Gen. Fitzhugh Lee", "cavalry", 1100, {}),
    # Artillery: six units with Jackson, two with Lee
    ("beckham", "confederate", "Beckham", "Stuart's horse artillery, 10 guns", "Beckham", "artillery", 180, G(3)),
    ("carter", "confederate", "Carter", "Carter's battalion, 20 guns", "Carter", "artillery", 360, G(5)),
    ("pegram", "confederate", "Pegram", "Walker's battalion under Pegram, 20 guns", "Maj. W. J. Pegram", "artillery", 360, G(5)),
    ("hpjones", "confederate", "H. P. Jones", "H. P. Jones's battalion, 16 guns", "H. P. Jones", "artillery", 290, G(4)),
    ("reserve", "confederate", "Corps reserve guns", "Brown's and McIntosh's battalions of the Second Corps reserve", "Col. Stapleton Crutchfield (wounded 2 May); Col. E. P. Alexander", "artillery", 450, G(5)),
    ("alexander", "confederate", "Alexander", "Alexander's battalion of the First Corps, 14 guns with Jackson", "Col. E. P. Alexander", "artillery", 250, G(4)),
    ("hardaway", "confederate", "Hardaway", "Hardaway's guns in line on the Plank Road, 8 pieces", "Hardaway", "artillery", 150, G(2)),
    ("mclawsguns", "confederate", "McLaws's guns", "McLaws's guns in line on the Turnpike, 8 pieces", "McLaws's division artillery", "artillery", 150, G(2)),
]
BASE = {row[0]: row for row in OOB}
assert len(BASE) == len(OOB)
assert (sum(r[1] == "union" for r in OOB), sum(r[1] == "confederate" for r in OOB)) == (50, 33), "50 Union and 33 Confederate units"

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
        elif "h" in b and b["h"] != carried(id, "h") and sec(b["t"]) - sec(a["t"]) > 120 and (a["x"], a["y"]) == (b["x"], b["y"]):
            have.append(K(fmt(sec(b["t"]) - 60), (a["x"], a["y"])))  # wheel in the last minute, so a long halt stays quiet
    have += ks
def last(id): k = KEYS[id][-1]; return (k["x"], k["y"])
def appear(id, t, p, h, state="column", **kw): keys(id, [K(t, p, h=h, state=state, **kw)])

# ---- the opening places, 05:00 on 2 May (note 3.2); a unit off the map waits hidden where it will come on ----
OPEN = {
    'vongilsa': ((-2100, 2525), 270), 'mclean': ((-1800, 2030), 180), 'dieckmann': ((-2050, 2480), 270),
    'schimmelfennig': ((-1215, 1880), 180), 'krzyzanowski': ((-1300, 2750), 270), 'dilger': ((-765, 1945), 270),
    'buschbeck': ((-470, 1640), 180), 'barlow': ((-350, 2150), 180), 'wiedrich': ((-250, 2100), 270),
    'graham': ((720, 990), 180), 'ward': ((990, 1180), 180), 'hayman': ((860, 1110), 180), 'birneyguns': ((871, 1025), 160),
    'franklin': ((2000, 1900), 270), 'bowman': ((2100, 1800), 270), 'berdan': ((2200, 1720), 270), 'huntington': ((2050, 1700), 270),
    'carr': ((2150, 1950), 270), 'revere': ((2250, 2100), 270),
    'knipe': ((760, 1750), 270), 'ross': ((900, 1350), 225), 'ruger': ((1250, 1000), 200),
    'greene': ((1650, 900), 180), 'kane': ((2025, 1007), 180), 'candy': ((2330, 1160), 180),
    'best': ((1640, 1430), 270), 'muhlenberg': ((2400, 1250), 180),
    'brooke': ((2820, 1730), 90), 'caldwell': ((2750, 1460), 90), 'zook': ((2820, 2050), 90),
    'carroll': ((2450, 2380), 90), 'hays': ((2280, 2280), 90), 'albright': ((2420, 2180), 90), 'comstock': ((2650, 1620), 90),
    'ayres': ((2350, 2700), 120), 'burbank': ((2550, 2790), 120), 'orourke': ((2750, 2870), 120),
    'barnes': ((3050, 3150), 120), 'mcquade': ((3250, 3330), 120), 'stockton': ((3450, 3480), 120),
    'tyler': ((3950, 3800), 120), 'allabach': ((4200, 3950), 120), 'weed': ((2450, 2600), 120),
    'huey': ((2450, 1750), 90), 'devin': ((2550, 1830), 90),
    'wofford': ((4250, 950), 290), 'semmes': ((3950, 560), 300), 'kershaw': ((3700, 150), 300), 'perry': ((4500, 1500), 250),
    'mahone': ((3000, 250), 315), 'posey': ((2900, 380), 315), 'wright': ((2900, 0), 315),
    'hardaway': ((3050, 250), 315), 'mclawsguns': ((4100, 760), 290), 'pegram': ((3400, 500), 315),
    'ramseur': ((2950, 450), 315), 'iverson': ((3050, 330), 315),
}
HIDDEN = {'mott': N_US, 'meagher': N_US, 'wadsworth': N_ELY, 'robinson': N_ELY, 'doubleday': N_ELY}
for id, *_ in OOB:
    if id in OPEN: p, h = OPEN[id]; appear(id, START, p, h, "line")
    elif id in HIDDEN: appear(id, START, HIDDEN[id], 0, "hidden")
def path_from(id, pts):
    out = [last(id)] + [tuple(p) for p in pts]
    return [p for i, p in enumerate(out) if i == 0 or math.dist(p, out[i - 1]) > 5]
def stand(id, t, **kw): keys(id, [K(t, last(id), **kw)])
def hide(id, t): stand(id, t, state="hidden")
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
PACE = 3.6  # km/h, a column of foot on a narrow wooded road
def walk(id, t0, *pts, h=None, state="line", kmh=PACE, **kw):  # at a marching pace from t0; returns the arrival time
    pts = path_from(id, pts); t = sec(t0)
    if len(pts) < 2: stand(id, t0, state=state, **({"h": h} if h is not None else {}), **kw); return t0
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
def back(id, t0, t1, *pts, h=None, loss=0, state="line"): mv(id, t0, t1, *pts, h=h, state=state, moving="retreat", loss=loss)
def rout(id, t0, t1, *pts, h=None, loss=0, state="line"): mv(id, t0, t1, *pts, h=h, state=state, moving="rout", loss=loss)
def leave(id, t0, pts, kmh=PACE):  # marches off by pts from t0 and is hidden at the end of them
    t = walk(id, t0, *pts, state="column", kmh=kmh); hide(id, plus(t, 1))
def road(line, a, b): return along(line, a, b)[1:]
def pike(a, b): return road(TP, a, b)
def elys(a, b): return road(ELYS, a, b)
UP_US = lambda p: road(ELYS, p, (1777, 2935)) + USFORD[1:-1] + [N_US]  # north up the Ely's Ford and United States Ford roads
DOWN_US = USFORD[-2:0:-1] + [(1777, 2935)]  # south down the United States Ford Road from the north edge

# ---- Jackson's march (note 3.3). One route from the east edge on the Plank Road by Aldrich's, Decker's, the Furnace Road,
# the Brock Road south, the woods road, the Brock Road north and the Turnpike east; distances from Aldrich's.
ROUTE = [E_PLE, (4785, -1203), (4437, -1140), ALDRICH, (3251, 35), DECKER] + FURNACE_RD[1:] + FURNACE_S[1:] + [P['woods_s']] + WOODS_RD[1:] \
    + BROCK[BROCK.index(P['woods_n']) + 1:] + [(-3795, 3118), (-2629, 2769), (-1624, 1946), (-1207, 1826), P['fork'], (-542, 1775), (721, 1873)]
RD = [0]
for a, b in zip(ROUTE, ROUTE[1:]): RD.append(RD[-1] + math.dist(a, b))
RD0 = RD[ROUTE.index(ALDRICH)]; RD = [d - RD0 for d in RD]
def rd(p): return RD[ROUTE.index(p)]  # route distance of a vertex
def rpt(d):  # the point on the route at distance d, and the heading there
    for i in range(len(ROUTE) - 1):
        if d <= RD[i + 1] or i == len(ROUTE) - 2:
            f = (d - RD[i]) / (RD[i + 1] - RD[i]); a, b = ROUTE[i], ROUTE[i + 1]
            return (a[0] + f * (b[0] - a[0]), a[1] + f * (b[1] - a[1])), heading(a, b)
def rproj(p):  # the route distance of the point on the route nearest p
    best = None
    for i in range(len(ROUTE) - 1):
        u, v = ROUTE[i], ROUTE[i + 1]; dx, dy = v[0] - u[0], v[1] - u[1]; t = max(0, min(1, ((p[0] - u[0]) * dx + (p[1] - u[1]) * dy) / (dx * dx + dy * dy)))
        q = (u[0] + t * dx, u[1] + t * dy)
        if best is None or math.dist(p, q) < best[0]: best = (math.dist(p, q), RD[i] + t * (RD[i + 1] - RD[i]))
    return best[1]
D_DECKER, D_FURNACE, D_FB, D_WS, D_WN, D_BP, D_PIKE = rd(DECKER), rd(FURNACE), rd(P['furnace_brock']), rd(P['woods_s']), rd(P['woods_n']), rd(P['brock_plank']), rd(P['brock_pike'])
D_OPEN = rproj((1700, -600))  # the high open ground east of Scott's Run
assert 1200 < D_DECKER < 1400 and 3400 < D_FURNACE < 3800 and 7900 < D_FB < 8300 and 16400 < D_PIKE < 17000, (D_DECKER, D_FURNACE, D_FB, D_PIKE)
def schedule(pts):  # [(time, metres)] -> metres at a time, held at the ends
    pts = [(sec(t), d) for t, d in pts]
    def f(s):
        if s <= pts[0][0]: return pts[0][1] + (s - pts[0][0]) * (pts[1][1] - pts[0][1]) / (pts[1][0] - pts[0][0])  # behind the start at the first pace
        for (s0, d0), (s1, d1) in zip(pts, pts[1:]):
            if s <= s1: return d0 + (d1 - d0) * (s - s0) / (s1 - s0)
        return pts[-1][1] + (s - pts[-1][0]) * (pts[-1][1] - pts[-2][1]) / (pts[-1][0] - pts[-2][0])  # runs on at its last pace
    return f
# The head: from Aldrich's about 5:30, by Decker's at 7:00, crossing the open ground near the furnace about 8:00, at the
# Brock Road about 10:15 (inferred), back on the Brock Road about 12:20 (inferred), at the Orange Plank Road about 1:00,
# halted there until about 2:00, at the Turnpike about 2:40 (the note's time for the pace), and the line at about 3:10.
H_HEAD = schedule([(A("05:30"), 0), (A("07:00"), D_DECKER), (A("08:00"), D_OPEN), (A("10:15"), D_FB), (A("12:20"), D_WN), (A("13:00"), D_BP), (A("14:00"), D_BP), (A("14:40"), D_PIKE), (A("15:10"), D_PIKE + 1700)])
# The rest march as the head did, each at its own lag, closing up behind the unit in front when it halts
H_FREE = schedule([(A("05:30"), 0), (A("07:00"), D_DECKER), (A("08:00"), D_OPEN), (A("10:15"), D_FB), (A("12:20"), D_WN), (A("13:00"), D_BP), (A("14:00"), D_BP + 2300)])
# (id, lag in hours, where it waits: a route distance, or a place beside the road it steps out from, where it leaves the
# route (metres), and where it goes then, or None to stay in column)
def beside(d, off=140):  # a bivouac beside the Plank Road between Decker's and Aldrich's
    (x, y), h = rpt(d); r = math.radians(h + 90); return (round(x + off * math.sin(r)), round(y + off * math.cos(r)))
COLUMN = [
    ("va2", -0.2, 300, D_BP, None), ("fitzlee", -0.1, 180, D_BP, None),
    ("colquitt", 0.0, 0, None, (-3174, 1848)), ("ga23", 0.12, -120, D_FURNACE, None), ("doles", 0.24, -240, None, (-2990, 2298)), ("oneal", 0.38, -360, None, (-2415, 3055)),
    ("carter", 0.52, beside(-60, -150), None, (-2950, 2800)), ("ramseur", 0.62, (3330, 160), None, (-3395, 2148)), ("iverson", 0.76, "front", None, (-2057, 3558)),
    ("beckham", 0.86, beside(300, -150), None, (-2600, 2780)),
    ("paxton", 1.0, -470, D_BP, None), ("alexander", 1.08, beside(500, -150), D_BP, None), ("jones", 1.18, -600, None, (-2533, 3561)),
    ("warren", 1.32, -730, None, (-2868, 3020)), ("nicholls", 1.46, -860, None, (-2462, 4438)), ("hpjones", 1.6, -930, None, (-3150, 2960)),
    ("heth", 2.8, beside(1050), None, (-2845, 3755)), ("pender", 2.95, beside(850), None, (-3163, 3255)), ("lane", 3.1, beside(650), None, None),
    ("mcgowan", 3.25, beside(450), None, None), ("pegram", 4.0, "front", None, (-3600, 3080)), ("reserve", 4.2, beside(1150, -160), None, (-3850, 3150)),
    ("thomas", 5.0, "front", None, None), ("archer", 5.2, beside(250), None, None),
]
EXIT = {"colquitt": -3250, "doles": -3150, "oneal": -3000, "carter": -2950, "ramseur": -3500, "iverson": -2900, "beckham": -2700, "jones": -3100,
        "warren": -3000, "nicholls": -3100, "hpjones": -3150, "heth": -3300, "pender": -3400, "pegram": -3600, "reserve": -3850}  # x on the Turnpike where each turns off
CUT = {"archer": A("14:00"), "thomas": A("14:00")}  # turned back at 2:00 to guard the trains
STOP = {"lane": (-3519, 2994), "mcgowan": (-1624, 1946)}  # stays in column on the road to here
for id, lag, wait, out, to in COLUMN:  # the bivouacs at 5:00
    if isinstance(wait, (int, float)) and id not in KEYS: p, h = rpt(wait); appear(id, START, p, h, "column")
    elif isinstance(wait, tuple) and id not in KEYS: appear(id, START, wait, 315, "line")
# Before the march: Pegram's ten guns open at 5:15 for twenty minutes and a skirmish line goes out from McLaws's front;
# about daylight Iverson relieves Ramseur at the front on the Plank Road; at 7:00 Thomas relieves Posey, who goes with
# Wright to the left of the Plank Road near Decker's
fight("pegram", A("05:15"), A("05:35"))
mv("ramseur", A("05:10"), A("05:30"), (3330, 160), h=315); mv("iverson", A("05:15"), A("05:30"), (2950, 450), h=315)
appear("thomas", START, beside(150), 315, "line"); walk("thomas", A("06:35"), (2900, 380), h=315)
mv("posey", A("07:00"), A("07:20"), (2700, -150), h=300)
def gapof(id): return 180 if BASE[id][5] in ("artillery", "cavalry") else 360  # metres from a unit's head to the next one's
def stop_at(id, out):
    if out is not None: return out
    if id in STOP: return rproj(STOP[id])
    if id in CUT: return 1e9
    return next(d for d in range(int(D_PIKE), int(D_PIKE) + 6000, 5) if rpt(d)[0][0] >= EXIT[id])  # turns off the Turnpike here
ON, POS, DONE = {}, {}, set()  # route metres by the minute while on the route
for s in range(int(sec(A("05:00"))), int(sec(A("23:00"))) + 1, 60):
    prev = None
    for id, lag, wait, out, to in COLUMN:
        if id in DONE: continue  # gone from the road: the next one closes on the one before
        if id in CUT and s >= sec(CUT[id]): DONE.add(id); continue
        s_wait = wait if isinstance(wait, (int, float)) else rproj(last(id))
        d = POS.get(id, s_wait)
        if id in POS or s >= sec(KEYS[id][-1]["t"]):
            want = (H_HEAD if id == "colquitt" else H_FREE)(s - lag * 3600)
            if prev is not None: want = min(want, prev[1] - gapof(prev[0]))
            if want > d + 0.5: d = min(want, d + 3750 / 60, stop_at(id, out))  # closes up at no more than 3.75 km/h
            if id in POS or d > s_wait + 0.5: POS[id] = d; ON.setdefault(id, []).append((s, d))
            if id in POS and d >= stop_at(id, out) - 0.5: DONE.add(id)
        prev = (id, d)
def ride(id):  # keys from the minute samples: one at each vertex and wherever the pace changes; returns (time, metres) at the end
    sm = ON[id]; vtx = [v for v in RD if sm[0][1] < v < sm[-1][1]]
    out = [sm[0]]
    for (s0, d0), (s1, d1), (s2, d2) in zip(sm, sm[1:], sm[2:]):
        if abs((d2 - d1) - (d1 - d0)) > 1.5: out.append((s1, d1))
    out.append(sm[-1])
    for v in vtx:
        for (s0, d0), (s1, d1) in zip(sm, sm[1:]):
            if d0 < v <= d1: out.append((s0 + (s1 - s0) * (v - d0) / (d1 - d0), v)); break
    out = sorted(set((round(s), d) for s, d in out))
    clean = []
    for s, d in out:
        if clean and s - clean[-1][0] < 20: continue
        clean.append((s, d))
    return clean
for id, lag, wait, out, to in COLUMN:
    smp = ride(id); s_first, d_first = smp[0]
    if not isinstance(wait, (int, float)):  # steps out onto the road from beside it
        p0, _ = rpt(d_first); walk_s = math.dist(last(id), p0) / (3.0 / 3.6)
        mv(id, fmt(s_first - walk_s - 60), fmt(s_first - 60), p0, h=rpt(d_first)[1], state="column")
        smp = [(s, d) for s, d in smp if s >= s_first]
    else: stand(id, fmt(s_first - 60), state="column")
    ks = []
    for s, d in smp:
        p, h = rpt(d + 1); ks.append(K(fmt(s), rpt(d)[0], h=h, state="column"))
    if (ks[0]["x"], ks[0]["y"]) != last(id): ks[0] = K(ks[0]["t"], last(id), h=ks[0]["h"], state="column")
    keys(id, ks)
    if to: walk(id, plus(KEYS[id][-1]["t"], 1), to, h=122, kmh=3.0)
# The head of the column at the Plank Road: the 2nd Virginia Cavalry turns right toward Hickman's and sees a Federal
# vidette; Fitzhugh Lee's men stay on the Plank Road by Burton's; at 2:00 Paxton's Brigade and two of Alexander's
# batteries are left on the Plank Road
walk("va2", plus(KEYS["va2"][-1]["t"], 1), *road(PLW, P['brock_plank'], P['hickman']), h=80, kmh=6)
walk("fitzlee", plus(KEYS["fitzlee"][-1]["t"], 1), *road(PLW, P['brock_plank'], (-2050, 1270)), h=80, kmh=6)
walk("paxton", plus(KEYS["paxton"][-1]["t"], 1), *road(PLW, P['brock_plank'], P['plank_alex']), h=60)
walk("alexander", plus(KEYS["alexander"][-1]["t"], 1), *road(PLW, P['brock_plank'], (-2750, 1095)), h=60, state="line")
# the 2nd Virginia goes round by the Brock Road and the Turnpike to the left of Jackson's line
walk("va2", A("14:00"), *road(PLW, P['hickman'], P['brock_plank']), *road(BROCK, P['brock_plank'], P['brock_pike']), *pike(P['brock_pike'], (-3200, 2930)), (-2251, 4791), h=122, kmh=4)
# the 23rd Georgia stays at the furnace to guard the flank of the column
walk("ga23", plus(KEYS["ga23"][-1]["t"], 1), (1250, -500), h=20, state="line")
# Archer turns back with his own brigade and Thomas's to protect the trains, and takes command at the Wellford house
walk("archer", A("14:00"), *road(ROUTE, last("archer"), P['wellford']), (1250, -1000), h=20, kmh=1.2)
walk("thomas", A("14:00"), *road(ROUTE, last("thomas"), (811, -2176)), (900, -1750), h=30, kmh=1.5)


def march_off(id, t0, pts, kmh=PACE):  # at a walk along pts from t0; hidden at the end, or still marching when the replay ends
    pts = path_from(id, pts); t = sec(t0); ks = [K(t0, pts[0], h=heading(pts[0], pts[1]), state="column")]
    for a, b in zip(pts, pts[1:]):
        dt_ = math.dist(a, b) / (kmh / 3.6)
        if t + dt_ >= sec(END) - 60:
            f = (sec(END) - 60 - t) / dt_
            if f > 0.05: ks.append(K(fmt(sec(END) - 60), (a[0] + f * (b[0] - a[0]), a[1] + f * (b[1] - a[1])), h=heading(a, b)))
            break
        t += dt_; ks.append(K(fmt(t), b, h=heading(a, b)))
    else: ks.append(K(fmt(t + 60), pts[-1], state="hidden"))
    keys(id, ks)
def rwalk(id, t0, to, kmh, h=None, state="line"):  # along Jackson's route from where it stands to the route point nearest `to`
    return walk(id, t0, *road(ROUTE, last(id), to), h=h, state=state, kmh=kmh)
NORTH = lambda p: road(ELYS, p, (1777, 2935)) + USFORD[1:-1] + [N_US]  # from the Ely's Ford Road north to United States Ford
XI_BACK = [(-1624, 1990), (-963, 1850), (-542, 1820), (721, 1910), (1450, 1950), (2100, 2050)]  # the XI Corps' flight along the Turnpike
def flee(id, t0, t1, to, loss=0):  # routs east along the Turnpike from the nearest point of the flight, and rallies at `to`
    i = min(range(len(XI_BACK)), key=lambda i: math.dist(XI_BACK[i], last(id)))
    pts = [p for p in XI_BACK[i:] if p[0] > last(id)[0] + 50]
    rout(id, t0, t1, *pts, to, h=90, loss=loss)

# ======== 2 May: Lee's front and the Union line in the morning ========
mv("carroll", A("07:00"), A("07:30"), (2850, 2400), h=90)                    # "between 7 and 8 a.m. Carroll's brigade occupied the interval"
mv("kershaw", A("09:00"), A("09:20"), (3550, 300), h=300)                     # into the front line as the troops on the Plank Road march off
fight("mclawsguns", A("10:00"), A("10:40"))                                   # McLaws's batteries open on the Turnpike
fight("birneyguns", A("10:00"), A("10:25"), h=150); fight("birneyguns", A("11:00"), A("11:25"))  # Sims's battery fires on the column from Hazel Grove
# ======== 2 May: Sickles goes for the wagons ========
walk("berdan", A("11:30"), (1500, 1300), (950, 1000), h=160, kmh=3.6)        # Berdan's sharpshooters go out in front of Hayman
mv("berdan", A("12:30"), A("13:10"), (1282, 755), (1259, 343), (1140, 0), h=180, state="firing")
mv("hayman", A("12:30"), A("13:15"), (1282, 755), (1259, 343), (1150, 120), h=180, state="line")
mv("posey", A("12:00"), A("12:45"), (2606, -245), (2097, -614), (1900, -500), h=290, state="firing", moving="column")  # sent to dislodge the enemy
mv("graham", A("13:00"), A("13:50"), (1282, 755), (1259, 343), (1350, 50), h=180)  # comes up to Hayman
mv("franklin", A("13:00"), A("13:50"), (950, 980), h=180); mv("bowman", A("13:10"), A("14:00"), (720, 1150), h=180); mv("huntington", A("13:20"), A("14:00"), (790, 1190), h=300)  # Whipple at Hazel Grove
mv("ward", A("14:00"), A("14:45"), (1282, 755), (1259, 343), (1200, -100), h=180)  # Ward follows
mv("ga23", A("14:00"), A("14:30"), (1330, -1390), h=0, state="line", moving="retreat", loss=20)  # "withdrew about 2 p.m. toward the cut of the unfinished railroad"
mv("candy", A("14:00"), A("14:30"), (2550, 767), (2600, 700), h=150, state="firing")  # Geary out on the Plank Road about 500 yards
mv("wright", A("14:30"), A("15:15"), (2606, -245), (2097, -614), (1700, -900), h=300)  # to Posey's right
mv("mahone", A("15:00"), A("15:15"), (2900, 0), h=315)                         # takes Wright's place left of the Plank Road
mv("hayman", A("15:00"), A("15:20"), (1150, -800), h=180, state="firing"); mv("graham", A("15:00"), A("15:20"), (1350, -750), h=180, state="firing")  # past the furnace, halted under fire
mv("berdan", A("15:00"), A("15:20"), (1100, -1000), h=180, state="firing")
fight("posey", A("15:00"), A("17:30"), loss=150, h=290, after="line")
mv("ward", A("15:10"), A("15:40"), (1250, -450), h=180)
# Wofford's attack on Hancock's advanced line along the Turnpike, about an hour; Perry closes on McLaws's right
mv("wofford", A("15:15"), A("15:40"), (3600, 1250), h=290, state="firing")
fight("caldwell", A("15:30"), A("16:15"), loss=40, h=90)
back("wofford", A("16:15"), A("16:45"), (4250, 950), h=290, loss=100)
mv("perry", A("16:00"), A("16:30"), (4400, 1150), h=260)
back("candy", A("16:30"), A("17:00"), (2330, 1160), h=180, loss=40)
# Pleasonton's cavalry goes by Hazel Grove to Sickles; Howard goes himself with Barlow's brigade, the only reserve
walk("huey", A("16:00"), (1700, 1350), (650, 1000), h=0, kmh=6); walk("devin", A("16:05"), (1700, 1300), (1000, 850), h=180, kmh=6)
walk("barlow", A("16:05"), (-200, 1790), (582, 1890), *VISTA[::-1][1:], (1282, 755), (1259, 343), (1140, 93), FURNACE, (1093, -893), (300, -1200), h=200, kmh=5.8)
# Williams's division leaves its works for Birney's left, and Whipple fills the gap between them
walk("knipe", A("16:30"), (1500, 350), h=180, kmh=3.6); walk("ross", A("16:35"), (1700, 250), h=180, kmh=3.6); walk("ruger", A("16:40"), (1900, 150), h=180, kmh=3.6)
walk("franklin", A("16:30"), (1300, -100), h=180, kmh=3.6); walk("bowman", A("16:40"), (1500, -150), h=180, kmh=3.6)
mv("birneyguns", A("16:30"), A("17:00"), (1250, -400), h=180, state="firing")  # Turnbull's battery at the furnace fires on Brooke's
# Archer withdraws to follow Jackson; Birney's skirmishers close on the railroad cut and the 23rd Georgia lays down its arms
fight("archer", A("15:30"), A("17:30"), loss=40, h=20)
mv("hayman", A("17:30"), A("18:05"), (1250, -1200), h=180, state="charge", moving="charge"); mv("graham", A("17:30"), A("18:05"), (1480, -1150), h=200, state="firing", moving="charge")
mv("berdan", A("17:30"), A("18:05"), (1330, -1300), h=180, state="firing")
stand("ga23", A("17:30"), state="firing"); stand("ga23", A("18:10"), state="surrender", strength=300)
hide("ga23", A("20:00"))  # the prisoners are taken to the rear
stand("hayman", A("18:10"), state="line"); stand("graham", A("18:15"), state="line"); stand("berdan", A("18:15"), state="line")
# ======== 2 May: Archer and Thomas follow Jackson ========
t_archer = rwalk("archer", A("17:30"), P['brock_germanna'], 3.4, h=90)          # "went into bivouac about 9 o'clock at the intersection"
t_thomas = rwalk("thomas", A("17:35"), P['brock_pike'], 3.4, state="column")
walk("thomas", plus(t_thomas, 1), *pike(P['brock_pike'], (721, 1873)), (900, 2650), h=90, kmh=3.4)  # on Pender's left "about 11 p.m."
# ======== 2 May: the attack, 5:15 to 7:30 ========
# Colquitt, on the right, halts for a small body of cavalry, and Ramseur and Paxton behind him must halt too
charge("colquitt", A("17:15"), A("17:30"), (-3000, 1900), h=110, state="line"); stand("ramseur", A("17:30"), h=110)
# Doles strikes von Gilsa at the angle and charges without halting; von Gilsa's men fire three rounds and break
charge("doles", A("17:15"), A("17:25"), (-2150, 2480), h=80)
fight("vongilsa", A("17:25"), A("17:29"), h=270, loss=120); fight("dieckmann", A("17:25"), A("17:29"), h=270)
stand("dieckmann", A("17:30"), state="surrender", strength=60); hide("dieckmann", A("20:00"))  # the captured guns go to the rear
flee("vongilsa", A("17:29"), A("19:30"), (2350, 2350), loss=144)
charge("oneal", A("17:15"), A("17:50"), (-1850, 2650), h=110); charge("iverson", A("17:15"), A("17:55"), (-1400, 3250), h=110, state="line")
# McLean makes a line at Talley's, facing west, and is enveloped by three brigades; the 75th Ohio holds for ten minutes
mv("mclean", A("17:35"), A("17:48"), (-1700, 2000), h=270)
fight("mclean", A("17:50"), A("18:10"), loss=450, h=270)
flee("mclean", A("18:10"), A("19:40"), (2450, 2450), loss=242)
charge("doles", A("17:36"), A("17:55"), (-1850, 2150), h=100); fight("doles", A("17:55"), A("18:10"), loss=150)
# Schurz's line from the church round Dowdall's and north by Hawkins's; after about twenty minutes, about 6:30, it goes
mv("schimmelfennig", A("18:00"), A("18:08"), (-950, 1900), h=260); mv("krzyzanowski", A("18:00"), A("18:08"), (-1130, 2420), h=270)
fight("schimmelfennig", A("18:10"), A("18:30"), loss=300, h=260); fight("krzyzanowski", A("18:10"), A("18:30"), loss=250, h=270)
fight("dilger", A("18:00"), A("18:30"), h=270)
charge("doles", A("18:11"), A("18:28"), (-1150, 1950), h=95); charge("oneal", A("17:51"), A("18:30"), (-823, 2187), h=110)
charge("iverson", A("17:56"), A("18:30"), (-612, 3055), h=140)
for id, t, p in (("jones", A("17:15"), (-1000, 3050)), ("warren", A("17:15"), (-1250, 2350))): charge(id, t, A("18:30"), p, h=110, state="line")
BULLOCK_BACK = [(-300, 2050), (600, 2000), P['bullock'], (1484, 2405), (2101, 2615)]  # Schurz's men go back by the Bullock Road
rout("schimmelfennig", A("18:30"), A("20:30"), *BULLOCK_BACK, (2250, 2450), h=90, loss=150)
rout("krzyzanowski", A("18:30"), A("20:30"), *BULLOCK_BACK, (2350, 2550), h=90, loss=100)
# the Buschbeck line: Buschbeck's four regiments, parts of Schurz's and fragments of Devens's, with Dilger's guns; about
# 7:10 Jackson has it
mv("buschbeck", A("18:15"), A("18:30"), (-300, 2150), h=270); mv("dilger", A("18:30"), A("18:40"), (-260, 1800), h=270)
fight("buschbeck", A("18:30"), A("19:10"), loss=300); fight("dilger", A("18:40"), A("19:10"), loss=20); fight("wiedrich", A("18:30"), A("19:05"), loss=30)
charge("oneal", A("18:40"), A("19:08"), (-380, 2250), h=100); charge("doles", A("18:40"), A("19:08"), (-380, 1750), h=90); charge("iverson", A("18:40"), A("19:08"), (-380, 2750), h=120)
charge("jones", A("18:40"), A("19:08"), (-600, 2600), h=110, state="line"); charge("warren", A("18:40"), A("19:08"), (-650, 2000), h=100, state="line")
for id, loss in (("oneal", 250), ("doles", 150), ("iverson", 200), ("jones", 80), ("warren", 80)): stand(id, A("19:10"), state="line", strength=carried(id, "strength") - loss)
back("buschbeck", A("19:10"), A("19:45"), (721, 1910), (1500, 1560), h=270, loss=150)  # to Fairview with about 1,000 men, in front of Best's guns
back("dilger", A("19:10"), A("19:45"), (721, 1910), (1560, 1760), h=270)
back("wiedrich", A("19:06"), A("20:00"), (721, 1910), (1450, 1950), (2250, 2250), h=90, loss=40)
# the pursuit stops at the edge of the woods east of Dowdall's, in the dark and confusion
for id, p in (("oneal", (400, 2150)), ("doles", (450, 1700)), ("iverson", (350, 2650)), ("jones", (150, 2450)), ("warren", (200, 1950))): charge(id, A("19:10:30"), A("19:22"), p, h=90, state="line")
# the second and third lines follow
for id, p1, p2 in (("heth", (-1500, 3000), (-700, 2600)), ("pender", (-1700, 2500), (-800, 2300)), ("nicholls", (-1300, 3600), (-500, 3100))):
    mv(id, A("17:45"), A("18:50"), p1, h=110, moving="column"); mv(id, A("18:55"), A("19:50"), p2, h=100, moving="column")
walk("lane", A("18:00"), *pike(last("lane"), (-542, 1775)), h=90, kmh=2.2, state="column")
walk("mcgowan", A("19:00"), *pike(last("mcgowan"), (-700, 1780)), h=90, kmh=2.6, state="column")
for id in ("colquitt", "ramseur"): stand(id, A("18:30"))
walk("colquitt", A("18:31"), (-1500, 1600), (-700, 1500), h=90, kmh=2.4); walk("ramseur", A("18:31"), (-1500, 1750), (-500, 1650), h=90, kmh=2.4)
walk("paxton", A("18:30"), *road(PLW, last("paxton"), P['fork']), (-300, 2150), h=90, kmh=2.6)   # in the Buschbeck pits
walk("alexander", A("18:40"), *road(PLW, last("alexander"), P['fork']), (-750, 1650), h=90, kmh=2.6)
for id, p in (("beckham", (-550, 1800)), ("carter", (-900, 1900)), ("hpjones", (-1100, 1880))):
    walk(id, A("17:20"), *pike(last(id), p), h=90, kmh=2.0, state="firing" if id == "beckham" else "line")
for id, p in (("pegram", (-800, 1700)), ("reserve", (-1200, 1760))): walk(id, A("18:40"), *pike(last(id), p), h=90, kmh=2.6)
# Hooker hears the guns; Meade sends Sykes at the double-quick to cover the Ely's Ford Road
for id, p in (("ayres", (1250, 3200)), ("burbank", (1400, 3280)), ("orourke", (1550, 3330))): walk(id, A("18:15"), p, h=250, kmh=4.5)
# Berry's two brigades go west at the double to receive the enemy on their bayonets; Hays follows; Birney, Whipple and
# Williams are called back from the furnace; the 8th Pennsylvania Cavalry rides for the Plank Road
walk("carr", A("19:00"), (1310, 1980), h=270, kmh=4.5); walk("revere", A("19:00"), (1360, 2350), h=270, kmh=4.5)
for id, p in (("hayman", (850, 1150)), ("graham", (650, 960)), ("ward", (1000, 1180)), ("berdan", (600, 1100)), ("franklin", (1050, 960)), ("bowman", (720, 1220))):
    walk(id, A("19:00"), p, h=330, kmh=3.0)
for id, p in (("knipe", (1250, 1800)), ("ross", (1100, 1500)), ("ruger", (1000, 1300))): walk(id, A("19:00"), p, h=270, kmh=3.6)
walk("birneyguns", A("19:00"), (1259, 343), (960, 1060), h=300, kmh=3.0)
walk("huey", A("18:45"), *VISTA[1:4], h=0, kmh=2.4)
charge("huey", A("19:25"), A("19:28"), (582, 1890), h=0, state="charge"); charge("huey", A("19:28"), A("19:30"), (480, 1895), h=270, state="charge", loss=60)
rout("huey", A("19:31"), A("19:42"), (900, 1700), (1500, 1650), h=90, loss=30)
# the stampede, then 22 guns firing canister save Hazel Grove
fight("huntington", A("19:33"), A("19:45"), h=300); fight("devin", A("19:33"), A("19:45"), h=300)
# ======== 2 May: night ========
fight("best", A("19:45"), A("20:30"), h=270)
walk("beckham", A("19:55"), *pike(last("beckham"), (340, 1830)), h=90, kmh=4, state="firing")  # three guns half a mile beyond Dowdall's fire on Fairview
stand("beckham", A("20:40"), state="line"); walk("beckham", A("20:45"), *pike(last("beckham"), (-100, 1800)), h=90, kmh=3)
# Rodes and Colston go back to Dowdall's clearing to re-form; Hill's division comes up the road and Lane deploys in front
for id, p in (("oneal", (-550, 2050)), ("doles", (-550, 1700)), ("iverson", (-550, 2450)), ("jones", (-250, 2550)), ("warren", (-250, 1800)), ("nicholls", (-250, 2950)), ("heth", (-600, 2800)), ("pender", (-700, 2300))):
    walk(id, A("20:15"), p, h=90, kmh=2.4)
walk("lane", A("20:15"), *pike(last("lane"), (721, 1873)), (850, 1875), h=90, kmh=3.0)
walk("heth", A("21:00"), (600, 1930), h=90, kmh=2.4)
walk("pender", A("21:15"), (850, 2250), h=90, kmh=3.0)                            # "about 9:45 p.m."
walk("hays", A("20:30"), (1650, 2350), h=270, kmh=2.4)                            # 300 yards behind Berry's right
walk("comstock", A("20:40"), (2150, 1750), h=270, kmh=4)                          # 15 guns north-west of the Chancellor house
fight("lane", A("21:15"), A("21:25"), loss=20)                                   # the skirmish line's fire in which Jackson is shot
fight("best", A("21:30"), A("22:00"), h=270)                                      # canister down the Plank Road by the light of the moon
walk("barlow", A("21:00"), (1093, -893), FURNACE, (1140, 93), (1259, 343), (950, 860), h=330, kmh=3.0)
# Sickles's night attack from Hazel Grove toward the Plank Road with Ward's and Hayman's brigades
charge("ward", A("23:45"), B("00:05"), (900, 1600), h=0); charge("hayman", A("23:45"), B("00:05"), (1150, 1550), h=10)
fight("lane", B("00:00"), B("00:25"), loss=80); fight("knipe", B("00:05"), B("00:20")); fight("carr", B("00:05"), B("00:20"))
back("ward", B("00:20"), B("00:45"), (1000, 1180), h=330, loss=150); back("hayman", B("00:20"), B("00:45"), (850, 1150), h=330, loss=150)
walk("mcgowan", A("23:30"), (800, 1450), h=135, kmh=3.2)                         # on Lane's right, facing south-east
# The XI Corps re-forms near Chancellorsville and at dawn takes the V Corps' old line on the Mineral Spring Road
for id, p in (("vongilsa", (2700, 2850)), ("mclean", (2950, 2980)), ("buschbeck", (3683, 3621)), ("schimmelfennig", (4400, 4050)), ("krzyzanowski", (4650, 4250)), ("dilger", (3300, 3350)), ("wiedrich", (3900, 3750))):
    if id in ("buschbeck", "dilger"): walk(id, A("23:00"), (2300, 2150), h=90, kmh=2.0)
    walk(id, B("01:30"), *([(2190, 2537)] if last(id)[1] < 2500 else []), *road(MINERAL, CHANDLER, p), h=120, kmh=3.6)
# The I Corps comes up in the night to the right of the new line along Hunting Run; Sykes closes on its left, Griffin from
# Sykes to Chandler's; Mott's brigade comes up from United States Ford; Humphreys goes to the apex at Chandler's
enter("wadsworth", B("01:00"), N_ELY, *elys(N_ELY, (377, 4387)), (150, 4700), h=250)
enter("robinson", B("01:20"), N_ELY, *elys(N_ELY, (694, 4116)), (550, 4250), h=250)
enter("doubleday", B("05:00"), N_ELY, *elys(N_ELY, (500, 4600)), (750, 4650), h=250)
for id, p in (("ayres", (800, 3950)), ("burbank", (950, 3830)), ("orourke", (1162, 3736))): walk(id, B("01:30"), p, h=250, kmh=2.4)
for id, p in (("barnes", (2226, 2807)), ("mcquade", (1694, 3272)), ("stockton", (1263, 3453))): walk(id, B("01:00"), *road(MINERAL, last(id), CHANDLER), (1900, 2850), p, h=240, kmh=2.4)
for id, p in (("tyler", (2050, 3050)), ("allabach", (2219, 3164))): walk(id, B("01:00"), *road(MINERAL, last(id), (2842, 2915)), p, h=240, kmh=3.0)
enter("mott", B("00:40"), N_US, *DOWN_US, *road(ELYS, (1777, 2935), CROSS), *pike(CROSS, (1600, 1700)), (1300, 1650), h=270)
walk("huey", A("22:00"), (2350, 2950), h=180, kmh=4)
# the Confederates' night: Perry, Posey, Wright and Mahone close round from the furnace to the Plank Road, and McLaws's
# brigades to the right of it; Alexander finds places for the guns; Archer comes into line on McGowan's right. The
# night's moves the note does not time start together at 01:00, when the I Corps comes up, so that the night from
# about 02:00 to daylight is still and the time-lapse runs it (note 3.8)
walk("perry", B("00:30"), (3700, 700), DECKER, (2606, -245), (2097, -614), (1250, 200), h=20, kmh=2.4)
for id, p in (("posey", (1650, 250)), ("wright", (2100, 350)), ("mahone", (2600, 450)), ("kershaw", (3000, 650)), ("semmes", (3400, 720)), ("wofford", (3800, 900))):
    walk(id, B("01:00"), p, h=330 if id in ("posey", "wright", "mahone") else 300, kmh=2.4)
walk("archer", B("00:00"), *road(BROCK, P['brock_germanna'], P['brock_pike']), *pike(P['brock_pike'], (-542, 1775)), (-200, 1300), (700, 1050), h=60, kmh=3.0)
for id, p in (("alexander", (500, 1050)), ("pegram", (450, 1150))): walk(id, B("01:00"), (-300, 1500), p, h=90, kmh=2.4)
for id, p in (("hpjones", (650, 1880)), ("beckham", (500, 1900)), ("carter", (420, 1830))): walk(id, B("01:00"), *pike(last(id), p), h=90, kmh=2.4)
for id, p in (("colquitt", (-336, 997)), ("doles", (-343, 1354)), ("ramseur", (-349, 1638)), ("oneal", (-357, 2066)), ("iverson", (-364, 2398)),
              ("warren", (372, 1012)), ("paxton", (281, 1509)), ("jones", (548, 1680)), ("nicholls", (678, 2310)),
              ("lane", (805, 1662)), ("pender", (850, 2150)), ("mcgowan", (811, 1401))):
    walk(id, B("01:00"), p, h=90, kmh=2.4)
# The Union west face at daylight: Williams's division, the 3rd Maryland on the road; Carroll and Albright behind Hancock
for id, p in (("ruger", (1150, 1400)), ("ross", (1369, 1046)), ("knipe", (1476, 1604))): walk(id, B("01:00"), p, h=270 if id != "ross" else 240, kmh=2.4)
walk("carroll", B("01:00"), (2550, 2380), h=270, kmh=2.4); walk("albright", B("01:00"), (2650, 2250), h=270, kmh=2.4)
# ======== 3 May ========
# Daylight: Hooker orders Sickles to give up Hazel Grove for Fairview. Whipple leaves first, then Birney; Graham's
# brigade and Huntington's battery cover; Barlow rejoins his corps
for id, p, t in (("franklin", (1750, 1550), "05:00"), ("bowman", (1850, 1350), "05:05"), ("berdan", (1720, 1180), "05:10"), ("ward", (1950, 1600), "05:20"), ("hayman", (2000, 1300), "05:25"), ("birneyguns", (1640, 1250), "05:15")):
    walk(id, B(t), p, h=270, kmh=3.0)
walk("barlow", B("05:00"), FAIRVIEW, *pike(FAIRVIEW, CROSS), *elys(CROSS, (2190, 2537)), *road(MINERAL, CHANDLER, (4105, 3867)), h=120, kmh=3.4)
walk("devin", B("05:00"), (2300, 3050), h=180, kmh=5)
mv("huntington", B("05:00"), B("05:10"), (850, 1080), h=290)
# McGowan and Archer take an order to wheel for an order to attack; Stuart orders the whole line forward
charge("archer", B("06:00"), B("06:10"), (880, 1060), h=80)
fight("huntington", B("06:00"), B("06:11"), h=290, loss=20); back("huntington", B("06:11"), B("06:35"), (1640, 1650), h=270, loss=40)  # three guns lost
back("graham", B("06:05"), B("06:30"), (1800, 1150), h=270, loss=60)
charge("archer", B("06:20"), B("06:32"), (1250, 1050), h=90, loss=120); back("archer", B("06:33"), B("06:45"), (900, 1050), h=90, loss=80)  # sharply repulsed by Ross
fight("ross", B("06:20"), B("06:40"), loss=160, h=240)  # Lane breaks the 3rd Maryland at the road
charge("mcgowan", B("06:00"), B("06:15"), (1050, 1400), h=90); fight("mcgowan", B("06:15"), B("06:45"), loss=250)
fight("ruger", B("06:15"), B("06:45"), loss=150, h=270)
rout("mcgowan", B("06:46"), B("07:00"), (700, 1450), h=90, loss=200)                 # thrown back in disorder to Slocum's log works
charge("ruger", B("06:46"), B("07:05"), (950, 1400), h=270); back("ruger", B("07:10"), B("07:30"), (1150, 1400), h=270)
charge("lane", B("06:00"), B("06:20"), (1150, 1800), h=80); fight("lane", B("06:20"), B("07:15"), loss=250)
fight("mott", B("06:20"), B("07:30"), loss=150, h=270)
rout("lane", B("07:20"), B("07:40"), (720, 1750), h=90, loss=350)                   # struck in front by Mott and in flank by Ruger
charge("pender", B("06:00"), B("06:20"), (1150, 2250), h=80); fight("pender", B("06:20"), B("07:15"), loss=150)
charge("thomas", B("06:00"), B("06:25"), (1200, 2650), h=80); fight("thomas", B("06:25"), B("07:15"), loss=100)
fight("carr", B("06:20"), B("07:20"), loss=250, h=270); fight("revere", B("06:20"), B("07:20"), loss=150, h=270)
mv("heth", B("06:30"), B("06:50"), (750, 1950), h=90)
# thirty guns crown Hazel Grove as the sun lifts the mist; about twenty more fire from the Plank Road; Best has forty
for id, p in (("alexander", (871, 1025)), ("pegram", (820, 1130))): mv(id, B("06:45"), B("07:15"), p, h=60, state="firing")
for id in ("best", "birneyguns", "huntington", "muhlenberg"): fight(id, B("06:30"), B("09:00"), h=270 if id != "muhlenberg" else 220)
for id in ("hpjones", "beckham", "carter"): fight(id, B("06:00"), B("08:45"))
# Pender and Thomas turn Berry's left and his regiments break from the left; Pender is stopped at Hays's line; Thomas
# goes on and breaks Hays's right, and Hays is taken. Revere marches the Excelsior Brigade off the field
charge("pender", B("07:15"), B("07:35"), (1500, 2450), h=100); charge("thomas", B("07:15"), B("07:40"), (1700, 2500), h=120)
rout("carr", B("07:22"), B("07:40"), (1700, 2050), h=90, loss=150)
march_off("revere", B("07:30"), [(1484, 2405), (2101, 2615)] + NORTH((2190, 2537)), kmh=5)
fight("hays", B("07:20"), B("07:40"), loss=150, h=270); rout("hays", B("07:41"), B("08:00"), (2150, 2350), h=90, loss=250)
# French's counter-attack: Carroll's, then Albright's, charge west from the plain and drive Thomas and Pender back over
# Berry's works upon Slocum's log works and Jones's guns, which stop them with canister
charge("carroll", B("07:40"), B("08:15"), (1100, 2450), h=270); charge("albright", B("07:45"), B("08:15"), (1150, 2250), h=270)
rout("thomas", B("07:43"), B("08:15"), (1000, 2450), h=90, loss=250); rout("pender", B("07:43"), B("08:15"), (950, 2300), h=90, loss=200)
fight("carroll", B("08:15"), B("08:45"), loss=300); fight("albright", B("08:15"), B("08:45"), loss=100)
back("carroll", B("08:45"), B("09:05"), (1550, 2450), h=270, loss=60); back("albright", B("08:45"), B("09:05"), (1550, 2300), h=270, loss=40)
# Stuart's second line: Paxton's and Garnett's brigades go over the men lying behind Slocum's log works, get within 70
# yards of Ruger's line and break; Paxton and Garnett fall. Geary, raked from Hazel Grove, is ordered to draw back
charge("paxton", B("08:00"), B("08:15"), (1050, 1450), h=90, loss=150); back("paxton", B("08:16"), B("08:30"), (650, 1500), h=90, loss=100)
charge("jones", B("08:00"), B("08:15"), (1050, 1700), h=90, loss=150); back("jones", B("08:16"), B("08:30"), (680, 1700), h=90, loss=100)
charge("nicholls", B("08:00"), B("08:20"), (1150, 2250), h=90); fight("nicholls", B("08:20"), B("08:50"), loss=200); back("nicholls", B("08:50"), B("09:05"), (900, 2300), h=90, loss=60)
charge("warren", B("08:00"), B("08:25"), (1050, 1200), h=70); fight("warren", B("08:25"), B("09:40"), loss=250)
fight("ruger", B("07:40"), B("08:40"), loss=300, h=270)
for id, p in (("greene", (1700, 1000)), ("kane", (2100, 1200)), ("candy", (2350, 1300))): back(id, B("08:00"), B("08:20"), p, h=200, loss=150)
# Stuart's third line passes the second, most of which will not go forward. Ruger, out of ammunition, is relieved by
# Graham and marches off; Ramseur goes over the men in the log works; Doles breaks Ross's regiments, which are out of
# ammunition, and goes past the left of Best's guns toward Chancellorsville; the 5th and 26th Alabama and the 23rd North
# Carolina plant their flags inside the works north of the road and are driven out
walk("graham", B("08:20"), (1150, 1420), h=270, kmh=3.6)
march_off("ruger", B("08:45"), [(1600, 1600), (2200, 1750)] + NORTH(CROSS))
charge("ramseur", B("08:15"), B("08:45"), (950, 1450), h=90); fight("ramseur", B("08:45"), B("09:15"), loss=250)
fight("graham", B("08:45"), B("09:15"), loss=150)
charge("doles", B("08:15"), B("08:40"), (1100, 1050), (1400, 1100), h=80); charge("doles", B("08:41"), B("08:50"), (1900, 1250), h=60, loss=200)
rout("ross", B("08:40"), B("08:55"), (1650, 1350), h=60, loss=200); march_off("ross", B("09:00"), [(2200, 1750)] + NORTH(CROSS))
march_off("knipe", B("09:00"), [(1900, 1800), (2200, 1800)] + NORTH(CROSS))
back("doles", B("08:55"), B("09:20"), (1350, 1050), h=80, loss=100)
charge("oneal", B("08:15"), B("08:45"), (1560, 1700), h=90, loss=300); back("oneal", B("08:50"), B("09:15"), (1150, 2100), h=90, loss=200)
charge("iverson", B("08:15"), B("08:45"), (1100, 2350), h=90); fight("iverson", B("08:45"), B("09:30"), loss=200)
mv("colquitt", B("08:15"), B("08:45"), (750, 1150), h=90)
# About 9:00 the rest of Best's guns are forced off Fairview; Tyler goes in on French's right
for id, p in (("best", (2150, 1850)), ("birneyguns", (2100, 1700)), ("huntington", (2200, 1650))): back(id, B("09:00"), B("09:20"), p, h=270, loss=40)
walk("tyler", B("08:30"), (1367, 3004), h=230, kmh=3.6); fight("tyler", B("09:00"), B("09:45"), loss=250, h=230)
walk("mott", B("08:45"), (1700, 1700), h=270, kmh=3)
# about 9:15 a shot splits the pillar Hooker leans on; Graham's brigade breaks, Hayman's charge covers it; the Stonewall
# Brigade with the 30th North Carolina takes Fairview, the third time, and is driven back by Franklin's and Sewell's men
rout("graham", B("09:16"), B("09:35"), (1900, 1600), h=90, loss=200)
charge("hayman", B("09:10"), B("09:22"), (1550, 1350), h=270, loss=150); back("hayman", B("09:23"), B("09:40"), (1950, 1450), h=270)
charge("ramseur", B("09:16"), B("09:25"), (1150, 1450), h=90)
charge("paxton", B("09:15"), B("09:30"), (1550, 1500), h=90, loss=150); back("paxton", B("09:31"), B("09:45"), (1260, 1650), h=90, loss=100)
fight("franklin", B("09:15"), B("09:35"), loss=150); fight("mott", B("09:15"), B("09:35"), loss=150)
# Lee orders Archer forward with Doles's men; Anderson's brigades come over Geary's works from the south and join
# Jackson's corps; Sickles's line is forced out of the works of Fairview; the guns from Hazel Grove move up
for id, p in (("archer", (1290, 1030)), ("doles", (1450, 1150)), ("perry", (1500, 840)), ("posey", (1800, 675)), ("wright", (2200, 650)), ("mahone", (2500, 700)),
              ("kershaw", (2930, 890)), ("semmes", (3200, 1030)), ("wofford", (3500, 1400)), ("thomas", (850, 2200)), ("warren", (1250, 1250))):
    charge(id, B("09:45"), B("10:05"), p, h=30 if id in ("perry", "posey", "wright", "mahone") else 340 if id in ("kershaw", "semmes", "wofford") else 70, loss=60)
for id, p in (("alexander", (1640, 1350)), ("pegram", (1600, 1200))): mv(id, B("10:00"), B("10:30"), p, h=70, state="firing")
fight("greene", B("09:45"), B("10:00"), loss=80); fight("kane", B("09:45"), B("10:00"), loss=80); fight("candy", B("09:45"), B("10:00"), loss=60)
for i, id in enumerate(("greene", "kane", "candy")): march_off(id, plus(B("10:00"), 5 * i), [(2250, 1450), CROSS] + NORTH(CROSS))
for i, id in enumerate(("franklin", "bowman", "berdan", "ward", "hayman", "graham", "carr", "mott", "birneyguns", "huntington", "best", "muhlenberg", "huey")):
    march_off(id, plus(B("09:58"), 4 * i), [(2250, 1700), CROSS] + NORTH(CROSS))
# Hancock holds the crossroads alone, in two lines back to back, one facing west and one east, with 18 guns under fire
# from three sides; Meagher's brigade has come up from Scott's Ford
enter("meagher", B("08:00"), N_US, *DOWN_US, *road(ELYS, (1777, 2935), (2291, 2330)), (2550, 2050), h=90)
walk("zook", B("09:40"), (2200, 1850), h=270, kmh=3.6); walk("caldwell", B("09:40"), (2200, 1600), h=270, kmh=3.6)
for id in ("zook", "caldwell", "brooke", "meagher"): fight(id, B("10:00"), B("10:45"), loss=120)
fight("comstock", B("10:00"), B("10:30"))
back("comstock", B("10:31"), B("10:50"), (2190, 2537), (2150, 2650), h=210)
for id, p in (("albright", (2500, 3050)), ("carroll", (2300, 2950)), ("hays", (2650, 3050)), ("tyler", (2000, 3050))): walk(id, B("10:00"), p, h=200, kmh=3.0)
stand("brooke", B("10:46"), strength=carried("brooke", "strength") - 291)  # eight companies of the 27th Connecticut march into the enemy's lines
for id, p in (("caldwell", (2300, 2690)), ("zook", (2450, 2760)), ("brooke", (2600, 2830)), ("meagher", (2400, 2900))): back(id, B("10:47"), B("11:05"), (2190, 2537), p, h=200)
walk("allabach", B("10:40"), (2300, 2350), h=200, kmh=3.6, state="firing"); walk("allabach", B("11:20"), (2219, 3164), h=200, kmh=3.6)
walk("weed", B("08:00"), (2150, 2620), h=220, kmh=3.0); fight("weed", B("10:30"), B("12:30"), h=220)
# Lee rides to the burning house among his men; Jackson's corps and Anderson's division close round the crossroads
for id, p in (("iverson", (2150, 1680)), ("oneal", (1800, 1730)), ("ramseur", (1450, 1780)), ("doles", (1100, 1820)), ("pender", (900, 2050)),
              ("paxton", (2650, 1420)), ("jones", (2800, 1500)), ("warren", (2950, 1580)), ("nicholls", (2600, 1600)),
              ("archer", (1700, 1250)), ("perry", (1750, 1100)), ("posey", (2000, 1150)), ("wright", (2250, 1250)), ("mahone", (2550, 1300)),
              ("thomas", (1250, 2300)), ("heth", (1200, 2000)), ("lane", (1300, 1900)), ("mcgowan", (1300, 1550)), ("colquitt", (1200, 1250))):
    walk(id, B("10:45"), p, h=60, kmh=2.6)
# Sedgwick has taken Marye's Heights: McLaws is sent east by the Turnpike
for i, id in enumerate(("wofford", "semmes", "kershaw")): march_off(id, plus(B("12:30"), 6 * i), [(3600, 1100)] + pike((3600, 1100), E_TP) + [E_TP])

for id in KEYS:
    if sec(KEYS[id][-1]["t"]) < sec(END): keys(id, [K(END, last(id))])

# ---- Union losses (note section 4): a brigade's own figure from the return where the note gives one; otherwise the
# corps's 1 to 3 May loss, less those brigades and its guns, shared among its other brigades that fight here in
# proportion to strength. The moves above set when each unit loses men; this scales them to these totals. The I Corps
# (135) never fights here, so its loss is not shown. The guns keep the small losses set above.
BRIGADE_LOSS = {"vongilsa": 264, "mclean": 692, "buschbeck": 481, "knipe": 452, "ross": 499, "ruger": 614}
CORPS_LOSS = {  # the return, OR p. 185
    2412: "vongilsa mclean buschbeck barlow schimmelfennig krzyzanowski dieckmann dilger wiedrich",
    4119: "graham ward hayman carr revere mott franklin bowman berdan birneyguns huntington",
    2822: "knipe ross ruger candy kane greene best muhlenberg",
    1815: "caldwell meagher zook brooke carroll hays albright comstock",
    700: "barnes mcquade stockton ayres burbank orourke tyler allabach weed",
    141: "huey devin",
}
def lost(id): return BASE[id][6] - carried(id, "strength")
def fought(id): return any(k.get("state") in ("firing", "charge") for k in KEYS[id])
def set_loss(id, n):  # scale the unit's falls in strength so that it loses n men in all, at the same moments
    s0, d, ks = BASE[id][6], lost(id), KEYS[id]
    if d:
        for k in ks:
            if "strength" in k: k["strength"] = s0 - round((s0 - k["strength"]) * n / d)
        return
    i = max(j for j, k in enumerate(ks) if k.get("state") in ("firing", "charge")) + 1  # no loss set: it falls in its last fight
    for k in ks[i:]:
        if "strength" in k or k is ks[i]: k["strength"] = s0 - n
for total, ids in CORPS_LOSS.items():
    ids = ids.split(); guns = [i for i in ids if BASE[i][5] == "artillery"]
    share = [i for i in ids if i not in BRIGADE_LOSS and i not in guns and fought(i)]
    left = total - sum(BRIGADE_LOSS.get(i, 0) for i in ids) - sum(lost(i) for i in guns)
    men = sum(BASE[i][6] for i in share); exact = {i: left * BASE[i][6] / men for i in share}
    target = {i: math.floor(v) for i, v in exact.items()}
    for i in sorted(share, key=lambda i: exact[i] - target[i], reverse=True)[:left - sum(target.values())]: target[i] += 1
    for i, n in {**{i: BRIGADE_LOSS[i] for i in ids if i in BRIGADE_LOSS}, **target}.items(): set_loss(i, n)
    assert sum(lost(i) for i in ids) == total, (ids[0], sum(lost(i) for i in ids), total)
for id in KEYS:  # strength only falls
    s = [k["strength"] for k in KEYS[id] if "strength" in k]
    assert all(a >= b for a, b in zip(s, s[1:])), (id, s)

# ---- assemble and check ----
units = []
TOP = {"infantry": 6, "riflemen": 6, "artillery": 6, "cavalry": 15}  # km/h, the fastest any leg may go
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
    for k in ks:
        state = k.get("state", state)
        assert state == "hidden" or on_land((k["x"], k["y"])), (id, k["t"], (k["x"], k["y"]), "off the map or off the land")
    if type in ("infantry", "riflemen") and id not in ("wadsworth", "robinson", "doubleday"): extra = dict(ranks=4, **extra)  # brigades in two lines of regiments
    units.append(dict(id=id, side=side, name=name, short=short, commander=commander, type=type, strength=strength, keys=ks, **extra))

# the fires of 3 May: the Chancellor house, set alight by shells, and the woods west of Fairview (±300 m)
features += [dict(type="smoke", at=list(P['chancellor']), rate=1.2, spread=40, **{"from": B("10:30"), "until": END}),
             dict(type="smoke", at=[1100, 1650], rate=0.8, spread=300, **{"from": B("10:00"), "until": END})]

# Chapters: (time, title, text, camera centre, metres across, playback speed, clock time the sources record or None).
# Where the reports' clocks differ, Bigelow's time is taken, as the note does, and the caption gives the others.
CHAPTERS = [
    (A("05:00"), "Lee divides his army", "Hooker marched three corps up the Rappahannock and over the Rapidan, and by the afternoon of 30 April 50,000 men and 108 guns were at Chancellorsville, a brick tavern at a crossroads in the Wilderness, a dense forest filled with a tangled undergrowth. On 1 May his columns met Lee's east of the house and were ordered back. 'I have got Lee just where I want him; he must fight me on my own ground.' That night Lee and Jackson sat on discarded Federal cracker boxes where the Furnace Road leaves the Plank Road, and about midnight Stuart brought word that the Union right was 'in the air'. Before dawn they decided to turn it: Jackson takes his corps, about 30,000 men, round the Union army, and Lee holds the front with about 14,000.", [500, 500], 9600, 300, None),
    (A("07:00"), "The last meeting", "Colquitt's brigade took up the march from Aldrich's about half past five, by Bigelow's account; Rodes says eight. Rodes's division leads, then Colston's, then A. P. Hill's, each with its guns and wagons behind it, and the 2nd Virginia Cavalry in front. Two hours after sunrise Lee, standing by the roadside, watches the head of the column march by and exchanges with Jackson the last words ever to pass between them. The roads are wet enough to be easy to the feet and free from dust. The weather is fine but very warm for men in a marching column shut in by dense wood on either side.", [2700, 0], 3000, 300, "7 AM"),
    (A("08:00"), "The furnace", "About eight the column begins to cross the high open ground east of Scott's Run, near Catharine Furnace, in sight of Hazel Grove, where Birney's lookouts sit in the trees. Colquitt leaves the 23rd Georgia at the furnace to guard the flank of the column. Here the Furnace Road turns south, away from the Union line. About ten, and again about eleven, Sims's battery fires on the column from Hazel Grove at a mile and a quarter, and the troops go past the open ground at the double-quick.", [1400, 0], 3800, 300, "about 8 AM"),
    (A("09:30"), "Hooker warns Howard", "Hooker to Howard: 'We have good reason to suppose that the enemy is moving to our right. Please advance your pickets.' Howard's XI Corps holds the right of the army along the Turnpike, from Dowdall's Tavern to the Talley farm, its pits facing south; at its end only von Gilsa's two regiments and two guns face west. At 10.50 Howard reports to Hooker that from Devens's headquarters they can see a column of infantry moving westward on a road on a ridge 1½ to 2 miles south, and that he is taking measures to resist an attack from the west.", [-900, 600], 5200, 300, "9:30 AM"),
    (A("10:15"), "Left on the Brock Road, right into the woods", "About a quarter past ten, by this replay's reckoning, the head of the column reaches the Brock Road, turns left, south, for 450 m, and then right into a woods road: twice it turns away from the Union line, first at the furnace, then at the Brock Road. The park's two Jackson Trail roads are taken here for the route of 1863, by their names and their length: 11.4 miles from Aldrich's to the line Jackson formed, against the record's 'about 12 miles'. There is suffering for want of water and food, and men of the 27th Georgia fall out of the ranks exhausted, some fainting.", [-1300, -2600], 4200, 300, None),
    (A("12:30"), "Sickles goes for the wagons", "About noon Hooker orders Sickles to 'advance cautiously toward the road, followed by the enemy, and harass the movement as much as possible'. About half past twelve Hayman's brigade, covered by skirmishers from Berdan's and its own, pushes across Scott's Run toward the furnace; Graham follows, then Ward. Anderson has sent Posey's brigade to dislodge them, and about one its pickets are driven in. The column's guns and wagons are passing the furnace now, and its rear brigades, Thomas's and Archer's, are still to come.", [1300, -200], 3600, 120, "about 12:30 PM"),
    (A("13:30"), "Burton's farm", "About one the 2nd Virginia Cavalry, leading the column, nears the Orange Plank Road and sees a Federal vidette. Jackson rides with Fitzhugh Lee to the high ground of Burton's farm and sees a line of entrenchments along the Turnpike, and behind them soldiers in groups, laughing, chatting and smoking. 'Tell General Rodes to move across the Plank Road and halt when he gets to the old Turnpike.' About two the march goes on up the Brock Road, and Paxton's Stonewall Brigade and two of Alexander's batteries are left on the Plank Road.", [-2700, 1500], 4200, 120, "between 1 and 2 PM"),
    (A("14:45"), "'For God's sake, make disposition to receive him'", "By half past two the 5th Alabama, at the head of Jackson's infantry, has reached the Turnpike and followed it east toward Luckett's; Lee says four, the park three. Jackson writes to Lee: 'The enemy has made a stand at Chancellor's, which is about 2 miles from Chancellorsville. I hope as soon as practicable to attack.' On von Gilsa's picket line Maj. Owen Rice sends back: 'A large body of the enemy is massing in my front. For God's sake, make disposition to receive him!' Von Gilsa takes it to Howard and is repulsed with taunts. At the furnace Archer turns back with his own brigade and Thomas's to guard the trains.", [-2900, 2600], 3600, 120, "2:45 PM"),
    (A("16:00"), "Three lines at Luckett's; Barlow marches away", "Rodes's division is formed in line of battle about four, in the woods astride the Turnpike, perpendicular to it and about a mile on each side: Iverson, O'Neal, Doles and Colquitt from left to right, with Blackford's sharpshooters 400 yards in front. Colston's division forms 100 yards behind it, and Hill's comes up as a third line. At four Howard is ordered to send a brigade to Sickles and goes himself with Barlow's, the only reserve of the XI Corps. Williams's division leaves its works for Birney's left, and a gap about a mile wide opens beside Howard. On the Turnpike east of Chancellorsville Wofford's brigade has attacked Hancock's picket line under Miles for about an hour.", [-2300, 2400], 4400, 120, "4 PM"),
    (A("17:15"), "'Are you ready, General Rodes?'", "Jackson to Rodes: 'Are you ready?' 'Yes.' At 5.15, by Rodes's report, the word is given to move forward; Colston says six precisely, Lee and Howard about six. Bigelow counts about 26,500 men going in, in lines two miles wide, and deer and rabbits run ahead of them through the Union camps. Doles strikes von Gilsa at the angle, sends two regiments round the position and charges without halting; the two guns there are taken, and von Gilsa's men fire three rounds and break. On the right Colquitt halts for a small body of cavalry on his flank, and Ramseur and Paxton behind him must halt too: thirteen regiments, Bigelow says, out of the fight.", [-2300, 2500], 2800, 30, "5:15 PM"),
    (A("18:00"), "Talley's and the church", "McLean's brigade makes a line at Talley's facing west and is enveloped by three brigades; Devens's four guns are taken without firing. The 75th Ohio changes front alone and holds for ten minutes; its colonel is killed, its adjutant wounded and 150 of its men struck down. In about an hour Jackson wrecks Devens's division and takes the Talley farm and Howard's second line at the Hawkins farm, and Howard, a flag under the stump of his arm, tries to rally them. Schurz's line from the church round Dowdall's and north by Hawkins's stands for about twenty minutes, and about half past six Jackson's men plant their colours on it. Far to the south, at the railroad cut, the 23rd Georgia lays down its arms: 26 officers and 250 men.", [-1400, 2150], 2200, 60, "6 PM"),
    (A("18:45"), "The Buschbeck line", "East of Dowdall's Tavern Buschbeck's four regiments, parts of Schurz's and fragments of Devens's, with Dilger's guns, stand in a shallow shelter trench facing west: Bigelow puts the whole force at 4,000 men. At the Chancellor house Hooker hears the guns, and Capt. Russell, with a glass: 'My God, here they come!' Meade sends Sykes at the double-quick to cover the Ely's Ford Road. At a quarter to seven the 8th Pennsylvania Cavalry leaves Hazel Grove for the Plank Road, knowing nothing of the rout. The sun set at 6.52, and about ten past seven the Buschbeck line, the last of the XI Corps, is taken; Hamlin says the fighting there did not last over twenty minutes, Hooker an hour.", [-450, 2150], 2000, 60, "6:45 PM"),
    (A("19:15"), "Dusk: the halt, the cavalry, the guns at Hazel Grove", "Rodes's right is entangled in an abatis near the Union works east of Dowdall's, and in the confusion and darkness the advance halts about a quarter past seven. Hooker sends Berry: 'throw your men into the breach; receive the enemy on your bayonets'. Birney, Whipple and Williams are called back from the furnace. The 8th Pennsylvania Cavalry meets Confederates on its track, gallops to the Plank Road, turns left into a murderous volley and breaks east through the woods to Fairview. At Hazel Grove a stampede of wagons, cattle and men runs through the guns, and then 22 guns firing canister drive back a regiment that comes out of the woods. Buschbeck reaches Fairview with about 1,000 men; the XI Corps has lost nine of its 36 guns.", [700, 1550], 2400, 60, "7:15 PM"),
    (A("21:00"), "Jackson shot", "The moon is full. Hill's division has come up the road, and Lane's brigade has deployed on either side of it just in advance of Slocum's log works. 'Push right ahead, Lane; right ahead,' Jackson tells him, and to Hill: 'Press them; cut them off from the United States Ford, Hill; press them.' Jackson rides out in front of Lane's line with Hill and his staff to listen, turns back and leaves the road for the woods on its north side. Firing breaks out on the skirmish line, and the 18th North Carolina, warned of cavalry, fires at the horsemen not more than 20 paces away. Jackson receives three balls at once, two in the left arm. At half past nine Best's guns at Fairview fire canister down the road by the light of the moon; the litter is dropped twice, and A. P. Hill is hit soon after. To Pender: 'You must hold your ground, General Pender.'", [1000, 1850], 1800, 60, "9 PM"),
    (A("23:45"), "Sickles's midnight attack; Stuart takes command", "Between twelve and one Sickles attacks from Hazel Grove toward the Plank Road with Ward's and Hayman's brigades, bayonets fixed and muskets uncapped. Lane: 'Sickles' command rushed upon us.' The right of the attack charges a XII Corps battery, and Williams's and Berry's lines fire on it; it retakes a gun and three caissons and falls back. Stuart has come from Ely's Ford and taken command of Jackson's corps, and McGowan forms on Lane's right. In the night the I Corps comes up along Hunting Run and Hooker's last line is laid out behind the army. At three Lee writes to Stuart: 'Endeavor, therefore, to dispossess them of Chancellorsville, which will permit the union of the whole army.'", [1000, 1600], 1800, 120, "midnight"),
    (B("05:00"), "Hooker gives up Hazel Grove", "At daylight Hooker rides to Hazel Grove and orders Sickles to give it up and fall back to Fairview: Whipple's division leaves first, then Birney's, with Graham's brigade and Huntington's battery covering. Barlow rejoins the XI Corps, now in the V Corps' old line on the Mineral Spring Road. Stuart has Heth's division in front, Colston's second and Rodes's third, about 1,300 yards deep; Archer has come into line on the right before dawn. Bigelow counts about 21,500 Union infantry at Fairview and Hazel Grove against Stuart's 26,500. A mist lies over the field.", [1100, 1450], 2000, 60, "daylight"),
    (B("06:00"), "Stuart's first line; Archer on Hazel Grove", "Lane begins a wheel to straighten the line, and McGowan and Archer take the order for one to attack and go straight forward; Stuart orders the whole line to advance. Hancock puts it at half past five, Rodes at six. Archer's brigade comes through a dense pine thicket onto the open field at Hazel Grove and takes the rear guard's guns, three of them from Huntington's batteries, then turns against Ross's line and is sharply repulsed. McGowan, after a musketry duel of about half an hour with Ruger, is thrown back in disorder to Slocum's log works. Lane breaks the 3rd Maryland at the road and takes a gun, and two New Jersey regiments of Mott's brigade stop him.", [1000, 1450], 1600, 60, "about 6 AM"),
    (B("07:26"), "Thirty guns; Berry killed; French's charge", "As the sun lifts the mist, Stuart sees that Hazel Grove is a fine place for guns and orders thirty there; they enfilade the southern front of the XII Corps, about twenty more fire from the Plank Road, and Best has forty at Fairview. Crossing the road to speak to Mott, Berry is shot from a tree by a sharpshooter and dies at 7.26. Pender and Thomas turn his left and his regiments break one after another; Thomas goes on, breaks Hays's right and takes Hays prisoner. Then French's division charges west from the plain, Carroll's western regiments first, and drives Thomas and Pender back over the works: Stuart's first line is completely shattered. Revere marches the larger part of nine regiments off the field to United States Ford.", [1400, 2000], 1800, 60, "7:26 AM"),
    (B("08:00"), "The second and third lines; flags on Fairview", "About eight the Stonewall Brigade and Garnett's go over McGowan's and Lane's men lying six and eight deep behind Slocum's log works, get within 70 yards of Ruger's line and break; Paxton and Garnett both fall. Geary, raked from Hazel Grove, is ordered to draw back. Rodes's division, the third line, passes the second, most of which will not go forward, and O'Neal is wounded. Ruger, out of ammunition after three hours and three assaults, is relieved by Graham and marches off. Doles breaks Ross's regiments, which have no ammunition left, and goes past the left of Best's guns toward Chancellorsville. The 5th and 26th Alabama and the 23rd North Carolina plant their flags inside the works at Fairview and are driven out.", [1250, 1550], 1600, 60, "about 8 AM"),
    (B("09:15"), "The pillar; Fairview lost", "About nine the last of Best's guns, short of ammunition and under fire from the infantry on their right, leave Fairview; requests for ammunition get the impatient reply 'I can't make ammunition.' A solid shot splits the porch pillar of the Chancellor house that Hooker is leaning on; stunned, he rides to Chandler's, and at half past nine hands the army to Couch with orders to withdraw it. Graham's brigade breaks and Hayman's charge covers it. The Stonewall Brigade and the 30th North Carolina take Fairview, the third time, and Franklin's and Sewell's men drive them back. Then Lee sends Archer forward, Anderson's brigades come over Geary's works from the south, and Sickles's line is forced out of Fairview. Lee: 'By 10 a.m. we were in full possession of the field.'", [1650, 1400], 1800, 60, "about 9:15 AM"),
    (B("11:00"), "The crossroads given up; Lee at the burning house", "Hancock has held the crossroads alone, his division in two lines back to back, one facing west and one east, with 18 guns under fire from three sides; by eleven his withdrawal is complete. Shells set the Chancellor house on fire: nineteen women and children are brought out of the cellar and run across the field to the Union line, and the woods burn with the wounded in them. Eight companies of the 27th Connecticut march into the enemy's lines by mistake. Lee rides to the burning house among his men to one long, unbroken cheer, and answers a note from Jackson: 'Could I have directed events, I should have chosen, for the good of the country, to be disabled in your stead.' Then word comes that Sedgwick has taken Marye's Heights, and McLaws is sent east. Hooker recrossed the river on the night of 5 May; Jackson died on 10 May.", [2300, 2000], 2400, 60, "11 AM"),
]
# Each chapter as the narrator speaks it (docs/specs/narration.md, Period scripts): a spoken documentary story in the
# grave, unhurried voice of a Civil War veteran speaking from memory, grounded in the battle's record without reciting
# every brigade roster or footnote from `text`.
# Chapters whose line waits for the line before to end, so it is not cut off (docs/specs/narration.md, The line and
# its chapter). Their title and caption wait with it; the map does not.
JOINED = set()
# Chapters whose script is cut to fit their time on screen: it may leave facts out, never add one.
BRIEF = {"The last meeting", "The furnace", "Hooker warns Howard", "Left on the Brock Road, right into the woods",
         "Three lines at Luckett's; Barlow marches away"}

NARRATION = {
    "Lee divides his army": "Hooker had marched fifty thousand men over the rivers to Chancellorsville, a brick tavern at a crossroads in the Wilderness, a dense forest of tangled undergrowth. \"I have got Lee just where I want him,\" he said. That night, Stuart brought word that the Union right was \"in the air.\" Before dawn, Lee and Jackson made their gamble. Jackson would take about thirty thousand men clear round the Union army, and Lee would hold the front with about fourteen thousand.",
    "The last meeting": "Two hours after sunrise, Lee stood by the roadside and watched the column go by. He and Jackson spoke for the last time.",
    "The furnace": "About eight, the column crossed open ground near Catharine Furnace, in sight of Birney's lookouts in the trees at Hazel Grove. There the road turned south, away from the Union line.",
    "Hooker warns Howard": "Hooker warned Howard: \"We have good reason to suppose that the enemy is moving to our right.\"",
    "Left on the Brock Road, right into the woods": "At the Brock Road, the column turned south, and then right into a woods road. Twice now it had turned away from the Union line. Men fell out of the ranks, exhausted, for want of water and food.",
    "Sickles goes for the wagons": "About noon, Hooker ordered Sickles to harass the movement. Sickles's brigades pushed south across Scott's Run toward the furnace, just as Jackson's guns and wagons were passing it.",
    "Burton's farm": "About one, Jackson rode with Fitzhugh Lee to the high ground of Burton's farm. Below lay a line of entrenchments along the Turnpike, and behind them soldiers in groups, laughing, chatting and smoking. Jackson sent back: \"Tell General Rodes to move across the Plank Road and halt when he gets to the old Turnpike.\"",
    "'For God's sake, make disposition to receive him'": "By half past two, the head of Jackson's infantry had reached the Turnpike and turned east along it. Howard's line faced south; at its western end, only two regiments and two guns faced west. On von Gilsa's picket line, Major Owen Rice sent back: \"A large body of the enemy is massing in my front. For God's sake, make disposition to receive him!\" Von Gilsa took it to Howard, and was sent away with taunts.",
    "Three lines at Luckett's; Barlow marches away": "By four, Rodes's division stood in line of battle in the woods astride the Turnpike, a mile on each side of it, with Colston's behind and Hill's coming up as a third line. At four, Howard was ordered to send a brigade to Sickles, and went himself with Barlow's, the only reserve his corps had.",
    "'Are you ready, General Rodes?'": "Jackson turned to Rodes. \"Are you ready?\" \"Yes.\" About a quarter past five, the word was given. Some twenty-six thousand men went forward in lines two miles wide, and deer and rabbits ran ahead of them through the Union camps. Doles struck von Gilsa at the angle and went round it. Von Gilsa's men fired three rounds, and broke.",
    "Talley's and the church": "Union brigades tried to change front to meet the blow from the west, and were overrun one after another. The Seventy-fifth Ohio turned alone and held for ten minutes, losing its colonel and a hundred and fifty men. In about an hour, Jackson wrecked Devens's division, while Howard, a flag under the stump of his arm, tried to rally them. Schurz's line by the church stood about twenty minutes. About half past six, Jackson's men planted their colours on it.",
    "The Buschbeck line": "East of Dowdall's Tavern, Buschbeck's regiments and the fragments of the corps, with Dilger's guns, made a last stand in a shallow trench facing west. At the Chancellor house, Hooker heard the guns, and an officer with a glass called out: \"My God, here they come!\" About ten past seven, after sunset, the Buschbeck line, the last of Howard's corps, was taken.",
    "Dusk: the halt, the cavalry, the guns at Hazel Grove": "In the confusion and darkness, Rodes's men tangled in the felled trees before the Union works, and about a quarter past seven the advance halted. Hooker sent Berry forward: \"throw your men into the breach; receive the enemy on your bayonets.\" At Hazel Grove, a stampede of wagons, cattle and men ran through the Union guns, and then twenty-two guns firing canister drove back a regiment that came out of the woods.",
    "Jackson shot": "The moon was full. Hill's division came up the road, and Lane's brigade deployed on either side of it. \"Press them,\" Jackson told Hill; \"cut them off from the United States Ford, Hill; press them.\" He rode out in front of Lane's line to listen, then turned back into the woods north of the road. Firing broke out on the skirmish line, and the Eighteenth North Carolina, warned of cavalry, fired at the horsemen not more than twenty paces away. Jackson was struck by three balls at once, two in the left arm. As he was carried off, Union canister swept down the road by the light of the moon. The litter was dropped twice, and A. P. Hill was hit soon after.",
    "Sickles's midnight attack; Stuart takes command": "Between twelve and one, Sickles struck from Hazel Grove toward the Plank Road, with bayonets fixed and muskets uncapped. In the dark, Union lines fired into his men too, and the attack fell back. Stuart had come up and taken command of Jackson's corps. Behind the Union army, Hooker's last line was laid out in the night. At three, Lee wrote to Stuart: \"Endeavor, therefore, to dispossess them of Chancellorsville, which will permit the union of the whole army.\"",
    "Hooker gives up Hazel Grove": "At daylight, Hooker rode to Hazel Grove and ordered Sickles to give it up and fall back to Fairview. Stuart had three divisions in line, one behind another, about twenty-six thousand men. A mist lay over the field.",
    "Stuart's first line; Archer on Hazel Grove": "Stuart ordered the whole line forward. Archer's brigade came through a dense pine thicket onto the open field at Hazel Grove, as the Union rear guard was leaving it, and took three of its guns. Elsewhere the first line was thrown back. McGowan, after half an hour's musketry with Ruger, fell back in disorder to the log works.",
    "Thirty guns; Berry killed; French's charge": "As the sun lifted the mist, Stuart saw that Hazel Grove was a fine place for guns, and ordered thirty there. They raked the Union line from the flank, while Best had forty at Fairview. Berry was shot from a tree by a sharpshooter, and died at seven twenty-six. Then French's division charged and drove the Confederates back over the works. Stuart's first line was shattered.",
    "The second and third lines; flags on Fairview": "About eight, the Stonewall Brigade went in over men lying six and eight deep behind the log works, got within seventy yards of the Union line, and broke; Paxton fell. Rodes's division, the third line, passed the second. Ruger's men, out of ammunition after three hours and three assaults, were relieved. Three Confederate regiments planted their flags inside the works at Fairview, and were driven out.",
    "The pillar; Fairview lost": "About nine, the last of Best's guns, short of ammunition, left Fairview. At the Chancellor house, a solid shot split the porch pillar Hooker was leaning on. Stunned, he rode to Chandler's, and at half past nine handed the army to Couch, with orders to withdraw it. Fairview was taken a third time, and lost again. Then Lee sent Archer forward, Anderson's brigades came over the works from the south, and Sickles's line was forced out. Lee wrote: \"By ten a.m. we were in full possession of the field.\"",
    "The crossroads given up; Lee at the burning house": "Hancock had held the crossroads alone, his division in two lines back to back, under fire from three sides. By eleven, he too was gone. Shells set the Chancellor house on fire, and the woods burned with the wounded in them. Lee rode up to the burning house among his men, to one long, unbroken cheer. A note came from Jackson, and Lee answered it: \"Could I have directed events, I should have chosen, for the good of the country, to be disabled in your stead.\" On the night of the fifth, Hooker recrossed the river. Five days later, Jackson died.",
}
assert set(NARRATION) == {c[1] for c in CHAPTERS}, "every chapter has a narration script, and no script lacks a chapter"
assert JOINED <= set(NARRATION) and BRIEF <= set(NARRATION), "a joined or brief title that is not a chapter"
# Cues (ADR-0038): words of a chapter's line tied to the moment of the action they name, a sound, or both, in the order
# they are spoken. `at` is the words, and the cue's moment is the first of them. `t` is the time of the action, a key of
# `unit` above: while the line is read, the clock follows the voice to it. `sound` says what is heard, and `take` is the
# library take that stands in for it until Dave auditions it. A charge needs no take: the held layers play it.
# Moved to the narrator's order, all reconstructed or inferred in the note: Barlow's start (16:00 to 16:05), Doles at the
# angle and von Gilsa's break (17:30 and 17:34 to 17:25 and 17:29), Schurz's change of front (17:55 to 18:00), the halt
# east of Dowdall's (19:35 to 19:22), the canister at Hazel Grove (19:30 to 19:33), the shots at Jackson (21:10 to 21:15,
# the record's time), Sickles's fall back (00:25 to 00:20), Archer at Hazel Grove and Huntington's loss (06:15 and 06:13 to
# 06:10 and 06:11), Thomas's and Pender's rout (07:45 to 07:43) and Sickles leaving Fairview (10:00 to 09:58); and the
# chapters "Dusk" (19:30 to 19:15, the recorded halt), "Jackson shot" (21:15 to 21:00, Jackson to Lane and Hill), the
# midnight attack (00:00 to 23:45, the record's start) and "The second and third lines" (08:30 to 08:00, the second line).
def cue(at_, t=None, unit=None, state=None, sound=None, take=None):
    c = dict(at=at_, t=t, unit=unit, state=state, sound=sound, take=f"percussion/{take}.m4a" if take and "/" not in take else take)
    return {k: v for k, v in c.items() if v is not None}
CUES = {
    "The last meeting": [cue("watched the column go by", A("07:25"), "doles", "column")],
    "The furnace": [cue("the column crossed open ground", A("08:01"), "colquitt", "column"), cue("the road turned south", A("08:15"), "colquitt", "column")],
    "Left on the Brock Road, right into the woods": [cue("the column turned south", A("10:15:30"), "colquitt", "column"),
                                                     cue("right into a woods road", A("10:28:30"), "colquitt", "column")],
    "Sickles goes for the wagons": [cue("brigades pushed south", A("12:31"), "hayman", "column"),
                                    cue("guns and wagons were passing it", A("12:35"), "reserve", "column")],
    "Burton's farm": [cue("move across the Plank Road", A("14:00:30"), "colquitt", "column")],
    "'For God's sake, make disposition to receive him'": [cue("turned east along it", A("14:46"), "colquitt", "column")],
    "Three lines at Luckett's; Barlow marches away": [cue("Hill's coming up", A("16:02"), "heth", "column"),
                                                      cue("went himself with Barlow's", A("16:05:30"), "barlow", "column")],
    "'Are you ready, General Rodes?'": [cue("the word was given", A("17:15"), "doles", "charge"), cue("went forward", A("17:16"), "oneal", "charge"),
                                        cue("Doles struck von Gilsa", A("17:25"), "doles", "firing"),
                                        cue("fired three rounds", A("17:27"), "vongilsa", "firing", sound="von Gilsa's two regiments firing", take="common/volley-4.m4a"),
                                        cue("and broke", A("17:29"), "vongilsa", "rout")],
    "Talley's and the church": [cue("tried to change front", A("18:00:30"), "schimmelfennig", "column"),
                                cue("The Seventy-fifth Ohio turned alone", A("18:02"), "mclean", "firing", sound="a regiment's musketry, holding", take="common/volley-5.m4a"),
                                cue("Jackson wrecked Devens's division", A("18:10"), "mclean", "rout"),
                                cue("Schurz's line by the church stood", A("18:14"), "schimmelfennig", "firing"),
                                cue("planted their colours", A("18:30"), "schimmelfennig", "rout")],
    "The Buschbeck line": [cue("Dilger's guns", A("18:46"), "dilger", "firing", sound="Dilger's guns firing down the road", take="gun-4"),
                           cue("Hooker heard the guns", sound="guns far off to the west", take="heavy-3"),
                           cue("the Buschbeck line, the last", A("19:10"), "buschbeck", "retreat")],
    "Dusk: the halt, the cavalry, the guns at Hazel Grove": [cue("the advance halted", A("19:22"), "oneal", "line"),
                                                             cue("twenty-two guns firing canister", A("19:33"), "huntington", "firing", sound="twenty-two guns firing canister", take="gun-5")],
    "Jackson shot": [cue("Hill's division came up", A("21:01"), "heth", "column"),
                     cue("Firing broke out", A("21:15"), "lane", "firing", sound="scattered shots on the skirmish line", take="scatter-3"),
                     cue("fired at the horsemen", A("21:16"), "lane", "firing", sound="a regiment's volley at twenty paces", take="common/volley-7.m4a"),
                     cue("Union canister swept down the road", A("21:30"), "best", "firing", sound="guns firing canister down the road", take="gun-1")],
    "Sickles's midnight attack; Stuart takes command": [cue("Sickles struck from Hazel Grove", A("23:46"), "ward", "charge"),
                                                        cue("Union lines fired into his men", B("00:05"), "knipe", "firing", sound="musketry in the dark woods", take="common/volley-7.m4a"),
                                                        cue("the attack fell back", B("00:20"), "ward", "retreat"),
                                                        cue("Hooker's last line was laid out", B("01:01"), "wadsworth", "column")],
    "Hooker gives up Hazel Grove": [cue("fall back to Fairview", B("05:05"), "bowman", "column")],
    "Stuart's first line; Archer on Hazel Grove": [cue("ordered the whole line forward", B("06:00:20"), "mcgowan", "charge"),
                                                   cue("onto the open field", B("06:10"), "archer", "firing"),
                                                   cue("rear guard was leaving", B("06:11"), "huntington", "retreat"),
                                                   cue("half an hour's musketry", sound="a musketry duel", take="common/volley-1.m4a"),
                                                   cue("fell back in disorder", B("06:46"), "mcgowan", "rout")],
    "Thirty guns; Berry killed; French's charge": [cue("raked the Union line", B("07:27"), "alexander", "firing", sound="thirty guns firing from Hazel Grove", take="gun-2"),
                                                   cue("shot from a tree", sound="a sharpshooter's single shot", take="scatter-1"),
                                                   cue("French's division charged", B("07:40"), "carroll", "charge"),
                                                   cue("drove the Confederates back", B("07:43"), "thomas", "rout", sound="musketry as French's men drive them", take="common/volley-5.m4a"),
                                                   cue("first line was shattered", B("07:46"), "pender", "rout")],
    "The second and third lines; flags on Fairview": [cue("the Stonewall Brigade went in", B("08:01"), "paxton", "charge"),
                                                      cue("within seventy yards", sound="Ruger's volley at seventy yards", take="common/volley-4.m4a"),
                                                      cue("and broke", B("08:16"), "paxton", "retreat"),
                                                      cue("Rodes's division", B("08:17"), "oneal", "charge"),
                                                      cue("were relieved", B("08:45"), "ruger", "column"),
                                                      cue("planted their flags", B("08:46"), "oneal", "firing"),
                                                      cue("driven out", B("08:50"), "oneal", "retreat", sound="the volleys that drive them out", take="common/volley-7.m4a")],
    "The pillar; Fairview lost": [cue("left Fairview", B("09:16"), "best", "retreat"),
                                  cue("a solid shot split", sound="a solid shot striking the porch pillar", take="crack-1"),
                                  cue("Fairview was taken", B("09:30"), "paxton", "firing"),
                                  cue("sent Archer forward", B("09:45"), "archer", "charge"),
                                  cue("Anderson's brigades came over", B("09:46"), "perry", "charge"),
                                  cue("Sickles's line was forced out", B("09:58"), "franklin", "column")],
    "The crossroads given up; Lee at the burning house": [cue("he too was gone", B("11:01"), "caldwell", "retreat"),
                                                          cue("Shells set the Chancellor house on fire", sound="shells bursting around the house", take="heavy-2"),
                                                          cue("unbroken cheer", sound="one long cheer from the army", take="common/cheer-3.m4a")],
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
assert len(events) == 21 and [sec(e["t"]) for e in events] == sorted(sec(e["t"]) for e in events)
OUTCOME = {"result": "A Confederate victory: Jackson's flank attack routed the XI Corps, and on 3 May Lee's two wings met at the crossroads and drove Hooker into his last line before United States Ford. Hooker recrossed the Rappahannock on the night of 5 May.", "losses": [
    ["union", "12,145 at Chancellorsville from 1 to 3 May by the return: 1,082 killed, 6,849 wounded, 4,214 missing; the III Corps 4,119, the XII 2,822, the XI 2,412, the II 1,815, the V 700, the I 135, the cavalry 141. 17,287 in the whole campaign, with Fredericksburg and Salem Church. Berry killed; Whipple mortally wounded on 4 May; Devens and Mott wounded; Hays captured; Hooker stunned."],
    ["confederate", "Not counted apart from the rest of the campaign: 12,764 in the whole campaign (1,665 killed, 9,081 wounded, 2,018 missing); Bigelow gives 12,821. Jackson mortally wounded by his own men; Paxton killed; A. P. Hill, Heth, McGowan, Nicholls and Pender wounded."]],
    "note": "On 30 April the Army of the Potomac had 133,868 men present for duty and Lee about 60,000. On 2 May Jackson took about 30,000 round the Union army and Lee kept about 14,000. In the campaign the Federals reported 14 guns lost and the Confederates 8; the Federals lost 17 colours, the Confederates 15."}
SOURCES = [
    "<i>The War of the Rebellion: Official Records of the Union and Confederate Armies</i>, Series I, vol. 25, part 1 (Washington, 1889), read in the Internet Archive's text (<a href='https://archive.org/details/warofrebellion251unit' target='_blank'>warofrebellion251unit</a>): both orders of battle and the returns of casualties, and the reports of Lee, Rodes, Colston, Stuart, Heth, Lane, Doles, Colquitt, Best of the 23rd Georgia, Howard, Devens and Hancock.",
    "John Bigelow, Jr., <a href='https://archive.org/details/campaignofchance00lcbige' target='_blank'><i>The Campaign of Chancellorsville: A Strategic and Tactical Study</i></a> (Yale, 1910): chapters XIX to XXIII for 2 and 3 May, the strength and loss tables. Its clock, which reconciles both armies, is the one this replay follows; its maps were not seen.",
    "American Battlefield Trust maps by Steven Stanley, used to place the brigades and credited here: <a href='https://www.battlefields.org/learn/maps/chancellorsville-may-1-1863' target='_blank'>May 1</a>, <a href='https://www.battlefields.org/learn/maps/chancellorsville-jacksons-flank-attack-may-2-1863' target='_blank'>Jackson's Flank Attack, May 2</a>, <a href='https://www.battlefields.org/learn/maps/chancellorsville-may-3-1863' target='_blank'>May 3</a> and <a href='https://www.battlefields.org/learn/maps/chancellorsville-fight-intersection-may-3-1863' target='_blank'>Fight for the Intersection, May 3</a>.",
    "National Park Service, Fredericksburg and Spotsylvania National Military Park: <a href='https://www.nps.gov/frsp/learn/historyculture/chist.htm' target='_blank'>The Battle of Chancellorsville</a>.",
    "Wikipedia, 'Battle of Chancellorsville' (read 29 November 2026), for the variant totals. Sears's <i>Chancellorsville</i>, Furgurson, Hamlin and Hotchkiss were not consulted.",
    "National Park Service order of battle, Union III Corps, and Capt. A. Judson Clark's report in the <i>Official Records</i>, Series I, vol. 25, part 1: Clark commanded Birney's division artillery; Randolph was the corps chief of artillery.",
    "Terrain: USGS 3DEP elevation at 10 m, sampled to 25 m. Roads, the unfinished railroad bed, the streams and the park's markers from OpenStreetMap (ODbL). Sunrise and sunset from the NOAA solar formulae, local mean time; the moon was full on the night of 2 May.",
    "What is reconstructed: the brigade strengths are estimates, each corps's or division's infantry shared out by regiments, and the gun units' men are estimates too; losses are spread over each unit's fights; where the return gives no brigade figure, the Union brigades share their corps's loss for 1 to 3 May in proportion to strength, and that loss is an estimate. The I Corps never fights here, so its 135 are not shown, and the Confederate losses are estimates throughout. The night moves the record does not time start together at 1 a.m. The ten clearings are boxes from the anchors and the maps. Jackson's march is one column on the park's Jackson Trail roads, its head on the record's times and the brigades behind it at lags the note infers; the march, the furnace fight, the night lines and the positions east of the crossroads are placed from the reports' words, to within 250 to 400 m. Hooker's last line on the Mineral Spring Road is drawn from the Trust's map.",
]

battle = dict(
    id="chancellorsville", name="Chancellorsville", date="1863-05-02", dateText="2 and 3 May 1863", place="Chancellorsville, Spotsylvania County, Virginia",
    origin=dict(lat=LAT0, lon=LON0), extent=2 * EDGE, start=START, end=END, sunrise="05:02", sunset="18:52", speed=60, lapse=7200, menPerDot=20,
    terrainExaggeration=2, contourInterval=5, smoke=1.2, trees=dict(density=0.0004), fields=FIELDS, wind=dict(x=0.5, y=0.2), view=dict(x=0, y=0, width=10000),
    # Bachelder's convention, Union blue and Confederate red
    sides=dict(union=dict(name="Union (Hooker)", color="#2c4f96", light="#6f8fca", dark="#16294f"),
               confederate=dict(name="Confederate (Lee)", color="#b23a2e", light="#d77a6c", dark="#5c1a14")),
    tints=[dict(color="rgba(214,218,222,0.35)", **{"from": B("04:30"), "until": B("06:45")})],  # "the sun lifted the mist that shrouded the field"
    features=features, units=units, events=events, outcome=OUTCOME, sources=SOURCES,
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
