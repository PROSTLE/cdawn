// C-DAWN Stage 2 operator console. Renders only what the server sends: every number shown, every
// slider bound and every button magnitude comes from the init/state/slow messages (docs/01 M11).
// Scene modules live in ./scene/. ENU (x east, y north, z up) -> three.js (x, z, -y).
import * as THREE from 'three';
import { createStage, w2t, shared, disposeGroup } from './scene/core.js';
import { buildTerrain } from './scene/terrain.js';
import { buildForest, setForestMode } from './scene/forest.js';
import { buildFuelForest } from './scene/fuel.js';
import { buildOrganiserWorld, buildGcsSite, theirScene, updateReportedProps } from './scene/organiser.js';
import { makeAircraft, animateAircraft, GLYPH, loadIris } from './scene/aircraft.js';
import { Director, SHOTS } from './scene/director.js';
import { createMap } from './scene/map2d.js';
import { flyingRoutes, isUp } from './scene/links.js';
import { trackAway, attention, droneText, dronePrio, badgeText, downText, downGroupText, groupDown, DOWN_PRIO, shortName, resting, PAD_STATES, siteText, siteLate, siteParts, siteKey, SITE_ICON, PIN_BODY, PIN_MARK } from './scene/labels.js';

const $ = (id) => document.getElementById(id);
// One source for role colours: the scene uses the hex, the CSS variables are set from it below.
const ROLE_COLOR = { SCT: 0x4aa8ff, EXC: 0x4aa8ff, RLY: 0x19e3c2, CNF: 0x9cc9ff, MUL: 0x8fa3b8, RTN: 0xa7b3c2, PAD: 0x7d8da1,
                     IDL: 0xa7b3c2, RSV: 0x7d8da1, FAIL: 0xff5a52 };
const ROLE_NAME = { SCT: 'line search', EXC: 'outer search', RLY: 'link relay', CNF: 'confirming', MUL: 'data mule', RTN: 'returning',
                    PAD: 'on pad', IDL: 'idle', RSV: 'spare', FAIL: 'off' };
const LEGEND = [['RLY', 'Link relay'], ['SCT', 'Line search'], ['RTN', 'Returning / pad'], ['FAIL', 'Switched off']];
const SPEEDS = [1, 2, 5, 10, 20, 40];                 // UI choice: simulation-speed buttons
const hex = (n) => `#${n.toString(16).padStart(6, '0')}`;
for (const [k, v] of Object.entries(ROLE_COLOR)) document.documentElement.style.setProperty(`--role-${k}`, hex(v));

const S = { init: null, st: null, slow: null, sel: null, mode: 'select', cam: 'auto', logCat: 'all', log: [],
            layers: { belief: false, canopy: false, contours: true, shadows: true, links: true, slots: true, footprints: true,
                      paths: true, trails: true, track: true, labels: true },
            forest: 'full', dragging: null, labelMode: 'compact', away: new Map(), hover: null };
try { const m = localStorage.getItem('cdawn.labelmode'); if (['compact', 'full', 'none'].includes(m)) S.labelMode = m; } catch { /* storage blocked: default */ }

const fmtT = (t) => { t = Math.max(0, t); const m = Math.floor(t / 60), s = Math.floor(t % 60); return `${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}`; };
const pct = (v, d = 1) => (v == null ? '–' : `${(v * 100).toFixed(d)}%`);
const dec = (b64, Type) => { const bin = atob(b64); const buf = new Uint8Array(bin.length); for (let i = 0; i < bin.length; i++) buf[i] = bin.charCodeAt(i); return new Type(buf.buffer); };
const uavName = shortName;                     // UAV-15 in either simulator; the full name in the tooltips
// a world's file name in words for the header; the file name stays in the tooltip
const worldName = (sc) => { const m = /^uavsim_forest_(\d+)$/.exec(sc); return m ? `Forest rescue · ${m[1]} × ${m[1]} m` : sc.replace(/_/g, ' '); };
const num = (v, d = 0) => Number(v).toFixed(d);

// ------------------------------------------------------------------ stage
const canvas = $('scene'), viewport = $('viewport');
const stage = createStage(canvas, viewport);
const { scene, camera, controls, renderer } = stage;
controls.addEventListener('start', () => { if (S.cam !== 'follow') setCam('free'); });
const director = new Director(camera, (x, y) => groundAt(x, y));
director.onChange = () => renderFollowBar();
new ResizeObserver(() => {                                       // the page's own views are fitted to the new shape (07 D271)
  stage.resize(); if (S.init && ['auto', 'overview', 'orbit', 'top'].includes(S.cam)) setCam(S.cam);
}).observe(viewport);

const G = {};
for (const k of ['world', 'trees', 'gcs', 'drones', 'links', 'slots', 'fp', 'paths', 'sites', 'siteRings', 'cands', 'zones', 'truth', 'props'])
  scene.add(G[k] = new THREE.Group());
const labelLayer = document.createElement('div');
labelLayer.style.cssText = 'position:absolute;inset:0;pointer-events:none;overflow:hidden;z-index:1'; labelLayer.className = 'labels3d';
viewport.appendChild(labelLayer);

let LOOK = null; const propsDrawn = new Map();   // 08 U18: their look; their site objects at our reports
let T = null, F = null, padPitch = Infinity, groundAt = () => 0, beliefTex = null, knownTex = null, canopyTop = 0, gcsNode = new THREE.Vector3();
const fleet = new Map();      // name -> aircraft glyph
const labels = new Map();     // key -> {el, pos, alive}
const map = createMap(viewport, { S, fleet, dec, uavName, roleColor: (r) => hex(ROLE_COLOR[r] ?? ROLE_COLOR.IDL),
  siteColor: (f) => hex(siteCol(f, S.init.deadline_s, S.st?.t ?? 0)), onSite: (f) => openReport(siteKey(f)), onSelect: (n) => select(n), onPlace: (x, y) => placeAt(x, y) });

// ------------------------------------------------------------------ world construction
function buildGCS(init) {
  disposeGroup(G.gcs);
  const [gx, gy] = init.gcs, gz = groundAt(gx, gy), mastH = init.gcs_antenna_m, pr = init.pad_radius;
  // the mast stands at the GCS pose from the manifest and is as tall as the configured antenna: links end here
  const steel = new THREE.MeshLambertMaterial({ color: 0xaeb8c4 }), dark = new THREE.MeshLambertMaterial({ color: 0x27313c });
  const mast = new THREE.Mesh(new THREE.CylinderGeometry(0.09, 0.16, mastH, 8), steel); mast.position.copy(w2t(gx, gy, gz + mastH / 2)); mast.castShadow = true;
  const tip = new THREE.Mesh(new THREE.SphereGeometry(0.28, 12, 8), new THREE.MeshBasicMaterial({ color: 0xff5a52 })); tip.position.copy(w2t(gx, gy, gz + mastH));
  gcsNode = w2t(gx, gy, gz + mastH);
  G.gcs.add(mast, tip);
  for (const f of [0.55, 0.8]) { const y = new THREE.Mesh(new THREE.BoxGeometry(0.06, 0.06, 1.5), steel); y.position.copy(w2t(gx, gy, gz + mastH * f)); G.gcs.add(y); }
  addLabel('gcs', 'GCS', w2t(gx, gy, gz + mastH + 4), 'site', null, 3);
  const site = buildGcsSite(init, groundAt);               // 07 D267: their apron, pads, shelter, mast and windsock instead
  if (site) { G.gcs.add(site); return; }
  // operations shelter beside the apron, clear of every pad (appearance only)
  const side = init.apron_r * 0.2, sx = gx - init.apron_r * 0.78;
  const hut = new THREE.Mesh(new THREE.BoxGeometry(side * 1.6, side * 0.55, side), new THREE.MeshLambertMaterial({ color: 0xdfe5ea }));
  hut.position.copy(w2t(sx, gy, groundAt(sx, gy) + side * 0.275)); hut.castShadow = hut.receiveShadow = true;
  const roof = new THREE.Mesh(new THREE.BoxGeometry(side * 1.7, side * 0.07, side * 1.1), new THREE.MeshLambertMaterial({ color: 0x8b98a6 })); roof.position.copy(w2t(sx, gy, groundAt(sx, gy) + side * 0.585)); roof.castShadow = true;
  G.gcs.add(hut, roof);
  const padMat = new THREE.MeshLambertMaterial({ color: 0x3a444f }), ringMat = new THREE.MeshBasicMaterial({ color: 0xf2f5f8 });
  const padGeo = new THREE.CylinderGeometry(pr, pr, 0.12, 24), ringGeo = new THREE.RingGeometry(pr * 0.72, pr * 0.9, 28);
  for (const p of init.pads) {
    const z = groundAt(p[0], p[1]);
    const pad = new THREE.Mesh(padGeo, padMat); pad.position.copy(w2t(p[0], p[1], z + 0.06)); pad.receiveShadow = true;
    const ring = new THREE.Mesh(ringGeo, ringMat); ring.rotation.x = -Math.PI / 2; ring.position.copy(w2t(p[0], p[1], z + 0.13));
    G.gcs.add(pad, ring);
  }
}

// ------------------------------------------------------------------ labels
function addLabel(key, text, pos, cls = '', color = null, prio = 5) {
  let L = labels.get(key);
  if (!L) { const el = document.createElement('div'); labelLayer.appendChild(el); L = { el, pos: new THREE.Vector3() }; labels.set(key, L); }
  if (L.text !== text || L.cls !== cls) { L.el.className = `label3d ${cls}`; L.el.textContent = text; L.text = text; L.cls = cls; L.w = 0; }
  if (color) L.el.style.setProperty('--c', color);
  L.key = key; L.pos.copy(pos); L.alive = true; L.prio = prio; return L;
}
function sweepLabels(prefix) { for (const [k, L] of labels) if (k.startsWith(prefix) && !L.alive) { L.el.remove(); labels.delete(k); } }
function markLabels(prefix) { for (const [k, L] of labels) if (k.startsWith(prefix)) L.alive = false; }
const _v = new THREE.Vector3();
// Every label sits right above what it names and never moves on its own (labels that dodged each other looked
// glitchy); where two overlap, the more important is on top (z-index from its priority: 0 most important).
const downEls = [];   // chips shared by down drones whose own chips would overlap (labels.js groupDown)
function drawLabels() {
  const w = viewport.clientWidth, h = viewport.clientHeight, down = [];
  for (const L of labels.values()) {
    _v.copy(L.pos).project(camera);
    if (S.labelMode === 'none' || !(_v.z < 1 && Math.abs(_v.x) < 1.05 && Math.abs(_v.y) < 1.05)) { L.el.style.display = 'none'; continue; }
    if (!L.w) { L.el.style.display = ''; L.w = L.el.offsetWidth; L.h = L.el.offsetHeight; }
    const x = (_v.x * 0.5 + 0.5) * w, y = (-_v.y * 0.5 + 0.5) * h;
    L.el.style.display = ''; L.el.style.zIndex = String(10 - L.prio);
    L.el.style.left = `${x - L.w / 2}px`; L.el.style.top = `${y - (L.cls.startsWith('badge') ? L.h + 4 : L.cls.startsWith('pin') ? L.h : L.h * 1.5)}px`;
    if (L.cls === 'badge down') down.push({ L, x, y, num: L.num });
  }
  let i = 0;
  for (const g of groupDown(down)) {
    if (g.items.length < 2) continue;
    for (const it of g.items) it.L.el.style.display = 'none';
    let el = downEls[i];
    if (!el) { el = document.createElement('div'); el.className = 'label3d badge down group'; labelLayer.appendChild(el); downEls[i] = el; }
    const t = downGroupText(g.items.map((it) => it.num));
    el.style.display = '';
    if (el.textContent !== t) { el.textContent = t; el.w = 0; }
    if (!el.w) { el.w = el.offsetWidth; el.h = el.offsetHeight; }
    el.style.zIndex = String(10 - DOWN_PRIO); el.style.left = `${g.x - el.w / 2}px`; el.style.top = `${g.y - el.h - 4}px`;
    i++;
  }
  for (; i < downEls.length; i++) downEls[i].style.display = 'none';
}

// ------------------------------------------------------------------ dynamic layers
const MAX_LINKS = 900;
const linkGeo = new THREE.BufferGeometry();
linkGeo.setAttribute('position', new THREE.BufferAttribute(new Float32Array(MAX_LINKS * 6), 3));
linkGeo.setAttribute('color', new THREE.BufferAttribute(new Float32Array(MAX_LINKS * 6), 3));
const linkLines = new THREE.LineSegments(linkGeo, new THREE.LineBasicMaterial({ vertexColors: true, transparent: true, opacity: 0.95, fog: false }));
linkLines.frustumCulled = false; G.links.add(linkLines);
// 07 D269: the links on the route to the GCS (the relay line) are drawn as tubes whose width follows the camera distance,
// so the line reads from the overview; a WebGL line is one pixel wide whatever the zoom
const MAX_ROUTE = 160, ROUTE_W = 0.0016;
const routeTubes = new THREE.InstancedMesh(new THREE.CylinderGeometry(1, 1, 1, 6, 1, true),
  new THREE.MeshBasicMaterial({ transparent: true, opacity: 0.9, depthTest: false, fog: false, toneMapped: false }), MAX_ROUTE);
routeTubes.frustumCulled = false; routeTubes.renderOrder = 6; routeTubes.count = 0; G.links.add(routeTubes);
const _up = new THREE.Vector3(0, 1, 0), _dir = new THREE.Vector3(), _mid = new THREE.Vector3(), _q = new THREE.Quaternion(), _sc = new THREE.Vector3(), _m4 = new THREE.Matrix4();
const LINK_OK = new THREE.Color(0xe6edf3),        // a healthy link is neutral; colour only for weak / failing (07 D174)
      LINK_WARN = new THREE.Color(0xffc53d), LINK_BAD = new THREE.Color(0xff5a52);

function nodePos(name) { if (name === 'GCS') return gcsNode; const A = fleet.get(name); return A ? A.root.position : null; }
function updateLinks(st) {
  const P = linkGeo.attributes.position.array, C = linkGeo.attributes.color.array;
  let n = 0, tubes = 0;
  const bright = flyingRoutes(st);
  for (const [i, [a, b, pdr]] of st.links.entries()) {
    const route = bright[i];
    if (n >= MAX_LINKS) break;
    const pa = nodePos(a), pb = nodePos(b); if (!pa || !pb) continue;
    P.set([pa.x, pa.y, pa.z, pb.x, pb.y, pb.z], n * 6);
    const c = pdr > 0.95 ? LINK_OK : pdr > 0.8 ? LINK_WARN : LINK_BAD, k = route ? 1 : 0.38;      // routes of flying drones bright, the rest dim
    C.set([c.r * k, c.g * k, c.b * k, c.r * k, c.g * k, c.b * k], n * 6);
    n++;
    if (!route || tubes >= MAX_ROUTE) continue;
    _dir.copy(pb).sub(pa); const len = _dir.length(); if (len < 0.5) continue;
    _mid.copy(pa).add(pb).multiplyScalar(0.5); const c0 = camera.position, w = Math.max(Math.min(c0.distanceTo(_mid), c0.distanceTo(pa), c0.distanceTo(pb)) * ROUTE_W, 0.08);   // the nearest of the three: no thick end close to the camera
    _m4.compose(_mid, _q.setFromUnitVectors(_up, _dir.divideScalar(len)), _sc.set(w, len, w));
    routeTubes.setMatrixAt(tubes, _m4); routeTubes.setColorAt(tubes, c); tubes++;
  }
  routeTubes.count = tubes; routeTubes.instanceMatrix.needsUpdate = true; if (routeTubes.instanceColor) routeTubes.instanceColor.needsUpdate = true;
  linkGeo.setDrawRange(0, n * 2);
  linkGeo.attributes.position.needsUpdate = true; linkGeo.attributes.color.needsUpdate = true;
}

function pooled(group, make) {
  let i = 0;
  return { next() { let o = group.children[i]; if (!o) { o = make(); group.add(o); } o.visible = true; i++; return o; },
           done() { for (let k = i; k < group.children.length; k++) group.children[k].visible = false; } };
}
/** Write points into a pooled line's fixed-capacity position buffer (grown only when needed). */
function setPts(line, pts) {
  let a = line.geometry.attributes.position;
  if (!a || a.count < pts.length) { a = new THREE.BufferAttribute(new Float32Array(Math.max(pts.length, 16) * 3), 3); line.geometry.setAttribute('position', a); }
  for (let i = 0; i < a.count; i++) { const p = pts[Math.min(i, pts.length - 1)]; a.setXYZ(i, p.x, p.y, p.z); }
  a.needsUpdate = true; line.geometry.setDrawRange(0, pts.length);
}
const hud = (m) => { m.depthTest = false; m.transparent = true; return m; };       // drawn over the canopy, like a map overlay
const unitRing = new THREE.RingGeometry(0.86, 1, 40), unitTorus = new THREE.TorusGeometry(1, 0.1, 6, 28);

function updateSlots(st) {
  const r = S.init.belief_grid.cell * 0.6;
  const pool = pooled(G.slots, () => { const m = new THREE.Mesh(unitRing, hud(new THREE.MeshBasicMaterial({ color: ROLE_COLOR.RLY, opacity: 0.85, side: THREE.DoubleSide }))); m.rotation.x = -Math.PI / 2; m.renderOrder = 5; return m; });
  for (const [x, y] of st.slots) { const m = pool.next(); m.scale.setScalar(r); m.position.copy(w2t(x, y, groundAt(x, y) + canopyTop)); }
  pool.done();
}
const fpFill = new THREE.Group(); scene.add(fpFill);          // its own group: G.fp's pool indexes its children
function updateFootprints(st) {
  const cam = S.init.camera;
  const pool = pooled(G.fp, () => { const l = new THREE.LineLoop(new THREE.BufferGeometry(), hud(new THREE.LineBasicMaterial({ color: 0xffffff, opacity: 0.75 }))); l.renderOrder = 5; l.frustumCulled = false; return l; });
  const fill = pooled(fpFill, () => { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(12), 3)); g.setIndex([0, 1, 2, 0, 2, 3]);
    const m = new THREE.Mesh(g, hud(new THREE.MeshBasicMaterial({ opacity: 0.16, side: THREE.DoubleSide, fog: false, toneMapped: false }))); m.renderOrder = 4; m.frustumCulled = false; return m; });
  for (const d of st.drones) {
    if (!['SCT', 'EXC', 'CNF', 'MUL'].includes(d.role) || d.agl <= 0 || d.status !== 'ok' || d.state === 'PAD_READY' || d.state === 'CHARGING') continue;
    const w = cam.w * d.agl / cam.fx / 2, l = cam.h * d.agl / cam.fx / 2, yaw = d.yaw ?? 0, c = Math.cos(yaw), s = Math.sin(yaw);
    const pts = [[l, w], [l, -w], [-l, -w], [-l, w]].map(([a, b]) => { const x = d.pos[0] + a * c - b * s, y = d.pos[1] + a * s + b * c; return w2t(x, y, groundAt(x, y) + 0.6); });
    const o = pool.next(); setPts(o, pts); o.material.color.setHex(ROLE_COLOR[d.role]);
    const f = fill.next(), q = f.geometry.attributes.position; pts.forEach((p, i) => q.setXYZ(i, p.x, p.y, p.z)); q.needsUpdate = true;   // what the camera sees now
    f.material.color.setHex(ROLE_COLOR[d.role]);
  }
  pool.done(); fill.done();
}
function updatePaths(st) {
  const pool = pooled(G.paths, () => { const l = new THREE.Line(new THREE.BufferGeometry(), hud(new THREE.LineDashedMaterial({ color: 0xffffff, dashSize: 5, gapSize: 4, opacity: 0.7 }))); l.renderOrder = 5; l.frustumCulled = false; return l; });
  for (const d of st.drones) {
    if (!d.waypoints || !d.waypoints.length) continue;
    if (S.sel && S.sel !== d.name) continue;
    const pts = [w2t(d.pos[0], d.pos[1], d.pos[2]), ...d.waypoints.map(([x, y]) => w2t(x, y, groundAt(x, y) + d.agl))];
    const o = pool.next(); setPts(o, pts); o.computeLineDistances(); o.material.color.setHex(ROLE_COLOR[d.role] ?? 0xffffff);
  }
  pool.done();
}
const beamGeo = new THREE.CylinderGeometry(1, 1, 1, 12, 1, true);
// green: id + image inside the deadline; amber: late; grey: type-only (no marker id decoded). One source for 3D and map.
// green: found, report and image in (a late one too: only its time is amber); white: image on its way inside the
// deadline; amber: image still missing after it; grey: no marker id decoded
const siteCol = (f, deadline, t) => (f.marker_id == null || f.marker_id < 0 ? 0xa7b3c2 : f.img_lat != null ? 0x3fcf8e : siteLate(f, deadline, t) ? 0xffc53d : 0xe6edf3);
function updateSites(st) {
  markLabels('s:'); markLabels('t:');
  const cell = S.init.belief_grid.cell, beamH = canopyTop + cell * 2, deadline = S.init.deadline_s;
  const pool = pooled(G.sites, () => new THREE.Mesh(beamGeo, new THREE.MeshBasicMaterial({ color: 0x3fcf8e, transparent: true, opacity: 0.8, depthWrite: false, side: THREE.DoubleSide })));
  // a target on the ground where the site is (drawn over the canopy, like a map pin), the beam rising from it to the label
  const rings = pooled(G.siteRings, () => {
    const g = new THREE.Group(), mat = () => hud(new THREE.MeshBasicMaterial({ color: 0x3fcf8e, side: THREE.DoubleSide }));
    const ring = new THREE.Mesh(unitRing, mat()), dot = new THREE.Mesh(new THREE.CircleGeometry(0.28, 20), mat());
    for (const m of [ring, dot]) { m.rotation.x = -Math.PI / 2; m.renderOrder = 6; g.add(m); }
    return g;
  });
  const rr = Math.max(cell * 0.45, 3);
  for (const f of st.found) {
    const [x, y] = f.xy, z = groundAt(x, y), m = pool.next(), r = rings.next();
    const col = siteCol(f, deadline, st.t);
    const plate = LOOK?.plate?.ids.includes(f.marker_id), lift = plate ? LOOK.plate.size_m[0] : 0;   // 07 D267: clear of their plate
    m.scale.set(cell * 0.05, beamH - lift, cell * 0.05); m.position.copy(w2t(x, y, z + (beamH + lift) / 2)); m.material.color.setHex(col);
    r.position.copy(w2t(x, y, z + 0.4)); r.scale.setScalar(rr); for (const c of r.children) c.material.color.setHex(col);
    r.children[1].visible = !plate;                // 07 D267: the plate itself shows there
    const p = siteParts(f, deadline, st.t), text = siteText(f, deadline, st.t);
    const L = addLabel(`s:${siteKey(f)}`, text, w2t(x, y, z + beamH), `pin ${p.state}`, hex(col), p.state === 'late' || p.state === 'missing' ? 2 : 3);
    if (L.html !== text) {                     // a pin with a mark; name, type and time in a tag on hover
      L.el.innerHTML = `<svg class="pinsvg" viewBox="0 0 24 30" aria-hidden="true"><path class="pb" d="${PIN_BODY}"/><path class="pm" d="${PIN_MARK[p.state]}"/></svg>`
        + (p.state === 'late' ? '<b class="pindot"></b>' : '')
        + `<span class="tip"><svg viewBox="0 0 16 16" aria-hidden="true"><path d="${SITE_ICON[p.icon]}"/></svg>${p.name}${p.check ? ' <em>✓</em>' : ''}${p.late ? ` <i>· ${p.late}</i>` : ''}</span>`;
      L.el.dataset.site = siteKey(f); L.el.setAttribute('aria-label', `${text}. Open its report`); L.html = text; L.w = 0;
    }
  }
  pool.done(); rings.done();
  const cp = pooled(G.cands, () => { const m = new THREE.Mesh(unitTorus, hud(new THREE.MeshBasicMaterial({ color: 0xff8a3d, opacity: 0.95 }))); m.rotation.x = Math.PI / 2; m.renderOrder = 6; return m; });
  const pulse = 1 + 0.22 * Math.sin(performance.now() / 250);
  for (const [x, y] of st.candidates) { const m = cp.next(); m.scale.setScalar(cell * 0.45 * pulse); m.position.copy(w2t(x, y, groundAt(x, y) + 1)); }
  cp.done();
  // judge view: ground truth, always labelled as such
  const tp = pooled(G.truth, () => new THREE.Mesh(new THREE.ConeGeometry(0.4, 1, 4), new THREE.MeshBasicMaterial({ color: 0x8b5cf6, transparent: true, opacity: 0.6, depthWrite: false })));
  if (st.truth) for (const s of st.truth) {
    const [x, y] = s.xy, z = groundAt(x, y), m = tp.next(), hgt = cell * 0.9;
    m.scale.setScalar(hgt); m.position.copy(w2t(x, y, z + hgt / 2)); m.rotation.x = Math.PI; m.material.opacity = s.spawned ? 0.8 : 0.22;
    addLabel(`t:${s.id}`, `TRUTH ${s.id >= 0 ? 'M' + s.id : 'EMG'} ${s.type}${s.under ? ' (under canopy)' : ''} · ${s.spawned ? 'out' : 'at ' + fmtT(s.appear)}`, w2t(x, y, z + hgt + 3), 'truth', null, 4);
  }
  tp.done();
  sweepLabels('s:'); sweepLabels('t:');
}
function updateZones(st) {
  const pool = pooled(G.zones, () => new THREE.Mesh(new THREE.SphereGeometry(1, 36, 18, 0, Math.PI * 2, 0, Math.PI / 2), new THREE.MeshBasicMaterial({ color: 0xff5a52, transparent: true, opacity: 0.2, depthWrite: false, side: THREE.DoubleSide })));
  const beat = 0.5 + 0.5 * Math.sin(performance.now() / 300), cell = S.init.belief_grid.cell;
  // open: a pulsing red dome; covered (07 D250): a still green one, the map's tick and the log say when and by whom
  for (const e of st.emergencies) {
    const m = pool.next(), done = e.covered_t != null;
    m.material.color.setHex(done ? 0x3fcf8e : 0xff5a52); m.material.opacity = done ? 0.22 : 0.2 + 0.15 * beat;
    m.scale.setScalar(cell * (done ? 1.2 : 1.2 + 0.4 * beat)); m.position.copy(w2t(e.x, e.y, groundAt(e.x, e.y)));
  }
  pool.done();
}
function updateDrones(st) {
  markLabels('d:');
  const seen = new Set();
  for (const d of st.drones) {
    seen.add(d.name);
    let A = fleet.get(d.name); if (!A) fleet.set(d.name, (A = makeAircraft(d.name, G.drones)));
    A.target = w2t(d.pos[0], d.pos[1], d.pos[2]);
    if (!A.placed) { A.root.position.copy(A.target); A.placed = true; }
    if (d.yaw != null) A.yaw = d.yaw;
    const col = ROLE_COLOR[d.role] ?? ROLE_COLOR.IDL;
    A.setColor(col);
    A.spin = d.status !== 'ok' || d.state === 'PAD_READY' || d.state === 'CHARGING' ? 0 : 1;
    A.halo.visible = S.sel === d.name;
    A.data = d; A.parked = PAD_STATES.includes(d.state);
    if (resting(d) && S.sel !== d.name && S.hover !== d.name) { A.label = null; continue; }   // on a pad or landed out
    if (S.labelMode === 'none') { A.label = null; continue; }
    const why = S.labelMode === 'compact' ? attention(d, st, S) : null, bad = d.status !== 'ok' ? 'bad' : '';
    let L;
    if (S.labelMode === 'full') L = addLabel(`d:${d.name}`, droneText(d, st, uavName(d.name), 'full', S.away), A.root.position, bad, hex(col), d.role === 'RLY' ? 4 : 5);
    else if (why === 'down') { L = addLabel(`d:${d.name}`, downText(d.name), A.root.position, 'badge down', hex(col), DOWN_PRIO); L.num = badgeText(d.name); }
    else if (why) L = addLabel(`d:${d.name}`, droneText(d, st, uavName(d.name), 'compact', S.away), A.root.position, bad, hex(col), dronePrio(why));
    else L = addLabel(`d:${d.name}`, badgeText(d.name), A.root.position, d.connected === false ? 'badge away' : 'badge', hex(col), 6);
    A.label = L;
  }
  for (const [n, A] of fleet) if (!seen.has(n)) { A.dispose(); fleet.delete(n); }
  sweepLabels('d:');
}

// ------------------------------------------------------------------ overlays (slow)
function updateOverlays(slow) {
  if (!beliefTex || !slow.belief) return;              // uavsim: the GCS's belief map is not logged
  const bg = S.init.belief_grid, b = dec(slow.belief, Uint8Array), k = dec(slow.known, Uint8Array);
  const B = beliefTex.image.data, K = knownTex.image.data;
  // rho = belief relative to what a never-searched cell holds now (slow.belief_ref). rho < 1: site mass
  // ruled out by sensing -> pale veil that fades as births refill it; rho > 1: raised (emergency) -> hot.
  const scale = slow.belief_ref > 0 ? slow.belief_max / slow.belief_ref / 255 : 0;
  for (let i = 0; i < bg.nx; i++) for (let j = 0; j < bg.ny; j++) {
    const rho = b[i * bg.ny + j] * scale, o = (j * bg.nx + i) * 4;
    if (rho <= 1) { B[o] = 70; B[o + 1] = 170; B[o + 2] = 255; B[o + 3] = Math.round((1 - rho) * 56); }
    else { const h = Math.min((rho - 1) / 4, 1); B[o] = 255; B[o + 1] = Math.round(190 - 130 * h); B[o + 2] = Math.round(60 - 30 * h); B[o + 3] = Math.round(Math.pow(h, 0.6) * 200); }
    K[o] = 60; K[o + 1] = 214; K[o + 2] = 232; K[o + 3] = k[i * bg.ny + j] ? 95 : 0;
  }
  beliefTex.needsUpdate = true; knownTex.needsUpdate = true;
}

// ------------------------------------------------------------------ camera
function worldFrame() {
  const [x0, x1, y0, y1] = S.init.extent, g = S.init.gcs, xa = Math.min(x0, g[0]);
  const cx = (xa + x1) / 2, cy = (y0 + y1) / 2;
  return { cx, cy, size: Math.max(x1 - xa, y1 - y0), cz: groundAt(cx, cy) };
}
/** Smallest camera distance along `dir` from `target` at which every point is inside the view, with a margin. */
function fitDistance(target, dir, pts) {
  const v = new THREE.Vector3(); let lo = 5, hi = 50000;
  for (let k = 0; k < 40; k++) {
    const d = (lo + hi) / 2;
    camera.position.copy(target).addScaledVector(dir, d); camera.lookAt(target); camera.updateMatrixWorld();
    const fits = pts.every((p) => {
      if (v.copy(p).applyMatrix4(camera.matrixWorldInverse).z >= 0) return false;            // behind the camera
      v.copy(p).project(camera); return Math.abs(v.x) <= 0.92 && Math.abs(v.y) <= 0.88;
    });
    if (fits) hi = d; else lo = d;
  }
  return hi;
}
// Auto sways this far either side of the view from the GCS side, slowly, so the world fills the frame all the time
const AUTO_SWAY = 0.2, AUTO_SPEED = 0.22, VIEW_TURN = 0.55;       // rad
let swayMid = 0;
function swayStep() {
  if (S.cam !== 'auto') return;
  let d = controls.getAzimuthalAngle() - swayMid; d = Math.atan2(Math.sin(d), Math.cos(d));
  if (Math.abs(d) > AUTO_SWAY) controls.autoRotateSpeed = Math.sign(d) * AUTO_SPEED;   // a positive speed lowers the angle
}
function setCam(mode) {
  if (mode === 'follow') {
    const A = fleet.get(S.sel) ?? director.nextSubject(fleet);
    if (!A) { toast('No aircraft is airborne to follow yet'); return; }
    if (S.sel !== A.name) select(A.name);
    director.follow(A);
  } else if (director.active) {
    controls.target.copy(director.look); director.stop();          // keep the current view, give it back to the mouse
  }
  S.cam = mode; controls.enabled = mode !== 'follow';
  document.querySelectorAll('#cambar button').forEach((b) => b.classList.toggle('on', b.dataset.cam === mode));
  renderFollowBar();
  controls.autoRotate = mode === 'orbit' || mode === 'auto'; controls.autoRotateSpeed = mode === 'auto' ? AUTO_SPEED : 0.9;
  if (!S.init) return;
  const { cx, cy, cz, size } = worldFrame();
  if (mode === 'overview' || mode === 'auto' || mode === 'orbit') {
    // look down from the GCS side, turned a little so the line is seen along its length, as close as keeps the whole
    // area and the GCS in view; orbit is fitted to the circle they sweep and auto to both ends of its sway
    const target = w2t(cx, cy, cz), g = S.init.gcs, at = Math.atan2(g[1] - cy, g[0] - cx) + VIEW_TURN;
    const elev = Math.min(Math.max(0.85 / camera.aspect, 0.42), 0.95);             // tan of the angle down: a wide view looks lower
    const dirAt = (a) => w2t(Math.cos(a), Math.sin(a), elev).normalize(), dir = dirAt(at);
    const [x0, x1, y0, y1] = S.init.extent, [gx, gy] = S.init.gcs;
    let pts = [[x0, y0], [x1, y0], [x0, y1], [x1, y1], [gx, gy]];
    if (mode === 'orbit') {
      const r = Math.max(...pts.map(([x, y]) => Math.hypot(x - cx, y - cy)));
      pts = Array.from({ length: 24 }, (_, k) => [cx + r * Math.cos(k * Math.PI / 12), cy + r * Math.sin(k * Math.PI / 12)]);
    }
    controls.target.copy(target);
    const P = pts.map(([x, y]) => w2t(x, y, groundAt(x, y)));
    // near ground looks bigger than far ground, so the closest fit aims a little off the middle: try a few aims and keep the closest
    const turns = mode === 'auto' ? [-AUTO_SWAY, 0, AUTO_SWAY] : [0], mid = target.clone(); let d = Infinity;
    for (let k = mode === 'orbit' ? 0 : -8; k <= (mode === 'orbit' ? 0 : 8); k++) {
      const aim = mid.clone().addScaledVector(w2t(Math.cos(at), Math.sin(at), 0), k * 0.03 * size);
      const dk = Math.max(...turns.map((s) => fitDistance(aim, dirAt(at + s), P)));       // moves the camera itself: set it after
      if (dk < d) { d = dk; target.copy(aim); }
    }
    controls.target.copy(target);
    camera.position.copy(target).addScaledVector(dir, d); swayMid = Math.atan2(dir.x, dir.z);
  } else if (mode === 'top') {
    controls.target.copy(w2t(cx, cy, cz)); camera.position.copy(w2t(cx, cy - size * 0.002, cz + size * 1.12));
  }
}
function frameDrone(name) {
  const A = fleet.get(name); if (!A) return;
  const span = canopyTop + S.init.belief_grid.cell * 6;
  controls.target.copy(A.root.position);
  camera.position.copy(A.root.position).add(new THREE.Vector3(-span, span * 0.75, span));
  setCam('free');
}

// ------------------------------------------------------------------ follow camera (docs/08 §5)
function renderFollowBar() {
  const bar = $('followbar'); if (!bar) return;
  bar.hidden = !director.active;
  bar.querySelectorAll('[data-shot]').forEach((b) => b.classList.toggle('on', b.dataset.shot === director.shot));
  $('follow-auto').classList.toggle('on', director.auto);
  $('follow-cinema').classList.toggle('on', document.body.classList.contains('cinema'));
}
function renderCaption(st) {
  const cap = $('lower3'), A = director.subject, d = A && st.drones.find((x) => x.name === A.name);
  cap.hidden = !(d && document.body.classList.contains('cinema')); if (cap.hidden) return;
  $('l3-name').textContent = uavName(d.name); $('l3-role').textContent = ROLE_NAME[d.role] ?? d.role;
  $('l3-role').style.color = hex(ROLE_COLOR[d.role] ?? ROLE_COLOR.IDL);
  $('l3-meta').textContent = `${(d.agl ?? 0).toFixed(0)} m above ground · ${Math.round((d.batt ?? 0) * 100)}% battery · ${d.speed ?? '–'} m/s${d.task ? ' · ' + d.task : ''} · ${SHOTS[director.shot].label.toLowerCase()} shot`;
}
function followStep(step) { const A = director.nextSubject(fleet, step); if (A) { select(A.name); director.follow(A); director.cut = true; } }
function setCinema(on) { document.body.classList.toggle('cinema', on); stage.resize(); applyLayers(); renderFollowBar(); if (S.st) renderCaption(S.st); }
let nFoundSeen = 0;
function directorEvents(st) {            // the auto director cuts to whoever just reported a site, or away from a lost aircraft
  if (st.found.length > nFoundSeen && director.active) { const A = fleet.get(st.found[st.found.length - 1].drone); if (A) { director.cutTo(A, 'orbit'); if (director.subject === A) S.sel = A.name; } }
  nFoundSeen = st.found.length;
  if (director.active && !fleet.has(director.subject.name)) setCam('overview');
}

// ------------------------------------------------------------------ animation loop
let tPrev = performance.now();
function animate() {
  requestAnimationFrame(animate);
  const now = performance.now(), rawDt = (now - tPrev) / 1000, dt = Math.min(rawDt, 0.1); tPrev = now;
  shared.uTime.value += dt;
  const ease = 1 - Math.exp(-dt * 8), opts = { trails: S.layers.trails, track: S.layers.track, padPitch };
  for (const A of fleet.values()) { animateAircraft(A, dt, ease, camera, groundAt, opts); if (A.label) A.label.pos.copy(A.root.position).y += A.model.scale.x * 0.5; }
  if (S.st) updateLinks(S.st);
  if (S.cam === 'follow' && director.active) director.update(dt, fleet); else { controls.update(); swayStep(); }
  if (T) { const floor = groundAt(camera.position.x, -camera.position.z) + 3; if (camera.position.y < floor) camera.position.y = floor; }   // never under the hills
  // Near clip plane follows the camera's height above everything in the world (hills plus 60 m for drones and
  // trees): a fixed 2 m left too little depth precision far out, and the grass tiles 3 cm over the terrain
  // flickered through it when zoomed out. Low and close, it stays 2 m.
  { const b = stage.bounds, clear = b ? camera.position.y - (b.hmax + 60) : 0, near = Math.min(Math.max(clear * 0.5, 2), 200);
    if (Math.abs(near - camera.near) > 0.05 * camera.near) { camera.near = near; camera.updateProjectionMatrix(); } }
  stage.tick(rawDt, renderStat);
  if (map.active) { map.draw(); return; }            // 2D map: the 3D scene is not drawn meanwhile
  F?.update(camera);
  const aim = director.active ? director.look : controls.target;
  $('compass').querySelector('.needle').style.transform = `rotate(${Math.atan2(camera.position.x - aim.x, camera.position.z - aim.z)}rad)`;
  renderer.render(scene, camera);
  drawLabels();
}

// ------------------------------------------------------------------ panels
// drones still in the air: the twin server counts them (alive, not on the ground); in uavsim, the pilot's AIR phase
const upCount = (st) => st.up ?? st.drones.filter(isUp).length;
// 07 D251: past the mission time the drones still up fly home and land (both simulators fly on until all are down)
const overTime = (st) => st.t >= S.init.duration - S.init.sim_dt;
function phaseOf(st) {
  const win = S.init.timing.window_s[1];
  if (overTime(st)) return st.ended || upCount(st) === 0 ? 'done' : 'land';
  if (st.t >= win) return 'final';
  if (st.drones.some((d) => d.state === 'CHARGING')) return 'rotate';
  if (st.drones.some((d) => ['SCT', 'EXC', 'RLY', 'CNF', 'MUL'].includes(d.role))) return 'search';
  return 'launch';
}
function renderStat(q) {
  if (!S.init || !T) return;
  const tri = F ? Math.round((F.triangles.lo) / 1e5) / 10 : 0;
  const rate = q.throttled ? '<b class="low">paused by browser</b> (tab in background)' : q.fps ? `<b class="${q.fps < 30 ? 'low' : ''}">${q.fps.toFixed(0)} fps</b> · ${q.frameMs.toFixed(1)} ms` : 'measuring…';
  const nTrees = F?.count ?? S.init.trees.n, src = F?.source === 'organisers' ? 'their trees' : F?.source === 'twin' ? 'twin trees, their meshes' : 'trees';
  $('scenestat').innerHTML = `${rate} · ${nTrees.toLocaleString()} ${src} (${tri} M tris far LOD) · relief <b>${T.relief.toFixed(0)} m</b> · render ×${q.pixelRatio.toFixed(2)}`;
}
function renderSwarm(st) {
  const box = $('swarm');
  const up = upCount(st);                         // in the air (07 D251: a drone down on an open-ground spot is not "up")
  $('swarm-count').textContent = `${up} up · ${st.drones.length - up} down / off`;
  const names = new Set(st.drones.map((d) => d.name));
  box.querySelectorAll('.uav').forEach((r) => { if (!names.has(r.dataset.n)) r.remove(); });
  for (const d of st.drones) {
    let row = box.querySelector(`[data-n="${d.name}"]`);
    if (!row) {
      row = document.createElement('div'); row.className = 'uav'; row.dataset.n = d.name;
      // one compact tile per aircraft, so the whole fleet is in view at once (a lost one stands out)
      row.innerHTML = '<div class="t1"><span class="role"></span><b></b></div><div class="t2"><span class="agl"></span><div class="batt"><i></i></div><button class="off" title="Switch this aircraft off now (logged as a disturbance)">⏻</button></div>';
      row.addEventListener('click', (e) => { if (e.target.closest('.off')) { send({ cmd: 'fail_uav', name: d.name }); e.stopPropagation(); return; } select(d.name); });
      row.addEventListener('dblclick', () => { select(d.name); frameDrone(d.name); });
      box.appendChild(row);
    }
    row.classList.toggle('sel', S.sel === d.name); row.classList.toggle('failed', d.status !== 'ok');
    row.querySelector('.off').disabled = d.status !== 'ok';
    const role = row.querySelector('.role'); role.className = `role ${d.role}`; role.textContent = d.role;
    row.querySelector('b').textContent = uavName(d.name);
    const hops = d.hops != null ? `${d.hops} hop${d.hops === 1 ? '' : 's'}` : (d.radio === false ? 'radio off' : 'no route');
    const onPad = d.state === 'PAD_READY' || d.state === 'CHARGING';
    row.querySelector('.agl').textContent = d.status !== 'ok' ? 'off' : onPad ? (d.state === 'CHARGING' ? 'swap' : 'on pad')
      : d.radio === false ? 'radio off' : d.agl == null ? '–' : `${d.agl.toFixed(0)} m${d.hops != null ? ` · ${d.hops}h` : ''}`;
    const b = d.batt ?? 0, bi = row.querySelector('.batt i'); bi.style.width = `${Math.round(b * 100)}%`; bi.className = b < 0.15 ? 'crit' : b < 0.3 ? 'low' : '';
    row.title = `${uavName(d.name)}${uavName(d.name) !== d.name ? ` (${d.name})` : ''} · ${ROLE_NAME[d.role] ?? d.role} · ${hops} · battery ${d.batt == null ? '–' : Math.round(b * 100) + ' %'}${d.task ? ' · ' + d.task : ''}`;
  }
}
const onStation = (d, kind) => d.slot?.slot != null && d.slot.slot_kind === kind;      // holding a slot of the line now
const cell = (k, v, title = '', sub = '') => `<div${title ? ` title="${title}"` : ''}><small>${k}</small><b>${v}</b>${sub ? `<i>${sub}</i>` : ''}</div>`;
const words = (s) => String(s).replace(/_/g, ' ').toLowerCase();
function renderSel(st) {
  const d = st.drones.find((x) => x.name === S.sel);
  $('selcard').hidden = !d; $('sel-empty').hidden = !!d; $('sel-status').hidden = !d;
  if (!d) {                                      // nothing selected: the fleet at a glance (07 D176)
    const ok = st.drones.filter((x) => x.status === 'ok'), air = ok.filter((x) => !['PAD_READY', 'CHARGING'].includes(x.state));
    const hasSlots = st.drones.some((x) => x.slot);
    const up = upCount(st);                       // 07 D269: the swarm list's count; a drone down on open ground is not up
    $('fleet-meta').innerHTML = cell('Airborne', `${up} / ${st.drones.length}`)
      + cell('On the ground', `${st.drones.length - up}`, 'on a pad, charging, down on open ground, or switched off and down')
      + cell('Link relays', hasSlots ? air.filter((x) => onStation(x, 'link')).length : air.filter((x) => x.role === 'RLY').length, 'on station in a link slot')
      + cell('Searchers', hasSlots ? air.filter((x) => onStation(x, 'search')).length : air.filter((x) => x.role === 'SCT').length, 'on station in a search slot');
    return;
  }
  $('sel-name').textContent = uavName(d.name); $('sel-name').title = d.name;   // the simulator's own name
  // 07 D218: the role in words beside the name (the codes are the swarm list's); the pill only for trouble
  const rc = $('sel-role'); rc.textContent = ROLE_NAME[d.role] ?? d.role; rc.style.background = hex(ROLE_COLOR[d.role] ?? ROLE_COLOR.IDL);
  const trouble = d.status !== 'ok' ? words(d.status) : d.radio === false ? 'radio off' : '';
  const sp = $('sel-status'); sp.hidden = !trouble; sp.textContent = trouble.toUpperCase(); sp.className = `pill ${d.status !== 'ok' ? 'bad' : 'warn'}`;
  const tmax = st.params.t_max_battery_s, sl = d.slot;
  // Task: what it is doing now, in words: a slot on the line, else the line's phase for it, else its own state
  const task = d.status !== 'ok' ? 'off' : sl?.slot != null ? words(sl.slot_kind) : sl?.phase ? words(sl.phase)
    : d.state ? words(d.state).replace('pad ready', 'on pad') : (ROLE_NAME[d.role] ?? '–');
  // time left: what T_MAX_BATTERY allows this sortie (the organisers' limit, S20), beside the battery model's charge
  const left = d.status !== 'ok' ? null : Math.max(0, tmax - (d.sortie_s ?? 0));
  $('sel-meta').innerHTML = cell('Battery', d.batt == null ? '–' : `${Math.round(d.batt * 100)}%`, 'charge in the battery model; time left = T_MAX_BATTERY minus this sortie',
      left == null ? '' : `${fmtT(left)} left`) + cell('Height', d.agl == null ? '–' : `${d.agl.toFixed(0)} m`)
    + cell('Speed', d.speed == null ? '–' : `${d.speed} m/s`) + cell('Radio', d.radio === false ? 'off' : d.hops != null ? `${d.hops} hop${d.hops === 1 ? '' : 's'}` : 'no route', 'hops to the GCS')
    + cell('Sortie', d.sortie_s == null ? '–' : fmtT(d.sortie_s), 'this flight so far, against T_MAX_BATTERY', `of ${fmtT(tmax)}`)
    + cell('Task', task, task, d.status === 'ok' && sl?.slot != null ? `slot at ${Math.round(sl.slot)} m` : '');
  $('sel-radio').textContent = d.radio === false ? 'Radio on' : 'Radio off';
}
function kv(label, sub, val) { return `<dt>${label}${sub ? `<small>${sub}</small>` : ''}</dt><dd>${val}</dd>`; }
function renderComms(st) {                       // Network tab: the line, the routes, delivery (11 §4.5)
  const sl = S.slow; if (!sl) return;
  const m = sl.metrics, n = sl.net || {}, cls = (k) => n[k] ?? {}, nl = isUavsim() && sl.net_logged === false;
  const pdr = (k) => (nl ? NOT_LOGGED : cls(k).pdr == null ? '–' : `${(cls(k).pdr * 100).toFixed(1)}%`);
  const f = sl.feasibility || {}, fe = $('feas');
  fe.textContent = f.line ?? f.note ?? ''; fe.className = `feas ${f.full_area_reachable_simultaneously ? 'ok' : ''}`;
  const air = st.drones.filter((d) => d.status === 'ok' && !['PAD_READY', 'CHARGING'].includes(d.state));
  // on station = holding a slot now (the logged slot); a drone flying to or from its slot is not counted (07 D176)
  const hasSlots = st.drones.some((d) => d.slot);
  const held = (r) => (hasSlots ? air.filter((d) => onStation(d, r === 'RLY' ? 'link' : 'search')) : air.filter((d) => d.role === r)).length;
  const rep = cls('report');
  $('comms').innerHTML =
    (f.mode === 'conveyor' ? kv('Link slots held', 'relays on station / link slots', `${held('RLY')} / ${f.link_slots ?? '–'}`)
      + kv('Search slots held', 'searchers on station / search slots', `${held('SCT')} / ${f.search_slots ?? '–'}`) : '') +
    kv('Route to the GCS', 'share of airborne time', pct(m.connectivity)) +
    kv('Downtime', `summed over the drones · ${m.outages ?? 0} outages · longest ${m.longest_outage_s ?? 0} s`, `${m.downtime_s ?? 0} drone-s`) +
    kv('Report delivery', `telemetry ${pdr('telemetry')} · image ${pdr('image')}`, pdr('report')) +
    kv('Report latency', rep.lat_p95_ms != null ? `report packet, detection to GCS · p95 ${(rep.lat_p95_ms / 1000).toFixed(2)} s` : 'report packet, detection to GCS', rep.lat_p50_ms != null ? `${(rep.lat_p50_ms / 1000).toFixed(2)} s` : (nl ? NOT_LOGGED : '–')) +
    kv('Data waiting in the air', 'store-and-forward packets', sl.store_forward ?? (isUavsim() ? NOT_LOGGED : '–'));
  $('roles').innerHTML = (sl.roles || []).slice().reverse().slice(0, 6).map((r) => `<li>T+${fmtT(r.t)} ${r.text}</li>`).join('') || '<li class="empty">none yet</li>';
}
function renderReports(st) {                     // Reports tab (11 §4.4): what reached the GCS, with its timing
  const box = $('reports'), dl = S.init.deadline_s;
  $('rep-count').textContent = st.found.length || '';
  const sig = st.found.map((f) => `${siteKey(f)}=${f.img_lat}`).join('|');      // rebuilt when an image arrives too
  if (renderReports.n === sig) return; renderReports.n = sig;
  box.innerHTML = st.found.length ? st.found.slice().reverse().map((f) => {
    const ok = f.img_lat != null && f.img_lat <= dl, lat = f.img_lat != null ? `${f.img_lat.toFixed(2)} s` : 'image pending';
    return `<li data-site="${siteKey(f)}"><span class="tid">${f.marker_id != null ? 'M' + f.marker_id : '?'}</span><b>${(f.type ?? f.type_class ?? 'site').replace('_', ' ')}</b>`
      + `<span class="lat ${f.img_lat == null ? '' : ok ? 'ok' : 'bad'}">${lat}</span>`
      + `<small>T+${fmtT(f.t)} · (${f.xy[0].toFixed(0)}, ${f.xy[1].toFixed(0)}) · ${uavName(f.drone ?? '')} · report ${f.lat != null ? f.lat.toFixed(2) + ' s' : '–'}</small></li>`;
  }).join('') : '<li class="empty">No site reported yet.</li>';
}
// the line in force at mission time t (metrics.py's conv_n)
const slotsInForce = (sl, t) => (sl?.line_slots || []).reduce((n, [t0, k]) => (t0 <= t ? k : n), sl?.line_slots?.[0]?.[1] ?? null);
/** The fault recovery card: metrics.py's 07 D121 figure for the worst loss, final once the line has ended (07 D269: it
 *  read "recovering" for ever after the run). Nothing is recomputed: the figures are the server's. */
function recoveryCard(losses, sl, st) {
  if (!losses.length) return { v: 'no loss', sub: 'recovered = every slot held again' };
  const judged = losses.filter((x) => !x.after_line_end), n = `${losses.length} lost`;
  if (!judged.length) return { v: 'n/a', sub: `${n} · after the search line ended` };
  const ended = st.ended || (sl?.line_end_s != null && st.t >= sl.line_end_s);
  const never = judged.filter((x) => x.never).length, worst = Math.max(...judged.map((x) => x.recovery_s ?? 0)), loss = judged.find((x) => (never ? x.never : (x.recovery_s ?? 0) === worst && worst > 0));
  if (slotsInForce(sl, st.t) === 0) return { v: 'line home', sub: `${n} · the line was called home` };
  if (never) return ended ? { loss, v: 'not recovered', sub: `${never} of ${n}: the line stayed short until it ended` } : { loss, v: 'recovering', sub: `${n} · a slot was empty in the last rotation` };
  if (ended) return { loss, v: `${worst} s`, sub: judged.length > 1 ? `${n} · all recovered · worst shown` : `${n} · ${worst > 0 ? 'every slot held again' : 'no slot empty for a whole rotation'}` };
  const fresh = judged.some((x) => x.recovery_s === 0 && st.t - x.t < (sl?.period_s ?? 0));
  if (worst > 0) return { loss, v: `${worst} s`, sub: `${n} · worst so far${fresh ? ' · the last still measured' : ', provisional'}` };
  return fresh ? { v: 'measuring', sub: `${n} · first rotation not over yet` } : { v: '0 s', sub: `${n} · no slot empty for a rotation so far` };
}
function renderKPIs(st) {                        // scorecard, the organisers' five measurable criteria (11 §4.1)
  const m = S.slow?.metrics, nS = S.init.n_sites, judge = isUavsim() ? 'our telemetry' : 'judge view';
  const set = (id, v) => { $(id).textContent = v; $(id).title = v; };     // full text on hover if a card is narrow
  set('k-found', `${st.found.length} / ${nS}`);
  set('k-found-sub', m?.priority_score != null ? `priority-weighted score ${Math.round(m.priority_score * 100)} %` : 'sites reported to the GCS');
  set('k-mission', m?.spawn_to_detect_mean_s != null ? `found ${m.spawn_to_detect_mean_s} s after appearing · ${judge}` : `time to find: ${isUavsim() ? 'from the pose log afterwards' : '–'}`);
  if (!m) return;
  const rep = S.slow.net?.report;
  set('k-deadline', `${m.in_deadline} / ${st.found.length}`);
  set('k-deadline-label', `reports with image inside ${num(S.init.deadline_s)} s`);
  set('k-lat', `report + image p50 ${m.detect_to_gcs_p50_s ?? '–'} s · p95 ${m.detect_to_gcs_p95_s ?? '–'} s`);
  set('k-conn', pct(m.connectivity));
  set('k-down', 'of airborne time with a route to the GCS');
  $('k-conn').parentElement.title = `downtime ${m.downtime_s} drone-seconds, summed over the drones · ${m.outages ?? 0} outages · longest ${m.longest_outage_s ?? 0} s`;
  set('k-realloc', `${m.relay_reallocations} line steps flown · ${m.planned_reallocations} planned`);
  const losses = S.slow.losses || [], loss = losses.slice(-1)[0];
  const rc = recoveryCard(losses, S.slow, st); set('k-rec', rc.v);
  const of = rc.loss ?? loss;                     // the loss the figure belongs to
  set('k-rec-sub', of ? `${uavName(of.drone)} lost at T+${fmtT(of.t)}` : 'no aircraft lost');
  set('k-pdr', rc.sub);
  const bad = m.collisions + m.out_of_charge + m.geofence_exits > 0 || (st.min_sep != null && st.min_sep < st.params.r_safe_m);
  set('k-sep', st.min_sep != null ? `${st.min_sep.toFixed(1)} m` : '–');
  set('k-safety', isUavsim() ? `closest so far · our telemetry · R_SAFE ${num(st.params.r_safe_m)} m` : `closest pair · ${m.collisions} collisions · ${m.geofence_exits} fence · ${m.out_of_charge} flat`);
  const lt = (S.slow.compliance || []).find((x) => x.key === 'sortie');
  set('k-sortie', lt ? `longest sortie ${lt.value}` : '–');
  $('k-sep').parentElement.classList.toggle('bad', bad);
  $('k-deadline').parentElement.classList.toggle('good', st.found.length > 0 && m.in_deadline === st.found.length);
}
function renderLog(st) {
  if (S.heldLog) { const seen = new Set(S.log.map((x) => x.id)); for (const x of S.heldLog) if (!seen.has(x.id)) S.log.push(x); S.heldLog = null; }
  for (const x of st.log) S.log.push(x);
  if (S.log.length > 500) S.log.splice(0, S.log.length - 500);
  if (st.log.length) {
    const key = [...st.log].reverse().find((x) => ['disturbance', 'detection', 'safety', 'energy'].includes(x.cat));
    if (key) $('banner').dataset.last = key.text;
  } else if (!S.log.length && !st.paused) return;
  if (!st.log.length && renderLog.cat === S.logCat && renderLog.n === S.log.length) return;
  renderLog.cat = S.logCat; renderLog.n = S.log.length;
  const rows = S.log.filter((x) => S.logCat === 'all' || x.cat === S.logCat).slice(-150).reverse();
  const ol = $('log'); ol.textContent = '';
  for (const x of rows) {
    const li = document.createElement('li'), time = document.createElement('time'), body = document.createElement('span'), tag = document.createElement('span');
    time.textContent = `T+${fmtT(x.t)}`; tag.className = `tag ${x.cat}`; tag.textContent = x.cat.toUpperCase();
    body.append(tag, document.createTextNode(x.text)); li.append(time, body); ol.appendChild(li);
  }
  $('log-count').textContent = S.log.length || '';
}
function syncControls(st) {
  const p = st.params;
  const set = (id, val, labelId, text) => { const el = $(id); if (document.activeElement !== el && S.dragging !== id) el.value = val; $(labelId).textContent = text; };
  const nb = $('n-ber'); if (document.activeElement !== nb && S.dragging !== 's-ber') nb.value = p.ber > 0 ? p.ber.toExponential(1) : '0';
  if (S.dragging !== 's-ber') $('s-ber').value = berToPos(p.ber);
  document.querySelectorAll('#ber-presets button').forEach((b) => b.classList.toggle('on', Number(b.dataset.v) === p.ber));
  set('s-rcomm', p.r_comm_m, 'v-rcomm', `${p.r_comm_m.toFixed(0)} m`);
  set('s-rsafe', p.r_safe_m, 'v-rsafe', `${p.r_safe_m.toFixed(0)} m`);
  set('s-tmax', p.t_max_battery_s / 60, 'v-tmax', `${(p.t_max_battery_s / 60).toFixed(0)} min`);
  if (p.loss == null) set('s-loss', 0, 'v-loss', '–'); else set('s-loss', Math.round(p.loss * 100), 'v-loss', `${Math.round(p.loss * 100)} %`);
  $('btn-gcs').textContent = st.gcs_up === false ? 'Restore GCS' : 'GCS outage'; $('btn-gcs').classList.toggle('active', st.gcs_up === false);
  shared.uWind.value.set(st.wind[0], st.wind[1]);
}

// ------------------------------------------------------------------ event banner and recovery timer (W7.2, 11 §4.3)
// The banner names the latest logged disturbance and runs a timer from it. The recovery figure is the one
// cdawn/eval/metrics.py gives (the server sends LiveMetrics' own records): on the conveyor 07 D121's, seconds until
// every slot is held again, provisional until the line ends; nothing is recomputed here.
const KIND_TEXT = { uav_failure: 'switched off', radio_out: 'radio off', radio_on: 'radio back on', battery_fault: 'battery drain',
  gcs_outage: 'GCS outage', gcs_restored: 'GCS restored', param: 'parameter changed',
  emergency: 'new emergency', wind: 'wind changed', restore: 'returned to service' };
const banner = { key: null, hidden: null };
const PARAM_NAME = { ber: 'Bit error rate', r_comm: 'R_COMM', r_safe: 'R_SAFE', T_MAX_BATTERY: 'T_MAX_BATTERY', loss: 'Packet loss' };
function bannerWhat(d) {
  const who = d.drone ? `${uavName(d.drone)} ` : '';
  if (d.kind === 'param') return `${PARAM_NAME[d.name] ?? d.name} set to ${d.name === 'ber' && d.value > 0 ? Number(d.value).toExponential(1) : d.value}`;
  if (d.kind === 'emergency') return `New emergency at (${d.x}, ${d.y})`;
  const where = d.slot_kind ? ` (${d.slot_kind} slot)` : '';
  return `${who}${KIND_TEXT[d.kind] ?? (d.kind || '').replace(/_/g, ' ')}${where}`;
}
function bannerRecovery(d, st) {
  const sl = S.slow, el = st.t - d.t;
  const heldNow = () => { const n = slotsInForce(sl, st.t); return n ? ` · ${st.drones.filter((x) => x.state === 'WORKING').length} of ${n} slots held now` : ''; };
  if (d.kind === 'uav_failure' && sl?.losses) {
    const x = sl.losses.find((l) => l.drone === d.drone && Math.abs(l.t - d.t) < 0.6);
    if (!x) return { cls: '', timer: `+${el.toFixed(0)} s`, sub: 'measuring recovery' };
    const end = sl.line_end_s != null ? ` until the line ends at T+${fmtT(sl.line_end_s)}` : '';
    if (x.after_line_end) return { cls: 'info', timer: '', sub: 'after the search line ended: nothing to recover' };
    const ended = sl.line_end_s != null && st.t >= sl.line_end_s;
    // the line in force after the loss (metrics.py's conv_n): a T_MAX drop that called it home or shortened it makes
    // "never short" true for want of slots, which is not a recovery (the user's run of 2026-11-20, 07 D188)
    const ls = sl.line_slots || [], nAt = (t) => ls.reduce((n, [t0, k]) => (t0 <= t ? k : n), ls.length ? ls[0][1] : null);
    const cut = ls.find(([t0, k]) => t0 >= x.t - 0.6 && t0 <= st.t && k < nAt(x.t - 0.7));
    if (cut && cut[1] === 0) return { cls: 'info', timer: 'line called home',
      sub: `at T+${fmtT(cut[0])} no search line fitted the new limits, so there was no slot left to recover` };
    if (x.recovery_s === 0 && cut && ended) return { cls: 'ok', timer: `recovered in 0 s`,
      sub: `the line shrank to ${cut[1]} slots at T+${fmtT(cut[0])}; none of them stayed empty for a whole rotation` };
    // metrics.py returns 0 while no period-long window since the loss has had an empty slot: live that is "so far",
    // not "recovered" (the hole opens when the lost drone's turn comes round); final once the line has ended
    // before one whole period has passed there is no window to judge: a slot can be empty right now (07 D269)
    if (x.recovery_s === 0 && !ended) return { cls: '', timer: `+${el.toFixed(0)} s`,
      sub: (el < sl.period_s ? `measuring recovery over the first ${num(sl.period_s)} s rotation` : 'no slot empty for a whole rotation so far') + heldNow() };
    if (x.recovery_s != null) return { cls: 'ok', timer: `recovered in ${x.recovery_s} s`,
      sub: x.recovery_s === 0 ? 'no slot stayed empty for a whole rotation after the loss' : `every slot held again for a full rotation period${ended ? '' : ` (provisional${end})`}` };
    return { cls: '', timer: ended ? 'not recovered' : `+${el.toFixed(0)} s`,
             sub: ended ? 'the line stayed short of a drone until it ended' : `recovering: a slot was empty in the last ${num(sl.period_s)} s` };
  }
  const r = (sl?.recoveries || []).find((x) => x.kind === d.kind && Math.abs(x.t0 - d.t) < 0.6 && (!d.drone || x.drone === d.drone));
  if (r) return { cls: 'ok', timer: `recovered in ${r.recovery_s} s`, sub: 'the first new plan after the loss was detected' };
  return { cls: 'info', timer: `+${el.toFixed(0)} s`, sub: 'logged as a disturbance; no recovery time applies to it' };
}
function renderBanner(st) {
  const ds = st.disturbances || [], d = ds[ds.length - 1], b = $('banner');
  if (!d) { b.hidden = true; return; }
  const key = `${d.t}|${d.kind}|${d.drone ?? ''}`;
  if (key !== banner.key) {
    banner.key = key; banner.hidden = null;
    if (d.drone) document.querySelector(`#swarm [data-n="${d.drone}"]`)?.classList.add('pulse');
  }
  if (banner.hidden === key) { b.hidden = true; return; }
  const r = bannerRecovery(d, st);
  b.hidden = false; b.className = `banner glass ${r.cls}`;
  $('banner-title').textContent = `${bannerWhat(d)} at T+${fmtT(d.t)}`;
  $('banner-timer').textContent = r.timer; $('banner-sub').textContent = r.sub;
}
$('banner-x').addEventListener('click', () => { banner.hidden = banner.key; $('banner').hidden = true; });

// ------------------------------------------------------------------ messages
let ws = null;
function send(msg) { if (ws?.readyState === 1) ws.send(JSON.stringify(msg)); }
function toast(text) { const t = $('toast'); t.textContent = text; t.hidden = false; clearTimeout(toast.h); toast.h = setTimeout(() => (t.hidden = true), 3200); }
// Run loading card over the view (page load, Launch or Start run). One bar to 100 %: each step owns a share of it
// (weight); the server reports its steps as it starts them (`progress` messages), the last is this browser's scene.
// Inside a long step the bar eases toward the step's end (time constant tau, s) and never reaches it before the next
// step is reported, so it never sits still or runs ahead. Shown after 150 ms so a fast start does not flash it, then
// kept at least 400 ms so it never flickers.
const STEPS = {      // [key, label, weight, tau]: weights from where a 1 km start spends its time (design ≈ 20 s to minutes)
  load: [['server', 'Connecting to the console server', 55, 1.5], ['scene', 'Building the 3D scene', 45, 1.5]],
  run: [['world', 'Reading the world and its pads', 4, 1], ['design', 'Planning the relay line for this R_COMM', 58, 40],
        ['fleet', 'Checking the line flies on the fleet\'s own pads', 22, 30], ['sim', 'Setting up aircraft, sensors and radios', 8, 6],
        ['scene', 'Building the 3D scene', 8, 1.5]],
};
const load = {
  on: false,
  start(title, sub, kind) {
    clearTimeout(this.hideT); clearTimeout(this.showT); clearInterval(this.tick);
    const el = $('loader'); el.classList.remove('err', 'out');
    $('loader-title').textContent = title; $('loader-sub').textContent = sub;
    this.steps = STEPS[kind]; this.stepT = {};
    $('loader-steps').innerHTML = this.steps.map(([k, label]) => `<li data-step="${k}">${label}<small></small></li>`).join('');
    $('loader-note').textContent = ''; $('loader-time').textContent = '';
    this.on = true; this.t0 = performance.now(); this.shownAt = 0; this.pct = 0; this.step(this.steps[0][0]);
    document.body.classList.add('loading'); $('run-toggle').textContent = 'Starting…';
    this.showT = setTimeout(() => this.show(), 150);
    this.tick = setInterval(() => this.elapsed(), 250);
  },
  show() { clearTimeout(this.showT); if (!this.shownAt) { $('loader').hidden = false; this.shownAt = performance.now(); } },
  step(name) {
    const keys = this.steps.map((x) => x[0]), i = name === 'done' ? keys.length : keys.indexOf(name);
    if (i < 0 || (this.cur && i < keys.indexOf(this.cur))) return;          // unknown or out of order: keep the bar moving forward
    const now = performance.now();
    if (this.cur && this.cur !== name && this.stepT[this.cur] != null) this.stepT[this.cur] = (now - this.stepT[this.cur]) / 1000;
    this.cur = name; this.curT = now; if (i < keys.length) this.stepT[name] = now;
    document.querySelectorAll('#loader-steps li').forEach((li) => {
      const j = keys.indexOf(li.dataset.step), took = this.stepT[li.dataset.step];
      li.className = j < i ? 'done' : j === i ? 'on' : '';
      li.querySelector('small').textContent = j < i && took >= 1 ? `${took < 10 ? took.toFixed(1) : Math.round(took)} s` : '';
    });
    $('loader-now').textContent = i < keys.length ? `${this.steps[i][1]}…` : 'Ready';
    this.draw();
  },
  draw() {
    const keys = this.steps.map((x) => x[0]), i = this.cur === 'done' ? keys.length : keys.indexOf(this.cur);
    let p = this.steps.slice(0, i).reduce((a, x) => a + x[2], 0);
    if (i < keys.length) { const [, , w, tau] = this.steps[i]; p += w * 0.92 * (1 - Math.exp(-(performance.now() - this.curT) / 1000 / tau)); }
    this.pct = Math.max(this.pct, Math.min(100, p));
    $('loader-fill').style.width = `${this.pct.toFixed(1)}%`; $('loader-pct').textContent = `${Math.floor(this.pct)} %`;
    $('loader-track').setAttribute('aria-valuenow', String(Math.floor(this.pct)));
  },
  elapsed() {
    this.draw();
    const s = (performance.now() - this.t0) / 1000, inStep = (performance.now() - this.curT) / 1000;
    $('loader-time').textContent = s >= 2 ? fmtT(s).replace(/^0(\d):/, '$1:') : '';
    if (this.lost) return;
    const notes = { design: [[300, 'Longer than usual: check the server\'s terminal'], [25, 'A 1 km line takes from half a minute to a few minutes to plan']],
                    fleet: [[240, 'Longer than usual: check the server\'s terminal']], server: [[45, 'Longer than usual: check the server\'s terminal']] };
    $('loader-note').textContent = (notes[this.cur] || []).find(([t]) => inStep > t)?.[1] ?? '';
  },
  note(text) { $('loader-note').textContent = text; },
  stop() { this.on = false; this.lost = false; this.cur = null; clearTimeout(this.showT); clearInterval(this.tick); document.body.classList.remove('loading'); $('run-toggle').textContent = 'New run ▾'; },
  done() {
    if (!this.on) return;
    this.step('done'); this.stop();
    if (!this.shownAt) return;                                   // never shown: nothing to take away
    const el = $('loader'), wait = Math.max(0, 400 - (performance.now() - this.shownAt));
    this.hideT = setTimeout(() => { el.classList.add('out'); this.hideT = setTimeout(() => { el.hidden = true; el.classList.remove('out'); this.shownAt = 0; }, 200); }, wait);
  },
  fail(text) {                                                   // the server refused: the old run carries on
    this.stop(); this.show();
    const msg = String(text).replace(/^run not started:\s*/i, '');
    $('loader').classList.add('err'); $('loader-title').textContent = 'The run did not start';
    $('loader-sub').textContent = msg.charAt(0).toUpperCase() + msg.slice(1);
    $('loader-edit').focus();
  },
  dismiss() { $('loader').hidden = true; $('loader').classList.remove('err'); this.shownAt = 0; },
};
$('loader-dismiss').addEventListener('click', () => load.dismiss());
$('loader-edit').addEventListener('click', (e) => { e.stopPropagation(); load.dismiss(); runOpen(true); $('f-fleet').focus(); });
// let the card paint before a long build; a background tab draws no frames, so give up waiting after 60 ms
const nextPaint = () => new Promise((r) => { requestAnimationFrame(() => requestAnimationFrame(r)); setTimeout(r, 60); });

// Every control and the panel command it sends (B06 step 2): in uavsim mode the server lists what the runner takes
// (init.commands); the rest is drawn disabled and says it is twin-only. In the twin init.commands is null: all work.
const CONTROL_CMD = { 'sel-fail': 'fail_uav', 'sel-radio': 'radio',
  's-rcomm': 'set_param', 's-rsafe': 'set_param', 's-tmax': 'set_param', 's-loss': 'set_param', 's-ber': 'set_param',
  judge: 'judge_view' };
// Wind gust and Launch a spare are not on the panel (as 07 D189): not asked by the organisers, twin only; the twin's
// commands stay for scripts, and a scripted wind change still shows in the banner.
const ACT_CMD = { fail_role: 'fail_role', gcs_outage: 'gcs_outage' };
const MODE_CMD = { emergency: 'emergency' };
const NOT_LOGGED = 'not logged in uavsim';
const isUavsim = () => S.init?.backend === 'uavsim';
function gateControls(init) {
  const ok = (cmd) => !init.commands || init.commands.includes(cmd);
  const gate = (el, cmd) => {
    if (!el) return;
    if (el.dataset.title0 === undefined) el.dataset.title0 = el.title || '';
    const on = ok(cmd); el.disabled = !on; el.classList.toggle('twin-only', !on);
    el.title = on ? el.dataset.title0 : `Twin only: the uavsim runner does not take "${cmd}"`;
  };
  for (const [id, cmd] of Object.entries(CONTROL_CMD)) gate($(id), cmd);
  document.querySelectorAll('[data-act]').forEach((b) => gate(b, ACT_CMD[b.dataset.act]));
  gate($('btn-emergency'), MODE_CMD.emergency);
}
function staticUI(init) {
  const c = init.console, p = init.params, src = String(init.params_source).split(/[\\/]/).pop();
  const be = init.backend || 'twin', badge = $('backend-badge');
  badge.textContent = be.toUpperCase(); badge.className = `backend ${be}`;
  badge.title = be === 'uavsim' ? `The organisers' simulator: reading the runner's log ${init.run_dir}` : 'Our twin, simulated in this server';
  document.body.classList.toggle('uavsim', be === 'uavsim'); gateControls(init);
  $('world-chip').textContent = `${worldName(init.scenario)} · seed ${init.seed}`;
  $('world-chip').title = `World ${init.scenario}, seed ${init.seed}, parameters from ${src}`;
  $('k-deadline-label').textContent = `reports with image inside ${num(init.deadline_s)} s`;
  // New run (the scenario's console.in_panel picks the worlds; one world is shown as text, not a one-item list)
  $('f-scenario').innerHTML = init.scenarios.map((s) => `<option value="${s}" ${s === init.scenario ? 'selected' : ''}>${worldName(s)}</option>`).join('');
  const oneWorld = init.scenarios.length < 2;
  $('f-scenario').hidden = oneWorld; $('f-world').hidden = !oneWorld; $('f-world').textContent = worldName(init.scenario);
  $('f-seed').value = '';
  const sp = c.spares ?? 0;                                     // blank fleet: the analyser's fleet_needed + spares (07 D144)
  $('f-fleet').max = init.fleet_max;
  $('h-fleet').textContent = `fewest${sp ? ` + ${sp} spare${sp > 1 ? "s" : ""}` : ""} · max ${init.fleet_max}`;
  $('f-rcomm').max = c.r_comm_slider_m[1]; $('f-rcomm').placeholder = `${p.r_comm_m}`; $('h-rcomm').textContent = `${c.r_comm_slider_m[0]}–${c.r_comm_slider_m[1]} m`;
  $('f-rsafe').min = c.r_safe_slider_m[0]; $('f-rsafe').max = c.r_safe_slider_m[1]; $('f-rsafe').placeholder = `${p.r_safe_m}`; $('h-rsafe').textContent = `${c.r_safe_slider_m[0]}–${c.r_safe_slider_m[1]} m`;
  $('f-tmax').min = c.t_max_slider_min[0]; $('f-tmax').max = c.t_max_slider_min[1]; $('f-tmax').placeholder = `${p.t_max_battery_s / 60}`; $('h-tmax').textContent = `${c.t_max_slider_min[0]}–${c.t_max_slider_min[1]} min`;
  $('f-rcomm').min = c.r_comm_slider_m[0];
  // in uavsim the organisers' tools start a run (`uavsim up --seed N` and our runner); this panel follows it and cannot restart it
  const canRun = !init.commands || init.commands.includes('reset');
  $('run-toggle').disabled = !canRun; if (!canRun) runOpen(false);
  $('run-toggle').title = canRun ? 'Start a new run with other settings' : 'In uavsim a run is started on the simulator machine (uavsim up and our runner); this panel follows that run';
  const range = (id, [lo, hi]) => { $(id).min = lo; $(id).max = hi; };
  range('s-rcomm', c.r_comm_slider_m); range('s-tmax', c.t_max_slider_min);
  // 07 D215: live R_SAFE only up to what the running line holds; New run (f-rsafe) keeps the full range
  const rsTop = c.r_safe_live_max_m ?? c.r_safe_slider_m[1];
  range('s-rsafe', [c.r_safe_slider_m[0], rsTop]);
  $('rsafe-note').textContent = rsTop < c.r_safe_slider_m[1] ? `the running line holds up to ${rsTop} m; more needs a New run` : '';
  $('ber-presets').innerHTML = (init.ber_presets || []).map((v) => `<button data-v="${v}" title="Set the bit error rate to ${v}">${v === 0 ? '0' : v === 1 ? '1' : v.toExponential(0)}</button>`).join('');
  $('ber-presets').querySelectorAll('button').forEach((b) => b.addEventListener('click', () => send({ cmd: 'set_param', name: 'ber', value: Number(b.dataset.v) })));
  // a server older than 07 D187 sends no bounds: the slider stays disabled instead of breaking the rest of the set-up
  S.berSlider = Array.isArray(init.ber_slider) ? init.ber_slider : null;
  $('s-ber').min = 0; $('s-ber').max = S.berSlider ? berToPos(S.berSlider[1]) : 0; $('s-ber').step = 1;
  const gp = !init.commands || init.commands.includes('set_param');
  $('ber-presets').querySelectorAll('button').forEach((b) => (b.disabled = !gp)); $('n-ber').disabled = !gp;
  if (!S.berSlider) { $('s-ber').disabled = true; $('s-ber').title = 'This console server is older than the slider: restart it to use it'; }
  $('rcomm-note').textContent = `the organisers allow up to ${c.r_comm_slider_m[1]} m`;
  $('contour-note').textContent = T.contour ? `every ${T.contour} m` : ''; document.querySelector('.contours').hidden = !T.contour;   // a flat world has none
  $('sun-elev').value = stage.sunElev; $('sun-elev-v').textContent = `${Math.round(stage.sunElev)}°`;
  $('legend').innerHTML = LEGEND.map(([k, n]) => `<span><i style="background:${hex(ROLE_COLOR[k])}"></i>${n}</span>`).join('') +
    `<span class="note">Aircraft are drawn life-size up close and enlarged (up to ×${GLYPH.maxScale}) beyond ${GLYPH.nearDist * GLYPH.minScale} m so they stay visible. The ring under each one marks its ground position.</span>`;
}
function onInit(init) {
  S.init = init; S.log = []; S.sel = null; S.st = null; S.slow = null; renderLog.n = -1; nFoundSeen = 0; map.reset();
  closeReport(); $('btn-report').hidden = true;
  if (director.active) { director.stop(); S.cam = 'auto'; controls.enabled = true; }
  for (const k of ['world', 'trees', 'gcs', 'slots', 'fp', 'paths', 'sites', 'siteRings', 'cands', 'truth', 'zones', 'props']) disposeGroup(G[k]);
  propsDrawn.clear();
  for (const A of fleet.values()) A.dispose(); fleet.clear();
  for (const L of labels.values()) L.el.remove(); labels.clear(); S.away.clear();
  $('swarm').textContent = ''; $('log').textContent = ''; renderReports.n = -1;
  T = buildTerrain(init, G.world); groundAt = T.groundAt;
  F = buildForest(init, G.trees); canopyTop = F.hMax;
  // follow-shot length unit: close enough that a life-size aircraft fills a few percent of the frame, with canopy in view
  director.setWorld(canopyTop * 0.45 + init.belief_grid.cell * 1.5, canopyTop, (x, y) => groundAt(x, y));
  buildGCS(init);
  LOOK = buildOrganiserWorld(init, G.world, groundAt, T);
  stage.setLook(theirScene(init));
  padPitch = Infinity;                                   // closest pad-to-pad distance, from the manifest pads
  for (let i = 0; i < init.pads.length; i++) for (let j = i + 1; j < init.pads.length; j++) padPitch = Math.min(padPitch, Math.hypot(init.pads[i][0] - init.pads[j][0], init.pads[i][1] - init.pads[j][1]));
  const bg = init.belief_grid;
  beliefTex?.dispose(); knownTex?.dispose();
  const mk = () => { const t = new THREE.DataTexture(new Uint8Array(bg.nx * bg.ny * 4), bg.nx, bg.ny); t.colorSpace = THREE.SRGBColorSpace; t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearFilter; t.needsUpdate = true; return t; };
  beliefTex = mk(); knownTex = mk(); knownTex.magFilter = THREE.NearestFilter;
  shared.uBelief.value = beliefTex; shared.uKnown.value = knownTex;
  shared.uOvRect.value.set(bg.x0, bg.y0, 1 / (bg.nx * bg.cell), 1 / (bg.ny * bg.cell));
  stage.fit({ ...T.bounds, hmax: T.bounds.hmax + canopyTop });
  staticUI(init); setForestMode(G.trees, F, S.forest); applyLayers(); stage.resize(); setCam('auto');   // fit with the view's real shape
  F.update(camera); stage.refreshShadows();
  useFuelForest(init);
  toast(`${init.scenario} · seed ${init.seed} · ${init.trees.n.toLocaleString()} trees · ${T.relief.toFixed(0)} m of relief`);
}
// U15 (B06 step 5): swap in the organisers' tree meshes once they have loaded; on any failure the forest above stays
async function useFuelForest(init) {
  const tmp = new THREE.Group();
  try {
    const fuel = await buildFuelForest(init, tmp, renderer, groundAt);
    if (!fuel || S.init !== init) { disposeGroup(tmp); return; }
    F?.dispose?.(); disposeGroup(G.trees); for (const c of [...tmp.children]) G.trees.add(c);
    F = fuel; canopyTop = Math.max(canopyTop, F.hMax);
    setForestMode(G.trees, F, S.forest); F.update(camera); stage.refreshShadows();
    $('scenestat').dataset.trees = `${init.trees_note ?? ''}`;
  } catch (e) { console.warn('organisers\' tree meshes not used:', e); disposeGroup(tmp); }
}
function onState(st) {
  S.st = st;
  $('clock').textContent = `T+${fmtT(st.t)}`;
  const live = $('live'); live.className = `live${st.replay ? ' replay' : ''} ${st.paused || st.ended ? 'paused' : 'on'}`;
  $('live-text').textContent = st.replay ? (st.ended ? 'REPLAY OVER' : `REPLAY ×${num(st.replay.speed, st.replay.speed % 1 ? 1 : 0)}`)
    : st.ended ? 'RUN OVER' : st.backend === 'uavsim' ? 'UAVSIM LIVE' : st.paused ? 'PAUSED' : `LIVE ×${st.speed}`;
  $('btn-play').textContent = st.ended ? '■ Run over' : st.paused ? (st.t > 0 ? '▶ Resume' : '▶ Launch') : '❚❚ Pause';
  $('btn-play').disabled = !!st.ended; $('btn-play').title = st.ended ? 'Every drone is down: start a New run' : 'Space';
  document.querySelectorAll('#speeds button').forEach((b) => b.classList.toggle('on', Number(b.dataset.s) === st.speed));
  const ph = phaseOf(st), order = ['launch', 'search', 'rotate', 'final', 'land', 'done'];
  document.querySelectorAll('#phases li').forEach((li) => { const i = order.indexOf(li.dataset.p), j = order.indexOf(ph); li.className = i === j ? 'on' : i < j ? 'done' : ''; });
  trackAway(st, S.away); updateDrones(st); updateSlots(st); updateFootprints(st); updatePaths(st); updateSites(st); updateZones(st);
  map.feed(st);
  const up = upCount(st);                         // past the mission time: how many are still landing, not a negative clock
  $('clock-left').textContent = !overTime(st) ? `${fmtT(S.init.duration - st.t)} left`
    : st.ended || up === 0 ? `all down · +${fmtT(st.t - S.init.duration)}` : `landing · ${up} up · +${fmtT(st.t - S.init.duration)}`;
  renderSwarm(st); renderSel(st); renderComms(st); renderReports(st); renderKPIs(st); renderLog(st); syncControls(st);
  $('judge').checked = st.judge_view;
  directorEvents(st); renderCaption(st); renderBanner(st);
  updateReportedProps(LOOK, st.found, G.props, groundAt, propsDrawn);
  checkReport(st); syncLogButtons(st);
}
const LIGHT_SHORT = { hop: 'Every hop ≤ R<sub>COMM</sub>', sep: 'Separation ≥ R<sub>SAFE</sub>', sortie: 'Sortie ≤ T<sub>MAX</sub>', fence: 'Inside the geofence', report: 'Last report ≤ 10 s' };
function renderLights(sl) {                            // W7.3: the server computes; the browser draws (11 §4.2)
  const box = $('lights'); box.textContent = '';
  for (const L of sl.compliance || []) {
    const el = document.createElement('div'); el.className = `light ${L.ok == null ? '' : L.ok ? 'ok' : 'bad'}`; el.dataset.key = L.key;
    el.title = `${L.label}: ${L.value}. ${L.detail}`; el.dataset.short = LIGHT_SHORT[L.key] ?? ''; el.innerHTML = '<i></i><span></span><b></b>';
    if (L.key === 'report' || !LIGHT_SHORT[L.key]) el.querySelector('span').textContent = L.label.replace('Last report inside', 'Last report ≤');
    else el.querySelector('span').innerHTML = LIGHT_SHORT[L.key];                       // static text with subscripts
    el.querySelector('b').textContent = L.value; box.appendChild(el);
  }
}
function renderBerLoss(sl) {                          // W7.5: the radio model's loss per attempt at this rate (server)
  const L = sl.ber_loss; if (!L) { $('ber-loss').textContent = ''; return; }
  const f = (v) => (v === 0 ? '0 %' : v >= 0.9995 ? '100 %' : v < 1e-4 ? '< 0.01 %' : `${(v * 100).toFixed(v < 0.01 ? 2 : 1)} %`);
  $('ber-loss').textContent = `lost per attempt: report ${f(L.report)} · image chunk ${f(L.image_chunk)}`;
}
function onSlow(sl) { S.slow = sl; updateOverlays(sl); $('sitrep').textContent = sl.sitrep.text; renderLights(sl); renderBerLoss(sl); }

// ------------------------------------------------------------------ end-of-run report (07 D253)
// Once the run is over (st.ended: every drone down, both simulators, 07 D251) a card over the whole window, once per run; the
// Report button in the top bar reopens it. Every number is one the panel already shows (the scorecard's S.slow.metrics,
// the compliance lights, the losses, the state's emergencies and disturbances): nothing is recomputed here. The
// criteria's names and weights are the scorecard's own headings (S48), so the two cannot drift apart.
const report = { shown: null, data: null };
const esc = (v) => String(v).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);
const xy = (p) => (p ? `(${num(p[0])}, ${num(p[1])})` : '(–)');
function lossWords(x) {          // the scorecard's recovery figure for one loss (renderKPIs), in words
  if (x.after_line_end) return { v: 'after the line ended', ok: null, sub: 'nothing left to recover' };
  if (x.recovery_s != null && x.recovery_s > 0) return { v: `recovered in ${x.recovery_s} s`, ok: true, sub: 'every slot held again for a full rotation period' };
  if (x.recovery_s === 0) return { v: 'recovered in 0 s', ok: true, sub: 'no slot stayed empty for a whole rotation after the loss' };
  return { v: x.never ? 'not recovered' : '—', ok: x.never ? false : null, sub: x.never ? 'the line stayed short of a drone until it ended' : '' };
}
function reportData(st) {
  const m = S.slow?.metrics || {}, p = st.params, uv = isUavsim(), nS = S.init.n_sites, nF = st.found.length;
  const src = uv ? 'our telemetry' : 'twin judge';
  const L = (k) => (S.slow?.compliance || []).find((x) => x.key === k);
  const crit = [...document.querySelectorAll('#kpis .sc h3')].map((h) => ({ name: h.firstChild.textContent.trim(), weight: h.querySelector('em')?.textContent.trim() ?? '' }));
  const row = (k, v, { sub = '', ok = null, from = src } = {}) => ({ k, v: String(v), sub, ok, src: from });
  const up = upCount(st);
  const run = [
    ['World', worldName(S.init.scenario)], ['Seed', S.init.seed], ['Fleet', `${st.drones.length} aircraft`],
    ['R_COMM', `${num(p.r_comm_m)} m`], ['R_SAFE', `${num(p.r_safe_m)} m`], ['T_MAX', `${num(p.t_max_battery_s / 60)} min`],
    ['Simulator', (S.init.backend || 'twin').toUpperCase()], ['Mission time', fmtT(S.init.duration)],
    ['Last drone landed', st.t_down != null ? `T+${fmtT(st.t_down)}` : up ? `${up} still up at T+${fmtT(st.t)}` : '–'],
  ];
  if (st.end_why) run.push(['Runner ended', words(st.end_why)]);
  // one block per scored criterion, in the scorecard's order
  const sep = L('sep'), sortie = L('sortie'), fence = L('fence'), minSep = sep?.num?.min_sep_m ?? st.min_sep;
  const losses = S.slow?.losses || [];
  const blocks = [
    [row('Sites found', `${nF} / ${nS}`, { sub: m.priority_score != null ? `priority-weighted score ${Math.round(m.priority_score * 100)} %` : 'sites reported to the GCS' }),
     row('Appearance to detection', m.spawn_to_detect_mean_s != null ? `${m.spawn_to_detect_mean_s} s` : uv ? 'from the pose log afterwards' : '–', { sub: 'mean time from a site appearing to its detection' })],
    [row(`Reports with image inside ${num(S.init.deadline_s)} s`, `${m.in_deadline ?? '–'} / ${nF}`, { ok: nF ? m.in_deadline === nF : null }),
     row('Report latency', `p50 ${m.detect_to_gcs_p50_s ?? '–'} s · p95 ${m.detect_to_gcs_p95_s ?? '–'} s`, { sub: 'report + image, detection to GCS' }),
     row('Route to the GCS', pct(m.connectivity), { sub: 'share of airborne time' })],
    [row('Line steps flown', `${m.relay_reallocations ?? '–'}`, { sub: `${m.planned_reallocations ?? '–'} planned` }),
     row('Downtime', `${m.downtime_s ?? '–'} drone-s`, { sub: `summed over the drones · ${m.outages ?? 0} outages · longest ${m.longest_outage_s ?? 0} s` })],
    losses.length ? losses.map((x) => { const w = lossWords(x); return row(`${uavName(x.drone)} lost at T+${fmtT(x.t)}`, w.v, { sub: w.sub, ok: w.ok }); })
      : [row('Losses', 'no loss', { sub: 'no aircraft lost' })],
    [row('Closest pair', minSep != null ? `${minSep.toFixed(1)} m` : '–', { sub: `against R_SAFE ${num(p.r_safe_m)} m`, ok: minSep != null ? (sep?.ok ?? minSep >= p.r_safe_m) : null }),
     row('Longest sortie', sortie ? sortie.value : '–', { sub: `against T_MAX ${num(p.t_max_battery_s / 60)} min`, ok: sortie?.ok ?? null }),
     uv ? row('Collisions', 'from the pose log afterwards') : row('Collisions', m.collisions, { ok: m.collisions === 0 }),
     row('Fence exits', uv ? (fence?.num?.exits ?? '–') : m.geofence_exits, { ok: uv ? (fence?.ok ?? null) : m.geofence_exits === 0 }),
     uv ? row('Flat batteries', 'from the pose log afterwards') : row('Flat batteries', m.out_of_charge, { ok: m.out_of_charge === 0 })],
  ];
  const criteria = crit.map((c, i) => ({ ...c, rows: blocks[i] || [] }));
  const dist = (st.run_disturbances ?? st.disturbances ?? []).map((d) => ({ t: d.t, text: bannerWhat(d) }));
  const emerg = (st.emergencies || []).map((e) => ({ t: e.t, text: `(${num(e.x)}, ${num(e.y)}) marked at T+${fmtT(e.t ?? 0)}`,
    covered: e.covered_t != null ? `covered at T+${fmtT(e.covered_t)}${e.covered_by ? ` by ${uavName(e.covered_by)}` : ''}, ${num(e.covered_t - (e.t ?? 0))} s after` : 'not covered', ok: e.covered_t != null }));
  const pick = (ci, k) => criteria[ci]?.rows.find((r) => r.k.startsWith(k));
  const headline = [pick(0, 'Sites found'), pick(1, 'Reports with image'), pick(1, 'Route to the GCS'), pick(4, 'Closest pair'), pick(4, 'Longest sortie')]
    // "19.6 of 20 min" fits the strip as "19.6 min": its limit is the line under it
    .filter(Boolean).map((r) => ({ k: r.k.replace(/^Reports with image inside/, 'Reports inside'), v: r.v.replace(/ of [\d.]+ (min|m)$/, ' $1'), sub: r.sub, ok: r.ok }));
  const landed = run.find(([k]) => k === 'Last drone landed')?.[1] ?? '–';
  return { title: 'Run report', sub: `${worldName(S.init.scenario)} · seed ${S.init.seed} · ${(S.init.backend || 'twin').toUpperCase()} · over at T+${fmtT(st.t)}`,
    eyebrow: `${(S.init.backend || 'twin').toUpperCase()} · ${worldName(S.init.scenario)} · seed ${S.init.seed}`,
    lede: `${up ? `${up} still up` : `Last drone landed ${landed}`} · mission time ${fmtT(S.init.duration)} · run over at T+${fmtT(st.t)}`,
    headline, src, run, criteria,
    disturbances: dist, emergencies: emerg };
}
// the user's call (2026-11-28): no red on the card; a rule met gets a green dot, anything else stays plain
// the user's call (2026-11-28, 07 D254): no red on the card; a rule met gets a green tick, anything else stays plain
const tick = (ok) => (ok ? '<svg class="rp-tick" viewBox="0 0 12 12" aria-label="met"><path d="M2.5 6.3 5 8.6l4.6-5"/></svg>' : '');
function renderReport(R) {
  $('report-eyebrow').textContent = R.eyebrow; $('report-title').textContent = R.title; $('report-sub').textContent = R.lede;
  const side = (title, meta, body) => `<section class="rp-block"><header><h4>${esc(title)}</h4>${meta != null ? `<span>${esc(meta)}</span>` : ''}</header>${body}</section>`;
  const items = (rows, empty) => (rows.length ? `<ul class="rp-items">${rows.join('')}</ul>` : `<p class="rp-none">${esc(empty)}</p>`);
  const settings = R.run.filter(([k]) => !['World', 'Seed', 'Last drone landed'].includes(k));
  $('report-body').innerHTML =
    // headline strip: the five numbers a reader looks for first, each one a row of the table below
    `<div class="rp-kpis">${R.headline.map((h) => `<div class="rp-kpi"><span>${esc(h.k)}</span><b class="${h.ok ? 'ok' : ''}">${esc(h.v)}</b><small>${esc(h.sub || '')}</small></div>`).join('')}</div>`
    + `<div class="rp-main">`
    // the scored criteria (S48), the scorecard's names and weights, one table
    + `<div class="rp-tablewrap"><table class="rp-table"><caption>Scored criteria <span>${esc(R.src === 'twin judge' ? "from the twin's judge" : 'from our telemetry')}</span></caption>`
    + R.criteria.map((c) => `<tbody><tr class="rp-crit"><th scope="rowgroup">${esc(c.name)}</th><td><span class="rp-w">${esc(c.weight)}</span></td></tr>`
      + c.rows.map((r) => `<tr><th scope="row">${esc(r.k)}${r.sub ? `<small>${esc(r.sub)}</small>` : ''}</th><td class="${r.ok ? 'ok' : ''}" title="from ${esc(r.src)}">${tick(r.ok)}${esc(r.v)}</td></tr>`).join('')
      + '</tbody>').join('')
    + `</table><p class="rp-foot">${esc(R.src === 'twin judge' ? "Every number is the twin judge's (cdawn/eval/metrics.py), the same as the scorecard." : "Every number is from our telemetry, read from the runner's log; the judges' own numbers come from the pose log afterwards.")}</p></div>`
    + `<aside class="rp-side">`
    + side('Run settings', null, `<dl class="rp-dl">${settings.map(([k, v]) => `<dt>${esc(k)}</dt><dd>${esc(v)}</dd>`).join('')}</dl>`)
    + side('Disturbances', String(R.disturbances.length), items(R.disturbances.map((d) => `<li><time>T+${fmtT(d.t)}</time>${esc(d.text)}</li>`), 'None applied in this run.'))
    + side('Emergencies', String(R.emergencies.length), items(R.emergencies.map((e) => `<li><time>T+${fmtT(e.t ?? 0)}</time>${esc(e.text.replace(/ marked at T\+\S+$/, ''))}<small class="${e.ok ? 'ok' : ''}">${esc(e.covered)}</small></li>`), 'None marked in this run.'))
    + `</aside></div>`;
}
function reportText(R) {         // exactly what the card shows, as plain text
  const out = [`C-DAWN ${R.title}`, R.eyebrow, R.lede, '', ...R.headline.map((h) => `${h.k}: ${h.v}`), '', ...R.run.map(([k, v]) => `${k}: ${v}`), ''];
  for (const c of R.criteria) {
    out.push(`${c.name} (${c.weight})`);
    for (const r of c.rows) out.push(`  ${r.k}: ${r.v}${r.ok == null ? '' : r.ok ? '  [ok]' : '  [not met]'}${r.sub ? `  (${r.sub})` : ''}  [from ${r.src}]`);
    out.push('');
  }
  out.push(`Disturbances: ${R.disturbances.length || 'none'}`, ...R.disturbances.map((d) => `  T+${fmtT(d.t)} ${d.text}`));
  out.push('', `Emergencies: ${R.emergencies.length || 'none'}`, ...R.emergencies.map((e) => `  ${e.text} · ${e.covered}`));
  return out.join('\n') + '\n';
}
function openRunReport() {
  if (!S.st || !S.init) return;
  report.data = reportData(S.st); renderReport(report.data);
  $('report-new').hidden = $('run-toggle').disabled;          // uavsim: a run is started on the simulator machine
  $('report').hidden = false; $('report-close').focus();
}
const closeReport = () => { $('report').hidden = true; };
// 07 D256: the mission log buttons (Log tab, report card) follow the run. A draft has no run, so no log: greyed out
// with a hover that says why (a click gave a bare 404 page). During a run the log so far downloads (the organisers'
// log is for diagnosis, S71 (f)); its hover says the end record comes when every drone is down.
function syncLogButtons(st) {
  const state = st.draft ? 'none' : st.ended ? 'done' : 'live';
  if (syncLogButtons.state === state) return; syncLogButtons.state = state;
  for (const id of ['mlog-dl', 'report-log']) {
    const a = $(id); if (!a) continue;
    if (a.dataset.title0 === undefined) a.dataset.title0 = a.title;
    a.classList.toggle('off', state === 'none'); a.setAttribute('aria-disabled', String(state === 'none'));
    if (state === 'none') a.removeAttribute('href'); else a.setAttribute('href', '/download/mission_log.zip');
    a.title = state === 'none' ? 'No run yet: the mission log starts when a run is launched'
      : state === 'live' ? `The mission log so far: the run is still going, so it has no end record yet. ${a.dataset.title0}` : a.dataset.title0;
  }
}
function checkReport(st) {
  const over = !!st.ended && !st.draft;
  $('btn-report').hidden = !over;
  if (!over) { if (!$('report').hidden) closeReport(); return; }
  // once per run (keyed by the run's version), when the slow numbers are as recent as the run's end
  if (report.shown !== S.init.version && S.slow && S.slow.t >= st.t - 1) { report.shown = S.init.version; openRunReport(); }
}
$('btn-report').addEventListener('click', () => openRunReport());
$('report-x').addEventListener('click', closeReport);
$('report-close').addEventListener('click', closeReport);
$('report').addEventListener('click', (e) => { if (e.target === $('report')) closeReport(); });
$('report-new').addEventListener('click', (e) => { e.stopPropagation(); closeReport(); runOpen(true); $('f-fleet').focus(); });
$('report-dl').addEventListener('click', () => {
  if (!report.data) return;
  const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([reportText(report.data)], { type: 'text/plain' }));
  a.download = `report_${S.init.scenario}_seed${S.init.seed}_T${Math.round(S.st?.t ?? 0)}.txt`; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 1000);
});

function connect() {
  ws = new WebSocket(`${location.protocol === 'https:' ? 'wss' : 'ws'}://${location.host}/ws`);
  ws.onmessage = async (ev) => {
    const m = JSON.parse(ev.data);
    if (m.type === 'init') {
      S.building = true;                                         // state for the new run waits for its scene
      if (load.on) { load.step('scene'); load.note(''); $('loader-sub').textContent = `${worldName(m.scenario)} · seed ${m.seed}`; load.show(); await nextPaint(); }
      try { onInit(m); } finally { S.building = false; load.done(); }
    }
    else if (m.type === 'progress') { if (load.on) load.step(m.step); }
    else if (m.type === 'waiting') { $('live-text').textContent = 'WAITING FOR RUNNER'; if (load.on) load.note(m.text); else toast(m.text); }
    // a state that arrives while the scene builds is dropped, but its log lines are kept: the first state after a
    // page load carries the run's last 80 lines, and the server will not send them again (07 D219)
    else if (S.building) { if (m.type === 'state' && m.log?.length) (S.heldLog ||= []).push(...m.log); return; }
    else if (m.type === 'state' && S.init) onState(m);
    else if (m.type === 'slow' && S.init) onSlow(m);
    else if (m.type === 'ack' && m.error) { if (m.cmd === 'reset' && load.on) load.fail(m.error); else toast(m.error); }
    else if (m.type === 'ack' && m.added) toast(`${uavName(m.added)} added on the next free pad`);
  };
  ws.onclose = () => {
    $('live-text').textContent = 'RECONNECTING'; $('live').className = 'live';
    if (load.on) { load.lost = true; load.note('Connection lost, reconnecting…'); }
    setTimeout(connect, 1500);
  };
  ws.onopen = () => { if (load.on && load.lost) { load.lost = false; load.note(''); } };
}

// ------------------------------------------------------------------ interaction
function select(name) { S.sel = name; if (director.active && fleet.has(name)) director.follow(fleet.get(name)); if (S.st) { renderSel(S.st); renderSwarm(S.st); updatePaths(S.st); for (const A of fleet.values()) A.halo.visible = A.name === name; } }
const ray = new THREE.Raycaster(), mouse = new THREE.Vector2();
let down = null;
canvas.addEventListener('pointerdown', (e) => { down = { x: e.clientX, y: e.clientY }; });
canvas.addEventListener('pointerup', (e) => {
  if (!down || Math.hypot(e.clientX - down.x, e.clientY - down.y) > 5) { down = null; return; }
  down = null;
  const r = canvas.getBoundingClientRect(), px = e.clientX - r.left, py = e.clientY - r.top;
  if (S.mode === 'select') {                       // nearest aircraft on screen within a finger-sized radius
    let best = null, bd = 26;
    for (const A of fleet.values()) { _v.copy(A.root.position).project(camera); if (_v.z > 1) continue; const d = Math.hypot((_v.x * 0.5 + 0.5) * r.width - px, (-_v.y * 0.5 + 0.5) * r.height - py); if (d < bd) { bd = d; best = A.name; } }
    select(best); return;
  }
  mouse.set((px / r.width) * 2 - 1, -(py / r.height) * 2 + 1); ray.setFromCamera(mouse, camera);
  const hit = T && ray.intersectObject(T.mesh)[0]; if (!hit) return;
  placeAt(hit.point.x, -hit.point.z);
});
function placeAt(x, y) {                           // a click on the 3D terrain or the map in emergency mode
  if (S.mode === 'emergency') { send({ cmd: 'emergency', x, y }); toast(`Emergency reported at (${x.toFixed(0)}, ${y.toFixed(0)})`); }
  setMode('select');
}
// 3D | Map (07 D177): the same state drawn flat and north-up; the 3D view stops drawing while the map shows
function setView(v) {
  if (v === 'map') { if (document.body.classList.contains('cinema')) setCinema(false); if (S.cam === 'follow') setCam('auto'); }
  map.setActive(v === 'map'); document.body.classList.toggle('mapview', v === 'map');
  document.querySelectorAll('#viewmode button').forEach((b) => b.classList.toggle('on', b.dataset.view === v));
}
document.querySelectorAll('#viewmode button').forEach((b) => b.addEventListener('click', () => setView(b.dataset.view)));
function setMode(m) {
  S.mode = m; viewport.classList.toggle('aim', m !== 'select');
  const em = $('btn-emergency'); em.classList.toggle('on', m === 'emergency'); em.textContent = m === 'emergency' ? 'Cancel' : 'Add emergency';
  $('mode-hint').textContent = m === 'emergency' ? 'Click the map where the new emergency was reported. It becomes the top-priority task. Esc cancels.' : '';
}
// one toggle (07 D217): armed for one click on the map, then back to selecting; clicking it again cancels
$('btn-emergency').addEventListener('click', () => setMode(S.mode === 'emergency' ? 'select' : 'emergency'));
document.querySelectorAll('#cambar button').forEach((b) => b.addEventListener('click', () => setCam(b.dataset.cam)));
$('followbar').innerHTML = Object.entries(SHOTS).map(([k, s]) => `<button data-shot="${k}" title="Key ${s.key}">${s.label}</button>`).join('') +
  '<span class="sep"></span><button id="follow-prev" title="Previous aircraft ( [ )">‹</button><button id="follow-next" title="Next aircraft ( ] )">›</button>' +
  '<span class="sep"></span><button id="follow-auto" title="Auto director: changes shot and aircraft by itself (A)">Auto</button><button id="follow-cinema" title="Cinema view: hide the panels (C)">Cinema</button>';
document.querySelectorAll('#followbar [data-shot]').forEach((b) => b.addEventListener('click', () => { director.auto = false; director.setShot(b.dataset.shot); }));
$('follow-prev').addEventListener('click', () => followStep(-1));
$('follow-next').addEventListener('click', () => followStep(1));
$('follow-auto').addEventListener('click', () => { director.auto = !director.auto; director.tShot = 0; renderFollowBar(); });
$('follow-cinema').addEventListener('click', () => setCinema(!document.body.classList.contains('cinema')));
canvas.addEventListener('wheel', (e) => { if (S.cam !== 'follow') return; e.preventDefault(); director.zoom = Math.min(3, Math.max(0.4, director.zoom * (e.deltaY > 0 ? 1.1 : 0.9))); }, { passive: false });
canvas.addEventListener('pointermove', (e) => { if (S.cam === 'follow' && down && Math.hypot(e.clientX - down.x, e.clientY - down.y) > 12) { down = null; setCam('free'); } });
// on a draft (the page's world, no line planned yet) Launch plans the run with New run's settings and flies it
$('btn-play').addEventListener('click', () => (S.st?.draft ? startRun(true) : send({ cmd: S.st?.paused ? 'resume' : 'pause' })));
$('speeds').innerHTML = SPEEDS.map((s) => `<button data-s="${s}">×${s}</button>`).join('');
document.querySelectorAll('#speeds button').forEach((b) => b.addEventListener('click', () => send({ cmd: 'speed', value: Number(b.dataset.s) })));
const runOpen = (on) => { $('runform').hidden = !on; $('run-toggle').setAttribute('aria-expanded', String(on)); };
$('run-toggle').addEventListener('click', (e) => { e.stopPropagation(); runOpen($('runform').hidden); });
document.addEventListener('click', (e) => { if (!$('runform').hidden && !e.target.closest('.runwrap')) runOpen(false); });
function startRun(fly) {                       // New run's Start (stays paused at T+0), or Launch on a draft (flies once built)
  if (load.on) return;                                           // one start at a time
  closeReport();
  if (ws?.readyState !== 1) { toast('Not connected to the console server yet'); return; }
  const val = (id) => ($(id).value === '' ? null : Number($(id).value));
  const sc = $('f-scenario').value, fleet = val('f-fleet');
  // a blank seed on a draft keeps the layout on screen; on a run in force it draws a new one
  const seed = val('f-seed') ?? (S.st?.draft && sc === S.init?.scenario ? S.init.seed : null);
  const params = { R_COMM: val('f-rcomm'), R_SAFE: val('f-rsafe'), T_MAX_BATTERY: val('f-tmax') };
  send({ cmd: 'reset', scenario: sc, seed, fleet, params, start: fly });
  runOpen(false);
  const set = [params.R_COMM != null && `R_COMM ${params.R_COMM} m`, params.R_SAFE != null && `R_SAFE ${params.R_SAFE} m`,
               params.T_MAX_BATTERY != null && `T_MAX ${params.T_MAX_BATTERY} min`].filter(Boolean);
  load.start(fly ? 'Planning the mission' : 'Starting a new run',
             [worldName(sc), `seed ${seed ?? 'random'}`, fleet ? `${fleet} aircraft` : null, ...set].filter(Boolean).join(' · '), 'run');
}
$('runform').addEventListener('submit', (e) => { e.preventDefault(); startRun(false); });
function openReport(key) {                        // a site clicked in the 3D view or on the map: its card in Reports
  document.querySelector('#tabs button[data-tab="reports"]')?.click();
  const li = document.querySelector(`#reports li[data-site="${CSS.escape(key)}"]`); if (!li) return;
  li.scrollIntoView({ block: 'nearest', behavior: 'smooth' }); li.classList.remove('flash'); void li.offsetWidth; li.classList.add('flash');
}
labelLayer.addEventListener('click', (e) => { const el = e.target.closest('[data-site]'); if (el) openReport(el.dataset.site); });
document.querySelectorAll('#tabs button').forEach((b) => b.addEventListener('click', () => {
  document.querySelectorAll('#tabs button').forEach((x) => x.classList.toggle('on', x === b));
  document.querySelectorAll('.tabpane').forEach((p) => (p.hidden = p.dataset.pane !== b.dataset.tab));
}));
$('sel-frame').addEventListener('click', () => frameDrone(S.sel));
$('sel-fail').addEventListener('click', () => send({ cmd: 'fail_uav', name: S.sel }));
$('sel-radio').addEventListener('click', () => { const d = S.st?.drones.find((x) => x.name === S.sel); send({ cmd: 'radio', name: S.sel, on: !(d?.radio) }); });
document.querySelectorAll('[data-act]').forEach((b) => b.addEventListener('click', () => {
  const a = b.dataset.act, st = S.st;
  const need = () => { if (!S.sel) { toast('Select an aircraft first'); return false; } return true; };
  if (a === 'fail_role') send({ cmd: 'fail_role', role: b.dataset.role });
  else if (a === 'gcs_outage') send({ cmd: 'gcs_outage', on: !!st?.gcs_up });
}));
const slider = (id, name, conv) => {
  const el = $(id);
  el.addEventListener('pointerdown', () => (S.dragging = id));
  el.addEventListener('change', () => { S.dragging = null; send({ cmd: 'set_param', name, value: conv(Number(el.value)) }); });
};
// QA Q33's "slider between 0 and 1": position 0 is a rate of 0, then log steps from the scenario's console.ber_slider
// [lo, hi, steps a decade]; number box, presets and slider all show the rate in force (syncControls)
function berToPos(v) {
  if (!S.berSlider || !(v > 0)) return 0;
  const [lo, hi, k] = S.berSlider;
  return Math.max(1, Math.min(Math.round(Math.log10(hi / lo) * k) + 1, Math.round(Math.log10(v / lo) * k) + 1));
}
function posToBer(i) {
  if (!S.berSlider) return 0;
  const [lo, , k] = S.berSlider;
  return i <= 0 ? 0 : Number((lo * 10 ** ((i - 1) / k)).toPrecision(2));
}
$('s-ber').addEventListener('pointerdown', () => (S.dragging = 's-ber'));
$('s-ber').addEventListener('input', (e) => { const v = posToBer(Number(e.target.value)); $('n-ber').value = v > 0 ? v.toExponential(1) : '0'; });
$('s-ber').addEventListener('change', (e) => { S.dragging = null; send({ cmd: 'set_param', name: 'ber', value: posToBer(Number(e.target.value)) }); });
$('n-ber').addEventListener('keydown', (e) => {
  if (e.key !== 'Enter') return;
  const v = Number($('n-ber').value);
  if (!Number.isFinite(v) || v < 0 || v > 1) { toast('Bit error rate: a number from 0 to 1, e.g. 3e-4'); return; }
  send({ cmd: 'set_param', name: 'ber', value: v }); $('n-ber').blur();
});
slider('s-rcomm', 'r_comm', (v) => v);
slider('s-rsafe', 'r_safe', (v) => v);
slider('s-tmax', 't_max_battery_min', (v) => v);
slider('s-loss', 'loss', (v) => v / 100);
$('s-loss').addEventListener('input', (e) => ($('v-loss').textContent = `${e.target.value} %`));
$('judge').addEventListener('change', (e) => send({ cmd: 'judge_view', on: e.target.checked }));
$('layers-toggle').addEventListener('click', () => { const b = document.querySelector('.layers-body'); b.hidden = !b.hidden; $('layers-toggle').textContent = `${b.hidden ? '▸' : '▾'} Layers`; });
document.querySelectorAll('[data-layer]').forEach((c) => c.addEventListener('change', () => { S.layers[c.dataset.layer] = c.checked; applyLayers(c.dataset.layer); }));
function setLabelMode(m) {
  S.labelMode = m; try { localStorage.setItem('cdawn.labelmode', m); } catch { /* storage blocked */ }
  document.querySelectorAll('#labelmode button').forEach((b) => b.classList.toggle('on', b.dataset.lm === m));
  if (S.st) { updateDrones(S.st); updateSites(S.st); }
}
document.querySelectorAll('#labelmode button').forEach((b) => b.addEventListener('click', () => setLabelMode(b.dataset.lm)));
setLabelMode(S.labelMode);
document.querySelectorAll('#forest-mode button').forEach((b) => b.addEventListener('click', () => {
  S.forest = b.dataset.forest; document.querySelectorAll('#forest-mode button').forEach((x) => x.classList.toggle('on', x === b));
  setForestMode(G.trees, F, S.forest); stage.refreshShadows();
}));
$('sun-elev').addEventListener('input', (e) => { const v = Number(e.target.value); $('sun-elev-v').textContent = `${v}°`; stage.setSun(v, stage.sunAzim); });
function applyLayers(changed) {
  G.links.visible = S.layers.links; G.slots.visible = S.layers.slots; G.fp.visible = fpFill.visible = S.layers.footprints; G.paths.visible = S.layers.paths;
  const cinema = document.body.classList.contains('cinema');          // cinema view shows the scene itself: no data tints
  shared.uBeliefOn.value = S.layers.belief && !cinema ? 1 : 0; shared.uKnownOn.value = S.layers.canopy && !cinema ? 1 : 0;
  shared.uContourOn.value = S.layers.contours && !cinema ? 1 : 0;
  if (changed === 'shadows') stage.setShadows(S.layers.shadows);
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
  if (['INPUT', 'SELECT', 'TEXTAREA'].includes(e.target.tagName)) return;
  if (e.code === 'Space') { e.preventDefault(); $('btn-play').click(); }
  if (e.code === 'Escape') { if (!$('report').hidden) { closeReport(); return; } if ($('loader').classList.contains('err')) { load.dismiss(); return; } if (document.body.classList.contains('cinema')) { setCinema(false); return; } if (S.cam === 'follow') { setCam('free'); return; } select(null); setMode('select'); runOpen(false); }
  if (e.code === 'KeyF' && !map.active) setCam(S.cam === 'follow' ? 'free' : 'follow');
  if (e.code === 'KeyC' && !map.active) setCinema(!document.body.classList.contains('cinema'));
  if (e.code === 'KeyM') setView(map.active ? '3d' : 'map');
  if (S.cam === 'follow') {
    const shot = Object.keys(SHOTS).find((k) => SHOTS[k].key === e.key);
    if (shot) { director.auto = false; director.setShot(shot); }
    if (e.code === 'KeyA') { director.auto = !director.auto; director.tShot = 0; renderFollowBar(); }
    if (e.code === 'BracketLeft') followStep(-1);
    if (e.code === 'BracketRight') followStep(1);
  }
});

window.cdawn = { S, G, stage, shared, director, map, get T() { return T; }, get F() { return F; } };   // console/debug handle
setMode('select');
stage.resize();
animate();
load.start('Loading the mission', location.host, 'load');
await loadIris().catch((e) => console.warn('organisers\' Iris not used:', e));   // U16; the glyph if it fails
connect();
