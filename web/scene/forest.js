// Forest: every tree in the twin's list, drawn at its own position, height, crown radius and crown
// depth. Geometry is built in a unit frame (x,z in crown radii, y in tree heights) and scaled per
// instance by the tree's own numbers, so the drawn crown envelope equals the simulated one:
//   round  -> ellipsoid, centre at h - depth/2, semi-axes (r, depth/2)      (world.py, ellipsoid branch)
//   cone   -> apex at h, base radius r at h - depth                         (world.py, cone branch)
// Lobes, tiers, colour jitter and rotation are appearance only and stay inside that envelope.
import * as THREE from 'three';
import { patchMaterial, rng32 } from './core.js';

const dec = (b64, Type) => { const bin = atob(b64); const buf = new Uint8Array(bin.length); for (let i = 0; i < bin.length; i++) buf[i] = bin.charCodeAt(i); return new Type(buf.buffer); };
const VARIANTS = 3, TILES = 4;                           // shape variants per species; culling/LOD tiles per side
const BARK = [0.30, 0.22, 0.15], BARK_CONIFER = [0.26, 0.19, 0.14];

class Builder {
  constructor() { this.p = []; this.c = []; this.f = []; this.i = []; }
  /** Add an indexed part: pts = [[x,y,z],...], cols same length, tris = flat indices, foliage = 0|1. */
  add(pts, cols, tris, foliage) {
    const base = this.p.length / 3;
    pts.forEach((v, k) => { this.p.push(v[0], v[1], v[2]); this.c.push(cols[k][0], cols[k][1], cols[k][2]); this.f.push(foliage); });
    for (const t of tris) this.i.push(base + t);
  }
  build() {
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(this.p, 3));
    g.setAttribute('color', new THREE.Float32BufferAttribute(this.c, 3));
    g.setAttribute('aFoliage', new THREE.Float32BufferAttribute(this.f, 1));
    g.setIndex(this.i); g.computeVertexNormals();
    return g;
  }
}

function mergeVerts(nonIndexed) {
  const src = nonIndexed.attributes.position.array, map = new Map(), pos = [], idx = [];
  for (let v = 0; v < src.length; v += 3) {
    const key = `${src[v].toFixed(4)},${src[v + 1].toFixed(4)},${src[v + 2].toFixed(4)}`;
    let id = map.get(key); if (id === undefined) { id = pos.length / 3; map.set(key, id); pos.push(src[v], src[v + 1], src[v + 2]); }
    idx.push(id);
  }
  return { pos, idx };
}

function trunk(B, yTop, r0, r1, bark, sides = 6) {
  const pts = [], cols = [], tris = [];
  for (let s = 0; s < sides; s++) {
    const a = (s / sides) * Math.PI * 2, cx = Math.cos(a), sz = Math.sin(a);
    pts.push([cx * r0 * 1.35, -0.04, sz * r0 * 1.35], [cx * r1, yTop, sz * r1]);       // root flare, sunk below ground
    cols.push(bark.map((v) => v * 0.8), bark);
    const a0 = s * 2, b0 = ((s + 1) % sides) * 2; tris.push(a0, a0 + 1, b0, b0, a0 + 1, b0 + 1);
  }
  B.add(pts, cols, tris, 0);
}

/** Broadleaf crown: one main lobe + satellites, all inside the unit sphere, mapped to the crown ellipsoid.
 *  lod "hi" = near (finer main lobe, trunk); "lo" = far (coarse lobes, no trunk). */
function roundTree(frac, seed, lod) {
  const rnd = rng32(seed), B = new Builder(), yc = 1 - frac / 2, ry = frac / 2, hi = lod === 'hi';
  if (hi) trunk(B, 1 - frac * 0.72, 0.085, 0.05, BARK);
  const lobes = [{ c: [0, -0.06, 0], r: 0.8, detail: hi ? 1 : 0 }];
  const n = (hi ? 3 : 2) + Math.floor(rnd() * 2), a0 = rnd() * Math.PI * 2;
  for (let k = 0; k < n; k++) {
    const a = a0 + (k / n) * Math.PI * 2 + (rnd() - 0.5) * 0.7, el = -0.25 + rnd() * 0.85, r = 0.4 + rnd() * 0.14, d = 1 - r;
    lobes.push({ c: [Math.cos(a) * Math.cos(el) * d, Math.sin(el) * d, Math.sin(a) * Math.cos(el) * d], r, detail: 0 });
  }
  for (const L of lobes) {
    const ico = new THREE.IcosahedronGeometry(1, L.detail), merged = mergeVerts(ico), P = merged.pos;
    const tint = 0.9 + rnd() * 0.2, pts = [], cols = [];
    for (let v = 0; v < P.length; v += 3) {
      const sc = (0.86 + rnd() * 0.2) * L.r;
      let ex = L.c[0] + P[v] * sc, ey = L.c[1] + P[v + 1] * sc, ez = L.c[2] + P[v + 2] * sc;
      const len = Math.hypot(ex, ey, ez); if (len > 1) { ex /= len; ey /= len; ez /= len; }       // never outside the envelope
      pts.push([ex, yc + ey * ry, ez]);
      const shade = (0.5 + 0.5 * Math.min(Math.max((ey + 1) / 2, 0), 1)) * tint * (0.82 + 0.18 * Math.min(len, 1));
      cols.push([shade, shade, shade]);
    }
    B.add(pts, cols, merged.idx, 1);
    ico.dispose();
  }
  return B.build();
}

/** Conifer: stacked skirts under the cone R(u) = 1 - u (u = 0 at the crown base, 1 at the apex). */
function coneTree(frac, seed, lod) {
  const rnd = rng32(seed), B = new Builder(), y0 = 1 - frac, hi = lod === 'hi';
  const tiers = hi ? 4 + Math.floor(rnd() * 2) : 3, seg = hi ? 8 : 6;
  if (hi) trunk(B, y0 + frac * 0.5, 0.11, 0.06, BARK_CONIFER);
  for (let k = 0; k < tiers; k++) {
    const b = (k / tiers) * 0.94, top = k === tiers - 1 ? 1 : Math.min(1, b + 1.75 / tiers);
    const rb = 1 - b, rt = k === tiers - 1 ? 0 : (1 - top) * 0.45, rot = rnd() * Math.PI, pts = [], cols = [], tris = [];
    const tint = 0.88 + rnd() * 0.2, lo = (0.42 + 0.3 * b) * tint, up = (0.86 + 0.3 * top) * tint;
    for (let s = 0; s < seg; s++) {
      const a = rot + (s / seg) * Math.PI * 2, jag = s % 2 ? 0.8 + rnd() * 0.08 : 0.94 + rnd() * 0.06, droop = s % 2 ? 0 : -0.09 * (top - b);
      pts.push([Math.cos(a) * rb * jag, y0 + frac * Math.max(b + droop, 0), Math.sin(a) * rb * jag]); cols.push([lo, lo, lo]);
      pts.push([Math.cos(a) * rt, y0 + frac * top, Math.sin(a) * rt]); cols.push([up, up, up]);
      const a0 = s * 2, b0 = ((s + 1) % seg) * 2;
      tris.push(a0, a0 + 1, b0); if (rt > 0) tris.push(b0, a0 + 1, b0 + 1);
    }
    if (hi || k === 0) {                                                    // underside, so a tier is never see-through
      const centre = pts.length; pts.push([0, y0 + frac * (b + 0.02), 0]); cols.push([lo * 0.6, lo * 0.6, lo * 0.6]);
      for (let s = 0; s < seg; s++) tris.push(centre, s * 2, ((s + 1) % seg) * 2);
    }
    B.add(pts, cols, tris, 1);
  }
  return B.build();
}

/** Foliage palette (HSL ranges) keyed by crown shape, the only appearance field the twin sends. */
const FOLIAGE = {
  round: { h: [0.22, 0.31], s: [0.42, 0.62], l: [0.25, 0.37], dry: 0.06 },
  cone: { h: [0.36, 0.43], s: [0.32, 0.5], l: [0.16, 0.25], dry: 0.0 },
};

export function buildForest(init, group) {
  const n = init.trees.n, d = dec(init.trees.data, Float32Array), shapes = init.trees.shapes, rnd = rng32(init.seed ^ 0x51ed270b);
  const forest = { material: null, count: n, triangles: { hi: 0, lo: 0 }, hMax: 0, tiles: [], update: () => false };
  if (!n) return forest;
  const [ex0, ex1, ey0, ey1] = init.extent, tw = (ex1 - ex0) / TILES, th = (ey1 - ey0) / TILES;
  // crown depth / height per species, measured from the data (the twin uses one fraction per species)
  const fracSum = shapes.map(() => 0), fracN = shapes.map(() => 0); let hMax = 0;
  for (let k = 0; k < n; k++) { const sp = d[k * 7 + 6], h = d[k * 7 + 3]; fracSum[sp] += d[k * 7 + 5] / h; fracN[sp]++; if (h > hMax) hMax = h; }
  const material = patchMaterial(new THREE.MeshLambertMaterial({ vertexColors: true }), { foliage: true });
  const geos = shapes.map((shape, sp) => {
    const f = fracN[sp] ? fracSum[sp] / fracN[sp] : 0.6, make = shape === 'cone' ? coneTree : roundTree;
    return Array.from({ length: VARIANTS }, (_, v) => { const seed = (init.seed ^ (sp * 7919 + v * 104729 + 13)) >>> 0; return { hi: make(f, seed, 'hi'), lo: make(f, seed, 'lo') }; });
  });
  const tiles = new Map();
  for (let k = 0; k < n; k++) {
    const x = d[k * 7], y = d[k * 7 + 1], sp = d[k * 7 + 6];
    const ti = Math.min(TILES - 1, Math.max(0, Math.floor((x - ex0) / tw))), tj = Math.min(TILES - 1, Math.max(0, Math.floor((y - ey0) / th)));
    const tk = `${ti},${tj}`; let T = tiles.get(tk);
    if (!T) tiles.set(tk, (T = { centre: new THREE.Vector3(ex0 + (ti + 0.5) * tw, 0, -(ey0 + (tj + 0.5) * th)), buckets: new Map(), hi: [], lo: [], near: null }));
    const bk = `${sp},${k % VARIANTS}`; let b = T.buckets.get(bk); if (!b) T.buckets.set(bk, (b = { sp, v: k % VARIANTS, ids: [] })); b.ids.push(k);
  }
  const m4 = new THREE.Matrix4(), q = new THREE.Quaternion(), p = new THREE.Vector3(), s = new THREE.Vector3(), up = new THREE.Vector3(0, 1, 0), c = new THREE.Color();
  for (const T of tiles.values()) {
    let zsum = 0, zn = 0;
    for (const b of T.buckets.values()) {
      const g = geos[b.sp][b.v], hi = new THREE.InstancedMesh(g.hi, material, b.ids.length), pal = FOLIAGE[shapes[b.sp]] ?? FOLIAGE.round;
      b.ids.forEach((k, i) => {
        const x = d[k * 7], y = d[k * 7 + 1], z0 = d[k * 7 + 2], h = d[k * 7 + 3], r = d[k * 7 + 4];
        p.set(x, z0, -y); s.set(r, h, r); q.setFromAxisAngle(up, rnd() * Math.PI * 2); zsum += z0; zn++;
        hi.setMatrixAt(i, m4.compose(p, q, s));
        const tall = h / hMax, u = rnd(), v = rnd();
        c.setHSL(pal.h[0] + (pal.h[1] - pal.h[0]) * u, pal.s[0] + (pal.s[1] - pal.s[0]) * v, pal.l[1] - (pal.l[1] - pal.l[0]) * (0.25 + 0.75 * tall) * (0.6 + 0.4 * rnd()));
        if (rnd() < pal.dry) c.setHSL(0.13 + rnd() * 0.05, 0.4, 0.3);        // the odd dry or flowering crown
        hi.setColorAt(i, c);
      });
      const lo = new THREE.InstancedMesh(g.lo, material, b.ids.length);     // the far LOD shares the instance buffers
      lo.instanceMatrix = hi.instanceMatrix; lo.instanceColor = hi.instanceColor;
      for (const m of [hi, lo]) { m.instanceMatrix.needsUpdate = true; m.instanceColor.needsUpdate = true; m.castShadow = true; m.receiveShadow = true; m.computeBoundingSphere(); m.computeBoundingBox(); group.add(m); }
      hi.visible = false; T.hi.push(hi); T.lo.push(lo);
      forest.triangles.hi += (g.hi.index.count / 3) * b.ids.length; forest.triangles.lo += (g.lo.index.count / 3) * b.ids.length;
    }
    T.centre.y = zn ? zsum / zn : 0; T.buckets = null; forest.tiles.push(T);
  }
  // near tiles draw the detailed trees; hysteresis stops flicker at the boundary
  const nearIn = Math.hypot(tw, th) * 1.5, nearOut = nearIn * 1.2;
  forest.update = (camera) => {
    let changed = false;
    for (const T of forest.tiles) {
      const dist = camera.position.distanceTo(T.centre), near = T.near ? dist < nearOut : dist < nearIn;
      if (near !== T.near) { T.near = near; T.hi.forEach((m) => (m.visible = near)); T.lo.forEach((m) => (m.visible = !near)); changed = true; }
    }
    return changed;
  };
  forest.material = material; forest.hMax = hMax;
  return forest;
}

/** Forest display mode: "full", "ghost" (see-through crowns, so the ground and belief show) or "off". */
export function setForestMode(group, forest, mode) {
  group.visible = mode !== 'off';
  const materials = forest?.materials ?? (forest?.material ? [forest.material] : []); if (!materials.length) return;
  const ghost = mode === 'ghost';
  for (const material of materials) { material.transparent = ghost; material.opacity = ghost ? 0.28 : 1; material.depthWrite = !ghost; material.needsUpdate = true; }
  group.children.forEach((m) => { m.castShadow = !ghost; });
}
