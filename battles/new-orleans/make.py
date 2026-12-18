# Builds battles/new-orleans/battle.json and fits terrain.json to 1815. Run from the repo root: python3 battles/new-orleans/make.py
# Local metres from 29.9400N 89.9780W (x east, y north). The 9 km square holds Line Jackson on the Rodriguez Canal
# (-1731,-70 to -889,1277), the Chalmette, Bienvenu and de la Ronde ground the British crossed on 8 January, the night
# battle of 23 December at Lacoste's and Villeré's, and the west bank from Morgan's line down to Thornton's landing.
# New Orleans is six miles upriver, off the west edge; the head of Villeré's canal and Bayou Bienvenu, where the British
# came ashore, are off the north edge. Anchors are OpenStreetMap points and the de la Ronde ruins' historical marker.
# The batteries are placed by Latour's distances along the canal from the 1815 bank; Villeré's and Macarty's houses,
# the redoubt, Morgan's line, Patterson's battery and Thornton's landing from the sources' prose, within 200 to 600 m,
# and labelled "about here". Strengths are Latour's for Jackson's line where he gives them, else Wikipedia's aggregates,
# and Pringle's 8 January figures for the British, as tabulated in Wikipedia's orders of battle.
import json, math, re, datetime as dt
HERE = "battles/new-orleans/"
LAT0, LON0 = 29.94, -89.978
KX, KY = 111320 * math.cos(math.radians(LAT0)), 111320  # tools/fetch_terrain.py's metres per degree
def M(lat, lon): return (round((lon - LON0) * KX), round((lat - LAT0) * KY))

# ---- plane geometry ----
def unit(v): L = math.hypot(*v); return (v[0] / L, v[1] / L)
def heading(a, b): return round(math.degrees(math.atan2(b[0] - a[0], b[1] - a[1])) % 360)
def seg_dist(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]; t = max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / (dx * dx + dy * dy)))
    return math.dist(p, (a[0] + t * dx, a[1] + t * dy))
def inside(p, poly):
    c, (x, y) = False, p
    for (xa, ya), (xb, yb) in zip(poly, poly[-1:] + poly[:-1]):
        if (ya > y) != (yb > y) and x < xa + (xb - xa) * (y - ya) / (yb - ya): c = not c
    return c
def left(pts, i):  # the unit normal to the left of a polyline's direction at vertex i
    a, b = pts[max(i - 1, 0)], pts[min(i + 1, len(pts) - 1)]; t = unit((b[0] - a[0], b[1] - a[1])); return (-t[1], t[0])
def offset(pts, d): return [(round(p[0] + left(pts, i)[0] * d), round(p[1] + left(pts, i)[1] * d)) for i, p in enumerate(pts)]
def length(pts): return sum(math.dist(a, b) for a, b in zip(pts, pts[1:]))
def point(pts, s):  # the point s metres along a polyline, and its direction there
    for a, b in zip(pts, pts[1:]):
        L = math.dist(a, b)
        if s <= L or b is pts[-1]:
            t = unit((b[0] - a[0], b[1] - a[1])); return (a[0] + t[0] * s, a[1] + t[1] * s), t
        s -= L
def proj(pts, p):  # how far along a polyline its nearest point to p is
    best, run = None, 0
    for a, b in zip(pts, pts[1:]):
        L = math.dist(a, b); f = max(0, min(1, ((p[0] - a[0]) * (b[0] - a[0]) + (p[1] - a[1]) * (b[1] - a[1])) / (L * L)))
        d = math.dist(p, (a[0] + f * (b[0] - a[0]), a[1] + f * (b[1] - a[1])))
        if best is None or d < best[0]: best = (d, run + f * L)
        run += L
    return best[1]
def stretch(pts, a, b):  # the part of a polyline between the points on it nearest a and b, in that order
    s0, s1 = proj(pts, a), proj(pts, b); lo, hi = min(s0, s1), max(s0, s1); out, run = [point(pts, lo)[0]], 0
    for p, q in zip(pts, pts[1:]):
        run += math.dist(p, q)
        if lo < run < hi: out.append(q)
    out.append(point(pts, hi)[0])
    return out if s0 <= s1 else out[::-1]
def ray_hit(p, d, pts):  # where the ray p + t·d first meets a polyline
    best = None
    for a, b in zip(pts, pts[1:]):
        ex, ey = b[0] - a[0], b[1] - a[1]; den = d[0] * ey - d[1] * ex
        if abs(den) < 1e-9: continue
        t = ((a[0] - p[0]) * ey - (a[1] - p[1]) * ex) / den; u = ((a[0] - p[0]) * d[1] - (a[1] - p[1]) * d[0]) / den
        if t > 0 and 0 <= u <= 1 and (best is None or t < best): best = t
    return None if best is None else (p[0] + d[0] * best, p[1] + d[1] * best)
def rect(c, h, w, d):  # a rectangle w across heading h and d deep, centred on c
    s, co = math.sin(math.radians(h)), math.cos(math.radians(h))
    return [[round(c[0] + a * co + b * s), round(c[1] - a * s + b * co)] for a, b in [(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)]]
def hull(c, L, W, h):  # a ship's outline, bow toward heading h
    s, co = math.sin(math.radians(h)), math.cos(math.radians(h))
    return [[round(c[0] + b * s + a * co), round(c[1] + b * co - a * s)] for a, b in [(-W / 2, -L / 2), (-W / 2, L / 2 - 8), (0, L / 2), (W / 2, L / 2 - 8), (W / 2, -L / 2)]]
def label_on(p, q, off=0):  # a label rotated along the line p-q at p, `off` metres to its left
    t = unit((q[0] - p[0], q[1] - p[1])); return dict(at=[round(p[0] - t[1] * off), round(p[1] + t[0] * off)], rot=round(math.degrees(math.atan2(t[1], t[0]))))

# ---- the river ----
# Both banks are traced from the 3DEP DEM's hydro-flattened river surface (0.1 to 0.3 m west of x 2100, 3.0 to 3.2 m
# east of it, a later survey), every 225 m, and run on past the map's edges. The river is about 710 m across at the line.
NBANK = [(-4650, 1839), (-4489, 1766), (-4264, 1662), (-4039, 1558), (-3814, 1350), (-3589, 1246), (-3364, 1168), (-3139, 1013), (-2914, 883), (-2689, 727),
         (-2464, 571), (-2239, 415), (-2014, 233), (-1789, 52), (-1564, -78), (-1339, -233), (-1114, -415), (-889, -545), (-664, -675), (-439, -805),
         (-214, -909), (11, -1064), (236, -1142), (461, -1246), (686, -1325), (911, -1376), (1136, -1429), (1361, -1479), (1586, -1506), (1811, -1583),
         (2261, -1636), (2486, -1558), (2711, -1558), (2936, -1479), (3161, -1479), (3386, -1533), (3611, -1583), (3836, -1610), (4061, -1636), (4286, -1662),
         (4650, -1703)]
SBANK = [(-4650, 991), (-4489, 935), (-4264, 856), (-4039, 727), (-3814, 598), (-3589, 441), (-3364, 286), (-3139, 104), (-2914, -52), (-2689, -208),
         (-2464, -364), (-2239, -494), (-2014, -649), (-1789, -831), (-1564, -1013), (-1339, -1142), (-1114, -1272), (-889, -1402), (-664, -1533), (-439, -1636),
         (-214, -1740), (11, -1844), (236, -1948), (461, -2025), (686, -2103), (911, -2156), (1136, -2181), (1361, -2206), (1586, -2206), (1811, -2181),
         (2261, -2260), (2486, -2260), (2711, -2260), (2936, -2233), (3161, -2206), (3386, -2233), (3611, -2260), (3836, -2310), (4061, -2337), (4286, -2389),
         (4650, -2473)]
# The line meets the 1815 bank at A, 200 ft beyond the park's river edge by the National Register nomination; the river
# has taken that strip since, with Batteries 1 to 3 and the redoubt. Along the canal U runs inland and V downstream,
# toward the British.
A, U = (-1731, -70), (0.530, 0.848)
V = (U[1], -U[0])
HUS, HBR = heading((0, 0), V), heading(V, (0, 0))  # facing the British, 122; facing the line, 302
O_LINE = min(seg_dist(A, a, b) for a, b in zip(NBANK, NBANK[1:]))  # A's distance beyond today's water's edge, about 80 m
def lost(x): return O_LINE * max(0, min(1, (x + 2500) / 400, (-700 - x) / 400))  # the full strip from x -2100 to -1100
BANK = [(round(p[0] - left(NBANK, i)[0] * lost(p[0])), round(p[1] - left(NBANK, i)[1] * lost(p[0]))) for i, p in enumerate(NBANK)]
assert min(seg_dist(A, a, b) for a, b in zip(BANK, BANK[1:])) < 8, "the 1815 bank misses the end of the canal"
RIVER = BANK + SBANK[::-1]
LOST = [p for p in BANK if lost(p[0])] + [p for p in NBANK if lost(p[0])][::-1]
CENTRE = [((a[0] + b[0]) / 2, (a[1] + b[1]) / 2) for a, b in zip(NBANK, SBANK)]
def wet(p): return inside(p, RIVER)

# ---- the swamp and the plain ----
# The cypress swamp's edge is 850 m from the bank at the line, where Battery 8 stands at the first trees, and nearly
# two miles back at Villeré's by Latour's march; above the line it is kept 850 m from the bank. Across the river the
# wood begins at the back of Morgan's canal, 2,000 yards from the bank.
def line(d, back=0): return (A[0] + d * U[0] - back * V[0], A[1] + d * U[1] - back * V[1])  # d m up the canal, `back` behind it
def front(d, f): return (A[0] + d * U[0] + f * V[0], A[1] + d * U[1] + f * V[1])          # d m up the canal, f m in front of it
WOOD_D = 850
SWAMP_EDGE = [(-5000, 2750)] + [p for p in offset(NBANK, WOOD_D) if p[0] < -2000] + [line(WOOD_D), (4100, 2500), (5600, 3020)]
SWAMP = SWAMP_EDGE + [(4650, 4650), (-4650, 4650)]
PLAIN = BANK + SWAMP_EDGE[::-1]
WEST_EDGE = [(-5600, -400)] + offset(SBANK, -1830) + [(5600, -4300)]
WEST_PLAIN = SBANK + WEST_EDGE[::-1]

# ---- terrain: the 1815 river and ground ----
# Inside the traced river the DEM goes to -2 m and the water level is -1. On land the drained suburbs, the modern
# levee, the refinery's fill and the canal banks are held between 0.1 and 3.2 m, the height of the natural bank, and the
# swamp to 1 m; the strip the river took is raised to 2.5 m. Each step is idempotent, so the script can be rerun.
T = json.load(open(HERE + "terrain.json"))
COLS, SP = T["cols"], T["spacing"]; HALF = COLS * SP / 2
def cells(poly):  # the DEM cells whose centres lie inside a polygon, by scanline
    out = set()
    for r in range(COLS):
        y = HALF - (r + 0.5) * SP
        xs = sorted(xa + (xb - xa) * (y - ya) / (yb - ya) for (xa, ya), (xb, yb) in zip(poly, poly[1:] + poly[:1]) if (ya > y) != (yb > y))
        for x0, x1 in zip(xs[::2], xs[1::2]):
            out.update(range(r * COLS + max(0, math.ceil((x0 + HALF) / SP - 0.5)), r * COLS + min(COLS - 1, math.floor((x1 + HALF) / SP - 0.5)) + 1))
    return out
WATER = -1.0
river, strip, swamp = cells(RIVER), cells(LOST), cells(SWAMP)
Z = []
for i, v in enumerate(T["z"]):
    if i in river: Z.append(-2.0); continue
    v = min(max(v, 0.1), 3.2)  # never 0: the page reads a zero as a gap in the survey
    if i in strip: v = max(v, 2.5)
    if i in swamp: v = min(v, 1.0)
    Z.append(round(v, 2))
if Z != T["z"]: T["z"] = Z; json.dump(T, open(HERE + "terrain.json", "w"), separators=(",", ":"))

# ---- places ----
PLACES = {  # OpenStreetMap, and the historical marker in the median of St. Bernard Highway at the de la Ronde ruins
    'monument': (29.94245, -89.99414), 'cemetery_river': (29.93752, -89.98968), 'cemetery_rear': (29.94466, -89.98674),
    'jourdan': (29.93233, -89.99757), 'delaronde': (29.93770, -89.96805),
}
P = {k: M(*v) for k, v in PLACES.items()}
DLR = P['delaronde']
VILLERE = (3400, -450)                   # "about 1-1/2 miles east of the De La Ronde Oaks", under the refinery; within 600 m
MOUTH = (3420, -1454)                    # where Villeré's canal, cut through on 6 January, meets the river
LANDING = (4300, -2481)                  # Thornton's landing, "about a thousand yards" below the canal's mouth
MACARTY = line(103, 180)                 # Jackson's headquarters, 180 m behind Battery 2; within 200 m
REDOUBT = (A[0] + 45 * V[0] + 18 * U[0], A[1] + 45 * V[1] + 18 * U[1])  # on the bank in front of the line's right
BATT_D = [21, 103, 149, 167, 341, 374, 548, 603]  # Latour's distances from the bank, metres
R0 = (-1790, -840)                       # Morgan's line meets the river, by the Jourdan plaque, 200 m in
def mline(s, f=0): return (R0[0] - s * U[0] + f * V[0], R0[1] - s * U[1] + f * V[1])  # s m back from the river along Raguet's canal
PATTERSON = (-1930, -785)                # "behind the levee in front of Jourdan's plantation", behind Morgan's line; within 400 m
PICKET = (-380, -1777)                   # Arnaud's picket, "about a mile below Morgan's line"; within 500 m
ROAD_E, ROAD_W, LEVEE = offset(BANK, 50), offset(SBANK, -50), offset(BANK, 20)
def road(a, b, R=ROAD_E): return stretch(R, a, b)
def on_road(x, R=ROAD_E): return point(R, proj(R, (x, next(p[1] for p in R if p[0] >= x))))[0]
ENTRY_E, ENTRY_W = on_road(-4470), on_road(-4470, ROAD_W)
LOUISIANA_AT = (lambda p: (p[0] - 0.53 * 130, p[1] - 0.85 * 130))(on_road(-1000, BANK))
CAROLINA = (2350, -1754)                 # the Carolina's station off the British camp, 130 m out
BR_BATT = {"brL": front(100, 560), "brC": front(400, 560), "brR": front(700, 560)}  # 1 January, 600 yards out

# ---- fields: cane on the plain, in strips running back from the river every 600 m, one boundary on the canal ----
def strips(bank, edge, side, step=600, near=70, far=40, gap=14, at=None):
    s, total = (proj(bank, at) % step if at else 0), length(bank); rays = []
    while s < total:
        p, t = point(bank, s); n = (-t[1] * side, t[0] * side)
        if at and math.dist(p, at) < 30: n = U
        rays.append((p, n)); s += step
    out = []
    for (p, n), (q, m) in zip(rays, rays[1:]):
        t = unit((q[0] - p[0], q[1] - p[1]))
        a, b = (p[0] + n[0] * near + t[0] * gap, p[1] + n[1] * near + t[1] * gap), (q[0] + m[0] * near - t[0] * gap, q[1] + m[1] * near - t[1] * gap)
        a2, b2 = ray_hit(a, n, edge), ray_hit(b, m, edge)
        if not (a2 and b2): continue
        out.append([[round(c) for c in v] for v in (a, b, (b2[0] - m[0] * far, b2[1] - m[1] * far), (a2[0] - n[0] * far, a2[1] - n[1] * far))])
    return out
FIELDS = strips(BANK, SWAMP_EDGE, 1, at=A) + strips(SBANK, WEST_EDGE, -1)

# ---- the clock: 23 December 1814 to 8 January 1815, local mean time ----
UTC = dt.timezone.utc
T0 = dt.datetime(1814, 12, 23, tzinfo=UTC)
def D(day, hm): return f"{'1814-12' if day >= 20 else '1815-01'}-{day:02d} {hm}"
def sec(t): return (dt.datetime.strptime(t, "%Y-%m-%d %H:%M:%S" if t.count(":") == 2 else "%Y-%m-%d %H:%M").replace(tzinfo=UTC) - T0).total_seconds()
def fmt(s): s = round(s); return (T0 + dt.timedelta(seconds=s)).strftime("%Y-%m-%d %H:%M" + (":%S" if s % 60 else ""))
def plus(t, mins): return fmt(sec(t) + mins * 60)
START, END = D(23, "11:00"), D(8, "18:45")

# ---- ground ----
WORKS = D(24, "08:00")  # the works are drawn whole from the morning after the night battle; they grew until 8 January
features = [
    dict(type="trench", name="Rodriguez Canal", pts=[line(0), line(1588)], **label_on(line(980), line(1100), -45)),
    dict(type="works", name="Line Jackson: the mud rampart", pts=[line(0, 10), line(WOOD_D, 10)], **label_on(line(420), line(600), 70), **{"from": WORKS}),
    dict(type="works", name="a double row of logs in the wood", pts=[line(WOOD_D, 10), line(1588, 10)], **label_on(line(1330), line(1450), 60), **{"from": WORKS}),
    *[dict(type="battery", poly=rect(line(d, 6), HUS, 24, 14), **{"from": WORKS}) for d in BATT_D],
    dict(type="redoubt", name="redoubt (about here)", poly=rect(REDOUBT, HUS, 26, 20), at=[round(REDOUBT[0] + 75), round(REDOUBT[1] - 20)], **{"from": WORKS}),
    dict(type="works", name="the levee (about here)", pts=LEVEE, **label_on((-3100, 1044), (-2900, 912), 22)),
    dict(type="road", name="the river road", pts=ROAD_E, **label_on((-3600, 1396), (-3400, 1304), 40)),
    dict(type="road", pts=ROAD_W),
    dict(type="creek", name="Raguet's old canal", pts=[R0, mline(1830)], **label_on(mline(1100), mline(1300), 40)),
    dict(type="trench", name="Morgan's line (about here)", pts=[R0, mline(183)], at=[round(mline(200)[0] - 160), round(mline(200)[1] + 20)]),
    dict(type="battery", name="Patterson's battery (about here)", poly=rect(PATTERSON, heading(PATTERSON, front(300, 500)), 40, 16), at=[PATTERSON[0] - 330, PATTERSON[1] - 40], **{"from": D(29, "18:00")}),
    *[dict(type="battery", poly=rect(p, HBR, 50 if id != "brL" else 24, 14), **{"from": D(1, "02:00"), "until": D(1, "22:00")}) for id, p in BR_BATT.items()],
    dict(type="battery", poly=rect(front(400, 731), HBR, 50, 14), **{"from": D(8, "03:00")}),
    CAROLINA_HULL := dict(type="ship", poly=hull(CAROLINA, 60, 13, 90), **{"until": D(27, "08:30")}),
    dict(type="smoke", at=list(CAROLINA), rate=10, spread=50, **{"from": D(27, "07:03"), "until": D(27, "11:00")}),
    dict(type="ship", poly=hull(LOUISIANA_AT, 60, 13, 120), **{"from": D(28, "06:00"), "until": D(28, "18:00")}),
    dict(name="Mississippi River", **label_on((-2300, -138), (-2000, -358))),
    dict(name="Mississippi River", **label_on((2600, -1939), (2900, -1939))),
    dict(name="cypress swamp", at=[-2600, 2300]), dict(name="cypress swamp", at=[1200, 2300]), dict(name="the wood", at=[-3200, -3300]),
    dict(name="Macarty house, Jackson's headquarters (about here)", at=[round(MACARTY[0] - 270), round(MACARTY[1] + 310)]),
    dict(name="Chalmette plantation", at=list(map(round, front(650, 300)))),
    dict(name="de la Ronde house (ruins)", at=[DLR[0], DLR[1] + 80]),
    dict(name="Lacoste's", at=[2150, -800]),
    dict(name="Villeré house, British headquarters (about here)", at=[VILLERE[0] - 150, VILLERE[1] - 110]),
    dict(name="Chalmette Monument (begun 1840, finished 1908)", at=[P['monument'][0] - 400, P['monument'][1] + 400]),
    dict(name="National Cemetery (1864)", at=[round((P['cemetery_river'][0] + P['cemetery_rear'][0]) / 2) + 150, round((P['cemetery_river'][1] + P['cemetery_rear'][1]) / 2)]),
    dict(name="Jourdan's plantation", at=[P['jourdan'][0] - 300, P['jourdan'][1] - 220]),
    dict(name="Thornton's landing (about here)", at=[LANDING[0] - 380, LANDING[1] - 120], **{"from": D(8, "05:30")}),
    dict(name="to New Orleans, six miles", **label_on((-4300, 1996), (-4100, 1904), 60)),
    dict(name="to the head of Villeré's canal and Bayou Bienvenu", at=[3450, 4330]),
]
for f in features:
    if "at" in f and f.get("name") and f.get("type") != "smoke" and "Mississippi" not in f["name"]: assert not wet(f["at"]), (f["name"], "a label in the river")

# ---- order of battle: (id, side, short, name, commander, type, strength, extra) ----
OOB = [
    # Jackson's army; the strengths are Latour's for 23 December where he gives them, and for the line on 8 January
    ("us7", "american", "7th U.S.", "7th U.S. Infantry", "Maj. Henry Peire", "infantry", 465, {}),
    ("us44", "american", "44th U.S.", "44th U.S. Infantry; Col. Ross commands the right of the line", "Lt. Baker", "infantry", 331, {}),
    ("marines", "american", "Marines", "U.S. Marines", "Lt. Bellevue", "infantry", 50, {}),
    ("plauche", "american", "Plauché", "Battalion of Orleans, the uniformed volunteer companies of New Orleans", "Maj. Jean Baptiste Plauché", "infantry", 289, {}),
    ("daquin", "american", "Daquin", "Daquin's battalion of free men of colour, from Saint-Domingue", "Maj. Louis Daquin", "infantry", 150, {}),
    ("lacoste", "american", "Lacoste", "Lacoste's battalion of free men of colour", "Maj. Pierre Lacoste", "infantry", 280, {}),
    ("beale", "american", "Beale's rifles", "New Orleans volunteer riflemen", "Capt. Thomas Beale", "riflemen", 30, dict(loose=True)),
    ("coffee", "american", "Coffee", "Coffee's Tennessee mounted gunmen, dismounted, with Jugeant's Choctaws: 732 fighting men on 23 December, about 500 on the line in the wood on 8 January", "Brig. Gen. John Coffee", "riflemen", 732, dict(ranks=1)),
    ("carroll", "american", "Carroll", "Carroll's West Tennessee militia, three regiments", "Maj. Gen. William Carroll", "militia", 1100, {}),
    ("adair", "american", "Adair", "Adair's Kentucky militia (Slaughter's and Mitchusson's regiments), the second line behind Carroll", "Brig. Gen. John Adair", "militia", 526, {}),
    ("harrison", "american", "Harrison", "Harrison's Kentucky battalion, in reserve", "Maj. Reuben Harrison", "militia", 305, {}),
    ("hinds", "american", "Hinds", "Hinds's Mississippi dragoons, with Ogden's and Chauveau's horse, in reserve", "Maj. Thomas Hinds", "cavalry", 230, {}),
    ("ross", "american", "Ross", "A company of the 7th in the unfinished redoubt, with guns of the 44th", "Lt. Ross", "infantry", 60, {}),
    ("bat1", "american", "Battery 1", "Battery No. 1: two brass 12-pounders and a 6-inch howitzer", "Capt. Humphreys", "artillery", 36, dict(guns=3)),
    ("bat2", "american", "Battery 2", "Battery No. 2: one 24-pounder, served by sailors from the Carolina", "Lt. Norris", "artillery", 12, dict(guns=1)),
    ("bat3", "american", "Battery 3", "Battery No. 3: two 24-pounders, served by Baratarians", "Capts. Dominique You and Beluche", "artillery", 24, dict(guns=2)),
    ("bat4", "american", "Battery 4", "Battery No. 4: one 32-pounder, a naval gun", "Lt. Crawley", "artillery", 12, dict(guns=1)),
    ("bat5", "american", "Battery 5", "Battery No. 5: two 6-pounders", "Col. Perry and Lt. Kerr", "artillery", 24, dict(guns=2)),
    ("bat6", "american", "Battery 6", "Battery No. 6: one brass 12-pounder", "Gen. Garrigues Flaujeac", "artillery", 12, dict(guns=1)),
    ("bat7", "american", "Battery 7", "Spotts's guns: two 6-pounders on 23 December; on the line, Battery No. 7, an 18-pounder culverin and a 6-pounder", "Lts. Spotts and Chauveau", "artillery", 24, dict(guns=2)),
    ("bat8", "american", "Battery 8", "Battery No. 8: a small brass carronade by Latour's list, a 12-pounder by his account of Pakenham's death", "a corporal of artillery", "artillery", 12, dict(guns=1)),
    ("carolina", "american", "Carolina", "The schooner Carolina: three 9-pounders and twelve 12-pounder carronades", "Capt. Henly, with Patterson aboard", "artillery", 100, dict(guns=5)),
    ("louisiana", "american", "Louisiana", "The Louisiana, which fired 'upwards of eight hundred shot' on 28 December", "", "artillery", 60, dict(guns=4)),
    ("patterson2", "american", "Patterson", "Patterson's marine battery on the west bank: two 12-pounders, landed on 29 December", "Patterson", "artillery", 30, dict(guns=2)),
    ("patterson3", "american", "Patterson", "Patterson's marine battery on the west bank: two 12-pounders landed on 29 December and a 24-pounder the next night", "Patterson", "artillery", 30, dict(guns=3)),
    ("patterson", "american", "Patterson", "Patterson's marine battery on the west bank: two 12-pounders landed on 29 December, then a 24-pounder, and by January four more 12-pounders and two more 24-pounders, with a hot-shot furnace", "Patterson", "artillery", 30, dict(guns=9)),
    ("morgan", "american", "Morgan", "Louisiana militia on Morgan's line, the 2nd militia brigade", "Brig. Gen. David B. Morgan", "militia", 540, {}),
    ("morgan_guns", "american", "Morgan's guns", "One 12-pounder and two 6-pounders, the only cannon on Morgan's line", "", "artillery", 30, dict(guns=3)),
    ("arnaud", "american", "Arnaud's picket", "Arnaud's advanced picket of 100 men, fifteen of them without arms", "Maj. Paul Arnaud", "militia", 100, {}),
    ("davis", "american", "Davis", "Davis's Kentucky detachment: about 500 set out, about 250 armed men reached Morgan's line", "Davis", "militia", 250, {}),
    # Pakenham's army: Keane's advance on 23 December, split evenly from its 1,680, then the 25 December headcounts and
    # Pringle's other ranks for 8 January
    ("r85", "british", "85th", "85th Foot, the head of the advance on 23 December and of Thornton's crossing on 8 January", "Col. William Thornton", "light_infantry", 560, {}),
    ("r95", "british", "95th", "95th Foot (rifles)", "Maj. Gen. John Keane (brigade)", "riflemen", 560, {}),
    ("r4", "british", "4th", "4th Foot", "Maj. Gen. Samuel Gibbs (brigade), mortally wounded", "infantry", 560, dict(ranks=12)),
    ("r21", "british", "21st", "21st Fusiliers", "Maj. Gen. Samuel Gibbs (brigade), mortally wounded", "infantry", 873, dict(ranks=12)),
    ("r93", "british", "93rd", "93rd Highlanders", "Maj. Gen. John Keane (brigade), wounded", "infantry", 850, dict(ranks=12)),
    ("r44", "british", "44th", "44th Foot, which was to carry the fascines and ladders", "Maj. Gen. Samuel Gibbs (brigade), mortally wounded", "infantry", 552, dict(ranks=12)),
    ("wi1", "british", "1st W.I.", "1st West India Regiment", "Maj. Gen. John Keane (brigade), wounded", "infantry", 755, {}),
    ("wi5", "british", "5th W.I.", "5th West India Regiment", "Maj. Gen. Samuel Gibbs (brigade), mortally wounded", "infantry", 570, {}),
    ("r7", "british", "7th", "7th Fusiliers, in Lambert's reserve", "Maj. Gen. John Lambert", "infantry", 750, {}),
    ("r43", "british", "43rd", "43rd Light Infantry, in Lambert's reserve", "Maj. Gen. John Lambert", "light_infantry", 820, {}),
    ("ld14", "british", "14th L.D.", "14th Light Dragoons, dismounted, in reserve", "Maj. Gen. John Lambert", "infantry", 295, {}),
    ("rennie", "british", "Rennie", "Light companies of the 4th and 21st, along the river", "Lt. Col. Rennie (killed)", "light_infantry", 150, {}),
    ("seamen", "british", "Seamen", "Seamen of the fleet, with Thornton", "Capt. Rowland Money RN (wounded)", "infantry", 200, {}),
    ("rmar", "british", "Royal Marines", "Royal Marines, with Thornton", "Maj. Adair RM", "infantry", 100, {}),
    ("brL", "british", "Left battery", "The left battery of 1 January: two 12-pounders", "Lt. Col. Alexander Dickson", "artillery", 68, dict(guns=2)),
    ("brC", "british", "Centre battery", "The centre battery of 1 January: eight 18-pounders and 24-pounder carronades; on the night of 7 January a battery about 800 yards from the line", "Lt. Col. Alexander Dickson", "artillery", 271, dict(guns=8)),
    ("brR", "british", "Right battery", "The right battery of 1 January: 'eight pieces of cannon and cannonades'", "Lt. Col. Alexander Dickson", "artillery", 271, dict(guns=8)),
]
BASE = {row[0]: row for row in OOB}
SHIPS = {"carolina", "louisiana"}

# ---- movement ----
KEYS = {}
def K(t, p, **kw): return dict(t=t, x=round(p[0]), y=round(p[1]), **kw)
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
def appear(id, t, p, state="line", **kw): keys(id, [K(t, p, state=state, **kw)])
def regroup(id, t, n):  # a change of strength that is not a loss: hidden for a minute, so no casualty markers are left
    s = carried(id, "state"); keys(id, [K(t, last(id), state="hidden"), K(plus(t, 1), last(id), state=s, strength=n)])
PACE = 4  # km/h, a column of foot on the road
def walk(t0, pts, state="column", kmh=PACE):  # keys along a path at a marching pace
    pts = [p for i, p in enumerate(pts) if i == 0 or math.dist(p, pts[i - 1]) > 5]
    t, out = sec(t0), []
    for i, p in enumerate(pts):
        if i: t += math.dist(pts[i - 1], p) / (kmh / 3.6)
        out.append(K(fmt(t), p, h=heading(p, pts[i + 1]) if i + 1 < len(pts) else heading(pts[i - 1], p), **(dict(state=state) if i == 0 else {})))
    return out
def move(id, t0, pts, h=None, state="line", moving="column", kmh=PACE):  # from where it stands along pts; returns the arrival time
    if sec(t0) - sec(KEYS[id][-1]["t"]) > 120: at(id, plus(t0, -1))  # stand until the minute before, then turn and go
    ks = walk(t0, [last(id)] + pts, moving, kmh)
    if len(ks) > 1: ks[-1]["state"] = state
    else: ks[0]["state"] = state
    if h is not None: ks[-1]["h"] = h
    keys(id, ks); return ks[-1]["t"]
def lose(id, t0, t1, n): at(id, t0); at(id, t1, strength=carried(id, "strength") - n)
def share(total, ids):  # a day's loss shared among units in proportion to their strength, largest remainders first
    w = {i: carried(i, "strength") for i in ids}; raw = {i: total * w[i] / sum(w.values()) for i in ids}; n = {i: math.floor(raw[i]) for i in ids}
    for i in sorted(ids, key=lambda i: raw[i] - n[i], reverse=True)[:total - sum(n.values())]: n[i] += 1
    return n
LINE_AT = dict(beale=(8, 25), us7=(85, 28), plauche=(175, 28), lacoste=(230, 28), daquin=(290, 28), us44=(378, 28), marines=(520, 28), carroll=(730, 30),
               adair=(730, 110), coffee=(1150, 25), harrison=(420, 320), hinds=(250, 480), **{f"bat{i + 1}": (d, 6) for i, d in enumerate(BATT_D)})
POST = {k: line(*v) for k, v in LINE_AT.items()}
BATTERIES = [f"bat{i}" for i in range(1, 9)]
ON_LINE = ["beale", "us7", "plauche", "lacoste", "daquin", "us44", "marines", "carroll", "adair", "coffee"]

# ---- 23 December: the landing and the night battle ----
# Keane's advance comes down Villeré's canal from the swamp and takes the house about half past eleven, then camps on
# the river road. Jackson comes down the river road from the city; Coffee's mounted men reach de la Ronde's at
# nightfall, the main column the British camp about seven. The Carolina opens at half past seven, the land attack
# goes in half an hour later, and both sides draw off about half past nine.
CAMP23 = {"r85": (2300, -1150), "r95": (2050, -900), "r4": (2750, -1150), "r93": (2950, -1000)}
for id, p0, n in (("r85", (3460, 900), 0), ("r95", (3470, 1150), 1), ("r4", (3480, 1400), 2)):
    appear(id, START, p0, "column", h=190)
    move(id, START, [(3420 - 60 * n, -350 - 60 * n)], h=270, kmh=3)
    at(id, D(23, "11:40"), state="column"); move(id, D(23, "11:41"), [CAMP23[id]], h=270)
appear("carolina", D(23, "17:50"), CENTRE[1], "column")
CAROLINA_HULL["from"] = move("carolina", D(23, "17:50"), [p for p in CENTRE[2:] if p[0] < 2100] + [CAROLINA], h=90, kmh=5)
# Show the broadside falling in the camp and the Louisiana's fire on
# the river column on the 28th. The individual aim points are inferred.
keys("carolina", [K(D(23, "19:30"), CAROLINA, state="firing", aim=CAMP23["r85"]), K(D(23, "21:00"), CAROLINA, state="line")])
# Coffee, with Beale's rifles, up the de la Ronde avenue to the house at nightfall, then round against the British right
for id, t, dx in (("coffee", "16:25", 0), ("beale", "16:31", 80)):
    appear(id, D(23, t), ENTRY_E, "column")
    move(id, D(23, t), road(ENTRY_E, on_road(DLR[0])) + [(DLR[0] + dx, DLR[1])], h=60, kmh=5.8)
    move(id, D(23, "18:50"), [(1500 + dx, 50)], h=150)
    move(id, D(23, "20:10"), [(2100 + dx, -450)], h=150, state="firing", moving="charge")
# (id, at the map's edge, where it fights, where it waits, where it rallies, when it goes forward from where it waits)
JACKSON = [("marines", "17:15", on_road(2050), on_road(1800), on_road(1200), "19:54"), ("bat7", "17:18", on_road(1980), on_road(1720), on_road(1150), "19:54"),
           ("us7", "17:21", (2000, -1200), on_road(1640), (1100, -1050), "19:50"), ("us44", "17:26", (1950, -1060), on_road(1560), (1000, -1000), "19:46"),
           ("plauche", "17:31", (1900, -900), (1550, -950), (1050, -850), "19:58"), ("daquin", "17:36", (1850, -760), (1500, -800), (1000, -700), "19:59")]
for id, t, fight, wait, rally, go in JACKSON:
    appear(id, D(23, t), ENTRY_E, "column")
    move(id, D(23, t), road(ENTRY_E, on_road(wait[0])) + [wait], h=90, kmh=4.5)
    move(id, D(23, go), [fight], h=80, state="firing", kmh=1.5)  # feeling forward in the dark, at the camp soon after eight
# the British stand to; the 21st comes up from the canal against Coffee, the 93rd later in the night
for id in ("r85", "r95", "r4"): at(id, D(23, "19:59"))
keys("r85", [K(D(23, "20:00"), CAMP23["r85"], state="firing", h=260)]); keys("r4", [K(D(23, "20:00"), CAMP23["r4"], state="column")])
move("r4", D(23, "20:00"), [(2300, -950)], h=250, state="firing")
keys("r95", [K(D(23, "20:00"), CAMP23["r95"], state="firing", h=320)])
appear("r21", D(23, "20:15"), VILLERE, "column"); move("r21", D(23, "20:15"), [(2350, -600)], h=300, state="firing")
appear("r93", D(23, "22:00"), VILLERE, "column"); move("r93", D(23, "22:00"), [CAMP23["r93"]], h=270)
# the losses: 213 American (24 killed, 115 wounded, 74 missing) and 277 British, shared by strength
for id, n in share(213, ["coffee", "beale", "us7", "us44", "marines", "plauche", "daquin", "bat7"]).items(): lose(id, D(23, "20:23" if id in ("coffee", "beale") else "20:15"), D(23, "20:35" if id in ("coffee", "beale") else "21:30"), n)
for id, dx in (("coffee", 0), ("beale", 80)): move(id, D(23, "20:36"), [(1450 + dx, -200)], h=150, state="firing", moving="retreat")
for id, n in share(277, ["r85", "r95", "r4", "r21"]).items(): lose(id, D(23, "20:45"), D(23, "21:30"), n)
FALLBACK = {"r85": (2650, -1100), "r95": (2400, -850), "r4": (2650, -900), "r21": (2700, -600)}
for id, p in FALLBACK.items(): move(id, D(23, "21:31"), [p], h=270, moving="retreat")
for id, t, fight, wait, rally, go in JACKSON: move(id, D(23, "21:31"), [rally], h=90, moving="retreat")
for id, dx in (("coffee", 0), ("beale", 80)): move(id, D(23, "21:31"), [(DLR[0] + dx, DLR[1] - 100)], h=90, moving="retreat")
# 24 December, four in the morning: back two miles to the Rodriguez Canal
for n, id in enumerate(["marines", "bat7", "us7", "us44", "plauche", "daquin", "coffee", "beale"]):
    move(id, D(24, f"04:{n * 2:02d}"), ([on_road(-800)] if id in ("marines", "bat7", "us7", "us44") else []) + [POST[id]], h=HUS)
for id, n in (("us7", 430), ("us44", 240), ("coffee", 500), ("plauche", 289), ("daquin", 150), ("beale", 30), ("marines", 50), ("bat7", 24)): regroup(id, D(24, "06:00"), n)

# ---- 24 December to 7 January: the line, the camp, the two probes ----
for id, t in (("carroll", "08:00"), ("lacoste", "08:10"), ("hinds", "08:16")):
    appear(id, D(24, t), ENTRY_E, "column"); move(id, D(24, t), road(ENTRY_E, on_road(-2300)) + [POST[id]], h=HUS, kmh=6 if id == "hinds" else PACE)
for id in BATTERIES:
    if id != "bat7": appear(id, D(24, "10:00"), POST[id], h=HUS)
# the British move up to de la Ronde's and Bienvenu's by the river; the rest of the army joins them on the 25th
CAMP_A = {"r85": (-150, -520), "r95": (200, -650), "r4": (550, -800), "r21": (900, -900), "r93": (1250, -980), "wi5": (350, -420), "r44": (750, -600), "wi1": (1150, -700), "ld14": (1550, -900)}
CAMP_B = {k: (x, y + 700) for k, (x, y) in CAMP_A.items()}
for n, id in enumerate(["r85", "r95", "r4", "r21", "r93"]): move(id, D(24, f"08:{n * 4:02d}"), [CAMP_A[id]], h=HBR)
for n, id in enumerate(["wi5", "r44", "wi1", "ld14"]):
    appear(id, D(25, f"12:{n * 5:02d}"), VILLERE, "column"); move(id, D(25, f"12:{n * 5:02d}"), [CAMP_A[id]], h=HBR)
# 27 December: a British battery burns the Carolina with hot shot
at("carolina", D(27, "07:00"), state="retreat"); at("carolina", D(27, "08:30"), state="hidden")
# 28 December: the reconnaissance in force, in two columns by the river and the swamp, skirmishers between
appear("louisiana", D(28, "06:00"), LOUISIANA_AT, h=120)
keys("louisiana", [K(D(28, "08:50"), LOUISIANA_AT, state="firing", aim=front(90, 900)), K(D(28, "10:00"), LOUISIANA_AT, state="line"), K(D(28, "18:00"), LOUISIANA_AT, state="hidden")])
RIVER_COL = {"r93": front(60, 760), "r85": front(90, 900), "wi1": front(110, 1050)}
SWAMP_COL = {"r21": front(780, 700), "r4": front(760, 830), "r44": front(740, 960), "wi5": front(720, 1090)}
for n, (id, p) in enumerate([*RIVER_COL.items(), *SWAMP_COL.items(), ("r95", front(420, 620))]):
    move(id, D(28, f"08:{30 + n * 2:02d}"), [p], h=HBR, state="firing", kmh=PACE)
for id in [*BATTERIES]: keys(id, [K(D(28, "08:58"), POST[id], state="firing"), K(D(28, "10:00"), POST[id], state="line")])
for id, n in share(15, ["carroll", "coffee"]).items(): lose(id, D(28, "09:10"), D(28, "09:30"), n)  # the Tennesseans on the swamp flank, where Hutchinson was driven in
for id, n in share(56, [*RIVER_COL, *SWAMP_COL, "r95"]).items(): lose(id, max(KEYS[id][-1]["t"], D(28, "09:07")), D(28, "09:12" if id in RIVER_COL else "09:30"), n)
for n, id in enumerate([*RIVER_COL, "r95", *SWAMP_COL]):
    move(id, plus(D(28, "09:13" if id in RIVER_COL else "09:31"), n), [CAMP_A[id]], h=HBR, moving="retreat" if id in RIVER_COL else "column")
# 29 December: Patterson's first guns ashore on the west bank; Morgan's militia drawn from 1 January
PATTERSON_H = heading(PATTERSON, front(300, 500))
appear("patterson2", D(29, "18:00"), PATTERSON, h=PATTERSON_H)
at("patterson2", D(30, "20:00"), state="hidden"); appear("patterson3", D(30, "20:00"), PATTERSON, h=PATTERSON_H)
appear("morgan", D(1, "00:00"), mline(110, -25), h=HUS); appear("morgan_guns", D(1, "00:00"), mline(50, -12), h=HUS)
# 1 January: batteries built overnight 600 yards out; the duel from breakfast to one; a probe on the swamp flank; the
# infantry formed for an assault that Pakenham calls off at three
for id, p in BR_BATT.items(): appear(id, D(1, "02:00"), p, h=HBR)
ASSAULT1 = {"r85": front(150, 900), "r93": front(250, 900), "wi1": front(200, 1050), "r21": front(650, 900), "r4": front(750, 900), "r44": front(600, 1050), "wi5": front(700, 1050), "r95": front(500, 950)}
for n, (id, p) in enumerate(ASSAULT1.items()): move(id, D(1, f"06:{30 + n * 2:02d}"), [p], h=HBR, kmh=3)
for id in [*BR_BATT, *BATTERIES, "patterson3"]: at(id, D(1, "08:00"), state="firing")
for id, n in [*share(34, BATTERIES).items(), *share(78, list(BR_BATT)).items()]: lose(id, D(1, "08:10"), D(1, "12:50"), n)
for id in [*BR_BATT, *BATTERIES, "patterson3"]: at(id, D(1, "13:00"), state="line")
move("r95", D(1, "09:00"), [front(1050, 300)], h=HBR, state="firing")
keys("coffee", [K(D(1, "09:20"), POST["coffee"], state="firing"), K(D(1, "11:00"), POST["coffee"], state="line")])
move("r95", D(1, "11:00"), [ASSAULT1["r95"]], h=HBR, moving="retreat")
for n, id in enumerate(ASSAULT1): move(id, D(1, f"15:{n * 2:02d}"), [CAMP_A[id]], h=HBR)
for id in BR_BATT: at(id, D(1, "22:00"), state="hidden")
# Patterson's battery opens on the camp, and the camp moves back from the river to the back grounds of de la Ronde's
# and Bienvenu's, each regiment once it is in from the field
at("patterson3", D(1, "15:10"), state="firing"); at("patterson3", D(1, "17:30"), state="line")
for n, id in enumerate(["ld14", "r85", "r95", "wi5", "r4", "r44", "r21", "wi1", "r93"]):
    move(id, fmt(max(sec(KEYS[id][-1]["t"]) + 120, sec(D(1, "15:30")) + 60 * n)), [CAMP_B[id]], h=HBR)
assert set(CAMP_A) == {"ld14", "r85", "r95", "wi5", "r4", "r44", "r21", "wi1", "r93"}
# 4 January: the Kentuckians; 6 January: Lambert with the 7th and 43rd
for id, t in (("adair", "12:00"), ("harrison", "12:10")):
    appear(id, D(4, t), ENTRY_E, "column"); move(id, D(4, t), road(ENTRY_E, on_road(-2300)) + [POST[id]], h=HUS)
for id, t, p in (("r7", "12:00", (1550, 100)), ("r43", "12:06", (1850, -50))):
    appear(id, D(6, t), VILLERE, "column"); move(id, D(6, t), [p], h=HBR); CAMP_B[id] = p
# 7 January: the strengths of 8 January, Pringle's other ranks; Rennie's light companies come out of the 4th and 21st
for id, n in (("r85", 298), ("r4", 672), ("r21", 725), ("r93", 775), ("r44", 427), ("wi1", 755), ("wi5", 570)): regroup(id, D(7, "18:00"), n)
move("r85", D(7, "19:00"), [MOUTH], h=200)
for id in ("seamen", "rmar"): appear(id, D(7, "22:00"), (MOUTH[0] + (60 if id == "seamen" else 120), MOUTH[1] + 40), h=200)
appear("arnaud", D(7, "18:00"), PICKET, h=heading(PICKET, (500, -1962)))
appear("ross", D(7, "18:00"), REDOUBT, h=HUS)
at("patterson3", D(7, "18:00"), state="hidden"); appear("patterson", D(7, "18:00"), PATTERSON, h=PATTERSON_H)
at("r95", D(7, "18:00"), state="hidden")

# ---- 8 January ----
# The boats take the night to reach the river and the crossing is hours late; the first 500 are over by half past five,
# a thousand yards below the mouth. Davis's Kentuckians reach Morgan's line at four.
for id in ("r85", "seamen", "rmar"): at(id, D(8, "03:00"), state="hidden")
appear("davis", D(8, "03:00"), ENTRY_W, "column"); move("davis", D(8, "03:00"), road(ENTRY_W, on_road(R0[0] - 60, ROAD_W), ROAD_W) + [mline(450, -20)], h=HUS)
appear("r85", D(8, "05:30"), LANDING, "column", h=290); appear("seamen", D(8, "05:30"), (LANDING[0] + 80, LANDING[1] - 30), "column", h=290)
appear("rmar", D(8, "06:00"), (LANDING[0] + 40, LANDING[1] - 80), "column", h=290)
# Pakenham's columns form in the dark, Gibbs's toward Battery 7 and Keane's by the river, Lambert's reserve behind
FORM = {"r21": front(560, 560), "r4": front(520, 650), "wi5": front(480, 760), "r44": front(380, 920), "r93": front(150, 600), "wi1": front(120, 760),
        "rennie": front(30, 520), "r7": front(250, 950), "r43": front(600, 950), "ld14": front(420, 1060)}
appear("rennie", D(8, "03:00"), CAMP_B["r4"], "column")
for n, (id, p) in enumerate(FORM.items()): move(id, D(8, f"03:{10 + n * 3:02d}"), [p], h=HBR, state="column", kmh=3)
appear("brC", D(8, "03:00"), front(400, 731), h=HBR)
keys("brC", [K(D(8, "06:20"), front(400, 731), state="firing"), K(D(8, "09:00"), front(400, 731), state="line")])
for id in [*BATTERIES, "patterson"]: at(id, D(8, "06:20"), state="firing")
# the rocket at twenty past six; the 44th fetched with the ladders after Gibbs's column has moved off; Rennie on the
# redoubt about half past six, and the right of the line firing into it; Gibbs on Battery 7, where Carroll and Adair open
# on him as he nears the line, and the 93rd slanting across the field after; broken in about twenty-five minutes, the
# columns rally four hundred yards out. Losses are the regimental returns.
LOSS = {"r4": 301, "r21": 411, "rennie": 100, "r44": 278, "wi5": 1, "r93": 545, "wi1": 29}
ASSAULT = ("r21", "r4", "r44", "r93", "wi5", "wi1")
def on_arrival(id, n): KEYS[id][-1]["strength"] = carried(id, "strength") - n  # a loss spread over the leg just walked
move("rennie", D(8, "06:25"), [(REDOUBT[0] + 10 * V[0], REDOUBT[1] + 10 * V[1])], h=HBR, state="firing", moving="charge", kmh=5)
keys("ross", [K(D(8, "06:22"), REDOUBT, state="firing")]); move("ross", D(8, "06:30:40"), [line(30, 40)], h=HUS, state="firing", moving="retreat")
lose("rennie", D(8, "06:31"), D(8, "06:38"), 70); move("rennie", D(8, "06:39"), [front(40, 380)], h=HBR, state="line", moving="rout", kmh=5); on_arrival("rennie", 30)
move("ross", D(8, "06:50"), [REDOUBT], h=HUS, state="firing")
for id, d, f in (("r21", 560, 25), ("r4", 520, 70)): move(id, D(8, "06:20"), [front(d, f)], h=HBR, state="charge", moving="charge", kmh=2)
move("r44", D(8, "06:22"), [front(540, 300)], h=HBR, moving="column", state="charge", kmh=3.5)
move("r44", D(8, "06:33"), [front(540, 110)], h=HBR, state="firing", moving="charge", kmh=2.5)
move("wi5", D(8, "06:22"), [front(500, 460)], h=HBR, kmh=2.5)
move("r93", D(8, "06:38"), [front(470, 220)], h=HBR, state="firing", moving="charge", kmh=4)
move("wi1", D(8, "06:24"), [front(150, 520)], h=HBR, kmh=2.5)
for id in ASSAULT: on_arrival(id, round(LOSS[id] * 0.3))
for id in ASSAULT: lose(id, max(KEYS[id][-1]["t"], D(8, "06:36")), D(8, "06:49"), round(LOSS[id] * 0.4))
for id in ON_LINE: keys(id, [K(D(8, "06:31:30" if id in ("beale", "us7") else "06:37"), POST[id], state="firing")])
RALLY = {"r21": front(560, 366), "r4": front(520, 420), "r44": front(480, 480), "r93": front(380, 420), "wi5": front(480, 600), "wi1": front(150, 600)}
for id, p in RALLY.items(): move(id, D(8, "06:50"), [p], h=HBR, moving="retreat", kmh=5); on_arrival(id, LOSS[id] - round(LOSS[id] * 0.3) - round(LOSS[id] * 0.4))
# Lambert sends part of the reserve forward, then halts it; it lies down in the stubble about 650 yards out
for id, d, t in (("r7", 250, "07:02"), ("r43", 600, "07:03"), ("ld14", 420, "07:02:30")): move(id, D(8, t), [front(d, 594 if id != "ld14" else 700)], h=HBR)
for id, n in share(182, ["r7", "r43"]).items(): lose(id, plus(KEYS[id][-1]["t"], 1), D(8, "08:30"), n)
for id, n in share(34, ON_LINE).items(): lose(id, D(8, "06:40"), D(8, "08:25"), n)
for id in ON_LINE: at(id, D(8, "08:30"), state="line")
at("ross", D(8, "08:30"), state="line")
for id in BATTERIES: at(id, D(8, "14:00"), state="line")
# 'stayed in position until night, then returned to its previous ground'
NIGHT = D(8, "17:45")
for n, id in enumerate([*RALLY, "rennie", "r7", "r43", "ld14"]):
    move(id, plus(NIGHT, 4 + 1.5 * n), [CAMP_B[id] if id != "rennie" else (CAMP_B["r4"][0] + 150, CAMP_B["r4"][1])], h=HBR)
# the west bank: Thornton up the bank, Arnaud's picket driven back on Morgan's line; Thornton at the line soon after eight,
# where he turns Arnaud's men, then Davis's, and Morgan's line breaks; Patterson spikes his guns. About ten Lambert orders
# Gubbins back.
t_pk = move("r85", D(8, "06:00"), road(on_road(LANDING[0], ROAD_W), on_road(PICKET[0] + 250, ROAD_W), ROAD_W), h=290, state="firing", kmh=3.5)
move("seamen", D(8, "06:03"), road(on_road(LANDING[0] + 80, ROAD_W), on_road(PICKET[0] + 380, ROAD_W), ROAD_W), h=290, kmh=3.5)
move("rmar", D(8, "06:10"), road(on_road(LANDING[0] + 40, ROAD_W), on_road(PICKET[0] + 500, ROAD_W), ROAD_W), h=290, kmh=3.5)
keys("arnaud", [K(plus(t_pk, 2), PICKET, state="firing")]); move("arnaud", plus(t_pk, 10), [mline(250, -40)], h=HUS, moving="retreat", kmh=5)
ATTACK_W = {"r85": mline(150, 140), "seamen": mline(80, 170), "rmar": mline(560, 120)}
for id, p in ATTACK_W.items(): move(id, plus(t_pk, 14), [p], h=HBR, state="firing", kmh=3.5)
t_hit = KEYS["r85"][-1]["t"]  # Thornton at Morgan's line
BREAK = {"arnaud": 2, "davis": 5, "morgan": 8}  # minutes after Thornton reaches the line that each breaks
for id in ("morgan", "morgan_guns", "davis", "arnaud", "patterson"): at(id, plus(t_hit, -10) if id != "patterson" else t_hit, state="firing")
for id, n in share(32, list(BREAK)).items(): lose(id, plus(t_hit, -5), plus(t_hit, BREAK[id] - 1), n)
for id, n in (("r85", 44), ("seamen", 20), ("rmar", 18)): lose(id, max(KEYS[id][-1]["t"], plus(t_hit, 1)), plus(t_hit, 20), n)
FLIGHT = road(on_road(R0[0] - 150, ROAD_W), ENTRY_W, ROAD_W)
move("davis", plus(t_hit, BREAK["davis"]), [mline(450, -300)] + FLIGHT, h=300, state="line", moving="rout", kmh=5.5)
for id, dt_ in (("arnaud", BREAK["arnaud"]), ("morgan", BREAK["morgan"]), ("morgan_guns", 9)): move(id, plus(t_hit, dt_), FLIGHT, h=300, state="line", moving="rout" if id != "morgan_guns" else "retreat", kmh=5 if id != "morgan_guns" else 4)
move("patterson", plus(t_hit, 12), FLIGHT[1:], h=300, state="line", moving="retreat")
for id in ("davis", "morgan", "arnaud", "morgan_guns", "patterson"): at(id, plus(KEYS[id][-1]["t"], 2), state="hidden")
for id, p in (("r85", mline(120, -30)), ("seamen", mline(30, -30)), ("rmar", mline(300, -30))): move(id, plus(t_hit, 25), [p], h=HBR)
for n, id in enumerate(("r85", "seamen", "rmar")): move(id, D(8, f"10:{30 + n * 3}"), road(on_road(last(id)[0], ROAD_W), on_road(LANDING[0] - 100 * n, ROAD_W), ROAD_W), h=110)
assert set(KEYS) == set(BASE), set(KEYS) ^ set(BASE)
for id in KEYS:
    if carried(id, "state") != "hidden" and sec(KEYS[id][-1]["t"]) < sec(END): at(id, END)

# ---- assemble and check ----
units = []
TOP = {"infantry": 6, "light_infantry": 6, "militia": 6, "riflemen": 6, "artillery": 6, "cavalry": 15}  # km/h, the fastest any leg may go
for id, side, short, name, commander, type, strength, extra in OOB:
    ks, state, h = KEYS[id], None, None
    for a, b in zip(ks, ks[1:]):
        state, h = a.get("state", state), a.get("h", h)
        assert sec(b["t"]) > sec(a["t"]), (id, a["t"], b["t"])
        if state == "hidden": continue
        moved = (a["x"], a["y"]) != (b["x"], b["y"])
        assert moved or b.get("h", h) == h or "strength" in b or sec(b["t"]) - sec(a["t"]) <= 600, (id, a["t"], b["t"], "a slow turn in place holds the time-lapse")
        assert not (moved and sec(b["t"]) - sec(a["t"]) > 3 * 3600), (id, a["t"], b["t"], "a march leg over three hours")
        kmh = math.dist((a["x"], a["y"]), (b["x"], b["y"])) / (sec(b["t"]) - sec(a["t"])) * 3.6
        assert kmh <= TOP[type], (id, a["t"], b["t"], f"{kmh:.1f} km/h")
        for f in (i / 20 for i in range(1, 20)):
            q = (a["x"] + f * (b["x"] - a["x"]), a["y"] + f * (b["y"] - a["y"]))
            assert wet(q) == (id in SHIPS), (id, a["t"], b["t"], q, "a leg through the river" if id not in SHIPS else "a leg over land")
    state = None
    for k in ks:
        state = k.get("state", state)
        assert state == "hidden" or wet((k["x"], k["y"])) == (id in SHIPS), (id, k["t"], (k["x"], k["y"]), "afloat" if id not in SHIPS else "aground")
    units.append(dict(id=id, side=side, name=name, short=short, commander=commander, type=type, strength=strength, keys=ks, **extra))

# ---- chapters: (time, title, text, camera centre, metres across, playback speed, when) ----
# `when` holds a clock time the sources record, or a phrase; without one the card gives the nearest hour.
CHAPTERS = [
    (START, "New Orleans, December 1814", "The first British division reached the far end of Villeré's canal, in the swamp beyond the north edge of this map, by four this morning. From there the way to the river is about a mile of wood and then nearly two miles of cane fields, by Latour's count. The ground is a strip of sugar plantations between the Mississippi and a cypress swamp. At the Rodriguez Canal it is somewhat more than half a mile deep. New Orleans is six miles upriver, beyond the west edge. Jackson, who commands there, does not yet know the British have come. Whether they can get past him to the city is the question of the weeks that follow.", [0, 0], 9000, 300, None),
    (D(23, "11:30"), "Villeré's plantation", "At about half past eleven the British advance surrounds Villeré's house, within nine miles of the city. It is about 1,680 men. The house is the British headquarters from now until 19 January. It is gone: an oil refinery covers the site, and this map places it within about 600 m.", [3000, -500], 3200, 120, "about half past 11"),
    (D(23, "16:00"), "Jackson hears", "Latour, Jackson's engineer, saw the British position at half past one, and Jackson had the news within twenty-five minutes; the park handbook says about one o'clock. By half past two his artillery and the 7th Infantry were formed on the river road.", [-1200, -100], 7400, 120, None),
    (D(23, "17:00"), "Jackson marches", "Jackson marches at five, by his report of 27 December, and Plauché's battalion comes up about then. Coffee's mounted Tennesseans reach de la Ronde's plantation at nightfall. Latour counts about 1,800 effective men once the horse-holders are left behind; Jackson's own figure is about 1,500, and a modern count gives 2,131. The units drawn here add up to about 2,070. The schooner Carolina, with Patterson aboard, is on its way down the river.", [-1200, -100], 7400, 120, "5 PM"),
    (D(23, "19:25"), "The Carolina", "At about half past seven the Carolina opens on the British camp from the river: three 9-pounders and twelve 12-pounder carronades, with more than 100 men aboard. Patterson wrote of 'about forty minutes of most incessant fire'. Jackson reached the camp about seven.", [2000, -1150], 2600, 60, "about half past 7"),
    (D(23, "20:00"), "The night attack", "About half an hour later Jackson attacks by land. The marines go in along the levee with the 7th and 44th behind them, and Plauché's and Daquin's battalions come up from the rear. Coffee swings through de la Ronde's against the British right. In the dark, the fog and the smoke, the fighting breaks into confused clashes, and the 21st, newly arrived, drives Coffee's men back.", [1800, -750], 2400, 60, None),
    (D(23, "21:30"), "The British fall back", "The Carolina stops firing about nine. Latour has the British falling back about half past nine and the fighting over by ten; Keane's despatch says half past twelve, which Latour rejects. The 93rd comes up later in the night. Americans lost 24 killed, 115 wounded and 74 missing; the British 46 killed, 167 wounded and 64 missing, 277 in all. The British report gives 305, and Latour about 400.", [1600, -750], 3000, 120, "about half past 9"),
    (D(24, "03:56"), "Back to the Rodriguez Canal", "At four in the morning Jackson draws back about two miles to the Rodriguez Canal, a disused millrace on the boundary between the Macarty and Chalmette plantations, 10 to 20 feet wide and 4 to 8 feet deep. It runs from the river back into the swamp. On the 24th his men cut the levee to flood the ground in front; the river falls and the flooding fails.", [-500, -200], 4800, 120, "4 AM"),
    (D(24, "09:00"), "Line Jackson", "Behind the canal the men build a wall of mud, driving fence rails into the soil and piling earth against them; the ground is too wet for trenches. Latour gives it as much as twenty feet thick at the top though hardly five feet high, and in the wood a double row of logs with two feet of earth between. He measures 815 toises, about a mile, somewhat more than half of it from the river to the wood. It is drawn here as it stood by 8 January, with its eight batteries; it grew over the fortnight. Jackson's headquarters are in the Macarty house, behind the right.", [-1350, 450], 2300, 120, None),
    (D(27, "06:55"), "The Carolina burned", "At seven on the morning of the 27th a British battery opens on the Carolina with hot shot, and burns her.", [2100, -1500], 2400, 120, "7 AM"),
    (D(28, "08:28"), "The reconnaissance in force", "On the 28th, as soon as the mist clears, the British come on in two columns, one by the river and one by the swamp, with skirmishers between. The Louisiana, which fires upwards of eight hundred shot today, and the batteries on the line break the river column. On the swamp flank Hutchinson's Tennessee detachment is driven in. Pakenham calls the attack off. The Americans lose 7 killed and 8 or 10 wounded; the British 16 killed, 38 wounded and 2 missing by one count, 9 killed and 8 wounded by another, and two to three hundred by Latour's guess.", [-900, 200], 3200, 60, "as soon as the mist cleared"),
    (D(1, "07:55"), "The artillery duel", "Overnight the British have built batteries about 600 yards from the line: two 12-pounders on the left, eight 18-pounders and 24-pounder carronades in the centre, and eight more pieces on the right. They open in fog, during breakfast by one account, and their first target is the Macarty house. Across the river Patterson has had guns ashore behind the levee since 29 December.", [-1350, 100], 2700, 120, "during breakfast"),
    (D(1, "12:55"), "The duel ends", "By noon the British fire has slackened and by one it has stopped, by the park handbook; Latour has it going on until about three. On the line the 32-pounder of Battery 4, a 24-pounder and a 12-pounder are disabled and two caissons blown up; all three guns are firing again by the 8th. Cotton bales tried in the works catch fire. A British probe on the swamp flank is driven off by Coffee. At three Pakenham calls off the assault. The Americans lose 11 killed and 23 wounded, the British 32 killed, 44 wounded and 2 missing. Once Patterson's battery opens across the river, the British camp moves back from the bank.", [-900, 250], 3400, 120, "1 PM"),
    (D(6, "11:50"), "Reinforcements", "On 4 January some 2,250 Kentucky militia reach Jackson, only 550 of them armed. The order of battle, which this map draws, gives Adair's two regiments 526, or 462, and Harrison's battalion 305; those counts do not square with the 550. On the 6th the British finish the cut from Villeré's canal to the river, and Lambert arrives with the 7th and 43rd; about 8,000 British troops have landed. Across the river Morgan's Louisiana militia hold a line on Raguet's old canal, about 200 yards of it dug, with one 12-pounder and two 6-pounders. The canal runs some 2,000 yards back to the wood.", [0, -400], 7600, 300, None),
    (D(8, "01:00"), "The night of the 7th", "Through the night Thornton's boats are dragged along the canal to the river. A dam fails, and the crossing loses four or five hours by Lambert's account, about eight by Thornton's. At one in the morning Patterson learns that the British have launched barges.", [2800, -1731], 4000, 120, "1 AM"),
    (D(8, "05:27"), "Over the river", "Only by half past five are Thornton's first 500 men over, landing about a thousand yards below the point intended; in all about a third of the planned force crosses, 298 of the 85th with seamen and marines. Davis's Kentuckians reached Morgan's line at four after a five-mile march: about 500 set out and about 250 armed men arrived. The counts for this bank disagree: the order of battle gives Morgan's brigade 640, the returns 546 on this bank, and Latour no more than 800 effective, against Thornton's claim of 1,500. The map draws the brigade's 640 and Davis's 250.", [1200, -2193], 6800, 60, "half past 5"),
    (D(8, "06:00"), "Dawn", "Dawn, Latour writes, 'discovered to us the enemy occupying two-thirds of the space between the wood and the Mississippi'. Jackson has about 3,200 men on the parapet out of about 4,000; the returns give 4,698 on this bank and 546 across the river. Gibbs's brigade is to attack toward Battery 7, Keane's by the river, with Lambert's in reserve. The sun will not be up until about seven, and there is fog.", [-1150, 250], 2300, 30, None),
    (D(8, "06:19:30"), "The rocket", "At twenty past six a signal rocket goes up; Latour saw 'a Congreve rocket' go off 'from the skirt of the wood, in the direction of the river'. The British guns open on the Macarty house. The 44th, which was to carry the fascines and ladders, has gone to the wrong place, and they are fetched after the column is already moving. The fascines are nine or ten inches thick and four feet long, the ladders ten to twelve feet.", [-1150, 300], 1900, 15, "6:20 AM"),
    (D(8, "06:30"), "The redoubt", "By the river Rennie's light companies of the 4th and 21st come along the bank and take the unfinished redoubt in front of the line, held by a company of the 7th under Lieutenant Ross. The line fires into it, and they are shot down there; Rennie is killed.", [-1620, -40], 900, 15, "about half past 6"),
    (D(8, "06:35"), "Gibbs's column", "Gibbs's column comes on toward Battery 7, about sixty men in front. The fog lifts as it nears the line; Lambert says the columns could be seen 'at more than two hundred yards'. Carroll's Tennesseans and Adair's Kentuckians fire over the mud wall. Keane's 93rd Highlanders cross the field at a slant to join the attack, and lose more than 500 men, by the returns.", [-1250, 450], 1300, 20, "soon after half past 6"),
    (D(8, "06:45"), "Pakenham", "Pakenham is hit in the knee and then 'fatally in the body', and falls 'in the arms of major M'Dougall'. Gibbs is mortally wounded and Keane carried off wounded soon after. Latour says the grape that killed Pakenham came from Battery 8's twelve-pounder, though his own list gives that battery a small brass carronade; the park handbook calls it 'the Mysterious Gun'. The attack has broken after about twenty-five minutes, and the columns fall back to rally about four hundred yards out.", [-1150, 350], 1800, 30, "about a quarter to 7"),
    (D(8, "07:00"), "Lambert", "Lambert, now in command, sends part of the reserve forward, then halts it. The 7th and 43rd lie down in the stubble about 650 yards from the line, where the edition of Dickson's journal counts 182 casualties, the loss drawn here. The regimental returns give the 7th 102 and the 43rd 218 for the day, but they also count companies not drawn: two of the 7th with Keane, and light companies of both with Jones on the swamp flank.", [-1000, 150], 2600, 60, None),
    (D(8, "08:00"), "The west bank", "Across the river Thornton has come up the bank; no clock time for it is recorded. He turns Arnaud's picket of 100, then Davis's Kentuckians, and Morgan's line breaks. Patterson's battery, its fire masked by the militia, spikes its guns and the crews withdraw. Thornton is wounded and Gubbins takes command. Humbert, sent across with 400 reinforcements, is rebuffed by Morgan.", [-1300, -1731], 3600, 60, None),
    (D(8, "08:29"), "Half past eight", "By half past eight the musketry has stopped, by Latour; the British guns stop at nine. Remini puts the British loss at 2,037: 291 killed, 1,262 wounded and 484 missing. By the regimental returns the 21st lost 461, 236 of them missing, the 4th 351 and the 44th 278. The 4th's and 21st's returns include their light companies with Rennie; how the loss splits between Rennie's party and the regiments is a guess here. On this bank the Americans lost 11 killed and 23 wounded.", [-1150, 300], 2600, 60, "half past 8"),
    (D(8, "10:00"), "Gubbins recalled", "About ten Lambert learns of the success across the river by a rocket from Gubbins. Dickson advises that about two thousand men would be needed to hold the battery, and Lambert orders Gubbins back. The west bank, the one way past Jackson's line won today, is given up.", [-300, -1269], 6400, 120, "about 10"),
    (NIGHT, "Back to camp", "The American batteries stopped firing at two in the afternoon, and a truce was agreed for burying the dead; Jackson wrote on the 9th that 'upwards of three hundred' had already been handed over for burial. The British army stayed where it was until night. Now it goes back to its camp.", [200, 100], 4400, 120, "after dark"),
    (D(8, "18:15"), "Ghent", "The British leave Villeré's by 19 January, leaving behind, by a letter of Lambert's, 80 men wounded too badly to be taken home, and the last are back aboard the fleet on the 27th. Butler's return of 16 January gives the American loss on 8 January as 71: 13 killed, 39 wounded and 19 missing. Over the whole campaign Butler counted 333 Americans killed, wounded and missing; the British official returns give 2,459. The British never got past Jackson's line; and the treaty that ended the war had been signed at Ghent on 24 December, the day after the night battle.", [0, -300], 9000, 120, None),
]
# Each chapter as the narrator speaks it (docs/specs/narration.md, Period scripts): the same facts in the prose of an
# officer's letter or dispatch of 1815, numbers written as they are said.
# Chapters whose line waits for the line before to end, so it is not cut off (docs/specs/narration.md, The line and
# its chapter). Their title and caption wait with it; the map does not.
JOINED = set()
# Chapters whose script is cut to fit their time on screen; the panel still shows the whole text.
BRIEF = {'Over the river', 'The British fall back'}

NARRATION = {
    "New Orleans, December 1814": "Below New Orleans, a narrow strip of sugar plantations ran between the Mississippi and a cypress swamp. By four o'clock that morning the first British division had come through the swamp by Villeré's canal, with about a mile of wood and nearly two miles of cane fields between it and the river. Jackson, who commanded in the city, did not yet know that the British had come.",
    "Villeré's plantation": "At about half past eleven the British advance, some sixteen hundred and eighty men, surrounded Villeré's house, within nine miles of the city.",
    "Jackson hears": "Latour, Jackson's engineer, saw the British position at half past one, and Jackson had the news within twenty-five minutes. By half past two his artillery and the Seventh Infantry were formed upon the river road.",
    "Jackson marches": "Jackson struck first. He marched at five, with about eighteen hundred effective men by Latour's count: regulars, the uniformed companies of New Orleans, and Coffee's Tennesseans, who reached de la Ronde's plantation at nightfall. Upon the river the schooner Carolina, with Patterson aboard, was upon her way down.",
    "The Carolina": "About half past seven the Carolina opened upon the British camp from the river; in Patterson's words, \"about forty minutes of most incessant fire\".",
    "The night attack": "About half an hour later Jackson attacked by land. The marines went in along the levee, with the Seventh and Forty-fourth behind them; and Coffee swung through de la Ronde's against the British right. In the dark, the fog and the smoke, the fighting broke into confused clashes; and the Twenty-first, newly arrived, drove Coffee's men back.",
    "The British fall back": "About half past nine the British fell back, and by ten the fighting was over. The Ninety-third came up in the night.",
    "Back to the Rodriguez Canal": "At four in the morning Jackson drew back about two miles, to the Rodriguez Canal: a disused millrace that ran from the river back into the swamp. There the dry ground was somewhat more than half a mile across, with the river upon one hand and the swamp upon the other. His men cut the levee to flood the ground in front; but the river fell, and the flooding failed.",
    "Line Jackson": "Behind the canal the men raised a wall of mud, driving fence rails into the soil and piling earth against them; for the ground was too wet for trenches. It was hardly five feet high, but in places as much as twenty feet thick at the top; and it ran about a mile, from the river into the wood. Over the fortnight that followed, eight batteries were planted along it.",
    "The Carolina burned": "Upon the twenty-seventh a British battery opened upon the Carolina with hot shot, and burned her.",
    "The reconnaissance in force": "On the twenty-eighth, as soon as the mist cleared, Pakenham came on in two columns, the one by the river and the other by the swamp. The Louisiana fired upwards of eight hundred shot that day; and she and the batteries upon the line broke the river column. Upon the swamp flank a Tennessee detachment was driven in. Pakenham called the attack off.",
    "The artillery duel": "Upon the first of January the British opened from batteries built overnight, about six hundred yards from the line: eight eighteen-pounders and carronades in the centre, and guns upon either side. Their first target was the Macarty house, Jackson's headquarters. Across the river, Patterson had guns ashore behind the levee.",
    "The duel ends": "By one o'clock the British fire had stopped. Three American guns had been disabled, and all three were firing again by the eighth; cotton bales tried in the works caught fire. At three Pakenham called off the assault. Once Patterson's battery opened from across the river, the British camp moved back from the bank.",
    "Reinforcements": "Upon the fourth of January some twenty-two hundred and fifty Kentucky militia reached Jackson, only five hundred and fifty of them armed. Upon the sixth Lambert came with the Seventh and Forty-third; about eight thousand British troops had landed. Across the river, Morgan's Louisiana militia held a line with three guns.",
    "The night of the 7th": "Through the night Thornton's boats were dragged along the canal to the river, to carry a force over to the west bank. A dam failed, and the crossing lost four or five hours by Lambert's account.",
    "Over the river": "By half past five Thornton's first five hundred were over.",
    "Dawn": "Dawn showed the British drawn up across two-thirds of the ground between the wood and the river. Jackson had about thirty-two hundred men upon the parapet. Gibbs's brigade was to attack toward Battery Seven, and Keane's by the river, with Lambert's in reserve. There was fog.",
    "The rocket": "At twenty past six a signal rocket went up, and the British guns opened. But the Forty-fourth, which was to carry the fascines and ladders for the ditch and the wall, had gone to the wrong place; and they were fetched only after the column was already moving.",
    "The redoubt": "By the river Rennie's light companies took the unfinished redoubt before the line; and there they were shot down, and Rennie killed.",
    "Gibbs's column": "Gibbs's column came on, and the fog lifted as it neared the line. Carroll's Tennesseans and Adair's Kentuckians fired over the mud wall into it. Keane's Ninety-third Highlanders slanted across the open field to join the attack, and lost more than five hundred men.",
    "Pakenham": "Pakenham was hit in the knee, and then fatally in the body. Gibbs was mortally wounded, and Keane carried off wounded. After about twenty-five minutes the attack had broken, and the columns fell back to rally about four hundred yards out.",
    "Lambert": "Lambert, now in command, sent part of the reserve forward, and then halted it. The Seventh and Forty-third lay down in the stubble, about six hundred and fifty yards from the line; and the assault was not renewed.",
    "The west bank": "Across the river, Thornton had come up the bank. He turned Arnaud's picket, then Davis's Kentuckians; and Morgan's line broke. Patterson's crews spiked their guns, and withdrew. Thornton was wounded, and Gubbins took command.",
    "Half past eight": "By half past eight the musketry before the line had stopped. Behind the mud wall the Americans had lost eleven killed and twenty-three wounded. The British loss that day, by Remini's count, was more than two thousand.",
    "Gubbins recalled": "About ten o'clock a rocket from Gubbins told Lambert that the west bank was won. Dickson advised that about two thousand men would be needed to hold the battery; and Lambert ordered Gubbins back. So the one way past Jackson's line that had been won that day was given up.",
    "Back to camp": "A truce was agreed for burying the dead; and at night the British army went back to its camp.",
    "Ghent": "By the nineteenth of January the British had left Villeré's, and by the twenty-seventh the last of them were back aboard the fleet. They never got past Jackson's line. And the treaty that ended the war had been signed at Ghent upon the twenty-fourth of December, the day after the night battle.",
}
assert set(NARRATION) == {c[1] for c in CHAPTERS}, "every chapter has a narration script, and no script lacks a chapter"
assert JOINED | BRIEF <= set(NARRATION), "a joined or brief chapter that does not exist"
# Cues (ADR-0038): words of a chapter's line tied to the moment of the action they name, a sound, or both, in the order
# they are spoken. `at` is the words, and the cue's moment is the first of them. `t` is the time of the action, a key of
# `unit` above: while the line is read, the clock follows the voice to it. `sound` says what is heard, and `take` is the
# library take that stands in for it until Dave auditions it; a sound with no take is on the search list. The volleys
# are the library's black-powder musketry; volley-6 and volley-7 are Civil War rifle-muskets standing in for flintlocks.
# Moved to the narrator's order, all reconstructed (see sources): Coffee's march and the Carolina's start on 23 December,
# the night attack's advance, Coffee's charge and his falling back, and the 93rd's coming up; 28 December from the
# columns' advance to their withdrawal; the camp's move back on 1 January, and Patterson's battery opening on it; and on 8
# January the 44th's start, Rennie's advance, the line's first fire, the 93rd's slant, the rally, Lambert's reserve,
# the breaking of Morgan's line and the march back to camp. Ten chapters start a few minutes before a recorded hour, so
# the action at that hour falls on its words; those whose first cue is guns or a ship, which the time-lapse does not slow
# for, start five minutes before it, more than one time-lapse step.
def cue(at_, t=None, unit=None, state=None, sound=None, take=None):
    c = dict(at=at_, t=fmt(sec(t)) if t else None, unit=unit, state=state, sound=sound, take=None if take is None else (take if "/" in take else f"flintlock/{take}") + ".m4a")
    return {k: v for k, v in c.items() if v is not None}
def arr(id, after, state):  # the first key of a unit, from `after` on, that puts it in `state`: an arrival
    return next(k["t"] for k in KEYS[id] if sec(k["t"]) >= sec(after) and k.get("state") == state)
CUES = {
    "Villeré's plantation": [cue("surrounded Villeré's house", arr("r95", D(23, "11:00"), "line"), "r95", "line")],
    "Jackson marches": [
        cue("marched at five", D(23, "17:15"), "marines", "column"),
        cue("reached de la Ronde's", arr("coffee", D(23, "17:00"), "line"), "coffee", "line", sound="Coffee's mounted gunmen riding in", take="common/hooves-4"),
        cue("schooner Carolina", D(23, "17:50"), "carolina", "column")],
    "The Carolina": [cue("opened upon the British camp", D(23, "19:30"), "carolina", "firing", sound="the Carolina's broadside from the river", take="heavy-3")],
    "The night attack": [
        cue("marines went in", arr("marines", D(23, "19:55"), "firing"), "marines", "firing", sound="the marines' musketry along the levee", take="common/volley-4"),
        cue("Seventh and Forty-fourth", arr("us7", D(23, "19:50"), "firing"), "us7", "firing"),
        cue("against the British right", arr("coffee", D(23, "20:10"), "firing"), "coffee", "firing"),
        cue("confused clashes", sound="scattered musketry in the dark", take="scatter-3"),
        cue("Twenty-first, newly arrived", arr("r21", D(23, "20:15"), "firing"), "r21", "firing", sound="the 21st's volleys", take="common/volley-5"),
        cue("drove Coffee's men back", D(23, "20:36"), "coffee", "retreat")],
    "The British fall back": [cue("fell back", D(23, "21:31"), "r85", "retreat"), cue("came up in the night", D(23, "22:00"), "r93", "column")],
    "Back to the Rodriguez Canal": [cue("drew back about two miles", D(24, "04:00"), "marines", "column")],
    "Line Jackson": [cue("eight batteries were planted", D(24, "10:00"), "bat1", "line")],
    "The Carolina burned": [cue("opened upon the Carolina", D(27, "07:00"), "carolina", "retreat", sound="a shore battery firing hot shot", take="gun-4")],
    "The reconnaissance in force": [
        cue("came on in two columns", D(28, "08:30"), "r93", "column"),
        cue("Louisiana fired upwards", D(28, "08:50"), "louisiana", "firing", sound="the Louisiana's guns from the river", take="gun-7"),
        cue("batteries upon the line", sound="the guns of the line", take="gun-5"),
        cue("broke the river column", D(28, "09:13"), "r93", "retreat"),
        cue("called the attack off", D(28, "09:34"), "r95", "column")],
    "The artillery duel": [cue("British opened from batteries", D(1, "08:00"), "brC", "firing", sound="eighteen-pounders and carronades opening", take="heavy-3")],
    "The duel ends": [
        cue("fire had stopped", D(1, "13:00"), "brC", "line"),
        cue("called off the assault", D(1, "15:00"), "r85", "column"),
        cue("Patterson's battery opened", D(1, "15:10"), "patterson3", "firing", sound="Patterson's guns across the river", take="gun-6"),
        cue("camp moved back", D(1, "15:30"), "ld14", "column")],
    "Reinforcements": [cue("came with the Seventh", D(6, "12:00"), "r7", "column")],
    "Over the river": [cue("were over", D(8, "05:30"), "r85", "column")],
    "The rocket": [
        cue("signal rocket", sound="a Congreve rocket going up", take="rocket-1"),
        cue("British guns opened", D(8, "06:20"), "brC", "firing", sound="the British guns opening", take="gun-4"),
        cue("were fetched", D(8, "06:22"), "r44", "column"),
        cue("column was already moving", D(8, "06:22:30"), "r21", "charge")],
    "The redoubt": [
        cue("took the unfinished redoubt", D(8, "06:30:40"), "ross", "retreat"),
        cue("shot down", D(8, "06:31:30"), "us7", "firing", sound="the right of the line firing into the redoubt", take="common/volley-5")],
    "Gibbs's column": [
        cue("came on", D(8, "06:35:30"), "r21", "charge"),
        cue("neared the line", arr("r21", D(8, "06:30"), "charge"), "r21", "charge"),
        cue("fired over the mud wall", D(8, "06:37"), "carroll", "firing", sound="the Tennesseans' and Kentuckians' musketry", take="common/volley-4"),
        cue("slanted across the open field", D(8, "06:38"), "r93", "charge")],
    "Pakenham": [cue("columns fell back", D(8, "06:50"), "r21", "retreat")],
    "Lambert": [
        cue("sent part of the reserve forward", D(8, "07:02"), "r7", "column"),
        cue("halted it", arr("r7", D(8, "07:03"), "line"), "r7", "line"),
        cue("lay down in the stubble", arr("r43", D(8, "07:04"), "line"), "r43", "line")],
    "The west bank": [
        cue("come up the bank", t_hit, "r85", "firing", sound="the 85th's musketry against Morgan's line", take="common/volley-7"),
        cue("turned Arnaud's picket", plus(t_hit, BREAK["arnaud"]), "arnaud", "rout"),
        cue("then Davis's Kentuckians", plus(t_hit, BREAK["davis"]), "davis", "rout"),
        cue("Morgan's line broke", plus(t_hit, BREAK["morgan"]), "morgan", "rout", sound="scattered shots as the militia break", take="scatter-3"),
        cue("and withdrew", plus(t_hit, 12), "patterson", "retreat")],
    "Half past eight": [cue("had stopped", D(8, "08:30"), "carroll", "line")],
    "Gubbins recalled": [cue("rocket from Gubbins", sound="a signal rocket across the river, far off", take="rocket-1"), cue("ordered Gubbins back", D(8, "10:30"), "r85", "column")],
    "Back to camp": [cue("went back to its camp", plus(NIGHT, 4), "r21", "column")],
}
assert set(CUES) <= set(NARRATION), set(CUES) - set(NARRATION)
events = [dict(t=t, title=a, text=b, narration=NARRATION[a], **({"joined": True} if a in JOINED else {}), **({"brief": True} if a in BRIEF else {}),
               at=at_, view=v, speed=s, **({"when": w} if w else {}), **({"cues": CUES[a]} if a in CUES else {})) for t, a, b, at_, v, s, w in CHAPTERS]
for e in events:  # without `when` the card speaks the nearest hour (app.js chapterWhen), so it must be near the frame's clock
    s = sec(e["t"]) % 86400; hh = [n % 12 or 12 for n in (int(s // 3600), int(s // 3600) + 1)]; num = re.search(r"\d+", e.get("when", ""))
    assert not num or int(num[0]) in hh, (e["t"], e["when"], "the card's hour is not the frame's")
    assert "when" in e or abs(s - math.floor(s / 3600 + 0.5) * 3600) <= 15 * 60, (e["t"], e["title"], "give it a when")

battle = dict(
    id="new-orleans", name="Battle of New Orleans", date="1814-12-23", dateText="23 December 1814 to 8 January 1815", place="Chalmette, below New Orleans, Louisiana",
    origin=dict(lat=LAT0, lon=LON0), extent=9000, start=START, end=END, sunrise="06:57", sunset="17:17", speed=60, lapse=7200, menPerDot=10,
    water=WATER, terrainExaggeration=3, contourInterval=1, trees=dict(density=0.0012, clear=[PLAIN, WEST_PLAIN]), fields=FIELDS,
    wind=dict(x=0.4, y=0.2), view=dict(x=0, y=0, width=9000),
    sides=dict(american=dict(name="Americans (Jackson)", color="#27497f", light="#6f8fc4", dark="#12254a"),
               british=dict(name="British (Pakenham, then Lambert)", color="#b3331f", light="#d87a68", dark="#5a150c")),
    features=features, units=units, events=events,
    tints=[dict(color="rgba(232,234,236,0.5)", **{"from": D(8, "05:30"), "until": D(8, "06:36")}), dict(color="rgba(232,234,236,0.3)", **{"from": D(1, "06:00"), "until": D(1, "09:30")})],
    outcome={"result": "American victory: the assault on Line Jackson beaten off; the west bank taken and given up", "losses": [
        ["american", "8 January, both banks: 71 by Butler's return of 16 January (13 killed, 39 wounded, 19 missing); on this bank 11 killed and 23 wounded. The whole campaign: 333 (55 killed, 185 wounded, 93 missing)."],
        ["british", "8 January: 2,037 by Remini (291 killed, 1,262 wounded, 484 missing); four returns give 386 killed, 1,516 wounded and 552 missing; Latour says at least 3,000. Pakenham and Gibbs killed, Keane wounded. The campaign: 2,459 by the official returns."]],
        "note": "The peace had been signed at Ghent on 24 December 1814, the day after the night battle. The sources' clock times are the diarists' watches, good to about a quarter of an hour."},
    sources=[
        "Arsène Lacarrière Latour, <a href='https://archive.org/details/historicalmemoi00latogoog' target='_blank'><i>Historical Memoir of the War in West Florida and Louisiana in 1814-15</i></a> (Philadelphia, 1816), with its appendix of Jackson's, Patterson's, Keane's and Lambert's reports and Butler's return: the line, its length and its eight batteries by their distances from the bank, the strengths on the line for the regulars, the New Orleans battalions, the marines, Beale's rifles and Coffee's men, the night battle's times, Morgan's line and Patterson's battery. Latour was Jackson's chief engineer. Read in the Internet Archive's text, not his atlas.",
        "J. Fred Roush, <a href='https://npshistory.com/handbooks/historical/29/' target='_blank'><i>Chalmette National Historical Park</i></a>, National Park Service Historical Handbook 29 (1954, revised 1958): the night battle, the mud rampart, 28 December, 1 January, 8 January, the river's loss of the bank and the guide to the nearby sites.",
        "Wikipedia, <a href='https://en.wikipedia.org/wiki/Battle_of_New_Orleans' target='_blank'>Battle of New Orleans</a>, <a href='https://en.wikipedia.org/wiki/Battle_of_New_Orleans_order_of_battle:_American' target='_blank'>order of battle: American</a> and <a href='https://en.wikipedia.org/wiki/Battle_of_New_Orleans_order_of_battle:_British' target='_blank'>order of battle: British</a> (read 23 October 2026): the British strengths for 8 January from the WO 17 monthly returns and Pringle, the regimental losses, the rocket at 6:20, Remini's totals, and the aggregates for Carroll, Adair, Hinds and Harrison. Remini, Reilly, Owsley and Dickson's journal are quoted only through it.",
        "Places: OpenStreetMap contributors (ODbL) for the Chalmette Monument, the surviving trace of the Rodriguez Canal, the National Cemetery and the Jourdan plantation plaque; the de la Ronde ruins from the Historical Marker Database's position for the Chalmette Plantations marker in the median of St. Bernard Highway, opposite the ruins. The National Register nomination for Chalmette Battlefield (seen only in search excerpts) gives the 200 feet of bank the river has taken.",
        "<i>The London Gazette</i> return of 8 January 1815: the 93rd's loss of about 545 (63 killed, 377 wounded, 105 missing), read from search text of the scanned page. O'Byrne, <a href='https://en.wikisource.org/wiki/A_Naval_Biographical_Dictionary/Money,_Rowland' target='_blank'><i>A Naval Biographical Dictionary</i>, 'Money, Rowland'</a>: Money wounded on the west bank, and lived.",
        "Terrain: USGS 3DEP elevation at 10 m, sampled to 22.5 m. The river is traced from the survey's flattened water surface, and the bank at the line moved out to 200 feet beyond the park's river edge, over about 1.6 km. The modern levee, the refinery's fill and the canal banks are flattened to the height of the natural bank, the drained suburbs raised to sea level and the swamp held below 1 m, so the ground reads as it did in 1815. Sunrise and sunset for 8 January from the NOAA solar formulae, local mean time; the map uses them for every day, so dusk on 23 December falls eleven minutes late.",
        "What is reconstructed: the 1815 bank, the levee and the river road, which are placed 20 and 50 m inside it; the swamp's edge, from Latour's distances; the cane fields' boundaries; Villeré's and Macarty's houses, the redoubt, Morgan's line, Patterson's battery, Arnaud's picket and Thornton's landing, labelled 'about here'; the night battle's ground and the camp, from the plantation names; Keane's advance on 23 December, about 1,680, split evenly among the 85th, 95th and 4th, and where it falls back to; the British columns on 28 December, drawn as the brigades of 8 January; Rennie's party, about 150 by guess, taken from the 4th and 21st, and 100 of their 8 January losses given to it, also by guess; when Patterson's last six guns came ashore, drawn from 7 January; the west bank's militia at the brigade's 640 and Davis's 250, more than Latour's 800; the British march back to camp after dark on 8 January, its time inferred from Lambert's 'until night'; Spotts's two guns of 23 December drawn as Battery 7, which he commanded; and every loss within a day, shared among the units engaged in proportion to their strength. The works are drawn whole from 24 December. Carroll's, Lacoste's and Hinds's men stand on the line from 24 December and Morgan's from 1 January, since the sources read do not say when each took post. The Louisiana's station, crew and guns are not in them either. Jones's light companies on the swamp flank, the two companies each of the 95th and the 7th with Keane, and the rocket troop are not drawn; nor is the 95th on 8 January, since the sources read give no strength for its companies there. Hutchinson's detachment on 28 December is in the caption only.",
    ],
)
json.dump(battle, open(HERE + "battle.json", "w"), indent=1)
print(len(units), "units,", len(events), "events,", len(features), "features,", len(FIELDS), "fields")
# Which units each chapter's frame holds at its moment, so a caption never names a unit the camera leaves out.
def where(u, t):
    ks = [k for k in u["keys"] if sec(k["t"]) <= sec(t)]
    if not ks: return None
    state = next((k["state"] for k in reversed(ks) if "state" in k), "line")
    if state == "hidden": return None
    k = ks[-1]; nxt = [k2 for k2 in u["keys"] if sec(k2["t"]) > sec(t)]
    if nxt and (k["x"], k["y"]) != (nxt[0]["x"], nxt[0]["y"]):
        f = (sec(t) - sec(k["t"])) / (sec(nxt[0]["t"]) - sec(k["t"])); return (k["x"] + f * (nxt[0]["x"] - k["x"]), k["y"] + f * (nxt[0]["y"] - k["y"]))
    return (k["x"], k["y"])
for e in events:
    r = e["view"] / 2; inside_ = [u["id"] for u in units if (p := where(u, e["t"])) and abs(p[0] - e["at"][0]) <= r and abs(p[1] - e["at"][1]) <= r]
    print(f"{e['t']} {e['title']}: {' '.join(inside_)}")
