# Builds battles/sainte-mere-eglise/battle.json and the 1944 flood in terrain.json. Run from the repo root:
# python3 battles/sainte-mere-eglise/make.py
# Local metres from 49.4050N 1.3480W (x east, y north), between Ste-Mère-Église and La Fière. The 15 km square holds the
# 82nd Airborne Division's three drop zones (O, T, N) and both glider zones it used (O, W), Ste-Mère-Église (2278,403),
# Neuville-au-Plain, the La Fière bridge (-1165,-446) and causeway, Cauquigny, Amfreville, Hill 30, Chef-du-Pont and its
# causeway, Turqueville and Les Forges. Utah Beach, the 101st's zones, Montebourg and Graignes are off the map. Every place
# is kept in latitude and longitude and converted once; anchors are the research note's (issue #87), OpenStreetMap points,
# and every place it gives at 200 m or worse is labelled "about here". Clock times are British Double Summer Time (GMT+2),
# the clock Warren, Harrison and the division's records use; the German times are taken as the American sources print them.
import json, math, re, datetime as dt
HERE = "battles/sainte-mere-eglise/"
LAT0, LON0 = 49.4050, -1.3480
KX, KY = 111320 * math.cos(math.radians(LAT0)), 111320  # tools/fetch_terrain.py's metres per degree
def M(lat, lon): return (round((lon - LON0) * KX), round((lat - LAT0) * KY))
def ll(*pts): return [M(*p) for p in pts]
HALF_EXTENT = 7500

# ---- terrain: the Merderet flood the surface model does not have ----
# The Germans closed the La Barquette lock and flooded the Merderet and Douve bottoms; the modern surface model shows the
# valley floor dry. As the note draws it: every cell at or below 2.5 m joined through its four neighbours to the Merderet
# below La Fière bridge is flood, set to 2.0 m under a water level of 2.5 (the level that makes the La Fière causeway the
# 500 yards the sources give). The two low areas behind Utah at the north-east corner are flooded the same way. Every
# other cell at or below 2.5 m is raised to 2.6, so ponds and wet fields stay land. Then what stood above the 1944 water is
# burned in at 3.5 m, one cell wide: the La Fière causeway, the Chef-du-Pont causeway and the railway embankment, and the
# ground within 40 m of La Fière manor and the bridge's east end. The surface model's heights of the changed cells are kept
# in terrain.json under "dsm", so a rerun starts again from them.
WATER, FLOOD, DRY, BANK = 2.5, 2.0, 2.6, 3.5
T = json.load(open(HERE + "terrain.json"))
COLS, SP = T["cols"], T["spacing"]; HALF = COLS * SP / 2
assert HALF == HALF_EXTENT, "terrain.json is not the battle's extent"
for i, v in T.pop("dsm", []): T["z"][i] = v
DSM = list(T["z"])
def cell(x, y): return int((HALF - y) / SP) * COLS + int((x + HALF) / SP)
def centre(i): r, c = divmod(i, COLS); return (c * SP - HALF + SP / 2, HALF - r * SP - SP / 2)
flood = set()
for seed in (M(49.4020, -1.3655), M(49.462, -1.252), M(49.400, -1.249)):
    st = [cell(*seed)]
    while st:
        i = st.pop()
        if i in flood or DSM[i] > WATER: continue
        flood.add(i); r, c = divmod(i, COLS)
        st += [rr * COLS + cc for rr, cc in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)) if 0 <= rr < COLS and 0 <= cc < COLS]
Z = [FLOOD if i in flood else (DRY if v <= WATER else v) for i, v in enumerate(DSM)]
def burn(pts, step=10):
    for a, b in zip(pts, pts[1:]):
        n = max(1, int(math.dist(a, b) / step))
        for k in range(n + 1):
            x, y = a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n
            if max(abs(x), abs(y)) < HALF: i = cell(x, y); Z[i] = max(Z[i], BANK)
def raise_round(p, r=40):
    for i in range(len(Z)):
        if math.dist(centre(i), p) <= r + SP / 2 and Z[i] <= WATER: Z[i] = BANK

# ---- places (WGS84): the research note's anchor table ----
PLACES = {
    'sme': (49.40862, -1.31655), 'mairie': (49.40987, -1.31802), 'bridge': (49.40099, -1.36408), 'manor': (49.40049, -1.36445),
    'iron_mike': (49.40148, -1.36298), 'cauquigny': (49.40280, -1.37035), 'cw_west': (49.40165, -1.37040), 'rail_x': (49.40463, -1.35252),
    'deglopper': (49.40196, -1.37596), 'motey': (49.40773, -1.38218), 'amfreville': (49.41026, -1.39186), 'orchard': (49.41274, -1.37785),
    'grey_castle': (49.41530, -1.38422), 'landes': (49.41212, -1.40648), 'gueutteville': (49.39167, -1.38422), 'hill30': (49.38700, -1.36800),
    'cdp': (49.38502, -1.34150), 'cdp_bridge': (49.37667, -1.35413), 'cdp_west': (49.36914, -1.37747), 'cdp_rail': (49.38136, -1.34295),
    'isle_marie': (49.36819, -1.35930), 'filiolet': (49.37908, -1.36812), 'le_port': (49.36692, -1.34063), 'carquebut': (49.37203, -1.32879),
    'picauville': (49.37874, -1.40388), 'bernaville': (49.38949, -1.40462), 'falley': (49.39700, -1.40200), 'etienville': (49.37718, -1.43533),
    'neuville': (49.42942, -1.33063), 'turnbull': (49.42963, -1.33002), 'baudienville': (49.42883, -1.30388), 'fauville': (49.39697, -1.31201),
    'forges': (49.38081, -1.29864), 'ecoq': (49.40162, -1.29253), 'turqueville': (49.40714, -1.27874), 'fresville': (49.43842, -1.35570),
    'gourbesville': (49.42097, -1.41004), 'le_ham': (49.45019, -1.41730), 'emondeville': (49.45872, -1.34249), 'azeville': (49.45911, -1.31349),
    'magneville': (49.45020, -1.37002), 'beuzeville': (49.35641, -1.37454), 'liesville': (49.35477, -1.33634), 'houesville': (49.35101, -1.28738),
    'dz_o': (49.41350, -1.33530), 'dz_t': (49.42050, -1.38900), 'dz_n': (49.39400, -1.40200), 'lz_w': (49.38260, -1.30000),
}
P = {k: M(*v) for k, v in PLACES.items()}
def off(p, dx, dy): return (p[0] + dx, p[1] + dy)

# ---- roads and the railway: OpenStreetMap (ODbL), fetched 26 November 2026, routed between the note's anchors ----
# The N13 is the 1944 road through the square (today's D974); the modern N13 bypasses the town to the east. North of
# Neuville the modern N13 follows the old line.
N13 = ll((49.33739, -1.27263), (49.34343, -1.27454), (49.36190, -1.27949), (49.36380, -1.28023), (49.36767, -1.28281), (49.37072, -1.28669),
         (49.37333, -1.28998), (49.37567, -1.29240), (49.38032, -1.29601), (49.38391, -1.29873), (49.39553, -1.30738), (49.39895, -1.31021),
         (49.40176, -1.31232), (49.40318, -1.31037), (49.40565, -1.31074), (49.40725, -1.31261), (49.40819, -1.31225), (49.40939, -1.31475),
         (49.40900, -1.31700), (49.40969, -1.31855), (49.41218, -1.32048), (49.41367, -1.32162), (49.41973, -1.32588), (49.42521, -1.32952),
         (49.42640, -1.33150), (49.43740, -1.34000), (49.45777, -1.35548), (49.46513, -1.35966), (49.47209, -1.36648))
# The D15 west from the square: over the railway, La Fière bridge and causeway to Cauquigny, then south-west past the
# DeGlopper stele and Gueutteville to Picauville.
D15 = ll((49.40862, -1.31655), (49.40895, -1.31769), (49.40759, -1.32189), (49.40750, -1.32569), (49.40631, -1.33243), (49.40614, -1.33583),
         (49.40566, -1.33835), (49.40538, -1.34648), (49.40463, -1.35252), (49.40459, -1.35375), (49.40329, -1.35740), (49.40134, -1.36027),
         (49.40099, -1.36408), (49.40124, -1.36569), (49.40165, -1.37040), (49.40280, -1.37035), (49.40295, -1.37213), (49.40196, -1.37596),
         (49.39975, -1.37900), (49.39764, -1.38097), (49.39470, -1.38148), (49.39272, -1.38303), (49.39167, -1.38422), (49.39040, -1.39037),
         (49.38709, -1.39615), (49.38271, -1.39888), (49.38085, -1.39905), (49.37948, -1.40031), (49.37735, -1.40337), (49.37874, -1.40388))
AMF_RD = ll((49.40295, -1.37213), (49.40478, -1.38009), (49.40508, -1.38654), (49.40787, -1.39128), (49.40963, -1.39127), (49.41026, -1.39186))
MOTEY_RD = ll((49.40508, -1.38601), (49.40661, -1.38311), (49.40773, -1.38218))
D70 = ll((49.38081, -1.29864), (49.38108, -1.30119), (49.38087, -1.30839), (49.38134, -1.31137), (49.38138, -1.31402), (49.38310, -1.32265),
         (49.38245, -1.32984), (49.38243, -1.33437), (49.38312, -1.33923), (49.38421, -1.34279), (49.38323, -1.34482), (49.37667, -1.35413),
         (49.37588, -1.35524), (49.37442, -1.35644), (49.37202, -1.35840), (49.37142, -1.35934), (49.37072, -1.36242), (49.37018, -1.36416),
         (49.36904, -1.36627), (49.36728, -1.36830), (49.36764, -1.37213), (49.36831, -1.37471), (49.36914, -1.37747), (49.36980, -1.38305),
         (49.37084, -1.38626), (49.37125, -1.39248), (49.37204, -1.39661), (49.37285, -1.39817), (49.37426, -1.40313), (49.37539, -1.40510),
         (49.37735, -1.40337), (49.37874, -1.40388))
D70_EAST = [P['forges'], M(49.37900, -1.27000), (HALF_EXTENT - 20, -2900)]  # toward Utah, beyond the east edge [INF]
FRESVILLE_RD = ll((49.40463, -1.35252), (49.40503, -1.34863), (49.40646, -1.35113), (49.40752, -1.35423), (49.40827, -1.35447), (49.40979, -1.35350),
                  (49.41170, -1.35111), (49.41359, -1.34695), (49.41550, -1.34570), (49.41901, -1.34024), (49.42025, -1.33745), (49.42292, -1.33438),
                  (49.42428, -1.33208), (49.42593, -1.33143), (49.43703, -1.33995), (49.43693, -1.34430), (49.43836, -1.34823), (49.43931, -1.35604))
SME_CDP = ll((49.40862, -1.31655), (49.40441, -1.31835), (49.40273, -1.31842), (49.40098, -1.32015), (49.40042, -1.32121), (49.39990, -1.32350),
             (49.39795, -1.32668), (49.39645, -1.33025), (49.39224, -1.33382), (49.38913, -1.33797), (49.38711, -1.33905), (49.38502, -1.34150))
CDP_CARQ = ll((49.38421, -1.34279), (49.38312, -1.33923), (49.38280, -1.33666), (49.38130, -1.33625), (49.37900, -1.33444), (49.37664, -1.33089),
              (49.37389, -1.32795), (49.37203, -1.32879))
SME_TURQ = ll((49.40176, -1.31232), (49.40349, -1.30923), (49.40250, -1.30598), (49.40258, -1.30093), (49.40614, -1.29563), (49.40845, -1.29099),
              (49.40663, -1.28766), (49.40610, -1.28179), (49.40714, -1.27874))
ECOQ_RD = ll((49.40285, -1.29687), (49.40113, -1.29241), (49.40162, -1.29253))
AMF_GOURB = ll((49.41026, -1.39186), (49.41218, -1.39437), (49.41388, -1.39495), (49.41701, -1.40000), (49.41866, -1.40494), (49.42004, -1.40855),
               (49.42097, -1.41004), (49.42246, -1.40705), (49.42633, -1.40139), (49.42941, -1.39693), (49.43269, -1.39313), (49.43429, -1.38846),
               (49.43494, -1.38101), (49.44040, -1.38823), (49.44356, -1.38952), (49.44464, -1.39496), (49.44649, -1.40476), (49.44894, -1.41102),
               (49.45019, -1.41730))
AMF_LANDES = ll((49.41388, -1.39495), (49.41623, -1.39876), (49.41302, -1.40414), (49.41212, -1.40648))
PICA_AMF = ll((49.37874, -1.40388), (49.37925, -1.40969), (49.38230, -1.40933), (49.38636, -1.40510), (49.38949, -1.40462), (49.39094, -1.41134),
              (49.39389, -1.41687), (49.39673, -1.41968), (49.39845, -1.41378), (49.40228, -1.40260), (49.40410, -1.39826), (49.40725, -1.39159),
              (49.41026, -1.39186))
NEUV_BAUD = ll((49.42942, -1.33063), (49.42762, -1.32621), (49.42648, -1.32181), (49.42570, -1.31449), (49.42553, -1.31080), (49.42883, -1.30388))
EMOND_RD = ll((49.42942, -1.33063), (49.43201, -1.32708), (49.43494, -1.32088), (49.43849, -1.32417), (49.44234, -1.32470), (49.44553, -1.32027),
              (49.44694, -1.31703), (49.45135, -1.32571), (49.45540, -1.33203), (49.45643, -1.33737), (49.45872, -1.34249))
# The Carentan-Cherbourg railway (OpenStreetMap line 366000), on its embankment through the marsh north of La Fière and
# over the Merderet on bridges at Chef-du-Pont; the D15 crosses it at the bridge east of La Fière.
RAIL = ll((49.33760, -1.30000), (49.34670, -1.30980), (49.35350, -1.31930), (49.36320, -1.33180), (49.37340, -1.33950), (49.37630, -1.34090),
          (49.37960, -1.34220), (49.38360, -1.34380), (49.39500, -1.34850), (49.40463, -1.35252), (49.41250, -1.35900), (49.42340, -1.36970),
          (49.42800, -1.37410), (49.43530, -1.38120), (49.44540, -1.39100), (49.45240, -1.39780), (49.46240, -1.41210), (49.46590, -1.42450),
          (49.47040, -1.44080), (49.47180, -1.44700))
LAFIERE_CW = [P['bridge'], M(49.40124, -1.36569), P['cw_west']]
CDP_CW = D70[D70.index(P['cdp_bridge']):D70.index(P['cdp_west']) + 1]
burn(LAFIERE_CW); burn(CDP_CW); burn(RAIL)
raise_round(P['manor']); raise_round(P['iron_mike'])
T["z"] = Z; T["dsm"] = [[i, DSM[i]] for i in range(len(Z)) if Z[i] != DSM[i]]
json.dump(T, open(HERE + "terrain.json", "w"), separators=(",", ":"))
def z(x, y):
    c, r = int((x + HALF) / SP), int((HALF - y) / SP)
    return T["z"][r * COLS + c] if 0 <= c < COLS and 0 <= r < COLS else None
def on_land(p): return z(*p) is not None and z(*p) > WATER
CW_WIDTH = round(math.dist(P['bridge'], P['cw_west']))  # the open causeway, bridge to the west end

# ---- the clock: 6 to 9 June 1944, British Double Summer Time ----
UTC = dt.timezone.utc
T0 = dt.datetime(1944, 6, 6, tzinfo=UTC)
def D(day, hm): return f"1944-06-{day:02d} {hm}"
def sec(t): return (dt.datetime.strptime(t, "%Y-%m-%d %H:%M:%S" if t.count(":") == 2 else "%Y-%m-%d %H:%M").replace(tzinfo=UTC) - T0).total_seconds()
def fmt(s): s = round(s); return (T0 + dt.timedelta(seconds=s)).strftime("%Y-%m-%d %H:%M" + (":%S" if s % 60 else ""))
def plus(t, mins): return fmt(sec(t) + mins * 60)
START, END = D(6, "01:00"), D(9, "22:00")

# ---- zones, woods and fields ----
def oval(c, w, h, n=16): return [(round(c[0] + w * math.cos(2 * math.pi * k / n)), round(c[1] + h * math.sin(2 * math.pi * k / n))) for k in range(n)]
def poly(*pts): return ll(*pts)
DZ_O = oval(P['dz_o'], 800, 400)  # "an oval about a mile long from west to east and half a mile wide" (Warren)
LZ_W = oval(P['lz_w'], 915, 1280)  # 2,800 yards north-south, over 2,000 east-west, astride the N13
LZ_O_NE = [off(P['dz_o'], -800, -300), off(P['dz_o'], 600, -500), off(P['dz_o'], 2600, 1500), off(P['dz_o'], 2300, 2400), off(P['dz_o'], 300, 600)]
ZONES = {
    'Z-505': poly((49.438, -1.354), (49.438, -1.320), (49.425, -1.300), (49.398, -1.298), (49.386, -1.322), (49.386, -1.343), (49.398, -1.352), (49.412, -1.357)),
    'Z-MARSH': poly((49.432, -1.392), (49.436, -1.360), (49.418, -1.351), (49.405, -1.356), (49.403, -1.374), (49.412, -1.392), (49.422, -1.400)),
    'Z-507W': poly((49.428, -1.422), (49.428, -1.395), (49.406, -1.392), (49.400, -1.412), (49.410, -1.428)),
    'Z-508W': poly((49.405, -1.420), (49.405, -1.385), (49.386, -1.364), (49.376, -1.385), (49.378, -1.425)),
    'PF-O': oval(P['dz_o'], 400, 250), 'PF-T': oval(off(P['dz_t'], 0, 0), 350, 250),
    'PF-N': oval(off(P['dz_n'], 1140, -1140), 350, 250),  # "over a mile southeast of the zone"
    'LZ-O': DZ_O, 'LZ-O-NE': LZ_O_NE, 'LZ-W': LZ_W,
}
TOWNS = {k: oval(P[k], r, r * 0.8, 10) for k, r in (('sme', 450), ('cdp', 250), ('picauville', 350), ('amfreville', 250), ('neuville', 200), ('carquebut', 200), ('turqueville', 200))}
FIELDS = [DZ_O, LZ_W, oval(P['dz_t'], 800, 400), oval(P['dz_n'], 800, 400)]

# ---- features ----
def label(name, p, dx=0, dy=0, **kw): return dict(name=name, at=[p[0] + dx, p[1] + dy], **kw)
def rd(pts, name="", at=None, rot=0, **kw): return dict(type="road", name=name, pts=[list(p) for p in pts], **({"at": list(at), "rot": rot} if at else {}), **kw)
features = [
    rd(N13, "N13, to Cherbourg", off(P['neuville'], 600, 1200), -38), rd(D15, "D15"), rd(AMF_RD), rd(MOTEY_RD), rd(D70, "D70"), rd(D70_EAST),
    rd(FRESVILLE_RD), rd(SME_CDP), rd(CDP_CARQ), rd(SME_TURQ), rd(ECOQ_RD), rd(AMF_GOURB), rd(AMF_LANDES), rd(PICA_AMF), rd(NEUV_BAUD), rd(EMOND_RD),
    rd(RAIL, "railway, Carentan to Cherbourg", off(P['rail_x'], 900, 1100), -42),
    label("STE-MÈRE-ÉGLISE", P['sme'], dy=330), label("Neuville-au-Plain", P['neuville'], dx=-80, dy=200), label("Fauville", P['fauville'], dx=250, dy=-80),
    label("Les Forges", P['forges'], dx=330), label("Écoquenéauville", P['ecoq'], dy=-150), label("Turqueville", P['turqueville'], dy=150),
    label("Chef-du-Pont", P['cdp'], dx=380, dy=60), label("Carquebut", P['carquebut'], dy=-140), label("Le Port (about here)", P['le_port'], dy=140),
    label("La Fière", P['iron_mike'], dx=230, dy=120), label("La Fière manor", P['manor'], dx=300, dy=-40), label("Cauquigny", P['cauquigny'], dx=-150, dy=120),
    label("Le Motey (about here)", P['motey'], dy=130), label("Amfreville", P['amfreville'], dy=150), label("Les Landes (about here)", P['landes'], dy=-140),
    label("Gueutteville", P['gueutteville'], dx=-250), label("Hill 30 (about here)", P['hill30'], dy=-130), label("Picauville", P['picauville'], dy=-160),
    label("Château de Bernaville", P['bernaville'], dx=-150, dy=110), label("Fresville", P['fresville'], dy=150), label("Le Ham", P['le_ham'], dy=150),
    label("Émondeville", P['emondeville'], dy=150), label("Beuzeville-la-Bastille", P['beuzeville'], dy=-150), label("L'Isle Marie", P['isle_marie'], dy=-120),
    label("Timmes's orchard (about here)", P['orchard'], dy=140), label("Grey Castle (perhaps; about here)", P['grey_castle'], dx=-150, dy=130),
    label("Baudienville", P['baudienville'], dy=140), label("Étienville", P['etienville'], dy=-140), label("Azeville", P['azeville'], dy=-150),
    label("the Merderet", off(P['bridge'], 1050, 2500), rot=-60), label("the Douve", (1400, -5900)),
    label("Falley killed (about here)", P['falley'], dx=-200, dy=-100, **{"from": D(6, "04:05")}),
    label("DZ O (about here)", P['dz_o'], dy=-480, until=D(7, "23:59")), label("DZ T (about here)", P['dz_t'], dx=150, dy=480, until=D(7, "23:59")),
    label("DZ N (about here)", P['dz_n'], dy=480, until=D(7, "23:59")), label("LZ W (about here)", P['lz_w'], dx=-450, dy=600, until=D(7, "23:59")),
]
bad = [(f.get("name"), f["at"]) for f in features if "at" in f and not (on_land(f["at"]) and max(map(abs, f["at"])) < HALF_EXTENT - 100)]
assert not bad, (bad, "a label off the map or in the flood")
bad = [(k, P[k]) for k in ('sme', 'bridge', 'manor', 'iron_mike', 'cauquigny', 'cw_west', 'cdp_bridge', 'cdp_west', 'orchard', 'hill30', 'motey', 'rail_x') if not on_land(P[k])]
assert not bad, (bad, "an anchor in the flood")

# ---- order of battle: (id, side, short, name, commander, type, strength, extra) ----
# A unit that came down by parachute or glider starts hidden at the strength it had when it formed (ADR-0011), so no man
# who was only scattered is drawn as fallen; men who joined it later are a rise in its strength where and when the
# sources record them joining, not a second unit in the drop. Strengths are the note's (§3.6, §2).
LOOSE = dict(loose=True)
OOB = [
    # 82nd Airborne Division, the parachute echelon
    ("pf_o", "american", "PF DZ O", "The 505th's pathfinder team on DZ O, three planes", "", "infantry", 40, LOOSE),
    ("pf_n", "american", "PF DZ N", "The 508th's pathfinder team, three planes; landed over a mile south-east of DZ N", "", "infantry", 40, LOOSE),
    ("pf_t", "american", "PF DZ T", "The 507th's pathfinder team on DZ T, three planes; they dared not show their lights", "", "infantry", 40, LOOSE),
    ("v2", "american", "2/505", "2nd Battalion, 505th Parachute Infantry, as formed at 4:10 (350 men by Krause's count at ten)", "Lt. Col. B. Vandervoort (broken leg)", "infantry", 358, LOOSE),
    ("turnbull", "american", "3/D/505", "Lt. Turnbull's platoon of D Company, 505th: 42 men", "Lt. Turnbull", "infantry", 42, LOOSE),
    ("v3", "american", "3/505", "3rd Battalion, 505th Parachute Infantry: 180 men at the move on the town, 360 by 9:30", "Lt. Col. E. C. Krause (wounded)", "infantry", 180, LOOSE),
    ("a505", "american", "A/505", "A Company, 505th Parachute Infantry, at La Fière bridge: about 90 percent of its 147 men", "Lt. J. Dolan", "infantry", 130, LOOSE),
    ("v1", "american", "1/505", "1st Battalion, 505th Parachute Infantry, B, C and HQ Companies", "Maj. F. A. Kellam (killed 6 June), then Lt. Col. M. Alexander", "infantry", 150, LOOSE),
    ("cp", "american", "82 CP", "The 82nd Airborne Division's and the 505th's command posts", "Maj. Gen. M. B. Ridgway; Col. W. E. Ekman", "infantry", 54, LOOSE),
    ("maloney", "american", "507 (Maloney)", "507th Parachute Infantry with Lt. Col. Maloney, of Gavin's group on the railway embankment", "Lt. Col. A. Maloney", "infantry", 75, LOOSE),
    ("ostberg", "american", "507 (Ostberg, Rae)", "507th Parachute Infantry with Lt. Col. Ostberg, of Gavin's group; from 7 June Capt. Rae's company", "Lt. Col. E. J. Ostberg; Capt. Rae", "infantry", 41, LOOSE),
    ("creek", "american", "507 (Creek)", "507th Parachute Infantry: the platoon left at Chef-du-Pont", "Capt. R. E. Creek", "infantry", 34, LOOSE),
    ("g507", "american", "G/507", "G Company, 507th Parachute Infantry", "Capt. F. V. Schwartzwalder", "infantry", 45, LOOSE),
    ("timmes", "american", "2/507 (Timmes)", "2nd Battalion, 507th Parachute Infantry: Timmes's group in the orchard", "Lt. Col. C. J. Timmes", "infantry", 40, LOOSE),
    ("levy", "american", "Levy", "Lt. Levy's party, 507th Parachute Infantry, at Cauquigny", "Lt. Levy", "infantry", 30, LOOSE),
    ("millett", "american", "507 (Millett)", "507th Parachute Infantry with its colonel, west of Amfreville", "Col. G. V. Millett Jr. (captured 9 June)", "infantry", 75, LOOSE),
    ("lindquist", "american", "508 (Lindquist)", "508th Parachute Infantry with its colonel, down the railway", "Col. R. E. Lindquist", "infantry", 100, LOOSE),
    ("b508", "american", "B/508", "B Company, 508th Parachute Infantry", "", "infantry", 80, LOOSE),
    ("shanley", "american", "2/508 (Shanley)", "2nd Battalion, 508th Parachute Infantry: Shanley's group, on Hill 30 from the night of 6 June", "Lt. Col. T. J. B. Shanley", "infantry", 35, LOOSE),
    ("warren", "american", "1/508 (Warren)", "1st Battalion, 508th Parachute Infantry: Warren's group", "Maj. S. Warren", "infantry", 45, LOOSE),
    ("brannen", "american", "Brannen", "Lt. M. Brannen's party, HQ Company 3/508", "Lt. M. Brannen", "infantry", 12, LOOSE),
    # glider and seaborne echelons
    ("aa_ab", "american", "80 AA A, B", "80th Airborne Anti-Aircraft Battalion, A and B Batteries: 57-mm anti-tank guns, by glider", "", "artillery", 194, dict(guns=10)),
    ("aa_c", "american", "80 AA C", "80th Airborne Anti-Aircraft Battalion, C Battery: 57-mm anti-tank guns, by glider", "", "artillery", 120, dict(guns=8)),
    ("fa319", "american", "319 GFA", "319th Glider Field Artillery Battalion: 75-mm howitzers", "", "artillery", 350, dict(guns=12)),
    ("fa320", "american", "320 GFA", "320th Glider Field Artillery Battalion: 105-mm howitzers", "", "artillery", 350, dict(guns=10)),
    ("raff", "american", "Howell Force", "Col. Raff's Howell Force: 90 riflemen of the 325th Glider Infantry landed over Utah", "Col. E. D. Raff", "infantry", 90, {}),
    ("raff_tk", "american", "C/746 Tk", "C Company, 746th Tank Battalion, with Howell Force", "", "armor", 15, {}),
    ("gir_hq", "american", "325 GIR HQ", "325th Glider Infantry Regiment, headquarters and its troops", "Col. H. L. Lewis", "infantry", 300, LOOSE),
    ("g1_325", "american", "1/325", "1st Battalion, 325th Glider Infantry, landed near Ste-Marie-du-Mont, off the map", "Lt. Col. Boyd; Maj. T. H. Sanford", "infantry", 600, {}),
    ("g2_325", "american", "2/325", "2nd Battalion, 325th Glider Infantry", "Lt. Col. Swenson", "infantry", 690, {}),
    ("g3_325", "american", "3/325", "3rd Battalion, 325th Glider Infantry (the former 2nd Battalion, 401st), less G Company", "Lt. Col. C. Carrell (relieved 9 June), then Gardner", "infantry", 542, {}),
    ("g325g", "american", "G/325", "G Company, 3rd Battalion, 325th Glider Infantry", "Capt. J. B. Sauls", "infantry", 148, {}),
    # US 4th Infantry Division, from Utah Beach
    ("i8", "american", "1/8 Inf", "1st Battalion, 8th Infantry, 4th Division", "", "infantry", 800, {}),
    ("ii8", "american", "2/8 Inf", "2nd Battalion, 8th Infantry, 4th Division", "", "infantry", 800, {}),
    ("iii8", "american", "3/8 Inf", "3rd Battalion, 8th Infantry, 4th Division", "", "infantry", 800, {}),
    ("hupfer", "american", "746 Tk Bn", "746th Tank Battalion, Hupfer's task force; Lt. H. Payne's tanks in the lead", "Lt. Col. Hupfer", "armor", 20, {}),
    # Germans: the 91st Luftlande-Division (Falley), the 709th Division's units north of the town, and Seventh Army's
    # Sturm-Bataillon. No source read gives the grenadier battalions' strengths; they are drawn at 700.
    ("garrison", "german", "Garrison", "The German garrison of Ste-Mère-Église (unit not recorded): the thirty taken and ten killed", "", "infantry", 40, {}),
    ("battery", "german", "AR 191 bty", "A battery of Artillerie-Regiment 191, emplaced south of the town", "Oberstleutnant H. Kiewitt (regiment)", "artillery", 80, dict(guns=4)),
    ("ost795", "german", "Ost-Btl 795", "Ost-Bataillon 795 (Georgian) at Turqueville", "Hauptmann Stiller", "infantry", 174, {}),
    ("ost795e", "german", "795 (Fauville)", "Ost-Bataillon 795's companies on the Fauville-Écoquenéauville ridge, and the salient's other troops", "", "infantry", 226, {}),
    ("lafiere", "german", "La Fière Germans", "Germans holding La Fière manor and the houses east of the bridge (unit not recorded; drawn as 30)", "", "infantry", 30, {}),
    ("cdp_g", "german", "Chef-du-Pont Germans", "Germans holding the Chef-du-Pont bridge (unit not recorded; drawn as 40)", "", "infantry", 40, {}),
    ("carq", "german", "Carquebut Germans", "The German troops at Carquebut (unit not recorded): the 135 taken and 15 killed", "", "infantry", 150, {}),
    ("g1057a", "german", "GR 1057", "Grenadier-Regiment 1057, the battalion at Cauquigny and Le Motey", "Oberst S. von Saldern (regiment)", "infantry", 700, {}),
    ("g1057b", "german", "GR 1057", "Grenadier-Regiment 1057, the battalion against Shanley and Hill 30", "Oberst S. von Saldern (regiment)", "infantry", 700, {}),
    ("g1057c", "german", "GR 1057", "Grenadier-Regiment 1057, the battalion round Amfreville", "Oberst S. von Saldern (regiment)", "infantry", 700, {}),
    ("pz100", "german", "Pz-Abt 100", "Panzer-Ersatz- und Ausbildungs-Abteilung 100: captured French light tanks", "Major Bardtenschlager", "armor", 8, {}),
    ("i1058", "german", "I./1058", "I. Bataillon, Grenadier-Regiment 1058", "Oberst K. Beigang (regiment)", "infantry", 700, {}),
    ("ii1058", "german", "II./1058", "II. Bataillon, Grenadier-Regiment 1058", "Oberst K. Beigang (regiment)", "infantry", 700, {}),
    ("sturm", "german", "Sturm-Btl AOK 7", "Sturm-Bataillon AOK 7: four companies armed as infantry", "Major H. Messerschmidt", "infantry", 1100, {}),
    ("pzj709", "german", "PzJg 709", "Panzerjäger-Abteilung 709, one company: self-propelled 75-mm guns", "Hauptmann W. Hümmerich", "armor", 10, {}),
]
BASE = {row[0]: row for row in OOB}
assert len(BASE) == len(OOB)

# ---- movement ----
KEYS = {}
def K(t, p, **kw): return dict(t=t, x=round(p[0]), y=round(p[1]), **kw)
def carried(id, f): return next((k[f] for k in reversed(KEYS.get(id, [])) if f in k), None)
def keys(id, ks):  # every leg starts where the unit stands, unless it is coming out of hiding
    have = KEYS.setdefault(id, [])
    if have and ks:
        a, b = have[-1], ks[0]
        assert sec(b["t"]) >= sec(a["t"]), (id, a["t"], b["t"], "a key before the last one: the unit is still on its way")
        assert carried(id, "state") == "hidden" or (a["x"], a["y"]) == (b["x"], b["y"]), (id, a["t"], b["t"], "a leg must start where the unit stands")
        if a["t"] == b["t"]: a.update({k: v for k, v in b.items() if k != "t"}); ks = ks[1:]
    have += ks
def last(id): k = KEYS[id][-1]; return (k["x"], k["y"])
def heading(a, b): return round(math.degrees(math.atan2(b[0] - a[0], b[1] - a[1])) % 360)
def hold_until(id, t0):  # stand until the minute before t0, then turn and go
    if sec(t0) - sec(KEYS[id][-1]["t"]) > 120: keys(id, [K(plus(t0, -1), last(id))])
def at(id, t, **kw): hold_until(id, t); keys(id, [K(t, last(id), **kw)])  # a change in place
def appear(id, t, p, h, state="line", **kw): keys(id, [K(t, p, h=h, state=state, **kw)])
def hide(id, t): at(id, t, state="hidden")
def dense(pts, step=1200):  # no straight leg longer than `step`, so no leg runs past three hours
    out = [pts[0]]
    for a, b in zip(pts, pts[1:]):
        n = max(1, math.ceil(math.dist(a, b) / step))
        out += [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(1, n + 1)]
    return [p for i, p in enumerate(out) if i == 0 or math.dist(p, out[i - 1]) > 5]
PACE = 4  # km/h, a column of foot on the road
def walk(t0, pts, state="column", kmh=PACE):  # keys along a path at a marching pace (Monmouth's walk)
    pts = dense(pts); t, out = sec(t0), []
    for i, p in enumerate(pts):
        if i: t += math.dist(pts[i - 1], p) / (kmh / 3.6)
        out.append(K(fmt(t), p, h=heading(p, pts[i + 1]) if i + 1 < len(pts) else heading(pts[i - 1], p), **(dict(state=state) if i == 0 else {})))
    return out
def move(id, t0, pts, h=None, state="line", moving="column", kmh=PACE):  # from where it stands along pts at a pace; returns the arrival time
    hold_until(id, t0)
    ks = walk(t0, [last(id)] + list(pts), moving, kmh)
    if len(ks) == 1: at(id, t0, state=state, **({"h": h} if h is not None else {})); return t0
    ks[-1]["state"] = state
    if h is not None: ks[-1]["h"] = h
    keys(id, ks); return ks[-1]["t"]
def go(id, t0, t1, pts, h=None, state="line", moving="column"):  # from where it stands along pts, arriving at t1
    hold_until(id, t0)
    pts = dense([last(id)] + list(pts)); d = [0]
    if len(pts) == 1: return at(id, t1, state=state, **({"h": h} if h is not None else {}))
    for a, b in zip(pts, pts[1:]): d.append(d[-1] + math.dist(a, b))
    ks = [K(fmt(sec(t0) + (sec(t1) - sec(t0)) * d[i] / d[-1]), p, h=heading(p, pts[i + 1]) if i + 1 < len(pts) else heading(pts[i - 1], p)) for i, p in enumerate(pts)]
    ks[0]["state"] = moving; ks[-1]["state"] = state
    if h is not None: ks[-1]["h"] = h
    keys(id, ks)
def fire(id, t0, t1, state="line"): at(id, t0, state="firing"); at(id, t1, state=state)
def along(line, a, b):  # the stretch of a road between the points on it nearest a and b
    def proj(p):
        best = None
        for i, (u, v) in enumerate(zip(line, line[1:])):
            dx, dy = v[0] - u[0], v[1] - u[1]; f = max(0, min(1, ((p[0] - u[0]) * dx + (p[1] - u[1]) * dy) / (dx * dx + dy * dy or 1)))
            q = (u[0] + f * dx, u[1] + f * dy)
            if best is None or math.dist(p, q) < best[0]: best = (math.dist(p, q), i + f, q)
        return best[1], best[2]
    (sa, qa), (sb, qb) = proj(a), proj(b)
    mid = [line[i] for i in range(math.floor(min(sa, sb)) + 1, math.ceil(max(sa, sb)))]
    return [qa] + (mid if sa <= sb else mid[::-1]) + [qb]
LOSS = {}  # id: [(t0, t1, men)], losses falling evenly over each span; a negative figure is men joining (Arnhem's lose)
def lose(id, t0, t1, n): LOSS.setdefault(id, []).append((t0, t1, n))
def smoke(at_, t0, t1, rate=10, spread=400): features.append(dict(type="smoke", at=list(at_), rate=rate, spread=spread, **{"from": t0, "until": t1}))
def drop(name, kind, zone, t0, t1, units, h, craft):  # zones may lie over the flood: men did come down in it
    assert all(max(map(abs, p)) < HALF_EXTENT for p in zone), (name, "a drop zone corner off the map")
    features.append(dict(type="drop", kind=kind, name=name, zone=[list(p) for p in zone], h=h, craft=craft, units=list(units), **{"from": t0, "until": t1}))
for id in BASE: appear(id, START, (0, 0), 0, state="hidden")

# Places the movements use, as local metres
SME, BRIDGE, CWW, CAUQ, RAILX, CDP, CDPB = P['sme'], P['bridge'], P['cw_west'], P['cauquigny'], P['rail_x'], P['cdp'], P['cdp_bridge']
def on_line(line, frm, metres):  # the point `metres` along a line from where frm meets it (back along it if negative)
    pts = along(line, frm, line[-1] if metres >= 0 else line[0]); left = abs(metres)
    for a, b in zip(pts, pts[1:]):
        d = math.dist(a, b)
        if left == 0: return tuple(map(round, a))
        if d >= left: return (round(a[0] + (b[0] - a[0]) * left / d), round(a[1] + (b[1] - a[1]) * left / d))
        left -= d
    return tuple(map(round, pts[-1]))
def cw(f): return (round(BRIDGE[0] + (CWW[0] - BRIDGE[0]) * f), round(BRIDGE[1] + (CWW[1] - BRIDGE[1]) * f)) if f <= 0.35 else on_line(LAFIERE_CW, BRIDGE, f * CW_WIDTH)
NECK = [(-2450, 420), (-2450, 650)]  # the dry ground between Cauquigny and Timmes's orchard, west of the flooded hollow
EAST_BANK = (-960, -330)  # the D15 on the east bank, above the manor
EMBANK = on_line(RAIL, RAILX, 900)  # Gavin's assembly on the railway embankment, about a kilometre north of La Fière
def rail(a, b): return along(RAIL, a, b)
def n13(a, b): return along(N13, a, b)
def d15(a, b): return along(D15, a, b)
def d70(a, b): return along(D70, a, b)
N13_NORTH = N13[-1]; D70_EDGE = D70_EAST[-1]

# ---- 6 June: the pathfinders, 01:15 to 01:41 ----
# DZ O's teams land "on or close to the zone" six minutes early, Eureka working by 01:25; DZ N's land "over a mile
# southeast of the zone" at 01:38; DZ T's "with precision" about 01:40 [INF: the time]. Each team forms where it landed;
# its men are not drawn after dawn, when they went to their regiments [INF].
drop("Pathfinders on DZ O", "para", ZONES['PF-O'], D(6, "01:15"), D(6, "01:17"), ["pf_o"], 99, 3)
drop("Pathfinders for DZ N", "para", ZONES['PF-N'], D(6, "01:38"), D(6, "01:40"), ["pf_n"], 105, 3)
drop("Pathfinders on DZ T", "para", ZONES['PF-T'], D(6, "01:39"), D(6, "01:41"), ["pf_t"], 99, 3)
appear("pf_o", D(6, "01:25"), P['dz_o'], 99); appear("pf_n", D(6, "01:50"), off(P['dz_n'], 1140, -1140), 105); appear("pf_t", D(6, "01:55"), P['dz_t'], 99)
hide("pf_o", D(6, "04:30")); hide("pf_n", D(6, "05:30")); hide("pf_t", D(6, "05:30"))

# ---- 6 June: the 505th on DZ O, 01:45 to 02:04 ----
# Three serials in Warren's span, split evenly: 2/505, then 3/505, then HQ and 1/505 with Ridgway.
H_O, H_N = 99, 105
drop("505th, first serial: 2/505", "para", ZONES['Z-505'], D(6, "01:45"), D(6, "01:51"), ["v2", "turnbull"], H_O, 36)
drop("505th, second serial: 3/505", "para", ZONES['Z-505'], D(6, "01:52"), D(6, "01:58"), ["v3"], H_O, 36)
drop("505th, third serial: HQ and 1/505, with Ridgway", "para", ZONES['Z-505'], D(6, "01:58"), D(6, "02:04"), ["a505", "v1", "cp"], H_O, 47)
appear("cp", D(6, "03:00"), M(49.41050, -1.33250), 90)  # UTC Map 6's "82" and "505", about 1.2 km west-north-west of the town
appear("a505", D(6, "03:30"), on_line(D15, RAILX, -500), 250)  # DZ O's south-west part, 800 m east of La Fière on the D15
appear("v3", D(6, "03:50"), off(SME, -800, 650), 120)
appear("v2", D(6, "04:10"), off(P['dz_o'], 200, 800), 0)
appear("turnbull", D(6, "04:10"), off(P['dz_o'], 350, 900), 0)
appear("v1", D(6, "05:00"), off(P['dz_o'], -500, -150), 240)
# The garrison: "about thirty prisoners and ten enemy dead"; drawn as the 40 the record counts.
appear("garrison", START, off(SME, 180, -120), 20, "line")
appear("battery", START, off(SME, -350, -1300), 0, "line")  # "about 1,500 yards south of the town" [UTC]; placed [INF]
appear("ost795", START, P['turqueville'], 270, "line"); appear("ost795e", START, off(P['fauville'], 300, 150), 330, "line")
appear("carq", START, P['carquebut'], 300, "line")
# 3/505 into the town: Krause moves "just before four"; "By 0430 the 3d Battalion had occupied the town".
move("v3", D(6, "03:58"), [off(SME, -250, 100), off(SME, 0, 60)], h=180, state="firing")
fire("garrison", D(6, "04:10"), D(6, "04:30"), state="surrender"); lose("garrison", D(6, "04:10"), D(6, "04:29"), 10)
hide("garrison", D(6, "06:30"))
at("v3", D(6, "04:29"), state="line")

# ---- 6 June: the 508th, 02:08 to 02:20 ----
drop("508th, west of the Merderet", "para", ZONES['Z-508W'], D(6, "02:08"), D(6, "02:20"), ["shanley", "warren", "brannen"], H_N, 60)
drop("508th, in the marsh and east of it", "para", ZONES['Z-MARSH'], D(6, "02:08"), D(6, "02:20"), ["lindquist", "b508"], H_N, 30)
# Brannen's party on the road north of Picauville; Falley, driving back to his headquarters, is killed "shortly after
# four". The party's later movements are not recorded; it is not drawn after the morning.
appear("brannen", D(6, "03:50"), off(P['falley'], 60, 60), 210, "skirmish")
fire("brannen", D(6, "04:05"), D(6, "04:15"), state="line"); hide("brannen", D(6, "07:00"))
appear("lindquist", D(6, "05:00"), RAILX, 250)  # "arrived at dawn at the intersection" of the D15 and the railway
appear("shanley", D(6, "05:30"), M(49.38800, -1.39000), 270)  # "only about 35 men with me at dawn", north-east of Picauville
appear("warren", D(6, "06:00"), M(49.38800, -1.37900), 300)  # the west bank south-west of Gueutteville [INF]
appear("b508", D(6, "06:00"), off(EAST_BANK, 60, 120), 250)

# ---- 6 June: the 507th, 02:26 to 02:45, into the marsh ----
drop("507th, first serial: 2/507", "para", ZONES['Z-MARSH'], D(6, "02:26"), D(6, "02:33"), ["timmes", "levy"], H_O, 36)
drop("507th, second serial: 3/507", "para", ZONES['Z-MARSH'], D(6, "02:33"), D(6, "02:40"), ["g507"], H_O, 26)
drop("507th, third serial: 1/507 and HQ", "para", ZONES['Z-MARSH'], D(6, "02:39"), D(6, "02:45"), ["maloney", "ostberg", "creek"], H_O, 45)
drop("507th, west of the marsh", "para", ZONES['Z-507W'], D(6, "02:26"), D(6, "02:45"), ["millett"], H_O, 15)
# Gavin's group: "At about 0430, Colonel MALONEY and Colonel OSTBERG ... with about 150 men, had reported to me", on the
# railway embankment; drawn as Maloney's, Ostberg's and the platoon that will be left at Chef-du-Pont [CALC 75 + 41 + 34].
appear("maloney", D(6, "04:30"), EMBANK, 180); appear("ostberg", D(6, "04:30"), on_line(RAIL, EMBANK, 120), 180)
appear("creek", D(6, "04:30"), on_line(RAIL, EMBANK, -120), 180)
appear("g507", D(6, "05:00"), (-780, -100), 250)  # Schwartzwalder, north of the causeway's east end by the railway
appear("timmes", D(6, "05:45"), (-1780, 250), 180); appear("levy", D(6, "05:30"), off(CAUQ, -40, 40), 90)
appear("millett", D(6, "06:00"), M(49.41400, -1.40000), 90)  # north-west of Amfreville, toward Les Landes

# The German strongpoint in the houses at the bridge's east end and Cauquigny (its unit and strength are not recorded;
# drawn as 30 [INF]). The first rushes are repulsed; 1/505 "by 0830 held the eastern end of the bridge".
appear("lafiere", START, off(P['manor'], 40, 60), 90, "line")
appear("cdp_g", START, on_line(D70, CDPB, 60), 60, "line")
move("a505", D(6, "05:08"), d15(on_line(D15, RAILX, -500), EAST_BANK), h=250, state="firing")
for id in ("maloney", "ostberg", "creek"):
    move(id, D(6, "05:00"), rail(last(id), RAILX) + d15(RAILX, off(EAST_BANK, 150, 40))[1:], h=250, state="firing")
move("lindquist", D(6, "05:10"), d15(RAILX, off(EAST_BANK, 200, -20)), h=250, state="firing")
move("g507", D(6, "05:20"), [(-850, -200)], h=230, state="firing")  # "met their first opposition there at daylight"
fire("lafiere", D(6, "05:40"), D(6, "08:00"))
for id in ("a505", "maloney", "ostberg", "creek", "lindquist"): at(id, D(6, "07:30"), state="line")
move("v1", D(6, "06:40"), [off(RAILX, 200, 100)] + d15(RAILX, off(EAST_BANK, -30, -50)), h=250, state="firing")
move("lafiere", D(6, "08:00"), [CAUQ, P['deglopper']], h=270, state="retreat"); hide("lafiere", plus(KEYS["lafiere"][-1]["t"], 5))
move("a505", D(6, "08:20"), [P['iron_mike']], h=250, state="line")
at("v1", D(6, "08:30"), state="line")

# ---- 6 June: Ste-Mère-Église from the north and the south ----
# 2/505 starts north for Neuville at 06:00; Ekman stops it at 06:14, orders it back at 08:10 and again at 09:30.
# Vandervoort leaves Turnbull's platoon at Neuville about 09:30 [INF] and is back in the town at 10:00.
go("v2", D(6, "06:00"), D(6, "06:14"), [off(P['dz_o'], 350, 1600)], h=20, state="line")
go("turnbull", D(6, "06:00"), D(6, "06:14"), [off(P['dz_o'], 500, 1650)], h=20, state="line")
move("v2", D(6, "08:50"), [n13(off(P['dz_o'], 350, 1600), P['neuville'])[-1]], h=180)
move("turnbull", D(6, "08:50"), [P['turnbull']], h=10, state="line")
go("v2", D(6, "09:30"), D(6, "10:00"), n13(P['neuville'], off(SME, 100, 600)), h=0, state="line")
lose("v3", D(6, "09:30"), D(6, "09:35"), -180)  # "about 360 men under his control" at 09:30: men who came in
# "At 0930 the enemy counterattacked Ste. Mère-Eglise from the south", from the Fauville-Turqueville salient.
move("ost795e", D(6, "09:28"), n13(P['fauville'], off(SME, 150, -550)), h=340, state="firing")
move("v3", D(6, "09:35"), [off(SME, 0, -300)], h=170, state="firing")
fire("battery", D(6, "09:30"), D(6, "11:00"))
move("ost795e", D(6, "10:45"), n13(off(SME, 150, -550), P['fauville']) + [off(P['fauville'], 300, 150)], h=330, state="line", moving="retreat")
at("v3", D(6, "11:00"), state="line")
# Neuville: "at 1030 the men engaged an enemy column which outnumbered them five to one"; they held "to a draw for eight
# hours" and pulled out "late in the afternoon with sixteen of his forty-two men".
appear("i1058", D(6, "09:20:26"), N13_NORTH, 150, "column")
move("i1058", D(6, "09:20:26"), n13(N13_NORTH, off(P['neuville'], -350, 700)), h=150, state="firing")
fire("turnbull", D(6, "10:30"), D(6, "18:30")); lose("turnbull", D(6, "10:30"), D(6, "18:30"), 26)
move("turnbull", D(6, "18:30"), n13(P['turnbull'], off(SME, 300, 650)), h=0, state="line", moving="retreat")
hide("turnbull", plus(KEYS["turnbull"][-1]["t"], 10)); lose("v2", KEYS["turnbull"][-1]["t"], plus(KEYS["turnbull"][-1]["t"], 5), -16)  # the sixteen rejoin
at("i1058", D(6, "18:40"), state="line")
appear("ii1058", D(6, "17:00"), N13_NORTH, 150, "column"); move("ii1058", D(6, "17:00"), n13(N13_NORTH, off(P['neuville'], -900, 1600)), h=150)

# ---- 6 June: La Fière, noon to evening ----
lose("g507", D(6, "12:00"), D(6, "12:05"), -35)  # "about 80 men" at the crossing [MAR44]: 35 who came in [CALC]
fire("lindquist", D(6, "12:00"), D(6, "14:00")); fire("a505", D(6, "12:00"), D(6, "14:00")); fire("v1", D(6, "12:00"), D(6, "14:00"))
# B/508, "sent, belatedly, across the causeway"; its survivors swam back [UTC]. Its losses are not recorded.
go("b508", D(6, "12:44"), D(6, "12:56"), [cw(0.1), cw(0.7)], h=270, state="firing", moving="charge")
go("b508", D(6, "13:02"), D(6, "13:22"), [cw(0.1), off(EAST_BANK, 60, 120)], h=250, state="line", moving="retreat")
# Schwartzwalder's crossing from 13:45, "about 80 men"; he goes on to Timmes, leaving Levy and eleven men at Cauquigny.
go("g507", D(6, "13:45"), D(6, "14:15"), [off(EAST_BANK, -100, 0), cw(0.2), cw(0.8), off(CAUQ, -60, -30)], h=280, state="firing", moving="charge")
move("g507", D(6, "14:30"), NECK + [off(P['orchard'], 80, -80)], h=200, state="line")
# The 1057th from the west and Panzer-Abteilung 100's tanks, early afternoon. Levy's men disable two at Cauquigny;
# two more cross the causeway and A/505's bazookas destroy both; "within the next hour" the west end is lost.
appear("g1057a", D(6, "11:30"), (-HALF_EXTENT + 40, 420), 90, "column")
move("g1057a", D(6, "11:30"), [(-5500, 300), on_line(AMF_RD, P['amfreville'], 0)] + along(AMF_RD, P['amfreville'], P['motey']) + [off(P['motey'], 150, -100)], h=110, state="line")
appear("pz100", D(6, "13:52"), P['picauville'], 40, "column")
move("pz100", D(6, "13:52"), d15(P['picauville'], P['deglopper']), h=70, state="firing", kmh=15)
move("g1057a", D(6, "13:58"), [off(P['deglopper'], 100, 100)], h=90, state="firing")
fire("levy", D(6, "14:08"), D(6, "14:45")); lose("pz100", D(6, "14:09"), D(6, "14:12"), 2)
go("pz100", D(6, "14:13"), D(6, "14:24"), [off(CAUQ, 0, -60), cw(0.75), cw(0.4)], h=90, state="charge", moving="charge")
lose("pz100", D(6, "14:24"), D(6, "14:28"), 2); fire("a505", D(6, "14:22"), D(6, "15:00"))
go("pz100", D(6, "14:35"), D(6, "14:55"), [cw(0.75), off(CWW, -60, 40), off(P['deglopper'], -100, 50)], h=90, state="line", moving="retreat")
smoke(cw(0.42), D(6, "14:25"), D(6, "19:00"), rate=6, spread=60)
move("levy", D(6, "14:45"), NECK + [off(P['orchard'], -60, -60)], h=180, state="line", moving="retreat")
hide("levy", plus(KEYS["levy"][-1]["t"], 5)); lose("timmes", D(6, "15:50"), D(6, "15:55"), -30)
move("g1057a", D(6, "14:42"), [off(CAUQ, -60, 20)], h=90, state="line")
move("timmes", D(6, "08:30"), [off(P['orchard'], -40, 40)], h=180)  # in the orchard by 09:30 [MAR44]
lose("timmes", D(6, "18:00"), D(6, "18:05"), -72)  # 142 by evening with Levy's men [MAR44]
# Gavin and Ostberg take 75 men to Chef-du-Pont, attacked "at 1130"; Maloney follows with 75 more. At 17:00 the force is
# "stripped to a platoon": Creek's 34, cut to 20 by the shelling. Maloney brings 200 men to La Fière at 20:00.
for id, t in (("ostberg", "10:20"), ("creek", "10:20"), ("maloney", "11:20")):
    move(id, D(6, t), d15(last(id), RAILX)[1:] + rail(RAILX, P['cdp_rail']) + [off(CDPB, 140 if id != "maloney" else 260, 110 if id != "maloney" else 180)], h=225, state="firing")
fire("cdp_g", D(6, "11:30"), D(6, "16:00")); at("maloney", D(6, "13:30"), state="line")
for id in ("ostberg", "maloney"): move(id, D(6, "17:07"), rail(P['cdp_rail'], RAILX) + d15(RAILX, off(EAST_BANK, 150 if id == "ostberg" else 250, 60)), h=250)
lose("creek", D(6, "17:15"), D(6, "19:00"), 14); at("creek", D(6, "17:05"), state="line")
move("cdp_g", D(6, "18:10"), [on_line(D70, CDPB, 800)], h=240, state="retreat"); hide("cdp_g", plus(KEYS["cdp_g"][-1]["t"], 5))
move("creek", D(6, "18:30"), [on_line(D70, CDPB, 60)], h=240)  # "a platoon crossed the bridge and dug in on the other side"
lose("ostberg", D(6, "20:00"), D(6, "20:05"), -84)  # later arrivals: 200 at La Fière [UTC] less Maloney's 75 and Ostberg's 41 [CALC]

# ---- 6 June: west of the Merderet ----
appear("g1057b", D(6, "08:30"), (-HALF_EXTENT + 40, -3050), 80, "column")
move("g1057b", D(6, "08:30"), d70((-HALF_EXTENT + 40, -3050), P['picauville'])[-1:] + [M(49.38500, -1.39900)], h=60, state="firing")
fire("shanley", D(6, "11:00"), D(6, "15:00"))  # "mid-afternoon before they could free themselves"
lose("shanley", D(6, "15:00"), D(6, "15:05"), -165); at("g1057b", D(6, "15:30"), state="line")  # about 200 [DEBRIEF]
lose("warren", D(6, "14:00"), D(6, "14:05"), -55)  # 100 [DEBRIEF]
move("shanley", D(6, "23:00"), [M(49.38500, -1.38000), off(P['hill30'], -60, 60)], h=270)  # "At 2300 the entire force ... moved there"
move("warren", D(6, "23:10"), [off(P['hill30'], -300, 350)], h=300)
appear("g1057c", D(6, "07:30"), (-HALF_EXTENT + 40, 1150), 90, "column")
move("g1057c", D(6, "07:30"), [(-5200, 1200), off(P['amfreville'], -300, 200)], h=60, state="line")

# ---- 6 June: the gliders ----
# Detroit: 52 Wacos, about 37 to the vicinity of LZ O between 04:01 and 04:10; A and B Batteries of the 80th AA form
# there at 05:00 [INF]. Elmira's first echelon on LZ W from 21:04 under fire from Fauville; the second echelon from 22:55,
# its gliders spread north-east of LZ O; the artillery is drawn formed by 23:45 [INF: the note's 05:00 on 7 June would
# hold time-lapse through the night].
drop("Detroit: 80th AA Battalion", "glider", ZONES['LZ-O'], D(6, "04:01"), D(6, "04:10"), ["aa_ab"], H_O, 37)
appear("aa_ab", D(6, "05:00"), off(P['dz_o'], 100, -100), 90)
drop("Elmira, first echelon: C Battery, 80th AA", "glider", ZONES['LZ-W'], D(6, "21:04"), D(6, "21:20"), ["aa_c"], 270, 30)
appear("aa_c", D(6, "22:00"), off(P['lz_w'], 0, 950), 300)
fire("battery", D(6, "21:10"), D(6, "22:00")); fire("ost795e", D(6, "21:10"), D(6, "22:00"))
drop("Elmira, second echelon: 319th and 320th Glider Field Artillery", "glider", ZONES['LZ-O-NE'], D(6, "22:55"), D(6, "23:10"), ["fa319", "fa320"], 270, 90)
appear("fa319", D(6, "23:45"), off(P['dz_o'], 1700, 1300), 210); appear("fa320", D(6, "23:45"), off(P['dz_o'], 300, 100), 210)
# Howell Force: Raff's 90 riflemen and a tank company come up from Utah to Les Forges; three tanks are lost to "enemy
# high-velocity fire" and the force spends the night near Les Forges.
appear("raff", D(6, "19:30"), D70_EDGE, 260, "column"); appear("raff_tk", D(6, "19:40"), D70_EDGE, 260, "column")
move("raff", D(6, "19:30"), along(D70_EAST, D70_EDGE, P['forges']) + [off(P['forges'], -100, 250)], h=330)
move("raff_tk", D(6, "20:10"), along(D70_EAST, D70_EDGE, P['forges']) + n13(P['forges'], off(P['forges'], -400, 600)), h=330, state="firing", kmh=12)
lose("raff_tk", D(6, "21:00"), D(6, "21:30"), 3); at("raff_tk", D(6, "21:30"), state="line")
move("raff_tk", D(6, "21:40"), [off(P['forges'], 150, 150)], h=330, kmh=8)

# ---- 7 June: the attack from the north ----
# "At dawn on D plus 1 the attack was resumed": the Sturm-Bataillon down the west side of the highway with Panzerjäger
# 709's self-propelled guns, the 1058th on the east. They reach "the outskirts of Ste. Mére-Eglise".
appear("sturm", D(7, "03:30"), N13_NORTH, 150, "column"); appear("pzj709", D(7, "04:00"), N13_NORTH, 150, "column")
move("sturm", D(7, "03:30"), n13(N13_NORTH, off(P['neuville'], -200, 800)) + [off(P['neuville'], -400, 200)], h=170, state="line")
move("pzj709", D(7, "04:00"), n13(N13_NORTH, off(P['neuville'], 0, 300)), h=170, kmh=10)
move("sturm", D(7, "05:30"), [off(SME, -700, 1250)], h=160, state="firing")
move("i1058", D(7, "05:30"), [off(SME, 450, 1500)], h=170, state="firing"); move("ii1058", D(7, "05:30"), [off(P['baudienville'], -500, -400)], h=180, state="firing")
move("pzj709", D(7, "06:00"), n13(off(P['neuville'], 0, 300), off(SME, -250, 1500)), h=170, state="firing", kmh=6)
move("v2", D(7, "06:00"), [off(SME, -100, 900)], h=0, state="firing"); fire("v3", D(7, "07:00"), D(7, "13:00"))
move("fa319", D(7, "04:00"), [off(SME, -900, 500)], h=0)  # back from where its gliders came down [INF]
fire("cp", D(7, "08:00"), D(7, "12:00")); fire("fa319", D(7, "06:00"), D(7, "12:00")); fire("fa320", D(7, "06:00"), D(7, "12:00"))

# ---- 7 June: the 325th lands ----
# Galveston: the 434th's 50 Wacos with the regiment's headquarters on LZ W at 07:01. Hackensack from 08:51 with the 2nd and
# 3rd Battalions; "a total of 160 landing casualties". The 1st Battalion came down off the map near Ste-Marie-du-Mont and
# walks in from the east edge with "600 ready to operate at 2 PM".
drop("Galveston: 325th Glider Infantry headquarters", "glider", ZONES['LZ-W'], D(7, "07:01"), D(7, "07:10"), ["gir_hq"], 270, 45)
appear("gir_hq", D(7, "08:00"), off(P['lz_w'], -300, 400), 300)
drop("Hackensack: 2nd and 3rd Battalions, 325th Glider Infantry", "glider", ZONES['LZ-W'], D(7, "08:51"), D(7, "09:05"), ["g2_325", "g3_325", "g325g"], 270, 80)
appear("g2_325", D(7, "10:00"), off(P['lz_w'], 0, 700), 330); appear("g3_325", D(7, "10:00"), off(P['lz_w'], -400, -300), 270)
appear("g325g", D(7, "10:00"), off(P['lz_w'], -500, 150), 270)
appear("g1_325", D(7, "14:20"), D70_EDGE, 260, "column")
go("g1_325", D(7, "14:20"), D(7, "16:15"), along(D70_EAST, D70_EDGE, P['forges']) + d70(P['forges'], off(CDP, -100, -100)), h=240, state="line")
move("g1_325", D(7, "16:40"), [P['cdp_rail']] + rail(P['cdp_rail'], RAILX) + d15(RAILX, off(EAST_BANK, 300, 80)), h=250)  # "under General Gavin's order"
move("g3_325", D(7, "15:30"), [off(P['carquebut'], 600, 350)], h=240)  # to Carquebut at 16:45 [UTC Map 11]
move("g325g", D(7, "15:30"), [off(P['carquebut'], 750, 600)], h=240)
move("g2_325", D(7, "20:00"), n13(off(P['lz_w'], 0, 700), off(SME, 150, -350)), h=180)  # to Ste-Mère-Église at 21:15
move("gir_hq", D(7, "11:00"), [off(SME, -500, -700)], h=180)  # [INF]

# ---- 7 June: La Fière, the second morning ----
# "At about 0800 the attack of elements of the enemy 1057th Regiment began to form"; "An hour or so later four Renault
# tanks led a German infantry advance across the bridge". A/505 loses "almost half of its combat effectives"; the fight
# "was halted at last by a German request for a half-hour's truce to remove the wounded". The leading tank is hit.
at("g1057a", D(7, "08:00"), state="firing"); at("pz100", D(7, "08:00"), state="line")
go("pz100", D(7, "08:47"), D(7, "09:05"), [off(CWW, -40, 10), cw(0.6), cw(0.2)], h=95, state="firing", moving="charge")
go("g1057a", D(7, "08:50"), D(7, "09:10"), [cw(0.9), cw(0.5)], h=95, state="firing", moving="charge")
lose("pz100", D(7, "09:10"), D(7, "09:13"), 1); smoke(cw(0.22), D(7, "09:12"), D(7, "12:00"), rate=6, spread=60)
fire("a505", D(7, "08:55"), D(7, "10:00")); lose("a505", D(7, "09:00"), D(7, "10:00"), 60)
fire("v1", D(7, "08:55"), D(7, "10:00")); fire("maloney", D(7, "09:00"), D(7, "10:00")); fire("ostberg", D(7, "09:00"), D(7, "10:00"))
go("pz100", D(7, "10:00"), D(7, "10:20"), [cw(0.6), off(CWW, -40, 10), off(P['deglopper'], -100, 50)], h=90, state="line", moving="retreat")
go("g1057a", D(7, "10:05"), D(7, "10:30"), [cw(0.9), off(CAUQ, -60, 20)], h=90, state="line", moving="retreat")

# ---- 7 June: Turqueville, and the tanks from the beach ----
# The 8th Infantry comes in from Utah. The 1st Battalion hits Turqueville "from the east"; the 795th Georgian battalion is
# "talked into surrender" late in the morning: 174 prisoners. The 3rd is "stopped hard at the Fauville-Ecoqueneauville
# ridge". The 2nd makes contact with the 505th in the town in the early afternoon.
appear("i8", D(7, "08:30"), (HALF_EXTENT - 40, 800), 270, "column"); appear("iii8", D(7, "08:30"), (HALF_EXTENT - 40, 300), 270, "column")
appear("ii8", D(7, "10:30"), (HALF_EXTENT - 40, 1500), 270, "column")
move("i8", D(7, "08:30"), [off(P['turqueville'], 700, 0)], h=270, state="firing")
fire("ost795", D(7, "09:30"), D(7, "11:20"), state="surrender"); hide("ost795", D(7, "13:00"))
move("i8", D(7, "11:30"), [off(P['turqueville'], 100, -50)], h=270)
move("iii8", D(7, "08:30"), [off(P['ecoq'], 500, -350)], h=260, state="firing"); fire("ost795e", D(7, "10:00"), D(7, "20:00"))
at("iii8", D(7, "20:00"), state="line")
move("ii8", D(7, "10:30"), [off(SME, 1800, 700), off(SME, 400, 600)], h=0)
# Raff's force reaches the division command post at noon [UTC], by Chef-du-Pont [INF: the Fauville ridge was held].
for id in ("raff", "raff_tk"): go(id, D(7, "09:30"), D(7, "12:00"), d70(P['forges'], CDP)[1:] + along(SME_CDP, CDP, SME)[1:-1] + [off(P['cp'] if False else M(49.41050, -1.33250), 250, -150 if id == "raff" else -280)], h=0)
# Hupfer's tanks "drove into Ste. Mére-Eglise in the early afternoon" and turned north; Payne's lead tank sets the first
# enemy tank afire at Neuville; with 2/505 and 2/8 they "destroyed 2 enemy tanks, took 60 prisoners", losing 2. In the
# envelopment "300 of the enemy were captured or killed" (drawn as 150 of I./1058, 60 of II./1058 and 90 of the
# Sturm-Bataillon [INF]). The tanks withdraw at 21:00 "for lack of infantry support".
appear("hupfer", D(7, "13:48"), (HALF_EXTENT - 40, 1100), 270, "column")
move("hupfer", D(7, "13:48"), [along(SME_TURQ, P['turqueville'], SME)[0]] + along(SME_TURQ, P['turqueville'], SME)[1:] + n13(off(SME, -100, -200), off(SME, 100, 600)), h=0, kmh=12)
move("hupfer", D(7, "14:24"), n13(off(SME, 100, 600), off(P['neuville'], 50, -150)), h=340, state="firing", kmh=10)
lose("hupfer", D(7, "14:30"), D(7, "16:00"), 2); lose("pzj709", D(7, "14:30"), D(7, "15:30"), 2)
move("v2", D(7, "14:25"), n13(off(SME, -100, 900), off(P['neuville'], -150, -450)), h=0, state="firing", moving="line")
move("ii8", D(7, "14:00"), [off(P['neuville'], 600, -500)], h=340, state="firing")
for id, n in (("i1058", 150), ("ii1058", 60), ("sturm", 90)): lose(id, D(7, "14:30"), D(7, "17:00"), n)
move("i1058", D(7, "15:00"), [off(P['neuville'], 600, 1300)], h=180, state="line", moving="rout")  # "broke and pulled out in disorder"
move("ii1058", D(7, "15:30"), [off(P['neuville'], 1400, 1300)], h=180, state="line", moving="retreat")
move("sturm", D(7, "15:00"), [off(P['neuville'], -700, 1200)], h=170, state="line", moving="retreat")
move("pzj709", D(7, "15:30"), n13(off(SME, -250, 1500), off(P['neuville'], -100, 1400)), h=170, state="line", moving="retreat", kmh=10)
at("hupfer", D(7, "17:00"), state="line"); move("hupfer", D(7, "21:00"), n13(off(P['neuville'], 50, -150), off(SME, 200, 700)), h=0, kmh=10)
at("v2", D(7, "17:30"), state="line"); at("ii8", D(7, "17:30"), state="line")
# The 507th, later arrivals with Millett: about 300 west of Amfreville by the end of the day [DIV-AAR].
lose("millett", D(7, "20:00"), D(7, "20:05"), -225)

# ---- 8 June ----
# "The 505th Parachute Infantry began its advance northward at 0800" with the 8th Infantry; the Sturm-Bataillon counters at
# Émondeville at 14:00; at Neuville "The Germans yielded the town again after a sharp skirmish in mid-afternoon".
move("v2", D(8, "08:00"), [off(P['neuville'], -350, 300)], h=0, state="firing"); move("v3", D(8, "08:00"), n13(off(SME, 0, -300), off(P['neuville'], -200, -700)), h=0)
move("ii8", D(8, "08:00"), [off(P['neuville'], 900, 400), off(P['emondeville'], 900, -1200)], h=330, state="firing")
fire("i1058", D(8, "09:00"), D(8, "15:00")); move("i1058", D(8, "15:00"), [off(P['neuville'], 400, 1900)], h=180, state="line", moving="retreat")
move("sturm", D(8, "12:30"), [off(P['emondeville'], 600, -500)], h=150, state="firing"); at("sturm", D(8, "16:30"), state="line")
move("v2", D(8, "15:00"), [off(P['neuville'], 0, 200)], h=0, state="line"); at("v3", D(8, "16:00"), state="line")
at("ii8", D(8, "17:00"), state="line")
# Hill 30: "German attack, morning of 8 June"; the roadblock south of the hill is withdrawn.
move("g1057b", D(8, "05:00"), [M(49.38400, -1.37600)], h=60, state="firing"); fire("shanley", D(8, "06:00"), D(8, "11:30")); fire("warren", D(8, "06:00"), D(8, "11:30"))
move("g1057b", D(8, "11:30"), [M(49.38400, -1.38400)], h=60, state="line", moving="retreat")
# Carquebut: two companies of the 508th under Taylor take it, "135 prisoners" [UTC]; the 508th's report has about 15 killed.
# Lindquist's force then shifts to Chef-du-Pont.
move("lindquist", D(8, "06:00"), d15(off(EAST_BANK, 200, -20), RAILX)[1:] + rail(RAILX, P['cdp_rail']) + [off(P['carquebut'], -350, 200)], h=120, state="firing")
fire("carq", D(8, "08:30"), D(8, "09:05"), state="surrender"); lose("carq", D(8, "08:30"), D(8, "09:05"), 15); hide("carq", D(8, "11:00"))
move("lindquist", D(8, "11:00"), [P['cdp_rail'], off(CDP, -150, -250)], h=240, state="line")
move("g3_325", D(8, "17:00"), [off(CDP, 300, 50)], h=270); move("g325g", D(8, "17:00"), [off(CDP, 350, 250)], h=270)
# Night of 8 June: 1/325 goes "north along the railway" and crosses "on the railway bridge" about 23:00, then over "a
# submerged but passable road" to Timmes. Millett's column, moving east to join Timmes, is fired on from the "Grey Castle"
# and falls apart: Millett is taken and "155 officers and men out of 400 originally assembled" reach the lines.
RAILBRIDGE = M(49.42340, -1.36970)
move("g1_325", D(8, "22:50"), d15(last("g1_325"), RAILX)[1:] + rail(RAILX, RAILBRIDGE) + [(-2100, 1950), off(P['orchard'], 150, 200)], h=180)
move("millett", D(8, "23:00"), along(AMF_LANDES, last("millett"), P['grey_castle'])[1:] + [off(P['grey_castle'], -250, 0)], h=90, state="firing")
lose("millett", D(9, "01:25"), D(9, "02:30"), 145)
move("millett", D(9, "01:50"), [off(P["grey_castle"], 170, -200), off(P["orchard"], -150, 100)], h=90, state="line", moving="rout")
fire("g1057c", D(9, "01:25"), D(9, "02:30"))

# ---- 9 June ----
# About 03:30 1/325 attacks south from the orchard toward Cauquigny and "was thrown back with heavy losses to Timmes'
# lines": 80 men that day, 29 killed [ABN]. Pfc. C. N. DeGlopper is killed covering the withdrawal.
go("g1_325", D(9, "03:25"), D(9, "03:50"), [off(P['orchard'], 0, -150)] + NECK[::-1] + [M(49.40800, -1.37600)], h=180, state="firing", moving="line")
lose("g1_325", D(9, "03:35"), D(9, "04:30"), 80); fire("g1057a", D(9, "03:30"), D(9, "04:30"))
go("g1_325", D(9, "03:55"), D(9, "04:45"), NECK + [off(P['orchard'], 0, -150)], h=180, state="line", moving="retreat")
# The causeway. "The artillery was to begin firing at 1030"; "At 1045 a round of smoke signaled the lifting of the
# artillery fire and the attack jumped off". G Company's dash; a tank on the American mines; Rae's company; E Company
# clears Cauquigny; F follows to mop up. The losses in the attack, 185 with Rae's 32 and five engineers [ABN], are drawn as
# 70 of G Company and 78 of the rest of the battalion [INF: the split].
for id, dx in (("g3_325", 0), ("g325g", 120)):
    move(id, D(9, "08:00"), along(SME_CDP, CDP, SME)[:5] + [off(EAST_BANK, 250 + dx, 130)], h=270)
move("hupfer", D(9, "09:00"), n13(off(SME, 200, 700), SME) + d15(SME, off(EAST_BANK, 350, 30)), h=260, state="line", kmh=8)
fire("hupfer", D(9, "10:30"), D(9, "12:00")); lose("hupfer", D(9, "11:00"), D(9, "11:05"), 1)
smoke(off(EAST_BANK, 150, 100), D(9, "10:30"), D(9, "11:15"), rate=25, spread=250)
for id in ("a505", "v1", "maloney", "lindquist", "b508"): fire(id, D(9, "10:30"), D(9, "11:30"))
fire("g1057a", D(9, "10:30"), D(9, "11:45")); fire("pz100", D(9, "10:30"), D(9, "11:45"))
go("g325g", D(9, "10:45"), D(9, "11:00"), [off(EAST_BANK, -50, -40), cw(0.15), cw(0.85), off(CAUQ, -30, 0)], h=280, state="firing", moving="charge")
lose("g325g", D(9, "10:45"), D(9, "11:30"), 70)
go("g3_325", D(9, "11:04"), D(9, "11:20"), [off(EAST_BANK, -50, -40), cw(0.15), cw(0.85), off(CAUQ, -80, 60)], h=280, state="firing", moving="column")
lose("g3_325", D(9, "11:04"), D(9, "12:00"), 78)
go("ostberg", D(9, "11:10"), D(9, "11:40"), [off(EAST_BANK, -50, -40), cw(0.15), cw(0.85), off(CWW, -100, -40)], h=260, state="firing", moving="column")
lose("ostberg", D(9, "11:10"), D(9, "12:00"), 32)
smoke(cw(0.12), D(9, "11:00"), D(9, "14:00"), rate=6, spread=60)
move("g1057a", D(9, "11:45"), along(AMF_RD, CAUQ, P['motey'])[1:] + [off(P['motey'], 150, -150)], h=90, state="line", moving="retreat")
move("pz100", D(9, "11:45"), [off(P['motey'], -100, -200)], h=90, state="line", moving="retreat", kmh=8)
at("g325g", D(9, "12:00"), state="line"); at("g3_325", D(9, "12:00"), state="line"); at("ostberg", D(9, "12:00"), state="line")
# Mendez reaches Hill 30 at 12:00 "with ten men" [508-AAR].
lose("shanley", D(9, "12:00"), D(9, "12:05"), -10)
# Afternoon and evening: Warren's men take Gueutteville [INF: UTC has "a group from the 508th" mopping up southward from
# it]; the 507th under Millett's officers goes out to Les Landes; "a German last-effort counterattack in the evening" at Le
# Motey is held, and "Outposts were set up without opposition in le Motey just before dark".
move("warren", D(9, "15:30"), [off(P['gueutteville'], 100, -100)], h=300, state="firing"); at("warren", D(9, "17:00"), state="line")
move("g1057c", D(9, "14:00"), [(-5600, 900)], h=270, state="line", moving="retreat")
move("millett", D(9, "16:00"), along(AMF_RD, off(P['orchard'], -150, 100), P['amfreville'])[-1:] + along(AMF_LANDES, P['amfreville'], P['landes']) + [off(P['landes'], 150, 0)], h=270)
move("g3_325", D(9, "15:00"), along(AMF_RD, CAUQ, P['motey'])[1:-1] + [off(P['motey'], 250, -120)], h=270)
move("g325g", D(9, "15:00"), [off(CAUQ, -250, 120)], h=270)
fire("g1057a", D(9, "19:00"), D(9, "20:15")); fire("g3_325", D(9, "19:00"), D(9, "20:15"))
move("g1057a", D(9, "20:30"), [off(P['motey'], -700, -50)], h=90, state="line", moving="retreat")
move("g3_325", D(9, "21:15"), [P['motey']], h=270)
move("g1_325", D(9, "16:00"), NECK[::-1][:1] + [(-2300, 380)], h=200)  # "1/325 south of Timmes" [UTC Map 23]

# ==== MOVEMENTS ====

# ---- strengths: each unit's losses fall evenly over their span ----
def pose(id, t):  # where a unit is at time t between its keys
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
for id in KEYS:
    KEYS[id].sort(key=lambda k: sec(k["t"]))
for id, spans in LOSS.items():
    spans = sorted((s for s in spans if s[2]), key=lambda s: sec(s[0])); cur, pts = BASE[id][6], []
    for t0, t1, n in spans:
        assert state_at(id, t0) not in (None, "hidden") and state_at(id, t1) not in (None, "hidden"), (id, t0, t1, "losses while off the map")
        pts += [(sec(t0), cur), (sec(t1), cur - n)]; cur -= n
    assert cur >= 0, (id, cur)
    if not pts: continue
    s_at = curve(pts, BASE[id][6]); have = {k["t"] for k in KEYS[id]}
    for s, _ in pts:
        t = fmt(s)
        if t not in have: KEYS[id].append(K(t, pose(id, t))); have.add(t)
    KEYS[id].sort(key=lambda k: sec(k["t"]))
    for k in KEYS[id]: k["strength"] = s_at(sec(k["t"]))
def strength(id, t): return next((k["strength"] for k in reversed(KEYS[id]) if sec(k["t"]) <= sec(t) and "strength" in k), BASE[id][6])
# The figures the sources give
CHECKS = [("turnbull", D(6, "18:30"), 16, "sixteen of his forty-two"), ("v3", D(6, "09:35"), 360, "Krause's 360 at 09:30"),
          ("garrison", D(6, "04:30"), 30, "about thirty prisoners"), ("g507", D(6, "13:45"), 80, "Schwartzwalder's 80"),
          ("timmes", D(6, "18:05"), 142, "Timmes's 142"), ("creek", D(6, "19:00"), 20, "Creek's twenty effectives"),
          ("shanley", D(6, "15:05"), 200, "Shanley's about 200"), ("warren", D(6, "14:05"), 100, "Warren's 100"),
          ("millett", D(7, "20:05"), 300, "Millett's about 300"), ("millett", D(9, "02:30"), 155, "155 reach the lines"),
          ("ost795", D(7, "11:15"), 174, "the 795th's 174 prisoners"), ("carq", D(8, "09:30"), 135, "135 prisoners at Carquebut"),
          ("pz100", D(6, "16:00"), 4, "two tanks disabled at Cauquigny, two destroyed on the causeway"), ("g1_325", D(9, "05:30"), 520, "1/325's 80 on 9 June"),
          ("g1_325", D(7, "16:15"), 600, "600 ready at 2 PM"), ("ostberg", D(9, "12:00"), 93, "Rae's 32")]
for id, t, n, why in CHECKS: assert strength(id, t) == n, (id, t, strength(id, t), why)
assert strength("maloney", D(6, "20:05")) + strength("ostberg", D(6, "20:05")) == 200, "Maloney's 200 at La Fière"
assert sum(BASE[i][6] - strength(i, D(7, "18:00")) for i in ("i1058", "ii1058", "sturm")) == 300, "300 captured or killed north of the town"
assert set(KEYS) == set(BASE), set(KEYS) ^ set(BASE)
for id in KEYS:
    if carried(id, "state") != "hidden" and sec(KEYS[id][-1]["t"]) < sec(END): KEYS[id].append(K(END, last(id)))

# ---- assemble and check ----
TOP = {"infantry": 6, "artillery": 6, "armor": 30}  # km/h, the fastest any leg may go
units = []
for id, side, short, name, commander, type, strength0, extra in OOB:
    ks, state, h = KEYS[id], None, None
    for a, b in zip(ks, ks[1:]):
        state, h = a.get("state", state), a.get("h", h)
        assert sec(b["t"]) > sec(a["t"]), (id, a["t"], b["t"])
        if state == "hidden": continue
        moved = (a["x"], a["y"]) != (b["x"], b["y"])
        assert moved or b.get("h", h) == h or "strength" in b or sec(b["t"]) - sec(a["t"]) <= 600, (id, a["t"], b["t"], "a slow turn in place holds the time-lapse")
        assert not (moved and sec(b["t"]) - sec(a["t"]) > 3 * 3600), (id, a["t"], b["t"], "a march leg over three hours")
        kmh = math.dist((a["x"], a["y"]), (b["x"], b["y"])) / (sec(b["t"]) - sec(a["t"])) * 3.6
        assert kmh <= TOP[type], (id, a["t"], b["t"], f"{kmh:.1f} km/h")
    state = None
    for k in ks:
        state = k.get("state", state)
        assert state == "hidden" or (on_land((k["x"], k["y"])) and max(abs(k["x"]), abs(k["y"])) < HALF_EXTENT), (id, k["t"], (k["x"], k["y"]), "in the flood or off the map")
    units.append(dict(id=id, side=side, name=name, short=short, commander=commander, type=type, strength=strength0, keys=ks, **extra))
for f in features:
    if f.get("type") == "smoke": assert on_land(f["at"]), (f.get("name"), f["at"])
    for id in f["units"] if f.get("type") == "drop" else []:
        rally = next((k for k in KEYS[id] if sec(k["t"]) > sec(f["from"]) and state_at(id, k["t"]) != "hidden"), None)
        assert state_at(id, f["from"]) == "hidden" and rally and sec(rally["t"]) >= sec(f["until"]), (f["name"], id, "on the map before the last of its drop is down")
        assert strength(id, rally["t"]) == BASE[id][6], (f["name"], id, "a drop unit forms at the strength it was hidden at, or ADR-0011 draws the difference as fallen")

# ---- chapters: (time, title, text, camera centre, metres across, playback speed, when) ----
# `when` holds the clock time the sources record, British Double Summer Time. Every figure is the research note's.
LAFIERE_VIEW = (-1330, -370)
CHAPTERS = [
    (D(6, "01:15"), "Pathfinders", "Tuesday 6 June 1944. Behind Utah Beach the 82nd Airborne Division, Maj. Gen. M. B. Ridgway, is to land astride the Merderet: the 505th Parachute Infantry on DZ O north-west of Ste-Mère-Église, the 507th on DZ T and the 508th on DZ N west of the river. The Germans have flooded the Merderet and Douve bottoms by closing the lock at La Barquette; from the air the shallow lake looks like a prairie. At 1:15 DZ O's pathfinders drop six minutes ahead of schedule, 'on or close to the zone', and have a Eureka working by 1:25. DZ N's team, at 1:38, lands over a mile south-east of its zone, and DZ T's dares not show its lights. The question is whether men scattered in the dark can take Ste-Mère-Église, hold it, and force a way across the flooded Merderet.", (-1500, 0), 12000, 60, "1:15 AM"),
    (D(6, "01:45"), "The 505th on DZ O", "From about 1:45 to 2:04 the 505th jumps on DZ O in three serials: the 2nd Battalion, the 3rd, then headquarters and the 1st with Ridgway, 118 sticks in all. 'The moon shone brightly through high, scattered clouds and visibility was generally excellent' (Warren), and most of the planes climb over the cloud bank on the west coast. About nine in ten of the regiment's sticks come down on this map. Lt. Col. Vandervoort of the 2nd Battalion lands at 1:41 by his watch and breaks his leg; he will command from a cart.", P['dz_o'], 8000, 30, "1:45 AM"),
    (D(6, "02:08"), "The 508th west of the Merderet", "The 508th's serials 'had run headlong into the cloudbank a moment after crossing the coast'. From 2:08 they drop round DZ N and across the river: 2,183 men, of whom about 20 sticks were never accounted for. Of the 34 sticks dropped east of the Merderet, nine fall near Ste-Mère-Église and ten far off near St-Martin-de-Varreville. Many men come down in the flood.", (-2600, -1200), 10000, 30, "2:08 AM"),
    (D(6, "02:26"), "The 507th into the marsh", "From 2:26 the 507th comes down on DZ T. Many pilots overshoot by 1,000 to 1,500 yards into 'the swampy backwaters of the Merderet', and men find themselves 'in water several feet deep'; the water is shallow at most points and few are drowned. Ten planes drop about 160 men at Graignes, 18 miles south-east. About 6,400 men of the 82nd jumped between 1:45 and 2:45. About 4,700 came down on this map; the rest fell as far away as Valognes and Graignes. By midnight the division had about 2,100 of them in the groups shown here. The others hid, fought alone, were taken or killed, or found their units over the next three days.", (-1700, 900), 8000, 60, "2:26 AM"),
    (D(6, "04:00"), "Falley, and the gliders before dawn", "Shortly after four Lt. M. Brannen's party of the 508th kills General Falley, commander of the German 91st Luftlande-Division, and his adjutant on the road north of Picauville. Falley was driving back to his headquarters at the Château de Bernaville from a war game at Rennes. From 4:01 to 4:10 the Detroit mission's gliders come in for LZ O with the 80th Airborne Anti-Aircraft Battalion's 57-mm guns: about 37 of 52 reach the zone's vicinity, 17 to 23 land on or near it, and some 22 are destroyed.", (-1500, 0), 9000, 60, "shortly after 4 AM"),
    (D(6, "04:25"), "Ste-Mère-Église", "Lt. Col. Krause moved on the town 'just before four': 'We had 180 men and groups of 40 and 60 came in rapidly.' By 4:30 the 3rd Battalion 505th has occupied Ste-Mère-Église, and its garrison yields 'only about thirty prisoners and ten enemy dead'. Before daylight the main Cherbourg communication cable is cut. Vandervoort's 2nd Battalion formed on DZ O's north side at 4:10.", SME, 2500, 30, "4:30 AM"),
    (D(6, "05:00"), "Dawn at La Fière", "At about 4:30 Lt. Cols. Maloney and Ostberg reported to Brig. Gen. Gavin with about 150 men of the 507th on the railway embankment north of La Fière. They come south down the railway, and Col. Lindquist reaches the D15 crossing 'at dawn' with about 100 of the 508th. A/505, which assembled within an hour of the drop, goes straight for the bridge. Germans hold the manor and houses east of it and the chapel at Cauquigny; the first rushes are 'repulsed by machine gun fire'. Across the flood Lt. Col. Timmes has about 40 men of the 507th at daylight, and meets Lt. Levy's 30.", (-1000, 100), 3500, 120, None),
    (D(6, "09:30"), "From the south", "By 9:30 Krause has cleaned out the town and holds it with about 360 men. 'At 0930 the enemy counterattacked Ste. Mère-Eglise from the south', from the salient that runs from Fauville to Turqueville: 'two companies of infantry supported by self-propelled guns and tanks'. Krause sends Company I, eighty men, at their western flank; it hits a convoy and destroys it with Gammon grenades. The 2nd Battalion comes back into the town at ten and takes positions north and east of it. At La Fière the 1st Battalion has held the bridge's east end since 8:30.", (2300, -100), 3500, 60, "9:30 AM"),
    (D(6, "10:25"), "Neuville-au-Plain", "Vandervoort left Lt. Turnbull's platoon of D Company, 42 men, at Neuville-au-Plain. At 10:30 it meets a German column of the 1058th Grenadiers 'which outnumbered them five to one', and holds it 'to a draw for eight hours'. Turnbull pulls out late in the afternoon with sixteen of his forty-two men. By evening the 1058th's advance elements are still north of Neuville.", (1200, 2900), 2500, 120, "10:30 AM"),
    (D(6, "12:00"), "Across the causeway", "At noon Lindquist orders an attack 'by all forces' at La Fière. B Company of the 508th is sent, belatedly, across the causeway; its survivors swim back. From 1:45 Capt. Schwartzwalder's G Company of the 507th, about 80 men, carries the attack across and goes on to Timmes, leaving the bridgehead at Cauquigny to four officers, Levy among them, and eight men. Gavin and Ostberg have taken 75 men south to the bridge at Chef-du-Pont, attacked at 11:30, and Maloney has followed with 75 more.", LAFIERE_VIEW, 2000, 120, "noon"),
    (D(6, "14:00"), "Tanks at Cauquigny", "In the early afternoon the 1057th Grenadiers counterattack from the west with the light tanks of Panzer-Abteilung 100, captured French Renaults. Levy's men disable two tanks with Gammon grenades at Cauquigny; two more try the causeway, and A/505's bazookas destroy both. 'Within the next hour' the west end is lost, and Levy's men fall back to Timmes. Maj. Kellam of the 1st Battalion 505th is killed at the bridge this day.", LAFIERE_VIEW, 2000, 60, None),
    (D(6, "17:00"), "Chef-du-Pont", "At Chef-du-Pont Capt. Creek counted 175 men once Maloney came up. 'At about 1700 the Chef-du-Pont force was stripped to a platoon': Creek is left with about 34, and shelling cuts them to twenty. In the evening a glider brings a 57-mm anti-tank gun, nearly a hundred men come down from La Fière, and a platoon crosses the bridge and digs in on the far side without opposition. At about eight Maloney brings 200 men to La Fière.", (-200, -2900), 3000, 120, "5:00 PM"),
    (D(6, "21:00"), "Gliders at dusk", "'The enemy had not been budged at 2100 when, on schedule, sixty C-47's appeared over the area with gliders in tow': the Elmira mission's first echelon, for LZ W, with C Battery of the 80th AA. Only two of the first serial's gliders land on the zone and twelve within a mile, under 'observed fire from mortars and an 88-mm. gun on high ground near Fauville'. Col. Raff's force from Utah, 90 glider riflemen and a tank company, has not cleared the way: it loses three tanks 'to enemy high-velocity fire' and spends the night near Les Forges. At 10:55 the second echelon brings the 319th and 320th Glider Field Artillery; Ridgway had LZ O marked, and their gliders come down north-east of it. Of 84 Horsas only 13 are left intact.", (2700, -1100), 6500, 60, "9:00 PM"),
    (D(6, "23:00"), "Hill 30", "West of the river Lt. Col. Shanley had only about 35 men of the 2nd Battalion 508th at dawn near Picauville. A German force of 'the strength of a battalion' of the 1057th held them till mid-afternoon, and by then about 200 had gathered. Maj. Warren's group of the 1st Battalion has grown from 45 to 100 south-west of Gueutteville. At 11:00 Shanley's whole force, organized into two companies, moves onto Hill 30, above the Chef-du-Pont causeway. By nightfall the division has about 30 percent of its men under control and 10 percent of its artillery.", (-2500, -1900), 3500, 300, "11:00 PM"),
    (D(7, "07:00"), "The 325th lands", "Wednesday 7 June. At 7:01 the Galveston mission's 434th Group releases 50 Wacos with the 325th Glider Infantry's headquarters over LZ W; the 1st Battalion's gliders, at 6:55, come down off this map near Ste-Marie-du-Mont. The Hackensack mission follows from 8:51 with the 2nd and 3rd Battalions, and there are 160 landing casualties in all. North of the town the Germans have resumed their attack at dawn.", (3000, -1700), 6000, 60, "7:00 AM"),
    (D(7, "08:00"), "La Fière, the second morning", "'At about 0800 the attack of elements of the enemy 1057th Regiment began to form' at Cauquigny. 'An hour or so later four Renault tanks led a German infantry advance across the bridge.' The leading tank is knocked out, and A/505 loses 'almost half of its combat effectives'. The fight 'was halted at last by a German request for a half-hour's truce to remove the wounded'.", LAFIERE_VIEW, 2000, 120, "8:00 AM"),
    (D(7, "11:00"), "Turqueville", "The 4th Division's 8th Infantry comes up from Utah. Its 1st Battalion hits Turqueville from the east, and Ost-Bataillon 795, Georgians, is 'talked into surrender by a Russian-speaking American captive': 174 prisoners. The 3rd Battalion is 'stopped hard at the Fauville-Ecoqueneauville ridge'. Until nine the division had been out of touch with higher headquarters; at ten Col. Lewis of the 325th reached it by radio. At noon Raff's force arrives at the division command post.", (4000, -300), 4500, 60, None),
    (D(7, "14:00"), "Tanks from the beach", "North of the town Sturm-Bataillon AOK 7 has carried the attack to the outskirts west of the highway, with the 1058th east of it and ten self-propelled guns of Panzerjäger 709. Ridgway, 'thinking that a German armored thrust was building up, called for assistance'. In the early afternoon Lt. Col. Hupfer's 746th Tank Battalion drives into the town and turns north, and Lt. Payne's lead tank sets the first enemy tank afire at Neuville. The 2nd Battalion 505th attacks astride the road with the tanks, and the 8th Infantry's 2nd Battalion makes contact in the town. The 1058th 'broke and pulled out in disorder'; 300 Germans are killed or taken. The tanks withdraw at nine 'for lack of infantry support'. The 1st Battalion 325th, '600 ready to operate at 2 PM', marches in to Chef-du-Pont by 4:15 and on to La Fière.", (1500, 1700), 5000, 300, None),
    (D(8, "08:00"), "North again, and Hill 30", "Thursday 8 June. The 505th 'began its advance northward at 0800' with the 8th Infantry. At two part of the Sturm-Bataillon counterattacks at Émondeville, and at Neuville 'The Germans yielded the town again after a sharp skirmish in mid-afternoon.' On Hill 30 Shanley's men are attacked in the morning. Two companies of the 508th under Taylor clear Carquebut, 'taking 135 prisoners', and Lindquist's force shifts to Chef-du-Pont, where Lt. Millsaps's 23-man patrol clears the west end of the causeway. At noon the division reports 'still only 2,100 effectives'.", (0, 0), 11000, 300, "8:00 AM"),
    (D(8, "23:00"), "The submerged road", "Late on the 8th two men from Timmes's force find 'a submerged but passable road' across the swamp. After dark the 1st Battalion 325th, under Maj. Sanford, goes north along the railway and crosses the river on the railway bridge to join Timmes. Col. Millett's column of the 507th moves east from Les Landes for the same place; fired on in the dark from the 'Grey Castle', it falls apart. Millett is captured, and 155 of the 400 he had assembled reach the lines. About 3:30 the glider battalion attacks south toward Cauquigny and is thrown back with heavy losses. Pfc. C. N. DeGlopper of C Company is killed covering the withdrawal; he is awarded the Medal of Honor.", (-1900, 1000), 4000, 300, "about 11 PM"),
    (D(9, "10:25"), "The causeway", "Friday 9 June. Gavin decides to force the crossing at La Fière from the east, with the 3rd Battalion 325th, brought up from Chef-du-Pont, to spearhead it. At 10:30 six 155-mm howitzers of the 345th Field Artillery and twelve Sherman tanks open fire; the barrage lasts fifteen minutes. 'At 1045 a round of smoke signaled the lifting of the artillery fire and the attack jumped off.' The smoke is 'not concentrated enough', and 'Only a handful of Company G led by Capt. John B. Sauls made the initial dash'; about 30 reach Cauquigny. An American tank hits an uncleared American minefield, and its hulk, with a wrecked German tank, chokes the causeway. Gavin commits Capt. Rae's company of the 507th. E Company follows G across and clears Cauquigny 'with comparative ease', and F follows to mop up.", LAFIERE_VIEW, 1500, 30, "10:30 AM"),
    (D(9, "12:00"), "Le Motey", "The gravest threat to the new bridgehead comes at Le Motey, where 'a German last-effort counterattack in the evening' is held; outposts are set up in Le Motey 'just before dark'. Late in the afternoon a group of the 508th crossed and mopped up south from Gueutteville, and the line now runs from Timmes in the north to Shanley on Hill 30. The causeway attack cost 185 men. From 6 June to 1 July the 82nd lost 4,480, 457 of them killed. At about four on 10 June the 90th Division's 357th Infantry crosses the causeway to drive west.", (-1900, -500), 6000, 300, None),
]
# Each chapter as the narrator speaks it (docs/specs/narration.md, Period scripts): the same facts in 1940s newsreel and
# radio copy, numbers written as they are said.
# Chapters whose line waits for the line before to end, so it is not cut off (docs/specs/narration.md, The line and
# its chapter). Their title and caption wait with it; the map does not.
JOINED = set()
# Chapters whose script is cut to fit its time on screen: it may leave facts out, and the panel still shows them.
BRIEF = set()

NARRATION = {
    "Pathfinders": "A quarter past one, the sixth of June, behind Utah Beach. The Eighty-second Airborne Division is coming down astride the Merderet. The Germans have flooded its bottoms, and from the air the shallow lake looks like a prairie. The division must take Sainte-Mère-Église, hold it, and force a way over the flood. The pathfinders for Drop Zone O land on or close to their zone. The team for Drop Zone N lands over a mile away. The team on Drop Zone T dares not show its lights.",
    "The 505th on DZ O": "A quarter to two. The Five-oh-fifth jumps on Drop Zone O, north-west of the town, under a bright moon. Most of its planes have climbed over the cloud bank on the coast, and about nine in ten of its sticks come down in the area. Lieutenant Colonel Vandervoort lands, and breaks his leg. He will command from a cart.",
    "The 508th west of the Merderet": "Eight minutes past two. The Five-oh-eighth's planes run headlong into the cloud bank. Its men come down scattered round Drop Zone N and across the river, many of them in the flood. Some twenty sticks are never accounted for.",
    "The 507th into the marsh": "Twenty-six minutes past two. The Five-oh-seventh comes down on Drop Zone T. Many pilots overshoot into the swampy backwaters of the Merderet, and men land in water several feet deep. At most points it is shallow, and few are drowned. Ten planes drop their men at Graignes, eighteen miles away. Of about six thousand four hundred men of the Eighty-second who jump, by midnight the division will have about two thousand one hundred in hand. The rest hide, fight alone, are taken or killed, or find their units over the next three days.",
    "Falley, and the gliders before dawn": "Shortly after four, north of Picauville. Lieutenant Brannen's party of the Five-oh-eighth kills General Falley, commander of the Ninety-first Luftlande-Division, as he drives back to his headquarters. From one minute past four, gliders come in with anti-tank guns. Some twenty-two are destroyed.",
    "Ste-Mère-Église": "Just before four, Lieutenant Colonel Krause moves on the town with a hundred and eighty men. More come in fast, in groups of forty and sixty. By half past four his battalion holds Sainte-Mère-Église. The garrison yields only about thirty prisoners and ten dead. Before daylight the main cable to Cherbourg is cut.",
    "Dawn at La Fière": "Dawn at La Fière, where a bridge and a causeway cross the flood. Paratroopers come south down the railway embankment: men of the Five-oh-seventh and Five-oh-eighth, with Brigadier General Gavin. A Company of the Five-oh-fifth goes straight for the bridge. Germans hold the manor and houses east of it, and the chapel at Cauquigny across the water. The first rushes are repulsed by machine gun fire. On the far side, Lieutenant Colonel Timmes has gathered about forty men.",
    "From the south": "Half past nine. Krause holds the town with about three hundred and sixty men. From the south comes a counterattack: two companies of infantry, with self-propelled guns and tanks. Krause sends a company of eighty men at its western flank. It hits a convoy, and destroys it with Gammon grenades. At ten Vandervoort's battalion comes back into the town, and takes the north and east of it.",
    "Neuville-au-Plain": "Half past ten, north of the town, at Neuville-au-Plain. Vandervoort has left Lieutenant Turnbull here with forty-two men. A German column of the Ten Fifty-eighth Grenadiers comes on, outnumbering them five to one. Turnbull holds it to a draw for eight hours, and pulls out late in the afternoon with sixteen men. By evening the Ten Fifty-eighth is still north of Neuville.",
    "Across the causeway": "Noon at La Fière. Lindquist orders an attack by all forces. A company of the Five-oh-eighth goes across the causeway, and its survivors swim back. At a quarter to two Captain Schwartzwalder's G Company of the Five-oh-seventh, about eighty men, carries the attack across. But it goes on to Timmes, and leaves the bridgehead at Cauquigny to four officers and eight men.",
    "Tanks at Cauquigny": "Early afternoon. The Ten Fifty-seventh Grenadiers counterattack from the west, behind captured French Renault tanks. At Cauquigny, Lieutenant Levy's men disable two with Gammon grenades. Two more try the causeway, and A Company's bazookas destroy both. But within the hour the west end is lost, and Levy's men fall back to Timmes. Major Kellam is killed at the bridge this day.",
    "Chef-du-Pont": "Five o'clock, at Chef-du-Pont, the other crossing to the south. Gavin's men attacked the bridge here before noon. Now the force is stripped to a platoon. Captain Creek is left with about thirty-four men, and shelling cuts them to twenty. In the evening a glider brings an anti-tank gun, help comes down from La Fière, and a platoon crosses the bridge and digs in on the far side, without opposition.",
    "Gliders at dusk": "Nine in the evening. Sixty transports come over on schedule, towing gliders, for a landing zone still under German fire. Only two of the first serial's gliders land on the zone. Mortars and an eighty-eight on high ground near Fauville fire on them. Colonel Raff's force from Utah Beach has not cleared the way. It has lost three tanks, and spends the night near Les Forges. At five to eleven the glider artillery comes in. Of eighty-four Horsas, only thirteen are left intact.",
    "Hill 30": "Eleven at night, west of the river. Lieutenant Colonel Shanley began the day near Picauville with about thirty-five men of the Five-oh-eighth. By afternoon about two hundred had gathered. Now he moves them onto Hill Thirty, above the Chef-du-Pont causeway. By nightfall the division has about thirty percent of its men under control, and ten percent of its artillery.",
    "The 325th lands": "Wednesday, the seventh, just after seven. Gliders bring in the Three Twenty-fifth Glider Infantry, with a hundred and sixty landing casualties in all. North of the town the Germans have resumed their attack at dawn.",
    "La Fière, the second morning": "Eight o'clock at La Fière. The Ten Fifty-seventh forms at Cauquigny. An hour or so later four Renault tanks lead a German infantry advance across the bridge. The leading tank is knocked out. A Company of the Five-oh-fifth loses almost half its combat effectives, and holds. The fight stops at last on a German request for a half-hour's truce, to remove the wounded.",
    "Turqueville": "The Fourth Division's Eighth Infantry comes up from Utah. At Turqueville, a battalion of Georgians in German service is talked into surrender by a Russian-speaking American captive: a hundred and seventy-four prisoners. At the Fauville ridge the advance is stopped hard. At noon Raff's force reaches the division command post.",
    "Tanks from the beach": "North of the town, the Germans have carried the attack to the outskirts: a storm battalion west of the highway, the Ten Fifty-eighth east of it, and ten self-propelled guns. Ridgway, thinking a German armored thrust is building up, calls for help. In the early afternoon Lieutenant Colonel Hupfer's Seven Forty-sixth Tank Battalion drives into the town and turns north. Vandervoort's paratroopers attack beside the tanks. The Ten Fifty-eighth breaks and pulls out in disorder. Three hundred Germans are killed or taken.",
    "North again, and Hill 30": "Thursday, the eighth. The Five-oh-fifth goes north with the Eighth Infantry, and Neuville is taken again after a sharp skirmish. On Hill Thirty, Shanley's men are attacked. Two companies of the Five-oh-eighth clear Carquebut, and take a hundred and thirty-five prisoners. Still the division reports only two thousand one hundred effectives. And the causeway at La Fière is still shut.",
    "The submerged road": "Late on the eighth, two of Timmes's men find a submerged but passable road across the swamp. After dark a glider battalion crosses the river on the railway bridge to join him. Colonel Millett's column of the Five-oh-seventh, heading for the same place, is fired on in the dark and falls apart. Millett is captured. About half past three the glider battalion attacks south toward Cauquigny, and is thrown back with heavy losses. Private First Class DeGlopper is killed covering the withdrawal. He is awarded the Medal of Honor.",
    "The causeway": "Friday, the ninth. Gavin decides to force La Fière from the east. A battalion of the Three Twenty-fifth is to lead. Half past ten. Howitzers and twelve Shermans fire for fifteen minutes. At a quarter to eleven a round of smoke lifts the barrage, and the attack goes. The smoke is not concentrated enough. Only a handful of G Company, led by Captain Sauls, make the first dash, and about thirty reach Cauquigny. An American tank hits an uncleared American minefield, and its hulk, with a wrecked German tank, chokes the causeway. Gavin commits Captain Rae's company of the Five-oh-seventh. E Company follows G across, and clears Cauquigny with comparative ease.",
    "Le Motey": "That evening, at Le Motey, a German last-effort counterattack strikes the new bridgehead, and is held. By dark the line runs from Timmes in the north to Shanley on Hill Thirty. The causeway has cost a hundred and eighty-five men. Sainte-Mère-Église is held, and the way over the Merderet is open. The next afternoon the Ninetieth Division crosses, to drive west.",
}
assert set(NARRATION) == {c[1] for c in CHAPTERS}, "every chapter has a narration script, and no script lacks a chapter"
# Cues (ADR-0038): words of a chapter's line tied to a moment of the battle, a sound, or both, in the order they are
# spoken. `at` is the words; the cue's moment is the first of them. `t` is the time of the action they name, with the
# `unit` that acts and the `state` it is in: while the line is read, the clock follows the voice to it. A drop has no
# unit on the map until its men form (ADR-0011), so a drop's cue has a time and no unit. `sound` says what is heard, and
# `take` is the ww2 library take that stands in for it until Dave auditions it; a sound with no take is on the search list.
# To keep the map to the narrator, reconstructed hours were moved (sources, "Placed by inference"): Brannen fires at 4.05,
# A/505 sets off for the bridge at 5.08, Timmes forms at 5.45, the southern counterattack sets off at 9.28 and Krause's
# company at 9.35, the 1058th's column reaches Neuville at 10.30, B/508 crosses at 12.44, the tanks and Levy's fight at
# Cauquigny run 13.52 to 14.45, Chef-du-Pont is stripped at 17.07 and Creek crosses at 18.30, the Fauville guns open at
# 21.10, the tanks cross at 8.47 on the 7th and the truce comes at 10.00, the Georgians surrender at 11.20, Hupfer's tanks
# come in from 13.48, Carquebut falls at 9.05 on the 8th, Millett is fired on at 1.25 on the 9th, the 1/325 attack runs
# 3.25 to 4.45, and E Company crosses at 11.04. Ste-Mère-Église, Neuville-au-Plain and the causeway start five minutes
# early, and the two causeway chapters play faster, so each action falls on the words that tell it.
def cue(at_, t=None, unit=None, state=None, sound=None, take=None):
    c = dict(at=at_, t=fmt(sec(t)) if t else None, unit=unit, state=state, sound=sound, take=(take if "/" in take else f"ww2/{take}.m4a") if take else None)
    return {k: v for k, v in c.items() if v is not None}
def arrives(id, after, state):  # the time a unit next comes into `state` after `after`
    return next(k["t"] for k in KEYS[id] if sec(k["t"]) > sec(after) and k.get("state") == state)
def passes(id, after, p):  # the time a unit's key nearest point p, after `after`
    return min((k for k in KEYS[id] if sec(k["t"]) > sec(after)), key=lambda k: math.dist((k["x"], k["y"]), p))["t"]
BLAST = "common/blast-{}.m4a".format
CUES = {
    "Pathfinders": [cue("is coming down astride the Merderet", sound="C-47s overhead in the dark", take="transport-5")],
    "The 505th on DZ O": [cue("jumps on Drop Zone O", D(6, "01:46"), sound="the 505th's C-47s low over the zone", take="transport-16")],
    "The 508th west of the Merderet": [cue("run headlong into the cloud bank", sound="C-47s in cloud, engines straining", take="transport-17"),
                                       cue("come down scattered", D(6, "02:10"))],
    "The 507th into the marsh": [cue("comes down on Drop Zone T", D(6, "02:27"), sound="the 507th's C-47s over the marsh", take="transport-18")],
    "Falley, and the gliders before dawn": [
        cue("kills General Falley", D(6, "04:05"), "brannen", "firing", sound="a burst of American rifle and pistol fire into Falley's car", take="volley-23"),
        cue("gliders come in", D(6, "04:09"), sound="C-47 tugs low over the zone with Waco gliders", take="transport-19")],
    "Ste-Mère-Église": [cue("his battalion holds", D(6, "04:29"), "v3", "line"), cue("The garrison yields", D(6, "04:30"), "garrison", "surrender")],
    "Dawn at La Fière": [
        cue("come south down the railway embankment", D(6, "05:05"), "maloney", "column"),
        cue("goes straight for the bridge", D(6, "05:10"), "a505", "column"),
        cue("repulsed by machine gun fire", D(6, "05:40:30"), "lafiere", "firing", sound="German machine guns at the manor", take="mg-6"),
        cue("Timmes has gathered", D(6, "05:45"), "timmes", "line")],
    "From the south": [
        cue("comes a counterattack", D(6, "09:33"), "ost795e", "column"),
        cue("self-propelled guns", sound="German self-propelled guns firing on the town", take="gun-18"),
        cue("sends a company", D(6, "09:36"), "v3", "column"),
        cue("hits a convoy", D(6, "09:41"), "v3", "firing", sound="Gammon grenades bursting on the convoy", take=BLAST(6)),
        cue("comes back into the town", D(6, "09:57"), "v2", "column"),
        cue("takes the north and east", D(6, "10:00"), "v2", "line")],
    "Neuville-au-Plain": [
        cue("comes on", D(6, "10:30:30"), "i1058", "firing", sound="German machine guns opening on Turnbull's platoon", take="mg-7"),
        cue("holds it to a draw", D(6, "10:40"), "turnbull", "firing")],
    "Across the causeway": [
        cue("goes across the causeway", D(6, "12:46"), "b508", "charge"),
        cue("swim back", D(6, "13:03"), "b508", "retreat"),
        cue("carries the attack across", D(6, "13:45"), "g507", "charge")],
    "Tanks at Cauquigny": [
        cue("counterattack from the west", D(6, "14:02"), "pz100", "column"),
        cue("captured French Renault tanks", sound="light tanks clattering up the road behind the infantry"),
        cue("disable two with Gammon grenades", D(6, "14:10"), "levy", "firing", sound="Gammon grenades bursting on two tanks", take=BLAST(7)),
        cue("try the causeway", D(6, "14:16"), "pz100", "charge"),
        cue("bazookas destroy both", D(6, "14:25"), "a505", "firing", sound="bazooka rockets striking the two tanks", take=BLAST(8)),
        cue("fall back to Timmes", D(6, "14:45"), "levy", "retreat")],
    "Chef-du-Pont": [
        cue("stripped to a platoon", D(6, "17:08"), "ostberg", "column"),
        cue("shelling cuts them", D(6, "17:40"), "creek", "line", sound="German shells bursting round the bridge", take="heavy-2"),
        cue("crosses the bridge", D(6, "18:31"), "creek", "column")],
    "Gliders at dusk": [
        cue("come over on schedule", D(6, "21:04"), sound="sixty C-47s towing gliders over the landing zone", take="transport-1"),
        cue("Mortars", D(6, "21:10"), "ost795e", "firing", sound="mortar bombs bursting on the landing zone", take="heavy-5"),
        cue("an eighty-eight", D(6, "21:10:30"), sound="an 88-mm gun firing from the Fauville ridge", take="gun-15"),
        cue("lost three tanks", D(6, "21:20"), "raff_tk", "firing", sound="German high-velocity guns hitting the tanks", take="gun-14"),
        cue("the glider artillery comes in", sound="C-47s towing Horsas in the dark", take="transport-20")],
    "Hill 30": [cue("moves them onto Hill Thirty", arrives("shanley", D(6, "23:00"), "line"), "shanley", "line")],
    "The 325th lands": [
        cue("Gliders bring in", D(7, "07:02"), sound="C-47s towing Wacos over the landing zone", take="transport-16"),
        cue("resumed their attack", sound="German machine guns north of the town, far off", take="mg-14")],
    "La Fière, the second morning": [
        cue("four Renault tanks lead", D(7, "08:48"), "pz100", "charge", sound="light tanks clattering onto the causeway"),
        cue("leading tank is knocked out", D(7, "09:10:30"), "pz100", "firing", sound="the leading tank hit on the causeway", take=BLAST(9)),
        cue("The fight stops", D(7, "10:00:30"), "pz100", "retreat")],
    "Turqueville": [
        cue("talked into surrender", D(7, "11:20"), "ost795", "surrender"),
        cue("stopped hard", sound="German machine guns on the Fauville ridge", take="mg-8"),
        cue("reaches the division command post", D(7, "12:00"), "raff", "line")],
    "Tanks from the beach": [
        cue("drives into the town", D(7, "14:18"), "hupfer", "column", sound="the 746th's Shermans coming up the road into the town", take="engine-2"),
        cue("turns north", D(7, "14:25"), "hupfer", "column"),
        cue("attack beside the tanks", D(7, "14:30"), "v2", "line", sound="paratroopers' rifles and machine guns beside the tanks", take="volley-22"),
        cue("breaks and pulls out in disorder", D(7, "15:00"), "i1058", "rout")],
    "North again, and Hill 30": [
        cue("goes north with the Eighth Infantry", D(8, "08:05"), "v3", "column"),
        cue("Shanley's men are attacked", sound="German machine guns on Hill 30", take="mg-6"),
        cue("clear Carquebut", D(8, "08:50"), "carq", "firing", sound="the 508th's rifles in Carquebut", take="volley-24"),
        cue("take a hundred and thirty-five prisoners", D(8, "09:05"), "carq", "surrender")],
    "The submerged road": [
        cue("crosses the river on the railway bridge", passes("g1_325", D(8, "22:50"), RAILBRIDGE), "g1_325", "column"),
        cue("fired on in the dark", D(9, "01:30"), "g1057c", "firing", sound="German machine guns from the Grey Castle", take="mg-7"),
        cue("falls apart", D(9, "01:50"), "millett", "rout"),
        cue("attacks south toward Cauquigny", D(9, "03:25"), "g1_325", "line", sound="the glider battalion's rifles and machine guns", take="mg-18"),
        cue("thrown back with heavy losses", D(9, "03:56"), "g1_325", "retreat")],
    "The causeway": [
        cue("Howitzers", D(9, "10:30:15"), sound="six 155-mm howitzers firing on Cauquigny", take="gun-6"),
        cue("twelve Shermans fire", sound="the Shermans' 75-mm guns", take="gun-2"),
        cue("the attack goes", D(9, "10:45"), "g325g", "charge", sound="German machine guns sweeping the causeway", take="mg-8"),
        cue("about thirty reach Cauquigny", D(9, "11:00"), "g325g", "firing"),
        cue("hits an uncleared American minefield", D(9, "11:01"), "hupfer", "firing", sound="a mine going off under a tank", take=BLAST(10)),
        cue("commits Captain Rae's company", D(9, "11:10:30"), "ostberg", "column"),
        cue("E Company follows G across", D(9, "11:16"), "g3_325", "column"),
        cue("clears Cauquigny", D(9, "11:20"), "g3_325", "firing", sound="American rifles and machine guns clearing the hamlet", take="volley-23")],
    "Le Motey": [cue("strikes the new bridgehead", sound="German machine guns and mortars at Le Motey", take="mg-14")],
}
assert set(CUES) <= set(NARRATION), set(CUES) - set(NARRATION)
events = [dict(t=t, title=a, text=b, narration=NARRATION[a], **({"joined": True} if a in JOINED else {}), **({"brief": True} if a in BRIEF else {}), at=list(at_), view=v, speed=s, **({"when": w} if w else {}), **({"cues": CUES[a]} if a in CUES else {})) for t, a, b, at_, v, s, w in CHAPTERS]
for e in events:  # without `when` the card speaks the nearest hour (chapterWhen in the page), so it must be near the frame's clock
    s = sec(e["t"]) % 86400; hh = [n % 12 or 12 for n in (int(s // 3600), int(s // 3600) + 1)]; num = re.search(r"\d+", e.get("when", ""))
    assert not num or int(num[0]) in hh, (e["t"], e["when"], "the card's hour is not the frame's")
    assert "when" in e or abs(s - math.floor(s / 3600 + 0.5) * 3600) <= 15 * 60, (e["t"], e["title"], "give it a when")
    assert e["speed"] in (1, 2, 5, 10, 20, 30, 60, 120, 300, 600, 1800, 3600, 7200), (e["title"], e["speed"], "not a speed the menu offers (sim.js SPEEDS)")
assert [sec(e["t"]) for e in events] == sorted(sec(e["t"]) for e in events)
OUTCOME = {"result": "American victory: the 82nd held Ste-Mère-Église and on 9 June forced the La Fière causeway", "losses": [
    ["american", "The 82nd Airborne Division, 6 June to 1 July: 4,480 (457 killed, 1,440 wounded, 2,571 missing, 12 captured), by VII Corps's G-1 reports. D-Day alone: 1,259, including 156 known killed and 756 missing; the first estimate was about four thousand. The causeway attack on 9 June: 185. The 325th's glider landings: 160."],
    ["german", "No German unit totals were found. On 6 June about thirty were taken and ten killed in Ste-Mère-Église; on 7 June 174 Georgians surrendered at Turqueville and 300 were killed or taken north of the town; on 8 June 135 were taken at Carquebut. General Falley, commanding the 91st Luftlande-Division, was killed on the first morning."]],
    "note": "Clock times are British Double Summer Time (GMT+2). The groups drawn are the men the sources place: about half the paratroopers who came down on this map are in none of them."}
SOURCES = [
    "<i>Utah Beach to Cherbourg (6-27 June 1944)</i>, American Forces in Action (Historical Division, War Department, 1947), <a href='https://www.ibiblio.org/hyperwar/USA/USA-A-Utah/' target='_blank'>HyperWar</a>: chapters 1 to 7, appendices B and D, and maps 6, 7, 11, 22, 23 and VI.",
    "Gordon A. Harrison, <a href='https://www.ibiblio.org/hyperwar/USA/USA-E-XChannel/USA-E-XChannel-7.html' target='_blank'><i>Cross-Channel Attack</i></a> (OCMH, 1951), chapters VII to X.",
    "John C. Warren, <a href='https://archive.org/details/AirborneOperationsInWorldWarIIEuropeanTheater' target='_blank'><i>Airborne Operations in World War II, European Theater</i></a> (USAF Historical Study 97, 1956): the serials, their times and where they dropped, the glider missions.",
    "82nd Airborne Division, 'Action in Normandy' after-action report (<a href='https://unithistories.com/units/82nd%20Abn.Div%20AAR%20june%201944.php' target='_blank'>unithistories.com</a>), and its <a href='https://www.ibiblio.org/hyperwar/USA/82nd-DDay/index.html' target='_blank'>debriefing conference</a> of 13 August 1944: Gavin, Ekman, Krause, Vandervoort, Shanley, Warren, Mendez, Kuhn and Boyd.",
    "505th Parachute Infantry after-action reports and Lt. J. Dolan's 1959 letter, Cornelius Ryan papers, Ohio University (fromthepage.com); the 508th's <a href='https://archive.508thpir.org/odessey/france/spcl_ops/normany_ops_01.htm' target='_blank'>'Normandy operations'</a>; Capt. J. T. Joseph's monograph on the 507th's pathfinders; Capt. R. E. Creek's account of Chef-du-Pont (thedropzone.org); the division's consolidated casualty report (airborneinnormandy.com).",
    "S. L. A. Marshall's 1944 unit study of La Fière (the Levy study) and 'Affair at Hill 30' (1948), with Shanley's 1993 rebuttal. <i>Night Drop</i> was not read.",
    "Secondary, for figures the records do not give: airborneinnormandy.com's La Fière pages; Keith Nightingale, 'The taking of La Fière bridge' (<i>Small Wars Journal</i>); HistoryNet, 'Capturing the La Fière causeway'; ArmchairGeneral, 'Walk where they fought: La Fière'; dday-overlord.com; Wikipedia's 'Mission Boston', 'Order of battle for the American airborne landings in Normandy', 'Wilhelm Falley' and 'Charles N. DeGlopper' (read 26 November 2026).",
    "Places and roads: OpenStreetMap contributors (ODbL), fetched 26 November 2026. The 1944 N13 is drawn through the town on today's D974. Sunrise 6:01 and sunset 10:08 PM for 6 June from the NOAA formulae.",
    "Terrain: " + T["source"] + ", 30 m. A surface model: hedgerows, woods and buildings stand above the ground. The flood is the model's valley floor at or below 2.5 m joined to the Merderet below La Fière, the level that makes the La Fière causeway the 500 yards the sources give; the causeways and the railway embankment are raised above it.",
    "Placed by inference, not from the sources: where and when each group formed after the drop, and the zone each drop's men came down in; each serial's share of Warren's drop times; the routes between recorded places; the Germans at La Fière manor (30) and at the Chef-du-Pont bridge (40), whose units and strengths are not recorded; the battalions of the 1057th and 1058th, drawn at 700 each; Ost-Bataillon 795 split into the 174 who surrendered at Turqueville and 226 on the Fauville ridge; the 300 Germans lost north of the town on 7 June split between the 1058th and the Sturm-Bataillon; the 185 lost on the causeway drawn as 70 of G Company, 78 of the rest of the 3rd Battalion 325th and Rae's 32; the 'Grey Castle' as the Château d'Amfreville; and Raff's road to the division command post by Chef-du-Pont.",
    "Where this plan departs from the research note: the garrison of Ste-Mère-Église is drawn as the 40 the record counts, not 60; Panzer-Abteilung 100 has eight tanks, not six, so four can lead the attack of 7 June after four were lost on the 6th; the later arrivals at La Fière at 20:00 on 6 June are 84 (UTC's 200 less the 116 who came back from Chef-du-Pont), drawn joining Ostberg's group, which becomes Rae's company; G/507 rises to Marshall's 80 before its crossing; the glider artillery of Elmira's second echelon is drawn formed at 23:45, not at 05:00 on 7 June, so the quiet night passes in time-lapse. The pathfinders, Brannen's party and the 795th's ridge companies are not drawn after their last recorded act.",
]

battle = dict(
    id="sainte-mere-eglise", name="Ste-Mère-Église and La Fière", date="1944-06-06", dateText="6 to 9 June 1944",
    place="Ste-Mère-Église and the Merderet, Manche, Normandy, France",
    origin=dict(lat=LAT0, lon=LON0), extent=2 * HALF_EXTENT, start=START, end=END, sunrise="06:01", sunset="22:08", speed=300, lapse=7200, menPerDot=10,
    water=WATER, terrainExaggeration=2.5, contourInterval=5, trees=dict(density=0.0003, clear=list(TOWNS.values())), fields=FIELDS,
    wind=dict(x=0.4, y=0.1), view=dict(x=0, y=0, width=2 * HALF_EXTENT),
    sides=dict(american=dict(name="Americans (82nd Airborne Division, Ridgway; the 4th Division's 8th Infantry and 746th Tank Battalion)", color="#3a5f9e", light="#7d9bd0", dark="#1d3561"),
               german=dict(name="Germans (91st Luftlande-Division, Falley; the 709th Division's units; Sturm-Bataillon AOK 7)", color="#b8322a", light="#de5d50", dark="#5c1712")),
    features=features, units=units, events=events, outcome=OUTCOME, sources=SOURCES,
)
battle["sound"] = {"kit": {"american": "us", "german": "de"}}
json.dump(battle, open(HERE + "battle.json", "w"), indent=1, ensure_ascii=False)
print(len(units), "units,", len(events), "chapters,", len(features), "features,", len(flood), "flood cells,", f"causeway {CW_WIDTH} m")
# Which units each chapter's frame holds at its moment, so a caption never names a unit the camera leaves out.
for e in events:
    r = e["view"] / 2; inside = [u["id"] for u in units if state_at(u["id"], e["t"]) not in (None, "hidden") and abs(pose(u["id"], e["t"])[0] - e["at"][0]) <= r and abs(pose(u["id"], e["t"])[1] - e["at"][1]) <= r]
    print(f"{e['t']} {e['title']}: {' '.join(inside)}")
