# Fetches the OpenStreetMap geometry make.py draws and writes battles/second-marne/osm.json. Run from the repo root:
# python3 battles/second-marne/fetch_osm.py. The research note asks for the Marne's six riverbank ways and the woods
# (ODbL). The roads, the railway and the Surmelin are in make.py from the note. Outlines are simplified to 10 m for the
# river and 20 m for the woods; make.py chooses which woods to keep.
import json, math, urllib.parse, urllib.request

HERE = "battles/second-marne/"
LAT0, LON0, HALF = 49.0550, 3.5200, 4500
KX, KY = 111320 * math.cos(math.radians(LAT0)), 111320  # tools/fetch_terrain.py's metres per degree
S, N = LAT0 - (HALF + 300) / KY, LAT0 + (HALF + 300) / KY
W, E = LON0 - (HALF + 300) / KX, LON0 + (HALF + 300) / KX
BBOX = f"{S:.4f},{W:.4f},{N:.4f},{E:.4f}"
MARNE_WAYS = [236578679, 59014006, 236578683, 236578637, 236578691, 155714540]  # water=river, the note's section 1.3
QUERY = f"""[out:json][timeout:300];
(way(id:{",".join(map(str, MARNE_WAYS))});
 way["landuse"="forest"]({BBOX}); way["natural"="wood"]({BBOX});
 relation["landuse"="forest"]({BBOX}); relation["natural"="wood"]({BBOX}););
out geom;"""

def M(lat, lon): return ((lon - LON0) * KX, (lat - LAT0) * KY)
def dp(pts, tol):  # Douglas-Peucker
    if len(pts) < 3: return pts
    (x0, y0), (x1, y1) = pts[0], pts[-1]; L = math.hypot(x1 - x0, y1 - y0) or 1
    d = [abs((x1 - x0) * (y0 - y) - (x0 - x) * (y1 - y0)) / L for x, y in pts]
    k = max(range(len(pts)), key=d.__getitem__)
    return [pts[0], pts[-1]] if d[k] <= tol else dp(pts[:k + 1], tol)[:-1] + dp(pts[k:], tol)
def ring(geom, tol):  # a closed outline, simplified in two halves split at the point farthest from the first
    r = [M(g["lat"], g["lon"]) for g in geom]
    if r[0] == r[-1]: r = r[:-1]
    k = max(range(len(r)), key=lambda n: math.dist(r[n], r[0]))
    return [[round(x), round(y)] for x, y in dp(r[:k + 1], tol)[:-1] + dp(r[k:] + [r[0]], tol)[:-1]]
def chain(ways):  # member ways of a multipolygon joined end to end into closed rings
    ways = [w[:] for w in ways if len(w) > 1]; out = []
    while ways:
        r = ways.pop(0)
        while r[0] != r[-1]:
            for i, w in enumerate(ways):
                if w[0] == r[-1]: r += w[1:]; ways.pop(i); break
                if w[-1] == r[-1]: r += w[::-1][1:]; ways.pop(i); break
            else: break
        out.append(r)
    return out

for server in ("https://overpass-api.de/api/interpreter", "https://overpass.private.coffee/api/interpreter", "https://overpass.kumi.systems/api/interpreter"):
    req = urllib.request.Request(server, data=urllib.parse.urlencode({"data": QUERY}).encode(), headers={"User-Agent": "field-glass-battle-builder"})
    try: data = json.load(urllib.request.urlopen(req, timeout=400)); break
    except Exception as e: print(server, e)
river, woods = [], []
for el in data["elements"]:
    if el["type"] == "way" and el["id"] in MARNE_WAYS: river.append(dict(id=el["id"], poly=ring(el["geometry"], 10)))
    elif el["type"] == "way": woods.append(dict(id=f"w{el['id']}", poly=ring(el["geometry"], 20)))
    else:
        outer = chain([[(g["lat"], g["lon"]) for g in m["geometry"]] for m in el["members"] if m["type"] == "way" and m["role"] == "outer" and "geometry" in m])
        for n, r in enumerate(outer): woods.append(dict(id=f"r{el['id']}.{n}", poly=ring([dict(lat=a, lon=b) for a, b in r], 20)))
osm = dict(source=f"OpenStreetMap contributors (ODbL), Overpass API, bbox {BBOX}, fetched " + data["osm3s"]["timestamp_osm_base"][:10],
           river=sorted(river, key=lambda r: r["id"]), woods=sorted(woods, key=lambda w: w["id"]))
json.dump(osm, open(HERE + "osm.json", "w"), separators=(",", ":"), ensure_ascii=False)
print(len(river), "river ways,", len(woods), "woods")
