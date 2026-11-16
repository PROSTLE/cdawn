"""Scripted fleet flights for the B03 measurement tools: no agents, no ground truth, no RTL.

`tools/uavsim_scale_test.py` (real-time factor against fleet size) and `tools/uavsim_apron_test.py`
(the apron procedure of 07 D62) fly the organisers' drones directly through `link.py`. Both use
this module so the two share one flight model:

- `Flyer` drives one drone. Take-off and the last metres of the landing are the runner's own
  `Pilot` (arm, NAV_TAKEOFF hand-off, centring over the pad, NAV_LAND); between them the flyer
  sends velocity setpoints toward a target point, capped by the scenario's vehicle limits.
- A drone never moves closer to another airborne drone that is already inside `guard_m`: the
  setpoint becomes a hover and the episode is logged (`guard_hold`). The tools plan their routes so
  this never triggers; when it does, the log shows where the plan was wrong.
- `hold_grid` lays out hold points beyond the apron, `R_SAFE + 10` m apart (B03 step 1).

Every number comes from the scenario, `params.yaml` or the manifest (docs/04).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from types import SimpleNamespace
from typing import Any, Callable

from .runner import AIR, Pilot

# Flyer states
IDLE, LAUNCH, GOTO, DESCEND, LANDED = "IDLE", "LAUNCH", "GOTO", "DESCEND", "LANDED"


@dataclass(frozen=True)
class FlightLimits:
    """Vehicle and planning limits, all from the scenario and the evaluator parameters."""

    cruise_mps: float           # horizontal speed cap
    climb_mps: float
    descent_mps: float
    accel_mps2: float           # braking profile toward a target: v <= sqrt(2 a d)
    gain: float                 # position error -> velocity, 1/s
    tol_m: float                # a target is reached within this (3D, each axis)
    guard_m: float              # never close on an airborne drone nearer than this (3D)
    approach_mps: float         # slowest descent rate just above the landing hand-off height

    @classmethod
    def from_scenario(cls, sc, r_safe_m: float, *, cruise_mps: float | None = None, gain: float,
                      tol_m: float, approach_mps: float, brake_mps2: float | None = None) -> "FlightLimits":
        """`brake_mps2` (default `vehicle.a_max_mps2`) shapes the slow-down toward a target. B03 step 1,
        8 drones: braking at 3 m/s² from 10 m/s, ArduCopter carried a drone 10 m past its hold point."""
        buf = sc.num("policy.separation_buffer_m")
        return cls(cruise_mps if cruise_mps is not None else sc.num("vehicle.v_max_mps"),
                   sc.num("vehicle.climb_max_mps"), sc.num("vehicle.descent_max_mps"),
                   brake_mps2 if brake_mps2 is not None else sc.num("vehicle.a_max_mps2"), gain, tol_m,
                   r_safe_m + buf / 2.0, approach_mps)


def velocity_toward(pos, target, lim: FlightLimits) -> tuple[float, float, float]:
    """Velocity setpoint toward `target`: proportional, capped by cruise speed and a braking
    profile horizontally, by climb and descent rates vertically."""
    ex, ey, ez = target[0] - pos[0], target[1] - pos[1], target[2] - pos[2]
    dh = math.hypot(ex, ey)
    vh = min(lim.cruise_mps, lim.gain * dh, math.sqrt(2.0 * lim.accel_mps2 * dh))
    vx, vy = (ex / dh * vh, ey / dh * vh) if dh > 1e-9 else (0.0, 0.0)
    vz = max(-lim.descent_mps, min(lim.climb_mps, lim.gain * ez))
    return vx, vy, vz


def closing_on(pos, vel, others, guard_m: float) -> str | None:
    """Name of an airborne drone inside `guard_m` that this velocity would close on, else None."""
    for name, q in others:
        d = [q[i] - pos[i] for i in range(3)]
        if math.sqrt(sum(c * c for c in d)) < guard_m and sum(vel[i] * d[i] for i in range(3)) > 0.0:
            return name
    return None


def hold_grid(n: int, *, x0: float, y_centre: float, spacing_m: float, cols: int,
              row_spacing_m: float | None = None) -> list[tuple[float, float]]:
    """`n` hold points in rows of `cols`, `spacing_m` apart across the track and `row_spacing_m`
    (default `spacing_m`) between rows along it, nearest row at `x0`, centred on `y_centre`. Returned in fill order: farthest row first, and in each row the outer columns
    before the inner ones, so a drone flying out at hold height never passes a drone already holding
    (the rows nearer the apron are still empty, and its own row's holders are farther out)."""
    rows = math.ceil(n / cols)
    pts: list[tuple[float, float]] = []
    for r in reversed(range(rows)):
        k = min(cols, n - len(pts))
        ys = [y_centre + (c - (k - 1) / 2.0) * spacing_m for c in range(k)]
        order = sorted(range(k), key=lambda c: -abs(ys[c] - y_centre))
        pts += [(x0 + r * (row_spacing_m or spacing_m), ys[c]) for c in order]
    return pts[:n]


@dataclass
class Flyer:
    """One drone: IDLE → LAUNCH (Pilot take-off) → GOTO target … → DESCEND over its pad →
    (Pilot centring and NAV_LAND) → LANDED. `marks` holds the time of every phase boundary."""

    name: str
    link: Any                        # MavLink
    pilot: Pilot
    lim: FlightLimits
    pad: tuple[float, float, float]
    state: str = IDLE
    target: tuple[float, float, float] | None = None
    descend_r_m: float = 0.0         # descend only while within this of the pad centre
    marks: dict = field(default_factory=dict)
    events: list = field(default_factory=list)
    guard_since: float | None = None
    resp: dict | None = None                              # a pending command-response measurement
    resp_threshold_mps: float = 0.3                       # response = velocity moved this far toward the command
    resp_timeout_s: float = 10.0
    descent_track: list = field(default_factory=list)    # (t, horizontal error, height) while descending
    pad_err_m: float | None = None                        # own telemetry at disarm (judge from the pose bag)

    # ------------------------------------------------------------------ queries
    @property
    def pos(self):
        return self.link.tel.pos

    @property
    def airborne(self) -> bool:
        return self.pilot.airborne

    def height(self) -> float:
        return self.pos[2] - self.pad[2]

    def settled(self) -> bool:
        """At the target and slower than `tol_m` per second: an overshoot is over."""
        v = self.link.tel.vel or (0.0, 0.0, 0.0)
        return self.at_target() and math.sqrt(sum(c * c for c in v)) <= self.lim.tol_m

    def at_target(self) -> bool:
        if self.target is None or self.pos is None:
            return False
        p, q = self.pos, self.target
        return math.hypot(p[0] - q[0], p[1] - q[1]) <= self.lim.tol_m and abs(p[2] - q[2]) <= self.lim.tol_m

    def _ev(self, t: float, ev: str, **kw) -> None:
        self.events.append({"t": round(t, 3), "ev": ev, "drone": self.name, **kw})

    def mark(self, t: float, key: str) -> None:
        if key not in self.marks:
            self.marks[key] = round(t, 3)
            self._ev(t, "mark", key=key)

    # ------------------------------------------------------------------ commands
    def launch(self, t: float, hover_z: float) -> None:
        """Take off (Pilot), then climb straight up over the pad to `hover_z` (ENU)."""
        self.state, self.target = LAUNCH, (self.pad[0], self.pad[1], hover_z)
        self.mark(t, "launch_cmd")

    def _arm_response(self, label: str) -> None:
        """Measure the next command's dead time: from the first setpoint sent for it to the first
        telemetry sample whose velocity has moved `resp_threshold_mps` toward it, both on this drone's
        own clock (B02 review, follow-up 4: the command dead time under load)."""
        self.resp = {"label": label, "t0": None, "dir": None, "v0": None}

    def response_check(self, vel_cmd) -> None:
        r, tel = self.resp, self.link.tel
        if r is None or tel.t is None or tel.vel is None:
            return
        if r["t0"] is None:
            n = math.sqrt(sum(c * c for c in vel_cmd))
            if n < self.resp_threshold_mps:
                return                                    # nothing commanded yet (e.g. a guard hold)
            r.update(t0=tel.t, dir=tuple(c / n for c in vel_cmd), v0=tuple(tel.vel), n_cmd=n)
            return
        dv = sum((tel.vel[i] - r["v0"][i]) * r["dir"][i] for i in range(3))
        if dv >= self.resp_threshold_mps or tel.t - r["t0"] >= self.resp_timeout_s:
            ok = dv >= self.resp_threshold_mps
            self._ev(tel.t, "response", label=r["label"], delay_s=round(tel.t - r["t0"], 3) if ok else None,
                     cmd_mps=round(r["n_cmd"], 2), timed_out=not ok)
            self.resp = None

    def goto(self, t: float, target: tuple[float, float, float], label: str) -> None:
        self._arm_response(label)
        self.state, self.target = GOTO, tuple(target)
        self._ev(t, "goto", label=label, target=[round(c, 2) for c in target])

    def descend(self, t: float, descend_r_m: float) -> None:
        """Straight down over the own pad, correcting sideways, at the descent rate; descend only
        while within `descend_r_m` of the centre. The Pilot takes over at `land_handoff_m`."""
        self._arm_response("descend")
        self.state, self.descend_r_m = DESCEND, descend_r_m
        self.target = (self.pad[0], self.pad[1], self.pad[2])
        self.mark(t, "descent_start")

    def land_here(self, t: float, why: str) -> None:
        """Land where it is (a safety exit): NAV_LAND, never RTL."""
        from .link import ML
        self.link.send_command(ML.MAV_CMD_NAV_LAND, 0, 0, 0, math.nan, 0, 0, 0)     # not blocking on the ack
        self.state = DESCEND
        self.target = None
        self._ev(t, "land_in_place", why=why)
        self.mark(t, "land_in_place")

    # ------------------------------------------------------------------ control
    def update(self, t: float, others: list[tuple[str, tuple]]) -> None:
        """One control tick. `others`: (name, position) of every other airborne drone."""
        tel = self.link.tel
        if tel.pos is None:
            return
        before = self.pilot.phase
        if self.state == IDLE or self.state == LANDED:
            return
        if self.state == DESCEND and self.target is None:          # landing in place: autopilot's LAND
            if not tel.armed:
                self.pilot._land_done(t, "landed_in_place")          # Pilot back to GROUND: not airborne
                self._phase_marks(t, before)
            return
        if self.state == LAUNCH and self.pilot.phase != AIR:
            self.pilot.update(t, "TAKEOFF", None, True)
            self._phase_marks(t, before)
            return
        vel = self._setpoint()
        who = closing_on(tel.pos, vel, others, self.lim.guard_m)
        if who is not None:
            vel = (0.0, 0.0, 0.0)
            if self.guard_since is None:
                self.guard_since = t
                self._ev(t, "guard_hold", near=who)
        elif self.guard_since is not None:
            self._ev(t, "guard_release", held_s=round(t - self.guard_since, 2))
            self.guard_since = None
        agent_state = "LANDING" if self.state == DESCEND else "SEARCH"
        if self.state == DESCEND and self.pilot.phase == AIR:
            e = math.hypot(tel.pos[0] - self.pad[0], tel.pos[1] - self.pad[1])
            self.descent_track.append((round(t, 2), round(e, 3), round(self.height(), 2)))
        if self.pilot.phase == AIR:
            self.response_check(vel)
        self.pilot.update(t, agent_state, SimpleNamespace(vel=vel), True)
        self._phase_marks(t, before)

    def _setpoint(self) -> tuple[float, float, float]:
        p = self.link.tel.pos
        if self.state != DESCEND:
            return velocity_toward(p, self.target, self.lim)
        vx, vy, _ = velocity_toward(p, (self.pad[0], self.pad[1], p[2]), self.lim)
        e = math.hypot(p[0] - self.pad[0], p[1] - self.pad[1])
        vz = 0.0
        if e <= self.descend_r_m:
            above = self.height() - self.pilot.cfg.land_handoff_m
            vz = -min(self.lim.descent_mps, max(self.lim.gain * above, self.lim.approach_mps))
        return vx, vy, vz

    def _phase_marks(self, t: float, before: str) -> None:
        for e in self.pilot.events:
            self.events.append(e)
            key = {"pilot_arming": "arming", "pilot_takeoff": "takeoff_cmd", "pilot_air": "air",
                   "pilot_centre": "handoff", "pilot_land": "land_cmd"}.get(e["ev"])
            if key:
                self.mark(t, key)
            if e["ev"] == "sortie_end":
                self.pad_err_m = e.get("pad_err_m")
                self.mark(t, "disarmed")
                self.state = LANDED
        self.pilot.events.clear()


class Fleet:
    """Links, pilots and flyers for every drone in the manifest, ticked on the fleet clock (the
    latest drone time, as `Runner` uses). Optionally subscribes every camera and decodes every frame
    of a drone in the air, as the runner does (the load of a real mission)."""

    def __init__(self, manifest, sc, cfg, lim: FlightLimits, *, cameras: bool, log: Callable[[dict], None],
                 links: dict | None = None, feed: Any = None, decoder: Any = None):
        from .link import MavLink
        self.m, self.sc, self.cfg, self.lim, self.log = manifest, sc, cfg, lim, log
        self.links = links or {v.name: MavLink(v, source_system=cfg.source_system, stall_wall_s=cfg.stall_wall_s,
                                               log=self._link_log(v.name)) for v in manifest.vehicles}
        self.feed = feed
        self.decoder = decoder
        if cameras and feed is None:
            from .camera import CameraFeed
            from .detect import ArucoDecoder
            self.feed = CameraFeed(manifest.vehicles, queue_len=cfg.camera_queue, node_name="cdawn_b03")
            self.decoder = ArucoDecoder(manifest.marker_dictionary, manifest.marker_ids)
        self.flyers: dict[str, Flyer] = {}
        self.decodes = {v.name: 0 for v in manifest.vehicles}
        self.frames_decoded = {v.name: 0 for v in manifest.vehicles}
        self.t = 0.0
        self.min_sep: tuple[float, float, str, str] = (math.inf, 0.0, "", "")   # (m, t, a, b)

    def _link_log(self, name: str):
        def log(ev: dict) -> None:
            if ev.get("ev") in ("statustext", "connected"):
                self.log({**ev, "drone": name})
        return log

    def clock(self) -> float:
        ts = [L.t for L in self.links.values() if L.t is not None]
        return max(ts) if ts else 0.0

    def connect(self) -> None:
        if self.feed is not None:
            self.feed.start()
        for L in self.links.values():
            L.connect()
            L.request_rates(self.cfg.rates_hz)
        for v in self.m.vehicles:
            L = self.links[v.name]
            L.wait_until(lambda L=L: L.ready_to_fly and L.tel.pos is not None, self.cfg.ready_timeout_s,
                         "GPS fix and EKF position", tick=self._pump_all)
            L.set_mode("GUIDED")
            pad = tuple(v.spawn_enu[:3])
            pilot = Pilot(L, pad, self.cfg, L.mode_id("GUIDED"))
            self.flyers[v.name] = Flyer(v.name, L, pilot, self.lim, pad)
            self.log({"t": L.t, "ev": "drone_ready", "drone": v.name, "pos": L.tel.pos, "pad": pad,
                      "own_clock": L.t})
        self.t = self.clock()

    def _pump_all(self) -> None:
        for L in self.links.values():
            L.pump()

    def airborne_positions(self, but: str | None = None) -> list[tuple[str, tuple]]:
        return [(n, f.pos) for n, f in self.flyers.items() if n != but and f.airborne and f.pos is not None]

    def tick(self, dt: float) -> float:
        """Advance to the next control tick, decode frames, steer every flyer, track separation."""
        t_next = self.t + dt
        first = next(iter(self.links.values()))
        while self.clock() < t_next:
            first.pump(block=True)
            self._pump_all()
        self.t = t = round(self.clock(), 3)
        if self.feed is not None:
            for n, f in self.flyers.items():
                frames = self.feed.take(n)
                if f.pilot.phase != AIR or not f.pilot.gimbal_sent:
                    continue
                for fr in frames:
                    self.frames_decoded[n] += 1
                    self.decodes[n] += len(self.decoder.decode(fr.gray))
        n_air = sum(f.airborne for f in self.flyers.values())
        for n, f in self.flyers.items():
            f.update(t, self.airborne_positions(but=n))
            for e in f.events:
                if e.get("ev") == "response":
                    e["airborne"], e["fleet"] = n_air, len(self.flyers)
                self.log(e)
            f.events.clear()
        air = self.airborne_positions()
        for i in range(len(air)):
            for j in range(i + 1, len(air)):
                d = math.dist(air[i][1], air[j][1])
                if d < self.min_sep[0]:
                    self.min_sep = (round(d, 2), t, air[i][0], air[j][0])
        return t

    def all_landed(self) -> bool:
        return all(f.state == LANDED for f in self.flyers.values())

    def close(self) -> None:
        try:
            if self.feed is not None:
                self.feed.stop()
        finally:
            for L in self.links.values():
                L.close()

    def emergency_land(self) -> None:
        """On an error: land every armed drone where it is (NAV_LAND, never RTL)."""
        from .link import ML
        for L in self.links.values():
            try:
                if L.tel.armed:
                    L.send_command(ML.MAV_CMD_NAV_LAND, 0, 0, 0, math.nan, 0, 0, 0)
            except Exception:
                pass
