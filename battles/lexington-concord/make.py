# Builds battles/lexington-concord/battle.json and fits terrain.json. Run from the repo root:
# python3 battles/lexington-concord/make.py
# Local metres from 42.4066N 71.2238W (x east, y north). The 28 km square holds the whole road: Boston Common and
# the Back Bay, Lechmere Point, the Charlestown road through Somerville, Menotomy, Lexington, the road through Lincoln,
# Concord with its two bridges and the Barrett farm, Percy's road out over Boston Neck, Roxbury, Brookline and the
# Great Bridge, and Charlestown Neck and Bunker Hill. Every place is kept in latitude and longitude and converted
# once. Anchors are the National Park Service's place points, Wikipedia's infobox points and the markers, as the
# research note (docs/plans/research/lexington-concord-research.md) gives them; the rest of each road is placed
# along the modern street within 200 to 300 m and its stretches are labelled "about here".
import heapq, json, math, re
HERE = "battles/lexington-concord/"
LAT0, LON0 = 42.4066, -71.2238
KX, KY = 111320 * math.cos(math.radians(LAT0)), 111320  # tools/fetch_terrain.py's metres per degree
def M(lat, lon): return (round((lon - LON0) * KX), round((lat - LAT0) * KY))

# ---- terrain: the fit, once ----
# The 3DEP export squares its pixels in degrees: asked for 28 km by 28 km at 42.4 N it returns rows that span
# 42.2363 to 42.5769 N, 37.9 km. The note's command fetches 1083 columns, so each row is 35.0 m tall; this cuts the
# middle 800 rows and resamples the 1083 columns to 800, for an 800 x 800 grid at 35 m. It marks the grid `fitted`;
# to change it, fetch the grid again with the note's command.
HALF, SP, N = 14000, 35.0, 800
T = json.load(open(HERE + "terrain.json"))
if not T.get("fitted"):
    n, Z = T["cols"], T["z"]; dlon = HALF / KX; cell = 2 * dlon / n  # degrees per fetched pixel, both ways
    def bilinear(fr, fc):
        r0, c0 = max(0, min(n - 2, math.floor(fr))), max(0, min(n - 2, math.floor(fc))); v, u = fr - r0, fc - c0
        a, b, c, d = Z[r0 * n + c0], Z[r0 * n + c0 + 1], Z[(r0 + 1) * n + c0], Z[(r0 + 1) * n + c0 + 1]
        return (a * (1 - u) + b * u) * (1 - v) + (c * (1 - u) + d * u) * v
    z = []
    for r in range(N):
        fr = (dlon - (HALF - (r + 0.5) * SP) / KY) / cell - 0.5
        for c in range(N): z.append(round(bilinear(fr, ((-HALF + (c + 0.5) * SP) / KX + dlon) / cell - 0.5), 1))
    T.update(cols=N, rows=N, spacing=SP, z=z, fitted="the 3DEP export's rows span 37.9 km for 28; the middle 28 km cut and resampled to 800 x 800 at 35 m (battles/lexington-concord/make.py)")
    json.dump(T, open(HERE + "terrain.json", "w"), separators=(",", ":"))
assert (T["cols"], T["rows"], T["spacing"]) == (N, N, SP)
def z(p):
    c, r = int((p[0] + HALF) / SP), int((HALF - p[1]) / SP)
    return T["z"][r * N + c] if 0 <= c < N and 0 <= r < N else 999

# ---- plane geometry ----
def unit(v): L = math.hypot(*v); return (v[0] / L, v[1] / L)
def heading(a, b): return round(math.degrees(math.atan2(b[0] - a[0], b[1] - a[1])) % 360)
def inside(p, poly):
    c, (x, y) = False, p
    for (xa, ya), (xb, yb) in zip(poly, poly[-1:] + poly[:-1]):
        if (ya > y) != (yb > y) and x < xa + (xb - xa) * (y - ya) / (yb - ya): c = not c
    return c
def length(pts): return sum(math.dist(a, b) for a, b in zip(pts, pts[1:]))
def point(pts, s):  # the point s metres along a polyline
    for a, b in zip(pts, pts[1:]):
        L = math.dist(a, b)
        if s <= L or b is pts[-1]: t = unit((b[0] - a[0], b[1] - a[1])); return (a[0] + t[0] * min(s, L), a[1] + t[1] * min(s, L))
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
    out = [(round(x), round(y)) for x, y in out]
    return out if s0 <= s1 else out[::-1]
def beside(pts, off):  # a polyline `off` metres to the left of its direction of travel (negative: to the right)
    out = []
    for i, p in enumerate(pts):
        a, b = pts[max(0, i - 1)], pts[min(len(pts) - 1, i + 1)]; t = unit((b[0] - a[0], b[1] - a[1]))
        out.append((round(p[0] - t[1] * off), round(p[1] + t[0] * off)))
    return out
def label_on(p, q, off=0):  # a label rotated along the line p-q at p, `off` metres to its left
    t = unit((q[0] - p[0], q[1] - p[1])); return dict(at=[round(p[0] - t[1] * off), round(p[1] + t[0] * off)], rot=round(math.degrees(math.atan2(t[1], t[0]))))
def off(p, dx, dy): return (round(p[0] + dx), round(p[1] + dy))

# ---- places ----
PLACES = {
    # the National Park Service's place points
    'meriam': (42.459480, -71.324192), 'muster': (42.470588, -71.354273), 'grave_angle': (42.455343, -71.297986),
    'revenge': (42.450714, -71.270426), 'bluff': (42.447506, -71.265092), 'fiske': (42.448117, -71.258755),
    # Wikipedia's infobox points; the North Bridge is Wikipedia's, on the DEM's river, since the park's point is its
    # Monument Street car park 200 m east of the bridge
    'bridge': (42.4690, -71.3510), 'wright': (42.46000, -71.34917), 'punkatasset': (42.481483, -71.346726),
    'barrett': (42.472925, -71.380794), 'brooks': (42.45278, -71.30694), 'green': (42.44944, -71.23139),
    'munroe': (42.441333, -71.216278), 'russell': (42.41611, -71.15861), 'great_bridge': (42.369, -71.123),
    # the markers: the Foot of the Rocks (Historical Marker Project), Prospect Hill (Waymarking), the 1880 landing stone
    'rocks': (42.42408, -71.17815), 'prospect': (42.3818, -71.0934), 'lechmere': (42.3700, -71.0790),
    # an NPS photograph's point for the Hartwell Tavern, within 150 m
    'hartwell': (42.4534, -71.2960),
    # battles/bunker-hill/make.py after Frothingham: the Neck and Bunker Hill
    'neck': (42.38464, -71.07352), 'bunker': (42.38123, -71.06651),
    # the note's placements on the modern streets, 100 to 300 m
    'common': (42.3555, -71.0700), 'tremont': (42.3540, -71.0640), 'roxbury': (42.3302, -71.0947), 'brookline': (42.3325, -71.1167),
    'harvard': (42.3734, -71.1189), 'kents': (42.3925, -71.1265), 'menotomy': (42.4153, -71.1563), 'winter': (42.3955, -71.0880),
    'union': (42.3797, -71.0950), 'alewife': (42.4005, -71.1375),
}
P = {k: M(*v) for k, v in PLACES.items()}

# ---- water ----
WATER = 0.6  # the hydro-flattened Charles, the Mystic, Spy Pond and Fresh Pond read 0.6 m or less
# The Back Bay in 1775, about here: tidal flats north of Boston Neck, from the Common's west edge (Charles Street, the
# 1775 shore) to the Brookline and Roxbury shores and the Charles. The modern ground has it filled.
BACK_BAY = [M(*p) for p in [(42.3600, -71.0716), (42.3557, -71.0711), (42.3518, -71.0705), (42.3478, -71.0700), (42.3440, -71.0712),
                            (42.3395, -71.0795), (42.3368, -71.0880), (42.3385, -71.0960), (42.3440, -71.1010), (42.3500, -71.1060),
                            (42.3556, -71.1030), (42.3580, -71.0900), (42.3600, -71.0800)]]
def wet(p): return z(p) <= WATER or inside(p, BACK_BAY)
def ashore(p): return not any(wet((p[0] + dx, p[1] + dy)) for dx, dy in ((0, 0), (15, 0), (-15, 0), (0, 15), (0, -15)))
def dry(p, reach=150):  # the nearest ground 15 m clear of the water within reach: the 35 m grid blurs the shore
    if ashore(p): return p
    return min(((p[0] + dx, p[1] + dy) for dx in range(-reach, reach + 1, 10) for dy in range(-reach, reach + 1, 10) if ashore((p[0] + dx, p[1] + dy))), key=lambda q: math.dist(p, q))
for k in ('common', 'lechmere', 'neck'): P[k] = dry(P[k])
BRIDGED = [P['great_bridge']]  # the Great Bridge carries the road over the Charles: a leg may cross the water within 80 m of it
for k, p in P.items(): assert p in BRIDGED or (ashore(p) and max(map(abs, p)) < HALF), (k, p, "an anchor in the water or off the map")

# ---- the Concord rivers, traced along the DEM's valley floor ----
# The cheapest path between two points on the grid, where a cell costs more the higher it stands above the river:
# the Concord, Sudbury and Assabet are not flattened to the `water` level, so they are drawn as creeks.
def trace(a, b, floor, scale=0.7, pad=700):
    x0, x1, y0, y1 = min(a[0], b[0]) - pad, max(a[0], b[0]) + pad, min(a[1], b[1]) - pad, max(a[1], b[1]) + pad
    cell = lambda p: (int((p[0] + HALF) / SP), int((HALF - p[1]) / SP))
    xy = lambda c, r: (-HALF + (c + 0.5) * SP, HALF - (r + 0.5) * SP)
    src, dst = cell(a), cell(b); dist, prev, q = {src: 0}, {}, [(0, src)]
    while q:
        d, (c, r) = heapq.heappop(q)
        if (c, r) == dst: break
        if d > dist[(c, r)]: continue
        for dc, dr in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
            nc, nr = c + dc, r + dr; p = xy(nc, nr)
            if not (x0 <= p[0] <= x1 and y0 <= p[1] <= y1): continue
            nd = d + math.hypot(dc, dr) * math.exp(max(0, T["z"][nr * N + nc] - floor) / scale)
            if nd < dist.get((nc, nr), 1e18): dist[(nc, nr)], prev[(nc, nr)] = nd, (c, r); heapq.heappush(q, (nd, (nc, nr)))
    path, k = [], dst
    while k != src: path.append(xy(*k)); k = prev[k]
    path = [a] + [(round(x), round(y)) for x, y in reversed(path)] + [b]
    return [p for i, p in enumerate(path) if i % 4 == 0 or i == len(path) - 1]
EGG_ROCK = (-11230, 6423)  # where the Sudbury and the Assabet meet: the note's DEM reading of Egg Rock
SUDBURY = trace((-11375, 3000), EGG_ROCK, 34.3)
CONCORD_R = trace(EGG_ROCK, P['bridge'], 34.3) + trace(P['bridge'], (-7300, 10500), 34.3)[1:]
ASSABET = trace((-13980, 6900), EGG_ROCK, 36.0, scale=1.2)
# The South Bridge, about here: where Main Street, west-south-west out of the centre, meets the Sudbury.
S_BRIDGE = min(SUDBURY, key=lambda p: abs(heading(P['wright'], p) - 255) * 30 + abs(math.dist(P['wright'], p) - 1300))
P['south_bridge'] = S_BRIDGE

# ---- roads ----
LL = lambda *pts: [M(*p) for p in pts]
# The Concord road: Lexington Road out of the centre to Meriam's Corner, then the Battle Road through Lincoln past the
# Brooks houses, the bend at Elm Brook Hill, the Hartwell Tavern, Parker's Revenge, the Bluff and Fiske Hill into
# Lexington. The road runs just south of the park's hill points.
CONCORD_RD = [P['wright']] + LL((42.4599, -71.3400), (42.4597, -71.3310)) + [P['meriam']] + LL((42.4565, -71.3160)) + [off(P['brooks'], 0, -40)] \
    + LL((42.4545, -71.3015)) + [off(P['grave_angle'], 30, -50)] + [off(P['hartwell'], 0, -40)] + LL((42.4518, -71.2880), (42.4508, -71.2790)) \
    + [off(P['revenge'], 0, -110), off(P['bluff'], 0, -80), off(P['fiske'], 0, -200)] + LL((42.4470, -71.2500), (42.4485, -71.2410)) + [P['green']]
# The Menotomy road, Massachusetts Avenue: the Green, the Munroe Tavern, the Foot of the Rocks, the Russell house,
# the meeting-house, Alewife Brook, North Cambridge where Kent's Lane leaves it, and on to Harvard Square.
MENOTOMY_RD = [P['green']] + LL((42.4470, -71.2262)) + [P['munroe']] + LL((42.4368, -71.2080), (42.4318, -71.1985), (42.4278, -71.1890)) + [P['rocks']] \
    + LL((42.4195, -71.1683)) + [off(P['russell'], 20, 60), P['menotomy']] + LL((42.4095, -71.1485)) + [P['alewife']] + LL((42.3965, -71.1315)) \
    + [P['kents']] + LL((42.3884, -71.1191), (42.3805, -71.1188)) + [P['harvard']]
# Kent's Lane and the road to Charlestown, about here: from North Cambridge east by Union Square and the foot of
# Prospect Hill to the Neck and Bunker Hill.
CHARLESTOWN_RD = [P['kents']] + LL((42.3893, -71.1150), (42.3858, -71.1050)) + [P['union']] + LL((42.3805, -71.0880), (42.3828, -71.0810)) + [P['neck'], P['bunker']]
CAUSEWAY = [P['lechmere']] + LL((42.3742, -71.0842), (42.3778, -71.0905)) + [P['union']]  # from the landing over the marsh, about here
# Boston Neck to Roxbury, Brookline, the Great Bridge and Harvard Square: Dawes's road, which Percy took out.
NECK_RD = [P['tremont']] + LL((42.3520, -71.0630), (42.3445, -71.0662), (42.3380, -71.0752), (42.3318, -71.0815), (42.3293, -71.0838)) + [P['roxbury']] \
    + LL((42.3318, -71.1050)) + [P['brookline']] + LL((42.3420, -71.1218), (42.3530, -71.1300), (42.3620, -71.1288)) + [P['great_bridge'], P['harvard']]
# Monument Street to the North Bridge, and over it past the Muster Field to the Barrett farm (the road Parsons took).
BRIDGE_RD = [P['wright']] + LL((42.4640, -71.3500)) + [P['bridge']] + LL((42.4697, -71.3528)) + [off(P['muster'], 0, -60)] + LL((42.4720, -71.3620), (42.4730, -71.3720)) + [P['barrett']]
MAIN_ST = [P['wright']] + LL((42.4590, -71.3540)) + [S_BRIDGE, off(S_BRIDGE, -500, 100)]
ROADS = dict(concord=CONCORD_RD, menotomy=MENOTOMY_RD, charlestown=CHARLESTOWN_RD, causeway=CAUSEWAY, neck=NECK_RD, bridge=BRIDGE_RD, main=MAIN_ST)

features = [
    dict(type="water", poly=BACK_BAY),
    dict(type="creek", name="Concord River", pts=CONCORD_R, **label_on(CONCORD_R[len(CONCORD_R) * 3 // 4], CONCORD_R[len(CONCORD_R) * 3 // 4 + 1], 120)),
    dict(type="creek", name="Sudbury River", pts=SUDBURY, **label_on(SUDBURY[len(SUDBURY) // 3], SUDBURY[len(SUDBURY) // 3 + 1], 120)),
    dict(type="creek", name="Assabet River", pts=ASSABET, **label_on(ASSABET[len(ASSABET) // 3], ASSABET[len(ASSABET) // 3 + 1], 120)),
    dict(type="road", name="the road to Concord", pts=CONCORD_RD, **label_on(CONCORD_RD[2], CONCORD_RD[3], 60)),
    dict(type="road", name="the road to Menotomy and Cambridge", pts=MENOTOMY_RD, **label_on(MENOTOMY_RD[5], MENOTOMY_RD[6], 70)),
    dict(type="road", name="Kent's Lane and the road to Charlestown (about here)", pts=CHARLESTOWN_RD, **label_on(CHARLESTOWN_RD[1], CHARLESTOWN_RD[2], 70)),
    dict(type="road", name="over the marsh from Lechmere Point (about here)", pts=CAUSEWAY),
    dict(type="road", name="Boston Neck and the road to Roxbury, Brookline and Cambridge", pts=NECK_RD, **label_on(NECK_RD[7], NECK_RD[8], -70)),
    dict(type="road", name="the road over the North Bridge to Barrett's", pts=BRIDGE_RD),
    dict(type="road", name="the road to the South Bridge", pts=MAIN_ST),
    dict(name="Concord", at=list(off(P['wright'], 0, -330))),
    dict(name="the North Bridge", at=list(off(P['bridge'], 210, 40))),
    dict(name="the South Bridge (about here)", at=list(off(S_BRIDGE, -40, -150))),
    dict(name="Punkatasset Hill", at=list(off(P['punkatasset'], 0, 150))),
    dict(name="the Muster Field", at=list(off(P['muster'], -150, 140))),
    dict(name="Colonel Barrett's farm", at=list(off(P['barrett'], 0, 150))),
    dict(name="Meriam's Corner", at=list(off(P['meriam'], 0, 140))),
    dict(name="Brooks Hill (about here)", at=list(off(P['brooks'], 0, -260))),
    dict(name="Elm Brook Hill, the Bloody Angle", at=list(off(P['grave_angle'], 0, 170))),
    dict(name="Hartwell Tavern (about here)", at=list(off(P['hartwell'], 230, 110))),
    dict(name="Parker's Revenge", at=list(off(P['revenge'], 0, 170))),
    dict(name="the Bluff", at=list(off(P['bluff'], 120, -230))),
    dict(name="Fiske Hill", at=list(off(P['fiske'], 160, 150))),
    dict(name="Lexington Green", at=list(off(P['green'], 0, 150))),
    dict(name="Munroe Tavern", at=list(off(P['munroe'], 220, -100))),
    dict(name="the Foot of the Rocks", at=list(off(P['rocks'], -180, -170))),
    dict(name="Jason Russell's house", at=list(off(P['russell'], -60, -170))),
    dict(name="Menotomy", at=list(off(P['menotomy'], 300, 300))),
    dict(name="Cambridge", at=list(off(P['harvard'], 450, 0))),
    dict(name="the Great Bridge", at=list(off(P['great_bridge'], -380, -140))),
    dict(name="Prospect Hill", at=list(off(P['prospect'], 0, 170))),
    dict(name="Winter Hill (about here)", at=list(off(P['winter'], 0, 170))),
    dict(name="Lechmere Point (about here)", at=list(off(P['lechmere'], 120, 200))),
    dict(name="Charlestown Neck", at=list(off(P['neck'], -200, 160))),
    dict(name="Bunker Hill", at=list(off(P['bunker'], 0, -170))),
    dict(name="Boston Common", at=list(off(P['tremont'], 0, 180))),
    dict(name="Boston Neck (about here)", at=list(off(P['tremont'], 300, -1000))),
    dict(name="Roxbury", at=list(off(P['roxbury'], 0, -170))),
    dict(name="Brookline (about here)", at=list(off(P['brookline'], 0, -170))),
    dict(name="the Back Bay (about here)", at=list(M(42.3480, -71.0870))),
    dict(name="Charles River", **label_on(M(42.3660, -71.1430), M(42.3640, -71.1360))),
    dict(name="Mystic River", **label_on(M(42.4000, -71.0840), M(42.3960, -71.0760))),
    dict(name="Spy Pond", at=list(M(42.4095, -71.1525))),
    dict(name="Fresh Pond", at=list(M(42.3845, -71.1480))),
    dict(name="to Bedford", at=list(off(P['meriam'], 300, 1500))),
    dict(name="to Sudbury", at=list(off(P['wright'], -1500, -2600))),
    dict(name="to Woburn", at=list(off(P['green'], 1800, 2500))),
    dict(name="to Watertown", at=list(off(P['menotomy'], -2600, -3000))),
]
for f in features:
    if "at" in f and f.get("name") and not any(w in f["name"] for w in ("River", "Pond", "Back Bay")):
        assert ashore(f["at"]) and max(map(abs, f["at"])) < HALF - 50, (f["name"], f["at"], "a label in the water or off the map")

# ---- order of battle: (id, side, short, name, commander, type, strength, extra) ----
# British: Smith's 700 (NPS) as the note splits them: Laurie's 96 (NPS), seven companies of 270 at the North Bridge
# (NPS) less Laurie's for Parsons, the other three light companies and the grenadiers set to make the 700. Percy's
# "something less than one thousand" (Colonial Society) split by the note. Americans: the strengths the note tags, and
# its split of the 3,960 engaged (American Battlefield Trust) for the rest.
OOB = [
    ("laurie", "british", "Laurie", "Three light companies under Laurie, which held the North Bridge", "Capt. Walter Laurie", "light_infantry", 96, {}),
    ("parsons", "british", "Parsons", "Four light companies under Parsons, sent to the Barrett farm", "Capt. Lawrence Parsons, 10th", "light_infantry", 174, {}),
    ("pole", "british", "Pole", "The other three light companies; Pole held the South Bridge", "Capt. Mundy Pole, 10th", "light_infantry", 100, {}),
    ("grenadiers", "british", "Grenadiers", "The eleven grenadier companies, Smith's main body", "Lt. Col. Francis Smith, 10th; Maj. John Pitcairn, Marines", "infantry", 330, {}),
    ("r4", "british", "4th", "4th Foot (King's Own), its battalion companies, in Percy's brigade", "not named in the sources read", "infantry", 230, {}),
    ("r23", "british", "23rd", "23rd Foot (Royal Welch Fusiliers), its battalion companies, in Percy's brigade", "not named in the sources read", "infantry", 230, {}),
    ("r47", "british", "47th", "47th Foot, its battalion companies, in Percy's brigade", "not named in the sources read", "infantry", 230, {}),
    ("marines", "british", "Marines", "1st Battalion of Marines, in Percy's brigade", "not named in the sources read", "infantry", 280, {}),
    ("guns", "british", "6-pounders", "Royal Artillery: Percy's two 6-pounders", "not named in the sources read", "artillery", 30, dict(guns=2)),
    ("lexington", "american", "Lexington", "Lexington's company", "Capt. John Parker", "militia", 77, {}),
    ("acton", "american", "Acton", "Acton minute company", "Capt. Isaac Davis (killed)", "militia", 38, {}),
    ("concord", "american", "Concord", "Concord's two minute companies", "Capts. David Brown and Charles Miles", "militia", 100, {}),
    ("bridge_cos", "american", "Barrett", "The other companies at the North Bridge: Concord's militia, Lincoln's and the towns round", "Col. James Barrett; Maj. John Buttrick", "militia", 262, {}),
    ("reading", "american", "Reading", "Reading, Chelmsford and Billerica companies", "Capt. John Brooks, Reading minute company", "militia", 400, {}),
    ("sudbury", "american", "Sudbury", "Sudbury and Framingham companies", "not named in the sources read", "militia", 400, {}),
    ("woburn", "american", "Woburn", "Woburn companies", "Maj. Loammi Baldwin", "militia", 250, {}),
    ("essex", "american", "Essex", "Essex companies at Menotomy: Danvers, Peabody, Beverly and Lynn", "Capt. Gideon Foster and others", "militia", 330, {}),
    ("heath", "american", "Heath", "Companies from the south and west at Menotomy: Needham, Dedham, Watertown, Roxbury, Brookline and others", "Brig. Gen. William Heath", "militia", 1050, {}),
    ("cambridge", "american", "Cambridge", "Cambridge and nearby companies", "not named in the sources read", "militia", 400, {}),
    ("pickering", "american", "Pickering", "Pickering's Essex regiment", "Col. Timothy Pickering", "militia", 700, {}),
]
BASE = {row[0]: row for row in OOB}

# ---- the clock: 18 and 19 April 1775, local mean time ----
def sec(t):  # "HH:MM" on the 19th, "18 HH:MM" on the 18th, or a key's own "1775-04-DD HH:MM"; seconds from midnight on the 18th
    if t.startswith("1775-"): d, hm = int(t[8:10]), t[11:]
    elif " " in t: d, hm = t.split(); d = int(d)
    else: d, hm = 19, t
    h, m, *s = map(int, hm.split(":")); return (d - 18) * 86400 + h * 3600 + m * 60 + (s[0] if s else 0)
def fmt(s): s = int(round(s)); d, r = divmod(s, 86400); return f"1775-04-{18 + d:02d} {r // 3600:02d}:{r % 3600 // 60:02d}" + (f":{r % 60:02d}" if r % 60 else "")
def plus(t, mins): return fmt(sec(t) + mins * 60)
START, END = "18 22:00", "20:00"

# ---- movement ----
KEYS = {}
def K(t, p, **kw): return dict(t=fmt(sec(t)), x=round(p[0]), y=round(p[1]), **kw)
def carried(id, f): return next((k[f] for k in reversed(KEYS.get(id, [])) if f in k), {"state": "line", "strength": BASE[id][6]}.get(f))
def keys(id, ks):  # every leg starts where the unit stands, unless it is coming out of hiding
    have = KEYS.setdefault(id, [])
    if have and ks:
        a, b = have[-1], ks[0]
        assert sec(b["t"]) >= sec(a["t"]), (id, a["t"], b["t"], "a key before the last one")
        assert carried(id, "state") == "hidden" or (a["x"], a["y"]) == (b["x"], b["y"]), (id, a["t"], b["t"], "a leg must start where the unit stands")
        if a["t"] == b["t"]: a.update({k: v for k, v in b.items() if k != "t"}); ks = ks[1:]
    have += ks
def last(id): k = KEYS[id][-1]; return (k["x"], k["y"])
def at(id, t, **kw): keys(id, [K(t, last(id), **kw)])  # a change in place
def appear(id, t, p, state="line", **kw): keys(id, [K(t, p, state=state, **kw)])

# Where each unit stands as the night begins, or first comes on the map.
appear("laurie", START, off(P['common'], 60, 40), "column", h=330)
appear("pole", START, off(P['common'], 90, -20), "column", h=330)
appear("parsons", START, off(P['common'], 130, -80), "column", h=330)
appear("grenadiers", START, off(P['common'], 190, -150), "column", h=330)
for i, id in enumerate(("guns", "r4", "r47", "marines", "r23")):
    appear(id, START, off(P['tremont'], 0, -60 * i), "hidden", h=200)
for id, p in (("lexington", P['green']), ("concord", P['wright']), ("bridge_cos", off(P['wright'], 150, 150)), ("acton", P['muster']),
              ("reading", P['meriam']), ("sudbury", P['brooks']), ("woburn", P['grave_angle']), ("essex", P['russell']),
              ("heath", P['menotomy']), ("cambridge", P['harvard']), ("pickering", P['winter'])):
    appear(id, START, off(p, 0, 120), "hidden", h=180)

assert set(KEYS) == set(BASE), set(KEYS) ^ set(BASE)
for id in KEYS:
    if sec(KEYS[id][-1]["t"]) < sec(END): at(id, END)

# ---- assemble and check ----
units = []
TOP = {"infantry": 6, "light_infantry": 6, "militia": 6, "artillery": 6}  # km/h, the fastest any leg may go
CROSSINGS = set()  # (unit, time) of each leg in the boats, from the Common to Lechmere Point
for id, side, short, name, commander, type, strength, extra in OOB:
    ks, state = KEYS[id], None
    for a, b in zip(ks, ks[1:]):
        state = a.get("state", state)
        assert sec(b["t"]) > sec(a["t"]), (id, a["t"], b["t"])
        if state == "hidden": continue
        moved = (a["x"], a["y"]) != (b["x"], b["y"])
        assert not (moved and sec(b["t"]) - sec(a["t"]) > 3 * 3600), (id, a["t"], b["t"], "a march leg over three hours")
        kmh = math.dist((a["x"], a["y"]), (b["x"], b["y"])) / (sec(b["t"]) - sec(a["t"])) * 3.6
        assert kmh <= TOP[type], (id, a["t"], b["t"], f"{kmh:.1f} km/h")
        if (id, a["t"]) in CROSSINGS: continue
        for f in (i / 20 for i in range(1, 20)):
            q = (a["x"] + f * (b["x"] - a["x"]), a["y"] + f * (b["y"] - a["y"]))
            assert not wet(q) or any(math.dist(q, c) < 80 for c in BRIDGED), (id, a["t"], b["t"], q, "a leg through the water")
    state = None
    for k in ks:
        state = k.get("state", state)
        assert state == "hidden" or (ashore((k["x"], k["y"])) and max(abs(k["x"]), abs(k["y"])) < HALF), (id, k["t"], (k["x"], k["y"]), "afloat or off the map")
    units.append(dict(id=id, side=side, name=name, short=short, commander=commander, type=type, strength=strength, keys=ks, **extra))
events = []

battle = dict(
    id="lexington-concord", name="Lexington and Concord", date="1775-04-19", dateText="18 and 19 April 1775",
    place="Lexington, Concord, Lincoln, Menotomy (Arlington), Cambridge and Charlestown, Massachusetts",
    origin=dict(lat=LAT0, lon=LON0), extent=2 * HALF, start=fmt(sec(START)), end=fmt(sec(END)), sunrise="05:13", sunset="18:45",
    speed=60, lapse=1800, menPerDot=5, water=WATER, terrainExaggeration=2, contourInterval=5, trees=dict(density=0.0001),
    wind=dict(x=0.2, y=0.1), view=dict(x=0, y=0, width=2 * HALF),
    palette=dict(ground="#aeb08a", high="#d6d0a4", tree="rgba(60,85,45,0.45)", water="#7f9fc0"),
    sides=dict(american=dict(name="Massachusetts minute men and militia", color="#1f55c4", light="#4a83e6", dark="#122c66"),
               british=dict(name="British regulars (Smith, Pitcairn, Percy)", color="#c02a1f", light="#e2584a", dark="#5e1510")),
    features=features, units=units, events=events,
    sources=[
        "Terrain: " + T["source"] + ", fitted as make.py says.",
    ],
)
json.dump(battle, open(HERE + "battle.json", "w"), indent=1)
print(len(units), "units,", len(events), "events,", len(features), "features,", sum(u["strength"] for u in units if u["side"] == "american"), "Americans,", sum(u["strength"] for u in units if u["side"] == "british"), "British")
print("South Bridge at", S_BRIDGE)
