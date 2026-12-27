# Official state data for rest areas, plazas, text stops, truck parking and weigh stations

One file per state and layer: `<ST>-rest.geojson`, `<ST>-weigh.geojson`, written by that state's fetch script.
When a file is here, `scripts/build_stops.py` uses it instead of OpenStreetMap for that state. See docs/state-queue.md.

Hand-made files (no fetch script; edit by hand):
- `VA-weigh.geojson`: 12 of Virginia DMV's 13 Motor Carrier Service Centers, 19 points. DMV's location pages (the FOIA answer of Dec 22, 2026 pointed to them) give one mile marker or address each; on Dec 26, 2026 each lot was placed by hand on USGS aerial photos (public domain), including the opposite side of the seven interstate stations, which DMV's pages don't list (the owner reported the northbound I-81 lot at Stephens City). Not placed: Hollins (US 11, 8 mi north of Roanoke): no lot that is clearly it in the photos.
- `OH-weigh.geojson`: 11 stations. The Ohio State Highway Patrol says it has 11 fixed scale facilities; its Truck Drivers Guidebook gives county mile points for them. Left out because they look retired (in older lists, not among the 11): I-70 EB Guernsey, I-71 SB Clinton and Ashland, I-75 NB Wood, I-77 SB Tuscarawas. Placed by hand on USGS aerial photos, Dec 26, 2026. The choice of 11 was cross-checked with current public lists; a driver's report beats it.
- `PA-weigh.geojson`: 13 of the State Police weigh stations on PennDOT's "Planned Additional Truck Parking Locations" list (2026), placed on USGS aerial photos or at FHWA's survey points, Dec 26, 2026. Not placed: PA 100 NB (Chester County) and US 222 NB (Berks County), no lot that is clearly it. Pennsylvania also weighs trucks with portable scales in rest areas, which are not on the map.
