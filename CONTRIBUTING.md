# Contributing to Field Glass

Field Glass replays historical battles from the written record, so accuracy comes first: nothing is simulated
that would change the outcome ([ADR-0001](docs/adr/0001-replay-not-simulation.md)).

## Issues, not pull requests

This repo does not accept pull requests from outside the project. Pull requests are open to collaborators only.

Issues are welcome. The most useful ones correct the historical record: a unit in the wrong place, a wrong time,
a wrong name or a missing source. Give the source that says otherwise. The issue forms ask for what each kind of
report needs. Report security problems privately, as [SECURITY.md](SECURITY.md) describes, not in a public issue.

## Fork it

Field Glass is under the [MIT licence](LICENSE), so you are free to fork it and build your own. Keep the licence
and the credit lines. Terrain, map data, fonts and sound recordings from others keep their own licences, and the
Field Glass, Vauseware and Vause Consulting names and icons are trademarks: see [THIRD_PARTY.md](THIRD_PARTY.md).
Give your fork a name of its own.

Before you change it:

- Read the [README](README.md) for the data format and how the app fits together, and the
  [ADRs](docs/adr/) for why it works the way it does.
- The app is for laptops and desktops. Phones are out of scope ([ADR-0012](docs/adr/0012-phones-out-of-scope.md)).
- No framework, bundler or build step for the page: vanilla JS and Canvas 2D.
- A new battle is data under `battles/<id>/`, written by its `make.py`. Don't add engine features for one battle.

## Run it

You need Python 3 to serve the page and Node to run the checks.

```
npm run serve      # python3 -m http.server 8000
```

Then open http://localhost:8000/#cowpens. `file://` won't work; the page fetches its battle files.

## Check it

```
npm run check
```

This validates every battle, self-checks `sim.js` and rewrites `battles/index.json` with each battle's running
time. Commit `battles/index.json` if it changes.

For a change you can see, open the affected battles in a browser and check them at the default settings (Follow
the action on). The README lists URL flags that help: `#cowpens@07:45` opens a battle at a time, `,warp` pre-runs
a few seconds of frames, `,legend` opens the legend.

## Add or change a battle

Follow **Add a battle** in the README. Every fact needs a source in the battle's `sources`. Terrain and map data
carry licences of their own: keep their credit lines, and see [THIRD_PARTY.md](THIRD_PARTY.md). Don't add sound,
images or data unless their licence allows it, and list each one in THIRD_PARTY.md.

## Conduct

Everyone taking part in issues and discussions follows the [Code of Conduct](CODE_OF_CONDUCT.md).
