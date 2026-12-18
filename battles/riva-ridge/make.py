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
    start=START, end=END, sunrise="07:10", sunset="17:51", speed=600, lapse=14400, menPerDot=10,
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
