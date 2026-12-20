# ADR-0062 — Ships on unit cards

**Status:** accepted, 2026-12-19.

## Context

[ADR-0055](0055-landings-and-ships.md) draws ships from above on the map.
That view hides the difference between a schooner and a square-rigged
sloop. Older battles record some ships as artillery and count the crew.
A card headed “Artillery” gave no indication of what kind of ship it was.

## Decision

Draw an original broadside view on the card. Use the period, navy and
ship's name to choose the rig, ensign, hull and guns. Show the class or
type under the ship's short name. Use a representative vessel for an
unnamed group. Keep the recorded description, side and strength. Show
flashes when the ship fires.

Use the same ship test as the map. A ship recorded as artillery keeps
its headcount. A unit counted in ships keeps that count. The illustration
has no effect on the replay, sounds, map signs or Legend.

## Drawing references

- At Bunker Hill, [Somerset](https://www.nps.gov/caco/learn/historyculture/shipwrecks.htm)
  was a third rate. [Glasgow](https://threedecks.org/index.php?display_type=show_ship&id=4467)
  and [Lively](https://en.wikipedia.org/wiki/HMS_Lively_%281756%29) were sixth rates.
  [Falcon](https://www.rmg.co.uk/collections/objects/rmgc-object-84162) was a ship sloop.
- The U.S. Navy identifies [Carolina](https://www.history.navy.mil/research/histories/ship-histories/danfs/c/carolina.html)
  as a schooner and [Louisiana](https://www.history.navy.mil/research/histories/ship-histories/danfs/l/louisiana-i.html)
  as a sloop. The [American ensign](https://www.history.navy.mil/our-collections/photography/numerical-list-of-images/nhhc-series/nh-series/USN-900000/USN-900243.html)
  had fifteen stripes in 1814.
- The [Shiloh gunboats](https://www.usni.org/magazines/naval-history/2023/april/gunboats-shiloh)
  had side wheels. At Fort Fisher, [New Ironsides](https://www.ibiblio.org/hyperwar/OnlineLibrary/photos/sh-usn/usnsh-n/new-ir-c.htm)
  fought without her sailing rig. [Monadnock](https://www.history.navy.mil/content/history/nhhc/research/histories/ship-histories/danfs/m/monadnock-i.html)
  had two turrets, [Canonicus](https://www.history.navy.mil/content/history/nhhc/research/histories/ship-histories/danfs/c/canonicus-i.html)
  one.
- The [Omaha destroyers](https://www.history.navy.mil/browse-by-topic/wars-conflicts-and-operations/world-war-ii/1944/overlord/operation-neptune.html)
  on these cards belong to the [Gleaves class](https://warshipshistory.com/american-destroyers/list-of-gleaves-class-destroyers/).
  [Destroyer Squadron 25](https://destroyerhistory.org/fletcherclass/desron25/)
  gives the hull numbers and bridge heights of the four Fletchers at Tarawa.
  The Navy records the classes of [Doyen](https://www.history.navy.mil/research/histories/ship-histories/danfs/d/doyen-ii.html)
  and [LST-779](https://www.history.navy.mil/research/histories/ship-histories/danfs/l/lst-779.html).

## Consequences

Every unit has one card illustration. The data check catches gaps and
overlap between the three drawing routines. When adding a new ship, check
the class against the vessel's own name. A description can name other
ships in company. The small drawings simplify fittings, flags and gun counts.
