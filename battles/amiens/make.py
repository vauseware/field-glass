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
             label("the Somme", (-3400, 7350)), label("the Somme", (6800, 8150)), label("the Chipilly spur", (4150, 7550), rot=-75),
             label("Gailly Ridge (about here)", (-700, 5050), rot=-55), label("the Cerisy valley (about here)", (-250, 4300), rot=-70),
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
    ("t5b", "british", "5th Tanks, B Coy", "B Company, 5th Tank Battalion: Mark V", "", "armor", 13, {}),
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
    ("t8", "british", "8th Tanks", "8th Tank Battalion: Mark V", "", "armor", 24, {}),
    ("t15a", "british", "15th Tanks", "15th Tank Battalion, the half with the 5th Australian Division: Mark V*", "", "armor", 18, {}),
    ("t15b", "british", "15th Tanks", "15th Tank Battalion, the half with the 4th Australian Division: Mark V*", "", "armor", 18, {}),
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
    ("f153", "french", "153rd Division", "French 153rd Division, with two battalions of light tanks: its part on the map, in outline", "", "infantry", 2000, {}),
    # the German Second Army (Marwitz): north of the Somme
    ("g27", "german", "27th Div.", "27th (Württemberg) Division, fresh: a regiment's worth of it, the rest north of the map", "", "infantry", 2400, {}),
    ("g265", "german", "R.I.R. 265", "Reserve Infantry Regiment 265 (108th Division), north of the river since 6 August", "", "infantry", 1000, {}),
    ("gspur", "german", "the guns on the spur", "The batteries north of the Somme: the 8th Battery of F.A.R. 13 and at least eight more by Chipilly (one gun drawn for each)", "", "artillery", 400, dict(guns=8)),
    # south of the Somme: the line divisions, north to south
    ("g97", "german", "III/97th", "III Battalion, I.R. 97 (108th Division), in line on 1,200 yards", "", "infantry", 300, {}),
    ("g97s", "german", "I.R. 97", "I.R. 97 (108th Division): two companies of the support battalion and its headquarters, and the I/97th's reserve companies by Cerisy", "", "infantry", 400, {}),
    ("g55", "german", "I.R. 55", "Infantry Regiment 55 (13th Division), its forward battalions", "", "infantry", 700, {}),
    ("g13", "german", "I.R. 13", "Infantry Regiment 13 (13th Division), its forward battalions", "", "infantry", 700, {}),
    ("g15", "german", "I.R. 15", "Infantry Regiment 15 (13th Division), its forward battalions", "Maj. von Bila", "infantry", 700, {}),
    ("g55r", "german", "I/55th and III/15th", "The 13th Division's resting battalions I/55th and III/15th", "", "infantry", 570, {}),
    ("g13r", "german", "I/13th and II/203rd", "The I/13th and the II/203rd, the 13th Division's counter-attack battalion, with remnants", "", "infantry", 450, {}),
    ("gmorc", "german", "Morcourt valley batteries", "Thirteen batteries or parts of batteries in the Morcourt valley, with camps (one gun drawn for each)", "", "artillery", 600, dict(guns=13)),
    ("g152", "german", "I.R. 152", "Infantry Regiment 152 (41st Division), at Warfusée", "", "infantry", 970, {}),
    ("g152r", "german", "II/152nd", "II Battalion, I.R. 152, resting, with a field gun", "", "infantry", 480, {}),
    ("g18", "german", "I.R. 18", "Infantry Regiment 18 (41st Division): the 715 men forward", "", "infantry", 715, {}),
    ("g148", "german", "I.R. 148", "Infantry Regiment 148 (41st Division), south of the railway", "", "infantry", 1000, {}),
    ("gfar79", "german", "F.A.R. 79", "Field Artillery Regiment 79: four batteries in the Cerisy valley between Marcelcave and Warfusée (one gun drawn for each)", "", "artillery", 300, dict(guns=4)),
    ("g117a", "german", "117th Division", "117th Division, fresh: R.I.R. 11, R.I.R. 22 and I.R. 157 (which held where is not known), the south of its front", "Gen. Hoefer", "infantry", 2400, {}),
    ("g117b", "german", "117th Division", "117th Division, fresh: R.I.R. 11, R.I.R. 22 and I.R. 157 (which held where is not known), the north of its front", "Gen. Hoefer", "infantry", 2400, {}),
    ("g117r", "german", "117th rest battalions", "117th Division: the three resting battalions, two from Harbonnières and one from Guillaucourt", "", "infantry", 2400, {}),
    ("g225a", "german", "225th Division", "225th Division: a battalion of R.I.R. 217 at Hangard", "", "infantry", 800, {}),
    ("g225b", "german", "225th Division", "225th Division (R.I.R. 217, I.R. 373, R.I.R. 18), opposite the Hourges bridgehead", "", "infantry", 800, {}),
    ("g225c", "german", "225th Division", "225th Division, its left, 1,000 yards into the French sector", "", "infantry", 800, {}),
    ("g225s", "german", "225th school", "A scratch force of 500 from the 225th Division's school and transport", "", "infantry", 500, {}),
    ("g14b", "german", "14th Bavarian", "14th Bavarian Division, facing the French (strength not found)", "", "infantry", 800, {}),
    ("g14br", "german", "14th Bavarian rest battalion", "14th Bavarian Division: a resting battalion, driven through Beaucourt by the Canadian cavalry", "", "infantry", 400, {}),
    ("gbell", "german", "Regiment Bellmann", "Regiment Bellmann: the 192nd Division's three resting battalions, and a battalion of the 1st Reserve Division", "", "infantry", 1200, {}),
    ("gbtty", "german", "field battery", "The field battery a thousand yards south of Beaucourt Wood: two guns in corn stooks, two in a sunken road", "", "artillery", 100, dict(guns=4)),
    ("grgun", "german", "railway gun", "A railway gun on a broad-gauge spur, still firing, in a train of three", "", "artillery", 60, dict(guns=1)),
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
def smoke(name, at_, t0, t1, rate=8, spread=250): features.append(dict(type="smoke", name=name, at=list(map(round, at_)), rate=rate, spread=spread, **{"from": t0, "until": t1}))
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
    for s in times:
        t = fmt(s); h = h_at(iid, t); p = side_of(ahead_of(pose(iid, t), h, ahead), h, right)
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
    ("t4", (-7650, -1000), 95, "column"), ("t14", (-5850, 700), 125, "column"), ("t2", (-4400, 2000), 120, "column"),
    ("t13", (-2750, 4550), 115, "column"), ("tw15", (-5800, 2050), 110, "column"), ("tw8", (-5650, 3500), 110, "column"),
    ("t8", (-4300, 4950), 110, "column"), ("t15a", (-6200, 2700), 110, "column"), ("t15b", (-4900, 5300), 110, "column"),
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
assert set(KEYS) == set(BASE), set(KEYS) ^ set(BASE)
BUSY = {"skirmish", "firing", "charge", "retreat", "rout"}
for id in KEYS: assert state_at(id, END) not in BUSY, (id, state_at(id, END), "a last key busy holds time-lapse to the end")

# ---- assemble and check ----
for id in KEYS:
    if carried(id, "state") != "hidden" and sec(KEYS[id][-1]["t"]) < sec(END): KEYS[id].append(K(END, last(id)))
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
        assert kmh <= (8 if id in HEAVY else TOP[type]), (id, a["t"], b["t"], f"{kmh:.1f} km/h")  # a Mark V made under 5 mph
    state, wet = None, []
    for k in ks:
        state = k.get("state", state)
        if not (state == "hidden" or on_land((k["x"], k["y"]))): wet.append((k["t"], k["x"], k["y"]))
    assert not wet, (id, wet, "off the map or in the Somme")
    for st in {k["state"] for k in ks if "state" in k} - {"hidden", "column", "rout", "surrender"}:  # sim.js footprint's frontages
        F = (strength0 * 2.5 if st == "skirmish" else strength0 * 1.5 if extra.get("loose") else strength0 / extra.get("ranks", 2) * (1.0 if type == "cavalry" else 0.7))
        assert type in ("armor", "artillery") or F <= 2500, (id, st, f"{F:.0f} m wide: wider than a 1918 brigade's front")
    units.append(dict(id=id, side=side, name=name, short=short, commander=commander, type=type, strength=strength0, keys=ks, **extra))
for f in features:
    if f.get("type") == "smoke": assert on_land(f["at"]), (f.get("name"), f["at"])

# ---- chapters: (time, title, text, camera centre, metres across, playback speed, when) ----
# `when` holds the clock time the sources record, British summer time. Quotation marks only round words the note quotes.
CHAPTERS = [
    ("03:30", "The mist", "Thursday 8 August 1918, east of Amiens. The Canadian and Australian Corps lie out on their tapes in a thickening mist.", (-1000, 0), 20000, 300, "3.30 a.m."),
]
events = [dict(t=t, title=a, text=b, at=list(at_), view=v, speed=s, **({"when": w} if w else {})) for t, a, b, at_, v, s, w in CHAPTERS]
for e in events:  # without `when` the card speaks the nearest hour (app.js chapterWhen), so it must be near the frame's clock
    s = sec(e["t"]); hh = [n % 12 or 12 for n in (s // 3600, s // 3600 + 1)]; num = re.search(r"\d+", e.get("when", ""))
    assert not num or int(num[0]) in hh, (e["t"], e["when"], "the card's hour is not the frame's")
    assert "when" in e or abs(s - math.floor(s / 3600 + 0.5) * 3600) <= 15 * 60, (e["t"], e["title"], "give it a when")
    assert e["speed"] in (1, 2, 5, 10, 20, 30, 60, 120, 300, 600, 1800, 3600, 7200), (e["title"], e["speed"], "not a speed the menu offers (sim.js SPEEDS)")
    assert on_map(e["at"], 500 if e["view"] < 2 * HALF_EXTENT else -1), (e["title"], e["at"])
assert [sec(e["t"]) for e in events] == sorted(sec(e["t"]) for e in events)

OUTCOME = {"result": "Allied victory: the Fourth Army advanced 6 to 11 km in the day, and Ludendorff called it the black day of the German Army", "losses": []}
SOURCES = ["Terrain: " + T["source"] + ", 30 m, sampled to 28.6 m."]
TINTS = []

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
