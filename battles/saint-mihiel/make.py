# Builds battles/saint-mihiel/battle.json. Run from the repo root: python3 battles/saint-mihiel/make.py
# Local metres from 48.9750N 5.7850E (x east, y north), 1.5 km south-east of Saint-Benoit-en-Woevre. The 42 km square
# holds the whole salient: its tip at Saint-Mihiel (-17.7, -9.3 km), Pont-a-Mousson at the east end of its base
# (+19.7, -8.0), Haudiomont at the north end (-16.4, +15.6), the American start lines on the south face, the 26th
# Division's front at Les Eparges and the whole Grande Tranchee de Calonne, Vigneulles, the Michel position and the
# German rear at Chambley and Mars-la-Tour. Every fact is from the research note on issue #50: its village anchors are
# OpenStreetMap place nodes, kept here in latitude and longitude and converted once. The front lines, the Michel
# position and the line of 16 September are the note's derivations, good to 500 m to 1 km, and labelled "about here".
# Woods, rivers and the Tranchee de Calonne are OpenStreetMap's (osm.json, ODbL). Lac de Madine is a 1960s reservoir and
# is not drawn. Clock times are the Allies' French time, GMT+1; German clocks ran an hour ahead.
import json, math, re, datetime as dt
HERE = "battles/saint-mihiel/"
LAT0, LON0 = 48.975, 5.785
KX, KY = 111320 * math.cos(math.radians(LAT0)), 111320  # tools/fetch_terrain.py's metres per degree
def M(lat, lon): return (round((lon - LON0) * KX), round((lat - LAT0) * KY))
HALF_EXTENT = 21000
WATER = 100  # below the DEM's lowest cell (164 m): the Meuse and the Moselle are drawn as lines

# ---- terrain ----
T = json.load(open(HERE + "terrain.json"))
COLS, SP = T["cols"], T["spacing"]; HALF = COLS * SP / 2
assert HALF == HALF_EXTENT, "terrain.json is not the battle's extent"
Z = [round(max(v, 0.1), 2) for v in T["z"]]  # the page reads exactly 0 as missing data
if Z != T["z"]: T["z"] = Z; json.dump(T, open(HERE + "terrain.json", "w"), separators=(",", ":"))
def z(x, y):
    c, r = int((x + HALF) / SP), int((HALF - y) / SP)
    return T["z"][r * COLS + c] if 0 <= c < COLS and 0 <= r < COLS else None
def on_map(p, margin=0): return max(map(abs, p)) < HALF_EXTENT - margin
def inside(x, y, poly):
    c = False
    for i in range(len(poly)):
        (xa, ya), (xb, yb) = poly[i], poly[i - 1]
        if (ya > y) != (yb > y) and x < xa + (xb - xa) * (y - ya) / (yb - ya): c = not c
    return c
WET = []  # the river strips, filled in below
def on_land(p): return on_map(p) and z(*p) is not None and z(*p) > WATER and not any(inside(p[0], p[1], w) for w in WET)
OSM = json.load(open(HERE + "osm.json"))

# ---- places (WGS84), from the note's anchor table ----
PLACES = {  # OpenStreetMap place nodes; Beney from French Wikipedia
    'saint_mihiel': (48.8912, 5.5423), 'pam': (48.9026, 6.0548), 'haudiomont': (49.1157, 5.5603), 'eparges': (49.0650, 5.5941),
    'mouilly': (49.0513, 5.5330), 'st_remy': (49.0471, 5.6010), 'vaux': (49.0184, 5.5391), 'dommartin': (49.0313, 5.6089),
    'combres': (49.0595, 5.6246), 'hannonville': (49.0387, 5.6583), 'thillot': (49.0267, 5.6684), 'st_maurice': (49.0168, 5.6783),
    'billy': (49.0103, 5.6911), 'hattonchatel': (48.9923, 5.7048), 'vigneulles': (48.9809, 5.7038), 'hattonville': (48.9919, 5.7150),
    'creue': (48.9644, 5.6709), 'heudicourt': (48.9325, 5.6966), 'buxerulles': (48.9062, 5.6661), 'loupmont': (48.8704, 5.6738),
    'apremont': (48.8554, 5.6395), 'montsec': (48.8914, 5.7201), 'xivray': (48.8644, 5.7431), 'richecourt': (48.8792, 5.7608),
    'seicheprey': (48.8713, 5.7911), 'lahayville': (48.8877, 5.7814), 'st_baussant': (48.8927, 5.7923), 'beaumont': (48.8522, 5.7904),
    'rambucourt': (48.8449, 5.7569), 'flirey': (48.8755, 5.8474), 'limey': (48.8866, 5.8958), 'regnieville': (48.9093, 5.9281),
    'fey': (48.9029, 5.9618), 'mamey': (48.8788, 5.9598), 'nonsard': (48.9312, 5.7627), 'lamarche': (48.9447, 5.7834),
    'pannes': (48.9330, 5.8039), 'essey': (48.9188, 5.8118), 'euvezin': (48.9243, 5.8385), 'bouillonville': (48.9451, 5.8430),
    'beney': (48.9625, 5.8264), 'thiaucourt': (48.9545, 5.8675), 'xammes': (48.9745, 5.8558), 'jaulny': (48.9701, 5.8864),
    'vieville': (48.9435, 5.9273), 'vilcey': (48.9338, 5.9732), 'norroy': (48.9345, 6.0269), 'vandieres': (48.9547, 6.0370),
    'preny': (48.9786, 5.9968), 'rembercourt': (48.9869, 5.9022), 'st_benoit': (48.9859, 5.7840), 'haumont': (49.0110, 5.8060),
    'dampvitoux': (49.0126, 5.8431), 'woel': (49.0401, 5.7328), 'doncourt': (49.0582, 5.7159), 'fresnes': (49.0963, 5.6307),
    'chambley': (49.0476, 5.9013), 'mars_la_tour': (49.0999, 5.8860),
    # the note's inferred places: Remenauville, a destroyed village, within 500 m; Montsec's summit within 300 m (moved
    # onto the DEM's summit below)
    'remenauville': (48.890, 5.905), 'montsec_hill': (48.8895, 5.7129),
}
P = {k: M(*v) for k, v in PLACES.items()}
LOC = {k: M(*v) for k, v in OSM["localities"].items()}  # OpenStreetMap lieux-dits: two woods and Dompierre-aux-Bois
def summit(c, r=400):  # the DEM's highest cell within r metres
    return max(((c[0] + dx, c[1] + dy) for dx in range(-r, r + 1, 50) for dy in range(-r, r + 1, 50)), key=lambda p: z(*p) or 0)
MONTSEC = summit(P['montsec_hill'])
def off(p, dx, dy): return (p[0] + dx, p[1] + dy)

# ---- lines: the note's derived fronts (±500 m), the Michel position and the line of 16 September (±1 km) ----
# The Allied front of 12 September, east to west and then north up the Meuse heights: north of Pont-a-Mousson, the
# Bois-le-Pretre, Fey-en-Haye and Regnieville, between Limey and Remenauville, Flirey, Seicheprey, Xivray, south of
# Montsec, Loupmont and Apremont, across the Meuse west of Saint-Mihiel, then north past Mouilly and Les Eparges to
# Haudiomont. The German front line runs 300 to 450 m inside it.
FRONT_A = [(20900, -6700), (19300, -6800), (17000, -7000), (15000, -7300), (13300, -7650), (11000, -6950), (9800, -8300), (8450, -9600),
           (6500, -10250), (4557, -10650), (2400, -10800), (700, -11050), (-1000, -11150), (-2200, -11350), (-3062, -11850), (-4500, -11750),
           (-6000, -11850), (-8100, -12350), (-10600, -13950), (-13500, -13650), (-16000, -12250), (-18300, -10350), (-19200, -8000),
           (-19600, -4000), (-19600, 0), (-19000, 4000), (-18200, 6800), (-17200, 7500), (-15800, 8500), (-14400, 9600), (-14500, 11500),
           (-15600, 13700), (-16700, 15700), (-17000, 20900)]
FRONT_G = [(20900, -6300), (19300, -6400), (17000, -6600), (15000, -6900), (13300, -7250), (11000, -6550), (9500, -7950), (8850, -9150),
           (6500, -9850), (4557, -10250), (2400, -10400), (700, -10650), (-1000, -10750), (-2200, -10950), (-3062, -11450), (-4500, -11350),
           (-6000, -11450), (-8100, -11950), (-10600, -13550), (-13500, -13250), (-16000, -11850), (-18000, -10000), (-18800, -8000),
           (-19200, -4000), (-19200, 0), (-18600, 4000), (-17800, 6450), (-16900, 7150), (-15500, 8150), (-14000, 9300), (-14100, 11500),
           (-15200, 13700), (-16300, 15600), (-16600, 20900)]
MICHEL = [P['vandieres'], P['preny'], (12000, 1200), P['rembercourt'], (5500, 4600), (2000, 5800), (-1500, 6600), (-3800, 8300),
          P['doncourt'], (-8000, 11500), P['fresnes'], (-14500, 15500), (-15600, 20900)]
LINE16 = [P['vandieres'], (14000, -3000), (10500, -1800), P['jaulny'], (5500, 1500), (3500, 3000), (1500, 3000), (-500, 2500), P['woel'],
          P['doncourt'], P['fresnes'], P['haudiomont']]
D16 = (3500, 3000)  # the south edge of the Bois de Dampvitoux on that line

# ---- OpenStreetMap: rivers, the Tranchee de Calonne, woods ----
def clip(pts):  # a polyline cut to the map square
    out, cur = [], []
    for p in pts:
        if on_map(p, 1): cur.append(p)
        elif cur: out.append(cur); cur = []
    return [c for c in out + [cur] if len(c) > 1]
RIVERS = {k: max(clip([M(*q) for q in OSM["rivers"][k][0]]), key=len) for k in OSM["rivers"]}
def band(line, w):  # the two wide rivers as a strip `w` metres either side of their line
    def side(s):
        out = []
        for i, p in enumerate(line):
            a, b = line[max(i - 1, 0)], line[min(i + 1, len(line) - 1)]; L = math.dist(a, b) or 1
            out.append((round(p[0] - s * w * (b[1] - a[1]) / L), round(p[1] + s * w * (b[0] - a[0]) / L)))
        return out
    return [list(p) for p in side(1) + side(-1)[::-1]]
WET += [band(RIVERS[k], 60) for k in ('Meuse', 'Moselle')]
CALONNE = [M(*q) for q in OSM["calonne"][0]]  # from the Calonne crossroads in the north-west, south-east to above Hattonchatel
CALONNE_END = [M(*q) for q in OSM["calonne"][1]][::-1]  # its last stretch into Hattonchatel
CALONNE = [p for p in CALONNE if on_map(p, 1)][::-1]  # run it north-west to south-east
WOODS = [dict(name=w["name"], poly=[M(*q) for q in w["ring"]]) for w in OSM["woods"]]
def centre(poly): return (round(sum(p[0] for p in poly) / len(poly)), round(sum(p[1] for p in poly) / len(poly)))
def wood_named(s): return next(w for w in WOODS if w["name"] and s in w["name"])

# ---- fields: all the open ground in farm-sized parcels that take their own furrows (after the Somme) ----
def hashf(i, j, s=0): return ((i * 73856093 ^ j * 19349663 ^ s * 83492791) & 0xffff) / 0xffff
CELL, PARCEL = 150, 3500
NP = HALF_EXTENT // PARCEL + 1
SEEDS = {(i, j): (i * PARCEL + (hashf(i, j, 1) - 0.5) * PARCEL * 0.8, j * PARCEL + (hashf(i, j, 2) - 0.5) * PARCEL * 0.8) for i in range(-NP, NP + 1) for j in range(-NP, NP + 1)}
def parcel(x, y):
    i0, j0 = round(x / PARCEL), round(y / PARCEL)
    return min(((i, j) for i in range(i0 - 1, i0 + 2) for j in range(j0 - 1, j0 + 2) if (i, j) in SEEDS), key=lambda k: math.hypot(SEEDS[k][0] - x, SEEDS[k][1] - y))
BOX = [(min(p[0] for p in w["poly"]), min(p[1] for p in w["poly"]), max(p[0] for p in w["poly"]), max(p[1] for p in w["poly"]), w["poly"]) for w in WOODS]
def wooded(x, y): return any(b[0] <= x <= b[2] and b[1] <= y <= b[3] and inside(x, y, b[4]) for b in BOX)
N = 2 * HALF_EXTENT // CELL
cells = {}
for j in range(N):
    for i in range(N):
        x, y = -HALF_EXTENT + (i + 0.5) * CELL, -HALF_EXTENT + (j + 0.5) * CELL
        if not wooded(x, y): cells.setdefault(parcel(x, y), set()).add((i, j))
def area(r): return sum(r[i][0] * r[(i + 1) % len(r)][1] - r[(i + 1) % len(r)][0] * r[i][1] for i in range(len(r))) / 2
def dp(pts, tol):
    if len(pts) < 3: return pts
    (x0, y0), (x1, y1) = pts[0], pts[-1]; Ln = math.hypot(x1 - x0, y1 - y0) or 1
    dist = [abs((x1 - x0) * (y0 - y) - (x0 - x) * (y1 - y0)) / Ln for x, y in pts]
    k = max(range(len(pts)), key=dist.__getitem__)
    return [pts[0], pts[-1]] if dist[k] <= tol else dp(pts[:k + 1], tol)[:-1] + dp(pts[k:], tol)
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
FIELDS = []
for key in sorted(cells):
    rs = rings(cells[key]); outer = [r for r in rs if area(r) > 90000]
    for o in outer:
        for hole in (r for r in rs if area(r) < -45000 and inside(*r[0], o)):  # bridged in, so even-odd and non-zero fills both leave it out
            k = min(range(len(o)), key=lambda n: math.hypot(o[n][0] - hole[0][0], o[n][1] - hole[0][1]))
            o[:] = o[:k + 1] + hole + [hole[0]] + o[k:]
        FIELDS.append([(round(x), round(y)) for x, y in o])

# ---- the clock: 12 to 16 September 1918, French time (GMT+1) ----
UTC = dt.timezone.utc
T0 = dt.datetime(1918, 9, 12, tzinfo=UTC)
def D(day, hm): return f"1918-09-{day:02d} {hm}"
def sec(t): return (dt.datetime.strptime(t, "%Y-%m-%d %H:%M:%S" if t.count(":") == 2 else "%Y-%m-%d %H:%M").replace(tzinfo=UTC) - T0).total_seconds()
def fmt(s): s = round(s); return (T0 + dt.timedelta(seconds=s)).strftime("%Y-%m-%d %H:%M" + (":%S" if s % 60 else ""))
def plus(t, mins): return fmt(sec(t) + mins * 60)
START, END = D(12, "00:30"), D(16, "12:00")

# ---- features ----
def label(name, p, dy=0, dx=0, **kw): return dict(name=name, at=[round(p[0] + dx), round(p[1] + dy)], **kw)
def rd(pts, name="", at=None, rot=0, **kw): return dict(type="road", name=name, pts=[list(map(round, p)) for p in pts], **({"at": list(at), "rot": rot} if at else {}), **kw)
R_FLIREY = [P['rambucourt'], P['flirey'], P['limey']]                       # where the guns moved up on the night of the 11th
R_VIGN_BENOIT = [P['vigneulles'], P['st_benoit']]
R_HEUDI_VIGN = [P['heudicourt'], P['vigneulles']]
R_DECAUVILLE = [P['nonsard'], (-3300, -2000), P['vigneulles']]            # the German light railway through the Bois de Nonsard and Bois de Vigneulles
R_ESSEY = [P['seicheprey'], P['st_baussant'], P['essey'], P['pannes'], P['beney']]
R_THIAUCOURT = [P['limey'], P['thiaucourt'], P['jaulny'], P['rembercourt']]
R_TIP = [P['saint_mihiel'], P['buxerulles'], P['creue'], P['vigneulles']]  # Saint-Mihiel to Vigneulles along the foot of the heights
R_MOSELLE = [P['pam'], P['norroy'], P['vandieres']]
R_WOEVRE = [P['st_benoit'], P['woel'], P['doncourt']]
features = [
    dict(type="creek", name="the Meuse", pts=RIVERS['Meuse']), dict(type="creek", name="the Moselle", pts=RIVERS['Moselle']),
    *[dict(type="water", poly=w) for w in WET],
    dict(type="creek", name="Rupt de Mad", pts=RIVERS['Rupt de Mad']), dict(type="creek", name="the Madine", pts=RIVERS['Madine']),
    dict(type="creek", name="the Trey", pts=RIVERS['Trey']),
    rd(CALONNE + CALONNE_END, "Grande Tranchée de Calonne"),
    rd(R_FLIREY, "Rambucourt–Flirey–Limey road"), rd(R_VIGN_BENOIT, "Vigneulles–Saint-Benoît road"), rd(R_HEUDI_VIGN, "Heudicourt–Vigneulles road"),
    rd(R_DECAUVILLE, "German light railway (about here)"), rd(R_ESSEY), rd(R_THIAUCOURT), rd(R_TIP, "road along the foot of the heights"), rd(R_MOSELLE), rd(R_WOEVRE),
    dict(type="trench", name="Allied front line, 12 September (about here)", pts=[list(p) for p in FRONT_A]),
    dict(type="trench", name="German front line, 12 September (about here)", pts=[list(p) for p in FRONT_G]),
    dict(type="works", name="the Michel position (about here)", pts=[list(p) for p in MICHEL]),
    dict(type="trench", name="American line of 16 September (about here)", pts=[list(p) for p in LINE16], **{"from": D(14, "06:00")}),
]
VILLAGES = [("Saint-Mihiel", 'saint_mihiel', 0, -450), ("Pont-à-Mousson", 'pam', 0, -450), ("Haudiomont", 'haudiomont', 0, 350), ("Les Éparges", 'eparges', 0, 350),
            ("Mouilly", 'mouilly', 0, 300), ("Saint-Remy-la-Calonne", 'st_remy', 0, 300), ("Vaux-lès-Palameix", 'vaux', 0, -300), ("Dommartin-la-Montagne", 'dommartin', 0, -300),
            ("Combres", 'combres', 0, 300), ("Hannonville", 'hannonville', 0, 300), ("Thillot", 'thillot', 0, 300), ("Saint-Maurice", 'st_maurice', 0, 300),
            ("Billy", 'billy', 0, 300), ("Hattonchâtel", 'hattonchatel', 0, 320), ("Vigneulles", 'vigneulles', 0, -320), ("Hattonville", 'hattonville', 700, 150),
            ("Creuë", 'creue', 0, -300), ("Heudicourt", 'heudicourt', 0, -300), ("Buxerulles", 'buxerulles', 0, -300), ("Loupmont", 'loupmont', 0, -300),
            ("Apremont", 'apremont', 0, -300), ("Montsec", 'montsec', 500, -250), ("Xivray", 'xivray', 0, -300), ("Richecourt", 'richecourt', 0, 280),
            ("Seicheprey", 'seicheprey', 0, -300), ("Lahayville", 'lahayville', -500, 150), ("Saint-Baussant", 'st_baussant', 600, 150), ("Beaumont", 'beaumont', 0, -300),
            ("Rambucourt", 'rambucourt', 0, -300), ("Flirey", 'flirey', 0, -300), ("Limey", 'limey', 0, -300), ("Regniéville (ruins)", 'regnieville', 0, 300),
            ("Remenauville (ruins, about here)", 'remenauville', 600, 250), ("Fey-en-Haye", 'fey', 0, -300), ("Mamey", 'mamey', 0, -300), ("Nonsard", 'nonsard', 0, -300),
            ("Lamarche", 'lamarche', 0, 300), ("Pannes", 'pannes', 0, 300), ("Essey", 'essey', 0, -300), ("Euvezin", 'euvezin', 0, -300),
            ("Bouillonville", 'bouillonville', 0, 300), ("Beney", 'beney', 0, 300), ("Thiaucourt", 'thiaucourt', 0, -350), ("Xammes", 'xammes', 0, 300),
            ("Jaulny", 'jaulny', 0, 300), ("Viéville-en-Haye", 'vieville', 0, -300), ("Vilcey-sur-Trey", 'vilcey', 0, -300), ("Norroy", 'norroy', 0, -300),
            ("Vandières", 'vandieres', 0, 300), ("Prény", 'preny', 0, 300), ("Rembercourt", 'rembercourt', 0, 300), ("Saint-Benoît", 'st_benoit', 0, 300),
            ("Haumont", 'haumont', 0, 300), ("Dampvitoux", 'dampvitoux', 0, 300), ("Woël", 'woel', 0, 300), ("Doncourt", 'doncourt', 0, 300),
            ("Fresnes-en-Woëvre", 'fresnes', 0, 300), ("Chambley", 'chambley', 0, 300), ("Mars-la-Tour", 'mars_la_tour', 0, 300)]
features += [label(n, P[k], dx=dx, dy=dy) for n, k, dx, dy in VILLAGES]
features += [label("Dompierre-aux-Bois", LOC['dompierre'], dy=-300)]
features += [
    label("Butte de Montsec", MONTSEC, dy=350), label("Côtes de Meuse", (-11500, 1500), rot=-62), label("Combres heights", off(P['combres'], 900, -500)),
    label("Quart de Réserve", LOC['quart']), label("Bois de la Sonnard", LOC['sonnard']), label("Bois Gérard", LOC['gerard'], dy=-200),
    label("Bois-le-Prêtre", centre(wood_named("Bois le Prêtre")["poly"])), label("Bois de Thiaucourt (about here)", centre(wood_named("Thiaucourt")["poly"])),
    label("Bois de Saint-Rémy (about here)", centre(wood_named("Saint-Rémy")["poly"])),
    label("the Michel position (about here)", (2000, 6400), rot=-18), label("Woëvre", (2500, 9500)),
]
for f in features:
    if "at" in f: assert on_land(f["at"]) and on_map(f["at"], 100), (f.get("name"), f["at"], "a label off the map")
    for p in f.get("pts", []): assert on_map(p, -1), (f.get("name"), p, "a line off the map")

# ---- order of battle: (id, side, short, name, commander, type, strength, extra) ----
# Infantry regiments about 3,700 each [the note's inference from a 28,000-man division]; French divisions about 8,000;
# German line divisions 4,000 to 5,000 infantry, drawn as halves or regiments, Landwehr 3,500 [inferred in the note].
# Regiment numbers in the 2nd, 5th, 89th, 90th and 4th Divisions are standard organisation, not from the sources read,
# and the order of regiments within those divisions is inferred. Tanks count vehicles.
LOOSE = dict(loose=True)
OOB = [
    # V Corps, the west face, H-hour 8 a.m.
    ("i104", "american", "104th Inf.", "104th Infantry, 52nd Brigade, 26th Division, on the left", "Maj. Gen. Clarence R. Edwards, division", "infantry", 3700, {}),
    ("i103", "american", "103rd Inf.", "103rd Infantry, 52nd Brigade, 26th Division, in the centre", "Maj. Gen. Clarence R. Edwards, division", "infantry", 3700, {}),
    ("i101", "american", "101st Inf.", "101st Infantry, 51st Brigade, 26th Division, on the right", "Maj. Gen. Clarence R. Edwards, division", "infantry", 3700, {}),
    ("i102", "american", "102nd Inf.", "102nd Infantry, 51st Brigade, 26th Division: in close reserve behind the right, then the head of the night march", "Maj. Gen. Clarence R. Edwards, division", "infantry", 3700, {}),
    ("fr15c", "french", "15th Colonial", "French 15th Colonial Division, on the 26th Division's left", "", "infantry", 8000, {}),
    ("b8", "american", "8th Bde", "8th Infantry Brigade, 4th Division (the 58th and 59th Infantry): the supporting attack farther north", "Maj. Gen. George H. Cameron, V Corps", "infantry", 7400, {}),
    # French II Colonial Corps at the tip
    ("fr39", "french", "French 39th", "French 39th Infantry Division, on the US 1st Division's left facing Montsec and Loupmont", "", "infantry", 8000, {}),
    ("fr26", "french", "French 26th", "French 26th Division, in front of Saint-Mihiel", "", "infantry", 8000, {}),
    ("frdcp", "french", "2nd DCP", "French 2nd Dismounted Cavalry Division, on the west face", "", "infantry", 8000, {}),
    # IV Corps, the south face, H-hour 5 a.m.: the 1st Division
    ("i18", "american", "18th Inf.", "18th Infantry, 1st Brigade, 1st Division, on the far left", "Maj. Gen. Charles P. Summerall, division", "infantry", 3700, {}),
    ("i16", "american", "16th Inf.", "16th Infantry, 1st Brigade, 1st Division", "Maj. Gen. Charles P. Summerall, division", "infantry", 3700, {}),
    ("i28", "american", "28th Inf.", "28th Infantry, 2nd Brigade, 1st Division, which led the night advance toward Vigneulles", "Brig. Gen. Frank E. Bamford, 2nd Brigade", "infantry", 3650, {}),
    ("i28s", "american", "28th scouts", "The 28th Infantry's scout platoon, which met the 26th Division at Hattonchâtel (drawn as 50)", "", "infantry", 50, LOOSE),
    ("i26", "american", "26th Inf.", "26th Infantry, 2nd Brigade, 1st Division, on the right", "Brig. Gen. Frank E. Bamford, 2nd Brigade", "infantry", 3700, {}),
    ("a1", "american", "1st Div. guns", "1st Division artillery: 120 75 mm, 40 155 mm and 8 8-inch", "Maj. Gen. Charles P. Summerall, division", "artillery", 1500, dict(guns=168)),
    ("cav2", "american", "2nd Cavalry", "Provisional squadron, 2nd Cavalry, Troops D, F and H, at most 240 fighting men; Capt. Ernest N. Harmon's Troop F the advance guard", "Lt. Col. Oliver P. M. Hazard", "cavalry", 240, LOOSE),
    ("b3", "american", "3rd Div. bde", "A brigade of the 3rd Division, rushed to the 1st Division's left in the night", "", "infantry", 7400, {}),
    # the 42nd Division
    ("i166", "american", "166th Inf.", "166th Infantry, 83rd Brigade, 42nd Division, on the left", "Maj. Gen. Charles T. Menoher, division", "infantry", 3700, {}),
    ("i165", "american", "165th Inf.", "165th Infantry, 83rd Brigade, 42nd Division; its 1st Battalion under Lt. Col. William J. Donovan", "Maj. Gen. Charles T. Menoher, division", "infantry", 3700, {}),
    ("i167", "american", "167th Inf.", "167th Infantry, 84th Brigade, 42nd Division (its place in the brigade is inferred)", "Brig. Gen. Douglas MacArthur, 84th Brigade", "infantry", 3700, {}),
    ("i168", "american", "168th Inf.", "168th Infantry, 84th Brigade, 42nd Division, through the Bois de la Sonnard", "Brig. Gen. Douglas MacArthur, 84th Brigade", "infantry", 3700, {}),
    # the 89th Division
    ("i355", "american", "355th Inf.", "355th Infantry, 178th Brigade, 89th Division", "Maj. Gen. William M. Wright, division", "infantry", 3700, {}),
    ("i356", "american", "356th Inf.", "356th Infantry, 178th Brigade, 89th Division", "Maj. Gen. William M. Wright, division", "infantry", 3700, {}),
    ("i353", "american", "353rd Inf.", "353rd Infantry, 177th Brigade, 89th Division", "Maj. Gen. William M. Wright, division", "infantry", 3700, {}),
    ("i354", "american", "354th Inf.", "354th Infantry, 177th Brigade, 89th Division", "Maj. Gen. William M. Wright, division", "infantry", 3700, {}),
    # the tanks: 304th Tank Brigade (Lt. Col. George S. Patton) and the French heavies
    ("t326n", "american", "326th Bn, Renault FT", "326th Tank Battalion, Renault FT light tanks: the 25 that reached Nonsard", "Capt. Sereno Brett", "armor", 25, {}),
    ("t326", "american", "326th Bn, Renault FT", "326th Tank Battalion, Renault FT light tanks: the rest, held up by the Rupt de Mad's banks and short of petrol", "Capt. Sereno Brett", "armor", 52, {}),
    ("t304r", "american", "Bde reserve, Renault FT", "304th Tank Brigade reserve, 25 Renault FT", "Lt. Col. George S. Patton", "armor", 25, {}),
    ("t327", "american", "327th Bn, Renault FT", "327th Tank Battalion, Renault FT light tanks, with the 42nd Division", "Capt. Ronulf Compton", "armor", 47, {}),
    ("t327p", "american", "Patton's five, Renault FT", "Five Renault FT of the 327th that Patton got moving at Essey", "Lt. Col. George S. Patton", "armor", 5, {}),
    ("tschn", "french", "Schneider", "French Schneider heavy tanks with the 327th, following the infantry in the centre", "", "armor", 12, {}),
    ("tstch", "french", "Saint-Chamond", "French Saint-Chamond heavy tanks with the 327th, following the infantry in the centre", "", "armor", 6, {}),
    # I Corps, the south face: the 2nd, 5th, 90th and 82nd Divisions
    ("i9", "american", "9th Inf.", "9th Infantry, 3rd Brigade, 2nd Division", "", "infantry", 3700, {}),
    ("i23", "american", "23rd Inf.", "23rd Infantry, 3rd Brigade, 2nd Division", "", "infantry", 3700, {}),
    ("m5", "american", "5th Marines", "5th Marines, 4th Brigade, 2nd Division", "", "infantry", 3700, {}),
    ("m6", "american", "6th Marines", "6th Marines, 4th Brigade, 2nd Division", "", "infantry", 3700, {}),
    ("i6", "american", "6th Inf.", "6th Infantry, 5th Division", "", "infantry", 3700, {}),
    ("i11", "american", "11th Inf.", "11th Infantry, 5th Division", "", "infantry", 3700, {}),
    ("i60", "american", "60th Inf.", "60th Infantry, 5th Division", "", "infantry", 3700, {}),
    ("i61", "american", "61st Inf.", "61st Infantry, 5th Division", "", "infantry", 3700, {}),
    ("i357", "american", "357th Inf.", "357th Infantry, 179th Brigade, 90th Division", "", "infantry", 3700, {}),
    ("i358", "american", "358th Inf.", "358th Infantry, 179th Brigade, 90th Division", "", "infantry", 3700, {}),
    ("i359", "american", "359th Inf.", "359th Infantry, 180th Brigade, 90th Division, on the Quart-en-Réserve", "", "infantry", 3700, {}),
    ("i360", "american", "360th Inf.", "360th Infantry, 180th Brigade, 90th Division", "", "infantry", 3700, {}),
    ("d82w", "american", "82nd Div.", "82nd Division, two regiments west of the Moselle", "", "infantry", 7400, {}),
    ("d82e", "american", "82nd Div.", "82nd Division, two regiments on the east bank of the Moselle", "", "infantry", 7400, {}),
    ("d78", "american", "78th Div.", "78th Division, from corps reserve, which relieved the 2nd Division on 16 September", "", "infantry", 7400, {}),
    # German Army Detachment C (Lt. Gen. Georg Fuchs) and the Metz Group
    ("g255a", "german", "255th Div.", "255th Division, half (Metz Group)", "", "infantry", 2250, {}),
    ("g255b", "german", "255th Div.", "255th Division, half (Metz Group)", "", "infantry", 2250, {}),
    ("g31l", "german", "31st Ldw Bde", "31st Landwehr Brigade (Metz Group)", "", "infantry", 1750, {}),
    ("g84l", "german", "84th Ldw Bde", "84th Landwehr Brigade (Metz Group), east of the Moselle", "", "infantry", 1750, {}),
    ("g77a", "german", "77th Res. Div.", "77th Reserve Division, half (Gorze Group), virtually annihilated", "", "infantry", 2250, {}),
    ("g77b", "german", "77th Res. Div.", "77th Reserve Division, half (Gorze Group), virtually annihilated", "", "infantry", 2250, {}),
    ("g10_398", "german", "398th IR", "398th Infantry Regiment, 10th Division (Gorze Group), facing the 1st Division", "", "infantry", 1000, {}),
    ("g398_3", "german", "III/398th", "3rd Battalion, 398th Infantry, practically all of it captured on the first day (drawn as 500)", "", "infantry", 500, {}),
    ("g10_47", "german", "47th IR", "47th Infantry Regiment, 10th Division (Gorze Group)", "", "infantry", 1500, {}),
    ("g10_6", "german", "6th Grenadiers", "6th Grenadier Regiment, 10th Division (Gorze Group), in the Bois de la Sonnard", "", "infantry", 1500, {}),
    ("g5l65", "german", "65th Ldw", "65th Landwehr Regiment, 5th Landwehr Division (Mihiel Group)", "", "infantry", 1200, {}),
    ("g5l66", "german", "66th Ldw", "66th Landwehr Regiment, 5th Landwehr Division (Mihiel Group), at Apremont", "", "infantry", 1200, {}),
    ("g5l3", "german", "5th Ldw Div.", "5th Landwehr Division, its third regiment (Mihiel Group)", "", "infantry", 1100, {}),
    ("g192a", "german", "192nd Div.", "192nd Division, half (Mihiel Group), relieving the 31st at the tip", "", "infantry", 2250, {}),
    ("g192b", "german", "192nd Div.", "192nd Division, half (Mihiel Group), relieving the 31st at the tip", "", "infantry", 2250, {}),
    ("g31", "german", "31st Div.", "31st Division, being relieved by the 192nd (Mihiel Group)", "", "infantry", 4500, {}),
    ("g35a", "german", "35th k.u.k.", "35th Austro-Hungarian Division, half (Combres Group)", "", "infantry", 2250, {}),
    ("g35b", "german", "35th k.u.k.", "35th Austro-Hungarian Division, half (Combres Group)", "", "infantry", 2250, {}),
    ("g13l60", "german", "60th Ldw", "60th Landwehr Regiment, 13th Landwehr Division (Combres Group), facing the 26th Division", "", "infantry", 1200, {}),
    ("g13l82", "german", "82nd Ldw", "82nd Landwehr Regiment, 13th Landwehr Division (Combres Group), facing the 26th Division", "", "infantry", 1200, {}),
    ("g13l3", "german", "13th Ldw Div.", "13th Landwehr Division, its third regiment (Combres Group)", "", "infantry", 1100, {}),
    ("g8la", "german", "8th Ldw Div.", "8th Landwehr Division, half (Combres Group)", "", "infantry", 1750, {}),
    ("g8lb", "german", "8th Ldw Div.", "8th Landwehr Division, half (Combres Group)", "", "infantry", 1750, {}),
    # reserves that came in
    ("g107", "german", "107th Div.", "107th Division, from reserve: held the Combres heights while the tip escaped", "", "infantry", 4500, {}),
    ("g28r", "german", "28th Res. Div.", "28th Reserve Division, from reserve: held the Combres heights while the tip escaped", "", "infantry", 4500, {}),
    ("gfresh", "german", "two fresh divisions", "Two fresh German divisions that counter-attacked the 5th Division on 13 September (not named in the sources read)", "", "infantry", 9000, {}),
]
BASE = {row[0]: row for row in OOB}
assert len(BASE) == len(OOB), "a duplicate unit id"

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
def hold_until(id, t0):  # stand until the minute before t0, then turn and go
    if sec(t0) - sec(KEYS[id][-1]["t"]) > 120: keys(id, [K(plus(t0, -1), last(id))])
def at(id, t, **kw): hold_until(id, t); keys(id, [K(t, last(id), **kw)])  # a change in place
def hide(id, t): at(id, t, state="hidden")
def dense(pts, step=1200):  # no straight leg longer than `step`, so no leg runs past three hours
    out = [pts[0]]
    for a, b in zip(pts, pts[1:]):
        n = max(1, math.ceil(math.dist(a, b) / step))
        out += [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(1, n + 1)]
    return [p for i, p in enumerate(out) if i == 0 or math.dist(p, out[i - 1]) > 5]
def heading(a, b): return round(math.degrees(math.atan2(b[0] - a[0], b[1] - a[1])) % 360)
PACE = 3  # km/h: a column of foot on a mud road in the rain
def walk(t0, pts, state="column", kmh=PACE):  # keys along a path at a pace
    pts = dense(pts); t, out = sec(t0), []
    for i, p in enumerate(pts):
        if i: t += math.dist(pts[i - 1], p) / (kmh / 3.6)
        out.append(K(fmt(t), p, h=heading(p, pts[i + 1]) if i + 1 < len(pts) else heading(pts[i - 1], p), **(dict(state=state) if i == 0 else {})))
    return out
def move(id, t0, pts, h=None, state="line", moving="column", kmh=PACE):  # from where it stands along pts at a pace; returns the arrival time
    hold_until(id, t0)
    ks = walk(t0, [last(id)] + list(pts), moving, kmh)
    if len(ks) == 1: at(id, t0, state=state, **({"h": h} if h is not None else {})); return t0
    ks[-1]["state"] = state
    if h is not None: ks[-1]["h"] = h
    keys(id, ks); return ks[-1]["t"]
def go(id, t0, t1, pts, h=None, state="line", moving="column"):  # from where it stands along pts, arriving at t1
    hold_until(id, t0)
    pts = dense([last(id)] + list(pts)); d = [0]
    if len(pts) == 1: return at(id, t1, state=state, **({"h": h} if h is not None else {}))
    for a, b in zip(pts, pts[1:]): d.append(d[-1] + math.dist(a, b))
    ks = [K(fmt(sec(t0) + (sec(t1) - sec(t0)) * d[i] / d[-1]), p, h=heading(p, pts[i + 1]) if i + 1 < len(pts) else heading(pts[i - 1], p)) for i, p in enumerate(pts)]
    ks[0]["state"] = moving; ks[-1]["state"] = state
    if h is not None: ks[-1]["h"] = h
    keys(id, ks)
def fire(id, t0, t1, state="line"): at(id, t0, state="firing"); at(id, t1, state=state)
LOSS = {}  # id: [(t0, t1, men)], losses falling evenly over each span
def lose(id, t0, t1, n): LOSS.setdefault(id, []).append((t0, t1, n))
def smoke(at_, t0, t1, rate=8, spread=300): features.append(dict(type="smoke", at=list(map(round, at_)), rate=rate, spread=spread, **{"from": t0, "until": t1}))
def strike(name, at_, t0, t1, spread=700, h=60): features.append(dict(type="airstrike", name=name, at=list(map(round, at_)), spread=spread, h=h, **{"from": t0, "until": t1}))
for id in BASE: appear(id, START, (0, 0), 0, state="hidden")

# ---- where each unit stands at midnight on the 11th: just behind its side's front line ----
# (id, place, facing). Units that arrive later stay hidden.
STAND = [
    # the west face, facing south-east
    ("i104", (-14700, 9200), 125), ("i103", (-15700, 8500), 125), ("i101", (-16700, 7800), 125), ("i102", (-17700, 7600), 125),
    ("fr15c", (-14700, 10800), 150), ("b8", (-15800, 13300), 100),
    # the tip
    ("fr39", (-6400, -12350), 0), ("fr26", (-19500, -9500), 70), ("frdcp", (-20000, 1500), 90),
    # IV Corps, facing north
    ("i18", (-2700, -11850), 0), ("i16", (-1900, -11600), 0), ("i28", (-1100, -11500), 0), ("i28s", (-1100, -11750), 0), ("i26", (-300, -11400), 0),
    ("a1", (-1300, -13300), 0),
    ("i166", (100, -11350), 0), ("i165", (900, -11300), 5), ("i167", (1700, -11150), 5), ("i168", (2500, -11100), 5),
    ("i355", (3600, -11000), 0), ("i356", (4500, -10950), 0), ("i353", (5600, -10600), 345), ("i354", (6700, -10500), 345),
    ("t326n", (-2900, -13000), 0), ("t326", (-2400, -13200), 0), ("t304r", (-2600, -13900), 0),
    ("t327", (1500, -12300), 0), ("t327p", (1900, -12300), 0), ("tschn", (2600, -12200), 0), ("tstch", (3000, -12300), 0),
    # I Corps
    ("i9", (7500, -10500), 330), ("i23", (8300, -10000), 330), ("m5", (9000, -9300), 340), ("m6", (9700, -8700), 345),
    ("i6", (10300, -7900), 355), ("i11", (11000, -7450), 0), ("i60", (11800, -7600), 0), ("i61", (12600, -8100), 0),
    ("i357", (13400, -8100), 0), ("i358", (14300, -7800), 0), ("i359", (15200, -7600), 0), ("i360", (16200, -7500), 0),
    ("d82w", (18000, -7400), 0), ("d82e", (20300, -7100), 0),
    # the Germans, facing out of the salient
    ("g84l", (20300, -5700), 180), ("g31l", (18000, -6000), 180), ("g255b", (15600, -6300), 180), ("g255a", (13300, -6600), 180),
    ("g77b", (10900, -5900), 180), ("g77a", (8500, -8500), 200),
    ("g10_6", LOC['sonnard'], 190), ("g10_47", (900, -10000), 180), ("g10_398", (-1500, -10300), 180), ("g398_3", (-600, -10200), 180),
    ("g5l65", (-6500, -10900), 180), ("g5l66", (-10600, -12900), 170), ("g5l3", (-13800, -12500), 200),
    ("g192b", (-16200, -11000), 220), ("g192a", (-17900, -8800), 250), ("g31", (-11000, -6500), 200),
    ("g35a", (-18600, -3000), 270), ("g35b", (-18200, 2500), 270),
    ("g13l3", (-17400, 5600), 280), ("g13l82", (-16300, 6600), 300), ("g13l60", (-15100, 7700), 310),
    ("g8la", (-13600, 10500), 320), ("g8lb", (-15200, 13700), 280),
]
for id, p, h in STAND: appear(id, START, p, h)

# ==== MOVEMENTS ====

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
    spans = sorted((s for s in spans if s[2]), key=lambda s: sec(s[0])); cur, pts = BASE[id][6], []
    for t0, t1, n in spans:
        assert state_at(id, t0) not in (None, "hidden") and state_at(id, t1) not in (None, "hidden"), (id, t0, t1, "losses while off the map")
        pts += [(sec(t0), cur), (sec(t1), cur - n)]; cur -= n
    assert cur >= 0, (id, cur)
    s_at = curve(pts, BASE[id][6]); have = {k["t"] for k in KEYS[id]}
    for s, _ in pts:
        t = fmt(s)
        if t not in have: KEYS[id].append(K(t, pose(id, t))); have.add(t)
    KEYS[id].sort(key=lambda k: sec(k["t"]))
    for k in KEYS[id]: k["strength"] = s_at(sec(k["t"]))
def strength(id, t): return next((k["strength"] for k in reversed(KEYS[id]) if sec(k["t"]) <= sec(t) and "strength" in k), BASE[id][6])
def lost(id, t): return BASE[id][6] - strength(id, t)
# ==== FIGURES ====
assert set(KEYS) == set(BASE), set(KEYS) ^ set(BASE)
BUSY = {"skirmish", "firing", "charge", "retreat", "rout"}
for id in KEYS: assert state_at(id, END) not in BUSY, (id, state_at(id, END), "a last key busy holds time-lapse to the end")

# ---- assemble and check ----
for id in KEYS:
    if carried(id, "state") != "hidden" and sec(KEYS[id][-1]["t"]) < sec(END): KEYS[id].append(K(END, last(id)))
TOP = {"infantry": 6, "artillery": 6, "cavalry": 15, "armor": 8}  # km/h, the fastest any leg may go; a Renault FT made 8 on good going
units = []
for id, side, short, name, commander, type, strength0, extra in OOB:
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
        assert state == "hidden" or on_land((k["x"], k["y"])), (id, k["t"], (k["x"], k["y"]), "off the map or in a river")
    units.append(dict(id=id, side=side, name=name, short=short, commander=commander, type=type, strength=strength0, keys=ks, **extra))
for f in features:
    if f.get("type") in ("smoke", "airstrike"): assert on_land(f["at"]), (f.get("name"), f["at"])

# ---- chapters: (time, title, text, camera centre, metres across, playback speed, when) ----
# `when` holds the clock time the sources record, French time, written as the war diaries wrote it.
CHAPTERS = [
    (D(12, "01:00"), "The guns", "Thursday 12 September 1918. The salient has stood since 1914: a V about 25 km deep, its base from Pont-à-Mousson on the Moselle to Haudiomont, its tip at Saint-Mihiel on the Meuse. 'At precisely 0100, all of the Allied guns simultaneously opened', about 3,000 of them, in steady rain.", (0, 0), 42000, 300, "1.00 a.m."),
]
# ==== CHAPTER CHECKS ====
events = [dict(t=t, title=a, text=b, at=list(at_), view=v, speed=s, **({"when": w} if w else {})) for t, a, b, at_, v, s, w in CHAPTERS]
for e in events:  # without `when` the card speaks the nearest hour (app.js chapterWhen), so it must be near the frame's clock
    s = sec(e["t"]) % 86400; hh = [n % 12 or 12 for n in (int(s // 3600), int(s // 3600) + 1)]; num = re.search(r"\d+", e.get("when", ""))
    assert not num or int(num[0]) in hh, (e["t"], e["when"], "the card's hour is not the frame's")
    assert "when" in e or abs(s - math.floor(s / 3600 + 0.5) * 3600) <= 15 * 60, (e["t"], e["title"], "give it a when")
    assert e["speed"] in (1, 2, 5, 10, 20, 30, 60, 120, 300, 600, 1800, 3600, 7200), (e["title"], e["speed"], "not a speed the menu offers (sim.js SPEEDS)")
    assert on_map(e["at"], 500 if e["view"] < 2 * HALF_EXTENT else -1), (e["title"], e["at"])
assert [sec(e["t"]) for e in events] == sorted(sec(e["t"]) for e in events)

OUTCOME = {"result": "American and French victory: the salient cut off and taken in two days", "losses": [
    ["american", "About 7,000 (Carter, CMH); the ABMC guide gives fewer than 9,000."],
    ["german", "About 2,300 killed or wounded, about 16,000 captured and about 450 guns (Carter, CMH)."]]}
SOURCES = [
    "Donald A. Carter, <i>St. Mihiel, 12–16 September 1918</i>, The U.S. Army Campaigns of World War I, CMH Pub 77-7 (Center of Military History, 2018): the plan, the clock and every quotation.",
    "Terrain: " + T["source"] + ", 30 m, sampled to 50 m. A surface model: woods stand 20 to 30 m above the fields, and Lac de Madine, a reservoir of the 1960s, shows as a flat sheet.",
    "OpenStreetMap contributors (ODbL): the villages, the woods, the rivers and the Tranchée de Calonne.",
]
TINTS = []
# ==== TINTS ====

battle = dict(
    id="saint-mihiel", name="Saint-Mihiel", date="1918-09-12", dateText="12 to 16 September 1918", place="The Saint-Mihiel salient, Meuse and Meurthe-et-Moselle, France",
    origin=dict(lat=LAT0, lon=LON0), extent=2 * HALF_EXTENT, start=START, end=END, sunrise="06:08", sunset="18:56", speed=60, lapse=3600, menPerDot=40,
    water=WATER, terrainExaggeration=2, contourInterval=10, trees=dict(density=0.00006), fields=FIELDS, wind=dict(x=0.5, y=0.3),
    view=dict(x=0, y=0, width=2 * HALF_EXTENT),
    sides=dict(american=dict(name="Americans (First Army, Pershing)", color="#2a55a0", light="#7090c8", dark="#15305e"),
               french=dict(name="French (II Colonial Corps, the 15th Colonial Division, the heavy tanks)", color="#6d8fb5", light="#a9c0dc", dark="#36506e"),
               german=dict(name="Germans and Austro-Hungarians (Army Detachment C, Fuchs)", color="#4a4a42", light="#8c8c80", dark="#22221e")),
    features=features, units=units, events=events, tints=TINTS, outcome=OUTCOME, sources=SOURCES,
)
json.dump(battle, open(HERE + "battle.json", "w"), indent=1, ensure_ascii=False)
print(len(units), "units (", ", ".join(f"{sum(u['side'] == s for u in units)} {s}" for s in battle["sides"]), "),", len(events), "chapters,", len(features), "features,", len(FIELDS), "fields")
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
