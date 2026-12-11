# Builds battles/iwo-jima/battle.json and the 1945 coast in terrain.json. Run from the repo root:
# python3 battles/iwo-jima/make.py
# Local metres from 24.7643N 141.3051E (x east, y north). The 5 km square holds Mount Suribachi and Tobiishi Point, the
# neck the 28th Marines crossed, the seven landing beaches from Green to Blue 2, Airfield No. 1, the Rock Quarry and the
# East Boat Basin, and the south ends of Airfield No. 2's runways. Places are the research note's (issue #101): the
# beaches and the 28th's lines read off Closing In's maps, and Airfield No. 1 and the corps' lines north of the neck
# from Bartley's map IV, each georeferenced to the surface model within 100 to 150 m. Airfield No. 2 is worse than
# 200 m and is labelled "about here". Times are the record's, on UTC+9; no source read names the zone.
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
# The corps' line at dark north of the neck, D+1 to D+4, west coast to east coast, traced from Bartley's map IV within
# about 150 m [note §1.4], and where each crosses the 5th/4th Division boundary (later 26/21) and the 23/25 boundary
# (later 21/24). The 5th Division holds the line west of the first crossing, the 23d (the 21st from 22 February)
# between the two, and the 25th (the 24th from 23 February) east of the second.
LINE_N1 = line((24.77277, 141.29443), (24.77319, 141.29760), (24.77331, 141.29921), (24.77357, 141.30232), (24.77356, 141.30430), (24.77325, 141.30605),
               (24.77262, 141.30752), (24.77155, 141.31045), (24.77118, 141.31208), (24.77195, 141.31389), (24.77285, 141.31528), (24.77351, 141.31670),
               (24.77255, 141.31945), (24.77121, 141.32006), (24.77013, 141.32022))
LINE_N2 = line((24.77842, 141.29485), (24.77845, 141.29638), (24.77844, 141.29795), (24.77817, 141.29947), (24.77787, 141.30106), (24.77758, 141.30261),
               (24.77724, 141.30517), (24.77642, 141.30668), (24.77502, 141.30710), (24.77285, 141.30768), (24.77269, 141.30950), (24.77280, 141.31098),
               (24.77315, 141.31274), (24.77380, 141.31454), (24.77474, 141.31604), (24.77552, 141.31736), (24.77481, 141.32007), (24.77321, 141.32078),
               (24.77167, 141.32089), (24.77008, 141.32130))
LINE_N3 = line((24.77842, 141.29485), (24.77845, 141.29638), (24.77844, 141.29795), (24.77829, 141.30013), (24.77800, 141.30272), (24.77780, 141.30419),
               (24.77748, 141.30571), (24.77675, 141.30705), (24.77523, 141.30784), (24.77392, 141.30895), (24.77317, 141.31064), (24.77332, 141.31294),
               (24.77410, 141.31454), (24.77513, 141.31593), (24.77597, 141.31748), (24.77601, 141.31897), (24.77541, 141.32039), (24.77412, 141.32126),
               (24.77176, 141.32214), (24.77036, 141.32266), (24.76989, 141.32286))
LINE_N4 = line((24.77893, 141.29476), (24.77880, 141.29762), (24.77866, 141.30043), (24.77794, 141.30528), (24.77738, 141.30672), (24.77610, 141.30765),
               (24.77391, 141.30956), (24.77339, 141.31139), (24.77545, 141.31302), (24.77648, 141.31447), (24.77712, 141.31595), (24.77734, 141.31746),
               (24.77728, 141.31928), (24.77666, 141.32220), (24.77600, 141.32369), (24.77487, 141.32493), (24.77348, 141.32520), (24.77203, 141.32512),
               (24.77090, 141.32500))
LINES_N = {20: (LINE_N1, line((24.77356, 141.30217), (24.77147, 141.31086))), 21: (LINE_N2, line((24.77734, 141.30430), (24.77277, 141.31104))),
           22: (LINE_N3, line((24.77770, 141.30461), (24.77305, 141.31112))), 23: (LINE_N4, line((24.77802, 141.30489), (24.77342, 141.31129)))}
# Airfield No. 1 from map IV, within 150 m: the main runway south-west to north-east, 1,560 m, to the 23/25 boundary, and
# the second runway from its north tip south-south-east [note §1.2, §1.4]. Airfield No. 2 from Closing In's map, worse
# than 200 m: the maps disagree [note §1.2].
AF1 = [line((24.76255, 141.29809), (24.77073, 141.31062)), line((24.77327, 141.30289), (24.76555, 141.30565))]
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
def cut(pts, p):  # a polyline split at the point on it nearest p
    best = None
    for i, (a, b) in enumerate(zip(pts, pts[1:])):
        L2 = (b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2; g = max(0, min(1, ((p[0] - a[0]) * (b[0] - a[0]) + (p[1] - a[1]) * (b[1] - a[1])) / L2))
        q = (a[0] + g * (b[0] - a[0]), a[1] + g * (b[1] - a[1]))
        if best is None or math.dist(p, q) < best[0]: best = (math.dist(p, q), i, q)
    _, i, q = best
    return pts[:i + 1] + [q], [q] + pts[i + 1:]
def zone(day, z):  # a day's line north of the neck in one zone: 0 the 5th Division's, 1 the 23d's or 21st's, 2 the 25th's or 24th's
    pts, (c1, c2) = LINES_N[day]; west, rest = cut(pts, c1); mid, east = cut(rest, c2)
    return (west, mid, east)[z]
def slot(day, z, k, n, back=0):  # the k-th of n battalions spaced evenly along their zone's line, `back` metres behind it
    pts = zone(day, z); f = (k + 0.5) / n; p = at_frac(pts, f)
    face = (heading(at_frac(pts, max(0, f - 0.02)), at_frac(pts, min(1, f + 0.02))) - 90) % 360  # west to east, so the front is to the left
    return (towards(p, face + 180, back) if back else p), round(face)

# ---- features ----
features = []
def label(name, p, **kw): p = land(p); features.append(dict(name=name, at=[round(p[0]), round(p[1])], **kw))
for i, rw in enumerate(AF1): features.append(dict(type="road", name="Airfield No. 1" if i == 0 else "", pts=[list(p) for p in rw]))
for i, rw in enumerate(AF2): features.append(dict(type="road", name="Airfield No. 2" if i == 0 else "", pts=[[round(x), round(y)] for x, y in rw]))
label("AIRFIELD No. 1", off(at_frac(AF1[0], 0.4), 70, -90), rot=90 - heading(*AF1[0]))
label("AIRFIELD No. 2, about here", off(at_frac(AF2[1], 0.3), 0, -90), rot=0)
label("MOUNT SURIBACHI", towards(SUMMIT, 255, 330))
label("Tobiishi Point", onland(P['tobiishi'], SUMMIT))
label("Rock Quarry", onland(off(P['quarry'], -40, 60), INLAND))
label("East Boat Basin, about here", onland(off(P['boat_basin'], -60, 130), INLAND))
for name, *_ in BEACHES:  # each beach's name on the sand until the first waves are over it [note §1.5]
    label(name, ashore(name, 0.5, 45), until=D(19, "09:20"), rot=90 - heading(beach(name)[0], beach(name)[1]))

# ---- order of battle: (id, side, short, name, commander, type, strength, extra) ----
# A battalion is drawn at 918, the table of organization F-100's 37 officers and 881 men: no source gives a landing
# strength [note §2.1; GS App. F]. The 21st Marines are one unit of three such battalions, 2,754. The garrisons stay
# hidden [note §2.2].
BN = 918
LOOSE = dict(loose=True)
OOB = [
    # 5th Marine Division, Maj. Gen. Keller E. Rockey
    ("b128", "us", "1/28", "1st Battalion, 28th Marines (LT-128)", "Lt. Col. Jackson B. Butterfield", "infantry", BN, {}),
    ("b228", "us", "2/28", "2d Battalion, 28th Marines (LT-228)", "Lt. Col. Chandler W. Johnson", "infantry", BN, {}),
    ("b328", "us", "3/28", "3d Battalion, 28th Marines (LT-328)", "Lt. Col. Charles E. Shepard Jr.", "infantry", BN, {}),
    ("schrier", "us", "Schrier", "3d Platoon (reinforced), Company E, 2d Battalion, 28th Marines: the 40-man patrol", "1st Lt. Harold G. Schrier", "infantry", 40, LOOSE),
    ("c5tk", "us", "C/5 Tanks", "Company C, 5th Tank Battalion: seven tanks with the 28th Marines on 21 February", "", "armor", 7, {}),
    ("b127", "us", "1/27", "1st Battalion, 27th Marines", "Lt. Col. John A. Butler", "infantry", BN, {}),
    ("b227", "us", "2/27", "2d Battalion, 27th Marines", "Maj. John W. Antonelli", "infantry", BN, {}),
    ("b327", "us", "3/27", "3d Battalion, 27th Marines", "Lt. Col. Donn J. Robertson", "infantry", BN, {}),
    ("b126", "us", "1/26", "1st Battalion, 26th Marines", "Lt. Col. Daniel C. Pollock", "infantry", BN, {}),
    ("b226", "us", "2/26", "2d Battalion, 26th Marines", "Lt. Col. Joseph P. Sayers (wounded 23 February), then Maj. Amedeo Rea", "infantry", BN, {}),
    ("b326", "us", "3/26", "3d Battalion, 26th Marines", "Lt. Col. Tom M. Trotti (killed 22 February), then Capt. Richard M. Cook", "infantry", BN, {}),
    ("art13", "us", "13th Marines", "13th Marines (artillery), 105 mm batteries (drawn as twelve howitzers)", "Col. James D. Waller", "artillery", 180, dict(guns=12)),
    # 4th Marine Division, Maj. Gen. Clifton B. Cates
    ("b123", "us", "1/23", "1st Battalion, 23d Marines", "Lt. Col. Ralph Haas (killed the night of D-day)", "infantry", BN, {}),
    ("b223", "us", "2/23", "2d Battalion, 23d Marines", "Maj. Robert H. Davidson", "infantry", BN, {}),
    ("b125", "us", "1/25", "1st Battalion, 25th Marines", "Lt. Col. Hollis U. Mustain (killed 21 February), then Maj. Fenton J. Mee", "infantry", BN, {}),
    ("b325", "us", "3/25", "3d Battalion, 25th Marines", "Lt. Col. Justice M. Chambers (wounded 22 February), then Capt. James C. Headley", "infantry", BN, {}),
    ("b124", "us", "1/24", "1st Battalion, 24th Marines", "Maj. Paul S. Treitel", "infantry", BN, {}),
    ("b224", "us", "2/24", "2d Battalion, 24th Marines", "Lt. Col. Richard Rothwell", "infantry", BN, {}),
    ("b324", "us", "3/24", "3d Battalion, 24th Marines", "Lt. Col. Alexander A. Vandegrift Jr. (wounded 23 February), then Maj. Doyle A. Stout", "infantry", BN, {}),
    ("art14", "us", "14th Marines", "14th Marines (artillery): 2/14's twelve howitzers near Yellow 1 on D-day", "Col. Louis G. DeHaven", "artillery", 180, dict(guns=12)),
    # 3d Marine Division
    ("r21", "us", "21st Marines", "21st Marines, 3d Marine Division, attached to the 4th Marine Division (drawn as three battalions of 918)", "Col. Hartnoll J. Withers", "infantry", 3 * BN, {}),
    # Navy
    ("lst779", "us", "LST 779", "USS LST-779, beached near the base of the volcano", "", "ship", 1, dict(length=100)),
    # Japanese: the record shows them as fire; the garrisons stay underground [note §2.2]
    ("jsuri", "japan", "Suribachi garrison", "Mount Suribachi's garrison: the 312th Independent Infantry Battalion with naval troops and guns, about 2,000", "Col. Kanehiko Atsuchi (killed 20 or 21 February)", "infantry", 2000, {}),
    ("j309", "japan", "309th Battalion", "309th Independent Infantry Battalion and a Naval Land Force unit, the southern sector (drawn as 800)", "", "infantry", 800, {}),
    ("j145", "japan", "1/145", "1st Battalion, 145th Infantry Regiment, north-east of Airfield No. 1 (drawn as 800)", "", "infantry", 800, {}),
    ("jinf", "japan", "Infiltrators", "Japanese infiltrators on the night of 21 to 22 February: about 60 killed in front of 2/28", "", "infantry", 60, LOOSE),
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

# ---- landings [note §6.3] ----
def beach_poly(name, f0=0.0, f1=1.0):  # across the 1945 waterline: 25 m out to 45 m in
    A, B, _, n, _ = beach(name)
    a = (A[0] + (B[0] - A[0]) * f0, A[1] + (B[1] - A[1]) * f0); b = (A[0] + (B[0] - A[0]) * f1, A[1] + (B[1] - A[1]) * f1)
    return [[round(p[0] + n[0] * s), round(p[1] + n[1] * s)] for p, s in ((a, 25), (b, 25), (b, -45), (a, -45))]
def landing(name, kind, on, f0, f1, t0, t1, craft, units, **kw):
    features.append(dict(type="landing", kind=kind, name=name, beach=beach_poly(on, f0, f1), h=beach(on)[4], craft=craft, units=units, **{"from": t0, "until": t1}, **kw))
def formed(id, t, p, h, state="line"): appear(id, t, land(p), h, state=state)

# H-hour: the eight assault battalions [note §1.3: the landing plan's boxes]. The first wave in at 09:02 [BAR p. 52];
# 380 LVTs over eight battalions, 47 each [CI; CALC]; 3/25 from 09:15 [CI]; 2/28 behind 1/28 from 09:35 [GS p. 510].
# Each forms 150 to 250 m inland, five minutes after its last craft [INF].
ASSAULT = [("b228", "GREEN", 0.0, 0.5, "09:35", "09:45"), ("b128", "GREEN", 0.5, 1.0, "09:02", "09:10"), ("b227", "RED 1", 0.0, 1.0, "09:02", "09:10"),
           ("b127", "RED 2", 0.0, 1.0, "09:02", "09:10"), ("b123", "YELLOW 1", 0.0, 1.0, "09:02", "09:10"), ("b223", "YELLOW 2", 0.0, 1.0, "09:02", "09:10"),
           ("b125", "BLUE 1", 0.0, 0.5, "09:02", "09:10"), ("b325", "BLUE 1", 0.5, 1.0, "09:15", "09:20")]
for id, on, f0, f1, t0, t1 in ASSAULT:
    landing(f"{BASE[id][2]} on {on.title()}", "lvt", on, f0, f1, D(19, t0), D(19, t1), 47, [id])
    formed(id, plus(D(19, t1), 5), ashore(on, (f0 + f1) / 2, 170), beach(on)[4], state="column")

# ---- the 28th Marines [note §3.1 to §3.6] ----
# 1/28 strikes across the neck: men of B Company reach the western shore at 10:35 [GS p. 510]; at dark the north half
# of the neck line, facing Suribachi, its right on the west coast. 2/28, ashore from 09:35, goes south-west toward the
# mountain's foot and holds the line's south end by the beach.
go("b128", D(19, "09:26"), D(19, "10:35"), [onland(at_frac(NECK, 0.82), INLAND)], h=225, state="firing", moving="charge")
go("b228", D(19, "10:01"), D(19, "11:00"), [at_frac(NECK, 0.1)], h=225, state="firing", moving="column")
lose("b128", D(19, "09:30"), D(19, "11:00"), 120); lose("b228", D(19, "10:00"), D(19, "11:00"), 70)
# 3/28 ordered ashore at 12:10; its boats away ten minutes later, all ashore by 13:06 [BAR p. 55; GS p. 512]
landing("3/28 on Green", "boat", "GREEN", 0.2, 0.9, D(19, "12:20"), D(19, "13:06"), 24, ["b328"])
formed("b328", D(19, "13:09"), ashore("GREEN", 0.5, 120), 300, state="column")
lose("b328", D(19, "13:15"), D(19, "14:00"), 50)
go("b328", D(19, "13:10"), D(19, "15:00"), [at_frac(NECK, 0.42)], h=225)
go("b128", D(19, "11:00"), D(19, "12:30"), [at_frac(NECK, 0.78)], h=225)
# The attack south set for 15:45 is called off as too late; 2/28 goes forward about 17:00, gains about 150 yards and
# pulls back to tie in with 3/28, which holds [GS p. 512-513]
P228 = last("b228")
go("b228", D(19, "17:00"), D(19, "17:20"), [towards(P228, heading(P228, SUMMIT), 137)], h=225, state="firing", moving="firing")
go("b228", D(19, "17:25"), D(19, "17:45"), [P228], h=225)
lose("b128", D(19, "11:00"), D(19, "17:30"), 85); lose("b228", D(19, "17:00"), D(19, "17:45"), 60)  # 385 in all [GS p. 545]
fire("b128", D(19, "23:15"), D(19, "23:25"))  # 1/28's riflemen kill the barge's 39 at 23:15 [BAR]
# D+1, 08:30: 2/28 on the left, 3/28 on the right, 1/28 in reserve; 200 yards by 17:00 for 162 casualties [BAR p. 69-71]
go("b228", D(20, "08:30"), D(20, "16:30"), [at_frac(LINE_D1, 0.78)], h=225, state="line", moving="firing")
go("b328", D(20, "08:30"), D(20, "16:30"), [onland(at_frac(LINE_D1, 0.3), INLAND)], h=210, state="line", moving="firing")
go("b128", D(20, "08:30"), D(20, "10:00"), [at_frac(NECK, 0.62)], h=225)
lose("b228", D(20, "08:30"), D(20, "16:30"), 81); lose("b328", D(20, "08:30"), D(20, "16:30"), 81)
# D+2, 08:25: 1/28 on the west coast, 3/28 in the centre, 2/28 on the east; by evening a semicircle: 1/28 halfway round
# on the western shore (1,000 yards), 2/28 down the eastern base (650), 3/28 facing the volcano (500) [GS p. 536]
go("b128", D(21, "08:25"), D(21, "16:30"), [onland(at_frac(LINE_D2, 0.06), SUMMIT)], h=170, state="line", moving="firing")
go("b328", D(21, "08:25"), D(21, "16:30"), [at_frac(LINE_D2, 0.38)], h=190, state="line", moving="firing")
go("b228", D(21, "08:25"), D(21, "16:30"), [at_frac(LINE_D2, 0.88)], h=250, state="line", moving="firing")
fire("b228", D(21, "21:10"), D(21, "21:40")); fire("b128", D(21, "21:14"), D(21, "21:30"))  # the night's infiltrators; hours INF
lose("b128", D(21, "08:25"), D(21, "16:30"), 70); lose("b228", D(21, "08:25"), D(21, "16:30"), 60); lose("b328", D(21, "08:25"), D(21, "16:30"), 57)
# D+3, three abreast; the ring round the mountain by 16:30, but for 400 yards of the west coast [BAR p. 76]. The hour
# of the attack is not recorded: 08:35 [ROW, unconfirmed]. D+3 and D+4 together cost 170, the rest of 519 [GS p. 545;
# CALC]; the split between the days is not recorded, so 130 and 40 [INF]
go("b128", D(22, "08:35"), D(22, "16:30"), [onland(at_frac(LINE_D3W, 0.55), SUMMIT)], h=100, state="line", moving="firing")
go("b228", D(22, "08:35"), D(22, "11:00"), [onland(towards(SUMMIT, 150, 300), SUMMIT)], h=300, state="line", moving="firing")
go("b328", D(22, "08:35"), D(22, "11:00"), [onland(towards(SUMMIT, 0, 230), SUMMIT)], h=180, state="line", moving="firing")
for id, n in (("b128", 43), ("b228", 44), ("b328", 43)): lose(id, D(22, "08:35"), D(22, "16:30"), n)
# D+4: Schrier assembles 40 men at 08:00 [GS p. 540] and works up the north face; the rim at about 10:15 [BAR p. 76],
# the flag at 10:20 [BAR p. 76; GS p. 542]
go("b228", D(23, "06:30"), D(23, "07:30"), [onland(towards(SUMMIT, 30, 280), SUMMIT)], h=210)
appear("schrier", D(23, "08:00"), towards(SUMMIT, 30, 260), 210, state="column")
CLIMB = [towards(SUMMIT, 20, 190), towards(SUMMIT, 10, 120), towards(SUMMIT, 5, 60), SUMMIT]
go("schrier", D(23, "08:01"), D(23, "10:15"), CLIMB, h=200, state="skirmish", moving="skirmish")
fire("schrier", D(23, "10:22"), D(23, "10:40"), state="line")  # Lowery's firefight just after the flag [GS p. 542]
for id, n in (("b128", 13), ("b228", 14), ("b328", 13)): lose(id, D(23, "08:00"), D(23, "13:00"), n)

# ---- tanks and artillery [note §2.1, §3.1, §3.2, §3.3] ----
landing("C/5 Tanks on Red 1", "boat", "RED 1", 0.1, 0.6, D(19, "11:30"), D(19, "11:40"), 2, ["c5tk"], knots=6)  # about 11:30 [GS p. 512]
formed("c5tk", D(19, "12:00"), ashore("RED 1", 0.3, 150), 300)
go("c5tk", D(20, "11:00"), D(20, "12:00"), [onland(off(at_frac(LINE_D1, 0.75), 60, 120), INLAND)], h=225, state="firing")  # "At 1100, the tanks came forward" [BAR p. 70]
go("c5tk", D(21, "08:30"), D(21, "11:00"), [onland(off(at_frac(LINE_D2, 0.38), 40, 160), INLAND)], h=200, state="firing")
at("c5tk", D(21, "16:30"), state="line")
# 3/13 ashore at 14:00 at the north end of Green, its guns in by 17:45 [GS p. 515-516]
landing("13th Marines on Green", "boat", "GREEN", 0.6, 1.0, D(19, "14:00"), D(19, "14:20"), 12, ["art13"])
formed("art13", D(19, "14:25"), ashore("GREEN", 0.8, 120), 300)
go("art13", D(19, "14:45"), D(19, "14:56"), [onland(off(at_frac(NECK, 0.15), 380, 220), INLAND)], h=240)  # beside the 28th's command post [CI; INF]
fire("art13", D(20, "07:30"), D(20, "08:30")); fire("art13", D(21, "07:40"), D(21, "08:25")); fire("art13", D(22, "08:00"), D(22, "08:35"))
# 2/14's twelve howitzers in position near Yellow 1 "Shortly before dusk" [GS p. 522]; the hour they landed is not given [INF]
landing("14th Marines on Yellow 1", "boat", "YELLOW 1", 0.2, 0.9, D(19, "16:30"), D(19, "16:45"), 12, ["art14"])
formed("art14", D(19, "17:30"), ashore("YELLOW 1", 0.5, 160), 330)
fire("art14", D(20, "07:30"), D(20, "08:30")); fire("art14", D(21, "07:40"), D(21, "08:10")); fire("art14", D(22, "07:30"), D(22, "08:10")); fire("art14", D(23, "07:00"), D(23, "07:30"))

# ---- north of the neck: the 27th, 26th, 23d, 25th, 24th and 21st Marines [note §1.4, §3.6] ----
# On D-day the battalions go onto the D-day line [CI-FL]. From D+1 each evening's front battalions stand on that day's
# line from map IV, in their regiment's zone, spaced evenly (`slot`), and the reserves 200 to 400 m behind [INF].
# Who held which part of a zone, and how each day's advance ran between the recorded hours, is not recorded [INF].
def dday(f): return at_frac(DDAY, f)
def to_slot(id, t0, t1, day, z, k, n, back=0, **kw): p, h = slot(day, z, k, n, back); go(id, t0, t1, [p], h=h, **kw)
ATTACK = dict(state="line", moving="firing")
# The 27th: 2/27 on the left (Red 1) and 1/27 (Red 2) to the southern and western edges of the airfield before noon
# [CI]; 3/27 lands in reserve at 11:30 and follows 2/27 at 200 yards [BAR p. 58]; its beach is not given, so Red 1 [INF]
go("b227", D(19, "09:26"), D(19, "10:30"), [onland(off(dday(0.13), 0, -150), INLAND)], h=330, state="line")  # pinned at 10:42 [CI]
go("b127", D(19, "09:26"), D(19, "10:30"), [off(dday(0.3), 60, -350)], h=0, state="line")
go("b127", D(19, "11:45"), D(19, "11:52"), [off(dday(0.3), 60, -200)], h=0, state="line")  # the airfield's edge before noon [CI]; the hour INF
landing("3/27 on Red 1", "boat", "RED 1", 0.0, 0.5, D(19, "11:30"), D(19, "11:40"), 24, ["b327"])
formed("b327", D(19, "11:55"), ashore("RED 1", 0.3, 150), 320)
go("b327", D(19, "12:00"), D(19, "13:30"), [off(last("b227"), 0, -180)], h=330)
go("b227", D(19, "14:00"), D(19, "15:40"), [dday(0.1)], h=10); go("b127", D(19, "14:00"), D(19, "15:40"), [dday(0.28)], h=10)
go("b327", D(19, "14:00"), D(19, "15:40"), [off(dday(0.1), 0, -180)], h=10)
lose("b227", D(19, "09:30"), D(19, "17:30"), 200); lose("b127", D(19, "09:30"), D(19, "17:30"), 200); lose("b327", D(19, "12:00"), D(19, "17:30"), 60)
# The 26th: released at 09:55; 1/26 ashore over Red 1 by 15:00 and the regiment, a battalion at a time, by 17:32; it
# assembles at the southern tip of Airfield No. 1 [BAR p. 58; GS p. 515]. The hours of 2/26 and 3/26 are inferred.
AF1_TIP = AF1[0][0]
for id, t0, t1, fm, dx, dy in (("b126", "14:05", "14:15", "14:20", -170, 90), ("b226", "15:00", "16:15", "16:25", -40, -90), ("b326", "16:15", "17:30", "17:40", 230, 0)):
    landing(f"{BASE[id][2]} on Red 1", "boat", "RED 1", 0.1, 0.9, D(19, t0), D(19, t1), 12, [id])
    formed(id, D(19, fm), ashore("RED 1", 0.5, 200), 330)
    go(id, plus(D(19, fm), 5), plus(D(19, fm), 60), [off(AF1_TIP, dx, dy)], h=10)
    lose(id, D(19, fm), plus(D(19, fm), 60), 60)
# D+1: 1/26 (attached to the 27th) and 3/27 attack at 08:30 over the open ground west of the airfield, gain 800 yards,
# and dig in from its north-west edge to the coast, 1/26 having dropped back 200 yards; 1/27 behind 3/27 [BAR p. 80]
go("b126", D(20, "08:30"), D(20, "14:00"), [off(slot(20, 0, 0, 2)[0], 0, 180)], h=0, state="firing", moving="firing")
to_slot("b126", D(20, "14:30"), D(20, "16:30"), 20, 0, 0, 2)
to_slot("b327", D(20, "08:30"), D(20, "16:30"), 20, 0, 1, 2, **ATTACK)
to_slot("b127", D(20, "09:30"), D(20, "17:00"), 20, 0, 1, 2, back=300)
lose("b126", D(20, "08:30"), D(20, "16:30"), 150); lose("b327", D(20, "08:30"), D(20, "16:30"), 150)
# D+2: jump-off at 08:10; almost 1,000 yards by 13:40; dug in at 17:45 with three battalions on line [BAR p. 84-86].
# The third is 1/27 here [INF]; 2/27 comes up behind
to_slot("b126", D(21, "08:10"), D(21, "13:40"), 21, 0, 0, 3, **ATTACK)
to_slot("b327", D(21, "08:10"), D(21, "13:40"), 21, 0, 1, 3, **ATTACK)
to_slot("b127", D(21, "08:10"), D(21, "13:40"), 21, 0, 2, 3, **ATTACK)
to_slot("b227", D(21, "09:00"), D(21, "11:30"), 21, 0, 1, 3, back=350)
lose("b126", D(21, "08:10"), D(21, "13:40"), 100); lose("b327", D(21, "08:10"), D(21, "13:40"), 100); lose("b127", D(21, "08:10"), D(21, "13:40"), 100)
# D+3: the 26th moves out at daybreak and relieves the 27th, 1, 2 and 3 abreast from the left [BAR p. 88]; the 27th's
# battalions go 200 to 400 m behind [INF]
to_slot("b226", D(22, "06:00"), D(22, "08:30"), 22, 0, 1, 3); to_slot("b326", D(22, "06:00"), D(22, "08:30"), 22, 0, 2, 3)
to_slot("b227", D(22, "08:30"), D(22, "10:00"), 22, 0, 0, 3, back=300)
to_slot("b327", D(22, "08:40"), D(22, "10:30"), 22, 0, 1, 3, back=300); to_slot("b127", D(22, "08:40"), D(22, "10:30"), 22, 0, 2, 3, back=300)
# D+4: the attack at 07:30 [BAR p. 92]; the 26th goes about 200 yards and withdraws to its jump-off [GS p. 561]
for id in ("b126", "b226", "b326"):
    p = last(id); go(id, D(23, "07:30"), D(23, "10:30"), [off(p, 0, 180)], h=carried(id, "h"), state="firing", moving="firing")
    go(id, D(23, "11:00"), D(23, "13:30"), [p], h=carried(id, "h")); lose(id, D(23, "07:30"), D(23, "13:30"), 60)

# The 23d and 24th: 1/23 and 2/23 to the D-day line; 2/24, ordered ashore at 16:15, lands over Yellow 2 by about 16:50,
# goes inland about 700 yards and relieves 2/23 by 18:00, just short of the airfield [BAR p. 61; GS p. 519]
go("b123", D(19, "09:26"), D(19, "10:30"), [ashore("YELLOW 1", 0.5, 330)], h=320, state="line")  # the two pillboxes past the second terrace [CI]
go("b223", D(19, "09:26"), D(19, "10:30"), [ashore("YELLOW 2", 0.5, 320)], h=330, state="line")
go("b123", D(19, "11:53"), D(19, "16:00"), [dday(0.45)], h=345, moving="firing"); go("b223", D(19, "11:53"), D(19, "16:00"), [dday(0.6)], h=345, moving="firing")
lose("b123", D(19, "09:30"), D(19, "17:30"), 200); lose("b223", D(19, "09:30"), D(19, "17:30"), 200)
landing("2/24 on Yellow 2", "boat", "YELLOW 2", 0.1, 0.9, D(19, "16:45"), D(19, "16:50"), 24, ["b224"])
formed("b224", D(19, "17:00"), ashore("YELLOW 2", 0.5, 150), 330)
go("b224", D(19, "17:01"), D(19, "18:00"), [dday(0.6)], h=345)
go("b223", D(19, "17:55"), D(19, "18:30"), [off(dday(0.6), -60, -250)], h=345)
# The 25th: 1/25 300 yards in by 09:35 [GS p. 519]; L/3/25 on top of the Quarry at about 18:30 [BAR p. 62]; 1/24 lands
# over Yellow 2 and Blue 1 by 17:00 and relieves 3/25 by 23:30 [BAR p. 63]; 3/24 lands by 19:00 and goes a short way
# inland of Blue 2 [BAR p. 63]. 1/24's and 3/24's first boats' hours are not given [INF]
go("b125", D(19, "09:26"), D(19, "10:00"), [ashore("BLUE 1", 0.25, 420)], h=330, state="firing")
go("b125", D(19, "12:00"), D(19, "16:00"), [dday(0.73)], h=345)
go("b325", D(19, "09:36"), D(19, "18:30"), [onland(dday(0.93), INLAND)], h=60, state="firing", moving="firing")
lose("b125", D(19, "09:30"), D(19, "17:30"), 200); lose("b325", D(19, "09:35"), D(19, "17:30"), 522)  # 22 officers and 500 men [CI]
landing("1/24 on Yellow 2 and Blue 1", "boat", "BLUE 1", 0.0, 0.5, D(19, "14:40"), D(19, "17:00"), 24, ["b124"])
formed("b124", D(19, "17:10"), ashore("BLUE 1", 0.2, 200), 330)
landing("3/24 on Blue 2", "boat", "BLUE 2", 0.1, 0.6, D(19, "18:30"), D(19, "18:45"), 24, ["b324"])
formed("b324", D(19, "19:00"), ashore("BLUE 2", 0.35, 150), 330)
for id in ("b124", "b224", "b324"): lose(id, KEYS[id][-1]["t"], plus(KEYS[id][-1]["t"], 40), 60)
QTOP = last("b325")
go("b124", D(19, "21:00"), D(19, "23:30"), [off(QTOP, -40, -40)], h=40)
go("b325", D(19, "23:30"), D(19, "23:59"), [off(dday(0.88), -60, -220)], h=20)
# D+1: the attack at 08:30 [GS p. 549]. The 23d crosses the airfield, about 500 yards, by noon past its northern
# limits; at 16:30 its reserve, 1/23 and 2/23, moves forward [BAR p. 80-81; GS p. 549]. The attack in front of them is
# drawn as 2/24, which holds the 23d's line from D-day evening [INF]. The 25th gains 200 to 300 yards [GS p. 550]; 1/24
# on the Quarry loses 11 to a US air strike and about 90 to a cruiser's salvos [BAR p. 82; GS p. 550-551]
to_slot("b224", D(20, "08:30"), D(20, "16:30"), 20, 1, 0, 1, back=200, **ATTACK)
to_slot("b123", D(20, "16:30"), D(20, "17:45"), 20, 1, 0, 2); to_slot("b223", D(20, "16:30"), D(20, "17:45"), 20, 1, 1, 2)
lose("b224", D(20, "08:30"), D(20, "16:30"), 150); lose("b123", D(20, "16:30"), D(20, "17:45"), 50); lose("b223", D(20, "16:30"), D(20, "17:45"), 50)
to_slot("b125", D(20, "08:30"), D(20, "16:30"), 20, 2, 0, 2, **ATTACK)
fire("b124", D(20, "08:30"), D(20, "11:00"))
to_slot("b124", D(20, "14:00"), D(20, "17:00"), 20, 2, 1, 2, **ATTACK)
lose("b124", D(20, "08:30"), D(20, "17:00"), 101)
to_slot("b325", D(20, "09:00"), D(20, "16:30"), 20, 2, 0, 1, back=300)
# D+2: the attack at 08:10; the 4th Division consolidates at 17:00 [BAR p. 84-85]
to_slot("b123", D(21, "08:10"), D(21, "17:00"), 21, 1, 0, 2, **ATTACK); to_slot("b223", D(21, "08:10"), D(21, "17:00"), 21, 1, 1, 2, **ATTACK)
to_slot("b224", D(21, "09:00"), D(21, "17:00"), 21, 1, 0, 1, back=300)
to_slot("b125", D(21, "08:10"), D(21, "17:00"), 21, 2, 0, 2, **ATTACK); to_slot("b124", D(21, "08:10"), D(21, "17:00"), 21, 2, 1, 2, **ATTACK)
to_slot("b325", D(21, "09:00"), D(21, "17:00"), 21, 2, 0, 1, back=300)
# The 21st Marines: ordered ashore over Yellow at 11:30; the first boats at 12:00, all three battalions ashore by 17:20 to
# 18:00, assembled near the edge of Airfield No. 1 [BAR p. 86-87; GS p. 555-556]
landing("21st Marines on Yellow", "boat", "YELLOW 1", 0.0, 1.0, D(21, "12:00"), D(21, "17:30"), 48, ["r21"])
formed("r21", D(21, "18:00"), off(at_frac(AF1[0], 0.65), 100, -110), 330)
# D+3: from 05:00 the 21st relieves the 23d, done about 11:30, and gains 50 to 250 yards by 17:00 [GS p. 556-558; BAR
# p. 88-89]; the 23d goes back to reserve near Airfield No. 1 [INF]. Chambers of 3/25 is wounded [BAR p. 91]
to_slot("r21", D(22, "05:00"), D(22, "11:30"), 22, 1, 0, 1, back=80)
to_slot("r21", D(22, "11:30"), D(22, "17:00"), 22, 1, 0, 1, **ATTACK)
lose("r21", D(22, "11:30"), D(22, "17:00"), 250)
go("b123", D(22, "11:30"), D(22, "14:00"), [off(at_frac(AF1[0], 0.75), -150, 120)], h=0); go("b223", D(22, "11:30"), D(22, "14:00"), [off(at_frac(AF1[0], 0.85), -100, 160)], h=0)
to_slot("b125", D(22, "08:30"), D(22, "16:30"), 22, 2, 0, 2, **ATTACK); to_slot("b124", D(22, "08:30"), D(22, "16:30"), 22, 2, 1, 2, **ATTACK)
lose("b325", D(22, "08:30"), D(22, "16:30"), 60)
# D+4: the 24th relieves the 25th before 06:00 [BAR p. 91], gains up to 300 yards and digs in about 15:00 [BAR p. 92];
# 2/24 takes 1/25's place [INF]. The 21st attacks at 07:30; at 13:27 2/21's assault company reaches the edge of
# Airfield No. 2 and is forced back [BAR p. 92]
to_slot("b224", D(23, "04:00"), D(23, "05:50"), 22, 2, 0, 2, back=40)
to_slot("b125", D(23, "05:50"), D(23, "06:30"), 22, 2, 0, 2, back=300)
to_slot("b224", D(23, "07:30"), D(23, "14:00"), 23, 2, 0, 2, **ATTACK); to_slot("b124", D(23, "07:30"), D(23, "14:00"), 23, 2, 1, 2, **ATTACK)
p21 = last("r21"); go("r21", D(23, "07:30"), D(23, "13:27"), [off(p21, 40, 180)], h=carried("r21", "h"), state="firing", moving="firing")
to_slot("r21", D(23, "13:28"), D(23, "14:00"), 23, 1, 0, 1); lose("r21", D(23, "07:30"), D(23, "14:00"), 150)

# ---- LST 779 beached near the base of the volcano on the 23rd [CI; time INF] ----
A, B, _, nG, hG = beach("GREEN")
LST_BEACHED = (round(A[0] + (B[0] - A[0]) * 0.25 + nG[0] * 30), round(A[1] + (B[1] - A[1]) * 0.25 + nG[1] * 30))
KEYS["lst779"][-1]["t"] = START
appear("lst779", D(23, "06:30"), (LST_BEACHED[0] + nG[0] * 900, LST_BEACHED[1] + nG[1] * 900), hG, state="column")
go("lst779", D(23, "06:31"), D(23, "07:00"), [LST_BEACHED], h=hG, state="line", moving="column")

# ---- the Japanese: caves, the hidden garrisons and the night infiltrators [note §2.2, §6.3] ----
for id, p in (("jsuri", towards(SUMMIT, 0, 100)), ("j309", off(dday(0.45), 0, 600)), ("j145", off(dday(0.6), 0, 1300))):
    KEYS[id][-1].update(x=round(p[0]), y=round(p[1]))
def mouths(ring, r, bearings):  # mouths round Suribachi's summit at radius r, each facing out from it
    out = []
    for b in bearings:
        p = onland(towards(SUMMIT, b, r), SUMMIT); out.append([p[0], p[1], b])
    return out
def cave(name, side, ms, units=(), fire=(), sealed=None, **kw):
    ms = [[*land(m[:2]), round(m[2])] for m in ms]
    features.append(dict(type="cave", name=name, side=side, mouths=ms, **({"units": list(units)} if units else {}),
                         fire=[{"from": a, "until": b} for a, b in fire], **({"sealed": sealed} if sealed else {}), **kw))
# The neck: the first of the 40 strongpoints the 28th overran on D+1 [CI], between its D-day and D+1 lines [DERIVED]
NECK_MOUTHS = [[*onland(at_frac(LINE_D1, f), INLAND), h] for f, h in ((0.15, 20), (0.45, 30), (0.75, 40))]
NECK_MOUTHS = [[round((m[0] + q[0]) / 2), round((m[1] + q[1]) / 2), m[2]] for m, q in zip(NECK_MOUTHS, [at_frac(NECK, f) for f in (0.55, 0.3, 0.1)])]
cave("Blockhouses across the neck", "japan", NECK_MOUTHS, units=["jsuri"], fire=[(D(19, "10:46"), D(19, "17:30")), (D(20, "08:30"), D(20, "16:00"))], sealed=D(20, "16:30"))
# Suribachi's foot: "nearly 70 camouflaged concrete blockhouses" [CI], sealed as the D+2 line passes them [DERIVED]
cave("Blockhouses round the foot", "japan", mouths("foot", 330, (300, 340, 20, 60, 95)), units=["jsuri"],
     fire=[(D(19, "10:03"), D(19, "17:30")), (D(20, "08:30"), D(20, "17:00")), (D(21, "08:25"), D(21, "15:30"))], sealed=D(21, "16:30"))
# The slopes: "another 50 ... within the first hundred feet of elevation. Then came the caves" [CI]; the night's
# infiltrators against 2/28 come out of these [INF]; sealed as the 28th reached the shoulder at all points [CI]
cave("Caves on the slopes", "japan", mouths("slopes", 210, (320, 10, 50, 100)), units=["jsuri", "jinf"],
     fire=[(D(19, "10:03"), D(19, "17:30")), (D(20, "08:30"), D(20, "17:00")), (D(21, "08:25"), D(21, "17:00")), (D(21, "21:00"), D(21, "21:45")), (D(22, "08:35"), D(22, "15:30"))],
     sealed=D(22, "16:30"))
# The crater: the observers who watched the landing from Suribachi [CI]; quiet after the 22nd, sealed after the flag [INF]
cave("Caves near the crater", "japan", mouths("crater", 90, (30, 90)), units=["jsuri"],
     fire=[(D(19, "10:03"), D(19, "17:30")), (D(20, "08:30"), D(20, "17:00")), (D(21, "08:25"), D(21, "17:00")), (D(23, "10:21"), D(23, "10:35"))], sealed=D(23, "12:30"))
# Past Yellow Beach's second terrace, "two huge concrete pillboxes" [CI], about 250 m inland [INF]
PB = ashore("YELLOW 1", 0.45, 260)
cave("Two pillboxes", "japan", [[PB[0] - 50, PB[1] - 20, 135], [PB[0] + 50, PB[1] + 30, 135]], units=["j309"], fire=[(D(19, "09:05"), D(19, "11:00"))], sealed=D(19, "11:30"))
# The Rock Quarry's cliffs, firing down Blue Beach [CI]; sealed as 3/25 reached the top and 1/24 broke through [CI; DERIVED]
QM = [onland(off(P['quarry'], dx, dy), INLAND) for dx, dy in ((-60, 30), (20, -40), (-140, 90))]
cave("Rock Quarry", "japan", [[q[0], q[1], 225] for q in QM], units=["j309"], fire=[(D(19, "10:03"), D(19, "17:00"))], sealed=D(19, "17:30"))
QH = [onland(off(dday(0.97), dx, dy), INLAND) for dx, dy in ((-40, 250), (80, 180))]
cave("Above the Quarry", "japan", [[q[0], q[1], 220] for q in QH], units=["j309"], fire=[(D(19, "10:03"), D(19, "17:30")), (D(20, "08:30"), D(20, "16:00"))], sealed=D(20, "16:30"))
# The main cross-island line north of Airfield No. 1 [CI-JD]: south of the 23d's D+1 line sealed that day, the rest standing [INF]
cave("Defences north of Airfield No. 1", "japan", [[*off(dday(f), 0, dy), 180] for f, dy in ((0.06, 260), (0.2, 300), (0.36, 330), (0.5, 340), (0.62, 330))],
     units=["j309"], fire=[(D(19, "10:03"), D(19, "17:30")), (D(20, "08:30"), D(20, "15:00"))], sealed=D(20, "16:00"))
# The positions the corps faced from D+1, 150 m in front of the D+4 line in each zone [INF]
FRONT = [slot(23, z, k, n, back=-150) for z, k, n in ((0, 0, 2), (0, 1, 2), (1, 0, 2), (1, 1, 2), (2, 0, 1))]
cave("Positions south of Airfield No. 2", "japan", [[*p, (h + 180) % 360] for p, h in FRONT],
     units=["j145"], fire=[(D(20, "08:30"), D(20, "17:00")), (D(21, "08:30"), D(21, "17:00")), (D(22, "08:30"), D(22, "17:00")), (D(23, "08:00"), D(23, "12:00"))])
# The infiltrators: after dark on the 21st about 60 come against 2/28 on the east side, and the mortar men kill them
# [BAR p. 76; GS p. 537-538]; the hour is not given [INF], nor where they came from [INF: the slope caves nearest 2/28]
SLOPE_E = next(f for f in features if f.get("name") == "Caves on the slopes")["mouths"][3]
KEYS["jinf"][-1]["t"] = START
appear("jinf", D(21, "21:00"), (SLOPE_E[0], SLOPE_E[1]), 90, state="charge")
P228 = last("b228"); go("jinf", D(21, "21:01"), D(21, "21:10"), [towards(P228, heading(P228, SLOPE_E[:2]), 70)], h=heading(SLOPE_E[:2], P228), state="firing", moving="charge")
lose("jinf", D(21, "21:10"), D(21, "21:40"), 60)
at("jinf", D(21, "21:40"), state="rout"); at("jinf", D(21, "21:45"), state="hidden")

# ---- naval gunfire and air strikes [note §6.3] ----
def gunfire(name, p, spread, t0, t1, salvo=4): features.append(dict(type="gunfire", name=name, at=[round(p[0]), round(p[1])], spread=spread, salvo=salvo, **{"from": t0, "until": t1}))
for name, b in (("on Green and Red", "RED 1"), ("on Yellow", "YELLOW 1"), ("on Blue", "BLUE 1")):
    gunfire(f"Naval gunfire {name}", ashore(b, 0.5, 120), 420, D(19, "06:40"), D(19, "09:00"), salvo=6)
gunfire("Naval gunfire on Suribachi", towards(SUMMIT, 20, 150), 330, D(19, "06:40"), D(19, "09:00"), salvo=6)
gunfire("The rolling barrage, west", off(dday(0.25), 0, -150), 450, D(19, "09:00"), D(19, "09:30"))
gunfire("The rolling barrage, east", off(dday(0.65), 0, -150), 450, D(19, "09:00"), D(19, "09:30"))
gunfire("Naval gunfire on Suribachi, D-day", towards(SUMMIT, 10, 200), 260, D(19, "10:30"), D(19, "16:30"))
gunfire("Naval gunfire on the Quarry", off(P['quarry'], 40, 120), 200, D(19, "11:00"), D(19, "15:00"))
gunfire("Naval gunfire on Suribachi, D+1", towards(SUMMIT, 0, 260), 220, D(20, "07:30"), D(20, "08:30"))
gunfire("Naval gunfire for 1/28", towards(SUMMIT, 290, 280), 180, D(21, "08:25"), D(21, "12:00"))
def airstrike(name, p, spread, h, t0, t1, aircraft=None):
    f = dict(type="airstrike", name=name, at=[round(p[0]), round(p[1])], spread=spread, h=h, **{"from": t0, "until": t1})
    if aircraft: f["aircraft"] = aircraft
    features.append(f)
airstrike("Corsairs on the beaches", ashore("RED 2", 0.5, 150), 700, 50, D(19, "08:05"), D(19, "08:25"), "F4U Corsair")  # 08:05 to 08:25 [BAR p. 49]
airstrike("Air strike on Suribachi's foot", towards(SUMMIT, 0, 300), 250, 90, D(21, "07:40"), D(21, "08:20"), "F4U Corsair")  # type inferred: Marine Corsairs, as on D-day

# ---- weather: cold rain on D+1, from noon on D+2, harder on D+3 [CI; GS; INF on the hours] ----
RAIN = "rgba(150,158,168,0.30)"
TINTS = [dict(color=RAIN, **{"from": D(20, "06:00"), "until": D(20, "18:00")}), dict(color=RAIN, **{"from": D(21, "12:00"), "until": D(21, "18:00")}),
         dict(color="rgba(135,144,156,0.36)", **{"from": D(22, "06:00"), "until": D(22, "18:00")})]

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
# The figures the note gives
def lost(ids, t0, t1): return sum(strength(i, t0) - strength(i, t1) for i in ids)
R28 = ("b128", "b228", "b328")
assert lost(R28, D(19, "09:00"), D(19, "23:59")) == 385, "the 28th's D-day 385 [GS p. 545]"
assert lost(R28, D(20, "00:00"), D(23, "14:00")) == 519, "the 28th's 519 from D+1 to D+4 [GS p. 545]"
assert lost(R28, D(20, "00:00"), D(20, "23:59")) == 162, "D+1: 2 officers killed and 6 wounded, 27 men killed and 127 wounded [BAR p. 71]"
assert lost(R28, D(21, "00:00"), D(21, "23:59")) == 187, "D+2: 34 killed and 153 wounded [GS p. 536]"
assert strength("b325", D(19, "18:00")) == BN - 522, "3/25: 22 officers and 500 men by nightfall [CI]"
assert strength("c5tk", D(21, "12:00")) == 7, "seven tanks of C Company [GS]"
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
    (D(19, "06:40"), "The bombardment", "19 February 1945. V Amphibious Corps is to land the 4th and 5th Marine Divisions abreast on the 3,000 yards of black sand under Mount Suribachi. At 06:40 the battleships, cruisers and destroyers open the heaviest bombardment before an H-hour of the war. Atsuchi's 2,000 soldiers and sailors on Suribachi, and the rest of Kuribayashi's garrison, are underground and not on the map. The beaches lie under the mountain. The question is whether the 28th Marines can cut Suribachi off and take it, and at what cost.",
     (-300, -700), 3600, 300, "06:40"),
    (D(19, "08:30"), "The run-in", "Bombers, rocket ships and carrier planes, then Marine Corsairs strafing low along the beaches. The tractors cross the line of departure 4,000 yards out on time: 68 armored amtracs lead 380 troop-carrying LVTs on an easy 30-minute run, under a rolling barrage. There is no reef.",
     (-200, -700), 3000, 60, "08:30"),
    (D(19, "09:02"), "H-hour", "The waves hit the beach within two minutes of H-hour. 1/28 lands on Green, with 2/28 behind it from 09:35, 2/27 and 1/27 on Red, 1/23 and 2/23 on Yellow, 1/25 on Blue 1, and 3/25 fifteen minutes later beside it. The soft black sand and the terraces stop the wheels; within minutes 6,000 Marines are ashore.",
     (-200, -650), 2600, 30, "09:02"),
    (D(19, "10:00"), "Kuribayashi's guns", "Shortly after 10:00, with the beaches crowded, the guns on the heights open together: artillery, mortars and rockets registered on every beach, and fire from Suribachi on the left and the Quarry on the right. The garrisons fire from their caves and do not come out.",
     (-300, -600), 2800, 60, "10:00"),
    (D(19, "10:35"), "Across the neck", "At 10:35 men of B Company, 1/28, reach the western shore, 700 yards across from Green Beach, as the strongpoints along the base of Suribachi spring to life. The island is cut in two.",
     (-1300, -650), 1000, 60, "10:35"),
    (D(19, "11:50"), "The airfield's edge", "Before noon the 27th Marines reach the southern and western edges of the first airfield. The 23d meets two huge concrete pillboxes past the second terrace and claws several hundred yards toward the airstrip. On the right, 1/25 has gained 300 yards and 3/25 is fighting up the cliffs of the Rock Quarry. At 11:30 3/27 lands and follows 2/27, and Company C's tanks come ashore on Red 1.",
     (150, -250), 1900, 30, None),
    (D(19, "12:10"), "3/28 lands", "At 12:10 3/28 is ordered ashore on Green. Its boats leave ten minutes later, and all of it is ashore by 13:06. It goes into the line beside 2/28, facing Suribachi.",
     (-1150, -950), 1000, 120, "12:10"),
    (D(19, "14:00"), "The reserves", "The 26th Marines, released to the 5th Division at 09:55, land over Red 1 a battalion at a time: 1/26 is ashore by 15:00 and the regiment by 17:32. Cates orders two battalions of the 24th Marines ashore at 14:00; 2/24 is ashore by 16:50 and 1/24 by 17:00. The artillery follows: the 13th and 14th Marines get batteries in place before dark, though DUKWs swamp with their howitzers.",
     (-100, -500), 2400, 120, "14:00"),
    (D(19, "15:45"), "Toward Suribachi", "2/28 and 3/28 are to attack south toward Suribachi at 15:45, but it is too late in the day. 2/28 goes forward about 17:00, gains about 150 yards and pulls back to tie in with 3/28. On the right, 3/25's L Company reaches the top of the Quarry at about 18:30; the battalion has lost 22 officers and 500 men.",
     (-1350, -1000), 1100, 300, "15:45"),
    (D(19, "19:00"), "The first night", "Sunset. The day has cost 2,420 men; 30,000 Marines are ashore, and the 28th alone lost 385 cutting the neck. All night the shells and mortars fall on the beaches. Lt. Col. Ralph Haas of 1/23 is killed in his hole. Shortly after 23:00 a barge with 39 Japanese tries to land on the west coast; 1/28's riflemen kill them all. There is no counterattack.",
     (-300, -500), 3200, 600, None),
    (D(20, "08:30"), "The foot of the mountain", "20 February, D+1, in a cold rain. At 08:30 the 28th attacks Suribachi, 2/28 on the left and 3/28 on the right, 1/28 in reserve. The tanks take most of the morning to service and come forward at 11:00. The regiment closes nearly 40 caves and gains about 200 yards for 162 casualties. Colonel Atsuchi is killed this day or the next; his garrison stays underground.",
     (-1550, -1150), 950, 300, "08:30"),
    (D(20, "13:00"), "Across the airfield", "North of the neck, 1/26 and 3/27 advance 800 yards over the open ground west of the airfield and dig in from its north-west edge to the coast. The 23d crosses the airfield, about 500 yards. On the right the 25th and 1/24 fight above the Quarry; late in the day 1/24 breaks through along the cliffs, then loses 11 men to a US air strike and 90 to an unidentified ship's salvos.",
     (-50, 450), 2400, 300, None),
    (D(21, "08:25"), "Three battalions abreast", "21 February, D+2. After air strikes and artillery, the 28th attacks at 08:25: 1/28 on the west coast, 3/28 in the centre, 2/28 on the east, with seven tanks of C Company. By evening 1/28 is halfway round the mountain on the western shore, 2/28 down its eastern base and 3/28 facing the volcano: 1,000, 650 and 500 yards, for 34 killed and 153 wounded.",
     (-1650, -1350), 950, 300, "08:25"),
    (D(21, "11:30"), "The 21st Marines land", "At 11:30 the 3d Division's 21st Marines are ordered ashore over the Yellow beaches, attached to the 4th Division. They land through the afternoon, all ashore by 18:00, in a 19-knot wind and six-foot surf.",
     (200, -200), 1700, 300, "11:30"),
    (D(21, "21:00"), "The night infiltrations", "After dark Japanese twice try to infiltrate the 28th's lines. The mortar men kill some 60 in front of 2/28, and C Company kills 28 moving north along the western beach. The Suribachi garrison stays underground.",
     (-1500, -1620), 750, 60, None),
    (D(22, "08:45"), "The shoulder of the mountain", "22 February, D+3. The 28th resumes the attack, three battalions abreast, in a cold, driving rain. It reaches the shoulder of Suribachi at all points, and patrols from the east and west coasts meet at Tobiishi Point, the island's southern tip. By 16:30 the mountain is surrounded but for 400 yards of the west coast. North, the 21st Marines relieve the 23d and gain 200 yards.",
     (-1700, -1650), 950, 600, None),
    (D(23, "08:00"), "Schrier's patrol", "23 February, D+4. At 08:00 Lt. Harold Schrier assembles 40 men of 2/28's E Company to climb the steep north face, ordered to secure the crater and raise a small flag. They climb warily, sometimes on hands and knees, watched from all over the south of the island and from the ships.",
     (-1600, -1450), 550, 60, "08:00"),
    (D(23, "10:20"), "The flag", "At 10:20 the Stars and Stripes go up on the summit. Cheers carry across the island and the ships sound their whistles. Lowery, who photographed it, is at once in a firefight with a couple of Japanese.",
     (-1620, -1520), 450, 60, "10:20"),
    (D(23, "13:15"), "The second flag", "About three hours later a larger flag from LST 779, beached near the base of the volcano, goes up on the summit. Joe Rosenthal photographs it. The 28th has taken Suribachi in three days, for more than 500 men on top of 385 on D-day; the battle has another month to run.",
     (-1450, -1400), 950, 120, None),
]
# Each chapter as the narrator speaks it (docs/specs/narration.md, Period scripts): the same facts in 1940s newsreel and
# radio copy, numbers written as they are said. A battalion is said as the Marines write it, "1/28" as "One
# Twenty-eight", so the voice reads the caption's words.
# Chapters whose line waits for the line before to end, so it is not cut off (docs/specs/narration.md, The line and
# its chapter). Their title and caption wait with it; the map does not.
JOINED = set()
# Chapters whose script is cut to fit their time on screen: it may leave a fact out, never add one.
BRIEF = set()

NARRATION = {
    "The bombardment": "The nineteenth of February. Twenty minutes to seven. Off Iwo Jima the ships open the heaviest bombardment before an H-hour of the war. Two Marine divisions are to land abreast on three thousand yards of black sand, under Mount Suribachi. Inside the mountain are two thousand of Atsuchi's soldiers and sailors. The rest of Kuribayashi's garrison is underground too. The Twenty-eighth Marines must cut Suribachi off, and take it.",
    "The run-in": "Half past eight. Bombers, rocket ships and carrier planes, then Marine Corsairs strafing low along the beaches. The tractors cross the line of departure on time, under a rolling barrage. An easy thirty-minute run. There is no reef.",
    "H-hour": "Two minutes past nine. The waves hit the beach within two minutes of H-hour. On the left, on Green Beach under the mountain, the Twenty-eighth Marines. The soft black sand and the terraces stop the wheels. Still, within minutes six thousand Marines are ashore.",
    "Kuribayashi's guns": "Shortly after ten, with the beaches crowded, the guns on the heights open together. Artillery, mortars and rockets are registered on every beach. Fire comes from Suribachi on the left, and from the Quarry on the right. The garrisons fire from their caves, and do not come out.",
    "Across the neck": "Twenty-five to eleven. Men of B Company, First Battalion, Twenty-eighth Marines, reach the western shore, seven hundred yards across from Green Beach. Behind them the strongpoints along the base of Suribachi spring to life. The island is cut in two, and the mountain stands alone.",
    "The airfield's edge": "Before noon. North of the neck, the Twenty-seventh Marines reach the edges of the first airfield. The Twenty-third claws several hundred yards toward the airstrip, past two huge concrete pillboxes. On the right, a battalion of the Twenty-fifth is fighting up the cliffs of the Rock Quarry.",
    "3/28 lands": "Ten past twelve. The Twenty-eighth's Third Battalion is ordered ashore on Green. By six minutes past one it is all ashore, and it goes into the line facing Suribachi.",
    "The reserves": "Two o'clock. The reserves come in over the crowded beaches: the Twenty-sixth Marines a battalion at a time, then two battalions of the Twenty-fourth. The artillery follows. Batteries are in place before dark, though some amphibian trucks swamp with their howitzers.",
    "Toward Suribachi": "A quarter to four. The Twenty-eighth is to attack south toward Suribachi, but it is too late in the day. About five, one battalion gains about a hundred and fifty yards, and pulls back to tie in for the night. On the far right, a company reaches the top of the Quarry at about half past six. Its battalion has lost twenty-two officers and five hundred men.",
    "The first night": "Sunset. The day has cost two thousand four hundred and twenty men. Thirty thousand Marines are ashore. All night the shells and mortars fall on the beaches. Shortly after eleven a barge with thirty-nine Japanese tries to land on the west coast, and riflemen of the Twenty-eighth kill them all. There is no counterattack.",
    "The foot of the mountain": "The twentieth, in a cold rain. Half past eight. The Twenty-eighth attacks Suribachi, two battalions abreast. The tanks take most of the morning to service, and come forward at eleven. By night the regiment has closed nearly forty caves and gained about two hundred yards, for a hundred and sixty-two casualties. Colonel Atsuchi is killed this day or the next. His garrison stays underground. The mountain is taken a cave at a time.",
    "Across the airfield": "North of the neck, the Fifth Division advances eight hundred yards over the open ground west of the airfield, to the coast. The Twenty-third crosses the airfield. On the right, above the Quarry, a battalion breaks through along the cliffs late in the day. Then it loses eleven men to an American air strike, and ninety to an unidentified ship's salvos.",
    "Three battalions abreast": "The twenty-first. Twenty-five past eight. After air strikes and artillery, the Twenty-eighth attacks three battalions abreast, with seven tanks. By evening one battalion is halfway round the mountain on the western shore, another down its eastern base, and the third faces the volcano. It costs thirty-four killed and a hundred and fifty-three wounded.",
    "The 21st Marines land": "Half past eleven. A regiment of the Third Division, the Twenty-first Marines, is ordered ashore over the Yellow beaches. It lands through the afternoon, in a nineteen-knot wind and six-foot surf.",
    "The night infiltrations": "After dark, Japanese twice try to slip through the Twenty-eighth's lines. Mortar men kill some sixty in front of one battalion. A rifle company kills twenty-eight more moving north along the western beach. The Suribachi garrison stays underground.",
    "The shoulder of the mountain": "The twenty-second, in a cold, driving rain. The Twenty-eighth reaches the shoulder of Suribachi at all points. Patrols from the east and west coasts meet at Tobiishi Point, the island's southern tip. By half past four the mountain is surrounded, but for four hundred yards of the west coast.",
    "Schrier's patrol": "The twenty-third. Eight o'clock. Lieutenant Harold Schrier assembles forty men to climb the steep north face. His orders: secure the crater, and raise a small flag. They climb warily, sometimes on hands and knees, watched from all over the south of the island, and from the ships.",
    "The flag": "Twenty past ten. The Stars and Stripes go up on the summit. Cheers carry across the island, and the ships sound their whistles. Lowery, the photographer who took its picture, is at once in a firefight with a couple of Japanese.",
    "The second flag": "About three hours later a larger flag, from a landing ship beached near the base of the volcano, goes up on the summit. Joe Rosenthal photographs it. The Twenty-eighth has taken Suribachi in three days, for more than five hundred men on top of three hundred and eighty-five on D-day. The battle for Iwo Jima has another month to run.",
}
assert set(NARRATION) == {c[1] for c in CHAPTERS}, "every chapter has a narration script, and no script lacks a chapter"
# Cues (ADR-0038): words of a chapter's line tied to the moment of the action they name, a sound, or both, in the order
# they are spoken. `at` is the words, and the cue's moment is the first of them. `t` ("day HH:MM") is the time of the
# action, a key of `unit` above: while the line is read, the clock follows the voice to it. `sound` says what is heard,
# and `take` is the library take that stands in for it until Dave auditions it; a sound with no take is on the search list.
# To keep the map to the narrator, reconstructed hours were moved (see sources, "Placed by inference"): the assault
# battalions form five minutes after their last craft, 1/27 reaches the airfield's edge at 11:52, the 23d claws forward
# from 11:53, 3/28 forms at 13:09, 1/26 lands from 14:05, 1/24's first boats are at 14:40, 3/13 is in place at 14:56,
# the caves open at 10:03 and the neck's blockhouses at 10:46, 1/28 fires on the barge at 23:15, the infiltrators reach
# 2/28 at 21:10, and 2/28 and 3/28 are on the shoulder at 11:00 on the 22nd. "The first night" starts at 19:00.
def cue(at_, t=None, unit=None, state=None, sound=None, take=None):
    c = dict(at=at_, t=fmt(sec(D(*t.split(" ", 1)))) if t else None, unit=unit, state=state, sound=sound, take=f"ww2/{take}.m4a" if take else None)
    return {k: v for k, v in c.items() if v is not None}
CUES = {
    "The bombardment": [cue("the ships open the heaviest bombardment", sound="battleships, cruisers and destroyers firing, the shells bursting ashore", take="heavy-9")],
    "The run-in": [cue("Bombers", sound="heavy bombers overhead"),
                   cue("Marine Corsairs strafing low", sound="Corsairs strafing low along the beaches", take="air-30"),
                   cue("under a rolling barrage", sound="the ships' guns firing the rolling barrage", take="heavy-12")],
    "H-hour": [cue("the Twenty-eighth Marines", "19 09:15", "b128", "column"), cue("six thousand Marines are ashore", "19 09:16", "b127", "column")],
    "Kuribayashi's guns": [cue("the guns on the heights open together", "19 10:03", sound="Japanese artillery, mortars and rockets bursting on the beaches", take="heavy-8"),
                           cue("The garrisons fire from their caves", "19 10:13", sound="Japanese machine guns firing from the caves", take="mg-9")],
    "Across the neck": [cue("reach the western shore", "19 10:35", "b128", "firing"),
                        cue("spring to life", "19 10:47", sound="Japanese machine guns opening behind them", take="mg-12")],
    "The airfield's edge": [cue("reach the edges of the first airfield", "19 11:52", "b127", "line"), cue("claws several hundred yards", "19 11:54", "b123", "firing"),
                            cue("fighting up the cliffs", "19 11:58", "b325", "firing")],
    "3/28 lands": [cue("all ashore", "19 13:09", "b328", "column"), cue("goes into the line", "19 13:11", "b328", "column")],
    "The reserves": [cue("Twenty-sixth Marines", "19 14:20", "b126", "line"), cue("two battalions of the Twenty-fourth", "19 14:41"),
                     cue("artillery follows", "19 14:46", "art13", "column"), cue("Batteries are in place", "19 14:56", "art13", "line")],
    "Toward Suribachi": [cue("gains about a hundred", "19 17:10", "b228", "firing"), cue("pulls back to tie in", "19 17:26", "b228", "column"),
                         cue("reaches the top of the Quarry", "19 18:30", "b325", "firing")],
    "The first night": [cue("the shells and mortars fall", "19 20:15", sound="Japanese shells and mortar bombs bursting on the beaches", take="heavy-6"),
                        cue("riflemen of the Twenty-eighth kill them all", "19 23:16", "b128", "firing", sound="Marine rifles and a machine gun at the water's edge", take="volley-22")],
    "The foot of the mountain": [cue("attacks Suribachi", "20 09:15", "b228", "firing"),
                                 cue("forward at eleven", "20 11:01", "c5tk", "column", sound="Shermans moving up", take="engine-3")],
    "Across the airfield": [cue("advances eight hundred yards", "20 13:05", "b327", "firing"), cue("crosses the airfield", "20 14:30", "b224", "firing"),
                            cue("breaks through along the cliffs", "20 15:40", "b124", "firing"),
                            cue("American air strike", "20 16:10", "b124", "firing", sound="American aircraft strafing and bombing the battalion", take="air-31"),
                            cue("ship's salvos", "20 16:30", "b124", "firing", sound="a ship's salvos landing on the battalion", take="heavy-7")],
    "Three battalions abreast": [cue("air strikes", sound="Corsairs bombing the foot of the mountain", take="air-32"),
                                 cue("artillery", sound="the 13th Marines' 105 mm howitzers", take="gun-4"),
                                 cue("attacks three battalions abreast", "21 08:30", "b128", "firing"),
                                 cue("with seven tanks", "21 08:32", "c5tk", "column", sound="Shermans moving up with the infantry", take="engine-2")],
    "The 21st Marines land": [cue("lands through the afternoon", "21 12:01")],
    "The night infiltrations": [cue("try to slip through", "21 21:03", "jinf", "charge"),
                                cue("Mortar men kill", "21 21:11", "b228", "firing", sound="60 mm mortar bombs bursting in front of the line", take="heavy-5"),
                                cue("rifle company kills", "21 21:14", "b128", "firing", sound="a rifle company firing along the beach", take="volley-23")],
    "The shoulder of the mountain": [cue("reaches the shoulder of Suribachi", "22 11:00", "b328", "line"), cue("the mountain is surrounded", "22 16:30", "b128", "line")],
    "Schrier's patrol": [cue("assembles forty men", "23 08:00", "schrier", "column"), cue("They climb warily", "23 08:10", "schrier", "skirmish")],
    "The flag": [cue("go up on the summit", "23 10:20", "schrier", "skirmish"),
                 cue("Cheers carry across the island", sound="cheers carrying across the island"),
                 cue("ships sound their whistles", sound="ships' whistles offshore"),
                 cue("in a firefight", "23 10:23", "schrier", "firing", sound="a short firefight on the rim, rifles", take="volley-24")],
}
assert set(CUES) <= set(NARRATION), set(CUES) - set(NARRATION)
events = [dict(t=t, title=a, text=b, narration=NARRATION[a], **({"joined": True} if a in JOINED else {}), **({"brief": True} if a in BRIEF else {}),
               at=[round(at_[0]), round(at_[1])], view=v, speed=s, **({"when": w} if w else {}), **({"cues": CUES[a]} if a in CUES else {})) for t, a, b, at_, v, s, w in CHAPTERS]
for e in events:  # without `when` the card speaks the nearest hour, so it must be near the frame's clock
    s = sec(e["t"]) % 86400; hh = [n % 12 or 12 for n in (s // 3600, s // 3600 + 1)]; num = re.search(r"\d+", e.get("when", ""))
    assert not num or int(num[0]) % 12 in [h % 12 for h in hh], (e["t"], e["when"], "the card's hour is not the frame's")
    assert "when" in e or abs(s - math.floor(s / 3600 + 0.5) * 3600) <= 15 * 60, (e["t"], e["title"], "give it a when")
    assert e["speed"] in (1, 2, 5, 10, 20, 30, 60, 120, 300, 600, 1800, 3600, 7200), (e["title"], e["speed"])
    assert max(map(abs, e["at"])) + e["view"] / 4 < HALF_EXTENT + 1000, (e["title"], "a frame off the map")
assert [sec(e["t"]) for e in events] == sorted(sec(e["t"]) for e in events)

OUTCOME = {"result": "The 28th Marines took Mount Suribachi on 23 February; the battle for Iwo Jima went on until late March", "losses": [
    ["us", "2,420 in V Amphibious Corps on D-day: 501 killed, 1,755 wounded, 47 dead of wounds, 18 missing and 99 combat fatigue. The 28th Marines lost 385 crossing the neck on D-day and 519 more from 20 to 23 February (Bartley gives 510). 3/25 lost 22 officers and 500 men at the Quarry on D-day."],
    ["japan", "1,231 of Suribachi's garrison were counted dead by 23 February, and hundreds more were sealed inside caves and blockhouses. Atsuchi died on the 20th or 21st."]],
    "note": "The garrisons fought from caves and tunnels and are drawn as the cave mouths they fired from, not as counters. Times are the record's; no source read names the zone, and the replay takes them as UTC+9. The fight for the rest of the island, off this map, lasted until 26 March."}
SOURCES = [
    "Joseph H. Alexander, <i>Closing In: Marines in the Seizure of Iwo Jima</i> (Marines in World War II Commemorative Series, USMC History and Museums Division, 1994), read in its <a href='https://github.com/GITenberg/Closing-In-Marines-in-the-Seizure-of-Iwo-Jima_49080' target='_blank'>Project Gutenberg text</a>: the plan, the landing, the guns at 10:00, the neck, the reserves, Suribachi's defences and garrison, D+1 to D+4, the flags, and D-day's losses. Its maps by E. L. Wilson (Landing Plan; VAC Front Lines D-Day with the 28th's lines for D+1 to D+3; Japanese Defense Sectors) were georeferenced to the ground within 100 to 150 m.",
    "Whitman S. Bartley, <a href='https://www.ibiblio.org/hyperwar/USMC/USMC-M-IwoJima/index.html' target='_blank'><i>Iwo Jima: Amphibious Epic</i></a> (USMC Historical Branch, 1954), read in full on HyperWar: chapters 1 to 5 and Appendices II to VI. The bombardment at 06:40, the first wave at 09:02, 3/28's and the reserves' landings, the 26th's release at 09:55, 2/24, 1/24 and 3/24, L/3/25 on the Quarry at 18:30, the barge at 23:15, the D+1 attack and its 162 casualties, the corps' attacks on D+1 to D+4 and their hours, the night infiltrations of 21 to 22 February, the ring round Suribachi by 16:30 on 22 February, the patrols and the flag at 10:20 on the 23rd, and the Japanese order of battle. Its map IV, \"Progress of the Attack, VAC Front Lines D-Day--D-plus 5\", was georeferenced within about 150 m: Airfield No. 1 and the corps' lines north of the neck for D+1 to D+4 are traced from it.",
    "George W. Garand and Truman R. Strobridge, <a href='https://www.ibiblio.org/hyperwar/USMC/IV/index.html' target='_blank'><i>Western Pacific Operations</i></a> (History of U.S. Marine Corps Operations in World War II, vol. IV, 1971), read in full on HyperWar: Part VI chapters 4 to 6 and Appendices F and G. 2/28 at 09:35, B Company at the west shore at 10:35, the 15:45 attack called off, C Company's tanks at 11:30, the 13th and 14th Marines' batteries, the 28th's D-day 385 and its 519 from D+1 to D+4, the D+2 gains and losses, the 21st Marines' landing, the 1,231 Japanese dead counted, and the battalion commanders [App. G]. Each battalion is drawn at the table-of-organization strength of 918, 37 officers and 881 men [App. F], not a landing strength, which no source read gives.",
    "Samuel Eliot Morison, <a href='https://www.ibiblio.org/hyperwar/USN/USN-Ops-XIV/USN-XIV-3.html' target='_blank'><i>Victory in the Pacific, 1945</i></a> (History of United States Naval Operations in World War II, vol. XIV, 1960), chapter 3, read on HyperWar: the bombardment at 06:40, \"Land the Landing Force\" at 06:45, the line of departure 4,000 yards out, the first wave away at 08:30 and H-hour.",
    "The 28th Marines' D-day and D+3 reports, transcribed in <a href='https://www.recordsofwar.com/iwojimahistory/daily/Dday.htm' target='_blank'>The Iwo Jima Operation's daily summaries</a> (recordsofwar.com), read only through search summaries: the hour of the 28th's attack on 22 February, 08:35, which the books do not give.",
    "Terrain: " + T["source"] + ", 30 m. A surface model of 2010 to 2015. The island has risen since 1945; the coast is drawn where the 1945 map puts it, and the land the sea has given up since is drawn as sea. Heights near the coast are today's.",
    "Placed by inference, not from the sources: the aircraft types the record does not name, set for the sound only; every cave mouth (no source read places a single one); the beaches' landing craft counts and forming-up times; the first boats' hours of 1/24, 3/24, 2/26, 3/26 and 2/14; each battalion's place along its regiment's stretch of the day's line, the reserves 200 to 400 m behind, and how each day's advance ran between the recorded hours; 2/24 drawn leading the 23d's attack on 20 February and relieving 1/25 on the 23rd; 1/27 as the 27th's third battalion on line on 21 February; the hour of the night infiltration and of the mortar men's and C Company's fire; the hour each cave opened on D-day (after 10:00, the neck's blockhouses once 1/28 was across); the hours 1/27 reached the airfield's edge on D-day and 2/28 and 3/28 the shoulder on 22 February; the split of the 28th's 170 casualties between 22 and 23 February. 3/27's beach is not recorded; Red 1 behind 2/27 is inferred. Battalion strengths are the table of organization's 918. The northern regiments' lines after D-day are traced from Bartley's map IV, within about 150 m.",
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
battle["sound"] = {"kit": {"us": "us", "japan": "jp"}}
json.dump(battle, open(HERE + "battle.json", "w"), indent=1, ensure_ascii=False)
print(len(units), "units,", len(events), "chapters,", len(features), "features,", len(changed), "cells changed to the 1945 coast")
for e in events:  # which units each chapter's frame holds at its moment
    r = e["view"] / 2; inside_ = [u["id"] for u in units if state_at(u["id"], e["t"]) not in (None, "hidden") and abs(pose(u["id"], e["t"])[0] - e["at"][0]) <= r and abs(pose(u["id"], e["t"])[1] - e["at"][1]) <= r]
    print(f"{e['t']} {e['title']}: {' '.join(inside_)}")
