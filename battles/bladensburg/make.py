# Builds battles/bladensburg/battle.json. Run from the repo root: python3 battles/bladensburg/make.py
# Local metres from 38.9330N 76.9480W (x east, y north). The 5 km square holds the town of Bladensburg on the east bank of
# the Eastern Branch and Lowndes Hill behind it (1567,649), the bridge (522,629) and the toll gate at the fork of the
# Washington and Georgetown roads (384,606), the orchard, Stansbury's ground, the Tunnicliff bridge over the creek
# (-401,129), the heights at the District line where Smith, Scott and Barney stood (-822,-227 for Barney's guns), Beall's
# hill, 2.5 km of the River Road the British came in by, and the first stretch of the roads the Americans fled by.
# Every fact is from the research note on issue #175. Positions marked ABT are the note's georeference of the American
# Battlefield Trust map (Stanley, 2024), good to about 75 m; the anchors are OpenStreetMap points.
import json, math, re
HERE = "battles/bladensburg/"
LAT0, LON0 = 38.933, -76.948
KX, KY = 111320 * math.cos(math.radians(LAT0)), 111320  # tools/fetch_terrain.py's metres per degree
def M(lat, lon): return (round((lon - LON0) * KX), round((lat - LAT0) * KY))

# ---- terrain ----
# 3DEP as fetched, but for the cells of exactly 0 m in the modern channel, which the page would take for missing data:
# they go to -0.1, still water. Done once and marked, so the script can be rerun.
T = json.load(open(HERE + "terrain.json"))
COLS, SP = T["cols"], T["spacing"]; HALF = COLS * SP / 2
FITTED = "cells of exactly 0 m set to -0.1 by battles/bladensburg/make.py"
if T.get("fitted") != FITTED:
    T["z"] = [-0.1 if v == 0 else v for v in T["z"]]; T["fitted"] = FITTED
    json.dump(T, open(HERE + "terrain.json", "w"), separators=(",", ":"))
WATER = 0.5  # the modern channel is -0.4 to 0.4 m; the banks and the town are 2 m and up
def z(p):
    c, r = int((p[0] + HALF) / SP), int((HALF - p[1]) / SP)
    return T["z"][r * COLS + c] if 0 <= c < COLS and 0 <= r < COLS else 999

# ---- plane geometry ----
def unit(v): L = math.hypot(*v); return (v[0] / L, v[1] / L)
def heading(a, b): return round(math.degrees(math.atan2(b[0] - a[0], b[1] - a[1])) % 360)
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
def box(x0, x1, y0, y1): return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
def inside(p, poly):
    x, y, c = p[0], p[1], False
    for (ax, ay), (bx, by) in zip(poly, poly[1:] + poly[:1]):
        if (ay > y) != (by > y) and x < ax + (y - ay) * (bx - ax) / (by - ay): c = not c
    return c
def band(a, b, w):  # a corridor w metres either side of the segment a-b
    n = unit((b[1] - a[1], a[0] - b[0])); return [(a[0] + w * n[0], a[1] + w * n[1]), (b[0] + w * n[0], b[1] + w * n[1]), (b[0] - w * n[0], b[1] - w * n[1]), (a[0] - w * n[0], a[1] - w * n[1])]
def label_on(pts, s, off=60):  # a label s metres along a line, `off` metres to its left, turned along it
    p = point(pts, s); q = point(pts, s + 40); t = unit((q[0] - p[0], q[1] - p[1]))
    rot = math.degrees(math.atan2(-t[1], t[0]))
    if rot > 90: rot -= 180
    if rot < -90: rot += 180
    return dict(at=[round(p[0] - t[1] * off), round(p[1] + t[0] * off)], rot=round(rot))

# ---- places ----
PLACES = {
    # OpenStreetMap
    'gw_house': (38.94126, -76.94111), 'magruder_house': (38.93898, -76.93776), 'market_master': (38.93872, -76.93693),
    'bostwick': (38.93770, -76.93453), 'lowndes': (38.93889, -76.92992),
    # ABT, about 75 m
    'bridge': (38.93865, -76.94197), 'toll': (38.93844, -76.94357), 'mill': (38.93893, -76.94404), 'tunnicliff': (38.93416, -76.95263),
    'brickyard': (38.93167, -76.95875), 'veitch': (38.92968, -76.95324), 'rockets': (38.93998, -76.93899),
}
P = {k: M(*v) for k, v in PLACES.items()}

# ---- water: the 1814 Eastern Branch, the creek, the bridge and the ford ----
# The ABT map's 19th-century river, 100 to 170 m wide past the town; the modern channel north and south of it draws from
# the DEM. West bank north to south, then the east bank back north. ABT, about 75 m.
RIVER = [(467, 1338), (378, 1226), (320, 1064), (319, 964), (349, 851), (404, 750), (460, 674), (515, 573), (570, 472), (645, 371), (719, 270),
         (716, -6), (732, -257), (748, -507), (764, -758), (774, -1009), (728, -1184),
         (828, -1185), (830, -1010), (827, -759), (811, -508), (801, -257), (785, -6), (843, 168), (819, 269), (795, 370), (746, 470),
         (671, 509), (609, 597), (547, 673), (479, 762), (424, 850), (388, 951), (382, 1051), (415, 1163), (529, 1287), (655, 1374)]
TOWN_RD = [P['toll'], P['bridge'], (591, 650), (723, 705)]
BRIDGE = band(P['toll'], (591, 650), 14)  # the bridge and its approaches, dry
FORD = box(260, 460, 1075, 1125)  # where this replay puts the 44th's ford above the bridge; the note gives no place
def wet(p): return (z(p) <= WATER or inside(p, RIVER)) and not inside(p, BRIDGE) and not inside(p, FORD)
# The creek through the Tunnicliff bridge (today Dueling Creek): the ABT line, each point moved to the lowest DEM cell
# within 80 m, so it runs in the valley the DEM shows.
def floor(p, r=80):
    return min(((z((p[0] + dx, p[1] + dy)), (p[0] + dx, p[1] + dy)) for dx in range(-r, r + 1, 10) for dy in range(-r, r + 1, 10)))[1]
CREEK = [floor(p) for p in [(-956, 169), (-749, 217), (-424, 132), (-161, 48), (38, -99), (224, -301), (132, -626), (155, -814), (405, -880)]] + [(730, -1009)]

# ---- roads ----
WASH = [P['toll'], (-96, 314), P['tunnicliff'], (-822, -227), (-1474, -822), (-2500, -1758)]  # the turnpike to the city
GEO = [P['toll'], (334, 631), (-227, 669), (-643, 730), (-768, 712), (-945, 639), (-1171, 594), (-1647, 584), (-2500, 590)]
ANNAP = [(723, 705), (1045, 699), (1419, 697), (1720, 736), (2500, 760)]
BALT = [(640, 670), (636, 747), (632, 998), (649, 1374), (660, 2500)]
RIVER_RD = [(1460, -2500), (1472, -1380), (1486, -666), (1545, 161), (1484, 337), (1284, 427), (1197, 440), (1059, 492), (1045, 699)]
SW_EDGE, W_EDGE, E_EDGE, S_EDGE = WASH[-1], GEO[-1], ANNAP[-1], RIVER_RD[0]
# British road into the town and over the bridge: the River Road, the Annapolis Road west, the town street
BR_IN = RIVER_RD + ANNAP[:1][::-1]
def wash(a, b): return stretch(WASH, a, b)
def geo(a, b): return stretch(GEO, a, b)
def street(a, b): return stretch(RIVER_RD + [(723, 705), (591, 650), P['bridge'], P['toll']], a, b)

# ---- woods ----
# The ABT map's 19th-century woodline, about 100 m, as boxes (x0, x1, y0, y1), each drawn as a rounded wood; the orchard
# too. The page puts trees wherever its noise says, outside `trees.clear`, so the clear ground is one polygon: the whole
# map with each wood cut out as a hole, joined to the map's south or north edge by a slit of no width. (The War of 1812
# skin rules a dashed edge round each of `fields`, so open ground is not laid out as fields.)
WOODS = [(-705, -240, 405, 730), (-1410, -900, -15, 430), (-485, -160, -35, 120), (-1000, -535, -870, -450), (260, 700, -910, -525),
         (1295, 1450, -690, 115), (-5, 106, 440, 623)]
def blob(x0, x1, y0, y1, k):  # a wood filling its box, its edge wavering, counter-clockwise
    cx, cy, rx, ry = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) * 0.58, (y1 - y0) * 0.58
    out = []
    for i in range(24):
        a = 2 * math.pi * i / 24; w = 1 + 0.10 * math.sin(3 * a + k) + 0.06 * math.sin(7 * a + 2 * k)
        out.append((round(cx + rx * w * math.cos(a)), round(cy + ry * w * math.sin(a))))
    return out
HOLES = [blob(*b, k) for k, b in enumerate(WOODS)]
def keyhole(holes):
    bottom, top = [], []
    for h in holes:
        lo = min(h, key=lambda p: p[1]); hi = max(h, key=lambda p: p[1])
        def clear_of(x, y0, y1): return not any(o is not h and min(q[0] for q in o) - 5 <= x <= max(q[0] for q in o) + 5 and min(q[1] for q in o) < y1 and max(q[1] for q in o) > y0 for o in holes)
        (bottom if clear_of(lo[0], -HALF, lo[1]) else top).append(h)
        assert clear_of(lo[0], -HALF, lo[1]) or clear_of(hi[0], hi[1], HALF), "no clear slit for a wood"
    def round_hole(h, start):  # clockwise from `start`, back to it
        i = h.index(start); cw = (h[i:] + h[:i])[::-1]; cw = [cw[-1]] + cw[:-1]
        return cw + [start]
    ring = [(-HALF, -HALF)]
    for h in sorted(bottom, key=lambda h: min(h, key=lambda p: p[1])[0]):
        v = min(h, key=lambda p: p[1]); ring += [(v[0], -HALF)] + round_hole(h, v) + [(v[0], -HALF)]
    ring += [(HALF, -HALF), (HALF, HALF)]
    for h in sorted(top, key=lambda h: -max(h, key=lambda p: p[1])[0]):
        v = max(h, key=lambda p: p[1]); ring += [(v[0], HALF)] + round_hole(h, v) + [(v[0], HALF)]
    return ring + [(-HALF, HALF)]
CLEAR = keyhole(HOLES)
for k, w in enumerate(WOODS):  # each wood's middle stays wooded, and the open ground round the fight stays clear
    assert not inside(((w[0] + w[1]) / 2, (w[2] + w[3]) / 2), CLEAR), (k, "keyhole")
for p in ((384, 606), (-822, -227), (1567, 649), (-206, 816), (-2400, 2400), (2400, -2400)): assert inside(p, CLEAR), (p, "keyhole")

# ---- ground ----
features = [
    dict(type="water", poly=RIVER),
    dict(type="creek", name="the creek (Dueling Creek)", pts=CREEK, **label_on(CREEK, 1450, -60)),
    dict(type="road", name="Washington Pike", pts=WASH, **label_on(WASH, 1900, 45)),
    dict(type="road", name="Georgetown Pike", pts=GEO, **label_on(GEO, 1450, 45)),
    dict(type="road", name="", pts=TOWN_RD),
    dict(type="road", name="Annapolis Road", pts=ANNAP, **label_on(ANNAP, 1000, 45)),
    dict(type="road", name="Baltimore Pike", pts=BALT, **label_on(BALT, 600, 45)),
    dict(type="road", name="River Road", pts=RIVER_RD, **label_on(RIVER_RD, 1300, 45)),
    dict(type="battery", poly=[(95, 745), (150, 755), (152, 790), (97, 784)]),  # Wadsworth's earthwork, at the ABT map's north gun group
    dict(name="Bladensburg", at=[860, 820]),
    dict(name="Lowndes Hill", at=[P['lowndes'][0], P['lowndes'][1] + 80]),
    dict(name="George Washington House", at=[P['gw_house'][0] + 170, P['gw_house'][1] + 10]),
    dict(name="Bostwick House", at=[P['bostwick'][0], P['bostwick'][1] - 60]),
    dict(name="Magruder House", at=[P['magruder_house'][0] + 20, P['magruder_house'][1] - 45]),
    dict(name="Market Master's House", at=[P['market_master'][0] + 60, P['market_master'][1] + 120]),
    dict(name="bridge", at=[P['bridge'][0] - 5, P['bridge'][1] + 2]),
    dict(name="toll gate", at=[P['toll'][0] - 70, P['toll'][1] - 30]),
    dict(name="mill", at=[P['mill'][0] - 30, P['mill'][1] + 35]),
    dict(name="orchard", at=[50, 400]),
    dict(name="Wadsworth's work (about here)", at=[110, 830]),
    dict(name="Tunnicliff bridge", at=[P['tunnicliff'][0] - 110, P['tunnicliff'][1] + 50]),
    dict(name="brickyard", at=[P['brickyard'][0] - 90, P['brickyard'][1] - 20]),
    dict(name="Veitch's Hill", at=[P['veitch'][0] + 40, P['veitch'][1] - 140]),
    dict(name="Stansbury's halt at dawn (about here)", at=[-1520, -980]),
    dict(name="to Washington", at=[SW_EDGE[0] + 330, SW_EDGE[1] + 340], rot=-42),
    dict(name="to Georgetown and Montgomery Court House", at=[-2080, 640]),
    dict(name="to Annapolis", at=[2230, 800]),
    dict(name="to Upper Marlborough", at=[1600, -2330], rot=-89),
]
WATER_LABELS = [dict(name="Eastern Branch", at=[775, -400], rot=-88)]
for f in features:
    if f.get("name") and "at" in f: assert not wet(f["at"]), (f["name"], f["at"], "a label in the water")
for f in WATER_LABELS: assert wet(f["at"]), (f["name"], f["at"], "a water's name on land")
features += WATER_LABELS

# ---- order of battle: (id, side, short, name, commander, type, strength, extra) ----
# Strengths are the note's: the American from the statements to the committee, the British brigade totals from Wikipedia
# (after Gleig) split by regiment, about 100 either way.
OOB = [
    # the first line, by the bridge
    ("balt_n", "american", "Baltimore Artillery", "Baltimore artillery, the company at Wadsworth's work north of the Georgetown road, three 6-pounders; which of the two companies is not known", "Capt. Joseph Myers or Capt. Richard Magruder", "artillery", 75, dict(guns=3)),
    ("balt_s", "american", "Baltimore Artillery", "Baltimore artillery, the company in the fork of the roads, three 6-pounders; which of the two companies is not known", "Capt. Joseph Myers or Capt. Richard Magruder", "artillery", 75, dict(guns=3)),
    ("pinkney", "american", "Pinkney", "Pinkney's riflemen, three companies of Baltimore rifles, in ambush on the battery's right", "Maj. William Pinkney (wounded)", "riflemen", 180, dict(loose=True)),
    ("barn", "american", "Ducker, Gorsuch", "Two companies posted by the barn on the battery's left, guarding the road by the mill; about 100 by guess", "Capts. Ducker and Gorsuch", "infantry", 100, {}),
    # the second line: Stansbury's brigade
    ("md5", "american", "5th Maryland", "5th Maryland Regiment, from Baltimore", "Lt. Col. Joseph Sterett", "infantry", 500, {}),
    ("schutz", "american", "Schutz", "2nd Regiment, Baltimore County drafted militia", "Col. Jonathan Schutz", "militia", 800, dict(ranks=3)),
    ("ragan", "american", "Ragan", "1st Regiment, Baltimore County drafted militia", "Col. John Ragan (captured)", "militia", 550, {}),
    ("burch3", "american", "Burch", "Burch's District artillery, three guns on the Georgetown road", "Capt. Benjamin Burch", "artillery", 90, dict(guns=3)),
    ("burch2", "american", "Burch", "Burch's District artillery, two guns on the Washington road", "Capt. Benjamin Burch", "artillery", 60, dict(guns=2)),
    ("laval", "american", "Laval", "U.S. Light Dragoons and the volunteer horse, in a ravine on the left; about 375 in all by Caldwell", "Lt. Col. Jacint Laval", "cavalry", 375, {}),
    # the third line: Smith, Scott, Barney, Beall
    ("scott", "american", "Scott", "Detachments of the 36th and 38th U.S. Infantry, the only regulars on foot", "Lt. Col. William Scott", "infantry", 350, {}),
    ("dc1", "american", "1st D.C.", "1st Regiment, District of Columbia militia", "Col. George Magruder", "militia", 535, {}),
    ("dc2", "american", "2nd D.C.", "2nd Regiment, District of Columbia militia, in reserve behind Peter's battery", "Col. William Brent", "militia", 350, {}),
    ("peter", "american", "Peter", "Peter's Georgetown battery, six guns", "Maj. George Peter", "artillery", 100, dict(guns=6)),
    ("rifles", "american", "Davidson, Stull", "Union Rifles and District Rifles", "Capts. John Davidson and John Stull", "riflemen", 230, dict(loose=True)),
    ("waring", "american", "Waring", "Waring's battalion of Maryland militia", "Maj. Waring", "militia", 150, {}),
    ("kramer", "american", "Kramer", "Kramer's battalion of Maryland drafted militia, in the woods by the creek", "Lt. Col. Kramer", "militia", 240, {}),
    ("flotilla", "american", "Flotillamen", "Barney's flotillamen, the seamen of the burnt Chesapeake flotilla, fighting as infantry", "Commodore Joshua Barney", "infantry", 400, {}),
    ("barney", "american", "Barney", "Barney's two 18-pounders, planted in the road", "Commodore Joshua Barney (wounded, captured)", "artillery", 100, dict(guns=2)),
    ("miller", "american", "Miller", "U.S. Marines with three 12-pounders, on Barney's right", "Capt. Samuel Miller (wounded)", "artillery", 110, dict(guns=3)),
    ("beall", "american", "Beall", "Beall's and Hood's Annapolis militia, on Veitch's Hill; about seven or eight hundred by Beall", "Col. William D. Beall", "militia", 750, {}),
    # Ross's army
    ("r85", "british", "85th", "85th Light Infantry, the head of Thornton's light brigade", "Col. William Thornton (wounded); Lt. Col. William Wood (wounded)", "light_infantry", 650, {}),
    ("lightcos", "british", "Light companies", "The light companies of the 4th, 21st and 44th, with the light brigade; about 300 by estimate", "Maj. Jones of the 4th", "light_infantry", 300, dict(loose=True)),
    ("marines", "british", "Marines", "The marine company and the Colonial Marines with the light brigade; about 150 by estimate", "1st Lt. Stephens RM; Capt. Reed, Colonial Marines", "light_infantry", 150, {}),
    ("r4", "british", "4th", "4th (King's Own) Foot, 1st battalion, of Brooke's brigade; about 760 by estimate", "Maj. Faunce", "infantry", 760, {}),
    ("r44", "british", "44th", "44th (East Essex) Foot, 1st battalion, of Brooke's brigade; about 700 by estimate", "Lt. Col. Mullins; Col. Arthur Brooke led the brigade", "infantry", 700, {}),
    ("rockets", "british", "Rockets", "The rocket brigade: Royal Marine Artillery and seamen, three frames; about 60 by estimate", "1st Lt. John Lawrence RMA", "artillery", 60, dict(guns=3)),
    ("ra", "british", "Royal Artillery", "Royal Artillery: a 6-pounder and two 3-pounders; about 80 by estimate", "Capt. John Michell", "artillery", 80, dict(guns=3)),
    ("r21", "british", "21st", "21st (Royal North British) Fusiliers, of the 3rd Brigade, in the rear; about 900 by estimate", "Col. Paterson", "infantry", 900, {}),
    ("rm2", "british", "2nd Royal Marines", "2nd Battalion Royal Marines, of the 3rd Brigade, in the rear; about 560 by estimate", "Maj. James Malcolm", "infantry", 560, {}),
]
BASE = {row[0]: row for row in OOB}

# ---- the clock: 24 August 1814, local mean time (UT less 5h08m) ----
def sec(t): h, m, *s = map(int, t.split(':')); return h * 3600 + m * 60 + (s[0] if s else 0)
def fmt(s): s = int(round(s)); return f"{s // 3600:02d}:{s % 3600 // 60:02d}" + (f":{s % 60:02d}" if s % 60 else "")
def plus(t, mins): return fmt(sec(t) + mins * 60)
START, END = "10:00", "17:15"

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
PACE = 4  # km/h, a column of foot on the road in the heat
def walk(t0, pts, state="column", kmh=PACE):  # keys along a path at a pace
    pts = [p for i, p in enumerate(pts) if i == 0 or math.dist(p, pts[i - 1]) > 5]
    t, out = sec(t0), []
    for i, p in enumerate(pts):
        if i: t += math.dist(pts[i - 1], p) / (kmh / 3.6)
        out.append(K(fmt(t), p, h=heading(p, pts[i + 1]) if i + 1 < len(pts) else heading(pts[i - 1], p), **(dict(state=state) if i == 0 else {})))
    return out
def move(id, t0, pts, h=None, state="line", moving="column", kmh=PACE):  # from where it stands along pts; returns the arrival time
    assert sec(t0) > sec(KEYS[id][-1]["t"]), (id, t0, "still busy until", KEYS[id][-1]["t"])
    if sec(t0) - sec(KEYS[id][-1]["t"]) > 60: at(id, plus(t0, -1))  # stand until the minute before, then turn and go
    ks = walk(t0, [last(id)] + pts, moving, kmh)
    ks[-1]["state"] = state
    if h is not None: ks[-1]["h"] = h
    keys(id, ks); return ks[-1]["t"]
def leave(id, t0, pts, moving="column", kmh=PACE):  # off the map along pts, hidden once there
    t = move(id, t0, pts, state=moving, moving=moving, kmh=kmh); at(id, plus(t, 1), state="hidden"); return t
def lose(id, t, n, **kw): at(id, t, strength=carried(id, "strength") - n, **kw)  # a loss in place, leaving casualty markers
def line(a, b, toward): return line_at(a, b, toward)

# ---- the Americans at ten: Stansbury's brigade at its dawn halt by a brickyard on the Washington road ----
# Stansbury crossed the bridge about half past three and at daylight halted near a brickyard about a mile and a half out
# (not the ABT map's brickyard on the third line). That halt is placed 2.4 km down the road from the bridge, about here.
HALT = point(WASH, 2400)
HALT_AT = {"md5": 0, "pinkney": -110, "balt_n": -170, "balt_s": -210, "barn": -250, "schutz": 120, "ragan": 230}
for id, s in HALT_AT.items():
    appear(id, START, ahead(HALT, 225, 0, s) if s else HALT, "line", h=45)
# the rest come up from the lower bridge and the city, and the British up the River Road, off the map at ten
for id in ("burch3", "burch2", "laval", "scott", "dc1", "dc2", "peter", "rifles", "waring", "kramer", "flotilla", "barney", "miller"):
    appear(id, START, SW_EDGE, "hidden", h=45)
appear("beall", START, E_EDGE, "hidden", h=270)
for id in ("r85", "lightcos", "marines", "rockets", "ra", "r4", "r44", "r21", "rm2"):
    appear(id, START, S_EDGE, "hidden", h=0)

# ---- the American posts: the ABT map's, about 75 m ----
POST = {
    "balt_n": ((124, 767), heading((124, 767), P['bridge'])), "balt_s": ((207, 540), heading((207, 540), P['bridge'])),
    "pinkney": line((272, 695), (395, 497), P['bridge']), "barn": line((142, 878), (135, 815), (600, 850)),
    "md5": line((-195, 938), (-217, 694), (300, 816)), "schutz": line((-217, 656), (-175, 512), (300, 600)),
    "ragan": line((-160, 490), (-96, 330), (300, 420)), "burch3": ((-227, 680), 90), "burch2": ((-80, 300), heading((-80, 300), P['toll'])),
    "laval": ((-430, 1050), 100),
    "scott": line((-1099, 246), (-1069, 108), (-500, 200)), "dc1": line((-1045, 82), (-964, -44), (-500, 200)),
    "dc2": line((-1135, 40), (-1057, -86), (-500, 200)), "peter": line((-957, 69), (-932, 25), (-500, 200)),
    "rifles": ((-870, 140), 60), "waring": ((-1150, -110), 50), "kramer": line((-487, 26), (-301, -101), (-300, 150)),
    "flotilla": line((-931, -148), (-850, -215), (-500, 100)), "barney": ((-822, -227), heading((-822, -227), P['tunnicliff'])),
    "miller": ((-750, -300), 55), "beall": line((-611, -382), (-420, -442), (-450, 0)),
}
# 11:00, Stansbury retraces his steps on Winder's positive orders; the 5th forms first in the orchard about eleven
# (Sterett), then Monroe moves it to the left of the line; the first line goes on to the battery and the fork.
ORCH = (50, 530)
t = move("md5", "10:40", wash(HALT, (-96, 314)) + [ORCH], h=70, state="line")
move("md5", "11:40", [POST["md5"][0]], h=POST["md5"][1])
for id, t0 in (("pinkney", "10:42"), ("balt_n", "10:44"), ("balt_s", "10:46"), ("barn", "10:48")):
    p, h = POST[id]
    route = wash(last(id), P['toll']) + ([] if id in ("pinkney", "balt_s") else geo(P['toll'], (300, 640))[1:])
    move(id, t0, route + [p], h=h)
for id, t0 in (("ragan", "10:56"), ("schutz", "10:59")):
    p, h = POST[id]
    move(id, t0, wash(last(id), (-96, 314)) + [p], h=h)
# Burch from the lower bridge, relieved at ten; Laval with Winder. Smith's brigade, Scott, Peter and Barney, who "came up
# in a trot", enter by the turnpike from 11:40 and take their ground by 12:25, barely before the action (the note's times).
ARRIVE = [("burch3", "11:05", 6), ("burch2", "11:06", 6), ("laval", "11:25", 8), ("barney", "11:39", 6.5), ("scott", "11:40", 5), ("peter", "11:42", 5), ("dc1", "11:44", 5),
          ("rifles", "11:46", 5), ("dc2", "11:48", 5), ("kramer", "11:50", 5), ("waring", "11:52", 5),
          ("miller", "11:55", 6), ("flotilla", "11:57", 5.8)]
THIRD = [id for id, *_ in ARRIVE[3:]]
for id, t0, kmh in ARRIVE:
    p, h = POST[id]
    at(id, plus(t0, -1), state="column")
    if id in ("burch3", "laval"):
        route = wash(SW_EDGE, (-96, 314)) + ([(-227, 600)] if id == "burch3" else [(-300, 700), (-430, 900)])
    elif id == "burch2": route = wash(SW_EDGE, (-96, 314))
    elif id == "kramer": route = wash(SW_EDGE, (-560, 0)) + [(-500, -60)]
    else: route = wash(SW_EDGE, ahead(p, 225, 120))
    t = move(id, t0, route + [p], h=h, kmh=kmh)
    assert id not in THIRD or sec(t) <= sec("12:25"), (id, t, "the third line takes its ground by 12:25")

# Beall's Annapolis men come in by the Annapolis Road, through the town and over the bridge just ahead of the British,
# and are sent to the high hill on the right of the road: Veitch's Hill. They leave the turnpike at the Tunnicliff bridge,
# off the road the third line is coming up.
at("beall", "11:24", state="column")
move("beall", "11:25", stretch(ANNAP, E_EDGE, (723, 705)) + [(591, 650), P['bridge'], P['toll']] + wash(P['toll'], P['tunnicliff']) + [(-470, -150), POST["beall"][0]], h=POST["beall"][1])

# ---- the British: up the River Road from the south, onto Lowndes Hill and round Bostwick House by noon ----
# Light brigade first, then the rockets and guns, Brooke's brigade, and the 3rd Brigade well behind.
HILL = {"r85": ((1150, 560), 280), "lightcos": ((1230, 600), 280), "marines": ((1100, 480), 280), "rockets": ((1300, 520), 290), "ra": ((1340, 560), 290),
        "r4": ((1440, 470), 290), "r44": ((1500, 610), 290), "r21": ((1520, 330), 300), "rm2": ((1620, 430), 300)}
ENTER = [("lightcos", "11:00"), ("r85", "11:04"), ("marines", "11:10"), ("rockets", "11:14"), ("ra", "11:17"), ("r44", "11:20"), ("r4", "11:26"),
         ("r21", "13:55"), ("rm2", "14:05")]
for id, t0 in ENTER:
    p, h = HILL[id]
    at(id, plus(t0, -1), state="column")
    move(id, t0, stretch(RIVER_RD, S_EDGE, (1545, 161)) + [p], h=h)

# 12:10, the light brigade comes down the Annapolis Road into the town; the battery opens on it in the street
TOWN_END = (640, 668)  # the east end of the bridge, in the town
move("r85", "12:12", [(1059, 600), (1045, 699), (723, 705), TOWN_END], h=250, state="column")
move("lightcos", "12:10", [(1045, 699), (723, 705), (760, 660)], h=250, state="column")
move("marines", "12:12", [(1045, 699), (800, 690)], h=250, state="column")
move("rockets", "12:12", [(1045, 699), P['rockets']], h=245, state="line")
move("ra", "12:14", [(1045, 699), (723, 705), (700, 625)], h=250, state="line")
at("rockets", "12:24:10", state="firing"); at("ra", "12:25", state="firing")
for id in ("balt_n", "balt_s"): at(id, "12:15", state="firing")
at("pinkney", "12:18", state="firing")
# the first rush onto the bridge is stopped by the battery and the riflemen; the column halts there and goes again
SPAN = [TOWN_END, (591, 650), P['bridge'], P['toll']]
STOP = point(SPAN, 84)
move("r85", "12:26:50", [STOP], h=250, state="column", moving="column", kmh=5.5)
lose("r85", "12:27:47", 25)
# 12:30, after several attempts, Thornton is over (ABT), and a smaller force fords
move("r85", "12:28:05", stretch(SPAN, STOP, P['toll'])[1:] + [(330, 600)], h=250, state="charge", moving="column", kmh=5.5)
lose("r85", "12:33", 10, state="firing")
move("lightcos", "12:29", [TOWN_END, P['bridge'], P['toll'], (330, 520)], h=230, state="firing", moving="column", kmh=5.8)
move("marines", "12:31", [TOWN_END, P['bridge'], P['toll'], (300, 660)], h=270, state="firing", moving="column", kmh=5.8)
# the first line gives way: the riflemen fall back on the 5th, the Baltimore guns withdraw, one spiked and left
lose("pinkney", "12:34:30", 10)
move("pinkney", "12:35", [(-60, 780)], h=90, state="line", moving="retreat", kmh=5.8)
lose("balt_s", "12:37", 10)
move("balt_n", "12:37:40", geo((300, 640), (-500, 724))[1:], h=90, state="line", moving="retreat", kmh=5.8)
move("balt_s", "12:37:30", [(0, 600), (-300, 720)], h=90, state="line", moving="retreat", kmh=5.8)
move("barn", "12:38", [(-120, 900)], h=90, state="line", moving="retreat", kmh=5.8)
# the British light troops come on through the orchard
move("r85", "12:38", [(40, 560)], h=255, state="firing", moving="column")
move("lightcos", "12:37", [(80, 430)], h=250, state="firing", moving="column")
move("marines", "12:38", [(120, 680)], h=265, state="firing", moving="column")

# Brooke's brigade: the 4th over the bridge behind the light brigade; the 44th to a ford above it, onto the American left
move("r4", "12:28", [(1045, 699), (723, 705), TOWN_END], h=250, state="column")
move("r4", "12:43", [P['bridge'], P['toll'], (250, 560)], h=250, state="line")
move("r44", "12:12", [(1450, 700), (1045, 699), (723, 705), (640, 690), (636, 747), (632, 998), (560, 1100)], h=270, state="column")
move("r44", "12:41", [(470, 1100), (280, 1100), (200, 1050)], h=250, state="column", moving="column", kmh=3)
move("r44", "12:50", [(60, 990)], h=250, state="line")

# 12:45, Thornton attacks the second line. Winder sends the 5th forward; rockets fly low over Schutz and Ragan and both
# regiments run; then the 5th, Burch's guns and Laval's horse go too. The right and centre broke first, then the left.
for id in ("md5", "schutz", "ragan"): at(id, "12:40", state="firing")
for id in ("burch3", "burch2"): at(id, "12:46:30", state="firing")
move("md5", "12:45:20", [(-110, 800)], h=95, state="firing", moving="line")
move("r85", "12:45", [(-20, 520)], h=260, state="charge", moving="charge", kmh=5)
move("lightcos", "12:45", [(-10, 380)], h=255, state="charge", moving="charge", kmh=5)
lose("schutz", "12:47", 10)
ROUT_W = geo((-643, 730), W_EDGE)
leave("ragan", "12:49", [(-400, 560), (-760, 700)] + ROUT_W, moving="rout", kmh=5.8)
leave("schutz", "12:50", [(-500, 650)] + ROUT_W, moving="rout", kmh=5.8)
lose("md5", "12:52", 10)
move("pinkney", "12:53", [(-500, 760)], moving="retreat", kmh=5.8); leave("pinkney", "12:59", ROUT_W, moving="retreat", kmh=5)
leave("md5", "12:55", [(-400, 760)] + ROUT_W, moving="rout", kmh=5.8)
leave("burch3", "12:57", geo((-227, 669), W_EDGE), moving="retreat", kmh=5.8)
leave("burch2", "12:58", wash((-80, 300), SW_EDGE), moving="retreat", kmh=5.8)
leave("laval", "12:55:40", [(-700, 950), (-1200, 800)] + geo((-1171, 594), W_EDGE)[1:], moving="retreat", kmh=5)
leave("balt_n", "12:56", ROUT_W, moving="retreat", kmh=5.8)
leave("balt_s", "12:56", [(-643, 730)] + ROUT_W, moving="retreat", kmh=5.8)
leave("barn", "12:56", [(-400, 900), (-643, 730)] + ROUT_W, moving="rout", kmh=5.8)
move("r85", "12:58", [(-150, 420)], h=240, state="line", moving="line")
move("lightcos", "12:58", [(-100, 300)], h=235, state="line", moving="line")
move("marines", "12:50", [(-60, 640)], h=250, state="line", moving="line")
move("r4", "12:50", [(60, 480)], h=245, state="line")
lose("r4", "12:58", 6)

# 13:00, Brooke's brigade moves along the Georgetown Pike against the left of the third line (ABT); the 44th leads
move("r44", "13:00", [(-100, 900), (-227, 669)] + geo((-227, 669), (-945, 639))[1:] + [(-1150, 520), (-1267, 423)], h=150, state="firing")
# 13:15, Thornton crosses the Tunnicliff bridge at Kramer, who is driven from the woods and falls back on Beall
move("r85", "13:07:40", wash((-96, 314), P['tunnicliff']) + [(-470, 70)], h=225, state="charge", moving="column")
move("marines", "13:02", wash((-96, 314), P['tunnicliff']) + [(-380, 40)], h=210, state="charge", moving="column")
move("lightcos", "13:03", [(-250, 180), (-300, 60)], h=225, state="firing")
at("kramer", "13:14", state="firing")
move("kramer", "13:15:40", [(-560, -280), (-470, -510)], h=17, state="line", moving="retreat", kmh=5.8)
move("r4", "13:03", wash((-96, 314), P['tunnicliff'])[:-1] + [(-330, 180)], h=225, state="line")

# Barney's 18-pounder clears the road; the light brigade tries the road twice, then the open field on his right
for id in ("barney", "miller", "peter"): at(id, "13:15", state="firing")
for id in ("flotilla", "dc1", "scott", "rifles"): at(id, "13:17", state="firing")
move("r85", "13:17", [(-600, -40)], h=230, state="charge", moving="charge", kmh=5)
lose("r85", "13:19:10", 15)
move("r85", "13:19:15", [(-545, 15)], h=230, state="line", moving="retreat", kmh=5)
move("r85", "13:20:15", [(-610, -50)], h=230, state="charge", moving="charge", kmh=5)
lose("r85", "13:21:25", 15)
move("r85", "13:21:30", [(-520, 20)], h=230, state="firing", moving="retreat", kmh=5)
move("marines", "13:21", [(-470, -100), (-560, -170)], h=245, state="charge", moving="charge", kmh=5)
lose("marines", "13:24:30", 6)
move("marines", "13:25", [(-470, -110)], h=245, state="firing", moving="retreat", kmh=5)
move("flotilla", "13:24", [ahead(POST["flotilla"][0], POST["flotilla"][1], 90)], h=POST["flotilla"][1], state="charge", moving="charge", kmh=5)
lose("flotilla", "13:26", 10)
move("flotilla", "13:26:30", [POST["flotilla"][0]], h=POST["flotilla"][1], state="firing", moving="retreat", kmh=5)

# 13:30, Winder orders the third line back; only Smith's and Scott's men get the order (ABT). Barney's ammunition
# carts go off without notice. The 44th comes in on the left of the line.
lose("r44", "13:25", 15)
for id in ("scott", "dc1", "dc2", "peter", "rifles", "waring"): at(id, "13:29", state="line")
for i, id in enumerate(("scott", "dc2", "waring", "dc1", "rifles", "peter")):
    leave(id, plus("13:31", i), wash(ahead(last(id), 225, 150), SW_EDGE), moving="retreat", kmh=5)
move("r44", "13:33", [(-1150, 120)], h=170, state="firing")
move("r4", "13:30", [(-600, 120)], h=225, state="firing")
lose("r4", "13:40", 40)

# 13:45, two or three hundred of the enemy go up the hill at Beall, who gives way after a shot or two
move("lightcos", "13:32", [(-150, -100), (-300, -330)], h=270, state="firing", moving="column")
move("lightcos", "13:45:10", [(-440, -380)], h=290, state="firing", moving="line")
at("beall", "13:45:30", state="firing")
leave("beall", "13:46:40", [(-750, -700)] + wash((-1474, -822), SW_EDGE)[1:], moving="rout", kmh=5.8)
leave("kramer", "13:47:30", [(-800, -720)] + wash((-1474, -822), SW_EDGE)[1:], moving="rout", kmh=5.8)
lose("lightcos", "13:56", 15)

# 14:00, Thornton's brigade, now under Ross, comes at Barney twice more and turns his right; the 4th and 44th close on
# his left. Out of ammunition and shot in the thigh, Barney orders his men off, is left, and is taken.
move("r85", "13:55:20", [(-700, -150)], h=230, state="charge", moving="charge", kmh=5)
move("r4", "13:56", [(-830, -50)], h=200, state="charge", moving="charge", kmh=5)
move("r44", "13:52", [(-1000, -130)], h=120, state="firing", moving="line")
move("lightcos", "13:57", [(-700, -330)], h=300, state="line", moving="charge", kmh=5)
lose("r85", "14:00", 14); lose("r4", "14:00", 41); lose("r44", "14:00", 34)
lose("barney", "13:58", 10); lose("miller", "13:58", 10)
# the gun crews left at the guns are taken with them: prisoners, not fallen, so their strength stays
leave("flotilla", "13:59:30", wash((-822, -227), SW_EDGE), moving="retreat", kmh=5)
at("barney", "14:00", state="surrender"); at("miller", "14:00", state="surrender")

# ---- after: two hours' rest, the rear brigade comes up, then the march on Washington ----
# Cockburn gives the army "about two hours rest". The order of march to the city is inferred: the 3rd Brigade, which
# had not fought, first, then the rest; the guns, the rockets and Thornton's wounded stay at Bladensburg for this replay.
move("r85", "14:10", [(-640, -120)], h=225, state="line"); move("marines", "14:10", [(-560, -120)], h=225, state="line")
move("r4", "14:12", [(-760, -40)], h=225, state="line"); move("r44", "14:15", [(-930, -60)], h=200, state="line")
at("rockets", "13:10", state="line"); at("ra", "12:50", state="line")
move("ra", "13:05", [TOWN_END, P['toll'], (100, 560)], h=240, state="line")
move("rockets", "14:30", [(723, 705), TOWN_END, P['toll']], h=240, state="line")
move("r21", "15:10", [(1059, 600), (1045, 699), (723, 705), TOWN_END, P['bridge'], P['toll']] + wash(P['toll'], (-700, -125)), h=225, state="column")
move("rm2", "15:16", [(1059, 600), (1045, 699), (723, 705), TOWN_END, P['bridge'], P['toll']] + wash(P['toll'], (-640, -70)), h=225, state="column")
for id, t0 in (("r21", "16:00"), ("rm2", "16:04"), ("r44", "16:10"), ("r4", "16:16"), ("lightcos", "16:22"), ("marines", "16:26"), ("r85", "16:30")):
    leave(id, t0, wash(last(id), SW_EDGE), moving="column")
for id in KEYS:
    assert sec(KEYS[id][-1]["t"]) <= sec(END), (id, KEYS[id][-1]["t"], "after the end of the battle clock")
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
TOP = {"infantry": 6, "light_infantry": 6, "militia": 6, "riflemen": 6, "artillery": 8, "cavalry": 15}  # km/h, the fastest any leg may go
for id, side, short, name, commander, type, strength, extra in OOB:
    ks, state, h = KEYS[id], None, None
    for a, b in zip(ks, ks[1:]):
        state, h = a.get("state", state), a.get("h", h)
        assert sec(b["t"]) > sec(a["t"]), (id, a["t"], b["t"])
        if state == "hidden": continue
        moved = (a["x"], a["y"]) != (b["x"], b["y"])
        assert not (moved and sec(b["t"]) - sec(a["t"]) > 3 * 3600), (id, a["t"], b["t"], "a march leg over three hours")
        kmh = math.dist((a["x"], a["y"]), (b["x"], b["y"])) / (sec(b["t"]) - sec(a["t"])) * 3.6
        assert kmh <= TOP[type], (id, a["t"], b["t"], f"{kmh:.1f} km/h")
        for f in (i / 20 for i in range(1, 20)):
            q = (a["x"] + f * (b["x"] - a["x"]), a["y"] + f * (b["y"] - a["y"]))
            assert not wet(q), (id, a["t"], b["t"], q, "a leg through the water")
    state, h, men = None, None, strength
    for k in ks:  # the centre and both ends of the front stay on land at every key, and inside the map
        state, h, men = k.get("state", state), k.get("h", h), k.get("strength", men)
        if state == "hidden": continue
        assert abs(k["x"]) <= HALF and abs(k["y"]) <= HALF, (id, k["t"], "off the map")
        F = frontage(type, extra, state, men)
        for off in (0, -F / 2, F / 2): assert not wet(ahead((k["x"], k["y"]), h, 0, off)), (id, k["t"], (k["x"], k["y"]), state, off, "afloat")
    units.append(dict(id=id, side=side, name=name, short=short, commander=commander, type=type, strength=strength, keys=ks, **extra))

def drawn(side):  # men drawn as fallen: one marker per menPerDot men lost between keys, as sim.js fallenMarkers counts them
    n = 0
    for u in units:
        if u["side"] != side: continue
        men = [k.get("strength") for k in u["keys"]]
        for i in range(len(men)): men[i] = men[i] if men[i] is not None else (men[i - 1] if i else u["strength"])
        n += sum(a // 10 - b // 10 for a, b in zip(men, men[1:]))
    return n * 10
assert drawn("american") == 70, (drawn("american"), "the outcome says seventy drawn, inside the note's 40 to 77 killed and wounded")

# ---- chapters: (time, title, text, camera centre, metres across, playback speed, when) ----
# `when` holds a clock time a source records; without one the card gives the nearest hour. Times are the ABT map's
# where it gives one; the American statements put the opening at half past twelve or one and the end about two.
CHAPTERS = [
    ("10:00", "The morning of the 24th", "Ross's army, about 4,500 men, landed at Benedict on the Patuxent on the 19th and 20th and has marched by Nottingham and Upper Marlborough; at daylight it moves on Bladensburg. Brig. Gen. William Winder's army fell back into Washington over the lower Eastern Branch bridge last night. Brig. Gen. Tobias Stansbury's Maryland brigade gave up Lowndes Hill and crossed the bridge at Bladensburg about half past three, and halted at daylight near a brickyard about a mile and a half out, here on the Washington road; it is not the brickyard on the heights. About ten, Winder learns the British have turned the head of their column toward Bladensburg. Bladensburg is on the road to Washington. The question is whether Winder's army, most of it militia, can hold the bridge and the heights behind it.", (-700, -200), 4800, 300, "about 10 AM"),
    ("10:38", "Stansbury goes back", "Winder's positive orders turn Stansbury round, and his men retrace their steps. About eleven the 5th Maryland countermarches and forms in the orchard on the west side of the bridge. Pinkney's riflemen and two Baltimore gun companies, six 6-pounders, go on to the battery by the bridge; Schutz's and Ragan's Baltimore County regiments form about 230 yards above the orchard.", (-400, 0), 3000, 120, "about 11 AM"),
    ("11:55", "The third line", "Smith's District brigade, Scott's regulars and Peter's six guns come up the turnpike from the city in the heat, and Barney's flotillamen after them at a trot; they barely reach the ground before the action. Over the next half hour Smith takes ground on the heights at the District line, behind Stansbury: Scott on the left, Magruder's regiment with Peter's battery, Brent's in reserve, Kramer's battalion forward in the woods by the creek. Barney plants his two 18-pounders in the road, with Miller's marines and three 12-pounders on his right. Monroe has moved the 5th from the orchard to the left of Stansbury's line.", (-1200, -450), 2900, 60, None),
    ("12:02", "Lowndes Hill", "About noon the British are seen coming by the River Road and halt on the heights beyond the town, by the American report for about twenty minutes. Ross watches from Lowndes Hill behind Bostwick House. Winder reaches the bridge as Beall's Annapolis militia, about seven or eight hundred, come into Bladensburg by another road; they cross the bridge about half an hour before the action and are sent to Veitch's Hill, on the right of the turnpike.", (900, 450), 2200, 60, "about noon"),
    ("12:10", "Into the town", "Thornton's light brigade, the 85th and the light companies of the army, comes down the street toward the bridge, and the battery opens on it. Brooke's brigade, the 4th and the 44th, follows into the town. Cockburn found the Americans drawn up in force on a rising ground beyond the town.", (750, 620), 1700, 30, None),
    ("12:24", "The bridge", "The rocket brigade opens from the town, and rockets fly over the American lines. President Madison, Monroe, Armstrong and others have been on the field until now. Thornton's first rush over the bridge is stopped by the Baltimore guns and Pinkney's riflemen. At half past twelve, after several attempts, the light brigade is over, while a smaller force fords the river.", (420, 640), 900, 10, "about half past 12"),
    ("12:33", "The first line driven", "The light troops spread out on the west bank. Pinkney is wounded, and his riflemen fall back on the 5th, its left with nothing to protect it. The Baltimore guns, with only round shot, withdraw, one spiked and left. The British come on through the trees of the orchard. Above the bridge the 44th crosses at a ford toward the American left.", (180, 650), 1300, 20, "just after half past 12"),
    ("12:44", "Rockets and the second line", "At a quarter to one Thornton attacks the second line. Winder sends the 5th forward to sustain the artillery, and Burch's guns fire. The rockets come lower over Schutz's and Ragan's regiments, and a universal flight of the two regiments follows. The right and centre break first.", (-100, 620), 1300, 10, "a quarter to 1"),
    ("12:54", "Down the Georgetown road", "The 5th, left alone, falls back and breaks, sweeping Laval's horse with it. Burch is ordered to limber and retreat. Stansbury's men go off to the right on the Georgetown road toward Montgomery Court House.", (-650, 680), 2000, 20, None),
    ("13:00", "Brooke on the left", "At one, Brooke's 2nd Brigade moves along the Georgetown Pike to come at the left of the third line, the 44th leading; the 4th presses down the turnpike against the American right.", (-650, 550), 2000, 20, "1 PM"),
    ("13:14", "The Tunnicliff bridge", "At a quarter past one Thornton crosses the Tunnicliff bridge at Kramer, whose battalion is driven from the woods by the creek and falls back on Beall. The column comes on up the road and halts in front of Barney's battery, and an 18-pounder clears the road. Two more attempts fail. An attempt on his right, across an open field, meets the 12-pounders, Miller's marines and the flotillamen, and Barney's men counterattack. Thornton is badly wounded.", (-550, 0), 1300, 10, "a quarter past 1"),
    ("13:29", "Winder's order", "At half past one Winder orders the third line back; only Smith's and Scott's men on the left receive it, and they fall back toward Washington. Barney's ammunition train leaves without notice, which will leave his guns out of ammunition.", (-900, -100), 1800, 20, "half past 1"),
    ("13:45", "Veitch's Hill", "Two or three hundred of the enemy push up the hill toward Beall's men, who retire after a shot or two, Barney wrote. Kramer's men go with them.", (-550, -380), 1300, 10, None),
    ("13:55", "Barney taken", "At two, Thornton's brigade, now under Ross, attacks Barney's position twice, then shifts to the American right flank and drives it back. Out of ammunition and wounded in the thigh, Barney orders the retreat and is left on the field. Ross and Cockburn have his wound dressed and parole him, and he is carried to Bladensburg. The battle has lasted about an hour and a half; by the committee's report it ended about two, or before.", (-780, -170), 1100, 10, "about 2 PM"),
    ("14:10", "The field", "The British hold the field; Cockburn put the division that won it at not more than fifteen hundred men. Ross's return gives 64 killed and 185 wounded: the 4th lost 87, the 85th 79, the 44th 49; Thornton, Wood and Brown of the 85th are left at Bladensburg. The Americans lost perhaps 10 to 26 killed and 30 to 51 wounded, and about a hundred taken; ten guns were lost.", (-750, 0), 2600, 120, None),
    ("16:00", "On to Washington", "After about two hours' rest, with the 3rd Brigade come up from the rear, the army moves on Washington by the turnpike; the order of march here is inferred. Ross reaches the city at eight that night. Smith's men rallied on the heights west of the turnpike gate and fell back by Georgetown to Tenleytown; the army gathered at Montgomery Court House on the 25th.", (-900, -500), 3600, 120, "about 4 PM"),
]
# Each chapter as the narrator speaks it (docs/specs/narration.md, Period scripts): the same facts in the prose of an
# officer's letter or dispatch of 1814, numbers written as they are said.
# Chapters whose line waits for the line before to end, so it is not cut off (docs/specs/narration.md, The line and
# its chapter). Their title and caption wait with it; the map does not.
JOINED = {"Lowndes Hill", "Into the town"}
# Chapters whose script is cut to fit its time on screen: it may leave facts out, which the panel still shows.
BRIEF = {"The third line", "Lowndes Hill"}

NARRATION = {
    "The morning of the 24th": "Upon the morning of the twenty-fourth, Ross's army, some four thousand five hundred men, marched upon Bladensburg, which lay upon the road to Washington. Winder's army, the most part of it militia, had fallen back into the city the night before; and Stansbury's Maryland brigade had given up Lowndes Hill and the bridge at half past three in the morning. About ten o'clock Winder learned which way the British had turned. The ground given up in the dark must now be held by daylight.",
    "Stansbury goes back": "Winder's positive orders turned Stansbury about, and his men retraced their steps. The Fifth Maryland formed in the orchard on the west side of the bridge; Pinkney's riflemen and six Baltimore guns took post at the battery beside it; whilst Schutz's and Ragan's regiments, drafted militia of Baltimore County, formed two hundred and thirty yards above the orchard.",
    "The third line": "Behind them, Smith's District brigade and Scott's regulars came up the turnpike from the city in the heat, and Commodore Barney's flotillamen at a trot: seamen of the burnt Chesapeake flotilla, fighting as infantry. Barney planted his two eighteen-pounders in the road.",
    "Lowndes Hill": "About noon the British were seen coming by the River Road; and Ross watched from Lowndes Hill, the very ground Stansbury had given up in the night.",
    "Into the town": "Thornton's light brigade came down the street toward the bridge, and the Baltimore battery opened upon it. Beyond the town, as Cockburn saw it, the Americans stood in force upon a rising ground: three lines, one behind another, from the orchard back to the heights.",
    "The bridge": "The rocket brigade opened from the town, and the rockets flew over the American lines. President Madison, with Monroe and Armstrong, had been upon the field until that hour. Thornton's first rush over the bridge was stopped by the Baltimore guns and Pinkney's riflemen; he tried it again, and again; and at half past twelve the light brigade was over, whilst a smaller force forded the river.",
    "The first line driven": "Once across, the light troops spread themselves out upon the west bank. Pinkney was wounded, and his riflemen fell back upon the Fifth, whose left had nothing to protect it. The Baltimore guns, having only round shot, withdrew, one of them spiked and left. Above the bridge, meanwhile, the Forty-fourth crossed at a ford toward the American left.",
    "Rockets and the second line": "At a quarter to one Thornton came on against the second line. Winder sent the Fifth forward to sustain the artillery, and Burch's guns opened. Then the rockets came lower, over the heads of Schutz's and Ragan's regiments; and a universal flight of the two regiments followed, the right and centre being the first to break.",
    "Down the Georgetown road": "The Fifth, left alone, fell back and broke, sweeping Laval's horse with it; and Stansbury's men went off by the Georgetown road, toward Montgomery Court House.",
    "Brooke on the left": "At one o'clock Brooke's brigade came up: the Forty-fourth along the Georgetown Pike against the left of the third line, the Fourth down the turnpike against its right. Upon the heights stood all that was left of Winder's army in the field, with Barney's guns planted in the road.",
    "The Tunnicliff bridge": "At a quarter past one Thornton crossed the Tunnicliff bridge, drove Kramer's battalion from the woods by the creek, and came on up the road, straight upon Barney's battery. A single eighteen-pounder cleared the road. Two more attempts failed. Thornton then tried across an open field upon Barney's right, and met the twelve-pounders, Miller's marines and the flotillamen; and Barney's seamen counterattacked. Thornton was badly wounded. For a time, the sailors of a burnt flotilla held the road to Washington that two lines of militia had given up.",
    "Winder's order": "At half past one Winder ordered the third line back. Only Smith's and Scott's men upon the left received the order; they fell back toward Washington, and left Barney's seamen, Miller's marines and Beall's militia standing upon the right. Worse, Barney's ammunition train went off without notice, which was to leave his guns with nothing to fire.",
    "Veitch's Hill": "Two or three hundred of the British pushed up Veitch's Hill toward Beall's Annapolis militia, who retired, as Barney wrote, after a shot or two; and Kramer's men went with them. Barney's right was now open.",
    "Barney taken": "At two o'clock Thornton's brigade, now under Ross himself, came on twice more against Barney's position, then turned the open right flank and drove it back. Barney, out of ammunition and wounded in the thigh, ordered the retreat, and was left upon the field. Ross and Cockburn had his wound dressed, and paroled him; and he was carried to Bladensburg. The battle had lasted about an hour and a half.",
    "The field": "The British held the field. Cockburn put the division that had won it at not more than fifteen hundred men, against an American army of five to seven thousand. Ross's return gave sixty-four killed and a hundred and eighty-five wounded: more men struck down than the beaten army had lost. Winder's army had not been destroyed upon the field; it had been routed off it.",
    "On to Washington": "After about two hours' rest, the British army moved upon Washington by the turnpike that Barney had held. Smith's men rallied for a time upon the heights west of the turnpike gate, then fell back by Georgetown; and Winder's army gathered at Montgomery Court House upon the twenty-fifth. Ross reached the city at eight o'clock that night.",
}
assert set(NARRATION) == {c[1] for c in CHAPTERS}, "every chapter has a narration script, and no script lacks a chapter"
# Cues (ADR-0038): words of a chapter's line tied to the moment of the action they name, a sound, or both, in the order
# they are spoken. `at` is the words, and the cue's moment is the first of them. `t` is the time of the action, a key of
# `unit` above: while the line is read, the clock follows the voice to it. `sound` says what is heard, and `take` is the
# library take that stands in for it until Dave auditions it; a sound with no take is on the search list.
# Moved to the narrator's order, all reconstructed (see sources): Stansbury's chapter to 10:38 and Ragan's and Schutz's
# start to 10:56 and 10:59; Barney's guns first up the turnpike, at 11:39; Thornton's street march, his rush and halt on
# the bridge (still over at 12:30); Pinkney's and the Baltimore guns' withdrawal; Burch opening, Laval going; the
# Tunnicliff chapter to 13:14, Thornton there at a quarter past, and his attempts on Barney, the marines' and the
# flotillamen's at 13:17 to 13:26; Beall and Kramer at 13:46; the light companies on Barney's right and Barney taken at 14:00.
def cue(at_, t=None, unit=None, state=None, sound=None, take=None):
    c = dict(at=at_, t=t, unit=unit, state=state, sound=sound, take=take)
    return {k: v for k, v in c.items() if v is not None}
CUES = {
    "Stansbury goes back": [cue("turned Stansbury about", "10:40", "md5", "column"), cue("formed in the orchard", "11:11:29", "md5", "line"),
                            cue("Pinkney's riflemen", "11:20:20", "pinkney", "line"), cue("took post at the battery", "11:27:50", "balt_s", "line"),
                            cue("formed two hundred and thirty yards", "11:32:47", "schutz", "line")],
    "The third line": [cue("Scott's regulars came up", "11:56", "scott", "column"), cue("Commodore Barney's flotillamen", "11:58", "flotilla", "column"),
                       cue("Barney planted his two", "11:59:58", "barney", "line")],
    "Lowndes Hill": [cue("the British were seen coming", "12:05:30", "r4", "column")],
    "Into the town": [cue("came down the street", "12:13", "r85", "column"),
                      cue("battery opened upon it", "12:15", "balt_n", "firing", sound="the Baltimore battery's six-pounders opening", take="flintlock/gun-4.m4a")],
    "The bridge": [cue("opened from the town", "12:24:10", "rockets", "firing", sound="Congreve rockets launching from the town", take="flintlock/rocket-1.m4a"),
                   cue("first rush over the bridge", "12:26:50", "r85", "column"),
                   cue("stopped by the Baltimore guns", "12:27:45", "r85", "column", sound="the Baltimore guns firing down the bridge", take="flintlock/gun-7.m4a"),
                   cue("tried it again", "12:28:05", "r85", "column"), cue("the light brigade was over", "12:30", "r85", "column")],
    "The first line driven": [cue("spread themselves out", "12:34:02", "lightcos", "firing", sound="the light troops' scattered fire", take="flintlock/scatter-3.m4a"),
                              cue("his riflemen fell back", "12:35", "pinkney", "retreat"), cue("withdrew", "12:37:30", "balt_s", "retreat"),
                              cue("Forty-fourth crossed at a ford", "12:43", "r44", "column")],
    "Rockets and the second line": [cue("came on against the second line", "12:45", "r85", "charge"), cue("sent the Fifth forward", "12:45:20", "md5", "line"),
                                    cue("Burch's guns opened", "12:46:30", "burch3", "firing", sound="Burch's guns opening", take="flintlock/gun-5.m4a"),
                                    cue("the rockets came lower", "12:47:15", "rockets", "firing", sound="rockets screaming low over the militia's heads", take="flintlock/rocket-2.m4a"),
                                    cue("a universal flight", "12:49", "ragan", "rout"), cue("the right and centre", "12:50", "schutz", "rout")],
    "Down the Georgetown road": [cue("fell back and broke", "12:55", "md5", "rout"), cue("sweeping Laval's horse", "12:55:40", "laval", "retreat"),
                                 cue("Stansbury's men went off", "12:57", "balt_n", "retreat")],
    "Brooke on the left": [cue("the Forty-fourth along the Georgetown Pike", "13:01", "r44", "column"), cue("the Fourth down the turnpike", "13:03:15", "r4", "column")],
    "The Tunnicliff bridge": [cue("crossed the Tunnicliff bridge", "13:14:48", "r85", "column"), cue("drove Kramer's battalion", "13:15:40", "kramer", "retreat"),
                              cue("came on up the road", "13:17:10", "r85", "charge"),
                              cue("A single eighteen-pounder", "13:18:30", "barney", "firing", sound="one eighteen-pounder firing down the road", take="flintlock/gun-7.m4a"),
                              cue("cleared the road", "13:19:15", "r85", "retreat"), cue("attempts failed", "13:20:15", "r85", "charge"),
                              cue("tried across an open field", "13:21:10", "marines", "charge"),
                              cue("met the twelve-pounders", "13:22:30", "miller", "firing", sound="Miller's three twelve-pounders firing", take="flintlock/gun-6.m4a"),
                              cue("Barney's seamen counterattacked", "13:24", "flotilla", "charge")],
    "Winder's order": [cue("they fell back toward Washington", "13:31", "scott", "retreat")],
    "Veitch's Hill": [cue("pushed up Veitch's Hill", "13:45:10", "lightcos", "line"), cue("who retired", "13:46:40", "beall", "rout"),
                      cue("a shot or two", unit="beall", sound="a shot or two from the militia", take="flintlock/scatter-1.m4a"),
                      cue("Kramer's men went with them", "13:47:30", "kramer", "rout")],
    "Barney taken": [cue("came on twice more", "13:55:20", "r85", "charge", sound="musketry as the light brigade comes on", take="common/volley-5.m4a"),
                     cue("turned the open right flank", "13:57", "lightcos", "charge"), cue("ordered the retreat", "13:59:30", "flotilla", "retreat"),
                     cue("was left upon the field", "14:00", "barney", "surrender")],
    "On to Washington": [cue("moved upon Washington", "16:00:30", "r21", "column")],
}
assert set(CUES) <= set(NARRATION), set(CUES) - set(NARRATION)
events = [dict(t=t, title=a, text=b, narration=NARRATION[a], **({"joined": True} if a in JOINED else {}), **({"brief": True} if a in BRIEF else {}),
               at=list(at_), view=v, speed=s, **({"when": w} if w else {}), **({"cues": CUES[a]} if a in CUES else {})) for t, a, b, at_, v, s, w in CHAPTERS]
for e in events:  # without `when` the card speaks the nearest hour (chapterWhen in the page), so it must be near the frame's clock
    s = sec(e["t"]); hh = [n % 12 or 12 for n in (s // 3600, s // 3600 + 1)]; num = re.search(r"\d+", e.get("when", ""))
    assert not num or int(num[0]) in hh, (e["t"], e["when"], "the card's hour is not the frame's")
    assert "when" in e or abs(s - math.floor(s / 3600 + 0.5) * 3600) <= 15 * 60, (e["t"], e["title"], "give it a when")
    assert e["speed"] in (1, 2, 5, 10, 20, 30, 60, 120, 300, 600, 1800, 3600, 7200), (e["title"], e["speed"], "not a speed the menu offers (sim.js SPEEDS)")
assert [sec(e["t"]) for e in events] == sorted(sec(e["t"]) for e in events)

OUTCOME = {"result": "British victory: the American army was routed, and Ross reached Washington at eight that night", "losses": [
    ["american", "Ten or twelve killed and thirty odd wounded by the surgeon Catlett, 10 or 12 killed and 40 wounded by Heidler, 26 killed and 51 wounded by Adams and Williams, and about 100 to 120 taken, Barney among them. Ten guns were lost: two 18-pounders, five 12-pounders and three 6-pounders. Seventy killed and wounded are drawn, and how they fall by unit is a guess. The prisoners are not drawn as fallen; Barney's and Miller's gun crews are shown surrendered at their guns."],
    ["british", "64 killed and 185 wounded by Ross's return: the 85th 15 killed and 64 wounded, the 4th 24 and 63, the 44th 14 and 35, the 21st 2 and 13, the 2nd Royal Marines 5 killed, and a few in the artillery, rockets, sappers and Colonial Marines. Gleig later claimed over 500."]],
    "note": "About 1,500 British, by Cockburn, routed an American army of five to seven thousand, most of them militia. The British regimental strengths are estimates, about 100 either way."}
SOURCES = [
    "<i>The London Gazette Extraordinary</i>, <a href='https://www.thegazette.co.uk/London/issue/16939/page/1937/data.pdf' target='_blank'>No. 16939</a>, 27 September 1814, pp. 1937-1943, read from the page images: Ross to Bathurst, 30 August 1814, with the return of killed and wounded on the heights above Bladensburg and the ordnance taken; Cochrane to Croker, 2 September; Cockburn to Cochrane, 27 August.",
    "<a href='https://archive.org/details/reportofcommitte00unit_26' target='_blank'><i>Report of the Committee ... to inquire into the causes and particulars of the invasion of the city of Washington</i></a> (1814; American State Papers, Military Affairs, vol. 1): Winder's report and narrative, and the statements of Stansbury, Smith, Sterett, Pinkney, Burch, Laval, Beall, Caldwell, Catlett, Law, Monroe and Minor. Read through a summarising tool, so they are quoted only in short phrases.",
    "Joshua Barney to William Jones, Elk Ridge, 29 August 1814, as transcribed by the <a href='https://barneyfamily.org/docs/article_15.php' target='_blank'>Barney Family Historical Association</a> from Brannan's <i>Official Letters</i> (1823). Summarised.",
    "American Battlefield Trust, <a href='https://www.battlefields.org/learn/maps/bladensburg-august-24-1814' target='_blank'>Bladensburg, MD, August 24, 1814</a>, map by Steven Stanley (September 2024): the 19th-century river, roads and woods, the three American lines by unit, the British assaults and their clock times, fitted to OpenStreetMap to about 75 m.",
    "Wikipedia, <a href='https://en.wikipedia.org/wiki/Battle_of_Bladensburg' target='_blank'>Battle of Bladensburg</a> (read 28 November 2026), for the order of battle after Gleig, Crawford, Quimby and Whitehorne, and the casualty variants; National Park Service, Star-Spangled Banner National Historic Trail, <a href='https://www.nps.gov/stsp/learn/historyculture/bladensburg.htm' target='_blank'>Bladensburg Region</a>.",
    "Terrain: " + T["source"] + ", 10 m, as fetched. Places from OpenStreetMap contributors (ODbL): the George Washington, Magruder, Market Master and Bostwick houses, Lowndes Hill, the Dueling Grounds marker. Sunrise and sunset computed for the place and date, local mean time.",
    "What is reconstructed: the 1814 river, the roads, the woods and every unit's post are the ABT map's, within about 75 m; the creek is that map's line laid in the DEM's valley. Stansbury's dawn halt is placed 2.4 km down the turnpike, about here. The 44th's ford is not placed in the sources; it is drawn 450 m above the bridge. Laval's horse, Davidson's and Stull's riflemen and Waring's battalion are not on the ABT map and are placed by inference. Schutz's regiment is drawn three deep to keep its front to the map's. The British regimental strengths are a split of the brigade totals, and each regiment's losses fall on its own battalion here, though some fell in its light company. The hours before noon, the British march into the town, and the march on Washington are inferred; the American losses by unit are a guess.",
]

battle = dict(
    id="bladensburg", name="Battle of Bladensburg", date="1814-08-24", dateText="24 August 1814",
    place="Bladensburg, on the Eastern Branch of the Potomac, Maryland",
    origin=dict(lat=LAT0, lon=LON0), extent=2 * HALF, start=START, end=END, sunrise="05:21", sunset="18:43", speed=60, lapse=1800, menPerDot=10,
    water=WATER, terrainExaggeration=3, contourInterval=2, trees=dict(density=0.006, clear=[CLEAR]),
    wind=dict(x=0.3, y=0.2), view=dict(x=-300, y=0, width=2 * HALF),
    sides=dict(american=dict(name="Americans (Winder)", color="#27497f", light="#6f8fc4", dark="#12254a"),
               british=dict(name="British (Ross)", color="#b3331f", light="#d87a68", dark="#5a150c")),
    features=features, units=units, events=events, outcome=OUTCOME, sources=SOURCES,
)
json.dump(battle, open(HERE + "battle.json", "w"), indent=1, ensure_ascii=False)
print(len(units), "units,", len(events), "chapters,", len(features), "features,", len(CLEAR), "clear vertices,", *(f'{sum(u["strength"] for u in units if u["side"] == s)} {s}' for s in ("american", "british")))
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
