# Builds battles/wilderness/battle.json. Run from the repo root: python3 battles/wilderness/make.py
# Local metres from 38.3030N 77.7330W (x east, y north). The 9 km square holds both fights of 5 and 6 May 1864 and the
# woods between them: Ewell's line west of Saunders Field, the Higgerson and Lacy fields and Wilderness Tavern on the
# Orange Turnpike in the north; Parker's Store, the Chewning and Widow Tapp farms, the Brock Road and Plank Road junction,
# Hancock's left on the Brock Road and the unfinished railroad in the south; and the woods north of the turnpike where
# Gordon turned Sedgwick's flank. Germanna Ford, Chancellorsville, Todd's Tavern and Spotsylvania are outside it.
# Every fact comes from the research note on issue #209 (docs/plans/research/wilderness-research.md, not committed).
# Anchors, roads, the railroad bed and the streams are OpenStreetMap points kept in latitude and longitude and converted
# once. The Parker's Store road, the Culpeper Mine Road and the 1864 Germanna Plank Road south-east of Wilderness Tavern
# are not in OpenStreetMap: the note places them from the American Battlefield Trust maps or from the reports' words, in
# local metres, within 100 to 400 m. Unit places are the note's, in local metres, read off those maps or derived from
# the reports' distances. The fields are the note's boxes. Lake of the Woods and the Lake Wilderness ponds are modern;
# with `water` unset the page draws them as ground, as the note asks.
import json, math, re, datetime as dt
HERE = "battles/wilderness/"
LAT0, LON0 = 38.3030, -77.7330
KX, KY = 111320 * math.cos(math.radians(LAT0)), 111320  # tools/fetch_terrain.py's metres per degree
def M(lat, lon): return (round((lon - LON0) * KX), round((lat - LAT0) * KY))
EDGE = 4500

# ---- terrain ----
T = json.load(open(HERE + "terrain.json"))
COLS, SP = T["cols"], T["spacing"]; HALF = COLS * SP / 2
assert min(T["z"]) > 0.1, min(T["z"])  # the page draws exactly 0 as missing data; this ground is 65 to 144 m
def z(x, y):
    r, c = int((HALF - y) / SP), int((x + HALF) / SP)
    return T["z"][r * COLS + c] if 0 <= c < COLS and 0 <= r < COLS else -1
def on_map(p, m=0): return max(abs(p[0]), abs(p[1])) <= EDGE - m
def on_land(p): return on_map(p) and z(*p) > 0.1

# ---- geography: places (OpenStreetMap nodes and ways, the ids in the note's table 1.2; about 15 m) ----
PLACES = {
    'saunders_w': (38.31644, -77.75957),    # Hill-Ewell Drive meets the turnpike: Ewell's works crossed the road here
    'saunders': (38.31613, -77.75918),      # the park's Saunders Field node
    'shelter': (38.31754, -77.75637),       # the exhibit shelter on the east side of the field
    'higgerson': (38.30899, -77.75269),     # Higgerson farmhouse ruins
    'lacy': (38.31940, -77.73153),          # Ellwood, Warren's headquarters
    'grant_hq': (38.32266, -77.73406),      # Grant's headquarters marker
    'tavern': (38.32458, -77.72283),        # Wilderness Tavern site
    'brock_n': (38.31650, -77.70708),       # Brock Road meets the Germanna Plank Road in 1864, about here (±200 m)
    'junction': (38.30096, -77.70938),      # Brock Road and Orange Plank Road
    'vermont': (38.29906, -77.71027),       # Vermont monument
    'longstreet': (38.29798, -77.71440),    # Longstreet's wounding marker
    'wadsworth': (38.29522, -77.71808),     # Wadsworth monument
    'tapp_e': (38.29412, -77.71917),        # Hill-Ewell Drive meets the Plank Road, the east end of the Tapp clearing
    'tapp': (38.29430, -77.72466),          # the park's Widow Tapp field node
    'chewning': (38.29315, -77.74438),      # Chewning farm
    'parker': (38.27513, -77.75721),        # Parker's Store (Parker hamlet)
    'cm_track': (38.32304, -77.75872),      # the surviving trace of the Culpeper Mine Road
}
P = {k: M(*v) for k, v in PLACES.items()}
# Placed by the note from a map or the reports' words, in local metres
P.update({
    'tapp_house': (860, -1060),    # the black square on the ABT Plank Road map, ±100
    'poague': (450, -1150),        # "on the west side of the field", ±150
    'gully': (-2130, 1540),        # "running midway across the little field was a gully", ±80
    'barlow_hill': (3250, -1700),  # "high, clear ground in front of the Brock road", ±400
    'gordon_field': (-2720, 2920), # "at a distance of 400 yards from this flank of the enemy lay an open field", ±300
    'jones_field': (-1220, 300),   # "the vicinity of Jones' Field", ±300
    'rr_tapp': (874, -2490),       # the railroad bed nearest the Tapp farm
})

# ---- geography: lines (OpenStreetMap ways, the ids in the note's section 1.3) ----
LL = {
    'turnpike': [(38.3095970, -77.7894990), (38.3106930, -77.7846570), (38.3121050, -77.7784880), (38.3130748, -77.7742157), (38.3140930, -77.7698500), (38.3150480, -77.7657380), (38.3160010, -77.7615110), (38.3162660, -77.7603260), (38.3172478, -77.7560016), (38.3194860, -77.7460670), (38.3202290, -77.7426160), (38.3223260, -77.7333250), (38.3231230, -77.7314690), (38.3238940, -77.7303820), (38.3237685, -77.7278402), (38.3242062, -77.7268551), (38.3245753, -77.7228278), (38.3241445, -77.7187210), (38.3230978, -77.7118607), (38.3204322, -77.7031906), (38.3174899, -77.6952427)],
    'germanna': [(38.3470052, -77.7470761), (38.3436502, -77.7443842), (38.3406914, -77.7412851), (38.3331173, -77.7345032), (38.3262222, -77.7280835), (38.3253033, -77.7262549), (38.3245753, -77.7228278), (38.3229718, -77.7239526)],
    'plank': [(38.2700600, -77.7886730), (38.2697340, -77.7816320), (38.2696400, -77.7774040), (38.2700650, -77.7746220), (38.2715690, -77.7709850), (38.2727840, -77.7679690), (38.2739040, -77.7632310), (38.2750570, -77.7582710), (38.2761000, -77.7538070), (38.2774460, -77.7479130), (38.2785760, -77.7430280), (38.2797320, -77.7393360), (38.2816530, -77.7355500), (38.2835180, -77.7319170), (38.2857150, -77.7294960), (38.2879520, -77.7272920), (38.2910800, -77.7229840), (38.2941210, -77.7191680), (38.2958370, -77.7171720), (38.2979965, -77.7146026), (38.2993800, -77.7123010), (38.3009465, -77.7095489), (38.3023000, -77.7069320), (38.3028450, -77.7034440), (38.3036290, -77.6977200), (38.3037700, -77.6937130), (38.3047020, -77.6881770), (38.3053110, -77.6850720)],
    'brock': [(38.3165020, -77.7070760), (38.3148250, -77.7078010), (38.3122700, -77.7086880), (38.3092760, -77.7084350), (38.3070910, -77.7086320), (38.3054100, -77.7093190), (38.3020210, -77.7090480), (38.3009465, -77.7095489), (38.2978450, -77.7073890), (38.2954820, -77.7060780), (38.2940690, -77.7036200), (38.2922770, -77.7021090), (38.2904760, -77.7001250), (38.2893000, -77.6977010), (38.2877540, -77.6958120), (38.2869620, -77.6920960), (38.2858540, -77.6892020), (38.2844810, -77.6865680), (38.2823770, -77.6836930), (38.2805920, -77.6816370), (38.2782570, -77.6804120), (38.2745750, -77.6791569)],
    'hill_ewell': [(38.3164380, -77.7595740), (38.3155910, -77.7587570), (38.3146700, -77.7561980), (38.3141420, -77.7536890), (38.3126290, -77.7521130), (38.3104530, -77.7511170), (38.3086700, -77.7497210), (38.3063300, -77.7490270), (38.3046910, -77.7477390), (38.3026890, -77.7438394), (38.2998980, -77.7428710), (38.2969620, -77.7443100), (38.2947910, -77.7424180), (38.2935740, -77.7392850), (38.2948290, -77.7349310), (38.2940010, -77.7294000), (38.2936410, -77.7265410), (38.2947680, -77.7246080), (38.2950050, -77.7222200), (38.2941210, -77.7191680)],
    'railroad': [(38.2643331, -77.7958193), (38.2666412, -77.7853695), (38.2688220, -77.7758500), (38.2707390, -77.7671680), (38.2731440, -77.7563930), (38.2769577, -77.7392792), (38.2793429, -77.7286139), (38.2816833, -77.7182284), (38.2829129, -77.7121130), (38.2831656, -77.7094308), (38.2829971, -77.7077141), (38.2823908, -77.7050534), (38.2810273, -77.7012983), (38.2799288, -77.6982865), (38.2768970, -77.6904350), (38.2755949, -77.6871126), (38.2746600, -77.6844969), (38.2742557, -77.6808706)],
    'wilderness_run': [(38.3132917, -77.7386789), (38.3181141, -77.7290911), (38.3234485, -77.7267616), (38.3246975, -77.7263901), (38.3303001, -77.7218403), (38.3363934, -77.7158797), (38.3449615, -77.7140033)],
    'mill_branch': [(38.3072360, -77.7608093), (38.3102409, -77.7508802), (38.3115881, -77.7446365), (38.3132917, -77.7386789)],
    'south_run': [(38.2958580, -77.7699705), (38.2998496, -77.7486595), (38.3104349, -77.7367287), (38.3127372, -77.7366770)],
    'tapp_drain': [(38.3017105, -77.7324246), (38.3046293, -77.7350748), (38.3056025, -77.7352148)],
    'flat_run': [(38.3073379, -77.7952063), (38.3162229, -77.7896234), (38.3246931, -77.7841638), (38.3253004, -77.7822958)],
    'brock_run': [(38.2923275, -77.7102575), (38.2846005, -77.7020945), (38.2782488, -77.6939803), (38.2752674, -77.6907929)],
}
L = {k: [M(*p) for p in v] for k, v in LL.items()}
TP, GP, PL, BR, RR = L['turnpike'], L['germanna'], L['plank'], L['brock'], L['railroad']
# Not in OpenStreetMap, in local metres from the note: the wartime track from the Lacy house to Parker's Store, read off
# the ABT maps to the Jones field (±100) and carried on past the Chewning farm (±300); the Culpeper Mine Road from the
# turnpike to the north edge (±300; its last point is carried on along the map's line, ±400); and the Germanna Plank
# Road from the tavern south-east past the Brock Road to the Orange Plank Road, "a mile in advance" (±400).
PS_ROAD = [P['lacy'], (90, 1620), (-290, 1190), (-660, 790), (-1000, 510), (-1210, 280), (-1150, -300), P['chewning'], (-1500, -2000), P['parker']]
CM_ROAD = [(-1950, 1600), (-1920, 2280), (-1830, 2520), (-1680, 2980), (-1220, 4420)]
GP_SE = [P['tavern'], GP[-1], P['brock_n'], (4170, 250)]
# Brock Road north of the Plank Road junction was the 1864 road from the Germanna Plank Road down (OSM 206531444).
JUNCTION, BROCK_N, TAVERN, LACY, TAPP, PARKER, CHEWNING = P['junction'], P['brock_n'], P['tavern'], P['lacy'], P['tapp'], P['parker'], P['chewning']

def dist_line(p, line):
    best = 1e18
    for (xa, ya), (xb, yb) in zip(line, line[1:]):
        dx, dy = xb - xa, yb - ya; t = max(0, min(1, ((p[0] - xa) * dx + (p[1] - ya) * dy) / (dx * dx + dy * dy or 1)))
        best = min(best, math.hypot(p[0] - xa - t * dx, p[1] - ya - t * dy))
    return best
def along(line, a, b):  # the stretch of a road between the points on it nearest a and b
    def proj(p):
        best = None
        for i, (u, v) in enumerate(zip(line, line[1:])):
            dx, dy = v[0] - u[0], v[1] - u[1]; t = max(0, min(1, ((p[0] - u[0]) * dx + (p[1] - u[1]) * dy) / (dx * dx + dy * dy or 1)))
            q = (u[0] + t * dx, u[1] + t * dy)
            if best is None or math.dist(p, q) < best[0]: best = (math.dist(p, q), i + t, q)
        return best[1], best[2]
    (sa, qa), (sb, qb) = proj(a), proj(b)
    mid = [line[i] for i in range(math.floor(min(sa, sb)) + 1, math.ceil(max(sa, sb)))]
    return [tuple(map(round, qa))] + (mid if sa <= sb else mid[::-1]) + [tuple(map(round, qb))]
def edge(line, m=60, end=False):  # where a road leaves the map, `m` metres inside the edge (from its first or last end)
    line = line[::-1] if end else line
    for a, b in zip(line, line[1:]):
        if on_map(a, m) != on_map(b, m):
            lo, hi = (a, b) if on_map(a, m) else (b, a)
            for _ in range(30):
                mid = ((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2)
                lo, hi = (mid, hi) if on_map(mid, m) else (lo, mid)
            return (round(lo[0]), round(lo[1]))
    raise ValueError("the road stays on the map")
def label_on(a, b, off=0):  # a label at the middle of a-b, along it, `off` metres to its left
    ux, uy = (b[0] - a[0]) / math.dist(a, b), (b[1] - a[1]) / math.dist(a, b)
    rot = math.degrees(math.atan2(-uy, ux)); rot = rot - 180 if rot > 90 else rot + 180 if rot < -90 else rot
    return dict(at=[round((a[0] + b[0]) / 2 - off * uy), round((a[1] + b[1]) / 2 + off * ux)], rot=round(rot))
def quad(x0, y0, x1, y1): return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]

W_TP, W_PL, N_GP, SE_BR = edge(TP), edge(PL), edge(GP), edge(BR, end=True)
E_TP = TP[-1]  # the turnpike runs on to Chancellorsville from here
N_CM = CM_ROAD[-1]

# ---- woods and fields ----
# The whole frame was second-growth forest; the eleven clearings are the note's boxes (table 1.4), ±150 m unless stated.
FIELDS = [
    quad(-2300, 1200, -1950, 1800),   # Saunders Field, ±100
    quad(-1900, 450, -1500, 850),     # Higgerson's
    quad(-1400, 150, -1050, 450),     # the Jones field, ±300
    quad(-500, 1100, 600, 2300),      # the Lacy (Ellwood) fields, ±200
    quad(600, 2200, 1200, 2600),      # Wilderness Tavern, ±200
    quad(-1250, -1350, -750, -850),   # Chewning's, ±200
    quad(300, -1350, 1100, -850),     # the Widow Tapp farm, north of the road ...
    quad(500, -1650, 1000, -1350),    # ... and the strip south of it
    quad(950, -450, 1400, -200),      # the open field north of the Tapp farm where Potter formed, ±200
    quad(-2350, -3250, -1900, -2950), # Parker's Store, ±200
    quad(-2900, 2800, -2550, 3050),   # Gordon's forming-up field, ±300
    quad(3000, -2000, 3600, -1500),   # Barlow's high ground, ±400
]

# ---- times: 5 to 7 May 1864, local mean time ----
UTC = dt.timezone.utc
T0 = dt.datetime(1864, 5, 5, tzinfo=UTC)
def D(day, hm): return f"1864-05-{day:02d} {hm}"
def sec(t): return (dt.datetime.strptime(t, "%Y-%m-%d %H:%M:%S" if t.count(":") == 2 else "%Y-%m-%d %H:%M").replace(tzinfo=UTC) - T0).total_seconds()
def fmt(s): s = round(s); return (T0 + dt.timedelta(seconds=s)).strftime("%Y-%m-%d %H:%M" + (":%S" if s % 60 else ""))
def plus(t, mins): return fmt(sec(t) + mins * 60)
def A(hm): return D(5, hm)
def B(hm): return D(6, hm)
def C(hm): return D(7, hm)
START, END = A("06:00"), C("22:00")

# ---- features ----
HILL_EWELL = L['hill_ewell']
EWELL_N = HILL_EWELL[:HILL_EWELL.index(min(HILL_EWELL, key=lambda p: math.dist(p, (-1399, 370)))) + 1]  # turnpike to (-1399, 370)
# Brock Road works: the road's west side from (2110, 650) through the junction to Barlow's ground, then refused across it
BROCK_WORKS = [(2110, 650), (2120, 455), (2060, 268), (2075, -109), (2030, -228), (2215, -575), (2330, -840), (2545, -1000), (2680, -1200), (2840, -1400), (3050, -1540), (3230, -1720), (3300, -1850), (3420, -1820)]
features = [
    dict(type="creek", name="Wilderness Run", pts=L['wilderness_run'], **label_on(L['wilderness_run'][3], L['wilderness_run'][5], 90)),
    dict(type="creek", pts=L['mill_branch']), dict(type="creek", pts=L['south_run']), dict(type="creek", pts=L['tapp_drain']),
    dict(type="creek", pts=L['flat_run']), dict(type="creek", pts=L['brock_run']),
    dict(type="trench", name="Unfinished railroad", pts=RR, **label_on(RR[4], RR[5], -110)),
    dict(type="road", name="Orange Turnpike", pts=TP, **label_on(TP[2], TP[4], 90)),
    dict(type="road", name="Germanna Plank Road", pts=GP, **label_on(GP[2], GP[3], 110)),
    dict(type="road", pts=GP_SE),
    dict(type="road", name="Orange Plank Road", pts=PL, **label_on(PL[10], PL[12], 110)),
    dict(type="road", name="Brock Road", pts=BR, **label_on(BR[13], BR[15], 120)),
    dict(type="road", pts=PS_ROAD), dict(type="road", pts=CM_ROAD),
    # where the roads go: short stretches carry the names, so no house square is drawn for them
    dict(type="road", name="to Todd's Tavern", pts=BR[-4:-2], **label_on(BR[-5], BR[-3], -110)),
    dict(type="road", name="to Orange Court House", pts=TP[1:3], **label_on(TP[1], TP[3], -110)),
    dict(type="road", name="to Orange Court House", pts=PL[1:3], **label_on(PL[1], PL[3], 110)),
    dict(type="road", name="to Parker's Store", pts=PS_ROAD[3:5], **label_on(PS_ROAD[3], PS_ROAD[5], 110)),
    dict(name="to Germanna Ford", at=[GP[1][0] + 520, GP[1][1] - 120]),
    dict(name="to Chancellorsville", at=[E_TP[0] + 50, E_TP[1] + 150]),
    # the works, as they were thrown up
    dict(type="works", pts=[(-2319, 1494), (-2620, 1980), (-3070, 2630)], **{"from": A("14:30")}),
    dict(type="works", pts=EWELL_N[:4], **{"from": A("09:00")}),
    dict(type="works", pts=EWELL_N[3:], **{"from": A("14:30")}),
    dict(type="works", pts=[(-1750, 1900), (-1650, 1350)], **{"from": A("07:30")}),
    dict(type="works", pts=[(-1650, 1350), (-1584, 1196), (-1559, 1024), (-1050, 1080), (-540, 1137)], **{"from": A("15:00")}),
    dict(type="works", pts=[(-1980, 1870), (-2180, 2040), (-2320, 2280), (-2490, 2580), (-2520, 2780)], **{"from": A("17:00")}),
    dict(type="works", pts=[(-910, 1990), (-600, 2540), (-230, 3030)], **{"from": B("21:00")}),
    dict(type="works", pts=BROCK_WORKS, **{"from": A("15:00")}),
    dict(type="works", pts=[(1400, -300), (1430, -700), (1480, -1000), (1500, -1250)], **{"from": B("18:00")}),
    dict(type="works", pts=HILL_EWELL[len(EWELL_N) - 1:], **{"from": C("06:00")}),
    # the fires
    dict(type="smoke", at=list(P['gully']), rate=0.8, spread=140, **{"from": A("14:00"), "until": A("20:00")}),
    dict(type="smoke", at=[1700, -500], rate=0.7, spread=260, **{"from": B("10:00"), "until": C("12:00")}),
    dict(type="smoke", at=[2080, -380], rate=1.6, spread=200, **{"from": B("15:45"), "until": B("18:00")}),
    # places
    dict(name="Saunders Field", at=[P['saunders'][0] + 60, P['saunders'][1] - 220]),
    dict(name="Higgerson farm", at=[P['higgerson'][0], P['higgerson'][1] + 60]),
    dict(name="Jones field (about here)", at=[P['jones_field'][0] + 120, P['jones_field'][1] - 150]),
    dict(name="Lacy house (Ellwood)", at=[LACY[0] + 60, LACY[1] + 60]),
    dict(name="Wilderness Tavern", at=[TAVERN[0] + 80, TAVERN[1] + 60]),
    dict(name="Grant's headquarters", at=[P['grant_hq'][0] - 260, P['grant_hq'][1] + 130]),
    dict(name="Chewning farm", at=[CHEWNING[0], CHEWNING[1] + 60]),
    dict(name="Widow Tapp's field", at=[TAPP[0] - 300, TAPP[1] + 230]),
    dict(name="Tapp house (about here)", at=[P['tapp_house'][0] + 40, P['tapp_house'][1] + 60]),
    dict(name="Poague's guns (about here)", at=[P['poague'][0] - 250, P['poague'][1] - 120]),
    dict(name="Parker's Store", at=[PARKER[0], PARKER[1] + 60]),
    dict(name="Gordon's field (about here)", at=[P['gordon_field'][0], P['gordon_field'][1] + 220]),
    dict(name="Barlow's high ground (about here)", at=[P['barlow_hill'][0] + 250, P['barlow_hill'][1] - 380]),
    dict(name="Longstreet wounded", at=[P['longstreet'][0] - 330, P['longstreet'][1] + 30]),
    dict(name="Wadsworth falls", at=[P['wadsworth'][0], P['wadsworth'][1] + 130]),
]
for f in features:
    if "at" in f: assert on_land(f["at"]) and on_map(f["at"], 50), (f.get("name"), f["at"], "a label off the map or off the land")
# Labels on the screen are 15 px Old Standard; with the whole 9 km sheet across a 1440 px window, about 45 m a letter.
def label_box(f): w = len(f["name"]) * 24; return (f["at"][0] - w, f["at"][1] - 45, f["at"][0] + w, f["at"][1] + 45)
FLAT = [f for f in features if f.get("name") and "at" in f and "rot" not in f and f.get("type") != "smoke"]
CLASH = [(a["name"], b["name"]) for i, a in enumerate(FLAT) for b in FLAT[i + 1:]
         if (lambda p, q: p[0] < q[2] and q[0] < p[2] and p[1] < q[3] and q[1] < p[3])(label_box(a), label_box(b))]
assert not CLASH, ("labels on labels", CLASH)

# ---- order of battle: (id, side, short, name, commander, type, strength, extra) ----
# Brigades, as the reports and the maps give them. Union strengths are the note's estimates from each corps's "present for
# duty equipped" of 30 April, spread by regiments (±20 per cent, the IX Corps ±25); no caption states one. Confederate
# strengths are Alfred Young's, as Wikipedia gives them. The gun units draw one gun for each battery or section; their
# men are estimates.
def G(n): return dict(guns=n)
OOB = [
    # Army of the Potomac, Meade, under Grant. II Corps, Hancock
    ("miles", "union", "Miles", "Miles's brigade of Barlow's division: 26th Michigan, 61st New York, 81st, 140th, 183rd Pennsylvania", "Col. Nelson A. Miles", "infantry", 1700, {}),
    ("smyth", "union", "Smyth", "The Irish Brigade, of Barlow's division: 28th Massachusetts, 63rd, 69th, 88th New York, 116th Pennsylvania", "Col. Thomas A. Smyth", "infantry", 1700, {}),
    ("frank", "union", "Frank", "Frank's brigade of Barlow's division: 39th, 52nd, 57th, 111th, 125th, 126th New York", "Col. Paul Frank", "infantry", 2050, {}),
    ("brooke", "union", "Brooke", "Brooke's brigade of Barlow's division: 2nd Delaware, 64th, 66th New York, 53rd, 145th, 148th Pennsylvania", "Col. John R. Brooke", "infantry", 2050, {}),
    ("webb", "union", "Webb", "Webb's brigade of Gibbon's division: 19th Maine, 15th, 19th, 20th Massachusetts, 7th Michigan, 42nd, 59th, 82nd New York", "Brig. Gen. Alexander S. Webb", "infantry", 2700, {}),
    ("owen", "union", "Owen", "Owen's brigade of Gibbon's division: 152nd New York, 69th, 71st, 72nd, 106th Pennsylvania", "Brig. Gen. Joshua T. Owen", "infantry", 1700, {}),
    ("carroll", "union", "Carroll", "Carroll's brigade of Gibbon's division: 14th Connecticut, 1st Delaware, 14th Indiana, 12th New Jersey, 10th New York Battalion, 108th New York, 4th, 8th Ohio, 7th West Virginia", "Col. Samuel S. Carroll (wounded, stayed)", "infantry", 3050, {}),
    ("ward", "union", "Ward", "Ward's brigade of Birney's division: 20th Indiana, 3rd Maine, 40th, 86th, 124th New York, 99th, 110th, 141st Pennsylvania, 2nd U.S. Sharpshooters", "Brig. Gen. J. H. Hobart Ward", "infantry", 3050, {}),
    ("hays", "union", "Hays", "Hays's brigade of Birney's division: 4th, 17th Maine, 3rd, 5th Michigan, 93rd New York, 57th, 63rd, 105th Pennsylvania, 1st U.S. Sharpshooters", "Brig. Gen. Alexander Hays (killed 5 May); Col. John S. Crocker", "infantry", 3050, {}),
    ("mcallister", "union", "McAllister", "McAllister's brigade of Mott's division: 1st, 16th Massachusetts, 5th, 6th, 7th, 8th, 11th New Jersey, 26th, 115th Pennsylvania", "Col. Robert McAllister", "infantry", 3050, {}),
    ("brewster", "union", "Brewster", "The Excelsior Brigade, of Mott's division: 11th Massachusetts, 70th to 74th, 120th New York, 84th Pennsylvania", "Col. William R. Brewster", "infantry", 2700, {}),
    ("tidball", "union", "Tidball", "The II Corps artillery on Barlow's high ground: all its batteries but one and a section", "Col. John C. Tidball", "artillery", 800, G(8)),
    # V Corps, Warren
    ("ayres", "union", "Ayres", "Ayres's brigade of Griffin's division: 140th, 146th New York, 91st, 155th Pennsylvania, and battalions of the 2nd, 11th, 12th, 14th, 17th U.S.", "Brig. Gen. Romeyn B. Ayres", "infantry", 3000, {}),
    ("sweitzer", "union", "Sweitzer", "Sweitzer's brigade of Griffin's division: 9th, 22nd, 32nd Massachusetts, 4th Michigan, 62nd Pennsylvania", "Col. Jacob B. Sweitzer", "infantry", 1800, {}),
    ("bartlett", "union", "Bartlett", "Bartlett's brigade of Griffin's division: 20th Maine, 18th Massachusetts, 1st, 16th Michigan, 44th New York, 83rd, 118th Pennsylvania", "Brig. Gen. Joseph J. Bartlett (wounded)", "infantry", 2500, {}),
    ("leonard", "union", "Leonard", "Leonard's brigade of Robinson's division, Lyle's from 6 May: 16th Maine, 13th, 39th Massachusetts, 104th New York", "Col. Samuel H. Leonard; Col. Peter Lyle", "infantry", 1400, {}),
    ("baxter", "union", "Baxter", "Baxter's brigade of Robinson's division, with Wadsworth from the evening of the 5th: 12th Massachusetts, 83rd, 97th New York, 11th, 88th, 90th Pennsylvania", "Brig. Gen. Henry Baxter (wounded 6 May); Col. Richard Coulter", "infantry", 2150, {}),
    ("denison", "union", "Denison", "The Maryland Brigade, of Robinson's division: 1st, 4th, 7th, 8th Maryland", "Col. Andrew W. Denison", "infantry", 1400, {}),
    ("mccandless", "union", "McCandless", "McCandless's brigade of Crawford's Pennsylvania Reserves: 1st, 2nd, 6th, 7th, 11th, 13th Reserves", "Col. William McCandless", "infantry", 2150, {}),
    ("fisher", "union", "Fisher", "Fisher's brigade of Crawford's Pennsylvania Reserves: 5th, 8th, 10th, 12th Reserves", "Col. Joseph W. Fisher", "infantry", 1400, {}),
    ("cutler", "union", "Cutler", "The Iron Brigade, of Wadsworth's division: 7th, 19th Indiana, 24th Michigan, 1st New York Sharpshooters Battalion, 2nd, 6th, 7th Wisconsin", "Brig. Gen. Lysander Cutler", "infantry", 3350, {}),
    ("rice", "union", "Rice", "Rice's brigade of Wadsworth's division: 76th, 84th (14th Brooklyn), 95th, 147th New York, 56th Pennsylvania", "Brig. Gen. James C. Rice; Col. J. William Hofmann on the 6th afternoon", "infantry", 2400, {}),
    ("stone", "union", "Stone", "Stone's Pennsylvania brigade of Wadsworth's division: 121st, 142nd, 143rd, 149th, 150th Pennsylvania", "Col. Roy Stone (disabled 6 May); Col. Edward S. Bragg", "infantry", 2400, {}),
    ("wainwright", "union", "Wainwright", "The V Corps artillery in the fields west of the Lacy house", "Col. Charles S. Wainwright", "artillery", 900, G(9)),
    ("winslow", "union", "Winslow", "Winslow's section of Battery D, 1st New York Light Artillery, which went into Saunders Field", "Lt. Winslow", "artillery", 30, G(2)),
    # VI Corps, Sedgwick
    ("brown", "union", "Brown", "The New Jersey Brigade, of Wright's division: 1st, 2nd, 3rd, 4th, 10th, 15th New Jersey", "Col. Henry W. Brown", "infantry", 2800, {}),
    ("upton", "union", "Upton", "Upton's brigade of Wright's division: 5th Maine, 121st New York, 95th, 96th Pennsylvania", "Col. Emory Upton", "infantry", 1900, {}),
    ("russell", "union", "Russell", "Russell's brigade of Wright's division: 6th Maine, 49th, 119th Pennsylvania, 5th Wisconsin", "Brig. Gen. David A. Russell", "infantry", 1900, {}),
    ("shaler", "union", "Shaler", "Shaler's brigade of Wright's division: 65th, 67th, 122nd New York, part of the 82nd Pennsylvania", "Brig. Gen. Alexander Shaler (captured 6 May); Col. Nelson Cross", "infantry", 1650, {}),
    ("wheaton", "union", "Wheaton", "Wheaton's brigade of Getty's division: 62nd New York, 93rd, 98th, 102nd, 139th Pennsylvania", "Brig. Gen. Frank Wheaton", "infantry", 2350, {}),
    ("lgrant", "union", "L. Grant", "The Vermont Brigade, of Getty's division: 2nd, 3rd, 4th, 5th, 6th Vermont", "Col. Lewis A. Grant", "infantry", 2350, {}),
    ("neill", "union", "Neill", "Neill's brigade of Getty's division, detached to Wright on the 5th: 7th Maine, 43rd, 49th, 77th New York, 61st Pennsylvania", "Brig. Gen. Thomas H. Neill", "infantry", 2350, {}),
    ("eustis", "union", "Eustis", "Eustis's brigade of Getty's division: 7th, 10th, 37th Massachusetts, 2nd Rhode Island", "Brig. Gen. Henry L. Eustis", "infantry", 1900, {}),
    ("morris", "union", "Morris", "Morris's brigade of Ricketts's division: 14th New Jersey, 106th, 151st New York, 87th Pennsylvania, 10th Vermont", "Brig. Gen. William H. Morris", "infantry", 2350, {}),
    ("seymour", "union", "Seymour", "Seymour's brigade of Ricketts's division: 6th Maryland, 110th, 122nd, 126th Ohio, part of the 67th, 138th Pennsylvania", "Brig. Gen. Truman Seymour (captured 6 May); Col. Benjamin F. Smith", "infantry", 2800, {}),
    ("plankguns", "union", "Plank Road guns", "The guns on the Plank Road: a section of Ricketts's battery with Getty on the 5th, Dow's battery on the 6th; drawn as one section", "Ricketts's section; then Dow's battery", "artillery", 60, G(2)),
    # IX Corps, Burnside, under Grant's own orders
    ("carruth", "union", "Carruth", "Carruth's brigade of Stevenson's division: 35th, 56th, 57th, 59th Massachusetts, 4th, 10th U.S.", "Col. Sumner Carruth (sun-struck 6 May); Col. Jacob P. Gould", "infantry", 2800, {}),
    ("leasure", "union", "Leasure", "Leasure's brigade of Stevenson's division: 3rd Maryland, 21st Massachusetts, 100th Pennsylvania", "Col. Daniel Leasure", "infantry", 1400, {}),
    ("bliss", "union", "Bliss", "Bliss's brigade of Potter's division: 36th, 58th Massachusetts, 51st New York, 45th, 48th Pennsylvania, 7th Rhode Island", "Col. Zenas R. Bliss (sun-struck 6 May); Col. John I. Curtin", "infantry", 2800, {}),
    ("sgriffin", "union", "S. Griffin", "Simon Griffin's brigade of Potter's division: 31st, 32nd Maine, 6th, 9th, 11th New Hampshire, 17th Vermont", "Col. Simon G. Griffin", "infantry", 2800, {}),
    ("hartranft", "union", "Hartranft", "Hartranft's brigade of Willcox's division: 2nd, 8th, 17th, 27th Michigan, 109th New York, 51st Pennsylvania", "Col. John F. Hartranft", "infantry", 2800, {}),
    ("christ", "union", "Christ", "Christ's brigade of Willcox's division: 1st Michigan Sharpshooters, 20th Michigan, 79th New York, 60th Ohio, 50th Pennsylvania", "Col. Benjamin C. Christ", "infantry", 2350, {}),
    ("kitching", "union", "Kitching", "Kitching's brigade of the Artillery Reserve, heavy artillery serving as infantry: 6th and 15th New York Heavy Artillery", "Col. J. Howard Kitching", "infantry", 2400, {}),
    ("ny5cav", "union", "5th New York Cavalry", "The 5th New York Cavalry of Wilson's division, fighting on foot with Spencer carbines", "Lt. Col. John Hammond", "cavalry", 500, {}),
    # Army of Northern Virginia, Lee. Second Corps, Ewell
    ("jones", "confederate", "Jones", "Jones's brigade of Johnson's division: 21st, 25th, 42nd, 44th, 48th, 50th Virginia", "Brig. Gen. John M. Jones (killed 5 May); Col. William A. Witcher", "infantry", 1850, {}),
    ("steuart", "confederate", "Steuart", "Steuart's brigade of Johnson's division: 1st, 3rd North Carolina, 10th, 23rd, 37th Virginia", "Brig. Gen. George H. Steuart", "infantry", 1610, {}),
    ("stonewall", "confederate", "Stonewall", "The Stonewall Brigade, of Johnson's division: 2nd, 4th, 5th, 27th, 33rd Virginia", "Brig. Gen. James A. Walker", "infantry", 1320, {}),
    ("stafford", "confederate", "Stafford", "Stafford's Louisiana brigade of Johnson's division: 1st, 2nd, 10th, 14th, 15th Louisiana", "Brig. Gen. Leroy A. Stafford (mortally wounded 5 May); Col. Zebulon York", "infantry", 705, {}),
    ("battle", "confederate", "C. A. Battle", "Battle's Alabama brigade of Rodes's division: 3rd, 5th, 6th, 12th, 61st Alabama", "Brig. Gen. Cullen A. Battle", "infantry", 1810, {}),
    ("doles", "confederate", "Doles", "Doles's Georgia brigade of Rodes's division: 4th, 12th, 44th Georgia", "Brig. Gen. George Doles", "infantry", 1365, {}),
    ("daniel", "confederate", "Daniel", "Daniel's North Carolina brigade of Rodes's division: 32nd, 43rd, 45th, 53rd North Carolina, 2nd North Carolina Battalion", "Brig. Gen. Junius Daniel", "infantry", 1500, {}),
    ("ramseur", "confederate", "Ramseur", "Ramseur's North Carolina brigade of Rodes's division, left on picket on the 5th: 2nd, 4th, 14th, 30th North Carolina", "Brig. Gen. Stephen D. Ramseur", "infantry", 1440, {}),
    ("johnston", "confederate", "Johnston", "Johnston's North Carolina brigade, up from Hanover Junction on the 6th: 5th, 12th, 20th, 23rd North Carolina", "Brig. Gen. Robert D. Johnston", "infantry", 1320, {}),
    ("gordon", "confederate", "Gordon", "Gordon's Georgia brigade of Early's division: 13th, 26th, 31st, 38th, 60th, 61st Georgia", "Brig. Gen. John B. Gordon", "infantry", 2270, {}),
    ("pegram", "confederate", "Pegram", "Pegram's Virginia brigade of Early's division: 13th, 31st, 49th, 52nd, 58th Virginia", "Brig. Gen. John Pegram (wounded 5 May); Col. John S. Hoffman", "infantry", 1520, {}),
    ("hays_la", "confederate", "Hays", "Hays's Louisiana brigade of Early's division: 5th, 6th, 7th, 8th, 9th Louisiana", "Brig. Gen. Harry T. Hays", "infantry", 900, {}),
    ("nelson", "confederate", "Nelson", "Second Corps guns: Nelson's battalion on the turnpike on the 5th, then by Higgerson's; Milledge's battery was posted in front of Jones and withdrawn", "Nelson's battalion", "artillery", 250, G(4)),
    ("carter", "confederate", "Carter", "The Second Corps guns Carter massed on the far left on the 6th", "Carter", "artillery", 300, G(5)),
    # Third Corps, A. P. Hill
    ("kirkland", "confederate", "Kirkland", "Kirkland's North Carolina brigade of Heth's division: 11th, 26th, 44th, 47th, 52nd North Carolina", "Brig. Gen. William W. Kirkland", "infantry", 2150, {}),
    ("cooke", "confederate", "Cooke", "Cooke's North Carolina brigade of Heth's division: 15th, 27th, 46th, 48th North Carolina", "Brig. Gen. John R. Cooke", "infantry", 1960, {}),
    ("davis", "confederate", "Davis", "Davis's brigade of Heth's division: 2nd, 11th, 26th, 42nd Mississippi, 55th North Carolina, 1st Confederate Battalion", "Col. John M. Stone", "infantry", 1690, {}),
    ("walker", "confederate", "Walker", "Walker's Virginia brigade with Archer's, of Heth's division: 40th, 47th, 55th Virginia, 22nd Virginia Battalion; 13th Alabama, 1st, 7th, 14th Tennessee", "Brig. Gen. Henry H. Walker", "infantry", 1650, {}),
    ("mcgowan", "confederate", "McGowan", "McGowan's South Carolina brigade of Wilcox's division: 1st, 12th, 13th, 14th South Carolina, 1st South Carolina Rifles", "Brig. Gen. Samuel McGowan", "infantry", 2230, {}),
    ("scales", "confederate", "Scales", "Scales's North Carolina brigade of Wilcox's division: 13th, 16th, 22nd, 34th, 38th North Carolina", "Brig. Gen. Alfred M. Scales", "infantry", 1735, {}),
    ("lane", "confederate", "Lane", "Lane's North Carolina brigade of Wilcox's division: 7th, 18th, 28th, 33rd, 37th North Carolina", "Brig. Gen. James H. Lane", "infantry", 2350, {}),
    ("thomas", "confederate", "Thomas", "Thomas's Georgia brigade of Wilcox's division: 14th, 35th, 45th, 49th Georgia", "Brig. Gen. Edward L. Thomas", "infantry", 1600, {}),
    ("mahone", "confederate", "Mahone", "Mahone's Virginia brigade of R. H. Anderson's division: 6th, 12th, 16th, 41st, 61st Virginia", "Brig. Gen. William Mahone", "infantry", 1805, {}),
    ("perrin", "confederate", "Perrin", "Perrin's Alabama brigade of R. H. Anderson's division: 8th, 9th, 10th, 11th, 14th Alabama", "Brig. Gen. Abner Perrin", "infantry", 1635, {}),
    ("harris", "confederate", "Harris", "Harris's Mississippi brigade of R. H. Anderson's division: 12th, 16th, 19th, 48th Mississippi", "Brig. Gen. Nathaniel H. Harris", "infantry", 1395, {}),
    ("arwright", "confederate", "A. R. Wright", "A. R. Wright's Georgia brigade of R. H. Anderson's division: 3rd, 22nd, 48th Georgia, 2nd Georgia Battalion", "Brig. Gen. Ambrose R. Wright", "infantry", 1685, {}),
    ("eperry", "confederate", "E. A. Perry", "E. A. Perry's Florida brigade of R. H. Anderson's division: 2nd, 5th, 8th Florida", "Brig. Gen. Edward A. Perry (wounded 6 May)", "infantry", 610, {}),
    ("poague", "confederate", "Poague", "Poague's battalion at the Widow Tapp farm, 12 guns", "Poague", "artillery", 300, G(12)),
    ("cutts", "confederate", "Cutts", "Third Corps guns at the Chewning farm on the 6th: Pegram's and Cutts's battalions", "Pegram's and Cutts's battalions", "artillery", 400, G(6)),
    # First Corps, Longstreet (wounded 6 May)
    ("henagan", "confederate", "Henagan", "Kershaw's old South Carolina brigade, of Kershaw's division: 2nd, 3rd, 7th, 8th, 15th South Carolina, 3rd South Carolina Battalion", "Col. John W. Henagan", "infantry", 1590, {}),
    ("humphreys", "confederate", "Humphreys", "Humphreys's Mississippi brigade of Kershaw's division: 13th, 17th, 18th, 21st Mississippi", "Brig. Gen. Benjamin G. Humphreys", "infantry", 940, {}),
    ("bryan", "confederate", "Bryan", "Bryan's Georgia brigade of Kershaw's division: 10th, 50th, 51st, 53rd Georgia", "Brig. Gen. Goode Bryan", "infantry", 1025, {}),
    ("wofford", "confederate", "Wofford", "Wofford's Georgia brigade of Kershaw's division: 16th, 18th, 24th Georgia, Cobb's and Phillips's Legions, 3rd Georgia Sharpshooters Battalion", "Brig. Gen. William T. Wofford", "infantry", 1615, {}),
    ("gregg", "confederate", "Gregg", "The Texas Brigade, of Field's division: 3rd Arkansas, 1st, 4th, 5th Texas", "Brig. Gen. John Gregg", "infantry", 850, {}),
    ("benning", "confederate", "Benning", "Benning's Georgia brigade of Field's division: 2nd, 15th, 17th, 20th Georgia", "Brig. Gen. Henry L. Benning (wounded 6 May); Col. Dudley M. DuBose", "infantry", 995, {}),
    ("law", "confederate", "W. F. Perry", "Law's Alabama brigade of Field's division, under Perry: 4th, 15th, 44th, 47th, 48th Alabama", "Col. William F. Perry", "infantry", 1255, {}),
    ("ganderson", "confederate", "G. T. Anderson", "G. T. Anderson's Georgia brigade of Field's division: 7th, 8th, 9th, 11th, 59th Georgia", "Brig. Gen. George T. Anderson", "infantry", 1390, {}),
    ("jenkins", "confederate", "Jenkins", "Jenkins's South Carolina brigade of Field's division: 1st, 5th, 6th South Carolina, 2nd South Carolina Rifles, Palmetto Sharpshooters", "Brig. Gen. Micah Jenkins (killed 6 May); Col. John Bratton", "infantry", 1590, {}),
]
BASE = {row[0]: row for row in OOB}
assert len(BASE) == len(OOB)
assert (sum(r[1] == "union" for r in OOB), sum(r[1] == "confederate" for r in OOB)) == (44, 38), "44 Union and 38 Confederate units"

# ---- movement ----
KEYS = {}
def K(t, p, **kw): return dict(t=t, x=round(p[0]), y=round(p[1]), **kw)
def heading(a, b): return round(math.degrees(math.atan2(b[0] - a[0], b[1] - a[1])) % 360)
def carried(id, f): return next((k[f] for k in reversed(KEYS.get(id, [])) if f in k), {"state": "line", "strength": BASE[id][6]}.get(f))
def keys(id, ks):  # every leg starts where the unit stands, unless it is coming out of hiding
    have = KEYS.setdefault(id, [])
    if have and ks:
        a, b = have[-1], ks[0]
        assert carried(id, "state") == "hidden" or (a["x"], a["y"]) == (b["x"], b["y"]), (id, a["t"], b["t"], "a leg must start where the unit stands")
        assert sec(b["t"]) >= sec(a["t"]), (id, a["t"], b["t"], "keys out of order")
        if a["t"] == b["t"]: a.update({k: v for k, v in b.items() if k != "t"}); ks = ks[1:]
        elif "h" in b and b["h"] != carried(id, "h") and sec(b["t"]) - sec(a["t"]) > 120 and (a["x"], a["y"]) == (b["x"], b["y"]):
            have.append(K(fmt(sec(b["t"]) - 60), (a["x"], a["y"])))  # wheel in the last minute, so a long halt stays quiet
    have += ks
def last(id): k = KEYS[id][-1]; return (k["x"], k["y"])
def appear(id, t, p, h, state="column", **kw): keys(id, [K(t, p, h=h, state=state, **kw)])
def path_from(id, pts):
    out = [last(id)] + [tuple(p) for p in pts]
    return [p for i, p in enumerate(out) if i == 0 or math.dist(p, out[i - 1]) > 5]
def stand(id, t, **kw): keys(id, [K(t, last(id), **kw)])
def hide(id, t): stand(id, t, state="hidden")

# ---- the opening places, 06:00 on 5 May (note 3.2); a unit off the map waits hidden where it will come on ----
OPEN = {
    'ayres': ((-1710, 1830), 270, "line"), 'bartlett': ((-1680, 1570), 270, "line"), 'sweitzer': ((-1530, 1420), 270, "line"),
    'mccandless': ((-1000, 510), 210, "column"), 'fisher': ((-800, 680), 230, "column"),
    'cutler': ((-290, 1190), 230, "column"), 'rice': ((-150, 1350), 210, "column"), 'stone': ((20, 1520), 200, "column"),
    'leonard': ((-850, 2080), 270, "line"), 'baxter': ((-800, 1720), 270, "line"), 'denison': ((-610, 1570), 270, "line"),
    'wainwright': ((-140, 1770), 270, "line"), 'winslow': ((-330, 1880), 270, "line"),
    'ny5cav': (PARKER, 260, "column"), 'jones': (W_TP, 80, "column"),
}
for id, *_ in OOB:
    if id in OPEN: p, h, s = OPEN[id]; appear(id, START, p, h, s)
    else: appear(id, START, W_TP if BASE[id][1] == "confederate" else N_GP, 0, "hidden")

# @@MOVEMENTS@@

for id in KEYS:
    if sec(KEYS[id][-1]["t"]) < sec(END): keys(id, [K(END, last(id))])

# ---- assemble and check ----
units = []
TOP = {"infantry": 6, "artillery": 6, "cavalry": 15}  # km/h, the fastest any leg may go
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
    state = None
    for k in ks:
        state = k.get("state", state)
        assert state == "hidden" or on_land((k["x"], k["y"])), (id, k["t"], (k["x"], k["y"]), "off the map or off the land")
    units.append(dict(id=id, side=side, name=name, short=short, commander=commander, type=type, strength=strength, keys=ks, **extra))

# @@CHAPTERS@@
events = []

battle = dict(
    id="wilderness", name="The Wilderness", date="1864-05-05", dateText="5 to 7 May 1864", place="The Wilderness, Orange and Spotsylvania Counties, Virginia",
    origin=dict(lat=LAT0, lon=LON0), extent=2 * EDGE, start=START, end=END, sunrise="04:58", sunset="18:56", speed=60, lapse=7200, menPerDot=20,
    terrainExaggeration=2, contourInterval=5, smoke=1.2, trees=dict(density=0.0004), fields=FIELDS, wind=dict(x=0.6, y=0.1), view=dict(x=-100, y=0, width=8600),
    # Bachelder's convention, Union blue and Confederate red
    sides=dict(union=dict(name="Union (Grant, Meade)", color="#2c4f96", light="#6f8fca", dark="#16294f"),
               confederate=dict(name="Confederate (Lee)", color="#b23a2e", light="#d77a6c", dark="#5c1a14")),
    features=features, units=units, events=events,
)
json.dump(battle, open(HERE + "battle.json", "w"), indent=1)
print(len(units), "units,", len(events), "events,", len(features), "features,", len(FIELDS), "fields,",
      sum(u["strength"] for u in units if u["side"] == "union"), "Union,", sum(u["strength"] for u in units if u["side"] == "confederate"), "Confederate")
