# Scotland's Scenic Map

An interactive map of Scotland for planning a road trip — driving routes, scenic
railways, distilleries, castles, viewpoints, campsites, wild-camping spots, aires,
water points, ancient sites, wildlife, breweries and beaches.

**Live: https://mstevana.github.io/scotland/**

## What it does

- Toggle categories on and off; filter locations by name.
- Build a path by adding stops from any location's map popup, reorder it by
  dragging, and see the route snapped to real roads with per-leg distance and
  driving time, plus a total.
- Long-press stops in the path to mark them as dividers, splitting the route into
  segments with their own distance and time.
- Share or re-enter a path with a short code, or via the `?path=` link.
- Your path, marks and category selection are remembered in the browser.

Mobile gets a four-tab layout (Categories / Map / Locations / Selected); desktop
shows the three columns side by side.

## Development

`index.html` is the entire application — one self-contained file, no build step.
Open it in a browser to run it.

Routing (road-snapped paths, distances and times) uses the public OSRM demo
server; the map tiles come from CARTO, with a bundled static image as a fallback
when tiles can't be reached.

See `CLAUDE.md` before editing the location data — the arrays are append-only, as
the shareable path codes encode positions within them.

## Namibia map

`namibia/` holds a sibling map for a Namibia road trip, in Italian:
**https://mstevana.github.io/scotland/namibia/**

It is built to be used with no signal. Add it to the phone's home screen (on
iPhone: Safari → Share → Add to Home Screen), open it once while online, and
from then on it starts and works offline:

- a built-in base map (borders, parks, pans, rivers, towns and the whole road
  network, tar and gravel) drawn on the device;
- distances and driving times computed on the device over that road network;
- the detailed online map tiles (OpenStreetMap) are kept as you view them, and
  can be downloaded in bulk for the whole country or along your path (personal
  use only: the OSM tile policy discourages bulk downloads).

Map data comes from Overture Maps (OpenStreetMap contributors, ODbL) and
Natural Earth; detailed tiles from OpenStreetMap. See `namibia/tools/README.md` for
regenerating the base map.

## History

This app previously lived at `mstevana/mstevana.github.io` as `scotland.html`;
that repository holds the commit history from before the move.
