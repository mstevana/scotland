# CLAUDE.md

Guidance for Claude Code (or any future editor) working in this repo.

`index.html` is the whole app: one self-contained file — no build step, no
assets, no dependencies beyond Leaflet and Google Fonts from a CDN. It was
moved here from `mstevana/mstevana.github.io`, where it lived as
`scotland.html`; that repo's history holds everything before this one.

`namibia/` is a second map built on the same code, for a trip to Namibia. Its
UI is in Italian and it is an installable, offline-first web app, so unlike
the Scotland map it is several files:

- `namibia/index.html` — the app (data, UI, offline base-map renderer, offline
  router). Still no build step.
- `namibia/basemap.js` — generated borders, parks, rivers and road network; do
  not edit by hand, see `namibia/tools/README.md`.
- `namibia/sw.js` — service worker. Any file the app loads must be listed in
  its `SHELL` array or it won't be available offline. Nothing in `namibia/`
  may load from a CDN. On every release bump `SHELL_CACHE` there and
  `APP_VERSION` in `index.html`: a changed `sw.js` is what makes installed
  copies update themselves.
- `namibia/aggiorna.html` — escape hatch for a phone stuck on an old copy: it
  unregisters the service worker, drops the shell caches and reopens the map.
  It must stay **out** of `SHELL` so it is always fetched from the network.
- `namibia/vendor/` — Leaflet and the fonts, self-hosted for offline use.

Routing there is done locally over the road graph in `basemap.js`
(`computeRoadRoute`), not by OSRM.

## Location data arrays are append-only

`index.html` contains a "path code" feature: an ordered list of
selected locations gets encoded as a short string by numbering every
addable location (POI or route/railway stop) according to its **position**
in the data — the order categories appear in `CATEGORIES`, and the order
each location appears within its category's data array (`ROUTES`,
`RAILWAYS`, `DISTILLERIES`, `CASTLES`, `VIEWPOINTS`, `CAMPSITES`,
`FREECAMPS`, `AIRES`, `WATERPOINTS`, `ANCIENT`, `WILDLIFE`, `BREWERIES`,
`BEACHES`, and each route/railway's `stops` array).

`namibia/index.html` has the same feature and the same rule, for its own
arrays: `TRIP` and `ROUTES` (and each entry's `stops`), `LANDSCAPES`, `WILDLIFE`,
`WATERHOLES`, `CULTURE`, `PARKS`, `TOWNS`, `FUEL`, `LODGES`, `CAMPSITES`,
`VIEWPOINTS`, `BORDERS`. Each map has its own `PATH_CODE_VERSION`.

Codes generated from these positions only stay valid if that ordering
never changes. Because of this, when editing any of these arrays:

- **Always append new entries at the end** of their array (or add a new
  category at the end of `CATEGORIES`). Never insert in the middle.
- **Never reorder or delete existing entries.** If an entry is wrong,
  correct its fields in place — don't remove and re-add it, and don't
  move it elsewhere in the array.
- **Never reorder the keys in `CATEGORIES`.**

If a location genuinely needs to be removed, prefer leaving a tombstone
(e.g. an `archived: true` flag it's filtered out of the UI) over deleting
its array entry, so it doesn't shift the position of everything after it.

If this discipline is ever broken (e.g. a bulk data cleanup reorders
things), bump the path-code format's data-version tag so previously
issued codes are detected as stale instead of silently resolving to the
wrong location.
