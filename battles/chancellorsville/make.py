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
    dict(type="works", pts=[(2650, 1150), (2850, 1350), (2900, 1950), (2800, 2400)], **{"from": A("02:00")}),  # Hancock's line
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
    dict(name="Wellford house (about here)", at=[P['wellford'][0] + 520, P['wellford'][1] + 60]),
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
    ("dieckmann", "union", "Dieckmann", "The 13th New York Battery with Devens: two guns at the angle on the Turnpike, four at Talley's", "Capt. Julius Dieckmann", "artillery", 110, G(3)),
    ("dilger", "union", "Dilger", "Battery I, 1st Ohio Light Artillery, by Wilderness Church", "Capt. Hubert Dilger", "artillery", 110, G(3)),
    ("wiedrich", "union", "Wiedrich", "Battery I, 1st New York, and the XI Corps reserve under Schirmer: 2nd New York, 1st Ohio K, 1st West Virginia C, 24 guns", "Capt. Michael Wiedrich; Lt. Col. Louis Schirmer", "artillery", 430, G(6)),
    # III Corps, Sickles
    ("graham", "union", "Graham", "Graham's brigade of Birney's division: 57th, 63rd, 68th, 105th, 114th, 141st Pennsylvania", "Brig. Gen. Charles K. Graham", "infantry", 2500, {}),
    ("ward", "union", "Ward", "Ward's brigade of Birney's division: 20th Indiana, 3rd, 4th Maine, 38th, 40th New York, 99th Pennsylvania", "Brig. Gen. J. H. Hobart Ward", "infantry", 2500, {}),
    ("hayman", "union", "Hayman", "Hayman's brigade of Birney's division: 17th Maine, 3rd, 5th Michigan, 1st, 37th New York", "Col. Samuel B. Hayman", "infantry", 2100, {}),
    ("carr", "union", "Carr", "Carr's brigade of Berry's division: 1st, 11th, 16th Massachusetts, 11th New Jersey, 26th Pennsylvania", "Brig. Gen. Joseph B. Carr; Col. William Blaisdell", "infantry", 2100, {}),
    ("revere", "union", "Revere", "The Excelsior Brigade, of Berry's division: 70th, 71st, 72nd, 73rd, 74th, 120th New York", "Brig. Gen. Joseph W. Revere", "infantry", 2500, {}),
    ("mott", "union", "Mott", "Mott's brigade of Berry's division: 5th, 6th, 7th, 8th New Jersey, 2nd New York, 115th Pennsylvania", "Brig. Gen. Gershom Mott (wounded); Col. William J. Sewell", "infantry", 2500, {}),
    ("franklin", "union", "Franklin", "Franklin's brigade of Whipple's division: 86th, 124th New York, 122nd Pennsylvania", "Col. Emlen Franklin", "infantry", 1300, {}),
    ("bowman", "union", "Bowman", "Bowman's brigade of Whipple's division: 12th New Hampshire, 84th, 110th Pennsylvania", "Col. Samuel M. Bowman", "infantry", 1300, {}),
    ("berdan", "union", "Berdan", "Berdan's brigade of Whipple's division: the 1st and 2nd U.S. Sharpshooters", "Col. Hiram Berdan", "riflemen", 900, dict(loose=True)),
    ("birneyguns", "union", "Birney's guns", "Birney's batteries: New Jersey B (Sims), 1st Rhode Island E (Jastram), 3rd U.S. F and K (Turnbull), 18 guns", "Capt. George E. Randolph", "artillery", 320, G(3)),
    ("huntington", "union", "Huntington", "Whipple's batteries: the 10th and 11th New York and 1st Ohio H, 18 guns", "Capt. James F. Huntington", "artillery", 320, G(3)),
    # XII Corps, Slocum
    ("knipe", "union", "Knipe", "Knipe's brigade of Williams's division: 5th Connecticut, 28th New York, 46th, 128th Pennsylvania", "Brig. Gen. Joseph F. Knipe", "infantry", 1500, {}),
    ("ross", "union", "Ross", "Ross's brigade of Williams's division: 20th Connecticut, 3rd Maryland, 123rd, 145th New York", "Col. Samuel Ross (wounded); Knipe", "infantry", 1900, {}),
    ("ruger", "union", "Ruger", "Ruger's brigade of Williams's division: 27th Indiana, 2nd Massachusetts, 13th New Jersey, 107th New York, 3rd Wisconsin", "Brig. Gen. Thomas H. Ruger", "infantry", 2300, {}),
    ("candy", "union", "Candy", "Candy's brigade of Geary's division: 5th, 7th, 29th, 66th Ohio, 28th, 147th Pennsylvania", "Col. Charles Candy", "infantry", 2700, {}),
    ("kane", "union", "Kane", "Kane's brigade of Geary's division: 29th, 109th, 111th, 124th, 125th Pennsylvania", "Brig. Gen. Thomas L. Kane", "infantry", 2250, {}),
    ("greene", "union", "Greene", "Greene's brigade of Geary's division: 60th, 78th, 102nd, 137th, 149th New York", "Brig. Gen. George S. Greene", "infantry", 2250, {}),
    ("best", "union", "Best", "The guns at Fairview: the XII Corps batteries and Berry's, and on the 3rd Sickles's too, 34 to 43 guns", "Capt. Clermont L. Best", "artillery", 700, G(8)),
    ("muhlenberg", "union", "Muhlenberg", "XII Corps batteries astride the Plank Road south of the Chancellor house", "Lt. Edward D. Muhlenberg", "artillery", 220, G(3)),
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
    ("va2", "confederate", "2nd Virginia Cavalry", "The 2nd Virginia Cavalry, of Fitzhugh Lee's brigade, at the head of Jackson's column", "Col. Thomas T. Munford", "cavalry", 350, {}),
    ("fitzlee", "confederate", "Fitzhugh Lee", "Fitzhugh Lee's cavalry brigade: the 1st, 5th and part of the 3rd Virginia", "Brig. Gen. Fitzhugh Lee", "cavalry", 1100, {}),
    # Artillery: six units with Jackson, two with Lee
    ("beckham", "confederate", "Beckham", "Stuart's horse artillery, 10 guns", "Maj. R. F. Beckham", "artillery", 180, G(3)),
    ("carter", "confederate", "Carter", "Carter's battalion, Rodes's division artillery, 20 guns", "Lt. Col. Thomas H. Carter", "artillery", 360, G(5)),
    ("pegram", "confederate", "Pegram", "Walker's battalion, A. P. Hill's division artillery, under Pegram, 20 guns", "Maj. W. J. Pegram", "artillery", 360, G(5)),
    ("hpjones", "confederate", "H. P. Jones", "H. P. Jones's battalion, Colston's division artillery, 16 guns", "Lt. Col. Hilary P. Jones", "artillery", 290, G(4)),
    ("reserve", "confederate", "Corps reserve guns", "Brown's and McIntosh's battalions of the Second Corps reserve", "Col. Stapleton Crutchfield (wounded 2 May); Col. E. P. Alexander", "artillery", 450, G(5)),
    ("alexander", "confederate", "Alexander", "Alexander's battalion of the First Corps, 14 guns with Jackson", "Col. E. P. Alexander", "artillery", 250, G(4)),
    ("hardaway", "confederate", "Hardaway", "Hardaway's guns in line on the Plank Road, 8 pieces", "Maj. R. A. Hardaway", "artillery", 150, G(2)),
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
for id in KEYS:
    if sec(KEYS[id][-1]["t"]) < sec(END): keys(id, [K(END, last(id))])

# ---- assemble and check ----
units = []
TOP = {"infantry": 6, "riflemen": 6, "artillery": 6, "cavalry": 15}  # km/h, the fastest any leg may go
for id, side, short, name, commander, type, strength, extra in OOB:
    if id not in KEYS: continue  # the column's units are placed with the movements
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

battle = dict(
    id="chancellorsville", name="Chancellorsville", date="1863-05-02", dateText="2 and 3 May 1863", place="Chancellorsville, Spotsylvania County, Virginia",
    origin=dict(lat=LAT0, lon=LON0), extent=2 * EDGE, start=START, end=END, sunrise="05:02", sunset="18:52", speed=60, lapse=7200, menPerDot=20,
    terrainExaggeration=2, contourInterval=5, smoke=1.2, trees=dict(density=0.0004), fields=FIELDS, wind=dict(x=0.5, y=0.2), view=dict(x=0, y=0, width=10000),
    # Bachelder's convention, Union blue and Confederate red
    sides=dict(union=dict(name="Union (Hooker)", color="#2c4f96", light="#6f8fca", dark="#16294f"),
               confederate=dict(name="Confederate (Lee)", color="#b23a2e", light="#d77a6c", dark="#5c1a14")),
    features=features, units=units, events=[],
)
json.dump(battle, open(HERE + "battle.json", "w"), indent=1)
print(len(units), "units,", len(features), "features,", len(FIELDS), "fields")
