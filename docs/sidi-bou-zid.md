# Sidi Bou Zid

I put the viewer beside an officer going over the battle afterwards. From that seat you can
see both sides and keep a finger on Lessouda while you watch the road south of the village.
When the two columns meet, the three American positions are still where you first saw them.
You can see what it cost to lose the plain.

The map stays north up. The narrator gets a margin and a pencil. A brief oval picks out the
unit the voice is describing. In *Caught on the road*, it lifts before Corporal James E. Vause's
name. The record gives his regiment and the day of his capture. It gives no battery or point
on the road. The aircraft sound has already died away by then.

The margin now shows the [elevation profile](adr/0048-elevation-on-the-sheets.md).
The comparisons below record the original trial, when Immersive hid the margin.
[ADR-0052](adr/0052-the-flat-sheets-are-the-only-design.md) later removed the previous player,
Immersive, the `,immersive` flag and `tools/motion-audit.mjs`, so the Before links and the
commands below no longer run.
The script supplies the close sounds, with a low field sound under the fighting. Music opens and
closes the account.

**Next I would sit through the first morning with a veteran on laptop speakers.** At the end
of the chapter on Lessouda, I would ask him to point to the way back to the village. If he had
lost it, I would change the labelling there first.

## The paper and the overprint

| HQ Twelfth Army Group, 12 August 1944 | Field Glass, 14 February 1943 |
| --- | --- |
| ![Library of Congress scan of the situation map of France](screenshots/sidi-bou-zid/1944-08-12.jpg) | ![The Tunisia sheet with overprinted unit signs](screenshots/sidi-bou-zid/sheet.jpg) |

The [12 August sheet](https://www.loc.gov/item/2004629106/) and the
[22 August sheet](https://www.loc.gov/resource/g5701s.ict21078/) in the Library of Congress
show how little ink a base map needs. Look at the grid beneath the writing, the road casings
and the hatching inside the boxes. I borrowed those choices. The ground, roads and positions
come from the existing Sidi Bou Zid files. A continuous front like the one on the French sheet
would claim more than this record tells us.

## The same links in Chrome

Each pair opened the same address at 1440 × 900. Play continues after a link opens, so clocks
can differ by a few minutes. The first view is the previous player at `fb27812`.

| Before | After |
| --- | --- |
| ![Old cover](screenshots/sidi-bou-zid/before-cover.jpg) | ![New cover](screenshots/sidi-bou-zid/final-cover.jpg) |
| ![Old morning view](screenshots/sidi-bou-zid/before-pass.jpg) | ![The two approaches to the plain](screenshots/sidi-bou-zid/final-pass.jpg) |
| ![Old tilted view](screenshots/sidi-bou-zid/before-field.jpg) | ![The counterattack on the open sheet](screenshots/sidi-bou-zid/final-field.jpg) |
| ![Old close](screenshots/sidi-bou-zid/before-end.jpg) | ![The last page and a way to read the outcome](screenshots/sidi-bou-zid/final-end.jpg) |

```
#sidi-bou-zid
#sidi-bou-zid@1943-02-14T07:35,play,warp
#sidi-bou-zid@1943-02-15T14:50,play,warp,immersive
#sidi-bou-zid@1943-02-17T11:00,play,warp
```

## Measurements

Three paired runs of `tools/bench.sh` on local `main` (`a4fddc9`) and the sheet. Chrome used Apple
Metal at DPR 1. The table gives the medians. The link was
`sidi-bou-zid@1943-02-15T14:50,play,warp` with `,immersive` appended for the second row.

| View | Main, ms/frame | Sheet, ms/frame | Main, layer ms | Sheet, layer ms |
| --- | ---: | ---: | ---: | ---: |
| Ordinary | 0.56 | 0.16 | 48 | 42 |
| Immersive | 5.41 | 0.23 | 47 | 44 |

`node tools/motion-audit.mjs sidi-bou-zid` runs the whole battle. On both branches it reported
48 aim jumps, 29 jolts, 0 pumps, 12.40 doublings of zoom travel, 1.17 loose, 33.5% cut,
0 hops per minute, 7 snaps and 8 lapsed snaps. It measures the shared Follow and formation
code. The sheet uses neither. In Chrome, each of five window sizes gave one camera position
and scale across 18 chapter changes. See [ADR-0045](adr/0045-sidi-bou-zid-situation-map.md).
