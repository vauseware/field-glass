# Builds battles/thames/battle.json and fits terrain.json to 1813. Run from the repo root: python3 battles/thames/make.py
# Local metres from 42.5648N 81.9385W (x east, y north). The 2.8 km square holds the bend of the Thames below
# Moraviantown, the road of 1813 along its north bank, the small swamp and the edge of the great swamp, the two British
# lines, the neck where Tecumseh's warriors stood, and Harrison's lines and the road he came up by. Every place is kept
# in latitude and longitude, or in the research note's local metres where the note derives it (N below), and converted
# once. The river and the modern road are OpenStreetMap's; the road round the bend is the front of the Gore of Zone lots
# in the Ontario lot fabric. No mark on the field dates from 1813: the lines are placed from four written distances
# and the lot where the relics were found, within about 250 m, and every position is "about here". Strengths are
# Bullock's state of the 41st and Harrison's letter; the split between units is the note's inference.
import json, math, re
HERE = "battles/thames/"
LAT0, LON0 = 42.5648, -81.9385
KX, KY = 111320 * math.cos(math.radians(LAT0)), 111320  # tools/fetch_terrain.py's metres per degree
def M(lat, lon): return (round((lon - LON0) * KX), round((lat - LAT0) * KY))
R_NOTE = 6371009 * math.pi / 180  # the note's equirectangular metres per degree
def N(x, y): return (LAT0 + y / R_NOTE, LON0 + x / (R_NOTE * math.cos(math.radians(LAT0))))  # a place the note gives in its metres
def NM(x, y): return M(*N(x, y))
def NL(*pts): return [NM(x, y) for x, y in pts]

# ---- plane geometry ----
def unit(v): L = math.hypot(*v); return (v[0] / L, v[1] / L)
def heading(a, b): return round(math.degrees(math.atan2(b[0] - a[0], b[1] - a[1])) % 360)
def seg_dist(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]; t = max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / (dx * dx + dy * dy)))
    return math.dist(p, (a[0] + t * dx, a[1] + t * dy))
def inside(p, poly):
    c, (x, y) = False, p
    for (xa, ya), (xb, yb) in zip(poly, poly[-1:] + poly[:-1]):
        if (ya > y) != (yb > y) and x < xa + (xb - xa) * (y - ya) / (yb - ya): c = not c
    return c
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
    return out if s0 <= s1 else out[::-1]
def label_on(p, q, off=0):  # a label rotated along the line p-q at p, `off` metres to its left
    t = unit((q[0] - p[0], q[1] - p[1])); return dict(at=[round(p[0] - t[1] * off), round(p[1] + t[0] * off)], rot=round(math.degrees(math.atan2(t[1], t[0]))))

# ---- places ----
PLACES = {
    # OpenStreetMap and the Historical Marker Database
    'monument': (42.56547, -81.93032), 'oht_plaque': (42.56552, -81.93097),
}
P = {k: M(*v) for k, v in PLACES.items()}

# ---- lines ----
# The Thames on OpenStreetMap, west to east. It flows from the east edge to the west; at the monument it turns south
# for 400 m and then west again.
RIVER = NL((-1442, -1052), (-1379, -1011), (-1331, -975), (-1262, -917), (-1155, -839), (-1070, -784), (-1009, -753), (-973, -736), (-950, -728), (-935, -726),
           (-845, -713), (-760, -703), (-607, -668), (-479, -636), (-409, -614), (-274, -558), (-197, -534), (-157, -527), (-111, -525), (-8, -527), (72, -520),
           (187, -483), (289, -443), (384, -400), (429, -384), (485, -378), (565, -376), (630, -362), (670, -342), (704, -315), (728, -279), (738, -248), (741, -220),
           (738, -172), (729, -120), (717, -70), (715, -13), (720, 32), (730, 68), (750, 102), (785, 138), (837, 170), (899, 196), (964, 212), (1119, 227), (1215, 243),
           (1288, 265), (1356, 276), (1400, 279), (1437, 274), (1464, 267))
# The road of 1813: the Longwoods Road west of the bend, the front of the Gore of Zone lots round it (the park road by the
# monument lies on that line), and the Longwoods Road again east of it. Within about 100 m.
ROAD = NL((-1413, -827), (-1262, -775), (-984, -675), (-928, -654), (-853, -632), (-234, -481), (-166, -456), (74, -411), (99, -408), (165, -401), (222, -391),
          (278, -375), (333, -351), (413, -318), (509, -277), (555, -242), (587, -208), (601, -196), (628, -134), (633, -112), (639, -86), (655, -11), (672, 62),
          (685, 92), (702, 120), (723, 143), (818, 218), (836, 255), (854, 248), (1159, 348), (1289, 401), (1400, 464))
# The small swamp, 225 to 270 m from the river with its upper end at the British right; within about 150 m. The great
# swamp's south margin from Lossing's map and McAfee's words, within about 200 m; everything north of it is swamp.
SMALL_SWAMP = NL((341, -180), (321, -120), (126, -150), (-99, -200), (-194, -225), (-209, -295), (-119, -275), (96, -230))
GREAT_EDGE = NL((1400, 555), (946, 275), (646, 105), (506, -25), (366, -70), (116, -20), (-154, 30), (-434, 135), (-754, 255), (-1400, 495))
GREAT_SWAMP = GREAT_EDGE + [(-1500, 1500), (1500, 1500)]

# ---- terrain: the 1813 ground ----
# The Copernicus surface model reads today's woodlots and buildings as rises up to 22 m over a plain that lies at 187.5
# to 189 m. Any land cell above 190.5 m takes the median of its lower neighbours within 70 m, and the land is then
# averaged over 50 m, which keeps the river's trench and drops the field-by-field noise. The swamps are lowered, the
# great one by 0.5 m and the small one by 0.3 m, so that the contours draw their edges. The fit runs once on the fetched
# grid and marks it `fitted`; to change it, fetch the grid again with the note's command.
WATER = 183.5  # the channel reads 179 to 182.4 m along the centreline; the banks 187.5 to 189
T = json.load(open(HERE + "terrain.json"))
COLS, SP = T["cols"], T["spacing"]; HALF = COLS * SP / 2
def cell_xy(i): r, c = divmod(i, COLS); return (c * SP - HALF + SP / 2, HALF - r * SP - SP / 2)
if not T.get("fitted"):
    Z0 = list(T["z"]); R = 3
    def near(Z, r, c, R, ok): return [Z[rr * COLS + cc] for rr in range(max(0, r - R), min(COLS, r + R + 1)) for cc in range(max(0, c - R), min(COLS, c + R + 1)) if ok(Z[rr * COLS + cc])]
    Z1 = list(Z0)
    for r in range(COLS):
        for c in range(COLS):
            if Z0[r * COLS + c] > 190.5:
                lo = sorted(near(Z0, r, c, R, lambda v: WATER < v <= 190.5)); Z1[r * COLS + c] = lo[len(lo) // 2] if lo else 188.4
    Z2 = list(Z1)
    for r in range(COLS):
        for c in range(COLS):
            if Z1[r * COLS + c] <= WATER: continue
            nb = near(Z1, r, c, 2, lambda v: v > WATER); Z2[r * COLS + c] = sum(nb) / len(nb)
    for i, v in enumerate(Z2):
        if v <= WATER: continue
        p = cell_xy(i)
        if inside(p, GREAT_SWAMP): v -= 0.5
        elif inside(p, SMALL_SWAMP): v -= 0.3
        Z2[i] = round(max(v, 0.1), 2)  # never 0: the page reads a zero as a gap in the survey
    T["z"], T["fitted"] = Z2, "land above 190.5 m set to the median of its lower neighbours within 70 m, averaged over 50 m; the swamps lowered 0.5 and 0.3 m (battles/thames/make.py)"
    json.dump(T, open(HERE + "terrain.json", "w"), separators=(",", ":"))
def z(p):
    c, r = int((p[0] + HALF) / SP), int((HALF - p[1]) / SP)
    return T["z"][r * COLS + c] if 0 <= c < COLS and 0 <= r < COLS else 999
def wet(p): return z(p) <= WATER
for a, b in zip(RIVER, RIVER[1:]):  # the river runs unbroken across the frame
    for f in (i / 10 for i in range(10)):
        q = (a[0] + f * (b[0] - a[0]), a[1] + f * (b[1] - a[1]))
        assert abs(q[0]) > HALF or abs(q[1]) > HALF or wet(q), (q, z(q), "a cell bridges the Thames")
for i, v in enumerate(T["z"]):  # and nothing off the river floods
    assert v > WATER or min(seg_dist(cell_xy(i), a, b) for a, b in zip(RIVER, RIVER[1:])) < 60, (cell_xy(i), v, "water off the river")
for p in ROAD: assert abs(p[0]) > HALF or abs(p[1]) > HALF or not wet(p), (p, "the road in the river")

# ---- ground ----
features = [
    dict(type="road", name="the road to Detroit", pts=ROAD, **label_on(NM(-984, -675), NM(-853, -632), 45)),
    dict(name="Thames River", **label_on(NM(-760, -703), NM(-479, -636))),
    dict(name="Thames River", **label_on(NM(964, 212), NM(1215, 243))),
    dict(name="small swamp (about here)", at=list(NM(40, -195)), rot=13),
    dict(name="great swamp (about here)", at=list(NM(-250, 380))), dict(name="great swamp", at=list(NM(700, 700))), dict(name="great swamp", at=list(NM(-1000, 750))),
    dict(name="to Moraviantown, 2 miles", **label_on(NM(1159, 348), NM(1289, 401), 50)),
    dict(name="to Sherman's and Detroit", **label_on(NM(-1262, -775), NM(-1100, -720), -45)),
    dict(name="Tecumseh monument (modern)", at=[P['monument'][0] + 20, P['monument'][1] + 60]),
]
for f in features:
    if "at" in f and "River" not in f["name"]: assert not wet(f["at"]), (f["name"], "a label in the water")
    if "at" in f and "River" in f["name"]: assert wet(f["at"]), (f["name"], "a river label off the river")

# ---- order of battle: (id, side, short, name, commander, type, strength, extra) ----
OOB = [
    # Procter's Right Division: the 41st Foot in two lines across the road, one gun, the dragoons
    ("b41", "british", "41st, front line", "41st Foot, 1st Battalion with men of the 2nd: the front line, in open order and in clusters", "Lt. Col. William Evans commanded the 41st; who led the front line is not recorded", "infantry", 150, dict(ranks=1)),
    ("b41lt", "british", "41st light coy", "41st Foot, light company, on the right of the front line by the small swamp", "Lt. Hailes, 'the only officer with us'", "light_infantry", 45, dict(loose=True)),
    ("b41res", "british", "41st, second line", "41st Foot, grenadiers and part of No. 1 company: the second line, 200 yards back, the men behind trees", "Lt. Col. Augustus Warburton, second in command", "infantry", 130, dict(loose=True)),
    ("bbull", "british", "Bullock's party", "Men of the 41st who got away through the wood: about fifty, with a single officer", "Lt. Richard Bullock, 41st grenadiers", "infantry", 50, {}),
    ("bgun", "british", "6-pdr", "One 6-pounder on the road; it did not fire", "Lt. Gardiner, 41st", "artillery", 10, dict(guns=1)),
    ("bdrag", "british", "Dragoons", "Canadian Light Dragoons, with Procter and his staff; 'did not exceed 20' by Bullock, 40 by Harrison", "Maj. Gen. Henry Procter rode with them", "cavalry", 20, {}),
    # Tecumseh's confederacy: Shawnee, Odawa, Ojibwe, Wyandot, Potawatomi and others
    ("itec", "british", "Tecumseh", "Tecumseh's warriors, the left of the First Nations line, on the neck between the swamps", "Tecumseh (Shawnee)", "riflemen", 200, dict(loose=True)),
    ("iosh", "british", "Oshawahnah", "Oshawahnah's warriors, the right of the First Nations line, along the great swamp", "Oshawahnah (Chippewa)", "riflemen", 300, dict(loose=True)),
    # Harrison's Army of the Northwest: Johnson's mounted regiment, the regulars and Shelby's Kentucky volunteers
    ("umr1", "american", "Johnson's 1st Bn", "Kentucky Mounted Volunteers, 1st Battalion, with Maj. Suggett's spies in front", "Lt. Col. James Johnson; Maj. DeVall Payne", "cavalry", 480, {}),
    ("umr2", "american", "Johnson's 2nd Bn", "Kentucky Mounted Volunteers, 2nd Battalion", "Col. Richard M. Johnson, then Maj. David Thompson", "cavalry", 450, {}),
    ("ufh", "american", "Forlorn Hope", "The Forlorn Hope: twenty riders ahead of the 2nd Battalion", "Col. Richard M. Johnson and William Whitley", "cavalry", 20, {}),
    ("u27", "american", "27th U.S.", "27th U.S. Infantry, detachment, 'about one hundred and twenty', between the road and the river", "Col. George Paul", "infantry", 120, {}),
    ("utr1", "american", "1st Ky (Trotter)", "1st Kentucky volunteers, Trotter's own regiment, right of the front line", "Col. George Trotter, commanding the brigade", "militia", 250, {}),
    ("utr2", "american", "2nd Ky (Donaldson)", "2nd Kentucky volunteers, left of the front line", "Lt. Col. John Donaldson", "militia", 250, {}),
    ("uking", "american", "King", "King's brigade: 5th Kentucky (Renick) and 7th Kentucky (Taul), the second line", "Brig. Gen. John E. King", "militia", 335, {}),
    ("uchi", "american", "Chiles", "Chiles's brigade: 3rd Kentucky (Poague) and 4th Kentucky (Mountjoy), the reserve", "Brig. Gen. David Chiles", "militia", 335, {}),
    ("ucal", "american", "Caldwell", "Caldwell's brigade, right of Desha's division, facing the great swamp", "Brig. Gen. Samuel Caldwell", "militia", 335, {}),
    ("uall", "american", "Allen", "Allen's brigade: 6th Kentucky (Davenport) and 8th Kentucky (Calloway), Desha's division", "Brig. Gen. James Allen", "militia", 335, {}),
    ("usim", "american", "Simrall", "Simrall's regiment, the extreme left", "Col. James Simrall", "militia", 165, {}),
    ("uwood", "american", "Wood's guns", "Two 6-pounders; 'having no use for them in the action'", "Maj. Eleazer D. Wood, Engineers", "artillery", 20, dict(guns=2)),
    ("upayne", "american", "Payne", "The pursuit of Procter: about sixty of the mounted regiment", "Maj. DeVall Payne", "cavalry", 60, {}),
]
BASE = {row[0]: row for row in OOB}

# ---- the clock ----
START, END = "13:45", "17:00"
def sec(t): h, m, *s = map(int, t.split(':')); return h * 3600 + m * 60 + (s[0] if s else 0)
def fmt(s): s = int(round(s)); return f"{s // 3600:02d}:{s % 3600 // 60:02d}" + (f":{s % 60:02d}" if s % 60 else "")
def plus(t, mins): return fmt(sec(t) + mins * 60)

# ---- movement ----
KEYS = {}
def K(t, p, **kw): return dict(t=t, x=round(p[0]), y=round(p[1]), **kw)
def carried(id, f): return next((k[f] for k in reversed(KEYS.get(id, [])) if f in k), {"state": "line", "strength": BASE[id][6]}.get(f))
def keys(id, ks):  # every leg starts where the unit stands, unless it is coming out of hiding
    have = KEYS.setdefault(id, [])
    if have and ks:
        a, b = have[-1], ks[0]
        assert carried(id, "state") == "hidden" or (a["x"], a["y"]) == (b["x"], b["y"]) or sec(b["t"]) > sec(a["t"]), (id, a["t"], b["t"], "a leg must start where the unit stands")
        if a["t"] == b["t"]:
            assert (a["x"], a["y"]) == (b["x"], b["y"]) or carried(id, "state") == "hidden", (id, a["t"], "a jump in place")
            a.update({k: v for k, v in b.items() if k != "t"}); ks = ks[1:]
    have += ks
def last(id): k = KEYS[id][-1]; return (k["x"], k["y"])
# A key in the note's metres: (time, x, y, heading, state[, strength]).
def note_keys(id, rows):
    for row in rows:
        t, x, y, h, state, *s = row
        keys(id, [K(t, NM(x, y), h=h, state=state, **(dict(strength=s[0]) if s else {}))])
def by_road(id, t1, to, state="column"):  # from where it stands up the road to `to`, the times spread by distance; heading follows the road
    a, b = last(id), NM(*to); pts = [p for p in stretch(ROAD, a, b) if math.dist(p, a) > 5 and math.dist(p, b) > 5] + [b]
    t0 = sec(KEYS[id][-1]["t"]); d, run, prev, out = sum(math.dist(p, q) for p, q in zip([a] + pts, pts)), 0, a, []
    for i, p in enumerate(pts):
        run += math.dist(prev, p); h = heading(prev, p)
        out.append(K(fmt(t0 + (sec(t1) - t0) * run / d) if i + 1 < len(pts) else t1, p, h=h, state=state)); prev = p
    keys(id, out)
def regroup(id, t, n):  # a change of strength that is not a loss: hidden for a second, so no casualty markers are left
    s = carried(id, "state"); keys(id, [K(t, last(id), state="hidden"), K(fmt(sec(t) + 1), last(id), state=s, strength=n)])
EDGE = (-1400, -823)  # where the road comes in at the west edge

# The British: halted on the road at a quarter to two, the men sitting on logs; formed across it about two.
note_keys("b41", [("13:45", 446, -295, 245, "column"), ("13:58", 446, -295, 245, "column"), ("14:00", 378, -247, 245, "line")])
note_keys("b41lt", [("13:45", 476, -285, 245, "column"), ("13:58", 476, -285, 245, "column"), ("14:01", 334, -167, 250, "line")])
note_keys("b41res", [("13:45", 506, -270, 245, "column"), ("14:00", 506, -270, 245, "column"), ("14:03", 530, -211, 240, "line")])
note_keys("bgun", [("13:45", 633, -112, 230, "column"), ("13:50", 633, -112, 230, "column")]); by_road("bgun", "14:00", (413, -318)); note_keys("bgun", [("14:00", 413, -318, 245, "line")])
note_keys("bdrag", [("13:45", 436, -303, 245, "line")])
note_keys("itec", [("13:45", 216, -67, 205, "line")])
note_keys("iosh", [("13:45", -184, 50, 200, "line")])
note_keys("bbull", [("13:45", 499, -171, 0, "hidden")])
# The Americans come up the road from Sherman's, the mounted regiment first.
for id in ("umr1", "umr2", "ufh", "u27", "utr1", "utr2", "uking", "uchi", "ucal", "uall", "usim", "uwood", "upayne"):
    keys(id, [K(START, NM(*EDGE), h=70, state="hidden")])

# ---- 13:45 to 16:00: the approach and the deployment ----
def come_on(id, t_in, t_road, at_road, rest):  # in at the west edge, up the road, then the note's keys
    note_keys(id, [(t_in, *EDGE, 70, "column")]); by_road(id, t_road, at_road); note_keys(id, rest)
come_on("umr1", "14:20", "14:32", (-234, -481), [("14:36", 106, -310, 65, "line"), ("15:45", 106, -310, 65, "column"), ("15:57", 106, -310, 65, "column")])
come_on("umr2", "14:22", "14:34", (-234, -481), [("14:38", 16, -345, 65, "line"), ("15:35", 16, -345, 65, "column"), ("15:45", -84, -115, 75, "column"), ("15:58", -84, -115, 75, "column")])
come_on("u27", "14:40", "15:00", (-234, -481), [("15:08", 136, -450, 70, "column")])
come_on("utr1", "14:45", "15:05", (-234, -481), [("15:10", -116, -377, 65, "line"), ("15:57", -116, -377, 65, "line")])
come_on("utr2", "14:50", "15:10", (-234, -481), [("15:17", -179, -241, 65, "line"), ("15:57", -179, -241, 65, "line")])
come_on("uking", "14:57", "15:17", (-234, -481), [("15:22", -272, -367, 65, "line")])
come_on("ucal", "15:00", "15:20", (-234, -481), [("15:30", -320, -122, 25, "line")])
come_on("uall", "15:08", "15:23", (-514, -549), [("15:32", -538, -20, 25, "line")])
come_on("usim", "15:12", "15:27", (-514, -549), [("15:38", -701, 56, 25, "line")])
note_keys("uchi", [("15:05", *EDGE, 70, "column")]); by_road("uchi", "15:20", (-514, -549))
note_keys("uwood", [("15:15", *EDGE, 70, "column")]); by_road("uwood", "15:28", (-654, -585)); note_keys("uwood", [("15:28", -654, -585, 75, "line")])

# ---- 16:00: the charge on the right; the Forlorn Hope on the left ----
note_keys("umr1", [("16:00", 186, -280, 70, "column"), ("16:01", 186, -280, 70, "column"), ("16:02", 378, -247, 75, "charge"), ("16:03", 530, -211, 75, "charge", 477),
                   ("16:05", 546, -225, 245, "firing"), ("16:08", 496, -255, 245, "line")])
note_keys("b41", [("16:00", 378, -247, 245, "firing"), ("16:01", 378, -247, 245, "firing"), ("16:02", 378, -247, 245, "rout", 125), ("16:03", 476, -245, 245, "rout"), ("16:05", 496, -280, 245, "surrender")])
note_keys("bgun", [("16:01", 413, -318, 245, "line"), ("16:02", 413, -318, 245, "surrender")])
note_keys("b41res", [("16:02", 530, -211, 240, "firing"), ("16:03", 530, -211, 240, "firing", 125), ("16:04", 530, -211, 240, "rout")])
regroup("b41res", "16:04", 75)  # Bullock's party slips away through the wood
note_keys("b41res", [("16:05", 516, -255, 240, "surrender")])
note_keys("bbull", [("16:04", 499, -171, 0, "retreat"), ("16:14", 446, 355, 10, "retreat"), ("16:32", 746, 955, 30, "retreat"), ("16:33", 746, 955, 30, "hidden")])
note_keys("bdrag", [("16:01", 436, -303, 60, "retreat")]); by_road("bdrag", "16:03", (655, -11), "retreat"); by_road("bdrag", "16:05", (854, 248), "retreat")
by_road("bdrag", "16:07", (1159, 348), "retreat"); by_road("bdrag", "16:09", (1400, 464), "retreat"); note_keys("bdrag", [("16:10", 1400, 464, 60, "hidden")])
note_keys("u27", [("16:00", 136, -450, 70, "column"), ("16:05", 396, -340, 70, "column"), ("16:06", 406, -325, 70, "line")])
note_keys("utr1", [("16:00", -44, -350, 65, "line"), ("16:10", 186, -295, 65, "line"), ("16:20", 366, -255, 65, "line")])
note_keys("ufh", [("15:57", -24, -100, 80, "hidden"), ("15:58", -24, -100, 80, "column"), ("16:00", -24, -100, 80, "column"), ("16:02", 171, -69, 80, "charge"),
                  ("16:03", 161, -71, 80, "rout", 5), ("16:10", 106, -77, 80, "hidden")])
note_keys("umr2", [("16:02", 96, -80, 80, "column"), ("16:03", 106, -77, 80, "skirmish"), ("16:11", 136, -70, 80, "firing", 420), ("16:13", 136, -70, 300, "skirmish"),
                   ("16:25", -54, 15, 300, "skirmish"), ("16:40", -274, 85, 300, "skirmish"), ("16:45", -274, 85, 300, "line")])
note_keys("itec", [("16:02", 216, -67, 205, "firing"), ("16:12", 216, -67, 205, "firing", 185), ("16:13", 216, -67, 0, "retreat"), ("16:25", 186, 275, 0, "retreat"), ("16:26", 186, 275, 0, "hidden")])
note_keys("utr2", [("16:00", -109, -215, 65, "line"), ("16:03", -109, -215, 65, "line"), ("16:07", 76, -105, 70, "firing"), ("16:12", 76, -105, 70, "firing", 245), ("16:13", 76, -105, 70, "line")])
note_keys("iosh", [("16:05", -184, 50, 200, "skirmish"), ("16:08", -194, -55, 190, "skirmish"), ("16:12", -194, -55, 190, "firing"), ("16:16", -184, 50, 200, "skirmish"),
                   ("16:40", -184, 50, 200, "skirmish", 285), ("16:41", -184, 50, 0, "retreat"), ("16:55", -234, 415, 0, "retreat"), ("16:56", -234, 415, 0, "hidden")])
note_keys("uking", [("16:08", -272, -367, 65, "line"), ("16:16", -184, -275, 65, "line")])
note_keys("usim", [("16:28", -701, 56, 25, "line"), ("16:40", -554, 185, 40, "line")])
# The light company, cut off on the right: ten fall, fifteen slip away, and about twenty give up on the road.
note_keys("b41lt", [("16:01", 334, -167, 250, "skirmish"), ("16:20", 334, -167, 250, "skirmish", 35)])
regroup("b41lt", "16:20", 20)
note_keys("b41lt", [("16:21", 334, -167, 60, "retreat"), ("16:27", 716, 140, 60, "retreat"), ("16:28", 716, 140, 60, "surrender")])
# Half past four: Payne and about sixty men ride off after Procter.
note_keys("umr1", [("16:30", 496, -255, 245, "line")]); regroup("umr1", "16:30", 417)
note_keys("upayne", [("16:29", 496, -255, 60, "hidden"), ("16:30", 496, -255, 60, "column")])
by_road("upayne", "16:32", (655, -11)); by_road("upayne", "16:34", (854, 248)); by_road("upayne", "16:36", (1159, 348)); by_road("upayne", "16:38", (1400, 464))
note_keys("upayne", [("16:39", 1400, 464, 60, "hidden")])

assert set(KEYS) == set(BASE), set(KEYS) ^ set(BASE)
for id in KEYS:
    if carried(id, "state") != "hidden" and sec(KEYS[id][-1]["t"]) < sec(END): keys(id, [K(END, last(id))])

# ---- assemble and check ----
units = []
TOP = {"infantry": 6, "light_infantry": 6, "militia": 6, "riflemen": 6, "artillery": 6, "cavalry": 15}  # km/h, the fastest any leg may go
for id, side, short, name, commander, type, strength, extra in OOB:
    ks, state = KEYS[id], None
    for a, b in zip(ks, ks[1:]):
        state = a.get("state", state)
        assert sec(b["t"]) > sec(a["t"]), (id, a["t"], b["t"])
        if state == "hidden": continue
        moved = (a["x"], a["y"]) != (b["x"], b["y"])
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
        assert state == "hidden" or (abs(k["x"]) <= HALF + 5 and abs(k["y"]) <= HALF + 5), (id, k["t"], "off the map")
    units.append(dict(id=id, side=side, name=name, short=short, commander=commander, type=type, strength=strength, keys=ks, **extra))

events = []

battle = dict(
    id="thames", name="The Thames", date="1813-10-05", dateText="5 October 1813", place="Near Moraviantown, on the Thames, Upper Canada (Ontario)",
    origin=dict(lat=LAT0, lon=LON0), extent=2800, start=START, end=END, sunrise="06:01", sunset="17:35", speed=30, menPerDot=5,
    water=WATER, terrainExaggeration=3, contourInterval=1, trees=dict(density=0.004),
    wind=dict(x=0.4, y=0.3), view=dict(x=0, y=0, width=2800),
    sides=dict(american=dict(name="Americans (Harrison, Shelby)", color="#27497f", light="#6f8fc4", dark="#12254a"),
               british=dict(name="British and First Nations (Procter, Tecumseh)", color="#b3331f", light="#d87a68", dark="#5a150c")),
    features=features, units=units, events=events,
    sources=[],
)
json.dump(battle, open(HERE + "battle.json", "w"), indent=1)
print(len(units), "units,", len(events), "events,", len(features), "features,", sum(u["strength"] for u in units if u["side"] == "american"), "Americans,", sum(u["strength"] for u in units if u["side"] == "british"), "British and First Nations")
