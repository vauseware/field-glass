"""Chattanooga, 25 November 1863. Run python3 battles/chattanooga/make.py from the root."""
import json
import math
from pathlib import Path

HERE = Path(__file__).parent
DEM = json.loads((HERE / "terrain.json").read_text())
LAT, LON, HALF = 35.03, -85.265, 2800
START, END = "13:00", "17:15"


def point(lat, lon):
    return round(111320 * math.cos(math.radians(LAT)) * (lon - LON)), round(111320 * (lat - LAT))


def land(p):
    x, y = p
    if max(abs(x), abs(y)) >= HALF:
        return False
    col, row = (round((HALF + v) / DEM["spacing"]) for v in (x, -y))
    return DEM["z"][row * DEM["cols"] + col] > 0


def offset(p, x, y):
    return p[0] + x, p[1] + y


# Battlefield commission tablets locate sectors. Opposing tablets can stand side by side.
KNOB = point(35.03960, -85.27365)
HQ = point(35.01935, -85.26312)
DEAS = point(35.04158, -85.25348)
BEATTY = point(35.03825, -85.25417)
MANIGAULT = point(35.03775, -85.25417)
WILLICH = point(35.03587, -85.25485)
HAZEN = point(35.03158, -85.25700)
TYLER = point(35.02753, -85.25802)
WAGNER = point(35.02285, -85.26088)
REYNOLDS = point(35.02052, -85.26177)
HARKER = point(35.01938, -85.26330)
GIBSON = point(35.01758, -85.26545)
# Sheridan gives a mile. Shift the rough anchor south onto the 279 m rise in 3DEP.
BLUFF = point(35.02200, -85.24550)
STAND = offset(BLUFF, 25, -300)

# Trace the spine through the tablet sectors and the high points in the elevation grid.
CREST = [(1040, 1730), DEAS, (1060, 1100), MANIGAULT, WILLICH, (805, 380),
         HAZEN, (705, -45), TYLER, (574, -410), (432, -600), WAGNER, (343, -920),
         REYNOLDS, HQ, GIBSON, (-130, -1600), (-202, -1840)]
PITS = [(x - 420, y) for x, y in CREST]
STREAM = [(-310, 1560), (-235, 1030), (-323, 585), (-410, 470), (-435, 120),
          (-549, -60), (-766, -490), (-806, -764), (-948, -942), (-1004, -1182),
          (-1180, -1410), (-1140, -1570), (-1280, -1830)]
MOORE = [(-1780, -1520), (-1210, -1450), (-795, -1390), (-410, -1440),
         (5, -1370), (373, -1270), (662, -1130), (900, -1100), (1260, -1130),
         (1550, -1060), (1900, -905), (2240, -850)]
BIRD = [(-1510, -695), (-820, -603), (-310, -565), (90, -625), (435, -570), (835, -430)]
SHALLOW = [(-1130, 675), (-430, 610), (194, 710), (630, 636), (940, 630),
           (1250, 730), (1730, 735), (2250, 940)]


def plot(p, w, h):
    return [offset(p, -w, -h), offset(p, w, -h), offset(p, w, h), offset(p, -w, h)]


features = [dict(type="creek", pts=STREAM)]
for road in (MOORE, BIRD, SHALLOW):
    features.append(dict(type="road", pts=road))
for line in (CREST, PITS, [(90, -1000), (-25, -1140), (-182, -1350), (-260, -1560)],
             [offset(KNOB, 55, 96), offset(KNOB, 105, 10), offset(KNOB, 60, -108)]):
    features.append(dict(type="works", pts=line))
for p in (KNOB, offset(DEAS, 0, -75), offset(HQ, -30, 68)):
    features.append(dict(type="battery", poly=plot(p, 18, 43)))
features.append(dict(type="camp", poly=plot(HQ, 18, 14)))
for name, p, angle in [
    ("Orchard Knob", offset(KNOB, -15, 184), 0),
    ("Bragg’s headquarters", offset(HQ, 210, -126), 0),
    ("Missionary Ridge", (1010, 420), 65),
    ("Lower rifle pits · about here", (-200, -670), 64),
    ("Moore’s road · about here", (863, -1292), 12),
    ("Bird’s Mill road · about here", (-277, -462), 2),
    ("Shallow Ford road · about here", (1655, 622), 3),
    ("Second stand · about here", offset(STAND, 80, -200), 0),
    ("Baird", (-665, 1575), 0), ("Johnson", (-1740, -1960), 0),
]:
    assert land(p)
    features.append(dict(name=name, at=p, rot=angle))

fields = [STREAM[1:-1] + list(reversed(PITS[1:-1]))]
trees = dict(density=0.0005, clear=fields + [plot(KNOB, 95, 130), plot(HQ, 70, 85)])
# Union totals are split by regiments. Southern weights use October returns.
# Harker's temporary split is geographical. The recalled half is not identified.
units = {}


def brigade(key, side, short, name, commander, strength, p):
    assert key not in units and land(p)
    units[key] = dict(id=key, side=side, type="infantry", name=name, short=short,
                      commander=commander, strength=strength,
                      keys=[dict(t=START, x=p[0], y=p[1], state="line", h=90 if side == "union" else 270)])


for key, short, commander, division, n, p in [
    ("beatty", "Beatty", "Samuel Beatty", "Wood", 1460, (-654, 926)),
    ("willich", "Willich", "August Willich", "Wood", 1870, (-699, 628)),
    ("hazen", "Hazen", "William B. Hazen", "Wood", 1870, (-860, 177)),
    ("wagner", "Wagner", "George D. Wagner", "Sheridan", 1680, (-1202, -736)),
    ("harker_l", "Harker L", "Charles G. Harker", "Sheridan", 1080, (-1352, -1009)),
    ("harker_r", "Harker R", "Charles G. Harker", "Sheridan", 1080, (-1457, -1254)),
    ("sherman", "F. T. Sherman", "Francis T. Sherman", "Sheridan", 2160, (-1684, -1530)),
]:
    wing = {"harker_l": ", left wing", "harker_r": ", right wing"}.get(key, "")
    brigade(key, "union", short, f"{commander}’s brigade{wing}, {division}’s division, IV Corps",
            commander, n, p)
units["sherman"]["keys"][0]["state"] = "column"

for key, short, name, commander, n, p in [
    ("deas", "Deas", "Deas’s brigade, Hindman’s division", "Zach C. Deas", 940, DEAS),
    ("mani_f", "Manigault front", "Manigault’s brigade, lower works", "Arthur M. Manigault", 470, (579, 811)),
    ("mani_r", "Manigault rear", "Manigault’s brigade, crest", "Arthur M. Manigault", 470, MANIGAULT),
    ("tucker", "Tucker", "Tucker’s brigade, Hindman’s division", "William F. Tucker", 940, (775, 253)),
    ("tyler", "Tyler", "Tyler’s brigade, Bate’s division", "R. C. Tyler", 910, (446, -576)),
    ("finley", "Finley", "Finley’s brigade, crest", "Jesse J. Finley", 710, (256, -1096)),
    ("florida", "Florida", "Finley’s lower line, 1st Florida Cavalry dismounted, 4th and 7th Florida",
     "Jesse J. Finley", 200, (-50, -815)),
    ("reynolds", "Reynolds", "Reynolds’s brigade, Buckner’s division", "A. W. Reynolds", 940, (-137, -1041)),
    ("gibson", "Gibson", "Gibson’s brigade, Stewart’s division", "Randall Lee Gibson", 910, GIBSON),
]:
    brigade(key, "confederate", short, name, commander, n, p)

assert sum(u["strength"] for u in units.values() if u["side"] == "union") == 11200
assert len(units) == 16


def minutes(t):
    hour, minute = map(int, t.split(":"))
    return hour * 60 + minute


def last(key):
    k = units[key]["keys"][-1]
    return k["x"], k["y"]


def hold(key, t, state="line", h=None):
    keys = units[key]["keys"]
    old = keys[-1]
    k = dict(old, t=t, state=state, h=old["h"] if h is None else h)
    if t == old["t"]:
        keys[-1] = k
    else:
        assert t > old["t"], (key, t, old)
        keys.append(k)


def move(key, start, end, dest, state="column", arrive="line", face=None):
    # Every new leg starts at the last point. The two keys at a halt keep the unit still.
    x, y = last(key)
    h = round(math.degrees(math.atan2(dest[0] - x, dest[1] - y))) % 360
    hold(key, start, state, h)
    units[key]["keys"].append(dict(t=end, x=dest[0], y=dest[1],
                                   h=h if face is None else face, state=arrive))


# Bate shifts his upper line north. The lower Floridians stay put.
move("tyler", START, "13:20", TYLER, face=270)
move("finley", START, "13:20", WAGNER, face=270)

# Granger gives the signal at 3.40. Time the approaches by distance to the pits.
for key, stream, pits in [
    ("beatty", (-254, 976), (623, 966)),
    ("willich", (-306, 618), (503, 610)),
    ("hazen", (-439, 163), (309, 161)),
    ("wagner", (-804, -732), (-51, -717)),
    ("harker_l", (-874, -960), (-104, -961)),
    ("harker_r", (-1046, -1220), (-281, -1222)),
    ("sherman", (-1148, -1540), (-547, -1548)),
]:
    move(key, "15:40", "15:46", stream, "column" if key == "sherman" else "line")
    move(key, "15:46", "15:55", pits, "charge", "firing")

for key in ("deas", "mani_r", "tucker", "tyler", "finley", "gibson"):
    hold(key, "15:44", "firing")
hold("mani_f", "15:47", "firing")
hold("reynolds", "15:46", "firing")
hold("florida", "15:51", "firing")
move("mani_f", "15:52", "16:04", (972, 717), "retreat", "firing", 270)
move("reynolds", "15:51", "16:03", REYNOLDS, "retreat", "firing", 270)
move("florida", "15:54", "16:04", (354, -889), "retreat", "line", 270)

# Wood's leading brigades press on. Sheridan's men pass the pits and lie down.
for key, start, slope, top, dest in [
    ("beatty", "15:55", (816, 1005), "16:25", BEATTY),
    ("willich", "15:55", (745, 574), "16:23", WILLICH),
    ("hazen", "15:59", (558, 117), "16:31", HAZEN),
]:
    move(key, start, "16:10", slope, "line", "firing")
    move(key, "16:12", top, dest, "charge", "firing")

for key, p in [("wagner", (52, -721)), ("harker_l", (0, -946)),
               ("harker_r", (-180, -1212)), ("sherman", (-436, -1538))]:
    move(key, "15:55", "15:58", p, "line")

# Use the left wing next to Wagner for the recall. Neither report identifies the half.
move("wagner", "16:00", "16:03", (-51, -717), "retreat", face=90)
move("harker_l", "16:00", "16:03", (-104, -961), "retreat", face=90)
move("sherman", "15:59", "16:08", (-269, -1548), "charge", "firing")
move("harker_r", "15:59", "16:09", (-65, -1182), "charge", "firing")
move("wagner", "16:07", "16:20", (196, -729), "line", "firing")
move("harker_l", "16:08", "16:19", (139, -952), "line", "firing")
move("sherman", "16:10", "16:23", (-91, -1510), "charge", "firing", 25)
move("harker_r", "16:11", "16:24", (68, -1276), "charge", "firing", 30)

# The center gives way in stages. Sherman and Harker turn along the crest.
move("gibson", "16:22", "16:36", (615, -1605), "retreat")
move("gibson", "16:36", "16:56", (1995, -1958), "retreat")
move("harker_r", "16:25", "16:30", HARKER, "charge", "firing", 35)
move("sherman", "16:26", "16:33", (-15, -1330), "line", "firing", 30)
move("wagner", "16:24", "16:36", WAGNER, "charge", "firing", 85)
move("harker_l", "16:22", "16:33", (282, -1000), "charge", "firing", 90)
for key, t, bend, east in [
    ("deas", "16:26", (1430, 1200), (2440, 963)),
    ("mani_r", "16:22", (1360, 908), (2290, 800)),
    ("mani_f", "16:20", (1440, 738), (2180, 680)),
    ("tucker", "16:27", (1280, 450), (2080, 525)),
    ("tyler", "16:32", (1040, -301), (1560, -340)),
    ("finley", "16:31", (860, -675), (1320, -590)),
    ("florida", "16:29", (830, -831), (1510, -470)),
    ("reynolds", "16:26", (1050, -964), (2360, -773)),
]:
    move(key, t, "16:42", bend, "retreat")
    move(key, "16:42", "16:58", east, "retreat", face=270)
move("beatty", "16:31", "16:40", (1094, 1350), "line", face=12)
move("willich", "16:31", "16:40", (1024, 870), "line", face=20)
hold("hazen", "16:40", h=85)

# The brigade signs follow the leading elements, not the entire line abreast.
# Keep Bate's rally separate from the unidentified force at the second stand.
for key, bend, approach, halt in [
    ("wagner", (958, -893), (1530, -965), offset(STAND, 149, 212)),
    ("harker_l", (934, -1062), (1445, -1120), offset(STAND, -25, 35)),
    ("harker_r", (839, -1266), (1415, -1332), offset(STAND, 101, -201)),
    ("sherman", (612, -1427), (1160, -1200), (1450, -1240)),
]:
    move(key, "16:40", "16:52", bend)
    move(key, "16:52", "17:02", approach, arrive="firing" if key != "sherman" else "line")
    move(key, "17:05", "17:15", halt, "column" if key == "sherman" else "charge", face=88)
move("finley", "17:01", "17:14", (2220, -554), "retreat", face=270)
move("florida", "17:03", "17:14", (2330, -408), "retreat", face=275)

for u in units.values():
    for a, b in zip(u["keys"], u["keys"][1:]):
        dt = minutes(b["t"]) - minutes(a["t"])
        distance = math.hypot(b["x"] - a["x"], b["y"] - a["y"])
        assert dt > 0 and (not distance or dt <= 180)
        assert distance * 0.06 / dt <= 6, (u["id"], a, b, distance * 0.06 / dt)
        assert land((b["x"], b["y"])) and b["t"] <= END

events, sources, outcome = [], [], {}
battle = dict(
    id="chattanooga", name="Battle of Chattanooga", date="1863-11-25", dateText="25 November 1863",
    place="Missionary Ridge, Tennessee", origin=dict(lat=LAT, lon=LON), extent=HALF * 2,
    start=START, end=END, sunrise="06:44", sunset="16:51", speed=30, lapse=150, menPerDot=20,
    terrainExaggeration=2, contourInterval=10, fields=fields, trees=trees,
    sides=dict(union=dict(name="Union (Thomas, Granger)", color="#2c4f96", light="#6f8fca", dark="#16294f"),
               confederate=dict(name="Confederate (Bragg)", color="#b23a2e", light="#d77a6c", dark="#5c1a14")),
    features=features, units=list(units.values()), events=events, sources=sources, outcome=outcome,
)
(HERE / "battle.json").write_text(json.dumps(battle, indent=1, ensure_ascii=False) + "\n")
print(len(units), "signs,", len(events), "chapters,", sum(len(u["keys"]) for u in units.values()), "keys")

