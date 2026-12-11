# Builds battles/germantown/battle.json. Run from the repo root: python3 battles/germantown/make.py
# Local metres from 40.0500N 75.1750W (x east, y north). The 9 km square holds Germantown Road from the top of Chestnut
# Hill (-2827,3009) through Mount Airy, the Chew house (-632,-381) and Market Square (206,-1737) to the lower town; the
# Wissahickon gorge and its mouth on the Schuylkill, where Armstrong came down the Ridge road; the Limekiln road and
# Luken's Mill, where Greene came in; and the Old York road on the east edge. Places are kept in latitude and longitude
# and converted once. Every fact is from the second research note on issue #174, which read the letters, journals,
# returns and the period sketch map themselves; the strengths below division level are shared out of the division
# totals and good to about a third.
import json, math, re
HERE = "battles/germantown/"
LAT0, LON0 = 40.05, -75.175
KX, KY = 111320 * math.cos(math.radians(LAT0)), 111320  # tools/fetch_terrain.py's metres per degree
def M(lat, lon): return (round((lon - LON0) * KX), round((lat - LAT0) * KY))

T = json.load(open(HERE + "terrain.json"))
COLS, SP = T["cols"], T["spacing"]; HALF = COLS * SP / 2
WATER = 5.5  # the Schuylkill is 3.3 m in the grid; nothing else in the frame is below 9 m
def z(x, y):
    c, r = int((x + HALF) / SP), int((HALF - y) / SP)
    return T["z"][r * COLS + c] if 0 <= c < COLS and 0 <= r < COLS else 999
def wet(p): return z(*p) <= WATER

# ---- geography: places ----
PLACES = {
    'chestnut_hill': (40.07703, -75.20818),  # Germantown Ave at Bethlehem Pike
    'allen': (40.06194, -75.19167),          # the Lutheran Seminary on the site of Allen's house, Mount Airy; 200 m
    'cliveden': (40.04658, -75.18242),       # the marker in front of the Chew house
    'market': (40.03440, -75.17258),         # the Market Square marker
    'grumblethorpe': (40.03197, -75.16835),  # Agnew's quarters
    'york_5501': (40.03722, -75.14450),      # the Old York Road marker at 5501
}
P = {k: M(*v) for k, v in PLACES.items()}
CH, ALLEN, CLIV, MS, GRUM = P['chestnut_hill'], P['allen'], P['cliveden'], P['market'], P['grumblethorpe']
BILLMEYER = (-700, -280)   # 6505 Germantown Ave, a block up the avenue from the Chew house
BRETHREN = (-800, -150)    # the Church of the Brethren site north of Sharpnack Street, above the Chew house, where Nash was struck
LUKENS = (1744, -664)      # "just one mile N. E. from Market Square" (Ward): the DEM's eastern branch of the Wingohocking, 1.9 km off
VANDERIN = (-2486, -3746)  # the DEM's Wissahickon 300 m above its mouth, where the Ridge road crosses
# Church Lane carries School House Lane on across the street: the camp line "crossed at Right Angles" (Howe)
YORK_CHURCH = (2892, -200)  # where Church Lane, run on from the mill, meets the Old York road

# ---- geography: lines ----
# Creeks: D8 flow paths on the grid (priority-flood fill), every fourth cell. The Wingohocking has been in a
# sewer since 1879 to about 1928; its valley is still in the grid.
WISSAHICKON = [(-4331, 3319), (-4219, 3049), (-4106, 2779), (-4264, 2509), (-4129, 2239), (-3904, 1969), (-3971, 1721), (-4084, 1496), (-3971, 1226), (-3836, 956),
               (-3679, 686), (-3634, 416), (-3409, 146), (-3296, -124), (-3139, -394), (-3161, -664), (-3049, -934), (-2936, -1204), (-2711, -1474), (-2531, -1699),
               (-2284, -1541), (-2149, -1766), (-2036, -2014), (-1969, -2284), (-1834, -2509), (-1564, -2509), (-1699, -2779), (-1946, -2981), (-2149, -3251), (-2261, -3521),
               (-2486, -3746), (-2689, -3904), (-2711, -3971)]
CRESHEIM = [(-956, 3431), (-821, 3161), (-934, 2891), (-1114, 2621), (-1316, 2396), (-1474, 2149), (-1721, 1924), (-1969, 1676), (-2149, 1474), (-2239, 1204), (-2284, 934),
            (-2351, 664), (-2621, 461), (-2891, 394), (-3161, 281), (-3341, 101)]
WINGOHOCKING = [(-1024, 1204), (-776, 1339), (-506, 1159), (-259, 956), (-101, 686), (-34, 416), (101, 169), (259, -101), (371, -371), (506, -641), (461, -911), (461, -1181),
                (574, -1406), (844, -1451), (1114, -1429), (1384, -1474), (1654, -1496), (1654, -1744), (1721, -2014), (1856, -2284), (2036, -2554), (2171, -2824), (2441, -2959),
                (2711, -2959), (2981, -3004), (3251, -3229), (3499, -3296), (3769, -3296), (4039, -3499), (4219, -3769), (4421, -3949), (4489, -3971)]
# The eastern branch, the one Luken's Mill stood on (the period sketch draws the mill on a second creek from the north)
EAST_BRANCH = [(-641, 2396), (-461, 2284), (-304, 2126), (-124, 2036), (56, 1946), (236, 1811), (371, 1631), (506, 1451), (686, 1339), (866, 1271), (1024, 1114), (1091, 934),
               (1091, 754), (1159, 574), (1271, 394), (1316, 214), (1429, 79), (1474, -101), (1586, -259), (1654, -416), (1699, -596), LUKENS, (1811, -776), (1969, -956),
               (2081, -1136), (2194, -1316), (2194, -1496), (2104, -1654), (2059, -1834), (1991, -2014), (1856, -2194), (1879, -2374), (2036, -2554), (2126, -2734), (2261, -2914), (2441, -2959)]
# Roads: Germantown Road through its anchors; the rest placed from the sources' descriptions, 300 to 400 m.
GT_NW, GT_SE, BETH_N, LIME_N, YORK_N = (-4500, 4250), (2659, -4500), (-2550, 4500), (1150, 4500), (4100, 4500)
GERMANTOWN = [GT_NW, CH, ALLEN, CLIV, MS, GRUM, GT_SE]
BETHLEHEM = [CH, (-2650, 3800), BETH_N]
LIMEKILN = [LIME_N, (1250, 1500), LUKENS]
YORK = [YORK_N, (3300, 1500), YORK_CHURCH, P['york_5501'], (2300, -4500)]
CHURCH = [MS, LUKENS, YORK_CHURCH]
SCHOOL = [MS, (-2300, -3650)]
RIDGE = [(-4500, -1900), (-3600, -2700), (-2900, -3450), VANDERIN, (-2000, -4100), (-1700, -4500)]
def label_on(pts, i, off=90):  # a label beside segment i of a line, along it, `off` metres to its right-hand side
    a, b = pts[i], pts[i + 1]; d = math.dist(a, b); ux, uy = (b[0] - a[0]) / d, (b[1] - a[1]) / d
    if ux < 0: ux, uy, off = -ux, -uy, -off
    m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    return dict(at=[round(m[0] + off * uy), round(m[1] - off * ux)], rot=round(math.degrees(math.atan2(uy, ux))))
def strip(a, b, side, near=70, far=330):  # a field beside the road from a to b, on its left (side 1) or right (side -1)
    d = math.dist(a, b); nx, ny = -(b[1] - a[1]) / d * side, (b[0] - a[0]) / d * side
    return [(round(a[0] + nx * near), round(a[1] + ny * near)), (round(b[0] + nx * near), round(b[1] + ny * near)),
            (round(b[0] + nx * far), round(b[1] + ny * far)), (round(a[0] + nx * far), round(a[1] + ny * far))]
FIELDS = [strip(p, q, s) for p, q in ((ALLEN, CLIV), (CLIV, MS), (MS, GRUM)) for s in (1, -1)] + [strip(CH, ALLEN, s, 70, 260) for s in (1, -1)]
features = [
    dict(type="creek", name="Wissahickon Creek", pts=WISSAHICKON, **label_on(WISSAHICKON, 12, -110)),
    dict(type="creek", name="Cresheim Creek", pts=CRESHEIM, **label_on(CRESHEIM, 7, 90)),
    dict(type="creek", name="Wingohocking Creek (in a sewer since 1879)", pts=WINGOHOCKING, **label_on(WINGOHOCKING, 22, 110)),
    dict(type="creek", name="east branch of the Wingohocking", pts=EAST_BRANCH, **label_on(EAST_BRANCH, 9, -100)),
    dict(type="road", name="Germantown Road", pts=GERMANTOWN, **label_on(GERMANTOWN, 2, -120)),
    dict(type="road", name="Bethlehem road", pts=BETHLEHEM), dict(type="road", name="Limekiln road", pts=LIMEKILN, **label_on(LIMEKILN, 0, 110)),
    dict(type="road", name="Old York road", pts=YORK, **label_on(YORK, 0, 110)), dict(type="road", name="Church Lane", pts=CHURCH, **label_on(CHURCH, 0, 90)),
    dict(type="road", name="School House Lane", pts=SCHOOL, **label_on(SCHOOL, 0, 90)), dict(type="road", name="Ridge road", pts=RIDGE, **label_on(RIDGE, 0, 110)),
    dict(name="Chestnut Hill", at=[CH[0] + 260, CH[1] + 40]), dict(name="Mount Airy, Allen's house (about here)", at=[ALLEN[0] - 120, ALLEN[1] + 110]),
    dict(name="the Chew house", at=[CLIV[0] + 210, CLIV[1] - 90]), dict(name="Billmeyer house", at=[BILLMEYER[0] - 190, BILLMEYER[1] + 30]),
    dict(name="Market Square", at=[MS[0] + 190, MS[1] - 30]), dict(name="Grumblethorpe", at=[GRUM[0] + 190, GRUM[1] - 40]),
    dict(name="Luken's Mill (about here)", at=[LUKENS[0] + 30, LUKENS[1] - 110]), dict(name="Vanderin's mill (about here)", at=[VANDERIN[0] + 330, VANDERIN[1] + 30]),
    dict(name="to Whitemarsh Church and the Skippack road", at=[BETH_N[0] + 60, BETH_N[1] - 300], rot=-80),
    dict(name="to Philadelphia", at=[GT_SE[0] - 420, GT_SE[1] + 420], rot=-50),
    dict(name="Schuylkill River", at=[-3800, -3130], rot=-41),
]
for f in features:
    if f.get("name") and "at" in f and f["name"] != "Schuylkill River": assert not wet(f["at"]), (f["name"], f["at"], "a label in the water")
assert wet((-3800, -3130)), "the river's name is on land"

# ---- order of battle: (id, side, short, name, commander, type, strength, extra) ----
# Totals: about 11,000 Americans (8,000 regulars, 3,000 militia, 200 horse) and about 9,000 British and Hessians. The
# division strengths are McGuire's, as the order of battle gives them; each is shared among its brigades by their
# regiments, good to about a third. Armstrong's 1,000 is Sullivan's figure, the jägers' 300 their own journal's.
OOB = [
    # the right column, Sullivan's, with Washington: down the Skippack road over Chestnut Hill into Germantown
    ("conway", "american", "Conway", "Conway's Pennsylvania brigade, at the head of the right column; one of its regiments and one of the 2nd Maryland Brigade went ahead against the picket at Allen's house, then it filed off to the right", "Brig. Gen. Thomas Conway", "infantry", 615, {}),
    ("md1", "american", "1st Md.", "1st Maryland Brigade of Sullivan's division: the 1st, 3rd and 7th Maryland and the 1st Delaware", "Col. John Hoskins Stone", "infantry", 500, {}),
    ("md2", "american", "2nd Md.", "2nd Maryland Brigade of Sullivan's division: the 2nd, 4th and 6th Maryland and Hazen's regiment, on the division's left", "Col. Moses Hazen", "infantry", 500, {}),
    ("pa1", "american", "Wayne", "1st Pennsylvania Brigade of Wayne's division, east of the road on Sullivan's left", "Col. Thomas Hartley (Brig. Gen. Anthony Wayne, division)", "infantry", 770, {}),
    ("pa2", "american", "Wayne's 2nd", "2nd Pennsylvania Brigade of Wayne's division", "Col. Richard Humpton", "infantry", 615, {}),
    ("nash", "american", "Nash", "North Carolina brigade, Stirling's reserve; Nash was struck by a shot from the British guns leading it into action above the Chew house, and died of the wound", "Brig. Gen. Francis Nash", "infantry", 800, {}),
    ("maxwell", "american", "Maxwell", "New Jersey brigade, Stirling's reserve, sent with four guns against the Chew house; its two regiments there lost 46", "Brig. Gen. William Maxwell", "infantry", 400, {}),
    ("knox", "american", "Knox", "Four guns, six-pounders, brought within musket shot of the Chew house; Knox urged that it be taken, not passed", "Brig. Gen. Henry Knox", "artillery", 60, dict(guns=4)),
    ("horse", "american", "Light horse", "Continental light dragoons, about 200: McLane's party took the picket's sentries, Moylan's regiment watched the right, Bland's covered the retreat", "", "cavalry", 200, {}),
    # the left column, Greene's: down the Limekiln road to Luken's Mill
    ("mcdougall", "american", "McDougall", "McDougall's Connecticut brigade, on the left of the left column; rough ground carried it east, out of the action", "Brig. Gen. Alexander McDougall", "infantry", 1000, {}),
    ("greene", "american", "Greene", "Greene's own division, under Muhlenberg, east of the Limekiln road, less the 9th Virginia", "Brig. Gen. Peter Muhlenberg (Maj. Gen. Nathanael Greene, wing)", "infantry", 1330, {}),
    ("va9", "american", "9th Va.", "9th Virginia, of Muhlenberg's brigade: it reached the market house and was cut off; Mathews, wounded, surrendered with about a hundred men", "Col. George Mathews (captured)", "infantry", 170, {}),
    ("woodford", "american", "Woodford", "Woodford's brigade of Stephen's division, west of the Limekiln road; it bore right to the Chew house and its guns fired on it from the east", "Woodford absent, wounded at Brandywine", "infantry", 857, {}),
    ("scott", "american", "Scott", "Scott's brigade of Stephen's division, next to Greene's", "Brig. Gen. Charles Scott (Maj. Gen. Adam Stephen, division)", "infantry", 643, {}),
    # the militia on the flanks
    ("armstrong", "american", "Armstrong", "Pennsylvania militia, with field guns, down the Ridge road to the Wissahickon at Vanderin's mill", "Maj. Gen. John Armstrong", "militia", 1000, {}),
    ("smallwood", "american", "Smallwood", "Maryland militia, by the Old York road against the rear of the British right", "Brig. Gen. William Smallwood", "militia", 900, {}),
    ("forman", "american", "Forman", "New Jersey militia, with Smallwood", "Brig. Gen. David Forman", "militia", 600, {}),
    # Howe's army at Germantown: the outposts at the head of the village
    ("li2", "british", "2nd Light Inf.", "2nd Light Infantry battalion, fourteen light companies, at the head of the village; its picket with two six-pounders at Allen's house; it lost 73, the most of any British unit", "Maj. John Maitland", "light_infantry", 500, {}),
    ("r40", "british", "40th", "40th Foot, camped by the Chew house, less the six companies Musgrave put into it; the regiment lost 4 killed, 29 wounded and 3 missing", "Lt. Col. Thomas Musgrave", "infantry", 180, {}),
    ("chew", "british", "40th, Chew house", "Six companies of the 40th Foot in the Chew house, about 120 men; they held it until Grey came up", "Lt. Col. Thomas Musgrave", "infantry", 120, {}),
    # the right wing, Grant's, along Church Lane at right angles to the street
    ("li1", "british", "1st Light Inf.", "1st Light Infantry battalion, fourteen light companies, out in front of the right wing by Luken's Mill; with the 4th Foot it held", "Lt. Col. Robert Abercromby", "light_infantry", 500, {}),
    ("bde1", "british", "1st Brigade", "1st Brigade: the 4th, 28th and 49th Foot; the 4th lost 68", "Maj. Gen. James Grant", "infantry", 1000, {}),
    ("bde2", "british", "2nd Brigade", "2nd Brigade: the 5th, 27th and 55th Foot; the 5th and 55th fought east of the street", "Maj. Gen. James Grant", "infantry", 900, {}),
    ("guards", "british", "Guards", "Brigade of Guards, two battalions, the right of the line with the 27th and 28th", "Brig. Gen. Edward Mathew", "infantry", 939, {}),
    ("rangers", "british", "Queen's Rangers", "Queen's American Rangers, out on the right toward the Old York road", "", "light_infantry", 400, {}),
    # the left wing, Knyphausen's, along School House Lane
    ("bde4", "british", "4th Brigade", "4th Brigade: the 33rd, 37th, 46th and 64th Foot; it covered Grey's left, and Agnew was shot following him up the street", "Brig. Gen. James Agnew (killed)", "infantry", 1100, {}),
    ("bde3", "british", "3rd Brigade", "3rd Brigade: the 15th, 17th and 44th Foot; Grey turned it on the village and relieved the Chew house", "Maj. Gen. Charles Grey", "infantry", 1000, {}),
    ("hessians", "british", "Hessians", "Hessian regiments du Corps and Donop, formed to support the 4th Brigade's left, and a battalion of grenadiers behind the jägers; not engaged", "Maj. Gen. von Stirn", "infantry", 1500, {}),
    ("jagers", "british", "Jägers", "Hessian jägers, about 300, at the Wissahickon bridge by Vanderin's mill", "Lt. Col. Ludwig von Wurmb", "light_infantry", 300, {}),
    # from Philadelphia
    ("grenadiers", "british", "Grenadiers", "Two British battalions and one Hessian battalion of grenadiers from Philadelphia, with a squadron of dragoons; they ran most of the way but came too late for the action", "Lt. Gen. Lord Cornwallis", "infantry", 1500, {}),
]
BASE = {row[0]: row for row in OOB}

# ---- movement ----
def sec(t): h, m, *s = map(int, t.split(':')); return h * 3600 + m * 60 + (s[0] if s else 0)
def fmt(s): s = int(round(s)); return f"{s // 3600:02d}:{s % 3600 // 60:02d}" + (f":{s % 60:02d}" if s % 60 else "")
def plus(t, mins): return fmt(sec(t) + mins * 60)
def K(t, p, **kw): return dict(t=t, x=round(p[0]), y=round(p[1]), **kw)
def heading(a, b): return round(math.degrees(math.atan2(b[0] - a[0], b[1] - a[1])) % 360)
KEYS = {}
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
START, END = "04:00", "11:00"
CAMP = {  # 04:00: the outposts at the head of the village; the line along School House Lane and Church Lane, at right
    # angles to the street and facing north-west; the 1st Light Infantry and the Rangers in front of the right; the
    # jägers on the Wissahickon bridge, which they took when the news came about two
    "li2": ((-1300, 1150), 330), "r40": ((-450, -230), 330), "chew": ((-430, -300), 330),
    "li1": ((1450, -640), 340), "bde2": ((436, -1454), 325), "bde1": ((804, -1196), 325), "guards": ((1214, -909), 325), "rangers": ((2650, -950), 30),
    "bde4": ((-113, -1978), 323), "bde3": ((-593, -2339), 323), "hessians": ((-1152, -2760), 323), "jagers": ((-2400, -3700), 300),
}
for id, (p, h) in CAMP.items(): keys(id, [K(START, p, h=h, state="line")])
ENTRY = {  # where each column comes onto the map
    **{id: BETH_N for id in ("conway", "md1", "md2", "pa1", "pa2", "nash", "maxwell", "knox", "horse")},
    **{id: LIME_N for id in ("mcdougall", "greene", "va9", "woodford", "scott")},
    "armstrong": RIDGE[0], "smallwood": YORK_N, "forman": YORK_N, "grenadiers": GT_SE,
}
for id, p in ENTRY.items(): keys(id, [K(START, p, h=180, state="hidden")])
def march(t0, t1, pts, state="column", **kw):  # keys along a path, times spread by distance; heading follows the path
    pts = [p for i, p in enumerate(pts) if i == 0 or math.dist(p, pts[i - 1]) > 5]
    d = [0]
    for a, b in zip(pts, pts[1:]): d.append(d[-1] + math.dist(a, b))
    out = []
    for i, p in enumerate(pts):
        h = heading(p, pts[i + 1]) if i + 1 < len(pts) else out[-1]["h"]
        out.append(K(fmt(sec(t0) + (sec(t1) - sec(t0)) * d[i] / d[-1]), p, h=h, **(dict(state=state, **kw) if i == 0 else {})))
    return out
def go(id, t0, t1, pts, h, state="line", moving="column", **kw):  # from where it stands along pts, arriving at t1
    keys(id, march(t0, t1, [last(id)] + pts, moving)[:-1] + [K(t1, pts[-1], h=h, state=state, **kw)])
def walk(id, t0, pts, h, state="line", moving="column", kmh=4.0, **kw):  # go() at a pace, arriving when the distance says
    pts = [last(id)] + pts; d = sum(math.dist(a, b) for a, b in zip(pts, pts[1:]))
    go(id, t0, fmt(sec(t0) + d / (kmh / 3.6)), pts[1:], h, state, moving, **kw)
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
    return [qa] + (mid if sa <= sb else mid[::-1]) + [qb]
def appear(id, t): keys(id, [K(t, ENTRY[id], h=180, state="column")])
def leave(id, t0, pts, edge, kmh=4.5, moving="retreat"):  # back along pts to the map edge at a pace, then gone
    walk(id, t0, pts + [edge], heading(pts[-1], edge) if pts else 0, state="column", moving=moving, kmh=kmh)
    keys(id, [K(plus(KEYS[id][-1]["t"], 1), edge, state="hidden")])
def fight(id, t, *steps):  # a run of changes in place: (minutes after t, fields)
    for mins, kw in steps: at(id, plus(t, mins), **kw)
UP_GT = lambda p: along(GERMANTOWN, p, CH)[1:] + along(BETHLEHEM, CH, BETH_N)[1:-1]  # up Germantown Road and out by the Bethlehem road
UP_LIME = lambda p: along(LIMEKILN, p, LIME_N)[1:-1]
ABOVE_ALLEN = (round(ALLEN[0] + (CH[0] - ALLEN[0]) * 0.1), round(ALLEN[1] + (CH[1] - ALLEN[1]) * 0.1))  # 220 m up the road from Allen's house
DOWN_BETH = along(BETHLEHEM, BETH_N, CH)[1:]

# ---- the right column: the head at Chestnut Hill at daybreak, the picket at Allen's house about sunrise ----
for i, id in enumerate(("conway", "md1", "md2", "pa1", "pa2", "nash", "maxwell", "knox", "horse")):  # six minutes apart, an hour from the edge to Chestnut Hill
    t = plus("04:30", 6 * i); appear(id, t); go(id, plus(t, 1), plus(t, 60), DOWN_BETH, 150, state="column")
# Conway's brigade goes ahead to Mount Airy and falls on the picket, then files off right to take the British left
go("conway", "05:33", "05:55", [ABOVE_ALLEN], 140, state="line")
fight("conway", "05:55", (7, dict(state="charge")), (10, dict(state="firing")), (25, dict(strength=600)))
go("conway", "06:30", "07:10", [(-1900, 600), (-1900, -300)], 150, moving="line")
go("conway", "07:15", "07:45", [(-1600, -1000)], 140, state="firing", moving="line")
fight("conway", "07:45", (15, dict(strength=585)), (40, dict(strength=570, state="line")))
# Sullivan's division forms west of the road in Allen's Lane, its left 200 yards from the house (Howard), and presses
# down past the Chew house to within 600 or 700 yards of School House Lane, where it halts with its cartridges spent
ALLENS_LANE = lambda m: (round(ALLEN[0] - 0.766 * m), round(ALLEN[1] - 0.643 * m))  # the lane runs south-west from the house
for id, t0, spot, t_fire, adv, fire, front in (("md1", "05:37", ALLENS_LANE(650), "06:13", (-1500, 250), (-1250, -450), (-700, -1250)),
                                               ("md2", "05:43", ALLENS_LANE(330), "06:18", (-1250, 350), (-1000, -350), (-350, -1150))):
    walk(id, plus(t0, 1), along(GERMANTOWN, CH, ALLEN)[1:-1] + [spot], 140)
    at(id, t_fire, state="firing")
    go(id, "06:20", "06:50", [adv], 150, moving="line"); go(id, "06:51", "07:10", [fire], 150, moving="line"); go(id, "07:11", "07:35", [front], 140, state="firing", moving="line")
    fight(id, "07:35", (25, dict(strength=470)), (50, dict(state="line", strength=440)))
# Wayne's division forms east of the road, passes the Chew house abreast of Sullivan and gets as far as the Green Tree
# tavern, then hears the guns at the house behind it and turns back, and Stephen's men fire into it in the fog
for id, t0, spot, t_adv, adv, push, back, kmh in (("pa1", "05:49", (-1150, 1250), "06:22", (-350, -250), (-150, -850), (-250, -450), 4.8),
                                                  ("pa2", "05:55", (-950, 1350), "06:30", (-100, -150), (100, -700), (0, -350), 4.6)):
    walk(id, plus(t0, 1), along(GERMANTOWN, CH, ALLEN)[1:-1] + [spot], 150, kmh=kmh)
    go(id, t_adv, "07:05", [adv], 150, moving="line"); go(id, "07:06", "07:30", [push], 150, state="firing", moving="line")
    at(id, "07:38", strength=BASE[id][6] - 20)
    go(id, "07:47", "07:52", [back], 0, state="firing")
    fight(id, "07:52", (1, dict(state="rout", strength=BASE[id][6] - 50)))
# Stirling's reserve and Knox's guns come up behind; Washington with them to the Chew house. Nash is struck on the
# street above the house leading his brigade in, and the brigade forms west of the road
go("nash", "06:21", "07:11", along(GERMANTOWN, CH, CLIV)[1:-1] + [BRETHREN], 150, state="column")
go("nash", "07:12", "07:20", [(-1050, -150)], 150)
go("maxwell", "06:14", "07:03", along(GERMANTOWN, CH, CLIV)[1:-1] + [(-760, 0)], 161)
go("knox", "06:20", "07:06", along(GERMANTOWN, CH, CLIV)[1:-1] + [(-790, -300)], 117)
walk("horse", "06:19", along(GERMANTOWN, CH, ALLEN)[1:-1] + [(-1700, 1650)], 150, kmh=5.0)  # Moylan's regiment watches the right
# Maxwell's brigade attacks the house again and again under the fire of four six-pounders within musket shot
assert sec(KEYS["maxwell"][-1]["t"]) < sec("07:10") and sec(KEYS["knox"][-1]["t"]) < sec("07:08")
n = BASE["maxwell"][6]
for i, t in enumerate(("07:10", "07:26", "07:42", "08:00")):
    n -= 12 if i < 2 else 11  # its two regiments there lost 46 (Dayton)
    go("maxwell", t, plus(t, 5), [(-680, -290)], 161, state="charge", moving="charge"); at("maxwell", plus(t, 8), state="firing", strength=n)
    go("maxwell", plus(t, 10), plus(t, 15), [(-760, 0)], 161, state="line", moving="retreat")
fight("knox", "07:08", (0, dict(state="firing")), (72, dict(strength=55)), (77, dict(state="line")))

# ---- the left column: the Limekiln road to Luken's Mill, three quarters of an hour after the right ----
# Stephen's division forms west of the road, Greene's own under Muhlenberg east of it, McDougall's brigade on the far left
LIME_AT = lambda y: (round(1250 + (1500 - y) / 2164 * 494), y)  # the Limekiln road where it crosses a given y
for id, t0, t1, top in (("mcdougall", "05:00", "06:40", (2350, -50)), ("greene", "05:06", "06:44", (2000, -250)), ("va9", "05:10", "06:55", (1780, -280)),
                        ("woodford", "05:16", "07:00", (1150, -150)), ("scott", "05:22", "07:06", (1420, -230))):
    appear(id, t0); go(id, plus(t0, 1), t1, along(LIMEKILN, LIME_N, LIME_AT(0))[1:] + [top], 180, state="column")
fight("mcdougall", "06:40", (5, dict(state="line")))
go("mcdougall", "06:50", "07:50", [(2600, -350)], 200, moving="line")  # rough ground carries it east and south, out of the action
fight("greene", "06:44", (3, dict(state="firing")))
go("greene", "06:56", "07:25", [(2000, -500)], 240, state="firing", moving="line")  # against the light infantry by the mill
fight("greene", "07:25", (35, dict(strength=1300)), (65, dict(strength=1270)))
go("va9", "07:00", "07:30", [(1300, -450)], 230, state="firing", moving="line"); go("va9", "07:57", "08:17", [(700, -600), (330, -1550)], 225, state="firing", moving="charge")
fight("va9", "08:17", (10, dict(strength=160)), (33, dict(state="surrender", strength=100)))  # cut off at the market house; Mathews surrenders with about a hundred
keys("va9", [K("09:30", last("va9"), state="hidden")])
go("woodford", "07:05", "07:40", [(-250, -200)], 250, state="firing", moving="column")  # Stephen's right brigade bears right to the Chew house
fight("woodford", "07:40", (40, dict(strength=830)))
go("scott", "07:10", "07:45", [(450, -250)], 240, state="line")  # and his other brigade comes on Wayne's flank in the fog
fight("scott", "07:45", (5, dict(state="firing")), (15, dict(state="line", strength=625)))

# ---- the militia on the flanks ----
appear("armstrong", "05:00"); walk("armstrong", "05:01", along(RIDGE, RIDGE[0], (-2900, -3450))[1:], 120, kmh=3.0)
fight("armstrong", "06:15", (0, dict(state="firing")), (165, dict(state="line", strength=990)))
for id, t0, t1, spot, h in (("smallwood", "06:45", "08:30", (3100, -150), 240), ("forman", "06:52", "08:35", (3300, 150), 240)):  # up only toward the close
    appear(id, t0); go(id, plus(t0, 1), t1, along(YORK, YORK_N, (2940, 0))[1:] + [spot], h)

# ---- Howe's army ----
# The light infantry at Mount Airy fights, runs short of ammunition and falls back down the street; the 40th comes up
# and forms beside the road to cover it, then Musgrave puts six companies into the Chew house as the rest go by
fight("li2", "06:00", (0, dict(state="firing")), (16, dict(strength=470)))
go("li2", "06:17", "06:47", [(-300, -800)], 150, moving="retreat"); go("li2", "06:48", "07:02", [(100, -1450)], 330, strength=427)
for id in ("r40", "chew"): go(id, "06:25", "06:38", [(-1230 + 60 * (id == "chew"), 620 - 40 * (id == "chew"))], 330); at(id, "06:40", state="firing")
go("r40", "06:45", "07:00", [(-500, -450)], 150, moving="retreat"); go("r40", "07:01", "07:20", [(150, -1450)], 330, strength=168)
go("chew", "06:45", "06:58", [CLIV], 0, state="firing", moving="retreat")
fight("chew", "06:58", (90, dict(strength=108)), (124, dict(strength=96, state="line")))  # relieved by Grey just after nine
# the right wing: the 1st Light Infantry, with the 4th Foot behind it, holds Greene at the mill; the Guards, 27th and
# 28th, the right of the line, face two columns; the 5th and 55th go across to fight east of the street
fight("li1", "06:45", (0, dict(state="firing", h=60)), (8, dict(strength=492)), (45, dict(strength=475)), (95, dict(strength=453)))
go("bde1", "07:00", "07:20", [(1150, -780)], 20, state="firing"); fight("bde1", "07:20", (30, dict(strength=960)), (70, dict(strength=920)))
go("guards", "07:10", "07:30", [(1500, -1080)], 60); at("guards", "08:00", strength=936)
at("rangers", "08:00", strength=399)
go("bde2", "08:12", "08:22", [(100, -950)], 320, state="firing"); fight("bde2", "08:22", (8, dict(strength=860)), (16, dict(strength=826)))
# Grey and Agnew come up from School House Lane against Sullivan; the Hessians form on the 4th Brigade's left
go("bde3", "07:50", "08:20", [(-150, -1380)], 20, state="firing"); fight("bde3", "08:20", (10, dict(strength=940)), (20, dict(strength=900)))
go("bde4", "08:05", "08:25", [(-650, -1450)], 330, state="firing"); fight("bde4", "08:25", (5, dict(strength=1080)))
go("hessians", "08:10", "08:40", [(-1150, -1750)], 330); at("hessians", "08:45", strength=1486)
fight("jagers", "06:15", (0, dict(state="firing")))
go("jagers", "06:40", "06:50", [(-2100, -3850)], 300, moving="retreat"); fight("jagers", "07:00", (0, dict(state="firing")), (60, dict(strength=290)))

# ---- after two hours and forty minutes: the retreat, the right up Germantown Road, the left up the Limekiln road ----
for id, t0, via in (("conway", "08:45", [(-1900, 0)]), ("md1", "08:45", [(-1100, -300)]), ("md2", "08:46", [(-800, -100)]), ("pa1", "08:05", [(-450, 0)]), ("pa2", "08:05", [(-350, -50)]),
                    ("maxwell", "08:45", []), ("knox", "08:30", []), ("nash", "08:45", []), ("woodford", "08:35", [(-350, 100)]), ("scott", "08:40", [(-200, 250)])):
    leave(id, t0, via + UP_GT(via[-1] if via else last(id)), BETH_N, kmh=4.6)
for id, t0, via in (("greene", "08:40", [(1900, -300)]), ("mcdougall", "08:45", [(1900, -100)])):
    leave(id, t0, via + [LIME_AT(-50)] + UP_LIME(LIME_AT(-50)), LIME_N, kmh=4.6)
leave("horse", "09:00", along(GERMANTOWN, (-1700, 1650), CH)[1:] + along(BETHLEHEM, CH, BETH_N)[1:-1], BETH_N, kmh=8.0, moving="column")
for id, t0 in (("smallwood", "08:50"), ("forman", "08:52")): leave(id, t0, along(YORK, last(id), YORK_N)[1:-1], YORK_N, kmh=4.6)
# Grey turns into the village and goes up the street to the Chew house; Agnew follows and is shot on the way up
go("bde3", "08:40", "09:00", [(-80, -1200), (-470, -560)], 340, moving="column"); go("bde3", "09:01", "09:05", [(-560, -470)], 0)
go("bde4", "08:46", "09:05", [(-120, -1230), (-395, -764)], 330, moving="column"); at("bde4", "09:05", strength=1044)
go("bde2", "08:40", "09:00", [(-100, -300)], 330); go("bde2", "09:10", "09:50", [(-900, 500)], 330)
go("r40", "08:45", "09:05", [(-560, -330)], 330)
go("li2", "08:40", "09:15", [(-500, -200)], 330); go("li2", "09:16", "09:55", [(-1350, 1200)], 330); go("li2", "09:56", "10:15", [(-2300, 2400)], 320)
# Grant brings up the 49th with four guns beside the 4th and the right wing follows Greene's men up the Limekiln road
go("bde1", "08:45", "09:30", [(1550, -300)], 0); go("guards", "08:45", "09:30", [(1900, -450)], 30); go("rangers", "08:45", "09:30", [(2500, 100)], 30)
leave("li1", "09:10", [LIME_AT(-300)] + UP_LIME(LIME_AT(-300)), LIME_N, kmh=4.0, moving="column")
# about nine the jägers retake the bridge; Armstrong marches up the Wissahickon to the Cresheim and crosses above the town
go("jagers", "09:00", "09:15", [(-2400, -3700)], 300, state="firing"); at("jagers", "09:30", state="line")
walk("armstrong", "09:00", [(-3600, -2700), (-3700, -1100), (-3450, 60), (-2750, 500), (-2350, 850)], 45, state="firing", moving="column", kmh=3.0)  # and engages a body of the enemy
# Cornwallis joins Grey and leads the pursuit up the Skippack road; the grenadiers come up from Philadelphia too late
leave("bde3", "09:15", UP_GT((-560, -470)), BETH_N, kmh=4.5, moving="column")
appear("grenadiers", "08:25"); walk("grenadiers", "08:26", along(GERMANTOWN, GT_SE, ALLEN)[1:-1] + [(-1650, 1050)], 330, kmh=5.5)
for id in KEYS:
    if KEYS[id][-1]["t"] != END and carried(id, "state") != "hidden": at(id, END)
    elif KEYS[id][-1]["t"] != END: keys(id, [K(END, last(id))])

# ---- assemble ----
assert set(KEYS) == set(BASE), set(KEYS) ^ set(BASE)
def ahead(p, h, fwd, right):  # a point fwd metres ahead of p on heading h and right metres to its right
    r = math.radians(h); return (p[0] + fwd * math.sin(r) + right * math.cos(r), p[1] + fwd * math.cos(r) - right * math.sin(r))
def frontage(type, extra, state, men):  # about how wide sim.js draws the unit, for the on-land check
    if type == "artillery": return extra.get("guns", 1) * 14
    if state == "column": return 8
    if state == "rout": return max(10, men * 0.25)
    if state == "skirmish": return max(10, men * 2.5)
    return max(4, men / extra.get("ranks", 2) * (1.0 if type == "cavalry" else 0.7))
units = []
TOP = {"infantry": 6, "light_infantry": 6, "militia": 6, "artillery": 6, "cavalry": 15}  # km/h, the fastest any leg may go
for id, side, short, name, commander, type, strength, extra in OOB:
    ks, state, h = KEYS[id], None, None
    for a, b in zip(ks, ks[1:]):
        state, h = a.get("state", state), a.get("h", h)
        assert sec(b["t"]) > sec(a["t"]), (id, a["t"], b["t"])
        if state == "hidden": continue
        moved = (a["x"], a["y"]) != (b["x"], b["y"])
        assert not (moved and sec(b["t"]) - sec(a["t"]) > 3 * 3600), (id, a["t"], b["t"], "a march leg over three hours")
        kmh = math.dist((a["x"], a["y"]), (b["x"], b["y"])) / (sec(b["t"]) - sec(a["t"])) * 3.6
        assert kmh <= TOP[type], (id, a["t"], b["t"], f"{kmh:.1f} km/h")
        for f in (i / 20 for i in range(1, 20)):
            assert not wet((a["x"] + f * (b["x"] - a["x"]), a["y"] + f * (b["y"] - a["y"]))), (id, a["t"], b["t"], "a leg through the water")
    state, h, men = None, None, strength
    for k in ks:  # the centre and both ends of the front stay on land at every key
        state, h, men = k.get("state", state), k.get("h", h), k.get("strength", men)
        if state == "hidden": continue
        F = frontage(type, extra, state, men)
        for off in (0, -F / 2, F / 2): assert not wet(ahead((k["x"], k["y"]), h, 0, off)), (id, k["t"], (k["x"], k["y"]), state, off, "afloat")
    units.append(dict(id=id, side=side, name=name, short=short, commander=commander, type=type, strength=strength, keys=ks, **extra))

# ---- chapters: (time, title, text, camera centre, metres across, playback speed, when) ----
# `when` holds what a source says of the time; without one the card gives the nearest hour. The sources give these
# times inside the battle: the attack at daybreak or about sunrise, Greene three quarters of an hour later, two hours
# and forty minutes of fighting, and about nine at the Wissahickon. The rest are placed from the order of events and
# the marching distances.
CHAPTERS = [
    ("04:00", "Four columns in the dark", "Howe's army, about 9,000 men, lies across Germantown along School House Lane and Church Lane, a line that crosses the village street at right angles and faces north-west. The 2nd Light Infantry and the 40th Foot are out at the head of the village, the 1st Light Infantry and the Queen's Rangers in front of the right, and the jägers hold the Wissahickon bridge. Washington has marched all night with about 11,000 men, 3,000 of them militia, to strike from four roads: Sullivan over Chestnut Hill, Greene by the Limekiln road against Luken's Mill, Armstrong's Pennsylvania militia down the Ridge road, and Smallwood and Forman by the Old York road. His orders were to halt two miles from the pickets by two and to attack them precisely at five, with charged bayonets and without firing. Howe wrote that his patrols found the columns at three and the army was ordered under arms. The columns are late. The plan asks four columns to strike together in the dark. The question is whether they can, and whether Howe can be driven from Germantown.", (0, 300), 9000, 120, "before dawn"),
    ("05:27", "Chestnut Hill", "The right wing reaches Chestnut Hill at daybreak, Sullivan wrote. Conway's brigade leads, then Sullivan's two Maryland brigades and Wayne's division, with Stirling's reserve, Nash's North Carolinians and Maxwell's New Jersey brigade, behind. Washington rides with it. A regiment of Conway's and one of the 2nd Maryland Brigade go on toward the picket at Allen's house on Mount Airy, and Captain Allen McLane's party goes ahead to take its sentries.", (-2300, 2500), 3200, 60, "at daybreak"),
    ("06:00", "Mount Airy", "About sunrise McLane's men fall on the picket at Allen's house. Its two six-pounders fire on the advance, and it falls back on the 2nd Light Infantry, forming east of the road. Sullivan's division forms west of the road along Allen's Lane, Wayne's east of it, and Conway's brigade files off to the right. The light infantry stands for fifteen or twenty minutes, a Maryland officer recalled, then breaks and leaves its tents. The 40th Foot comes up from the Chew house and forms beside the road to cover it. The sun is soon lost in fog, and the smoke thickens it.", (-1500, 1100), 3000, 30, "about sunrise"),
    ("06:45", "Luken's Mill", "Greene's column had four miles further to go and had to countermarch a division, and it strikes about three quarters of an hour after Sullivan, by Washington's account. It meets the 1st Light Infantry on the Limekiln road above Luken's Mill. Greene forms Stephen's division west of the road, his own division under Muhlenberg east of it, and McDougall's brigade on the far left. Sullivan wrote that regiments were stopped by a breastwork near the mill. Howe wrote that the light infantry, with the 4th Foot behind it, could not be moved.", (1600, -500), 2800, 30, "three quarters of an hour later"),
    ("07:00", "The Chew house", "Musgrave has put six companies of the 40th, about 120 men, into Benjamin Chew's stone house and barred it. Sullivan's and Wayne's divisions are going on past it. Washington comes up with the reserve, and his officers talk it over in front of the Billmeyer house; Knox holds that a castle must not be left in the rear. Lieutenant Colonel Smith carries a flag to the house and is shot. Then Maxwell's brigade attacks it with four guns, six-pounders brought within musket shot. The shot does not break the walls, and attempts to set the house on fire fail. Nash, riding down the street at the head of his North Carolinians, is struck by a shot from the British guns above the house.", (-500, -350), 2200, 20, None),
    ("07:45", "In the fog", "The fog is so thick at times, Washington wrote, that friend cannot be told from foe at thirty yards. Wayne's division, east of the street, hears the guns at the Chew house behind it and turns back. Woodford's brigade of Stephen's division has turned toward the same firing, and its guns fire on the house from the east. More of Stephen's men come on Wayne's flank; Wayne's men take them for the enemy and fall back. West of the street Sullivan's men are using up their cartridges. The columns that were to strike together can no longer tell one another from the British.", (0, -500), 2400, 20, None),
    ("08:15", "Market Square", "In Greene's attack the 9th Virginia, under Colonel Mathews, gets as far as the market house in the middle of the town and takes prisoners there. McDougall's brigade, on the far left, is carried east by rough ground and out of the action. On the British left Grey brings three battalions of the 3rd Brigade, and Agnew the 4th, up from School House Lane against Sullivan, and the 5th and 55th Foot come in from the right on the other side of the street. Smallwood's and Forman's militia, on the longest road, are only now coming up.", (900, -1000), 4400, 30, None),
    ("08:40", "The retreat", "The fighting has lasted two hours and forty minutes, Washington wrote, and many in the right wing have fired all forty rounds. Sullivan's men, out of cartridges and alarmed by the firing at the Chew house behind them and a horseman's cry that they are surrounded, fall back, and no officer can rally them. The right wing goes back up the street the way it came, Greene's wing up the Limekiln road; the guns are already away. Grey turns his front to the village and drives into it. The 9th Virginia is cut off by the market house, and Mathews, wounded, surrenders with about a hundred men.", (0, -400), 4400, 30, "after two hours and forty minutes"),
    ("09:00", "Cornwallis comes up", "Grey reaches the Chew house and relieves Musgrave. Agnew, following him up the street at the head of the 4th Brigade, is shot and dies. Grant brings the 49th and four guns up beside the 4th Foot, and the British right goes forward after Greene. Cornwallis, warned early in Philadelphia, sent two British battalions and one Hessian battalion of grenadiers with a squadron of dragoons; he reaches Germantown as the Americans are forced out and takes the head of the pursuit. The grenadiers ran most of the way but are too late. At the Wissahickon the jägers and Armstrong's militia have cannonaded each other across the gorge since daybreak; about nine the jägers retake the bridge, and Armstrong marches up the creek.", (-400, -1800), 5200, 60, None),
    ("10:00", "The pursuit", "Cornwallis follows eight miles up the Skippack road, Howe wrote, but cannot catch them. Beyond this map, at White Marsh Church, Wayne turns on the pursuers with Colonel Bland's dragoons and guns from Stephen, and they give it up. Armstrong crosses above Germantown, runs into the enemy, and finds the army gone an hour or two before. The army goes back more than twenty miles to the Perkiomen, after a night without sleep. The returns give 152 Americans killed, 521 wounded and about 400 taken, and 71 British and Hessians killed, 450 wounded and 14 missing. Washington put the loss down to the fog.", (-2000, 1200), 6000, 120, None),
]
# Each chapter as the narrator speaks it (docs/specs/narration.md, Period scripts): the same facts in the prose of an
# officer's letter or dispatch of the 1770s, numbers written as they are said.
# Chapters whose line waits for the line before to end, so it is not cut off (docs/specs/narration.md, The line and
# its chapter). Their title and caption wait with it; the map does not.
JOINED = set()
# Chapters whose script is cut to fit its time on screen; it may leave facts out, and adds none.
BRIEF = set()

NARRATION = {
    "Four columns in the dark": "Washington had marched all night with about eleven thousand men, to fall upon Howe's army at Germantown by four roads at once. His orders were to attack the pickets precisely at five, with charged bayonets and without firing. It asked four columns, in the dark and upon four roads, to strike together. Howe's patrols found them at three; and the columns were late.",
    "Chestnut Hill": "Sullivan's column, the right wing, reached Chestnut Hill at daybreak, with Washington riding in it. Captain McLane's party went ahead to take the sentries of the picket at Allen's house, upon Mount Airy.",
    "Mount Airy": "About sunrise McLane's men fell upon the picket. It fell back upon the Second Light Infantry, which stood for fifteen or twenty minutes; then broke, and left its tents. Sullivan's division went forward west of the road, and Wayne's east of it. The Fortieth Foot came up from the Chew house to cover the road. The sun was soon lost in fog; and the smoke thickened it.",
    "Luken's Mill": "Greene's column had four miles further to go. It struck about three quarters of an hour after Sullivan, against the First Light Infantry above Luken's Mill; and there the light infantry, with the Fourth Foot behind it, could not be moved.",
    "The Chew house": "Behind Sullivan's advance, six companies of the Fortieth, about a hundred and twenty men, had barred themselves into Benjamin Chew's stone house. Washington came up with the reserve; and Knox held that a castle must not be left in the rear. So the reserve stayed to take it. A flag was carried to the house, and its bearer shot. Maxwell's brigade brought four six-pounders within musket shot; but the shot would not break the walls, and the attempts to fire the house failed. Nash, at the head of his North Carolinians, was struck down by a shot from the British guns above it.",
    "In the fog": "The fog was at times so thick, Washington wrote, that friend could not be told from foe at thirty yards. Wayne's division, east of the street, heard the guns at the Chew house behind it, and turned back toward them. Stephen's men, drawn to the same firing, came upon Wayne's flank; and Wayne's men took them for the British, and fell back. West of the street, Sullivan's men were using up their cartridges. The columns that were to strike together could no longer tell one another from the British.",
    "Market Square": "In Greene's attack, the Ninth Virginia got as far as the market house in the middle of the town. But Grey and Agnew were bringing the Third and Fourth Brigades up from School House Lane against Sullivan; and the Fifth and Fifty-fifth Foot came in upon the other side of the street.",
    "The retreat": "After two hours and forty minutes, many in the right wing had fired all forty rounds. Out of cartridges, alarmed by the firing at the Chew house behind them and by a horseman's cry that they were surrounded, Sullivan's men fell back; and no officer could rally them. The Ninth Virginia, cut off at the market house, surrendered.",
    "Cornwallis comes up": "Grey reached the Chew house, and relieved the Fortieth; Agnew, following him up the street, was shot and died. Cornwallis, warned early in Philadelphia, had sent his grenadiers running; they came too late, but he reached Germantown as the Americans were forced out, and took the head of the pursuit. About nine, at the Wissahickon, the jägers retook the bridge from Armstrong's militia.",
    "The pursuit": "Cornwallis followed eight miles up the Skippack road, and could not catch them; at White Marsh Church, Wayne turned upon the pursuers, and they gave it up. The army went back more than twenty miles to the Perkiomen, after a night without sleep. Washington put the loss down to the fog.",
}
assert set(NARRATION) == {c[1] for c in CHAPTERS}, "every chapter has a narration script, and no script lacks a chapter"
# Cues (ADR-0038): words of a chapter's line tied to the moment of the action they name, a sound, or both, in the order
# they are spoken. `at` is the words, and the cue's moment is the first of them. `t` is the time of the action, a key of
# `unit` above: while the line is read, the clock follows the voice to it. `sound` says what is heard, and `take` is the
# library take that stands in for it until Dave auditions it.
def cue(at_, t=None, unit=None, state=None, sound=None, take=None, shift=None):
    c = dict(at=at_, t=t, unit=unit, state=state, sound=sound, take=take, shift=shift)
    return {k: v for k, v in c.items() if v is not None}
# Moved to the narrator's order, all reconstructed (see sources): Chestnut Hill's chapter 05:30 to 05:27; Conway off at
# 05:33; the picket attacked 06:02 and the light infantry's break 06:17; the 40th up at 06:25; Greene in at 06:44;
# Maxwell, Knox and Nash up at 07:03, 07:06 and 07:11; Wayne's turn 07:47; the 9th Virginia at 08:17; the 5th and 55th
# at 08:12; the right wing back at 08:45; Agnew at 09:05; the Chew house relieved at 09:02.
CUES = {
    "Chestnut Hill": [cue("reached Chestnut Hill", "05:30", "conway", "column"), cue("went ahead", "05:33", "conway", "column")],
    "Mount Airy": [cue("fell upon the picket", "06:02", "conway", "charge", sound="scattered musketry as the picket is rushed", take="flintlock/scatter-3.m4a"),
                   cue("then broke", "06:17", "li2", "retreat"), cue("Sullivan's division went forward", "06:20", "md1", "line"),
                   cue("came up from the Chew house", "06:25", "r40", "column")],
    "Luken's Mill": [cue("struck about three quarters", "06:47", "greene", "firing", sound="Greene's column opening fire", take="flintlock/volley-5.m4a")],
    "The Chew house": [cue("came up with the reserve", "07:03", "maxwell", "line"),
                       cue("its bearer shot", "07:05", "chew", "firing", sound="a musket shot from the house", take="flintlock/scatter-2.m4a"),
                       cue("within musket shot", "07:08", "knox", "firing", sound="four six-pounders firing on the house", take="flintlock/gun-4.m4a"),
                       cue("the attempts to fire the house", "07:10", "maxwell", "charge"),
                       cue("struck down", "07:11", "nash", "column", sound="a shot from the British guns", take="flintlock/gun-5.m4a")],
    "In the fog": [cue("heard the guns", "07:46", "knox", "firing", sound="the guns at the Chew house, behind", take="flintlock/gun-6.m4a"),
                   cue("turned back toward them", "07:47", "pa1", "column"),
                   cue("came upon Wayne's flank", "07:50", "scott", "firing", sound="muskets firing into friends in the fog", take="flintlock/volley-7.m4a"),
                   cue("fell back", "07:53", "pa1", "rout")],
    "Market Square": [cue("got as far as", "08:17", "va9", "firing"), cue("Grey and Agnew", "08:18", "bde3", "column"), cue("came in upon", "08:22", "bde2", "firing")],
    "The retreat": [cue("firing at the Chew house", "08:41", "chew", "firing", sound="musketry at the Chew house, behind them", take="flintlock/volley-6.m4a"),
                    cue("Sullivan's men fell back", "08:45", "md1", "retreat"), cue("surrendered", "08:50", "va9", "surrender")],
    "Cornwallis comes up": [cue("relieved the Fortieth", "09:02", "chew", "line"), cue("following him up the street", "09:04", "bde4", "column"),
                            cue("was shot", "09:05", "bde4", sound="a single musket shot", take="flintlock/scatter-1.m4a"),
                            cue("sent his grenadiers running", "09:08", "grenadiers", "column"), cue("retook the bridge", "09:15", "jagers", "firing")],
}
assert set(CUES) <= set(NARRATION), set(CUES) - set(NARRATION)
events = [dict(t=t, title=a, text=b, narration=NARRATION[a], **({"joined": True} if a in JOINED else {}), **({"brief": True} if a in BRIEF else {}),
               at=list(at), view=v, speed=s, **({"when": w} if w else {}), **({"cues": CUES[a]} if a in CUES else {})) for t, a, b, at, v, s, w in CHAPTERS]
for e in events:  # without `when` the card speaks the nearest hour (app.js chapterWhen), so it must be near the frame's clock
    s = sec(e["t"]); hh = [n % 12 or 12 for n in (s // 3600, s // 3600 + 1)]; num = re.findall(r"\d+", e.get("when", ""))
    assert not num or int(num[0]) in hh, (e["t"], e["when"], "the card's hour is not the frame's")
    assert "when" in e or abs(s - math.floor(s / 3600 + 0.5) * 3600) <= 15 * 60, (e["t"], e["title"], "give it a when")
    assert e["speed"] in (1, 2, 5, 10, 20, 30, 60, 120, 300, 600, 1800, 3600, 7200), (e["title"], e["speed"], "not a speed the menu offers (sim.js SPEEDS)")
assert [sec(e["t"]) for e in events] == sorted(sec(e["t"]) for e in events)
assert sec("06:00") + sec("02:40") == sec(events[7]["t"]), "the retreat comes two hours and forty minutes after the attack about sunrise"
# the fog: thick at daybreak (Knyphausen, Hunter), thicker after the action began (Howard), hanging long (Pickering);
# when it lifted is not recorded
TINTS = [dict(color="rgba(222,224,226,0.45)", **{"from": "05:30", "until": "10:00"})]
OUTCOME = {"result": "Washington's attack was driven off and Howe held Germantown", "losses": [
    ["american", "152 killed, 521 wounded and about 400 taken, among them some 50 officers and the 9th Virginia, by the Board of War's returns; another count has 438 taken. Howe claimed 200 to 300 killed, about 600 wounded and upwards of 400 taken. Maxwell's two New Jersey regiments lost 46 at the Chew house. Brig. Gen. Nash died of his wound."],
    ["british", "70 killed, 450 wounded and 14 missing by Howe's return, and a dragoon killed; 24 of the wounded were Hessians. The 2nd Light Infantry lost 73, the 4th Foot 68, the 5th 56, the 15th 55, the 1st Light Infantry 47 and the 40th 36. Brig. Gen. Agnew and Lt. Col. Bird of the 15th were killed."]],
    "note": "Clock times in the sources: Howe's patrols at three, the attack at daybreak or about sunrise, Greene three quarters of an hour later, two hours and forty minutes of fighting, and about nine at the Wissahickon. The rest are placed from the order of events and marching distances. Strengths below division level are shared out of the division totals."}

SOURCES = [
    "George Washington, General Orders, 3 October 1777, and letters to the President of Congress, 5 and 7 October 1777, and to John Augustine Washington, 18 October 1777, in J. C. Fitzpatrick, ed., <i>The Writings of George Washington</i>, vol. 9 (1933): the four columns and their roads; 'within two miles of the enemys pickets ... by two oClock'; 'precisely at five oClock with charged bayonets without firing'; the attack 'about Sun rise'; Greene 'about three Quarters of an Hour after'; the struck draft on a fog 'which prevented our seeing more than Fifty Yards'; 'the distance of 30 Yards'; 'two hours and 40 Minutes'.",
    "Sir William Howe to Lord George Germain, 10 October 1777, and the return of killed, wounded and missing at Germantown, in J. Almon, <i>The Remembrancer ... for the Year 1777</i> (1778): the line of encampment 'at Right Angles' to the street; the patrols 'At three o'clock in the morning'; the attack 'Soon after the break of day'; the six companies in the stone house and four pieces of cannon; Grey, Agnew, the 5th and 55th, the 4th and 49th; Cornwallis and the grenadiers; the losses by regiment.",
    "John Sullivan to Meshech Weare, 25 October 1777, in <i>Letters and Papers of Major-General John Sullivan</i>, vol. 1 (1930): Chestnut Hill 'at Day Break'; the two regiments sent to Mount Airy; Wayne east of the road; Stephen's division up 'near an Hour & a Quarter after the attack began'; Mathews with 'about a hundred of his men'; 'Engaged near three Hours'. With Adam Stephen to Washington, 7 October 1777, and John Eager Howard to Timothy Pickering, 29 January 1827, in J. Sparks, <i>The Writings of George Washington</i>, vol. 5 (1847).",
    "Timothy Pickering's journal and letters, in O. Pickering, <i>The Life of Timothy Pickering</i>, vol. 1 (1867): the order of march, the six-pounders 'within musket-shot' of the Chew house, the flag, the fog and smoke 'hanging low and undissipated', the retreat 'upwards of twenty miles'.",
    "Alfred C. Lambdin, 'The Battle of Germantown', with the editors' notes, and the diary of Robert Morton, <i>Pennsylvania Magazine of History and Biography</i> 1 (1877): McLane at the picket; the light infantry east of the road; Lieutenant Hunter; Maxwell's four guns and Knox's counsel; Nash struck leading his brigade above the Chew house; Greene's formation and McDougall's drift; Armstrong's letter, 'About nine o'clock'; Wayne's stand at White Marsh Church; the Board of War's returns.",
    "John Montrésor's journal, <i>Collections of the New-York Historical Society</i> for 1881: 'As the day was breaking'. The Hessian jäger journal and Knyphausen's report, quoted in E. J. Lowell, <i>The Hessians</i> (1884): the jägers at the bridge, about 300; 'until about nine o'clock'. Townsend Ward, 'The Germantown Road and its Associations', <i>PMHB</i> 6 (1882): Luken's Mill 'just one mile N. E. from Market Square'.",
    "'A Sketch of the Battle of German. Tn., 4th. October 1777, where the rebels were repulsed', manuscript map stamped Montresor, Library of Congress, gm71000932: the camp line at right angles to the street, the brigades along it, and a mill on a second creek to the north-east.",
    "Wikipedia, 'Battle of Germantown order of battle', after T. J. McGuire, <i>The Philadelphia Campaign</i> (2006-07), and R. K. Wright, <i>The Continental Army</i> (1983): the brigades, their regiments and commanders, and the division strengths.",
    "Places from the Historical Marker Project and the Historical Marker Database (the Chew house, Market Square, Grumblethorpe, Old York Road, the Church of the Brethren site), the 1901 plaque on the Billmeyer house, and Wikipedia's coordinates for the Lutheran Seminary on the site of Allen's house and for Wissahickon station. The Philadelphia Water Department's history of the Wingohocking.",
    "Terrain: " + T["source"] + ", 10 m, sampled to 22.5 m. Creeks are flow paths on that grid. Sunrise and the moon from the NOAA and Meeus formulae for Germantown, local mean time.",
    "What is reconstructed: strengths below division level are shared out of the division totals by regiments. The retreat is placed two hours and forty minutes after the attack about sunrise; the other moves inside the battle are placed from the order of events and marching distances. Luken's Mill is on the creek nearest Ward's mile; the Limekiln, York and Ridge roads, Church Lane beyond the mill and the brigades' places along the lanes are placed from the sketch map and the descriptions, 300 to 400 m. The 2nd Light Infantry's camp follows Sullivan, within a quarter mile of the picket; the sketch draws it lower, by the church in Beggarstown.",
]
battle = dict(
    id="germantown", name="Battle of Germantown", date="1777-10-04", dateText="4 October 1777", place="Germantown, north-west of Philadelphia, Pennsylvania",
    origin=dict(lat=LAT0, lon=LON0), extent=9000, start=START, end=END, sunrise="06:00", sunset="17:37", speed=60, menPerDot=10, water=WATER,
    terrainExaggeration=2, contourInterval=4, trees=dict(density=0.00015), fields=FIELDS, wind=dict(x=0.3, y=-0.2), view=dict(x=-300, y=0, width=9000),
    sides=dict(american=dict(name="Americans (Washington)", color="#1f55c4", light="#4a83e6", dark="#122c66"),
               british=dict(name="British and Hessians (Howe)", color="#c02a1f", light="#e2584a", dark="#5e1510")),
    features=features, units=units, events=events, tints=TINTS, outcome=OUTCOME, sources=SOURCES,
)
json.dump(battle, open(HERE + "battle.json", "w"), indent=1)
print(len(units), "units,", len(events), "events,", sum(u["strength"] for u in units if u["side"] == "american"), "Americans,", sum(u["strength"] for u in units if u["side"] == "british"), "British")
# Which units each chapter's frame holds at its moment, so a caption never names a unit the camera leaves out.
def where(u, t):
    ks = [k for k in u["keys"] if sec(k["t"]) <= sec(t)]; nxt = [k for k in u["keys"] if sec(k["t"]) > sec(t)]
    if not ks or carried_state(u, t) == "hidden": return None
    k = ks[-1]
    if nxt and (k["x"], k["y"]) != (nxt[0]["x"], nxt[0]["y"]):
        f = (sec(t) - sec(k["t"])) / (sec(nxt[0]["t"]) - sec(k["t"])); return (k["x"] + f * (nxt[0]["x"] - k["x"]), k["y"] + f * (nxt[0]["y"] - k["y"]))
    return (k["x"], k["y"])
def carried_state(u, t): return next((k["state"] for k in reversed(u["keys"]) if sec(k["t"]) <= sec(t) and "state" in k), None)
for e in events:
    r = e["view"] / 2; inside = [u["id"] for u in units if (p := where(u, e["t"])) and abs(p[0] - e["at"][0]) <= r and abs(p[1] - e["at"][1]) <= r]
    print(f"{e['t']} {e['title']}: {' '.join(inside)}")
