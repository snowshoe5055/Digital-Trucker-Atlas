# Official state data for rest areas, plazas, text stops, truck parking and weigh stations

One file per state and layer: `<ST>-rest.geojson`, `<ST>-weigh.geojson`, written by that state's fetch script.
When a file is here, `scripts/build_stops.py` uses it instead of OpenStreetMap for that state. See docs/state-queue.md.

Hand-made files (no fetch script; edit by hand):
- `VA-weigh.geojson`: 12 of Virginia DMV's 13 Motor Carrier Service Centers, 19 points. DMV's location pages (the FOIA answer of Dec 22, 2026 pointed to them) give one mile marker or address each; on Dec 26, 2026 each lot was placed by hand on USGS aerial photos (public domain), including the opposite side of the seven interstate stations, which DMV's pages don't list (the owner reported the northbound I-81 lot at Stephens City). Not placed: Hollins (US 11, 8 mi north of Roanoke): no lot that is clearly it in the photos.
