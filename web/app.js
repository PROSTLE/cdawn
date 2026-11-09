// C-DAWN Stage 2 operator console. Renders only what the server sends; every number shown comes
// from the twin's logged state (docs/01 M11). ENU (x east, y north, z up) -> three.js (x, z, -y).
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';

const $ = (id) => document.getElementById(id);
const ROLE_COLOR = { SCT: 0x2e7dd7, RLY: 0x1f9d6b, CNF: 0xe0a100, MUL: 0x8a5cf6, RTN: 0x64748b, PAD: 0x64748b,
                     IDL: 0x94a3b8, RSV: 0x64748b, FAIL: 0xd92d20 };
const ROLE_NAME = { SCT: 'scout', RLY: 'relay station', CNF: 'confirming', MUL: 'data mule', RTN: 'returning',
                    PAD: 'on pad', IDL: 'idle', RSV: 'reserve', FAIL: 'failed' };
const SPEEDS = [1, 2, 5, 10, 20, 40];
const DRONE_SCALE = 7;                       // drones drawn larger than life so they read at km scale
const S = { init: null, st: null, slow: null, sel: null, mode: 'select', cam: 'auto', logCat: 'all', log: [],
            layers: { trees: true, belief: true, canopy: false, links: true, slots: true, footprints: true, paths: true, labels: true },
            dragging: null, lastTouch: 0 };

const w2t = (x, y, z) => new THREE.Vector3(x, z, -y);
const fmtT = (t) => { t = Math.max(0, t); const m = Math.floor(t / 60), s = Math.floor(t % 60); return `${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}`; };
const pct = (v, d = 1) => (v == null ? '–' : `${(v * 100).toFixed(d)}%`);
const dec = (b64, Type) => { const bin = atob(b64); const buf = new Uint8Array(bin.length); for (let i = 0; i < bin.length; i++) buf[i] = bin.charCodeAt(i); return new Type(buf.buffer); };

// ------------------------------------------------------------------ renderer
const canvas = $('scene');
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true });
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
const scene = new THREE.Scene();
const SKY = 0xc9d8e2;
scene.background = new THREE.Color(SKY);
scene.fog = new THREE.Fog(SKY, 900, 3200);
const camera = new THREE.PerspectiveCamera(48, 1, 1, 8000);
const controls = new OrbitControls(camera, canvas);
controls.enableDamping = true; controls.dampingFactor = 0.08; controls.maxPolarAngle = Math.PI * 0.495;
controls.addEventListener('start', () => { if (S.cam !== 'chase') setCam('free'); });
scene.add(new THREE.HemisphereLight(0xe8f0ff, 0x45563a, 1.0));
const sun = new THREE.DirectionalLight(0xfff4e0, 1.3); sun.position.set(400, 700, 300); scene.add(sun);

const G = {};
for (const k of ['world', 'trees', 'gcs', 'drones', 'links', 'slots', 'fp', 'paths', 'sites', 'cands', 'zones', 'truth'])
  scene.add(G[k] = new THREE.Group());
const labelLayer = document.createElement('div');
labelLayer.style.cssText = 'position:absolute;inset:0;pointer-events:none;overflow:hidden';
$('viewport').appendChild(labelLayer);

let terrain = null, groundH = null, beliefTex = null, canopyTex = null, beliefMesh = null, canopyMesh = null;
const drones = new Map();     // name -> {group, rotors, ring, stick, label, target, yaw}
const labels = new Map();     // key -> {el, pos}

function resize() {
  const r = $('viewport').getBoundingClientRect();
  renderer.setSize(r.width, r.height, false);
  camera.aspect = r.width / Math.max(r.height, 1); camera.updateProjectionMatrix();
}
window.addEventListener('resize', resize);

// ------------------------------------------------------------------ world construction
function clearGroup(g) { while (g.children.length) { const c = g.children.pop(); c.traverse?.((o) => { o.geometry?.dispose?.(); }); } }

function groundAt(x, y) {
  if (!groundH) return 0;
  const t = S.init.terrain;
  const fi = (x - t.x0) / t.res - 0.5, fj = (y - t.y0) / t.res - 0.5;
  const i = Math.min(Math.max(Math.floor(fi), 0), t.nx - 2), j = Math.min(Math.max(Math.floor(fj), 0), t.ny - 2);
  const a = Math.min(Math.max(fi - i, 0), 1), b = Math.min(Math.max(fj - j, 0), 1);
  const h = (ii, jj) => groundH[ii * t.ny + jj];
  return h(i, j) * (1 - a) * (1 - b) + h(i + 1, j) * a * (1 - b) + h(i, j + 1) * (1 - a) * b + h(i + 1, j + 1) * a * b;
}

function buildTerrain(init) {
  const t = init.terrain; groundH = dec(t.h, Float32Array);
  const { nx, ny, res, x0, y0 } = t;
  const pos = new Float32Array(nx * ny * 3), col = new Float32Array(nx * ny * 3), uvB = new Float32Array(nx * ny * 2);
  let hmin = Infinity, hmax = -Infinity; for (const v of groundH) { hmin = Math.min(hmin, v); hmax = Math.max(hmax, v); }
  const [ex0, ex1, ey0, ey1] = init.extent; const bg = init.belief_grid;
  const cLow = new THREE.Color(0x6f8f4e), cHigh = new THREE.Color(0xa8a072), cOpen = new THREE.Color(0x9fb07a), cApron = new THREE.Color(0x8d939a);
  const c = new THREE.Color();
  for (let i = 0; i < nx; i++) for (let j = 0; j < ny; j++) {
    const k = i * ny + j, x = x0 + (i + 0.5) * res, y = y0 + (j + 0.5) * res, z = groundH[k];
    pos.set([x, z, -y], k * 3);
    const inForest = x >= ex0 && x <= ex1 && y >= ey0 && y <= ey1;
    const f = hmax > hmin ? (z - hmin) / (hmax - hmin) : 0.3;
    c.copy(cLow).lerp(cHigh, f * 0.8);
    if (!inForest) c.copy(cOpen);
    if (Math.hypot(x - init.gcs[0], y - init.gcs[1]) < init.apron_r) c.copy(cApron);
    col.set([c.r, c.g, c.b], k * 3);
    uvB.set([(x - bg.x0) / (bg.nx * bg.cell), (y - bg.y0) / (bg.ny * bg.cell)], k * 2);
  }
  const idx = [];
  for (let i = 0; i < nx - 1; i++) for (let j = 0; j < ny - 1; j++) {
    const a = i * ny + j, b = (i + 1) * ny + j, cc = i * ny + j + 1, d = (i + 1) * ny + j + 1;
    idx.push(a, cc, b, b, cc, d);
  }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  geo.setAttribute('color', new THREE.BufferAttribute(col, 3));
  geo.setAttribute('uv', new THREE.BufferAttribute(uvB, 2));
  geo.setIndex(idx); geo.computeVertexNormals();
  terrain = new THREE.Mesh(geo, new THREE.MeshLambertMaterial({ vertexColors: true }));
  G.world.add(terrain);
  // belief + canopy overlays share the terrain geometry, lifted slightly
  beliefTex = new THREE.DataTexture(new Uint8Array(bg.nx * bg.ny * 4), bg.nx, bg.ny); beliefTex.magFilter = THREE.LinearFilter;
  canopyTex = new THREE.DataTexture(new Uint8Array(bg.nx * bg.ny * 4), bg.nx, bg.ny);
  beliefMesh = new THREE.Mesh(geo, new THREE.MeshBasicMaterial({ map: beliefTex, transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2 }));
  canopyMesh = new THREE.Mesh(geo, new THREE.MeshBasicMaterial({ map: canopyTex, transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -1 }));
  beliefMesh.position.y = 0.6; canopyMesh.position.y = 0.4; beliefMesh.renderOrder = 2; canopyMesh.renderOrder = 1;
  G.world.add(beliefMesh, canopyMesh);
  // search-area boundary, geofence, hold ring
  const ring = (pts, color, dashed) => {
    const g = new THREE.BufferGeometry().setFromPoints(pts);
    const m = dashed ? new THREE.LineDashedMaterial({ color, dashSize: 6, gapSize: 5 }) : new THREE.LineBasicMaterial({ color });
    const l = new THREE.LineLoop(g, m); if (dashed) l.computeLineDistances(); G.world.add(l);
  };
  const rect = ([a, b, cy, d], dz) => [[a, cy], [b, cy], [b, d], [a, d]].map(([x, y]) => w2t(x, y, groundAt(x, y) + dz));
  ring(rect(init.extent, 1.5), 0xffffff, false);
  ring(rect(init.fence, 2), 0xd92d20, true);
  const hr = []; for (let k = 0; k < 64; k++) { const a = (k / 64) * Math.PI * 2; hr.push(w2t(init.gcs[0] + init.hold_ring_r * Math.cos(a), init.gcs[1] + init.hold_ring_r * Math.sin(a), 1)); }
  ring(hr, 0x334155, true);
}

function buildTrees(init) {
  clearGroup(G.trees);
  const n = init.trees.n, d = dec(init.trees.data, Float32Array);
  const shapes = init.trees.shapes;
  const geoRound = new THREE.IcosahedronGeometry(1, 1), geoCone = new THREE.ConeGeometry(1, 1, 7), geoTrunk = new THREE.CylinderGeometry(1, 1, 1, 5);
  const matCrown = new THREE.MeshLambertMaterial(), matTrunk = new THREE.MeshLambertMaterial({ color: 0x5b4632 });
  const bySp = shapes.map(() => []);
  for (let k = 0; k < n; k++) bySp[d[k * 7 + 6]].push(k);
  const m4 = new THREE.Matrix4(), q = new THREE.Quaternion(), p = new THREE.Vector3(), s = new THREE.Vector3(), c = new THREE.Color();
  shapes.forEach((shape, sp) => {
    const ids = bySp[sp]; if (!ids.length) return;
    const crown = new THREE.InstancedMesh(shape === 'cone' ? geoCone : geoRound, matCrown, ids.length);
    const trunk = new THREE.InstancedMesh(geoTrunk, matTrunk, ids.length);
    ids.forEach((k, i) => {
      const x = d[k * 7], y = d[k * 7 + 1], z0 = d[k * 7 + 2], h = d[k * 7 + 3], r = d[k * 7 + 4], dep = d[k * 7 + 5];
      p.set(x, z0 + h - dep / 2, -y); s.set(r, shape === 'cone' ? dep : dep / 2, r);
      crown.setMatrixAt(i, m4.compose(p, q, s));
      const th = h - dep * 0.8; p.set(x, z0 + th / 2, -y); s.set(Math.max(0.18, r * 0.07), th, Math.max(0.18, r * 0.07));
      trunk.setMatrixAt(i, m4.compose(p, q, s));
      const f = Math.min(h / 40, 1);
      if (shape === 'cone') c.setHSL(0.36, 0.42, 0.24 - f * 0.06); else c.setHSL(0.27 + (k % 7) * 0.006, 0.45, 0.32 - f * 0.07);
      crown.setColorAt(i, c);
    });
    crown.instanceMatrix.needsUpdate = true; crown.instanceColor.needsUpdate = true; trunk.instanceMatrix.needsUpdate = true;
    G.trees.add(crown, trunk);
  });
}

function buildGCS(init) {
  clearGroup(G.gcs);
  const [gx, gy] = init.gcs, gz = groundAt(gx, gy);
  const hut = new THREE.Mesh(new THREE.BoxGeometry(12, 5, 8), new THREE.MeshLambertMaterial({ color: 0xe5e7eb }));
  hut.position.copy(w2t(gx - init.apron_r - 10, gy, gz + 2.5)); G.gcs.add(hut);
  const mast = new THREE.Mesh(new THREE.CylinderGeometry(0.4, 0.4, 10, 6), new THREE.MeshLambertMaterial({ color: 0x9ca3af }));
  mast.position.copy(w2t(gx - init.apron_r - 10, gy, gz + 10)); G.gcs.add(mast);
  const padMat = new THREE.MeshBasicMaterial({ color: 0xf8fafc, side: THREE.DoubleSide });
  init.pads.forEach((p) => {
    const ring = new THREE.Mesh(new THREE.RingGeometry(init.pad_radius * 0.75, init.pad_radius, 20), padMat);
    ring.rotation.x = -Math.PI / 2; ring.position.copy(w2t(p[0], p[1], groundAt(p[0], p[1]) + 0.15)); G.gcs.add(ring);
  });
  addLabel('gcs', 'GCS', w2t(gx - init.apron_r - 10, gy, gz + 16), 'site');
}

function makeDrone(name) {
  const g = new THREE.Group();
  const bodyMat = new THREE.MeshLambertMaterial({ color: 0x2e7dd7 });
  const body = new THREE.Mesh(new THREE.BoxGeometry(0.5, 0.16, 0.5), bodyMat); body.userData.name = name; g.add(body);
  const armMat = new THREE.MeshLambertMaterial({ color: 0x1f2937 });
  const rotors = [];
  for (const a of [Math.PI / 4, 3 * Math.PI / 4, 5 * Math.PI / 4, 7 * Math.PI / 4]) {
    const arm = new THREE.Mesh(new THREE.BoxGeometry(0.62, 0.05, 0.06), armMat); arm.rotation.y = a; arm.position.set(Math.cos(a) * 0.3, 0, -Math.sin(a) * 0.3); g.add(arm);
    const rotor = new THREE.Mesh(new THREE.CylinderGeometry(0.22, 0.22, 0.02, 14), new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.35 }));
    rotor.position.set(Math.cos(a) * 0.58, 0.08, -Math.sin(a) * 0.58); rotor.userData.name = name; g.add(rotor); rotors.push(rotor);
  }
  g.scale.setScalar(DRONE_SCALE);
  const ring = new THREE.Mesh(new THREE.TorusGeometry(0.9, 0.05, 6, 32), new THREE.MeshBasicMaterial({ color: 0xffffff }));
  ring.rotation.x = Math.PI / 2; ring.visible = false; g.add(ring);
  const stickGeo = new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(), new THREE.Vector3()]);
  const stick = new THREE.Line(stickGeo, new THREE.LineBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.35 }));
  G.drones.add(g); G.drones.add(stick);
  const d = { group: g, body, rotors, ring, stick, target: null, label: addLabel(`d:${name}`, name, new THREE.Vector3()) };
  drones.set(name, d);
  return d;
}

// ------------------------------------------------------------------ labels
function addLabel(key, text, pos, cls = '') {
  let L = labels.get(key);
  if (!L) { const el = document.createElement('div'); el.className = `label3d ${cls}`; labelLayer.appendChild(el); L = { el, pos: new THREE.Vector3() }; labels.set(key, L); }
  L.el.textContent = text; L.pos.copy(pos); L.alive = true; return L;
}
function sweepLabels(prefix) { for (const [k, L] of labels) if (k.startsWith(prefix) && !L.alive) { L.el.remove(); labels.delete(k); } }
function markLabels(prefix) { for (const [k, L] of labels) if (k.startsWith(prefix)) L.alive = false; }
const _v = new THREE.Vector3();
function drawLabels() {
  const r = $('viewport').getBoundingClientRect();
  for (const L of labels.values()) {
    _v.copy(L.pos).project(camera);
    const vis = S.layers.labels && _v.z < 1 && Math.abs(_v.x) < 1.1 && Math.abs(_v.y) < 1.1;
    L.el.style.display = vis ? '' : 'none';
    if (vis) { L.el.style.left = `${(_v.x * 0.5 + 0.5) * r.width}px`; L.el.style.top = `${(-_v.y * 0.5 + 0.5) * r.height}px`; }
  }
}

// ------------------------------------------------------------------ dynamic layers
const MAX_LINKS = 700;
const linkGeo = new THREE.BufferGeometry();
linkGeo.setAttribute('position', new THREE.BufferAttribute(new Float32Array(MAX_LINKS * 6), 3));
linkGeo.setAttribute('color', new THREE.BufferAttribute(new Float32Array(MAX_LINKS * 6), 3));
const linkLines = new THREE.LineSegments(linkGeo, new THREE.LineBasicMaterial({ vertexColors: true, transparent: true, opacity: 0.9 }));
G.links.add(linkLines);

function nodePos(name) {
  if (name === 'GCS') { const g = S.init.gcs; return w2t(g[0] - S.init.apron_r - 10, g[1], groundAt(g[0], g[1]) + 10); }
  const d = drones.get(name); return d ? d.group.position : null;
}
function updateLinks(st) {
  const P = linkGeo.attributes.position.array, C = linkGeo.attributes.color.array;
  let n = 0;
  for (const [a, b, pdr, route] of st.links) {
    if (n >= MAX_LINKS) break;
    const pa = nodePos(a), pb = nodePos(b); if (!pa || !pb) continue;
    P.set([pa.x, pa.y, pa.z, pb.x, pb.y, pb.z], n * 6);
    const c = pdr > 0.95 ? [0.2, 0.85, 0.45] : pdr > 0.8 ? [0.95, 0.75, 0.15] : [0.95, 0.25, 0.2];
    const k = route ? 1 : 0.45;
    C.set([c[0] * k, c[1] * k, c[2] * k, c[0] * k, c[1] * k, c[2] * k], n * 6);
    n++;
  }
  linkGeo.setDrawRange(0, n * 2);
  linkGeo.attributes.position.needsUpdate = true; linkGeo.attributes.color.needsUpdate = true;
  linkGeo.computeBoundingSphere();
}

function pooled(group, make) {
  let i = 0;
  return { next() { let o = group.children[i]; if (!o) { o = make(); group.add(o); } o.visible = true; i++; return o; },
           done() { for (let k = i; k < group.children.length; k++) group.children[k].visible = false; } };
}
const slotGeo = new THREE.TorusGeometry(5, 0.6, 6, 24), slotMat = new THREE.MeshBasicMaterial({ color: 0x1f9d6b, transparent: true, opacity: 0.8 });
function updateSlots(st) {
  const pool = pooled(G.slots, () => { const m = new THREE.Mesh(slotGeo, slotMat); m.rotation.x = Math.PI / 2; return m; });
  for (const [x, y] of st.slots) { const m = pool.next(); const z = groundAt(x, y); m.position.copy(w2t(x, y, z + 1)); }
  pool.done();
}
function updateFootprints(st) {
  const cam = S.init.camera;
  const pool = pooled(G.fp, () => new THREE.LineLoop(new THREE.BufferGeometry().setFromPoints([0, 0, 0, 0].map(() => new THREE.Vector3())), new THREE.LineBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.7 })));
  for (const d of st.drones) {
    if (!['SCT', 'CNF', 'MUL'].includes(d.role) || d.agl < 3) continue;
    const w = cam.w * d.agl / cam.fx / 2, l = cam.h * d.agl / cam.fx / 2, yaw = d.yaw ?? 0;
    const c = Math.cos(yaw), s = Math.sin(yaw);
    const pts = [[l, w], [l, -w], [-l, -w], [-l, w]].map(([a, b]) => { const x = d.pos[0] + a * c - b * s, y = d.pos[1] + a * s + b * c; return w2t(x, y, groundAt(x, y) + 1.2); });
    const o = pool.next(); o.geometry.setFromPoints(pts); o.material.color.setHex(ROLE_COLOR[d.role]);
  }
  pool.done();
}
function updatePaths(st) {
  const pool = pooled(G.paths, () => new THREE.Line(new THREE.BufferGeometry(), new THREE.LineDashedMaterial({ color: 0xffffff, dashSize: 4, gapSize: 3, transparent: true, opacity: 0.8 })));
  for (const d of st.drones) {
    if (!d.waypoints || !d.waypoints.length) continue;
    if (S.sel && S.sel !== d.name) continue;
    const pts = [w2t(d.pos[0], d.pos[1], groundAt(d.pos[0], d.pos[1]) + 1.5), ...d.waypoints.map(([x, y]) => w2t(x, y, groundAt(x, y) + 1.5))];
    const o = pool.next(); o.geometry.setFromPoints(pts); o.computeLineDistances();
  }
  pool.done();
}
const pillarGeo = new THREE.CylinderGeometry(1.2, 1.2, 1, 10), candGeo = new THREE.TorusGeometry(4, 0.5, 6, 20);
function updateSites(st) {
  markLabels('s:'); markLabels('t:');
  const pool = pooled(G.sites, () => new THREE.Mesh(pillarGeo, new THREE.MeshLambertMaterial({ color: 0x16a34a })));
  for (const f of st.found) {
    const [x, y] = f.xy, z = groundAt(x, y);
    const m = pool.next(); m.scale.set(1, 26, 1); m.position.copy(w2t(x, y, z + 13));
    const col = f.marker_id == null ? 0x7c3aed : (f.img_lat != null && f.img_lat <= 10 ? 0x16a34a : 0xd97706);
    m.material.color.setHex(col);
    const what = f.marker_id != null && f.marker_id >= 0 ? `M${f.marker_id} ${f.type ?? ''}` : `${f.type_class} (id ?)`;
    addLabel(`s:${what}:${x}`, `${what} · ${f.img_lat != null ? f.img_lat.toFixed(1) + ' s' : 'img…'}`, w2t(x, y, z + 30), 'site');
  }
  pool.done();
  const cp = pooled(G.cands, () => { const m = new THREE.Mesh(candGeo, new THREE.MeshBasicMaterial({ color: 0xf97316 })); m.rotation.x = Math.PI / 2; return m; });
  const pulse = 1 + 0.25 * Math.sin(performance.now() / 250);
  for (const [x, y] of st.candidates) { const m = cp.next(); m.scale.setScalar(pulse); m.position.copy(w2t(x, y, groundAt(x, y) + 1)); }
  cp.done();
  // judge view: truth, clearly labelled
  const tp = pooled(G.truth, () => new THREE.Mesh(new THREE.ConeGeometry(3, 8, 4), new THREE.MeshBasicMaterial({ color: 0x7c3aed, transparent: true, opacity: 0.55 })));
  if (st.truth) for (const s of st.truth) {
    const [x, y] = s.xy, z = groundAt(x, y); const m = tp.next(); m.position.copy(w2t(x, y, z + 4)); m.rotation.x = Math.PI;
    m.material.opacity = s.spawned ? 0.75 : 0.2;
    addLabel(`t:${s.id}`, `TRUTH ${s.id >= 0 ? 'M' + s.id : 'EMG'} ${s.type}${s.under ? ' (under canopy)' : ''} · ${s.spawned ? 'out' : 'at ' + fmtT(s.appear)}`, w2t(x, y, z + 12), 'truth');
  }
  tp.done();
  sweepLabels('s:'); sweepLabels('t:');
}
function updateZones(st) {
  const pool = pooled(G.zones, () => new THREE.Mesh(new THREE.SphereGeometry(1, 32, 16, 0, Math.PI * 2, 0, Math.PI / 2), new THREE.MeshBasicMaterial({ color: 0xef4444, transparent: true, opacity: 0.22, depthWrite: false })));
  for (const z of st.interference) { const m = pool.next(); m.scale.setScalar(z.r); m.position.copy(w2t(z.x, z.y, groundAt(z.x, z.y))); }
  for (const e of st.emergencies) { const m = pool.next(); m.scale.setScalar(12 + 4 * Math.sin(performance.now() / 300)); m.material.color.setHex(0xef4444); m.position.copy(w2t(e.x, e.y, groundAt(e.x, e.y))); }
  pool.done();
}
function updateDrones(st) {
  markLabels('d:');
  for (const d of st.drones) {
    const D = drones.get(d.name) || makeDrone(d.name);
    D.target = w2t(d.pos[0], d.pos[1], d.pos[2] + 0.5);
    if (!D.group.userData.placed) { D.group.position.copy(D.target); D.group.userData.placed = true; }
    if (d.yaw != null) D.yaw = d.yaw;
    D.body.material.color.setHex(ROLE_COLOR[d.role] ?? 0x94a3b8);
    D.spin = d.role === 'PAD' || d.status !== 'ok' ? 0 : 1;
    D.ring.visible = S.sel === d.name;
    D.label.alive = true;
    D.label.el.textContent = `${d.name.replace('uav_', 'UAV-')} ${d.role}${d.connected ? '' : ' ⦸'}`;
    D.label.el.style.color = d.status !== 'ok' ? '#fecaca' : '#fff';
    D.data = d;
  }
  sweepLabels('d:');
}

// ------------------------------------------------------------------ overlays (slow)
function updateOverlays(slow) {
  const bg = S.init.belief_grid;
  const b = dec(slow.belief, Uint8Array), k = dec(slow.known, Uint8Array);
  const B = beliefTex.image.data, K = canopyTex.image.data;
  for (let i = 0; i < bg.nx; i++) for (let j = 0; j < bg.ny; j++) {
    const v = b[i * bg.ny + j] / 255, o = (j * bg.nx + i) * 4;
    B[o] = 255; B[o + 1] = Math.round(180 - 140 * v); B[o + 2] = Math.round(40 - 30 * v); B[o + 3] = Math.round(Math.pow(v, 0.7) * 170);
    const kn = k[i * bg.ny + j]; K[o] = 40; K[o + 1] = 200; K[o + 2] = 220; K[o + 3] = kn ? 60 : 0;
  }
  beliefTex.needsUpdate = true; canopyTex.needsUpdate = true;
}

// ------------------------------------------------------------------ camera
function setCam(mode) {
  S.cam = mode;
  document.querySelectorAll('#cambar button').forEach((b) => b.classList.toggle('on', b.dataset.cam === mode));
  controls.autoRotate = mode === 'orbit' || mode === 'auto'; controls.autoRotateSpeed = mode === 'auto' ? 0.25 : 0.8;
  if (!S.init) return;
  const [x0, x1, y0, y1] = S.init.extent; const g = S.init.gcs;
  const cx = (Math.min(x0, g[0]) + x1) / 2, cy = (y0 + y1) / 2, size = Math.max(x1 - Math.min(x0, g[0]), y1 - y0);
  if (mode === 'overview' || mode === 'auto' || mode === 'orbit') {
    controls.target.copy(w2t(cx, cy, 0)); camera.position.copy(w2t(cx - size * 0.55, cy - size * 0.75, size * 0.55));
  } else if (mode === 'top') {
    controls.target.copy(w2t(cx, cy, 0)); camera.position.copy(w2t(cx, cy - 1, size * 1.15));
  }
}
function frameDrone(name) {
  const D = drones.get(name); if (!D) return;
  controls.target.copy(D.group.position);
  camera.position.copy(D.group.position.clone().add(new THREE.Vector3(-60, 45, 60)));
}

// ------------------------------------------------------------------ animation loop
let tPrev = performance.now();
function animate() {
  requestAnimationFrame(animate);
  const now = performance.now(), dt = Math.min((now - tPrev) / 1000, 0.1); tPrev = now;
  const k = 1 - Math.exp(-dt * 8);
  for (const D of drones.values()) {
    if (!D.target) continue;
    D.group.position.lerp(D.target, k);
    if (D.yaw != null) D.group.rotation.y = D.yaw;
    for (const r of D.rotors) r.rotation.y += dt * 40 * (D.spin ?? 1);
    const p = D.group.position, gz = groundAt(p.x, -p.z);
    const arr = D.stick.geometry.attributes.position.array; arr.set([p.x, p.y, p.z, p.x, gz, p.z]); D.stick.geometry.attributes.position.needsUpdate = true;
    D.label.pos.copy(p).add(new THREE.Vector3(0, 6, 0));
  }
  if (S.cam === 'chase' && S.sel) {
    const D = drones.get(S.sel);
    if (D) { const p = D.group.position; const yaw = D.yaw ?? 0; controls.target.lerp(p, 0.2);
      const want = p.clone().add(new THREE.Vector3(-Math.cos(yaw) * 70, 40, Math.sin(yaw) * 70)); camera.position.lerp(want, 0.05); }
  }
  if (S.st) updateLinks(S.st);
  controls.update();
  const az = Math.atan2(camera.position.x - controls.target.x, camera.position.z - controls.target.z);
  $('compass').querySelector('.needle').style.transform = `rotate(${az}rad)`;
  renderer.render(scene, camera);
  drawLabels();
}

// ------------------------------------------------------------------ panels
function phaseOf(st) {
  const t = st.t, win = S.init.timing.window_s[1];
  if (t >= S.init.duration - 1) return 'done';
  if (t >= win) return 'final';
  if (st.drones.some((d) => d.state === 'CHARGING')) return 'rotate';
  if (t > 60) return 'search';
  return 'launch';
}
function renderSwarm(st) {
  const box = $('swarm');
  const up = st.drones.filter((d) => !['PAD_READY', 'CHARGING'].includes(d.state) && d.status === 'ok').length;
  $('swarm-count').textContent = `${up} UP · ${st.drones.length - up} ON PAD/OUT`;
  for (const d of st.drones) {
    let row = box.querySelector(`[data-n="${d.name}"]`);
    if (!row) {
      row = document.createElement('div'); row.className = 'uav'; row.dataset.n = d.name;
      row.innerHTML = `<div class="role"></div><div class="uav-main"><b></b><small></small><button class="btn danger sm">Fail UAV</button></div><div class="uav-side"><span class="agl"></span><div class="batt"><i></i></div><small class="bp"></small></div>`;
      row.addEventListener('click', (e) => { if (e.target.tagName === 'BUTTON') { send({ cmd: 'fail_uav', name: d.name }); e.stopPropagation(); return; } select(d.name); });
      box.appendChild(row);
    }
    row.classList.toggle('sel', S.sel === d.name); row.classList.toggle('failed', d.status !== 'ok');
    const role = row.querySelector('.role'); role.className = `role ${d.role}`; role.textContent = d.role;
    row.querySelector('b').textContent = d.name.replace('uav_', 'UAV-');
    const hops = d.hops != null ? `${d.hops} hop${d.hops === 1 ? '' : 's'} to GCS` : (d.radio ? 'no route (store & forward)' : 'radio off');
    row.querySelector('small').textContent = `${ROLE_NAME[d.role] ?? d.role}${d.task && !d.task.startsWith('hold') ? ' · ' + d.task : ''} · ${hops}`;
    row.querySelector('.agl').textContent = d.state === 'PAD_READY' || d.state === 'CHARGING' ? d.state.replace('_', ' ').toLowerCase() : `${d.agl.toFixed(0)} m AGL`;
    const bi = row.querySelector('.batt i'); bi.style.width = `${Math.round(d.batt * 100)}%`; bi.className = d.batt < 0.15 ? 'crit' : d.batt < 0.3 ? 'low' : '';
    row.querySelector('.bp').textContent = `${Math.round(d.batt * 100)}%${d.fault ? ' ⚠' : ''}`;
  }
}
function renderSel(st) {
  const d = st.drones.find((x) => x.name === S.sel);
  $('selcard').hidden = !d; if (!d) return;
  $('sel-name').textContent = d.name.replace('uav_', 'UAV-');
  const sp = $('sel-status'); sp.textContent = d.status !== 'ok' ? d.status.toUpperCase() : d.state; sp.className = `pill ${d.status !== 'ok' ? 'bad' : 'ok'}`;
  $('sel-meta').textContent = `${ROLE_NAME[d.role] ?? d.role} · ${Math.round(d.batt * 100)}% batt · ${d.agl.toFixed(0)} m AGL · ${d.speed} m/s · ${d.connected ? (d.hops ?? '?') + ' hops' : 'no route'}${d.tethered === false ? ' · beyond tether' : ''}`;
  $('sel-radio').textContent = d.radio ? 'Radio out' : 'Radio on';
}
function renderMission(st) {
  const m = S.slow?.metrics, nS = S.init.n_sites;
  $('mission-name').textContent = `MISSION ${S.init.scenario.toUpperCase()}`;
  $('mission-desc').textContent = S.init.description;
  $('mission-left').textContent = `${fmtT(S.init.duration - st.t)} LEFT`;
  $('m-found').textContent = `${st.found.length}/${nS}`;
  $('m-deadline').textContent = m ? m.in_deadline : 0;
  $('m-score').textContent = m ? `${Math.round((m.priority_score ?? 0) * 100)}%` : '0%';
  $('m-relays').textContent = `${st.status.relays_flying ?? 0}/${st.status.relays_needed ?? 0}`;
  const f = S.slow?.feasibility ?? S.init.feasibility; const fe = $('feas');
  fe.textContent = f.note; fe.className = `feas ${f.full_area_reachable_simultaneously ? 'ok' : ''}`;
  const win = S.init.timing.window_s[1];
  $('last-site-pill').textContent = st.t < win ? `${fmtT(win - st.t)} TO LAST SITE` : 'ALL SITES OUT';
}
function kv(label, sub, val) { return `<dt>${label}${sub ? `<small>${sub}</small>` : ''}</dt><dd>${val}</dd>`; }
function renderComms(st) {
  const sl = S.slow; if (!sl) return;
  const m = sl.metrics, n = sl.net, cls = (k) => n[k] ?? {};
  const pdr = (k) => (cls(k).pdr == null ? '–' : `${(cls(k).pdr * 100).toFixed(1)}%`);
  const rep = cls('report');
  $('linked').textContent = `${pct(m.connectivity)} LINKED`;
  $('linked').className = `pill ${m.connectivity == null ? '' : m.connectivity > 0.9 ? 'ok' : m.connectivity > 0.6 ? 'warn' : 'bad'}`;
  $('comms').innerHTML =
    kv('Relays flying / needed', 'elastic spine from the GCS', `${st.status.relays_flying ?? 0} / ${st.status.relays_needed ?? 0}`) +
    kv('Packet delivery', `telemetry ${pdr('telemetry')} · image ${pdr('image')}`, pdr('report')) +
    kv('Latency', `p95 ${rep.lat_p95_ms != null ? (rep.lat_p95_ms / 1000).toFixed(2) + ' s' : '–'} · reports end to end`, rep.lat_p50_ms != null ? `${(rep.lat_p50_ms / 1000).toFixed(2)} s` : '–') +
    kv('Connectivity', 'airborne time with a path to the GCS', pct(m.connectivity)) +
    kv('Downtime', `${m.outages} outages · longest ${m.longest_outage_s} s`, `${m.downtime_s} s`) +
    kv('Relay reallocations', `${m.planned_reallocations} planned hot-swaps`, m.relay_reallocations) +
    kv('Recovery time', `mean over ${m.recoveries} disruptions`, m.recovery_mean_s != null ? `${m.recovery_mean_s} s` : '–') +
    kv('Data waiting in the air', 'store-and-forward packets', sl.store_forward) +
    kv('Tether band', `R_COMM ${st.params.r_comm_m} m + deadline reach`, `${st.status.tether_band_m ?? '–'} m`) +
    kv('Canopy measured', 'LiDAR cells known to the GCS', pct(st.status.canopy_known, 0));
  $('roles').innerHTML = (sl.roles || []).slice().reverse().map((r) => `<li>T+${fmtT(r.t)} ${r.text}</li>`).join('') || '<li>none yet</li>';
}
function renderKPIs(st) {
  const m = S.slow?.metrics;
  $('k-found').textContent = `${st.found.length} / ${S.init.n_sites}`;
  $('k-found-sub').textContent = m && st.judge_view ? `judge: ${m.sites_found}/${m.sites_spawned} spawned matched` : `expected ${st.status.expected_spawned ?? '–'} out so far`;
  if (m) {
    $('k-deadline').textContent = `${m.in_deadline}`;
    $('k-lat').textContent = `p50 ${m.detect_to_gcs_p50_s ?? '–'} s · p95 ${m.detect_to_gcs_p95_s ?? '–'} s`;
    const rep = S.slow.net.report; $('k-pdr').textContent = rep?.pdr != null ? `${(rep.pdr * 100).toFixed(1)}%` : '–';
    $('k-conn').textContent = pct(m.connectivity); $('k-down').textContent = `downtime ${m.downtime_s} s`;
    $('k-rec').textContent = m.recovery_mean_s != null ? `${m.recovery_mean_s} s` : '–';
    $('k-realloc').textContent = `${m.relay_reallocations} relay reallocations`;
    $('k-safety').textContent = `${m.collisions} collisions · ${m.geofence_exits} geofence · ${m.out_of_charge} flat battery`;
  }
  $('k-sep').textContent = st.min_sep != null ? `${st.min_sep.toFixed(1)} m` : '–';
}
function renderLog(st) {
  for (const x of st.log) S.log.push(x);
  if (S.log.length > 500) S.log.splice(0, S.log.length - 500);
  if (st.log.length) {
    const key = [...st.log].reverse().find((x) => ['disturbance', 'detection', 'safety', 'energy'].includes(x.cat));
    if (key) $('sysaction').textContent = key.text;
  }
  const rows = S.log.filter((x) => S.logCat === 'all' || x.cat === S.logCat).slice(-150).reverse();
  $('log').innerHTML = rows.map((x) => `<li><time>T+${fmtT(x.t)}</time><span><span class="tag ${x.cat}">${x.cat.toUpperCase()}</span>${x.text}</span></li>`).join('');
  $('log-count').textContent = S.log.length;
}
function syncSliders(st) {
  const p = st.params;
  const set = (id, val, label) => { const el = $(id); if (document.activeElement !== el && S.dragging !== id) el.value = val; $(label.id).textContent = label.text; };
  set('s-ber', p.ber > 0 ? Math.log10(p.ber) : -7, { id: 'v-ber', text: p.ber > 0 ? p.ber.toExponential(1) : '0' });
  $('s-rcomm').max = p.r_comm_ceiling_m;
  set('s-rcomm', p.r_comm_m, { id: 'v-rcomm', text: `${p.r_comm_m.toFixed(0)} m` });
  set('s-rsafe', p.r_safe_m, { id: 'v-rsafe', text: `${p.r_safe_m.toFixed(0)} m` });
  set('s-tmax', p.t_max_battery_s / 60, { id: 'v-tmax', text: `${(p.t_max_battery_s / 60).toFixed(0)} min` });
  $('rcomm-note').textContent = `ceiling ${p.r_comm_ceiling_m} m (organisers' max, S21)`;
}

// ------------------------------------------------------------------ messages
let ws = null;
function send(msg) { if (ws?.readyState === 1) ws.send(JSON.stringify(msg)); }
function toast(text) { const t = $('toast'); t.textContent = text; t.hidden = false; clearTimeout(toast.h); toast.h = setTimeout(() => (t.hidden = true), 2600); }

function onInit(init) {
  S.init = init; S.log = []; S.sel = null; S.st = null;
  clearGroup(G.world); clearGroup(G.gcs); clearGroup(G.drones); drones.clear();
  for (const L of labels.values()) L.el.remove(); labels.clear();
  for (const k of ['slots', 'fp', 'paths', 'sites', 'cands', 'truth', 'zones']) clearGroup(G[k]);
  buildTerrain(init); buildTrees(init); buildGCS(init);
  const sel = $('f-scenario'); sel.innerHTML = init.scenarios.map((s) => `<option ${s === init.scenario ? 'selected' : ''}>${s}</option>`).join('');
  $('f-seed').placeholder = `${init.seed}`;
  scene.fog.far = Math.max(init.extent[1] - init.extent[0], 600) * 3.2;
  setCam('auto'); applyLayers();
  toast(`World ${init.scenario} · seed ${init.seed} · ${init.trees.n.toLocaleString()} trees · params from ${init.params_source.split(/[\\/]/).pop()}`);
}
function onState(st) {
  S.st = st;
  $('clock').textContent = `T+${fmtT(st.t)}`;
  const live = $('live'); live.className = `live ${st.paused ? 'paused' : 'on'}`; $('live-text').textContent = st.paused ? 'PAUSED' : `LIVE ×${st.speed}`;
  $('btn-play').textContent = st.paused ? (st.t > 0 ? '▶ Resume' : '▶ Launch') : '❚❚ Pause';
  document.querySelectorAll('#speeds button').forEach((b) => b.classList.toggle('on', Number(b.dataset.s) === st.speed));
  const ph = phaseOf(st), order = ['launch', 'search', 'rotate', 'final', 'done'];
  document.querySelectorAll('#phases li').forEach((li) => { const i = order.indexOf(li.dataset.p), j = order.indexOf(ph); li.className = i === j ? 'on' : i < j ? 'done' : ''; });
  updateDrones(st); updateSlots(st); updateFootprints(st); updatePaths(st); updateSites(st); updateZones(st);
  renderSwarm(st); renderSel(st); renderMission(st); renderComms(st); renderKPIs(st); renderLog(st); syncSliders(st);
  $('judge').checked = st.judge_view;
}
function onSlow(sl) { S.slow = sl; updateOverlays(sl); $('sitrep').textContent = sl.sitrep.text; }

function connect() {
  ws = new WebSocket(`${location.protocol === 'https:' ? 'wss' : 'ws'}://${location.host}/ws`);
  ws.onmessage = (ev) => {
    const m = JSON.parse(ev.data);
    if (m.type === 'init') onInit(m);
    else if (m.type === 'state' && S.init) onState(m);
    else if (m.type === 'slow' && S.init) onSlow(m);
    else if (m.type === 'ack' && m.error) toast(m.error);
    else if (m.type === 'ack' && m.added) toast(`${m.added} added on the next free pad`);
  };
  ws.onclose = () => { $('live-text').textContent = 'RECONNECTING'; $('live').className = 'live'; setTimeout(connect, 1500); };
}

// ------------------------------------------------------------------ interaction
function select(name) { S.sel = name; if (S.st) { renderSel(S.st); renderSwarm(S.st); } }
const ray = new THREE.Raycaster(), mouse = new THREE.Vector2();
let down = null;
canvas.addEventListener('pointerdown', (e) => { down = { x: e.clientX, y: e.clientY }; });
canvas.addEventListener('pointerup', (e) => {
  if (!down || Math.hypot(e.clientX - down.x, e.clientY - down.y) > 5) { down = null; return; }
  down = null;
  const r = canvas.getBoundingClientRect();
  mouse.set(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1);
  ray.setFromCamera(mouse, camera);
  if (S.mode === 'select') {
    const hits = ray.intersectObjects(G.drones.children, true).filter((h) => h.object.userData.name);
    if (hits.length) select(hits[0].object.userData.name); else select(null);
    return;
  }
  const hit = terrain && ray.intersectObject(terrain)[0];
  if (!hit) return;
  const x = hit.point.x, y = -hit.point.z;
  if (S.mode === 'emergency') { send({ cmd: 'emergency', x, y }); toast(`Emergency reported at (${x.toFixed(0)}, ${y.toFixed(0)})`); }
  if (S.mode === 'interference') { send({ cmd: 'interference', x, y }); toast(`RF interference zone at (${x.toFixed(0)}, ${y.toFixed(0)})`); }
  setMode('select');
});
function setMode(m) {
  if (m === 'uav') { send({ cmd: 'add_uav' }); m = 'select'; }
  S.mode = m;
  document.querySelectorAll('#modes button').forEach((b) => b.classList.toggle('on', b.dataset.mode === m));
  $('mode-hint').textContent = { select: 'Click an aircraft to select it. Drag to orbit, scroll to zoom.',
    emergency: 'Click the terrain where the new emergency was reported. It becomes the top-priority task.',
    interference: 'Click the terrain to open an RF interference zone (adds bit errors to every link touching it).' }[m];
}
document.querySelectorAll('#modes button').forEach((b) => b.addEventListener('click', () => setMode(b.dataset.mode)));
document.querySelectorAll('#cambar button').forEach((b) => b.addEventListener('click', () => { if (b.dataset.cam === 'chase' && !S.sel) { toast('Select an aircraft to chase'); return; } setCam(b.dataset.cam); }));
$('btn-play').addEventListener('click', () => send({ cmd: S.st?.paused ? 'resume' : 'pause' }));
$('speeds').innerHTML = SPEEDS.map((s) => `<button data-s="${s}">×${s}</button>`).join('');
document.querySelectorAll('#speeds button').forEach((b) => b.addEventListener('click', () => send({ cmd: 'speed', value: Number(b.dataset.s) })));
$('runform').addEventListener('submit', (e) => {
  e.preventDefault();
  const num = (id) => ($(id).value === '' ? null : Number($(id).value));
  send({ cmd: 'reset', scenario: $('f-scenario').value, seed: num('f-seed'), fleet: num('f-fleet'),
         params: { R_COMM: num('f-rcomm'), R_SAFE: num('f-rsafe'), T_MAX_BATTERY: num('f-tmax') } });
});
$('ops-min').addEventListener('click', () => $('ops').classList.toggle('min'));
$('sel-frame').addEventListener('click', () => frameDrone(S.sel));
$('sel-fail').addEventListener('click', () => send({ cmd: 'fail_uav', name: S.sel }));
$('sel-radio').addEventListener('click', () => { const d = S.st?.drones.find((x) => x.name === S.sel); send({ cmd: 'radio', name: S.sel, on: !(d?.radio) }); });
$('sel-batt').addEventListener('click', () => send({ cmd: 'battery_fault', name: S.sel, multiplier: 3 }));
$('sel-restore').addEventListener('click', () => send({ cmd: 'restore', name: S.sel }));
document.querySelectorAll('[data-act]').forEach((b) => b.addEventListener('click', () => {
  const a = b.dataset.act;
  const need = () => { if (!S.sel) { toast('Select an aircraft first'); return false; } return true; };
  if (a === 'fail_role') send({ cmd: 'fail_role', role: b.dataset.role });
  else if (a === 'radio_sel') { if (need()) send({ cmd: 'radio', name: S.sel, on: false }); }
  else if (a === 'batt_sel') { if (need()) send({ cmd: 'battery_fault', name: S.sel, multiplier: 3 }); }
  else if (a === 'gcs_outage') { const on = !(S.st && !S.st.gcs_up); send({ cmd: 'gcs_outage', on }); b.textContent = on ? 'Restore GCS' : 'GCS outage'; }
  else if (a === 'wind') { const on = !(S.st && (S.st.wind[0] || S.st.wind[1])); send({ cmd: 'wind', vx: on ? 6 : 0, vy: on ? 3 : 0 }); b.textContent = on ? 'Calm wind' : 'Wind gust'; }
  else if (a === 'clear_interference') send({ cmd: 'clear_interference' });
  else if (a === 'add_uav') send({ cmd: 'add_uav' });
}));
const slider = (id, name, conv) => {
  const el = $(id);
  el.addEventListener('pointerdown', () => (S.dragging = id));
  el.addEventListener('change', () => { S.dragging = null; send({ cmd: 'set_param', name, value: conv(Number(el.value)) }); });
};
slider('s-ber', 'ber', (v) => (v <= -7 ? 0 : Math.pow(10, v)));
slider('s-rcomm', 'r_comm', (v) => v);
slider('s-rsafe', 'r_safe', (v) => v);
slider('s-tmax', 't_max_battery_min', (v) => v);
$('judge').addEventListener('change', (e) => send({ cmd: 'judge_view', on: e.target.checked }));
$('layers-toggle').addEventListener('click', () => { const b = document.querySelector('.layers-body'); b.hidden = !b.hidden; $('layers-toggle').textContent = `${b.hidden ? '▸' : '▾'} Layers`; });
document.querySelectorAll('[data-layer]').forEach((c) => c.addEventListener('change', () => { S.layers[c.dataset.layer] = c.checked; applyLayers(); }));
function applyLayers() {
  G.trees.visible = S.layers.trees; G.links.visible = S.layers.links; G.slots.visible = S.layers.slots;
  G.fp.visible = S.layers.footprints; G.paths.visible = S.layers.paths;
  if (beliefMesh) beliefMesh.visible = S.layers.belief; if (canopyMesh) canopyMesh.visible = S.layers.canopy;
}
document.querySelectorAll('#logfilter button').forEach((b) => b.addEventListener('click', () => {
  S.logCat = b.dataset.cat; document.querySelectorAll('#logfilter button').forEach((x) => x.classList.toggle('on', x === b));
  if (S.st) renderLog({ ...S.st, log: [] });
}));
$('sitrep-dl').addEventListener('click', () => {
  const blob = new Blob([$('sitrep').textContent], { type: 'text/plain' });
  const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = `sitrep_T${Math.round(S.st?.t ?? 0)}.txt`; a.click();
});
window.addEventListener('keydown', (e) => {
  if (e.target.tagName === 'INPUT' || e.target.tagName === 'SELECT') return;
  if (e.code === 'Space') { e.preventDefault(); $('btn-play').click(); }
  if (e.code === 'Escape') { select(null); setMode('select'); }
});

resize();
animate();
connect();
