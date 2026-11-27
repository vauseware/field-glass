# ADR-0023: The K and L keys on the bar are key caps over small words

**Status:** accepted, 2026-11-16. Replaces the "Labels on the bar" line of ADR-0021.

## Context

ADR-0021 put the K and L keys on the bar as one line of 16 px text: "K = shortcuts, L = legend". The line was about 230 px
wide, which is space the scrubber needs. Dave found it took too much of the bar (issue #159).

Three smaller forms were rendered side by side on Bunker Hill at 1536×830:

- shorter words at the same size, "K keys  L legend": 145 px
- the same words in smaller type: 118 px
- each key cap with a small word under it: 68 px

## Decision

- **Key caps over words.** Each of `#keys-label` and `#legend-label` is a column: the key cap (13 px) over one word
  (12 px), "keys" and "legend". Each button stays at least 44 px wide and high, so the pair is about 90 px wide and
  the scrubber gains about 108 px at 1536×830.
- **The rest of ADR-0021 holds.** The keys stay visible without a hover, each is a 44 px high button that does what its
  key does, the accessible names are "Keyboard shortcuts (k)" and "Legend (l)", and no skin dresses them as buttons.
- Dave chose this over the 118 px form, which kept the words on one line in larger type.

## Consequences

- The words are smaller than the 16 px floor ADR-0021 set for the line. The key caps carry the meaning; the word under
  each is a reminder of what the key opens.
- The WW2 skin keeps its upper case and letter spacing on the words, at the new size.
- The `cr-keys` check in the verification skill now tests the cap over the word and a width of no more than 96 px.
