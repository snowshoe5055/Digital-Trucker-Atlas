// Report button: "Something on the road" (with a spot on the map) and "Problem with the app".
// GitHub Pages can't send email, so a small script in the owner's own Google account does it
// (scripts/report-mailer.gs has the script and the setup steps). REPORT_URL is that script's web address.
// Never put the email address itself here: this file is public. With no address, reports stay on the phone.
// Uses from index.html: map, make, copyText, parseCoords, censusLookup, placeLabel, PHOTON, US_BOX.
(function () {
  const REPORT_URL = 'https://script.google.com/macros/s/AKfycbwSQtEUbwDAPqEjSSygVZFPdFT-2vlioc1gLH3JKTHBUD2VWnhQKQVC_5ck_azjpbT0dw/exec';
  const MAX_PHOTOS = 5;
  const PHOTO_SIDE = 1600;                    // longest side in pixels: signs stay readable, files stay small
  const MAX_BYTES = 9 * 1024 * 1024;          // the script takes about 10 MB in all

  const ROAD_TYPES = ['Low bridge or wrong height', 'Weigh station', 'Rest area, plaza or parking', 'Truck route or no-truck road',
                      'Weight limit or bridge', 'Closed road or detour', 'Something else'];
  const APP_TYPES = ['Something looks wrong', 'Something doesn\u2019t work', 'Slow or won\u2019t load', 'Idea', 'Something else'];

  const css = document.createElement('style');
  css.textContent = `
    #report-toggle {
      position: absolute; bottom: 196px; left: 10px; z-index: 1; background: white; color: #b00020;
      border: 2px solid #b00020; border-radius: 8px; font: bold 14px sans-serif; padding: 8px 10px; min-height: 40px;
      box-shadow: 0 1px 4px rgba(0,0,0,0.3);
    }
    #report { position: fixed; inset: 0; z-index: 900; background: rgba(18,48,79,0.75); display: flex;
      align-items: center; justify-content: center; padding: 10px; font: 16px/1.4 sans-serif; color: #222; }
    #report[hidden], #report [hidden], #report-aim[hidden] { display: none; }
    #report .panel { background: white; border-radius: 12px; width: 100%; max-width: 520px; max-height: 100%;
      overflow-y: auto; box-sizing: border-box; padding: 14px 16px 16px; position: relative; }
    #report h2 { margin: 0 44px 8px 0; font-size: 20px; color: #12304f; }
    #report .x { position: absolute; top: 6px; right: 6px; width: 44px; height: 44px; border: 0; background: none; font-size: 28px; color: #333; }
    #report .safe { margin: 0 0 10px; font-size: 14px; color: #b00020; font-weight: bold; }
    #report .pick { display: block; width: 100%; text-align: left; margin: 10px 0 0; padding: 14px; border: 2px solid #12304f;
      border-radius: 10px; background: white; color: #222; font: 14px/1.4 sans-serif; }
    #report .pick b { display: block; font-size: 17px; color: #12304f; }
    #report label, #report .label { display: block; font-weight: bold; margin: 14px 0 5px; }
    #report input[type=text], #report select, #report textarea { width: 100%; box-sizing: border-box; font: 16px sans-serif; color: #222;
      background: white; padding: 11px; border: 1px solid #767676; border-radius: 8px; }
    #report textarea { min-height: 96px; resize: vertical; }
    #report .row { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 8px; }
    #report .small, #report-aim button { min-height: 44px; padding: 0 14px; border: 2px solid #12304f; border-radius: 8px;
      background: white; color: #12304f; font: bold 14px sans-serif; }
    #report .send { width: 100%; min-height: 50px; margin-top: 16px; border: 0; border-radius: 8px; background: #12304f; color: white; font: bold 17px sans-serif; }
    #report .send:disabled { background: #5d6f80; }
    #report .hint { font-size: 13px; color: #555; margin: 6px 0 0; }
    #report .err { color: #b00020; font-size: 14px; font-weight: bold; margin: 6px 0 0; }
    #report .err:empty, #report .hint:empty { display: none; }
    #report .hits button { display: block; width: 100%; text-align: left; padding: 11px; border: 1px solid #ccc; border-top: 0; background: white; color: #222; font: 15px sans-serif; }
    #report .hits button:first-child { border-top: 1px solid #ccc; margin-top: 8px; }
    #report .shots { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 8px; }
    #report .shots:empty { display: none; }
    #report .shot { position: relative; width: 84px; height: 84px; }
    #report .shot img { width: 84px; height: 84px; object-fit: cover; border-radius: 8px; }
    #report .shot button { position: absolute; top: -4px; right: -4px; width: 32px; height: 32px; border-radius: 50%; border: 2px solid white; background: #b00020; color: white; font: bold 16px sans-serif; padding: 0; }
    #report-aim { position: absolute; inset: 0; z-index: 890; pointer-events: none; font: 15px sans-serif; }
    #report-aim .cross { position: absolute; left: 50%; top: 50%; width: 46px; height: 46px; margin: -23px 0 0 -23px; }
    #report-aim .bar { position: absolute; left: 10px; right: 10px; bottom: 30px; max-width: 460px; margin: 0 auto; background: white; color: #222;
      border-radius: 12px; padding: 12px; box-shadow: 0 4px 18px rgba(0,0,0,0.35); pointer-events: auto; }
    #report-aim .bar div { display: flex; gap: 8px; margin-top: 10px; }
    #report-aim .bar button { flex: 1; }
    #report-aim .bar .yes { background: #12304f; color: white; }`;
  document.head.append(css);

  document.getElementById('stops-toggle').insertAdjacentHTML('beforebegin',
    '<button id="report-toggle" type="button" title="Report something on the road or a problem with the app">Report</button>');
  document.body.insertAdjacentHTML('beforeend', `
    <div id="report" role="dialog" aria-modal="true" aria-labelledby="report-title" hidden>
      <div class="panel">
        <button type="button" class="x" aria-label="Close">&times;</button>
        <h2 id="report-title" tabindex="-1">Send a report</h2>
        <p class="safe">Not while driving. Park first. In an emergency, call 911.</p>
        <div id="report-choose">
          <button type="button" class="pick" data-kind="road"><b>Something on the road</b>Low bridge, scale, truck route, closed road, or a spot that's wrong on the map</button>
          <button type="button" class="pick" data-kind="app"><b>Problem with the app</b>Something broken, slow or confusing, or an idea</button>
          <p class="hint" id="report-waiting"></p>
        </div>
        <form id="report-form" novalidate hidden>
          <label for="report-type">What is it about?</label>
          <select id="report-type"></select>
          <div id="report-where">
            <label for="report-spot">Where is it?</label>
            <input type="text" id="report-spot" autocomplete="off" placeholder="Address or coordinates" aria-describedby="report-spot-info report-spot-err">
            <div class="row">
              <button type="button" class="small" id="report-find">Find address</button>
              <button type="button" class="small" id="report-here">Use my location</button>
              <button type="button" class="small" id="report-map">Pick on map</button>
            </div>
            <div class="hits" id="report-hits"></div>
            <p class="hint" id="report-spot-info" aria-live="polite"></p>
            <p class="err" id="report-spot-err" aria-live="polite"></p>
          </div>
          <label for="report-text">What did you see?</label>
          <textarea id="report-text" maxlength="4000" aria-describedby="report-text-err"></textarea>
          <p class="err" id="report-text-err" aria-live="polite"></p>
          <div class="label">Pictures (up to ${MAX_PHOTOS})</div>
          <button type="button" class="small" id="report-add">Add pictures</button>
          <input type="file" id="report-files" accept="image/*" multiple hidden>
          <div class="shots" id="report-shots"></div>
          <p class="err" id="report-shots-err" aria-live="polite"></p>
          <p class="hint" id="report-extra"></p>
          <button type="submit" class="send" id="report-send">Send report</button>
        </form>
        <div id="report-done" hidden>
          <p id="report-result" role="status"></p>
          <button type="button" class="send" id="report-close">Back to the map</button>
        </div>
      </div>
    </div>
    <div id="report-aim" hidden>
      <svg class="cross" viewBox="0 0 46 46" aria-hidden="true"><g fill="none" stroke="white" stroke-width="7"><circle cx="23" cy="23" r="12"/><path d="M23 0v17M23 29v17M0 23h17M29 23h17"/></g><g fill="none" stroke="#b00020" stroke-width="3"><circle cx="23" cy="23" r="12"/><path d="M23 1v16M23 29v16M1 23h16M29 23h16"/></g></svg>
      <div class="bar">Move the map until the cross is on the spot.<div><button type="button" id="report-aim-no">Cancel</button><button type="button" class="yes" id="report-aim-yes">Use this spot</button></div></div>
    </div>`);

  const $ = id => document.getElementById('report-' + id);
  const box = document.getElementById('report');
  let kind = 'road', spot = null, photos = [], placeSeq = 0, busy = false;   // spot: {lat, lon, from, place}

  // The map, or null when it couldn't load: a report about that must still go out
  function theMap() { try { return map; } catch (err) { return null; } }

  // ---------- Opening, closing and switching ----------
  function screen(name) {
    for (const id of ['choose', 'form', 'done']) $(id).hidden = id !== name;
    box.querySelector('.panel').scrollTop = 0;
  }
  function open() {
    if (!busy) { screen('choose'); $('title').textContent = 'Send a report'; }
    box.hidden = false;
    $('title').focus();
    showWaiting();
  }
  function close() { box.hidden = true; $('toggle').focus(); }
  function start(which) {
    if (which !== kind || !$('type').options.length) {
      kind = which;
      $('type').replaceChildren(...(kind === 'road' ? ROAD_TYPES : APP_TYPES).map(t => new Option(t)));
    }
    const road = kind === 'road';
    $('title').textContent = road ? 'Something on the road' : 'Problem with the app';
    $('where').hidden = !road;
    document.querySelector('label[for=report-text]').textContent = road ? 'What did you see?' : 'What happened?';
    $('text').placeholder = road ? 'Example: sign says 12\' 6", the map says 13\' 2"' : 'What did you tap, and what did you expect to see?';
    $('extra').textContent = (road ? '' : 'Your phone type and the map area on your screen are sent too, to help find the problem. ') +
      'Reports are emailed to the map\u2019s owner through Google. Don\u2019t include private details.';
    for (const x of ['spot', 'text', 'shots']) $(x + '-err').textContent = '';
    screen('form');
    $('title').focus();
  }
  $('toggle').addEventListener('click', open);
  box.querySelector('.x').addEventListener('click', close);
  $('close').addEventListener('click', close);
  box.querySelectorAll('.pick').forEach(b => b.addEventListener('click', () => start(b.dataset.kind)));
  document.addEventListener('keydown', e => {
    if (box.hidden) return;
    if (e.key === 'Escape') return close();
    if (e.key !== 'Tab') return;   // keep Tab inside the box
    const all = [...box.querySelectorAll('button, input, select, textarea')].filter(x => x.offsetParent && !x.disabled);
    const first = all[0], last = all[all.length - 1];
    if (e.shiftKey && (document.activeElement === first || document.activeElement === $('title'))) { e.preventDefault(); last.focus(); }
    else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
  });

  // ---------- The spot ----------
  const text5 = s => s.lat.toFixed(5) + ', ' + s.lon.toFixed(5);

  // Coordinates go in the box; the address nearest to them is looked up when there's a signal
  async function setSpot(lat, lon, from, place) {
    spot = { lat, lon, from, place: place || '' };
    const mine = spot;
    $('spot').value = text5(spot);
    $('spot-err').textContent = '';
    $('hits').replaceChildren();
    const say = () => { $('spot-info').textContent = [from, mine.place && 'Near ' + mine.place].filter(Boolean).join('. '); };
    say();
    if (place || !navigator.onLine) return;
    try {
      const r = await fetch(PHOTON.replace(/api\/$/, 'reverse') + '?lang=en&lat=' + lat.toFixed(5) + '&lon=' + lon.toFixed(5));
      const f = ((await r.json()).features || [])[0];
      if (f) { const l = placeLabel(f.properties); mine.place = [l.main, l.sub].filter(Boolean).join(', '); }
    } catch (err) { /* no address: the coordinates are enough */ }
    if (spot === mine) say();
  }

  $('spot').addEventListener('input', () => {
    placeSeq++; spot = null;
    $('spot-info').textContent = ''; $('spot-err').textContent = ''; $('hits').replaceChildren();
  });
  $('spot').addEventListener('keydown', e => { if (e.key === 'Enter') { e.preventDefault(); find(); } });
  $('find').addEventListener('click', find);

  async function find() {
    const typed = $('spot').value.trim();
    if (!typed) { $('spot-err').textContent = 'Type an address first.'; $('spot').focus(); return; }
    const c = parseCoords(typed);
    if (c) return setSpot(c[1], c[0], 'Coordinates you typed');
    if (!navigator.onLine) { $('spot-err').textContent = 'Finding an address needs a signal. You can still send what you typed.'; return; }
    const seq = ++placeSeq;
    $('spot-err').textContent = ''; $('spot-info').textContent = 'Looking\u2026'; $('hits').replaceChildren();
    let hits = [];
    try {
      if (/^\d/.test(typed)) hits = await censusLookup(typed);
    } catch (err) { /* try the other search */ }
    try {
      if (!hits.length) {
        const m = map.getCenter();
        const r = await fetch(PHOTON + '?' + new URLSearchParams({ q: typed, limit: 5, lang: 'en', bbox: US_BOX, lat: m.lat.toFixed(3), lon: m.lng.toFixed(3) }));
        hits = ((await r.json()).features || []).filter(f => !f.properties.countrycode || f.properties.countrycode === 'US');
      }
    } catch (err) { /* nothing found: said below */ }
    if (seq !== placeSeq) return;
    $('spot-info').textContent = hits.length ? 'Pick the right one:' : '';
    if (!hits.length) { $('spot-err').textContent = 'Couldn\u2019t find that address. You can still send it as typed, or pick the spot on the map.'; return; }
    $('hits').replaceChildren(...hits.map(f => {
      const l = placeLabel(f.properties), name = [l.main, l.sub].filter(Boolean).join(', ');
      const b = make('button', '', name);
      b.type = 'button';
      b.addEventListener('click', () => { const [x, y] = f.geometry.coordinates; setSpot(y, x, 'From the address', name); $('spot').focus(); });
      return b;
    }));
  }

  $('here').addEventListener('click', () => {
    if (!navigator.geolocation) { $('spot-err').textContent = 'This phone can\u2019t share its location here.'; return; }
    const seq = ++placeSeq;
    $('spot-err').textContent = ''; $('spot-info').textContent = 'Getting your location\u2026';
    navigator.geolocation.getCurrentPosition(p => {
      if (seq !== placeSeq) return;
      const feet = Math.round(p.coords.accuracy * 3.28084);
      setSpot(p.coords.latitude, p.coords.longitude, 'Your location, good to about ' + feet.toLocaleString('en-US') + ' ft');
    }, e => {
      if (seq !== placeSeq) return;
      $('spot-info').textContent = '';
      $('spot-err').textContent = e.code === 1 ? 'Location is turned off for this app. Allow it in your phone\u2019s settings, or pick the spot on the map.'
                                              : 'Couldn\u2019t get your location. Try again, or pick the spot on the map.';
    }, { enableHighAccuracy: true, timeout: 20000, maximumAge: 0 });
  });

  $('map').addEventListener('click', () => {
    if (!theMap()) { $('spot-err').textContent = 'The map isn\u2019t loaded. Type the address or use your location.'; return; }
    if (spot) map.jumpTo({ center: [spot.lon, spot.lat], zoom: Math.max(map.getZoom(), 15) });
    box.hidden = true;
    $('aim').hidden = false;
    $('aim-yes').focus();
  });
  function aimDone(use) {
    $('aim').hidden = true;
    box.hidden = false;
    if (use) { placeSeq++; const c = map.getCenter(); setSpot(c.lat, c.lng, 'Picked on the map'); }
    $('map').focus();
  }
  $('aim-yes').addEventListener('click', () => aimDone(true));
  $('aim-no').addEventListener('click', () => aimDone(false));

  // ---------- Pictures: made smaller, which also drops the hidden details (like GPS) phones put in them ----------
  function shrink(file) {
    return new Promise((resolve, reject) => {
      const img = new Image(), url = URL.createObjectURL(file);
      img.onerror = () => { URL.revokeObjectURL(url); reject(new Error('unreadable')); };
      img.onload = () => {
        const k = Math.min(1, PHOTO_SIDE / Math.max(img.naturalWidth, img.naturalHeight));
        const c = document.createElement('canvas');
        c.width = Math.max(1, Math.round(img.naturalWidth * k)); c.height = Math.max(1, Math.round(img.naturalHeight * k));
        const g = c.getContext('2d');
        g.fillStyle = 'white'; g.fillRect(0, 0, c.width, c.height);
        g.drawImage(img, 0, 0, c.width, c.height);
        URL.revokeObjectURL(url);
        c.toBlob(b => (b ? resolve(b) : reject(new Error('no picture'))), 'image/jpeg', 0.85);
      };
      img.src = url;
    });
  }
  function drawPhotos() {
    $('shots').replaceChildren(...photos.map((p, i) => {
      const d = make('div', 'shot', ''), img = document.createElement('img'), b = make('button', '', '\u00d7');
      img.src = p.url; img.alt = 'Picture ' + (i + 1);
      b.type = 'button'; b.setAttribute('aria-label', 'Remove picture ' + (i + 1));
      b.addEventListener('click', () => { URL.revokeObjectURL(p.url); photos = photos.filter(x => x !== p); $('shots-err').textContent = ''; drawPhotos(); });
      d.append(img, b);
      return d;
    }));
    $('add').disabled = photos.length >= MAX_PHOTOS;
  }
  $('add').addEventListener('click', () => $('files').click());
  $('files').addEventListener('change', async () => {
    const files = [...$('files').files];
    $('files').value = '';
    $('shots-err').textContent = '';
    $('send').disabled = true;
    for (const f of files) {
      if (photos.length >= MAX_PHOTOS) { $('shots-err').textContent = 'Only ' + MAX_PHOTOS + ' pictures fit in one report.'; break; }
      try {
        const blob = await shrink(f);
        if (photos.reduce((n, p) => n + p.blob.size, blob.size) > MAX_BYTES) { $('shots-err').textContent = 'Those pictures are too big for one report.'; break; }
        photos.push({ blob, url: URL.createObjectURL(blob) });
      } catch (err) { $('shots-err').textContent = 'Couldn\u2019t read one of those pictures. Try a screenshot of it.'; }
    }
    $('send').disabled = false;
    drawPhotos();
  });

  // ---------- Reports waiting for a signal, kept on this phone ----------
  function store(mode, work) {
    return new Promise((resolve, reject) => {
      const r = indexedDB.open('atlas-reports', 1);
      r.onupgradeneeded = () => r.result.createObjectStore('waiting', { keyPath: 'id' });
      r.onerror = () => reject(r.error);
      r.onsuccess = () => {
        const db = r.result, t = db.transaction('waiting', mode), q = work(t.objectStore('waiting'));
        t.oncomplete = () => { db.close(); resolve(q.result); };
        t.onerror = t.onabort = () => { db.close(); reject(t.error); };
      };
    });
  }
  const waiting = () => store('readonly', s => s.getAll()).catch(() => []);
  async function showWaiting() {
    const n = (await waiting()).length;
    $('waiting').textContent = n ? n + (n === 1 ? ' report is' : ' reports are') + ' saved on this phone, waiting to send.' : '';
  }

  const toBase64 = blob => new Promise((resolve, reject) => {
    const f = new FileReader();
    f.onload = () => resolve(f.result.slice(f.result.indexOf(',') + 1));
    f.onerror = () => reject(f.error);
    f.readAsDataURL(blob);
  });
  async function post(report) {
    if (!REPORT_URL) throw new Error('reports are not set up');
    const { id, kind, about, place, fields } = report;
    const body = JSON.stringify({ id, kind, about, place, fields, pictures: await Promise.all(report.photos.map(toBase64)) });
    const stop = new AbortController(), timer = setTimeout(() => stop.abort(), 90000);
    try {
      // Sent as plain text: Google's script addresses don't answer the extra check browsers make before sending JSON.
      // The report's id lets the script skip a second copy when an answer got lost on the way back.
      const r = await fetch(REPORT_URL, { method: 'POST', body, credentials: 'omit', signal: stop.signal });
      const answer = await r.json();
      if (answer.drop) console.log('Report refused:', answer.message);
      else if (!answer.ok) throw new Error(answer.message || 'HTTP ' + r.status);
    } finally { clearTimeout(timer); }
  }
  let sending = false;
  async function sendWaiting() {
    if (sending || !REPORT_URL || !navigator.onLine) return;
    sending = true;
    const run = async () => {
      for (const r of await waiting()) {
        try { await post(r); } catch (err) { console.log('Report still waiting:', r.id, err); continue; }
        await store('readwrite', s => s.delete(r.id));
      }
    };
    try { await (navigator.locks ? navigator.locks.request('atlas-reports', run) : run()); }   // one open tab sends at a time
    catch (err) { console.log('Reports still waiting:', err); }
    sending = false;
  }
  window.addEventListener('online', sendWaiting);
  setTimeout(sendWaiting, 8000);

  // ---------- Sending ----------
  $('text').addEventListener('input', () => { $('text-err').textContent = ''; });
  $('form').addEventListener('submit', async e => {
    e.preventDefault();
    if (busy) return;
    const road = kind === 'road', words = $('text').value.trim();
    if (road && !spot) {
      const c = parseCoords($('spot').value);
      if (c) spot = { lat: c[1], lon: c[0], from: 'Coordinates you typed', place: '' };
    }
    const where = $('spot').value.trim();
    $('text-err').textContent = words || photos.length ? '' : 'Write a few words or add a picture.';
    $('spot-err').textContent = road && !where ? 'Add the spot: type it, use your location, or pick it on the map.' : '';
    if ($('spot-err').textContent) return $('spot').focus();
    if ($('text-err').textContent) return $('text').focus();

    const now = new Date(), type = $('type').value, m = theMap(), c = m && m.getCenter();
    const id = now.toISOString().replace(/\D/g, '').slice(2, 14) + '-' + Math.random().toString(36).slice(2, 5);
    const fields = [['Report', id], ['About', type], ['Description', words || '(picture only)']];
    if (road && spot) {
      fields.push(['Coordinates', text5(spot)], ['Spot from', spot.from]);
      if (spot.place) fields.push(['Address nearby', spot.place]);
    } else if (road) fields.push(['Address as typed', where]);
    else {
      fields.push(['Map on screen', m ? c.lat.toFixed(4) + ', ' + c.lng.toFixed(4) + ', zoom ' + m.getZoom().toFixed(1) : 'map did not load'],
                  ['Buttons on', [...document.querySelectorAll('button[id$=-toggle][aria-pressed=true]')].map(b => b.textContent.trim()).join(', ') || 'none'],
                  ['Phone or computer', navigator.userAgent], ['Screen', innerWidth + ' x ' + innerHeight + (navigator.onLine ? '' : ', no signal')]);
    }
    fields.push(['App version', document.lastModified], ['Written', now.toString().replace(/ \(.*/, '')], ['Pictures', String(photos.length)]);
    const place = road ? (spot ? spot.place || text5(spot) : where) : '';
    const report = { id, kind, about: type, place, fields, photos: photos.map(p => p.blob) };

    busy = true;
    $('send').disabled = true; $('send').textContent = 'Sending\u2026';
    let result;
    try {
      if (!navigator.onLine) throw new Error('no signal');
      await post(report);
      result = 'Sent. Thank you for the report.';
    } catch (err) {
      console.log('Report not sent:', err);
      try {
        await store('readwrite', s => s.put(report));
        result = navigator.onLine ? 'It couldn\u2019t be sent just now. It\u2019s saved on this phone and will be sent the next time you open the map.'
                                  : 'No signal. The report is saved on this phone and will be sent when you\u2019re back online with the map open.';
      } catch (err2) { result = ''; }
    }
    busy = false;
    $('send').disabled = false; $('send').textContent = 'Send report';
    if (!result) { $('text-err').textContent = 'It couldn\u2019t be sent or saved. Your words are still here: try again in a minute.'; return; }
    photos.forEach(p => URL.revokeObjectURL(p.url));
    photos = []; spot = null; drawPhotos();
    $('form').reset(); $('spot-info').textContent = ''; $('hits').replaceChildren();
    $('result').textContent = result;
    screen('done');
    if (box.hidden) return;
    $('close').focus();
  });
})();
