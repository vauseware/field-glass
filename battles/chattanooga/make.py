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

