# Fetches the OpenStreetMap geometry make.py draws and writes battles/amiens/osm.json. Run from the repo root:
# python3 battles/amiens/fetch_osm.py. The research note on issue #204 asks for the Somme and its canal, the Luce, the
# Avre and the Ancre, the roads between the villages, the Amiens-Chaulnes railway and the woods (ODbL). The A29
# motorway is left out, as the note says. Lines are simplified to 25 m. The Somme's ponds are kept as polygons. The
# woods are kept as a mask of 100 m cells, in runs per row, because make.py only needs to know which ground is open.
import json, math, urllib.parse, urllib.request

HERE = "battles/amiens/"
LAT0, LON0, HALF = 49.8450, 2.6020, 10000
KX, KY = 111320 * math.cos(math.radians(LAT0)), 111320  # tools/fetch_terrain.py's metres per degree
S, N = LAT0 - (HALF + 500) / KY, LAT0 + (HALF + 500) / KY
W, E = LON0 - (HALF + 500) / KX, LON0 + (HALF + 500) / KX
BBOX = f"{S:.4f},{W:.4f},{N:.4f},{E:.4f}"
QUERY = f"""[out:json][timeout:300];
(way["waterway"~"^(river|stream|canal)$"]["name"~"Somme|Luce|Avre|Ancre"]({BBOX});
 way["highway"~"^(trunk|primary|secondary|tertiary)$"]({BBOX});
 way["railway"="rail"]({BBOX});
 way["natural"="water"]({BBOX}); relation["natural"="water"]({BBOX});
 way["landuse"="forest"]({BBOX}); way["natural"="wood"]({BBOX});
 relation["landuse"="forest"]({BBOX}); relation["natural"="wood"]({BBOX}););
out geom;"""
CELL = 100

def M(lat, lon): return ((lon - LON0) * KX, (lat - LAT0) * KY)
def dp(pts, tol):  # Douglas-Peucker
    if len(pts) < 3: return pts
    (x0, y0), (x1, y1) = pts[0], pts[-1]; L = math.hypot(x1 - x0, y1 - y0) or 1
    d = [abs((x1 - x0) * (y0 - y) - (x0 - x) * (y1 - y0)) / L for x, y in pts]
    k = max(range(len(pts)), key=d.__getitem__)
    return [pts[0], pts[-1]] if d[k] <= tol else dp(pts[:k + 1], tol)[:-1] + dp(pts[k:], tol)
def clip(pts):  # the runs of a line inside the frame
    out, cur = [], []
    for p in pts:
        if max(abs(p[0]), abs(p[1])) <= HALF: cur.append(p)
        elif cur: out.append(cur); cur = []
    return [c for c in out + [cur] if len(c) > 1]
def area(r): return abs(sum(r[i][0] * r[i - 1][1] - r[i - 1][0] * r[i][1] for i in range(len(r)))) / 2

for server in ("https://overpass-api.de/api/interpreter", "https://overpass.private.coffee/api/interpreter", "https://overpass.kumi.systems/api/interpreter"):
    req = urllib.request.Request(server, data=urllib.parse.urlencode({"data": QUERY}).encode(), headers={"User-Agent": "field-glass-battle-builder"})
    try: data = json.load(urllib.request.urlopen(req, timeout=400)); break
    except Exception as e: print(server, e)
roads, rivers, ponds, rings = [], [], [], []
for el in data["elements"]:
    tags = el.get("tags", {})
    if el["type"] == "way" and "highway" in tags:
        for run in clip([M(g["lat"], g["lon"]) for g in el["geometry"]]):
            roads.append(dict(ref=tags.get("ref", ""), name=tags.get("name", ""), cls=tags["highway"], pts=[[round(x), round(y)] for x, y in dp(run, 25)]))
    elif el["type"] == "way" and tags.get("railway") == "rail":
        if tags.get("usage") not in (None, "main", "branch") or tags.get("service"): continue
        for run in clip([M(g["lat"], g["lon"]) for g in el["geometry"]]):
            roads.append(dict(ref="", name=tags.get("name", ""), cls="rail", pts=[[round(x), round(y)] for x, y in dp(run, 25)]))
    elif el["type"] == "way" and "waterway" in tags:
        for run in clip([M(g["lat"], g["lon"]) for g in el["geometry"]]):
            rivers.append(dict(name=tags.get("name", ""), kind=tags["waterway"], pts=[[round(x), round(y)] for x, y in dp(run, 25)]))
    elif tags.get("natural") == "water":  # a pond or a reach of river: kept if it is over a hectare and inside the frame
        ways = [el["geometry"]] if el["type"] == "way" else [m["geometry"] for m in el["members"] if m["type"] == "way" and m.get("role") == "outer" and "geometry" in m]
        for g in ways:
            r = [M(p["lat"], p["lon"]) for p in g]
            if len(r) > 3 and r[0] == r[-1] and area(r) > 10000 and all(max(abs(x), abs(y)) <= HALF for x, y in r):
                k = max(range(len(r)), key=lambda n: math.dist(r[n], r[0]))  # a closed ring, simplified as two halves
                ponds.append([[round(x), round(y)] for x, y in dp(r[:k + 1], 15)[:-1] + dp(r[k:], 15)[:-1]])
    elif el["type"] == "way":  # a closed wood
        rings.append([[M(g["lat"], g["lon"]) for g in el["geometry"]]])
    else:  # a multipolygon: every member way's edges, outer and inner, tested together even-odd
        rings.append([[M(g["lat"], g["lon"]) for g in m["geometry"]] for m in el["members"] if m["type"] == "way" and "geometry" in m])

# The mask: for each row of cell centres, the x of every edge crossing, polygon by polygon, filled even-odd.
NC = 2 * HALF // CELL
wooded = [set() for _ in range(NC)]
for poly in rings:
    xs = {}
    for way in poly:
        for (xa, ya), (xb, yb) in zip(way, way[1:]):
            if ya == yb: continue
            lo, hi = sorted((ya, yb))
            j0 = max(0, math.ceil((lo + HALF) / CELL - 0.5)); j1 = min(NC - 1, math.floor((hi + HALF) / CELL - 0.5))
            for j in range(j0, j1 + 1):
                y = -HALF + (j + 0.5) * CELL
                if lo <= y < hi: xs.setdefault(j, []).append(xa + (xb - xa) * (y - ya) / (yb - ya))
    for j, row in xs.items():
        row.sort()
        for a, b in zip(row[::2], row[1::2]):
            i0 = max(0, math.ceil((a + HALF) / CELL - 0.5)); i1 = min(NC - 1, math.floor((b + HALF) / CELL - 0.5))
            wooded[j].update(range(i0, i1 + 1))
def runs(s):
    out, ss = [], sorted(s)
    for i in ss:
        if out and i == out[-1][1]: out[-1][1] = i + 1
        else: out.append([i, i + 1])
    return out
osm = dict(source=f"OpenStreetMap contributors (ODbL), Overpass API, bbox {BBOX}, fetched " + data["osm3s"]["timestamp_osm_base"][:10],
           cell=CELL, half=HALF, woods=[runs(r) for r in wooded], roads=roads, rivers=rivers, ponds=ponds)  # woods[j]: row j from the south, runs of [i0, i1) from the west
json.dump(osm, open(HERE + "osm.json", "w"), separators=(",", ":"), ensure_ascii=False)
print(len(roads), "road runs,", len(rivers), "river runs,", len(ponds), "ponds,", len(rings), "woods,", sum(len(r) for r in wooded), "wooded cells of", NC * NC)
