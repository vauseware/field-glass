# ADR-0045 — One situation map for Sidi Bou Zid

**Status:** proposed, 2026-12-14. Applies to the default presentation of Sidi Bou Zid only.

## Context

The first line asks the viewer to remember three hills. The reason for holding them becomes clear
much later, when the two German columns meet on the plain. A close view of each successive column
loses the distance between the hills. Sound placed by that moving camera changes when the reader
stops to inspect a name.

## Decision

Sit beside the officer going over the battle afterwards. The narrator has the record of both sides.
The sheet can show both without suggesting that either commander saw the other's dispositions at the
time. The officer is a way to think about the presentation. No meeting, quotation or eyewitness is
added to the account.

The following decisions replace the corresponding parts of earlier ADRs for this sheet. Other
battles and the explicit `?theme=ww2` preview retain the usual views.

- **Ground and ink** (0002–0004, 0016–0017, 0031–0032, 0041). The reference is the US Army
  Twelfth Army Group's [12 August](https://www.loc.gov/item/2004629106/) and
  [22 August 1944](https://www.loc.gov/resource/g5701s.ict21078/) situation maps. Borrow their
  hierarchy of light base, ruled grid, upright signs and hatching. Those sheets cover another
  campaign. No line or position is traced into Tunisia. Use the existing terrain, 20 m contours,
  schematic roads, named places and unit keys. The grid measures distance from the map centre.
  A sign has a fixed printed size. It says nothing about strength or frontage. A crowded point
  can shrink to a dot. A broken outline means rout and a cancelled sign means surrender.
  A moving unit leaves up to an hour of dashed track along the replay's interpolation. It ends at
  the sign. The track is a reconstruction. The card gives the recorded state and strength.
  Use a dashed circle for the approximate area of an air attack. Omit aircraft passes, smoke,
  individual losses on the ground and flashes. Their exact locations and numbers would read as
  evidence on a sheet like this. Losses remain in Outcome.
- **View** (0009, 0016, 0022, 0028, 0030, 0033–0034, 0036–0037). Hold north up. Fit the recorded
  entrances and the three hills once per window size. The cover dissolves on the same frame.
  Immersive removes the margin and bar and refits the same flat map. Its clock, captions and exit
  float over the paper. No tilt, band or WebGL is needed. Pan and zoom still give the viewer the map.
  F restores the fit. Selection keeps its card and a steady ink ring. A lighter oval briefly points
  out a visible unit at its existing spoken cue. It clears before the next sentence. Selecting a unit takes priority.
- **Reading** (0010, 0014–0015, 0018, 0020–0023, 0033–0034). Reserve a left margin for the time,
  title and spoken text, up to six lines per page. Keep the last page between lines. The clock marks
  night while the ink stays legible. Keep the chapter list and sources in that margin, the timeline
  along the foot and the speed and framing controls in Settings. Offer Outcome and losses after
  the last line. Immersive keeps the shorter captions and lets them fade.
- **Sound** (0027, 0029, 0038–0040, 0042–0044). Keep the cue sheet, timing, holds, variation,
  narration and volume controls. Give the recorded cues a narrow, fixed stereo spread by east-west
  position. Use only the distant field underneath when units are firing. Moving the map never
  moves the listener. Drop that mix 6 dB under speech and let it return slowly. Let a single
  scripted pass stand for an attack. Fade the long 1500 aircraft take by eight seconds so that
  the report of Corporal Vause's capture stands clear. Use music at the opening and aftermath.
  Repeating the same action in three sound layers made it harder to hear which report it belonged to.

## Consequences

ADR-0001 still governs the replay. No new historical data, audio files or timing keys are needed.
The viewer can compare separated units across hours, at the cost of less detail at the default scale.
Zoom in to separate crowded signs. The shared motion audit still measures Follow and formation dots.
The [browser journey](../../.claude/skills/verify-field-glass/journeys/situation.cjs) also checks
the camera actually shown and the layers actually heard. See the [comparison](../sidi-bou-zid.md).
