# Fetches the OpenStreetMap geometry make.py draws and writes battles/shiloh/osm.json. Run from the repo root:
# python3 battles/shiloh/fetch_osm.py. The research note traces the fields the park keeps open on their 1862 lines
# (landuse=farmland and orchard), the park's roads, the creeks and branches and two ponds from OpenStreetMap (ODbL).
# Every way keeps its id, so make.py picks the ones the note names. It reads the main API's map call for the frame,
# since the Overpass servers were not answering. Lines are simplified to 10 m and clipped to the frame.
import json, math, urllib.request, xml.etree.ElementTree as ET

HERE = "battles/shiloh/"
LAT0, LON0, HALF = 35.135, -88.343, 3500
KX, KY = 111320 * math.cos(math.radians(LAT0)), 111320  # tools/fetch_terrain.py's metres per degree
S, N = LAT0 - (HALF + 300) / KY, LAT0 + (HALF + 300) / KY
W, E = LON0 - (HALF + 300) / KX, LON0 + (HALF + 300) / KX
BBOX = f"{W:.4f},{S:.4f},{E:.4f},{N:.4f}"

def M(lat, lon): return ((lon - LON0) * KX, (lat - LAT0) * KY)
def dp(pts, tol):  # Douglas-Peucker
    if len(pts) < 3: return pts
    (x0, y0), (x1, y1) = pts[0], pts[-1]; L = math.hypot(x1 - x0, y1 - y0) or 1
    d = [abs((x1 - x0) * (y0 - y) - (x0 - x) * (y1 - y0)) / L for x, y in pts]
    k = max(range(len(pts)), key=d.__getitem__)
    return [pts[0], pts[-1]] if d[k] <= tol else dp(pts[:k + 1], tol)[:-1] + dp(pts[k:], tol)
def dp_ring(pts, tol):  # a closed ring, split at the vertex farthest from its first so each half has two ends
    if pts[0] == pts[-1]: pts = pts[:-1]
    k = max(range(len(pts)), key=lambda i: math.dist(pts[0], pts[i]))
    return dp(pts[:k + 1], tol)[:-1] + dp(pts[k:] + [pts[0]], tol)[:-1]
def clip(pts):  # the runs of a line inside the frame
    out, cur = [], []
    for p in pts:
        if max(abs(p[0]), abs(p[1])) <= HALF: cur.append(p)
        elif cur: out.append(cur); cur = []
    return [c for c in out + [cur] if len(c) > 1]

req = urllib.request.Request(f"https://api.openstreetmap.org/api/0.6/map?bbox={BBOX}", headers={"User-Agent": "field-glass-battle-builder"})
root = ET.fromstring(urllib.request.urlopen(req, timeout=120).read())
nodes = {n.get("id"): M(float(n.get("lat")), float(n.get("lon"))) for n in root.iter("node")}
fields, roads, waters, ponds = [], [], [], []
for w in root.iter("way"):
    tags = {t.get("k"): t.get("v") for t in w.iter("tag")}
    refs = [nd.get("ref") for nd in w.iter("nd")]
    if not all(r in nodes for r in refs) or len(refs) < 2: continue  # a way that leaves the box: only the runs inside are kept
    pts = [nodes[r] for r in refs]; wid = int(w.get("id"))
    if tags.get("landuse") in ("farmland", "orchard") or tags.get("natural") == "water":
        ring = [[round(x), round(y)] for x, y in dp_ring(pts, 5)]
        (fields if "landuse" in tags else ponds).append(dict(id=wid, name=tags.get("name", ""), kind=tags.get("landuse", "water"), poly=ring))
    elif "highway" in tags or "waterway" in tags:
        for run in clip(pts):
            row = dict(id=wid, name=tags.get("name", ""), pts=[[round(x), round(y)] for x, y in dp(run, 10)])
            if "highway" in tags: roads.append(dict(cls=tags["highway"], **row))
            else: waters.append(dict(kind=tags["waterway"], **row))
osm = dict(source=f"OpenStreetMap contributors (ODbL), API 0.6 map call, bbox {BBOX}, fetched {root.get('timestamp', '')[:10] or 'November 2026'}",
           fields=fields, roads=roads, waters=waters, ponds=ponds)
json.dump(osm, open(HERE + "osm.json", "w"), separators=(",", ":"), ensure_ascii=False)
print(len(fields), "fields,", len(roads), "road runs,", len(waters), "stream runs,", len(ponds), "ponds")
