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
    'chamigny': (48.9737, 3.1516), 'sammeron': (48.9470, 3.0799), 'ussy': (48.9551, 3.0708), 'changis': (48.9586, 3.0141),
    'montge': (49.0284, 2.7483), 'charny': (48.9716, 2.7609), 'plessis_e': (49.0081, 2.7838), 'cuisy': (49.0203, 2.7725),
    'marchemoret': (49.0504, 2.7713), 'ormoy': (49.1969, 2.8440), 'rosieres': (49.1883, 2.7792), 'peroy': (49.1623, 2.8476),
    'rosoy': (49.0962, 2.9912), 'rouvres': (49.1103, 3.0249), 'plessis_placy': (49.0557, 2.9896), 'ocquerre': (49.0376, 3.0571),
    'manoeuvre': (49.0679, 2.9595),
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
VILLAGES = [("Meaux", 'meaux', 0, -450), ("Chauconin-Neufmontiers", 'chauconin', 0, -300), ("Penchard", 'penchard', 0, -300),
            ("Monthyon", 'monthyon', 0, -320), ("Saint-Soupplets", 'st_soupplets', 0, 300), ("Iverny", 'iverny', 0, -300),
            ("Villeroy", 'villeroy', 0, -300), ("Barcy", 'barcy', 0, 300), ("Chambry", 'chambry', 0, -300), ("Varreddes", 'varreddes', 0, -300),
            ("Étrépilly", 'etrepilly', 0, -300), ("Trocy", 'trocy', 0, 300), ("Gué-à-Tresmes", 'gue', 0, -300), ("Douy-la-Ramée", 'douy', 0, 300),
            ("Marcilly", 'marcilly', 0, -300), ("Gesvres", 'gesvres', 0, -300), ("Forfry", 'forfry', 0, 300), ("Oissery", 'oissery', 0, -300),
            ("Brégy", 'bregy', 0, 300), ("Ognes", 'ognes', 0, 300), ("Fosse-Martin", 'fosse', 0, -300), ("Nogeon", 'nogeon', 0, 300),
            ("Puisieux", 'puisieux', 0, -300), ("Vincy-Manœuvre", 'vincy', 0, 300), ("Bouillancy", 'bouillancy', 0, -320),
            ("Acy-en-Multien", 'acy', 0, -300), ("Étavigny", 'etavigny', 0, 300), ("Antilly", 'antilly', 0, -300), ("Betz", 'betz', 0, 300),
            ("Thury-en-Valois", 'thury', 0, 300), ("Cuvergnon", 'cuvergnon', 0, 300), ("Varinfroy", 'varinfroy', 0, -300),
            ("Macquelines", 'macquelines', 0, 300), ("Villers-Saint-Genest", 'vsg', 0, -300), ("Boissy-Fresnoy", 'boissy', 0, 300),
            ("Lévignen", 'levignen', 0, 300), ("Bargny", 'bargny', 0, 300), ("Nanteuil-le-Haudouin", 'nanteuil', 0, 350),
            ("Silly-le-Long", 'silly', 0, -300), ("Le Plessis-Belleville", 'plessis_b', 0, -300), ("Chèvreville", 'chevreville', 0, -300),
            ("Baron", 'baron', 0, 300), ("Lizy-sur-Ourcq", 'lizy', 0, -350), ("Congis", 'congis', 0, -300), ("Isles-lès-Meldeuses", 'isles', 0, -300),
            ("Germigny-l'Évêque", 'germigny', 0, 300), ("Trilport", 'trilport', 0, 330), ("Cocherel", 'cocherel', 0, 300),
            ("May-en-Multien", 'may', 0, 300), ("Crouy-sur-Ourcq", 'crouy', 0, 300), ("Mareuil-sur-Ourcq", 'mareuil', 0, 300),
            ("La Ferté-Milon", 'ferte_milon', 0, 300), ("Vendrest", 'vendrest', 0, 300), ("La Ferté-sous-Jouarre", 'ferte_j', 0, -700),
            ("Jouarre", 'jouarre', 0, -300), ("Signy-Signets", 'signy', 0, -300), ("Chamigny", 'chamigny', 0, 300),
            ("Montgé-en-Goële", 'montge', 0, 300), ("Charny", 'charny', 0, -300), ("Le Plessis-l'Évêque", 'plessis_e', 0, -300),
            ("Cuisy", 'cuisy', 0, 300), ("Marchémoret", 'marchemoret', 0, 300), ("Ormoy-Villers", 'ormoy', 0, 300),
            ("Rosières", 'rosieres', 0, 300), ("Péroy-les-Gombries", 'peroy', 0, 300), ("Rosoy-en-Multien", 'rosoy', 0, -300),
            ("Rouvres-en-Multien", 'rouvres', 0, 300), ("Le Plessis-Placy", 'plessis_placy', 0, 300), ("Ocquerre", 'ocquerre', 0, 300)]
features += [label(n, P[k], dx=dx, dy=dy) for n, k, dx, dy in VILLAGES]
features += [label("Bois du Roi (about here)", P['bois_du_roi'], dy=600), label("the Multien", (-2600, 3200)),
             label("Monthyon hill", P['monthyon'], dy=700), label("the Marne", (-1500, -13700)), label("the Ourcq", (9600, 4300), rot=-60)]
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
    ("f56", "french", "56th Res. Div.", "56th Reserve Division (V Group of Reserve Divisions, Lamaze)", "Gen. de Dartein", "infantry", 12000, R3),
    ("f55", "french", "55th Res. Div.", "55th Reserve Division (Lamaze's group), with the 276th Regiment, Péguy's, and the 246th and 289th", "Gen. Leguay", "infantry", 12000, R3),
    ("fmar", "french", "Moroccan Bde", "Moroccan Brigade (Lamaze's group)", "Gen. Ditte", "infantry", 4300, {}),
    ("f45", "french", "45th Div.", "45th Division, from Algeria: Zouaves and Algerian tirailleurs (its 90th Brigade was held back at Moussy-le-Neuf, off the map, on the 6th)", "Gen. Drude", "infantry", 9500, R3),
    ("z2", "french", "2nd Zouaves", "2nd Zouaves (45th Division)", "Lt. Col. Dubujadoux", "infantry", 2500, {}),
    ("f14", "french", "14th Div.", "14th Division (VII Corps, Vautier)", "Gen. de Villaret", "infantry", 13000, R3),
    ("f63", "french", "63rd Res. Div.", "63rd Reserve Division (VII Corps)", "Gen. Lombard", "infantry", 10000, R3),
    ("r350", "french", "350th Inf.", "350th Infantry (63rd Reserve Division)", "Gen. Lombard, division", "infantry", 2000, {}),
    ("f61", "french", "61st Res. Div.", "61st Reserve Division (VI Group of Reserve Divisions, Ebener)", "Gen. Deprez", "infantry", 12000, R3),
    ("f62", "french", "62nd Res. Div.", "62nd Reserve Division (Ebener's group), on the fallback line from Le Plessis-Belleville", "Gen. Ganeval", "infantry", 12000, R3),
    ("f7a", "french", "7th Div. (103rd)", "7th Division (IV Corps, Boëlle), the column for Nanteuil with the 103rd Infantry: by taxi, train and lorry", "Gen. de Trentinian", "infantry", 6000, {}),
    ("f7b", "french", "7th Div. (104th)", "7th Division (IV Corps, Boëlle), the column for Silly-le-Long with the 104th Infantry", "Gen. de Trentinian", "infantry", 6000, {}),
    ("f8", "french", "8th Div.", "8th Division (IV Corps, Boëlle)", "Gen. de Lartigue", "infantry", 12000, R3),
    ("f5cd", "french", "5th Cav. Div.", "5th Cavalry Division (Cavalry Corps: Sordet, Bridoux from 9 a.m. on the 8th)", "", "cavalry", 3500, {}),
    ("f3cd", "french", "3rd Cav. Div.", "3rd Cavalry Division (Bridoux's Cavalry Corps)", "", "cavalry", 3500, {}),
    # the British III Corps (Pulteney): the 4th Division (Snow) and the 19th Brigade
    ("b12", "british", "12th Bde", "12th Infantry Brigade, 4th Division: 1/King's Own, 2/Lancashire Fusiliers, 2/Inniskilling Fusiliers, 2/Essex", "Brig. Gen. H. F. M. Wilson", "infantry", 3000, {}),
    ("b11", "british", "11th Bde", "11th Infantry Brigade, 4th Division: 1/Somerset LI, 1/East Lancashire, 1/Hampshire, 1/Rifle Brigade", "Brig. Gen. A. G. Hunter-Weston", "infantry", 3000, {}),
    ("b10", "british", "10th Bde", "10th Infantry Brigade, 4th Division: 1/Warwickshire, 2/Seaforth, 1/Royal Irish Fusiliers, 2/Dublin Fusiliers", "Brig. Gen. J. A. L. Haldane", "infantry", 3000, {}),
    ("b19", "british", "19th Bde", "19th Infantry Brigade (III Corps): 2/Royal Welch Fusiliers, 1/Cameronians, 1/Middlesex, 2/Argylls", "Maj. Gen. L. G. Drummond", "infantry", 3000, {}),
    # the German First Army (Kluck)
    ("g22r", "german", "22nd Res. Div.", "22nd Reserve Division (IV Reserve Corps, Gronau)", "Lt. Gen. Riemann", "infantry", 12000, R3),
    ("g7r", "german", "7th Res. Div.", "7th Reserve Division (IV Reserve Corps, Gronau)", "Lt. Gen. von Schwerin", "infantry", 12000, R3),
    ("g4cd", "german", "4th Cav. Div.", "4th Cavalry Division (II Cavalry Corps), cut up at Néry before the battle", "Lt. Gen. von Garnier", "cavalry", 3000, {}),
    ("g3", "german", "3rd Div.", "3rd Division (II Corps, Linsingen)", "Lt. Gen. von Trossel", "infantry", 11000, R3),
    ("g4", "german", "4th Div.", "4th Division (II Corps, Linsingen)", "Lt. Gen. von Pannewitz", "infantry", 11000, R3),
    ("g7", "german", "7th Div.", "7th Division (IV Corps, Sixt von Armin)", "Lt. Gen. Riedel", "infantry", 11000, R3),
    ("g8", "german", "8th Div.", "8th Division less its 16th Brigade (IV Corps)", "Lt. Gen. Hildebrandt", "infantry", 6000, {}),
    ("g16", "german", "16th Bde", "16th Brigade (8th Division, IV Corps), with the northern group", "", "infantry", 5000, {}),
    ("g5", "german", "5th Div.", "5th Division (III Corps, Lochow)", "Lt. Gen. Wichura", "infantry", 10000, R3),
    ("g6", "german", "6th Div.", "6th Division (III Corps, Lochow)", "Maj. Gen. Herhudt von Rohden", "infantry", 10000, R3),
    ("g17", "german", "17th Div.", "17th Division (IX Corps, Quast)", "Lt. Gen. von Bauer", "infantry", 11000, R3),
    ("g18", "german", "18th Div.", "18th Division (IX Corps, Quast)", "Lt. Gen. von Kluge", "infantry", 11000, R3),
    ("glep", "german", "Lepel's Bde", "43rd Reserve Infantry Brigade, from Brussels", "Maj. Gen. von Lepel", "infantry", 4000, {}),
    ("gmar", "german", "Marwitz's rear guard", "Rear guard on the Marne at La Ferté: II Cavalry Corps, the 2nd and 9th Cavalry Divisions (the unit at the bridges is not named in the sources read)", "Gen. von der Marwitz", "cavalry", 6000, {}),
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
CHAPTERS = []
# ==== CHAPTER CHECKS ====
events = [dict(t=t, title=a, text=b, at=list(at_), view=v, speed=s, **({"when": w} if w else {})) for t, a, b, at_, v, s, w in CHAPTERS]
for e in events:  # without `when` the card speaks the nearest hour (app.js chapterWhen), so it must be near the frame's clock
    s = sec(e["t"]) % 86400; hh = [n % 12 or 12 for n in (int(s // 3600), int(s // 3600) + 1)]; num = re.search(r"\d+", e.get("when", ""))
    assert not num or int(num[0]) in hh, (e["t"], e["when"], "the card's hour is not the frame's")
    assert "when" in e or abs(s - math.floor(s / 3600 + 0.5) * 3600) <= 15 * 60, (e["t"], e["title"], "give it a when")
    assert e["speed"] in (1, 2, 5, 10, 20, 30, 60, 120, 300, 600, 1800, 3600, 7200), (e["title"], e["speed"], "not a speed the menu offers (sim.js SPEEDS)")
    assert on_map(e["at"], 500 if e["view"] < 2 * HALF_EXTENT else -1), (e["title"], e["at"])
assert [sec(e["t"]) for e in events] == sorted(sec(e["t"]) for e in events)

OUTCOME = {"result": "French and British victory: Kluck broke off the battle and the First Army withdrew north-east in the night of 9 September, toward the Aisne", "losses": [
    ["french", "Not found for the Ourcq. The 5th Battalion of the 276th lost 250 of a short thousand on the 5th; the 2nd Zouaves three quarters of their officers and half their men at Étrépilly on the 7th; the Moroccan Brigade so many that its two regiments were merged. The whole Marne: about 250,000 French (Clodfelter)."],
    ["british", "Light here. The whole BEF lost under 600 killed and wounded on the 8th; 12,733 for the whole Marne (Clodfelter), 1,701 in Herwig's count."],
    ["german", "Kluck's First Army: 13,254 from 1 to 10 September (Herwig, from the German medical reports). The whole Marne: 298,000 (Clodfelter); Herwig estimates 67,700 for the five armies from Verdun to Paris."]],
    "note": "Clock times are French time, which was GMT in 1914; German clocks ran an hour ahead, and Kluck's times are converted. Where the sources differ (noon on the 5th, Hentsch's hour, Nanteuil on the 9th), the story says so."}
SOURCES = [
    "Alexander von Kluck, <i>The March on Paris and the Battle of the Marne, 1914</i> (London: Edward Arnold, 1920), chapters III to V: the German orders and their times, the groups of the 7th, Quast's attack and the retreat.",
    "G. H. Perris, <i>The Battle of the Marne</i> (London: Methuen, 1920), chapter VI and pp. 184-189, with its order of battle: noon on the 5th, Péguy and the 276th, Barcy, Nivelle, the taxis and the pursuit. J. E. Edmonds, <i>Military Operations, France and Belgium, 1914</i>, vol. I (London: Macmillan, 1922), chapter XIV: the British III Corps at La Ferté-sous-Jouarre on the 8th and 9th.",
    "Michelin, <i>The Marne Battle-fields (1914)</i> (Clermont-Ferrand, 1917), the Ourcq itinerary: Penchard, Barcy, Chambry, Nogeon, Étrépilly by night, Trocy. All four books were read through summaries with short quotations, so quotations in the story are as those summaries gave them.",
    "Wikipedia, 'Bataille de l'Ourcq (1914)', citing <i>Les Armées françaises dans la Grande Guerre</i> t. I vol. 3; 'Schlacht am Ourcq (1914)', citing the Reichsarchiv, for clock times from both sides; 'First Battle of the Marne' and its order of battle, citing Herwig, <i>The Marne, 1914</i> (2009), and Clodfelter, for strengths, losses and commanders (read 28 November 2026).",
    "Places and ground: OpenStreetMap contributors (ODbL) for the villages, the Marne, the Ourcq, the Thérouanne, the Gergogne and the woods. Roads are drawn straight between the villages they join. Sunrise 5.13 and sunset 6.19 for the 7th from the NOAA formulae, GMT.",
    "Terrain: " + T["source"] + ", 30 m, sampled to 50 m. A surface model: woods stand 20 to 30 m above the fields.",
    "Placed by inference, not from the sources: every unit's strength (a division 11,000 to 13,000, a cavalry division 3,000 to 4,000, a British brigade 3,000, inside the recorded totals); where each division started on the 5th and each corps' road north; the German divisions inside their groups, to about 2 km, and IX Corps' 17th and 18th Divisions in Quast's attack on the 9th; which German unit held La Ferté; the losses between the recorded figures; every move on the 10th. The 45th Division's 2nd Zouaves and the 63rd's 350th are drawn as their own units.",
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
