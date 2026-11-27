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
# x -1000, where the natural neck is 2 to 7 m, the ground is capped at 7 m; then inside the note's box (x -1600 to 800,
# y -200 to 2800) dry ground is smoothed over 250 m, blended into the untouched DEM over the box's last 200 m, so no
# embankment, pit or cliff is left and the natural rise toward Cook's Tavern keeps its slope. Inside the slag box ground
# above 4 m goes to 2 m. A cell of exactly 0 is a gap to the page, so the shore's zeros go to 0.1, still water. The work is
# done once on the fetched grid and marked in terrain.json, so the script can be rerun.
T = json.load(open(HERE + "terrain.json"))
COLS, SP = T["cols"], T["spacing"]; HALF = COLS * SP / 2
WATER = 0.3  # open water is -0.3 m in the grid, tidal marsh 0.3 to 1 m, the neck 2 to 8 m
MODERN, SLAG, CORE_X, CAP, RADIUS, FEATHER = (-1600, 800, -200, 2800), (-1500, 0, -3000, -2200), -1000, 7.0, 12, 200
FITTED = "1814 ground: modern earthworks capped and smoothed by battles/baltimore/make.py"
def cell_xy(i): r, c = divmod(i, COLS); return -HALF + (c + 0.5) * SP, HALF - (r + 0.5) * SP
def within(box, x, y): return box[0] <= x <= box[1] and box[2] <= y <= box[3]
if T.get("fitted") != FITTED:
    Z0 = list(T["z"])
    for i, v in enumerate(Z0):
        x, y = cell_xy(i)
        if within(MODERN, x, y) and x >= CORE_X and v > CAP: Z0[i] = CAP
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
        if within(MODERN, x, y) and v > WATER:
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
# Stricker's camp at the meeting house is cleared. Every edge is good to about 150 m.
FIELDS = [PALING[1:] + [(-520, 1100), (700, 1100), (700, 200), (-640, 200)], quad(1150, -400, 220, 180)]
CAMP_US = quad(-1100, 1100, 200, 150)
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
    dict(type="road", name="Long Log Lane (North Point Road)", pts=ROAD, **label_on(ROAD, 1650, 70)),
    dict(type="road", name="Trappe Road", pts=TRAPPE, **label_on(TRAPPE, 1200, 50)),
    dict(type="fence", name="the paling (about here)", pts=PALING, **label_on(PALING, 200, -70)),
    dict(type="camp", poly=CAMP_US, **{"until": D(12, "07:30")}),
    dict(type="camp", poly=CAMP_BR, **{"from": D(12, "18:00"), "until": D(13, "05:30")}),
    dict(name="Methodist Meeting House", at=[P['meeting'][0] - 40, P['meeting'][1] + 70]),
    dict(name="Godly Wood", at=[-1350, 450]),
    dict(name="Cook's Tavern", at=[P['cooks'][0], P['cooks'][1] + 70]),
    dict(name="log house (about here)", at=[P['log_house'][0] + 95, P['log_house'][1] - 40]),
    dict(name="Bouldin's farm (about here)", at=[P['bouldin'][0], P['bouldin'][1] + 70]),
    dict(name="Gorsuch's farm (about here)", at=[P['gorsuch'][0] - 170, P['gorsuch'][1] - 40]),
    dict(name="Ross mortally wounded (about here)", at=[P['ross'][0], P['ross'][1] - 70]),
    dict(name="to Baltimore", at=[NW_EDGE[0] + 260, NW_EDGE[1] + 130], rot=-20),
    dict(name="to North Point", at=[SE_EDGE[0] - 240, SE_EDGE[1] + 150], rot=66),
]
WATER_LABELS = [dict(name="Bear Creek", at=[150, -1100]), dict(name="Back River", at=[900, 2050], rot=-25), dict(name="Bread and Cheese Creek", at=[-300, 1610], rot=-28)]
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
    ("aisquith", "american", "Aisquith", "Aisquith's and a few other riflemen, about seventy, with Heath", "Capt. Aisquith", "riflemen", 70, dict(loose=True)),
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
def lose(id, t0, t1, n): at(id, t0); at(id, t1, strength=carried(id, "strength") - n)
def regroup(id, t, n):  # a change of strength that is not a loss: hidden for a second, so no casualty markers are left
    s = carried(id, "state"); keys(id, [K(t, last(id), state="hidden"), K(fmt(sec(t) + 1), last(id), state=s, strength=n)])
def detach(src, id, t, p, h, state="line"):  # a detachment leaves its parent unit, which is that much weaker
    regroup(src, t, carried(src, "strength") - BASE[id][6]); appear(id, fmt(sec(t) + 1), p, state, h=h, strength=BASE[id][6])
def rejoin(id, dst, t):  # a detachment goes back into its parent unit, which is that much stronger
    n = carried(id, "strength"); at(id, t, state="hidden"); regroup(dst, t, carried(dst, "strength") + n)

# ---- 12 September, seven in the morning: Stricker's brigade at the meeting-house camp, the cavalry at Gorsuch's ----
for i, id in enumerate(("md5", "md27", "montgomery", "montgomery2", "md39", "md51", "md6", "rifles")):
    appear(id, START, (-1230 + 70 * (i % 4), 1040 + 90 * (i // 4)), "column", h=120)
appear("cavalry", START, P['gorsuch'], "line", h=330)
for id in ("sadtler", "heath", "aisquith", "guard"): appear(id, START, P['meeting'], "hidden", h=120)
for id, row in BASE.items():
    if row[1] == "british": appear(id, START, SE_EDGE, "hidden", h=340)
for id in KEYS:
    if sec(KEYS[id][-1]["t"]) < sec(END): at(id, END)

# ---- assemble and check ----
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

# ---- chapters: (time, title, text, camera centre, metres across, playback speed, when) ----
CHAPTERS = []
events = [dict(t=t, title=a, text=b, at=list(at_), view=v, speed=s, **({"when": w} if w else {})) for t, a, b, at_, v, s, w in CHAPTERS]
for e in events:  # without `when` the card speaks the nearest hour (chapterWhen in the page), so it must be near the frame's clock
    s = sec(e["t"]) % 86400; hh = [n % 12 or 12 for n in (int(s // 3600), int(s // 3600) + 1)]; num = re.search(r"\d+", e.get("when", ""))
    assert not num or int(num[0]) in hh, (e["t"], e["when"], "the card's hour is not the frame's")
    assert "when" in e or abs(s - math.floor(s / 3600 + 0.5) * 3600) <= 15 * 60, (e["t"], e["title"], "give it a when")
    assert e["speed"] in (1, 2, 5, 10, 20, 30, 60, 120, 300, 600, 1800, 3600, 7200), (e["title"], e["speed"], "not a speed the menu offers (sim.js SPEEDS)")
assert [sec(e["t"]) for e in events] == sorted(sec(e["t"]) for e in events)
OUTCOME = {"result": "", "losses": []}
SOURCES = ["Terrain: " + T["source"] + "."]

battle = dict(
    id="baltimore", name="Battle of North Point", date="1814-09-12", dateText="12 to 14 September 1814",
    place="North Point Road on Patapsco Neck, below Baltimore, Maryland",
    origin=dict(lat=LAT0, lon=LON0), extent=2 * HALF, start=START, end=END, sunrise="05:38", sunset="18:15", speed=60, lapse=3600, menPerDot=5,
    water=WATER, terrainExaggeration=3, contourInterval=1, trees=dict(density=0.002, clear=[CAMP_US]), fields=FIELDS,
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
