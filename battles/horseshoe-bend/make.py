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
    dict(name="where Montgomery fell, about here", at=[P['montgomery'][0] + 20, P['montgomery'][1] - 45]),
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
LOOSE = dict(loose=True)
OOB = [
    # Jackson's army at the neck, about 2,000
    ("us39", "american", "39th Infantry", "39th US Infantry, which led the storm", "Col. John Williams; Maj. Lemuel P. Montgomery (killed)", "infantry", 430, {}),
    ("advance", "american", "advance guard", "The advance guard, in front of the regulars", "Adjutant Sitler", "light_infantry", 100, LOOSE),
    ("gordon", "american", "Gordon's spies", "Capt. Gordon's company of spies, on the left of the line", "Capt. Gordon", "riflemen", 50, LOOSE),
    ("bunch", "american", "Bunch", "A few companies of the 2nd East Tennessee Militia, Doherty's brigade, on the right", "Col. Samuel Bunch", "militia", 200, {}),
    ("allison", "american", "Allison", "1st East Tennessee Militia, Doherty's brigade, on the right", "Col. Ewen Allison", "militia", 350, {}),
    ("mcmurry", "american", "McMurry", "Part of the 1st West Tennessee Militia, Johnston's brigade, on the left", "Capt. James McMurry (Col. Richard C. Napier's regiment)", "militia", 200, {}),
    ("copeland", "american", "Copeland", "3rd Tennessee Militia, Johnston's brigade, in reserve", "Col. Stephen Copeland", "militia", 350, {}),
    ("cheatham", "american", "Cheatham", "2nd Tennessee Militia, in reserve", "Col. Archer Cheatham", "militia", 300, {}),
    ("guns", "american", "Parrish's guns", "The artillery company: one 6-pounder and one 3-pounder", "Capt. Joel Parrish; Capt. Bradford, chief engineer", "artillery", 40, dict(guns=2)),
    ("rear", "american", "rear guard", "The rear guard, with the wagons, pack horses and wounded", "", "militia", 80, {}),
    # Coffee's detachment outside the bend, about 1,300
    ("dyer", "american", "Dyer", "Tennessee Volunteer Mounted Gunmen, Coffee's brigade, in the line of battle", "Col. Robert Dyer; Brig. Gen. John Coffee", "cavalry", 270, {}),
    ("dyer_bank", "american", "Dyer (the bank)", "A third of Coffee's mounted gunmen, posted round the bend at noon", "Brig. Gen. John Coffee", "cavalry", 130, {}),
    ("brown", "american", "Brown", "East Tennessee Volunteer Mounted Gunmen, placed under Coffee", "Col. John Brown", "cavalry", 200, {}),
    ("hammond", "american", "Hammond", "Hammond's rangers, on the bank opposite the upper end of the wall", "Capt. Eli Hammond", "riflemen", 50, LOOSE),
    ("russell", "american", "Russell's spies", "Russell's company of spies, part of whom crossed with the Cherokee", "Capt. William Russell", "riflemen", 50, LOOSE),
    ("bean", "american", "Bean", "Lt. Bean's forty men, sent to the island", "Lt. Jesse Bean", "riflemen", 40, LOOSE),
    ("cherokee_x", "american", "Cherokee (crossing)", "The Cherokee who swam for the canoes and crossed into the bend", "Col. Gideon Morgan; Maj. John Walker", "riflemen", 200, LOOSE),
    ("cherokee", "american", "Cherokee", "The Cherokee regiment on the south bank", "Col. Richard Brown", "riflemen", 300, LOOSE),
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
def at(id, t, **kw): keys(id, [K(t, last(id), **kw)])
def stand(id, t, p, h, state="line", **kw): keys(id, [K(t, p, h=h, state=state, **kw)])

# Where each unit stands at nine: the Red Sticks behind the wall and at the town; Jackson's and Coffee's columns are
# still on the march, off the map.
RS_WALL = dict(oakchaya=0.12, newyaucau=0.32, oakfuskee=0.5, eufaula=0.68, fishponds=0.88)
for id, f in RS_WALL.items(): stand(id, START, WALL(f, -14), WALL_H)
stand("hillabee", START, (-20, -20), WALL_H)
stand("town", START, P['tohopeka'], 20)
for id in BASE:
    if id not in KEYS: stand(id, START, P['j_edge'] if BASE[id][1] == "american" and list(BASE).index(id) < 10 else P['c_edge'], 135, state="hidden")

# ---- assemble ----
assert set(KEYS) == set(BASE), set(KEYS) ^ set(BASE)
TOP = {"infantry": 6, "light_infantry": 6, "militia": 6, "riflemen": 6, "artillery": 6, "cavalry": 15}  # km/h, the fastest any leg may go
units = []
for id, side, short, name, commander, type, strength, extra in OOB:
    ks = KEYS[id]
    for a, b in zip(ks, ks[1:]):
        assert sec(b["t"]) > sec(a["t"]), (id, a["t"], b["t"])
        moved = (a["x"], a["y"]) != (b["x"], b["y"])
        assert not (moved and a.get("state", carried(id, "state")) != "hidden" and sec(b["t"]) - sec(a["t"]) > 3 * 3600), (id, a["t"], b["t"], "a march leg over three hours")
    vis = [k for k in ks]
    state = "line"
    for i, k in enumerate(ks):
        state = k.get("state", state)
        assert state == "hidden" or on_land((k["x"], k["y"])), (id, k["t"], (k["x"], k["y"]), z(k["x"], k["y"]), "off the map or in the river")
        if i and state != "hidden" and ks[i - 1].get("state", "") != "hidden":
            a = ks[i - 1]; kmh = math.dist((a["x"], a["y"]), (k["x"], k["y"])) / (sec(k["t"]) - sec(a["t"])) * 3.6
            assert kmh <= TOP[type], (id, a["t"], k["t"], f"{kmh:.1f} km/h")
    units.append(dict(id=id, side=side, name=name, short=short, commander=commander, type=type, strength=strength, keys=ks, **extra))

CHAPTERS = [
    (START, "The bend of the Tallapoosa", "Tohopeka, in a bend of the Tallapoosa.", [0, -100], 2600, 300, None),
]
events = [dict(t=t, title=a, text=b, at=at_, view=v, speed=s, **({"when": w} if w else {})) for t, a, b, at_, v, s, w in CHAPTERS]

battle = dict(
    id="horseshoe-bend", name="Battle of Horseshoe Bend", date="1814-03-27", dateText="27 March 1814",
    place="Tohopeka, in the Horseshoe Bend of the Tallapoosa River, Mississippi Territory (Alabama)",
    origin=dict(lat=LAT0, lon=LON0), extent=3000, start=START, end=END, sunrise="05:55", sunset="18:16", speed=30, lapse=1800, menPerDot=5,
    water=WATER, terrainExaggeration=2, contourInterval=2, smoke=1, trees=dict(density=0.003, clear=CLEAR),
    wind=dict(x=0.4, y=0.3), view=dict(x=0, y=-100, width=3000),
    sides=dict(american=dict(name="Jackson's army, with Cherokee and Lower Creek allies", color="#27497f", light="#6f8fc4", dark="#12254a"),
               redstick=dict(name="Red Sticks (Upper Creeks), Menawa", color="#a2421c", light="#d0805c", dark="#52200c")),
    features=features, units=units, events=events,
    sources=["Terrain: " + T["source"] + " at 10 m."],
)
json.dump(battle, open(HERE + "battle.json", "w"), indent=1)
print(len(units), "units,", len(events), "events,", len(features), "features,", sum(u["strength"] for u in units if u["side"] == "american"), "American and allied,", sum(u["strength"] for u in units if u["side"] == "redstick"), "Red Sticks")
