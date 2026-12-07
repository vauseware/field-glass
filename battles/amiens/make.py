# Builds battles/amiens/battle.json. Run from the repo root: python3 battles/amiens/make.py
# Local metres from 49.8450N 2.6020E (x east, y north), on the Amiens-Chaulnes railway between Marcelcave and Wiencourt,
# the boundary between the Canadian and Australian Corps. The 20 km square holds the whole start line of 8 August 1918
# from the Roye road south of Hourges to the Somme, Villers-Bretonneux, the three objective lines, Le Quesnel and
# Fresnoy, Caix, Harbonnieres and Morcourt on the old Amiens outer line, Vauvillers, Framerville and Proyart where the
# cavalry and the armoured cars raided, and north of the Somme Sailly-Laurette, Malard Wood and the Chipilly spur.
# Every fact is from the research note on issue #204. Its anchors are OpenStreetMap nodes and wood polygons, kept here
# in latitude and longitude and converted once. Its lines are traced from the texts, not from a trench map, to 400 or
# 500 m, so every line is labelled "about here". The rivers, roads, ponds and woods are OpenStreetMap's (osm.json, from
# fetch_osm.py; ODbL). Clock times are British summer time (GMT+1), which French summer time matched; German clocks
# read an hour later, and the German times the note gives are used as the note gives them, good to an hour.
import json, math, re
HERE = "battles/amiens/"
LAT0, LON0 = 49.8450, 2.6020
KX, KY = 111320 * math.cos(math.radians(LAT0)), 111320  # tools/fetch_terrain.py's metres per degree
def M(lat, lon): return (round((lon - LON0) * KX), round((lat - LAT0) * KY))
HALF_EXTENT = 10000
WATER = 0  # the DEM's lowest cell is 19 m: the Somme, its canal and its ponds are drawn from OpenStreetMap

# ---- terrain ----
T = json.load(open(HERE + "terrain.json"))
COLS, SP = T["cols"], T["spacing"]; HALF = COLS * SP / 2
assert abs(HALF - HALF_EXTENT) < 1, "terrain.json is not the battle's extent"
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

# ---- OpenStreetMap (ODbL): the rivers, the Somme's ponds, the roads and the railway, and the woods as 100 m cells ----
O = json.load(open(HERE + "osm.json"))
WATERS = {"La Somme": "the Somme", "La Somme Canalisée": "the Somme canal", "Luce": "the Luce", "Avre": "the Avre",
          "Ancre": "the Ancre", "L'Ancre": "the Ancre"}
RIVERS = [(WATERS[r["name"]], [tuple(p) for p in r["pts"]]) for r in O["rivers"] if r["name"] in WATERS]
def band(line, w):  # a river as a strip `w` metres either side of its line
    def side(s):
        out = []
        for i, p in enumerate(line):
            a, b = line[max(i - 1, 0)], line[min(i + 1, len(line) - 1)]; L = math.dist(a, b) or 1
            out.append((round(p[0] - s * w * (b[1] - a[1]) / L), round(p[1] + s * w * (b[0] - a[0]) / L)))
        return out
    return [list(p) for p in side(1) + side(-1)[::-1]]
SOMME = [pts for nm, pts in RIVERS if nm in ("the Somme", "the Somme canal")]
WET = [band(l, 22) for l in SOMME]  # the river and the canal, each about 40 m wide [INF]
PONDS = [[tuple(p) for p in r] for r in O["ponds"]]
def seg_near(a, b, p):
    dx, dy = b[0] - a[0], b[1] - a[1]; L2 = dx * dx + dy * dy or 1
    f = max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L2)); return (a[0] + f * dx, a[1] + f * dy)
def dist_to(lines, p): return min(math.dist(p, seg_near(a, b, p)) for l in lines for a, b in zip(l, l[1:]))
def on_land(p): return on_map(p) and dist_to(SOMME, p) > 60 and not any(inside(*p, r) for r in PONDS)
def chain(runs):  # join a road's runs end to end where they meet
    runs = [list(map(tuple, r)) for r in runs]; out = []
    while runs:
        cur = runs.pop(0); grown = True
        while grown:
            grown = False
            for i, r in enumerate(runs):
                if math.dist(cur[-1], r[0]) < 6: cur += r[1:]
                elif math.dist(cur[-1], r[-1]) < 6: cur += r[::-1][1:]
                elif math.dist(cur[0], r[-1]) < 6: cur = r[:-1] + cur
                elif math.dist(cur[0], r[0]) < 6: cur = r[::-1][:-1] + cur
                else: continue
                runs.pop(i); grown = True; break
        out.append(cur)
    return out
ROADS = {}
for r in O["roads"]:
    if r["cls"] == "rail" and r["name"] != "Ligne d'Amiens à Laon": continue  # the note draws the Amiens-Chaulnes line only
    ROADS.setdefault("rail" if r["cls"] == "rail" else r["ref"] or r["name"] or "-", []).append(r["pts"])
ROADS = {k: chain(v) for k, v in ROADS.items()}
ROMAN, ROYE, RAIL = max(ROADS["D 1029"], key=len), max(ROADS["D 934"], key=len), max(ROADS["rail"], key=len)

# ---- places (WGS84), from the note's anchor table (section 1.2) ----
PLACES = {
    'villers_b': (49.86809, 2.51838), 'vb_station': (49.86278, 2.52132), 'aus_memorial': (49.88696, 2.51278),
    'cachy': (49.85163, 2.47911), 'domart': (49.82083, 2.48168), 'hourges': (49.81335, 2.50115),
    'thennes': (49.80862, 2.46429), 'hangard': (49.82246, 2.51120), 'hangard_w': (49.83887, 2.50325),
    'hangard_e': (49.84010, 2.51469), 'hangard_cem': (49.83685, 2.50786), 'morgemont': (49.84197, 2.53179),
    'demuin': (49.81938, 2.53544), 'aubercourt': (49.82621, 2.54631), 'ignaucourt': (49.82538, 2.57227),
    'cayeux': (49.82100, 2.59934), 'caix': (49.81677, 2.64626), 'marcelcave': (49.84829, 2.57400),
    'marcelcave_st': (49.85315, 2.58252), 'memorial19': (49.85473, 2.56827), 'wiencourt': (49.84596, 2.61168),
    'guillaucourt': (49.84245, 2.62879), 'harbonnieres': (49.84726, 2.67064), 'vauvillers': (49.84838, 2.70404),
    'framerville': (49.86255, 2.71525), 'proyart': (49.88693, 2.70637), 'rosieres': (49.81301, 2.70203),
    'vrely': (49.79861, 2.69366), 'beaufort': (49.77585, 2.66964), 'warvillers': (49.77990, 2.68669),
    'le_quesnel': (49.77744, 2.62479), 'quesnel_memorial': (49.77577, 2.61017), 'fresnoy': (49.77242, 2.58520),
    'beaucourt': (49.79339, 2.58613), 'beaucourt_wood': (49.79479, 2.60482), 'mezieres': (49.78740, 2.55506),
    'villers_e': (49.78639, 2.53664), 'wheelbarrow': (49.79207, 2.55103), 'moreuil_wood': (49.78555, 2.49270),
    'xxxi_monument': (49.77998, 2.50170), 'warfusee': (49.87160, 2.58563), 'lamotte': (49.87193, 2.60568),
    'bayonvillers': (49.86038, 2.62697), 'le_hamel': (49.90008, 2.57119), 'corps_memorial': (49.89842, 2.58106),
    'cerisy': (49.90573, 2.63911), 'morcourt': (49.89302, 2.65003), 'mericourt': (49.90609, 2.67390),
    'chipilly': (49.90849, 2.64992), 'sailly_laurette': (49.91222, 2.60671), 'sailly_le_sec': (49.92076, 2.58275),
    # [DERIVED] in the note, from the texts, at 200 m or worse: drawn "about here"
    'domart_bridge': (49.8172, 2.4925), 'courcelles': (49.8190, 2.5470), 'la_flaque': (49.8715, 2.6920),
    'cayeux_wood': (49.80395, 2.63807), 'hamon_wood': (49.80654, 2.53568), 'rifle_wood': (49.80640, 2.50974),
    'accroche': (49.88720, 2.57989), 'malard': (49.92097, 2.63798), 'celestins': (49.9180, 2.6531),
    'gressaire': (49.92596, 2.65399), 'buchanan': (49.86714, 2.66573), 'pieuret': (49.84550, 2.59739),
    'white_house': (49.7970, 2.5660), 'card_copse': (49.8590, 2.5560),
}
P = {k: M(*v) for k, v in PLACES.items()}
def off(p, dx, dy): return (round(p[0] + dx), round(p[1] + dy))
RAILGUN = (6300, 700)  # [DERIVED] east of the old Amiens line between Harbonnieres and Vauvillers, about 500 m

# ---- the lines (section 1.3), south to north, traced from the texts to 400 or 500 m ----
def LL(*pts): return [M(a, b) for a, b in pts]
BRIT_FRONT = LL((49.8060, 2.5010), (49.8125, 2.5065), (49.8185, 2.5080), (49.8260, 2.5010), (49.8330, 2.5000), (49.8390, 2.5030),
                (49.8480, 2.5180), (49.8600, 2.5400), (49.8700, 2.5530), (49.8870, 2.5690), (49.8990, 2.5870), (49.9110, 2.5920))
BRIT_FRONT_N = LL((49.9110, 2.5920), (49.9200, 2.5990), (49.9300, 2.6070))  # the III Corps, north of the Somme
GER_FRONT = LL((49.8040, 2.5060), (49.8110, 2.5110), (49.8190, 2.5140), (49.8260, 2.5090), (49.8330, 2.5080), (49.8400, 2.5110),
               (49.8490, 2.5250), (49.8595, 2.5470), (49.8700, 2.5600), (49.8870, 2.5760), (49.8990, 2.5930), (49.9110, 2.5980))
GER_FRONT_N = LL((49.9110, 2.5980), (49.9200, 2.6050), (49.9300, 2.6130))
INNER = LL((49.8520, 2.5650), (49.8600, 2.5720), (49.8710, 2.5780), (49.8800, 2.5830))
GREEN = LL((49.8000, 2.5400), (49.8060, 2.5420), (49.8190, 2.5510), (49.8260, 2.5590), (49.8360, 2.5720), (49.8460, 2.5860),
           (49.8510, 2.5880), (49.8580, 2.5960), (49.8710, 2.6120), (49.8850, 2.6200), (49.9000, 2.6280), (49.9070, 2.6300))
RED = LL((49.7860, 2.5610), (49.7970, 2.5670), (49.8100, 2.5850), (49.8190, 2.5970), (49.8260, 2.6220), (49.8330, 2.6400),
         (49.8430, 2.6420), (49.8480, 2.6430), (49.8600, 2.6560), (49.8755, 2.6650), (49.8900, 2.6620), (49.8990, 2.6600))
BLUE = LL((49.7550, 2.6160), (49.7770, 2.6370), (49.7900, 2.6430), (49.8040, 2.6500), (49.8170, 2.6590), (49.8320, 2.6680),
          (49.8470, 2.6820), (49.8700, 2.6840), (49.8880, 2.6810), (49.9000, 2.6770))
def clip_line(pts):  # the part of a line inside the frame, cut at the edge
    out = []
    for a, b in zip(pts, pts[1:]):
        if on_map(a): out.append(a)
        if on_map(a) != on_map(b):
            f = next(f / 100 for f in range(101) if on_map((a[0] + f / 100 * (b[0] - a[0]), a[1] + f / 100 * (b[1] - a[1]))) != on_map(a))
            out.append((round(a[0] + f * (b[0] - a[0])), round(a[1] + f * (b[1] - a[1]))))
    if on_map(pts[-1]): out.append(pts[-1])
    return out
BLUE = clip_line(BLUE)
def near_on(line, p): return min((seg_near(a, b, p) for a, b in zip(line, line[1:])), key=lambda q: math.dist(p, q))
def snap(line, p, back=0, h=None):  # the point of a line nearest p, `back` metres behind it on heading h
    q = near_on(line, p)
    if back and h is not None: q = (q[0] - back * math.sin(math.radians(h)), q[1] - back * math.cos(math.radians(h)))
    return (round(q[0]), round(q[1]))

# ---- fields: the open ground between the woods, in farm-sized parcels that take their own furrows (after the Somme) ----
CELL = O["cell"]; NC = 2 * HALF_EXTENT // CELL
WOODED = {(i, j) for j, row in enumerate(O["woods"]) for a, b in row for i in range(a, b)}  # j counts rows from the south
def hashf(i, j, s=0): return ((i * 73856093 ^ j * 19349663 ^ s * 83492791) & 0xffff) / 0xffff
PARCEL = 1800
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
        out.append(dp(r[:k + 1], 60)[:-1] + dp(r[k:] + [r[0]], 60)[:-1])
    return out
cells = {}
for j in range(NC):
    for i in range(NC):
        if (i, j) not in WOODED: cells.setdefault(parcel(-HALF_EXTENT + (i + 0.5) * CELL, -HALF_EXTENT + (j + 0.5) * CELL), set()).add((i, j))
FIELDS = []
for key in sorted(cells):
    rs = rings(cells[key]); outer = [r for r in rs if area(r) > 40000]
    for o in outer:
        for hole in (r for r in rs if area(r) < -30000 and inside(*r[0], o)):  # bridged in, so even-odd and non-zero fills both leave it out
            k = min(range(len(o)), key=lambda n: math.hypot(o[n][0] - hole[0][0], o[n][1] - hole[0][1]))
            o[:] = o[:k + 1] + hole + [hole[0]] + o[k:]
        FIELDS.append([(round(x), round(y)) for x, y in o])

# ---- features ----
def label(name, p, dy=0, dx=0, **kw): return dict(name=name, at=[round(p[0] + dx), round(p[1] + dy)], **kw)
def rd(pts, name="", **kw): return dict(type="road", name=name, pts=[list(map(round, p)) for p in pts], **kw)
def ang(line, p):  # a label's rotation along a line near p, kept upright
    a, b = min(zip(line, line[1:]), key=lambda s: math.dist(p, seg_near(s[0], s[1], p)))
    r = math.degrees(math.atan2(-(b[1] - a[1]), b[0] - a[0]))
    return round((r + 90) % 180 - 90)
features = [dict(type="water", poly=w) for w in WET] + [dict(type="water", poly=[list(p) for p in r]) for r in PONDS]
features += [dict(type="creek", name=nm, pts=[list(p) for p in pts]) for nm, pts in RIVERS]
for k, runs in sorted(ROADS.items()):
    for r in runs:
        if k == "D 1029": features.append(rd(r, "the Roman road, Amiens to St. Quentin"))
        elif k == "D 934": features.append(rd(r, "the Amiens-Roye road"))
        elif k == "rail": features.append(rd(r, "the Amiens-Chaulnes railway"))
        else: features.append(rd(r))
TRENCHES = [("British front line at zero (about here)", BRIT_FRONT), ("British front line at zero (about here)", BRIT_FRONT_N),
            ("German front line (about here)", GER_FRONT), ("German front line (about here)", GER_FRONT_N),
            ("the inner Amiens defence line, old French trenches (about here)", INNER),
            ("the old Amiens outer defence line, the Blue Line (about here)", BLUE)]
features += [dict(type="trench", name=n, pts=[list(p) for p in pts]) for n, pts in TRENCHES]
VILLAGES = [("Villers-Bretonneux", 'villers_b', 0, 300), ("Cachy", 'cachy', 0, 220), ("Domart-sur-la-Luce", 'domart', 0, 260),
            ("Hourges", 'hourges', -150, -220), ("Thennes", 'thennes', 0, -220), ("Hangard", 'hangard', 0, 220),
            ("Démuin", 'demuin', 0, -220), ("Aubercourt", 'aubercourt', 0, 220), ("Ignaucourt", 'ignaucourt', 0, 220),
            ("Cayeux-en-Santerre", 'cayeux', 0, -240), ("Caix", 'caix', 0, -220), ("Marcelcave", 'marcelcave', 0, -240),
            ("Wiencourt-l'Équipée", 'wiencourt', 0, 220), ("Guillaucourt", 'guillaucourt', 0, -220), ("Harbonnières", 'harbonnieres', 0, -260),
            ("Vauvillers", 'vauvillers', 0, -220), ("Framerville", 'framerville', 0, 240), ("Proyart", 'proyart', 0, 240),
            ("Rosières-en-Santerre", 'rosieres', 0, -260), ("Vrély", 'vrely', 0, -220), ("Beaufort-en-Santerre", 'beaufort', 0, -240),
            ("Warvillers", 'warvillers', 0, -220), ("Le Quesnel", 'le_quesnel', 0, -240), ("Fresnoy-en-Chaussée", 'fresnoy', 0, -240),
            ("Beaucourt-en-Santerre", 'beaucourt', 0, -240), ("Mézières-en-Santerre", 'mezieres', 0, -240), ("Villers-aux-Érables", 'villers_e', 0, -240),
            ("Warfusée", 'warfusee', 0, 240), ("Lamotte", 'lamotte', 0, 240), ("Bayonvillers", 'bayonvillers', 0, -220),
            ("Le Hamel", 'le_hamel', 0, 240), ("Cerisy", 'cerisy', -100, -230), ("Morcourt", 'morcourt', 0, -230),
            ("Méricourt-sur-Somme", 'mericourt', 400, 0), ("Chipilly", 'chipilly', 260, 120), ("Sailly-Laurette", 'sailly_laurette', 0, 240),
            ("Sailly-le-Sec", 'sailly_le_sec', 0, 240)]
features += [label(n, P[k], dx=dx, dy=dy) for n, k, dx, dy in VILLAGES]
WOODS = [("Hangard Wood", 'hangard_w', 0, 230), ("Morgemont Wood", 'morgemont', 0, 230), ("Moreuil Wood", 'moreuil_wood', 0, 330),
         ("Wheelbarrow Wood", 'wheelbarrow', 0, -230), ("Beaucourt Wood", 'beaucourt_wood', 0, 300)]
ABOUT = [("Domart bridge (about here)", 'domart_bridge', 0, -200), ("Courcelles (about here)", 'courcelles', 0, -220), ("La Flaque (about here)", 'la_flaque', 0, 220),
         ("Cayeux Wood (about here)", 'cayeux_wood', 0, -280), ("Hamon Wood (about here)", 'hamon_wood', 0, -260), ("Rifle Wood (about here)", 'rifle_wood', 0, -260),
         ("Accroche Wood (about here)", 'accroche', 0, -230), ("Malard Wood (about here)", 'malard', 0, 260), ("Célestins Wood (about here)", 'celestins', 300, 0),
         ("Gressaire Wood (about here)", 'gressaire', 0, 300), ("Buchanan Wood (about here)", 'buchanan', 0, -250), ("Pieuret Wood (about here)", 'pieuret', 0, -230),
         ("the White House (about here)", 'white_house', 0, 220), ("Card Copse (about here)", 'card_copse', 0, 220)]
features += [label(n, P[k], dx=dx, dy=dy) for n, k, dx, dy in WOODS + ABOUT]
features += [label("the Australian National Memorial (modern)", P['aus_memorial'], dy=230), label("the Luce", (-5600, -2450), rot=ang([tuple(p) for nm, l in RIVERS if nm == "the Luce" for p in l], (-5600, -2700))),
             label("the Somme", (-3400, 7350)), label("the Somme", (6800, 8150)), label("the Chipilly spur", (4350, 7250), rot=-80),
             label("Gailly Ridge (about here)", (-700, 5050), rot=-55), label("the Cerisy valley (about here)", (450, 4700), rot=-60),
             label("the Morcourt valley (about here)", (4450, 4500), rot=-80), label("the Roman road", (-4600, 2900), rot=ang(ROMAN, (-4600, 2700))),
             label("the Amiens-Roye road", (-5400, -4300), rot=ang(ROYE, (-5000, -4400))), label("the Amiens-Chaulnes railway", (1800, 50), rot=ang(RAIL, (1800, -150))),
             label("the Green Line, first objective (about here)", (-2300, -1300), rot=ang(GREEN, (-2300, -1300))),
             label("the Green Line, first objective (about here)", (1150, 4000), rot=ang(GREEN, (1150, 4000))),
             label("the Red Line, second objective (about here)", (-1500, -4200), rot=ang(RED, (-1500, -4200))),
             label("the Red Line, second objective (about here)", (3700, 1400), rot=ang(RED, (3700, 1400)))]
bad = [(f.get("name"), f["at"]) for f in features if "at" in f and not (on_land(f["at"]) and on_map(f["at"], 100))]
assert not bad, (bad, "labels off the map or in the Somme")
for f in features:
    for p in f.get("pts", []): assert on_map(p, -1), (f.get("name"), p, "a line off the map")

# ---- order of battle: (id, side, short, name, commander, type, strength, extra) ----
# Strengths are the note's (section 2): men on the books from Bean's July averages, a Canadian brigade 4,200, an
# Australian brigade 3,200 (2,400 with three battalions), a British brigade 2,800; a cavalry brigade 1,500 [GK]. German
# regiments are the note's figures or its inferences. An armor unit counts vehicles. Artillery draws one gun for each
# battery the note names.
OOB = [
    # the Canadian Corps (Currie), right to left
    ("c9", "canadian", "9th Canadian", "9th Canadian Infantry Brigade (3rd Division, Lipsett): the 43rd, 116th and 58th Battalions, the 52nd in support", "Br.-Gen. D. M. Ormond", "infantry", 4200, {}),
    ("c8", "canadian", "8th Canadian", "8th Canadian Infantry Brigade (3rd Division): the 1st and 2nd Canadian Mounted Rifles", "Br.-Gen. D. C. Draper", "infantry", 2100, {}),
    ("c7", "canadian", "7th Canadian", "7th Canadian Infantry Brigade (3rd Division): the Royal Canadian Regiment, the 42nd and the 49th", "Br.-Gen. H. M. Dyer", "infantry", 4200, {}),
    ("c3", "canadian", "3rd Canadian", "3rd Canadian Infantry Brigade (1st Division, Macdonell): the 16th, 13th and 14th Battalions; the 15th and the 5th in support", "Br.-Gen. G. S. Tuxford", "infantry", 5250, {}),
    ("c1", "canadian", "1st Canadian", "1st Canadian Infantry Brigade (1st Division): the 2nd, 4th and 3rd Battalions", "Br.-Gen. W. A. Griesbach", "infantry", 4200, {}),
    ("c2", "canadian", "2nd Canadian", "2nd Canadian Infantry Brigade (1st Division): the 7th and 10th Battalions", "Br.-Gen. F. O. W. Loomis", "infantry", 3150, {}),
    ("c4", "canadian", "4th Canadian", "4th Canadian Infantry Brigade (2nd Division, Burstall): the 18th and 19th Battalions, the 21st and 20th in support", "Br.-Gen. R. Rennie", "infantry", 4200, {}),
    ("c5", "canadian", "5th Canadian", "5th Canadian Infantry Brigade (2nd Division): the 26th and 24th Battalions", "Br.-Gen. J. M. Ross", "infantry", 4200, {}),
    ("c6", "canadian", "6th Canadian", "6th Canadian Infantry Brigade (2nd Division): the 31st and 29th Battalions", "Br.-Gen. A. H. Bell", "infantry", 4200, {}),
    ("c11", "canadian", "11th Canadian", "11th Canadian Infantry Brigade (4th Division, Watson): the 54th, 102nd and 75th Battalions", "Br.-Gen. V. W. Odlum", "infantry", 4200, {}),
    ("c12", "canadian", "12th Canadian", "12th Canadian Infantry Brigade (4th Division): the 78th, 38th and 72nd Battalions", "Br.-Gen. J. H. MacBrien", "infantry", 4200, {}),
    ("c10", "canadian", "10th Canadian", "10th Canadian Infantry Brigade (4th Division), in reserve and not engaged", "Br.-Gen. R. J. F. Hayter", "infantry", 4200, {}),
    ("cif", "canadian", "Independent Force", "Canadian Independent Force: two motor machine gun brigades, the Corps Cyclist Battalion and 6-inch mortars on lorries (strength not found; drawn as 1,000)", "Br.-Gen. R. Brutinel", "infantry", 1000, {}),
    # the Australian Corps (Monash), right to left
    ("a7", "australian", "7th Australian", "7th Australian Infantry Brigade (2nd Division, Rosenthal): the 26th, 28th and 27th Battalions", "Br.-Gen. E. A. Wisdom", "infantry", 3200, {}),
    ("a5", "australian", "5th Australian", "5th Australian Infantry Brigade (2nd Division): the 19th and 20th, then the 17th and 18th Battalions", "Br.-Gen. E. F. Martin", "infantry", 3200, {}),
    ("a9", "australian", "9th Australian", "9th Australian Infantry Brigade (3rd Division, Gellibrand): the 33rd and 35th Battalions, the 34th mopping up", "Lt.-Col. J. E. C. Lord (acting)", "infantry", 2400, {}),
    ("a11", "australian", "11th Australian", "11th Australian Infantry Brigade (3rd Division): the 44th, then the 41st, and the 42nd on the flats", "Br.-Gen. J. H. Cannan", "infantry", 3200, {}),
    ("a15", "australian", "15th Australian", "15th Australian Infantry Brigade (5th Division, Hobbs): the 57th and 59th Battalions, the 60th and 58th in support", "Br.-Gen. H. E. Elliott", "infantry", 3200, {}),
    ("a8", "australian", "8th Australian", "8th Australian Infantry Brigade (5th Division): the 31st and 30th Battalions, the 32nd and 29th", "Br.-Gen. E. Tivey", "infantry", 3200, {}),
    ("a12", "australian", "12th Australian", "12th Australian Infantry Brigade (4th Division, Sinclair-Maclagan) less the 48th: the 46th and 45th Battalions", "Br.-Gen. R. L. Leane", "infantry", 1600, {}),
    ("a48", "australian", "48th Battalion", "48th Battalion A.I.F. (12th Brigade)", "Lt.-Col. Perry", "infantry", 800, {}),
    ("a4", "australian", "4th Australian", "4th Australian Infantry Brigade (4th Division): the 13th and 14th Battalions", "Br.-Gen. C. H. Brand (Bean; Edmonds names E. A. Drake-Brockman)", "infantry", 1600, {}),
    ("a15b", "australian", "15th Battalion", "15th Battalion A.I.F. (4th Brigade)", "", "infantry", 800, {}),
    ("a16", "australian", "16th Battalion", "16th Battalion A.I.F. (4th Brigade)", "", "infantry", 800, {}),
    ("a1", "australian", "1st Australian", "1st Australian Infantry Brigade (1st Division, Glasgow), the 4th Division's reserve", "", "infantry", 3200, {}),
    # the III Corps (Butler), its part on the map, north of the Somme
    ("b2_10", "british", "2/10th London", "2/10th Battalion, London Regiment (175th Brigade, 58th Division)", "", "infantry", 940, {}),
    ("b174", "british", "174th Brigade", "174th Brigade (58th Division, Ramsay): the 6th and 7th London, the 8th in reserve", "Br.-Gen. A. Maxwell", "infantry", 2800, {}),
    ("b173", "british", "173rd Brigade", "173rd Brigade (58th Division): the 3rd and 2/4th London, the 2/2nd in reserve", "Br.-Gen. C. E. Corkran", "infantry", 2800, {}),
    ("b175", "british", "175th Brigade", "175th Brigade (58th Division) less the 2/10th London", "Br.-Gen. W. Maxwell-Scott", "infantry", 1900, {}),
    ("b36", "british", "36th Brigade", "36th Brigade (12th Division, lent to the 18th): the 7th Royal Sussex and 9th Royal Fusiliers, the 5th Royal Berkshire in reserve", "Br.-Gen. C. S. Owen", "infantry", 2800, {}),
    ("b53", "british", "53rd Brigade", "53rd Brigade (18th Division, Lee): the 10th Essex, 7th Royal West Kent and 8th Royal Berkshire", "Br.-Gen. M. G. H. Barker", "infantry", 2800, {}),
    # the Cavalry Corps (Kavanagh)
    ("kcdn", "british", "Canadian Cavalry", "Canadian Cavalry Brigade (3rd Cavalry Division, Harman): the Royal Canadian Dragoons, Lord Strathcona's Horse, the Fort Garry Horse", "Br.-Gen. R. W. Paterson", "cavalry", 1500, {}),
    ("k7", "british", "7th Cavalry", "7th Cavalry Brigade (3rd Cavalry Division): the 7th Dragoon Guards, 6th Inniskilling Dragoons, 17th Lancers", "Lt.-Col. E. Paterson (acting)", "cavalry", 1500, {}),
    ("k6", "british", "6th Cavalry", "6th Cavalry Brigade (3rd Cavalry Division): the 1st Royal Dragoons and two more regiments", "Lt.-Col. F. H. D. C. Whitmore (acting)", "cavalry", 1500, {}),
    ("k9", "british", "9th Cavalry", "9th Cavalry Brigade (1st Cavalry Division, Mullens): the 15th and 19th Hussars and one more regiment", "Br.-Gen. D'A. Legard", "cavalry", 1500, {}),
    ("kbays", "british", "Queen's Bays", "1st Cavalry Brigade (1st Cavalry Division): the Queen's Bays and the 11th Hussars", "Br.-Gen. H. S. Sewell", "cavalry", 1000, {}),
    ("k5dg", "british", "5th Dragoon Guards", "5th Dragoon Guards (1st Cavalry Brigade)", "", "cavalry", 500, {}),
    ("k2", "british", "2nd Cavalry", "2nd Cavalry Brigade (1st Cavalry Division)", "Br.-Gen. A. Lawson", "cavalry", 1500, {}),
    # tanks (Tank Corps: IV Tank Brigade with the Canadians, V with the Australians), whippets and armoured cars
    ("t5b", "british", "5th Tanks, B Coy", "B Company, 5th Tank Battalion: Mark V, 13 less the section of four that went with the French (not drawn)", "", "armor", 9, {}),
    ("t5a", "british", "5th Tanks, A Coy", "A Company, 5th Tank Battalion: Mark V", "", "armor", 14, {}),
    ("t5c", "british", "5th Tanks, C Coy", "C Company, 5th Tank Battalion: Mark V", "", "armor", 14, {}),
    ("t4", "british", "4th Tanks", "B and C Companies, 4th Tank Battalion: Mark V", "", "armor", 28, {}),
    ("t14", "british", "14th Tanks", "A and B Companies, 14th Tank Battalion: Mark V", "", "armor", 17, {}),
    ("t14b", "british", "14th Tanks, 2nd echelon", "14th Tank Battalion, second echelon: Mark V", "", "armor", 20, {}),
    ("t1a", "british", "1st Tanks, A Coy", "A Company, 1st Tank Battalion: Mark V*, carrying machine-gunners", "", "armor", 10, {}),
    ("t1b", "british", "1st Tanks, B and C", "B and C Companies, 1st Tank Battalion: Mark V*, carrying machine-gunners", "", "armor", 20, {}),
    ("t2", "british", "2nd Tanks", "2nd Tank Battalion: Mark V", "", "armor", 24, {}),
    ("t13", "british", "13th Tanks", "13th Tank Battalion: Mark V", "", "armor", 24, {}),
    ("tw15", "british", "2nd wave tanks", "2nd and 13th Tank Battalions, second wave, with the 15th Brigade: Mark V", "", "armor", 12, {}),
    ("tw8", "british", "2nd wave tanks", "2nd and 13th Tank Battalions, second wave, with the 8th Brigade: Mark V", "", "armor", 12, {}),
    ("t8", "british", "8th Tanks", "8th Tank Battalion: Mark V, with the 12th Brigade and the 13th and 14th Battalions", "", "armor", 18, {}),
    ("t8b", "british", "8th Tanks", "8th Tank Battalion: the Mark V with the 15th Battalion", "", "armor", 6, {}),
    ("t15a", "british", "15th Tanks", "15th Tank Battalion, the half with the 5th Australian Division: Mark V*", "", "armor", 18, {}),
    ("t15b", "british", "15th Tanks", "15th Tank Battalion: the nine Mark V* for the 48th Battalion", "", "armor", 9, {}),
    ("t15c", "british", "15th Tanks", "15th Tank Battalion: the eight Mark V* for the 16th Battalion", "", "armor", 8, {}),
    ("t10c", "british", "10th Tanks, C Coy", "C Company, 10th Tank Battalion: Mark V", "", "armor", 12, {}),
    ("t10ab", "british", "10th Tanks, A and B", "A and B Companies, 10th Tank Battalion: Mark V", "", "armor", 24, {}),
    ("w3c", "british", "whippets", "3rd (Light) Tank Battalion: the whippets with the Canadian Cavalry Brigade", "", "armor", 14, {}),
    ("w3s", "british", "whippets", "3rd (Light) Tank Battalion: the company with the 7th Cavalry Brigade", "", "armor", 16, {}),
    ("w6c", "british", "nine whippets", "C Company, 6th (Light) Tank Battalion: nine whippets", "", "armor", 9, {}),
    ("w6", "british", "whippets", "6th (Light) Tank Battalion: the whippets with the 1st Cavalry Brigade", "", "armor", 39, {}),
    ("acn", "british", "armoured cars", "17th Armoured Car Battalion: the party for Proyart (two machine guns in two turrets a car)", "", "armor", 8, {}),
    ("acs", "british", "Rollings and Herd", "17th Armoured Car Battalion: the four cars of Lt. Rollings and Lt. Herd, for Framerville", "", "armor", 4, {}),
    # the French First Army (Debeney), XXXI Corps: its part on the map, in outline
    ("f42a", "french", "42nd Division", "French 42nd Division (Deville), its left: regiments and strength not found, drawn in outline", "Gén. Deville", "infantry", 2000, {}),
    ("f42b", "french", "42nd Division", "French 42nd Division (Deville), its right: regiments and strength not found, drawn in outline", "Gén. Deville", "infantry", 2000, {}),
    ("f153", "french", "153rd Division", "French 153rd Division, with two battalions of light tanks: its part on the map, in outline (strength not found)", "", "infantry", 2000, {}),
    # the German Second Army (Marwitz): north of the Somme
    ("g27", "german", "27th Div.", "27th (Württemberg) Division, fresh: a regiment's worth of it, the rest north of the map", "", "infantry", 2400, {}),
    ("g43", "german", "43rd Reserve Division", "43rd Reserve Division (R.I.R. 201, 202, 203): its regiment still in line north of the Somme, the III/137th marching to relieve it at zero", "", "infantry", 500, {}),
    ("g265", "german", "R.I.R. 265", "Reserve Infantry Regiment 265 (108th Division), north of the river since 6 August (strength not found)", "", "infantry", 1000, {}),
    ("gspur", "german", "the guns on the spur", "The batteries north of the Somme: the 8th Battery of F.A.R. 13 and at least eight more by Chipilly (one gun drawn for each; men not found)", "", "artillery", 400, dict(guns=8)),
    # south of the Somme: the line divisions, north to south
    ("g97", "german", "III/97th", "III Battalion, I.R. 97 (108th Division), in line on 1,200 yards (strength not found)", "", "infantry", 300, {}),
    ("g97s", "german", "I.R. 97", "I.R. 97 (108th Division): two companies of the support battalion and its headquarters, and the I/97th's reserve companies by Cerisy (strength not found)", "", "infantry", 400, {}),
    ("g55", "german", "I.R. 55", "Infantry Regiment 55 (13th Division), its forward battalions", "", "infantry", 700, {}),
    ("g13", "german", "I.R. 13", "Infantry Regiment 13 (13th Division), its forward battalions", "", "infantry", 700, {}),
    ("g15", "german", "I.R. 15", "Infantry Regiment 15 (13th Division), its forward battalions", "Maj. von Bila", "infantry", 700, {}),
    ("g55r", "german", "I/55th and III/15th", "The 13th Division's resting battalions I/55th and III/15th", "", "infantry", 570, {}),
    ("g13r", "german", "I/13th and II/203rd", "The I/13th and the II/203rd, the 13th Division's counter-attack battalion, with remnants", "", "infantry", 450, {}),
    ("gmorc", "german", "Morcourt valley batteries", "Thirteen batteries or parts of batteries in the Morcourt valley, with camps (one gun drawn for each; men not found)", "", "artillery", 600, dict(guns=13)),
    ("g152", "german", "I.R. 152", "Infantry Regiment 152 (41st Division), at Warfusée", "", "infantry", 970, {}),
    ("g152r", "german", "II/152nd", "II Battalion, I.R. 152, resting, with a field gun", "", "infantry", 480, {}),
    ("g18", "german", "I.R. 18", "Infantry Regiment 18 (41st Division): the 715 men forward", "", "infantry", 715, {}),
    ("g148", "german", "I.R. 148", "Infantry Regiment 148 (41st Division), south of the railway", "", "infantry", 1000, {}),
    ("gfar79", "german", "F.A.R. 79", "Field Artillery Regiment 79: four batteries in the Cerisy valley between Marcelcave and Warfusée (one gun drawn for each; men not found)", "", "artillery", 300, dict(guns=4)),
    ("g117a", "german", "117th Division", "117th Division, fresh: R.I.R. 11, R.I.R. 22 and I.R. 157 (which held where is not known), the south of its front", "Gen. Hoefer", "infantry", 2400, {}),
    ("g117b", "german", "117th Division", "117th Division, fresh: R.I.R. 11, R.I.R. 22 and I.R. 157 (which held where is not known), the north of its front", "Gen. Hoefer", "infantry", 2400, {}),
    ("g117r", "german", "117th rest battalions", "117th Division: the three resting battalions, two from Harbonnières and one from Guillaucourt", "", "infantry", 2400, {}),
    ("g225a", "german", "225th Division", "225th Division: a battalion of R.I.R. 217 at Hangard", "", "infantry", 800, {}),
    ("g225b", "german", "225th Division", "225th Division (R.I.R. 217, I.R. 373, R.I.R. 18), opposite the Hourges bridgehead", "", "infantry", 800, {}),
    ("g225c", "german", "225th Division", "225th Division, its left, 1,000 yards into the French sector", "", "infantry", 800, {}),
    ("g225s", "german", "225th school", "A scratch force of 500 from the 225th Division's school and transport", "", "infantry", 500, {}),
    ("g14b", "german", "14th Bavarian", "14th Bavarian Division, facing the French (strength not found)", "", "infantry", 800, {}),
    ("g14br", "german", "14th Bavarian rest battalion", "14th Bavarian Division: a resting battalion, driven through Beaucourt by the Canadian cavalry (strength not found)", "", "infantry", 400, {}),
    ("gbell", "german", "Regiment Bellmann", "Regiment Bellmann: the 192nd Division's three resting battalions, and a battalion of the 1st Reserve Division", "", "infantry", 1200, {}),
    ("gbtty", "german", "field battery", "The field battery a thousand yards south of Beaucourt Wood: two guns in corn stooks, two in a sunken road (men not found)", "", "artillery", 100, dict(guns=4)),
    ("grgun", "german", "railway gun", "A railway gun, still firing, in the middle of the broad-gauge one of three trains", "", "artillery", 60, dict(guns=1)),
    # the reserves that came up
    ("g1ra", "german", "1st Reserve Division", "1st Reserve Division (R.I.R. 1, R.I.R. 3, R.I.R. 59): its southern regiment", "", "infantry", 1500, {}),
    ("g1rb", "german", "1st Reserve Division", "1st Reserve Division: its northern regiment", "", "infantry", 1500, {}),
    ("g376", "german", "I and II/376th", "I and II Battalions, I.R. 376 (109th Division)", "", "infantry", 670, {}),
    ("g376c", "german", "III/376th", "III Battalion, I.R. 376 (109th Division)", "", "infantry", 330, {}),
    ("g2gr", "german", "Gren. R. 2", "Grenadier Regiment 2 (109th Division)", "", "infantry", 1000, {}),
    ("g26r", "german", "R.I.R. 26", "Reserve Infantry Regiment 26 (109th Division)", "", "infantry", 1000, {}),
    ("g107a", "german", "107th Division", "107th Division: R.I.R. 227 or 232, by lorry up the Roman road (strength not found)", "", "infantry", 1200, {}),
    ("g107b", "german", "107th Division", "107th Division: R.I.R. 232 or 227 (strength not found)", "", "infantry", 1200, {}),
    ("g243a", "german", "I.R. 478", "I.R. 478 (243rd Division, strength not found)", "", "infantry", 1200, {}),
    ("g243b", "german", "Füs. R. 122", "Füsilier Regiment 122 (243rd Division, strength not found)", "", "infantry", 1200, {}),
    ("g119a", "german", "119th Division", "119th Division: the regiment that counter-attacked (I.R. 46, I.R. 58 or R.I.R. 46; strength not found)", "", "infantry", 1500, {}),
    ("g119b", "german", "119th Division", "119th Division: its other two regiments (strength not found)", "", "infantry", 3000, {}),
]
BASE = {row[0]: row for row in OOB}
assert len(BASE) == len(OOB), "a duplicate unit id"
HEAVY = {id for id, *_ in OOB if id.startswith("t")}  # Mark V and Mark V*, slower than the whippets and the cars
CARS = {"acn", "acs"}  # armoured cars on a road [GK]
WHIPPETS = {"w3c", "w3s", "w6c", "w6"}  # "7 miles an hour" on a road and "not more than half this" across country

# ---- the clock: 8 August 1918, British summer time (GMT+1) ----
def sec(t): h, m, *s = map(int, t.split(':')); return h * 3600 + m * 60 + (s[0] if s else 0)
def fmt(s): s = int(round(s)); return f"{s // 3600:02d}:{s % 3600 // 60:02d}" + (f":{s % 60:02d}" if s % 60 else "")
def plus(t, mins): return fmt(sec(t) + mins * 60)
START, END = "03:30", "21:30"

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
    pts = dense([last(id)] + list(pts), min(1200, max(100, L * 9000 / span)))  # no leg longer than two and a half hours
    pts = [p for i, p in enumerate(pts) if i in (0, len(pts) - 1) or on_land(p)]  # no key in mid-river
    if len(pts) == 1: return at(id, t1, state=state, **({"h": h} if h is not None else {}))
    d = [0]
    for a, b in zip(pts, pts[1:]): d.append(d[-1] + math.dist(a, b))
    ks = [K(fmt(sec(t0) + (sec(t1) - sec(t0)) * d[i] / d[-1]), p, h=heading(p, pts[i + 1]) if i + 1 < len(pts) else heading(pts[i - 1], p)) for i, p in enumerate(pts)]
    ks[0]["state"] = moving; ks[-1]["state"] = state
    if h is not None: ks[-1]["h"] = h
    keys(id, ks)
def advance(id, t0, t1, pts, h, state="line"): go(id, t0, t1, pts, h=h, state=state, moving="line")  # an attack in open order behind the barrage
def fire(id, t0, t1, state="line"): at(id, t0, state="firing"); at(id, t1, state=state)
def charge(id, t0, t1, p, h=None, state="line"): go(id, t0, t1, [p], h=h, state=state, moving="charge")
def fall_back(id, t0, t1, pts, h=None, state="line"): go(id, t0, t1, pts, h=h, state=state, moving="retreat")
def rout(id, t0, t1, pts, h=None, state="line"): go(id, t0, t1, pts, h=h, state=state, moving="rout")
def give_up(id, t, gone=40): at(id, t, state="surrender"); hide(id, plus(t, gone))  # taken prisoner, then marched to the cages
LOSS = {}  # id: [(t0, t1, men)], losses falling evenly over each span
def lose(id, t0, t1, n): LOSS.setdefault(id, []).append((t0, t1, n))
def smoke(what, at_, t0, t1, rate=8, spread=250): features.append(dict(type="smoke", at=list(map(round, at_)), rate=rate, spread=spread, **{"from": t0, "until": t1}))  # `what` is for the reader of this file; a named smoke would print a label
def pose(id, t):
    ks = KEYS[id]; a = max((k for k in ks if sec(k["t"]) <= sec(t)), key=lambda k: sec(k["t"])); b = next((k for k in ks if sec(k["t"]) > sec(t)), None)
    if b is None: return (a["x"], a["y"])
    f = (sec(t) - sec(a["t"])) / (sec(b["t"]) - sec(a["t"])); return (a["x"] + f * (b["x"] - a["x"]), a["y"] + f * (b["y"] - a["y"]))
def h_at(id, t): return next((k["h"] for k in reversed(KEYS[id]) if sec(k["t"]) <= sec(t) and "h" in k), 90)
def state_at(id, t): return next((k["state"] for k in reversed(KEYS[id]) if sec(k["t"]) <= sec(t) and "state" in k), None)
def ahead_of(p, h, d): r = math.radians(h); return (round(p[0] + d * math.sin(r)), round(p[1] + d * math.cos(r)))
def side_of(p, h, d): r = math.radians(h); return (round(p[0] + d * math.cos(r)), round(p[1] - d * math.sin(r)))  # d metres to the right
def escort(tid, iid, t0, t1, ahead=200, right=0, state="line", every=10):  # a tank unit keeps station on its infantry
    times = sorted({sec(k["t"]) for k in KEYS[iid] if sec(t0) < sec(k["t"]) <= sec(t1)} | set(range(sec(t0) + every * 60, sec(t1), every * 60)) | {sec(t1)})
    h = h_at(iid, t1)  # one heading for the offset, so a turn of the infantry does not swing the tanks sideways
    for s in times:
        t = fmt(s); p = side_of(ahead_of(pose(iid, t), h, ahead), h, right)
        if math.dist(p, last(tid)) < 30: at(tid, t, h=h, state=state)
        else: go(tid, KEYS[tid][-1]["t"], t, [p], h=h, state=state, moving=state)
for id in BASE: KEYS[id] = [K(START, (0, 0), h=0, state="hidden")]
W, E, S, N = -HALF_EXTENT + 150, HALF_EXTENT - 150, -HALF_EXTENT + 150, HALF_EXTENT - 150  # just inside each edge

# ==== 3.30 a.m.: where each unit stands ====
# The first wave on the tapes, on the British front line the note traces; the second and third waves behind it, where
# the note says they formed or, where it does not, a kilometre or two back [INF]. The Germans on the front line it
# traces, facing west. Units the note brings up later stay hidden until then.
for id, p, h, st in [
    ("c9", (-7000, -3750), 115, "line"), ("c8", (-7100, -2450), 100, "line"), ("c3", (-7300, -950), 95, "line"), ("c4", (-5480, 920), 125, "line"),
    ("c7", (-8700, -2300), 110, "column"), ("c1", (-8200, -700), 95, "column"), ("c2", (-9200, -300), 95, "column"),
    ("c5", (-6800, 500), 110, "column"), ("c6", (-7300, 1300), 110, "column"),
    ("a7", (-4050, 2250), 120, "line"), ("a5", (-3170, 3450), 115, "line"), ("a9", (-2430, 4650), 115, "line"), ("a11", (-1080, 6300), 110, "line"),
    ("a15", (-5450, 2250), 110, "column"), ("a8", (-5300, 3700), 110, "column"), ("a12", (-4500, 4200), 110, "column"),
    ("a48", (-4800, 4700), 110, "column"), ("a4", (-3800, 5300), 110, "column"), ("a15b", (-3500, 5800), 110, "column"),
    ("a16", (-4100, 5900), 110, "column"), ("a1", (-1900, 6550), 110, "column"),
    ("b2_10", (-650, 7600), 95, "line"), ("b174", (-400, 8150), 95, "line"), ("b36", (-150, 8800), 95, "line"), ("b53", (150, 9400), 95, "line"),
    ("b173", (-1100, 8700), 95, "column"), ("b175", (-1600, 8300), 95, "column"),
    ("t5b", (-7350, -4050), 110, "column"), ("t5a", (-7861, -3095), 120, "column"), ("t5c", (-7600, -2650), 100, "column"),
    ("t4", (-7650, -1000), 95, "column"), ("t14", (-5850, 700), 125, "column"), ("t14b", (-6900, 700), 110, "column"), ("t2", (-4400, 2000), 120, "column"),
    ("t13", (-2750, 4550), 115, "column"), ("tw15", (-5800, 2050), 110, "column"), ("tw8", (-5650, 3500), 110, "column"),
    ("t8", (-4300, 4950), 110, "column"), ("t8b", (-3800, 5650), 110, "column"), ("t15a", (-6200, 2700), 110, "column"),
    ("t15b", (-4900, 5300), 110, "column"), ("t15c", (-4500, 6000), 110, "column"), ("g43", (450, 7700), 270, "line"),
    ("t10c", (-900, 7850), 95, "column"), ("t10ab", (-500, 9100), 95, "column"),
    ("f42a", (-7800, -5200), 100, "line"), ("f42b", (-8100, -6400), 100, "line"),
    ("g27", (1100, 9450), 265, "line"), ("g265", (500, 7950), 280, "line"), ("gspur", (3900, 7700), 230, "line"),
    ("g97", (-350, 6450), 290, "line"), ("g97s", (1800, 6300), 270, "line"), ("g55", (-900, 5600), 295, "line"),
    ("g13", (-1450, 4900), 295, "line"), ("g15", (-2050, 4050), 295, "line"), ("g152", (-2600, 3150), 295, "line"),
    ("g18", (-3550, 1900), 300, "line"), ("g148", (-4700, 950), 305, "line"), ("gfar79", (-1300, 1700), 280, "line"),
    ("g117a", (-6550, -1450), 285, "line"), ("g117b", (-6150, -350), 290, "line"), ("g225a", (-6400, -2550), 280, "line"),
    ("g225b", (-6450, -4000), 300, "line"), ("g225c", (-6900, -5300), 285, "line"), ("g14b", (-7200, -7000), 280, "line"),
    ("g55r", (3400, 4800), 270, "line"), ("gmorc", (4200, 4300), 260, "line"), ("grgun", RAILGUN, 270, "line"),
]: appear(id, START, p, h, st)

# ==== MOVEMENTS ====
# Section 3 of the note. A brigade is drawn as one block at the middle of what its battalions did, so a key is where
# the brigade's weight was, to a few hundred metres. Times the note records are written beside the key; the rest are
# placed between them at a walk [INF].
def along(line, a, b):  # the stretch of a road between the points on it nearest a and b
    def proj(p):
        best = None
        for i, (u, v) in enumerate(zip(line, line[1:])):
            dx, dy = v[0] - u[0], v[1] - u[1]; f = max(0, min(1, ((p[0] - u[0]) * dx + (p[1] - u[1]) * dy) / (dx * dx + dy * dy or 1)))
            q = (u[0] + f * dx, u[1] + f * dy)
            if best is None or math.dist(p, q) < best[0]: best = (math.dist(p, q), i + f, q)
        return best[1], best[2]
    (sa, qa), (sb, qb) = proj(a), proj(b)
    mid = [line[i] for i in range(math.floor(min(sa, sb)) + 1, math.ceil(max(sa, sb)))]
    return [qa] + (mid if sa <= sb else mid[::-1]) + [qb]

# ---- 3.30 to 4.20: the tapes in the mist ----
# About 3.30 a German bombardment fell by the Villers-Bretonneux railway for three-quarters of an hour, covering a raid
# ("Ernte") by I.R. 148 just south of the railway that found the trenches empty: 20 to 30 Australian casualties.
fire("g148", "03:30", "04:15"); lose("a7", "03:30", "04:15", 15); lose("a15", "03:30", "04:15", 10)
fire("g265", "03:40", "03:45")  # 3.40: the second bombardment, north of the Somme, about five minutes
# B Company, 5th Tank Battalion, over the Luce at Thennes by 2.45: three ditched and one gassed on the way up. The tanks
# began to move at 4.08 in second gear.
lose("t5b", "03:35", "04:05", 4)

# ---- 4.20: zero. The Canadian 3rd Division and the French ----
# The 9th Canadian Brigade from the Hourges bridgehead: round the north of Rifle Wood by 5.30, the wood cleared 7.30,
# Hamon Wood and the Green Line by 7.30, the 58th through Demuin by 6.30 and Courcelles by 7.05.
advance("c9", "04:20", "05:30", [(-6800, -3850)], 120); fire("c9", "05:30", "07:10")
advance("c9", "07:10", "07:45", [(-4350, -4000)], 110); lose("c9", "04:30", "07:45", 400)
fire("g225b", "04:25", "07:20"); lose("g225b", "04:25", "07:20", 150); give_up("g225b", "07:30")
# A Company, 5th Tank Battalion, in file on the Roye road at Domart bridge: the last tank hit 150 yards past the bridge
# four minutes after zero; ditched in the swamp, six more hit before Hamon Wood; six remained.
go("t5a", "04:08", "04:24", along(ROYE, P['domart_bridge'], off(P['domart_bridge'], 150, -110)), state="column")
lose("t5a", "04:23", "04:25", 1)
go("t5a", "04:25", "04:50", along(ROYE, off(P['domart_bridge'], 150, -110), P['hourges'])[1:], state="line")
escort("t5a", "c9", "04:50", "07:45", ahead=150, right=500); lose("t5a", "04:55", "07:30", 7)
go("t5b", "04:08", "04:20", [(-7150, -3950)], h=120, state="line"); escort("t5b", "c9", "04:20", "07:45", ahead=200, right=-200)
# The 8th Canadian Brigade: the 1st C.M.R. took Hangard, the 2nd went through, over the Luce at Demuin on a crib by
# 6.30, the Green Line with eight tanks. The 1st C.M.R. lost 63 and took 375 prisoners.
advance("c8", "04:20", "05:00", [(-6600, -2500)], 100); fire("c8", "05:00", "05:15")
advance("c8", "05:15", "06:30", [P['demuin']], 100); advance("c8", "06:30", "07:15", [(-3550, -2650)], 100); lose("c8", "04:40", "07:15", 150)
fire("g225a", "04:25", "05:05"); lose("g225a", "04:25", "05:05", 100); give_up("g225a", "05:10")
go("t5c", "04:08", "04:20", [(-7200, -2500)], h=100, state="line"); escort("t5c", "c8", "04:20", "07:15", ahead=200); lose("t5c", "04:30", "07:15", 6)
# The 7th Canadian Brigade over the Luce on footbridges from 5.20, all across by 6.45 under the slopes by Rifle Wood,
# then up behind the Green Line.
go("c7", "05:20", "06:45", [(-7900, -3300), (-7100, -4400)], h=110); go("c7", "07:00", "08:15", [(-5800, -4500), (-4650, -4650)], h=110)
# The French 42nd Division beside them: 600 yards forward at zero, then a wait for its barrage until 5.23 (the XXXI
# Corps' infantry went at 5.05); its first objective at 7.30. Its lines and hours beyond are not in the note [INF].
advance("f42a", "04:20", "04:40", [(-7250, -5200)], 100); advance("f42b", "04:20", "04:40", [(-7550, -6400)], 100)
advance("f42a", "05:23", "07:30", [(-5600, -5600)], 100); advance("f42b", "05:23", "07:30", [(-5900, -6800)], 100)
fire("g225c", "05:05", "07:15"); lose("g225c", "05:05", "07:15", 100); give_up("g225c", "07:25")
fire("g14b", "05:05", "07:20"); lose("g14b", "05:05", "07:20", 100); rout("g14b", "07:20", "08:10", [(-4300, -6300)], h=290)
lose("f42a", "05:23", "07:30", 150); lose("f42b", "05:23", "07:30", 150)
advance("f42b", "07:40", "08:40", [(-4850, -6750)], 90)  # Villers-aux-Erables, with one Canadian tank

# ---- the Canadian 1st and 2nd Divisions to the Green Line ----
# The 3rd Canadian Brigade: the 13th through Hangard Wood, the 14th and tanks through Morgemont Wood, the 16th by the
# Luce to Aubercourt; a trench north of Aubercourt held them three-quarters of an hour; the Green Line soon after 8.
advance("c3", "04:20", "05:15", [(-6350, -750)], 95); fire("c3", "05:15", "05:45")
advance("c3", "05:45", "06:30", [(-5250, -850)], 100); fire("c3", "06:30", "06:45")
advance("c3", "06:45", "07:05", [(-4200, -1450)], 110); fire("c3", "07:05", "07:50")
advance("c3", "07:50", "08:15", [(-2950, -1600)], 100); lose("c3", "04:30", "08:15", 500)
fire("g117a", "04:25", "05:20"); lose("g117a", "04:25", "05:20", 300); give_up("g117a", "05:30")
fire("g117b", "04:25", "06:40"); lose("g117b", "04:25", "06:40", 300); give_up("g117b", "06:45")
go("t4", "04:00", "04:20", [(-7450, -950)], h=95, state="line"); lose("t4", "04:05", "04:20", 1)
escort("t4", "c3", "04:20", "08:15", ahead=200); lose("t4", "04:30", "08:10", 9)
go("c1", "05:00", "08:15", [(-6900, -250), (-5200, -350), (-3300, -1250)], h=100)
# The 4th Canadian Brigade: the 19th with the 21st into Marcelcave as the heavy barrage lifted at 6.23, the Green Line
# by 7; the 18th, under fire from Morgemont and Cancelette Woods, at 7.45.
advance("c4", "04:20", "05:30", [(-4250, 650)], 115); advance("c4", "05:30", "06:23", [(-2250, 350)], 100)
fire("c4", "06:23", "07:00"); advance("c4", "07:00", "07:45", [(-1350, 250)], 100); lose("c4", "04:30", "07:45", 400)
fire("g148", "04:25", "04:55"); lose("g148", "04:25", "04:55", 200); give_up("g148", "05:00")
go("t14", "04:08", "04:20", [(-5300, 650)], h=125, state="line"); escort("t14", "c4", "04:20", "07:45", ahead=200); lose("t14", "04:30", "07:30", 7); go("t14", "08:00", "08:45", [(-2700, 650)], h=270, state="column")
go("c5", "05:00", "08:15", [(-4400, 300), (-1700, 300)], h=100)
go("t14b", "05:00", "08:30", [(-4300, 150), (-1500, 150)], h=100)

# ---- the Australian first wave ----
# The 7th Australian Brigade: posts, wire, the main line 300 yards west of Card Copse (Gaby, V.C.), the north edge of
# Marcelcave shortly after 6, the Green Line 6.25 to 6.55. Of I.R. 18's 715 men forward, 58 escaped.
advance("a7", "04:20", "05:00", [(-3400, 1750)], 115); fire("a7", "05:00", "05:20")
advance("a7", "05:20", "06:05", [(-2000, 900)], 110); advance("a7", "06:05", "06:40", [(-200, 1700)], 100); lose("a7", "04:25", "06:40", 285)
fire("g18", "04:25", "05:05"); give_up("g18", "05:10")
fire("gfar79", "04:25", "04:30"); fire("gfar79", "05:50", "06:10"); give_up("gfar79", "06:15")
go("t2", "04:08", "04:20", [(-3850, 2150)], h=120, state="line"); lose("t2", "04:09", "04:12", 1)
escort("t2", "a7", "04:20", "06:40", ahead=200, right=-300); lose("t2", "04:30", "06:40", 4)
# The 5th Australian Brigade: the 19th and 20th took the inner Amiens line, the 17th and 18th went through either side
# of Warfusee; two of I.R. 152's battalion headquarters taken at its west end about 7; the Green Line about 7.10.
advance("a5", "04:20", "05:30", [(-1850, 3000)], 110); fire("a5", "05:30", "06:00")
advance("a5", "06:00", "06:50", [P['warfusee']], 95); advance("a5", "06:50", "07:10", [(750, 3150)], 100); lose("a5", "04:25", "07:10", 250)
fire("g152", "04:25", "05:15"); lose("g152", "04:25", "05:15", 120); rout("g152", "05:15", "05:35", [(-1350, 2950)], h=290)
fire("g152", "05:35", "06:50"); lose("g152", "05:35", "06:50", 80); give_up("g152", "07:00")
fire("g15", "04:25", "05:00"); lose("g15", "04:25", "05:00", 150); rout("g15", "05:00", "06:30", [(-600, 3300), (450, 3000)], h=280)
give_up("g15", "07:15")  # its commander, Maj. von Bila, mortally wounded at the east end of Lamotte
# The 9th Australian Brigade: the 34th had cleared Accroche Wood by 5; over Gailly Ridge; into the long valley 5.45;
# the Green Line between 6.50 and 7.15.
advance("a9", "04:20", "05:00", [(-1700, 4700)], 115); fire("a9", "05:00", "05:10")
advance("a9", "05:10", "05:45", [(-300, 4550)], 105); advance("a9", "05:45", "07:00", [(1200, 4600)], 100); lose("a9", "04:25", "07:00", 200)
fire("g13", "04:25", "05:00"); lose("g13", "04:25", "05:00", 150); give_up("g13", "05:05")
go("t13", "04:08", "04:20", [(-2300, 4550)], h=115, state="line"); escort("t13", "a9", "04:20", "07:00", ahead=200); lose("t13", "04:30", "07:00", 6)
# The 11th Australian Brigade: the 44th over Gailly Ridge, the 41st through it to meet the III/97th's headquarters at
# "Spur Fork", the 42nd on the flats; a company of the 42nd on the Green Line 6.10, the 41st digging by 7.
advance("a11", "04:20", "05:30", [(200, 6150)], 105); advance("a11", "05:30", "06:40", [(1800, 6050)], 100); lose("a11", "04:25", "06:40", 150)
fire("g97", "04:25", "05:00"); lose("g97", "04:25", "05:00", 50); give_up("g97", "05:15")
fire("g55", "04:25", "05:15"); lose("g55", "04:25", "05:15", 150); give_up("g55", "05:30")

# ---- north of the Somme: the III Corps ----
# The 2/10th London surprised Sailly-Laurette, cleared by 6.30 and the church by 7, then the quarry and the sunken road
# beyond: by 9.30 a thousand yards on, with 285 prisoners, 98 machine guns and 23 trench mortars, its guns on Chipilly.
advance("b2_10", "04:20", "05:30", [(150, 7650)], 90); fire("b2_10", "05:30", "07:00")
advance("b2_10", "07:00", "09:30", [(1100, 8000)], 100); lose("b2_10", "05:30", "09:30", 150)
fire("g43", "04:25", "06:25"); lose("g43", "04:25", "06:25", 50); give_up("g43", "06:30")
# The 174th Brigade, the 6th London with one tank fighting the whole way, a line east of Malard Wood about 8; Germans
# in the wood until the afternoon. The 10th Tank Battalion's C Company came up late in the mist.
advance("b174", "04:20", "06:30", [(1400, 8250)], 95); fire("b174", "06:30", "07:15")
advance("b174", "07:15", "08:00", [(2950, 8250)], 100); lose("b174", "04:30", "08:00", 300)
go("t10c", "05:00", "06:40", [(1100, 8150)], h=95, state="line"); escort("t10c", "b174", "06:40", "08:00", ahead=-150); lose("t10c", "06:00", "10:00", 6)
fire("g265", "04:25", "06:00"); fall_back("g265", "06:00", "07:20", [(2600, 8650)], h=250); fire("g265", "07:20", "13:00"); lose("g265", "04:25", "13:00", 150)
# The 36th and 53rd Brigades regained the ground lost on the 6th, stuck in the old British front line until the
# 10th Essex carried them on; the 8th Royal Berkshire on its first objective about 7.40, half a mile short of Gressaire
# Wood; a party of the 10th Essex took two batteries at breakfast at the wood's edge and dug in by 8.
advance("b36", "04:20", "05:30", [(400, 8800)], 95); fire("b36", "05:30", "06:40"); advance("b36", "06:40", "07:40", [(1500, 8950)], 95)
advance("b53", "04:20", "05:30", [(700, 9350)], 95); fire("b53", "05:30", "06:40"); advance("b53", "06:40", "08:00", [(2850, 9150)], 95)
lose("b36", "04:30", "07:40", 250); lose("b53", "04:30", "10:30", 200)
go("t10ab", "04:20", "05:00", [(350, 9200)], h=95, state="line"); escort("t10ab", "b53", "05:00", "08:00", ahead=150); lose("t10ab", "05:30", "11:00", 13)
fire("g27", "04:25", "07:40"); lose("g27", "04:25", "07:40", 200); fall_back("g27", "07:40", "08:30", [(2700, 9550)], h=255)
# The 173rd Brigade through Malard Wood behind the 174th lost the barrage on leaving it; at 8.45 a false report that the
# final objective was reached.
go("b173", "05:00", "08:30", [(800, 8600), (2350, 8700)], h=95, state="line"); fire("b173", "08:30", "09:30")
# The 53rd Brigade's men west of Gressaire Wood, two German batteries 500 yards off, were ordered back at 10.30 and
# scattered.
fire("b53", "09:30", "10:30"); fall_back("b53", "10:30", "11:15", [(1500, 9350)], h=95)
fire("g27", "09:30", "10:30")

# ---- 7 to 8.20: the pause on the Green Line; the second wave forms behind it ----
# The 4th and 5th Australian Divisions came up behind the Green Line; the 15th Brigade had been either side of
# Villers-Bretonneux at 3, the 8th between the town and Vaire Wood.
go("a15", "05:30", "08:10", [(-3900, 1700), (-1000, 1050)], h=110)
go("a8", "05:30", "08:10", [(-3800, 3100), (-100, 2500)], h=110)
go("a12", "05:30", "08:10", [(-2800, 3900), (550, 3700)], h=105)
go("a48", "05:40", "08:15", [(-2900, 4300), (300, 4000)], h=105)
go("a4", "05:30", "08:10", [(-2000, 5000), (950, 5000)], h=100)
go("a15b", "05:30", "08:10", [(-1700, 5600), (1300, 5700)], h=95)
go("a16", "05:40", "08:15", [(-2300, 5300), (500, 5300)], h=100)
for tid, pts in [("tw15", [(-4000, 1500), (-800, 950)]), ("tw8", [(-3900, 2900), (100, 2400)]), ("t8", [(-2700, 4400), (800, 4500)]),
                 ("t8b", [(-1900, 5500), (1500, 5800)]), ("t15b", [(-3000, 4700), (200, 4200)]), ("t15c", [(-2600, 5500), (400, 5400)]),
                 ("t15a", [(-4000, 2200), (-1500, 1300)])]:
    go(tid, "05:30", "08:10", pts, h=105, state="line")
# The armoured cars: the first entered Warfusee at 7.40, towed over the wreckage by tanks.
appear("acn", "07:00", along(ROMAN, (-5400, 2700), (-5400, 2700))[0], 85); appear("acs", "07:00", along(ROMAN, (-5600, 2700), (-5600, 2700))[0], 85)
for cid in ("acn", "acs"): go(cid, "07:00", "07:40", along(ROMAN, last(cid), P['warfusee'])[1:], h=85, state="column")
# The cavalry. The Canadian Cavalry Brigade left Longueau, west of the map, at 5.40 for Cachy, the 3rd Cavalry
# Division behind it; towards 8 on to the valley east of Morgemont Wood, which still had Germans in it.
for kid, t0, y in (("kcdn", "06:35", 700), ("k7", "06:45", 500), ("k6", "06:55", 300)):
    appear(kid, t0, (W, y), 90); go(kid, t0, plus(t0, 25), [off(P['cachy'], 0, y - 700)], h=100, state="column")
go("kcdn", "07:00", "08:00", [(-4450, -450)], h=110, state="line"); go("k7", "07:10", "08:10", [(-4700, -900)], h=110, state="line")
go("k6", "07:20", "08:20", [(-4950, -1350)], h=110, state="line")
appear("w3c", "06:50", (W, 900), 90); go("w3c", "06:50", "08:00", [P['cachy'], (-4600, -200)], h=110, state="line")
appear("w3s", "07:00", (W, 400), 90); go("w3s", "07:00", "08:10", [off(P['cachy'], 0, -300), (-4850, -650)], h=110, state="line")
# The 4th Canadian Division began to move at 5.20, over the Luce at Domart and Demuin, to the Moreuil-Demuin road,
# ready there at 10.30 with the 30 Mark V* of the 1st Tank Battalion.
appear("c11", "05:20", (W, -1300), 95); go("c11", "05:20", "08:00", [(-8700, -2500), P['domart_bridge'], P['hourges']], h=120)
go("c11", "08:00", "10:30", [(-6100, -4700)], h=120, state="line")
appear("c12", "05:30", (W, -600), 95); go("c12", "05:30", "08:30", [(-7000, -1300), (-5000, -2400), P['demuin']], h=120)
go("c12", "08:30", "10:30", [(-5300, -3700)], h=120, state="line")
appear("c10", "05:40", (W, -900), 95); go("c10", "05:40", "08:40", [(-7300, -1600), (-5300, -2500)], h=120)
go("c10", "08:40", "10:30", [(-5900, -3500)], h=120)
appear("t1a", "05:30", (W, -1800), 95); go("t1a", "05:30", "08:30", [(-8600, -2700), P['domart_bridge'], P['hourges']], h=120)
go("t1a", "08:30", "10:30", [(-5900, -4350)], h=120, state="line")
appear("t1b", "05:40", (W, -1000), 95); go("t1b", "05:40", "08:40", [(-7100, -1500), (-5100, -2500), P['demuin']], h=120)
go("t1b", "08:40", "10:30", [(-5100, -3500)], h=120, state="line")

# ---- 8.20: through the first wave, no barrage, tanks ahead and field guns close behind ----
# The 7th Canadian Brigade left the Green Line at 8.20 with 19 tanks: Wheelbarrow and Jean Woods cleared, a platoon of
# the R.C.R. into the east edge of Mezieres, the 42nd took two howitzer batteries, the 49th held in Cerfs Wood; on the
# Red Line 10.20 to 11.00. Eight tanks reached it.
advance("c7", "08:20", "09:20", [(-3800, -5300)], 115); fire("c7", "09:20", "09:50"); advance("c7", "09:50", "10:40", [(-2450, -5250)], 105)
lose("c7", "08:30", "10:40", 400)
for tid, r, n in (("t5a", 500, 3), ("t5b", 0, 3), ("t5c", -500, 5)):
    go(tid, "07:50", "08:15", [side_of(ahead_of((-4650, -4650), 110, 200), 110, r)], h=110, state="line")
    escort(tid, "c7", "08:15", "10:40", ahead=200, right=r); lose(tid, "08:30", "10:40", n)
fire("g14b", "09:00", "09:50"); lose("g14b", "09:00", "09:50", 50); give_up("g14b", "10:00")
# The 1st Canadian Brigade went ten to twenty minutes after 8.20 up the Luce valley; tanks silenced Ignaucourt and
# Cancelette Wood; at 10.40 the Germans were "on the run" and the tanks took Cayeux; the Red Line by 11, the left an hour
# later. The 4th Tank Battalion lost two at Lemaire Wood; eleven survived.
advance("c1", "08:35", "09:30", [(-2250, -1850)], 105); fire("c1", "09:30", "09:50")
advance("c1", "09:50", "10:40", [(-450, -2450)], 110); advance("c1", "10:40", "11:00", [(300, -2550)], 110); lose("c1", "08:40", "11:00", 350)
escort("t4", "c1", "08:30", "11:00", ahead=200); lose("t4", "08:40", "11:00", 7)
# The 5th Canadian Brigade through the 4th at 8.20, ten tanks a quarter of an hour later; the valley west of Wiencourt
# full of infantry and heavy guns, Snipe and Pieuret Woods raked; Wiencourt by 9.20, Guillaucourt half an hour later
# with nine whippets; the Red Line without further resistance.
advance("c5", "08:20", "08:50", [(-450, 200)], 100); fire("c5", "08:50", "09:05")
advance("c5", "09:05", "09:20", [(650, 100)], 100); advance("c5", "09:20", "09:50", [(1900, -250)], 105)
advance("c5", "09:50", "10:15", [(2750, -350)], 100); lose("c5", "08:40", "10:15", 300)
escort("t14b", "c5", "08:35", "10:15", ahead=200); lose("t14b", "08:45", "10:15", 4)
appear("w6c", "08:00", (-4000, 500), 100); go("w6c", "08:00", "09:30", [(-1000, -200), (800, -350)], h=110, state="line")
go("w6c", "09:30", "09:50", [(1900, -450)], h=110, state="line"); go("w6c", "09:50", "10:15", [(3100, -500)], h=110, state="line")
go("w6c", "10:15", "10:25", [(3600, -900)], h=120, state="line"); fire("w6c", "10:25", "10:40"); lose("w6c", "10:25", "10:40", 1)
# The 117th Division's resting battalions, two from Harbonnieres and one from Guillaucourt, united east and south-east of
# Wiencourt and were attacked shortly after 9 by tanks, aircraft and infantry; the northern battalion gave way first.
appear("g117r", "06:30", (4700, 0), 270); go("g117r", "06:30", "08:30", [(1300, -500)], h=280)
fire("g117r", "09:05", "09:30"); lose("g117r", "09:05", "09:35", 600); rout("g117r", "09:30", "10:30", [(3500, -1900), (5300, -2800)], h=290)
# The 15th Australian Brigade through the 2nd Division at 8.20: a 5.9-inch battery and a field battery taken with
# tanks; halted near 9 for its own heavy guns; the 1st Cavalry Brigade and the whippets through about 9.20; a factory
# north of Guillaucourt by 9.55; the Red Line 10.15.
advance("a15", "08:20", "09:00", [(1300, 700)], 110); at("a15", "09:20")
advance("a15", "09:20", "09:55", [(2100, 300)], 110); advance("a15", "09:55", "10:15", [(3150, 800)], 100)
escort("tw15", "a15", "08:20", "10:15", ahead=200)
# The 8th Australian Brigade: six tanks hit in quick succession by a field battery half a mile off and a seventh charging
# it, three more by a battery in Bayonvillers, "leaving only two"; several hundred prisoners in the Morcourt valley; the
# 31st at Buchanan Wood 10.25, the 30th on the Red Line 10.40.
advance("a8", "08:20", "08:55", [(1100, 2250)], 105); fire("a8", "08:55", "09:10")
advance("a8", "09:10", "09:45", [(2300, 2250)], 100); advance("a8", "09:45", "10:40", [(4250, 2450)], 100)
escort("tw8", "a8", "08:20", "10:40", ahead=200); lose("tw8", "08:45", "08:57", 7); lose("tw8", "09:30", "09:45", 3)
# The 12th Australian Brigade across the Morcourt valley with the R.H.A. firing down it: 29 guns taken; the 46th on the
# plateau beyond about 10, the 45th on its Red Line at 10.19.
advance("a12", "08:20", "09:40", [(3500, 4000)], 100); fire("a12", "09:40", "09:55"); advance("a12", "09:55", "10:19", [(4400, 3950)], 100)
escort("t8", "a12", "08:20", "09:40", ahead=200, right=600)
fire("gmorc", "08:40", "09:50"); give_up("gmorc", "10:00", 60)
fire("g55r", "09:30", "10:00"); lose("g55r", "09:30", "10:00", 100); rout("g55r", "10:00", "10:45", [(4600, 5400), (5600, 5900)], h=60); hide("g55r", "10:50")
appear("g152r", "06:00", P['la_flaque'], 270); go("g152r", "06:00", "08:00", along(ROMAN, P['la_flaque'], (3950, 3200))[1:], h=260, state="line")
fire("g152r", "09:00", "10:00"); lose("g152r", "09:00", "10:00", 100); give_up("g152r", "10:05")
# The 17th Armoured Car Battalion along the Roman road behind the British heavy shells, firing into the Morcourt valley
# about 9.30 ahead of the infantry.
for cid, d in (("acn", 0), ("acs", -60)):
    go(cid, "08:50", "09:30", along(ROMAN, last(cid), (4300 + d, 3250))[1:], h=85, state="line"); fire(cid, "09:30", "09:45")
# The 4th Australian Brigade under fire from across the Somme from 8.20: the 13th on the Red Line spur by 10; the 14th,
# five of its six tanks hit, into Morcourt from the west, 300 prisoners, the Red Line by 10.20; the 15th with six tanks
# cleared Cerisy, then was held south-east of it until about 2.
advance("a4", "08:20", "10:00", [(3600, 5000)], 95); advance("a4", "10:00", "10:20", [(4000, 5150)], 90); lose("a4", "08:30", "10:20", 150)
escort("t8", "a4", "09:40", "10:20", ahead=200, right=300); lose("t8", "09:00", "10:15", 5)
advance("a15b", "08:20", "09:15", [(2450, 6350)], 80); fire("a15b", "09:15", "09:45"); advance("a15b", "09:45", "10:05", [(2900, 6100)], 120)
fire("a15b", "10:05", "13:55"); lose("a15b", "09:00", "13:55", 100)
escort("t8b", "a15b", "08:20", "09:45", ahead=150); lose("t8b", "09:20", "10:00", 6)
fire("g97s", "08:20", "09:20"); lose("g97s", "08:20", "09:20", 80)
fall_back("g97s", "09:20", "10:40", [(3100, 5450), (4500, 5550), (5100, 6550)], h=250)
fire("gspur", "08:20", "12:45")

# ---- 9 to noon: the cavalry, the armoured cars and the railway gun ----
# The 1st Cavalry Brigade from the west: through the 15th Brigade about 9.20 south of Bayonvillers, past the dumps
# between Wiencourt and Bayonvillers at 9.40 (the brigade's report says 8.30 and 9.15, an hour early).
for kid, t0, y in (("kbays", "07:20", 2650), ("k5dg", "07:25", 2850)):
    appear(kid, t0, (W, y), 90); go(kid, t0, "09:00", along(ROMAN, (W, y), (-2600, 2900))[1:] + [(-1300, 1500 + (y - 2650))], h=110, state="column")
appear("w6", "07:00", (W, 2450), 90); go("w6", "07:00", "09:05", along(ROMAN, (W, 2450), (-2600, 2850))[1:] + [(-1300, 1300)], h=110, state="column")
go("kbays", "09:00", "09:40", [(1250, 900)], h=110, state="line"); go("k5dg", "09:00", "09:40", [(1250, 1150)], h=95, state="line")
# The whippets made "not more than half" of 7 miles an hour across country and "could not keep up with horses": they
# follow the Bays at their own pace and come up after the charge [INF].
go("w6", "09:05", "09:45", [(1050, 750)], h=110, state="line")
# The Queen's Bays' right squadron south-west of Harbonnieres, where two troops charged a transport escort and took or
# killed 46, and held there with the whippets, three of which were lost.
charge("kbays", "09:45", "10:15", (4200, -100), h=100); fire("kbays", "10:15", "10:45"); lose("kbays", "09:45", "12:00", 80)
go("w6", "09:45", "10:25", [(3950, -50)], h=100, state="line"); fire("w6", "10:25", "10:45"); lose("w6", "10:25", "10:45", 3)
# The 5th Dragoon Guards, ordered at 10 north of Harbonnieres between the village and Buchanan Wood to the Blue Line and
# no farther than the Vauvillers-Framerville road: the old line empty, the railway-gun train taken with three field
# batteries and a hospital, round the north and east of Vauvillers to a defended copse south of it, and back on the
# Australians. "The whole incident had lasted little more than an hour"; 2 officers, 56 men and 122 horses lost.
go("k5dg", "09:40", "10:00", [(4650, 1450)], h=90, state="line")
charge("k5dg", "10:00", "10:20", (5900, 1250), h=110); charge("k5dg", "10:20", "10:35", off(RAILGUN, 0, 150), h=120)
charge("k5dg", "10:35", "10:50", (7250, 1050), h=90); charge("k5dg", "10:50", "11:05", (7900, 350), h=180)
charge("k5dg", "11:05", "11:15", (7450, -300), h=270); fire("k5dg", "11:15", "11:25"); fall_back("k5dg", "11:25", "11:45", [(5650, 450)], h=90)
lose("k5dg", "10:20", "11:40", 58)
fire("grgun", "10:15", "10:30"); give_up("grgun", "10:35", 90)
# The armoured cars fired on the dumps at La Flaque and disabled a train; two miles east of it they fired up and down the
# Herleville-Chuignes valley and split. South: two cars under Rollings and two under Herd to Framerville, pigeons at
# 10.30 and 11.05, "Australian flag hoisted at 11.15 on German Corps H.Q.". North: by 10.40 two cars in Proyart, four
# more through it, on to Chuignolles. At 10.35 cars ran into retiring transport at Foucaucourt, east of the map.
for cid in ("acn", "acs"):
    go(cid, "09:45", "09:55", along(ROMAN, last(cid), P['la_flaque'])[1:], h=85, state="line"); fire(cid, "09:55", "10:05")
    go(cid, "10:05", "10:15", along(ROMAN, P['la_flaque'], (9600, 3200))[1:], h=85, state="line")
go("acs", "10:15", "10:28", [off(P['framerville'], 100, 50)], h=230, state="firing"); at("acs", "11:15", state="line")
go("acs", "11:15", "11:40", along(ROMAN, (8000, 3000), (7300, 3000)), h=85, state="line")
go("acn", "10:15", "10:22", along(ROMAN, (9600, 3200), (E, 3300))[1:], h=80, state="firing"); go("acn", "10:25", "10:40", [off(P['proyart'], 150, 0)], h=300, state="firing")
go("acn", "10:40", "11:05", [(9300, 5500)], h=60, state="line"); go("acn", "11:15", "11:45", [along(ROMAN, (8300, 3100), (8300, 3100))[0]], h=250, state="line")
smoke("La Flaque: the German dumps", P['la_flaque'], "09:55", "13:00", rate=6, spread=200)
smoke("the railway-gun train, its engine bombed", RAILGUN, "10:20", "12:30", rate=5, spread=150)
smoke("an ammunition train blown up west of Framerville", off(P['framerville'], -600, 150), "10:30", "14:00", rate=6, spread=200)
# The 109th Division, alarmed at 6 in billets at Vauvillers, Framerville and Vrely [which regiment where is INF]. At
# 9.15 the I and II/376th were sent over the railway to the Canadian front; at 11 their scattered line broke and went
# back past Caix. The II/Gren. 2 was sent to hold Harbonnieres; R.I.R. 26 was "halted a little in rear ... munching
# breakfasts" when the cavalry and tanks came; the III/376th fought the cavalry either side of Vauvillers.
appear("g376", "06:00", P['vauvillers'], 270); go("g376", "09:15", "10:30", [(5200, -1300), (3300, -1700)], h=280, state="line")
fire("g376", "10:30", "11:00"); lose("g376", "10:30", "11:00", 150); rout("g376", "11:00", "11:40", [(4600, -3650)], h=290)
appear("g376c", "06:00", off(P['vauvillers'], -100, 150), 270); go("g376c", "09:30", "10:30", [(7350, -300)], h=290, state="line")
fire("g376c", "10:50", "11:30"); lose("g376c", "10:50", "11:30", 80)
appear("g2gr", "06:00", P['framerville'], 250); go("g2gr", "08:30", "09:45", [(5350, 450)], h=270, state="line")
fire("g2gr", "10:40", "11:00"); lose("g2gr", "10:40", "11:00", 150); fall_back("g2gr", "11:00", "11:45", [(7000, 0)], h=260)
appear("g26r", "06:00", P['vrely'], 0); go("g26r", "06:00", "10:00", [P['rosieres'], (7700, -800)], h=280, state="line")
fire("g26r", "10:50", "11:20"); lose("g26r", "10:50", "11:20", 100)
appear("g225s", "08:45", (5500, -300), 270, state="line"); fire("g225s", "10:30", "11:00"); lose("g225s", "10:30", "11:00", 100)
rout("g225s", "11:00", "11:30", [(6400, -1600)], h=280)
# The 15th Australian Brigade, with the Bays and a tank, took the valley south-west of Harbonnieres and the village
# "towards 11"; the 59th put the Australian flag on the church tower. Then the Blue Line, except on the right, where a
# flank was thrown back to the railway because the Canadians were not up.
advance("a15", "10:15", "10:40", [(4500, 400)], 100); fire("a15", "10:40", "11:00")
advance("a15", "11:00", "11:30", [(5450, -50)], 100); advance("a15", "11:30", "11:45", [(5250, -450)], 150); lose("a15", "08:30", "11:45", 250)
escort("tw15", "a15", "10:15", "11:00", ahead=200)
# The 8th Brigade did not wait for its Mark V*: patrols found the old line empty and the two battalions "had marched up
# to it" by 11 (occupied by 11.30).
advance("a8", "10:50", "11:30", [(5800, 1700)], 100); lose("a8", "08:40", "11:30", 250)
# The 3rd Cavalry Division crossed the Luce at Ignaucourt about 10.30, "just as the Canadian infantry were reaching the
# second objective".
go("kcdn", "10:00", "10:30", [P['ignaucourt']], h=150, state="column"); go("k7", "10:10", "10:40", [off(P['ignaucourt'], 150, -150)], h=150, state="column")
go("k6", "10:20", "10:50", [off(P['ignaucourt'], -150, -250)], h=150, state="column")
# The whippets, slower than the horses across country, cross after them and follow at their own pace [INF].
go("w3c", "09:50", "10:45", [off(P['ignaucourt'], -150, 150)], h=150, state="line"); go("w3s", "10:00", "10:55", [off(P['ignaucourt'], 300, -50)], h=150, state="line")
# The Canadian Cavalry Brigade with 14 whippets: touch with Brutinel's force on the Roye road; into Fresnoy, "almost
# empty", which the Germans retook; into Beaucourt, about 300 prisoners. At noon the R.C.D. lay 1,000 yards north-west of
# Beaucourt and attacked on foot, relieved by infantry at 3.
go("kcdn", "10:30", "11:15", [(-1500, -4300), (-1500, -7300)], h=180, state="column"); charge("kcdn", "11:15", "11:25", (-1250, -7850), h=170)
charge("kcdn", "11:30", "11:50", off(P['beaucourt'], -100, 0), h=10); go("kcdn", "11:50", "12:00", [(-1800, -5150)], h=110, state="line")
fire("kcdn", "12:00", "15:00"); fall_back("kcdn", "15:00", "15:30", [(-2500, -4600)], h=110); lose("kcdn", "11:15", "15:00", 150)
go("w3c", "10:45", "11:50", [(-1500, -4300), (-1500, -5300)], h=110, state="line")
appear("g14br", "09:30", P['beaucourt'], 290, state="line"); give_up("g14br", "11:50")
# The 7th Cavalry Brigade: the 7th Dragoon Guards charged machine-gunners on the south edge of Cayeux Wood and galloped
# through it, 12 machine guns and a field battery; the 17th Lancers held the wood with K Battery R.H.A. and by 2.35 held
# the brigade's sector "just short of the third objective". The whippets' company lost seven.
go("k7", "10:40", "11:10", [(1200, -4150)], h=110, state="line"); charge("k7", "11:10", "11:25", (2650, -4450), h=80)
fire("k7", "11:25", "12:00"); go("k7", "14:00", "14:35", [(3000, -4650)], h=120, state="line"); lose("k7", "11:10", "12:00", 120)
go("w3s", "10:55", "12:15", [(1000, -4050), (2200, -4300)], h=110, state="line"); lose("w3s", "10:55", "14:00", 7)
# The 6th Cavalry Brigade in reserve (Claude Wood, which the note does not place); the Royals sent up at 1.
go("k6", "10:50", "11:30", [(-1500, -3000)], h=130, state="line"); go("k6", "13:00", "14:00", [(1800, -4800)], h=120, state="line"); lose("k6", "13:00", "16:00", 30)
# The 9th Cavalry Brigade by Villers-Bretonneux and Marcelcave, its head at Guillaucourt at 11 (held until 11.15); the
# 19th and 15th Hussars galloped to the Blue Line, which they reached about 1. The nine whippets covered them.
appear("k9", "08:00", (W, 2450), 90); go("k9", "08:00", "11:00", along(ROMAN, (W, 2450), P['villers_b'])[1:] + [(-4500, 1700), (-2000, 700), P['guillaucourt']], h=110, state="column")
go("k9", "11:15", "12:30", [(3100, -1300)], h=130, state="column"); charge("k9", "12:30", "13:00", (4350, -2400), h=130); lose("k9", "12:30", "14:00", 100)
escort("w6c", "k9", "11:15", "13:00", ahead=-200)
# The 2nd Cavalry Brigade followed to Guillaucourt and filled the gap east of Caix between the 7th and 9th.
appear("k2", "08:30", (W, 2650), 90); go("k2", "08:30", "11:45", along(ROMAN, (W, 2650), P['villers_b'])[1:] + [(-4500, 1500), (-2000, 500), off(P['guillaucourt'], -400, 0)], h=110, state="column")
go("k2", "13:15", "14:15", [(3800, -3750)], h=110, state="line"); lose("k2", "13:30", "15:00", 30)
# Brutinel's Independent Force on the Roye road, between the Red and Blue Lines.
appear("cif", "09:00", P['domart_bridge'], 120); go("cif", "09:00", "10:30", along(ROYE, P['domart_bridge'], P['white_house'])[1:], h=120, state="column")
go("cif", "10:30", "11:30", along(ROYE, P['white_house'], (-1200, -5900))[1:], h=120, state="line"); lose("cif", "11:00", "16:00", 50)
# The 1st Reserve Division: counter-attack groups down the Roye road at 5.20; two regiments round Le Quesnel about 8.30;
# ordered at 9.46 to the line Fresnoy-Beaucourt and advanced 10.15 to 10.30 under shell and air attack; touch with the
# cavalry about noon, on a line from 400 yards south of Fresnoy to the north end of Beaucourt Wood.
appear("g1ra", "05:20", along(ROYE, (3600, S), (3600, S))[0], 330); go("g1ra", "05:20", "08:30", along(ROYE, (3600, S), (2000, -7800))[1:] + [(1500, -8100)], h=290)
appear("g1rb", "05:30", along(ROYE, (3600, S), (3600, S))[0], 330); go("g1rb", "05:30", "08:30", along(ROYE, (3600, S), (2500, -7400))[1:] + [(2400, -7300)], h=290)
go("g1ra", "10:15", "11:10", [(-900, -7800)], h=285, state="line"); go("g1rb", "10:15", "11:15", [(-400, -6600)], h=285, state="line")
fire("g1ra", "11:15", "12:00"); lose("g1ra", "11:15", "12:00", 50)
appear("gbell", "09:00", P['beaucourt_wood'], 290, state="line"); fire("gbell", "11:30", "12:00")
appear("gbtty", "10:30", off(P['beaucourt_wood'], 0, -910), 290, state="line")

# ---- 11 to 2: the Blue Line, and the 4th Canadian Division ----
# The 48th Battalion: three of its Mark V* hit at Hope Wood before the start; it went at 10.55, the right company onto
# the line unopposed, the centre and left across the third valley under fire from eight batteries north of the Somme;
# the whole objective by 12.10, about 60 casualties. The I/13th and II/203rd and remnants on the old line from the Roman
# road north were shelled from 11 and wiped out or driven off by the 48th and 16th.
advance("a48", "08:20", "10:25", [(4300, 3650)], 100); advance("a48", "10:55", "12:10", [(5800, 3750)], 95); lose("a48", "10:55", "12:10", 60)
escort("t15b", "a48", "08:20", "10:25", ahead=200); lose("t15b", "10:15", "10:45", 3); escort("t15b", "a48", "10:55", "12:10", ahead=200); lose("t15b", "11:00", "12:00", 3)
appear("g13r", "10:00", (6600, 4700), 250); go("g13r", "10:00", "10:30", [(5800, 4350)], h=260, state="line"); fire("g13r", "11:00", "12:30")
lose("g13r", "11:00", "12:30", 150); rout("g13r", "12:30", "13:00", [(5150, 6500)], h=250)
# The 16th Battalion: four tanks at its start on the chalk-banked road by 10.25; under fire from flank and rear it
# "rushed the old trenches" at 12.30 with 200 prisoners and 12 machine guns; Mericourt "full of the enemy"; the left
# brought back 600 yards to the 15th Battalion on the river by Morcourt; at 1.30 two tanks set their machine-gunners in
# the line on Hill 81. Four of its eight tanks broke down; the rest were soon all knocked out.
advance("a16", "08:20", "10:25", [(4250, 5400)], 95); charge("a16", "12:00", "12:30", (5450, 5500), h=80); fire("a16", "12:30", "12:45")
advance("a16", "12:45", "13:00", [(5200, 5250)], 60); lose("a16", "10:30", "13:00", 100)
escort("t15c", "a16", "08:20", "10:25", ahead=200); lose("t15c", "09:00", "10:20", 4); escort("t15c", "a16", "10:25", "13:30", ahead=150); lose("t15c", "13:30", "14:30", 4)
# The 2nd Canadian Brigade left the Red Line about noon behind the cavalry, no organised resistance: the 10th on the
# Blue Line east of Caix at 1.15, the 7th at 2.35.
go("c2", "07:00", "11:45", [(-6800, -300), (-4800, -900), (-2300, -1700), (-200, -2300)], h=105)
advance("c2", "12:00", "13:15", [(3450, -3050)], 100); advance("c2", "13:15", "14:35", [(4050, -3050)], 95); lose("c2", "12:30", "14:35", 150)
# The 109th's broken battalions and Hoefer's remnants of four divisions on a new line south of the railway.
fall_back("g376", "13:00", "13:40", [(5600, -3600)], h=290); go("g376c", "12:30", "13:00", [(6700, -1100)], h=280, state="line")
go("g26r", "12:00", "13:00", [(7600, 1100)], h=260, state="line")
# Mark V* and dismounted Bays strengthened the 5th Division's right when a flare warned of a counter-attack about noon;
# none came.
go("t15a", "08:20", "11:00", [(1500, 700), (3300, 700)], h=110, state="line"); go("t15a", "11:30", "12:00", [(5100, -650)], h=150, state="line")
go("kbays", "11:30", "12:00", [(4950, -800)], h=150, state="line")
# The 4th Canadian Division went at 12.10, halted on the Mezieres-Ignaucourt road until 1.30 to let the tanks through.
# Ten tanks of A Company made for Le Quesnel; "nine received direct hits at 70 yards range from a field battery, a
# thousand yards south of Beaucourt Wood". Six of B Company passed north of the wood to the Blue Line and brought their
# machine-gunners back 1,500 yards; four more reached it about 3.30.
advance("c11", "12:10", "13:00", [(-2950, -5000)], 110); advance("c12", "12:10", "13:00", [(-2700, -4000)], 110)
go("c10", "12:10", "13:30", [(-2600, -3400)], h=110, state="line")
go("t1a", "12:10", "13:00", [(-2850, -4750)], h=110, state="line"); go("t1a", "13:30", "14:00", [(-200, -6400)], h=120, state="line")
fire("t1a", "14:00", "14:10"); lose("t1a", "13:58", "14:10", 9); fire("gbtty", "13:55", "14:15")
go("t1b", "12:10", "13:00", [(-2700, -4250)], h=110, state="line"); go("t1b", "13:30", "15:00", [(500, -5150)], h=110, state="line")
go("t1b", "15:00", "15:30", [(2850, -5750)], h=110, state="line"); go("t1b", "15:30", "16:15", [(1500, -5450)], h=270, state="line"); lose("t1b", "13:45", "16:00", 10)
fire("g1rb", "13:45", "16:30"); lose("g1rb", "13:45", "16:30", 150); fall_back("g1rb", "16:30", "17:15", [(700, -7350)], h=300)
# The 11th Canadian Brigade stopped before Beaucourt Wood beside the cavalry, two of the 54th's three tanks on fire;
# the 54th and 102nd with the 75th "rushed the wood about 4.30 p.m." and held its southern edge down to the Roye road.
# The III Canadian Artillery Brigade shelled Le Quesnel from the White House from about 3.
advance("c11", "13:30", "15:00", [(-500, -5650)], 100); fire("c11", "15:00", "16:30"); charge("c11", "16:30", "16:45", (-50, -6350), h=120)
lose("c11", "13:30", "16:45", 450)
fire("gbell", "15:00", "16:30"); lose("gbell", "11:30", "16:30", 300); fall_back("gbell", "16:30", "17:15", [(1650, -7250)], h=300)
fall_back("gbtty", "16:30", "17:15", [(1300, -7500)], h=300)
# The 12th Canadian Brigade left a company against the north of Beaucourt Wood (Tait, V.C., of the 78th); the 78th and
# 38th reached the 7th Cavalry Brigade's line on the south edge of Cayeux Wood about 4.45; the 72nd went through to the
# Blue Line and made a flank (6.15 in the Canadian accounts).
advance("c12", "13:30", "15:00", [(800, -4850)], 105); advance("c12", "15:00", "16:45", [(2300, -4950)], 100)
advance("c12", "17:30", "18:15", [(2900, -5350)], 150); lose("c12", "13:30", "18:15", 300)
# The 6th Canadian Brigade on the Green Line east of Marcelcave at 12.30; ordered on at 2.30, it left the Red Line
# about 4.30 and reached the Blue Line "without incident", to find no Australians on its left.
go("c6", "06:00", "09:00", [(-4500, 900), (-2600, 600)], h=105); go("c6", "11:30", "12:30", [(-750, 450)], h=105)
go("c6", "14:30", "16:30", [(2500, -400)], h=110); advance("c6", "16:30", "17:45", [(4450, -2000)], 120); lose("c6", "16:30", "17:45", 100)
# The 1st Australian Brigade, ordered up from east of Le Hamel at 12.30, to a line behind the 15th Battalion at Cerisy.
go("a1", "12:30", "14:30", [(500, 5900), (2300, 5950)], h=60, state="line")
advance("a15b", "14:00", "14:30", [(3250, 6200)], 40)
# ---- Chipilly ----
# The III Corps kept reporting its objectives taken, so the Australian guns were forbidden to fire across the river
# until about 11. About 12.30 the bombardment of Chipilly began; "at intervals until 2.25 p.m. that village was
# invisible through churning shell-smoke". At 12.45 the German infantry by the batteries were ordered back to the spur.
smoke("Chipilly under the Australian guns", P['chipilly'], "12:30", "14:25", rate=10, spread=300)
fall_back("g265", "13:00", "14:00", [(3650, 7950)], h=240)
# At 3 the 2/2nd London attacked from Malard Wood without a bombardment, met "a storm of bullets" from Chipilly and
# Gressaire Wood, and fell back to the wood.
charge("b173", "15:00", "15:20", (3200, 8150), h=110); fall_back("b173", "15:20", "15:50", [(2450, 8600)], h=110); lose("b173", "08:30", "15:50", 450)
fire("g265", "15:00", "15:30"); fire("gspur", "15:00", "15:30")
# Hot dinners reached the front posts between 7 and midnight. The 175th Brigade's attack at 7.30: "nothing effected".
# The 2/10th London went forward from Sailly-Laurette to "the road elbow north-west of the village", held until midnight
# and withdrew.
go("b175", "17:30", "19:00", [(400, 8300)], h=95, state="line"); charge("b175", "19:30", "19:50", (1700, 8150), h=100)
fall_back("b175", "19:50", "20:20", [(900, 8250)], h=280); lose("b175", "19:30", "20:20", 150)
advance("b2_10", "19:30", "20:30", [(2300, 8100), (3200, 7550)], 120); lose("b174", "13:00", "16:00", 100)
fire("g265", "19:30", "20:00")

# ---- the German reserves ----
# The 107th Division from south of Peronne by lorry up the Roman road: from Foucaucourt at 1, stopped on the line
# Framerville-Proyart about 1,000 yards from the old Amiens line (Bean: R.I.R. 227 and 232 probably between 3 and 4).
# From Proyart, 400 Germans came out of the dip in mid-afternoon; the R.H.A. opened, 150 ran back and the rest dug in
# half a mile from the 48th's posts. The note does not say whose men they were, so no unit is drawn as them.
appear("g107a", "13:30", along(ROMAN, (E, 3300), (E, 3300))[0], 260); go("g107a", "13:30", "15:30", along(ROMAN, (E, 3300), (8300, 3150))[1:] + [(7000, 2250)], h=260, state="line")
appear("g107b", "13:40", along(ROMAN, (E, 3250), (E, 3250))[0], 260); go("g107b", "13:40", "15:00", along(ROMAN, (E, 3250), (8600, 3200))[1:] + [off(P['proyart'], 100, -100)], h=250)
go("g107b", "15:00", "15:30", [(6700, 4000)], h=250, state="line"); fire("g107b", "15:30", "15:45")
# The 243rd Division: its head at Proyart at 5.30 p.m.; I.R. 478 and Fus. R. 122 in line by 9 between the 107th and the
# Somme.
appear("g243a", "16:50", (E, 5000), 260); go("g243a", "16:50", "17:30", [off(P['proyart'], 100, 100)], h=260)
go("g243a", "19:30", "21:00", [(6450, 5450)], h=250, state="line")
appear("g243b", "18:30", (E, 5100), 260); go("g243b", "18:30", "19:30", [off(P['proyart'], 200, 300)], h=260)
go("g243b", "19:30", "21:00", [(6150, 6150)], h=240, state="line")
# The 119th Division from near Roye: its first unit at Vrely at 2, its last at Warvillers at 7.30; ordered at 5.15 to
# attack towards Caix between the Beaufort-Caix valley and the Luce. One regiment advanced about 7.20 ("at sundown"),
# with little artillery, and was stopped a mile on; the last shots 9 to 10. The British saw the attack gathering at
# Beaufort about 8.30.
appear("g119b", "14:00", off(P['vrely'], 0, 0), 290, state="line"); go("g119b", "18:30", "19:30", [off(P['warvillers'], 300, 200)], h=300, state="line")
appear("g119a", "15:00", off(P['vrely'], -300, -200), 290, state="line")
go("g119a", "17:15", "18:45", [off(P['beaufort'], 0, 200)], h=310); advance("g119a", "19:20", "19:50", [(4150, -6450)], 315)
fire("g119a", "19:50", "21:00"); lose("g119a", "19:20", "21:00", 200)
smoke("the dumps at Rosieres", P['rosieres'], "12:00", "18:00", rate=6, spread=250)
smoke("the dumps at Marcelcave", off(P['marcelcave'], 200, 0), "06:30", "12:00", rate=6, spread=200)

# ---- evening: the French at Mezieres and Fresnoy ----
# The French took Mezieres at 3 with the 153rd Division's light tanks (Grasset: found empty soon after noon); at 3.30
# the 42nd Division was held before Fresnoy; attacks again at 5.30 and 7.30; Fresnoy taken at 9.15 to 9.30 from south,
# west and east.
advance("f42a", "13:30", "15:00", [off(P['mezieres'], -150, 0)], 95)
advance("f42b", "14:00", "15:30", [(-2500, -7950)], 100); fire("f42b", "15:30", "16:00"); fire("f42b", "17:30", "17:45"); fire("f42b", "19:30", "19:45")
appear("f153", "14:00", (-3800, S), 30); go("f153", "14:00", "15:30", [(-2600, -9100)], h=40, state="line")
fire("f153", "17:30", "17:45"); fire("f153", "19:30", "19:45")
charge("f42b", "21:00", "21:20", off(P['fresnoy'], -350, 0), h=90); charge("f153", "21:00", "21:20", off(P['fresnoy'], 0, -380), h=10)
advance("f42a", "19:30", "21:15", [off(P['fresnoy'], 350, 250)], 220)
lose("f42b", "15:30", "21:20", 250); lose("f153", "15:30", "21:20", 150); lose("f42a", "13:30", "21:15", 150)
fire("g1ra", "17:30", "17:45"); fire("g1ra", "19:30", "19:45"); fall_back("g1ra", "21:15", "21:30", [(-200, -8250)], h=285); lose("g1ra", "15:30", "21:15", 100)

# ---- the cars come back; the tanks rally ----
# Both parties of cars patrolled east of the Blue Line "for some hours"; as late as 4.30 a Fourth Army staff car drove to
# La Flaque before it was fired on. Nine of the twelve were out of action by night, slightly damaged. When they came in
# is not recorded: they are drawn back behind the Blue Line by 1.30, before the 107th Division comes up the same road,
# since the note gives no meeting between them [INF].
for cid, x in (("acn", 5300), ("acs", 5000)): go(cid, "13:00", "13:30", along(ROMAN, last(cid), (x, 3000))[1:], h=265, state="column")
# The 39 whippets with the Queen's Bays pull back off the open ground [INF]; the 14th Tank Battalion rallied behind
# Marcelcave. Every other tank unit closes up where its work ended [INF].
go("w6", "11:00", "11:40", [(3600, 250)], h=270, state="column")
for id in sorted(HEAVY | {"w3c", "w3s", "w6c"}):
    t_end = KEYS[id][-1]["t"]
    if carried(id, "state") not in ("hidden", "column"): at(id, plus(t_end, 15), state="column")

# ---- losses ----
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
def lost(id, t=END): return BASE[id][6] - strength(id, t)
def side_lost(side, kind=None): return sum(lost(id) for id in BASE if BASE[id][1] == side and (kind is None or (BASE[id][5] == "armor") == (kind == "armor")))
# the figures the note gives (section 4)
CAV = {"kcdn", "k7", "k6", "k9", "kbays", "k5dg", "k2"}; III = {"b2_10", "b174", "b173", "b175", "b36", "b53"}
assert 3500 <= side_lost("canadian") <= 3868, side_lost("canadian")  # Edmonds 3,500; Nicholson 3,868
assert side_lost("australian") <= 3000 and sum(lost(id, "07:15") for id in ("a7", "a5", "a9", "a11")) < 1000, "under a thousand to the Green Line"
assert sum(lost(id) for id in III) <= 1700 and sum(lost(id) for id in CAV) <= 600, "the III Corps 1,700, the cavalry 600"
assert lost("k5dg") == 58 and lost("a48") == 60, "the 5th Dragoon Guards 2 officers and 56 men; the 48th about 60"
assert strength("t5a", "07:45") == 6 and strength("t5c", "07:15") == 8 and strength("t5b", "07:45") == 5, "six, eight and five of the 5th Tank Battalion's"
assert sum(strength(t, "10:45") for t in ("t5a", "t5b", "t5c")) == 8, "eight of the nineteen reached the Red Line"
assert strength("t4", "08:15") == 18 and strength("t4", END) == 11 and strength("t14", END) == 10 and strength("tw8", "10:00") == 2, "the 4th Tank Battalion's 18 and 11; the 14th's seven out; 'leaving only two'"
assert lost("t1a") == 9 and strength("t2", "06:40") == 19 and strength("t13", "07:00") == 18, "nine of A Company's ten; 19 and 18 at the Green Line"
GONE = sum(strength(id, k["t"]) for id in BASE if BASE[id][1] == "german" for k in KEYS[id] if k.get("state") == "surrender")
assert side_lost("german") + GONE <= 27700, "the Second Army's 650 to 700 officers and 26,000 to 27,000 men"
assert set(KEYS) == set(BASE), set(KEYS) ^ set(BASE)
BUSY = {"skirmish", "firing", "charge", "retreat", "rout"}
for id in KEYS: assert state_at(id, END) not in BUSY, (id, state_at(id, END), "a last key busy holds time-lapse to the end")

# ---- assemble and check ----
for id in KEYS:
    if carried(id, "state") != "hidden" and sec(KEYS[id][-1]["t"]) < sec(END): KEYS[id].append(K(END, last(id)))
LANES = [l for k, v in ROADS.items() if k != "rail" for l in v]
def on_road(a, b): return all(dist_to(LANES, p) < 40 for p in (a, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), b))
TOP = {"infantry": 6, "artillery": 6, "cavalry": 15, "armor": 12}  # km/h, the fastest any leg may go: foot, the gun teams, horse at a canter, a whippet on a road (7 mph)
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
        assert kmh <= (8 if id in HEAVY else 25 if id in CARS else TOP[type]), (id, a["t"], b["t"], f"{kmh:.1f} km/h")  # a Mark V made under 5 mph
        if id in WHIPPETS and moved: assert kmh <= (11.3 if on_road((a["x"], a["y"]), (b["x"], b["y"])) else 5.6), (id, a["t"], b["t"], f"{kmh:.1f} km/h: a whippet across country")
    state, wet = None, []
    for k in ks:
        state = k.get("state", state)
        if not (state == "hidden" or on_land((k["x"], k["y"]))): wet.append((k["t"], k["x"], k["y"]))
    assert not wet, (id, wet, "off the map or in the Somme")
    assert not [k for k in ks if (k["x"], k["y"]) == (0, 0) and state_at(id, k["t"]) != "hidden"], (id, "seen at the origin: it moved before it was placed")
    for st in {k["state"] for k in ks if "state" in k} - {"hidden", "column", "rout", "surrender"}:  # sim.js footprint's frontages
        F = (strength0 * 2.5 if st == "skirmish" else strength0 * 1.5 if extra.get("loose") else strength0 / extra.get("ranks", 2) * (1.0 if type == "cavalry" else 0.7))
        assert type in ("armor", "artillery") or F <= 2500, (id, st, f"{F:.0f} m wide: wider than a 1918 brigade's front")
    units.append(dict(id=id, side=side, name=name, short=short, commander=commander, type=type, strength=strength0, keys=ks, **extra))
for f in features:
    if f.get("type") == "smoke": assert on_land(f["at"]), (f.get("name"), f["at"])

# ---- chapters: (time, title, text, camera centre, metres across, playback speed, when) ----
# `when` holds the clock time the sources record, British summer time. Quotation marks only round words the note quotes.
CHAPTERS = [
    ("03:30", "The mist", "Thursday 8 August 1918, east of Amiens. The Canadian Corps and the Australian Corps lie out on their tapes, less than 300 yards from the enemy, on a front from the Roye road south of Hourges to the Somme. The III Corps carries the line on north of the river, and the French First Army south of the Canadians. The Canadians took over their front only two hours before zero; the Australian brigades came up mostly between midnight and 1.30. The night is moonless. From 3 a mist rises, and by 3.30 'it was difficult to see more than twenty yards'. A German bombardment falls by the Villers-Bretonneux railway for three-quarters of an hour, covering a raid by I.R. 148 that finds the trenches empty. The attack is to open with no bombardment before it. Whether the surprise holds, and how far the Canadians and Australians can go before the German reserves arrive, is what the day will show.", (-2500, 2500), 10000, 300, "3.30 a.m."),
    ("04:20", "Zero", "At 4.20 'the main 2,000 guns of the Fourth Army ... started almost with a single crash'; the III Corps' guns went a minute early. There has been no bombardment before them. A third of the guns fire the creeping barrage, and behind it seven divisions go forward together on a front of 16 km. The tanks began to move at 4.08 in second gear, while aircraft droned over the line to hide their engines; of 435 tanks, 430 will go into action today. The German guns reply five minutes later, and soon stop. In the fog a man can see ten yards, and the brigades break up from the start into small groups.", (-2500, 2500), 10000, 30, "4.20 a.m."),
    ("04:45", "Hourges", "On the right the 9th Canadian Brigade attacks south-east out of its bridgehead at Hourges, with the Luce, a marsh 200 to 300 yards wide, on its left. A Company of the 5th Tank Battalion came up in file along the Roye road over Domart bridge, 'a narrow defile about 200 yards long'. Four minutes after zero its last tank was hit 150 yards past the bridge, and its tanks went on to ditch in the swamp. The 43rd Battalion goes round the north of Rifle Wood, the 116th along the Luce for Hamon Wood, and the 58th for Démuin. North of the river the 8th Canadian Brigade's 1st Canadian Mounted Rifles take Hangard. Beside them the French 42nd Division goes forward 600 yards, then waits for its own barrage.", (-6000, -3400), 3500, 60, None),
    ("05:15", "Accroche Wood", "By the Somme the fog is thickest: a man 'could not see his own outstretched hand'. The 9th Australian Brigade goes through and round Accroche Wood, in the German front line, and its 34th Battalion has the wood cleared by 5. The brigade crosses Gailly Ridge and at 5.45 goes down into the long valley beyond. On its left the 11th Australian Brigade goes over the ridge and along the flats beside the river. In front of them I.R. 13 and I.R. 55 of the 13th Division, and the III/97th of the 108th Division, just coming into the line, are overrun in the fog.", (-900, 5000), 5000, 60, None),
    ("06:23", "Marcelcave", "The railway is the boundary between the two corps, and they reach Marcelcave together. The 7th Australian Brigade broke through I.R. 18's main line 300 yards west of Card Copse, where Gaby won the Victoria Cross, taking 50 men and four machine guns; of the 715 men I.R. 18 had forward, 58 got away. Two companies of the Australian 21st Battalion kept along the railway and helped the Canadians at an orchard by Jean Rouxin Mill. At 6.23, as the heavy barrage lifts, the 4th Canadian Brigade's 19th Battalion, with the Canadian 21st and two tanks, goes into Marcelcave south of the railway. The Australians reach the Green Line, the first objective, between 6.25 and 6.55. Shortly after 6 the mist begins to thin: a hundred yards, and half an hour later two hundred.", (-2500, 900), 4000, 30, "6.23 a.m."),
    ("07:00", "The valley with the guns", "North of the railway the Green Line lies just beyond the long valley that runs south from Cerisy past Lamotte-Warfusée; in it stood the four batteries of F.A.R. 79, between Marcelcave and Warfusée. The 5th Australian Brigade's 19th and 20th Battalions took the old inner Amiens line, and the 17th and 18th go through either side of Warfusée. Two of I.R. 152's battalion headquarters are taken at the west end of the village about 7, and the brigade is on the Green Line by 7.10. I.R. 15's commander, Major von Bila, is mortally wounded at the east end of Lamotte. Field batteries for the next phase are coming up behind, and at 7.40 the first armoured car is towed over the wreckage into Warfusée by tanks. The Australians have lost under a thousand men to the Green Line.", (-300, 2600), 5000, 60, None),
    ("08:00", "The mist lifts", "'At 8 o'clock, the mist lifted like a curtain' on the Somme. The first phase is done almost everywhere: the Australians on the Green Line since about 7, the 9th Canadian Brigade since about 7.30, the 4th Canadian Brigade's right since 7.45. The 3rd Canadian Brigade, held three-quarters of an hour at a trench north of Aubercourt until Stokes mortars came up, arrives a little after 8. Behind the line the Australian 5th and 4th Divisions and three Canadian brigades have formed to go through. North of the Somme the 174th Brigade has a line east of Malard Wood about 8, though there are still Germans in the wood, and the 2/10th London has Sailly-Laurette.", (-1500, 2000), 12000, 60, None),
    ("08:20", "Through the first wave", "At 8.20 the second phase begins, with no creeping barrage. Tanks lead, with sections of field guns close behind, and aircraft drop smoke bombs before the villages. The 7th Canadian Brigade goes on from the Green Line with 19 tanks of the 5th Tank Battalion. The 1st Canadian Brigade follows up the Luce valley ten to twenty minutes later. The 5th Canadian Brigade goes through the 4th Canadian at 8.20, ten tanks a quarter of an hour behind it. North of the railway the 15th Australian Brigade and the 8th Australian Brigade of the Australian 5th Division, and the 12th Australian and 4th Australian of the 4th, go through. In the 8th Brigade's path a field battery half a mile off hits six tanks in quick succession, and a seventh charging it.", (-2000, -1500), 8000, 60, "8.20 a.m."),
    ("09:20", "Wiencourt and Guillaucourt", "The valley west of Wiencourt, with Pieuret Wood, was 'found to be full of enemy infantry and heavy guns'. Two tanks turned it from the south, while the Australian 60th Battalion fired across the railway into the wood. The 5th Canadian Brigade has Wiencourt by 9.20, and Guillaucourt half an hour later with the nine whippets, six from the south and three from the north. East and south-east of Wiencourt the 117th Division's three resting battalions, up from Harbonnières and Guillaucourt, have come together; shortly after 9 tanks, aircraft and infantry attack them, and the northern battalion gives way first. The 15th Australian Brigade halted near 9 for its own heavy guns, and the 1st Cavalry Brigade and its whippets ride through it about 9.20, south of Bayonvillers.", (1000, 0), 5000, 60, "9.20 a.m."),
    ("09:45", "The Morcourt valley", "The main Morcourt valley runs from Morcourt south to its head by the Roman road. In it stand thirteen German batteries or parts of batteries, with camps, canteens and a pay office. About 9.30 the armoured cars on the Roman road, ahead of the infantry, fire down it. The 12th Australian Brigade crosses it with the R.H.A.'s guns firing down its length and takes 29 guns; its 46th Battalion is on the plateau beyond about 10, the 45th on the Red Line at 10.19. The II/152nd, which marched up the Roman road with a field gun, is overrun. On the spur south of Morcourt the I/55th and III/15th break away on both flanks about 10. Beside the river the 4th Australian Brigade's 14th Battalion, five of its six tanks hit, goes into Morcourt from the west and takes 300 prisoners, and the 15th Battalion clears Cerisy and is held south-east of it.", (3500, 4300), 5000, 30, None),
    ("10:30", "Across the Luce", "About 10.30 the 3rd Cavalry Division crosses the Luce at Ignaucourt, 'just as the Canadian infantry were reaching the second objective'. Up the valley the 1st Canadian Brigade's tanks have silenced Ignaucourt and Cancelette Wood, and at 10.40 the Germans are 'on the run' and the tanks take Cayeux. To the south the 7th Canadian Brigade comes up to the Red Line between 10.20 and 11, a platoon of the Royal Canadian Regiment in the east edge of Mézières. The whippets make '7 miles an hour' on a road and 'not more than half this' across country: they cannot keep up with the horses, and the horses cannot follow them under fire.", (-500, -3500), 7000, 20, "10.30 a.m."),
    ("10:45", "Framerville", "Beyond the old Amiens line the armoured cars are loose. They shot up the dumps at La Flaque and disabled a train, and two miles further east they split. Two cars under Rollings and two under Herd went to Framerville and shot up a transport column; by pigeon at 10.30 and 11.05, 'Australian flag hoisted at 11.15 on German Corps H.Q.' Whose headquarters it was, Bean is not sure. By 10.40 two cars were in Proyart, where they 'machine-gunned soldiers sitting at breakfast'. Past Harbonnières the 5th Dragoon Guards found the old line empty. Beyond it stands a railway gun 'which was actually shooting'; an aeroplane bombed its engine, and its crew is taken. The squadrons ride round the north and east of Vauvillers to a defended copse south of it, then fall back on the Australians: 'little more than an hour', for 2 officers, 56 men and 122 horses.", (7000, 2300), 6500, 30, None),
    ("11:15", "Harbonnières", "The 15th Australian Brigade, with the Queen's Bays and a tank, takes the valley south-west of Harbonnières and the village 'towards 11', and the 59th Battalion puts the Australian flag on the church tower. South-west of the village two troops of the Bays charged a transport escort, took or killed 46, and held on there with the whippets. The 8th Australian Brigade did not wait for its Mark V* tanks: its patrols found the old line empty, and by 11.30 its battalions are on it. On the right the 15th throws back a flank to the railway, because the Canadians are not yet up. South of the railway the I and II/376th, sent over it at 9.15, met the cavalry and whippets from Guillaucourt, and at 11 'their scattered line broke'.", (4700, 300), 5000, 60, None),
    ("12:10", "The 4th Canadian Division", "The Canadian 4th Division, which began to move at 5.20, crossed the Luce at Domart and Démuin, and was ready on the Moreuil-Démuin road at 10.30, goes forward at 12.10 with the 30 Mark V* of the 1st Tank Battalion, each carrying infantry machine-gunners. It halts on the Mézières-Ignaucourt road until 1.30 to let the tanks through. Ahead of it the Canadian Cavalry Brigade entered Fresnoy, 'almost empty', which the Germans took back, and Beaucourt, with about 300 prisoners; at noon the Royal Canadian Dragoons lie 1,000 yards north-west of Beaucourt and attack on foot. The 1st Reserve Division, whose counter-attack groups came down the Roye road at 5.20, has come up since 10.30 on a line from Fresnoy to Beaucourt Wood, and Regiment Bellmann holds the wood. Brutinel's Independent Force of motor machine guns and cyclists works along the Roye road.", (-3000, -5000), 7000, 30, "12.10 p.m."),
    ("12:30", "Beside the Somme", "Beside the river the old Amiens line is taken last. The 48th Battalion went at 10.55, three of its Mark V* already hit at Hope Wood. Its right company walked onto the line unopposed; the centre and left crossed the third valley under fire from eight batteries north of the Somme, and the whole objective was taken by 12.10 for about 60 casualties. At 12.30 the 16th Battalion 'rushed the old trenches', with 200 prisoners and 12 machine guns, but its patrols find Méricourt full of Germans, and its left is brought back 600 yards to the 15th Battalion on the river by Morcourt. The guns across the river have fired into the Australian flank since 8.20. The Australian guns were forbidden to answer until about 11, because the III Corps kept reporting its objectives taken; at 12.30 they begin on Chipilly.", (4600, 5300), 5000, 30, "12.30 p.m."),
    ("13:15", "Caix", "Behind the cavalry the 2nd Canadian Brigade left the Red Line about noon and met no organised resistance; its 10th Battalion is on the Blue Line east of Caix at 1.15, the 7th at 2.35. The 9th Cavalry Brigade's head waited at Guillaucourt from 11 to 11.15; then the 19th and 15th Hussars galloped for the Blue Line and reached it about 1, the nine whippets covering them. The cavalry had 'no orders from the Cavalry Corps to go farther'. Before 1.30 the Australian Corps has every objective but on its two flanks. At 1.15 the 57th Battalion asks its neighbours to go on with it; they cannot, and no order comes.", (3600, -2600), 5000, 120, "1.15 p.m."),
    ("14:00", "Le Quesnel", "Ten tanks of the 1st Tank Battalion's A Company make for Le Quesnel. 'Nine received direct hits at 70 yards range from a field battery, a thousand yards south of Beaucourt Wood': two guns hidden in corn stooks and two in a sunken road. Six of B Company pass north of the wood to the Blue Line and bring their machine-gunners back 1,500 yards; four more reach it about 3.30. The 11th Canadian Brigade is stopped before Beaucourt Wood beside the cavalry, two of the 54th Battalion's three tanks on fire. The Royals of the 6th Cavalry Brigade were sent up at 1.", (-300, -5300), 4000, 60, None),
    ("15:00", "Chipilly holds", "North of the river the Chipilly spur, with 'splendid all-round observation, extending westwards as far as Corbie', has not been taken. At intervals until 2.25 Chipilly was 'invisible through churning shell-smoke', and the German batteries gave up two of their sites, which the 58th Division occupied. At 3 the 2/2nd London of the 173rd Brigade attacks from Malard Wood without a bombardment, cancelled on a false air report. It meets 'a storm of bullets' from Chipilly and Gressaire Wood and falls back to the wood. The 53rd Brigade's men cut off west of Gressaire Wood were ordered back at 10.30, and scattered.", (2800, 8100), 4500, 120, "3 p.m."),
    ("16:30", "Beaucourt Wood", "About 4.30 the 11th Canadian Brigade's 54th and 102nd Battalions, with the 75th, 'rushed the wood' and hold its southern edge down to the Roye road. The German account has the wood's defenders fall back on Le Quesnel 'about 2.15 p.m.'; its times may be on a clock an hour ahead. The 12th Canadian Brigade left a company against the north of the wood, where Tait of the 78th won the Victoria Cross, and its 78th and 38th Battalions reach the 7th Cavalry Brigade's line on the south edge of Cayeux Wood about 4.45. That brigade's 7th Dragoon Guards had charged machine-gunners there and galloped through the wood, taking 12 machine guns and a field battery, and the 17th Lancers have held it since.", (900, -5300), 6000, 60, "4.30 p.m."),
    ("17:30", "The reserves", "The German reserves have been coming up all afternoon. The 107th Division came by lorry up the Roman road from south of Péronne, advanced from Foucaucourt at 1, and stopped on a line from Framerville to Proyart about 1,000 yards short of the old Amiens line. In mid-afternoon 400 Germans came out of the dip at Proyart; the R.H.A. opened on them, and 150 ran back. The 243rd Division's head reaches Proyart at 5.30. The 109th Division, alarmed at 6 this morning in its billets at Vauvillers, Framerville and Vrély, now holds three miles from Framerville to the Luce. The 6th Canadian Brigade, which left the Red Line about 4.30, reaches the Blue Line 'without incident' and finds no Australians on its left. Towards 6 Foch visits Haig and hears of 'over 15,000 prisoners'.", (6500, 1500), 7000, 300, "5.30 p.m."),
    ("19:20", "From Beaufort", "The 119th Division, from near Roye, began to reach Vrély at 2. Ordered at 5.15 to attack towards Caix between the Beaufort-Caix valley and the Luce, one of its regiments goes forward from Beaufort about 7.20, 'at sundown' in Bean's words, with little artillery, and is stopped a mile on. The British saw shelling and a counter-attack gathering at Beaufort about 8.30; the German times may be on a clock an hour ahead. The last shots are fired between 9 and 10.", (4300, -6200), 4000, 120, "7.20 p.m."),
    ("21:00", "Night", "Between 9.15 and 9.30 the French take Fresnoy from the south, west and east; they took Mézières at 3, with the 153rd Division's light tanks. The night line runs on the old Amiens line from the river by Morcourt to east of Harbonnières, back to the railway, east of Caix, along the south edges of Cayeux Wood and Beaucourt Wood to the Roye road, and back along the road to the White House. Le Quesnel and Chipilly are still German: north of the Somme the 175th Brigade attacked at 7.30, 'nothing effected', and the 2/10th London went forward to the road elbow north-west of Chipilly, to hold it until midnight. The Fourth Army has lost, 'as near as can be computed', under nine thousand men; the German Second Army 650 to 700 officers and 26,000 to 27,000 men, more than two-thirds of them prisoners, and more than 400 guns. The Canadians' 75th Battalion is in Le Quesnel by 5.30 next morning. The line has gone forward 6 to 11 km in the day. Ludendorff called the 8th 'the black day of the German Army'.", (2500, -1000), 14000, 120, None),
]
# Each chapter as the narrator speaks it (docs/specs/narration.md, Period scripts): the same facts in the prose of a
# 1918 staff communiqué, numbers written as they are said. "Enemy" in the text's own words becomes "the Germans"; the
# quoted "full of enemy infantry" is put in reported speech, without the word. I.R. and F.A.R. are said as Infantry
# Regiment and Field Artillery Regiment, the R.H.A. as the Royal Horse Artillery, the Mark V* as the Mark Five Star.
# Chapters whose line waits for the line before to end, so it is not cut off (docs/specs/narration.md, The line and
# its chapter). Their title and caption wait with it; the map does not.
JOINED = {'Accroche Wood', 'Through the first wave', 'The Morcourt valley', 'Beside the Somme', 'Le Quesnel', 'From Beaufort'}
# Chapters whose script is cut to fit their time on screen: they may leave facts out, which the panel still shows.
BRIEF = {'Hourges', 'The mist lifts', 'Wiencourt and Guillaucourt', 'Caix', 'The reserves'}

NARRATION = {
    "The mist": "Thursday, the eighth of August, nineteen eighteen, east of Amiens. The Canadian Corps and the Australian Corps lay out upon their tapes, less than three hundred yards from the Germans, on a front from the Roye road south of Hourges to the Somme. The Third Corps carried the line on north of the river, and the French First Army south of the Canadians. The Canadians had taken over their front only two hours before zero; the Australian brigades had come up mostly between midnight and one-thirty. The night was moonless. From three o'clock a mist rose, and by three-thirty 'it was difficult to see more than twenty yards'. A German bombardment fell by the Villers-Bretonneux railway for three-quarters of an hour, covering a raid by Infantry Regiment One Hundred and Forty-eight, which found the trenches empty. The attack was to open with no bombardment before it. Whether the surprise would hold, and how far the Canadians and the Australians could go before the German reserves came up, the day was to show.",
    "Zero": "At twenty minutes past four the main two thousand guns of the Fourth Army 'started almost with a single crash'; the Third Corps' guns went a minute early. There had been no bombardment before them. A third of the guns fired the creeping barrage, and behind it seven divisions went forward together on a front of sixteen kilometres. The tanks had begun to move at eight minutes past four, in second gear, while aircraft droned over the line to hide their engines; of four hundred and thirty-five tanks, four hundred and thirty went into action that day. The German guns replied five minutes later, and soon stopped. In the fog a man could see ten yards, and the brigades broke up from the start into small groups.",
    "Hourges": "On the right the Ninth Canadian Brigade attacked south-east from its bridgehead at Hourges, the Luce, a marsh two hundred to three hundred yards wide, on its left. A Company of the Fifth Tank Battalion came up in file along the Roye road over Domart bridge, 'a narrow defile about two hundred yards long'. Four minutes after zero its last tank was hit a hundred and fifty yards past the bridge; its tanks went on to ditch in the swamp. The Forty-third went round the north of Rifle Wood, the Hundred and Sixteenth along the Luce for Hamon Wood, the Fifty-eighth for Démuin. The Eighth Canadian Brigade's First Canadian Mounted Rifles took Hangard. Beside them the French Forty-second Division went forward six hundred yards, then waited for its barrage.",
    "Accroche Wood": "By the Somme the fog was thickest: a man 'could not see his own outstretched hand'. The Ninth Australian Brigade went through and round Accroche Wood, in the German front line, and its Thirty-fourth Battalion had the wood cleared by five. The brigade crossed Gailly Ridge, and at five forty-five went down into the long valley beyond. On its left the Eleventh Australian Brigade went over the ridge and along the flats beside the river. In front of them Infantry Regiments Thirteen and Fifty-five of the Thirteenth Division, and the Third Battalion of the Ninety-seventh, of the Hundred and Eighth Division, just then coming into the line, were overrun in the fog.",
    "Marcelcave": "The railway was the boundary between the two corps, and they reached Marcelcave together. The Seventh Australian Brigade had broken through the main line of Infantry Regiment Eighteen three hundred yards west of Card Copse, where Gaby won the Victoria Cross, taking fifty men and four machine guns; of the seven hundred and fifteen men the regiment had forward, fifty-eight got away. Two companies of the Australian Twenty-first Battalion kept along the railway, and helped the Canadians at an orchard by Jean Rouxin Mill. At six twenty-three, as the heavy barrage lifted, the Fourth Canadian Brigade's Nineteenth Battalion, with the Canadian Twenty-first and two tanks, went into Marcelcave south of the railway. The Australians reached the Green Line, the first objective, between six twenty-five and six fifty-five. Shortly after six the mist began to thin: a hundred yards, and half an hour later two hundred.",
    "The valley with the guns": "North of the railway the Green Line lay just beyond the long valley that runs south from Cerisy past Lamotte-Warfusée; in it stood the four batteries of Field Artillery Regiment Seventy-nine, between Marcelcave and Warfusée. The Fifth Australian Brigade's Nineteenth and Twentieth Battalions had taken the old inner Amiens line, and the Seventeenth and Eighteenth went through either side of Warfusée. Two battalion headquarters of Infantry Regiment One Hundred and Fifty-two were taken at the west end of the village about seven, and the brigade was on the Green Line by seven-ten. The commander of Infantry Regiment Fifteen, Major von Bila, was mortally wounded at the east end of Lamotte. Field batteries for the next phase were coming up behind, and at seven-forty the first armoured car was towed over the wreckage into Warfusée by tanks. The Australians had lost under a thousand men to the Green Line.",
    "The mist lifts": "'At eight o'clock, the mist lifted like a curtain' on the Somme. The first phase was done almost everywhere; the Third Canadian Brigade, held three-quarters of an hour at a trench north of Aubercourt, arrived a little after eight. Behind the line the Australian Fifth and Fourth Divisions and three Canadian brigades had formed to go through. North of the Somme the Second Tenth London had Sailly-Laurette.",
    "Through the first wave": "At eight-twenty the second phase began, with no creeping barrage. Tanks led, sections of field guns close behind, and aircraft dropped smoke bombs before the villages. The Seventh Canadian Brigade went on from the Green Line with nineteen tanks of the Fifth Tank Battalion; the First Canadian Brigade followed up the Luce valley ten to twenty minutes later. The Fifth Canadian Brigade went through the Fourth Canadian at eight-twenty, ten tanks a quarter of an hour behind it. North of the railway the Fifteenth and Eighth Australian Brigades of the Australian Fifth Division, and the Twelfth and Fourth Australian of the Fourth, went through. In the Eighth Brigade's path a field battery half a mile off hit six tanks in quick succession, and a seventh that charged it.",
    "Wiencourt and Guillaucourt": "The valley west of Wiencourt, with Pieuret Wood, was found full of infantry and heavy guns; two tanks turned it from the south. The Fifth Canadian Brigade had Wiencourt by nine-twenty, and Guillaucourt half an hour later with the nine whippets, six from the south, three from the north. East of Wiencourt the Hundred and Seventeenth Division's three resting battalions, up from Harbonnières and Guillaucourt, had come together; shortly after nine, tanks, aircraft and infantry attacked them, and the northern battalion gave way first. The First Cavalry Brigade and its whippets rode through the Fifteenth Australian Brigade about nine-twenty, south of Bayonvillers.",
    "The Morcourt valley": "The main Morcourt valley runs from Morcourt south to its head by the Roman road. In it stood thirteen German batteries or parts of batteries, with camps, canteens and a pay office. About nine-thirty the armoured cars on the Roman road, ahead of the infantry, fired down it. The Twelfth Australian Brigade crossed it with the Royal Horse Artillery's guns firing down its length, and took twenty-nine guns; its Forty-sixth was on the plateau beyond about ten, the Forty-fifth on the Red Line at ten nineteen. The Second Battalion of the Hundred and Fifty-second, which had marched up the Roman road with a field gun, was overrun. On the spur south of Morcourt the First Battalion of the Fifty-fifth and the Third of the Fifteenth broke away on both flanks about ten. Beside the river the Fourth Australian Brigade's Fourteenth Battalion, five of its six tanks hit, went into Morcourt from the west and took three hundred prisoners; and the Fifteenth Battalion cleared Cerisy and was held south-east of it.",
    "Across the Luce": "About ten-thirty the Third Cavalry Division crossed the Luce at Ignaucourt, 'just as the Canadian infantry were reaching the second objective'. Up the valley the First Canadian Brigade's tanks had silenced Ignaucourt and Cancelette Wood; at ten-forty the Germans were 'on the run', and the tanks took Cayeux. To the south the Seventh Canadian Brigade reached the Red Line between ten-twenty and eleven, a platoon of the Royal Canadian Regiment in the east edge of Mézières. The whippets made 'seven miles an hour' on a road and 'not more than half this' across country: they could not keep up with the horses, nor the horses follow them under fire.",
    "Framerville": "Beyond the old Amiens line the armoured cars were loose. They had shot up the dumps at La Flaque and disabled a train, and two miles further east they split. Two cars under Rollings and two under Herd went to Framerville and shot up a transport column; by pigeon at ten-thirty and five past eleven: 'Australian flag hoisted at eleven fifteen on German Corps H.Q.' Whose headquarters, Bean is not sure. By ten-forty two cars were in Proyart, where they 'machine-gunned soldiers sitting at breakfast'. Past Harbonnières the Fifth Dragoon Guards found the old line empty. Beyond it stood a railway gun 'which was actually shooting'; an aeroplane bombed its engine, and its crew was taken. The squadrons rode round the north and east of Vauvillers to a defended copse south of it, then fell back on the Australians: 'little more than an hour', for two officers, fifty-six men and a hundred and twenty-two horses.",
    "Harbonnières": "The Fifteenth Australian Brigade, with the Queen's Bays and a tank, took the valley south-west of Harbonnières and the village 'towards eleven', and the Fifty-ninth Battalion put the Australian flag on the church tower. South-west of the village two troops of the Bays had charged a transport escort, taken or killed forty-six, and held there with the whippets. The Eighth Australian Brigade did not wait for its Mark Five Star tanks: its patrols found the old line empty, and by eleven-thirty its battalions were on it. On the right the Fifteenth threw back a flank to the railway, the Canadians not yet being up. South of the railway the First and Second Battalions of the Three Hundred and Seventy-sixth, sent over it at nine-fifteen, met the cavalry and whippets from Guillaucourt, and at eleven 'their scattered line broke'.",
    "The 4th Canadian Division": "The Canadian Fourth Division, moving from five-twenty over the Luce at Domart and Démuin, was ready on the Moreuil-Démuin road at ten-thirty. At ten past twelve it went forward with the thirty Mark Five Star of the First Tank Battalion, each carrying infantry machine-gunners, and halted on the Mézières-Ignaucourt road until one-thirty to let the tanks through. Ahead, the Canadian Cavalry Brigade had entered Fresnoy, 'almost empty', which the Germans took back, and Beaucourt, with about three hundred prisoners; at noon the Royal Canadian Dragoons lay a thousand yards north-west of Beaucourt, attacking on foot. The First Reserve Division, whose counter-attack groups came down the Roye road at five-twenty, had come up since ten-thirty on a line from Fresnoy to Beaucourt Wood, Regiment Bellmann holding the wood. Brutinel's Independent Force of motor machine guns and cyclists worked the Roye road.",
    "Beside the Somme": "Beside the river the old Amiens line was taken last. The Forty-eighth Battalion went at ten fifty-five, three of its Mark Five Star already hit at Hope Wood. Its right company walked onto the line unopposed; the centre and left crossed the third valley under fire from eight batteries north of the Somme, and the whole objective was taken by ten minutes past twelve, for about sixty casualties. At twelve-thirty the Sixteenth Battalion 'rushed the old trenches', with two hundred prisoners and twelve machine guns; but its patrols found Méricourt full of Germans, and its left was brought back six hundred yards to the Fifteenth Battalion on the river by Morcourt. The guns across the river had fired into the Australian flank since eight-twenty. The Australian guns were forbidden to answer until about eleven, because the Third Corps kept reporting its objectives taken; at twelve-thirty they began on Chipilly.",
    "Caix": "The Second Canadian Brigade left the Red Line about noon and met no organised resistance; its Tenth was on the Blue Line east of Caix at one-fifteen, the Seventh at two thirty-five. The Ninth Cavalry Brigade's head waited at Guillaucourt from eleven to eleven-fifteen; then the Nineteenth and Fifteenth Hussars galloped for the Blue Line, reaching it about one. The cavalry had 'no orders from the Cavalry Corps to go farther'. Before one-thirty the Australian Corps had every objective but on its two flanks. At one-fifteen the Fifty-seventh Battalion asked its neighbours to go on with it; they could not, and no order came.",
    "Le Quesnel": "Ten tanks of the First Tank Battalion's A Company made for Le Quesnel. 'Nine received direct hits at seventy yards range from a field battery, a thousand yards south of Beaucourt Wood': two guns hidden in corn stooks, two in a sunken road. Six of B Company passed north of the wood to the Blue Line and brought their machine-gunners back fifteen hundred yards; four more reached it about three-thirty. The Eleventh Canadian Brigade was stopped before Beaucourt Wood beside the cavalry, two of the Fifty-fourth Battalion's three tanks on fire. The Royals of the Sixth Cavalry Brigade had been sent up at one.",
    "Chipilly holds": "North of the river the Chipilly spur, with 'splendid all-round observation, extending westwards as far as Corbie', had not been taken. At intervals until two twenty-five Chipilly was 'invisible through churning shell-smoke', and the German batteries gave up two of their sites, which the Fifty-eighth Division occupied. At three the Second Second London of the Hundred and Seventy-third Brigade attacked from Malard Wood without a bombardment, cancelled on a false air report. It met 'a storm of bullets' from Chipilly and Gressaire Wood, and fell back to the wood. The Fifty-third Brigade's men cut off west of Gressaire Wood had been ordered back at ten-thirty, and scattered.",
    "Beaucourt Wood": "About four-thirty the Eleventh Canadian Brigade's Fifty-fourth and Hundred and Second Battalions, with the Seventy-fifth, 'rushed the wood', and held its southern edge down to the Roye road. The German account has the wood's defenders fall back on Le Quesnel 'about two fifteen p.m.'; its times may be on a clock an hour ahead. The Twelfth Canadian Brigade left a company against the north of the wood, where Tait, of the Seventy-eighth, won the Victoria Cross; and its Seventy-eighth and Thirty-eighth Battalions reached the line of the Seventh Cavalry Brigade on the south edge of Cayeux Wood about four forty-five. That brigade's Seventh Dragoon Guards had charged machine-gunners there and galloped through the wood, taking twelve machine guns and a field battery, and the Seventeenth Lancers had held it since.",
    "The reserves": "The German reserves had been coming up all afternoon. The Hundred and Seventh Division came by lorry up the Roman road, and stopped on a line from Framerville to Proyart, about a thousand yards short of the old Amiens line. The head of the Two Hundred and Forty-third Division reached Proyart at five-thirty, and the Hundred and Ninth Division held three miles from Framerville to the Luce. The Sixth Canadian Brigade reached the Blue Line 'without incident', and found no Australians on its left. Towards six Foch visited Haig, and heard of 'over fifteen thousand prisoners'.",
    "From Beaufort": "The Hundred and Nineteenth Division, from near Roye, began to reach Vrély at two. Ordered at five-fifteen to attack towards Caix, between the Beaufort-Caix valley and the Luce, one regiment went forward from Beaufort about seven-twenty, 'at sundown' in Bean's words, with little artillery, and was stopped a mile on. The British saw shelling and a counter-attack gathering at Beaufort about eight-thirty; the German times may be on a clock an hour ahead. The last shots were fired between nine and ten.",
    "Night": "Between nine fifteen and nine-thirty the French took Fresnoy from the south, west and east; they had taken Mézières at three, with the light tanks of the Hundred and Fifty-third Division. The night line ran on the old Amiens line from the river by Morcourt to east of Harbonnières, back to the railway, east of Caix, along the south edges of Cayeux Wood and Beaucourt Wood to the Roye road, and back along the road to the White House. Le Quesnel and Chipilly were still German: north of the Somme the Hundred and Seventy-fifth Brigade attacked at seven-thirty, 'nothing effected', and the Second Tenth London went forward to the road elbow north-west of Chipilly, to hold it until midnight. The Fourth Army had lost, 'as near as can be computed', under nine thousand men; the German Second Army six hundred and fifty to seven hundred officers and twenty-six thousand to twenty-seven thousand men, more than two-thirds of them prisoners, and more than four hundred guns. The Canadians' Seventy-fifth Battalion was in Le Quesnel by five-thirty next morning. The line had gone forward six to eleven kilometres in the day. Ludendorff called the eighth 'the black day of the German Army'.",
}
assert set(NARRATION) == {c[1] for c in CHAPTERS}, "every chapter has a narration script, and no script lacks a chapter"
assert not BRIEF - set(NARRATION) and not JOINED - set(NARRATION), "a joined or brief title that is not a chapter"
events = [dict(t=t, title=a, text=b, narration=NARRATION[a], **({"joined": True} if a in JOINED else {}), **({"brief": True} if a in BRIEF else {}), at=list(at_), view=v, speed=s, **({"when": w} if w else {})) for t, a, b, at_, v, s, w in CHAPTERS]
for e in events:  # without `when` the card speaks the nearest hour (app.js chapterWhen), so it must be near the frame's clock
    s = sec(e["t"]); hh = [n % 12 or 12 for n in (s // 3600, s // 3600 + 1)]; num = re.search(r"\d+", e.get("when", ""))
    assert not num or int(num[0]) in hh, (e["t"], e["when"], "the card's hour is not the frame's")
    assert "when" in e or abs(s - math.floor(s / 3600 + 0.5) * 3600) <= 15 * 60, (e["t"], e["title"], "give it a when")
    assert e["speed"] in (1, 2, 5, 10, 20, 30, 60, 120, 300, 600, 1800, 3600, 7200), (e["title"], e["speed"], "not a speed the menu offers (sim.js SPEEDS)")
    assert on_map(e["at"], 500 if e["view"] < 2 * HALF_EXTENT else -1), (e["title"], e["at"])
assert [sec(e["t"]) for e in events] == sorted(sec(e["t"]) for e in events)

OUTCOME = {"result": "Allied victory: the British Fourth Army and the French First Army broke the German line east of Amiens and went forward 6 to 11 km in the day", "losses": [
    ["canadian", "3,500 by the British official history; 3,868 by the Canadian, 1,036 of them killed, 2,803 wounded and 29 prisoners (Nicholson, as canadiansoldiers.com quotes him). The corps took 114 officers, 4,919 men and 161 guns."],
    ["australian", "3,000 by the British official history: under a thousand to the Green Line, and about another thousand to the Red and Blue Lines. The corps took 183 officers, 7,742 men and 173 guns."],
    ["british", "The III Corps 1,700 and the Cavalry Corps 600; the 5th Dragoon Guards lost 2 officers, 56 men and 122 horses. Of 435 tanks, 430 went into action; by 12 August six were fit for battle (Kearsey). The R.A.F. lost 44 aircraft, and 52 more were wrecked or damaged."],
    ["french", "3,500 for the First Army (Fuller). The French took 150 officers and 3,200 men."],
    ["german", "650 to 700 officers and 26,000 to 27,000 men, more than two-thirds of them prisoners, and more than 400 guns (the German monograph, in the British official history). The Fourth Army's cages took 281 officers and 12,134 men on the 8th, from twenty regiments of eight divisions."]],
    "note": "Ludendorff called it 'the black day of the German Army'; the German monograph, 'the greatest defeat which the German Army had suffered since the beginning of the War'. Clock times are British summer time (GMT+1), which French summer time matched; German clocks read an hour later, and the German times may be on either clock. The battle went on to 11 August: for the four days the British lost 22,202 and the French 24,232 (Clodfelter)."}
SOURCES = [
    "Brig.-Gen. Sir James E. Edmonds, <i>Military Operations France and Belgium 1918</i>, vol. IV, <i>8th August-26th September: The Franco-British Offensive</i> (London: HMSO, 1947), <a href='https://archive.org/details/mil-ops-fr-belg-1918-v-4' target='_blank'>archive.org</a>: chapters III to V, the notes on the French and on the Germans, and Appendices I to III, read from the OCR text. The Canadian and III Corps times, the tanks' fates, the German reserves and the losses.",
    "C. E. W. Bean, <i>Official History of Australia in the War of 1914-1918</i>, vol. VI (Sydney: Angus and Robertson, 1942), chapter XIV, 'Der Schwarze Tag', and chapter XIII, <a href='https://www.awm.gov.au/collection/C1416651' target='_blank'>Australian War Memorial</a>: the mist, the Australian times, the armoured cars, the railway gun, the German side from the regimental histories and the Reichsarchiv monograph. About half of chapter XIV was read, chosen by clock times and unit names.",
    "Lt.-Gen. Sir A. W. Currie, <i>Canadian Corps Operations during the Year 1918: Interim Report</i> (Ottawa, 1919), pp. 33-39, and J. F. B. Livesay, <i>Canada's Hundred Days</i> (Toronto, 1919), pp. 34-47 and 70-73, both on archive.org: the Canadian front, the three objective lines, the Luce and the Domart bridge.",
    "canadiansoldiers.com, 'Amiens' (read 28 November 2026), for G. W. L. Nicholson's Canadian losses and some battalion times; Wikipedia, 'Battle of Amiens (1918)', for the tank and aircraft totals and the French and German losses (Fuller, Kearsey, Clodfelter), and its pages on the German 27th, 117th, 119th and 1st Reserve Divisions; <i>Histories of Two Hundred and Fifty-one Divisions of the German Army</i> (Washington, 1920) for the 13th and 41st Divisions.",
    "Places and ground: OpenStreetMap contributors (ODbL), " + O["source"].split(", ", 1)[1] + ", for the villages, woods, the Somme and its canal and ponds, the Luce, the roads and the Amiens-Chaulnes railway. The roads are today's: the Roye road is drawn on its modern line, which runs south of Beaucourt and Le Quesnel. The A29 motorway is left out. Sunrise 5.28 and sunset 8.22, British summer time, from the NOAA formulae; the moon a day old. Timeanddate.com for the summer-time changes of 1918.",
    "Terrain: " + T["source"] + ", 30 m, sampled to 28.6 m. A surface model: woods and villages stand a few metres proud.",
    "What is reconstructed. No trench map was read, so the front lines, the inner and outer Amiens lines and the Green and Red Lines are traced from the texts to 400 or 500 m, and Hamon, Rifle, Cayeux, Malard, Celestins, Gressaire, Buchanan and Pieuret Woods, Courcelles, La Flaque, the White House and Card Copse are placed from the texts and labelled 'about here'. A brigade is one block at the middle of what its battalions did, and its strength is the July average on the books; a cavalry brigade is drawn as 1,500 men. The strengths marked in the units' names as not found, German and French, where the 43rd Reserve Division's regiment north of the Somme stood, the Independent Force's 1,000, the billets of the 109th Division's regiments, which 117th and 225th regiment held where, the German batteries' places, the hours of the cavalry's and the reserves' approach marches, the 7th Dragoon Guards' charge at about 11, the battery that burnt the Mark V* at about 2, and where the tanks rallied are inferred. The French are drawn in outline from a two-page note in the British history. The 6th, 10th, 13th and 14th Australian Brigades, the 55th Brigade at the north edge, the 2nd Cavalry Division, the 32nd and 17th Divisions in reserve and the 1st Reserve Division's third regiment, east of Arvillers, are left out. The section of four tanks that went with the French is not drawn. The armoured cars are drawn as tanks, since there is no armoured-car type. The R.A.F. is in the story only.",
]
FOG = "rgba(222,225,230,{})"
TINTS = [dict(color=FOG.format(0.45), **{"from": START, "until": "06:10"}), dict(color=FOG.format(0.28), **{"from": "06:10", "until": "08:00"}),
         dict(color=FOG.format(0.12), **{"from": "08:00", "until": "09:50"})]  # thick from 3.30, thinning just after 6, lifted at 8, gone by nearly 10

battle = dict(
    id="amiens", name="Amiens", date="1918-08-08", dateText="8 August 1918",
    place="East of Amiens, between the Luce and the Somme, Somme, France",
    origin=dict(lat=LAT0, lon=LON0), extent=2 * HALF_EXTENT, start=START, end=END, sunrise="05:28", sunset="20:22", speed=60, lapse=3600, menPerDot=20,
    water=WATER, terrainExaggeration=2, contourInterval=5, trees=dict(density=0.003), fields=FIELDS, wind=dict(x=0.5, y=0.3),
    view=dict(x=0, y=0, width=2 * HALF_EXTENT),
    sides=dict(canadian=dict(name="Canadians (Canadian Corps, Currie)", color="#7a3f8c", light="#b18cc0", dark="#3f1f4a"),
               australian=dict(name="Australians (Australian Corps, Monash)", color="#3f7a4a", light="#86b98f", dark="#1f3f26"),
               british=dict(name="British (III Corps, the Cavalry Corps, the Tank Corps)", color="#3a5f9e", light="#7d9bd0", dark="#1d3561"),
               french=dict(name="French (First Army, Debeney: XXXI Corps)", color="#6d8fb5", light="#a9c0dc", dark="#36506e"),
               german=dict(name="Germans (Second Army, von der Marwitz)", color="#4a4a42", light="#8c8c80", dark="#22221e")),
    features=features, units=units, events=events, tints=TINTS, outcome=OUTCOME, sources=SOURCES,
)
battle["sound"] = {"kit": {"canadian": "uk", "australian": "uk", "british": "uk", "french": "fr", "german": "de"}}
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
