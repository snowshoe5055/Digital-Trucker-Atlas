# Official state data for rest areas, plazas, text stops, truck parking and weigh stations

One file per state and layer: `<ST>-rest.geojson`, `<ST>-weigh.geojson`, written by that state's fetch script.
When a file is here, `scripts/build_stops.py` uses it instead of OpenStreetMap for that state. See docs/state-queue.md.

Hand-made files (no fetch script; edit by hand):
- `VA-weigh.geojson`: all 13 of Virginia DMV's Motor Carrier Service Centers, 20 points. DMV's location pages (the FOIA answer of Dec 22, 2026 pointed to them) give one mile marker or address each; on Dec 26, 2026 each lot was placed by hand on USGS aerial photos (public domain), including the opposite side of the seven interstate stations, which DMV's pages don't list (the owner reported the northbound I-81 lot at Stephens City). Hollins (US 11) is the scale house beside the northbound lanes at 352 Lee Hwy, Roanoke; the owner gave the address on Dec 26, 2026.
- `OH-weigh.geojson`: 11 stations. The Ohio State Highway Patrol says it has 11 fixed scale facilities; its Truck Drivers Guidebook gives county mile points for them. Left out because they look retired (in older lists, not among the 11): I-70 EB Guernsey, I-71 SB Clinton and Ashland, I-75 NB Wood, I-77 SB Tuscarawas. Placed by hand on USGS aerial photos, Dec 26, 2026. The choice of 11 was cross-checked with current public lists; a driver's report beats it.
- `PA-weigh.geojson`: 15 of the State Police weigh stations on PennDOT's "Planned Additional Truck Parking Locations" list (2026), placed on USGS aerial photos or at FHWA's survey points, Dec 26, 2026. US 222 NB (Berks County) is between the Lancaster County line and the Adamstown/Knauers exit, as PennDOT's 2025 project notice says. PA 100 NB (Chester County) is the strip at Marchwood Road. Pennsylvania also weighs trucks with portable scales in rest areas, which are not on the map.

Corrections to FHWA's truck parking survey (real plaza names, closed plazas, weigh stations listed as "Truck Facility 14") are in
`data/federal-stop-fixes.json`, not here.

Weigh stations still to place (looked for on USGS aerial photos Dec 26, 2026, no scale lot found yet):
- Mississippi: MS 35 Sandy Hook (maybe the wide spot at 31.01674, -89.79608) not confirmed; and MS 24/33 Centreville (the owner said the paved lot at 31.0771, -91.07215 isn't it)

Rhode Island: the State Police scale at Richmond is from news reports and the federal survey, not a published list.

`data/stop-moves.json` puts rest areas and truck parking on their own lot where the source's point is on the highway, on the wrong side
or stacked on another one (checked Dec 27, 2026). If a source later moves its point, the job log lists it as "no longer at the old spot".

`data/stop-checks.json` has the places checked on aerial photos in states without a file here, and the OpenStreetMap "weigh stations"
that aren't: most were pay scales at truck stops, which `scripts/build_stops.py` now leaves out in every state.

New York (Dec 26, 2026): no regular scale houses. Police use rest areas with portable scales, so those lines are in
`data/rest-area-notes.json`. `NY-weigh.geojson` holds the one inspection station NYSDOT places by exits (I-495 WB Huntington, put on its
pull-off from the USGS photo). NYSDOT says there are three more on the Long Island Expressway but doesn't say where. The four
OpenStreetMap "weigh stations" were left out: on the photos they are a truck yard, a landfill and other private lots.

North Carolina: the Highway Patrol's page (ncshp.gov/ncshp/commercial-vehicles/weigh-stations) lists eight stations by road and distance;
each side was placed on its lot from USGS aerial photos. Mississippi: no agency list found. Station names come from truck scale lists
(J. J. Keller, checked against Drivewyze's); only stations whose lot shows on the aerial photo were put in.

Michigan (Dec 27, 2026): 13 signs for eight of the nine stations on the State Police list (michigan.gov/msp, Commercial Vehicle Enforcement
Division). The page gives only route and direction, so mile markers came from trucker lists and each lot from USGS aerial photos.
Powers has a street address (W3864 US 2/41). Not placed: Mackinac Bridge (I-75). No scale lot shows on the photo, and the owner said the toll plaza isn't it.
Grass Lake westbound was first put about 3.5 miles too far west (at mile 147) on Dec 26; corrected Dec 27.

Dec 27, 2026: Connecticut, Maine and New Jersey now have every station on their agencies' lists, and the older signs there were
checked against mile markers. The owner confirmed two
more on Dec 27, 2026: PA 100 NB at Marchwood Road, and US 40 in Cecil County, Maryland (both sides; not on SHA's list of stations).

Alaska (Dec 27, 2026): the nine fixed stations and mileposts in Alaska DOT&PF's Commercial Vehicle Safety Plans, each placed from
OpenStreetMap or USGS aerial photos and cross-checked with Google Maps. Mississippi gained Olive Branch (both sides) and
Crossroads the same day. Left out: US 82 WB Greenville (lot at 33.32246, -91.11618). It is on J. J. Keller's list but not Drivewyze's, and
the owner said it doesn't look in use.

Alabama, Vermont and West Virginia (Dec 27, 2026): no agency list found, so trucker lists (Drivewyze, Fleetworthy, Trucker Path,
J. J. Keller, coopsareopen.com), each lot checked on USGS aerial photos; they are in `data/stop-checks.json`. Alabama has one regular station, I-20 WB
Heflin (Cleburne County); the rest of the state is weigh-in-motion and portable scales. Vermont weighs mostly with mobile crews at
parking areas; Fair Haven and Putney SB are the fixed ones. I-70 WB Wheeling, West Virginia is on
only one old list; the owner confirmed it on Dec 27, 2026.

Arkansas (Dec 27, 2026): the eight stations on the Arkansas Highway Police page (ardot.gov, command staff), with mile markers from the
state's permit rules, each placed from USGS aerial photos and cross-checked with Google Maps.

Missouri (Dec 27, 2026): the ten stations on the State Highway Patrol's current Scale House Locations page, each side placed from USGS
aerial photos and cross-checked with Google Maps. Not on that page any more, and marked permanently closed on Google Maps: I-35 Kearney,
I-49 Harrisonville, I-155 Caruthersville. I-29 NB Platte City isn't on the
page either, but the owner confirmed it's in use. I-44 EB Joplin (mile 2) is on the page; the photo shows only the welcome center lot and the
owner said there's no scale there: left out.

Iowa (Dec 27, 2026): `IA-rest` and `IA-weigh` are written by `scripts/fetch_iowa.py` from Iowa DOT's Rest_Areas_All layer: 52 rest, parking and
welcome areas and 11 scales. The scales match the 11 in Iowa DOT's May 2026 parking study and the Highway Patrol's count, and each was checked on USGS
aerial photos.

Minnesota (Dec 27, 2026): `MN-weigh` is made by hand: the nine stations on MnDOT's weigh station page. Seven are placed from MnDOT's facilities layer;
Red River (Moorhead) and Carlton northbound from USGS aerial photos (OpenStreetMap has a scale at the same Carlton spot).
Carlton southbound isn't on MnDOT's page: placed from the photo and confirmed by the owner, who also confirmed Red River and Carlton northbound. `MN-rest` is written by
`scripts/fetch_minnesota.py` from MnDOT's REST_AREAS layer, with truck spaces from the federal truck parking survey.

Washington (Dec 29, 2026): `WA-rest` and `WA-weigh` are written by `scripts/fetch_washington.py`. Rest areas are WSDOT's active safety rest areas (two sites that
are not stops left out), with truck spaces from WSDOT's 2024 truck parking list. Weigh stations are the State Patrol's scale houses and portable scale
sites as mapped by the Puget Sound Regional Council; most of the small ones open only now and then.

Idaho (Dec 29, 2026): `ID-rest` and `ID-weigh` are written by `scripts/fetch_idaho.py` from ITD's rest area and port of entry layers, with truck spaces from
the federal truck parking survey. ITD's 209 rover (portable scale) spots are left off.

`PA-ramp.geojson`: 28 runaway truck ramps from PennDOT's road segments (state routes 9300-9399), written by `scripts/fetch_pa_dc.py`. Each point is the ramp entrance. `r` is the highway, `c` the place, `to` the way the ramp points, `id` PennDOT's county code and route number.
The owner confirmed the PA 93, US 40 and PA 711 ramps, and the OpenStreetMap ramp near Waynesboro, VA (38.03281, -78.81133), on Dec 27, 2026.

`VA-ramp`, `WV-ramp` and `MD-ramp` (Dec 27, 2026) are made by hand. No state list was found for any of the three, so the ramps come from OpenStreetMap
(`highway=escape`). Each point is the ramp entrance. Road names are from the USGS topographic map, and each ramp was looked at on USGS aerial photos, except:
the US 33 ramp west of Swift Run Gap is mostly hidden by trees; the first two I-77 Fancy Gap ramps look grown over; and the US 250 Afton one is newer than the photos (VDOT news, April 2024).
The US 33 eastbound ramp west of Stanardsville, VA is at the spot the owner gave (38.32260, -78.47693, approximate); trees hide it on the aerial photos, but a March 2026 street photo he sent shows the ramp sign and the ramp on the right.
On Dec 27, 2026 the owner confirmed five of them: I-68 westbound and MD 135 (MD), the first two I-77 Fancy Gap ramps and US 33 westbound (VA).

`AZ, CO, ID, MA, MT, NM, NV, OR, SD, TX, UT, WA, WY-ramp` (Dec 27, 2026) are made by hand, because the monthly OpenStreetMap download only covers finished states.
Points are ramp entrances from OpenStreetMap `highway=escape`; some lines there are drawn backwards, so doubtful ones were checked on USGS aerial photos and turned around.
Colorado's 13 are the same 13 as Colorado DOT's published list. Utah: 15 of 17 are on Utah DOT's asset layer (ATOM, RUNAWAY TRUCK); the other two are on US 191 north of Vernal.
Left out: OpenStreetMap ways that are not ramps (US 93 Wikieup AZ; CO 149 near Creede; two oilfield tracks in New Mexico near 36.52, -107.33).
The owner confirmed UT 20, the two extra US 191 ramps, MA 2 Williamstown and WA 22 Prosser on Dec 27, 2026.
Not placed: UT 167 (Trappers Loop, 41.24113, -111.77459 near mile 10.6) is on Utah DOT's list, but the owner saw no ramp there and none shows on the photos of the grade.

`AL, AR, CA, CT, GA, IA, IN, KY, MI, MN, NC, NY, PR, TN, VT-ramp` (Dec 27, 2026) are made by hand: ramps from OpenStreetMap, moved to their entrance and given
a road name and place from the USGS topographic map. `src` says which were seen on USGS aerial photos. These files replace the monthly OpenStreetMap ramps, so new ones have to be added here.
California: the CHP's April 2026 General Order 100.73, Annex A, lists 15 Caltrans ramps; all 15 are here. Montgomery Creek (CA 299) was placed from its post mile and the photo.
Oregon Mountain (CA 299, post mile 47.13) was found on USGS ground-height maps and confirmed by the owner on Dec 27, 2026. The wide spot at 40.74086, -123.00374 is only an emergency pull-off.
Left out, not truck ramps: Sonoma Raceway run-offs (CA), Epping dragway (NH, `NOT_RAMPS` in build_stops.py), a brake check pull-off on NY 12 near Paris Hill (NY),
and a second line for the same US 101 ramp (CA).
The owner confirmed on Dec 27, 2026: Montgomery Creek (CA 299), US 221 North Cove and US 23/441 Cowee Gap (NC), PR-10 Ponce and PR-172 Caguas (18.20580, -66.07256).
Also confirmed by the owner on Dec 27, 2026: AR 7 near Jasper, US 64 Winding Stair Gap second ramp (NC), US 431 Guntersville (AL, moved to his spot) and US 27 Alt / GA 85 (GA, the bed is in the center of the road; moved to where it starts).
Checked, no ramp found: I-26 Saluda Grade (NC) and the US 25 grade below the NC line (SC).

Utah (Dec 29, 2026): `UT-weigh` is by hand: UDOT's ports of entry layer and truck parking list, each lot found on USGS aerial photos (Peerless sits at US 6 mile 237, one lot on each side, not at mile 231 as the parking list says). Rest areas stay on the federal survey, with UDOT's space counts for Perry and Jeremy Ranch; Tie Fork and Horse Canyon on US 6 are in `data/stop-checks.json`.

Wisconsin (Dec 29, 2026): `WI-rest` and `WI-weigh` are written by `scripts/fetch_wisconsin.py` from WisDOT's rest area and SWEF layers. WisDOT has the two Menomonie rest areas (61 eastbound, 62 westbound) on each other's lot; the script puts them right (USGS aerial photo).

Arizona (Dec 29, 2026): `AZ-rest` and `AZ-weigh` are written by `scripts/fetch_arizona.py`. Rest areas: ADOT's layer. Ports of entry: ADOT's port page for names and hours, highway lots placed by hand on USGS aerial photos.

Texas (Dec 30, 2026): `TX-rest` and `TX-weigh` are written by `scripts/fetch_texas.py`. Rest areas: TxDOT's safety rest area layer, truck spaces and the exact lot from TxDOT's truck parking inventory (the rest area layer's own points sit where the entrance ramp starts). Weigh stations: no official list exists, so the 15 lots were placed by hand on USGS aerial photos.

Oklahoma (Dec 30, 2026): `OK-rest` and `OK-weigh` are written by `scripts/fetch_oklahoma.py`. Rest areas and turnouts with truck spaces: ODOT's 2019 rest area parking layer (I-40 mile 197 is closed and left out). Welcome centers, turnpike plazas, I-35 mile 225 and I-40 Sequoyah County: FHWA's survey and OpenStreetMap, each lot found on USGS aerial photos; the Stroud plaza was rebuilt in 2025, its dot is approximate. Weigh stations: ODOT's port of entry layer, only those "in operation", put on the lot from the aerial photos.

New Mexico (Dec 30, 2026): `NM-weigh` is written by `scripts/fetch_new_mexico.py`. Ports of entry: names and hours from NMDOT's port page, each lot found on USGS aerial photos (NMDOT's own port and rest area layers are drawn to one side of the road). Other weigh stations come from the "weigh station" signs in NMDOT's sign list; where the photo shows only a wide shoulder, the dot is on the sign.

Kansas (Dec 30, 2026): `KS-rest` and `KS-weigh` are written by `scripts/fetch_kansas.py`. Rest areas: KDOT's rest area layer (its points sit on the highway), each lot found on USGS aerial photos, mile markers from FHWA's survey. Turnpike service areas: FHWA's survey and OpenStreetMap (Matfield Green was missing from the survey). Weigh stations: the eight on the Kansas Highway Patrol's page, each scale found on USGS aerial photos; the hours are the ones on that page.

Colorado (Dec 30, 2026): `CO-weigh` is written by `scripts/fetch_colorado.py`: the ten ports of entry on the State Patrol's list, 17 scales, from CDOT's port of entry layer, each found on USGS aerial photos. CDOT's layer still calls Platteville a future site, but the port is on the photos and on the State Patrol's list. Rest areas come from FHWA's survey.

Nebraska (Dec 30, 2026): `NE-rest` and `NE-weigh` are written by `scripts/fetch_nebraska.py`. Rest areas: NDOT's layer; truck spaces from NDOT's 2024 rest area report. The two Sidney rest areas closed for rebuilding in 2024 and we couldn't confirm that they are open again, so they say so and have no space count. The new Ogallala rest areas: eastbound opened in December 2022 (61 truck stalls), westbound in November 2026. Weigh stations: the State Patrol's list of scales, each found on USGS aerial photos by milepost.
