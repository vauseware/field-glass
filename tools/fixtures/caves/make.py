# A test fixture, not a battle: an invented ridge for cave and tunnel defence (docs/adr/0026-cave-and-tunnel-defence.md).
# Two companies cross an open slope under fire from caves on the ridge and tunnels on a knoll to the east. The ridge's
# garrison never shows; engineers seal its caves; the knoll's garrison comes out of its tunnels, attacks and goes back.
# Caves on the reverse slope fire on the crest. Nothing here is from the record. tools/check.mjs validates it and tests
# sim.js on it, and tools/fixtures/stage.sh puts it in a copy of the site for screenshots.
# Run from the repo root: python3 tools/fixtures/caves/make.py
import json, math, os

HERE = os.path.dirname(os.path.abspath(__file__))
EXTENT, COLS = 2400, 80
SPACING, HALF = EXTENT / COLS, EXTENT / 2


def height(x, y):  # a valley floor 20 m up, a ridge running east and west, and a knoll to the south-east
    ridge = 70 * math.exp(-((y - 200) / 170) ** 2) * (1 / (1 + math.exp((abs(x) - 1000) / 120)))
    knoll = 45 * math.exp(-(((x - 700) / 170) ** 2 + ((y + 110) / 170) ** 2))
    return round(20 + max(ridge, knoll) + 0.3 * min(ridge, knoll), 2)


z = [height((c + 0.5) * SPACING - HALF, HALF - (r + 0.5) * SPACING) for r in range(COLS) for c in range(COLS)]
terrain = dict(origin=dict(lat=10.0, lon=150.0), spacing=SPACING, cols=COLS, rows=COLS, source="Invented for the fixture", z=z)

units = []
def unit(id, side, name, type, strength, keys, **more):
    units.append(dict(id=id, side=side, name=name, short=name, commander="", type=type, strength=strength, keys=keys, **more))

unit("a", "blue", "A Coy", "infantry", 180, [dict(t="07:00", x=-220, y=-900, h=0, state="line"), dict(t="07:18", y=-420), dict(t="07:25", y=-330, state="firing"),
     dict(t="08:40", strength=140), dict(t="09:50", strength=125), dict(t="09:52", state="line"), dict(t="10:10", y=160, state="charge"),
     dict(t="10:12", state="firing"), dict(t="10:40", strength=110), dict(t="11:00")])
unit("b", "blue", "B Coy", "infantry", 180, [dict(t="07:00", x=160, y=-900, h=0, state="line"), dict(t="07:18", y=-420), dict(t="07:25", y=-330, state="firing"),
     dict(t="09:00", strength=120), dict(t="09:52", state="line"), dict(t="10:10", y=150, state="charge"), dict(t="10:12", state="firing"),
     dict(t="10:20", h=90), dict(t="10:45", strength=95), dict(t="11:00")])
unit("e", "blue", "Engineers", "infantry", 40, [dict(t="07:00", x=-40, y=-700, h=0, state="hidden"), dict(t="09:05", state="column"),
     dict(t="09:38", y=-20), dict(t="09:40", state="firing"), dict(t="09:50", state="line", strength=31), dict(t="11:00")])
# The ridge's garrison: the record names it but never shows it, so it is hidden from first to last.
unit("rg", "red", "Ridge garrison", "infantry", 300, [dict(t="07:00", x=-40, y=120, h=180, state="hidden"), dict(t="11:00")])
# The knoll's garrison comes out of its tunnels at 10:15, attacks B Coy's flank, and goes back underground.
unit("kg", "red", "Knoll garrison", "infantry", 120, [dict(t="07:00", x=640, y=-120, h=250, state="hidden"), dict(t="10:15", x=600, y=-200, state="charge"),
     dict(t="10:28", x=330, y=110, state="firing"), dict(t="10:40", strength=80), dict(t="10:42", h=70, state="retreat"), dict(t="10:55", x=610, y=-190),
     dict(t="10:56", state="hidden"), dict(t="11:00")])

features = [
    dict(type="road", name="Valley road", pts=[[-1200, -760], [-400, -700], [300, -720], [1200, -650]]),
    dict(type="cave", name="Ridge caves", side="red", mouths=[[-260, 40, 190], [-40, 20, 175], [200, 50, 165]], units=["rg"], at=[-40, 120],
         fire=[{"from": "07:20", "until": "08:40"}, {"from": "09:00", "until": "09:45"}], sealed="09:50"),
    dict(type="cave", name="Knoll tunnels", side="red", mouths=[[620, -180, 245], [700, -30, 265]], units=["kg"], at=[790, -110],
         fire=[{"from": "07:30", "until": "09:00"}, {"from": "10:15", "until": "10:45"}]),
    dict(type="cave", name="Reverse slope", side="red", mouths=[[-150, 330, 180], [120, 340, 185]], at=[0, 420],
         fire=[{"from": "10:05", "until": "10:40"}]),
]
events = [
    dict(t="07:00", title="The fixture", text="An invented ridge for testing cave and tunnel defence. Nothing here is from the record. The Ridge garrison and Knoll garrison are underground, not on the map.", at=[0, -300], view=2000, speed=20),
    dict(t="07:20", title="Fire from the ridge", text="Two companies cross the open slope. The Ridge garrison fights from its caves and the Knoll garrison waits in its tunnels. Neither is on the map; only the fire from the mouths shows where they are.", at=[0, -180], view=1100, speed=20),
    dict(t="07:30", title="Flanking fire", text="Tunnels on the knoll open on the companies' right. The Knoll garrison fires from its tunnels and the Ridge garrison from its caves. Neither is on the map.", at=[300, -220], view=1300, speed=30),
    dict(t="09:05", title="Sealing the caves", text="Engineers climb to the centre mouth and seal the ridge caves. The Ridge garrison is sealed in and never shows. The Knoll garrison stays in its tunnels.", at=[-40, -200], view=900, speed=20),
    dict(t="10:00", title="The crest", text="The companies go up to the crest. Caves on the reverse slope fire on them. The Ridge garrison is sealed in and the Knoll garrison is in its tunnels, so neither is on the map.", at=[0, 150], view=1100, speed=20),
    dict(t="10:15", title="The sortie", text="The Knoll garrison comes out of its tunnels against B Coy's flank, then goes back underground. The Ridge garrison stays sealed in its caves.", at=[400, -50], view=1100, speed=20),
]
battle = dict(id="caves-fixture", name="Caves fixture", date="1945-05-14", dateText="14 May 1945", place="An invented ridge", theme="ww2",
              origin=terrain["origin"], extent=EXTENT, start="07:00", end="11:00", sunrise="05:30", speed=20, lapse=600, menPerDot=10,
              wind=dict(x=0.6, y=0.3), sides=dict(blue=dict(name="Blue", color="#5f6538", light="#7c834c", dark="#33361f"),
                                                  red=dict(name="Red", color="#6c7169", light="#8b9087", dark="#3a3e38")),
              units=units, events=events, features=features,
              outcome=dict(result="A fixture has no outcome", losses=[["blue", "Invented"], ["red", "Invented"]]),
              sources=["Field Glass test fixture: the ground, the units and the times are invented (tools/fixtures/caves/make.py). It is not a battle."])

json.dump(battle, open(os.path.join(HERE, "battle.json"), "w"), indent=1)
json.dump(terrain, open(os.path.join(HERE, "terrain.json"), "w"), separators=(",", ":"))
print("wrote", os.path.join(HERE, "battle.json"))
