// The organisers' look (08 U18, B06): their grass tiles, boundary posts, origin axes and site objects, from
// init.organiser_look (read by the server from their checkout; nothing typed here). Display only.
// Their site objects are drawn where OUR swarm reported a site (state.found), never where the truth puts them:
// the plate at the reported position, the prop marker_offset_m behind it (their layout puts the plate that far along
// the prop's heading; the heading is not known from a report, so the prop is drawn at heading 0).
import * as THREE from 'three';
import { patchMaterial } from './core.js';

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

export function buildOrganiserWorld(init, group, groundAt) {
  const L = init.organiser_look; if (!L) return null;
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
  grass.receiveShadow = true; group.add(grass);
  // boundary posts and the origin post
  const post = L.posts[0], pgeo = new THREE.CylinderGeometry(post.radius, post.radius, post.length, 10);
  const posts = new THREE.InstancedMesh(pgeo, new THREE.MeshLambertMaterial({ color: 0xe8e2d0 }), L.posts.length);
  L.posts.forEach((p, i) => posts.setMatrixAt(i, m4.makeTranslation(p.xyz[0], groundAt(p.xyz[0], p.xyz[1]) + p.xyz[2], -p.xyz[1])));
  posts.castShadow = true; group.add(posts);
  // origin axes (red east, green north, blue up)
  const axes = zUp(); group.add(axes);
  for (const a of L.axes) {
    const m = new THREE.Mesh(new THREE.BoxGeometry(...a.size.map((v) => Math.max(v, 0.08))), new THREE.MeshBasicMaterial({ color: new THREE.Color(...a.rgb) }));
    m.position.set(...a.xyz); axes.add(m);
  }
  return { props: L.props, offset: L.marker_offset_m ?? 0 };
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
  }
}
