# Official state data for rest areas, plazas, text stops, truck parking and weigh stations

One file per state and layer: `<ST>-rest.geojson`, `<ST>-weigh.geojson`, written by that state's fetch script.
When a file is here, `scripts/build_stops.py` uses it instead of OpenStreetMap for that state. See docs/state-queue.md.

Hand-made files (no fetch script; edit by hand):
- `VA-weigh.geojson`: 12 of Virginia DMV's 13 Motor Carrier Service Centers, 19 points. DMV's location pages (the FOIA answer of Dec 22, 2026 pointed to them) give one mile marker or address each; on Dec 26, 2026 each lot was placed by hand on USGS aerial photos (public domain), including the opposite side of the seven interstate stations, which DMV's pages don't list (the owner reported the northbound I-81 lot at Stephens City). Not placed: Hollins (US 11, 8 mi north of Roanoke): no lot that is clearly it in the photos.
- `OH-weigh.geojson`: 11 stations. The Ohio State Highway Patrol says it has 11 fixed scale facilities; its Truck Drivers Guidebook gives county mile points for them. Left out because they look retired (in older lists, not among the 11): I-70 EB Guernsey, I-71 SB Clinton and Ashland, I-75 NB Wood, I-77 SB Tuscarawas. Placed by hand on USGS aerial photos, Dec 26, 2026. The choice of 11 was cross-checked with current public lists; a driver's report beats it.
- `PA-weigh.geojson`: 13 of the State Police weigh stations on PennDOT's "Planned Additional Truck Parking Locations" list (2026), placed on USGS aerial photos or at FHWA's survey points, Dec 26, 2026. Not placed: PA 100 NB (Chester County) and US 222 NB (Berks County), no lot that is clearly it. Pennsylvania also weighs trucks with portable scales in rest areas, which are not on the map.

Corrections to FHWA's truck parking survey (real plaza names, closed plazas, weigh stations listed as "Truck Facility 14") are in
`data/federal-stop-fixes.json`, not here.

Weigh stations still to place or check on USGS aerial photos (lists found Dec 26, 2026):
- Connecticut DMV: I-84 EB Danbury, I-95 NB Greenwich, I-91 NB Middletown, I-84 WB Union, I-95 NB (and SB) Waterford
- Maine State Police: I-95 NB York, SB Kittery, SB Sidney (mile 117), SB Old Town (mile 199)
- New Jersey State Police: I-78 EB/WB Greenwich (MP 6), I-80 EB Knowlton (MP 2.3), I-287 NB Piscataway (MP 9.3), I-295 NB Carneys Point (MP 3.5) and Springfield (MP 49.9)
- Michigan State Police: I-96 Fowlerville and Ionia, I-94 Grass Lake and New Buffalo (both ways), I-75 Monroe (both), Pontiac SB, Mackinac Bridge, I-69 NB Coldwater, US 2/41 Powers. The three OpenStreetMap points in Michigan match none of these.
- Tennessee Highway Patrol: I-24 WB mile 115 (Coffee County); the other five are in FHWA's survey
- Alaska DOT&PF: nine stations; Potter (Seward Hwy MP 114), Ester (Parks Hwy MP 351) and one Glenn Hwy side are missing
- Mississippi: I-10, I-20, I-55 and I-59 stations, both sides
- Rhode Island: I-95 SB Richmond; Maryland: US 40 Hatem Bridge
- Service plazas: Ohio Turnpike Blue Heron/Wyandot (MP 76.9) and Erie Islands/Commodore Perry (MP 100); Mass Pike Lee, Blandford, Ludlow (both ways)

New York (Dec 26, 2026): no regular scale houses. Police use rest areas with portable scales, so those lines are in
`data/rest-area-notes.json`. `NY-weigh.geojson` holds the one inspection station NYSDOT places by exits (I-495 WB Huntington, put on its
pull-off from the USGS photo). NYSDOT says there are three more on the Long Island Expressway but doesn't say where. The four
OpenStreetMap "weigh stations" were left out: on the photos they are a truck yard, a landfill and other private lots.
