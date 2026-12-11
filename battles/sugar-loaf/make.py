# Builds battles/sugar-loaf/battle.json and strips the buildings from terrain.json. Run from the repo root:
# python3 battles/sugar-loaf/make.py
# Local metres from 26.2245N 127.6965E (x east, y north), 270 m north-north-east of Sugar Loaf. The 3 km square holds
# Sugar Loaf, Half Moon and the Horseshoe, the 22nd Marines' start line of 12 May, 3/22's ground toward Naha, the 29th
# Marines' ground to the east and the Asato valley to the south. Shuri is off the map to the east-south-east and Naha to
# the south-west. Every place is kept in latitude and longitude and converted once; anchors are the research note's
# (issue #102), and every place it gives at ±200 m or worse is labelled "about here". Clock times are Tenth Army local
# time, GMT+9, the same as Japanese standard time.
import json, math, re, datetime as dt
HERE = "battles/sugar-loaf/"
LAT0, LON0 = 26.2245, 127.6965
KX, KY = 111320 * math.cos(math.radians(LAT0)), 111320  # tools/fetch_terrain.py's metres per degree
def M(lat, lon): return (round((lon - LON0) * KX), round((lat - LAT0) * KY))
HALF_EXTENT = 1500

# ---- terrain: the 1945 ground under Naha New Town ----
# The Copernicus surface model carries the modern city: buildings stand up to 20 m above the ground. A grey-scale opening
# (erode, then dilate, over a disc of 30 m radius) strips anything narrower than about 60 m and leaves the hills. Sugar
# Loaf's top comes out at about 45 m, near the 46 m the site guides give today. Half Moon and the Horseshoe were levelled
# for housing and are not rebuilt: the 1955 history's maps give their contours, but the maps' datum is not tied to the
# DEM's, so the heights would be a guess. The cells at or below 0.5 m are the Asa River mouth and the harbour edge; they
# stay water, and dry ground is kept above it. An opening is idempotent, so a rerun on the stripped grid gives the same
# ground (asserted below); the surface model itself is in the terrain commit.
WATER = 0.5
T = json.load(open(HERE + "terrain.json"))
COLS, SP = T["cols"], T["spacing"]; HALF = COLS * SP / 2
assert HALF == HALF_EXTENT, "terrain.json is not the battle's extent"
DISC = [(dr, dc) for dr in range(-3, 4) for dc in range(-3, 4) if dr * dr + dc * dc <= 9]
def morph(Z, pick):
    return [pick(Z[(r + dr) * COLS + c + dc] for dr, dc in DISC if 0 <= r + dr < COLS and 0 <= c + dc < COLS)
            for r in range(COLS) for c in range(COLS)]
def strip(Z):
    O = morph(morph(Z, min), max)
    return [0.2 if v <= WATER else round(max(o, WATER + 0.1), 1) for v, o in zip(Z, O)]
GROUND = strip(T["z"])
assert strip(GROUND) == GROUND, "the stripped ground is not stable under a rerun"
T["z"] = GROUND
json.dump(T, open(HERE + "terrain.json", "w"), separators=(",", ":"))
def z(x, y):
    c, r = int((x + HALF) / SP), int((HALF - y) / SP)
    return GROUND[r * COLS + c] if 0 <= r < COLS and 0 <= c < COLS else None
def on_land(p): return z(*p) is not None and z(*p) > WATER

# ---- places (WGS84): the research note's anchor table ----
# "Maps 24-26" are the 1955 Marine history's maps of the battle (Okinawa: Victory in the Pacific), read as offsets from
# Sugar Loaf's summit and added to its modern position.
PLACES = {
    'sl': (26.22255, 127.69601),     # Sugar Loaf's summit, Asato Hill 52: TracesOfWar and Stars and Stripes, ±30 m
    'hump': (26.22237, 127.69514),   # Sugar Loaf's west hump, where map 24 draws Courtney's group, ±40 m
    'hm': (26.22128, 127.70127),     # Half Moon: the middle of the crescent on maps 24-26, ±75 m
    'hs': (26.22057, 127.69521),     # the Horseshoe: the depression on maps 24 and 26 is 22 m from here, ±50 m
    'asato': (26.21788, 127.69601),  # the Asato River's valley floor south of the hills, ±150 m
    'naha': (26.2145, 127.6850), 'shuri': (26.2203, 127.7095),  # labels toward the two towns
    'makabe': (26.2250, 127.7010),   # Makabe village, maps 24-26, ±80 m
    'takamotoji': (26.2204, 127.6908),  # Takamotoji village, maps 24-26, ±100 m
    'line12': (26.2288, 127.6955),   # the 22nd Marines' start line, 12 May, not on the maps read, ±300 m
    'r22': (26.2284, 127.6900),      # 3/22's sector toward Naha, ±300 m
    'line13': (26.2249, 127.69601),  # the 22nd Marines' front on the night of 13-14 May, map 24, ±40 m
    'g14': (26.22569, 127.69501),    # G Company's high ground near 1/22 at 14:00 on 12 May, inferred, ±100 m
    'f14': (26.22295, 127.69441),    # F Company's foothold north of the hill and its start at 17:22 on 14 May, map 24, ±60 m
    'e29': (26.2247, 127.6975),      # 3/29's G and H Companies, 13-15 May, map 24, ±60 m
    'b129': (26.2243, 127.7011),     # 1/29's A, B and C Companies, 14-15 May, map 24, ±60 m
    'hmn': (26.22163, 127.70061),    # Half Moon's north slope, 3/29's farthest point on 16 May, map 25, ±60 m
    'e17': (26.22295, 127.69681),    # Sugar Loaf's north-east foot, E/2/29's start on 17 May, map 25, ±60 m
    'b329_17': (26.22255, 127.69848),  # 3/29 at 18:40 on 17 May, map 25, ±60 m
    'a129': (26.22224, 127.70099),   # A/1/29 on Half Moon's north face on 17 May, map 25, ±60 m
    'd18': (26.22211, 127.69504),    # D/2/29 dug in on Sugar Loaf's south-west slope on 18 May, map 26, ±60 m
}
P = {k: M(*v) for k, v in PLACES.items()}
def off(p, dx, dy): return (p[0] + dx, p[1] + dy)
SL, HM, HS, HUMP = P['sl'], P['hm'], P['hs'], P['hump']
CREST = SL                      # the summit
FOOT = off(SL, -6, 110)         # the foot of the forward (north) slope
WFLANK, EFLANK = off(SL, -180, -10), off(SL, 175, -20)  # where the tanks went round the hill

# ---- features ----
def label(name, p, **kw): return dict(name=name, at=list(p), **kw)
features = [
    label("Sugar Loaf (Hill 52)", off(SL, -420, -90)),  # west of the hill, clear of the units on its north slope
    label("Half Moon (about here; built over)", off(HM, 0, -80)),
    label("Horseshoe (about here; levelled)", off(HS, -40, -80)),
    label("Asato River", P['asato'], rot=-8),
    label("Makabe", off(P['makabe'], 0, 50)),
    label("Takamotoji", P['takamotoji']),
    label("to Naha", P['naha']),
    label("to Shuri", P['shuri']),
]
# Caves (ADR-0026). The record places the positions, not the mouths: Sugar Loaf's "concrete reverse slope positions", the
# Horseshoe's "covered positions", Half Moon's caves and tunnels. Every mouth and heading is inferred. Sugar Loaf's
# mouths cover its flanks and the reverse slope; the Horseshoe's and Half Moon's fire on Sugar Loaf's crest and flanks and
# on the ground north of them. Each fires while an attack is on the ground it covers.
def D(day, hm): return f"1945-05-{day:02d} {hm}"
def spans(*pairs): return [{"from": a, "until": b} for a, b in pairs]
SL_FIRE = spans((D(12, "08:10"), D(12, "11:30")), (D(12, "14:00"), D(12, "19:30")), (D(13, "11:15"), D(13, "17:00")),
                (D(14, "07:30"), D(14, "12:00")), (D(14, "17:20"), D(14, "19:30")), (D(14, "23:00"), D(15, "13:15")),
                (D(16, "15:00"), D(16, "18:00")), (D(17, "05:40"), D(17, "06:30")), (D(17, "09:20"), D(17, "19:10")),
                (D(18, "08:20"), D(18, "10:00")))
HS_FIRE = spans((D(12, "14:00"), D(12, "19:30")), (D(13, "11:15"), D(13, "17:00")), (D(14, "07:30"), D(14, "12:00")),
                (D(14, "17:20"), D(14, "19:30")), (D(14, "23:00"), D(15, "13:15")), (D(16, "15:00"), D(16, "18:00")),
                (D(17, "09:20"), D(17, "19:10")), (D(18, "08:20"), D(18, "14:00")))
HM_FIRE = spans((D(12, "14:00"), D(12, "19:30")), (D(13, "11:15"), D(13, "17:00")), (D(14, "07:30"), D(14, "12:00")),
                (D(14, "17:20"), D(14, "19:30")), (D(15, "08:00"), D(15, "18:00")), (D(16, "08:00"), D(16, "18:00")),
                (D(17, "08:55"), D(17, "19:10")), (D(18, "08:20"), D(18, "14:00")))
def mouth(p, h): return [p[0], p[1], h]
features += [
    dict(type="cave", name="Sugar Loaf's reverse slope", side="japanese",
         mouths=[mouth(off(SL, -95, -20), 285), mouth(off(SL, 95, -25), 75), mouth(off(SL, 0, -75), 180)],
         units=["j151", "jyama", "jsl"], fire=SL_FIRE),
    dict(type="cave", name="Horseshoe positions", side="japanese",
         mouths=[mouth(off(HS, -50, 30), 20), mouth(off(HS, 20, 50), 10), mouth(off(HS, 70, 10), 35)], fire=HS_FIRE),
    dict(type="cave", name="Half Moon positions", side="japanese",
         mouths=[mouth(off(HM, -70, 55), 315), mouth(off(HM, 0, 70), 345), mouth(off(HM, 70, 50), 10)], fire=HM_FIRE),
    # the artillery smoke screen behind which F Company attacked at 17:22 on 14 May, drawn over the forward slope
    dict(type="smoke", name="smoke screen", at=list(off(FOOT, 0, -30)), rate=12, spread=180, **{"from": D(14, "17:20"), "until": D(14, "17:50")}),
]

# ---- order of battle: (id, side, short, name, commander, type, strength, extra) ----
# Strengths are the note's: G Company's 215 (a secondary source; the books give only the 75 left); 200 a company and
# 800 a battalion where none is recorded; K Company, "woefully understrength", at 50; the Japanese battalions at 600,
# 400 and 500, which the books do not give. Courtney's group of about forty is drawn apart from G and F Companies; the
# 26 replacements who carried supplies up to it are not drawn.
UNK = "not named in the sources read"
DENIG = "Lt. Col. Robert L. Denig Jr. (6th Tank Battalion)"
ROBB = "Lt. Col. William G. Robb (2/29)"
OOB = [
    ("g22", "american", "G Company", "G Company, 2nd Battalion, 22nd Marines", "Capt. Owen T. Stebbins", "infantry", 215, {}),
    ("ef22", "american", "E, F/2/22", "E and F Companies, 2nd Battalion, 22nd Marines", "Lt. Col. Horatio C. Woodhouse Jr. (2/22)", "infantry", 400, {}),
    ("courtney", "american", "Courtney", "Maj. Courtney's group: some 40 men of G and F Companies, 2/22", "Maj. Henry A. Courtney Jr.", "infantry", 40, {}),
    ("b122", "american", "1/22", "1st Battalion, 22nd Marines", "Maj. Thomas J. Myers (killed 15 May), then Maj. Earl J. Cook", "infantry", 800, {}),
    ("i322", "american", "I Company", "I Company, 3rd Battalion, 22nd Marines", UNK, "infantry", 200, {}),
    ("b322", "american", "3/22", "3rd Battalion, 22nd Marines, less I and K Companies", "Lt. Col. Malcolm O. Donohoo (wounded 16 May), then Maj. George B. Kantner", "infantry", 600, {}),
    ("k322", "american", "K Company", "K Company, 3rd Battalion, 22nd Marines, attached to 2/22 from 15:45 on 14 May", UNK, "infantry", 50, {}),
    ("b129", "american", "1/29", "1st Battalion, 29th Marines", "Lt. Col. Jean W. Moreau (wounded 16 May), then Maj. Robert P. Neuffer", "infantry", 800, {}),
    ("b329", "american", "3/29", "3rd Battalion, 29th Marines", "Lt. Col. Erma A. Wright", "infantry", 800, {}),
    ("d229", "american", "D Company", "D Company, 2nd Battalion, 29th Marines", "Capt. Howard L. Mabie", "infantry", 200, {}),
    ("dplt", "american", "D Co. platoon", "A reinforced platoon of D Company, 2nd Battalion, 29th Marines, on 15 May", "1st Lt. George Murphy (killed 15 May)", "infantry", 60, {}),
    ("e229", "american", "E Company", "E Company, 2nd Battalion, 29th Marines", ROBB, "infantry", 200, {}),
    ("f229", "american", "F/2/29", "F Company, 2nd Battalion, 29th Marines", ROBB, "infantry", 200, {}),
    ("tk12", "american", "Tanks", "Shermans of the 6th Tank Battalion with the 22nd Marines: eleven with G Company on 12 May", DENIG, "armor", 11, {}),
    ("tkw", "american", "Tanks (W)", "6th Tank Battalion, a platoon going round the west flank (16 and 18 May)", DENIG, "armor", 7, {}),
    ("tke", "american", "Tanks (E)", "6th Tank Battalion, a platoon going round the east flank (16 and 18 May)", DENIG, "armor", 8, {}),
    ("jsl", "japanese", "15th IMR", "Men of the 15th Independent Mixed Regiment on Sugar Loaf, 12 May", "Col. Seiko Mita (the regiment)", "infantry", 40, {}),
    ("j151", "japanese", "I/15 IMR", "1st Battalion, 15th Independent Mixed Regiment", UNK, "infantry", 600, {}),
    ("jyama", "japanese", "Yamaguchi Battalion", "Yamaguchi Battalion (navy), under the 15th Independent Mixed Regiment from 13 May in a Japanese account", "Yamaguchi", "infantry", 400, {}),
    ("jpick", "japanese", "Picked battalion", "A picked battalion of the 1st Specially Established Brigade's service troops, sent to the 15th Independent Mixed Regiment on the night of 15-16 May", UNK, "infantry", 500, {}),
]
BASE = {row[0]: row for row in OOB}

# ---- clock ----
UTC = dt.timezone.utc
START, END = D(12, "07:00"), D(18, "14:00")
T0 = dt.datetime.strptime(START, "%Y-%m-%d %H:%M").replace(tzinfo=UTC)
def sec(t): return (dt.datetime.strptime(t, "%Y-%m-%d %H:%M:%S" if t.count(":") == 2 else "%Y-%m-%d %H:%M").replace(tzinfo=UTC) - T0).total_seconds()
def fmt(s): s = round(s); return (T0 + dt.timedelta(seconds=s)).strftime("%Y-%m-%d %H:%M" + (":%S" if s % 60 else ""))
def plus(t, mins): return fmt(sec(t) + mins * 60)

# ---- movement helpers (Ste-Mère-Église's, after Monmouth's walk) ----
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
def place(id, p, h, state="line", strength=None): keys(id, [K(START, p, h=h, state=state, strength=strength or BASE[id][6])])
def go(id, t0, t1, pts, h=None, state="line", moving="column", **kw):  # from where it stands along pts, arriving at t1
    hold_until(id, t0)
    pts = [last(id)] + [p for p in pts]; d = [0]
    for a, b in zip(pts, pts[1:]): d.append(d[-1] + math.dist(a, b))
    ks = [K(fmt(sec(t0) + (sec(t1) - sec(t0)) * d[i] / d[-1]), p, h=heading(p, pts[i + 1]) if i + 1 < len(pts) else heading(pts[i - 1], p)) for i, p in enumerate(pts)]
    ks[0]["state"] = moving; ks[-1]["state"] = state; ks[-1].update(kw)
    if h is not None: ks[-1]["h"] = h
    keys(id, ks)
def appear(id, t, p, h, state="line"): at(id, t, state="hidden"); keys(id, [K(plus(t, 1), p, h=h, state=state)])
def hide(id, t): at(id, t, state="hidden")
def lose(id, t, n): at(id, t, strength=carried(id, "strength") - n)

# ---- start positions, 12 May 07:00 (the note's section 3.9) ----
LINE = P['line12']
place("g22", LINE, 170)
place("ef22", off(LINE, -60, 200), 170)
place("courtney", off(FOOT, -30, 30), 180, "hidden")
place("b122", off(LINE, -150, 520), 180)
place("i322", off(P['r22'], 270, 30), 170)
place("b322", P['r22'], 160)
place("k322", off(P['r22'], 150, -50), 120, "hidden")
place("b129", off(P['b129'], 0, 1150), 200, "hidden")
place("b329", off(P['e29'], 50, 1150), 200, "hidden")
place("d229", (300, 1450), 190, "hidden")
place("dplt", (250, 1450), 190, "hidden")
place("e229", (250, 1450), 190, "hidden")
place("f229", (350, 1450), 190, "hidden")
place("tk12", (-150, 1450), 170, "hidden")
place("tkw", (-300, 1450), 180, "hidden")
place("tke", (200, 1450), 180, "hidden")
place("jsl", off(SL, 0, -60), 180, "hidden")
place("j151", off(SL, 0, -80), 0, "hidden")
place("jyama", off(SL, 10, -70), 0, "hidden")
place("jpick", (-300, -1450), 10, "hidden")

# ---- movements ----
# Recorded: E and G jump off with the tanks at 8:07 on 12 May, G on the high ground by 14:00 and down to 75 by evening;
# the attack of 13 May at 11:15; E and F at 7:30 and F's attack behind tanks and smoke at 17:22 on the 14th; K Company
# attached at 15:45; 1/29 in the line at about 16:30; Courtney's forty at the foot at 19:30 and up the hill at 23:00;
# K Company up at 2:30 on the 15th; Courtney's seven ordered off at 8:00; the platoon's eleven back at 11:36; the attack
# spent at 13:15; 2/22 relieved by 16:15; five companies at 8:00 on the 16th, I Company out at 15:00 and on top at
# 17:10; the 29th at 8:55 on the 17th and E Company's climbs from 17:00 to 18:40; D Company on top at 9:46 on the 18th,
# six tanks lost. Every route, every place a unit stood between them and every loss split below the recorded totals is
# inferred.

# Saturday 12 May. E and G jump off at 8:07; G goes south-east with eleven tanks, and three tanks are knocked out. By
# 14:00 G is on the high ground; in the afternoon it goes forward with the tanks to bring out its leading platoon,
# reaches the hill, and loses two tanks to mines. It comes back in the evening with 75. A unit fires only for the half
# hour round each move: a long stand in the `firing` state would hold the time-lapse for hours.
appear("tk12", D(12, "07:44"), (-150, 1450), 170)
go("tk12", D(12, "07:45"), D(12, "08:07"), [off(LINE, -30, -20)], 170)
go("g22", D(12, "08:07"), D(12, "08:35"), [off(SL, -20, 560)], 160, state="skirmish", moving="line")
go("ef22", D(12, "08:07"), D(12, "09:00"), [off(SL, -180, 560)], 170, state="skirmish", moving="line")
go("tk12", D(12, "08:08"), D(12, "08:35"), [off(SL, 40, 540)], 160, state="firing")
for t in ("08:36", "08:38", "08:40"): lose("tk12", D(12, t), 1)  # "three tanks were quickly knocked out"
lose("g22", D(12, "09:15"), 25); at("g22", D(12, "09:20"), state="line"); at("tk12", D(12, "09:20"), state="line")
at("ef22", D(12, "09:30"), state="line")
go("g22", D(12, "13:20"), D(12, "14:00"), [P['g14']], 160, moving="line")
go("tk12", D(12, "13:20"), D(12, "14:00"), [off(P['g14'], 60, -20)], 160)
go("g22", D(12, "14:15"), D(12, "14:25"), [FOOT], 175, state="firing", moving="line")
go("tk12", D(12, "14:15"), D(12, "14:25"), [off(SL, 40, 170)], 175, state="firing")
go("g22", D(12, "14:25"), D(12, "14:27"), [off(CREST, 0, 15)], 175, state="firing", moving="charge")
lose("tk12", D(12, "14:30"), 1); lose("tk12", D(12, "14:34"), 1)  # two lost to mines
# the Japanese who "fled from their positions" when G reached the hill: out of the reverse slope and off to the Horseshoe
keys("jsl", [K(D(12, "14:28"), off(SL, 0, -45), h=200, state="retreat")])
go("jsl", D(12, "14:29"), D(12, "14:36"), [off(HS, 20, 40)], 200, state="retreat", moving="retreat")
hide("jsl", D(12, "14:37"))
lose("g22", D(12, "14:44"), 60)
go("g22", D(12, "14:45"), D(12, "14:50"), [FOOT], 175, state="line", moving="retreat")
at("tk12", D(12, "14:50"), state="line")
lose("g22", D(12, "17:00"), 40)
go("g22", D(12, "19:00"), D(12, "19:20"), [P['line13']], 170, moving="retreat", strength=75)
go("tk12", D(12, "18:40"), D(12, "19:10"), [(-150, 1450)], 0)
hide("tk12", D(12, "19:11"))
go("ef22", D(12, "19:30"), D(12, "20:00"), [off(P['line13'], -240, 15)], 170)

# Sunday 13 May. 3/29 comes in east of the 22nd in the morning. The attack set for 7:30 goes at 11:15: E and F go
# forward toward the hill and are thrown back by late afternoon, short of the summit. No one reaches the top.
appear("b329", D(13, "08:01"), off(P['e29'], 50, 1150), 190, "column")
go("b329", D(13, "08:03"), D(13, "08:40"), [P['e29']], 200)
go("ef22", D(13, "11:15"), D(13, "11:30"), [off(SL, -60, 170)], 175, state="firing", moving="line")
lose("ef22", D(13, "11:39"), 20)  # E is forced back; F, which waited for the 29th, attacks in the afternoon and is driven back by late afternoon
go("ef22", D(13, "11:40"), D(13, "11:45"), [off(SL, -110, 240)], 175, moving="retreat")
at("ef22", D(13, "12:00"), state="line")
go("ef22", D(13, "15:00"), D(13, "15:10"), [off(SL, -60, 170)], 175, state="firing", moving="charge")
lose("ef22", D(13, "15:29"), 20)
go("ef22", D(13, "15:30"), D(13, "16:00"), [off(P['line13'], -240, 15)], 170, moving="retreat")

# Monday 14 May. At 7:30 E and F go forward; F takes a foothold on the high ground north of the hill, past three tanks
# burned by antitank guns, and G's remnant comes up to help it. 1/22, on 2/22's right, advances at 12:00. K/3/22 is
# attached at 15:45 and 1/29 comes into the line east of 3/29 at about 16:30. At 17:22 F, with G, attacks behind tanks
# and smoke and is thrown back. At 19:30 Courtney has some forty survivors of F and G at the foot; at 23:00 they storm up
# to the west hump. He is killed soon after midnight; about fifteen are left at dawn.
go("ef22", D(14, "07:30"), D(14, "08:20"), [P['f14']], 175, state="skirmish", moving="line")
go("g22", D(14, "07:30"), D(14, "08:20"), [off(SL, -60, 110)], 175, state="skirmish", moving="line")
appear("tk12", D(14, "07:20"), (-150, 1450), 170)
go("tk12", D(14, "07:22"), D(14, "07:45"), [off(SL, -120, 300)], 175)
go("tk12", D(14, "07:45"), D(14, "08:20"), [off(P['f14'], 40, 80)], 175, state="firing")
for t in ("08:30", "08:33", "08:36"): lose("tk12", D(14, t), 1)  # three burned by 47 mm guns
at("tk12", D(14, "08:40"), state="line")
at("ef22", D(14, "08:40"), state="line"); at("g22", D(14, "08:40"), state="line")
lose("ef22", D(14, "08:52"), 40)
go("tk12", D(14, "09:30"), D(14, "09:50"), [(-150, 1450)], 0)
hide("tk12", D(14, "09:51"))
go("b122", D(14, "12:00"), D(14, "12:30"), [off(SL, -330, 300)], 175, moving="line")  # 1/22 advances at 12:00, on 2/22's right
appear("k322", D(14, "15:44"), off(P['r22'], 150, -50), 120, "column")
go("k322", D(14, "15:46"), D(14, "16:10"), [off(SL, -100, 300)], 160)
appear("b129", D(14, "16:08"), off(P['b129'], 0, 1150), 190, "column")
go("b129", D(14, "16:10"), D(14, "16:30"), [P['b129']], 200)
appear("tk12", D(14, "16:50"), (-150, 1450), 170)
go("tk12", D(14, "16:52"), D(14, "17:15"), [off(P['f14'], 40, 80)], 175)
go("tk12", D(14, "17:22"), D(14, "17:35"), [off(SL, -130, 40)], 160, state="firing")
go("ef22", D(14, "17:22"), D(14, "17:35"), [off(HUMP, -10, 20)], 150, state="firing", moving="charge")
go("g22", D(14, "17:22"), D(14, "17:35"), [off(SL, -40, 20)], 175, state="firing", moving="charge")
lose("ef22", D(14, "17:59"), 40); lose("g22", D(14, "17:59"), 30)
go("ef22", D(14, "18:00"), D(14, "18:30"), [off(P['line13'], -240, 15)], 170, moving="retreat")
go("g22", D(14, "18:00"), D(14, "18:15"), [off(SL, -60, 110)], 175, moving="retreat")
at("tk12", D(14, "18:00"), state="line")
go("tk12", D(14, "18:30"), D(14, "18:55"), [(-150, 1450)], 0)
hide("tk12", D(14, "18:56"))
hide("g22", D(14, "19:29"))  # its survivors are drawn in Courtney's group from 19:30
appear("courtney", D(14, "19:29"), off(SL, -60, 110), 200)
go("courtney", D(14, "23:00"), D(14, "23:06"), [HUMP], 180, state="firing", moving="charge")
at("courtney", D(14, "23:40"), state="line")
lose("courtney", D(15, "00:15"), 12); lose("courtney", D(15, "02:00"), 8); lose("courtney", D(15, "04:30"), 5)

# Tuesday 15 May. At 2:30 K Company goes up to the hill; at dawn fewer than 25 of Courtney's group and K are left. At
# 8:00 Courtney's seven are ordered off, and a platoon of 60 from D/2/29 goes up into a new Japanese attack (the unit is
# not named; drawn as the Yamaguchi Battalion), which spreads along 900 yards by 9:00. At 11:36 the platoon's eleven
# pull back, and K's remnant with them. The attack is spent at 13:15. By 16:15 I and L/3/22 hold 2/22's old lines and
# 2/22 goes back. The 29th's two battalions press on Half Moon. After dark the picked battalion comes up from the south
# and goes to ground behind Sugar Loaf.
go("k322", D(15, "02:30"), D(15, "02:50"), [off(SL, -10, 35)], 180, moving="line")
lose("k322", D(15, "04:00"), 20); lose("k322", D(15, "05:00"), 21)
appear("dplt", D(15, "06:30"), (250, 1450), 190, "column")
go("dplt", D(15, "06:32"), D(15, "07:05"), [off(SL, -20, 250)], 200)
lose("courtney", D(15, "07:00"), 8)
go("courtney", D(15, "08:00"), D(15, "08:30"), [off(SL, -30, 300)], 0, moving="retreat")
hide("courtney", D(15, "08:31"))
go("dplt", D(15, "08:05"), D(15, "08:35"), [off(HUMP, 10, 5)], 180, state="firing", moving="line")
at("dplt", D(15, "09:05"), state="line")
keys("jyama", [K(D(15, "08:05"), off(SL, 0, -75), h=0, state="charge")])
go("jyama", D(15, "08:06"), D(15, "08:40"), [off(SL, 0, -40)], 0, state="firing", moving="charge")
at("jyama", D(15, "09:10"), state="line")
go("b329", D(15, "08:00"), D(15, "08:30"), [off(P['e29'], 30, -60)], 200, state="firing", moving="line")
go("b129", D(15, "08:00"), D(15, "08:30"), [off(P['b129'], 0, -60)], 200, state="firing", moving="line")
at("b122", D(15, "09:00"), state="firing"); at("b122", D(15, "09:30"), state="line")
at("b129", D(15, "08:50"), state="line"); at("b329", D(15, "08:50"), state="line")
lose("dplt", D(15, "09:30"), 20); lose("jyama", D(15, "10:00"), 60)
lose("dplt", D(15, "10:30"), 15); lose("jyama", D(15, "11:00"), 50); lose("b122", D(15, "11:00"), 80)
lose("dplt", D(15, "11:20"), 14)
go("dplt", D(15, "11:36"), D(15, "12:05"), [off(SL, -150, 230)], 0, moving="retreat")
hide("dplt", D(15, "12:10"))  # back with the rest of D Company, which is not drawn until 16 May
go("k322", D(15, "11:36"), D(15, "12:05"), [off(SL, -20, 260)], 0, moving="retreat")
lose("jyama", D(15, "12:30"), 40)
go("jyama", D(15, "13:15"), D(15, "13:30"), [off(SL, 0, -75)], 180, state="line", moving="retreat")
hide("jyama", D(15, "13:31"))
go("ef22", D(15, "15:30"), D(15, "16:00"), [off(LINE, -150, 450)], 0)
go("i322", D(15, "15:30"), D(15, "16:15"), [off(SL, -170, 60)], 175)
go("b322", D(15, "15:30"), D(15, "16:15"), [off(SL, -280, 80)], 175)
hide("k322", D(15, "16:15"))  # back with the 3rd Battalion
lose("b329", D(15, "17:00"), 80); lose("b129", D(15, "17:00"), 60)
appear("jpick", D(15, "23:01"), (-300, -1450), 10, "column")
go("jpick", D(15, "23:03"), D(15, "23:40"), [off(P['asato'], -200, -150), off(HS, 30, 60)], 20)
hide("jpick", D(15, "23:41"))

# Wednesday 16 May. At 8:00 five companies attack: 3/22 is stopped at its 8:30 jump-off, 1/29's attack with tanks is
# driven back, and 3/29 reaches Half Moon's north slope and is pulled back. At 15:00 I Company and its tanks go out; by
# 17:10 I Company is on top; a minefield stops the tanks and claims one, and antitank fire keeps them off the west slope.
# Fire from both flanks forces I Company down by about 17:50. After dark Sugar Loaf passes to the 29th: 2/29 comes up
# east of the hill and 1/22 sidesteps west.
go("b129", D(16, "08:00"), D(16, "08:30"), [off(P['b129'], 0, -160)], 200, state="firing", moving="line")
go("b329", D(16, "08:32"), D(16, "08:42"), [P['hmn']], 160, state="firing", moving="line")
at("b322", D(16, "08:30"), state="firing"); at("b322", D(16, "09:00"), state="line")
lose("b129", D(16, "08:40"), 60)
go("b129", D(16, "08:45"), D(16, "09:05"), [P['b129']], 200, moving="retreat")
lose("b329", D(16, "08:50"), 80)
go("b329", D(16, "09:00"), D(16, "09:25"), [P['e29']], 160, moving="retreat")
for id, edge, start in (("tkw", (-300, 1450), off(SL, -120, 360)), ("tke", (200, 1450), off(SL, 60, 360))):
    appear(id, D(16, "14:40"), edge, 180)
    go(id, D(16, "14:41"), D(16, "14:58"), [start], 175)
go("i322", D(16, "15:00"), D(16, "15:18"), [FOOT], 175, moving="line")
go("tkw", D(16, "15:20"), D(16, "15:38"), [off(WFLANK, 0, 120)], 150, state="firing")
go("tke", D(16, "15:20"), D(16, "15:30"), [off(EFLANK, 0, 120)], 210, state="firing")
lose("tke", D(16, "15:32"), 1)  # the minefield
for id, edge in (("tkw", (-300, 1450)), ("tke", (200, 1450))):
    go(id, D(16, "15:50"), D(16, "16:15"), [off(edge, 0, -800), edge], 0, moving="retreat")
    hide(id, D(16, "16:16"))
go("i322", D(16, "16:40"), D(16, "17:10"), [off(CREST, 0, 15)], 175, state="firing", moving="charge")
at("i322", D(16, "17:30"), state="line")
lose("i322", D(16, "17:40"), 60)
go("i322", D(16, "17:50"), D(16, "18:10"), [off(SL, -170, 60)], 175, moving="retreat")
go("b122", D(16, "19:40"), D(16, "20:10"), [off(SL, -480, 260)], 170)
for id, p in (("e229", off(SL, 300, 200)), ("d229", off(SL, 350, 320)), ("f229", off(SL, 400, 450))):
    appear(id, D(16, "19:44"), (p[0], 1450), 190, "column")
    go(id, D(16, "19:46"), D(16, "20:16"), [p], 200)

# Thursday 17 May. A Japanese account has the 1st Battalion 15th IMR come out at first light and take the top. At 8:55
# the 29th attacks three abreast; E Company works round to the north-east foot of the hill. A Japanese account has the
# Yamaguchi Battalion counterattack at noon and be cut down. From 17:00 E Company reaches the crest three times and is
# thrown off; at 18:30 it goes up a fourth time and at 18:40 Robb orders it off. It has lost 160 men.
keys("j151", [K(D(17, "05:46"), off(SL, 0, -80), h=0, state="charge")])
go("j151", D(17, "05:47"), D(17, "05:51"), [off(CREST, 0, 10)], 0, state="firing", moving="charge")
at("j151", D(17, "06:10"), state="line")
lose("j151", D(17, "08:50"), 60)
go("j151", D(17, "09:00"), D(17, "09:10"), [off(SL, 0, -80)], 180, state="line", moving="retreat")
hide("j151", D(17, "09:11"))
go("e229", D(17, "08:55"), D(17, "09:25"), [P['e17']], 230, state="firing", moving="line")
go("b329", D(17, "08:55"), D(17, "09:40"), [P['b329_17']], 180, state="firing", moving="line")
go("b129", D(17, "08:55"), D(17, "09:50"), [P['a129']], 200, state="firing", moving="line")
at("e229", D(17, "09:45"), state="line"); at("b329", D(17, "10:00"), state="line"); at("b129", D(17, "10:10"), state="line")
keys("jyama", [K(D(17, "11:58"), off(SL, 95, -60), h=40, state="charge")])
go("jyama", D(17, "11:59"), D(17, "12:03"), [off(SL, 140, 40)], 45, state="firing", moving="charge")
at("e229", D(17, "12:03"), state="firing")
for t, n in (("12:04", 60), ("12:08", 60), ("12:12", 60), ("12:16", 50)): lose("jyama", D(17, t), n)  # cut down over a quarter hour
go("jyama", D(17, "12:20"), D(17, "12:33"), [off(SL, 95, -60)], 220, state="line", moving="retreat")
hide("jyama", D(17, "12:34"))
at("e229", D(17, "12:25"), state="line")
lose("b329", D(17, "15:00"), 60); lose("b129", D(17, "15:00"), 60)
CLIMBS = (("17:00", "17:05", "17:08"), ("17:30", "17:36", "17:45"), ("18:00", "18:06", "18:15"), ("18:30", "18:36", "18:40"))  # three times on the crest, then the fourth
for (up, top, down), n in zip(CLIMBS, (40, 40, 40, 40)):
    go("e229", D(17, up), D(17, top), [off(CREST, 15, 0)], 240, state="firing", moving="charge")
    lose("e229", plus(D(17, down), -1), n)
    go("e229", D(17, down), plus(D(17, down), 5), [P['e17']], 240, state="line", moving="retreat")
go("e229", D(17, "19:00"), D(17, "19:20"), [off(SL, 300, 200)], 200, moving="retreat")

# Friday 18 May. A tank company goes round both flanks to fire into the reverse slopes and loses six tanks. D Company
# goes up the east end and is on top at 9:46; it holds under the Horseshoe's mortars and is dug in on the south-west
# slope by about one.
for id, edge, start, flank, h in (("tkw", (-300, 1450), off(SL, -150, 330), off(WFLANK, -20, -40), 90),
                                  ("tke", (200, 1450), off(SL, 120, 300), off(EFLANK, 10, -50), 270)):
    appear(id, D(18, "07:40"), edge, 180)
    go(id, D(18, "07:41"), D(18, "08:00"), [start], 175)
    go(id, D(18, "08:01"), D(18, "08:17"), [off(flank, 0, 150)], h)
    lose(id, D(18, "08:18"), 1)
    go(id, D(18, "08:19"), D(18, "08:28"), [flank], h)
    at(id, D(18, "08:33"), state="firing")
    for t in ("08:40", "08:50"): lose(id, D(18, t), 1)
    at(id, D(18, "09:40"), state="line")
go("d229", D(18, "08:30"), D(18, "09:10"), [off(SL, 170, 100)], 230, moving="line")
go("d229", D(18, "09:25"), D(18, "09:40"), [off(SL, 80, -10)], 250, moving="line")
go("d229", D(18, "09:40"), D(18, "09:46"), [off(CREST, 0, -10)], 270, state="firing", moving="charge")
at("d229", D(18, "10:10"), state="line")
go("d229", D(18, "12:30"), D(18, "13:00"), [P['d18']], 200, moving="line")

# ---- end of the battle: every unit on the map stands to the end ----
assert set(KEYS) == set(BASE), set(KEYS) ^ set(BASE)
for id in KEYS:
    if sec(KEYS[id][-1]["t"]) < sec(END): KEYS[id].append(K(END, last(id)))

# ---- assemble and check ----
def state_at(id, t):
    s = None
    for k in KEYS[id]:
        if sec(k["t"]) > sec(t): break
        s = k.get("state", s)
    return s
TOP = {"infantry": 6, "armor": 30}  # km/h, the fastest any leg may go
units = []
for id, side, short, name, commander, type, strength0, extra in OOB:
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
        assert state == "hidden" or (on_land((k["x"], k["y"])) and max(abs(k["x"]), abs(k["y"])) < HALF_EXTENT), (id, k["t"], (k["x"], k["y"]), "in the water or off the map")
    units.append(dict(id=id, side=side, name=name, short=short, commander=commander, type=type, strength=strength0, keys=ks, **extra))
for f in features:
    p = f.get("at") or [None]
    assert f.get("type") in ("cave", "smoke") or on_land(p), (f.get("name"), p, "a label in the water")
    for m in f.get("mouths", []): assert on_land(m[:2]), (f["name"], m, "a cave mouth in the water")
def strength_at(id, t): return next(k["strength"] for k in reversed(KEYS[id]) if "strength" in k and sec(k["t"]) <= sec(t))
def visible_at(id, t): return state_at(id, t) not in (None, "hidden")
assert BASE["g22"][6] == 215 and strength_at("g22", D(12, "19:30")) == 75, "G Company: 215 to 75 on 12 May"
assert strength_at("tk12", D(12, "19:00")) == 11 - 3 - 2, "three tanks knocked out and two lost to mines on 12 May"
assert carried("e229", "strength") == 40, "E Company 29th lost 160 on 17 May"
assert sum(1 for k in KEYS["e229"] if k.get("state") == "charge" and sec(k["t"]) >= sec(D(17, "17:00"))) == 4, "E Company four times up on 17 May"
assert strength_at("tke", D(16, "16:00")) == BASE["tke"][6] - 1, "one tank lost to the minefield on 16 May"
assert sum(strength_at(i, D(18, "07:00")) - carried(i, "strength") for i in ("tkw", "tke")) == 6, "six tanks on 18 May"
assert strength_at("courtney", D(14, "23:00")) == 40 and visible_at("courtney", D(14, "19:30")), "about forty at the foot at 19:30 and up at 23:00"
assert strength_at("courtney", D(15, "05:43")) + strength_at("k322", D(15, "05:43")) < 25, "fewer than 25 of Courtney's group and K Company at dawn"
assert strength_at("courtney", D(15, "08:00")) == 7 and not visible_at("courtney", D(15, "08:40")), "the seven ordered off at 8:00"
assert strength_at("k322", D(15, "11:36")) == 9, "K Company's one officer and eight men"
assert strength_at("dplt", D(15, "11:36")) == 11 and BASE["dplt"][6] == 60, "eleven of the platoon's sixty back at 11:36"
assert any(k["t"] == D(16, "17:10") and (k["x"], k["y"]) == (round(CREST[0]), round(CREST[1] + 15)) for k in KEYS["i322"]), "I Company on top at 17:10"
assert any(k["t"] == D(18, "09:46") and (k["x"], k["y"]) == (round(CREST[0]), round(CREST[1] - 10)) for k in KEYS["d229"]), "D Company on top at 9:46"

# ---- chapters: (time, title, text, camera centre, metres across, playback speed, when) ----
# `when` holds the clock time the sources record, GMT+9. Every figure is the research note's.
CHAPTERS = [
    (D(12, "07:00"), "The western anchor", "Saturday 12 May 1945. The 6th Marine Division has crossed the Asa River and faces the western end of the Shuri Line: Sugar Loaf, which the Japanese call Hill 52, with Half Moon to the south-east and the Horseshoe to the south-west. The three hills support one another. Col. Seiko Mita's 15th Independent Mixed Regiment holds them from caves and tunnels. Its men stay underground and off the map; the marks on the hills are cave mouths, and the fans before them show where they fire. Whether the Marines can take Sugar Loaf, and stay on top of it under the fire of the other two hills, is the question of the week.", off(SL, 0, 200), 2400, 60, None),
    (D(12, "08:07"), "George Company", "G Company of the 2nd Battalion, 22nd Marines, under Capt. Owen Stebbins, waits for its tanks. At 8:07 they are in position, and E and G Companies jump off. G goes south-east with eleven tanks toward the Asato River. Fire from the 1st Marine Division's zone slows E Company, and three of the tanks are quickly knocked out.", off(SL, -20, 420), 1300, 60, "8:07 AM"),
    (D(12, "14:00"), "Sugar Loaf", "By two G Company is on the high ground that overlooks Naha. Its leading platoon is caught in a mortar barrage, and the whole company goes forward with a platoon of tanks to bring it out. As the Marines reach Sugar Loaf a number of Japanese leave their positions. Stebbins is shot in both legs. Two tanks are lost to mines.", off(SL, -50, 170), 900, 60, "2:00 PM"),
    (D(12, "19:00"), "Seventy-five", "At nightfall G Company pulls back off the hill under a withering crossfire. By evening it is down to 75 men. The sun sets at 7:07, and the moon is new.", off(SL, -20, 250), 1300, 60, None),
    (D(13, "08:00"), "The 29th Marines", "Sunday 13 May. In the morning the 3rd Battalion, 29th Marines, comes into the battle east of the 22nd. The 22nd Marines' line runs about 300 yards north of Sugar Loaf's summit. A Japanese account puts the navy's Yamaguchi Battalion under Mita's regiment in front of Hill 52. Like the rest of the garrison, it is underground.", off(SL, 100, 300), 1600, 60, None),
    (D(13, "11:15"), "The delayed attack", "The division's attack, set for 7:30, goes in at 11:15, held back for supplies. E Company reaches the low hill that was its high-water mark the day before and is forced back. F Company, which waited through the morning for the 29th Marines to come abreast, attacks and is driven back. No one reaches Sugar Loaf's summit today.", off(SL, -60, 150), 900, 60, "11:15 AM"),
    (D(14, "07:30"), "Fox Company", "Monday 14 May. The 2nd Battalion, 22nd Marines, Lt. Col. Horatio Woodhouse, is to take the high ground west and north of Sugar Loaf and attack the hill from there. At 7:30 E and F Companies move forward very slowly; what is left of G is formed into one platoon to help F. F gains a foothold on the high ground just north of the hill. Its forward platoon pulls back across open ground past the burning hulks of three tanks hit by 47 mm antitank fire. Of fifty men who try to advance, only ten return.", off(SL, -120, 120), 1000, 60, "7:30 AM"),
    (D(14, "17:22"), "Tanks and smoke", "Woodhouse asks for more men to hold what he has taken, and at 3:45 K Company of the 3rd Battalion, 22nd Marines, is attached to him. At 5:22 F Company, with what is left of G, attacks Sugar Loaf a second time behind a line of tanks and an artillery smoke screen.", off(SL, -100, -20), 800, 60, "5:22 PM"),
    (D(14, "23:00"), "Courtney", "At 7:30 that evening Maj. Henry Courtney, the battalion's executive officer, had some forty survivors of F and G Companies at the foot of the hill, and Woodhouse sent a carrying party of 26 replacements up to him with supplies. At eleven Courtney and the forty-odd men still with him storm up the hill, throwing grenades ahead of them, and dig in at the top. Soon after midnight Courtney is killed leading a grenade attack on the reverse slope. He is awarded the Medal of Honor.", off(SL, -80, -60), 700, 30, "11 PM"),
    (D(15, "06:00"), "Twenty at dawn", "Tuesday 15 May. At 2:30 Woodhouse sent his reserve, K Company of the 3rd Battalion, 22nd Marines, woefully understrength, to reinforce Sugar Loaf. At dawn fewer than 25 Marines of Courtney's group and K Company are left on the hill; the Army's history counts one officer and nineteen exhausted men.", off(SL, -60, -40), 800, 60, None),
    (D(15, "08:00"), "Called off", "At 8:00 the seven men left of Courtney's group are ordered off the hill. A reinforced platoon of D Company, 2nd Battalion, 29th Marines, 60 men under 1st Lt. George Murphy, goes up into a new Japanese attack. By nine it has grown to at least a battalion along a 900-yard front. The sources do not name the unit; the replay draws the Yamaguchi Battalion. Maj. Thomas Myers of the 1st Battalion, 22nd Marines, is killed when his observation post is hit.", off(SL, 0, 60), 1200, 60, "8:00 AM"),
    (D(15, "11:36"), "Eleven of sixty", "At 11:36, its 350 grenades gone, the platoon draws back on Murphy's own initiative: eleven men left of the sixty. He is killed covering them. By 1:15 the attack is spent; the division counts over 585 Japanese dead in its zone. By 4:15 I and L Companies of the 3rd Battalion, 22nd Marines, hold the 2nd Battalion's old lines; it has lost 400 men in three days. East of the hill the 29th Marines attack Half Moon.", off(SL, 200, 40), 1600, 60, "11:36 AM"),
    (D(15, "23:00"), "Reinforcements in the dark", "Overnight the Japanese 32nd Army sends Mita's regiment a picked battalion made up from the service troops of the 1st Specially Established Brigade. Its route and strength are not recorded; the replay brings it up the Asato valley to go to ground behind Sugar Loaf.", off(SL, -100, -500), 1800, 60, None),
    (D(16, "08:00"), "Five companies", "Wednesday 16 May. At 8:00 five companies attack on a 1,000-yard front toward Sugar Loaf and Half Moon. Fire stops the 3rd Battalion, 22nd Marines, at its jump-off. A platoon of the 1st Battalion, 29th, attacks with tanks and is driven back, and the battalion's commander, Lt. Col. Jean Moreau, is seriously wounded by a shell in his observation post. G and I Companies of the 3rd Battalion, 29th, race to Half Moon's north slope, but grenades from caves on the south slope and fire crossing from both flanks and the rear sweep them, and slightly before dark they are pulled back.", off(SL, 250, -20), 1400, 60, "8:00 AM"),
    (D(16, "15:00"), "Item Company", "At 3:00 I Company of the 3rd Battalion, 22nd Marines, moves out with its tanks and reaches the hill without serious opposition. By 5:10 it is on top and digging in. The tanks try to go round the hill: a minefield stops them and claims one, and antitank fire keeps them off the west slope. Fire from both flanks forces the company back down.", off(SL, -40, 40), 1000, 60, "3:00 PM"),
    (D(16, "19:00"), "The bitterest day", "The 6th Marine Division's men later called the 16th their bitterest day of fighting on Okinawa; one of them, Cpl. James Day, put the division's losses that day at about 600. Col. Merlin Schneider reports the 22nd Marines' combat efficiency at 40 percent. In the night Lt. Col. Malcolm Donohoo of the 3rd Battalion, 22nd, is wounded, and the boundary moves west to put Sugar Loaf in the 29th Marines' zone.", off(SL, 250, 100), 1800, 60, None),
    (D(17, "05:45"), "First light on Hill 52", "Thursday 17 May. A Japanese account says that at first light the 1st Battalion of Mita's regiment, its commander at its head, comes out and secures Hill 52. By the American record too, the Japanese hold the summit this morning.", off(SL, 0, 50), 900, 30, None),
    (D(17, "08:55"), "Three battalions abreast", "At 8:55 the 29th Marines attack with three battalions abreast: the 1st and 3rd against Half Moon, the 2nd, with E Company leading, against Sugar Loaf from the east.", off(SL, 250, -100), 1800, 60, "8:55 AM"),
    (D(17, "11:55"), "The naval battalion", "A Japanese account says that at noon the navy's Yamaguchi Battalion counterattacks, and that its commander and nearly all of its men are killed. Its strength is not recorded.", off(SL, 100, -20), 800, 30, None),
    (D(17, "17:00"), "Easy Company", "At 5:00 E Company of the 2nd Battalion, 29th Marines, starts up Sugar Loaf's north-east slope. Three times it reaches the crest and is thrown off. At 6:30 it goes up a fourth time; at 6:40 Lt. Col. William Robb orders it off, out of ammunition. It has lost 160 men today.", off(SL, 40, -40), 800, 30, "5:00 PM"),
    (D(18, "08:00"), "Tanks on both flanks", "Friday 18 May. Through mines and accurate antitank fire, which cost six tanks, a company of medium tanks reaches positions on each flank of Sugar Loaf, from which it can fire into the reverse slopes.", off(SL, 0, 20), 1000, 60, None),
    (D(18, "09:46"), "Dog Company", "Capt. Howard Mabie's D Company of the 2nd Battalion, 29th Marines, works round both sides of the hill with the tanks and reaches the top at 9:46, and holds it. Mortar fire from the Horseshoe falls on Sugar Loaf, and the company is dug in by about one. From the start of the Tenth Army's attack on 11 May to the capture of Sugar Loaf the 6th Marine Division had 2,662 battle casualties and 1,289 cases of combat fatigue. The 4th Marines relieve the 29th the next day. This time the Marines on top are not thrown off: the 6th Marine Division holds Sugar Loaf.", off(SL, -20, -60), 1000, 30, "9:46 AM"),
]
# Each chapter as the narrator speaks it (docs/specs/narration.md, Period scripts): the same facts in 1940s newsreel and
# radio copy, numbers written as they are said.
# Chapters whose line waits for the line before to end, so it is not cut off (docs/specs/narration.md, The line and
# its chapter). Their title and caption wait with it; the map does not.
JOINED = set()
# Chapters whose script is cut to fit its time on screen: it may leave facts out, and never adds one.
BRIEF = set()

NARRATION = {
    "The western anchor": "Saturday, the twelfth of May, on Okinawa. The Sixth Marine Division faces the western end of the Shuri Line: Sugar Loaf, with Half Moon to the south-east and the Horseshoe to the south-west. The three hills support one another. Colonel Mita's regiment holds them from caves and tunnels. Whoever takes Sugar Loaf must stay on top of it, under the fire of the other two.",
    "George Company": "Seven minutes past eight. G Company of the Twenty-second Marines, under Captain Owen Stebbins, jumps off with eleven tanks, south-east toward the Asato River. Beside it E Company is slowed by fire from the next division's zone, and three of the tanks are quickly knocked out.",
    "Sugar Loaf": "Two o'clock. G Company is on the high ground overlooking Naha. Its leading platoon is caught in a mortar barrage, and the whole company goes forward with tanks to bring it out. As the Marines reach Sugar Loaf, a number of Japanese leave their positions. Stebbins is shot in both legs.",
    "Seventy-five": "Nightfall. Under a withering crossfire, G Company pulls back off the hill. It is down to seventy-five men.",
    "The 29th Marines": "Sunday, the thirteenth. A battalion of the Twenty-ninth Marines comes into the battle east of the Twenty-second, whose line runs about three hundred yards north of Sugar Loaf's summit. By a Japanese account, the navy's Yamaguchi Battalion has joined Mita's regiment in front of the hill. Like the rest of the garrison, it is underground.",
    "The delayed attack": "A quarter past eleven. The attack, set for half past seven, goes in late, held back for supplies. E Company reaches the low hill where it was stopped the day before, and is forced back. F Company attacks, and is driven back. No one reaches Sugar Loaf's summit today.",
    "Fox Company": "Monday, the fourteenth. Lieutenant Colonel Woodhouse's battalion is to take the high ground west and north of Sugar Loaf, and attack the hill from there. What is left of G Company is formed into one platoon. F Company gains a foothold just north of the hill. Its forward platoon pulls back across open ground, past the burning hulks of three tanks. Of fifty men who try to advance, only ten return.",
    "Tanks and smoke": "Woodhouse asks for more men to hold what he has taken, and is given K Company. Twenty-two minutes past five. F Company, with what is left of G, attacks Sugar Loaf a second time, behind a line of tanks and an artillery smoke screen.",
    "Courtney": "Eleven at night. Major Henry Courtney, the battalion's executive officer, has some forty men at the foot of the hill, and a carrying party with supplies. Throwing grenades ahead of them, they storm up the hill, and dig in at the top. Soon after midnight Courtney is killed leading a grenade attack on the reverse slope. He is awarded the Medal of Honor.",
    "Twenty at dawn": "Tuesday. At half past two Woodhouse sent up his reserve, K Company, woefully understrength. At dawn fewer than twenty-five Marines are left on the hill.",
    "Called off": "Eight o'clock. The seven men left of Courtney's group are ordered off the hill. A platoon of the Twenty-ninth Marines, sixty men under Lieutenant George Murphy, goes up into a new Japanese attack. By nine the attack has grown to at least a battalion, on a front of nine hundred yards.",
    "Eleven of sixty": "Eleven thirty-six. Its three hundred and fifty grenades gone, Murphy's platoon draws back on his own initiative: eleven men left of the sixty. He is killed covering them. By a quarter past one the attack is spent, and the division counts over five hundred and eighty-five Japanese dead in its zone. Woodhouse's battalion is relieved. It has lost four hundred men in three days.",
    "Reinforcements in the dark": "Overnight, the Japanese Thirty-second Army sends Mita's regiment a picked battalion, made up from service troops.",
    "Five companies": "Wednesday, the sixteenth. Eight o'clock. Five companies attack on a front of a thousand yards, toward Sugar Loaf and Half Moon. Fire stops one battalion at its jump-off. Two companies race to Half Moon's north slope. Grenades from caves on the south slope, and fire crossing from both flanks and the rear, sweep them. Slightly before dark they are pulled back.",
    "Item Company": "Three o'clock. Another company of the Twenty-second Marines moves out with its tanks, and reaches the hill without serious opposition. By ten past five it is on top and digging in. The tanks try to go round the hill. A minefield stops them, and antitank fire keeps them off the west slope. Fire from both flanks forces the company back down.",
    "The bitterest day": "The men of the Sixth Marine Division will call the sixteenth their bitterest day of fighting on Okinawa. The Twenty-second Marines' combat efficiency is reported at forty percent. In the night the boundary moves west, and Sugar Loaf passes to the Twenty-ninth Marines.",
    "First light on Hill 52": "Thursday, first light. By a Japanese account, the First Battalion of Mita's regiment comes out, its commander at its head, and secures Hill Fifty-two. By the American record too, the Japanese hold the summit this morning.",
    "Three battalions abreast": "Five to nine. The Twenty-ninth Marines attack with three battalions abreast: two against Half Moon, and one against Sugar Loaf from the east, E Company leading.",
    "The naval battalion": "Noon. By a Japanese account, the navy's Yamaguchi Battalion counterattacks, and its commander and nearly all of its men are killed.",
    "Easy Company": "Five o'clock. E Company starts up Sugar Loaf's north-east slope. Three times it reaches the crest, and three times it is thrown off. At half past six it goes up a fourth time. At six forty Lieutenant Colonel Robb orders it off, out of ammunition. It has lost a hundred and sixty men today.",
    "Tanks on both flanks": "Friday, the eighteenth. Through mines and accurate antitank fire, at a cost of six tanks, a company of Shermans reaches positions on each flank of Sugar Loaf. From there they can fire into the reverse slopes.",
    "Dog Company": "Nine forty-six. Captain Howard Mabie's D Company works round both sides of the hill with the tanks, reaches the top, and holds it. Mortar fire from the Horseshoe falls on Sugar Loaf, and by about one the company is dug in. Since the eleventh of May, the Sixth Marine Division has had two thousand six hundred and sixty-two battle casualties. This time the Marines on top of Sugar Loaf are not thrown off.",
}
# Cues (ADR-0038): words of a chapter's line tied to a moment of the battle, a sound, or both, in the order they are
# spoken. `at` is the words; the cue's moment is the first of them. `t` is the time of the action they name (day, then
# clock time), a key of `unit` above: while the line is read, the clock follows the voice to it. `sound` says what is
# heard, and `take` is the library take that stands in for it until Dave auditions it; a sound with no take is on the
# search list. To keep the map to the narrator, reconstructed hours were moved (see sources, "Placed by inference"): on
# 12 May G Company and its tanks reach the hill at 8:35 and lose three tanks by 8:40, and the afternoon attack goes at
# 14:15 and reaches the top at 14:27; on 13 May 3/29 comes in at 8:01, and E is forced back at 11:40 (F's attack
# stays in the afternoon); on 14 May F's foothold is at 8:20, the three tanks burn by 8:36 and the forty are lost at 8:52, and Courtney is
# on the hump at 23:06; the picked battalion comes up at 23:01 on 15 May; on 16 May 3/29 races to Half Moon at 8:32, I
# Company is at the foot at 15:18, the tanks go round at 15:20, and the 29th takes over from 19:40; on 17 May the 1st
# Battalion comes out at 5:46, the naval battalion is cut down from 12:04 and E Company's first climb is 17:00 to 17:08;
# on 18 May the tanks lose their first two at 8:18 and are on the flanks at 8:28.
def cue(at_, t=None, unit=None, state=None, sound=None, take=None):
    c = dict(at=at_, t=D(*t) if t else None, unit=unit, state=state, sound=sound, take=f"ww2/{take}.m4a" if take and "/" not in take else take)
    return {k: v for k, v in c.items() if v is not None}
CUES = {
    "George Company": [
        cue("jumps off", (12, "08:08"), "tk12", "column", sound="Shermans moving off", take="engine-1"),
        cue("slowed by fire", unit="ef22", sound="Japanese machine guns at a distance", take="mg-11"),
        cue("quickly knocked out", (12, "08:40"), "tk12", "firing", sound="a Sherman hit and blowing up", take="common/blast-5.m4a")],
    "Sugar Loaf": [
        cue("mortar barrage", unit="g22", sound="Japanese mortar bombs bursting", take="heavy-5"),
        cue("goes forward", (12, "14:16"), "g22", "line", sound="Shermans moving up with the infantry", take="engine-3"),
        cue("reach Sugar Loaf", (12, "14:27"), "g22", "firing"),
        cue("leave their positions", (12, "14:28"), "jsl", "retreat"),
        cue("Stebbins is shot", unit="g22", sound="a single Japanese rifle shot", take="volley-12")],
    "Seventy-five": [
        cue("withering crossfire", unit="g22", sound="Japanese machine guns firing from two sides", take="mg-10"),
        cue("pulls back", (12, "19:04"), "g22", "retreat")],
    "The 29th Marines": [cue("comes into the battle", (13, "08:04"), "b329", "column")],
    "The delayed attack": [
        cue("goes in late", (13, "11:18"), "ef22", "line"),
        cue("reaches the low hill", (13, "11:30"), "ef22", "firing"),
        cue("forced back", (13, "11:40"), "ef22", "retreat"),
        cue("attacks", sound="Marine rifles and machine guns", take="volley-23")],
    "Fox Company": [
        cue("gains a foothold", (14, "08:20"), "ef22", "skirmish"),
        cue("burning hulks", (14, "08:36"), "tk12", "firing"),
        cue("only ten return", (14, "08:52"), "ef22", "line")],
    "Tanks and smoke": [
        cue("attacks Sugar Loaf", (14, "17:25"), "ef22", "charge"),
        cue("line of tanks", (14, "17:28"), "tk12", "column", sound="a line of Shermans moving up", take="engine-2"),
        cue("artillery smoke screen", sound="105 mm howitzers firing smoke shell", take="gun-23")],
    "Courtney": [
        cue("Throwing grenades", unit="courtney", sound="hand grenades bursting close"),
        cue("storm up the hill", (14, "23:04"), "courtney", "charge"),
        cue("dig in at the top", (14, "23:06"), "courtney", "firing")],
    "Called off": [
        cue("ordered off", (15, "08:02"), "courtney", "retreat"),
        cue("goes up", (15, "08:10"), "dplt", "line"),
        cue("new Japanese attack", (15, "08:12"), "jyama", "charge", sound="Japanese light and heavy machine guns", take="mg-9")],
    "Eleven of sixty": [cue("draws back", (15, "11:40"), "dplt", "retreat")],
    "Reinforcements in the dark": [cue("picked battalion", (15, "23:04"), "jpick", "column")],
    "Five companies": [
        cue("Five companies attack", unit="b129", sound="Marine rifles and machine guns along a wide front", take="volley-22"),
        cue("Fire stops", (16, "08:30"), "b322", "firing", sound="Japanese machine guns", take="mg-13"),
        cue("race to", (16, "08:38"), "b329", "line"),
        cue("Grenades from caves", unit="b329", sound="hand grenades bursting close"),
        cue("fire crossing", unit="b329", sound="Japanese machine guns firing from both flanks", take="mg-11"),
        cue("sweep them", (16, "08:50"), "b329", "firing")],
    "Item Company": [
        cue("with its tanks", unit="tke", sound="Shermans moving out", take="engine-1"),
        cue("reaches the hill", (16, "15:18"), "i322", "line"),
        cue("try to go round", (16, "15:26"), "tkw", "column"),
        cue("minefield stops them", (16, "15:32"), "tke", "firing", sound="a mine exploding under a Sherman", take="common/blast-6.m4a"),
        cue("antitank fire keeps them off", (16, "15:38"), "tkw", "firing", sound="a Japanese 47 mm antitank gun firing")],
    "The bitterest day": [
        cue("boundary moves west", (16, "19:42"), "b122", "column"),
        cue("passes to the Twenty-ninth", (16, "19:50"), "e229", "column")],
    "First light on Hill 52": [
        cue("comes out", (17, "05:47"), "j151", "charge"),
        cue("secures Hill Fifty-two", (17, "05:51"), "j151", "firing")],
    "Three battalions abreast": [
        cue("attack with three battalions", (17, "08:58"), "b129", "line", sound="Marine rifles and machine guns, far off", take="volley-24"),
        cue("E Company leading", (17, "09:10"), "e229", "line")],
    "The naval battalion": [
        cue("counterattacks", (17, "11:58"), "jyama", "charge", sound="Japanese machine guns in a counterattack", take="mg-12"),
        cue("are killed", (17, "12:04"), "jyama", "firing")],
    "Easy Company": [
        cue("starts up", (17, "17:01"), "e229", "charge"),
        cue("reaches the crest", (17, "17:05"), "e229", "firing"),
        cue("thrown off", (17, "17:08"), "e229", "retreat", sound="Japanese mortar bombs and grenades bursting on the crest", take="heavy-6")],
    "Tanks on both flanks": [
        cue("mines and accurate antitank fire", unit="tkw", sound="a mine exploding under a Sherman", take="common/blast-7.m4a"),
        cue("cost of six tanks", (18, "08:18"), "tkw"),
        cue("reaches positions", (18, "08:28"), "tke", "line"),
        cue("fire into the reverse slopes", (18, "08:33"), "tkw", "firing", sound="Shermans' 75 mm guns firing", take="gun-2")],
    "Dog Company": [cue("Mortar fire from the Horseshoe", unit="d229", sound="Japanese mortar bombs bursting on the hill", take="heavy-5")],
}
assert set(CUES) <= set(NARRATION), set(CUES) - set(NARRATION)
assert set(NARRATION) == {c[1] for c in CHAPTERS}, "every chapter has a narration script, and no script lacks a chapter"
events = [dict(t=t, title=a, text=b, narration=NARRATION[a], **({"joined": True} if a in JOINED else {}), **({"brief": True} if a in BRIEF else {}),
               at=list(at_), view=v, speed=s, **({"when": w} if w else {}), **({"cues": CUES[a]} if a in CUES else {})) for t, a, b, at_, v, s, w in CHAPTERS]
for e in events:  # without `when` the card speaks the nearest hour (chapterWhen in the page), so it must be near the frame's clock
    s = sec(e["t"]) % 86400 + 7 * 3600; hh = [n % 12 or 12 for n in (int(s // 3600) % 24, int(s // 3600 + 1) % 24)]; num = re.search(r"\d+", e.get("when", ""))
    assert not num or int(num[0]) in hh, (e["t"], e["when"], "the card's hour is not the frame's")
    assert "when" in e or abs(s - math.floor(s / 3600 + 0.5) * 3600) <= 15 * 60, (e["t"], e["title"], "give it a when")
    assert e["speed"] in (1, 2, 5, 10, 20, 30, 60, 120, 300, 600, 1800, 3600, 7200), (e["title"], e["speed"], "not a speed the menu offers (sim.js SPEEDS)")
    assert on_land(e["at"]) and max(map(abs, e["at"])) + e["view"] / 2 <= HALF_EXTENT + 300, (e["title"], "a frame off the map")
assert [sec(e["t"]) for e in events] == sorted(sec(e["t"]) for e in events)

OUTCOME = {"result": "American victory: D Company, 29th Marines, took Sugar Loaf on the morning of 18 May and held it", "losses": [
    ["american", "The 6th Marine Division, from the start of the Tenth Army attack on 11 May to nightfall on 18 May: 2,662 battle casualties and 1,289 cases of combat fatigue (Okinawa: The Last Battle; Okinawa: Victory in the Pacific). G Company, 22nd Marines, down to 75 men on 12 May; the 2nd Battalion, 22nd Marines, 400 in the three days before its relief on 15 May; E Company, 29th Marines, 160 on 17 May; six tanks on 18 May."],
    ["japanese", "No unit totals were found. On 15 May the 6th Marine Division counted over 585 Japanese dead in its zone and estimated 446 more killed by its supporting fires or sealed in caves and tombs. A Japanese account says the navy's Yamaguchi Battalion lost its commander and nearly all its men on 17 May."]],
    "note": "Clock times are Tenth Army local time, GMT+9. The Japanese garrison is drawn only when the record brings it out of its caves; the rest of the time its cave mouths stand for it."}
SOURCES = [
    "Charles S. Nichols Jr. and Henry I. Shaw Jr., <a href='https://www.ibiblio.org/hyperwar/USMC/USMC-M-Okinawa/USMC-M-Okinawa-9.html' target='_blank'><i>Okinawa: Victory in the Pacific</i></a> (USMC Historical Branch, 1955), chapters VIII and IX, appendices III, V and VI, and maps 24 to 26: 8:07 on 12 May, G on the high ground by 14:00, its trapped platoon, the attack with a platoon of tanks and the two tanks lost to mines, the 75 left; 13 May's attack delayed from 7:30 to 11:15 and thrown back; E and F at 7:30 on 14 May, the three burned tanks, K Company attached at 15:45, 1/29 in the line at 16:30, F's attack behind tanks and smoke at 17:22, about forty at the foot under Courtney at 19:30 and the carrying party of 26 replacements sent up to replenish supplies and thicken the lines, the storming of the hill at 23:00, Courtney killed shortly after midnight; K Company up at 2:30 on 15 May, the seven ordered off at 8:00, a 60-man platoon's eleven back at 11:36, Myers killed, the 585 and 446 Japanese dead, I and L Companies in 2/22's lines by 16:15; the picked battalion of the 1st Specially Established Brigade; 3/22 stopped at 8:30 on 16 May, 1/29's attack with tanks driven back, I Company out at 15:00 and on top at 17:10, the minefield, the 40 percent, the boundary; 8:55 on 17 May, E Company's climbs from 17:00, the final assault at 18:30, Robb's order at 18:40, the 160; six tanks, 9:46 and the Horseshoe's mortars on 18 May; the commanders and the 15th Independent Mixed Regiment's strength; the places of Half Moon, the Horseshoe, the villages and the Marine units.",
    "Roy E. Appleman, James M. Burns, Russell A. Gugeler and John Stevens, <a href='https://www.ibiblio.org/hyperwar/USA/USA-P-Okinawa/USA-P-Okinawa-13.html' target='_blank'><i>Okinawa: The Last Battle</i></a> (US Army in World War II, 1948), chapters XII to XIV and appendix B: G Company's eleven tanks and the three quickly knocked out, the Japanese who fled, the three hills, the plan for 14 May and the fifty of whom ten returned; the dawn of 15 May; Capt. Howard Mabie's D Company and its platoon of 60 under 1st Lt. George Murphy, who ran out of grenades, withdrew on his own initiative and was killed covering his men; the attack spent at 13:15 and 2/22's 400 casualties; five companies at 8:00 on 16 May, the tanks kept off the west slope, the bitterest day; E Company's climbs; the 2,662 and 1,289; the relief by the 4th Marines; the dry weather.",
    "Benis M. Frank and Henry I. Shaw Jr., <a href='https://www.ibiblio.org/hyperwar/USMC/V/USMC-V-II-8.html' target='_blank'><i>Victory and Occupation</i></a> (USMC, 1968), part II chapters 1, 7 and 8: the 15th Independent Mixed Regiment and the 44th Independent Mixed Brigade, the triangle of hills, 23:00 on 14 May, the 900-yard front of 15 May, the makeshift battalion, the crossing fires on Half Moon on 16 May.",
    "Joseph H. Alexander, <a href='https://www.ibiblio.org/hyperwar/USMC/USMC-C-Okinawa/index.html' target='_blank'><i>The Final Campaign: Marines in the Victory on Okinawa</i></a> (USMC, 1996), pages 35 to 39: Mita commanding the 15th Independent Mixed Regiment, Stebbins shot in both legs, the bitterest day and Cpl. James Day's 600, E Company's four assaults and its 160.",
    "<i>Senshi Sōsho</i> vol. 11, as summarised in Japanese by <a href='https://okinawa-senshi.boy.jp/sugarloaf-n.htm' target='_blank'>okinawa-senshi.boy.jp</a> and in <a href='https://sdstudies.com/history/sugar-loaf-hill-okinawa-1945' target='_blank'>sdstudies.com</a>'s chronology of the summit; Japanese Wikipedia, 'シュガーローフの戦い' and '独立混成第15連隊': the Yamaguchi Battalion under the 15th Independent Mixed Regiment from 13 May and its counterattack at noon on 17 May, and the 1st Battalion's counterattack at first light on 17 May. The official histories do not give these.",
    "Secondary, for what the official histories do not give: the National WWII Museum, 'A little hill called Sugar Loaf' (G Company's 215 at dawn on 12 May); Henry A. Courtney Jr.'s Medal of Honor citation; the Sixth Marine Division association's pages (the concrete reverse slope positions).",
    "How they were read: the four official histories were read in full on HyperWar on 28 November 2026, each fact checked against a quoted passage and its page, and the 1955 history's maps opened as images. The Japanese accounts and the secondary pages were read through search excerpts only. The research note on issue #102 tags each fact with its source.",
    "Places: Sugar Loaf's summit from TracesOfWar and Stars and Stripes Okinawa; Half Moon and the Horseshoe from the 1955 history's maps 24 to 26, to about 75 and 50 m; Sugar Loaf's west hump, Takamotoji, Makabe and the Marine units' places of 13 to 18 May from the same maps. Sunrise 5:45 and sunset 7:07 PM on 12 May from the NOAA formulae; new moon on 12 May.",
    "Terrain: " + T["source"] + ". A surface model of today's Naha New Town: the buildings are stripped with a 30 m opening filter. Half Moon is now housing and the Horseshoe has been levelled; neither is rebuilt, because the 1945 maps' heights are not tied to the surface model's.",
    "Placed by inference, not from the sources: every route and every place a unit stood between the recorded moments, and the 22nd Marines' start line and 1/22's and 3/22's ground; every cave mouth and the way it fires; which unit made the attack of 15 May (the books do not name it; the Yamaguchi Battalion is drawn); where the picked battalion went; the time of G Company's afternoon attack on 12 May; the Japanese strengths (the 1st Battalion 15th IMR at 600, the Yamaguchi Battalion at 400 from the one 415-man naval battalion the 1955 history describes, the picked battalion at 500, the men who fled Sugar Loaf on 12 May at 40); every company at 200 and battalion at 800 except where the record counts them, and K Company at 50; Courtney's group drawn as forty, without the 26 replacements, with G Company's survivors in it and E and F Companies' drawn strength not reduced for it; K Company's remnant coming down with the platoon at 11:36; the losses drawn on 13 to 17 May beyond the recorded ones; the tanks of 12 May drawn as three knocked out and then two lost to mines, which the books may count as the same tanks; the tanks with F Company on 14 May drawn as the same unit; the medium tank company split into a platoon of seven and one of eight, the 16 May loss on the east flank.",
]

battle = dict(
    id="sugar-loaf", name="Sugar Loaf Hill", date="1945-05-12", dateText="12 to 18 May 1945",
    place="Sugar Loaf, Half Moon and the Horseshoe, north of Naha, Okinawa",
    origin=dict(lat=LAT0, lon=LON0), extent=2 * HALF_EXTENT, start=START, end=END, sunrise="05:45", sunset="19:07", speed=60, lapse=3600, menPerDot=5,
    water=WATER, terrainExaggeration=2, contourInterval=2, trees=dict(density=0.0001), wind=dict(x=0.5, y=0.3),
    view=dict(x=0, y=0, width=2 * HALF_EXTENT),
    sides=dict(american=dict(name="Americans (6th Marine Division, Shepherd: the 22nd and 29th Marines, the 6th Tank Battalion)", color="#3a5f9e", light="#7d9bd0", dark="#1d3561"),
               japanese=dict(name="Japanese (44th Independent Mixed Brigade: Mita's 15th Independent Mixed Regiment, with navy and attached battalions)", color="#b8322a", light="#de5d50", dark="#5c1712")),
    features=features, units=units, events=events, outcome=OUTCOME, sources=SOURCES,
)
battle["sound"] = {"kit": {"american": "us", "japanese": "jp"}}
json.dump(battle, open(HERE + "battle.json", "w"), indent=1, ensure_ascii=False)
print(len(units), "units,", len(events), "chapters,", len(features), "features")
# Which units each chapter's frame holds at its moment, so a caption never names a unit the camera leaves out.
def pose(id, t):
    ks = KEYS[id]; prev = [k for k in ks if sec(k["t"]) <= sec(t)][-1]; nxt = [k for k in ks if sec(k["t"]) > sec(t)]
    if not nxt or (prev["x"], prev["y"]) == (nxt[0]["x"], nxt[0]["y"]): return (prev["x"], prev["y"])
    f = (sec(t) - sec(prev["t"])) / (sec(nxt[0]["t"]) - sec(prev["t"])); return (prev["x"] + f * (nxt[0]["x"] - prev["x"]), prev["y"] + f * (nxt[0]["y"] - prev["y"]))
for e in events:
    r = e["view"] / 2; inside = [u["id"] for u in units if state_at(u["id"], e["t"]) not in (None, "hidden") and abs(pose(u["id"], e["t"])[0] - e["at"][0]) <= r and abs(pose(u["id"], e["t"])[1] - e["at"][1]) <= r]
    print(f"{e['t']} {e['title']}: {' '.join(inside)}")
