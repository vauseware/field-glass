# Builds battles/fort-fisher/battle.json. Run from the repo root: python3 battles/fort-fisher/make.py
# Local metres from 33.9690N 77.9240W (x east, y north). The 4 km square holds the L of the fort, Battery Buchanan at
# the tip of Federal Point (-1598,-962), the beach north of the fort where the naval column formed, and the inshore
# fleet. The landing beach of 13 January near Myrtle Sound (four miles north), Terry's line from Battery Anderson to the
# river and Hoke's division at Sugar Loaf lie beyond the north edge; the Union columns come on there. Shepherd's Battery,
# the Northeast Bastion and Battery Buchanan are the Coast Survey's points; the traverses are spaced evenly along the
# 385 m between the first two; the sea face and the Mound Battery are placed from Comstock's two sheets of 1865, which
# disagree by about 300 m on the Mound, so it is put between them, about 1,000 m from the bastion. Since 1865 the sea
# has taken the bastion, 2,100 ft of the sea face and 100 ft of the land face, and New Inlet, south of Buchanan, has
# closed: the DEM is raised to beach height over the lost strip and the inlet is drawn as a water polygon.
import json, math
HERE = "battles/fort-fisher/"
LAT0, LON0 = 33.9690, -77.9240

# ---- terrain: the 3DEP tiles return noise over open water; the 1865 beach and sea face are raised from the sea ----
T = json.load(open(HERE + "terrain.json"))
COLS, SP = T["cols"], T["spacing"]; HALF = COLS * SP / 2
def inside(x, y, poly):
    c = False
    for i in range(len(poly)):
        (xa, ya), (xb, yb) = poly[i], poly[i - 1]
        if (ya > y) != (yb > y) and x < xa + (xb - xa) * (y - ya) / (yb - ya): c = not c
    return c
# The strip the sea took: 100 m of beach outside the land face and north of it, and the sea face down to the Mound.
LOST = [(1120, 1000), (1050, 500), (900, 250), (760, 30), (560, -420), (260, -920), (120, -1020), (-100, -1020), (-100, -600), (400, -60), (650, 350), (800, 1000)]
before = list(T["z"])
Z = [v if -5 < v < 50 else -1.0 for v in T["z"]]      # nodata, NaN and garbage over the sea
land = {i for i, v in enumerate(Z) if v > 0.3}
seen = set()
for s in land:                                           # drop specks of "land" in the sea: components under 60 cells
    if s in seen: continue
    comp, stack = [], [s]; seen.add(s)
    while stack:
        i = stack.pop(); comp.append(i)
        for j in (i - 1, i + 1, i - COLS, i + COLS):
            if j in land and j not in seen and abs(j % COLS - i % COLS) <= 1: seen.add(j); stack.append(j)
    if len(comp) < 60:
        for i in comp: Z[i] = -1.0
for i, v in enumerate(Z):
    x, y = (i % COLS + 0.5) * SP - HALF, HALF - (i // COLS + 0.5) * SP
    if v < 1.5 and (inside(x, y, LOST) or math.dist((x, y), (-1598, -962)) < 75): Z[i] = 2.0   # the 1865 beach, barely above the tide, and Buchanan's eroded mound
T["z"] = Z
if T["z"] != before: json.dump(T, open(HERE + "terrain.json", "w"), separators=(",", ":"))

# ---- geography ----
SHEP, BASTION, HQ, BUCHANAN = (415, 334), (675, 50), (533, 41), (-1598, -962)   # Coast Survey points and the UDC column
MOUND, PULPIT, HOLLAND = (120, -880), (610, -90), (840, 480)                        # see the header; Holland is "500 yards north of the fort", up the beach
GATE = (392, 356)            # the River Road gate at the river end of the land face, over the slough by a causeway and bridge
FACE = (BASTION[0] - SHEP[0], BASTION[1] - SHEP[1]); FL = math.hypot(*FACE)        # the land face, 385 m, bearing 138
FU, FN = (FACE[0] / FL, FACE[1] / FL), (-FACE[1] / FL, FACE[0] / FL)               # along it, and its outward normal (north-east)
def face(f, d=0): return (round(SHEP[0] + FU[0] * f * FL + FN[0] * d), round(SHEP[1] + FU[1] * f * FL + FN[1] * d))  # f along the face, d metres outside it
IN = round(math.degrees(math.atan2(-FN[0], -FN[1])) % 360)   # the heading of an assault on the land face, 228
OUT = (IN + 180) % 360
ALONG = round(math.degrees(math.atan2(*FU)) % 360)            # along the face toward the bastion, 138
SEA = [BASTION, (700, 10), (640, -120), (560, -260), (470, -420), (380, -560), (290, -690), (200, -800), MOUND]   # the sea face to the Mound
def along(pts, d, w=0):  # d metres along a polyline from its first point, w metres to the right of it
    for a, b in zip(pts, pts[1:]):
        L = math.dist(a, b)
        if d <= L or b is pts[-1]:
            ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
            return (round(a[0] + ux * d + uy * w), round(a[1] + uy * d - ux * w))
        d -= L
def sea(d, w=0): return along(SEA, d, w)   # d metres down the sea face from the bastion, w metres inland of the curtain
RIVER_RD = [(640, 2000), (560, 1500), (470, 1000), (430, 700), (410, 480), GATE]  # the road down the peninsula to the river gate
BEACH = [(1180, 2000), (1120, 1500), (1020, 1000), (900, 600), (800, 300), (720, 120)]  # the 1865 beach north of the bastion
WHARF = (-1480, -900)        # Buchanan's steamer wharf, on the river side
PLAIN = [sea(500, 45), sea(900, 45), (-300, -920), (-1100, -940), WHARF]   # the way across the sand plain from the fort to Buchanan
ROUTE = [face(0.95, -40), sea(150, 45), sea(400, 45), sea(650, 45), sea(900, 45)] + PLAIN[2:]   # the retreat: inside the sea face, then the plain
def onward(pts, p):  # the waypoints of `pts` beyond the point of it nearest `p`
    best, s0, run = None, 0, 0
    for a, b in zip(pts, pts[1:]):
        L = math.dist(a, b); f = max(0, min(1, ((p[0] - a[0]) * (b[0] - a[0]) + (p[1] - a[1]) * (b[1] - a[1])) / (L * L)))
        d = math.dist(p, (a[0] + f * (b[0] - a[0]), a[1] + f * (b[1] - a[1])))
        if best is None or d < best: best, s0 = d, run + f * L
        run += L
    out, run = [], 0
    for i, q in enumerate(pts):
        if i: run += math.dist(pts[i - 1], q)
        if run > s0 + 30: out.append(q)
    return out
def rect(c, h, w, d, back=0):  # a rectangle w across the heading h, from `back` to d along it
    s, co = math.sin(math.radians(h)), math.cos(math.radians(h))
    return [[round(c[0] + a * co + b * s), round(c[1] - a * s + b * co)] for a, b in [(-w / 2, back), (w / 2, back), (w / 2, d), (-w / 2, d)]]
def ship(c, L=70, W=16, rot=0):
    co, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    return [[round(c[0] + co * dx - s * dy), round(c[1] + s * dx + co * dy)] for dx, dy in [(-L / 2, -W / 2), (L / 2 - 8, -W / 2), (L / 2, 0), (L / 2 - 8, W / 2), (-L / 2, W / 2)]]
def ellipse(c, a, b, n=16): return [[round(c[0] + a * math.cos(2 * math.pi * i / n)), round(c[1] + b * math.sin(2 * math.pi * i / n))] for i in range(n)]

# ---- the clock: 13 to 15 January 1865 ----
def D(day, hm): return f"1865-01-{day:02d} {hm}"
def sec(t): h, m = map(int, t[11:].split(":")); return ((int(t[8:10]) - 13) * 24 + h) * 3600 + m * 60   # seconds from midnight on the 13th
def fmt(s): m = round(s / 60); return D(13 + m // 1440, f"{m % 1440 // 60:02d}:{m % 60:02d}")
def plus(t, mins): return fmt(sec(t) + mins * 60)
def K(t, p, **kw): return dict(t=t, x=round(p[0]), y=round(p[1]), **kw)
def heading(a, b): return round(math.degrees(math.atan2(b[0] - a[0], b[1] - a[1])) % 360)
def march(t0, t1, pts, state="column", **kw):  # keys along a path, times spread by distance; heading follows the path
    pts = [p for i, p in enumerate(pts) if i == 0 or math.dist(p, pts[i - 1]) > 5]
    if len(pts) < 2: return [K(t0, pts[0], state=state, **kw)]
    d = [0]
    for a, b in zip(pts, pts[1:]): d.append(d[-1] + math.dist(a, b))
    out = []
    for i, p in enumerate(pts):
        h = heading(p, pts[i + 1]) if i + 1 < len(pts) else out[-1]["h"]
        out.append(K(fmt(sec(t0) + (sec(t1) - sec(t0)) * d[i] / d[-1]), p, h=h, **(dict(state=state, **kw) if i == 0 else {})))
    return out
def go(t0, t1, pts, h, state="line", moving="column", **kw): return march(t0, t1, pts, moving)[:-1] + [K(t1, pts[-1], h=h, state=state, **kw)]
units = []
def unit(id, side, short, name, commander, type, strength, keys, **extra):
    units.append(dict(id=id, side=side, name=name, short=short, commander=commander, type=type, strength=strength, keys=keys, **extra))
def U(id): return next(u for u in units if u["id"] == id)
us = lambda *a, **k: unit(a[0], "union", *a[1:], **k)
cs = lambda *a, **k: unit(a[0], "confederate", *a[1:], **k)
END = D(15, "22:30")

# ---- the fleet: Line No. 1, the ironclads and the ships that fit the frame, as batteries on the water over a hull ----
# They come in from the east on the morning of the 13th and fire through daylight on three days; on the 15th, after
# Terry's signal at three, the wooden ships lift their fire and the ironclads keep shelling the land face ahead of the
# assault. The sources give three, 3:25 and 3:30 for the lift; it is drawn at 3:06, in the chapter whose line tells it.
SHIPS = [("ironsides", "New Ironsides", "USS New Ironsides, broadside ironclad, the head of Line No. 1", "Commodore William Radford", 7, (1480, 420), 76),
         ("monadnock", "Monadnock", "USS Monadnock, double-turreted monitor", "", 4, (1530, 170), 68), ("canonicus", "Canonicus", "USS Canonicus, monitor", "", 2, (1570, -90), 68),
         ("saugus", "Saugus", "USS Saugus, monitor", "", 2, (1540, 660), 68), ("mahopac", "Mahopac", "USS Mahopac, monitor", "", 2, (1590, 900), 68),
         ("brooklyn", "Brooklyn", "USS Brooklyn, steam sloop, with the gunboats of Line No. 1", "Capt. James Alden", 6, (1850, 280), 72),
         ("gb1", "gunboat", "Gunboat of Line No. 1", "", 3, (1900, 560), 60), ("gb2", "gunboat", "Gunboat of Line No. 1", "", 3, (1900, 20), 60),
         ("gb3", "gunboat", "Gunboat of Line No. 1", "", 3, (1880, -260), 60), ("gb4", "gunboat", "Gunboat of Line No. 1", "", 3, (1850, -560), 60),
         ("gb5", "gunboat", "Gunboat of Line No. 1", "", 3, (1880, 860), 60), ("gb6", "gunboat", "Gunboat of Line No. 1", "", 3, (1860, 1180), 60)]
IRONCLADS = ("ironsides", "monadnock", "canonicus", "saugus", "mahopac")
ship_features = []
for id, short, name, cmd, guns, st, L in SHIPS:
    h = heading(st, BASTION); iron = id in IRONCLADS; p0 = (1995, st[1] + 60)
    # In from the east from 7:20, opening on the fort at 7:40 as they close; the hour they opened on the fort is not
    # recorded (the gunboats' 7:20 was on the peninsula four miles north).
    ks = [K(D(13, "07:20"), p0, h=h, state="column"), K(D(13, "07:40"), [p0[i] + (st[i] - p0[i]) * 20 / 70 for i in (0, 1)], state="firing", fire=0.6 if iron else 0.4),
          K(D(13, "08:30"), st, h=h), K(D(13, "17:15"), st, state="line")]
    ks += [K(D(14, "08:00"), st, state="firing", fire=0.6 if iron else 0.4), K(D(14, "17:15"), st, state="line")]
    ks += [K(D(15, "08:00"), st, state="firing", fire=0.8 if iron else 0.5)]
    # The shift of fire: Towle has Terry's signal at three "precisely"; the ships lift a few minutes after it.
    ks += [K(D(15, "15:06"), st, fire=0.3), K(D(15, "17:30"), st, state="line"), K(END, st)] if iron else [K(D(15, "15:06"), st, state="line"), K(END, st)]
    # Distribute the ships along the face [INF]. The ironclads shift
    # ahead of the assault towards the bastion at Terry's signal.
    for key in ks:
        if key.get("state") == "firing": key["aim"] = face(max(.1, min(.94, .65 - st[1]/1800)))
        if iron and key["t"] == D(15, "15:06"): key["aim"] = BASTION
    us(id, short, name, cmd, "artillery", guns * 15, ks, guns=guns)
    ship_features.append(dict(type="ship", poly=ship(st, L, 16 if iron else 13, 180 - h), **{"from": D(13, "08:30")}))  # broadside on, the hull along the shore

# ---- Union: the landing force comes on at the north edge on the evening of the 13th ----
# Terry's line from Battery Anderson to the river, two miles north of the fort, is beyond the frame: Paine's two
# brigades stand for it at the north edge, facing Hoke. Strengths are the division aggregates split evenly by brigade
# and regiment, since the returns by regiment were not found.
EDGE = (640, 1995)
def arrive(id, short, name, cmd, n, t_in, spot, h, state="line", **extra):
    path = [EDGE] + [p for p in RIVER_RD[1:] if p[1] > spot[1] + 60] + [spot]
    us(id, short, name, cmd, "infantry", n, go(t_in, plus(t_in, 40 + round(math.dist(EDGE, spot) / 60)), path, h, state), **extra)
arrive("paine2", "Ames's U.S.C.T.", "2nd Brigade, Paine's division: 4th, 6th, 30th and 39th U.S. Colored Troops, on the line facing Hoke", "Col. John W. Ames", 1640, D(13, "17:00"), (560, 1820), 0, ranks=8)
arrive("paine3", "Wright's U.S.C.T.", "3rd Brigade, Paine's division: 1st, 5th, 10th and 37th U.S. Colored Troops, on the line facing Hoke", "Col. Elias Wright", 1640, D(13, "17:20"), (1000, 1820), 0, ranks=8)
for id in ("paine2", "paine3"): U(id)["keys"].append(K(END, (U(id)["keys"][-1]["x"], U(id)["keys"][-1]["y"])))
# Ames's division bivouacs on the peninsula north of the fort; the 27th U.S.C.T. comes with it.
AMES = [  # id, short, name, commander, strength, bivouac
    ("ny3", "3rd N.Y.", "3rd New York (Curtis's brigade)", "", 350, (470, 1180)), ("ny112", "112th N.Y.", "112th New York (Curtis's brigade)", "", 350, (560, 1180)),
    ("ny117", "117th N.Y.", "117th New York (Curtis's brigade), whose colours went up on Shepherd's Battery", "", 350, (650, 1180)),
    ("ny142", "142nd N.Y.", "142nd New York (Curtis's brigade), which came within 75 yards of this battery on Christmas Day", "", 355, (740, 1180)),
    ("ny47", "47th N.Y.", "47th New York (Pennypacker's brigade)", "", 280, (480, 1290)), ("ny48", "48th N.Y.", "48th New York (Pennypacker's brigade)", "", 280, (570, 1290)),
    ("pa76", "76th Pa.", "76th Pennsylvania (Pennypacker's brigade)", "", 280, (660, 1290)),
    ("pa97", "97th Pa.", "97th Pennsylvania (Pennypacker's brigade); Pennypacker fell planting its colours on the third traverse", "", 290, (750, 1290)),
    ("pa203", "203rd Pa.", "203rd Pennsylvania (Pennypacker's brigade), which broke the sandbagged river gate", "", 285, (840, 1290)),
    ("in13", "13th Ind.", "13th Indiana (Bell's brigade), less its sharpshooters", "", 295, (500, 1400)), ("nh4", "4th N.H.", "4th New Hampshire (Bell's brigade)", "", 355, (590, 1400)),
    ("ny115", "115th N.Y.", "115th New York (Bell's brigade)", "", 355, (680, 1400)), ("ny169", "169th N.Y.", "169th New York (Bell's brigade)", "", 355, (770, 1400)),
]
BIV, STR = {r[0]: r[5] for r in AMES}, {r[0]: r[4] for r in AMES}
for n, (id, short, name, cmd, s, biv) in enumerate(AMES):
    arrive(id, short, name, cmd, s, plus(D(13, "17:40"), 6 * n), biv, 180, ranks=4)
us("sharps", "13th Ind. sharpshooters", "Sharpshooters of the 13th Indiana, within 175 yards of the western salient by two", "", "riflemen", 60,
   go(D(15, "12:30"), D(15, "14:00"), [(500, 1400), (470, 900), face(0.12, 160)], IN, "skirmish") + [K(D(15, "15:25"), face(0.12, 160), state="charge"), K(D(15, "15:33"), face(0.06, 20), state="firing", strength=52),
   K(D(15, "16:00"), face(0.06, -20), state="line"), K(END, face(0.06, -20))], loose=True)
ABBOTT = [("ct6", "6th Conn.", "6th Connecticut (Abbott's brigade)", "", 300, (880, 1560)), ("ct7", "7th Conn.", "7th Connecticut (Abbott's brigade)", "", 300, (970, 1560)),
          ("nh3", "3rd N.H.", "3rd New Hampshire (Abbott's brigade)", "", 300, (1060, 1560)), ("nh7", "7th N.H.", "7th New Hampshire (Abbott's brigade)", "", 300, (1150, 1560)),
          ("ny16ha", "16th N.Y. H.A.", "Detachment of the 16th New York Heavy Artillery, serving as infantry with Abbott", "", 294, (1240, 1560))]
for n, (id, short, name, cmd, s, biv) in enumerate(ABBOTT):
    arrive(id, short, name, cmd, s, plus(D(13, "19:00"), 6 * n), biv, 0, ranks=4)
arrive("usct27", "27th U.S.C.T.", "27th U.S. Colored Troops (Wright's brigade), sent down the sea face to Buchanan that night", "", 400, D(13, "19:30"), (860, 1680), 0, ranks=4)
PITS = [face(-0.05, 275), face(0.55, 275)]   # Curtis's rifle pits 300 yards north of the land face, dug on the 14th

# ---- Union: the assault, 15 January ----
# A front moves along the land face as the traverses fall: the first by 3:35, the third by 3:45, the fourth at four,
# the seventh by 4:45, the ninth in the evening, and the rest when the flank is turned. Regiments stand behind it in
# depth inside the parapet. The brigade losses are the official returns, split evenly.
FRONT = [(D(15, "15:35"), 0.06), (D(15, "15:45"), 0.19), (D(15, "16:00"), 0.25), (D(15, "16:45"), 0.44), (D(15, "20:00"), 0.56), (D(15, "20:40"), 0.8), (D(15, "21:00"), 0.95)]
def hold(back, lane, s, lost, start):  # a regiment following the front `back` of it, `lane` metres inside the face
    ks = []
    for i, (t, f) in enumerate(FRONT):
        if sec(t) < sec(start): continue
        ks.append(K(t, face(max(0.05, f - back), -lane), h=ALONG, state="firing" if i < len(FRONT) - 1 else "line", strength=s - round(lost * (i + 1) / len(FRONT))))
    return ks + [K(END, (ks[-1]["x"], ks[-1]["y"]))]
def assault(id, path, t_form, t_go, hit, back, lane, lost, reach=7):
    """Form in line at the end of `path` on the 15th, charge at `t_go` to `hit` on the face `reach` minutes later, then fight along it."""
    s = STR[id]
    U(id)["keys"] += go(t_form, plus(t_form, 60), path, IN) + [K(t_go, path[-1], state="charge"), K(plus(t_go, reach), hit, state="firing", strength=s - lost // 3)] \
        + hold(back, lane, s - lost // 3, lost - lost // 3, plus(t_go, 10))
# Curtis: deployed 300 yards north at two; the axemen cut the palisade at 3:25 and the brigade lodged on the western salient.
for n, (id, f) in enumerate([("ny117", 0.04), ("ny142", 0.14), ("ny112", 0.24), ("ny3", 0.34)]):
    assault(id, [BIV[id], (520 + 70 * n, 900), face(f, 270)], D(15, "13:00"), D(15, "15:25"), face(f * 0.6 + 0.02, 12), 0.04 + 0.06 * n, 25 + 18 * n, 57)
# Pennypacker at 3:35, overlapping Curtis's right: the 203rd Pennsylvania breaks the river gate, the rest go over the palisade.
for n, (id, f, back) in enumerate([("pa203", -0.08, 0.1), ("pa97", 0.02, 0.0), ("ny47", 0.12, 0.05), ("ny48", 0.22, 0.1), ("pa76", 0.32, 0.15)]):
    assault(id, [BIV[id], (500 + 70 * n, 900), face(f, 440)], D(15, "13:25"), D(15, "15:35"), GATE if id == "pa203" else face(max(0.02, f * 0.6), 12), back, 50 + 12 * n, 56,
            reach=5 if id == "pa203" else 7)
# Bell at 3:50 over the causeway at the river gate; Bell shot crossing it.
for n, id in enumerate(["in13", "nh4", "ny115", "ny169"]):
    s, t_go = STR[id], plus(D(15, "15:50"), 3 * n)
    U(id)["keys"] += go(D(15, "14:20"), D(15, "15:20"), [BIV[id], (560, 1000), (470, 1000), (445 + 10 * n, 640 + 50 * n)], 190) + [K(t_go, (445 + 10 * n, 640 + 50 * n), state="charge"), K(plus(t_go, 5), GATE), K(plus(t_go, 9), face(0.03 + 0.04 * n, -40), state="firing", strength=s - 10)] \
        + hold(0.0 + 0.04 * n, 110 + 12 * n, s - 10, 19, plus(t_go, 12))
# Abbott's brigade through the river gate at six; in the evening it goes back out the gate and along the outside of the
# face, between the palisade and the rifle pits, to turn the flank of the last traverses.
for n, (id, short, name, cmd, s, biv) in enumerate(ABBOTT):
    f0, f1 = 0.16 + 0.08 * n, 0.6 + 0.08 * n
    U(id)["keys"] += go(plus(D(15, "17:20"), 5 * n), plus(D(15, "18:05"), 5 * n), [biv, (470, 1000), (430, 700), (410, 480), GATE, face(f0, -110)], ALONG) \
        + march(plus(D(15, "19:30"), 4 * n), plus(D(15, "20:05"), 4 * n), [face(f0, -110), GATE, face(0.1, 70), face(f1 - 0.12, 70)]) \
        + [K(plus(D(15, "20:06"), 4 * n), face(f1 - 0.12, 70), state="charge", h=IN), K(plus(D(15, "20:18"), 4 * n), face(f1, 10), state="firing", strength=s - 6),
           K(D(15, "21:00"), face(f1, 10), state="line"), K(END, face(f1, 10))]
# The 27th U.S.C.T. down the beach to the empty bastion, then down the sea face to Buchanan at half past nine; the
# garrison surrenders there about ten.
U("usct27")["keys"] += [K(D(15, "20:55"), (860, 1680), state="column")] + march(D(15, "20:56"), D(15, "21:30"), [(860, 1680)] + BEACH[2:] + [BASTION])[1:] \
    + march(D(15, "21:31"), D(15, "22:05"), [BASTION] + ROUTE[1:-1] + [(-1340, -930)]) + [K(D(15, "22:10"), (-1340, -930), h=250, state="line", strength=395), K(END, (-1340, -930))]

# ---- Confederate: the garrison by sector, Hagood's men, Buchanan ----
# About 850 in the fort on the morning of the 13th and 700 more by steamer during the day, 1,550 by its sectors; Hagood's
# 350 make about 1,900 on the 15th. Lamb's deployment at 3:25: 250 at the western salient, 500 along the Northeast
# Bastion, Hagood's 350 in a commissary bombproof. The gun crews are the 36th North Carolina by sector; most land-face
# guns were in ruins by the night of the 14th. Terry's "some 400 prisoners" at the gate are the river end of the face.
BOMBARD = [(13, "09:00"), (14, "08:00"), (15, "08:00")]
REINF = D(13, "11:20")       # the 700 are in their sectors ("during the day"; the hour is not recorded)
def under_fire(p, h, n0, n, fall, fire=None):  # a sector of n0, n once the 700 are in, thinned by the shelling; a battery (fire given) answers the fleet by day
    ks = [K(D(13, "07:00"), p, h=h, state="line")]
    for day, t in BOMBARD:
        ks += [K(D(day, t), p, state="firing", fire=fire)] if fire else []
        if day == 13 and n != n0: ks += [K(plus(REINF, -1), p, strength=n0), K(REINF, p, strength=n)]
        ks += [K(D(day, "17:15" if day < 15 else "12:00"), p, state="line", strength=n - round(fall * (day - 12) / 3))]
    return ks
GIVE_UP = iter([(-1440, -900), (-1480, -950), (-1440, -1000), (-1540, -975), (-1400, -950), (-1520, -890), (-1560, -1000), (-1460, -1050)])
def to_buchanan(t0, p, n):  # the retreat from p down the sea face and across the sand plain to Buchanan at nine; the surrender about ten
    end = next(GIVE_UP)
    return [K(t0, p, state="retreat")] + march(plus(t0, 1), D(15, "21:45"), [p] + onward(ROUTE, p) + [end], "retreat")[1:] \
        + [K(D(15, "21:50"), end, h=70, state="line", strength=n), K(D(15, "22:01"), end, state="surrender"), K(END, end)]
cs("reinf", "From Wilmington", "About 700 men sent down from Wilmington by steamer to Buchanan's wharf on the 13th, who fill out the sectors", "", "infantry", 700,
   go(D(13, "10:10"), plus(REINF, -10), PLAIN[::-1] + [HQ], OUT) + [K(REINF, HQ, state="hidden")], ranks=8)
cs("salient", "Western salient", "The western salient: about 250 men at Shepherd's Battery", "Col. William Lamb", "infantry", 130,
   under_fire(face(0.08, -20), OUT, 130, 250, 20) + [K(D(15, "15:25"), face(0.08, -20), state="firing"), K(D(15, "15:33"), face(0.08, -20), strength=205), K(D(15, "15:36"), face(0.22, -25), state="retreat", h=OUT),
   K(D(15, "15:45"), face(0.3, -25), state="firing", strength=180), K(D(15, "16:00"), face(0.23, -20), state="charge"), K(D(15, "16:04"), face(0.33, -25), state="firing", strength=140),
   K(D(15, "16:45"), face(0.5, -25), strength=110), K(D(15, "20:00"), face(0.62, -25), strength=90), K(D(15, "20:40"), face(0.85, -30), strength=70)] + to_buchanan(D(15, "21:00"), face(0.85, -30), 65), ranks=4)
cs("gateguns", "Gate guns", "A Parrott rifle and a 12-pounder Napoleon at the river gate", "", "artillery", 20,
   [K(D(13, "07:00"), (408, 338), h=OUT, state="line"), K(D(15, "15:25"), (408, 338), state="firing"), K(D(15, "15:38"), (408, 338), state="surrender", strength=12), K(D(15, "16:30"), (408, 338), state="hidden")], guns=2)
cs("rivergate", "River-end crews", "The river end of the land face: about 400 men at the chambers between the gate and the sally port, cut off and taken when the gate broke", "", "infantry", 200,
   under_fire(face(0.25, -22), OUT, 200, 400, 40) + [K(D(15, "15:25"), face(0.25, -22), state="firing"), K(D(15, "15:38"), face(0.2, -30), state="surrender", strength=340), K(D(15, "16:00"), face(0.2, -30), state="hidden")], ranks=4)
cs("landface", "Land-face guns", "The land-face gun crews east of the sally port, 36th North Carolina: 24 guns among the traverses, most dismounted by the night of the 14th", "", "infantry", 50,
   under_fire(face(0.65, -14), OUT, 50, 100, 30) + [K(D(15, "15:25"), face(0.65, -14), state="firing"), K(D(15, "15:45"), face(0.65, -14), strength=60), K(D(15, "15:50"), face(0.58, -18), state="retreat", h=OUT),
   K(D(15, "16:00"), face(0.4, -18), state="charge"), K(D(15, "16:04"), face(0.55, -18), state="firing", strength=50), K(D(15, "16:45"), face(0.66, -18), strength=45), K(D(15, "20:00"), face(0.74, -18), strength=40),
   K(D(15, "20:40"), face(0.9, -25), strength=35)] + to_buchanan(D(15, "21:00"), face(0.9, -25), 30), ranks=4)
cs("bastion", "Bastion garrison", "The Northeast Bastion: about 500 men with Reilly's party, who broke the naval column", "Maj. Gen. W. H. C. Whiting; Col. Lamb", "infantry", 60,
   under_fire(face(0.95, -30), 30, 60, 300, 40) + [K(D(15, "15:14"), face(0.95, -30), h=OUT), K(D(15, "15:25"), face(0.95, -30), state="firing"), K(D(15, "15:50"), face(0.95, -30), strength=230),
   K(D(15, "16:45"), face(0.95, -30), strength=220), K(D(15, "20:00"), face(0.95, -30), strength=205),
   K(D(15, "20:30"), face(0.98, -60), state="retreat", h=200)] + to_buchanan(D(15, "20:50"), face(0.98, -60), 190), ranks=4)
cs("reilly", "Reilly's party", "About 150 men held at the bastion; Reilly led them back along the land face at half past four, two-thirds fell, and he carried Lamb and Whiting to Buchanan that night", "Maj. James Reilly", "infantry", 150,
   under_fire(face(0.9, -50), OUT, 150, 150, 10) + [K(D(15, "16:30"), face(0.9, -50), h=(ALONG + 180) % 360, state="charge"), K(D(15, "16:38"), face(0.47, -22), state="firing", strength=70),
    K(D(15, "16:44"), face(0.47, -22), state="retreat", h=ALONG, strength=50), K(D(15, "16:52"), face(0.9, -50), state="line", h=OUT)] + to_buchanan(D(15, "21:00"), face(0.9, -50), 45), ranks=4)
cs("seaface", "Sea-face guns", "The sea-face batteries and the Pulpit: 22 guns, 36th and 40th North Carolina", "", "infantry", 100,
   under_fire(sea(450, 30), heading(BASTION, (1800, 300)), 100, 190, 40) + [K(D(15, "15:25"), sea(450, 30), state="line")] + to_buchanan(D(15, "21:00"), sea(450, 30), 145), ranks=4)
cs("mound", "Mound guns", "The Mound Battery: two heavy guns on a mound 43 or 60 feet high, by one account or the other", "", "artillery", 40,
   under_fire(MOUND, 110, 40, 40, 10, fire=0.5) + [K(D(15, "15:25"), MOUND, state="line")] + to_buchanan(D(15, "21:00"), MOUND, 30), guns=2)
cs("buchanan", "Chapman's sailors", "Battery Buchanan: four guns and a Confederate Navy detachment, which left by boat at nine", "Capt. Robert T. Chapman, CSN", "artillery", 100,
   under_fire(BUCHANAN, 80, 100, 100, 5, fire=0.3) + [K(D(15, "14:30"), BUCHANAN, state="line"), K(D(15, "21:00"), BUCHANAN, state="column"), K(D(15, "21:10"), WHARF), K(D(15, "21:12"), WHARF, state="hidden")], guns=4)
cs("sc21", "21st S.C.", "21st South Carolina (Hagood's brigade), landed at Buchanan before dawn on the 15th", "", "infantry", 100,
   march(D(15, "05:00"), D(15, "05:45"), PLAIN[::-1]) + [K(D(15, "06:40"), HQ, h=OUT, state="line"), K(D(15, "15:25"), HQ, state="line"), K(D(15, "15:40"), HQ, state="column"), K(D(15, "15:50"), face(0.4, -60), h=OUT, state="firing"),
   K(D(15, "16:00"), face(0.3, -40), state="charge"), K(D(15, "16:04"), face(0.42, -50), state="firing", strength=75), K(D(15, "16:45"), face(0.55, -50), strength=65), K(D(15, "20:00"), face(0.68, -50), strength=60),
   K(D(15, "20:40"), face(0.9, -70), strength=55)] + to_buchanan(D(15, "21:00"), face(0.9, -70), 50), ranks=4)
cs("sc11", "11th and 25th S.C.", "11th and 25th South Carolina (Hagood's brigade): 250 who reached the fort from Buchanan at half past two, under the fleet's fire", "", "infantry", 250,
   go(D(15, "12:45"), D(15, "14:30"), PLAIN[::-1] + [face(0.6, -80)], OUT) + [K(D(15, "14:31"), face(0.6, -80), strength=235), K(D(15, "15:35"), face(0.6, -80), state="firing"),
   K(D(15, "16:00"), face(0.5, -60), state="charge"), K(D(15, "16:04"), face(0.62, -70), state="firing", strength=200), K(D(15, "16:45"), face(0.72, -70), strength=175), K(D(15, "20:00"), face(0.8, -70), strength=160),
   K(D(15, "20:40"), face(0.95, -90), strength=145)] + to_buchanan(D(15, "21:00"), face(0.95, -90), 140), ranks=4)

# ---- the naval column: 1,600 sailors and 400 marines on the beach north of the bastion ----
# Landed in the late morning (the hour is not recorded), worked forward in trenches, and charged the bastion in one mass at 3:25; stopped at the palisade
# below the bastion, a few men on the parapet, and routed up the beach. Losses are the Navy's return, 332 sailors and 61 marines, split by division.
NAVY = [("cushman", "Cushman's sailors", "1st Division of the naval landing party", "Lt. Cdr. Charles H. Cushman", 530, 0, 40, 111),
        ("parker", "Parker's sailors", "2nd Division of the naval landing party", "Lt. Cdr. James Parker", 530, 1, 110, 111),
        ("selfridge", "Selfridge's sailors", "3rd Division of the naval landing party", "Lt. Cdr. Thomas O. Selfridge Jr.", 530, 2, 180, 110),
        ("marines", "Dawson's marines", "4th Division, the marines, to cover the column with rifle fire", "Capt. Lucien L. Dawson, USMC", 400, 3, 320, 61)]
def on_beach(d): return (BEACH[-1][0] + 140 + d * 0.22, BASTION[1] + 150 + d * 0.97)  # d metres up the beach from the bastion, on the sand by the surf
for id, short, name, cmd, s, n, stop, lost in NAVY:
    land = (1150 + 60 * (n % 2), 1600 - 90 * n)
    us(id, short, name, cmd, "infantry", s, [K(plus(D(15, "10:45"), 5 * n), land, h=200, state="line")]
       + go(plus(D(15, "10:50"), 5 * n), plus(D(15, "14:30"), 5 * n), [land, on_beach(1000 + 120 * n), on_beach(620 + 110 * n)], heading(on_beach(600), BASTION))
       + [K(D(15, "15:25"), on_beach(620 + 110 * n), state="charge"), K(plus(D(15, "15:29"), n // 2), on_beach(stop), state="firing"), K(plus(D(15, "15:40"), n), on_beach(stop), state="rout", h=20, strength=s - lost // 2),
          K(plus(D(15, "15:58"), 2 * n), on_beach(900 + 120 * n), strength=s - lost), K(plus(D(15, "16:10"), 2 * n), on_beach(1050 + 120 * n), h=200, state="line"), K(END, on_beach(1050 + 120 * n))], ranks=6)

# ---- hold in place through long gaps, so the time-lapse engages over the bombardment days ----
# A turn in place takes its last two minutes; a move of more than three hours takes its last fifteen.
def add_holds(ks):
    out = []
    for a, c in zip(ks, ks[1:] + [None]):
        out.append(a)
        if c is None or a.get("state") == "hidden": continue
        moved = (a["x"], a["y"]) != (c["x"], c["y"]); turned = "h" in c and c["h"] != next((k["h"] for k in reversed(out) if "h" in k), c["h"])
        gap = sec(c["t"]) - sec(a["t"])
        if (moved and gap > 3 * 3600) or (turned and not moved and gap > 600): out.append(dict(t=plus(c["t"], -15 if moved else -2), x=a["x"], y=a["y"]))
    return out
for u in units:
    u["keys"] = add_holds(u["keys"])
    bad = [(a["t"], b["t"]) for a, b in zip(u["keys"], u["keys"][1:]) if sec(b["t"]) <= sec(a["t"])]
    assert not bad, (u["id"], bad)

# ---- ground ----
features = [
    # The skin hachures the right-hand side of a works line, so both faces run with the ditch on the right.
    dict(type="works", name="the land face", pts=[BASTION] + [face(i / 16) for i in range(15, 0, -1)] + [SHEP, (370, 372)], at=list(face(0.45, 75)), rot=-42),
    dict(type="works", name="the sea face", pts=SEA[::-1], at=[sea(600)[0] - 150, sea(600)[1]], rot=59),
    dict(type="redoubt", name="Shepherd's Battery", poly=rect(SHEP, IN, 44, 34, -10), at=[SHEP[0] - 175, SHEP[1] - 20]),
    *[dict(type="redoubt", poly=rect(face(i / 16), IN, 9, 10, -8)) for i in range(1, 16)],   # the fifteen traverses: the parapet's 25 ft and 30 ft back
    dict(type="redoubt", name="Northeast Bastion", poly=rect(BASTION, IN, 60, 50, -22), at=[BASTION[0] + 150, BASTION[1] - 30]),
    dict(type="redoubt", name="the sally-port redoubt", poly=rect(face(0.5, 14), OUT, 20, 16), at=[face(0.5, 150)[0] + 60, face(0.5, 150)[1]]),
    dict(type="redoubt", name="the Pulpit", poly=ellipse(PULPIT, 22, 18), at=[PULPIT[0] - 110, PULPIT[1] - 20]),
    *[dict(type="battery", poly=rect(sea(d), heading(sea(d), (1800, 300)) + 180, 26, 14)) for d in (330, 480, 630, 780)],   # the sea-face batteries on the curtain
    dict(type="redoubt", name="Mound Battery", poly=ellipse(MOUND, 32, 30), at=[MOUND[0] - 130, MOUND[1] - 60]),
    dict(type="redoubt", name="Battery Buchanan", poly=ellipse(BUCHANAN, 60, 38), at=[BUCHANAN[0] - 40, BUCHANAN[1] - 95]),
    dict(type="fence", name="palisade", pts=[(355, 385)] + [face(f, 15) for f in (0, 0.25, 0.5, 0.75, 1.0)] + [(740, 20)], at=list(face(0.88, 55)), rot=-42),
    dict(type="trench", name="Curtis's rifle pits", pts=PITS, at=[PITS[1][0] + 60, PITS[1][1] + 70], **{"from": D(14, "20:00")}),
    dict(type="road", name="the River Road", pts=RIVER_RD, at=[520, 1150], rot=-80),
    dict(type="road", pts=[GATE, (440, 230), HQ]), dict(type="road", pts=[HQ, sea(140, 60)] + PLAIN),
    dict(type="creek", name="the slough", pts=[(300, 520), (350, 440), (380, 400), (395, 370)]),
    dict(type="water", name="New Inlet", poly=[(-1995, -1150), (-1250, -1180), (-700, -1280), (-200, -1420), (250, -1560), (320, -1995), (-1995, -1995)], at=[-1200, -1600]),
    *ship_features,
    dict(name="headquarters", at=[HQ[0] - 10, HQ[1] - 40]), dict(name="River Road gate", at=[GATE[0] - 115, GATE[1] + 75]),
    dict(name="Battery Holland, Terry's post", at=[HOLLAND[0] + 40, HOLLAND[1] + 50]), dict(name="the beach", at=[1080, 1300], rot=-78),
    dict(name="Buchanan's wharf", at=[WHARF[0] + 30, WHARF[1] + 75]), dict(name="Federal Point", at=[-1500, -1120]),
    dict(name="Cape Fear River", at=[-900, 800], rot=-62), dict(name="the Atlantic", at=[1500, -1300], rot=-70),
    dict(name="to Myrtle Sound and the landing, four miles", at=[700, 1930]), dict(name="Terry's line, two miles north; Hoke at Sugar Loaf beyond it", at=[760, 1880]),
]

# Woods on the ocean side of the peninsula north of the fort, between the River Road and the dunes; open sand near the
# fort, along the beach and on the river side.
CLEAR = [[(-2000, -2000), (2000, -2000), (2000, 620), (830, 620), (720, 700), (600, 660), (460, 720), (-2000, 720)],
         [(-2000, 720), (460, 720), (510, 1000), (600, 1500), (680, 2000), (-2000, 2000)],
         [(2000, 620), (2000, 2000), (1100, 2000), (1040, 1500), (940, 1000), (830, 620)]]

# ---- chapters: (time, title, text, camera centre, metres across, playback speed, clock time the sources record or None) ----
CHAPTERS = [
    (D(13, "07:00"), "Fort Fisher", "An L of sand at the tip of Federal Point, guarding New Inlet and the blockade-runners' road to Wilmington. The land face runs some 1,300 feet from the river to the Northeast Bastion: a parapet 25 feet thick with twenty-odd guns in barbette among fifteen traverses, each a bombproof, a palisade in front and torpedo wires beyond it. The sea face runs about a mile down the beach to the Mound Battery; a mile of sand plain separates that from Battery Buchanan at the point. Colonel William Lamb built it and commands it.", [-300, -450], 3400, 300, None),
    (D(13, "07:10"), "Christmas 1864", "Three weeks earlier Butler and Porter tried it. A powder ship was blown up off the fort at 1:40 on the morning of 24 December without effect; 64 warships fired some 10,000 rounds that day and as many on Christmas Day. Curtis landed three miles north with 500 men, and 250 of the 142nd New York came within 75 yards of Shepherd's Battery, where Lieutenant Walling took a flag. Butler called it off at dark, and Curtis and 600 men were left on the beach until the 27th.", [430, 250], 2400, 300, None),
    (D(13, "07:20"), "The fleet returns", "At twenty past seven on 13 January the gunboats open on the peninsula four miles north, and the second bombardment begins. Porter has 58 warships and 627 guns; five ironclads close in on the land face, the wooden lines beyond them. Terry's provisional corps, 9,632 men on the returns, is in the transports.", [1200, 300], 3000, 300, "7:20 AM"),
    (D(13, "08:00"), "The landing", "At eight the landing begins near Myrtle Sound, beyond the north edge of this sheet, and is not opposed; Hoke's division, about 6,400 at Sugar Loaf, does not attack. The fleet fires all day. Inside the fort Lamb has about 850 men, and 700 more come in during the day.", [700, 1500], 2600, 120, "8:00 AM"),
    (D(13, "17:00"), "South toward the fort", "At five Terry moves south with Paine's two brigades of U.S. Colored Troops and two of Ames's. Between two and eight next morning a line is dug across the peninsula from Battery Anderson to the river, two miles north of the fort, and Paine holds it facing Hoke. By Terry's count 4,700 stay on that line and 3,300 are for the fort.", [700, 1500], 2600, 120, "5 PM"),
    (D(14, "16:45"), "Battery Holland", "Late on the 14th Terry and Comstock go forward to Battery Holland, 500 yards north of the fort, and Porter agrees to the plan: the army on the western salient, a column of sailors and marines on the bastion. By nightfall most of the land-face guns are in ruins.", [800, 500], 1800, 120, None),
    (D(15, "05:00"), "Hagood's men", "Before dawn on the 15th the 21st South Carolina lands at Battery Buchanan from the river. Of about 1,000 of Hagood's brigade sent, 350 reach the fort; the 11th and 25th come across the sand plain at half past two under the fleet's fire. With them the garrison is about 1,900.", [-600, -700], 3000, 120, None),
    (D(15, "08:00"), "The last bombardment", "From eight the fleet fires on the land face alone; by noon all but two 8-inch columbiads there are silenced. Terry is at Battery Holland by midday. The naval column lands on the beach north of the fort and works forward in trenches.", [900, 500], 2000, 120, "8 AM"),
    (D(15, "14:00"), "Three hundred yards", "By two the sharpshooters of the 13th Indiana are within 175 yards of the western salient and Curtis's brigade is deployed 300 yards north of the fort, Pennypacker and Bell behind it. The 11th and 25th South Carolina are still coming up the sea face from Buchanan under the fleet's fire.", [500, 100], 1800, 60, "2 PM"),
    (D(15, "15:00"), "The signal", "At three precisely, by Towle, Terry signals the Navy to shift its fire from the land face; the Malvern's whistle sounds at 3:25, and Terry's dispatch puts the lodgment at 3:30. The sources give three, 3:25 and 3:30 for the start. As the fire lifts Lamb puts 250 men at the western salient, 500 along the Northeast Bastion, and Hagood's 350 in a commissary bombproof.", [700, 250], 1200, 30, "3 PM"),
    (D(15, "15:25"), "The naval column", "Two thousand sailors and marines charge the Northeast Bastion up the beach in one mass. The 500 there stop it at the palisade below the bastion, and it breaks and runs back along the beach. The Navy loses 393 men here.", [800, 300], 1100, 20, "3:25 PM"),
    (D(15, "15:30"), "The western salient", "About a hundred axemen cut the palisade and Curtis's brigade goes over the parapet at Shepherd's Battery; the 117th New York's colours go up on it. The fight for the traverses begins.", [470, 330], 800, 30, "3:30 PM"),
    (D(15, "15:35"), "The river gate", "Pennypacker's brigade overlaps Curtis's right. The 203rd Pennsylvania breaks the sandbagged river gate, the palisade is cleared to the river and some 400 prisoners are taken. About 3:45 Pennypacker is shot down planting the 97th Pennsylvania's colours on the third traverse, the fifth by Towle's count.", [440, 330], 800, 30, "3:35 PM"),
    (D(15, "15:50"), "Bell", "Bell's brigade comes over the causeway at the gate; Bell is shot crossing it. At four Whiting leads a counterattack and falls wounded at the third traverse; the Federals take the fourth. More than 4,000 Union troops are now in the western salient.", [470, 300], 800, 30, "3:50 PM"),
    (D(15, "16:30"), "Traverse by traverse", "The ironclads shell the land face ahead of the Federals, and the garrison falls back toward the bastion. At half past four Lamb is wounded and carried to the Pulpit bombproof. Reilly leads about 150 men back along the face; two-thirds fall, and the rest go to the bastion. By a quarter to five seven traverses are held.", [560, 200], 800, 30, "4:30 PM"),
    (D(15, "17:12"), "Sunset", "The sun sets at twelve past five and the fight goes on among the traverses in the dark. Curtis is wounded at half past five.", [580, 180], 900, 60, "sunset"),
    (D(15, "18:00"), "Abbott", "At six Abbott's brigade, 1,494 men, comes through the river gate from Terry's line and forms inside the fort.", [460, 230], 1000, 60, "6 PM"),
    (D(15, "20:02"), "The last traverses", "In the evening Ames turns the flank of the remaining traverses, and the last of them falls within a few minutes; nine traverses are taken in all, and the garrison abandons the bastion for the sea face and the sand plain.", [600, 100], 1000, 60, None),
    (D(15, "21:00"), "Battery Buchanan", "At nine Reilly carries Lamb and Whiting to Battery Buchanan, where Chapman's sailors have left by boat. At half past nine the 27th U.S. Colored Troops comes down the sea face after them; Colquitt, sent by Bragg to take command, rows away as it passes the wharf.", [-700, -750], 2800, 120, "9 PM"),
    (D(15, "22:00"), "Surrender", "About ten o'clock the garrison surrenders at Buchanan and Whiting gives up the fort to Terry: 112 officers and 1,971 men, by Terry's count. The army's official loss is 664, the Navy's 393; the Confederates lost about 500 killed and wounded and the rest captured. Next morning the main magazine blows up and kills or wounds about 200 more. Wilmington's last port is shut.", [-900, -850], 2200, 120, "about 10 PM"),
]
# Each chapter as the narrator speaks it (docs/specs/narration.md, Period scripts): a spoken documentary story in the
# grave, unhurried voice of a Civil War veteran speaking from memory, grounded in the battle's record without reciting
# every brigade roster or footnote from `text`.
# Chapters whose line waits for the line before to end, so it is not cut off (docs/specs/narration.md, The line and
# its chapter). Their title and caption wait with it; the map does not.
JOINED = {"Christmas 1864"}

NARRATION = {
    "Fort Fisher": "At the tip of Federal Point stood Fort Fisher, guarding New Inlet, the blockade-runners' road to Wilmington. Its land face was a parapet twenty-five feet thick, with a palisade in front and torpedo wires beyond. Colonel William Lamb had built it, and he commanded it.",
    "Christmas 1864": "Three weeks before, Butler and Porter had tried it. A powder ship blown up off the fort had no effect, and after two days' bombardment, Butler called it off.",
    "The fleet returns": "At twenty past seven on the thirteenth of January, the fleet opened fire again.",
    "The landing": "At eight, Terry's troops began landing on the beach to the north, and no one opposed them. Hoke's division, about sixty-four hundred men at Sugar Loaf, did not attack. The fleet fired all day. Inside the fort, Lamb had about eight hundred and fifty men, and seven hundred more came in during the day.",
    "South toward the fort": "At five, Terry moved south. Through the night, his men dug a line across the peninsula two miles north of the fort, and Paine's two brigades of United States Colored Troops held it, facing Hoke. That left about thirty-three hundred men for the fort itself.",
    "Battery Holland": "On the fourteenth, Terry and Porter agreed on the plan. By nightfall, most of the land-face guns were in ruins.",
    "Hagood's men": "Before dawn on the fifteenth, Hagood's brigade came in by the river. Of about a thousand men sent, three hundred and fifty reached the fort. With them, the garrison was about nineteen hundred.",
    "The last bombardment": "From eight, the fleet fired on the land face alone, and by noon every gun there but two was silenced. The army was to go in at the western salient, by the river, while a column of sailors and marines struck the Northeast Bastion, by the sea. The naval column landed on the beach and worked forward in trenches.",
    "Three hundred yards": "By two, Union sharpshooters were within a hundred and seventy-five yards of the western salient, and Curtis's brigade lay three hundred yards from the fort, with Pennypacker's and Bell's behind it.",
    "The signal": "At three, Terry signaled the Navy to shift its fire off the land face. As the fire lifted, Lamb put two hundred and fifty men at the western salient, and five hundred along the Northeast Bastion.",
    "The naval column": "Two thousand sailors and marines charged the bastion up the beach in one mass. The five hundred there stopped them at the palisade.",
    "The western salient": "Axemen cut the palisade, and Curtis's brigade went over the parapet at Shepherd's Battery.",
    "The river gate": "Pennypacker's brigade came in on Curtis's right and broke the river gate, and some four hundred prisoners were taken. About a quarter to four, Pennypacker was shot down planting colours on the third traverse.",
    "Bell": "Bell's brigade came over the causeway at the gate, and Bell was shot crossing it. At four, Whiting led a counterattack, and fell wounded at the third traverse. More than four thousand Union troops were now in the western salient.",
    "Traverse by traverse": "The land face was cut by fifteen traverses, each a bombproof, and they were taken one at a time. The ironclads shelled the face ahead of the Federals, and the garrison fell back toward the bastion. At half past four, Lamb was wounded. By a quarter to five, seven traverses were held.",
    "Sunset": "The sun set at twelve past five, and the fight went on among the traverses in the dark. Curtis was wounded at half past five.",
    "Abbott": "At six, Abbott's brigade, fourteen hundred and ninety-four men, came in through the river gate from Terry's line.",
    "The last traverses": "In the evening, Ames turned the flank of the remaining traverses, and the last of them fell within a few minutes. The garrison gave up the bastion for the sea face and the sand plain beyond.",
    "Battery Buchanan": "At nine, Reilly carried Lamb and Whiting to Battery Buchanan, at the point, and found the sailors there gone by boat. Colquitt, sent to take command, rowed away as the Twenty-seventh United States Colored Troops came down the sea face.",
    "Surrender": "About ten o'clock, the garrison surrendered. Wilmington's last port was shut.",
}
assert set(NARRATION) == {c[1] for c in CHAPTERS}, "every chapter has a narration script, and no script lacks a chapter"
# Cues (ADR-0038): words of a chapter's line tied to the moment of the action they name, a sound, or both, in the order
# they are spoken. `at` is the words, and the cue's moment is the first of them. `t` is the time of the action, a key of
# `unit` above: while the line is read, the clock follows the voice to it. `sound` says what is heard, and `take` is the
# library take that stands in for it until Dave auditions it.
# Moved to the narrator's order, all reconstructed (see sources): the fleet opens on the fort at 7:40 on the 13th, the
# 700 march in at 10:10, Battery Holland at 4:45 on the 14th, Hagood's 21st in the fort by 5:45, the naval column
# ashore at 10:45 and stopped by 3:29, Pennypacker formed by 2:25, the fire lifted at 3:06, the bastion's men turned out
# at 3:14, the gate broken at 3:40 and its 400 taken at 3:41, Whiting's counterattack stopped at 4:04, Abbott through
# the gate from 6:00, the last traverses at 8:02 with Abbott on the face by 8:18 and the bastion given up at 8:30,
# Reilly off to Buchanan at nine, and the surrender at 10:01.
def cue(at_, t=None, unit=None, state=None, sound=None, take=None):
    c = dict(at=at_, t=D(int(t.split()[0]), t.split()[1]) if t else None, unit=unit, state=state, sound=sound, take=take)
    return {k: v for k, v in c.items() if v is not None}
P, C = "percussion/", "common/"
CUES = {
    "Christmas 1864": [cue("A powder ship blown up", sound="a powder ship blowing up off the fort, far out at sea", take=C + "blast-5.m4a")],
    "The fleet returns": [cue("opened fire again", "13 07:40", "ironsides", "firing", sound="the fleet's heavy guns opening on the fort", take="percussion/heavy-3.m4a")],
    "The landing": [cue("The fleet fired all day", unit="brooklyn", sound="the fleet's guns, steady and distant", take=P + "heavy-2.m4a"),
                    cue("seven hundred more came in", "13 10:12", "reinf", "column")],
    "South toward the fort": [cue("Terry moved south", "13 17:01", "paine2", "column"), cue("held it, facing Hoke", "13 18:07", "paine3", "line")],
    "Battery Holland": [cue("By nightfall", "14 17:15", "ironsides", "line")],
    "Hagood's men": [cue("came in by the river", "15 05:05", "sc21", "column"), cue("reached the fort", "15 05:45", "sc21")],
    "The last bombardment": [cue("fired on the land face alone", unit="monadnock", sound="ironclads' heavy guns on the land face", take=P + "heavy-3.m4a"),
                             cue("landed on the beach", "15 10:45", "cushman", "line"), cue("worked forward in trenches", "15 10:51", "cushman", "column")],
    "Three hundred yards": [cue("Pennypacker's and Bell's behind it", "15 14:25", "pa97", "line")],
    "The signal": [cue("As the fire lifted", "15 15:06", "brooklyn", "line"), cue("five hundred along the Northeast Bastion", "15 15:14", "bastion", "line")],
    "The naval column": [cue("charged the bastion", "15 15:25", "cushman", "charge"),
                         cue("stopped them at the palisade", "15 15:29", "cushman", "firing", sound="musketry from the bastion's parapet", take="common/volley-4.m4a")],
    "The western salient": [cue("Axemen cut the palisade", sound="axes on the palisade timbers", take="percussion/axe-1.m4a"), cue("went over the parapet", "15 15:32", "ny117", "firing")],
    "The river gate": [cue("broke the river gate", "15 15:40", "pa203", "firing"), cue("some four hundred prisoners", "15 15:41", "rivergate", "surrender"),
                       cue("Pennypacker was shot down", "15 15:45", "pa97", "firing", sound="a shot", take=P + "scatter-2.m4a")],
    "Bell": [cue("Bell was shot crossing it", "15 15:55", "in13", "charge", sound="a shot at the causeway", take=P + "scatter-1.m4a"),
             cue("Whiting led a counterattack", "15 16:00", "salient", "charge"), cue("fell wounded", "15 16:04", "salient", "firing"),
             cue("More than four thousand", "15 16:08", "ny169", "firing")],
    "Traverse by traverse": [cue("The ironclads shelled the face", unit="ironsides", sound="the ironclads' shells on the land face", take="common/blast-7.m4a"),
                             cue("fell back toward the bastion", "15 16:44", "reilly", "retreat"), cue("seven traverses were held", "15 16:45", "ny117", "firing")],
    "Sunset": [cue("the fight went on", unit="ny142", sound="rifle-muskets among the traverses in the dark", take="common/volley-7.m4a")],
    "Abbott": [cue("came in through the river gate", "15 18:05", "ct7", "column")],
    "The last traverses": [cue("turned the flank", "15 20:06", "ct6", "charge"), cue("last of them fell", "15 20:18", "ct6", "firing"),
                           cue("gave up the bastion", "15 20:30", "bastion", "retreat")],
    "Battery Buchanan": [cue("carried Lamb and Whiting", "15 21:02", "reilly", "retreat"), cue("gone by boat", "15 21:10", "buchanan", "column"),
                         cue("came down the sea face", "15 21:32", "usct27", "column")],
    "Surrender": [cue("the garrison surrendered", "15 22:01", "salient", "surrender")],
}
assert set(CUES) <= set(NARRATION), set(CUES) - set(NARRATION)
events = [dict(t=t, title=a, text=b, narration=NARRATION[a], **({"joined": True} if a in JOINED else {}), at=at, view=v, speed=s, **({"when": w} if w else {}), **({"cues": CUES[a]} if a in CUES else {})) for t, a, b, at, v, s, w in CHAPTERS]
battle = dict(
    id="fort-fisher", name="Fort Fisher", date="1865-01-13", dateText="13 to 15 January 1865", place="Federal Point, below Wilmington, North Carolina",
    origin=dict(lat=LAT0, lon=LON0), extent=4000, start=D(13, "07:00"), end=END, sunrise="07:05", sunset="17:12", speed=60, lapse=7200, menPerDot=10,
    water=0.05, terrainExaggeration=2, contourInterval=1, trees=dict(density=0.0005, clear=CLEAR),
    wind=dict(x=-0.4, y=0.3), view=dict(x=0, y=-100, width=4000),
    # Bachelder's convention, Union blue and Confederate red
    sides=dict(union=dict(name="Union (Terry, Porter)", color="#2c4f96", light="#6f8fca", dark="#16294f"),
               confederate=dict(name="Confederate (Lamb, Whiting)", color="#b23a2e", light="#d77a6c", dark="#5c1a14")),
    features=features, units=units, events=events,
    outcome={"result": "Union victory: the fort and its garrison taken", "losses": [
        ["union", "Army, official: 664 (111 killed, 540 wounded, 13 missing), by brigade Curtis 228, Pennypacker 280, Bell 115, Abbott 31. The January table gives 1,059. Navy: 393 (88 killed, 271 wounded, 34 missing). Another 104 soldiers at least in the magazine explosion of the 16th."],
        ["confederate", "About 500 killed and wounded and about 1,400 captured, 1,900 in all; Terry counted 112 officers and 1,971 men taken. Whiting mortally wounded, Lamb wounded."]],
        "note": "The fleet fired 19,682 projectiles in January, 1,652,638 pounds of iron; both attacks together nearly 40,000. The sources give three, 3:25 and 3:30 for the hour of the assault."},
    sources=[
        "Cyrus B. Comstock, <i>Plan and sections of Fort Fisher, carried by assault by the U.S. forces, Maj. Gen. A.H. Terry commanding, Jan. 15th, 1865</i> (Engineer Bureau, 1:3,840; Library of Congress 86690228), and Comstock and Schultze, <i>Sketch of vicinity of Fort Fisher</i> (1:12,000; LC 86690227): the traverses, the gate, the palisade, the rifle pits, the sea face and the road down the peninsula. The two sheets disagree by about 300 m on the Mound.",
        "<i>Fort Fisher</i>, National Register of Historic Places nomination, Polly M. Rettig, NPS Landmark Review Project, 1975 (from Frank B. Sarles Jr., 1961): the fort as built, its guns, the palisade and torpedoes, the December attack, and what the sea has taken since.",
        "North Carolina Historic Sites, Fort Fisher: \"1st Attack\", \"2nd Attack\" and \"Casualties and Other Numbers\", the clock of 13 to 16 January from Mark A. Moore, <i>The Wilmington Campaign and the Battles for Fort Fisher</i> (1999), with the strengths and losses from the Official Records, the naval records and <i>Battles and Leaders</i>.",
        "Terry's and Ames's reports of 16 January 1865 (OR Series I, vol. 46, part 1) and Lt. Col. George F. Towle's narrative of 31 December 1865, as reprinted in Senate Report 1578, 56th Congress (1900), on Galusha Pennypacker: the hour of the signal, the lodgment, the gate and the colours on the traverses.",
        "The orders of battle from OR I/46/1 pp. 403-405 and ORN I/11 (Porter, Breese); William Lamb, \"The Defense of Fort Fisher\", <i>Battles and Leaders</i> vol. IV; Rod Gragg, <i>Confederate Goliath</i> (1991); Chris Fonvielle, <i>The Wilmington Campaign</i> (1997). The last three not consulted directly.",
        "<i>Fort Fisher, captured by the Federals, Jan. 15, 1865</i>, manuscript map from Rear Adm. David D. Porter's papers (LC 99446439): the fleet's lines of battle and the fort's range arcs.",
        "Places: the U.S. Coast and Geodetic Survey's points for Shepherd's Battery, the Northeast Bastion and Battery Buchanan; the headquarters site under the UDC column and the modern shore from OpenStreetMap contributors (ODbL). Terrain: USGS 3DEP elevation at 10 m over a 4 km square, with the strip the sea has taken since 1865 (the bastion, 2,100 ft of the sea face and the beach north of it) raised to beach height, and New Inlet, closed in 1881, drawn as water.",
        "What is reconstructed: the Mound Battery's place, between Comstock's two sheets; the sea face's line and its batteries; the regimental strengths, split evenly from the brigade and division aggregates; where each regiment stood as the traverses fell; the naval column's landing place and approach; the stations of the ships on the 15th, from Porter's plan of lines rather than the day's positions; and the ships drawn as batteries on the water. Terry's line and the landing beach are beyond the north edge, so the Union columns come on there.",
        "James Sprunt, <i>Chronicles of the Cape Fear River</i> (1914), p. 382: the sea face 1,898 yards long; Lamb: 'over one mile from the mound to the northeast bastion'. Breese's and Porter's reports (ORN I/11) and Lamb put the naval column at the palisade below the bastion, a few men on the parapet.",
    ],
)
json.dump(battle, open(HERE + "battle.json", "w"), indent=1)
print(len(units), "units,", len(events), "events,", len(features), "features")
