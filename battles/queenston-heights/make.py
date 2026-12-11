# Builds battles/queenston-heights/battle.json and fits terrain.json to 1812. Run from the repo root:
# python3 battles/queenston-heights/make.py
# Local metres from 43.1650N 79.0580W (x east, y north). The 5 km square holds Queenston and its landing, the escarpment
# face with the redan, the crest round Brock's Monument and the plateau behind it, the first 2 km of the gorge; across
# the river Lewiston, the old portage landing a mile south of it, and Fort Gray on the American heights; Vrooman's Point
# and Durham's farm downstream; the St Davids road west along the foot of the escarpment and the Portage road south
# toward Chippawa. Every place is kept in latitude and longitude, or in the research note's local metres where the note
# derives it (N below), and converted once. The note's metres use M's own metres per degree, so N only names them.
# Anchors are OpenStreetMap points and the markers; the embarkation point, the landing beach, Hamilton Cove, Hamilton's
# house, the fisherman's path, Durham's, the lines and the 1812 lots on the plateau are the note's reading of
# Malcomson's maps (A Very Brilliant Affair, 2003), within 150 to 250 m, and are labelled "about here". Strengths are
# Malcomson's orders of battle where he gives them; the rest are the note's inferences.
import json, math, re
HERE = "battles/queenston-heights/"
LAT0, LON0 = 43.165, -79.058
KX, KY = 111320 * math.cos(math.radians(LAT0)), 111320  # tools/fetch_terrain.py's metres per degree
def M(lat, lon): return (round((lon - LON0) * KX), round((lat - LAT0) * KY))
def N(x, y): return (LAT0 + y / KY, LON0 + x / KX)  # a place the note gives in its metres, which are M's

# ---- plane geometry ----
def unit(v): L = math.hypot(*v); return (v[0] / L, v[1] / L)
def heading(a, b): return round(math.degrees(math.atan2(b[0] - a[0], b[1] - a[1])) % 360)
def inside(p, poly):
    c, (x, y) = False, p
    for (xa, ya), (xb, yb) in zip(poly, poly[-1:] + poly[:-1]):
        if (ya > y) != (yb > y) and x < xa + (xb - xa) * (y - ya) / (yb - ya): c = not c
    return c
def point(pts, s):  # the point s metres along a polyline
    for a, b in zip(pts, pts[1:]):
        L = math.dist(a, b)
        if s <= L or b is pts[-1]: t = unit((b[0] - a[0], b[1] - a[1])); return (a[0] + t[0] * s, a[1] + t[1] * s)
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
def rect(c, h, w, d):  # a rectangle w across heading h and d deep, centred on c
    s, co = math.sin(math.radians(h)), math.cos(math.radians(h))
    return [[round(c[0] + a * co + b * s), round(c[1] - a * s + b * co)] for a, b in [(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)]]
def quad(x0, y0, x1, y1): return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
def label_on(p, q, off=0):  # a label rotated along the line p-q at p, `off` metres to its left
    t = unit((q[0] - p[0], q[1] - p[1])); return dict(at=[round(p[0] - t[1] * off), round(p[1] + t[0] * off)], rot=round(math.degrees(math.atan2(t[1], t[0]))))

# ---- places ----
PLACES = {
    # OpenStreetMap and the markers
    'monument': (43.16012, -79.05302), 'cenotaph': (43.16228, -79.05447), 'village': (43.16421, -79.05460),
    'front_st': (43.16412, -79.05298), 'york_rd': (43.16003, -79.06066), 'portage_up': (43.15771, -79.05126),
    'vrooman': (43.17758, -79.05835), 'memorial': (43.17015, -79.05752), 'lewiston': (43.17256, -79.03588),
    'museum': (43.17182, -79.04239), 'secord': (43.16031, -79.05108),
    # the note's places from Malcomson's maps (p. 122 and the phase maps), the text and the DEM, within 75 to 300 m
    'redan': N(641, -375), 'fort_gray': N(1250, -700), 'dock_us': N(740, 950), 'embark': N(930, 40),
    'beach': N(820, -320), 'cove': N(310, 350), 'hamilton': N(350, 110), 'shore': N(880, -700), 'brow': N(780, -660),
    'cantonment': N(500, -530), 'durham': N(-230, 1390), 'dock': N(510, -20), 'barrack': N(560, -80),
    'phelps': N(675, -1130), 'street': N(410, -1010), 'chisholm': N(285, -1435), 'rose': N(690, -1770),
    'junction': N(100, -2050), 'portage_s': N(-220, -2380), 'north_rd': N(0, 2450),
    'verge': N(600, -500), 'sheaffe_foot': N(-1300, -550), 'sheaffe_top': N(-1300, -1050),
}
P = {k: M(*v) for k, v in PLACES.items()}

# ---- terrain: the 1812 ground ----
# The Copernicus surface model shows the 1950s Sir Adam Beck works on the plateau: the reservoir, a flat 186 m sheet
# over the south-west quarter, with its embankment 195 to 208 m along the north rim; the Beck I and II stations and
# their forebays cut into the gorge's west wall; and the park's trees on the crest, 182 to 192 m against 175 to 180 m
# of open ground. The fit, once, on the fetched grid:
#  1. every cell at plateau height (172 m and up) inside the reservoir's OpenStreetMap bounds buffered by 150 m is
#     replaced by an inverse-distance fill from the open plateau round it (172 to 190 m), which removes the reservoir,
#     its embankment and the pump-generating station while leaving the escarpment face below 172 m alone;
#  2. the gorge's west wall by the Beck stations is rebuilt as a ramp from the water up to its row's plateau, 1.6 m
#     per metre from the water's edge, never lower than the model reads, so the forebay cuts fill and the river stays;
#  3. the crest between x 0 and 850, y -500 and -1000, is clamped to 183 m, the open plateau's 95th percentile.
# It marks the grid `fitted`; to change it, fetch the grid again with the note's command.
WATER = 85  # the river reads 78 to 80 m below Queenston and 81 to 84.5 m in the gorge; dry land 86 m and up
RESERVOIR = (-2213, -2828, 592, -962)  # OpenStreetMap way 26690848's bounds, local metres
T = json.load(open(HERE + "terrain.json"))
COLS, SP = T["cols"], T["spacing"]; HALF = COLS * SP / 2
def xy(i): return (-HALF + (i % COLS + 0.5) * SP, HALF - (i // COLS + 0.5) * SP)
if not T.get("fitted"):
    Z = list(T["z"]); x0, y0, x1, y1 = RESERVOIR; B = 150
    fill = [i for i in range(len(Z)) if (Z[i] >= 172 or xy(i)[1] < -1050) and x0 - B <= xy(i)[0] <= x1 + B and y0 - B <= xy(i)[1] <= y1 + B]
    fset = set(fill)
    ring = [i for i in range(0, len(Z), 1) if i not in fset and 172 <= Z[i] <= 190 and (i // COLS) % 3 == 0 and (i % COLS) % 3 == 0
            and x0 - B - 400 <= xy(i)[0] <= x1 + B + 400 and y0 - B - 400 <= xy(i)[1] <= y1 + B + 400]
    S = [(xy(i), Z[i]) for i in ring]
    for i in fill:
        p = xy(i); w = [(1 / max(1.0, math.dist(p, q)) ** 2, v) for q, v in S]
        Z[i] = round(sum(a * v for a, v in w) / sum(a for a, _ in w), 2)
    for r in range(COLS):  # the Beck stations: x 880 to 1200, y -1430 to -1870
        y = HALF - (r + 0.5) * SP
        if not -1870 <= y <= -1430: continue
        row = [Z[r * COLS + c] for c in range(COLS) if 600 <= xy(r * COLS + c)[0] <= 850]
        top = sorted(row)[len(row) // 2]
        wet_x = [xy(r * COLS + c)[0] for c in range(COLS) if Z[r * COLS + c] <= WATER and 900 <= xy(r * COLS + c)[0] <= 1500]
        for c in range(COLS):
            i = r * COLS + c; x = xy(i)[0]
            if 880 <= x <= 1200 and Z[i] > WATER and wet_x:
                d = min(abs(x - wx) for wx in wet_x)
                Z[i] = round(max(Z[i], min(top, WATER + 1.6 * d)), 2)
    for i in range(len(Z)):
        x, y = xy(i)
        if 0 <= x <= 850 and -1000 <= y <= -500: Z[i] = min(Z[i], 183.0)
    T["z"], T["fitted"] = Z, "the Beck reservoir and works filled from the plateau round them; the Beck stations' wall rebuilt as a ramp; the crest's park trees clamped to 183 m (battles/queenston-heights/make.py)"
    json.dump(T, open(HERE + "terrain.json", "w"), separators=(",", ":"))
def z(p):
    c, r = int((p[0] + HALF) / SP), int((HALF - p[1]) / SP)
    return T["z"][r * COLS + c] if 0 <= c < COLS and 0 <= r < COLS else 999
def wet(p): return z(p) <= WATER
def ashore(p): return not any(wet((p[0] + dx, p[1] + dy)) for dx, dy in ((0, 0), (15, 0), (-15, 0), (0, 15), (0, -15)))
def dry(p, reach=80):  # the nearest ground 15 m clear of the water within reach: the 30 m survey blurs the shore
    if ashore(p): return p
    return min(((p[0] + dx, p[1] + dy) for dx in range(-reach, reach + 1, 10) for dy in range(-reach, reach + 1, 10) if ashore((p[0] + dx, p[1] + dy))), key=lambda q: math.dist(p, q))
for k in ('dock_us', 'embark', 'beach', 'cove', 'shore', 'dock'): P[k] = dry(P[k])
for k, p in P.items(): assert ashore(p) and max(map(abs, p)) < HALF, (k, p, "an anchor in the river or off the map")

# ---- lines ----
# The river road from Fort George past Vrooman's and Durham's into the village, and the Portage road up the heights,
# through the OpenStreetMap points the note gives. South of the crest the Portage road's line lies under the reservoir:
# it is carried past Phelps's and Daniel Rose's fields to the junction with Sheaffe's route and on to the south edge,
# as the note's §1.2 and §6.2 give from Malcomson's map, within 300 m. The St Davids road runs along the foot of the
# escarpment through York Road's centre; the warriors' path up the heights a mile west of the village is untraced,
# within 300 m. Wool's fisherman's path goes south along the gorge shore, up the gorge wall to the brow and in behind
# the redan by the British cantonment (Malcomson's maps pp. 149 and 154).
RIVER_RD = [(-30, 2490), (-60, 2100), (-20, 1800), (-28, 1400), (-40, 1000), (P['memorial'][0], P['memorial'][1]), (120, 250), (P['village'][0], P['village'][1]), (P['front_st'][0], P['front_st'][1])]
PORTAGE = [P['front_st'], (470, -300), (520, -500), P['portage_up'], P['phelps'], P['rose'], P['junction'], P['portage_s'], (-250, -2490)]
ST_DAVIDS = [P['village'], (120, -330), P['york_rd'], (-800, -560), P['sheaffe_foot'], (-2490, -620)]
BRANCH = [P['sheaffe_foot'], (-1320, -820), P['sheaffe_top']]  # the warriors' path, which Sheaffe's column also took
CENTER_ST = [P['dock_us'], P['museum'], P['lewiston'], (2490, 830)]
TO_GRAY = [(1300, 700), (1300, 200), (1280, -300), P['fort_gray']]
RAVINE = [(1300, 200), (1100, 110), P['embark']]  # down the ravine from the terrace to the old portage landing
PATH = [P['beach']] + [dry(p) for p in ((850, -420), (860, -520), (870, -610))] + [P['shore'], P['brow'], P['cantonment']]
FENCE = [(300, -700), (500, -730), (700, -760)]  # the snake fence between the military reserve and Street's lot

# ---- ground ----
CLEAR_N = [(-2500, -560), (-800, -540), (0, -430), (250, -250), (700, -120), (700, 2500), (-2500, 2500)]  # the plain and the village terrace
LEWISTON = [(800, 2500), (2500, 2500), (2500, 300), (1500, 300), (900, 450)]
PLATEAU = quad(0, -850, 880, -1500)  # the cleared ground south of the crest, as far as the Portage road
FIELDS = [quad(0, -850, 850, -1500), quad(-300, -150, 150, 400), quad(-1500, 0, -400, 700), quad(1350, 400, 2200, 1300)]
features = [
    dict(type="road", name="the river road, to Fort George", pts=RIVER_RD, **label_on((-60, 2100), (-20, 1800), -50)),
    dict(type="road", name="the Portage road (south of the heights about here)", pts=PORTAGE, **label_on((-150, -1300), (-100, -2490), -30)),
    dict(type="road", name="the St Davids road", pts=ST_DAVIDS, **label_on((-1300, -600), (-800, -570), 40)),
    dict(type="road", name="the warriors' path up the heights (about here)", pts=BRANCH, **label_on((-1320, -820), P['sheaffe_top'], 30)),
    dict(type="road", name="Center Street", pts=CENTER_ST),
    dict(type="road", name="the road to Fort Gray (about here)", pts=TO_GRAY),
    dict(type="road", name="the road down to the old portage landing (about here)", pts=RAVINE),
    dict(type="road", name="fisherman's path (about here)", pts=PATH),
    dict(type="fence", name="the snake fence (about here)", pts=FENCE),
    dict(type="battery", name="the redan", poly=rect(P['redan'], 200, 30, 20), at=[P['redan'][0] - 80, P['redan'][1] + 55]),
    dict(type="battery", name="Vrooman's battery", poly=rect(P['vrooman'], 90, 30, 20), at=[P['vrooman'][0] + 90, P['vrooman'][1] + 60]),
    dict(type="battery", name="Fort Gray (about here)", poly=rect(P['fort_gray'], 270, 30, 20), at=[P['fort_gray'][0] + 30, P['fort_gray'][1] + 90]),
    dict(name="Queenston", at=[P['village'][0] - 480, P['village'][1] + 40]),
    dict(name="Lewiston", at=[P['lewiston'][0], P['lewiston'][1] + 120]),
    dict(name="Lewiston landing", at=[P['dock_us'][0] + 230, P['dock_us'][1] + 60]),
    dict(name="Queenston Heights", at=[-950, -880]),
    dict(name="where Brock fell (1860 cenotaph)", at=[P['cenotaph'][0] - 360, P['cenotaph'][1] + 10]),
    dict(name="Hamilton's house", at=[P['hamilton'][0] - 60, P['hamilton'][1] - 90]),
    dict(name="the old portage landing (about here)", at=[P['embark'][0] + 270, P['embark'][1] - 80]),
    dict(name="Hamilton Cove", at=[P['cove'][0] - 260, P['cove'][1] + 80]),
    dict(name="Durham's (about here)", at=[P['durham'][0] - 250, P['durham'][1] + 330]),
    dict(name="Street's fields (about here)", at=[P['street'][0] - 210, P['street'][1] - 70]),
    dict(name="Phelps's fields (about here)", at=[P['phelps'][0], P['phelps'][1] - 170]),
    dict(name="Daniel Rose's fields (about here)", at=[P['rose'][0] - 250, P['rose'][1]]),
    dict(name="Vrooman's Point", at=[P['vrooman'][0] + 90, P['vrooman'][1] + 180]),
    dict(name="the American heights", at=[1900, -700]),
    dict(name="to St Davids", at=[-2250, -500]),
    dict(name="to Chippawa", at=[-250, -2400]),
    dict(name="to Fort George, 11 km", at=[-280, 2400]),
    dict(name="Niagara River", **label_on((400, 1300), (300, 1800))),
    dict(name="Niagara River (the gorge)", **label_on((1090, -1150), (1120, -1600))),
]
for f in features:
    if "at" in f and f.get("name") and "River" not in f["name"]: assert ashore(f["at"]) and max(map(abs, f["at"])) < HALF - 50, (f["name"], f["at"], "a label in the water or off the map")

# ---- order of battle: (id, side, short, name, commander, type, strength, extra) ----
# Malcomson counts 1,353 Americans across the river (613 regulars, about 740 militia, 371 of them known by name) and
# 1,366 British, Canadians and warriors (his appendices F and J, pp. 259-261 and 274). Where a unit below is split or
# its strength is not his, the note's inference is named beside it.
OOB = [
    # Van Rensselaer's Army of the Centre: the men who crossed, the guns on the American bank, the militia who would not
    ("vrm", "american", "militia column", "First militia column: detachments of the 16th to 20th New York Militia", "Lt. Col. Solomon Van Rensselaer", "militia", 140, {}),  # ten boats with about 300, less Wool's 160
    ("wool", "american", "Wool", "13th US Infantry: Wool's, Ogilvie's, Malcolm's and Armstrong's companies", "Capt. John E. Wool", "infantry", 160, {}),
    ("chrystie", "american", "Chrystie", "13th US Infantry: the rest of the regiment", "Lt. Col. John Chrystie; Capt. Lawrence", "infantry", 100, {}),  # the 13th's 260, less Wool's 160
    ("fenwick", "american", "Fenwick", "Artillery detachment of the 1st and 3rd Artillery and the Light Artillery, crossing as infantry", "Lt. Col. John R. Fenwick", "infantry", 110, {}),
    ("mullany_f", "american", "Mullany (with Fenwick)", "Infantry detachment of the 6th, 13th and 23rd: the boats that crossed with Fenwick", "Maj. James R. Mullany", "infantry", 90, {}),  # the 240 split by inference
    ("mullany", "american", "Mullany", "Infantry detachment of the 6th, 13th and 23rd: the rest of the detachment", "Maj. James R. Mullany's officers", "infantry", 150, {}),
    ("gibson", "american", "Gibson", "Light Artillery: an iron 6-pounder", "Capt. James Gibson", "artillery", 20, dict(guns=1)),
    ("rifles", "american", "riflemen", "Rifle companies, among them Moseley's battalion", "Capts. William Ireland and Nathan Parke", "riflemen", 50, dict(loose=True)),
    ("nymil1", "american", "16th and 17th", "New York Detached Militia: the 16th and 17th Regiments", "Brig. Gen. William Wadsworth; Lt. Cols. Farrand Stranahan and Thompson Mead", "militia", 340, {}),  # 171 known by name, doubled as the 371 to 740
    ("nymil2", "american", "18th to 20th", "New York Detached Militia: the 18th, 19th and 20th Regiments and Hopkins's", "Lt. Cols. Henry Bloom and Peter Allen", "militia", 210, {}),  # 171 known by name, doubled
    ("gray", "american", "Fort Gray", "Fort Gray battery: two 18-pounders, and a mortar near it", "Maj. John Lovett; Capts. A. Endicott and J. Pierce, New York artillery", "artillery", 71, dict(guns=3)),
    ("art2", "american", "2nd Artillery", "2nd US Artillery at the Lewiston dock: Towson's and Barker's companies, two 6-pounders", "Capts. Towson and Barker", "artillery", 103, dict(guns=2)),
    ("lm1", "american", "Lewiston militia", "New York militia who would not cross, at the embarkation point", "not named in the sources read", "militia", 1000, dict(ranks=8)),
    ("lm2", "american", "Lewiston militia", "New York militia who would not cross, in the camp at Lewiston", "not named in the sources read", "militia", 1000, dict(ranks=8)),
    # Brock's and Sheaffe's force: the Queenston garrison, the column from Fort George, Bullock's from Chippawa, Norton's
    ("gren49", "british", "Dennis", "Grenadier company, 49th Foot", "Capt. James Dennis", "infantry", 92, {}),
    ("brock49", "british", "Williams (Brock's party)", "Light company, 49th Foot: the men Brock led up the slope", "Capt. John Williams", "light_infantry", 40, {}),  # "fewer than fifty"; the company's 92 split
    ("light49", "british", "Williams", "Light company, 49th Foot: the rest of the company", "Capt. John Williams", "light_infantry", 52, {}),
    ("r41q", "british", "41st (Queenston)", "41st Foot detachment at Queenston", "not named in the sources read", "infantry", 10, {}),
    ("lin5", "british", "5th Lincoln", "Flank companies, 5th Lincoln Militia", "Capts. Samuel Hatt and James Durand", "militia", 100, {}),
    ("york2", "british", "2nd York", "Flank companies, 2nd York Militia", "Capts. John Chisholm and William Applegarth", "militia", 80, {}),
    ("york3", "british", "3rd York", "Flank companies, 3rd York Militia, from Brown's Point", "Lt. Col. John Macdonell; Capts. Duncan Cameron and Samuel Heward", "militia", 30, {}),
    ("lin3", "british", "3rd Lincoln", "Flank companies, 3rd Lincoln Militia", "not named in the sources read", "militia", 80, {}),  # not in Malcomson's order of battle
    ("redan_gun", "british", "redan", "The redan battery: an 18-pounder and an 8-inch mortar", "Lt. John Ball, 1st Lincoln Artillery", "artillery", 20, dict(guns=2)),
    ("vgun", "british", "Vrooman's", "Vrooman's Point battery: a 12-pounder and an 18-pounder carronade", "Lincoln artillery", "artillery", 15, dict(guns=2)),
    ("ninepdr", "british", "9-pounder", "A 9-pounder by the stone barrack in the village", "not named in the sources read", "artillery", 15, dict(guns=1)),
    ("derenzy", "british", "Derenzy", "41st Foot: Derenzy's men from Fort George", "Capt. William Derenzy", "infantry", 90, {}),
    ("mcintyre", "british", "41st light company", "41st Foot: the light company from Fort George", "Lt. Angus McIntyre", "light_infantry", 140, {}),
    ("crooks", "british", "Crooks", "Militia flank companies of the 1st and 4th Lincoln and the 1st York", "Capt. James Crooks", "militia", 130, {}),
    ("martin", "british", "Martin", "Regulars and militia under T. Martin", "T. Martin", "militia", 100, {}),
    ("runchey", "british", "Runchey", "Captain Runchey's Company of Coloured Men", "Capt. Robert Runchey", "militia", 38, dict(loose=True)),
    ("holcroft", "british", "Holcroft", "Royal Artillery: two 6-pounders and a 5.5-inch howitzer", "Capt. William Holcroft", "artillery", 33, dict(guns=3)),
    ("crowther", "british", "Crowther", "The car brigade: two 3-pounders", "Lt. William Crowther, 41st; Capt. Isaac Swayze", "artillery", 10, dict(guns=2)),
    ("dragoons", "british", "Dragoons", "Niagara Light Dragoons", "not named in the sources read", "cavalry", 25, {}),
    ("bullock", "british", "Bullock", "41st Foot: Bullock's companies from Chippawa", "Capt. Richard Bullock", "infantry", 150, {}),
    ("lin2", "british", "2nd Lincoln", "Flank companies, 2nd Lincoln Militia, from Chippawa", "Lt. Col. Thomas Clarke; Capts. Robert Hamilton and John Rowe", "militia", 100, {}),
    ("norton", "british", "Norton", "Grand River warriors: Mohawk, Cayuga, Onondaga, Oneida and others", "John Norton (Teyoninhokarawen), John Brant; Lt. William Kerr", "riflemen", 80, dict(loose=True)),
]
BASE = {row[0]: row for row in OOB}

# ---- the clock: 13 October 1812, local mean time ----
def sec(t): h, m, *s = map(int, t.split(':')); return h * 3600 + m * 60 + (s[0] if s else 0)
def fmt(s): s = int(round(s)); return f"{s // 3600:02d}:{s % 3600 // 60:02d}" + (f":{s % 60:02d}" if s % 60 else "")
def plus(t, mins): return fmt(sec(t) + mins * 60)
START, END = "03:30", "17:00"  # the note ends at 16:30; half an hour more keeps the closing chapter on screen

# ---- movement ----
KEYS = {}
def K(t, p, **kw): return dict(t=t, x=round(p[0]), y=round(p[1]), **kw)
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

PACE = 4  # km/h, a column of foot on the road
def walk(t0, pts, state="column", kmh=PACE):  # keys along a path at a marching pace
    pts = [p for i, p in enumerate(pts) if i == 0 or math.dist(p, pts[i - 1]) > 5]
    t, out = sec(t0), []
    for i, p in enumerate(pts):
        if i: t += math.dist(pts[i - 1], p) / (kmh / 3.6)
        out.append(K(fmt(t), p, h=heading(p, pts[i + 1]) if i + 1 < len(pts) else heading(pts[i - 1], p), **(dict(state=state) if i == 0 else {})))
    return out
def hold_until(id, t0):  # stand until the minute before t0, then turn and go
    if sec(t0) - sec(KEYS[id][-1]["t"]) > 120: at(id, plus(t0, -1))
def move(id, t0, pts, h=None, state="line", moving="column", kmh=PACE):  # from where it stands along pts at a pace; returns the arrival time
    hold_until(id, t0)
    ks = walk(t0, [last(id)] + pts, moving, kmh); ks[-1]["state"] = state
    if h is not None: ks[-1]["h"] = h
    keys(id, ks); return ks[-1]["t"]
def go(id, t0, t1, pts, h=None, state="line", moving="column"):  # from where it stands along pts, arriving at t1
    hold_until(id, t0)
    pts = [last(id)] + [p for p in pts if math.dist(p, last(id)) > 5]; d = [0]
    for a, b in zip(pts, pts[1:]): d.append(d[-1] + math.dist(a, b))
    ks = [K(fmt(sec(t0) + (sec(t1) - sec(t0)) * d[i] / d[-1]), p, h=heading(p, pts[i + 1]) if i + 1 < len(pts) else heading(pts[i - 1], p)) for i, p in enumerate(pts)]
    ks[0]["state"] = moving; ks[-1]["state"] = state
    if h is not None: ks[-1]["h"] = h
    keys(id, ks)
def lose(id, t, n): at(id, t, strength=carried(id, "strength") - n)
def fire(id, t0, t1, state="line", **kw): at(id, t0, state="firing", **kw); at(id, t1, state=state)
CROSSINGS = set()  # (unit, time) of each leg over the river, from a key on one bank to a key on the other
def cross(id, t0, t1, p, state="line", h=None):  # over the river in the boats, from the bank it stands on to p on the other
    hold_until(id, t0); CROSSINGS.add((id, t0)); go(id, t0, t1, [p], h, state)
def off(p, dx, dy): return (p[0] + dx, p[1] + dy)
def road(line, a, b): return stretch(line, a, b)

# Where each unit stands at half past three: the first wave at the old portage landing, the later waves and the
# militia in the camps on the terrace behind it and at Lewiston, the guns on both banks, the 49th's companies and the
# militia in Queenston and at the redan, the 3rd Lincoln at Vrooman's. The 3rd York, Sheaffe's column, Bullock's
# companies and Norton's warriors are not yet on the map.
E = P['embark']
DAWN = dict(
    vrm=((E[0] + 40, E[1] + 60), 230), wool=((E[0] + 70, E[1] - 20), 230), chrystie=((E[0] + 110, E[1] + 90), 230),
    fenwick=((1150, 300), 230), mullany_f=((1220, 380), 230), mullany=((1300, 470), 230), gibson=((1380, 420), 230),
    rifles=((1260, 260), 230), nymil1=((1500, 650), 250), nymil2=((1650, 560), 250), lm1=((1150, 130), 250), lm2=((1800, 950), 250),
    gray=(P['fort_gray'], 290), art2=(P['dock_us'], 250),
    gren49=((450, -50), 120), brock49=((610, -430), 40), light49=((680, -430), 40), r41q=((420, -110), 90),
    lin5=((230, -120), 120), york2=((330, -150), 120), lin3=((-110, 1340), 90),
    redan_gun=(P['redan'], 40), vgun=(P['vrooman'], 120), ninepdr=(P['barrack'], 90),
)
for id, (p, h) in DAWN.items(): appear(id, START, p, h=h)
for id in ("york3", "derenzy", "mcintyre", "crooks", "martin", "runchey", "holcroft", "crowther", "dragoons"): appear(id, START, P['north_rd'], "hidden", h=180)
for id in ("bullock", "lin2"): appear(id, START, P['portage_s'], "hidden", h=0)
appear("norton", START, P['sheaffe_foot'], "hidden", h=180)
for id in ("vrm", "wool", "chrystie"): at(id, START, state="column")

B, COVE, SH, BR, CA, R, V = P['beach'], P['cove'], P['shore'], P['brow'], P['cantonment'], P['redan'], P['verge']
UP_RD = road(PORTAGE, P['dock'], (520, -500))  # from the village dock up the Portage road's line to the crest
def to_embark(id, t, dx=0, dy=0):  # from the camp on the terrace down to the old portage landing by t
    go(id, plus(t, -15), plus(t, -1), [off(E, dx, dy)], 250, "column")
# The American position from half past nine (Malcomson p. 167): a line at the redan and along the crest, fronting the
# village, and a second line facing south along the snake fence that parted the military reserve from Street's lot.
CREST_AT = dict(wool=(650, -430), rifles=(500, -450), gibson=(570, -480), vrm=(400, -470))
FENCE_AT = dict(nymil1=(360, -720), mullany=(480, -735), chrystie=(600, -750), mullany_f=(710, -765), nymil2=(720, -610))

# ---- four o'clock: the first wave pushes off from the old portage landing. Fort Gray's guns and the 2nd Artillery's
# at the Lewiston dock open on the village and the redan; the redan, Vrooman's Point and the village's 9-pounder fire on
# the boats. Chrystie's boat breaks a rowlock, drifts down under fire toward Hamilton Cove and goes back. ----
fire("gray", "04:02", "15:30"); fire("art2", "04:02", "15:00")
cross("vrm", "04:00", "04:30", off(B, -30, 40), "firing", 230); cross("wool", "04:00", "04:30", off(B, 15, -25), "firing", 230)
DRIFT = dry((860, 420))  # on the American shore, downstream opposite the cove
cross("chrystie", "04:00", "04:10", DRIFT, "column", 0); cross("chrystie", "04:10", "04:35", off(E, 110, 90), "line", 230)
fire("redan_gun", "04:04", "07:05"); fire("vgun", "04:04", "15:00"); fire("ninepdr", "04:04", "06:45")
fire("brock49", "04:30", "06:15"); fire("light49", "04:30", "06:15")
# ---- about 4:30 the first wave lands on the narrow beach 500 yards south of the village, below the redan; about five
# Dennis's grenadiers open on it from the Queenston landing, and it loses about fifty men ----
go("gren49", "04:25", "04:32", [(480, -70)], 125, "line"); at("gren49", "05:00", state="firing")
lose("vrm", "05:02", 40); lose("wool", "05:02", 10); lose("gren49", "05:10", 10)
at("vrm", "06:00", state="line"); at("wool", "06:00", state="line"); at("gren49", "06:00", state="line")
# ---- 5:30 to 7:00: Fenwick's boats, with part of Mullany's, cross in the second phase, are swept down past the
# village and land at Hamilton Cove about 6:30; one boat is sunk on the way. Dennis goes north to contain them.
# Williams's light company comes down from the redan to the village. Wool's party sets out along the gorge shore ----
to_embark("fenwick", "06:00", 40, -30); to_embark("mullany_f", "06:00", 70, 30)
cross("fenwick", "06:00", "06:30", off(COVE, -20, 0), "firing", 250); cross("mullany_f", "06:00", "06:30", off(COVE, -40, -50), "firing", 250)
lose("mullany_f", "06:31", 50)  # the boat sunk on the way over: a key in mid-river would be afloat
go("gren49", "06:35", "06:50", [(300, 220)], 0, "firing")
go("brock49", "06:20", "06:35", [(380, -150)], 300, "line"); go("light49", "06:22", "06:37", [(440, -120)], 300, "line")
go("wool", "06:00", "06:40", PATH[1:5], 180, "column"); go("wool", "06:40", "06:55", [BR], 300, "column")
go("wool", "06:55", "07:02", [CA], 40, "column"); go("wool", "07:02", "07:05", [off(R, 10, -25)], 330, "line", "charge")
# ---- about seven Wool's party comes in behind the redan and takes it; the Americans turn the 18-pounder on the
# British. The 9-pounder in the village is silent: Fort Gray's guns put it out of action ----
go("redan_gun", "07:07", "07:15", [(450, -150)], 300, "hidden", "retreat")  # the gunners go down the slope to the village
# ---- about 7:30: Brock leads fewer than fifty, most of them Williams's men, up the hollow of Queen Street and from the
# foot of the slope by the St Davids road toward the redan, with the 5th Lincoln's and 2nd York's companies behind. He
# is shot, and the attack falls back into the village. At Hamilton Cove Fenwick's men are beaten and taken; the boats
# with Mullany's men get away ----
go("brock49", "07:32", "07:36", [(250, -250)], 120, "line"); go("brock49", "07:37", "07:40", [(330, -320)], 60, "charge", "charge")
go("lin5", "07:32", "07:38", [(200, -210)], 120, "line"); go("york2", "07:32", "07:38", [(290, -190)], 120, "line")
at("wool", "07:38", state="firing"); lose("brock49", "07:40", 15); lose("wool", "07:41", 10); at("wool", "07:50", state="line")
go("brock49", "07:42", "07:52", [(360, -140)], 300, "line", "retreat")
go("lin5", "07:44", "07:54", [(230, -120)], 120, "line"); go("york2", "07:44", "07:54", [(330, -150)], 120, "line")
lose("fenwick", "07:40", 20); at("fenwick", "07:46", state="surrender"); at("fenwick", "08:15", state="hidden")
cross("mullany_f", "07:15", "07:40", off(E, 20, -60), "line", 230)
go("gren49", "07:35", "07:50", [(450, -50)], 120, "line")
# ---- 8:00 to 9:00: more Americans land on the beach and go up the fisherman's path to Wool (the village is still the
# British, so the path is the only way up). Macdonell brings Cameron's and Heward's 3rd York companies in from Brown's
# Point; with about twenty of the 49th and a few of the 41st he attacks along the slope from the west, and falls ----
for id, t, dx, dy in (("rifles", "07:20", 40, -10), ("mullany", "08:00", 40, 50)):
    to_embark(id, t, dx, dy); cross(id, t, plus(t, 25), off(B, -10 if id == "mullany" else -20, 20 if id == "mullany" else -30), "column", 230)
    go(id, plus(t, 27), plus(t, 40), PATH[1:5], 180, "column"); go(id, plus(t, 40), plus(t, 55), [BR], 300, "column")
    go(id, plus(t, 55), plus(t, 63), [CREST_AT["rifles"] if id == "rifles" else (580, -520)], 330, "line")
appear("york3", "07:30", P['north_rd'], "column", h=180)
t = move("york3", "07:31", road(RIVER_RD, P['north_rd'], P['village'])[1:] + [(260, -150)], 140)
assert sec(t) < sec("08:15"), t
for id, p in (("brock49", (300, -440)), ("r41q", (260, -460)), ("york3", (220, -430))):
    go(id, "08:20", "08:32", [p], 90, "line"); go(id, "08:35", "08:40", [off(p, 170, 30)], 90, "charge", "charge")
at("wool", "08:35", state="firing"); lose("wool", "08:40", 5); at("wool", "08:45", state="line"); fire("rifles", "08:35", "08:45")
lose("york3", "08:40", 10); lose("brock49", "08:40", 5); lose("r41q", "08:40", 2)
for id, p in (("brock49", (360, -140)), ("r41q", (420, -110)), ("york3", (260, -150))): go(id, "08:42", "08:54", [p], 300, "line", "retreat")
# ---- shortly after nine the British leave the village and march north about a mile to James Durham's farm, across
# the road from Vrooman's Point. Sheaffe's column from Fort George gathers there ----
DURHAM = dict(gren49=(-330, 1460), light49=(-400, 1390), brock49=(-410, 1310), r41q=(-330, 1320), lin5=(-490, 1460),
              york2=(-490, 1370), york3=(-300, 1560), ninepdr=(-250, 1290))
for i, id in enumerate(DURHAM):
    move(id, plus("09:02", 2 * i), [P['village']] + road(RIVER_RD, P['village'], (-28, 1400))[1:-1] + [DURHAM[id]], 180)
GATHER = dict(mcintyre=(-710, 1500), derenzy=(-620, 1600), crooks=(-810, 1400), martin=(-710, 1290), runchey=(-850, 1580),
              crowther=(-620, 1200), dragoons=(-910, 1260))
for i, id in enumerate(GATHER):
    appear(id, plus("08:40", 2 * i), P['north_rd'], "column", h=180)
    move(id, plus("08:41", 2 * i), road(RIVER_RD, P['north_rd'], (-20, 1800))[1:] + [GATHER[id]], 180, kmh=8 if id == "dragoons" else PACE)
# ---- after nine the village is empty, and the later waves land at the village dock and climb the Portage road's line
# to the crest. The militia of the first wave and Wool's men take their places. Chrystie crosses, takes command and
# sends Wool back; Gibson's iron 6-pounder comes over in pieces ----
for id, t in (("chrystie", "09:12"), ("gibson", "09:45")):
    if id != "chrystie": to_embark(id, t, 40, 30)
    cross(id, t, plus(t, 20), off(P['dock'], 30, -20), "column", 220)
    move(id, plus(t, 21), UP_RD[1:] + [FENCE_AT.get(id) or CREST_AT[id]], 180 if id == "chrystie" else 330)
go("vrm", "09:30", "09:55", PATH[1:], 300, "column"); move("vrm", "09:56", [CREST_AT["vrm"]], 330)
for id in ("wool", "rifles"): move(id, "09:30", [CREST_AT[id]], 330)
move("mullany", "10:00", [FENCE_AT["mullany"]], 180)
# ---- shortly after ten Holcroft's guns reach Vrooman's Point; about eleven they go into the north end of the village,
# by the milk house on the Hamilton property, with Derenzy's men to cover them, and fire on the heights and the boats.
# The 16th and 17th Militia cross to the dock, then the rest ----
appear("holcroft", "09:55", P['north_rd'], "column", h=180)
move("holcroft", "09:56", road(RIVER_RD, P['north_rd'], (-28, 1400))[1:] + [(-80, 1460)], 180)
HOL = (350, 150)
go("holcroft", "10:25", "11:01", road(RIVER_RD, (-40, 1000), (120, 250)) + [HOL], 100, "line")
go("derenzy", "10:10", "10:55", road(RIVER_RD, (-20, 1800), (120, 250)) + [(240, 220)], 100, "line")
fire("holcroft", "11:03", "15:00")
for id, t in (("nymil1", "10:30"), ("mullany_f", "11:00"), ("nymil2", "11:20")):
    to_embark(id, t, 50, 60 if id != "mullany_f" else -40)
    cross(id, t, plus(t, 20), off(P['dock'], 20, -10), "column", 220)
    move(id, plus(t, 21), UP_RD[1:] + [FENCE_AT[id]], 180)
# ---- about eleven Norton's warriors, who climbed the escarpment a mile west of the village, come at the Americans from
# the south and strike a militia scouting party beyond the fence. Scott takes command. About 11:30 he leads an attack
# against the warriors, with some success, and goes back to the fence; the warriors keep up their fire ----
appear("norton", "10:00", P['sheaffe_foot'], "skirmish", h=180)
go("norton", "10:01", "10:20", BRANCH[1:], 160, "skirmish", "skirmish"); go("norton", "10:21", "10:55", [(200, -930)], 40, "skirmish", "skirmish")
go("vrm", "10:42", "10:55", [(400, -880)], 180, "skirmish", "skirmish"); at("norton", "11:06", state="firing")
lose("vrm", "11:10", 8); go("vrm", "11:10", "11:19", [CREST_AT["vrm"]], 330, "line", "retreat")
for id in ("chrystie", "mullany"):
    p = FENCE_AT[id]; go(id, "11:30", "11:40", [off(p, -120, -170)], 210, "line", "charge"); go(id, "11:48", "12:00", [p], 180, "line", "column")
go("norton", "11:32", "11:45", [(-60, -1070)], 60, "skirmish", "retreat"); lose("norton", "11:45", 3)
go("norton", "12:05", "12:20", [(160, -900)], 40, "firing", "skirmish"); at("norton", "14:30", state="skirmish")
lose("nymil1", "12:40", 8); lose("mullany", "13:10", 5)
# ---- from one o'clock many of the militia slip down from the heights to the river ----
go("nymil2", "13:00", "13:20", [off(B, -40, -30)], 60, "line", "rout")
# ---- around one Sheaffe sets off from Durham's with about 650 men, south-west across the fields to the St Davids
# road. About two the column is at the foot of the mountain; it climbs the warriors' path a mile west of Queenston,
# crosses the upper plain to the Portage road and comes north-east past Daniel Rose's fields into Phelps's. There it
# must reverse, because it formed with its back to the Americans. The 49th's companies, the Queenston militia and
# Runchey's company turn east along the top instead, to come in on the left beside the warriors (the note's west wing).
# Bullock's 41st and the 2nd Lincoln's companies come down the Portage road from Chippawa ----
FOOT, TOP_ = P['sheaffe_foot'], P['sheaffe_top']
PHELPS_AT = dict(martin=(520, -1130), crooks=(590, -1140), mcintyre=(660, -1120), r41q=(720, -1145), dragoons=(640, -1220),
                 crowther=(675, -1060), bullock=(780, -1125), lin2=(840, -1140))
WEST_AT = dict(gren49=(140, -890), light49=(90, -840), brock49=(40, -790), york3=(0, -740), lin5=(60, -700), york2=(130, -760),
               runchey=(-40, -680))
COLUMN = ["mcintyre", "crooks", "martin", "r41q", "crowther", "dragoons", "gren49", "light49", "brock49", "york3", "lin5", "york2", "runchey"]
for q, id in enumerate(COLUMN):
    go(id, plus("13:00", q), plus("14:00", q), [(-420, 1120), off(FOOT, 0, 0)], 200, "column")
    go(id, plus("14:00", q), plus("14:07", q), BRANCH[1:], 180, "column")
    if id in PHELPS_AT:
        go(id, plus("14:07", q), plus("14:25", q), [P['junction']], 120, "column")
        go(id, plus("14:25", q), plus("14:40", q), road(PORTAGE, P['junction'], P['phelps'])[1:] + [PHELPS_AT[id]], 180, "line")
        at(id, plus("14:42", q), h=0)  # the column faced about: it had formed with its back to the American position
    else:
        go(id, plus("14:07", q), plus("14:50", q / 2), [(-600, -950), WEST_AT[id]], 80, "line")
for id, t, t1 in (("bullock", "14:00", "14:45"), ("lin2", "14:03", "14:46")):
    appear(id, t, P['portage_s'], "column", h=40)
    go(id, plus(t, 1), t1, road(PORTAGE, P['portage_s'], P['phelps'])[1:] + [PHELPS_AT[id]], 0, "line")
go("norton", "14:30", "14:50", [(-80, -820)], 80, "skirmish", "skirmish")
# ---- just after three Sheaffe orders the advance, northward and eastward across Street's fields: the regulars fire a
# volley and the light company charges with the bayonet; the warriors and Runchey's company come in along the brow from
# the west, and the car brigade's 3-pounders come up the Portage road on the east flank. The Americans resist briefly,
# and Wadsworth orders a retreat ----
CHARGE_AT = dict(martin=(430, -800), crooks=(500, -800), mcintyre=(580, -810), r41q=(640, -820), bullock=(700, -820), lin2=(780, -830))
for id, p in CHARGE_AT.items():  # the advance to within about a hundred yards of the fence, and the regulars' fire
    go(id, "15:01", "15:06", [(p[0], -880)], 0, "line" if id == "mcintyre" else "firing", "line")
for id in WEST_AT: at(id, "15:06", state="firing")
for id in list(FENCE_AT) + list(CREST_AT): at(id, "15:05", state="firing", **({"h": 180} if id in CREST_AT else {}))
for id, n in (("chrystie", 10), ("mullany", 15), ("nymil1", 20), ("mullany_f", 5), ("nymil2", 0), ("vrm", 5), ("wool", 10), ("rifles", 5), ("gibson", 3)):
    if n: lose(id, "15:07", n)
for id, n in (("mcintyre", 8), ("crooks", 5), ("martin", 4)): lose(id, "15:07", n)
at("mcintyre", "15:08", state="firing")  # the 41st's light company: a single volley, then the bayonet
for id, p in CHARGE_AT.items(): go(id, "15:09", "15:14", [p], 0, "line", "charge")
for id, p in WEST_AT.items(): go(id, "15:11", "15:18", [off(p, 180, 20)], 80, "line", "charge" if id != "runchey" else "skirmish")
go("norton", "15:11", "15:20", [(120, -640)], 70, "firing", "skirmish"); lose("norton", "15:21", 2)
go("crowther", "15:12", "15:20", road(PORTAGE, PHELPS_AT["crowther"], (650, -900))[1:] + [(650, -900)], 0, "firing", "column")
go("dragoons", "15:05", "15:20", [(600, -950)], 0, "line")
# ---- Wadsworth orders a retreat; then the American line breaks: part of it for the verge of the cliff above the
# redan, where Wadsworth and Chrystie surrender; Wool's men and Mullany's to the brow and down the gorge face to the
# shore, where Scott surrenders with 290 after three flags of truce. A bugle, about four, stops the musketry ----
VERGE_AT = dict(chrystie=(700, -520), nymil1=(540, -500), vrm=(620, -480), gibson=(600, -540), rifles=(660, -560))
RIVER_AT = dict(wool=PATH[4], mullany=PATH[3], mullany_f=PATH[2])
def halfway(a, b): return ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
for id, p in VERGE_AT.items():
    go(id, "15:16", "15:21", [halfway(last(id), p)], 30, "retreat", "retreat"); go(id, "15:22", "15:27", [p], 30, "rout", "rout")
for (id, p), d in zip(RIVER_AT.items(), ((0, 0), (-40, 20), (-20, 50))):
    b = off(BR, *d); go(id, "15:16", "15:21", [halfway(last(id), b)], 60, "retreat", "retreat"); go(id, "15:22", "15:28", [b], 60, "rout", "rout")
    go(id, "15:30", "15:36", [p], 0, "rout", "rout")
for id in VERGE_AT: at(id, "15:28", state="surrender")
for id in list(RIVER_AT) + ["nymil2"]: at(id, "15:38", state="surrender")
CRESTED = dict(martin=(430, -640), crooks=(500, -650), mcintyre=(560, -660), r41q=(620, -670), bullock=(690, -680), lin2=(770, -690))
for id, p in CRESTED.items(): go(id, "15:20", "15:45", [p], 0, "line")
for id in WEST_AT: at(id, "15:30", state="line")
for id in ("crowther", "norton", "holcroft"): at(id, "16:00", state="line")

assert set(KEYS) == set(BASE), set(KEYS) ^ set(BASE)
for id in KEYS:
    if carried(id, "state") != "hidden" and sec(KEYS[id][-1]["t"]) < sec(END): at(id, END)

# ---- assemble and check ----
units = []
TOP = {"infantry": 6, "light_infantry": 6, "militia": 6, "riflemen": 6, "artillery": 6, "cavalry": 15}  # km/h, the fastest any leg may go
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
            assert not wet(q), (id, a["t"], b["t"], q, "a leg through the water")
    state = None
    for k in ks:
        state = k.get("state", state)
        assert state == "hidden" or (ashore((k["x"], k["y"])) and max(abs(k["x"]), abs(k["y"])) < HALF), (id, k["t"], (k["x"], k["y"]), "afloat or off the map")
    units.append(dict(id=id, side=side, name=name, short=short, commander=commander, type=type, strength=strength, keys=ks, **extra))

# ---- chapters: (time, title, text, camera centre, metres across, playback speed, when) ----
# `when` holds a clock time the sources record, or a phrase; without one the card gives the nearest hour. Words in
# quotation marks were checked against the archive.org text of the book they come from; the rest is paraphrase.
CHAPTERS = [
    (START, "The old portage landing", "On 9 October Elliott took the Detroit and the Caledonia at Fort Erie. Van Rensselaer's first attempt to cross, on the night of the 10th, failed when the officer with the oars passed the landing in the dark, and a north-east storm followed that lasted twenty-eight hours. On the 12th Evans went over under a flag and came back sure an attack was coming. That night the regiments marched into Lewiston, and the boats came down on wagons from Gill Creek to the old portage landing, nearly a mile south of the village. At half past three Colonel Van Rensselaer reaches the landing and wakes Chrystie. No officer marshals the detachments to the boats, and the loading goes wrong at once. The question is whether the boats can put enough men across the river to take the heights, and to hold them.", [1150, 250], 1600, 60, "half-past three"),
    ("04:00", "The crossing", "At four the first wave pushes off: a column of militia under Lieutenant Colonel Solomon Van Rensselaer and the regulars of the 13th, in twelve boats of thirty men and two of eighty, by Cruikshank. Ten boats, with about three hundred men, reach the Canadian shore. Three turn back: Chrystie's breaks a rowlock and drifts down under fire toward Hamilton Cove before it goes back. Fort Gray's two 18-pounders and the 2nd Artillery's two 6-pounders at the Lewiston dock fire on the village. The redan's 18-pounder and mortar, the 9-pounder in the village and Vrooman's two guns, nearly a mile below, fire on the boats. The current runs at about four miles an hour.", [750, 0], 1500, 20, "four o'clock"),
    ("04:30", "The landing", "About half past four the first wave lands on a narrow, rocky beach 500 yards south of the village, below the redan. About five Dennis's grenadiers of the 49th open on it from the Queenston landing. The landing costs eight officers and forty-five men killed or wounded, by Cruikshank. Colonel Van Rensselaer is hit six times, in the hip, the thigh, the leg and the heel, and lies among the wounded on the beach.", [680, -200], 1000, 30, "about 4:30"),
    ("06:30", "Brock rides in", "\"Day dawned grey and chill with a thin fog rising from the river,\" Cruikshank writes. Just before dawn Brock rides in from Fort George, eleven kilometres, \"splashed with mud from head to foot\"; Glegg and Macdonell were roused to follow him. Fort Gray's guns have put the village's 9-pounder out of action, and Williams's light company has come down from the redan into the village. Fenwick's boats, with part of Mullany's, are swept down past the village and land at Hamilton Cove, at the mouth of the creek below the Hamilton house; one boat is sunk on the way. Dennis's grenadiers go north to hold them there. Along the gorge, Wool's party climbs the wall. At Fort George, Sheaffe sends three detachments up the river road.", [560, 0], 1500, 30, "just before dawn"),
    ("07:00", "The point of the rock", "Lieutenant Gansevoort points out a narrow fisherman's path. Wool's party, about 160 men of the 13th, goes south along the gorge shore, up the wall and in behind the redan by the British cantonment. He took it, he writes, without much resistance. The Americans swing the 18-pounder round to face the British, and Brock and the gunners go down the slope.", [700, -470], 900, 30, "about 7:00"),
    ("07:30", "Take breath, boys", "At the north end of the village Brock gathers part of the light company and the flank companies of the 5th Lincoln and 2nd York, and goes up the hollow of Queen Street to the foot of the escarpment by the St Davids road. From there he leads \"fewer than fifty, most of them Williams's men\", Malcomson writes, up the slope toward the redan: \"Take breath, boys — you will need it in a few moments.\" He is hit in the wrist, then in the breast near the heart, from less than fifty yards, by a rifleman said to be one Wilklow of Moseley's battalion. He falls at the foot of the heights, where the 1860 cenotaph stands, and his body is carried unseen to a house in the village. At Hamilton Cove Fenwick's men are beaten and taken; some get away with Mullany.", [400, -120], 1200, 20, "about 7:30"),
    ("08:30", "Macdonell's charge", "Cameron's and Heward's companies of the 3rd York come in from Brown's Point, three miles off, and more Americans land on the beach and climb the path to Wool. Williams forms part way down the hill on the west and attacks along the slope toward the battery with about twenty of the 49th, a few of the 41st, Cameron's thirty and twenty with Macdonell, against about four hundred Americans; the riflemen help to drive them back. Macdonell, mounted and urging the men on, is shot, and Williams is wounded in the head. The Americans take 21 prisoners and hold the high ground above Queenston.", [420, -330], 900, 30, "between eight and nine"),
    ("09:00", "To Durham's", "Shortly after nine the British leave the village and march north about a mile to James Durham's farm, across the road from Vrooman's Point. Sheaffe's men from Fort George gather there: the 41st under Derenzy and McIntyre, the militia flank companies under Crooks, Martin's regulars and militia, Runchey's company, the dragoons and the car brigade. Chrystie crosses to the empty village, climbs to the heights, takes command from Captain Machesney of the 6th and sends Wool, wounded, back to Lewiston. Wadsworth comes over and takes command, and Chrystie goes back to find the general.", [200, 650], 2600, 60, "shortly after 9:00"),
    ("10:00", "The heights held", "The Americans hold a line at the redan and along the crest, facing the village, and a second line facing south along the snake fence between the military reserve and Samuel Street's fields. Totten, the engineer, is sent to fortify the position, but there are no entrenching tools. By about ten, Lovett writes, the British guns in the village and at the redan are silent. The later waves land at the village dock and climb the Portage road. Gibson's iron 6-pounder comes over in pieces; Chrystie found only that one gun on the heights, with not a dozen rounds for it.", [520, -420], 1200, 120, "about ten o'clock"),
    ("11:00", "Norton strikes", "Shortly after ten Holcroft's guns reached Vrooman's Point. About eleven they go into the north end of the village, one by the milk house on the Hamilton property, with Derenzy's men of the 41st to cover them, and fire on the heights and the boats, which are soon down to three. On the heights fighting breaks out to the south: Norton's Grand River warriors, about eighty of the hundred and sixty who set out, have climbed the escarpment a mile west of the village, and strike a militia scouting party beyond the fence. At the landing a company of militia hears the war cries and refuses to cross. Van Rensselaer, Chrystie, Lovett and Mullany cross together. Scott, who came over with only his aide, takes command with Wadsworth's agreement; about half past eleven he leads an attack on the warriors that drives them back for a time.", [380, -500], 1500, 60, "about eleven o'clock"),
    ("13:00", "Sheaffe goes round", "Around one Sheaffe sets off from Durham's with about 650 regulars and militia in column, south-west across the fields toward the St Davids road. He does not climb the heights in front of the Americans; he will go up by the warriors' path a mile west of Queenston. On the heights the warriors keep up their fire from the south and west, and many of the American militia slip down to the river.", [-500, 350], 2800, 120, "around 1:00 p.m."),
    ("14:00", "Not a regiment, not a company", "About two Mead and Stranahan see a British column passing slantwise through the fields at the foot of the mountain. About then, Mead writes, Wadsworth receives orders from General Van Rensselaer to retreat. The general cannot make the militia at Lewiston cross; they refuse in the face of his orders, threats and pleas, Chrystie writes. His note to the heights reads: \"Not a regiment, not a company is willing to join you. Save yourselves by a retreat, if you can.\" And, Scott writes, \"No boats had arrived!\"", [-450, -700], 2400, 30, "about two o'clock"),
    ("14:15", "Round by the Portage road", "At about a quarter past two, Chrystie writes, the British troops parade in front of the Americans. Malcomson has the column cross the upper plain to the Portage road and turn north-east past Daniel Rose's fields into Elijah Phelps's, where Sheaffe must reverse it: it had formed with its back to the American position. Bullock's 150 of the 41st and the 2nd Lincoln's flank companies come down the Portage road from Chippawa, and arrive just before Sheaffe gives the order to advance. On the left, next to the warriors, are the 49th's companies, with militia and Runchey's company.", [100, -1450], 2400, 60, "a quarter after two"),
    ("15:00", "The volley and the charge", "Just after three Sheaffe orders the advance, on two fronts, northward and eastward across Street's fields. The regulars come within about a hundred yards and fire; the 41st's light company fires a single volley and charges with the bayonet. The warriors and Runchey's Company of Coloured Men come in along the brow from the west, and the car brigade's two 3-pounders come up the Portage road on the east flank. At the same moment, Mead writes, Wadsworth orders a retreat.", [430, -800], 1300, 20, "just after three"),
    ("15:21", "The verge of the cliff", "The Americans resist briefly, then break for the edge of the heights and the river. Wadsworth and Chrystie \"surrendered on the verge of the cliff\". Scott goes down to the boats at the water's edge and, after three attempts with a flag of truce, surrenders there with 290 officers and men; Captain Jacobs and young Brant seize his party first. Chrystie writes that not a boat was ready, nor any sign of one coming. About four a bugle, sounded again and again, stops the musketry. Sheaffe put the end at nearly three, others at four.", [680, -540], 1000, 30, "about four"),
    ("15:58", "After", "The prisoners march to Newark: 925 by the British return, 436 regulars and 489 militia by Malcomson, 958 by Cruikshank, Wadsworth among them; Sheaffe takes his sword on the field. Van Rensselaer reports 60 killed and 170 wounded; no exact count was ever made. Malcomson gives the British 20 killed, 85 wounded and 22 captured, and five Grand River warriors killed, whom the despatches leave out. A truce of three days follows for the wounded. Brock and Macdonell are buried at Fort George and later moved to the monument on these heights. Van Rensselaer resigns; Smyth takes command, and Sheaffe is made a baronet.", [450, -400], 2600, 60, "late afternoon"),
]
# Each chapter as the narrator speaks it (docs/specs/narration.md, Period scripts): the same facts in the prose of an
# officer's letter or dispatch of 1812, numbers written as they are said.
# Chapters whose line waits for the line before to end, so it is not cut off (docs/specs/narration.md, The line and
# its chapter). Their title and caption wait with it; the map does not.
JOINED = set()
# Chapters whose script is cut to fit its time on screen: it may leave facts out, never add one.
BRIEF = set()

NARRATION = {
    "The old portage landing": "The Niagara ran at about four miles an hour between Lewiston and Queenston; and every man who was to take the heights must first be rowed across it, under the British guns upon the other bank. General Van Rensselaer's first attempt, upon the night of the tenth, had failed when the officer with the oars passed the landing in the dark. At half past three upon the morning of the thirteenth the boats lay ready at the old portage landing; but no officer marshalled the men to them, and the loading went wrong at once.",
    "The crossing": "At four o'clock the first wave pushed off: a column of militia under Colonel Solomon Van Rensselaer, and the regulars of the Thirteenth. Fort Gray's eighteen-pounders fired upon the village, whilst the guns at the redan and at Vrooman's Point fired upon the boats. Ten boats, with about three hundred men, reached the Canadian shore. Three turned back; Chrystie's among them, which broke a rowlock and drifted down under fire before it went back.",
    "The landing": "About half past four the first wave landed upon a narrow, rocky beach below the redan, five hundred yards south of the village. About five o'clock Dennis's grenadiers of the Forty-ninth opened upon it from the Queenston landing. Colonel Van Rensselaer was hit six times, and lay among the wounded upon the beach; so the first wave lost its commander before it had left the shore.",
    "Brock rides in": "Just before dawn Brock rode in from Fort George, splashed with mud from head to foot. Below the village, Fenwick's boats had been swept past the landing to Hamilton Cove, and Dennis's grenadiers went north to hold them there. Along the gorge, meanwhile, Wool's party of the Thirteenth was climbing the wall; and at Fort George, Sheaffe sent three detachments up the river road.",
    "The point of the rock": "Lieutenant Gansevoort had pointed out a narrow fisherman's path. Wool's men, about a hundred and sixty of the Thirteenth, went up it and came in behind the redan; which they took, Wool wrote, without much resistance. They swung its eighteen-pounder round to face the British, and Brock and the gunners went down the slope. The battery that had fired upon the boats all morning was in American hands.",
    "Take breath, boys": "Brock did not wait for the troops coming up from Fort George. At the north end of the village he gathered part of the light company, with the flank companies of the Fifth Lincoln and the Second York, and led fewer than fifty men, most of them Williams's, up the slope toward the redan. \"Take breath, boys; you will need it in a few moments.\" He was hit in the wrist, and then in the breast near the heart, from less than fifty yards; and he fell at the foot of the heights. His body was carried unseen to a house in the village. At Hamilton Cove, meanwhile, Fenwick's men were beaten and taken.",
    "Macdonell's charge": "Cameron's and Heward's companies of the Third York came in from Brown's Point, three miles off, and the British tried the slope a second time. Williams came on along the hillside toward the battery with a few score of the Forty-ninth, the Forty-first and the York militia, against about four hundred Americans. Macdonell, mounted and urging the men on, was shot; Williams was wounded in the head; and the attack was driven back. The Americans held the high ground above Queenston.",
    "To Durham's": "Shortly after nine o'clock the British left the village altogether, and marched north about a mile to James Durham's farm; and there Sheaffe's men from Fort George gathered, the Forty-first, the militia flank companies, Runchey's company and the dragoons. Chrystie crossed to the empty village and climbed to the heights; and then Wadsworth came over and took command.",
    "The heights held": "The Americans held the crest, with one line facing the village and another facing south along a snake fence. But there were no entrenching tools; and Gibson's iron six-pounder, brought over in pieces, had not a dozen rounds.",
    "Norton strikes": "About eleven o'clock Holcroft's guns came into the north end of the village, and fired upon the heights and upon the boats, which were soon down to three. Then fighting broke out to the south. Norton's Grand River warriors, about eighty of them, had climbed the escarpment a mile west of the village, and struck a militia party beyond the fence. At the landing across the river a company of militia heard the war cries, and refused to cross. Scott, who had come over with only his aide, took command upon the heights; and about half past eleven he drove the warriors back for a time.",
    "Sheaffe goes round": "Around one o'clock Sheaffe set off from Durham's with about six hundred and fifty regulars and militia. He did not climb the heights in front of the Americans; he went round, to come up by the warriors' path a mile west of Queenston.",
    "Not a regiment, not a company": "At Lewiston, General Van Rensselaer could not make the militia cross; they refused his orders, threats and pleas. His note to the heights read: \"Not a regiment, not a company is willing to join you. Save yourselves by a retreat, if you can.\" And, Scott wrote, \"No boats had arrived!\"",
    "Round by the Portage road": "About a quarter past two the British column came across the upper plain to the Portage road, and formed in the fields south of the Americans; facing the wrong way at first, so that Sheaffe must reverse it. Bullock's hundred and fifty of the Forty-first came down the road from Chippawa just before he gave the order. The Americans who had climbed from the river were now to be attacked from the land side, with the gorge at their backs.",
    "The volley and the charge": "Just after three o'clock Sheaffe ordered the advance, northward and eastward across Street's fields. The regulars came within about a hundred yards and fired; the light company of the Forty-first fired a single volley, and charged with the bayonet. The warriors and Runchey's Company of Coloured Men came in along the brow from the west, and the car brigade's two guns up the Portage road upon the east. At the same moment, Mead wrote, Wadsworth ordered a retreat.",
    "The verge of the cliff": "The Americans broke for the edge of the heights and the river. Wadsworth and Chrystie surrendered on the verge of the cliff. Scott went down to the water's edge, and found not a boat ready; and there, at the third attempt with a flag of truce, he surrendered.",
    "After": "About four o'clock a bugle, sounded again and again, stopped the musketry. Nine hundred and twenty-five Americans marched to Newark as prisoners, by the British return, Wadsworth among them; and General Van Rensselaer resigned his command. The British had held the heights at the cost of a score of dead. But Brock and Macdonell were among them; and they lie now in the monument upon these heights.",
}
assert set(NARRATION) == {c[1] for c in CHAPTERS}, "every chapter has a narration script, and no script lacks a chapter"
# Cues (ADR-0038): words of a chapter's line tied to the moment of the action they name, a sound, or both, in the order
# they are spoken. `at` is the words, and the cue's moment is the first of them. `t` is the time of the action, a key of
# `unit` above: while the line is read, the clock follows the voice to it. `sound` says what is heard, and `take` is the
# library take that stands in for it until Dave auditions it; a sound with no take is on the search list.
# Moved to the narrator's order, all reconstructed minutes inside the sources' "about" hours (see sources, What is
# reconstructed): the guns opening at 04:02 and 04:04, not 04:00 and 04:30; Chrystie's drift; Dennis's march north and
# Wool's climb (06:35, 06:40); Wool's rush on the redan (07:02 to 07:05) and the gunners going down the slope (07:07);
# Brock's charge (07:32 to 07:42) and Fenwick's surrender (07:46); Macdonell's charge (08:35 to 08:42); Chrystie's and
# Gibson's crossings (09:12, 09:45) and Mullany's move to the fence (10:00); Holcroft's arrival (11:01), Norton's fire
# (11:06) and the scouting party's loss (11:10); Sheaffe's column on the upper plain (14:25 to 14:42) and Bullock's
# arrival (14:45); the advance, fire and charge (15:01 to 15:12); the retreat, break and surrenders (15:16 to 15:38);
# and the chapters "The verge of the cliff" (15:45 to 15:21) and "After" (16:30 to 15:58).
def cue(at_, t=None, unit=None, state=None, sound=None, take=None):
    c = dict(at=at_, t=t, unit=unit, state=state, sound=sound, take=take)
    return {k: v for k, v in c.items() if v is not None}
CUES = {
    "The crossing": [cue("pushed off", "04:00", "vrm", "column"),
                     cue("fired upon the village", "04:02", "gray", "firing", sound="Fort Gray's two eighteen-pounders", take="flintlock/heavy-1.m4a"),
                     cue("fired upon the boats", "04:04", "redan_gun", "firing", sound="the redan's eighteen-pounder and Vrooman's guns", take="flintlock/heavy-2.m4a"),
                     cue("went back", "04:10", "chrystie", "column")],
    "The landing": [cue("opened upon it", "05:00", "gren49", "firing", sound="the grenadiers' musketry", take="flintlock/volley-5.m4a"),
                    cue("was hit six times", "05:02", "vrm", "firing")],
    "Brock rides in": [cue("went north to hold them", "06:35", "gren49", "column"), cue("was climbing the wall", "06:40", "wool", "column")],
    "The point of the rock": [cue("came in behind the redan", "07:02", "wool", "charge"), cue("which they took", "07:05", "wool", "line"),
                              cue("Brock and the gunners went down", "07:07", "redan_gun", "retreat")],
    "Take breath, boys": [cue("he gathered part of the light company", "07:32", "brock49", "column"), cue("led fewer than fifty men", "07:37", "brock49", "charge"),
                          cue("He was hit in the wrist", "07:40", "brock49", "charge", sound="a rifle shot", take="flintlock/scatter-2.m4a"),
                          cue("he fell at the foot of the heights", "07:42", "brock49", "retreat"), cue("were beaten and taken", "07:46", "fenwick", "surrender")],
    "Macdonell's charge": [cue("tried the slope a second time", "08:35", "brock49", "charge"),
                           cue("was shot", "08:40", "york3", "charge", sound="a shot", take="flintlock/scatter-1.m4a"),
                           cue("the attack was driven back", "08:42", "brock49", "retreat")],
    "To Durham's": [cue("left the village altogether", "09:02", "gren49", "column"), cue("gathered", "09:08:09", "crooks", "line"),
                    cue("Chrystie crossed", "09:12", "chrystie", "column")],
    "The heights held": [cue("another facing south", "10:03:33", "mullany", "line"), cue("Gibson's iron six-pounder", "10:13:56", "gibson", "line")],
    "Norton strikes": [cue("came into the north end", "11:01", "holcroft", "line"),
                       cue("fired upon the heights", "11:03", "holcroft", "firing", sound="Holcroft's six-pounders and howitzer", take="flintlock/gun-5.m4a"),
                       cue("fighting broke out", "11:06", "norton", "firing", sound="scattered musketry to the south", take="flintlock/scatter-3.m4a"),
                       cue("struck a militia party", "11:10", "vrm", "retreat"), cue("heard the war cries", sound="war cries across the river"),
                       cue("drove the warriors back", "11:30", "chrystie", "charge")],
    "Sheaffe goes round": [cue("set off from Durham's", "13:00", "mcintyre", "column")],
    "Round by the Portage road": [cue("Portage road", "14:25", "mcintyre", "column"), cue("reverse it", "14:42", "mcintyre", "line"),
                                  cue("came down the road from Chippawa", "14:45", "bullock", "line")],
    "The volley and the charge": [cue("ordered the advance", "15:01", "martin", "line"),
                                  cue("and fired", "15:06", "martin", "firing", sound="the regulars' fire at a hundred yards", take="flintlock/volley-6.m4a"),
                                  cue("fired a single volley", "15:08", "mcintyre", "firing", sound="one volley from the light company", take="flintlock/volley-4.m4a"),
                                  cue("charged with the bayonet", "15:09", "mcintyre", "charge"), cue("came in along the brow", "15:11", "gren49", "charge"),
                                  cue("car brigade's two guns", "15:12", "crowther", "column"), cue("ordered a retreat", "15:16", "chrystie", "retreat")],
    "The verge of the cliff": [cue("broke for the edge", "15:22", "chrystie", "rout"), cue("surrendered on the verge", "15:28", "chrystie", "surrender"),
                               cue("went down to the water's edge", "15:30", "wool", "rout"), cue("he surrendered", "15:38", "wool", "surrender")],
    "After": [cue("a bugle", sound="a bugle, sounded again and again"), cue("stopped the musketry", "16:00", "crowther", "line")],
}
assert set(CUES) <= set(NARRATION), set(CUES) - set(NARRATION)
events = [dict(t=t, title=a, text=b, narration=NARRATION[a], **({"joined": True} if a in JOINED else {}), **({"brief": True} if a in BRIEF else {}),
               at=at_, view=v, speed=s, **({"when": w} if w else {}), **({"cues": CUES[a]} if a in CUES else {})) for t, a, b, at_, v, s, w in CHAPTERS]
for e in events:  # without `when` the card speaks the nearest hour (app.js chapterWhen), so it must be near the frame's clock
    s = sec(e["t"]) % 86400; hh = [n % 12 or 12 for n in (int(s // 3600), int(s // 3600) + 1)]; num = re.search(r"\d+", e.get("when", ""))
    assert not num or int(num[0]) in hh, (e["t"], e["when"], "the card's hour is not the frame's")
    assert e["speed"] in (1, 2, 5, 10, 20, 30, 60, 120, 300, 600, 1800, 3600, 7200), (e["t"], e["speed"], "not on the speed menu (sim.js SPEEDS)")
    assert "when" in e or abs(s - math.floor(s / 3600 + 0.5) * 3600) <= 15 * 60, (e["t"], e["title"], "give it a when")
    assert max(abs(e["at"][0]), abs(e["at"][1])) + e["view"] / 4 <= HALF, (e["title"], "a chapter framed off the map")

battle = dict(
    id="queenston-heights", name="Battle of Queenston Heights", date="1812-10-13", dateText="13 October 1812",
    place="Queenston, on the Niagara River, Upper Canada (Ontario), and Lewiston, New York",
    origin=dict(lat=LAT0, lon=LON0), extent=5000, start=START, end=END, sunrise="06:12", sunset="17:21", speed=30, lapse=1800, menPerDot=5,
    water=WATER, terrainExaggeration=1.5, contourInterval=5,
    trees=dict(density=0.0025, clear=[CLEAR_N, LEWISTON, PLATEAU]), fields=FIELDS,
    tints=[dict(color="rgba(118,124,132,0.32)", **{"from": START, "until": "08:30"})],  # the grey, chill morning after the storm
    wind=dict(x=-0.4, y=0.5), view=dict(x=0, y=0, width=5000),
    sides=dict(american=dict(name="Americans (Van Rensselaer, Scott)", color="#27497f", light="#6f8fc4", dark="#12254a"),
               british=dict(name="British, Canadians and allies (Brock, Sheaffe)", color="#b3331f", light="#d87a68", dark="#5a150c")),
    features=features, units=units, events=events,
    outcome={"result": "British victory: the Americans who crossed were driven to the cliff and the river and surrendered; Brock was killed", "losses": [
        ["american", "No exact count was ever made, Malcomson writes; Van Rensselaer's report is the closest: 60 killed and 170 wounded. Prisoners: 925 by the British return, 436 regulars and 489 militia by Malcomson, a brigadier general among them; Cruikshank gives 958. Other counts of the dead run from 60 to over 100, and Heriot wrote that two or three hundred drowned."],
        ["british", "Malcomson: 20 killed, Brock and Macdonell among them, 85 wounded and 22 captured, soon exchanged, and five Grand River warriors killed, whom the despatches leave out. Evans's return of 15 October gives 14 killed, 77 wounded and 21 missing, not counting the warriors."]],
        "note": "The clock times are officers' watches and recollections, and Malcomson's six phases built from them, good to about half an hour in the morning. His dawn at about 6:30 is probably sunrise on a modern clock; the replay keeps his times as he gives them, on local mean time. Sheaffe's route between the warriors' path and the Portage road is not traced, within 300 m."},
    sources=[
        "Robert Malcomson, <a href='https://archive.org/details/verybrilliantaff0000malc' target='_blank'><i>A Very Brilliant Affair: The Battle of Queenston Heights, 1812</i></a> (Robin Brass Studio, 2003): the clock in six phases, the landing places, Wool's path, Durham's farm, Sheaffe's route, the 1812 lots on the plateau and the American lines, the orders of battle (appendices F and J) and the losses. Maps by Christopher Johnson.",
        "E. A. Cruikshank, ed., <a href='https://archive.org/details/cihm_05284' target='_blank'><i>The Documentary History of the Campaign upon the Niagara Frontier in the Year 1812</i></a>, Part IV (Lundy's Lane Historical Society, 1900): Sheaffe's report of 13 October; Evans's returns of the killed, wounded and missing and of the prisoners; Stephen Van Rensselaer's letters to Eustis, Dearborn and Tompkins; the statements and letters of Chrystie, Mead, Wool, Lovett, Gist and Evans; the Buffalo Gazette, the Manlius Times, the Brown's Point narrative, the Quebec Mercury letters, Glegg, Jarvis, Ridout, Heriot and Woodruff.",
        "Solomon Van Rensselaer, <a href='https://archive.org/details/cihm_21524' target='_blank'><i>A Narrative of the Affair of Queenstown in the War of 1812</i></a> (New York, 1836): the boats, the first attempt, the crossing and the landing, by the colonel who led the first wave. Written to answer Armstrong, so partisan.",
        "E. A. Cruikshank, <a href='https://archive.org/details/queenstonheights00crui' target='_blank'><i>Queenston Heights</i></a> (lecture at Drummondville, 18 December 1889; 1890): the boats, the companies, the ground, the dawn, Brock's charge and the surrender.",
        "Winfield Scott, <a href='https://archive.org/details/memoirsoflieutge01scotrich' target='_blank'><i>Memoirs of Lieut.-General Scott</i></a>, vol. I (1864), ch. VI: Van Rensselaer's note and the end on the heights. Written fifty years after.",
        "Cross-checks: Wikipedia, <a href='https://en.wikipedia.org/wiki/Battle_of_Queenston_Heights' target='_blank'>Battle of Queenston Heights</a> (read 26 November 2026); J. Rickard at historyofwar.org; Parks Canada's Queenston Heights National Historic Site, which names the five warriors killed; the Friends of Fort George; the Canadian Encyclopedia.",
        "Terrain: " + T["source"] + ". Resampled to 10 m. The Sir Adam Beck reservoir and works of the 1950s are filled from the plateau round them, the Beck stations' gorge wall is rebuilt, and the park's trees on the crest are cut to the open plateau's height; the gorge's near-vertical walls read as 60 to 100 m ramps at this resolution. Places from OpenStreetMap contributors (ODbL): Brock's Monument and cenotaph, the village streets, the river road, York Road, the Portage road, the Lewiston landing and the markers; Vrooman's Battery from Waymarking, FortWiki and Wikipedia.",
        "What is reconstructed: positions read from Malcomson's maps by a two-point fit, within 150 to 250 m: the old portage landing, the landing beach, Hamilton Cove and Hamilton's house, the fisherman's path, Durham's farm, Phelps's, Street's, Chisholm's and Rose's fields, the snake fence and the American lines. The redan, from the walking-tour site, within 75 m; Fort Gray, from its board, within 150 m (Malcomson's map draws it 300 to 500 m further north); the warriors' path up the heights a mile west of the village, and the Portage road under the reservoir, within 300 m. Strengths are Malcomson's, except where the note infers them: the first militia column, the split of the militia that crossed (371 known by name of about 740), the split of Mullany's 240 and of the 49th's light company, the guns' crews, the riflemen, the 3rd Lincoln (not in his order of battle) and the militia who would not cross. Losses on the map are placed by the note.",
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
    print(f"{e['t']} {e['title']}: {' '.join(inside_)}")
