// The famous towers as the survey's own triangles (data/tower-meshes.json, from tools/extract_meshes.py), drawn by a small custom
// WebGL layer inside the map: the same depth buffer as the map's buildings, so they stand behind and in front of them properly.
// The slab model (stacked extruded outlines, js/city3d.js) is what the map's own building layer can draw; this is the real shape.
//
// Needs WebGL2 (flat shading from screen-space derivatives, no normals stored). Without it `ok` stays false and the callers
// keep the slab model.

const VS = `#version 300 es
in vec3 a_pos;
in vec3 a_col;
uniform mat4 u_matrix;
uniform float u_sq;
out vec3 v_col;
out vec3 v_pos;
void main() {
  vec3 p = a_pos;
  if (u_sq > 0.0 && p.z > 60.0) p.z = 60.0 + (p.z - 60.0) * (1.0 - 0.6 * u_sq); // the drive games' squash of tall towers at the driving angle
  v_pos = a_pos;
  v_col = a_col;
  gl_Position = u_matrix * vec4(p, 1.0);
}`;
export const FS = `#version 300 es
precision highp float; // (the shading comes from differences of position: half precision shows as noise)
in vec3 v_col;
in vec3 v_pos;
uniform float u_alpha;
uniform float u_mute;
uniform float u_gain; // the hand-made models carry their real colours: shown a little brighter than the survey's
uniform vec3 u_pat; // wall pattern: x kind (0 none, 1 diagrid), y metres across, z metres up
uniform vec3 u_eye; // where the camera is, in the model's metres (for what the glass reflects)
out vec4 o;
float hash(vec2 p) { return fract(sin(dot(p, vec2(12.9, 78.2))) * 437.5); }
// how much of this pixel a line of width w covers, the lines one unit apart: thin ones fade with distance and never shimmer
float line(float x, float w) {
  float f = max(fwidth(x), 1e-4), k = max(w, f);
  return (1.0 - smoothstep(k * 0.5 - f * 0.5, k * 0.5 + f * 0.5, 0.5 - abs(fract(x) - 0.5))) * w / k;
}
// 6, 7: a glass wall. It reflects the sky above and the street below, shows the inside behind (6: deep halls, the
// Javits), and has a fine frame of u_pat.y by u_pat.z metres. Its own colour (v_col) is the tint.
vec3 glass(vec3 n) {
  bool bronze = u_pat.x > 7.5 && u_pat.x < 8.5, silver = u_pat.x > 8.5;             // 8: the Seagram; 9: near-mirror glass with hardly a joint (Four World Trade Center)
  vec3 e = normalize(u_eye - v_pos);
  if (dot(n, e) < 0.0) n = -n;
  vec3 a = abs(n.z) > 0.95 ? vec3(0.87, -0.48, 0.0) : normalize(vec3(-n.y, n.x, 0.0)), b = cross(n, a); // along and up the pane
  if (b.z < 0.0) b = -b;
  vec2 q = vec2(dot(v_pos, a), abs(n.z) < 0.05 ? v_pos.z : dot(v_pos, b)), g = q / u_pat.yz;
  float cs = max(dot(n, e), 0.12);
  vec3 r = reflect(-e, normalize(n + 0.012 * (vec3(hash(floor(g)), hash(floor(g) + 7.0), hash(floor(g) + 3.0)) - 0.5))); // no two panes hang quite alike
  vec3 hit = v_pos + r * (55.0 / max(length(r.xy), 0.15));                          // what it mirrors: a street away stand other buildings...
  float along = dot(hit.xy, a.xy) / 17.0, id = floor(along), top = 12.0 + 62.0 * hash(vec2(id, 3.0)) * hash(vec2(id, 11.0));
  float cloud = 0.5 + 0.3 * sin(r.x * 6.0 + r.z * 9.0 + 1.7 * sin(r.y * 5.0)) + 0.2 * sin(r.y * 13.0 - r.z * 7.0);
  vec3 sky = mix(vec3(0.80, 0.87, 0.92), vec3(0.42, 0.60, 0.80), smoothstep(0.0, 0.8, r.z + 0.25 * cloud));   // ...and the sky over them
  vec3 town = mix(vec3(0.24, 0.30, 0.33), vec3(0.50, 0.57, 0.60), hash(vec2(id, 5.0))) * (0.8 + 0.2 * step(0.35, fract(hit.z / 3.6)));
  vec3 street = mix(vec3(0.55, 0.63, 0.65), vec3(0.64, 0.71, 0.72), hash(floor(hit.xy / 9.0)));
  vec3 mirror = n.z > 0.3 || hit.z > top ? sky : mix(street, town, smoothstep(-45.0, 5.0, hit.z));
  float low = 1.0 - clamp(v_pos.z / 34.0, 0.0, 1.0);
  vec3 inside = v_col * (0.72 + 0.62 * low);                                         // the lit halls show through near the ground
  if (u_pat.x < 6.5) {
    vec2 w = q - 7.0 * vec2(dot(e, a), dot(e, b)) / cs;                               // floors and columns stand well behind the glass, and slide as you move
    inside *= 1.0 - 0.45 * line(w.y / 9.1, 0.10) - 0.3 * line(w.x / 9.1, 0.07);
    inside += 0.10 * low * step(0.55, hash(floor(w / vec2(4.5, 9.1))));
  }
  if (bronze) {                                                                // 8: bronze and amber glass, the ceilings lit behind it (the Seagram)
    float lit = step(0.35, hash(floor(vec2(q.x / (u_pat.y * 3.0), g.y))));
    inside = mix(v_col * 0.6, vec3(0.86, 0.72, 0.50), 0.22 * lit * line(g.y - 0.12, 0.35));
    mirror *= vec3(0.86, 0.78, 0.70);
  }
  float sun = 0.84 + 0.24 * abs(dot(n, normalize(vec3(-0.45, -0.55, 0.7))));
  float k = clamp(0.34 + 0.6 * pow(1.0 - cs, 3.0) + 0.25 * clamp(v_pos.z / 55.0, 0.0, 1.0) + (n.z > 0.3 ? 0.2 : 0.0), 0.0, 0.92);
  if (silver) {                                                                      // it takes the colour of the sky, paler as it climbs, over a soft metal sheen
    vec3 air = mix(vec3(0.58, 0.68, 0.76), vec3(0.76, 0.84, 0.90), clamp(v_pos.z / 300.0 + 0.22 * (cloud - 0.5), 0.0, 1.0));
    mirror = mix(mirror, air, 0.62); inside = v_col * 0.8; k = clamp(0.8 + 0.2 * pow(1.0 - cs, 2.0), 0.0, 0.96) * smoothstep(-6.0, 16.0, v_pos.z);
  } else if (u_pat.x > 6.5) k *= bronze ? 0.42 : 0.62;                               // (darker, less mirror-like glass than the Javits)
  if (silver) sun = 0.70 + 0.36 * abs(dot(n, normalize(vec3(-0.45, -0.55, 0.7))));       // (its faces keep apart)
  vec3 c = mix(inside, mirror, k) * sun * (1.0 + (silver ? 0.06 : 0.3) * smoothstep(0.1, 0.8, e.z));   // (seen from the air it would sink into the dark: a little more light)
  if (bronze) return mix(c, vec3(0.215, 0.175, 0.145) * sun, 0.9 * line(g.y, 0.26)); // (its spandrels; the mullions are modelled)
  if (silver) return mix(c, vec3(0.44, 0.53, 0.60) * sun, max(0.30 * line(g.x, 0.05), 0.42 * line(g.y, 0.05)));
  float m = max(line(g.x, 0.045), line(g.y, 0.045)), mm = max(line(g.x / 3.0, 0.03), line(g.y / 3.0, 0.03));
  return mix(c, vec3(0.13, 0.19, 0.20), 0.5 * m + 0.25 * mm);
}
void main() {
  vec3 n = normalize(cross(dFdx(v_pos), dFdy(v_pos)));
  float l = 0.5 + 0.5 * abs(dot(n, normalize(vec3(-0.45, -0.55, 0.7)))); // flat shading, brighter on roofs and the sunny sides
  l *= 0.82 + 0.18 * clamp(v_pos.z / 300.0, 0.0, 1.0);                   // a little lighter towards the top
  l *= u_gain;
  vec3 c = v_col * l;
  if (u_pat.x > 0.5 && abs(n.z) < 0.5 && v_pos.z > 6.0) {        // facade patterns, on walls only
    vec2 t = normalize(vec2(-n.y, n.x));
    float s = dot(v_pos.xy, t);
    int k = int(u_pat.x + 0.5);
    if ((k == 1 && v_pos.z > 32.0) || k == 5) {                   // a diagonal frame (Hearst Tower; 5 = the bold braces of 53 West 53rd)
      float u = s / u_pat.y, v = v_pos.z / u_pat.z;
      float d = min(0.5 - abs(fract(u + v) - 0.5), 0.5 - abs(fract(u - v) - 0.5)); // distance to the nearest diagonal, 0 on it
      float w = (k == 5 ? 0.12 : 0.05) + 0.5 * fwidth(u + v);
      c = mix(c, (k == 5 ? vec3(0.86, 0.88, 0.90) : vec3(0.80, 0.84, 0.88)) * l, (k == 5 ? 0.85 : 0.6) * (1.0 - smoothstep(w, w + 0.04, d)));
    } else if (k == 2) {                                          // vertical piers with darker window strips (30 Rock, Empire State, Chanin)
      float u = s / u_pat.y;
      float aa = 1.0 - smoothstep(0.25, 0.6, fwidth(u));
      c *= 1.0 - u_pat.z * step(0.42, fract(u)) * aa;
    } else if (k == 3) {                                          // square windows in a concrete grid, open mechanical floors (432 Park)
      float u = s / u_pat.y, v = v_pos.z / u_pat.y;
      float aa = 1.0 - smoothstep(0.25, 0.6, fwidth(u));
      vec2 f = fract(vec2(u, v));
      float pane = step(0.14, f.x) * step(f.x, 0.86) * step(0.14, f.y) * step(f.y, 0.86);
      c *= 1.0 - 0.38 * pane * aa;
      float band = mod(v_pos.z - 55.0, 60.0);
      if (v_pos.z > 55.0 && band < 10.0) c = mix(c, vec3(0.12, 0.13, 0.15) * l, 0.92); // the open floors, a dark gap through the tower
    } else if (k == 4) {                                          // mullions and spandrels (Seagram)
      float u = s / u_pat.y, v = v_pos.z / u_pat.z;
      float aa = 1.0 - smoothstep(0.25, 0.6, fwidth(u));
      c *= 1.0 - 0.45 * (1.0 - step(0.14, fract(u))) * aa;          // the bronze I-beam mullions
      c *= 1.0 - 0.35 * (1.0 - step(0.3, fract(v)));                 // the spandrel band at each floor
      c *= 1.0 + 0.12 * step(0.3, fract(v)) * step(0.14, fract(u)); // the glass a little lighter
    }
  }
  if (u_pat.x > 7.5 && u_pat.x < 8.5 ? v_col.r > v_col.b + 0.15 && v_col.r < 0.4 && abs(n.z) < 0.5 : u_pat.x > 5.5 && v_col.b > v_col.r + 0.1) c = glass(n);
  else if (u_pat.x > 5.5 && u_pat.x < 6.5 && abs(n.z) > 0.95) {                                                                // the Javits's roof
    if (v_col.g > v_col.r + 0.1) c *= 0.93 + 0.09 * hash(floor(v_pos.xy / 1.5)) + 0.07 * sin(v_pos.x * 0.11 + 2.0 * sin(v_pos.y * 0.07)); // sedum: patchy, never one green
    else if (v_col.b < 0.3 && v_col.b > v_col.r + 0.05) c = mix(v_col * 1.5, vec3(0.50, 0.55, 0.60), 0.20 + 0.1 * (dot(n, vec3(3.0, -2.0, 0.0)))) * (1.0 + 0.35 * max(line(dot(v_pos.xy, vec2(0.8763, -0.4818)) / 3.05, 0.05), line(dot(v_pos.xy, vec2(0.4818, 0.8763)) / 3.05, 0.05))); // dark glass panes
  }
  c = mix(c, vec3(0.66, 0.71, 0.76) * l, u_mute);
  o = vec4(c, u_alpha);
}`;

// facades drawn with a pattern in the shader (no geometry for it in the survey): name -> [kind, metres across, metres up]
export const PATTERN = {
  'Hearst Tower': [7, 1.52, 4.075],
  '53 West 53rd': [5, 18, 34],
  '30 Rockefeller Plaza': [2, 2.6, 0.24],
  'Empire State Building': [2, 2.4, 0.2],
  'Chanin Building': [2, 2.2, 0.2],
  '432 Park Avenue': [3, 4.6, 0],
  'Seagram Building': [8, 1.41, 3.72],
  'Javits Center': [6, 3.05, 3.05],
  'Four World Trade Center': [9, 1.52, 4.115],
  'United Nations': [7, 1.45, 3.7],
};
/** Where the eye stands in the model's own metres: the point the projection sends to x = y = w = 0. */
const eyeOf = (m) => {
  const row = (r) => [m[r], m[4 + r], m[8 + r]], x = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
  const A = row(0), B = row(1), C = row(3), bc = x(B, C), ca = x(C, A), ab = x(A, B), d = A[0] * bc[0] + A[1] * bc[1] + A[2] * bc[2];
  return [0, 1, 2].map((i) => -(m[12] * bc[i] + m[13] * ca[i] + m[15] * ab[i]) / d);
};
const NOPAT = [0, 1, 1];
export const MODEL_GAIN = 1.22;
const b64 = (s) => {
  const bin = atob(s);
  const a = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) a[i] = bin.charCodeAt(i);
  return a;
};
const mul = (a, b) => {
  // 4x4 column-major a * b
  const o = new Float64Array(16);
  for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++) o[c * 4 + r] = a[r] * b[c * 4] + a[4 + r] * b[c * 4 + 1] + a[8 + r] * b[c * 4 + 2] + a[12 + r] * b[c * 4 + 3];
  return o;
};

/** The meshes' places for city3d's applySurveyTowers: name, middle, height and footprint ring (lon/lat) where the data has it. */
export function meshInfo(md) {
  return md
    ? md.t.map(({ n, lon, lat, h, fp }) => ({ n, lon, lat, h, ring: fp && fp.length >= 6 ? Array.from({ length: fp.length / 2 }, (_, i) => [lon + fp[2 * i] / 10 / 84200, lat + fp[2 * i + 1] / 10 / 111000]) : null }))
    : [];
}

/** `files`: the mesh files to draw (default: Manhattan's towers and landmarks). */
export function createMeshLayer(map, files = ['data/tower-meshes.json', 'data/landmark-meshes.json']) {
  const api = {
    ok: false, // set once the layer is in the map and WebGL2 is there
    id: 'tower-meshes',
    towers: [], // { n, lon, lat, h, alpha, mute, hidden, ... }
    visible: false,
    sq: 0,
    names: () => api.towers.map((t) => t.n),
    has: (n) => api.towers.some((t) => t.n === n),
    state(n, s) {
      const t = api.towers.find((x) => x.n === n);
      if (t) Object.assign(t, s);
      map.triggerRepaint();
    },
    all(s) {
      for (const t of api.towers) Object.assign(t, s);
      map.triggerRepaint();
    },
    show(v) {
      api.visible = v;
      map.triggerRepaint();
    },
  };
  let gl = null, prog = null, loc = null;

  const layer = {
    id: api.id,
    type: 'custom',
    renderingMode: '3d',
    onAdd(_map, ctx) {
      gl = ctx;
      if (!(typeof WebGL2RenderingContext !== 'undefined' && gl instanceof WebGL2RenderingContext)) return;
      const sh = (type, src) => {
        const s = gl.createShader(type);
        gl.shaderSource(s, src);
        gl.compileShader(s);
        if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s));
        return s;
      };
      prog = gl.createProgram();
      gl.attachShader(prog, sh(gl.VERTEX_SHADER, VS));
      gl.attachShader(prog, sh(gl.FRAGMENT_SHADER, FS));
      gl.linkProgram(prog);
      if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(prog));
      loc = {
        pos: gl.getAttribLocation(prog, 'a_pos'), col: gl.getAttribLocation(prog, 'a_col'),
        matrix: gl.getUniformLocation(prog, 'u_matrix'), sq: gl.getUniformLocation(prog, 'u_sq'),
        pat: gl.getUniformLocation(prog, 'u_pat'), alpha: gl.getUniformLocation(prog, 'u_alpha'), mute: gl.getUniformLocation(prog, 'u_mute'), gain: gl.getUniformLocation(prog, 'u_gain'), eye: gl.getUniformLocation(prog, 'u_eye'),
      };
      api.ok = true;
      for (const t of api.towers) upload(t);
    },
    render(_gl, args) {
      if (!api.ok || !api.visible || !api.towers.length) return;
      const main = args.defaultProjectionData.mainMatrix;
      gl.useProgram(prog);
      gl.enable(gl.DEPTH_TEST);
      gl.disable(gl.CULL_FACE);
      gl.enable(gl.BLEND);
      gl.blendFuncSeparate(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA, gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
      gl.uniform1f(loc.sq, api.sq);
      // solid ones first (they write depth), the muted, see-through ones after (they only read it)
      const order = [...api.towers].sort((a, b) => (b.alpha >= 1) - (a.alpha >= 1));
      for (const t of order) {
        if (t.hidden || !t.vao || t.alpha <= 0) continue;
        const mc = t.merc;
        const s = mc.s;
        // over relief (New Jersey's landmark game) it stands on the highest ground under it, its foundations reaching down the slope
        const lift = map.terrain ? Math.max(...(t.mute > 0 ? t.under.slice(0, 1) : t.under).map((p) => map.queryTerrainElevation(p) || 0)) : 0;
        const model = new Float64Array([s, 0, 0, 0, 0, -s, 0, 0, 0, 0, s, 0, mc.x, mc.y, mc.z + lift * s, 1]);
        const mvp = mul(main, model);
        gl.uniformMatrix4fv(loc.matrix, false, new Float32Array(mvp));
        if ((PATTERN[t.n] || NOPAT)[0] > 5.5) gl.uniform3fv(loc.eye, eyeOf(mvp));
        gl.uniform3fv(loc.pat, PATTERN[t.n] || NOPAT);
        gl.uniform1f(loc.gain, t.gain);
        gl.uniform1f(loc.alpha, t.alpha);
        gl.uniform1f(loc.mute, t.mute);
        gl.bindVertexArray(t.vao);
        const skin = t.alpha < 1 && t.alpha > 0.3; // a see-through neighbour: its depth first, so only its outside shows and not the far walls through its roof
        gl.depthMask(t.alpha >= 1 || skin);
        if (skin) { gl.colorMask(false, false, false, false); gl.drawElements(gl.TRIANGLES, t.count, gl.UNSIGNED_SHORT, 0); gl.colorMask(true, true, true, true); gl.depthMask(false); gl.depthFunc(gl.LEQUAL); }
        gl.drawElements(gl.TRIANGLES, t.count, gl.UNSIGNED_SHORT, 0);
      }
      gl.bindVertexArray(null);
      gl.depthMask(true);
    },
    onRemove() {
      api.ok = false;
    },
  };

  function upload(t) {
    const pos = new Int16Array(t.raw.p.buffer, t.raw.p.byteOffset, t.raw.p.byteLength / 2);
    const f = new Float32Array(pos.length);
    for (let i = 0; i < pos.length; i++) f[i] = pos[i] / 10; // decimetres to metres
    t.vao = gl.createVertexArray();
    gl.bindVertexArray(t.vao);
    const vb = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, vb);
    gl.bufferData(gl.ARRAY_BUFFER, f, gl.STATIC_DRAW);
    gl.enableVertexAttribArray(loc.pos);
    gl.vertexAttribPointer(loc.pos, 3, gl.FLOAT, false, 0, 0);
    const cb = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, cb);
    gl.bufferData(gl.ARRAY_BUFFER, t.raw.c, gl.STATIC_DRAW);
    gl.enableVertexAttribArray(loc.col);
    gl.vertexAttribPointer(loc.col, 3, gl.UNSIGNED_BYTE, true, 0, 0);
    const ib = gl.createBuffer();
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, ib);
    const idx = new Uint16Array(t.raw.i.buffer, t.raw.i.byteOffset, t.raw.i.byteLength / 2);
    gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, idx, gl.STATIC_DRAW);
    t.count = idx.length;
    gl.bindVertexArray(null);
  }

  let dataPromise = null;
  /** The mesh file, once (null if it can't be had). */
  api.data = () => (dataPromise = dataPromise || Promise.all(files.map((f) => fetch(f).then((r) => r.json()).catch(() => null)))
    .then((ds) => (ds[0] ? { v: 2, t: ds.flatMap((d) => (d ? d.t : [])) } : null)));
  /** Put the layer in the map (below `beforeId`). Resolves to the list of tower names that have a mesh. */
  api.load = async (beforeId) => {
    if (api.towers.length) return api.names();
    const data = await api.data();
    if (!data) return [];
    for (const t of data.t) {
      const under = [[t.lon, t.lat], ...((meshInfo({ t: [t] })[0].ring || []).filter((_, i, a) => i % Math.ceil(a.length / 12) === 0))];
      const mc = window.maplibregl.MercatorCoordinate.fromLngLat([t.lon, t.lat], 0);
      api.towers.push({ n: t.n, lon: t.lon, lat: t.lat, h: t.h, gain: t.src === 'model' ? MODEL_GAIN : 1, alpha: 1, mute: 0, hidden: false, under, model: t.src === 'model', look: t.look || null, w: 2 * Math.max(0, ...under.map((p) => Math.hypot((p[0] - t.lon) * 84200, (p[1] - t.lat) * 111000))), merc: { x: mc.x, y: mc.y, z: mc.z, s: mc.meterInMercatorCoordinateUnits() }, raw: { p: b64(t.p), c: b64(t.c), i: b64(t.i) } });
    }
    if (!map.getLayer(api.id)) map.addLayer(layer, beforeId);
    return api.names();
  };
  return api;
}
