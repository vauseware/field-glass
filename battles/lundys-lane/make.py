# Builds battles/lundys-lane/battle.json and fits terrain.json to 1814. Run from the repo root: python3 battles/lundys-lane/make.py
# Local metres from 43.0730N 79.0740W (x east, y north). The 6 km square holds the hill at Lundy's Lane with its church
# and graveyard, the lane west toward DeCew's Falls, the Portage road from the King's Bridge over the Chippawa past
# Bridgewater mills, the Falls and Table Rock to the junction and on north toward Queenston, and the Niagara from the
# Chippawa's mouth over the Falls into the gorge. Every place is kept in latitude and longitude, or in the research
# note's local metres where the note derives it (N below), and converted once. Anchors are OpenStreetMap points and the
# Ontario plaque. Mrs. Wilson's tavern, the hollow, the log fence, Skinner's lane, Jesup's track and the woods are placed
# from Cruikshank's description and labelled "about here". The King's Bridge and the river road south of it are
# Chippawa's (battles/chippawa/make.py), converted from that note's frame.
# Strengths are Graves's brigade totals as Wikipedia gives them, split by the research note; Porter's is his own figure.
import json, math, re, datetime as dt
HERE = "battles/lundys-lane/"
LAT0, LON0 = 43.0730, -79.0740
KX, KY = 111320 * math.cos(math.radians(LAT0)), 111320  # tools/fetch_terrain.py's metres per degree
def M(lat, lon): return (round((lon - LON0) * KX), round((lat - LAT0) * KY))
def N(x, y): return (LAT0 + y / KY, LON0 + x / KX)  # a place the note gives in its metres, which are M's
CH_LAT0, CH_LON0, R_CH = 43.0545, -79.0360, 6371009 * math.pi / 180  # the Chippawa note's frame
def NC(x, y): return (CH_LAT0 + y / R_CH, CH_LON0 + x / (R_CH * math.cos(math.radians(CH_LAT0))))

# ---- plane geometry ----
def unit(v): L = math.hypot(*v); return (v[0] / L, v[1] / L)
def heading(a, b): return round(math.degrees(math.atan2(b[0] - a[0], b[1] - a[1])) % 360)
def seg_dist(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]; t = max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / (dx * dx + dy * dy)))
    return math.dist(p, (a[0] + t * dx, a[1] + t * dy))
def point(pts, s):  # the point s metres along a polyline
    for a, b in zip(pts, pts[1:]):
        L = math.dist(a, b)
        if s <= L or b is pts[-1]: t = unit((b[0] - a[0], b[1] - a[1])); return (a[0] + t[0] * s, a[1] + t[1] * s)
        s -= L
def proj(pts, p):  # how far along a polyline its nearest point to p is
    best, run = None, 0
    for a, b in zip(pts, pts[1:]):
        L = math.dist(a, b); f = max(0, min(1, ((p[0] - a[0]) * (b[0] - a[0]) + (p[1] - a[1]) * (b[1] - a[1])) / (L * L)))
        d = math.dist(p, (a[0] + f * (b[0] - a[0]), a[1] + f * (b[1] - a[1])))
        if best is None or d < best[0]: best = (d, run + f * L)
        run += L
    return best[1]
def stretch(pts, a, b):  # the part of a polyline between the points on it nearest a and b, in that order
    s0, s1 = proj(pts, a), proj(pts, b); lo, hi = min(s0, s1), max(s0, s1); out, run = [point(pts, lo)], 0
    for p, q in zip(pts, pts[1:]):
        run += math.dist(p, q)
        if lo < run < hi: out.append(q)
    out.append(point(pts, hi))
    out = [(round(x), round(y)) for x, y in out]
    return out if s0 <= s1 else out[::-1]
def quad(x0, y0, x1, y1): return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
def label_on(p, q, off=0):  # a label rotated along the line p-q at p, `off` metres to its left
    t = unit((q[0] - p[0], q[1] - p[1])); return dict(at=[round(p[0] - t[1] * off), round(p[1] + t[0] * off)], rot=round(math.degrees(math.atan2(t[1], t[0]))))

# ---- places ----
PLACES = {
    # OpenStreetMap and the Ontario plaque
    'graveyard': (43.08863, -79.09532), 'church': (43.08910, -79.09623), 'plaque': (43.08920, -79.09582),
    'junction': (43.08950, -79.09273), 'lane_drummond': (43.08931, -79.09804), 'lane_dorchester': (43.08914, -79.11076),
    'museum': (43.08934, -79.09136), 'horseshoe': (43.07832, -79.07447), 'horseshoe_w': (43.07714, -79.07588),
    'american_falls': (43.08577, -79.07014), 'mills': (43.07116, -79.07283), 'cummington': (43.05923, -79.05096),
    'kingsbridge_park': (43.06364, -79.04955), 'table_rock': (43.07900, -79.07850),
    # from the note's text, within 60 to 250 m
    'guns': N(-1740, 1770), 'wilson': N(-650, 760), 'hollow': N(-1400, 1400), 'kings_bridge': NC(-950, 850),
}
P = {k: M(*v) for k, v in PLACES.items()}

# ---- terrain: the 1814 ground ----
# The Copernicus surface model reads today's city as hills: the Fallsview hotels and the casino stand 15 to 35 m over
# the plain, and the cemetery's trees, the church and the monument sit on the knoll. Each land cell is set to the
# highest of the lowest values within 80 m of it (an opening, which removes anything narrower than 170 m and keeps the
# broad ground) and then averaged over 70 m. That leaves the knoll about 212 m at the graveyard, falling 13 m in 300 m to
# the north and 10 m in 400 m to the south, 4 to 7 m over the lane to the west: the shape Cruikshank gives it. The water
# is left as fetched. The fit runs once on the fetched grid and marks it `fitted`; to change it, fetch again.
WATER = 170.5  # the Niagara above the Falls reads 158 to 170 m, the gorge 96 to 100; the plain 175 and up
T = json.load(open(HERE + "terrain.json"))
COLS, SP = T["cols"], T["spacing"]; HALF = COLS * SP / 2
if not T.get("fitted"):
    def filt(a, R, f):  # f over a square 2R+1 cells across, of the cells that are not None; separable
        tmp, out = list(a), list(a)
        for r in range(COLS):
            row = a[r * COLS:(r + 1) * COLS]
            for c in range(COLS):
                v = [x for x in row[max(0, c - R):c + R + 1] if x is not None]; tmp[r * COLS + c] = f(v) if v else None
        for c in range(COLS):
            col = tmp[c::COLS]
            for r in range(COLS):
                v = [x for x in col[max(0, r - R):r + R + 1] if x is not None]; out[r * COLS + c] = f(v) if v else None
        return out
    land = [v if v > WATER else None for v in T["z"]]
    opened = filt(filt(land, 8, min), 8, max)
    opened = [None if l is None else (o if o is not None else l) for l, o in zip(land, opened)]
    smooth = filt(opened, 3, lambda v: sum(v) / len(v))
    T["z"] = [v if l is None else max(0.1, round(s, 2)) for v, l, s in zip(T["z"], land, smooth)]
    T["fitted"] = "land opened over 170 m and averaged over 70 m (battles/lundys-lane/make.py)"
    json.dump(T, open(HERE + "terrain.json", "w"), separators=(",", ":"))
def z(p):
    c, r = int((p[0] + HALF) / SP), int((HALF - p[1]) / SP)
    return T["z"][r * COLS + c] if 0 <= c < COLS and 0 <= r < COLS else 999

# ---- lines ----
J = P['junction']
BR_S = M(*NC(-950, 850)); BR_N = (BR_S[0] - 10, BR_S[1] + 120)  # the King's Bridge, as Chippawa draws it
BRIDGES = [(BR_S, BR_N)]  # dry over water
def wet(p): return z(p) <= WATER and not any(seg_dist(p, a, b) < 15 for a, b in BRIDGES)
def ashore(p): return not any(wet((p[0] + dx, p[1] + dy)) for dx, dy in ((0, 0), (15, 0), (-15, 0), (0, 15), (0, -15)))
def dry(p, reach=80):  # the nearest ground 15 m clear of the water within reach: the road keeps to the top of the bank
    if ashore(p): return p
    return min(((p[0] + dx, p[1] + dy) for dx in range(-reach, reach + 1, 10) for dy in range(-reach, reach + 1, 10) if ashore((p[0] + dx, p[1] + dy))), key=lambda q: math.dist(p, q))
def densify(pts, step=20): return [point(pts, s) for s in range(0, int(sum(math.dist(a, b) for a, b in zip(pts, pts[1:]))), step)] + [pts[-1]]
def on_land(pts): return [pts[0]] + [dry((round(x), round(y))) for x, y in densify(pts)[1:-1]] + [pts[-1]]
# The Portage (Queenston) road on today's Portage Road and Main Street, from the King's Bridge to the junction with the
# lane, then north toward Queenston. South of the bridge it is Chippawa's river road toward Street's Creek and the camp.
RIVER_RD = on_land([(3000, -1378)] + [M(*NC(x, y)) for x, y in ((-151, 688), (-551, 759), (-870, 857))] + [BR_S])
PORTAGE = on_land([BR_N] + [M(*v) for v in ((43.0625, -79.0530), (43.06158, -79.05766), (43.06331, -79.06393), (43.06530, -79.06959),
    (43.06657, -79.07321), (43.07060, -79.07834), (43.07290, -79.08021), (43.07464, -79.08120), (43.07713, -79.08143),
    (43.08001, -79.08227), (43.08484, -79.08939), (43.08627, -79.09133))] + [J, M(*N(-1500, 2300)), M(*N(-1413, 3000))])
ROAD = RIVER_RD + PORTAGE  # from the east edge to the north edge, over the bridge
LANE = [J, P['lane_drummond'], P['lane_dorchester'], M(*N(-3000, 1797))]
FERRY = [J, P['museum'], M(*N(-450, 1840))]
JESUP = [M(*N(*p)) for p in ((-1250, 1350), (-900, 1500), (-900, 1900), (-1480, 2050))]
SKINNER = [M(*N(-2100, 1810)), M(*N(-2100, 1300))]
FENCE = [(P['guns'][0] - 80, P['guns'][1] - 20), (P['guns'][0] + 80, P['guns'][1] - 20)]  # "within twenty yards" of the guns

# ---- ground ----
# Fields south of the lane from the Portage road west to Skinner's and east to the thickets, the orchard on the slope
# below the graveyard, and the grain north of the lane; the woods beyond, the belt Scott's brigade came through across
# the road, and the thickets east of it to the bank. The road south of the belt keeps a cleared margin for its farms.
FIELD_S = [(-2200, 1250), (-900, 1250), (-900, 1800), (-2200, 1800)]
FIELD_N = [(-2200, 1850), (-1300, 1850), (-1300, 2150), (-2200, 2150)]
ORCHARD = [(-1950, 1450), (-1450, 1450), (-1450, 1720), (-1950, 1720)]
LANE_SIDE = [(-3000, 1770), (-1300, 1770), (-1300, 1870), (-3000, 1870)]
def corridor(pts, w):  # a polygon w metres either side of a polyline
    L, R = [], []
    for i, p in enumerate(pts):
        a, b = pts[max(0, i - 1)], pts[min(len(pts) - 1, i + 1)]; t = unit((b[0] - a[0], b[1] - a[1]))
        L.append((round(p[0] - t[1] * w), round(p[1] + t[0] * w))); R.append((round(p[0] + t[1] * w), round(p[1] - t[0] * w)))
    return L + R[::-1]
ROADSIDE_S = corridor(stretch(ROAD, (3000, -1378), M(*N(-780, 880))), 70)
ROADSIDE_N = corridor(stretch(ROAD, J, (-1413, 3000)), 60)
FIELDS = [FIELD_S, FIELD_N]
features = [
    dict(type="road", name="the Portage road", pts=ROAD, **label_on(M(*N(-604, 460)), M(*N(-673, 780)), 45)),
    dict(type="road", name="the Queenston road", pts=stretch(ROAD, J, (-1413, 3000)), **label_on((-1480, 2500), (-1440, 2800), 45)),
    dict(type="road", name="Lundy's Lane", pts=LANE, **label_on((-2300, 1806), LANE[1], 30)),
    dict(type="road", name="the ferry road", pts=FERRY, **label_on((-900, 1829), FERRY[2], 30)),
    dict(type="road", name="Skinner's lane (about here)", pts=SKINNER, **label_on(SKINNER[1], SKINNER[0], 30)),
    dict(type="road", name="Jesup's track (about here)", pts=JESUP, **label_on(JESUP[1], JESUP[2], -35)),
    dict(type="fence", name="log fence (about here)", pts=FENCE, at=[FENCE[1][0] + 130, FENCE[1][1]]),
    dict(name="the church", at=[P['church'][0] - 60, P['church'][1] + 40]),
    dict(name="the graveyard", at=[P['graveyard'][0] - 60, P['graveyard'][1] - 90]),
    dict(name="the orchard", at=[-1700, 1500]),
    dict(name="the hollow (about here)", at=list(P['hollow'])),
    dict(name="Mrs. Wilson's tavern (about here)", at=[P['wilson'][0] + 60, P['wilson'][1] - 40]),
    dict(name="Table Rock", at=[P['table_rock'][0] - 200, P['table_rock'][1] - 20]),  # the brink reads as water
    dict(name="Horseshoe Falls", at=[P['horseshoe_w'][0] + 150, P['horseshoe_w'][1]]),
    dict(name="American Falls", at=[P['american_falls'][0] + 120, P['american_falls'][1]]),
    dict(name="Bridgewater mills", at=[P['mills'][0] - 250, P['mills'][1] - 120]),
    dict(name="Chippawa", at=[P['cummington'][0] + 60, P['cummington'][1] - 60]),
    dict(name="King's Bridge (about here)", at=[P['kings_bridge'][0] + 20, P['kings_bridge'][1] - 90]),
    dict(name="to Queenston, 10 km", at=[-1300, 2900]),
    dict(name="to DeCew's Falls and Twelve Mile Creek", at=[-2650, 1890]),
    dict(name="to Brown's camp", at=[2700, -1500]),
    dict(name="the woods", at=[-950, 1080]), dict(name="the thickets", at=[-650, 1600]),
    dict(name="Niagara River", **label_on((1500, -300), (2500, -700))),
    dict(name="Niagara gorge", **label_on((420, 2000), (780, 2600))),
    dict(name="Chippawa River", **label_on((900, -2350), (1400, -1900))),
]
WATER_NAMES = ("Niagara River", "Niagara gorge", "Chippawa River", "Horseshoe Falls", "American Falls")
for f in features:
    if "at" in f and f.get("name") not in WATER_NAMES: assert not wet(f["at"]), (f["name"], f["at"], "a label in the water")
for f in features:
    if f.get("type") == "road":
        for a, b in zip(f["pts"], f["pts"][1:]):
            for s in (i / 10 for i in range(11)): q = (a[0] + s * (b[0] - a[0]), a[1] + s * (b[1] - a[1])); assert not wet(q), (f["name"], q, "a road in the water")

# ---- order of battle: (id, side, short, name, commander, type, strength, extra) ----
OOB = [
    # Brown's Left Division: Scott's 1st Brigade, Ripley's 2nd, Porter's volunteers and the artillery
    ("r9", "american", "9th and 22nd", "9th and 22nd US Infantry (Scott's brigade)", "Col. Hugh Brady; Maj. Henry Leavenworth", "infantry", 450, {}),
    ("r11", "american", "11th", "11th US Infantry (Scott's brigade)", "Maj. John McNeil", "infantry", 315, {}),
    ("r25", "american", "25th", "25th US Infantry (Scott's brigade)", "Maj. Thomas Jesup", "infantry", 315, {}),
    ("towson", "american", "Towson", "Towson's company, US Artillery: two 6-pounders and a 5.5-inch howitzer", "Capt. Nathan Towson", "artillery", 90, dict(guns=3)),
    ("harris", "american", "Harris", "Harris's troop, US Light Dragoons", "Capt. Samuel Harris", "cavalry", 70, {}),
    ("r1", "american", "1st", "1st US Infantry (Ripley's brigade)", "Lt. Col. Robert Nicholas", "infantry", 150, {}),
    ("r21", "american", "21st", "21st US Infantry (Ripley's brigade)", "Col. James Miller", "infantry", 432, {}),
    ("r23", "american", "23rd", "23rd US Infantry (Ripley's brigade)", "Maj. Daniel McFarland; Brig. Gen. Eleazer Ripley", "infantry", 300, {}),
    ("ritchie", "american", "Ritchie and Biddle", "Ritchie's and Biddle's companies, US Artillery", "Maj. Jacob Hindman; Capts. John Ritchie and Thomas Biddle", "artillery", 110, dict(guns=6)),
    ("porter", "american", "Porter", "Porter's brigade: New York and Pennsylvania volunteers and Canadian Volunteers", "Brig. Gen. Peter B. Porter", "militia", 300, {}),
    # Drummond's Right Division. Pearson's light brigade, on the hill from the morning
    ("glengarry", "british", "Glengarry", "Glengarry Light Infantry", "Lt. Col. Francis Battersby", "light_infantry", 376, {}),
    ("incmil", "british", "Incorporated Militia", "Incorporated Militia of Upper Canada", "Lt. Col. William Robinson", "militia", 336, {}),
    ("k8lc", "british", "King's light coy", "Detachment of the 8th (King's) Foot", "Capt. Campbell", "light_infantry", 80, {}),
    ("ld19", "british", "19th Dragoons", "19th Light Dragoons, Lisle's troop", "Maj. Robert Lisle", "cavalry", 50, {}),
    ("pld", "british", "Provincial Dragoons", "Provincial Light Dragoons", "Capt. William Hamilton Merritt", "cavalry", 30, {}),
    ("parry", "british", "1st Militia Bde", "1st Militia Brigade: 1st, 2nd, 4th and 5th Lincoln and 2nd York", "Lt. Col. Love Parry", "militia", 300, dict(loose=True)),
    ("norton", "british", "Mohawks", "Mohawk warriors", "John Norton", "riflemen", 50, dict(loose=True)),
    ("tomkins", "british", "Royal Artillery", "Royal Artillery: two 6-pounders and a 5.5-inch howitzer, with Congreve rockets", "Lt. Tomkins; Capt. James Mackonochie", "artillery", 35, dict(guns=3)),
    # Drummond's column from Queenston, Morrison's force
    ("ra24", "british", "24-pounders", "Royal Artillery: two brass 24-pounders", "Capt. James Mackonochie", "artillery", 25, dict(guns=2)),
    ("r89", "british", "89th", "2nd battalion, 89th Foot", "Lt. Col. Joseph Morrison", "infantry", 425, {}),
    ("royalsdet", "british", "Royal Scots det.", "Detachment, 1st (Royal Scots) Foot", "Capt. Brereton", "infantry", 171, {}),
    ("lc41", "british", "41st light coy", "Light company, 41st Foot", "Capt. Glew", "light_infantry", 80, {}),
    # Colonel Hercules Scott's column from Twelve Mile Creek
    ("r103", "british", "103rd", "103rd Foot, seven companies", "Col. Hercules Scott", "infantry", 635, {}),
    ("k8", "british", "King's", "8th (King's) Foot, headquarters wing", "Maj. Thomas Evans", "infantry", 300, {}),
    ("r104", "british", "104th flank coys", "Flank companies, 104th Foot", "", "infantry", 100, {}),
    ("royals", "british", "Royal Scots", "1st (Royal Scots) Foot, headquarters wing", "Lt. Col. John Gordon", "infantry", 400, {}),
    ("hamilton", "british", "2nd Militia Bde", "2nd Militia Brigade", "Lt. Col. Hamilton", "militia", 250, {}),
]
BASE = {row[0]: row for row in OOB}

# ---- the clock: 25 and 26 July 1814, local mean time ----
UTC = dt.timezone.utc
T0 = dt.datetime(1814, 7, 25, tzinfo=UTC)
def A(hm): return f"1814-07-25 {hm}"
def B(hm): return f"1814-07-26 {hm}"
def sec(t): return (dt.datetime.strptime(t, "%Y-%m-%d %H:%M:%S" if t.count(":") == 2 else "%Y-%m-%d %H:%M").replace(tzinfo=UTC) - T0).total_seconds()
def fmt(s): s = round(s); return (T0 + dt.timedelta(seconds=s)).strftime("%Y-%m-%d %H:%M" + (":%S" if s % 60 else ""))
def plus(t, mins): return fmt(sec(t) + mins * 60)
START, END = A("06:00"), B("12:00")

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
def last(id): k = KEYS[id][-1]; return (k["x"], k["y"])
def at(id, t, **kw): keys(id, [K(t, last(id), **kw)])  # a change in place
def appear(id, t, p, h, state="line", **kw): keys(id, [K(t, p, h=h, state=state, **kw)])

PACE = 4  # km/h, a column of foot on the road
def walk(t0, pts, state="column", kmh=PACE):  # keys along a path at a marching pace
    pts = [p for i, p in enumerate(pts) if i == 0 or math.dist(p, pts[i - 1]) > 5]
    t, out = sec(t0), []
    for i, p in enumerate(pts):
        if i: t += math.dist(pts[i - 1], p) / (kmh / 3.6)
        out.append(K(fmt(t), p, h=heading(p, pts[i + 1]) if i + 1 < len(pts) else heading(pts[i - 1], p), **(dict(state=state) if i == 0 else {})))
    return out
def hold_until(id, t0):  # stand until the minute before t0, then turn and go
    if sec(t0) - sec(KEYS[id][-1]["t"]) > 120: at(id, plus(t0, -1))
def move(id, t0, pts, h=None, state="line", moving="column", kmh=PACE):  # from where it stands along pts at a pace; returns the arrival time
    hold_until(id, t0)
    ks = walk(t0, [last(id)] + pts, moving, kmh); ks[-1]["state"] = state
    if h is not None: ks[-1]["h"] = h
    keys(id, ks); return ks[-1]["t"]
def go(id, t0, t1, pts, h=None, state="line", moving="column"):  # from where it stands along pts, arriving at t1
    hold_until(id, t0)
    pts = [last(id)] + pts; pts = [p for i, p in enumerate(pts) if i == 0 or math.dist(p, pts[i - 1]) > 5]; d = [0]
    if len(pts) == 1: return at(id, t1, state=state, **({"h": h} if h is not None else {}))  # already there
    for a, b in zip(pts, pts[1:]): d.append(d[-1] + math.dist(a, b))
    ks = [K(fmt(sec(t0) + (sec(t1) - sec(t0)) * d[i] / d[-1]), p, h=heading(p, pts[i + 1]) if i + 1 < len(pts) else heading(pts[i - 1], p)) for i, p in enumerate(pts)]
    ks[0]["state"] = moving; ks[-1]["state"] = state
    if h is not None: ks[-1]["h"] = h
    keys(id, ks)
def lose(id, t, n): at(id, t, strength=carried(id, "strength") - n)
def hide(id, t): at(id, t, state="hidden")
def road(a, b): return stretch(ROAD, a, b)
def rd(y): return min((p for p in densify(ROAD, 10)), key=lambda p: abs(p[1] - y) + (0 if p[1] > -1300 else 1e9))  # the road where it crosses y
EAST, NORTH, WEST = ROAD[0], ROAD[-1], LANE[-1]  # where the roads leave the map: to Brown's camp, to Queenston, to DeCew's

# Where each unit stands on the hill once the light brigade has taken it, facing south down the Portage road: the guns
# among the graves on the summit, the Glengarrys on the right in the orchards, Parry's militia and Norton's warriors
# beyond them, the Incorporated Militia and the King's light company on the left of the road, the 19th behind the left.
HILL = dict(
    tomkins=((P['guns'][0] - 40, P['guns'][1] + 5), 175), glengarry=((-2050, 1640), 180), parry=((-2450, 1700), 180),
    norton=((-2780, 1640), 180), incmil=((-1330, 1700), 200), k8lc=((-1215, 1645), 200), ld19=((-1490, 2250), 180),
)
for n, id in enumerate(("glengarry", "incmil", "k8lc", "tomkins", "parry", "norton")): appear(id, START, (NORTH[0], NORTH[1] - 60 * n), 180, "column")
appear("ld19", START, rd(-20), 200, "line"); appear("pld", START, rd(-800), 140, "line")

AMERICANS = [row[0] for row in OOB if row[1] == "american"]
for id in AMERICANS + ["royals", "r103", "k8", "r104", "hamilton", "r89", "royalsdet", "lc41", "ra24"]: appear(id, START, EAST if BASE[id][1] == "american" else NORTH, 0, "hidden")
def to_hill(id):  # down the Queenston road to the junction, then along the lane for the right of the line
    p, _ = HILL[id]; pts = road(last(id), J)
    return pts + ([P['lane_drummond'], (p[0], 1800)] if p[0] < -1950 else []) + [p]

# ---- the morning: Pearson's light brigade down the Queenston road; by seven it holds the high ground at the lane.
# The dragoons are out ahead at Bridgewater, and toward the Chippawa camp. At eight they fall back on the lane and
# leave a picket at Mrs. Wilson's tavern ----
for n, id in enumerate(("glengarry", "incmil", "k8lc", "tomkins", "parry", "norton")):
    go(id, plus(A("06:10"), 3 * n), plus(A("06:45"), 3 * n), to_hill(id), HILL[id][1])
WILSON = rd(760)
move("ld19", A("08:00"), road(last("ld19"), J) + [HILL["ld19"][0]], HILL["ld19"][1], kmh=8)
go("pld", A("07:47"), A("08:01"), road(last("pld"), WILSON), 150)

# ---- four o'clock: Scott's brigade from the camp over the King's Bridge up the Portage road for Queenston, Harris's
# dragoons ahead. At five they drive in the picket at Mrs. Wilson's. The column halts short of the wood while Scott
# reports the enemy in force (the halt is inferred), and Riall orders the light brigade back ----
COL = dict(harris=("16:00", 870), towson=("16:03", 720), r9=("16:05", 600), r11=("16:09", 450), r25=("16:12", 300))
for id, (t, y) in COL.items():
    appear(id, A(t), EAST, 270, "column"); move(id, A(t), road(EAST, rd(y)), state="column", kmh=4.5 if id != "harris" else 5)
move("pld", A("17:02"), road(WILSON, J) + [(-1450, 2200)], 180, kmh=10)
for id in ("glengarry", "incmil", "k8lc", "parry", "norton", "tomkins"):  # a few hundred metres up the road and the lane
    p = HILL[id][0]; go(id, A("17:15"), A("18:04"), [(p[0], p[1] + 380)], 180, "line", "retreat")

# ---- towards six: Drummond meets Morrison's column on the Queenston road and brings it on. He countermands the retreat
# and forms the line: the guns on the summit, the 89th, the Royals detachment and the 41st light company in the rear of
# the hill, the Glengarry on the right, the Incorporated Militia and the King's on the left of the road ----
BEHIND = dict(r89=(-1600, 1910), royalsdet=(-1780, 1905), lc41=(-1960, 1915), ra24=(-1700, 1748))
for n, id in enumerate(("ra24", "r89", "royalsdet", "lc41")):
    t = plus(A("17:54"), 3 * n); appear(id, t, NORTH, 180, "column")
    move(id, t, road(NORTH, J) + [BEHIND[id]], 180, kmh=5)
for id in ("glengarry", "incmil", "k8lc", "parry", "norton", "tomkins"):
    go(id, A("18:04:30" if id == "tomkins" else "18:05"), A("18:08:30" if id == "tomkins" else "18:14"), [HILL[id][0]], HILL[id][1])
at("tomkins", A("18:45"), state="firing"); at("ra24", A("18:45"), state="firing")

# ---- between six and seven: Scott clears the wood. The 9th, 11th and 22nd deploy in the fields on the left of the
# road, the 25th on the right; Towson unlimbers on the highway ----
DEPLOY = dict(r9=((-1680, 1330), 15), r11=((-1420, 1320), 5), towson=(rd(1330), 315), r25=((-1140, 1370), 345), harris=(rd(1080), 330))
for id, t in (("harris", "18:26"), ("towson", "18:42:50"), ("r9", "18:30:40"), ("r11", "18:33"), ("r25", "18:35")):
    p, h = DEPLOY[id]; t = A(t)
    move(id, t, road(last(id), rd(min(p[1], 1250))) + [p], h, "line", kmh=5)
for id in ("r9", "r11", "towson"): at(id, A("19:00"), state="firing")
for id in ("glengarry", "incmil", "k8lc"): at(id, A("19:00"), state="firing")

# ---- the attack on the hill: the 11th and 22nd straight at it, the 9th round the left. A shell blows up one of
# Towson's ammunition wagons ----
go("r11", A("19:15"), A("19:30"), [(-1440, 1540)], 345, "firing", "line")
go("r9", A("19:15"), A("19:35"), [(-1900, 1520)], 20, "firing", "line")
lose("towson", A("19:23"), 12)
for id, n in (("r9", 90), ("r11", 45), ("glengarry", 20), ("incmil", 25), ("k8lc", 5)): lose(id, A("19:40"), n)

# ---- Jesup's 25th through the thickets to the interval by the bank, into the Incorporated Militia's flank and onto
# the Queenston road behind the British left. Riall is taken on the road; Lisle's dragoons run to Muddy Run ----
go("r25", A("19:57"), A("20:04"), [JESUP[1], (-900, 1720)], 270, "firing", "column")
lose("r25", A("20:05"), 30); lose("incmil", A("20:05"), 50); lose("k8lc", A("20:05"), 10)
for id, p in (("incmil", (-1480, 2140)), ("k8lc", (-1380, 2160))): go(id, A("20:05:30"), A("20:15"), [p], 180, "line", "retreat")
go("r25", A("20:06:30"), A("20:16"), [(-1000, 1950), (-1420, 2050)], 270, "firing", "line")
move("ld19", A("20:08"), road(last("ld19"), NORTH), kmh=12, moving="rout", state="rout"); hide("ld19", plus(KEYS["ld19"][-1]["t"], 1))
go("pld", A("20:08"), A("20:20"), [(-1720, 2230)], 140, "line", "retreat"); lose("pld", A("20:21"), 3)
go("r89", A("20:12"), A("20:20"), [(-1570, 1960)], 95, "firing", "line")  # its left thrown back to face the road
lose("r25", A("20:30"), 40); lose("r89", A("20:30"), 20); lose("incmil", A("20:30"), 50)
go("r25", A("20:35"), A("20:55"), [(-1000, 1950), (-1000, 1720)], 270, "line", "column")
go("r89", A("20:45"), A("20:50"), [BEHIND["r89"]], 180)

# ---- half past eight: the 11th and 22nd go to pieces; the 9th alone keeps its formation ----
lose("r9", A("20:25"), 110); lose("r11", A("20:25"), 65)
go("r11", A("20:31"), A("20:48"), [(-1350, 1220)], 200, "line", "rout"); at("r11", A("20:55"), h=345)
for id in ("r9", "towson", "glengarry", "k8lc"): at(id, A("20:35"), state="line")
lose("towson", A("20:36"), 8); lose("glengarry", A("20:36"), 15)

# ---- nine o'clock: Ripley's and Porter's brigades and Hindman's guns come up the road, Brown last with the reserve;
# Colonel Scott's column comes in along the lane from the west and forms a second line in rear of Lundy's Lane ----
HOLLOW = dict(r23=(-1290, 1460), r21=(-1420, 1420), r1=(-1560, 1390), ritchie=rd(1300), porter=(-1720, 1340))
for n, id in enumerate(("r23", "r1", "r21", "ritchie", "porter")):
    t = plus(A("19:00"), 4 * n); appear(id, t, EAST, 270, "column")
    go(id, t, plus(A("20:58"), 3 * n), road(EAST, rd(1250)) + [HOLLOW[id]], 330, "column")
LINE2 = dict(r103=(-1880, 2030), k8=(-2070, 2010), r104=(-1970, 2100), royals=(-2260, 1990), hamilton=(-2180, 2130))
for n, id in enumerate(("r103", "k8", "r104", "royals", "hamilton")):
    t = plus(A("20:52"), 4 * n); appear(id, t, WEST, 90, "column")
    move(id, t, [(-2450, 1802), (LINE2[id][0], 1950), LINE2[id]], 180, kmh=4.5)
for id, p in (("glengarry", (-2450, 1960)), ("parry", (-2760, 1960)), ("norton", (-2700, 2110))): go(id, A("21:10"), A("21:25"), [p], 180, "line", "retreat")

# ---- Miller's 21st up through the dark from the hollow to the log fence; one volley, then the battery. The 1st gives
# way, the 23rd lost heavily, Porter on their left, the 25th in the thickets on the right ----
at("r21", A("21:31"), state="line")
go("r21", A("21:32"), A("21:37"), [(FENCE[0][0] + 80, FENCE[0][1] - 10)], 320, "line", "line")
at("r21", A("21:37:30"), state="firing")
go("r21", A("21:38"), A("21:40"), [(-1745, 1830)], 0, "firing", "charge")
for id, n in (("tomkins", 12), ("ra24", 10)): at(id, A("21:40"), state="surrender", strength=carried(id, "strength") - n)
lose("r21", A("21:41"), 25)
go("r23", A("21:38"), A("21:44:30"), [(-1590, 1800)], 0, "firing", "line")
go("r1", A("21:36"), A("21:43"), [(-1950, 1770)], 355, "firing", "line")
lose("r1", A("21:44"), 20); go("r1", A("21:45"), A("21:50"), [(-1920, 1560)], 180, "line", "retreat"); at("r1", A("21:51"), h=355)
go("r1", A("21:52"), A("21:59"), [(-1960, 1770)], 355, "line", "line")
go("porter", A("21:36"), A("21:52"), [(-2180, 1730)], 345, "firing", "line")
go("ritchie", A("21:42"), A("21:56"), [(-1660, 1700)], 0, "line", "column")
for id, p in (("r89", (-1560, 2010)), ("royalsdet", (-1720, 2040)), ("lc41", (-1720, 2120))): go(id, A("21:41"), A("21:50"), [p], 180, "line", "retreat")
lose("r23", A("21:45"), 45); lose("r89", A("21:51"), 40); lose("royalsdet", A("21:51"), 15)
for id, p in (("r9", (-1840, 1590)), ("r11", (-1600, 1620)), ("towson", (-1480, 1650))): go(id, A("21:42"), A("21:57"), [p], 0, "line", "column")

# ---- about ten, by moonlight: the first counterattack, in the darkness straight at the centre; the lines twenty
# yards apart; repelled ----
FRONT = ("r103", "r89", "k8", "royalsdet", "royals")
REFORM = dict(LINE2, r89=(-1560, 2010), royalsdet=(-1720, 2040))
for id in FRONT: go(id, A("22:06" if id == "r103" else "22:00"), A("22:11" if id == "r103" else "22:05"), [(last(id)[0], 1895 if id != "royals" else 1880)], 180, "firing", "charge")
for id in ("r21", "r23", "r1", "porter", "ritchie"): at(id, A("22:00"), state="firing")
for id, n in (("r89", 60), ("k8", 30), ("royalsdet", 20), ("royals", 35)): lose(id, A("22:05:10"), n)
for id, n in (("r103", 25), ("r21", 25), ("r23", 30), ("r1", 13), ("porter", 25), ("ritchie", 10)): lose(id, A("22:13"), n)
for id in FRONT: go(id, A("22:14" if id == "r103" else "22:05:20"), A("22:24" if id == "r103" else "22:15"), [REFORM[id]], 180, "line", "retreat")

# ---- after half past ten: the second attack. Scott leads about 250 men past the guns; the 89th is repulsed at
# about twenty paces, Ripley's men fire into Scott's column from behind, and it breaks. Scott and Brown are wounded ----
for id in FRONT: go(id, A("22:45"), A("22:50" if id == "r89" else "22:51"), [(last(id)[0], 1935)], 180, "firing", "charge")
go("r9", A("22:44"), A("22:52"), [(-1680, 1880)], 10, "charge", "charge"); go("r11", A("22:44"), A("22:52"), [(-1580, 1880)], 10, "charge", "charge")
lose("r89", A("22:50:30"), 70); go("r89", A("22:51"), A("23:00"), [REFORM["r89"]], 180, "line", "retreat")
lose("r9", A("22:53"), 40); lose("r11", A("22:53"), 20)
go("r9", A("22:54"), A("23:07"), [(-1850, 1580)], 180, "line", "rout"); go("r11", A("22:54"), A("23:07"), [(-1600, 1600)], 180, "line", "rout")
for id, n in (("r103", 20), ("k8", 25), ("royals", 40), ("r21", 25), ("r23", 14), ("porter", 15), ("ritchie", 8)): lose(id, A("22:56"), n)
go("r103", A("22:57"), A("23:05"), [(-1830, 2160)], 180, "line", "rout"); go("r103", A("23:15"), A("23:25"), [LINE2["r103"]], 180)
for id in ("k8", "royalsdet", "royals"): go(id, A("22:57"), A("23:07"), [REFORM[id]], 180, "line", "retreat")
for id in ("r21", "r23", "r1", "porter"): at(id, A("23:10"), state="line")

# ---- almost midnight: the last attack, headed by Glew's light company of the 41st, reaches the summit and recovers
# the guns ----
go("lc41", A("23:45"), A("23:52"), [(-1720, 1850)], 180, "firing", "charge")
for id in FRONT: go(id, A("23:45"), A("23:52"), [(last(id)[0], 1900)], 180, "firing", "charge")
for id in ("r21", "r23", "r1", "porter", "ritchie"): at(id, A("23:45"), state="firing")
for id, n in (("lc41", 37), ("r89", 64), ("r103", 15), ("k8", 15), ("royalsdet", 25), ("royals", 37), ("r21", 29), ("r23", 0), ("porter", 26), ("ritchie", 8)):
    if n: lose(id, A("23:52"), n)
for id, p in (("r21", (-1745, 1700)), ("r23", (-1580, 1700)), ("r1", (-1950, 1650)), ("porter", (-2150, 1630)), ("ritchie", (-1650, 1620))):
    go(id, A("23:53"), B("00:02"), [p], carried(id, "h"), "firing", "line")
for id in ("tomkins", "ra24"): at(id, A("23:53"), state="line")
go("lc41", B("00:00"), B("00:05"), [(-1740, 1805)], 180, "line", "charge")

# ---- twelve o'clock: Brown, exhausted by loss of blood, hands over to Ripley, who withdraws to the camp beyond the
# Chippawa under desultory firing. The captured 24-pounders are left on the hill for want of horses ----
HOME = ("r21", "r23", "r1", "porter", "ritchie", "r25", "r9", "r11", "towson", "harris")
for n, id in enumerate(HOME):
    t = move(id, plus(B("00:05"), 3 * n), [rd(1500 - 60 * n)], 150, "column", "retreat" if n < 5 else "column", kmh=4)
    move(id, plus(t, 1), road(last(id), EAST), state="column", kmh=4.5); hide(id, plus(KEYS[id][-1]["t"], 1))
for id in ("r103", "r89", "k8", "royalsdet", "royals"): at(id, B("00:03"), state="line")
for id, p in (("r89", (-1560, 1880)), ("r103", (-1880, 1890)), ("royalsdet", (-1720, 1900)), ("k8", (-2070, 1880)), ("royals", (-2260, 1870)), ("lc41", (-1720, 1830))):
    go(id, B("00:20"), B("00:30"), [p], 180)

# ---- 26 July, nearly nine in the morning: Ripley comes back over the Chippawa with about 1,200 men, finds the hill held
# in force, and retires, destroying the bridge behind him ----
BACK = dict(r21=-30, r23=60, r1=150, r25=230, r9=310, r11=390)
for n, id in enumerate(BACK):
    t = plus(B("07:10"), 4 * n); appear(id, t, EAST, 270, "column")
    move(id, t, road(EAST, rd(BACK[id] + 300)) + [rd(BACK[id] + 450)], state="column", kmh=4.5)
for n, id in enumerate(BACK):  # in line across the fields short of the wood, facing the hill
    go(id, plus(B("08:52"), n), B("09:05"), [(-650 - 110 * n, 620 + 15 * n)], 330)
for n, id in enumerate(BACK):
    t = plus(B("10:24"), 3 * n); move(id, t, road(last(id), EAST), state="column", kmh=4.5); hide(id, plus(KEYS[id][-1]["t"], 1))

assert set(KEYS) == set(BASE), set(KEYS) ^ set(BASE)
for id in KEYS:
    if carried(id, "state") != "hidden" and sec(KEYS[id][-1]["t"]) < sec(END): at(id, END)

# ---- assemble and check ----
units = []
TOP = {"infantry": 6, "light_infantry": 6, "militia": 6, "riflemen": 6, "artillery": 6, "cavalry": 15}  # km/h, the fastest any leg may go
for id, side, short, name, commander, type, strength, extra in OOB:
    if id not in KEYS: continue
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
        for f in (i / 20 for i in range(1, 20)):
            q = (a["x"] + f * (b["x"] - a["x"]), a["y"] + f * (b["y"] - a["y"]))
            assert not wet(q), (id, a["t"], b["t"], q, "a leg through the water")
    state = None
    for k in ks:
        state = k.get("state", state)
        assert state == "hidden" or not wet((k["x"], k["y"])), (id, k["t"], (k["x"], k["y"]), "afloat")
    units.append(dict(id=id, side=side, name=name, short=short, commander=commander, type=type, strength=strength, keys=ks, **extra))
MILLS_SMOKE = dry(P['mills'], 300)
assert not wet(MILLS_SMOKE)
features.append(dict(type="smoke", at=list(MILLS_SMOKE), rate=5, spread=350, **{"from": B("10:50")}))

# ---- chapters: (time, title, text, camera centre, metres across, playback speed, when) ----
# `when` holds a clock time the sources record, or a phrase; without one the card gives the nearest hour.
CHAPTERS = [
    (START, "The Niagara, July 1814", "Brown's army crossed the Niagara on 3 July and took Fort Erie. On the 5th it beat Riall at Chippawa, about 7 km south-east of here, then moved up to Fort George, and by the 24th it was back in camp on the plain between Street's Creek and the Chippawa. At midnight Pearson got orders to advance with the light brigade. Merritt reached Lundy's Lane with part of his troop at three in the morning and went on as far as Bridgewater; a few dragoons rode on to the Falls to look at the camp at Chippawa. By nightfall the two armies will be fighting for the hill at Lundy's Lane and the guns on it. Who holds that hill when the firing stops is the question.", [-1100, 1400], 4400, 60, None),
    (A("07:00"), "The high ground", "By seven Pearson's light brigade, about 800 of all ranks, has taken the high ground at Lundy's Lane. The lane leaves the Queenston road almost at a right angle and runs west past a meeting-house on the highest point of the rise, with the graveyard beside it. A young orchard covers the slope below the graveyard to the Portage road. Two six-pounders stand near the church.", [-1750, 1750], 1400, 30, "by seven o'clock"),
    (A("08:00"), "A picket at Mrs. Wilson's", "At eight, Merritt writes, they fall back on Lundy's Lane, leaving an advanced picket at Mrs. Wilson's, a small tavern near Table Rock. Drummond, who sailed from York in the schooner Netley on the evening of the 24th, reached the mouth of the river at daybreak and sent Tucker along the other bank toward Lewiston.", [-1150, 1250], 2800, 60, "at 8 o'clock"),
    (A("12:00"), "Lewiston", "About noon Tucker's column takes Lewiston, on the American bank, and drives out the garrison. Swift, posted at Lewiston, sends Brown an express: the enemy is in force at Queenston, and four ships lie off Fort Niagara. Captain Denman then reports the enemy landing at Lewiston, and the stores at Schlosser in danger. In the course of the morning Riall rode forward to join Pearson, and directed the advance of Colonel Hercules Scott's brigade and part of the reserve.", [0, 0], 6000, 600, "about noon"),
    (A("16:00"), "For Queenston", "At four Brown orders Scott to march on Queenston, and to report at once if he meets the enemy in force. The brigade, about 1,080 men, is on the road over the King's Bridge in less than thirty minutes after dinner, with Towson's guns and Harris's dragoons, meaning to make no halt short of Queenston.", [1900, -1000], 2600, 60, "at four o'clock"),
    (A("17:00"), "Mrs. Wilson's", "At five the British see the Americans coming, and the advance picket is driven in. At Mrs. Wilson's the British officers come out, mount their horses and ride off as Scott comes up. Riall orders the militia and the light brigade to retreat; the main army, Merritt writes, is several miles in the rear.", [-800, 900], 1800, 60, "at 5 o'clock"),
    (A("18:00"), "Drummond", "Towards six a dragoon meets Drummond on the road from Queenston with Riall's message. Drummond pushes on to the head of Morrison's column, just as it reaches the road toward the Beaver Dam at Lundy's Lane, and orders the guns up. He finds the light brigade retiring, countermands it and forms his line: the guns on the summit of the hill, his two brass 24-pounders a little in front of the centre; the 89th, the Royal Scots detachment and the 41st light company in the rear of the hill; the Glengarry on the right; the Incorporated Militia and the King's on the left of the great road, the dragoons in rear of the left.", [-1750, 1950], 1500, 30, "towards six o'clock"),
    (A("18:45"), "Out of the wood", "Scott passes the wood. The 9th, 11th and 22nd deploy in the fields on the left of the road and the 25th on the right, and Towson's guns unlimber on the highway. The sun is about half an hour high, Cruikshank writes, between six and seven, when Scott begins the engagement; the witnesses put the first shots anywhere from six to a quarter past seven.", [-1450, 1450], 1300, 20, "between six and seven"),
    (A("19:15"), "The attack on the hill", "Scott sends the 11th and 22nd straight at the hill and the 9th and 25th round its flanks. The Glengarry and the Incorporated Militia, 700 strong by Merritt's count, take the first fire. A shell from the British battery strikes one of Towson's ammunition wagons, which blows up. The sun sets at half past seven.", [-1600, 1600], 1200, 30, None),
    (A("20:00"), "Riall taken", "Jesup's 25th makes a wide circuit through the undergrowth, hidden by the thickets, and enters the gap of more than two hundred yards between the British left and the bank. It strikes the Incorporated Militia in the flank and holds the Queenston road behind the British left. Drummond's aide Loring is taken, then Riall, badly wounded in the shoulder, as he comes back along the road. Lisle's dragoons fall back a mile and a half, to Muddy Run. It is getting dark: at twenty yards, Merritt writes, friends cannot be told from enemies.", [-1250, 1900], 1400, 20, None),
    (A("20:30"), "To pieces", "The musketry goes on until half past eight. The 11th and 22nd go entirely to pieces, and the 9th alone keeps its formation. Scott's brigade has borne the brunt for an hour and a half; by nine it is down from about 1,000 men to 600. The British guns fire on from the summit.", [-1500, 1500], 1300, 30, "half-past eight"),
    (A("21:00"), "Nine o'clock", "About nine there is a lull. Ripley's and Porter's brigades come up the road to reinforce Scott, and Brown comes up last with the reserve. At the same hour the head of Colonel Hercules Scott's column, fourteen miles from Twelve Mile Creek under a burning sun, comes in view on the extreme right along the lane, and forms a second line in rear of Lundy's Lane. Porter put the men he carried into the field at less than 300.", [-1900, 1700], 2200, 30, "nine o'clock"),
    (A("21:30"), "I'll try, Sir", "Ripley's brigade forms in the hollow, hidden by the dark. 'I'll try, Sir,' says Miller. His 21st, short of three hundred men by his own count, advances silently in line up a ravine screened by the church and thickets to a stout log fence within twenty yards of the guns, fires one volley and rushes the battery. It carries the height and the cannon. The 1st gives way under point-blank fire and retires in disorder, then re-forms; the 23rd advances with admirable firmness and loses heavily, McFarland killed. Porter is on their left, the 25th in the thickets on the right.", [-1700, 1680], 1500, 20, "after nine"),
    (A("22:00"), "By moonlight", "'It was then evening, but moonlight,' Miller writes; the moon is up, but its light is faint and uncertain through drifting smoke and dust. Drummond's first counterattack is repelled with heavy loss. The 103rd marches in the darkness straight into the centre of the American position, and the lines are scarcely ever more than twenty yards apart.", [-1850, 1880], 1200, 20, "about ten o'clock"),
    (A("22:45"), "Scott's last charge", "The artillery goes on until half past ten, Allen writes, and then comes a charge. Scott leads a column of about 250 men past the guns. The 89th is repulsed at about twenty paces; Ripley's men fire into the column's rear, and it breaks. Scott is wounded by a musket ball that fractures his shoulder, and about the same time Brown takes a flesh wound in the thigh.", [-1650, 1850], 1100, 20, "after half-past ten"),
    (A("23:45"), "Almost midnight", "When it is almost midnight the last attack, headed by the light company of the 41st under Captain Glew, reaches the summit and recovers the guns. The Americans could not take them off: Dr Bull saw 60 to 70 horses lying near Miller's captured battery.", [-1750, 1830], 1100, 20, "almost midnight"),
    (B("00:15"), "Back to camp", "The Americans hold the ground until twelve, Allen writes, then fall back to their camp, more than two miles. Brown, exhausted by loss of blood, hands over to Ripley, who withdraws under cover of desultory firing. The British take an American field-piece and throw themselves down to rest among the dead and dying. The moon sets soon after midnight.", [-1300, 1300], 2400, 120, "twelve o'clock at night"),
    (B("09:00"), "Ripley comes back", "Brown ordered Ripley to meet and beat the enemy if he appeared at dawn; the order was not executed. In the morning Ripley comes back over the Chippawa with about 1,200 men to bury the dead and recover the wounded, and finds the field occupied in force by his antagonist.", [-950, 900], 1700, 60, "nearly 9 AM"),
    (B("11:00"), "The bridge and the mills", "Ripley retires, destroying the bridge behind him. The British return counts 84 killed, 559 wounded and 193 missing; the American return 171 killed, 572 wounded and 117 missing. It is the bloodiest battle of the war. The Americans set fire to Street's Mills and burn the mills at Bridgewater, and by noon they have left the field. Brown's army carried the hill and its guns and did not keep them; that night it reaches Fort Erie and entrenches.", [900, -700], 3600, 60, None),
]
# Each chapter as the narrator speaks it (docs/specs/narration.md, Period scripts): the same facts in the prose of an
# officer's letter or dispatch of 1814, numbers written as they are said.
# Chapters whose line waits for the line before to end, so it is not cut off (docs/specs/narration.md, The line and
# its chapter). Their title and caption wait with it; the map does not.
JOINED = set()

NARRATION = {
    "The Niagara, July 1814": "Brown's army had beaten Riall at Chippawa upon the fifth of July, and lay again in camp upon the plain by the Chippawa. Some two miles to the north, by the Falls of Niagara, Lundy's Lane left the Queenston road and ran west over a low hill, past a meeting-house and its graveyard upon the highest point of the rise. At midnight Pearson's light brigade received orders to advance; and before the next night was out, the two armies would be fighting for that hill, and for the guns upon it.",
    "The high ground": "By seven o'clock Pearson's light brigade held the hill.",
    "A picket at Mrs. Wilson's": "Merritt's dragoons left a picket at Mrs. Wilson's, a small tavern near Table Rock. Drummond, who had sailed from York in the schooner Netley, reached the mouth of the river at daybreak, and sent Tucker along the other bank toward Lewiston.",
    "Lewiston": "About noon Tucker's column took Lewiston, upon the American bank.",
    "For Queenston": "Swift sent Brown word from Lewiston that the British were in force at Queenston, and four of their ships lay off Fort Niagara; and then Captain Denman reported the stores at Schlosser in danger. At four o'clock Brown ordered Scott to march upon Queenston with his brigade, about one thousand and eighty men, and to report at once should he meet the British in force.",
    "Mrs. Wilson's": "At five o'clock Scott came up to Mrs. Wilson's, and the British officers there mounted their horses and rode off. Riall, with only the light brigade and the militia at hand, and the main army several miles in the rear, ordered a retreat.",
    "Drummond": "Towards six a dragoon met Drummond upon the road from Queenston with Riall's message. Drummond pushed on to the head of Morrison's column, found the light brigade retiring, and countermanded the order. He planted his guns upon the summit of the hill, the two brass twenty-four-pounders a little in front of the centre, and formed his line about them. The hill that Riall had been about to give up was to be held.",
    "Out of the wood": "Scott passed the wood, and deployed his regiments in the fields upon either side of the road, with Towson's guns upon the highway. The sun was about half an hour high when he began the engagement. He had marched for Queenston; he found Drummond's line and guns upon the hill before him.",
    "The attack on the hill": "Scott sent the Eleventh and the Twenty-second straight at the hill, and the Ninth and the Twenty-fifth round its flanks. The Glengarry and the Incorporated Militia took the first fire. A shell from the British battery struck one of Towson's ammunition wagons, which blew up. The sun set at half past seven.",
    "Riall taken": "Upon the right, Jesup's Twenty-fifth made a wide circuit, hidden by the thickets, and came into a gap of more than two hundred yards between the British left and the bank. It struck the Incorporated Militia in the flank, and held the Queenston road behind the British line. Drummond's aide, Loring, was taken; and then Riall, badly wounded in the shoulder, as he came back along the road. It was growing dark: at twenty yards, Merritt wrote, friends could not be told from enemies.",
    "To pieces": "In the centre it went worse. The musketry went on until half past eight, and the Eleventh and the Twenty-second went entirely to pieces under the guns upon the summit; only the Ninth kept its formation. By nine o'clock Scott's brigade was down from about one thousand men to six hundred.",
    "Nine o'clock": "About nine o'clock there was a lull. Ripley's and Porter's brigades came up the road, and Brown with them. At the same hour the head of Colonel Hercules Scott's column, fourteen miles from Twelve Mile Creek under a burning sun, came in upon the British right, and formed a second line behind the lane. Both armies had come into the fight a brigade at a time.",
    "I'll try, Sir": "Ripley's brigade formed in the hollow, hidden by the dark. \"I'll try, Sir,\" said Miller; and his Twenty-first, short of three hundred men, advanced silently up a ravine, screened by the church and thickets, to a log fence within twenty yards of the guns. It fired one volley, and rushed the battery; and the height and the cannon were carried. Upon its left the Twenty-third came on with admirable firmness, and lost heavily, McFarland killed.",
    "By moonlight": "\"It was then evening, but moonlight,\" Miller wrote; and the light was faint and uncertain through the drifting smoke and dust. Now it was Drummond who must retake the hill. His first counterattack was repelled with heavy loss. The Hundred and Third marched in the darkness straight into the centre of the American position; and the lines were scarcely ever more than twenty yards apart.",
    "Scott's last charge": "The artillery went on until half past ten, and then came a charge. Scott led a column of about two hundred and fifty men past the guns, and the British Eighty-ninth was repulsed at about twenty paces. But Ripley's own men fired into the column's rear, and it broke. Scott was wounded by a musket ball that fractured his shoulder; and about the same time Brown received a wound in the thigh.",
    "Almost midnight": "When it was almost midnight the last British attack, headed by the light company of the Forty-first under Captain Glew, reached the summit and recovered the guns. The Americans had not been able to take them off: Doctor Bull saw sixty to seventy horses lying near Miller's captured battery.",
    "Back to camp": "The Americans held the ground until twelve, and then fell back to their camp, more than two miles. Brown, exhausted by loss of blood, had handed the army to Ripley, who withdrew under cover of desultory firing. The British threw themselves down to rest among the dead and dying. The moon set soon after midnight.",
    "Ripley comes back": "Brown had ordered Ripley to meet the British at dawn, should they appear; the order was not executed. In the morning Ripley came back over the Chippawa with about twelve hundred men, to bury the dead and recover the wounded; and found the field occupied in force.",
    "The bridge and the mills": "Ripley retired, destroying the bridge behind him, and burned the mills at Bridgewater. It had been the bloodiest battle of the war: more than eight hundred men lost upon either side. Brown's army had carried the hill and its guns, and had not kept them; that night it reached Fort Erie, and entrenched.",
}
assert set(NARRATION) == {e[1] for e in CHAPTERS}, "every chapter has a narration script, and no script lacks a chapter"
# Cues (ADR-0038): words of a chapter's line tied to the moment of the action they name, a sound, or both, in the order
# they are spoken. `at` is the words, and the cue's moment is the first of them. `t` is the time of the action, a key of
# `unit` above ("26 HH:MM" for the 26th): while the line is read, the clock follows the voice to it. `sound` says what is
# heard, and `take` is the library take that stands in for it until Dave auditions it.
# Moved to the narrator's order, all reconstructed (sources): the picket's ride to Mrs. Wilson's (07:47), the light
# brigade's retreat and return (17:15 to 18:14), Morrison's column (from 17:54), Scott's deployment (18:26 to 18:53),
# the wagon's explosion (19:23), Jesup's circuit (19:57), Hercules Scott's column (from 20:52), Miller's charge and the
# lines round it (21:31 to 21:59), the two counterattacks' halves (22:00 to 22:24, 22:45 to 23:07), the guns retaken
# (23:53), and Ripley's going and the mills' smoke on the 26th (10:24, 10:50).
def cue(at_, t=None, unit=None, state=None, sound=None, take=None):
    c = dict(at=at_, t=(B(t[3:]) if t.startswith("26 ") else A(t)) if t else None, unit=unit, state=state, sound=sound, take=take)
    return {k: v for k, v in c.items() if v is not None}
F, C = "flintlock/", "common/"
CUES = {
    "A picket at Mrs. Wilson's": [cue("left a picket", "08:01", "pld", "line")],
    "For Queenston": [cue("march upon Queenston", "16:05", "r9", "column")],
    "Mrs. Wilson's": [cue("Scott came up", "17:00:45", "harris", "column"),
                      cue("mounted their horses", "17:02:30", "pld", "column", sound="a few horsemen riding off up the road", take=C + "hooves-3.m4a"),
                      cue("ordered a retreat", "17:15", "glengarry", "retreat")],
    "Drummond": [cue("pushed on to the head", "18:02", "ra24", "column"), cue("found the light brigade retiring", "18:03", "glengarry", "retreat"),
                 cue("countermanded the order", "18:04", "glengarry", "line"), cue("planted his guns", "18:08:30", "tomkins", "line"),
                 cue("the two brass twenty-four-pounders", "18:10:30", "ra24", "line"), cue("formed his line about them", "18:14", "glengarry", "line")],
    "Out of the wood": [cue("deployed his regiments", "18:47:15", "r9", "line"), cue("Towson's guns upon the highway", "18:53:20", "towson", "line"),
                        cue("began the engagement", "19:00", "towson", "firing", sound="Towson's guns open the engagement", take=F + "gun-4.m4a")],
    "The attack on the hill": [cue("straight at the hill", "19:16", "r11", "line"), cue("round its flanks", "19:18", "r9", "line"),
                               cue("took the first fire", "19:20", "glengarry", "firing", sound="the first volleys on the hill", take=F + "volley-5.m4a"),
                               cue("which blew up", "19:23", "towson", sound="an ammunition wagon blowing up", take=C + "blast-5.m4a")],
    "Riall taken": [cue("made a wide circuit", "20:00:30", "r25", "column"), cue("came into a gap", "20:04", "r25", "firing"),
                    cue("struck the Incorporated Militia", "20:06", "incmil", "retreat"), cue("held the Queenston road", "20:08", "r25", "line")],
    "To pieces": [cue("musketry went on", "20:30:40", "glengarry", "firing", sound="musketry, line against line", take=F + "volley-6.m4a"),
                  cue("went entirely to pieces", "20:31:30", "r11", "rout"), cue("kept its formation", "20:35", "r9", "line")],
    "Nine o'clock": [cue("came up the road", "21:03", "r21", "column"), cue("came in upon the British right", "21:05", "r103", "column"),
                     cue("formed a second line", "21:08:30", "r103", "line")],
    "I'll try, Sir": [cue("formed in the hollow", "21:31", "r21", "line"), cue("advanced silently", "21:33", "r21", "line"),
                      cue("to a log fence", "21:37", "r21", "line"),
                      cue("fired one volley", "21:37:30", "r21", "firing", sound="one volley at twenty yards", take=F + "volley-4.m4a"),
                      cue("rushed the battery", "21:38:15", "r21", "charge"), cue("the height and the cannon", "21:40", "tomkins", "surrender"),
                      cue("the Twenty-third came on", "21:41", "r23", "line"), cue("lost heavily", "21:45", "r23")],
    "By moonlight": [cue("His first counterattack", "22:04", "r89", "charge"), cue("repelled with heavy loss", "22:05:20", "r89", "retreat"),
                     cue("Hundred and Third marched", "22:08:30", "r103", "charge"), cue("the lines were scarcely", "22:11", "r103", "firing")],
    "Scott's last charge": [cue("artillery went on", "22:45:10", "ritchie", "firing", sound="field guns firing in the dark", take=F + "gun-5.m4a"),
                            cue("Scott led a column", "22:47", "r9", "charge"), cue("was repulsed", "22:51", "r89", "retreat"),
                            cue("fired into the column's rear", "22:53", "r21", "firing", sound="a volley into the column's rear", take=F + "volley-7.m4a"),
                            cue("it broke", "22:54", "r9", "rout"),
                            cue("wounded by a musket ball", "22:54:30", "r9", sound="a single musket shot", take=F + "scatter-2.m4a")],
    "Almost midnight": [cue("headed by the light company", "23:47", "lc41", "charge"), cue("reached the summit", "23:52", "lc41", "firing"),
                        cue("recovered the guns", "23:53", "tomkins", "line")],
    "Back to camp": [cue("fell back to their camp", "26 00:18", "ritchie", "retreat"),
                     cue("desultory firing", "26 00:30", "r21", sound="desultory firing in the dark", take=F + "scatter-3.m4a")],
    "Ripley comes back": [cue("came back over the Chippawa", "26 09:01", "r11", "column"), cue("found the field occupied", "26 09:05", "r11", "line")],
    "The bridge and the mills": [cue("destroying the bridge", "26 11:01:30", "r11", "column")],
}
assert set(CUES) <= set(NARRATION), set(CUES) - set(NARRATION)
events = [dict(t=t, title=a, text=b, narration=NARRATION[a], **({"joined": True} if a in JOINED else {}), at=at_, view=v, speed=s, **({"when": w} if w else {}), **({"cues": CUES[a]} if a in CUES else {})) for t, a, b, at_, v, s, w in CHAPTERS]
for e in events:  # without `when` the card speaks the nearest hour (app.js chapterWhen), so it must be near the frame's clock
    s = sec(e["t"]) % 86400; hh = [n % 12 or 12 for n in (int(s // 3600), int(s // 3600) + 1)]; num = re.search(r"\d+", e.get("when", ""))
    assert not num or int(num[0]) in hh, (e["t"], e["when"], "the card's hour is not the frame's")
    assert "when" in e or abs(s - math.floor(s / 3600 + 0.5) * 3600) <= 15 * 60, (e["t"], e["title"], "give it a when")
    assert e["speed"] in (1, 2, 5, 10, 20, 30, 60, 120, 300, 600, 1800, 3600, 7200), (e["title"], e["speed"], "not a speed the menu offers (sim.js SPEEDS)")

battle = dict(
    id="lundys-lane", name="Battle of Lundy's Lane", date="1814-07-25", dateText="25 July 1814", place="Lundy's Lane, by the Falls of Niagara, Upper Canada (Ontario)",
    origin=dict(lat=LAT0, lon=LON0), extent=6000, start=START, end=END, sunrise="04:43", sunset="19:30", speed=30, lapse=1800, menPerDot=5,
    water=WATER, terrainExaggeration=2, contourInterval=2,
    trees=dict(density=0.003, clear=[FIELD_S, FIELD_N, ORCHARD, LANE_SIDE, ROADSIDE_S, ROADSIDE_N]), fields=FIELDS,
    wind=dict(x=0.3, y=0.4), view=dict(x=0, y=0, width=6000),
    sides=dict(american=dict(name="Americans (Brown, Scott)", color="#27497f", light="#6f8fc4", dark="#12254a"),
               british=dict(name="British, Canadians and allies (Drummond, Riall)", color="#b3331f", light="#d87a68", dark="#5a150c")),
    features=features, units=units, events=events,
    outcome={"result": "Drawn: the Americans carried the hill and its guns, then withdrew to the Chippawa at midnight, and Drummond held the field", "losses": [
        ["american", "860 by the official return of 30 July: 171 killed, 572 wounded and 117 missing, among the wounded Brown, Scott and Porter. Revised counts give 174 killed, 572 wounded, 79 captured and 28 missing. Scott's four regiments lost 505 of them, Ripley's three 226. The missing are not drawn."],
        ["british", "878 by the British return: 84 killed, 559 wounded, 193 missing and 42 prisoners, among them Riall taken and Drummond wounded. The 89th lost 254, the Royal Scots 172 and the Incorporated Militia 125. Revised counts give 84 killed, 559 wounded, 169 captured and 55 missing. The missing are not drawn."]],
        "note": "Both sides claimed the field. The clock times are officers' watches, and they disagree by up to an hour on when the fighting began. Every strength below the brigade is split from Graves's brigade totals, and when each unit lost its men is placed by the phases it fought in."},
    sources=[
        "E. A. Cruikshank, ed., <a href='https://archive.org/details/cihm_05281' target='_blank'><i>The Documentary History of the Campaign upon the Niagara Frontier in 1814</i></a>, Part I (Lundy's Lane Historical Society, 1896): Drummond's report of 27 July, the District General Order of 26 July, the British return of killed, wounded and missing by corps, Brown's report of 7 August with the list of prisoners, and the letters of Allen, Miller, Porter, Sawyer, Bull, Varnum, Hercules Scott and an officer at Fort Erie.",
        "E. A. Cruikshank, <a href='https://archive.org/details/battleoflundysl00crui' target='_blank'><i>The Battle of Lundy's Lane, 25th July, 1814: a historical study</i></a>, 3rd ed. (Lundy's Lane Historical Society, 1893): the ground, the dispositions, the hours, and both official returns by corps.",
        "William Hamilton Merritt's journal, in William Wood, ed., <a href='https://archive.org/details/selectbritishdoc0003will' target='_blank'><i>Select British Documents of the Canadian War of 1812</i></a>, vol. III (Champlain Society, 1926-28): the morning at Bridgewater, the picket at Mrs. Wilson's, the dark and Riall's capture.",
        "Winfield Scott, <a href='https://archive.org/details/memoirsoflieutge01scotrich' target='_blank'><i>Memoirs of Lieut.-General Scott</i></a>, vol. I (1864), ch. XI: the march after dinner and the last charge. Written fifty years after.",
        "'Explanation of Sketch of Action of the 25th July, 1814', enclosed in Prevost's despatch to Bathurst of 5 August 1814, in <a href='https://historicniagara.ca/s/All/item/298007' target='_blank'><i>An Account of the Battle of Lundy's Lane</i></a> (1853; reprinted 1947): the lettered key to the British positions; the sketch itself was not seen.",
        "Wikipedia, <a href='https://en.wikipedia.org/wiki/Battle_of_Lundy%27s_Lane' target='_blank'>Battle of Lundy's Lane</a> (read 25 October 2026), for Donald Graves's brigade strengths and revised losses; the Glengarry Light Infantry's account for clock times on the 26th; historyofwar.org, The Canadian Encyclopedia, the American Battlefield Trust and HistoryNet; the Ontario Heritage Trust plaque and the National Historic Site statement.",
        "Terrain: " + T["source"] + ". Resampled to 10 m. Today's city, the Fallsview hotels and the cemetery's trees are smoothed away. Places from OpenStreetMap contributors (ODbL): Drummond Hill Cemetery and church, Lundy's Lane, Main Street and Portage Road, the Falls, the Bridgewater mills plaque, Chippawa. Sunrise, sunset and the moon computed for the place and date, local mean time.",
        "What is reconstructed: the 1814 junction of the lane and the road from today's streets, a few hundred yards east of the church; Mrs. Wilson's tavern, the hollow, the log fence, Skinner's lane, Jesup's track, the wood Scott passed and the thickets toward the bank from the sources' descriptions, within about 200 m. Regimental strengths below the brigade, the hours of Riall's capture and Miller's charge, and Scott's halt short of the wood are placed from the order of events; Graves's maps and returns would settle them.",
    ],
)
json.dump(battle, open(HERE + "battle.json", "w"), indent=1)
print(len(units), "units,", len(events), "events,", len(features), "features,", sum(u["strength"] for u in units if u["side"] == "american"), "Americans,", sum(u["strength"] for u in units if u["side"] == "british"), "British")
# Which units each chapter's frame holds at its moment, so a caption never names a unit the camera leaves out.
def where(u, t):
    ks = [k for k in u["keys"] if sec(k["t"]) <= sec(t)]
    if not ks or next((k["state"] for k in reversed(ks) if "state" in k), None) == "hidden": return None
    k = ks[-1]; nxt = [k2 for k2 in u["keys"] if sec(k2["t"]) > sec(t)]
    if nxt and (k["x"], k["y"]) != (nxt[0]["x"], nxt[0]["y"]):
        f = (sec(t) - sec(k["t"])) / (sec(nxt[0]["t"]) - sec(k["t"])); return (k["x"] + f * (nxt[0]["x"] - k["x"]), k["y"] + f * (nxt[0]["y"] - k["y"]))
    return (k["x"], k["y"])
for e in events:
    r = e["view"] / 2; inside = [u["id"] for u in units if (p := where(u, e["t"])) and abs(p[0] - e["at"][0]) <= r and abs(p[1] - e["at"][1]) <= r]
    print(f"{e['t']} {e['title']}: {' '.join(inside)}")
