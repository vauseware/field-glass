# Stages a copy of the site with the test fixtures in it as battles, for screenshots of engine features no battle uses
# yet. The fixtures never go into battles/ or dist/: they are not battles. Run from the repo root:
#   bash tools/fixtures/stage.sh <dir>
# then serve <dir> (python3 -m http.server --directory <dir>) and open #landing-fixture.
set -e
out=${1:?usage: stage.sh <dir>}
rm -rf "$out"; mkdir -p "$out/battles"
cp index.html app.js updates.js sim.js splash.js themes.js favicon.svg apple-touch-icon.png "$out/"
cp -R themes "$out/"
for d in battles/*/; do id=$(basename "$d"); mkdir "$out/battles/$id"; cp "$d/battle.json" "$d/terrain.json" "$out/battles/$id/"; done
for d in tools/fixtures/*/; do
  id=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["id"])' "$d/battle.json")
  mkdir "$out/battles/$id"; cp "$d/battle.json" "$d/terrain.json" "$out/battles/$id/"
done
python3 - "$out" tools/fixtures/*/battle.json <<'EOF'
import json, sys
out, fixtures = sys.argv[1], sys.argv[2:]
index = json.load(open("battles/index.json"))
for path in fixtures:
    b = json.load(open(path))
    index.append(dict(id=b["id"], name=b["name"], date=b["date"], war="World War II", runtime=0))
json.dump(sorted(index, key=lambda e: e["date"]), open(f"{out}/battles/index.json", "w"), indent=1)
EOF
echo "staged $out"
