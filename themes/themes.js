// Fun looks for the map, picked under Themes at the bottom of the Key. Only the background map, buttons and
// panels change. Truck routes, bans, clearances and stop signs keep their normal colors (or their night colors on
// the dark looks), so background roads stay pale or grey and never use a truck line's color.
// The choice is saved on the phone as 'mapTheme'. The Saint Christopher page shows when Medieval is picked, or every
// time the atlas opens if the driver ticks that box (any look), saved as 'saintOnOpen'. Art, fonts and credits: themes/README.md
const Themes = (function () {
  const LIST = {
    neon: {
      name: 'Neon grid', dark: true, font: 'atlas-neon', size: 0.85, caps: true, bar: '#02070d',
      land: '#02070d', area: '#030b14', green: '#04140f', water: '#041a2b', building: '#062033', buildingEdge: '#0c4a68',
      roads: ['#d9fbff', '#6f8288', '#4a5f67', '#2c4149', '#1e2f36'], glow: '#00e5ff', casing: '#02070d',
      rail: '#1d2f38', border: '#4d7c8a', text: '#e6fbff', waterText: '#7fd8f5', roadText: '#b9e6ee', halo: '#02070d'
    },
    terminal: {
      name: 'Old terminal', dark: true, font: 'atlas-terminal', size: 1.2, caps: true, bar: '#031006',
      land: '#031006', area: '#04140a', green: '#041a0a', water: '#06260f', building: '#0a2a13', buildingEdge: '#15572a',
      roads: ['#c9efd2', '#8bb596', '#567a60', '#345240', '#223a2b'], casing: '#020a04',
      rail: '#1a3a24', border: '#5f8a6a', text: '#9dffb8', waterText: '#6fd890', roadText: '#b4f5c6', halo: '#020a04'
    },
    pixel: {
      name: '8-bit', dark: false, font: 'atlas-pixel', size: 0.66, caps: true, bar: '#1b1b3a', pixels: 1.24,
      land: '#c3e6a0', area: '#d2edb6', green: '#a5d685', water: '#a9d8ff', building: '#dcb38a', buildingEdge: '#7a4318',
      roads: ['#ffffff', '#ffffff', '#fffbe6', '#fbf4d6', '#efe6bd'], casing: '#8b7f6a',
      rail: '#8a8a8a', border: '#4a4a6a', text: '#ffffff', waterText: '#ffffff', roadText: '#ffffff', halo: '#1b1b3a', haloWidth: 2
    },
    city: {
      name: 'Night city', dark: true, font: 'atlas-neon', size: 0.85, caps: true, bar: '#140a24',
      land: '#140a24', area: '#190d2c', green: '#12203a', water: '#0a1f4a', building: '#231340', buildingEdge: '#4a2a7a',
      roads: ['#efe4f7', '#a598b8', '#6f6385', '#4a4060', '#352c49'], glow: '#ff2fa8', casing: '#0c0518',
      rail: '#352c49', border: '#8f86a8', text: '#f7ee3b', waterText: '#7fe6ff', roadText: '#ffc4e6', halo: '#140a24'
    },
    medieval: {
      name: 'Medieval', dark: false, font: 'atlas-medieval', size: 1.08, bar: '#4a1a10', churches: true,
      land: '#efdcae', area: '#ead3a0', green: '#d3cd97', water: '#b5cdc6', building: '#dcc298', buildingEdge: '#a5875c',
      roads: ['#fffaf0', '#fdf5e2', '#f9eed3', '#f6e8c6', '#e3cd9c'], casing: '#a08a66',
      rail: '#b5a078', border: '#a3967d', text: '#5a1010', waterText: '#1f3f5a', roadText: '#3a2413', halo: '#f6e8c6', haloWidth: 1.8
    }
  };
  const here = document.currentScript.src.replace(/[^/]*$/, '');
  const root = document.documentElement;
  let id = null, map = null, onChange = null, ships = [], saint = false, styles = null;
  try { id = localStorage.getItem('mapTheme'); } catch (err) {}
  try { saint = localStorage.getItem('saintOnOpen') === '1'; } catch (err) {}
  if (!Object.prototype.hasOwnProperty.call(LIST, id)) id = null;

  // The fonts, frames and art in this file are only fetched once they are needed
  function loadStyles() {
    styles = styles || new Promise(done => {
      const link = Object.assign(document.createElement('link'), { rel: 'stylesheet', href: here + 'themes.css', onload: () => done(true) });
      link.onerror = () => { link.remove(); styles = null; done(false); };   // no signal: try again next time
      document.head.append(link);
    });
    return styles;
  }

  function mark() {
    if (id) root.dataset.theme = id; else delete root.dataset.theme;
    if (id || saint) loadStyles();
  }
  mark();

  // Multiply a map text size, whichever way the map's style writes it
  function scale(value, by) {
    if (typeof value === 'number') return value * by;
    if (Array.isArray(value) && value[0] === 'interpolate') return value.map((v, i) => i > 3 && i % 2 === 0 ? scale(v, by) : v);
    if (Array.isArray(value) && value[0] === 'step') return value.map((v, i) => i > 1 && i % 2 === 0 ? scale(v, by) : v);
    if (value && value.stops) return Object.assign({}, value, { stops: value.stops.map(([z, v]) => [z, scale(v, by)]) });
    return Array.isArray(value) ? ['*', by, value] : 16 * by;
  }

  // Changes for one layer of the background map: { paint: {...}, layout: {...} }
  function base(layer) {
    const t = LIST[id], lid = layer.id, kind = layer['source-layer'] || '', old = layer.layout || {}, paint = {}, layout = {};
    const road = /motorway/.test(lid) ? 0 : /trunk|primary/.test(lid) ? 1 : /secondary|tertiary|link/.test(lid) ? 2 : /path/.test(lid) ? 4 : 3;
    if (layer.type === 'background') paint['background-color'] = t.land;
    else if (layer.type === 'raster') paint['raster-opacity'] = 0;
    else if (layer.type === 'fill-extrusion') paint['fill-extrusion-opacity'] = 0;
    else if (layer.type === 'fill') {
      if ((layer.paint || {})['fill-pattern']) paint['fill-opacity'] = 0;
      else {
        paint['fill-color'] = kind === 'water' ? t.water : kind === 'building' ? t.building :
          kind === 'park' || /wood|grass|cemetery|pitch|track/.test(lid) ? t.green : t.area;
        paint['fill-outline-color'] = kind === 'building' ? t.buildingEdge : paint['fill-color'];
      }
    } else if (layer.type === 'line') {
      const casing = /casing/.test(lid);
      paint['line-color'] = kind.startsWith('water') ? t.water : kind === 'park' ? t.green : kind === 'boundary' ? t.border :
        kind === 'aeroway' ? t.roads[3] : /rail/.test(lid) ? t.rail : casing ? (t.glow && road < 2 ? t.glow : t.casing) : t.roads[road];
      if (casing && t.glow && road < 2) {
        paint['line-blur'] = ['interpolate', ['linear'], ['zoom'], 5, 1, 12, 7];
        paint['line-opacity'] = road ? 0.22 : 0.5;
        paint['line-width'] = ['interpolate', ['linear'], ['zoom'], 5, 2, 9, 7, 13, 16, 18, 34];
      }
    } else if (layer.type === 'symbol' && !/shield/.test(lid)) {   // route number signs stay as they are
      if (kind === 'poi' || /one_way/.test(lid)) { paint['text-opacity'] = 0; paint['icon-opacity'] = 0; }
      else {
        const water = kind.startsWith('water'), roadName = kind.startsWith('transportation');
        paint['text-color'] = water ? t.waterText : roadName ? t.roadText : t.text;
        paint['text-halo-color'] = t.halo;
        paint['text-halo-width'] = t.haloWidth || 1.4;
        paint['text-halo-blur'] = 0;
        layout['text-font'] = [t.font];
        layout['text-size'] = scale(old['text-size'], t.size);
        if (t.caps) layout['text-transform'] = 'uppercase';
        if (t.churches && /label_(town|city)/.test(lid)) {
          const town = /town/.test(lid);
          layout['icon-image'] = town ? ['step', ['zoom'], '', 9, 'church-town', 12.5, ''] : ['step', ['zoom'], '', 6, 'church-city', 12.5, ''];
          layout['icon-size'] = 1;
          layout['icon-anchor'] = 'bottom';
          layout['icon-allow-overlap'] = false;
          layout['icon-optional'] = true;
          layout['text-anchor'] = 'top';
          layout['text-offset'] = [0, 0.1];
        }
      }
    }
    return { paint: paint, layout: layout };
  }

  // Church pictures for the Medieval map. Drawn at double size so they stay sharp.
  function addChurches() {
    ['church-town', 'church-city'].forEach(name => {
      if (map.hasImage(name)) return;
      const img = new Image(name === 'church-town' ? 56 : 92, name === 'church-town' ? 56 : 84);
      img.onload = () => { if (!map.hasImage(name)) map.addImage(name, img, { pixelRatio: 2 }); };
      img.src = here + 'art/' + name + '.svg';
    });
  }

  // Everything that isn't a map layer: grid, scan lines, parchment, frame, ships
  function decorate() {
    ships.forEach(m => m.remove());
    ships = [];
    document.querySelectorAll('.theme-art').forEach(el => el.remove());
    const t = LIST[id];
    if (t) {
      const over = document.createElement('div');
      over.className = 'theme-art theme-over';
      map.getCanvas().after(over);            // above the map, below every sign
      if (id === 'medieval') {
        const frame = document.createElement('div');
        frame.className = 'theme-art theme-frame';
        frame.innerHTML = '<i></i><i></i><i></i><i></i><b></b><b></b><b></b><b></b>';
        document.body.append(frame);
        // Open water only, far from any road
        ships = [[-68, 36], [-74.5, 29.5], [-90, 26], [-128, 40], [-125, 31], [-150, 52], [-66, 21.5]].map(spot => {
          const ship = document.createElement('div');
          ship.className = 'theme-ship';
          return new maplibregl.Marker({ element: ship }).setLngLat(spot).addTo(map);
        });
      }
    }
    map.setPixelRatio(t && t.pixels ? t.pixels : window.devicePixelRatio || 1);
    map.resize();
  }

  // The Saint Christopher painting
  async function opening() {
    if (!(await loadStyles()) || document.getElementById('theme-opening')) return;
    const page = document.createElement('div');
    page.id = 'theme-opening';
    page.setAttribute('role', 'dialog');
    page.setAttribute('aria-modal', 'true');
    page.setAttribute('aria-labelledby', 'theme-opening-title');
    page.innerHTML = '<div class="picture"><h2 id="theme-opening-title">Truck Atlas</h2></div>' +
      '<div class="words"><p>Saint Christopher,<br>patron of travelers,<br><em>watch over us.</em></p>' +
      '<button type="button">Begin thy journey</button>' +
      '<p class="plain warn">Not for navigation. Always obey posted signs.</p>' +
      '<p class="plain credit">Saint Christopher, colour lithograph. <a href="https://wellcomecollection.org/works/cqs9g5tq" target="_blank" rel="noopener">Wellcome Collection</a>, ' +
      '<a href="https://creativecommons.org/licenses/by/4.0/" target="_blank" rel="noopener">CC BY 4.0</a>. Cropped and brightened.</p></div>' +
      '<b></b><b></b><b></b><b></b>';
    const close = () => { page.remove(); document.removeEventListener('keydown', keys, true); };
    const keys = event => { if (event.key === 'Escape') close(); };
    page.querySelector('button').addEventListener('click', close);
    page.querySelector('.picture').addEventListener('click', close);
    document.addEventListener('keydown', keys, true);
    document.body.append(page);
    page.querySelector('button').focus({ preventScroll: true });
  }

  function pick(next) {
    id = Object.prototype.hasOwnProperty.call(LIST, next) ? next : null;
    try { if (id) localStorage.setItem('mapTheme', id); else localStorage.removeItem('mapTheme'); } catch (err) {}
    mark();
    if (onChange) onChange();
    if (map) decorate();
    showChoice();
    if (id === 'medieval') opening();
  }

  function showChoice() {
    document.querySelectorAll('#theme-list button').forEach(b => b.setAttribute('aria-pressed', b.value === (id || '') ? 'true' : 'false'));
  }

  return {
    get now() { return id ? LIST[id] : null; },
    base: base,
    pick: pick,
    addChurches: () => { if (id === 'medieval') addChurches(); },
    // Map lettering: ours for plain letters, the normal font for everything else
    request(url, type) {
      const m = type === 'Glyphs' && /\/(atlas-\w+)\/(\d+-\d+)\.pbf/.exec(decodeURIComponent(url));
      if (!m) return { url: url };
      return { url: m[2] === '0-255' ? here + 'glyphs/' + m[1] + '/0-255.pbf' : url.replace(/\/atlas-\w+\//, '/Noto%20Sans%20Regular/') };
    },
    // Hook up the map and the list in the Key. changed() recolors the map.
    start(theMap, changed) {
      map = theMap;
      onChange = changed;
      const list = document.getElementById('theme-list'), open = document.getElementById('theme-open');
      [['', 'Normal']].concat(Object.keys(LIST).map(k => [k, LIST[k].name])).forEach(([value, name]) => {
        const b = Object.assign(document.createElement('button'), { type: 'button', value: value, textContent: name });
        b.addEventListener('click', () => {
          pick(value);
          const key = document.getElementById('key-toggle');
          if (key.getAttribute('aria-expanded') === 'true') key.click();   // out of the way, to see the new look
        });
        list.append(b);
      });
      const box = Object.assign(document.createElement('input'), { type: 'checkbox', id: 'theme-saint', checked: saint });
      box.addEventListener('change', () => {
        saint = box.checked;
        try { if (saint) localStorage.setItem('saintOnOpen', '1'); else localStorage.removeItem('saintOnOpen'); } catch (err) {}
        if (saint) loadStyles();
      });
      const label = document.createElement('label');
      label.append(box, ' Show Saint Christopher every time the atlas opens (works with any look)');
      list.append(label);
      open.addEventListener('click', () => {
        list.hidden = !list.hidden;
        open.setAttribute('aria-expanded', list.hidden ? 'false' : 'true');
        if (!list.hidden) list.scrollIntoView({ block: 'nearest' });
      });
      showChoice();
      if (id) decorate();
      if (saint) opening();
    }
  };
})();
