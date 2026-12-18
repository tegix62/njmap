/* global maplibregl, topojson */
import './motion.js';
import { bbox, makeLocator, bearing, distanceMi, compass16, dirWord } from './geo.js';
import { resolveGroups } from './confusables.js';
import { store } from './store.js';
import { initDrive } from './drive.js';
import { initExplore } from './explore.js';
import { initPractice } from './practice.js';
import { notes, migrateRoadKeys } from './notes.js';
import { LABEL_EXPR } from './roadlabel.js';
import { buildStyle, MUNI_LABEL_IDS, PLACE_LAYER_IDS } from './style.js';
import { THEMES } from './theme.js';
import { activeRegion, switchRegion, ALL_REGIONS, needsRegionChoice, setRegion, REGION_BLURB } from './region.js';
import { initAnchors } from './anchors.js';
import { initGridGame } from './gridgame.js';
import { initGridClassic } from './gridclassic.js';
import { initFrames } from './frames.js';
import { initOrbit } from './orbit.js';
import { initWall } from './wall.js';
import { createLooks } from './looks.js';
import { createToolbar } from './toolbar.js';
import { createPerfTest } from './perftest.js';
import { initProgress } from './progress.js';
import { initCouncil } from './goblin/ui/council.js';
import { askHome } from './goblin/ui/home.js';
import { initTrees } from './trees.js';
import { initDeep } from './deep.js';
// entries from the home page that are their own mode on the New Jersey map (not one of the tabs)
const SIDE_MODES = ['goblin', 'trees', 'deep'];

/** Map filter for one road, by the label people use ("I-287", "Columbia Turnpike"). */
const roadFilter = (label) => (label ? ['==', LABEL_EXPR, label] : ['==', ['get', 'ref'], '__none__']);

const TYPE_ABBR = { Township: 'Twp', Borough: 'Boro', City: 'City', Town: 'Town', Village: 'Vlg' };

const DEFAULT_SETTINGS = {
  voice: true,
  sayRoads: true, // Drive: say the road you are on ("Route 17 north.")
  voiceHints: true,
  voiceGuess: false,
  voiceURI: '', // which of the phone's text-to-speech voices to use ('' = the phone's default); see Settings → More voice
  voiceRate: 1,
  voicePitch: 1,
  rememberPlaces: false, // opt-in: visited towns + drive routes, on this phone only
  driveQuiz: false, // spoken questions while driving (no tapping)
  driveQuizMin: 4, // minutes between them
  mapStyle: 'ink',
  effects: 'saver', // 'saver' (default): the looks keep their colours and shapes but drop the costly extras; 'full': every effect
  richTexture: false, // Paper look: full-screen fibre and texture swim (heavier on the battery)
  look: 'plain', // the map's look: plain (the theme), paper, or ps1 (see js/looks.js)
  basemap: 'streets',
  northUp: false,
  northLine: true, // Drive: a line from you to the N on the map edge
  driveInset: true, // Drive: overview circle of your town and its neighbors
  sayCardinal: true, // Drive: "Heading north." when you settle onto N/E/S/W
  driveLabels: true,
  wakeLock: true,
  phoneCompass: true,
};

/** One big button per map: the first-run chooser and the switcher use the same cards. */
function regionCards(into, current, onPick) {
  into.innerHTML = Object.entries(REGION_BLURB)
    .map(
      ([id, r]) =>
        `<button class="wopt${id === current ? ' on' : ''}" data-region="${id}"><span class="wt">${r.name}${id === current ? ' <small>· current</small>' : ''}</span><span class="wd">${r.line}</span></button>`
    )
    .join('');
  for (const b of into.querySelectorAll('.wopt')) b.addEventListener('click', () => onPick(b.dataset.region));
}

/** First launch: pick a map before anything else shows. */
function askRegion() {
  return new Promise((resolve) => {
    const w = document.getElementById('welcome');
    w.hidden = false;
    document.body.classList.add('welcoming');
    regionCards(document.getElementById('welcomeChoices'), null, (id) => {
      setRegion(id);
      w.hidden = true;
      document.body.classList.remove('welcoming');
      resolve();
    });
  });
}

async function main() {
  // the home page: Goblin mode or Normal mode (remembered for this session)
  const entry = new URLSearchParams(location.search).has('wall') ? 'nj' : await askHome();   // ?wall: straight to the New Jersey tour
  // the two maps on the home page: open the one chosen (saved as your map, as the in-app switcher does)
  const MAP_ENTRY = { nj: 'nj', nyc: 'manhattan' };
  if (MAP_ENTRY[entry] && activeRegion().id !== MAP_ENTRY[entry]) { switchRegion(MAP_ENTRY[entry]); return; }
  if (MAP_ENTRY[entry]) setRegion(MAP_ENTRY[entry]);
  if (SIDE_MODES.includes(entry) && activeRegion().id !== 'nj') {   // Goblin mode is New Jersey only: open the NJ map for this visit without changing the saved map
    const u = new URL(location.href); u.searchParams.set('region', 'nj'); location.replace(u.toString()); return;
  }
  if (needsRegionChoice()) { if (SIDE_MODES.includes(entry)) setRegion('nj'); else await askRegion(); }
  const region = activeRegion();
  document.body.dataset.region = region.id;
  document.title = `${REGION_BLURB[region.id]?.tag === 'NJ' ? 'NJ' : 'Manhattan'} Townfinder`;
  const tag = REGION_BLURB[region.id]?.tag || region.id;
  for (const b of document.querySelectorAll('#regionTog button')) {
    b.classList.toggle('on', b.dataset.region === region.id);
    b.setAttribute('aria-pressed', String(b.dataset.region === region.id));
  }
  document.getElementById('map').setAttribute('aria-label', `Map of ${REGION_BLURB[region.id]?.name || region.name}`);
  const [topo, sectionsByKey] = await Promise.all([
    fetch(region.data).then((r) => r.json()),
    region.sections
      ? fetch(region.sections)
          .then((r) => r.json())
          .catch(() => ({}))
      : {},
  ]);
  const fc = (o) => topojson.feature(topo, topo.objects[o]);
  const munisFC = fc('munis');
  const labelsFC = fc('labels');
  const countiesFC = fc('counties');
  const countyLabelsFC = fc('countylabels');
  const nbIdx = topojson.neighbors(topo.objects.munis.geometries);

  const nameCount = {};
  for (const f of munisFC.features) nameCount[f.properties.n] = (nameCount[f.properties.n] || 0) + 1;

  const munis = munisFC.features.map((f, i) => {
    const p = f.properties;
    const dup = nameCount[p.n] > 1;
    return {
      id: i,
      n: p.n,
      t: p.t,
      full: p.full,
      c: p.c,
      p: p.p,
      key: `${p.full}|${p.c}`,
      dup,
      mapLabel: dup ? `${p.n} ${TYPE_ABBR[p.t] || p.t}` : p.n,
      geom: f.geometry,
      bbox: bbox(f.geometry),
      pt: labelsFC.features[i].geometry.coordinates,
    };
  });
  // A town entirely inside another ("doughnut" towns: Sussex in Wantage,
  // Freehold Boro in Freehold Twp): one neighbor, and every edge of its
  // outline shared with it (so not a shore or river town with one neighbor).
  const flatArcs = (a) => (Array.isArray(a) ? a.flatMap(flatArcs) : [a < 0 ? ~a : a]);
  const geoms = topo.objects.munis.geometries;
  const arcUse = new Map();
  for (const g of geoms) for (const a of new Set(flatArcs(g.arcs))) arcUse.set(a, (arcUse.get(a) || 0) + 1);
  munis.forEach((m, i) => {
    m.neighbors = nbIdx[i].map((j) => munis[j]);
    m.enclosedBy = m.neighbors.length === 1 && flatArcs(geoms[i].arcs).every((a) => arcUse.get(a) > 1) ? m.neighbors[0] : null;
    // Villages / sections inside this municipality: [{name, known}], well-known first
    m.sections = (sectionsByKey[m.key] || []).map(([name, known, cands]) => ({ name, known: !!known, cands: cands || [] }));
  });
  // Names drawn on the map as sections. Skip any that are also a municipality's
  // name (Hanover's "Monroe"), which would read as the wrong town.
  // Built-in village locations: use a candidate only if it really falls inside
  // this municipality (a same-named place elsewhere must not mislabel the map).
  {
    const locate0 = makeLocator(munis);
    for (const m of munis) for (const x of m.sections) x.pt = x.cands.find((p) => locate0(p) === m) || null;
  }
  const muniNames = new Set(munis.map((m) => m.n.toLowerCase()));
  // Names the background map's own place points may label (those without a built-in location)
  const sectionNames = [...new Set(munis.flatMap((m) => m.sections.filter((x) => !x.pt).map((x) => x.name)))].filter(
    (n) => !muniNames.has(n.toLowerCase())
  );
  const byKey = new Map(munis.map((m) => [m.key, m]));
  // "Well-known" flag (see the region config); every Manhattan neighborhood counts.
  {
    const wk = region.wellKnown;
    const seats = new Set(wk ? wk.seats : []);
    const names = new Set(wk ? wk.names : []);
    const lmTowns = new Set(region.landmarks.map((l) => l.town));
    const pairs = new Set(region.confusables.filter((g) => g.note).flatMap((g) => g.names));
    for (const m of munis)
      m.wellKnown = !wk || m.p >= wk.minPop || seats.has(m.key) || names.has(m.n) || names.has(`${m.n}|${m.c}`) || lmTowns.has(m.key) || pairs.has(m.n);
  }
  const confusables = resolveGroups(munis, region.confusables);
  const counties = countiesFC.features.map((f) => f.properties.c).sort();
  if (region.groupOrder) counties.sort((a, b) => region.groupOrder.indexOf(a) - region.groupOrder.indexOf(b));

  const settings = { ...DEFAULT_SETTINGS, ...store.get('settings', {}) };
  // "Remember where I've been" off means nothing about your travel is kept,
  // including anything saved before it existed or before it was turned off.
  const forgetTravel = () => ['visited', 'trips', 'spokenRoads'].forEach((k) => store.del(k));
  if (!settings.rememberPlaces) forgetTravel();
  migrateRoadKeys();

  // ---- map ------------------------------------------------------------------
  const base = location.href.replace(/[#?].*$/, '').replace(/[^/]*$/, '');
  const munisData = {
    type: 'FeatureCollection',
    features: munisFC.features.map((f, i) => ({ type: 'Feature', id: i, properties: { c: f.properties.c }, geometry: f.geometry })),
  };
  const labelsData = {
    type: 'FeatureCollection',
    features: munis.map((m) => ({
      type: 'Feature',
      id: m.id,
      properties: { label: m.mapLabel, p: m.p, wk: m.wellKnown ? 1 : 0 },
      geometry: { type: 'Point', coordinates: m.pt },
    })),
  };
  const empty = { type: 'FeatureCollection', features: [] };
  const landmarks = region.landmarks.filter((l) => byKey.has(l.town)).map((l, i) => ({ ...l, id: i, m: byKey.get(l.town) }));
  const landmarksData = {
    type: 'FeatureCollection',
    features: landmarks.map((l) => ({ type: 'Feature', id: l.id, properties: { name: l.name }, geometry: { type: 'Point', coordinates: l.pt } })),
  };
  if (!['streets', 'light', 'none'].includes(settings.basemap)) settings.basemap = 'streets';
  const regionLabels = {
    type: 'FeatureCollection',
    features: Object.entries(region.superGroups || {}).map(([name, cs]) => {
      const ms = munis.filter((m) => cs.includes(m.c));
      const pt = [ms.reduce((a, m) => a + m.pt[0], 0) / ms.length, ms.reduce((a, m) => a + m.pt[1], 0) / ms.length];
      return { type: 'Feature', properties: { name }, geometry: { type: 'Point', coordinates: pt } };
    }),
  };
  const anchorsData = (list) => ({
    type: 'FeatureCollection',
    features: list.map((a, i) => ({ type: 'Feature', id: i, properties: { name: a.name }, geometry: { type: 'Point', coordinates: a.pt } })),
  });

  const theme = THEMES[settings.mapStyle] || THEMES.ink;
  document.body.classList.toggle('ink', !!theme.inkMode);
  const built = buildStyle({
    theme,
    base,
    basemap: settings.basemap,
    sectionNames,
    Z: region.zooms,
    majorSize: region.majorSize,
    groupTint: region.groupTint,
    attribution: region.attribution,
    highways: region.highways,
    innerBorders: !!region.innerBorders,
    data: {
      munis: munisData,
      counties: countiesFC,
      // the borders between areas only (no outer edge), for regions that ask for it
      muniEdges: region.innerBorders ? topojson.mesh(topo, topo.objects.munis, (a, b) => a !== b) : null,
      countyEdges: region.innerBorders ? topojson.mesh(topo, topo.objects.counties, (a, b) => a !== b) : null,
      labels: labelsData,
      countyLabels: countyLabelsFC,
      regionLabels,
      landmarks: landmarksData,
      nature: {
        type: 'FeatureCollection',
        features: (region.nature || []).map((n) => ({ type: 'Feature', properties: { name: n.name, kind: n.kind }, geometry: { type: 'Point', coordinates: n.pt } })),
      },
      sectionPts: {
        type: 'FeatureCollection',
        features: munis.flatMap((m) =>
          m.sections
            .filter((x) => x.pt && !muniNames.has(x.name.toLowerCase()))
            .map((x) => ({ type: 'Feature', properties: { name: x.name }, geometry: { type: 'Point', coordinates: x.pt } }))
        ),
      },
      anchors: anchorsData(store.get('anchors', [])),
      empty,
    },
  });

  const map = new maplibregl.Map({
    container: 'map',
    attributionControl: false,
    bounds: region.bounds,
    fitBoundsOptions: { padding: 20 },
    maxBounds: region.maxBounds,
    dragRotate: true,
    pitchWithRotate: false,
    touchPitch: false,
    style: built.style,
  });
  map.addControl(new maplibregl.AttributionControl({ compact: true }), 'bottom-left');
  map.addControl(new maplibregl.ScaleControl({ unit: 'imperial', maxWidth: 90 }), 'bottom-left');
  // Wait for the style only (all local), not 'load', which also waits on
  // background tiles and would stall with no signal.
  await new Promise((r) => (map.isStyleLoaded() ? r() : map.once('style.load', r)));

  // ---- shared context ---------------------------------------------------------
  const $ = (s) => document.querySelector(s);
  const hudEl = $('#hud');
  const sheetEl = $('#sheet');
  const highlighted = new Map();
  let labelsOn = true;
  let focused = [];
  let tinted = [];
  let toastTimer = 0;

  hudEl.addEventListener('click', (e) => { if (e.target.closest('.hudkick') && ctx.openPicker) ctx.openPicker(); });
  const ctx = {
    map,
    munis,
    byKey,
    counties,
    countyShapes: countiesFC,
    confusables,
    settings,
    store,
    locate: makeLocator(munis),
    pos: null, // {pt, acc, speed, heading, t}
    mode: null,
    region,
    theme,
    /** Ink mode: shade a place by how well you know it (from spaced review). */
    setKnow(m) {
      if (!theme.inkMode || !m || m.id == null) return;
      const r = store.get('srs', {})[m.key];
      const level = !r ? 0 : r.b >= 3 ? 3 : r.b >= 1 ? 2 : 1;
      map.setFeatureState({ source: 'munis', id: m.id }, { know: level });
    },
    sub: (m) => region.sub(m),
    groupName: (c) => region.groupName(c),
    name: (m) => (m.dup ? `${m.n} ${TYPE_ABBR[m.t] || m.t} (${m.c})` : m.n),
    saveSettings() {
      store.set('settings', settings);
    },
    hud(html) {
      // a running game can name itself: a small tappable line above whatever the card says (ctx.hudKicker), so every game says which it is and offers the way to another
      hudEl.innerHTML = html && ctx.hudKicker ? `<button type="button" class="hudkick" data-act="picker">${ctx.hudKicker} <span>change ▾</span></button>${html}` : html;
      hudEl.hidden = !html;
      requestAnimationFrame(updateEdges);
    },
    sheet(html) {
      sheetEl.classList.remove('hubsheet');   // (the Play hub adds it back after drawing)
      sheetEl.innerHTML = html;
      sheetEl.hidden = !html;
      requestAnimationFrame(updateEdges);
    },
    highlight(id, kind) {
      if (kind) {
        map.setFeatureState({ source: 'munis', id }, { hl: kind });
        highlighted.set(id, kind);
      } else {
        map.removeFeatureState({ source: 'munis', id }, 'hl');
        highlighted.delete(id);
      }
    },
    clearHighlights(except) {
      for (const id of [...highlighted.keys()]) if (!except || !except(id, highlighted.get(id))) ctx.highlight(id, null);
    },
    reveal(items) {
      // priority: right 0, wrong 1, the question 2, everything else 3 (minor)
      const L = theme.label;
      const prio = (c) => (c === L.good ? 0 : c === L.bad ? 1 : c === L.q ? 2 : 3);
      map.getSource('reveal').setData({
        type: 'FeatureCollection',
        features: items.map(({ m, color, label, pt, key }) => ({
          type: 'Feature',
          properties: { label: label || m.mapLabel, color, prio: key ? 2 : prio(color) },
          geometry: { type: 'Point', coordinates: pt || m.pt },
        })),
      });
    },
    /** Several lines at once: [{coords, color?}] */
    lines(list) {
      map.getSource('qline').setData({
        type: 'FeatureCollection',
        features: list.map((l) => ({ type: 'Feature', properties: l.color ? { color: l.color } : {}, geometry: { type: 'LineString', coordinates: l.coords } })),
      });
    },
    /** Draw a recorded trip's route (or clear it with null). */
    trip(coords) {
      map.getSource('trip').setData(coords ? { type: 'Feature', properties: {}, geometry: { type: 'LineString', coordinates: coords } } : empty);
    },
    line(coords) {
      map.getSource('qline').setData(
        coords ? { type: 'Feature', properties: {}, geometry: { type: 'LineString', coordinates: coords } } : empty
      );
    },
    showLabels(on) {
      labelsOn = on;
      for (const id of MUNI_LABEL_IDS) map.setLayoutProperty(id, 'visibility', on ? 'visible' : 'none');
      map.setLayoutProperty('section-label', 'visibility', on && settings.basemap !== 'none' ? 'visible' : 'none');
      map.setLayoutProperty('section-label-local', 'visibility', on ? 'visible' : 'none');
      for (const id of PLACE_LAYER_IDS) map.setLayoutProperty(id, 'visibility', on ? 'visible' : 'none');
    },
    padding() {
      const top = hudEl.hidden ? 12 : hudEl.getBoundingClientRect().bottom + 12;
      const sheetTop = sheetEl.hidden ? $('#tabs').getBoundingClientRect().top : sheetEl.getBoundingClientRect().top;
      const bottom = Math.max(12, window.innerHeight - sheetTop + 12);
      return { top, bottom, left: 16, right: 56 };
    },
    /** Animation length, or 0 when the phone asks for reduced motion. */
    dur: (ms) => (matchMedia('(prefers-reduced-motion: reduce)').matches ? 0 : ms),
    /**
     * Frame a set of places. opts.bearing turns the map at the same time
     * (one smooth move instead of a snap); default keeps the current heading.
     */
    fit(items, maxZoom = 13, opts = {}) {
      // fitBounds adds any padding already stored on the map; keep it at zero.
      const mp = map.getPadding();
      if (mp.top || mp.bottom || mp.left || mp.right) map.setPadding({ top: 0, bottom: 0, left: 0, right: 0 });
      let b = null;
      for (const it of items) {
        const bb = Array.isArray(it) ? [it[0], it[1], it[0], it[1]] : it.bbox;
        b = b ? [Math.min(b[0], bb[0]), Math.min(b[1], bb[1]), Math.max(b[2], bb[2]), Math.max(b[3], bb[3])] : bb;
      }
      if (!b) return;
      map.fitBounds(
        [
          [b[0], b[1]],
          [b[2], b[3]],
        ],
        { padding: (() => { const p = ctx.padding(), m = opts.margin || 0; return { top: p.top + m, bottom: p.bottom + m, left: p.left + m, right: p.right + m }; })(), maxZoom, bearing: opts.bearing ?? map.getBearing(), pitch: opts.pitch ?? 0, duration: ctx.dur(opts.duration ?? 800), essential: true }
      );
    },
    /** "12 mi NW of Clifton" style phrase: where `to` sits relative to `from`. */
    relative(fromPt, toPt) {
      const d = distanceMi(fromPt, toPt);
      const dir = compass16(bearing(fromPt, toPt));
      return { d, dir, text: `${d < 10 ? d.toFixed(1) : Math.round(d)} mi ${dir}`, words: `${d < 10 ? d.toFixed(1) : Math.round(d)} miles ${dirWord(dir)}` };
    },
    /** Queued, so a town announcement doesn't cut off a road note (or vice versa). */
    speak(text) {
      if (!settings.voice || !('speechSynthesis' in window)) return;
      const u = new SpeechSynthesisUtterance(text);
      ctx.applyVoice(u);
      ctx.lastSpokenAt = Date.now();
      speechSynthesis.speak(u);
    },
    /** Give an utterance the voice, speed and pitch chosen in Settings (the phone's own voice list; nothing is downloaded by the app). */
    applyVoice(u) {
      u.lang = 'en-US';
      try {
        const v = settings.voiceURI && speechSynthesis.getVoices().find((x) => x.voiceURI === settings.voiceURI);
        if (v) { u.voice = v; u.lang = v.lang; }
      } catch { /* no voice list: the default voice */ }
      u.rate = +settings.voiceRate || 1;
      u.pitch = +settings.voicePitch || 1;
    },
    setBasemap(key) {
      settings.basemap = key;
      ctx.saveSettings();
      for (const [l, modes] of built.baseLayers)
        map.setLayoutProperty(l.id, 'visibility', modes.split(' ').includes(key) ? 'visible' : 'none');
      ctx.showLabels(labelsOn);
    },
    /**
     * Sections of `m` that the loaded background tiles can place on the map:
     * Map<lowercased name, {name, pt}>. Empty offline or with the basemap off.
     */
    placedSections(m) {
      const out = new Map();
      for (const x of m.sections) if (x.pt) out.set(x.name.toLowerCase(), { name: x.name, pt: x.pt });
      if (!m.sections.length || settings.basemap === 'none' || !map.getSource('omt')) return out;
      const want = new Map(m.sections.map((x) => [x.name.toLowerCase(), x.name]));
      let feats = [];
      try {
        feats = map.querySourceFeatures('omt', { sourceLayer: 'place' });
      } catch {
        return out;
      }
      for (const f of feats) {
        const n = f.properties && f.properties.name;
        if (!n || f.geometry.type !== 'Point') continue;
        const k = n.toLowerCase();
        if (!want.has(k) || out.has(k)) continue;
        const pt = f.geometry.coordinates;
        if (ctx.locate(pt) !== m) continue; // must actually sit inside this town
        out.set(k, { name: want.get(k), pt });
      }
      return out;
    },
    landmarks,
    notes,
    /** Places you've starred to learn ("someone mentioned Harrison"). On this phone only. */
    myList: {
      has: (m) => !!store.get('mylist', {})[m.key],
      keys: () => Object.keys(store.get('mylist', {})),
      toggle(m) {
        const l = store.get('mylist', {});
        if (l[m.key]) delete l[m.key];
        else l[m.key] = Date.now();
        store.set('mylist', l);
        return !!l[m.key];
      },
    },
    /**
     * Focus a town: tint its neighbors and fade every other town label.
     * Pass null to clear.
     */
    focus(m) {
      for (const id of focused) map.removeFeatureState({ source: 'labels', id }, 'focus');
      for (const id of tinted) if (highlighted.get(id) === 'near') ctx.highlight(id, null);
      focused = [];
      tinted = [];
      if (m) {
        for (const o of [m, ...m.neighbors]) {
          map.setFeatureState({ source: 'labels', id: o.id }, { focus: true });
          focused.push(o.id);
        }
        for (const o of m.neighbors)
          if (!highlighted.has(o.id)) {
            ctx.highlight(o.id, 'near');
            tinted.push(o.id);
          }
      }
      map.setGlobalStateProperty('focusing', !!m);
    },
    /** The big highway with this label (Turnpike, Parkway, I-80…), if any. */
    hwy: (label) => region.highways.find((h) => h.label === label) || null,
    /** A small color swatch for a highway label ('' for ordinary roads). */
    swatch(label) {
      const h = ctx.hwy(label);
      return h ? `<span class="sw" style="background:${h.color}"></span>` : '';
    },
    /** Light up one whole highway across the map, in its own color. */
    focusHighway(h) {
      if (!h) return ctx.focusRoad(null);
      map.setFilter('road-focus', roadFilter(h.label));
      map.setPaintProperty('road-focus', 'line-color', h.color);
    },
    /** Hide or show road numbers on the map (hidden while a road question is open). */
    showRoadRefs(on) {
      for (const id of ['road-ref-major', 'road-ref'])
        map.setLayoutProperty(id, 'visibility', on && settings.basemap === 'streets' ? 'visible' : 'none');
    },
    /** Highlight one road by its label on the map; null clears. */
    focusRoad(label, color) {
      map.setFilter('road-focus', roadFilter(label));
      map.setPaintProperty('road-focus', 'line-color', color || theme.hl.sel);
      if (!label) map.setFilter('road-focus-bad', roadFilter(null));
    },
    /** The road you picked when it was wrong (drawn in the "wrong" color). */
    focusRoadBad(label) {
      map.setFilter('road-focus-bad', roadFilter(label));
    },
    toast(msg, ms = 3200) {
      const t = $('#toast');
      t.textContent = msg;
      t.hidden = false;
      clearTimeout(toastTimer);
      toastTimer = setTimeout(() => (t.hidden = true), ms);
    },
    anchorsData,
    updateEdges: () => updateEdges(),
  };
  window.njtf = ctx; // handy for debugging from the console

  // ---- compass edge labels ----------------------------------------------------
  // N/E/S/W letters pinned to the edges of the visible map, rotated with it, so
  // in heading-up mode you can see at a glance that "north is to my left".
  const edgeEls = [...document.querySelectorAll('#edges span')];
  const northLine = document.getElementById('northline');
  function updateEdges() {
    const W = window.innerWidth;
    const top = hudEl.hidden ? 8 : hudEl.getBoundingClientRect().bottom + 4;
    const sheetTop = sheetEl.hidden ? $('#tabs').getBoundingClientRect().top : sheetEl.getBoundingClientRect().top;
    const bottom = sheetTop - 4;
    const inset = 16;
    let cx = W / 2;
    let cy = (top + bottom) / 2;
    let car = false;
    if (ctx.pos && ctx.mode === 'drive') {
      const p = map.project(ctx.pos.pt);
      if (p.x > inset && p.x < W - inset && p.y > top + inset && p.y < bottom - inset) {
        cx = p.x;
        cy = p.y;
        car = true;
      }
    }
    let nx = 0, ny = 0;
    const b = map.getBearing();
    for (const el of edgeEls) {
      const a = (((+el.dataset.d - b) % 360) + 360) % 360;
      const r = (a * Math.PI) / 180;
      const dx = Math.sin(r);
      const dy = -Math.cos(r);
      const tx = dx > 0 ? (W - inset - cx) / dx : dx < 0 ? (inset - cx) / dx : Infinity;
      const ty = dy > 0 ? (bottom - inset - cy) / dy : dy < 0 ? (top + inset - cy) / dy : Infinity;
      const t = Math.max(0, Math.min(tx, ty));
      el.style.transform = `translate(${cx + dx * t}px, ${cy + dy * t}px) translate(-50%, -50%)`;
      if (el.dataset.d === '0') [nx, ny] = [cx + dx * t, cy + dy * t];
    }
    // Drive: a straight line from you to the N, so north is always one glance away
    const show = car && settings.northLine;
    northLine.hidden = !show;
    if (show) {
      const len = Math.hypot(nx - cx, ny - cy) || 1;
      const sx = cx + ((nx - cx) / len) * 18; // start just outside your marker
      const sy = cy + ((ny - cy) / len) * 18;
      const ln = northLine.firstElementChild;
      ln.setAttribute('x1', sx);
      ln.setAttribute('y1', sy);
      ln.setAttribute('x2', nx);
      ln.setAttribute('y2', ny);
    }
    $('#compass .rose').style.transform = `rotate(${-b}deg)`;
  }
  map.on('move', updateEdges);
  window.addEventListener('resize', updateEdges);

  ctx.anchors = initAnchors(ctx); // before the modes, so it can claim map taps
  ctx.gridgame = initGridGame(ctx, 'downtown');
  ctx.gridmid = initGridGame(ctx, 'midtown');
  ctx.gridup = initGridGame(ctx, 'uptown');
  ctx.gridclassic = initGridClassic(ctx);
  ctx.frames = initFrames(ctx);
  ctx.toolbar = createToolbar();   // chips a running game puts beside its name in the shared header
  ctx.looks = createLooks(ctx);
  ctx.perfTest = createPerfTest(ctx);   // before the games, so each can ask it for what it needs
  ctx.orbit = initOrbit(ctx);
  for (const m of munis) ctx.setKnow(m);

  // ---- modes ----------------------------------------------------------------
  const modes = {
    drive: initDrive(ctx),
    explore: initExplore(ctx),
    practice: initPractice(ctx),
    progress: initProgress(ctx),
    goblin: initCouncil(ctx),
    trees: initTrees(ctx),
    deep: initDeep(ctx),
  };
  ctx.modes = modes;

  function setMode(m) {
    if (ctx.mode === m) return;
    if (ctx.mode) modes[ctx.mode].leave();
    ctx.mode = m;
    document.body.dataset.mode = m;
    map.setGlobalStateProperty('quiet', m === 'practice');
    document.body.classList.toggle('on-progress', m === 'progress');
    for (const b of document.querySelectorAll('#tabs [data-mode]')) b.setAttribute('aria-selected', b.dataset.mode === m);
    if (!SIDE_MODES.includes(m)) store.set('mode', m);
    // Study modes are north-up; Drive re-applies its own orientation.
    if (m !== 'drive' && map.getBearing() !== 0) map.easeTo({ bearing: 0, duration: ctx.dur(900) });
    modes[m].enter();
    updateEdges();
  }
  ctx.setMode = setMode;
  const normalMode = () => { const m = store.get('mode', 'practice'); return modes[m] && !SIDE_MODES.includes(m) ? m : 'practice'; };
  ctx.showHome = async () => {
    const e = await askHome({ force: true });
    const want = { nj: 'nj', nyc: 'manhattan' }[e];
    if (want && ctx.region.id !== want) { switchRegion(want); return; }
    if (SIDE_MODES.includes(e)) {
      if (ctx.region.id !== 'nj') { const u = new URL(location.href); u.searchParams.set('region', 'nj'); location.replace(u.toString()); return; }
      setMode(e);
    } else if (SIDE_MODES.includes(ctx.mode)) setMode(normalMode());
  };
  for (const b of document.querySelectorAll('#tabs [data-mode]')) b.addEventListener('click', () => setMode(b.dataset.mode));

  // compass button: north-up <-> heading-up (drive) / reset to north (other modes)
  $('#compass').addEventListener('click', () => {
    if (ctx.mode === 'drive') modes.drive.toggleOrientation();
    else map.easeTo({ bearing: 0, duration: 400 });
  });
  $('#recenter').addEventListener('click', () => modes.drive.recenter());

  // ---- settings dialog ------------------------------------------------------
  const dlg = $('#settings');
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);
  function renderAnchors() {
    const list = ctx.anchors.list();
    $('#anchorList').innerHTML = list.length
      ? list.map((a, i) => `<div class="anchorrow"><span>${esc(a.name)}</span><span class="muted2">in ${esc(townOf(a.pt))}</span><button data-i="${i}" aria-label="Remove ${esc(a.name)}">×</button></div>`).join('')
      : '<p class="fine">None yet.</p>';
    for (const b of $('#anchorList').querySelectorAll('button')) b.addEventListener('click', () => {
      ctx.anchors.remove(+b.dataset.i);
      renderAnchors();
    });
  }
  const townOf = (pt) => {
    const m = ctx.locate(pt);
    return m ? m.n : 'outside NJ';
  };
  const anchorName = () => {
    const n = $('#anchorName').value.trim();
    if (!n) {
      $('#anchorName').focus();
      ctx.toast('Give the place a name first');
    }
    return n;
  };
  $('#anchorHere').addEventListener('click', () => {
    const n = anchorName();
    if (!n) return;
    if (!ctx.pos) return ctx.toast('No location yet. Start Drive mode first, or tap on the map instead.');
    ctx.anchors.add(n, ctx.pos.pt);
    $('#anchorName').value = '';
    renderAnchors();
  });
  $('#anchorPick').addEventListener('click', () => {
    const n = anchorName();
    if (!n) return;
    $('#anchorName').value = '';
    dlg.close();
    ctx.anchors.startPick(n);
  });
  const markRegion = () => {
    for (const b of document.querySelectorAll('#regionSeg button')) b.classList.toggle('on', b.dataset.region === region.id);
  };
  for (const b of document.querySelectorAll('#regionSeg button'))
    b.addEventListener('click', () => b.dataset.region !== region.id && switchRegion(b.dataset.region));
  // the tab bar's NJ | NYC toggle: one tap switches maps, from anywhere
  const regionDlg = $('#regionDlg');
  for (const b of document.querySelectorAll('#regionTog button'))
    b.addEventListener('click', () => b.dataset.region !== region.id && switchRegion(b.dataset.region));
  $('#closeRegion').addEventListener('click', () => regionDlg.close());
  regionDlg.addEventListener('click', (e) => e.target === regionDlg && regionDlg.close());
  /** The voice list is the phone's own (it can arrive a moment after the page loads), English first, with the current choice always kept. */
  function fillVoices() {
    const sel = $('#voicePick');
    if (!sel || !('speechSynthesis' in window)) return;
    let list = [];
    try { list = speechSynthesis.getVoices(); } catch { /* none */ }
    const en = list.filter((v) => /^en\b/i.test(v.lang.replace('_', '-')) || v.voiceURI === settings.voiceURI);
    sel.textContent = '';
    sel.add(new Option('Phone default', ''));
    for (const v of en.sort((a, b) => a.lang.localeCompare(b.lang) || a.name.localeCompare(b.name))) sel.add(new Option(`${v.name} (${v.lang.replace('_', '-')})`, v.voiceURI));
    sel.value = settings.voiceURI || '';
    $('#voiceNote').textContent = en.length
      ? `${en.length} English voices on this phone. iPhone: more, and better ones, can be downloaded in Settings → Accessibility → Spoken Content → Voices.`
      : 'This browser did not list any voices, so the phone default is used.';
  }
  if ('speechSynthesis' in window) speechSynthesis.addEventListener && speechSynthesis.addEventListener('voiceschanged', fillVoices);
  $('#settingsBtn').addEventListener('click', () => {
    markRegion();
    renderAnchors();
    fillVoices();
    for (const el of dlg.querySelectorAll('[data-setting]')) {
      const k = el.dataset.setting;
      if (el.type === 'checkbox') el.checked = !!settings[k];
      else el.value = settings[k];
    }
    dlg.showModal();
  });
  dlg.addEventListener('click', (e) => {
    if (e.target.id === 'perfRun') ctx.perfTest.run();
    if (e.target.id === 'voiceTest' && 'speechSynthesis' in window) {   // (plays even when spoken announcements are off, so a voice can be tried first)
      speechSynthesis.cancel();
      const u = new SpeechSynthesisUtterance('Route 17 north. Now entering Paramus.');
      ctx.applyVoice(u);
      speechSynthesis.speak(u);
    }
  });
  dlg.addEventListener('change', (e) => {
    const el = e.target;
    const k = el.dataset.setting;
    if (!k) return;
    settings[k] = el.type === 'checkbox' ? el.checked : k === 'driveQuizMin' || k === 'voiceRate' || k === 'voicePitch' ? +el.value : el.value;
    ctx.saveSettings();
    if (k === 'basemap') ctx.setBasemap(el.value);
    if (k === 'mapStyle') location.reload();
    if (k === 'look') ctx.looks.set(el.value);
    if (k === 'richTexture') location.reload();
    if (k === 'effects') ctx.looks.refresh();
    if (k === 'northUp') modes.drive.applyOrientation();
    if (k === 'driveInset') modes.drive.updateInset();
    if (k === 'rememberPlaces' && !el.checked) {
      forgetTravel();
      modes.drive.forget();
      ctx.toast('Location memory off. Saved towns and drives erased from this phone.');
    }
    if (k === 'northLine') updateEdges();
    if (k === 'driveLabels' && ctx.mode === 'drive') ctx.showLabels(settings.driveLabels);
  });
  $('#resetStats').addEventListener('click', () => {
    if (confirm('Clear practice scores?')) store.del('stats');
  });
  $('#resetVisited').addEventListener('click', () => {
    if (!confirm('Forget every place and drive this phone has remembered?')) return;
    forgetTravel();
    modes.drive.forget();
    ctx.toast('Forgotten.');
  });
  $('#closeSettings').addEventListener('click', () => dlg.close());
  $('#homeBtn').addEventListener('click', () => { dlg.close(); ctx.showHome(); });
  $('#exportNotes').addEventListener('click', () => {
    const blob = new Blob([notes.exportJSON()], { type: 'application/json' });
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = `townfinder-notes-${new Date().toISOString().slice(0, 10)}.json`;
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  });
  $('#importNotes').addEventListener('change', async (e) => {
    const f = e.target.files[0];
    if (!f) return;
    try {
      const n = notes.importJSON(await f.text());
      ctx.toast(`Imported ${n} note${n === 1 ? '' : 's'}`);
    } catch (err) {
      ctx.toast(`Couldn't import: ${err.message}`);
    }
    e.target.value = '';
  });
  $('#stopTracking').addEventListener('click', () => {
    modes.drive.stop();
    dlg.close();
  });

  if (new URLSearchParams(location.search).has('debug')) window.njtf = ctx;   // for scripted browser tests
  setMode(SIDE_MODES.includes(entry) ? entry : normalMode());
  document.body.classList.add('ready');
  if (new URLSearchParams(location.search).has('wall')) { setMode('explore'); initWall(ctx); }   // always-on tablet: a drifting tour

  if ('serviceWorker' in navigator && location.protocol === 'https:') {
    // When a new version takes over, reload once so you see it right away. In the
    // middle of a drive round, offer it instead of yanking the round away.
    if (navigator.serviceWorker.controller) {
      let reloaded = false;
      navigator.serviceWorker.addEventListener('controllerchange', () => {
        if (reloaded) return;
        if (document.body.classList.contains('gridding')) {
          if (document.getElementById('updateBtn')) return;
          const b = document.createElement('button');
          b.id = 'updateBtn';
          b.className = 'update-btn';
          b.textContent = 'New version · Reload';
          b.addEventListener('click', () => location.reload());
          document.body.appendChild(b);
          return;
        }
        reloaded = true;
        location.reload();
      });
    }
    navigator.serviceWorker
      .register('sw.js')
      .then((reg) => {
        // a home-screen app on a phone is often resumed, not reopened: look for a
        // new version whenever it comes back to the front
        document.addEventListener('visibilitychange', () => {
          if (document.visibilityState === 'visible') reg.update().catch(() => {});
        });
      })
      .catch(() => {});
  }
}

main().catch((err) => {
  console.error(err);
  document.getElementById('hud').hidden = false;
  document.getElementById('hud').innerHTML = `<div class="town">Couldn't load the map</div><div class="meta">${String(err.message || err)}</div><div class="meta" style="font:11px/1.35 ui-monospace,monospace;white-space:pre-wrap;word-break:break-all">${String((err.stack || '').split('\n').slice(0, 4).join('\n')).replace(/[<>&]/g, '')}</div>`;
});
