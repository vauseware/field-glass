# Builds battles/baltimore/battle.json and clamps terrain.json's modern earthworks. Run from the repo root: python3 battles/baltimore/make.py
# Local metres from 39.2720N 76.4800W (x east, y north). The 6 km square holds the neck between the heads of Bear Creek and
# the Back River: Stricker's line at the fork of North Point Road and Trappe Road (-611,717), the Methodist Meeting House in
# Godly Wood (-1112,1102), Cook's Tavern (-2020,1826), the fields to Bouldin's farm, the skirmish ground where Ross fell, and
# 3 km of North Point Road to the south-east edge, where the British column comes on. The landing at North Point, Hampstead
# Hill and Fort McHenry are off the map. Places are kept in latitude and longitude below and converted once; the roads are
# the research note's OpenStreetMap samples, already in this frame's metres. Positions marked ABT are the note's
# georeference of the American Battlefield Trust map (Stanley, 2020), good to about 100 m. Every fact is from the research
# note on issue #46; the British regimental strengths in it are estimates, about 100 either way.
import json, math, re, datetime as dt
HERE = "battles/baltimore/"
LAT0, LON0 = 39.272, -76.48
KX, KY = 111320 * math.cos(math.radians(LAT0)), 111320  # tools/fetch_terrain.py's metres per degree
def M(lat, lon): return (round((lon - LON0) * KX), round((lat - LAT0) * KY))

# ---- terrain: the modern earthworks ----
# 3DEP is bare earth, but modern mounds stand on the 1814 neck: the Norris Farm Landfill (32 m) on the 4th's route, the
# Back River wastewater plant, the highway embankments between the lines, and the Sparrows Point slag pile (42 m). East of
# x -1000, where the natural neck is 2 to 7 m, any ground above 7 m is a mound: it and its skirt, 30 m out over dry ground,
# are taken out and filled from the dry ground round them (a Laplace fill, so the landfill sinks to the 3 to 5 m neck
# about it, not to a 7 m plateau). Then inside the note's box (x -1600 to 800, y -258 to 3617) dry ground is smoothed
# over 250 m, blended into the untouched DEM over the box's last 200 m, so no embankment, pit or cliff is left and the
# natural rise toward Cook's Tavern keeps its slope. Tidal marsh, under 1 m, is left as fetched. Inside the slag box
# ground above 4 m goes to 2 m. A cell of exactly 0 is a gap to the page, so the shore's zeros go to 0.1, still water.
# Both boxes were drawn on a grid squeezed north-south by 1.2918, before tools/fetch_terrain.py set adjustAspectRatio,
# so their y is stretched by that here. The note's box now runs past the map's north edge, over the wastewater plant,
# and only the north end of the slag pile is on the map.
# The work is done once on the fetched grid and marked in terrain.json, so the script can be rerun.
T = json.load(open(HERE + "terrain.json"))
COLS, SP = T["cols"], T["spacing"]; HALF = COLS * SP / 2
WATER, MARSH = 0.3, 1.0  # open water is -0.3 m in the grid, tidal marsh 0.3 to 1 m, the neck 2 to 8 m
MODERN, SLAG, CORE_X, CAP, SKIRT, RADIUS, FEATHER = (-1600, 800, -258, 3617), (-1500, 0, -3875, -2842), -1000, 7.0, 3, 12, 200
FITTED = "1814 ground: modern mounds filled from the ground round them and smoothed by battles/baltimore/make.py"
def cell_xy(i): r, c = divmod(i, COLS); return -HALF + (c + 0.5) * SP, HALF - (r + 0.5) * SP
def within(box, x, y): return box[0] <= x <= box[1] and box[2] <= y <= box[3]
if T.get("fitted") != FITTED:
    assert "fitted" not in T, "terrain.json was fitted by an older make.py: refetch it with python3 tools/fetch_terrain.py 39.272 -76.48 3000 600 battles/baltimore/terrain.json"
    RAW = T["z"]; N = len(RAW)
    def core(i): x, y = cell_xy(i); return within(MODERN, x, y) and x >= CORE_X
    def nbrs(i): c = i % COLS; return [j for j in (i - COLS, i + COLS, i - 1, i + 1) if 0 <= j < N and abs(j % COLS - c) <= 1]
    mound = [core(i) and v > CAP for i, v in enumerate(RAW)]
    for _ in range(SKIRT): mound = [m or (RAW[i] >= MARSH and core(i) and any(mound[j] for j in nbrs(i))) for i, m in enumerate(mound)]
    Z0, fill = list(RAW), [i for i in range(N) if mound[i]]
    for i in fill: Z0[i] = CAP
    while True:  # each mound cell to the mean of its dry neighbours, over-relaxed, until the surface settles
        moved = 0
        for i in fill:
            n = [Z0[j] for j in nbrs(i) if mound[j] or RAW[j] >= MARSH] or [Z0[i]]
            v = Z0[i] + 1.9 * (sum(n) / len(n) - Z0[i]); moved = max(moved, abs(v - Z0[i])); Z0[i] = v
        if moved < 0.001: break
    land = [1.0 if v > WATER else 0.0 for v in Z0]
    def table(a):  # summed-area table, (COLS + 1) square
        S = [[0.0] * (COLS + 1) for _ in range(COLS + 1)]
        for r in range(COLS):
            run = 0.0
            for c in range(COLS): run += a[r * COLS + c]; S[r + 1][c + 1] = S[r][c + 1] + run
        return S
    SV, SW = table([v * w for v, w in zip(Z0, land)]), table(land)
    def box_sum(S, r, c):
        r0, r1, c0, c1 = max(0, r - RADIUS), min(COLS, r + RADIUS + 1), max(0, c - RADIUS), min(COLS, c + RADIUS + 1)
        return S[r1][c1] - S[r0][c1] - S[r1][c0] + S[r0][c0]
    Z = []
    for i, v in enumerate(Z0):
        x, y = cell_xy(i); r, c = divmod(i, COLS)
        if within(MODERN, x, y) and RAW[i] >= MARSH:
            inset = min(x - MODERN[0], MODERN[1] - x, y - MODERN[2], MODERN[3] - y); w = min(1.0, inset / FEATHER)
            v = max(WATER + 0.2, (1 - w) * v + w * box_sum(SV, r, c) / box_sum(SW, r, c))
        if within(SLAG, x, y) and v > 4: v = 2.0
        v = round(v, 2)
        Z.append(0.1 if v == 0 else v)
    T["z"], T["fitted"] = Z, FITTED
    json.dump(T, open(HERE + "terrain.json", "w"), separators=(",", ":"))
def z(p):
    c, r = int((p[0] + HALF) / SP), int((HALF - p[1]) / SP)
    return T["z"][r * COLS + c] if 0 <= c < COLS and 0 <= r < COLS else 999
def wet(p): return z(p) <= WATER

# ---- plane geometry ----
def unit(v): L = math.hypot(*v); return (v[0] / L, v[1] / L)
def heading(a, b): return round(math.degrees(math.atan2(b[0] - a[0], b[1] - a[1])) % 360)
def length(pts): return sum(math.dist(a, b) for a, b in zip(pts, pts[1:]))
def point(pts, s):  # the point s metres along a polyline
    for a, b in zip(pts, pts[1:]):
        L = math.dist(a, b)
        if s <= L or b is pts[-1]: t = unit((b[0] - a[0], b[1] - a[1])); return (round(a[0] + t[0] * s), round(a[1] + t[1] * s))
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
    return out if s0 <= s1 else out[::-1]
def line_at(a, b, toward):  # a line drawn from a to b: its centre, and the heading of its front, the side `toward` lies on
    c = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2); n = unit((b[1] - a[1], a[0] - b[0]))
    if (toward[0] - c[0]) * n[0] + (toward[1] - c[1]) * n[1] < 0: n = (-n[0], -n[1])
    return (round(c[0]), round(c[1])), round(math.degrees(math.atan2(n[0], n[1])) % 360)
def ahead(p, h, d, side=0):  # d metres ahead of p facing h, and `side` metres to its right
    r = math.radians(h); return (round(p[0] + d * math.sin(r) + side * math.cos(r)), round(p[1] + d * math.cos(r) - side * math.sin(r)))
def quad(cx, cy, w, h): return [(cx - w, cy - h), (cx + w, cy - h), (cx + w, cy + h), (cx - w, cy + h)]
def label_on(pts, s, off=60):  # a label s metres along a line, `off` metres to its left, turned along it
    p = point(pts, s); q = point(pts, s + 40); t = unit((q[0] - p[0], q[1] - p[1]))
    rot = math.degrees(math.atan2(-t[1], t[0]))
    if rot > 90: rot -= 180
    if rot < -90: rot += 180
    return dict(at=[round(p[0] - t[1] * off), round(p[1] + t[0] * off)], rot=round(rot))

# ---- places ----
PLACES = {
    # OpenStreetMap
    'fork': (39.27844, -76.48709),         # North Point Road at Trappe Road: the head of Long Log Lane
    'meeting': (39.28190, -76.49290),      # the Methodist Meeting House monument, in Godly Wood
    'randall': (39.27326, -76.46963),      # the Aquila Randall monument (1817), where one of Aisquith's riflemen fell
    # the American Battlefield Trust map's symbols, about 100 m; Ross's cross is tradition, about 200 m
    'cooks': (39.28841, -76.50344), 'bouldin': (39.27774, -76.47636), 'ross': (39.27213, -76.47129),
    # placed from the text: the log house 50 yards in front of the 5th on the road's south edge, about 100 m; Gorsuch's
    # farm on the road at or just beyond the skirmish ground, about 600 m; the burning haystack behind the American left
    'log_house': (39.27820, -76.48696), 'gorsuch': (39.26841, -76.46666), 'haystack': (39.28233, -76.48580),
}
P = {k: M(*v) for k, v in PLACES.items()}

# ---- roads, the paling, fields and woods ----
# North Point Road, the 1814 main road, which the sources call Long Log Lane, from beyond the north-west edge to the
# south-east edge; Trappe Road, the cross road at the American line. The modern roads follow the old within 50 m here.
ROAD = [(-3334, 2291), (-2830, 2113), (-2353, 1896), (-2083, 1708), (-1818, 1476), (-1437, 1241), (-1188, 1140), (-1026, 993), (-897, 853),
        (-690, 753), (-484, 671), (-303, 594), (-52, 579), (106, 499), (403, 344), (770, 216), (913, 104), (1157, -200), (1223, -613),
        (1444, -1011), (1472, -1380), (2180, -2961)]
TRAPPE = [(-121, 1294), (-325, 1070), (-454, 924), (-651, 685), (-844, 456), (-1074, 285), (-1211, 114), (-1441, 4), (-1747, -99), (-2079, -170)]
NW_EDGE = point(ROAD, (-3000 - ROAD[0][0]) / (ROAD[1][0] - ROAD[0][0]) * math.dist(ROAD[0], ROAD[1]))  # where the road crosses x = -3000
SE_EDGE = ROAD[-1]
# The paling the Americans lined, crossing the main road nearly at right angles in front of the first line, from the
# riflemen on the right to the 27th's left; about 150 m on every point.
PALING = [(-645, 150), (-630, 480), (-612, 690), (-563, 830), (-533, 1040)]
# Open fields in front of the line, from the paling to Bouldin's and the skirmish ground, and Gorsuch's farm; woods
# elsewhere: Godly Wood behind the line, along Bear Creek, and the thicket north of the road that the 4th went round by.
# The meeting house stands in a small glade of its own, "situated in this wood" by Cockburn: the trees are painted once,
# so a clearing the size of Stricker's camp would stay bare for all three days. Every edge is good to about 150 m.
FIELDS = [PALING[1:] + [(-520, 1100), (700, 1100), (700, 200), (-640, 200)], quad(1150, -400, 220, 180)]
CAMP_US = quad(-1100, 1100, 200, 150)
GLADE = [(P['meeting'][0] + dx, P['meeting'][1] + dy) for dx, dy in ((-90, -40), (-45, -90), (40, -80), (95, -25), (80, 50), (15, 90), (-70, 75))]
CAMP_BR = quad(-550, 850, 550, 350)

# ---- the clock: 12 to 14 September 1814, local mean time (UT less 5h06m) ----
UTC = dt.timezone.utc
T0 = dt.datetime(1814, 9, 12, tzinfo=UTC)
def D(day, hm): return f"1814-09-{day:02d} {hm}"
def sec(t): return (dt.datetime.strptime(t, "%Y-%m-%d %H:%M:%S" if t.count(":") == 2 else "%Y-%m-%d %H:%M").replace(tzinfo=UTC) - T0).total_seconds()
def fmt(s): s = round(s); return (T0 + dt.timedelta(seconds=s)).strftime("%Y-%m-%d %H:%M" + (":%S" if s % 60 else ""))
def plus(t, mins): return fmt(sec(t) + mins * 60)
START, END = D(12, "07:00"), D(14, "20:00")

# ---- ground ----
features = [
    dict(type="road", name="North Point Road (Long Log Lane)", pts=ROAD, **label_on(ROAD, 1650, 70)),
    dict(type="road", name="Trappe Road", pts=TRAPPE, **label_on(TRAPPE, 1200, 50)),
    dict(type="fence", name="the paling", pts=PALING, **label_on(PALING, 860, -70)),
    dict(type="camp", poly=CAMP_US, **{"until": D(12, "07:30")}),
    dict(type="camp", poly=CAMP_BR, **{"from": D(12, "18:00"), "until": D(13, "05:30")}),
    dict(type="smoke", at=list(P['haystack']), rate=6, spread=30, **{"from": D(12, "14:35"), "until": D(12, "17:30")}),  # fired by a rocket
    dict(type="smoke", at=list(P['log_house']), rate=8, spread=25, **{"from": D(12, "14:55:30"), "until": D(12, "18:00")}),  # fired as Sadtler's men left
    dict(name="Methodist Meeting House", at=[P['meeting'][0] - 40, P['meeting'][1] + 70]),
    dict(name="Godly Wood", at=[-1300, 700]),
    dict(name="Cook's Tavern", at=[P['cooks'][0], P['cooks'][1] + 70]),
    dict(name="log house (about here)", at=[P['log_house'][0] + 20, P['log_house'][1] - 210], rot=-90),  # upright, from the house south along the gap between the lines
    dict(name="Bouldin's farm (about here)", at=[P['bouldin'][0], P['bouldin'][1] + 70]),
    dict(name="Gorsuch's farm (about here)", at=[P['gorsuch'][0] - 170, P['gorsuch'][1] - 40]),
    dict(name="Ross mortally wounded (about here)", at=[P['ross'][0] - 150, P['ross'][1] - 140]),  # clear of the skirmish lines
    dict(name="to Baltimore", at=[NW_EDGE[0] + 260, NW_EDGE[1] + 130], rot=-20),
    dict(name="to North Point", at=[SE_EDGE[0] - 240, SE_EDGE[1] + 150], rot=66),
]
WATER_LABELS = [dict(name="Bear Creek", at=[150, -1421]), dict(name="Back River", at=[900, 2648], rot=-25), dict(name="Bread and Cheese Creek", at=[-300, 2080], rot=-28)]
for f in features:
    if f.get("name") and "at" in f: assert not wet(f["at"]), (f["name"], f["at"], "a label in the water")
for f in WATER_LABELS: assert wet(f["at"]), (f["name"], f["at"], "a water's name on land")
features += WATER_LABELS

# ---- order of battle: (id, side, short, name, commander, type, strength, extra) ----
# Stricker's own strengths, 3,185 in all; Sadtler's Yagers are a guess at 50 out of the 5th, and the two guns sent left
# a guess at 25 of Montgomery's 75. The British strengths are the note's estimates from the army's total of about 4,700
# and the brigades at Bladensburg, about 100 either way.
OOB = [
    ("md5", "american", "5th", "5th Maryland Regiment, the right of the first line: 550 in all, less Sadtler's Yagers in the log house and, from one o'clock, Levering's and Howard's companies with Heath. It was the last to leave the field.", "Lt. Col. Joseph Sterett", "infantry", 550, {}),
    ("sadtler", "american", "Sadtler", "Sadtler's Yagers, a rifle company of the 5th, posted in the log house; about 50 by guess", "Capt. Sadtler", "riflemen", 50, dict(loose=True)),
    ("heath", "american", "Heath", "Levering's and Howard's companies of the 5th, sent out with Aisquith's riflemen, Lt. Stiles's 4-pounder and ten men, and the cavalry", "Maj. Richard Heath", "infantry", 150, {}),
    ("montgomery", "american", "Montgomery", "Union Artillery, at the head of the lane between the 5th and the 27th: four of its six 4-pounders", "Capt. John Montgomery", "artillery", 50, dict(guns=4)),
    ("montgomery2", "american", "Montgomery's two", "Two of Montgomery's 4-pounders, sent to the left of the 39th at half past two", "Capt. John Montgomery", "artillery", 25, dict(guns=2)),
    ("md27", "american", "27th", "27th Maryland Regiment, the left of the first line, across the road from the 5th", "Lt. Col. Kennedy Long", "infantry", 500, {}),
    ("md39", "american", "39th", "39th Maryland Regiment, in the second line, brought up on the 27th's left at half past two; with it Quantrill's Hagerstown Volunteers and a Hanover company", "Lt. Col. Benjamin Fowler", "infantry", 450, {}),
    ("md51", "american", "51st", "51st Maryland Regiment, in the second line, ordered to form at right angles to the line on the left", "Lt. Col. Henry Amey", "militia", 700, {}),
    ("md6", "american", "6th", "6th Maryland Regiment, the reserve, by Cook's Tavern", "Lt. Col. William McDonald", "infantry", 620, {}),
    ("rifles", "american", "Rifle Battalion", "1st Rifle Battalion, on the right flank; Aisquith's company went out with Heath", "Capt. William B. Dyer", "riflemen", 150, dict(loose=True)),
    ("aisquith", "american", "Aisquith", "Aisquith's and a few other riflemen, about seventy, with Heath", "Aisquith", "riflemen", 70, dict(loose=True)),
    ("cavalry", "american", "5th Cavalry", "5th Maryland Cavalry, out at Gorsuch's farm in the morning", "Lt. Col. James Biays", "cavalry", 140, {}),
    ("lightcos", "british", "Light companies", "Light companies of the 4th, 21st and 44th, the advanced guard; about 200 by estimate", "Maj. Kenny; Brooke also names Maj. Pringle of the 21st", "light_infantry", 200, dict(loose=True)),
    ("r85", "british", "85th", "85th Light Infantry, which led the march and covered the front; about 500 by estimate", "Maj. Gubbins; the light brigade under Maj. Timothy Jones of the 4th", "light_infantry", 500, dict(loose=True)),
    ("ra", "british", "Royal Artillery", "Royal Artillery and Royal Marine Artillery: six field-pieces and two howitzers by Gleig, drawn by horses; three are drawn here, near Bouldin's, with Lawrence's rockets", "Capt. Mitchell RA; Capt. Carmichael; Lt. John Lawrence RMA", "artillery", 150, dict(guns=3)),
    ("r4", "british", "4th", "4th (King's Own) Foot, 1st battalion, which went round the American left; about 650 by estimate", "Maj. Faunce", "infantry", 650, {}),
    ("r44", "british", "44th", "44th (East Essex) Foot, 1st battalion, the right brigade; about 600 by estimate", "Maj. Johnson; Lt. Col. Mullins commanded the right brigade", "infantry", 600, {}),
    ("robyns", "british", "Robyns", "Marines of the fleet, the right brigade; about 350 by estimate", "Capt. John Robyns (severely wounded)", "infantry", 350, {}),
    ("seamen", "british", "Seamen", "The brigade of 600 seamen, armed with small arms, the right brigade", "Capt. Edward Crofton; Capts. Money, Sullivan and Ramsay", "infantry", 600, {}),
    ("r21", "british", "21st", "21st (Royal North British) Fusiliers, 1st battalion, the left brigade; about 800 by estimate", "Maj. Whitaker; Col. Paterson commanded the left brigade", "infantry", 800, {}),
    ("rm2", "british", "2nd Royal Marines", "2nd Battalion Royal Marines, the left brigade; about 550 by estimate", "Lt. Col. James Malcolm", "infantry", 550, {}),
    ("lewis", "british", "Lewis", "A detachment of marines and the Colonial Marines, the left brigade; about 250 by estimate", "Maj. Lewis", "infantry", 250, {}),
    ("guard", "british", "Meeting House guard", "The guard left at the Meeting House on the 13th to collect and protect the wounded; about 50 by guess, out of the 21st", "", "infantry", 50, {}),
]
BASE = {row[0]: row for row in OOB}

# ---- movement ----
KEYS = {}
def K(t, p, **kw): return dict(t=t, x=round(p[0]), y=round(p[1]), **kw)
def carried(id, f): return next((k[f] for k in reversed(KEYS.get(id, [])) if f in k), {"state": "line", "strength": BASE[id][6]}.get(f))
def keys(id, ks):  # every leg starts where the unit stands, unless it is coming out of hiding
    have = KEYS.setdefault(id, [])
    if have and ks:
        a, b = have[-1], ks[0]
        assert carried(id, "state") == "hidden" or (a["x"], a["y"]) == (b["x"], b["y"]), (id, a["t"], b["t"], "a leg must start where the unit stands")
        if a["t"] == b["t"]: a.update({k: v for k, v in b.items() if k != "t"}); ks = ks[1:]
    have += ks
def last(id): k = KEYS[id][-1]; return (k["x"], k["y"])
def at(id, t, **kw): keys(id, [K(t, last(id), **kw)])  # a change in place
def appear(id, t, p, state="line", **kw): keys(id, [K(t, p, state=state, **kw)])
PACE = 4  # km/h, a column of foot on the road
def walk(t0, pts, state="column", kmh=PACE):  # keys along a path at a marching pace
    pts = [p for i, p in enumerate(pts) if i == 0 or math.dist(p, pts[i - 1]) > 5]
    t, out = sec(t0), []
    for i, p in enumerate(pts):
        if i: t += math.dist(pts[i - 1], p) / (kmh / 3.6)
        out.append(K(fmt(t), p, h=heading(p, pts[i + 1]) if i + 1 < len(pts) else heading(pts[i - 1], p), **(dict(state=state) if i == 0 else {})))
    return out
def move(id, t0, pts, h=None, state="line", moving="column", kmh=PACE):  # from where it stands along pts; returns the arrival time
    if sec(t0) - sec(KEYS[id][-1]["t"]) > 60: at(id, plus(t0, -1))  # stand until the minute before, then turn and go
    ks = walk(t0, [last(id)] + pts, moving, kmh)
    ks[-1]["state"] = state
    if h is not None: ks[-1]["h"] = h
    keys(id, ks); return ks[-1]["t"]
def insert_key(id, t):  # a key at time t where the unit is then, changing nothing
    ks = KEYS[id]
    if any(k["t"] == t for k in ks): return
    i = next((i for i, k in enumerate(ks) if sec(k["t"]) > sec(t)), len(ks))
    a = ks[i - 1]; b = ks[i] if i < len(ks) else a
    f = 0 if b is a else (sec(t) - sec(a["t"])) / (sec(b["t"]) - sec(a["t"]))
    ks.insert(i, K(t, (a["x"] + f * (b["x"] - a["x"]), a["y"] + f * (b["y"] - a["y"]))))
def bleed(id, t0, t1, n):  # n men lost evenly between t0 and t1, whatever the unit is doing then
    insert_key(id, t0); insert_key(id, t1); run = BASE[id][6]
    for k in KEYS[id]:
        run = k.get("strength", run); f = min(1, max(0, (sec(k["t"]) - sec(t0)) / (sec(t1) - sec(t0))))
        if f > 0: k["strength"] = run - round(n * f)
def regroup(id, t, n):  # a change of strength that is not a loss: hidden for a second, so no casualty markers are left
    s = carried(id, "state"); keys(id, [K(t, last(id), state="hidden"), K(fmt(sec(t) + 1), last(id), state=s, strength=n)])
def detach(src, id, t, p, h, state="line"):  # a detachment leaves its parent unit, which is that much weaker
    regroup(src, t, carried(src, "strength") - BASE[id][6]); appear(id, fmt(sec(t) + 1), p, state, h=h, strength=BASE[id][6])
def rejoin(id, dst, t):  # a detachment goes back into its parent unit, which is that much stronger
    n = carried(id, "strength"); at(id, t, state="hidden"); regroup(dst, t, carried(dst, "strength") + n)

def road(a, b): return stretch(ROAD, a, b)
MH, FORK = P['meeting'], P['fork']

# ---- 12 September, seven o'clock: Stricker forms at the head of Long Log Lane ----
# His videttes report the landing at seven. He sends back his baggage and moves the 5th, the 27th and the guns to the head
# of the lane, the 39th and 51st 300 yards behind, and the 6th back by Cook's Tavern. The posts are the ABT map's first
# positions, but for the 5th, moved about 125 m north to put its left on the road as Stricker has it, with the log house
# 50 yards in front of that flank; and the guns, which stand on the road between the 5th and the 27th.
FIRST = {  # (centre, heading)
    "md5": ((-660, 590), 96), "montgomery": ((-645, 735), 105), "montgomery2": ((-628, 778), 105),
    "md27": line_at((-541, 1007), (-607, 781), (0, 900)), "md39": line_at((-933, 1216), (-1064, 1014), (0, 1100)),
    "md51": line_at((-1064, 1004), (-1193, 808), (0, 900)), "md6": line_at((-1587, 1498), (-1692, 1290), (0, 1400)),
    "rifles": line_at((-661, 308), (-570, 90), (500, 200)),
}
OUT = {"md5": ("07:12", road(MH, (-690, 753))), "md27": ("07:10", road(MH, (-897, 853))), "montgomery": ("07:15", road(MH, FORK)),
       "montgomery2": ("07:16", road(MH, FORK)), "md39": ("07:24", []), "md51": ("07:22", []), "md6": ("07:18", road(MH, (-1437, 1241))),
       "rifles": ("07:20", road(MH, (-303, 594)))}
for i, id in enumerate(OUT):
    appear(id, START, (-1260 + 110 * (i % 4), 1000 + 120 * (i // 4)), "column", h=110)
# The riflemen go out to the skirts of a pine wood beyond the blacksmith's shop, which is not placed, then come back to
# the right flank on a false report that the enemy are landing on Back River; the hours are inferred.
PINE = (-200, 300)
for id, (t, path) in OUT.items():
    post, h = (PINE, 110) if id == "rifles" else FIRST[id]
    move(id, D(12, t), path + [post], h=h)
move("rifles", D(12, "10:15"), [FIRST["rifles"][0]], h=FIRST["rifles"][1])
# Sadtler's Yagers are posted in the log house as the 5th comes up
detach("md5", "sadtler", [k for k in KEYS["md5"] if k.get("state") == "line"][0]["t"], P['log_house'], 100)
# The cavalry is three miles out at Gorsuch's farm, and comes in as the British column approaches.
appear("cavalry", START, (P['gorsuch'][0] + 40, P['gorsuch'][1] + 120), "line", h=320)
CAV_POST = (-800, 380)
move("cavalry", D(12, "11:35"), road((1157, -200), (-484, 671)) + [CAV_POST], h=100, kmh=10)

# ---- the British column: up North Point Road from the south-east edge, halted at Gorsuch's farm ----
# Gleig's order of march: the light brigade, the artillery, the 2nd brigade, the seamen, the 3rd brigade. The column
# enters at about a quarter past eleven, inferred from the landing at three, the march off at seven and the halt at the
# abandoned breastwork, and halts round Gorsuch's farm for about an hour so the rear can come up.
COLUMN = ["lightcos", "r85", "ra", "r4", "r44", "robyns", "seamen", "r21", "rm2", "lewis"]
S_GORSUCH = proj(ROAD, P['gorsuch'])
for id, row in BASE.items():
    if row[1] == "british": appear(id, START, SE_EDGE, "hidden", h=340)
for i, id in enumerate(COLUMN):
    t_in = fmt(sec(D(12, "11:15")) + i * 150)
    appear(id, t_in, SE_EDGE, "column", h=340)
    halt = P['gorsuch'] if id == "lightcos" else point(ROAD, S_GORSUCH + 60 + 110 * i)
    move(id, plus(t_in, 0.5), road(SE_EDGE, halt)[1:] + ([halt] if id == "lightcos" else []), h=330, state="line" if id == "lightcos" else "column")

# ---- one o'clock: Heath goes out; the skirmish; Ross falls ----
# Heath takes Levering's and Howard's companies of the 5th, Aisquith's riflemen, a gun and the cavalry down the road to
# punish the enemy's advance. Scarcely half a mile out, by Stricker, the main body shows itself; this plan takes the ABT
# map's skirmish ground, by the Randall monument and Ross's cross. The British advance resumes at one.
HEATH_AT, AISQ_AT, HDIR = (830, 175), (690, 20), 135
detach("md5", "heath", D(12, "13:00"), (-700, 690), 105, "column")
move("heath", D(12, "13:01"), road(FORK, (770, 216)) + [HEATH_AT], h=HDIR, state="firing", kmh=3.25)
detach("rifles", "aisquith", D(12, "13:00"), ahead(FIRST["rifles"][0], 0, 40), 90, "column")
move("aisquith", D(12, "13:01"), [(-350, 330), (0, 330), (400, 200), (650, 200), AISQ_AT], h=HDIR, state="skirmish", kmh=2.8)
move("cavalry", D(12, "13:02"), road(FORK, (600, 275)), h=HDIR, state="line", kmh=6)
move("lightcos", D(12, "13:00"), [(1157, -200), (1010, -20)], h=315, state="skirmish")
move("r85", D(12, "13:02"), road(last("r85"), (1157, -200)), h=330, state="column")
for i, id in enumerate(COLUMN[2:]):  # the main body closes up behind the advance
    move(id, plus(D(12, "13:05"), i), road(last(id), point(ROAD, S_GORSUCH - 120 + 110 * i)), h=330, state="column")
at("heath", D(12, "13:40")); at("aisquith", D(12, "13:40"))
move("heath", D(12, "13:41"), road(HEATH_AT, FORK) + [(-730, 620)], h=96, state="line", moving="retreat", kmh=4.5)
move("aisquith", D(12, "13:41"), [(650, 200), (400, 200), (0, 330), (-350, 330), ahead(FIRST["rifles"][0], 0, 40)], h=90, moving="retreat", kmh=4.5)
rejoin("aisquith", "rifles", plus(KEYS["aisquith"][-1]["t"], 1))
move("cavalry", D(12, "13:42"), road((600, 275), FORK) + [(-760, 230)], h=80, moving="retreat", kmh=8)
# Heath gone, the column comes on up the road to the turning where he stood.
S_TURN = proj(ROAD, (913, 104))
move("lightcos", D(12, "13:45"), [(800, 100)], h=300, state="line")
move("r85", D(12, "13:45"), road(last("r85"), point(ROAD, S_TURN - 60)), h=300, state="column")
for i, id in enumerate(COLUMN[2:]):
    move(id, plus(D(12, "13:46"), i), road(last(id), point(ROAD, S_TURN + 80 + 90 * i)), h=320, state="column")

# ---- two o'clock: the British deploy opposite the paling ----
# The right brigade (44th, Robyns's marines, Crofton's seamen) forms line about 450 m from the paling, at the ABT map's
# first positions; the left brigade (21st, 2nd Royal Marines, Lewis's marines) stays in column on the road; the light
# brigade covers the whole front, as Brooke has it; three guns unlimber near Bouldin's; the 4th leaves the road for
# the American left.
DEPLOY = {
    "r44": line_at((-51, 1160), (-98, 936), (-600, 1000)), "seamen": line_at((-145, 688), (-192, 460), (-600, 600)),
    "robyns": line_at((-172, 448), (-178, 223), (-600, 300)), "ra": line_at((467, 614), (514, 534), (-600, 700)),
    "r85": ((-250, 760), 282), "lightcos": ((-300, 400), 280),
    "r21": ((60, 515), 297), "rm2": ((300, 395), 297), "lewis": ((520, 300), 290), "r4": ((617, 25), 330),
}
OFF_ROAD = {"r44": (403, 344), "seamen": (106, 499), "robyns": (403, 344), "ra": (403, 344), "r85": (403, 344), "lightcos": (770, 216)}
for i, id in enumerate(["lightcos", "r85", "ra", "r4", "r44", "robyns", "seamen", "r21", "rm2", "lewis"]):
    post, h = DEPLOY[id]; t0 = plus(D(12, "14:00"), i)
    if id == "r4": move(id, t0, road(last(id), (913, 104))[:-1] + [post], h=h, state="column")
    elif id in OFF_ROAD: move(id, t0, road(last(id), OFF_ROAD[id]) + [post], h=h, state="skirmish" if id == "r85" else "line")
    else: move(id, t0, road(last(id), post), h=h, state="column")

# ---- half past two: rockets; the 39th and the 51st come up on the left ----
at("ra", D(12, "14:30:20"), state="firing")
# Montgomery's guns open on the right column, then hold their fire for canister range.
at("montgomery", D(12, "14:31"), state="firing"); at("montgomery", D(12, "14:32:30"), state="line")
# The 51st is ordered to form at right angles to the line on its left, facing the way the 4th is coming; the order is
# badly carried out and it crosses the 39th, which is brought up into line on the 27th's left, with two guns beyond it.
# The 51st stands just south of the pond behind the left, so its right stays dry as it turns to run.
SECOND = {"md39": line_at((-468, 1249), (-533, 1033), (0, 1100)), "md51": ((-680, 1500), 23), "montgomery2": ((-462, 1334), 70)}
move("md39", D(12, "14:34"), [SECOND["md39"][0]], h=SECOND["md39"][1], kmh=2.6)
move("md51", D(12, "14:35"), [SECOND["md51"][0]], h=SECOND["md51"][1], kmh=3.4)
move("montgomery2", D(12, "14:32"), [(-560, 1000), SECOND["montgomery2"][0]], h=SECOND["montgomery2"][1])
# The 4th goes round by the hollow ways and the thicket north of the road, by the ABT map's route, to a lodgement close
# on the American left by a quarter past three.
R4_LODGE = line_at((-147, 1659), (-75, 1447), (-500, 1100))  # the note's line
move("r4", D(12, "14:40:30"), [(640, 140), (364, 772), (152, 1189), R4_LODGE[0]], h=R4_LODGE[1], kmh=3.3)  # first round the head of a branch of Bear Creek

# ---- ten minutes before three: the British line advances ----
# The right column deploys and comes on against the 39th and 27th; the 51st delivers one random fire and runs, taking
# part of the 39th's second battalion with it. The left column comes up the road under canister toward the log house,
# then deploys to its left against the 5th. Sadtler's Yagers leave the log house, which is set on fire.
at("md51", D(12, "14:51"), state="firing")
move("md51", D(12, "14:52"), [(-1000, 1450), (-1437, 1241)] + road((-1437, 1241), (-1818, 1476))[1:] + [(-2060, 1480)], h=120, state="line", moving="rout", kmh=5.5)
regroup("md39", D(12, "14:52"), carried("md39", "strength") - 100)
for id in ("md39", "md27", "md5", "montgomery", "montgomery2", "rifles"): at(id, D(12, "14:53"), state="firing")  # not Heath's men, too exhausted to fight in the line
move("sadtler", D(12, "14:54:30"), [(-720, 650)], h=96, state="line", moving="retreat")
LINE = {"r44": ((-330, 1085), 280), "seamen": ((-370, 860), 285), "r85": ((-470, 800), 282), "robyns": ((-400, 165), 285),
        "lightcos": ((-470, 290), 282)}
for id, (p, h) in LINE.items():  # Robyns's marines round the head of a branch of Bear Creek
    move(id, D(12, "14:50"), ([(-370, 320)] if id == "robyns" else []) + [p], h=h, state="skirmish" if id == "r85" else "firing", moving="firing" if id == "lightcos" else "line", kmh=2)
move("r21", D(12, "15:14"), road(last("r21"), (-430, 650))[1:], h=280, state="column", kmh=3)
move("r21", plus(KEYS["r21"][-1]["t"], 1), [(-450, 590)], h=280, state="firing")
move("rm2", D(12, "15:16"), road(last("rm2"), (-303, 594))[1:] + [(-430, 345)], h=280, state="firing", kmh=3)
move("lewis", D(12, "15:20"), road(last("lewis"), (-150, 590)), h=290, state="column", kmh=3)
at("r4", D(12, "15:15"), state="firing")
move("r4", D(12, "15:19"), [(-290, 1310)], h=235, state="firing", moving="line", kmh=2)
# The fire is general from left to right until a quarter to four; the British close to canister range and charge.
CHARGE = {"r44": (-370, 1110), "seamen": (-440, 870), "r21": (-500, 610), "rm2": (-530, 380), "robyns": (-470, 200), "r4": (-350, 1270), "r85": (-490, 800)}
for id, p in CHARGE.items(): move(id, D(12, "15:25" if id in ("r44", "seamen", "robyns", "r85") else "15:35"), [p], h=carried(id, "h"), state="firing", moving="charge", kmh=3)

# ---- a quarter to four: Stricker falls back through the 6th to Cook's Tavern ----
# His line, now 1,400 strong, with its left exposed, falls back on the reserve, the 5th covering the withdrawal. It falls
# back about a mile through the 6th to Cook's Tavern, mostly in order. The hours after are inferred: the brigade off the
# map toward Worthington's mill by half past five, the 6th left as rear guard at Cook's until six.
COOKS = {"montgomery": (-1960, 1760), "montgomery2": (-1890, 1820), "md5": (-2080, 1950), "md27": (-2220, 1820), "md39": (-2150, 1640),
         "rifles": (-2350, 1700), "heath": (-1950, 2050), "sadtler": (-2250, 2000), "cavalry": (-2400, 1880)}
for i, id in enumerate(["md39", "montgomery2", "md27", "montgomery", "rifles", "cavalry", "heath", "sadtler", "md5"]):
    t0 = plus(D(12, "15:45"), i if id != "md5" else 6)
    move(id, t0, road(last(id), (-1818, 1476)) + [COOKS[id]], h=120, state="line", moving="retreat", kmh=10 if id == "cavalry" else 4)
move("md6", D(12, "16:10"), road(last("md6"), (-1818, 1476)) + [(-1880, 1640)], h=120, state="line")
for i, id in enumerate(["cavalry", "md51", "md39", "montgomery2", "md27", "montgomery", "rifles", "heath", "sadtler", "md5"]):
    move(id, plus(D(12, "16:45"), 4 * i), road(last(id), NW_EDGE), state="column", kmh=8 if id == "cavalry" else 4)
    at(id, plus(KEYS[id][-1]["t"], 1), state="hidden")
move("md6", D(12, "17:55"), road(last("md6"), NW_EDGE), state="column")
at("md6", plus(KEYS["md6"][-1]["t"], 1), state="hidden")
# The British follow to about the meeting house and stop: no effectual pursuit, the horses being with the guns. They
# halt for the night on the ground they have taken, the meeting house a hospital.
NIGHT = {"r4": ((-850, 1330), 290), "r44": ((-950, 1170), 290), "seamen": ((-920, 960), 290), "r85": ((-1000, 780), 290),
         "r21": ((-860, 820), 300), "rm2": ((-820, 600), 290), "robyns": ((-760, 420), 290), "lightcos": ((-1050, 620), 290),
         "lewis": ((-600, 700), 290), "ra": ((-380, 700), 290)}
for i, id in enumerate(NIGHT):
    t0 = plus(D(12, "15:48"), i) if id not in ("lewis", "ra") else D(12, "16:10")
    move(id, t0, [NIGHT[id][0]], h=NIGHT[id][1], state="line", moving="line" if id not in ("lewis", "ra") else "column", kmh=2.5)

# ---- 13 September: away to Baltimore at day-break, a guard left at the meeting house ----
detach("r21", "guard", D(13, "05:35"), (MH[0] + 60, MH[1] - 50), 120)
for i, id in enumerate(COLUMN):
    t0 = plus(D(13, "05:32"), 4 * i)
    move(id, t0, [road(last(id), (-1188, 1140))[0]] + road(last(id), NW_EDGE)[1:], state="column")
    at(id, plus(KEYS[id][-1]["t"], 1), state="hidden")

# ---- 14 September: back past the meeting house in the morning, halted for some hours, away in the evening ----
S_MH = proj(ROAD, MH)
for i, id in enumerate(COLUMN):
    t_in = plus(D(14, "08:00"), 3 * i)
    appear(id, t_in, NW_EDGE, "column", h=120)
    move(id, plus(t_in, 0.5), road(NW_EDGE, point(ROAD, S_MH + 900 - 100 * i))[1:], h=120, state="column")
rejoin("guard", "r21", plus(KEYS["r21"][-1]["t"], 1))
for i, id in enumerate(COLUMN):
    move(id, plus(D(14, "17:00"), 4 * i), road(last(id), SE_EDGE)[1:], state="column")
    at(id, plus(KEYS[id][-1]["t"], 1), state="hidden")

# ---- losses: Frailey's list by regiment and Debbieg's return by corps, spread over the fighting ----
for id, n in (("heath", 8), ("aisquith", 2), ("r85", 8)): bleed(id, D(12, "13:32"), D(12, "13:40"), n)
for id, n in (("md51", 4),): bleed(id, D(12, "14:51"), D(12, "14:52"), n)
for id, n in (("md5", 40), ("md27", 51), ("md39", 24), ("rifles", 1), ("montgomery", 10), ("montgomery2", 2),
              ("r21", 92), ("r44", 99), ("seamen", 33), ("r4", 15), ("rm2", 17), ("lewis", 12), ("robyns", 12), ("r85", 24), ("ra", 10)):
    bleed(id, D(12, "14:55"), D(12, "15:45"), n)
for id in KEYS:
    if sec(KEYS[id][-1]["t"]) < sec(END): at(id, END)

# ---- assemble and check ----
def frontage(type, extra, state, men):  # the width sim.js footprint() gives a unit's front, in metres
    if type == "artillery": return extra.get("guns", 1) * 14
    if state == "column": return 8
    if state == "rout": return max(10, men * 0.25)
    if state == "skirmish": return max(10, men * 2.5)
    if extra.get("loose"): return max(10, men * 1.5)
    return max(4, men / extra.get("ranks", 2) * (1.0 if type == "cavalry" else 0.7))
assert set(KEYS) == set(BASE), set(KEYS) ^ set(BASE)
units = []
TOP = {"infantry": 6, "light_infantry": 6, "militia": 6, "riflemen": 6, "artillery": 6, "cavalry": 15}  # km/h, the fastest any leg may go
for id, side, short, name, commander, type, strength, extra in OOB:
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
    state, h, men = None, None, strength
    for k in ks:  # the centre and both ends of the front stay on land at every key
        state, h, men = k.get("state", state), k.get("h", h), k.get("strength", men)
        if state == "hidden": continue
        F = frontage(type, extra, state, men)
        for off in (0, -F / 2, F / 2): assert not wet(ahead((k["x"], k["y"]), h, 0, off)), (id, k["t"], (k["x"], k["y"]), state, off, "afloat")
    units.append(dict(id=id, side=side, name=name, short=short, commander=commander, type=type, strength=strength, keys=ks, **extra))

# ---- chapters: (time, title, text, camera centre, metres across, playback speed, when) ----
# `when` holds a clock time a source records; without one the card gives the nearest hour. Stricker gives three times
# inside the action, the ABT map three more; the British reports give none on the 12th. Stricker's report and Frailey's
# list were read through a summariser, so they are quoted here only in short phrases.
CHAPTERS = [
    (D(12, "07:00"), "At seven o'clock", "The British fleet anchored off North Point on the 11th, and at three this morning its boats began putting the army ashore, off the map to the south-east. Brig. Gen. John Stricker marched out of Baltimore at three the afternoon before with 3,185 men of the 3rd Brigade, Maryland militia, and camped at the Methodist Meeting House, seven miles from the city; his cavalry is out at Gorsuch's farm. At seven his videttes report the enemy landing. He sends back his baggage and moves to the head of Long Log Lane, where the road forks: the 5th and the 27th in front with Montgomery's guns between them, the 39th and the 51st 300 yards behind, the 6th back by Cook's Tavern. Whether the army now landing can march those miles and take Baltimore is the question of the next three days.", (-1000, 850), 1800, 120, "7 AM"),
    (D(12, "11:45"), "The column on North Point Road", "The British column comes up the road from the landing in Gleig's order of march: the light brigade, the artillery with six field-pieces and two howitzers drawn by horses, the 2nd Brigade, the seamen and the 3rd Brigade, nearly 4,700 soldiers, sailors and marines under Maj. Gen. Ross. About an hour out from the landing they found a line dug across the neck abandoned. The American cavalry, out at Gorsuch's farm in the morning, is drawn coming in ahead of it; the hour is inferred. About midday the column halts there for an hour so the rear can come up, the farm house held by the advanced guard, Ross and Rear-Adm. George Cockburn at the farm.", (1300, -900), 1600, 120, None),
    (D(12, "13:00"), "Heath goes out", "Stricker sends Maj. Richard Heath down the road with Levering's and Howard's companies of the 5th, about 150 men, Aisquith's and a few other riflemen, about seventy, a 4-pounder under Lt. Stiles with ten men, and the cavalry, to punish the insolence of the enemy's advance. The British are moving again after their halt.", (100, 380), 2200, 30, "1 PM"),
    (D(12, "13:30"), "Ross falls", "Scarcely half a mile out, by Stricker, the British main body shows itself and Heath attacks it; the fight is drawn where the American Battlefield Trust's map and the Randall monument put it, a mile out. Cockburn found the enemy 'posted at a turning of the road, extending into a wood on our left', and 'a sharp fire was almost immediately opened'. Ross rides forward and is shot by a rifleman, 'a wound in his breast, which proved mortal', Brooke wrote, and dies before he reaches the boats. Daniel Wells and Henry McComas are believed to have fired the shots. Col. Arthur Brooke takes command. After some minutes' fire, Heath's horse killed under him, the detachment falls back on the line with some loss.", (790, 90), 1000, 20, "about half past 1"),
    (D(12, "14:00"), "The British deploy", "Brooke comes on and finds the Americans 'posted under cover of a wood, drawn up in a very dense order, and lining a strong paling, which crossed the main road nearly at right angles'. The light brigade, the 85th and the light companies, covers the whole front, driving in the American skirmishers. The right brigade, the 44th, Robyns's marines and Crofton's seamen, forms line along the American front; the left brigade, the 21st, the 2nd Royal Marines and Lewis's marines, stays in column on the road, to deploy to its left and press the American right. Three guns unlimber near Bouldin's farm. Heath's men, too exhausted to fight in the line, take post behind the 5th.", (200, 400), 2200, 60, "2 PM"),
    (D(12, "14:30"), "Rockets on the left", "At half-past two, by Stricker, the British begin throwing rockets across his left flank, and one sets a haystack and farm buildings on fire, placed here behind the left. Montgomery's guns open on the British right column as it pushes across toward the American left, and are answered by 6-pounders and a howitzer; then Stricker holds his fire until the enemy is within close range of canister. He brings the 39th up into line on the 27th's left, sends Montgomery's two guns beyond it, and orders the 51st to form at right angles to his line. The order is badly carried out, the 51st and the 39th crossing into each other, until his staff put it right.", (-650, 1150), 1400, 10, "half past 2"),
    (D(12, "14:40"), "The 4th goes round", "Brooke sends the 4th, the King's Own, round the American left: 'by a detour through some hollow ways', he wrote, it 'gained unperceived a lodgement close upon the enemy's left'. Gleig has it going through a thicket. Its route here is the American Battlefield Trust map's, which times the move at three.", (150, 1000), 1800, 20, "about 3 PM"),
    (D(12, "14:50"), "The line advances", "About ten minutes before three, by Stricker, the British line comes on with a severe fire. In Brooke's words, 'the signal being given, the whole of the troops advanced rapidly to the charge'. Their right column deploys against the 39th and the 27th. The 51st delivers one random fire and retreats precipitately, and part of the 39th's second battalion goes with it; the first battalion holds. Sadtler's Yagers leave the log house, and it is set on fire.", (-480, 1050), 1300, 20, "ten to 3"),
    (D(12, "15:15"), "Canister at the log house", "The fire becomes general from left to right. Montgomery's guns pour canister into the British left column on the road as it tries to gain the cover of the log house, 50 yards in front of the 5th. The left brigade deploys to its left and presses the 5th, and the 4th comes in on the American left. The British line halts and fires, then closes. The 21st 'suffered a good deal', in Gleig's phrase: Debbieg's return gives it 92 killed and wounded, and the 44th 99.", (-480, 700), 1200, 20, None),
    (D(12, "15:45"), "Stricker falls back", "The fire goes on until about a quarter to four. Stricker's line, now 1,400 strong, is too weak to hold, and the flight of the 51st has left its left flank open, so he orders it back on the 6th, the reserve. The 5th covers the withdrawal and is the last to leave the field. Brooke wrote that 'in less than fifteen minutes, the enemy's force being utterly broken and dispersed, fled in every direction over the country, leaving on the field two pieces of cannon'. No American source read for this replay mentions the two guns.", (-1150, 1150), 2000, 30, "a quarter to 4"),
    (D(12, "16:15"), "Cook's Tavern", "The brigade falls back about a mile through the 6th to Cook's Tavern, the rallying point, mostly in good order. The British follow to about the meeting house and stop: no effectual pursuit could be attempted, Gleig wrote, the horses being with the guns. Fearing his right will be turned, Stricker goes on toward the city by Worthington's mill. The Park Service has him hold at Cook's until sunset; here, by inference, the 6th stays as rear guard until about six and the rest are gone by about twenty to six. The British hold the field; Baltimore is still seven miles off.", (-2050, 1750), 1500, 60, None),
    (D(12, "18:15"), "Night on the field", "The sun sets at a quarter past six, and the nights that follow are moonless. Brooke halts for the night 'on the ground of which the enemy had been dispossessed', and the meeting house becomes a hospital. Cochrane sends word that the ships will engage the forts in the morning. Heavy rain comes on about midnight. Debbieg's return gives the army 39 killed, Ross among them, and 251 wounded; the navy's return adds 7 killed and 44 wounded. Frailey's list gives the Americans 213: 24 killed, 139 wounded and 50 taken prisoner.", (-800, 900), 2000, 300, None),
    (D(13, "05:30"), "Toward Baltimore", "At day-break the army advances again, leaving 'a small guard at the Meeting House to collect and protect the wounded', in Cockburn's words; felled trees slow it on the road. About sunrise five bomb vessels open on Fort McHenry, eight kilometres west-south-west of here.", (-1900, 1650), 2200, 120, "daybreak"),
    (D(13, "10:00"), "Before Hampstead Hill", "By ten, Brooke wrote, he held a position east of Baltimore about a mile and a half from it, facing works on Hampstead Hill held by 'about fifteen thousand men, with a large train of artillery'. Gleig puts the arrival in the evening and Smith between one and two. The rain falls in torrents and the shells fall on Fort McHenry all day. Here the guard waits with the wounded.", (MH[0], MH[1]), 1400, 600, "about 10 AM"),
    (D(14, "03:00"), "The attack called off", "Brooke planned a night attack on the works, but Cochrane wrote that sunken vessels blocked the harbour and the fleet could not help, and the two agreed to withdraw. About one in the morning the boats' feint up the Ferry Branch was driven off by Forts Covington and McHenry. About three hours after midnight, by Gleig, the troops formed on the road and fell back, and the rain stopped; Sanford has them moving at half-past one.", (-1900, 1700), 2000, 600, "about 3 AM"),
    (D(14, "08:00"), "Back past the meeting house", "The shelling of Fort McHenry stopped at seven this morning, after fifteen to eighteen hundred shells; four men in the fort were killed and 24 wounded. The army 'retired leisurely to the Meeting House, where it halted for some hours to make the necessary arrangements respecting the wounded and the prisoners', Cockburn wrote, and takes up its guard.", (-1300, 1250), 2400, 120, None),
    (D(14, "17:00"), "Away to North Point", "In the evening the army makes a further short movement toward the place where it landed, about three miles and a half by Brooke, and takes up its ground for the night. On the 15th it re-embarks at North Point, 'not leaving a man behind', with about 200 prisoners. Ross's aide, Capt. Duncan McDougall, carried the despatches home. Stricker's brigade went back toward the city on the 12th; the army that drove it from the field never entered Baltimore.", (-200, 500), 2400, 120, "evening"),
]
# Each chapter as the narrator speaks it (docs/specs/narration.md, Period scripts): the same facts in the prose of an
# officer's letter or dispatch of 1814, numbers written as they are said. Where the text says "the enemy", the script
# names the side, and a quotation that says it is given in reported speech.
# Chapters whose line waits for the line before to end, so it is not cut off (docs/specs/narration.md, The line and
# its chapter). Their title and caption wait with it; the map does not.
JOINED = set()
# Chapters whose script is cut to fit their time on screen; it may leave facts out, never add one.
BRIEF = {"Before Hampstead Hill", "The attack called off", "Night on the field", "The British deploy"}

NARRATION = {
    "At seven o'clock": "At three in the morning the boats of the British fleet began to put an army ashore at North Point, to march upon Baltimore. Brigadier General John Stricker had come out from the city the afternoon before with three thousand one hundred and eighty-five men of the Maryland militia, and camped at the Methodist Meeting House, seven miles out. At seven o'clock his videttes reported the British landing. He sent back his baggage, and formed his brigade across the road at the head of Long Log Lane, where it forks.",
    "The column on North Point Road": "About midday the British column, nearly four thousand seven hundred men under Ross, halted for an hour at Gorsuch's farm.",
    "Heath goes out": "Stricker sent Major Richard Heath down the road with Levering's and Howard's companies of the Fifth, Aisquith's riflemen, a four-pounder and the cavalry, to punish the insolence of the British advance. The British were moving again after their halt.",
    "Ross falls": "Scarcely half a mile out the British main body showed itself, and Heath attacked it. Cockburn found the Americans \"posted at a turning of the road, extending into a wood\", and a sharp fire was almost immediately opened. Ross rode forward, and was shot by a rifleman: \"a wound in his breast,\" Brooke wrote, \"which proved mortal\". He died before he reached the boats; and Colonel Arthur Brooke took command. Heath's horse was killed under him, and after some minutes' fire his detachment fell back upon the line.",
    "The British deploy": "Brooke came on, and found the Americans \"drawn up in a very dense order, and lining a strong paling, which crossed the main road nearly at right angles\". One British brigade formed line along their front; the other stayed in column upon the road.",
    "Rockets on the left": "At half past two the British began to throw rockets across Stricker's left, and Montgomery's guns opened upon their right column; then Stricker held his fire, until the British should come within close range of canister. He brought the Thirty-ninth up into line upon the left, and ordered the Fifty-first to form at right angles to the line. The order was badly carried out; the two regiments crossed into each other, until his staff put it right.",
    "The 4th goes round": "Brooke sent the Fourth, the King's Own, round the American left; \"by a detour through some hollow ways\", he wrote, it \"gained unperceived a lodgement close upon the enemy's left\".",
    "The line advances": "About ten minutes before three the British line came on with a severe fire. The Fifty-first, upon the left, delivered one random fire, and retreated precipitately; and part of the Thirty-ninth went with it. The rest of the Thirty-ninth held. Before the Fifth, upon the right, Sadtler's riflemen left the log house, and it was set on fire.",
    "Canister at the log house": "The fire became general from left to right. Montgomery's guns poured canister into the British column upon the road, as it tried to gain the cover of the log house; and the Twenty-first, in Gleig's phrase, \"suffered a good deal\". But the British line closed. The left brigade pressed the Fifth, and the Fourth came in upon the American left.",
    "Stricker falls back": "About a quarter to four Stricker ordered his line back. It was down to fourteen hundred men, and the flight of the Fifty-first had left its left flank open. The Fifth covered the withdrawal, and was the last to leave the field.",
    "Cook's Tavern": "The brigade fell back about a mile through the Sixth to Cook's Tavern, for the most part in good order. The British followed to about the meeting house, and stopped: no effectual pursuit could be attempted, Gleig wrote, the horses being with the guns. Stricker went on toward the city. The British held the field; but Baltimore was seven miles off still.",
    "Night on the field": "The sun set at a quarter past six. Brooke halted upon the field, and the meeting house became a hospital.",
    "Toward Baltimore": "At day-break the army advanced again, leaving a small guard at the meeting house with the wounded; and felled trees slowed it upon the road. About sunrise five bomb vessels opened upon Fort McHenry.",
    "Before Hampstead Hill": "By ten o'clock Brooke stood a mile and a half east of Baltimore, facing works upon Hampstead Hill held, he wrote, by \"about fifteen thousand men\". Sunken vessels blocked the harbour, and the fleet could not help.",
    "The attack called off": "Brooke and Cochrane agreed to withdraw.",
    "Back past the meeting house": "The troops fell back in the night; and at seven in the morning the shelling of Fort McHenry stopped, after fifteen to eighteen hundred shells. The army retired leisurely to the meeting house.",
    "Away to North Point": "Upon the fifteenth it re-embarked at North Point, \"not leaving a man behind\". It had driven Stricker's brigade from the field, and lost its general in doing so; and it never entered Baltimore.",
}
assert set(NARRATION) == {c[1] for c in CHAPTERS}, "every chapter has a narration script, and no script lacks a chapter"
# Cues (ADR-0038): words of a chapter's line tied to the moment of the action they name, a sound, or both, in the order
# they are spoken. `t` is "day HH:MM[:SS]", a key of `unit` above: while the line is read, the clock follows the voice to
# it. `sound` says what is heard, and `take` is the library take that stands in for it until Dave auditions it. The
# bombardment of Fort McHenry is off the map, so its sounds have no unit and play from the middle of the view.
# Moved to the narrator's order, all reconstructed (see sources): Heath's and Aisquith's march out, slowed to arrive at
# about half past one; the 39th's and 51st's moves (14:34, 14:35) and the 4th's flank march (14:40:30); Montgomery's
# guns opening at 14:31 and holding; the 51st's fire (14:51), Sadtler leaving the log house (14:54:30) and its fire;
# the left brigade's road march (15:14 on) and the right brigade's charge (15:25); the march of the 13th (05:32, the
# guard at 05:35). The rockets go from 14:30 to 14:30:20, inside Stricker's half past two.
def cue(at_, t=None, unit=None, state=None, sound=None, take=None):
    c = dict(at=at_, t=D(int(t.split()[0]), t.split()[1]) if t else None, unit=unit, state=state, sound=sound, take=take)
    return {k: v for k, v in c.items() if v is not None}
F = "flintlock/"
CUES = {
    "The column on North Point Road": [cue("halted for an hour", "12 11:57:46", "lightcos", "line")],
    "Heath goes out": [cue("sent Major Richard Heath", "12 13:00:01", "heath", "column"), cue("and the cavalry", "12 13:02", "cavalry", "column"),
                       cue("moving again", "12 13:05", "r44", "column")],
    "Ross falls": [cue("Heath attacked it", "12 13:31:30", "heath", "firing"),
                   cue("a sharp fire", "12 13:32:51", "aisquith", "skirmish", sound="a sharp fire of muskets and rifles", take="common/volley-5.m4a"),
                   cue("shot by a rifleman", unit="aisquith", sound="one rifle shot", take=F + "scatter-1.m4a"),
                   cue("detachment fell back", "12 13:41", "heath", "retreat")],
    "The British deploy": [cue("formed line along their front", "12 14:29:13", "r44", "line"), cue("stayed in column", "12 14:29:30", "r21", "column")],
    "Rockets on the left": [cue("throw rockets", "12 14:30:20", "ra", "firing", sound="Congreve rockets going over", take="flintlock/rocket-2.m4a"),
                            cue("guns opened", "12 14:31", "montgomery", "firing", sound="four-pounders opening", take=F + "gun-4.m4a"),
                            cue("held his fire", "12 14:32:30", "montgomery", "line"),
                            cue("brought the Thirty-ninth up", "12 14:34", "md39", "column"), cue("ordered the Fifty-first", "12 14:35", "md51", "column")],
    "The 4th goes round": [cue("round the American left", "12 14:40:30", "r4", "column")],
    "The line advances": [cue("came on with a severe fire", "12 14:50:30", "lightcos", "firing", sound="the British light troops firing as they come on", take="common/volley-4.m4a"),
                          cue("delivered one random fire", "12 14:51", "md51", "firing", sound="one ragged fire from seven hundred militia", take=F + "scatter-3.m4a"),
                          cue("retreated precipitately", "12 14:52", "md51", "rout"), cue("part of the Thirty-ninth", "12 14:52:01", "md39", "line"),
                          cue("The rest of the Thirty-ninth", "12 14:53", "md39", "firing"), cue("Sadtler's riflemen left", "12 14:54:30", "sadtler", "retreat"),
                          cue("set on fire", "12 14:55:30", "sadtler", "retreat", sound="a log house catching fire", take="flintlock/fire-1.m4a")],
    "Canister at the log house": [cue("The fire became general", unit="md27", sound="musketry along both lines", take="flintlock/volley-5.m4a"),
                                  cue("poured canister", "12 15:16", "montgomery", "firing", sound="four-pounders firing canister", take=F + "gun-6.m4a"),
                                  cue("line closed", "12 15:25", "r44", "charge"), cue("pressed the Fifth", "12 15:26:18", "r21", "firing"),
                                  cue("came in upon the American left", "12 15:28:03", "r4", "firing", sound="the King's Own's volley on the left", take="common/volley-7.m4a")],
    "Stricker falls back": [cue("ordered his line back", "12 15:47", "md27", "retreat"), cue("The Fifth covered the withdrawal", "12 15:51", "md5", "retreat")],
    "Cook's Tavern": [cue("to Cook's Tavern", "12 16:18:43", "md27", "line"), cue("in good order", "12 16:22:53", "md5", "line"),
                      cue("and stopped", "12 16:31:06", "ra", "line"), cue("Stricker went on", "12 16:45", "cavalry", "column")],
    "Toward Baltimore": [cue("army advanced again", "13 05:32", "lightcos", "column"), cue("leaving a small guard", "13 05:35:01", "guard", "line"),
                         cue("five bomb vessels opened", sound="five bomb vessels' mortars opening on Fort McHenry, five miles off", take="flintlock/heavy-3.m4a")],
    "Back past the meeting house": [cue("The troops fell back", "14 08:00", "lightcos", "column"),
                                    cue("the shelling of Fort McHenry", sound="the last shells over Fort McHenry, far off", take=F + "heavy-3.m4a"),
                                    cue("retired leisurely", "14 08:46:45", "lightcos", "column")],
}
assert set(CUES) <= set(NARRATION), set(CUES) - set(NARRATION)
events = [dict(t=t, title=a, text=b, narration=NARRATION[a], **({"joined": True} if a in JOINED else {}), **({"brief": True} if a in BRIEF else {}),
               at=list(at_), view=v, speed=s, **({"when": w} if w else {}), **({"cues": CUES[a]} if a in CUES else {})) for t, a, b, at_, v, s, w in CHAPTERS]
for e in events:  # without `when` the card speaks the nearest hour (chapterWhen in the page), so it must be near the frame's clock
    s = sec(e["t"]) % 86400; hh = [n % 12 or 12 for n in (int(s // 3600), int(s // 3600) + 1)]; num = re.search(r"\d+", e.get("when", ""))
    assert not num or int(num[0]) in hh, (e["t"], e["when"], "the card's hour is not the frame's")
    assert "when" in e or abs(s - math.floor(s / 3600 + 0.5) * 3600) <= 15 * 60, (e["t"], e["title"], "give it a when")
    assert e["speed"] in (1, 2, 5, 10, 20, 30, 60, 120, 300, 600, 1800, 3600, 7200), (e["title"], e["speed"], "not a speed the menu offers (sim.js SPEEDS)")
assert [sec(e["t"]) for e in events] == sorted(sec(e["t"]) for e in events)
OUTCOME = {"result": "The British held the field, but after facing Baltimore's works on the 13th Brooke gave up the march on the city and re-embarked on the 15th", "losses": [
    ["american", "213 by Frailey's list: 24 killed, 139 wounded and 50 prisoners. The 27th lost 55 killed and wounded, the 5th 51, the 39th 26 and Montgomery's artillery 14. Brooke claimed five to six hundred killed and wounded. The prisoners are not drawn."],
    ["british", "The army 39 killed, Ross among them, and 251 wounded by Debbieg's return, the 44th losing 99 and the 21st 92; the navy 7 killed and 44 wounded by Cockburn's. Other counts give 46 killed and about 295 wounded."]],
    "note": "The bombardment of Fort McHenry on the 13th and 14th, the war's best-known consequence, is in the captions; the anthem was written over the 36 hours after the battle. Every British strength below the brigade is an estimate."}
SOURCES = [
    "<i>The London Gazette Extraordinary</i>, <a href='https://www.thegazette.co.uk/London/issue/16947/data.pdf' target='_blank'>No. 16947</a>, 17 October 1814, pp. 2073-2079, read from the page images: Brooke to Bathurst, 17 September 1814, with Debbieg's return of the killed and wounded by corps; Cochrane to Croker, 17 September; Cockburn to Cochrane, 15 September, with the navy's return.",
    "William M. Marine, <a href='https://archive.org/details/britishinvasion00mary' target='_blank'><i>The British Invasion of Maryland, 1812-1815</i></a>, ed. L. H. Dielman (Society of the War of 1812 in Maryland, 1913), pp. 147-173: Stricker's report to Smith of 15 September 1814, the brigade's strengths, Armistead's report, Frailey's list of the American killed and wounded, and Gleig's <i>Narrative</i> (1821) quoted at length. Read through a summarising tool, so Stricker and Frailey are quoted only in short phrases.",
    "John L. Sanford, <a href='https://archive.org/details/msa_sc_5881_1_96' target='_blank'>'The Battle of North Point'</a>, <i>Maryland Historical Magazine</i> 24:4 (1929), pp. 356-364; William James, <i>A Full and Correct Account of the Military Occurrences of the Late War</i> (1818), vol. II, pp. 319-320, in search snippets.",
    "American Battlefield Trust, <a href='https://www.battlefields.org/learn/maps/north-point-sep-12-1814' target='_blank'>North Point, MD (Patapsco Neck), September 12, 1814</a>, map by Steven Stanley (2020): the 19th-century roads, woods and buildings, both sides' positions and the times of Ross's fall, the British advance, the 39th's and 51st's move and the 4th's flank march, fitted to OpenStreetMap to about 100 m.",
    "National Park Service, Fort McHenry, <a href='https://www.nps.gov/fomc/learn/historyculture/north-point-pt-1.htm' target='_blank'>The Battle of North Point, Part 1</a> and <a href='https://www.nps.gov/fomc/learn/historyculture/north-point-pt-2.htm' target='_blank'>Part 2</a>, and the Star-Spangled Banner National Historic Trail's <a href='https://www.nps.gov/stsp/learn/historyculture/battle-of-north-point.htm' target='_blank'>Battle of North Point</a>; Maryland DNR, North Point State Battlefield; the trail markers 'The Landing' and 'North Point Beachhead'; Wikipedia, 'Battle of North Point' and 'Battle of Bladensburg' (read 26 November 2026), for the totals and the British brigades three weeks before.",
    "Terrain: " + T["source"] + ", 10 m. The Norris Farm Landfill, the wastewater plant and the highway embankments are taken down to the ground round them and smoothed away, the tidal marsh left as it is, and the Sparrows Point slag pile lowered. Places from OpenStreetMap contributors (ODbL): the road fork, the Meeting House monument, the Randall monument, the creeks. Sunrise, sunset and the moon computed for the place and date, local mean time.",
    "What is reconstructed: every British strength below the brigade, from the army's total and the brigades at Bladensburg, about 100 either way; the British column's hours on the road and its halt, inferred from the landing at three and the march off at seven; Gorsuch's farm, within about 600 m; the log house, 50 yards in front of the 5th's left; the 5th itself, drawn about 125 m north of the ABT map's place to put its left on the road; the burning haystack, behind the American left, since the farm the Park Service names lies in the British rear on the ABT map; the riflemen's morning at the pine wood and the American fall back after Cook's Tavern; the 51st's right angle south of the pond; the British line's course after ten to three, and the pursuit; the march of the 13th and the return of the 14th. Sadtler's Yagers are a guess at 50 out of the 5th, and the guard at the meeting house a guess at 50 out of the 21st. Lt. Stiles's gun goes out inside Heath's detachment, and the light companies' losses are counted with their regiments. Urmston's boats in Bear Creek are not drawn.",
]

battle = dict(
    id="baltimore", name="Battle of North Point", date="1814-09-12", dateText="12 to 14 September 1814",
    place="North Point Road on Patapsco Neck, below Baltimore, Maryland",
    origin=dict(lat=LAT0, lon=LON0), extent=2 * HALF, start=START, end=END, sunrise="05:38", sunset="18:15", speed=60, lapse=3600, menPerDot=5,
    water=WATER, terrainExaggeration=3, contourInterval=1, trees=dict(density=0.002, clear=[GLADE]), fields=FIELDS,
    wind=dict(x=0.4, y=0.2), view=dict(x=0, y=0, width=2 * HALF),
    sides=dict(american=dict(name="Americans (Stricker's 3rd Brigade, Maryland militia)", color="#27497f", light="#6f8fc4", dark="#12254a"),
               british=dict(name="British (Ross, then Brooke)", color="#b3331f", light="#d87a68", dark="#5a150c")),
    features=features, units=units, events=events, outcome=OUTCOME, sources=SOURCES,
    tints=[dict(color="rgba(70,80,92,0.28)", **{"from": D(13, "00:00"), "until": D(14, "02:30")})],  # the rain, from about midnight
)
json.dump(battle, open(HERE + "battle.json", "w"), indent=1, ensure_ascii=False)
DETACHED = {"sadtler", "heath", "aisquith", "guard"}  # counted in their parent units' strengths
print(len(units), "units,", len(events), "chapters,", len(features), "features,", *(f'{sum(u["strength"] for u in units if u["side"] == s and u["id"] not in DETACHED)} {s}' for s in ("american", "british")))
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
