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
    dict(name="to Chancellorsville", at=[2450, 1600], rot=-22),  # clear of the scale of feet in the corner
    # the works, as they were thrown up
    dict(type="works", pts=[(-2319, 1494), (-2620, 1980), (-3070, 2630)], **{"from": A("14:30")}),
    dict(type="works", pts=EWELL_N[:4], **{"from": A("09:00")}),
    dict(type="works", pts=EWELL_N[3:], **{"from": A("14:30")}),
    dict(type="works", pts=[(-1750, 1900), (-1650, 1350)], **{"from": A("07:30")}),
    dict(type="works", pts=[(-1650, 1350), (-1584, 1196), (-1559, 1024), (-1050, 1080), (-540, 1137)], **{"from": A("15:00")}),
    dict(type="works", pts=[(-540, 1137), (533, 289)], **{"from": C("06:00")}),  # Burnside's, on the Federal Line Trail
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
    dict(name="Widow Tapp's field", at=[TAPP[0] - 250, TAPP[1] + 180]),
    dict(name="Tapp house (about here)", at=[P['tapp_house'][0] + 40, P['tapp_house'][1] + 60]),
    dict(name="Poague's guns (about here)", at=[P['poague'][0] - 300, P['poague'][1] - 170]),
    dict(name="Parker's Store", at=[PARKER[0], PARKER[1] + 60]),
    dict(name="Gordon's field (about here)", at=[P['gordon_field'][0], P['gordon_field'][1] + 220]),
    dict(name="Barlow's high ground (about here)", at=[P['barlow_hill'][0] + 250, P['barlow_hill'][1] - 380]),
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
    ("winslow", "union", "Winslow", "Winslow's section of Battery D, 1st New York, which went into Saunders Field", "Capt. George B. Winslow", "artillery", 30, G(2)),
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

def mv(id, t0, t1, *pts, h=None, state="line", moving="column", loss=0, **kw):  # from where it stands at t0 to the last point at t1, times spread by distance
    if loss: kw["strength"] = carried(id, "strength") - loss
    pts = path_from(id, pts)
    if len(pts) < 2: return stand(id, t1, state=state, **({"h": h} if h is not None else {}), **kw)
    d = [0]
    for a, b in zip(pts, pts[1:]): d.append(d[-1] + math.dist(a, b))
    ks = [K(t0, pts[0], h=heading(pts[0], pts[1]), state=moving)]
    for i in range(1, len(pts) - 1): ks.append(K(fmt(sec(t0) + (sec(t1) - sec(t0)) * d[i] / d[-1]), pts[i], h=heading(pts[i], pts[i + 1])))
    ks.append(K(t1, pts[-1], h=heading(pts[-2], pts[-1]) if h is None else h, state=state, **kw))
    keys(id, ks)
PACE = 3.6  # km/h, a column of foot on a narrow wooded road in the heat
def walk(id, t0, *pts, h=None, state="line", kmh=PACE, **kw):  # at a marching pace from t0; returns the arrival time
    pts = path_from(id, pts); t = sec(t0)
    ks = [K(t0, pts[0], h=heading(pts[0], pts[1]), state="column")]
    for i in range(1, len(pts)):
        t += math.dist(pts[i - 1], pts[i]) / (kmh / 3.6)
        ks.append(K(fmt(t), pts[i], h=heading(pts[i], pts[i + 1]) if i + 1 < len(pts) else (h if h is not None else heading(pts[i - 1], pts[i]))))
    ks[-1].update(state=state, **kw); keys(id, ks); return ks[-1]["t"]
def enter(id, t, p, *pts, h=None, state="line", kmh=PACE, **kw):  # comes on at p, hidden till then, and marches on
    appear(id, t, p, heading(p, pts[0]) if pts else 0)
    return walk(id, plus(t, 1), *pts, h=h, state=state, kmh=kmh, **kw) if pts else t
def fight(id, t0, t1, loss=0, h=None, after="line", state="firing"):  # firing from t0, or its arrival if later, to t1 where it stands, losing `loss` men
    t0 = max(t0, KEYS[id][-1]["t"], key=sec)
    stand(id, t0, state=state, **({"h": h} if h is not None else {})); stand(id, t1, state=after, strength=carried(id, "strength") - loss)
def charge(id, t0, t1, *pts, h=None, loss=0, state="firing"): mv(id, t0, t1, *pts, h=h, state=state, moving="charge", loss=loss)
def back(id, t0, t1, *pts, h=None, loss=0, state="line"): mv(id, t0, t1, *pts, h=h, state=state, moving="retreat", loss=loss)
def rout(id, t0, t1, *pts, h=None, loss=0, state="line"): mv(id, t0, t1, *pts, h=h, state=state, moving="rout", loss=loss)
def road(line, a, b): return along(line, a, b)[1:]
# The roads as marching routes
GP_IN = road(GP, N_GP, TAVERN)                                   # the Germanna Plank Road from the north edge to the tavern
TAVERN_TO_JUNCTION = [GP[-1], BROCK_N] + road(BR, BROCK_N, JUNCTION)  # "out on the plank road for a mile and then took the Brock road"
BROCK_UP = road(BR, SE_BR, JUNCTION)                              # up the Brock Road from the south-east edge
PIKE_IN = road(TP, W_TP, (-2700, 1380))                            # the turnpike from the west edge to the head of Saunders Field
PLANK_IN = road(PL, W_PL, PARKER)                                  # the Plank Road from the west edge to Parker's Store
def plank(a, b): return road(PL, a, b)
def pike(a, b): return road(TP, a, b)
def brock(a, b): return road(BR, a, b)
CM_IN = CM_ROAD[::-1]                                              # the Culpeper Mine Road, south from the north edge

# ======== 5 May ========
# Griffin across the turnpike, facing west, his pickets at Saunders Field; his breastworks begun about half past seven
for id in ("ayres", "bartlett", "sweitzer"): stand(id, A("07:30"))
# Crawford sets out at six toward Parker's Store and is on the Chewning knoll by about eight; Wadsworth follows
mv("mccandless", START, A("07:50"), (-1210, 280), (-1150, -300), (-950, -1000), h=240)
mv("fisher", START, A("08:05"), (-1000, 510), (-1210, 280), (-1150, -300), (-1100, -1130), h=230)
mv("cutler", START, A("07:00"), (-660, 790), h=230); mv("rice", START, A("07:10"), (-290, 1190), (-500, 950), h=220); mv("stone", START, A("07:10"), (90, 1620), (-200, 1300), h=220)
# Johnson's division leads Ewell's corps down the turnpike, Jones's brigade in front, and deploys skirmishers at six
walk("jones", START, *PIKE_IN, (-2300, 1250), h=80, kmh=2.4)
enter("steuart", A("06:15"), W_TP, *PIKE_IN, (-2290, 1580), h=90, kmh=2.4)
enter("stafford", A("06:30"), W_TP, *PIKE_IN, (-2260, 1770), h=90, kmh=2.4)
enter("stonewall", A("06:45"), W_TP, *PIKE_IN[:-1], (-2560, 2010), h=80, kmh=2.4)  # "down a left-hand road", the Culpeper Mine Road
# Milledge's battery is posted on the right of the road in front of Jones, then withdrawn
enter("nelson", A("07:30"), W_TP, *PIKE_IN, (-2200, 1400), h=80, state="line")
mv("nelson", A("10:00"), A("10:20"), (-2700, 1380), h=80)
# Rodes, then Early, come up behind; their places at noon are the ABT turnpike map's
enter("battle", A("09:00"), W_TP, *PIKE_IN, (-2620, 1450), h=80)
enter("doles", A("09:10"), W_TP, *PIKE_IN, (-2200, 1200), (-1880, 1220), h=80)
enter("daniel", A("09:20"), W_TP, *PIKE_IN, (-2300, 1100), (-2070, 1040), h=80)
enter("gordon", A("10:00"), W_TP, *PIKE_IN[:-1], (-2630, 1010), h=80)
enter("hays_la", A("10:10"), W_TP, *PIKE_IN[:-2], (-3070, 1460), h=80)
enter("pegram", A("10:20"), W_TP, *PIKE_IN[:-3], (-3300, 1200), h=80)
# Hill on the Plank Road: the 5th New York Cavalry rides west from Parker's Store, meets the head of Heth's division and
# falls back fighting on foot, to the intersection about noon; Kirkland's brigade leads
mv("ny5cav", START, A("06:40"), *road(PL, PARKER, (-3300, -3495)), h=250, state="skirmish")
def cav_back(t, p): mv("ny5cav", KEYS["ny5cav"][-1]["t"], t, *plank(last("ny5cav"), p), h=250, state="skirmish", moving="skirmish")
cav_back(A("08:20"), (-2400, -3170)); cav_back(A("09:30"), (-875, -2716)); cav_back(A("10:30"), (306, -1922)); cav_back(A("11:05"), (1207, -987)); cav_back(A("11:25"), (1880, -360))
stand("ny5cav", A("11:30"), state="line"); walk("ny5cav", A("12:10"), *plank(last("ny5cav"), (2579, -17)), kmh=8); hide("ny5cav", A("12:30"))
HETH = [("kirkland", 0), ("cooke", 12), ("davis", 24), ("walker", 36)]
for id, lag in HETH:
    t0 = plus(A("07:00"), lag)
    appear(id, t0, W_PL, 90)
    mv(id, plus(t0, 1), plus(A("08:30"), lag), *road(PL, W_PL, (-2400, -3170))[1:], h=80, state="column")
    mv(id, plus(A("08:30"), lag), plus(A("09:40"), lag), *plank(last(id), (-875, -2716)), h=60, state="column")
    mv(id, plus(A("09:40"), lag), plus(A("10:45"), lag), *plank(last(id), (306, -1922)), h=40, state="column")
    mv(id, plus(A("10:45"), lag), plus(A("11:22"), lag), *plank(last(id), (1207, -987)), h=45, state="column")
# Getty: at Wilderness Tavern from about eight, massed; at half past ten Neill goes to Wright
for id, t, spot in (("wheaton", "08:00", (760, 2290)), ("lgrant", "08:08", (980, 2470)), ("eustis", "08:16", (1110, 2300)), ("neill", "08:24", (790, 2510)), ("plankguns", "08:30", (900, 2320))):
    enter(id, A(t), N_GP, *GP_IN, spot, h=180)
walk("neill", A("10:40"), *pike(TAVERN, (-839, 1916)), h=270)
# Meade sends Getty to the crossroads. Getty and his staff stand on it under fire until Wheaton comes up at the
# double-quick and fires a volley; the dead are 30 yards from the crossroads. Then Eustis north of the Plank Road,
# Wheaton astride it and the Vermont Brigade south of it, along the Brock Road
walk("wheaton", A("10:50"), TAVERN, *TAVERN_TO_JUNCTION, kmh=5.0, h=250)
walk("plankguns", A("10:50"), TAVERN, *TAVERN_TO_JUNCTION, (2070, -200), kmh=4.4, h=250)
walk("lgrant", A("10:48"), TAVERN, *TAVERN_TO_JUNCTION, kmh=4.4, h=240)
walk("eustis", A("10:52"), TAVERN, *TAVERN_TO_JUNCTION, kmh=4.4, h=250)
mv("kirkland", A("11:25"), A("11:36"), (1605, -556), (1850, -380), h=50, state="firing", moving="skirmish")
fight("wheaton", A("11:37"), A("11:45"), loss=40, h=250)
mv("wheaton", A("11:46"), A("12:00"), (2000, -250), h=245)
back("kirkland", A("11:40"), A("12:00"), (1600, -560), loss=60)
mv("lgrant", A("11:50"), A("12:10"), (1984, -439), h=230)
mv("eustis", A("11:55"), A("12:15"), (2090, -120), (2075, 40), h=250)
# Heth forms 300 paces in front of the Brock Road: Davis north, Cooke astride the road, Walker south, Kirkland behind
for id, spot, h in (("davis", (1500, -240), 60), ("cooke", (1750, -500), 60), ("walker", (1990, -750), 40)): mv(id, KEYS[id][-1]["t"], A("12:45"), *plank(last(id), (1605, -556))[:-1], spot, h=h)
mv("kirkland", A("12:15"), A("12:40"), (1500, -700), h=60)
# Poague's guns reach the opening to the left of the road about midday: the Tapp farm
enter("poague", A("10:10"), W_PL, *road(PL, W_PL, (874, -1325))[1:], P['poague'], h=60)
# Wilcox follows near Parker's Store at noon and is sent north toward the Chewning farm, to reach for Ewell
WILCOX = [("mcgowan", "11:00", (-350, -700)), ("scales", "11:12", (-600, -620)), ("lane", "11:24", (-850, -760)), ("thomas", "11:36", (-120, -560))]
for id, t, spot in WILCOX:
    enter(id, A(t), W_PL, *road(PL, W_PL, (498, -1673))[1:], (300, -1100), spot, h=30)
# Third Corps guns wait at Parker's Store
enter("cutts", A("12:00"), W_PL, *PLANK_IN[1:], (-1950, -3000), h=60)

# The V Corps gets into position, nine to one; Wadsworth on Griffin's left with McCandless; Denison behind Cutler
mv("cutler", A("09:30"), A("11:30"), (-1110, 1360), h=270); mv("stone", A("09:40"), A("11:40"), (-830, 1070), h=265); mv("rice", A("09:50"), A("11:50"), (-740, 690), h=265)
mv("denison", A("10:30"), A("11:50"), (-960, 1460), h=270)
walk("mccandless", A("11:15"), (-1150, -300), (-1220, 330), h=270, kmh=2.4)
walk("fisher", A("12:00"), (-1150, -300), (-1210, 280), (-1000, 510), (-660, 790), (-150, 1100), h=270, kmh=3)
# Saunders Field, 1 PM. Ayres goes in north of the turnpike with Winslow's two guns and drives Steuart; Stafford strikes
# his right and throws him back. South of the road Bartlett, Sweitzer behind him, breaks Jones's brigade; Jones is killed
walk("winslow", A("12:40"), *pike((-330, 1880), (-2040, 1590)), h=270, state="firing", kmh=4.5)
charge("ayres", A("13:00"), A("13:06"), (-2150, 1700), h=260)
charge("bartlett", A("13:00"), A("13:06"), (-2050, 1450), h=260)
charge("sweitzer", A("13:05"), A("13:25"), (-2000, 1420), h=260)
back("steuart", A("13:05"), A("13:12"), (-2500, 1650), loss=150)
charge("bartlett", A("13:07"), A("13:25"), (-2500, 1300), h=255, loss=150)
rout("jones", A("13:07"), A("13:45"), (-2850, 1150), loss=450, h=80)
charge("ayres", A("13:06"), A("13:09"), (-2290, 1660), h=260, loss=200)
charge("stafford", A("13:08"), A("13:12"), (-2180, 1790), h=150, loss=80)
back("ayres", A("13:10"), A("14:05"), (-1760, 1810), h=270, loss=450)
back("bartlett", A("13:50"), A("14:15"), (-1720, 1580), h=270, loss=350)
back("sweitzer", A("13:55"), A("14:15"), (-1500, 1440), h=270, loss=120)
mv("stafford", A("13:50"), A("14:10"), (-2260, 1770), h=90)
# Higgerson's field. Wadsworth goes forward at one: Cutler breaks into Jones's and Doles's line south of the field; Stone
# sticks in the marsh of Mill Branch; Rice drifts right across Daniel's front. Gordon forms at right angles to the road,
# breaks the line in his front and turns on its flanks; Stone gives way, Cutler fights his way back, Daniel turns Rice,
# and McCandless, cut off near the Jones field, loses the 7th Pennsylvania Reserves
charge("cutler", A("13:00"), A("13:20"), (-1750, 1250), h=260, state="firing")
back("doles", A("13:25"), A("13:40"), (-2150, 1180), loss=180)
charge("cutler", A("13:21"), A("13:30"), (-2000, 1150), h=260, loss=150)
mv("stone", A("13:00"), A("13:19"), (-1150, 930), h=265, state="firing")
mv("rice", A("13:00"), A("13:35"), (-1500, 780), h=290, state="firing")
fight("mccandless", A("13:00"), A("13:35"), loss=60, h=250)
walk("gordon", A("13:10"), (-2300, 900), (-2040, 770), h=60, kmh=4)
charge("gordon", A("13:25"), A("13:45"), (-1620, 480), h=60, loss=120)
rout("stone", A("13:27"), A("14:40"), (-1000, 1000), (-250, 950), loss=420)
charge("daniel", A("13:50"), A("14:10"), (-1700, 980), h=90, loss=150)
rout("rice", A("14:05"), A("14:55"), (-1100, 850), (-450, 900), loss=480)
back("cutler", A("13:31"), A("14:50"), (-1500, 1250), (-400, 1170), loss=650)
rout("mccandless", A("13:36"), A("15:05"), (-1000, 650), (-250, 1060), loss=380)
mv("doles", A("14:15"), A("14:40"), (-1840, 1230), h=90)
mv("daniel", A("14:20"), A("14:45"), (-1640, 930), h=90)
mv("gordon", A("14:30"), A("15:00"), (-1900, 650), h=60)
# The Union attackers fall back about two; both sides go back to their breastworks, and the field burns. Winslow's two
# guns are left between the lines; Steuart and Battle take them in a counter-attack and bring them off after dark
stand("winslow", A("13:50"), state="surrender", strength=20)
charge("battle", A("14:00"), A("14:20"), (-2200, 1470), h=80, loss=100)
mv("battle", A("14:40"), A("15:00"), (-2130, 1400), h=80)
mv("steuart", A("14:00"), A("14:25"), (-2300, 1620), h=80)
mv("jones", A("14:30"), A("15:00"), (-2320, 1230), h=80)
# Ewell's line, right to left: Daniel, Doles, Battle; Steuart, Walker's Stonewall Brigade, Stafford; then Early's
mv("stonewall", A("15:00"), A("15:30"), (-2440, 1820), h=70)
mv("stafford", A("15:10"), A("15:45"), (-2620, 2110), h=70)
walk("hays_la", A("15:30"), (-2900, 1900), (-2740, 2330), h=80)
walk("pegram", A("15:40"), (-3100, 1800), (-2950, 2520), h=90)
# the V Corps goes back to the Lacy fields; Fisher is there before it
mv("fisher", A("15:00"), A("15:20"), (-150, 1150), h=250)
mv("denison", A("15:00"), A("15:30"), (-880, 1700), h=270)

# The crossroads. Hancock rides up and his divisions come up the Brock Road from the south-east edge: Birney's head is at
# the junction about two, then Mott, then Barlow and the guns to the high ground on the left, then Gibbon's brigades
for id, t, spot, h in (("ward", "13:00", (2230, -560), 240), ("hays", "13:10", (2320, -480), 240),
                       ("mcallister", "13:30", (2380, -870), 230), ("brewster", "13:40", (2480, -800), 230),
                       ("carroll", "14:30", (2200, -40), 250), ("owen", "14:40", (2260, -260), 245)):
    enter(id, A(t), SE_BR, *brock(SE_BR, spot), spot, h=h)
for id, t, spot, h in (("frank", "14:15", (3100, -1580), 240), ("miles", "14:20", (3260, -1720), 220), ("tidball", "14:25", (3200, -1780), 240),
                       ("smyth", "14:30", (3380, -1850), 230), ("brooke", "14:35", (3150, -1830), 230)):
    enter(id, A(t), SE_BR, *brock(SE_BR, P['barlow_hill'])[:-1], spot, h=h)
enter("webb", A("16:02"), SE_BR, *brock(SE_BR, (2200, -500)), h=240)
# Getty attacks at a quarter past four and meets Heth's line about 300 paces in front of the Brock Road; a section of
# Ricketts's battery goes down the road with the line
charge("eustis", A("16:15"), A("16:21"), (1720, -110), h=235)
charge("wheaton", A("16:15"), A("16:21"), (1880, -370), h=240)
charge("lgrant", A("16:15"), A("16:21"), (2000, -610), h=210)
mv("plankguns", A("16:20"), A("16:35"), *plank((2070, -200), (1900, -380)), h=240, state="firing")
for id in ("davis", "cooke", "walker", "kirkland"): stand(id, A("16:20"), state="firing")
# Carroll goes in on the right of the road at half past four, Owen a few minutes later astride it; Birney sends Hays to
# Getty's right and Ward behind the Vermont Brigade, and Mott's two brigades go in on the left
charge("carroll", A("16:30"), A("16:50"), (1780, 40), h=240)
charge("owen", A("16:36"), A("16:55"), (1950, -300), h=240)
walk("hays", A("16:30"), (2200, -100), (1700, 120), h=235, state="line")
mv("ward", A("16:35"), A("16:55"), (2100, -720), h=220)
charge("mcallister", A("16:40"), A("17:00"), (2150, -980), h=235)
charge("brewster", A("16:45"), A("17:05"), (2250, -1030), h=235)
# Hays's brigade attacks on Getty's right at five; Hays is killed rallying the 63rd Pennsylvania
charge("hays", A("17:00"), A("17:12"), (1560, 30), h=235, loss=450)
# Walker's brigade breaks Mott's line from its left: first the Excelsior Brigade, then McAllister, back to the works
charge("walker", A("17:00"), A("17:12"), (2120, -900), h=60, loss=120)
rout("brewster", A("17:12"), A("17:30"), (2520, -800), loss=200)
rout("mcallister", A("17:15"), A("17:35"), (2400, -880), loss=220)
mv("walker", A("17:30"), A("17:45"), (1990, -750), h=40)
# Wilcox is called back from the Chewning farm; part of his division passes through Heth. Which brigade went where is
# not in the record read: McGowan on the road, Scales south of it, Thomas north, Lane last on the far right
for id, t, spot, h in (("mcgowan", "16:40", (1650, -470), 60), ("scales", "16:45", (1720, -800), 50), ("thomas", "16:50", (1400, -150), 30), ("lane", "17:00", (1950, -1050), 40)):
    walk(id, A(t), (300, -1000), (874, -1325), (1207, -987), (1381, -796), spot, h=h, kmh=4.2)
# About half past five the enemy charges and forces the line back 50 yards, and plants a colour at one of Ricketts's
# guns; Grant's and Wheaton's men, or the 14th Indiana and 8th Ohio, take it back
charge("cooke", A("17:22"), A("17:28"), (1820, -440), h=60, loss=180)
back("wheaton", A("17:24"), A("17:30"), (1920, -340), h=240, loss=350)
fight("plankguns", A("17:35"), A("17:50"), loss=10)
back("cooke", A("17:29"), A("17:40"), (1750, -500), h=60, loss=60)
fight("mcgowan", A("17:30"), A("19:45"), loss=300, h=60)
fight("scales", A("17:40"), A("19:45"), loss=250, h=50)
fight("lane", A("18:10"), A("18:30"), loss=150, h=40)
fight("davis", A("16:30"), A("19:30"), loss=350, h=60)
fight("walker", A("17:50"), A("19:30"), loss=200, h=40)
fight("kirkland", A("16:30"), A("18:30"), loss=150, h=60)
fight("cooke", A("17:58"), A("19:30"), loss=200, h=60)
fight("carroll", A("16:50"), A("19:45"), loss=500, h=240)
fight("owen", A("16:55"), A("19:30"), loss=300, h=240)
fight("hays", A("17:12"), A("18:30"), loss=300, h=235)
fight("ward", A("17:00"), A("19:30"), loss=250, h=220)
fight("eustis", A("16:30"), A("18:00"), loss=380, h=235)
fight("lgrant", A("16:30"), A("18:00"), loss=650, h=210)
fight("wheaton", A("17:40"), A("18:00"), loss=60, h=240)
# By six Getty's division is fought out and pulls back; the II Corps holds the whole front. Webb came up about five and
# relieves part of Mott
back("wheaton", A("18:00"), A("18:20"), (2060, -150), h=245)
back("eustis", A("18:00"), A("18:25"), (2080, 60), h=250)
back("lgrant", A("18:05"), A("18:25"), (2030, -380), h=230)
mv("plankguns", A("18:05"), A("18:20"), (2070, -200), h=240)
charge("webb", A("17:15"), A("17:35"), (2160, -820), h=240, state="firing")
fight("webb", A("17:35"), A("19:45"), loss=250, h=240)
# The Irish Brigade and Brooke's attack the enemy's right vigorously and drive his line for some distance
for id, t, spot in (("smyth", "17:40", (2400, -900)), ("brooke", "17:45", (2480, -1040))): walk(id, A(t), *brock(last(id), (2564, -993)), spot, h=250, kmh=4.2)
charge("smyth", A("18:30"), A("18:50"), (2050, -1000), h=260); charge("brooke", A("18:30"), A("18:50"), (2150, -1150), h=260)
back("lane", A("18:30"), A("18:55"), (1750, -1080), h=60)
fight("smyth", A("18:50"), A("20:00"), loss=250, h=260); fight("brooke", A("18:50"), A("20:00"), loss=200, h=260)
fight("lane", A("18:55"), A("19:45"), loss=150, h=60)
mv("frank", A("18:30"), A("19:00"), (2600, -1000), h=240)
# Wadsworth, with Baxter's brigade, goes through the woods for Hill's left. It is late. He drives Thomas back and halts
# in the dark within half a mile of the Plank Road, facing south-west
mv("cutler", A("17:30"), A("19:00"), (400, 700), (1250, 100), h=225, state="skirmish")
mv("rice", A("17:35"), A("19:05"), (300, 500), (1450, -50), h=225, state="skirmish")
mv("stone", A("17:40"), A("19:10"), (300, 800), (1150, 280), h=225)
mv("baxter", A("17:00"), A("19:15"), (-200, 1450), (500, 800), (1360, 210), h=225)
back("thomas", A("19:00"), A("19:40"), (1150, -350), h=40, loss=200)
for id in ("cutler", "rice"): stand(id, A("19:30"), state="line")
# North of the turnpike: Wright's brigades come down the Culpeper Mine Road about three, Seymour's with them
for id, t, spot, h in (("upton", "14:00", (-1980, 1870), 270), ("russell", "14:08", (-2180, 2040), 270), ("brown", "14:16", (-2270, 2390), 260), ("seymour", "14:24", (-2560, 2660), 250)):
    enter(id, A(t), N_CM, *CM_IN[1:-1], spot, h=h)
mv("neill", A("14:20"), A("15:20"), (-1700, 2050), (-2450, 2450), h=260)
enter("morris", A("12:00"), N_GP, *GP_IN, *pike(TAVERN, (134, 2238)), (60, 2050), h=270)
# Stafford's and the Stonewall Brigade's counter-attack late in the afternoon; Stafford is mortally wounded
charge("stafford", A("16:30"), A("16:45"), (-2380, 2110), h=100, loss=80); charge("stonewall", A("16:30"), A("16:45"), (-2250, 1880), h=80, loss=90)
fight("russell", A("16:40"), A("17:10"), loss=120, h=270); fight("upton", A("16:40"), A("17:10"), loss=150, h=270)
back("stafford", A("16:50"), A("17:10"), (-2620, 2110), h=70); back("stonewall", A("16:50"), A("17:10"), (-2440, 1820), h=70)
# About five Seymour drives in the skirmishers; about six he attacks to take the enemy in flank, but the enemy lies
# behind log works and reaches beyond him. The fighting closes at dusk with a fierce attack on Pegram's brigade
mv("seymour", A("17:00"), A("17:20"), (-2650, 2620), h=245, state="skirmish")
charge("seymour", A("18:00"), A("18:14"), (-2780, 2560), h=240, loss=150)
for id in ("brown", "neill", "russell", "upton"): fight(id, A("18:00"), A("18:40"), loss=100)
fight("seymour", A("18:20"), A("18:50"), loss=180)
for id in ("pegram", "hays_la", "stafford", "stonewall"): fight(id, A("18:00"), A("19:00"), loss={"pegram": 220, "hays_la": 80}.get(id, 40))
back("seymour", A("18:50"), A("19:15"), (-2560, 2660), h=250)
# Night. Ramseur comes up with the picket regiments; Gordon moves to the far left. Hill's men sleep where they stand
enter("ramseur", A("19:00"), W_TP, *PIKE_IN, (-2550, 1300), h=80)
walk("gordon", A("22:00"), (-2600, 1000), (-2750, 1400), (-3000, 2000), (-3150, 2600), h=110)
stand("winslow", A("20:30"), state="hidden")
mv("nelson", A("21:00"), A("21:40"), (-2300, 1100), (-1800, 760), h=90)
mv("hays", A("18:30"), A("19:00"), (1700, 120), h=235)
mv("carroll", A("19:50"), A("20:10"), (1700, -150), h=240)
# Hill's two divisions settle where the note's dawn table has them, and do not re-form or entrench
for id, spot, h in (("scales", (1450, -900), 60), ("mcgowan", (1350, -700), 60), ("lane", (1250, -1050), 60), ("kirkland", (1100, -150), 40),
                    ("cooke", (900, -450), 50), ("davis", (800, -650), 50), ("walker", (700, -900), 60)):
    mv(id, A("20:00"), A("20:40"), spot, h=h)
# The V Corps and the VI Corps settle into the lines the ABT map of the 6th shows
for id, spot, h in (("upton", (-2060, 1880), 270), ("russell", (-2230, 2050), 280), ("neill", (-2320, 2280), 280), ("seymour", (-2490, 2580), 280),
                    ("brown", (-2070, 2350), 270), ("morris", (-1490, 1830), 270), ("bartlett", (-1750, 1770), 270), ("ayres", (-1410, 1480), 270),
                    ("sweitzer", (-1420, 1360), 260), ("mccandless", (-580, 1420), 260), ("fisher", (-500, 1300), 250)):
    mv(id, A("21:00"), A("21:45"), spot, h=h)

# ======== 6 May ========
# Before dawn Hancock forms on the Plank Road: Birney's own division and Mott's in front, Getty's behind them in two
# lines on both sides of the road, Carroll and Owen in support, Webb in the works, Gibbon with Barlow's division on the left
for id, spot, h in (("ward", (1750, -600), 250), ("hays", (1850, -760), 250), ("mcallister", (1950, -950), 250), ("brewster", (2060, -1060), 250),
                    ("eustis", (1950, -250), 250), ("wheaton", (1975, -420), 250), ("lgrant", (2000, -600), 250), ("owen", (2060, -330), 250),
                    ("webb", (2200, -500), 250), ("smyth", (2850, -1350), 240), ("brooke", (2950, -1450), 240), ("miles", (3250, -1700), 230)):
    mv(id, B("04:00"), B("04:45"), spot, h=h)
# Ramseur goes to the extreme right of Ewell's line; Carter masses guns on the far left
walk("ramseur", B("04:30"), (-2300, 1100), (-1700, 700), (-1400, 300), h=90)
enter("carter", B("05:00"), W_TP, *PIKE_IN[:-3], (-3200, 2350), h=80)
# The turnpike: Ewell attacks Sedgwick north of the road at a quarter to five and the V Corps is fighting from half past
# four, but the enemy is entrenched and little impression is made
for id in ("upton", "russell", "neill", "seymour", "morris"): fight(id, B("04:45"), B("05:45"), loss=30)
for id in ("stafford", "stonewall", "hays_la", "pegram", "gordon"): fight(id, B("04:45"), B("05:45"), loss=20)
for id in ("ayres", "bartlett"): fight(id, B("04:30"), B("05:30"), loss=40)
# At seven Seymour's and Shaler's brigades attack and are stopped a few rods short of the works
enter("shaler", B("06:00"), N_CM, (-1680, 2980), (-2520, 2780), h=240, kmh=4)
charge("seymour", B("07:00"), B("07:15"), (-2650, 2520), h=260, loss=200); charge("shaler", B("07:00"), B("07:15"), (-2700, 2730), h=260, loss=100)
fight("hays_la", B("07:05"), B("07:30"), loss=40); fight("gordon", B("07:05"), B("07:30"), loss=30)
back("seymour", B("07:20"), B("07:40"), (-2490, 2580), h=280); back("shaler", B("07:20"), B("07:40"), (-2520, 2780), h=250)
# Burnside's 2nd Division crosses Wilderness Run about daylight and pushes down the Parker's Store road to the edge of
# the timber toward the Chewning farm, under a brisk artillery and infantry fire
TO_PS = road(GP, N_GP, (429, 2582)) + [(228, 2323), (134, 2238), LACY, (90, 1620), (-290, 1190)]
for id, t, spot, h in (("sgriffin", "04:00", (-450, 330), 220), ("bliss", "04:10", (-290, 610), 210), ("hartranft", "04:20", (-180, 950), 215), ("christ", "04:30", (-40, 1150), 210)):
    enter(id, B(t), N_GP, *TO_PS, spot, h=h)
walk("cutts", B("05:00"), (-1500, -2000), (-1000, -1050), h=20)
fight("cutts", B("06:00"), B("09:45")); fight("sgriffin", B("06:00"), B("09:45"), loss=60); fight("bliss", B("06:00"), B("09:45"), loss=40)
# Kitching's heavy artillerymen march from the Lacy house to join Wadsworth
enter("kitching", B("05:00"), N_GP, *GP_IN, *pike(TAVERN, (134, 2238)), LACY, (600, 800), (1300, -300), h=220)

# Hancock's attack at five. Ward hits Scales and drives him; McGowan falls back to the Tapp farm; Wadsworth smashes into
# the north flank of Heth's line at Kirkland's brigade. The enemy is driven through the forest about a mile and a quarter
charge("ward", B("05:00"), B("05:15"), (1500, -950), h=245); charge("hays", B("05:00"), B("05:18"), (1500, -1120), h=245)
charge("mcallister", B("05:00"), B("05:20"), (1650, -1280), h=245); charge("brewster", B("05:02"), B("05:22"), (1760, -1380), h=245)
charge("wheaton", B("05:00"), B("05:20"), (1550, -650), h=245, state="line"); charge("lgrant", B("05:00"), B("05:20"), (1650, -900), h=245, state="line")
charge("eustis", B("05:00"), B("05:20"), (1550, -400), h=245, state="line")
charge("cutler", B("05:00"), B("05:15"), (1050, -100), h=215); charge("rice", B("05:02"), B("05:18"), (1250, -250), h=215)
mv("baxter", B("05:05"), B("05:25"), (1150, 0), h=215); mv("stone", B("05:05"), B("05:25"), (950, 150), h=215)
rout("scales", B("05:09"), B("05:45"), (700, -1250), loss=350); rout("kirkland", B("05:15"), B("05:45"), (550, -650), loss=350)
back("mcgowan", B("05:18"), B("05:50"), (800, -1100), loss=250); back("lane", B("05:20"), B("05:50"), (650, -1450), loss=150)
back("thomas", B("05:15"), B("05:45"), (650, -700), loss=100); back("cooke", B("05:20"), B("05:50"), (500, -850), loss=100)
back("davis", B("05:22"), B("05:50"), (400, -1000), loss=80); back("walker", B("05:25"), B("05:55"), (350, -1300), loss=80)
mv("ward", B("05:20"), B("05:50"), (1050, -1450), h=250, state="firing"); mv("hays", B("05:22"), B("05:52"), (900, -1550), h=250, state="firing")
mv("mcallister", B("05:25"), B("05:55"), (1250, -1600), h=250); mv("brewster", B("05:25"), B("05:55"), (1400, -1700), h=250)
mv("wheaton", B("05:25"), B("05:55"), (1200, -980), h=245); mv("lgrant", B("05:25"), B("05:55"), (1350, -1250), h=245); mv("eustis", B("05:25"), B("05:55"), (1350, -700), h=245)
mv("carroll", B("05:00"), B("05:50"), (1250, -500), h=240, moving="charge"); mv("owen", B("05:05"), B("05:55"), (1450, -880), h=245)
mv("rice", B("05:20"), B("05:50"), (1150, -650), h=220); mv("baxter", B("05:30"), B("05:55"), (950, -400), h=210)
# Just before six Wadsworth comes out of the trees at the north-east corner of the Tapp farm; Poague's 12 guns fire on him
# and he goes back into the woods. Ward's and Hays's brigades come into the clearing south of the road, and Poague turns
# his guns on them; Birney's lead line pauses to re-form
mv("cutler", B("05:20"), B("05:52"), (1050, -850), h=225)
fight("poague", B("05:50"), B("06:40"), loss=30)
back("cutler", B("05:58"), B("06:12"), (1200, -600), h=225, loss=120)
for id in ("ward", "hays"): fight(id, B("05:52"), B("06:30"), loss=80)
# About six Longstreet comes straight up the Plank Road in a column, at the double-quick from Parker's Store. Kershaw files
# right, Henagan's left on the road; the broken divisions of Heth and Wilcox go back through his ranks
ON_PLANK = plank(PARKER, (600, -1580))
for id, t, spot, h in (("henagan", "05:22", (700, -1500), 60), ("humphreys", "05:30", (800, -1360), 60), ("bryan", "05:38", (650, -1720), 70)):
    enter(id, B(t), PARKER, *ON_PLANK, spot, h=h, kmh=5.5)
enter("gregg", B("05:43"), PARKER, *ON_PLANK[:-1], h=70, kmh=5.5)  # the Texas Brigade goes in from the march
for id, t, spot in (("benning", "05:52", (420, -980)), ("law", "06:00", (560, -940)), ("ganderson", "06:10", (250, -1120)), ("jenkins", "06:20", (150, -1380))):
    enter(id, B(t), PARKER, *ON_PLANK[:-1], spot, h=70, kmh=5.5)
for id, spot in (("kirkland", (-150, -800)), ("cooke", (250, -650)), ("davis", (0, -1000)), ("walker", (-100, -1200)), ("thomas", (200, -450)),
                 ("mcgowan", (100, -1250)), ("scales", (-50, -1500)), ("lane", (150, -1650))):
    rout(id, B("06:05"), B("06:40"), spot, h=60) if id in ("scales", "kirkland") else back(id, B("06:05"), B("06:40"), spot, h=60)
# North of the road Field sends in the Texas Brigade from the march; Lee rides forward with it until the men turn him
# back. Half of it falls. Benning follows and is cut up; Perry's Alabamians form a line and a stalemate sets in
charge("gregg", B("06:18"), B("06:45"), (1100, -800), h=70); fight("gregg", B("06:45"), B("07:00"), loss=425)
back("gregg", B("07:00"), B("07:15"), (700, -950), h=70)
charge("benning", B("06:50"), B("07:02"), (1050, -760), h=70); fight("benning", B("07:02"), B("07:15"), loss=450)
back("benning", B("07:15"), B("07:30"), (650, -900), h=70)
charge("law", B("07:02"), B("07:12"), (1100, -780), h=60, state="line")
fight("eustis", B("06:30"), B("07:00"), loss=150); fight("wheaton", B("06:30"), B("07:00"), loss=150); fight("rice", B("06:30"), B("07:00"), loss=100)
# Webb comes up from the left about six and relieves Getty's men, who go back to the Brock Road; Getty is shot
walk("webb", B("06:00"), (2000, -350), (1450, -830), h=250, state="firing", kmh=4)
back("eustis", B("07:00"), B("07:30"), (2080, 420), h=250); back("wheaton", B("07:05"), B("07:30"), (2120, 150), h=250); back("lgrant", B("07:00"), B("07:30"), (2050, 140), h=250, loss=200)
# At seven Kershaw charges with his whole command and drives the enemy over half a mile, to the line of their temporary
# works, where reserves meet him. Birney puts in Owen and Carroll
charge("henagan", B("07:00"), B("07:30"), (1300, -1080), h=60, loss=150); charge("humphreys", B("07:00"), B("07:30"), (1250, -920), h=60, loss=100)
charge("bryan", B("07:05"), B("07:35"), (1400, -1260), h=60, loss=100)
for id, spot in (("ward", (1450, -980)), ("hays", (1520, -1120)), ("mcallister", (1700, -1250)), ("brewster", (1800, -1380))):
    back(id, B("07:08"), B("07:38"), spot, h=245, loss={"ward": 250, "hays": 300}.get(id, 60))
mv("owen", B("07:15"), B("07:40"), (1500, -1000), h=245, state="firing"); mv("carroll", B("07:15"), B("07:40"), (1350, -600), h=240, state="firing")
# At seven Hancock orders Gibbon to attack the enemy's right with Barlow's division; only Frank's brigade goes
charge("frank", B("07:05"), B("08:00"), (2300, -1150), (1900, -1300), h=270, state="firing")
fight("frank", B("08:00"), B("09:00"), loss=150, after="line")
# North of the road the Iron Brigade is stopped at a stream in a ravine. Kitching's heavy artillerymen come down from the
# north and the 15th Alabama, 450 men, routs them; Perry's whole brigade joins in and routs all four of Wadsworth's
# brigades: Cutler's and Stone's fall back north-east toward the Lacy house, Baxter's and Rice's down the Plank Road
charge("law", B("07:14"), B("07:26"), (1300, -450), h=50, state="firing", loss=150)
rout("kitching", B("07:16"), B("08:00"), (1700, 350), loss=400); walk("kitching", B("08:10"), (2350, 250), h=250)
rout("cutler", B("07:22"), B("08:20"), (600, 500), loss=250); rout("cutler", B("08:20"), B("09:20"), (-100, 1250), h=230)
rout("stone", B("07:22"), B("08:20"), (900, 700), loss=200)
back("baxter", B("07:25"), B("08:25"), (1700, -350), (2150, -150), h=250, loss=250); back("rice", B("07:25"), B("08:25"), (1700, -250), (2150, 0), h=250, loss=150)
mv("law", B("08:00"), B("08:30"), (1150, -620), h=60)
# The line settles east of the Tapp field, about 900 m from the junction
# At eight Stevenson's division of Burnside's corps reports at the intersection; Wadsworth's men are placed under Hancock
for id, t, spot in (("carruth", "06:15", (2120, -300)), ("leasure", "06:22", (2260, -420))):
    enter(id, B(t), N_GP, *GP_IN, *TAVERN_TO_JUNCTION, spot, h=250, kmh=4)
# R. H. Anderson's division comes up the Plank Road; Wofford, the rear guard of the trains, comes up from Parker's Store
for id, t, spot in (("mahone", "07:30", (900, -1450)), ("perrin", "07:45", (450, -1250)), ("harris", "08:00", (300, -900)), ("arwright", "08:15", (200, -1150)), ("eperry", "08:30", (400, -700))):
    enter(id, B(t), W_PL, *road(PL, W_PL, (498, -1673))[1:], spot, h=60)
enter("wofford", B("08:00"), PARKER, *ON_PLANK, (760, -1560), h=60)
# At 8.50 Birney's, Stevenson's, Mott's and Wadsworth's divisions advance again along the Plank Road, with Webb, Carroll
# and Owen, and are very furiously engaged; it regains ground south of the road. Brooke goes out the Brock Road after a
# report of infantry on it, which was several hundred convalescents
for id, spot, h in (("ward", (1460, -950), 245), ("hays", (1500, -1060), 240), ("mcallister", (1750, -1200), 235), ("brewster", (1650, -1120), 240),
                    ("carruth", (1400, -880), 245), ("lgrant", (1560, -1010), 240), ("baxter", (1430, -520), 235), ("rice", (1500, -380), 235)):
    charge(id, B("08:50"), B("09:20"), spot, h=h, loss=60)
for id in ("webb", "carroll", "owen"): fight(id, B("08:50"), B("09:40"), loss=80)
for id in ("humphreys", "henagan", "bryan", "law"): fight(id, B("08:55"), B("09:40"), loss=50)
for id in ("ward", "hays", "mcallister", "brewster", "carruth", "lgrant", "baxter", "rice"): fight(id, B("09:20"), B("09:45"), loss=30)
walk("brooke", B("09:00"), *brock((2950, -1450), (3822, -1907)), h=150); walk("brooke", B("11:00"), *brock((3822, -1907), (2950, -1450)), h=240)
# Burnside is ordered to the left, to attack the enemy on Hancock's right. Potter goes by the left flank through a dense
# and almost impenetrable undergrowth, with confusion and delay, to an open field north of the Tapp farm
for id, spot, h in (("sgriffin", (1100, -230), 200), ("bliss", (1290, -240), 200), ("hartranft", (940, -370), 200), ("christ", (1230, -350), 200)):
    a = last(id)
    mv(id, B("10:00"), B("11:20"), (a[0] + (spot[0] - a[0]) * 0.4, a[1] + (spot[1] - a[1]) * 0.4 + 150), h=h, moving="column", state="column")
    mv(id, B("11:21"), B("12:40"), (a[0] + (spot[0] - a[0]) * 0.8, a[1] + (spot[1] - a[1]) * 0.8 + 60), h=h, moving="column", state="column")
    mv(id, B("12:41"), B("13:30"), spot, h=h)
# Ten o'clock: Lee's engineer finds the unfinished railroad running past the Union left, unguarded. Longstreet's chief of
# staff takes G. T. Anderson's, Mahone's and Wofford's brigades round by it; they form on the railroad facing north,
# Anderson on the right, Mahone in the centre, Wofford on the left
walk("ganderson", B("10:00"), (700, -1500), (700, -2540), *road(RR, (700, -2540), (2000, -2210)), (2000, -2170), h=0, kmh=5.5)
walk("mahone", B("10:00"), (800, -2520), *road(RR, (800, -2520), (1780, -2240)), (1780, -2200), h=0, kmh=5.5)
walk("wofford", B("10:00"), (700, -2540), *road(RR, (700, -2540), (1550, -2300)), (1550, -2260), h=0, kmh=5.5)
# Eleven o'clock: the flank attack. Frank's brigade, out of ammunition, goes first, then McAllister, then the rest of Mott's
# division, then the Vermont Brigade; by noon Longstreet's lead units reach the Plank Road
charge("ganderson", B("11:00"), B("11:09"), (1980, -1380), h=350); charge("mahone", B("11:00"), B("11:09"), (1780, -1380), h=0); charge("wofford", B("11:00"), B("11:09"), (1560, -1420), h=10)
rout("frank", B("11:09"), B("11:45"), (2310, -700), loss=250)
rout("mcallister", B("11:12"), B("11:55"), (2170, -460), loss=90); rout("brewster", B("11:15"), B("12:00"), (2230, -500), loss=70)
back("lgrant", B("11:17"), B("12:10"), (2030, -380), (2050, 140), h=250, loss=150)
for id, spot in (("hays", (2180, -290)), ("ward", (2050, -320)), ("carruth", (2110, 650))): back(id, B("11:40"), B("12:30"), spot, h=250, loss=100)
charge("ganderson", B("11:10"), B("12:00"), (1900, -420), h=0, loss=100); charge("mahone", B("11:10"), B("12:00"), (1620, -630), h=0, loss=100)
charge("wofford", B("11:10"), B("12:15"), (1450, -480), h=10, loss=100)
fight("ganderson", B("12:00"), B("12:30")); fight("mahone", B("12:00"), B("12:30"))
# Wadsworth is shot from his horse leading a counter-attack north of the road. Carroll, shortly after noon, sees the enemy
# coming round the left, changes front and fights them for some twenty minutes
charge("rice", B("11:55"), B("12:05"), (1350, -720), h=230, loss=100); rout("rice", B("12:08"), B("13:00"), (2380, 20), loss=150)
fight("carroll", B("12:05"), B("12:25"), h=180, loss=200); back("carroll", B("12:25"), B("13:00"), (2140, 20), h=250)
back("webb", B("12:00"), B("12:40"), (2080, -60), h=250, loss=120); back("owen", B("12:05"), B("12:45"), (2020, -70), h=250, loss=100)
back("baxter", B("12:00"), B("13:10"), (1900, -500), (2400, -900), (2650, -1080), h=250, loss=100)
# About half past twelve Longstreet rides east on the Plank Road at the head of Jenkins's brigade to attack the Brock Road.
# Mahone's men, drawn up 60 yards from the road, fire a volley into the head of the column: Jenkins is killed and
# Longstreet badly wounded
walk("jenkins", B("12:05"), *plank((600, -1580), (1520, -650)), h=60, kmh=4.4)
stand("jenkins", B("12:30"), state="firing", strength=carried("jenkins", "strength") - 60); stand("jenkins", B("12:34"), state="line")
# By two every Union brigade is back in the Brock Road works. Robinson reports with Lyle's and Denison's brigades and two
# regiments of heavy artillery; Stone's brigade, now Irvin's, comes in from the woods
DOWN_BROCK = lambda spot: [(-839, 1916)] + pike((-839, 1916), TAVERN) + TAVERN_TO_JUNCTION[:2] + brock(BROCK_N, spot)
walk("denison", B("11:00"), *DOWN_BROCK((2060, 280)), h=250); walk("leonard", B("11:05"), *DOWN_BROCK((2250, 350)), h=250)
walk("stone", B("11:30"), (1700, 300), (2400, -220), h=250, kmh=2.5)
for id, spot in (("eustis", (2080, 470)), ("wheaton", (2200, 150)), ("miles", (2840, -1220)), ("smyth", (3000, -1450)), ("brooke", (2610, -860))): mv(id, B("12:40"), B("13:20"), spot, h=250)
mv("plankguns", B("12:00"), B("12:30"), (2120, -200), h=250)
# Leasure's brigade sweeps the front from left to right, its right about 100 paces from the works, across the Plank Road
# and back
mv("leasure", B("13:00"), B("13:25"), (2470, -1080), h=0)
mv("leasure", B("13:30"), B("14:05"), (2400, -1000), (2150, -620), (1960, -260), (1990, 280), h=0, moving="line")
mv("leasure", B("14:10"), B("14:35"), (2300, -220), h=250)
for id in ("mcallister", "brewster", "frank", "ward"): stand(id, B("13:30"), h=250)
# Burnside's three brigades reach the Confederate north flank about half past one, eight hours late, and attack at two
# against Perry's Alabamians, who are well entrenched across a swampy ravine; two more charges are made
for id, spot in (("harris", (870, -540)), ("davis", (1040, -600)), ("benning", (1310, -640)), ("eperry", (1410, -400)), ("law", (1210, -580))):
    mv(id, B("12:40"), B("13:30"), spot, h=20)
for i, (id, dy) in enumerate((("sgriffin", -120), ("bliss", -120), ("hartranft", -100), ("christ", -110))):
    for n, t in enumerate(("14:10", "14:28", "14:45")):
        a = last(id); charge(id, B(t), plus(B(t), 6), (a[0], a[1] + dy), h=200, loss=70 + 20 * n)
        back(id, plus(B(t), 10), plus(B(t), 16), a, h=200)
for id in ("harris", "davis", "law", "benning", "eperry"): fight(id, B("14:00"), B("15:00"), loss={"eperry": 150, "harris": 120}.get(id, 60))
# Burnside's works of the 6th and 7th are on the line the park's Federal Line Trail follows, from the V Corps' left at
# (-540, 1137) to (533, 289) (note 1.2). When the four brigades went back to it is not recorded; they go after dark,
# spaced along that stretch, and dig in there before Ramseur finds one division entrenching on the 7th
for id, f in (("hartranft", 0.25), ("sgriffin", 0.5), ("christ", 0.75), ("bliss", 1)):
    mv(id, B("19:30"), B("20:30"), (round(-540 + 1073 * f), round(1137 - 848 * f)), h=220, moving="column")
# Lee, directing on the Plank Road himself, masses his brigades for an attack on the Brock Road works
for id, spot in (("mahone", (1630, -360)), ("perrin", (1570, -440)), ("henagan", (1700, -560)), ("ganderson", (1860, -610)), ("jenkins", (1930, -780)),
                 ("wofford", (2170, -1000)), ("bryan", (2140, -1140)), ("humphreys", (1440, -910)), ("arwright", (1270, -1070)), ("gregg", (1070, -1000)), ("cooke", (650, -800))):
    mv(id, max(B("14:30"), KEYS[id][-1]["t"], key=sec), B("15:45"), spot, h={"cooke": 0, "gregg": 60}.get(id, 70))
mv("davis", B("15:15"), B("15:55"), (1600, -250), h=70)
# Quarter past four: the assault. The enemy comes up to the edge of the abatis, less than 100 paces from the first line, and
# halts and fires; the front works are on fire, and the smoke blows into the defenders' faces
ASSAULT = {"mahone": (1930, -150), "perrin": (1940, -330), "henagan": (2060, -500), "ganderson": (2110, -580), "jenkins": (2200, -760), "wofford": (2440, -960), "bryan": (2560, -1150),
           "davis": (1900, -260), "humphreys": (1800, -650), "arwright": (1650, -900)}
for id, spot in ASSAULT.items(): charge(id, B("16:15"), B("16:26"), spot, h=70)
for id in ASSAULT: fight(id, B("16:30"), B("16:45"), loss=50)
for id in ("owen", "webb", "carroll", "lgrant", "ward", "hays", "mcallister", "brewster", "frank", "brooke", "baxter", "leasure", "stone"): fight(id, B("16:30"), B("16:45"), loss=40)
fight("plankguns", B("16:30"), B("17:05"))
# After half an hour part of Mott's division and Ward's brigade give way and retire in disorder toward Chancellorsville.
# Davis's, Henagan's and G. T. Anderson's brigades go through the gap and take the works; Carroll moves by the left flank
# and then forward at the double-quick and retakes them. By five the line is restored
rout("ward", B("16:46"), B("17:05"), *plank((2050, -320), (2850, -40)), loss=150); rout("mcallister", B("16:46"), B("17:05"), *plank((2170, -460), (2950, 40))[:-1], (2950, -150), loss=60)
rout("brewster", B("16:47"), B("17:06"), *plank((2230, -500), (2950, 40))[:-1], (2900, -250), loss=60)
for id, spot in (("henagan", (2140, -400)), ("ganderson", (2180, -470)), ("davis", (2100, -320))): charge(id, B("16:47"), B("16:55"), spot, h=70, loss=100)
charge("carroll", B("16:52"), B("16:57"), (2150, -150), (2170, -330), h=200)
for id in ("henagan", "ganderson", "davis"): fight(id, B("16:55"), B("17:05"), loss=60)
fight("carroll", B("17:05"), B("17:15"), loss=80)
# They fall back to the line they hold through the 7th, about 600 m west of the Brock Road
LINE7 = {"davis": (1400, -230), "mahone": (1420, -330), "perrin": (1400, -450), "henagan": (1420, -600), "ganderson": (1440, -720), "jenkins": (1460, -850),
         "humphreys": (1300, -820), "wofford": (1470, -990), "bryan": (1500, -1150), "arwright": (1300, -1080)}
for id, spot in LINE7.items(): back(id, B("17:06") if id in ("henagan", "ganderson", "davis") else B("16:50"), B("17:40"), spot, h=70)
for id, spot in (("ward", (2050, -320)), ("mcallister", (2170, -460)), ("brewster", (2230, -520))): walk(id, B("17:30"), *plank(last(id), (2280, -100))[:-1], spot, h=250)
mv("carroll", B("17:20"), B("17:40"), (2140, 20), h=250)
# Gordon's flank attack. He found in the morning that the Union right rested in the woods unprotected; Early opposed it;
# Ewell ordered it after examination late in the day. Gordon forms in an open field 400 yards from the flank, Johnston's
# brigade on his left, and goes in nearly at sunset; the men in front are cooking and working on their entrenchments
enter("johnston", B("13:00"), W_TP, *PIKE_IN[:-3], (-3300, 1300), h=80)
walk("gordon", B("17:20"), (-2720, 2880), h=150); walk("johnston", B("17:15"), (-3150, 2000), (-2320, 2910), h=160)
charge("gordon", B("18:30"), B("18:50"), (-2450, 2560), h=150, loss=20); charge("johnston", B("18:30"), B("19:00"), (-2100, 2620), h=160, loss=20)
rout("shaler", B("18:38"), B("19:50"), (-1700, 2900), (-230, 3030), loss=450, h=270)
rout("seymour", B("18:43"), B("19:55"), (-1600, 2700), (-400, 2850), loss=380, h=270)
charge("gordon", B("18:51"), B("19:20"), (-2270, 2320), h=150, loss=30, state="firing"); charge("johnston", B("19:01"), B("19:25"), (-1950, 2480), h=160)
mv("pegram", B("18:45"), B("19:15"), (-2550, 2500), h=90, moving="charge", state="firing")
fight("neill", B("18:50"), B("19:40"), h=330, loss=400); fight("brown", B("18:55"), B("19:40"), loss=60, h=330)
for id in ("gordon", "johnston", "pegram"): stand(id, B("19:45"), state="line")
# Warren sends Crawford at the double-quick; Hancock, called on between seven and eight, sends Getty's division. The VI
# Corps falls back a mile and more to a new line from the turnpike north-east
mv("mccandless", B("19:00"), B("19:30"), (-1050, 2000), h=300, moving="charge"); mv("fisher", B("19:05"), B("19:35"), (-950, 2200), h=300, moving="charge")
for id, spot in (("upton", (-900, 2000)), ("russell", (-800, 2250)), ("neill", (-650, 2450)), ("brown", (-500, 2650)), ("morris", (-620, 2100))):
    back(id, B("20:00"), B("21:00"), spot, h=290)
for id, spot in (("seymour", (-350, 2850)), ("shaler", (-230, 3030))): mv(id, B("20:20"), B("21:00"), spot, h=290)
UP_TO_PIKE = lambda a: brock(a, BROCK_N) + [GP[-1], TAVERN] + pike(TAVERN, (-28, 2149))
walk("wheaton", B("19:45"), *UP_TO_PIKE((2200, 150)), (-400, 2350), h=290, kmh=4); walk("eustis", B("19:50"), *UP_TO_PIKE((2080, 470)), (-250, 2600), h=290, kmh=4)

# ======== 7 May ========
# Three-quarters of a mile of burning woods separate the armies. A skirmish line of the Vermont Brigade and a
# reconnaissance by Birney find that the enemy does not hold the Plank Road in force for some distance
mv("lgrant", C("07:00"), C("07:30"), (1750, 0), h=250, state="skirmish", moving="skirmish"); back("lgrant", C("09:00"), C("09:30"), (2050, 140), h=250)
mv("ward", C("07:10"), C("07:40"), (1720, -450), h=250, state="skirmish", moving="skirmish"); back("ward", C("09:10"), C("09:40"), (2050, -320), h=250)
# Half past eight: Warren's V Corps leaves its works and marches down the Brock Road behind Hancock's line, and Sedgwick
# moves east on the turnpike toward Chancellorsville an hour later. At ten the columns are still on the road
def march_off(id, t0, pts, gone):  # at a walk along pts from t0; hidden on reaching the edge, or still marching at the end
    pts = path_from(id, pts); t = sec(t0); ks = [K(t0, pts[0], h=heading(pts[0], pts[1]), state="column")]
    for a, b in zip(pts, pts[1:]):
        dt_ = math.dist(a, b) / (PACE / 3.6)
        if t + dt_ >= sec(END) - 60:
            f = (sec(END) - 60 - t) / dt_
            if f > 0.05: ks.append(K(fmt(sec(END) - 60), (a[0] + f * (b[0] - a[0]), a[1] + f * (b[1] - a[1])), h=heading(a, b)))
            break
        t += dt_; ks.append(K(fmt(t), b, h=heading(a, b)))
    else: ks.append(K(fmt(t + 60), pts[-1], state="hidden"))
    keys(id, ks)
SOUTH = lambda a: pike(a, TAVERN) + TAVERN_TO_JUNCTION + brock(JUNCTION, SE_BR)
for i, id in enumerate(("leonard", "denison", "stone", "rice", "baxter")):  # the V Corps brigades already on the Brock Road go first
    march_off(id, plus(C("20:30"), 6 * i), brock(last(id), SE_BR), SE_BR)
for i, id in enumerate(("cutler", "mccandless", "fisher", "sweitzer", "ayres", "bartlett", "wainwright")):
    a = last(id); onto = min(TP, key=lambda p: math.dist(p, a))
    march_off(id, plus(C("20:30"), 8 * i), [onto] + SOUTH(onto), SE_BR)
for i, id in enumerate(("morris", "upton", "russell", "neill", "wheaton", "brown", "eustis", "seymour", "shaler")):
    a = last(id); onto = (-28, 2149)
    march_off(id, plus(C("21:30"), 3 * i), [onto] + pike(onto, E_TP), E_TP)

for id in KEYS:
    if sec(KEYS[id][-1]["t"]) < sec(END): keys(id, [K(END, last(id))])

# ---- losses: the casualty return where it counts them (note 4, OR pp. 119-133) ----
# The fights above spread a guessed loss over each brigade's actions. Here the guesses are scaled, keeping their shape,
# so that each brigade the return counts loses its figure, and each division and corps its total, the brigades with no
# figure of their own sharing the rest in proportion to their guesses. Webb's 300 is Wikipedia's "about 300"; the
# Artillery Reserve (Kitching) and the Plank Road guns are outside the corps totals.
S0 = {row[0]: row[6] for row in OOB}
def lost(id): return S0[id] - next((k["strength"] for k in reversed(KEYS[id]) if "strength" in k), S0[id])
II_CORPS = ("miles", "smyth", "frank", "brooke", "webb", "owen", "carroll", "ward", "hays", "mcallister", "brewster", "tidball")
V_CORPS = ("ayres", "sweitzer", "bartlett", "leonard", "baxter", "denison", "mccandless", "fisher", "cutler", "rice", "stone", "wainwright", "winslow")
RETURN = [(("hays",), 1390), (("mcallister",), 368), (("brewster",), 331), (("ayres",), 936), (("seymour",), 919), (("morris",), 72), (("webb",), 300),
          (("ward", "hays"), 2242), (("mcallister", "brewster"), 699), (("ayres", "bartlett", "sweitzer"), 1748),  # Birney's, Mott's, Griffin's divisions
          (II_CORPS, 5092), (V_CORPS, 5132)]
fixed = set()
for ids, total in RETURN:
    free = [i for i in ids if i not in fixed and lost(i)]; need = total - sum(lost(i) for i in ids if i in fixed); have = sum(lost(i) for i in free)
    assert need >= 0 and (free or need == 0), (ids, total, "the brigades' own figures do not fit the total")
    if not free: continue
    share = {i: need * lost(i) / have for i in free}; got = {i: math.floor(v) for i, v in share.items()}
    for i in sorted(free, key=lambda i: got[i] - share[i])[:need - sum(got.values())]: got[i] += 1  # largest remainder
    for i in free:
        f = got[i] / lost(i)
        for k in KEYS[i]:
            if "strength" in k: k["strength"] = S0[i] - round((S0[i] - k["strength"]) * f)
        assert lost(i) == got[i], (i, lost(i), got[i])
    fixed |= set(ids)
for ids, total in RETURN: assert sum(lost(i) for i in ids) == total, (ids, sum(lost(i) for i in ids), total)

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
    if type == "infantry": extra = dict(ranks=4, **extra)  # the brigades fought in two lines of regiments, so four ranks deep
    units.append(dict(id=id, side=side, name=name, short=short, commander=commander, type=type, strength=strength, keys=ks, **extra))

# Chapters: (time, title, text, camera centre, metres across, playback speed, clock time the sources record or None).
# Where the reports' clocks differ, the staff ride handbook's time is taken, or the dispatch time Hancock quotes, and the
# caption says so where it matters.
CHAPTERS = [
    (A("06:00"), "Two armies in one wood", "Grant's army crossed the Rapidan yesterday, Warren's and Sedgwick's corps at Germanna Ford and Hancock's at Ely's Ford, into the Wilderness: second-growth forest and thickets where a man can scarcely see 100 paces in any direction. Warren's V Corps camped at Wilderness Tavern, Griffin's division across the turnpike, and at six Crawford's division sets out down the road to Parker's Store with Wadsworth's behind it. Lee is coming east on two roads: Ewell's corps on the Orange Turnpike, Hill's on the Orange Plank Road, Longstreet's a long march behind. By six Johnson's division, at the head of Ewell's column, has found the Union pickets. Lee means to fight in these woods. Whether Grant's army is driven back to the Rapidan or goes on south is what the next two days decide.", [-100, 0], 8600, 300, "6 AM"),
    (A("07:15"), "Rebel infantry on the turnpike", "From Griffin's picket line comes word that rebel infantry are forming a line of battle three-quarters of a mile in front, under a large cloud of dust. Warren halted his corps at 6.20 and told Griffin to push a force out at once. About a quarter past seven Meade reaches Warren's headquarters and orders him to halt his column and attack the enemy with his whole force, and tells Hancock to halt at Todd's Tavern. Griffin's men begin breastworks on the east side of Saunders Field.", [-2000, 1450], 2600, 120, "about 7:15 AM"),
    (A("09:00"), "Hill on the Plank Road", "Ewell's column comes down the turnpike, Jones's brigade in front, and forms at the west edge of Saunders Field. Lee has told him not to bring on a general engagement before Longstreet comes up. On the Plank Road Hill's corps comes east, Heth's division leading. The 5th New York Cavalry, about 500 men with Spencer carbines, meets it west of Parker's Store and falls back fighting on foot. Crawford's division has halted on the Chewning farm, one of the two knolls on the ridge from which a man could see the Lacy fields. His message that Hill's column is passing reaches Meade about a quarter past ten, and he sends only the 13th Pennsylvania Reserves to help.", [-1300, -2200], 4200, 120, None),
    (A("11:30"), "Getty and his staff hold the crossroads", "The Brock Road crossing joins the two halves of the Union army, and Hill's column is closing on it behind one regiment of cavalry. At half past ten Meade sent Getty's division from Wilderness Tavern; it marched a mile out the Germanna Plank Road and down the Brock Road, 3.4 km in all. Getty reached the crossroads just as the enemy's skirmishers appeared, and he and his staff and orderlies stood on it under fire until Wheaton's brigade came up at the double-quick and fired a volley. The rebel dead and wounded were found within 30 yards of the crossroads. Getty's report puts his orders about noon, an hour later.", [1650, -150], 2000, 30, "11:30 AM"),
    (A("13:00"), "Saunders Field", "With too little support on its flanks, Griffin's division attacks across Saunders Field: at one by the staff ride handbook, at noon by Ayres's own record. North of the turnpike Ayres goes in with the 140th and 146th New York, the regulars and Winslow's two guns, and drives Steuart; Stafford's counter-attack strikes his right and throws him back, all but the two New York regiments. South of the road Bartlett, with Sweitzer behind him, ruptures the Confederate centre and breaks Jones's brigade. Jones is killed.", [-2050, 1500], 1600, 30, "1 PM"),
    (A("13:15"), "Higgerson's field", "Wadsworth's division goes forward on Griffin's left. Cutler's Iron Brigade breaks into Jones's and Doles's line south of the field and takes 289 prisoners and three battle flags. Stone's Pennsylvanians stick in the marsh along Mill Branch, and Rice drifts right across Daniel's front. Early sends in Gordon, who forms at right angles to the road, breaks the line in his front, then turns three regiments right and one left upon its flanks. Stone gives way, Cutler has to fight his way back, Daniel turns Rice, and McCandless, cut off near the Jones field, loses the 7th Pennsylvania Reserves to two companies of the 61st Georgia.", [-1450, 900], 2400, 30, None),
    (A("14:30"), "Works and fire; Hancock comes up", "About two the Union attackers fall back across Saunders Field, and both sides go back to work on their breastworks. Winslow's two guns are left between the lines; Steuart's and Battle's men take them and bring them off after dark. The field burns. On the Plank Road Hancock rode up at a quarter to one, and his divisions are coming up the Brock Road: Birney's, Mott's and Gibbon's form on Getty's left in two lines along the road, Barlow's and the guns on the high ground beyond, and all of them build log works. Dispatches at 2.15 and 2.30 tell Hancock to attack with Getty toward Parker's Store; at 2.40 he answers that he is forming.", [2500, -900], 3400, 120, "2:30 PM"),
    (A("16:15"), "Getty attacks Heth", "At five past four Hancock receives another order: the attack up the Plank Road must be made at once. At a quarter past four Getty moves forward on both sides of the road, Eustis north of it, Wheaton astride it and the Vermont Brigade south of it, and meets Heth's line about 300 paces in front of the Brock Road: Davis's brigade north of the road, Cooke's astride it, Walker's south of it and Kirkland's behind. His men are at once very hotly engaged. A section of Ricketts's battery goes down the road with the line.", [1800, -400], 1700, 30, "4:15 PM"),
    (A("17:00"), "Hays falls; Mott's line breaks", "At half past four Carroll's brigade went in on Getty's right and a few minutes later Owen's astride the road. Birney sends Hays's brigade to Getty's right and Ward's behind the Vermont Brigade, and Mott's two brigades go in on the left. At five Hays's brigade attacks, and Hays is killed rallying his old regiment, the 63rd Pennsylvania. On the left Walker's brigade breaks Mott: first the Excelsior Brigade, then McAllister's left, fall back 'like a rolling wave' to the breastworks. About half past five the enemy forces the line back 50 yards and plants a colour on one of Ricketts's guns, and it is retaken. Wilcox's division comes back from the Chewning farm, and part of it passes through Heth's.", [1900, -550], 1900, 30, "5 PM"),
    (A("18:00"), "Sedgwick against Ewell's left", "North of the turnpike Wright's brigades came down the Culpeper Mine Road about three: Upton on Griffin's right, on ground strewn with the wounded of both sides, then Russell, Brown, Neill and Seymour. Late in the afternoon Stafford is mortally wounded in a counter-attack. About six Seymour tries to swing round the enemy's flank and finds him behind log breastworks, reaching beyond his own line; the 6th Maryland loses 180 and the 110th Ohio 113. The fighting here ends at dusk with the repulse of an attack on Pegram's brigade, and Pegram is badly wounded. Warren has sent Wadsworth's division and Baxter's brigade south-east through the woods to strike Hill's left. It is late when they go.", [-2350, 2250], 2400, 60, "about 6 PM"),
    (A("20:00"), "Night in the woods", "On the Plank Road the battle raged until about eight without decided advantage to either side. Barlow's Irish Brigade and Brooke's drove the enemy's right some distance, and Carroll holds a swamp a quarter of a mile out. Wadsworth pushed Thomas's brigade back and halts in the dark within half a mile of the Plank Road. The sun set at 6.55, and the moon is new. The woods have caught fire, and many of the wounded are burned to death. Hill refuses Heth's request to re-form and entrench: let the men sleep. Ramseur's brigade rejoins Ewell, and Gordon moves to the far left. Grant orders an attack at 4.30; Meade asks for six; they settle on five.", [-100, 0], 8600, 600, "8 PM"),
    (B("05:00"), "Hancock's attack", "At five, at sunrise, Birney's and Mott's divisions advance along the Plank Road with Getty's, and Carroll's and Owen's brigades in support; Getty's report says six. Ward's brigade hits Scales's and drives it, and McGowan's falls back all the way to the Tapp farm. Wadsworth's men come down from the north into Heth's flank at Kirkland's brigade and run into Birney's right, and the Union lines tangle. 'The enemy's line was broken at all points, and he was driven in confusion through the forest for about 1½ miles,' Hancock wrote. On the turnpike Ewell attacked Sedgwick at a quarter to five, against works, and little impression is made either way. Longstreet's corps marched at half past midnight.", [1250, -700], 2200, 30, "5 AM"),
    (B("06:00"), "Poague's guns; Longstreet arrives", "Just before six Wadsworth's men come out of the trees at the north-east corner of the Tapp farm, and Poague's 12 guns drive them back into the woods. Ward's and Hays's brigades come into the clearing south of the road; Poague turns his guns on them, and Birney's lead line pauses to re-form. Lee sends to Parker's Store to ready the trains. Then Longstreet's corps comes straight up the Plank Road in a column. Kershaw's division files right, Henagan's brigade with its left on the road, and the broken divisions of Heth and Wilcox go back through its ranks; by half past six it is deployed. North of the road Field sends in Gregg's Texas Brigade from the march. Lee rides forward with it until the men turn him back.", [700, -1150], 1900, 30, "about 6 AM"),
    (B("07:00"), "Kershaw and Field strike back", "Of the Texas Brigade's 800 men only 250 come out unscathed. Benning's brigade follows and is cut up, and W. F. Perry's Alabamians form a line at the Tapp clearing. Kershaw leads a charge of his whole command and drives the enemy half a mile or more, to their temporary works. Webb has come up from the left and relieved Getty's men, who go back to the Brock Road; Getty is shot through the shoulder. At seven Hancock orders an attack on the enemy's right with Barlow's division, and only Frank's brigade goes. North of the road the Iron Brigade is stopped at a stream in a ravine. Kitching's heavy artillerymen come down from the north and the 15th Alabama, 450 men, routs them. Perry's whole brigade joins in and routs all four of Wadsworth's brigades.", [1250, -700], 2200, 30, "7 AM"),
    (B("08:50"), "The second advance", "At eight Stevenson's division of Burnside's corps reported at the junction, and Wadsworth, with about 5,000 men, was placed under Hancock. At 8.50 Birney's, Stevenson's, Mott's and Wadsworth's divisions advance again along the Plank Road with Webb's, Carroll's and Owen's brigades and become very furiously engaged. Hancock watches his left: firing toward Todd's Tavern and a report of infantry on the Brock Road, which proves to be several hundred convalescents, keep Barlow's division in place, and Brooke goes out along the road. R. H. Anderson's division comes up the Plank Road behind Longstreet. To the north Burnside's men pushed toward the Chewning farm under the fire of its guns, and an order from Grant turns them left through the woods to attack beside Hancock.", [800, -500], 3600, 60, "8:50 AM"),
    (B("10:00"), "The railroad cut", "About ten Lee's chief engineer, Maj. Gen. M. L. Smith, comes back to Longstreet: the Union left reaches only a short distance beyond the Plank Road, and the unfinished railroad runs past it, unguarded, a covered route square to the Union flank. Sorrel takes G. T. Anderson's, Mahone's and Wofford's brigades round by it; Longstreet heard later that Davis's brigade went too. They move by the flank to the railroad and form on it facing north, Anderson on the right, Mahone in the centre and Wofford on the left.", [1300, -1850], 2400, 60, "about 10 AM"),
    (B("11:00"), "The flank attack", "At eleven the three brigades come up through the woods onto the left of Hancock's line, and the Union troops are totally surprised. Frank's brigade, nearly out of ammunition, goes first: near nine it had attacked in front of McAllister's line and come back for more. Then McAllister's brigade breaks, then the rest of Mott's division, then the Vermont Brigade. By noon the attack has reached the Plank Road. After the war Hancock told Longstreet, 'You rolled me up like a wet blanket.'", [1800, -1150], 2000, 30, "11 AM"),
    (B("12:15"), "Wadsworth falls; Longstreet is shot", "About noon Wadsworth is shot from his horse leading a counter-attack north of the road; he falls into Mahone's hands and dies two days later. Carroll sees the enemy coming round the left, changes front and fights them for some twenty minutes. Longstreet rides east on the Plank Road with Kershaw and Jenkins at the head of Jenkins's brigade, to attack the Brock Road. Mahone's men, drawn up 60 yards from the road, fire a volley into the column: Jenkins is killed and Longstreet badly wounded, by his own men, less than four miles from where Jackson was shot by his own men a year before. The attack stops. No source read gives the minute; this replay puts it at half past twelve.", [1550, -650], 1500, 30, None),
    (B("14:00"), "Burnside attacks at last", "By two every Union brigade is back in the Brock Road works, earth and logs the whole length of the line with a second line behind. Leasure's brigade sweeps the front from left to right, its right 100 paces out from the works, across the Plank Road and back. North of the Tapp farm Burnside's men reached the Confederate flank about half past one, some eight hours late, and attack about two against W. F. Perry's Alabamians, entrenched across a swampy ravine. Part of the line is carried but cannot be held, and two more charges are made. E. A. Perry of the Florida brigade is wounded.", [1500, -450], 2400, 60, "about 2 PM"),
    (B("16:15"), "Lee's assault on the burning works", "Lee, now directing on the Plank Road himself, has massed his brigades two deep. At a quarter past four they come on to the edge of the abatis, less than 100 paces from Hancock's first line, and halt and fire. The front breastworks, all logs near the junction, have caught fire from the woods, and the wind drives the heat and smoke into the defenders' faces; on parts of the line they cannot fire over the parapet. After half an hour part of Mott's division and Ward's brigade give way toward Chancellorsville, and Davis's, Henagan's and G. T. Anderson's brigades go through the gap and plant their flags on the works. Dow's battery fires from the second line. Carroll moves by the left flank and then forward at the double-quick and retakes the works. By five the line is restored.", [2050, -450], 1700, 30, "4:15 PM"),
    (B("18:30"), "Gordon's flank attack", "In the morning Gordon found that the Union right rested in the woods, unprotected. Early thought the attempt unsafe, and Ewell ordered it only late in the day. Gordon's brigade forms in an open field 400 yards from the flank, Johnston's brigade on its left, and goes in nearly at sunset; the men in front are cooking and working on their entrenchments with their weapons stacked. Shaler's brigade, then Seymour's, are rolled up, and both generals are taken. Neill's brigade turns back its right and holds. In the falling dark Gordon's right regiments are thrown into confusion, and Confederates fire on their own men. Ewell claims a mile of works and 600 prisoners. Gordon wanted one hour more of daylight.", [-2350, 2550], 1900, 30, "just before sunset"),
    (B("20:00"), "Darkness and new lines", "Warren sends Crawford's division at the double-quick, and Hancock, called on between seven and eight, sends Getty's. The VI Corps falls back about a mile to a new line running north-east from the turnpike, and the Confederates hold its old works. At eight Lee writes to the Secretary of War that the enemy has been forced into his entrenched lines on the Brock Road: 'Every advance on his part, thanks to a merciful God, has been repulsed.'", [-900, 2200], 3200, 120, "8 PM"),
    (C("09:00"), "Burning woods between the armies", "Each side is entrenched; the staff ride handbook puts three-quarters of a mile of often burning woods between the armies. A skirmish line of the Vermont Brigade and a reconnaissance by Birney find that the enemy does not hold the Plank Road in force for some distance. Ramseur, extending to join Hill's left, scatters a division of the IX Corps that was entrenching and takes several hundred piled knapsacks. Early in the morning Grant decided to move by the left, to Spotsylvania; the bridges over the Rapidan come up, and the trains start at three.", [600, -300], 5200, 300, None),
    (C("20:30"), "Grant turns south", "At half past eight Warren's V Corps leaves its works and marches south down the Brock Road behind Hancock's line; Warren's journal says nine. Sedgwick follows at half past nine, east on the turnpike toward Chancellorsville. Hancock holds the works until daylight. At eleven Anderson, now leading Longstreet's corps, marches for Spotsylvania Court House, and Ewell follows at daylight. The Union return gives 17,666 killed, wounded and missing; Young counts 11,033 Confederates. Neither army has driven the other from the woods. Grant and Meade ride the Brock Road past the II Corps, and its men cheer when the column turns south.", [900, 900], 6400, 60, "8:30 PM"),
]
# Each chapter as the narrator speaks it (docs/specs/narration.md, Period scripts): a spoken documentary story in the
# grave, unhurried voice of a Civil War veteran speaking from memory, grounded in the battle's record without reciting
# every brigade roster or footnote from `text`.
# Chapters whose line waits for the line before to end, so it is not cut off (docs/specs/narration.md, The line and
# its chapter). Their title and caption wait with it; the map does not.
JOINED = set()
# Chapters whose script is cut to fit their time on screen: it may leave facts out, never add one.
BRIEF = {"Night in the woods", "Burning woods between the armies"}

NARRATION = {
    "Two armies in one wood": "In May of eighteen sixty-four, Grant's army crossed the Rapidan into the Wilderness: second-growth forest and thickets where a man could scarcely see a hundred paces in any direction. On the morning of the fifth, Lee came east to meet it on two roads, Ewell's corps on the turnpike and Hill's on the Plank Road, with Longstreet's a long march behind. Lee meant to fight in these woods.",
    "Rebel infantry on the turnpike": "Griffin's pickets sent word of Confederate infantry forming a line of battle three-quarters of a mile in front, under a large cloud of dust. About a quarter past seven, Meade ordered Warren to halt his column and attack with his whole force. Griffin's men began breastworks on the east side of Saunders Field.",
    "Hill on the Plank Road": "Ewell's corps formed at the west edge of Saunders Field, under orders from Lee not to bring on a general engagement before Longstreet came up. To the south, Hill's corps came east on the Plank Road, and a Union cavalry regiment fell back before it, fighting on foot. Crawford's division halted on a knoll where it could see Hill's column passing; when word reached Meade, he sent only one regiment to help.",
    "Getty and his staff hold the crossroads": "The Brock Road crossing joined the two halves of the Union army, and Hill's column was closing on it. Meade sent Getty's division to hold it. Getty reached the crossroads just as the Confederate skirmishers appeared, and he stood on it under fire with his staff and orderlies, until Wheaton's brigade came up at the double-quick and fired a volley. Confederate dead and wounded were found within thirty yards of the crossroads.",
    "Saunders Field": "About one, with too little support on its flanks, Griffin's division attacked across Saunders Field. South of the road, Bartlett broke the Confederate centre, and Jones was killed. North of it, a counter-attack threw Ayres back.",
    "Higgerson's field": "On Griffin's left, Wadsworth's division went forward into the thickets. In the woods its brigades lost one another: one stuck in a marsh, another drifted across the front of the next. Then Gordon's brigade struck, broke the line in front of it, and turned regiments right and left onto its flanks. Wadsworth's division went back, and a whole regiment of Pennsylvania Reserves, cut off in the woods, was taken by two companies of the Sixty-first Georgia.",
    "Works and fire; Hancock comes up": "By two, the attackers had fallen back across Saunders Field, and both sides went to work on their breastworks. The field burned. On the Plank Road, Hancock's divisions came up the Brock Road and formed on Getty's left, and they too built log works. Orders came to attack.",
    "Getty attacks Heth": "At a quarter past four, Getty went forward on both sides of the Plank Road, and met Heth's line about three hundred paces in front of the Brock Road. His men were at once very hotly engaged.",
    "Hays falls; Mott's line breaks": "Hancock sent his brigades in, one after another. At five, Hays was killed rallying his old regiment, the Sixty-third Pennsylvania. On the left, Mott's line broke and fell back \"like a rolling wave\" to the breastworks. About half past five, a Confederate colour was planted on one of Ricketts's guns, and the gun was retaken.",
    "Sedgwick against Ewell's left": "North of the turnpike, Wright's brigades came in on Griffin's right, over ground strewn with the wounded of both sides. About six, Seymour tried to swing round Ewell's flank, and found him behind log breastworks, reaching beyond his own line. The fighting there ended at dusk. Warren had sent Wadsworth's division south-east through the woods to strike Hill's left. It was late when they went.",
    "Night in the woods": "On the Plank Road, the battle raged until about eight. The woods had caught fire, and many of the wounded burned to death. Hill would not let Heth re-form and entrench his men: let them sleep.",
    "Hancock's attack": "At five, at sunrise, Hancock's divisions went forward along the Plank Road, and Wadsworth's came down from the north into Hill's flank. Hill's men gave way. \"The enemy's line was broken at all points,\" Hancock wrote, \"and he was driven in confusion through the forest for about one and a half miles.\" In the woods, though, the Union lines tangled with one another. Longstreet's corps had been on the march since half past midnight.",
    "Poague's guns; Longstreet arrives": "Just before six, Union troops came out of the trees at the Tapp farm, and Poague's twelve guns drove them back into the woods. Lee sent word to ready the trains. Then Longstreet's corps came straight up the Plank Road in a column, and Hill's broken divisions went back through its ranks. North of the road, the Texas Brigade went in from the march. Lee rode forward with it, until the men turned him back.",
    "Kershaw and Field strike back": "Of the Texas Brigade's eight hundred men, only two hundred and fifty came out unscathed. But Kershaw led a charge of his whole command and drove the Union line half a mile or more, to its temporary works. North of the road, the Fifteenth Alabama, four hundred and fifty men, routed Kitching's heavy artillerymen, and Perry's whole brigade joined in and routed all four of Wadsworth's brigades.",
    "The second advance": "At ten to nine, Hancock's divisions went forward again along the Plank Road, and became very furiously engaged. But Hancock was watching his left. Firing toward Todd's Tavern, and a report of infantry on the Brock Road, kept Barlow's whole division in place. The infantry proved to be several hundred convalescents.",
    "The railroad cut": "About ten, Lee's chief engineer came back to Longstreet. The Union left reached only a short distance beyond the Plank Road, and an unfinished railroad ran past it, unguarded: a covered route square to the Union flank. Three brigades went round by it, and formed on it facing north.",
    "The flank attack": "At eleven, the three brigades came up through the woods onto the left of Hancock's line, and the Union troops were totally surprised. Frank's brigade, nearly out of ammunition, went first; then McAllister's, then the rest of Mott's division, then the Vermont Brigade. By noon the attack had reached the Plank Road. After the war, Hancock told Longstreet, \"You rolled me up like a wet blanket.\"",
    "Wadsworth falls; Longstreet is shot": "About noon, Wadsworth was shot from his horse leading a counter-attack, and died two days later. Longstreet rode east on the Plank Road at the head of Jenkins's brigade, to strike the Brock Road. Mahone's men, drawn up sixty yards from the road, fired a volley into the column. Jenkins was killed, and Longstreet badly wounded by his own men, less than four miles from where Jackson had been shot by his own men a year before. The attack stopped.",
    "Burnside attacks at last": "By two, every Union brigade was back in the Brock Road works, earth and logs the whole length of the line. To the north, Burnside's men reached the Confederate flank about half past one, some eight hours late, and attacked across a swampy ravine. Part of the line was carried, but could not be held.",
    "Lee's assault on the burning works": "At a quarter past four, Lee, now directing on the Plank Road himself, sent his brigades against the Brock Road works. They came to the edge of the felled trees, less than a hundred paces out, and halted and fired. The log breastworks had caught fire from the woods, and the wind drove the heat and smoke into the defenders' faces; on parts of the line they could not fire over the parapet. After half an hour, part of the line gave way, and three Confederate brigades planted their flags on the works. Carroll's brigade came at the double-quick and retook them. By five, the line was restored.",
    "Gordon's flank attack": "That morning, Gordon had found that the Union right rested in the woods, unprotected. Early thought the attempt unsafe, and Ewell ordered it only late in the day. Nearly at sunset, Gordon's brigade went in. The men in front of him were cooking and working on their entrenchments, their weapons stacked. Two Union brigades were rolled up and both their generals taken, before the falling dark threw Gordon's own lines into confusion. Gordon wanted one hour more of daylight.",
    "Darkness and new lines": "The Sixth Corps fell back about a mile to a new line. At eight, Lee wrote to the Secretary of War that the Union army had been forced into its entrenched lines on the Brock Road: \"Every advance on his part, thanks to a merciful God, has been repulsed.\"",
    "Burning woods between the armies": "On the seventh, each side lay entrenched, with burning woods between them. Early that morning, Grant decided to move by the left, to Spotsylvania.",
    "Grant turns south": "At half past eight that night, Warren's corps left its works and marched south down the Brock Road. Neither army had driven the other from the woods. Lee's men marched for Spotsylvania too. As Grant and Meade rode down the Brock Road past the Second Corps, its men cheered when the column turned south.",
}
assert set(NARRATION) == {c[1] for c in CHAPTERS}, "every chapter has a narration script, and no script lacks a chapter"
assert JOINED <= set(NARRATION) and BRIEF <= set(NARRATION), "a joined or brief title that is not a chapter"
# Cues (ADR-0038): words of a chapter's line tied to the moment of the action they name, a sound, or both, in the order
# they are spoken. `at` is the words, and the cue's moment is the first of them. `t` is the time of the action, a key of
# `unit` above: while the line is read, the clock follows the voice to it. `sound` says what is heard, and `take` is the
# library take that stands in for it until Dave auditions it; a sound with no take is on the search list.
# Moved to the narrator's order, all within the recorded hours and all reconstructed (see sources): on the 5th, Wheaton's
# arrival and Kirkland's skirmishers at the crossroads; the minutes of Saunders Field after one and of Higgerson's field
# (Gordon's attack, Stone's and Cutler's going back, the 7th Reserves taken); Getty meeting Heth; Walker breaking Mott and
# Cooke's colour at the gun; Seymour's attack. On the 6th: Scales giving way at dawn; Gregg going in from the march;
# Kershaw's drive, the 15th Alabama and Wadsworth's rout; the flanking column's march and the flank attack; Jenkins's march;
# Burnside's charges; Lee's assault and Carroll's counter-charge; Seymour's rout.
def cue(at_, t=None, unit=None, state=None, sound=None, take=None):
    c = dict(at=at_, t=t, unit=unit, state=state, sound=sound, take=f"percussion/{take}.m4a" if take and "/" not in take else take)
    return {k: v for k, v in c.items() if v is not None}
CUES = {
    "Rebel infantry on the turnpike": [cue("forming a line of battle", A("07:18"), "stafford", "column"), cue("began breastworks", A("07:30"), "sweitzer", "line")],
    "Hill on the Plank Road": [cue("Hill's corps came east", A("09:20"), "kirkland", "column"),
                               cue("fell back before it", A("09:29"), "ny5cav", "skirmish", sound="Spencer carbines fired on foot, scattered", take="scatter-3")],
    "Getty and his staff hold the crossroads": [cue("Confederate skirmishers appeared", A("11:33"), "kirkland", "skirmish"),
                                                cue("Wheaton's brigade came up", A("11:35"), "wheaton", "column"),
                                                cue("fired a volley", A("11:37"), "wheaton", "firing", sound="one brigade's volley, rifle-muskets", take="common/volley-7.m4a")],
    "Saunders Field": [cue("Griffin's division attacked across", A("13:02"), "ayres", "charge"), cue("Bartlett broke the Confederate centre", A("13:05"), "bartlett", "charge"),
                       cue("Jones was killed", A("13:07:30"), "jones", "rout"), cue("a counter-attack", A("13:09"), "stafford", "charge"),
                       cue("threw Ayres back", A("13:10:30"), "ayres", "retreat")],
    "Higgerson's field": [cue("Wadsworth's division went forward", A("13:16"), "cutler", "charge"), cue("one stuck in a marsh", A("13:19"), "stone", "firing"),
                          cue("another drifted across", A("13:21"), "rice", "column"), cue("Gordon's brigade struck", A("13:26"), "gordon", "charge"),
                          cue("broke the line in front of it", A("13:28"), "stone", "rout"), cue("Wadsworth's division went back", A("13:32"), "cutler", "retreat"),
                          cue("was taken", A("13:37"), "mccandless", "rout")],
    "Works and fire; Hancock comes up": [cue("Hancock's divisions came up", A("14:52"), "carroll", "column"), cue("formed on Getty's left", A("15:02"), "brooke", "line")],
    "Getty attacks Heth": [cue("Getty went forward", A("16:16"), "eustis", "charge"), cue("met Heth's line", A("16:20"), "davis", "firing"),
                           cue("very hotly engaged", A("16:22"), "wheaton", "firing", sound="heavy musketry in the woods", take="common/volley-5.m4a")],
    "Hays falls; Mott's line breaks": [cue("Hays was killed", A("17:05"), "hays", "charge"), cue("Mott's line broke", A("17:13"), "brewster", "rout"),
                                       cue("a Confederate colour was planted", A("17:25"), "cooke", "charge"), cue("the gun was retaken", A("17:30"), "cooke", "retreat")],
    "Sedgwick against Ewell's left": [cue("Seymour tried to swing round", A("18:05"), "seymour", "charge"), cue("found him behind log breastworks", A("18:14"), "seymour", "firing")],
    "Hancock's attack": [cue("Hancock's divisions went forward", B("05:01"), "ward", "charge"), cue("Wadsworth's came down from the north", B("05:05"), "cutler", "charge"),
                         cue("Hill's men gave way", B("05:10"), "scales", "rout"), cue("was driven in confusion", B("05:16"), "kirkland", "rout")],
    "Poague's guns; Longstreet arrives": [cue("Poague's twelve guns", B("06:01"), "poague", "firing", sound="a battalion of field guns firing together", take="gun-4"),
                                          cue("drove them back into the woods", B("06:02"), "cutler", "retreat"),
                                          cue("Longstreet's corps came straight up", B("06:07"), "bryan", "column"),
                                          cue("Hill's broken divisions went back", B("06:12"), "kirkland", "rout"),
                                          cue("the Texas Brigade went in", B("06:19"), "gregg", "charge")],
    "Kershaw and Field strike back": [cue("came out unscathed", B("07:04"), "gregg", "retreat"), cue("Kershaw led a charge", B("07:06"), "henagan", "charge"),
                                      cue("drove the Union line", B("07:09"), "ward", "retreat"), cue("routed Kitching's heavy artillerymen", B("07:17"), "kitching", "rout"),
                                      cue("routed all four", B("07:23"), "cutler", "rout")],
    "The second advance": [cue("Hancock's divisions went forward again", B("08:52"), "ward", "charge"),
                           cue("very furiously engaged", B("08:56"), "humphreys", "firing", sound="two lines of battle firing in the woods", take="common/volley-4.m4a"),
                           cue("Firing toward Todd's Tavern", sound="firing far off to the south-east", take="common/volley-1.m4a"),
                           cue("a report of infantry", B("09:05"), "brooke", "column")],
    "The railroad cut": [cue("Three brigades went round", B("10:14"), "wofford", "column"), cue("formed on it facing north", B("10:21"), "wofford", "line")],
    "The flank attack": [cue("came up through the woods", B("11:01"), "ganderson", "charge"), cue("Frank's brigade", B("11:09:30"), "frank", "rout"),
                         cue("then McAllister's", B("11:13"), "mcallister", "rout"), cue("then the Vermont Brigade", B("11:18"), "lgrant", "retreat")],
    "Wadsworth falls; Longstreet is shot": [cue("was shot from his horse", sound="a single rifle shot", take="scatter-2"),
                                            cue("Longstreet rode east", B("12:19"), "jenkins", "column"),
                                            cue("fired a volley into the column", B("12:30"), "jenkins", "firing", sound="a volley at close range in the woods", take="common/volley-7.m4a"),
                                            cue("The attack stopped", B("12:34"), "jenkins", "line")],
    "Burnside attacks at last": [cue("attacked across a swampy ravine", B("14:11"), "sgriffin", "charge"), cue("could not be held", B("14:20"), "sgriffin", "retreat")],
    "Lee's assault on the burning works": [cue("sent his brigades against", B("16:17"), "mahone", "charge"),
                                           cue("halted and fired", B("16:26"), "mahone", "firing", sound="a line of battle firing at the works", take="common/volley-5.m4a"),
                                           cue("part of the line gave way", B("16:47"), "ward", "rout"), cue("three Confederate brigades planted", B("16:49"), "henagan", "charge"),
                                           cue("Carroll's brigade came", B("16:53"), "carroll", "charge"), cue("retook them", B("16:57"), "carroll", "firing")],
    "Gordon's flank attack": [cue("Gordon's brigade went in", B("18:34"), "gordon", "charge"), cue("Two Union brigades", B("18:40"), "shaler", "rout"),
                              cue("both their generals taken", B("18:44"), "seymour", "rout")],
    "Darkness and new lines": [cue("fell back about a mile", B("20:03"), "upton", "retreat")],
    "Grant turns south": [cue("left its works", C("20:32"), "cutler", "column"), cue("its men cheered", sound="the men of the Second Corps cheering the column", take="common/cheer-2.m4a")],
}
assert set(CUES) <= set(NARRATION), set(CUES) - set(NARRATION)
events = [dict(t=t, title=a, text=b, narration=NARRATION[a], **({"joined": True} if a in JOINED else {}), **({"brief": True} if a in BRIEF else {}),
               at=at_, view=v, speed=s, **({"when": w} if w else {}), **({"cues": CUES[a]} if a in CUES else {})) for t, a, b, at_, v, s, w in CHAPTERS]
for e in events:  # without `when` the card speaks the nearest hour (app.js chapterWhen), so it must be near the frame's clock
    s = sec(e["t"]) % 86400; hh = [n % 12 or 12 for n in (int(s // 3600), int(s // 3600) + 1)]; num = re.search(r"\d+", e.get("when", ""))
    assert not num or int(num[0]) in hh, (e["t"], e["when"], "the card's hour is not the frame's")
    assert "when" in e or abs(s - math.floor(s / 3600 + 0.5) * 3600) <= 15 * 60, (e["t"], e["title"], "give it a when")
    assert e["speed"] in (1, 2, 5, 10, 20, 30, 60, 120, 300, 600, 1800, 3600, 7200), (e["title"], e["speed"], "not a speed the menu offers (sim.js SPEEDS)")
    assert on_land(e["at"]), (e["title"], "a chapter framed off the map")
assert len(events) == 24 and [sec(e["t"]) for e in events] == sorted(sec(e["t"]) for e in events)

battle = dict(
    id="wilderness", name="The Wilderness", date="1864-05-05", dateText="5 to 7 May 1864", place="The Wilderness, Orange and Spotsylvania Counties, Virginia",
    origin=dict(lat=LAT0, lon=LON0), extent=2 * EDGE, start=START, end=END, sunrise="04:58", sunset="18:56", speed=60, lapse=7200, menPerDot=20,
    terrainExaggeration=2, contourInterval=5, smoke=1.2, trees=dict(density=0.0004), fields=FIELDS, wind=dict(x=0.6, y=0.1), view=dict(x=-100, y=0, width=8600),
    # Bachelder's convention, Union blue and Confederate red
    sides=dict(union=dict(name="Union (Grant, Meade)", color="#2c4f96", light="#6f8fca", dark="#16294f"),
               confederate=dict(name="Confederate (Lee)", color="#b23a2e", light="#d77a6c", dark="#5c1a14")),
    features=features, units=units, events=events,
    outcome={"result": "Neither army drove the other from the woods; on the night of 7 May Grant marched south for Spotsylvania Court House", "losses": [
        ["union", "17,666 by the return: 2,246 killed, 12,037 wounded, 3,383 missing; the II Corps 5,092, the V 5,132, the VI 5,035 and the IX 1,640. Other counts run to about 18,000. Wadsworth and Hays killed; Getty, Bartlett, Baxter and Carroll wounded; Seymour and Shaler captured. Two guns lost in Saunders Field."],
        ["confederate", "11,033 by Alfred Young's count: 1,477 killed, 7,866 wounded, 1,690 missing; other counts run from about 7,750 to 13,000. Jones and Jenkins killed and Stafford mortally wounded; Longstreet, Pegram, Benning and E. A. Perry wounded."]],
        "note": "On 30 April the Army of the Potomac had 102,869 officers and men present for duty, and Burnside's IX Corps 19,250 more; Young counts 66,140 in Lee's army. Artillery was little used on either side."},
    sources=[
        "<i>The War of the Rebellion: Official Records of the Union and Confederate Armies</i>, Series I, vol. 36, part 1 (Washington, 1891), read in the Internet Archive's text (<a href='https://archive.org/details/warofrebellion361unit' target='_blank'>warofrebellion361unit</a>): the reports of Meade, Hancock, Gibbon, Webb, Carroll, McAllister, Warren, Cutler, Upton, Getty, Seymour, Burnside, Lee, Pendleton, Longstreet, Kershaw, Ewell, Gordon and Mahone, the V Corps and Ayres itineraries, the returns of 30 April and the casualty return. Most of the clock times and every quotation.",
        "Curtis S. King, William Glenn Robertson and Steven E. Clay, <a href='https://www.govinfo.gov/content/pkg/GOVPUB-D110-PURL-LPS68398/pdf/GOVPUB-D110-PURL-LPS68398.pdf' target='_blank'><i>Staff Ride Handbook for the Overland Campaign, Virginia, 4 May to 15 June 1864</i></a> (Combat Studies Institute, 2006), Day 1 stands 2 to 10 and appendix A: one clock for both armies, which this replay follows where the reports differ.",
        "American Battlefield Trust maps by Steven Stanley, used to place the brigades and credited here: <a href='https://www.battlefields.org/learn/maps/wilderness-orange-turnpike-fight-may-5-1864' target='_blank'>Orange Turnpike Fight, May 5</a>, <a href='https://www.battlefields.org/learn/maps/wilderness-orange-turnpike-fight-may-6-1864' target='_blank'>Orange Turnpike Fight, May 6</a> and <a href='https://www.battlefields.org/learn/maps/wilderness-orange-plank-road-fight-may-6-1864-2pm-6pm' target='_blank'>Orange Plank Road Fight, May 6, 2:00 to 6:00 pm</a>, read by eye to about 100 to 150 m; and the Trust's <a href='https://www.battlefields.org/learn/civil-war/battles/wilderness' target='_blank'>Wilderness</a> page.",
        "National Park Service, Fredericksburg and Spotsylvania National Military Park: <a href='https://www.nps.gov/frsp/learn/historyculture/wildspot.htm' target='_blank'>History of the Battle of the Wilderness</a> and the <a href='https://www.nps.gov/frsp/planyourvisit/upload/Gordon-s-Attack-Trail-Guide-2.pdf' target='_blank'>Gordon's Flank Attack Trail</a> guide.",
        "Wikipedia, 'Battle of the Wilderness' and its Union and Confederate orders of battle (read 29 November 2026): the Confederate brigade strengths and losses, which are Alfred Young's (<i>Lee's Army during the Overland Campaign</i>, 2013), and some clock times after Rhea. Rhea's <i>The Battle of the Wilderness</i>, Steere, Priest and Humphreys were not consulted.",
        "Emerging Civil War, 'The Wounding of James Longstreet: Part One' (6 May 2014): less than four miles from where Jackson was shot.",
        "Terrain: USGS 3DEP elevation at 10 m, sampled to 22.5 m. Roads, the unfinished railroad bed, the streams and the park's markers from OpenStreetMap (ODbL). Sunrise and sunset from the NOAA solar formulae, local mean time; the moon was new on 6 May.",
        "What is reconstructed: the Union brigade strengths are estimates, each corps's infantry present for duty on 30 April shared out by regiments, and the gun units' men are estimates too; losses are spread across each brigade's fights. Hays's, McAllister's, Brewster's, Ayres's, Seymour's and Morris's brigades lose what the return gives them, and Webb's about 300; Birney's, Mott's and Griffin's divisions and the II and V Corps lose the return's totals, shared among their other brigades in proportion to estimates; every other brigade's loss is an estimate, and Morris's is put in the fight of the 6th at dawn. The eleven clearings are boxes from the anchors and the maps. The Parker's Store road, the Culpeper Mine Road and the 1864 Germanna Plank Road south-east of the tavern are placed within 100 to 400 m. No map was found for the Plank Road on the 5th, the dawn attack of the 6th or the flank attack, so those places come from the reports' distances, within 200 to 300 m; so do Wilcox's brigades on the 5th, the route of the flanking column and Wadsworth's march. The hour of Longstreet's wounding is not recorded and is put at 12:30. Longstreet's and Field's brigades are drawn coming up from Parker's Store at a fast pace, to reach the Tapp farm about six. Only Wheaton's and Eustis's brigades of Getty's division go north after Gordon's attack, since the Vermont Brigade was on the Plank Road on the 7th. When Burnside's four brigades went back to their works on the line of the Federal Line Trail is not recorded; they go after dark on the 6th. The order of the V Corps on its night march is not recorded. Lake of the Woods and the Lake Wilderness ponds, which are modern, show as level ground. Stuart's and Sheridan's cavalry, Ferrero's division and Longstreet's artillery are off the map.",
    ],
)
json.dump(battle, open(HERE + "battle.json", "w"), indent=1)
print(len(units), "units,", len(events), "events,", len(features), "features,", len(FIELDS), "fields,",
      sum(u["strength"] for u in units if u["side"] == "union"), "Union,", sum(u["strength"] for u in units if u["side"] == "confederate"), "Confederate")
# Which units each chapter's frame holds at its moment, so a caption never names a unit the camera leaves out.
def where(u, t):
    ks = [k for k in u["keys"] if sec(k["t"]) <= sec(t)]
    if not ks or next((k["state"] for k in reversed(ks) if "state" in k), None) == "hidden": return None
    k = ks[-1]; nxt = [k2 for k2 in u["keys"] if sec(k2["t"]) > sec(t)]
    if nxt and (k["x"], k["y"]) != (nxt[0]["x"], nxt[0]["y"]):
        f = (sec(t) - sec(k["t"])) / (sec(nxt[0]["t"]) - sec(k["t"])); return (k["x"] + f * (nxt[0]["x"] - k["x"]), k["y"] + f * (nxt[0]["y"] - k["y"]))
    return (k["x"], k["y"])
for e in events:
    r = e["view"] / 2; inside_ = [u["id"] for u in units if (p := where(u, e["t"])) and abs(p[0] - e["at"][0]) <= r and abs(p[1] - e["at"][1]) <= r]
    print(f"{e['t']} {e['title']}: {' '.join(inside_)}")
