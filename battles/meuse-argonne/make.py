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
    ("MONTFAUCON", 'montfaucon', -500, 480), ("Avocourt", 'avocourt', 0, -220), ("Malancourt", 'malancourt', 380, -490),
    ("Esnes", 'esnes', 0, -220), ("Hill 304", 'cote304', 0, -230), ("the Mort-Homme", 'mort_homme', 0, -230), ("Béthincourt", 'bethincourt', 0, -230),
    ("Forges", 'forges', 0, -220), ("Gercourt", 'gercourt', -350, 120), ("Drillancourt", 'drillancourt', -200, -250), ("Dannevoux", 'dannevoux', -380, 0),
    ("Consenvoye", 'consenvoye', 300, 150), ("Sivry", 'sivry', 260, 0), ("Vilosnes", 'vilosnes', 0, 220), ("Brieulles", 'brieulles', 0, 230),
    ("Cuisy", 'cuisy', 280, 0), ("Septsarges", 'septsarges', 380, 0), ("Nantillois", 'nantillois', 550, -160), ("Cunel", 'cunel', 0, 230),
    ("Romagne", 'romagne', 0, 230), ("Meuse-Argonne American Cemetery (later)", 'cemetery', 300, -250), ("Côte Dame Marie", 'dame_marie', 0, 230),
    ("Bantheville", 'bantheville', 0, 230), ("Cierges", 'cierges', 0, -230), ("Ivoiry", 'ivoiry', 0, 230), ("Épinonville", 'epinonville', -200, -230),
    ("Gesnes", 'gesnes', 0, 230), ("Very", 'very', 0, -220), ("Cheppy", 'cheppy', 350, 0), ("La Neuve Grange", 'neuve_grange', 0, -220),
    ("the Butte de Vauquois", 'vauquois_butte', 0, 230), ("Vauquois (destroyed)", 'vauquois', 650, -700), ("Boureuilles", 'boureuilles', 0, -230),
    ("Varennes", 'varennes', -250, 230), ("Charpentry", 'charpentry', 0, -230), ("Baulny", 'baulny', -300, 200), ("Montblainville", 'montblainville', 0, -230),
    ("Apremont", 'apremont', 0, 230), ("Exermont", 'exermont', 0, 230), ("Montzéville", 'montzeville', 0, -230), ("Chattancourt", 'chattancourt', 0, -230),
    ("Cumières (destroyed)", 'cumieres', 0, -230), ("Forêt de Hesse", 'hesse', 0, 0), ("Neuvilly", 'neuvilly', 0, -230), ("Bois de Forges", 'bois_forges', 400, 0),
]
features += [label(n, P[k], dx, dy) for n, k, dx, dy in LABELS]
DER_LABELS = [  # (name, place, dx, dy), each "about here"
    ("Hill 274", 'hill274', 330, 0), ("Madeleine Farm", 'madeleine', 0, 180), ("Éclisfontaine", 'eclisfontaine', 0, 200), ("Le Chêne Tondu", 'chene_tondu', 0, 0),
    ("the Golfe de Malancourt", 'golfe', 0, 0), ("Bois de Cuisy", 'bois_cuisy', -650, 650), ("Bois de Beuge", 'bois_beuge', 250, -800), ("Bois de Cunel", 'bois_cunel', 0, 0),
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
# led, the brigade it lists first leads, except the 33d: its 129th held the outpost line until the 79th began relieving it at two on
# the 26th, so its 66th Brigade leads [INF]. Tanks count vehicles, split by the note from CMH's totals.
# Each tank battalion or group is drawn as companies of about 15, the companies of a group side by side and one behind
# another: the engine draws a tank every 50 m in one rank, so 70 in one line would be 3.5 km, three regiments' front.
# The company sizes and their places are inferred; the totals are the note's [INF].
TANK_GROUPS = [  # (group, short, name, commander, the companies' vehicles)
    ("t344", "344th", "344th Tank Battalion, 1st U.S. Tank Brigade: Renault FT light tanks, spread along the 35th Division's front", "Lt. Col. George S. Patton Jr. (the brigade), wounded near Cheppy", [14] * 5),
    ("t345", "345th", "345th Tank Battalion, 1st U.S. Tank Brigade: Renault FT light tanks with the 28th Division", "", [14] * 5),
    ("tsch", "Schneiders", "French-crewed Schneider tanks with the 1st U.S. Tank Brigade", "", [14] * 2),
    ("tfr37", "French tanks", "French light tanks and St-Chamonds of the 3d U.S. Tank Brigade with the 37th Division: half of the 100 with the 37th and 79th", "", [17, 17, 16]),
    ("tfr79", "French tanks", "French light tanks and St-Chamonds of the 3d U.S. Tank Brigade with the 79th Division: half of the 100 with the 37th and 79th", "", [17, 17, 16]),
    ("tfr91a", "French tanks", "French light tanks and St-Chamonds of the 3d U.S. Tank Brigade with the 91st Division's 182nd Brigade: half of the 100 with the 91st", "", [17, 17, 16]),
    ("tfr91b", "French tanks", "French light tanks and St-Chamonds of the 3d U.S. Tank Brigade with the 91st Division's 181st Brigade: half of the 100 with the 91st", "", [17, 17, 16]),
]
TANK_LAYOUT = {5: [(-400, 0), (400, 0), (-400, -350), (400, -350), (0, -700)], 3: [(0, 0), (0, -350), (0, -700)],  # (east, north) from the group's place
               2: [(-400, -1050), (400, -1050)]}  # the Schneiders, behind the 344th's five companies, keep its route on the 26th
COMPANIES, TANK_ROWS = {}, []
for g, short, name, cmdr, sizes in TANK_GROUPS:
    for k, (n, o) in enumerate(zip(sizes, TANK_LAYOUT[len(sizes)])):
        COMPANIES.setdefault(g, []).append((f"{g}_{k + 1}", o))
        TANK_ROWS.append((f"{g}_{k + 1}", "american", short, f"{name}; drawn as {len(sizes)} companies, this one of {n} tanks", cmdr, "armor", n, {}))
TANK_TOTAL = {"t344": 70, "t345": 70, "tsch": 28, "tfr37": 50, "tfr79": 50, "tfr91a": 50, "tfr91b": 50}  # the note's split
assert all(sum(sizes) == TANK_TOTAL[g] for g, *_, sizes in TANK_GROUPS), "a group's companies do not add up to the note's total"
assert all(n <= 20 for *_, sizes in TANK_GROUPS for n in sizes), "a tank company wider than a regiment (a tank every 50 m)"
def reg(id, short, n, bde, div, cmdr="", strength=3000, note=""): return (id, "american", short, f"{n} Infantry, {bde}, {div}{note}", cmdr, "infantry", strength, {})
D33, D80, D4, D79, D37, D91, D35, D28 = ("33d Division (Bell)", "80th Division (Cronkhite)", "4th Division (Hines)", "79th Division (Kuhn)",
                                        "37th Division (Farnsworth)", "91st Division (Johnston)", "35th Division (Traub)", "28th Division (Muir)")
OOB = [
    # III Corps, Bullard: the right, on the Meuse
    reg("u131", "131st", "131st", "66th Brigade", D33), reg("u132", "132nd", "132nd", "66th Brigade", D33),
    reg("u129", "129th", "129th", "65th Brigade", D33, note="; the 79th began relieving its outpost battalion at two on the 26th"),
    reg("u130", "130th", "130th", "65th Brigade", D33),
    reg("u319", "319th", "319th", "160th Brigade", D80), reg("u320", "320th", "320th", "160th Brigade", D80),
    reg("u317", "317th", "317th", "159th Brigade", D80), reg("u318", "318th", "318th", "159th Brigade", D80, note="; lent to the 4th Division on the evening of 26 September"),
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
    *TANK_ROWS,
    # Germans: in line on the 26th, west to east (CMH), the boundaries between divisions inferred
    ("lw_w", "german", "2nd Ldw.", "A regiment of the 2nd Landwehr Division (Württemberg), Group Argonne, Third Army (Einem)", "", "infantry", 1000, {}),
    ("lw_c", "german", "2nd Ldw.", "A regiment of the 2nd Landwehr Division (Württemberg), Group Argonne", "", "infantry", 1000, {}),
    ("lw_e", "german", "2nd Ldw.", "A regiment of the 2nd Landwehr Division (Württemberg), Group Argonne", "", "infantry", 1000, {}),
    ("gd1_1", "german", "1st Foot Gds", "1st Foot Guards, 1st Guard Division, Group Argonne", "", "infantry", 1000, {}),
    ("gd1_f", "german", "2nd Foot Gds", "2nd Foot Guards, 1st Guard Division, Group Argonne", "", "infantry", 1000, {}),
    ("gd1_x", "german", "4th Foot Gds", "4th Foot Guards, 1st Guard Division, Group Argonne", "", "infantry", 1000, {}),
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
TANK_START = {"t344": (-6000, -9000), "t345": (-8600, -9600), "tsch": (-6000, -9000), "tfr37": (-700, -8600), "tfr79": (2000, -7600), "tfr91a": (-4300, -8600), "tfr91b": (-2900, -8900)}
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
for g, p in TANK_START.items():
    for c, o in COMPANIES[g]: appear(c, START, off(p, *o), 0)
for id, p in GPOS.items(): appear(id, START, p, 180)
for id in BASE:
    if id not in KEYS: appear(id, START, (0, 0), 0, state="hidden")
def hold_until(id, t0):  # stand until the minute before t0, then turn and go
    if sec(t0) - sec(KEYS[id][-1]["t"]) > 120: keys(id, [K(plus(t0, -1), last(id))])
def at(id, t, **kw): hold_until(id, t); keys(id, [K(t, last(id), **kw)])  # a change in place
def hide(id, t): at(id, t, state="hidden")
def fire(id, t0, t1, after="line"): at(id, t0, state="firing"); at(id, t1, state=after)
def go(id, t0, t1, pts, h=None, state="line", moving="column"):  # from where it stands at t0 along pts, arriving at t1
    hold_until(id, t0)
    pts = [last(id)] + [p for p in pts]; d = [0]
    for a, b in zip(pts, pts[1:]): d.append(d[-1] + math.dist(a, b))
    if d[-1] < 1: return at(id, t1, state=state, **({"h": h} if h is not None else {}))
    span = sec(t1) - sec(t0); ks = []
    for i, (a, b) in enumerate(zip(pts, pts[1:])):  # no leg over 1,200 m or two and a half hours
        L = math.dist(a, b); n = max(1, math.ceil(L / 1200), math.ceil(span * L / d[-1] / 9000))
        for k in range(1 if i or ks else 0, n + 1):
            f = k / n; s = d[i] + f * L
            ks.append(K(fmt(sec(t0) + span * s / d[-1]), (a[0] + f * (b[0] - a[0]), a[1] + f * (b[1] - a[1])), h=heading(a, b)))
    ks[0]["state"] = moving; ks[-1]["state"] = state
    if h is not None: ks[-1]["h"] = h
    keys(id, [k for i, k in enumerate(ks) if i == 0 or k["t"] != ks[i - 1]["t"]])
def route(id, t0, stops, moving="line", h=None):  # from where it stands through timed stops: (time, place[, state])
    for i, s in enumerate(stops):
        go(id, t0, s[0], [s[1]], h=h if i == len(stops) - 1 else None, state=s[2] if len(s) > 2 else "line", moving=moving); t0 = s[0]
def troute(g, t0, stops, **kw):  # a tank group's route: each company along it at its own offset
    for c, o in COMPANIES[g]: route(c, t0, [(s[0], off(s[1], *o)) + tuple(s[2:]) for s in stops], **kw)
PACE = 4  # km/h, a column of foot on the road
def walk(id, t0, pts, until=None, kmh=PACE, state="column"):  # from where it stands at a pace; with `until`, stop where it is then; returns the arrival time
    hold_until(id, t0); t, a, ks = sec(t0), last(id), [K(t0, last(id), state=state)]
    for b in pts:
        for k in range(1, max(1, math.ceil(math.dist(a, b) / 1200)) + 1):
            p = (a[0] + (b[0] - a[0]) * k / math.ceil(max(1, math.dist(a, b) / 1200)), a[1] + (b[1] - a[1]) * k / math.ceil(max(1, math.dist(a, b) / 1200)))
            q = (ks[-1]["x"], ks[-1]["y"]); t1 = t + math.dist(q, p) / (kmh / 3.6)
            if until and t1 >= sec(until):
                f = (sec(until) - t) / (t1 - t); ks.append(K(until, (q[0] + f * (p[0] - q[0]), q[1] + f * (p[1] - q[1])), h=heading(q, p))); keys(id, ks); return until
            ks.append(K(fmt(t1), p, h=heading(q, p))); t = t1
        a = b
    keys(id, ks); return ks[-1]["t"]
LOSS = {}  # id: [(t0, t1, men)], losses falling evenly over each span
def lose(id, t0, t1, n): LOSS.setdefault(id, []).append((t0, t1, n))
def smoke(at_, t0, t1, rate=8, spread=400): features.append(dict(type="smoke", at=list(at_), rate=rate, spread=spread, **{"from": t0, "until": t1}))
def d25(hm): return D(25, hm)
def d26(hm): return D(26, hm)
def d27(hm): return D(27, hm)
def d28(hm): return D(28, hm)
def d29(hm): return D(29, hm)
def d30(hm): return D(30, hm)
def d1(hm): return D(1, hm)
SOUTH = {"79": [P['montfaucon'], P['avocourt'], (171, -12900)], "37": [P['ivoiry'], (-1500, -3000), P['avocourt'], (171, -12900)],
         "35": [P['charpentry'], P['varennes'], P['boureuilles'], (-7000, -12900)]}  # the roads out for the relieved divisions [INF]

# ---- the night of 25/26 September: up to the jump-off; the 313th is in place at four, the 314th at half past ----
for id, p in POS.items():
    t0, t1 = ("02:30", "04:00") if id.startswith("u313") else ("03:00", "04:30") if id == "u314" else ("03:30", "05:00")
    go(id, d26(t0), d26(t1), [p], h=H[DIV[id]])
for id, p in (("t344", (-5650, -8700)), ("tsch", (-5650, -8700)), ("t345", (-8800, -9300)), ("tfr37", (-700, -7500)), ("tfr79", (2100, -5800)), ("tfr91a", (-4300, -7500)), ("tfr91b", (-2900, -7700))):
    for c, o in COMPANIES[id]: go(c, d26("03:30"), d26("05:00"), [off(p, *o)], h=0 if id in ("tfr37", "tfr79") else 345, moving="line")

# ---- 26 September: H hour at 5.30 in fog ----
# III Corps. The 33d over the Forges brook and through the Bois de Forges, near Drillancourt about ten, a line along the
# Meuse before noon; the 80th by Béthincourt and Bois Jure to the Meuse by midnight; the 4th by compass past Cuisy, a
# thirty-minute pause at 9.30, Septsarges about ten, the corps objective through Nantillois at 12.30.
route("u131", d26("05:30"), [(d26("08:00"), (9500, 400)), (d26("10:00"), (8300, 1700)), (d26("11:30"), (9000, 3200))], h=60)
route("u132", d26("05:30"), [(d26("08:00"), (10800, 300)), (d26("11:30"), (10200, 1100))], h=60)
route("u129", d26("05:30"), [(d26("09:00"), (9400, -600)), (d26("12:00"), (8200, 2700))], moving="column", h=60)
route("u130", d26("05:30"), [(d26("09:00"), (10600, -1000)), (d26("12:00"), (9600, 600))], moving="column", h=60)
route("u319", d26("05:30"), [(d26("07:30"), (6700, -1300)), (d26("10:00"), (6300, 1500)), (d26("12:30"), (6300, 3200)), (d26("18:00"), (5800, 5000))], h=340)
route("u320", d26("05:30"), [(d26("07:30"), (7500, -700)), (d26("10:30"), (6900, 1800)), (d26("14:00"), (7000, 4300)), (d26("23:00"), (7400, 5900))], h=30)
route("u317", d26("05:30"), [(d26("08:00"), (6900, -2300)), (d26("12:00"), (6500, 1500)), (d26("18:00"), (6000, 4000))], moving="column", h=340)
route("u318", d26("05:30"), [(d26("08:00"), (7700, -1500)), (d26("12:00"), (7200, 1200)), (d26("23:00"), (7300, 4900))], moving="column", h=20)
route("u39", d26("05:30"), [(d26("09:30"), (2800, -500)), (d26("10:00"), (2800, -500)), (d26("11:00"), (2000, 1600)), (d26("12:30"), (1350, 3200))], h=310)
route("u47", d26("05:30"), [(d26("09:30"), (3900, -300)), (d26("10:00"), (3900, -300)), (d26("12:30"), (3700, 3900))], h=330)
route("u58", d26("05:30"), [(d26("09:00"), (3400, -2200)), (d26("12:30"), (2600, -100)), (d26("20:00"), (2700, 350))], moving="column", h=280)
route("u59", d26("05:30"), [(d26("09:30"), (4600, -1400)), (d26("13:00"), (3000, 1600)), (d26("20:00"), (1800, 2200))], moving="column", h=280)
for id in ("u39", "u47"): fire(id, d26("17:30"), d26("18:30"))  # resumed without artillery, stopped at dark
# V Corps. The 313th held nearly five hours at the Golfe de Malancourt from about nine, then up to the Bois de Cuisy and
# its six o'clock attack on Montfaucon with French light tanks, given up at dark; the 314th through Malancourt to a
# kilometre north of it; the 37th out of the Bois de Montfaucon about eleven; the 91st through the Bois de Cheppy and La
# Neuve Grange, into Épinonville and back to the ravine south of it.
for id, golfe, cuisy, charge in (("u313_2", (1250, -3700), (1250, -1100), (450, -350)), ("u313_1", (1700, -3600), (1700, -1000), (900, -250)),
                                 ("u313_3", (1450, -4100), (1500, -1500), (700, -700))):
    route(id, d26("05:30"), [(d26("09:00"), golfe)], h=0)
    fire(id, d26("09:00"), d26("14:00"))
    route(id, d26("14:00"), [(d26("16:30"), cuisy)], moving="column", h=320)
    route(id, d26("18:00"), [(d26("18:45"), charge, "firing")], moving="charge", h=300)
    route(id, d26("18:45"), [(d26("19:45"), cuisy)], moving="retreat", h=320)
route("u314", d26("05:30"), [(d26("07:30"), (2900, -2800), "firing")], h=0); at("u314", d26("08:00"), state="line")
route("u314", d26("08:00"), [(d26("12:00"), (2900, -1650))], h=340)
route("u315", d26("05:30"), [(d26("13:00"), (2900, -2700))], moving="column", h=0)
route("u316", d26("05:30"), [(d26("10:00"), (1300, -4700)), (d26("17:00"), (1400, -2000))], moving="column", h=0)
route("u145", d26("05:30"), [(d26("11:00"), (-1500, -2700)), (d26("18:00"), (-2300, 850))], h=0)
route("u146", d26("05:30"), [(d26("11:00"), (-300, -2500)), (d26("18:00"), (-700, -100))], h=10)
route("u147", d26("05:30"), [(d26("11:00"), (-1500, -3700)), (d26("18:00"), (-2300, -200))], moving="column", h=0)
route("u148", d26("05:30"), [(d26("11:00"), (-300, -3500)), (d26("18:00"), (-1000, -1100))], moving="column", h=10)
route("u363", d26("05:30"), [(d26("09:30"), (-3800, -4500), "firing")], h=345); at("u363", d26("12:00"), state="line")
route("u363", d26("12:00"), [(d26("15:00"), (-4400, -1900)), (d26("18:00"), (-5000, 100))], h=340)
route("u364", d26("05:30"), [(d26("06:30"), POS["u363"])], h=345)  # reaches the jump-off line at 6.30 and goes on at seven
route("u364", d26("07:00"), [(d26("12:00"), (-3800, -5300)), (d26("18:00"), (-5000, -800))], moving="column", h=340)
route("u362", d26("05:30"), [(d26("08:30"), (-2500, -5300)), (d26("12:00"), (-3000, -3000)), (d26("16:30"), (-3900, 800))], h=345)
route("u362", d26("16:30"), [(d26("17:15"), (-4200, 1400), "firing")], moving="charge", h=330)
route("u362", d26("17:15"), [(d26("18:00"), (-3900, 950))], moving="retreat", h=350)
route("u361", d26("05:30"), [(d26("12:00"), (-2700, -4600)), (d26("18:00"), (-3500, -100))], moving="column", h=350)
# I Corps. The 35th round both flanks of Vauquois, the German main line there at 8.30, the hill cleared with tanks at
# 12.30, the right of the 138th beyond Cheppy at 2.38, the attack renewed at 3.30; at dusk the 139th short of Charpentry
# and the 140th on the high ground south of Very. The 28th takes part of Varennes about noon.
route("u138", d26("05:30"), [(d26("08:30"), (-5300, -5700), "firing")], h=345); at("u138", d26("09:30"), state="line")
route("u138", d26("09:30"), [(d26("12:00"), (-5400, -4500)), (d26("14:30"), (-5500, -3500), "firing")], h=345); at("u138", d26("15:30"), state="line")
route("u138", d26("15:30"), [(d26("17:30"), (-5800, -2700))], h=345)
route("u137", d26("05:30"), [(d26("08:30"), (-6700, -5700)), (d26("12:00"), (-6500, -4600)), (d26("14:30"), (-6300, -3900))], h=345)
route("u137", d26("15:30"), [(d26("17:30"), (-7000, -2700))], h=345)
route("u139", d26("05:30"), [(d26("12:00"), (-6600, -5600)), (d26("16:00"), (-6600, -3500))], moving="column", h=345)
route("u139", d26("16:00"), [(d26("18:00"), (-7500, -1800), "firing")], h=345); at("u139", d26("18:30"), state="line")
route("u140", d26("05:30"), [(d26("12:00"), (-5300, -5600)), (d26("16:00"), (-5400, -3300))], moving="column", h=345)
route("u140", d26("16:00"), [(d26("18:00"), (-5700, -2000))], h=345)
route("u109", d26("05:30"), [(d26("12:00"), (-11200, -7000)), (d26("18:00"), (-11000, -5900))], h=0)
route("u110", d26("05:30"), [(d26("12:00"), (-8100, -4600)), (d26("18:00"), (-8500, -3700))], h=345)
route("u111", d26("05:30"), [(d26("12:00"), (-11300, -8000)), (d26("18:00"), (-11100, -6900))], moving="column", h=0)
route("u112", d26("05:30"), [(d26("12:00"), (-8300, -5800)), (d26("18:00"), (-8600, -4700))], moving="column", h=345)
# Tanks: the 1st Tank Brigade at Vauquois and Cheppy, losing more than a third of its strength on the first day; the
# French light tanks with the 313th at six; the French with the 91st behind it on the roads.
for g in ("t344", "tsch"):
    troute(g, d26("05:30"), [(d26("08:30"), (-5800, -7300)), (d26("12:00"), (-5800, -7300))], h=345)
    troute(g, d26("12:00"), [(d26("12:30"), (-5300, -5800)), (d26("14:30"), (-5800, -4200), "firing")], h=345)
    troute(g, d26("15:30"), [(d26("17:00"), (-6000, -4700))], h=345)
troute("t345", d26("05:30"), [(d26("12:00"), (-8300, -5600)), (d26("13:00"), (-8000, -4900), "firing")], h=345)
troute("t345", d26("14:00"), [(d26("15:00"), (-8400, -5600))], h=345)
troute("tfr37", d26("05:30"), [(d26("11:00"), (-900, -3600)), (d26("18:00"), (-1500, -1200))], h=0)
troute("tfr79", d26("05:30"), [(d26("12:00"), (2300, -3600)), (d26("17:30"), (2200, -2000))], h=0)
troute("tfr79", d26("17:30"), [(d26("18:00"), (1700, -1500)), (d26("18:45"), (900, -700))], h=300)  # with the 313th's attack; withdrawn at dark
troute("tfr79", d26("18:45"), [(d26("19:45"), (2300, -2600))], moving="retreat", h=0)
troute("tfr91a", d26("05:30"), [(d26("12:00"), (-4200, -5500)), (d26("18:00"), (-4800, -2200))], h=345)
troute("tfr91b", d26("05:30"), [(d26("12:00"), (-3100, -5200)), (d26("18:00"), (-3600, -1900))], h=345)
# The Germans: the front divisions fire from 5.30 and fall back; the 7th Reserve and the 1st Guard are swamped.
fire("lw_w", d26("05:30"), d26("08:00")); route("lw_w", d26("09:00"), [(d26("11:00"), (-11700, -3300))], moving="retreat", h=180)
fire("lw_c", d26("05:30"), d26("08:00")); route("lw_c", d26("11:00"), [(d26("13:00"), (-9600, -2300))], moving="retreat", h=150)
fire("lw_e", d26("05:30"), d26("09:00")); route("lw_e", d26("10:00"), [(d26("12:30"), (-8200, -600))], moving="retreat", h=150)
fire("gd1_1", d26("05:30"), d26("14:30"), after="retreat"); route("gd1_1", d26("14:30"), [(d26("16:30"), (-6400, -800))], moving="retreat", h=165)
fire("gd1_f", d26("07:30"), d26("12:00"), after="retreat"); route("gd1_f", d26("12:00"), [(d26("14:30"), (-4600, -1500)), (d26("17:00"), (-5500, 1900))], moving="retreat", h=165)
fire("gd1_x", d26("06:00"), d26("09:00"), after="retreat"); route("gd1_x", d26("09:00"), [(d26("12:00"), (-3600, -700)), (d26("17:00"), (-4000, 2400))], moving="retreat", h=170)
fire("ir157", d26("05:30"), d26("10:30"), after="retreat"); route("ir157", d26("10:30"), [(d26("13:00"), (-1700, 2000))], moving="retreat", h=180)
fire("rir11", d26("09:00"), d26("14:00"), after="retreat"); route("rir11", d26("14:00"), [(d26("16:00"), (-300, 900))], moving="retreat", h=150)
fire("rir11", d26("18:00"), d26("19:00"))
fire("rir22", d26("05:30"), d26("07:30"), after="retreat"); route("rir22", d26("07:30"), [(d26("10:00"), (600, 1100), "firing")], moving="retreat", h=120)
at("rir22", d26("15:00"), state="line")
fire("rir36", d26("05:30"), d26("07:30"), after="retreat"); route("rir36", d26("07:30"), [(d26("12:00"), (2600, 4900))], moving="retreat", h=150)
fire("rir66", d26("05:30"), d26("07:30"), after="retreat"); route("rir66", d26("07:30"), [(d26("12:00"), (5200, 6500))], moving="retreat", h=170)
fire("rir72", d26("05:30"), d26("07:30"), after="retreat"); route("rir72", d26("07:30"), [(d26("12:00"), (6400, 6600))], moving="retreat", h=170)
# Overnight the German 37th Division comes in opposite the 79th, unknown to the Americans.
for id, x, dest in (("ir147", -2000, (-2000, 3300)), ("ir150", -700, (-800, 3700)), ("ir151", 600, (400, 3500))):
    appear(id, d26("20:00"), (x, 12900), 180, state="column"); walk(id, d26("20:00"), [dest]); at(id, plus(KEYS[id][-1]["t"], 1), state="line", h=180)

# ---- 27 September: rain at dawn; Montfaucon at 11.45 ----
route("u314", d27("04:00"), [(d27("06:00"), (2300, -400)), (d27("06:30"), (2100, -100), "firing")], h=320)
route("u314", d27("07:00"), [(d27("11:00"), (1200, 700))], h=300)
route("u314", d27("12:00"), [(d27("13:00"), (700, 1500)), (d27("18:00"), (600, 1900))], h=0)
for id, west_east, inside_, north in (("u313_2", (-900, 400), (-650, 600), (-700, 1600)), ("u313_1", (300, 400), (-100, 700), (-200, 1700)),
                                       ("u313_3", (500, 100), (-300, 350), (-450, 1300))):
    route(id, d27("07:00"), [(d27("11:00"), west_east)], moving="column", h=330)  # the 2nd round the west, the 1st and 3rd the east
    route(id, d27("11:00"), [(d27("11:45"), inside_, "firing")], moving="charge", h=0); at(id, d27("12:00"), state="line")
    route(id, d27("15:30"), [(d27("17:30"), north)], h=0)
route("u316", d27("06:45"), [(d27("09:45"), (1400, -500)), (d27("13:00"), (200, 1200))], moving="column", h=0)
route("u315", d27("07:00"), [(d27("12:00"), (1500, 0)), (d27("16:00"), (900, 1000))], moving="column", h=0)
route("u39", d27("06:30"), [(d27("08:30"), (900, 4100), "firing")], h=320)
route("u39", d27("09:45"), [(d27("10:45"), (2400, 3600))], moving="retreat", h=310)
route("u47", d27("06:30"), [(d27("09:00"), (3400, 4700), "firing")], h=340); at("u47", d27("10:00"), state="line")
route("u58", d27("13:00"), [(d27("15:00"), (1700, 1900))], moving="column", h=280)
route("u145", d27("14:00"), [(d27("15:30"), (-3000, 1250), "firing")], h=300)
route("u145", d27("16:30"), [(d27("17:30"), (-2400, 800))], moving="retreat", h=330)
route("u146", d27("12:30"), [(d27("16:00"), (-1400, 1900))], h=0)
route("u147", d27("12:30"), [(d27("16:00"), (-2400, 100))], moving="column", h=0)
route("u148", d27("12:30"), [(d27("16:00"), (-1500, 300))], moving="column", h=0)
route("u364", d27("14:00"), [(d27("16:30"), (-5500, 1300), "firing")], h=330)
route("u364", d27("17:00"), [(d27("18:00"), (-5400, 700))], moving="retreat", h=340)
route("u139", d27("17:30"), [(d27("18:30"), P['charpentry']), (d27("19:45"), (-9000, -500))], h=330)
route("u140", d27("17:30"), [(d27("19:30"), (-6700, -700))], h=345)
route("u137", d27("17:30"), [(d27("19:30"), (-7600, -1700))], moving="column", h=345)
route("u138", d27("17:30"), [(d27("19:30"), (-6600, -1900))], moving="column", h=345)
route("u110", d27("05:00"), [(d27("08:00"), (-9300, -2100))], h=330)
route("u109", d27("08:00"), [(d27("12:00"), (-11400, -4200))], h=0)
route("u111", d27("08:00"), [(d27("12:00"), (-11200, -5300))], moving="column", h=0)
route("u112", d27("08:00"), [(d27("12:00"), (-8700, -3200))], moving="column", h=345)
route("u319", d27("13:00"), [(d27("16:00"), (5300, 6400), "firing")], h=340); at("u319", d27("17:00"), state="line")
route("u320", d27("13:00"), [(d27("16:00"), (6800, 6300))], h=340)
route("u317", d27("13:00"), [(d27("16:00"), (5600, 5300))], moving="column", h=340)
fire("rir22", d27("07:00"), d27("11:45"), after="retreat"); route("rir22", d27("11:45"), [(d27("14:00"), (300, 5000))], moving="retreat", h=180)
fire("rir11", d27("11:00"), d27("11:45"), after="retreat"); route("rir11", d27("11:45"), [(d27("13:30"), (-300, 2900))], moving="retreat", h=180)
route("ir157", d27("11:45"), [(d27("14:00"), (-2800, 4000))], moving="retreat", h=180)
fire("ir150", d27("15:30"), d27("17:00")); fire("ir151", d27("09:00"), d27("10:00"))
route("lw_w", d27("07:00"), [(d27("09:00"), (-11900, -2000))], moving="retreat", h=180)
route("lw_c", d27("05:00"), [(d27("07:00"), (-10600, -200))], moving="retreat", h=150)
route("lw_e", d27("17:00"), [(d27("18:30"), (-7600, 2500))], moving="retreat", h=160)
route("gd1_1", d27("17:30"), [(d27("19:30"), (-7400, 1700))], moving="retreat", h=160)
route("gd1_f", d27("16:00"), [(d27("17:00"), (-5700, 2700))], moving="retreat", h=170)
NORTH = [(2400, 7700), (1500, 9000), (1500, 12900)]  # out of the line by the Meuse's west bank above Brieulles [INF]
for id, rear in (("rir66", (3600, 7400)), ("rir72", (3000, 7000))):  # the 7th Reserve, swamped on the 26th, pulled back off the 80th's ground [INF]
    route(id, d27("13:00"), [(d27("13:30"), last(id), "firing")], h=170)
    route(id, d27("14:00"), [(d27("15:30"), rear)], moving="retreat", h=180)
for id, t in (("rir36", "00:00"), ("rir72", "00:40"), ("rir66", "01:00")):  # the division withdrawn on the 28th [251]
    walk(id, d28(t), NORTH); hide(id, plus(KEYS[id][-1]["t"], 1))
# The 5th Bavarian Reserve into the woods north of Nantillois and along the Meuse; the 5th Guard near Montblainville.
for id, t, path, h in (("brir7", "02:00", [(1000, 12900), (2500, 8500), (4300, 7000)], 120), ("brir10", "02:00", [(1800, 12900), (2200, 8300), (4100, 6000)], 180),
                       ("brir12", "02:00", [(0, 12900), (100, 6700)], 180), ("gd5_3fg", "03:00", [(-12990, 2600), (-10300, 900)], 150),
                       ("gd5_3gg", "03:15", [(-12990, 2600), (-9400, 1300)], 160), ("gd5_20", "03:30", [(-12990, 2600), (-8400, 1700)], 170)):
    appear(id, d27(t), path[0], h, state="column"); walk(id, d27(t), path[1:]); at(id, plus(KEYS[id][-1]["t"], 1), state="line", h=h)
fire("brir7", d27("14:00"), d27("16:00"))

# ---- 28 September: Nantillois at 10.50; the 35th ahead of the army objective at 11.30; rain from six ----
route("u315", d28("07:30"), [(d28("10:50"), (200, 3600)), (d28("13:00"), (100, 4600))], h=0)
route("u315", d28("18:00"), [(d28("18:40"), (-400, 5500), "firing")], moving="charge", h=340)
route("u315", d28("18:40"), [(d28("19:40"), (100, 4600))], moving="retreat", h=0)
route("u316", d28("07:00"), [(d28("08:51"), (-1100, 3900), "firing")], h=340); at("u316", d28("10:15"), state="line")
route("u39", d28("07:00"), [(d28("13:30"), (900, 4900), "firing")], h=330); at("u39", d28("15:00"), state="line")
route("u47", d28("07:00"), [(d28("10:00"), (3800, 5700)), (d28("12:00"), (3600, 6300))], h=340)
route("u58", d28("07:00"), [(d28("12:00"), (1600, 4000))], moving="column", h=330)
route("u59", d28("07:00"), [(d28("12:00"), (2600, 4800))], moving="column", h=340)
route("u145", d28("07:00"), [(d28("12:00"), (-2900, 3500))], h=0)
route("u146", d28("07:00"), [(d28("12:00"), (-2100, 4000))], h=0)
route("u147", d28("07:00"), [(d28("12:00"), (-2900, 2600))], moving="column", h=0)
route("u148", d28("07:00"), [(d28("12:00"), (-2000, 3000))], moving="column", h=0)
route("u362", d28("07:00"), [(d28("09:00"), (-4300, 1600)), (d28("12:00"), (-4300, 3000))], h=345)
route("u363", d28("07:00"), [(d28("12:00"), (-5300, 3000))], h=345)
route("u364", d28("07:00"), [(d28("12:00"), (-6300, 3050))], h=345)
route("u361", d28("07:00"), [(d28("12:00"), (-4000, 2200))], moving="column", h=345)
route("u140", d28("05:30"), [(d28("09:00"), (-9800, 500))], moving="column", h=330)
route("u140", d28("09:45"), [(d28("11:00"), (-10200, 2000), "firing")], h=345); at("u140", d28("12:30"), state="line")
route("u139", d28("06:30"), [(d28("11:30"), (-9400, 2200))], h=345); fire("u139", d28("12:30"), d28("13:30"))
route("u137", d28("06:30"), [(d28("11:30"), (-8600, 1200))], h=345); fire("u137", d28("12:30"), d28("13:30"))
route("u138", d28("06:30"), [(d28("11:30"), (-8000, -100))], moving="column", h=345)
troute("t344", d28("07:00"), [(d28("09:45"), (-9500, 700))], h=330)
troute("t344", d28("09:45"), [(d28("11:00"), (-10100, 1800), "firing")], h=345)
troute("t344", d28("12:00"), [(d28("13:30"), (-7400, -2300))], h=330)
route("u110", d28("07:00"), [(d28("12:00"), (-10900, 100))], h=340)
route("u109", d28("07:00"), [(d28("12:00"), (-12300, -1100))], h=0)
route("u111", d28("07:00"), [(d28("12:00"), (-11800, -2500))], moving="column", h=0)
route("u112", d28("07:00"), [(d28("12:00"), (-10000, -1300))], moving="column", h=340)
for id, dest in (("ir147", (-2000, 5200)), ("ir157", (-3000, 5400)), ("gd1_x", (-3900, 4700)), ("gd1_f", (-5900, 4500)), ("gd1_1", (-7200, 4600)), ("lw_e", (-7700, 3900))):
    route(id, d28("06:30"), [(d28("09:00"), dest)], moving="retreat", h=165)
route("ir150", d28("06:30"), [(d28("08:30"), (-900, 5000), "firing")], moving="retreat", h=180); at("ir150", d28("10:15"), state="line")
route("ir150", d28("11:00"), [(d28("13:00"), (-700, 6000))], moving="retreat", h=180); fire("ir150", d28("18:00"), d28("19:00"))
route("ir151", d28("06:30"), [(d28("10:30"), (800, 5900))], moving="retreat", h=190); fire("ir151", d28("13:30"), d28("15:00"))
route("rir11", d28("06:30"), [(d28("09:00"), (-1000, 6600))], moving="retreat", h=180)
route("rir22", d28("06:30"), [(d28("09:00"), (1700, 6500))], moving="retreat", h=180)
fire("brir10", d28("07:00"), d28("10:00"), after="retreat"); route("brir10", d28("10:00"), [(d28("11:30"), (2400, 7400))], moving="retreat", h=170)
route("brir7", d28("06:00"), [(d28("08:00"), (2900, 8000))], moving="retreat", h=150)
route("lw_w", d28("06:00"), [(d28("08:00"), (-12400, 400))], moving="retreat", h=180)
route("lw_c", d28("06:00"), [(d28("08:00"), (-11200, 1900))], moving="retreat", h=170)
for id, dest in (("gd5_3fg", (-10600, 3700)), ("gd5_3gg", (-9500, 4000)), ("gd5_20", (-8400, 3700))):
    fire(id, d28("06:30"), d28("08:00"), after="retreat"); route(id, d28("08:00"), [(d28("10:00"), dest)], moving="retreat", h=160)
# The 52nd Division marches down to Exermont in the night.
for id, x, dest in (("ir111", -10500, (-10500, 5400)), ("ir169", -9000, (-9200, 5600)), ("ir170", -7600, (-7900, 5300))):
    appear(id, d28("20:00"), (x, 12900), 180, state="column"); walk(id, d28("20:00"), [dest]); at(id, plus(KEYS[id][-1]["t"], 1), state="line", h=180)

# ---- 29 September: Exermont taken at dawn and given up; the 79th "regardless of cost"; the 35th back to Baulny ----
FRONT_35 = {"u137": on_frac(L30, 0.25), "u139": on_frac(L30, 0.75)}
FRONT_35["u138"], FRONT_35["u140"] = off(FRONT_35["u137"], 700, -100), off(FRONT_35["u139"], 700, 0)
route("u140", d29("06:25"), [(d29("08:00"), (-10000, 3300))], h=345); fire("u140", d29("11:00"), d29("11:30"), after="retreat")
route("u140", d29("11:30"), [(d29("13:30"), (-9900, 2000))], moving="retreat", h=345)
route("u139", d29("06:25"), [(d29("08:00"), (-9500, 3500))], h=345); fire("u139", d29("11:00"), d29("12:00"), after="retreat")
route("u139", d29("12:00"), [(d29("13:30"), (-9400, 2300))], moving="retreat", h=345)
for id in FRONT_35: route(id, d29("17:00"), [(d29("19:00"), FRONT_35[id])], moving="retreat", h=300)
for id, dest in (("gd5_3fg", (-10700, 4500)), ("gd5_3gg", (-9600, 4700))):
    route(id, d29("06:30"), [(d29("08:00"), dest)], moving="retreat", h=170)
for id, hit, after_ in (("gd5_3fg", (-10300, 3400), (-10400, 2500)), ("gd5_3gg", (-9700, 3600), (-9800, 2200)), ("gd5_20", (-8800, 3200), (-8800, 2600)),
                        ("ir111", (-11000, 3000), (-11000, 2600)), ("ir169", (-9100, 4100), (-9200, 3200))):
    route(id, d29("11:00"), [(d29("12:30"), hit, "firing")], moving="charge", h=170); at(id, d29("13:00"), state="line")
    route(id, d29("17:30"), [(d29("19:30"), after_)], h=150)
for t0, t1, t2 in (("11:30", "12:00", "12:40"), ("13:00", "13:30", "14:10")):  # two German attacks at Apremont beaten off
    route("lw_c", d29(t0), [(d29(t1), (-11000, 1000), "firing")], moving="charge", h=170)
    route("lw_c", d29(t1), [(d29(t2), (-11200, 1900))], moving="retreat", h=170)
fire("u110", d29("11:30"), d29("14:30"))
route("u315", d29("07:00"), [(d29("08:30"), (-500, 5700), "firing")], moving="charge", h=345)
route("u315", d29("10:30"), [(d29("12:00"), (100, 4600))], moving="retreat", h=0)
route("u316", d29("07:00"), [(d29("08:30"), (-900, 5000), "firing")], h=345); at("u316", d29("14:15"), state="line")
route("u316", d29("16:00"), [(d29("17:00"), (-1300, 3500))], moving="retreat", h=345)
for id, pass_, beuge in (("u313_2", (-1200, 5300), (-1700, 4300)), ("u313_1", (-700, 5400), (-1000, 4400)), ("u313_3", (-950, 5200), (-1350, 4500))):
    route(id, d29("12:00"), [(d29("14:15"), off(pass_, 0, -900))], moving="column", h=345)
    route(id, d29("14:15"), [(d29("15:00"), pass_, "firing")], moving="charge", h=345)
    route(id, d29("16:00"), [(d29("17:00"), beuge)], moving="retreat", h=345)
route("u314", d29("17:00"), [(d29("19:30"), (600, 4000))], moving="column", h=0)
route("u362", d29("07:00"), [(d29("09:00"), (-5000, 4100), "firing")], moving="charge", h=320)
route("u362", d29("10:00"), [(d29("11:30"), (-4400, 3200))], moving="retreat", h=345)
route("u361", d29("07:00"), [(d29("10:00"), (-3700, 3700))], h=345)
fire("u145", d29("07:00"), d29("09:00")); fire("u146", d29("07:00"), d29("09:00"))
route("u39", d29("06:00"), [(d29("07:00"), (1700, 4500))], moving="column", h=330)
route("u47", d29("04:00"), [(d29("05:00"), (3200, 5500))], moving="column", h=340)
route("u58", d29("04:00"), [(d29("05:00"), (1100, 4600)), (d29("07:30"), (800, 5400), "firing")], h=330)
route("u58", d29("10:00"), [(d29("11:30"), (1300, 5300))], moving="retreat", h=330)
fire("u58", d29("14:00"), d29("14:40")); fire("u58", d29("15:30"), d29("16:10"))
route("u59", d29("04:00"), [(d29("05:00"), (2400, 5200)), (d29("07:30"), (2800, 6100), "firing")], h=340); at("u59", d29("09:00"), state="line")
route("u318", d29("02:30"), [(d29("05:00"), (3800, 6300))], moving="column", h=340)
route("u318", d29("05:00"), [(d29("07:30"), (3600, 7000), "firing")], h=340); at("u318", d29("09:00"), state="line")
fire("brir12", d29("05:00"), d29("09:00")); fire("brir10", d29("05:00"), d29("08:00")); fire("ir150", d29("07:00"), d29("10:30")); fire("ir150", d29("14:15"), d29("16:00"))
fire("ir151", d29("05:00"), d29("09:00"))
for t0, t1, t2 in (("14:00", "14:30", "15:00"), ("15:30", "16:00", "16:30")):  # two attacks out of the Bois des Ogons on the 58th, beaten off
    route("ir151", d29(t0), [(d29(t1), (900, 5700), "firing")], moving="charge", h=170)
    route("ir151", d29(t1), [(d29(t2), (800, 5900))], moving="retreat", h=190)
fire("gd1_f", d29("07:00"), d29("10:00")); fire("gd1_x", d29("07:00"), d29("10:00"))

# ---- 30 September: the counter-attacks out of the Bois de Montrebeau; the 3d and 32d relieve the 79th and 37th ----
for t0, t1, t2 in (("09:00", "09:40", "10:30"), ("12:00", "12:40", "13:30"), ("15:00", "15:40", "16:30")):
    route("gd5_3gg", d30(t0), [(d30(t1), (-9300, 1500), "firing")], moving="charge", h=130)
    route("gd5_3gg", d30(t1), [(d30(t2), (-9800, 2200))], moving="retreat", h=130)
    fire("u137", d30(t0), d30(t2))
def relieve(new, old, t_appear, start, via, t_out, div):  # the new regiment 300 m behind the old, which then marches out
    dest = back(last(old), 300, carried(old, "h") or 0)
    appear(new, t_appear, start, 0, state="column"); go(new, t_appear, plus(t_out, -60), via + [dest], h=carried(old, "h"))
    walk(old, t_out, SOUTH[div])
    if KEYS[old][-1]["t"] < END: hide(old, plus(KEYS[old][-1]["t"], 1))
for k, (new, old) in enumerate((("u3_4", "u313_1"), ("u3_7", "u315"), ("u3_30", "u316"), ("u3_38", "u314"))):
    relieve(new, old, d30(f"0{6 + k // 2}:{30 * (k % 2):02d}"), P['malancourt'], [P['montfaucon']], d30(f"12:{15 * k:02d}"), "79")
for k, old in enumerate(("u313_2", "u313_3")): walk(old, d30(f"13:{15 * k:02d}"), SOUTH["79"]); hide(old, plus(KEYS[old][-1]["t"], 1))
for k, (new, old) in enumerate((("u125", "u145"), ("u126", "u146"), ("u127", "u147"), ("u128", "u148"))):
    relieve(new, old, d30(f"0{7 + k // 2}:{30 * (k % 2):02d}"), (-4400, -1700), [P['epinonville']], d30(f"12:{15 * k:02d}"), "37")

# ---- 1 October: the 1st Division in at three; the 35th marches out ----
for k, (new, old) in enumerate((("u1_16", "u137"), ("u1_18", "u139"), ("u1_26", "u138"), ("u1_28", "u140"))):
    dest = off(last(old), 300, 0)
    appear(new, d1(f"00:{15 * k:02d}"), P['boureuilles'], 0, state="column"); go(new, d1(f"00:{15 * k:02d}"), d1("03:00"), [P['varennes'], P['charpentry'], dest], h=300)
    walk(old, d1(f"03:{15 + 10 * k:02d}"), SOUTH["35"], until=END)

# ---- smoke and weather ----
smoke(P['montfaucon'], d27("06:00"), d27("11:45"), rate=12)      # the 79th's guns on Montfaucon's south slope
smoke(DER['bois_beuge'], d27("14:30"), d27("15:30"), rate=10)    # the barrage on the Bois de Beuge
smoke(P['nantillois'], d28("07:00"), d28("10:50"))
smoke(DER['bois_ogons'], d28("14:00"), d28("19:00"))
smoke(P['exermont'], d29("05:30"), d29("12:00"))
FOG, RAIN = "rgba(222,225,230,0.45)", "rgba(150,158,170,0.24)"
TINTS = [dict(color=FOG, **{"from": d26("05:00"), "until": d26("10:00")}), dict(color=RAIN, **{"from": d27("05:30"), "until": d27("08:00")}),
         dict(color=RAIN, **{"from": d28("18:00"), "until": d29("06:00")})]

# ---- losses, keyed to the note's figures: the 35th to about a half by the 30th; the 79th's leading regiments to two-thirds
# by the evening of the 27th and the 158th Brigade to a half by the 29th; the 4th and III Corps a fifth to a quarter; the
# 37th and 91st a third; the 1st Tank Brigade more than a third on the first day; the 7th Reserve and 1st Guard to a third
# on the 26th, the 117th to a half by the 27th, the reinforcements a third by 1 October. The 28th's and the 2nd
# Landwehr's are not in the note: a fifth and a third [INF]. ----
for id in ("u131", "u132"): lose(id, d26("05:30"), d26("12:00"), 450); lose(id, d27("06:00"), d30("18:00"), 150)
for id in ("u129", "u130", "u317"): lose(id, d26("08:00"), d27("12:00"), 200)
for id in ("u319", "u320"): lose(id, d26("05:30"), d26("18:00"), 500); lose(id, d27("13:00"), d27("17:00"), 150)
lose("u318", d29("05:00"), d29("09:00"), 300)
for id, a, b, c in (("u39", 250, 250, 200), ("u47", 300, 150, 150)):
    lose(id, d26("05:30"), d26("12:30"), a); lose(id, d27("06:30"), d27("10:45"), b); lose(id, d28("07:00"), d28("15:00"), c)
lose("u58", d29("05:00"), d29("16:10"), 450); lose("u59", d29("05:00"), d29("09:00"), 350)
for id in ("u313_1", "u313_2", "u313_3"): lose(id, d26("09:00"), d26("19:45"), 200); lose(id, d27("07:00"), d27("12:00"), 133); lose(id, d29("14:15"), d29("17:00"), 100)
lose("u314", d26("07:30"), d26("18:00"), 600); lose("u314", d27("04:00"), d27("13:00"), 400)
lose("u316", d28("08:51"), d28("10:15"), 267); lose("u316", d29("07:00"), d29("17:00"), 1233)  # 17 officers and 250 men by 10.15 on the 28th
lose("u315", d28("07:30"), d28("19:40"), 600); lose("u315", d29("07:00"), d29("12:00"), 900)
for id in ("u145", "u146"): lose(id, d26("05:30"), d26("18:00"), 400); lose(id, d27("12:30"), d27("17:30"), 200); lose(id, d28("07:00"), d29("09:00"), 400)
for id in ("u147", "u148"): lose(id, d26("08:00"), d28("12:00"), 300)
lose("u362", d26("05:30"), d26("18:00"), 400); lose("u362", d28("07:00"), d28("12:00"), 200); lose("u362", d29("07:00"), d29("11:30"), 400)
lose("u363", d26("05:30"), d26("18:00"), 500); lose("u363", d28("07:00"), d28("12:00"), 300)
lose("u364", d27("14:00"), d27("18:00"), 300); lose("u364", d28("07:00"), d28("12:00"), 200); lose("u361", d29("07:00"), d29("10:00"), 300)
for id, spans in (("u138", ((d26("05:30"), d26("17:30"), 600), (d27("17:30"), d27("19:30"), 100), (d28("06:30"), d28("11:30"), 300), (d29("06:25"), d29("19:00"), 300), (d30("09:00"), d30("16:30"), 200))),
                  ("u137", ((d26("05:30"), d26("17:30"), 500), (d28("06:30"), d28("13:30"), 400), (d29("06:25"), d29("19:00"), 300), (d30("09:00"), d30("16:30"), 300))),
                  ("u139", ((d26("16:00"), d26("18:30"), 300), (d27("17:30"), d27("19:45"), 300), (d28("06:30"), d28("13:30"), 400), (d29("06:25"), d29("19:00"), 500))),
                  ("u140", ((d28("09:45"), d28("12:30"), 700), (d29("06:25"), d29("19:00"), 800)))):
    for s in spans: lose(id, *s)
for id in ("u109", "u110"): lose(id, d26("05:30"), d26("18:00"), 300); lose(id, d27("05:00"), d28("12:00"), 300)
for id in ("u111", "u112"): lose(id, d26("08:00"), d28("12:00"), 200)
for g, n in (("t344", 24), ("t345", 24), ("tsch", 10)):  # spread over the companies
    for k, (c, _) in enumerate(COMPANIES[g]): lose(c, d26("05:30"), d26("18:00"), n // len(COMPANIES[g]) + (k < n % len(COMPANIES[g])))
for id in ("gd1_1", "gd1_f", "gd1_x", "rir36", "rir66", "rir72"): lose(id, d26("05:30"), d26("12:00"), 667)
for id in ("ir157", "rir11", "rir22"): lose(id, d26("05:30"), d26("19:00"), 300); lose(id, d27("07:00"), d27("14:00"), 200)
for id in ("lw_w", "lw_c", "lw_e"): lose(id, d26("05:30"), d29("18:00"), 333)
for id in ("ir147", "ir150", "ir151", "brir7", "brir10", "brir12", "gd5_3fg", "gd5_3gg", "gd5_20"): lose(id, d27("07:00"), d30("18:00"), 333)
for id in ("ir111", "ir169", "ir170"): lose(id, d29("07:00"), d30("18:00"), 333)

# ---- strengths: each unit's losses fall evenly over their span ----
def pose(id, t):  # where a unit is at time t between its keys
    ks = KEYS[id]; a = max((k for k in ks if sec(k["t"]) <= sec(t)), key=lambda k: sec(k["t"])); b = next((k for k in ks if sec(k["t"]) > sec(t)), None)
    if b is None: return (a["x"], a["y"])
    f = (sec(t) - sec(a["t"])) / (sec(b["t"]) - sec(a["t"])); return (a["x"] + f * (b["x"] - a["x"]), a["y"] + f * (b["y"] - a["y"]))
def state_at(id, t): return next((k["state"] for k in reversed(KEYS[id]) if sec(k["t"]) <= sec(t) and "state" in k), None)
def curve(pts, base):
    def f(s):
        if s < pts[0][0]: return base
        on = [(a, b) for a, b in zip(pts, pts[1:]) if a[0] <= s <= b[0]]
        if not on: return pts[-1][1]
        (s0, v0), (s1, v1) = on[-1]
        return v1 if s1 == s0 else round(v0 + (s - s0) / (s1 - s0) * (v1 - v0))
    return f
for id in KEYS: KEYS[id].sort(key=lambda k: sec(k["t"]))
for id, spans in LOSS.items():
    spans = sorted(spans, key=lambda s: sec(s[0])); cur, pts = BASE[id][6], []
    for t0, t1, n in spans:
        assert state_at(id, t0) not in (None, "hidden") and state_at(id, t1) not in (None, "hidden"), (id, t0, t1, "losses while off the map")
        assert not pts or sec(t0) >= pts[-1][0], (id, t0, "loss spans overlap")
        pts += [(sec(t0), cur), (sec(t1), cur - n)]; cur -= n
    s_at = curve(pts, BASE[id][6]); have = {k["t"] for k in KEYS[id]}
    for s, _ in pts:
        t = fmt(s)
        if t not in have: KEYS[id].append(K(t, pose(id, t))); have.add(t)
    KEYS[id].sort(key=lambda k: sec(k["t"]))
    for k in KEYS[id]: k["strength"] = s_at(sec(k["t"]))
def strength(id, t): return next((k["strength"] for k in reversed(KEYS[id]) if sec(k["t"]) <= sec(t) and "strength" in k), BASE[id][6])
# The figures the note gives
assert all(strength(id, d30("18:00")) == 1500 for id in ("u137", "u138", "u139", "u140")), "the 35th to about a half by 30 September"
assert all(strength(id, d27("18:00")) == 2000 for id in ("u314",)) and all(strength(id, d27("18:00")) == 667 for id in ("u313_1", "u313_2", "u313_3")), "the 79th's leading regiments to two-thirds by the 27th"
assert all(strength(id, d29("18:00")) == 1500 for id in ("u315", "u316")), "the 158th Brigade to a half by the 29th"
assert BASE["u316"][6] - strength("u316", d28("10:15")) == 267, "the 316th: 17 officers and 250 men by 10.15 on the 28th"
assert all(strength(id, d26("12:00")) == 333 for id in ("gd1_1", "gd1_f", "gd1_x", "rir36", "rir66", "rir72")), "the 7th Reserve and 1st Guard to a third"
assert all(strength(id, d27("14:00")) == 500 for id in ("ir157", "rir11", "rir22")), "the 117th to a half by the 27th"
assert sum(BASE[id][6] - strength(id, d26("18:00")) for g in ("t344", "t345", "tsch") for id, _ in COMPANIES[g]) * 3 > 70 + 70 + 28, "the 1st Tank Brigade: more than a third on the first day"
BUSY = {"skirmish", "firing", "charge", "retreat", "rout"}
for id in KEYS: assert state_at(id, END) not in BUSY, (id, state_at(id, END), "a last key busy holds time-lapse to the end")

# Units closer than 300 m on the hour, when neither is charging or firing at the other: blocks that would merge.
CLOSE = []
for s in range(int(sec(d26("00:00"))), int(sec(END)) + 1, 1800):
    t = fmt(s); live = [(id, pose(id, t)) for id in KEYS if state_at(id, t) not in (None, "hidden")]
    for i, (a, pa) in enumerate(live):
        for b, pb in live[i + 1:]:
            near = 300 if BASE[a][1] == BASE[b][1] else 500
            if math.dist(pa, pb) < near and not {state_at(a, t), state_at(b, t)} & {"charge", "firing", "column", "retreat"}: CLOSE.append((t, a, b, round(math.dist(pa, pb))))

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

# ---- chapters: (time, title, text, camera centre, metres across, playback speed, when) ----
# `when` holds the clock time the sources record, GMT+1, written as the war diaries wrote it. Every fact is the note's.
WHOLE = ((0, 0), 2 * HALF_EXTENT)
FRONT26 = ((0, -4000), 24000)  # the first day's whole front, the jump-off line in the lower half
CHAPTERS = [
    (d25("23:30"), "The heavy guns", "Wednesday 25 September 1918. Pershing's First Army has nine divisions on a front of about 30 km between the Argonne forest and the Meuse, five of them new to battle; eight are on this map, and the 77th is off it to the west, in the forest. At 11.30 the heavy corps and army artillery opens, half an hour before D day. The 79th's field order, issued at 1.30 that afternoon, gave neither D day nor H hour, and its two leading regiments marched for the line at seven.", *FRONT26, 300, "11.30 p.m."),
    (d26("02:30"), "2,711 guns", "At 2.30 a.m. 2,711 guns open three hours of preparatory fire. In Truman's words, 'the sky was red from one end to the other'. Behind the German front lie four belts of works, 15 to 24 km deep; the third, the Kriemhilde Stellung, runs along the top of this map, and the plan is to break through it, 16 km, on the first day. Montfaucon's butte, about 336 m, is the German observatory over the whole sector. At two the 79th began relieving the 129th Infantry's outpost battalion.", *FRONT26, 120, "2.30 a.m."),
    (d26("05:30"), "H hour", "H hour all along the front at 5.30, an hour before sunrise, in fog. In front of the 79th the barrage moves north in 100-metre bounds every four minutes; in front of the 91st, 100 yards every five. On the left the 35th's 137th goes round the west of the Butte de Vauquois, mine-cratered since 1915, and the 138th round the east, while G Company of the 139th mops up the hill. On the right the 33d crosses the Forges brook, 'a spongy shell-torn morass', on boards, and the 4th advances by compass. The army has 419 tanks and 840 aircraft.", *FRONT26, 120, "5.30 a.m."),
    (d26("08:30"), "Vauquois", "'Impossible to find line,' the 35th reports at 8.15. At 8.30 it reaches the German main line on Vauquois Hill. Its first prisoners are men of the 2nd Landwehr Division and the 15th Landsturm. Traub had relieved all his infantry regimental and brigade commanders five days before. Patton's 1st U.S. Tank Brigade, 127 American-crewed Renaults and 28 French-crewed Schneiders, is with the division, the 344th Tank Battalion spread along its front.", (-5600, -5800), 2500, 30, "8.30 a.m."),
    (d26("09:00"), "The Golfe de Malancourt", "About nine the 313th's front runs into the Golfe de Malancourt, about 3 km beyond the first German line, and is held there nearly five hours. The 79th attacks with Nicholson's 157th Brigade, the 313th on the left and the 314th on the right, two battalions abreast in each, and Noble's 158th Brigade about 1,000 m behind. The 314th has taken Malancourt early. The division's objectives are Malancourt, Montfaucon and Nantillois.", (1600, -3300), 2500, 30, "about 9 a.m."),
    (d26("09:30"), "Past Montfaucon in the fog", "At 9.30 the 4th's barrage pauses thirty minutes at the German intermediate position south of Cuisy, and the 47th's 3rd Battalion passes through its 2nd. The 39th's 3rd Battalion clears Cuisy and takes twelve German 77s there. The 39th's 1st Battalion, lost in the fog, fights round Montfaucon's east slope until 3 p.m. and takes more than 100 prisoners. Montfaucon lies across the corps boundary, in the 79th's zone.", (2800, -200), 3000, 30, "9.30 a.m."),
    (d26("10:00"), "The fog lifts", "About ten the fog lifts. The 4th takes an undamaged battery near Septsarges, the 80th is near the Bois de Sachet, and the 33d near Drillancourt; the 33d has a line along the Meuse before noon. Across the river, German guns on the heights of the east bank fire into III Corps' flank, as they will all week. The 7th Reserve Division opposite III Corps was 'swamped on the opening attack without offering any considerable resistance'.", *WHOLE, 120, "about 10 a.m."),
    (d26("11:00"), "Out of the Bois de Montfaucon", "About eleven the 37th comes out of the Bois de Montfaucon, south of the butte. On its left the 91st took La Neuve Grange in the morning and is held there by machine guns until about noon; Brig. Gen. Foltz of its 182nd Brigade was relieved about nine by Col. H. C. Jewett. Facing the 79th is the German 117th Division, about 3,300 men, second class and still recovering from Amiens.", (-1500, -2800), 3000, 120, "about 11 a.m."),
    (d26("12:30"), "The corps objective", "At 12.30 the 4th's 7th Brigade is on the corps objective, an east-west line through Nantillois, with about 1,700 prisoners and more than 40 guns. On the 26th the line goes forward about 5 miles either side of Montfaucon. In the Aire valley the 28th took part of Varennes about noon, and Vauquois Hill is cleared with tanks at 12.30.", (2500, 2500), 5000, 120, "12.30 p.m."),
    (d26("14:00"), "Hines asks to cross", "About two Hines asks III Corps to let the 4th cross into the 79th's sector and take the 117th Division in the flank by Nantillois. At 3.30 the corps orders only 'strong patrols to the west'. By eight the 8th Brigade will be in place for a dawn attack west, and shortly after midnight the corps will cancel it. At 2.50 V Corps' Cameron 'desires attack pushed'; the message reaches Nicholson at 5.35.", (900, 1500), 3000, 30, "about 2 p.m."),
    (d26("14:38"), "Cheppy", "At 2.38 Traub's message puts the right of the 138th beyond Cheppy, where its M Company has about 300 prisoners. Maj. Sauerwein of its 1st Battalion was killed near Cheppy at 9.45, and near Cheppy that day Patton is wounded organising an attack on machine-gun nests. At 3.30 the 35th renews its attack from Cheppy. The 1st Tank Brigade loses more than a third of its strength on the first day.", (-5800, -3700), 2500, 120, "2.38 p.m."),
    (d26("18:00"), "The 313th and the tanks", "At six the 313th makes its last attack of the day on Montfaucon, down the valley slope with French light tanks, under heavy machine-gun fire. It is given up at dark: the tanks withdraw, and the regiment goes back to the Bois de Cuisy. Maj. Israel Putnam of its 1st Battalion is killed. The 314th, about a kilometre north of Malancourt, digs in in a former German trench. At 5.30 the 4th resumed without artillery and was stopped at dark.", (1200, -500), 3500, 30, "6 p.m."),
    (d26("18:30"), "Night", "Sunset is at 6.31. The 91st has gained 8 km; it entered Épinonville and has fallen back to the ravine south of it, its command post at the Very crossroads. The 35th's 140th is on the high ground south of Very with no casualties, and the 139th digs in, Maj. Stepp killed; the division is short of Charpentry. In the Argonne the 77th has gone less than 2 km. The German first position is in American hands. Overnight the 80th reaches the Meuse on its right, and the German 37th Division arrives opposite the 79th, unknown to the Americans.", *WHOLE, 300, "dusk"),
    (d27("07:00"), "Montfaucon", "Friday: a rainstorm at dawn. The 314th went forward at four in darkness, fired on from both flanks, and its 3rd Battalion carried the strongpoint in front at dawn. The guns open on Montfaucon's south slope at six. At seven the 313th leaves the Bois de Cuisy down into the valley. At eleven its 2nd Battalion enters Montfaucon from the west and its 1st and 3rd from the east, and at 11.45 'the conquest is completed'. Sweezey's 'Took town of Montfaucon' reaches division at 1.30. Both leading battalions of the 316th are in the town by one.", (200, 0), 3000, 120, "7 a.m."),
    (d27("15:30"), "The Bois de Beuge", "Word comes at 1.30 and 2.25 of a German counter-attack from Cierges; it never comes. The guns fire on the Bois de Beuge from 2.30 to 3, and the 313th's attack at 3.30 is halted in the open fields north of Montfaucon; at dusk it stops a kilometre north of the town. On the right the 4th's 39th, going down the north slope of Hill 266, broke at about 9.45 under fire from the Bois des Ogons, the Bois de Fays and Nantillois, and fell back to the Bois de Septsarges, Lt. Col. William E. Holliday killed. This afternoon the 58th moves from Cuisy to Septsarges to guard the division's left.", (-300, 2200), 3500, 60, "3.30 p.m."),
    (d27("16:30"), "Éclisfontaine and Ivoiry", "At 4.30 the 91st's 364th takes Éclisfontaine and Les Bouleaux Bois, then withdraws south of the Éclisfontaine-Varennes road before an army barrage. This afternoon the 37th takes Ivoiry and gives it up. By the morning three full German divisions and part of a fourth were on their way. The 5th Bavarian Reserve, pushed forward to steady the 117th and the 7th Reserve, is engaged at Dannevoux, where the 80th takes the Bois de Dannevoux.", (-4300, 1300), 3500, 60, "4.30 p.m."),
    (d27("17:30"), "Charpentry and Baulny", "At 4.30 a message from Pershing reached Traub: 'He expects the Division to move forward now.' At 5.30 the 35th attacks, and the 139th takes Charpentry and then Baulny, Capt. Haftle's 3rd Battalion going into Baulny soon after dark. Its commander, Lt. Col. Ristine, is cut off past Charpentry, hides the next day and gets back. Early this morning the 28th took Montblainville across the Aire, and the German 5th Guard Division, Einem's reserve, came into line near Montblainville.", (-8300, -900), 3500, 120, "5.30 p.m."),
    (d28("07:00"), "Nantillois", "Saturday. Relief orders reached the 313th at two, and the 158th Brigade passes through. The 79th's H hour is seven; the 315th attacks without a covering barrage at 7.30, and at 10.50 its leading battalions enter Nantillois, L Company taking a battery of six 77s at its edge. Maj. J. Baird Atwood of the 316th reports at 8.51 that he is entering the Bois de Beuge, and is killed at nine; from the wood comes 'For God's sake get artillery or we'll be annihilated.' By 10.15 the 316th has lost 17 officers and 250 men. About one the 315th halts on Hill 274. The 4th attacks at seven with full artillery support.", (-200, 2900), 3500, 120, "7 a.m."),
    (d28("11:30"), "Ahead of the army objective", "At 11.30 Traub reports to corps: 'Our line is now approximately in through EXERMONT ahead of American army objective.' Delaplane's 140th went forward at 5.30 to cover the left, the 137th and 139th attacked at 6.30, and the tanks came back at 9.45; the 140th went forward with them and lost heavily. At 12.30 Lt. Breese of the 137th reports the Germans 'counter-attacking South', and at 3.05 the line in the Bois de Montrebeau reports artillery causing severe losses. On the left the 28th takes Apremont.", (-9300, 1500), 4000, 120, "11.30 a.m."),
    (d28("14:00"), "The Bois des Ogons", "About two the 39th is stopped at the south edge of the Bois des Ogons, its Col. Bolles wounded; this morning the 47th fought its way to the north edge of the Bois de Brieulles. On the left the 91st's 361st went through Épinonville to Les Épinettes and the Bois de Cierges, and the 182nd Brigade took Sérieux Farm by noon. At six the 315th makes a second assault on the Bois des Ogons and Madeleine Farm, and a cold rain starts; the 79th's line is half a kilometre north of Nantillois. At eleven V Corps orders a seven o'clock advance 'regardless of cost'.", (900, 5300), 6000, 120, "about 2 p.m."),
    (d29("05:30"), "Exermont", "Sunday. The 35th's attack on Exermont: 'the barrage did not come'. Maj. Kalloch goes at 5.34 with about 125 men to the ravine west of Exermont and is back about eight. At 6.25 the 140th advances, and Lt. Sheahan's 140th scouts and Maj. Rieger's battalion of the 139th take Exermont and dig in beyond it.", (-9700, 2900), 3000, 60, "5.30 a.m."),
    (d29("07:00"), "Regardless of cost", "At seven the 79th attacks, the 315th from Hill 274 toward Madeleine Farm and the Bois de Cunel and the 316th toward the Bois des Ogons. At 9.15 Kuhn asks the 4th to advance on his right, and at 12.45 he tells Knowles to 'hold at all costs' in front of Nantillois. The 91st's 362nd goes through the Bois de Cierges toward Gesnes and is driven back; the 361st takes Grange aux Bois Farm. At five the 4th's 8th Brigade, with the 80th's 318th, passed through the 7th; fire from the Bois de Fays, the Bois des Ogons and across the Meuse stopped it holding the Bois de Fays. By the 29th six fresh German divisions are in the line.", (-1000, 5000), 10000, 120, "7 a.m."),
    (d29("11:00"), "The counter-attack", "About eleven the 5th Guard and 52nd Divisions counter-attack, and Traub orders Exermont given up: the division 'cannot advance beyond crest south of EXERMONT'. At noon the 110th Engineers' line of resistance is ordered and Rieger withdraws past Exermont; at Apremont the 28th beats off two German attacks. At dusk the 35th's infantry falls back to the Baulny ridge behind the engineers, who 'never went back a foot'. In the centre the 313th has passed through the 316th by 12.30, and falls back to the Bois de Beuge at four, and by 2.45 some of the 315th's companies are at 50 per cent.", (-9600, 2200), 4500, 120, "about 11 a.m."),
    (d30("12:00"), "The reliefs", "Monday. At nine the Germans counter-attacked the 35th out of the Bois de Montrebeau, and three attacks are beaten off during the day. The 3d Division relieves the 79th along the Cierges-Nantillois road, and the 32d relieves the 37th about the same time. At nightfall relief orders reach the 35th.", (-2500, 1500), 18000, 300, None),
    (d1("03:00"), "The 1st Division comes in", "Tuesday. 'At 3 o'clock on the morning of Oct. 1, the First Division came in for the relief.' The 35th sent about 14,000 rifles onto the field. Kenamore counts 8,023 casualties for the operation, 960 killed, 6,894 wounded and 169 captured, and gives approximately 7,000 elsewhere.", (-8600, 0), 3500, 120, "3 a.m."),
    (d1("05:00"), "The count", "Pershing halts to regroup. The plan was 16 km on the first day; by the 29th the gain was more than 6 miles. American casualties to this time are over 23,000. The offensive resumes on 4 October and ends on 11 November, with 122,063 American casualties, 26,277 of them killed. On 1 October the line stands 1 to 2 km short of the Kriemhilde Stellung, where the Meuse-Argonne American Cemetery now lies.", (0, 3000), 20000, 60, None),
]
# Each chapter as the narrator speaks it (docs/specs/narration.md, Period scripts): the same facts in the prose of a
# 1918 staff communiqué, numbers written as they are said.
# Chapters whose line waits for the line before to end, so it is not cut off (docs/specs/narration.md, The line and
# its chapter). Their title and caption wait with it; the map does not.
JOINED = set()
# Chapters whose script is cut to fit its time on screen: it may leave facts out, never add one.
BRIEF = set()

NARRATION = {
    "The heavy guns": "Wednesday, the twenty-fifth of September, nineteen eighteen. Pershing's First Army had nine divisions on a front of about thirty kilometres between the Argonne forest and the Meuse, five of them new to battle; eight are on this map, and the Seventy-seventh lay off it to the west, in the forest. At eleven-thirty that night the heavy corps and army artillery opened, half an hour before D day. The Seventy-ninth's field order, issued at one-thirty that afternoon, had given neither D day nor H hour, and its two leading regiments had marched for the line at seven.",
    "2,711 guns": "At two-thirty in the morning two thousand seven hundred and eleven guns opened three hours of preparatory fire. In Truman's words, 'the sky was red from one end to the other.' Behind the German front lay four belts of works, fifteen to twenty-four kilometres deep; the third, the Kriemhilde Stellung, runs along the top of this map, and the plan was to break through it, sixteen kilometres, on the first day. The butte of Montfaucon, about three hundred and thirty-six metres, was the German observatory over the whole sector. At two o'clock the Seventy-ninth had begun relieving the outpost battalion of the Hundred and Twenty-ninth Infantry.",
    "H hour": "H hour was at five-thirty all along the front, an hour before sunrise, in fog. Before the Seventy-ninth the barrage moved north in bounds of a hundred metres every four minutes; before the Ninety-first, a hundred yards every five. On the left the Hundred and Thirty-seventh, of the Thirty-fifth, went round the west of the Butte de Vauquois, mine-cratered since nineteen fifteen, and the Hundred and Thirty-eighth round the east, while G Company of the Hundred and Thirty-ninth mopped up the hill. On the right the Thirty-third crossed the Forges brook, 'a spongy shell-torn morass', upon boards, and the Fourth advanced by compass. The army had four hundred and nineteen tanks and eight hundred and forty aircraft.",
    "Vauquois": "'Impossible to find line,' the Thirty-fifth reported at eight-fifteen. At eight-thirty it reached the German main line on Vauquois Hill. Its first prisoners were men of the Second Landwehr Division and the Fifteenth Landsturm. Traub had relieved all his infantry regimental and brigade commanders five days before. Patton's First United States Tank Brigade, a hundred and twenty-seven American-crewed Renaults and twenty-eight French-crewed Schneiders, was with the division, the Three Hundred and Forty-fourth Tank Battalion spread along its front.",
    "The Golfe de Malancourt": "About nine o'clock the front of the Three Hundred and Thirteenth ran into the Golfe de Malancourt, about three kilometres beyond the first German line, and was held there nearly five hours. The Seventy-ninth attacked with Nicholson's Hundred and Fifty-seventh Brigade, the Three Hundred and Thirteenth on the left and the Three Hundred and Fourteenth on the right, two battalions abreast in each, and Noble's Hundred and Fifty-eighth Brigade about a thousand metres behind. The Three Hundred and Fourteenth had taken Malancourt early. The division's objectives were Malancourt, Montfaucon and Nantillois.",
    "Past Montfaucon in the fog": "At nine-thirty the barrage of the Fourth paused thirty minutes at the German intermediate position south of Cuisy, and the Third Battalion of the Forty-seventh passed through its Second. The Third Battalion of the Thirty-ninth cleared Cuisy and took twelve German seventy-sevens there. The First Battalion of the Thirty-ninth, lost in the fog, fought round the east slope of Montfaucon until three in the afternoon, and took more than a hundred prisoners. Montfaucon lay across the corps boundary, in the zone of the Seventy-ninth.",
    "The fog lifts": "About ten the fog lifted. The Fourth took an undamaged battery near Septsarges, the Eightieth was near the Bois de Sachet, and the Thirty-third near Drillancourt, with a line along the Meuse before noon. German guns on the heights of the east bank fired into the Third Corps' flank, as they would all week. The Seventh Reserve Division opposite that corps was 'swamped on the opening attack without offering any considerable resistance'.",
    "Out of the Bois de Montfaucon": "About eleven the Thirty-seventh came out of the Bois de Montfaucon, south of the butte. On its left the Ninety-first had taken La Neuve Grange in the morning, and was held there by machine guns until about noon; Brigadier General Foltz, of its Hundred and Eighty-second Brigade, had been relieved about nine by Colonel H. C. Jewett. Facing the Seventy-ninth was the German Hundred and Seventeenth Division, about three thousand three hundred men, second class and still recovering from Amiens.",
    "The corps objective": "At twelve-thirty the Seventh Brigade of the Fourth was on the corps objective, an east-west line through Nantillois, with about seventeen hundred prisoners and more than forty guns. On the twenty-sixth the line went forward about five miles either side of Montfaucon. In the Aire valley the Twenty-eighth had taken part of Varennes about noon, and Vauquois Hill was cleared with tanks at twelve-thirty.",
    "Hines asks to cross": "About two o'clock Hines asked the Third Corps to let the Fourth cross into the sector of the Seventy-ninth, and take the Hundred and Seventeenth Division in the flank by Nantillois. At three-thirty the corps ordered only 'strong patrols to the west'. By eight the Eighth Brigade would be in place for an attack westward at dawn, and shortly after midnight the corps would cancel it. At two-fifty Cameron, of the Fifth Corps, sent word that he 'desires attack pushed'; the message reached Nicholson at five thirty-five.",
    "Cheppy": "At two thirty-eight Traub's message put the right of the Hundred and Thirty-eighth beyond Cheppy, where its M Company had about three hundred prisoners. Major Sauerwein, of its First Battalion, had been killed near Cheppy at nine forty-five; and near Cheppy that day Patton was wounded while organising an attack on machine-gun nests. At three-thirty the Thirty-fifth renewed its attack from Cheppy. The First Tank Brigade lost more than a third of its strength on the first day.",
    "The 313th and the tanks": "At six the Three Hundred and Thirteenth made its last attack of the day upon Montfaucon, down the valley slope with French light tanks, under heavy machine-gun fire. It was given up at dark; the tanks withdrew, and the regiment went back to the Bois de Cuisy. Major Israel Putnam, of its First Battalion, was killed. The Three Hundred and Fourteenth, about a kilometre north of Malancourt, dug in, in a former German trench. At five-thirty the Fourth had resumed without artillery, and was stopped at dark.",
    "Night": "Sunset was at six thirty-one. The Ninety-first had gained eight kilometres; it had entered Épinonville and fallen back to the ravine south of it, its command post at the Very crossroads. The Hundred and Fortieth, of the Thirty-fifth, was on the high ground south of Very with no casualties, and the Hundred and Thirty-ninth dug in, Major Stepp killed; the division was short of Charpentry. In the Argonne the Seventy-seventh had gone less than two kilometres. The German first position was in American hands. Overnight the Eightieth reached the Meuse on its right, and the German Thirty-seventh Division arrived opposite the Seventy-ninth, unknown to the Americans.",
    "Montfaucon": "Friday, and a rainstorm at dawn. The Three Hundred and Fourteenth had gone forward at four in darkness, fired upon from both flanks, and its Third Battalion carried the strongpoint in front of it at dawn. The guns opened on the south slope of Montfaucon at six. At seven the Three Hundred and Thirteenth left the Bois de Cuisy, down into the valley. At eleven its Second Battalion entered Montfaucon from the west, and its First and Third from the east; and at eleven forty-five 'the conquest is completed'. Sweezey's message, 'Took town of Montfaucon', reached division at one-thirty. Both leading battalions of the Three Hundred and Sixteenth were in the town by one.",
    "The Bois de Beuge": "Word came at one-thirty and at two twenty-five of a German counter-attack from Cierges; it never came. The guns fired upon the Bois de Beuge from two-thirty to three, and the attack of the Three Hundred and Thirteenth at three-thirty was halted in the open fields north of Montfaucon; at dusk it stopped a kilometre north of the town. On the right the Thirty-ninth, of the Fourth, going down the north slope of Hill two hundred and sixty-six, had broken at about nine forty-five under fire from the Bois des Ogons, the Bois de Fays and Nantillois, and fallen back to the Bois de Septsarges, Lieutenant Colonel William E. Holliday killed. That afternoon the Fifty-eighth moved from Cuisy to Septsarges to guard the division's left.",
    "Éclisfontaine and Ivoiry": "At four-thirty the Three Hundred and Sixty-fourth, of the Ninety-first, took Éclisfontaine and Les Bouleaux Bois, then withdrew south of the Éclisfontaine-Varennes road before an army barrage. That afternoon the Thirty-seventh took Ivoiry and gave it up. By the morning three full German divisions and part of a fourth were on their way. The Fifth Bavarian Reserve, pushed forward to steady the Hundred and Seventeenth and the Seventh Reserve, was engaged at Dannevoux, where the Eightieth took the Bois de Dannevoux.",
    "Charpentry and Baulny": "At four-thirty a message from Pershing reached Traub: 'He expects the Division to move forward now.' At five-thirty the Thirty-fifth attacked, and the Hundred and Thirty-ninth took Charpentry and then Baulny, Captain Haftle's Third Battalion going into Baulny soon after dark. Its commander, Lieutenant Colonel Ristine, was cut off past Charpentry, hid the next day, and got back. Early that morning the Twenty-eighth had taken Montblainville across the Aire, and the German Fifth Guard Division, Einem's reserve, had come into line near Montblainville.",
    "Nantillois": "Saturday. Relief orders had reached the Three Hundred and Thirteenth at two, and the Hundred and Fifty-eighth Brigade passed through. The Seventy-ninth's H hour was seven; the Three Hundred and Fifteenth attacked without a covering barrage at seven-thirty, and at ten-fifty its leading battalions entered Nantillois, L Company taking a battery of six seventy-sevens at its edge. Major J. Baird Atwood, of the Three Hundred and Sixteenth, reported at eight fifty-one that he was entering the Bois de Beuge, and was killed at nine; from the wood came the words, 'For God's sake get artillery or we'll be annihilated.' By ten-fifteen the Three Hundred and Sixteenth had lost seventeen officers and two hundred and fifty men. About one the Three Hundred and Fifteenth halted on Hill two hundred and seventy-four. The Fourth attacked at seven with full artillery support.",
    "Ahead of the army objective": "At eleven-thirty Traub reported to corps: 'Our line is now approximately in through Exermont ahead of American army objective.' Delaplane's Hundred and Fortieth had gone forward at five-thirty to cover the left, the Hundred and Thirty-seventh and Hundred and Thirty-ninth had attacked at six-thirty, and the tanks had come back at nine forty-five; the Hundred and Fortieth went forward with them and lost heavily. At twelve-thirty Lieutenant Breese, of the Hundred and Thirty-seventh, reported the Germans 'counter-attacking South', and at five past three the line in the Bois de Montrebeau reported artillery causing severe losses. On the left the Twenty-eighth took Apremont.",
    "The Bois des Ogons": "About two o'clock the Thirty-ninth was stopped at the south edge of the Bois des Ogons, its Colonel Bolles wounded; that morning the Forty-seventh had fought its way to the north edge of the Bois de Brieulles. On the left the Three Hundred and Sixty-first, of the Ninety-first, had gone through Épinonville to Les Épinettes and the Bois de Cierges, and the Hundred and Eighty-second Brigade had taken Sérieux Farm by noon. At six the Three Hundred and Fifteenth made a second assault upon the Bois des Ogons and Madeleine Farm, and a cold rain began; the line of the Seventy-ninth was half a kilometre north of Nantillois. At eleven the Fifth Corps ordered an advance at seven o'clock, 'regardless of cost'.",
    "Exermont": "Sunday. In the Thirty-fifth's attack on Exermont, 'the barrage did not come'. Major Kalloch went at five thirty-four with about a hundred and twenty-five men to the ravine west of Exermont, and was back about eight. At six twenty-five the Hundred and Fortieth advanced, and Lieutenant Sheahan's scouts of the Hundred and Fortieth and Major Rieger's battalion of the Hundred and Thirty-ninth took Exermont and dug in beyond it.",
    "Regardless of cost": "At seven the Seventy-ninth attacked: the Three Hundred and Fifteenth from Hill two hundred and seventy-four toward Madeleine Farm and the Bois de Cunel, and the Three Hundred and Sixteenth toward the Bois des Ogons. At nine-fifteen Kuhn asked the Fourth to advance on his right, and at twelve forty-five he told Knowles to 'hold at all costs' in front of Nantillois. The Three Hundred and Sixty-second, of the Ninety-first, went through the Bois de Cierges toward Gesnes, and was driven back; the Three Hundred and Sixty-first took Grange aux Bois Farm. At five the Eighth Brigade of the Fourth, with the Three Hundred and Eighteenth of the Eightieth, had passed through the Seventh; fire from the Bois de Fays, the Bois des Ogons and across the Meuse prevented it from holding the Bois de Fays. By the twenty-ninth six fresh German divisions were in the line.",
    "The counter-attack": "About eleven the Fifth Guard and Fifty-second Divisions counter-attacked, and Traub ordered Exermont given up: the division 'cannot advance beyond crest south of Exermont'. At noon the line of resistance of the Hundred and Tenth Engineers was ordered, and Rieger withdrew past Exermont; at Apremont the Twenty-eighth beat off two German attacks. At dusk the infantry of the Thirty-fifth fell back to the Baulny ridge, behind the engineers, who 'never went back a foot'. In the centre the Three Hundred and Thirteenth had passed through the Three Hundred and Sixteenth by twelve-thirty, and fell back to the Bois de Beuge at four; and by two forty-five some of the companies of the Three Hundred and Fifteenth were at fifty per cent.",
    "The reliefs": "Monday. At nine the Germans had counter-attacked the Thirty-fifth out of the Bois de Montrebeau, and three attacks were beaten off during the day. The Third Division relieved the Seventy-ninth along the Cierges-Nantillois road, and the Thirty-second relieved the Thirty-seventh about the same time. At nightfall relief orders reached the Thirty-fifth.",
    "The 1st Division comes in": "Tuesday. 'At three o'clock on the morning of October the first, the First Division came in for the relief.' The Thirty-fifth had sent about fourteen thousand rifles onto the field. Kenamore counts eight thousand and twenty-three casualties for the operation, nine hundred and sixty killed, six thousand eight hundred and ninety-four wounded and one hundred and sixty-nine captured, and gives approximately seven thousand elsewhere.",
    "The count": "Pershing halted to regroup. The plan had been sixteen kilometres on the first day; by the twenty-ninth the gain was more than six miles. American casualties to this time were over twenty-three thousand. The offensive resumed on the fourth of October and ended on the eleventh of November, with a hundred and twenty-two thousand and sixty-three American casualties, twenty-six thousand two hundred and seventy-seven of them killed. On the first of October the line stood one to two kilometres short of the Kriemhilde Stellung, where the Meuse-Argonne American Cemetery now lies.",
}
assert set(NARRATION) == {c[1] for c in CHAPTERS}, "every chapter has a narration script, and no script lacks a chapter"
assert JOINED <= set(NARRATION) and BRIEF <= set(NARRATION), "a joined or brief title that is not a chapter"
events = [dict(t=t, title=a, text=b, narration=NARRATION[a], **({"joined": True} if a in JOINED else {}), **({"brief": True} if a in BRIEF else {}),
               at=list(at_), view=v, speed=s, **({"when": w} if w else {})) for t, a, b, at_, v, s, w in CHAPTERS]
for e in events:  # without `when` the card speaks the nearest hour (app.js chapterWhen), so it must be near the frame's clock
    s = sec(e["t"]) % 86400; hh = [n % 12 or 12 for n in (int(s // 3600), int(s // 3600) + 1)]; num = re.search(r"\d+", e.get("when", ""))
    assert not num or int(num[0]) in hh, (e["t"], e["when"], "the card's hour is not the frame's")
    assert "when" in e or abs(s - math.floor(s / 3600 + 0.5) * 3600) <= 15 * 60, (e["t"], e["title"], "give it a when")
    assert e["speed"] in (1, 2, 5, 10, 20, 30, 60, 120, 300, 600, 1800, 3600, 7200), (e["title"], e["speed"], "not a speed the menu offers (sim.js SPEEDS)")
    assert on_map(e["at"], 0) and e["view"] <= 2 * HALF_EXTENT, (e["title"], e["at"])
assert [sec(e["t"]) for e in events] == sorted(sec(e["t"]) for e in events) and len({e["t"] for e in events}) == len(events), "chapters out of order or sharing a time"

OUTCOME = {"result": "The first phase: the First Army took the German first position and Montfaucon and gained more than 6 miles, but stopped 1 to 2 km short of the Kriemhilde Stellung, the first day's goal; Pershing halted on 1 October to regroup", "losses": [
    ["american", "Over 23,000 to about 1 October (ABMC). The 35th Division: 8,023 for the operation, 960 killed, 6,894 wounded and 169 captured (Kenamore, who also gives approximately 7,000). The 4th: 7,459 for the whole Meuse-Argonne, 1,165 of them killed, 6,000 in the fifteen days to the Kriemhilde. The 316th lost 17 officers and 250 men by 10.15 on the 28th. The other divisions' figures for the week were not found. The whole campaign to 11 November: 122,063, of whom 26,277 were killed and 95,786 wounded."],
    ["german", "Not found for the week. The 7th Reserve Division lost about 3,500, 2,260 of them prisoners; the 1st Guard 1,788 prisoners and about 4,000 in all to 8 October; the 2nd Landwehr 795 prisoners and more than 5,000 to 25 October; the 5th Guard's losses were 'extremely heavy'. The 4th Division took about 1,700 prisoners and more than 40 guns by 12.30 on the 26th, and the 35th about 300 at Cheppy. The whole campaign: about 126,000, of whom 28,000 died, 42,000 were wounded and 56,000 captured, 26,000 of them by the Americans."]],
    "note": "Clock times are the French clock, GMT+1, which this week was also the German clock: Germany went back to standard time on 16 September, and France kept summer time until 6 October. Each American regiment is drawn as 3,000 men and each German regiment as 1,000; the losses between the recorded figures are inferred, and the 28th Division's and the 2nd Landwehr's, which have no recorded figure for the week, are estimates."}
SOURCES = [
    "Richard S. Faulkner, <a href='https://www.govinfo.gov/content/pkg/GOVPUB-D114-PURL-gpo109788/pdf/GOVPUB-D114-PURL-gpo109788.pdf' target='_blank'><i>Meuse-Argonne, 26 September-11 November 1918</i></a>, CMH Pub 77-8 (U.S. Army Center of Military History, 2018): the plan, the German defences and divisions, the guns, tanks and aircraft, and Maps 2 and 5, from which the front lines and the German positions are traced.",
    "American Battle Monuments Commission, <a href='https://archive.org/details/americanarmiesba00wash' target='_blank'><i>American Armies and Battlefields in Europe</i></a> (1938), chapter IV: the divisions' advances, the fog lifting about ten, Montfaucon about noon, the casualties to 1 October.",
    "<a href='https://archive.org/details/historyofseventy0079th' target='_blank'><i>History of the Seventy-ninth Division, A.E.F.</i></a> (1922), chapter III, written from the division's message files: the clock of Montfaucon and Nantillois. Clair Kenamore, <a href='https://archive.org/details/fromvauquoishill00kena' target='_blank'><i>From Vauquois Hill to Exermont</i></a> (1919): the 35th Division's messages and losses.",
    "Christian A. Bach and Henry Noble Hall, <a href='https://archive.org/details/fourthdivisioni00hallgoog' target='_blank'><i>The Fourth Division</i></a> (1920), and <a href='https://archive.org/details/storyof91stdivis0091st' target='_blank'><i>The Story of the 91st Division</i></a> (1919): the 4th from Hill 304 to the Bois des Ogons, the 91st to Gesnes.",
    "War Department, <i>Histories of Two Hundred and Fifty-one Divisions of the German Army</i> (1920), for the 1st Guard, 5th Guard, 2nd Landwehr, 5th Bavarian Reserve and 7th Reserve Divisions; German Wikipedia for the 7th Reserve's regiments; English Wikipedia's 'Meuse-Argonne offensive' for the 117th's strength, the 5th Guard and 52nd at Exermont and the campaign's totals. Daylight-saving dates from timeanddate.com.",
    "American Battle Monuments Commission, <i>80th Division Summary of Operations</i> (1944), pp. 20-22: the 160th Brigade (319th, 320th) leading, the 159th (317th, 318th), and the 318th ordered to the 4th Division at 5.45 p.m. on 26 September. War Department, <i>Histories of Two Hundred and Fifty-One Divisions of the German Army</i> (1920), p. 18: the 1st Guard Division's 1st, 2nd and 4th Foot Guards.",
    "Terrain: " + T["source"] + ", 30 m, sampled to 32.5 m; a surface model, so woods and the rebuilt villages stand a few metres proud. Roads, the Meuse, the Aire, the Forges brook, the woods and the places: " + O["source"] + ". Sunrise 6.30 and sunset 6.31 on the 26th from the NOAA formulae.",
    "What is reconstructed: each day's front line and the German positions are traced off CMH's sketch maps, good to about 500 m; the woods' names, Hill 274, Madeleine Farm, Éclisfontaine and Le Chêne Tondu are placed from the maps and the histories, 300 to 500 m out, and labelled 'about here'. Sérieux, Tronsol and Grange aux Bois farms, the Bois de Sachet, Hills 266, 280 and 295 and the Moulin de l'Étanche are not placed. Every American regiment is drawn as 3,000 men and every German regiment as 1,000; the losses between the recorded figures, and the 28th's and the 2nd Landwehr's, are inferred. Inferred too: which brigade led in the 33d, 80th, 37th and 28th, every division's frontage, the boundaries between the German divisions, the German units' places after the first position, and the hours and roads of the reliefs on 30 September. The 2nd Landwehr's regiments are not named in the sources read; the regiments of the 117th, 37th and 52nd Divisions and of the 1st Guard are from general knowledge and unverified, and the 1st Guard's third regiment is left unnamed because the 3rd Foot Guards served in the 5th Guard. The tanks are split into units by inference from CMH's totals, the 200 French tanks with V Corps as four groups of 50, one behind each division or brigade. Each group is drawn as companies of 14 to 17 tanks, a tank every 50 m in line; the company sizes are inferred. The 77th Division in the Argonne, the French Fourth Army and the German guns east of the Meuse are off the map or not drawn.",
]

battle = dict(
    id="meuse-argonne", name="Meuse-Argonne: the opening", date="1918-09-26", dateText="26 September to 1 October 1918",
    place="Between the Argonne and the Meuse, north-west of Verdun, France",
    origin=dict(lat=LAT0, lon=LON0), extent=2 * HALF_EXTENT, start=START, end=END, sunrise="06:30", sunset="18:31", speed=300, lapse=14400, menPerDot=20,
    water=0, terrainExaggeration=2, contourInterval=10, trees=dict(density=0.003), fields=FIELDS, wind=dict(x=0.5, y=0.3), view=dict(x=0, y=0, width=2 * HALF_EXTENT),
    sides=dict(american=dict(name="Americans (First Army, Pershing: III Corps, Bullard; V Corps, Cameron; I Corps, Liggett)", color="#2a55a0", light="#7090c8", dark="#15305e"),
               german=dict(name="Germans (Fifth Army, Marwitz; Third Army, Einem)", color="#4a4a42", light="#8c8c80", dark="#22221e")),
    features=features, units=units, events=events, tints=TINTS, outcome=OUTCOME, sources=SOURCES,
)
battle["sound"] = {"kit": {"american": "us", "german": "de"}}
json.dump(battle, open(HERE + "battle.json", "w"), indent=1, ensure_ascii=False)
print(len(units), "units (", sum(u["side"] == "american" for u in units), "American,", sum(u["side"] == "german" for u in units), "German ),",
      len(features), "features,", len(FIELDS), "fields of", sum(len(f) for f in FIELDS), "points")
for c in CLOSE: print("close:", *c)
# Which units each chapter's frame holds at its moment, so a caption never names a unit the camera leaves out.
for e in events:
    r = e["view"] / 2; inside_ = [id for id in KEYS if state_at(id, e["t"]) not in (None, "hidden") and abs(pose(id, e["t"])[0] - e["at"][0]) <= r and abs(pose(id, e["t"])[1] - e["at"][1]) <= r]
    print(f"{e['t']} {e['title']}: {' '.join(BASE[i][2] for i in inside_)}")
