// The organisers' tree meshes (brief B06 step 5, 08 U15): Open Robotics "Oak tree" v7 and "Pine Tree" v6 from Gazebo
// Fuel (CC0 1.0, web/vendor/fuel/*/SOURCE.md), converted once by tools/console_assets.py and served from the image:
// nothing is fetched from outside at run time. Near tiles draw the full meshes instanced; far tiles draw a billboard
// (two crossed quads) whose texture is the mesh rendered once in this browser at load. Display only.
//   uavsim mode: their 726 trees, their positions and yaw, unscaled (init.fuel_trees, read from their roi_forest.sdf)
//   twin mode:   the twin's own trees, each mesh scaled to the twin's height and crown radius for that tree
import * as THREE from 'three';
import { patchMaterial } from './core.js';

const TILES = 4, IMPOSTOR_PX = [128, 192];
const dec = (b64, Type) => { const bin = atob(b64); const buf = new Uint8Array(bin.length); for (let i = 0; i < bin.length; i++) buf[i] = bin.charCodeAt(i); return new Type(buf.buffer); };
const cache = new Map();

/** Load one converted model: its parts as three.js geometry + material, in three's frame (x, z up -> y, -y -> z). */
async function loadModel(path) {
  if (cache.has(path)) return cache.get(path);
  const p = (async () => {
    const meta = await (await fetch(`/static/vendor/${path}/mesh.json`)).json();
    const loader = new THREE.TextureLoader();
    const parts = await Promise.all(meta.parts.map(async (pt) => {
      const n = pt.pos.length / 3, pos = new Float32Array(pt.pos.length);
      for (let i = 0; i < n; i++) { pos[i * 3] = pt.pos[i * 3]; pos[i * 3 + 1] = pt.pos[i * 3 + 2]; pos[i * 3 + 2] = -pt.pos[i * 3 + 1]; }
      const g = new THREE.BufferGeometry();
      g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
      if (pt.uv) g.setAttribute('uv', new THREE.Float32BufferAttribute(pt.uv, 2));
      g.computeVertexNormals();
      const map = pt.texture ? await loader.loadAsync(`/static/vendor/${path}/${pt.texture}`) : null;
      if (map) { map.colorSpace = THREE.SRGBColorSpace; map.wrapS = map.wrapT = THREE.RepeatWrapping; }
      const mat = patchMaterial(new THREE.MeshLambertMaterial({ map, alphaTest: pt.role === 'branch' ? 0.5 : 0,
        side: pt.double_sided ? THREE.DoubleSide : THREE.FrontSide }));
      return { role: pt.role, geo: g, mat };
    }));
    const [lo, hi] = meta.bbox;                       // model frame (z up)
    return { parts, height: hi[2], radius: Math.max(Math.abs(lo[0]), Math.abs(lo[1]), hi[0], hi[1]), triangles: meta.triangles };
  })();
  cache.set(path, p);
  return p;
}

/** Render a model once from the side into a texture, and return a crossed-quad billboard of its size. */
function impostor(renderer, model) {
  // a render target holds linear colour (three tone-maps only the screen): left untagged so it is not decoded again
  const [w, h] = IMPOSTOR_PX, rt = new THREE.WebGLRenderTarget(w, h, { samples: 4 });
  const sc = new THREE.Scene(), grp = new THREE.Group();
  for (const p of model.parts) grp.add(new THREE.Mesh(p.geo, p.mat));
  sc.add(grp, new THREE.AmbientLight(0xffffff, 1.4));
  const sun = new THREE.DirectionalLight(0xffffff, 1.6); sun.position.set(1, 2, 1.5); sc.add(sun);
  const R = model.radius, H = model.height, cam = new THREE.OrthographicCamera(-R, R, H, 0, -50, 50);
  cam.position.set(0, 0, 10); cam.lookAt(0, 0, 0);
  const prev = renderer.getRenderTarget(), clear = renderer.getClearAlpha();
  renderer.setRenderTarget(rt); renderer.setClearColor(0x000000, 0); renderer.clear(); renderer.render(sc, cam);
  renderer.setRenderTarget(prev); renderer.setClearAlpha(clear);
  const quad = (rot) => { const g = new THREE.PlaneGeometry(2 * R, H); g.translate(0, H / 2, 0); g.rotateY(rot); return g; };
  const geo = new THREE.BufferGeometry().copy(quad(0));
  const g2 = quad(Math.PI / 2);
  const merged = new THREE.BufferGeometry();
  for (const k of ['position', 'normal', 'uv']) {
    const a = geo.getAttribute(k), b = g2.getAttribute(k), arr = new Float32Array(a.array.length + b.array.length);
    arr.set(a.array); arr.set(b.array, a.array.length); merged.setAttribute(k, new THREE.BufferAttribute(arr, a.itemSize));
  }
  const ia = geo.index.array, ib = g2.index.array, off = geo.getAttribute('position').count;
  merged.setIndex([...ia, ...Array.from(ib, (v) => v + off)]);
  // the light is baked into the texture: an unlit material, or the quads would be shaded a second time
  const mat = new THREE.MeshBasicMaterial({ map: rt.texture, alphaTest: 0.5, side: THREE.DoubleSide });
  return { geo: merged, mat, target: rt };
}

/** The forest from the organisers' meshes, or null if a species has no mesh (the caller keeps its own forest). */
export async function buildFuelForest(init, group, renderer, groundAt) {
  const SP = { oak: 'fuel/oak_tree_7', pine: 'fuel/pine_tree_6' };
  let trees;                                      // [x, y, z0, yaw, sx, sy, species name]
  if (init.fuel_trees && init.fuel_trees.n) {
    const d = dec(init.fuel_trees.data, Float32Array), names = init.fuel_trees.species;
    trees = Array.from({ length: init.fuel_trees.n }, (_, k) => [d[k * 4], d[k * 4 + 1], groundAt(d[k * 4], d[k * 4 + 1]), d[k * 4 + 2], 1, 1, names[d[k * 4 + 3]]]);
  } else {
    const n = init.trees.n, d = dec(init.trees.data, Float32Array), names = init.trees.species;
    if (!names.every((s) => SP[s])) return null;
    trees = Array.from({ length: n }, (_, k) => [d[k * 7], d[k * 7 + 1], d[k * 7 + 2], (k * 2.399963) % (2 * Math.PI), d[k * 7 + 4], d[k * 7 + 3], names[d[k * 7 + 6]]]);
  }
  const models = {};
  for (const s of new Set(trees.map((t) => t[6]))) { if (!SP[s]) return null; models[s] = await loadModel(SP[s]); }
  const imp = Object.fromEntries(Object.entries(models).map(([s, m]) => [s, impostor(renderer, m)]));
  const forest = { materials: [], count: trees.length, triangles: { hi: 0, lo: 0 }, hMax: 0, tiles: [], update: () => false,
                   source: init.fuel_trees ? 'organisers' : 'twin', dispose: () => Object.values(imp).forEach((x) => x.target.dispose()) };
  for (const m of Object.values(models)) forest.materials.push(...m.parts.map((p) => p.mat));
  forest.materials.push(...Object.values(imp).map((x) => x.mat));
  const [ex0, ex1, ey0, ey1] = init.extent, tw = (ex1 - ex0) / TILES, th = (ey1 - ey0) / TILES, tiles = new Map();
  trees.forEach((t, k) => {
    const ti = Math.min(TILES - 1, Math.max(0, Math.floor((t[0] - ex0) / tw))), tj = Math.min(TILES - 1, Math.max(0, Math.floor((t[1] - ey0) / th)));
    const key = `${ti},${tj}`; let T = tiles.get(key);
    if (!T) tiles.set(key, (T = { centre: new THREE.Vector3(ex0 + (ti + 0.5) * tw, 0, -(ey0 + (tj + 0.5) * th)), by: {}, hi: [], lo: [], near: null }));
    (T.by[t[6]] ??= []).push(k);
  });
  const m4 = new THREE.Matrix4(), q = new THREE.Quaternion(), p = new THREE.Vector3(), s = new THREE.Vector3(), up = new THREE.Vector3(0, 1, 0);
  for (const T of tiles.values()) {
    for (const [sp, ids] of Object.entries(T.by)) {
      const M = models[sp], mats = ids.map((k) => {
        const t = trees[k], fit = forest.source === 'twin';
        p.set(t[0], t[2], -t[1]); q.setFromAxisAngle(up, t[3]);
        s.set(fit ? t[4] / M.radius : 1, fit ? t[5] / M.height : 1, fit ? t[4] / M.radius : 1);
        forest.hMax = Math.max(forest.hMax, fit ? t[5] : M.height);
        return m4.compose(p, q, s).clone();
      });
      const inst = (geo, mat, shadow) => {
        const im = new THREE.InstancedMesh(geo, mat, ids.length);
        mats.forEach((mm, i) => im.setMatrixAt(i, mm)); im.instanceMatrix.needsUpdate = true;
        im.castShadow = shadow; im.receiveShadow = true; im.computeBoundingSphere(); group.add(im); return im;
      };
      for (const part of M.parts) { const im = inst(part.geo, part.mat, true); im.visible = false; T.hi.push(im); }
      T.lo.push(inst(imp[sp].geo, imp[sp].mat, false));
      forest.triangles.hi += M.triangles * ids.length; forest.triangles.lo += 4 * ids.length;
    }
    T.by = null; forest.tiles.push(T);
  }
  const nearIn = Math.hypot(tw, th) * 1.5, nearOut = nearIn * 1.2;
  forest.update = (camera) => {
    let changed = false;
    for (const T of forest.tiles) {
      const dist = camera.position.distanceTo(T.centre), near = T.near ? dist < nearOut : dist < nearIn;
      if (near !== T.near) { T.near = near; T.hi.forEach((m) => (m.visible = near)); T.lo.forEach((m) => (m.visible = !near)); changed = true; }
    }
    return changed;
  };
  return forest;
}
