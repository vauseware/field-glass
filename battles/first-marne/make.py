# Builds battles/first-marne/battle.json. Run from the repo root: python3 battles/first-marne/make.py
# Local metres from 49.0700N 2.9300E (x east, y north), about 1 km west of Vincy-Manoeuvre. The 34 km square holds the
# Battle of the Ourcq, the westernmost fight of the First Marne: Meaux and the Marne from Trilport to La Ferte-sous-
# Jouarre along the south edge, the Multien plateau between the Paris road (Le Plessis-Belleville, Nanteuil) and the
# Ourcq (Lizy to La Ferte-Milon), the Monthyon and Penchard hills where it began, and the Bois du Roi and Baron in the
# north, where Quast and Lepel came in on the 9th. Every fact is from the research note on issue #176. Its village
# anchors are OpenStreetMap place nodes, kept here in latitude and longitude and converted once. The rivers and the
# woods are OpenStreetMap's (osm.json, from fetch_osm.py; ODbL). Units are divisions and brigades; every strength and
# every starting place is the note's inference, and the German divisions are placed by their groups, to about 2 km.
# Clock times are French time (GMT); German clocks ran an hour ahead, and Kluck's times are converted.
import json, math, re, datetime as dt
HERE = "battles/first-marne/"
LAT0, LON0 = 49.07, 2.93
KX, KY = 111320 * math.cos(math.radians(LAT0)), 111320  # tools/fetch_terrain.py's metres per degree
def M(lat, lon): return (round((lon - LON0) * KX), round((lat - LAT0) * KY))
HALF_EXTENT = 17000
WATER = 30  # below the DEM's lowest cell (35 m): the Marne and the Ourcq are drawn as lines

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

# ---- OpenStreetMap (ODbL): the four rivers the note names, and the woods as 100 m cells ----
O = json.load(open(HERE + "osm.json"))
WATERS = {"La Marne": "the Marne", "L'Ourcq": "the Ourcq", "L'Ourcq Canalisée": "the Ourcq", "Ourcq": "the Ourcq",
          "La Thérouanne": "the Thérouanne", "La Gergogne": "the Gergogne"}
RIVERS = [(WATERS[r["name"]], [tuple(p) for p in r["pts"]]) for r in O["rivers"] if r["name"] in WATERS and r["kind"] != "canal"]
def band(line, w):  # a river as a strip `w` metres either side of its line
    def side(s):
        out = []
        for i, p in enumerate(line):
            a, b = line[max(i - 1, 0)], line[min(i + 1, len(line) - 1)]; L = math.dist(a, b) or 1
            out.append((round(p[0] - s * w * (b[1] - a[1]) / L), round(p[1] + s * w * (b[0] - a[0]) / L)))
        return out
    return [list(p) for p in side(1) + side(-1)[::-1]]
MARNE = [pts for nm, pts in RIVERS if nm == "the Marne"]
WET = [band(l, 45) for l in MARNE]  # the Marne is 80 to 100 m wide here [the note draws it widest]
def seg_near(a, b, p):
    dx, dy = b[0] - a[0], b[1] - a[1]; L2 = dx * dx + dy * dy or 1
    f = max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L2)); return (a[0] + f * dx, a[1] + f * dy)
def dist_to(lines, p): return min(math.dist(p, seg_near(a, b, p)) for l in lines for a, b in zip(l, l[1:]))
def on_land(p): return on_map(p) and z(*p) is not None and z(*p) > WATER and dist_to(MARNE, p) > 80

# ---- places (WGS84), from the note's anchor table: OpenStreetMap place nodes ----
PLACES = {
    'meaux': (48.9583, 2.8774), 'chauconin': (48.9735, 2.8380), 'penchard': (48.9868, 2.8618), 'monthyon': (49.0074, 2.8268),
    'st_soupplets': (49.0384, 2.8062), 'iverny': (48.9997, 2.7879), 'villeroy': (48.9842, 2.7798), 'barcy': (49.0177, 2.8811),
    'chambry': (48.9986, 2.8938), 'varreddes': (49.0040, 2.9269), 'etrepilly': (49.0356, 2.9317), 'trocy': (49.0416, 2.9627),
    'gue': (49.0211, 2.9640), 'douy': (49.0671, 2.8820), 'marcilly': (49.0363, 2.8775), 'gesvres': (49.0438, 2.8507),
    'forfry': (49.0577, 2.8480), 'oissery': (49.0707, 2.8172), 'bregy': (49.0821, 2.8653), 'ognes': (49.1004, 2.8277),
    'fosse': (49.0857, 2.9050), 'nogeon': (49.0924, 2.9291), 'puisieux': (49.0656, 2.9170), 'vincy': (49.0794, 2.9629),
    'bouillancy': (49.1123, 2.9191), 'bas_bouillancy': (49.1149, 2.9307), 'acy': (49.1022, 2.9538), 'etavigny': (49.1193, 2.9804),
    'antilly': (49.1520, 2.9838), 'betz': (49.1555, 2.9553), 'thury': (49.1575, 3.0243), 'cuvergnon': (49.1741, 2.9899),
    'villers_potees': (49.1807, 2.9984), 'varinfroy': (49.0994, 3.0446), 'macquelines': (49.1660, 2.9259),
    'vsg': (49.1427, 2.9064), 'boissy': (49.1635, 2.8750), 'levignen': (49.1976, 2.9151), 'bois_du_roi': (49.1897, 2.8822),
    'bargny': (49.1771, 2.9558), 'nanteuil': (49.1412, 2.8089), 'silly': (49.1057, 2.7885), 'plessis_b': (49.0973, 2.7573),
    'chevreville': (49.1100, 2.8510), 'baron': (49.1735, 2.7316), 'lizy': (49.0273, 3.0218), 'congis': (49.0065, 2.9742),
    'isles': (48.9988, 3.0032), 'germigny': (48.9923, 2.9457), 'trilport': (48.9586, 2.9471), 'cocherel': (49.0213, 3.1035),
    'may': (49.0713, 3.0235), 'crouy': (49.0906, 3.0754), 'mareuil': (49.1363, 3.0790), 'ferte_milon': (49.1777, 3.1248),
    'vendrest': (49.0463, 3.0924), 'ferte_j': (48.9502, 3.1297), 'jouarre': (48.9271, 3.1302), 'signy': (48.9276, 3.0679),
    'chamigny': (48.9737, 3.1516),
    'montge': (49.0284, 2.7483), 'charny': (48.9716, 2.7609), 'plessis_e': (49.0081, 2.7838), 'cuisy': (49.0203, 2.7725),
    'ormoy': (49.1969, 2.8440), 'rosieres': (49.1883, 2.7792), 'peroy': (49.1623, 2.8476),
    'rosoy': (49.0962, 2.9912), 'rouvres': (49.1103, 3.0249), 'plessis_placy': (49.0557, 2.9896),
}
P = {k: M(*v) for k, v in PLACES.items()}
def off(p, dx, dy): return (round(p[0] + dx), round(p[1] + dy))

# ---- fields: the open ground between the woods, in farm-sized parcels that take their own furrows (after the Somme) ----
CELL = O["cell"]; NC = 2 * HALF_EXTENT // CELL
WOODED = {(i, j) for j, row in enumerate(O["woods"]) for a, b in row for i in range(a, b)}  # j counts rows from the south
def hashf(i, j, s=0): return ((i * 73856093 ^ j * 19349663 ^ s * 83492791) & 0xffff) / 0xffff
PARCEL = 2500
NP = HALF_EXTENT // PARCEL + 1
SEEDS = {(i, j): (i * PARCEL + (hashf(i, j, 1) - 0.5) * PARCEL * 0.8, j * PARCEL + (hashf(i, j, 2) - 0.5) * PARCEL * 0.8) for i in range(-NP, NP + 1) for j in range(-NP, NP + 1)}
def parcel(x, y):
    i0, j0 = round(x / PARCEL), round(y / PARCEL)
    return min(((i, j) for i in range(i0 - 1, i0 + 2) for j in range(j0 - 1, j0 + 2) if (i, j) in SEEDS), key=lambda k: math.hypot(SEEDS[k][0] - x, SEEDS[k][1] - y))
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

# ---- the clock: 5 to 10 September 1914, French time (GMT) ----
UTC = dt.timezone.utc
T0 = dt.datetime(1914, 9, 5, tzinfo=UTC)
def D(day, hm): return f"1914-09-{day:02d} {hm}"
def G(day, hm):  # a German clock time, an hour ahead, as French time
    return fmt(sec(D(day, hm)) - 3600)
def sec(t): return (dt.datetime.strptime(t, "%Y-%m-%d %H:%M:%S" if t.count(":") == 2 else "%Y-%m-%d %H:%M").replace(tzinfo=UTC) - T0).total_seconds()
def fmt(s): s = round(s); return (T0 + dt.timedelta(seconds=s)).strftime("%Y-%m-%d %H:%M" + (":%S" if s % 60 else ""))
def plus(t, mins): return fmt(sec(t) + mins * 60)
START, END = D(5, "08:00"), D(10, "08:00")

# ---- features ----
def label(name, p, dy=0, dx=0, **kw): return dict(name=name, at=[round(p[0] + dx), round(p[1] + dy)], **kw)
def rd(pts, name=""): return dict(type="road", name=name, pts=[list(map(round, p)) for p in pts])
EDGE_W_PARIS = (-HALF_EXTENT + 1, 2600)  # the Paris road where it comes in from Dammartin
EDGE_N_SOISSONS = (1400, HALF_EXTENT - 1)  # and where it leaves toward Villers-Cotterets
R_PARIS = [EDGE_W_PARIS, P['plessis_b'], P['silly'], P['nanteuil'], P['levignen'], EDGE_N_SOISSONS]  # the taxis' road
R_MONTHYON = [P['meaux'], P['penchard'], P['monthyon'], P['st_soupplets']]
R_LIZY = [P['meaux'], P['varreddes'], P['congis'], P['lizy']]
R_BETZ = [P['nanteuil'], P['vsg'], P['betz']]
R_OURCQ = [P['lizy'], P['may'], P['crouy'], P['mareuil'], P['ferte_milon']]
R_FERTE = [P['ferte_j'], P['cocherel'], P['lizy']]
features = [dict(type="water", poly=w) for w in WET]
features += [dict(type="creek", name=nm, pts=[list(p) for p in pts]) for nm, pts in RIVERS]
features += [rd(R_PARIS, "Paris–Soissons road"), rd(R_MONTHYON), rd(R_LIZY), rd(R_BETZ), rd(R_OURCQ), rd(R_FERTE)]
VILLAGES = [("Meaux", 'meaux', 0, -450), ("Chauconin-Neufmontiers", 'chauconin', 0, -300), ("Penchard", 'penchard', 900, -300),
            ("Monthyon", 'monthyon', -1100, -320), ("Saint-Soupplets", 'st_soupplets', 0, 300), ("Iverny", 'iverny', -900, -300),
            ("Villeroy", 'villeroy', 0, -300), ("Barcy", 'barcy', 800, 400), ("Chambry", 'chambry', 0, -300), ("Varreddes", 'varreddes', 0, -300),
            ("Étrépilly", 'etrepilly', 800, -250), ("Trocy", 'trocy', 0, 300), ("Gué-à-Tresmes", 'gue', 0, -300), ("Douy-la-Ramée", 'douy', 0, 300),
            ("Marcilly", 'marcilly', 0, -300), ("Gesvres", 'gesvres', 0, -300), ("Forfry", 'forfry', 0, 300), ("Oissery", 'oissery', 0, -300),
            ("Brégy", 'bregy', 900, 300), ("Ognes", 'ognes', 0, 300), ("Fosse-Martin", 'fosse', 0, -300), ("Nogeon", 'nogeon', 0, 300),
            ("Puisieux", 'puisieux', 0, -300), ("Vincy-Manœuvre", 'vincy', 0, 300), ("Bouillancy", 'bouillancy', 0, -320),
            ("Acy-en-Multien", 'acy', 0, -300), ("Étavigny", 'etavigny', 0, 300), ("Antilly", 'antilly', 0, -300), ("Betz", 'betz', 0, 300),
            ("Thury-en-Valois", 'thury', 0, 300), ("Cuvergnon", 'cuvergnon', -900, 200), ("Varinfroy", 'varinfroy', 0, -300),
            ("Macquelines", 'macquelines', 0, 300), ("Villers-Saint-Genest", 'vsg', 0, -300), ("Boissy-Fresnoy", 'boissy', 0, 300),
            ("Lévignen", 'levignen', 0, 750), ("Bargny", 'bargny', 0, 300), ("Nanteuil-le-Haudouin", 'nanteuil', 0, 350),
            ("Silly-le-Long", 'silly', -1400, 250), ("Le Plessis-Belleville", 'plessis_b', 0, -300), ("Chèvreville", 'chevreville', 0, -300),
            ("Baron", 'baron', 0, 300), ("Lizy-sur-Ourcq", 'lizy', 0, 350), ("Congis", 'congis', 0, -300), ("Isles-lès-Meldeuses", 'isles', 0, -300),
            ("Germigny-l'Évêque", 'germigny', 0, 300), ("Trilport", 'trilport', 0, 330), ("Cocherel", 'cocherel', 1200, 300),
            ("May-en-Multien", 'may', 0, 300), ("Crouy-sur-Ourcq", 'crouy', 0, 300), ("Mareuil-sur-Ourcq", 'mareuil', 0, 300),
            ("La Ferté-Milon", 'ferte_milon', -1200, -400), ("Vendrest", 'vendrest', 0, 300), ("La Ferté-sous-Jouarre", 'ferte_j', -1500, 700),
            ("Jouarre", 'jouarre', 0, -300), ("Signy-Signets", 'signy', 0, -300), ("Chamigny", 'chamigny', 0, 300),
            ("Montgé-en-Goële", 'montge', 0, 300), ("Charny", 'charny', 0, -300), ("Le Plessis-l'Évêque", 'plessis_e', -1600, 100),
            ("Cuisy", 'cuisy', 0, 300), ("Ormoy-Villers", 'ormoy', 0, 300),
            ("Rosières", 'rosieres', 0, 300), ("Péroy-les-Gombries", 'peroy', 0, 300), ("Rosoy-en-Multien", 'rosoy', 0, -300),
            ("Rouvres-en-Multien", 'rouvres', 0, 300), ("Le Plessis-Placy", 'plessis_placy', 0, 300)]
features += [label(n, P[k], dx=dx, dy=dy) for n, k, dx, dy in VILLAGES]
features += [label("Bois du Roi (about here)", P['bois_du_roi'], dy=600), label("the Multien", (-2600, 3200)),
             label("Monthyon hill", P['monthyon'], dx=-1300, dy=700), label("the Marne", (-1500, -13700)), label("the Ourcq", (9600, 4300), rot=-60)]
bad = [(f.get("name"), f["at"]) for f in features if "at" in f and not (on_land(f["at"]) and on_map(f["at"], 100))]
assert not bad, (bad, "labels off the map or in the Marne")
for f in features:
    for p in f.get("pts", []): assert on_map(p, -1), (f.get("name"), p, "a line off the map")

# ---- order of battle: (id, side, short, name, commander, type, strength, extra) ----
# Every strength is the note's inference (a division 11,000 to 13,000 in the field, a cavalry division 3,000 to 4,000,
# a British brigade 3,000) inside the recorded totals: the Sixth Army about 150,000, Gronau's corps 24,000, the 5th
# Division about 10,000, the Moroccan brigade about 4,300. A division in line keeps three ranks, so its front is under
# 3 km, as a 1914 division's was.
R3 = dict(ranks=3)
OOB = [
    # the French Sixth Army (Maunoury)
    ("f56", "french", "56th Res. Div.", "56th Reserve Division (V Group of Reserve Divisions, Lamaze)", "de Dartein", "infantry", 12000, R3),
    ("f55", "french", "55th Res. Div.", "55th Reserve Division (Lamaze's group), with the 276th Regiment, Péguy's, and the 246th and 289th", "Leguay", "infantry", 12000, R3),
    ("fmar", "french", "Moroccan Bde", "Moroccan Brigade (Lamaze's group)", "Ditte", "infantry", 4300, {}),
    ("f45", "french", "45th Div.", "45th Division (Algerian), its part on the map: the 90th Brigade went to Moussy-le-Neuf, off the map, on the 6th", "Drude", "infantry", 4000, R3),
    ("z2", "french", "2nd Zouaves", "2nd Zouaves (45th Division)", "", "infantry", 2500, {}),
    ("f14", "french", "14th Div.", "14th Division (VII Corps, Vautier)", "de Villaret", "infantry", 13000, R3),
    ("f63", "french", "63rd Res. Div.", "63rd Reserve Division (VII Corps)", "Lombard", "infantry", 10000, R3),
    ("r350", "french", "350th Inf.", "350th Infantry (63rd Reserve Division)", "Lombard (63rd Reserve Division)", "infantry", 2000, {}),
    ("f61", "french", "61st Res. Div.", "61st Reserve Division (VI Group of Reserve Divisions, Ebener)", "Deprez", "infantry", 12000, R3),
    ("f62", "french", "62nd Res. Div.", "62nd Reserve Division (Ebener's group), on the fallback line from Le Plessis-Belleville", "Ganeval", "infantry", 12000, R3),
    ("f7a", "french", "7th Div. (103rd)", "7th Division (IV Corps, Boëlle), the column for Nanteuil with the 103rd Infantry: by taxi, train and lorry", "de Trentinian", "infantry", 6000, {}),
    ("f7b", "french", "7th Div. (104th)", "7th Division (IV Corps, Boëlle), the column for Silly-le-Long with the 104th Infantry", "de Trentinian", "infantry", 6000, {}),
    ("f8", "french", "8th Div.", "8th Division (IV Corps, Boëlle)", "de Lartigue", "infantry", 12000, R3),
    ("f5cd", "french", "5th Cav. Div.", "5th Cavalry Division (Cavalry Corps: Sordet, Bridoux from 9 a.m. on the 8th)", "", "cavalry", 3500, {}),
    ("f3cd", "french", "3rd Cav. Div.", "3rd Cavalry Division (Bridoux's Cavalry Corps)", "", "cavalry", 3500, {}),
    # the British III Corps (Pulteney): the 4th Division (Snow) and the 19th Brigade
    ("b12", "british", "12th Bde", "12th Brigade (4th Division, Snow), with the 2/Essex and the 2/Inniskillings", "Wilson", "infantry", 3000, {}),
    ("b11", "british", "11th Bde", "11th Brigade (4th Division, Snow), with the 1/Rifle Brigade", "Hunter-Weston", "infantry", 3000, {}),
    ("b10", "british", "10th Bde", "10th Brigade (4th Division, Snow)", "Haldane", "infantry", 3000, {}),
    ("b19", "british", "19th Bde", "19th Brigade (III Corps)", "Drummond", "infantry", 3000, {}),
    # the German First Army (Kluck)
    ("g22r", "german", "22nd Res. Div.", "22nd Reserve Division (IV Reserve Corps, Gronau)", "Riemann", "infantry", 12000, R3),
    ("g7r", "german", "7th Res. Div.", "7th Reserve Division (IV Reserve Corps, Gronau)", "von Schwerin", "infantry", 12000, R3),
    ("g4cd", "german", "4th Cav. Div.", "4th Cavalry Division (II Cavalry Corps), cut up at Néry before the battle", "von Garnier", "cavalry", 3000, {}),
    ("g3", "german", "3rd Div.", "3rd Division (II Corps, Linsingen)", "von Trossel", "infantry", 11000, R3),
    ("g4", "german", "4th Div.", "4th Division (II Corps, Linsingen)", "von Pannewitz", "infantry", 11000, R3),
    ("g7", "german", "7th Div.", "7th Division (IV Corps, Sixt von Armin)", "Riedel", "infantry", 11000, R3),
    ("g8", "german", "8th Div.", "8th Division less its 16th Brigade (IV Corps)", "Hildebrandt", "infantry", 6000, {}),
    ("g16", "german", "16th Bde", "16th Brigade (8th Division, IV Corps), with the northern group", "", "infantry", 5000, {}),
    ("g5", "german", "5th Div.", "5th Division (III Corps, Lochow)", "Wichura", "infantry", 10000, R3),
    ("g6", "german", "6th Div.", "6th Division (III Corps, Lochow)", "Herhudt von Rohden", "infantry", 10000, R3),
    ("g17", "german", "17th Div.", "17th Division (IX Corps, Quast)", "von Bauer", "infantry", 11000, R3),
    ("g18", "german", "18th Div.", "18th Division (IX Corps, Quast)", "von Kluge", "infantry", 11000, R3),
    ("glep", "german", "Lepel's Bde", "43rd Reserve Infantry Brigade, from Brussels", "von Lepel", "infantry", 4000, {}),
    ("gmar", "german", "Marwitz's rear guard", "Rear guard on the Marne at La Ferté: II Cavalry Corps, the 2nd and 9th Cavalry Divisions (inferred: the sources do not name the Germans at the bridges)", "von der Marwitz", "cavalry", 6000, {}),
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
def appear(id, t, p, h, state="column", **kw):
    if KEYS[id][-1]["t"] != t and sec(t) - sec(KEYS[id][-1]["t"]) > 60: keys(id, [K(plus(t, -1), last(id))])
    keys(id, [K(t, p, h=h, state=state, **kw)])
def hold_until(id, t0):  # stand until the minute before t0, then turn and go
    if sec(t0) - sec(KEYS[id][-1]["t"]) > 120: keys(id, [K(plus(t0, -1), last(id))])
def at(id, t, **kw): hold_until(id, t); keys(id, [K(t, last(id), **kw)])  # a change in place
def hide(id, t): at(id, t, state="hidden")
def dense(pts, step=1200):  # no straight leg longer than `step`
    out = [pts[0]]
    for a, b in zip(pts, pts[1:]):
        n = max(1, math.ceil(math.dist(a, b) / step))
        out += [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(1, n + 1)]
    return [p for i, p in enumerate(out) if i == 0 or math.dist(p, out[i - 1]) > 5]
def heading(a, b): return round(math.degrees(math.atan2(b[0] - a[0], b[1] - a[1])) % 360)
def go(id, t0, t1, pts, h=None, state="line", moving="column"):  # from where it stands along pts, arriving at t1
    hold_until(id, t0)
    L = sum(math.dist(a, b) for a, b in zip([last(id)] + list(pts), pts)); span = sec(t1) - sec(t0)
    pts = dense([last(id)] + list(pts), min(1200, max(100, L * 9000 / span))); d = [0]  # no leg longer than two and a half hours
    pts = [p for i, p in enumerate(pts) if i in (0, len(pts) - 1) or on_land(p)]  # no key in mid-river where a leg crosses the Marne
    if len(pts) == 1: return at(id, t1, state=state, **({"h": h} if h is not None else {}))
    for a, b in zip(pts, pts[1:]): d.append(d[-1] + math.dist(a, b))
    ks = [K(fmt(sec(t0) + (sec(t1) - sec(t0)) * d[i] / d[-1]), p, h=heading(p, pts[i + 1]) if i + 1 < len(pts) else heading(pts[i - 1], p)) for i, p in enumerate(pts)]
    ks[0]["state"] = moving; ks[-1]["state"] = state
    if h is not None: ks[-1]["h"] = h
    keys(id, ks)
def fire(id, t0, t1, state="line"): at(id, t0, state="firing"); at(id, t1, state=state)
def charge(id, t0, t1, p, h=None, state="firing"): go(id, t0, t1, [p], h=h, state=state, moving="charge")
def fall_back(id, t0, t1, pts, h=None, state="line"): go(id, t0, t1, pts, h=h, state=state, moving="retreat")
LOSS = {}  # id: [(t0, t1, men)], losses falling evenly over each span
def lose(id, t0, t1, n): LOSS.setdefault(id, []).append((t0, t1, n))
def smoke(at_, t0, t1, rate=8, spread=300): features.append(dict(type="smoke", at=list(map(round, at_)), rate=rate, spread=spread, **{"from": t0, "until": t1}))
for id in BASE: KEYS[id] = [K(START, (0, 0), h=0, state="hidden")]
W, E, S, N = -HALF_EXTENT + 150, HALF_EXTENT - 150, -HALF_EXTENT + 150, HALF_EXTENT - 150  # just inside each edge

# ==== 5 September: Gronau strikes first ====
# Lamaze's three columns march east from the Dammartin-Claye road toward Saint-Soupplets, Monthyon and Neufmontiers
# [the start places are the note's inference, about 2 km].
appear("f56", START, off(P['st_soupplets'], -2500, 1300), 70)  # about Marchemoret
appear("f55", START, off(P['plessis_e'], -1200, -1300), 75)
appear("fmar", START, off(P['charny'], 800, -100), 90)
go("f56", D(5, "08:00"), D(5, "11:30"), [off(P['st_soupplets'], -1300, 100)], h=85)
go("f55", D(5, "08:00"), D(5, "11:15"), [P['villeroy'], off(P['iverny'], 200, -300)], h=70, state="column")
go("fmar", D(5, "08:00"), D(5, "10:45"), [off(P['chauconin'], -300, 0)], h=60)
# IV Reserve Corps halted on Marcilly-Chambry at 10 German time, the 22nd Reserve leading; the 4th Cavalry scouting to Oissery
appear("g22r", START, off(P['marcilly'], 2500, 600), 260)
appear("g7r", START, off(P['chambry'], 1800, -300), 280)
appear("g4cd", START, off(P['bregy'], 1500, 400), 240, state="line")
go("g22r", D(5, "08:00"), G(5, "10:00"), [off(P['marcilly'], -900, 0)], h=265)
go("g7r", D(5, "08:00"), G(5, "10:00"), [off(P['chambry'], -800, 300)], h=285)
go("g4cd", D(5, "08:00"), D(5, "10:00"), [off(P['oissery'], 1200, 900)], h=250)
# about 11 Uhr Gronau decides on a limited attack: the 22nd Reserve toward Saint-Soupplets, the 7th Reserve onto the
# Monthyon and Penchard hills, whose guns open at noon
go("g22r", G(5, "11:00"), D(5, "11:55"), [off(P['gesvres'], -1700, -600)], h=265)
go("g7r", G(5, "11:00"), D(5, "11:55"), [off(P['monthyon'], 600, 100)], h=260)
fire("g7r", D(5, "12:00"), D(5, "14:30"), "line"); fire("g22r", D(5, "12:00"), D(5, "13:00"), "line")
# exactly at noon Lamaze's divisions come under fire; the 5th Battalion of the 276th, at its midday meal, loses 250 of a
# short thousand in about two and a half hours, Peguy among them, near the Iverny crossroads
at("f55", D(5, "12:00"), state="line", h=70); fire("f55", D(5, "12:05"), D(5, "12:45"))
lose("f55", D(5, "12:05"), D(5, "14:30"), 1200)
fire("f56", D(5, "12:00"), D(5, "13:00"))
lose("f56", D(5, "12:00"), D(5, "16:00"), 600)
# the Moroccans from the Chauconin-Neufmontiers line take Penchard about noon, then, Monthyon not taken on their left, go back
charge("fmar", D(5, "11:10"), D(5, "12:00"), off(P['penchard'], -300, 0), h=60)
lose("fmar", D(5, "11:10"), D(5, "13:30"), 800)
fall_back("fmar", D(5, "13:04"), D(5, "13:50"), [off(P['chauconin'], -500, 200)], h=60)
# the 55th's attack on Monthyon fails
charge("f55", D(5, "12:45"), D(5, "13:05"), off(P['iverny'], 1400, 300), h=70)
fall_back("f55", D(5, "13:06"), D(5, "14:00"), [off(P['iverny'], -1300, -500)], h=70)
# Gronau's attack forces the French back on the whole front; he stops his pursuit on the Cuisy-Iverny line
charge("g22r", D(5, "13:00"), D(5, "14:30"), off(P['st_soupplets'], 300, -500), h=255, state="line")
fall_back("f56", D(5, "13:12"), D(5, "14:30"), [off(P['st_soupplets'], -2300, -200)], h=80)
fire("f56", D(5, "14:45"), D(5, "16:00"))
go("g7r", D(5, "14:30"), D(5, "16:00"), [off(P['iverny'], 1300, 600)], h=255, state="firing", moving="charge")
at("g7r", D(5, "16:30"), state="line")
lose("g7r", D(5, "12:00"), D(5, "16:30"), 500); lose("g22r", D(5, "12:00"), D(5, "16:30"), 400)
fire("g4cd", D(5, "14:00"), D(5, "15:00")); lose("g4cd", D(5, "14:00"), D(5, "15:00"), 60)
# about 18 Uhr German troops are back in Neufmontiers and Chauconin; Chauconin pillaged and partly burnt
fall_back("fmar", D(5, "16:40"), D(5, "17:20"), [off(P['chauconin'], -2600, 100)], h=60)
smoke(P['chauconin'], G(5, "18:00"), D(6, "07:00"), rate=6, spread=250)
# at dusk Gronau goes back behind the Therouanne to La Ramee-Gue-a-Tresmes; the enemy does not follow; Saint-Soupplets
# is left at 9 p.m.
go("g7r", D(5, "18:40"), D(5, "21:30"), [P['barcy'], off(P['gue'], -900, 700)], h=265)
go("g22r", D(5, "19:20"), D(5, "21:45"), [P['marcilly'], off(P['douy'], 500, -900)], h=255)
go("g4cd", D(5, "18:40"), D(5, "20:00"), [off(P['fosse'], 300, 400)], h=250)
# Lamaze pulls back to the Montge-Charny line
go("f56", D(5, "19:40"), D(5, "21:30"), [off(P['montge'], 1500, 300)], h=80)
go("f55", D(5, "19:40"), D(5, "21:30"), [off(P['charny'], 800, 2400)], h=75)
go("fmar", D(5, "19:40"), D(5, "20:40"), [off(P['charny'], 900, 300)], h=70)

# ==== 6 September: II Corps comes north; VII Corps on the left ====
# 3.30 a.m.: Kluck orders II Corps back to the Ourcq, in two columns by Germigny and Isles-les-Meldeuses: the 3rd by
# Varreddes, the 4th by Lizy toward Trocy [the hours of the march are inferred]
appear("g3", D(6, "04:30"), (1800, S), 0)
go("g3", D(6, "04:30"), D(6, "07:45"), [off(P['germigny'], 0, -800), off(P['germigny'], 200, 500)], h=340)
go("g3", D(6, "07:45"), D(6, "09:45"), [off(P['varreddes'], 300, -300)], h=300, state="line")
appear("g4", D(6, "04:00"), (6400, S), 350)
go("g4", D(6, "04:00"), D(6, "07:30"), [(6300, -9000), (6800, -5600)], h=0)  # across the Marne by Isles-les-Meldeuses
go("g4", D(6, "07:30"), D(6, "08:45"), [off(P['lizy'], -300, 200)], h=300)
go("g4", D(6, "08:45"), D(6, "10:45"), [off(P['trocy'], 600, 500)], h=290)
# daybreak: the 56th into Saint-Soupplets, then Gesvres, Forfry and Oissery; Monthyon taken at 9 [French time]
go("f56", D(6, "04:15"), D(6, "06:15"), [P['st_soupplets']], h=90)
go("f56", D(6, "07:00"), D(6, "09:30"), [off(P['forfry'], -800, -600)], h=95)
go("f55", D(6, "05:30"), D(6, "09:00"), [P['monthyon']], h=60)
# the Moroccans with Zouaves of the 45th retake Neufmontiers in the morning, take Penchard and Chambry; the 45th comes in
# from Claye [its road in is inferred]
go("fmar", D(6, "05:00"), D(6, "07:00"), [off(P['chauconin'], 300, 0)], h=70)
charge("fmar", D(6, "09:20"), D(6, "09:50"), off(P['penchard'], 200, 0), h=65, state="line")
appear("f45", D(6, "05:30"), (W, -11400), 80); appear("z2", D(6, "05:30"), (W, -11800), 80)
go("f45", D(6, "05:30"), D(6, "09:50"), [off(P['chauconin'], -400, 700), off(P['penchard'], -700, 600)], h=70)
go("z2", D(6, "05:30"), D(6, "09:50"), [off(P['chauconin'], -400, 300), off(P['penchard'], -600, -400)], h=70)
# VII Corps attacks the Multien ridges from the north-west: the 14th by Silly-le-Long toward Bouillancy, the 63rd takes
# Bregy [their road in is inferred]
appear("f14", D(6, "04:30"), (W, 2200), 70)
go("f14", D(6, "04:30"), D(6, "07:45"), [off(P['plessis_b'], 500, 500), off(P['silly'], 400, 0)], h=80)
go("f14", D(6, "08:00"), D(6, "12:15"), [off(P['chevreville'], 0, 400), off(P['bouillancy'], -900, 100)], h=90)
appear("f63", D(6, "04:30"), (W, -300), 80); appear("r350", D(6, "04:30"), (W, -700), 80)
go("f63", D(6, "04:30"), D(6, "08:30"), [off(P['oissery'], -400, 300), off(P['bregy'], -900, 0)], h=80)
go("r350", D(6, "04:30"), D(6, "08:50"), [off(P['oissery'], -300, -400), off(P['forfry'], 700, 600)], h=90)
charge("f63", D(6, "09:10"), D(6, "09:40"), off(P['bregy'], 0, 0), h=80, state="line")
fire("g4cd", D(6, "09:10"), D(6, "09:40")); lose("g4cd", D(6, "09:10"), D(6, "09:50"), 50)
go("g4cd", D(6, "09:40"), D(6, "11:00"), [off(P['acy'], 800, 1500)], h=250, moving="retreat")
# Barcy, taken in the morning by troops from Monthyon, changes hands three times; the 246th loses nearly twenty officers
# and its colonel; the 289th attacks three times. Gronau counter-attacks between Chambry and Barcy about 16 Uhr, which
# the note reads as German time, 15:00 French; the French retaking it after is inferred from the three changes
go("g7r", D(6, "05:00"), D(6, "06:15"), [off(P['barcy'], 900, -500)], h=255)
charge("f55", D(6, "09:30"), D(6, "10:30"), off(P['barcy'], -300, 0), h=70)
charge("g7r", G(6, "15:20"), G(6, "16:00"), off(P['barcy'], 200, -200), h=255)
fall_back("f55", G(6, "15:30"), D(6, "15:00"), [off(P['barcy'], -1300, -300)], h=70, state="firing")
charge("f55", D(6, "15:02"), D(6, "15:40"), off(P['barcy'], -200, -100), h=70)
fall_back("g7r", D(6, "15:02"), D(6, "15:40"), [off(P['barcy'], 1300, -300)], h=265, state="firing")
lose("f55", D(6, "09:30"), D(6, "17:00"), 1200); lose("g7r", D(6, "09:30"), D(6, "17:00"), 600)
# the 56th takes Marcilly in the afternoon; the 22nd Reserve goes back to Etrepilly by 15 Uhr
fire("g22r", D(6, "08:00"), D(6, "13:30"))
charge("f56", D(6, "13:00"), D(6, "14:30"), off(P['marcilly'], -400, 300), h=100)
fall_back("g22r", D(6, "13:30"), D(6, "15:00"), [off(P['etrepilly'], 500, 300)], h=265, state="firing")
lose("f56", D(6, "09:30"), D(6, "15:00"), 800); lose("g22r", D(6, "08:00"), D(6, "15:00"), 500)
# the Moroccans and Zouaves take Chambry and fail at the Varreddes ridge, where the 3rd Division comes in
charge("fmar", D(6, "10:30"), D(6, "11:30"), off(P['chambry'], 0, 100), h=80, state="line")
charge("z2", D(6, "10:30"), D(6, "11:40"), off(P['chambry'], -500, 700), h=80, state="line")
go("f45", D(6, "10:30"), D(6, "12:00"), [off(P['chambry'], -1400, 600)], h=75)
charge("fmar", D(6, "13:30"), D(6, "14:10"), off(P['varreddes'], -1200, -200), h=85)
fall_back("fmar", D(6, "14:40"), D(6, "15:20"), [off(P['chambry'], -100, -200)], h=85, state="line")
fire("g3", D(6, "12:30"), D(6, "18:00"))
lose("fmar", D(6, "10:30"), D(6, "15:30"), 700); lose("z2", D(6, "10:30"), D(6, "12:00"), 200); lose("g3", D(6, "12:30"), D(6, "18:00"), 300)
# VII Corps at Bouillancy and Puisieux meets II Corps in the afternoon: the 14th makes for Acy and Etavigny, the 4th
# Division comes in, and the French are halted on Chambry-Acy-Etavigny
go("f63", D(6, "10:00"), D(6, "12:30"), [off(P['fosse'], -400, -200)], h=95)
fire("f63", D(6, "13:00"), D(6, "17:30")); lose("f63", D(6, "13:00"), D(6, "17:30"), 500)
go("r350", D(6, "12:00"), D(6, "13:30"), [off(P['marcilly'], 900, 900)], h=95)
charge("f14", D(6, "15:40"), D(6, "16:20"), off(P['acy'], -1300, 400), h=95)
go("g4", D(6, "13:45"), D(6, "16:10"), [off(P['vincy'], 300, 900), off(P['acy'], 500, -100)], h=275)
fire("g4", D(6, "16:15"), D(6, "18:00"))
fall_back("f14", D(6, "16:50"), D(6, "17:25"), [off(P['bouillancy'], -600, 100)], h=95, state="firing")
at("f14", D(6, "17:30"), state="line")
lose("f14", D(6, "15:40"), D(6, "17:30"), 900); lose("g4", D(6, "16:15"), D(6, "18:00"), 400)
for id in ("f55", "f56", "fmar", "f45", "z2", "g7r", "g22r", "g3", "f63"): at(id, D(6, "18:30"), state="line")
# IV Corps marched north at 4.30 a.m., recrossed the Marne north of La Ferte during the day, and was ordered at 10.30 p.m.
# on a night march to the right wing [the road by Cocherel, Lizy and May is inferred]
appear("g7", D(6, "13:00"), (13400, S), 350); appear("g8", D(6, "14:00"), (13000, S), 350); appear("g16", D(6, "13:30"), (13800, S), 350)
for id, t in (("g7", "15:30"), ("g16", "16:00"), ("g8", "16:30")):
    go(id, carried_t := KEYS[id][-1]["t"], D(6, t), [off(P['ferte_j'], -500 + 300 * ("g16" == id), -800), off(P['ferte_j'], -700, 1400)], h=330)
go("g7", D(6, "22:30"), D(7, "05:30"), [P['cocherel'], off(P['may'], 300, 0), off(P['acy'], 2200, 3600)], h=265)
go("g16", D(6, "22:45"), D(7, "05:45"), [P['cocherel'], off(P['may'], 0, 300), off(P['etavigny'], 400, -600)], h=265)
go("g8", D(6, "23:00"), D(7, "05:00"), [P['cocherel'], off(P['may'], -200, 0), off(P['vincy'], 500, 400)], h=270)
# the night of the 6th: the 7th Reserve to the centre, Vincy-Manoeuvre; the 22nd Reserve and the 3rd Division hold
# Trocy-Varreddes; the 4th Division north to Acy [the moves are inferred from the groups of the 7th]
go("g7r", D(6, "21:00"), D(7, "00:30"), [off(P['vincy'], -850, -1400)], h=270)
go("g22r", D(6, "20:00"), D(6, "21:30"), [off(P['etrepilly'], 300, 0)], h=265)
go("g3", D(6, "20:00"), D(6, "21:30"), [off(P['varreddes'], 100, 1200)], h=265)
go("g4", D(6, "20:00"), D(6, "21:30"), [off(P['acy'], 1000, -300)], h=270)

# ==== 7 September: four German groups; the 61st at Nanteuil; Etrepilly by night ====
# The 45th east of Barcy and north of Chambry; the 56th on the heights of Champfleury; a brigade of the 55th on the
# Chauconin heights [Champfleury is not placed; the 56th's place is inferred]
go("f45", D(7, "04:30"), D(7, "06:00"), [off(P['barcy'], 700, -1200)], h=80)
go("f56", D(7, "04:30"), D(7, "06:30"), [off(P['marcilly'], 500, 1600)], h=95)
# VII Corps attacks again in the morning: the 14th and 63rd take Etavigny and Acy [PER], are hit by II Corps' counter-
# attack and fall back
charge("f14", D(7, "06:20"), D(7, "07:00"), off(P['acy'], -200, 1400), h=95)
fall_back("f14", D(7, "07:20"), D(7, "08:10"), [off(P['acy'], -1300, 1100)], h=95, state="firing")
charge("f63", D(7, "06:40"), D(7, "07:30"), off(P['nogeon'], 300, -300), h=90)
fire("g7", D(7, "06:00"), D(7, "11:10")); fire("g16", D(7, "06:00"), D(7, "11:10")); fire("g4", D(7, "06:00"), D(7, "11:10"))
fire("g8", D(7, "06:00"), D(7, "11:10")); fire("g7r", D(7, "06:00"), D(7, "11:10")); fire("g22r", D(7, "06:00"), D(7, "11:10"))
lose("f63", D(7, "06:00"), D(7, "13:00"), 800)
# 12.15 German time, 11.15 French: Linsingen's attack across Antilly-Acy-Trocy; the right drives the French through
# Bas-Bouillancy; the 22nd Reserve takes Etrepilly; Nivelle's batteries fire into the German columns
charge("g7", G(7, "12:15"), D(7, "12:45"), off(P['bas_bouillancy'], 1300, 900), h=255)
charge("g16", G(7, "12:15"), D(7, "12:45"), off(P['acy'], 500, 1200), h=255)
charge("g4", G(7, "12:15"), D(7, "12:30"), off(P['acy'], -600, -300), h=265)
charge("g8", G(7, "12:15"), D(7, "12:30"), off(P['vincy'], -800, -100), h=265)
charge("g22r", G(7, "12:15"), D(7, "11:30"), off(P['etrepilly'], -200, 100), h=265)
fall_back("f14", D(7, "11:19"), D(7, "12:45"), [off(P['bas_bouillancy'], -900, 300)], h=100, state="firing")
fall_back("f63", D(7, "11:30"), D(7, "12:45"), [off(P['fosse'], -300, 300)], h=95, state="firing")
lose("f14", D(7, "06:00"), D(7, "18:00"), 1500); lose("g7", D(7, "11:15"), D(7, "18:00"), 500); lose("g16", D(7, "11:15"), D(7, "13:00"), 250)
lose("g4", D(7, "06:00"), D(7, "13:00"), 400); lose("g8", D(7, "06:00"), D(7, "13:00"), 300); lose("g22r", D(7, "11:15"), D(7, "13:00"), 300)
# the Moroccans take Hill 107 and are driven back to Chambry [Hill 107 is not placed]
charge("fmar", D(7, "07:30"), D(7, "08:30"), off(P['chambry'], 1100, 400), h=80)
fall_back("fmar", D(7, "10:30"), D(7, "11:15"), [off(P['chambry'], -100, -200)], h=80)
lose("fmar", D(7, "07:30"), D(7, "11:15"), 600)
# midday: the 61st detrains at Nanteuil and is pushed back by Armin's 7th Division to Villers-Saint-Genest; the 5th
# Cavalry Division goes toward Betz and Acy and is driven back to Macquelines
appear("f61", D(7, "12:08"), off(P['nanteuil'], 1200, 0), 90, state="column")
go("f61", D(7, "12:10"), D(7, "13:45"), [off(P['vsg'], 600, 300)], h=90)
fire("f61", D(7, "13:45"), D(7, "14:00"))
charge("g7", D(7, "13:30"), D(7, "14:05"), off(P['vsg'], 2600, 300), h=270)
fall_back("f61", D(7, "14:00"), D(7, "15:15"), [off(P['vsg'], -900, 0)], h=90, state="firing")
fire("g7", D(7, "15:30"), D(7, "17:00"))
lose("f61", D(7, "13:45"), D(7, "17:00"), 1200)
appear("f5cd", D(7, "07:00"), (W, 9000), 90)
go("f5cd", D(7, "07:00"), D(7, "09:30"), [off(P['nanteuil'], 0, 700), off(P['macquelines'], 0, -500)], h=100)
go("f5cd", D(7, "09:30"), D(7, "10:30"), [off(P['betz'], -300, -900)], h=130)
fall_back("f5cd", D(7, "12:30"), D(7, "13:15"), [off(P['macquelines'], -300, 200)], h=120)
lose("f5cd", D(7, "10:30"), D(7, "13:15"), 300)
# evening: the 14th pushed beyond the Gergogne
fall_back("f14", D(7, "15:25"), D(7, "16:30"), [off(P['bouillancy'], -1500, 300)], h=95)
for id in ("g7", "g16", "g4", "g8", "g7r", "g22r", "f63", "f45", "f56", "f55", "fmar", "f61", "f14", "f5cd"): at(id, D(7, "18:30"), state="line")
# the 7th Division draws back to Antilly for the night, so the French can walk into Betz in the morning [inferred]
go("g7", D(7, "21:00"), D(7, "23:00"), [off(P['antilly'], -300, -300)], h=265)
# 8 p.m.: the 2nd Zouaves from Barcy and the 350th attack Etrepilly; the Zouaves take it with the bayonet and reach the
# cemetery; Dubujadoux is killed; the 350th takes two guns and holds until about 10, then goes back over the Therouanne;
# the Germans keep the village. Three quarters of the Zouaves' officers and half the men fall
go("z2", D(7, "17:30"), D(7, "19:15"), [off(P['barcy'], 1800, 1000)], h=70)  # east of Barcy [inferred]
go("r350", D(7, "17:30"), D(7, "19:30"), [off(P['etrepilly'], -1500, 300)], h=95)  # up to the Therouanne [inferred]
charge("z2", D(7, "20:00"), D(7, "20:28"), off(P['etrepilly'], 200, -500), h=60)
charge("r350", D(7, "20:00"), D(7, "20:45"), off(P['etrepilly'], -100, 300), h=95)
fire("g22r", D(7, "20:00"), D(7, "22:30")); lose("g22r", D(7, "20:00"), D(7, "22:30"), 300)
lose("z2", D(7, "20:00"), D(7, "22:30"), 1250); lose("r350", D(7, "20:00"), D(7, "22:45"), 400)
fall_back("z2", D(7, "21:45"), D(7, "22:45"), [off(P['barcy'], 300, 300)], h=60, state="line")
fall_back("r350", D(7, "21:25"), D(7, "22:00"), [off(P['marcilly'], 1100, 100)], h=95, state="line")
# the taxis: at 6 p.m. the cabs line up at Gagny, five men a cab, two trips; the rest of the 7th Division by train. The
# 103rd to Nanteuil and the 104th to Silly-le-Long, in place at dawn [they come in here on the Paris road; Gagny is off
# the map, and where the cabs set them down is not recorded]
appear("f7a", D(7, "23:05"), (W, 2700), 75); appear("f7b", D(8, "00:30"), (W, 2500), 75)
go("f7a", D(7, "23:05"), D(8, "04:00"), [off(P['plessis_b'], 300, 300), off(P['silly'], 200, 600), off(P['nanteuil'], -200, -400)], h=80)
go("f7b", D(8, "00:30"), D(8, "03:30"), [off(P['plessis_b'], 300, 0), off(P['silly'], 500, -100)], h=70)

# ==== 8 September: III and IX Corps come in; the French left at Betz and Nanteuil ====
# 5.45 French time: German airmen report French columns from Nanteuil toward Betz [not named]; the 61st takes its start
# positions at 8 and attacks toward Betz [how far it gets is inferred: it stops short, since the French in Betz, the
# 153rd, are not drawn]. The 7th Division's column for Nanteuil stays there
go("f7a", D(8, "05:00"), D(8, "06:30"), [off(P['nanteuil'], 1500, 300)], h=80)
go("f61", D(8, "06:00"), D(8, "08:00"), [off(P['vsg'], 300, 400)], h=75)
charge("f61", D(8, "08:00"), D(8, "10:00"), off(P['betz'], -1800, -1000), h=70)
go("f5cd", D(8, "06:00"), D(8, "07:30"), [off(P['boissy'], 1500, 600)], h=90)
# the 63rd nears the Acy-Etrepilly road at 10.30
charge("f63", D(8, "08:08"), D(8, "10:30"), off(P['nogeon'], 300, -900), h=90)
fire("f63", D(8, "10:30"), D(8, "14:00")); fire("g8", D(8, "10:30"), D(8, "14:00"))
lose("f63", D(8, "08:08"), D(8, "14:00"), 800); lose("g8", D(8, "10:30"), D(8, "14:00"), 300)
# III Corps: the 5th Division at 9.15 German time through Cocherel toward Trocy, most of it pinned at Lizy; the 6th Division's guns at
# Villers-les-Potees from 9.45 German time, its vanguard at Varinfroy after a 35 km forced march [its road is inferred]
appear("g5", D(8, "06:30"), (E, -6000), 270)
go("g5", D(8, "06:30"), G(8, "09:15"), [off(P['cocherel'], 600, 0)], h=270)
go("g5", G(8, "09:15"), D(8, "10:45"), [off(P['lizy'], 600, 300)], h=270)
go("g5", D(8, "11:00"), D(8, "12:45"), [off(P['trocy'], 1000, 200)], h=270)
appear("g6", D(8, "02:30"), (E, 1000), 290)
go("g6", D(8, "02:30"), D(8, "05:00"), [off(P['crouy'], 300, 0)], h=290)
go("g6", D(8, "05:00"), G(8, "09:45"), [off(P['varinfroy'], 0, 300)], h=320)
# afternoon: the French 153rd leaves Betz at 4; the Germans occupy Thury and Betz [which units is not recorded, so none
# is drawn in them]; the 6th Division goes on from Varinfroy and is in action at Cuvergnon, north of Antilly, in the
# evening [its road there is inferred]
go("g6", D(8, "13:00"), D(8, "15:50"), [(6200, 7000), (5200, 9600)], h=300)
go("g6", D(8, "16:05"), D(8, "16:45"), [off(P['cuvergnon'], 200, -500)], h=300)
fire("g6", D(8, "17:00"), D(8, "19:00"))
fire("f61", D(8, "10:00"), D(8, "18:00"))
fire("g7", D(8, "08:00"), D(8, "15:00")); fire("g16", D(8, "08:00"), D(8, "15:00")); fire("g4", D(8, "08:00"), D(8, "14:00"))
lose("f61", D(8, "08:00"), D(8, "18:00"), 1000); lose("g6", D(8, "17:00"), D(8, "19:00"), 400); lose("g7", D(8, "08:00"), D(8, "15:00"), 400)
lose("g16", D(8, "08:00"), D(8, "15:00"), 150); lose("g4", D(8, "08:00"), D(8, "14:00"), 300)
fall_back("f5cd", D(8, "15:30"), D(8, "16:30"), [off(P['boissy'], -700, 200)], h=90)
# Bridoux relieves Sordet at 9; the 8th Division reaches Trilport [its road is inferred]
appear("f8", D(8, "06:00"), (600, S), 0)
go("f8", D(8, "06:00"), D(8, "08:30"), [off(P['trilport'], -300, -1600)], h=20)
# 6 p.m.: an attack on Silly-le-Long is repulsed by a regiment of the 7th Division; the 61st falls back to Nanteuil-
# Bouillancy [the attacker is not named, so no German unit is drawn there]
fire("f7b", D(8, "18:05"), D(8, "18:40")); lose("f7b", D(8, "18:05"), D(8, "18:40"), 300)
fall_back("f61", D(8, "18:15"), D(8, "19:20"), [off(P['vsg'], -1700, -1600)], h=55, state="line")
for id in ("g7", "g16", "g4", "f63", "g8"): at(id, D(8, "19:00"), state="line")
# the British: the 12th and 19th Brigades on Jouarre and Signy-Signets at 6; the 19th's lead on the ridge above the Marne
# by about 11; the 2/Essex and 2/Inniskillings in the south part of La Ferte by dark. Marwitz guards the Marne
appear("b12", D(8, "05:30"), (14200, S), 0); appear("b19", D(8, "05:30"), (10300, S), 0)
go("b12", D(8, "06:00"), D(8, "07:00"), [off(P['jouarre'], -200, 500)], h=0)
go("b19", D(8, "06:00"), D(8, "07:00"), [off(P['signy'], 300, 400)], h=0)
go("b19", D(8, "07:30"), D(8, "10:45"), [off(P['signy'], 900, 1500)], h=10)  # the ridge above the Marne [about here]
go("b12", D(8, "11:20"), D(8, "14:00"), [off(P['ferte_j'], -100, -900)], h=0)
appear("gmar", D(8, "05:30"), off(P['ferte_j'], 0, 1300), 180, state="line")
fire("gmar", D(8, "14:30"), D(8, "18:00"))
# the Germans recross the Marne at Germigny on the 8th and blow the bridge [drawn as the 3rd Division's last troops
# south of the ridge going up, inferred]
# IX Corps leaves south of Chateau-Thierry at 2 German time, its right column by La Ferte-Milon, and its 17th and 18th
# Divisions are in the frame on the night of the 8th [their hours and roads here, and their places for Quast's attack,
# are inferred]. They are past Bargny before 5, when the Germans have left it
appear("g18", D(8, "19:00"), (E, 11800), 270)
go("g18", D(8, "19:00"), D(8, "20:00"), [off(P['ferte_milon'], 0, 300)], h=270)
go("g18", D(8, "20:30"), D(9, "04:00"), [off(P['thury'], 0, 2600), off(P['bargny'], 0, 1300), off(P['macquelines'], 800, 1200)], h=250)
appear("g17", D(8, "19:30"), (E, 13500), 270)
go("g17", D(8, "19:30"), D(9, "04:30"), [off(P['ferte_milon'], -1500, 1800), (4000, 15200), off(P['levignen'], 1300, 300)], h=250)
# Lepel's brigade reaches Verberie in the evening, off the map

# ==== 9 September: Quast's attack; the British over the Marne; the retreat ====
# 4.45: the 11th and 12th Brigades move to repair the La Ferte bridges; the 10th comes up behind
appear("b11", D(9, "03:30"), (13300, S), 0); appear("b10", D(9, "05:00"), (15200, S), 0)
go("b11", D(9, "04:45"), D(9, "06:30"), [off(P['ferte_j'], -900, -1100)], h=0)
go("b10", D(9, "05:00"), D(9, "07:30"), [off(P['ferte_j'], 600, -1700)], h=0)
fire("gmar", D(9, "08:00"), D(9, "14:30")); fire("b12", D(9, "08:00"), D(9, "14:20")); fire("b11", D(9, "08:00"), D(9, "14:30"))
# 5.00: Boelle organises the defence; the Germans have left Bargny and Betz. Quast's group: the 6th Division and the 4th
# Cavalry Division through the Bois du Roi, south of Crepy; IX Corps beside them [the note's inference]; Lepel to Baron
go("g6", D(9, "01:00"), D(9, "05:00"), [off(P['bargny'], -1500, 1200), off(P['bois_du_roi'], 1500, -700)], h=250)
go("g4cd", D(9, "00:30"), D(9, "05:00"), [off(P['bargny'], -1000, 2300), off(P['bois_du_roi'], 200, 1700)], h=250)
go("g6", D(9, "05:10"), D(9, "09:30"), [off(P['bois_du_roi'], -400, -300), off(P['boissy'], -300, 1500)], h=210)
go("g4cd", D(9, "05:00"), D(9, "09:30"), [off(P['ormoy'], 300, -800), off(P['peroy'], -600, 1300)], h=220)
appear("f3cd", D(9, "05:00"), off(P['ormoy'], -1500, 0), 90)
go("f3cd", D(9, "05:00"), D(9, "07:00"), [off(P['levignen'], -1300, -400)], h=80, state="line")
appear("glep", D(9, "05:00"), (-12600, N), 200)
go("glep", D(9, "05:00"), D(9, "06:10"), [off(P['baron'], 600, 600)], h=150, state="line")
at("f61", D(9, "05:00"), state="line"); at("f7a", D(9, "05:00"), state="line")
go("f5cd", D(9, "06:00"), D(9, "07:00"), [off(P['boissy'], -400, 1000)], h=60)
# 10.30 the French line stable, the German shelling heavier; 11.45 heavy shelling toward Nanteuil; Boelle to Chevreville.
# 13.00 [French time]: the Germans attack south of the Bois du Roi, take Levignen and push back the 3rd Cavalry Division.
# Up till 2 p.m. German time Quast's attack makes good progress
fire("f61", D(9, "10:30"), D(9, "12:30")); fire("f7a", D(9, "11:45"), D(9, "13:30"))
charge("g17", D(9, "13:00"), D(9, "13:25"), off(P['levignen'], -600, -100), h=245)
fall_back("f3cd", D(9, "13:28"), D(9, "14:25"), [off(P['peroy'], -700, 1800)], h=60)
lose("f3cd", D(9, "13:00"), D(9, "14:25"), 300)
charge("g6", D(9, "11:00"), G(9, "14:00"), off(P['boissy'], -200, 200), h=220)
charge("g18", D(9, "11:00"), G(9, "14:00"), off(P['vsg'], 800, 700), h=240)
go("g4cd", D(9, "10:30"), D(9, "12:30"), [off(P['peroy'], -1800, -400)], h=210, state="line")
# afternoon: the 61st gives up Villers-Saint-Genest, Boissy and Fresnoy; Nanteuil is lost and retaken; the French hold
# Le Plessis-Belleville and Silly-le-Long. 3.45 p.m.: Boelle, hold at all costs
fall_back("f61", D(9, "12:30"), D(9, "14:00"), [off(P['chevreville'], -100, 1600)], h=45, state="firing")
fall_back("f5cd", D(9, "12:30"), D(9, "13:30"), [off(P['nanteuil'], 1700, 2200)], h=60)
charge("g18", D(9, "13:15"), D(9, "14:15"), off(P['vsg'], -300, 0), h=240, state="firing")
charge("g6", D(9, "13:15"), D(9, "14:30"), off(P['nanteuil'], 1500, 1500), h=225)
fall_back("f7a", D(9, "13:40"), D(9, "14:20"), [off(P['nanteuil'], -1300, -500)], h=60, state="firing")
charge("g6", D(9, "14:45"), D(9, "15:15"), off(P['nanteuil'], 300, 400), h=225, state="firing")
charge("f7a", D(9, "15:45"), D(9, "16:30"), off(P['nanteuil'], -300, -300), h=50)
fall_back("g6", D(9, "16:15"), D(9, "17:45"), [off(P["boissy"], -400, -300)], h=225)
lose("f61", D(9, "10:30"), D(9, "15:00"), 1500); lose("f7a", D(9, "11:45"), D(9, "16:30"), 800)
lose("g6", D(9, "11:00"), D(9, "17:00"), 400); lose("g18", D(9, "11:00"), D(9, "15:00"), 300); lose("g17", D(9, "13:00"), D(9, "13:25"), 300)
fire("f7b", D(9, "13:00"), D(9, "16:00"))
appear("f62", D(9, "11:00"), (W, 1500), 80)
go("f62", D(9, "11:00"), D(9, "13:30"), [off(P['plessis_b'], 600, -300)], h=45)
# 10.20 German time: Marwitz reports British infantry across the Marne at Nanteuil and Charly, off the map; at 11 German
# time the left wing is ordered back to Crouy-Coulombs. About noon Hentsch is at Mareuil; at 2 p.m. German time Kluck
# orders the withdrawal, the left wing first, behind the Montigny-Brumetz line; Quast is to stop. The 5th Division at
# 12.35 German time toward Dhuisy, off the map to the east
go("g5", G(9, "12:35"), D(9, "15:30"), [off(P['lizy'], 1000, 400), off(P['lizy'], 2600, 1400), (E, -3400)], h=90)
hide("g5", D(9, "15:31"))
# afternoon: Etrepilly, Trocy and Varreddes are left; the airmen see long convoys and columns of all arms [the routes
# across the Ourcq toward Montigny-l'Allier are inferred]
go("g3", D(9, "15:00"), D(9, "18:00"), [off(P['congis'], 300, 900), off(P['lizy'], 400, 900), off(P['may'], 1500, 600)], h=60)
go("g3", D(9, "18:00"), D(9, "20:30"), [off(P['crouy'], 0, 600), (E, 4200)], h=70)
hide("g3", D(9, "20:31"))
go("g22r", D(9, "15:45"), D(9, "18:15"), [off(P['trocy'], 600, 300), off(P['may'], 0, 600), off(P['crouy'], -700, 400)], h=60)
go("g22r", D(9, "18:15"), D(9, "20:45"), [off(P['crouy'], 1500, 1800), (E, 5400)], h=70)
hide("g22r", D(9, "20:46"))
# 14.30: the Germans leave the La Ferte bridge approaches; two battalions of the 12th Brigade and the 1/Rifle Brigade go
# over the weir; repair from 4 or later; the ferrying is not done till 9 p.m.
go("gmar", D(9, "14:30"), D(9, "17:00"), [off(P['ferte_j'], -1800, 5000), off(P['cocherel'], 1800, 200), (E, -4400)], h=20, moving="retreat")
hide("gmar", D(9, "17:01"))
lose("gmar", D(9, "08:00"), D(9, "14:30"), 150); lose("b12", D(9, "08:00"), D(9, "15:30"), 100); lose("b11", D(9, "08:00"), D(9, "15:30"), 50)
go("b12", D(9, "14:30"), D(9, "14:55"), [off(P['ferte_j'], 300, 1000)], h=20)
go("b12", D(9, "15:00"), D(9, "17:30"), [off(P['chamigny'], 0, -500), (E, -10900)], h=70)
hide("b12", D(9, "17:31"))
go("b11", D(9, "14:55"), D(9, "15:45"), [off(P['ferte_j'], -600, 900)], h=10)
go("b11", D(9, "16:00"), D(9, "17:30"), [off(P['ferte_j'], -1400, 1600)], h=330)
go("b10", D(9, "18:30"), D(9, "21:00"), [off(P['ferte_j'], 300, 1000), off(P['ferte_j'], 900, 2100)], h=10)
go("b19", D(9, "17:30"), D(9, "19:30"), [off(P['jouarre'], -2300, 0)], h=0)
# 8.15 p.m. German time: the army is to march east of the Ourcq below La Ferte-Milon; Armin's right on Antilly-
# Vauciennes, Quast to his west; Lepel by Compiegne to Vic; rear guards to hold. Under cover of night all but the rear
# guards make off north-east [each road out is inferred]
for id, t0, pts, t1 in (
        ("g8", G(9, "20:15"), [off(P['may'], 1200, 1500), off(P['crouy'], 1800, 2600), (E, 6000)], D(10, "00:30")),
        ("g7r", G(9, "20:15"), [off(P['rosoy'], 900, 0), off(P['crouy'], 500, 2600), (E, 6900)], D(10, "00:45")),
        ("g4", G(9, "20:15"), [off(P['rouvres'], 0, 300), off(P['mareuil'], 1200, 300), (E, 8600)], D(10, "00:30")),
        ("g16", G(9, "20:30"), [off(P['thury'], 1200, -600), off(P['mareuil'], 2600, 2300), (E, 10000)], D(10, "01:00")),
        ("g7", G(9, "21:00"), [off(P['antilly'], 500, 0), off(P['thury'], 600, 600), off(P['ferte_milon'], -600, 0), (E, 12600)], D(10, "03:30")),
        ("g18", G(9, "20:15"), [off(P['bargny'], 300, 0), off(P['cuvergnon'], 0, 2000), (4300, N)], D(10, "01:45")),
        ("g17", G(9, "20:15"), [off(P['levignen'], 1600, 1000), (1200, N)], D(9, "21:45")),
        ("g6", G(9, "20:15"), [off(P['boissy'], 600, 1800), off(P['levignen'], -600, 1500), (-900, N)], D(10, "00:00")),
        ("g4cd", G(9, "20:15"), [off(P['ormoy'], 900, 1000), (-5000, N)], D(9, "21:45")),
        ("glep", G(9, "20:15"), [off(P['baron'], 800, 2500), (-13600, N)], D(9, "21:45"))):
    go(id, t0, t1, pts, h=heading(pts[-2] if len(pts) > 1 else last(id), pts[-1]))
    hide(id, plus(t1, 1))
for id in ("f61", "f7a", "f7b", "f62", "f5cd", "f3cd", "f14", "f63", "r350", "f56", "f55", "f45", "z2", "fmar", "f8", "b11", "b10", "b19"):
    if carried(id, "state") not in ("hidden", "line", "column"): at(id, D(9, "18:00"), state="line")

# ==== 10 September: daybreak, the pursuit on both sides of the Ourcq [every place is inferred] ====
go("f63", D(10, "05:35"), D(10, "07:45"), [off(P['vincy'], -300, 0)], h=80)
go("f56", D(10, "05:35"), D(10, "07:45"), [off(P['etrepilly'], 600, 500), off(P['trocy'], 200, 300)], h=80)
go("f14", D(10, "05:35"), D(10, "07:45"), [off(P['acy'], 0, 400)], h=75)
go("f45", D(10, "05:35"), D(10, "07:45"), [off(P['varreddes'], 400, 200)], h=90)
go("f61", D(10, "05:35"), D(10, "07:45"), [off(P['vsg'], -800, 200)], h=70)
go("f7a", D(10, "05:35"), D(10, "07:45"), [off(P['nanteuil'], 2600, 700)], h=70)
go("f3cd", D(10, "05:35"), D(10, "07:00"), [off(P['levignen'], -600, -500)], h=70)

# ---- strengths: each unit's losses fall evenly over their span ----
def pose(id, t):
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
# the figures the note gives
assert lost("z2", D(8, "00:00")) - lost("z2", D(7, "19:00")) == BASE["z2"][6] // 2, "half the 2nd Zouaves fell at Etrepilly"
assert sum(lost(id, END) for id in BASE if BASE[id][1] == "german") < 13254, "less than the First Army's 13,254 for 1 to 10 September"
assert BASE["fmar"][6] == 4300, "the Moroccan brigade was about 4,300"
assert lost("fmar", D(8, "00:00")) > BASE["fmar"][6] // 3, "losses enough that its two regiments were merged"
assert BASE["g7r"][6] + BASE["g22r"][6] == 24000, "Gronau's corps was 24,000"
assert BASE["g5"][6] == 10000, "the 5th Division brought about 10,000 men"
assert set(KEYS) == set(BASE), set(KEYS) ^ set(BASE)
BUSY = {"skirmish", "firing", "charge", "retreat", "rout"}
for id in KEYS: assert state_at(id, END) not in BUSY, (id, state_at(id, END), "a last key busy holds time-lapse to the end")

# ---- assemble and check ----
for id in KEYS:
    if carried(id, "state") != "hidden" and sec(KEYS[id][-1]["t"]) < sec(END): KEYS[id].append(K(END, last(id)))
TOP = {"infantry": 5, "cavalry": 12}  # km/h, the fastest any leg may go: a column of foot on a good road, horse at the trot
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
    state, wet = None, []
    for k in ks:
        state = k.get("state", state)
        if not (state == "hidden" or on_land((k["x"], k["y"]))): wet.append((k["t"], k["x"], k["y"]))
    assert not wet, (id, wet, "off the map or in the Marne")
    for st in {k["state"] for k in ks if "state" in k} - {"hidden", "column", "rout", "surrender"}:  # sim.js footprint's frontages
        F = (strength0 * 2.5 if st == "skirmish" else strength0 * 1.5 if extra.get("loose") else strength0 / extra.get("ranks", 2) * (1.0 if type == "cavalry" else 0.7))
        assert F <= 3200, (id, st, f"{F:.0f} m wide: wider than a 1914 division's front")
    units.append(dict(id=id, side=side, name=name, short=short, commander=commander, type=type, strength=strength0, keys=ks, **extra))
for f in features:
    if f.get("type") == "smoke": assert on_land(f["at"]), (f.get("name"), f["at"])

# ---- chapters: (time, title, text, camera centre, metres across, playback speed, when) ----
# `when` holds the clock time the sources record, French time. Quotation marks only round words the note quotes.
CHAPTERS = [
    (D(5, "09:00"), "The flank guard", "Saturday 5 September 1914. Kluck's First Army is south of the Marne, chasing the French and the British. Only Gronau's IV Reserve Corps, 24,000 men, is left north of the river as a flank guard facing Paris. At 10 by German clocks, 9 by French ones, it is halted on the Marcilly–Chambry line, the 22nd Reserve Division leading, with the 4th Cavalry Division scouting to Oissery. From the west comes Maunoury's Sixth Army out of Paris, to strike that flank and cross the Ourcq. Lamaze's group marches east: the 56th Reserve Division toward Saint-Soupplets, the 55th toward Monthyon, Ditte's Moroccan Brigade toward Neufmontiers. Whether Kluck can turn his army round in time to save that flank, and what he must leave uncovered to do it, is the question of the next five days.", (-6500, -6000), 16000, 120, None),
    (D(5, "12:00"), "Exactly at noon", "'EXACTLY at noon on Saturday, September 5', Perris writes, Lamaze's divisions come under fire from guns and machine guns hidden near the Dammartin–Meaux road, Gronau's guns on Monthyon hill. A German account has the guns open at 12, without saying by which clock. The 5th Battalion of the 276th, in the 55th Reserve Division, was 'settling down to its midday meal'. In about two and a half hours it lost 250 men 'out of a short thousand'. Its 19th Company lost its officers and about 100 men. Among them was Lieutenant Charles Péguy, killed in a field near the Iverny crossroads.", (-9000, -7000), 7000, 60, "noon"),
    (D(5, "13:00"), "Penchard", "Attacking from the Chauconin–Neufmontiers line, the Moroccan Brigade takes Penchard about noon. With Monthyon not taken on its left, it cannot stay, and goes back. The 55th's attack on Monthyon fails. At Saint-Soupplets the fighting is inconclusive. Further north, off this view, the 4th Cavalry Division beats off an attack about Ognes and Brégy. Gronau's attack pushes the French back along his whole front, and he stops his pursuit on the Cuisy–Iverny line.", (-7500, -7000), 9000, 120, None),
    (D(5, "18:30"), "Behind the Thérouanne", "About 6, in a German account that does not give its clock, the Germans are back in Neufmontiers and Chauconin, which they pillage and partly burn. Then at dusk Gronau gives up the ground he has won and goes back east, behind the Thérouanne, to the line La Ramée–Gué-à-Tresmes. The French do not follow. Saint-Soupplets is left at 9 p.m. Lamaze draws back to the Montgé–Charny line, still 9 miles from the Ourcq at Lizy.", (-7000, -5500), 12000, 600, "dusk"),
    (D(6, "03:30"), "Kluck turns", "Sunday 6 September. Kluck was told of the French offensive at 1 o'clock, by an account that does not give its clock. At 3.30, at Coulommiers, south of this map, he orders II Corps back north to the Ourcq. Linsingen's two divisions come up in two columns to cross the Marne at Germigny and Isles-lès-Meldeuses: the 3rd Division by Varreddes, the 4th by Lizy toward Trocy. The hours of their march are not recorded.", (3500, -10000), 14000, 300, "3.30 a.m."),
    (D(6, "08:50"), "Saint-Soupplets and Monthyon", "At daybreak the 56th walks into Saint-Soupplets and goes on to Gesvres, Forfry and Oissery; Monthyon, abandoned by the Germans, is taken at 9. On the left Vautier's VII Corps attacks the ridges of the Multien from the north-west: the 14th Division by Silly-le-Long toward Bouillancy, while the 63rd Reserve Division takes Brégy. On the right the Moroccans, with Zouaves of Drude's 45th Division, take back Neufmontiers in the morning and then Penchard.", (-6500, -2500), 17000, 120, None),
    (D(6, "15:00"), "Barcy", "Barcy, a German division's headquarters on the 4th, is taken in the morning by troops coming from Monthyon, and it changes hands three times during the day. The 246th loses nearly twenty officers, its colonel among them; the 289th attacks three times. A German account has Gronau counter-attack between Chambry and Barcy about 4; read as German time, as this map reads it, that is 3 by French clocks. The 56th takes Marcilly in the afternoon, and Gronau's line is back at Étrépilly. In the south the Moroccans and Zouaves have taken Chambry and failed at the Varreddes ridge, where the 3rd Division has come into line, with II Corps' guns on Trocy.", (-3000, -5000), 7000, 120, None),
    (D(6, "16:00"), "II Corps on the ridge", "In the afternoon VII Corps, at Bouillancy and Puisieux, runs into II Corps, just up from the Marne. The 14th Division makes for Acy and Étavigny and is pushed back toward Bouillancy; the 63rd reaches Fosse-Martin. By evening the French are halted on the line Chambry, Acy-en-Multien, Étavigny.", (0, 2000), 13000, 300, None),
    (D(7, "06:00"), "The German line", "Monday 7 September. IV Corps recrossed the Marne yesterday and marched through the night. Kluck's line now runs from Antilly to Varreddes, longer than this view holds, in groups under Linsingen: in the north Sixt von Armin, with the 7th Division, the 4th and the 16th Brigade, on Antilly–Acy-en-Multien; in the centre Gronau, with the 8th Division and the 7th Reserve, on Vincy-Manœuvre; in the south Trossel, with the 22nd Reserve and the 3rd Division, on Trocy–Varreddes. VII Corps attacks again and takes Étavigny and Acy, then II Corps' counter-attack drives it back.", (1000, 1500), 17000, 300, None),
    (D(7, "11:12"), "Linsingen attacks", "At 12.15 by German clocks, 11.15 by French ones, Linsingen's attack goes in across the line Antilly–Acy–Trocy. The German right drives the French back through Bas-Bouillancy, and the 22nd Reserve Division takes Étrépilly. Colonel Nivelle runs five batteries of the 5th Artillery forward and fires into the German columns. South of this view the Moroccans have taken Hill 107 and been driven back to Chambry; so many fall that later in September their two regiments are merged into one.", (1000, 2000), 11000, 60, "11.15 a.m."),
    (D(7, "12:00"), "The 61st at Nanteuil", "At midday the 61st Reserve Division of Ebener's group detrains at Nanteuil-le-Haudouin, on Maunoury's open left. It meets Armin's 7th Division and is pushed back toward Villers-Saint-Genest. The 5th Cavalry Division rides toward Betz and Acy and is driven back to Macquelines. By evening the 14th Division has been pushed beyond the Gergogne.", (-3000, 8000), 12000, 300, None),
    (D(7, "19:57"), "Étrépilly at night", "At 8 in the evening the 2nd Zouaves, coming from Barcy, and the 350th attack Étrépilly. The Zouaves take the village with the bayonet and reach its cemetery. Lieutenant-Colonel Dubujadoux is killed; three quarters of the Zouaves' officers and half the men fall. The 350th takes two guns and holds on until about 10, then goes back over the Thérouanne. The Germans keep the village. The moon, past full, rises later in the night.", (-1300, -4500), 5000, 120, "8 p.m."),
    (D(7, "23:00"), "The taxis", "Paris sends the 7th Division to Maunoury's left. A hundred cabs are ready, and '500 more were requisitioned within an hour'. At 6 p.m. they lined up at Gagny; 'each cab was to carry five men, and to do the journey twice', about 6,000 men, and the rest of the division goes by train. The 103rd Infantry is for Nanteuil and the 104th for Silly-le-Long, and the division is in place at dawn. They come in here on the Paris road; where the cabs set them down is not recorded. Another count has about 600 taxis.", (-11500, 4500), 12000, 300, None),
    (D(8, "07:45"), "Toward Betz", "Tuesday 8 September. At dawn German airmen report new French columns from Nanteuil toward Betz; the sources do not name them. The 61st takes its start positions at 8 and attacks toward Betz. Bridoux takes over the cavalry corps from Sordet at 9. In the centre the 63rd nears the road from Acy to Étrépilly at 10.30.", (-2500, 7500), 12000, 120, None),
    (D(8, "08:14"), "III Corps", "Kluck sends III Corps in. At 9.15 German time the 5th Division is sent through Cocherel toward Trocy against a French breakthrough, but most of it is pinned at Lizy by attacks from the south. The 6th Division, about 10,000 men and 108 guns, has made a forced march of 35 km; its vanguard is at Varinfroy, and from 9.45 German time its guns are at Villers-les-Potées, north of Antilly and of this view. IX Corps left south of Château-Thierry at 2 in the morning, German time, its right column for La Ferté-Milon.", (9600, -900), 10000, 120, "8.15 a.m."),
    (D(8, "11:00"), "The British at the Marne", "In the south-east corner the British come down to the Marne. At 6 the 12th Brigade of Pulteney's III Corps advances on Jouarre and the 19th on Signy-Signets; by about 11 the 19th's leading battalion is on the ridge above the river. Across the Marne, Marwitz's cavalry corps guards Kluck's left flank; the sources do not name the Germans at La Ferté. By dark the 2/Essex and 2/Inniskilling Fusiliers are in the south part of La Ferté-sous-Jouarre.", (12500, -14000), 8000, 300, None),
    (D(8, "16:00"), "Betz", "At 4 in the afternoon the French 153rd leaves Betz, and by the afternoon the Germans are in Betz and Thury-en-Valois; the sources do not say which units, so the map draws none there. The 6th Division comes on from Varinfroy toward Cuvergnon, north of Antilly.", (-500, 8500), 10000, 120, None),
    (D(8, "18:00"), "Silly-le-Long", "At 6 a German attack on Silly-le-Long is beaten off by a regiment of the 7th Division, and the 61st falls back to the line from Nanteuil to Bouillancy. The 61st 'particularly distinguished itself on the evening of the 8th', the Michelin guide says, at Montrolles. North of Antilly the 6th Division is in action at Cuvergnon, and IX Corps is marching up from Château-Thierry. Kluck's order for the 9th: Quast is to make an enveloping attack from the wooded country north of Cuvergnon toward Nanteuil. To Moltke: 'The decision will be obtained tomorrow by an enveloping attack by General von Quast.'", (-5000, 7500), 15000, 600, None),
    (D(9, "05:00"), "Quast", "Wednesday 9 September. By 5 the Germans have left Bargny and Betz, and Boëlle, commanding IV Corps, organises his defence. Quast's group comes south-west: on its right the 6th Division and the 4th Cavalry Division through the Bois du Roi, south of Crépy-en-Valois, with IX Corps' 17th and 18th Divisions beside them, as this map draws it. Lepel's brigade, up from Brussels, reaches Baron, in the French rear, 'before meeting any opposition'.", (-3500, 11500), 15000, 300, None),
    (D(9, "12:00"), "Hentsch", "At 10.20 German time Marwitz reported 'a strong force of British infantry' crossing the Marne at Nanteuil and Charly, east of this map. About noon Hentsch, the supreme command's envoy, reaches Kluck's headquarters at Mareuil: at 11.30 in Herwig's account, at 1 in a German one. In Moltke's name he orders the retreat. At 2 by German clocks Kluck orders the withdrawal, the left wing first, and Quast, in the west of the map, is to stop. At 11.35 the 5th Division, south of this view, was sent east toward Dhuisy.", (6000, 9000), 10000, 120, None),
    (D(9, "13:00"), "Lévignen", "Quast's attack goes on. At 1 the Germans attack south of the Bois du Roi, take Lévignen and push back the 3rd Cavalry Division; until 2 by German clocks Kluck has it 'still making good progress'. In the afternoon the 61st gives up Villers-Saint-Genest, Boissy and Fresnoy, and Nanteuil is lost and taken back. At 11.45 Boëlle moved his headquarters to Chèvreville; at 3.45 he orders his men to hold at all costs. The French keep Silly-le-Long and Le Plessis-Belleville.", (-4500, 10000), 12000, 120, None),
    (D(9, "14:27"), "Over the weir", "At La Ferté-sous-Jouarre, about 2.30 the Germans leave the approaches to the bridges. The 1/Rifle Brigade crosses over the weir behind two battalions of the 12th Brigade, and the 12th pushes on into the loop of the river by Chamigny. Repairs to the bridges begin at 4 or later, and the ferrying is not done until 9 at night. The British are over the Marne behind Kluck's left.", (14000, -12800), 5000, 120, "2.30 p.m."),
    (D(9, "19:00"), "Under cover of night", "Kluck's evening order sends the army north-east, east of the Ourcq below La Ferté-Milon, Armin on the right and Quast to his west, and Lepel back toward Compiègne. Rear guards are to hold, and the bridges of the upper Ourcq are to be blown. In the afternoon airmen saw 'long enemy convoys, followed by troop columns of all arms', and Étrépilly, Trocy and Varreddes are empty. At 5 Maunoury reported Kluck 'retiring north-eastward'. Under cover of night all but the rear guards go.", (5000, 4000), 28000, 600, None),
    (D(10, "05:30"), "The pursuit", "Thursday 10 September. The French losses at the Ourcq are not found in the sources read; Kluck's First Army lost 13,254 men from 1 to 10 September. Across the whole Marne front the French lost about 250,000, the British 12,733 and the Germans 298,000. At daybreak the French, 'too weary', find the Germans gone, and the pursuit begins at once on both banks of the Ourcq. The 62nd Reserve Division's brigades are at Ève, Le Plessis-Belleville and Dammartin. Kluck turned in time to hold his flank, but he has broken off the battle and his army is gone north-east. Maunoury's order of the day: 'The 6th Army has supported for five full days, without interruption or slackening'.", (0, 0), 34000, 120, "daybreak"),
]
# Each chapter as the narrator speaks it (docs/specs/narration.md, Period scripts): the same facts in the prose of a
# staff communiqué or a correspondent's dispatch of 1914 to 1918, numbers written as they are said.
# Chapters whose line waits for the line before to end, so it is not cut off (docs/specs/narration.md, The line and
# its chapter). Their title and caption wait with it; the map does not.
JOINED = set()
# Chapters whose script is cut to fit its time on screen: it may leave a fact out, never add one.
BRIEF = set()

NARRATION = {
    "The flank guard": "On the fifth of September, nineteen fourteen, Kluck's First Army was south of the Marne, in pursuit of the French and the British. To guard its flank toward Paris it had left one corps north of the river: Gronau's Fourth Reserve Corps, twenty-four thousand men. Out of Paris, from the west, came Maunoury's Sixth Army, to strike that flank and cross the Ourcq. To meet it, Kluck would have to turn his army about, and leave something uncovered in the turning.",
    "Exactly at noon": "Exactly at noon, Lamaze's divisions came under fire from guns and machine guns hidden on Monthyon hill. They were Gronau's. The Fifth Battalion of the Two Hundred and Seventy-sixth was settling down to its midday meal; in about two and a half hours it lost two hundred and fifty men out of a short thousand. Among them was Lieutenant Charles Péguy, killed in a field near the Iverny crossroads.",
    "Penchard": "The Moroccan Brigade took Penchard about noon. But Monthyon, on its left, was not taken, and the brigade could not stay: the Fifty-fifth Reserve Division's attack on Monthyon had failed. Gronau pressed the French back along his whole front.",
    "Behind the Thérouanne": "At dusk Gronau gave up the ground he had won, and went back east behind the Thérouanne. The French did not follow. Lamaze drew back, still nine miles from the Ourcq.",
    "Kluck turns": "At half past three on the morning of the sixth, Kluck ordered the Second Corps back north to the Ourcq. He had begun to turn his army. Linsingen's two divisions came up in two columns, to cross the Marne at Germigny and at Isles-lès-Meldeuses.",
    "Saint-Soupplets and Monthyon": "The French came on. At daybreak the Fifty-sixth Reserve Division walked into Saint-Soupplets, and Monthyon, abandoned by the Germans, was taken at nine. On the left, Vautier's Seventh Corps attacked the ridges of the Multien from the north-west. On the right the Moroccans and the Zouaves took back Neufmontiers, and then Penchard.",
    "Barcy": "Barcy changed hands three times in the day. The Two Hundred and Forty-sixth Regiment lost nearly twenty officers there, its colonel among them. By afternoon Gronau's line was back at Étrépilly.",
    "II Corps on the ridge": "Then the French met the corps Kluck had turned. At Bouillancy and Puisieux the Seventh Corps ran into the Second Corps, just up from the Marne, and was pushed back. By evening the French were halted on the line from Chambry to Étavigny.",
    "The German line": "The Fourth Corps, too, had recrossed the Marne, and marched through the night. By the morning of the seventh Kluck's line ran from Antilly to Varreddes, in groups under Linsingen. The Seventh Corps attacked again and took Étavigny and Acy; the Second Corps drove it back.",
    "Linsingen attacks": "At a quarter past eleven Linsingen's attack went in. The German right drove the French back through Bas-Bouillancy, and the Twenty-second Reserve Division took Étrépilly. Colonel Nivelle ran five batteries of the Fifth Artillery forward, and fired into the German columns.",
    "The 61st at Nanteuil": "At midday the Sixty-first Reserve Division detrained at Nanteuil-le-Haudouin, on Maunoury's open left. It met Armin's Seventh Division, and was pushed back toward Villers-Saint-Genest. By evening the Fourteenth Division had been driven beyond the Gergogne.",
    "Étrépilly at night": "At eight in the evening the Second Zouaves and the Three Hundred and Fiftieth attacked Étrépilly. The Zouaves took the village with the bayonet, and reached its cemetery. Lieutenant-Colonel Dubujadoux was killed; three quarters of the Zouaves' officers and half the men fell. By about ten the Three Hundred and Fiftieth was back over the Thérouanne, and the Germans kept the village.",
    "The taxis": "That evening Paris sent the Seventh Division to Maunoury's left. A hundred cabs were ready, and five hundred more were requisitioned within an hour. At six they lined up at Gagny. Each cab was to carry five men and make the journey twice: about six thousand men. The rest of the division went by train, and at dawn it was in place.",
    "Toward Betz": "At dawn on the eighth, German airmen reported new French columns coming from Nanteuil toward Betz. The Sixty-first attacked toward Betz at eight; in the centre the Sixty-third neared the road from Acy to Étrépilly.",
    "III Corps": "Kluck sent in the Third Corps as well. Its Sixth Division had made a forced march of thirty-five kilometres, and its vanguard was at Varinfroy. The Ninth Corps was on the road behind it. Corps by corps, Kluck was bringing his army north to the Ourcq.",
    "The British at the Marne": "In the south-east, on the side Kluck had thinned to fight on the Ourcq, the British came down to the Marne. At six the Twelfth Brigade, of Pulteney's Third Corps, advanced on Jouarre. By dark two of its battalions were in the south part of La Ferté-sous-Jouarre. Across the river, Marwitz's cavalry guarded Kluck's left.",
    "Betz": "At four in the afternoon the French Hundred and Fifty-third left Betz, and the Germans came into it. The Sixth Division pressed on toward Cuvergnon.",
    "Silly-le-Long": "At six a German attack upon Silly-le-Long was beaten off by a regiment of the Seventh Division, and the Sixty-first fell back to the line from Nanteuil to Bouillancy. Kluck's order for the ninth was an enveloping attack toward Nanteuil. He told Moltke: 'The decision will be obtained tomorrow by an enveloping attack by General von Quast.'",
    "Quast": "On the morning of the ninth Quast's group came on south-west, through the Bois du Roi. Lepel's brigade, up from Brussels, reached Baron, in the French rear, before meeting any opposition. Boëlle, commanding the Fourth Corps, organised his defence.",
    "Hentsch": "That morning Marwitz had reported a strong force of British infantry crossing the Marne. About noon Hentsch, the supreme command's envoy, reached Kluck's headquarters at Mareuil, and in Moltke's name ordered the retreat. At one o'clock Kluck gave the order. Quast was to stop.",
    "Lévignen": "Until that order came, Quast's attack made good progress. The Germans took Lévignen and pushed back the Third Cavalry Division; Nanteuil was lost and taken back. At a quarter to four Boëlle ordered his men to hold at all costs. They kept Silly-le-Long and Le Plessis-Belleville.",
    "Over the weir": "At La Ferté-sous-Jouarre, about half past two, the Germans left the approaches to the bridges. The First Battalion of the Rifle Brigade crossed over the weir, and the Twelfth Brigade pushed on into the loop of the river by Chamigny. The ferrying went on until nine at night. The British were over the Marne, behind Kluck's left.",
    "Under cover of night": "At five Maunoury reported Kluck retiring north-eastward. Kluck's evening order sent the army north-east, beyond the Ourcq; rear guards were to hold, and the bridges of the upper Ourcq were to be blown. Under cover of night all but the rear guards went.",
    "The pursuit": "At daybreak on the tenth the weary French found the Germans gone, and the pursuit began at once on both banks of the Ourcq. Maunoury's order of the day said the Sixth Army had endured five full days, without interruption or slackening. Kluck had turned in time to hold his flank. But he had broken off the battle, and his army was marching north-east, away from Paris.",
}
assert set(NARRATION) == {c[1] for c in CHAPTERS}, "every chapter has a narration script, and no script lacks a chapter"
# Cues (ADR-0038): words of a chapter's line tied to the moment of the action they name, a sound, or both, in the order
# they are spoken. `at` is the words, and the cue's moment is the first of them. `t` is the time of the action, a key of
# `unit` above: while the line is read, the clock follows the voice to it. `sound` says what is heard, and `take` is the
# library take that stands in for it until Dave auditions it.
# Moved to the narrator's order, all reconstructed (sources, "Placed by inference"): the 55th's attack on Monthyon and
# its failure (5th, 12:45 to 13:06), the Moroccans' and the 56th's falling back (13:04, 13:12), Lamaze's pullback (19:40);
# on the 6th the 63rd at Brégy (09:10), the Moroccans into Penchard (09:20), the third change at Barcy (15:02), the 14th and
# II Corps at Acy (15:40 to 17:30); on the 7th the 14th's attack and repulse (06:20 to 08:10), the 63rd's (06:40), the 14th
# through Bas-Bouillancy (11:19), the 22nd Reserve into Étrépilly (11:30), the 61st's march, meeting and repulse (12:08 to
# 15:15), the 14th over the Gergogne (15:25), the Zouaves from east of Barcy to the cemetery (20:28), the 350th's return (21:25), the cabs
# (23:05); on the 8th the 63rd's advance (08:08), the British into La Ferté (11:20 to 14:00), Marwitz's fire (14:30), the
# 6th Division's last leg (16:05), Silly-le-Long and the 61st's falling back (18:05, 18:15); on the 9th Quast's start
# (05:10), Lepel at Baron (06:10), Lévignen (13:00 to 13:28), Nanteuil (13:40), the crossings at La Ferté (14:30 to 15:00);
# on the 10th the pursuit (05:35). Six chapters start a few minutes off their hour, so a cue is not on their first frame.
def cue(at_, t=None, unit=None, state=None, sound=None, take=None, shift=None):
    c = dict(at=at_, t=fmt(sec(t)) if t else None, unit=unit, state=state, sound=sound, take=f"great-war/{take}.m4a" if take else None, shift=shift)
    return {k: v for k, v in c.items() if v is not None}
CUES = {
    "Exactly at noon": [cue("came under fire", D(5, "12:00:30"), "g7r", "firing", sound="German field guns opening from Monthyon hill", take="gun-1"),
                        cue("machine guns", sound="German machine guns, hidden, firing into the French", take="mg-1"),
                        cue("it lost", D(5, "12:05"), "f55", "firing")],
    "Penchard": [cue("could not stay", D(5, "13:04"), "fmar", "retreat"), cue("had failed", D(5, "13:06"), "f55", "retreat"),
                 cue("pressed the French back", D(5, "13:12"), "f56", "retreat")],
    "Behind the Thérouanne": [cue("gave up the ground", D(5, "18:40"), "g7r", "column"), cue("went back east", D(5, "19:20"), "g22r", "column"),
                              cue("Lamaze drew back", D(5, "19:40"), "f55", "column")],
    "Kluck turns": [cue("came up in two columns", D(6, "04:00"), "g4", "column"), cue("at Germigny", D(6, "04:30"), "g3", "column")],
    "Saint-Soupplets and Monthyon": [cue("taken at nine", D(6, "09:00"), "f55", "line"), cue("attacked the ridges", D(6, "09:10"), "f63", "charge"),
                                     cue("then Penchard", D(6, "09:50"), "fmar", "line")],
    "Barcy": [cue("changed hands", D(6, "15:02"), "f55", "charge")],
    "II Corps on the ridge": [cue("ran into the Second Corps", D(6, "16:20"), "f14", "firing"), cue("was pushed back", D(6, "16:50"), "f14", "retreat"),
                              cue("were halted", D(6, "17:30"), "f14", "line")],
    "The German line": [cue("attacked again", D(7, "06:40"), "f63", "charge"), cue("took Étavigny and Acy", D(7, "07:00"), "f14", "firing"),
                        cue("drove it back", D(7, "07:20"), "f14", "retreat")],
    "Linsingen attacks": [cue("went in", D(7, "11:15"), "g4", "charge"), cue("drove the French back", D(7, "11:19"), "f14", "retreat"),
                          cue("took Étrépilly", D(7, "11:30"), "g22r", "firing"),
                          cue("fired into the German columns", sound="French field guns firing fast into columns in the open", take="gun-4")],
    "The 61st at Nanteuil": [cue("detrained", D(7, "12:08"), "f61", "column"), cue("met Armin's Seventh Division", D(7, "13:30"), "g7", "charge"),
                             cue("was pushed back", D(7, "14:00"), "f61", "retreat"), cue("had been driven", D(7, "15:25"), "f14", "retreat")],
    "Étrépilly at night": [cue("attacked Étrépilly", D(7, "20:00"), "z2", "charge"), cue("reached its cemetery", D(7, "20:28"), "z2", "firing"),
                           cue("was back over the Thérouanne", D(7, "21:25"), "r350", "retreat"), cue("kept the village", D(7, "21:45"), "z2", "retreat")],
    "The taxis": [cue("sent the Seventh Division", D(7, "23:05"), "f7a", "column"), cue("in place", D(8, "04:00"), "f7a", "line")],
    "Toward Betz": [cue("German airmen", sound="a German biplane passing over", take="air-2"),
                    cue("attacked toward Betz", D(8, "08:00"), "f61", "charge"), cue("neared the road", D(8, "08:08"), "f63", "charge")],
    "III Corps": [cue("sent in the Third Corps", D(8, "08:15"), "g5", "column"), cue("vanguard was at Varinfroy", D(8, "08:45"), "g6", "line")],
    "The British at the Marne": [cue("came down to the Marne", D(8, "11:20"), "b12", "column"), cue("were in the south part", D(8, "14:00"), "b12", "line"),
                                 cue("guarded Kluck's left", D(8, "14:30"), "gmar", "firing")],
    "Betz": [cue("pressed on toward Cuvergnon", D(8, "16:05"), "g6", "column")],
    "Silly-le-Long": [cue("was beaten off", D(8, "18:05"), "f7b", "firing", sound="French rifle fire beating off an attack", take="volley-17"),
                      cue("fell back", D(8, "18:15"), "f61", "retreat")],
    "Quast": [cue("came on south-west", D(9, "05:10"), "g6", "column"), cue("reached Baron", D(9, "06:10"), "glep", "line")],
    "Lévignen": [cue("made good progress", D(9, "13:15"), "g6", "charge"), cue("took Lévignen", D(9, "13:25"), "g17", "firing"),
                 cue("pushed back the Third", D(9, "13:28"), "f3cd", "retreat"), cue("Nanteuil was lost", D(9, "13:40"), "f7a", "retreat")],
    "Over the weir": [cue("left the approaches", D(9, "14:30"), "gmar", "retreat"), cue("crossed over the weir", D(9, "14:55"), "b11", "column"),
                      cue("pushed on", D(9, "15:00"), "b12", "column")],
    "Under cover of night": [cue("sent the army", G(9, "20:15"), "g8", "column"), cue("all but the rear guards went", G(9, "21:00"), "g7", "column")],
    "The pursuit": [cue("the pursuit began", D(10, "05:35"), "f56", "column")],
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

OUTCOME = {"result": "French and British victory: Kluck broke off the battle and the First Army withdrew north-east in the night of 9 September", "losses": [
    ["french", "Not found for the Ourcq. The 5th Battalion of the 276th lost 250 of a short thousand on the 5th; the 2nd Zouaves three quarters of their officers and half their men at Étrépilly on the 7th; the Moroccan Brigade so many that its two regiments were merged. The whole Marne: about 250,000 French (Clodfelter)."],
    ["british", "Light here. The whole BEF lost under 600 killed and wounded on the 8th; 12,733 for the whole Marne (Clodfelter)."],
    ["german", "Kluck's First Army: 13,254 from 1 to 10 September (Herwig, from the German medical reports). The whole Marne: 298,000 (Clodfelter); Herwig has about 300,000 for all sides."]],
    "note": "Clock times are French time, which was GMT in 1914; German clocks ran an hour ahead, and Kluck's times are converted. Where the sources differ (noon on the 5th, Hentsch's hour, Nanteuil on the 9th), the story says so."}
SOURCES = [
    "Alexander von Kluck, <i>The March on Paris and the Battle of the Marne, 1914</i> (London: Edward Arnold, 1920), chapters III to V: the German orders and their times, the groups of the 7th, Quast's attack and the retreat.",
    "G. H. Perris, <i>The Battle of the Marne</i> (London: Methuen, 1920), chapter VI and pp. 184-189, with its order of battle: noon on the 5th, Péguy and the 276th, Barcy, Nivelle, the taxis and the pursuit. J. E. Edmonds, <i>Military Operations, France and Belgium, 1914</i>, vol. I (London: Macmillan, 1922), chapter XIV: the British III Corps at La Ferté-sous-Jouarre on the 8th and 9th.",
    "Michelin, <i>The Marne Battle-fields (1914)</i> (Clermont-Ferrand, 1917), the Ourcq itinerary: Penchard, Barcy, Chambry, Nogeon, Étrépilly by night, Trocy. All four books were read through summaries with short quotations, so quotations in the story are as those summaries gave them.",
    "Wikipedia, 'Bataille de l'Ourcq (1914)', citing <i>Les Armées françaises dans la Grande Guerre</i> t. I vol. 3; 'Schlacht am Ourcq (1914)', citing the Reichsarchiv, for clock times from both sides; 'First Battle of the Marne' and its order of battle, citing Herwig, <i>The Marne, 1914</i> (2009), and Clodfelter, for strengths, losses and commanders (read 28 November 2026).",
    "Places and ground: OpenStreetMap contributors (ODbL) for the villages, the Marne, the Ourcq, the Thérouanne, the Gergogne and the woods. Roads are drawn straight between the villages they join. Sunrise 5.13 and sunset 6.19 for the 7th from the NOAA formulae, GMT.",
    "Terrain: " + T["source"] + ", 30 m, sampled to 50 m. A surface model: woods stand 20 to 30 m above the fields.",
    "Placed by inference, not from the sources: every unit's strength (a division 11,000 to 13,000, a cavalry division 3,000 to 4,000, a British brigade 3,000, inside the recorded totals); where each division started on the 5th and each corps' road north; the German divisions inside their groups, to about 2 km, IX Corps' roads and hours on the night of the 8th, and its 17th and 18th Divisions in Quast's attack on the 9th; which German unit held La Ferté; the losses between the recorded figures; every move on the 10th. The 45th Division's 2nd Zouaves and the 63rd's 350th are drawn as their own units.",
]

battle = dict(
    id="first-marne", name="The First Marne: the Ourcq", date="1914-09-05", dateText="5 to 10 September 1914",
    place="The Ourcq, between Meaux and Nanteuil-le-Haudouin, Seine-et-Marne and Oise, France",
    origin=dict(lat=LAT0, lon=LON0), extent=2 * HALF_EXTENT, start=START, end=END, sunrise="05:13", sunset="18:19", speed=120, lapse=3600, menPerDot=50,
    water=WATER, terrainExaggeration=2, contourInterval=10, trees=dict(density=0.003), fields=FIELDS, wind=dict(x=0.5, y=0.3),
    view=dict(x=0, y=0, width=2 * HALF_EXTENT),
    sides=dict(french=dict(name="French (Sixth Army, Maunoury)", color="#2f4f9e", light="#7590cc", dark="#182a5c"),
               british=dict(name="British (III Corps, Pulteney)", color="#8a6a3a", light="#bfa070", dark="#4a3818"),
               german=dict(name="Germans (First Army, Kluck)", color="#4a4a42", light="#8c8c80", dark="#22221e")),
    features=features, units=units, events=events, outcome=OUTCOME, sources=SOURCES,
)
battle["sound"] = {"kit": {"french": "fr", "british": "uk", "german": "de"}}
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
