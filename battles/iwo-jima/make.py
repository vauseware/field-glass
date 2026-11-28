# Builds battles/iwo-jima/battle.json and the 1945 coast in terrain.json. Run from the repo root:
# python3 battles/iwo-jima/make.py
# Local metres from 24.7643N 141.3051E (x east, y north). The 5 km square holds Mount Suribachi and Tobiishi Point, the
# neck the 28th Marines crossed, the seven landing beaches from Green to Blue 2, Airfield No. 1, the Rock Quarry and the
# East Boat Basin, and the south ends of Airfield No. 2's runways. Places are the research note's (issue #101): the
# beaches, lines and airfields read off Closing In's maps and georeferenced to the surface model, within 100 to 150 m,
# so anything placed from them is labelled "about here". Times are the record's, on UTC+9; no source read names the zone.
import json, math, re
import datetime as dt
HERE = "battles/iwo-jima/"
LAT0, LON0 = 24.7643, 141.3051
KX, KY = 111320 * math.cos(math.radians(LAT0)), 111320  # tools/fetch_terrain.py's metres per degree
def M(lat, lon): return (round((lon - LON0) * KX), round((lat - LAT0) * KY))
HALF_EXTENT = 2500

# ---- terrain: the 1945 coast ----
# The island has risen since 1945 and the modern coast lies 60 to 150 m outside the 1945 one along the beaches [note
# §1.5]. The 1945 island is the outline traced from Closing In's "VAC Front Lines D-Day" map [note §1.5]. Every cell
# outside it that the surface model has as land is lowered to the sea; their own heights are kept in terrain.json under
# "dsm", so a rerun starts again from them. Where the traced coast falls outside the modern one, the sea stays sea.
COAST_1945 = [M(*ll) for ll in [
    (24.74562, 141.28610), (24.74563, 141.28580), (24.74670, 141.28478), (24.74806, 141.28502), (24.74880, 141.28474), (24.75007, 141.28478),
    (24.75063, 141.28419), (24.75118, 141.28421), (24.75163, 141.28452), (24.75236, 141.28424), (24.75254, 141.28455), (24.75381, 141.28469),
    (24.75506, 141.28553), (24.75552, 141.28564), (24.75609, 141.28641), (24.75634, 141.28742), (24.75694, 141.28874), (24.75779, 141.28942),
    (24.75834, 141.28943), (24.75924, 141.28986), (24.76115, 141.28992), (24.76160, 141.29033), (24.76223, 141.29055), (24.76468, 141.29092),
    (24.76603, 141.29146), (24.76738, 141.29230), (24.77027, 141.29349), (24.77317, 141.29398), (24.77416, 141.29441), (24.77716, 141.29469),
    (24.77779, 141.29491), (24.77888, 141.29494), (24.77989, 141.29467), (24.78362, 141.29478), (24.78453, 141.29501), (24.78542, 141.29564),
    (24.78633, 141.29576), (24.78696, 141.29628), (24.78732, 141.29629), (24.78821, 141.29732), (24.78857, 141.29743), (24.78918, 141.29835),
    (24.79021, 141.29924), (24.79038, 141.29964), (24.79036, 141.30044), (24.79132, 141.30248), (24.79194, 141.30310), (24.79290, 141.30473),
    (24.79353, 141.30525), (24.79375, 141.30571), (24.79493, 141.30574), (24.79511, 141.30595), (24.79547, 141.30596), (24.79582, 141.30647),
    (24.79610, 141.30638), (24.79664, 141.30659), (24.79707, 141.30751), (24.79788, 141.30783), (24.79841, 141.30855), (24.79895, 141.30887),
    (24.79941, 141.30868), (24.80021, 141.30971), (24.80111, 141.31014), (24.80169, 141.31070), (24.80168, 141.31110), (24.80203, 141.31152),
    (24.80184, 141.31191), (24.80278, 141.31249), (24.80353, 141.31357), (24.80334, 141.31386), (24.80378, 141.31468), (24.80367, 141.31548),
    (24.80393, 141.31609), (24.80383, 141.31628), (24.80400, 141.31699), (24.80495, 141.31902), (24.80502, 141.31973), (24.80594, 141.32121),
    (24.80649, 141.32133), (24.80686, 141.32084), (24.80714, 141.32074), (24.80759, 141.32096), (24.80895, 141.32100), (24.80913, 141.32120),
    (24.80972, 141.32127), (24.80971, 141.32167), (24.80934, 141.32206), (24.80947, 141.32232), (24.80979, 141.32237), (24.80986, 141.32298),
    (24.80976, 141.32348), (24.80939, 141.32387), (24.80965, 141.32448), (24.80963, 141.32498), (24.80921, 141.32572), (24.80870, 141.32585),
    (24.80869, 141.32646), (24.80830, 141.32725), (24.80929, 141.32788), (24.80919, 141.32848), (24.80835, 141.32895), (24.80824, 141.32995),
    (24.80791, 141.33040), (24.80600, 141.33044), (24.80507, 141.33092), (24.80391, 141.33204), (24.80389, 141.33274), (24.80356, 141.33308),
    (24.80320, 141.33317), (24.80296, 141.33371), (24.80231, 141.33420), (24.80197, 141.33504), (24.80151, 141.33533), (24.80059, 141.33540),
    (24.79873, 141.33715), (24.79772, 141.33762), (24.79734, 141.33801), (24.79670, 141.33820), (24.79605, 141.33878), (24.79449, 141.33934),
    (24.79393, 141.34002), (24.79300, 141.34050), (24.79227, 141.34058), (24.79172, 141.34096), (24.79145, 141.34095), (24.79033, 141.34182),
    (24.78970, 141.34171), (24.78898, 141.34108), (24.78716, 141.34113), (24.78679, 141.34122), (24.78586, 141.34200), (24.78559, 141.34189),
    (24.78532, 141.34208), (24.78459, 141.34206), (24.78405, 141.34174), (24.78341, 141.34172), (24.78150, 141.34187), (24.78021, 141.34233),
    (24.77921, 141.34230), (24.77893, 141.34260), (24.77810, 141.34287), (24.77746, 141.34286), (24.77715, 141.34250), (24.77717, 141.34199),
    (24.77650, 141.34122), (24.77604, 141.34131), (24.77578, 141.34080), (24.77523, 141.34088), (24.77479, 141.34047), (24.77420, 141.34030),
    (24.77412, 141.34000), (24.77367, 141.33959), (24.77368, 141.33918), (24.77341, 141.33898), (24.77351, 141.33858), (24.77325, 141.33837),
    (24.77325, 141.33807), (24.77148, 141.33601), (24.77158, 141.33571), (24.77118, 141.33525), (24.77055, 141.33493), (24.76980, 141.33386),
    (24.76972, 141.33355), (24.77000, 141.33316), (24.76982, 141.33295), (24.76983, 141.33255), (24.76920, 141.33213), (24.76923, 141.33113),
    (24.76888, 141.33032), (24.76954, 141.32963), (24.76954, 141.32943), (24.76991, 141.32924), (24.76965, 141.32883), (24.76974, 141.32864),
    (24.76957, 141.32843), (24.76958, 141.32803), (24.77006, 141.32704), (24.77018, 141.32554), (24.76997, 141.32478), (24.76951, 141.32527),
    (24.76939, 141.32431), (24.76898, 141.32455), (24.76857, 141.32419), (24.76872, 141.32374), (24.76927, 141.32376), (24.76960, 141.32332),
    (24.76915, 141.32290), (24.76957, 141.32071), (24.76932, 141.31950), (24.76813, 141.31801), (24.76767, 141.31809), (24.76675, 141.31691),
    (24.76666, 141.31651), (24.76446, 141.31364), (24.76368, 141.31191), (24.76094, 141.30822), (24.75998, 141.30638), (24.75875, 141.30474),
    (24.75833, 141.30323), (24.75665, 141.30117), (24.75658, 141.30037), (24.75597, 141.29915), (24.75447, 141.29710), (24.75326, 141.29435),
    (24.75293, 141.29294), (24.75190, 141.29206), (24.75145, 141.29204), (24.75127, 141.29184), (24.75054, 141.29202), (24.75040, 141.29216),
    (24.75030, 141.29216), (24.75008, 141.29190), (24.74954, 141.29189), (24.74892, 141.29097), (24.74870, 141.29091), (24.74839, 141.29025),
    (24.74816, 141.29049), (24.74835, 141.29010), (24.74818, 141.28979), (24.74743, 141.28872), (24.74715, 141.28881), (24.74720, 141.28856),
    (24.74613, 141.28752), (24.74597, 141.28662)]]
def inside(p, poly=COAST_1945):  # even-odd point in polygon
    x, y = p; c = False
    for (x1, y1), (x2, y2) in zip(poly, poly[1:] + poly[:1]):
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1): c = not c
    return c
WATER = 0.05
T = json.load(open(HERE + "terrain.json"))
COLS, SP = T["cols"], T["spacing"]; HALF = COLS * SP / 2
assert abs(HALF - HALF_EXTENT) < 10, "terrain.json is not the battle's extent"
for i, v in T.pop("dsm", []): T["z"][i] = v
changed = []
for r in range(COLS):
    for c in range(COLS):
        i = r * COLS + c; v = T["z"][i]
        if v <= WATER: continue
        if not inside((c * SP - HALF + SP / 2, HALF - r * SP - SP / 2)): changed.append([i, v]); T["z"][i] = -1.0
        elif v < 0.1: changed.append([i, v]); T["z"][i] = 0.1
T["dsm"] = changed
json.dump(T, open(HERE + "terrain.json", "w"), separators=(",", ":"))
def z(x, y):
    c, r = int((x + HALF) / SP), int((HALF - y) / SP)
    return T["z"][r * COLS + c] if 0 <= c < COLS and 0 <= r < COLS else -1
def dry(p): return z(*p) > WATER and inside(p)

# ---- the clock: the record's times on UTC+9, 19 to 23 February 1945 ----
T0 = dt.datetime(1945, 2, 19)
def D(day, hm): return f"1945-02-{day} {hm}"
def sec(t): return (dt.datetime.strptime(t, "%Y-%m-%d %H:%M:%S" if t.count(":") == 2 else "%Y-%m-%d %H:%M") - T0).total_seconds()
def fmt(s): s = round(s); return (T0 + dt.timedelta(seconds=s)).strftime("%Y-%m-%d %H:%M" + (":%S" if s % 60 else ""))
def plus(t, mins): return fmt(sec(t) + mins * 60)
START, END = D(19, "06:40"), D(23, "14:00")

# ---- places (WGS84) from the note's anchor table (§1.3) and lines (§1.4) ----
PLACES = {
    'summit': (24.75049, 141.28903), 'tobiishi': (24.74576, 141.28621), 'ne_foot': (24.75018, 141.29185),
    'green_sw': (24.75338, 141.29461), 'green_red1': (24.75552, 141.29806), 'red1_red2': (24.75704, 141.30205),
    'red2_yel1': (24.75939, 141.30540), 'yel1_yel2': (24.76172, 141.30953), 'yel2_blue1': (24.76366, 141.31275),
    'blue1_blue2': (24.76601, 141.31621), 'blue2_ne': (24.76898, 141.31936), 'quarry': (24.77050, 141.32194),
    'boat_basin': (24.76971, 141.32422), 'west_1028': (24.76216, 141.29090),
}
P = {k: M(*v) for k, v in PLACES.items()}
def line(*ll): return [M(*p) for p in ll]
DDAY = line((24.76295, 141.29092), (24.76379, 141.29262), (24.76512, 141.29432), (24.76554, 141.29568), (24.76471, 141.29833), (24.76419, 141.30099),
            (24.76392, 141.30232), (24.76501, 141.30503), (24.76678, 141.30708), (24.76871, 141.30915), (24.76999, 141.31249), (24.77146, 141.31595),
            (24.77195, 141.31827), (24.77181, 141.32027), (24.77068, 141.32194))  # VAC's line at dark on D-day, west coast to the Quarry
NECK = line((24.75307, 141.29274), (24.75411, 141.29097), (24.75532, 141.29000), (24.75716, 141.28945), (24.75806, 141.28958), (24.75987, 141.29013),
            (24.76213, 141.29090))  # the 28th's line at dark on D-day, beach to west coast, facing Suribachi
LINE_D1 = line((24.75632, 141.28755), (24.75434, 141.28816), (24.75307, 141.28996), (24.75286, 141.29281))  # D+1, west coast to beach
LINE_D2 = line((24.75217, 141.28459), (24.75283, 141.28762), (24.75206, 141.28940), (24.75067, 141.29006), (24.74894, 141.29011), (24.74830, 141.29030))
LINE_D3W = line((24.75054, 141.28434), (24.74970, 141.28522), (24.74742, 141.28525), (24.74667, 141.28593), (24.74602, 141.28642))
BDY_5_4 = line((24.75942, 141.30536), (24.76200, 141.30393), (24.76386, 141.30228), (24.76634, 141.30135), (24.76935, 141.30114), (24.77235, 141.30153), (24.77478, 141.30260))
AF1 = [line((24.76215, 141.29849), (24.76853, 141.30716)), line((24.77109, 141.30107), (24.76356, 141.30263))]
AF2 = [line((24.77693, 141.30788), (24.78346, 141.32061)), line((24.77999, 141.31349), (24.77963, 141.32100))]
BEACHES = [("GREEN", 'green_sw', 'green_red1'), ("RED 1", 'green_red1', 'red1_red2'), ("RED 2", 'red1_red2', 'red2_yel1'), ("YELLOW 1", 'red2_yel1', 'yel1_yel2'),
           ("YELLOW 2", 'yel1_yel2', 'yel2_blue1'), ("BLUE 1", 'yel2_blue1', 'blue1_blue2'), ("BLUE 2", 'blue1_blue2', 'blue2_ne')]

# ---- geometry helpers ----
def heading(a, b): return round(math.degrees(math.atan2(b[0] - a[0], b[1] - a[1])) % 360)
def off(p, dx, dy): return (p[0] + dx, p[1] + dy)
def towards(p, h, d): return (p[0] + d * math.sin(math.radians(h)), p[1] + d * math.cos(math.radians(h)))
def at_frac(pts, f):  # the point a fraction f of the way along a polyline
    L = [math.dist(a, b) for a, b in zip(pts, pts[1:])]; s = f * sum(L)
    for (a, b), l in zip(zip(pts, pts[1:]), L):
        if s <= l or l == L[-1]: g = min(1, s / l if l else 0); return (a[0] + (b[0] - a[0]) * g, a[1] + (b[1] - a[1]) * g)
        s -= l
    return pts[-1]
def beach(name):  # the beach's ends on the 1945 coast, its middle, the seaward normal, and the run-in heading
    _, a, b = next(x for x in BEACHES if x[0] == name); A, B = P[a], P[b]
    L = math.dist(A, B); n = ((B[1] - A[1]) / L, -(B[0] - A[0]) / L)  # to the right of south-west to north-east: out to sea
    return A, B, ((A[0] + B[0]) / 2, (A[1] + B[1]) / 2), n, heading((0, 0), (-n[0], -n[1]))
def ashore(name, f, depth):  # a point a fraction f along a beach from its south-west end, `depth` metres inland
    A, B, _, n, _ = beach(name); p = (A[0] + (B[0] - A[0]) * f, A[1] + (B[1] - A[1]) * f)
    return (round(p[0] - n[0] * depth), round(p[1] - n[1] * depth))
def onland(p, toward):  # p, or the first point on the way to `toward` that is dry
    for k in range(0, 41):
        q = (p[0] + (toward[0] - p[0]) * k / 40, p[1] + (toward[1] - p[1]) * k / 40)
        if dry(q) and all(dry(off(q, dx, dy)) for dx, dy in ((40, 0), (-40, 0), (0, 40), (0, -40))): return (round(q[0]), round(q[1]))
    raise AssertionError(("no dry ground between", p, toward))
SUMMIT = P['summit']; INLAND = (-200, 200)  # a point well inside the island, to pull a place off the water's edge
def land(p): return onland(p, SUMMIT if math.dist(p, SUMMIT) < 700 else INLAND)  # a place for a unit: off the water's edge

# ---- features ----
features = []
def label(name, p, **kw): p = land(p); features.append(dict(name=name, at=[round(p[0]), round(p[1])], **kw))
for i, rw in enumerate(AF1): features.append(dict(type="road", name="Airfield No. 1" if i == 0 else "", pts=[list(p) for p in rw]))
for i, rw in enumerate(AF2): features.append(dict(type="road", name="Airfield No. 2" if i == 0 else "", pts=[[round(x), round(y)] for x, y in rw]))
label("AIRFIELD No. 1", off(at_frac(AF1[0], 0.62), -150, 40), rot=90 - heading(*AF1[0]))
label("AIRFIELD No. 2", off(at_frac(AF2[1], 0.3), 0, -90), rot=0)
label("MOUNT SURIBACHI", towards(SUMMIT, 255, 330))
label("Tobiishi Point", onland(P['tobiishi'], SUMMIT))
label("Rock Quarry", onland(off(P['quarry'], -40, 60), INLAND))
label("East Boat Basin, about here", onland(off(P['boat_basin'], -60, 130), INLAND))
for name, *_ in BEACHES:  # each beach's name on the sand until the first waves are over it [note §1.5]
    label(name, ashore(name, 0.5, 45), until=D(19, "09:20"), rot=90 - heading(beach(name)[0], beach(name)[1]))

# ---- order of battle: (id, side, short, name, commander, type, strength, extra) ----
# A battalion is drawn at 900 [note §2.1, INF]; the 21st Marines as one unit of 2,700; the garrisons hidden [note §2.2].
LOOSE = dict(loose=True)
OOB = [
    # 5th Marine Division, Maj. Gen. Keller E. Rockey
    ("b128", "us", "1/28", "1st Battalion, 28th Marines (LT-128)", "Lt. Col. Jackson B. Butterfield", "infantry", 900, {}),
    ("b228", "us", "2/28", "2d Battalion, 28th Marines (LT-228)", "Lt. Col. Chandler W. Johnson", "infantry", 900, {}),
    ("b328", "us", "3/28", "3d Battalion, 28th Marines (LT-328)", "Lt. Col. Charles E. Shepard Jr.", "infantry", 900, {}),
    ("schrier", "us", "Schrier", "3d Platoon (reinforced), Company E, 2d Battalion, 28th Marines: the 40-man patrol", "1st Lt. Harold G. Schrier", "infantry", 40, LOOSE),
    ("c5tk", "us", "C/5 Tanks", "Company C, 5th Tank Battalion: seven tanks with the 28th Marines on 21 February", "", "armor", 7, {}),
    ("b127", "us", "1/27", "1st Battalion, 27th Marines", "Lt. Col. John A. Butler", "infantry", 900, {}),
    ("b227", "us", "2/27", "2d Battalion, 27th Marines", "Maj. John W. Antonelli", "infantry", 900, {}),
    ("b327", "us", "3/27", "3d Battalion, 27th Marines", "Lt. Col. Donn J. Robertson", "infantry", 900, {}),
    ("b126", "us", "1/26", "1st Battalion, 26th Marines", "Col. Chester B. Graham, regiment", "infantry", 900, {}),
    ("b226", "us", "2/26", "2d Battalion, 26th Marines", "Col. Chester B. Graham, regiment", "infantry", 900, {}),
    ("b326", "us", "3/26", "3d Battalion, 26th Marines", "Col. Chester B. Graham, regiment", "infantry", 900, {}),
    ("art13", "us", "13th Marines", "13th Marines (artillery), 105 mm batteries (drawn as twelve howitzers)", "Col. James D. Waller", "artillery", 180, dict(guns=12)),
    # 4th Marine Division, Maj. Gen. Clifton B. Cates
    ("b123", "us", "1/23", "1st Battalion, 23d Marines", "Lt. Col. Ralph Haas (killed the night of D-day)", "infantry", 900, {}),
    ("b223", "us", "2/23", "2d Battalion, 23d Marines", "Maj. Robert H. Davidson", "infantry", 900, {}),
    ("b125", "us", "1/25", "1st Battalion, 25th Marines", "Lt. Col. Hollis W. Mustain", "infantry", 900, {}),
    ("b325", "us", "3/25", "3d Battalion, 25th Marines", "Lt. Col. Justice M. Chambers (wounded 22 February), then Capt. James Headley", "infantry", 900, {}),
    ("b124", "us", "1/24", "1st Battalion, 24th Marines", "Col. Walter I. Jordan, regiment", "infantry", 900, {}),
    ("b224", "us", "2/24", "2d Battalion, 24th Marines", "Col. Walter I. Jordan, regiment", "infantry", 900, {}),
    ("b324", "us", "3/24", "3d Battalion, 24th Marines", "Col. Walter I. Jordan, regiment", "infantry", 900, {}),
    ("art14", "us", "14th Marines", "14th Marines (artillery), batteries ashore (drawn as twelve howitzers)", "Col. Louis G. DeHaven", "artillery", 180, dict(guns=12)),
    # 3d Marine Division
    ("r21", "us", "21st Marines", "21st Marines, 3d Marine Division, attached to the 4th Marine Division (drawn as 2,700)", "Col. Hartnoll J. Withers", "infantry", 2700, {}),
    # Navy
    ("lst779", "us", "LST 779", "USS LST-779, beached near the base of the volcano", "", "ship", 1, dict(length=100)),
    # Japanese: the record shows them as fire; the garrisons stay underground [note §2.2]
    ("jsuri", "japan", "Suribachi garrison", "Mount Suribachi's garrison: the 312th Independent Infantry Battalion with naval troops and guns, about 2,000", "Col. Kanehiko Atsuchi (killed 20 February)", "infantry", 2000, {}),
    ("j309", "japan", "309th Battalion", "309th Independent Infantry Battalion and a Naval Land Force unit, the southern sector (drawn as 800)", "", "infantry", 800, {}),
    ("j145", "japan", "1/145", "1st Battalion, 145th Infantry Regiment, north-east of Airfield No. 1 (drawn as 800)", "", "infantry", 800, {}),
    ("jinf", "japan", "Infiltrators", "Japanese infiltrators from Suribachi's caves at dawn on 22 February (numbers not recorded; drawn as 40)", "", "infantry", 40, LOOSE),
]
BASE = {row[0]: row for row in OOB}

# ---- movement ----
KEYS = {}
def K(t, p, **kw): return dict(t=t, x=round(p[0]), y=round(p[1]), **kw)
def carried(id, f): return next((k[f] for k in reversed(KEYS.get(id, [])) if f in k), None)
def keys(id, ks):  # every leg starts where the unit stands, unless it is coming out of hiding
    have = KEYS.setdefault(id, [])
    if have and ks:
        a, b = have[-1], ks[0]
        assert sec(b["t"]) >= sec(a["t"]), (id, a["t"], b["t"], "a key before the last one")
        assert carried(id, "state") == "hidden" or (a["x"], a["y"]) == (b["x"], b["y"]), (id, a["t"], b["t"], "a leg must start where the unit stands")
        if a["t"] == b["t"]: a.update({k: v for k, v in b.items() if k != "t"}); ks = ks[1:]
    have += ks
def appear(id, t, p, h, state="line", **kw): keys(id, [K(t, p, h=h, state=state, **kw)])
def last(id): k = KEYS[id][-1]; return (k["x"], k["y"])
def hold_until(id, t0):  # stand until the minute before t0, then turn and go
    if sec(t0) - sec(KEYS[id][-1]["t"]) > 120: keys(id, [K(plus(t0, -1), last(id))])
def at(id, t, **kw): hold_until(id, t); keys(id, [K(t, last(id), **kw)])  # a change in place
def go(id, t0, t1, pts, h=None, state="line", moving="column"):  # from where it stands along pts, arriving at t1; legs under 3 h
    hold_until(id, t0)
    pts = [last(id)] + [tuple(p) if BASE[id][5] == "ship" else land(p) for p in pts]; d = [0]
    for a, b in zip(pts, pts[1:]): d.append(d[-1] + math.dist(a, b))
    n = max(1, math.ceil((sec(t1) - sec(t0)) / 9000))  # a straight leg is split so none runs three hours
    ts = [sec(t0) + (sec(t1) - sec(t0)) * k / n for k in range(n + 1)]
    out = []
    for i, p in enumerate(pts):
        if i: out.append((sec(t0) + (sec(t1) - sec(t0)) * d[i] / d[-1], p))
    for s in ts[1:-1]:
        f = (s - sec(t0)) / (sec(t1) - sec(t0)); out.append((s, at_frac(pts, f)))
    out.sort()
    ks = [K(t0, pts[0], state=moving)]
    for s, p in out:
        prev = (ks[-1]["x"], ks[-1]["y"]); ks.append(K(fmt(s), p, h=heading(prev, p) if math.dist(prev, p) > 1 else carried(id, "h")))
    ks[-1]["state"] = state
    if h is not None: ks[-1]["h"] = h
    keys(id, ks)
def fire(id, t0, t1, state="line"): at(id, t0, state="firing"); at(id, t1, state=state)
LOSS = {}  # id: [(t0, t1, men)], losses falling evenly over each span
def lose(id, t0, t1, n): LOSS.setdefault(id, []).append((t0, t1, n))
for id in BASE: appear(id, START, (0, 0), 0, state="hidden")

TINTS = []

# ---- strengths: each unit's losses fall evenly over their span ----
def pose(id, t):
    ks = KEYS[id]; a = max((k for k in ks if sec(k["t"]) <= sec(t)), key=lambda k: sec(k["t"])); b = next((k for k in ks if sec(k["t"]) > sec(t)), None)
    if b is None: return (a["x"], a["y"])
    f = (sec(t) - sec(a["t"])) / (sec(b["t"]) - sec(a["t"])); return (a["x"] + f * (b["x"] - a["x"]), a["y"] + f * (b["y"] - a["y"]))
def state_at(id, t): return next((k["state"] for k in reversed(KEYS[id]) if sec(k["t"]) <= sec(t) and "state" in k), None)
def curve(pts, base):
    def f(s):
        if s < pts[0][0]: return base
        on = [(a, b) for a, b in zip(pts, pts[1:]) if a[0] <= s <= b[0]]
        if not on: return pts[-1][1]
        (s0, v0), (s1, v1) = on[-1]
        return v1 if s1 == s0 else round(v0 + (s - s0) / (s1 - s0) * (v1 - v0))
    return f
for id in KEYS: KEYS[id].sort(key=lambda k: sec(k["t"]))
for id, spans in LOSS.items():
    spans = sorted(spans, key=lambda s: sec(s[0])); cur, pts = BASE[id][6], []
    for t0, t1, n in spans:
        assert state_at(id, t0) not in (None, "hidden") and state_at(id, t1) not in (None, "hidden"), (id, t0, t1, "losses while off the map")
        pts += [(sec(t0), cur), (sec(t1), cur - n)]; cur -= n
    assert cur >= 0, (id, cur)
    s_at = curve(pts, BASE[id][6]); have = {k["t"] for k in KEYS[id]}
    for s, _ in pts:
        t = fmt(s)
        if t not in have: KEYS[id].append(K(t, pose(id, t))); have.add(t)
    KEYS[id].sort(key=lambda k: sec(k["t"]))
    for k in KEYS[id]: k["strength"] = s_at(sec(k["t"]))
def strength(id, t): return next((k["strength"] for k in reversed(KEYS[id]) if sec(k["t"]) <= sec(t) and "strength" in k), BASE[id][6])
assert set(KEYS) == set(BASE), set(KEYS) ^ set(BASE)
for id in KEYS:
    if carried(id, "state") != "hidden" and sec(KEYS[id][-1]["t"]) < sec(END): KEYS[id].append(K(END, last(id)))
    elif carried(id, "state") == "hidden" and sec(KEYS[id][-1]["t"]) < sec(END): KEYS[id].append(K(END, last(id)))

# ---- assemble and check ----
TOP = {"infantry": 6, "artillery": 6, "armor": 20, "ship": 25}  # km/h, the fastest any leg may go
units = []
for id, side, short, name, commander, type, strength0, extra in OOB:
    ks, state, h = KEYS[id], None, None
    for a, b in zip(ks, ks[1:]):
        state, h = a.get("state", state), a.get("h", h)
        assert sec(b["t"]) > sec(a["t"]), (id, a["t"], b["t"])
        if state == "hidden": continue
        moved = (a["x"], a["y"]) != (b["x"], b["y"])
        assert not (moved and sec(b["t"]) - sec(a["t"]) > 3 * 3600), (id, a["t"], b["t"], "a moving leg over three hours")
        kmh = math.dist((a["x"], a["y"]), (b["x"], b["y"])) / (sec(b["t"]) - sec(a["t"])) * 3.6
        assert kmh <= TOP[type], (id, a["t"], b["t"], f"{kmh:.1f} km/h")
        for s in range(int(sec(a["t"])), int(sec(b["t"])) + 1, 60):
            f = (s - sec(a["t"])) / (sec(b["t"]) - sec(a["t"])); q = (a["x"] + f * (b["x"] - a["x"]), a["y"] + f * (b["y"] - a["y"]))
            assert dry(q) != (type == "ship"), (id, fmt(s), q, "a ship aground" if type == "ship" else "in the water")
    for k in ks: assert max(abs(k["x"]), abs(k["y"])) < HALF_EXTENT, (id, k["t"], "off the map")
    units.append(dict(id=id, side=side, name=name, short=short, commander=commander, type=type, strength=strength0, keys=ks, **extra))
for f in features:
    if "at" in f and "type" not in f:
        assert max(map(abs, f["at"])) < HALF_EXTENT - 100 and dry(f["at"]), (f.get("name"), f["at"], "a label off the map or in the water")
    if f.get("type") == "cave":
        for m in f["mouths"]: assert dry(m[:2]), (f["name"], m, "a cave mouth in the water")

# ---- chapters: (time, title, text, camera centre, metres across, playback speed, when) ----
# `when` holds the clock time a source records. Times are the record's, on UTC+9 [note, clock convention].
NECK_MID = at_frac(NECK, 0.5)
CHAPTERS = [
    (D(19, "06:40"), "The bombardment", "19 February 1945. V Amphibious Corps is to land the 4th and 5th Marine Divisions abreast on the 3,000 yards of black sand under Mount Suribachi. At 06:40 the battleships, cruisers and destroyers open the heaviest bombardment before an H-hour of the war. Atsuchi's 2,000 soldiers and sailors on Suribachi, and the rest of Kuribayashi's garrison, are underground and not on the map.",
     (-300, -700), 3600, 300, "06:40"),
]
events = [dict(t=t, title=a, text=b, at=[round(at_[0]), round(at_[1])], view=v, speed=s, **({"when": w} if w else {})) for t, a, b, at_, v, s, w in CHAPTERS]
for e in events:  # without `when` the card speaks the nearest hour, so it must be near the frame's clock
    s = sec(e["t"]) % 86400; hh = [n % 12 or 12 for n in (s // 3600, s // 3600 + 1)]; num = re.search(r"\d+", e.get("when", ""))
    assert not num or int(num[0]) % 12 in [h % 12 for h in hh], (e["t"], e["when"], "the card's hour is not the frame's")
    assert "when" in e or abs(s - math.floor(s / 3600 + 0.5) * 3600) <= 15 * 60, (e["t"], e["title"], "give it a when")
    assert e["speed"] in (1, 2, 5, 10, 20, 30, 60, 120, 300, 600, 1800, 3600, 7200), (e["title"], e["speed"])
    assert max(map(abs, e["at"])) + e["view"] / 4 < HALF_EXTENT + 1000, (e["title"], "a frame off the map")
assert [sec(e["t"]) for e in events] == sorted(sec(e["t"]) for e in events)

OUTCOME = {"result": "The 28th Marines took Mount Suribachi on 23 February; the battle for Iwo Jima went on until late March", "losses": [
    ["us", "2,420 in V Amphibious Corps on D-day: 501 killed, 1,755 wounded, 47 dead of wounds, 18 missing and 99 combat fatigue. The 28th Marines lost nearly 400 crossing the neck on D-day and 519 more from 20 to 23 February. 3/25 lost 22 officers and 500 men at the Quarry on D-day."],
    ["japan", "Most of Atsuchi's 2,000 on Suribachi were killed by 23 February; Atsuchi himself on the 20th. Their number is not recorded."]],
    "note": "The garrisons fought from caves and tunnels and are drawn as the cave mouths they fired from, not as counters. Times are the record's; no source read names the zone, and the replay takes them as UTC+9. The fight for the rest of the island, off this map, lasted until 26 March."}
SOURCES = [
    "Joseph H. Alexander, <i>Closing In: Marines in the Seizure of Iwo Jima</i> (Marines in World War II Commemorative Series, USMC History and Museums Division, 1994), read in its <a href='https://github.com/GITenberg/Closing-In-Marines-in-the-Seizure-of-Iwo-Jima_49080' target='_blank'>Project Gutenberg text</a>: the plan, the landing, the guns at 10:00, the neck, the reserves, Suribachi's defences and garrison, D+1 to D+4, the flags, and D-day's losses. Its maps by E. L. Wilson (Landing Plan; VAC Front Lines D-Day with the 28th's lines for D+1 to D+3; Japanese Defense Sectors) were georeferenced to the ground within 100 to 150 m.",
    "The 28th Marines' D-day report, transcribed in <a href='https://www.recordsofwar.com/iwojimahistory/daily/Dday.htm' target='_blank'>The Iwo Jima Operation's daily summaries</a> (recordsofwar.com), with D+3: 09:02 on Green, 10:35 at the west side, 3/28's 12:10 landing, the 15:45 attack, the D+3 attack at 08:35, the dawn infiltration and the day's losses. Read through search summaries.",
    "George W. Garand and Truman R. Strobridge, <a href='https://www.ibiblio.org/hyperwar/USMC/IV/USMC-IV-VI-5.html' target='_blank'><i>Western Pacific Operations</i></a> (History of U.S. Marine Corps Operations in World War II, vol. IV, 1971), Part VI: the D+1 and D+2 attacks, the battalions' gains and losses on 21 February, C Company's seven tanks, the 21st Marines' landing, the 519 casualties. Read through search summaries.",
    "Whitman S. Bartley, <a href='https://www.ibiblio.org/hyperwar/USMC/USMC-M-IwoJima/index.html' target='_blank'><i>Iwo Jima: Amphibious Epic</i></a> (1954), and the Naval History and Heritage Command's <a href='https://www.history.navy.mil/about-us/leadership/director/directors-corner/h-grams/h-gram-042/h-042-1.html' target='_blank'>H-Gram 042</a>: the bombardment at 06:40, the Japanese strength, the patrols of 23 February. Read through search summaries.",
    "Terrain: " + T["source"] + ", 30 m. A surface model of 2010 to 2015. The island has risen since 1945; the coast is drawn where the 1945 map puts it, and the land the sea has given up since is drawn as sea. Heights near the coast are today's.",
    "Placed by inference, not from the sources: every cave mouth (no source read places a single one); the beaches' landing craft counts and forming-up times; the reserves' and artillery's landing times and beaches; the other regiments' positions after D-day, from the yards they gained; battalion strengths of 900; the dawn infiltrators' number. 3/27's beach is Red 2 here; Closing In says Blue.",
]
battle = dict(
    id="iwo-jima", name="Iwo Jima", date="1945-02-19", dateText="19 to 23 February 1945", place="Iwo Jima, Volcano Islands, Japan",
    origin=dict(lat=LAT0, lon=LON0), extent=2 * HALF_EXTENT, start=START, end=END, sunrise="06:06", sunset="17:31", speed=120, lapse=3600, menPerDot=10,
    water=WATER, terrainExaggeration=1.5, contourInterval=5, trees=dict(density=0), wind=dict(x=0.6, y=0.3),
    view=dict(x=-300, y=-400, width=2 * HALF_EXTENT),
    sides=dict(us=dict(name="Americans (V Amphibious Corps: the 4th and 5th Marine Divisions, with the 3d Division's 21st Marines)", color="#3a5f9e", light="#7d9bd0", dark="#1d3561"),
               japan=dict(name="Japanese (Lt. Gen. Kuribayashi's garrison; Col. Atsuchi on Suribachi)", color="#b8322a", light="#de5d50", dark="#5c1712")),
    features=features, units=units, events=events, tints=TINTS, outcome=OUTCOME, sources=SOURCES,
)
json.dump(battle, open(HERE + "battle.json", "w"), indent=1, ensure_ascii=False)
print(len(units), "units,", len(events), "chapters,", len(features), "features,", len(changed), "cells changed to the 1945 coast")
for e in events:  # which units each chapter's frame holds at its moment
    r = e["view"] / 2; inside_ = [u["id"] for u in units if state_at(u["id"], e["t"]) not in (None, "hidden") and abs(pose(u["id"], e["t"])[0] - e["at"][0]) <= r and abs(pose(u["id"], e["t"])[1] - e["at"][1]) <= r]
    print(f"{e['t']} {e['title']}: {' '.join(inside_)}")
