# Builds battles/meuse-argonne/battle.json. Run from the repo root: python3 battles/meuse-argonne/make.py
# Local metres from 49.2650N 5.1400E (x east, y north). The 26 km square holds the American front of 26 September 1918
# from the edge of the Argonne west of the Aire to the Meuse below Forges: Varennes, Vauquois and Cheppy on the left,
# the Bois de Montfaucon, Montfaucon (-383,582) and Nantillois in the middle, Hill 304, the Mort-Homme and the Meuse
# bank on the right, and along the top the Kriemhilde Stellung at Romagne, Cunel and Brieulles. Places are the research
# note's OpenStreetMap points, kept in latitude and longitude and converted once. The front lines, the German positions
# and the names of the woods are the note's traces off the CMH sketch maps, good to about 500 m, and are labelled
# "about here". The roads, the Meuse, the Aire, the Forges brook and the woods are OpenStreetMap ways (fetch_osm.py).
# Clock times are the French clock, GMT+1, which in this week was also the German clock.
import json, math, re, datetime as dt
HERE = "battles/meuse-argonne/"
LAT0, LON0 = 49.2650, 5.1400
KX, KY = 111320 * math.cos(math.radians(LAT0)), 111320  # tools/fetch_terrain.py's metres per degree
def M(lat, lon): return (round((lon - LON0) * KX), round((lat - LAT0) * KY))
HALF_EXTENT = 13000

# ---- terrain: no water drawn, since the Meuse runs 170 m above the sea; it is drawn as a creek ----
T = json.load(open(HERE + "terrain.json"))
COLS, SP = T["cols"], T["spacing"]; HALF = COLS * SP / 2
assert abs(HALF - HALF_EXTENT) < 1, "terrain.json is not the battle's extent"
assert min(T["z"]) > 0.1, "the page reads 0 as missing data: floor dry ground at 0.1 m"
def z(x, y):
    c, r = int((x + HALF) / SP), int((HALF - y) / SP)
    return T["z"][r * COLS + c] if 0 <= c < COLS and 0 <= r < COLS else None
def on_map(p, margin=0): return max(map(abs, p)) < HALF_EXTENT - margin

# ---- OpenStreetMap (ODbL): roads, the three waters the note names, and the woods as 100 m cells ----
O = json.load(open(HERE + "osm.json"))
WATERS = {"La Meuse": "the Meuse", "L'Aire": "the Aire", "Ruisseau de Forges": "the Forges brook"}
RIVERS = [(WATERS[r["name"]], [tuple(p) for p in r["pts"]]) for r in O["rivers"] if r["name"] in WATERS]
MEUSE = [pts for nm, pts in RIVERS if nm == "the Meuse"]
def seg_near(a, b, p):  # nearest point to p on the segment a-b
    dx, dy = b[0] - a[0], b[1] - a[1]; L2 = dx * dx + dy * dy or 1
    f = max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L2)); return (a[0] + f * dx, a[1] + f * dy)
def dist_to(lines, p): return min(math.dist(p, seg_near(a, b, p)) for l in lines for a, b in zip(l, l[1:]))
def on_land(p, margin=150): return on_map(p) and z(*p) is not None and z(*p) > 0 and dist_to(MEUSE, p) > margin  # not in the Meuse

# ---- places (WGS84), from the note's table of anchors ----
PLACES = {  # OpenStreetMap
    'montfaucon': (49.27023, 5.13473), 'monument': (49.27274, 5.14165), 'avocourt': (49.20677, 5.14236), 'malancourt': (49.24170, 5.18005),
    'esnes': (49.20845, 5.21280), 'cote304': (49.22519, 5.20770), 'mort_homme': (49.22807, 5.25115), 'bethincourt': (49.25245, 5.23343),
    'forges': (49.26247, 5.29146), 'bois_forges': (49.27561, 5.27840), 'gercourt': (49.28407, 5.23822), 'drillancourt': (49.27719, 5.24900),
    'dannevoux': (49.30793, 5.23629), 'consenvoye': (49.28753, 5.28617), 'sivry': (49.32140, 5.26801), 'vilosnes': (49.32995, 5.23327),
    'brieulles': (49.33584, 5.18019), 'cuisy': (49.26750, 5.17922), 'septsarges': (49.28043, 5.16685), 'nantillois': (49.29795, 5.13967),
    'cunel': (49.33596, 5.11601), 'romagne': (49.33177, 5.08322), 'cemetery': (49.33410, 5.09349), 'dame_marie': (49.32467, 5.05775),
    'bantheville': (49.35277, 5.08793), 'cierges': (49.29650, 5.09317), 'ivoiry': (49.27576, 5.09723), 'epinonville': (49.27659, 5.08051),
    'gesnes': (49.30589, 5.06089), 'very': (49.24957, 5.06784), 'cheppy': (49.23093, 5.05811), 'missouri': (49.22482, 5.05614),
    'neuve_grange': (49.22609, 5.08958), 'vauquois_butte': (49.20546, 5.06978), 'vauquois': (49.20340, 5.07289), 'boureuilles': (49.19753, 5.04267),
    'varennes': (49.22690, 5.03617), 'pennsylvania': (49.22594, 5.03174), 'charpentry': (49.25816, 5.03022), 'baulny': (49.26203, 5.01388),
    'montblainville': (49.24747, 5.01243), 'apremont': (49.26849, 4.98757), 'exermont': (49.29437, 5.00628), 'montzeville': (49.19077, 5.22278),
    'chattancourt': (49.21765, 5.26941), 'cumieres': (49.23137, 5.28069), 'hesse': (49.17788, 5.13415), 'neuvilly': (49.16146, 5.05898),
}
P = {k: M(*v) for k, v in PLACES.items()}
DER = {  # the note's derived places and wood names, in local metres, each good to 300 to 500 m and labelled "about here"
    'hill274': (0, 4700), 'madeleine': (-700, 6200), 'eclisfontaine': (-5600, 1500), 'chene_tondu': (-11300, -1600),
    'golfe': (1500, -3500), 'bois_cuisy': (1500, -1000), 'bois_beuge': (-1200, 4200), 'bois_cunel': (-1000, 7000), 'bois_brieulles': (4000, 5800),
    'bois_montfaucon': (-155, -3244), 'bois_cheppy': (-2486, -5607), 'bois_septsarges': (2822, 3575), 'bois_jure': (6479, 3240),
    'bois_ogons': (-722, 5569), 'bois_fays': (72, 6709), 'montrebeau': (-9644, 1547),
}
def off(p, dx, dy): return (p[0] + dx, p[1] + dy)

# ---- the lines, from the note (CMH Maps 2 and 5, about 500 m) ----
def clip(pts):  # the part of a line inside the frame, cut at its edge
    H = HALF_EXTENT - 1; out = []
    for a, b in zip(pts, pts[1:]):
        t0, t1, d = 0.0, 1.0, (b[0] - a[0], b[1] - a[1])
        for k in (0, 1):
            for s in (-1, 1):
                q, r = s * d[k], H - s * a[k]
                if q == 0:
                    if r < 0: t0, t1 = 1, 0
                elif q > 0: t1 = min(t1, r / q)
                else: t0 = max(t0, r / q)
        if t0 <= t1:
            u = (round(a[0] + t0 * d[0]), round(a[1] + t0 * d[1])); v = (round(a[0] + t1 * d[0]), round(a[1] + t1 * d[1]))
            if not out or out[-1] != u: out.append(u)
            out.append(v)
    return out
JUMP = clip([(-13584, -8901), (-12096, -8808), (-10167, -8485), (-9143, -7644), (-8245, -7860), (-7356, -7623), (-6771, -7164), (-5214, -6845),
             (-4694, -6763), (-2901, -7044), (-1996, -7562), (-85, -6409), (1239, -5640), (2565, -5022), (3645, -3351), (4610, -3189), (5560, -2349),
             (6382, -2490), (7724, -2550), (8604, -1937), (9788, -1622), (10675, -1310), (11565, -1149), (13000, -1130)])
EVE26 = [(-11412, -6087), (-10681, -5475), (-8172, -4391), (-8788, -3494), (-8510, -2586), (-7931, -1826), (-7187, -1817), (-6002, -1502), (-5427, -591),
         (-4854, 471), (-4272, 1081), (-3377, 1016), (-1286, 738), (-519, -233), (-601, 68), (-571, -1289), (695, -1274), (2543, -650), (1525, 1600),
         (1201, 2802), (1479, 3710), (3707, 3962), (4898, 3975), (6782, 6334), (7970, 6498), (8288, 5597), (8467, 4242), (9695, 2598), (10926, 803), (13024, 224)]
L28 = [(-10406, 2292), (-9365, 2379), (-8741, 1105), (-7558, 1495), (-7295, 3081), (-4613, 3037), (-4018, 3044), (-2843, 3811), (-2259, 4345), (-1961, 4349),
       (-772, 4438), (1002, 5061), (2787, 5157), (4082, 7207), (4832, 6990), (6630, 6483), (7811, 6949), (8255, 7104)]
L30 = [(-8751, 1557), (-9373, -636)]  # the 35th back on the Baulny ridge
POS1 = [(-13110, -6600), (-9540, -5170), (-7660, -4360), (-5580, -3650), (-3500, -3700), (-860, -2880), (1030, -3030), (1970, -2240), (6690, -1180), (10460, -530)]
ARG_SWITCH = [(-3500, -3700), (-4090, -1970), (-5620, -840), (-6950, -580)]
HAGEN = [(-13350, -3510), (-10700, -3170), (-10520, -2290), (-9220, -1110), (-6950, -580), (-4690, 140), (-2800, 570), (-910, 310), (980, 350), (2490, 670),
         (4760, 1290), (7580, 2120), (10420, 2760)]
HAGEN_LINK = [(1370, -130), (1030, -3030)]
ETZEL = [(30, 620), (1920, 1430), (4740, 2740), (7560, 3860), (10390, 4300)]
GISELHER = [(-13380, -1190), (-11040, 440), (-9630, 1590), (-8140, 2780), (-6640, 4160), (-5700, 4470), (-2860, 4720), (-20, 4490), (1870, 4520), (4700, 5160), (8100, 5610)]
KRIEMHILDE = [(-7060, 6670), (-5730, 6790), (-4120, 6730), (-2900, 7040), (-1370, 6100), (140, 6710), (870, 7990), (2010, 8200), (2950, 8410), (6550, 8290), (8450, 7940)]
KRIEMHILDE_W = [(-7050, 6480), (-7220, 5120), (-8530, 3930), (-10420, 3320), (-12880, 3270)]
def on_x(line, x):  # the point where a line running west to east crosses x
    for a, b in zip(line, line[1:]):
        if min(a[0], b[0]) <= x <= max(a[0], b[0]) and a[0] != b[0]: return (x, round(a[1] + (b[1] - a[1]) * (x - a[0]) / (b[0] - a[0])))
    raise ValueError(x)
def length(pts): return sum(math.dist(a, b) for a, b in zip(pts, pts[1:]))
def at_len(line, s):  # the point s metres along a line
    for a, b in zip(line, line[1:]):
        L = math.dist(a, b)
        if s <= L: return (a[0] + (b[0] - a[0]) * s / L, a[1] + (b[1] - a[1]) * s / L)
        s -= L
    return line[-1]
def on_frac(line, f): p = at_len(line, f * length(line)); return (round(p[0]), round(p[1]))
def heading(a, b): return round(math.degrees(math.atan2(b[0] - a[0], b[1] - a[1])) % 360)
def back(p, d, h): r = math.radians(h); return (round(p[0] - d * math.sin(r)), round(p[1] - d * math.cos(r)))  # d metres behind a unit facing h
def side(p, d, h): r = math.radians(h); return (round(p[0] + d * math.cos(r)), round(p[1] - d * math.sin(r)))  # d metres to its right

# ---- fields: the open ground between the woods, in farm-sized parcels that take their own furrows (after the Somme) ----
CELL = O["cell"]; NC = 2 * HALF_EXTENT // CELL
WOODED = {(i, j) for j, row in enumerate(O["woods"]) for a, b in row for i in range(a, b)}  # j counts rows from the south
def hashf(i, j, s=0): return ((i * 73856093 ^ j * 19349663 ^ s * 83492791) & 0xffff) / 0xffff
PARCEL = 2000
NP = HALF_EXTENT // PARCEL + 1
SEEDS = {(i, j): (i * PARCEL + (hashf(i, j, 1) - 0.5) * PARCEL * 0.8, j * PARCEL + (hashf(i, j, 2) - 0.5) * PARCEL * 0.8) for i in range(-NP, NP + 1) for j in range(-NP, NP + 1)}
def parcel(x, y):
    i0, j0 = round(x / PARCEL), round(y / PARCEL)
    return min(((i, j) for i in range(i0 - 1, i0 + 2) for j in range(j0 - 1, j0 + 2) if (i, j) in SEEDS), key=lambda k: math.hypot(SEEDS[k][0] - x, SEEDS[k][1] - y))
def inside(x, y, poly):
    c = False
    for i in range(len(poly)):
        (xa, ya), (xb, yb) = poly[i], poly[i - 1]
        if (ya > y) != (yb > y) and x < xa + (xb - xa) * (y - ya) / (yb - ya): c = not c
    return c
def area(r): return sum(r[i][0] * r[(i + 1) % len(r)][1] - r[(i + 1) % len(r)][0] * r[i][1] for i in range(len(r))) / 2
def dp(pts, tol):
    if len(pts) < 3: return pts
    (x0, y0), (x1, y1) = pts[0], pts[-1]; Ln = math.hypot(x1 - x0, y1 - y0) or 1
    d = [abs((x1 - x0) * (y0 - y) - (x0 - x) * (y1 - y0)) / Ln for x, y in pts]
    k = max(range(len(pts)), key=d.__getitem__)
    return [pts[0], pts[-1]] if d[k] <= tol else dp(pts[:k + 1], tol)[:-1] + dp(pts[k:], tol)
def rings(S):  # boundary edges with the open cell on the left, linked into loops: outer rings run anticlockwise, holes clockwise
    E = {}
    for i, j in S:
        for (di, dj), e0, e1 in (((0, -1), (i, j), (i + 1, j)), ((1, 0), (i + 1, j), (i + 1, j + 1)), ((0, 1), (i + 1, j + 1), (i, j + 1)), ((-1, 0), (i, j + 1), (i, j))):
            if (i + di, j + dj) not in S: E.setdefault(e0, []).append(e1)
    out = []
    while E:
        s = next(iter(E)); rg = [s]; p = s
        while True:
            q = E[p].pop()
            if not E[p]: del E[p]
            if q == s: break
            rg.append(q); p = q
        r = [(-HALF_EXTENT + u * CELL, -HALF_EXTENT + v * CELL) for u, v in rg]
        k = max(range(len(r)), key=lambda n: math.hypot(r[n][0] - r[0][0], r[n][1] - r[0][1]))
        out.append(dp(r[:k + 1], 90)[:-1] + dp(r[k:] + [r[0]], 90)[:-1])
    return out
cells = {}
for j in range(NC):
    for i in range(NC):
        if (i, j) not in WOODED: cells.setdefault(parcel(-HALF_EXTENT + (i + 0.5) * CELL, -HALF_EXTENT + (j + 0.5) * CELL), set()).add((i, j))
FIELDS = []
for key in sorted(cells):
    rs = rings(cells[key]); outer = [r for r in rs if area(r) > 60000]
    for o in outer:
        for hole in (r for r in rs if area(r) < -40000 and inside(*r[0], o)):  # bridged in, so even-odd and non-zero fills both leave it out
            k = min(range(len(o)), key=lambda n: math.hypot(o[n][0] - hole[0][0], o[n][1] - hole[0][1]))
            o[:] = o[:k + 1] + hole + [hole[0]] + o[k:]
        FIELDS.append([(round(x), round(y)) for x, y in o])

# ---- the clock: 25 September to 1 October 1918, GMT+1 ----
UTC = dt.timezone.utc
T0 = dt.datetime(1918, 9, 25, tzinfo=UTC)
def D(day, hm): return f"1918-{9 if day > 3 else 10:02d}-{day:02d} {hm}"  # D(26, "05:30"); D(1, "03:00") is 1 October
def sec(t): return (dt.datetime.strptime(t, "%Y-%m-%d %H:%M:%S" if t.count(":") == 2 else "%Y-%m-%d %H:%M").replace(tzinfo=UTC) - T0).total_seconds()
def fmt(s): s = round(s); return (T0 + dt.timedelta(seconds=s)).strftime("%Y-%m-%d %H:%M" + (":%S" if s % 60 else ""))
def plus(t, mins): return fmt(sec(t) + mins * 60)
START, END = D(25, "23:00"), D(1, "06:00")

# ---- ground ----
def label(name, p, dx=0, dy=0, **kw): return dict(name=name, at=[round(p[0] + dx), round(p[1] + dy)], **kw)
ROAD_NAMES = {'D 946': "Varennes to Apremont road", 'D 19': "Avocourt to Montfaucon road", 'D 998': "Varennes to Montfaucon road", 'D 15': "Montfaucon to Nantillois road",
              'D 123': "Cheppy to Épinonville road", 'D 964': "Meuse valley road"}
features = [dict(type="road", name=ROAD_NAMES.get(r["ref"], "road"), pts=r["pts"]) for r in O["roads"]]
features += [dict(type="creek", name=nm, pts=[list(p) for p in pts]) for nm, pts in RIVERS]
features += [
    dict(type="trench", name="the front lines of 26 September, both sides' (about here)", pts=JUMP),
    dict(type="trench", name="the German first position (about here)", pts=clip(POS1)),
    dict(type="trench", name="the Argonne Switch (about here)", pts=ARG_SWITCH),
    dict(type="trench", name="the Hagen Stellung (about here)", pts=clip(HAGEN)), dict(type="trench", name="the Hagen Stellung (about here)", pts=HAGEN_LINK),
    dict(type="trench", name="the Etzel Stellung (about here)", pts=ETZEL),
    dict(type="trench", name="the Giselher Stellung (about here)", pts=clip(GISELHER)),
    dict(type="trench", name="the Kriemhilde Stellung (about here)", pts=KRIEMHILDE), dict(type="trench", name="the Kriemhilde Stellung (about here)", pts=KRIEMHILDE_W),
]
# The preparation, 2.30 to 5.30: a row of smoke every kilometre along the German first position.
features += [dict(type="smoke", at=list(on_frac(clip(POS1), (k + 0.5) / round(length(clip(POS1)) / 1000))), rate=20, spread=500, **{"from": D(26, "02:30"), "until": D(26, "05:30")})
             for k in range(round(length(clip(POS1)) / 1000))]
LABELS = [  # (name, place, dx, dy)
    ("MONTFAUCON", 'montfaucon', -250, 230), ("Avocourt", 'avocourt', 0, -220), ("Malancourt", 'malancourt', 380, -40),
    ("Esnes", 'esnes', 0, -220), ("Hill 304", 'cote304', 0, -230), ("the Mort-Homme", 'mort_homme', 0, -230), ("Béthincourt", 'bethincourt', 0, -230),
    ("Forges", 'forges', 0, -220), ("Gercourt", 'gercourt', -350, 120), ("Drillancourt", 'drillancourt', -200, -250), ("Dannevoux", 'dannevoux', -380, 0),
    ("Consenvoye", 'consenvoye', 300, 150), ("Sivry", 'sivry', 260, 0), ("Vilosnes", 'vilosnes', 0, 220), ("Brieulles", 'brieulles', 0, 230),
    ("Cuisy", 'cuisy', 280, 0), ("Septsarges", 'septsarges', 380, 0), ("Nantillois", 'nantillois', 400, -60), ("Cunel", 'cunel', 0, 230),
    ("Romagne", 'romagne', 0, 230), ("Meuse-Argonne American Cemetery (later)", 'cemetery', 300, -250), ("Côte Dame Marie", 'dame_marie', 0, 230),
    ("Bantheville", 'bantheville', 0, 230), ("Cierges", 'cierges', 0, -230), ("Ivoiry", 'ivoiry', 0, 230), ("Épinonville", 'epinonville', -200, -230),
    ("Gesnes", 'gesnes', 0, 230), ("Very", 'very', 0, -220), ("Cheppy", 'cheppy', 350, 0), ("La Neuve Grange", 'neuve_grange', 0, -220),
    ("the Butte de Vauquois", 'vauquois_butte', 0, 230), ("Vauquois (destroyed)", 'vauquois', 300, -200), ("Boureuilles", 'boureuilles', 0, -230),
    ("Varennes", 'varennes', -250, 230), ("Charpentry", 'charpentry', 600, -150), ("Baulny", 'baulny', -300, 200), ("Montblainville", 'montblainville', 0, -230),
    ("Apremont", 'apremont', 0, 230), ("Exermont", 'exermont', 0, 230), ("Montzéville", 'montzeville', 0, -230), ("Chattancourt", 'chattancourt', 0, -230),
    ("Cumières (destroyed)", 'cumieres', 0, -230), ("Forêt de Hesse", 'hesse', 0, 0), ("Neuvilly", 'neuvilly', 0, -230), ("Bois de Forges", 'bois_forges', 400, 0),
]
features += [label(n, P[k], dx, dy) for n, k, dx, dy in LABELS]
DER_LABELS = [  # (name, place, dx, dy), each "about here"
    ("Hill 274", 'hill274', 330, 0), ("Madeleine Farm", 'madeleine', 0, 180), ("Éclisfontaine", 'eclisfontaine', 0, 200), ("Le Chêne Tondu", 'chene_tondu', 0, 0),
    ("the Golfe de Malancourt", 'golfe', 0, 0), ("Bois de Cuisy", 'bois_cuisy', 0, 0), ("Bois de Beuge", 'bois_beuge', 0, 0), ("Bois de Cunel", 'bois_cunel', 0, 0),
    ("Bois de Brieulles", 'bois_brieulles', 0, 0), ("Bois de Montfaucon", 'bois_montfaucon', 0, 0), ("Bois de Cheppy", 'bois_cheppy', 0, 0),
    ("Bois de Septsarges", 'bois_septsarges', 0, 0), ("Bois Jure", 'bois_jure', 0, 0), ("Bois des Ogons", 'bois_ogons', 0, 0), ("Bois du Fays", 'bois_fays', 0, 0),
    ("Bois de Montrebeau", 'montrebeau', 0, 0),
]
features += [label(n + " (about here)", DER[k], dx, dy) for n, k, dx, dy in DER_LABELS]
features += [label("THE ARGONNE", (-12000, -5200), rot=-20), label("the Meuse", (11500, 1500), rot=-45), label("the Aire", (-8900, -2700), rot=-60),
             label("the heights of the Meuse", (11800, 4800), rot=-60)]
for f in features:
    if "at" in f: assert on_land(f["at"], 0) and on_map(f["at"], 100), (f.get("name"), f["at"], "a label off the map")
    for p in f.get("pts", []): assert on_map(p, -1), (f.get("name"), p, "a line off the map")

# ---- order of battle: (id, side, short, name, commander, type, strength, extra) ----
# Every American regiment is drawn as 3,000 men and every German regiment as 1,000, the note's figures from the 35th's
# rifles, V Corps' 37,000 rifles and the 117th Division's 3,300 men [INF]. Where the note does not say which brigade
# led, the brigade it lists first leads, except the 33d: its 129th held the outpost line until two on the 26th, so its
# 66th Brigade leads [INF]. Tanks count vehicles, split by the note from CMH's totals.
def reg(id, short, n, bde, div, cmdr="", strength=3000, note=""): return (id, "american", short, f"{n} Infantry, {bde}, {div}{note}", cmdr, "infantry", strength, {})
D33, D80, D4, D79, D37, D91, D35, D28 = ("33d Division (Bell)", "80th Division (Cronkhite)", "4th Division (Hines)", "79th Division (Kuhn)",
                                        "37th Division (Farnsworth)", "91st Division (Johnston)", "35th Division (Traub)", "28th Division (Muir)")
OOB = [
    # III Corps, Bullard: the right, on the Meuse
    reg("u131", "131st", "131st", "66th Brigade", D33), reg("u132", "132nd", "132nd", "66th Brigade", D33),
    reg("u129", "129th", "129th", "65th Brigade", D33, note="; its outpost battalion held the line in front of the 79th until two on the 26th"),
    reg("u130", "130th", "130th", "65th Brigade", D33),
    reg("u319", "319th", "319th", "159th Brigade", D80), reg("u320", "320th", "320th", "159th Brigade", D80),
    reg("u317", "317th", "317th", "160th Brigade", D80), reg("u318", "318th", "318th", "160th Brigade", D80, note="; lent to the 4th Division on 29 September"),
    reg("u39", "39th", "39th", "7th Brigade", D4, "Col. Bolles, wounded 28 September; then Col. J. K. Parsons", note="; Lt. Col. William E. Holliday killed 27 September"),
    reg("u47", "47th", "47th", "7th Brigade", D4), reg("u58", "58th", "58th", "8th Brigade", D4), reg("u59", "59th", "59th", "8th Brigade", D4),
    # V Corps, Cameron: the centre
    ("u313_2", "american", "313th", "2nd Battalion, 313th Infantry (Col. Claude B. Sweezey), 157th Brigade (Nicholson), 79th Division (Kuhn)", "Maj. Benjamin F. Pepper, killed", "infantry", 1000, {}),
    ("u313_1", "american", "313th", "1st Battalion, 313th Infantry (Col. Claude B. Sweezey), 157th Brigade (Nicholson), 79th Division (Kuhn)", "Maj. Israel Putnam, killed 26 September", "infantry", 1000, {}),
    ("u313_3", "american", "313th", "3rd Battalion, 313th Infantry (Col. Claude B. Sweezey), 157th Brigade (Nicholson), 79th Division (Kuhn)", "Maj. Jesse R. Langley, wounded", "infantry", 1000, {}),
    reg("u314", "314th", "314th", "157th Brigade (Nicholson)", D79, "Col. William H. Oury"),
    reg("u315", "315th", "315th", "158th Brigade (Noble)", D79, "Col. Alden C. Knowles"), reg("u316", "316th", "316th", "158th Brigade (Noble)", D79, "Col. Oscar J. Charles"),
    reg("u145", "145th", "145th", "73rd Brigade", D37), reg("u146", "146th", "146th", "73rd Brigade", D37),
    reg("u147", "147th", "147th", "74th Brigade", D37), reg("u148", "148th", "148th", "74th Brigade", D37),
    reg("u363", "363rd", "363rd", "182nd Brigade (Brig. Gen. Foltz; from about 9 a.m. on the 26th Col. H. C. Jewett)", D91),
    reg("u364", "364th", "364th", "182nd Brigade (Foltz, then Jewett)", D91),
    reg("u362", "362nd", "362nd", "181st Brigade", D91), reg("u361", "361st", "361st", "181st Brigade", D91),
    # I Corps, Liggett: the left, from Vauquois into the Aire valley and the Argonne's edge
    reg("u137", "137th", "137th", "69th Brigade (Nuttman)", D35, "Col. Clad Hamilton"),
    reg("u138", "138th", "138th", "69th Brigade (Nuttman)", D35, "Col. Henry Howland, wounded; then Lt. Col. H. W. Parker"),
    reg("u139", "139th", "139th", "70th Brigade (Walker)", D35, "Lt. Col. Carl Ristine"), reg("u140", "140th", "140th", "70th Brigade (Walker)", D35, "Lt. Col. Channing E. Delaplane"),
    reg("u109", "109th", "109th", "55th Brigade", D28), reg("u110", "110th Inf.", "110th", "55th Brigade", D28),
    reg("u111", "111th", "111th", "56th Brigade", D28), reg("u112", "112th", "112th", "56th Brigade", D28),
    # the relief: the 3d (III Corps reserve) and 32d (V Corps reserve) on 30 September, the 1st (Army reserve) on 1 October
    reg("u3_4", "4th Inf.", "4th", "3d Division", "III Corps reserve"), reg("u3_7", "7th Inf.", "7th", "3d Division", "III Corps reserve"),
    reg("u3_30", "30th Inf.", "30th", "3d Division", "III Corps reserve"), reg("u3_38", "38th Inf.", "38th", "3d Division", "III Corps reserve"),
    reg("u125", "125th", "125th", "32d Division", "V Corps reserve"), reg("u126", "126th", "126th", "32d Division", "V Corps reserve"),
    reg("u127", "127th", "127th", "32d Division", "V Corps reserve"), reg("u128", "128th", "128th", "32d Division", "V Corps reserve"),
    reg("u1_16", "16th Inf.", "16th", "1st Division", "Army reserve"), reg("u1_18", "18th Inf.", "18th", "1st Division", "Army reserve"),
    reg("u1_26", "26th Inf.", "26th", "1st Division", "Army reserve"), reg("u1_28", "28th Inf.", "28th", "1st Division", "Army reserve"),
    # tanks
    ("t344", "american", "344th", "344th Tank Battalion, 1st U.S. Tank Brigade: Renault FT light tanks, spread along the 35th Division's front", "Lt. Col. George S. Patton Jr. (the brigade), wounded near Cheppy", "armor", 70, {}),
    ("t345", "american", "345th", "345th Tank Battalion, 1st U.S. Tank Brigade: Renault FT light tanks with the 28th Division", "", "armor", 70, {}),
    ("tsch", "american", "Schneiders", "French-crewed Schneider tanks with the 1st U.S. Tank Brigade", "", "armor", 28, {}),
    ("tfr79", "american", "French tanks", "French light tanks and St-Chamonds of the 3d U.S. Tank Brigade with the 37th and 79th Divisions", "", "armor", 100, {}),
    ("tfr91", "american", "French tanks", "French light tanks and St-Chamonds of the 3d U.S. Tank Brigade with the 91st Division", "", "armor", 100, {}),
    # Germans: in line on the 26th, west to east (CMH), the boundaries between divisions inferred
    ("lw_w", "german", "2nd Ldw.", "A regiment of the 2nd Landwehr Division (Württemberg), Group Argonne, Third Army (Einem)", "", "infantry", 1000, {}),
    ("lw_c", "german", "2nd Ldw.", "A regiment of the 2nd Landwehr Division (Württemberg), Group Argonne", "", "infantry", 1000, {}),
    ("lw_e", "german", "2nd Ldw.", "A regiment of the 2nd Landwehr Division (Württemberg), Group Argonne", "", "infantry", 1000, {}),
    ("gd1_1", "german", "1st Foot Gds", "1st Foot Guards, 1st Guard Division, Group Argonne", "", "infantry", 1000, {}),
    ("gd1_f", "german", "Gd Fusiliers", "Guard Fusiliers, 1st Guard Division, Group Argonne", "", "infantry", 1000, {}),
    ("gd1_x", "german", "1st Gd Div.", "A third regiment of the 1st Guard Division, Group Argonne", "", "infantry", 1000, {}),
    ("ir157", "german", "IR 157", "Infantry Regiment 157, 117th Division, Group Meuse West, Fifth Army (Marwitz)", "", "infantry", 1000, {}),
    ("rir11", "german", "RIR 11", "Reserve Infantry Regiment 11, 117th Division, Group Meuse West", "", "infantry", 1000, {}),
    ("rir22", "german", "RIR 22", "Reserve Infantry Regiment 22, 117th Division, Group Meuse West", "", "infantry", 1000, {}),
    ("rir36", "german", "RIR 36", "Reserve Infantry Regiment 36, 7th Reserve Division (Generalmajor Wilhelm Ribbentrop), Group Meuse West", "", "infantry", 1000, {}),
    ("rir66", "german", "RIR 66", "Reserve Infantry Regiment 66, 7th Reserve Division (Ribbentrop)", "", "infantry", 1000, {}),
    ("rir72", "german", "RIR 72", "Reserve Infantry Regiment 72, 7th Reserve Division (Ribbentrop)", "", "infantry", 1000, {}),
    # reinforcements, in the order they came
    ("ir147", "german", "IR 147", "Infantry Regiment 147, 37th Division", "", "infantry", 1000, {}),
    ("ir150", "german", "IR 150", "Infantry Regiment 150, 37th Division", "", "infantry", 1000, {}),
    ("ir151", "german", "IR 151", "Infantry Regiment 151, 37th Division", "", "infantry", 1000, {}),
    ("brir7", "german", "BRIR 7", "Bavarian Reserve Infantry Regiment 7, 5th Bavarian Reserve Division", "", "infantry", 1000, {}),
    ("brir10", "german", "BRIR 10", "Bavarian Reserve Infantry Regiment 10, 5th Bavarian Reserve Division", "", "infantry", 1000, {}),
    ("brir12", "german", "BRIR 12", "Bavarian Reserve Infantry Regiment 12, 5th Bavarian Reserve Division", "", "infantry", 1000, {}),
    ("gd5_3fg", "german", "3rd Foot Gds", "3rd Foot Guards, 5th Guard Division, Einem's reserve", "", "infantry", 1000, {}),
    ("gd5_3gg", "german", "3rd Gd Gren.", "3rd Guard Grenadiers, 5th Guard Division", "", "infantry", 1000, {}),
    ("gd5_20", "german", "IR 20", "Infantry Regiment 20, 5th Guard Division", "", "infantry", 1000, {}),
    ("ir111", "german", "IR 111", "Infantry Regiment 111, 52nd Division", "", "infantry", 1000, {}),
    ("ir169", "german", "IR 169", "Infantry Regiment 169, 52nd Division", "", "infantry", 1000, {}),
    ("ir170", "german", "IR 170", "Infantry Regiment 170, 52nd Division", "", "infantry", 1000, {}),
]
BASE = {row[0]: row for row in OOB}
assert len(BASE) == len(OOB), "a unit id twice"

# ---- where each stands: the assault regiments on the jump-off line, the second brigade 1,000 m behind ----
# Divisions' frontages along the line are inferred from the places the note gives each (V Corps: 11,600 yards for
# three divisions); each regiment is centred in its half of its division's front. `H` is the way a division attacked.
H = {"33": 10, "80": 355, "4": 330, "79": 0, "37": 0, "91": 345, "35": 345, "28": 0}
JUMP_AT = {  # (division, x on the jump-off line)
    "u131": ("33", 9300), "u132": ("33", 10900), "u319": ("80", 6600), "u320": ("80", 8000), "u39": ("4", 4100), "u47": ("4", 5300),
    "u314": ("79", 2900), "u145": ("37", -1300), "u146": ("37", 0), "u363": ("91", -4000), "u362": ("91", -2700),
    "u137": ("35", -6600), "u138": ("35", -5200), "u109": ("28", -11500), "u110": ("28", -8800),
}
POS = {id: on_x(JUMP, x) for id, (d, x) in JUMP_AT.items()}
DIV = {id: d for id, (d, x) in JUMP_AT.items()}
c313 = on_x(JUMP, 1300); POS["u313_2"], POS["u313_1"], POS["u313_3"] = side(c313, -220, 0), side(c313, 220, 0), back(c313, 400, 0)
DIV.update(u313_2="79", u313_1="79", u313_3="79")
for lead, sup in (("u131", "u129"), ("u132", "u130"), ("u319", "u317"), ("u320", "u318"), ("u39", "u58"), ("u47", "u59"), ("u314", "u315"),
                  ("u145", "u147"), ("u146", "u148"), ("u363", "u364"), ("u362", "u361"), ("u137", "u139"), ("u138", "u140"), ("u109", "u111"), ("u110", "u112")):
    POS[sup] = back(POS[lead], 1000, H[DIV[lead]]); DIV[sup] = DIV[lead]
POS["u316"] = back(c313, 1000, 0); DIV["u316"] = "79"
POS["u364"] = back(POS["u363"], 1200, H["91"])  # it reached the jump-off line only at 6.30
ASSEMBLY = {id: back(p, 1500, H[DIV[id]]) for id, p in POS.items()}
TANK_START = {"t344": (-6000, -9000), "t345": (-8600, -9600), "tsch": (-5300, -9200), "tfr79": (1000, -8400), "tfr91": (-3400, -9300)}
GER_AT = {  # the German first position, west to east [INF from the note's sectors]
    "lw_w": -11200, "lw_c": -9000, "lw_e": -7300, "gd1_1": -5800, "gd1_f": -4300, "gd1_x": -2800,
    "ir157": -1300, "rir11": 800, "rir22": 2700, "rir36": 4600, "rir66": 7200, "rir72": 9900,
}
GPOS = {id: on_x(POS1, x) for id, x in GER_AT.items()}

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
def appear(id, t, p, h, state="line", **kw): keys(id, [K(t, p, h=h, state=state, **kw)])
for id, p in ASSEMBLY.items(): appear(id, START, p, H[DIV[id]], state="column")
for id, p in TANK_START.items(): appear(id, START, p, 0, state="column")
for id, p in GPOS.items(): appear(id, START, p, 180)
for id in BASE:
    if id not in KEYS: appear(id, START, (0, 0), 0, state="hidden")

# ---- assemble and check ----
assert set(KEYS) == set(BASE), set(KEYS) ^ set(BASE)
for id in KEYS:
    if carried(id, "state") != "hidden" and sec(KEYS[id][-1]["t"]) < sec(END): KEYS[id].append(K(END, last(id)))
TOP = {"infantry": 6, "armor": 8}  # km/h, the fastest any leg may go: foot, and a Renault FT across country [INF]
units = []
for id, side_, short, name, commander, type, strength0, extra in OOB:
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
    state = None
    for k in ks:
        state = k.get("state", state)
        assert state == "hidden" or on_land((k["x"], k["y"])), (id, k["t"], (k["x"], k["y"]), "off the map or in the Meuse")
    units.append(dict(id=id, side=side_, name=name, short=short, commander=commander, type=type, strength=strength0, keys=ks, **extra))
for f in features:
    if f.get("type") == "smoke": assert on_land(f["at"]), (f.get("name"), f["at"])

battle = dict(
    id="meuse-argonne", name="Meuse-Argonne: the opening", date="1918-09-26", dateText="26 September to 1 October 1918",
    place="Between the Argonne and the Meuse, north-west of Verdun, France",
    origin=dict(lat=LAT0, lon=LON0), extent=2 * HALF_EXTENT, start=START, end=END, sunrise="06:30", sunset="18:31", speed=300, lapse=14400, menPerDot=20,
    water=0, terrainExaggeration=2, contourInterval=10, trees=dict(density=0.003), fields=FIELDS, wind=dict(x=0.5, y=0.3), view=dict(x=0, y=0, width=2 * HALF_EXTENT),
    sides=dict(american=dict(name="Americans (First Army, Pershing: III Corps, Bullard; V Corps, Cameron; I Corps, Liggett)", color="#2a55a0", light="#7090c8", dark="#15305e"),
               german=dict(name="Germans (Fifth Army, Marwitz; Third Army, Einem)", color="#4a4a42", light="#8c8c80", dark="#22221e")),
    features=features, units=units, events=[],
    sources=["Terrain: " + T["source"] + ", 30 m, sampled to 32.5 m.", "Roads, the Meuse, the Aire, the Forges brook and the woods: " + O["source"] + "."],
)
json.dump(battle, open(HERE + "battle.json", "w"), indent=1, ensure_ascii=False)
print(len(units), "units (", sum(u["side"] == "american" for u in units), "American,", sum(u["side"] == "german" for u in units), "German ),",
      len(features), "features,", len(FIELDS), "fields of", sum(len(f) for f in FIELDS), "points")
