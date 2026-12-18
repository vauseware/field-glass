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
    ("Cornwallis", "Reserve with grenadiers and a party of the 71st. Only part reached the house.", "Cornwallis", 2200),
    ("Robertson", "1st Brigade", "Robertson", 1300),
    ("Pigot", "Percy's column, 2nd Brigade less the 49th", "Pigot", 1000),
    ("Jones", "Percy's column, 3rd Brigade", "Jones", 1000),
    ("Smith", "Percy's column, 5th Brigade", "Smith", 1000),
    ("Guards", "Percy's column, Guards", "Mathews", 1000),
    ("Rear guard", "49th and baggage guard", "Howe", 620),
    ("Advance guns", "Artillery with the advance", "Cleveland", 140, "artillery", 14),
    ("Main guns", "Artillery with the main body", "Cleveland", 100, "artillery", 10),
    ("Rear guns", "Artillery with the rear guard", "Cleveland", 40, "artillery", 4),
    ("Grant", "4th Brigade and loyalists", "James Grant", 3000),
    ("Agnew", "6th Brigade", "Agnew", 2980),
    ("Highlanders", "42nd Highlanders", "", 1000),
    ("Grant's guns", "Forward artillery, a howitzer and one other piece", "", 20, "artillery", 2),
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

# ---- checks ----
TOP = {"infantry": 6, "light_infantry": 6, "riflemen": 6, "artillery": 6, "cavalry": 15}
for u in units:
    ks = u["keys"]
    for k in ks:
        assert land((k["x"], k["y"])), (u["short"], k)
        assert sec(START) <= sec(k["t"]) <= sec(END)
    for a, b in zip(ks, ks[1:]):
        dt = sec(b["t"]) - sec(a["t"])
        assert dt > 0, (u["short"], a, b)
        dist = math.dist((a["x"], a["y"]), (b["x"], b["y"]))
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
    terrainExaggeration=2, contourInterval=5, trees=dict(density=0.00016, clear=CLEAR), fields=FIELDS,
    sides=dict(american=dict(name="Americans (Putnam)", color="#1f55c4", light="#4a83e6", dark="#122c66"),
               british=dict(name="British and Hessians (Howe)", color="#c02a1f", light="#e2584a", dark="#5e1510")),
    features=features, units=units, events=events,
)
json.dump(battle, open(HERE + "battle.json", "w"), indent=1, ensure_ascii=False)
print(len(units), "units,", len(events), "chapters,", sum(len(u["keys"]) for u in units), "keys")
