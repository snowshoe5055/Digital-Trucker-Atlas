# State queue (2 states a day)

Worked by the daily scheduled task, top to bottom: the first 2 unchecked lines each day.
A line marked (SOLO DAY) is a big state and gets a day to itself: do it alone, and never pair it with the line before it.
Tick a line (`- [x]`) and add the date and a few words when it's done. Edit the order freely.

**Every state, every day (added Dec 11):** also look up the state's chain law (when and where chains
are required, which vehicles) and its seasonal or spring frost-law weight limits (dates, roads, how much
weight is cut). Put them in `data/state-limits.json` under that state as `"chain"` and `"frost"` (a short
plain sentence each, cited in `sources`), or `"None found"` when the state has none. Only from the state's
statute or DOT page, like the rest of the limits. The Limits panel shows both rows.

**Rest areas, service plazas, truck parking, weigh stations, runaway truck ramps (added Dec 12): the STATE'S OWN DATA FIRST.**
For every state, look for what the state itself publishes: rest areas, travel/service plazas, text stops,
truck parking (including TPIMS live-parking sites), weigh stations / ports of entry, runaway truck ramps
(no federal list exists; e.g. Utah's UDOT ATOM layer 14 "RUNAWAY TRUCK"). State DOT or turnpike open
data, GIS layers or official lists. If it's openly licensed, add a fetch to the state's script that writes
`data/official-stops/<ST>-rest.geojson`, `<ST>-weigh.geojson` and/or `<ST>-ramp.geojson` (points; keys k rest|plaza|text|parking,
n name, d direction, p truck spaces, t toilets, src source name). `scripts/build_stops.py` then uses ONLY the
state's data for that state and leaves OpenStreetMap out. OpenStreetMap is the fallback: it fills in automatically
for states (or layers) with no official data, from the state file the job already downloads, so keep every state
in the OpenStreetMap loop. Report for each state which source each layer came from and the counts. Location only:
whether a scale is open is not public data.

**Truck speed limits, truck lane rules, idling rules (added Dec 12):** for every state, from its own law or DOT
page, add to `data/state-limits.json` as `"speed"` (truck speed limits where lower than cars, e.g. "55 mph on
all roads"), `"lanes"` (left-lane or lane restrictions for trucks, where and how signed) and `"idle"` (idling
limit, exceptions, and the big cities with their own rules). A short plain sentence each, cited in `sources`,
or "None found". The EPA's compilation of anti-idling rules can be a starting point, but it may be dated, so
confirm with the state's current law. States done before Dec 12 get these in the backfill days.

**Low clearances, state and city (added Dec 12):** the federal bridge inventory often misses railroad bridges
over local streets. For every state, look for the state DOT's own posted-height or clearance layer (like NYSDOT's
Commercial Vehicle Data Feed or INDOT's clearances), and for each big city, its own low-clearance or underpass
list (like Chicago's height limits or San Francisco's "Clearance Heights - Bridges and Underpasses", data.sf.gov
eb2x-6eay, PDDL). Add them to STATE_CLEARANCE_FILES in index.html; they replace the federal sign at the same bridge.

**Clearance locations, approximate note (added Dec 15):** tapping a clearance shows its coordinates with a Copy
button (for Street View). Federal bridge inventory (NBI) points and OpenStreetMap road (way) clearances also say
"Approximate location" (`coordsApproximate()` in index.html). Whenever a state's or city's own clearance data with
accurate bridge locations is added (STATE_CLEARANCE_FILES), make sure it replaces the NBI sign at that bridge so the
approximate note goes away there: check that `nearStateSpot()` catches the matching NBI points (widen the distance
for that source if its points sit a little off the NBI ones), and never mark the new source approximate. If a
source turns out to be only roughly placed, add it to `coordsApproximate()` instead.

**README states table (added Dec 16):** when a state is done, update its row in the README's "States on the map"
table (flag pictures are in docs/flags) with a few words on what's on the map for it, and the count in the line above.

**Kingpin rule, search tip (added Dec 11):** before marking a state's kingpin (`kpra`) as "Not set", search
for "kingpin", "king pin", "wheelbase" AND "bridge law" (many states and drivers call it the bridge law), and
read the state DOT's motor carrier or truck size handbook, not just the statute. Maryland's 41 ft rule is only
in its SHA handbook (Ch. XII C.3), not in the length statute.

- [x] Ohio: OpenStreetMap no-truck streets; recheck ODOT for truck bans; Columbus, Cleveland, Cincinnati (OKI freight map); APU rule. Done 2026-12-12: OpenStreetMap no-truck streets (map squares); ODOT and the cities have no truck restriction layers; OKI freight layers have no license; no APU allowance in Ohio law; Limits panel weights, chains, thaw cuts
- [x] Pennsylvania: OpenStreetMap no-truck streets (local town bans); Pittsburgh. Done 2026-12-12: OpenStreetMap no-truck streets (map squares); Pittsburgh/WPRDC has no truck data; Limits panel axle weights, chains (winter tiers), spring postings
- [x] Kentucky: KYTC truck data; Louisville, Lexington; APU rule. Done 2026-12-13: KYTC truck network (designated routes, no-truck roads) and weight classes in map squares; OpenStreetMap no-truck streets; Louisville and Lexington have no truck data; Limits panel complete incl. 400 lb APU, speed, lanes, idling
- [x] Michigan: MDOT truck network/restrictions (seasonal weight is not permanent); Detroit, Grand Rapids; APU rule. Done 2026-12-13: MDOT's truck map layer is the seasonal network only, so OpenStreetMap no-truck streets; MDOT rest areas (official stops); Detroit/Grand Rapids no GIS (SEMCOG truck routes need license check); no APU allowance; Limits panel complete incl. spring cuts, speed, lanes
- [x] Michigan/Kentucky leads (Dec 13): SEMCOG All-Season Truck Routes (Detroit area) if its copyright license allows reuse; Detroit's Oct 2025 Southwest truck ban streets (detroitmi.gov/node/98251) could go in fetch_manual.py; KYTC rest areas are only on a test server (test-maps.kytc.ky.gov RestAreaLocations): use it when a production copy appears. Done 2026-12-15: SEMCOG truck routes not used (needs a signed copyright agreement; seasonal planning layer, SEMCOG says it designates nothing); Detroit's Southwest truck ban streets added to fetch_manual.py (11 of 13 stretches placed; Vernor Woodmere-Dix and Springwells need a hand check of the cross-street names); KYTC rest areas found in production on ArcGIS Online (27 places, official-stops KY-rest)
- [x] Georgia: OpenStreetMap no-truck streets; Atlanta Freight ATL ordinance; Savannah. Done 2026-12-15: OpenStreetMap no-truck streets (4,644 pieces; Geofabrik was unreachable in the first Dec 15 run, arrived in the evening run); I-285 through-truck ban (O.C.G.A. 40-6-51) hand-added; GDOT GIS not used (terms forbid altering without written consent; email draft made); Atlanta, Savannah, Augusta, Macon have no truck GIS (Atlanta Freight ATL route list is only in council PDFs); Columbus has a truck route layer with no license (email draft made); Limits panel complete (20,340 lb single, 40,680 lb tandem off Interstates, no kingpin rule, chains in declared winter emergencies, lanes, Atlanta idling)
- [x] Tennessee: OpenStreetMap no-truck streets; Nashville, Memphis (city data needs a login), Knoxville, Chattanooga. Done 2026-12-15 (owner asked to run it early): OpenStreetMap no-truck streets; TDOT sign inventory low clearance signs at structures (open data); TDOT has no truck route layer; Memphis truck route layer is public now but has no license (email draft made); Nashville, Knoxville, Chattanooga no truck data; Limits panel fixed (52 ft kingpin-to-rear, 41 ft KPRA over 48 ft trailers, lanes, no chain/frost/idle rules)
- [x] Florida (lead: agricultural interdiction stations, where trucks must stop: find FDACS's official list/GIS): FDOT truck data; Miami, Tampa, Orlando, Jacksonville. Done 2026-12-16 (owner asked to start early): OpenStreetMap no-truck streets; FDOT truck lane rules (12 signed stretches), FDOT weigh stations, rest areas and Turnpike plazas (official stops), Tampa truck routes/no-truck/no-hazmat streets (city: free to copy); FDOT posted bridges server not reachable (lead); no FDOT 48-57 ft restricted roads list or STAA layer; Miami-Dade bridge loads 'all rights reserved', Orlando none, Jacksonville truck route system PDF only (email draft); ag stations: official list of 24 (FAC 5A-16.003, addresses only) in the Limits panel; Limits panel fixed (22,000/44,000 lb incl. tolerance, idling rule repealed 2012)
- [x] Alabama: ALDOT truck data; Birmingham, Montgomery, Mobile. Done 2026-12-16 (owner asked to start early): OpenStreetMap no-truck streets; ALDOT has no truck route/restriction data (posted bridges layer is from 2017, no license, server unreachable: email draft to ALDOT public records); ALGO Traffic live only; Birmingham, Montgomery, Mobile, Huntsville no truck GIS; Mobile tunnels already in the tunnels and hazmat layers; Limits panel complete (no Interstate tolerance, 10% off Interstates, hazmat 55 mph, left-lane 1.5 mile rule)
- [ ] Mississippi: MDOT truck data; Jackson
- [ ] Louisiana: DOTD truck data; New Orleans, Baton Rouge; APU rule
- [ ] Arkansas: ARDOT truck data; Little Rock; APU rule
- [ ] Missouri: MoDOT truck data; St. Louis, Kansas City
- [ ] Iowa: Iowa DOT truck data; Des Moines 511 lead (Dec 18): CARS-Hub XML feeds (iowadot.gov/511/XMLRequestForm, login by request) include size and weight restrictions for IA, NE, MN, KS, IN; terms require the user to indemnify Iowa DOT (owner decides).
- [ ] Minnesota: MnDOT truck data (check the GIS Commons lead); Minneapolis, St. Paul
- [ ] Wisconsin: WisDOT designated highway maps; Milwaukee, Madison 511 lead (Dec 18): 511wi.gov developer API (free key) has truck parking and TPIMS static/dynamic; read the Developers Access Agreement PDF first.
- [ ] (SOLO DAY) Texas: TxDOT truck data; Houston, Dallas, San Antonio, Austin, El Paso
- [ ] Oklahoma: OpenStreetMap no-truck streets; Oklahoma City, Tulsa; finish Limits panel (kingpin, doubles, overall)
- [ ] Kansas: KDOT truck data; Wichita, Kansas City KS
- [ ] Nebraska: NDOT truck data; Omaha, Lincoln
- [ ] South Dakota: SDDOT truck data; Sioux Falls; finish Limits panel
- [ ] North Dakota: NDDOT truck data; Fargo; finish Limits panel
- [ ] Colorado: CDOT truck data (chain law corridors are seasonal, not permanent); Denver
- [ ] New Mexico: NMDOT truck data; Albuquerque; finish Limits panel
- [ ] Arizona: ADOT truck data; Phoenix, Tucson; finish Limits panel
- [ ] Utah (lead: UDOT ATOM layer 14, runaway truck lanes): UDOT truck data; Salt Lake City; finish Limits panel
- [ ] Nevada: NDOT truck data; Las Vegas, Reno; finish Limits panel 511 lead (Dec 18): nvroads.com has truck parking and rest areas, but developer keys are paused (NDOT review).
- [ ] Idaho (lead: ITD GDWarehouse/Freight_And_Rail has VerticalClearance, WeightCapacity, DesignatedRoutes129k layers): ITD truck data (129,000 lb routes); Boise; finish Limits panel 511 lead (Dec 18): 511.idaho.gov developer API (free key) has truckrestrictions, weighstations, runaway truck ramps, rest areas; terms shown only at signup (read them first).
- [ ] Montana: MDT truck data; Billings; finish Limits panel
- [ ] Wyoming: WYDOT truck data; Cheyenne; finish Limits panel
- [ ] Oregon (lead: ODOT state chain-up areas, PDF only, 2016: https://egov.oregon.gov/odot/Documents/state_chainup_areas_2016_reduced.pdf): ODOT truck data; Portland; finish Limits panel
- [ ] Washington (lead: WSDOT statewide GIS layers catalog https://wsdot.wa.gov/about/transportation-data/statewide-gis-maps-data-layers): WSDOT truck restrictions (data.wsdot.wa.gov TravelInfoTruckRestrictions); Seattle, Tacoma, Spokane; finish Limits panel 511 lead (Dec 18): WSDOT Traveler Information API (wsdot.wa.gov/traffic/api, free access code by email) has Commercial Vehicle Restrictions with an IsPermanentRestriction flag, height/width/length/weight limits, and Bridge Clearances; terms allow display/redistribution with credit "Data provided by WSDOT" (wsdot.wa.gov/about/policies/use-travel-information).
- [x] (SOLO DAY) California (leads: San Francisco clearance heights data.sf.gov eb2x-6eay; Caltrans chain control areas/signs https://cwwp2.dot.ca.gov/documentation/cc/cc.htm, Caltrans Agricultural_Inspection_Stations https://gisdata.dot.ca.gov/arcgis/rest/services/CHhighway/Agricultural_Inspection_Stations/FeatureServer/0, CDFA border protection stations): Caltrans truck network (STAA, California Legal, KPRA advisory routes); Los Angeles, San Francisco, San Diego, Sacramento Done 2026-12-17 (owner asked for it out of order): Caltrans truck network (STAA blue, California Legal gray, kingpin advisory orange, special restrictions red; Caltrans data is public, informational, as is); San Francisco 3-ton streets and clearance heights (SFMTA, PDDL); Caltrans rest areas, CHP scales and CDFA agricultural inspection stations (official stops); OpenStreetMap no-truck streets; Los Angeles/Long Beach only in SCAG's regional truck routes (no commercial use: email draft), Oakland layer has no license (email draft), San Diego/Sacramento/Fresno PDFs only, San Jose none; no Caltrans clearance, posted bridge or escape ramp layers; Limits panel complete (55 mph trucks, right-lane rule, CARB 5-minute idling, chain controls R1-R3, no frost law, no APU allowance)
- [ ] District of Columbia: finish Limits panel
- [x] New York official stops (no map work yet): Text Stops (data.ny.gov c3dv-qqzw, 90 places), Rest Areas Across NY (qebf-4fd8, with truck spaces and open/closed), Thruway Travel Plazas and Parking/Rest Areas (mj5h-8ei4). First read the OPEN-NY Terms of Use (https://data.ny.gov/download/77gx-ii52/application/pdf) and confirm they allow use in a free public app; if yes, add them to scripts/build_stops.py (official data wins over OpenStreetMap within 400 m) Done 2026-12-18: OPEN-NY terms read (data/raw/open-ny-terms-of-use.pdf: "use it as you wish", no attribution or pre-approval required, lawful use only); NYSDOT rest areas (open ones, with truck spaces), Thruway plazas and parking areas, and texting zones go to data/official-stops/NY-rest.geojson (fetch_ny.py stops).
- [x] New York leads (Dec 12): NYSDOT CommVehicleDataFeed layer 2 "Parkways" has official commercial-vehicle restrictions (CV_RESTRICTIONS): compare with our OpenStreetMap parkway shapes and use it if it's complete; layer 0 Posted Load Bridges (weight postings, more current than NBI). NYC Bridge Strike Data (data.gov) could mark frequently struck bridges Done 2026-12-18: NYSDOT parkway layer (its own restriction wording; the layer sends no shapes to our job, so from the Jan 1 run the wording goes on the OpenStreetMap shapes by name) and posted load bridges (tons, R-posted, closed; replace NBI dots) added to fetch_ny.py. NYC bridge strike data not used (no lead found worth adding).
- [ ] Backfill chain and frost laws, truck speed, truck lanes and idling (no map work) for states done before Dec 12 (incl. Ohio, Pennsylvania): New Jersey, Connecticut, Rhode Island, Massachusetts (New York done 2026-12-18: chain none, no fixed frost season, same speed as cars, Thruway right-two-lanes rule, 5 min idling / NYC 3 min)
- [ ] Backfill chain and frost laws, truck speed, truck lanes and idling: Vermont, New Hampshire, Maine, Delaware, Maryland
- [ ] Backfill chain and frost laws, truck speed, truck lanes and idling: Virginia, West Virginia, North Carolina, South Carolina, Indiana, Illinois
- [ ] Pennsylvania runaway truck ramps (owner: PA has several on state routes, e.g. PA 93 in Carbon County, that OpenStreetMap may miss): look for PennDOT's own data first (PennShare open data portal, PASDA PennDOT layers when that server is back up, the RMS roadway inventory / straight line diagrams); if none is public, list the ramps from PennDOT pages and check each one is in data/escape-ramps.geojson after January's run
- [ ] Recheck kingpin rules marked "Not set" with the search tip above: Delaware, Massachusetts, North Carolina, West Virginia, Indiana, Ohio (states still in the queue get rechecked on their own day)
- [ ] Georgia leads (Dec 15): GDOT Posted and Restricted Bridges + vertical clearances (enterprisegis.dot.ga.gov/hosting/rest/services/RestrictedBridges/MapServer, no paging: split by COUNTY) only if GDOT answers the permission email; Columbus GA truck routes (ccggisprod.columbusga.org/server/rest/services/Transportation/Base/MapServer/5, 143 streets with weight/length limits) only if the city OKs reuse; Atlanta Freight ATL truck route changes (Council file 23-O-1254) by hand into fetch_manual.py once the ordinance street list is found
- [ ] Tennessee leads (Dec 15): Memphis Engineering_Truck_Routes (maps.memphistn.gov/mapping/rest/services/Engineering/Engineering_Truck_Routes/FeatureServer, layers 0-2: major streets prohibited, prohibited, truck routes) only if the city OKs reuse; TDOT rest areas and welcome centers (tn.gov/tdot/maintenance/welcome-center---rest-areas.html, 35 sites by mile marker) could be placed with TDOT's Mile_Marker layer; TDOT sign inventory also has 705 No Trucks (R5-2) and 381 weight limit (R12) signs, mostly facing side roads: check whether they can be tied to the right street
- [ ] Florida/Alabama leads (Dec 16): FDOT Posted Bridges with weight limits (gis.fdot.gov/arcgis/rest/services/BRM_OOM_PostedBridges/MapServer/1, fields Post_SU, Post_C, Post_ST5, Post_GROSS; server refused our test calls: try from the data job); FDACS agricultural inspection stations (24 addresses in FDACS-P-02247, flrules.org Ref-18468) could be placed by hand as official stops; Hillsborough County truck_rt field and Alachua County No Trucks signs (no terms stated); Jacksonville and ALDOT only if they answer the emails; Birmingham's few 'No Trucks / Local Deliveries Only' areas (city news) by hand
- [ ] California leads (Dec 17): Caltrans chain control points (cwwp2.dot.ca.gov/data/dNN/cc/ccStatusDNN.json, fixed chain-control locations with lat/lon; public, no charge) as a chain-up layer; Caltrans state-route low clearances 14 ft or less (dot.ca.gov legal-truck-access/height, about 8 sites, HTML table) by hand; check the Truck Network designation codes in data/raw/ca-report.txt after the first run; SCAG regional truck routes (LA area) and Oakland truck routes only if they answer the emails; Caltrans CWWP2 also publishes truck parking (public files, Caltrans conditions of use: public domain)
