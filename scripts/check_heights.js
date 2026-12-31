// Compares every state's and city's low clearance list with the height signs volunteers mapped in OpenStreetMap.
// Where a mapped sign on the SAME road (the names match), within 150 ft of the spot, is 3 inches or more lower,
// data/height-checks.json gets the sign's height, and the map shows that one. It never raises a height.
//
//   node scripts/check_heights.js FOLDER
//
// FOLDER holds osm_XX.json files from Overpass, one per state: [way id, lon, lat, maxheight, highway, name, ref, ...]
// from: area["ISO3166-2"="US-XX"]["admin_level"="4"]->.a; way(area.a)["highway"]["maxheight"]; out center tags;
// Heights are read with the map's own code (index.html), so the numbers here are the numbers on the map.
const fs = require('fs'), path = require('path');
const root = path.join(__dirname, '..'), page = fs.readFileSync(path.join(root, 'index.html'), 'utf8');
const cut = (from, to) => { const a = page.indexOf(from), b = page.indexOf(to, a); if (a < 0 || b < 0) throw new Error('not found: ' + from); return page.slice(a, b); };
const map = new Function(cut('    function heightInInches', '    // The federal bridge data has MEASURED heights') +
  cut('    const OSM_FIXES', '    async function osmClearances') + cut('    function nyRoad', '    const STATE_CLEARANCE_FILES') +
  cut('    const STATE_CLEARANCE_FILES', '    // Where a height sign mapped on the same road') +
  'return { heightInInches, feetLabel, OSM_FIXES, STATE_CLEARANCE_FILES };')();

const ROADS = /^(motorway|trunk|primary|secondary|tertiary|unclassified|residential)(_link)?$/;
const SKIP = new Set(['tx', 'ok', 'nm']);      // these already use the mapped signs
const READ = new Set(['az84-rr']);             // sign read in Street View, December 2026: 13' 7", same as ADOT's list
const SHORT = { STREET: 'ST', AVENUE: 'AVE', AV: 'AVE', ROAD: 'RD', DRIVE: 'DR', BOULEVARD: 'BLVD' };
const JUNK = new Set(('ST AVE RD DR BLVD PARKWAY PKWY PLACE PL LANE LN N S E W NORTH SOUTH EAST WEST NW NE SW SE HIGHWAY HWY CITY COUNTY OLD THE OF AND ' +
  'CR SR US STATE NB SB EB WB AT ON UNDER OVER RAILROAD RAMP ROUTE LOOP CT TOWNSHIP LOCAL PARK LAKE RIVER').split(' '));
const words = text => new Set(String(text || '').toUpperCase().replace(/[^A-Z0-9]+/g, ' ').trim().split(' ')
  .map(x => SHORT[x] || x).filter(x => x && !JUNK.has(x) && !/^\d{5}|^9\d\d[A-Z]/.test(x)));

function roadName(code, p) {
  if (code === 'in') return p.under;
  if (code === 'ny') { const m = /^(\d{1,3}[A-Z]?)\s+\1 /.exec(p.crossed || ''); return m ? m[1] : p.crossed; }
  if (code === 'chicago') return String(p.where).split('/')[0].replace(/^\d+ /, '');
  return p.road || p.route || p.where;
}

const meters = (a, b) => Math.hypot((a.lon - b.lon) * 111320 * Math.cos(a.lat * Math.PI / 180), (a.lat - b.lat) * 111320);
const cells = new Map(), cell = (lon, lat) => Math.round(lon * 100) + ',' + Math.round(lat * 100);
let signs = 0;
for (const file of fs.readdirSync(process.argv[2]).filter(f => /^osm_..\.json$/.test(f))) {
  for (const [id, lon, lat, tag, road, name, ref] of JSON.parse(fs.readFileSync(path.join(process.argv[2], file)))) {
    // only heights written in feet, the way US signs are
    const inches = map.OSM_FIXES[id] ? null : map.heightInInches(tag);
    if (!inches || inches < 72 || !ROADS.test(road) || !/['’]/.test(tag)) continue;
    signs++;
    const key = cell(lon, lat);
    if (!cells.has(key)) cells.set(key, []);
    cells.get(key).push({ id, lon, lat, inches, words: new Set([...words(name), ...words(ref)]) });
  }
}

const out = {}, count = {};
// Signs read in Street View (December 2026) that the names can't match: SR-53 is Broadway in Gary, one 12' 5" sign for both railroad bridges
// K-147 under I-70 westbound at Ogallah, KS: 13' 9"
// East Mountain Road under I-90, Westfield, MA: 10' 6"; Main Street under I-91, Springfield, MA: 14' 2"
const SIGNS = { wy10074: 174, 'maW25049-4JQ': 126, 'maW25049-4JP': 126, 'maS24054-10F': 170, 'coE16DI': 169, 'ks0098-B0017': 165, 'in90002-North': 149, 'in90002-South': 149, 'in90003-South': 149 };
for (const source of map.STATE_CLEARANCE_FILES) {
  const code = /data\/(\w+)-clearances/.exec(source.file)[1];
  if (SKIP.has(code)) continue;
  for (const f of JSON.parse(fs.readFileSync(path.join(root, source.file))).features) {
    const p = f.properties, spot = source.spot(p), at = { lon: f.geometry.coordinates[0], lat: f.geometry.coordinates[1] };
    if (p.deck || spot.inches >= 190 || READ.has(spot.id)) continue;
    if (SIGNS[spot.id] < spot.inches) {
      out[spot.id] = { was: spot.inches, sign: SIGNS[spot.id], read: 1 };
      count[code] = (count[code] || 0) + 1;
      continue;
    }
    const mine = words(roadName(code, p));
    const near = [];
    for (let i = -1; i <= 1; i++) for (let j = -1; j <= 1; j++) {
      const key = (Math.round(at.lon * 100) + i) + ',' + (Math.round(at.lat * 100) + j);
      for (const s of cells.get(key) || []) if (meters(at, s) <= 45 && [...mine].some(w => s.words.has(w))) near.push(s);
    }
    // a sign that agrees with the list means the lower one belongs to the next bridge
    if (!near.length || near.some(s => Math.abs(s.inches - spot.inches) < 3)) continue;
    const low = near.reduce((a, b) => b.inches < a.inches ? b : a);
    if (low.inches >= spot.inches) continue;
    out[spot.id] = { was: spot.inches, sign: low.inches, way: low.id };
    count[code] = (count[code] || 0) + 1;
  }
}
const total = Object.keys(out).length;
if (signs < 10000 || total < 100) throw new Error('too few signs (' + signs + ') or checks (' + total + '): not saved');
fs.writeFileSync(path.join(root, 'data/height-checks.json'),
  '{\n' + Object.keys(out).sort().map(id => JSON.stringify(id) + ':' + JSON.stringify(out[id])).join(',\n') + '\n}\n');
console.log(signs + ' mapped signs; ' + total + ' spots use a lower sign:', count);
