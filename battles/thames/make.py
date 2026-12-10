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
    dict(name="small swamp (about here)", at=list(NM(-60, -232)), rot=13),
    dict(name="great swamp (about here)", at=list(NM(-250, 380))), dict(name="great swamp", at=list(NM(700, 700))), dict(name="great swamp", at=list(NM(-1000, 750))),
    dict(name="to Moraviantown, 2 miles", **label_on(NM(1159, 348), NM(1289, 401), 50)),
    dict(name="to Sherman's and Detroit", **label_on(NM(-1262, -775), NM(-1100, -720), -45)),
    dict(name="Tecumseh monument (modern)", at=[P['monument'][0] - 160, P['monument'][1] - 20]),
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
    ("umr2", "american", "Johnson's 2nd Bn", "Kentucky Mounted Volunteers, 2nd Battalion", "Col. Richard M. Johnson, then Maj. David Thompson", "cavalry", 450, dict(ranks=4)),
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
def K(t, p, **kw): return dict(t=t, x=max(-HALF, min(HALF, round(p[0]))), y=max(-HALF, min(HALF, round(p[1]))), **kw)  # the note's edge points sit a metre or two outside the grid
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
# The dragoons and the warriors are first keyed at two, as in the note; it does not say where they were before.
note_keys("b41", [("13:45", 446, -295, 245, "column"), ("14:04", 446, -295, 245, "column"), ("14:06", 378, -247, 245, "line")])
note_keys("b41lt", [("13:45", 476, -285, 245, "column"), ("14:05", 476, -285, 245, "column"), ("14:08", 334, -167, 250, "line")])
note_keys("b41res", [("13:45", 506, -270, 245, "column"), ("14:10", 506, -270, 245, "column"), ("14:12", 530, -211, 240, "line")])
note_keys("bgun", [("13:45", 633, -112, 230, "column"), ("14:06", 633, -112, 230, "column")]); by_road("bgun", "14:14", (413, -318)); note_keys("bgun", [("14:14", 413, -318, 245, "line")])
note_keys("bdrag", [("14:00", 436, -303, 245, "line")])
note_keys("itec", [("14:00", 216, -67, 205, "line")])
note_keys("iosh", [("14:00", -184, 50, 200, "line")])
note_keys("bbull", [("13:45", 499, -171, 0, "hidden")])
# The Americans come up the road from Sherman's, the mounted regiment first.
for id in ("umr1", "umr2", "ufh", "u27", "utr1", "utr2", "uking", "uchi", "ucal", "uall", "usim", "uwood", "upayne"):
    keys(id, [K(START, NM(*EDGE), h=70, state="hidden")])

# ---- 13:45 to 16:00: the approach and the deployment ----
def come_on(id, t_in, t_road, at_road, rest):  # in at the west edge, up the road, then the note's keys
    note_keys(id, [(t_in, *EDGE, 70, "column")]); by_road(id, t_road, at_road); note_keys(id, rest)
come_on("umr1", "14:30", "14:50", (-234, -481), [("14:55", 106, -310, 65, "line"), ("15:49", 106, -310, 65, "column"), ("15:57", 106, -310, 65, "column")])
come_on("umr2", "14:32", "14:51", (-234, -481), [("14:56", 16, -345, 65, "line"), ("15:50", 16, -345, 65, "column"), ("15:55", -84, -115, 75, "column"), ("15:58", -84, -115, 75, "column")])
come_on("utr1", "14:57", "15:10", (-234, -481), [("15:12:30", -116, -377, 65, "line"), ("15:57", -116, -377, 65, "line")])
come_on("u27", "14:58", "15:11", (-234, -481), [("15:28", 136, -450, 70, "column")])
come_on("utr2", "14:59", "15:12", (-234, -481), [("15:16", -179, -241, 65, "line"), ("15:57", -179, -241, 65, "line")])
come_on("uking", "15:00", "15:13", (-234, -481), [("15:15", -272, -367, 65, "line")])
note_keys("uchi", [("15:01", *EDGE, 70, "column")]); by_road("uchi", "15:17", (-514, -549))
come_on("ucal", "15:02", "15:15", (-234, -481), [("15:21", -320, -122, 25, "line")])
come_on("uall", "15:04", "15:16", (-514, -549), [("15:25", -538, -20, 25, "line")])
come_on("usim", "15:06", "15:18", (-514, -549), [("15:30", -701, 56, 25, "line")])
note_keys("uwood", [("15:18", *EDGE, 70, "column")]); by_road("uwood", "15:32", (-654, -585)); note_keys("uwood", [("15:32", -654, -585, 75, "line")])

# ---- 16:00: the charge on the right; the Forlorn Hope on the left ----
note_keys("umr1", [("16:00", 186, -280, 70, "column"), ("16:00:52", 334, -255, 75, "charge"), ("16:01:04", 378, -247, 75, "charge"), ("16:01:46", 530, -211, 75, "charge", 477),
                   ("16:04:20", 546, -225, 245, "firing"), ("16:08", 496, -255, 245, "line")])
note_keys("b41", [("16:00", 378, -247, 245, "line"), ("16:00:36", 378, -247, 245, "firing"), ("16:01:04", 378, -247, 245, "rout", 125), ("16:02:30", 476, -245, 245, "rout"), ("16:04:50", 496, -280, 245, "surrender")])
note_keys("bgun", [("16:05", 413, -318, 245, "line"), ("16:05:05", 413, -318, 245, "surrender")])
note_keys("b41res", [("16:01:20", 530, -211, 240, "firing"), ("16:01:46", 530, -211, 240, "rout", 125), ("16:04:50", 516, -255, 240, "surrender")])
regroup("b41res", "16:05:58", 75)  # Bullock's party slips away through the wood
note_keys("bbull", [("16:06", 499, -171, 0, "retreat"), ("16:16", 446, 355, 10, "retreat"), ("16:32", 746, 955, 30, "retreat"), ("16:33", 746, 955, 30, "hidden")])
note_keys("bdrag", [("16:01", 436, -303, 60, "retreat")]); by_road("bdrag", "16:03", (655, -11), "retreat"); by_road("bdrag", "16:05", (854, 248), "retreat")
by_road("bdrag", "16:07", (1159, 348), "retreat"); by_road("bdrag", "16:09", (1400, 464), "retreat"); note_keys("bdrag", [("16:10", 1400, 464, 60, "hidden")])
note_keys("u27", [("16:00", 136, -450, 70, "column"), ("16:05", 396, -340, 70, "column"), ("16:06", 406, -325, 70, "line")])
note_keys("utr1", [("16:00", -44, -350, 65, "line"), ("16:10", 186, -295, 65, "line"), ("16:20", 366, -255, 65, "line")])
note_keys("ufh", [("15:57", -24, -100, 80, "hidden"), ("15:58", -24, -100, 80, "column"), ("16:00", -24, -100, 80, "column"), ("16:02:12", 52, -88, 80, "charge"),
                  ("16:03:12", 171, -69, 80, "rout", 5), ("16:10", 106, -77, 80, "hidden")])
# The 2nd Battalion works west along the swamp edge facing the warriors, 60 m short of them, not through their line.
note_keys("umr2", [("16:03:30", 96, -80, 80, "column"), ("16:03:40", 106, -77, 80, "firing"), ("16:13:30", 136, -70, 80, "firing", 420), ("16:14:30", 136, -70, 300, "firing"),
                   ("16:25", -54, -15, 330, "firing"), ("16:40", -234, -15, 340, "firing"), ("16:45", -234, -15, 340, "line")])
note_keys("itec", [("16:03:12", 216, -67, 205, "firing"), ("16:13:30", 216, -67, 205, "firing", 185), ("16:14:10", 216, -67, 0, "retreat"), ("16:25", 186, 275, 0, "retreat"), ("16:26", 186, 275, 0, "hidden")])
note_keys("utr2", [("16:00", -109, -215, 65, "line"), ("16:03", -109, -215, 65, "line"), ("16:07", 76, -105, 70, "firing"), ("16:13:30", 76, -105, 70, "firing", 245), ("16:14:30", 76, -105, 70, "line")])
note_keys("iosh", [("16:05", -184, 50, 200, "firing"), ("16:12:30", -184, 50, 190, "firing"), ("16:13:35", -194, -55, 190, "firing"), ("16:14:10", -194, -55, 190, "firing"), ("16:16", -184, 50, 200, "firing"),
                   ("16:40", -184, 50, 200, "firing", 285), ("16:41", -184, 50, 0, "retreat"), ("16:55", -234, 415, 0, "retreat"), ("16:56", -234, 415, 0, "hidden")])
note_keys("uking", [("16:20", -272, -367, 65, "line"), ("16:35", -184, -275, 65, "line")])
note_keys("usim", [("16:19", -701, 56, 25, "line"), ("16:40", -554, 185, 40, "line")])
# The light company, cut off on the right: ten fall, fifteen slip away, and about twenty give up on the road.
note_keys("b41lt", [("16:01", 334, -167, 250, "skirmish"), ("16:20", 334, -167, 250, "skirmish", 35)])
regroup("b41lt", "16:20", 20)
note_keys("b41lt", [("16:21", 334, -167, 60, "retreat"), ("16:26:30", 716, 140, 60, "retreat"), ("16:27", 716, 140, 60, "surrender")])
# Half past four: Payne and about sixty men ride off after Procter.
note_keys("umr1", [("16:30", 496, -255, 245, "line")]); regroup("umr1", "16:30", 417)
note_keys("upayne", [("16:29", 496, -255, 60, "hidden"), ("16:30", 496, -255, 60, "column"), ("16:30:40", 496, -255, 60, "column")])
by_road("upayne", "16:32:20", (655, -11)); by_road("upayne", "16:34", (854, 248)); by_road("upayne", "16:36", (1159, 348)); by_road("upayne", "16:38", (1400, 464))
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
        assert state == "hidden" or (abs(k["x"]) <= HALF and abs(k["y"]) <= HALF), (id, k["t"], "off the map")
    units.append(dict(id=id, side=side, name=name, short=short, commander=commander, type=type, strength=strength, keys=ks, **extra))

# ---- chapters: (time, title, text, camera centre in the note's metres, metres across, playback speed, when) ----
# `when` holds a clock time the sources record; without one the card gives the nearest hour. The British clock times
# are Richardson's one o'clock and the diary's four o'clock; the American, Young's half past four. The rest are placed
# from the sources' durations.
CHAPTERS = [
    (START, "The Thames, 5 October 1813", "Perry beat the British squadron on Lake Erie on 10 September, and Procter left Sandwich on the 27th to fall back up the Thames. Harrison followed from Sandwich on 2 October with about 3,500 men. This morning the Americans took the boats that carried the 41st's spare ammunition, so the men have only what is in their pouches, and by noon the whole army was over the river at Arnold's Mill. At one o'clock the 41st, marching for Moraviantown, was within two miles of the village. It has halted on the road in a beech wood, the men sitting on logs. Harrison has caught Procter. The question is whether the 41st and Tecumseh's warriors can stop him here.", (0, 0), 2800, 30, None),
    ("14:00", "Across the road", "Stragglers from the boats say the enemy is within a mile with many horse. The 41st is ordered to form across the road and does so in confusion: a front line of something under 200 men in open order, from the river to the small swamp, the light company on its right; and the grenadiers and part of No. 1 company 200 yards back, the men behind trees, under Warburton. One 6-pounder stands on the road. The adjutant's state gives the 41st 367 of all ranks. Tecumseh's warriors hold the neck between the small swamp and the great one, about 500 by the modern count and over a thousand by Harrison's. They will wait two hours.", (300, -150), 1100, 30, None),
    ("14:50", "The Kentuckians come up", "Johnson's advance takes a British waggoner, who says the enemy is formed about 300 yards ahead. Johnson and Maj. Suggett's spies go forward to look, and the mounted regiment halts and forms in order of battle between the river and the first swamp. Harrison comes up. Behind on the road comes the rest of his army: Governor Isaac Shelby's Kentucky volunteers and a detachment of the 27th U.S. Infantry. The whole army, the mounted regiment with it, was by his letter an aggregate something above three thousand; McAfee, who was there, put it at less than 2,500.", (-350, -400), 1900, 30, None),
    ("15:10", "Harrison's order of battle", "Trotter's brigade of five hundred forms the front line, its right on the road and its left over the small swamp; King's brigade stands 150 yards behind it, and Chiles's waits in the road as the reserve. Desha's division, Caldwell's and Allen's brigades and Simrall's regiment, is bent back on the left to face the great swamp, and Shelby takes post at the angle. Col. Paul's 27th, about 120 regulars, takes the narrow strip between the road and the river. Maj. Wood's two 6-pounders come up the road; Harrison has no use for them.", (-300, -250), 1600, 30, None),
    ("15:45", "A change of plan", "Maj. Wood reports the British drawn up in open order. Harrison gives up turning the warriors' right and orders the mounted regiment to charge the British line: 'The American backwoodsmen ride better in the woods than any other people.' Johnson said in 1834 that the charge was his own request. He finds room between the river and the swamp for one battalion only. His brother James takes the 1st Battalion at the British in four columns, and Johnson takes the 2nd through the small swamp against the warriors.", (50, -230), 1100, 30, None),
    ("16:00", "The charge", "A few minutes before four Tecumseh passes along the British line and presses each officer's hand. About four o'clock the bugles sound. The 1st Battalion takes a distant volley and the horses at the heads of the columns recoil; a second volley; then the columns get moving and go through the front line. It falls back on the second line, which fires an irregular volley, and before a third round can be fired the horsemen break through its left. 'In one minute the contest in front was over,' Harrison wrote.", (330, -260), 650, 2, "4 PM"),  # 2x, not 5x: the charge is two minutes, and its line needs the time
    ("16:02", "The Forlorn Hope", "On the left Johnson rides ahead of the 2nd Battalion along the neck between the swamps with twenty men, William Whitley among them. The warriors hold their fire till the heads of the columns are within a few paces. The advance is nearly all cut down, fifteen of the twenty by the park's count, and Johnson is hit in the hip and thigh. He orders his men to dismount and fight on foot.", (120, -110), 550, 5, None),
    ("16:04", "The 41st lays down its arms", "The horsemen wheel and fire into the rear of the British lines, and the 41st lays down its arms. The gun is taken without firing: loaded and laid, Procter wrote, without a single round of ammunition, by Richardson. Three Americans are wounded here. Procter, behind the second line, rode off with his staff and the dragoons at the very start of the action; he wrote that he tried to rally the men first. About fifty get away through the wood, with Lt. Bullock the only officer among them. The 41st has not stopped Harrison. Tecumseh's warriors fight on without it.", (490, -230), 550, 5, None),
    ("16:12", "Tecumseh falls", "On the neck a fierce fight goes on for seven or eight minutes. Shelby sends up part of Donaldson's regiment, and the warriors further right come forward against the angle and for a moment make an impression on it. Then Tecumseh is killed, at the point Johnson charged, and the left of the warriors' line gives way into the great swamp. Who killed him is not known: Johnson, Whitley and Pte. David King each have a claim. Nor is the place he fell; Lossing's guide in 1860 refused to show him the spot.", (60, -90), 750, 5, None),
    ("16:15", "The fight along the swamp", "Maj. Thompson takes command of the 2nd Battalion; Johnson has been carried off. A scattering, running fire goes on along the swamp in front of Desha's division, with occasional remissions, for nearly half an hour, as Oshawahnah's warriors hold its edge. Shelby orders Simrall's regiment up on their right and King's brigade up to the front line; neither arrives before the warriors go. On the British right the light company, cut off, tries to get away through the wood, comes out on the road, sees the prisoners and the horsemen coming back, and about twenty of them give up to Shelby.", (-150, -20), 1500, 20, None),
    ("16:30", "After Procter", "At fully half past four, by Young, Maj. Payne and about sixty men ride after Procter. They go six miles past Moraviantown, and a few go on till dark and take Procter's carriage and his papers. Procter himself escapes, in Harrison's words by the fleetness of his horse. Six brass guns are taken at the head of the town, three of them trophies of Saratoga and Yorktown that Hull had given up at Detroit.", (850, 150), 1500, 20, "4:30 PM"),
    ("16:50", "The field at dusk", "Harrison counts 12 British killed and 22 wounded, 601 regulars taken with those caught in the boats and the pursuit, and 33 warriors found upon the ground; his own loss 7 killed and 22 wounded, five of whom have since died. McAfee gives the mounted regiment alone 17 killed and 30 wounded. Moraviantown is burnt on the 7th, and Procter is court-martialled. Tecumseh's confederacy ends with him.", (0, -100), 2800, 30, None),
]
# Each chapter as the narrator speaks it (docs/specs/narration.md, Period scripts): the same facts in the prose of an
# officer's letter or dispatch of 1813, numbers written as they are said.
# Chapters whose line waits for the line before to end, so it is not cut off (docs/specs/narration.md, The line and
# its chapter). Their title and caption wait with it; the map does not.
JOINED = set()
# Chapters whose script is cut to fit its time on screen; it may leave facts out, never add one.
BRIEF = set()

NARRATION = {
    "The Thames, 5 October 1813": "Perry had beaten the British squadron upon Lake Erie; and Procter, falling back up the Thames, had Harrison behind him with about three thousand five hundred men. That morning the Americans took the boats that carried the spare ammunition of the Forty-first, so that the men had only what was in their pouches. At one o'clock the Forty-first halted upon the road in a beech wood, within two miles of Moraviantown, the men sitting upon logs. Harrison had caught them.",
    "Across the road": "Stragglers from the boats brought word that the Americans were within a mile, with many horse. The Forty-first was ordered to form across the road, and did so in confusion: a front line of something under two hundred men in open order, from the river to the small swamp; and a second line two hundred yards back, under Warburton, the men behind trees. One six-pounder stood upon the road. Upon their right, Tecumseh's warriors held the neck between the small swamp and the great one; and there they waited two hours.",
    "The Kentuckians come up": "Johnson's mounted Kentucky volunteers came up first, and took a British waggoner, who said the British were formed about three hundred yards ahead. Johnson went forward to look, and his regiment formed between the river and the first swamp. Behind it, upon the road, came Harrison, with Governor Isaac Shelby's Kentucky volunteers and a detachment of the Twenty-seventh.",
    "Harrison's order of battle": "Harrison drew up his infantry in lines: Trotter's brigade in front, King's a hundred and fifty yards behind it, and Chiles's in reserve upon the road; with Desha's division bent back upon the left to face the great swamp, and Shelby at the angle. Colonel Paul's regulars took the narrow strip by the river. Major Wood's two six-pounders came up the road; but Harrison had no use for them.",
    "A change of plan": "Then Major Wood reported the British drawn up in open order; and upon that report Harrison gave up turning the warriors' right, and ordered the mounted regiment to charge the British line. \"The American backwoodsmen,\" he wrote, \"ride better in the woods than any other people.\"",
    "The charge": "A few minutes before four, Tecumseh passed along the British line, and pressed the hand of each officer. Between the river and the swamp there was room for one battalion only: Johnson's brother James took the First at the British in four columns, whilst Johnson led the Second against the warriors. About four o'clock the bugles sounded. The First Battalion took a volley, and a second; then the columns got in motion, and went through the front line, and through the second before it could fire a third round. \"In one minute,\" Harrison wrote, \"the contest in front was over.\"",
    "The Forlorn Hope": "Upon the left, Johnson rode ahead along the neck with twenty men. The warriors held their fire till the riders were within a few paces; then the advance was nearly all cut down, and Johnson was hit. He ordered his men to dismount, and fight on foot.",
    "The 41st lays down its arms": "The horsemen wheeled, and fired into the rear of the British lines; and the Forty-first laid down its arms. The gun upon the road was taken without firing. Procter, behind the second line, had ridden off with his staff and the dragoons at the very start of the action. About fifty men got away through the wood, with Lieutenant Bullock the only officer among them. Tecumseh's warriors fought on alone.",
    "Tecumseh falls": "Upon the neck a fierce fight went on for seven or eight minutes; and the warriors further right came forward against the angle of Shelby's line, and for a moment made an impression upon it. Then Tecumseh was killed, at the point Johnson had charged; and the left of the warriors' line gave way into the great swamp. Who killed him is not known.",
    "The fight along the swamp": "Along the great swamp Oshawahnah's warriors held the edge for nearly half an hour, with a scattering, running fire upon Desha's division. Shelby ordered Simrall's regiment and King's brigade up; but neither arrived before the warriors went. The British light company, cut off in the wood, came out upon the road and saw the prisoners; and about twenty of them gave themselves up to Shelby.",
    "After Procter": "Major Payne and about sixty men rode after Procter, six miles past Moraviantown; and a few went on till dark, and took his carriage and his papers. But Procter himself escaped, in Harrison's words, by the fleetness of his horse. At the head of the town lay six brass guns; three of them trophies of Saratoga and Yorktown, which Hull had given up at Detroit.",
    "The field at dusk": "Six hundred and one regulars were taken, by Harrison's count. Procter was court-martialled, and Moraviantown was burnt two days after the battle. Tecumseh's confederacy, which had fought on when the Forty-first laid down its arms, ended with him.",
}
assert set(NARRATION) == {c[1] for c in CHAPTERS}, "every chapter has a narration script, and no script lacks a chapter"
assert JOINED | BRIEF <= set(NARRATION) and CHAPTERS[0][1] not in JOINED, "a joined or brief chapter is a chapter, and the first is never joined"
# Cues (ADR-0038): words of a chapter's line tied to the moment of the action they name, a sound, or both, in the order
# they are spoken. `at` is the words, and the cue's moment is the first of them. `t` is the time of the action, a key of
# `unit` above: while the line is read, the clock follows the voice to it. `sound` says what is heard, and `take` is the
# library take that stands in for it until Dave auditions it. A charge needs no take: the held hooves layer plays it.
# Moved to the narrator's order, all reconstructed (see sources): the 41st's forming (14:04-14:14), the Americans coming
# up and forming (14:30-15:32), the mounted regiment's columns (15:49-15:58), the minutes inside the charge and the
# surrender (16:00-16:06), the warriors' advance on the angle and Tecumseh's fall (16:12-16:14), Shelby's orders and the
# light company (16:19-16:27), and Payne's start 40 s after half past four.
def cue(at_, t=None, unit=None, state=None, sound=None, take=None):
    c = dict(at=at_, t=t, unit=unit, state=state, sound=sound, take=take)
    return {k: v for k, v in c.items() if v is not None}
CUES = {
    "Across the road": [cue("form across the road", "14:06", "b41", "line"), cue("a front line", "14:08", "b41lt", "line"),
                        cue("a second line", "14:12", "b41res", "line"), cue("One six-pounder", "14:14", "bgun", "line")],
    "The Kentuckians come up": [cue("came up first", "14:51", "umr1", "column", sound="the mounted regiment coming up the road", take="common/hooves-5.m4a"),
                                cue("regiment formed", "14:55", "umr1", "line"), cue("Shelby's Kentucky volunteers", "14:57", "utr1", "column"),
                                cue("a detachment of the Twenty-seventh", "14:58", "u27", "column")],
    "Harrison's order of battle": [cue("Trotter's brigade in front", "15:12:30", "utr1", "line"), cue("King's a hundred and fifty yards", "15:15", "uking", "line"),
                                   cue("Chiles's in reserve", "15:17", "uchi", "column"), cue("Desha's division bent back", "15:21", "ucal", "line"),
                                   cue("face the great swamp", "15:25", "uall", "line"), cue("Colonel Paul's regulars", "15:28", "u27", "column"),
                                   cue("Major Wood's two six-pounders", "15:32", "uwood", "line")],
    "A change of plan": [cue("ordered the mounted regiment", "15:49", "umr1", "column")],
    "The charge": [cue("the bugles sounded", sound="bugles sounding the advance"),
                   cue("took a volley", "16:00:36", "b41", "firing", sound="a distant volley from the 41st's front line", take="flintlock/volley-5.m4a"),
                   cue("and a second", "16:00:43", "b41", "firing", sound="a second volley", take="flintlock/volley-4.m4a"),
                   cue("columns got in motion", "16:00:52", "umr1", "charge"), cue("went through the front line", "16:01:04", "b41", "rout"),
                   cue("contest in front was over", "16:01:46", "b41res", "rout")],
    "The Forlorn Hope": [cue("rode ahead", "16:02:12", "ufh", "charge"),
                         cue("nearly all cut down", "16:03:12", "ufh", "rout", sound="the warriors' fire at a few paces", take="flintlock/volley-7.m4a"),
                         cue("ordered his men to dismount", "16:03:40", "umr2", "firing")],
    "The 41st lays down its arms": [cue("fired into the rear", "16:04:20", "umr1", "firing", sound="the horsemen firing into the rear of the British lines", take="flintlock/volley-6.m4a"),
                                    cue("laid down its arms", "16:04:50", "b41", "surrender"), cue("The gun upon the road", "16:05:05", "bgun", "surrender"),
                                    cue("got away through the wood", "16:06", "bbull", "retreat")],
    "Tecumseh falls": [cue("a fierce fight", "16:12:05", "itec", "firing", sound="a fierce fight on the neck, muskets and rifles", take="flintlock/volley-5.m4a"),
                       cue("came forward against the angle", "16:12:30", "iosh", "firing"), cue("Tecumseh was killed", "16:13:30", "itec", "firing"),
                       cue("gave way into the great swamp", "16:14:10", "itec", "retreat")],
    "The fight along the swamp": [cue("running fire", "16:16:30", "iosh", "firing", sound="a scattering, running fire along the swamp", take="flintlock/scatter-3.m4a"),
                                  cue("Shelby ordered Simrall's regiment", "16:19", "usim", "line"), cue("King's brigade up", "16:20", "uking", "line"),
                                  cue("cut off in the wood", "16:21", "b41lt", "retreat"), cue("gave themselves up", "16:27", "b41lt", "surrender")],
    "After Procter": [cue("rode after Procter", "16:30:40", "upayne", "column", sound="about sixty horsemen riding off", take="common/hooves-4.m4a")],
}
assert set(CUES) <= set(NARRATION), set(CUES) - set(NARRATION)
events = [dict(t=t, title=a, text=b, narration=NARRATION[a], **({"joined": True} if a in JOINED else {}), **({"brief": True} if a in BRIEF else {}),
               at=list(NM(*at_)), view=v, speed=s, **({"when": w} if w else {}), **({"cues": CUES[a]} if a in CUES else {})) for t, a, b, at_, v, s, w in CHAPTERS]
for e in events:  # without `when` the card speaks the nearest hour (app.js chapterWhen), so it must be near the frame's clock
    s = sec(e["t"]) % 86400; hh = [n % 12 or 12 for n in (int(s // 3600), int(s // 3600) + 1)]; num = re.search(r"\d+", e.get("when", ""))
    assert not num or int(num[0]) in hh, (e["t"], e["when"], "the card's hour is not the frame's")
    assert e["speed"] in (1, 2, 5, 10, 20, 30, 60, 120, 300, 600, 1800, 3600, 7200), (e["t"], e["speed"], "not on the speed menu (sim.js SPEEDS)")
    assert "when" in e or abs(s - math.floor(s / 3600 + 0.5) * 3600) <= 15 * 60, (e["t"], e["title"], "give it a when")

battle = dict(
    id="thames", name="The Thames", date="1813-10-05", dateText="5 October 1813", place="Near Moraviantown, on the Thames, Upper Canada (Ontario)",
    origin=dict(lat=LAT0, lon=LON0), extent=2800, start=START, end=END, sunrise="06:01", sunset="17:35", speed=30, menPerDot=5,
    water=WATER, terrainExaggeration=3, contourInterval=1, trees=dict(density=0.004),
    wind=dict(x=0.4, y=0.3), view=dict(x=0, y=0, width=2800),
    sides=dict(american=dict(name="Americans (Harrison, Shelby)", color="#27497f", light="#6f8fc4", dark="#12254a"),
               british=dict(name="British and First Nations (Procter, Tecumseh)", color="#b3331f", light="#d87a68", dark="#5a150c")),
    features=features, units=units, events=events,
    outcome={"result": "American victory: the 41st taken and Tecumseh killed", "losses": [
        ["american", "29 by Harrison's letter: 7 killed and 22 wounded, five of whom died. McAfee's journal has 10 killed and 35 wounded, and his history 17 killed and 30 wounded in the mounted regiment alone; the park's panels give 12 killed and 17 wounded."],
        ["british", "Harrison: 12 British killed, 22 wounded and 601 regulars taken, counting men caught in the boats and in the pursuit; Bullock: 12 of the 41st killed and 36 wounded. The British return lists 634 of all ranks lost in the retreat and the action. Harrison found 33 warriors dead upon the ground; a British count gives 16 with Tecumseh."]],
        "note": "About fifty men of the 41st got away through the wood with Lt. Bullock. The clock times are officers' watches and later memory, good to about a quarter of an hour."},
    sources=[
        "William Henry Harrison to the Secretary of War, Detroit, 9 October 1813, in Logan Esarey, ed., <a href='https://archive.org/details/governors-messages-and-letters-harrison-v-2' target='_blank'><i>Messages and Letters of William Henry Harrison</i></a>, vol. II (Indiana Historical Commission, 1922), pp. 557-565: the march, Arnold's Mill by nine and the crossing by twelve, the order of battle, the open order, the charge, the returns.",
        "Procter to de Rottenburg, 23 October and 16 November 1813; Prevost to Bathurst, 30 October; the General Order of 24 November, in William Wood, ed., <a href='https://archive.org/details/publicationsofch02unse' target='_blank'><i>Select British Documents of the Canadian War of 1812</i></a>, vol. II (Champlain Society, 1923), pp. 294-296 and 322-341.",
        "John Richardson, <a href='https://archive.org/details/in.ernet.dli.2015.168702' target='_blank'><i>War of 1812</i></a> (1842), ed. A. C. Casselman (Toronto, 1902), ch. XI, pp. 204-242, with Lt. Richard Bullock's letter of 6 December 1813 and an officer's memoranda of 3 to 5 October: one o'clock, the forming, the 41st's state in the field, the two lines, the light company, four o'clock. Richardson, a volunteer of 16 in the light company, wrote 29 years later.",
        "Robert B. McAfee, <a href='https://archive.org/details/historyoflatewar00mcafe' target='_blank'><i>History of the Late War in the Western Country</i></a> (Lexington, 1816), pp. 412-430, by a captain in Johnson's regiment: the swamps, the waggoner, the two battalions, the fire at a few paces, the seven or eight minutes, the half hour along the swamp.",
        "Benson J. Lossing, <a href='https://archive.org/details/pictorialfieldbo00lossuoft' target='_blank'><i>The Pictorial Field-Book of the War of 1812</i></a> (1868), pp. 549-561, with his map and his visit of 1860. Bennett H. Young, <a href='https://archive.org/details/battleofthamesin00youn' target='_blank'><i>The Battle of the Thames</i></a> (Filson Club, 1903): the Kentucky regiments, the Forlorn Hope, half past four. Katherine B. Coutts, 'Thamesville and the Battle of the Thames', Ontario Historical Society <i>Papers and Records</i> IX (1910): the lots and the relics.",
        "The Tecumseh Parkway interpretive panels (Municipality of Chatham-Kent), the Historic Sites and Monuments Board and Ontario Heritage Trust plaques, as transcribed with their positions at the <a href='https://www.hmdb.org/m.asp?m=71410' target='_blank'>Historical Marker Database</a>; Carl Benn's background paper for the Ontario Heritage Trust (2013). Wikipedia, <a href='https://en.wikipedia.org/wiki/Battle_of_the_Thames' target='_blank'>Battle of the Thames</a> (read 29 November 2026), for Sugden's and Antal's figures; their books were not consulted.",
        "Terrain: " + T["source"] + ". Resampled to 10 m. The surface model's modern woodlots and buildings are taken down to the plain, and the swamps, long drained, are lowered a little so the contours draw their edges. The river and the Longwoods Road from OpenStreetMap contributors (ODbL), with the monument. The road round the bend follows the lot fronts of the Gore of Zone in the Ontario lot fabric: contains information licensed under the Open Government Licence - Ontario. Sunrise and sunset computed for the place and date, in local mean time.",
        "What is reconstructed: no mark on the field dates from 1813. The British front line is placed across the old road at the corner of Lots 4 and 5, where the relics were found, from Harrison's two to three hundred yards to the swamp and Young's straight thousand feet of road; it could stand 250 m either way along the road, and the British distances to Moraviantown would put it nearer the monument or beyond it. The second line is Bullock's 200 yards behind. The small swamp and the great swamp's edge are drawn from Harrison, McAfee and Lossing's map, within 150 to 200 m. The American lines, the order the brigades came up, and every clock time but one o'clock, four and half past four are placed from the sources' distances and durations. The 41st is split into its two lines and the light company, the warriors into Tecumseh's 200 and Oshawahnah's 300, and the mounted regiment's 950 into its battalions, by estimate; the other Kentucky regiments are an even share of Harrison's 3,000. The mounted men who fought on foot are still drawn as horse.",
    ],
)
json.dump(battle, open(HERE + "battle.json", "w"), indent=1)
print(len(units), "units,", len(events), "events,", len(features), "features,", sum(u["strength"] for u in units if u["side"] == "american"), "Americans,", sum(u["strength"] for u in units if u["side"] == "british"), "British and First Nations")
