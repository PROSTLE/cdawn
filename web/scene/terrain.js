// Terrain: mesh from the twin's height raster, ground texture derived from that raster (elevation,
// slope) and from the tree list (crown cover), a horizon skirt, and draped boundary lines.
// Inputs are the server's init message only; nothing about the world is typed here.
import * as THREE from 'three';
import { w2t, patchMaterial, shared, rng32 } from './core.js';

const dec = (b64, Type) => { const bin = atob(b64); const buf = new Uint8Array(bin.length); for (let i = 0; i < bin.length; i++) buf[i] = bin.charCodeAt(i); return new Type(buf.buffer); };
const smooth = (a, b, x) => { const t = Math.min(Math.max((x - a) / (b - a), 0), 1); return t * t * (3 - 2 * t); };
const TEX_MAX = 2048;                                    // texture budget (pixels on the long side)

// ground palette, sRGB 0..255
const PAL = { meadowLow: [96, 132, 62], meadowHigh: [154, 158, 88], litter: [58, 66, 40], rock: [132, 124, 108],
              soil: [118, 98, 70], apron: [146, 144, 136], outside: [70, 76, 66] };   // outside the area: dim and grey, so the scored square stands out

/** "Nice" contour interval giving roughly 8-14 lines over the relief (1-2-5 series). */
export function contourStep(relief) {
  if (!(relief > 0)) return 0;
  const raw = relief / 10, mag = Math.pow(10, Math.floor(Math.log10(raw))), f = raw / mag;
  return (f < 1.5 ? 1 : f < 3.5 ? 2 : f < 7.5 ? 5 : 10) * mag;
}

export function buildTerrain(init, group) {
  const t = init.terrain, H = dec(t.h, Float32Array), { nx, ny, res, x0, y0 } = t;
  let hmin = Infinity, hmax = -Infinity; for (const v of H) { if (v < hmin) hmin = v; if (v > hmax) hmax = v; }
  const X1 = x0 + (nx - 1) * res, Y1 = y0 + (ny - 1) * res;
  const hAt = (i, j) => H[Math.min(Math.max(i, 0), nx - 1) * ny + Math.min(Math.max(j, 0), ny - 1)];

  function groundAt(x, y) {
    const fi = (x - x0) / res, fj = (y - y0) / res;
    const i = Math.min(Math.max(Math.floor(fi), 0), nx - 2), j = Math.min(Math.max(Math.floor(fj), 0), ny - 2);
    const a = Math.min(Math.max(fi - i, 0), 1), b = Math.min(Math.max(fj - j, 0), 1);
    return H[i * ny + j] * (1 - a) * (1 - b) + H[(i + 1) * ny + j] * a * (1 - b) + H[i * ny + j + 1] * (1 - a) * b + H[(i + 1) * ny + j + 1] * a * b;
  }
  function slopeAt(x, y) { const d = res; return Math.hypot(groundAt(x + d, y) - groundAt(x - d, y), groundAt(x, y + d) - groundAt(x, y - d)) / (2 * d); }

  // ---- mesh
  const pos = new Float32Array(nx * ny * 3), uv = new Float32Array(nx * ny * 2);
  for (let i = 0; i < nx; i++) for (let j = 0; j < ny; j++) {
    const k = i * ny + j; pos.set([x0 + i * res, H[k], -(y0 + j * res)], k * 3); uv.set([i / (nx - 1), j / (ny - 1)], k * 2);
  }
  const idx = new Uint32Array((nx - 1) * (ny - 1) * 6); let q = 0;
  for (let i = 0; i < nx - 1; i++) for (let j = 0; j < ny - 1; j++) {
    const a = i * ny + j, b = (i + 1) * ny + j, c = i * ny + j + 1, d = (i + 1) * ny + j + 1;
    idx.set([a, b, c, b, d, c], q); q += 6;                               // counter-clockwise seen from above
  }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.BufferAttribute(pos, 3)); geo.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
  geo.setIndex(new THREE.BufferAttribute(idx, 1)); geo.computeVertexNormals();

  // ---- ground texture from elevation, slope and crown cover
  const sx = X1 - x0, sy = Y1 - y0, ppm = Math.min(1.5, TEX_MAX / Math.max(sx, sy));
  const W = Math.max(2, Math.round(sx * ppm)), Ht = Math.max(2, Math.round(sy * ppm));
  const cover = new Float32Array(W * Ht);
  const tr = dec(init.trees.data, Float32Array), nT = init.trees.n;
  for (let k = 0; k < nT; k++) {                                          // splat every crown (soft disc)
    const cx = (tr[k * 7] - x0) * ppm, cy = (tr[k * 7 + 1] - y0) * ppm, r = tr[k * 7 + 4] * ppm * 1.15;
    const ia = Math.max(0, Math.floor(cx - r)), ib = Math.min(W - 1, Math.ceil(cx + r));
    const ja = Math.max(0, Math.floor(cy - r)), jb = Math.min(Ht - 1, Math.ceil(cy + r));
    for (let i = ia; i <= ib; i++) for (let j = ja; j <= jb; j++) {
      const d = Math.hypot(i - cx, j - cy) / r; if (d < 1) { const o = j * W + i; cover[o] = Math.min(1, cover[o] + (1 - d * d) * 0.9); }
    }
  }
  const rnd = rng32(init.seed ^ 0x9e3779b9), NG = 64, lattice = new Float32Array(NG * NG); for (let i = 0; i < NG * NG; i++) lattice[i] = rnd();
  const vnoise = (u, v) => {                                              // tiling value noise for ground grain
    const iu = Math.floor(u), iv = Math.floor(v), fu = u - iu, fv = v - iv, a = fu * fu * (3 - 2 * fu), b = fv * fv * (3 - 2 * fv);
    const L = (i, j) => lattice[(((j % NG) + NG) % NG) * NG + (((i % NG) + NG) % NG)];
    return L(iu, iv) * (1 - a) * (1 - b) + L(iu + 1, iv) * a * (1 - b) + L(iu, iv + 1) * (1 - a) * b + L(iu + 1, iv + 1) * a * b;
  };
  const cv = document.createElement('canvas'); cv.width = W; cv.height = Ht;
  const ctx = cv.getContext('2d'), img = ctx.createImageData(W, Ht), D = img.data;
  const [ex0, ex1, ey0, ey1] = init.extent, [gx, gy] = init.gcs, relief = Math.max(hmax - hmin, 1e-6);
  const mix = (a, b, f) => [a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f, a[2] + (b[2] - a[2]) * f];
  for (let j = 0; j < Ht; j++) for (let i = 0; i < W; i++) {
    const x = x0 + i / ppm, y = y0 + j / ppm, h = groundAt(x, y), sl = slopeAt(x, y);
    const e = relief > 1e-3 ? (h - hmin) / relief : 0.4;
    const n1 = vnoise(x / 23, y / 23), n2 = vnoise(x / 5.1 + 17, y / 5.1 + 5), n3 = vnoise(x / 90 + 3, y / 90 + 41);
    const inside = x >= ex0 && x <= ex1 && y >= ey0 && y <= ey1;
    let c = mix(PAL.meadowLow, PAL.meadowHigh, Math.min(1, Math.max(0, e * 0.85 + (n3 - 0.5) * 0.5)));
    if (!inside) c = mix(c, PAL.outside, 0.8);
    c = mix(c, PAL.soil, smooth(0.62, 0.85, n1) * 0.35);                  // bare patches
    c = mix(c, PAL.rock, smooth(0.24, 0.42, sl + (n2 - 0.5) * 0.08));     // steep ground loses its cover
    c = mix(c, PAL.litter, Math.min(1, cover[j * W + i]) * 0.82);         // leaf litter and shade under crowns
    c = mix(c, PAL.apron, 1 - smooth(init.apron_r * 0.85, init.apron_r * 1.15, Math.hypot(x - gx, y - gy)));
    const g = 0.86 + 0.2 * n2 + 0.08 * (n1 - 0.5);
    const o = ((Ht - 1 - j) * W + i) * 4;                                 // canvas rows run north -> south
    D[o] = c[0] * g; D[o + 1] = c[1] * g; D[o + 2] = c[2] * g; D[o + 3] = 255;
  }
  ctx.putImageData(img, 0, 0);
  const tex = new THREE.CanvasTexture(cv); tex.colorSpace = THREE.SRGBColorSpace; tex.anisotropy = 8; tex.generateMipmaps = true;
  const mat = patchMaterial(new THREE.MeshLambertMaterial({ map: tex }), { contours: true });
  const mesh = new THREE.Mesh(geo, mat); mesh.receiveShadow = true; mesh.castShadow = true; group.add(mesh);
  shared.uContourStep.value = contourStep(hmax - hmin);

  // ---- horizon skirt: the modelled raster ends at its border; beyond it the ground eases to the border's
  // mean level and runs to the haze, tinted as "outside the modelled area"
  const border = [];
  for (let i = 0; i < nx; i++) border.push([i, 0]); for (let j = 1; j < ny; j++) border.push([nx - 1, j]);
  for (let i = nx - 2; i >= 0; i--) border.push([i, ny - 1]); for (let j = ny - 2; j > 0; j--) border.push([0, j]);
  let hb = 0; for (const [i, j] of border) hb += hAt(i, j); hb /= border.length;
  const cxm = (x0 + X1) / 2, cym = (y0 + Y1) / 2, far = Math.max(sx, sy) * 14, ease = Math.max(sx, sy) * 0.22;
  const sp = [], sc = [], si = [], nb = border.length, colIn = new THREE.Color().setRGB(...PAL.outside.map((v) => v / 255), THREE.SRGBColorSpace);
  const colFar = colIn.clone().lerp(new THREE.Color(0x4a5560), 0.6);
  border.forEach(([i, j], k) => {
    const bx = x0 + i * res, by = y0 + j * res, h = hAt(i, j), dx = bx - cxm, dy = by - cym, L = Math.hypot(dx, dy) || 1;
    const p0 = w2t(bx, by, h - 0.05), p1 = w2t(bx + dx / L * ease, by + dy / L * ease, hb + (h - hb) * 0.15), p2 = w2t(bx + dx / L * far, by + dy / L * far, hb);
    sp.push(p0.x, p0.y, p0.z, p1.x, p1.y, p1.z, p2.x, p2.y, p2.z);
    sc.push(colIn.r, colIn.g, colIn.b, colIn.r, colIn.g, colIn.b, colFar.r, colFar.g, colFar.b);
    const a = k * 3, b = ((k + 1) % nb) * 3;
    si.push(a, a + 1, b, b, a + 1, b + 1, a + 1, a + 2, b + 1, b + 1, a + 2, b + 2);
  });
  const sgeo = new THREE.BufferGeometry();
  sgeo.setAttribute('position', new THREE.Float32BufferAttribute(sp, 3)); sgeo.setAttribute('color', new THREE.Float32BufferAttribute(sc, 3));
  sgeo.setIndex(si); sgeo.computeVertexNormals();
  const skirt = new THREE.Mesh(sgeo, new THREE.MeshLambertMaterial({ vertexColors: true, side: THREE.DoubleSide })); skirt.receiveShadow = true; group.add(skirt);

  // ---- draped lines (sampled along the ground so they follow the relief)
  const drape = (pts2, lift, closed = true) => {
    const out = [];
    const n = pts2.length, last = closed ? n : n - 1;
    for (let k = 0; k < last; k++) {
      const [ax, ay] = pts2[k], [bx, by] = pts2[(k + 1) % n], steps = Math.max(1, Math.ceil(Math.hypot(bx - ax, by - ay) / (res * 1.5)));
      for (let s = 0; s < steps; s++) { const f = s / steps, x = ax + (bx - ax) * f, y = ay + (by - ay) * f; out.push(w2t(x, y, groundAt(x, y) + lift)); }
    }
    if (!closed) { const [x, y] = pts2[n - 1]; out.push(w2t(x, y, groundAt(x, y) + lift)); }
    return out;
  };
  const line = (pts, color, { dashed = false, opacity = 1, hud = false } = {}) => {
    const g = new THREE.BufferGeometry().setFromPoints(pts);
    const m = dashed ? new THREE.LineDashedMaterial({ color, dashSize: 7, gapSize: 5, transparent: true, opacity })
                     : new THREE.LineBasicMaterial({ color, transparent: true, opacity });
    if (hud) { m.depthTest = false; }
    const l = new THREE.LineLoop(g, m); if (dashed) l.computeLineDistances(); if (hud) l.renderOrder = 6; group.add(l); return l;
  };
  const rect = ([a, b, c, d]) => [[a, c], [b, c], [b, d], [a, d]];
  line(drape(rect(init.extent), 1.2), 0xffffff, { opacity: 0.85, hud: true });
  const fenceGround = drape(rect(init.fence), 0.8);
  line(fenceGround, 0xff5a52, { dashed: true, opacity: 0.9 });
  // geofence curtain: a faint wall so the fence reads from any angle
  const wallH = (init.world_meta?.canopy_max_m ?? 0) + init.hold_ring_r, wp = [], wc = [], wi = [];
  fenceGround.forEach((p, k) => { wp.push(p.x, p.y, p.z, p.x, p.y + wallH, p.z); wc.push(1, 0.35, 0.32, 0.20, 1, 0.35, 0.32, 0); const a = k * 2, b = ((k + 1) % fenceGround.length) * 2; wi.push(a, b, a + 1, b, b + 1, a + 1); });
  const wgeo = new THREE.BufferGeometry(); wgeo.setAttribute('position', new THREE.Float32BufferAttribute(wp, 3)); wgeo.setAttribute('color', new THREE.Float32BufferAttribute(wc, 4)); wgeo.setIndex(wi);
  const wall = new THREE.Mesh(wgeo, new THREE.MeshBasicMaterial({ vertexColors: true, transparent: true, side: THREE.DoubleSide, depthWrite: false, fog: false })); wall.renderOrder = 3; group.add(wall);
  const ringPts = []; for (let k = 0; k < 96; k++) { const a = (k / 96) * Math.PI * 2; ringPts.push([gx + init.hold_ring_r * Math.cos(a), gy + init.hold_ring_r * Math.sin(a)]); }
  line(drape(ringPts, 0.8), 0xe6edf3, { dashed: true, opacity: 0.55 });

  return { mesh, groundAt, slopeAt, drape, bounds: { x0, x1: X1, y0, y1: Y1, hmin, hmax }, relief: hmax - hmin, contour: shared.uContourStep.value };
}
