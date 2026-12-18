# From #359. Run python3 battles/celles/make.py at the repo root.
import datetime as dt
import json
import math
import re
from pathlib import Path

HERE = Path("battles/celles")
LAT, LON, HALF = 50.23, 5.065, 12500
T = json.loads((HERE / "terrain.json").read_text())
assert T["origin"] == dict(lat=LAT, lon=LON) and abs(T["cols"] * T["spacing"] - 2 * HALF) < 1
assert min(T["z"]) >= 0.1  # No dry cell reads as missing or needs flooring.

# GeoNames [G]. Keep the names in the note's order. None fixes an individual vehicle.
PLACES = {
    "Dinant": (50.25807, 4.91166), "Sorinnes": (50.25921, 4.98128),
    "Foy-Notre-Dame": (50.24716, 4.98986), "Boisselles": (50.2377, 4.98902),
    "Celles": (50.23046, 5.00659), "Ciney": (50.29449, 5.10015),
    "Achêne": (50.26701, 5.04539), "Liroux": (50.25798, 5.03739),
    "Bois de Geauvelant": (50.25, 5.01667), "Leignon": (50.26861, 5.11045),
    "Conneux": (50.25039, 5.06006), "Conjoux": (50.23902, 5.05842),
    "Petite Trissogne": (50.22964, 5.0399), "Grande Trissogne": (50.22178, 5.03003),
    "Custinne": (50.21059, 5.04886), "Ciergnon": (50.16772, 5.09062),
    "Bois de Famenne": (50.16517, 5.16672), "Rochefort": (50.1631, 5.2216),
}
KX = 111320 * math.cos(math.radians(LAT))
P = {k: (round((lon - LON) * KX), round((lat - LAT) * 111320)) for k, (lat, lon) in PLACES.items()}
(DIN, SOR, FOY, BOI, CEL, CIN, ACH, LIR, GEA, LEI, CON, COJ, PET, GRA, CUS, CIE, FAM, ROC) = P.values()


def off(p, x, y):
    return p[0] + x, p[1] + y


# Trace the river valleys from the Copernicus low cells in local metres. Widths are schematic.
MEUSE = [(-12500, 8790), (-12380, 8500), (-12130, 8250), (-11950, 8000), (-11920, 7750),
         (-11960, 7500), (-12290, 6500), (-12270, 6000), (-12070, 5250), (-11390, 4250),
         (-11240, 3750), (-10870, 3250), (-10770, 2750), (-10470, 2250), (-10300, 1750),
         (-10310, 1500), (-10520, 1250), (-10970, 1000), (-11700, 1230), (-12100, 1210), (-12500, 1020)]
LESSE = [(-11700, 1230), (-11850, 500), (-11800, 0), (-11550, -290), (-11000, -200),
         (-10750, -1225), (-10500, -1350), (-10000, -1150), (-9750, -1200), (-9250, -1700),
         (-8750, -1450), (-8500, -1150), (-8250, -1600), (-8000, -2275), (-7500, -1750),
         (-7250, -1975), (-7070, -2850), (-7820, -3500), (-7440, -3840), (-6750, -3350),
         (-6250, -3475), (-5000, -3050), (-4750, -4000), (-4250, -4150), (-4000, -4650),
         (-3500, -4900), (-3000, -6525), (-2500, -6225), (-2000, -4675), (-1500, -5025),
         (-750, -7375), (-500, -7625), (0, -7350), (500, -8325), (1000, -8050), (1500, -7350),
         (1750, -7475), (2750, -7250), (3250, -7425), (3750, -8200), (4500, -8625),
         (5250, -10075), (5600, -10300), (6000, -11400), (7100, -12500)]


def bank(line, width):
    out = []
    for i, p in enumerate(line):
        a, b = line[max(0, i - 1)], line[min(len(line) - 1, i + 1)]
        scale = width / math.dist(a, b)
        out.append(off(p, round((b[1] - a[1]) * scale), round((a[0] - b[0]) * scale)))
    return out


def river(line, width):
    return bank(line, width) + bank(line, -width)[::-1]


def inside(p, poly):
    x, y = p
    hit = False
    for i, (u, v) in enumerate(poly):
        s, t = poly[i - 1]
        if (v > y) != (t > y) and x < u + (s - u) * (y - v) / (t - v):
            hit = not hit
    return hit


WATER = [river(MEUSE, 65), river(LESSE, 22)]


def land(p):
    return max(map(abs, p)) < HALF and not any(inside(p, poly) for poly in WATER)


# The roads connect the places in the accounts. Intermediate bends and the field edges are inferred.
BANK = off(DIN, 390, 0)
FARM = off(FOY, 740, 70)
WEST = off(CEL, -790, 40)
SW = off(CEL, -510, -550)
RIDGE = (-3320, -790)  # Cole's 1,300 yards SE of Celles.
ROADS = [
    [BANK, (-8850, 3470), SOR, FOY, BOI, WEST, CEL],
    [BANK, (-9120, 2010), (-7460, 1190), BOI, SW, CEL],
    [CIN, (690, 6050), ACH, LIR, GEA, FARM, FOY],
    [CIN, LEI, (1570, 3060), CON, COJ, PET, GRA, RIDGE, CEL],
    [ROC, FAM, (4350, -6900), CIE, (520, -4660), GRA],
    [CIE, (730, -4410), CUS, RIDGE],
]
features = [dict(type="water", poly=p) for p in WATER] + [dict(type="road", pts=p) for p in ROADS]
features += [dict(name="Meuse (about here)", at=(-11700, 6000), rot=-72),
             dict(name="Lesse (about here)", at=(-5960, -3850), rot=12)]
# Put the church and village on the same label. The note gives only a village point.
OFFSET = {"Dinant": (-350, 360), "Foy-Notre-Dame": (-350, 240), "Celles": (0, -230),
          "Ciney": (0, 240), "Bois de Geauvelant": (0, 270), "Boisselles": (0, -260),
          "Rochefort": (-200, -330), "Grande Trissogne": (230, -240)}
for name, p in P.items():
    label = "Celles church" if name == "Celles" else name
    features.append(dict(name=label + " (about here)", at=off(p, *OFFSET.get(name, (0, 180)))))


def clearing(p, width, height):
    return [off(p, -width, -height), off(p, width, -height // 2),
            off(p, width, height), off(p, -width, height * 2 // 3)]


# Cut openings in the sheet's tree layer around villages. Keep wooded ground between Celles and Conneux.
CLEAR = [clearing(p, 350, 270) for name, p in P.items() if not name.startswith("Bois")]
FIELDS = [clearing(off(p, dx, dy), 420, 255) for p, dx, dy in [
    (SOR, -900, -80), (SOR, 720, 300), (BOI, -1320, 240), (FOY, 715, -180),
    (ACH, 800, 520), (LIR, -620, 50), (LEI, -1020, -250), (COJ, 790, 390),
    (CEL, -1030, -280), (GRA, -460, -650), (CUS, 570, 530), (CIE, -450, 850),
]]

# Local time UTC+1 throughout. Compact keys start with the day of December.
def date(t):
    return "1944-12-" + t


START, END = date("24 09:00"), date("27 16:45")
T0 = dt.datetime(1944, 12, 24)


def sec(t):
    return int((dt.datetime.fromisoformat(t) - T0).total_seconds())


def fmt(s):
    s = round(s)
    return (T0 + dt.timedelta(seconds=s)).strftime("%Y-%m-%d %H:%M" + (":%S" if s % 60 else ""))


# Strengths are estimates for display unless a card gives a recorded vehicle count.
# Keep the battalion signs through the Christmas evening change of command.
OOB = [
    ("a", "american", "Task Force A", "3rd Battalion, 67th Armored Regiment, with attached engineers and tank destroyers. Tank count estimated.", "Lt. Col. Harry Hillyard, then Col. Disney", "armor", 50, {}),
    ("ai", "american", "3/41", "3rd Battalion, 41st Armored Infantry, less H Company. Strength estimated.", "Under Task Force A", "infantry", 450, {}),
    ("b", "american", "Task Force B", "1st Battalion, 67th Armored Regiment, with attached engineers and tank destroyers. Tank count estimated.", "Maj. Clifton B. Batchelder at departure", "armor", 50, {}),
    ("bi", "american", "1/41", "1st Battalion, 41st Armored Infantry. Strength estimated.", "Under Task Force B", "infantry", 600, {}),
    ("r", "american", "82nd", "Leading detachment, 82nd Armored Reconnaissance Battalion. Sgt. Rogers led one assault gun. Strength estimated.", "", "cavalry", 150, {}),
    ("g", "american", "White’s guns", "Supporting artillery west of Ciney. One battalion represents the guns of Combat Command B. Numbers estimated.", "Under Gen. White", "artillery", 500, dict(guns=18)),
    ("north", "british", "Brown", "3rd Royal Tank Regiment, 29th Armoured Brigade. Sorinnes column, including elements of B Squadron overnight. Tank count estimated.", "Lt. Col. Alan Brown", "armor", 16, {}),
    ("south", "british", "C Squadron", "3rd Royal Tank Regiment with a platoon of the 8th Rifle Brigade. Sixteen Shermans reported.", "Under Lt. Col. Alan Brown", "armor", 16, {}),
    ("foy", "german", "Böhm", "Remnant of the 2nd Panzer reconnaissance battalion at Foy. Strength estimated.", "Hauptmann von Böhm", "infantry", 300, {}),
    ("fp", "german", "Foy Panthers", "Four Panthers near Foy. Three appear in photographs.", "Under von Böhm", "armor", 4, {}),
    ("bp", "german", "Boisselles tanks", "Three Panthers near Boisselles", "", "armor", 3, {}),
    ("k", "german", "Cochenhausen", "304th Panzergrenadier Regiment. The sign represents one battalion at estimated strength.", "Maj. von Cochenhausen", "infantry", 600, {}),
    ("p", "german", "Pocket tanks", "Cochenhausen’s tanks. Two companies at nominal strength. Running total unknown.", "Under von Cochenhausen", "armor", 32, {}),
    ("kg", "german", "SP guns", "Stranded artillery. One element with sixteen self-propelled guns on paper. Strength estimated.", "", "artillery", 250, dict(guns=16)),
    ("l", "german", "Lauchert", "2nd Panzer relief column with armored infantry, light artillery, engineers and flak. Tank count estimated at one company, possibly two.", "Lauchert", "armor", 14, {}),
    ("pl", "german", "Panzer Lehr", "Patrol probing from Custinne. Size unknown, tank count estimated.", "Bayerlein", "armor", 5, {}),
]
# The morning layout and offsets from village centres are inferred. Reveal local contacts only as they develop.
DEPLOY = {
    "a": (off(CIN, -590, -450), 230), "ai": (off(CIN, -760, 220), 230),
    "b": (off(CIN, 630, -380), 165), "bi": (off(CIN, 830, 300), 165),
    "r": (off(CIN, -1370, -250), 240), "g": (off(CIN, -2420, -420), 215),
    "north": (off(BANK, 80, 330), 90), "south": (off(BANK, 120, -470), 110),
    "foy": (off(FOY, 100, -240), 320), "fp": (off(FOY, 500, 190), 90),
    "bp": (off(BOI, 140, -100), 60), "k": ((-2380, 900), 90),
    "p": ((-2880, 580), 315), "kg": ((-1740, 1430), 200), "l": (ROC, 275), "pl": (CUS, 300),
}
KEYS = {uid: [dict(t=START, x=x, y=y, h=h, state="hidden" if uid in ("bp", "l", "pl") else "line")]
        for uid, ((x, y), h) in DEPLOY.items()}

# Monmouth's walk, with the dated clock used at Bastogne. Pace is in km/h.
def heading(a, b):
    return round(math.degrees(math.atan2(b[0] - a[0], b[1] - a[1])) % 360)


def walk(t0, pts, state="column", kmh=4):
    t, out = sec(t0), []
    for i, p in enumerate(pts):
        if i:
            t += math.dist(pts[i - 1], p) / (kmh / 3.6)
        h = heading(p, pts[i + 1]) if i + 1 < len(pts) else heading(pts[i - 1], p)
        out.append(dict(t=fmt(t), x=p[0], y=p[1], h=h))
    out[0]["state"] = state
    return out


def last(uid):
    k = KEYS[uid][-1]
    return k["x"], k["y"]


def stand(uid, time, state):
    x, y = last(uid)
    KEYS[uid].append(dict(t=date(time), x=x, y=y, state=state))


def go(uid, start, end, *path, arrive="line", moving="column"):
    # Fit the pace to the endpoints. Every move repeats the last position at departure.
    points = [last(uid), *path]
    distance = sum(math.dist(a, b) for a, b in zip(points, points[1:]))
    kmh = 3.6 * distance / (sec(date(end)) - sec(date(start)))
    legs = walk(date(start), points, moving, kmh)
    assert (legs[0]["x"], legs[0]["y"]) == last(uid) and legs[-1]["t"] == date(end)
    legs[-1]["state"] = arrive
    KEYS[uid].extend(legs)


def strike(start, end, target, radius):
    features.append(dict(type="airstrike", at=target, spread=radius, h=90,
                         **{"from": date(start), "until": date(end)}))


# Christmas Eve. Only the British screen goes out on this side of the map.
go("north", "24 14:35", "24 15:45", (-8850, 3470), SOR, arrive="firing")
stand("north", "24 16:30", "line")

# The assembly before daylight and intermediate paths are inferred. [C] gives 08:00
# for the command. Read the worn 67th report [A25] as 08:30 for its task forces.
go("r", "25 05:45", "25 07:10", (-900, 5260), off(ACH, -920, 90))
go("a", "25 05:50", "25 07:24", (690, 6050), ACH)
go("ai", "25 06:00", "25 07:45", (690, 6050), off(ACH, 480, 340))
go("b", "25 05:55", "25 07:20", LEI)
go("bi", "25 06:10", "25 07:45", off(LEI, 220, 565))

# Brown's two columns [M]. The southern column meets the Panthers near Boisselles.
go("north", "25 08:20", "25 10:20", off(FOY, -330, 400))
go("south", "25 08:20", "25 11:55", (-9120, 2010), (-7460, 1190), off(BOI, -500, 0), arrive="firing")
stand("bp", "25 11:50", "firing")
stand("bp", "25 14:15", "hidden")
stand("south", "25 14:30", "line")

# Right through Liroux, left through Conjoux. The first contact east of Foy and
# the Panthers firing on the 82nd share a single sign, as suggested by Cole.
go("r", "25 08:25", "25 11:55", (-3700, 3370), off(FOY, 130, 610))
go("a", "25 08:30", "25 10:30", LIR, GEA, off(FARM, 390, -80), arrive="firing")
go("ai", "25 08:36", "25 10:40", LIR, GEA, off(FARM, 870, -30), arrive="firing")
stand("fp", "25 10:30", "firing")
go("b", "25 08:30", "25 10:45", (1570, 3060), CON, COJ, arrive="firing")
go("bi", "25 08:36", "25 10:55", (1570, 3060), CON, off(COJ, 310, 280), arrive="firing")
stand("k", "25 10:45", "firing")
stand("k", "25 11:55", "line")
stand("g", "25 12:00", "firing")
stand("g", "25 12:30", "line")
stand("foy", "25 12:05", "firing")
go("r", "25 12:10", "25 12:20", FOY, arrive="firing", moving="charge")
stand("north", "25 12:22", "firing")
strike("25 12:35", "25 13:00", last("fp"), 345)
stand("fp", "25 13:35", "hidden")
stand("foy", "25 14:00", "surrender")
stand("north", "25 14:05", "line")
stand("r", "25 14:10", "line")

# The ridge southeast of Celles and the two western blocks [C, T]. The 67th
# reports lead tanks in town about 18:00. Infantry keeps the blocking line.
go("a", "25 12:08", "25 12:55", off(BOI, 450, 270), arrive="firing")
go("ai", "25 12:15", "25 13:05", off(BOI, 940, 270))
go("a", "25 14:18", "25 15:25", WEST)
go("ai", "25 14:20", "25 16:20", off(WEST, 180, -150), SW)
go("b", "25 12:05", "25 15:25", PET, GRA, RIDGE)
go("bi", "25 12:14", "25 16:25", PET, GRA, off(RIDGE, 370, 160))
go("a", "25 17:40", "25 18:00", CEL)
go("b", "25 17:45", "25 18:05", off(CEL, 420, -230))

# Panzer Lehr's patrols share one sign. Hide between probes and after the last.
for departure, contact, turn, back in [
    ("25 11:30", "25 11:50", "25 12:05", "25 12:30"),
    ("25 15:30", "25 15:55", "25 16:10", "25 16:35"),
    ("26 10:30", "26 11:00", "26 14:00", "26 16:30"),
]:
    go("pl", departure, contact, (-2360, -1430))
    if departure.startswith("25"):
        strike(contact, turn, last("pl"), 340)
    go("pl", turn, back, CUS, moving="retreat", arrive="hidden")

# Relief from Rochefort. Only the sequence is known. Hold at Ciergnon until dawn.
go("l", "25 22:00", "26 00:00", FAM)
go("l", "26 00:05", "26 02:30", (4350, -6900), CIE)
go("l", "26 08:38", "26 10:00", (520, -4660), GRA, PET)
strike("26 10:05", "26 10:35", PET, 420)
stand("g", "26 08:55", "firing")
stand("g", "26 09:00", "line")
stand("g", "26 10:01", "firing")
stand("g", "26 10:45", "line")
go("l", "26 13:00", "26 15:05", GRA, (520, -4660), CIE, moving="retreat")
go("l", "26 15:10", "26 17:00", (4350, -6900), FAM, ROC, moving="retreat")

# First clearance [A26]. Keep the battalion signs when one platoon clears a patch.
go("bi", "26 09:00", "26 09:50", (-2160, -290), (-1450, 570), arrive="firing")
go("b", "26 09:05", "26 09:58", RIDGE, (-2320, -380), (-1340, 210))
go("a", "26 09:00", "26 09:55", off(CEL, -60, 770))
go("ai", "26 09:05", "26 09:56", WEST, (-4440, 450))
stand("k", "26 09:50", "firing")
go("bi", "26 12:00", "26 14:00", (-2040, 270), (-2560, 200), arrive="firing", moving="skirmish")
go("b", "26 12:10", "26 14:15", (-1850, -140), (-2300, -130))
go("a", "26 12:20", "26 14:35", (-3830, 1510), (-3140, 1690), arrive="firing")
stand("bi", "26 14:53", "line")
stand("a", "26 15:50", "line")
stand("k", "26 16:00", "line")

# Renewed sweep [C, D]. No recorded route or hour for the escape. Cross out the
# equipment in place and remove the dispersed infantry rather than move a formed unit east.
go("ai", "27 09:00", "27 11:45", (-3590, 1080), (-3100, 1320))
go("ai", "27 12:15", "27 14:45", (-2540, 1270), moving="skirmish")
go("a", "27 12:35", "27 15:10", (-2890, 1570))
go("bi", "27 09:00", "27 11:30", (-2090, 310))
go("bi", "27 12:00", "27 14:40", (-1820, 720), moving="skirmish")
go("b", "27 12:25", "27 14:56", (-1670, 260))
stand("k", "27 15:45", "hidden")
stand("p", "27 16:00", "surrender")
stand("kg", "27 16:00", "surrender")

# Checks
assert set(KEYS) == {row[0] for row in OOB}
TOP = {"armor": 30, "cavalry": 15, "infantry": 6, "artillery": 6}
units = []
for uid, side, short, name, commander, kind, strength, extra in OOB:
    ks = KEYS[uid]
    for key in ks:
        assert land((key["x"], key["y"])), (uid, key)
    for a, b in zip(ks, ks[1:]):
        elapsed = sec(b["t"]) - sec(a["t"])
        meters = math.dist((a["x"], a["y"]), (b["x"], b["y"]))
        assert elapsed > 0 and (not meters or elapsed <= 3 * 3600), (uid, a, b)
        assert meters * 3.6 / elapsed <= TOP[kind], (uid, a, b)
    units.append(dict(id=uid, side=side, short=short, name=name, commander=commander,
                      type=kind, strength=strength, keys=ks, **extra))
for f in features:
    if "at" in f:
        assert land(f["at"]), f

events = []
sources = [T["source"]]
outcome = {}

battle = dict(
    id="celles", name="Battle of Celles", date="1944-12-24", dateText="24–27 December 1944",
    place="Celles, Belgium", origin=T["origin"], extent=2 * HALF, start=START, end=END,
    sunrise="08:38", sunset="16:41", speed=600, lapse=7200, menPerDot=10, water=0,
    contourInterval=20, trees=dict(density=0.0005, clear=CLEAR), fields=FIELDS,
    sides=dict(american=dict(name="Americans (2nd Armored Division, Combat Command B)", color="#24528a", light="#5676ba", dark="#123462"),
               british=dict(name="British (29th Armoured Brigade)", color="#527243", light="#708150", dark="#334720"),
               german=dict(name="Germans (2nd Panzer and Panzer Lehr)", color="#a63627", light="#ba5548", dark="#692319")),
    sound=dict(kit=dict(american="us", british="uk", german="de")),
    features=features, units=units, events=events, outcome=outcome, sources=sources,
)
(HERE / "battle.json").write_text(json.dumps(battle, indent=1))
print(len(units), "units,", len(events), "chapters,", len(features), "features")
