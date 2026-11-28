# Builds battles/sugar-loaf/battle.json and strips the buildings from terrain.json. Run from the repo root:
# python3 battles/sugar-loaf/make.py
# Local metres from 26.2245N 127.6965E (x east, y north), 270 m north-north-east of Sugar Loaf. The 3 km square holds
# Sugar Loaf, Half Moon and the Horseshoe, the 22nd Marines' start line of 12 May, 3/22's ground toward Naha, the 29th
# Marines' ground to the east and the Asato valley to the south. Shuri is off the map to the east-south-east and Naha to
# the south-west. Every place is kept in latitude and longitude and converted once; anchors are the research note's
# (issue #102), and every place it gives at ±150 m or worse is labelled "about here". Clock times are Tenth Army local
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
# for housing and are not rebuilt: no 1945 contour map was read. The cells at or below 0.5 m are the Asa River mouth and
# the harbour edge; they stay water, and dry ground is kept above it. An opening is idempotent, so a rerun on the stripped
# grid gives the same ground (asserted below); the surface model itself is in the terrain commit.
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
PLACES = {
    'sl': (26.22255, 127.69601),     # Sugar Loaf's summit, Asato Hill 52: TracesOfWar and Stars and Stripes, ±30 m
    'hm': (26.21968, 127.70052),     # Half Moon: a quarter mile south-east, set on the DEM's rise, ±150 m
    'hs': (26.22057, 127.69521),     # the Horseshoe: south to south-west, ±150 m
    'asato': (26.21788, 127.69601),  # the Asato River's valley floor south of the hills
    'naha': (26.2145, 127.6850), 'shuri': (26.2203, 127.7095),  # labels toward the two towns
    'line12': (26.2288, 127.6955),   # the 22nd Marines' start line, 12 May, ±300 m
    'r22': (26.2284, 127.6900),      # 3/22's sector toward Naha, ±400 m
    'e29': (26.2266, 127.7025),      # 3/29 coming into the line on 13 May, ±400 m
}
P = {k: M(*v) for k, v in PLACES.items()}
def off(p, dx, dy): return (p[0] + dx, p[1] + dy)
SL, HM, HS = P['sl'], P['hm'], P['hs']
CREST = SL                      # the summit
FOOT = off(SL, -6, 110)         # the foot of the forward (north) slope
WFLANK, EFLANK = off(SL, -180, -10), off(SL, 175, -20)  # where the tanks went round the hill

# ---- features ----
def label(name, p, **kw): return dict(name=name, at=list(p), **kw)
features = [
    label("Sugar Loaf (Hill 52)", off(SL, -250, 40)),
    label("Half Moon (about here; built over)", off(HM, 0, -80)),
    label("Horseshoe (about here; levelled)", off(HS, -40, -80)),
    label("Asato River", P['asato'], rot=-8),
    label("to Naha", P['naha']),
    label("to Shuri", P['shuri']),
]
# Caves (ADR-0026). The record places the positions, not the mouths: Sugar Loaf's "concrete reverse slope positions", the
# Horseshoe's "many mortar positions", Half Moon's caves and tunnels. Every mouth and heading is inferred. Sugar Loaf's
# mouths cover its flanks and the reverse slope; the Horseshoe's and Half Moon's fire on Sugar Loaf's crest and flanks and
# on the ground north of them. Each fires while an attack is on the ground it covers.
def D(day, hm): return f"1945-05-{day:02d} {hm}"
def spans(*pairs): return [{"from": a, "until": b} for a, b in pairs]
SL_FIRE = spans((D(12, "08:10"), D(12, "11:30")), (D(12, "14:50"), D(12, "19:10")), (D(13, "13:50"), D(13, "15:50")),
                (D(14, "14:00"), D(14, "17:00")), (D(14, "19:50"), D(15, "08:10")), (D(16, "15:10"), D(16, "18:10")),
                (D(17, "05:40"), D(17, "06:30")), (D(17, "09:20"), D(17, "19:10")), (D(18, "08:20"), D(18, "10:00")))
HS_FIRE = spans((D(12, "14:50"), D(12, "19:10")), (D(13, "13:50"), D(13, "15:50")), (D(14, "14:00"), D(14, "17:00")),
                (D(14, "19:50"), D(15, "08:10")), (D(16, "15:10"), D(16, "18:10")), (D(17, "09:20"), D(17, "19:10")),
                (D(18, "08:20"), D(18, "14:00")))
HM_FIRE = spans((D(12, "14:50"), D(12, "19:10")), (D(13, "08:00"), D(13, "15:50")), (D(15, "08:30"), D(15, "18:00")),
                (D(16, "14:00"), D(16, "18:10")), (D(17, "08:55"), D(17, "19:10")), (D(18, "08:20"), D(18, "14:00")))
def mouth(p, h): return [p[0], p[1], h]
features += [
    dict(type="cave", name="Sugar Loaf's reverse slope", side="japanese",
         mouths=[mouth(off(SL, -95, -20), 285), mouth(off(SL, 95, -25), 75), mouth(off(SL, 0, -75), 180)],
         units=["j151", "jyama", "jsl"], fire=SL_FIRE),
    dict(type="cave", name="Horseshoe positions", side="japanese",
         mouths=[mouth(off(HS, -50, 30), 20), mouth(off(HS, 20, 50), 10), mouth(off(HS, 70, 10), 35)], fire=HS_FIRE),
    dict(type="cave", name="Half Moon positions", side="japanese",
         mouths=[mouth(off(HM, -70, 55), 315), mouth(off(HM, 0, 70), 345), mouth(off(HM, 70, 50), 10)], fire=HM_FIRE),
    # F Company's smoke screen on 14 May, drawn as smoke over the forward slope
    dict(type="smoke", name="smoke screen", at=list(off(FOOT, 0, -30)), rate=12, spread=180, **{"from": D(14, "14:00"), "until": D(14, "15:00")}),
]

# ---- order of battle: (id, side, short, name, commander, type, strength, extra) ----
# Strengths are the note's: G Company's 215; 200 a company and 800 a battalion where none is recorded; the Japanese
# battalions at 600 and 500, which the sources read do not give. Courtney's 45 are drawn apart from G and F.
UNK = "not named in the sources read"
OOB = [
    ("g22", "american", "G Company", "G Company, 2nd Battalion, 22nd Marines", "Capt. Owen T. Stebbins", "infantry", 215, {}),
    ("ef22", "american", "E, F/2/22", "E and F Companies, 2nd Battalion, 22nd Marines", "Lt. Col. Horatio C. Woodhouse Jr. (2/22)", "infantry", 400, {}),
    ("courtney", "american", "Courtney", "Maj. Courtney's 45 volunteers from G and F Companies, 2/22", "Maj. Henry A. Courtney Jr.", "infantry", 45, {}),
    ("b122", "american", "1/22", "1st Battalion, 22nd Marines", "Maj. Thomas J. Myers (killed 15 May)", "infantry", 800, {}),
    ("i322", "american", "I Company", "I Company, 3rd Battalion, 22nd Marines", UNK, "infantry", 200, {}),
    ("b322", "american", "3/22", "3rd Battalion, 22nd Marines, with K and L Companies", "Lt. Col. Malcolm O. Donohoo (wounded 16 May)", "infantry", 600, {}),
    ("b129", "american", "1/29", "1st Battalion, 29th Marines", "Lt. Col. Jean W. Moreau (wounded 16 May)", "infantry", 800, {}),
    ("b329", "american", "3/29", "3rd Battalion, 29th Marines", "Lt. Col. Erma A. Wright", "infantry", 800, {}),
    ("d229", "american", "D Company", "D Company, 2nd Battalion, 29th Marines", UNK, "infantry", 200, {}),
    ("e229", "american", "E Company", "E Company, 2nd Battalion, 29th Marines", UNK, "infantry", 200, {}),
    ("f229", "american", "F/2/29", "F Company, 2nd Battalion, 29th Marines", UNK, "infantry", 200, {}),
    ("tk12", "american", "Tanks", "Shermans of the 6th Tank Battalion with the 22nd Marines: eleven with G Company on 12 May", UNK, "armor", 11, {}),
    ("tkw", "american", "Tanks (W)", "6th Tank Battalion, a platoon going round the west flank (16 and 18 May)", UNK, "armor", 7, {}),
    ("tke", "american", "Tanks (E)", "6th Tank Battalion, a platoon going round the east flank (16 and 18 May)", UNK, "armor", 8, {}),
    ("jsl", "japanese", "15th IMR", "Men of the 15th Independent Mixed Regiment on Sugar Loaf, 12 May", "Col. Seiko Mita (the regiment)", "infantry", 40, {}),
    ("j151", "japanese", "I/15 IMR", "1st Battalion, 15th Independent Mixed Regiment", UNK, "infantry", 600, {}),
    ("jyama", "japanese", "Yamaguchi Battalion", "Yamaguchi Battalion (navy), under the 15th Independent Mixed Regiment from 13 May", "Yamaguchi", "infantry", 500, {}),
    ("jito", "japanese", "Itō Battalion", "Itō Battalion, sent to the 15th Independent Mixed Regiment on the night of 15-16 May", UNK, "infantry", 500, {}),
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
place("b129", off(P['e29'], 350, 1150), 200, "hidden")
place("b329", off(P['e29'], 50, 1150), 200, "hidden")
place("d229", (300, 1450), 190, "hidden")
place("e229", (250, 1450), 190, "hidden")
place("f229", (350, 1450), 190, "hidden")
place("tk12", (-150, 1450), 170, "hidden")
place("tkw", (-300, 1450), 180, "hidden")
place("tke", (200, 1450), 180, "hidden")
place("jsl", off(SL, 0, -60), 180, "hidden")
place("j151", off(SL, 0, -80), 0, "hidden")
place("jyama", off(SL, 10, -70), 0, "hidden")
place("jito", (-300, -1450), 10, "hidden")

# ---- movements ----
# Recorded: G's tanks at 8:07 and its 215 to 75 by nightfall on 12 May; 3/29 in the line on the morning of the 13th;
# Courtney's 45 on the summit after 20:00 on the 14th and twenty left at dawn; 7:30 on the 15th; I Company out at 15:00
# on the 16th; the 1st Battalion 15th IMR at first light and the Yamaguchi Battalion at noon on the 17th; the 29th at
# 8:55 and E Company's climbs from 17:00 to 18:40; D Company on top at 9:46 on the 18th, six tanks lost. Every route,
# every place a unit stood between them and every loss split below the recorded totals is inferred.

# Saturday 12 May. G goes south-east with eleven tanks; two platoons are stopped by fire. In the afternoon it goes up
# Sugar Loaf four times in all and comes back at nightfall with 75 of its 215. A unit fires only for the half hour
# round each move: a long stand in the `firing` state would hold the time-lapse for hours.
appear("tk12", D(12, "07:44"), (-150, 1450), 170)
go("tk12", D(12, "07:45"), D(12, "08:07"), [off(LINE, -30, -20)], 170)
go("g22", D(12, "08:07"), D(12, "08:50"), [off(SL, -30, 340)], 160, state="skirmish", moving="line")
go("tk12", D(12, "08:08"), D(12, "08:50"), [off(SL, 30, 380)], 160, state="firing")
lose("g22", D(12, "09:15"), 25); at("g22", D(12, "09:20"), state="line"); at("tk12", D(12, "09:20"), state="line")
go("g22", D(12, "14:30"), D(12, "14:50"), [FOOT], 175, moving="line")
go("tk12", D(12, "14:30"), D(12, "14:50"), [off(SL, 40, 270)], 170, state="firing")
at("tk12", D(12, "15:20"), state="line")
at("jsl", D(12, "15:03"), state="hidden")
CLIMBS = [("15:00", "15:15"), ("15:50", "16:05"), ("16:40", "16:55"), ("17:30", "17:45")]  # four times up, three of them "more"
for (up, down), n in zip(CLIMBS, (30, 30, 25, 15)):
    go("g22", D(12, up), plus(D(12, up), 5), [off(CREST, 0, 15)], 175, state="firing", moving="charge")
    lose("g22", plus(D(12, down), -1), n)
    go("g22", D(12, down), plus(D(12, down), 5), [FOOT], 175, state="line", moving="retreat")
# the Japanese who "fled from their positions" when G reached the top: out of the reverse slope and off to the Horseshoe
keys("jsl", [K(D(12, "15:04"), off(SL, 0, -45), h=200, state="retreat")])
go("jsl", D(12, "15:05"), D(12, "15:12"), [off(HS, 20, 40)], 200, state="retreat", moving="retreat")
hide("jsl", D(12, "15:13"))
go("g22", D(12, "19:00"), D(12, "19:20"), [off(LINE, 20, -230)], 170, moving="retreat", strength=75)
go("tk12", D(12, "19:00"), D(12, "19:30"), [(-150, 1450)], 0)
hide("tk12", D(12, "19:31"))
go("ef22", D(12, "19:30"), D(12, "20:00"), [off(LINE, -50, -190)], 170)

# Sunday 13 May. 3/29 comes in east of the 22nd in the morning. In the afternoon elements of the 22nd (drawn as E and F)
# reach the summit and are driven off by the Shuri guns and a counterattack (drawn as the Yamaguchi Battalion).
appear("b329", D(13, "07:28"), off(P['e29'], 50, 1150), 190, "column")
go("b329", D(13, "07:30"), D(13, "08:00"), [P['e29']], 200)
go("ef22", D(13, "13:30"), D(13, "13:50"), [off(FOOT, -20, 10)], 175, moving="line")
go("ef22", D(13, "13:50"), D(13, "14:00"), [off(CREST, -10, 20)], 175, state="firing", moving="charge")
keys("jyama", [K(D(13, "14:20"), off(SL, 0, -70), h=0, state="charge")])
go("jyama", D(13, "14:21"), D(13, "14:27"), [off(CREST, 10, -45)], 0, state="firing", moving="charge")
lose("ef22", D(13, "14:35"), 40); lose("jyama", D(13, "14:35"), 40)
go("ef22", D(13, "14:40"), D(13, "15:00"), [off(LINE, -50, -190)], 170, moving="retreat")
go("jyama", D(13, "14:40"), D(13, "14:50"), [off(SL, 0, -70)], 180, state="line", moving="retreat")
hide("jyama", D(13, "14:51"))

# Monday 14 May. F goes forward behind tanks and smoke; 2/22 takes the forward slopes but cannot get over them. After
# dark Courtney's 45 go up; twenty are left at dawn.
appear("tk12", D(14, "13:40"), (-150, 1450), 170)
go("tk12", D(14, "13:41"), D(14, "14:00"), [off(SL, 40, 300)], 175, state="firing")
go("ef22", D(14, "14:00"), D(14, "14:20"), [off(FOOT, -40, 20)], 175, state="firing", moving="line")
lose("ef22", D(14, "14:44"), 40); at("ef22", D(14, "14:45"), state="line"); at("tk12", D(14, "14:30"), state="line")
go("tk12", D(14, "14:50"), D(14, "15:10"), [(-150, 1450)], 0)
hide("tk12", D(14, "15:11"))
keys("courtney", [K(D(14, "19:45"), off(FOOT, -30, 30), h=180, state="line")])
go("courtney", D(14, "19:48"), D(14, "20:00"), [off(FOOT, -120, -30), off(CREST, -20, 5)], 180, state="firing", moving="charge")
at("courtney", D(14, "20:20"), state="line")
lose("courtney", D(15, "01:30"), 15); lose("courtney", D(15, "04:30"), 10)

# Tuesday 15 May. 1/22 comes up behind the hill after dawn and 1/29 comes in on 3/29's left. At 7:30 the counterattack
# (drawn as the Yamaguchi Battalion) drives the twenty off; 2/22 goes back into reserve; the 29th's two battalions press
# on Half Moon. After dark I/3/22 crosses to the front of the hill, and the Itō Battalion comes up from the south and
# goes to ground behind Sugar Loaf.
go("b122", D(15, "06:40"), D(15, "07:20"), [off(SL, -30, 340)], 175)
appear("b129", D(15, "06:38"), off(P['e29'], 350, 1150), 190, "column")
go("b129", D(15, "06:40"), D(15, "07:20"), [off(P['e29'], 350, -30)], 200)
keys("jyama", [K(D(15, "07:25"), off(SL, 0, -70), h=0, state="charge")])
go("jyama", D(15, "07:26"), D(15, "07:32"), [off(CREST, 0, -10)], 0, state="firing", moving="charge")
go("courtney", D(15, "07:32"), D(15, "07:45"), [off(SL, -30, 300)], 0, moving="retreat")
hide("courtney", D(15, "08:00"))
at("b122", D(15, "07:32"), state="firing"); at("b122", D(15, "07:50"), state="line")
lose("jyama", D(15, "07:55"), 40)
go("jyama", D(15, "08:00"), D(15, "08:10"), [off(SL, 0, -70)], 180, state="line", moving="retreat")
hide("jyama", D(15, "08:11"))
go("ef22", D(15, "08:15"), D(15, "08:45"), [off(LINE, -150, 450)], 180)  # 2/22 back to reserve once 1/22 is in front of the hill
go("g22", D(15, "08:15"), D(15, "08:45"), [off(LINE, -50, 500)], 180)
go("b329", D(15, "08:30"), D(15, "09:15"), [off(HM, 80, 440)], 200, state="firing", moving="line")
go("b129", D(15, "08:30"), D(15, "09:15"), [off(HM, 400, 390)], 220, state="firing", moving="line")
at("b329", D(15, "09:30"), state="line"); at("b129", D(15, "09:30"), state="line")
lose("b122", D(15, "11:00"), 80); lose("b329", D(15, "17:00"), 80); lose("b129", D(15, "17:00"), 60)
go("i322", D(15, "22:30"), D(15, "23:00"), [off(SL, -200, 280)], 175)
appear("jito", D(15, "22:50"), (-300, -1450), 10, "column")
go("jito", D(15, "22:52"), D(15, "23:15"), [off(P['asato'], -200, -150), off(HS, 30, 60)], 20)
hide("jito", D(15, "23:16"))

# Wednesday 16 May. I Company and its tanks go out at 15:00 and reach the hill; the tanks going round the flanks are
# driven off; after close fighting on the crest I Company comes back to where it spent the night. 3/29 cannot take Half
# Moon; 1/29 feints. After dark Sugar Loaf passes to the 29th: 2/29 comes up east of the hill and 1/22 sidesteps west.
for id, edge, start in (("tkw", (-300, 1450), off(SL, -120, 360)), ("tke", (200, 1450), off(SL, 60, 360))):
    appear(id, D(16, "14:40"), edge, 180)
    go(id, D(16, "14:41"), D(16, "14:58"), [start], 175)
go("i322", D(16, "15:00"), D(16, "15:15"), [FOOT], 175, moving="line")
go("i322", D(16, "15:15"), D(16, "15:22"), [off(CREST, 0, 15)], 175, state="firing", moving="charge")
at("i322", D(16, "15:50"), state="line")
go("tkw", D(16, "15:00"), D(16, "15:30"), [off(WFLANK, 0, 120), WFLANK], 110, state="firing")
go("tke", D(16, "15:00"), D(16, "15:30"), [off(EFLANK, 0, 120), EFLANK], 250, state="firing")
for id, edge in (("tkw", (-300, 1450)), ("tke", (200, 1450))):
    go(id, D(16, "15:35"), D(16, "16:00"), [off(edge, 0, -800), edge], 0, moving="retreat")
    hide(id, D(16, "16:01"))
lose("i322", D(16, "17:00"), 60)
go("i322", D(16, "17:15"), D(16, "17:40"), [off(SL, -200, 280)], 175, moving="retreat")
go("b329", D(16, "14:00"), D(16, "14:40"), [off(HM, 30, 230)], 200, state="firing", moving="line")
lose("b329", D(16, "15:35"), 80)
go("b329", D(16, "15:40"), D(16, "16:00"), [off(HM, 80, 440)], 200, moving="retreat")
at("b129", D(16, "14:00"), state="firing"); at("b129", D(16, "14:30"), state="line")
go("b122", D(16, "21:30"), D(16, "22:00"), [off(SL, -330, 300)], 170)
for id, p in (("e229", off(SL, 300, 200)), ("d229", off(SL, 350, 320)), ("f229", off(SL, 400, 450))):
    appear(id, D(16, "21:30"), (p[0], 1450), 190, "column")
    go(id, D(16, "21:32"), D(16, "22:02"), [p], 200)

# Thursday 17 May. At first light the 1st Battalion 15th IMR comes out and takes the top. At 8:55 the 29th attacks
# three abreast; E Company works round to the east end of the hill. At noon the Yamaguchi Battalion counterattacks and
# is cut down. From 17:00 to 18:40 E Company goes up three times and loses 160 men; then it comes back.
keys("j151", [K(D(17, "05:40"), off(SL, 0, -80), h=0, state="charge")])
go("j151", D(17, "05:41"), D(17, "05:50"), [off(CREST, 0, 10)], 0, state="firing", moving="charge")
at("j151", D(17, "06:10"), state="line")
lose("j151", D(17, "08:50"), 60)
go("j151", D(17, "09:00"), D(17, "09:10"), [off(SL, 0, -80)], 180, state="line", moving="retreat")
hide("j151", D(17, "09:11"))
go("e229", D(17, "08:55"), D(17, "09:25"), [off(SL, 170, 100)], 230, state="firing", moving="line")
go("b329", D(17, "08:55"), D(17, "09:40"), [off(HM, 20, 200)], 200, state="firing", moving="line")
go("b129", D(17, "08:55"), D(17, "09:50"), [off(HM, 260, 220)], 230, state="firing", moving="line")
at("e229", D(17, "09:45"), state="line"); at("b329", D(17, "10:00"), state="line"); at("b129", D(17, "10:10"), state="line")
lose("b329", D(17, "15:00"), 60); lose("b129", D(17, "15:00"), 60)
keys("jyama", [K(D(17, "11:58"), off(SL, 95, -60), h=40, state="charge")])
go("jyama", D(17, "11:59"), D(17, "12:08"), [off(SL, 140, 40)], 45, state="firing", moving="charge")
at("e229", D(17, "12:08"), state="firing")
for t, n in (("12:12", 100), ("12:18", 100), ("12:24", 100), ("12:28", 80)): lose("jyama", D(17, t), n)  # cut down over a quarter hour
go("jyama", D(17, "12:32"), D(17, "12:45"), [off(SL, 95, -60)], 220, state="line", moving="retreat")
hide("jyama", D(17, "12:46"))
at("e229", D(17, "12:35"), state="line")
for (up, down), n in zip((("17:00", "17:15"), ("17:40", "17:55"), ("18:20", "18:35")), (60, 50, 50)):
    go("e229", D(17, up), plus(D(17, up), 8), [off(CREST, 15, 0)], 240, state="firing", moving="charge")
    lose("e229", plus(D(17, down), -1), n)
    go("e229", D(17, down), plus(D(17, down), 6), [off(SL, 170, 100)], 240, state="line", moving="retreat")
go("e229", D(17, "19:00"), D(17, "19:20"), [off(SL, 300, 200)], 200, moving="retreat")

# Friday 18 May. A tank company goes round both flanks to fire into the reverse slopes and loses six tanks. D Company
# goes up the east end and is on top at 9:46; it holds under the Horseshoe's mortars and is dug in about one.
for id, edge, start, flank, h in (("tkw", (-300, 1450), off(SL, -150, 330), off(WFLANK, -20, -40), 90),
                                  ("tke", (200, 1450), off(SL, 120, 300), off(EFLANK, 10, -50), 270)):
    appear(id, D(18, "07:40"), edge, 180)
    go(id, D(18, "07:41"), D(18, "08:00"), [start], 175)
    go(id, D(18, "08:10"), D(18, "08:50"), [off(flank, 0, 150), flank], h, state="firing")
    for t in ("09:00", "09:15", "09:30"): lose(id, D(18, t), 1)
    at(id, D(18, "09:40"), state="line")
go("d229", D(18, "08:30"), D(18, "09:10"), [off(SL, 170, 100)], 230, moving="line")
go("d229", D(18, "09:25"), D(18, "09:40"), [off(SL, 80, -10)], 250, moving="line")
go("d229", D(18, "09:40"), D(18, "09:46"), [off(CREST, 0, -10)], 270, state="firing", moving="charge")
at("d229", D(18, "10:10"), state="line")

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
assert BASE["g22"][6] == 215 and strength_at("g22", D(12, "19:30")) == 75, "G Company: 215 to 75 on 12 May"
assert carried("e229", "strength") == 40, "E Company 29th lost 160 on 17 May"
assert BASE["tkw"][6] + BASE["tke"][6] - carried("tkw", "strength") - carried("tke", "strength") == 6, "six tanks on 18 May"
assert strength_at("courtney", D(14, "20:00")) == 45 and strength_at("courtney", D(15, "05:43")) == 20, "45 up; one officer and nineteen men at dawn"
assert any(k["t"] == D(18, "09:46") and (k["x"], k["y"]) == (round(CREST[0]), round(CREST[1] - 10)) for k in KEYS["d229"]), "D Company on top at 9:46"

# ---- chapters: (time, title, text, camera centre, metres across, playback speed, when) ----
# `when` holds the clock time the sources record, GMT+9. Every figure is the research note's.
CHAPTERS = [
    (D(12, "07:00"), "The western anchor", "Saturday 12 May 1945. The 6th Marine Division has crossed the Asa River and faces the western end of the Shuri Line: Sugar Loaf, which the Japanese call Hill 52, with Half Moon to the south-east and the Horseshoe to the south-west. The three hills support one another. Col. Seiko Mita's 15th Independent Mixed Regiment holds them from caves and tunnels. Its men stay underground and off the map; the marks on the hills are cave mouths, and the fans before them show where they fire.", off(SL, 0, 200), 2400, 60, None),
    (D(12, "08:07"), "George Company", "G Company of the 2nd Battalion, 22nd Marines, 215 men under Capt. Owen Stebbins, waits for its tanks. At 8:07 they arrive and the company moves forward, south-east with eleven tanks toward the Asato River. Two of its platoons are stopped by fire from the Shuri heights and the caves.", off(SL, -20, 420), 1300, 60, "8:07 AM"),
    (D(12, "15:00"), "Sugar Loaf", "In the afternoon G Company goes for Sugar Loaf. As the Marines reach it a number of Japanese leave their positions. Stebbins is shot in both legs. Fire from the caves and the hills behind drives the company off the top, and it goes back up three more times.", off(SL, 0, 0), 800, 60, None),
    (D(12, "19:00"), "Seventy-five", "At nightfall G Company comes back off the hill. It began the day with 215 men and ends it with 75. The sun sets at 7:07, and the moon is new.", off(SL, -20, 250), 1300, 60, None),
    (D(13, "08:00"), "The 29th Marines", "Sunday 13 May. In the morning the 3rd Battalion, 29th Marines, comes into the battle east of the 22nd. The 2nd Battalion, 22nd Marines, is dug in several hundred yards from the foot of Sugar Loaf. On the Japanese side the navy's Yamaguchi Battalion is put under Mita's regiment in front of Hill 52. Like the rest of the garrison, it is underground.", off(SL, 300, 450), 2000, 60, None),
    (D(13, "14:00"), "The summit again", "Elements of the 22nd Marines reach the summit again, and are driven off by artillery fire from the Shuri heights and Japanese counterattacks. The sources read do not say which; the replay draws E and F Companies going up, and the Yamaguchi Battalion coming out of its caves against them.", off(SL, 0, 20), 800, 60, None),
    (D(14, "14:00"), "Fox Company", "Monday 14 May. The 2nd Battalion, 22nd Marines, Lt. Col. Horatio Woodhouse, is to take the high ground west and north of Sugar Loaf and attack the hill from there. F Company goes forward behind tanks and a smoke screen. The battalion takes the forward slopes, but intense fire meets every move over them.", off(SL, 0, 150), 1000, 60, None),
    (D(14, "20:00"), "Courtney's forty-five", "After dark Maj. Henry Courtney, the battalion's executive officer, gathers 45 volunteers from G and F Companies and leads them up Sugar Loaf. They are on the summit after eight. The moon set early. Courtney is killed on the hill by a mortar burst; he is awarded the Medal of Honor.", off(SL, -20, -50), 700, 30, "after 8 PM"),
    (D(15, "06:00"), "Twenty at dawn", "Tuesday 15 May. At dawn one officer and nineteen exhausted men hold the position on Sugar Loaf.", off(SL, 0, 30), 800, 60, None),
    (D(15, "07:30"), "Driven off", "At 7:30 a Japanese counterattack drives the last of Courtney's men off the top, half an hour before a Marine attack was due. The sources read do not name the unit; the replay draws the Yamaguchi Battalion, which held this front. A Japanese chronology keeps a small party on the summit until 11:36. The 1st Battalion, 22nd Marines, loses its commander, Maj. Thomas Myers, killed this day. The division's report calls the 15th the most bitter fighting in the 22nd Marines' history. East of the hill the 29th Marines' 1st and 3rd Battalions attack Half Moon all day and meet the same resistance.", off(SL, 200, 50), 1600, 60, "7:30 AM"),
    (D(15, "23:00"), "Reinforcements in the dark", "Overnight the Japanese 32nd Army sends Mita's regiment a picked battalion, the Itō Battalion. Its route and strength are not recorded; the replay brings it up the Asato valley to go to ground behind Sugar Loaf.", off(SL, -100, -500), 1800, 60, None),
    (D(16, "15:00"), "Item Company", "Wednesday 16 May. At 3:00 I Company of the 3rd Battalion, 22nd Marines, moves out with its tanks and reaches the hill without serious opposition. Tanks trying to go round the east and west flanks are taken under severe fire, and those not disabled are driven off. After close fighting on the crest the Marines fall back to where they spent the night.", off(SL, 0, 50), 1000, 60, "3:00 PM"),
    (D(16, "19:00"), "The bitterest day", "East of the hill the 3rd Battalion, 29th Marines, cannot take Half Moon under fire from the village, Half Moon and Sugar Loaf itself, while the 1st feints. Lt. Col. Moreau of the 1st Battalion, 29th, and Lt. Col. Donohoo of the 3rd, 22nd, are wounded. Col. Schneider puts the 22nd Marines' combat efficiency at 40 percent. The division's veterans called the 16th their bitterest day of the campaign; one put the day's losses at about 600. Overnight the boundary moves west and Sugar Loaf passes to the 29th Marines.", off(SL, 250, 100), 1800, 60, None),
    (D(17, "05:45"), "First light on Hill 52", "Thursday 17 May. At first light the 1st Battalion of Mita's regiment, its commander at its head, comes out and secures Hill 52. By the American record too, the Japanese hold the summit this morning.", off(SL, 0, 50), 900, 30, None),
    (D(17, "08:55"), "Three battalions abreast", "At 8:55 the 29th Marines attack with three battalions abreast: the 1st and 3rd against Half Moon, the 2nd against Sugar Loaf from the east.", off(SL, 250, -100), 1800, 60, "8:55 AM"),
    (D(17, "11:55"), "The naval battalion", "At noon the navy's Yamaguchi Battalion counterattacks. Its commander and nearly all of its men are killed. Its strength is not recorded.", off(SL, 100, -20), 800, 30, None),
    (D(17, "17:00"), "Easy Company", "E Company of the 2nd Battalion, 29th Marines, reaches the summit after five and goes up three times by 6:40; the Army's history counts three climbs to the hilltop, the Marines' history four assaults. Each time it is thrown back. It loses 160 men and gives up the crest.", off(SL, 60, -30), 800, 30, "after 5 PM"),
    (D(18, "08:00"), "Tanks on both flanks", "Friday 18 May. Through mines and accurate antitank fire, which cost six tanks, a company of medium tanks reaches positions on each flank of Sugar Loaf, from which it can fire into the reverse slopes.", off(SL, 0, 20), 1000, 60, None),
    (D(18, "09:46"), "Dog Company", "D Company of the 2nd Battalion, 29th Marines, goes up the hill and reaches the top at 9:46, and holds it. Mortar fire from the Horseshoe falls on Sugar Loaf, and the company is dug in by about one. In the ten days up to and including the capture of Sugar Loaf the 6th Marine Division lost 2,662 men killed or wounded and 1,289 to combat fatigue. The 4th Marines relieve the 29th the next day.", off(SL, 20, -60), 1000, 30, "9:46 AM"),
]
events = [dict(t=t, title=a, text=b, at=list(at_), view=v, speed=s, **({"when": w} if w else {})) for t, a, b, at_, v, s, w in CHAPTERS]
for e in events:  # without `when` the card speaks the nearest hour (chapterWhen in the page), so it must be near the frame's clock
    s = sec(e["t"]) % 86400 + 7 * 3600; hh = [n % 12 or 12 for n in (int(s // 3600) % 24, int(s // 3600 + 1) % 24)]; num = re.search(r"\d+", e.get("when", ""))
    assert not num or int(num[0]) in hh, (e["t"], e["when"], "the card's hour is not the frame's")
    assert "when" in e or abs(s - math.floor(s / 3600 + 0.5) * 3600) <= 15 * 60, (e["t"], e["title"], "give it a when")
    assert e["speed"] in (1, 2, 5, 10, 20, 30, 60, 120, 300, 600, 1800, 3600, 7200), (e["title"], e["speed"], "not a speed the menu offers (sim.js SPEEDS)")
    assert on_land(e["at"]) and max(map(abs, e["at"])) + e["view"] / 2 <= HALF_EXTENT + 300, (e["title"], "a frame off the map")
assert [sec(e["t"]) for e in events] == sorted(sec(e["t"]) for e in events)

OUTCOME = {"result": "American victory: D Company, 29th Marines, took Sugar Loaf on the morning of 18 May and held it", "losses": [
    ["american", "The 6th Marine Division, the ten days up to and including the capture of Sugar Loaf: 2,662 killed or wounded and 1,289 cases of combat fatigue (Okinawa: The Last Battle). G Company, 22nd Marines, 140 of its 215 on 12 May; E Company, 29th Marines, 160 on 17 May; six tanks on 18 May. Three battalion commanders and eleven company commanders of the 22nd and 29th Marines were killed or wounded."],
    ["japanese", "No unit totals were found. The 6th Marine Division counted over 585 Japanese dead in its zone and estimated 446 more killed by its fire or sealed in caves and tombs; the excerpt read does not give the dates. The navy's Yamaguchi Battalion lost its commander and nearly all its men on 17 May."]],
    "note": "Clock times are Tenth Army local time, GMT+9. The Japanese garrison is drawn only when the record brings it out of its caves; the rest of the time its cave mouths stand for it."}
SOURCES = [
    "Roy E. Appleman, James M. Burns, Russell A. Gugeler and John Stevens, <a href='https://www.history.army.mil/books/wwii/okinawa/chapter13.htm' target='_blank'><i>Okinawa: The Last Battle</i></a> (US Army in World War II, 1948), chapter XIII: G Company and the eleven tanks, the three hills, the plan for 14 May, the dawn of 15 May, the bitterest day, E Company's climbs, the tanks and D Company on 18 May, the 2,662 and 1,289.",
    "Charles S. Nichols Jr. and Henry I. Shaw Jr., <a href='https://www.ibiblio.org/hyperwar/USMC/USMC-M-Okinawa/USMC-M-Okinawa-9.html' target='_blank'><i>Okinawa: Victory in the Pacific</i></a> (USMC, 1955), chapter IX; Benis M. Frank and Henry I. Shaw Jr., <a href='https://www.ibiblio.org/hyperwar/USMC/V/USMC-V-II-8.html' target='_blank'><i>Victory and Occupation</i></a> (USMC, 1968), part II chapter 8: Mita's regiment, the triangle of hills, I Company at 1500, the 40 percent, 0855 on 17 May, the Japanese dead.",
    "Joseph H. Alexander, <a href='https://www.nps.gov/parkhistory/online_books/npswapa/extContent/usmc/pcn-190-003135-00/sec5a.htm' target='_blank'><i>The Final Campaign: Marines in the Victory on Okinawa</i></a> (USMC, 1996): Courtney's 45 volunteers, 7:30 on 15 May, the bitterest day, E Company's 160. The 6th Marine Division's Special Action Report, Phase III, as quoted there.",
    "<i>Senshi Sōsho</i> vol. 11, as summarised in Japanese by <a href='https://okinawa-senshi.boy.jp/sugarloaf-n.htm' target='_blank'>okinawa-senshi.boy.jp</a> and in <a href='https://sdstudies.com/history/sugar-loaf-hill-okinawa-1945' target='_blank'>sdstudies.com</a>'s chronology of the summit; Japanese Wikipedia, 'シュガーローフの戦い' and '独立混成第15連隊': the Yamaguchi and Itō Battalions, the 1st Battalion's counterattack at first light on 17 May, the times of 14, 15, 17 and 18 May.",
    "Secondary, for what the official histories' excerpts did not give: the National WWII Museum, 'A little hill called Sugar Loaf' (G Company's 215 and 75, 9:46); Warfare History Network, 'Sugar Loaf Hill survival', after James H. Hallas, <i>Killing Ground on Okinawa</i> (8:07, F Company's smoke, 13 May); the Sixth Marine Division association's pages (Half Moon a quarter mile south-east); Henry A. Courtney Jr.'s Medal of Honor citation; Wikipedia, 'Okinawa ground order of battle' (read 28 November 2026).",
    "How they were read: this replay was built where the official histories' hosts could not be opened, so every source above was read through a search tool's excerpts of it, not in full. The research note on issue #102 tags each fact with the excerpt it came from.",
    "Places: Sugar Loaf's summit from TracesOfWar and Stars and Stripes Okinawa; Half Moon and the Horseshoe from distances and bearings in the histories and the Japanese site guides, to about 150 m. Sunrise 5:45 and sunset 7:07 PM on 12 May from the NOAA formulae; new moon on 12 May.",
    "Terrain: " + T["source"] + ". A surface model of today's Naha New Town: the buildings are stripped with a 30 m opening filter. Half Moon is now housing and the Horseshoe has been levelled; neither is rebuilt.",
    "Placed by inference, not from the sources: every route and every place a unit stood between the recorded moments; every cave mouth and the way it fires; which unit made the counterattacks of 13 and 15 May; where the Itō Battalion went; the Japanese strengths (the 1st Battalion 15th IMR at 600, the Yamaguchi and Itō Battalions at 500, the men who fled Sugar Loaf on 12 May at 40); every company at 200 and battalion at 800 except G Company's 215; the losses drawn on 13, 15, 16 and 17 May beyond the recorded ones; the tanks with F Company on 14 May drawn as the same eleven; the medium tank company split into a platoon of seven and one of eight, three lost from each. Courtney's 45 are drawn apart from G and F Companies.",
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
