# Builds battles/tarawa/battle.json and the 1943 island in terrain.json. Run from the repo root:
# python3 battles/tarawa/make.py
# Local metres from 1.3608N 172.9362E (x east, y north). The 6.4 km square holds all of Betio, the reef round it and 3.4 km
# of the lagoon to the north, where the amtracs ran in. The line of departure, the transports and Bairiki are off the map.
# Every place is kept in latitude and longitude and converted once; anchors are the research note's (issue #103), and every
# place it gives at 200 m or worse is labelled "about here". Clock times are the task force's zone time, UTC+12, the clock
# of Alexander's Across the Reef and of the official histories (Stockman; Shaw, Nalty and Turnbladh; Crowl and Love).
import json, math, re, datetime as dt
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
START, END = D(20, "05:00"), D(23, "14:00")

# ---- terrain: the island of 1943 ----
# The surface model is today's Betio: its town and palms stand 4 to 10 m up, a port juts 300 to 700 m into the lagoon from
# the middle of the north shore, and the Nippon Causeway (1985) runs south-east from the tail to Bairiki. As the note draws
# it: the port is cut back to the natural shore, the tail is cut where the 1943 maps end it (x 1550 ± 250, about 500 m short
# of where today's palms end), the causeway and every speck not joined to the island go to sea, and the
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
# The tail's end in 1943: the three maps' tip by their scale bars and Stockman's map of 3/6's attack [the note §1.4, CALC,
# ±250 m]. The land is cut square across the tail's axis there; the tail runs east-south-east [DEM].
TIP, TAIL_AXIS = M(1.34712, 172.95013), (0.836, -0.549)
def before_tip(x, y): return (x - TIP[0]) * TAIL_AXIS[0] + (y - TIP[1]) * TAIL_AXIS[1] < 0
land = []
for i, v in enumerate(DSM):
    x, y = centre(i); top = shore_y(x, PORT_SHORE)
    land.append(v > 0.5 and not (top is not None and y > top) and before_tip(x, y))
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
    'tail_end': (1.34712, 172.95013),
}
P = {k: M(*v) for k, v in PLACES.items()}

# ---- the reef: from the waterline out to its edge, a ring round the island ----
# The edge lies at a distance from the shore that varies round it [the note §1.3]: 457 m (500 yards) off Red 2 and the
# pier, 650 m off Red 1's cove, 600 m off Red 3, 900 m off Green Beach, 650 m off the south shore (about 600 yards in
# Central Pacific Drive, inside the error), 450 m round the tail.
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
def on_reef(p): return in_poly(REEF, p) or seaward(p) < 25  # the reef flat, or the water's edge
PIER_EDGE = max(y for x, y in REEF_EDGE if abs(x - M(*PLACES['pier_end'])[0]) < 40)
assert abs(PIER_EDGE - M(*PLACES['pier_end'])[1]) < 60, (PIER_EDGE, "the reef's edge is not at the pier's end")

# ---- features ----
features = []
def off(p, dx, dy): return (p[0] + dx, p[1] + dy)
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
    label("RED 1", inland(off(P['beak'], 230, -170), 70)), label("RED 2", inland(((P['r1r2'][0] + P['pier_root'][0]) / 2, P['r1r2'][1]), 80)),
    label("RED 3", inland(((P['pier_root'][0] + P['r3_end'][0]) / 2, P['r3_end'][1] + 100), 90)),
    label("GREEN BEACH", inland((P['sw'][0], (P['sw'][1] + P['beak'][1]) / 2), 130), rot=-80),
    label("BLACK 1", inland(((P['sw'][0] + P['b1b2'][0]) / 2, P['b1b2'][1]), 70)), label("BLACK 2", inland((P['b1b2'][0] + 650, P['b1b2'][1]), 70)),
    label("the re-entrant", inland(P['cove'], 150), dx=-70), label("airfield", ((P['rw_west'][0] + P['rw_loop'][0]) / 2 - 200, (P['rw_west'][1] + P['rw_loop'][1]) / 2 - 75)),
    label("long pier", inland(P['pier_root'], 35), dx=-95), label("Burns-Philp wharf", inland(P['bp_wharf'], 70), dx=130),
    label("Shibasaki's blockhouse (about here)", P['blockhouse'], dx=60, dy=-55),
    label("the tip, 1943 (about here)", inland(P['tail_end'], 30), dx=-20, dy=10),
    label("8-inch guns", P['sw_guns'], dx=130, dy=75), label("8-inch guns", P['se_guns'], dx=-90, dy=80),
]
FIELDS = [RUNWAY]  # the runway, bare coral, kept free of palms
TREES_CLEAR = [[list(p) for p in [TAXI_W, APEX, TAXI_E]]]

# ---- order of battle: (id, side, short, name, commander, type, strength, extra) ----
# American strengths are the note's: a landing team about 900, its assault companies in the amtracs 500, its boated fourth
# wave 300 [INF]. The Japanese are nine sector garrisons of the 2,619 naval troops and the two labour units, 2,217, all
# placed by inference round the record's totals [the note §2.2].
LOOSE = dict(loose=True)  # the scout-snipers and Shoup's party; a landing team stands in line, two ranks
OOB = [
    ("hawkins", "us", "Hawkins", "Scout-Sniper Platoon, 2nd Marines, with a squad of engineers (drawn as 40)", "1st Lt. William D. Hawkins", "infantry", 40, LOOSE),
    ("ik32", "us", "LT 3/2", "3rd Battalion, 2nd Marines: I and K Companies, landed in amtracs on Red 1", "Maj. John F. Schoettel", "infantry", 500, {}),
    ("ryan", "us", "Ryan", "L Company, 3/2, and the strays who joined it: 'Ryan's Orphans'", "Maj. Michael P. Ryan", "infantry", 200, {}),
    ("hq32", "us", "Schoettel", "3rd Battalion, 2nd Marines: headquarters and fourth wave, afloat till sunset", "Maj. John F. Schoettel", "infantry", 250, {}),
    ("efg22", "us", "LT 2/2", "2nd Battalion, 2nd Marines: E, F and G Companies, landed in amtracs on Red 2", "Lt. Col. Herbert R. Amey Jr. (killed); Lt. Col. Walter Jordan", "infantry", 400, {}),
    ("hq22", "us", "Jordan", "2nd Battalion, 2nd Marines: headquarters and fourth wave, which waded in", "Lt. Col. Walter Jordan", "infantry", 300, {}),
    ("efg28", "us", "LT 2/8", "2nd Battalion, 8th Marines: E, F and G Companies, landed in amtracs on Red 3", "Maj. Henry P. Crowe", "infantry", 500, {}),
    ("hq28", "us", "Crowe", "2nd Battalion, 8th Marines: Crowe's fourth wave, which waded in", "Maj. Henry P. Crowe", "infantry", 300, {}),
    ("shoup", "us", "Shoup", "2nd Marines' command group (drawn as 30)", "Col. David M. Shoup", "infantry", 30, LOOSE),
    ("kyle", "us", "LT 1/2", "1st Battalion, 2nd Marines, the regimental reserve", "Maj. Wood B. Kyle", "infantry", 500, {}),
    ("lt38", "us", "LT 3/8", "3rd Battalion, 8th Marines: Ruud's first wave, and from dusk the whole landing team", "Maj. Robert H. Ruud", "infantry", 330, {}),
    ("lt38b", "us", "LT 3/8", "3rd Battalion, 8th Marines: the rest of the landing team, held off the pier until 15:00", "Maj. Robert H. Ruud", "infantry", 570, {}),
    ("rixab", "us", "1/10", "1st Battalion, 10th Marines: one section each of A and B Batteries, 75 mm pack howitzers", "Lt. Col. Presley M. Rixey", "artillery", 40, dict(guns=2)),
    ("rixc", "us", "1/10 C", "1st Battalion, 10th Marines: three sections of C Battery, 75 mm pack howitzers", "Lt. Col. Presley M. Rixey", "artillery", 60, dict(guns=3)),
    ("sh3", "us", "Shermans", "C Company, Medium Tanks: the Shermans for Red 3 ('Colorado')", "", "armor", 4, {}),
    ("sh1", "us", "Shermans", "C Company, Medium Tanks: the Shermans for Red 1 ('China Gal', 'Cecilia')", "", "armor", 6, {}),
    ("hays", "us", "LT 1/8", "1st Battalion, 8th Marines, the division reserve", "Maj. Lawrence C. Hays Jr.", "infantry", 900, {}),
    ("jones", "us", "LT 1/6", "1st Battalion, 6th Marines", "Maj. William K. Jones", "infantry", 900, {}),
    ("light", "us", "Light tanks", "B Company, 2nd Tank Battalion: a platoon of light tanks", "", "armor", 6, {}),
    ("mcleod", "us", "LT 3/6", "3rd Battalion, 6th Marines", "Lt. Col. Kenneth F. McLeod", "infantry", 900, {}),
    ("ringgold", "us", "Ringgold", "USS Ringgold (DD 500), destroyer, in the lagoon (station about here)", "", "ship", 1, dict(guns=5, length=115)),
    ("dashiell", "us", "Dashiell", "USS Dashiell (DD 659), destroyer, in the lagoon (station about here)", "", "ship", 1, dict(guns=5, length=115)),
    ("doyen", "us", "Doyen", "USS Doyen (APA 1), attack transport, receiving ship for the wounded (station about here)", "", "ship", 1, dict(length=125)),
    ("schroeder", "us", "Schroeder", "USS Schroeder, destroyer, in the lagoon on the night of 22 November (station about here)", "", "ship", 1, dict(guns=5, length=115)),
    ("sigsbee", "us", "Sigsbee", "USS Sigsbee (DD 502), destroyer, in the lagoon on the night of 22 November (station about here)", "", "ship", 1, dict(guns=5, length=115)),
    # Japanese: the 3rd Special Base Force and the 7th Sasebo Special Naval Landing Force, 2,619; the labour units, 2,217
    ("j_reent", "japan", "Re-entrant", "The strongpoints at the re-entrant, Red 1 and Red 2 (250 drawn)", "", "infantry", 250, {}),
    ("j_beak", "japan", "Bird's beak", "The bird's beak and Red 1 (200 drawn)", "", "infantry", 200, {}),
    ("j_green", "japan", "SW corner", "Green Beach and the south-west 8-inch battery (300 drawn)", "", "infantry", 300, {}),
    ("j_red2", "japan", "Taxiways", "Behind Red 2 and the airfield's taxiways (250 drawn)", "", "infantry", 250, {}),
    ("j_red3", "japan", "Red 3 bunkers", "The Red 3 strongpoints, the steel pillbox, the coconut-log emplacement and the bombproof, and Shibasaki's blockhouse (330 drawn)", "RAdm. Keiji Shibasaki", "infantry", 330, {}),
    ("j_black1", "japan", "South shore", "The south shore, Black 1 (350 drawn)", "", "infantry", 350, {}),
    ("j_black2", "japan", "Turret", "The south shore, Black 2, with the turret emplacement (250 drawn)", "", "infantry", 250, {}),
    ("j_east", "japan", "East end", "East of the airfield (150 drawn)", "", "infantry", 150, {}),
    ("j_tail", "japan", "Tail", "The tail and the south-east 8-inch battery (114 drawn)", "", "infantry", 114, {}),
    ("j_ca1", "japan", "Counterattack", "The first counterattacks on 1/6, 19:30 and 23:00 on 22 November (100 drawn)", "", "infantry", 100, {}),
    ("j_ca2", "japan", "Counterattack", "The attack on 1/6 at 4 AM on 23 November: 'a force of some 300'", "", "infantry", 325, {}),
    ("j_111", "japan", "111th Pioneers", "111th Pioneers, construction troops, mostly Korean labourers (1,247; about here)", "", "infantry", 1247, dict(ranks=6)),
    ("j_4con", "japan", "4th Construction", "4th Fleet Construction Department detachment, labourers (970; about here)", "", "infantry", 970, dict(ranks=8)),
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
            'j_111': (P['rw_loop'][0] + 380, P['rw_loop'][1] - 240), 'j_4con': inland(off(P['tail_end'], -230, 140), 30)}
FACING = {'j_reent': 0, 'j_beak': 20, 'j_green': 270, 'j_red2': 0, 'j_red3': 0, 'j_black1': 180, 'j_black2': 180, 'j_east': 300, 'j_tail': 200,
          'j_111': 300, 'j_4con': 300}
for id in BASE:
    if id in GARRISON: appear(id, START, GARRISON[id], FACING[id])
    else: appear(id, START, (0, 0), 0, state="hidden")

def hold_until(id, t0):  # stand until the minute before t0, then turn and go
    if sec(t0) - sec(KEYS[id][-1]["t"]) > 120: keys(id, [K(plus(t0, -1), last(id))])
def at(id, t, **kw): hold_until(id, t); keys(id, [K(t, last(id), **kw)])  # a change in place
def dense(pts, step=400):  # no straight leg longer than `step`
    out = [pts[0]]
    for a, b in zip(pts, pts[1:]):
        n = max(1, math.ceil(math.dist(a, b) / step))
        out += [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(1, n + 1)]
    return [p for i, p in enumerate(out) if i == 0 or math.dist(p, out[i - 1]) > 5]
def go(id, t0, t1, pts, h=None, state="line", moving="column"):  # from where it stands along pts, arriving at t1
    hold_until(id, t0)
    raw = [last(id)] + list(pts); n = math.ceil((sec(t1) - sec(t0)) / 7200)  # no leg over two hours
    pts = dense(raw, min(400, max(5.5, sum(math.dist(a, b) for a, b in zip(raw, raw[1:])) / n))); d = [0]
    for a, b in zip(pts, pts[1:]): d.append(d[-1] + math.dist(a, b))
    ks = [K(fmt(sec(t0) + (sec(t1) - sec(t0)) * d[i] / d[-1]), p, h=heading(p, pts[i + 1]) if i + 1 < len(pts) else heading(pts[i - 1], p)) for i, p in enumerate(pts)]
    ks[0]["state"] = moving; ks[-1]["state"] = state
    if h is not None: ks[-1]["h"] = h
    keys(id, ks)
def fire(id, t0, t1, state="line"): at(id, t0, state="firing"); at(id, t1, state=state)
LOSS = {}  # id: [(t0, t1, men)], losses falling evenly over each span; a negative figure is men joining
def lose(id, t0, t1, n): LOSS.setdefault(id, []).append((t0, t1, n))
def hull(c, h, L, W):  # a craft's outline, bow toward compass heading h
    s, co = math.sin(math.radians(h)), math.cos(math.radians(h))
    return [[round(c[0] + a * s + b * co, 1), round(c[1] + a * co - b * s, 1)] for a, b in [(-L / 2, -W / 2), (L / 2 - L / 6, -W / 2), (L / 2, 0), (L / 2 - L / 6, W / 2), (-L / 2, W / 2)]]

# ---- the landings [the note §6.1] ----
# A unit fires only while a fight the sources record goes on, so the time-lapse can hurry the hours between.
# One landing a wave on a beach. The amtracs run in at 2.5 knots, between their speed over the lagoon (3.1 to 3.9 knots
# from the line at 08:24 to the beaches at 09:10 to 09:22) and their crawl over the reef [INF]. The three amtrac waves are
# split a third to each beach, 29 amtracs a beach [INF]. Boats stop at the reef's edge, where the men get out and wade.
BP_ROOT = COAST[nearest(P['bp_wharf'])]  # the Burns-Philp wharf on the natural shore, ±150 m [the note]
BEACH = {'red1': band(P['r1r2'], P['beak']), 'red2': band(P['pier_root'], P['r1r2']), 'red3': band(P['r3_end'], P['pier_root']),
         'red3w': band(BP_ROOT, P['pier_root']), 'red2e': band(P['pier_root'], off(P['pier_root'], -260, -40)),
         'beak': band(off(P['beak'], 120, -40), off(P['beak'], -225, -200)), 'green': band(off(P['sw'], 0, 540), off(P['sw'], 0, 260)),
         'pier': [[P['pier_end'][0] - 40, P['pier_end'][1] - 30], [P['pier_end'][0] + 40, P['pier_end'][1] - 30], [P['pier_end'][0] + 40, P['pier_end'][1] + 25], [P['pier_end'][0] - 40, P['pier_end'][1] + 25]]}
def landing(name, kind, beach, craft, t0, t1, units, h=180, **kw):
    features.append(dict(type="landing", kind=kind, name=name, beach=BEACH[beach], h=h, craft=craft, units=units, **({"knots": 2.5} if kind == "lvt" else {}), **kw, **{"from": t0, "until": t1}))
def ashore(id, t, p, h=180, state="line", men=None):  # the key where a landed unit has formed
    keys(id, [K(t, p, h=h, state=state, **({"strength": men} if men is not None else {}))])
def edge_north(x, inside=25): return (x, max(q[1] for q in REEF_EDGE if abs(q[0] - x) < 40) - inside)  # just inside the reef's edge, north of x
def edge_west(y, inside=25): return (min(q[0] for q in REEF_EDGE if abs(q[1] - y) < 40) + inside, y)
WET = {"hawkins", "shoup", "rixc", "sh1", "sh3", "light"}  # may stand on the reef flat and the pier: the tanks crossing it from their LCMs, and the pier

# Hawkins's platoon from two boats at the pier's end, just before H-Hour [ATR]
landing("Scout-snipers at the pier", "boat", "pier", 2, D(20, "08:58"), D(20, "09:00"), ["hawkins"])
ashore("hawkins", D(20, "09:01"), off(P['pier_end'], 0, -15), state="firing")
go("hawkins", D(20, "09:02"), D(20, "09:30"), [off(P['pier_root'], 0, 60)], state="firing", moving="skirmish")
go("hawkins", D(20, "09:31"), D(20, "09:40"), [inland(off(P['pier_root'], -40, 0), 40)], h=180)
# 20 November: the amtracs, Red 1 at 09:10, Red 3 at 09:17, Red 2 at 09:22 [ATR]
landing("Amtracs, Red 1", "lvt", "red1", 29, D(20, "09:10"), D(20, "09:15"), ["ik32"])
landing("Amtracs, Red 3", "lvt", "red3w", 29, D(20, "09:17"), D(20, "09:22"), ["efg28"])
landing("Amtracs, Red 2", "lvt", "red2", 29, D(20, "09:22"), D(20, "09:27"), ["efg22"])
RED1_IN, RED2_IN, RED3_IN = inland(off(P['cove'], -190, 80), 35), inland(off(P['r1r2'], 230, 0), 30), inland(off(P['pier_root'], 170, 0), 30)
ashore("ik32", D(20, "09:17"), RED1_IN, h=200, state="firing", men=470)
ashore("efg28", D(20, "09:24"), RED3_IN, h=180, state="firing", men=475)  # "only 25 casualties in the first three LVT waves"
ashore("efg22", D(20, "09:29"), RED2_IN, h=180, state="firing", men=340)
# the fourth waves, in boats, hung on the reef [ATR]. Their minutes are drawn, not recorded [INF]: Crowe's boats ground as
# his amtracs land, so his fourth wave is ashore four minutes behind the last of them; the other two ground as the line
# "On the reef" begins at 09:45. L Company's ground a minute sooner, the latest that lets its men wade in by 09:58.
landing("Crowe's boats, Red 3", "boat", "red3w", 8, D(20, "09:15"), D(20, "09:17"), ["hq28"])
landing("2/2's boats, Red 2", "boat", "red2", 8, D(20, "09:45"), D(20, "09:50"), ["hq22"])
landing("L Company's boats, the beak", "boat", "beak", 6, D(20, "09:43"), D(20, "09:44"), ["ryan"])
ashore("hq28", D(20, "09:26"), inland(off(P['pier_root'], 100, 0), 25), h=180, men=290)
ashore("hq22", D(20, "10:00"), inland(off(P['r1r2'], 330, 0), 25), h=180, state="firing", men=220)
RYAN0 = inland(off(P['beak'], -170, -150), 60)
ashore("ryan", D(20, "09:58"), RYAN0, h=160, state="firing", men=130)  # 35 percent casualties [ATR]
lose("ryan", D(20, "10:00"), D(20, "11:00"), -150)  # two rifle and two machine-gun platoons of 2/2 join [ATR; 150 INF]
# E Company 2/8 across the barricade and the near taxiway: "modest penetration to the airfield" by 09:45 [ATR]
go("efg28", D(20, "09:30"), D(20, "09:45"), [off(RED3_IN, 30, -120)], h=180, state="firing", moving="line")
lose("ik32", D(20, "09:20"), D(20, "11:15"), 220)  # half lost in the first two hours [ATR]
lose("efg22", D(20, "09:30"), D(20, "11:00"), 110); lose("efg22", D(20, "11:00"), D(20, "18:00"), 70)
lose("hq22", D(20, "10:00"), D(20, "18:00"), 70); lose("efg28", D(20, "09:45"), D(20, "18:00"), 95); lose("hq28", D(20, "09:26"), D(20, "18:00"), 40)
for id in ("ik32", "efg28", "efg22", "hq22", "ryan"): at(id, D(20, "10:45"), state="line")
# Shoup: from his boat to an amtrac, disabled; waist-deep at the pier; ashore at noon, his CP 50 yards in [ATR]
appear("shoup", D(20, "10:20"), off(P['pier_end'], 8, -30), 180, state="column")
go("shoup", D(20, "10:21"), D(20, "11:50"), [off(P['pier_root'], 8, 40)], h=180, state="line", moving="column")
CP = inland(off(P['pier_root'], 30, 0), 28)  # "about 30 yards inland on RED 2" [STK p. 36]
go("shoup", D(20, "11:51"), D(20, "12:00"), [CP], h=180)
# the Shermans unload at the reef's edge: four for Red 3, six for Red 1 [ATR]
appear("sh3", D(20, "10:40"), edge_north(P['pier_end'][0] + 110), 180, state="column")
go("sh3", D(20, "10:41"), D(20, "11:20"), [off(RED3_IN, 20, 60)], h=180, state="line")
go("sh3", D(20, "11:21"), D(20, "11:25:30"), [off(RED3_IN, 40, -150)], h=180, state="firing")
lose("sh3", D(20, "11:25:30"), D(20, "12:30"), 3)  # lost piecemeal; 'Colorado' left [ATR]
at("sh3", D(20, "12:31"), state="line")
appear("sh1", D(20, "10:40"), edge_north(P['cove'][0] - 40), 180, state="column")
go("sh1", D(20, "10:41"), D(20, "12:10"), [off(P['cove'], -40, 80)], h=180, state="line")
go("sh1", D(20, "12:11"), D(20, "12:45"), [off(P['beak'], 120, 160), off(P['beak'], -150, 130), off(P['beak'], -300, -60), inland(off(P['beak'], -230, -180), 40)], h=150, state="line")
lose("sh1", D(20, "12:16"), D(20, "12:45"), 4)  # four founder in shell holes in the detour [ATR]
# Kyle's A and B Companies of 1/2, in what amtracs Shoup could find, "hit while landing at about 1130"; five carry about
# 100 men west to Ryan (113 in Central Pacific Drive). Kyle has about 300 men at dawn on 21 November [STK pp. 18, 30; CPD p. 64]
landing("1/2's amtracs, Red 2", "lvt", "red2", 12, D(20, "11:20"), D(20, "11:35"), ["kyle"])
KYLE0 = inland(off(P['pier_root'], -110, 0), 30)
ashore("kyle", D(20, "11:40"), KYLE0, h=180, state="firing", men=430)
go("kyle", D(20, "11:45"), D(20, "12:20"), [off(KYLE0, 0, -90)], h=180, state="line", moving="line")
lose("kyle", D(20, "13:00"), D(20, "18:00"), 130)
lose("ryan", D(20, "11:40"), D(20, "11:55"), -113)
# Ruud's 3/8: the boats leave the line of departure at 12:00 [CL p. 141]; only about 100 of the first wave, some 30 percent,
# get ashore [CPD p. 62]. The rest gather off the pier's end, are ordered in about 15:00, and are all ashore by 17:30
# [CPD p. 62]; Ruud leads the remnants ashore [ATR]. The first wave about 330 [CALC]; the rest's wading losses [INF].
landing("3/8's first wave, Red 3", "boat", "red3w", 8, D(20, "12:10"), D(20, "12:25"), ["lt38"])
LT38 = inland(off(P['pier_root'], 60, 0), 30)
ashore("lt38", D(20, "12:40"), LT38, h=180, state="line", men=100)
landing("The rest of 3/8, Red 3", "boat", "red3w", 16, D(20, "15:00"), D(20, "17:15"), ["lt38b"])
ashore("lt38b", D(20, "17:30"), off(LT38, 70, -20), h=180, state="line", men=500)
go("lt38", D(20, "17:50"), D(20, "18:20"), [off(LT38, 40, -150)], h=150, state="line")
go("lt38b", D(20, "17:50"), D(20, "18:20"), [off(LT38, 50, -140)], h=150, state="line")
lose("lt38", D(20, "18:20"), D(20, "18:25"), -500); at("lt38b", D(20, "18:26"), state="hidden")  # one landing team from here
# Jordan's attack to the airstrip [ATR], about 13:00 to 14:00 [INF]
go("hq22", D(20, "13:00"), D(20, "13:40"), [off(last("hq22"), 20, -170)], h=180, state="line", moving="line")
go("efg22", D(20, "13:00"), D(20, "13:40"), [off(last("efg22"), -60, -150)], h=180, state="line", moving="line")
# Ryan, with two tanks, 500 yards beyond Red 1 by 14:15, then back to a perimeter he can hold [ATR]
lose("sh1", D(20, "13:00"), D(20, "13:30"), 1)  # the Japanese light tank's last round [ATR]
RYAN_FAR = inland(off(P['sw'], 0, 220), 140)
go("ryan", D(20, "13:15"), D(20, "14:15"), [RYAN_FAR], h=180, state="firing", moving="line")
go("sh1", D(20, "13:15"), D(20, "14:15"), [off(RYAN_FAR, 60, 40)], h=180, state="firing")
at("ryan", D(20, "14:45"), state="line"); at("sh1", D(20, "14:45"), state="line")
go("ryan", D(20, "15:40"), D(20, "16:25"), [inland(off(P['beak'], -230, -230), 110)], h=150, state="line", moving="retreat")
go("sh1", D(20, "15:40"), D(20, "16:25"), [inland(off(P['beak'], -230, -300), 120)], h=150, state="line")
# 1/10's pack howitzers: one section each of A and B Batteries in amtracs, "ordered in at dusk"; C Battery's three sections
# by boat to the pier's end, the men carrying the guns along it. "None of the guns reached the beach until after dark": five
# guns ashore by the close of the day [STK p. 28; CPD p. 65]. The minutes are inferred.
landing("1/10's amtracs, Red 2", "lvt", "red2e", 2, D(20, "18:20"), D(20, "18:35"), ["rixab"])
ashore("rixab", D(20, "18:40"), inland(off(P['pier_root'], -70, 0), 30), h=260)
landing("C Battery's boats, the pier", "boat", "pier", 3, D(20, "18:05"), D(20, "18:15"), ["rixc"])
ashore("rixc", D(20, "18:18"), off(P['pier_end'], -5, -20), h=180, state="column")
go("rixc", D(20, "18:20"), D(20, "18:52"), [off(P['pier_root'], -5, 30)], h=180, state="column")
go("rixc", D(20, "18:53"), D(20, "19:00"), [inland(P['pier_root'], 20), inland(off(P['pier_root'], -150, 0), 30)], h=260)
# Schoettel lands around sunset [ATR]
landing("Schoettel's boats, Red 2", "boat", "red2", 4, D(20, "17:50"), D(20, "18:00"), ["hq32"])
ashore("hq32", D(20, "18:20"), inland(off(P['r1r2'], 120, 0), 30), h=230)

# ---- 21 November ----
# Hays's 1/8 lands on Red 2 at 06:15, its boats on the reef; half his team reaches Shoup by 08:00 [ATR]
landing("1/8's boats, Red 2", "boat", "red2", 24, D(21, "06:10"), D(21, "06:25"), ["hays"])
HAYS0 = inland(off(P['r1r2'], 180, 0), 30)
ashore("hays", D(21, "07:12"), HAYS0, h=270, state="firing", men=560)
fire("rixab", D(21, "06:15"), D(21, "08:00"))
go("hawkins", D(21, "06:15"), D(21, "07:00"), [inland(off(P['r1r2'], 120, 0), 35)], h=270, state="firing", moving="charge")
lose("hawkins", D(21, "06:30"), D(21, "07:00"), 10)
at("hawkins", D(21, "07:30"), state="line")
go("hays", D(21, "08:00"), D(21, "09:00"), [off(HAYS0, -90, -20)], h=270, state="firing", moving="line")
at("hays", D(21, "09:30"), state="line")
lose("hays", D(21, "08:00"), D(21, "18:00"), 30)
# Schoettel works west round the re-entrant to his companies [ATR; route INF]
go("hq32", D(21, "12:00"), D(21, "14:00"), [off(last("hq32"), 0, -230), off(P['cove'], -60, -230), off(RED1_IN, 40, -90)], h=120, state="line")
# Ryan seizes Green Beach from 11:10 [STK p. 33] (11:00 in CPD, 11:20 in ATR), after the destroyers fire on the south-west
SW_IN = inland(off(P['sw'], 30, 30), 90)
lose("sh1", D(21, "05:00"), D(21, "05:30"), -1)  # 'Cecilia' repaired in the night [ATR]
go("ryan", D(21, "11:10"), D(21, "12:10"), [off(RYAN_FAR, 0, -40), SW_IN], h=180, state="line", moving="charge")
go("sh1", D(21, "11:10"), D(21, "12:10"), [off(SW_IN, 60, 40)], h=180, state="firing")
at("sh1", D(21, "12:30"), state="line")
# Kyle and Jordan across the airstrip to the south shore in the early afternoon [STK p. 41], drawn by 13:00
SOUTH = inland(off(P['contact'], 0, 0), 60)
go("kyle", D(21, "12:45"), D(21, "13:15"), [off(SOUTH, 40, 0)], h=180, state="firing", moving="line")
go("hq22", D(21, "12:45"), D(21, "13:15"), [off(SOUTH, -70, 60)], h=180, state="line")
go("efg22", D(21, "12:45"), D(21, "13:15"), [off(SOUTH, 120, 70)], h=180, state="line")
# the 8th Marines on the three big bunkers on their left in the afternoon [ATR; minutes INF]
fire("efg28", D(21, "13:28"), D(21, "15:00"))
at("kyle", D(21, "13:30"), state="line")
lose("kyle", D(21, "11:45"), D(21, "15:00"), 80); lose("efg22", D(21, "06:00"), D(21, "13:00"), 110)  # "Only 50 men could be accounted for" [ATR]
lose("ik32", D(21, "06:00"), D(21, "18:00"), 20); lose("lt38", D(21, "06:00"), D(21, "18:00"), 60); lose("efg28", D(21, "06:00"), D(21, "18:00"), 40)
# Jones's 1/6 by rubber boat to the north part of Green Beach, ashore at 18:40 [STK p. 40; CL p. 150] ("by 1835" in CPD
# p. 77); the light tanks' 3rd Platoon got ashore at 18:30 [STK p. 40]
landing("1/6's boats and rafts, Green Beach", "boat", "green", 20, D(21, "17:50"), D(21, "18:20"), ["jones"], h=90)
JONES0 = inland(off(P['sw'], 0, 400), 70)
ashore("jones", D(21, "18:40"), JONES0, h=90)
go("jones", D(21, "18:45"), D(21, "19:25"), [inland(off(P['sw'], 140, 60), 110)], h=90, state="line")
appear("light", D(21, "17:50"), edge_west(P['sw'][1] + 380), 90, state="column")
go("light", D(21, "17:51"), D(21, "18:30"), [inland(off(P['sw'], 0, 380), 50)], h=90, state="line")

# ---- 22 November ----
go("hays", D(22, "07:00"), D(22, "07:49"), [off(last("hays"), -60, -180)], h=300, state="firing", moving="line")
at("hays", D(22, "09:30"), state="line")
lose("hays", D(22, "07:00"), D(22, "18:00"), 50)
# 1/6 along the south shore from 08:00, a platoon's front, with Ryan's two Shermans; 1/2 met at 11:00 [ATR]
go("jones", D(22, "08:00"), D(22, "11:00"), [off(SOUTH, -150, 30)], h=90, state="line", moving="charge")
go("sh1", D(22, "08:00"), D(22, "11:00"), [off(SOUTH, -100, 90)], h=90, state="line")
lose("jones", D(22, "08:00"), D(22, "11:00"), 40)
# the 8th Marines: the coconut-log emplacement and the steel pillbox at 09:30, then the bombproof [ATR]
go("efg28", D(22, "08:30"), D(22, "09:30"), [off(P['coconut'], -40, -10)], h=90, state="firing", moving="charge")
go("sh3", D(22, "08:30"), D(22, "09:30"), [off(P['pillbox'], -50, 0)], h=90, state="firing")
go("lt38", D(22, "09:55"), D(22, "10:15"), [off(P['bombproof'], -70, -20)], h=90, state="firing", moving="charge")
for id in ("efg28", "sh3", "lt38"): at(id, D(22, "11:30"), state="line")
lose("efg28", D(22, "08:30"), D(22, "12:00"), 60); lose("lt38", D(22, "09:30"), D(22, "12:00"), 70)
# 3/6 streams ashore on Green Beach, established by 11:00 [ATR]
landing("3/6's boats, Green Beach", "boat", "green", 24, D(22, "08:30"), D(22, "10:00"), ["mcleod"], h=90)
ashore("mcleod", D(22, "11:00"), inland(off(P['sw'], 0, 340), 120), h=90)
go("light", D(22, "11:00"), D(22, "11:30"), [inland(off(P['sw'], 0, 300), 170)], h=90, state="line")
# 13:30: 1/6 through Kyle's lines along the south shore, the 8th Marines along the north; night lines [ATR]
LINE_D2 = inland(P['line_d2'], 90)
go("jones", D(22, "13:30"), D(22, "16:30"), [off(LINE_D2, -350, 0), LINE_D2], h=90, state="line", moving="line")
go("sh1", D(22, "13:30"), D(22, "15:00"), [((last("sh1")[0] + off(LINE_D2, -90, 60)[0]) / 2, (last("sh1")[1] + off(LINE_D2, -90, 60)[1]) / 2)], h=90, state="firing")  # the turret emplacement [ATR]
go("sh1", D(22, "15:10"), D(22, "16:30"), [off(LINE_D2, -90, 60)], h=90, state="line")
lose("jones", D(22, "13:30"), D(22, "16:30"), 60)
go("efg28", D(22, "13:30"), D(22, "15:55"), [inland(off(P['r3_end'], 0, 0), 60)], h=110, state="line", moving="line")
go("sh3", D(22, "13:30"), D(22, "16:00"), [inland(off(P['r3_end'], -110, 0), 120)], h=110, state="line")
go("lt38", D(22, "13:30"), D(22, "16:00"), [inland(off(P['r3_end'], -200, 0), 170)], h=110, state="line", moving="line")
go("hq28", D(22, "13:30"), D(22, "16:00"), [inland(off(P['r3_end'], -330, 0), 90)], h=110, state="line")
lose("efg28", D(22, "13:30"), D(22, "16:00"), 50); lose("lt38", D(22, "13:30"), D(22, "16:00"), 50)
go("mcleod", D(22, "14:00"), D(22, "16:30"), [off(SOUTH, 80, 60), off(LINE_D2, -500, 40)], h=90, state="line")
# the night's counterattacks on 1/6's A and B Companies: 19:30, 23:00, 03:00, and 04:00 with some 300 [ATR]
fire("rixab", D(22, "19:30"), D(23, "05:00")); fire("rixc", D(22, "19:30"), D(23, "05:00"))
at("jones", D(22, "19:30"), state="firing"); at("jones", D(22, "21:30"), state="line"); at("jones", D(22, "23:00"), state="firing")
at("jones", D(22, "23:45"), state="line"); at("jones", D(23, "03:00"), state="firing"); at("jones", D(23, "05:00"), state="line")
lose("jones", D(23, "04:00"), D(23, "05:00"), 140)  # "40 dead and 100 wounded" [ATR]
CA_FROM, CA_TO = off(LINE_D2, 330, 20), off(LINE_D2, 40, 10)
appear("j_ca1", D(22, "19:20"), CA_FROM, 270, state="column")
go("j_ca1", D(22, "19:21"), D(22, "19:30"), [CA_TO], h=270, state="charge", moving="charge")
lose("j_ca1", D(22, "19:30"), D(22, "21:30"), 50)
go("j_ca1", D(22, "21:30"), D(22, "21:50"), [CA_FROM], h=90, state="line", moving="retreat")
go("j_ca1", D(22, "22:50"), D(22, "23:00"), [off(CA_TO, 0, -70)], h=270, state="charge", moving="charge")
lose("j_ca1", D(22, "23:00"), D(22, "23:45"), 50)
at("j_ca1", D(22, "23:46"), state="hidden")
appear("j_ca2", D(23, "04:00"), off(CA_FROM, 60, -30), 270, state="column")
go("j_ca2", D(23, "04:01"), D(23, "04:06"), [off(CA_TO, 0, -30)], h=270, state="charge", moving="charge")
lose("j_ca2", D(23, "04:00"), D(23, "05:00"), 325)  # 200 dead within 50 yards, 125 beyond [ATR]
at("j_ca2", D(23, "05:01"), state="hidden")

# ---- 23 November ----
# 3/6 passes through 1/6 and reaches the eastern tip at 13:10, with the tanks [CPD p. 90; STK map 7]; 9 killed and 25
# wounded [STK p. 57; CPD p. 90]
TAIL_PATH = [inland(off(P['rw_loop'], 300, -150), 120), inland(P['se_guns'], 40), inland(off(P['se_guns'], 230, -130), 35), inland(off(P['tail_end'], -40, 40), 25)]
go("mcleod", D(23, "07:10"), D(23, "08:00"), [off(LINE_D2, -60, 40)], h=110, state="line")
go("mcleod", D(23, "08:05"), D(23, "13:10"), TAIL_PATH, h=120, state="column", moving="column")
lose("mcleod", D(23, "08:05"), D(23, "13:10"), 34)
for id, dx in (("sh1", -40), ("sh3", 40), ("light", -80)):
    go(id, D(23, "07:10"), D(23, "08:00"), [off(LINE_D2, dx, 20 if id != "light" else -40)], h=110, state="line")
    go(id, D(23, "08:05"), D(23, "13:10"), TAIL_PATH[:-1] + [inland(off(P['tail_end'], -160, 90), 30)], h=120, state="column")
# 1/8 from the east, 3/2 from the west and south, on the re-entrant: "By 1300 the entire area had been overrun" [STK p. 59]
go("hays", D(23, "11:16"), D(23, "13:00"), [off(GARRISON['j_reent'], 70, -20)], h=270, state="firing", moving="line")
go("ik32", D(23, "11:37"), D(23, "13:00"), [off(GARRISON['j_reent'], -90, 30)], h=110, state="firing", moving="line")
go("hq32", D(23, "11:37"), D(23, "13:00"), [off(GARRISON['j_reent'], -30, -110)], h=20, state="firing", moving="line")
lose("hays", D(23, "11:16"), D(23, "13:00"), 30); lose("ik32", D(23, "11:37"), D(23, "13:00"), 20)
for id in ("hays", "ik32", "hq32"): at(id, D(23, "13:05"), state="line")

# ---- the Japanese: each sector fires while the Marines fight it, and falls as they reach it [the note §2.2; INF] ----
def fights(id, *spans):
    for t0, t1 in spans: at(id, t0, state="firing"); at(id, t1, state="line")
fights("j_reent", (D(20, "09:05"), D(20, "10:30")), (D(21, "06:15"), D(21, "07:30")), (D(22, "07:00"), D(22, "09:00")))
fights("j_beak", (D(20, "09:05"), D(20, "10:30")), (D(20, "13:15"), D(20, "14:15")))
fights("j_red2", (D(20, "09:15"), D(20, "10:00")), (D(20, "13:00"), D(20, "13:40")), (D(21, "12:45"), D(21, "13:15")))
fights("j_red3", (D(20, "09:15"), D(20, "10:00")), (D(20, "12:10"), D(20, "12:45")), (D(21, "13:28"), D(21, "15:00")), (D(22, "08:30"), D(22, "10:14")))
fights("j_green", (D(20, "09:55"), D(20, "10:30")), (D(20, "13:15"), D(20, "14:15")))
lose("j_beak", D(20, "09:10"), D(20, "14:15"), 80)
at("j_beak", D(21, "11:10"), state="firing"); lose("j_beak", D(21, "11:10"), D(21, "12:10"), 120); at("j_beak", D(21, "12:11"), state="hidden")
lose("j_green", D(20, "13:15"), D(20, "14:15"), 70)
at("j_green", D(21, "11:00"), state="firing"); lose("j_green", D(21, "11:00"), D(21, "12:10"), 230); at("j_green", D(21, "12:11"), state="hidden")
lose("j_reent", D(20, "09:10"), D(20, "18:00"), 20); lose("j_reent", D(21, "06:15"), D(21, "18:00"), 50); lose("j_reent", D(22, "07:00"), D(22, "18:00"), 60)
at("j_reent", D(23, "10:00"), state="firing"); lose("j_reent", D(23, "10:00"), D(23, "13:00"), 120); at("j_reent", D(23, "13:01"), state="hidden")
lose("j_red2", D(20, "09:30"), D(20, "18:00"), 80); lose("j_red2", D(21, "12:45"), D(21, "13:15"), 110)
at("j_red2", D(22, "08:00"), state="firing"); lose("j_red2", D(22, "08:00"), D(22, "11:00"), 60); at("j_red2", D(22, "11:01"), state="hidden")
lose("j_red3", D(20, "09:30"), D(20, "18:00"), 30); lose("j_red3", D(21, "08:00"), D(21, "18:00"), 30); lose("j_red3", D(22, "08:30"), D(22, "10:14"), 70)
go("j_red3", D(22, "10:15"), D(22, "10:45"), [off(P['r3_end'], -150, -140)], h=110, state="rout", moving="rout")  # out of the bombproof, fleeing east [ATR]
lose("j_red3", D(22, "10:15"), D(22, "11:15"), 200); at("j_red3", D(22, "11:16"), state="hidden")
fights("j_black1", (D(21, "12:30"), D(21, "13:30"))); lose("j_black1", D(21, "12:30"), D(21, "15:00"), 100)
at("j_black1", D(22, "08:00"), state="firing"); lose("j_black1", D(22, "08:00"), D(22, "11:00"), 250); at("j_black1", D(22, "11:01"), state="hidden")
at("j_black2", D(22, "13:30"), state="firing"); lose("j_black2", D(22, "13:30"), D(22, "16:30"), 250); at("j_black2", D(22, "16:31"), state="hidden")
fights("j_east", (D(22, "14:30"), D(22, "16:00"))); lose("j_east", D(22, "14:30"), D(22, "16:00"), 50)
at("j_east", D(23, "08:00"), state="firing"); lose("j_east", D(23, "08:00"), D(23, "10:30"), 100); at("j_east", D(23, "10:31"), state="hidden")
# 3/6 kills 475 and takes 14 prisoners, "mostly Korean laborers" [STK p. 57]: the 14 are the tail's last
at("j_tail", D(23, "10:30"), state="firing"); lose("j_tail", D(23, "10:30"), D(23, "13:10"), 100); at("j_tail", D(23, "13:11"), state="surrender")
# the labourers: killed under the bombardment and through the battle, the last taken prisoner [INF round the record's totals]
lose("j_111", D(20, "05:10"), D(20, "08:55"), 300); lose("j_111", D(20, "09:00"), D(22, "18:00"), 660); lose("j_111", D(23, "08:00"), D(23, "12:30"), 187)
at("j_111", D(23, "12:31"), state="surrender")
lose("j_4con", D(20, "05:10"), D(20, "08:55"), 250); lose("j_4con", D(20, "09:00"), D(22, "18:00"), 600); lose("j_4con", D(23, "10:00"), D(23, "13:10"), 88)
at("j_4con", D(23, "13:11"), state="surrender")

# ---- the ships: the destroyers in the lagoon, the transport for the wounded [ATR; stations INF] ----
def sail(id, t0, t1, frm, to, h_station):
    appear(id, t0, frm, heading(frm, to), state="column"); go(id, plus(t0, 1), t1, [to], h=h_station, state="line", moving="column")
LAGOON_W = (-3150, 1350)
sail("ringgold", D(20, "07:40"), D(20, "08:00"), LAGOON_W, (300, 1250), 90)
sail("dashiell", D(20, "07:42"), D(20, "08:05"), off(LAGOON_W, 0, -250), (1000, 800), 110)
for id in ("ringgold", "dashiell"):
    fire(id, D(20, "08:25"), D(20, "08:55")); fire(id, D(20, "09:25"), D(20, "09:45"))  # "until at least 0925" [ATR]; spans INF
    fire(id, D(21, "10:50"), D(21, "11:10")); fire(id, D(22, "07:00"), D(22, "07:20")); fire(id, D(22, "08:00"), D(22, "08:20"))
    go(id, D(22, "16:00"), D(22, "16:30"), [off(LAGOON_W, 0, 300 if id == "ringgold" else 0)], state="line", moving="retreat")
    at(id, D(22, "16:31"), state="hidden")
sail("doyen", D(21, "05:40"), D(21, "06:10"), off(LAGOON_W, 0, 450), (-1500, 1900), 90)
sail("schroeder", D(22, "16:30"), D(22, "17:00"), off(LAGOON_W, 0, 150), (250, 400), 100)
sail("sigsbee", D(22, "16:32"), D(22, "17:05"), off(LAGOON_W, 0, -150), (650, 250), 110)
for id in ("schroeder", "sigsbee"): fire(id, D(23, "04:03"), D(23, "05:00"))

# ---- naval gunfire, air strikes, smoke and wrecks [ATR; aim points and spreads INF] ----
def gunfire(name, at_, spread, t0, t1, salvo=4, ships=()):
    aim = [round(at_[0]), round(at_[1])]
    features.append(dict(type="gunfire", name=name, at=aim, spread=spread, salvo=salvo, **{"from": t0, "until": t1}))
    for id in ships:
        key = next(k for k in KEYS[id] if k["t"] == t0 and k.get("state") == "firing")
        key["aim"] = aim
PAIR = ("ringgold", "dashiell")
def airstrike(name, at_, spread, h, t0, t1, aircraft=None):
    f = dict(type="airstrike", name=name, at=[round(at_[0]), round(at_[1])], spread=spread, h=h, **{"from": t0, "until": t1})
    if aircraft: f["aircraft"] = aircraft
    features.append(f)
def smoke(at_, t0, t1, rate=10, spread=150): features.append(dict(type="smoke", at=[round(at_[0]), round(at_[1])], rate=rate, spread=spread, **{"from": t0, "until": t1}))
gunfire("Counterbattery on the 8-inch guns", P['sw_guns'], 150, D(20, "05:07"), D(20, "05:42"), 6)
gunfire("Counterbattery on the 8-inch guns", P['se_guns'], 150, D(20, "05:07"), D(20, "05:42"), 6)
for name, p, s in (("The bombardment", off(P['rw_west'], -200, 50), 380), ("The bombardment", off(P['rw_loop'], -700, 20), 420),
                   ("The bombardment", off(P['rw_loop'], 300, -200), 400), ("The bombardment", off(P['se_guns'], 200, -100), 350)):
    gunfire(name, p, s, D(20, "06:05"), D(20, "08:54"), 6)
gunfire("The destroyers in the lagoon", off(P['r3_end'], 100, -300), 300, D(20, "08:25"), D(20, "08:55"), ships=PAIR)
gunfire("The destroyers for 2/8", off(P['r3_end'], -100, -200), 200, D(20, "09:25"), D(20, "12:00"), ships=PAIR)
gunfire("The destroyers on the south-west", off(P['sw'], 120, 80), 150, D(21, "10:50"), D(21, "11:10"), ships=PAIR)
gunfire("A destroyer on the Red 3 bunkers", P['bombproof'], 100, D(21, "13:38"), D(21, "14:30"), 3)
for h_ in ("07:00", "08:00", "09:00", "10:00"):
    gunfire("Naval gunfire on the east end", off(P['se_guns'], -400, 200), 400, D(22, h_), plus(D(22, h_), 20), ships=PAIR if h_ in ("07:00", "08:00") else ())
gunfire("Before the afternoon attack", off(P['rw_loop'], 150, -100), 300, D(22, "12:30"), D(22, "13:30"))
gunfire("Schroeder and Sigsbee on 1/6's flanks", off(LINE_D2, 250, 150), 150, D(23, "04:03"), D(23, "05:00"), 3, ships=("schroeder",))
gunfire("Schroeder and Sigsbee on 1/6's flanks", off(LINE_D2, 250, -120), 150, D(23, "04:03"), D(23, "05:00"), 3, ships=("sigsbee",))
gunfire("Before 3/6's attack", off(P['se_guns'], -300, 150), 400, D(23, "07:00"), D(23, "08:00"))
# The carrier strikes' types are not named in the sources read; the F6F Hellcat, the carriers' fighter that strafed, is
# inferred for the sound only.
airstrike("The carrier strike", off(P['rw_loop'], -700, 0), 700, 270, D(20, "06:10"), D(20, "06:20"), "F6F Hellcat")
airstrike("Strafing the beaches", off(P['pier_root'], -200, -40), 500, 90, D(20, "08:55"), D(20, "09:00"), "F6F Hellcat")
NIMINOA = off(P['r1r2'], 60, 470)  # the beached schooner at the reef's edge off Red 2: about here [INF]
airstrike("Wildcats on the Niminoa", NIMINOA, 150, 270, D(21, "06:30"), D(21, "06:45"), "F4F Wildcat")
airstrike("Before the afternoon attack", off(P['rw_loop'], 250, -150), 300, 90, D(22, "12:30"), D(22, "12:50"), "F6F Hellcat")
smoke(off(P['rw_loop'], -700, 0), D(20, "06:10"), D(20, "12:00"), rate=12, spread=500)
smoke(off(P['rw_loop'], 300, -200), D(20, "06:10"), D(20, "10:00"), rate=8, spread=300)
smoke(P['sw_guns'], D(20, "05:15"), D(20, "08:00"), rate=8, spread=120)
features.append(dict(type="ship", name="Niminoa", poly=hull(NIMINOA, 200, 30, 7)))
# Wrecked amtracs and boats on the reef and at the seawall from the landing on [ATR's photographs; places INF]
for p, h_, L in ((off(P['cove'], -30, 70), 200, 8), (off(P['cove'], 60, 110), 170, 8), (off(P['cove'], -130, 120), 190, 8), (off(P['beak'], 30, -40), 160, 8),
                 (off(P['r1r2'], 40, 130), 180, 8), (off(P['r1r2'], 200, 240), 175, 11), (off(P['pier_root'], -160, 110), 185, 8),
                 (off(P['pier_root'], 90, 220), 180, 11), (off(P['pier_root'], 230, 60), 170, 8), (off(P['r1r2'], -80, 330), 180, 11)):
    if not on_land(p): features.append(dict(type="ship", poly=hull(p, h_, L, 3.2), **{"from": D(20, "09:30")}))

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
    base = next((k["strength"] for k in KEYS[id] if "strength" in k), BASE[id][6])  # a landed unit's losses run from the strength it formed at
    spans = sorted(spans, key=lambda s: sec(s[0])); cur, pts = base, []
    for t0, t1, n in spans:
        assert state_at(id, t0) not in (None, "hidden") and state_at(id, t1) not in (None, "hidden"), (id, t0, t1, "losses while off the map")
        pts += [(sec(t0), cur), (sec(t1), cur - n)]; cur -= n
    assert cur >= 0, (id, cur)
    s_at = curve(pts, base); have = {k["t"] for k in KEYS[id]}
    for s, _ in pts:
        t = fmt(s)
        if t not in have: KEYS[id].append(K(t, pose(id, t))); have.add(t)
    KEYS[id].sort(key=lambda k: sec(k["t"]))
    for k in KEYS[id]:
        if state_at(id, k["t"]) != "hidden" and sec(k["t"]) >= pts[0][0]: k["strength"] = s_at(sec(k["t"]))
def strength(id, t): return next((k["strength"] for k in reversed(KEYS[id]) if sec(k["t"]) <= sec(t) and "strength" in k), BASE[id][6])
# The figures the note gives
assert strength("efg28", D(20, "09:24")) == 475, "2/8: only 25 casualties in the first three waves"
assert strength("ik32", D(20, "11:15")) == 250, "I and K, 3/2: half lost in the first two hours"
assert strength("ryan", D(20, "10:00")) == 130 and strength("ryan", D(20, "14:15")) == 393, "L/3/2 35 percent; several hundred by 14:15"
assert strength("efg22", D(21, "13:00")) == 50, "only 50 of 2/2's rifle companies accounted for"
assert BASE["hays"][6] - strength("hays", D(21, "07:30")) == 340, "1/8: more than 300 casualties, about half its landing team"
assert strength("sh3", D(20, "18:00")) + strength("sh1", D(20, "18:00")) == 2 and strength("sh1", D(21, "06:00")) == 2, "two Shermans at day's end; Cecilia"
assert strength("jones", D(23, "03:59")) - strength("jones", D(23, "05:00")) == 140, "1/6: 40 dead and 100 wounded"
assert BASE["mcleod"][6] - strength("mcleod", D(23, "13:10")) == 34, "3/6: 9 killed and 25 wounded"
assert strength("kyle", D(21, "06:00")) == 300, "Kyle has about 300 men at dawn on 21 November"
assert strength("lt38", D(20, "12:40")) == 100 and strength("lt38", D(20, "18:25")) == 600, "about 100 of 3/8's first wave ashore; all of 3/8 ashore by 17:30"
assert BASE["rixab"][-1]["guns"] + BASE["rixc"][-1]["guns"] == 5, "five sections of artillery ashore at the close of D-Day"
assert BASE["j_ca2"][6] - strength("j_ca2", D(23, "05:00")) == 325, "200 within 50 yards and 125 beyond"
assert BASE["j_black1"][6] - strength("j_black1", D(21, "23:00")) == 100 and strength("j_black1", D(22, "07:59")) - strength("j_black1", D(22, "11:00")) == 250, "1/6 kills about 250"
d3 = sum(strength(i, D(23, "07:59")) - strength(i, D(23, "13:10")) for i in ("j_east", "j_tail", "j_111", "j_4con"))
assert d3 == 475 and strength("j_tail", END) == 14, (d3, "3/6 killed 475 Japanese and took 14 prisoners")
JDEAD = sum(BASE[i][6] - strength(i, END) for i in JAPAN)
JTAKEN = sum(strength(i, END) for i in JAPAN if state_at(i, END) == "surrender")
assert JDEAD == 4690 and JTAKEN == 146, (JDEAD, JTAKEN, "4,690 dead and 146 prisoners")
def landed_at(id): return next((k["strength"] for k in KEYS[id] if "strength" in k and state_at(id, k["t"]) != "hidden"), BASE[id][6])
def lost_by(id, t): return BASE[id][6] - landed_at(id) + sum(n for t0, t1, n in LOSS.get(id, []) if n > 0 and sec(t1) <= sec(t))
US_DDAY = sum(lost_by(r[0], D(20, "18:15")) for r in OOB if r[1] == "us" and r[5] in ("infantry", "artillery") and state_at(r[0], D(20, "18:15")) not in (None, "hidden"))
assert 1300 <= US_DDAY <= 1700, (US_DDAY, "fifteen hundred dead, wounded or missing by nightfall")
assert set(KEYS) == set(BASE), set(KEYS) ^ set(BASE)
for id in KEYS:
    if carried(id, "state") not in ("hidden",) and sec(KEYS[id][-1]["t"]) < sec(END): KEYS[id].append(K(END, last(id)))

# ---- assemble and check ----
def near_pier(p):
    (x0, y0), (x1, y1) = PIER; f = max(0, min(1, ((p[0] - x0) * (x1 - x0) + (p[1] - y0) * (y1 - y0)) / ((x1 - x0) ** 2 + (y1 - y0) ** 2)))
    return math.dist(p, (x0 + f * (x1 - x0), y0 + f * (y1 - y0))) < 25
def placed(id, p):  # land for a unit, the lagoon for a ship; the tanks may cross the reef flat, and men stand on the pier
    if id in SHIPS: return not on_land(p) and not on_reef(p)
    return on_land(p) or (id in WET and (on_reef(p) or near_pier(p)))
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
        assert placed(id, p), (id, k["t"], p, "a ship aground or on the reef" if id in SHIPS else "in the water")
    for a, b in zip(ks, ks[1:]):  # and every minute between keys
        if (a.get("state") or state_at(id, a["t"])) == "hidden": continue
        for s in range(int(sec(a["t"])), int(sec(b["t"])), 60):
            f = (s - sec(a["t"])) / (sec(b["t"]) - sec(a["t"])); q = (a["x"] + f * (b["x"] - a["x"]), a["y"] + f * (b["y"] - a["y"]))
            assert placed(id, q), (id, fmt(s), [round(v) for v in q], "a leg through the water" if id not in SHIPS else "a leg over the reef or land")
    units.append(dict(id=id, side=side, name=name, short=short, commander=commander, type=type, strength=strength0, keys=ks, **extra))
for f in features:
    if "at" in f and f.get("type") is None: assert on_land(f["at"]), (f["name"], f["at"], "a label in the water")

# ---- chapters: (time, title, text, camera centre, metres across, playback speed, when) ----
# `when` holds the clock time the sources record, UTC+12. Every figure is the research note's.
WEST, BEAK_VIEW, RED3_VIEW = (-1300, -250), off(P['beak'], 0, -300), off(P['pier_root'], 200, -60)
CHAPTERS = [
    (D(20, "05:00"), "Off Betio", "Saturday 20 November 1943. The transports of Task Force 53 arrived off Tarawa Atoll shortly after midnight, and debarkation began at 3:20. Betio is just over two miles long on the maps of 1943 and 600 to 800 yards across at its widest, and nothing on it stands higher than 10 feet. American intelligence expects 2,700 to 3,100 troops on it under Rear Admiral Shibasaki. A fringing reef surrounds it. The 2nd Marine Division is to land on the north shore, from the lagoon, and Colonel Shoup of the 2nd Marines is to command the landing teams ashore. The amtracs of the first waves can crawl over the reef; the boats behind them need four feet of water on it. Whether the tide gives them that, and whether the men who land can hold on, is what the day will tell.", [-250, -650], 2000, 60, None),
    (D(20, "05:07"), "The Singapore guns", "At 5:07 the garrison opens fire on the task force with its 8-inch guns. The battleships Colorado and Maryland reply almost at once, and a huge fireball marks an ammunition bunker destroyed. At 5:42 Admiral Hill orders cease fire for the air strike, but the carriers have put it back 30 minutes and no one has told him.", [-250, -650], 2000, 60, "5:07 AM"),
    (D(20, "06:05"), "The bombardment", "At 6:05 the ships open fire again, and at 6:10 the aircraft come in. The sun rises at 6:12, red through the smoke. For the next several hours battleships, cruisers and destroyers bombard Betio, though very little of their fire falls on the landing beaches themselves. At 6:48 a float plane reports the reef not covered, and the first wave of amtracs, with 700 infantrymen, leaves for the line of departure.", [-250, -650], 2000, 120, "6:05 AM"),
    (D(20, "08:24"), "The line of departure", "The destroyers Ringgold and Dashiell have entered the lagoon behind two minesweepers, and Pursuit marks the line of departure with her searchlight. At 8:24 the amtracs cross it, 6,000 yards from the beaches, in three waves 300 yards apart: 42 LVT-1s, then 24 and 21 LVT-2s. They have fallen behind, and H-Hour is put back twice, to 9:00. The boats of the fourth and fifth waves follow.", [-800, 400], 1600, 20, "8:24 AM"),
    (D(20, "08:55"), "The pier and the reef", "At 8:54 Admiral Hill orders the ships to cease fire, with the waves still 4,000 yards out, and the air strike strafes the beaches for five minutes. Two boats dart to the end of the long pier, and Lieutenant Hawkins's scout-snipers clear its machine guns with explosives and flamethrowers. The amtracs reach the reef and crawl over it.", [-900, 250], 1200, 20, "8:55 AM"),
    (D(20, "09:10"), "Touchdown", "The first amtrac ashore, 'My Deloris', hits the bird's beak at 9:10; Red 3 follows at 9:17 and Red 2 at 9:22. Machine guns and 40 mm antiboat guns rake the last 200 yards, and few amtracs can climb the seawall. Within ten minutes they land more than 1,500 Marines: LT 3/2 on Red 1, LT 2/2 on Red 2 and LT 2/8 on Red 3. Only 8 of the 87 are lost in the assault.", [-1100, 0], 900, 20, "9:10 AM"),
    (D(20, "09:45"), "On the reef", "No boat will cross the reef today: there is not the four feet of water a loaded boat needs. The fourth waves' boats ground at its edge, and the men wade 500 to 1,000 yards under fire. Major Crowe gets LT 2/8's fourth wave ashore four minutes behind his last amtracs. Off Red 2 Lieutenant Colonel Amey is shot dead in the water, and Lieutenant Colonel Jordan takes command. Major Ryan's L Company of LT 3/2 wades in past the bird's beak and loses 35 percent.", [-1150, 20], 750, 20, "9:45 AM"),
    (D(20, "09:59"), "Issue in doubt", "At 9:59 Major Schoettel, still in his boat beyond the reef, signals: 'Receiving heavy fire all along beach. Unable to land all. Issue in doubt.' Shoup tells him to land on Red 2 and work west; 'We have nothing left to land.' LT 3/2's I and K Companies will lose half their men in the first two hours, much of it to the strongpoints in the re-entrant on their left. Shoup orders Major Kyle's LT 1/2, the regimental reserve, to land on Red 2.", [-1450, -200], 700, 60, "9:59 AM"),
    (D(20, "11:03"), "LT 3/8 wades in", "At 11:03 Shoup orders Major Ruud's LT 3/8 to land on Red 3, east of the pier. No amtracs are left to carry it. Antiboat guns hit the boats just as their ramps drop, and the men wade 600 yards through crossfire: only about 100 of the first wave, some 30 percent, get ashore. Shoup, wounded, stands waist-deep under the pier with his radio. Four Shermans reach Red 3; Crowe waves them forward without infantry, and they are lost one by one.", [-600, 0], 750, 30, "11:03 AM"),
    (D(20, "12:00"), "Shoup ashore", "Shoup reaches Betio at noon and sets up his command post 30 yards inland on Red 2, on the blind side of a Japanese bunker still occupied. At about 11:30 Kyle's LT 1/2 lands on Red 2 in what amtracs can be found; antiboat guns destroy many, and five are driven west to Ryan with 113 men. Six Shermans try Red 1; turned back by the dead and wounded at the gap in the seawall, they go round the bird's beak, and four founder in shell holes.", [-1150, -150], 950, 60, "noon"),
    (D(20, "14:15"), "Ryan on the western end", "At 2:15 Shoup hears from Major Ryan: several hundred Marines and a pair of tanks are 500 yards beyond Red 1 on the western end, by far the best progress of the day. Ryan's group is his L Company and stragglers of every wave. With no flamethrowers or demolitions to clear the bunkers behind him, he pulls back late in the afternoon to a perimeter he can hold.", [-1700, -450], 750, 60, "2:15 PM"),
    (D(20, "17:30"), "Guns after dark", "At 5:30 Major Ruud leads what is left of LT 3/8 ashore; the rest of his landing team, held off the end of the pier since noon, was ordered in about 3:00. General Hermle reaches the pier's end at 5:40. Rixey's 1/10 brings in its 75 mm pack howitzers: one section each of A and B Batteries in amtracs at dusk, while C Battery's men carry three more along the pier. None reaches the beach until after dark, and by nightfall five guns are ashore.", [-800, -150], 650, 30, "5:30 PM"),
    (D(20, "18:15"), "The first night", "Sunset is at 6:15, and Major Schoettel lands at last. Some 5,000 Marines have stormed the beaches today, and 1,500 of them are dead, wounded or missing; the rest hold less than a quarter of a square mile. Hays's LT 1/8 spends the night in its boats at the line of departure. The counterattack General Smith fears does not come: the bombardment has cut Shibasaki's wire communications.", [-950, -320], 1000, 60, None),
    (D(21, "06:15"), "LT 1/8 on the reef", "Sunday 21 November. At 6:15 Hays's LT 1/8 lands on Red 2. Again the tide fails: the boats ground on the reef, and the men wade 500 yards, many of them far to the right, into the guns of the re-entrant. Snipers fire from wrecked amtracs and from the schooner Niminoa at the reef's edge, and Wildcats bomb her. Two of Rixey's howitzers fire on the blockhouses 125 yards away. Hays reports to Shoup at 8:00 with about half his landing team; he has lost more than 300 men.", [-1050, 20], 750, 60, "6:15 AM"),
    (D(21, "11:10"), "Green Beach", "On the western end Ryan has the Sherman 'Cecilia', repaired in the night, and a naval gunfire spotter with a working radio. Two destroyers in the lagoon shell the south-west corner, and at 11:10 Ryan launches a tank and infantry assault. Within the hour his patchwork force holds all of Green Beach: for the first time General Smith has a beach where fresh troops can land with their units intact.", [-1800, -500], 750, 60, "11:10 AM"),
    (D(21, "13:00"), "Across the airfield", "Inland from Red 2, Kyle and Jordan get men across the fire-swept airstrip to the south shore. Only 50 men of LT 2/2's rifle companies can be found, and Jordan merges them with Kyle's force. On Red 3, Crowe and Ruud fight the three big bunkers on their left flank, and a destroyer in the lagoon fires on a command bunker 50 yards ahead of the Marines.", [-850, -480], 800, 60, None),
    (D(21, "16:00"), "We are winning", "At 5:06 Shoup sends General Smith his report on the situation at 4:00: 'Casualties many; percentage dead not known; combat efficiency: We are winning.' The Marines are no longer pinned to the beach. At 4:55 LT 2/6 lands on Bairiki, the next island east, to cut off the Japanese escaping across to it.", [-900, -420], 1200, 60, "4:00 PM"),
    (D(21, "18:35"), "LT 1/6 on Green Beach", "Major Jones's LT 1/6 comes in from the reef in rubber rafts, towed there by landing boats: a 1,000-yard paddle. It lands on the north part of Green Beach at 6:40, at dusk, the first battalion to land on Betio essentially intact, and takes up positions behind Ryan's lines after dark. A platoon of light tanks got ashore across the reef at 6:30. At 8:30 Colonel Edson, the division's chief of staff, takes command ashore.", [-2350, -450], 900, 30, "6:40 PM"),
    (D(22, "07:00"), "The third day", "Monday 22 November. Edson's orders: LT 1/6 east along the south shore at 8:00, LT 1/8 west along the north shore at daylight against the re-entrant, the rest of the 8th Marines east. Ships and aircraft strike the eastern end at intervals from 7:00. Hays attacks at 7:00 on a three-company front, and his centre and left curve round behind the strongpoints. Jones attacks on a front of one platoon, 100 yards wide, behind Ryan's two Shermans.", [-1350, -480], 1000, 60, "7:00 AM"),
    (D(22, "09:30"), "The bombproof", "At 9:30 a mortar crew under Major Chamberlin hits the top of the coconut-log emplacement and sets off its ammunition, and the Sherman 'Colorado' puts its 75 mm through the steel pillbox. The bombproof shelter remains. Lieutenant Bonnyman's engineers climb it under covering fire, and he is killed charging the Japanese who come out to meet them. Several hundred break out of the shelter, fleeing east, and are shot down by the dozens.", [-470, -360], 500, 60, "9:30 AM"),
    (D(22, "11:00"), "LT 1/6 meets LT 1/2", "In three hours LT 1/6 has taken 800 yards of the south shore, killed about 250 Japanese and reached the thin lines of LT 2/2 and LT 1/2. LT 3/6 is ashore on Green Beach, 800 yards behind. Before noon General Smith lands on Green Beach; going on by amtrac to Red 2, he comes under fire, and the driver of his amtrac is wounded.", [-1250, -650], 800, 60, "11:00 AM"),
    (D(22, "13:30"), "East along the south shore", "At 1:30, after an hour of naval gunfire and air strikes, LT 1/6 passes through Kyle's lines and attacks east along the narrowing south shore. A turret emplacement near the beach takes 90 minutes and a Sherman's 75 mm to overcome. The 8th Marines, the three bunkers taken, go east along the north shore and run out of steam past the end of the airfield. Jones puts a company north of the airfield to link with Crowe.", [-400, -600], 1000, 120, "1:30 PM"),
    (D(22, "19:30"), "Counterattacks", "At 7:30 General Smith takes command ashore, with about 7,000 Marines on the island against perhaps 1,000 Japanese. At the same hour 50 Japanese slip in between LT 1/6's two companies south of the airstrip. Jones's reserve, his mortar platoon, cooks and clerks, kills them in two hours of close fighting under the pack howitzers of 1/10 and of 2/10 on Bairiki. At 11:00 a second attack comes: a noisy feint before A Company and a silent rush on B.", [-100, -650], 650, 120, "7:30 PM"),
    (D(23, "04:00"), "The last attack", "Tuesday 23 November. At 3:00 machine guns opened from wrecked trucks, and Marines crawled out and silenced them with grenades. At 4:00 some 300 Japanese charge A and B Companies. The howitzers on Red 2 and Bairiki and the destroyers Schroeder and Sigsbee fire across their flanks, and men fight hand to hand. In an hour it is over: 200 Japanese dead within 50 yards of the line and 125 beyond. LT 1/6 has lost 40 dead and 100 wounded.", [0, -300], 1000, 60, "4:00 AM"),
    (D(23, "08:00"), "To the tail", "After a systematic bombardment, McLeod's fresh LT 3/6 passes through LT 1/6 and attacks east with the tanks and flamethrowers. The night has broken the defence. Only a bunker on the north shore holds out; McLeod goes round it through the brush along the south shore and leaves a company to take it. By 1:10 LT 3/6 is at the eastern tip. It has killed 475 Japanese and taken 14 prisoners, most of them Korean labourers, for 9 Marines killed and 25 wounded.", [750, -1150], 1700, 60, None),
    (D(23, "10:00"), "The re-entrant", "On the border of Red 1 and Red 2, Shoup sends LT 1/8 from the east and LT 3/2 from the west and south against the re-entrant strongpoints, whose antiboat guns broke up the landings of four battalions. A platoon and two 75 mm halftracks go out on the reef to pin the defenders from the lagoon. Flamethrowers and the halftracks' fire take the largest pillbox near the beach, and by 1:00 it is over.", [-1300, -330], 500, 120, None),
    (D(23, "13:30"), "Betio taken", "Admiral Hill came ashore at 12:45. Of the 4,836 Japanese on the island, 4,690 are dead; 146 are prisoners, all but 17 of them Korean labourers. The 2nd Marine Division's dead in the Gilberts are 997 Marines and 30 sailors, with 88 more missing and 2,292 wounded. At 1:30 General Smith announces the end of organised resistance on Betio, about 76 hours after 'My Deloris' hit the seawall. Shoup, who came in wounded under the pier, is there to hear it. The issue is no longer in doubt: Betio is taken.", [-150, -650], 2000, 60, "1:30 PM"),
]
# Each chapter as the narrator speaks it (docs/specs/narration.md, Period scripts): the same facts in 1940s newsreel and
# radio copy, numbers written as they are said. A landing team is said as the Marines say it: LT 3/2 is "Three-Two".
# Chapters whose line waits for the line before to end, so it is not cut off (docs/specs/narration.md, The line and
# its chapter). Their title and caption wait with it; the map does not.
JOINED = set()
# Chapters whose script is cut to fit its time on screen: it may leave a fact out, never add one.
BRIEF = set()

NARRATION = {
    "Off Betio": "Tarawa Atoll, the twentieth of November. Betio is just over two miles long, and nothing on it stands higher than ten feet. A reef surrounds it. The Second Marine Division is to land from the lagoon, with Colonel Shoup of the Second Marines in command ashore. The amtracs of the first waves can crawl over the reef. The boats behind them need four feet of water on it, and only the tide can give them that.",
    "The Singapore guns": "Seven minutes past five. The garrison's eight-inch guns open fire. The battleships Colorado and Maryland answer almost at once. At five forty-two Admiral Hill orders cease fire for the air strike. But the carriers have put it back thirty minutes, and no one has told him.",
    "The bombardment": "Five past six. The ships open fire again, and the sun rises red through the smoke. For hours they shell Betio, though very little of their fire falls on the landing beaches themselves. At six forty-eight a float plane reports the reef not covered. The first wave of amtracs, seven hundred men, sets out.",
    "The line of departure": "Eight twenty-four. The destroyers Ringgold and Dashiell are in the lagoon, and the amtracs cross the line of departure, six thousand yards out, in three waves. They have fallen behind, and H-Hour is put back twice, to nine o'clock. After them come the boats of the fourth and fifth waves. The boats will need water on the reef.",
    "The pier and the reef": "Eight fifty-four. The waves are still four thousand yards out when Admiral Hill orders the ships to cease fire. Aircraft strafe the beaches for five minutes. Two boats dart to the end of the long pier, and Lieutenant Hawkins's scout-snipers clear its machine guns with explosives and flamethrowers. The amtracs reach the reef, and crawl over it.",
    "Touchdown": "Ten past nine. The first amtrac ashore, \"My Deloris\", hits the bird's beak. Red Three follows, then Red Two. Machine guns and antiboat guns rake the last two hundred yards, and few amtracs can climb the seawall. Still, within ten minutes they land more than fifteen hundred Marines. Only eight of the eighty-seven are lost in the assault.",
    "On the reef": "Behind them, the tide fails. There is not the four feet of water a loaded boat needs, and no boat will cross the reef today. The boats ground at its edge, and the men wade five hundred to a thousand yards under fire. Off Red Two, Lieutenant Colonel Amey is shot dead in the water. Major Ryan's L Company wades in past the bird's beak, and loses thirty-five percent.",
    "Issue in doubt": "Nine fifty-nine. Major Schoettel, still in his boat beyond the reef, signals: \"Receiving heavy fire all along beach. Unable to land all. Issue in doubt.\" Shoup tells him to land on Red Two and work west. The answer: \"We have nothing left to land.\" On Red One, Schoettel's two rifle companies will lose half their men in the first two hours, much of it to the strongpoints in the re-entrant on their left. Shoup sends in his reserve, Major Kyle's landing team.",
    "LT 3/8 wades in": "Three minutes past eleven. Shoup orders Major Ruud's landing team in on Red Three, east of the pier. No amtracs are left to carry it. Antiboat guns hit the boats just as their ramps drop, and the men wade six hundred yards through crossfire. Only about a hundred of the first wave get ashore. Shoup himself, wounded, stands waist-deep under the pier with his radio. Four Shermans reach Red Three. Major Crowe waves them forward without infantry, and they are lost one by one.",
    "Shoup ashore": "Noon. Shoup reaches Betio, and sets up his command post thirty yards inland on Red Two, on the blind side of a Japanese bunker still occupied. Kyle's men have come in on what amtracs can be found. Five are driven west, to Ryan, with a hundred and thirteen men. Six Shermans try Red One. Four founder in shell holes.",
    "Ryan on the western end": "A quarter past two. Word reaches Shoup from Major Ryan: several hundred Marines and a pair of tanks are five hundred yards beyond Red One, on the western end. It is by far the best progress of the day, made by Ryan's L Company and stragglers of every wave. But he has no flamethrowers or demolitions to clear the bunkers behind him. Late in the afternoon he pulls back to a perimeter he can hold.",
    "Guns after dark": "Half past five. Major Ruud leads what is left of his landing team ashore. Rixey's gunners bring in their pack howitzers, some in amtracs, some carried along the pier. None reaches the beach until after dark. By nightfall five guns are ashore.",
    "The first night": "Sunset, a quarter past six. Some five thousand Marines have stormed the beaches today. Fifteen hundred of them are dead, wounded or missing. The rest hold less than a quarter of a square mile, their backs to the lagoon. General Smith fears a counterattack in the night. It does not come. The bombardment has cut Shibasaki's wire communications.",
    "LT 1/8 on the reef": "Sunday, the twenty-first. A quarter past six. Major Hays's landing team, a night in its boats, lands on Red Two. Again the tide fails. The boats ground on the reef, and the men wade five hundred yards, many of them far to the right, into the guns of the re-entrant. Snipers fire from wrecked amtracs and from the schooner Niminoa at the reef's edge. At eight Hays reports to Shoup with about half his landing team. He has lost more than three hundred men.",
    "Green Beach": "The western end. Ryan now has the Sherman \"Cecilia\", repaired in the night, and a naval gunfire spotter with a working radio. Two destroyers in the lagoon shell the south-west corner. At ten past eleven Ryan launches tanks and infantry together. Within the hour his patchwork force holds all of Green Beach. For the first time General Smith has a beach where fresh troops can land with their units intact.",
    "Across the airfield": "Inland from Red Two, Marines get across the fire-swept airstrip to the south shore. Of one landing team's rifle companies, only fifty men can be found. On Red Three the Eighth Marines fight the three big bunkers on their left, while a destroyer in the lagoon fires on a command bunker fifty yards ahead of them.",
    "We are winning": "Shoup's report on the situation at four o'clock goes to General Smith: \"Casualties many; percentage dead not known; combat efficiency: We are winning.\" The Marines are no longer pinned to the beach. On Bairiki, the next island east, another landing team comes ashore, to cut off the Japanese escaping across to it.",
    "LT 1/6 on Green Beach": "Dusk. Major Jones's landing team paddles in from the reef in rubber rafts, a thousand yards. At six forty it lands on Green Beach, the first battalion to land on Betio essentially intact. After dark it takes up positions behind Ryan's lines. A platoon of light tanks is ashore too. At half past eight Colonel Edson takes command ashore.",
    "The third day": "Monday, the twenty-second. From seven, ships and aircraft strike the eastern end at intervals. Hays attacks west along the north shore, against the re-entrant, and his centre and left curve round behind the strongpoints. Jones goes east along the south shore on a front of one platoon, a hundred yards wide, behind Ryan's two Shermans.",
    "The bombproof": "Half past nine, on Red Three. A mortar crew hits the top of the coconut-log emplacement and sets off its ammunition. The Sherman \"Colorado\" puts its seventy-five through the steel pillbox. The bombproof shelter remains. Lieutenant Bonnyman's engineers climb it under covering fire, and he is killed charging the Japanese who come out to meet them. Several hundred break out of the shelter, fleeing east, and are shot down by the dozens.",
    "LT 1/6 meets LT 1/2": "Eleven o'clock. In three hours Jones's landing team has taken eight hundred yards of the south shore, killed about two hundred and fifty Japanese, and reached the thin lines of the Second Marines. Before noon General Smith lands on Green Beach. Going on by amtrac to Red Two, he comes under fire, and his driver is wounded.",
    "East along the south shore": "Half past one, after an hour of naval gunfire and air strikes. Jones's men pass through Kyle's lines and attack east, along the narrowing south shore. A single turret emplacement near the beach takes ninety minutes and a Sherman's seventy-five. On the north shore the Eighth Marines, the three bunkers taken, go east past the end of the airfield, and run out of steam.",
    "Counterattacks": "Half past seven in the evening. General Smith takes command ashore: about seven thousand Marines on the island, against perhaps a thousand Japanese. At the same hour fifty Japanese slip in between Jones's two companies south of the airstrip. His reserve, the mortar platoon, cooks and clerks, kills them in two hours of close fighting. At eleven a second attack comes: a noisy feint before A Company, and a silent rush on B.",
    "The last attack": "Tuesday, the twenty-third. Four in the morning. Some three hundred Japanese charge A and B Companies. Howitzers on Red Two and on Bairiki, and the destroyers Schroeder and Sigsbee, fire across their flanks. Men fight hand to hand. In an hour it is over. Two hundred Japanese lie dead within fifty yards of the line.",
    "To the tail": "The night has broken the defence. After a systematic bombardment, McLeod's fresh landing team passes through Jones's and attacks east, with tanks and flamethrowers. Only one bunker on the north shore holds out. McLeod goes round it through the brush along the south shore, and leaves a company to take it. By ten past one his men are at the eastern tip.",
    "The re-entrant": "Back on the border of Red One and Red Two, the re-entrant still holds: the strongpoints whose antiboat guns broke up the landings of four battalions. Shoup sends Hays's men in from the east, and Schoettel's from the west and south. A platoon and two halftracks go out on the reef to pin the defenders from the lagoon. Flamethrowers take the largest pillbox near the beach. By one o'clock it is over.",
    "Betio taken": "Half past one. General Smith announces the end of organised resistance on Betio, about seventy-six hours after \"My Deloris\" hit the seawall. Shoup, who came in wounded under the pier, is there to hear it. The issue is no longer in doubt.",
}
assert set(NARRATION) == {c[1] for c in CHAPTERS}, "every chapter has a narration script, and no script lacks a chapter"
# Cues (ADR-0038): words of a chapter's line tied to the moment of the action they name, a sound, or both, in the order
# they are spoken. `at` is the words, and the cue's moment is the first of them. `t` is the time of the action, a key of
# `unit` above (or, with no unit, the moment a landing's first craft comes in): while the line is read, the clock follows
# the voice to it. `sound` says what is heard, and `take` is the library take that stands in for it until Dave auditions it.
# Moved to the narrator's order, all reconstructed minutes (the record gives the hours, see sources): on 20 November
# Hawkins's boats 08:58, the destroyers' first fire 08:25, Ryan ashore 09:58, the Red 3 Shermans 11:20 to 11:27, the Red 1
# Shermans 12:10 and 12:16, Ryan's pullback 15:40; on 21 November Hays ashore 07:12, the crossing to the south shore
# 12:45 to 13:15, the 8th Marines and a destroyer on the bunkers 13:28 and 13:38; on 22 November Hays's curve 07:49, the
# bombproof 09:55 to 10:15, the turret 15:00, the 8th Marines halted 15:55; on 23 November the last attack 04:00 to 04:06
# and the destroyers 04:03, 3/6's attack 08:05, the re-entrant 11:16 to 13:00.
def cue(at_, t=None, unit=None, state=None, sound=None, take=None):
    c = dict(at=at_, t=t, unit=unit, state=state, sound=sound, take=f"ww2/{take}.m4a" if take and "/" not in take else take)
    return {k: v for k, v in c.items() if v is not None}
CUES = {
    "The Singapore guns": [cue("open fire", sound="the garrison's 8-inch coast guns firing, far off", take="field-2"),
                           cue("answer almost at once", sound="the battleships' 16-inch broadsides", take="gun-6")],
    "The bombardment": [cue("open fire again", sound="the naval bombardment bursting on Betio", take="heavy-9")],
    "The line of departure": [cue("The destroyers Ringgold", D(20, "08:25"), "ringgold", "firing", sound="the destroyers' 5-inch guns", take="heavy-11")],
    "The pier and the reef": [cue("Aircraft strafe the beaches", sound="Hellcats strafing the beaches", take="air-46"),
                              cue("Two boats dart", D(20, "08:58")),
                              cue("clear its machine guns", D(20, "09:01"), "hawkins", "firing", sound="explosive charges on the pier's machine-gun nests", take="common/blast-6.m4a"),
                              cue("The amtracs reach the reef", D(20, "09:01:40"), sound="amtracs' engines grinding over the reef", take="engine-9")],
    "Touchdown": [cue("Red Three follows", D(20, "09:17")),
                  cue("Machine guns and antiboat guns rake", sound="Japanese machine guns raking the beaches", take="mg-11"),
                  cue("within ten minutes", D(20, "09:29"), "efg22", "firing")],
    "On the reef": [cue("is shot dead in the water", sound="Japanese machine guns on the men wading", take="mg-10"),
                    cue("Major Ryan's L Company wades in", D(20, "09:58"), "ryan", "firing")],
    "Issue in doubt": [cue("the strongpoints in the re-entrant", sound="the re-entrant's machine guns", take="mg-12")],
    "LT 3/8 wades in": [cue("Antiboat guns hit the boats", sound="antiboat shells bursting among the boats", take="heavy-5"),
                        cue("Four Shermans reach Red Three", D(20, "11:20"), "sh3", "line", sound="Shermans coming in over the reef", take="engine-4"),
                        cue("waves them forward", D(20, "11:21"), "sh3", "column"),
                        cue("they are lost one by one", D(20, "11:25:30"), "sh3", "firing")],
    "Shoup ashore": [cue("Shoup reaches Betio", D(20, "12:00"), "shoup", "line"),
                     cue("Six Shermans try Red One", D(20, "12:10"), "sh1", "line"),
                     cue("Four founder in shell holes", D(20, "12:16"), "sh1", "column")],
    "Ryan on the western end": [cue("he pulls back", D(20, "15:40"), "ryan", "retreat")],
    "Guns after dark": [cue("leads what is left", D(20, "17:30"), "lt38b", "line")],
    "LT 1/8 on the reef": [cue("the men wade", D(21, "07:12"), "hays", "firing"),
                           cue("into the guns of the re-entrant", sound="Japanese machine guns in the re-entrant", take="mg-13"),
                           cue("Snipers fire", sound="Japanese snipers' rifles", take="volley-12"),
                           cue("At eight Hays reports", D(21, "08:00"), "hays", "line")],
    "Green Beach": [cue("Two destroyers in the lagoon shell", sound="the destroyers' 5-inch guns", take="heavy-11"),
                    cue("launches tanks and infantry together", sound="the Sherman 'Cecilia' moving off", take="engine-3"),
                    cue("holds all of Green Beach", D(21, "12:10"), "ryan", "line")],
    "Across the airfield": [cue("to the south shore", D(21, "13:15"), "kyle", "firing"),
                            cue("fight the three big bunkers", D(21, "13:28"), "efg28", "firing", sound="Marine rifles and machine guns at the bunkers", take="volley-23"),
                            cue("a destroyer in the lagoon fires", D(21, "13:38"), sound="a destroyer's 5-inch guns at close range", take="heavy-3")],
    "LT 1/6 on Green Beach": [cue("At six forty it lands", D(21, "18:40"), "jones", "line"),
                              cue("After dark it takes up positions", D(21, "18:45"), "jones", "column")],
    "The third day": [cue("ships and aircraft strike", sound="naval salvos on the eastern end", take="heavy-7"),
                      cue("curve round behind", D(22, "07:49"), "hays", "firing"),
                      cue("Jones goes east", D(22, "08:00"), "jones", "charge")],
    "The bombproof": [cue("hits the top", sound="the emplacement's ammunition going up", take="common/blast-7.m4a"),
                      cue("puts its seventy-five through", sound="a Sherman's 75 mm gun", take="gun-2"),
                      cue("engineers climb it", D(22, "09:55"), "lt38", "charge"),
                      cue("Several hundred break out", D(22, "10:15"), "j_red3", "rout"),
                      cue("shot down by the dozens", sound="Marine rifles and machine guns", take="volley-23")],
    "East along the south shore": [cue("a Sherman's seventy-five", D(22, "15:00"), "sh1", "firing", sound="a Sherman's 75 mm gun", take="gun-2"),
                                   cue("run out of steam", D(22, "15:55"), "efg28", "line")],
    "Counterattacks": [cue("kills them in two hours", sound="rifles and machine guns at close quarters in the dark", take="volley-24"),
                       cue("a noisy feint", sound="Japanese rifle fire in the feint", take="volley-17"),
                       cue("a silent rush on B", D(22, "23:00"), "j_ca1", "charge")],
    "The last attack": [cue("charge A and B Companies", D(23, "04:01"), "j_ca2", "charge"),
                        cue("Howitzers on Red Two", sound="the pack howitzers firing", take="gun-23"),
                        cue("the destroyers Schroeder and Sigsbee", D(23, "04:03"), "schroeder", "firing", sound="the destroyers' 5-inch guns", take="heavy-11"),
                        cue("Men fight hand to hand", D(23, "04:06"), "j_ca2", "charge", sound="machine guns and rifles hand to hand", take="mg-18")],
    "To the tail": [cue("After a systematic bombardment", sound="the bombardment of the eastern end", take="heavy-8"),
                    cue("attacks east", D(23, "08:05"), "mcleod", "column"),
                    cue("with tanks and flamethrowers", sound="Shermans moving off east", take="engine-2"),
                    cue("holds out", sound="a Japanese machine gun in the bunker", take="mg-11")],
    "The re-entrant": [cue("the re-entrant still holds", sound="the re-entrant's machine guns", take="mg-13"),
                       cue("Shoup sends Hays's men", D(23, "11:16"), "hays", "line"),
                       cue("Schoettel's from the west", D(23, "11:37"), "ik32", "line"),
                       cue("Flamethrowers take the largest pillbox", sound="flamethrowers on the pillbox", take="fire-1"),
                       cue("By one o'clock", D(23, "13:00"), "hays", "firing")],
}
assert set(CUES) <= set(NARRATION), set(CUES) - set(NARRATION)
events = [dict(t=t, title=a, text=b, narration=NARRATION[a], **({"joined": True} if a in JOINED else {}), **({"brief": True} if a in BRIEF else {}), at=[round(at_[0]), round(at_[1])], view=v, speed=s, **({"when": w} if w else {}), **({"cues": CUES[a]} if a in CUES else {})) for t, a, b, at_, v, s, w in CHAPTERS]
for e in events:  # without `when` the card speaks the nearest hour (chapterWhen in the page), so it must be near the frame's clock
    s = sec(e["t"]) % 86400; hh = [n % 12 or 12 for n in (int(s // 3600), int(s // 3600) + 1)]; num = re.search(r"\d+", e.get("when", ""))
    assert not num or int(num[0]) in hh, (e["t"], e["when"], "the card's hour is not the frame's")
    assert "when" in e or abs(s - math.floor(s / 3600 + 0.5) * 3600) <= 15 * 60, (e["t"], e["title"], "give it a when")
    assert e["speed"] in (1, 2, 5, 10, 20, 30, 60, 120, 300, 600, 1800, 3600, 7200), (e["title"], e["speed"], "not a speed the menu offers (sim.js SPEEDS)")
    assert max(map(abs, e["at"])) + e["view"] / 4 < HALF_EXTENT + 1000, (e["title"], "a frame off the map")
assert [sec(e["t"]) for e in events] == sorted(sec(e["t"]) for e in events)

OUTCOME = {"result": "American victory: Betio taken in 76 hours", "losses": [
    ["us", "The 2nd Marine Division in the Gilberts, Betio and the atoll together: 997 Marines and 30 sailors dead, 88 Marines missing and presumed dead, 2,233 Marines and 59 sailors wounded, 3,407 in all. About 1,500 of the 5,000 who landed on the first day were dead, wounded or missing by nightfall. The amtrac battalion lost all but 35 of its 125 amtracs."],
    ["japan", "Of the 4,836 on Betio, 4,690 dead; 146 prisoners, all but 17 of them Korean labourers. One officer was taken."]],
    "note": "Clock times are the task force's zone time, UTC+12. Off the map, LT 2/6 landed on Bairiki on 21 November and cleared the rest of the atoll by 28 November."}
SOURCES = [
    "Joseph H. Alexander, <a href='https://www.gutenberg.org/ebooks/48836' target='_blank'><i>Across the Reef: The Marine Assault of Tarawa</i></a> (Marines in World War II Commemorative Series, History and Museums Division, HQMC, 1993), with its maps from the 2nd Marine Division's Special Action Report and the 6th and 8th Marines' reports: the plan, the landings and their times, each day's fighting, the casualties.",
    "James R. Stockman, <a href='https://www.ibiblio.org/hyperwar/USMC/USMC-M-Tarawa/index.html' target='_blank'><i>The Battle for Tarawa</i></a> (Historical Section, HQMC, 1947), with its maps 1 to 7: the clock times of the landings, of 1/2, 1/6, 1/10's guns, 3/6 and the end; Kyle's 300 at dawn on D+1; 3/6's 475 killed and 14 prisoners; the garrison's units and strengths; the long pier's 500 yards; the 8-inch batteries; where the 1943 maps end the tail.",
    "Henry I. Shaw Jr., Bernard C. Nalty and Edwin T. Turnbladh, <a href='https://www.ibiblio.org/hyperwar/USMC/III/index.html' target='_blank'><i>Central Pacific Drive</i></a> (History of U.S. Marine Corps Operations in World War II, vol. III, 1966), Part II and its appendices; Philip A. Crowl and Edmund G. Love, <a href='https://www.ibiblio.org/hyperwar/USA/USA-P-Gilberts/index.html' target='_blank'><i>Seizure of the Gilberts and Marshalls</i></a> (United States Army in World War II, 1955): 3/8's landing, 1/10's guns after dark, 1/6's landing, 3/6 at the eastern tip at 1:10, the garrison, the island's size and the reef, the casualties.",
    "Two coordinates seen only as search summaries, which no history confirms: Shibasaki's blockhouse, Plizio Visual Lab (1.35700, 172.93200), drawn about here; Crowl and Love's map puts the Japanese command post about 180 m east, behind the Burns-Philp wharf. The south-east 8-inch battery, TracesOfWar (1.349238, 172.946374); the maps put two 8-inch guns on the tail's south shore.",
    "The reef, the tide and the moon: no boat crossed the reef on any of the four days (Alexander). The Moon was at last quarter and near apogee, by the low-precision Meeus formulae; sunrise 6:12 and sunset 6:15 PM on UTC+12 from the NOAA formulae.",
    "Terrain: " + T["source"] + ", 30 m. A surface model of today's Betio: the port and the Nippon Causeway (1985) are cut away and the island is flattened to 1 to 3 m, rising from the shore. The tail is cut where the 1943 maps end it, about 500 m short of where today's palms end; that tip is good to about 250 m.",
    "Placed by inference, not from the sources: the aircraft types the record does not name, set for the sound only; the reef's edge, from the wading distances; the pier's root, ±100 m; the strength of every landing team, fourth wave and command group; the amtracs a third to each beach, at 2.5 knots; the minutes of 1/2's, 3/8's and 1/10's landings within the times the histories give (about 11:30, from 12:00, after dark), and 3/8's first wave as about 330; the minutes at which the fourth waves' boats ground on the reef on 20 November; every Japanese unit's place and strength round the record's totals, and the labourers' losses; the destroyers' stations; the wrecked craft on the reef; where Kyle and Jordan reached the south shore.",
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
battle["sound"] = {"kit": {"us": "us", "japan": "jp"}}
json.dump(battle, open(HERE + "battle.json", "w"), indent=1, ensure_ascii=False)
print(len(units), "units,", len(events), "chapters,", len(features), "features,", len(COAST), "coast points,", len(REEF), "reef corners;", US_DDAY, "Americans lost on D-Day")
# Which units each chapter's frame holds at its moment, so a caption never names a unit the camera leaves out.
for e in events:
    r = e["view"] / 2; inside = [u["short"] for u in units if state_at(u["id"], e["t"]) not in (None, "hidden") and abs(pose(u["id"], e["t"])[0] - e["at"][0]) <= r and abs(pose(u["id"], e["t"])[1] - e["at"][1]) <= r]
    print(f"{e['t'][5:]} {e['title']}: {', '.join(inside)}")
