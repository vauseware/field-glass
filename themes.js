// The north-up sheets are the defaults. Explicit theme links use the earlier renderers. A skin owns everything that differs between wars: the terrain recipe baked into the layer,
// how units, fire, the fallen and the night are drawn, what lies beyond the map edge, the ambient layers over the map,
// the clock, the legend's swatches, and the chrome (index.html styles `body.theme-<id>`). app.js calls these hooks and
// never asks which skin it has. See docs/adr/0002-per-war-skins.md.
//
// A flat sheet fits a chapter box or the whole map with fit(b, safe, W, H, box?), bounds the scale with
// zoom(b, safe, requested) and substitutes plot(ctx, V, rect, selected, event, seconds)
// for the moving scene. prepare(ui, b) sets up its controls, rate(n) shows the current speed,
// key(b) supplies [draw, text] legend rows, cardMark(canvas, color, type, state) paints the selected unit's sign
// and briefing requests the scripted mix. A sheet has no tilted view.
// A skin: { id, fonts (stylesheet URL), faces (canvas fonts to load first), kicker, paper (legend ground), night ([r, g, b]
// multiplied over the map at full dark), ring ([halo, line, glow] round the unit on the card and in its off-screen arrow: two
// colours, and the blur in px of the line colour's glow at the top of its slow pulse; docs/adr/0032-story-links-ring-the-unit.md),
// build(b, terrain, dpr) => sheet { layer, iv, smoke: { sprites, alpha, grow, life, rate? (share of firing smoke drawn) }, flash, ... },
// surround(ctx, mapRect, V), feature(g, type, pts, k, closed), placeName(ctx, f, x, y), fallen: { color(side), mark(ctx, x, y, d) },
// unit(ctx, U), ship?(ctx, U) (a ship unit's hulls in line ahead; tools/check.mjs wants it for a battle with ships, and unit
// stands in for it only in a ?theme= preview), label: { place?(l), measure(ctx, l), draw(ctx, l) }, under?(ctx, V),
// over?(ctx, V), fire?(ctx, V, pops, n),
// air?(ctx, V, f, clock, D, layer) (the aircraft of an air strike `f`, D null; or an airborne drop, D its sim.dropAt frame in
// world metres: transports, canopies, gliders and the men walking in; clock is real seconds of play; layer 0 draws all of
// it, 1 only what lies on the ground (shadows, spent chutes, landed gliders, men) and 2 only what flies, and 1 then 2 must
// draw what 0 draws: docs/adr/0031-what-flies-keeps-its-shape.md),
// landing?(ctx, V, f, D) (an amphibious landing `f`, D its sim.landingAt frame in world metres: craft running in, stopped
// and running out, and the men wading and walking in; tools/check.mjs wants it for a battle with a landing),
// cave?(ctx, V, f, s) (a cave or tunnel feature `f`'s mouths, s its sim.caveAt state: 'quiet', 'firing' or 'sealed'; the
// app draws the fire from the mouths; tools/check.mjs wants it for a battle with a cave),
// ambient(el, sheet), clock(t) => [main html (its dial, then the time), small], hours?(t), when?(event, b) => caption time,
// time?(t) => the time of day for the chapter list and the tick tip (else "6:30 AM"),
// preview?(b) (recolours another war's battle shown in this skin), legend: { text, swatch, extra(b, sheet) },
// band?: { relief(f, shade, fw) => [r, g, b], water, scale?(b) } (immersive mode's band of real ground round the map, drawn by
// paint.js bandLayer: a cell's colour from its height as a share of the map's range, its hillshade and the water level as
// the same share, the water's colour, and the scale the skin bakes its features at, if not 1; docs/adr/0037-a-band-of-real-ground-round-the-map.md) }.
import revolution from './themes/revolution.js';
import civilWar from './themes/civil-war.js';
import { sheetFor } from './themes/sheets.js';
import ww2 from './themes/ww2.js';
import ww1 from './themes/ww1.js';
import warOf1812 from './themes/war-of-1812.js';

export const THEMES = { revolution, 'civil-war': civilWar, 'war-of-1812': warOf1812, ww1, ww2 };

// The years each war's skin covers. A battle dated outside every war wears the Revolution's.
const YEARS = [[1812, 1815, warOf1812], [1861, 1865, civilWar], [1914, 1918, ww1], [1939, 1945, ww2]];

// Preserve the original animated maps and their tilted views for explicit theme links.
export function classicThemeFor(b) {
  const year = +String(b.date ?? '').slice(0, 4);
  return THEMES[b.theme] ?? YEARS.find(([from, to]) => year >= from && year <= to)?.[2] ?? revolution;
}

export function themeFor(b, want = null, study = null) {
  if (Object.hasOwn(THEMES, want)) return THEMES[want];
  const sheet = sheetFor(classicThemeFor(b).id, study);
  sheet.briefing = b.id === 'sidi-bou-zid';
  return sheet;
}
