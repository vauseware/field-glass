# Run from the repo root with python3 battles/riva-ridge/make.py.
# #358. The clock is local CET. Hampton's reports fix the climbs and Fifth Army the second assault.
import datetime as dt
import json
import math

HERE = "battles/riva-ridge/"
LAT, LON = 44.19, 10.88
HALF = 7000
T = json.load(open(HERE + "terrain.json"))
assert T["origin"] == dict(lat=LAT, lon=LON) and round(T["cols"] * T["spacing"]) == 2 * HALF
assert min(T["z"]) > 0  # The Dardagna is a creek line. No sea or zero-height cells on this sheet.


def M(lat, lon):
    return round((lon - LON) * 111320 * math.cos(math.radians(LAT))), round((lat - LAT) * 111320)


def off(p, x, y):
    return p[0] + x, p[1] + y


def land(p):
    return max(map(abs, p)) < HALF and z(*p) > 0


def z(x, y):
    return T["z"][int((HALF - y) / T["spacing"]) * T["cols"] + int((HALF + x) / T["spacing"])]


def D(t):
    return "1945-02-" + t


START, END = D("18 19:30"), D("23 12:00")
# Anchors in the research table. The less certain matches have a radius of 200 to 600 m.
campiano = M(44.19977, 10.84854)
buso = M(44.19630, 10.83466)
serra = M(44.18242, 10.82396)
mancinello = M(44.16432, 10.81677)
piagge = M(44.155, 10.811)
bridge = M(44.186731, 10.842844)
pianacci = M(44.1875, 10.842)
miglianti = M(44.178, 10.839)
poggio = M(44.16783, 10.83141)
madonna = M(44.14792, 10.82289)
ridge_x = M(44.190, 10.821)
rocca = M(44.20069, 10.86321)
polla = M(44.20422, 10.88070)
corona = M(44.20532, 10.89048)
querciola = M(44.19332, 10.88650)
belvedere = M(44.2057, 10.8987)
gorgolesco = M(44.210, 10.909)
torraccia = M(44.23002, 10.94254)
castello = M(44.216, 10.945)

# Follow the DEM's low ground between Madonna dell’Acero and the bend below Rocca Corneta.
river = []
for y in range(-5000, 1300, 100):
    x = min(range(-5250, -1650, 25), key=lambda x: z(x, y))
    river.append((x, y))

# The five reconstructed paths bend round the spurs. The gun shares B's trail.
trails = {
    "loose": [bridge, (-3070,-165), (-2970,35), (-3040,245), (-2830,345), (-2890,540),
              (-2690,620), (-2770,800), (-2580,895), campiano],
    "b": [pianacci, (-3220,-195), (-3170,-10), (-3350,55), (-3310,220), (-3520,270),
          (-3460,455), (-3640,535), off(buso, 75, -60), buso],
    "c": [miglianti, (-3470,-1380), (-3620,-1200), (-3760,-1270), (-3880,-1060),
          (-4080,-1140), (-4130,-955), (-4330,-1000), serra],
    "a": [poggio, (-4040,-2590), (-4240,-2550), (-4320,-2720), (-4480,-2630),
          (-4670,-2770), (-4830,-2660), (-4960,-2750), mancinello],
    "f": [madonna, (-4730,-4570), (-4940,-4630), (-5020,-4460), (-5200,-4410),
          (-5170,-4240), (-5330,-4180), (-5310,-4030), piagge],
}
features = [
    dict(type="creek", pts=river, name="Dardagna", at=(-3520,-1870)),
    dict(type="road", pts=[querciola, (1120,285), (1590,455), (2170,300), (2780,355), (3590,510)]),
    dict(type="road", pts=[querciola, (340,810), (570,940), (645,1320), corona]),
    dict(type="road", pts=[querciola, (170,620), (-95,1160), polla]),
    dict(type="works", pts=[off(buso,-180,80), off(buso,-20,65), off(buso,120,125)]),
    dict(type="works", pts=[off(campiano,-145,90), off(campiano,10,65), off(campiano,175,-15)]),
    dict(type="works", pts=[off(corona,-240,-40), off(corona,-80,-105), off(corona,125,-65)]),
]
features.extend(dict(type="road", pts=path) for path in trails.values())
# Small blocks for the bunkers among the houses. Their individual sites are unknown.
for x, y in [rocca, (-1070,1330), (-710,1310), (-170,1450), polla, (480,1580), corona]:
    features.append(dict(type="redoubt", poly=[(x-40,y), (x-25,y+42), (x+45,y+35), (x+38,y-9)]))


def label(name, p, x=0, y=0, **kw):
    features.append(dict(name=name, at=off(p, x, y), **kw))


label("Mount Belvedere", belvedere, 30, 175)
label("Campiano", campiano, 0, 195)
label("Cappel Buso", buso, -60, 185)
label("Rocca Corneta", rocca, 0, -135)
label("Corona", corona, 0, 150)
label("La Polla", polla, 0, 135)
label("Gorgolesco (about here)", gorgolesco, 0, 170)
label("Torraccia (about here)", torraccia, 0, 130)
label("Serrasiccia (about here)", serra, -90, -180)
label("Mancinello (about here)", mancinello, -20, -170)
label("Le Piagge (about here)", piagge, 0, -190)
label("Wood on Ridge X (about here)", ridge_x, -90, 175)
label("Ca di Julio (about here)", bridge, 235, -175)
label("Pianacci (about here)", pianacci, -320, -50)
label("Miglianti (about here)", miglianti, 190, 120)
label("Poggiolforato", poggio, 30, 130)
label("Madonna dell’Acero", madonna, 60, -150)
label("Querciola", querciola, 0, -145)
label("Mount Castello (about here)", castello, 0, -100)
label("Hill 1027 (about here)", off(torraccia,-1120,-1045), 0, -145)
label("Mines (about here)", corona, 0, -380)
for p in (buso, campiano):
    label("Observation post (about here)", p, 0, -235, until=D("19 05:45"))
for p in (pianacci, buso):
    label("Tram (about here)", p, 45, -250, **{"from": D("21 12:00")})
for feature in features:
    if "at" in feature:
        assert land(feature["at"]), feature

# One sign per sector or detachment. The five trail strengths divide the roughly 700 on Riva.
units = []
KEYS = {}


def unit(id, side, short, name, strength, p, commander="", guns=0, hidden=False):
    start = dict(t=START, x=p[0], y=p[1], h=0 if side == "us" else 180, state="hidden" if hidden else "line")
    KEYS[id] = [start]
    units.append(dict(id=id, side=side, name=name + ". Strength estimated.", short=short, commander=commander,
                      type="artillery" if guns else "infantry", strength=strength, keys=KEYS[id],
                      **(dict(guns=guns) if guns else {})))


unit("loose", "us", "Loose", "Second Platoon, Company A, 86th Mountain Infantry", 50, bridge, "Lt. Loose")
unit("b", "us", "Company B", "Company B, 86th, with weapons from D", 180, pianacci)
unit("c", "us", "Company C", "Company C, 86th, with weapons from D", 180, miglianti)
unit("a", "us", "Company A", "Company A, 86th, less Loose’s platoon", 130, poggio)
unit("f", "us", "Company F", "Company F, II/86, attached to Hampton’s I/86", 160, madonna)
unit("party", "us", "B party", "Campiano detachment from Company B, I/86", 40, buso, hidden=True)
unit("gun", "us", "Pack gun", "One 75 mm pack howitzer, antitank platoon, I/86", 10, off(pianacci,820,-745), guns=1, hidden=True)
unit("relief", "us", "10th AT", "10th Mountain Antitank Battalion, dismounted, with reconnaissance support", 400, pianacci, hidden=True)
road = [querciola, (1120,285), (1590,455), (2170,300), (2780,355), (3590,510)]
staging = {"1_87": (120,320), "2_87": road[0], "3_87": (295,10), "1_85": road[3],
           "2_85": road[1], "3_85": road[2], "3_86": road[4]}
for id, p in staging.items():
    n, reg = id.split("_")
    unit(id, "us", n + "/" + reg, f"{n}{['st','nd','rd'][int(n)-1]} Battalion, {reg}th Mountain Infantry",
         650, off(p, 540, -760), hidden=True)
unit("west", "de", "7/1044 W", "Western outposts, 7th Company, 1044th Grenadiers", 25, off(buso,-235,-145))
unit("east", "de", "7/1044 E", "Campiano outpost, 7th Company, 1044th Grenadiers", 20, off(campiano,170,-110))
unit("probe", "de", "Relief W", "Western relief company on Riva. Identification disputed", 80, off(ridge_x,-390,205))
unit("attack", "de", "Relief E", "Eastern relief company on Riva. Identification disputed", 80, off(campiano,-240,960))
unit("corona", "de", "I/1044", "Two companies of I/1044, 232nd Division", 160, corona)
unit("bel", "de", "1045 W", "1045th Grenadiers, Belvedere sector", 450, belvedere)
unit("gor", "de", "1045 E", "1045th Grenadiers, Gorgolesco to Torraccia", 450, gorgolesco)
unit("light", "de", "741st", "741st Light Regiment, 114th Light Division, elements in contact", 450, off(torraccia,-1220,625))
unit("reserve", "de", "I/1043", "Elements of I/1043, 232nd Division reserve", 200, off(torraccia,-380,620))
assert len(units) == len(KEYS) == 24
assert sum(u["strength"] for u in units if u["id"] in trails) == 700

# Movement. A clock token such as "19 01:17" means 19 February, 01:17 CET.
epoch = dt.datetime(1945, 2, 18)


def sec(t):
    return (dt.datetime.fromisoformat(t) - epoch).total_seconds()


def fmt(s):
    return (epoch + dt.timedelta(seconds=round(s))).isoformat(" ", "seconds" if round(s) % 60 else "minutes")


def K(t, p, **kw):
    return dict(t=t, x=p[0], y=p[1], **kw)


def heading(a, b):
    return round(math.degrees(math.atan2(b[0] - a[0], b[1] - a[1])) % 360)


def walk(t0, pts, state, kmh):  # keys along a path at one pace between reports
    pts = [p for i, p in enumerate(pts) if i == 0 or math.dist(p, pts[i - 1]) > 5]
    t, out = sec(t0), []
    for i, p in enumerate(pts):
        if i: t += math.dist(pts[i - 1], p) / (kmh / 3.6)
        out.append(K(fmt(t), p, h=heading(p, pts[i + 1]) if i + 1 < len(pts) else heading(pts[i - 1], p), **(dict(state=state) if i == 0 else {})))
    return out


def last(id):
    k = KEYS[id][-1]
    return k["x"], k["y"]


def append(id, leg):
    a, b = KEYS[id][-1], leg[0]
    assert sec(b["t"]) >= sec(a["t"]), (id, a, b)
    assert last(id) == (b["x"], b["y"]), (id, a, b)
    if a["t"] == b["t"]:
        a.update(b)
        leg = leg[1:]
    KEYS[id].extend(leg)


def at(id, t, state="line", **kw):
    append(id, [K(D(t), last(id), state=state, **kw)])


def go(id, start, end, path, h, moving="column", state="line"):
    pts = [last(id)] + path
    seconds = sec(D(end)) - sec(D(start))
    kmh = sum(map(math.dist, pts, pts[1:])) * 3.6 / seconds
    leg = walk(D(start), pts, moving, kmh)
    leg[-1].update(h=h, state=state)
    assert leg[-1]["t"] == D(end)
    append(id, leg)


def fire(id, start, end):
    at(id, start, "firing")
    at(id, end)


# Hampton records reports from the crest. The switchbacks and the times between reports are inferred.
for id, end, h in [("loose","19 05:45",350), ("c","19 03:05",345), ("a","19 02:58",295), ("f","19 04:07",305)]:
    go(id, "18 19:30", end, trails[id][1:], h)
go("b", "18 19:30", "19 01:17", trails["b"][1:-1], 300, state="skirmish")
go("b", "19 01:25", "19 02:50", [buso], 335, "skirmish")
fire("west", "19 01:17", "19 01:38")
go("west", "19 01:38", "19 03:05", [(-4250,345), off(ridge_x,-180,40)], 125, "retreat")
go("east", "19 05:05", "19 05:45", [off(campiano,300,135)], 240, "retreat")
at("east", "19 07:12", "hidden")
for id, p in staging.items():
    go(id, "18 22:00", "19 00:30", [off(p,230,-410)], 320)
    go(id, "19 02:45", "19 05:00", [p], 0, state="hidden")
    at(id, "19 17:50")

# The first fire mission is observed by A. The supporting field guns have no sign here.
go("gun", "19 10:00", "19 10:55", [(-2620,-530), bridge, pianacci], 320)
go("gun", "19 11:30", "19 14:00", trails["b"][1:5], 310)
go("gun", "19 14:30", "19 16:50", trails["b"][5:-1] + [off(buso,185,-75)], 75)
# Follow the engaged part of the relief company through the three contacts.
for approach, contact, back, end in [
    ("19 12:35","19 13:00","19 13:10","19 13:30"),
    ("19 13:35","19 13:55","19 14:03","19 14:25"),
    ("19 15:05","19 15:30","19 15:40","19 16:05"),
]:
    go("probe", approach, contact, [ridge_x, off(serra,-165,245)], 145, state="firing")
    fire("c", contact, back)
    go("probe", back, end, [off(ridge_x,95,45)], 155, "retreat")

go("attack", "19 18:20", "19 19:25", [off(campiano,-105,310), off(campiano,-380,35)], 90, "skirmish", "firing")
fire("loose", "19 18:20", "19 19:55")
go("attack", "19 19:55", "19 20:40", [off(campiano,-520,495)], 130, "retreat")

# Fifth Army. The 87th on the left, the 85th in the centre and III/86 on the right.
go("1_87", "19 23:00", "20 01:30", [(330,810), (655,980)], 25)
go("1_87", "20 01:30", "20 04:30", [(990,1205), (1045,1550), off(belvedere,-195,75)], 350)
go("1_87", "20 04:30", "20 06:30", [(1195,2210), (1285,2700)], 330)
go("2_87", "19 23:00", "20 03:00", [(180,620), (-80,1140), (230,1240), (390,1790)], 110)
fire("2_87", "20 04:00", "20 05:00")
go("2_87", "20 08:15", "20 10:35", [(240,1825), polla], 270)
go("3_87", "19 23:00", "20 02:15", [querciola, (350,860)], 0)
go("3_87", "20 05:15", "20 10:00", [(550,1250), (630,1730), (820,2190)], 330)
go("corona", "20 04:00", "20 04:35", [(600,1775)], 265, "skirmish", "firing")
go("corona", "20 05:00", "20 07:00", [(365,2060), (-185,1740)], 135, "retreat")
go("corona", "20 10:35", "20 12:10", [(-675,1490), rocca], 80, "retreat")
go("3_85", "19 23:00", "20 01:00", [(1480,820), (1620,1190)], 355, state="firing")
fire("bel", "20 01:00", "20 03:35")
go("3_85", "20 01:40", "20 04:00", [(1450,1390), off(belvedere,20,-110)], 0, "skirmish")
go("3_85", "20 04:00", "20 06:15", [belvedere], 0, "skirmish")
go("bel", "20 03:35", "20 06:15", [(1700,2070), (1820,2930)], 185, "retreat")
go("1_85", "19 23:00", "20 06:10", [(2310,790), (2220,1170), (2400,1530), (2205,1900), gorgolesco], 45)
go("gor", "20 04:45", "20 06:10", [(2640,2620), (3250,2850)], 230, "retreat")
go("2_85", "19 23:00", "20 01:45", [(1145,760)], 20)
go("3_86", "19 23:00", "20 07:00", [(2980,695), (3120,985), (3060,1280), (3250,1610)], 20)
go("1_85", "20 07:30", "20 10:45", [(2540,2350), (2820,2585)], 45)
go("gor", "20 11:15", "20 11:35", [(3015,2690)], 230, "skirmish", "firing")
fire("1_85", "20 11:25", "20 12:10")
go("gor", "20 12:10", "20 14:50", [(3580,3120), (4300,3850), torraccia], 215, "retreat")

# Riva. The party detaches at Buso. B's remaining strength falls by exactly the same amount.
split = "20 10:45"
at("b", split, strength=140)
go("party", split, "20 12:00", [(-3260,870), (-2970,810), off(campiano,-170,-65)], 345)
assert KEYS["b"][-1]["strength"] + next(u["strength"] for u in units if u["id"] == "party") == 180
go("f", "20 11:45", "20 14:30", trails["f"][-2::-1], 130, state="hidden")
go("a", "20 12:15", "20 14:50", [(-4980,-2310), (-4780,-1780), (-4550,-1190)], 310)
go("c", "20 13:10", "20 14:15", [(-4500,-505), ridge_x], 340, "skirmish")
go("probe", "20 13:45", "20 14:20", [(-4620,765)], 195, "retreat")
go("west", "20 13:50", "20 14:35", [(-5250,595)], 150, "retreat")
fire("gun", "20 15:00", "20 15:15")

# The relief in the saddle, then the push toward Hill 1027 and Torraccia.
go("2_85", "20 14:30", "20 18:00", [off(belvedere,185,-100), gorgolesco, (2760,2470)], 45)
go("2_85", "20 18:00", "20 21:00", [(2970,2600), (3360,3050), off(torraccia,-1120,-1045)], 45)
go("attack", "21 05:30", "21 06:15", [off(campiano,-55,230)], 200, "skirmish", "firing")
fire("loose", "21 05:35", "21 07:05")
fire("party", "21 05:35", "21 07:05")
go("attack", "21 07:05", "21 07:40", [off(campiano,-390,645)], 140, "retreat")
go("loose", "21 08:00", "21 10:20", trails["loose"][-2::-1], 180, state="hidden")
for id, target, back in [("light",(3790,3670),(3980,4540)), ("reserve",(4080,3560),(4590,4780))]:
    go(id, "21 07:00", "21 09:00", [target], 190, "skirmish", "firing")
    at(id, "21 10:00")
    go(id, "21 15:00", "21 16:30", [back], 185, "retreat")
fire("2_85", "21 07:25", "21 10:00")
go("2_85", "21 15:30", "21 17:50", [(4180,3800), off(torraccia,-275,-225)], 40)
# Scattered attacks and their last withdrawal are reconstructed. No further claims on their number.
fire("attack", "22 16:30", "22 16:50")
fire("party", "22 16:30", "22 16:50")
at("corona", "22 20:00", "surrender")  # time inferred before the partisans enter
for id in ("probe", "attack", "west"):
    at(id, "22 18:00", "hidden")

# Show the relief at Buso. B's detachment rejoins the column there before the descent.
go("relief", "23 06:00", "23 09:00", trails["b"][1:-1] + [off(buso,-175,65)], 330)
go("party", "23 08:00", "23 09:00", [(-2970,810), (-3260,870), buso], 270, state="hidden")
at("b", "23 09:00", strength=180)
go("b", "23 09:00", "23 11:35", trails["b"][-2::-1], 155)
go("gun", "23 09:10", "23 11:55", trails["b"][-2::-1], 155)
go("c", "23 09:00", "23 11:55", [serra] + trails["c"][-2::-1], 125)
go("a", "23 09:00", "23 11:55", [(-4780,-1780), (-4980,-2310)] + trails["a"][::-1], 90)

TOP = {"infantry": 6, "artillery": 6}
for u in units:
    ks = u["keys"]
    for k in ks:
        assert land((k["x"], k["y"])), (u["id"], k)
    for a, b in zip(ks, ks[1:]):
        duration = sec(b["t"]) - sec(a["t"])
        assert duration > 0, (u["id"], a, b)
        distance = math.hypot(b["x"] - a["x"], b["y"] - a["y"])
        if distance:
            assert duration <= 3 * 3600, (u["id"], a, b)
            if u["id"] in trails and b["t"] <= D("19 05:45"):
                assert duration <= 90 * 60, (u["id"], a, b)
            assert 3.6 * distance / duration <= TOP[u["type"]], (u["id"], a, b)

events = []

sources = [
    "Henry J. Hampton, <a href='https://memorialdafeb.com/wp-content/uploads/2011/06/hampton.pdf' target='_blank'>Report on the Mancinello–Campiano Ridge Operation</a>, 12 June 1945.",
    "Fifth Army, <a href='https://www.88thinfantrydivisionarchive.com/5th-army/5th-army-history-9part/5th-army-history-part-8-thesecondwinter-231pgs.pdf#page=110' target='_blank'>Fifth Army History, Part VIII, The Second Winter</a>, pp.79–84.",
    "John Imbrie, <a href='https://10thmtndivdesc.org/wp-content/uploads/2019/07/chronology.pdf#page=16' target='_blank'>Chronology of the 10th Mountain Division in World War II</a>, June 2004, maps 8–9 and January–February entries.",
    "<a href='https://mcoecbamcoepwprd01.blob.core.usgovcloudapi.net/library/DonovanPapers/wwii/STUP2/M-R/NilssonErwinG.%20CPT.pdf#page=4' target='_blank'>Infantry School monograph on I/86</a>, Advanced Officers Course 1946–47.",
    "Justin J. Chabalko, <a href='https://www.armyupress.army.mil/Portals/7/combat-studies-institute/csi-books/forging-the-10th-mountain-division-for-war-1940-1945.pdf#page=80' target='_blank'>Forging the 10th Mountain Division for War, 1940–45</a>, Army University Press, 2020.",
    "Modern peak coordinate entries, read from indexed extracts. Escursione <a href='https://escursione.it/luoghi/pizzo-di-campiano' target='_blank'>Campiano</a>, <a href='https://escursione.it/luoghi/monte-cappelbuso' target='_blank'>Cappelbuso</a>, <a href='https://escursione.it/luoghi/monte-serrasiccia' target='_blank'>Serrasiccia</a> and <a href='https://la-linea-gotica.com/luogo/monte-serrasiccia/' target='_blank'>alternate</a>, Kokai <a href='https://kokai.app/en/paises/europa/italia/monte-mancinello/' target='_blank'>Mancinello</a>.",
    "Modern place entries, coordinate fields from web extracts. American War Memorials Overseas <a href='https://server.uswarmemorials.org/html/site_details.php?SiteID=1571' target='_blank'>Ca di Julio</a>, Mapcarta/OpenStreetMap <a href='https://mapcarta.com/30283142' target='_blank'>Poggiolforato</a>, <a href='https://mapcarta.com/35925132' target='_blank'>Madonna</a>, <a href='https://mapcarta.com/18684066' target='_blank'>Rocca</a>, <a href='https://mapcarta.com/30309148' target='_blank'>Polla</a>, <a href='https://mapcarta.com/N3025050849' target='_blank'>Corona</a>, <a href='https://mapcarta.com/18685028' target='_blank'>Querciola</a>.",
    "Summit entries via web extracts. American War Memorials Overseas <a href='https://www.uswarmemorials.org/html/site_details.php?SiteID=1373' target='_blank'>Belvedere</a>, Kokai <a href='https://kokai.app/en/paises/europa/italia/monte-della-torraccia/' target='_blank'>Torraccia</a>.",
    "Time and Date, <a href='https://www.timeanddate.com/time/zone/italy/rome?year=1945' target='_blank'>Rome 1945 clock changes</a>, checked April start of summer time.",
    "Village coordinates via Mapcarta, © OpenStreetMap contributors (ODbL). Daylight by NOAA formula at map centre for 20 February.",
    T["source"],
    "Reconstruction. Trail bends, works, road, tram sites and movements between reports are approximate. The creek follows the modern terrain. Scrub is schematic. Heights include modern trees and buildings. All times are local. The fog interval covers the common ridge.",
    "Hampton gives the 19:30 departure and the company reports. Fifth Army puts A on the ridge at 00:45 and C there at 05:05. Here the times are for deployment. The relief follows Hampton’s 23 February. Fifth Army places it early on the 22nd. Its account names the 232nd Fusiliers during the German relief, Hampton the 4th Independent Mountain Battalion. The two relief signs stand for sectors.",
    "The 86th under Col. Clarence M. Tomlinson supplied Hampton’s battalion and the right flank. Col. David M. Fowler commanded the 87th and Col. Raymond C. Barlow the 85th. The figures on the cards show estimated sizes, not returns. The five columns share about 700 men. The split from B is estimated at 40. The German outpost signs cover about 45 on the crest, not the whole sector. No casualty sequence is known.",
]
battle = dict(
    id="riva-ridge", name="Riva Ridge and Mount Belvedere", date="1945-02-18", dateText="18–23 February 1945",
    place="Dardagna valley, Italy", origin=dict(lat=LAT, lon=LON), extent=2 * HALF,
    start=START, end=END, sunrise="07:10", sunset="17:51", speed=600, lapse=1800, menPerDot=10,
    water=0, contourInterval=50, trees=dict(density=0.0002), fields=[], view=dict(x=0, y=0, width=2 * HALF),
    sides=dict(us=dict(name="Americans (10th Mountain Division, Maj. Gen. George P. Hays)", color="#215289", light="#679cd0", dark="#15305e"),
               de=dict(name="Germans (232nd Division and elements of the 114th Light Division)", color="#645249", light="#918d85", dark="#242320")),
    sound=dict(kit=dict(us="us", de="de")), features=features, units=units, events=events,
    tints=[{"from": D("19 03:05"), "until": D("19 11:00"), "color": "rgba(224,226,230,0.35)"}],
    outcome=dict(result="The Americans hold Riva Ridge and Mount Belvedere. Torraccia still holds out.",
                 losses=[
                     ["us", "Hampton reports 17 killed, 38 wounded and 3 missing in the counterattacks. Campiano alone cost 6 killed and 9 wounded. Through 25 February Imbrie gives 21 killed, 52 wounded and 3 prisoners on Riva, and 192 killed, 730 wounded and 1 prisoner on Belvedere and Torraccia."],
                     ["de", "The Americans counted 26 German dead at Campiano. No full German return is known."]],
                 note="On 24 February the 3rd Battalion of the 86th took Torraccia’s summit at 07:30. The last strongpoint fell by 15:00. The Germans counterattacked on the 25th."),
    sources=sources,
)
with open(HERE + "battle.json", "w") as f:
    json.dump(battle, f, indent=1)
print(len(units), "units,", len(events), "chapters,", len(features), "features")
