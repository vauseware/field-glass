# Builds battles/lexington-concord/battle.json. Run from the repo root:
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

# ---- terrain ----
HALF, SP, N = 14000, 35.0, 800
T = json.load(open(HERE + "terrain.json"))
assert (T["cols"], T["rows"], T["spacing"]) == (N, N, SP)
# The Mass Pike's cut across Boston Neck reads below the water line, a blue thread across the 1775 Neck; raise it to
# just above. Only cells in this box at or under the line change, so a second run changes nothing.
(X0, Y0), (X1, Y1) = M(42.3420, -71.0742), M(42.3490, -71.0571)
CUT = [r * N + c for r in range(int((HALF - Y1) / SP), int((HALF - Y0) / SP) + 1)
       for c in range(int((X0 + HALF) / SP), int((X1 + HALF) / SP) + 1) if T["z"][r * N + c] <= 1.2]
if CUT:
    for i in CUT: T["z"][i] = 1.3
    json.dump(T, open(HERE + "terrain.json", "w"), separators=(",", ":"))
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
WATER = 1.2  # the hydro-flattened Charles and Mystic read 0.6 m or less, Spy Pond 0.7 and Fresh Pond 1.1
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
BRIDGED = [P['great_bridge'], P['alewife']]  # the Great Bridge over the Charles and the Menotomy road's bridge over Alewife Brook: a leg may cross the water within 80 m of one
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
# the meeting-house, Alewife Brook, North Cambridge where Beech Street leaves it, and on to Harvard Square.
MENOTOMY_RD = [P['green']] + LL((42.4470, -71.2262)) + [P['munroe']] + LL((42.4368, -71.2080), (42.4318, -71.1985), (42.4278, -71.1890)) + [P['rocks']] \
    + LL((42.4195, -71.1683)) + [off(P['russell'], 20, 60), P['menotomy']] + LL((42.4095, -71.1485)) + [P['alewife']] + LL((42.3965, -71.1315)) \
    + [P['kents']] + LL((42.3884, -71.1191), (42.3805, -71.1188)) + [P['harvard']]
# Beech Street and the road to Charlestown, about here: from North Cambridge east by Union Square and the foot of
# Prospect Hill to the Neck and Bunker Hill.
CHARLESTOWN_RD = [P['kents']] + LL((42.3893, -71.1150), (42.3858, -71.1050)) + [P['union']] + LL((42.3805, -71.0880), (42.3828, -71.0810)) + [P['neck'], P['bunker']]
CAUSEWAY = [P['lechmere']] + LL((42.3742, -71.0842), (42.3778, -71.0905)) + [P['union']]  # from the landing over the marsh, about here
# Boston Neck to Roxbury, Brookline, the Great Bridge and Harvard Square: Dawes's road, which Percy took out.
NECK_RD = [P['tremont']] + LL((42.3520, -71.0630), (42.3445, -71.0662), (42.3418, -71.0683), (42.3380, -71.0752), (42.3318, -71.0815), (42.3293, -71.0838)) + [P['roxbury']] \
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
    dict(type="road", name="Beech Street and the road to Charlestown (about here)", pts=CHARLESTOWN_RD, **label_on(CHARLESTOWN_RD[1], CHARLESTOWN_RD[2], 70)),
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
# British: Smith's 700 (the park): Laurie's 96 and Parsons's 120 (the park), Pole's hundred (Coburn), and the
# grenadiers with the other light companies make the rest. Percy's "about one thousand" (Coburn) split by the note.
# Americans: Coburn's muster-roll counts by town, and the park's 400 at the North Bridge.
OOB = [
    ("laurie", "british", "Laurie", "Three light companies under Laurie, which held the North Bridge", "Capt. Walter Laurie, 43rd", "light_infantry", 96, {}),
    ("parsons", "british", "Parsons", "Light companies under Parsons, sent to the Barrett farm", "Capt. Lawrence Parsons, 10th", "light_infantry", 120, {}),
    ("pole", "british", "Pole", "Pole's party, which held the South Bridge", "Capt. Mundy Pole, 10th", "light_infantry", 100, {}),
    ("grenadiers", "british", "Grenadiers", "The grenadier companies and the other light companies, Smith's main body", "Lt. Col. Francis Smith, 10th; Maj. John Pitcairn, Marines", "infantry", 384, {}),
    ("r4", "british", "4th", "4th Foot (King's Own), its battalion companies, in Percy's brigade", "not named in the sources read", "infantry", 230, {}),
    ("r23", "british", "23rd", "23rd Foot (Royal Welch Fusiliers), its battalion companies, in Percy's brigade", "Lt. Col. Bernard (wounded)", "infantry", 230, {}),
    ("r47", "british", "47th", "47th Foot, its battalion companies, in Percy's brigade", "not named in the sources read", "infantry", 230, {}),
    ("marines", "british", "1st Marines", "1st Battalion of Marines, in Percy's brigade", "not named in the sources read", "infantry", 280, {}),
    ("guns", "british", "6-pounders", "Royal Artillery: Percy's two 6-pounders", "not named in the sources read", "artillery", 30, dict(guns=2)),
    ("lexington", "american", "Parker", "Lexington's company", "Capt. John Parker", "militia", 77, {}),
    ("acton", "american", "Davis", "Acton minute company", "Capt. Isaac Davis (killed)", "militia", 38, {}),
    ("concord", "american", "Brown", "Concord's two minute companies", "Capts. David Brown and Charles Miles", "militia", 104, {}),
    ("bridge_cos", "american", "Buttrick", "The other companies at the North Bridge: Concord's militia, Acton's, Bedford's and Lincoln's", "Col. James Barrett; Maj. John Buttrick", "militia", 258, {}),
    ("reading", "american", "Reading", "Reading, Chelmsford and Billerica companies", "Maj. John Brooks of Reading", "militia", 496, {}),
    ("sudbury", "american", "Sudbury", "Sudbury and Framingham companies", "Capt. Nathaniel Cudworth of Sudbury and others", "militia", 398, {}),
    ("woburn", "american", "Woburn", "Woburn companies", "Maj. Loammi Baldwin", "militia", 255, {}),
    ("essex", "american", "Danvers", "Danvers, Beverly and Lynn companies at Menotomy", "Capt. Gideon Foster and others", "militia", 701, {}),
    ("heath", "american", "Heath", "The other companies at Menotomy: Brookline, Watertown, Roxbury, Dedham, Needham, Medford, Malden and Menotomy", "Brig. Gen. William Heath", "militia", 1078, {}),
    ("cambridge", "american", "Newton", "Newton's companies, and Cambridge's", "Capts. Amariah Fuller and Jeremiah Wiswell and Lt. John Marean of Newton; Capt. Samuel Thatcher of Cambridge", "militia", 296, {}),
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

# Percy's brigade and the militia are off the map until they come on.
for i, id in enumerate(("guns", "r4", "r47", "marines", "r23")):
    appear(id, START, off(P['tremont'], 0, -60 * i), "hidden", h=200)
for id, p in (("lexington", P['green']), ("concord", P['wright']), ("bridge_cos", off(P['wright'], 150, 150)), ("acton", P['muster']),
              ("reading", P['meriam']), ("sudbury", P['brooks']), ("woburn", P['grave_angle']), ("essex", P['russell']),
              ("heath", P['menotomy']), ("cambridge", P['harvard']), ("pickering", P['winter'])):
    appear(id, START, off(p, 0, 120), "hidden", h=180)
CROSSINGS = set()  # (unit, time) of each leg in the boats, from the Common to Lechmere Point
PACE = 4.5  # km/h, a column of foot on the road
def walk(t0, pts, state="column", kmh=PACE):  # keys along a path at a marching pace
    pts = [p for i, p in enumerate(pts) if i == 0 or math.dist(p, pts[i - 1]) > 5]
    t, out = sec(t0), []
    for i, p in enumerate(pts):
        if i: t += math.dist(pts[i - 1], p) / (kmh / 3.6)
        out.append(K(fmt(t), p, h=heading(p, pts[i + 1]) if i + 1 < len(pts) else heading(pts[i - 1], p), **(dict(state=state) if i == 0 else {})))
    return out
def hold_until(id, t0):  # stand until the minute before t0, then go
    if sec(t0) - sec(KEYS[id][-1]["t"]) > 120: at(id, plus(t0, -1))
def move(id, t0, pts, h=None, state="line", moving="column", kmh=PACE):  # from where it stands along pts at a pace; returns the arrival time
    hold_until(id, t0)
    ks = walk(t0, [last(id)] + pts, moving, kmh); ks[-1]["state"] = state
    if h is not None: ks[-1]["h"] = h
    keys(id, ks); return ks[-1]["t"]
def go(id, t0, t1, pts, h=None, state="line", moving="column"):  # from where it stands along pts, arriving at t1
    hold_until(id, t0)
    pts = [last(id)] + [p for p in pts if math.dist(p, last(id)) > 5]
    pts = [p for i, p in enumerate(pts) if i == 0 or math.dist(p, pts[i - 1]) > 5]
    if len(pts) == 1: pts = pts * 2
    d = [0]
    for a, b in zip(pts, pts[1:]): d.append(d[-1] + math.dist(a, b))
    ks = [K(fmt(sec(t0) + (sec(t1) - sec(t0)) * d[i] / (d[-1] or 1)), p, h=heading(p, pts[i + 1]) if i + 1 < len(pts) else heading(pts[max(0, i - 1)], p)) for i, p in enumerate(pts)]
    ks = [k for i, k in enumerate(ks) if i == 0 or k["t"] != ks[i - 1]["t"]]
    ks[0]["state"] = moving; ks[-1]["state"] = state
    if h is not None: ks[-1]["h"] = h
    keys(id, ks)
def cross(id, t0, t1, p, state="line", h=None):  # over the Back Bay in the boats
    hold_until(id, t0); CROSSINGS.add((id, fmt(sec(t0)))); go(id, t0, t1, [p], h, state)
def road(name, a, b): return stretch(ROADS[name], a, b)
def timed(id, line, sched, lag=0, side=0, moving="column", state=None, h=None, face="in"):  # along `line` through the scheduled (point, time)s, `lag` minutes behind them, `side` metres to the left of the road
    if side:  # beside the road through every bend, timed by distance from the first place to the last, so it cuts no corner faster than a walk;
        t0 = sec(plus(sched[0][1], lag))  # it faces the road ("in") or away from it ("out"), so its front runs along the road
        go(id, plus(sched[0][1], lag), plus(sched[-1][1], lag), mitred([p for p, _ in dense(line, sched)], side), None, moving, moving)
        turn = 90 if (side > 0) == (face == "in") else -90
        for k in KEYS[id]:
            if sec(k["t"]) >= t0 and "h" in k: k["h"] = (k["h"] + turn) % 360
    else:
        for (p, t), (q, u) in zip(sched, sched[1:]): go(id, plus(t, lag), plus(u, lag), stretch(line, p, q), None, moving, moving)
    if state: at(id, plus(sched[-1][1], lag), state=state, **({"h": h} if h is not None else {}))
def dense(line, sched):  # the schedule with every bend of the road between its places, timed by distance
    out = [sched[0]]
    for (p, t), (q, u) in zip(sched, sched[1:]):
        pts = stretch(line, p, q); d = [0]
        for a, b in zip(pts, pts[1:]): d.append(d[-1] + math.dist(a, b))
        out += [(pts[i], fmt(sec(t) + (sec(u) - sec(t)) * d[i] / (d[-1] or 1))) for i in range(1, len(pts) - 1) if 60 < d[i] < d[-1] - 60] + [(q, u)]
    return out
def mitred(pts, side):  # each point moved `side` metres to the left of the way through it, halving the turn at a corner
    out = []
    for i, p in enumerate(pts):
        a, b = pts[max(0, i - 1)], pts[min(len(pts) - 1, i + 1)]; t = unit((b[0] - a[0], b[1] - a[1]))
        out.append((round(p[0] - t[1] * side), round(p[1] + t[0] * side)))
    return out
def approach(id, p, t1, moving="column", kmh=PACE):  # from where it stands to p by t1, leaving as late as the pace allows
    t0 = max(sec(t1) - math.dist(last(id), p) / (kmh / 3.6), sec(KEYS[id][-1]["t"]) + 60)
    go(id, fmt(t0), t1, [p], None, moving, moving)
def escort(id, line, sched, lag, side, moving="firing", state="line"):  # run beside the column for a stretch of the road, firing into it
    approach(id, mitred([p for p, _ in dense(line, sched)], side)[0], plus(sched[0][1], lag), moving)
    timed(id, line, sched, lag, side, moving, state)
# Changes made after the paths are laid: a loss, or a state, at a time part way along a leg.
LOSSES, MARKS = [], []
def insert(id, t, **kw):
    ks, s = KEYS[id], sec(t); j = next(i for i, k in enumerate(ks) if sec(k["t"]) >= s)
    if sec(ks[j]["t"]) == s: ks[j].update(kw); return
    a, b = ks[j - 1], ks[j]; f = (s - sec(a["t"])) / (sec(b["t"]) - sec(a["t"]))
    ks.insert(j, dict(t=fmt(s), x=round(a["x"] + f * (b["x"] - a["x"])), y=round(a["y"] + f * (b["y"] - a["y"])), **kw))
def strength_at(id, s): return next((k["strength"] for k in reversed(KEYS[id]) if "strength" in k and sec(k["t"]) <= s), BASE[id][6])

# ---- the night: the Common to Lechmere Point, and the march to Lexington ----
# The light companies go over in the first lift of the boats, the grenadiers in the second [INF]; Barker crossed
# "between 10 and 11". They wait at Lechmere Point until two.
CM, LM, GR = P['common'], P['lechmere'], P['green']
for i, id in enumerate(("laurie", "pole", "parsons")):
    appear(id, START, dry(off(CM, 20 * i, -50 * i)), "column", h=320)
    cross(id, "18 22:05", "18 22:40", dry(off(LM, -30 * i, -40 * i)), "line", 315)
appear("grenadiers", START, dry(off(CM, 40, -170)), "column", h=320)
cross("grenadiers", "18 22:50", "18 23:25", dry(off(LM, 40, -140)), "line", 315)
NIGHT = CAUSEWAY + road('charlestown', P['union'], P['kents'])[1:] + road('menotomy', P['kents'], GR)[1:]
# Two o'clock, Barker: the column leaves, the light companies first. At the Menotomy line Smith sends Pitcairn on
# with six of them to the Concord bridges, Laurie's and Parsons's [INF]; they come up the road to the Green at five.
for i, id in enumerate(("laurie", "parsons", "pole", "grenadiers")):
    t = move(id, plus("02:00", 2 * i), stretch(NIGHT, last(id), P['alewife'])[1:], None, "column", "column", kmh=5.0)
    if i < 2:
        t = move(id, plus(t, 1), stretch(NIGHT, P['alewife'], off(GR, 120 + 50 * i, -80 + 40 * i))[1:], None, "column", "column", kmh=5.6)
        assert sec(t) <= sec("04:58"), (id, t, "Pitcairn's companies late at the Green")
    else:
        t = move(id, plus(t, 1), stretch(NIGHT, P['alewife'], off(GR, 380 + 60 * (i - 2), -330 - 60 * (i - 2)))[1:], None, "column", "column", kmh=5.0)
        assert sec(t) <= sec("05:15"), (id, t, "Smith late at Lexington")

# ---- five o'clock: Lexington Green ----
# Parker's company stands on the Green; the light companies come up from the south-east, form and fire. Eight are
# killed and ten wounded, and the company scatters north-west.
appear("lexington", "04:40", off(GR, -40, 40), "line", h=135)
go("laurie", "04:58", "05:00", [off(GR, 70, -30)], 310); go("parsons", "04:58", "05:00", [off(GR, 120, 0)], 300)
at("laurie", "05:00", state="firing"); at("parsons", "05:00", state="firing"); at("laurie", "05:03", state="line"); at("parsons", "05:03", state="line")
LOSSES.append(("lexington", "05:01", 18)); at("lexington", "05:01", state="rout")
go("lexington", "05:02", "05:14", [off(GR, -400, 450)], 135, "line", "rout")
# Smith comes up; about twenty past five the column goes on along the Concord road.
WR, BR, MU, ME = P['wright'], P['bridge'], P['muster'], P['meriam']
ARR = {id: move(id, plus("05:20", 3 * i), road('concord', GR, WR), None, "column", "column", kmh=5.2) for i, id in enumerate(("laurie", "parsons", "pole", "grenadiers"))}

# ---- Concord ----
# Concord's companies on the ridge by the centre withdraw without firing, over the North Bridge to Punkatasset.
appear("concord", "06:45", off(WR, 420, 160), "line", h=100); appear("bridge_cos", "06:45", off(WR, 200, 260), "line", h=100)
for id, spot in (("concord", off(P['punkatasset'], 60, -170)), ("bridge_cos", off(P['punkatasset'], -120, -200))):
    move(id, "07:05", road('bridge', WR, BR) + [off(BR, 80, 400), spot], 180, "line")
# Half past seven: six light companies take the North Bridge; Laurie's three stay, Parsons goes on to the Barrett
# farm with the other three; Pole holds the South Bridge; the grenadiers stand in the centre and search the town.
move("laurie", plus(ARR["laurie"], 1), road('bridge', WR, BR) + [off(BR, -230, 80)], 290)
move("pole", plus(ARR["pole"], 1), road('main', WR, P['south_bridge']) + [off(P['south_bridge'], 60, 0)], 260)
move("parsons", plus(ARR["parsons"], 1), road('bridge', WR, P['barrett'])[:-1] + [off(P['barrett'], 120, -60)], 270)
move("grenadiers", plus(ARR["grenadiers"], 1), [off(WR, 60, -40)], 90)
# About nine the militia come down from Punkatasset to the Muster Field; Acton's company comes in from the west.
# Laurie's men on the hills draw back over the bridge to its east side.
move("concord", "08:50", [off(MU, 40, -10)], 140); move("bridge_cos", "08:48", [off(MU, -70, 50)], 140)
appear("acton", "08:15", (-13950, 8500), "column", h=110); move("acton", "08:16", [(-12600, 8300), (-11400, 7600), off(MU, 110, -60)], 140)
move("laurie", "08:52", [BR, off(BR, 110, -30)], 270)
# About twenty past nine smoke rises over the centre: the militia march on the bridge, Acton first. Half past nine:
# the fight at the bridge. Laurie's companies break and run back toward the centre; the militia cross.
for i, id in enumerate(("acton", "concord", "bridge_cos")):
    go(id, plus("09:21", i), "09:29", road('bridge', off(MU, 0, -60), BR)[:-1] + [off(BR, -70 - 50 * i, 25 + 12 * i)], 105, "line", "column")
at("laurie", "09:29", state="firing"); at("laurie", "09:33", state="retreat")
for id in ("acton", "concord", "bridge_cos"): at(id, "09:30", state="firing"); at(id, "09:34", state="line")
LOSSES += [("laurie", "09:31", 12), ("acton", "09:31", 4), ("concord", "09:31", 1), ("bridge_cos", "09:32", 1)]
go("laurie", "09:34", "09:48", road('bridge', last("laurie"), WR)[1:-1] + [off(WR, 80, 260)], 0, "line", "retreat")  # from where they stand, east of the bridge: never back toward it
for i, id in enumerate(("acton", "concord", "bridge_cos")):
    go(id, plus("09:36", i), plus("09:44", i), [BR, off(BR, 180 + 70 * i, 120 + 60 * i)], 200, "line", "column")
# Parsons comes back from the Barrett farm over the bridge, unmolested, and into the centre.
move("parsons", "10:05", road('bridge', P['barrett'], WR)[1:] + [off(WR, -80, 120)], 90)
features.append(dict(type="smoke", at=list(off(WR, 40, 40)), rate=6, spread=60, **{"from": fmt(sec("09:10")), "until": fmt(sec("09:55"))}))

# ---- noon: the march back ----
# The column leaves about noon, flanking companies out on both sides (the park, after Sabin); which companies is not
# recorded, so the grenadiers keep the road, Parsons's flank it on the north, Pole's on the south and Laurie's are
# the rear guard [INF]. Each place on the road and the time the head passes it: Meriam's Corner at half past twelve
# and Brooks Hill at one (the park), Elm Brook Hill at 13:25 (between the marker's one and the park's half past),
# then the column's pace to the Green by half past two (Percy's "about 2", Mackenzie's "half after 2").
move("pole", "11:30", road('main', P['south_bridge'], WR)[1:] + [off(WR, 60, -120)], 90)
RET = [(WR, "12:03"), (ME, "12:30"), (P["brooks"], "12:58"), (P["grave_angle"], "13:25"),
       (P['revenge'], "13:51"), (P['bluff'], "13:57"), (P['fiske'], "14:04"), (GR, "14:29")]
RET = [(stretch(CONCORD_RD, p, p)[0], t) for p, t in RET]
PERCY_LINE = point(MENOTOMY_RD, 1000)  # the hill just east of the centre where Percy forms
MUN = stretch(MENOTOMY_RD, P['munroe'], P['munroe'])[0]
REST = {"grenadiers": off(P['munroe'], -160, 60), "laurie": off(P['munroe'], -260, -90), "pole": off(P['munroe'], -40, -170), "parsons": off(P['munroe'], 60, 140)}
for id, lag, side, state in (("grenadiers", 0, 0, "column"), ("pole", 1, -110, "skirmish"), ("parsons", 2, 110, "skirmish"), ("laurie", 5, 0, "skirmish")):
    approach(id, mitred([p for p, _ in dense(CONCORD_RD, RET)], side)[0] if side else RET[0][0], plus("12:03", lag), state)
    timed(id, CONCORD_RD, RET, lag, side, state, face="out")
    go(id, plus("14:29", lag + 1), plus("14:46", lag), road('menotomy', GR, PERCY_LINE)[1:] + [REST[id]], 270, "line", "column")
MARKS += [("grenadiers", "12:28", "firing"), ("grenadiers", "12:34", "column"), ("grenadiers", "13:25", "firing"), ("grenadiers", "13:32", "column"),
          ("grenadiers", "14:03", "firing"), ("grenadiers", "14:11", "column")]
LOSSES += [("parsons", "12:33", 10), ("grenadiers", "12:32", 10), ("pole", "13:00", 6), ("laurie", "13:28", 6), ("pole", "13:30", 8), ("grenadiers", "13:29", 25),
           ("parsons", "13:31", 8), ("grenadiers", "13:53", 10), ("parsons", "13:56", 7), ("pole", "14:01", 6), ("grenadiers", "14:08", 18), ("laurie", "14:12", 9)]

# The militia on the road back. Concord's, Acton's and the bridge companies cross the fields to the high ground north
# of Meriam's Corner; Reading, Chelmsford and Billerica come in from the Bedford road. At Meriam's Corner they fire
# into the column as it crosses the brook, and follow it on the north side. Sudbury and Framingham come up from the
# south to Brooks Hill; Woburn's men wait in the woods at Elm Brook Hill. Parker's company comes back to the wooded
# slope above the road that the park calls Parker's Revenge.
for i, id in enumerate(("acton", "concord", "bridge_cos")):
    move(id, plus("11:35", 2 * i), [off(BR, 900, -200), off(ME, -260 + 110 * i, 230 + 30 * i)], 180)
appear("reading", "11:30", (-7900, 8200), "column", h=190); move("reading", "11:31", [(-8000, 7000), off(ME, 160, 260)], 190)
appear("sudbury", "11:45", (-7600, 2700), "column", h=0); move("sudbury", "11:46", [(-7200, 3900), off(P['brooks'], -120, -260)], 10)
appear("woburn", "11:50", (-5600, 7900), "column", h=190); move("woburn", "11:51", [(-5900, 6400), off(P['grave_angle'], 60, 230)], 190)
for id in ("acton", "concord", "bridge_cos", "reading"): at(id, "12:29", state="firing"); at(id, "12:34", state="skirmish")  # the regulars' volley is first (12:28), then the answer
at("sudbury", "12:56", state="firing"); at("sudbury", "13:02", state="skirmish"); at("woburn", "13:23", state="firing"); at("woburn", "13:31", state="skirmish")
# Lexington's company: from where it gathered after the morning back up the road to the slope above it.
move("lexington", "12:35", [off(GR, -1300, 300), off(P["revenge"], 30, 120)], 190)
at("lexington", "13:49", state="firing"); at("lexington", "13:55", state="retreat")
def stretch_of(a, b): return [(p, t) for p, t in RET if proj(CONCORD_RD, a) - 1 <= proj(CONCORD_RD, p) <= proj(CONCORD_RD, b) + 1]
escort("reading", CONCORD_RD, stretch_of(ME, P['fiske']), 9, 220); escort("concord", CONCORD_RD, stretch_of(ME, P['revenge']), 11, 330)
escort("acton", CONCORD_RD, stretch_of(ME, P['grave_angle']), 13, 430); escort("bridge_cos", CONCORD_RD, stretch_of(ME, P['revenge']), 15, 530)
escort("sudbury", CONCORD_RD, stretch_of(P['brooks'], P['fiske']), 9, -240); escort("woburn", CONCORD_RD, stretch_of(P['grave_angle'], P['fiske']), 10, 260)
go("lexington", "13:56", "14:08", [off(P['revenge'], 500, 450)], 200, "line", "retreat")
LOSSES += [("lexington", "13:52", 2), ("concord", "12:32", 1), ("bridge_cos", "12:33", 1), ("reading", "12:32", 3), ("sudbury", "13:00", 3), ("woburn", "13:28", 4)]

# ---- Percy: Boston to Lexington ----
# About seven the brigade is drawn up on Tremont Street (Coburn); a quarter before nine it marches (Mackenzie), over
# Boston Neck, by Roxbury, Brookline and the Great Bridge into Cambridge and up the Menotomy road, the guns first and
# the 23rd last, and at half past two it forms on the height east of Lexington's centre.
OUT = road('neck', P['tremont'], P['harvard']) + road('menotomy', P['harvard'], PERCY_LINE)[1:]
PERCY = {"guns": (PERCY_LINE, 290), "r4": (off(PERCY_LINE, 40, -190), 290), "r47": (off(PERCY_LINE, -30, 200), 290),
         "marines": (off(P['munroe'], 120, 170), 290), "r23": (off(P['munroe'], 220, -120), 290)}
for i, id in enumerate(("guns", "r4", "r47", "marines", "r23")):
    at(id, "07:00", state="line")
    t = move(id, plus("08:45", 3 * i), OUT[1:], None, "column", "column", kmh=4.35)
    spot, h = PERCY[id]; t = move(id, t, [spot], h, "line")
    assert sec(t) <= sec("14:30"), (id, t, "Percy late at Lexington")
at("guns", "14:22", state="firing"); at("guns", "14:45", state="line")

# ---- the militia at Lexington, held off by the guns ----
for id, spot in (("reading", off(GR, -900, 420)), ("sudbury", off(GR, -1000, -380)), ("woburn", off(GR, -600, 650)), ("lexington", off(GR, -300, 600))):
    move(id, plus(KEYS[id][-1]["t"], 2), [spot], 110, "line", "skirmish")

# ---- the march to Charlestown ----
# A quarter past three Percy marches, the grenadiers and light infantry first and his brigade behind, the 23rd the
# rear guard (Percy, Mackenzie). The head is at the Foot of the Rocks at 16:10, so the rear guard crosses the
# Lexington line about half past four (Coburn); Menotomy is the worst of it; the Menotomy River between five and six
# (Coburn); where the roads separate Percy takes the left, by Beech Street and Somerville past Prospect Hill to
# Charlestown Neck, and is on the heights above it about seven (Mackenzie).
EAST = road('menotomy', PERCY_LINE, P['kents']) + road('charlestown', P['kents'], P['bunker'])[1:]
HOME = [(MUN, "15:15"), (P['rocks'], "16:10"), (P['russell'], "16:40"), (P['menotomy'], "16:46"), (P['alewife'], "17:20"), (P['kents'], "17:45"),
        (P['union'], "18:30"), (P['neck'], "18:57"), (P['bunker'], "19:07")]
HOME = [(stretch(EAST, p, p)[0], t) for p, t in HOME]
BUNKER_SPOT = {"grenadiers": (0, 0), "laurie": (-150, 90), "pole": (150, 90), "parsons": (-150, -90), "guns": (0, 160), "r4": (150, -90), "r47": (-300, 0), "marines": (300, 0), "r23": (-280, 160)}
for id, lag in (("grenadiers", 0), ("laurie", 3), ("pole", 5), ("parsons", 7), ("r4", 10), ("guns", 13), ("r47", 15), ("marines", 19), ("r23", 24)):
    approach(id, HOME[0][0], plus("15:15", lag))
    timed(id, EAST, HOME, lag)
    go(id, plus("19:07", lag), plus("19:14", lag), [dry(off(P['bunker'], *BUNKER_SPOT[id]))], 300, "line", "column")
MARKS += [("guns", "16:50", "firing"), ("guns", "16:59", "column"), ("guns", "18:47", "firing"), ("guns", "18:53", "column"), ("r23", "16:40", "firing"), ("r23", "17:10", "column"), ("marines", "17:55", "firing"), ("marines", "18:15", "column")]
LOSSES += [("r4", "16:45", 10), ("r47", "16:49", 20), ("marines", "16:57", 25), ("guns", "17:01", 3), ("r23", "17:13", 20), ("r47", "17:40", 15),
           ("r4", "17:55", 10), ("marines", "18:05", 20), ("r23", "18:12", 15)]

# The militia on the road home. Reading's, Sudbury's and Woburn's men follow as far as Menotomy [INF]. Newton's
# companies come in at Lexington (Coburn) and follow in the road behind the column to Cambridge [INF]. The Danvers,
# Beverly and Lynn companies come in from the north and stand at Jason Russell's house; the other companies that
# came in at Menotomy fight along the south side of the road under Heath and on toward Charlestown. Pickering's
# regiment is on Winter Hill as the column passes Prospect Hill (Dr. Welsh, in Frothingham).
escort("reading", EAST, HOME[:4], 32, 260); escort("sudbury", EAST, HOME[:4], 34, -260); escort("woburn", EAST, HOME[:3], 38, 320)
RU = P['russell']
appear("essex", "15:30", (5000, 4500), "column", h=180); move("essex", "15:31", [(4800, 2600), off(RU, -60, -40)], 0, "line", kmh=5.0)
at("essex", "16:40", state="firing"); at("essex", "16:52", state="rout"); go("essex", "16:53", "17:04", [off(RU, -250, -550)], 0, "line", "rout")
appear("heath", "15:15", off(P['menotomy'], -2600, -3200), "column", h=30); move("heath", "15:16", [off(P['menotomy'], -1100, -1500), off(P['menotomy'], -900, -420)], 0, "line")
HOME_M = [h for h in HOME if h[0] != HOME[4][0]]  # the militia keep off Alewife Brook's marsh: no waypoint beside its bridge
escort("heath", EAST, HOME_M[1:4], 18, -260); escort("heath", EAST, HOME_M[3:6], 33, 300)  # south of the road to Menotomy, then north of it past Spy Pond
appear("cambridge", "13:40", off(GR, 300, -2600), "column", h=0); move("cambridge", "13:41", [off(GR, 200, -1400)], 20, "line")
at("cambridge", "14:30", state="skirmish")
escort("cambridge", EAST, HOME[:7], 42, 0)  # in the road behind the rear guard, where Mackenzie has them "most numerous"
appear("pickering", "18:25", dry(off(P["winter"], -700, 600)), "column", h=150); move("pickering", "18:26", [dry(off(P['winter'], 0, 40))], 200, "line")
LOSSES += [("essex", "16:51", 20), ("heath", "17:05", 14), ("cambridge", "18:12", 15), ("heath", "18:40", 8)]


assert set(KEYS) == set(BASE), set(KEYS) ^ set(BASE)
for id in KEYS:
    if sec(KEYS[id][-1]["t"]) < sec(END): at(id, END)
# The changes part way along a leg, then the losses, each a key at its time with the strength then left.
for id, t, state in MARKS: insert(id, t, state=state)
for id, t, n in sorted(LOSSES, key=lambda r: sec(r[1])): insert(id, t, strength=strength_at(id, sec(t)) - n)

# ---- assemble and check ----
units = []
TOP = {"infantry": 6, "light_infantry": 6, "militia": 6, "artillery": 6}  # km/h, the fastest any leg may go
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
        on_bridge = any(math.dist((k["x"], k["y"]), c) < 80 for c in BRIDGED)
        assert state == "hidden" or ((ashore((k["x"], k["y"])) or on_bridge) and max(abs(k["x"]), abs(k["y"])) < HALF), (id, k["t"], (k["x"], k["y"]), "afloat or off the map")
    units.append(dict(id=id, side=side, name=name, short=short, commander=commander, type=type, strength=strength, keys=ks, **extra))
# ---- chapters: (time, title, text, camera centre, metres across, playback speed, when) ----
# `when` holds a clock time the sources record, or a phrase; without one the card gives the nearest hour. Quoted words
# are the sources' own, as the research note quotes them; the rest is paraphrase.
mid = lambda a, b: [round((a[0] + b[0]) / 2), round((a[1] + b[1]) / 2)]
CHAPTERS = [
    (START, "The bottom of the Common", "Gage sends Lieutenant Colonel Francis Smith of the 10th to Concord, to destroy the cannon and flour stored there, with the garrison's eleven grenadier and ten light infantry companies, roughly 700 men, Major John Pitcairn of the Marines his second. Lieutenant Barker of the 4th, who marched, counts about 600; Concord's minister heard 800. They gather at the foot of the Common and cross the Back Bay by boat to Lechmere Point, a mile and a quarter, \"between 10 and 11 o'clock\", Barker writes; the ferrying takes nearly three hours, the park says. The moon, a few days past full, rises about ten. Whether Smith can do his work at Concord and bring his column back to Boston, through a country whose militia will turn out behind him, is the question of the day.", mid(CM, LM), 4000, 120, "between 10 and 11 PM"),
    ("02:00", "The march from Lechmere Point", "They land in the marsh \"wet up to the knees\", Barker writes, and \"were halted in a dirty road and stood there 'till two o'clock in the morning waiting for provisions\". \"At 2 o'clock we began our March by wading through a very long ford up to our Middles.\" Coburn traces the road: over Willis Creek, past Piper's Tavern in what is now Union Square, where by moonlight soldiers read the sign aloud, along the Milk Row road and by Beech Street into the road through Menotomy.", [9300, -2300], 6000, 120, "2 o'clock"),
    ("03:10", "Pitcairn goes ahead", "About three the column passes through Menotomy. In its centre, Coburn writes after Smith's report, Smith sends Major Pitcairn ahead with six light infantry companies, about 200 men by the park's count, to secure the bridges beyond Concord, and sends back to Gage for reinforcements. A two o'clock start cannot reach the centre of Menotomy by three; the replay keeps Barker's two o'clock and sends Pitcairn on at the Menotomy line. Which six went is not recorded; the replay sends Laurie's and Parsons's.", [6400, 300], 5000, 120, "about 3 AM"),
    ("04:56", "Lexington Green", "Thaddeus Bowman rides in with word that the regulars are half a mile off, and Captain John Parker's company forms on the Green: 77 men by the park's count, sixty or seventy by Coburn's, 38 in the first line as Sylvanus Wood counted them. The light infantry halt at Vine Brook to load and come on, the 4th's and 10th's companies in front. About five a shot goes off from no one knows where. In less than three minutes eight Lexington men are killed and ten wounded; a man of the 10th is wounded, Barker writes, \"nobody else hurt\".", mid(GR, off(GR, 120, -20)), 1200, 10, "about 5 AM"),
    ("05:10", "On to Concord", "Smith comes up with the grenadiers and the other light companies. The column fires a volley and huzzas, halts about twenty minutes, and marches on along the road to Concord as the sun rises.", mid(GR, off(GR, -2500, 300)), 5000, 120, None),
    ("07:15", "Concord", "The column comes into Concord between seven and eight, Coburn reckons. Captain Brown's minute company, sent out along the road, turns back a hundred rods ahead of it, \"the fifes and drums of both forces playing\". The light infantry climb the ridge north of the road \"in one line, upon which the Yankies quitted it without firing\", Barker writes, and the grenadiers keep the road. The Concord men fall back over the North Bridge to Punkatasset Hill, about eight.", [-10000, 6600], 3200, 60, "between 7 and 8"),
    ("07:45", "The bridges and the Barrett farm", "At half past seven, the park says, the light infantry take the North Bridge. Six companies cross it by the count of Barker, De Bernière and Gage; the park says seven. Captain Laurie of the 43rd keeps three there, 96 men, one at the bridge and the 4th's and 10th's on the hills beyond. Captain Parsons of the 10th takes the other three, about 120 men, almost two miles on to Colonel Barrett's farm, where they burn a few gun carriages. Captain Pole of the 10th, with about a hundred, holds the South Bridge from about eight. In the town the grenadiers destroy three cannon, gun carriages and about a hundred barrels of flour. About nine the militia come down from Punkatasset to Captain Brown's pasture, the Muster Field, and Acton's minute company comes in.", [-11300, 6500], 4600, 60, "half past 7"),
    ("09:20", "The North Bridge", "About nine the militia see smoke rise over the town and believe the regulars are burning it. Some 400, the park reckons, form a column, Major John Buttrick and Lieutenant Colonel John Robinson of Westford at its head, Captain Isaac Davis's Acton company first, then the Concord minute companies, Lincoln's and Bedford's. Laurie's companies draw back over the bridge and form in the road. At half past nine by the park's clock, nearly ten by a deposition, the regulars fire. Davis and Abner Hosmer of Acton are killed and four men wounded, and Buttrick cries \"Fire, for God's sake, fire!\" Three regulars are killed and about nine wounded, four of the eight officers there among them, and Laurie's men break back toward the centre.", mid(BR, off(BR, 60, -40)), 1100, 10, "half past 9"),
    ("09:40", "Parsons comes back", "The militia follow a few rods and take post behind a wall on the hill east of the road; others carry Davis and Hosmer back over the bridge. Smith comes out with two or three companies to meet Laurie's men, then turns back. Parsons's companies come back from the Barrett farm and over the bridge unmolested, about an hour after the fight by Barker's reckoning and at eleven by the park's. Pole's men take up the South Bridge planks and come in, and Smith rests his men in the centre for about two hours.", [-11300, 6800], 4200, 120, "after the fight"),
    ("12:10", "Meriam's Corner", "About noon Smith, his work at Concord done, marches for Boston, flanking companies out on both sides of the road. He has still to bring the column home. At half past twelve, a little more than a mile out at Meriam's Corner, the Reading, Chelmsford and Billerica companies, about 500 on Coburn's rolls, come in from the Bedford road, some of them under Major John Brooks. A flank guard of 80 or 100 comes down the hill, crosses a small bridge, faces about and fires a volley that goes high; the militia's answer kills two. Ensign Lister of the 10th is shot through the elbow. By Coburn's count 1,149 fresh men join the fight here.", mid(ME, off(ME, -700, 0)), 3000, 30, "about noon"),
    ("12:55", "Brooks Hill", "At one, the park says, the Sudbury and Framingham companies, about 400 on Coburn's rolls, meet the column on Brooks Hill, where the Brooks Road comes in, and Captain Nathaniel Cudworth's Sudbury minute company attacks below the Brooks tavern. In the replay Parsons's companies flank the road on the north, Pole's on the south and Laurie's bring up the rear; which companies flanked is not recorded.", mid(P['brooks'], off(P['brooks'], 300, 100)), 2200, 30, "about 1 PM"),
    ("13:20", "Elm Brook Hill", "Below Brooks Hill the road crosses Tanner Brook at Lincoln Bridge and turns sharply north-east through Elm Brook Hill for about 300 yards. Major Loammi Baldwin's Woburn companies, 180 to 200 men by the park's count and 255 on Coburn's rolls, wait there, and the column is caught \"between two fires\", Foster of Reading writes: \"Eight or more of their number were killed on the spot.\" The park puts it at half past one. Near the Hartwell houses beyond, the militia lose Daniel Thompson of Woburn, Nathaniel Wyman of Billerica and Captain Jonathan Wilson of Bedford.", mid(P['grave_angle'], P['hartwell']), 1900, 20, "about half past 1"),
    ("13:45", "Parker's Revenge", "Captain Parker has brought the Lexington company, 140 men by Coburn's count, out along the road from Lexington. Near Tabitha Nelson's house, 600 yards west of the Bluff, it fires a heavy volley into the column and falls back to a wooded rise, where the light infantry flankers engage it.", mid(P['revenge'], off(P['revenge'], 0, -200)), 1800, 30, "early afternoon"),
    ("13:57", "The Bluff and Fiske Hill", "The road turns round the Bluff and climbs Fiske Hill, and the fire grows furious, Coburn writes. Smith is shot through the leg. At Benjamin Fiske's house on the far slope James Hayward of Acton and a regular fire at each other and both fall. \"We began to run rather than retreat in order,\" De Bernière writes. Coburn puts the column past Fiske Hill by half past one; the park's half past one at Elm Brook Hill brings it here nearer two.", mid(P['bluff'], P['fiske']), 2000, 30, "early afternoon"),
    ("14:20", "Percy at Lexington", "Percy's brigade, about 1,000 men of the 4th, 47th and 23rd, the 1st Marines and two 6-pounders, marched from Boston \"a quarter before 9\", Mackenzie of the 23rd writes, over the Neck, by Roxbury, Brookline and the Great Bridge and up the road through Menotomy. \"About 2 o'clk I met them retiring through the Town of Lexington,\" Percy reports. \"I immediately ordered the 2 field-pieces to fire at the Rebels, and drew up the Brigade on a height.\" The first shot goes through the meeting-house. Smith's men come in behind the line, and the Munroe Tavern is Percy's headquarters and hospital. Newton's three companies come in here.", [-100, 4200], 3000, 60, "half past 2"),
    ("15:15", "The road to Menotomy", "\"About ¼ past 3, Earl Percy having come to a resolution of returning to Boston\", Mackenzie writes, the 23rd forms the rear guard and holds near half an hour while the column moves off. \"I ordered the Grenadiers and Lgt Infy to move off first, & covered them with my Brigade, sending out very strong flanking parties,\" Percy reports. He has about 1,800 regulars; by Coburn's count some 2,000 militia follow them out of Lexington.", [2400, 2800], 5000, 60, "a quarter past 3"),
    ("16:25", "Menotomy", "The column is over the Lexington line not far from half past four, Coburn writes, and comes down past the Foot of the Rocks into Menotomy, where 1,779 more militia come in, from Danvers, Beverly, Lynn, Brookline, Watertown, Roxbury, Dedham, Needham, Medford, Malden and Menotomy itself. At Jason Russell's house the flankers catch men of Danvers; Russell is shot at his door and bayoneted, and seven Danvers men die inside. Twenty-five militia are killed in Menotomy, half the day's dead, and at least forty regulars.", mid(P['rocks'], P['menotomy']), 2600, 30, "about half past 4"),
    ("17:45", "The turn for Charlestown", "The column crosses the Menotomy River into Cambridge between five and six, Coburn writes. Near Watson's house the flankers come up behind a party at a pile of casks and kill Isaac Gardner of Brookline and two Cambridge men. Percy will not risk the Great Bridge, \"which might either be broken down, or require to be forced\", Mackenzie writes, and \"where the roads separate, the Column took that to the left\", by Beech Street into Somerville. The bridge's planks were up and its far end held.", [7900, -1500], 4200, 60, "between 5 and 6"),
    ("18:45", "Charlestown Neck", "The sun sets at a quarter to seven. Along the foot of Prospect Hill the fire is hot again and Percy turns his guns on the pursuers; James Miller of Charlestown is killed there. The regulars have lost 273 by the park's count, the militia 49 killed, 41 wounded and 5 missing. The column crosses Charlestown Neck and \"drew up on the heights just above ... about 7 oClock in the Evening\", Mackenzie writes; \"between 7 & 8 in the even\", Percy reports. Heath stops the pursuit at Charlestown Common. Pickering's Essex regiment, 700 by Frothingham's count and 300 by Coburn's, is on Winter Hill, too late. Smith's companies, which gathered at the foot of the Common last night, have done their work at Concord and are back; but they have fought for the road all the way from Meriam's Corner, and they come in behind Percy's guns.", mid(P['neck'], P['winter']), 3200, 60, "between 7 and 8"),
]
# Each chapter as the narrator speaks it (docs/specs/narration.md, Period scripts): the same facts in the prose of an
# officer's letter or dispatch of the 1770s, numbers written as they are said.
# Chapters whose line waits for the line before to end, so it is not cut off (docs/specs/narration.md, The line and
# its chapter). Their title and caption wait with it; the map does not.
JOINED = set()
# Chapters whose script is cut to fit its time on screen: it may leave a fact out, and never adds one.
BRIEF = set()

NARRATION = {
    "The bottom of the Common": "Gage sent Lieutenant Colonel Smith out of Boston by night, with roughly seven hundred grenadiers and light infantry, to destroy the cannon and the flour laid up at Concord. To reach Concord was one thing. He had then to bring his column back, through a country whose militia would turn out behind him. His companies gathered at the foot of the Common, and crossed the Back Bay by boat, under a moon a few days past the full.",
    "The march from Lechmere Point": "They landed in the marsh \"wet up to the knees\", as Barker of the Fourth wrote, and stood in a dirty road until two in the morning, waiting for provisions. Then they began their march, by wading a ford up to their middles.",
    "Pitcairn goes ahead": "About three o'clock the column passed through Menotomy. Smith sent Major Pitcairn ahead with six light infantry companies, to secure the bridges beyond Concord; and already he sent back to Gage for reinforcements.",
    "Lexington Green": "At Lexington, Thaddeus Bowman rode in with word that the regulars were half a mile off; and Captain John Parker's company, sixty or seventy men, formed upon the Green. The light infantry halted at Vine Brook to load, and came on. About five o'clock a shot went off, from whence no one knows. In less than three minutes, eight Lexington men were killed and ten wounded; and of the regulars, one man was hurt.",
    "On to Concord": "Smith came up with the grenadiers. The column fired a volley and gave a huzza; and after twenty minutes it marched on toward Concord, as the sun rose.",
    "Concord": "The column came into Concord between seven and eight, the fifes and drums of both sides playing. The Concord men fell back before it without firing, over the North Bridge to Punkatasset Hill.",
    "The bridges and the Barrett farm": "The light infantry were divided. Captain Laurie kept three companies at the North Bridge; Captain Parsons took three more almost two miles on, to Colonel Barrett's farm, where they burned a few gun carriages; and a hundred men held the South Bridge. In the town the grenadiers destroyed three cannon, gun carriages and about a hundred barrels of flour. Meanwhile the militia were gathering. About nine they came down from Punkatasset to the Muster Field, and the Acton minute company came in.",
    "The North Bridge": "Then the militia saw smoke rise over the town, and believed the regulars were burning it. Some four hundred formed a column, with Major Buttrick at its head and Captain Davis's Acton company first, and came down upon the bridge. Laurie's companies drew back over it, and formed in the road. The regulars fired. Davis and Abner Hosmer of Acton were killed; and Buttrick cried, \"Fire, for God's sake, fire!\" Three regulars were killed and about nine wounded, four of the eight officers there among them; and Laurie's men broke back toward the town.",
    "Parsons comes back": "The militia followed only a few rods, and took post behind a wall upon the hill. Parsons's companies came back from the Barrett farm, and over the bridge, unmolested. Smith rested his men in the town for about two hours; and all the while, more companies were coming in.",
    "Meriam's Corner": "About noon Smith, his work at Concord done, marched for Boston, with flanking companies out upon both sides of the road. A little more than a mile out, at Meriam's Corner, the companies of Reading, Chelmsford and Billerica came in from the Bedford road. A flank guard came down the hill, crossed a small bridge, faced about, and fired a volley that went high; the militia's answer killed two. More than eleven hundred fresh men joined the fight at that corner; and from then on, the road home was a running fight.",
    "Brooks Hill": "At one o'clock, upon Brooks Hill, the Sudbury and Framingham companies met the column, and Cudworth's minute company attacked below the Brooks tavern. Each town that came in found the column upon the road.",
    "Elm Brook Hill": "Below Brooks Hill the road turned sharply north-east through Elm Brook Hill, for about three hundred yards. Baldwin's Woburn companies were waiting there; and the column was caught, as Foster of Reading wrote, \"between two fires\". Eight or more regulars were killed upon the spot. Near the Hartwell houses beyond, Captain Jonathan Wilson of Bedford fell.",
    "Parker's Revenge": "Captain Parker had brought the Lexington company out along the road again. From near Tabitha Nelson's house it fired a heavy volley into the column, and fell back to a wooded rise.",
    "The Bluff and Fiske Hill": "The road turned round the Bluff and climbed Fiske Hill, and the fire grew furious. Smith was shot through the leg. \"We began to run rather than retreat in order,\" De Bernière wrote. The column was coming apart.",
    "Percy at Lexington": "About two o'clock, in Lexington, they met Percy. His brigade, about a thousand men with two six-pounders, had marched from Boston that morning; he drew it up upon a height, and opened his guns upon the militia. The first shot went through the meeting-house. Smith's men came in behind the line.",
    "The road to Menotomy": "At a quarter past three Percy resolved to return to Boston. He sent the grenadiers and light infantry off first, and covered them with his brigade, with very strong flanking parties out. He had about eighteen hundred regulars; and some two thousand militia followed them out of Lexington.",
    "Menotomy": "In Menotomy, seventeen hundred and seventy-nine more militia came in, from Danvers and Lynn, Watertown and Dedham, and Menotomy itself. At Jason Russell's house the flankers caught men of Danvers. Russell was shot at his door and bayoneted, and seven Danvers men died within. Twenty-five militia were killed in Menotomy, half the dead of the day, and at least forty regulars.",
    "The turn for Charlestown": "Between five and six the column crossed into Cambridge. Percy would not risk the Great Bridge, which might be broken down, or have to be forced; and where the roads parted, he took the left, by Beech Street. The planks of the bridge were up, and its far end held.",
    "Charlestown Neck": "The sun set at a quarter to seven; and along the foot of Prospect Hill, Percy turned his guns upon the pursuers once more. About seven the column crossed Charlestown Neck, and drew up upon the heights above it. Smith's companies had done their work at Concord, and were come back. But they had fought for the road the whole way from Meriam's Corner; and they came in behind Percy's guns.",
}
# Cues (ADR-0038): words of a chapter's line tied to a moment of the battle, a sound, or both, in the order they are
# spoken. `at` is the words; the cue's moment is the first of them. `t` is the time of the action they name, a key of
# `unit` above: while the line is read, the clock follows the voice to it. `sound` says what is heard and `take` is the
# library take that stands in for it until Dave auditions it; a sound with no take is on the search list. The volleys
# are the library's black-powder musketry; volley-6 and volley-7 are Civil War rifle-muskets standing in for flintlocks.
def cue(at_, t=None, unit=None, state=None, sound=None, take=None, shift=None):
    c = dict(at=at_, t=fmt(sec(t)) if t else None, unit=unit, state=state, sound=sound, take=None if not take else take if take.endswith(".m4a") else (take if "/" in take else "flintlock/" + take) + ".m4a", shift=shift)
    return {k: v for k, v in c.items() if v is not None}
CUES = {
    "The bottom of the Common": [cue("crossed the Back Bay", "18 22:05", "laurie")],
    "The march from Lechmere Point": [cue("began their march", "02:00", "laurie")],
    "Pitcairn goes ahead": [cue("sent Major Pitcairn ahead", "03:12:39", "laurie", "column")],
    "Lexington Green": [
        cue("and came on", "04:58", "laurie", "column"),
        cue("shot went off", "05:00", sound="a single musket shot, from no one knows where", take="scatter-3", shift=0.5),
        cue("In less than three minutes", unit="laurie", sound="the light infantry's volleys on the Green", take="common/volley-5", shift=0.3),
        cue("eight Lexington men", "05:01", "lexington", "rout")],
    "On to Concord": [
        cue("fired a volley", unit="grenadiers", sound="a victory volley by the whole column", take="common/volley-7", shift=0.4),
        cue("gave a huzza", unit="grenadiers", sound="three cheers from several hundred men, far off", take="common/cheer-1.m4a"),
        cue("marched on toward Concord", "05:20", "laurie", "column")],
    "Concord": [
        cue("the fifes and drums", sound="fifes and drums on the march, two bands some way apart", take="common/drum-2"),
        cue("over the North Bridge", "07:24:30", "concord")],
    "The bridges and the Barrett farm": [
        cue("where they burned", "08:08:58", "parsons", "line"),
        cue("came down from Punkatasset", "08:48", "bridge_cos", "column"),
        cue("came in", "09:05:25", "acton", "line")],
    "The North Bridge": [
        cue("formed a column", "09:21", "acton", "column"),
        cue("fired", "09:29", "laurie", "firing", sound="the regulars' volley at the bridge", take="common/volley-5"),
        cue("Fire, for God's sake", "09:30", "acton", "firing"),
        cue("Three regulars were killed", unit="acton", sound="the militia's volley from the causeway", take="volley-4", shift=-0.8),
        cue("broke back toward the town", "09:33", "laurie", "retreat", sound="about a hundred men running back along a road, on foot", take="march-1")],
    "Parsons comes back": [
        cue("took post behind a wall", "09:44", "acton", "line"),
        cue("came back from the Barrett farm", "10:05", "parsons", "column"),
        cue("unmolested", "10:37:02", "parsons")],
    "Meriam's Corner": [
        cue("fired a volley that went high", "12:28", "grenadiers", "firing", sound="a volley from the regulars' flank guard", take="common/volley-1"),
        cue("the militia's answer", "12:29", "reading", "firing", sound="the militia's volley from behind walls and houses", take="common/volley-7"),
        cue("a running fight", unit="reading", sound="scattered musket shots along a road", take="common/volley-7")],
    "Brooks Hill": [cue("met the column", "12:56", "sudbury", "firing", sound="militia musketry from a hillside", take="common/volley-5")],
    "Elm Brook Hill": [
        cue("caught", "13:23", "woburn", "firing", sound="a volley out of the woods", take="common/volley-7"),
        cue("between two fires", "13:25", "grenadiers", "firing", sound="the column firing back from the road", take="common/volley-4"),
        cue("killed upon the spot", "13:29", "grenadiers")],
    "Parker's Revenge": [
        cue("fired a heavy volley", "13:49", "lexington", "firing", sound="a heavy volley from one company", take="common/volley-5", shift=0.2),
        cue("to a wooded rise", "13:55", "lexington", "retreat")],
    "The Bluff and Fiske Hill": [
        cue("the fire grew furious", "14:03", "grenadiers", "firing", sound="heavy, ragged musketry on both sides of a road", take="common/volley-5"),
        cue("shot through the leg", unit="grenadiers", sound="a single musket shot", take="scatter-3", shift=0.9)],
    "Percy at Lexington": [
        cue("opened his guns", "14:22", "guns", "firing", sound="a six-pounder field gun firing", take="gun-6"),
        cue("came in behind the line", "14:30", "grenadiers", "column")],
    "The road to Menotomy": [
        cue("sent the grenadiers", "15:15", "grenadiers", "column"),
        cue("followed them out of Lexington", "15:20:52", "woburn", "firing", sound="scattered musket shots behind a column", take="common/volley-7")],
    "Menotomy": [
        cue("caught men of Danvers", "16:40", "essex", "firing", sound="close musketry round a house", take="common/volley-5"),
        cue("died within", "16:52", "essex", "rout")],
    "Charlestown Neck": [
        cue("turned his guns", "18:47", "guns", "firing", sound="a six-pounder field gun firing", take="gun-6"),
        cue("crossed Charlestown Neck", "18:57", "grenadiers"),
        cue("drew up upon the heights", "19:07", "grenadiers")],
}
assert set(CUES) <= set(NARRATION), set(CUES) - set(NARRATION)
assert set(NARRATION) == {c[1] for c in CHAPTERS}, "every chapter has a narration script, and no script lacks a chapter"
events = [dict(t=fmt(sec(t)), title=a, text=b, narration=NARRATION[a], **({"joined": True} if a in JOINED else {}), **({"brief": True} if a in BRIEF else {}),
               at=list(at_), view=v, speed=sp, **({"when": w} if w else {}), **({"cues": CUES[a]} if a in CUES else {})) for t, a, b, at_, v, sp, w in CHAPTERS]
for e in events:  # without `when` the card speaks the nearest hour (app.js chapterWhen), so it must be near the frame's clock
    s_ = sec(e["t"]) % 86400; hh = [n % 12 or 12 for n in (int(s_ // 3600), int(s_ // 3600) + 1)]; num = re.search(r"\d+", e.get("when", ""))
    assert not num or int(num[0]) in hh, (e["t"], e["when"], "the card's hour is not the frame's")
    assert e["speed"] in (1, 2, 5, 10, 20, 30, 60, 120, 300, 600, 1800, 3600, 7200), (e["t"], e["speed"], "not on the speed menu (sim.js SPEEDS)")
    assert "when" in e or abs(s_ - math.floor(s_ / 3600 + 0.5) * 3600) <= 15 * 60, (e["t"], e["title"], "give it a when")
    assert max(abs(e["at"][0]), abs(e["at"][1])) + e["view"] / 4 <= HALF, (e["title"], "a chapter framed off the map")

battle = dict(
    id="lexington-concord", name="Lexington and Concord", date="1775-04-19", dateText="19 April 1775",
    place="Lexington, Concord, Lincoln, Menotomy (Arlington), Cambridge and Charlestown, Massachusetts",
    origin=dict(lat=LAT0, lon=LON0), extent=2 * HALF, start=fmt(sec(START)), end=fmt(sec(END)), sunrise="05:13", sunset="18:45",
    speed=60, lapse=1800, menPerDot=5, water=WATER, terrainExaggeration=2, contourInterval=5, trees=dict(density=0.00003),
    wind=dict(x=0.2, y=0.1), view=dict(x=0, y=0, width=2 * HALF),
    palette=dict(ground="#aeb08a", high="#d6d0a4", tree="rgba(60,85,45,0.45)", water="#7f9fc0"),
    sides=dict(american=dict(name="Massachusetts minute men and militia", color="#1f55c4", light="#4a83e6", dark="#122c66"),
               british=dict(name="British regulars (Smith, Pitcairn, Percy)", color="#c02a1f", light="#e2584a", dark="#5e1510")),
    features=features, units=units, events=events,
    outcome={"result": "The regulars reached Concord, lost the North Bridge and fought their way back to Charlestown with Percy's relief", "losses": [
        ["british", "273 by the park's count: 73 killed, 174 wounded and 26 missing. Gage's return, as Coburn prints it, adds to 272: 65 killed, 180 wounded and 27 missing. Eight or more were killed at Elm Brook Hill by Foster's count, and at least forty in Menotomy by Coburn's."],
        ["american", "95 by the park's count and Coburn's list: 49 killed, 41 wounded and 5 missing; Frothingham has 39 wounded. Eight killed and ten wounded on Lexington Green, two killed and four wounded at the North Bridge, three killed near Elm Brook Hill and 25 in Menotomy."]],
        "note": "The clock times are the officers', the depositions' and the park's, good to about half an hour. After Elm Brook Hill, and between the Foot of the Rocks and Charlestown Neck, the replay places the column between the recorded times. The militia's strengths are Coburn's muster-roll counts by town, except at the North Bridge, where they are the park's 400."},
    sources=[
        "Frank Warren Coburn, <a href='https://archive.org/details/thebattleofapril49742gut' target='_blank'>The Battle of April 19, 1775, in Lexington, Concord, Lincoln, Arlington, Cambridge, Somerville and Charlestown</a> (Lexington, 1912): the night road and Percy's road home, the times in Concord, Menotomy and Cambridge, the companies by town from the muster rolls, the losses by town, and Gage's return of the British losses from the London Gazette.",
        "Richard Frothingham, <a href='https://archive.org/details/historyofsiegeof00frot_0' target='_blank'>History of the Siege of Boston</a> (Boston, 1849): the depositions' times, the six light companies at the North Bridge, Foster's account of Meriam's Corner and the woods beyond, Prospect Hill, Heath at Charlestown Common and Pickering's 700.",
        "Lt. John Barker, 4th, 'A British Officer in Boston in 1775', <a href='https://archive.org/details/sim_atlantic_1877-04_39_234' target='_blank'>Atlantic Monthly</a> 39 (April 1877), the diary later edited by E. E. Dana as <i>The British in Boston</i> (1924).",
        "Frederick Mackenzie, 23rd, <a href='https://archive.org/details/britishfusilieri0000mack' target='_blank'>A British Fusilier in Revolutionary Boston</a>, ed. Allen French (1926): the brigade order, Percy's order of march, the halt at Lexington and the rear guard.",
        "Percy to Gage, 20 April 1775, and his draft, in <a href='https://archive.org/details/cu31924032740585' target='_blank'>Letters of Hugh, Earl Percy, from Boston and New York</a>, ed. C. K. Bolton (Boston, 1902).",
        "Allen French, <a href='https://archive.org/details/bub_gb_LdorAAAAIAAJ' target='_blank'>The Day of Concord and Lexington</a> (Boston, 1925): the embarkation at moonrise, the landing, and the six companies at the North Bridge.",
        "National Park Service, Minute Man National Historical Park: <a href='https://www.nps.gov/mima/learn/historyculture/april-19-1775.htm' target='_blank'>April 19, 1775</a>, the timeline after Douglas Sabin's historiographical study, with Foster, Lister, Sutherland and Thaddeus Blood; and the place pages for Elm Brook Hill, the Bloody Bluff, Fiske Hill and the Muster Field, with Laurie's account.",
        "Don N. Hagist, <a href='https://allthingsliberty.com/2022/04/the-british-soldiers-who-marched-to-concord-april-19-1775/' target='_blank'>The British Soldiers Who Marched to Concord, April 19, 1775</a>, Journal of the American Revolution (2022): eleven grenadier and ten light infantry companies, roughly 700 men.",
        "Sun and moon computed for Lexington from the Astronomical Almanac's low-precision formulae: sunrise 5:13 and sunset 6:45, local mean time, and moonrise 9:53 the night before. The weather is Rev. Mr. Marett's 'Fair, windy, and cold', in Frothingham.",
        "Places: the park's points; Wikipedia's for the Battle Green, the Munroe Tavern, the Jason Russell House, Wright's Tavern, Punkatasset Hill, the Barrett farm, the Noah Brooks Tavern and the Great Bridge; the Historical Marker Project's for the Foot of the Rocks; battles/bunker-hill for Charlestown Neck and Bunker Hill.",
        "Terrain: " + T["source"] + ", 10 m, sampled to 35 m. Modern ground is left as the DEM shows it, except the 1775 Back Bay, drawn about here.",
        "What is reconstructed: the roads follow the modern streets through the anchors within 200 to 300 m, along the routes Coburn gives. The Concord, Sudbury and Assabet are traced along the DEM's valley floor, and the South Bridge is put where Main Street meets the Sudbury. Which six light companies went ahead with Pitcairn, which companies flanked the road back, Percy's regiments' strengths, the militia's paths across the fields and the losses on the map by unit are inferred. Not read: Fischer, <i>Paul Revere's Ride</i> (1994), in copyright; the 1775 depositions and Pitcairn's and Smith's reports in their own printings.",
    ],
)
json.dump(battle, open(HERE + "battle.json", "w"), indent=1)
print(len(units), "units,", len(events), "events,", len(features), "features,", sum(u["strength"] for u in units if u["side"] == "american"), "Americans,", sum(u["strength"] for u in units if u["side"] == "british"), "British")
# Which units each chapter's frame holds at its moment, so a caption never names a unit the camera leaves out.
def where(u, t):
    ks = [k for k in u["keys"] if sec(k["t"]) <= sec(t)]
    if not ks: return None
    state = next((k["state"] for k in reversed(ks) if "state" in k), "line")
    if state == "hidden": return None
    k = ks[-1]; nxt = [k2 for k2 in u["keys"] if sec(k2["t"]) > sec(t)]
    if nxt and (k["x"], k["y"]) != (nxt[0]["x"], nxt[0]["y"]):
        f = (sec(t) - sec(k["t"])) / (sec(nxt[0]["t"]) - sec(k["t"])); return (k["x"] + f * (nxt[0]["x"] - k["x"]), k["y"] + f * (nxt[0]["y"] - k["y"]))
    return (k["x"], k["y"])
for e in events:
    r = e["view"] / 2; inside_ = [u["id"] for u in units if (p := where(u, e["t"])) and abs(p[0] - e["at"][0]) <= r and abs(p[1] - e["at"][1]) <= r]
    print(f"{e['t'][11:]} {e['title']}: {' '.join(inside_)}")
