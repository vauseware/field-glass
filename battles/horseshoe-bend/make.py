# Builds battles/horseshoe-bend/battle.json. Run from the repo root: python3 battles/horseshoe-bend/make.py
# Local metres from 32.9730N 85.7360W (x east, y north). The 3 km square holds the bend of the Tallapoosa: the
# peninsula from the neck to the toe, the Red Sticks' log barricade across the neck, Gun Hill and the field north of it
# to Cotton Patch Hill, Bean's Island, both arms of the river, Coffee's ground south and west of the bend, and the edge
# of the Newyaucau flat. Every place is kept in latitude and longitude, or in the research note's local metres where
# the note gives only those (N below), and converted once. Anchors are OpenStreetMap points on the park's tour road;
# the barricade, Gun Hill and the armies' lines are fitted from the park's map to about 40 m, and the rest are the
# note's placements, labelled "about here" where it gives them at 200 m or worse. Strengths by regiment are the note's
# split of the recorded totals: 2,000 with Jackson, 700 mounted men and 600 allies with Coffee, 1,000 Red Sticks.
import json, math, re
HERE = "battles/horseshoe-bend/"
LAT0, LON0 = 32.9730, -85.7360
KX, KY = 111320 * math.cos(math.radians(LAT0)), 111320  # tools/fetch_terrain.py's metres per degree, as the note uses
def M(lat, lon): return (round((lon - LON0) * KX), round((lat - LAT0) * KY))
def N(x, y): return (LAT0 + y / KY, LON0 + x / KX)  # a place the note gives in its local metres, kept as lat/lon

# ---- terrain ----
T = json.load(open(HERE + "terrain.json"))
COLS, SP = T["cols"], T["spacing"]; HALF = COLS * SP / 2; EDGE = 1500
WATER = 162.6  # 3DEP flattens the river to 162.0 to 162.4 m; the lowest dry ground beside it reads 163 m and up
assert min(T["z"]) > 0.1, min(T["z"])  # the page draws exactly 0 as missing data; this ground is 161 to 240 m
def z(x, y):
    c, r = int((x + HALF) / SP), int((HALF - y) / SP)
    return T["z"][r * COLS + c] if 0 <= c < COLS and 0 <= r < COLS else -1
def on_map(p, m=0): return max(abs(p[0]), abs(p[1])) <= EDGE - m
def on_land(p): return on_map(p) and z(*p) > WATER

# ---- plane geometry ----
def heading(a, b): return round(math.degrees(math.atan2(b[0] - a[0], b[1] - a[1])) % 360)
def dv(h): r = math.radians(h); return (math.sin(r), math.cos(r))
def rv(h): r = math.radians(h); return (math.cos(r), -math.sin(r))
def slot(c, h, u, back=0):  # u metres along the right-hand side of a unit facing h, back metres to its rear
    dx, dy = dv(h); rx, ry = rv(h)
    return (round(c[0] + u * rx - back * dx), round(c[1] + u * ry - back * dy))

# ---- geography: places ----
PLACES = {
    # OpenStreetMap: the park's tour road and overlooks
    'stop2': (32.97412, -85.73605), 'loop_jn': (32.97252, -85.73662), 'stop1': (32.97732, -85.73792),
    'stop3': (32.96841, -85.74292), 'stop4': (32.96957, -85.73847), 'cotton_patch': (32.98064, -85.73484),
    # fitted from the park's map, about 40 m
    'gun_hill': (32.97578, -85.73600), 'wall_w': (32.97462, -85.73723), 'wall_road': (32.97444, -85.73630), 'wall_e': (32.97358, -85.73380),
    'village_overlook': (32.96976, -85.73983),
    # the note's placements from the park's map, the 1814 sketches and the DEM
    'guns': (32.97538, -85.73605),  # Gun Hill's south brow, 60 m
    'line1': (32.97718, -85.73418), 'line2': (32.97641, -85.73452),  # Jackson's first and second lines, 100 m
    'bean_island': (32.97489, -85.73921), 'high_ground': (32.97138, -85.73761),
    'tohopeka': (32.96797, -85.74103),  # 100 m
    'launch': (32.96572, -85.74114), 'landing': (32.96680, -85.74114),  # the Cherokee crossing, 150 m
    'hammond': (32.97399, -85.73204),  # opposite the upper end of the wall, 100 m
    'coffee_line': (32.96267, -85.74028),  # a quarter mile from the river, 200 m
    'newyaucau': (32.97839, -85.72422),  # 300 m
    'coffee_cross': (32.97803, -85.72904),  # 300 m
}
P = {k: M(*v) for k, v in PLACES.items()}
NOTE = {  # the note's local metres for the places it gives only so
    'j_edge': (-700, 1480), 'c_edge': (-1480, -700),  # where Jackson's and Coffee's columns come on
    'bank_w': (-650, -830), 'bank_e': (-250, -820),  # the Cherokee and Lower Creeks along the south bank
    'post_bluff': (-820, -300), 'post_east': (250, -250), 'post_east2': (300, -50),  # Coffee's posts on the bank after noon
    'last_stand': (-470, -160),  # under the west bluff; the note's (-330, -150) is on the ridge top, 140 m east
    'montgomery': (40, 105),  # the wall's middle angle
}
P.update({k: M(*N(*v)) for k, v in NOTE.items()})

# ---- geography: the wall ----
# The barricade across the neck: a shallow V bowed 27 m toward the village, in zigzag legs, from the island channel to
# the east arm. WALL(f, back) is the point a fraction f of the way from its west end, `back` metres north of it.
WW, WE = P['wall_w'], P['wall_e']
CH = (WE[0] - WW[0], WE[1] - WW[1]); CL = math.hypot(*CH); CU = (CH[0] / CL, CH[1] / CL); NORM = (-CU[1], CU[0])  # NORM points north-north-east
WALL_H = heading((0, 0), NORM)  # the way Jackson's men face it is WALL_H + 180
def WALL(f, back=0, depth=27):
    s = depth * (1 - abs(2 * f - 1))
    return (round(WW[0] + CH[0] * f + NORM[0] * (back - s)), round(WW[1] + CH[1] * f + NORM[1] * (back - s)))
WALL_PTS = [WALL(i / 8, 6 if i % 2 else 0) for i in range(9)]

# ---- features ----
def quad(x0, y0, x1, y1): return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
JACKSON_TRACK = [P['j_edge'], (-250, 1150), (40, 850), P['line1']]
COFFEE_TRACK = [P['c_edge'], (-1000, -1000), (-700, -1150), P['coffee_line']]
TOWN_HUTS = [(-560, -520), (-500, -600), (-420, -520), (-380, -610), (-600, -600)]
features = [
    dict(type="works", name="the log barricade", pts=WALL_PTS),
    dict(type="road", name="Jackson's track (about here)", pts=JACKSON_TRACK, at=[-420, 1250], rot=-40),
    dict(type="road", name="Coffee's track (about here)", pts=COFFEE_TRACK, at=[-1150, -980], rot=25),
] + [dict(type="camp", poly=quad(x - 20, y - 14, x + 20, y + 14)) for x, y in TOWN_HUTS] + [
    dict(name="Gun Hill", at=[P['gun_hill'][0] + 150, P['gun_hill'][1] + 20]),
    dict(name="Bean's Island", at=[P['bean_island'][0], P['bean_island'][1] + 90]),
    dict(name="Tohopeka", at=[P['tohopeka'][0] + 40, P['tohopeka'][1] + 110]),
    dict(name="the high ground", at=[P['high_ground'][0] + 60, P['high_ground'][1] + 40]),
    dict(name="Tallapoosa River", at=[-900, 450], rot=-60), dict(name="Tallapoosa River", at=[560, -200], rot=-70),
    dict(name="Cotton Patch Hill", at=[205, 760]),
    dict(name="Newyaucau (burnt), about here", at=[P['newyaucau'][0], P['newyaucau'][1] - 80]),
    dict(name="Montgomery fell, about here", at=[P['montgomery'][0] + 30, P['montgomery'][1] - 95]),
    dict(name="to Jackson's camp, 6 miles", at=[-980, 1440]),
    dict(name="to the Little Island ford, 3 miles", at=[-1180, -560]),
    dict(name="to Emuckfau", at=[-1280, 1330]),
]
for f in features:
    if "at" in f: assert on_land(f["at"]) and on_map(f["at"], 50), (f.get("name"), f["at"], z(*f["at"]), "a label off the map or off the land")
def label_box(f): w = len(f["name"]) * 10; return (f["at"][0] - w, f["at"][1] - 22, f["at"][0] + w, f["at"][1] + 22)
LABELS = [label_box(f) for f in features if "at" in f]
CLASH = [(a, b) for i, a in enumerate(LABELS) for b in LABELS[i + 1:] if a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]]
assert not CLASH, ("labels on labels", CLASH)
# Woods over the whole frame, cleared in front of the wall (the stumps of its logs), round the huts and on the old
# fields of Newyaucau.
CLEAR = [[WALL(0, 10), WALL(1, 10), WALL(1, 260), WALL(0, 260)], quad(-640, -680, -300, -460), quad(850, 420, 1450, 820)]

# ---- order of battle: (id, side, short, name, commander, type, strength, extra) ----
LOOSE, R3 = dict(loose=True), dict(ranks=3)  # three ranks: the storming line packs onto a wall 375 m long
OOB = [
    # Jackson's army at the neck, about 2,000
    ("us39", "american", "39th Infantry", "39th US Infantry, which led the storm", "Col. John Williams; Maj. Lemuel P. Montgomery (killed)", "infantry", 430, R3),
    ("advance", "american", "advance guard", "The advance guard, in front of the regulars", "Adjutant Sitler", "light_infantry", 100, {}),
    ("gordon", "american", "Gordon's spies", "Capt. Gordon's company of spies, on the left of the line", "Capt. Gordon", "riflemen", 50, LOOSE),
    ("bunch", "american", "Bunch", "A few companies of the 2nd East Tennessee Militia, Doherty's brigade, on the right", "Col. Samuel Bunch", "militia", 200, R3),
    ("allison", "american", "Allison", "1st East Tennessee Militia, Doherty's brigade, on the right", "Col. Ewen Allison", "militia", 350, R3),
    ("mcmurry", "american", "McMurry", "Part of the 1st West Tennessee Militia, Johnston's brigade, on the left", "Capt. James McMurry (Col. Richard C. Napier's regiment)", "militia", 200, R3),
    ("copeland", "american", "Copeland", "3rd Tennessee Militia, Johnston's brigade, in reserve", "Col. Stephen Copeland", "militia", 350, {}),
    ("cheatham", "american", "Cheatham", "2nd Tennessee Militia, in reserve", "Col. Archer Cheatham", "militia", 300, {}),
    ("guns", "american", "Parrish's guns", "The artillery company: one 6-pounder and one 3-pounder", "Capt. Joel Parrish; Capt. Bradford, chief engineer", "artillery", 40, dict(guns=2)),
    ("rear", "american", "rear guard", "The rear guard, with the wagons, pack horses and wounded", "", "militia", 80, {}),
    # Coffee's detachment outside the bend, about 1,300
    ("dyer", "american", "Dyer", "Tennessee Volunteer Mounted Gunmen, Coffee's brigade, in the line of battle", "Col. Robert Dyer; Brig. Gen. John Coffee", "cavalry", 270, {}),
    ("dyer_bank", "american", "gunmen on the bank", "A third of Coffee's mounted gunmen, posted round the bend at noon", "Brig. Gen. John Coffee", "cavalry", 130, {}),
    ("brown", "american", "Brown's gunmen", "East Tennessee Volunteer Mounted Gunmen, placed under Coffee", "Col. John Brown", "cavalry", 200, {}),
    ("hammond", "american", "Hammond", "Hammond's rangers, on the bank opposite the upper end of the wall", "Capt. Eli Hammond", "riflemen", 50, LOOSE),
    ("russell", "american", "Russell's spies", "Russell's company of spies, part of whom crossed with the Cherokee", "Capt. William Russell", "riflemen", 50, LOOSE),
    ("bean", "american", "Bean", "Lt. Bean's forty men, sent to the island", "Lt. Jesse Bean", "riflemen", 40, LOOSE),
    ("cherokee_x", "american", "Cherokee (crossing)", "The Cherokee who swam for the canoes and crossed into the bend", "Col. Gideon Morgan; Capt. Kerr, among the first over", "riflemen", 200, LOOSE),
    ("cherokee", "american", "Cherokee", "The Cherokee regiment on the south bank", "Col. Richard Brown; Maj. John Walker (the record does not say which party each was with)", "riflemen", 300, LOOSE),
    ("creeks", "american", "Lower Creeks", "The Lower Creek allies", "Maj. William McIntosh", "riflemen", 100, LOOSE),
    # The Red Sticks, about 1,000 from six towns. The record gives no place or number for any town's warriors: the
    # split and the places are the replay's, so the units carry the town names only as a drawing convenience.
    ("oakchaya", "redstick", "Oakchaya", "Red Stick warriors of Oakchaya; their place on the wall is not recorded", "", "riflemen", 150, {}),
    ("newyaucau", "redstick", "Newyaucau", "Red Stick warriors of Newyaucau; their place on the wall is not recorded", "", "riflemen", 150, {}),
    ("oakfuskee", "redstick", "Oakfuskee", "Red Stick warriors of Oakfuskee, Menawa's town; their place on the wall is not recorded", "Menawa", "riflemen", 170, {}),
    ("eufaula", "redstick", "Eufaula", "Red Stick warriors of Eufaula; their place on the wall is not recorded", "", "riflemen", 150, {}),
    ("fishponds", "redstick", "Fish Ponds", "Red Stick warriors of Fish Ponds; their place on the wall is not recorded", "", "riflemen", 140, {}),
    ("hillabee", "redstick", "Hillabee", "Red Stick warriors of Hillabee; their place is not recorded", "", "riflemen", 140, {}),
    ("town", "redstick", "at the town", "About a hundred warriors among the huts of Tohopeka, with the women and children", "", "riflemen", 100, LOOSE),
]
BASE = {r[0]: r for r in OOB}
assert sum(r[6] for r in OOB if r[1] == "redstick") == 1000 and sum(r[6] for r in OOB[:10]) == 2100 and sum(r[6] for r in OOB[10:19]) == 1340

# ---- movement ----
START, END = "09:00", "19:15"
def sec(t): h, m, *s = map(int, t.split(':')); return h * 3600 + m * 60 + (s[0] if s else 0)
def fmt(s): s = int(round(s)); return f"{s // 3600:02d}:{s % 3600 // 60:02d}" + (f":{s % 60:02d}" if s % 60 else "")
def plus(t, mins): return fmt(sec(t) + mins * 60)
def K(t, p, **kw): return dict(t=t, x=round(p[0]), y=round(p[1]), **kw)
KEYS = {}
def carried(id, f): return next((k[f] for k in reversed(KEYS.get(id, [])) if f in k), {"state": "line", "strength": BASE[id][6]}.get(f))
def keys(id, ks):  # every leg starts where the unit stands, unless it is coming out of hiding
    if KEYS.get(id):
        a, b = KEYS[id][-1], ks[0]
        assert carried(id, "state") == "hidden" or (a["x"], a["y"]) == (b["x"], b["y"]), (id, a["t"], b["t"], "a leg must start where the unit stands")
    KEYS[id] = KEYS.get(id, []) + ks
def last(id): k = KEYS[id][-1]; return (k["x"], k["y"])
def at(id, t, **kw):  # a key where it stands; at the time of its last key, that key takes the change
    if KEYS[id][-1]["t"] == t: KEYS[id][-1].update(kw)
    else: keys(id, [K(t, last(id), **kw)])
def stand(id, t, p, h, state="line", **kw): keys(id, [K(t, p, h=h, state=state, **kw)])
def strength(id): return carried(id, "strength")
def lose(id, t, n, **kw): at(id, t, strength=strength(id) - n, **kw)
def down_to(id, t, frac, **kw): at(id, t, strength=round(BASE[id][6] * frac), **kw)
def mv(id, t0, t1, *pts, h=None, state="line", moving="column", **kw):  # from where it stands at t0 to the last point at t1, times spread by distance
    pts = [last(id)] + [p for p in pts]; d = [0]
    for a, b in zip(pts, pts[1:]): d.append(d[-1] + math.dist(a, b))
    ks = [K(fmt(sec(t0) + (sec(t1) - sec(t0)) * d[i] / d[-1]), p, h=heading(p, pts[i + 1]) if i + 1 < len(pts) else heading(pts[i - 1], p)) for i, p in enumerate(pts)]
    ks[0]["state"] = moving; ks[-1]["state"] = state; ks[-1].update(kw)
    if h is not None: ks[-1]["h"] = h
    if KEYS[id][-1]["t"] == ks[0]["t"]: KEYS[id][-1].update(ks.pop(0)); KEYS[id] += ks  # it starts where it stands
    else: keys(id, ks)
def walk(id, t0, *pts, kmh=3.0, **kw):  # mv() at a pace from t0; returns the arrival time
    d = sum(math.dist(a, b) for a, b in zip([last(id)] + list(pts), pts)); t1 = fmt(sec(t0) + d / (kmh / 3.6))
    mv(id, t0, t1, *pts, **kw); return t1
def enter(id, t, p, *pts, **kw):  # hidden till t, comes on at p and marches on
    stand(id, START, p, heading(p, pts[0]), state="hidden"); stand(id, t, p, heading(p, pts[0]), state="column"); return walk(id, plus(t, 0.5), *pts, **kw)
def fire(id, t0, t1, after="line", **kw): at(id, t0, state="firing", **kw); at(id, t1, state=after)

# ---- the Red Sticks behind the wall and at the town ----
RS_WALL = dict(oakchaya=0.1, newyaucau=0.3, oakfuskee=0.5, eufaula=0.7, fishponds=0.9)
for id, f in RS_WALL.items(): stand(id, START, WALL(f, -14), WALL_H)
stand("hillabee", START, (-20, -20), WALL_H)
stand("town", START, P['tohopeka'], 20)

# ---- 09:30 to 10:30: Jackson's column comes in from the north-west and forms across the neck ----
# The head reaches Cotton Patch Hill about ten, "slowly and in order"; each regiment then files to its place in the
# first line, 400 yards from the wall. Bunch and Allison on the right, the 39th in the centre with the advance guard in
# front, McMurry and Gordon on the left; Copeland left rear, Cheatham right rear.
FACE = (WALL_H + 180) % 360
LINE1 = dict(allison=(145, 0), bunch=(65, 0), advance=(0, -60), us39=(0, 0), mcmurry=(-85, 0), gordon=(-170, 0),
             copeland=(-100, 160), cheatham=(110, 160), rear=(0, 330))
ORDER = [("advance", "09:30"), ("gordon", "09:32"), ("us39", "09:34"), ("bunch", "09:37"), ("allison", "09:39"), ("mcmurry", "09:42"),
         ("guns", "09:44"), ("copeland", "09:46"), ("cheatham", "09:49"), ("rear", "09:52")]
for id, t in ORDER:
    arr = enter(id, t, P['j_edge'], *JACKSON_TRACK[1:3], kmh=2.0, state="column")
    if id == "guns": walk(id, arr, P['guns'], kmh=3.0, h=FACE, state="line")
    else: walk(id, arr, slot(P['line1'], FACE, *LINE1[id]), kmh=3.0, h=FACE, state="line")
# ---- 09:30 to 10:30: Coffee's column comes in from the west, forms line within half a mile of the village about ten
# past ten, and goes on to within a quarter mile of the river as the guns open ----
C_ORDER = [("hammond", "09:30"), ("russell", "09:31"), ("dyer", "09:32"), ("dyer_bank", "09:35"), ("brown", "09:37"), ("bean", "09:39"),
           ("cherokee", "09:41"), ("cherokee_x", "09:44"), ("creeks", "09:47")]
C_HALF, C_FACE = (-950, -1030), 30
C_SLOT = dict(dyer=(0, 0), dyer_bank=(110, 0), brown=(-130, 0), hammond=(0, -50), russell=(80, -50), bean=(-80, -50),
              cherokee=(-420, 30), cherokee_x=(-420, 110), creeks=(260, 60))
for id, t in C_ORDER:
    arr = enter(id, t, P['c_edge'], (-1000, -1000), kmh=3.0 if BASE[id][5] == "cavalry" else 2.5, state="column")
    walk(id, max(arr, "10:00"), slot(C_HALF, C_FACE, *C_SLOT[id]), kmh=2.5, h=C_FACE, state="line")
for id, (u, b) in C_SLOT.items(): mv(id, "10:12", "10:30", slot(P['coffee_line'], C_FACE, u, b), h=C_FACE, moving="line")
# He halts the line against the Oakfuskee villages down the river, and sends the Indians forward to take the bank
for id in ("dyer", "dyer_bank", "brown"): at(id, "10:36", h=250)

# ---- 10:30 to 12:30: the guns on Gun Hill, two hours of fire with intermissions; the line closes to 300 yards ----
at("guns", "10:30:30", state="firing"); lose("guns", "11:30", 6); lose("guns", "12:20", 5); at("guns", "12:30", state="line")
for id in ("advance", "gordon"): fire(id, "10:33", "10:50")
for id in ("us39", "bunch", "allison", "mcmurry"): fire(id, "10:33", "10:45")
for id, (u, b) in LINE1.items(): mv(id, "11:25", "11:35", slot(P['line2'], FACE, u, b), h=FACE)
for id in ("advance", "gordon", "us39", "bunch", "allison", "mcmurry"): fire(id, "11:45", "12:28")
for id in RS_WALL: at(id, "10:34", state="firing"); down_to(id, "12:30", 0.9)
# Coffee's Indians take the bank round the toe; Hammond's rangers go round to the east bank opposite the upper end of
# the wall; Bean takes forty men round by the west bank and over to the island
mv("cherokee", "10:32", "11:10", ((P['bank_w'][0] + P['bank_e'][0]) / 2, -828), h=0)
mv("cherokee_x", "10:34", "11:10", (-480, -880), h=0)
mv("russell", "10:34", "11:10", (-430, -890), h=0)
mv("creeks", "10:36", "11:10", (-120, -805), h=350)
mv("hammond", "10:47", "11:15", (100, -900), (450, -500), (430, -100), P['hammond'], h=230)
mv("bean", "10:46", "11:08", (-900, -800), (-850, -200), (-650, 150), (-470, 230), h=90)
mv("bean", "11:12", "11:20", P['bean_island'], h=90, moving="column")
fire("hammond", "11:20", "11:35")

# ---- 12:00: the Cherokee swim for the canoes and cross; Tohopeka burns ----
for id in ("cherokee_x", "russell"):
    mv(id, "11:52", "11:58", (P['launch'][0] + (40 if id == "russell" else 0), P['launch'][1] + 10), h=0)
    mv(id, "12:04", "12:07:15", (P['landing'][0] + (40 if id == "russell" else 0), P['landing'][1]), h=10, moving="column")
    mv(id, "12:07:15", "12:11", (P['tohopeka'][0] + (60 if id == "russell" else 0), P['tohopeka'][1] + 20), h=20, moving="charge", state="firing")
fire("town", "12:07", "12:14", after="retreat")
mv("town", "12:14", "12:26", (-300, -380), (-150, -120), h=200, moving="retreat", state="firing", strength=80)
mv("cherokee_x", "12:17", "12:27", (-358, -361), (-220, -190), h=40, moving="line", state="firing", strength=185)
mv("russell", "12:17", "12:27", (-300, -400), (-150, -260), h=30, moving="line", state="firing")
mv("hillabee", "12:12", "12:14", (-60, -60), h=220, state="firing")
# Coffee posts a third of his men round the bend once the Indians have crossed: Brown on the west bluff, part of
# Dyer's on the east bank
walk("brown", "12:15", (-900, -800), P['post_bluff'], kmh=6, h=80)
walk("dyer_bank", "12:15", (100, -900), (400, -600), P['post_east'], kmh=6, h=270)

# ---- 12:30: the storm. Eight minutes muzzle to muzzle at the port-holes, then over the works ----
W_SLOT = dict(allison=0.14, bunch=0.33, advance=0.46, us39=0.66, mcmurry=0.9, gordon=0.9)
def gap(id): return 30 if id == "gordon" else 0
for id, f in W_SLOT.items(): mv(id, "12:30:30", "12:33:30", WALL(f, 14 + gap(id)), h=FACE, moving="charge", state="firing")
lose("us39", "12:38", 40); lose("allison", "12:38", 6); lose("bunch", "12:38", 6); lose("mcmurry", "12:38", 5)
# Over the wall, and hand to hand with the Red Sticks behind it until they break
for id, f in W_SLOT.items(): mv(id, "12:41:30", "12:43", WALL(f, -8 + gap(id)), h=FACE, moving="charge", state="firing")
mv("cheatham", "12:36", "12:50", WALL(0.5, 60), h=FACE)
mv("copeland", "12:40", "12:58", WALL(0.75, 40), h=FACE)
# The Red Sticks leave the wall and go down the peninsula into the brush and timber, and to the banks
RS_BACK = dict(oakchaya=(-150, -20), newyaucau=(-220, -110), oakfuskee=(-110, -160), eufaula=(10, -150), fishponds=(70, -80), hillabee=(-150, -200), town=(-260, -300))
for id, p in RS_BACK.items(): mv(id, "12:46", "12:49", p, h=FACE, moving="retreat", state="rout", strength=round(strength(id) * 0.85))
for id, f in W_SLOT.items(): mv(id, "12:47", "12:55", WALL(f, -100 + gap(id)), h=FACE, moving="charge", state="line", **({"strength": strength("us39") - 32} if id == "us39" else {}))
fire("cherokee_x", "12:40", "13:04"); fire("russell", "12:40", "13:04")

# ---- 13:00 to 15:30: down the peninsula to the banks. Not one would ask for quarter; those who swam were shot from
# the island and both shores ----
RS_BANK = dict(oakchaya=(-200, 30), newyaucau=P['last_stand'], oakfuskee=(-600, -450), eufaula=(80, -250), fishponds=(170, -30), hillabee=(-300, -650), town=(-350, -690))
for id, p in RS_BANK.items():
    mv(id, "12:53", "14:03", p, h=heading(RS_BACK[id], p), moving="rout", state="line", strength=round(BASE[id][6] * 0.5))
    down_to(id, "15:30", 0.66 if id == "newyaucau" else 0.33)
mv("us39", "12:58", "14:00", (-150, -180), moving="line", h=215); mv("us39", "14:00", "15:00", (-358, -361), moving="line", h=230)
mv("bunch", "12:58", "14:00", (-60, -140), moving="line", h=215); mv("bunch", "14:00", "15:00", (-250, -480), moving="line", h=220, strength=strength("bunch") - 9)
mv("advance", "13:02", "14:00", (-40, -240), moving="line", h=210); mv("advance", "14:00", "15:00", (-200, -560), moving="line", h=215)
mv("allison", "12:58", "14:00", (-180, 20), moving="line", h=230); mv("allison", "14:00", "15:00", (-330, -60), moving="line", h=230, strength=strength("allison") - 9)
mv("mcmurry", "12:58", "14:00", (90, -120), moving="line", h=200); mv("mcmurry", "14:00", "15:00", (20, -300), moving="line", h=200, strength=strength("mcmurry") - 7)
mv("gordon", "12:58", "13:50", (130, -20), moving="line", h=190); mv("gordon", "14:00", "15:00", (-50, -420), moving="line", h=210)
mv("copeland", "13:05", "14:15", (40, -200), moving="line", h=210); mv("copeland", "14:15", "15:30", (-150, -550), moving="line", h=220, strength=strength("copeland") - 8)
mv("cherokee_x", "13:04", "14:00", (-300, -330), moving="line", h=200); mv("cherokee_x", "14:00", "15:30", (-420, -560), moving="line", h=210, strength=BASE["cherokee_x"][6] - 54)
mv("russell", "13:04", "14:00", (-180, -420), moving="line", h=200); mv("russell", "14:00", "15:30", (-250, -620), moving="line", h=200)
for id in ("cherokee", "creeks", "brown", "dyer_bank"): fire(id, "12:50", "15:30")
# Bean's men and Hammond's rangers fire on those who take to the water
fire("bean", "14:12", "15:30"); fire("hammond", "14:16", "15:30")
lose("creeks", "15:30", 16)

# ---- 15:30 to 18:15: the last stand under the bluff. The flag is fired on; a gun is brought up to little effect;
# torches are thrown down the steeps and the brush burns. The firing goes on until darkness [CLR p.24; J-BLO]: the last
# party and the two units at the bluff fire until 18:15, and all is quiet by 18:45 ----
at("newyaucau", "15:35", state="firing")
mv("allison", "15:30", "15:40", (-360, -70), h=225, state="firing")
mv("us39", "15:30", "15:45", (-420, -320), h=355, state="firing")
walk("guns", "15:58", (-120, 120), (-260, -40), kmh=2.5, h=230, state="line"); fire("guns", "16:10", "16:35")
down_to("newyaucau", "16:45", 0.4); down_to("newyaucau", "18:00", 0.13)
for id in ("newyaucau", "allison", "us39"): at(id, "18:24", state="line")
down_to("newyaucau", "18:30", 0)
for id in RS_BANK:
    if id != "newyaucau": down_to(id, "18:30", 0)
for id in RS_BANK: at(id, "18:35", state="hidden")

# ---- 18:20 to 19:00: Coffee is called in, rides round by Newyaucau, crosses above the bend and joins the army ----
RIDE = [(450, -500), (450, -100), (480, 150), (750, 450), (860, 560)]
JOIN = dict(dyer=(400, 700), dyer_bank=(330, 640), brown=(470, 770), hammond=(290, 580))
walk("brown", "18:20", (-900, -800), (-420, -1080), (100, -900), *RIDE, kmh=8)
walk("dyer", "18:30", (100, -900), *RIDE, kmh=6)
walk("dyer_bank", "18:36", (450, -200), *RIDE[2:], kmh=5)
walk("hammond", "18:38", *RIDE[2:], kmh=3)
for id, p in JOIN.items():
    arr = walk(id, plus(KEYS[id][-1]["t"], 1), P['coffee_cross'], kmh=4, state="column")
    walk(id, plus(arr, 1), p, kmh=4, h=200)

# The Cherokee set fire to some of the town's buildings; at dusk torches are thrown down the steeps onto the last party
features += [dict(type="smoke", at=list(P['tohopeka']), rate=6, spread=150, **{"from": "12:08:30", "until": "15:00"}),
             dict(type="smoke", at=list(P['last_stand']), rate=4, spread=80, **{"from": "18:17", "until": "18:50"})]

# ---- assemble ----
assert set(KEYS) == set(BASE), set(KEYS) ^ set(BASE)
TOP = {"infantry": 6, "light_infantry": 6, "militia": 6, "riflemen": 6, "artillery": 6, "cavalry": 15}  # km/h, the fastest any leg may go
units = []
for id, side, short, name, commander, type, men, extra in OOB:
    ks, state, prev = KEYS[id], "line", None
    for k in ks:
        state = k.get("state", state)
        assert state == "hidden" or on_land((k["x"], k["y"])), (id, k["t"], (k["x"], k["y"]), z(k["x"], k["y"]), "off the map or in the river")
        if prev:
            a, was = prev; dt = sec(k["t"]) - sec(a["t"]); moved = (a["x"], a["y"]) != (k["x"], k["y"])
            assert dt > 0, (id, a["t"], k["t"], "keys out of order")
            if was != "hidden" and state != "hidden":
                assert not (moved and dt > 3 * 3600), (id, a["t"], k["t"], "a march leg over three hours")
                kmh = math.dist((a["x"], a["y"]), (k["x"], k["y"])) / dt * 3.6
                assert kmh <= TOP[type], (id, a["t"], k["t"], f"{kmh:.1f} km/h")
        prev = (k, state)
    units.append(dict(id=id, side=side, name=name, short=short, commander=commander, type=type, strength=men, keys=ks, **extra))

# Chapters: (time, title, text, camera centre, metres across, playback speed, clock time the sources record or None).
# The recorded clocks are Jackson's "about 10 o'clock" and "half past ten", and Coffee's "seven Oclock P.M."; 12:30
# for the storm and 3:30 for the end of the heavy fighting are the park's. The rest are the note's placements.
CHAPTERS = [
    (START, "The bend of the Tallapoosa", "In a bend of the Tallapoosa River the Red Sticks have built Tohopeka, a new town of refugees and warriors from six towns: Newyaucau, Oakfuskee, Oakchaya, Eufaula, Fish Ponds and Hillabee. Across the neck they have raised a breastwork of logs, from five to eight feet high and nearly 400 yards long, with a double row of port-holes, so laid that no army could come at it without a double and cross fire. About 1,000 warriors under Menawa of Oakfuskee stand behind it, only perhaps a third of them with a musket or rifle, and some 350 women and children are in the town. Jackson camped six miles off last night. At half past six Coffee marched with 700 mounted men and about 600 Cherokee and Lower Creek allies, to cross the river at a ford about three miles below. The question is whether Jackson can carry the wall, and what becomes of the people in the bend once the river behind them is closed. No source gives a place or a number for any one town's warriors: the Red Stick units here carry town names only so that they can be drawn.", [-150, -150], 2900, 120, None),
    ("10:15", "Jackson at the neck", "Jackson left Fort Williams on the 24th and cut fifty-two and a half miles of road over the ridges. He reaches the bend about ten with about 2,000 men: the 39th US Infantry and the East and West Tennessee militia, and two guns, a six- and a three-pounder. With the infantry he goes on slowly and in order along the point of land, and forms his first line about 400 yards from the wall. South-west of the bend Coffee's column has crossed the river and turned up it, bearing away from its cliffs. Within half a mile of the village the Red Sticks raise a yell, and Coffee draws up his men in line of battle in an open, hilly wood.", [80, 440], 900, 30, "about 10 o'clock"),
    ("10:30", "The guns open", "At half past ten Jackson plants his artillery on a small rise, by his three reports 80 to 200 yards from the wall, and opens a brisk fire on its centre. Captain Bradford of the infantry, his chief engineer, directs the guns of Captain Parrish's company. The musketry and rifles join in, with occasional intermissions, for about two hours. The balls pass through the logs without shaking the wall, and kill a few of the defenders. Eleven of Parrish's men are wounded. Coffee is within a quarter of a mile of the river when the cannon begin. He halts his line to face the Oakfuskee villages, eight miles down the river, and sends the Indians forward to take the bank in secret.", [20, 250], 1100, 30, "half past 10"),
    ("11:00", "The bend is closed", "Coffee closes the bend from outside. The Cherokee regiment, about 500 under Colonel Gideon Morgan and its chief, Colonel Richard Brown, and 100 Lower Creeks under Major William McIntosh line the south bank round the toe. Captain Hammond's rangers take post on the far bank opposite the upper end of the wall. Lieutenant Bean takes forty men to the island below, to keep the Red Sticks from taking refuge there. In the bend Jackson's line closes from 400 to about 300 yards, and the guns keep firing. The river behind the town is now shut.", [-150, -450], 2400, 60, None),
    ("12:00", "The Cherokee cross", "The cannon fire grows general and heavy, and it stirs the Indians on the bank. Three Cherokee, led by Tuq-qua, The Whale, swim over first for the canoes that lie on the far shore in considerable numbers, and bring them back. More Cherokee and part of Russell's spies embark and land in the bend; Morgan and Captain Kerr are among the first over. They go into the village and drive the Red Sticks up from the river toward the wall, set fire to some of the buildings, and open a spirited fire on the back of the breastwork. They are too few to carry it. Coffee posts about a third of his mounted men round the bend in their place. The park puts the crossing at noon; no report gives the clock.", [-380, -520], 1000, 20, None),
    ("12:30", "The storm", "Jackson decides to take the works by storm. His men have waited impatiently for the order and hail it with cheers; a drum roll sends them forward. The 39th, led by Colonel Williams and Major Montgomery, goes at the centre with the advance guard. Bunch's companies are on the right, and Gordon's spies and McMurry's company on the left. For a few minutes they fight muzzle to muzzle through the port-holes, and many of the Red Sticks' balls are welded to the bayonets. Montgomery leaps onto the wall, calls on his men to follow, and falls dead with a bullet in his head. Third Lieutenant Sam Houston takes a barbed arrow in the thigh. Then the troops are over. The park gives the time; no report does, and Carroll's map notes would put it about an hour later.", [40, 170], 700, 12, "about 12:30"),
    ("12:45", "Over the wall","The Red Sticks leave the wall. Some hide in the brush and timber that lie thick over the peninsula; others leap down the banks and hide along the cliffs. The heaviest fighting moves to the high ground in the middle of the peninsula as the Cherokee come up from the burning town. Not one, Lossing writes, asks for quarter. The 39th has lost 17 killed and 55 wounded by Jackson's return, among them Lieutenants Moulton and Somerville killed.", [-150, -150], 1300, 30, None),
    ("14:00", "The river", "The Red Sticks try to cross the river at every point of the bend, and, Coffee writes, not one escapes. Those who swim for the island are sunk by Bean's men before they reach its bank. Hammond's rangers on the far shore kill a large share of those later found dead under the bank; Quartermaster Haskell fires at least fifty rounds with them. Coffee puts the Red Sticks buried under the water at 250 to 300.", [-200, -250], 2000, 60, None),
    ("15:30", "Under the bluff", "The heaviest fighting ends about half past three, by the park's account, but the firing goes on until dark. A good number have taken refuge under the river bluffs. Jackson sends the interpreter forward with a flag; he is fired on and badly wounded in the breast. A cannon is brought up, to little effect. Jackson calls for volunteers, and Houston is the first to step out; he takes two bullets in the shoulder. The record does not fix the place: this replay puts it under the west bluff, within 300 m.", [-360, -150], 900, 120, "around 3:30"),
    ("18:15", "Darkness", "Lighted torches are thrown down the steeps and the brush catches. The battle, Jackson writes, went on with severity for about five hours, until the darkness of the night suspended it; 'it was dark before we finished killing them,' he tells his wife. The sun sets at 6:16. Menawa, wounded seven times, lies among the dead and gets away by canoe after dark.", [-330, -150], 1200, 60, "sunset, about 6:15"),
    ("19:00", "The count", "Coffee joins the main army at seven, having marched round by Newyaucau and crossed above the bend. Officers count 557 Red Sticks dead on the peninsula, and Coffee puts 250 to 300 more in the river. Jackson thinks not more than twenty escaped; the park says about 200 of the thousand lived. About 350 women and children are taken. Jackson's loss is 26 white men killed and 107 wounded, 18 Cherokee killed and 36 wounded, and 5 friendly Creeks killed and 11 wounded. 'I lament that two or three women and children were killed by accident,' he writes; later writers say more were. On 9 August the Treaty of Fort Jackson ends the Creek War, and the Creeks cede over 20 million acres.", [150, 250], 2000, 30, "7 PM"),
]
# Each chapter as the narrator speaks it (docs/specs/narration.md, Period scripts): the same facts in the prose of an
# officer's letter or dispatch of 1814, numbers written as they are said.
# Chapters whose line waits for the line before to end, so it is not cut off (docs/specs/narration.md, The line and
# its chapter). Their title and caption wait with it; the map does not.
JOINED = set()
# Chapters whose script is cut to fit its time on screen: it may leave facts out, and never adds one.
BRIEF = {"Jackson at the neck"}

NARRATION = {
    "The bend of the Tallapoosa": "In a bend of the Tallapoosa the Red Sticks had built Tohopeka, a town of refugees and warriors from six towns; and across the neck they had raised a breastwork of logs, five to eight feet high and nearly four hundred yards long, with a double row of port-holes. About a thousand warriors under Menawa stood behind it, perhaps a third of them with a musket or rifle. The wall faced the land; behind the town lay only the river.",
    "Jackson at the neck": "About ten o'clock Jackson came up to the neck with about two thousand men, and formed his line about four hundred yards from the wall. Coffee, with seven hundred mounted men and about six hundred Cherokee and Lower Creek allies, had crossed the river at a ford below.",
    "The guns open": "At half past ten Jackson's two guns opened upon the centre of the wall from a small rise, and the muskets and rifles joined in. The fire went on for about two hours; but the balls passed through the logs without shaking the wall, and killed only a few of its defenders.",
    "The bend is closed": "Coffee, meanwhile, closed the bend from without. The Cherokee, under Colonel Gideon Morgan and Colonel Richard Brown, and the Lower Creeks under Major William McIntosh, lined the south bank round the toe; Captain Hammond's rangers took the far bank, opposite the upper end of the wall; and Lieutenant Bean took forty men to the island below. The river behind the town was shut. There was now no way out of the bend but through Jackson's army.",
    "The Cherokee cross": "The cannon fire stirred the Indians upon the bank. Three Cherokee, led by Tuq-qua, The Whale, swam the river for the canoes that lay upon the far shore, and brought them back. More Cherokee and part of Russell's spies crossed in them, Morgan among the first over. They went into the village, set fire to some of the buildings, and opened a spirited fire upon the back of the breastwork. They were too few to carry it; but the men at the wall now had fighting behind them as well as before.",
    "The storm": "Jackson resolved to take the works by storm, and a drum roll sent his men forward. The Thirty-ninth, under Colonel Williams and Major Montgomery, went at the centre. For a few minutes they fought muzzle to muzzle through the port-holes, and many of the Red Sticks' balls were welded to the bayonets. Montgomery leapt upon the wall, called on his men to follow, and fell dead with a bullet in his head. Third Lieutenant Sam Houston took a barbed arrow in the thigh. Then the troops were over.",
    "Over the wall": "The Red Sticks left the wall. Some hid in the brush and timber that lay thick over the peninsula; others leapt down the banks and hid along the cliffs. The heaviest fighting moved to the high ground in the middle of the bend, as the Cherokee came up from the burning town. Not one, Lossing writes, asked for quarter.",
    "The river": "Those who made for the river found it closed. They tried to cross at every point of the bend; and not one, Coffee writes, escaped. Those who swam for the island were sunk by Bean's men before they reached its bank, and Hammond's rangers fired upon the rest from the far shore. Coffee put the dead in the water at two hundred and fifty to three hundred.",
    "Under the bluff": "By half past three the heaviest fighting was over; but a good number had taken refuge under the river bluffs, and the firing went on. Jackson sent the interpreter forward with a flag, and he was fired upon and badly wounded. A cannon was brought up, to little effect. Jackson called for volunteers; Houston was the first to step out, and took two bullets in the shoulder.",
    "Darkness": "Lighted torches were thrown down the steeps, and the brush took fire. The battle went on, Jackson wrote, for about five hours, until the darkness of the night suspended it. \"It was dark,\" he told his wife, \"before we finished killing them.\" Menawa, wounded seven times, lay among the dead; and after dark he got away by canoe.",
    "The count": "Officers counted five hundred and fifty-seven Red Sticks dead upon the peninsula, and Coffee put two hundred and fifty to three hundred more in the river. About three hundred and fifty women and children were taken. Upon the ninth of August the Treaty of Fort Jackson ended the Creek War; and the Creeks ceded over twenty million acres.",
}
assert set(NARRATION) == {c[1] for c in CHAPTERS}, "every chapter has a narration script, and no script lacks a chapter"
# Cues (ADR-0038): words of a chapter's line tied to the moment of the action they name, a sound, or both, in the order
# they are spoken. `at` is the words, and the cue's moment is the first of them. `t` is the time of the action, a key of
# `unit` above: while the line is read, the clock follows the voice to it. `sound` says what is heard, and `take` is the
# library take that stands in for it until Dave auditions it.
# Moved to the narrator's order, all reconstructed (see sources): the line's and the Red Sticks' first fire (10:33,
# 10:34); the Indians on the bank (11:10), Hammond (11:15) and Bean (11:20); the crossing (12:04 to 12:11), Hillabee
# turning (12:14) and the town's smoke; the storm's start (12:30:30), going over (12:41:30) and the flight from the wall
# (12:46), with "Over the wall" from 13:00 to 12:45; the bank fire of Bean and Hammond (14:12, 14:16); the last party's
# fire (15:35) and the gun's walk (15:58); the torches (18:17) and the end of the firing (18:24). The guns open at
# 10:30:30, inside Jackson's "half past ten".
def cue(at_, t=None, unit=None, state=None, sound=None, take=None):
    c = dict(at=at_, t=t, unit=unit, state=state, sound=sound, take=take)
    return {k: v for k, v in c.items() if v is not None}
CUES = {
    "Jackson at the neck": [cue("formed his line", "10:21:03", "mcmurry", "line")],
    "The guns open": [cue("guns opened", "10:30:30", "guns", "firing", sound="two field guns opening on the wall", take="flintlock/gun-4.m4a"),
                      cue("the muskets and rifles joined in", "10:33", "us39", "firing", sound="muskets and rifles joining the guns", take="flintlock/volley-4.m4a")],
    "The bend is closed": [cue("lined the south bank", "11:10", "cherokee", "line"), cue("Hammond's rangers took", "11:15", "hammond", "line"),
                           cue("Lieutenant Bean took", "11:20", "bean", "line")],
    "The Cherokee cross": [cue("The cannon fire stirred", sound="the guns firing on the wall", take="flintlock/gun-6.m4a"),
                           cue("crossed in them", "12:04", "cherokee_x", "column"), cue("went into the village", "12:07:15", "cherokee_x", "charge"),
                           cue("set fire to some", "12:08:30", "cherokee_x", "charge"),
                           cue("opened a spirited fire", "12:11", "cherokee_x", "firing", sound="rifles and muskets at the back of the wall", take="flintlock/volley-6.m4a"),
                           cue("had fighting behind them", "12:14", "hillabee", "firing")],
    "The storm": [cue("drum roll sent his men forward", "12:30:30", "us39", "charge", sound="a drum roll"),
                  cue("went at the centre", "12:32", "us39", "charge"),
                  cue("fought muzzle to muzzle", "12:33:30", "us39", "firing", sound="musketry muzzle to muzzle at the port-holes", take="flintlock/volley-5.m4a"),
                  cue("Then the troops were over", "12:41:30", "us39", "charge")],
    "Over the wall": [cue("left the wall", "12:46", "oakfuskee", "retreat"), cue("hid in the brush", "12:49", "oakfuskee", "rout"),
                      cue("others leapt down the banks", "12:53", "oakfuskee", "rout"), cue("The heaviest fighting moved", "12:58", "us39", "line"),
                      cue("Cherokee came up", "13:04", "cherokee_x", "line")],
    "The river": [cue("tried to cross", "14:03", "hillabee", "line"),
                  cue("sunk by Bean's men", "14:12", "bean", "firing", sound="rifle shots at men in the water", take="flintlock/scatter-2.m4a"),
                  cue("Hammond's rangers fired", "14:16", "hammond", "firing", sound="the rangers' rifles from the far shore", take="flintlock/volley-7.m4a")],
    "Under the bluff": [cue("a good number had taken refuge", "15:35", "newyaucau", "firing"),
                        cue("the firing went on", "15:45", "us39", "firing", sound="scattered musketry at the bluff", take="flintlock/scatter-3.m4a"),
                        cue("he was fired upon", sound="a shot at the flag", take="flintlock/scatter-1.m4a"),
                        cue("A cannon was brought up", "16:10", "guns", "firing", sound="a field gun", take="flintlock/gun-5.m4a")],
    "Darkness": [cue("the brush took fire", "18:17", "newyaucau", "firing"), cue("suspended it", "18:24", "us39", "line")],
}
assert set(CUES) <= set(NARRATION), set(CUES) - set(NARRATION)
events = [dict(t=t, title=a, text=b, narration=NARRATION[a], **({"joined": True} if a in JOINED else {}), **({"brief": True} if a in BRIEF else {}),
               at=at_, view=v, speed=s, **({"when": w} if w else {}), **({"cues": CUES[a]} if a in CUES else {})) for t, a, b, at_, v, s, w in CHAPTERS]
for e in events:  # without `when` the card speaks the nearest hour, so it must be near the frame's clock
    hh = [n % 12 or 12 for n in (sec(e["t"]) // 3600, sec(e["t"]) // 3600 + 1)]
    num = re.search(r"\d+", e.get("when", ""))
    assert not num or int(num[0]) in hh, (e["t"], e["when"], "the card's hour is not the frame's")
    assert "when" in e or abs(sec(e["t"]) - math.floor(sec(e["t"]) / 3600 + 0.5) * 3600) <= 15 * 60, (e["t"], e["title"], "give it a when")

battle = dict(
    id="horseshoe-bend", name="Battle of Horseshoe Bend", date="1814-03-27", dateText="27 March 1814",
    place="Tohopeka, in the Horseshoe Bend of the Tallapoosa River, Alabama",
    origin=dict(lat=LAT0, lon=LON0), extent=3000, start=START, end=END, sunrise="05:55", sunset="18:16", speed=30, lapse=1800, menPerDot=5,
    water=WATER, terrainExaggeration=2, contourInterval=2, smoke=1, trees=dict(density=0.003, clear=CLEAR),
    wind=dict(x=0.4, y=0.3), view=dict(x=-150, y=-150, width=3000),
    sides=dict(american=dict(name="Jackson's army, with Cherokee and Lower Creek allies", color="#27497f", light="#6f8fc4", dark="#12254a"),
               redstick=dict(name="Red Sticks (Menawa)", color="#a2421c", light="#d0805c", dark="#52200c")),
    features=features, units=units, events=events,
    outcome={"result": "Jackson's victory: Tohopeka taken and the Red Sticks destroyed; the Creek War ended at the Treaty of Fort Jackson", "losses": [
        ["american", "49 killed and 154 wounded by Jackson's return: 26 white men killed and 107 wounded, 18 Cherokee killed and 36 wounded, 5 friendly Creeks killed and 11 wounded. The 39th Infantry lost 17 killed and 55 wounded, the artillery company 11 wounded. Later counts differ: Eaton has 55 and 146."],
        ["redstick", "557 left dead on the peninsula, counted by officers, and 250 to 300 in the river by Coffee's estimate. Jackson put the whole at not less than 800, Coffee at 850 to 900. Jackson thought not more than twenty escaped; the park says about 200 of the 1,000 lived. About 350 women and children were taken prisoner, with three warriors."]],
        "note": "The record gives only totals: 2,000 with Jackson, 700 mounted men and 600 allies with Coffee, 1,000 Red Sticks. The strengths by regiment and by town are this replay's split of them."},
    sources=[
        "Andrew Jackson to Thomas Pinckney, 28 March 1814; to Governor Willie Blount, 31 March 1814; and to Rachel Jackson, 1 April 1814; and John Coffee to Jackson, 1 April 1814, as transcribed by <a href='https://www.nps.gov/hobe/learn/historyculture/index.htm' target='_blank'>Horseshoe Bend National Military Park</a> from <i>The Papers of Andrew Jackson</i>, vol. III, and Bassett, <i>Correspondence of Andrew Jackson</i>, vol. I: the times, the strengths, the guns, the storm, the river and the returns. Coffee to Mary Coffee, 1 April 1814, in the Tennessee State Library and Archives exhibit <i>The Creek War</i>.",
        "Beth Wheeler Byrd, <a href='https://npshistory.com/publications/hobe/clr.pdf' target='_blank'><i>Horseshoe Bend National Military Park Cultural Landscape Report</i></a> (NPS, 2013): the breastwork, Gun Hill, the island, the town, the 1814 battle maps of Cheatham, Carroll and the \"Jackson\" sketch, and the park's times of 12:30 and 3:30. Keith S. Hébert and Kathryn H. Braund, <i>Administrative History: Horseshoe Bend National Military Park</i> (NPS, 2019). NPS, <i>Horseshoe Bend National Military Park</i> visitor folder (1971), with a longer Jackson report to Pinckney.",
        "NPS Harpers Ferry Center, the Horseshoe Bend park map: the barricade, the guns and both armies' lines, fitted to OpenStreetMap to about 40 m.",
        "Ove Jensen, <a href='https://encyclopediaofalabama.org/article/battle-of-horseshoe-bend/' target='_blank'>Battle of Horseshoe Bend</a>, <i>Encyclopedia of Alabama</i> (2007, updated 2025). Tennessee State Library and Archives, <i>Regimental Histories of Tennessee Units During the War of 1812</i>. NPS, <i>Muster Rolls from the Battle of Horseshoe Bend</i>. Ethan Moore, <i>Spring 1814: The Battle of Horseshoe Bend</i> (NPS). NPS Teaching with Historic Places, <i>The Battle of Horseshoe Bend: Collision of Cultures</i>.",
        "John Reid and John Henry Eaton, <a href='https://archive.org/details/lifeofandrewjack00eatorich' target='_blank'><i>The Life of Andrew Jackson</i></a> (1824): the brush and the cliffs, the flag, the torches. Reid was Jackson's aide. Benson J. Lossing, <i>The Pictorial Field-Book of the War of 1812</i> (1868): Montgomery, Houston, the last stand. Wikipedia and the American Battlefield Trust for cross-checks.",
        "Heitman, <i>Historical Register and Dictionary of the U.S. Army</i>, I, 545, and the <a href='https://www.tshaonline.org/handbook/entries/houston-sam' target='_blank'>Handbook of Texas</a>: Houston a third lieutenant from 31 December 1813.",
        "Terrain: " + T["source"] + " at 10 m; the river runs where it ran in 1814. Places from OpenStreetMap contributors (ODbL): the park's tour road and its stops. Sunrise and sunset from the NOAA solar formulae for the bend, local mean time.",
        "What is reconstructed: the regiments' and the towns' strengths are a split of the recorded totals; no source places any one town's warriors. The 39th's 430 is from Williams's report that a sixth of his men were hit. The wall's line is from the park's map, its zigzag and its bow toward the village from the 1814 sketches. The guns stand on Gun Hill's south brow, 125 yards from the mapped wall; Jackson gave 80, 150 to 200, and 80 to 300 yards. The Cherokee crossing is placed from Carroll's sketch and the park's tour stop, within 150 m; Coffee's posts on the bank, his line and his ride back at dusk are inferred from one sentence each. The last stand is placed under the west bluff, within 300 m. The storm is at the park's 12:30; Carroll's notes would put it nearer 1:40. Coffee's own two killed and ten wounded are not drawn apart from Jackson's return.",
    ],
)
json.dump(battle, open(HERE + "battle.json", "w"), indent=1)
print(len(units), "units,", len(events), "events,", len(features), "features,", sum(u["strength"] for u in units if u["side"] == "american"), "American and allied,", sum(u["strength"] for u in units if u["side"] == "redstick"), "Red Sticks")
# Which units each chapter's frame holds at its moment, so a caption never names a unit the camera leaves out.
def pos(u, t):
    st, k0 = "line", None
    for k in u["keys"]:
        if sec(k["t"]) > sec(t): break
        st = k.get("state", st); k0 = k
    if not k0 or st == "hidden": return None
    return (k0["x"], k0["y"])
for e in events:
    r = e["view"] / 2
    print(e["t"], e["title"] + ":", " ".join(u["id"] for u in units if (p := pos(u, e["t"])) and abs(p[0] - e["at"][0]) <= r and abs(p[1] - e["at"][1]) <= r))
