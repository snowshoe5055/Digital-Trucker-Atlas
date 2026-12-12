# State queue (2 states a day)

Worked by the daily scheduled task, top to bottom: the first 2 unchecked lines each day.
A line marked (SOLO DAY) is a big state and gets a day to itself: do it alone, and never pair it with the line before it.
Tick a line (`- [x]`) and add the date and a few words when it's done. Edit the order freely.

**Every state, every day (added Dec 11):** also look up the state's chain law (when and where chains
are required, which vehicles) and its seasonal or spring frost-law weight limits (dates, roads, how much
weight is cut). Put them in `data/state-limits.json` under that state as `"chain"` and `"frost"` (a short
plain sentence each, cited in `sources`), or `"None found"` when the state has none. Only from the state's
statute or DOT page, like the rest of the limits. The Limits panel shows both rows.

**Weigh stations and rest areas (added Dec 12):** these come automatically from OpenStreetMap once a state is in
the monthly job's OpenStreetMap loop (`scripts/build_stops.py`), so keep every state in that loop. Also check the
state DOT's open data for an official weigh station, port of entry, rest area or truck parking layer; if one is
openly licensed, note it in the tracker (it may be better than OpenStreetMap). Note in the report how many weigh
stations and rest areas the state got. Location only: open/closed status is not public data.

**Kingpin rule, search tip (added Dec 11):** before marking a state's kingpin (`kpra`) as "Not set", search
for "kingpin", "king pin", "wheelbase" AND "bridge law" (many states and drivers call it the bridge law), and
read the state DOT's motor carrier or truck size handbook, not just the statute. Maryland's 41 ft rule is only
in its SHA handbook (Ch. XII C.3), not in the length statute.

- [x] Ohio: OpenStreetMap no-truck streets; recheck ODOT for truck bans; Columbus, Cleveland, Cincinnati (OKI freight map); APU rule. Done 2026-12-12: OpenStreetMap no-truck streets (map squares); ODOT and the cities have no truck restriction layers; OKI freight layers have no license; no APU allowance in Ohio law; Limits panel weights, chains, thaw cuts
- [x] Pennsylvania: OpenStreetMap no-truck streets (local town bans); Pittsburgh. Done 2026-12-12: OpenStreetMap no-truck streets (map squares); Pittsburgh/WPRDC has no truck data; Limits panel axle weights, chains (winter tiers), spring postings
- [ ] Kentucky: KYTC truck data; Louisville, Lexington; APU rule
- [ ] Michigan: MDOT truck network/restrictions (seasonal weight is not permanent); Detroit, Grand Rapids; APU rule
- [ ] Georgia: OpenStreetMap no-truck streets; Atlanta Freight ATL ordinance; Savannah
- [ ] Tennessee: OpenStreetMap no-truck streets; Nashville, Memphis (city data needs a login), Knoxville, Chattanooga
- [ ] Florida: FDOT truck data; Miami, Tampa, Orlando, Jacksonville
- [ ] Alabama: ALDOT truck data; Birmingham, Montgomery, Mobile
- [ ] Mississippi: MDOT truck data; Jackson
- [ ] Louisiana: DOTD truck data; New Orleans, Baton Rouge; APU rule
- [ ] Arkansas: ARDOT truck data; Little Rock; APU rule
- [ ] Missouri: MoDOT truck data; St. Louis, Kansas City
- [ ] Iowa: Iowa DOT truck data; Des Moines
- [ ] Minnesota: MnDOT truck data (check the GIS Commons lead); Minneapolis, St. Paul
- [ ] Wisconsin: WisDOT designated highway maps; Milwaukee, Madison
- [ ] (SOLO DAY) Texas: TxDOT truck data; Houston, Dallas, San Antonio, Austin, El Paso
- [ ] Oklahoma: OpenStreetMap no-truck streets; Oklahoma City, Tulsa; finish Limits panel (kingpin, doubles, overall)
- [ ] Kansas: KDOT truck data; Wichita, Kansas City KS
- [ ] Nebraska: NDOT truck data; Omaha, Lincoln
- [ ] South Dakota: SDDOT truck data; Sioux Falls; finish Limits panel
- [ ] North Dakota: NDDOT truck data; Fargo; finish Limits panel
- [ ] Colorado: CDOT truck data (chain law corridors are seasonal, not permanent); Denver
- [ ] New Mexico: NMDOT truck data; Albuquerque; finish Limits panel
- [ ] Arizona: ADOT truck data; Phoenix, Tucson; finish Limits panel
- [ ] Utah: UDOT truck data; Salt Lake City; finish Limits panel
- [ ] Nevada: NDOT truck data; Las Vegas, Reno; finish Limits panel
- [ ] Idaho: ITD truck data (129,000 lb routes); Boise; finish Limits panel
- [ ] Montana: MDT truck data; Billings; finish Limits panel
- [ ] Wyoming: WYDOT truck data; Cheyenne; finish Limits panel
- [ ] Oregon: ODOT truck data; Portland; finish Limits panel
- [ ] Washington: WSDOT truck restrictions (data.wsdot.wa.gov TravelInfoTruckRestrictions); Seattle, Tacoma, Spokane; finish Limits panel
- [ ] (SOLO DAY) California: Caltrans truck network (STAA, California Legal, KPRA advisory routes); Los Angeles, San Francisco, San Diego, Sacramento
- [ ] District of Columbia: finish Limits panel
- [ ] New York official stops (no map work yet): Text Stops (data.ny.gov c3dv-qqzw, 90 places), Rest Areas Across NY (qebf-4fd8, with truck spaces and open/closed), Thruway Travel Plazas and Parking/Rest Areas (mj5h-8ei4). First read the OPEN-NY Terms of Use (https://data.ny.gov/download/77gx-ii52/application/pdf) and confirm they allow use in a free public app; if yes, add them to scripts/build_stops.py (official data wins over OpenStreetMap within 400 m)
- [ ] Backfill chain and frost laws (no map work) for states done before Dec 11: New York, New Jersey, Connecticut, Rhode Island, Massachusetts
- [ ] Backfill chain and frost laws: Vermont, New Hampshire, Maine, Delaware, Maryland
- [ ] Backfill chain and frost laws: Virginia, West Virginia, North Carolina, South Carolina, Indiana, Illinois
- [ ] Recheck kingpin rules marked "Not set" with the search tip above: Delaware, Massachusetts, North Carolina, West Virginia, Indiana, Ohio (states still in the queue get rechecked on their own day)
