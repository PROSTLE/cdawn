// The organisers' look (08 U18, B06): their grass tiles, boundary posts, origin axes and site objects, from
// init.organiser_look (read by the server from their checkout; nothing typed here). Display only.
// Their site objects are drawn where OUR swarm reported a site (state.found), never where the truth puts them:
// the plate at the reported position, the prop marker_offset_m behind it (their layout puts the plate that far along
// the prop's heading; the heading is not known from a report, so the prop is drawn at heading 0).
import * as THREE from 'three';
import { patchMaterial } from './core.js';

// 07 D267: their grass as their own cameras show it, as a factor on the texture. Measured on q3f's frames (mean grass
// 87, 83, 64 against the texture's 131, 124, 95, lit by the light of core.js): the three channels agree.
const THEIR_GRASS = 0.61;
// The ground patch and the apron are a little darker on their camera than their file's colours lit the same way, while
// the pads, the crate and its canopy are not: grey 143 and 129 against 154 and 137 before this factor (flight W1.4 of
// 2026-11-16, frame f005800, taken 20 m over a pad; a grey camera, so the hue is their file's).
const THEIR_PATCH = 0.85, THEIR_APRON = 0.88;

// SDF z-up content inside a group turned so that z-up becomes three's y-up: (x, y, z) -> (x, z, -y)
function zUp() { const g = new THREE.Group(); g.rotation.x = -Math.PI / 2; return g; }
const SHAPE = {
  box: (d) => new THREE.BoxGeometry(d[0], d[1], d[2]),
  cylinder: (d) => new THREE.CylinderGeometry(d[0], d[0], d[1], 20).rotateX(Math.PI / 2),
  capsule: (d) => new THREE.CapsuleGeometry(d[0], d[1], 6, 14).rotateX(Math.PI / 2),
  cone: (d) => new THREE.ConeGeometry(d[0], d[1], 20).rotateX(Math.PI / 2),
  sphere: (d) => new THREE.SphereGeometry(d[0], 16, 12),
};

export function makeProp(spec) {
  const g = zUp();
  for (const p of spec) {
    const make = SHAPE[p.shape]; if (!make) continue;
    const mat = new THREE.MeshLambertMaterial({ color: new THREE.Color(...p.diffuse) });
    if (p.emissive) mat.emissive = new THREE.Color(...p.emissive);
    const m = new THREE.Mesh(make(p.dims), mat);
    m.position.set(p.pose[0], p.pose[1], p.pose[2]);
    m.rotation.set(p.pose[3], p.pose[4], p.pose[5], 'ZYX');            // SDF roll, pitch, yaw (fixed axes)
    m.castShadow = true; m.receiveShadow = true; g.add(m);
  }
  return g;
}

/** Their scene (sky, light, ground patch), only in `uavsim` mode and only when the server read it; else null. */
export function theirScene(init) {
  return init.backend === 'uavsim' && init.organiser_look?.scene || null;
}

/** Their GCS site at the GCS pose, in place of our own pads and shelter; null when it is not to be drawn. */
export function buildGcsSite(init, groundAt) {
  const spec = theirScene(init) && init.organiser_look.gcs_site; if (!spec) return null;
  const [gx, gy] = init.gcs, g = makeProp(spec);
  g.position.set(gx, groundAt(gx, gy), -gy);
  spec.forEach((p, i) => {                          // the apron and the pads on it are centimetres apart: no flicker far out
    const k = p.name === 'apron' ? 1 : p.name.startsWith('pad_') ? 2 : 0, m = g.children[i];
    if (k === 1 && m) m.material.color.multiplyScalar(THEIR_APRON);
    if (k && m) { m.material.polygonOffset = true; m.material.polygonOffsetFactor = -2 * k; m.material.polygonOffsetUnits = -4 * k; m.castShadow = false; }
  });
  return g;
}

/** The ground patch under their GCS and the corridor to the forest (their world.py: terrain_patch), and nothing beyond
 *  it: in their world the rest is the plain background. The twin's ground and skirt are hidden, not removed: the mouse
 *  still picks the ground on them. */
function buildGround(init, scn, group, T) {
  T.mesh.visible = T.skirt.visible = false;
  const t = scn.terrain; if (!t) return null;
  const [gx, gy] = init.gcs, [xa, xb, ya, yb] = t.ground_extent, c = t.clearance_m;
  let x0 = gx - t.margin_m, x1 = gx + t.margin_m, y0 = gy - t.margin_m, y1 = gy + t.margin_m;
  if (gx < xa) x1 = xa - c; else if (gx > xb) x0 = xb + c;
  if (gx < xa || gx > xb) { y0 = Math.min(y0, ya); y1 = Math.max(y1, yb); }
  else if (gy < ya) y1 = ya - c; else if (gy > yb) y0 = yb + c; else return null;
  if (x1 <= x0 || y1 <= y0) return null;
  const mat = patchMaterial(new THREE.MeshLambertMaterial({ color: new THREE.Color(...t.diffuse).multiplyScalar(THEIR_PATCH) }));
  mat.polygonOffset = true; mat.polygonOffsetFactor = 2; mat.polygonOffsetUnits = 8;
  const m = new THREE.Mesh(new THREE.PlaneGeometry(x1 - x0, y1 - y0).rotateX(-Math.PI / 2), mat);
  m.position.set((x0 + x1) / 2, T.groundAt(gx, gy) - t.top_below_m, -(y0 + y1) / 2); m.receiveShadow = true; group.add(m);
  return m;
}

/** Backdrop only (07 D271): plain ground carried on to the haze. It is a little under their ground and dimmer and cooler, so the
 *  edge of the modelled world stays readable; the mouse does not pick it. */
const FAR_SPANS = 9, FAR_BELOW_M = 1, FAR_DIM = 0.5, FAR_COOL = new THREE.Color(0x3c4a52);
function buildFarGround(init, group, T, mean) {
  const [ax, bx, ay, by] = init.extent, span = Math.hypot(bx - ax, by - ay);
  const mat = new THREE.MeshLambertMaterial({ color: mean.clone().multiplyScalar(FAR_DIM).lerp(FAR_COOL, 0.55) });
  mat.polygonOffset = true; mat.polygonOffsetFactor = 4; mat.polygonOffsetUnits = 16;
  const m = new THREE.Mesh(new THREE.CircleGeometry(span * FAR_SPANS, 96).rotateX(-Math.PI / 2), mat);
  m.position.set((ax + bx) / 2, T.bounds.hmin - FAR_BELOW_M, -(ay + by) / 2); m.receiveShadow = true; m.renderOrder = -5;
  group.add(m);
}
// the grass texture's mean, (131, 124, 95) (07 D267), lit and factored as the tiles are
const GRASS_MEAN = new THREE.Color().setRGB(131 / 255, 124 / 255, 95 / 255, THREE.SRGBColorSpace);

export function buildOrganiserWorld(init, group, groundAt, T = null) {
  const L = init.organiser_look; if (!L) return null;
  const theirs = T && theirScene(init);
  if (theirs) { buildGround(init, theirs, group, T); buildFarGround(init, group, T, GRASS_MEAN.clone().multiplyScalar(THEIR_GRASS)); }
  // ground: their 15 m grass tiles, textured from their own file when the server has it
  const tex = L.grass_png ? new THREE.TextureLoader().load('/organiser/grass.png') : null;
  if (tex) { tex.colorSpace = THREE.SRGBColorSpace; tex.anisotropy = 8; }
  const gmat = patchMaterial(new THREE.MeshLambertMaterial({ map: tex, color: tex ? 0xb4c2ae : 0x5e7444 }));   // their texture, graded darker and greyer so the overlays read (07 D174)
  // drawn in front of the terrain under it whatever the zoom (3 cm apart is below the depth buffer's step far out)
  gmat.polygonOffset = true; gmat.polygonOffsetFactor = -2; gmat.polygonOffsetUnits = -4;
  // Their tiles are grass_tile_m (15 m) wide but laid out at a smaller pitch (14.697 m), all at one height, so
  // neighbours overlap by about 0.3 m and the overlaps flicker (z-fighting). Each tile is drawn at their position
  // and sized to the pitch, so the tiles meet edge to edge; the texture is about 2 % smaller on screen.
  const xs = [...new Set(L.grass_xy.map(([x]) => x))].sort((a, b) => a - b);
  let pitch = L.grass_tile_m;
  for (let i = 1; i < xs.length; i++) pitch = Math.min(pitch, xs[i] - xs[i - 1]);
  const tile = new THREE.PlaneGeometry(pitch, pitch).rotateX(-Math.PI / 2);
  const grass = new THREE.InstancedMesh(tile, gmat, L.grass_xy.length), m4 = new THREE.Matrix4();
  L.grass_xy.forEach(([x, y], i) => grass.setMatrixAt(i, m4.makeTranslation(x, groundAt(x, y) + 0.03, -y)));
  if (theirs && tex) gmat.color.setScalar(THEIR_GRASS);
  grass.receiveShadow = true; group.add(grass);
  // boundary posts and the origin post
  const post = L.posts[0], pgeo = new THREE.CylinderGeometry(post.radius, post.radius, post.length, 10);
  const posts = new THREE.InstancedMesh(pgeo, new THREE.MeshLambertMaterial({ color: theirs ? 0x2a2a2a : 0xe8e2d0 }), L.posts.length);   // no material in their file: near black in their cameras
  L.posts.forEach((p, i) => posts.setMatrixAt(i, m4.makeTranslation(p.xyz[0], groundAt(p.xyz[0], p.xyz[1]) + p.xyz[2], -p.xyz[1])));
  posts.castShadow = true; group.add(posts);
  // origin axes (red east, green north, blue up)
  const axes = zUp(); group.add(axes);
  for (const a of L.axes) {
    const m = new THREE.Mesh(new THREE.BoxGeometry(...a.size.map((v) => Math.max(v, 0.08))), new THREE.MeshBasicMaterial({ color: new THREE.Color(...a.rgb) }));
    m.position.set(...a.xyz); axes.add(m);
  }
  return { props: L.props, offset: L.marker_offset_m ?? 0, plate: theirs ? L.plate : null };
}

/** Their site object for each site our swarm reported (keyed by the report), created once and kept. */
export function updateReportedProps(look, found, group, groundAt, drawn) {
  if (!look) return;
  for (const f of found) {
    const key = `${f.marker_id ?? f.type_class}|${f.xy[0]}|${f.xy[1]}`;
    if (drawn.has(key) || !f.type || !look.props[f.type]) continue;
    const prop = makeProp(look.props[f.type]), [x, y] = f.xy;
    prop.position.set(x - look.offset, groundAt(x - look.offset, y), -y);
    prop.userData.reported = { by: f.drone, t: f.t };
    group.add(prop); drawn.set(key, prop);
    // 07 D267: their plate with the id our swarm decoded, at the position our swarm reported (heading not known: 0)
    if (!look.plate?.ids.includes(f.marker_id)) continue;
    const ptex = new THREE.TextureLoader().load(`/organiser/aruco/${f.marker_id}.png`);
    ptex.colorSpace = THREE.SRGBColorSpace; ptex.anisotropy = 8; ptex.magFilter = THREE.NearestFilter;
    const plate = new THREE.Mesh(new THREE.PlaneGeometry(...look.plate.size_m).rotateX(-Math.PI / 2),
                                 new THREE.MeshLambertMaterial({ map: ptex, polygonOffset: true, polygonOffsetFactor: -4, polygonOffsetUnits: -8 }));
    plate.position.set(x, groundAt(x, y) + look.plate.z_m, -y); plate.receiveShadow = true;
    plate.userData.reported = { by: f.drone, t: f.t, marker_id: f.marker_id };
    group.add(plate); prop.userData.plate = plate;
  }
}
