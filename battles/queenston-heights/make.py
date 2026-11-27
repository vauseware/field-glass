# Builds battles/queenston-heights/battle.json and fits terrain.json to 1812. Run from the repo root:
# python3 battles/queenston-heights/make.py
# Local metres from 43.1650N 79.0580W (x east, y north). The 5 km square holds Queenston and its landing, the escarpment
# face with the redan, the crest round Brock's Monument and the plateau behind it, the first 2 km of the gorge; across
# the river Lewiston, its landing and Fort Gray on the American heights; Vrooman's Point downstream; the St Davids road
# west along the foot of the escarpment and the Portage road south toward Chippawa. Every place is kept in latitude and
# longitude, or in the research note's local metres where the note derives it (N below), and converted once. The
# note's metres use M's own metres per degree, so N only names them. Anchors are OpenStreetMap points and the markers.
# The landing beach, Fenwick's cove, Hamilton's house, the fisherman's path, the redan, Fort Gray, the lines and the
# roads that are not traced are placed from the sources' words and the DEM, within 75 to 400 m, and labelled
# "about here". Strengths are the documents' round numbers split by the note; only the 41st's 300, the 49th's 160,
# Fenwick's 80 and the warriors' 100 are figures a source gives.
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
    # from the note's text and the DEM, within 75 to 400 m
    'redan': N(641, -375), 'fort_gray': N(1250, -700), 'landing_us': N(740, 950), 'beach': N(690, -160),
    'cove': N(400, 120), 'hamilton': N(330, 60), 'gorge_shore': N(830, -400), 'path_top': N(750, -600),
    'verge': N(600, -500), 'river_edge': N(820, -450), 'sheaffe_foot': N(-1300, -600), 'sheaffe_top': N(-1300, -1050),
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
for k in ('landing_us', 'beach', 'cove', 'gorge_shore', 'river_edge'): P[k] = dry(P[k])
for k, p in P.items(): assert ashore(p) and max(map(abs, p)) < HALF, (k, p, "an anchor in the river or off the map")

# ---- lines ----
# The river road from Fort George past Vrooman's into the village, and the Portage road up the heights, through the
# OpenStreetMap points the note gives; the Portage road's line under the reservoir is carried straight to the south
# edge, as the note does, within 300 m. The St Davids road runs along the foot of the escarpment through York Road's
# centre; Sheaffe's branch up the heights a mile west of the village is untraced, within 400 m.
RIVER_RD = [(0, 2490), (20, 1800), (-28, 1400), (P['memorial'][0], P['memorial'][1]), (120, 250), (P['village'][0], P['village'][1]), (P['front_st'][0], P['front_st'][1])]
PORTAGE = [(P['front_st'][0], P['front_st'][1]), (470, -300), (520, -500), (P['portage_up'][0], P['portage_up'][1]), (300, -960), (-150, -1300), (-100, -2490)]
ST_DAVIDS = [(P['village'][0], P['village'][1]), (120, -330), (P['york_rd'][0], P['york_rd'][1]), (-800, -570), (P['sheaffe_foot'][0], P['sheaffe_foot'][1]), (-2490, -620)]
BRANCH = [P['sheaffe_foot'], (-1320, -820), P['sheaffe_top'], (-800, -1060), (-200, -1010)]
CENTER_ST = [P['landing_us'], (P['museum'][0], P['museum'][1]), (P['lewiston'][0], P['lewiston'][1]), (2490, 830)]
TO_GRAY = [(1300, 700), (1300, 200), (1280, -300), P['fort_gray']]
PATH = [P['beach'], P['gorge_shore'], P['path_top']]  # Gansevoort's fisherman's path round the point of the rock

# ---- ground ----
CLEAR_N = [(-2500, -560), (-800, -540), (0, -430), (250, -250), (700, -120), (700, 2500), (-2500, 2500)]  # the plain and the village terrace
LEWISTON = [(800, 2500), (2500, 2500), (2500, 300), (1500, 300), (900, 450)]
PLATEAU = quad(0, -850, 880, -1500)  # the cleared ground south of the crest, as far as the Portage road
FIELDS = [quad(0, -850, 850, -1500), quad(-300, -150, 150, 400), quad(-1500, 0, -400, 700), quad(1350, 400, 2200, 1300)]
features = [
    dict(type="road", name="the river road, to Fort George", pts=RIVER_RD, **label_on((10, 2100), (20, 1800), -50)),
    dict(type="road", name="the Portage road (south of the heights about here)", pts=PORTAGE, **label_on((-150, -1300), (-100, -2490), -30)),
    dict(type="road", name="the St Davids road", pts=ST_DAVIDS, **label_on((-1300, -600), (-800, -570), 40)),
    dict(type="road", name="Sheaffe's road up the heights (about here)", pts=BRANCH, **label_on((-1320, -820), P['sheaffe_top'], 30)),
    dict(type="road", name="Center Street", pts=CENTER_ST),
    dict(type="road", name="the road to Fort Gray (about here)", pts=TO_GRAY),
    dict(type="road", name="fisherman's path (about here)", pts=PATH),
    dict(type="battery", name="the redan (about here)", poly=rect(P['redan'], 200, 30, 20), at=[P['redan'][0] - 140, P['redan'][1] + 10]),
    dict(type="battery", name="Vrooman's battery", poly=rect(P['vrooman'], 90, 30, 20), at=[P['vrooman'][0] - 200, P['vrooman'][1]]),
    dict(type="battery", name="Fort Gray (about here)", poly=rect(P['fort_gray'], 270, 30, 20), at=[P['fort_gray'][0] + 30, P['fort_gray'][1] + 90]),
    dict(name="Queenston", at=[P['village'][0] - 150, P['village'][1] + 120]),
    dict(name="Lewiston", at=[P['lewiston'][0], P['lewiston'][1] + 120]),
    dict(name="Lewiston landing", at=[P['landing_us'][0] + 230, P['landing_us'][1] + 60]),
    dict(name="Queenston Heights", at=[150, -820]),
    dict(name="where Brock fell (1860 cenotaph)", at=[P['cenotaph'][0] - 260, P['cenotaph'][1] + 30]),
    dict(name="Brock's Monument (1853)", at=[P['monument'][0] - 30, P['monument'][1] - 70]),
    dict(name="Hamilton's house (about here)", at=[P['hamilton'][0] - 170, P['hamilton'][1] + 20]),
    dict(name="the landing beach (about here)", at=[P['beach'][0] - 230, P['beach'][1] - 20]),
    dict(name="Vrooman's Point", at=[P['vrooman'][0] - 200, P['vrooman'][1] + 80]),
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
OOB = [
    # Van Rensselaer's Army of the Centre: the men who crossed, the guns on the American bank, the militia who would not
    ("vrm", "american", "militia column", "First militia column: detachments of the 16th to 20th New York Militia", "Lt. Col. Solomon Van Rensselaer", "militia", 150, {}),
    ("wool", "american", "Wool", "13th US Infantry: Wool's, Ogilvie's, Malcolm's and Armstrong's companies", "Capt. John E. Wool", "infantry", 150, {}),
    ("wave2", "american", "second wave", "13th US Infantry: two companies of the second wave", "not named in the sources read", "infantry", 100, {}),
    ("fenwick", "american", "Fenwick", "US Light Artillery detachment, crossing as infantry", "Lt. Col. John R. Fenwick", "infantry", 80, {}),
    ("moseley", "american", "Moseley", "Volunteer riflemen of Moseley's battalion", "not named in the sources read", "riflemen", 50, dict(loose=True)),
    ("chrystie", "american", "Chrystie", "13th US Infantry: the rest of the first regular column", "Lt. Col. John Chrystie; Capt. Lawrence", "infantry", 150, {}),
    ("r23", "american", "23rd", "23rd US Infantry", "Maj. James R. Mullany", "infantry", 250, {}),
    ("r6", "american", "6th Infantry", "6th US Infantry detachment", "not named in the sources read", "infantry", 100, {}),
    ("scott", "american", "Scott", "2nd US Artillery: Scott's detachment with a 6-pounder", "Lt. Col. Winfield Scott; Lt. Joseph G. Totten", "artillery", 60, dict(guns=1)),
    ("wadsworth", "american", "Wadsworth", "New York militia: the reinforcement", "Brig. Gen. William Wadsworth", "militia", 260, {}),
    ("gray", "american", "Fort Gray", "Fort Gray battery: two 18-pounders and two 6-pounders", "John Lovett and the New York artillery", "artillery", 40, dict(guns=4)),
    ("lguns", "american", "Lewiston guns", "Guns at the Lewiston landing", "New York militia artillery", "artillery", 40, dict(guns=2)),
    ("lm1", "american", "Lewiston militia", "New York militia who would not cross: Stranahan's and Mead's regiments", "Lt. Cols. Stranahan and Mead", "militia", 1000, dict(ranks=8)),
    ("lm2", "american", "Lewiston militia", "New York militia who would not cross: Bloom's and Allen's regiments", "Lt. Cols. Bloom and Allen", "militia", 1000, dict(ranks=8)),
    # Brock's and Sheaffe's force: the Queenston garrison, the column from Fort George, Bullock's from Chippawa, Norton's
    ("gren49", "british", "Dennis", "Grenadier company, 49th Foot", "Capt. James Dennis", "infantry", 80, {}),
    ("light49", "british", "Williams", "Light company, 49th Foot", "Capt. John Williams", "light_infantry", 80, {}),
    ("lin5", "british", "5th Lincoln", "Flank companies, 5th Lincoln Militia", "Capts. Hatt and Durand", "militia", 100, {}),
    ("york2", "british", "York militia", "Flank companies, 2nd York Militia", "Capts. Duncan Cameron and Samuel Heward; Lt. Col. John Macdonell", "militia", 100, {}),
    ("lin3", "british", "3rd Lincoln", "Flank companies, 3rd Lincoln Militia", "not named in the sources read", "militia", 80, {}),
    ("redan_gun", "british", "redan gun", "The redan battery: an 18-pounder", "Lincoln artillery under Royal Artillery direction", "artillery", 20, dict(guns=1)),
    ("vgun", "british", "Vrooman's gun", "Vrooman's Point battery: a 24-pounder", "Lincoln artillery", "artillery", 15, dict(guns=1)),
    ("ninepdr", "british", "9-pounder", "A 9-pounder in the village", "not named in the sources read", "artillery", 15, dict(guns=1)),
    ("r41", "british", "41st", "41st Foot: Sheaffe's companies from Fort George, with the light company", "Maj. Gen. Roger Hale Sheaffe; Capt. William Derenzy; Lt. McIntyre", "infantry", 300, {}),
    ("fgm", "british", "Fort George militia", "Militia flank companies of the 1st and 4th Lincoln and the 1st York", "not named in the sources read", "militia", 250, {}),
    ("runchey", "british", "Runchey", "Captain Runchey's Company of Coloured Men", "Capt. Robert Runchey", "militia", 30, dict(loose=True)),
    ("holcroft", "british", "Holcroft", "Royal Artillery: two 6-pounders and a 5.5-inch howitzer", "Capt. William Holcroft", "artillery", 40, dict(guns=3)),
    ("crowther", "british", "Crowther", "41st detachment with two 3-pounders", "Lt. William Crowther; Capt. Isaac Swayze", "artillery", 20, dict(guns=2)),
    ("dragoons", "british", "Dragoons", "Niagara Light Dragoons", "not named in the sources read", "cavalry", 20, {}),
    ("bullock", "british", "Bullock", "41st Foot: Bullock's company from Chippawa", "Capt. Richard Bullock", "infantry", 150, {}),
    ("lin2", "british", "2nd Lincoln", "Flank companies, 2nd Lincoln Militia", "Capts. Robert Hamilton and John Rowe", "militia", 100, {}),
    ("norton", "british", "Norton", "Grand River warriors: Mohawk, Cayuga, Onondaga, Oneida and others", "John Norton (Teyoninhokarawen), John Brant; Lt. William Kerr", "riflemen", 100, dict(loose=True)),
]
BASE = {row[0]: row for row in OOB}

# ---- the clock: 13 October 1812, local mean time ----
def sec(t): h, m, *s = map(int, t.split(':')); return h * 3600 + m * 60 + (s[0] if s else 0)
def fmt(s): s = int(round(s)); return f"{s // 3600:02d}:{s % 3600 // 60:02d}" + (f":{s % 60:02d}" if s % 60 else "")
def plus(t, mins): return fmt(sec(t) + mins * 60)
START, END = "03:30", "16:30"

# ---- movement ----
KEYS = {}
def K(t, p, **kw): return dict(t=t, x=round(p[0]), y=round(p[1]), **kw)
def carried(id, f): return next((k[f] for k in reversed(KEYS.get(id, [])) if f in k), {"state": "line", "strength": BASE[id][6]}.get(f))
def keys(id, ks):  # every leg starts where the unit stands, unless it is coming out of hiding
    have = KEYS.setdefault(id, [])
    if have and ks:
        a, b = have[-1], ks[0]
        assert carried(id, "state") == "hidden" or (a["x"], a["y"]) == (b["x"], b["y"]), (id, a["t"], b["t"], "a leg must start where the unit stands")
        if a["t"] == b["t"]: a.update({k: v for k, v in b.items() if k != "t"}); ks = ks[1:]
    have += ks
def last(id): k = KEYS[id][-1]; return (k["x"], k["y"])
def at(id, t, **kw): keys(id, [K(t, last(id), **kw)])  # a change in place
def appear(id, t, p, state="line", **kw): keys(id, [K(t, p, state=state, **kw)])

# Where each unit stands at half past three: the first wave at the Lewiston landing, the reinforcements and the militia
# in the camps behind it, the guns on both banks, the 49th's companies and the Lincoln militia in Queenston and at the
# redan, the 3rd Lincoln at Vrooman's. The York companies, Sheaffe's column, Bullock and Norton are not yet on the map.
L = P['landing_us']
DAWN = dict(
    vrm=((L[0] + 40, L[1] + 40), 200), wool=((L[0] + 80, L[1] - 10), 200), wave2=((L[0] + 150, L[1] + 60), 200),
    fenwick=((L[0] + 170, L[1] - 30), 200), moseley=((L[0] + 230, L[1] + 20), 200), chrystie=((L[0] + 100, L[1] + 110), 200),
    r23=((1250, 1150), 250), r6=((1400, 1150), 250), scott=((1550, 1050), 250), wadsworth=((1350, 950), 250),
    gray=(P['fort_gray'], 290), lguns=((L[0] + 120, L[1] - 120), 210), lm1=((1700, 1300), 250), lm2=((1800, 650), 250),
    gren49=((330, 0), 120), light49=((P['redan'][0] - 30, P['redan'][1] - 50), 30), lin5=((180, 60), 120),
    lin3=((P['vrooman'][0] - 80, P['vrooman'][1] - 30), 90), redan_gun=(P['redan'], 30), vgun=(P['vrooman'], 120), ninepdr=((350, 60), 90),
)
for id, (p, h) in DAWN.items(): appear(id, START, p, h=h)
for id in ("york2", "r41", "fgm", "runchey", "holcroft", "crowther", "dragoons", "bullock", "lin2", "norton"):
    appear(id, START, (0, 2400) if id not in ("bullock", "lin2") else (-100, -2400), "hidden", h=180)

assert set(KEYS) == set(BASE), set(KEYS) ^ set(BASE)
for id in KEYS:
    if carried(id, "state") != "hidden" and sec(KEYS[id][-1]["t"]) < sec(END): at(id, END)

# ---- assemble and check ----
CROSSINGS = set()  # (unit, time) of each leg over the river, from a key on one bank to a key on the other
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
    features=features, units=units, events=[],
    sources=["Terrain: " + T["source"] + ". Resampled to 10 m."],
)
json.dump(battle, open(HERE + "battle.json", "w"), indent=1)
print(len(units), "units,", len(features), "features,", sum(u["strength"] for u in units if u["side"] == "american"), "Americans,", sum(u["strength"] for u in units if u["side"] == "british"), "British")
