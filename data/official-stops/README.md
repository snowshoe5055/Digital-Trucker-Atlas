# Official state data for rest areas, plazas, text stops, truck parking and weigh stations

One file per state and layer: `<ST>-rest.geojson`, `<ST>-weigh.geojson`, written by that state's fetch script.
When a file is here, `scripts/build_stops.py` uses it instead of OpenStreetMap for that state. See docs/state-queue.md.

Hand-made files (no fetch script; edit by hand):
- `VA-weigh.geojson`: Virginia DMV Motor Carrier Service Centers on interstates (7 of 13), from DMV's location pages (the FOIA answer of Dec 22, 2026 pointed to them), placed at VDOT's mile marker sign for the listed mile (VDOT Mile_Marker_Signs layer), so within about half a mile. Not yet placed: Aldie (US 50 at Gilberts Corner), Dahlgren (US 301, 1 mi south of Maryland), Hollins (US 11, 8 mi north of Roanoke), Middletown (US 11 across from the I-81 scales), New Church (US 13, 1.85 mi south of Maryland), Suffolk (US 58, 1.32 mi west of Chesapeake).
