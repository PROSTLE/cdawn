// Cinematic follow camera (docs/08 §5). Frames one aircraft with a named shot and, in auto mode,
// changes shot and subject by itself. Presentation only: every distance is a multiple of `span`
// (tallest tree + a few belief cells, passed in by the caller from the init message), so nothing
// about the world is typed here.
import * as THREE from 'three';

/** Critically damped spring ("smooth damp", Game Programming Gems 4 ch. 1.10): no overshoot, and the
 *  same motion at any frame rate. `state` = {v} holds the velocity between calls. */
export function smoothDamp(cur, target, state, smoothTime, dt) {
  const omega = 2 / Math.max(smoothTime, 1e-4), x = omega * dt, k = 1 / (1 + x + 0.48 * x * x + 0.235 * x * x * x);
  const change = cur - target, temp = (state.v + omega * change) * dt;
  state.v = (state.v - omega * temp) * k;
  return target + (change + temp) * k;
}
const dampVec = (cur, target, vel, t, dt) => {
  cur.x = smoothDamp(cur.x, target.x, vel.x, t, dt); cur.y = smoothDamp(cur.y, target.y, vel.y, t, dt); cur.z = smoothDamp(cur.z, target.z, vel.z, t, dt);
};
const wrap = (a) => Math.atan2(Math.sin(a), Math.cos(a));

// Shot = where the camera wants to be and what it looks at, in the subject's heading frame.
// f = forward, r = right, u = up, in units of span; fov in degrees; pos/look = smoothing times (s).
export const SHOTS = {
  chase: { label: 'Chase', key: '1', cam: { f: -1.0, r: 0, u: 0.42 }, look: { f: 0.35, r: 0, u: 0 }, fov: 46, pos: 0.9, lookT: 0.35 },
  lead: { label: 'Lead', key: '2', cam: { f: 0.95, r: 0.38, u: 0.16 }, look: { f: 0, r: 0, u: 0 }, fov: 36, pos: 1.1, lookT: 0.3 },
  orbit: { label: 'Orbit', key: '3', orbit: { radius: 0.9, u: 0.34, rate: 0.22 }, look: { f: 0, r: 0, u: 0 }, fov: 40, pos: 0.6, lookT: 0.3 },
  top: { label: 'Top', key: '4', cam: { f: -0.02, r: 0, u: 1.7 }, look: { f: 0.2, r: 0, u: 0 }, fov: 50, pos: 0.8, lookT: 0.4 },
  flyby: { label: 'Fly-by', key: '5', flyby: { f: 1.5, r: 0.5, u: 0.14, leave: 2.3 }, look: { f: 0, r: 0, u: 0 }, fov: 30, pos: 0.01, lookT: 0.25 },
};
const SHOT_SECONDS = [8, 12];            // auto director: how long a shot is held (s)
const BLEND_S = 1.2;                     // same subject, new shot: ease over this; new subject: cut

export class Director {
  constructor(camera, groundAt) {
    this.camera = camera; this.groundAt = groundAt;
    this.subject = null; this.shot = 'chase'; this.auto = false; this.zoom = 1; this.span = 60; this.canopy = 0;
    this.pos = new THREE.Vector3(); this.look = new THREE.Vector3();
    this.vPos = { x: { v: 0 }, y: { v: 0 }, z: { v: 0 } }; this.vLook = { x: { v: 0 }, y: { v: 0 }, z: { v: 0 } };
    this.heading = 0; this.vHead = { v: 0 }; this.vFov = { v: 0 }; this.baseFov = camera.fov;
    this.phase = 0; this.anchor = null; this.side = 1; this.tShot = 0; this.tHold = SHOT_SECONDS[0]; this.blend = 0; this.cut = true;
    this.onChange = null;
  }
  get active() { return this.subject !== null; }
  setWorld(span, canopy, groundAt) { this.span = span; this.canopy = canopy; this.groundAt = groundAt; }

  follow(aircraft) {
    if (aircraft === this.subject) return;
    this.subject = aircraft; this.cut = true; this.anchor = null;
    if (aircraft) this.heading = aircraft.model.rotation.y;
    this.onChange?.();
  }
  setShot(name, { cut = false } = {}) {
    if (!SHOTS[name]) return;
    this.shot = name; this.tShot = 0; this.anchor = null; this.side = -this.side;
    this.tHold = SHOT_SECONDS[0] + Math.random() * (SHOT_SECONDS[1] - SHOT_SECONDS[0]);
    if (cut) this.cut = true; else this.blend = BLEND_S;
    this.onChange?.();
  }
  stop() { this.subject = null; this.camera.fov = this.baseFov; this.camera.updateProjectionMatrix(); this.onChange?.(); }

  /** Desired camera position and look-at point for the current shot. */
  _want(p, speed, dt, out, lookOut) {
    const S = SHOTS[this.shot], sp = this.span * this.zoom, h = this.heading;
    const fx = Math.cos(h), fz = -Math.sin(h), rx = -fz, rz = fx;                       // ENU yaw -> three.js forward / right
    const at = (o, v) => v.set(p.x + (fx * o.f + rx * o.r) * sp, p.y + o.u * sp, p.z + (fz * o.f + rz * o.r) * sp);
    at(S.look, lookOut);
    if (S.look.f) lookOut.addScaledVector(_fwd.set(fx, 0, fz), Math.min(speed * 0.6, sp * 0.3));   // look where it is going
    if (S.orbit) {
      this.phase += S.orbit.rate * dt;
      out.set(p.x + Math.cos(this.phase) * S.orbit.radius * sp, p.y + S.orbit.u * sp, p.z + Math.sin(this.phase) * S.orbit.radius * sp);
    } else if (S.flyby) {
      const gone = this.anchor && this.anchor.distanceTo(p) > S.flyby.leave * sp && _fwd.set(fx, 0, fz).dot(_d.copy(this.anchor).sub(p)) < 0;
      if (!this.anchor || gone) {                                                       // (re)place the fixed camera ahead of the path
        this.side = -this.side;
        this.anchor = at({ f: S.flyby.f, r: S.flyby.r * this.side, u: S.flyby.u }, new THREE.Vector3());
        this.cut = true;
      }
      out.copy(this.anchor);
    } else at(S.cam, out);
    // never inside the ground or the canopy: above the tallest tree, or at least level with a low subject
    const g = this.groundAt(out.x, -out.z);
    out.y = Math.max(out.y, g + 3, Math.min(g + this.canopy + 3, p.y + 0.08 * sp));
  }

  /** Advance one frame. `fleet`: Map name -> aircraft, for the auto director's subject changes. */
  update(dt, fleet) {
    const A = this.subject; if (!A) return;
    const p = A.root.position, d = A.data ?? {}, speed = d.speed ?? 0;
    this.heading += wrap(A.model.rotation.y - this.heading) * (1 - Math.exp(-dt / 0.6));   // eased the short way round
    this._want(p, speed, dt, _pos, _look);
    const S = SHOTS[this.shot];
    if (this.cut) { this.pos.copy(_pos); this.look.copy(_look); for (const k of 'xyz') { this.vPos[k].v = 0; this.vLook[k].v = 0; } this.cut = false; this.blend = 0; }
    else {
      const ease = this.blend > 0 ? BLEND_S * 0.5 : 0;                                   // slower spring while blending between shots
      dampVec(this.pos, _pos, this.vPos, Math.max(S.pos, ease), dt); dampVec(this.look, _look, this.vLook, Math.max(S.lookT, ease * 0.6), dt);
      this.blend = Math.max(0, this.blend - dt);
    }
    let fov = S.fov;
    if (S.flyby) fov = THREE.MathUtils.clamp(THREE.MathUtils.radToDeg(2 * Math.atan(0.42 * this.span / Math.max(this.pos.distanceTo(p), 1))), 12, 55);   // zoom to hold the subject's size
    const cam = this.camera, f = smoothDamp(cam.fov, fov, this.vFov, 0.8, dt);
    if (Math.abs(f - cam.fov) > 1e-3) { cam.fov = f; cam.updateProjectionMatrix(); }
    cam.position.copy(this.pos); cam.lookAt(this.look);

    if (!this.auto) return;
    this.tShot += dt;
    const grounded = (d.state === 'PAD_READY' || d.state === 'CHARGING' || (d.status && d.status !== 'ok'));
    if (grounded && this.tShot > 3) { const nxt = this.nextSubject(fleet); if (nxt) { this.follow(nxt); this.setShot(this._pick(), { cut: true }); } }
    else if (this.tShot > this.tHold) this.setShot(this._pick());
  }
  _pick() { const names = Object.keys(SHOTS).filter((n) => n !== this.shot); return names[Math.floor(Math.random() * names.length)]; }

  /** Next airborne, healthy aircraft after the current subject (wraps). */
  nextSubject(fleet, step = 1) {
    const list = [...fleet.values()].filter((a) => a.data && a.data.status === 'ok' && a.data.state !== 'PAD_READY' && a.data.state !== 'CHARGING');
    if (!list.length) return null;
    const i = list.indexOf(this.subject);
    return list[((i < 0 ? 0 : i + step) + list.length) % list.length];
  }
  /** An event worth cutting to (a detection, a failure): the auto director changes subject. */
  cutTo(aircraft, shot) { if (!this.auto || !aircraft) return; this.follow(aircraft); this.setShot(shot ?? 'orbit', { cut: true }); }
}
const _pos = new THREE.Vector3(), _look = new THREE.Vector3(), _fwd = new THREE.Vector3(), _d = new THREE.Vector3();
