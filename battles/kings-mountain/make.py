# Builds battles/kings-mountain/battle.json. Run from the repo root: python3 battles/kings-mountain/make.py
# Local metres from 35.1423N 81.3811W (x east, y north). The ridge runs N51E from the Centennial Monument
# (-218,-185; the south-west summit) to the Chronicle markers at the north-east foot (214,174). Other anchors:
# U.S. Monument (44,26), Ferguson death marker (157,84), Ferguson grave (179,45), Hambright tablet (178,125),
# headquarters ~(128,122), Hoover monument at the north-west foot (-411,-110), visitor centre (354,-117).
# Column order follows Draper (1881) and the NPS map; strengths are Draper's 910; Loyalist militia regiments
# are apportioned along the crest because no source records their postings.
import json, math
AX = 51                                   # ridge axis bearing; s = metres from the south-west summit along it
A = (math.sin(math.radians(AX)), math.cos(math.radians(AX)))
P = (A[1], -A[0])                         # unit vector to the south-east, perpendicular to the ridge
S0 = (-218, -185)
CREST = [(-60, -12), (0, -12), (50, 0), (100, 5), (200, 10), (300, 0), (400, 5), (450, 20), (500, 30)]  # crest offset from the axis, from the DEM
def dc(s):
    for (s1, d1), (s2, d2) in zip(CREST, CREST[1:]):
        if s <= s2: return d1 + (d2 - d1) * max(0, s - s1) / (s2 - s1)
    return CREST[-1][1]
def R(s, d):                              # point s metres along the ridge, d metres south-east of the crest line
    off = d + dc(s)
    return (round(S0[0] + s * A[0] + off * P[0]), round(S0[1] + s * A[1] + off * P[1]))
def K(t, p, **kw): return dict(t=t, x=p[0], y=p[1], **kw)
SE, NW, NE, SW = 321, 141, 51, 231        # facings: toward the crest from the south-east side, from the north-west side, along the ridge
F0 = (-650, 180)                          # where the columns dismounted, 550 yards from the summit with the camp in view
units = []
def unit(id, short, side, name, commander, type, strength, keys, **extra):
    units.append(dict(id=id, side=side, name=name, short=short, commander=commander, type=type, strength=strength, keys=keys, **extra))

# ---------------- Patriots: nine columns, open order, the two centre columns open the attack ----------------
def patriot(id, short, name, cmd, n, path, **extra):
    unit(id, short, "patriot", name, cmd, "riflemen", n, [K("14:50", (-900, 230), h=120, state="column"), K("14:58", F0)] + path, loose=True, **extra)
END = lambda p, n: [K("16:05", p, strength=n), K("16:06", p, state="line"), K("16:15", p)]
patriot("campbell", "Campbell", "Washington County, Virginia, militia", "Col. William Campbell", 200, [
    K("15:00", F0, state="column"), K("15:04", (-330, -230), state="firing"), K("15:06", R(80, 100), strength=196), K("15:08:30", R(80, 100), h=141, state="retreat", strength=192),
    K("15:09:30", R(80, 190)), K("15:09:40", R(80, 190), h=SE, state="skirmish"), K("15:10:40", R(80, 190)), K("15:14:30", R(80, 100), state="firing", strength=186),
    K("15:29:40", R(80, 100), h=141, state="rout", strength=180), K("15:31:05", R(70, 200), strength=176), K("15:31:20", R(70, 200), h=SE, state="skirmish"),
    K("15:40", R(80, 100), state="firing", strength=175), K("15:45", R(80, 100), state="charge"), K("15:46:30", R(40, 15), state="firing", strength=172)] + END(R(40, 15), 170))
patriot("shelby", "Shelby", "Sullivan County militia", "Col. Isaac Shelby", 120, [
    K("15:00", F0, state="column"), K("15:04", (-330, -60), state="firing"), K("15:06", R(60, -100), strength=118), K("15:18:15", R(60, -100), h=321, state="retreat", strength=115),
    K("15:19:30", R(60, -190)), K("15:19:45", R(60, -190), h=NW, state="skirmish"), K("15:20", R(60, -190)), K("15:23", R(60, -100), state="firing", strength=112),
    K("15:45", R(60, -100), state="charge"), K("15:46:30", R(50, -15), state="firing", strength=110)] + END(R(50, -15), 108))
patriot("sevier", "Sevier", "Washington County, North Carolina, militia", "Lt. Col. John Sevier", 120, [
    K("15:00", F0, state="column"), K("15:05", (-420, -230)), K("15:09", (-150, -340)), K("15:14", R(300, 100), h=SE, state="firing"), K("15:47", R(300, 100), state="charge", strength=115),
    K("15:52", R(220, 15), state="firing", strength=113)] + END(R(220, 15), 112))
patriot("mcdowell", "McDowell", "Burke County militia", "Maj. Joseph McDowell", 90, [
    K("15:00", F0, state="column"), K("15:06", (-420, -250)), K("15:10", (-100, -390)), K("15:16", R(430, 100), h=SE, state="firing"), K("15:48", R(430, 100), state="charge", strength=87),
    K("15:54", R(360, 20), state="firing", strength=86)] + END(R(360, 20), 85))
unit("winston", "Winston", "patriot", "Surry County militia (part of Cleveland's regiment), sent round to the enemy's right", "Maj. Joseph Winston", "riflemen", 60, [
    K("14:50", (-900, -450), h=100, state="column"), K("15:05", (-200, -620)), K("15:16", (280, -380)), K("15:24", R(520, 60), h=300, state="firing"), K("15:50", R(520, 60), state="charge", strength=59),
    K("15:56", R(470, 30), state="firing")] + END(R(470, 30), 58), loose=True)
patriot("williams", "Williams", "Little River District, South Carolina, with Brandon's, Hammond's and Candler's men", "Col. James Williams", 60, [
    K("15:00", F0, state="column"), K("15:04", (-330, 40)), K("15:08", R(190, -100), h=NW, state="firing"), K("15:46", R(190, -100), state="charge", strength=58),
    K("15:52", R(150, -15), state="firing", strength=57), K("16:00", R(150, -15), strength=56)] + END(R(150, -15), 56))
patriot("lacey", "Lacey", "Sumter's brigade: New Acquisition and Turkey Creek regiments (Lacey, Hawthorn, Steen)", "Col. Edward Lacey", 100, [
    K("15:00", F0, state="column"), K("15:05", (-300, 100)), K("15:11", R(320, -100), h=NW, state="firing"), K("15:48", R(320, -100), state="charge", strength=97),
    K("15:54", R(300, -20), state="firing", strength=96)] + END(R(300, -20), 96))
patriot("cleveland", "Cleveland", "Wilkes County militia", "Col. Benjamin Cleveland", 110, [
    K("15:00", F0, state="column"), K("15:06", (-250, 200)), K("15:16", (-100, 240)), K("15:24", R(460, -100), h=NW, state="firing"), K("15:49:45", R(460, -100), state="charge", strength=106),
    K("15:56", R(440, -30), state="firing", strength=105)] + END(R(440, -30), 104))
patriot("hambright", "Hambright & Chronicle", "Lincoln County 'South Fork' men", "Lt. Col. Frederick Hambright and Maj. William Chronicle", 50, [
    K("15:00", F0, state="column"), K("15:07", (-200, 290)), K("15:16", (100, 310)), K("15:24", R(580, -20), h=SW, state="firing"), K("15:25", R(580, -20), strength=46),
    K("15:52", R(580, -20), state="charge"), K("15:57", R(520, 0), state="firing")] + END(R(520, 0), 46))

# ---------------- Loyalists: Provincials and militia along the bare crest, compressed to the north-east end ----------------
def loyal(id, short, name, cmd, type, n, keys, **extra): unit(id, short, "loyalist", name, cmd, type, n, keys, **extra)
loyal("picket", "Main guard", "Loyalist main guard, halfway up the south-west spur", "", "militia", 20, [
    K("14:50", R(-40, 0), h=SW, state="skirmish"), K("15:00", R(-40, 0), state="firing"), K("15:03", R(-40, 0), h=NE, state="retreat", strength=14), K("15:06", R(60, 0), state="hidden")])
av = R(80, 0)
loyal("volunteers", "American Volunteers", "American Volunteers: Provincials of the King's American Regiment, New Jersey Volunteers and others", "Maj. Patrick Ferguson; Capt. Abraham DePeyster", "infantry", 100, [
    K("14:50", av, h=SW, state="line"), K("15:03", av, state="firing"), K("15:06", av, h=141, state="charge"), K("15:09", R(70, 75), strength=96), K("15:10", R(70, 75), h=321, state="retreat"),
    K("15:13", av, h=SW, state="firing"), K("15:16", av, h=321, state="charge"), K("15:19", R(60, -75), strength=92), K("15:20", R(60, -75), h=141, state="retreat"), K("15:23", av, h=SW, state="firing"),
    K("15:28", av, h=141, state="charge", strength=88), K("15:31", R(60, 85), strength=84), K("15:32", R(60, 85), h=321, state="retreat"), K("15:36", R(90, 0), h=SW, state="firing", strength=80),
    K("15:45", R(90, 0), h=NE, state="retreat", strength=75), K("15:50", R(380, 0), h=SW, state="firing", strength=60), K("15:59", R(380, 0), state="surrender", strength=55), K("16:05", R(380, 0), strength=50), K("16:15", R(380, 0))])
def militia(id, short, name, cmd, n, s, h, t_fire, t_back, pocket, losses):
    a, b, c = losses
    loyal(id, short, name, cmd, "militia", n, [K("14:50", R(s, 0), h=h, state="line"), K(t_fire, R(s, 0), state="firing"), K(t_back, R(s, 0), h=NE, state="retreat", strength=n - a),
          K(pocket[0], R(*pocket[1]), h=h, state="line"), K("16:00", R(*pocket[1]), state="surrender", strength=n - a - b), K("16:05", R(*pocket[1]), strength=n - a - b - c), K("16:15", R(*pocket[1]))])
militia("mills", "Mills", "Tryon County Loyalist militia, North Carolina", "Col. Ambrose Mills", 250, 180, SE, "15:05", "15:43", ("15:48", (400, 10)), (40, 30, 10))
militia("husbands", "Husbands", "Burke County Loyalist militia, North Carolina", "Col. Vezey Husbands", 100, 260, NW, "15:08", "15:44", ("15:50", (400, -15)), (20, 10, 5))
militia("green", "Green", "Rutherford County Loyalist militia, North Carolina", "Maj. William Green", 100, 320, SE, "15:16", "15:48", ("15:54", (415, 0)), (15, 10, 5))
militia("plummer", "Plummer", "Fair Forest Loyalist militia, South Carolina", "Maj. Daniel Plummer", 150, 390, NW, "15:20", "15:52", ("15:56", (430, 12)), (25, 15, 10))
militia("spartan", "Spartan Loyalists", "Spartan District Loyalist militia, South Carolina", "", 100, 440, SE, "15:22", "15:54", ("15:57", (430, -12)), (15, 10, 5))
militia("ninetysix", "Ninety Six Loyalists", "Ninety Six District Loyalist militia (Little River, Long Cane, Stevens Creek, Dutch Fork)", "", 100, 480, NE, "15:26", "15:55", ("15:58", (445, 0)), (15, 5, 5))
loyal("wagons", "Wagons", "Seventeen baggage wagons and their drivers, drawn across the north-east end", "", "infantry", 10, [
    K("14:50", R(500, -25), h=NE, state="column"), K("16:00", R(500, -25), state="surrender"), K("16:15", R(500, -25))])
loyal("ferguson", "Ferguson", "Ferguson with two Loyalist officers and his mounted men, trying to cut through", "Maj. Patrick Ferguson", "cavalry", 10, [
    K("15:51", R(380, 0), h=NE, state="hidden"), K("15:52", R(380, 0), state="charge"), K("15:53", (157, 84), state="rout", strength=3), K("15:55", (157, 84), state="hidden")])

ROAD = [(-900, 250), (-650, 180), (-400, 260), (-150, 300), (100, 290), (240, 250), (400, 120), (520, -80), (620, -350), (760, -900)]
events = [
    ("14:50", "The Overmountain men arrive", "Nine hundred picked horsemen, in the saddle since eight the night before through steady rain, halt a quarter mile from the ridge. Ferguson's camp on the summit is in full view. They tie their horses and form two lines of two columns each. Ferguson has the height and the bayonet. The question is whether riflemen on foot can take the ridge from him.", [-450, 60], 1400),
    ("15:00", "Here they are, my brave boys", "Loyalist pickets fire on Shelby's column before it is in place. Campbell's Virginians and Shelby's Sullivan men open the attack on the narrow south-west end while the two wings run to circle the mountain.", [-230, -180], 700),
    ("15:06", "The bayonet", "DePeyster's Provincials charge down the south-east slope with fixed bayonets. The riflemen have none. They give way to the foot of the hill, re-form among the trees, and climb again.", [-170, -230], 550),
    ("15:16", "Shelby's turn", "A second charge comes down the north-west face at Shelby's men. They fall back and climb again as soon as the bayonets turn around.", [-240, -100], 550),
    ("15:22", "The noose closes", "Cleveland's men, delayed by a swamp, and Winston's, who lost the columns and rode hard to catch up, reach the north-east end. Chronicle falls at the head of the South Fork men. Fire is general all round the mountain.", [80, 70], 900),
    ("15:28", "The third charge", "The last charge drives the Virginians down the ridge in something close to a rout. Campbell rallies them. Attacks on the north and east slopes pull the Provincials back to the crest. Three times the bayonet has cleared the slope, and three times the riflemen have come back up it.", [-170, -230], 550),
    ("15:40", "Downhill fire", "From the crest the Loyalists overshoot. Musket balls fly over the heads of men climbing from tree to tree, while on the bare summit the close column of Loyalists is a fair mark for rifles. Mills' North Carolinians, out of ammunition, give way first.", [-60, -70], 600),
    ("15:46", "The summit taken", "Campbell and Shelby gain the south-west summit and hold it. The right wing comes over the crest and forces the Loyalists north-east along the ridge, where Cleveland's men stop them.", [-120, -120], 600),
    ("15:51", "Ferguson falls", "Ferguson, in a checked hunting shirt on a white horse, tries to cut through with two Loyalist officers. He is hit by six or more balls and dragged by a stirrup. He dies within minutes.", [157, 84], 450),
    ("15:56", "Sixty yards by forty", "The Loyalists are crowded into a pocket on the north-east end among their wagons. Ferguson's silver whistle is silent. DePeyster raises his white handkerchief.", [110, 80], 450),
    ("16:00", "Buford's play", "The firing does not stop. Some men have not seen the flag; others remember Tarleton at the Waxhaws. Williams falls mortally wounded. Campbell shouts that it is murder to kill them now. A second flag ends it.", [110, 80], 450),
    ("16:08", "An hour and five minutes", "Ferguson's force is destroyed: 157 killed, 163 wounded, nearly 700 prisoners, and no one escaped. The Patriots lose 28 killed and 62 wounded. Cornwallis's march into North Carolina stops here.", [0, 0], 1100),
]
# Each chapter as the narrator speaks it (docs/specs/narration.md, Period scripts): the same facts in the prose of an
# officer's letter or dispatch of the 1780s, numbers written as they are said.
# Chapters whose line waits for the line before to end, so it is not cut off (docs/specs/narration.md, The line and
# its chapter). Their title and caption wait with it; the map does not.
JOINED = set()
# Chapters whose script is cut to fit their time on screen; the panel still shows every fact.
BRIEF = set()

NARRATION = {
    "The Overmountain men arrive": "Ferguson's camp stood upon a long ridge, wooded upon its slopes and bare along its crest. Nine hundred picked horsemen had been in the saddle since eight o'clock the night before, through a steady rain; they halted a quarter of a mile off, with the camp in full view, tied their horses, and formed in two lines of two columns each. Ferguson had the height and the bayonet. The riflemen had neither; and they meant to surround the mountain, and climb it.",
    "Here they are, my brave boys": "The Loyalist pickets fired upon Shelby's column before it was in its place. Campbell's Virginians and Shelby's men opened upon the narrow south-west end, whilst the two wings ran to circle the mountain.",
    "The bayonet": "Then DePeyster's Provincials came down the south-east slope with fixed bayonets. The riflemen had none, and could not stand against them; they gave way to the foot of the hill, re-formed among the trees, and climbed again.",
    "Shelby's turn": "A second charge came down the north-west face upon Shelby's men. They fell back before it, and climbed again as soon as the bayonets turned about; for a charge that went down the hill had to come back up it.",
    "The noose closes": "Cleveland's men, delayed by a swamp, and Winston's, who had lost the columns, came up at the north-east end. Chronicle fell at the head of the South Fork men. The fire was now general all round the mountain; and the bayonet could not clear every side at once.",
    "The third charge": "The last charge drove the Virginians down the ridge in something close to a rout. Campbell rallied them; and the attacks upon the north and east slopes drew the Provincials back to the crest. Thrice the bayonet had cleared the slope, and thrice the riflemen had come back up it.",
    "Downhill fire": "From the crest the Loyalists overshot. Their balls flew above the heads of men climbing from tree to tree; whilst upon the bare summit the close column stood a fair mark for the rifles. Mills' North Carolinians, out of ammunition, were the first to give way.",
    "The summit taken": "Campbell and Shelby gained the south-west summit, and held it. The right wing came over the crest, and drove the Loyalists north-east along the ridge, into Cleveland's men.",
    "Ferguson falls": "Ferguson, in a checked hunting shirt upon a white horse, tried to cut his way out with two Loyalist officers. He was struck by six balls or more, and dragged by a stirrup; and he died within minutes.",
    "Sixty yards by forty": "The Loyalists were crowded among their wagons at the north-east end. Ferguson's silver whistle was silent; and DePeyster raised a white handkerchief.",
    "Buford's play": "Yet the firing did not cease. Some men had not seen the flag; others remembered Tarleton at the Waxhaws. Williams fell mortally wounded. Campbell cried out that it was murder to kill them now; and a second flag put an end to it.",
    "An hour and five minutes": "In an hour and five minutes, Ferguson's force was killed, wounded or taken, and not one man escaped. Here the march of Cornwallis into North Carolina was stopped.",
}
assert set(NARRATION) == {e[1] for e in events}, "every chapter has a narration script, and no script lacks a chapter"
# Cues (ADR-0038): words of a chapter's line tied to the moment of the action they name, a sound, or both, in the order
# they are spoken. `at` is the words, and the cue's moment is the first of them. `t` is the time of the action, a key of
# `unit` above: while the line is read, the clock follows the voice to it. `sound` says what is heard, and `take` is the
# library take that stands in for it until Dave auditions it. Moved to the narrator's order, all reconstructed (see
# sources): Campbell's and Shelby's repulses and climbs (15:08-15:23, 15:29-15:31) and their last charge (15:45),
# Cleveland's, Winston's and Hambright's arrival (15:24), the Ninety Six men's fire (15:26), Mills' break (15:43), the
# Provincials' retreat (15:45), Sevier's and Cleveland's charges (15:47, 15:49:45), Ferguson's ride (15:51-15:55) and
# DePeyster's flag (15:59).
def cue(at_, t=None, unit=None, state=None, sound=None, take=None, shift=None):
    c = dict(at=at_, t=t, unit=unit, state=state, sound=sound, take=take, shift=shift)
    return {k: v for k, v in c.items() if v is not None}
CUES = {
    "The Overmountain men arrive": [cue("Nine hundred picked horsemen", sound="nine hundred horsemen riding in", take="common/hooves-3.m4a"),
                                    cue("halted a quarter", "14:58", "campbell", "column")],
    "Here they are, my brave boys": [cue("Loyalist pickets fired", "15:00:05", "picket", "firing", sound="the pickets' scattered shots", take="flintlock/scatter-3.m4a"),
                                     cue("opened upon the narrow", "15:04", "campbell", "firing", sound="rifles opening on the south-west end", take="common/volley-5.m4a"),
                                     cue("wings ran to circle", "15:05", "sevier", "column")],
    "The bayonet": [cue("DePeyster's Provincials came down", "15:06", "volunteers", "charge"), cue("gave way to the foot", "15:08:30", "campbell", "retreat"),
                    cue("re-formed among the trees", "15:09:40", "campbell", "skirmish"), cue("climbed again", "15:10:40", "campbell", "skirmish")],
    "Shelby's turn": [cue("second charge came down", "15:16", "volunteers", "charge"), cue("fell back before it", "15:18:15", "shelby", "retreat"),
                      cue("bayonets turned about", "15:20", "volunteers", "retreat")],
    "The noose closes": [cue("came up at the north-east", "15:24", "cleveland", "firing"),
                         cue("Chronicle fell", "15:25", "hambright", "firing", sound="a shot that killed Chronicle", take="flintlock/scatter-1.m4a"),
                         cue("fire was now general", "15:26", "ninetysix", "firing", sound="fire all round the mountain", take="flintlock/volley-8.m4a", shift=0.2)],
    "The third charge": [cue("last charge drove", "15:28", "volunteers", "charge"), cue("something close to a rout", "15:29:40", "campbell", "rout"),
                         cue("Campbell rallied them", "15:31:20", "campbell", "skirmish"), cue("drew the Provincials back", "15:32", "volunteers", "retreat")],
    "Downhill fire": [cue("the Loyalists overshot", "15:40:05", "volunteers", "firing", sound="a volley fired high from the crest", take="common/volley-4.m4a"),
                      cue("Mills' North Carolinians", "15:43", "mills", "retreat")],
    "The summit taken": [cue("gained the south-west summit", "15:46:30", "campbell", "firing"), cue("right wing came over", "15:47", "sevier", "charge"),
                         cue("drove the Loyalists north-east", "15:48", "green", "retreat"), cue("into Cleveland's men", "15:49:45", "cleveland", "charge")],
    "Ferguson falls": [cue("tried to cut his way", "15:52", "ferguson", "charge"),
                       cue("struck by six balls", "15:53", "ferguson", "rout", sound="six rifles or more at once", take="common/volley-7.m4a")],
    "Sixty yards by forty": [cue("crowded among their wagons", "15:56", "plummer", "line"), cue("DePeyster raised a white handkerchief", "15:59", "volunteers", "surrender")],
    "Buford's play": [cue("the firing did not cease", sound="firing that goes on after the flag", take="flintlock/scatter-3.m4a"),
                      cue("Williams fell mortally", sound="the shot that hit Williams", take="flintlock/gun-8.m4a", shift=-0.3),
                      cue("a second flag", "16:06", "campbell", "line")],
}
assert set(CUES) <= set(NARRATION), set(CUES) - set(NARRATION)
crest_poly = [R(s, w) for s, w in [(-50, 15), (0, 25), (100, 30), (250, 30), (350, 45), (450, 55), (520, 40), (570, 15)]] + [R(s, -w) for s, w in [(570, 15), (520, 40), (450, 55), (350, 45), (250, 30), (100, 30), (0, 25), (-50, 15)]]
battle = dict(
    id="kings-mountain", name="Battle of Kings Mountain", date="1780-10-07", dateText="7 October 1780", place="Kings Mountain, South Carolina",
    origin=dict(lat=35.1423, lon=-81.3811), extent=2000, start="14:50", end="16:15", speed=10, menPerDot=5,
    terrainExaggeration=1.5, contourInterval=3, trees=dict(density=0.005, clear=[crest_poly]), wind=dict(x=0.6, y=-0.3),
    palette=dict(ground="#a9a67a", high="#d3cc9f", tree="rgba(75,70,40,0.5)"),
    sides=dict(patriot=dict(name="Patriots (Campbell)", color="#1f55c4", light="#4a83e6", dark="#122c66"),
               loyalist=dict(name="Loyalists (Ferguson)", color="#c02a1f", light="#e2584a", dark="#5e1510")),
    features=[dict(type="road", name="Colonial road", pts=ROAD),
              dict(type="creek", name="Buck Hill Branch", pts=[(-169, 144), (-106, 204), (-69, 219), (31, 181), (194, 196), (306, 281), (441, 419), (494, 519), (586, 594), (639, 831), (689, 931), (744, 994)]),
              dict(type="creek", name="stream on the south side", pts=[(94, -381), (169, -469), (319, -519), (391, -559), (424, -644), (434, -756), (494, -819), (526, -906), (581, -994)]),
              dict(name="Colonial road to the Ridge Road", at=[-760, 250], rot=-12), dict(name="to Yorkville", at=[720, -800], rot=75),
              dict(name="Hambright's Gap", at=[260, 300]), dict(name="Buck Hill Branch", at=[520, 575], rot=45), dict(name="Centennial Monument (1880)", at=[-250, -230]),
              dict(name="U.S. Monument (1909)", at=[44, 50]), dict(name="Ferguson fell", at=[200, 100]), dict(name="Ferguson's grave", at=[215, 30]),
              dict(name="Chronicle fell", at=[260, 190]), dict(name="Hoover monument", at=[-411, -130]), dict(name="Visitor Center", at=[354, -140]),
              dict(name="horses left here", at=[-650, 150]), dict(name="Ferguson's camp and wagons", at=[118, 126])],
    units=units,
    events=[dict(t=t, title=a, text=b, narration=NARRATION[a], **({"joined": True} if a in JOINED else {}), **({"brief": True} if a in BRIEF else {}), at=at, view=v, **({"cues": CUES[a]} if a in CUES else {})) for t, a, b, at, v in events],
    outcome={"result": "Patriot victory", "losses": [["patriot", "28 killed, 62 wounded."], ["loyalist", "157 killed, 163 wounded, nearly 700 prisoners. Ferguson killed; no one escaped."]], "note": "The Patriot colonels' report gave 225 Loyalists killed and 716 prisoners."},
    sources=[
        "Lyman C. Draper, <i>King's Mountain and Its Heroes</i> (1881): column order, regimental strengths (910 men), the three bayonet charges, Ferguson's death.",
        "Official report of Cols. Campbell, Shelby and Cleveland, October 1780: 'an hour and five minutes'; Patriot loss 28 killed and 62 wounded; Loyalist return 225 killed, 163 wounded, 716 prisoners.",
        "Lt. Anthony Allaire's diary and letters (Loyalist adjutant): 70 Provincials and about 800 militia on the field, DePeyster's surrender.",
        "National Park Service, Kings Mountain National Military Park: <a href='https://www.nps.gov/kimo/' target='_blank'>park pages</a>, brochure map and battlefield trail waysides; Cultural Landscape Inventory (2010) for the summit, the slopes and the final pocket.",
        "War Department survey of the battlefield (Landers, 1925 to 1928): ridge axis N 52° E, crest width, heights above the plateau.",
        "<a href='https://allthingsliberty.com' target='_blank'>Journal of the American Revolution</a>: Wayne Lynch on Williams' death; Jim Piecuch (2024) on numbers engaged.",
        "American Battlefield Trust, <a href='https://www.battlefields.org/learn/revolutionary-war/battles/kings-mountain' target='_blank'>Kings Mountain</a>: modern casualty figures (157 killed, 163 wounded, 698 captured).",
        "Terrain: USGS 3DEP elevation, 10 m. Monument and wayside coordinates from OpenStreetMap and the Historical Marker Database; the ridge axis is measured between the Centennial Monument and the Chronicle markers.",
        "What is reconstructed: the postings and strengths of the individual Loyalist militia regiments on the crest, how far each repulse pushed the riflemen back, and every position between the recorded moments. Clock times follow the Patriot accounts ('about three o'clock'); Loyalist accounts say two.",
    ],
)
json.dump(battle, open("battles/kings-mountain/battle.json", "w"), indent=1)
print(len(units), "units,", len(events), "events")
