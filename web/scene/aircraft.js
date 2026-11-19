// Aircraft glyphs: a quadcopter model, a ground-track marker (stem + disc on the terrain below it)
// and a fading flight trail. Positions, headings and roles come from the server's state messages.
// The model is life-size up close and grows with camera distance so it stays readable at km scale.
import * as THREE from 'three';

const SPAN = 0.55;                    // model arm span (m); the draw scale below is what the eye sees
export const GLYPH = { nearDist: 90, minScale: 1.5, maxScale: 13 };       // scale = clamp(dist / nearDist, min, max)
const TRAIL_N = 220, TRAIL_STEP = 2.5;                                      // points kept; metres between points

const geo = {
  body: new THREE.SphereGeometry(0.16, 16, 10), shell: new THREE.SphereGeometry(0.135, 16, 8, 0, Math.PI * 2, 0, Math.PI / 2),
  arm: new THREE.BoxGeometry(SPAN, 0.028, 0.045), motor: new THREE.CylinderGeometry(0.045, 0.05, 0.07, 10),
  disc: new THREE.CircleGeometry(0.19, 20), blade: new THREE.BoxGeometry(0.36, 0.006, 0.03), nose: new THREE.ConeGeometry(0.05, 0.16, 8),
  skid: new THREE.BoxGeometry(0.34, 0.016, 0.02), cam: new THREE.SphereGeometry(0.05, 10, 8),
  halo: new THREE.TorusGeometry(0.62, 0.03, 8, 40), blob: new THREE.CircleGeometry(1, 28), ring: new THREE.RingGeometry(0.82, 1, 32),
};
const mat = {
  frame: new THREE.MeshLambertMaterial({ color: 0x1b222b }), motor: new THREE.MeshLambertMaterial({ color: 0x0e1217 }),
  disc: new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.16, side: THREE.DoubleSide, depthWrite: false }),
  blade: new THREE.MeshBasicMaterial({ color: 0xe8eef5, transparent: true, opacity: 0.75 }),
  nose: new THREE.MeshBasicMaterial({ color: 0xffffff }), cam: new THREE.MeshLambertMaterial({ color: 0x05070a }),
};

// U16 (B06 step 5): the organisers' Iris (web/vendor/iris, LGPL-3.0, reduced by tools/console_assets.py). Loaded
// once; until it loads, or if it cannot, the glyph below is drawn instead. Model frame x forward, y left, z up.
let IRIS = null;
const flu = (a) => { const out = new Float32Array(a.length); for (let i = 0; i < a.length; i += 3) { out[i] = a[i]; out[i + 1] = a[i + 2]; out[i + 2] = -a[i + 1]; } return out; };
const soup = (a) => { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(flu(a), 3)); g.computeVertexNormals(); return g; };
export async function loadIris() {
  const m = await (await fetch('/static/vendor/iris/mesh.json')).json();
  IRIS = { body: soup(m.body), props: { cw: soup(m.props.cw), ccw: soup(m.props.ccw) }, rotors: m.rotors, legs: m.legs,
           bodyMat: new THREE.MeshLambertMaterial({ color: new THREE.Color(...m.body_rgb).offsetHSL(0, 0, 0.12) }),
           propMat: { cw: new THREE.MeshLambertMaterial({ color: 0x1fbf4a }), ccw: new THREE.MeshLambertMaterial({ color: 0x2f6bff }) },
           legGeo: new THREE.CylinderGeometry(m.legs[0].radius, m.legs[0].radius, m.legs[0].length, 6) };
  for (const r of IRIS.rotors) IRIS.propMat[r.spin].color.setRGB(...r.rgb).offsetHSL(0, 0, 0.1);
  return IRIS;
}

function irisModel(model, tag, shellMat) {
  model.add(tag(new THREE.Mesh(IRIS.body, IRIS.bodyMat)));
  for (const L of IRIS.legs) { const leg = new THREE.Mesh(IRIS.legGeo, IRIS.bodyMat); leg.position.set(L.xyz[0], L.xyz[2], -L.xyz[1]); model.add(leg); }
  const plate = tag(new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.06, 0.012, 16), shellMat)); plate.position.y = 0.055; model.add(plate);
  const rotors = [];
  for (const r of IRIS.rotors) {
    const rotor = new THREE.Group(); rotor.position.set(r.xyz[0], r.xyz[2] + 0.005, -r.xyz[1]);
    const disc = tag(new THREE.Mesh(geo.disc, mat.disc)); disc.rotation.x = -Math.PI / 2; disc.scale.setScalar(0.7);
    rotor.add(disc, new THREE.Mesh(IRIS.props[r.spin], IRIS.propMat[r.spin])); model.add(rotor); rotors.push(rotor);
  }
  return rotors;
}

export function makeAircraft(name, group) {
  const root = new THREE.Group(), model = new THREE.Group(); root.add(model);
  const tag = (m) => { m.userData.name = name; return m; };
  if (IRIS) return finish(name, group, root, model, tag, (shellMat) => irisModel(model, tag, shellMat));
  return finish(name, group, root, model, tag, (shellMat) => glyphModel(model, tag, shellMat));
}

function glyphModel(model, tag, shellMat) {
  const body = tag(new THREE.Mesh(geo.body, mat.frame)); body.scale.set(1, 0.5, 0.78); model.add(body);
  const shell = tag(new THREE.Mesh(geo.shell, shellMat)); shell.scale.set(1, 0.62, 0.78); shell.position.y = 0.035; model.add(shell);
  const nose = new THREE.Mesh(geo.nose, mat.nose); nose.rotation.z = -Math.PI / 2; nose.position.set(0.2, 0.02, 0); model.add(nose);
  const cam = new THREE.Mesh(geo.cam, mat.cam); cam.position.set(0.06, -0.09, 0); model.add(cam);
  const rotors = [];
  for (const a of [Math.PI / 4, (3 * Math.PI) / 4, (5 * Math.PI) / 4, (7 * Math.PI) / 4]) {
    const cx = Math.cos(a), sz = -Math.sin(a), R = SPAN / 2;
    const arm = new THREE.Mesh(geo.arm, mat.frame); arm.scale.x = 0.5; arm.rotation.y = a; arm.position.set(cx * R * 0.5, 0, sz * R * 0.5); model.add(arm);
    const motor = new THREE.Mesh(geo.motor, mat.motor); motor.position.set(cx * R, 0.03, sz * R); model.add(motor);
    const rotor = new THREE.Group(); rotor.position.set(cx * R, 0.075, sz * R);
    const disc = tag(new THREE.Mesh(geo.disc, mat.disc)); disc.rotation.x = -Math.PI / 2; rotor.add(disc, new THREE.Mesh(geo.blade, mat.blade));
    model.add(rotor); rotors.push(rotor);
  }
  for (const side of [-1, 1]) {
    const skid = new THREE.Mesh(geo.skid, mat.frame); skid.position.set(0, -0.1, side * 0.11); model.add(skid);
  }
  return rotors;
}

function finish(name, group, root, model, tag, build) {
  const shellMat = new THREE.MeshLambertMaterial({ color: 0x4aa8ff, emissive: 0x4aa8ff, emissiveIntensity: 0.55 });
  const rotors = build(shellMat);
  const halo = new THREE.Mesh(geo.halo, new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.95, depthTest: false }));
  halo.rotation.x = Math.PI / 2; halo.visible = false; halo.renderOrder = 8; model.add(halo);
  model.traverse((o) => { if (o.isMesh && o !== halo) o.castShadow = false; });

  // ground track: where the aircraft is over the terrain (reads height above ground at a glance)
  const stem = new THREE.Line(new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(), new THREE.Vector3()]),
    new THREE.LineBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.4 }));
  stem.frustumCulled = false;
  const blobMat = new THREE.MeshBasicMaterial({ color: 0x4aa8ff, transparent: true, opacity: 0.85, depthTest: false, side: THREE.DoubleSide });
  const blob = new THREE.Mesh(geo.ring, blobMat); blob.rotation.x = -Math.PI / 2; blob.renderOrder = 5;

  const tpos = new Float32Array(TRAIL_N * 3), tcol = new Float32Array(TRAIL_N * 4), tgeo = new THREE.BufferGeometry();
  tgeo.setAttribute('position', new THREE.BufferAttribute(tpos, 3)); tgeo.setAttribute('color', new THREE.BufferAttribute(tcol, 4)); tgeo.setDrawRange(0, 0);
  const trail = new THREE.Line(tgeo, new THREE.LineBasicMaterial({ vertexColors: true, transparent: true, depthWrite: false })); trail.frustumCulled = false;

  group.add(root, stem, blob, trail);
  const A = { name, root, model, rotors, halo, stem, blob, trail, shellMat, blobMat, target: null, yaw: null, spin: 1, placed: false, parked: false,
    pts: [], color: new THREE.Color(0x4aa8ff), data: null };
  A.setColor = (hex) => { A.color.setHex(hex); shellMat.color.setHex(hex); shellMat.emissive.setHex(hex); blobMat.color.setHex(hex); };
  A.dispose = () => { group.remove(root, stem, blob, trail); stem.geometry.dispose(); tgeo.dispose(); shellMat.dispose(); blobMat.dispose(); halo.material.dispose(); };
  return A;
}

const _d = new THREE.Vector3();
/** Per-frame: ease to the latest reported position, spin rotors, keep glyph scale, stem, disc and trail current. */
export function animateAircraft(A, dt, ease, camera, groundAt, opts) {
  if (!A.target) return;
  const p = A.root.position;
  if (!A.placed || p.distanceTo(A.target) > 60) { p.copy(A.target); A.placed = true; A.pts.length = 0; }   // respawn/teleport: no smear
  else p.lerp(A.target, ease);
  if (A.yaw != null) { let dy = A.yaw - A.model.rotation.y; dy = Math.atan2(Math.sin(dy), Math.cos(dy)); A.model.rotation.y += dy * Math.min(1, dt * 6); }
  for (const r of A.rotors) { r.rotation.y += dt * 46 * A.spin; r.children[0].visible = A.spin > 0; }       // disc blur only when turning
  const dist = camera.position.distanceTo(p); let s = Math.min(Math.max(dist / GLYPH.nearDist, GLYPH.minScale), GLYPH.maxScale);
  if (A.parked) s = Math.max(1, Math.min(s, (opts.padPitch * 0.8) / (SPAN * 1.7)));     // parked: never wider than its pad slot
  A.model.scale.setScalar(s);
  const gz = groundAt(p.x, -p.z), air = p.y - gz > 1.2;
  const sp = A.stem.geometry.attributes.position.array; sp[0] = p.x; sp[1] = p.y; sp[2] = p.z; sp[3] = p.x; sp[4] = gz; sp[5] = p.z;
  A.stem.geometry.attributes.position.needsUpdate = true; A.stem.visible = air && opts.track;
  A.blob.visible = air && opts.track; A.blob.position.set(p.x, gz + 0.4, p.z); A.blob.scale.setScalar(Math.max(1.6, s * 0.34));
  // trail
  const last = A.pts[A.pts.length - 1];
  if (air && (!last || _d.copy(p).sub(last).length() > TRAIL_STEP)) { A.pts.push(p.clone()); if (A.pts.length > TRAIL_N) A.pts.shift(); }
  A.trail.visible = opts.trails && A.pts.length > 1;
  if (A.trail.visible) {
    const P = A.trail.geometry.attributes.position.array, C = A.trail.geometry.attributes.color.array, n = A.pts.length;
    for (let k = 0; k < n; k++) { const v = A.pts[k]; P[k * 3] = v.x; P[k * 3 + 1] = v.y; P[k * 3 + 2] = v.z; const f = (k + 1) / n; C[k * 4] = A.color.r; C[k * 4 + 1] = A.color.g; C[k * 4 + 2] = A.color.b; C[k * 4 + 3] = f * f * 0.9; }
    A.trail.geometry.attributes.position.needsUpdate = true; A.trail.geometry.attributes.color.needsUpdate = true; A.trail.geometry.setDrawRange(0, n);
  }
}
