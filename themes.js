// Every battle is drawn on its war's north-up sheet (themes/sheets.js, docs/adr/0047-selected-war-maps.md). A sheet
// owns what differs between wars: the ground baked into the layer, the unit signs, the lettering, the margin's colours
// and the clock. app.js calls these hooks and never asks which sheet it has.
//
// A sheet: { id ('situation', the class the page wears as body.theme-situation), design (the sheet's own name, also
// body[data-study]), kicker (the line over the title), paper (the legend's ground), ring ([halo, line] of the
// leader line and the off-screen arrow of the unit on the card), briefing (the battle takes the scripted mix and no
// battle music: Sidi Bou Zid, ADR-0045),
// prepare(ui, b, showRow) (sets up the margin's controls, once a page), build(b, terrain, dpr) => what plot draws from,
// fit(b, safe, W, H, box?) => the camera that shows a chapter's box, or the whole map, inside the clear rect `safe`,
// zoom(b, safe, requested) => the scale kept between the whole map and ten times it,
// plot(ctx, V, rect, selected, event, seconds) (the frame: the layer, the units at their recorded points, the names and
// the margin; `event` and `seconds` are the line being read and how far into it the voice is),
// chapters(outcome) (shows the chapter list, or Details at the outcome), key(b) => [draw, text] legend rows,
// cardMark(canvas, color, unit, state) (draws the card illustration and may return a more specific type), clock(t, b) => html, rate(n, playing) (shows the
// replay speed), hours(t) (a name on the scale under the scrubber), time(t) (the time of day in the chapter list and
// the tick tip), when(event, b) (the line over the caption) }.
import { sheetFor } from './themes/sheets.js';

// The years each war's sheet covers. A battle dated outside every war takes the Revolution's.
const YEARS = [[1812, 1815, 'war-of-1812'], [1861, 1865, 'civil-war'], [1914, 1918, 'ww1'], [1939, 1945, 'ww2']];
const WARS = ['revolution', ...YEARS.map(y => y[2])];

// The war whose sheet draws a battle: its `theme`, where it names one, else its date.
export function warOf(b) {
  const year = +String(b.date ?? '').slice(0, 4);
  return WARS.includes(b.theme) ? b.theme : YEARS.find(([from, to]) => year >= from && year <= to)?.[2] ?? 'revolution';
}

// `study` ('a' or 'b') asks for one of the war's paired studies in place of the chosen sheet (ADR-0046).
export function themeFor(b, study = null) {
  const sheet = sheetFor(warOf(b), study, b);
  sheet.briefing = b.id === 'sidi-bou-zid';
  return sheet;
}
