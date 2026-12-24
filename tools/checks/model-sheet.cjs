// Contact sheets of the 3D landmark models, shaded like the map draws them (js/meshes.js), to judge shapes by eye.
//   python3 -m http.server 8077 &   then   OUT=frames node tools/checks/model-sheet.cjs [nyc|nj|anon|"Name,Name"]
// (anon: the unnamed tall ones.) One name gives four views of it; more give one tile each. AZ / EL (degrees) turn the camera, AZ measured clockwise from south;
// ZOOM and AIM (east,north,up in metres) look closer; EYE (the same), AIM and FOV stand somewhere: to hold a model against a photograph.
const { chromium } = require('playwright'); const fs = require('fs');
(async () => {
  const out = process.env.OUT || 'frames'; fs.mkdirSync(out, { recursive: true });
  const what = process.argv[2] || 'nyc'; const az = +(process.env.AZ || 35), el = +(process.env.EL || 28);
  const b = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-unsafe-swiftshader'] });
  const page = await b.newPage({ viewport: { width: 1500, height: 1100 } });
  page.on('pageerror', (e) => console.log('PAGEERR', e.message)); page.on('console', (m) => m.type() === 'error' && console.log(m.text()));
  await page.goto('http://localhost:8077/tree3d.html').catch(() => {});
  await page.setContent('<body style="margin:0;background:#e9eef0;font:13px sans-serif"></body>');
  const n = await page.evaluate(async ({ what, az, el, zoom, aim, eye, fov }) => {
    const T = await import('http://localhost:8077/lib/three/three.module.min.js');
    const M = await import('http://localhost:8077/js/meshes.js');
    const get = (f) => fetch('http://localhost:8077/data/' + f).then((r) => (r.ok ? r.json() : { t: [] }));
    const u8 = (s) => Uint8Array.from(atob(s), (c) => c.charCodeAt(0));
    const [tm, lm, njm, nj, city] = await Promise.all(['tower-meshes.json', 'landmark-meshes.json', 'nj-landmark-meshes.json', 'nj-landmarks.json', 'nj-landmark-city.json'].map(get));
    const mk = (t) => { const p = u8(t.p); return { n: t.n, gain: t.src === 'model' ? M.MODEL_GAIN : 1, pos: Float32Array.from(new Int16Array(p.buffer), (v) => v / 10), col: Float32Array.from(u8(t.c), (v) => v / 255), idx: new Uint16Array(u8(t.i).buffer) }; };
    const nyc = [...lm.t.filter((t) => !t.n.startsWith('Tower -')), ...tm.t].map(mk);
    const meshed = (njm.t || []).map(mk);
    const flat = (n) => { // a New Jersey landmark still drawn as stacked parts
      const l = nj.find((x) => x.n === n), kx = 111320 * Math.cos(l.p[1] * Math.PI / 180), ky = 110574;
      let best = null, bd = 1e9; const dec = (a, k) => { let x = 0, y = 0; const r = []; for (let i = k; i < a.length; i += 2) { x += a[i]; y += a[i + 1]; r.push([(city.o[0] + x / city.s - l.p[0]) * kx, (city.o[1] + y / city.s - l.p[1]) * ky]); } return r; };
      const g = new Map(city.g.map((q) => [q[0], q]));
      city.b.forEach((q, i) => { if (!q[1]) return; const r = dec(q, 2), c = [0, 1].map((k) => r.reduce((a, v) => a + v[k], 0) / r.length), d = Math.hypot(...c); if (d < bd) { bd = d; best = i; } });
      const parts = g.has(best) ? g.get(best).slice(1).map((q) => [q[0], q[1], dec(q, 2)]) : [[0, city.b[best][0], dec(city.b[best], 2)]];
      const pos = [], idx = [], col = [];
      for (const [z0, z1, r] of parts) {
        const o = pos.length / 3, m = r.length; for (const z of [z0, z1]) for (const v of r) { pos.push(v[0], v[1], z); col.push(0.86, 0.8, 0.68); }
        for (let i = 0; i < m; i++) { const j = (i + 1) % m; idx.push(o + i, o + j, o + m + j, o + i, o + m + j, o + m + i); }
        for (const f of T.ShapeUtils.triangulateShape(r.map((v) => new T.Vector2(...v)), [])) idx.push(...f.map((i) => o + m + i));
      }
      return { n, pos: Float32Array.from(pos), col: Float32Array.from(col), idx: Uint32Array.from(idx) };
    };
    const njs = () => nj.map((l) => meshed.find((m) => m.n === l.n) || flat(l.n));
    let list = what === 'nyc' ? nyc : what === 'anon' ? lm.t.filter((t) => t.n.startsWith('Tower -')).map(mk) : what === 'nj' ? njs() : what.split(',').map((s) => s.trim()).map((s) => nyc.find((m) => m.n === s) || meshed.find((m) => m.n === s) || flat(s));
    let views = list.map((m) => [m, az, el]);
    if (list.length === 1 && !eye) views = [[list[0], az, el], [list[0], az + 180, el], [list[0], az - 90, 14], [list[0], 0, 80]];
    const cols = views.length === 1 ? 1 : views.length <= 4 ? 2 : views.length <= 9 ? 3 : 5, W = Math.floor(1500 / cols), H = views.length <= 4 ? 540 : Math.round(W * 0.8);
    const R = new T.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true }); R.setSize(W, H); R.setClearColor(0xdfe6e8);
    document.body.style.cssText += ';display:flex;flex-wrap:wrap';
    for (const [m, a, e] of views) {
      const g = new T.BufferGeometry(); g.setAttribute('position', new T.BufferAttribute(m.pos, 3)); g.setAttribute('color', new T.BufferAttribute(m.col, 3)); g.setIndex(new T.BufferAttribute(m.idx, 1)); g.computeBoundingBox();
      const mat = new T.RawShaderMaterial({ glslVersion: T.GLSL3, side: T.DoubleSide, uniforms: { u_alpha: { value: 1 }, u_mute: { value: 0 }, u_eye: { value: new T.Vector3() }, u_gain: { value: m.gain || 1 }, u_pat: { value: new T.Vector3(...((M.PATTERN || {})[m.n] || [0, 1, 1])) } },
        vertexShader: 'in vec3 position; in vec3 color; uniform mat4 modelViewMatrix, projectionMatrix; out vec3 v_col, v_pos; void main(){ v_pos=position; v_col=color; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.0);}', fragmentShader: M.FS.replace(/^#version.*\n/, '') });
      if (g.boundingBox.min.z < 0) g.boundingBox.min.z = 0; const s = new T.Scene(); s.add(new T.Mesh(g, mat)); const bb = g.boundingBox, c = bb.getCenter(new T.Vector3());
      const gr = new T.Mesh(new T.PlaneGeometry(4000, 4000), new T.MeshBasicMaterial({ color: 0xcfd6d2 })); gr.position.z = -0.3; s.add(gr);
      const ar = a * Math.PI / 180, er = e * Math.PI / 180, dir = new T.Vector3(-Math.sin(ar) * Math.cos(er), -Math.cos(ar) * Math.cos(er), Math.sin(er));
      const cam = new T.PerspectiveCamera(26, W / H, 1, 9000); cam.zoom = 1; cam.up.set(0, 0, 1); const place = (d) => { cam.position.copy(c).addScaledVector(dir, d); cam.lookAt(c); cam.updateMatrixWorld(); };
      let d = 5; const cs = [0, 1, 2, 3, 4, 5, 6, 7].map((k) => new T.Vector3(k & 1 ? bb.max.x : bb.min.x, k & 2 ? bb.max.y : bb.min.y, k & 4 ? bb.max.z : bb.min.z));
      for (; d < 6000; d *= 1.04) { place(d); if (cs.every((q) => { const v = q.clone().applyMatrix4(cam.matrixWorldInverse); if (v.z > -1) return false; v.applyMatrix4(cam.projectionMatrix); return Math.abs(v.x) < 0.94 && Math.abs(v.y) < 0.9; })) break; }
      if (zoom > 1) { cam.zoom = zoom; if (aim) cam.lookAt(...aim); cam.updateProjectionMatrix(); }
      if (eye) { cam.position.set(...eye); cam.fov = fov; cam.near = 0.5; cam.lookAt(...aim); cam.updateProjectionMatrix(); cam.updateMatrixWorld(); }
      mat.uniforms.u_eye.value.copy(cam.position); R.render(s, cam);
      const f = document.createElement('div'); f.style.cssText = `position:relative;width:${W}px;height:${H}px`; const im = new Image(); im.src = R.domElement.toDataURL(); await im.decode(); f.append(im);
      const p = document.createElement('b'); p.textContent = `${m.n} · ${Math.round(bb.max.z)} m · ${m.idx.length / 3 | 0} tris`; p.style.cssText = 'position:absolute;left:6px;top:4px'; f.append(p); document.body.append(f); g.dispose(); mat.dispose();
    }
    return views.length;
  }, { what, az, el, zoom: +(process.env.ZOOM || 1), eye: process.env.EYE ? process.env.EYE.split(',').map(Number) : null, fov: +(process.env.FOV || 40), aim: process.env.AIM ? process.env.AIM.split(',').map(Number) : null });
  const slug = what.replace(/\W+/g, '-').toLowerCase().slice(0, 50), full = await page.evaluate(() => document.body.scrollHeight);
  for (let y = 0, k = 1; y < full; y += 1200, k++) { const h = Math.min(1200, full - y); await page.screenshot({ path: `${out}/${slug}${full > 1200 ? '-' + k : ''}.png`, fullPage: true, clip: { x: 0, y, width: 1500, height: h } }); }
  console.log(n, 'views', slug); await b.close();
})();
