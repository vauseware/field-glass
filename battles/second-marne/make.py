# Builds battles/second-marne/battle.json. Run from the repo root: python3 battles/second-marne/make.py
# Local metres from 49.0550N 3.5200E (x east, y north). The 9 km square holds the east half of the US 3rd Division's
# front on 15 July 1918: Mézy, Moulins and the Surmelin valley, the Moulins ridge, the Jaulgonne loop of the Marne, the
# Bois d'Aigremont and Fossoy, Gland on the west edge and Sauvigny on the east. Places are the research note's anchor
# table (OpenStreetMap, the IGN gazetteer, the IGN 1:50,000 map of about 1950), kept in latitude and longitude and
# converted once; lines are the note's, in local metres. Every place the note gives at 200 m or worse is labelled
# "about here". The Marne is OpenStreetMap's six riverbank ways and the woods are the OpenStreetMap woods the note keeps
# (osm.json, from fetch_osm.py). Clock times are Allied (French) summer time, GMT+1; German times are an hour ahead.
import json, math, re

HERE = "battles/second-marne/"
LAT0, LON0 = 49.0550, 3.5200
KX, KY = 111320 * math.cos(math.radians(LAT0)), 111320  # tools/fetch_terrain.py's metres per degree
def M(lat, lon): return (round((lon - LON0) * KX), round((lat - LAT0) * KY))
HALF_EXTENT = 4500
WATER = 50  # below the DEM's lowest cell (54 m): the river's surface and the flood plain differ by a few metres, so the Marne is a polygon

# ---- terrain ----
T = json.load(open(HERE + "terrain.json"))
COLS, SP = T["cols"], T["spacing"]; HALF = COLS * SP / 2
assert HALF == HALF_EXTENT, "terrain.json is not the battle's extent"
Z = [round(max(v, 0.1), 2) for v in T["z"]]  # the page reads exactly 0 as missing data; this DEM has none
if Z != T["z"]: T["z"] = Z; json.dump(T, open(HERE + "terrain.json", "w"), separators=(",", ":"))
def z(x, y):
    c, r = int((x + HALF) / SP), int((HALF - y) / SP)
    return T["z"][r * COLS + c] if 0 <= c < COLS and 0 <= r < COLS else None
def inside(x, y, poly):
    c = False
    for i in range(len(poly)):
        (xa, ya), (xb, yb) = poly[i], poly[i - 1]
        if (ya > y) != (yb > y) and x < xa + (xb - xa) * (y - ya) / (yb - ya): c = not c
    return c

# ---- OpenStreetMap (ODbL): the Marne and the woods ----
O = json.load(open(HERE + "osm.json"))
RIVER = [[tuple(p) for p in r["poly"]] for r in O["river"]]
RBOX = [(min(x for x, _ in r), max(x for x, _ in r), min(y for _, y in r), max(y for _, y in r)) for r in RIVER]
def wet(p): return any(b[0] <= p[0] <= b[1] and b[2] <= p[1] <= b[3] and inside(*p, r) for b, r in zip(RBOX, RIVER))
def on_map(p, margin=0): return max(map(abs, p)) < HALF_EXTENT - margin
def on_land(p): return on_map(p) and z(*p) is not None and z(*p) > WATER and not wet(p)
# The woods the note keeps (its section 1.5): the plateau woods (the Bois d'Aigremont block, the Moulins ridge from Moulin
# Ruiné through the Bois Brûlé to Les Étangs and the Bois de Condé, the Bois de la Jute), the north-bank woods above
# Chartèves and Jaulgonne, the slope woods north of the Paris-Metz road (north-west of Crézancy, the Bois de Bressay,
# east of Fossoy, east of Le Ru Chailly), and the strip between the river and the railway west of Mézy. The rest of
# OpenStreetMap's woods on the valley floor are post-war plantations and the gravel pits are not drawn.
KEEP = {"r283776.0", "r18169111.2", "r13415309.0",  # Moulins ridge and Bois de Condé; Bois d'Aigremont block; Jaulgonne and Chartèves woods
        "w42126700", "w382828717", "w1204246486", "w167609465",  # north-west of Crézancy; Bois de Bressay; the two woods east of Fossoy
        "w1204246483", "w1328095267", "w1328095268",  # the wood east of Le Ru Chailly (Company A, 30th)
        "w1204965495", "w1204965496", "w1204965498", "w1204965499", "w1204965501"}  # west of Mézy, river to railway
WOODS = {w["id"]: [tuple(p) for p in w["poly"]] for w in O["woods"] if w["id"] in KEEP}
assert set(WOODS) == KEEP, KEEP - set(WOODS)

# ---- places (WGS84), from the note's anchor table ----
PLACES = {
    'mezy': (49.06904, 3.50571), 'station': (49.06670, 3.50602), 'tuileries': (49.06613, 3.50442), 'moulins': (49.06073, 3.52139),
    'moulins_br': (49.05997, 3.51641), 'moulin_ruine': (49.0613, 3.5361), 'h219': (49.0630, 3.5463), 'f_trench': (49.0617, 3.5262),
    'mouth': (49.0689, 3.5200), 'right38': (49.0730, 3.5262), 'varennes': (49.07296, 3.54100), 'v_station': (49.07897, 3.53536),
    'j_bridge': (49.07685, 3.53173), 'jaulgonne': (49.08839, 3.53223), 'courtemont': (49.07262, 3.55083), 'barzy': (49.08620, 3.55234),
    'marcilly': (49.08017, 3.55929), 'reuilly': (49.05866, 3.56016), 'passy': (49.06058, 3.57126), 'sauvigny': (49.05429, 3.57606),
    'crezancy': (49.04755, 3.51044), 'paroy': (49.04835, 3.52320), 'launay': (49.04448, 3.52745), 'chanet': (49.03268, 3.52080),
    'connigis': (49.03165, 3.53076), 'connigis_ch': (49.03391, 3.53182), 'st_eugene': (49.02257, 3.53167), 'mousset': (49.02195, 3.52709),
    'janvier': (49.03262, 3.55005), 'etangs': (49.04140, 3.54942), 'jute': (49.02527, 3.51462), 'brule': (49.05550, 3.54045),
    'fossoy': (49.04895, 3.48070), 'ru_chailly': (49.05782, 3.48370), 'bretonnerie': (49.05347, 3.48834), 'herbennerie': (49.04253, 3.47475),
    'rocq': (49.03377, 3.48281), 'aigremont': (49.03965, 3.49136), 'greves': (49.02088, 3.49542), 'gland': (49.04830, 3.46293),
    'msp': (49.07575, 3.49072), 'msp_bridge': (49.0728, 3.4958), 'island_e': (49.0724, 3.4890), 'island_mezy': (49.0725, 3.5053),
    'chartevès': (49.07450, 3.50607), 'crossroads': (49.0614, 3.5026), 'bressay': (49.0554, 3.5089), 'nw_crezancy': (49.0538, 3.5023),
    'e_fossoy': (49.0512, 3.4957), 'e_ru_chailly': (49.0563, 3.4926), 'conde': (49.0338, 3.5770), 'charmes': (49.01837, 3.46225),
}
P = {k: M(*v) for k, v in PLACES.items()}
def off(p, dx=0, dy=0): return (round(p[0] + dx), round(p[1] + dy))

# ---- lines (local metres, from the note's section 1.3; OpenStreetMap simplified to about 60 m) ----
MARNE = [(-4500, -1270), (-3910, -1217), (-3512, -661), (-3181, 224), (-3118, 581), (-2585, 1722), (-2389, 1896), (-1997, 1976), (-1421, 1811),
         (-1242, 1889), (-557, 1859), (0, 1545), (205, 1595), (542, 2098), (856, 3223), (1304, 3506), (1485, 3529), (2130, 3315), (2483, 2848),
         (2833, 1730), (2998, 681), (3233, 354), (4005, 85), (4500, 250)]  # the centre line, for crossings
SURMELIN = [(0, 1545), (-96, 646), (-253, 569), (-299, 355), (-34, -387), (0, -946), (245, -2034), (676, -2800), (734, -3316), (1087, -3467), (2525, -4504)]
RAIL = [(-4500, -1410), (-3728, -1245), (-3198, -721), (-2840, 485), (-2390, 1047), (-1616, 1361), (-493, 1193), (32, 1295), (481, 1665), (934, 2516),
        (1499, 2803), (2034, 2734), (2463, 2385), (2613, 2052), (2884, 690), (3305, 185), (4062, 44), (4500, 170)]
BRANCH = [(-777, 1235), (-461, 934), (-154, -1356), (595, -2833), (728, -3372)]
PARIS_METZ = [(-4500, -1610), (-3202, -1423), (-2719, -982), (-1939, -669), (52, -580), (76, 545), (268, 1079), (612, 1505), (1673, 1994), (2165, 1979),
              (2595, 809), (2580, 493), (3113, -222), (4012, -672), (4500, -450)]
D4_MEZY = [(-789, -625), (-880, 35), (-1266, 713), (-1135, 1448), (-1758, 1734)]
RU_CHAILLY_RD = [P['ru_chailly'], (-1900, 500), (-1266, 713), (-700, 620), P['moulins_br']]  # from M50, through the crossroads to the Moulins bridge
D4_SOUTH = [(-757, -616), (-106, -2310), (410, -2650), (628, -3395)]
D85 = [(60, -575), (328, -623), (926, -2524)]
D3_NORTH = [(-4500, -900), (-3490, -83), (-2701, 1703), (-2276, 2183), (-1838, 2244)]
CHARTEVES_RD = [(-1354, 2329), (53, 2109), (854, 3635)]
RAIL_LINE = [(-2840, 485), (-2390, 1047), (-1616, 1361), (-493, 1193), (32, 1295), (481, 1665)]  # the outpost zone's main line, on the fill
AQ_7 = [(-3281, -1711), (-2611, -987)]  # the Aqueduct Line, three traces the note derives from the places ABMC names on it, ±300 m
AQ_30 = [(-2200, 100), (-1300, -50), (-800, 150)]
AQ_38 = [(-300, 300), (100, 450), (500, 650), (900, 720)]
WOODS_LINE = [P['janvier'], P['connigis_ch'], P['chanet'], (-900, -2000), (-2000, -1400), P['rocq'], P['charmes']]  # ±400 m
F_TRENCH = [(350, 950), (500, 550)]  # Company F's echelon, facing east, ±200 m

# ---- fields: all the open ground, in farm-sized parcels that each take their own furrows (after Belleau Wood) ----
def hashf(i, j, s=0): return ((i * 73856093 ^ j * 19349663 ^ s * 83492791) & 0xffff) / 0xffff
CELL, PARCEL, NP = 50, 900, 6
SEEDS = {(i, j): (i * PARCEL + (hashf(i, j, 1) - 0.5) * PARCEL * 0.8, j * PARCEL + (hashf(i, j, 2) - 0.5) * PARCEL * 0.8) for i in range(-NP, NP + 1) for j in range(-NP, NP + 1)}
def parcel(x, y): return min(SEEDS, key=lambda k: math.hypot(SEEDS[k][0] - x, SEEDS[k][1] - y))
WBOX = {k: (min(x for x, _ in w), max(x for x, _ in w), min(y for _, y in w), max(y for _, y in w)) for k, w in WOODS.items()}
def in_wood(p): return any(b[0] <= p[0] <= b[1] and b[2] <= p[1] <= b[3] and inside(*p, WOODS[k]) for k, b in WBOX.items())
N = 2 * HALF_EXTENT // CELL
cells = {}
for j in range(N):
    for i in range(N):
        x, y = -HALF_EXTENT + (i + 0.5) * CELL, -HALF_EXTENT + (j + 0.5) * CELL
        if not in_wood((x, y)): cells.setdefault(parcel(x, y), set()).add((i, j))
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
        s = next(iter(E)); ring = [s]; p = s
        while True:
            q = E[p].pop()
            if not E[p]: del E[p]
            if q == s: break
            ring.append(q); p = q
        r = [(-HALF_EXTENT + u * CELL, -HALF_EXTENT + v * CELL) for u, v in ring]
        k = max(range(len(r)), key=lambda n: math.hypot(r[n][0] - r[0][0], r[n][1] - r[0][1]))
        out.append(dp(r[:k + 1], 30)[:-1] + dp(r[k:] + [r[0]], 30)[:-1])
    return out
FIELDS = []
for key in sorted(cells):
    rs = rings(cells[key]); outer = [r for r in rs if area(r) > 20000]
    for o in outer:
        for hole in (r for r in rs if area(r) < -10000 and inside(*r[0], o)):  # bridged in, so even-odd and non-zero fills both leave it out
            k = min(range(len(o)), key=lambda n: math.hypot(o[n][0] - hole[0][0], o[n][1] - hole[0][1]))
            o[:] = o[:k + 1] + hole + [hole[0]] + o[k:]
        FIELDS.append([(round(x), round(y)) for x, y in o])

# ---- the clock: 15 July 1918, Allied summer time ----
def sec(t): h, m, *s = map(int, t.split(':')); return h * 3600 + m * 60 + (s[0] if s else 0)
def fmt(s): s = int(round(s)); return f"{s // 3600:02d}:{s % 3600 // 60:02d}" + (f":{s % 60:02d}" if s % 60 else "")
def plus(t, mins): return fmt(sec(t) + mins * 60)
START, END = "00:00", "23:30"

# ---- crossings: each a short span over the river, north bank first; a leg may cross the water only on one ----
def ahead(p, h, d): r = math.radians(h); return (p[0] + d * math.sin(r), p[1] + d * math.cos(r))
def span(c, h, pad=25):  # the stretch of water nearest c on the line through it along heading h, from bank to bank
    wets = [d for d in range(-400, 401, 5) if wet(ahead(c, h, d))]
    assert wets, (c, h, "no water on this line")
    d0 = min(wets, key=abs); a = b = d0
    while wet(ahead(c, h, a - 5)): a -= 5
    while wet(ahead(c, h, b + 5)): b += 5
    return [tuple(round(v) for v in ahead(c, h, d)) for d in (a - pad, b + pad)]  # [north bank, south bank]
X = {  # the note's crossing places, all inferred (section 3.2), with the heading from the north bank to the south
    'mezy_w': span((-1400, 1840), 180), 'mezy_e': span((-750, 1865), 180), 'r398': span((-2850, 1150), 115), 'i47': span(P['island_e'], 170),
    'fus': span((780, 2700), 106), 'r175': span((2600, 2500), 253), 'r128': span((3140, 520), 234), 'passy': span((3700, 190), 199),
}
BRIDGES = list(X.values())
def on_bridge(q): return any(math.dist(q, (a[0] + f / 20 * (b[0] - a[0]), a[1] + f / 20 * (b[1] - a[1]))) < 40 for a, b in BRIDGES for f in range(21))

# ---- features ----
def label(name, p, dx=0, dy=0, **kw): return dict(name=name, at=[round(p[0] + dx), round(p[1] + dy)], **kw)
def line(type, name, pts, at=None, rot=0, **kw): return dict(type=type, name=name, pts=[list(map(round, p)) for p in pts], **(dict(at=list(at), rot=rot) if at else {}), **kw)
features = [dict(type="water", poly=[list(p) for p in r]) for r in RIVER]
features += [
    line("creek", "the Surmelin", SURMELIN, at=(-330, -300), rot=-75),
    line("road", "the Paris-Strasbourg railway", RAIL, at=(-3530, -890), rot=-50), line("road", "", BRANCH),
    line("road", "the Paris-Metz road", PARIS_METZ, at=(-3600, -1530), rot=-8), line("road", "", D4_MEZY), line("road", "", RU_CHAILLY_RD),
    line("road", "", D4_SOUTH), line("road", "", D85), line("road", "", D3_NORTH), line("road", "", CHARTEVES_RD),
    line("trench", "the railway: the outpost zone's main line", RAIL_LINE, at=(-1900, 1190), rot=-22),
    line("trench", "Aqueduct Line (about here)", AQ_7), line("trench", "Aqueduct Line (about here)", AQ_30, at=(-1600, -150), rot=5),
    line("trench", "Aqueduct Line (about here)", AQ_38, at=(250, 380), rot=25),
    line("trench", "Woods Line (about here)", WOODS_LINE, at=(-550, -2350), rot=-25), line("trench", "", F_TRENCH),
]
# the German bridges and ferries: shown from 01:50, when their building began; the 47th's bridge from 04:00
features += [line("road", "", X['mezy_e'], **{"from": "02:10"}), line("road", "", X['i47'], **{"from": "03:55"})]
LABELS = [
    ("Mézy", P['mezy'], -60, 120), ("Mézy station", P['station'], 180, -70), ("Les Tuileries", P['tuileries'], -170, -60),
    ("Moulins", P['moulins'], 190, -40), ("Crézancy", P['crezancy'], 0, -140), ("Paroy", P['paroy'], 160, -60), ("Launay", P['launay'], 170, -40),
    ("Le Chanet", P['chanet'], 0, -110), ("Connigis", P['connigis'], 0, -130), ("Saint-Eugène", P['st_eugene'], 0, -130), ("Le Mousset", P['mousset'], -180, -60),
    ("Janvier farm", P['janvier'], 0, -110), ("Les Étangs farm", P['etangs'], 0, 110), ("Fossoy", P['fossoy'], 0, -130),
    ("Le Ru Chailly farm", P['ru_chailly'], -60, -110), ("La Bretonnerie", P['bretonnerie'], 120, -100), ("La Herbennerie", P['herbennerie'], 0, -110),
    ("Le Rocq", P['rocq'], 0, -110), ("Grèves farm", P['greves'], 0, -110), ("Gland", P['gland'], 0, 120), ("Mont-Saint-Père", P['msp'], 0, 130),
    ("Chartèves", P['chartevès'], 0, 120), ("Jaulgonne", P['jaulgonne'], 0, 130), ("Varennes", P['varennes'], 90, -110),
    ("Varennes-Jaulgonne station", P['v_station'], 250, 60), ("Courtemont", P['courtemont'], 120, 100), ("Barzy-sur-Marne", P['barzy'], 0, 120),
    ("Marcilly", P['marcilly'], 160, 60), ("Reuilly", P['reuilly'], 160, -60), ("Passy-sur-Marne", P['passy'], 0, 120), ("Sauvigny", P['sauvigny'], 0, -120),
    ("Bois d'Aigremont", P['aigremont'], 0, -150), ("Bois de Bressay", P['bressay'], 120, -80), ("Bois de la Jute", P['jute'], 0, -100),
    ("Bois Brûlé", P['brule'], 0, -100), ("Bois de Condé", P['conde'], -100, 150), ("Bois des Tuileries", (-1107, 876), 0, -90),
    ("Moulin Ruiné (about here)", P['moulin_ruine'], 0, 110), ("Moulins ridge", P['h219'], 150, -260),
]
features += [label(n, p, dx, dy) for n, p, dx, dy in LABELS]
WATER_LABELS = [  # names on the river itself
    label("the Marne", (-3120, 380), rot=-70), label("the Marne", (1080, 3380), rot=-20), label("destroyed bridge", P['msp_bridge'], 0, 20),
    label("boats (about here)", X['mezy_w'][0], 0, -40, **{"from": "01:50"}), label("footbridge (about here)", X['mezy_e'][0], 120, -40, **{"from": "02:10"}),
    label("bridges and ferries (about here)", X['r398'][0], 30, 0, **{"from": "01:50"}), label("the 47th's bridge (about here)", X['i47'][0], -40, -40, **{"from": "03:55"}),
    label("pontoons (about here)", X['fus'][0], 0, 0, **{"from": "02:00"}), label("boats (about here)", X['r175'][0], 0, 0, **{"from": "01:50"}),
    label("boats (about here)", X['r128'][0], 0, 0, **{"from": "02:00"}),
]
features += WATER_LABELS
for f in features:
    if f.get("name") and "at" in f and f not in WATER_LABELS: assert on_land(f["at"]), (f["name"], f["at"], "a label in the water or off the map")
    if "at" in f: assert on_map(f["at"], 100), (f.get("name"), f["at"], "a label off the map")
SMOKE = []
def smoke(what, at_, t0, t1, rate=8, spread=300): SMOKE.append(dict(type="smoke", at=list(map(round, at_)), rate=rate, spread=spread, **{"from": t0, "until": t1}))  # `what` is for the reader

# ---- order of battle: (id, side, short, name, commander, type, strength, extra) ----
# A rifle company is "about 250" [CMH]; German strengths are not recorded, so a battalion is drawn at about 650, the
# note's figure. French battalions are about 600 [the note]. The note gives no battery strength, so a battery of four
# 75s is drawn at 150 and its name gives no figure.
R38, R30, R7 = "38th Infantry", "30th Infantry", "7th Infantry"
OOB = [
    # 38th Infantry, Col. Ulysses G. McAlexander: the Mézy station to the river 600 m west of Varennes, and south to Saint-Eugène
    ("g38", "american", "Co. G", f"Company G, 2nd Battalion, {R38}: a platoon on the river bank, one on the forward edge of the railway fill, one behind it, one on the spur track (about 250)", "Capt. Jesse W. Wooldridge", "infantry", 250, {}),
    ("h38", "american", "Co. H", f"Company H, 2nd Battalion, {R38}: two platoons on the bank, two on the railway (about 250)", "", "infantry", 250, {}),
    ("e38", "american", "Co. E", f"Company E, 2nd Battalion, {R38}: two platoons on the bank, two on the railway, east of the Surmelin's mouth (about 250)", "Lt. Howard Ross", "infantry", 250, {}),
    ("f38", "american", "Co. F", f"Company F, 2nd Battalion, {R38}: in echelon east of Moulins, facing east (about 250)", "Capt. Thomas C. Reid", "infantry", 250, {}),
    ("b38", "american", "Co. B", f"Company B, 1st Battalion, {R38}: billeted in Paroy, 2 officers and 100 men out on working parties (about 250)", "Capt. William Freihoff", "infantry", 250, {}),
    ("d38", "american", "Co. D", f"Company D, 1st Battalion, {R38}: billeted in Launay (about 250)", "Capt. Shelby Ledford", "infantry", 250, {}),
    ("a38", "american", "Co. A, 38th", f"Company A, 1st Battalion, {R38}, with the 30th Infantry in the Bois d'Aigremont (about 250)", "1st Lt. J. B. White", "infantry", 250, {}),
    ("c38", "american", "Co. C, 38th", f"Company C, 1st Battalion, {R38}, with the 30th Infantry in the Bois d'Aigremont (about 250)", "Capt. Hanon F. Combs", "infantry", 250, {}),
    ("i38", "american", "Co. I", f"Company I, 3rd Battalion, {R38}: the Woods Line across the Surmelin valley (about 250)", "", "infantry", 250, {}),
    ("k38", "american", "Co. K", f"Company K, 3rd Battalion, {R38}: the Woods Line across the Surmelin valley (about 250)", "Capt. R. G. Moss", "infantry", 250, {}),
    ("l38", "american", "Co. L", f"Company L, 3rd Battalion, {R38}: in bivouac north-east of Connigis (about 250)", "1st Lt. F. L. Rodgers", "infantry", 250, {}),
    ("m38", "american", "Co. M", f"Company M, 3rd Battalion, {R38}: in bivouac north-east of Connigis (about 250)", "Capt. R. G. Woodside", "infantry", 250, {}),
    # 30th Infantry, Col. Edmund L. Butts: just north-west of Fossoy to the island opposite Mézy
    ("b30", "american", "Co. B, 30th", f"Company B, 1st Battalion, {R30}: the outpost zone from Le Ru Chailly farm to the Mont-Saint-Père island (about 250)", "", "infantry", 250, {}),
    ("c30", "american", "Co. C, 30th", f"Company C, 1st Battalion, {R30}: the outpost zone from the island to Mézy, less its platoon in Mézy (about 190); 1st Lt. James H. Gay brought in about a hundred men of Company C and the Machine Gun Company", "", "infantry", 190, {}),
    ("mezy30", "american", "Mézy detachment", f"A platoon of Company C, {R30}, in Mézy (about 60), with the Stokes mortar platoon (twelve men) and machine guns", "Lt. Winant (Stokes mortars)", "infantry", 72, {}),
    ("a30", "american", "Co. A, 30th", f"Company A, 1st Battalion, {R30}: the Aqueduct Line in the wood east of Le Ru Chailly (about 250)", "", "infantry", 250, {}),
    ("k30", "american", "Co. K, 30th", f"Company K, {R30}: the Aqueduct Line in the wood north-west of Crézancy (about 250)", "", "infantry", 250, {}),
    ("d30", "american", "Co. D, 30th", f"Company D, 1st Battalion, {R30}: the Aqueduct Line in the woods north of Crézancy (about 250)", "", "infantry", 250, {}),
    ("i30", "american", "Co. I, 30th", f"Company I, 3rd Battalion, {R30}: the Woods Line in the Bois d'Aigremont (about 250)", "", "infantry", 250, {}),
    ("l30", "american", "Co. L, 30th", f"Company L, 3rd Battalion, {R30}: the Woods Line in the Bois d'Aigremont (about 250)", "", "infantry", 250, {}),
    ("m30", "american", "Co. M, 30th", f"Company M, 3rd Battalion, {R30}: the Woods Line in the Bois d'Aigremont (about 250)", "", "infantry", 250, {}),
    ("bn2_30", "american", "2/30th Inf.", f"2nd Battalion, {R30} (Companies E, F and H): the reserve, caught by the bombardment at the south edge of the Bois d'Aigremont on its way to relieve the 1st (about 750)", "Maj. Sylvester", "infantry", 750, {}),
    ("g30", "american", "Co. G, 30th", f"Company G, 2nd Battalion, {R30} (about 250)", "", "infantry", 250, {}),
    ("bn3_4", "american", "3/4th Inf.", "3rd Battalion, 4th Infantry, less Company I, attached to the 30th Infantry about 9 a.m. (about 750)", "", "infantry", 750, {}),
    # 7th Infantry, Col. Thomas M. Anderson Jr.: opposite Gland to due west of La Bretonnerie
    ("bn3_7", "american", "3/7th Inf.", f"3rd Battalion, {R7} (Companies M, L and I, less a platoon of I): the outpost zone, being relieved (about 690)", "", "infantry", 690, {}),
    ("bn2_7", "american", "2/7th Inf.", f"2nd Battalion, {R7}, relieving the 3rd when the bombardment came, less a platoon of F (about 940)", "", "infantry", 940, {}),
    ("plat7", "american", "Gray, Baker", f"A platoon of Company I and a platoon of Company F, {R7}, on the railway by Le Ru Chailly (about 120)", "2nd Lts. E. W. Gray and A. H. Baker", "infantry", 120, {}),
    ("dk7", "american", "Cos. D, K, 7th", f"Companies D and K, {R7}: the Aqueduct Line (about 500)", "", "infantry", 500, {}),
    ("bn1_7", "american", "1/7th Inf.", f"1st Battalion, {R7} (Companies A, B and C), at Grèves farm (about 750)", "Capt. Newell B. Fiske, Company B (killed)", "infantry", 750, {}),
    # 1st Battalion, 10th Field Artillery (75 mm), in support of the 38th
    ("bat_a", "american", "Btry A, 10th F.A.", "Battery A, 10th Field Artillery, at Janvier farm: four 75s, strength not recorded", "", "artillery", 150, dict(guns=4)),
    ("bat_b", "american", "Btry B, 10th F.A.", "Battery B, 10th Field Artillery, at Le Souvrien farm, which is not placed: about here; strength not recorded", "", "artillery", 150, dict(guns=4)),
    ("bat_c", "american", "Btry C, 10th F.A.", "Battery C, 10th Field Artillery, near the crest at the north-west edge of Saint-Eugène: four 75s, strength not recorded", "", "artillery", 150, dict(guns=4)),
    # 28th Division companies with the French, distributed by platoons in the railway trenches
    ("l109", "american", "Co. L, 109th", "Company L, 109th Infantry, 28th Division, back of Courtemont-Varennes (about 250)", "Capt. James B. Cousart", "infantry", 250, dict(ranks=1)),
    ("m109", "american", "Co. M, 109th", "Company M, 109th Infantry, 28th Division, below Passy-sur-Marne (about 250)", "Capt. Edward P. Mackey", "infantry", 250, dict(ranks=1)),
    ("b110", "american", "Co. B, 110th", "Company B, 110th Infantry, 28th Division, near Sauvigny (about 250)", "Capt. William Fish", "infantry", 250, dict(ranks=1)),
    # the French 125th Division, Gen. Antoine Diebold, on the 38th's right; and the 73rd Division's counter-attack
    ("fr131_1", "french", "131st (Fr.)", "A battalion of the French 131st Infantry, 125th Division, on the railway in the Jaulgonne loop; where each battalion stood is not recorded (about 600)", "Gen. Antoine Diebold (division)", "infantry", 600, {}),
    ("fr131_2", "french", "131st (Fr.)", "A battalion of the French 131st Infantry, 125th Division (about 600)", "", "infantry", 600, {}),
    ("fr131_3", "french", "131st (Fr.)", "A battalion of the French 131st Infantry, 125th Division, by Courtemont (about 600)", "", "infantry", 600, {}),
    ("fr125_1", "french", "125th Div. (Fr.)", "A battalion of a second regiment of the French 125th Division, by Reuilly; the regiment is not named in the sources read (about 600)", "", "infantry", 600, {}),
    ("fr125_2", "french", "125th Div. (Fr.)", "A battalion of a second regiment of the French 125th Division, by Sauvigny (about 600)", "", "infantry", 600, {}),
    ("fr73_1", "french", "73rd Div. (Fr.)", "The French 73rd Division's counter-attack; its regiments and start line are not recorded, drawn as two battalions (about 600)", "", "infantry", 600, {}),
    ("fr73_2", "french", "73rd Div. (Fr.)", "The French 73rd Division's counter-attack (about 600)", "", "infantry", 600, {}),
    # German XXIII Reserve Corps, Gen. von Kathen. 10th Division, west of the Surmelin
    ("g6_1", "german", "6th Gren.", "A battalion of Grenadier Regiment 6, 10th Division, crossing west of Mézy (about 650)", "", "infantry", 650, {}),
    ("g6_2", "german", "6th Gren.", "A battalion of Grenadier Regiment 6, 10th Division, crossing north-east of Mézy before Company G (about 650)", "", "infantry", 650, {}),
    ("g6_3", "german", "6th Gren.", "A battalion of Grenadier Regiment 6, 10th Division (about 650)", "", "infantry", 650, {}),
    ("g398_1", "german", "I/398", "1st Battalion, Infantry Regiment 398, 10th Division (about 650)", "", "infantry", 650, {}),
    ("g398_2", "german", "II/398", "2nd Battalion, Infantry Regiment 398, 10th Division (about 650)", "", "infantry", 650, {}),
    ("g398_3", "german", "III/398", "3rd Battalion, Infantry Regiment 398, 10th Division (about 650)", "", "infantry", 650, {}),
    ("g47_1", "german", "I/47", "1st Battalion, Infantry Regiment 47, 10th Division (about 650)", "", "infantry", 650, {}),
    ("g47_2", "german", "II/47", "2nd Battalion, Infantry Regiment 47, 10th Division (about 500)", "", "infantry", 500, {}),
    ("g47_det", "german", "47th detachment", "A detachment of Infantry Regiment 47 taken on the railway west of Mézy and in the fields south of it: about 150 prisoners, a major among them", "", "infantry", 150, {}),
    ("g47_3", "german", "III/47", "3rd Battalion, Infantry Regiment 47, 10th Division (about 650)", "", "infantry", 650, {}),
    # 36th Division, east of the Surmelin
    ("g5_1", "german", "I/5 Gren.", "I Battalion, Grenadier Regiment 5, 36th Division, on the right (about 650)", "", "infantry", 650, {}),
    ("g5_f", "german", "Fus./5 Gren.", "Fusilier Battalion, Grenadier Regiment 5, 36th Division, on the left; two of its companies broken up before it crossed (about 650)", "", "infantry", 650, {}),
    ("g5_2", "german", "II/5 Gren.", "II Battalion, Grenadier Regiment 5, 36th Division, following the Fusiliers (about 650)", "Rittmeister von Plehwe", "infantry", 650, {}),
    ("g175_1", "german", "175th I.R.", "A battalion of Infantry Regiment 175, 36th Division (about 650)", "", "infantry", 650, {}),
    ("g175_2", "german", "175th I.R.", "A battalion of Infantry Regiment 175, 36th Division (about 650)", "", "infantry", 650, {}),
    ("g175_3", "german", "175th I.R.", "A battalion of Infantry Regiment 175, 36th Division (about 650)", "", "infantry", 650, {}),
    ("g128_1", "german", "128th I.R.", "A battalion of Infantry Regiment 128, 36th Division, against the French (about 650)", "", "infantry", 650, {}),
    ("g128_2", "german", "128th I.R.", "A battalion of Infantry Regiment 128, 36th Division (about 650)", "", "infantry", 650, {}),
    ("g128_3", "german", "128th I.R.", "A battalion of Infantry Regiment 128, 36th Division (about 650)", "", "infantry", 650, {}),
    ("g372", "german", "372nd I.R.", "Infantry Regiment 372, 10th Landwehr Division, ordered over at Passy at 2.50 p.m.; drawn as one battalion (about 650)", "", "infantry", 650, {}),
]
BASE = {row[0]: row for row in OOB}
assert len(BASE) == len(OOB)

# ---- where each unit stands at midnight: ((x, y), heading, state) ----
NB = "hidden"  # the Germans are hidden in the woods on the north bank until they come down to the river
AT_START = {
    "g38": ((-800, 1215), 0, "line"), "h38": ((-350, 1210), 0, "line"), "e38": ((240, 1460), 320, "line"), "f38": (P['f_trench'], 90, "line"),
    "b38": (P['paroy'], 30, "line"), "d38": (P['launay'], 30, "line"), "a38": ((-1450, -1700), 20, "line"), "c38": ((-1150, -1800), 20, "line"),
    "i38": ((350, -2420), 0, "line"), "k38": ((-250, -2400), 0, "line"), "l38": ((1100, -2250), 30, "line"), "m38": ((1350, -2150), 30, "line"),
    "b30": ((-2560, 860), 305, "line"), "c30": ((-1600, 1640), 10, "line"), "mezy30": ((-1050, 1520), 0, "line"),
    "a30": ((-2050, 180), 330, "line"), "k30": ((-1300, -80), 340, "line"), "d30": ((-820, 120), 350, "line"),
    "i30": ((-2350, -1700), 340, "line"), "l30": ((-1150, -1900), 340, "line"), "m30": ((-1750, -1580), 340, "line"),
    "bn2_30": ((-1750, -2180), 20, "column"), "g30": ((-1450, -2170), 20, "column"), "bn3_4": ((-4480, -1640), 80, "hidden"),
    "bn3_7": ((-3560, -1020), 320, "line"), "bn2_7": ((-3180, -560), 300, "line"), "plat7": ((-2780, 560), 300, "line"),
    "dk7": ((-2950, -1350), 320, "line"), "bn1_7": (off(P['greves'], 0, 60), 0, "line"),
    "bat_a": (off(P['janvier'], 0, 60), 340, "line"), "bat_b": ((-500, -2250), 0, "line"), "bat_c": ((700, -3450), 0, "line"),
    "l109": ((2660, 1600), 60, "line"), "m109": ((3700, 105), 10, "line"), "b110": ((4250, 70), 10, "line"),
    "fr131_1": ((820, 2300), 290, "line"), "fr131_2": ((1500, 2760), 0, "line"), "fr131_3": ((2380, 2380), 50, "line"),
    "fr125_1": ((2880, 600), 70, "line"), "fr125_2": ((3480, 90), 10, "line"), "fr73_1": ((1200, -3300), 30, "hidden"), "fr73_2": ((2300, -3000), 0, "hidden"),
    "g6_1": (P['chartevès'], 180, NB), "g6_2": ((-850, 2250), 180, NB), "g6_3": ((-600, 2250), 180, NB),
    "g398_1": ((-3350, 900), 115, NB), "g398_2": ((-3250, 1100), 115, NB), "g398_3": ((-3450, 1250), 115, NB),
    "g47_1": (P['msp'], 170, NB), "g47_2": (P['msp'], 170, NB), "g47_det": (P['msp'], 170, NB), "g47_3": (P['msp'], 170, NB),
    "g5_1": ((0, 2400), 135, NB), "g5_f": ((500, 3000), 110, NB), "g5_2": ((400, 3150), 110, NB),
    "g175_1": (P['barzy'], 250, NB), "g175_2": (P['marcilly'], 250, NB), "g175_3": ((2700, 3200), 250, NB),
    "g128_1": ((3350, 1100), 230, NB), "g128_2": ((3800, 800), 200, NB), "g128_3": ((4200, 650), 200, NB), "g372": (P['passy'], 200, NB),
}
assert set(AT_START) == set(BASE), set(AT_START) ^ set(BASE)

# ---- movement ----
KEYS = {}
def K(t, p, **kw): return dict(t=t, x=round(p[0]), y=round(p[1]), **kw)
def carried(id, f): return next((k[f] for k in reversed(KEYS.get(id, [])) if f in k), {"state": "line", "strength": BASE[id][6]}.get(f))
def keys(id, ks):  # every leg starts where the unit stands, unless it is coming out of hiding
    have = KEYS.setdefault(id, [])
    if have and ks:
        a, b = have[-1], ks[0]
        assert sec(b["t"]) >= sec(a["t"]), (id, a["t"], b["t"], "a key before the last one: the unit is still on its way")
        assert carried(id, "state") == "hidden" or (a["x"], a["y"]) == (b["x"], b["y"]), (id, a["t"], b["t"], "a leg must start where the unit stands")
        if a["t"] == b["t"]: a.update({k: v for k, v in b.items() if k != "t"}); ks = ks[1:]
    have += ks
for id, (p, h, state) in AT_START.items(): keys(id, [K(START, p, h=h, state=state)])
def last(id): k = KEYS[id][-1]; return (k["x"], k["y"])
def heading(a, b): return round(math.degrees(math.atan2(b[0] - a[0], b[1] - a[1])) % 360)
def hold_until(id, t0):  # stand until the minute before t0, then turn and go
    if sec(t0) - sec(KEYS[id][-1]["t"]) > 120: at(id, plus(t0, -1))
def at(id, t, **kw): keys(id, [K(t, last(id), **kw)])  # a change in place
def appear(id, t, p, h, state="column", **kw): keys(id, [K(t, p, h=h, state=state, **kw)])
def hide(id, t): at(id, t, state="hidden")
PACE = 4  # km/h, a column of foot
def walk(t0, pts, state="column", kmh=PACE, until=None):  # keys along a path at a pace; with `until`, stop where it is then
    pts = [p for i, p in enumerate(pts) if i == 0 or math.dist(p, pts[i - 1]) > 5]
    t, out = sec(t0), []
    for i, p in enumerate(pts):
        if i: t += math.dist(pts[i - 1], p) / (kmh / 3.6)
        if until and t > sec(until):
            a = pts[i - 1]; f = 1 - (t - sec(until)) / (math.dist(a, p) / (kmh / 3.6))
            out.append(K(until, (a[0] + f * (p[0] - a[0]), a[1] + f * (p[1] - a[1])), h=heading(a, p))); break
        out.append(K(fmt(t), p, h=heading(p, pts[i + 1]) if i + 1 < len(pts) else heading(pts[i - 1], p), **(dict(state=state) if i == 0 else {})))
    return out
def move(id, t0, pts, h=None, state="line", moving="column", kmh=PACE, until=None, **kw):  # from where it stands along pts at a pace; returns the arrival time
    hold_until(id, t0)
    ks = walk(t0, [last(id)] + pts, moving, kmh, until)
    if not (until and ks[-1]["t"] == until):
        ks[-1]["state"] = state; ks[-1].update(kw)
        if h is not None: ks[-1]["h"] = h
    keys(id, ks); return ks[-1]["t"]
def go(id, t0, t1, pts, h=None, state="line", moving="column", **kw):  # from where it stands along pts, arriving at t1
    hold_until(id, t0)
    pts = [last(id)] + pts; pts = [p for i, p in enumerate(pts) if i == 0 or math.dist(p, pts[i - 1]) > 5]; d = [0]
    for a, b in zip(pts, pts[1:]): d.append(d[-1] + math.dist(a, b))
    ks = [K(fmt(sec(t0) + (sec(t1) - sec(t0)) * d[i] / d[-1]), p, h=heading(p, pts[i + 1]) if i + 1 < len(pts) else heading(pts[i - 1], p)) for i, p in enumerate(pts)]
    ks[0]["state"] = moving; ks[-1]["state"] = state; ks[-1].update(kw)
    if h is not None: ks[-1]["h"] = h
    keys(id, ks)
def fire(id, t0, t1, state="line", **kw): hold_until(id, t0); at(id, t0, state="firing"); at(id, t1, state=state, **kw)
def over(k): return [X[k][0], X[k][1]]  # a crossing, north bank to south
def back(k): return [X[k][1], X[k][0]]  # and south to north
def recross(id, t0, k, pre, post, **kw):  # fall back to a crossing, over it in column, and on up the north bank; returns the arrival time
    move(id, t0, pre + [X[k][1]], state="column", moving="retreat")
    return move(id, plus(KEYS[id][-1]["t"], 1), [X[k][0]] + post, h=0, state="retreat", moving="column", **kw)

# ---- before midnight and the bombardment, 00:00 to 01:50 ----
# The American counter-preparation, from 11.45 p.m. for half an hour, on the river and the north-bank approaches
CPREP = [P['chartevès'], off(P['msp'], 0, 80), (-400, 2500), (300, 2900), off(P['barzy'], 0, 50), (3400, 1200)]
for p in CPREP: smoke("the American counter-preparation", p, START, "00:15", rate=8, spread=250); smoke("the counter-preparation again, by quarter-hours", p, "04:15", "05:30", rate=4, spread=250)
# The German bombardment from 00:10, rapid fire until about 1.55, then a moderately heavy schedule with gas
BOMB = [(-2500, 850), (-1300, 1320), (-400, 1210), (300, 1450), P['moulins'], (-150, 300), (0, -700), (300, -1600), (-2000, -1700), (-1500, -2700), (-1650, -2150), (-3200, -800), (900, -2300)]
for p in BOMB: smoke("the German bombardment", p, "00:10", "01:55", rate=12, spread=350); smoke("the German bombardment, lighter", p, "01:55", "03:50", rate=5, spread=350)
for id in ("bat_a", "bat_b", "bat_c"): fire(id, START, "00:15"); fire(id, "04:15", "05:30")
# The 398th assembled on the north bank at midnight; the counter-preparation dispersed over half of one battalion
for id in ("g398_1", "g398_2", "g398_3"): at(id, START, state="line")
at("g398_2", "00:15", strength=330)
at("bn2_30", "00:40", state="line")  # caught by the bombardment at the south edge of the Bois d'Aigremont

# ---- 01:50 to 03:50: the crossings ----
# Grenadier Regiment 6, both sides of Mézy, on the south bank by 2.40; a footbridge before Company G
appear("g6_1", "01:40", (-1300, 2060), 200); go("g6_1", "01:42", "02:35", [X['mezy_w'][0], X['mezy_w'][1]], state="column", strength=600)
go("g6_1", "02:36", "02:55", [(-1250, 1700), (-1150, 1640)], h=110, state="firing")
appear("g6_2", "01:40", (-760, 2060), 180); go("g6_2", "01:42", "02:35", over('mezy_e'), state="column", strength=600)
go("g6_2", "02:36", "03:05", [(-800, 1600), (-800, 1335)], h=180, state="firing")
appear("g6_3", "01:55", (-640, 2080), 200); go("g6_3", "01:57", "02:40", [X['mezy_e'][0]] + [X['mezy_e'][1]], state="column", strength=600)
go("g6_3", "02:41", "03:10", [(-600, 1600), (-520, 1305)], h=180, state="firing")
fire("c30", "01:50", "05:00"); fire("mezy30", "02:40", "07:25", state="line")
fire("g38", "02:30", "04:14", strength=170); fire("h38", "02:00", "04:14", strength=225); fire("e38", "02:00", "05:00", strength=210)
# Infantry Regiment 398 on the front of Company B, 30th, by ferries and bridges; over by four, its support battalion in the centre
go("g398_1", "01:50", "02:25", over('r398'), state="column", strength=600); go("g398_1", "02:26", "02:45", [(-2720, 1000)], h=135, state="firing")
go("g398_3", "02:30", "03:05", over('r398'), state="column", strength=600); go("g398_3", "03:06", "03:25", [(-2640, 1150)], h=135, state="firing")
go("g398_2", "03:10", "03:45", over('r398'), state="column", strength=300); go("g398_2", "03:46", "04:00", [(-2700, 1080), (-2690, 1060)], h=135, state="firing")
fire("b30", "01:50", "04:30", strength=120); move("b30", "04:35", [(-2250, 330)], h=330, moving="retreat", strength=80)
for id, p in (("g398_1", (-2720, 640)), ("g398_2", (-2560, 850)), ("g398_3", (-2420, 1010))): go(id, "04:10", "04:55", [p], h=160, state="firing", moving="charge")
# Grenadier Regiment 5: the I Battalion caught on the path to the river; the Fusiliers over in two pontoons to Varennes station
appear("g5_1", "01:40", (0, 2400), 135); go("g5_1", "01:42", "02:05", [(230, 2000)], h=135, state="firing")
at("g5_1", "03:30", strength=350); move("g5_1", "03:31", [(0, 2450)], h=315, state="retreat", moving="retreat"); hide("g5_1", "04:15")
appear("g5_f", "01:40", (500, 3000), 150, strength=450); go("g5_f", "01:42", "02:25", over('fus'), state="column", strength=400)
go("g5_f", "02:26", "02:45", [(880, 2600)], h=110, state="firing"); fire("fr131_1", "02:20", "03:45")
go("g5_f", "02:50", "03:05", [(1080, 2620)], h=90, state="firing", strength=380)
appear("g5_2", "02:20", (420, 3120), 150); go("g5_2", "02:22", "03:00", over('fus'), state="column"); go("g5_2", "03:01", "03:25", [(1000, 2560)], h=150, state="line")
# Infantry Regiment 175 over the east side of the loop on schedule, on its start line between Varennes and Reuilly before 3.50
for id, (t0, t1), p in (("g175_1", ("01:50", "02:15"), (1900, 1500)), ("g175_2", ("02:15", "02:40"), (2250, 1150)), ("g175_3", ("02:40", "03:05"), (2600, 760))):
    appear(id, plus(t0, -30), AT_START[id][0], 250); go(id, plus(t0, -28), t0, [X['r175'][0]], state="column"); go(id, plus(t0, 1), t1, [X['r175'][1]], state="column")
    move(id, plus(t1, 1), [p], h=220)
fire("fr131_3", "02:00", "03:45")
# Infantry Regiment 128 against the French and the Pennsylvania companies, in twenty-man boats
appear("g128_1", "01:50", (3350, 1100), 210); go("g128_1", "01:52", "02:30", [(3170, 600)] + over('r128'), state="column"); go("g128_1", "02:31", "02:50", [(2950, 330)], h=240, state="firing")
appear("g128_2", "01:55", (3800, 800), 200); go("g128_2", "01:57", "02:40", over('passy'), state="column"); go("g128_2", "02:41", "02:55", [(3650, -20)], h=230, state="firing")
appear("g128_3", "02:25", (4150, 700), 220); go("g128_3", "02:27", "03:15", [(3850, 330)] + over('passy'), state="column"); go("g128_3", "03:16", "03:40", [(4000, -30)], h=120, state="firing")
fire("fr125_1", "02:30", "03:40"); fire("fr125_2", "02:40", "03:40")
for id in ("l109", "m109", "b110"): fire(id, "02:45", "07:30", strength=110)

# ---- 03:50 to 05:00: the barrage moves; the French go; the grenadiers thrown back ----
# the French 131st off the railway, south and south-east over the ridge, gone from the centre by six; no record where it stopped
move("fr131_1", "03:50", [(1250, 1750), (1750, 600), (2350, -900), (2700, -2300)], moving="retreat"); hide("fr131_1", "06:00")
move("fr131_2", "03:50", [(1800, 1900), (2350, 200), (2750, -1700)], moving="retreat"); hide("fr131_2", "06:00")
move("fr131_3", "03:50", [(2500, 1500), (2800, -300), (3050, -2100)], moving="retreat"); hide("fr131_3", "06:00")
move("fr125_1", "03:45", [(3000, -1500), (3300, -4450)], moving="retreat"); hide("fr125_1", "05:40")
move("fr125_2", "03:45", [(3800, -1500), (3900, -4450)], moving="retreat"); hide("fr125_2", "05:40")
# Infantry Regiment 47: the I Battalion over its bridge at four and stopped 200 m south of the river; the III scattered
appear("g47_1", "03:45", (-2200, 2150), 190); go("g47_1", "03:47", "04:02", over('i47'), state="column")
go("g47_1", "04:03", "04:15", [(-2250, 1640)], h=180, state="firing", moving="charge"); at("g47_1", "04:30", strength=350)
hide("g47_1", plus(recross("g47_1", "04:31", 'i47', [], [(-2180, 2180)]), 5))
appear("g47_3", "04:10", (-1850, 2250), 120); go("g47_3", "04:12", "04:35", [(-1500, 2020)], h=150, state="firing")
at("g47_3", "04:45", strength=560); move("g47_3", "04:46", [(-1100, 2650)], h=20, state="rout", moving="rout"); hide("g47_3", "05:20")
appear("g47_2", "04:30", (-2150, 2200), 170, state="line")
# the 5th Grenadiers along the road round the foot of the hill east of Moulins, behind Company E
go("g5_f", "03:40", "04:15", [(1250, 2100), (612, 1505), (430, 1260)], h=200, state="firing")
go("g5_2", "03:45", "04:20", [(1300, 2000), (780, 1620)], h=210, state="firing")
# Companies G and H counter-attack at 4.15 and drive the 6th Grenadiers back over the river by five
go("g38", "04:15", "04:40", [(-800, 1640)], h=0, state="firing", moving="charge", strength=150); go("g38", "05:05", "05:30", [(-800, 1215)], h=0, strength=125)
go("h38", "04:15", "04:40", [(-640, 1460)], h=300, state="firing", moving="charge", strength=215); go("h38", "05:05", "05:25", [(-350, 1210)], h=0, strength=210)
def thrown_back(id, t0, k, pre, post, strength):  # fighting back to the crossing from t0, over it from 4.52, on the north bank at five
    go(id, t0, "04:51", pre + [X[k][1]], state="column", moving="retreat")
    go(id, "04:52", "05:00", [X[k][0]], state="column", moving="column")
    hide(id, plus(move(id, "05:01", post, h=0, state="retreat", moving="column", strength=strength), 5))
thrown_back("g6_2", "04:16", 'mezy_e', [(-780, 1700)], [(-800, 2150)], 200)
thrown_back("g6_3", "04:20", 'mezy_e', [(-620, 1700)], [(-650, 2150)], 250)
at("g6_1", "04:15", state="firing", strength=450); thrown_back("g6_1", "04:25", 'mezy_w', [(-1300, 1700)], [(-1250, 2120)], 300)
# Company F down the hill at 4.30 and, after several counter-attacks, holding the hillside east of Moulins
go("f38", "04:30", "04:45", [(480, 1120)], h=0, state="firing", moving="charge"); at("f38", "06:00", state="line", strength=170)
move("g5_f", "04:40", [(800, 1800)], h=30, state="line", moving="retreat", strength=300); move("g5_2", "04:45", [(1050, 2000)], h=210, moving="retreat", strength=520)
# by five the 398th on the railway, both flanks exposed; Company B, 30th, overrun
for id, s in (("g398_1", 520), ("g398_2", 270), ("g398_3", 540)): at(id, "05:00", state="line", strength=s)
fire("plat7", "04:30", "05:40", strength=20); hide("plat7", "05:45")

# ---- 05:00 to 09:00: the 398th in the woods, the 175th on the ridge ----
go("g398_1", "05:10", "08:30", [(-2550, 330), (-2700, -250)], h=200, state="firing"); at("g398_1", "09:00", state="line", strength=440)
go("g398_2", "05:15", "08:00", [(-2200, 650), (-1750, 380)], h=150, state="firing"); at("g398_2", "09:00", state="line", strength=230)
go("g398_3", "05:20", "08:00", [(-1900, 800), (-1250, 480)], h=150, state="firing"); at("g398_3", "09:00", state="line", strength=470)
go("bn3_7", "06:40", "07:30", [(-3000, -450)], h=10, state="firing"); go("bn2_7", "06:40", "07:20", [(-2620, -780)], h=40, state="firing")
at("bn3_7", "09:00", state="line", strength=640); at("bn2_7", "09:00", state="line", strength=880)
move("d30", "07:30", [(-900, -1950)], h=340)  # the Aqueduct Line evacuated under the belief that it was outflanked
# the 175th follows the barrage, 100 m in three minutes, up the Moulins ridge and down on Paroy and Launay
go("g175_1", "03:50", "05:15", [(1500, 800), (800, -250)], h=200, state="firing"); go("g175_1", "05:16", "05:45", [(800, -550)], h=200, state="firing")
go("g175_2", "03:50", "07:00", [(1900, -200), (1500, -1200)], h=240, state="firing")
go("g175_3", "03:50", "09:00", [(3300, -800), (4000, -2200)], h=180, state="line")
go("b38", "05:20", "05:35", [(560, -1380)], h=40, state="firing"); go("d38", "05:20", "05:35", [(720, -1430)], h=40, state="firing")
at("b38", "06:55", state="line", strength=230); at("d38", "06:55", state="line", strength=230)
move("b38", "07:00", [P['paroy'], (300, -200), (560, 620)], h=90); move("d38", "07:02", [P['paroy'], (330, -230), (500, 520)], h=90)
move("g175_1", "07:00", [(1150, 450)], h=250, state="line")
move("l38", "07:30", [(1000, -1350)], h=80); fire("l38", "08:30", "10:30", strength=220); move("m38", "07:30", [(1450, -1800)], h=75)
fire("g175_2", "08:00", "10:30", strength=560); move("g175_2", "10:31", [(2150, -1000)], h=250, moving="retreat")
move("mezy30", "07:30", [(-1100, 1295)], h=300)  # out of Mézy to the railway between the station and the road from the south
for id in ("l109", "m109", "b110"):
    move(id, "07:35", [{"l109": (2620, 1250), "m109": (3420, -280), "b110": (4150, -400)}[id]], moving="retreat", state="retreat"); at(id, "08:20", state="surrender", strength=70); hide(id, "09:10")
go("g128_1", "04:00", "08:30", [(3000, -250), (3100, -800)], h=230); go("g128_2", "04:00", "08:30", [(3620, -600), (3600, -1300)], h=230); go("g128_3", "04:00", "08:30", [(4100, -500), (4200, -1100)], h=200)
# the 47th's II Battalion crosses about 8.45 into a gap the 6th Grenadiers no longer hold, with the detachment that is taken
appear("g47_det", "08:35", (-2120, 2180), 190); go("g47_det", "08:37", "09:00", over('i47'), state="column"); go("g47_det", "09:01", "10:00", [(-1900, 1600), (-1340, 1335)], h=150, state="line")
go("g47_2", "08:40", "09:05", over('i47'), state="column"); go("g47_2", "09:06", "12:15", [(-2050, 1520), (-1750, 1320)], h=150, state="line")
appear("bn3_4", "09:00", AT_START["bn3_4"][0], 80); move("bn3_4", "09:01", [(-3202, -1423), (-2400, -1900)], h=30)

# ---- 09:00 to 14:00: the counter-attacks ----
# B and D clear the ridge east of Moulin Ruiné and come back to the Aqueduct Line facing east by 12.15
go("b38", "09:00", "09:40", [(1460, 760)], h=90, state="firing", moving="charge"); go("d38", "09:00", "09:40", [(1420, 580)], h=90, state="firing", moving="charge")
move("g175_1", "09:25", [(1550, 1250)], h=240, moving="retreat", state="line", strength=330)
move("b38", "11:30", [(800, 700)], h=100, strength=200); move("d38", "11:35", [(700, 560)], h=110, strength=200)
move("f38", "09:45", [P['f_trench']], h=90)  # Keeley finds F reforming and moving back to its position about ten
move("g5_f", "10:00", [(700, 2050)], h=200); move("g5_2", "10:00", [(950, 2450)], h=220)  # drawn back to the railway
move("k38", "10:30", [(-350, -1200)], h=30); move("i38", "10:30", [(50, -1500)], h=0)
go("g38", "10:15", "10:28", [(-1000, 1150)], h=300, state="firing"); at("g38", "11:00", state="line", strength=110)
move("k30", "10:40", [(-1300, -1750)], h=340)
go("g398_1", "11:00", "14:00", [(-2780, 560)], h=160, moving="retreat"); go("g398_2", "11:00", "14:00", [(-2560, 830)], h=150, moving="retreat"); go("g398_3", "11:00", "14:00", [(-2050, 1180)], h=150, moving="retreat")
move("c30", "11:00", [(-1430, 1420)], h=0, state="firing"); at("g47_det", "11:15", state="surrender"); hide("g47_det", "12:30")
move("c30", "11:30", [(-1150, 1000), (-850, 250), (-1550, -1300)], h=340, strength=100)  # in with its prisoners, then back to the Bois d'Aigremont on Walker's order
fire("mezy30", "12:30", "16:25"); fire("g47_2", "12:30", "16:25")

# ---- 14:00 to 23:30: off the river ----
move("d38", "14:15", [(300, 200), (-350, -50)], h=90); move("i38", "14:15", [(60, -1000)], h=90); move("k38", "14:15", [(-120, -650)], h=90)
move("g175_3", "13:30", [(3000, -1700), (2500, -1200)], h=270); go("g128_1", "14:50", "15:40", [(2500, -300)], h=270)
fire("g175_1", "14:50", "18:30"); fire("b38", "14:50", "18:30"); fire("l38", "14:30", "15:30", strength=210)
go("g175_2", "15:00", "15:20", [(1800, -1600)], h=250, state="firing", moving="charge"); fire("m38", "15:00", "15:45", strength=215)
move("g175_2", "15:46", [(2250, -1350)], h=250, moving="retreat", strength=450)
appear("g372", "15:10", P['passy'], 200); go("g372", "15:12", "15:50", over('passy'), state="column"); move("g372", "15:51", [(2600, -500)], h=270)
move("bn1_7", "15:00", [(-2100, -2300)], h=330, state="firing"); at("bn1_7", "16:30", state="line", strength=650)
# at 4.30 the river companies come away: H, then G, down the Surmelin to Paroy; E up the hill to B and F
move("h38", "16:30", [(-150, 900), (-200, 500), (-260, 0), (-90, -480)], h=60)
move("g38", "16:32", [(-700, 1050), (-150, 800), (-230, 400), (-290, -100), (-200, -640)], h=60); move("mezy30", "16:33", [(-700, 1080), (-180, 780), (-260, 380), (-320, -120), (-300, -760)], h=60)
move("e38", "16:30", [(650, 600)], h=60)
move("g47_2", "16:35", [(-1200, 1310)], h=150)
move("a30", "17:00", [(-2000, -1300)], h=340)  # into reserve: the Aqueduct Line in the 30th's sector is left empty
move("b30", "17:00", [(-2150, -1400)], h=340)
# 6.30: the night attack is cancelled; the 10th Division to recross; the 5th Grenadiers into the woods at the Surmelin's mouth
move("g5_f", "18:30", [(350, 1350)], h=200); move("g5_2", "18:35", [(520, 1460)], h=200)
appear("g47_3", "18:50", (-1350, 2060), 180); go("g47_3", "18:52", "19:20", over('mezy_w'), state="column"); move("g47_3", "19:21", [(-1150, 1640)], h=160)
for id, t0 in (("g398_1", "20:30"), ("g398_2", "20:45"), ("g398_3", "21:00")):
    move(id, t0, [X['r398'][1]] if id == "g398_1" else [(-2650, 1100), X['r398'][1]], h=300, moving="column", state="column"); move(id, plus(KEYS[id][-1]["t"], 1), [X['r398'][0], (-3300, 1150)], h=300, state="column"); hide(id, plus(KEYS[id][-1]["t"], 5))
# 7.30: the French 73rd Division's counter-attack retakes Les Étangs farm
appear("fr73_1", "18:50", AT_START["fr73_1"][0], 30); move("fr73_1", "18:52", [(1700, -2300), (2080, -1560)], h=40, state="firing"); at("fr73_1", "20:30", state="line")
appear("fr73_2", "18:50", AT_START["fr73_2"][0], 0); move("fr73_2", "18:52", [(2500, -2100)], h=20, state="firing"); at("fr73_2", "20:30", state="line")
move("g175_2", "19:45", [(2700, -900)], h=230, moving="retreat")
# the 30th's evening advance; the 7th's two companies into Fossoy after dark; the 1st Battalion, 38th, to the Woods Line
move("a38", "20:00", [(-1000, -1100)], h=10); move("i30", "20:00", [(-2800, -760)], h=0); move("g30", "20:00", [(-1800, -730)], h=0)
move("d38", "21:00", [(-350, -1000), (-600, -2150)], h=0)
move("bn1_7", "21:00", [(-2700, -950)], h=0)
move("l30", "23:00", [(-1300, -50)], h=340, kmh=2, until=END)  # two platoons, into position at 1 a.m.
for id, p in (("g38", (350, -3900)), ("h38", (450, -3800))): move(id, "23:00", [(-100, -1200), p], h=0, until=END)

# ---- assemble and check ----
for id in KEYS:
    if carried(id, "state") != "hidden" and sec(KEYS[id][-1]["t"]) < sec(END): keys(id, [K(END, (KEYS[id][-1]["x"], KEYS[id][-1]["y"]))])
assert set(KEYS) == set(BASE), set(KEYS) ^ set(BASE)
def frontage(type, extra, state, men):  # the width the page's shape() gives a unit's front, in metres
    if type == "artillery": return extra.get("guns", 1) * 14
    if state == "column": return 8
    if state == "rout": return max(10, men * 0.25)
    if state == "skirmish": return max(10, men * 2.5)
    if extra.get("loose"): return max(10, men * 1.5)
    return max(4, men / extra.get("ranks", 2) * 0.7)
units, BAD = [], []
TOP = {"infantry": 6, "artillery": 8}  # km/h, the fastest any leg may go
for id, side, short, name, commander, type, strength, extra in OOB:
    ks, state = KEYS[id], None
    for a, b in zip(ks, ks[1:]):
        state = a.get("state", state)
        assert sec(b["t"]) > sec(a["t"]), (id, a["t"], b["t"])
        if state == "hidden": continue
        moved = (a["x"], a["y"]) != (b["x"], b["y"])
        if moved and sec(b["t"]) - sec(a["t"]) > 3 * 3600: BAD.append((id, a["t"], b["t"], "a march leg over three hours"))
        kmh = math.dist((a["x"], a["y"]), (b["x"], b["y"])) / (sec(b["t"]) - sec(a["t"])) * 3.6
        if kmh > TOP[type]: BAD.append((id, a["t"], b["t"], f"{kmh:.1f} km/h"))
        wade = [q for f in (i / 20 for i in range(1, 20)) if not on_land(q := (a["x"] + f * (b["x"] - a["x"]), a["y"] + f * (b["y"] - a["y"]))) and not on_bridge(q)]
        if wade: BAD.append((id, a["t"], b["t"], tuple(map(round, wade[0])), "a leg through the water"))
    state, h, men = None, None, strength
    for k in ks:  # the centre and both ends of the front stay on land at every key
        state, h, men = k.get("state", state), k.get("h", h), k.get("strength", men)
        if state == "hidden": continue
        F = frontage(type, extra, state, men)
        for o in (0, -F / 2, F / 2):
            q = ahead((k["x"], k["y"]), (h + 90) % 360, o)
            if not on_land(q) and not on_bridge(q): BAD.append((id, k["t"], (k["x"], k["y"]), state, round(o), "in the water or off the map"))
    units.append(dict(id=id, side=side, name=name, short=short, commander=commander, type=type, strength=strength, keys=ks, **extra))
assert not BAD, "\n".join(map(str, BAD))

# ---- chapters: (time, title, text, camera centre, metres across, playback speed, when) ----
# `when` holds a clock time the sources record; without one the card gives the nearest hour. Times are Allied; Hesse's
# German clock is an hour ahead and is quoted only after an hour is taken off.
CHAPTERS = [
    ("00:00", "Midnight on the Marne", "The US 3rd Division, Major General Joseph T. Dickman, holds the south bank of the Marne east of Château-Thierry. "
     "Here the 38th Infantry, Colonel Ulysses G. McAlexander, holds from Mézy station to the river 600 metres west of Varennes and the Surmelin valley behind it; the 30th from Mézy to Fossoy; the 7th beyond. "
     "Each has outposts on the river and the railway, the Aqueduct Line on the slope and the Woods Line on the plateau, in rifle pits and shallow trenches. "
     "On the right the French 125th Division holds the Jaulgonne loop, with four companies of the US 28th Division in its railway trenches. "
     "The French learned the date on 11 July and the hour from prisoners taken on the evening of the 14th. At 11.45 p.m. the American guns opened a counter-preparation on the river and the roads to it, for half an hour. The German attack is coming over the river tonight. The question is whether the 38th can hold the Marne and the Surmelin valley behind it.", [0, 0], 9000, 60, "midnight"),
    ("00:10", "Ten past midnight", "At 12.10 the German guns open, as scheduled; prisoners will speak of eighty-four batteries on the Surmelin valley. "
     "Rapid fire runs until about 1.55, then a moderately heavy schedule, with tear and sneezing gas on the forward areas and lethal gas on the supports and reserves. "
     "The 38th has its masks on by 12.15 and goes to slit trench and splinter-proof; its river platoons, 50 yards from the enemy, are untouched. "
     "The 30th's 2nd Battalion is caught at the south edge of the Bois d'Aigremont on its way to relieve the 1st, and the 7th has two battalions in one battalion's shelter. "
     "On the north bank the counter-preparation has caught a battalion of the 398th in the open and dispersed over half of it.", [0, 0], 9000, 300, "12.10 a.m."),
    ("01:50", "Boats and footbridges", "At 1.50 the Germans begin building bridges and ferries. About two there is a sudden increase of machine-gun and rifle fire along the river, and at 2.10 the first German infantry set foot on the south bank. "
     "They come down to the river in the dark at five places: the 398th opposite Company B, 30th; the 6th Grenadiers both sides of Mézy; the 5th Grenadiers at the Jaulgonne loop; the 175th over its east side; the 128th against the French. "
     "The 5th Grenadiers' I Battalion is caught on the narrow path down to the river and leaves its pontoons 100 metres short of the Marne; Companies E and H beat off and destroy the boats, H more than twenty boat loads. "
     "The crossing places are drawn about here.", [-500, 2000], 6500, 60, "1.50 a.m."),
    ("02:40", "The grenadiers at Mézy", "Grenadier Regiment 6 crosses on both sides of Mézy, on the front of Company G, 38th, and Company C, 30th, in boats and on a light floating footbridge before Company G. It is on the south bank by 2.40 and takes most of Mézy before dawn. "
     "Company G has one platoon of its four on the river bank, and Companies H and E two each; the map draws them on the railway. Company G's river platoon, Lieutenant David C. Calkins, is killed or put out of action to a man. "
     "At three McAlexander tells the brigade: 'No rifle fire thus far. Hvy. shelling from midnight on. All wire communications cut.' "
     "By 3.30 the grenadiers lie at the foot of the railway fill east of the station. Company G's second platoon, Lieutenant Mercer M. Phillips, killed, is fought out to a man; its third and fourth hold the forward edge.", [-900, 1600], 2500, 60, "2.40 a.m."),
    ("03:50", "The barrage moves", "At 3.50 the German rolling barrage starts from the railway, 100 metres in three minutes. Only the 175th is ready to follow it, and the 6th Grenadiers lose it. "
     "Company E's flank had touched the French 131st until four; now the French fall back. "
     "At four the I Battalion of the 47th crosses on its bridge at the east end of the Mont-Saint-Père island. Company C, 30th, stops it 200 metres south of the river, and the survivors go back to the north bank. "
     "Its III Battalion, sent to a ferry west of Mézy, never reaches it: machine guns at Mézy and the ruined bridge scatter it in the woods north of Chartèves.", [-1600, 1500], 4000, 30, "3.50 a.m."),
    ("04:15", "Companies G and H", "At 4.15 Companies G and H counter-attack the grenadiers and drive them back across the river; the remnants reach the north bank at five. "
     "Platoons of H go toward Mézy and come back with 42 prisoners. Captain Jesse W. Wooldridge's sweep between the railway and the river drives 185 over the line, and Sergeant Nunley's from the right brings in 76. "
     "From 4.15 the American guns fire again by quarter-hours until broad daylight. Company G loses half its men this day.", [-700, 1500], 2500, 60, "4.15 a.m."),
    ("04:30", "Behind Company E", "At four the 5th Grenadiers' Fusilier Battalion, over in two pontoons below Jaulgonne and through Varennes station after a short fight, comes along the road round the foot of the hill east of Moulins, behind Company E, with the II Battalion after it. "
     "At 4.30 Company F, Captain Thomas C. Reid, goes down the hill to meet them, Lieutenant Ralph Eberlin and then Lieutenant Carl C. Cramer leading the bayonet charges, and after several counter-attacks holds the hillside. "
     "Kurt Hesse of the 5th Grenadiers saw them come: 'in the high grain field, one can see storm columns advance, dressed in brown - Americans! ... Our men come running back.'", [450, 1300], 3000, 30, "4.30 a.m."),
    ("05:00", "From the railway", "By five the 398th is on the railway with both flanks open; it has overrun the forward platoons of Company B, 30th. The 30th's machine guns still hold by the destroyed bridge below Mont-Saint-Père and on the railway west of Le Ru Chailly farm. "
     "Shortly after five it attacks from the railway: its 1st Battalion south against the 30th and 7th, its 2nd and 3rd south-east toward the woods. "
     "The platoons of Companies I and F, 7th, under Lieutenants E. W. Gray and A. H. Baker, are destroyed where they stand on the railway by Le Ru Chailly. "
     "About five an artillery observer reports the enemy crossing at Gland and Mézy; nothing crossed at Gland.", [-2200, 300], 3500, 30, "5 a.m."),
    ("05:15", "The ridge", "On the crest east of Moulin Ruiné the 175th presses south. As soon as it is light Company F can see German boats crossing in front of Marcilly and Barzy. "
     "At 5.15 Company B, 38th, calls in its working details round Paroy. The enemy is seen coming out of the wood north-east of Paroy, and Company B, with part of Company D, takes position south of Launay in a fire fight. "
     "About 5.45 both captains see French and American machine-gunners falling back along the hill east of the Paroy-Launay road.", [900, -300], 4500, 60, "5.15 a.m."),
    ("07:00", "Three fronts", "At 5.55 the battalion orders B and D to the Aqueduct Line; the order reaches them about 6.55, and they move out about seven through Paroy. "
     "McAlexander has been committing his 3rd Battalion since six. It holds the Woods Line north and north-east of Connigis, and in the forenoon drives off Germans who have got into the ravine east of Launay. "
     "At eight he tells the brigade: 'Send reserves soon as possible. My lines have held but those on both flanks are reported to have withdrawn.' At 8.30: 'Captured few hundred Germans. Protect my flanks.' "
     "About eight the Pennsylvania companies try to fight their way back to their brigade, 3.5 km south; most are killed or taken.", [500, -600], 5500, 120, "about 7 a.m."),
    ("08:45", "The 47th crosses", "At 8.10 the 47th's II and III Battalions are ordered over the river west of Le Ru Chailly farm; the route is too exposed, so the order is changed and they are sent over the Mont-Saint-Père bridge to enter the line between the 6th Grenadiers and the 398th. The Germans do not yet know that the 6th Grenadiers have been thrown back across the river. "
     "About 8.45 the II Battalion crosses and makes for the railway, reaching out east for the 6th Grenadiers and west for the 398th; the III does not cross. "
     "About eight the 30th's platoon in Mézy, its Stokes mortars and machine guns came out of the village to the railway between the station and the road from the south.", [-1700, 1500], 3000, 30, "about 8.45 a.m."),
    ("09:00", "Stopped at Fossoy", "The 398th's 1st Battalion outflanks Le Ru Chailly farm, and by nine it is stopped at the northern edge of Fossoy and the woods to the east by Companies I and F of the 7th. The 7th holds from the highway east of Fossoy round the village to the railway embankment north-west of it. "
     "The 2nd and 3rd Battalions stop a short distance in front of Companies D, K and A, 30th. Patrols reach the woods east of Fossoy and south of La Herbennerie, and the woods north of Crézancy, which Company D had left believing itself outflanked; a German company of about forty gets into Crézancy. "
     "By nine the 398th's attack is over. The 3rd Battalion, 4th Infantry, less Company I, is put on the march to the Bois d'Aigremont.", [-2300, -200], 3500, 120, "9 a.m."),
    ("10:30", "Behind Mézy", "At 10.30 McAlexander: 'Div. Comdr. orders counter attack by all units. Co. K cover ground between Aqueduct and St. Eugene-Crezancy road. Co. I north thru Surmelin Valley.' "
     "About then Wooldridge, with scarcely a score of unwounded men, joins the 30th's detachment by the station: thirty riflemen under Lieutenant Marsh, twelve Stokes mortarmen under Lieutenant Winant, and his own cooks and clerks. "
     "Behind rock piles just back of Mézy they break an attack from the left rear by a body he puts at 300, and are fired on from a wood 800 yards behind them that the Germans had fortified that morning.", [-1000, 1100], 2500, 20, "about 10.30 a.m."),
    ("10:37", "Moulin Ruiné", "In the forenoon Companies B and D counter-attack the 175th near Moulin Ruiné and clear that part of the division's sector. Major Harry J. Keeley finds Captain William Freihoff with both about 300 yards east of it, two machine guns taken; one history puts the attack at nine and its prisoners at about 400. "
     "By 10.37 the German 36th Division's right has been driven back to a line from Moulin Ruiné to the west edge of Varennes and north-west to the river, and its reserves are ordered west from Reuilly and Sauvigny. "
     "Keeley calls B and D back to the Aqueduct Line, facing east and south-east, by 12.15. One German company under Lieutenant Oberg goes 4 km up the east slope of the Surmelin valley and holds out until evening.", [1100, 900], 3500, 30, "10.37 a.m."),
    ("11:00", "Back to the railway", "Shortly before eleven Major Fred L. Walker, believing his river platoons destroyed, orders the 1st Battalion, 30th, back to the Bois d'Aigremont, and Company K goes back to the Woods Line. "
     "At eleven the 398th is struck on both flanks from Mézy and Fossoy and goes back to the railway, which it holds by two, leaving machine guns at Le Ru Chailly farm. "
     "The 30th's platoons still on the bank, taken in the rear and fired on by their own guns, come away with Lieutenant James H. Gay: they take a large detachment of the 47th on the railway west of Mézy and another party in the fields south of it, about 150 prisoners with a major among them.", [-2000, 800], 4000, 60, "11 a.m."),
    ("12:15", "Noon", "About 12.15 the 47th's II Battalion is on the railway west of Mézy, its left company turned to face the village, in touch with the 398th. B and D are back on the Aqueduct Line facing east. "
     "At noon the French 73rd Division is ordered to counter-attack from behind the 3rd Division, north-east across the Surmelin.", [0, 0], 9000, 300, "about 12.15 p.m."),
    ("14:20", "Hold them to the high ground", "At 2.15 the 1st Battalion, 38th, is told to put a company on the west bank of the Surmelin north of Crézancy, facing east; Company D goes, and holds until about eight. Companies I and K turn to face east along the creek. "
     "At 2.20 McAlexander to Major Guy I. Rowe: 'Withdraw to Aqueduct line and place two Cos. along Surmelin between Moulin and Paroy in conjunction with K, the other Cos. to face E. and N. to prevent infiltration and hold enemy to high ground till night.' "
     "At 2.50 the 36th Division puts all three battalions of the 175th in line and the 10th Landwehr Division's 372nd Infantry is ordered over the river at Passy.", [600, 300], 5500, 120, "2.20 p.m."),
    ("15:00", "The Bois d'Aigremont", "At three, by the Battle Monuments Commission, or one by the regiment's own history, the 1st Battalion, 7th Infantry, attacks from Grèves farm through the Bois d'Aigremont toward Fossoy and Mézy. Shellfire breaks it up in the wood; Captain Newell B. Fiske is killed at the head of Company B, and two companies reach Fossoy after dark. "
     "All afternoon the 36th Division attacks the 38th's right flank with three regiments in line, and cannot take the west slope of the high ridge south of Varennes. "
     "Company M faces east toward Les Étangs farm and beats off an attack when the French lose the farm; Company L fights in the ravine east of Launay.", [-1950, -3000], 2000, 120, "3 p.m."),
    ("16:30", "Off the river", "About 4.30 the 38th's river companies come away in two groups at once. Company H, then Company G, go south along the Surmelin to the stream near Paroy, with the 30th's detachment and Stokes mortars, which have held the southern outskirts of Mézy against the 47th until now. "
     "Company E goes up the slope east of Moulins to B and F. By now the regiment has fought on its front and both flanks. "
     "Late in the afternoon Company A, 30th, leaves its wood for the reserve, and the Aqueduct Line in the 30th's sector is empty.", [0, 500], 4000, 60, "about 4.30 p.m."),
    ("18:30", "The order to go back", "At 6.30 the German command cancels the attack its two divisions were to make at 9.30 to take the Surmelin valley: the 36th Division is to organize for defence and the 10th to go back over the Marne. The 5th Grenadiers hold the woods at the Surmelin's mouth north-east of Moulins. "
     "At seven the 47th's III Battalion crosses and occupies Mézy, and its II puts an outpost in the woods north of Crézancy. "
     "Patrols of Company M, 7th, find La Bretonnerie, Le Ru Chailly and the woods east of Fossoy free of the enemy.", [0, 0], 9000, 300, "6.30 p.m."),
    ("19:30", "Les Étangs", "At 7.30 the French 73rd Division's counter-attack meets a German attack and makes very little progress, but French troops retake Les Étangs farm and join hands with Company M, 38th. Where it started from is not recorded; it is drawn coming up the east side of the valley. "
     "About eight the 30th goes forward again: Company A, 38th, to the woods south-west of Crézancy, Company G, 30th, to the woods east of Fossoy, Company I, 30th, into Fossoy. "
     "At nine the 1st Battalion, 38th, goes to the Woods Line; Company B stays on the hill west of Moulin Ruiné. The sun set at 8.46.", [1500, -1700], 4500, 120, "7.30 p.m."),
    ("23:00", "The Rock of the Marne", "At eleven the 38th's 2nd Battalion goes into reserve, G and H to the woods south-west of Saint-Eugène. At midnight its front is the 3rd Battalion east of Launay and Companies B, E and F on the hill east of Moulins; to its front and left the Germans are going back over the Marne. "
     "West of Reims the Germans gained about 8 km on the 15th, except where the 3rd Division stood. The division lost 3,151 killed and wounded from 15 to 17 July, nearly all on the 15th: the 7th 730, the 30th 659, the 38th 632. "
     "On the 17th the 111th Infantry reached the river line again; on the 18th the French Tenth and Sixth Armies attacked between Soissons and Château-Thierry, and on the 22nd the 38th crossed the Marne at Mézy. "
     "It was McAlexander's 'Rock of the Marne'. Hesse: 'It was the severest defeat of the war! ... never have I seen so many dead.'", [0, 0], 9000, 300, "11 p.m."),
]
# Each chapter as the narrator speaks it (docs/specs/narration.md, Period scripts): the same facts in the prose of a
# 1918 staff communiqué, numbers written as they are said. "The enemy" in the text's own words becomes "the Germans";
# the field messages keep their words, their abbreviations said in full.
# Chapters whose line waits for the line before to end, so it is not cut off (docs/specs/narration.md, The line and
# its chapter). Their title and caption wait with it; the map does not.
JOINED = {'Boats and footbridges', 'The grenadiers at Mézy', 'The barrage moves', 'Behind Company E', 'From the railway', 'The ridge',
          'Stopped at Fossoy', 'Behind Mézy', 'Moulin Ruiné', 'Back to the railway', 'Hold them to the high ground', "The Bois d'Aigremont", 'Off the river', 'Les Étangs'}
# Chapters whose script is cut to fit its time on screen: it may leave a fact of the text out, never add one.
BRIEF = {'Ten past midnight', 'Behind Mézy', 'Moulin Ruiné', 'Hold them to the high ground', 'The order to go back'}

NARRATION = {
    "Midnight on the Marne": "The American Third Division, Major General Joseph T. Dickman commanding, held the south bank of the Marne east of Château-Thierry. Here the Thirty-eighth Infantry, Colonel Ulysses G. McAlexander, held from Mézy station to the river six hundred metres west of Varennes, and the Surmelin valley behind it; the Thirtieth from Mézy to Fossoy; the Seventh beyond. Each had its outposts on the river and the railway, the Aqueduct Line on the slope and the Woods Line on the plateau, in rifle pits and shallow trenches. On the right the French One Hundred and Twenty-fifth Division held the Jaulgonne loop, with four companies of the American Twenty-eighth Division in its railway trenches. The French had learned the date on the eleventh of July, and the hour from prisoners taken on the evening of the fourteenth. At eleven forty-five that night the American guns had opened a counter-preparation upon the river and the roads to it, for half an hour. The German attack was to come over the river that night. The question was whether the Thirty-eighth could hold the Marne, and the Surmelin valley behind it.",
    "Ten past midnight": "At twelve ten the German guns opened; prisoners were to speak of eighty-four batteries. Rapid fire ran until about one fifty-five, with gas upon the forward areas and the supports. The Thirty-eighth had its masks on by twelve fifteen. On the north bank the counter-preparation had caught a battalion of the Three Hundred and Ninety-eighth in the open, and dispersed over half of it.",
    "Boats and footbridges": "At one fifty the Germans began building bridges and ferries. About two there was a sudden increase of machine-gun and rifle fire along the river, and at two ten the first German infantry set foot on the south bank. They came down to the river in the dark at five places: the Three Hundred and Ninety-eighth opposite Company B of the Thirtieth; the Sixth Grenadiers on both sides of Mézy; the Fifth Grenadiers at the Jaulgonne loop; the Hundred and Seventy-fifth over its east side; the Hundred and Twenty-eighth against the French. The First Battalion of the Fifth Grenadiers was caught on the narrow path down to the river, and left its pontoons a hundred metres short of the Marne; Companies E and H beat off and destroyed the boats, H more than twenty boat loads. The crossing places are drawn about here.",
    "The grenadiers at Mézy": "Grenadier Regiment Six crossed on both sides of Mézy, upon the front of Company G, Thirty-eighth, and Company C, Thirtieth, in boats and upon a light floating footbridge before Company G. It was on the south bank by two forty, and took most of Mézy before dawn. Company G had one platoon of its four on the river bank, and Companies H and E two each; the map draws them on the railway. Company G's river platoon, Lieutenant David C. Calkins, was killed or put out of action to a man. At three o'clock McAlexander told the brigade: 'No rifle fire thus far. Heavy shelling from midnight on. All wire communications cut.' By three-thirty the grenadiers lay at the foot of the railway fill east of the station. Company G's second platoon, under Lieutenant Mercer M. Phillips, who was killed, was fought out to a man; its third and fourth held the forward edge.",
    "The barrage moves": "At three fifty the German rolling barrage started from the railway, a hundred metres in three minutes. Only the Hundred and Seventy-fifth was ready to follow it, and the Sixth Grenadiers lost it. Company E's flank had touched the French Hundred and Thirty-first until four; now the French fell back. At four the First Battalion of the Forty-seventh crossed on its bridge at the east end of the Mont-Saint-Père island. Company C, Thirtieth, stopped it two hundred metres south of the river, and the survivors went back to the north bank. Its Third Battalion, sent to a ferry west of Mézy, never reached it: machine guns at Mézy and the ruined bridge scattered it in the woods north of Chartèves.",
    "Companies G and H": "At four fifteen Companies G and H counter-attacked the grenadiers and drove them back over the river; the remnants reached the north bank at five. Platoons of H went toward Mézy and came back with forty-two prisoners. Captain Jesse W. Wooldridge's sweep between the railway and the river drove a hundred and eighty-five over the line; Sergeant Nunley's from the right brought in seventy-six. From four fifteen the American guns fired again by quarter-hours until broad daylight. Company G lost half its men that day.",
    "Behind Company E": "At four the Fusilier Battalion of the Fifth Grenadiers, over in two pontoons below Jaulgonne and through Varennes station after a short fight, came along the road round the foot of the hill east of Moulins, behind Company E, with the Second Battalion after it. At four-thirty Company F, Captain Thomas C. Reid, went down the hill to meet them, Lieutenant Ralph Eberlin and then Lieutenant Carl C. Cramer leading the bayonet charges, and after several counter-attacks held the hillside. Kurt Hesse, of the Fifth Grenadiers, saw them come: 'in the high grain field, one can see storm columns advance, dressed in brown — Americans! ... Our men come running back.'",
    "From the railway": "By five the Three Hundred and Ninety-eighth was on the railway with both flanks open; it had overrun the forward platoons of Company B, Thirtieth. The Thirtieth's machine guns still held by the destroyed bridge below Mont-Saint-Père, and on the railway west of Le Ru Chailly farm. Shortly after five it attacked from the railway: its First Battalion south against the Thirtieth and Seventh, its Second and Third south-east toward the woods. The platoons of Companies I and F, Seventh, under Lieutenants E. W. Gray and A. H. Baker, were destroyed where they stood on the railway by Le Ru Chailly. About five an artillery observer reported the Germans crossing at Gland and Mézy; nothing crossed at Gland.",
    "The ridge": "On the crest east of Moulin Ruiné the Hundred and Seventy-fifth pressed south. As soon as it was light Company F could see German boats crossing in front of Marcilly and Barzy. At five fifteen Company B, Thirty-eighth, called in its working details round Paroy. The Germans were seen coming out of the wood north-east of Paroy, and Company B, with part of Company D, took position south of Launay in a fire fight. About five forty-five both captains saw French and American machine-gunners falling back along the hill east of the Paroy-Launay road.",
    "Three fronts": "At five fifty-five the battalion ordered B and D to the Aqueduct Line; the order reached them about six fifty-five, and they moved out about seven through Paroy. McAlexander had been committing his Third Battalion since six. It held the Woods Line north and north-east of Connigis, and in the forenoon drove off Germans who had got into the ravine east of Launay. At eight he told the brigade: 'Send reserves soon as possible. My lines have held but those on both flanks are reported to have withdrawn.' At eight-thirty: 'Captured few hundred Germans. Protect my flanks.' About eight the Pennsylvania companies tried to fight their way back to their brigade, three point five kilometres south; most were killed or taken.",
    "The 47th crosses": "At eight ten the Forty-seventh's Second and Third Battalions were ordered over the river west of Le Ru Chailly farm; the route was too exposed, so the order was changed and they were sent over the Mont-Saint-Père bridge, to enter the line between the Sixth Grenadiers and the Three Hundred and Ninety-eighth. The Germans did not yet know that the Sixth Grenadiers had been thrown back over the river. About eight forty-five the Second Battalion crossed and made for the railway, reaching east for the Sixth Grenadiers and west for the Three Hundred and Ninety-eighth; the Third did not cross. About eight the Thirtieth's platoon in Mézy, its Stokes mortars and machine guns had come out of the village to the railway, between the station and the road from the south.",
    "Stopped at Fossoy": "The Three Hundred and Ninety-eighth's First Battalion outflanked Le Ru Chailly farm, and by nine it was stopped at the northern edge of Fossoy and the woods to the east, by Companies I and F of the Seventh. The Seventh held from the highway east of Fossoy, round the village, to the railway embankment north-west of it. The Second and Third Battalions stopped short of Companies D, K and A, Thirtieth. Patrols reached the woods east of Fossoy and south of La Herbennerie, and the woods north of Crézancy, which Company D had left, believing itself outflanked; a German company of about forty got into Crézancy. By nine the Three Hundred and Ninety-eighth's attack was over. The Third Battalion, Fourth Infantry, less Company I, was put on the march to the Bois d'Aigremont.",
    "Behind Mézy": "At ten-thirty McAlexander sent word that the division commander ordered a counter-attack by all units. About then Wooldridge, with scarcely a score of unwounded men, joined the Thirtieth's detachment by the station; behind rock piles just back of Mézy they broke an attack from the left rear by a body he put at three hundred.",
    "Moulin Ruiné": "In the forenoon Companies B and D counter-attacked the Hundred and Seventy-fifth near Moulin Ruiné, and cleared that part of the division's sector. Major Harry J. Keeley found Captain William Freihoff with both, about three hundred yards east of it; one history puts the attack at nine, and its prisoners at about four hundred. By ten thirty-seven the right of the German Thirty-sixth Division had been driven back to a line from Moulin Ruiné to the west edge of Varennes, and north-west to the river. Keeley called B and D back to the Aqueduct Line by twelve fifteen. One German company, under Lieutenant Oberg, went four kilometres up the east slope of the Surmelin valley, and held out until evening.",
    "Back to the railway": "Shortly before eleven Major Fred L. Walker, believing his river platoons destroyed, ordered the First Battalion, Thirtieth, back to the Bois d'Aigremont, and Company K went back to the Woods Line. At eleven the Three Hundred and Ninety-eighth was struck on both flanks from Mézy and Fossoy, and went back to the railway, which it held by two, leaving machine guns at Le Ru Chailly farm. The Thirtieth's platoons still on the bank, taken in the rear and fired on by their own guns, came away with Lieutenant James H. Gay: they took a large detachment of the Forty-seventh on the railway west of Mézy, and another party in the fields south of it, about a hundred and fifty prisoners, a major among them.",
    "Noon": "About twelve fifteen the Forty-seventh's Second Battalion was on the railway west of Mézy, its left company turned to face the village, in touch with the Three Hundred and Ninety-eighth. B and D were back on the Aqueduct Line facing east. At noon the French Seventy-third Division was ordered to counter-attack from behind the Third Division, north-east across the Surmelin.",
    "Hold them to the high ground": "At two fifteen the First Battalion, Thirty-eighth, was told to put a company on the west bank of the Surmelin north of Crézancy; Company D went, and held until about eight. Companies I and K turned to face east along the creek. At two twenty McAlexander ordered Major Guy I. Rowe back to the Aqueduct line, 'to prevent infiltration and hold enemy to high ground till night.' At two fifty the Thirty-sixth Division put all three battalions of the Hundred and Seventy-fifth in line, and the Tenth Landwehr Division's Three Hundred and Seventy-second Infantry was ordered over the river at Passy.",
    "The Bois d'Aigremont": "At three, by the Battle Monuments Commission, or at one by the regiment's own history, the First Battalion, Seventh Infantry, attacked from Grèves farm through the Bois d'Aigremont toward Fossoy and Mézy. Shellfire broke it up in the wood; Captain Newell B. Fiske was killed at the head of Company B, and two companies reached Fossoy after dark. All afternoon the Thirty-sixth Division attacked the right flank of the Thirty-eighth with three regiments in line, and could not take the west slope of the high ridge south of Varennes. Company M faced east toward Les Étangs farm, and beat off an attack when the French lost the farm; Company L fought in the ravine east of Launay.",
    "Off the river": "About four-thirty the river companies of the Thirty-eighth came away in two groups at once. Company H, then Company G, went south along the Surmelin to the stream near Paroy, with the Thirtieth's detachment and Stokes mortars, which had held the southern outskirts of Mézy against the Forty-seventh until then. Company E went up the slope east of Moulins to B and F. By now the regiment had fought on its front and on both flanks. Late in the afternoon Company A, Thirtieth, left its wood for the reserve, and the Aqueduct Line in the Thirtieth's sector was left empty.",
    "The order to go back": "At six-thirty the German command cancelled the attack its two divisions were to make at nine-thirty to take the Surmelin valley: the Thirty-sixth Division was to organize for defence, and the Tenth to go back over the Marne. At seven the Third Battalion of the Forty-seventh crossed and occupied Mézy, and its Second put an outpost in the woods north of Crézancy. Patrols of Company M, Seventh, found La Bretonnerie, Le Ru Chailly and the woods east of Fossoy clear.",
    "Les Étangs": "At seven-thirty the counter-attack of the French Seventy-third Division met a German attack, and made very little progress; but French troops retook Les Étangs farm, and joined hands with Company M, Thirty-eighth. Where it started from is not recorded; the map draws it coming up the east side of the valley. About eight the Thirtieth went forward again: Company A, Thirty-eighth, to the woods south-west of Crézancy; Company G, Thirtieth, to the woods east of Fossoy; Company I, Thirtieth, into Fossoy. At nine the First Battalion, Thirty-eighth, went to the Woods Line; Company B stayed on the hill west of Moulin Ruiné. The sun set at eight forty-six.",
    "The Rock of the Marne": "At eleven the Second Battalion of the Thirty-eighth went into reserve, G and H to the woods south-west of Saint-Eugène. At midnight its front was the Third Battalion east of Launay, and Companies B, E and F on the hill east of Moulins; to its front and left the Germans were going back over the Marne. West of Reims the Germans had gained about eight kilometres on the fifteenth, except where the Third Division stood. The division lost three thousand one hundred and fifty-one killed and wounded from the fifteenth to the seventeenth of July, nearly all of them on the fifteenth: the Seventh seven hundred and thirty, the Thirtieth six hundred and fifty-nine, the Thirty-eighth six hundred and thirty-two. On the seventeenth the Hundred and Eleventh Infantry reached the river line again; on the eighteenth the French Tenth and Sixth Armies attacked between Soissons and Château-Thierry; and on the twenty-second the Thirty-eighth crossed the Marne at Mézy. It was McAlexander's 'Rock of the Marne'. In Hesse's words: 'It was the severest defeat of the war! ... never have I seen so many dead.'",
}
assert set(NARRATION) == {c[1] for c in CHAPTERS}, "every chapter has a narration script, and no script lacks a chapter"
events = [dict(t=t, title=a, text=b, narration=NARRATION[a], **({"joined": True} if a in JOINED else {}), **({"brief": True} if a in BRIEF else {}), at=at_, view=v, speed=s, **({"when": w} if w else {})) for t, a, b, at_, v, s, w in CHAPTERS]
for e in events:  # without `when` the card speaks the nearest hour (app.js chapterWhen), so it must be near the frame's clock
    s = sec(e["t"]); hh = [n % 12 or 12 for n in (s // 3600, s // 3600 + 1)]; num = re.search(r"\d+", e.get("when", ""))
    assert not num or int(num[0]) in hh, (e["t"], e["when"], "the card's hour is not the frame's")
    assert "when" in e or abs(s - math.floor(s / 3600 + 0.5) * 3600) <= 15 * 60, (e["t"], e["title"], "give it a when")
    assert e["speed"] in (1, 2, 5, 10, 20, 30, 60, 120, 300, 600, 1800, 3600, 7200), (e["title"], e["speed"], "not a speed the menu offers (SPEEDS)")
    assert on_map(e["at"]) and e["view"] <= 2 * HALF_EXTENT, (e["title"], "a frame off the map")
assert [sec(e["t"]) for e in events] == sorted(sec(e["t"]) for e in events)

OUTCOME = {"result": "American defensive victory: the 3rd Division held the Surmelin valley and threw the crossings at Mézy back over the river", "losses": [
    ["american", "The 3rd Division lost 3,151 from 15 to 17 July, nearly all on the 15th: 662 killed, 102 died of wounds and 2,387 wounded; the table counts no prisoners or missing. The 7th Infantry lost 730, the 30th 659, the 38th 632, the 6th Engineers 307 and the 10th Field Artillery 202. The 30th's French citation gives 25 officers and 1,400 men, which must count the gassed and missing. The four Pennsylvania companies lost several hundred men; Company C, 110th, 24 killed, 48 wounded and 65 taken."],
    ["german", "No total was found. Grenadier Regiment 5 left more than 60 per cent of the men it led to battle dead or wounded, by Hesse; Grenadier Regiment 6 'encountered a superior foe and was annihilated'. The prisoner counts (a few hundred to the 38th by 8.30, about 400 to Companies B and D, about 150 to Gay) overlap and are not added."],
    ["french", "Not found in the sources read."]],
    "note": "German strengths are not recorded: a battalion is drawn at about 650. The companies, the crossing places, the Aqueduct and Woods Lines and the French positions are placed from the text, not from a map of 1918. All times are Allied, an hour behind the German clock."}
def a(url, text): return f"<a href='{url}' target='_blank'>{text}</a>"
SOURCES = [
    "American Battle Monuments Commission, " + a("https://archive.org/details/3dDivisionSummaryOfOperationsInTheWorldWar", "<i>3d Division, Summary of Operations in the World War</i>") + " (1944): the core source, written from the American unit reports and the German war diaries, with every time in Allied time; its casualty and strength tables.",
    "American Battle Monuments Commission, " + a("https://archive.org/details/americanarmiesba00wash", "<i>American Armies and Battlefields in Europe</i>") + " (1938), pp. 59-63 and 96.",
    a("https://archive.org/details/historyofthirddi00unse", "<i>History of the Third Division, United States Army, in the World War</i>") + " (Andernach-on-the-Rhine, 1919): the 7th, 30th and 38th Infantry, the 3rd Field Artillery Brigade and the 1st Battalion, 10th Field Artillery.",
    "Jesse W. Wooldridge, " + a("https://archive.org/details/giantsofmarnesto00wool", "<i>The Giants of the Marne: A Story of McAlexander and His Regiment</i>") + " (1923): Company G, Major Keeley's report of Companies B and D, and the 38th's field messages with their times.",
    "Stephen C. McGeorge and Mason W. Watson, " + a("https://www.govinfo.gov/content/pkg/GOVPUB-D114-PURL-gpo106475/pdf/GOVPUB-D114-PURL-gpo106475.pdf", "<i>The Marne, 15 July-6 August 1918</i>") + ", U.S. Army Campaigns of World War I (Center of Military History).",
    "Kurt Hesse, adjutant of Grenadier Regiment 5, from <i>Das Marne-Drama des 15. Juli 1918</i>, in Charles F. Horne ed., <i>Source Records of the Great War</i>, vol. VI (1923), as reproduced at " + a("http://www.firstworldwar.com/diaries/secondmarne.htm", "firstworldwar.com") + "; his times are an hour ahead and are converted here.",
    "War Department, " + a("https://archive.org/details/historiesoftwohu00unit", "<i>Histories of Two Hundred and Fifty-One Divisions of the German Army</i>") + " (1920); H. G. Proctor, " + a("https://archive.org/details/irondivisionnati00proc", "<i>The Iron Division</i>") + " (1919), for the four Pennsylvania companies.",
    "Places from OpenStreetMap contributors (ODbL), the IGN gazetteer (BD TOPO place names) and the IGN 1:50,000 map of about 1950; the Marne is OpenStreetMap's riverbank, and the woods are OpenStreetMap's on the plateaux and slopes, the valley's post-war plantations and gravel pits left out. " + O["source"] + ". Sunrise and sunset computed for the place and date, Allied summer time.",
    "Placed by inference, not from the sources: every crossing place; the German start positions on the north bank; the French battalions and their line of retreat; the 73rd Division's start line; the Aqueduct Line (±300 m) and the Woods Line (±400 m); Le Souvrien farm and Battery B; the 398th going back over the river in the evening; the 175th's battalions on the ridge after ten. The 1st Battalion, 7th Infantry, is drawn whole reaching Fossoy, where two of its companies did.",
    "Terrain: " + T["source"] + ", 30 m, sampled to 22.5 m. A surface model: the woods and villages stand a few metres proud of the ground.",
]
TINTS = [dict(color="rgba(225,228,232,0.3)", **{"from": "03:30", "until": "07:00"})]  # mist on the river from dawn; when it cleared is inferred
battle = dict(
    id="second-marne", name="Second Battle of the Marne", date="1918-07-15", dateText="15 July 1918",
    place="Mézy and the Surmelin valley, east of Château-Thierry, Aisne, France",
    origin=dict(lat=LAT0, lon=LON0), extent=2 * HALF_EXTENT, start=START, end=END, sunrise="04:57", sunset="20:46", speed=60, lapse=3600, menPerDot=10,
    water=WATER, terrainExaggeration=2, contourInterval=10, trees=dict(density=0.006), fields=FIELDS, wind=dict(x=0.4, y=0.3), view=dict(x=0, y=0, width=2 * HALF_EXTENT),
    sides=dict(american=dict(name="Americans (3rd Division, Dickman; four companies of the 28th Division)", color="#2a55a0", light="#7090c8", dark="#15305e"),
               french=dict(name="French (125th and 73rd Divisions)", color="#6d8fb5", light="#a9c0dc", dark="#36506e"),
               german=dict(name="Germans (XXIII Reserve Corps, von Kathen)", color="#4a4a42", light="#8c8c80", dark="#22221e")),
    features=features + SMOKE, units=units, events=events, tints=TINTS, outcome=OUTCOME, sources=SOURCES,
)
battle["sound"] = {"kit": {"american": "us", "french": "fr", "german": "de"}}
json.dump(battle, open(HERE + "battle.json", "w"), indent=1)
print(len(units), "units,", len(events), "events,", len(features), "features,", len(FIELDS), "fields,", len(WOODS), "woods")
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
