# A test fixture, not a battle: an invented atoll for the amphibious landing (docs/adr/0025-amphibious-landings.md).
# A first wave of LVTs crosses the reef to the beach; a second wave in boats hangs on the reef and wades in; ships and
# naval gunfire work over the island before and after. Nothing here is from the record. tools/check.mjs validates it
# and tests sim.js on it, and tools/fixtures/stage.sh puts it in a copy of the site for screenshots.
# Run from the repo root: python3 tools/fixtures/landing/make.py
import json, math, os

HERE = os.path.dirname(os.path.abspath(__file__))
EXTENT, COLS = 3000, 100
SPACING, HALF = EXTENT / COLS, EXTENT / 2
REEF_M = 650  # the reef flat, the beach out to its edge


def shore(x): return -150 - 0.00025 * x * x  # the north shore of the island, which runs east and west
def south(x): return -1150 + 0.0002 * x * x
def land(x, y): return abs(x) < 1300 and south(x) < y < shore(x)


# ---- the ground: the island 3 to 5 m up, the sea at 0.1 m (0 is a gap in a terrain file) ----
z = []
for r in range(COLS):
    for c in range(COLS):
        x, y = (c + 0.5) * SPACING - HALF, HALF - (r + 0.5) * SPACING
        z.append(round(3 + 2 * math.exp(-((x / 500) ** 2 + ((y + 650) / 250) ** 2)), 2) if land(x, y) else 0.1)
terrain = dict(origin=dict(lat=2.0, lon=-170.0), spacing=SPACING, cols=COLS, rows=COLS, source="Invented for the fixture", z=z)

xs = list(range(-1250, 1251, 50))
beach = [[x, round(shore(x) - 30)] for x in xs] + [[x, round(shore(x) + 25)] for x in reversed(xs)]
reef = [[x, round(shore(x) + 10)] for x in xs] + [[x, round(shore(x) + REEF_M)] for x in reversed(xs)]

units, K = [], {}
def unit(id, side, name, type, strength, keys, **more):
    units.append(dict(id=id, side=side, name=name, short=name, commander="", type=type, strength=strength, keys=keys, **more))
def ashore(id, name, x, t, strength, men=None, depth=60):  # hidden until it has formed on the beach at t, then holds
    p = [x, round(shore(x) - depth)]
    unit(id, "blue", name, "infantry", strength, [dict(t="06:00", x=p[0], y=p[1], h=180, state="hidden"),
         dict(t=t, x=p[0], y=p[1], h=180, state="line", strength=men or strength), dict(t="11:30")])

ashore("a1", "A Coy", -500, "09:25", 120); ashore("a2", "B Coy", 0, "09:25", 120); ashore("a3", "C Coy", 500, "09:25", 120)
ashore("b1", "D Coy", -300, "10:20", 150, men=120, depth=40); ashore("b2", "E Coy", 300, "10:20", 150, men=110, depth=40)
for id, name, x in (("r1", "West post", -400), ("r2", "East post", 400)):
    unit(id, "red", name, "infantry", 150, [dict(t="06:00", x=x, y=round(shore(x) - 250), h=0, state="line"), dict(t="09:10", state="firing"), dict(t="09:30", state="line"),
         dict(t="10:30", state="firing"), dict(t="10:40", strength=90), dict(t="11:30")])
for id, name, x in (("dd1", "Destroyer 1", -700), ("dd2", "Destroyer 2", 700)):
    unit(id, "blue", name, "ship", 1, [dict(t="06:00", x=x, y=1250, h=90, state="line"), dict(t="06:20", state="firing"), dict(t="08:55", state="line"),
         dict(t="10:30", state="firing"), dict(t="10:50", state="line"), dict(t="11:30")], guns=4, length=106)

features = [
    dict(type="reef", name="Reef", poly=reef),
    dict(type="landing", kind="lvt", name="First wave", beach=beach, h=180, craft=30, units=["a1", "a2", "a3"], **{"from": "09:10", "until": "09:18"}),
    dict(type="landing", kind="boat", name="Second wave", beach=beach, h=180, craft=24, units=["b1", "b2"], **{"from": "09:40", "until": "09:48"}),
    dict(type="gunfire", name="Bombardment", at=[0, -500], spread=450, **{"from": "06:20", "until": "08:55"}),
    dict(type="gunfire", name="Call for fire", at=[400, round(shore(400) - 250)], spread=120, **{"from": "10:30", "until": "10:50"}),
    dict(name="THE ISLAND", at=[0, -800]),
]
events = [
    dict(t="06:00", title="The fixture", text="An invented atoll for testing the landing. The ships stand off the reef.", at=[0, 0], view=3000, speed=60),
    dict(t="06:20", title="Bombardment", text="Naval gunfire on the island until 08:55.", at=[0, -300], view=2600, speed=120),
    dict(t="09:00", title="The run-in", text="Thirty LVTs run in, cross the reef and land three companies on the beach.", at=[0, 150], view=1200, speed=20),
    dict(t="09:32", title="On the reef", text="The boats hang on the reef's edge. Two companies wade 600 m to the beach.", at=[0, 300], view=550, speed=20),
    dict(t="10:30", title="Call for fire", text="The destroyers fire on the East post.", at=[300, -200], view=1800, speed=20),
]
battle = dict(id="landing-fixture", name="Landing fixture", date="1943-11-20", dateText="20 November 1943", place="An invented atoll", theme="ww2",
              origin=terrain["origin"], extent=EXTENT, start="06:00", end="11:30", sunrise="06:10", speed=20, lapse=600, menPerDot=10, water=0.5,
              wind=dict(x=0.6, y=0.3), sides=dict(blue=dict(name="Blue", color="#5f6538", light="#7c834c", dark="#33361f"),
                                                  red=dict(name="Red", color="#6c7169", light="#8b9087", dark="#3a3e38")),
              units=units, events=events, features=features,
              outcome=dict(result="A fixture has no outcome", losses=[["blue", "Invented"], ["red", "Invented"]]),
              sources=["Field Glass test fixture: the ground, the units and the times are invented (tools/fixtures/landing/make.py). It is not a battle."])

json.dump(battle, open(os.path.join(HERE, "battle.json"), "w"), indent=1)
json.dump(terrain, open(os.path.join(HERE, "terrain.json"), "w"), separators=(",", ":"))
print("wrote", os.path.join(HERE, "battle.json"))
