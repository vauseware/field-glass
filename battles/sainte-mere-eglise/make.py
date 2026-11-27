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
    label("Falley killed (about here)", P['falley'], dx=-200, dy=-100, **{"from": D(6, "04:00")}),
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
    ("garrison", "german", "Garrison", "The German garrison of Ste-Mère-Église (unit not recorded)", "", "infantry", 60, {}),
    ("battery", "german", "AR 191 bty", "A battery of Artillerie-Regiment 191, emplaced south of the town", "Oberstleutnant H. Kiewitt (regiment)", "artillery", 80, dict(guns=4)),
    ("ost795", "german", "Ost-Btl 795", "Ost-Bataillon 795 (Georgian) at Turqueville", "Hauptmann Stiller", "infantry", 174, {}),
    ("ost795e", "german", "795 (Fauville)", "Ost-Bataillon 795's companies on the Fauville-Écoquenéauville ridge, and the salient's other troops", "", "infantry", 226, {}),
    ("carq", "german", "Carquebut", "The German troops at Carquebut (unit not recorded)", "", "infantry", 150, {}),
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
# ==== STRENGTH CHECKS ====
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

# ==== CHAPTERS ====
CHAPTERS = []
events = [dict(t=t, title=a, text=b, at=list(at_), view=v, speed=s, **({"when": w} if w else {})) for t, a, b, at_, v, s, w in CHAPTERS]
for e in events:  # without `when` the card speaks the nearest hour (chapterWhen in the page), so it must be near the frame's clock
    s = sec(e["t"]) % 86400; hh = [n % 12 or 12 for n in (int(s // 3600), int(s // 3600) + 1)]; num = re.search(r"\d+", e.get("when", ""))
    assert not num or int(num[0]) in hh, (e["t"], e["when"], "the card's hour is not the frame's")
    assert "when" in e or abs(s - math.floor(s / 3600 + 0.5) * 3600) <= 15 * 60, (e["t"], e["title"], "give it a when")
    assert e["speed"] in (1, 2, 5, 10, 20, 30, 60, 120, 300, 600, 1800, 3600, 7200), (e["title"], e["speed"], "not a speed the menu offers (sim.js SPEEDS)")
assert [sec(e["t"]) for e in events] == sorted(sec(e["t"]) for e in events)
OUTCOME = {"result": "", "losses": []}
SOURCES = ["Terrain: " + T["source"] + "."]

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
json.dump(battle, open(HERE + "battle.json", "w"), indent=1, ensure_ascii=False)
print(len(units), "units,", len(events), "chapters,", len(features), "features,", len(flood), "flood cells,", f"causeway {CW_WIDTH} m")
# Which units each chapter's frame holds at its moment, so a caption never names a unit the camera leaves out.
for e in events:
    r = e["view"] / 2; inside = [u["id"] for u in units if state_at(u["id"], e["t"]) not in (None, "hidden") and abs(pose(u["id"], e["t"])[0] - e["at"][0]) <= r and abs(pose(u["id"], e["t"])[1] - e["at"][1]) <= r]
    print(f"{e['t']} {e['title']}: {' '.join(inside)}")
