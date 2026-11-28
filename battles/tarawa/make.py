# Builds battles/tarawa/battle.json and the 1943 island in terrain.json. Run from the repo root:
# python3 battles/tarawa/make.py
# Local metres from 1.3608N 172.9362E (x east, y north). The 6.4 km square holds all of Betio, the reef round it and 3.4 km
# of the lagoon to the north, where the amtracs ran in. The line of departure, the transports and Bairiki are off the map.
# Every place is kept in latitude and longitude and converted once; anchors are the research note's (issue #103), and every
# place it gives at 200 m or worse is labelled "about here". Clock times are the task force's zone time, UTC+12, the clock
# of Alexander's Across the Reef.
import json, math, datetime as dt
HERE = "battles/tarawa/"
LAT0, LON0 = 1.3608, 172.9362
KX, KY = 111320 * math.cos(math.radians(LAT0)), 111320  # tools/fetch_terrain.py's metres per degree
def M(lat, lon): return (round((lon - LON0) * KX), round((lat - LAT0) * KY))
HALF_EXTENT = 3200

# ---- the clock: 20 to 23 November 1943, UTC+12 ----
UTC = dt.timezone.utc
T0 = dt.datetime(1943, 11, 20, tzinfo=UTC)
def D(day, hm): return f"1943-11-{day:02d} {hm}"
def sec(t): return (dt.datetime.strptime(t, "%Y-%m-%d %H:%M:%S" if t.count(":") == 2 else "%Y-%m-%d %H:%M").replace(tzinfo=UTC) - T0).total_seconds()
def fmt(s): s = round(s); return (T0 + dt.timedelta(seconds=s)).strftime("%Y-%m-%d %H:%M" + (":%S" if s % 60 else ""))
def plus(t, mins): return fmt(sec(t) + mins * 60)
START, END = D(20, "05:00"), D(23, "13:30")

# ---- terrain: the island of 1943 ----
# The surface model is today's Betio: its town and palms stand 4 to 10 m up, a port juts 300 to 700 m into the lagoon from
# the middle of the north shore, and the Nippon Causeway (1985) runs south-east from the tail to Bairiki. As the note draws
# it: the port is cut back to the natural shore, the causeway and every speck not joined to the island go to sea, and the
# land is flattened to the island's own few feet, 1.0 m at the shore rising to 3.0 m (10 feet) 120 m in. The sea and the
# reef flat are 0.05 under a water level of 0.5, so no cell is 0, which the page reads as a gap. The surface model's
# heights of its land cells are kept in terrain.json under "dsm" (every other cell was 0), so a rerun starts from them.
WATER, SEA, LOW, HIGH, RAMP = 0.5, 0.05, 1.0, 3.0, 120
T = json.load(open(HERE + "terrain.json"))
COLS, SP = T["cols"], T["spacing"]; HALF = COLS * SP / 2
assert abs(HALF - HALF_EXTENT) < 1, "terrain.json is not the battle's extent"
if "dsm" in T:
    T["z"] = [0.0] * (COLS * COLS)
    for i, v in T.pop("dsm"): T["z"][i] = v
DSM = list(T["z"])
def centre(i): r, c = divmod(i, COLS); return (c * SP - HALF + SP / 2, HALF - r * SP - SP / 2)
# The natural north shore under the port, west to east: the harbour basin's inner edge in the surface model, which bulges
# to the pier's root [the note §1.4]
PORT_SHORE = [M(1.35837, 172.92812), M(1.35896, 172.92991), M(1.35913, 172.93081), M(1.35886, 172.93351), M(1.35810, 172.93487)]
def shore_y(x, line):
    for (x0, y0), (x1, y1) in zip(line, line[1:]):
        if x0 <= x <= x1: return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    return None
CAUSEWAY_X = M(1.34436, 172.95462)[0] + 30  # east of where the tail's palms end [DEM]
land = []
for i, v in enumerate(DSM):
    x, y = centre(i); top = shore_y(x, PORT_SHORE)
    land.append(v > 0.5 and not (top is not None and y > top) and x < CAUSEWAY_X)
# keep only the island: the cells joined to the island's middle through their four neighbours
seed = int((HALF - M(1.35650, 172.92600)[1]) / SP) * COLS + int((M(1.35650, 172.92600)[0] + HALF) / SP)
assert land[seed], "the island's middle is not land"
keep, st = set(), [seed]
while st:
    i = st.pop()
    if i in keep or not land[i]: continue
    keep.add(i); r, c = divmod(i, COLS)
    st += [j for j, ok in ((i - COLS, r > 0), (i + COLS, r < COLS - 1), (i - 1, c > 0), (i + 1, c < COLS - 1)) if ok]
def edt(src):  # metres from each cell centre to the nearest source cell's centre (Felzenszwalb and Huttenlocher)
    INF = 1e12
    def one(f):
        n = len(f); v, z, d = [0] * n, [0.0] * (n + 1), [0.0] * n; k = 0; z[0], z[1] = -INF, INF
        for q in range(1, n):
            while True:
                s = ((f[q] + q * q) - (f[v[k]] + v[k] * v[k])) / (2 * q - 2 * v[k])
                if s <= z[k]: k -= 1
                else: break
            k += 1; v[k] = q; z[k] = s; z[k + 1] = INF
        k = 0
        for q in range(n):
            while z[k + 1] < q: k += 1
            d[q] = (q - v[k]) ** 2 + f[v[k]]
        return d
    g = [0.0 if s else INF for s in src]
    for r in range(COLS): g[r * COLS:(r + 1) * COLS] = one(g[r * COLS:(r + 1) * COLS])
    for c in range(COLS):
        col = one(g[c::COLS])
        for r in range(COLS): g[r * COLS + c] = col[r]
    return [math.sqrt(v) * SP for v in g]
ISLAND = [i in keep for i in range(COLS * COLS)]
TO_SEA = edt([not v for v in ISLAND])  # metres inland to the nearest sea cell
TO_LAND = edt(ISLAND)  # metres out to the nearest land cell
T["z"] = [round(LOW + (HIGH - LOW) * min(1, max(0, TO_SEA[i] - SP / 2) / RAMP), 2) if ISLAND[i] else SEA for i in range(COLS * COLS)]
T["dsm"] = [[i, v] for i, v in enumerate(DSM) if v]
json.dump(T, open(HERE + "terrain.json", "w"), separators=(",", ":"))
def sample(A, x, y):  # bilinear, as the page samples the map (sim.js terrainGrid)
    fc = min(max((x + HALF) / SP - 0.5, 0), COLS - 1.001); fr = min(max((HALF - y) / SP - 0.5, 0), COLS - 1.001)
    c, r = int(fc), int(fr); u, v = fc - c, fr - r; i = r * COLS + c
    return (A[i] * (1 - u) + A[i + 1] * u) * (1 - v) + (A[i + COLS] * (1 - u) + A[i + COLS + 1] * u) * v
def on_land(p): return max(abs(p[0]), abs(p[1])) < HALF_EXTENT and sample(T["z"], *p) > WATER
def seaward(p): return sample(TO_LAND, *p) - SP / 2 if not on_land(p) else -(sample(TO_SEA, *p) - SP / 2)  # metres out from the shore

# ---- the coast: the island's waterline traced through the cells (marching squares at the water level) ----
def trace(A, lv):
    seg = {}
    def put(a, b): seg.setdefault(a, []).append(b); seg.setdefault(b, []).append(a)
    for r in range(COLS - 1):
        for c in range(COLS - 1):
            a, b, d, e = A[r * COLS + c], A[r * COLS + c + 1], A[(r + 1) * COLS + c + 1], A[(r + 1) * COLS + c]
            f = lambda p, q: (lv - p) / (q - p) if q != p else 0.5
            top, right, bot, left = (c + f(a, b), r), (c + 1, r + f(b, d)), (c + f(e, d), r + 1), (c, r + f(a, e))
            idx = (8 if a >= lv else 0) | (4 if b >= lv else 0) | (2 if d >= lv else 0) | (1 if e >= lv else 0)
            L = {1: [left, bot], 2: [bot, right], 3: [left, right], 4: [top, right], 5: [top, right, left, bot], 6: [top, bot], 7: [top, left],
                 8: [top, left], 9: [top, bot], 10: [top, left, right, bot], 11: [top, right], 12: [left, right], 13: [bot, right], 14: [left, bot]}.get(idx, [])
            for k in range(0, len(L), 2): put(tuple(round(v, 4) for v in L[k]), tuple(round(v, 4) for v in L[k + 1]))
    loops, seen = [], set()
    for start in seg:
        if start in seen: continue
        loop, prev, cur = [start], None, start; seen.add(start)
        while True:
            nxt = next((q for q in seg[cur] if q != prev and q not in seen), None)
            if nxt is None: break
            loop.append(nxt); seen.add(nxt); prev, cur = cur, nxt
        loops.append([(c * SP - HALF + SP / 2, HALF - r * SP - SP / 2) for c, r in loop])
    return max(loops, key=len)
def smooth(pts, n=2, closed=True):
    for _ in range(n):
        m = len(pts); pts = [((pts[i - 1][0] + 2 * pts[i][0] + pts[(i + 1) % m][0]) / 4, (pts[i - 1][1] + 2 * pts[i][1] + pts[(i + 1) % m][1]) / 4) for i in range(m)]
    return pts
def resample(pts, every, closed=True):  # points every `every` metres along a polyline
    if closed: pts = pts + [pts[0]]
    out, acc = [pts[0]], 0.0
    for a, b in zip(pts, pts[1:]):
        seg_ = math.dist(a, b); s = every - acc
        while s <= seg_: out.append((a[0] + (b[0] - a[0]) * s / seg_, a[1] + (b[1] - a[1]) * s / seg_)); s += every
        acc = (acc + seg_) % every
    return out[:-1] if closed and math.dist(out[0], out[-1]) < every / 2 else out
def area(p): return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(p, p[1:] + p[:1])) / 2
COAST = resample(smooth(trace(T["z"], WATER)), 20)
if area(COAST) < 0: COAST = COAST[::-1]  # counter-clockwise
def nearest(p): return min(range(len(COAST)), key=lambda i: math.dist(COAST[i], p))
def coast_between(a, b):  # the waterline from the point nearest a to the point nearest b, counter-clockwise
    i, j = nearest(a), nearest(b); n = len(COAST)
    return [COAST[(i + k) % n] for k in range((j - i) % n + 1)]
def normal_out(pts, k):  # unit vector out to sea at pts[k] (the coast runs counter-clockwise, so the sea is on its right)
    a, b = pts[max(0, k - 1)], pts[min(len(pts) - 1, k + 1)]; dx, dy = b[0] - a[0], b[1] - a[1]; n = math.hypot(dx, dy) or 1
    return (dy / n, -dx / n)
def offset(pts, d): return [(p[0] + normal_out(pts, k)[0] * d, p[1] + normal_out(pts, k)[1] * d) for k, p in enumerate(pts)]
def band(a, b, out=30, inn=30):  # a polygon across the waterline from a to b: `out` metres to sea, `inn` inland
    line = coast_between(a, b)
    return [[round(x), round(y)] for x, y in offset(line, out) + offset(line, -inn)[::-1]]
def inland(p, d):  # from p straight in from the nearest waterline, d metres
    k = nearest(p); nx, ny = normal_out(COAST, k); q = COAST[k]; return (round(q[0] - nx * d), round(q[1] - ny * d))

# ---- places (WGS84), from the note's anchor table ----
PLACES = {
    'beak': (1.35981, 172.92039), 'sw': (1.35334, 172.91836), 'cove': (1.35770, 172.92461), 'r1r2': (1.35851, 172.92587),
    'pier_root': (1.35887, 172.92991), 'pier_end': (1.36296, 172.92991), 'bp_wharf': (1.35819, 172.93323),
    'blockhouse': (1.35696, 172.93197), 'pillbox': (1.35775, 172.93306), 'coconut': (1.35748, 172.93216), 'bombproof': (1.35667, 172.93135),
    'r3_end': (1.35676, 172.93710), 'b1b2': (1.35370, 172.92811), 'sw_guns': (1.35370, 172.91868), 'se_guns': (1.34924, 172.94637),
    'contact': (1.35370, 172.92748), 'line_d2': (1.35361, 172.93512), 'rw_west': (1.35541, 172.92371), 'rw_loop': (1.35505, 172.93719),
    'tail_end': (1.34436, 172.95462),
}
P = {k: M(*v) for k, v in PLACES.items()}

# ---- the reef: from the waterline out to its edge, a ring round the island ----
# The edge lies at a distance from the shore that varies round it [the note §1.3]: 457 m (500 yards) off Red 2 and the
# pier, 650 m off Red 1's cove, 600 m off Red 3, 900 m off Green Beach, 650 m off the south shore, 450 m round the tail.
# It is the contour where the distance to land equals that figure, blended between these points by inverse distance.
REEF_AT = [(M(1.36020, 172.92470), 650), (M(1.36230, 172.91990), 700), (M(1.35660, 172.91200), 900), (M(1.34850, 172.91400), 760),
           (M(1.34700, 172.92500), 650), (M(1.34600, 172.93600), 650), (M(1.34150, 172.94800), 500), (M(1.33950, 172.95800), 450),
           (M(1.35050, 172.94950), 450), (M(1.35750, 172.94100), 600), (M(1.36150, 172.93450), 600), (M(1.36296, 172.92991), 457),
           (M(1.36150, 172.92750), 500)]
def reach(x, y):
    w = [(1 / max(1.0, math.dist((x, y), p)) ** 3, d) for p, d in REEF_AT]
    return sum(a * d for a, d in w) / sum(a for a, _ in w)
F = [TO_LAND[i] - reach(*centre(i)) for i in range(COLS * COLS)]
REEF_EDGE = resample(smooth(trace([-v for v in F], 0), 3), 40)
if area(REEF_EDGE) < 0: REEF_EDGE = REEF_EDGE[::-1]
# the ring: the edge counter-clockwise, then the coast clockwise, joined by a slit at the tail's end
k_out = min(range(len(REEF_EDGE)), key=lambda i: math.dist(REEF_EDGE[i], P['tail_end']))
k_in = nearest(P['tail_end'])
outer = REEF_EDGE[k_out:] + REEF_EDGE[:k_out + 1]
inner = (COAST[k_in:] + COAST[:k_in + 1])[::-1]
REEF = [[round(x), round(y)] for x, y in outer + inner]
def in_poly(poly, p):
    x, y, c = p[0], p[1], False
    for (xi, yi), (xj, yj) in zip(poly, poly[-1:] + poly[:-1]):
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi: c = not c
    return c
def on_reef(p): return in_poly(REEF, p)
PIER_EDGE = max(y for x, y in REEF_EDGE if abs(x - M(*PLACES['pier_end'])[0]) < 40)
assert abs(PIER_EDGE - M(*PLACES['pier_end'])[1]) < 60, (PIER_EDGE, "the reef's edge is not at the pier's end")

# ---- features ----
features = []
def label(name, p, dx=0, dy=0, **kw): return dict(name=name, at=[round(p[0] + dx), round(p[1] + dy)], **kw)
def ring(c, r=18, n=8): return [[round(c[0] + r * math.cos(2 * math.pi * i / n)), round(c[1] + r * math.sin(2 * math.pi * i / n))] for i in range(n)]
def line(*pts): return [[round(x), round(y)] for x, y in pts]
PIER = [P['pier_root'], P['pier_end']]
BP = [P['bp_wharf'], (P['bp_wharf'][0] + 10, P['bp_wharf'][1] + 70)]  # the Burns-Philp wharf, stubby [INF: 70 m]
SEAWALL = [(round(x), round(y)) for x, y in offset(coast_between(P['beak'], P['r3_end']), -12)]  # along the north beaches [INF]
RUNWAY_HALF = 30  # m [INF]
def strip(a, b, w):  # a rectangle w metres either side of a to b
    dx, dy = b[0] - a[0], b[1] - a[1]; n = math.hypot(dx, dy); ux, uy = -dy / n * w, dx / n * w
    return [[round(a[0] + ux), round(a[1] + uy)], [round(b[0] + ux), round(b[1] + uy)], [round(b[0] - ux), round(b[1] - uy)], [round(a[0] - ux), round(a[1] - uy)]]
RUNWAY = strip(P['rw_west'], P['rw_loop'], RUNWAY_HALF)
APEX = (P['pier_root'][0], P['pier_root'][1] - 90)  # the taxiway triangle's apex south of the pier [ATR-I, INF]
TAXI_W, TAXI_E = (P['rw_west'][0] + 330, P['rw_west'][1] - 10), (P['rw_loop'][0] - 260, P['rw_loop'][1] + 5)
features += [
    dict(type="reef", name="Reef", poly=REEF),
    dict(type="road", name="", pts=line(*PIER)), dict(type="road", name="", pts=line(*BP)),
    dict(type="works", name="seawall", pts=[list(p) for p in SEAWALL]),
    dict(type="road", name="", pts=line(TAXI_W, APEX, TAXI_E)),
    dict(type="road", name="", pts=line(*resample([P['rw_loop'], (P['rw_loop'][0] + 70, P['rw_loop'][1] + 60), (P['rw_loop'][0] + 140, P['rw_loop'][1]), (P['rw_loop'][0] + 70, P['rw_loop'][1] - 60), P['rw_loop']], 20, False))),
]
STRONG = {'reentrant': inland(P['cove'], 45), 'pillbox': P['pillbox'], 'coconut': P['coconut'], 'bombproof': P['bombproof'],
          'blockhouse': P['blockhouse'], 'sw_guns': P['sw_guns'], 'se_guns': P['se_guns']}
features += [dict(type="redoubt", poly=ring(p, 22 if k in ('bombproof', 'blockhouse') else 16)) for k, p in STRONG.items()]
features += [
    label("RED 1", inland(P['cove'], 120), dx=-60), label("RED 2", inland(((P['r1r2'][0] + P['pier_root'][0]) / 2, P['r1r2'][1]), 80)),
    label("RED 3", inland(((P['pier_root'][0] + P['r3_end'][0]) / 2, P['r3_end'][1] + 100), 90)),
    label("GREEN BEACH", inland((P['sw'][0], (P['sw'][1] + P['beak'][1]) / 2), 130), rot=-80),
    label("BLACK 1", inland(((P['sw'][0] + P['b1b2'][0]) / 2, P['b1b2'][1]), 70)), label("BLACK 2", inland((P['b1b2'][0] + 650, P['b1b2'][1]), 70)),
    label("the re-entrant", inland(P['cove'], 170), dx=40), label("airfield", ((P['rw_west'][0] + P['rw_loop'][0]) / 2, (P['rw_west'][1] + P['rw_loop'][1]) / 2 - 70)),
    label("long pier", inland(P['pier_root'], 40), dx=-110), label("Burns-Philp wharf", inland(P['bp_wharf'], 45), dx=60),
    label("Shibasaki's blockhouse", P['blockhouse'], dx=95, dy=-35), label("bombproof (about here)", P['bombproof'], dx=-120, dy=-40),
    label("8-inch guns", P['sw_guns'], dx=110, dy=20), label("8-inch guns", P['se_guns'], dx=-40, dy=70),
    label("BETIO", (600, -880)),
]
FIELDS = [RUNWAY]  # the runway, bare coral, kept free of palms
TREES_CLEAR = [[list(p) for p in [TAXI_W, APEX, TAXI_E]]]

# ---- order of battle: (id, side, short, name, commander, type, strength, extra) ----
# American strengths are the note's: a landing team about 900, its assault companies in the amtracs 500, its boated fourth
# wave 300 [INF]. The Japanese are nine sector garrisons of the 2,619 naval troops and the two labour units, 2,217, all
# placed by inference round the record's totals [the note §2.2].
LOOSE = dict(loose=True)
OOB = [
    ("hawkins", "us", "Hawkins", "Scout-Sniper Platoon, 2nd Marines, with a squad of engineers (drawn as 40)", "1st Lt. William D. Hawkins", "infantry", 40, LOOSE),
    ("ik32", "us", "3/2", "3rd Battalion, 2nd Marines: I and K Companies, landed in amtracs on Red 1", "Maj. John F. Schoettel", "infantry", 500, LOOSE),
    ("ryan", "us", "Ryan", "L Company, 3/2, and the strays who joined it: 'Ryan's Orphans'", "Maj. Michael P. Ryan", "infantry", 200, LOOSE),
    ("hq32", "us", "3/2 HQ", "3rd Battalion, 2nd Marines: headquarters and fourth wave, afloat till sunset", "Maj. John F. Schoettel", "infantry", 250, LOOSE),
    ("efg22", "us", "2/2", "2nd Battalion, 2nd Marines: E, F and G Companies, landed in amtracs on Red 2", "Lt. Col. Herbert R. Amey Jr. (killed); Lt. Col. Walter Jordan", "infantry", 400, LOOSE),
    ("hq22", "us", "2/2 HQ", "2nd Battalion, 2nd Marines: headquarters and fourth wave, which waded in", "Lt. Col. Walter Jordan", "infantry", 300, LOOSE),
    ("efg28", "us", "2/8", "2nd Battalion, 8th Marines: E, F and G Companies, landed in amtracs on Red 3", "Maj. Henry P. Crowe", "infantry", 500, LOOSE),
    ("hq28", "us", "Crowe", "2nd Battalion, 8th Marines: Crowe's fourth wave, which waded in", "Maj. Henry P. Crowe", "infantry", 300, LOOSE),
    ("shoup", "us", "Shoup", "2nd Marines' command group (drawn as 30)", "Col. David M. Shoup", "infantry", 30, LOOSE),
    ("kyle", "us", "1/2", "1st Battalion, 2nd Marines, the regimental reserve", "Maj. Wood B. Kyle", "infantry", 500, LOOSE),
    ("lt38", "us", "3/8", "3rd Battalion, 8th Marines", "Maj. Robert H. Ruud", "infantry", 900, LOOSE),
    ("rixab", "us", "1/10", "1st Battalion, 10th Marines: two sections each of A and B Batteries, 75 mm pack howitzers", "Lt. Col. Presley M. Rixey", "artillery", 80, dict(guns=4)),
    ("rixc", "us", "1/10 C", "1st Battalion, 10th Marines: three sections of C Battery, 75 mm pack howitzers", "Lt. Col. Presley M. Rixey", "artillery", 60, dict(guns=3)),
    ("sh3", "us", "Shermans", "C Company, Medium Tanks: the Shermans for Red 3 ('Colorado')", "", "armor", 4, {}),
    ("sh1", "us", "Shermans", "C Company, Medium Tanks: the Shermans for Red 1 ('China Gal', 'Cecilia')", "", "armor", 6, {}),
    ("hays", "us", "1/8", "1st Battalion, 8th Marines, the division reserve", "Maj. Lawrence C. Hays Jr.", "infantry", 900, LOOSE),
    ("jones", "us", "1/6", "1st Battalion, 6th Marines", "Maj. William K. Jones", "infantry", 900, LOOSE),
    ("light", "us", "Light tanks", "B Company, 2nd Tank Battalion: a platoon of light tanks", "", "armor", 6, {}),
    ("mcleod", "us", "3/6", "3rd Battalion, 6th Marines", "Lt. Col. Kenneth F. McLeod", "infantry", 900, LOOSE),
    ("ringgold", "us", "Ringgold", "USS Ringgold (DD 500), destroyer, in the lagoon (station about here)", "", "ship", 1, dict(guns=5, length=115)),
    ("dashiell", "us", "Dashiell", "USS Dashiell (DD 659), destroyer, in the lagoon (station about here)", "", "ship", 1, dict(guns=5, length=115)),
    ("doyen", "us", "Doyen", "USS Doyen (APA 1), attack transport, receiving ship for the wounded (station about here)", "", "ship", 1, dict(length=125)),
    ("schroeder", "us", "Schroeder", "USS Schroeder, destroyer, in the lagoon on the night of 22 November (station about here)", "", "ship", 1, dict(guns=5, length=115)),
    ("sigsbee", "us", "Sigsbee", "USS Sigsbee (DD 502), destroyer, in the lagoon on the night of 22 November (station about here)", "", "ship", 1, dict(guns=5, length=115)),
    # Japanese: the 3rd Special Base Force and the 7th Sasebo Special Naval Landing Force, 2,619; the labour units, 2,217
    ("j_reent", "japan", "Re-entrant", "The strongpoints at the re-entrant, Red 1 and Red 2 (250 drawn)", "", "infantry", 250, {}),
    ("j_beak", "japan", "Beak", "The bird's beak and Red 1 (200 drawn)", "", "infantry", 200, {}),
    ("j_green", "japan", "Green", "Green Beach and the south-west 8-inch battery (300 drawn)", "", "infantry", 300, {}),
    ("j_red2", "japan", "Red 2", "Behind Red 2 and the airfield's taxiways (250 drawn)", "", "infantry", 250, {}),
    ("j_red3", "japan", "Red 3", "The Red 3 strongpoints, the steel pillbox, the coconut-log emplacement and the bombproof, and Shibasaki's blockhouse (330 drawn)", "RAdm. Keiji Shibasaki", "infantry", 330, {}),
    ("j_black1", "japan", "Black 1", "The south shore, Black 1 (350 drawn)", "", "infantry", 350, {}),
    ("j_black2", "japan", "Black 2", "The south shore, Black 2, with the turret emplacement (250 drawn)", "", "infantry", 250, {}),
    ("j_east", "japan", "East", "East of the airfield (150 drawn)", "", "infantry", 150, {}),
    ("j_tail", "japan", "Tail", "The tail and the south-east 8-inch battery (114 drawn)", "", "infantry", 114, {}),
    ("j_ca1", "japan", "Counterattack", "The first counterattacks on 1/6, 19:30 and 23:00 on 22 November (100 drawn)", "", "infantry", 100, {}),
    ("j_ca2", "japan", "Counterattack", "The attack on 1/6 at 4 AM on 23 November: 'a force of some 300'", "", "infantry", 325, {}),
    ("j_111", "japan", "111th Pioneers", "111th Pioneers, construction troops, mostly Korean labourers (1,247; about here)", "", "infantry", 1247, {}),
    ("j_4con", "japan", "4th Construction", "4th Fleet Construction Department detachment, labourers (970; about here)", "", "infantry", 970, {}),
]
BASE = {row[0]: row for row in OOB}
assert sum(r[6] for r in OOB if r[1] == "japan" and r[0] not in ("j_111", "j_4con")) == 2619, "the naval troops are not 2,619"
assert BASE["j_111"][6] + BASE["j_4con"][6] == 2217 and sum(r[6] for r in OOB if r[1] == "japan") == 4836, "the garrison is not 4,836"
JAPAN = {r[0] for r in OOB if r[1] == "japan"}
SHIPS = {r[0] for r in OOB if r[5] == "ship"}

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
def appear(id, t, p, h, state="line", **kw): keys(id, [K(t, p, h=h, state=state, **kw)])
def last(id): k = KEYS[id][-1]; return (k["x"], k["y"])
def heading(a, b): return round(math.degrees(math.atan2(b[0] - a[0], b[1] - a[1])) % 360)

# Where each unit stands at the start, or hidden until it lands [the note §2]
GARRISON = {'j_reent': inland(P['cove'], 60), 'j_beak': inland(P['beak'], 140), 'j_green': inland((P['sw'][0], P['sw'][1] + 220), 130),
            'j_red2': (P['r1r2'][0] + 230, P['r1r2'][1] - 190), 'j_red3': (P['coconut'][0], P['coconut'][1] - 40),
            'j_black1': inland(((P['sw'][0] + P['b1b2'][0]) / 2, P['b1b2'][1]), 60), 'j_black2': inland((P['b1b2'][0] + 400, P['b1b2'][1]), 60),
            'j_east': (P['rw_loop'][0] + 200, P['rw_loop'][1] - 40), 'j_tail': inland(P['se_guns'], 30),
            'j_111': (P['rw_loop'][0] + 380, P['rw_loop'][1] - 240), 'j_4con': inland((P['se_guns'][0] + 450, P['se_guns'][1] - 280), 40)}
FACING = {'j_reent': 0, 'j_beak': 20, 'j_green': 270, 'j_red2': 0, 'j_red3': 0, 'j_black1': 180, 'j_black2': 180, 'j_east': 300, 'j_tail': 200,
          'j_111': 300, 'j_4con': 300}
for id in BASE:
    if id in GARRISON: appear(id, START, GARRISON[id], FACING[id])
    else: appear(id, START, (0, 0), 0, state="hidden")
for id in KEYS:
    if carried(id, "state") != "hidden" and sec(KEYS[id][-1]["t"]) < sec(END): KEYS[id].append(K(END, last(id)))

# ---- assemble and check ----
TOP = {"infantry": 6, "artillery": 6, "armor": 30, "ship": 45}  # km/h, the fastest any leg may go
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
        if state == "hidden": continue
        p = (k["x"], k["y"])
        assert max(map(abs, p)) < HALF_EXTENT, (id, k["t"], p, "off the map")
        if id in SHIPS: assert not on_land(p) and not on_reef(p), (id, k["t"], p, "a ship aground or on the reef")
        else: assert on_land(p), (id, k["t"], p, "in the water")
    units.append(dict(id=id, side=side, name=name, short=short, commander=commander, type=type, strength=strength0, keys=ks, **extra))
for f in features:
    if "at" in f and f.get("type") is None: assert on_land(f["at"]), (f["name"], f["at"], "a label in the water")

# ---- chapters: (time, title, text, camera centre, metres across, playback speed, when) ----
CHAPTERS = [
    (D(20, "05:00"), "Off Betio", "Saturday 20 November 1943. The transports of Task Force 53 arrived off Tarawa Atoll shortly after midnight, and debarkation began at 3:20. Betio is less than three miles long and no broader than 800 yards, with no natural elevation higher than 10 feet. A fringing reef surrounds it.", [-200, -400], 5500, 60, "5:00 AM"),
]
events = [dict(t=t, title=a, text=b, at=list(at_), view=v, speed=s, **({"when": w} if w else {})) for t, a, b, at_, v, s, w in CHAPTERS]

OUTCOME = {"result": "American victory: Betio taken in 76 hours", "losses": [
    ["us", "The 2nd Marine Division in the Gilberts: 997 Marines and 30 sailors dead, 88 missing and presumed dead, 2,233 Marines and 59 sailors wounded, 3,407 in all (Alexander)."],
    ["japan", "4,690 dead of the 4,836 on Betio; 146 prisoners, all but 17 of them Korean labourers (Alexander)."]],
    "note": "Clock times are the task force's zone time, UTC+12."}
SOURCES = [
    "Joseph H. Alexander, <a href='https://www.gutenberg.org/ebooks/48836' target='_blank'><i>Across the Reef: The Marine Assault of Tarawa</i></a> (Marines in World War II Commemorative Series, History and Museums Division, HQMC, 1993), with its maps from the 2nd Marine Division Special Action Report: the plan, the landings and their times, each day's fighting, the casualties.",
    "Terrain: " + T["source"] + ", 30 m. A surface model of today's Betio: the port and the Nippon Causeway are cut away and the island is flattened to 1 to 3 m.",
]

battle = dict(
    id="tarawa", name="Tarawa", date="1943-11-20", dateText="20 to 23 November 1943", place="Betio, Tarawa Atoll, Gilbert Islands (Kiribati)",
    origin=dict(lat=LAT0, lon=LON0), extent=2 * HALF_EXTENT, start=START, end=END, sunrise="06:12", sunset="18:15", speed=60, lapse=1800, menPerDot=10,
    water=WATER, terrainExaggeration=2, contourInterval=5, trees=dict(density=0.0003, clear=TREES_CLEAR), fields=FIELDS,
    view=dict(x=0, y=-600, width=2 * HALF_EXTENT),
    sides=dict(us=dict(name="Americans (2nd Marine Division, Julian C. Smith; Task Force 53, Hill)", color="#3a5f9e", light="#7d9bd0", dark="#1d3561"),
               japan=dict(name="Japanese (Betio garrison, Shibasaki)", color="#b8322a", light="#de5d50", dark="#5c1712")),
    features=features, units=units, events=events, outcome=OUTCOME, sources=SOURCES,
)
json.dump(battle, open(HERE + "battle.json", "w"), indent=1, ensure_ascii=False)
print(len(units), "units,", len(events), "chapters,", len(features), "features,", len(COAST), "coast points,", len(REEF), "reef corners")
