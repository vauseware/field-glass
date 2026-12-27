# Copies the files the browser loads into dist/ for `wrangler deploy`: the page, its modules, the sheets, the sound library and each battle's data.
# make.py, the research tools and the docs stay behind. Run from the repo root.
set -e
rm -rf dist; mkdir -p dist/battles
cp index.html app.js links.js reports.js updates.js sim.js splash.js themes.js sound.js favicon.svg apple-touch-icon.png link-preview.jpg dist/
cp -R themes sounds music credits about story dist/; cp music.js dist/
cp battles/index.json dist/battles/
for d in battles/*/; do id=$(basename "$d"); mkdir dist/battles/$id; cp $d/battle.json $d/terrain.json dist/battles/$id/; if [ -d $d/audio ]; then cp -R $d/audio dist/battles/$id/; fi; done
node tools/version.mjs
