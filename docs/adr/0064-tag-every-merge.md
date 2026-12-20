# ADR-0064 — Tag every merge to main

**Status:** accepted, 2026-12-20.

## Context

Credits shows the ten latest release tags as the public release notes. Each line is the tag's name and the
first line of its message. Until now, an agent or Dave tagged main by hand, only at key points. Some merges
went untagged or shared a tag with the next one, so their changes never reached the release notes.

## Decision

A GitHub Actions workflow, `.github/workflows/release-tag.yml`, tags every push to main. It runs
`tools/release-tag.mjs`, which:

- names the tag `vYYYY.MM.DD` for the first merge of the day, then `.2`, `.3`. The day is New York's, as
  the hand-made tags were.
- writes the note from the merged pull request: a `Release note:` line in its body, or else its title
  without the Conventional Commits prefix, followed by `(PR #n)`. A push with no pull request uses the
  commit subject.
- makes an annotated tag, because the build reads the tag's own message, not the commit's.
- skips a commit that already has a release tag, so a rerun adds nothing.

The workflow has no concurrency group. GitHub cancels a pending run in a group when the next push arrives,
and that merge would go untagged. When two runs pick the same name, the second push is refused, and the
script fetches the tags and tries the next name, up to five times.

## Consequences

- Nobody tags main by hand. To set the public note, put a `Release note:` line in the pull request body
  before the merge.
- Docs-only and chore merges get a tag and a line in the release notes too.
- Data release tags (`fcc-…`, `nad-…`) do not match `v20*` and are untouched.
