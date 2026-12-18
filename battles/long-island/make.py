# Run from the repo root with python3 battles/long-island/make.py.
# The anchors and order of battle follow #360. All other points are inferred offsets
# in metres, east and north of the origin. Brooklyn local mean time throughout.
import json
import math
import re

HERE = "battles/long-island/"
LAT, LON = 40.662, -73.960
EXTENT = 14000
T = json.load(open(HERE + "terrain.json"))
assert T["origin"] == dict(lat=LAT, lon=LON) and abs(T["cols"] * T["spacing"] - EXTENT) < 1
# The canal and filled piers cut across the old shore. Draw water by polygon alone.
# The page treats a zero as missing elevation.
if min(T["z"]) < 0.1:
    T["z"] = [max(0.1, v) for v in T["z"]]
    json.dump(T, open(HERE + "terrain.json", "w"), separators=(",", ":"))


def point(lat, lon):
    return round((lon - LON) * 111320 * math.cos(math.radians(LAT))), round((lat - LAT) * 111320)


def off(p, dx, dy):
    return p[0] + dx, p[1] + dy


# Marker sites stand for the places they commemorate. The inn and the church
# stand for the approach to the pass and for Flatlands respectively.
FLATLANDS = point(40.62412, -73.93613)
TURN = point(40.659, -73.900)
INN = point(40.68143, -73.90263)
BEDFORD = point(40.680, -73.954)
CLOVE = point(40.669, -73.950)
FLATBUSH = point(40.649, -73.958)
PASS = point(40.66610, -73.96685)
LOWER = point(40.638, -74.021)
LION = point(40.65472, -74.00298)
BRIDGE = point(40.662, -73.998)
HILL = point(40.65723, -73.98955)
HOUSE = point(40.67295, -73.98450)
MILLS = point(40.67832, -73.98960)
MARSH = point(40.670, -73.996)
FORT = point(40.69180, -73.97552)
FERRY = point(40.70322, -73.99495)

# Surrounding shore generalized from the DEM. Cut back the filled shore at
# Red Hook and the ferry. The island in the harbour is left out of the water.
HARBOUR = [
    (-7000, 5300), (-6300, 5100), (-6160, 5850), (-5900, 6470), (-6080, 7000),
    (-4300, 7000), (-4800, 6050), (-4950, 5480), (-4850, 4930), (-4470, 4540),
    (-4250, 4370), (-3860, 4710), (-3130, 5120), (-2460, 5340), (-1580, 5400),
    (-1300, 5940), (-1170, 6670), (-1040, 7000), (-130, 7000), (-400, 6270),
    (-620, 5750), (-790, 4980), (-1170, 4470), (-1580, 4350), (-1490, 4750),
    (-2010, 4930), (-2820, 4800), (-3170, 4380), (-3210, 4120), (-3450, 3620),
    (-3560, 3100), (-3960, 2720), (-3890, 2330), (-4270, 1990), (-4640, 1630),
    (-4190, 1390), (-3820, 970), (-3640, 810), (-3460, 730), (-3380, 500),
    (-3440, 350), (-3400, 210), (-3720, -30), (-4150, -310), (-4530, -760),
    (-4900, -960), (-5420, -1540), (-5940, -2030), (-6300, -2780), (-6500, -3550),
    (-6680, -4380), (-6450, -5160), (-6210, -5750), (-5710, -6300), (-4800, -6750),
    (-4010, -7000), (-7000, -7000),
]
ISLAND = [(-5520, 2610), (-5350, 3040), (-5020, 3390), (-4730, 3340),
          (-4430, 3090), (-4850, 2800), (-5380, 2550)]
# Join the ring at one vertex so the land remains clear of the water fill.
ISLAND.reverse()
HARBOUR = HARBOUR[:8] + ISLAND + [ISLAND[0]] + HARBOUR[7:]
SOUTH_BAY = [(7000, -2600), (6380, -1960), (6210, -1620), (6030, -2000),
             (6770, -3090), (6600, -3510), (6270, -3640), (5650, -3900), (5300, -4530),
             (4790, -5210), (4480, -5740), (4050, -5530), (3700, -6210),
             (2870, -6800), (2850, -7000), (7000, -7000)]
# A dry lane on either side of the Gowanus, and a neck of land at the mills.
CREEK = [(-3520, 580), (-3270, 670), (-3250, 800), (-3300, 950), (-3210, 1100),
         (-3080, 1180), (-3040, 1310), (-2860, 1380), (-2780, 1490), (-2620, 1560),
         (-2520, 1770), (-2450, 1760), (-2540, 1490), (-2710, 1400), (-2800, 1310),
         (-2960, 1240), (-2990, 1100), (-3120, 1040), (-3190, 940), (-3150, 780),
         (-3190, 590), (-3390, 450)]
POND1 = [(-2780, 1410), (-2490, 1370), (-2260, 1440), (-2300, 1570), (-2460, 1620), (-2580, 1550)]
POND2 = [(-2540, 1890), (-2310, 1870), (-2100, 1960), (-2230, 2110), (-2410, 2030)]
WATER = [HARBOUR, SOUTH_BAY, CREEK, POND1, POND2]


def inside(x, y, poly):
    c = False
    for i, (xa, ya) in enumerate(poly):
        xb, yb = poly[i - 1]
        if (ya > y) != (yb > y) and x < xa + (xb - xa) * (y - ya) / (yb - ya):
            c = not c
    return c


def land(p):
    return max(map(abs, p)) < EXTENT / 2 and not any(inside(*p, poly) for poly in WATER)


# The roads are also the guides for the marches. The Porte Road crosses the
# low ground at the mills. The road south to the little bridge stays east.
NIGHT = [FLATLANDS, (2610, -3600), (3790, -2810), (4400, -1850), TURN,
         (4960, 490), (5080, 1490), INN]
JAMAICA = [INN, (4140, 2330), (3020, 2180), (1820, 2280), BEDFORD,
           (-510, 2470), (-1230, 2840), (-1860, 3350), FERRY]
GOWANUS = [LOWER, (-4520, -1920), (-3900, -1320), LION, BRIDGE,
           (-2930, 430), (-2590, 870), HOUSE, (-1910, 1950), (-1810, 2640), (-1860, 3350)]
PORTE = [PASS, (-1260, 820), HOUSE, (-2250, 1330), (-2160, 1620), MILLS,
         (-2960, 2180), (-2840, 2820), FERRY]
WORKS = [(-1190, 3600), FORT, (-1280, 3040), (-1540, 2920), (-1560, 2650),
         (-1890, 2590), (-1950, 2450), (-2250, 2420), (-2390, 2220)]
features = [dict(type="water", poly=poly) for poly in WATER]


def line(kind, pts, name="", at=None, rot=0):
    features.append(dict(type=kind, pts=pts, name=name, **(dict(at=at, rot=rot) if at else {})))


line("creek", [(-2520, 1770), MILLS, (-2470, 1950), (-2420, 2190)])
line("creek", [(-3550, 1090), (-3380, 1050), (-3240, 920)])
line("creek", [(-3170, 690), (-3050, 680), (-2910, 550)])
line("creek", [(-3490, 270), BRIDGE, (-3140, -90)])
line("road", NIGHT)
line("road", JAMAICA, "Jamaica Road (about here)", (2810, 2490))
line("road", GOWANUS, "Gowanus road (about here)", (-4410, -1510), 44)
line("road", PORTE, "Porte Road (about here)", (-1420, 1070), -24)
line("road", [FLATLANDS, (1090, -3050), FLATBUSH, (-180, -620), PASS, (-870, 1400),
              (-1430, 2300), (-1860, 3350)], "Flatbush road (about here)", (1060, -2330), -55)
line("road", [BEDFORD, (740, 1440), CLOVE, (1160, -430), (1090, -3050)],
     "Clove Road (about here)", (1390, -450), -76)
line("works", WORKS, "Brooklyn lines (about here)", (-1810, 3170), 27)
line("works", [(-730, 400), (-560, 340), (-420, 360)], "Abatis", (-660, 225))
line("fence", [(-3150, -205), (-2920, -315), (-2740, -410)])
line("fence", [(-2340, 1020), (-2420, 1170), (-2300, 1240), (-2220, 1090), (-2340, 1020)])
for name, p, dx, dy in [
    ("Brooklyn ferry", FERRY, 140, -170), ("Fort Putnam", FORT, 200, 200),
    ("Flatlands", FLATLANDS, 280, 300), ("New Lots turn", TURN, 270, 110),
    ("Howard's Inn", INN, 300, 230), ("Bedford", BEDFORD, -170, 230),
    ("Bedford Pass", CLOVE, 130, -185), ("Flatbush", FLATBUSH, -320, -120),
    ("Red Lion", LION, -260, 130), ("Little bridge", BRIDGE, 100, 155),
    ("Battle Hill", HILL, 230, 150), ("Mills", MILLS, -180, 120),
    ("Gowanus marsh", MARSH, -440, 250), ("Orchard", HOUSE, -360, -210),
    ("Barn", BRIDGE, 80, -440),
]:
    features.append(dict(name=name + " (about here)", at=off(p, dx, dy)))
features += [dict(name="Battle Pass", at=off(PASS, -120, 145)),
             dict(name="Cortelyou house", at=off(HOUSE, 150, 55))]
for f in features:
    if "at" in f:
        assert land(f["at"]), f

# Leave the broken belt of woods across the high ground, open at the farms.
CLEAR = [[(-7000, -7000), (7000, -7000), (7000, 750), (5390, 1430), (3570, 790),
          (1600, 220), (390, -230), (-1050, -450), (-2510, -940), (-4100, -1550), (-7000, -2100)],
         [(-7000, 7000), (7000, 7000), (7000, 3500), (4750, 2540), (2610, 1660),
          (1300, 1360), (120, 1080), (-1170, 1520), (-1880, 900), (-2610, 280), (-3470, -80), (-7000, -1200)]]
FIELDS = [[(-2940, 375), (-2460, 260), (-2200, 620), (-2610, 770)],
          [(-2520, 960), (-2200, 820), (-1980, 1170), (-2360, 1260)],
          [(-3420, -450), (-3140, -200), (-2980, -280), (-3220, -740)],
          [(-1020, -1080), (-230, -1320), (-50, -900), (-740, -710)],
          [(510, 1540), (1080, 1450), (1270, 1840), (810, 1950)]]

# A1–A20, then B1–B19, in the order of #360. The figures are allocations.
AMERICANS = [
    ("Hand", "Pennsylvania riflemen", "Edward Hand", 288, "riflemen"),
    ("Pickets", "Coast post of Atlee, Burd and New York parties, then Flying Camp relief", "", 300),
    ("Miles", "Pennsylvania rifle battalion", "Samuel Miles", 325, "riflemen"),
    ("Brodhead", "Pennsylvania rifle battalion", "Daniel Brodhead", 325, "riflemen"),
    ("Wyllys", "Connecticut battalion at Bedford Pass", "Samuel Wyllys", 400),
    ("Wills", "Chester's Connecticut battalion", "Solomon Wills", 400),
    ("Cornell", "Hitchcock's battalion", "Cornell", 250),
    ("Henshaw", "Little's battalion", "Henshaw", 285),
    ("Johnston", "New Jersey battalion", "Philip Johnston", 165),
    ("Knowlton", "Rangers, probably at Battle Pass", "Thomas Knowlton", 100, "light_infantry"),
    ("Pass guns", "Two guns at Battle Pass", "", 20, "artillery", 2),
    ("Gist", "Smallwood's Maryland battalion, the wing with Stirling", "Mordecai Gist", 300),
    ("Marylanders", "Smallwood's Maryland battalion, the wing that makes for the marsh", "Mordecai Gist", 300),
    ("Delaware", "Haslet's Delaware battalion", "Major MacDonough", 550),
    ("Atlee", "Pennsylvania musketry with Parsons", "Samuel Atlee", 120),
    ("Clark", "Huntington's Connecticut men with Parsons", "Lt. Col. Clark", 210),
    ("Kachlein", "Pennsylvania riflemen", "Peter Kachlein", 100, "riflemen"),
    ("Carpenter", "Two guns covering the little bridge", "Benajah Carpenter", 20, "artillery", 2),
    ("Douglas", "Connecticut levies with Thomas's Maryland company", "William Douglas", 550),
    ("Covering guns", "Two guns on the far bank of the Gowanus", "", 20, "artillery", 2),
]
BRITISH = [
    ("Clinton", "Light dragoons in the van", "Henry Clinton", 200, "cavalry"),
    ("Leslie", "Light infantry in Clinton's van", "Leslie", 1400, "light_infantry"),
    ("Cornwallis", "Reserve with grenadiers and a party of the 71st. The sign follows the party sent to the house.", "Cornwallis", 2200),
    ("Robertson", "1st Brigade", "Robertson", 1300),
    ("Pigot", "Percy's column, 2nd Brigade less the 49th", "Pigot", 1000),
    ("Jones", "Percy's column, 3rd Brigade", "Jones", 1000),
    ("Smith", "Percy's column, 5th Brigade", "Smith", 1000),
    ("Guards", "Percy's column, Guards", "Mathews", 1000),
    ("Howe’s rear", "49th and baggage guard", "Howe", 620),
    ("Advance guns", "Artillery with the advance", "Cleveland", 140, "artillery", 14),
    ("Main guns", "Artillery with the main body", "Cleveland", 100, "artillery", 10),
    ("Rear guns", "Artillery with the rear guard", "Cleveland", 40, "artillery", 4),
    ("Grant", "4th Brigade and loyalists", "James Grant", 3000),
    ("Agnew", "6th Brigade", "Agnew", 2980),
    ("Highlanders", "42nd Highlanders", "", 1000),
    ("Forward guns", "Forward artillery, a howitzer and one other piece", "", 20, "artillery", 2),
    ("Donop", "Hessian grenadiers and jägers", "Donop", 1000, "light_infantry"),
    ("Stirn", "Hessian brigade under de Heister", "Stirn", 1500),
    ("Mirbach", "Hessian brigade under de Heister", "Mirbach", 1500),
]

# Offstage units start hidden at the place of their first appearance.
A = [(-3690, -920), (-3500, -700), (2330, 1190), (1780, 980), (880, 900), (660, 730),
     (-825, 495), (-405, 630), (-340, 430), (-955, 300), PASS,
     (-2110, 2960), (-2360, 3060), (-2590, 3180), (-1970, 2750),
     (-2150, 3300), (-2390, 3480), (-2760, 2900), (-2840, 2700), (-3140, 2600)]
B = [FLATLANDS, (1780, -4390), (1530, -4550), (1350, -4870), (980, -4970),
     (780, -5230), (540, -5440), (310, -5660), (-140, -5900), (1500, -5140),
     (260, -5980), (-400, -6110), LOWER, (-5330, -2990), (-5670, -3270),
     (-5380, -3430), (70, -1210), (370, -1560), (-170, -1740)]

# Hours 20–23 belong to the 26th. The clock stops at two the next afternoon.
def dated(t):
    return ("1776-08-26 " if t >= "20:00" else "1776-08-27 ") + t


def sec(t):
    h, m, *s = map(int, t.split(":"))
    return (h if h >= 20 else h + 24) * 3600 + m * 60 + (s[0] if s else 0)


def fmt(s):
    s = round(s)
    return f"{s // 3600 % 24:02d}:{s // 60 % 60:02d}" + (f":{s % 60:02d}" if s % 60 else "")


def K(t, p, **kw):
    return dict(t=t, x=round(p[0]), y=round(p[1]), **kw)


START, END = "20:00", "14:00"
units = []
for side, prefix, roster, positions in [("american", "a", AMERICANS, A), ("british", "b", BRITISH, B)]:
    assert len(roster) == len(positions)
    for i, ((short, name, commander, men, *extra), p) in enumerate(zip(roster, positions), 1):
        state = "hidden" if side == "american" and i >= 19 else "line"
        h = 175 if side == "american" else 28
        units.append(dict(id=prefix + str(i), short=short, name=name, commander=commander, side=side,
                          strength=men, type=extra[0] if extra else "infantry",
                          keys=[K(START, p, h=h, state=state)]))
        if len(extra) > 1:
            units[-1]["guns"] = extra[1]
assert len(units) == 39 and sum(row[3] for row in BRITISH) == 21000
KEYS = {u["id"]: u["keys"] for u in units}

# ---- movements ----
def last(uid):
    k = KEYS[uid][-1]
    return k["x"], k["y"]


def keys(uid, leg):
    ks = KEYS[uid]
    first = leg[0]
    assert last(uid) == (first["x"], first["y"]), (uid, "gap", first)
    assert sec(first["t"]) >= sec(ks[-1]["t"]), (uid, ks[-1], first)
    if first["t"] == ks[-1]["t"]:
        ks[-1].update(leg.pop(0))
    ks.extend(leg)


def at(uid, t, state, **kw):
    keys(uid, [K(t, last(uid), state=state, **kw)])


def heading(a, b):
    return round(math.degrees(math.atan2(b[0] - a[0], b[1] - a[1])) % 360)


# Monmouth's walk. For a known arrival, set the pace over all the bends.
def walk(t0, pts, state="column", kmh=4):
    t, out = sec(t0), []
    for i, p in enumerate(pts):
        if i:
            t += math.dist(pts[i - 1], p) / (kmh / 3.6)
        h = heading(p, pts[i + 1]) if i + 1 < len(pts) else heading(pts[i - 1], p)
        out.append(K(fmt(t), p, h=h, **(dict(state=state) if i == 0 else {})))
    return out


def go(uid, start, end, pts, h, state="line", moving="column", **kw):
    path = [last(uid)]
    for p in pts:
        if p != path[-1]:
            path.append(p)
    distance = sum(math.dist(a, b) for a, b in zip(path, path[1:]))
    kmh = distance * 3.6 / (sec(end) - sec(start))
    leg = walk(start, path, moving, kmh)
    leg[-1].update(h=h, state=state, **kw)
    assert leg[-1]["t"] == end
    keys(uid, leg)


# Clinton's van, the reserve, Percy's main body, then the baggage. A file's
# place on the road stands for the formation. The intervals are inferred.
for uid, start, turn, arrival, shoulder, west, bedford in [
    ("b1", "20:00", "23:30", "02:00", (4220, 2440), "05:30", BEDFORD),
    ("b2", "20:00", "23:40", "02:00", (4350, 2280), "05:30", (680, 1940)),
    ("b3", "21:00", "00:18", "02:35", (4520, 2210), "06:00", (920, 2090)),
    ("b4", "21:00", "00:38", "02:50", (4660, 2370), "06:00", (1080, 2190)),
    ("b10", "21:00", "00:58", "03:10", INN, "06:00", (1240, 2110)),
    ("b5", "00:00", "02:25", "04:00", (4880, 1990), "06:30", (1420, 2170)),
    ("b6", "00:00", "02:35", "04:00", (4940, 1810), "06:30", (1600, 2230)),
    ("b7", "00:00", "02:45", "04:00", (5070, 1650), "06:30", (1750, 2260)),
    ("b8", "00:00", "02:55", "04:00", (5080, 1490), "06:30", (1910, 2290)),
    ("b11", "00:00", "03:05", "04:15", (5050, 1330), "06:30", (2070, 2280)),
    ("b9", "00:30", "03:20", "04:38", (5020, 1110), "07:15", (2490, 2180)),
    ("b12", "00:30", "03:30", "04:52", (4990, 920), "07:15", (2710, 2190)),
]:
    go(uid, start, turn, NIGHT[:5], 0, "column")
    waypoint = {"b1": INN, "b2": off(INN, 75, -120)}.get(uid, shoulder)
    go(uid, turn, arrival, [p for p in NIGHT[5:7] if p[1] < waypoint[1]] + [waypoint], 330)
    if uid in ("b1", "b2"):
        go(uid, "02:25" if uid == "b1" else "02:40", "03:30", [shoulder], 270)
    bends = [p for p in NIGHT[6:] + JAMAICA[1:4] if bedford[0] < p[0] < shoulder[0]]
    go(uid, west, "08:30", bends + [bedford], 260)


# Grant's lower road. Hand returns, the relief scatters. The small bridge
# crosses a shallow channel rather than the main arm of the Gowanus.
for uid, target, end, spot in [
    ("b13", (-3780, -1020), "02:00", (-2790, -580)),
    ("b14", (-3970, -1370), "02:15", (-3230, -420)),
    ("b15", (-4320, -1720), "02:28", (-3410, -900)),
    ("b16", (-4620, -2040), "02:40", (-3420, -610)),
]:
    go(uid, "00:00", end, [p for p in GOWANUS[1:3] if p[1] < target[1]] + [target], 30)
    go(uid, "02:45", "05:22", [LION, spot], 10)
go("a1", "02:00", "03:22", GOWANUS[4:10] + [(-1710, 3650)], 145)
go("a2", "02:05", "02:27", [(-3250, -480), (-2960, -590)], 65, "hidden", "rout")

# Stirling's column forms by the bridge. Atlee fires from cover at sunrise.
for uid, start, end, spot in [
    ("a15", "03:00", "04:48", (-3210, -290)),
    ("a12", "03:10", "04:56", (-3060, 10)),
    ("a13", "03:17", "05:02", BRIDGE),
    ("a14", "03:24", "05:08", (-2840, -105)),
    ("a16", "03:35", "05:18", (-2690, 130)),
    ("a17", "03:42", "05:21", (-3060, -205)),
    ("a18", "04:15", "06:30", (-3270, 95)),
]:
    go(uid, start, end, GOWANUS[9:4:-1] + [spot], 195)
at("a15", "05:22", "firing")
go("a15", "05:26", "05:40", [(-2690, -215)], 185, moving="retreat")
at("a17", "05:28", "skirmish")
for uid, spot in [("a15", (-2490, -470)), ("a16", (-2300, -570))]:
    go(uid, "06:10", "06:55", [spot], 218)
for uid in ["a11", "a18", "b16"]:
    at(uid, "07:00", "firing")
at("a11", "07:15", "line")
for uid, start, contact, withdraw, back, spot in [
    ("b13", "07:20", "07:30", "07:40", "07:53", (-2580, -595)),
    ("b14", "07:42", "08:00", "08:10", "08:29", (-2620, -480)),
]:
    home = last(uid)
    go(uid, start, contact, [spot], 45, "firing", "charge")
    go(uid, withdraw, back, [home], 12, moving="retreat")
for uid in ["a15", "a16"]:
    at(uid, "07:30", "firing")
    at(uid, "07:43", "line")
    at(uid, "08:00", "firing")
    at(uid, "08:15", "line")
for uid in ["a18", "b16"]:
    at(uid, "08:30", "line")

# Miles and Brodhead turn back toward Jamaica Road. The van has already
# passed by the time Miles sees the rear guard.
go("a3", "07:00", "07:36", [(1230, 1080)], 260)
go("a4", "07:00", "07:28", [(1040, 880)], 260)
go("a3", "07:42", "08:30", [(1650, 1490), (2310, 1970)], 30)
go("a4", "07:39", "08:40", [(1220, 1260), (1480, 1880)], 10)
go("a3", "08:36", "09:32", [(1640, 1500), (1020, 1410)], 280, "retreat", "retreat")

# Signal, assault and retreat. Only a detachment of the Guards takes part
# in the capture of the guns. The marker follows that party.
at("b10", "09:00", "firing")
at("b10", "09:04", "line")
go("b17", "09:02", "09:45", [(-180, -620), (-520, 200)], 345, "firing")
go("b18", "09:10", "09:55", [(-80, -550), (-240, 150)], 330)
go("b19", "09:16", "09:59", [(-540, -800), (-890, 75)], 0)
go("b1", "09:30", "10:08", [(120, 1490), (-530, 1130)], 225, "skirmish")
go("b2", "09:33", "10:16", [(335, 1270), (-120, 970)], 235, "firing")
go("b8", "09:27", "10:18", [(1140, 1660), (480, 1060), (-490, 560)], 230, "firing")
for uid in ["a7", "a8", "a9", "a10", "a11"]:
    at(uid, "09:45", "firing")
at("a11", "10:18", "hidden")
for uid, start, end, path in [
    ("a3", "09:34", "10:04", [(540, 1120), (130, 1040)]),
    ("a4", "09:35", "10:42", [(680, 1680), (-540, 2540), (-1360, 3380)]),
    ("a5", "09:38", "10:52", [(350, 1670), (-1090, 2770), (-1650, 3180)]),
    ("a6", "09:42", "10:58", [(-260, 1730), (-1410, 2420), (-1990, 2850)]),
    ("a7", "09:54", "10:52", [(-1300, 1180), (-1850, 2010), (-2290, 2660)]),
    ("a8", "09:56", "10:53", [(-850, 1400), (-1360, 2380), (-1570, 3010)]),
    ("a9", "10:02", "10:46", [(-1260, 820), (-1980, 1300)]),
    ("a10", "10:05", "10:45", [(-1560, 910), (-1820, 1390)]),
]:
    go(uid, start, end, path, 130, "hidden" if uid in ("a3", "a9", "a10") else "line", "rout")
for uid in ["b1", "b2", "b8"]:
    at(uid, "10:30", "line")
for uid, spot in [("b17", PASS), ("b18", (-380, 790)), ("b19", (-910, 660))]:
    go(uid, "10:05", "10:33", [spot], 315)
for uid, spot in [
    ("b4", (-1040, 3020)), ("b5", (-1200, 2560)), ("b6", (-900, 2280)),
    ("b7", (-460, 2050)), ("b10", (-730, 2650)), ("b11", (-280, 2470)),
    ("b9", BEDFORD), ("b12", (800, 2180)),
]:
    road = [p for p in JAMAICA[3:5] if spot[0] < p[0] < last(uid)[0]]
    go(uid, "09:38", "10:59", road + [spot], 305)
go("b3", "09:30", "11:22", [(100, 1840), (-990, 1600), (-1740, 1480), HOUSE], 212)

# The road back to Brooklyn is closed. Carpenter's guns are lost to the
# record. Neither their capture nor the capture of a whole battalion is shown.
at("a18", "11:30", "hidden")
at("b16", "11:30", "firing")
at("b16", "11:55", "line")
for uid, spot in [("b13", (-2600, 220)), ("b14", (-2920, 175)), ("b15", (-2990, -180))]:
    go(uid, "11:31", "12:15", [spot], 15)
for uid, target in [("a19", (-3420, 1340)), ("a20", (-3590, 1240))]:
    go(uid, "11:30", "12:07", [(-3110, 1950), target], 115, "firing")
    at(uid, "13:25", "line")
go("a12", "11:32", "11:57", [(-2800, 440), (-2450, 840)], 40)
go("a12", "12:00", "12:09", [(-2170, 1090)], 35, "firing", "charge")
at("b3", "12:05", "firing")
go("a12", "12:14", "12:23", [(-2520, 790)], 40, moving="retreat")
go("a12", "12:27", "12:40", [(-2190, 1160)], 55, "firing", "charge")
go("a12", "12:48", "13:07", [(-1900, 810), (-1580, 630)], 110, "hidden", "rout")
at("b3", "13:00", "line")

# The crossings are conjectural. Hide the marker at the bank, then bring
# the survivors back into view west of the creek. No wing loss split survives.
for uid, start, bank, near, far, emerge, home in [
    ("a13", "11:34", "12:21", (-3090, 790), (-3390, 900), "12:34", (-2570, 2830)),
    ("a14", "11:40", "12:32", MARSH, (-3440, 1010), "12:49", (-2740, 3000)),
    ("a17", "11:51", "12:44", (-2940, 1020), (-3580, 1170), "13:01", (-3000, 2780)),
]:
    go(uid, start, bank, [(-2890, 360), near], 280, "hidden", "retreat")
    keys(uid, [K(bank, near, state="hidden"), K(emerge, far, state="retreat", h=10)])
    go(uid, emerge, "13:41", [(-3210, 1680), (-2990, 2170), home], 145)
for uid, target in [("a15", (-1360, -30)), ("a16", (-1150, 270))]:
    go(uid, "12:46", "13:10", [(-2150, 400), (-1940, 810)], 0, "retreat", "retreat")
    go(uid, "13:12", "13:43", [target], 125, "hidden", "rout")

# ---- checks ----
TOP = {"infantry": 6, "light_infantry": 6, "riflemen": 6, "artillery": 6, "cavalry": 15}
for u in units:
    ks = u["keys"]
    for k in ks:
        assert land((k["x"], k["y"])), (u["short"], k)
        assert sec(START) <= sec(k["t"]) <= sec(END)
    state = None
    for a, b in zip(ks, ks[1:]):
        state = a.get("state", state)
        dt = sec(b["t"]) - sec(a["t"])
        assert dt > 0, (u["short"], a, b)
        dist = math.dist((a["x"], a["y"]), (b["x"], b["y"]))
        if dist and state != "hidden":
            steps = math.ceil(dist / 5)
            for i in range(1, steps):
                p = tuple(a[j] + (b[j] - a[j]) * i / steps for j in ("x", "y"))
                assert land(p), (u["short"], a, b, p)
        assert not dist or dt <= 3 * 3600, (u["short"], a, b)
        assert dist * 3.6 / dt <= TOP[u["type"]], (u["short"], a, b, dist * 3.6 / dt)
    for k in ks:
        k["t"] = dated(k["t"])

# ---- chapters ----
events = []

battle = dict(
    id="long-island", name="Battle of Long Island", date="1776-08-26",
    dateText="26–27 August 1776", place="Brooklyn, New York",
    origin=dict(lat=LAT, lon=LON), extent=EXTENT, start=dated(START), end=dated(END),
    sunrise="05:22", sunset="18:39", speed=120, lapse=1800, menPerDot=20,
    water=0, terrainExaggeration=2, contourInterval=5, trees=dict(density=0.00016, clear=CLEAR), fields=FIELDS,
    sides=dict(american=dict(name="Americans (Putnam)", color="#1f55c4", light="#4a83e6", dark="#122c66"),
               british=dict(name="British and Hessians (Howe)", color="#c02a1f", light="#e2584a", dark="#5e1510")),
    features=features, units=units, events=events,
)
json.dump(battle, open(HERE + "battle.json", "w"), indent=1, ensure_ascii=False)
print(len(units), "units,", len(events), "chapters,", sum(len(u["keys"]) for u in units), "keys")
