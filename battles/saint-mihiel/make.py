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
            ("Billy", 'billy', 0, 300), ("Hattonchâtel", 'hattonchatel', 0, 320), ("Vigneulles", 'vigneulles', 0, -320), ("Hattonville", 'hattonville', 900, -250),
            ("Creuë", 'creue', 0, -300), ("Heudicourt", 'heudicourt', 0, -300), ("Buxerulles", 'buxerulles', 0, -300), ("Loupmont", 'loupmont', 0, -300),
            ("Apremont", 'apremont', 0, -300), ("Montsec", 'montsec', 300, -450), ("Xivray", 'xivray', 0, -300), ("Richecourt", 'richecourt', 0, 280),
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
    label("Butte de Montsec", MONTSEC, dy=500), label("Côtes de Meuse", (-11500, 1500), rot=-62), label("Combres heights", off(P['combres'], 900, -500)),
    label("Quart de Réserve", LOC['quart']), label("Bois de la Sonnard", LOC['sonnard']), label("Bois Gérard", LOC['gerard'], dy=-200),
    label("Bois-le-Prêtre", centre(wood_named("Bois le Prêtre")["poly"])), label("Bois de Thiaucourt (about here)", centre(wood_named("Thiaucourt")["poly"])),
    label("Bois de Saint-Rémy (about here)", centre(wood_named("Saint-Rémy")["poly"]), dy=-700),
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
    ("t326", "american", "326th Bn, Renault FT", "326th Tank Battalion, Renault FT light tanks: the rest. Tanks were held up by the Rupt de Mad's banks and broken bridges, and ran short of petrol; where these stopped is not recorded", "Capt. Sereno Brett", "armor", 52, {}),
    ("t304r", "american", "Bde reserve, Renault FT", "304th Tank Brigade reserve, 25 Renault FT", "Lt. Col. George S. Patton", "armor", 25, {}),
    ("t327", "american", "327th Bn, Renault FT", "327th Tank Battalion, Renault FT light tanks, with the 42nd Division", "Capt. Ranulf Compton", "armor", 47, {}),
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
    ("d78", "american", "78th Div.", "78th Division's four infantry regiments, from corps reserve, which relieved the 2nd Division on 16 September", "", "infantry", 14800, dict(ranks=4)),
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
    L = sum(math.dist(a, b) for a, b in zip([last(id)] + list(pts), pts)); span = sec(t1) - sec(t0)
    pts = dense([last(id)] + list(pts), min(1200, max(100, L * 9000 / span))); d = [0]  # no leg longer than two and a half hours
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
def strike(name, at_, t0, t1, spread=700, h=60, aircraft=None):
    f = dict(type="airstrike", name=name, at=list(map(round, at_)), spread=spread, h=h, **{"from": t0, "until": t1})
    if aircraft: f["aircraft"] = aircraft
    features.append(f)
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
    ("d82w", (18200, -7350), 0), ("d82e", (20450, -7300), 290),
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
# Recorded times are the note's; every route between recorded places, and every time the note marks inferred, is an
# inference: straight lines between the places, at the pace the recorded times give.
def A(hm): return D(12, hm)
def B(hm): return D(13, hm)
def legs(id, *ls, moving="line"):  # (t0, t1, point, facing, state) in order; each leg starts where the last one ended
    for t0, t1, p, h, st in ls: go(id, t0, t1, [p], h, st, moving)

# ---- 12 September, before H-hour: the guns from 1 a.m. on the German front lines and the roads behind them ----
def along_line(line, step):  # points every `step` metres along a line
    out, carry = [], 0
    for a, b in zip(line, line[1:]):
        L = math.dist(a, b); d = carry
        while d < L: out.append((a[0] + (b[0] - a[0]) * d / L, a[1] + (b[1] - a[1]) * d / L)); d += step
        carry = d - L
    return out
for p in along_line(FRONT_G, 2500): smoke(p, A("01:00"), A("05:00"), rate=5, spread=800)
fire("a1", A("01:00"), A("05:30"))

# ---- the south face, H-hour 5 a.m.: a rolling barrage 100 m every four minutes, drawn here as 300 m every twelve ----
def y_on(line, x):  # the y of a line at x, on its south-face stretch
    for a, b in zip(line, line[1:]):
        if min(a[0], b[0]) <= x <= max(a[0], b[0]) and a[1] < -5000 and b[1] < -5000: return a[1] + (b[1] - a[1]) * (x - a[0]) / ((b[0] - a[0]) or 1)
for x in range(-2500, 16001, 1500):
    y0 = y_on(FRONT_G, x)
    for n in range(15):
        smoke((x, y0 + 200 + 300 * n), plus(A("05:00"), 12 * n), plus(A("05:00"), 12 * n + 12), rate=10, spread=600)

# The 1st Division: the first objective, the south bank of the Rupt de Mad to Richecourt, at 5.30; the Quart de Réserve
# and the third objective, the north edge of the Bois de Rat, between 9.30 and 10; on again at 11 behind a barrage; the
# day objective, Nonsard and Lamarche, at 12.20. From 5.45 p.m. the night advance; at 10 the 28th astride the
# Vigneulles–Saint-Benoît road, the 26th and 16th flanking it; on again at 3.15, Hattonville at 6.20.
legs("i18", (A("05:00"), A("05:30"), (-2600, -10300), 0, "firing"), (A("05:45"), A("09:45"), (-2900, -7400), 0, "line"),
     (A("11:00"), A("12:20"), (-2600, -4900), 0, "line"), (A("17:45"), A("20:00"), (-3400, -3300), 330, "line"), (B("03:15"), B("06:00"), (-4300, -1500), 330, "line"))
legs("i16", (A("05:00"), A("05:30"), (-1700, -10300), 0, "firing"), (A("05:45"), A("08:00"), (-1700, -8300), 0, "line"))
fire("i16", A("08:00"), A("09:30")); legs("i16", (A("09:30"), A("09:50"), (-1700, -7300), 0, "line"), (A("11:00"), A("12:20"), (-1700, -4800), 0, "line"),
     (A("17:45"), A("22:00"), (-3800, 300), 330, "line"), (B("03:15"), B("06:00"), (-4500, -200), 270, "line"))
legs("i28", (A("05:00"), A("05:30"), (-900, -10300), 0, "firing"), (A("05:45"), A("08:00"), (-700, -8400), 0, "line"))
fire("i28", A("08:00"), A("09:30")); legs("i28", (A("09:30"), A("09:50"), (-800, -7300), 0, "line"), (A("11:00"), A("12:20"), (-900, -4400), 0, "line"),
     (A("17:45"), A("22:00"), (-2500, 850), 330, "line"), (B("03:15"), B("06:20"), P['hattonville'], 290, "line"))
legs("i28s", (A("05:00"), A("05:30"), (-1000, -10500), 0, "line"), (A("05:45"), A("09:50"), (-900, -7500), 0, "line"), (A("11:00"), A("12:20"), (-1000, -4600), 0, "line"),
     (A("17:45"), A("22:00"), (-2600, 650), 330, "line"), (B("03:15"), B("06:20"), off(P['hattonville'], 0, -150), 290, "line"), (B("06:30"), B("07:15"), off(P['hattonchatel'], 150, 0), 270, "line"))
legs("i26", (A("05:00"), A("05:30"), (0, -10200), 0, "firing"), (A("05:45"), A("09:45"), (100, -7200), 0, "line"),
     (A("11:00"), A("12:20"), (-115, -3600), 0, "line"), (A("17:45"), A("22:00"), (-1200, 1050), 330, "line"), (B("03:15"), B("06:00"), (-3500, 1800), 290, "line"))
lose("i18", A("05:00"), A("10:00"), 120); lose("i16", A("05:00"), A("10:00"), 140); lose("i28", A("05:00"), A("10:00"), 150); lose("i26", A("05:00"), A("10:00"), 134)
# the 75s in position near the Bois de Rat at 5.30 p.m. [FD]
legs("a1", (A("12:30"), A("17:30"), (-1000, -7000), 0, "firing"), moving="column"); at("a1", A("19:00"), state="line")
# the provisional squadron: ordered to Nonsard at 1.35, there about 4; through the infantry at 5.20; ambushed 2 km on,
# back 300 m, dismounted, and withdrawn behind the 1st [the ambush's times inferred]
appear("cav2", A("13:35"), P['beaumont'], 0, state="column")
go("cav2", A("13:36"), A("16:00"), [P['rambucourt'], P['xivray'], P['nonsard']], 0, "line")
legs("cav2", (A("17:20"), A("17:31"), (-2900, -3300), 320, "line"), moving="column"); at("cav2", A("17:32"), state="firing")
legs("cav2", (A("17:33"), A("17:35"), (-2700, -3500), 320, "skirmish"), moving="retreat")
legs("cav2", (A("17:36"), A("17:45"), (-1600, -5200), 0, "line"), moving="retreat")
smoke((-2500, -3300), A("17:46"), A("22:00"), rate=6, spread=400)  # burning huts in the Bois de Nonsard [CMH]
# a brigade of the 3rd Division to the 1st's left in the night [no time recorded]
appear("b3", A("20:00"), (-3000, -13000), 0, state="column"); go("b3", A("20:01"), B("02:00"), [P['xivray'], (-3900, -6500)], 270, "line", "column")

# The 42nd Division, the main effort: the 166th with the 1st at Lahayville; the 168th through the Bois de la Sonnard
# by 6.30; Essey about noon; 1/165th on its objectives by 2; Pannes about 2; every unit on its objectives by 4.30.
legs("i166", (A("05:00"), A("06:00"), off(P['lahayville'], 300, 0), 0, "firing"), (A("06:15"), A("10:00"), (300, -7000), 0, "line"), (A("11:00"), A("16:30"), (400, -3900), 0, "line"))
legs("i165", (A("05:00"), A("07:00"), (1000, -8800), 0, "line"), (A("07:15"), A("12:00"), (1200, -5800), 0, "line"), (A("12:15"), A("14:00"), (1300, -4300), 0, "line"))
legs("i167", (A("05:00"), A("07:30"), (1800, -8500), 0, "line"), (A("07:45"), A("10:45"), (1900, -7300), 0, "firing"), (A("11:00"), A("12:00"), off(P['essey'], 0, -300), 0, "line"), (A("12:15"), A("14:00"), off(P['pannes'], 300, 300), 0, "line"), (A("14:15"), A("16:30"), (1900, -3600), 0, "line"))
legs("i168", (A("05:00"), A("05:45"), off(LOC['sonnard'], 0, -600), 0, "line"))
fire("i168", A("05:45"), A("06:30")); legs("i168", (A("06:30"), A("06:45"), off(LOC['sonnard'], 0, 200), 0, "line"), (A("07:00"), A("11:00"), (2700, -7000), 0, "line"), (A("11:15"), A("16:30"), (2600, -4200), 0, "line"))
lose("i168", A("05:45"), A("06:30"), 210)
# 13 September: up to Saint-Benoît and the line north of it [the 16 September line; times inferred]
legs("i166", (B("05:00"), B("09:00"), (-700, 2400), 0, "line"), moving="column"); legs("i165", (B("05:00"), B("09:30"), (500, 2700), 0, "line"), moving="column")
legs("i167", (B("05:30"), B("10:00"), (1600, 2900), 10, "line"), moving="column"); legs("i168", (B("05:30"), B("10:00"), (800, 800), 0, "line"), moving="column")

# The 89th: through the Bois de Mort-Mare by 8; Euvezin about noon; that evening about a mile short of Beney; Beney before
# dawn on the 13th and Xammes early; the Bois de Dampvitoux on the 13th.
legs("i355", (A("05:00"), A("08:00"), (3500, -8300), 0, "line"), (A("08:15"), A("12:00"), (3600, -5800), 0, "line"), (A("12:15"), A("16:00"), (3100, -3000), 0, "line"),
     (B("02:00"), B("04:00"), off(P['beney'], 0, -200), 0, "line"), (B("06:00"), B("11:00"), (3300, 2800), 0, "line"))
legs("i356", (A("05:00"), A("08:00"), (4400, -8200), 0, "line"), (A("08:15"), A("12:00"), (4300, -5300), 0, "line"), (A("12:15"), A("15:00"), off(P['bouillonville'], 0, -200), 0, "line"),
     (B("02:00"), B("06:00"), off(P['xammes'], 0, -200), 0, "line"), (B("06:15"), B("10:00"), (5300, 1300), 0, "line"))
legs("i353", (A("05:00"), A("08:00"), (5300, -8000), 0, "line"), (A("08:15"), A("12:00"), (5000, -5000), 0, "line"), (A("12:15"), A("16:00"), (4900, -3000), 0, "line"),
     (B("05:00"), B("11:00"), (4300, 2000), 0, "line"))
legs("i354", (A("05:00"), A("08:00"), (6200, -7800), 345, "line"), (A("08:15"), A("12:00"), (5700, -4800), 345, "line"), (A("12:15"), A("16:00"), (5400, -2800), 0, "line"),
     (B("05:00"), B("10:00"), (6200, 1500), 0, "line"))

# The tanks: the 326th with the 1st, 25 of them at Nonsard with the infantry and out of petrol; tanks held up by the
# Rupt de Mad's banks and broken bridges [where the rest stopped is inferred]; the 327th with the 42nd, held up in the
# shell holes and mud; Patton's five from Essey to Pannes, out of fuel, then with petrol brought up on sledges, line
# abreast north to Beney in the afternoon, which was probably not held [the times and the return are inferred]. The
# sources read do not follow the tanks past the 12th, so every tank unit leaves the map after dark at 8.
legs("t326n", (A("05:30"), A("07:00"), (-2600, -10500), 0, "line"), (A("07:15"), A("10:00"), (-2100, -7500), 0, "line"), (A("11:00"), A("12:20"), off(P['nonsard'], 200, -200), 0, "line"))
legs("t326", (A("05:30"), A("08:00"), (-2300, -10700), 0, "line"))
legs("t304r", (A("06:00"), A("07:00"), (-2800, -12400), 0, "line"), moving="column")
legs("t327", (A("05:30"), A("09:30"), (1500, -8200), 0, "line"))  # behind the 42nd's infantry, north of Saint-Baussant
legs("t327p", (A("05:30"), A("09:30"), (1900, -8500), 0, "line"), (A("10:30"), A("11:45"), off(P['essey'], 200, -200), 0, "line"), (A("14:03"), A("14:14"), (1500, -5300), 0, "line"))
go("t327p", A("14:18"), A("14:52"), [off(P['pannes'], 200, 0), off(P['beney'], 0, -250)], 15, "firing", "line"); at("t327p", A("15:30"), state="line")
legs("t327p", (A("16:45"), A("18:00"), off(P['pannes'], 200, 0), 180, "line"))
legs("tschn", (A("05:30"), A("10:00"), (2400, -8500), 0, "line"), (A("10:15"), A("13:00"), (2200, -7000), 0, "line"))
legs("tstch", (A("05:30"), A("10:00"), (2800, -8800), 0, "line"), (A("10:15"), A("13:00"), (2600, -7400), 0, "line"))
for id in ("t326n", "t326", "t304r", "t327", "t327p", "tschn", "tstch"): hide(id, A("20:00"))

# I Corps: the 2nd from Limey through Remenauville and the Bois du Four (by 7), Thiaucourt by noon, Jaulny about 1 and
# left that evening, retaken on the 13th; two strong counter-attacks that evening near Thiaucourt and two more on the
# 13th; more on the 15th; relieved by the 78th on the 16th.
legs("i9", (A("05:00"), A("07:00"), (7200, -8600), 330, "line"), (A("07:15"), A("10:00"), (6400, -4500), 340, "line"), (A("10:15"), A("12:00"), (5600, -2300), 340, "line"), (A("12:15"), A("14:00"), (5600, -900), 0, "line"))
legs("i23", (A("05:00"), A("07:00"), (7800, -8300), 330, "line"), (A("07:15"), A("10:00"), (7200, -5000), 340, "line"), (A("10:15"), A("12:00"), off(P['thiaucourt'], 400, -200), 340, "line"), (A("12:15"), A("14:00"), (6600, -700), 0, "line"))
legs("m5", (A("05:00"), A("07:00"), off(P['remenauville'], 0, 600), 330, "line"), (A("07:15"), A("10:00"), (7800, -4800), 340, "line"), (A("10:15"), A("12:00"), (7300, -2700), 350, "line"),
     (A("12:10"), A("13:00"), off(P['jaulny'], 0, -200), 0, "line"), (A("18:00"), A("19:00"), (7400, -1600), 180, "line"))
legs("m6", (A("05:00"), A("07:00"), (9200, -7200), 340, "line"), (A("07:15"), A("10:00"), (8700, -4800), 345, "line"), (A("10:15"), A("12:00"), (8200, -2800), 0, "line"), (A("12:15"), A("14:00"), (8400, -1500), 0, "line"))
for id in ("i23", "i9"): fire(id, A("19:00"), A("20:30"))
legs("m5", (B("09:00"), B("10:00"), off(P['jaulny'], 0, -200), 0, "line"))
for id in ("i9", "i23", "m5"): fire(id, B("14:00"), B("16:00"))
for id in ("m5", "m6"): fire(id, D(15, "12:50"), D(15, "14:30"))
lose("i9", A("05:00"), A("12:00"), 150); lose("i23", A("05:00"), A("12:00"), 150); lose("m5", A("05:00"), A("13:00"), 150); lose("m6", A("05:00"), A("12:00"), 150)
# the 78th up from Limey in the night of the 15th, the 2nd back behind Thiaucourt [times inferred]
appear("d78", D(15, "22:00"), off(P['limey'], 0, -200), 0, state="column"); go("d78", D(15, "22:01"), D(16, "04:00"), [P['thiaucourt'], (7000, -1000)], 0, "line", "column")
for id, p in (("i9", (5600, -4500)), ("i23", (6300, -4800)), ("m5", (7000, -4600)), ("m6", (7700, -4300))):
    go(id, D(16, "04:30"), D(16, "07:00"), [p], 180, "line", "column")
# The 5th: through the Bois de la Rappe's machine guns by 6.15, Viéville about noon; two fresh German divisions
# counter-attack it on the 13th and small parties get into the Bois Gérard; the line not much changed by midnight; again
# on the 14th; its extreme right some 800 yards forward on the 15th and 16th.
legs("i6", (A("05:00"), A("06:15"), (10100, -6500), 0, "firing"), (A("06:30"), A("12:00"), (9600, -3500), 0, "line"))
legs("i11", (A("05:00"), A("06:15"), (10800, -6000), 0, "firing"), (A("06:30"), A("12:00"), off(P['vieville'], 100, 200), 0, "line"))
legs("i60", (A("05:00"), A("06:30"), (11700, -6200), 0, "line"), (A("06:45"), A("12:30"), (11400, -3700), 0, "line"))
legs("i61", (A("05:00"), A("07:00"), (12300, -6800), 0, "line"), (A("07:15"), A("13:00"), (12300, -4300), 0, "line"))
for id in ("i6", "i11"): fire(id, B("16:15"), B("17:30")); fire(id, D(14, "10:00"), D(14, "11:00"))
legs("i61", (D(15, "10:00"), D(15, "14:00"), (12300, -3570), 0, "line"))
lose("i6", A("05:00"), A("06:15"), 100); lose("i11", A("05:00"), A("06:15"), 100); lose("i6", B("16:15"), B("17:30"), 80); lose("i11", B("16:15"), B("17:30"), 80)
appear("gfresh", B("10:00"), (11000, 1500), 180, state="column")
legs("gfresh", (B("10:01"), B("16:15"), off(LOC['gerard'], 300, 700), 200, "firing"), moving="column"); at("gfresh", B("17:30"), state="line")
legs("gfresh", (B("17:45"), B("20:00"), (10800, 0), 180, "line"), moving="retreat")
legs("gfresh", (D(14, "08:00"), D(14, "10:00"), off(LOC['gerard'], 300, 700), 200, "firing"), moving="column"); at("gfresh", D(14, "11:00"), state="line")
legs("gfresh", (D(14, "11:15"), D(14, "13:00"), (10800, 0), 180, "line"), moving="retreat")
# The 90th: on its objective by 1.30; on the 13th it attacks in the Forêt des Venchères at 9.30 and is on its objective,
# just this side of Vilcey, by 5.
for id, p1, p2 in (("i357", (13200, -6000), (12900, -4700)), ("i358", (14200, -6100), off(P['vilcey'], 0, -450)), ("i359", (15100, -6000), (14600, -5000)), ("i360", (16000, -5800), (15600, -5100))):
    legs(id, (A("05:00"), A("13:30"), p1, 0, "line"), (B("09:30"), B("17:00"), p2, 0, "line"))
# The 82nd astride the Moselle: raids on the 12th; Norroy on the evening of the 13th; Vandières on the 15th, left
# early on the 16th under intense artillery fire. Each half stays in line on its sector, about 2.6 km, and fires for
# the raids from 5 to 7 [their times are not recorded]: in skirmish order 7,400 men would draw 18 km wide.
for id in ("d82w", "d82e"): fire(id, A("05:00"), A("07:00"))
legs("d82w", (B("15:00"), B("19:00"), off(P['norroy'], 0, -300), 0, "line"), (D(15, "10:00"), D(15, "12:30"), off(P['vandieres'], -900, -250), 30, "firing"))
at("d82w", D(15, "13:30"), state="line")
legs("d82w", (D(16, "06:10"), D(16, "08:00"), off(P['norroy'], 0, -300), 180, "line"), moving="retreat")

# ---- the Germans: the forward units on the south face give way; Fuchs orders the retreat to the Michel position at 11
# [the note: his clock is not stated]; the tip drains out north-east through Vigneulles and Saint-Benoît until the gap
# shuts in the night; the reserves hold the Combres heights. Routes and times are inferred.
g = "retreat"
# the 10th Division: the 6th Grenadiers lose 900 to the 168th and the units behind it; III/398th taken almost whole;
# the rest thrown back north of Thiaucourt, the 6th Grenadiers in the evening counter-attacks there.
fire("g10_6", A("05:00"), A("06:00")); lose("g10_6", A("05:30"), A("06:45"), 900)
legs("g10_6", (A("06:00"), A("13:00"), (5000, -600), 30, "line"), moving=g)
legs("g10_6", (A("18:00"), A("19:00"), (5800, -300), 180, "firing"), moving="column"); at("g10_6", A("20:30"), state="line")
legs("g10_6", (B("05:00"), B("09:00"), (5000, 4700), 0, "line"), moving=g)
fire("g398_3", A("05:00"), A("05:35")); legs("g398_3", (A("05:35"), A("05:50"), (-600, -9900), 0, "surrender"), moving=g); hide("g398_3", A("12:00"))
fire("g10_398", A("05:00"), A("05:40")); legs("g10_398", (A("05:40"), A("12:00"), (-1000, -2500), 10, "line"), (A("12:15"), A("18:00"), (-1300, 6000), 0, "line"), moving=g)
fire("g10_47", A("05:00"), A("06:00")); legs("g10_47", (A("06:00"), A("13:00"), (3200, 0), 20, "line"), (A("13:15"), A("18:00"), (3000, 5100), 0, "line"), moving=g)
lose("g10_398", A("05:00"), A("06:00"), 150); lose("g10_47", A("05:00"), A("07:00"), 300)
# the 77th Reserve, virtually annihilated in front of the 2nd and the 5th
for id, p in (("g77a", (8300, 1000)), ("g77b", (11500, -1000))):
    fire(id, A("05:00"), A("06:30")); lose(id, A("05:00"), A("09:00"), 1500); legs(id, (A("06:30"), A("12:00"), p, 180, "line"), moving=g)
# the Metz Group's 255th falls back into the Forêt des Venchères, and on the 13th behind it
for id, p1, p2 in (("g255a", (13700, -4000), (14000, -2500)), ("g255b", (15500, -4500), (15400, -3000))):
    fire(id, A("05:00"), A("06:00")); legs(id, (A("06:00"), A("12:00"), p1, 180, "line"), (B("15:00"), B("18:00"), p2, 180, "line"), moving=g)
lose("g255a", A("05:00"), A("12:00"), 300); lose("g255b", A("05:00"), A("12:00"), 300)
for id in ("g31l", "g84l"): fire(id, A("05:00"), A("06:00"))
legs("g31l", (B("16:00"), B("19:00"), (17700, -2800), 180, "line"), (D(15, "09:30"), D(15, "11:30"), (17500, -800), 180, "line"), moving=g)
# the tip: the 31st, the 5th Landwehr and the 192nd march out by the roads to the base. The 192nd's second half gets
# through Vigneulles at 12.30 and out past Hattonville before the gap shuts; the 66th Landwehr is caught at Vigneulles
# by the 26th Division, and the 5th Landwehr's third regiment at Heudicourt by the French 39th, which blocks that road
TIP_OUT = [P['creue'], P['vigneulles'], P['st_benoit'], (-1500, 6600)]
legs("g31", (A("11:00"), A("17:30"), P['vigneulles'], 40, "column"), moving=g); go("g31", A("17:31"), A("20:30"), [P['st_benoit'], (-1500, 6900)], 0, "line", g)
fire("g5l65", A("06:00"), A("07:00")); go("g5l65", A("11:00"), A("15:00"), [P['heudicourt'], P['vigneulles']], 40, "column", g)
go("g5l65", A("15:01"), A("20:00"), [P['st_benoit'], P['woel'], (-3800, 8300)], 0, "line", g)
fire("g5l66", A("06:00"), A("07:00")); go("g5l66", A("16:00"), A("21:00"), [P['buxerulles'], P['creue']], 30, "line", g)
go("g5l66", B("01:00"), B("02:30"), [off(P['vigneulles'], -200, -500)], 30, "line", g); at("g5l66", B("03:00"), state="surrender"); hide("g5l66", B("12:00"))
fire("g5l3", A("06:00"), A("07:00")); go("g5l3", A("13:00"), A("22:00"), [(-12500, -9500), P['buxerulles'], off(P['heudicourt'], -400, 300)], 40, "line", g)
at("g5l3", B("06:00"), state="surrender"); hide("g5l3", B("12:00"))
fire("g192a", A("06:00"), A("08:00")); go("g192a", A("13:00"), A("23:00"), R_TIP[1:] + TIP_OUT[1:], 0, "line", g)
fire("g192b", A("06:00"), A("08:00")); go("g192b", A("17:00"), B("00:30"), [P['buxerulles'], P['creue'], P['vigneulles']], 20, "line", g)
go("g192b", B("00:31"), B("04:30"), [P['hattonville'], P['woel'], (-3000, 9000)], 0, "line", g)
smoke(P['buxerulles'], A("11:15"), B("02:00"), rate=6, spread=250); smoke(P['creue'], A("18:00"), B("04:00"), rate=6, spread=250)  # supplies burnt [CMH; places inferred]
# the west face: the 13th Landwehr in front of the 26th, the 35th Austro-Hungarian Division in front of the French
for id in ("g13l60", "g13l82", "g13l3"): fire(id, A("08:00"), A("09:30"))
lose("g13l82", A("08:00"), A("12:00"), 600); lose("g13l60", A("08:00"), A("12:00"), 300)
go("g13l60", A("09:30"), A("15:00"), [(-12300, 5600)], 130, "line", g); go("g13l60", A("20:00"), A("23:00"), [P['st_maurice']], 60, "line", g); go("g13l60", B("00:00"), B("03:30"), [(-5400, 9500)], 0, "line", g)
go("g13l82", A("09:30"), A("15:00"), [(-13000, 4300)], 130, "line", g); go("g13l82", A("20:00"), A("23:30"), [off(P['st_maurice'], 400, 300)], 60, "line", g); go("g13l82", B("00:00"), B("03:30"), [(-6500, 10200)], 0, "line", g)
go("g13l3", A("09:30"), A("16:00"), [(-13500, 2500)], 110, "line", g); go("g13l3", A("16:30"), A("23:00"), [(-10000, 3500), off(P['st_maurice'], -300, 500)], 60, "line", g); go("g13l3", B("00:00"), B("03:30"), [(-7200, 10500)], 0, "line", g)
for id in ("g35a", "g35b"): fire(id, A("06:00"), A("07:00")); fire(id, A("13:00"), A("15:00"))
lose("g35a", A("06:00"), A("18:00"), 1650); lose("g35b", A("06:00"), A("18:00"), 1650)
go("g35a", A("16:00"), A("20:00"), [(-15000, -2000), (-12000, 0), (-9000, 2000)], 60, "line", g); go("g35a", A("20:01"), A("23:30"), [P['st_maurice'], (-6000, 9800)], 0, "line", g)
go("g35b", A("15:00"), A("20:30"), [(-14500, 2000), (-10500, 3500), off(P['st_maurice'], 300, -300)], 60, "line", g); go("g35b", A("20:31"), A("23:30"), [(-4800, 9000)], 0, "line", g)
# the 8th Landwehr holds Les Éparges and Combres until the evening of the 13th; the 28th Reserve and 107th come up in
# the night to hold the Combres heights while the tip escapes
for id in ("g8la", "g8lb"): fire(id, A("08:00"), A("09:30"))
go("g8la", B("18:00"), B("22:00"), [(-9500, 12500)], 230, "line", g); go("g8lb", B("18:00"), B("22:00"), [(-13300, 16200)], 230, "line", g)
appear("g28r", A("22:00"), (-5000, 11500), 220, state="column"); go("g28r", A("22:01"), B("02:30"), [(-9800, 7400)], 230, "line", "column")
fire("g28r", B("08:00"), B("10:00")); go("g28r", B("20:00"), B("22:30"), [(-6500, 10500)], 220, "line", g)
appear("g107", B("00:00"), (-7500, 13000), 220, state="column"); go("g107", B("00:01"), B("04:30"), [(-11000, 9000)], 240, "line", "column")
fire("g107", B("08:00"), B("10:00")); go("g107", D(14, "06:00"), D(14, "08:30"), [(-8000, 11800)], 220, "line", g)

# ---- the west face, H-hour 8 a.m. ----
for k, p in enumerate([(-14800, 9100), (-15700, 8400), (-16600, 7700)]):  # the 26th's barrage [drawn 300 m every twelve minutes]
    for n in range(10): smoke(off(p, 250 + 250 * n, -170 - 170 * n), plus(A("08:00"), 12 * n), plus(A("08:00"), 12 * n + 12), rate=10, spread=500)
legs("i104", (A("08:00"), A("12:00"), (-13300, 7500), 125, "firing"), (A("12:15"), A("19:00"), (-11000, 6000), 125, "line"), (A("21:30"), B("03:00"), off(P['thillot'], 0, -300), 110, "line"))
legs("i103", (A("08:00"), A("12:00"), (-14000, 6600), 125, "firing"), (A("12:15"), A("19:00"), (-11800, 4900), 125, "line"), (A("21:30"), B("04:00"), (-6600, 2900), 110, "line"), (B("09:00"), B("10:00"), off(P['billy'], 0, -300), 60, "line"))
legs("i101", (A("08:00"), A("10:15"), (-15600, 6400), 130, "firing"), (A("10:30"), A("19:00"), (-14000, 3500), 130, "line"))
lose("i104", A("08:00"), A("19:00"), 80); lose("i103", A("08:00"), A("19:00"), 80); lose("i101", A("08:00"), A("19:00"), 80)
# the night march: alerted from 8.10, formed in column, the 102nd leading down the Grande Tranchée de Calonne by 9.30;
# into burning Hattonchâtel just after 2, and Vigneulles before 3
C0 = min(CALONNE, key=lambda p: math.dist(p, (-14600, 5600)))
NIGHT_ROAD = CALONNE[CALONNE.index(C0):] + CALONNE_END
legs("i102", (A("08:30"), A("11:00"), (-16200, 6800), 125, "line"), (A("11:15"), A("18:30"), (-15200, 5900), 125, "line"))
go("i102", A("20:10"), A("21:30"), [C0], 130, "column", "column")
go("i102", A("21:31"), B("01:55"), NIGHT_ROAD[1:], 90, "column", "column"); legs("i102", (B("01:56"), B("02:05"), off(P['hattonchatel'], 0, -100), 90, "charge"))
legs("i102", (B("02:15"), B("02:50"), off(P['vigneulles'], 0, 200), 180, "line"), moving="column")
C1 = min(CALONNE, key=lambda p: math.dist(p, (-13800, 4600)))  # the 101st after it, into Hattonchâtel about 9 [NEF]
go("i101", A("23:00"), B("09:00"), CALONNE[CALONNE.index(C1):] + CALONNE_END[:1] + [off(P['hattonchatel'], -350, 150)], 90, "line", "column")
smoke(P['hattonchatel'], B("02:00"), B("08:00"), rate=12, spread=200); smoke(P['vigneulles'], B("02:30"), B("06:00"), rate=12, spread=250)
# the French 15th Colonial on the left: Saint-Remy by 2 [CMH; 11.30 by NEF], then held up
legs("fr15c", (A("08:00"), A("14:00"), off(P['st_remy'], 0, 400), 160, "firing")); at("fr15c", A("15:00"), state="line")
legs("fr15c", (B("08:00"), B("11:00"), (-12200, 9200), 90, "line"), (D(14, "08:00"), D(14, "12:00"), (-10500, 11000), 60, "line"))
legs("b8", (A("08:00"), A("10:00"), (-15300, 13400), 100, "firing")); at("b8", A("11:00"), state="line")
legs("b8", (D(14, "08:00"), D(14, "12:00"), off(P['fresnes'], -400, 0), 90, "line"))
# 13 and 14 September: the 26th to the line of 16 September past Woël and Doncourt [inferred]
legs("i104", (D(14, "07:00"), D(14, "12:00"), (-8000, 10800), 30, "line"), moving="column")
legs("i103", (D(14, "07:00"), D(14, "11:00"), off(P['doncourt'], -300, -300), 30, "line"), moving="column")
legs("i102", (D(14, "07:00"), D(14, "11:00"), off(P['woel'], -700, -900), 30, "line"), moving="column")

# ---- the French at the tip: limited attacks an hour after H; the 39th follows the 1st's left to block the
# Heudicourt–Vigneulles road; the 2nd Dismounted Cavalry from early afternoon; Saint-Mihiel on the morning of the 13th
legs("fr39", (A("06:00"), A("06:45"), (-6400, -11500), 0, "firing")); at("fr39", A("08:00"), state="line")
legs("fr39", (A("13:00"), A("17:00"), (-4800, -8000), 330, "line"), (A("17:15"), B("05:30"), (-6300, -3700), 330, "line"), moving="column")
fire("frdcp", A("06:00"), A("08:00"))  # in line on its sector: skirmish order would draw 8,000 men 20 km wide
legs("frdcp", (A("13:00"), A("18:00"), (-17200, 2300), 90, "line"), (B("06:00"), B("10:00"), (-12500, 800), 90, "line"))
fire("fr26", A("06:00"), A("09:00"))
legs("fr26", (B("07:00"), B("08:30"), off(P['saint_mihiel'], 300, 200), 70, "line"), moving="column")

# ---- the Allied bombers on the roads and the rail yards behind the salient [times inferred, kept short] ----
# The sources read do not name the aircraft types. Each type is inferred for the sound only, as the commonest day bomber of
# that side in September 1918: the Breguet 14 for the American and French day bombing, the DH-9 for the British.
strike("Allied bombers on the Vigneulles roads", (-4500, 900), A("15:00"), A("15:15"), spread=1200, h=60, aircraft="Breguet 14")
strike("Bombers at Chambley's rail yards", P['chambley'], A("11:30"), A("11:45"), spread=700, h=60, aircraft="Breguet 14")
strike("British bombers at Mars-la-Tour", P['mars_la_tour'], B("10:00"), B("10:15"), spread=700, h=80, aircraft="DH-9")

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
# The figures the note gives
assert sum(lost(id, D(13, "12:00")) for id in ("i18", "i16", "i28", "i26")) == 544, "the 1st Division lost 13 officers and 531 men [FD]"
assert lost("i168", D(12, "07:00")) > 200, "the 168th lost more than 200 in the Bois de la Sonnard"
assert lost("g10_6", D(12, "07:00")) == 300 + 600, "300 prisoners to the 168th and 600 more to the units following"
assert lost("g35a", D(13, "00:00")) + lost("g35b", D(13, "00:00")) == 3300, "the 35th Austro-Hungarian Division lost about 3,300 on the 12th"
# The prisoners: the 26th took about 2,400 [NEF], so what surrenders to it at Vigneulles and the 13th Landwehr's losses
# on the 12th stay inside that; the 1st took 1,195 [FD]; the French II Colonial Corps about 4,000 [WP].
assert strength("g5l66", B("03:00")) + lost("g13l60", B("00:00")) + lost("g13l82", B("00:00")) <= 2400, "more than the 26th Division's bag"
assert strength("g398_3", A("05:50")) <= 1195 and strength("g5l3", B("06:00")) <= 4000
assert BASE["t326n"][6] + BASE["t326"][6] == 77 and BASE["t327"][6] + BASE["t327p"][6] + BASE["t304r"][6] == 77, "two battalions of 77 Renaults, 25 of the 327th's in brigade reserve"
assert BASE["tschn"][6] == 12 and BASE["tstch"][6] == 6, "6 Saint-Chamond and 12 Schneider with the 327th"
assert BASE["cav2"][6] == 240, "at most 240 fighting men"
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
    for st in {k["state"] for k in ks if "state" in k} - {"hidden", "column", "rout", "surrender"}:  # sim.js footprint's frontages
        F = (extra.get("guns", 1) * 14 if type == "artillery" else strength0 * 50 if type == "armor" else strength0 * 2.5 if st == "skirmish"
             else strength0 * 1.5 if extra.get("loose") else strength0 / extra.get("ranks", 2) * (1.0 if type == "cavalry" else 0.7))
        assert F <= 3500, (id, st, f"{F:.0f} m wide: wider than any sector in the note")
    units.append(dict(id=id, side=side, name=name, short=short, commander=commander, type=type, strength=strength0, keys=ks, **extra))
for f in features:
    if f.get("type") in ("smoke", "airstrike"): assert on_land(f["at"]), (f.get("name"), f["at"])

# ---- chapters: (time, title, text, camera centre, metres across, playback speed, when) ----
# `when` holds the clock time the sources record, French time, written as the war diaries wrote it.
# Quotation marks only round Carter (CMH); the ABMC guide, the 1st and 26th Division histories and the German division
# histories were read through summaries, so their words are paraphrased.
CHAPTERS = [
    (D(12, "01:00"), "The guns", "Thursday 12 September 1918. The salient has stood since 1914: a V about 25 km deep, its base from Pont-à-Mousson on the Moselle to Haudiomont, its tip at Saint-Mihiel on the Meuse. Pershing's First Army, over half a million Americans and about 110,000 French, attacks both faces at once. Nothing moved along the American line until after dusk on the 11th; then the guns, the Renault tanks and the infantry came up in steady rain. 'At precisely 0100, all of the Allied guns simultaneously opened', about 3,000 of them. Through the night the infantry are led through the wire to the white tape of the line of departure. The Germans had already ordered the salient emptied, and their columns on the roads are caught by the shells. Whether the two attacks can meet and close the salient before the Germans in its tip get out is the question of the day.", (0, -7000), 28000, 300, "1.00 a.m."),
    (D(12, "05:00"), "H-hour on the south face", "Six divisions of IV Corps (Dickman) and I Corps (Liggett) go over at 5, from Xivray to the 82nd's flank west of Pont-à-Mousson, with 'daylight still twenty minutes away', in drizzle and mist. The 75s fire a rolling barrage that moves 100 metres every four minutes. The start trenches are 'older, unoccupied, mud-choked' ones in front of the main line. With the 1st and 42nd Divisions go about 150 Renault light tanks under Patton, with French Schneiders and Saint-Chamonds following in the centre; Rockenbach's report has the tanks starting at 5.30. The 82nd, astride the Moselle, only raids.", (2000, -9500), 9000, 60, "5.00 a.m."),
    (D(12, "06:00"), "The French at the tip", "'An hour after the main attack began, the French launched a number of limited objective attacks.' The French II Colonial Corps holds the tip between the two American attacks: the 39th Division under Montsec, the 380-metre German observation hill, and Loupmont; the 26th in front of Saint-Mihiel; and farther north on the west side the 2nd Dismounted Cavalry Division. In front of them stand the Mihiel Group's 5th Landwehr and 192nd Divisions.", (-13000, -11000), 6000, 60, "6.00 a.m."),
    (D(12, "06:30"), "Bois de la Sonnard", "The 168th Infantry of MacArthur's 84th Brigade is through the Bois de la Sonnard by 6.30 against the German 10th Division, a first-class division, for more than 200 casualties; it takes 300 prisoners and passes 600 more to the units behind. The 1st Division reached its first objective, the south bank of the Rupt de Mad to Richecourt, at 5.30, and the 166th took Lahayville with it. To the east the 5th Division is through the machine guns of the Bois de la Rappe by about 6.15.", (1500, -9600), 7000, 60, "6.30 a.m."),
    (D(12, "08:00"), "The west face", "At 8, three hours after the south face, V Corps (Cameron) attacks. The 26th Division (Edwards), on a front of 'just over three kilometers' from Les Éparges to the woods south-east of Mouilly, goes forward behind a rolling barrage: the 104th on the left, the 103rd, the 101st on the right, the 102nd in close reserve. On its left is the French 15th Colonial Division, and farther north the 4th Division's 8th Brigade. In front of it is the 13th Landwehr Division. On the south face the 89th is through the Bois de Mort-Mare, and the 2nd cleared the Bois du Four at 7.", (-15000, 8200), 9000, 120, "8.00 a.m."),
    (D(12, "10:00"), "Patton walks to Essey", "At 10 Patton hears that the 'bad ground' is holding up the 327th Tank Battalion, which was to follow the 42nd's infantry and then lead it to Essey and Pannes. He walks to Essey and finds MacArthur, 'and the two calmly stood talking about the situation as the battle raged.' At 10.45 balloon observers report troops 'flat on their stomachs in front of the trench at Moulin under heavy machine gun fire' with a 'number of tanks behind them'. The 1st Division has cleared the Quart de Réserve and is at its third objective, the north edge of the Bois de Rat.", (1000, -7200), 6500, 60, "10.00 a.m."),
    (D(12, "11:00"), "Fuchs orders the retreat", "Lt. Gen. Georg Fuchs, of Army Detachment C, had 'eight full divisions and two separate brigades along the forward face of the salient'; estimates of his strength 'ranged between 50,000 and 100,000 men'. At 11, by a clock Carter does not name (German clocks ran an hour ahead), he sees that this is a major offensive and orders the retreat to the Michel position across the base. The tip probably begins to empty now, north-east by the roads through Vigneulles and Saint-Benoît, 'burning the supplies they could not move'. On this map the 31st Division and the 65th Landwehr march out first and the 192nd and the rest of the 5th Landwehr in the afternoon; the order and the times are inferred. The 1st Division's barrage drops in front of its third objective and the advance goes on.", (-8000, -3500), 24000, 120, "11.00 a.m."),
    (D(12, "11:58"), "Thiaucourt", "About noon the 2nd Division is in Thiaucourt, the largest town in the salient after Saint-Mihiel. Essey falls to the 42nd, Viéville-en-Haye to the 5th and Euvezin to the 89th at about the same time. The German 77th Reserve Division in front of the 2nd and 5th has been 'virtually annihilated', and the 10th is thrown back north of Thiaucourt, practically the whole 3rd Battalion of its 398th Regiment taken. At 1 the 2nd is in Jaulny, which it will give up that evening.", (6500, -3500), 9000, 60, "about noon"),
    (D(12, "12:18"), "Nonsard", "At 12.20 the 1st Division is on its day objective, Nonsard and Lamarche. Twenty-five tanks of the 326th helped take Nonsard, 'just before they too ran out of gas'; tanks were held up at the Rupt de Mad's banks and broken bridges, and the Madine's high banks delayed the crossing. By 12.30 IV Corps had 'advanced eight kilometers ... and paused to rest' at the south edge of the Bois de Nonsard and Bois de Thiaucourt.", (-1500, -5500), 6000, 60, "12.20 p.m."),
    (D(12, "13:58"), "Pannes and Beney", "The 42nd has Pannes about 2, and the 1st Battalion 165th, under Lt. Col. William J. Donovan, is on all its objectives by then; the 90th was on its objective at 1.30. Patton got five Renaults moving at Essey. All but one ran out of fuel before Pannes, and tanks pulling sledges brought petrol up. Then the five, line abreast, led the infantry north to Beney, which fell with four field guns and sixteen machine guns. The time is not recorded, and the village was probably not held: the 89th took it before dawn on the 13th.", (2200, -3500), 6500, 120, "2.00 p.m."),
    (D(12, "17:20"), "The cavalry", "The 2nd Cavalry's provisional squadron, Troops D, F and H under Lt. Col. Oliver P. M. Hazard, 'at most 240 fighting men', was ordered to Nonsard at 1.35 and got there about 4. At 5.20 it passes through the infantry, Capt. Ernest N. Harmon's Troop F leading, and rides nearly 2 km before it enters the woods. It is ambushed, falls back 300 metres, dismounts and withdraws behind the 1st. At 5.45 the 1st Division's infantry goes forward again, past burning huts in the Bois de Nonsard.", (-2200, -4200), 4500, 60, "5.20 p.m."),
    (D(12, "19:30"), "Straight through to Vigneulles", "In midafternoon Pershing learned the 26th was short of its objective and urged it on. Its 52nd Brigade reached its first objective, the road from Longeau Farm to Dompierre-aux-Bois 6 km from the start, about 7; the French 15th Colonial had taken Saint-Remy, by 2 in Carter's account, and was held up there. At 7.30 corps telephoned: go straight through to Vigneulles, and 'try to beat the 1st Division in the race and clean up'. The sun set at 6.59.", (-11000, 4500), 13000, 120, "7.30 p.m."),
    (D(12, "21:30"), "The Grande Tranchée de Calonne", "From 8.10 the brigade was alerted and formed in column, and by 9.30 its advance troops are on the Grande Tranchée de Calonne, the straight forest road south-east to Hattonchâtel, with the 102nd Infantry leading. The night is dark and wet; the moon, near first quarter, is behind the cloud and sets about midnight. The 102nd has about 10 km to go. The 52nd Brigade pushes on beside it past La Chanot Bois, and the Germans fall back to Saint-Maurice.", (-11500, 4000), 8000, 120, "9.30 p.m."),
    (D(12, "21:57"), "Astride the road", "From the south, the 1st Division went on at 5.45 through the Bois de Nonsard and the Bois de Vigneulles, taking the German light-railway road at 7.45. By 10 a company of the 28th Infantry is astride the Vigneulles–Saint-Benoît road, the 26th and 16th Infantry on its flanks, across a road out of the tip. A brigade of the 3rd Division is hurried to the 1st's left in the night.", (-2500, -500), 7000, 300, "10.00 p.m."),
    (D(13, "02:00"), "Hattonchâtel", "Friday 13 September, 'around 0200'. The head of the 102nd storms into Hattonchâtel, on the edge of the escarpment, which the enemy has set on fire, and takes a loaded truck train. Vigneulles lies 'a kilometer to the south and a hundred meters below', and before 3 the regiment marches into the blazing village and sends patrols south toward Creuë and Heudicourt. Some of the Germans still coming up the road from the tip are cut off.", (-6000, 1300), 4000, 120, "2.00 a.m."),
    (D(13, "07:13"), "The salient closed", "The 1st Division moved again at 3.15 and entered Hattonville at 6.20. At 7.15, in the 1st Division's history, the 28th Infantry's scout platoon meets the 26th Division at Hattonchâtel. The ABMC guide has the meeting at dawn and the 26th's history later in the morning at Heudicourt; patrols met in more than one place. About 9 Bamford had a report from his scouts; at 9.30 the 1st Division and IV Corps headquarters received the message 'Objective reached, held by 26th Division', its sender not named. The 101st occupies Hattonchâtel about 9. The 26th took about 2,400 prisoners; the 1st, 5 officers and 1,190 men, 30 guns and 50 machine guns.", (-5600, 1500), 5000, 120, "7.15 a.m."),
    (D(13, "15:00"), "Counter-attacks", "In the afternoon two fresh German divisions counter-attack the 5th Division; small parties get into the Bois Gérard, and by midnight the line is not much changed. The 2nd beats off two strong counter-attacks near Thiaucourt and the 89th watches the 2nd's advance cut 'to ribbons'; artillery stops the 42nd and 89th. Practically every objective is gained by evening, and the 82nd is in Norroy. Saint-Mihiel fell to the French 26th Division this morning (Wikipedia has the French entering on the 15th). The 107th and 28th Reserve Divisions hold the Combres heights 'long enough to allow most of the defenders around St. Mihiel to escape'.", (8500, -1500), 10000, 300, None),
    (D(14, "10:00"), "The sky clears", "Saturday. On the 12th and 13th 'low clouds, heavy rain, and high winds' kept most of the 1,481 Allied aircraft on the ground. Today the weather clears and they are up 'in large numbers', flying the first photographic reconnaissance. The bomb bursts this map drew on the 12th and 13th, round the Vigneulles roads, at the Chambley rail yards and at Mars-la-Tour, stand for that bombing; their times are not recorded, and the aircraft are not drawn. In all the Americans lost 53 planes, and the Allies shot down 12 balloons and over 60 aircraft. Woël is taken and the line is dug in; another counter-attack on the 5th is beaten off.", (-3000, 6500), 18000, 600, None),
    (D(15, "12:00"), "Vandières", "Sunday. The 82nd Division takes Vandières on the Moselle, and several counter-attacks are broken up in front of the 2nd. Pershing begins moving divisions north.", (17500, -3000), 6000, 300, None),
    (D(16, "06:00"), "The new line", "Carter puts the American loss at about 7,000, and the German at about 2,300 killed or wounded, about 16,000 captured and about 450 guns. Early on the 16th the 82nd gives Vandières up under heavy artillery fire, and the 78th Division relieves the 2nd. The new line runs 'from Vandières in the I Corps sector through Jaulny, Doncourt-aux-Templiers, and Fresnes-en-Woëvre to Haudiomont', 42 km against the Michel position. The salient that had stood since 1914 is gone, and Pershing's divisions are already moving north.", (0, 2000), 42000, 300, None),
]
# Each chapter as the narrator speaks it (docs/specs/narration.md, Period scripts): the same facts in the prose of a
# 1918 staff communiqué, numbers written as they are said. "The enemy" in the text becomes "the Germans".
# Chapters whose line waits for the line before to end, so it is not cut off (docs/specs/narration.md, The line and
# its chapter). Their title and caption wait with it; the map does not.
JOINED = set()
# Chapters whose script is cut to fit its time on screen: it may leave facts out, never add one.
BRIEF = {'Fuchs orders the retreat'}

NARRATION = {
    "The guns": "At one o'clock on the morning of the twelfth of September, nineteen eighteen, about three thousand Allied guns opened together upon the Saint-Mihiel salient. It had stood since nineteen fourteen: a V some twenty-five kilometres deep, its tip upon the Meuse. Pershing's First Army was to attack both faces at once and meet at the base. But the Germans had already ordered the salient emptied, and their columns were on the roads.",
    "H-hour on the south face": "At five o'clock, with daylight still twenty minutes away, six divisions went over the south face in drizzle and mist. The start trenches were old ones, unoccupied and choked with mud. The seventy-fives laid down a rolling barrage that moved a hundred metres every four minutes, and the infantry followed it. With the First and Forty-second Divisions went about a hundred and fifty Renault light tanks under Patton.",
    "The French at the tip": "An hour later the French Second Colonial Corps began limited attacks at the tip, its Thirty-ninth Division under Montsec, the German observation hill, three hundred and eighty metres high. The French pressed the tip; the Americans were to close in behind it.",
    "Bois de la Sonnard": "In the Bois de la Sonnard the going was hard. MacArthur's Hundred and Sixty-eighth Infantry met the German Tenth Division, a first-class division, and was through the wood by half past six, at a cost of more than two hundred casualties. Elsewhere it went faster. The First Division stood on the Rupt de Mad, its first objective, half an hour after going over; and the Fifth was through the machine guns of the Bois de la Rappe by a quarter past six.",
    "The west face": "At eight o'clock, three hours after the south face, the second attack went in on the west face. The Twenty-sixth Division, under Edwards, went forward from Les Éparges behind a rolling barrage, the French Fifteenth Colonial on its left, against the Thirteenth Landwehr Division. It had three hours less of daylight than the attack from the south.",
    "Patton walks to Essey": "At ten o'clock Patton heard that bad ground was holding up the tanks with the Forty-second Division. He walked forward to Essey and found MacArthur, 'and the two calmly stood talking about the situation as the battle raged.' At a quarter to eleven, balloon observers reported infantry 'flat on their stomachs' under heavy machine-gun fire, with tanks behind them. To the west, the First Division had cleared the Quart de Réserve and stood on its third objective.",
    "Fuchs orders the retreat": "At eleven, Lieutenant General Georg Fuchs saw that this was a major offensive, and ordered the retreat to the Michel position, across the base. The tip began to empty north-east, by the roads through Vigneulles and Saint-Benoît, burning the supplies it could not move. From that hour the attack was a race for those roads.",
    "Thiaucourt": "About noon the Second Division was in Thiaucourt, the largest town in the salient after Saint-Mihiel. The German Seventy-seventh Reserve Division in front of it had been virtually annihilated.",
    "Nonsard": "At twenty past twelve the First Division was on its day objective, Nonsard and Lamarche. Twenty-five tanks of the Three Hundred and Twenty-sixth had helped take Nonsard, just before they too ran out of gas. The rest were held up at the banks and broken bridges of the Rupt de Mad. By half past twelve the Fourth Corps had advanced eight kilometres, and paused to rest.",
    "Pannes and Beney": "The Forty-second had Pannes about two o'clock. Patton got five Renaults moving at Essey; all but one ran out of fuel before Pannes, and tanks pulling sledges brought petrol up to them. Then the five, line abreast, led the infantry north to Beney, which fell with four field guns and sixteen machine guns.",
    "The cavalry": "At twenty past five the Second Cavalry's squadron, at most two hundred and forty fighting men, passed through the infantry, Captain Ernest Harmon's troop leading. It rode nearly two kilometres before it entered the woods. There it was ambushed, fell back, dismounted and withdrew behind the infantry. At a quarter to six the First Division went forward again on foot, past burning huts in the Bois de Nonsard.",
    "Straight through to Vigneulles": "On the west face the Twenty-sixth was behind. In mid-afternoon Pershing learned it was short of its objective, and urged it on. About seven its Fifty-second Brigade reached its first objective, six kilometres from the start; the sun had set at six fifty-nine. At half past seven corps telephoned: go straight through to Vigneulles, and 'try to beat the First Division in the race and clean up'.",
    "The Grande Tranchée de Calonne": "By half past nine the Hundred and Second Infantry was on the Grande Tranchée de Calonne, the straight forest road to Hattonchâtel. The night was dark and wet; the moon was behind the cloud.",
    "Astride the road": "From the south, the First Division had pushed on through the woods since a quarter to six. By ten o'clock a company of the Twenty-eighth Infantry lay astride the road from Vigneulles to Saint-Benoît: one of the roads out of the tip was shut.",
    "Hattonchâtel": "Around two in the morning of Friday the thirteenth, the head of the Hundred and Second stormed into Hattonchâtel, on the edge of the escarpment. The Germans had set it on fire. A kilometre to the south and a hundred metres below lay Vigneulles; before three o'clock the regiment marched into the blazing village. Germans still coming up the road from the tip were cut off.",
    "The salient closed": "At a quarter past seven, by the First Division's history, the Twenty-eighth Infantry's scout platoon met the Twenty-sixth Division at Hattonchâtel. The two attacks had met. At half past nine the message reached headquarters: 'Objective reached, held by Twenty-sixth Division.' The salient was closed.",
    "Counter-attacks": "It had closed on less than it might. The tip had been emptying since Fuchs's order the morning before, and the Hundred and Seventh and Twenty-eighth Reserve Divisions held the Combres heights 'long enough to allow most of the defenders around Saint-Mihiel to escape'. That afternoon two fresh German divisions counter-attacked the Fifth Division; by midnight the line was not much changed. By evening practically every objective had been gained.",
    "The sky clears": "Saturday the weather cleared. For two days low clouds, heavy rain and high winds had kept most of the fourteen hundred and eighty-one Allied aircraft on the ground; now they were up in large numbers. Woël was taken, and the line dug in.",
    "Vandières": "Sunday the Eighty-second Division took Vandières on the Moselle, and several counter-attacks were broken up in front of the Second. Pershing began moving divisions north.",
    "The new line": "Early on the sixteenth the Eighty-second gave Vandières up under heavy artillery fire. The new line ran forty-two kilometres, from Vandières to Haudiomont, against the Michel position. About sixteen thousand Germans had been captured, and about four hundred and fifty guns. The salient that had stood since nineteen fourteen was gone.",
}
assert set(NARRATION) == {c[1] for c in CHAPTERS}, "every chapter has a narration script, and no script lacks a chapter"
assert JOINED <= set(NARRATION) and BRIEF <= set(NARRATION), "a joined or brief title that is not a chapter"
# Cues (ADR-0038): words of a chapter's line tied to the moment of the action they name, a sound, or both, in the order
# they are spoken. `at` is the words, and the cue's moment is the first of them. `t` is the time of the action, a key of
# `unit` above: while the line is read, the clock follows the voice to it. `sound` says what is heard, and `take` is the
# library take that stands in for it until Dave auditions it. The first chapter's line is read while the clock waits at
# the battle's start, so its guns have a sound and no time.
# Moved to the narrator's order, all reconstructed (see sources, "Placed by inference"): the 167th under fire at 10.45;
# Patton's five from Essey at 2.03 to Beney at 2.52; the cavalry's ambush, 5.31 to 5.45; the supplies burning at
# Buxerulles from 11.15; the counter-attack on the 5th at 4.15 on the 13th; the 2nd's on the 15th at 12.50; the 82nd out of
# Vandières at 6.10 on the 16th. Five chapters start two or three minutes before the recorded hour they tell.
def cue(at_, t=None, unit=None, state=None, sound=None, take=None):
    c = dict(at=at_, t=fmt(sec(t)) if t else None, unit=unit, state=state, sound=sound,
             take=(take if "/" in take else f"great-war/{take}.m4a") if take else None)
    return {k: v for k, v in c.items() if v is not None}
CUES = {
    "The guns": [cue("guns opened together", sound="about three thousand guns opening together", take="gun-3")],
    "H-hour on the south face": [cue("went over", A("05:01"), "i26", "line"),
                                 cue("seventy-fives laid down", A("05:03"), "a1", "firing", sound="French seventy-fives firing a rolling barrage", take="gun-2"),
                                 cue("infantry followed", A("05:10"), "i16", "line"), cue("light tanks under Patton", A("05:30"), "t326n", "line")],
    "The French at the tip": [cue("began limited attacks", A("06:01"), "fr26", "firing"), cue("Thirty-ninth Division under Montsec", A("06:05"), "fr39", "line")],
    "Bois de la Sonnard": [cue("was through the wood", A("06:45"), "i168", "line"),
                           cue("machine guns", sound="German machine guns in a wood", take="mg-1")],
    "The west face": [cue("second attack went in", A("08:01"), "i104", "line"),
                      cue("behind a rolling barrage", A("08:05"), "i101", "line", sound="a rolling barrage of field guns", take="gun-4")],
    "Patton walks to Essey": [cue("heavy machine-gun fire", A("10:45"), "i167", "firing", sound="heavy German machine-gun fire", take="mg-2")],
    "Fuchs orders the retreat": [cue("ordered the retreat", A("11:01"), "g31", "retreat"), cue("began to empty", A("11:05"), "g5l65", "retreat"),
                                 cue("burning the supplies", A("11:15"), "g31", "retreat")],
    "Thiaucourt": [cue("in Thiaucourt", A("12:00"), "i23", "line")],
    "Nonsard": [cue("on its day objective", A("12:20"), "i18", "line")],
    "Pannes and Beney": [cue("had Pannes", A("14:00"), "i167", "line"), cue("moving at Essey", A("14:03"), "t327p", "line"),
                         cue("ran out of fuel", A("14:14"), "t327p", "line"), cue("Then the five", A("14:18"), "t327p", "line"),
                         cue("fell", A("14:52"), "t327p", "firing")],
    "The cavalry": [cue("passed through the infantry", A("17:24"), "cav2", "column", sound="a squadron of horse at a trot", take="common/hooves-4.m4a"),
                    cue("ambushed", A("17:32"), "cav2", "firing", sound="fire from the woods", take="volley-12"),
                    cue("dismounted", A("17:35"), "cav2", "skirmish"), cue("went forward again", A("17:45"), "i18", "line")],
    "Straight through to Vigneulles": [cue("go straight through", A("20:10"), "i102", "column")],
    "The Grande Tranchée de Calonne": [cue("was on the Grande Tranchée", A("21:33"), "i102", "column")],
    "Astride the road": [cue("lay astride", A("22:00"), "i28", "line")],
    "Hattonchâtel": [cue("stormed into Hattonchâtel", B("02:05"), "i102", "charge"), cue("marched into", B("02:50"), "i102", "line"),
                     cue("were cut off", B("03:00"), "g5l66", "surrender")],
    "The salient closed": [cue("met the Twenty-sixth", B("07:15"), "i28s", "line")],
    "Counter-attacks": [cue("counter-attacked the Fifth", B("16:15"), "gfresh", "firing", sound="a German counter-attack, rifles and machine guns", take="mg-6")],
    "The sky clears": [cue("up in large numbers", sound="Allied aircraft overhead in numbers", take="air-1"),
                       cue("Woël was taken", D(14, "11:00"), "i102", "line"), cue("the line dug in", D(14, "12:00"), "i104", "line")],
    "Vandières": [cue("took Vandières", D(15, "12:30"), "d82w", "firing"),
                  cue("several counter-attacks", D(15, "12:55"), "m5", "firing", sound="rifle and machine-gun fire breaking up a counter-attack", take="volley-15")],
    "The new line": [cue("gave Vandières up", D(16, "06:10"), "d82w", "retreat"),
                     cue("heavy artillery fire", sound="heavy German artillery fire on Vandières", take="heavy-2")],
}
assert set(CUES) <= set(NARRATION), set(CUES) - set(NARRATION)
# ==== CHAPTER CHECKS ====
events = [dict(t=t, title=a, text=b, narration=NARRATION[a], **({"joined": True} if a in JOINED else {}), **({"brief": True} if a in BRIEF else {}),
               at=list(at_), view=v, speed=s, **({"when": w} if w else {}), **({"cues": CUES[a]} if a in CUES else {})) for t, a, b, at_, v, s, w in CHAPTERS]
for e in events:  # without `when` the card speaks the nearest hour (app.js chapterWhen), so it must be near the frame's clock
    s = sec(e["t"]) % 86400; hh = [n % 12 or 12 for n in (int(s // 3600), int(s // 3600) + 1)]; num = re.search(r"\d+", e.get("when", ""))
    assert not num or int(num[0]) in hh, (e["t"], e["when"], "the card's hour is not the frame's")
    assert "when" in e or abs(s - math.floor(s / 3600 + 0.5) * 3600) <= 15 * 60, (e["t"], e["title"], "give it a when")
    assert e["speed"] in (1, 2, 5, 10, 20, 30, 60, 120, 300, 600, 1800, 3600, 7200), (e["title"], e["speed"], "not a speed the menu offers (sim.js SPEEDS)")
    assert on_map(e["at"], 500 if e["view"] < 2 * HALF_EXTENT else -1), (e["title"], e["at"])
assert [sec(e["t"]) for e in events] == sorted(sec(e["t"]) for e in events)

OUTCOME = {"result": "American and French victory: the salient closed on the morning of the 13th and the line dug in from Vandières to Haudiomont by the 16th", "losses": [
    ["american", "About 7,000 (Carter); the ABMC guide gives fewer than 9,000. The 1st Division lost 13 officers and 531 men, the 168th Infantry more than 200 in the Bois de la Sonnard. In the air, 53 planes and 95 men, 36 of them killed."],
    ["french", "Not found. The II Colonial Corps took about 4,000 prisoners (Wikipedia)."],
    ["german", "About 2,300 killed or wounded, about 16,000 captured and about 450 guns (Carter); the ABMC guide has more than 15,000 prisoners. The Austro-Hungarian 35th Division lost about 3,300 on the 12th. The 1st Division took 5 officers and 1,190 men, the 26th about 2,400."]],
    "note": "Clock times are French time, GMT+1, as the American sources wrote them; German clocks ran an hour ahead until the 16th. Where the sources differ on the meeting at Hattonchâtel, the 1st Division's 7.15 is used."}
SOURCES = [
    "Donald A. Carter, <i>St. Mihiel, 12–16 September 1918</i>, The U.S. Army Campaigns of World War I, CMH Pub 77-7 (Center of Military History, 2018), read in full: the plan, the order of battle, the clock and every quotation in the story. Its maps were read only for their labels.",
    "American Battle Monuments Commission, <i>American Armies and Battlefields in Europe</i> (1938), chapter III; Society of the First Division, <i>History of the First Division during the World War</i> (1922), chapter VIII; Emerson G. Taylor, <i>New England in France</i> (1920), chapter XV, the 26th Division; G-2 GHQ AEF, <i>Histories of Two Hundred and Fifty-one Divisions of the German Army</i> (1920). These four were read through summaries, so the story paraphrases them and quotes none of them: the 1st and 26th Divisions' clock times, the 2nd, 5th, 82nd, 89th and 90th Divisions' days, and the German divisions.",
    "Wikipedia, 'Battle of Saint-Mihiel' and 'Schlacht von St. Mihiel' (read 26 November 2026): variant strengths and losses, Rockenbach's 5.30 for the tanks, the German order of battle after the Reichsarchiv.",
    "Places and ground: OpenStreetMap contributors (ODbL) for the villages, the woods, the Meuse, the Moselle, the Rupt de Mad, the Madine and the Trey, and the line of the Grande Tranchée de Calonne; the Quart de Réserve, the Bois de la Sonnard and the Bois Gérard from OpenStreetMap's place names. Roads other than the Calonne are drawn straight between the villages they join. Sunrise 6.08 and sunset 6.56 for the 13th from the NOAA formulae, French time.",
    "Wikipedia, <a href='https://en.wikipedia.org/wiki/Ranulf_Compton' target='_blank'>Ranulf Compton</a>: commander of the 327th Tank Battalion (Carter prints 'Ronulf').",
    "Terrain: " + T["source"] + ", 30 m, sampled to 50 m. A surface model: woods stand 20 to 30 m above the fields. Lac de Madine, a reservoir of the 1960s, shows as a flat sheet and is not drawn as water.",
    "Placed by inference, not from the sources: the aircraft types the record does not name, set for the sound only; the front lines of the 12th (to about 500 m), the Michel position and the line of the 16th (to about 1 km); every regiment's strength (about 3,700, from a 28,000-man division) and the German divisions' (4,000 to 5,000 infantry, Landwehr 3,500), the German units placed only by the order of their groups (to about 3 km); the order of regiments within the 2nd, 5th, 89th and 90th Divisions, and their numbers, which are standard organisation; every route between recorded places; where the 326th's other tanks stopped; the German withdrawal from the tip, which units escaped and which were caught; the counter-attacks' German units; the times of the air strikes and the rain wash; the 82nd's raids, drawn as firing from 5 to 7; the 78th's strength, four regiments of 3,700; the 1st Division artillery's men, drawn as 1,500, about nine to a gun, since the sources give only its guns; how the losses fall among units: the 1st Division's 544 among its regiments, the 168th's more than 200 drawn as 210, the 2nd, 5th and 26th Divisions' regiments, the 77th Reserve's 3,000, the 255th's, the 10th Division's 47th and 398th, the 13th Landwehr's 900 and the Austro-Hungarian 35th's 3,300 between its halves. The tanks are drawn only on the 12th: the sources read do not follow them further. Only the 1st Division's guns are drawn; the other artilleries and the German guns are left out, since no source read gives their numbers. The French 1st Assault Artillery Brigade's other tanks, never placed in the sources, are left out.",
]
# rain all night on the 11th and drizzle and mist at H-hour; low cloud, rain and wind on the 12th and 13th; clearing on
# the 14th [the wash itself inferred]
TINTS = [dict(color="rgba(150,156,164,0.30)", **{"from": START, "until": D(13, "06:00")}),
         dict(color="rgba(150,156,164,0.18)", **{"from": D(13, "06:00"), "until": D(13, "20:00")})]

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
battle["sound"] = {"kit": {"american": "us", "french": "fr", "german": "de"}}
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
