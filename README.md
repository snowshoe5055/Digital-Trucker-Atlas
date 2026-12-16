# Digital Trucker Atlas

A phone atlas for truck drivers: a zoomable map of truck routes, restrictions, low clearances, weight-posted bridges and hazmat routes. It's an atlas, not turn-by-turn GPS.

It runs in the browser and installs to a phone's home screen (Chrome: **⋮ menu → Add to Home screen**). Areas you've viewed are saved, so they still work with no signal.

**Free and open source, forever.** No ads, no fees, nothing for sale. The code is GPL v3, so anyone can use it, host their own copy or improve it, and every copy stays open source (see [License](#license)).

**Built for drivers and dispatchers, so detail comes first.** We never cut detail to save space. Online, everything shows at full detail. Offline, you save the area or route you need at full detail instead of the whole country.

> **Not for navigation or enforcement.** This map is built from public data that can be out of date or slightly off. Always obey posted signs.

**Status:** personal testing. VDOT's truck route and restriction data is used with VDOT's written permission (Dec 15, 2026; see [docs/permissions](docs/permissions/README.md)). VDOT provides it as is and is not liable for it; VDOT's logo is not used.

## States on the map

Every state has the federal layers (STAA truck routes, low bridge clearances, weight-posted and closed bridges, hazmat routes) and its size and weight limits in the **Limits** panel. 24 states and DC also have their own data so far:

| Flag | State | State and city data on the map |
|:---:|---|---|
| <img src="docs/flags/AL.png" height="22" alt="Alabama flag"> | Alabama | OpenStreetMap no-truck streets |
| <img src="docs/flags/AZ.png" height="22" alt="Arizona flag"> | Arizona | Coming soon: federal layers and the Limits panel for now |
| <img src="docs/flags/AR.png" height="22" alt="Arkansas flag"> | Arkansas | Coming soon: federal layers and the Limits panel for now |
| <img src="docs/flags/CA.png" height="22" alt="California flag"> | California | Coming soon: federal layers and the Limits panel for now |
| <img src="docs/flags/CO.png" height="22" alt="Colorado flag"> | Colorado | Coming soon: federal layers and the Limits panel for now |
| <img src="docs/flags/CT.png" height="22" alt="Connecticut flag"> | Connecticut | CTDOT no thru truck streets and parkway rules (with CTDOT's permission); OpenStreetMap no-truck streets |
| <img src="docs/flags/DE.png" height="22" alt="Delaware flag"> | Delaware | OpenStreetMap no-truck streets |
| <img src="docs/flags/DC.png" height="22" alt="District of Columbia flag"> | District of Columbia | DDOT truck restrictions |
| <img src="docs/flags/FL.png" height="22" alt="Florida flag"> | Florida | FDOT truck lane rules, weigh stations and rest areas; Tampa truck routes and no-truck streets; OpenStreetMap no-truck streets |
| <img src="docs/flags/GA.png" height="22" alt="Georgia flag"> | Georgia | No through trucks inside I-285 (Atlanta); OpenStreetMap no-truck streets |
| <img src="docs/flags/ID.png" height="22" alt="Idaho flag"> | Idaho | Coming soon: federal layers and the Limits panel for now |
| <img src="docs/flags/IL.png" height="22" alt="Illinois flag"> | Illinois | IDOT truck routes and ton structures; Chicago low clearances, weight limits and no-truck streets |
| <img src="docs/flags/IN.png" height="22" alt="Indiana flag"> | Indiana | INDOT bridge clearances; extra heavy duty highways |
| <img src="docs/flags/IA.png" height="22" alt="Iowa flag"> | Iowa | Coming soon: federal layers and the Limits panel for now |
| <img src="docs/flags/KS.png" height="22" alt="Kansas flag"> | Kansas | Coming soon: federal layers and the Limits panel for now |
| <img src="docs/flags/KY.png" height="22" alt="Kentucky flag"> | Kentucky | KYTC truck routes, no-truck roads, weight classes and rest areas; OpenStreetMap no-truck streets |
| <img src="docs/flags/LA.png" height="22" alt="Louisiana flag"> | Louisiana | Coming soon: federal layers and the Limits panel for now |
| <img src="docs/flags/ME.png" height="22" alt="Maine flag"> | Maine | OpenStreetMap no-truck streets |
| <img src="docs/flags/MD.png" height="22" alt="Maryland flag"> | Maryland | Baltimore truck routes and restricted streets |
| <img src="docs/flags/MA.png" height="22" alt="Massachusetts flag"> | Massachusetts | MassDOT truck exclusions (Boston, Cambridge, parkways, towns) |
| <img src="docs/flags/MI.png" height="22" alt="Michigan flag"> | Michigan | MDOT rest areas; Southwest Detroit truck ban; OpenStreetMap no-truck streets |
| <img src="docs/flags/MN.png" height="22" alt="Minnesota flag"> | Minnesota | Coming soon: federal layers and the Limits panel for now |
| <img src="docs/flags/MS.png" height="22" alt="Mississippi flag"> | Mississippi | Coming soon: federal layers and the Limits panel for now |
| <img src="docs/flags/MO.png" height="22" alt="Missouri flag"> | Missouri | Coming soon: federal layers and the Limits panel for now |
| <img src="docs/flags/MT.png" height="22" alt="Montana flag"> | Montana | Coming soon: federal layers and the Limits panel for now |
| <img src="docs/flags/NE.png" height="22" alt="Nebraska flag"> | Nebraska | Coming soon: federal layers and the Limits panel for now |
| <img src="docs/flags/NV.png" height="22" alt="Nevada flag"> | Nevada | Coming soon: federal layers and the Limits panel for now |
| <img src="docs/flags/NH.png" height="22" alt="New Hampshire flag"> | New Hampshire | OpenStreetMap no-truck streets |
| <img src="docs/flags/NJ.png" height="22" alt="New Jersey flag"> | New Jersey | NJDOT truck network and restricted roads (with NJDOT's permission) |
| <img src="docs/flags/NM.png" height="22" alt="New Mexico flag"> | New Mexico | Coming soon: federal layers and the Limits panel for now |
| <img src="docs/flags/NY.png" height="22" alt="New York flag"> | New York | NYC truck routes; parkway truck bans; NYSDOT posted bridge heights |
| <img src="docs/flags/NC.png" height="22" alt="North Carolina flag"> | North Carolina | NCDOT truck routes, posted roads and truck restrictions; OpenStreetMap no-truck streets |
| <img src="docs/flags/ND.png" height="22" alt="North Dakota flag"> | North Dakota | Coming soon: federal layers and the Limits panel for now |
| <img src="docs/flags/OH.png" height="22" alt="Ohio flag"> | Ohio | OpenStreetMap no-truck streets |
| <img src="docs/flags/OK.png" height="22" alt="Oklahoma flag"> | Oklahoma | Coming soon: federal layers and the Limits panel for now |
| <img src="docs/flags/OR.png" height="22" alt="Oregon flag"> | Oregon | Coming soon: federal layers and the Limits panel for now |
| <img src="docs/flags/PA.png" height="22" alt="Pennsylvania flag"> | Pennsylvania | PennDOT weight-posted roads; Philadelphia no-thru-truck streets; OpenStreetMap no-truck streets |
| <img src="docs/flags/RI.png" height="22" alt="Rhode Island flag"> | Rhode Island | OpenStreetMap no-truck streets |
| <img src="docs/flags/SC.png" height="22" alt="South Carolina flag"> | South Carolina | OpenStreetMap no-truck streets |
| <img src="docs/flags/SD.png" height="22" alt="South Dakota flag"> | South Dakota | Coming soon: federal layers and the Limits panel for now |
| <img src="docs/flags/TN.png" height="22" alt="Tennessee flag"> | Tennessee | TDOT posted low clearances; US-129 "Tail of the Dragon" ban; OpenStreetMap no-truck streets |
| <img src="docs/flags/TX.png" height="22" alt="Texas flag"> | Texas | Coming soon: federal layers and the Limits panel for now |
| <img src="docs/flags/UT.png" height="22" alt="Utah flag"> | Utah | Coming soon: federal layers and the Limits panel for now |
| <img src="docs/flags/VT.png" height="22" alt="Vermont flag"> | Vermont | VTrans truck routes, permit roads and restrictions; OpenStreetMap no-truck streets |
| <img src="docs/flags/VA.png" height="22" alt="Virginia flag"> | Virginia | VDOT truck routes and restrictions (with VDOT's permission); OpenStreetMap no-truck streets |
| <img src="docs/flags/WA.png" height="22" alt="Washington flag"> | Washington | Coming soon: federal layers and the Limits panel for now |
| <img src="docs/flags/WV.png" height="22" alt="West Virginia flag"> | West Virginia | WV511 truck length bans; OpenStreetMap no-truck streets |
| <img src="docs/flags/WI.png" height="22" alt="Wisconsin flag"> | Wisconsin | Coming soon: federal layers and the Limits panel for now |
| <img src="docs/flags/WY.png" height="22" alt="Wyoming flag"> | Wyoming | Coming soon: federal layers and the Limits panel for now |

State flags are public-domain state symbols; the flag pictures are from the [us-state-flags](https://www.npmjs.com/package/us-state-flags) package (ISC license, see [docs/flags](docs/flags/README.md)).

## Where the data comes from

Permission letters from agencies and companies are kept in [docs/permissions](docs/permissions/README.md).

| Layer on the map | Area | Source | License / terms | File in this repo | How it updates |
|---|---|---|---|---|---|
| STAA routes (orange lines) | All states | [FHWA National Network](https://catalog.data.gov/dataset/national-network) | Public domain (CC0). Not for navigation or enforcement. | Loaded live | Live from FHWA |
| Low bridge clearances (yellow / red signs) | All states | [FHWA National Bridge Inventory](https://geo.dot.gov/server/rest/services/Hosted/National_Bridge_Inventory/FeatureServer/0) | U.S. government work, unrestricted public use | Loaded live | Live from FHWA |
| Railroad, tunnel and other clearances | All states | [OpenStreetMap](https://www.openstreetmap.org/copyright) via public Overpass servers | ODbL: credit "© OpenStreetMap contributors" | Loaded live | Live |
| Weight-posted and closed bridges (white / red dots) | All states | [FHWA National Bridge Inventory](https://geo.dot.gov/server/rest/services/Hosted/National_Bridge_Inventory/FeatureServer/0) (item 41: posted, restricted, closed) | U.S. government work, unrestricted public use | `data/bridges/` | Monthly job |
| Hazmat routes (purple / magenta) | 33 states + DC | [FMCSA National Hazardous Materials Route Registry](https://www.fmcsa.dot.gov/regulations/hazardous-materials/national-hazardous-materials-route-registry-state) | Federal, public | `data/hazmat.geojson` (raw maps in `data/raw/hazmat-*.kml`) | Monthly job |
| Pennsylvania weight-posted roads (brown dots) | PA (state roads) | [PennDOT via PASDA](https://www.pasda.psu.edu/uci/DataSummary.aspx?dataset=47) | No terms listed; credit PennDOT | `data/pa-posted.geojson` | Monthly job |
| DC truck restrictions (red dashes) | DC | [DDOT Truck Restriction](https://catalog.data.gov/dataset/truck-restriction) | CC BY 4.0: credit DDOT | `data/dc-truck.geojson` | Monthly job |
| Philadelphia "No thru trucks" streets (red dashes) | PA | [City of Philadelphia No_thru_Trucks](https://services.arcgis.com/fLeGjb7u4uXqeF9q/arcgis/rest/services/No_thru_Trucks/FeatureServer) ([OpenDataPhilly](https://opendataphilly.org)) | City of Philadelphia open data terms: credit the city | `data/philadelphia-no-thru.geojson` | Monthly job |
| Massachusetts truck exclusions (red dashes; orange = some hours) | MA | [MassGIS MassDOT Roads](https://www.mass.gov/info-details/massgis-data-massgis-massdot-roads) road inventory, `T_EXC_TYPE` / `T_EXC_TIME` (Boston, Cambridge overnight bans, DCR parkways, town exclusions) | MassGIS public data | `data/ne-restrictions.geojson` (`s: ma`) | Monthly job |
| Connecticut no thru truck streets (red dashes; orange = some hours) and parkway restrictions: Merritt, Wilbur Cross and Milford Parkways (red dashes) | CT | [CTDOT OSTA layers](https://services1.arcgis.com/FCaUeJ5SOVtImake/arcgis/rest/services/CTDOT_Office_of_the_State_Traffic_Administration_OSTA/FeatureServer) (No Thru Trucks, Parkway Restrictions) | Used with permission, credit CTDOT OSTA (email Dec 15, 2026, [docs/permissions](docs/permissions/README.md)) | `data/ne-restrictions.geojson` | Monthly job |
| Baltimore truck routes and restricted streets | MD | [Baltimore City Freight Network](https://catalog.data.gov/dataset/baltimore-city-freight-network) (MD iMAP, Baltimore City DOT, 2019) | Public, city disclaims accuracy | `data/ne-restrictions.geojson` (`s: bal`) | Monthly job |
| No-truck and local-delivery-only streets | VA, WV, NC, SC, CT, RI, NH, VT, ME, DE | OpenStreetMap `hgv=no/destination/delivery` from monthly [Geofabrik](https://download.geofabrik.de/north-america/us.html) state files. (The Merritt and Wilbur Cross Parkway shapes from OpenStreetMap are used only if CTDOT's parkway layer can't be downloaded.) | ODbL | `data/osm-truck/X_Y.json` (1° squares; `index.json` lists them) | Monthly job |
| No-truck and local-delivery-only streets (red / orange dashes) | OH, PA, KY, MI, GA, TN, FL, AL | OpenStreetMap `hgv=no/destination/delivery` from monthly [Geofabrik](https://download.geofabrik.de/north-america/us.html) state files. ODOT and PennDOT publish no statewide truck restriction map data, and no usable city layers were found (Columbus, Cleveland, Cincinnati, Pittsburgh, Louisville, Lexington, Detroit, Grand Rapids, Atlanta, Savannah, Augusta, Macon, Nashville, Knoxville, Chattanooga, Miami, Orlando, Jacksonville, Birmingham, Montgomery, Mobile, Huntsville: checked Dec 2026). TDOT publishes no truck route or restriction layer; Memphis has a public truck route layer with no license (asked Dec 2026). MDOT's statewide truck map layer shows only the seasonal spring weight network, so Michigan uses OpenStreetMap for permanent bans. GDOT's GIS (posted bridges, clearances, rest areas) says its data "may not be altered, transformed or sold without written consent", so Georgia uses OpenStreetMap until GDOT agrees (asked Dec 2026); SEMCOG's Detroit-area "All-Season Truck Routes" need a signed copyright agreement and are a seasonal planning layer, so they are not used. | ODbL | `data/osm-truck/X_Y.json` (1° squares) | Monthly job |
| Kentucky designated truck routes (blue), roads with no trucks allowed (red dashes), state roads with a weight class under 80,000 lb: AA 62,000, A 44,000, C 36,000 (brown dots) | KY (state roads) | [KYTC Highway Information System, flattened road assets](https://kygisserver.ky.gov/arcgis/rest/services/WGS84WM_Services/Ky_AllRoad_Assets_Flattened_WGS84WM/MapServer/0) (`NATL_Truck_Network_Comm_Veh_Acc`, `Truck_Weight_Limit_Class`; updated weekly by KYTC; codes from [TR](https://transportation.ky.gov/Planning/Documents/TR.pdf) and [TW](https://transportation.ky.gov/Planning/Documents/TW.pdf) metadata) | [KYTC DataMart disclaimer](https://datamart.kytc.ky.gov/DMdisclaimer2.html): as is, may be viewed, copied, distributed and used; credit KYTC | `data/ky-truck/X_Y.json` (1° squares; `index.json` lists them) | Monthly job |
| Michigan rest areas and welcome centers (rest area layer) | MI | [MDOT MdotRestAreaPublic](https://gisagomdot.state.mi.us/arcgis/rest/services/MDOT/MdotRestAreaPublic/MapServer/0); truck space counts from the FHWA truck parking survey within 400 m | [MDOT open data terms](https://www.michigan.gov/mdot/business/open-data): as is, no warranty | `data/official-stops/MI-rest.geojson` | Monthly job |
| Kentucky rest areas, welcome centers and trucker rest havens (rest area layer) | KY | [KYTC Rest Area Locations](https://services2.arcgis.com/CcI36Pduqd0OR4W9/arcgis/rest/services/Rest_Area_Locations/FeatureServer/0) (KYTC Division of Planning); truck space counts from the FHWA truck parking survey within 400 m | Public KYTC data, credit KYTC ([KYTC DataMart disclaimer](https://datamart.kytc.ky.gov/DMdisclaimer2.html)) | `data/official-stops/KY-rest.geojson` | Monthly job |
| Tennessee posted low clearances (clearance signs) | TN (state routes, Interstates, ramps) | [TDOT sign inventory, Flat Sheet Sign](https://services2.arcgis.com/nf3p7v7Zy4fTOh6M/arcgis/rest/services/Flat_Sheet_Sign/FeatureServer/0) (TDOT Division of Asset Management): low clearance signs at the structure (W12-2, overhead W12-2A); roadside advance signs left out | "Classified for Public use, Open Data", informational, no warranty; credit TDOT | `data/tn-clearances.geojson` | Monthly job |
| Florida truck lane rules (teal dots: e.g. no trucks in the left lane on I-4, I-75, I-95, Turnpike) | FL | [FDOT Truck Lane Restriction lines](https://services1.arcgis.com/O1JpcwDW8sjYuddV/ArcGIS/rest/services/Truck_Lane_Restriction_Line/FeatureServer/0) | FDOT public data, "no warranties"; credit FDOT | `data/fl-truck.geojson` (`s: fdot-lane`) | Monthly job |
| Tampa truck routes (blue), no-truck streets (red dashes), no hazardous cargo (brown dots) | FL (Tampa) | [City of Tampa Truck Routes](https://arcgis.tampagov.net/arcgis/rest/services/Transportation/TransportationViewer/MapServer/19) | "Public information and generally available to copy or distribute" ([tampa.gov](https://tampa.gov/about-us/tampagov/conditions-and-use)) | `data/fl-truck.geojson` (`s: tampa`) | Monthly job |
| Florida weigh stations, rest areas, welcome centers and Turnpike service plazas | FL | FDOT [MCSAW facilities](https://services1.arcgis.com/O1JpcwDW8sjYuddV/ArcGIS/rest/services/MCSAW_Facilities/FeatureServer/0), [FDOT facilities](https://services1.arcgis.com/O1JpcwDW8sjYuddV/ArcGIS/rest/services/FDOT_Facilities_Service/FeatureServer/0), [Turnpike service plazas](https://services1.arcgis.com/O1JpcwDW8sjYuddV/ArcGIS/rest/services/Service_Plaza/FeatureServer/0) (virtual weigh-in-motion sensors left out) | FDOT public data, "no warranties"; credit FDOT | `data/official-stops/FL-weigh.geojson`, `FL-rest.geojson` | Monthly job |
| Virginia STAA truck routes: National Network and Virginia routes with one mile of access off them (blue), Virginia routes with no access off them except by permit (light blue); restricted highways: no through trucks, length, weight and height limits (red dashes); roads where trucks are not recommended (orange dashes) | VA | [VDOT Designated Truck Routes and Restrictions](https://virginiaroads-vdot.opendata.arcgis.com/maps/f7bdeaebb1874a03b1d2f36803816b38/about) ([map service](https://vdotgisportal.vdot.virginia.gov/env/rest/services/AGOL/Designated_Truck_Routes_and_Restrictions/FeatureServer), updated nightly by VDOT) | Used with VDOT's written permission (Dec 15, 2026): provided as is, no warranties, VDOT not liable; no VDOT logo. Credit: VDOT | `data/va-truck/X_Y.json` (1° squares; `index.json` lists them) | Monthly job |
| West Virginia truck length bans: WV 61 Oak Hill to Montgomery (over 55 ft), WV 74 in Ritchie County (over 50 ft) | WV | [WV511 Commercial Restrictions notice](https://wv511.org/wsvc/dfile/FID/1330857165/1/Commercial_Restrictions.pdf) (WVDOH); road shapes from OpenStreetMap | Public notice; shapes ODbL | `data/ne-restrictions.geojson` (`s: wv511`) | Monthly job |
| North Carolina designated truck routes (blue) and posted roads, no trucks over 13,000 lb axle weight (brown dots) | NC | [NCDOT Road Characteristics](https://connect.ncdot.gov/resources/gis/Pages/GIS-Data-Layers.aspx) (`TrkRoute`, `PostedRoute`; published quarterly) | NCDOT public GIS data, no license listed, not a legal document | `data/nc-truck/X_Y.json` (1° squares) | Monthly job |
| North Carolina truck restrictions (red dashes): through-truck bans, length and weight limits | NC | [NCDOT Truck Restriction Table (Mar 2024)](https://connect.ncdot.gov/business/trucking/Trucking%20Documents/2024_03_05_Truck%20Restriction%20Table.pdf), placed on NCDOT road shapes by route, county and the roads each description names (`scripts/nc_restrictions.py`; 64 of 260 drawn on the whole route in the county and marked approximate) | NCDOT public document | `data/nc-restrictions.geojson` | By hand (`nc-restrictions` job, then `build`) |
| State size and weight limits (Limits button: tap a state) | 48 states + DC | Each state's statute or DOT page (linked per state in the file); APU / idle reduction weight allowances from the [Energy Department laws database](https://afdc.energy.gov/laws/state), shown only where a state rule is confirmed (34 states); 13 western states and DC so far only from [GAO-15-235SP](https://www.gao.gov/products/gao-15-236) (Feb 2015) basics; federal rules from [23 CFR 658](https://www.ecfr.gov/current/title-23/chapter-I/subchapter-G/part-658); outlines from the [Census Bureau](https://www.census.gov/geographies/mapping-files/time-series/geo/cartographic-boundary.html) | Public law and public-domain federal data | `data/state-limits.json`, `data/states.geojson` | By hand |
| STAA routes when zoomed out (Far view button) | Whole country | [FHWA National Network](https://geodata.bts.gov/datasets/usdot::national-network/about), the same source as the full routes, joined and smoothed to about 500 m | Public domain | `data/staa-overview.geojson` | By hand (`scripts/fetch_staa_overview.py`, run by the STAA overview job) |
| Place search (search bar) | US | [Photon](https://photon.komoot.io/) by komoot, built on OpenStreetMap; for a street address Photon can't find, also the [US Census Bureau Geocoder](https://geocoding.geo.census.gov/geocoder/) (asked as JSONP). Typed coordinates (decimal or degrees-minutes-seconds) need no lookup. Asked only after 3 letters and a short pause, online only | OpenStreetMap ODbL; Census Bureau is a US government service; Photon's free server is for fair, light use (later: our own search server with the USDOT National Address Database) | Live, not saved | Live |
| Satellite view (Satellite button) | Lower 48, Alaska, Hawaii | [USGS The National Map imagery](https://basemap.nationalmap.gov/arcgis/rest/services/USGSImageryOnly/MapServer) (USDA NAIP aerial photos, about 1 m) | Public domain | Loaded live as map pieces, saved on the phone like the base map | USGS (refreshed by them) |
| Weigh stations, rest areas, service plazas, text stops, truck parking (data ready, not on the map yet) | Grows state by state | **The state's own data first** (state DOT or turnpike open data, saved in `data/official-stops/`), then FHWA's truck parking survey for rest areas; where neither has it, OpenStreetMap from the state file the job already downloads (`service=weigh_station`, `highway=weigh_station`, `amenity=weighbridge` named like a highway station, `highway=rest_area`, `highway=services`, names with "Text Stop"). No official national weigh station list exists | Each state's own terms; OpenStreetMap ODbL | `data/weigh-stations.geojson`, `data/rest-areas.geojson` (`src` says where each point came from) | Monthly job (`scripts/build_stops.py`) |
| Public truck parking: rest areas, welcome centers and turnpike plazas with truck space counts (data ready, not on the map yet) | Lower 48 (1,915 sites) | [FHWA Jason's Law Truck Parking Survey](https://catalog.data.gov/dataset/truck-stop-parking) via BTS NTAD; used for rest areas ahead of OpenStreetMap, behind a state's own data | Public domain (CC0) | `data/truck-parking.geojson` | By hand (`truck-parking` job) |
| Truck stops and truck washes (data ready, not on the map yet) | Grows state by state | OpenStreetMap only (no government source lists private truck stops): fuel stations tagged with truck diesel, a truck stop chain brand, or a truck wash (Blue Beacon, Truck-O-Mat, names with "Truck Wash"); from the state file the job already downloads. CAT Scale and Blue Beacon's own location lists are not used without their permission ([CAT Scale's terms](https://catscale.com/terms-of-use/) don't allow redistributing them; Blue Beacon asked Dec 2026) | ODbL | `data/truck-stops.geojson` | Monthly job (`scripts/build_stops.py`) |
| Posted limits mapped from signs: weight, axle, length, width, no hazmat, trucks banned some hours | States in the OpenStreetMap step | OpenStreetMap `maxweight`, `maxweight:hgv`, `maxaxleload`, `maxlength`, `maxwidth`, `hazmat=no`, `hgv:conditional`, from the same state files as the no-truck streets (no extra downloads); in `data/osm-truck` squares (brown dots, orange for hour bans) | ODbL | `data/osm-truck/` | Monthly job (`scripts/fetch_northeast.py`) |
| Runaway truck ramps (data ready, not on the map yet) | Grows state by state | **The state's own data first** (no federal list exists; e.g. Utah UDOT's runaway truck lane layer), saved in `data/official-stops/<ST>-ramp.geojson`; OpenStreetMap `highway=escape` only where a state publishes none, from the state file the job already downloads | Each state's terms; OpenStreetMap ODbL | `data/escape-ramps.geojson` | Monthly job (`scripts/build_stops.py`) |
| New York posted bridge heights (clearance signs) | New York State (1,122 bridges, incl. 299 railroad-owned; NYC 310, Long Island 223) | [NYSDOT Commercial Vehicle Data Feed](https://gisportalny.dot.ny.gov/hostingny/rest/services/CommVehicleDataFeed/MapServer), layer 1 Posted Height Bridges: the posted (legal) clearance; replaces the federal NBI sign at the same bridge | NYSDOT public map service, no license listed | `data/ny-clearances.geojson` | Monthly job (`scripts/fetch_ny.py`) |
| NYC river crossings (bridges and tunnels into and around the five boroughs) | 15 crossings | Heights, widths, truck and hazmat rules checked by hand from the [Port Authority Truckers' Guide](https://www.panynj.gov/bridges-tunnels/en/trucking.html) and [MTA Bridges and Tunnels](https://new.mta.info/bridges-and-tunnels) pages | Public agency pages, facts only | `data/nyc-crossings.json` | By hand (date in each popup) |
| NYC truck size rules and congestion tolls (Limits panel) | New York City | [NYC DOT truck rules](https://www.nyc.gov/html/dot/html/motorist/trucks.shtml) and [MTA congestion relief zone](https://congestionreliefzone.mta.info/tolling) | Public agency pages, facts only | `data/state-limits.json` | By hand |
| Road tunnels (data ready, not on the map yet) | US (580 tunnels) | [FHWA National Tunnel Inventory](https://catalog.data.gov/dataset/national-tunnel-inventory) via BTS NTAD: minimum vertical clearance, height and hazmat restriction flags, load postings | Public domain (CC0) | `data/tunnels.geojson` (values explained in `data/raw/tunnels-report.txt`) | By hand (`tunnels` job) |
| Humped railroad crossings (data ready, not on the map yet) | US (23,342 crossings) | [FRA Highway-Rail Crossing Inventory](https://catalog.data.gov/dataset/crossing-inventory-data-form-71-current): open, at-grade crossings with Low Ground Clearance (W10-5) signs posted. A hump with no sign isn't in the data | Public (federal) | `data/humped-crossings.geojson` | By hand (`freight-places` job) |
| Intermodal terminals (data ready, not on the map yet) | US (241 truck-rail container ramps, 404 air cargo sites) | [BTS NTAD Intermodal Freight Facilities](https://catalog.data.gov/dataset/intermodal-freight-facilities-rail-tofc-cofc) (rail TOFC/COFC with name, address, railroad, access road; air-to-truck by airport code) | Public domain | `data/intermodal.geojson` | By hand (`freight-places` job) |
| Vermont Truck Routes (blue), permit-needed state highways (brown dots), VT-108 Smugglers' Notch, VT-9 chain-up area | VT | [VTrans Truck Routes map, Nov 2022 (PDF)](https://maps.vtrans.vermont.gov/Maps/Publications/Maps/Truck_Routes_2022.pdf), lined up with Vermont State Plane and used to label OpenStreetMap highway shapes (`scripts/extract_vt_pdf.py`, run by hand) | VTrans public map; shapes ODbL | `data/vt-truck-routes.geojson` | By hand |
| New Jersey Access Network (blue), National Network and restricted roads (red dashes) | NJ (397 Access Network, 20 National Network and 147 restricted segments, with route names, mileposts and reasons) | NJDOT GIS Unit shapefiles, sent Dec 2026 (`data/raw/njdot/`), see [NJDOT truck routing](https://www.nj.gov/transportation/freight/trucking/routing.shtm) | Open source data per [NJDOT's letter](docs/permissions/NJDOT-truck-network-2026-12-14.pdf) | `data/nj-truck-network.geojson` | By hand: `scripts/convert_njdot_shapefiles.py` when NJDOT sends an update |
| Indiana measured clearances (in the yellow / red signs) | IN | [INDOT bridge clearances](https://gis.indot.in.gov/ro/rest/services/DOT/INDOT_RH_BRIDGE_CLEARANCE/MapServer/0) (lane-by-lane, posted height) | INDOT: as-is, reference only | `data/in-clearances.geojson` (under 15 ft 6 in only) | Monthly job |
| Indiana Extra Heavy Duty Highways (green dashes) | IN | [INDOT Extra Heavy Duty Highways](https://gisdata.in.gov/server/rest/services/Hosted/Extra_Heavy_Duty_Highways/FeatureServer/0) | INDOT: as-is, reference only | `data/in-heavy-duty.geojson` | Monthly job |
| NYC truck routes (blue: Through, light blue: Local, purple: Limited Local) | NYC | [NYC DOT truck routes, NYC Open Data](https://data.cityofnewyork.us/d/jjja-shxy) | NYC Open Data terms (free use) | `data/nyc-truck-routes.geojson` | Monthly job |
| New York parkway truck ban (red dashes) | NY | [NYSDOT parkway list](https://dot.ny.gov/node/1601), [NYC DOT parkway rules](https://www.nyc.gov/html/dot/html/motorist/parkway-restrictions.shtml); road shapes from the monthly [Geofabrik](https://download.geofabrik.de/north-america/us/new-york.html) OpenStreetMap download (36 parkways) | ODbL for the shapes | `data/ny-parkways.geojson` | Monthly job |
| New York legal clearances | NY | Federal bridge heights minus 1 ft under 14 ft, per NY VTL 1621(c) ([NYSDOT TSMI 20-01](https://dot.ny.gov/document/tsmi-20-01)) | Public domain | Computed in the app | Live |
| Illinois Class I / II truck routes (blue) | IL | [IDOT Designated Truck Routes](https://gis1.dot.illinois.gov/arcgis/rest/services/GAI/DesignatedTruckRoute/MapServer) | IDOT public map service; no terms listed | `data/il-truck/` | Monthly job |
| Illinois bridge weight limits by truck type (white dots) | IL | IDOT ton structures (same service) | IDOT public map service | `data/il-ton-structures.geojson` | Monthly job |
| Chicago low clearances (in the yellow / red signs) and weight limits (white dots) | Chicago | [CDOT Height and Weight Limits for Trucks](https://data.cityofchicago.org/d/nc38-56x2) | City of Chicago open data, as is | `data/chicago-clearances.geojson`, `data/chicago-truck.geojson` | Monthly job |
| Chicago no-truck streets, boulevards and Lake Shore Drive (red / orange dashes) | Chicago | OpenStreetMap `hgv` tags; [Chicago Municipal Code 9-72-020](https://codelibrary.amlegal.com/codes/chicago/latest/chicago_il/0-0-0-2646814) | ODbL | `data/chicago-truck.geojson` | Monthly job |
| Hand-added restrictions (red dashes = no trucks, orange = no through trucks / local access only): US-129 "Tail of the Dragon" (TN), no through trucks on I-75/I-85/I-20/GA 400 inside I-285 (Atlanta), Southwest Detroit truck ban streets | Single roads | State laws ([O.C.G.A. 40-6-51](https://law.justia.com/codes/georgia/2025/title-40/chapter-6/article-3/section-40-6-51/)), city notices ([Detroit, Oct 2025](https://detroitmi.gov/node/98251)), news releases and signs; road shapes from OpenStreetMap | Per entry, listed in the popup | `data/manual-restrictions.geojson` | Monthly job |
| Background map | Everywhere | [OpenFreeMap](https://openfreemap.org/) (OpenStreetMap data) | Free, no uptime guarantee; fine for testing | Loaded live | Live |

### Source documents

- [NJDOT Large Truck Map (PDF)](data/raw/nj-large-truck-map.pdf): the printed version of the New Jersey networks; the map now uses NJDOT's own shapefiles in `data/raw/njdot/`.
- `data/raw/hazmat-*.kml`: FMCSA's hazmat maps as downloaded. `data/raw/hazmat-report.txt` lists each state's route count and center point, to catch a wrong map link.
- `data/raw/nj-national-network.geojson`: New Jersey's federal routes, used to line up the NJ PDF.

## How the data is kept up to date

A GitHub job (`.github/workflows/map-data.yml`) runs on the 1st of each month, by hand from the **Actions** tab, or when a script changes. It runs the scripts in `scripts/` and saves the results in `data/`:

| Script | What it downloads |
|---|---|
| `fetch_hazmat.py` | FMCSA hazmat maps, one per state (map ids listed at the top) |
| `fetch_pa_dc.py` | PennDOT posted roads and DDOT truck restrictions |
| `fetch_bridges.py` | Posted and closed bridges, split into 2-degree map squares |
| `fetch_manual.py` | Road shapes for hand-added restrictions (a road cut at a place, a street between two cross streets, or roads inside a ring road) |
| `fetch_indiana.py` | INDOT bridge clearances and Extra Heavy Duty Highways |
| `fetch_ny.py` | NYC truck routes and New York parkways |
| `fetch_illinois.py` | IDOT truck routes and ton structures, Chicago limits and no-truck streets |
| `fetch_cities.py` | Big-city truck data: Philadelphia no-thru-truck streets (Memphis: public layer with no license, permission asked Dec 2026) |
| `fetch_northeast.py` | Massachusetts, Baltimore and WV511 bans (`data/ne-restrictions.geojson`); OpenStreetMap no-truck streets for VA, WV, NC, SC, CT, RI, NH, VT, ME, DE, OH, PA, KY, MI, GA, TN, FL, AL in 1° squares (`data/osm-truck/`) |
| `fetch_nc.py` | North Carolina truck routes and posted roads (NCDOT Road Characteristics, cut with GDAL in the job) |
| `fetch_virginia.py` | VDOT designated truck routes and restrictions (with VDOT's permission) in 1° squares (`data/va-truck/`) |
| `fetch_kentucky.py` | Kentucky truck network and weight classes (KYTC Highway Information System) in 1° squares (`data/ky-truck/`); with `rest`, KYTC rest areas for the official-stops layer |
| `fetch_michigan.py` | Michigan rest areas and welcome centers (MDOT), for the official-stops layer |
| `fetch_tennessee.py` | Tennessee posted low clearance signs (TDOT sign inventory) for the clearance signs (`data/tn-clearances.geojson`) |
| `fetch_florida.py` | FDOT truck lane restrictions and Tampa truck routes (`data/fl-truck.geojson`); with `stops`, FDOT weigh stations, rest areas and Turnpike plazas for the official-stops layer |
| `nc_restrictions.py` | NCDOT Truck Restriction Table: `export` in the `nc-restrictions` job, `build` by hand |
| `fetch_docs.py` | Source PDFs and the federal routes used to line them up |

`convert_njdot_shapefiles.py` is run by hand when NJDOT sends updated shapefiles (`extract_nj_pdf.py`, the old PDF tracer, is kept because the Vermont tracer reuses its math).

## Want to help?

The biggest need is **state truck restriction data**. Most states only post restrictions on signs, with no map data. Ways to help:

- **Know where a state publishes truck routes or restrictions as map data** (GIS, ArcGIS, GeoJSON, shapefile)? Open an issue with the link and the terms of use.
- **Found a restriction that isn't on the map?** Open an issue with the road, where it starts and ends, what the sign says, and a source (sign photo, news release or state page). It can go in `scripts/fetch_manual.py`.
- **Hazmat for a state not covered yet** (CT, KS, ME, MS, MO, MT, NV, NH, NJ, NC, ND, SC, SD, VT, WI have no FMCSA map): links to that state's hazmat routing rules help.

**Pace:** add at most 2 new states a day, in one push, so the data job runs once. OpenStreetMap state files come from Geofabrik at most once a month each; only the small results are saved between runs (`osm-results`).

**Rule for every state:** also check its big cities. Cities often have their own truck routes, through-truck bans and low-clearance lists that the state data doesn't include (`scripts/fetch_cities.py`).

Please include the license or terms for any data source. This project is free and open source, and it will stay that way: only use data that can be shared freely.

## License

The app's code is free and open source under the **GNU General Public License v3.0 or later** (see [LICENSE](LICENSE)). You can use, change and share it, and any version you share must stay free and open source under the same license. It comes with **no warranty**: use at your own risk, and always obey posted signs.

Copyright (C) 2026 snowshoe5055

The map data is not covered by the GPL. Each source keeps its own license or terms, listed in the table above (for example OpenStreetMap data is ODbL, DC data is CC BY 4.0, and federal data is public domain). Keep their credits when you reuse it.

