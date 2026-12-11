# Builds battles/fredericksburg/battle.json. Run from the repo root: python3 battles/fredericksburg/make.py
# Local metres from 38.2760N 77.4470W (x east, y north). The 9 km square holds both ends of the field on 13 December 1862:
# Chatham and the upper pontoon bridges in the north, the town, the canal ditch, the stone wall and Marye's Heights, Lee's
# Hill, Deep Run and Franklin's bridges, the plain along the Bowling Green road, the gap in A. P. Hill's line by the Meade
# Pyramid, Prospect Hill and Hamilton's Crossing in the south. The facts are the research note's (issue #206), which read
# the Official Records, vol. 21, the Park Service and Wikipedia. Anchors the note gives in latitude and longitude are kept
# so and converted once; lines and placements the note gives only in local metres (its OpenStreetMap samples and its
# derived places, on a sphere 0.1 per cent larger than the tool's) are used as given, a difference under 5 m on this map.
# Places the note gives at +-200 m or worse are labelled "about here".
import json, math, re
HERE = "battles/fredericksburg/"
LAT0, LON0 = 38.2760, -77.4470
KX, KY = 111320 * math.cos(math.radians(LAT0)), 111320  # tools/fetch_terrain.py's metres per degree
def M(lat, lon): return (round((lon - LON0) * KX), round((lat - LAT0) * KY))

# ---- terrain ----
# The Rappahannock is tidal here and lies at -0.4 to 1 m in the DEM. A cell of exactly 0 is a gap to the page, so the
# zeros go to 0.1, still water; the file is rewritten only when it holds a zero.
T = json.load(open(HERE + "terrain.json"))
if 0 in T["z"]:
    T["z"] = [0.1 if v == 0 else v for v in T["z"]]
    json.dump(T, open(HERE + "terrain.json", "w"), separators=(",", ":"))
COLS, SP = T["cols"], T["spacing"]; HALF = COLS * SP / 2
WATER = 1.0
def z(p):
    c, r = int((p[0] + HALF) / SP), int((HALF - p[1]) / SP)
    return T["z"][r * COLS + c] if 0 <= c < COLS and 0 <= r < COLS else 999
def wet(p): return z(p) <= WATER

# ---- geography: places (the note's table 1.2) ----
PLACES = {
    # OpenStreetMap buildings and junctions (15 m and 10 m)
    'chatham': (38.30858, -77.45569), 'hawke_sophia': (38.30791, -77.46103), 'depot': (38.29843, -77.45694),
    'hanover_pa': (38.30137, -77.45944), 'telegraph_pa': (38.29838, -77.45755), 'plank_sophia': (38.30410, -77.45862),
    'ditch_plank': (38.30065, -77.46734), 'ditch_hanover': (38.29898, -77.46511), 'ditch_telegraph': (38.29763, -77.45934),
    'hanover_littlepage': (38.29775, -77.46720), 'wall_n': (38.29721, -77.46907), 'innis': (38.29586, -77.46832),
    'wall_s': (38.29397, -77.46797), 'brompton': (38.29614, -77.46972), 'willis': (38.29388, -77.46947),
    'lees_hill': (38.28501, -77.47628), 'howison': (38.27840, -77.47332), 'hazel_mouth': (38.29049, -77.45209),
    'deep_mouth': (38.28355, -77.44645), 'bg_lansdowne': (38.27626, -77.45154), 'smithfield': (38.26347, -77.42932),
    'meade_crossing': (38.25892, -77.43242), 'pelham_junction': (38.25309, -77.42620), 'pyramid': (38.25248, -77.43787),
    'prospect': (38.24789, -77.43594), 'hamilton': (38.24089, -77.43561), 'lee_drive_gap': (38.25230, -77.44620),
    # the Stratton house, 110 m east of the Sunken Road on Littlepage Street (+-60 m); Taylor's Hill (+-400 m)
    'stratton': (38.2962, -77.4673), 'taylors_hill': (38.3145, -77.4860),
}
P = {k: M(*v) for k, v in PLACES.items()}
# placed by the note in local metres
P.update({
    'middle_bridge': (-560, 2300),   # 250 m below the railroad bridge, at the town dock (+-150 m)
    'franklin_bridges': (830, 250),  # below the mouth of Deep Run (+-250 m)
    'mannsfield': (1500, -900),      # Arthur Bernard's house, Franklin's headquarters (+-400 m)
    'cabins': (-420, -1560),         # Bernard's cabins (+-250 m)
    'kilns': (-1300, 2150),          # the brick-kilns (+-250 m)
})

# ---- geography: lines (the note's 1.3, OpenStreetMap samples in local metres) ----
HAZEL = [(-3720, 1300), (-3259, 1484), (-2816, 1578), (-2320, 1679), (-1852, 1564), (-1381, 1742), (-921, 1736), (-444, 1611)]
DEEP = [(-2903, -897), (-2416, -1163), (-1952, -1396), (-1417, -1608), (-962, -1167), (-437, -564), (-396, 29), (48, 840)]
CANAL = [P['ditch_plank'], P['ditch_hanover'], P['ditch_telegraph'], (-1150, 2100), (-1200, 1745)]  # the last two legs to Hazel Run inferred
RAILROAD = [(-734, 2536), P['depot'], (-1232, 1865), (-1257, 1243), (-1200, 600), (-1097, -74), (-994, -322), (-807, -745), (-525, -1411),
            (73, -2049), (814, -2697), (1150, -3345), (994, -3904), (963, -3971), (950, -4500)]
BG_ROAD = [P['telegraph_pa'], (-675, 909), (-589, 644), (-396, 29), (92, -619), (610, -1236), (1272, -1900), (1815, -2547), (2143, -3139), (2548, -3721),
           (3090, -4500)]  # straight from the town to (-675, 909), and on to the south edge, inferred
MINE_RD = [P['pelham_junction'], P['hamilton']]
LANSDOWNE = [(-396, 29), (-1068, -384), (-1638, -1407), (-2004, -2063)]
MILITARY = [(-2235, 1612), (-2406, 865), (-2257, 283), (-1776, -320), (-2179, -859), (-2408, -1489), (-2004, -2063), (-640, -1818), (70, -2636), (965, -3126)]
SUNKEN = [(-1800, 1900), P['wall_s'], (-1846, 2100), (-1875, 2219), P['wall_n']]   # the Telegraph road under the wall, from its turn below Willis' Hill
TELEGRAPH = [P['telegraph_pa'], P['ditch_telegraph'], (-1450, 2150), (-1800, 1900), (-2235, 1612), (-4500, 22)]  # west of the ditch inferred
HANOVER = [(-996, 2865), P['hanover_pa'], P['ditch_hanover'], P['hanover_littlepage'], P['wall_n']]
PLANK = [P['plank_sophia'], P['ditch_plank'], (-1990, 2580), (-4500, 2300)]  # over the heights 340 m north of Brompton, inferred
def street(a, b, y0, y1):  # the line through a and b between latitudes y0 and y1
    def x(y): return a[0] + (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1])
    return [(round(x(y0)), y0), (round(x(y1)), y1)]
PRINCESS_ANNE = street(P['hanover_pa'], P['telegraph_pa'], 3450, 2430)
SOPHIA = street(P['hawke_sophia'], P['plank_sophia'], 3548, 2640)
CAROLINE = [((p[0] + q[0]) // 2, p[1]) for p, q in zip(street(P['hanover_pa'], P['telegraph_pa'], 3500, 2560), street(P['hawke_sophia'], P['plank_sophia'], 3500, 2560))]
# The pontoon bridges, bank to bank over the river as the DEM draws it: two at the upper end of the town, one at the lower
# end, and below Deep Run the three of the 12th.
UPPER_BRIDGES = [[(-1165, 3542), (-985, 3566)], [(-1165, 3500), (-985, 3524)]]
MIDDLE_BRIDGE = [(-590, 2290), (-440, 2322)]
FRANKLIN_BRIDGES = [[(790, y), (915, y)] for y in (330, 250, 170)]
BRIDGES = UPPER_BRIDGES + [MIDDLE_BRIDGE] + FRANKLIN_BRIDGES
# The stone wall on the town side of the Sunken Road, and north of Hanover Street the ditch where the 24th North Carolina lay.
WALL = [P['wall_n'], (-1875, 2219), (-1846, 2100), P['wall_s']]
DITCH = [(-2050, 2600), P['wall_n']]
FRONT = DITCH[:1] + WALL  # the Confederate front at Marye's, north to south

# ---- woods and fields ----
# The plain was open farmland and the town's edge gardens; Jackson's ridge was wooded, and one tongue of boggy wood ran
# out over the railroad between Archer and Lane. Woods are the note's words, +-200 m: no map image was read.
RIVER = [(-1455, 4350), (-1410, 4050), (-1260, 3750), (-1020, 3450), (-825, 3150), (-720, 2850), (-615, 2550), (-495, 2250), (-390, 1950), (-300, 1650),
         (-180, 1350), (-30, 1050), (435, 750), (825, 450), (870, 150), (930, -150), (1095, -450), (1695, -750), (2025, -1050), (2130, -1350), (2205, -1650),
         (2340, -1950), (3120, -2250), (3855, -2550), (4095, -2850)]
TONGUE = [(390, -2280), (520, -2130), (930, -2470), (797, -2615)]
def quad(cx, cy, w, h): return [(cx - w, cy - h), (cx + w, cy - h), (cx + w, cy + h), (cx - w, cy + h)]
PLAIN = RAILROAD[1:10] + TONGUE[1:3] + RAILROAD[10:] + [(4500, -4500), (4500, -3050)] + RIVER[::-1][:-7]
FIELDS = [
    PLAIN,
    [(-1300, 3500), (-1650, 2950), (-2000, 2650), (-1880, 1900), (-1500, 1780), (-1232, 1865), P['depot'], (-640, 2560), (-740, 2850), (-1040, 3450)],  # the town and the slope to the wall
    [(-2150, 2700), (-1990, 2650), (-1950, 1880), (-2150, 1850)],  # the crest of Marye's Heights, cleared for the guns
    [(-2750, 1250), (-2350, 1200), (-2150, 200), (-2550, 150)],    # Lee's Hill and the ridge to Howison's
    [(850, -3020), (1080, -3060), (1100, -3260), (850, -3250)],     # Prospect Hill's crest
    quad(-450, 3150, 350, 300), quad(300, 1750, 400, 450), quad(1950, -50, 700, 350), quad(-250, 4300, 400, 200),  # Stafford Heights where the guns stood
]

# ---- features ----
def label_on(a, b, off=0):  # a label at the middle of a-b, along it, `off` metres to its left
    ux, uy = (b[0] - a[0]) / math.dist(a, b), (b[1] - a[1]) / math.dist(a, b)
    rot = math.degrees(math.atan2(-uy, ux)); rot = rot - 180 if rot > 90 else rot + 180 if rot < -90 else rot
    return dict(at=[round((a[0] + b[0]) / 2 - off * uy), round((a[1] + b[1]) / 2 + off * ux)], rot=round(rot))
def at(p, dx=0, dy=0): return [p[0] + dx, p[1] + dy]
PITS = [quad(x, y, 12, 7) for x, y in ((-1995, 2300), (-1990, 2230), (-1985, 2160), (-1980, 2090))]  # the Washington Artillery's pits on the crest
features = [
    dict(type="creek", name="Hazel Run", pts=HAZEL, **label_on(HAZEL[1], HAZEL[2], 60)),
    dict(type="creek", name="Deep Run", pts=DEEP, **label_on(DEEP[3], DEEP[4], -60)),
    dict(type="creek", name="canal ditch", pts=CANAL, **label_on(CANAL[1], CANAL[2], -45)),
    dict(type="road", name="Richmond, Fredericksburg and Potomac Railroad", pts=RAILROAD, **label_on(RAILROAD[4], RAILROAD[5], -60)),
    dict(type="road", name="Bowling Green road", pts=BG_ROAD, **label_on(BG_ROAD[5], BG_ROAD[6], 60)),
    dict(type="road", name="road to Hamilton's Crossing", pts=MINE_RD, **label_on(*MINE_RD, 60)),
    dict(type="road", pts=LANSDOWNE),
    dict(type="road", name="military road", pts=MILITARY, **label_on(MILITARY[2], MILITARY[3], -60)),
    dict(type="road", name="Telegraph road", pts=TELEGRAPH, **label_on(TELEGRAPH[4], TELEGRAPH[5], 60)),
    dict(type="road", name="Sunken Road", pts=SUNKEN),
    dict(type="road", name="Hanover Street", pts=HANOVER),
    dict(type="road", name="Plank road", pts=PLANK, **label_on(PLANK[2], PLANK[3], 60)),
    dict(type="road", pts=PRINCESS_ANNE), dict(type="road", pts=CAROLINE), dict(type="road", pts=SOPHIA),
    *[dict(type="road", pts=b) for b in BRIDGES],
    dict(type="works", name="stone wall", pts=WALL, **label_on(WALL[2], WALL[3], 70)),
    dict(type="trench", pts=DITCH),
    *[dict(type="battery", poly=q) for q in PITS],
    dict(name="Rappahannock River", **label_on(RIVER[10], RIVER[11], 0)),
    dict(name="Fredericksburg", at=[-1200, 3100]),
    dict(name="Stafford Heights", at=[450, 2950]),
    dict(name="Chatham, Sumner's headquarters", at=at(P['chatham'])),
    dict(name="upper pontoon bridges", at=[-1080, 3640]),
    dict(name="middle pontoon bridge (about here)", at=[-330, 2400]),
    dict(name="Franklin's bridges (about here)", at=[1150, 330]),
    dict(name="railroad depot", at=at(P['depot'], -60, -70)),
    dict(name="Stratton house", at=at(P['stratton'])),
    dict(name="Marye house", at=at(P['brompton'])),  # Brompton; the short name keeps it clear of the Stratton house's label
    dict(name="Marye's Hill", at=[-2170, 2470]), dict(name="Willis' Hill", at=at(P['willis'], -40, -70)),
    dict(name="Lee's Hill", at=at(P['lees_hill'], 0, 90)), dict(name="Howison's Hill", at=at(P['howison'], 0, -90)),
    dict(name="Taylor's Hill (about here)", at=at(P['taylors_hill'])),
    dict(name="brick-kilns (about here)", at=at(P['kilns'])),
    dict(name="Mannsfield, the Bernard house (about here)", at=at(P['mannsfield'])),
    dict(name="Smithfield (about here)", at=at(P['smithfield'], 0, -80)),
    dict(name="Bernard's cabins (about here)", at=at(P['cabins'], -90, -80)),
    dict(name="Prospect Hill", at=at(P['prospect'], -40, -110)),
    dict(name="Hamilton's Crossing", at=at(P['hamilton'], 140, -60)),
    dict(name="Meade Pyramid (1898)", at=at(P['pyramid'], 120, 40)),
]
WATER_LABELS = [f for f in features if f.get("name") == "Rappahannock River"]
for f in features:
    if f.get("name") and "at" in f and f not in WATER_LABELS: assert not wet(f["at"]), (f["name"], f["at"], "a label in the water")
    if "at" in f: assert max(map(abs, f["at"])) < HALF, (f["name"], "a label off the map")
for f in WATER_LABELS: assert wet(f["at"]), (f["name"], f["at"], "a water's name on land")

# ---- order of battle: (id, side, short, name, commander, type, strength, extra) ----
# Brigades. Strengths are the note's: a report's own figure where one exists, else a division's or corps's total shared
# evenly, which the note marks as an estimate and no caption gives as a count. A battery line counts 25 men to a gun.
# Brigades that close on the wall at Marye's stand six ranks deep, so that the dozen stopped before it can be told apart.
DEEP6, R3 = dict(ranks=6), dict(ranks=3)
def guns(n): return dict(guns=n)
OOB = [
    # Right Grand Division, Sumner. II Corps, Couch
    ("zook", "union", "Zook", "Zook's brigade of Hancock's division: 53rd Pennsylvania, 27th Connecticut, 66th and 57th New York, 2nd Delaware, 52nd New York", "Col. Samuel K. Zook", "infantry", 1532, DEEP6),
    ("meagher", "union", "Irish Brigade", "Meagher's Irish Brigade of Hancock's division: 69th, 88th and 63rd New York, 28th Massachusetts, 116th Pennsylvania", "Brig. Gen. Thomas F. Meagher", "infantry", 1415, DEEP6),
    ("caldwell", "union", "Caldwell", "Caldwell's brigade of Hancock's division: 5th New Hampshire, 7th, 61st and 64th New York, 81st and 145th Pennsylvania", "Brig. Gen. John C. Caldwell (wounded), then Col. George W. von Schack", "infantry", 1987, DEEP6),
    ("sully", "union", "Sully", "Sully's brigade of Howard's division: 19th Maine, 15th Massachusetts, 1st Minnesota, 34th and 82nd New York, 1st Company Massachusetts Sharpshooters", "Brig. Gen. Alfred Sully", "infantry", 2211, DEEP6),
    ("owen", "union", "Owen", "Owen's brigade of Howard's division: 69th, 71st, 72nd and 106th Pennsylvania", "Col. Joshua T. Owen", "infantry", 1500, DEEP6),
    ("hall", "union", "Hall", "Hall's brigade of Howard's division: 19th and 20th Massachusetts, 7th Michigan, 42nd and 59th New York, 127th Pennsylvania", "Col. Norman J. Hall", "infantry", 800, DEEP6),
    ("skirm", "union", "French's skirmishers", "French's skirmish line: the 4th and 8th Ohio and the 1st Delaware", "Brig. Gen. William H. French", "infantry", 700, {}),
    ("kimball", "union", "Kimball", "Kimball's brigade of French's division: 14th Indiana, 24th and 28th New Jersey, 4th and 8th Ohio, 7th West Virginia", "Brig. Gen. Nathan Kimball (wounded), then Col. John S. Mason", "infantry", 1500, DEEP6),
    ("andrews", "union", "Andrews", "Andrews's brigade of French's division: 1st Delaware, 4th and 10th New York, 132nd Pennsylvania", "Col. John W. Andrews (disabled), then Lt. Col. John W. Marshall", "infantry", 1100, DEEP6),
    ("palmer", "union", "Palmer", "Palmer's brigade of French's division: 14th Connecticut, 108th New York, 130th Pennsylvania", "Col. Oliver H. Palmer", "infantry", 1300, DEEP6),
    # IX Corps, Willcox
    ("poe", "union", "Poe", "Poe's brigade of Burns's division", "Col. Orlando Poe", "infantry", 1650, {}),
    ("christ", "union", "Christ", "Christ's brigade of Burns's division", "Col. Benjamin Christ", "infantry", 1650, {}),
    ("leasure", "union", "Leasure", "Leasure's brigade of Burns's division", "Col. Daniel Leasure", "infantry", 1650, {}),
    ("nagle", "union", "Nagle", "Nagle's brigade of Sturgis's division: 2nd Maryland, 6th and 9th New Hampshire, 48th Pennsylvania, 7th and 12th Rhode Island", "Brig. Gen. James Nagle", "infantry", 2700, DEEP6),
    ("ferrero", "union", "Ferrero", "Ferrero's brigade of Sturgis's division: 21st and 35th Massachusetts, 11th New Hampshire, 51st New York, 51st Pennsylvania", "Brig. Gen. Edward Ferrero", "infantry", 1930, DEEP6),
    ("hawkins", "union", "Hawkins", "Hawkins's brigade of Getty's division: 10th and 13th New Hampshire, 25th New Jersey, 89th and 103rd New York; the 9th New York stayed on picket", "Col. Rush C. Hawkins", "infantry", 2800, DEEP6),
    ("harland", "union", "Harland", "Harland's brigade of Getty's division: 8th, 11th, 15th, 16th and 21st Connecticut, 4th Rhode Island", "Col. Edward Harland", "infantry", 2800, DEEP6),
    # Center Grand Division, Hooker. III Corps, Stoneman
    ("robinson", "union", "Robinson", "Robinson's brigade of Birney's division: 63rd, 68th, 105th, 114th and 141st Pennsylvania, 20th Indiana", "Brig. Gen. John C. Robinson", "infantry", 2300, {}),
    ("ward", "union", "Ward", "Ward's brigade of Birney's division, less the three regiments that charged: 57th and 99th Pennsylvania, 55th New York, 3rd Maine", "Brig. Gen. J. H. Hobart Ward", "infantry", 1500, {}),
    ("ward3", "union", "Ward", "Ward's 38th and 40th New York and 4th Maine, the three regiments that charged", "Brig. Gen. J. H. Hobart Ward", "infantry", 800, {}),
    ("berry", "union", "Berry", "Berry's brigade of Birney's division: 5th Michigan, 37th and 101st New York, 17th Maine, 1st New York, 3rd Michigan", "Brig. Gen. Hiram G. Berry", "infantry", 2400, {}),
    ("carr", "union", "Carr", "Carr's brigade of Sickles's division", "Brig. Gen. Joseph B. Carr", "infantry", 2300, {}),
    ("ghall", "union", "G. B. Hall", "Hall's brigade of Sickles's division", "Col. George B. Hall", "infantry", 2300, {}),
    ("revere", "union", "Revere", "Revere's brigade of Sickles's division", "Brig. Gen. Joseph W. Revere", "infantry", 2300, {}),
    ("piatt", "union", "Piatt", "Piatt's brigade of Whipple's division", "Brig. Gen. A. Sanders Piatt", "infantry", 1500, {}),
    ("carroll", "union", "Carroll", "Carroll's brigade of Whipple's division", "Col. Samuel S. Carroll", "infantry", 1500, {}),
    # V Corps, Butterfield
    ("barnes", "union", "Barnes", "Barnes's brigade of Griffin's division: 18th and 22nd Massachusetts, 2nd Maine, 1st Michigan, 13th and 25th New York, 118th Pennsylvania", "Col. James Barnes", "infantry", 2373, DEEP6),
    ("sweitzer", "union", "Sweitzer", "Sweitzer's brigade of Griffin's division", "Col. Jacob B. Sweitzer", "infantry", 2200, DEEP6),
    ("stockton", "union", "Stockton", "Stockton's brigade of Griffin's division: 83rd Pennsylvania, 44th New York, 16th Michigan, 12th and 17th New York, 20th Maine", "Col. T. B. W. Stockton", "infantry", 2200, DEEP6),
    ("buchanan", "union", "Buchanan", "Buchanan's brigade of regulars, Sykes's division: 3rd, 4th, 12th and 14th U.S.", "Lt. Col. Robert C. Buchanan", "infantry", 1500, {}),
    ("gandrews", "union", "G. L. Andrews", "Andrews's brigade of regulars, Sykes's division: 1st and 2nd, 6th, 7th, 10th, 11th and 17th U.S.", "Maj. George L. Andrews", "infantry", 1400, {}),
    ("warren", "union", "Warren", "Warren's brigade of Sykes's division: 5th, 140th and 146th New York", "Brig. Gen. Gouverneur K. Warren", "infantry", 1400, {}),
    ("allabach", "union", "Allabach", "Allabach's brigade of Humphreys's division: 123rd, 131st, 133rd and 155th Pennsylvania", "Col. Peter H. Allabach", "infantry", 2300, DEEP6),
    ("tyler", "union", "Tyler", "Tyler's brigade of Humphreys's division: 91st, 126th, 129th and 134th Pennsylvania", "Brig. Gen. Erastus B. Tyler", "infantry", 2199, DEEP6),
    # Left Grand Division, Franklin. I Corps, Reynolds
    ("rogers", "union", "Rogers", "Rogers's brigade of Doubleday's division", "Col. William F. Rogers", "infantry", 1400, {}),
    ("phelps", "union", "Phelps", "Phelps's brigade of Doubleday's division", "Col. Walter Phelps", "infantry", 1400, {}),
    ("gavin", "union", "Gavin", "Gavin's brigade of Doubleday's division", "Col. James Gavin", "infantry", 1400, {}),
    ("meredith", "union", "Iron Brigade", "The Iron Brigade of Doubleday's division: 2nd, 6th and 7th Wisconsin, 19th Indiana, 24th Michigan", "Brig. Gen. Solomon Meredith, then Col. Lysander Cutler", "infantry", 1400, {}),
    ("taylor", "union", "N. Taylor", "Taylor's brigade of Gibbon's division: 13th Massachusetts, 83rd New York (9th Militia), 97th New York, 11th and 88th Pennsylvania", "Brig. Gen. Nelson Taylor, then Col. Samuel H. Leonard", "infantry", 1300, {}),
    ("lyle", "union", "Lyle", "Lyle's brigade of Gibbon's division: 12th Massachusetts, 26th New York, 90th and 136th Pennsylvania", "Col. Peter Lyle", "infantry", 1300, {}),
    ("root", "union", "Root", "Root's brigade of Gibbon's division: 16th Maine, 94th, 104th and 105th New York, 107th Pennsylvania", "Col. Adrian R. Root", "infantry", 1400, {}),
    ("sinclair", "union", "Sinclair", "Sinclair's brigade of Meade's Pennsylvania Reserves: 1st Rifles (Bucktails), 1st, 2nd and 6th Reserves, 121st Pennsylvania", "Col. William Sinclair (wounded), then Col. William McCandless", "infantry", 1500, {}),
    ("magilton", "union", "Magilton", "Magilton's brigade of Meade's Pennsylvania Reserves: 3rd, 4th, 7th and 8th Reserves, 142nd Pennsylvania", "Col. Albert L. Magilton", "infantry", 1500, {}),
    ("fjackson", "union", "Feger Jackson", "Jackson's brigade of Meade's Pennsylvania Reserves: 5th, 9th, 10th, 11th and 12th Reserves", "Brig. Gen. C. Feger Jackson (killed), then Lt. Col. Robert Anderson", "infantry", 1500, {}),
    # VI Corps, Smith
    ("torbert", "union", "Torbert", "Torbert's New Jersey brigade of Brooks's division: 1st, 2nd, 3rd and 23rd New Jersey", "Col. A. T. A. Torbert", "infantry", 1900, {}),
    ("torbert_nj", "union", "Torbert", "Torbert's 4th and 15th New Jersey, sent to the railroad at Deep Run", "Col. A. T. A. Torbert", "infantry", 600, {}),
    ("cake", "union", "Cake", "Cake's brigade of Brooks's division", "Col. Henry L. Cake", "infantry", 2500, {}),
    ("russell", "union", "Russell", "Russell's brigade of Brooks's division", "Brig. Gen. David A. Russell", "infantry", 2500, {}),
    ("pratt", "union", "Pratt", "Pratt's brigade of Howe's division", "Brig. Gen. Calvin E. Pratt", "infantry", 2500, {}),
    ("whiting", "union", "Vermont Brigade", "The Vermont Brigade of Howe's division", "Col. Henry Whiting", "infantry", 2500, {}),
    ("vinton", "union", "Vinton", "Vinton's brigade of Howe's division", "Brig. Gen. Francis L. Vinton (wounded), then Brig. Gen. Thomas H. Neill", "infantry", 2500, {}),
    ("cochrane", "union", "Cochrane", "Cochrane's brigade of Newton's division", "Brig. Gen. John Cochrane", "infantry", 2500, {}),
    ("devens", "union", "Devens", "Devens's brigade of Newton's division", "Brig. Gen. Charles Devens", "infantry", 2500, {}),
    ("rowley", "union", "Rowley", "Rowley's brigade of Newton's division", "Col. Thomas A. Rowley", "infantry", 2500, {}),
    ("bayard", "union", "Bayard", "Bayard's cavalry brigade, in reserve near Mannsfield", "Brig. Gen. George D. Bayard (killed), then Col. David McM. Gregg", "cavalry", 3000, dict(ranks=6)),
    # Union artillery
    ("hays_guns", "union", "Hays's rifles", "Hays's forty rifles on Stafford Heights, from the Falmouth dam down; most stood beyond the map's north edge", "Lt. Col. William Hays", "artillery", 1000, guns(40)),
    ("tompkins", "union", "Tompkins", "Tompkins's 38 guns on the bluff at Chatham", "Col. Charles H. Tompkins", "artillery", 950, guns(38)),
    ("rtyler", "union", "R. O. Tyler", "Tyler's 27 guns on the ridge below the middle bridge, seven of them 4.5-inch siege rifles and eight 20-pounders", "Col. Robert O. Tyler", "artillery", 675, guns(27)),
    ("derussy", "union", "De Russy", "De Russy's 42 guns on the ridge down to Pollock's Mill", "Capt. Gustavus A. De Russy", "artillery", 1050, guns(42)),
    ("town_guns", "union", "town batteries", "The batteries at the edge of the town: Dickenson's, Battery E, 4th U.S., then Kusserow's, Waterman's, Phillips's and Buckley's", "Dickenson, then Kusserow, Waterman, Phillips and Buckley", "artillery", 500, guns(20)),
    ("hazard", "union", "Hazard", "Hazard's Battery B, 1st Rhode Island, six Napoleons", "Hazard", "artillery", 150, guns(6)),
    ("meade_guns", "union", "Meade's guns", "Meade's batteries: Ransom's C, 5th U.S., Simpson's A, Cooper's B and Amsden's G, 1st Pennsylvania", "Meade's division artillery", "artillery", 400, guns(16)),
    ("gibbon_guns", "union", "Gibbon's guns", "Gibbon's batteries: Hall's 2nd Maine, six 3-inch rifles, Thompson's C, Pennsylvania, later Leppien's 5th Maine", "Gibbon's division artillery", "artillery", 400, guns(16)),
    ("doubleday_guns", "union", "Doubleday's guns", "Doubleday's batteries: Gerrish's, then Edgell's 1st New Hampshire, Reynolds's L, 1st New York, Stewart's B, 4th U.S.", "Doubleday's division artillery", "artillery", 400, guns(16)),
    ("birney_guns", "union", "Birney's guns", "Birney's batteries: Randolph's E, 1st Rhode Island, and Livingston's F and K, 3rd U.S.", "Birney's division artillery", "artillery", 300, guns(12)),
    ("vi_guns_a", "union", "VI Corps guns", "VI Corps batteries along the Bowling Green road", "Smith's corps artillery", "artillery", 750, guns(30)),
    ("vi_guns_b", "union", "VI Corps guns", "VI Corps batteries at Deep Run", "Smith's corps artillery", "artillery", 750, guns(30)),
    # Army of Northern Virginia, Lee. First Corps, Longstreet. Anderson's Division, from Taylor's Hill to the Plank road
    ("wilcox", "confederate", "Wilcox", "Wilcox's brigade of Anderson's Division", "Brig. Gen. Cadmus M. Wilcox", "infantry", 1500, {}),
    ("mahone", "confederate", "Mahone", "Mahone's brigade of Anderson's Division", "Brig. Gen. William Mahone", "infantry", 1500, {}),
    ("featherston", "confederate", "Featherston", "Featherston's brigade of Anderson's Division", "Brig. Gen. Winfield S. Featherston", "infantry", 1500, {}),
    ("wright", "confederate", "Wright", "Wright's brigade of Anderson's Division", "Brig. Gen. Ambrose R. Wright", "infantry", 1500, {}),
    ("perry", "confederate", "Perry", "Perry's brigade of Anderson's Division", "Brig. Gen. Edward A. Perry", "infantry", 1500, {}),
    # McLaws's Division and Ransom's at Marye's Heights and Lee's Hill
    ("cobb", "confederate", "Cobb", "Cobb's brigade of McLaws's Division in the Sunken Road: 18th and 24th Georgia, Phillips's Legion, then the 16th Georgia and Cobb's Legion; drawn on to cover the ditch where the 24th North Carolina lay", "Brig. Gen. Thomas R. R. Cobb (mortally wounded), then Col. Robert McMillan", "infantry", 2000, R3),
    ("kershaw", "confederate", "Kershaw", "Kershaw's brigade of McLaws's Division: 2nd, 3rd, 7th, 8th and 15th South Carolina, 3rd South Carolina Battalion", "Brig. Gen. Joseph B. Kershaw", "infantry", 2000, R3),
    ("barksdale", "confederate", "Barksdale", "Barksdale's Mississippi brigade of McLaws's Division: 13th, 17th, 18th and 21st Mississippi", "Brig. Gen. William Barksdale", "infantry", 1900, {}),
    ("semmes", "confederate", "Semmes", "Semmes's brigade of McLaws's Division, in reserve behind Lee's Hill", "Brig. Gen. Paul J. Semmes", "infantry", 1900, {}),
    ("ransom", "confederate", "Ransom's brigade", "Ransom's brigade: 24th, 25th, 35th and 49th North Carolina", "Brig. Gen. Robert Ransom Jr.", "infantry", 1900, R3),
    ("cooke", "confederate", "Cooke", "Cooke's brigade of Ransom's Division: 27th, 48th, 46th and 15th North Carolina", "Brig. Gen. John R. Cooke (wounded), then Col. Edward D. Hall", "infantry", 1950, R3),
    ("walton", "confederate", "Washington Artillery", "The Washington Artillery, nine guns in pits on Marye's Hill", "Col. James B. Walton", "artillery", 225, guns(9)),
    ("alexander", "confederate", "Alexander", "Alexander's battalion: the nine guns of Woolfolk, Moody and Jordan that relieved the Washington Artillery", "Alexander", "artillery", 225, guns(9)),
    ("cabell", "confederate", "Cabell", "The guns under Cabell on Lee's Hill and the ridge to Howison's, with Read's, Manly's and Ells's 30-pounder Parrott", "Cabell", "artillery", 1200, guns(48)),
    ("anderson_guns", "confederate", "Anderson's guns", "Anderson's Division's guns on the heights north of the Plank road: Maurin's Donaldsonville Artillery, Lewis's and the reserve", "Anderson's Division artillery", "artillery", 500, guns(20)),
    ("deeprun_guns", "confederate", "Deep Run guns", "Pickett's and Hood's guns on the ridge either side of Deep Run: Dearing's and Henry's, with Reilly, Bachman and Garden", "Pickett's and Hood's artillery", "artillery", 750, guns(30)),
    # Pickett's Division from Howison's Hill to Deep Run; Hood's from Deep Run to A. P. Hill's left
    ("garnett", "confederate", "Garnett", "Garnett's brigade of Pickett's Division", "Brig. Gen. Richard B. Garnett", "infantry", 1500, {}),
    ("armistead", "confederate", "Armistead", "Armistead's brigade of Pickett's Division", "Brig. Gen. Lewis A. Armistead", "infantry", 1500, {}),
    ("kemper", "confederate", "Kemper", "Kemper's brigade of Pickett's Division", "Brig. Gen. James L. Kemper", "infantry", 1500, {}),
    ("jenkins", "confederate", "Jenkins", "Jenkins's brigade of Pickett's Division", "Brig. Gen. Micah Jenkins", "infantry", 1500, {}),
    ("corse", "confederate", "Corse", "Corse's brigade of Pickett's Division", "Brig. Gen. Montgomery D. Corse", "infantry", 1500, {}),
    ("robertson", "confederate", "Robertson", "Robertson's Texas brigade of Hood's Division", "Brig. Gen. Jerome B. Robertson", "infantry", 1800, {}),
    ("gtanderson", "confederate", "G. T. Anderson", "G. T. Anderson's brigade of Hood's Division", "Brig. Gen. George T. Anderson", "infantry", 1800, {}),
    ("benning", "confederate", "Benning", "Toombs's brigade of Hood's Division", "Col. Henry L. Benning", "infantry", 1800, {}),
    ("law", "confederate", "Law", "Law's brigade of Hood's Division, in the second line: 4th and 44th Alabama, 6th North Carolina", "Brig. Gen. Evander M. Law", "infantry", 1080, {}),
    ("law_nc", "confederate", "Law", "Law's 57th and 54th North Carolina, sent to the railroad at Deep Run", "Brig. Gen. Evander M. Law", "infantry", 720, {}),
    # Second Corps, Jackson. A. P. Hill's Light Division, along the wood's edge behind the railroad
    ("brock_a", "confederate", "Brockenbrough", "Brockenbrough's 40th and 55th Virginia, supporting the guns on Prospect Hill", "Col. John M. Brockenbrough", "infantry", 950, {}),
    ("brock_b", "confederate", "Brockenbrough", "Brockenbrough's 47th Virginia and 22nd Virginia Battalion, behind the guns", "Col. John M. Brockenbrough", "infantry", 950, {}),
    ("archer", "confederate", "Archer", "Archer's brigade: 5th Alabama Battalion, 19th Georgia, 1st, 7th and 14th Tennessee", "Brig. Gen. James J. Archer", "infantry", 1900, R3),
    ("lane", "confederate", "Lane", "Lane's brigade: 7th, 18th, 28th, 33rd and 37th North Carolina", "Brig. Gen. James H. Lane", "infantry", 1900, R3),
    ("pender", "confederate", "Pender", "Pender's brigade: 13th, 16th, 22nd, 34th and 38th North Carolina", "Brig. Gen. William D. Pender (wounded), then Col. Alfred M. Scales", "infantry", 1900, {}),
    ("gregg", "confederate", "Gregg", "Gregg's South Carolina brigade on the military road: 1st South Carolina, Orr's Rifles, 12th, 13th and 14th South Carolina", "Brig. Gen. Maxcy Gregg (mortally wounded), then Col. Daniel H. Hamilton", "infantry", 1900, {}),
    ("thomas", "confederate", "Thomas", "Thomas's Georgia brigade: 14th, 35th, 45th and 49th Georgia", "Brig. Gen. Edward L. Thomas", "infantry", 1900, {}),
    # Ewell's Division under Early, in from a night march
    ("atkinson", "confederate", "Atkinson", "Lawton's brigade of Early's Division: 13th, 60th, 61st, 38th, 31st and 26th Georgia", "Col. Edmund N. Atkinson (wounded and taken), then Col. Clement A. Evans", "infantry", 2000, {}),
    ("hoke", "confederate", "Hoke", "Trimble's brigade of Early's Division", "Col. Robert F. Hoke", "infantry", 1900, {}),
    ("jwalker", "confederate", "J. A. Walker", "Early's brigade of Early's Division", "Col. James A. Walker", "infantry", 1900, {}),
    ("hays", "confederate", "Hays", "Hays's Louisiana brigade of Early's Division", "Brig. Gen. Harry T. Hays", "infantry", 1900, {}),
    # Jackson's Division under Taliaferro, behind Hill's left; D. H. Hill's Division in the third line
    ("paxton", "confederate", "Paxton", "The Stonewall Brigade of Taliaferro's Division: 2nd, 4th, 5th, 27th and 33rd Virginia", "Brig. Gen. Elisha F. Paxton", "infantry", 1223, {}),
    ("jrjones", "confederate", "J. R. Jones", "Jones's brigade of Taliaferro's Division", "Brig. Gen. John R. Jones", "infantry", 1260, {}),
    ("ewarren", "confederate", "E. T. H. Warren", "Taliaferro's brigade of Taliaferro's Division", "Col. Edward T. H. Warren", "infantry", 1260, {}),
    ("pendleton", "confederate", "Pendleton", "Starke's brigade of Taliaferro's Division", "Col. Edmund Pendleton", "infantry", 1260, {}),
    ("rodes", "confederate", "Rodes", "Rodes's brigade of D. H. Hill's Division", "Brig. Gen. Robert E. Rodes", "infantry", 1790, {}),
    ("doles", "confederate", "Doles", "Doles's brigade of D. H. Hill's Division", "Brig. Gen. George Doles", "infantry", 1790, {}),
    ("colquitt", "confederate", "Colquitt", "Colquitt's brigade of D. H. Hill's Division", "Brig. Gen. Alfred H. Colquitt", "infantry", 1790, {}),
    ("iverson", "confederate", "Iverson", "Iverson's brigade of D. H. Hill's Division", "Brig. Gen. Alfred Iverson", "infantry", 1790, {}),
    ("grimes", "confederate", "Grimes", "Ramseur's brigade of D. H. Hill's Division", "Col. Bryan Grimes", "infantry", 1790, {}),
    # Stuart's cavalry on the plain to Jackson's right
    ("fitzlee", "confederate", "Fitz Lee", "Fitzhugh Lee's cavalry brigade", "Brig. Gen. Fitzhugh Lee", "cavalry", 2000, dict(ranks=4)),
    ("whflee", "confederate", "W. H. F. Lee", "W. H. F. Lee's cavalry brigade", "Brig. Gen. W. H. F. Lee", "cavalry", 2000, dict(ranks=4)),
    # Jackson's guns
    ("walker_guns", "confederate", "Walker's guns", "Walker's fourteen guns on Prospect Hill: Pegram's, McIntosh's and sections of Latham's, Johnson's and Crenshaw's", "Walker, A. P. Hill's artillery", "artillery", 350, guns(14)),
    ("cabins_guns", "confederate", "cabins guns", "Nine guns at Bernard's cabins: Davidson's, Raine's, Caskie's and Braxton's", "Jackson's artillery", "artillery", 225, guns(9)),
    ("brock_guns", "confederate", "Brockenbrough's guns", "Twelve guns beyond the railroad in front of the cabins: Carpenter's under McKendree, Wooding's and Braxton's", "Jackson's artillery", "artillery", 300, guns(12)),
    ("latimer", "confederate", "Latimer", "Latimer's five guns of Early's Division", "Latimer", "artillery", 125, guns(5)),
    ("pelham", "confederate", "Pelham", "Pelham's two guns of the horse artillery, a Blakely rifle and a Napoleon", "Pelham", "artillery", 50, guns(2)),
    ("pelham15", "confederate", "Pelham", "The fifteen guns under Pelham in the afternoon: Poague's, Watson's, Smith's, Garber's, Dance's and the Louisiana Guard", "Pelham", "artillery", 375, guns(15)),
]
# Brigades that stood all day in reserve or in a second line are drawn in depth, so the lines they stood in can be told apart.
DEPTH = {**{id: 4 for id in ("poe", "christ", "leasure", "carr", "ghall", "revere", "piatt", "carroll", "buchanan", "gandrews", "warren", "cake", "russell", "pratt",
                             "whiting", "vinton", "cochrane", "devens", "rowley", "torbert", "rodes", "doles", "colquitt", "iverson", "grimes", "semmes")},
         **{id: 3 for id in ("wilcox", "mahone", "featherston", "wright", "perry", "garnett", "armistead", "kemper", "jenkins", "corse", "robertson", "gtanderson", "benning",
                             "paxton", "jrjones", "ewarren", "pendleton", "barksdale", "hoke", "atkinson", "hays", "jwalker", "thomas", "gregg", "law")}}
OOB = [(*row[:7], dict(row[7], ranks=DEPTH[row[0]])) if row[0] in DEPTH else row for row in OOB]
BASE = {row[0]: row for row in OOB}
assert len(BASE) == len(OOB)

# ---- the clock: 13 December 1862, local mean time ----
START, END = "08:00", "19:00"
def sec(t): h, m, *s = map(int, t.split(':')); return h * 3600 + m * 60 + (s[0] if s else 0)
def fmt(s): s = int(round(s)); return f"{s // 3600:02d}:{s % 3600 // 60:02d}" + (f":{s % 60:02d}" if s % 60 else "")
def plus(t, mins): return fmt(sec(t) + mins * 60)

# ---- movement ----
KEYS = {}
def K(t, p, **kw): return dict(t=t, x=round(p[0]), y=round(p[1]), **kw)
def heading(a, b): return round(math.degrees(math.atan2(b[0] - a[0], b[1] - a[1])) % 360)
def carried(id, f): return next((k[f] for k in reversed(KEYS.get(id, [])) if f in k), {"state": "line", "strength": BASE[id][6]}.get(f))
def keys(id, ks):  # every leg starts where the unit stands, unless it is coming out of hiding
    have = KEYS.setdefault(id, [])
    if have and ks:
        a, b = have[-1], ks[0]
        assert carried(id, "state") == "hidden" or (a["x"], a["y"]) == (b["x"], b["y"]), (id, a["t"], b["t"], "a leg must start where the unit stands")
        if a["t"] == b["t"]: a.update({k: v for k, v in b.items() if k != "t"}); ks = ks[1:]
        elif "h" in b and b["h"] != carried(id, "h") and sec(b["t"]) - sec(a["t"]) > 120:  # wheel in the last minute, so a long halt stays quiet
            have.append(K(fmt(sec(b["t"]) - 60), (a["x"], a["y"])))
    have += ks
def last(id): k = KEYS[id][-1]; return (k["x"], k["y"])
def appear(id, t, p, h, state="line", **kw): keys(id, [K(t, p, h=h, state=state, **kw)])

# Where each unit stands at eight in the morning (the note's 3.1). Those north of the river away from the bridges, and
# Early's Division, still on its night march, are hidden. Union lines face the heights; Confederate lines face the plain.
HIDDEN = {"barnes", "sweitzer", "stockton", "buchanan", "gandrews", "warren", "allabach", "tyler", "piatt", "carroll",
          "atkinson", "hoke", "jwalker", "hays", "latimer", "pelham15"}
def even(a, b, n, i): return (a[0] + (b[0] - a[0]) * (i + 0.5) / n, a[1] + (b[1] - a[1]) * (i + 0.5) / n)
def on_line(line, f):  # the point a fraction f of the way along a polyline
    L = [0]
    for p, q in zip(line, line[1:]): L.append(L[-1] + math.dist(p, q))
    d = f * L[-1]
    for i in range(len(line) - 1):
        if L[i + 1] >= d:
            u = (d - L[i]) / (L[i + 1] - L[i] or 1); p, q = line[i], line[i + 1]
            return (p[0] + u * (q[0] - p[0]), p[1] + u * (q[1] - p[1]))
    return line[-1]
def ahead(p, h, d): r = math.radians(h); return (p[0] + d * math.sin(r), p[1] + d * math.cos(r))
FACE = 75  # the wall faces the town
def before_wall(f, d): return ahead(on_line(FRONT, f), FACE, d)  # d metres in front of the Confederate front at Marye's, f of the way from its north end
ANDERSON_LINE = ((-3400, 4250), (-2350, 2650))
PICKETT_LINE = MILITARY[1:5]
HOOD_LINE = ((-2400, -1500), (-1200, -1750))
AT_START = {
    # II Corps in the town's streets: Hancock on Sophia, French on Princess Anne, Howard by the upper bridges
    "zook": ((-860, 2600), 153), "meagher": ((-860, 2780), 153), "caldwell": ((-930, 2920), 153),
    "kimball": ((-1050, 2740), 153), "skirm": ((-1080, 2800), 153), "andrews": ((-1000, 2630), 153), "palmer": ((-960, 2540), 153),
    "sully": ((-1180, 3380), 153), "owen": ((-1130, 3260), 153), "hall": ((-1230, 3480), 153),
    # IX Corps from the lower town across Hazel Run to Deep Run
    "ferrero": ((-760, 2080), 240), "nagle": ((-640, 1960), 240), "hawkins": ((-420, 1400), 240), "harland": ((-450, 1150), 240),
    "poe": ((-480, 820), 240), "christ": ((-300, 650), 240), "leasure": ((-180, 900), 240),
    # Birney and Sickles at Franklin's bridges, on the Stafford bank
    "robinson": ((1350, 450), 220), "ward": ((1450, 650), 220), "ward3": ((1300, 650), 220), "berry": ((1600, 500), 220),
    "carr": ((1500, 950), 220), "ghall": ((1700, 850), 220), "revere": ((1650, 1100), 220),
    # I Corps on the left: Gibbon along the road, Meade behind the Smithfield ravine, Doubleday on the river bank behind him
    "taylor": ((480, -1110), 225), "lyle": ((690, -1350), 225), "root": ((900, -1590), 225),
    "sinclair": ((1650, -1330), 180), "magilton": ((1780, -1280), 180), "fjackson": ((1900, -1330), 180),
    "rogers": ((1450, -1050), 180), "phelps": ((1560, -1000), 180), "gavin": ((1670, -1060), 180), "meredith": ((1560, -1150), 180),
    "bayard": ((1150, -800), 200),
    # VI Corps on the right of the plain: Brooks by Deep Run, Howe along the road, Newton in reserve near the bridges
    "russell": ((-800, 380), 240), "cake": ((-560, 470), 240), "torbert": ((-520, -230), 240), "torbert_nj": ((-430, -320), 240),
    "pratt": ((-160, -280), 235), "whiting": ((60, -520), 235), "vinton": ((280, -780), 235),
    "cochrane": ((450, -60), 240), "devens": ((640, -250), 240), "rowley": ((560, 100), 240),
    # Union guns
    "hays_guns": ((-150, 4150), 250), "tompkins": ((-450, 3150), 250), "rtyler": ((300, 1750), 250), "derussy": ((1950, -50), 240),
    "town_guns": ((-1150, 2560), 250), "hazard": ((-940, 2860), 153), "meade_guns": ((1780, -1180), 180),
    "gibbon_guns": ((780, -1300), 225), "doubleday_guns": ((1780, -1050), 180), "birney_guns": ((1500, 300), 220),
    "vi_guns_a": ((-800, 780), 240), "vi_guns_b": ((-120, 150), 240),
    # Anderson's Division from Taylor's Hill to the Plank road
    **{id: (even(*ANDERSON_LINE, 5, i), 100) for i, id in enumerate(["wilcox", "mahone", "featherston", "wright", "perry"])},
    "anderson_guns": ((-2250, 2950), 100),
    # Cobb in the Sunken Road and drawn on over the ditch; Cooke within 200 yards of the guns; Ransom's three regiments behind the hill
    "cobb": (ahead(on_line(FRONT, 0.48), FACE + 180, 8), FACE), "cooke": ((-2180, 2150), FACE), "ransom": ((-2560, 2150), FACE),
    "walton": ((-1995, 2195), FACE), "alexander": ((-2800, 1900), FACE),
    # Kershaw on the front of Lee's Hill by the Telegraph road, Barksdale on to Howison's, Semmes behind Lee's Hill
    "kershaw": ((-2300, 1350), 70), "barksdale": ((-2150, 600), 70), "semmes": ((-2800, 900), 70), "cabell": ((-2430, 640), 70),
    # Pickett along the military road to Deep Run; Hood from Deep Run toward the railroad, Law in his second line
    **{id: (on_line(PICKETT_LINE, (i + 0.5) / 5), 60) for i, id in enumerate(["garnett", "armistead", "kemper", "jenkins", "corse"])},
    "deeprun_guns": ((-1850, -560), 70),
    **{id: (even(*HOOD_LINE, 3, i), 30) for i, id in enumerate(["robertson", "gtanderson", "benning"])},
    "law": ((-1600, -1950), 30), "law_nc": ((-1350, -2000), 30),
    # A. P. Hill along the wood's edge behind the railroad, right to left: the guns on Prospect Hill, Archer, the gap, Lane, Pender
    "walker_guns": (P['prospect'], 40), "brock_a": ((850, -3250), 40), "brock_b": ((1080, -3330), 40),
    "archer": ((760, -2825), 40), "lane": ((15, -1955), 45), "pender": ((-660, -1375), 65),
    "gregg": ((200, -2750), 40), "thomas": ((-640, -1900), 45),
    "cabins_guns": (P['cabins'], 45), "brock_guns": ((-290, -1430), 45),
    # Taliaferro behind Hill's left, D. H. Hill in the third line behind Early; Stuart on the plain to the right
    **{id: ((-1350 + 300 * i, -2250 - 120 * i - (180 if i % 2 else 0)), 40) for i, id in enumerate(["paxton", "jrjones", "ewarren", "pendleton"])},
    **{id: ((-350 + 330 * i, -3980 - 50 * i - (160 if i % 2 else 0)), 40) for i, id in enumerate(["rodes", "doles", "colquitt", "iverson", "grimes"])},
    "fitzlee": ((1800, -3700), 20), "whflee": ((2400, -4000), 20), "pelham": ((1950, -3450), 20),
}
COLUMN = {"zook", "meagher", "caldwell", "kimball", "andrews", "palmer", "skirm", "sully", "owen", "hall", "hazard",
          "sinclair", "magilton", "fjackson", "meade_guns", "rogers", "phelps", "gavin", "meredith", "doubleday_guns"}  # in the streets, and Meade's and Doubleday's columns
for id in BASE:
    if id in HIDDEN: appear(id, START, (0, 4600), 200, state="hidden")
    else: p, h = AT_START[id]; appear(id, START, p, h, state="column" if id in COLUMN else "line")

def path_from(id, pts):
    out = [last(id)] + [tuple(p) for p in pts]
    return [p for i, p in enumerate(out) if i == 0 or math.dist(p, out[i - 1]) > 5]
def mv(id, t0, t1, *pts, h=None, state="line", moving="column", **kw):  # from where it stands at t0 to the last point at t1, times spread by distance
    pts = path_from(id, pts)
    if len(pts) < 2: return stand(id, t1, state=state, **({"h": h} if h is not None else {}), **kw)
    d = [0]
    for a, b in zip(pts, pts[1:]): d.append(d[-1] + math.dist(a, b))
    ks = [K(t0, pts[0], h=heading(pts[0], pts[1]), state=moving)]
    for i in range(1, len(pts) - 1): ks.append(K(fmt(sec(t0) + (sec(t1) - sec(t0)) * d[i] / d[-1]), pts[i], h=heading(pts[i], pts[i + 1])))
    ks.append(K(t1, pts[-1], h=heading(pts[-2], pts[-1]) if h is None else h, state=state, **kw))
    keys(id, ks)
def stand(id, t, **kw): keys(id, [K(t, last(id), **kw)])
def fight(id, t0, t1, strength=None, h=None, after="line"):  # firing from t0 to t1 where it stands, down to `strength`
    stand(id, t0, state="firing", **({"h": h} if h is not None else {})); stand(id, t1, state=after, **({"strength": strength} if strength else {}))
def show(id, t, p, h, state="column"): keys(id, [K(t, p, h=h, state=state)])
def hide(id, t): stand(id, t, state="hidden")
def rail(p, d=0):  # the point on the railroad nearest p, moved d metres off it toward the Union side (negative: into the wood behind)
    best = None
    for a, b in zip(RAILROAD, RAILROAD[1:]):
        dx, dy = b[0] - a[0], b[1] - a[1]; t = max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / (dx * dx + dy * dy)))
        q = (a[0] + t * dx, a[1] + t * dy); L = math.hypot(dx, dy); n = (dy / L, -dx / L) if dy / L > 0 or (dy == 0 and -dx > 0) else (-dy / L, dx / L)
        n = n if n[0] > 0 else (-n[0], -n[1])
        if best is None or math.dist(p, q) < best[0]: best = (math.dist(p, q), (q[0] + d * n[0], q[1] + d * n[1]))
    return best[1]
CUT = (-737, -909)  # where the railroad crosses Deep Run on this map: the note's (-807, -745) is +-100 m, and Deep Run's line runs 180 m from it
UPPER_E, UPPER_W = UPPER_BRIDGES[0][1], UPPER_BRIDGES[0][0]
MID_E, MID_W = MIDDLE_BRIDGE[1], MIDDLE_BRIDGE[0]
FRANKLIN_E, FRANKLIN_W = FRANKLIN_BRIDGES[1][1], FRANKLIN_BRIDGES[1][0]
OFF_FRANKLIN = (650, -200)  # the plain below the bridgehead, clear of the river's bend
TO_MIDDLE = [(-200, 3000), (-300, 2400), MID_E, MID_W, (-800, 2350)]  # from the Phillips house down the Stafford bank to the bridge at the lower town
TO_UPPER = [(-700, 3700), UPPER_E, UPPER_W, (-1250, 3420)]

# ---- the south end: Prospect Hill (the note's 3.2) ----
# Half past eight: Meade's division goes down the river 700 or 800 yards in the fog, turns sharp right over the Bowling
# Green road, and between nine and ten forms on the rise beyond it: the First Brigade in line, the Second 300 paces
# behind, the Third by the flank on the left, the batteries between the first two lines.
ROUTE = [(1700, -1400), (1750, -2050), P['meade_crossing']]
mv("sinclair", "08:30", "08:52", *ROUTE, state="column")  # over the Bowling Green road at 08:52, formed by 09:15 (reconstructed)
mv("sinclair", "08:52", "09:15", (1150, -2100), h=225)
mv("magilton", "08:35", "09:40", *ROUTE, (1320, -1880), h=225)
mv("fjackson", "08:40", "09:50", *ROUTE, (1340, -2260), h=225, state="column")
mv("meade_guns", "08:45", "09:55", *ROUTE, (1230, -2010), h=225)
# Nine: Gibbon advances on Meade's right and lies down halfway over the field, Taylor in front, Lyle second, Root third.
mv("taylor", "09:00", "09:40", (450, -1600), h=225, moving="line")
mv("lyle", "09:00", "09:40", (556, -1494), h=225, moving="line")
mv("root", "09:00", "09:40", (662, -1388), h=225, moving="line")
mv("gibbon_guns", "09:00", "09:30", (700, -1740), h=225)
# About ten the fog lifts and Pelham opens with two guns from the road junction on Meade's left and rear. The Third
# Brigade faces left; Meade's guns turn on him. He goes about eleven, his ammunition low.
mv("pelham", "09:40", "10:00", P['pelham_junction'], h=300)
stand("pelham", "10:02", state="firing"); stand("pelham", "11:00", state="line"); mv("pelham", "11:01", "11:25", (1950, -3400), h=20)
stand("fjackson", "10:05", state="line", h=120)
fight("meade_guns", "10:05", "11:00", h=120)
# Doubleday deploys to the left and pushes south half a mile: Rogers on the road, the Iron Brigade by the river.
mv("rogers", "10:15", "11:35", (1500, -1700), (1800, -2560), h=180)
mv("phelps", "10:20", "11:35", (1700, -1700), (2050, -2470), h=180)
mv("gavin", "10:25", "11:40", (1850, -1700), (2300, -2390), h=180)
mv("meredith", "10:30", "11:45", (1950, -1650), (2200, -2200), (2650, -2290), h=180)
mv("doubleday_guns", "10:40", "11:40", (1850, -1750), (1950, -2250), h=180)
# Bernard's cabins: the Union guns turn on the twelve advanced guns, which go back about eleven.
fight("brock_guns", "10:30", "11:00", 280)
mv("brock_guns", "11:01", "11:25", (-500, -1750), (-700, -2050), h=45)
fight("cabins_guns", "10:30", "12:00", 215)
# About eleven Walker's fourteen guns open on Prospect Hill; the line lies down 600 yards short of the railroad for two
# hours, the First and Third Brigades side by side, while the guns fight it out. By noon the enemy's guns are silent.
fight("walker_guns", "11:03", "11:34", 330, h=40)
fight("meade_guns", "11:00", "12:30", 385, h=225)
mv("sinclair", "11:00", "11:14", (1000, -2210), h=225, moving="line")
mv("fjackson", "11:05", "11:35", (1380, -2500), h=225)
# Birney crosses the lower bridges from half past ten; his head reaches the field at half past eleven. Ward forms behind
# Meade's guns on the right, Berry on the left, and his batteries come up beside Meade's.
mv("ward", "10:30", "11:45", FRANKLIN_E, FRANKLIN_W, OFF_FRANKLIN, (1150, -1620), h=225)
mv("ward3", "10:35", "11:50", FRANKLIN_E, FRANKLIN_W, OFF_FRANKLIN, (1250, -1560), h=225)
mv("birney_guns", "10:40", "12:00", FRANKLIN_E, FRANKLIN_W, OFF_FRANKLIN, (1020, -1800), h=225)
mv("berry", "10:45", "12:05", FRANKLIN_E, FRANKLIN_W, OFF_FRANKLIN, (1440, -2010), h=225)
# One o'clock: Meade's assault. The First Brigade crosses the open ground into the tongue of wood, through the gap,
# obliques right onto Lane's flank, then goes over the crest and the military road into Gregg's brigade. The Third and
# part of the Second turn left on Archer; Feger Jackson is killed in front of him.
mv("sinclair", "13:00", "13:03", (844, -2399), state="charge", moving="charge")  # the tongue of wood's edge
mv("sinclair", "13:03", "13:05:30", rail((684, -2583)), state="charge", moving="charge")  # the railroad in the gap
mv("sinclair", "13:05:30", "13:12", (250, -2250), h=300, state="firing", moving="charge")
mv("sinclair", "13:30", "13:38", (170, -2700), h=230, state="firing", moving="charge")
mv("fjackson", "13:00", "13:15", rail((800, -2650)), h=240, state="charge", moving="charge")
mv("fjackson", "13:15", "13:22", (650, -2780), h=180, state="firing", moving="charge")
mv("magilton", "13:05", "13:20", rail((550, -2420)), h=250, state="charge", moving="charge")
mv("magilton", "13:20", "13:26", (420, -2620), h=220, state="firing", moving="charge")
fight("lane", "13:06", "13:28", 1450, h=45)
mv("lane", "13:28", "13:35", rail((15, -1955), -100), h=45, state="line", moving="retreat")
fight("archer", "13:12", "13:50", 1483)
fight("gregg", "13:35", "13:52", 1537)
# Gibbon goes forward on Meade's right at one: Taylor to a short way from the wood, its left in confusion, Lyle within
# 50 yards of it; at a quarter to two Root charges over the railroad into the wood on Lane's front.
mv("taylor", "13:00", "13:15", rail((250, -2100), 110), h=225, state="firing", moving="line")
mv("lyle", "13:00", "13:15", rail((60, -1900), 50), h=225, state="firing", moving="line")
mv("root", "13:45", "13:58", rail((25, -1965), -60), h=225, state="firing", moving="charge")
# Half past one: Early's counter-attack. Atkinson straight at the gap, J. A. Walker on his left at the double, Hoke on his
# right to Archer's relief, Hays behind; Brockenbrough's 47th and 22nd come across behind Archer.
for id, t0, p, h in (("jwalker", "09:20", (150, -3150), 40), ("atkinson", "09:30", (450, -3400), 40), ("hoke", "09:40", (520, -3780), 40), ("hays", "09:50", (760, -3640), 40),
                     ("latimer", "09:55", (600, -3600), 40)):
    show(id, t0, (955, -4440), 0); mv(id, plus(t0, 1), plus(t0, 20), P['hamilton'], p, h=h)
mv("atkinson", "13:30", "13:42", (480, -2800), rail((600, -2450)), h=40, state="charge", moving="charge")
mv("jwalker", "13:32", "14:00", (200, -2850), rail((420, -2300)), h=40, state="firing", moving="charge")
mv("hoke", "13:35", "13:58", (760, -2960), h=40)
mv("hays", "13:40", "14:05", (450, -3000), h=40)
mv("brock_b", "13:30", "13:45", (720, -2950), rail((650, -2500)), h=40, moving="charge", state="charge")
# Meade's men, nearly half down, go back over the railroad. Atkinson's Georgians and the two Virginia units follow
# them across the open ground to within a few yards of Birney's guns.
for id, mid, back, t0 in (("sinclair", rail((600, -2440), 60), (1050, -1950), "13:45"), ("magilton", rail((520, -2400), 60), (1150, -1850), "13:46"), ("fjackson", rail((800, -2650), 60), (1250, -2150), "13:40")):
    mv(id, t0, "14:12", mid, back, h=45, state="retreat", moving="retreat")
stand("sinclair", "14:12", strength=982); stand("magilton", "14:12", strength=760); stand("fjackson", "14:12", strength=988)
mv("atkinson", "13:42", "13:50", (980, -1860), h=40, state="firing", moving="charge")
mv("brock_b", "13:56", "14:10", (1140, -2130), h=40, state="firing", moving="charge")
fight("birney_guns", "13:50", "14:25", 280)
fight("meade_guns", "13:55", "14:25", 375)
fight("berry", "14:00", "14:20", 2250, h=270)
# Ward takes three regiments, 800 men, through Meade's broken ones to the railroad's ditch and loses over 300 of them in
# five minutes. Robinson's brigade, over the river about one, comes up at the run and drives the Georgians back.
mv("ward3", "13:50", "14:04", rail((380, -2260), 25), h=225, state="firing", moving="charge")
stand("ward3", "14:09", strength=490); mv("ward3", "14:10", "14:28", (1250, -1560), h=225, moving="retreat")
mv("robinson", "12:50", "13:05", FRANKLIN_E, FRANKLIN_W, h=200, state="column")
mv("robinson", "13:06", "13:20", OFF_FRANKLIN, h=225, state="column")
mv("robinson", "13:40", "14:11", (1150, -1650), h=225, state="column")
mv("robinson", "14:11", "14:15", (1120, -1880), h=225, state="charge", moving="charge")
mv("robinson", "14:15", "14:28", (760, -2260), h=225, state="firing", moving="charge")
mv("atkinson", "14:16", "14:34", rail((600, -2450)), (350, -2800), h=40, state="line", moving="retreat", strength=1310)
mv("brock_b", "14:12", "14:40", (900, -2700), (1080, -3330), h=40, moving="retreat")
mv("robinson", "14:30", "14:55", (1050, -1900), h=225, strength=2200)
# Hoke takes Archer's place when Archer's cartridges are gone and goes on to the railroad; J. A. Walker stops on the railroad in the gap.
mv("archer", "13:58", "14:10", (620, -3050), h=40, moving="retreat")
mv("hoke", "14:00", "14:20", rail((780, -2830), -10), h=40, state="firing", moving="charge")
stand("hoke", "14:50", state="line", strength=1868)
fight("jwalker", "14:00", "14:30", 1743)
# Thomas's Georgians come down from the military road and, with Lane's 7th and part of the 18th, drive Root out.
mv("thomas", "13:45", "14:00", rail((-60, -1900), -30), h=45, state="firing", moving="charge")
mv("lane", "13:50", "14:02", rail((15, -1955), -20), h=45, state="firing", moving="charge")
mv("root", "14:02", "14:20", rail((150, -1950), 300), h=225, state="line", moving="retreat", strength=922)
stand("thomas", "14:20", state="line"); stand("lane", "14:20", state="line", strength=1365)
# About half past two Gibbon is wounded and his division goes back to the Bowling Green road. Meade re-forms beyond it
# and goes back to the Smithfield ravine. Sickles's division comes up in Gibbon's place.
mv("taylor", "14:30", "14:55", (820, -900), h=225, moving="retreat", strength=915)
mv("lyle", "14:30", "14:55", (980, -1060), h=225, moving="retreat", strength=915)
mv("root", "14:30", "14:55", (1120, -1200), h=225)
mv("gibbon_guns", "14:35", "15:00", (700, -1250), h=225)
for id, p, t1 in (("sinclair", (1600, -1450), "14:24:30"), ("magilton", (1750, -1400), "14:26"), ("fjackson", (1900, -1500), "14:28")):
    mv(id, "14:13", t1, P['meade_crossing'], p, h=200)
for id, p, t0 in (("carr", (550, -1150), "13:00"), ("ghall", (725, -1350), "13:08"), ("revere", (900, -1550), "13:16")):
    mv(id, t0, plus(t0, 15), FRANKLIN_E, FRANKLIN_W, h=200, state="column"); mv(id, plus(t0, 16), "14:45", OFF_FRANKLIN, p, h=225)
# Burns's division guards Franklin's bridges in the afternoon.
for id, p, t0 in (("poe", (250, 520), "11:15"), ("christ", (430, 330), "11:20"), ("leasure", (120, 700), "11:25")):
    mv(id, t0, plus(t0, 40), p, h=240)
# About three, at Deep Run: Brooks sends the 4th New Jersey, with the 15th, to the railroad cut where it crosses the run.
# Law's 57th and 54th North Carolina come out of the wood behind Latimer's guns, drive them off, go on to within 300
# yards of the Bowling Green road, are taken in flank from the wood along the run and come back to the railroad.
mv("cabins_guns", "14:40", "15:00", (-650, -2150), h=45)
mv("latimer", "14:20", "14:55", P['cabins'], h=45)
mv("law_nc", "14:20", "14:50", (-800, -1300), h=30)
mv("torbert_nj", "15:00", "15:07", CUT, h=220, state="firing", moving="charge")
mv("law_nc", "15:09", "15:14", rail(CUT, -10), h=30, state="charge", moving="charge")
mv("torbert_nj", "15:14:30", "15:34", (-450, -330), h=220, moving="retreat", strength=470)
stand("torbert", "15:40", strength=1870)
mv("law_nc", "15:14:30", "15:20:30", (-289, -572), h=45, state="firing", moving="charge")
mv("law_nc", "15:23", "15:40", rail(CUT, -20), h=45, state="line", moving="retreat", strength=520)
# Late in the afternoon Newton's division marches from the bridges to the left, shelled but not engaged.
for id, p, t0 in (("cochrane", (1250, -1300), "15:30"), ("devens", (1400, -1500), "15:35"), ("rowley", (1100, -1450), "15:40")):
    mv(id, t0, plus(t0, 45), p, h=225)
# Half past four: Jackson's cannonade, more than forty pieces with Pelham's fifteen on the plain, and the Union guns'
# answer. Jackson gives up his evening advance and Hill's order is countermanded at dusk.
show("pelham15", "15:40", P['hamilton'], 20); mv("pelham15", "15:41", "16:10", (1500, -3450), h=20)
for id in ("walker_guns", "pelham15", "latimer", "cabins_guns"): fight(id, "16:30", "17:25")
for id in ("doubleday_guns", "meade_guns", "birney_guns", "gibbon_guns", "derussy"): fight(id, "16:34", "17:25")

# ---- the north end: Marye's Heights (the note's 3.3) ----
# Brigades stopped before the wall stand at fixed places in two rows: (fraction of the way along the front from the
# ditch's north end, metres in front of it). The Stratton house is 0.61 along and 110 m out.
def go_in(id, t0, t1, via, f, d, strength=None, t_fire=None):  # in column from the town over a ditch bridge, then in line to its place before the wall, firing
    to = before_wall(f, d)
    if via:
        d1 = sum(math.dist(a, b) for a, b in zip([last(id)] + via, via)); d2 = math.dist(via[-1], to)
        tm = fmt(sec(t0) + (sec(t1) - sec(t0)) * d1 / (d1 + d2))
        mv(id, t0, tm, *via, h=heading(via[-1], to), state="line", moving="column"); t0 = plus(tm, 1)
    mv(id, t0, t1, to, h=FACE + 180, state="firing", moving="line")
    if strength: stand(id, t_fire or plus(t1, 20), strength=strength)
BY_TELEGRAPH = [P['telegraph_pa'], P['ditch_telegraph'], (-1250, 2380)]
BY_HANOVER = [P['hanover_pa'], P['ditch_hanover']]
# Half past eleven: French's skirmishers go out and lie down under a bank at the swale; Cooke goes up to the crest.
mv("skirm", "11:30", "11:52", *BY_HANOVER, before_wall(0.50, 210), h=FACE + 180, state="firing")
mv("cooke", "11:30", "11:45", (-2060, 2140), h=FACE)
# Noon: French. Kimball leaves Princess Anne Street a few minutes before twelve, crosses the ditch by the bridge near the
# depot, forms under the bluff beyond and goes up without firing; a fourth of the brigade falls. Andrews follows 150
# paces behind, Palmer twenty minutes later; both stop on the same line.
mv("kimball", "11:55", "12:03", *BY_TELEGRAPH[:2], state="column")  # over the ditch at 12:03, formed at 12:06, at the swale at 12:19 (reconstructed)
mv("kimball", "12:03", "12:06", BY_TELEGRAPH[2], h=heading(BY_TELEGRAPH[2], before_wall(0.55, 170)))
go_in("kimball", "12:07", "12:19", [], 0.55, 170, 1125, "12:45")
go_in("andrews", "12:08", "12:24", BY_TELEGRAPH, 0.70, 240, 950, "12:42")
go_in("palmer", "12:28", "13:00", BY_HANOVER, 0.36, 250, 1012)
fight("walton", "12:30", "16:00", 198)
fight("cobb", "12:12", "18:40", 1750)  # Couch has French engaged at 12:10
fight("cooke", "12:30", "17:30", 1650)
# Hancock, 200 paces between brigades: Zook from Caroline Street past the depot to within 60 yards; the Irish Brigade by
# the single bridge on Hanover Street; Caldwell to within 40 yards.
go_in("zook", "12:00", "12:40", [P['depot']] + BY_TELEGRAPH[1:], 0.57, 60, 1003, "13:15")
mv("meagher", "12:20", "12:44", (-996, 2865), *BY_HANOVER, state="column")  # at the single bridge at 12:44 (reconstructed)
go_in("meagher", "12:45", "12:50", [], 0.45, 125, 874, "13:30")
go_in("caldwell", "12:30", "12:52", [P['depot']] + BY_TELEGRAPH[1:], 0.80, 70, 993, "13:40")
# About one: Cobb is shot. Kershaw brings his regiments into the road and up to Marye's house; Ransom brings his own
# three regiments to within 100 yards of the crest and one to the crest.
mv("kershaw", "13:00", "13:27", (-2120, 1780), (-2000, 2080), ahead(on_line(FRONT, 0.80), FACE + 180, 15), h=FACE, state="firing")
stand("kershaw", "18:40", state="line", strength=1850)
mv("ransom", "13:00", "13:20", (-2160, 2250), h=FACE)
# 1.10: Howard. Owen deploys left of Hanover Street and goes to within 100 yards near the brick house; Hall to the right
# of the street, the only Union line north of it, with two of Sully's regiments on his right.
mv("owen", "12:20", "13:10", *BY_HANOVER)  # deploys at 1.10 by the ditch, then at the double to 100 yards by 13:15
go_in("owen", "13:10", "13:15", [], 0.66, 110, 1235, "13:50")
go_in("hall", "12:35", "13:25", BY_HANOVER, 0.12, 100, 500, "14:00")
go_in("sully", "12:45", "13:35", BY_HANOVER, 0.05, 230, 2107, "14:10")
# Sturgis on the left by the railroad: Ferrero from near the brick-kilns, across the railroad and the plain south of the
# Telegraph road, stopping well short of the wall; Nagle behind him from half past twelve.
mv("ferrero", "12:45", "13:05", P['kilns'], h=255)
go_in("ferrero", "13:17", "13:21", [], 0.98, 200, 1441, "14:30")
mv("nagle", "12:30", "13:00", (-1150, 2000), h=255)
go_in("nagle", "13:30", "14:00", [], 0.93, 310, 2178, "15:00")
fight("town_guns", "13:00", "16:00")
# Griffin crosses the bridge at the lower town about one; his head is in the city at two. About three Barnes goes in over
# Sturgis's ground, then Sweitzer from the brick-yard; little or nothing is gained.
for id, t0 in (("barnes", "12:55"), ("sweitzer", "13:05"), ("stockton", "13:15")):
    show(id, t0, TO_MIDDLE[1], 200); mv(id, plus(t0, 1), plus(t0, 40), *TO_MIDDLE[2:], h=240)
mv("barnes", "15:15", "15:30", P['kilns'], h=255)
go_in("barnes", "15:31", "15:36", [], 0.88, 150, 1859, "16:30")
mv("sweitzer", "15:20", "15:40", P['kilns'], h=255)
go_in("sweitzer", "15:41", "16:00", [], 0.76, 190, 1786, "16:45")
# Half past three: Hazard's six Napoleons go out Hanover Street over the ditch and unlimber within 150 yards of the wall.
mv("hazard", "15:30", "15:38", P['hanover_pa'], P['ditch_hanover'], state="column")
mv("hazard", "15:38", "15:41", before_wall(0.40, 140), h=FACE + 180, state="firing")
stand("hazard", "16:30", strength=134); mv("hazard", "16:31", "16:50", P['ditch_hanover'], P['hanover_pa'], h=FACE)
# Four to half past: French's division and Zook's brigade, out of cartridges, go back to the town; Hancock's others with them.
for id, t0, p in (("zook", "16:00", (-870, 2560)), ("andrews", "16:05", (-990, 2620)), ("kimball", "16:30", (-1040, 2730)), ("skirm", "16:30", (-1080, 2800)),
                  ("palmer", "16:15", (-950, 2530)), ("meagher", "16:10", (-880, 2760)), ("caldwell", "16:20", (-930, 2900))):
    mv(id, t0, plus(t0, 25), *BY_TELEGRAPH[::-1][:2], p, h=153, moving="retreat")
# The guns on the hill change: the Washington Artillery goes out and Alexander's nine gallop into the pits.
mv("walton", "16:00", "16:15", (-2450, 2250), h=FACE)
mv("alexander", "15:52", "16:00", (-1995, 2195), h=FACE, state="firing")
# Humphreys crosses the middle bridge from half past two and forms in a ravine across the Telegraph road. Half past four:
# Allabach goes 200 yards to the men lying down, then is got up to charge with the bayonet; at sunset Tyler charges over
# the same men in front of the brick house and breaks about 50 yards on.
for id, t0 in (("allabach", "14:30"), ("tyler", "14:40")):
    show(id, t0, TO_MIDDLE[1], 200); mv(id, plus(t0, 1), plus(t0, 40), *TO_MIDDLE[2:], h=240)
mv("allabach", "15:45", "16:05", (-1450, 2200), h=255)
mv("allabach", "16:31", "16:34", before_wall(0.62, 200), h=FACE + 180, moving="line")
mv("allabach", "16:36", "16:39", before_wall(0.62, 50), h=FACE + 180, state="firing", moving="charge")
mv("allabach", "16:43", "16:55", before_wall(0.62, 190), h=FACE + 180, moving="retreat", strength=1737)
mv("tyler", "15:55", "16:20", (-1400, 2280), h=255)
mv("tyler", "16:42", "16:49", before_wall(0.60, 260), h=FACE + 180, moving="line")
mv("tyler", "16:50", "16:53", before_wall(0.60, 50), h=FACE + 180, state="firing", moving="charge")
mv("tyler", "16:53:30", "17:10", (-1400, 2280), h=FACE + 180, moving="retreat", strength=1743)
# Just before sundown Stockton goes forward from the railroad, his left on a small white house, to about 500 yards from the enemy.
mv("stockton", "16:25", "16:50", P['depot'], (-1375, 2050), h=255, moving="line")
# About five, in the dark: Hawkins's brigade of Getty's division from the river bank below the town over the railroad
# cut, the slough and the canal cut, toward the south end of the wall (10 yards by Hawkins, 20 and 60 by his regiments); it breaks in about
# seven minutes. Harland follows to the foot of a steep hill behind the railroad and stops.
mv("hawkins", "16:40", "17:00", (-500, 1800), h=265)
mv("hawkins", "17:00", "17:08", (-1250, 1880), state="charge", moving="charge")
mv("hawkins", "17:08", "17:14", (-1780, 1935), h=FACE + 180, state="firing", moving="charge")
mv("hawkins", "17:21", "17:40", (-1250, 1880), h=FACE + 180, moving="retreat", strength=2557)
mv("harland", "16:45", "17:40", (-500, 1700), (-1180, 1870), h=FACE + 180)
# About two Pickett sends Kemper and Jenkins towards Marye's Hill; at dusk Nagle goes back; Ferrero after half past six.
mv("kemper", "14:00", "15:00", (-2350, 1850), h=FACE)
mv("jenkins", "14:05", "15:05", (-2500, 1650), h=FACE)
mv("nagle", "17:10", "17:35", (-1150, 2000), (-700, 1950), h=240, moving="retreat")
mv("ferrero", "18:30", "18:55", (-1150, 2050), (-760, 2080), h=240, moving="retreat")
# Whipple's division and Sykes's regulars come over the upper bridges in the afternoon; the regulars are placed on the
# south side of the town about a quarter past five.
for id, t0, p in (("piatt", "11:00", (-1300, 3300)), ("carroll", "11:10", (-1350, 3150))):
    show(id, t0, (0, 4400), 220); mv(id, plus(t0, 1), plus(t0, 50), *TO_UPPER, p, h=200)
for id, t0, p in (("buchanan", "14:00", (-900, 2150)), ("gandrews", "14:30", (-780, 2000)), ("warren", "15:00", (-1000, 2250))):
    show(id, t0, (0, 4400), 220); mv(id, plus(t0, 1), plus(t0, 80), *TO_UPPER, (-1300, 3100), h=153)
    mv(id, "16:40", "17:15", (-1150, 2700), p, h=255)

for id in KEYS:
    if sec(KEYS[id][-1]["t"]) < sec(END): keys(id, [K(END, last(id))])

# ---- assemble and check ----
def on_bridge(q): return any(math.dist(q, (a[0] + f / 20 * (b[0] - a[0]), a[1] + f / 20 * (b[1] - a[1]))) < 40 for a, b in BRIDGES for f in range(21))
def frontage(type, extra, state, men):  # the width sim.js shape() gives a unit's front, in metres
    if type == "artillery": return extra.get("guns", 1) * 14
    if state == "column": return 8
    if state == "rout": return max(10, men * 0.25)
    if state == "skirmish": return max(10, men * 2.5)
    return max(4, men / extra.get("ranks", 2) * (1.0 if type == "cavalry" else 0.7))
units, BAD = [], []
TOP = {"infantry": 6, "artillery": 8, "cavalry": 15}  # km/h, the fastest any leg may go; guns at the gallop for a short leg
for id, side, short, name, commander, type, strength, extra in OOB:
    ks, state, h = KEYS[id], None, None
    for a, b in zip(ks, ks[1:]):
        state = a.get("state", state)
        assert sec(b["t"]) > sec(a["t"]), (id, a["t"], b["t"])
        if state == "hidden": continue
        moved = (a["x"], a["y"]) != (b["x"], b["y"])
        if moved and sec(b["t"]) - sec(a["t"]) > 3 * 3600: BAD.append((id, a["t"], b["t"], "a march leg over three hours"))
        kmh = math.dist((a["x"], a["y"]), (b["x"], b["y"])) / (sec(b["t"]) - sec(a["t"])) * 3.6
        if kmh > TOP[type]: BAD.append((id, a["t"], b["t"], f"{kmh:.1f} km/h"))
        wade = [q for f in (i / 20 for i in range(1, 20)) if wet(q := (a["x"] + f * (b["x"] - a["x"]), a["y"] + f * (b["y"] - a["y"]))) and not on_bridge(q)]
        if wade: BAD.append((id, a["t"], b["t"], wade[0], "a leg through the water"))
    state, h, men = None, None, strength
    for k in ks:  # the centre and both ends of the front stay on land at every key
        state, h, men = k.get("state", state), k.get("h", h), k.get("strength", men)
        if state == "hidden": continue
        F = frontage(type, extra, state, men)
        for off in (0, -F / 2, F / 2):
            q = ahead((k["x"], k["y"]), (h + 90) % 360, off)
            if wet(q) and not on_bridge(q): BAD.append((id, k["t"], (k["x"], k["y"]), state, round(off), "afloat"))
            if max(map(abs, q)) >= HALF: BAD.append((id, k["t"], q, "off the map"))
    units.append(dict(id=id, side=side, name=name, short=short, commander=commander, type=type, strength=strength, keys=ks, **extra))
assert not BAD, "\n".join(map(str, BAD))

# ---- chapters: (time, title, text, camera centre, metres across, playback speed, when) ----
# `when` holds a clock time a report gives; without one the card gives the nearest hour. The reports' watches differ by
# up to 80 minutes on one event, so a disputed time is told as "about". The note read every report through a
# summariser, so no caption quotes one; each paraphrases the note.
CHAPTERS = [
    ("08:00", "Fog on the Rappahannock", "On the 11th Burnside's engineers spent the day trying to finish a bridge at the town under rifle fire from Barksdale's Mississippians in the houses, until men of the 7th Michigan crossed in pontoon boats about three; the bridge was done at sunset. The 12th went in marching over the bridges. Now six pontoon bridges carry the Army of the Potomac onto the plain and into the town, about 114,000 men engaged. Lee's army, 78,513 present for duty on the 10th, holds the heights behind them for six miles, from Taylor's Hill to Hamilton's Crossing. Burnside's order, written at five to six this morning and in Franklin's hands by a quarter to eight, is to send out at least a division to seize the heights near Captain Hamilton's; Franklin will send Meade's. Sumner's order, to seize the heights behind the town, reaches Couch at a quarter past eight. Whether the heights can be taken is the question the day will answer. A dense fog lies on the river plain.", (0, 0), 9000, 60, None),
    ("08:30", "Meade moves out", "Franklin sends one division, Meade's Pennsylvania Reserves, which Meade put at 4,500 men at the very most. At half past eight it crosses the Smithfield ravine in the fog, goes down the river 700 or 800 yards, turns sharp right and crosses the Bowling Green road, its men pulling down the hedges and bridging the drains. At nine Gibbon's division advances on its right and lies down halfway over the field, Taylor's brigade in front. Between nine and ten Meade forms his column of attack on the rise beyond the road: Sinclair's brigade in line facing the railroad, Magilton's 300 paces behind, Feger Jackson's by the flank on the left, the batteries between the first two lines.", (1450, -1700), 2000, 60, "8:30 AM"),
    ("10:00", "Pelham's gun", "About ten the fog lifts. Pelham, with two guns of the horse artillery at the junction of the Bowling Green road and the road to Hamilton's, opens on Meade's left and rear. His Blakely rifle is soon disabled and he fights on with one Napoleon. Feger Jackson's brigade faces left, two sides of a square with Sinclair's, and Simpson's, Cooper's and Ransom's batteries turn on him. He holds up the division for the better part of an hour, until his ammunition runs low. Doubleday's division deploys on the left, Rogers's brigade on the Bowling Green road and the Iron Brigade between the road and the river, and pushes south about half a mile.", (1600, -2350), 1300, 60, "about 10 AM"),
    ("11:00", "The guns on Prospect Hill", "About eleven Meade's line moves toward the railroad, and Walker's fourteen guns on Prospect Hill open on it at less than 800 yards. It lies down about 600 yards short of its objective, and stays there for almost two hours while the guns fight it out. Cooper's, Amsden's and Ransom's batteries fire on the hill for about half an hour and blow up two limbers or caissons there; by noon the Confederate guns are silent. In front of Bernard's cabins Wooding's and Caskie's rifles are disabled, and the twelve guns beyond the railroad are withdrawn. Between Archer's brigade and Lane's a tongue of boggy wood runs out over the railroad, and A. P. Hill has left about 600 yards of it unheld. Birney's division crosses the lower bridges and forms behind Meade's guns.", (850, -2750), 1400, 60, "about 11 AM"),
    ("12:00", "French leaves the town", "In the town Couch had Sumner's order at a quarter past eight to seize the heights behind it, and the fog lifted there about ten. French's skirmishers went out about half past eleven and lay down under a bank at the swale. A few minutes before twelve Kimball's brigade leaves Princess Anne Street, files over the canal ditch, 15 feet wide, by the bridge near the depot, forms under a low bluff with its right on Hanover Street and its left on the Telegraph road, and goes up over mud and fences without firing. The Washington Artillery opens on it about half past twelve, with Cobb's Georgians in the Sunken Road and Cooke's North Carolinians on the crest. A fourth of the brigade falls and Kimball is hit; it stops at the swale, the wall 150 yards beyond. Andrews's and Palmer's brigades follow and stop on the same line. North of Hanover Street the 24th North Carolina holds a ditch on Cobb's left; here Cobb's line is drawn on over it.", (-1450, 2450), 1000, 30, "noon"),
    ("12:30", "Hancock: Zook, the Irish Brigade, Caldwell", "Hancock's division follows French, its brigades 200 paces apart. Zook's goes first, from Caroline Street past the depot and over the crest nearest the enemy; his dead are later found within 25 paces of the wall, and the 53rd Pennsylvania and 57th New York hold houses within 60 yards of it. The Irish Brigade comes next: its right waits about half an hour under fire while the rest cross a single bridge over the ditch, then the line goes over two fences to the third. Then Caldwell's brigade, whose men get within 40 yards; Caldwell is wounded. At one Couch orders Hancock and French to storm the wall. Hancock took in 5,006 men and lost 2,013, by his own report.", (-1700, 2350), 800, 30, "about 12:30 PM"),
    ("13:00", "Meade goes through", "About one, by most reports, Meade's division goes in. Sinclair's brigade crosses the open ground into the tongue of wood, drives the skirmishers back to the railroad and goes up the slope through the gap, then obliques right onto Lane's flank; his 37th and 28th North Carolina fight at 150 yards until their cartridges are gone, and fall back. Feger Jackson's brigade and part of Magilton's turn left on Archer, whose 19th Georgia and 14th Tennessee give way; the 7th Reserves take the 19th Georgia's flag. Feger Jackson is killed in front of Archer's line. The leading regiments cross the crest and the military road and strike Gregg's brigade; Orr's Rifles break and Gregg is mortally wounded. On Meade's right Gibbon's brigades go forward toward the wood.", (500, -2500), 1000, 10, "about 1 PM"),
    ("13:10", "Howard, and Sturgis by the railroad", "At Marye's Heights Howard's division deploys at ten past one. Owen's brigade goes in left of Hanover Street over a ploughed field, at the double, to within 100 yards of the wall near a small brick house, drawn here as the Stratton house. Hall's brigade, under 800 men after the street fight of the 11th, deploys right of the street, the only Union line north of it, with two of Sully's regiments on its right. On the left, by the railroad, Sturgis's division has gone in between noon and one by its regiments' watches: Ferrero's brigade forms near the brick-kilns and crosses the plain south of the Telegraph road, stopping well short of the wall, where it stays under fire six and a half hours; Nagle's follows. About one Cobb is shot in the Sunken Road. Kershaw brings his South Carolinians into the road and up to Marye's house and takes command there. Cooke is wounded, and Ransom brings his own regiments up to the crest. In the road the men stand four deep.", (-1720, 2250), 900, 20, "1:10 PM"),
    ("13:30", "Root's charge and Early's counter-attack", "Archer's call for help reached Early about noon. About half past one Early's division counter-attacks: Atkinson's Georgians straight at the gap, J. A. Walker's brigade on their left at the double, Hoke's on their right to Archer's relief, Hays's behind, and Brockenbrough's 47th Virginia and 22nd Battalion across from the right. At a quarter to two Root's brigade charges on Gibbon's front, crosses the railroad and enters the wood on Lane's front; Thomas's Georgians come down from the military road and, with Lane's 7th and part of the 18th North Carolina, drive it out. Meade's men, nearly half of them down, go back over the railroad, and the Georgians and Virginians follow them across the open ground to within 30 yards of Birney's guns. J. A. Walker stops on the railroad in the gap; Hoke takes Archer's place when Archer's cartridges run out.", (650, -2450), 1200, 30, "about 1:30 PM"),
    ("14:00", "Birney holds the road", "Ward takes three of his regiments, the 38th and 40th New York and the 4th Maine, 800 men, through Meade's broken regiments to the railroad's ditch, and loses over 300 of them in less than five minutes. Berry's brigade and the canister of the batteries stop the Georgians. Robinson's brigade, over the river about one, comes up at the run; its 114th and 63rd Pennsylvania charge and drive them back to their works, taking a colonel and 60 men. Atkinson is wounded and taken. About half past two Gibbon is wounded and his division goes back to the Bowling Green road; Meade re-forms beyond it and goes back to the Smithfield ravine, and Sickles's division comes up in Gibbon's place. Meade's division has lost 1,770 men, about 40 per cent, by his report, and Gibbon's 1,249. The Sixth Corps, on the plain to the right, has not moved. At the south end the heights are not taken.", (900, -2050), 1200, 30, None),
    ("15:00", "Deep Run", "About three Brooks sends the 4th New Jersey of Torbert's brigade, about 300 rifles, with the 15th beside it, to take the railroad cut where the line crosses the deep ravine of Deep Run. They take it and about 25 prisoners, of a Georgia and a North Carolina regiment, and six companies of the 23rd follow. Law sends the 57th and 54th North Carolina out of the wood behind Latimer's guns. The 57th drives them off the railroad and goes on to within 300 yards of the Bowling Green road, is taken in flank from the wood along the run, and comes back to the railroad.", (-600, -750), 1100, 30, "about 3 PM"),
    ("15:30", "Griffin, and Hazard's guns", "McLaws timed one repulse at a quarter to three, and the attacks came, he wrote, no more than fifteen minutes apart. Griffin's division crossed the bridge at the lower town about one. About three it goes in over Sturgis's ground, Barnes's brigade first, then Sweitzer's from the brick-yard, and gains little or nothing. About half past three Hazard's battery, six Napoleons, goes out Hanover Street over the ditch bridge and unlimbers within 150 yards of the wall; it loses 16 men and 15 horses. At twenty to four Alexander is ordered to relieve the Washington Artillery on Marye's Hill, and his nine guns gallop into its pits under heavy fire. The reports put the change anywhere from four o'clock to sunset.", (-1700, 2250), 900, 30, "about 3:30 PM"),
    ("16:30", "Humphreys at sunset", "Humphreys's division, about 4,500 strong, was ordered across from the Phillips house at half past two and forms in a ravine across the Telegraph road. About half past four Allabach's brigade goes some 200 yards to the men lying down, lies down too, and is then got up to charge with the bayonet; it gets within about 50 yards of the wall, and at one point, Allabach said, within 12 paces. The sun sets at twenty to five. In the dusk Tyler's brigade, 2,199 men, charges over the same men in front of the brick house and breaks about 50 yards on; McLaws and Kershaw both saw the strongest column come out of the ravine about five. Just before sundown Stockton's brigade goes forward from the railroad to about 500 yards from the enemy. French's division and Zook's brigade, out of cartridges, went back to the town between four and half past.", (-1700, 2250), 800, 30, "4:30 PM"),
    ("17:00", "Getty in the dark, and the day's end", "About five, in the dark, Getty's division goes in on the left. Hawkins's brigade goes from the river bank below the town over the railroad, halts in the railroad cut, crosses a deep mud slough and the canal cut, and nears the south end of the wall. Hawkins said its left got within about 10 yards; his regiments say 20 and 60. Fire from the front and left breaks it in about seven minutes. Harland's brigade follows to the foot of the hill behind the railroad and stops. At the south end, Jackson's cannonade of half past four, more than forty guns with Pelham's fifteen on the plain, was answered and his evening advance given up, and A. P. Hill's order to advance was countermanded at dusk. The firing dies between six and seven. Burnside's army lost 12,653 men from the 11th to the 15th, nearly all of them today; Lee's lost 5,377. Meade's division, which went through the gap and over the military road, is back at the Smithfield ravine it crossed in the morning fog. Seven Union divisions made fourteen charges at the wall, and none of them reached it. Lee holds the heights from Marye's Heights to Prospect Hill, and the wounded lie out through a freezing night.", (-1500, 1950), 1100, 30, "about 5 PM"),
]
# Each chapter as the narrator speaks it (docs/specs/narration.md, Period scripts): a spoken documentary story in the
# grave, unhurried voice of a Civil War veteran speaking from memory, grounded in the battle's record without reciting
# every brigade roster or footnote from `text`.
# Chapters whose line waits for the line before to end, so it is not cut off (docs/specs/narration.md, The line and
# its chapter). Their title and caption wait with it; the map does not.
JOINED = set()
# Chapters whose script is cut to fit its time on screen; it may leave facts out, never add one.
BRIEF = set()

NARRATION = {
    "Fog on the Rappahannock": "On the eleventh of December, Burnside's engineers bridged the Rappahannock at Fredericksburg under rifle fire from the houses. Now six pontoon bridges had carried the Army of the Potomac onto the plain and into the town. Lee's army held the heights behind them for six miles. Burnside's orders were to seize those heights, at the south end and behind the town. A dense fog lay on the river plain.",
    "Meade moves out": "At the south end, Franklin sent one division: Meade's Pennsylvania Reserves, four thousand five hundred men at the very most. At half past eight it moved off in the fog, its men pulling down hedges and bridging drains as they crossed the Bowling Green road. Gibbon's division came up on its right. Between nine and ten, Meade formed his column of attack, facing the railroad and the wooded ridge beyond it.",
    "Pelham's gun": "About ten, the fog lifted. From the road junction on Meade's left, Pelham opened on the column's flank and rear with two guns of the horse artillery. One was soon disabled, and he fought on with the other. Three Union batteries turned on him, and he held up Meade's whole division for the better part of an hour, until his ammunition ran low.",
    "The guns on Prospect Hill": "About eleven, Meade's line moved toward the railroad, and Walker's fourteen guns on Prospect Hill opened on it at less than eight hundred yards. The men lay down, and stayed there almost two hours while the guns fought it out. By noon the Confederate guns were silent. Ahead of Meade, between Archer's brigade and Lane's, a tongue of boggy wood ran out over the railroad, and A. P. Hill had left about six hundred yards of it unheld.",
    "French leaves the town": "Behind the town, the ground rose to Marye's Heights. At its foot ran a sunken road behind a wall, and in that road stood Cobb's Georgians, with the Washington Artillery on the crest above them. A few minutes before twelve, Kimball's brigade filed out of the town over a canal ditch fifteen feet wide, by a bridge, formed under a low bluff, and went up over mud and fences without firing. A fourth of the brigade fell, and Kimball was hit. It stopped at a swale a hundred and fifty yards short of the wall. The brigades behind it stopped on the same line.",
    "Hancock: Zook, the Irish Brigade, Caldwell": "Hancock's division followed, its brigades two hundred paces apart. Zook's went first; his dead were later found within twenty-five paces of the wall. Then came the Irish Brigade, which waited under fire while its men crossed a single bridge over the ditch, and then a third brigade, whose men got within forty yards. Hancock took in five thousand and six men, and lost two thousand and thirteen.",
    "Meade goes through": "About one, at the south end, Meade's division went in. Its leading brigade crossed the open ground into the boggy wood that no one held, came up the slope through the gap, and turned on the flank of the line. On its left, Archer's line gave way. The leading regiments crossed the crest and the military road and struck Gregg's brigade, and Gregg was mortally wounded. Meade's men were through.",
    "Howard, and Sturgis by the railroad": "At Marye's Heights, the brigades kept coming. Howard's division went in at ten past one, one brigade at the double to within a hundred yards of the wall. Sturgis's division went in by the railroad, and Ferrero's brigade stopped well short of the wall and stayed under fire for six and a half hours. About one, Cobb was shot in the Sunken Road. Kershaw brought his South Carolinians down into the road and took command. There the men now stood four deep.",
    "Root's charge and Early's counter-attack": "Archer had called for help. About half past one, Early's division came down in counter-attack, Atkinson's Georgians straight at the gap. Meade's men, nearly half of them down, went back over the railroad, and the Georgians and Virginians followed them across the open ground to within thirty yards of Birney's guns.",
    "Birney holds the road": "There Birney's division met them. Three regiments went through Meade's broken ranks to the railroad ditch, and lost over three hundred of their eight hundred men in less than five minutes. The canister of the batteries, and Robinson's brigade coming up at the run, drove the Georgians back to their works. By half past two, Meade was back at the Smithfield ravine, and Gibbon's division had fallen back to the Bowling Green road. The Sixth Corps, on the plain to the right, had not moved. At the south end, the heights were not taken.",
    "Deep Run": "In the centre, about three, two New Jersey regiments took the railroad cut where it crossed the ravine of Deep Run. The Fifty-seventh North Carolina came out of the wood and drove them off, went on toward the Bowling Green road, was taken in flank from the wood along the run, and came back to the railroad.",
    "Griffin, and Hazard's guns": "At the wall, McLaws wrote, the attacks came no more than fifteen minutes apart. About three, Griffin's division went in over the same ground, and gained little or nothing. About half past three, Hazard's battery of six Napoleons went out over the ditch bridge and unlimbered within a hundred and fifty yards of the wall. It lost sixteen men and fifteen horses. On the crest, Alexander's guns galloped in under heavy fire to relieve the Washington Artillery.",
    "Humphreys at sunset": "About half past four, Humphreys's division went in. Allabach's brigade went forward to the men lying in front of the wall, lay down with them, and was then got up to charge with the bayonet. It got within about fifty yards. The sun set at twenty to five. In the dusk, Tyler's brigade charged over the same men, and broke about fifty yards on.",
    "Getty in the dark, and the day's end": "About five, in the dark, Getty's division went in on the left. Hawkins's brigade crossed a deep mud slough and the canal cut and came near the south end of the wall, before fire from the front and left broke it in about seven minutes. At the south end, Jackson gave up his evening advance. The firing died between six and seven. Seven Union divisions had made fourteen charges at the wall, and none of them reached it. Meade's division, which had gone through the gap, was back at the ravine it had crossed in the morning fog. And through a freezing night, the wounded lay out on the field.",
}
assert set(NARRATION) == {c[1] for c in CHAPTERS}, "every chapter has a narration script, and no script lacks a chapter"
# Cues (ADR-0038): words of a chapter's line tied to the moment of the action they name, a sound, or both, in the order
# they are spoken. `at` is the words, and the cue's moment is the first of them. `t` is the time of the action, a key of
# `unit` above: while the line is read, the clock follows the voice to it. `sound` says what is heard, and `take` is the
# library take that stands in for it until Dave auditions it. Moved to the narrator's order, all reconstructed (see
# sources): Meade's crossing of the road and his forming; Pelham's first shot; Walker's guns, 11:03 to 11:34; Kimball's,
# Andrews's and Hancock's brigades' legs and Cobb's first fire at 12:12; the steps of Meade's assault and of Early's
# counter-attack; Owen's, Ferrero's and Kershaw's legs; Ward's, Robinson's and Meade's retreat to the ravine by 14:24;
# Deep Run's legs; Barnes's and Hazard's legs and Alexander's relief at four; Allabach's and Tyler's charges; Hawkins's
# legs; and the end of Jackson's cannonade at 17:25.
def cue(at_, t=None, unit=None, state=None, sound=None, take=None, shift=None):
    c = dict(at=at_, t=t, unit=unit, state=state, sound=sound, take=take, shift=shift)
    return {k: v for k, v in c.items() if v is not None}
CUES = {
    "Meade moves out": [cue("At half past eight", "08:30", "sinclair", "column"), cue("crossed the Bowling Green road", "08:52", "sinclair", "column"),
                        cue("Gibbon's division came up", "09:00", "taylor", "line"), cue("Meade formed his column", "09:15", "sinclair", "line")],
    "Pelham's gun": [cue("Pelham opened", "10:02", "pelham", "firing", sound="two guns of the horse artillery opening", take="percussion/gun-4.m4a"),
                     cue("Three Union batteries turned on him", "10:05", "meade_guns", "firing", sound="three batteries answering", take="percussion/gun-2.m4a")],
    "The guns on Prospect Hill": [cue("Meade's line moved", "11:00", "sinclair", "line"),
                                  cue("opened on it", "11:03", "walker_guns", "firing", sound="fourteen guns opening at eight hundred yards", take="percussion/gun-6.m4a"),
                                  cue("The men lay down", "11:14", "sinclair", "line"),
                                  cue("the guns fought it out", sound="an artillery duel, far off", take="percussion/heavy-1.m4a"),
                                  cue("By noon the Confederate guns were silent", "11:34", "walker_guns", "line")],
    "French leaves the town": [cue("over a canal ditch", "12:03", "kimball", "column"), cue("formed under a low bluff", "12:06", "kimball", "line"),
                               cue("went up over mud and fences", "12:07", "kimball", "line"),
                               cue("A fourth of the brigade fell", "12:12", "cobb", "firing", sound="the Georgians' volleys from the Sunken Road", take="percussion/volley-6.m4a"),
                               cue("It stopped at a swale", "12:19", "kimball", "firing"), cue("The brigades behind it stopped", "12:24", "andrews", "firing")],
    "Hancock: Zook, the Irish Brigade, Caldwell": [cue("within twenty-five paces", "12:40", "zook", "firing"),
                                                   cue("waited under fire", unit="meagher", sound="rifle-musket fire from the wall", take="percussion/volley-5.m4a"),
                                                   cue("crossed a single bridge", "12:44", "meagher", "column"), cue("within forty yards", "12:52", "caldwell", "firing")],
    "Meade goes through": [cue("Meade's division went in", "13:00", "sinclair", "charge"), cue("into the boggy wood", "13:03", "sinclair", "charge"),
                           cue("through the gap", "13:05:30", "sinclair", "charge"),
                           cue("turned on the flank of the line", "13:06", "lane", "firing", sound="the North Carolinians' fire at a hundred and fifty yards", take="percussion/volley-7.m4a")],
    "Howard, and Sturgis by the railroad": [cue("Howard's division went in", "13:10", "owen", "line"), cue("at the double", "13:15", "owen", "firing"),
                                            cue("Sturgis's division went in", "13:17", "ferrero", "line"), cue("stopped well short of the wall", "13:21", "ferrero", "firing"),
                                            cue("stayed under fire", unit="ferrero", sound="rifle and cannon fire, farther off", take="percussion/volley-1.m4a"),
                                            cue("Kershaw brought his South Carolinians", "13:27", "kershaw", "firing")],
    "Root's charge and Early's counter-attack": [cue("Early's division came down", "13:30", "atkinson", "charge"),
                                                 cue("went back over the railroad", "13:40", "fjackson", "retreat"),
                                                 cue("the Georgians and Virginians followed", "13:42", "atkinson", "charge"),
                                                 cue("Birney's guns", "13:50", "atkinson", "firing")],
    "Birney holds the road": [cue("to the railroad ditch", "14:04", "ward3", "firing"),
                              cue("The canister of the batteries", unit="birney_guns", sound="canister from two batteries", take="percussion/gun-5.m4a"),
                              cue("Robinson's brigade coming up", "14:11", "robinson", "charge"), cue("drove the Georgians back", "14:16", "atkinson", "retreat"),
                              cue("Meade was back at the Smithfield ravine", "14:24:30", "sinclair", "line"),
                              cue("Gibbon's division had fallen back", "14:30", "taylor", "retreat")],
    "Deep Run": [cue("took the railroad cut", "15:07", "torbert_nj", "firing", sound="two regiments firing at the cut", take="percussion/volley-4.m4a"),
                 cue("The Fifty-seventh North Carolina came out", "15:09", "law_nc", "charge"), cue("drove them off", "15:14:30", "torbert_nj", "retreat"),
                 cue("was taken in flank", "15:20:30", "law_nc", "firing", sound="fire from the wood along the run", take="percussion/scatter-3.m4a"),
                 cue("came back to the railroad", "15:23", "law_nc", "retreat")],
    "Griffin, and Hazard's guns": [cue("Griffin's division went in", "15:31", "barnes", "line"), cue("gained little or nothing", "15:36", "barnes", "firing"),
                                   cue("went out over the ditch bridge", "15:38", "hazard", "column"),
                                   cue("unlimbered within", "15:41", "hazard", "firing", sound="six Napoleons firing at a hundred and fifty yards", take="percussion/gun-7.m4a"),
                                   cue("galloped in", "16:00", "alexander", "firing", sound="nine gun teams at the gallop", take="common/hooves-4.m4a")],
    "Humphreys at sunset": [cue("Allabach's brigade went forward", "16:31", "allabach", "line"), cue("lay down with them", "16:34", "allabach", "line"),
                            cue("got up to charge", "16:36", "allabach", "charge"),
                            cue("It got within about fifty yards", "16:39", "allabach", "firing", sound="the wall's volley at fifty yards", take="percussion/volley-6.m4a"),
                            cue("Tyler's brigade charged", "16:50", "tyler", "charge"), cue("broke about fifty yards on", "16:53:30", "tyler", "retreat")],
    "Getty in the dark, and the day's end": [cue("Getty's division went in", "17:00", "hawkins", "charge"), cue("crossed a deep mud slough", "17:08", "hawkins", "charge"),
                                             cue("came near the south end", "17:14", "hawkins", "firing"),
                                             cue("fire from the front and left", unit="hawkins", sound="fire from the wall and the left, in the dark", take="percussion/volley-7.m4a"),
                                             cue("broke it in about seven minutes", "17:21", "hawkins", "retreat"),
                                             cue("Jackson gave up his evening advance", "17:25", "walker_guns", "line")],
}
assert set(CUES) <= set(NARRATION), set(CUES) - set(NARRATION)
events = [dict(t=t, title=a, text=b, narration=NARRATION[a], **({"joined": True} if a in JOINED else {}), **({"brief": True} if a in BRIEF else {}), at=list(at_), view=v, speed=s, **({"when": w} if w else {}), **({"cues": CUES[a]} if a in CUES else {})) for t, a, b, at_, v, s, w in CHAPTERS]
for e in events:  # without `when` the card speaks the nearest hour (app.js chapterWhen), so it must be near the frame's clock
    s = sec(e["t"]); hh = [n % 12 or 12 for n in (s // 3600, s // 3600 + 1)]; num = re.search(r"\d+", e.get("when", ""))
    assert not num or int(num[0]) in hh, (e["t"], e["when"], "the card's hour is not the frame's")
    assert "when" in e or abs(s - math.floor(s / 3600 + 0.5) * 3600) <= 15 * 60, (e["t"], e["title"], "give it a when")
    assert e["speed"] in (1, 2, 5, 10, 20, 30, 60, 120, 300, 600, 1800, 3600, 7200), (e["title"], e["speed"], "not a speed the menu offers (sim.js SPEEDS)")
assert [sec(e["t"]) for e in events] == sorted(sec(e["t"]) for e in events)

SOURCES = [
    "U.S. War Department, <a href='https://archive.org/details/warofrebellionco0021unit' target='_blank'><i>The War of the Rebellion: Official Records</i>, Series I, vol. 21</a> (1888), read in the Internet Archive's text through a summarising tool: the reports of Sumner, Couch, Hancock, French, Howard, Willcox, Sturgis, Getty, Hooker, Stoneman, Birney, Griffin, Humphreys, Sykes, Franklin, Reynolds, Meade, Gibbon, Doubleday, Smith, Brooks and their brigades and batteries; of Lee, Longstreet, McLaws, Ransom, Kershaw, Walton, Alexander, Hood, Law, Jackson, A. P. Hill, Early, Lane, Archer, Pender, Crutchfield and theirs; the Union casualty return and the Confederate return of 10 December. The clock times, the routes and the yardages are theirs. Since the text was read through a summariser, no report is quoted here.",
    "Wikipedia, <a href='https://en.wikipedia.org/wiki/Battle_of_Fredericksburg' target='_blank'>Battle of Fredericksburg</a> and the <a href='https://en.wikipedia.org/wiki/Fredericksburg_Union_order_of_battle' target='_blank'>Union</a> and <a href='https://en.wikipedia.org/wiki/Fredericksburg_Confederate_order_of_battle' target='_blank'>Confederate</a> orders of battle (read 29 November 2026), which follow O'Reilly, Rable, Goolrick, Eicher and Welcher: the armies' totals, the Confederate losses, the fog, Pelham's guns, the fourteen charges. Francis A. O'Reilly's <i>The Fredericksburg Campaign</i> (2003) and the park's troop-movement maps were not consulted.",
    "National Park Service, <a href='https://www.nps.gov/articles/000/assault-on-maryes-heights.htm' target='_blank'>Assault on Marye's Heights</a> and <a href='https://www.nps.gov/places/the-sunken-road.htm' target='_blank'>The Sunken Road</a>: the canal ditch under Kenmore Avenue, the swale by Littlepage Street, the Stratton house, Hazard's battery, the nearest any body of men came to the wall. American Battlefield Trust, <a href='https://www.battlefields.org/learn/civil-war/battles/fredericksburg' target='_blank'>Fredericksburg</a>, and Chris Mackowski and Kristopher D. White, <a href='https://www.battlefields.org/learn/articles/after-crossing-maryes-heights-and-prospect-hill' target='_blank'>After the Crossing</a>.",
    "Terrain: " + T["source"] + ", 10 m, sampled to 22.5 m; the town, the national cemetery's terraces, the railroad's later embankment and Blue and Gray Parkway are left as the elevation model shows them. Places, roads, the runs and the railroad from OpenStreetMap contributors (ODbL), on their 1862 lines where the reports allow: Chatham, the depot, Brompton, the Innis house, the Sunken Road, Kenmore Avenue for the canal ditch, Lee Drive for the military road, Tidewater Trail for the Bowling Green road, Benchmark Road for the road to Hamilton's, the Meade Pyramid. Sunrise, sunset and the moon computed for the place and date, local mean time.",
    "What is reconstructed: most brigade strengths, which are a division's or corps's total shared evenly; only fourteen come from a report. The places of Anderson's, Pickett's and Hood's brigades, spaced evenly along their lines, and of Taliaferro's and D. H. Hill's divisions, Early's road in and the order of his brigades on it, and the Union reserves. Franklin's bridges, the middle bridge, Mannsfield, Smithfield, Bernard's cabins, Taylor's Hill and the brick-kilns are placed from the reports' distances, within 150 to 400 m, and labelled 'about here'; the Stratton house is placed within 60 m. The gap in A. P. Hill's line is drawn from the Meade Pyramid north-west for 550 m, taking the pyramid as its south-east edge. The railroad cut at Deep Run is drawn where the railroad crosses the run on this map, 180 m from the reports' place. The woods are drawn from the reports' words. Cobb's brigade is drawn on over the ditch north of Hanover Street, where the 24th North Carolina lay, and Ransom's brigade whole behind the hill. The 4th and 15th New Jersey, Law's 57th and 54th North Carolina, Ward's three regiments, Brockenbrough's two halves and French's skirmish line are drawn apart from their brigades, their strengths shared by regiments. Where the reports' watches differ this replay takes Meade's assault at one, Ferrero's advance at a quarter to one, Alexander's relief of the Washington Artillery at four, as Lee and Ransom have it, Hazard's advance at half past three and Getty's at five. The hours the guns on the heights fired, the crossings of Whipple's and Sykes's divisions, and the moves of Burns's and Newton's are inferred. Each brigade's loss on the map is an estimate except where a report gives it. The fighting of the 11th and 12th is told in the first chapter and not drawn.",
]

battle = dict(
    id="fredericksburg", name="Fredericksburg", date="1862-12-13", dateText="13 December 1862", place="Fredericksburg, Virginia",
    origin=dict(lat=LAT0, lon=LON0), extent=2 * HALF, start=START, end=END, sunrise="07:08", sunset="16:40", speed=60, menPerDot=20,
    water=WATER, terrainExaggeration=3, contourInterval=3, trees=dict(density=0.0004), fields=FIELDS, wind=dict(x=0.4, y=0.2), view=dict(x=0, y=0, width=2 * HALF),
    # Bachelder's convention, Union blue and Confederate red
    sides=dict(union=dict(name="Union (Burnside)", color="#2c4f96", light="#6f8fca", dark="#16294f"),
               confederate=dict(name="Confederate (Lee)", color="#b23a2e", light="#d77a6c", dark="#5c1a14")),
    tints=[dict(color="rgba(222,226,230,0.5)", **{"from": START, "until": "10:00"}),   # the fog on the river plain, lifting about ten
           dict(color="rgba(222,226,230,0.3)", **{"from": START, "until": "10:30"})],
    features=features, units=units, events=events,
    outcome={"result": "Lee held his line from Marye's Heights to Prospect Hill; Burnside's army recrossed the Rappahannock on the night of the 15th", "losses": [
        ["union", "12,653 from the 11th to the 15th by the Official Records' return: 1,284 killed, 9,600 wounded, 1,769 captured or missing, nearly all on the 13th. In front of Marye's Heights 6,000 to 8,000 fell, and a burial party counted 918 dead there; Franklin lost about 5,000 at the south end. Brig. Gens. C. Feger Jackson and George D. Bayard were killed; Gibbon, Kimball, Caldwell and Vinton were wounded."],
        ["confederate", "5,377: 608 killed, 4,116 wounded, 653 missing, by Wikipedia's figures; the medical director's list, which leaves out the missing, gives 4,201. About 1,200 fell at Marye's Heights and about 3,400 under Jackson. Brig. Gens. Thomas R. R. Cobb and Maxcy Gregg were mortally wounded, Cooke and Pender wounded, and Col. Atkinson wounded and taken."]],
        "note": "About 114,000 Union troops were engaged against about 72,500 Confederates. The wounded lay out through a freezing night, and the army recrossed the river in heavy rain on the night of the 15th. Most brigade strengths on the map are a division's total shared out, not a count."},
    sources=SOURCES,
)
json.dump(battle, open(HERE + "battle.json", "w"), indent=1, ensure_ascii=False)
print(len(units), "units,", len(events), "chapters,", len(features), "features,",
      *(f'{sum(u["strength"] for u in units if u["side"] == s and u["type"] != "artillery")} {s} foot and horse' for s in ("union", "confederate")))
# Which units each chapter's frame holds at its moment, so a caption never names a unit the camera leaves out.
def where(u, t):
    ks = [k for k in u["keys"] if sec(k["t"]) <= sec(t)]
    if not ks or next((k["state"] for k in reversed(ks) if "state" in k), None) == "hidden": return None
    k = ks[-1]; nxt = [k2 for k2 in u["keys"] if sec(k2["t"]) > sec(t)]
    if nxt and (k["x"], k["y"]) != (nxt[0]["x"], nxt[0]["y"]):
        f = (sec(t) - sec(k["t"])) / (sec(nxt[0]["t"]) - sec(k["t"])); return (k["x"] + f * (nxt[0]["x"] - k["x"]), k["y"] + f * (nxt[0]["y"] - k["y"]))
    return (k["x"], k["y"])
for e in events:
    r = e["view"] / 2; inside = [u["id"] for u in units if (p := where(u, e["t"])) and abs(p[0] - e["at"][0]) <= r and abs(p[1] - e["at"][1]) <= r]
    print(f"{e['t']} {e['title']}: {' '.join(inside)}")
