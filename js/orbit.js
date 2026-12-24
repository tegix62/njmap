// "Name that tower": the camera circles one skyscraper, slowly, alone in a faint ghost of the city; which is it?
//
// Ten towers a round, four names to choose from. Hints cost a point (neighborhood, then height and year, then the corner it
// stands on). The towers you miss come round more often. The shapes are the same ones Explore and the drive games stand up
// (NYC's footprints and the surveyed towers); the base map's labels are hidden so nothing gives the name away.
import { buildingFeatures, applySurveyTowers, applyParts, loadParts, loadSurveyTowers, groundFeatures, GROUND_PAINT, dropMeshed } from './city3d.js';
import { createMeshLayer, meshInfo } from './meshes.js';
import { choicesHtml, hintsHtml, whereHtml } from './ui.js';
import { PAPER, TUNE } from './looks.config.js';
import { roughen, snapGeom } from './world.js';
import { createLabels } from './retro.js';

const KEY = 'orbit';
const ROUND = 10;
const NE_CENTER = [-74.1, 40.85];           // north-east New Jersey (Newark-Paterson): where Today leans
const neWeight = (p) => 1 + 3 * Math.max(0, 1 - Math.hypot((p[0] - NE_CENTER[0]) * 84.2, (p[1] - NE_CENTER[1]) * 111) / 90);   // 4x at the centre, fading to 1x by 90 km
const SPIN = 7; // degrees a second: a full turn in under a minute
const PITCH = 52; // tilted down more than the drive games' view, so the top of the tower shows and it can be framed closer
const TALL = 150; // metres: buildings at least this tall stand up in full round the tower
const GHOST_CAP = 26; // metres: the city around the tower is kept low so nothing stands in front of it
const AREAS = ['downtown', 'midtown', 'uptown'];
const ALIAS = { '30 Rockefeller Plaza': 'Rockefeller Center', 'Time Warner Center': 'Columbus Circle' }; // (the landmark photos)

const RAMP = /entrance|exit|\bramp|\bRp\b|Bridge|Tunnel|Expwy|\bEp\b|\bEn\b|\bEt\b|Unnamed|Transverse|Dr$|Drive|Pkwy|Hwy/i;
const shortName = (n) => n.replace(/^[EW] (\d+\w\w) St$/, '$1 St');
/** Every named street block of the three street files as { name, mid, pts }: for labelling what stands round a tower. */
function streetSegments(files) {
  const seen = new Set(), out = [];
  for (const d of files) {
    const [ox, oy] = d.origin;
    const geo = d.geoms.map((flat) => {
      const pts = [];
      let x = 0, y = 0;
      for (let i = 0; i < flat.length; i += 2) {
        x += flat[i];
        y += flat[i + 1];
        pts.push([ox + x / d.scale, oy + y / d.scale]);
      }
      return pts;
    });
    for (const [, , nid, gi] of d.links) {
      const name = d.names[nid];
      if (!name || RAMP.test(name)) continue;
      const shape = gi >= 0 ? gi : ~gi;
      const pts = geo[shape];
      if (!pts || pts.length < 2) continue;
      const mid = pts[Math.floor(pts.length / 2)];
      const key = shortName(name) + '|' + mid[0].toFixed(4) + ',' + mid[1].toFixed(4);
      if (seen.has(key)) continue;
      seen.add(key);
      out.push({ name: shortName(name), mid, pts });
    }
  }
  return out;
}
/** A neighbourhood's outline as thin standing walls (one thin rectangle per edge of each outer ring), in lon/lat. */
function wallFeatures(geom, halfWidthM = 3.5) {
  const polys = geom.type === 'MultiPolygon' ? geom.coordinates : [geom.coordinates];
  const out = [];
  for (const poly of polys) {
    const ring = poly[0];
    for (let i = 0; i + 1 < ring.length; i++) {
      const a = ring[i], b = ring[i + 1];
      const dx = (b[0] - a[0]) * 84200, dy = (b[1] - a[1]) * 111000;
      const len = Math.hypot(dx, dy);
      if (len < 0.5) continue;
      const nx = ((-dy / len) * halfWidthM) / 84200, ny = ((dx / len) * halfWidthM) / 111000;
      out.push({ type: 'Feature', properties: {}, geometry: { type: 'Polygon', coordinates: [[[a[0] + nx, a[1] + ny], [b[0] + nx, b[1] + ny], [b[0] - nx, b[1] - ny], [a[0] - nx, a[1] - ny], [a[0] + nx, a[1] + ny]]] } });
    }
  }
  return out;
}

export function initOrbit(ctx) {
  const { map } = ctx;
  const cfg = ctx.region.orbit || null;                        // a region with its own landmark game (New Jersey), else Manhattan's towers
  const TITLE = cfg ? cfg.title : 'Name that tower';
  const ICON = cfg && cfg.icon ? cfg.icon : '🏙';
  const ttl = () => (run && run.opts && run.opts.title) || TITLE;     // (a game on the same engine can name itself: "Name that highway")
  const ico = () => (run && run.opts && run.opts.icon) || ICON;
  const lineKind = (k) => k === 'river' || k === 'highway';       // places drawn as a line with a direction (the water, the road): outlined, flown along, glowed
  const NOUN = { highway: 'highway', mountain: 'mountain or ridge', lake: 'lake or reservoir', river: 'river', park: 'park or forest', landmark: 'landmark' };
  let run = null; // the session
  let q = null; // the question
  let raf = 0;
  let city = null; // loaded once: { feats, cx, cy, list, pics }
  let loading = null;
  const meshes = createMeshLayer(map, cfg ? ['data/nj-landmark-meshes.json'] : undefined); // the towers the survey has as real triangle meshes
  // the look (Default / Paper / PS1) is the app's, shared by every game: ctx.looks (js/looks.js). This game asks it to recolour the county
  // fills too (it does not colour them itself) and says it draws its own crisp labels, so PS1 can hide the map's text and render coarser.
  const looks = ctx.looks;
  const applyLook = (on) => { looks.use(on ? { fills: true, crisp: true } : {}); syncLabels(); };
  const roleColor = (r) => looks.roleColor(r);
  const curBand = () => (looks.paperOn ? PAPER.band : BAND_OPACITY);
  const pxLabels = createLabels(map);          // town names as crisp text above a low-resolution map
  let gameOn = false;
  looks.on(() => {
    restyleFlash();
    if (!gameOn) return;
    syncLabels();
    restyleGeom();
    if (cfg && map.getSource('orb-dem-ps1')) { map.stop(); map.setTerrain({ source: looks.ps1On ? 'orb-dem-ps1' : 'orb-dem', exaggeration: 2.1 }); }   // (PS1: the coarse, faceted terrain)
    if (run && !run.loading) render();
  });
  /** Town names: drawn by the map normally, as DOM text over it while the retro pass is on. */
  const syncLabels = () => {
    const px = gameOn && (looks.ps1On || looks.paperOn);
    pxLabels.show(px);
    if (map.getLayer('orb-town-name')) map.setLayoutProperty('orb-town-name', 'visibility', gameOn && !px ? 'visible' : 'none');
    // every other piece of map text would be blocky at low resolution too: under PS1 only the crisp labels and the HUD name things
    if (px) for (const l of map.getStyle().layers) if (l.type === 'symbol' && l.id.startsWith('orb-')) map.setLayoutProperty(l.id, 'visibility', 'none');
    restyleGeom();
  };
  const canMesh = (() => { try { return !!document.createElement('canvas').getContext('webgl2'); } catch { return false; } })();
  let hiddenSymbols = [];
  // The township flash: during the wide orienting view of a long swing, the town the target is in is outlined and named for a moment
  // (the same outline and label layers the Manhattan game uses for the neighbourhood), then cleared as the camera drops in.
  // The shapes of the natural places (rivers as lines, lakes and parks as polygons) as map features, to outline what a question is about.
  const GEOM_COLOR = { target: '#0b9a82', wrong: '#d9622b' };
  // The comet that shows which way a river flows: transparent at the tail, bright at the head (the head is where the water is going). Colours follow the look.
  const FLASH = {
    plain: { glow: [255, 213, 74], core: [255, 255, 255] },
    paper: { glow: [232, 69, 42], core: [20, 35, 94] },
    ps1: { glow: [61, 245, 208], core: [220, 255, 255] },
  };
  const flashRGB = () => FLASH[looks.look] || FLASH.plain;
  const flashHead = () => { const c = flashRGB().core; return `rgb(${c[0]},${c[1]},${c[2]})`; };
  const flashGradient = (which) => {
    const [r, g, b] = flashRGB()[which];
    return ['interpolate', ['linear'], ['line-progress'], 0, `rgba(${r},${g},${b},0)`, 0.55, `rgba(${r},${g},${b},${which === 'glow' ? 0.35 : 0.5})`, 1, `rgba(${r},${g},${b},1)`];
  };
  const restyleFlash = () => {
    if (map.getLayer('orb-flash-glow')) map.setPaintProperty('orb-flash-glow', 'line-gradient', flashGradient('glow'));
    if (map.getLayer('orb-flash-line')) map.setPaintProperty('orb-flash-line', 'line-gradient', flashGradient('core'));
    if (map.getLayer('orb-flash-dot')) map.setPaintProperty('orb-flash-dot', 'circle-color', ['match', ['get', 'k'], 'head', flashHead(), 'start', '#ffffff', 'ridge-end', '#ffffff', '#0b9a82']);
  };
  const BAND_OPACITY = ['match', ['get', 'band'], 0, 0.15, 1, 0.26, 2, 0.4, 0.2];   // a mountain's three bands: stronger toward the top
  const ptsOf = (g) => {
    const out = [];
    const walk = (c) => { if (typeof c[0] === 'number') out.push(c); else c.forEach(walk); };
    walk(g.coordinates);
    if (g.bands) walk(g.bands);                 // (a mountain's mass, as well as its crest or summit)
    return out;
  };
  /** [west, south, east, north] of a shape; for a long river only the part within `km` of `near`. */
  function boundsOf(g, near, km) {
    let pts = ptsOf(g);
    if (near && km) {
      const close = pts.filter((p) => mDist(p, near) < km * 1000);
      if (close.length > 1) pts = close;
    }
    return pts.reduce((b, p) => [Math.min(b[0], p[0]), Math.min(b[1], p[1]), Math.max(b[2], p[0]), Math.max(b[3], p[1])], [180, 90, -180, -90]);
  }
  // Pins and their names are drawn by hand as a small overlay positioned with map.project: map layers drop a point under terrain when the elevation
  // tile there is not loaded yet, and MapLibre's own markers fade out as "behind the terrain" for the same reason.
  let pinEls = [];
  function placePins() {
    for (const p of pinEls) {
      const s = map.project(p.ll);
      p.el.style.transform = `translate(${s.x}px, ${s.y}px) translate(-50%, -9px)`;
    }
  }
  function clearPins() {
    for (const p of pinEls) p.el.remove();
    pinEls = [];
  }
  function addPin(name, role, lonlat) {
    const el = document.createElement('div');
    el.className = 'orb-pin';
    const col = roleColor(role);
    el.style.cssText = 'position:absolute;left:0;top:0;display:flex;flex-direction:column;align-items:center;pointer-events:none;z-index:3;';
    el.innerHTML = `<span style="width:16px;height:16px;border-radius:50%;background:${col};border:3px solid #fff;box-shadow:0 1px 4px rgba(0,0,0,.45)"></span><span style="margin-top:3px;font:600 13px system-ui,sans-serif;color:${col};text-shadow:0 0 3px #fff,0 0 3px #fff,0 0 3px #fff,0 0 3px #fff;white-space:nowrap">${esc(name)}</span>`;
    map.getContainer().appendChild(el);
    pinEls.push({ el, ll: lonlat });
    placePins();
  }
  // The answer outline in the current look: Paper pulls its edges by hand (map-space noise); PS1 snaps every vertex to a coarse grid, and a few
  // times a second some vertices hop to a neighbouring grid point, so the outline shimmers like polygons on the real hardware.
  let baseFeats = [], jitterT = 0, jitterN = 0;
  function restyleGeom() {
    clearInterval(jitterT);
    jitterT = 0;
    const src = map.getSource('orb-geom');
    if (!src) return;
    const still = ctx.reduceMotion || !gameOn || !baseFeats.length || looks.saver;   // (the line boil and the PS1 shimmer re-upload the outline several times a second: full effects only)
    const paperFrames = [];                                      // Paper: a few hand-drawn versions of the outline, built once, played in turn
    const frameOf = (k) => paperFrames[k] || (paperFrames[k] = { type: 'FeatureCollection', features: baseFeats.map((x) => ({ ...x, geometry: roughen(x.geometry, undefined, k) })) });
    const draw = (seed) => {
      if (looks.paperOn) return src.setData(frameOf(seed));
      const f = baseFeats.map((x) => ({ ...x, geometry: looks.ps1On ? snapGeom(x.geometry, 0.0012, seed) : x.geometry }));
      src.setData({ type: 'FeatureCollection', features: f });
    };
    draw(looks.ps1On || looks.paperOn ? 0 : -1);
    if (looks.ps1On && !still) jitterT = setInterval(() => { if (!run || !gameOn) return; draw(++jitterN % 7); }, 170);
    if (looks.paperOn && !still) jitterT = setInterval(() => { if (!run || !gameOn) return; draw(++jitterN % TUNE.paper.boil.frames); }, 1000 / TUNE.paper.boil.fps);
  }
  function setGeom(items, labelled = false) {     // items: [{ name, role }]; the pins and names are drawn only once the question is answered (they would give it away)
    const feats = [], walls = [];
    clearPins();
    for (const { name, role } of items) {
      const place = city.list.find((x) => x.n === name);
      const g = city.geoms && city.geoms[name];
      let at = place ? place.p : null;                    // (a ridge or a peak with no outline: its name at its point)
      if (g) {
        feats.push({ type: 'Feature', properties: { role, name }, geometry: g });
        (g.bands || []).forEach((ring, i) => feats.push({ type: 'Feature', properties: { role, name, band: i }, geometry: { type: 'Polygon', coordinates: [ring] } }));
        if (g.type === 'Polygon' || g.type === 'MultiPolygon') for (const w of wallFeatures(g, 3)) walls.push({ ...w, properties: { role, h: place && place.kind === 'lake' ? 70 : 160 } });
        const b = boundsOf(g, lineKind(place && place.kind) ? place.p : null, lineKind(place && place.kind) ? 22 : 0);
        at = lineKind(place && place.kind) ? place.p : [(b[0] + b[2]) / 2, (b[1] + b[3]) / 2];
      }
      if (labelled && at) addPin(name, role, at);
    }
    const fc = (f) => ({ type: 'FeatureCollection', features: f });
    baseFeats = feats;
    if (map.getSource('orb-geom-wall')) map.getSource('orb-geom-wall').setData(fc(walls));
    restyleGeom();
  }
  // The place flash: on arrival, a quick pulse that shows what the place IS. A river: a bright comet runs downstream along it (the way the
  // water goes) from one end of the stretch on screen to the other, with its two ends marked; a range: the same along its crest; a lake
  // or reservoir: its outline and tint pulse twice. About a second and a half, then it is gone.
  /** The towns a natural place is in, to be SHOWN while you look (not a hint): on the map at each one, and in a line under the question. For a long
   *  river or range, those within 28 km of the point (what is on screen), downstream first, with a count of the rest. */
  function townsFor(t) {
    const all = townsOf(t).map((full) => (ctx.munis || []).find((m) => m.full === full)).filter(Boolean);
    const close = t.kind === 'lake' || t.kind === 'park' ? all : all.filter((m) => mDist(m.pt, t.p) < 28000);
    const shown = (close.length ? close : all).slice(0, 9);
    // the places around it too (not the answer, just where it sits): up to six more towns within 14 km, nearest first
    const have = new Set(shown.map((m) => m.full));
    const near = (ctx.munis || []).filter((m) => !have.has(m.full) && mDist(m.pt, t.p) < 14000).sort((a, b) => mDist(a.pt, t.p) - mDist(b.pt, t.p)).slice(0, 6);
    return { shown, near, more: Math.max(0, townsOf(t).length - shown.length) };
  }
  function setTowns(list) {
    const src = map.getSource('orb-towns');
    if (src) src.setData({ type: 'FeatureCollection', features: list.map((m) => ({ type: 'Feature', properties: { name: m.n }, geometry: { type: 'Point', coordinates: m.pt } })) });
    pxLabels.set(list);
  }
  let placeRaf = 0;
  let compareTimer = 0;
  const FLASH_MS = 1500;
  const easeIO = (x) => x * x * (3 - 2 * x);
  /** The line to run a comet along for a river or a range: the stretch of the chain nearest the point, within 22 km of it (so a long river does not blow out the view). */
  function flowOf(t, clip = 22000) {
    const g = city.geoms && city.geoms[t.n];
    if (!g || t.n === 'Delaware and Raritan Canal') return null;
    if (g.type === 'Polygon' || g.type === 'MultiPolygon') return { kind: 'poly' };
    if (g.type === 'Point' && g.bands) return { kind: 'mass' };                // a peak: the mass round the summit pulses, no comet
    const chains = g.type === 'MultiLineString' ? g.coordinates : g.type === 'LineString' ? [g.coordinates] : null;
    if (!chains) return null;
    let best = null;
    chains.forEach((c, ci) => c.forEach((p, i) => { const d = mDist(p, t.p); if (!best || d < best.d) best = { d, ci, i }; }));
    const c = chains[best.ci];
    let a = best.i, b = best.i;
    while (a > 0 && mDist(c[a - 1], t.p) < clip) a--;
    while (b < c.length - 1 && mDist(c[b + 1], t.p) < clip) b++;
    const coords = c.slice(a, b + 1);
    if (coords.length < 2) return null;
    const cum = [0];
    for (let i = 1; i < coords.length; i++) cum.push(cum[i - 1] + mDist(coords[i - 1], coords[i]));
    return { kind: 'line', coords, cum, total: cum[cum.length - 1], ridge: !!g.ridge, mass: !!g.bands };
  }
  const pointAt = (f, d) => {
    let i = 1;
    while (i < f.cum.length - 1 && f.cum[i] < d) i++;
    const k = (d - f.cum[i - 1]) / Math.max(1e-6, f.cum[i] - f.cum[i - 1]);
    return [f.coords[i - 1][0] + (f.coords[i][0] - f.coords[i - 1][0]) * k, f.coords[i - 1][1] + (f.coords[i][1] - f.coords[i - 1][1]) * k];
  };
  /** One frame of the flash, u from 0 to 1 (a little past 1 keeps the ends marked while it fades). */
  function drawFlash(t, f, u) {
    const src = map.getSource('orb-flash');
    if (!src || !f) return;
    const feats = [];
    if (f.kind === 'line') {
      const s = easeIO(Math.min(1, u / 0.82)) * f.total;
      const tail = Math.max(0, s - f.total * 0.28);
      const sub = [pointAt(f, tail)];
      for (let i = 0; i < f.coords.length; i++) if (f.cum[i] > tail && f.cum[i] < s) sub.push(f.coords[i]);
      sub.push(pointAt(f, s));
      if (u < 1.5 && sub.length > 1) feats.push({ type: 'Feature', properties: { k: 'comet', a: u > 1 ? Math.max(0, 1.5 - u) * 2 : 1 }, geometry: { type: 'LineString', coordinates: sub } });
      const first = f.coords[0], last = f.coords[f.coords.length - 1];
      if (u < 1.5 && sub.length > 1) feats.push({ type: 'Feature', properties: { k: 'head' }, geometry: { type: 'Point', coordinates: sub[sub.length - 1] } });
      feats.push({ type: 'Feature', properties: { k: f.ridge ? 'ridge-end' : 'start' }, geometry: { type: 'Point', coordinates: first } });
      if (f.ridge || s > f.total * 0.85) feats.push({ type: 'Feature', properties: { k: f.ridge ? 'ridge-end' : 'end' }, geometry: { type: 'Point', coordinates: last } });
    }
    if (f.mass || f.kind === 'mass') {                         // a mountain: its three bands pulse twice, stronger
      const pulse = u >= 1 ? 0 : (1 - Math.cos(4 * Math.PI * u)) / 2;
      if (map.getLayer('orb-geom-band')) map.setPaintProperty('orb-geom-band', 'fill-opacity', ['*', 1 + 1.3 * pulse, curBand()]);
    }
    if (f.kind === 'poly') {                                   // pulse the tint and the edge twice
      const pulse = u >= 1 ? 0 : (1 - Math.cos(4 * Math.PI * u)) / 2;
      for (const id of ['orb-geom-fill', 'orb-geom-fill2']) if (map.getLayer(id)) map.setPaintProperty(id, 'fill-opacity', 0.3 + 0.38 * pulse);
      if (map.getLayer('orb-geom-line')) map.setPaintProperty('orb-geom-line', 'line-width', ['interpolate', ['linear'], ['zoom'], 8, 3 + 4 * pulse, 12, 6 + 6 * pulse]);
    }
    src.setData({ type: 'FeatureCollection', features: feats });
  }
  function clearFlashVisual() {
    const src = map.getSource('orb-flash');
    if (src) src.setData({ type: 'FeatureCollection', features: [] });
    for (const id of ['orb-geom-fill', 'orb-geom-fill2']) if (map.getLayer(id)) map.setPaintProperty(id, 'fill-opacity', 0.3);
    if (map.getLayer('orb-geom-band')) map.setPaintProperty('orb-geom-band', 'fill-opacity', curBand());
    if (map.getLayer('orb-geom-line')) map.setPaintProperty('orb-geom-line', 'line-width', ['interpolate', ['linear'], ['zoom'], 8, 3, 12, 6]);
  }
  function endFlash() {
    cancelAnimationFrame(placeRaf);
    const src = map.getSource('orb-flash');
    if (src) src.setData({ type: 'FeatureCollection', features: [] });
    for (const id of ['orb-geom-fill', 'orb-geom-fill2']) if (map.getLayer(id)) map.setPaintProperty(id, 'fill-opacity', 0.3);
    if (map.getLayer('orb-geom-band')) map.setPaintProperty('orb-geom-band', 'fill-opacity', curBand());
    if (map.getLayer('orb-geom-line')) map.setPaintProperty('orb-geom-line', 'line-width', ['interpolate', ['linear'], ['zoom'], 8, 3, 12, 6]);
  }
  // The fly-down: for a river too long to fill the screen. The camera follows the water downstream at a fixed zoom (about 5-8 s, eased at both ends),
  // with the glow comet riding the same curve and the two ends marked; then it rests (a touch stops it, and the "Flow" chip plays it again).
  let flyRaf = 0;
  const stopFly = () => { cancelAnimationFrame(flyRaf); flyRaf = 0; };
  /** progress (0-1, by time) -> progress along the line (0-1): slower within ~2 km of each point where another highway crosses it. */
  function flyWarp(t, f) {
    if (t.kind !== 'highway' || !t.meets || !t.meets.length) return (x) => x;
    const dwell = [];
    for (const n of t.meets) {
      const g = city.geoms && city.geoms[n];
      if (!g) continue;
      const chains = g.type === 'MultiLineString' ? g.coordinates : [g.coordinates];
      let best = null;
      f.coords.forEach((p, i) => { for (const c of chains) for (let k = 0; k < c.length; k += 2) { const d = mDist(p, c[k]); if (d < 200 && (!best || d < best.d)) best = { d, s: f.cum[i] }; } });
      if (best) dwell.push(best.s);
    }
    if (!dwell.length) return (x) => x;
    const N = 240, T = [0];                                            // cumulative time over N equal steps of distance
    for (let i = 1; i <= N; i++) {
      const d = ((i - 0.5) / N) * f.total;
      const near = Math.min(...dwell.map((s) => Math.abs(s - d)));
      T.push(T[i - 1] + 1 / (1 - 0.45 * Math.exp(-(near * near) / (2 * 1800 * 1800))));   // (a step takes up to 1.8x as long beside a crossing)
    }
    const tot = T[N];
    return (x) => {                                                     // invert: the distance fraction reached by time fraction x
      const target = x * tot;
      let i = 1;
      while (i < N && T[i] < target) i++;
      const k = (target - T[i - 1]) / Math.max(1e-9, T[i] - T[i - 1]);
      return Math.min(1, (i - 1 + k) / N);
    };
  }
  /** The camera's route: the line resampled every 300 m and blurred (a Gaussian, sigma 3.2 km), so it follows the river or road in broad sweeps instead of
   *  every kink and corner; the glow comet still follows the true line. Returns a function: distance along the line (m) -> [lng, lat]. */
  function smoothRoute(f, sigma = 3200) {
    const step = 300, n = Math.max(2, Math.floor(f.total / step) + 1);
    const raw = [];
    for (let i = 0; i < n; i++) raw.push(pointAt(f, Math.min(f.total, i * step)));
    const R = Math.ceil((3 * sigma) / step), w = [];
    for (let k = -R; k <= R; k++) w.push(Math.exp(-((k * step) ** 2) / (2 * sigma * sigma)));
    const sm = raw.map((_, i) => {
      let x = 0, y = 0, ws = 0;
      for (let k = -R; k <= R; k++) {
        const j = i + k;
        if (j < 0 || j >= n) continue;
        x += raw[j][0] * w[k + R]; y += raw[j][1] * w[k + R]; ws += w[k + R];
      }
      return [x / ws, y / ws];
    });
    sm[0] = raw[0]; sm[n - 1] = raw[n - 1];                                  // (start and finish on the true ends)
    return (d) => {
      const u = Math.max(0, Math.min(n - 1, d / step)), i = Math.min(n - 2, Math.floor(u)), k = u - i;
      return [sm[i][0] + (sm[i + 1][0] - sm[i][0]) * k, sm[i][1] + (sm[i + 1][1] - sm[i][1]) * k];
    };
  }
  function flyDown(t) {
    stopFly();
    endFlash();
    const f = t.flyF;
    if (!f) return;
    // Pace: about 8.5 km a second, 5.5 to 11 s in all, and slower where the road meets another one (so you can see what crosses it): the camera
    // lingers for a moment round each crossing instead of flying past at one speed.
    const dur = ctx.dur ? ctx.dur(Math.max(5500, Math.min(11000, f.total / 8.5))) : 7500;
    const warp = flyWarp(t, f);
    const route = smoothRoute(f);
    map.jumpTo({ center: f.coords[0] });
    const t0 = performance.now();
    const off = () => { map.off('mousedown', skip); map.off('touchstart', skip); };
    const skip = () => { stopFly(); off(); clearFlashVisual(); drawFlash(t, f, 1.3); };
    map.once('mousedown', skip);
    map.once('touchstart', skip);
    const step = (now) => {
      if (!run || !q || q.t !== t || q.done) { off(); return endFlash(); }
      const prog = Math.min(1, (now - t0) / dur);
      const s = warp(0.5 * prog + 0.5 * easeIO(prog)) * f.total;   // (half eased: a gentle start and finish without the fast middle of a full ease)
      map.jumpTo({ center: route(s) });
      drawFlash(t, f, prog * 0.82);
      if (prog < 1) flyRaf = requestAnimationFrame(step);
      else { off(); flyRaf = 0; setTimeout(() => { if (run && q && q.t === t) endFlash(); }, 900); }
    };
    flyRaf = requestAnimationFrame(step);
  }
  function flashPlace(t) {
    endFlash();
    if (!cfg || t.k !== 'nat' || !['river', 'highway', 'lake'].includes(t.kind) && !(t.kind === 'mountain' && city.geoms && city.geoms[t.n] && (city.geoms[t.n].ridge || city.geoms[t.n].bands))) return;
    const f = flowOf(t);
    if (!f) return;
    const dur = FLASH_MS * (ctx.reduceMotion ? 0.5 : 1);
    const pause = ctx.reduceMotion ? 2200 : 1100;            // a breath between one pass and the next
    const period = dur * 1.5 + pause;
    const t0 = performance.now();
    let resting = false;
    const step = (now) => {
      if (!run || !q || q.t !== t || q.done) return endFlash();   // (it goes on for as long as the question is open)
      const e = (now - t0) % period;
      if (e <= dur * 1.5) { drawFlash(t, f, e / dur); resting = false; }
      else if (!resting) { clearFlashVisual(); resting = true; }
      placeRaf = requestAnimationFrame(step);
    };
    placeRaf = requestAnimationFrame(step);
  }
  let flashed = false;
  function flashTown(t, on) {
    const src = map.getSource('orb-hood');
    if (!src) return;
    const m = on && ctx.locate ? ctx.locate(t.p) : null;
    src.setData({ type: 'FeatureCollection', features: m ? [{ type: 'Feature', properties: {}, geometry: m.geom }, { type: 'Feature', properties: { name: m.mapLabel || m.full || m.n }, geometry: { type: 'Point', coordinates: m.pt } }] : [] });
    flashed = !!m;
  }
  let arcRaf = 0;                                                  // the climbing swing between far-apart targets (region games)
  let spinOn = ctx.store.get('orbit.spin', true); // the camera circles by itself (off: it holds still and you turn it)
  let drag = null; // a finger or mouse turning the view
  let occl = []; // the tall towers round the one being asked about, for lowering the ones in front
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);
  const rand = (a) => a[Math.floor(Math.random() * a.length)];
  const shuffle = (a) => a.map((v) => [Math.random(), v]).sort((x, y) => x[0] - y[0]).map((p) => p[1]);
  const stats = () => ctx.store.get(KEY, {});
  const ft = (m) => Math.round((m * 3.28084) / 10) * 10;
  const mDist = (a, b) => Math.hypot((a[0] - b[0]) * 84200, (a[1] - b[1]) * 111000);

  async function load() {
    if (city) return city;
    if (loading) return loading;
    loading = (async () => {
      if (cfg) {                                             // the region's own landmarks: one file of buildings, parts and street names
        const [list, pics, d, geoms] = await Promise.all([
          fetch(cfg.list).then((r) => r.json()),
          fetch(cfg.credits).then((r) => r.json()).catch(() => ({})),
          fetch(cfg.city).then((r) => r.json()),
          fetch(cfg.geoms || 'data/nj-geoms.json').then((r) => r.json()).catch(() => ({})),   // (the outlines of the rivers, lakes and parks)
        ]);
        const drawn = new Set(list.map((x) => x.n));
        const meshList = meshInfo(canMesh ? await meshes.data() : null).filter((m) => drawn.has(m.n));   // (a landmark modelled as a mesh: its own block goes)
        const feats = applyParts(dropMeshed(buildingFeatures(d, { o: d.o, s: d.s, g: d.g }), meshList));
        const cx = feats.map((f) => {
          const r = f.geometry.coordinates[0];
          let x = 0, y = 0;
          for (const p of r) { x += p[0]; y += p[1]; }
          return [x / r.length, y / r.length];
        });
        const segs = d.segs.map(([nid, ...flat]) => {
          const pts = [];
          let x = 0, y = 0;
          for (let i = 0; i < flat.length; i += 2) { x += flat[i]; y += flat[i + 1]; pts.push([d.o[0] + x / d.s, d.o[1] + y / d.s]); }
          return { name: d.names[nid], mid: pts[Math.floor(pts.length / 2)], pts };
        }).filter((s) => s.pts.length > 1);
        const lms = (ctx.region.landmarks || []).map((l) => ({ n: l.name, p: l.pt }));
        city = { feats, cx, list, pics, lms, segs, grounds: [], geoms };
        return city;
      }
      const [list, pics, lms, towers, ...rest] = await Promise.all([
        fetch('data/skyscrapers.json').then((r) => r.json()),
        fetch('data/landmark-credits.json').then((r) => r.json()).catch(() => ({})),
        fetch('data/landmarks.json').then((r) => r.json()).catch(() => []),
        loadSurveyTowers(),
        ...AREAS.map((a) => fetch(`data/buildings-${a}.json`).then((r) => r.json())),
        ...AREAS.map((a) => fetch(`data/ground-${a}.json`).then((r) => r.json()).catch(() => null)),
        ...AREAS.map((a) => fetch(`data/${a}-streets.json`).then((r) => r.json()).catch(() => null)),
        ...AREAS.map((a) => loadParts(a)),
      ]);
      const files = rest.slice(0, 3), grounds = rest.slice(3, 6), streetFiles = rest.slice(6, 9), partFiles = rest.slice(9, 12);
      const md = canMesh ? await meshes.data() : null;
      const quiz = new Set(list.map((x) => x.n));
      const meshList = meshInfo(md).filter((m) => quiz.has(m.n)); // (the other landmark and tower meshes are for Explore: here they stay blocks)
      const feats = applyParts(applySurveyTowers(files.flatMap((d, i) => buildingFeatures(d, partFiles[i])), towers, meshList));
      const cx = feats.map((f) => {
        const r = f.geometry.coordinates[0];
        let x = 0, y = 0;
        for (const p of r) { x += p[0]; y += p[1]; }
        return [x / r.length, y / r.length];
      });
      city = { feats, cx, list, pics, lms, segs: streetSegments(streetFiles.filter(Boolean)), grounds: grounds.filter(Boolean).flatMap(groundFeatures) };
      return city;
    })();
    return loading;
  }

  function layers() {
    if (map.getSource('orb-city')) return;
    const first = map.getStyle().layers.find((l) => l.type === 'symbol');
    const before = first && first.id;
    map.addSource('orb-ground', { type: 'geojson', data: { type: 'FeatureCollection', features: city.grounds } });
    for (const k of ['walk', 'road', 'park'])
      map.addLayer({ id: 'orb-' + k, type: 'fill', source: 'orb-ground', filter: ['==', ['get', 'k'], k], layout: { visibility: 'none' }, paint: GROUND_PAINT[k] }, before);
    map.addSource('orb-city', { type: 'geojson', generateId: true, data: { type: 'FeatureCollection', features: city.feats } });
    if (cfg && !map.getSource('orb-dem')) {                      // real relief: AWS terrain tiles (public elevation data), shaded
      map.addSource('orb-dem', { type: 'raster-dem', tiles: ['https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png'], encoding: 'terrarium', tileSize: 256, maxzoom: 11, attribution: 'Terrain: AWS Terrain Tiles (USGS 3DEP, SRTM and others)' });
      // a second, coarse copy for PS1: declared as 1024-px tiles it loads tiles two zoom levels lower, so MapLibre's fixed-size terrain mesh covers
      // four times the ground per triangle: big flat facets, and the facets re-form ("reset") as the zoom crosses a level, as PS1 level-of-detail did
      map.addSource('orb-dem-ps1', { type: 'raster-dem', tiles: ['https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png'], encoding: 'terrarium', tileSize: 1024, maxzoom: 11 });
      map.addSource('orb-dem-hs', { type: 'raster-dem', tiles: ['https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png'], encoding: 'terrarium', tileSize: 256, maxzoom: 11 });   // (its own source: MapLibre wants the shading and the terrain apart)
      map.addLayer({ id: 'orb-relief', type: 'hillshade', source: 'orb-dem-hs', layout: { visibility: 'none' }, paint: { 'hillshade-exaggeration': 0.55, 'hillshade-shadow-color': '#4d5a52', 'hillshade-highlight-color': '#ffffff', 'hillshade-accent-color': '#6e7d70' } }, first && first.id);
    }
    if (cfg) {                                                    // the outline of the river, lake or park in question (and of the one you picked, after a miss)
      const col = ['match', ['get', 'role'], 'wrong', GEOM_COLOR.wrong, GEOM_COLOR.target];
      const none = { type: 'FeatureCollection', features: [] };
      map.addSource('orb-geom', { type: 'geojson', data: none });
      map.addSource('orb-geom-wall', { type: 'geojson', data: none });
      map.addLayer({ id: 'orb-geom-band', type: 'fill', source: 'orb-geom', filter: ['has', 'band'], layout: { visibility: 'none' }, paint: { 'fill-color': col, 'fill-opacity': BAND_OPACITY } }, before);
      map.addLayer({ id: 'orb-geom-fill', type: 'fill', source: 'orb-geom', filter: ['all', ['==', ['geometry-type'], 'Polygon'], ['!', ['has', 'band']]], layout: { visibility: 'none' }, paint: { 'fill-color': col, 'fill-opacity': 0.3 } }, before);
      map.addLayer({ id: 'orb-geom-fill2', type: 'fill', source: 'orb-geom', filter: ['all', ['==', ['geometry-type'], 'MultiPolygon'], ['!', ['has', 'band']]], layout: { visibility: 'none' }, paint: { 'fill-color': col, 'fill-opacity': 0.3 } }, before);
      map.addLayer({ id: 'orb-geom-casing', type: 'line', source: 'orb-geom', filter: ['!', ['has', 'band']], layout: { visibility: 'none', 'line-cap': 'round', 'line-join': 'round' }, paint: { 'line-color': '#ffffff', 'line-width': ['interpolate', ['linear'], ['zoom'], 8, 6, 12, 11], 'line-opacity': 0.9 } }, before);
      map.addLayer({ id: 'orb-geom-line', type: 'line', source: 'orb-geom', filter: ['!', ['has', 'band']], layout: { visibility: 'none', 'line-cap': 'round', 'line-join': 'round' }, paint: { 'line-color': col, 'line-width': ['interpolate', ['linear'], ['zoom'], 8, 3, 12, 6] } }, before);
      map.addLayer({ id: 'orb-geom-wall', type: 'fill-extrusion', source: 'orb-geom-wall', layout: { visibility: 'none' }, paint: { 'fill-extrusion-color': col, 'fill-extrusion-height': ['get', 'h'], 'fill-extrusion-base': 0, 'fill-extrusion-opacity': 0.4, 'fill-extrusion-vertical-gradient': true } }, before);
      map.addSource('orb-towns', { type: 'geojson', data: none });
      map.addLayer({ id: 'orb-town-name', type: 'symbol', source: 'orb-towns', layout: { visibility: 'none', 'text-field': ['get', 'name'], 'text-font': ['Noto Sans Medium'], 'text-size': 12.5, 'text-letter-spacing': 0.06, 'text-transform': 'uppercase', 'text-pitch-alignment': 'viewport', 'text-rotation-alignment': 'viewport', 'text-allow-overlap': false, 'text-padding': 3 }, paint: { 'text-color': '#2f3d37', 'text-halo-color': '#ffffff', 'text-halo-width': 2 } });
      map.addSource('orb-flash', { type: 'geojson', data: none, lineMetrics: true });   // (lineMetrics: the comet is a gradient along its length, faint tail to bright head, so you can tell which way the water goes)
      map.addLayer({ id: 'orb-flash-glow', type: 'line', source: 'orb-flash', filter: ['==', ['get', 'k'], 'comet'], layout: { visibility: 'none', 'line-cap': 'round', 'line-join': 'round' }, paint: { 'line-gradient': flashGradient('glow'), 'line-width': ['interpolate', ['linear'], ['zoom'], 8, 12, 12, 22], 'line-blur': 6, 'line-opacity': ['*', 0.6, ['get', 'a']] } }, before);
      map.addLayer({ id: 'orb-flash-line', type: 'line', source: 'orb-flash', filter: ['==', ['get', 'k'], 'comet'], layout: { visibility: 'none', 'line-cap': 'round', 'line-join': 'round' }, paint: { 'line-gradient': flashGradient('core'), 'line-width': ['interpolate', ['linear'], ['zoom'], 8, 5, 12, 9], 'line-opacity': ['get', 'a'] } }, before);
      map.addLayer({ id: 'orb-flash-dot', type: 'circle', source: 'orb-flash', filter: ['!=', ['get', 'k'], 'comet'], layout: { visibility: 'none' }, paint: { 'circle-radius': ['match', ['get', 'k'], 'ridge-end', 5, 'head', 6.5, 8], 'circle-pitch-alignment': 'map', 'circle-color': ['match', ['get', 'k'], 'head', flashHead(), 'start', '#ffffff', 'ridge-end', '#ffffff', '#0b9a82'], 'circle-stroke-color': ['match', ['get', 'k'], 'start', '#0b9a82', 'ridge-end', '#0b9a82', '#ffffff'], 'circle-stroke-width': 3 } }, before);
    }
    map.on('render', () => { if (pinEls.length) placePins(); });
    map.addSource('orb-target', { type: 'geojson', data: { type: 'FeatureCollection', features: [] } });
    const col = ['case', ['has', 'c'], ['get', 'c'], ['interpolate', ['linear'], ['get', 'h'], 6, '#e9e3d6', 60, '#d6cdbb', 200, '#bdb29d', 300, '#a99d88']];
    map.addLayer(
      {
        id: 'orb-ghost', type: 'fill-extrusion', source: 'orb-city', layout: { visibility: 'none' },
        paint: { 'fill-extrusion-color': '#9fb0c0', 'fill-extrusion-height': ['min', ['get', 'h'], GHOST_CAP], 'fill-extrusion-base': ['min', ['coalesce', ['get', 'b'], 0], GHOST_CAP], 'fill-extrusion-opacity': 0.3, 'fill-extrusion-vertical-gradient': false },
      },
      before
    );
    // the other tall towers (the surveyed and modelled ones, and any plain building over 150 m) stand up too, muted
    map.addLayer(
      {
        id: 'orb-others', type: 'fill-extrusion', source: 'orb-city', layout: { visibility: 'none' },
        filter: ['any', ['has', 'c'], ['>=', ['get', 'h'], TALL]],
        // a tower that stands between the camera and the tower being asked about sinks to the low ghost while it is in the way
        paint: {
          'fill-extrusion-color': '#a9b6c2',
          'fill-extrusion-height': ['case', ['boolean', ['feature-state', 'low'], false], ['min', ['get', 'h'], GHOST_CAP], ['get', 'h']],
          'fill-extrusion-base': ['case', ['boolean', ['feature-state', 'low'], false], ['min', ['coalesce', ['get', 'b'], 0], GHOST_CAP], ['coalesce', ['get', 'b'], 0]],
          'fill-extrusion-height-transition': { duration: 350, delay: 0 },
          'fill-extrusion-base-transition': { duration: 350, delay: 0 },
          'fill-extrusion-opacity': 0.55,
          'fill-extrusion-vertical-gradient': true,
        },
      },
      before
    );
    // the neighbourhood the tower stands in: a faint tint on the ground, a dashed edge and a low glass wall round it
    map.addSource('orb-hood', { type: 'geojson', data: { type: 'FeatureCollection', features: [] } });
    map.addSource('orb-wall', { type: 'geojson', data: { type: 'FeatureCollection', features: [] } });
    map.addLayer({ id: 'orb-hood-fill', type: 'fill', source: 'orb-hood', layout: { visibility: 'none' }, filter: ['==', ['geometry-type'], 'Polygon'], paint: { 'fill-color': '#0b7a68', 'fill-opacity': 0.1 } }, before);
    map.addLayer({ id: 'orb-hood-line', type: 'line', source: 'orb-hood', layout: { visibility: 'none' }, paint: { 'line-color': '#0b7a68', 'line-width': 2.2, 'line-opacity': 0.85, 'line-dasharray': [3, 2] } }, before);
    map.addLayer({ id: 'orb-hood-wall', type: 'fill-extrusion', source: 'orb-wall', layout: { visibility: 'none' }, paint: { 'fill-extrusion-color': '#0b9a82', 'fill-extrusion-height': 55, 'fill-extrusion-base': 0, 'fill-extrusion-opacity': 0.28, 'fill-extrusion-vertical-gradient': true } }, before);
    // subtle labels: the streets round it, the other landmarks (not the towers), and the neighbourhood's name
    map.addSource('orb-lab', { type: 'geojson', data: { type: 'FeatureCollection', features: [] } });
    map.addSource('orb-lm', { type: 'geojson', data: { type: 'FeatureCollection', features: [] } });
    map.addLayer({
      id: 'orb-lab', type: 'symbol', source: 'orb-lab', layout: { visibility: 'none', 'text-field': ['get', 'name'], 'text-font': ['Noto Sans Medium'], 'text-size': 11, 'text-pitch-alignment': 'viewport', 'text-rotation-alignment': 'viewport', 'text-max-width': 8, 'text-optional': true },
      paint: { 'text-color': '#5d5648', 'text-opacity': 0.8, 'text-halo-color': 'rgba(255,255,255,0.9)', 'text-halo-width': 1.4 },
    });
    map.addLayer({
      id: 'orb-lm', type: 'symbol', source: 'orb-lm', layout: { visibility: 'none', 'text-field': ['get', 'name'], 'text-font': ['Noto Sans Italic'], 'text-size': 11, 'text-pitch-alignment': 'viewport', 'text-rotation-alignment': 'viewport', 'text-max-width': 7, 'text-optional': true, 'text-anchor': 'top', 'text-offset': [0, 0.5] },
      paint: { 'text-color': '#7a4f1d', 'text-opacity': 0.85, 'text-halo-color': 'rgba(255,255,255,0.9)', 'text-halo-width': 1.4 },
    });
    map.addLayer({
      id: 'orb-hood-name', type: 'symbol', source: 'orb-hood', filter: ['==', ['geometry-type'], 'Point'], layout: { visibility: 'none', 'text-field': ['get', 'name'], 'text-font': ['Noto Sans Medium'], 'text-size': 13, 'text-letter-spacing': 0.18, 'text-transform': 'uppercase', 'text-pitch-alignment': 'viewport', 'text-rotation-alignment': 'viewport' },
      paint: { 'text-color': '#0b6b5b', 'text-opacity': 0.75, 'text-halo-color': 'rgba(255,255,255,0.85)', 'text-halo-width': 1.6 },
    });
    map.addLayer(
      {
        id: 'orb-target', type: 'fill-extrusion', source: 'orb-target', layout: { visibility: 'none' },
        paint: { 'fill-extrusion-color': col, 'fill-extrusion-height': ['get', 'h'], 'fill-extrusion-base': ['coalesce', ['get', 'b'], 0], 'fill-extrusion-opacity': 1, 'fill-extrusion-vertical-gradient': true },
      },
      before
    );
  }
  const show = (on) => {
    meshes.show(on);
    gameOn = on;
    if (cfg) applyLook(on);
    if (cfg && map.getLayer('orb-relief')) map.setLayoutProperty('orb-relief', 'visibility', on ? 'visible' : 'none');
    if (cfg && map.getSource('orb-dem')) {
      map.stop();                                                // (terrain switched on or off in the middle of an ease makes MapLibre throw)
      map.setTerrain(on ? { source: looks.ps1On ? 'orb-dem-ps1' : 'orb-dem', exaggeration: 2.1 } : null);
    }
    for (const id of ['orb-geom-band', 'orb-geom-fill', 'orb-geom-fill2', 'orb-geom-casing', 'orb-geom-line', 'orb-geom-wall', 'orb-town-name', 'orb-flash-glow', 'orb-flash-line', 'orb-flash-dot']) if (map.getLayer(id)) map.setLayoutProperty(id, 'visibility', on ? 'visible' : 'none');
    for (const id of ['orb-walk', 'orb-road', 'orb-park', 'orb-ghost', 'orb-others', 'orb-hood-fill', 'orb-hood-line', 'orb-hood-wall', 'orb-lab', 'orb-lm', 'orb-hood-name', 'orb-target']) if (map.getLayer(id)) map.setLayoutProperty(id, 'visibility', on ? 'visible' : 'none');
    syncLabels();
    if (on) {
      // no names on the map while this runs
      hiddenSymbols = map.getStyle().layers.filter((l) => !l.id.startsWith('orb-') && !l.id.startsWith('road-ref') && (l.type === 'symbol' || l.type === 'circle') && map.getLayoutProperty(l.id, 'visibility') !== 'none').map((l) => l.id);
      for (const id of hiddenSymbols) map.setLayoutProperty(id, 'visibility', 'none');
    } else {
      for (const id of hiddenSymbols) if (map.getLayer(id)) map.setLayoutProperty(id, 'visibility', 'visible');
      hiddenSymbols = [];
    }
  };

  /** The tower to ask about next: the ones missed before come round more often, never the same twice running. */
  function pick() {
    const st = stats();
    const w = city.list.map((t) => {
      if (run.seen.includes(t.n)) return 0;
      if (run.opts.only ? !run.opts.only.includes(t.kind) : t.kind === 'highway') return 0;     // (highways have their own game)
      if (run.opts.names && !run.opts.names.includes(t.n)) return 0;                             // (a fixed list, for the checks)
      const s = st[t.n] || { r: 0, w: 0 };
      const n = s.r + s.w;
      return (n === 0 ? 3 : 1 + 4 * (s.w / n)) * (t.kind === 'landmark' ? 0.3 : 1) * (run.opts.neBias ? neWeight(t.p) : 1);   // (a building landmark comes up now and then)
    });
    let x = Math.random() * w.reduce((a, b) => a + b, 0);
    for (let i = 0; i < w.length; i++) if ((x -= w[i]) <= 0) return city.list[i];
    return city.list.find((t) => !run.seen.includes(t.n)) || rand(city.list);
  }
  function choicesFor(t) {
    const same = (o) => (cfg ? o.kind === t.kind : (o.k || 't') === (t.k || 't'));   // (mountains against mountains, lakes against lakes; landmarks against landmarks, towers against towers)
    const others = city.list.filter((o) => o.n !== t.n && same(o));
    let near = shuffle(others.filter((o) => (t.h ? Math.abs(o.h - t.h) / t.h < 0.3 : mDist(o.p, t.p) < 60000)));   // (the near ones: of a similar height, or within 60 km)
    if (t.kind === 'highway') {                                       // the tricky ones: a road it meets, and one of its own kind (interstate vs interstate, route vs route)
      const fam = (n) => (n.startsWith('I-') ? 'I' : n.startsWith('Route') ? 'R' : n);
      const meets = shuffle(others.filter((o) => (t.meets || []).includes(o.n)));
      const kin = shuffle(others.filter((o) => fam(o.n) === fam(t.n) && !meets.includes(o)));
      near = [meets[0], kin[0], ...near].filter(Boolean);
    }
    const far = shuffle(others);
    const out = [];
    for (const o of [...near.slice(0, 2), ...far]) if (out.length < 3 && !out.includes(o)) out.push(o);
    return shuffle([t, ...out]);
  }

  // One finger (or the mouse) turns the view round the tower: sideways turns it, up and down tilts it. The map's own panning is
  // off while this runs, so the tower stays where it is; two fingers still zoom.
  function dragStart(e) {
    if (!run || (e.pointerType === 'mouse' && e.button !== 0)) return;
    if (e.target.closest && e.target.closest('.maplibregl-ctrl')) return;
    drag = { x: e.clientX, y: e.clientY, id: e.pointerId };
  }
  function dragMove(e) {
    if (!drag || e.pointerId !== drag.id) return;
    const dx = e.clientX - drag.x, dy = e.clientY - drag.y;
    drag.x = e.clientX;
    drag.y = e.clientY;
    map.setBearing(map.getBearing() - dx * 0.45);
    map.setPitch(Math.max(20, Math.min(70, map.getPitch() - dy * 0.25)));
  }
  function dragEnd(e) {
    if (drag && (!e || e.pointerId === drag.id)) drag = null;
  }
  const canvasBox = () => map.getCanvasContainer();
  function dragOn() {
    map.dragPan.disable();
    const el = canvasBox();
    el.addEventListener('pointerdown', dragStart);
    window.addEventListener('pointermove', dragMove);
    window.addEventListener('pointerup', dragEnd);
    window.addEventListener('pointercancel', dragEnd);
  }
  function dragOff() {
    map.dragPan.enable();
    const el = canvasBox();
    el.removeEventListener('pointerdown', dragStart);
    window.removeEventListener('pointermove', dragMove);
    window.removeEventListener('pointerup', dragEnd);
    window.removeEventListener('pointercancel', dragEnd);
    drag = null;
  }

  /** Lower the tall towers that stand between the camera and the tower (the camera looks along `bearing` degrees), raise the rest. */
  function updateOcclusion(bearing) {
    const r = (bearing * Math.PI) / 180;
    const fx = Math.sin(r), fy = Math.cos(r);
    const half = Math.max(70, ((q && q.t && meshes.towers.find((x) => x.n === q.t.n && x.model)) || { w: 0 }).w * 0.45);   // (a wide landmark is hidden by more of them)
    for (const o of occl) {
      const along = o.dx * -fx + o.dy * -fy; // how far it is towards the camera from the tower
      const side = Math.abs(o.dx * fy - o.dy * fx); // how far off the line of sight
      const inFront = along > 12 && side < half;
      if (inFront !== o.low) {
        o.low = inFront;
        map.setFeatureState({ source: 'orb-city', id: o.id }, { low: inFront });
      }
    }
    // the modelled towers in the way fade almost out (they are see-through already, but one right in front still hid everything)
    if (meshes.ok && q && q.t && q.t.p) for (const m of meshes.towers) {
      if (m.n === q.t.n) continue;
      const dx = (m.lon - q.t.p[0]) * 84200, dy = (m.lat - q.t.p[1]) * 111000, along = dx * -fx + dy * -fy;
      m.alpha = along > 12 && along < 900 && Math.abs(dx * fy - dy * fx) < half + 30 ? 0.1 : 0.5;
    }
  }

  /** The street names, other landmarks and neighbourhood round a tower, for finding where it stands. */
  function around(t) {
    const p = t.p;
    // streets: one label for each street within ~420 m, at its block nearest the tower
    const best = new Map();
    for (const sg of city.segs) {
      if (mDist(sg.mid, p) > 520) continue;
      let d = 1e9;
      for (const q of sg.pts) d = Math.min(d, mDist(q, p));
      if (d > 420) continue;
      const cur = best.get(sg.name);
      if (!cur || d < cur.d) best.set(sg.name, { d, sg, d0: mDist(sg.mid, p) });
    }
    // only a few: the two numbered streets and the two avenues (or other named streets) nearest the tower
    const all = [...best.values()].sort((a, b) => a.d - b.d);
    const isNum = (b) => /^\d+\w\w St$/.test(b.sg.name);
    const labels = [...all.filter(isNum).slice(0, 2), ...all.filter((b) => !isNum(b)).slice(0, 2)].map((b) => ({ type: 'Feature', properties: { name: b.sg.name }, geometry: { type: 'Point', coordinates: b.sg.mid } }));
    map.getSource('orb-lab').setData({ type: 'FeatureCollection', features: labels });
    // landmarks that are not themselves towers of the quiz (those would give the answers away)
    const taken = new Set((q && q.choices ? q.choices : city.list).map((x) => x.n));
    for (const [tower, lm] of Object.entries(ALIAS)) if (taken.has(tower)) taken.add(lm);
    const lm = city.lms.filter((l) => !taken.has(l.n) && mDist(l.p, p) < 700 && mDist(l.p, p) > 25).sort((a, b) => mDist(a.p, p) - mDist(b.p, p)).slice(0, 6).map((l) => ({ type: 'Feature', properties: { name: l.n }, geometry: { type: 'Point', coordinates: l.p } }));
    map.getSource('orb-lm').setData({ type: 'FeatureCollection', features: lm });
    // the neighbourhood
    const m = ctx.locate ? ctx.locate(p) : null;
    q.hood = m ? (cfg ? m.full || m.n : m.n) : q.t.town ? q.t.town.split('|')[0] : null; // (a ferry terminal on its pier is outside every town's shoreline)
    if (m && !cfg) {
      map.getSource('orb-hood').setData({ type: 'FeatureCollection', features: [{ type: 'Feature', properties: {}, geometry: m.geom }, { type: 'Feature', properties: { name: m.mapLabel || m.n }, geometry: { type: 'Point', coordinates: m.pt } }] });
      map.getSource('orb-wall').setData({ type: 'FeatureCollection', features: wallFeatures(m.geom) });
      map.setPaintProperty('orb-hood-wall', 'fill-extrusion-height', t.k === 'lm' ? 3 : 55);   // (a landmark is low: a tall fence would hide its front)
    } else {
      map.getSource('orb-hood').setData({ type: 'FeatureCollection', features: [] });
      map.getSource('orb-wall').setData({ type: 'FeatureCollection', features: [] });
    }
  }

  /** Make this tower the solid one: everything standing within 60 m that is part of it, the rest left as the ghost. */
  function focus(t) {
    if (t.k === 'nat') {                                  // nothing to stand up: clear what the last landmark left
      for (const o of occl) map.setFeatureState({ source: 'orb-city', id: o.id }, { low: false });
      occl = [];
      const none = { type: 'FeatureCollection', features: [] };
      for (const s of ['orb-target', 'orb-lab', 'orb-lm', 'orb-hood', 'orb-wall']) if (map.getSource(s)) map.getSource(s).setData(none);
      q.hood = null;
      setGeom([{ name: t.n, role: 'target' }]);
      q.towns = townsFor(t);
      setTowns(q.towns.shown.concat(q.towns.near || []));
      return;
    }
    const p = t.p;
    const ids = [], mine = [];
    // the building itself: the nearest one of about the right height (not its neighbours, even tall ones)
    let main = -1, bd = 110;
    const meshed = meshes.ok && meshes.has(t.n); // drawn as a real mesh: no slab is the target
    if (!meshed) city.feats.forEach((f, i) => {
      const d = mDist(city.cx[i], p);
      if (cfg ? f.properties.lm === 1 && d < bd : d < bd && f.properties.h >= 0.5 * t.h) { bd = d; main = i; }   // (a region game flags the landmark's own building)
    });
    if (main >= 0) {
      const mc = city.cx[main];
      const modelled = city.feats[main].properties.c !== undefined;
      city.feats.forEach((f, i) => {
        const d = mDist(city.cx[i], mc);
        // a surveyed or modelled tower is many pieces: take every piece standing in its place; a plain one is just itself
        // (a region landmark drawn as shaped parts: every part flagged as a landmark round it is the landmark)
        if (i === main || (modelled && f.properties.c !== undefined && d < 38) || (cfg && f.properties.lm === 1 && d < Math.max(140, (t.w || 0) * 0.8))) {
          ids.push(i);
          mine.push(f);
        }
      });
    }
    map.getSource('orb-target').setData({ type: 'FeatureCollection', features: mine });
    // the surveyed meshes: this one solid, the others see-through and greyed
    if (meshes.ok) {
      meshes.all({ alpha: 0.5, mute: 0.55 });
      meshes.state(t.n, { alpha: 1, mute: 0 });
    }
    const not = ['!', ['in', ['id'], ['literal', ids.length ? ids : [-1]]]];
    // tall neighbours right beside the tower would stand in front of it: those within 90 m are kept low like the rest
    const nearIds = [];
    city.feats.forEach((f, i) => {
      if (!ids.includes(i) && (f.properties.c !== undefined || f.properties.h >= TALL) && mDist(city.cx[i], p) < 90) nearIds.push(i);
    });
    const near = ['in', ['id'], ['literal', nearIds.length ? nearIds : [-1]]];
    // the tall towers within 520 m that could stand in front of it, as metres east and north of it
    for (const o of occl) map.setFeatureState({ source: 'orb-city', id: o.id }, { low: false });
    occl = [];
    const skip = new Set([...ids, ...nearIds]);
    city.feats.forEach((f, i) => {
      if (skip.has(i) || !(f.properties.c !== undefined || f.properties.h >= TALL)) return;
      const dx = (city.cx[i][0] - p[0]) * 84200, dy = (city.cx[i][1] - p[1]) * 111000;
      if (Math.hypot(dx, dy) < 520) occl.push({ id: i, dx, dy, low: false });
    });
    // the low ghost: everything that is neither the tower nor one of the tall ones kept standing round it
    map.setFilter('orb-ghost', ['all', not, ['any', ['all', ['!', ['has', 'c']], ['<', ['get', 'h'], TALL]], near]]);
    map.setFilter('orb-others', ['all', ['any', ['has', 'c'], ['>=', ['get', 'h'], TALL]], not, ['!', near]]);
    around(t);
  }

  function camera(t, spin0, first) {
    cancelAnimationFrame(raf);
    // The tower is centred in the free area (the space between the top card and the answers): about 78% of that height, its
    // middle at the middle. A tower this many metres high shows about 1.15 x sin(pitch) x height / (metres per pixel) pixels
    // tall; its foot goes half of that below the middle, and the camera padding is worked out to put the foot there.
    // The free area is measured off the real top card and answer panel (not guessed): the panel must already be drawn.
    const boxH = map.getContainer().clientHeight || window.innerHeight;
    const hudEl = document.getElementById('hud');
    const sheetEl = document.getElementById('sheet');
    const mapTop = map.getContainer().getBoundingClientRect().top;
    const padTop = hudEl && !hudEl.hidden ? hudEl.getBoundingClientRect().bottom - mapTop + 30 : ctx.padding().top;
    const padBottom = sheetEl && !sheetEl.hidden ? boxH - (sheetEl.getBoundingClientRect().top - mapTop) + 8 : ctx.padding().bottom;
    const pad = { top: padTop, bottom: padBottom };
    const winH = boxH;
    const free = Math.max(120, winH - pad.top - pad.bottom);
    const mpp0 = 78271.5 * Math.cos((t.p[1] * Math.PI) / 180);
    const mesh = (meshes.ok && t.k !== 'nat' && meshes.towers.find((x) => x.n === t.n && x.model)) || null; // one modelled by hand: framed by what is really drawn
    const pitch = (mesh && mesh.look && mesh.look[4]) || PITCH, sinP = Math.sin((pitch * Math.PI) / 180);
    const hh = mesh ? Math.max(mesh.h, 40) : t.k === 'lm' ? Math.max(t.h, cfg ? 40 : 85) : t.h; // a landmark is low: frame it as if it stood a little taller
    let zoom = Math.max(14.4, Math.min(cfg || mesh ? 17.4 : 16.9, Math.log2((mpp0 * 0.86 * free) / (1.15 * sinP * hh))));
    // a wide one (a stadium, a mall) must fit across the screen too: its width, with a margin for the turn
    const wide = t.w || (mesh ? (mesh.look && mesh.look[3]) || Math.min(mesh.w * (mesh.h > 100 ? 0.55 : 1), 340) : 0);
    if (wide) zoom = Math.min(zoom, Math.max(14.2, Math.log2((0.8 * (map.getContainer().clientWidth || 400) * mpp0) / (wide * 1.45))));
    const pxTall = (1.15 * sinP * hh * Math.pow(2, zoom)) / mpp0;
    const baseY = pad.top + free / 2 + pxTall / 2;
    let top = Math.max(pad.top, 2 * baseY - (winH - pad.bottom));
    let bearing = spin0;
    let last = performance.now();
    let lastOcc = 0;
    let center = t.p;
    if (mesh && mesh.look) { center = [mesh.lon + mesh.look[0] / 84200, mesh.lat + mesh.look[1] / 111000]; bearing = mesh.look[2] - 20; }   // its best side: the slow turn passes it just after arriving
    if (t.k === 'nat') {                                  // a mountain, lake, river or park: high and steep over the terrain, centred in the free area
      zoom = t.z; top = pad.top;
      // Mostly north at the top, with some give so a river or ridge still fits: looking along a river from either end shows the same thing, so take
      // whichever end puts north nearer the top, and never turn more than 40° from north.
      const wrap = (x) => ((((x + 180) % 360) + 360) % 360) - 180;
      bearing = 0;
      if (t.bearing != null) { const a = wrap(t.bearing), c = wrap(t.bearing + 180); bearing = Math.max(-40, Math.min(40, Math.abs(a) <= Math.abs(c) ? a : c)); }
      const g = city.geoms && city.geoms[t.n];
      if (g) {                                            // fit its outline (a long river: the 22 km of it round the point)
        const b = boundsOf(g, lineKind(t.kind) ? t.p : null, lineKind(t.kind) ? 22 : 0);
        const ext = Math.max((b[2] - b[0]) * 84200, (b[3] - b[1]) * 111000, 1500);
        zoom = Math.max(9.4, Math.min(12, Math.log2((0.5 * (map.getContainer().clientWidth || 400) * mpp0) / ext)));   // (not closer than 12, and the outline fills about half the width: room for the places round it)
        if (!lineKind(t.kind)) center = [(b[0] + b[2]) / 2, (b[1] + b[3]) / 2];
        // A river too long to fill the screen at a readable zoom: fly down it instead (zoom 11, the camera follows the water, north stays near the top)
        const zFit = Math.log2((0.5 * (map.getContainer().clientWidth || 400) * mpp0) / ext);
        t.flyF = null;
        if (lineKind(t.kind) && zFit < 10.6 && !ctx.reduceMotion) {
          const ff = flowOf(t, 45000);
          if (ff && ff.total > 8000) { t.flyF = ff; center = ff.coords[0]; zoom = 11; }
        }
      }
    }
    const cam = { center, zoom, pitch: t.k === 'nat' ? t.pitch : pitch, bearing, padding: { top, bottom: pad.bottom, left: 0, right: 0 } };
    let spinT0 = performance.now(), lastSpin = spinT0, touched = false, swayT = 0;
    const RAMP_MS = 1800;                                     // the orbit or sway eases in after the camera arrives, instead of starting at full speed
    const ramp = (now) => { const x = Math.max(0, Math.min(1, (now - (arriveAt || now)) / RAMP_MS)); return x * x * (3 - 2 * x); };
    let arriveAt = 0;
    const tick = (now) => {
      if (!run || q.t !== t) return;
      const dt = Math.min(0.1, (now - last) / 1000);
      last = now;
      if (!document.hidden) {
        bearing = map.getBearing();
        // The spin re-renders the whole map every frame. In battery saver it runs at ~30 fps and stops by itself after 10 s on a question, or at your first touch.
        const saver = looks.saver;
        if (drag) touched = true;
        const spinning = spinOn && !drag && !(cfg && q.done && q.t.k === 'nat') && !(saver && (touched || now - spinT0 > 10000));   // (saver: 10 s, or until you first touch the map)
        if (spinning && (!saver || now - lastSpin >= 33)) {
          const sdt = saver ? Math.min(0.1, (now - lastSpin) / 1000) : dt;
          lastSpin = now;
          if (cfg && t.k === 'nat') {                           // a place on the map: sway a little round its north-ish bearing, never a full turn
            swayT += sdt * (ctx.reduceMotion ? 0.3 : 1);
            bearing = cam.bearing + 16 * ramp(now) * Math.sin((swayT * 2 * Math.PI) / 14);
          } else bearing = (bearing + SPIN * ramp(now) * sdt * (ctx.reduceMotion ? 0.3 : 1)) % 360;
          map.setBearing(bearing);
        }
        if (now - lastOcc > 90) {
          lastOcc = now;
          updateOcclusion(bearing);
        }
      }
      raf = requestAnimationFrame(tick);
    };
    // Swing over from wherever the camera is (the last tower, or the map you came from) to the next one, as the rest of the app
    // does between questions; the orbit starts when the camera arrives.
    clearTimeout(compareTimer);
    q.flying = true;
    const go = () => {
      if (!run || q.t !== t || !q.flying) return;
      q.flying = false;
      last = performance.now();
      arriveAt = last; swayT = 0;
      updateOcclusion(bearing);
      render();
      raf = requestAnimationFrame(tick);
      if (t.flyF) flyDown(t); else flashPlace(t);
    };
    // (easeTo, not flyTo: flyTo's long zoom-out makes MapLibre throw from its tile bookkeeping now and then; the towers are
    // only a few km apart, so a plain ease reads as a swing anyway)
    const from = map.getCenter();
    const km = mDist([from.lng, from.lat], cam.center) / 1000;
    if (cfg && km > 2) {
      // Far apart (New Jersey's places are a state away from each other). One continuous flight, never a dead stop: the camera lifts and
      // levels toward north-up as it starts across, arcs up over the middle high enough to see both ends, comes down into a wide orienting
      // view where it slows right down (the town flashes there, so you can see where you are) and then glides on into the orbit, turning to
      // the orbit's bearing on the way in. Pan, height, turn and tilt each follow their own smooth curve over the same clock, overlapping, so
      // one is always moving as another eases off (the old version eased each phase to rest: rise, stop, cruise, stop, drop, stop, settle).
      cancelAnimationFrame(arcRaf);
      const z0 = map.getZoom(), b0 = map.getBearing(), p0 = map.getPitch(), pd0 = map.getPadding();
      const W = map.getContainer().clientWidth || 400;
      const zFit = Math.log2((0.6 * W * 78271.5 * Math.cos((cam.center[1] * Math.PI) / 180)) / (km * 1000));
      const zTop = Math.max(7.2, Math.min(zFit, z0 - 1, cam.zoom - 1));             // high enough to see both ends
      const zOri = Math.min(cam.zoom - 1.8, 12.4);                                   // the orienting view: regional, terrain readable
      const f = (ctx.reduceMotion ? 0.5 : 1) * Math.max(0.55, Math.min(1, km / 30)); // short hops are quicker
      const total = (1500 + Math.min(1300, km * 14)) * f;                            // about 2.8 s across the state
      const clamp = (x) => Math.max(0, Math.min(1, x));
      const smooth = (x) => { x = clamp(x); return x * x * x * (x * (x * 6 - 15) + 10); };   // smootherstep: no jolt at either end
      const lerp = (x, y, e) => x + (y - x) * e;
      const dB0 = ((((0 - b0) % 360) + 540) % 360) - 180;                          // to north-up
      const dB1 = ((((cam.bearing - 0) % 360) + 540) % 360) - 180;                 // north-up to the orbit's start
      const pTop = Math.min(p0, 30), pOri = 45;
      // the height curve: from where it is, up over the top, down to the orienting view (where the camera slows: the beat to see where
      // you are, while the turn and tilt carry on), then in to the orbit zoom; each piece meets the next at the same (zero) speed
      const zAt = (s) => (s < 0.42 ? lerp(z0, zTop, smooth(s / 0.42)) : s < 0.66 ? lerp(zTop, zOri, smooth((s - 0.42) / 0.24)) : lerp(zOri, cam.zoom, smooth((s - 0.66) / 0.34)));
      const t0 = performance.now();
      const step = (now) => {
        if (!run || q.t !== t) return;
        const sLin = clamp((now - t0) / total);
        // across: starts a moment after the lift begins and is over before the descent ends
        const c = smooth((sLin - 0.04) / 0.68);
        const center = [lerp(from.lng, cam.center[0], c), lerp(from.lat, cam.center[1], c)];
        const zoom = zAt(sLin);
        const bearing = b0 + dB0 * smooth(sLin / 0.45) + dB1 * smooth((sLin - 0.55) / 0.45);
        const pitch = sLin < 0.42 ? lerp(p0, pTop, smooth(sLin / 0.42)) : sLin < 0.6 ? lerp(pTop, pOri, smooth((sLin - 0.42) / 0.18)) : lerp(pOri, cam.pitch, smooth((sLin - 0.6) / 0.4));
        const pad = smooth((sLin - 0.6) / 0.4);
        if (!flashed && sLin > 0.58 && sLin < 0.76) flashTown(t, true);                 // the town flashes while the view is wide and slow
        if (flashed && sLin > 0.86) flashTown(t, false);
        map.jumpTo({
          center, zoom, pitch, bearing,
          padding: { top: lerp(pd0.top, cam.padding.top, pad), bottom: lerp(pd0.bottom, cam.padding.bottom, pad), left: 0, right: 0 },
        });
        if (sLin < 1) arcRaf = requestAnimationFrame(step);
        else { if (flashed) flashTown(t, false); go(); }
      };
      arcRaf = requestAnimationFrame(step);
      return;
    }
    map.easeTo({ ...cam, duration: ctx.dur ? ctx.dur(first ? 800 : 900) : 900, easing: (x) => x * x * (3 - 2 * x), essential: true });
    // (after easeTo starts: starting it ends any motion already under way, and that motion's own "moveend" must not count)
    if (map.isMoving()) map.once('moveend', go);
    else go();
  }

  async function start(opts) {
    stop();
    run = { opts, n: 0, pts: 0, right: 0, seen: [], misses: [], streak: 0, done: false, loading: true };
    document.body.classList.add('framing');
    ctx.clearHighlights();
    ctx.reveal([]);
    ctx.line(null);
    ctx.hud(`<div class="qkind">${ico()} ${ttl()}</div><div class="q">Loading the ${cfg ? 'map' : 'skyline'}…</div>`);
    try {
      await load();
    } catch {
      if (run) ctx.hud(`<div class="qkind">${ico()} ${ttl()}</div><div class="q">Couldn’t load the buildings.</div>`);
      return;
    }
    if (!run) return;
    run.loading = false;
    layers();
    if (canMesh) {
      await meshes.load(map.getStyle().layers.find((l) => l.type === 'symbol')?.id);
      const quiz = new Set(city.list.map((x) => x.n));
      for (const t of meshes.towers) t.hidden = !quiz.has(t.n);
    }
    if (!run) return;
    map.setMaxPitch(70);
    show(true);
    dragOn();
    next();
  }
  function stop() {
    cancelAnimationFrame(raf);
    cancelAnimationFrame(arcRaf);
    clearTimeout(compareTimer);
    ctx.toolbar.clear();
    looks.hideRoads(false);
    clearPins();
    clearInterval(jitterT);
    endFlash();
    if (flashed) flashTown(null, false);
    if (!run) return;
    run = null;
    q = null;
    document.body.classList.remove('framing');
    const pb = document.getElementById('orbPhoto');
    if (pb) pb.hidden = true;
    for (const o of occl) if (o.low) map.setFeatureState({ source: 'orb-city', id: o.id }, { low: false });
    occl = [];
    dragOff();
    show(false);
    map.easeTo({ pitch: 0, center: map.getCenter(), duration: ctx.dur ? ctx.dur(400) : 400 });
  }
  // The highway game must not show the answer: no route numbers or road names anywhere on the map until the question is answered.
  const hwyGame = () => !!(run && run.opts.only && run.opts.only.includes('highway'));
  function roadLabels(visible) {
    looks.hideRoads(!visible);
    for (const l of map.getStyle().layers) if (l.type === 'symbol' && (l.id.startsWith('road-ref') || l.id === 'road-name')) map.setLayoutProperty(l.id, 'visibility', visible ? 'visible' : 'none');
    if (map.getLayer('hwy-color')) map.setLayoutProperty('hwy-color', 'visibility', visible ? 'visible' : 'none');   // (the named highways are drawn in their own colours, which would give them away too)
  }
  const rounds = () => (run && run.opts.rounds) || ROUND;
  function next() {
    if (!run) return;
    roadLabels(!hwyGame());
    if (run.n >= rounds()) {
      if (run.opts.onDone) { const f = run.opts.onDone; stop(); return f(); }      // (a short act inside Today: hand back to it)
      run.done = true;
      q = null;
      cancelAnimationFrame(raf);
      return render();
    }
    const t = (run.n === 0 && run.opts.first && city.list.find((x) => x.n === run.opts.first)) || pick();
    run.seen.push(t.n);
    q = { t, choices: choicesFor(t), hints: 0, picked: null, done: false, flying: true };
    const first = !run.flown;
    run.flown = true;
    // the last tower stays in place until the camera is about halfway there, then the new one stands up where it's going
    if (first) focus(t);
    else {
      const wait = ctx.dur ? ctx.dur(900) * 0.45 : 400;
      setTimeout(() => {
        if (!run || !q || q.t !== t) return;
        focus(t);
        render();
      }, wait);
    }
    render();
    camera(t, Math.random() * 360, first);
  }
  /** "A, B, C and 4 more": the first `max` of a list. */
  const listOf = (a, max) => (a.length <= max ? (a.length > 1 ? `${a.slice(0, -1).join(', ')} and ${a[a.length - 1]}` : a[0] || '') : `${a.slice(0, max).join(', ')} and ${a.length - max} more`);
  const countiesOf = (t) => (t.counties && t.counties.length ? t.counties : [t.c]).filter(Boolean);
  const townsOf = (t) => (t.towns && t.towns.length ? t.towns : [t.at]).filter(Boolean);
  const HINTS = [
    (t) => (t.st ? `It is outside New Jersey, in <b>${esc(t.st)}</b>.` : t.k === 'nat' ? (countiesOf(t).length > 1 ? `It spans <b>${esc(listOf(countiesOf(t), 8))}</b> counties.` : `It's in <b>${esc(countiesOf(t)[0])} County</b>.`) : t.k === 'lm' ? (t.y ? `Opened in <b>${t.y}</b>.` : `It is a <b>${esc((t.what || 'landmark').toLowerCase())}</b>${t.c ? ` in ${esc(t.c)} County` : ''}.`) : `<b>${t.h} m</b> (${ft(t.h)} ft), finished in <b>${t.y}</b>.`),
    (t) => (t.k === 'nat' ? `${esc(t.line)}.` : cfg ? `It's in <b>${esc(t.at)}</b>.` : `You'd find it at <b>${esc(t.at)}</b>.`),
    (t) => (t.st ? `${t.elev ? `It stands <b>${t.elev.toLocaleString()} ft</b> high, ` : 'It is '}about <b>${esc(t.from)}</b>.` : t.k === 'nat' ? (t.elev ? `It stands <b>${t.elev.toLocaleString()} ft</b> high.` : townsOf(t).length > 1 && (lineKind(t.kind) || t.kind === 'mountain') ? `From <b>${esc(townsOf(t)[0])}</b> to <b>${esc(townsOf(t)[townsOf(t).length - 1])}</b>.` : `Mostly in <b>${esc(t.at)}</b>.`) : `${esc(t.line)}.`),
  ];
  function hint() {
    if (!q || q.done || q.hints >= HINTS.length) return;
    q.hints++;
    render();
  }
  function answer(name) {
    if (!q || q.done) return;
    const t = q.t;
    q.done = true;
    endFlash();
    if (hwyGame()) roadLabels(true);               // (now the shields may show)
    q.picked = name;
    q.ok = name === t.n;
    if (!q.ok && cfg && t.k === 'nat') {
      const o2 = city.list.find((x) => x.n === name);
      if (o2) {
        const dx = (o2.p[0] - t.p[0]) * 84200, dy = (o2.p[1] - t.p[1]) * 111000;
        const dir = ['north', 'northeast', 'east', 'southeast', 'south', 'southwest', 'west', 'northwest'][Math.round((((Math.atan2(dx, dy) * 180) / Math.PI + 360) % 360) / 45) % 8];
        const mi = Math.hypot(dx, dy) / 1609;
        q.rel = `${o2.n} is about ${mi < 10 ? mi.toFixed(1) : Math.round(mi)} miles ${dir} of ${t.n}.`;
      }
    }
    const pts = q.ok ? Math.max(1, 3 - q.hints) : 0;
    run.n++;
    run.pts += pts;
    q.pts = pts;
    if (q.ok) {
      run.right++;
      run.streak++;
    } else {
      run.streak = 0;
      run.misses.push(t.n);
    }
    const st = stats();
    const s = st[t.n] || { r: 0, w: 0 };
    q.ok ? s.r++ : s.w++;
    st[t.n] = s;
    ctx.store.set(KEY, st);
    render();
    if (cfg && t.k === 'nat') setTimeout(() => compare(name), 60);
  }

  /** After an answer: outline the right place (and, after a miss, the one you picked, in orange) and pull back to see both, so the difference is clear. */
  function compare(name) {
    if (!run || !q || !q.done) return;
    const t = q.t;
    const picked = !q.ok ? city.list.find((o) => o.n === name) : null;
    setTowns([]);
    setGeom([{ name: t.n, role: 'target' }, ...(picked ? [{ name: picked.n, role: 'wrong' }] : [])], true);
    const all = [];
    for (const p of [t, picked].filter(Boolean)) {
      const g = city.geoms && city.geoms[p.n];
      if (g) { const b = boundsOf(g); all.push([b[0], b[1]], [b[2], b[3]]); } else all.push(p.p);
    }
    const bb = all.reduce((b, p) => [Math.min(b[0], p[0]), Math.min(b[1], p[1]), Math.max(b[2], p[0]), Math.max(b[3], p[1])], [180, 90, -180, -90]);
    const boxH = map.getContainer().clientHeight || window.innerHeight;
    const hudEl = document.getElementById('hud'), sheetEl = document.getElementById('sheet');
    const mapTop = map.getContainer().getBoundingClientRect().top;
    const top = (hudEl && !hudEl.hidden ? hudEl.getBoundingClientRect().bottom - mapTop : 0) + 64;                      // (room for the pin and its name)
    const bottom = (sheetEl && !sheetEl.hidden ? boxH - (sheetEl.getBoundingClientRect().top - mapTop) : 0) + 64;
    map.stop();
    // (not fitBounds: it refuses, and does nothing at all, when the two places will not fit with the padding, as with a river in the north and
    // one in the south; this works out the zoom for the area between the top card and the answers, and centres on the middle of that area)
    const W = map.getContainer().clientWidth || 400;
    const availW = Math.max(120, W - 72), availH = Math.max(120, boxH - top - bottom);
    const dx = Math.max(1, (bb[2] - bb[0]) * 84200), dy = Math.max(1, (bb[3] - bb[1]) * 111000);
    const mpp0 = 78271.5 * Math.cos((((bb[1] + bb[3]) / 2) * Math.PI) / 180);
    const z = Math.max(6.2, Math.min(12.4, Math.log2(Math.min((availW * mpp0) / dx, (availH * mpp0) / dy)) - 0.15));
    map.easeTo({ center: [(bb[0] + bb[2]) / 2, (bb[1] + bb[3]) / 2], zoom: z, pitch: z < 8.8 ? 0 : 32, bearing: 0, padding: { top, bottom, left: 36, right: 36 }, duration: ctx.dur ? ctx.dur(1100) : 1100, essential: true });
    // Far apart (a lake in the north and one in the south): at that height a lake is a speck, so after a look at where the two are, settle onto
    // the right place and show its shape.
    clearTimeout(compareTimer);
    if (picked && mDist(picked.p, t.p) > 45000) {
      compareTimer = setTimeout(() => {
        if (!run || !q || !q.done || q.t !== t) return;
        const g = city.geoms && city.geoms[t.n];
        const b = g ? boundsOf(g, lineKind(t.kind) ? t.p : null, lineKind(t.kind) ? 22 : 0) : [t.p[0], t.p[1], t.p[0], t.p[1]];
        const ext = Math.max((b[2] - b[0]) * 84200, (b[3] - b[1]) * 111000, 1800);
        const z2 = Math.max(9.4, Math.min(12.2, Math.log2((0.55 * W * mpp0) / ext)));
        map.easeTo({ center: lineKind(t.kind) ? t.p : [(b[0] + b[2]) / 2, (b[1] + b[3]) / 2], zoom: z2, pitch: 40, bearing: 0, padding: { top, bottom, left: 36, right: 36 }, duration: ctx.dur ? ctx.dur(1300) : 1300, essential: true });
      }, ctx.dur ? ctx.dur(2300) : 2300);
    }
  }

  /** "Flows from near A to near B": the towns at the two ends of a river's line (the line is oriented downstream). Null if there is no usable line. */
  function flowEnds(t) {
    if (!lineKind(t.kind) || !ctx.locate) return null;
    const f = flowOf(t, 1e9);
    if (!f || f.total < 3000) return null;
    const a = ctx.locate(f.coords[0]), z = ctx.locate(f.coords[f.coords.length - 1]);
    if (!a || !z || a === z) return null;
    return { from: a.n, to: z.n, verb: t.kind === 'river' ? 'Flows' : 'Runs' };
  }
  function reveal() {
    const t = q.t;
    const fe = flowEnds(t);
    const pic = city.pics[t.n] || city.pics[ALIAS[t.n]];
    return `<div class="fb ${q.ok ? 'ok' : 'no'} orb-reveal">
      ${pic ? `<img class="orb-thumb" src="${esc(pic.img)}" alt="Photo of ${esc(t.n)}: tap to enlarge" data-n="${esc(t.n)}" tabindex="0" />` : ''}
      <div><b>${q.ok ? '✓' : '✗'} ${esc(t.n)}</b> <span class="muted">${q.ok ? `+${q.pts}` : ''}</span>${cfg && t.k === 'nat' && !q.ok && q.picked ? `<div class="orb-legend"><span style="display:inline-block;width:.8em;height:.8em;border-radius:2px;background:${roleColor('target')};margin-right:.35em"></span>${esc(t.n)}<br><span style="display:inline-block;width:.8em;height:.8em;border-radius:2px;background:${roleColor('wrong')};margin-right:.35em"></span>${esc(q.picked)} <span class="muted">(your pick)</span>${q.rel ? `<br><span class="muted">${esc(q.rel)}</span>` : ''}</div>` : ''}<br>
      ${fe ? `<div class="orb-flow">${fe.verb} from near <b>${esc(fe.from)}</b> to near <b>${esc(fe.to)}</b>.</div>` : ''}${t.meets && t.meets.length ? `<div class="orb-flow">Meets <b>${esc(t.meets.slice(0, 8).join(' · '))}</b>.</div>` : ''}${esc(t.line)}.<details class="rev-more"><summary>Where exactly</summary><span class="muted">${t.k === 'nat' ? `${t.elev ? `${t.elev.toLocaleString()} ft · ` : ''}${townsOf(t).length > 1 ? `${lineKind(t.kind) ? 'Through ' : t.kind === 'mountain' ? 'Across ' : 'In '}${esc(listOf(townsOf(t), 14))} (${townsOf(t).length} towns, ${countiesOf(t).length > 1 ? `${esc(listOf(countiesOf(t), 8))} counties` : `${esc(countiesOf(t)[0])} County`})` : `${esc(t.at)}, ${esc(t.c)} County`}` : `${t.k === 'lm' ? '' : `${t.h} m (${ft(t.h)} ft) · `}${t.y} · ${esc(t.at)}`}</span></details></div>
    </div>`;
  }
  /** The photo large, over everything, with its credit; a tap anywhere (or Escape) closes it. */
  function openPhoto(t) {
    const pic = city.pics[t.n] || city.pics[ALIAS[t.n]];
    if (!pic) return;
    let box = document.getElementById('orbPhoto');
    if (!box) {
      box = document.createElement('div');
      box.id = 'orbPhoto';
      box.setAttribute('role', 'dialog');
      box.setAttribute('aria-modal', 'true');
      document.body.appendChild(box);
      box.addEventListener('click', (e) => { if (e.target.tagName !== 'A') box.hidden = true; });
      window.addEventListener('keydown', (e) => { if (e.key === 'Escape') box.hidden = true; });
    }
    const credit = [pic.author && `Photo: ${esc(pic.author)}`, pic.license && esc(pic.license)].filter(Boolean).join(', ');
    box.innerHTML = `<figure><img src="${esc(pic.img)}" alt="${esc(t.n)}"><figcaption><b>${esc(t.n)}</b><br>${credit}${pic.page ? ` · <a href="${esc(pic.page)}" target="_blank" rel="noopener">source</a>` : ''}<br><span class="muted">Tap to close</span></figcaption></figure>`;
    box.hidden = false;
    // the saved picture is small: swap in a larger one from Wikimedia Commons when it arrives (and the phone is online)
    if (pic.file && navigator.onLine !== false) {
      const big = new Image();
      big.onload = () => { const cur = box.querySelector('img'); if (cur && !box.hidden && box.dataset.n === t.n) cur.src = big.src; };
      box.dataset.n = t.n;
      big.src = `https://commons.wikimedia.org/wiki/Special:FilePath/${encodeURIComponent(pic.file)}?width=900`;
    }
  }
  function render() {
    if (!run || run.loading) return;
    if (run.done) {
      const best = run.pts + '/' + rounds() * 3;
      ctx.hud(`<div class="qkind">${ico()} ${ttl()}</div><div class="q">Round done: <b>${best}</b></div>`);
      ctx.sheet(`${run.opts.header()}<div id="qbody">
        <div class="score">${run.right}/${rounds()} named · ${run.pts} points</div>
        ${run.misses.length ? `<div class="fb no">To look at again: ${run.misses.map(esc).join(', ')}</div>` : '<div class="fb ok">Every one named.</div>'}
        <button class="primary" id="orbAgain">Another ten</button></div>`);
      run.opts.bindHeader();
      document.getElementById('orbAgain')?.addEventListener('click', () => start(run.opts));
      return;
    }
    const hints = hintsHtml(HINTS.slice(0, q.hints).map((h) => h(q.t)));
    const where = q.t.st ? (q.done ? whereHtml(`${q.t.st} · ${q.t.from}`) : "") : q.t.k === 'nat' ? (q.towns && q.towns.shown.length ? whereHtml(q.towns.shown.slice(0, 4).map((m) => m.n).join(' · ') + (q.towns.shown.length + q.towns.more > 4 ? ` · +${q.towns.shown.length + q.towns.more - 4} more` : '')) : '') : whereHtml(q.hood || '');
    ctx.hud(`<div class="qkind">${ico()} ${ttl()} · ${run.n + (q.done ? 0 : 1)}/${rounds()} · ${run.pts} pts${run.streak >= 3 ? ` · 🔥${run.streak}` : ''}</div><div class="q">${q.done ? (q.ok ? 'Yes.' : 'Not quite.') : q.flying ? 'Swinging over…' : (cfg ? `Which ${NOUN[q.t.kind] || 'place'} is this?` : q.t.k === 'lm' ? 'Which landmark is this?' : 'Which tower is this?')}</div>${q.flying ? '' : where}${q.flying ? '' : hints}`);
    ctx.toolbar.set([...(q.t.flyF ? [{ id: 'flow', label: '↻ Flow', pressed: false, title: 'Fly down the river again', onClick: () => { if (q && !q.flying) flyDown(q.t); } }] : []), { id: 'spin', label: spinOn ? '↻ Orbit' : '✋ Drag', pressed: spinOn, title: 'Camera circles by itself, or holds still so you can turn it', onClick: () => { spinOn = !spinOn; ctx.store.set('orbit.spin', spinOn); render(); } }]);
    ctx.sheet(`${run.opts.header()}<div id="qbody">
      ${choicesHtml(q.choices, { attr: 'n', data: (c) => c.n, label: (c) => c.n, off: q.done || q.flying, state: (c) => (q.done ? (c.n === q.t.n ? 'right' : c.n === q.picked ? 'wrong' : '') : '') })}
      ${q.done ? `${reveal()}<div class="stickybar"><button class="primary" id="orbNext">${run.n >= rounds() ? 'Finish' : cfg || q.t.k === 'lm' ? 'Next' : 'Next tower'}</button></div>` : `<button id="orbHint" class="chip"${q.hints >= HINTS.length || q.flying ? ' disabled' : ''}>💡 Hint (−1 point)</button>`}
    </div>`);
    run.opts.bindHeader();
    for (const b of document.querySelectorAll('#sheet .choice')) b.addEventListener('click', () => answer(b.dataset.n));
    document.getElementById('orbNext')?.addEventListener('click', next);
    document.querySelector('.orb-thumb')?.addEventListener('click', () => openPhoto(q.t));
    document.getElementById('orbHint')?.addEventListener('click', hint);
  }

  return {
    start,
    stop,
    get running() {
      return !!run;
    },
    _state: () => ({ run, q }),
    _look: (v) => looks.set(v),
    _flash: (name, u) => { const t = city.list.find((x) => x.n === name); drawFlash(t, flowOf(t), u); },   // (a single frame, for checking how it looks)
  };
}
