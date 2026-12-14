# Digital Trucker Atlas

A phone atlas for truck drivers: a zoomable map of truck routes, restrictions, low clearances, weight-posted bridges and hazmat routes. It's an atlas, not turn-by-turn GPS.

It runs in the browser and installs to a phone's home screen (Chrome: **⋮ menu → Add to Home screen**). Areas you've viewed are saved, so they still work with no signal.

**Free and open source, forever.** No ads, no fees, nothing for sale. The code is GPL v3, so anyone can use it, host their own copy or improve it, and every copy stays open source (see [License](#license)).

**Built for drivers and dispatchers, so detail comes first.** We never cut detail to save space. Online, everything shows at full detail. Offline, you save the area or route you need at full detail instead of the whole country.

> **Not for navigation or enforcement.** This map is built from public data that can be out of date or slightly off. Always obey posted signs.

**Status:** personal testing. VDOT declined use of its truck route data (Dec 2026), so it has been removed; Virginia uses only open sources.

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
| Baltimore truck routes and restricted streets | MD | [Baltimore City Freight Network](https://catalog.data.gov/dataset/baltimore-city-freight-network) (MD iMAP, Baltimore City DOT, 2019) | Public, city disclaims accuracy | `data/ne-restrictions.geojson` (`s: bal`) | Monthly job |
| No-truck and local-delivery-only streets, Merritt and Wilbur Cross Parkways | VA, WV, NC, SC, CT, RI, NH, VT, ME, DE | OpenStreetMap `hgv=no/destination/delivery` from monthly [Geofabrik](https://download.geofabrik.de/north-america/us.html) state files. CTDOT's own OSTA layers now need a login. | ODbL | `data/osm-truck/X_Y.json` (1° squares; `index.json` lists them) | Monthly job |
| No-truck and local-delivery-only streets (red / orange dashes) | OH, PA, KY, MI | OpenStreetMap `hgv=no/destination/delivery` from monthly [Geofabrik](https://download.geofabrik.de/north-america/us.html) state files. ODOT and PennDOT publish no statewide truck restriction map data, and no usable city layers were found (Columbus, Cleveland, Cincinnati, Pittsburgh, Louisville, Lexington, Detroit, Grand Rapids: checked Dec 2026). MDOT's statewide truck map layer shows only the seasonal spring weight network, so Michigan uses OpenStreetMap for permanent bans. | ODbL | `data/osm-truck/X_Y.json` (1° squares) | Monthly job |
| Kentucky designated truck routes (blue), roads with no trucks allowed (red dashes), state roads with a weight class under 80,000 lb: AA 62,000, A 44,000, C 36,000 (brown dots) | KY (state roads) | [KYTC Highway Information System, flattened road assets](https://kygisserver.ky.gov/arcgis/rest/services/WGS84WM_Services/Ky_AllRoad_Assets_Flattened_WGS84WM/MapServer/0) (`NATL_Truck_Network_Comm_Veh_Acc`, `Truck_Weight_Limit_Class`; updated weekly by KYTC; codes from [TR](https://transportation.ky.gov/Planning/Documents/TR.pdf) and [TW](https://transportation.ky.gov/Planning/Documents/TW.pdf) metadata) | [KYTC DataMart disclaimer](https://datamart.kytc.ky.gov/DMdisclaimer2.html): as is, may be viewed, copied, distributed and used; credit KYTC | `data/ky-truck/X_Y.json` (1° squares; `index.json` lists them) | Monthly job |
| Michigan rest areas and welcome centers (data ready, not on the map yet) | MI | [MDOT MdotRestAreaPublic](https://gisagomdot.state.mi.us/arcgis/rest/services/MDOT/MdotRestAreaPublic/MapServer/0); truck space counts from the FHWA truck parking survey within 400 m | [MDOT open data terms](https://www.michigan.gov/mdot/business/open-data): as is, no warranty | `data/official-stops/MI-rest.geojson` | Monthly job |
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
| Hand-added restrictions (red dashes), e.g. US-129 "Tail of the Dragon" | Single roads | News releases and signs, road shapes from OpenStreetMap | Per entry, listed in the popup | `data/manual-restrictions.geojson` | Monthly job |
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
| `fetch_manual.py` | Road shapes for hand-added restrictions |
| `fetch_indiana.py` | INDOT bridge clearances and Extra Heavy Duty Highways |
| `fetch_ny.py` | NYC truck routes and New York parkways |
| `fetch_illinois.py` | IDOT truck routes and ton structures, Chicago limits and no-truck streets |
| `fetch_cities.py` | Big-city truck data: Philadelphia no-thru-truck streets; Memphis checked (needs a city login) |
| `fetch_northeast.py` | Massachusetts, Baltimore and WV511 bans (`data/ne-restrictions.geojson`); OpenStreetMap no-truck streets for VA, WV, NC, SC, CT, RI, NH, VT, ME, DE, OH, PA, KY, MI in 1° squares (`data/osm-truck/`) |
| `fetch_nc.py` | North Carolina truck routes and posted roads (NCDOT Road Characteristics, cut with GDAL in the job) |
| `fetch_kentucky.py` | Kentucky truck network and weight classes (KYTC Highway Information System) in 1° squares (`data/ky-truck/`) |
| `fetch_michigan.py` | Michigan rest areas and welcome centers (MDOT), for the official-stops layer |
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

