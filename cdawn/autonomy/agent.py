"""Onboard agent (per drone): executes its plan safely with only its own knowledge.

States: PAD_READY, CHARGING, TAKEOFF, ENROUTE, WORKING, CONFIRM, MULE, RETURNING, HOLDING,
LANDING, FAILED.

Onboard rules that hold with or without the radio:
  * Energy trigger: battery <= k_safety * E(to OWN pad at inbound band + landing + reserve)
    -> RETURNING. Home is the drone's own spawn pad from the manifest; RTL is never used (S6).
  * Lost contact: no GCS route for `fallback_return_s` -> RETURNING.
  * A detection report stays "unacknowledged" until a GCS plan lists the site (07 D27). While one is
    unacknowledged: with a route it is re-sent every `report_resend_s`; with no route -> MULE: fly to
    the own delivery slot, on the inner-ring radius on the side of the apron facing the search area.
  * Every velocity command goes through SafetyLayer.filter.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from ..config.geometry import CameraModel
from ..models.energy import RotorPowerModel
from . import conveyor as cv
from . import formation as fm
from .energy import handoff_s, return_energy_j
from .maps import CanopyMap, CellGrid
from .observations import Beacon, CandidateObs, CanopyObs, MarkerObs, OwnState, Packet
from .safety import Airspace, SafeSetpoint, SafetyLayer, horizon_speed, stop_speed
from .tasks import Plan, Task

AIRBORNE_STATES = {"TAKEOFF", "ENROUTE", "WORKING", "CONFIRM", "MULE", "RETURNING", "HOLDING", "LANDING",
                   "LANDING_OUT", "BRIDGE", "EXCURSION"}
# vertical layers, in units of sep = R_SAFE + buffer above the local search height (docs/01 M8)
BAND_LAYER = {"search": 0.0, "hold": 0.0, "inbound": 1.0, "relay": 2.0, "outbound": 3.0}


@dataclass
class AgentConfig:
    v_max: float
    a_max: float
    response_tau: float              # vehicle.response_tau_s: the airframe's velocity lag (07 D74)
    response_delay: float            # vehicle.response_delay_s: the airframe's command dead time (07 D78)
    climb_max: float
    descent_max: float
    search_speed: float
    clearance: float
    confirm_agl: float
    confirm_orbit_r: float
    confirm_max_dwell: float
    confirm_min_dwell: float
    k_safety: float
    landing_reserve_s: float
    fallback_return_s: float
    ignore_radius: float
    candidate_memory_s: float
    coverage_period: float
    telemetry_period: float
    report_deadline: float
    image_bytes: int
    pkt: dict
    snr_report: float
    lidar_report: float
    lookahead_s: float
    fallback_land_s: float
    mule_settle_s: float
    land_speed: float
    hold_speed: float
    hold_agl: float
    report_resend_s: float
    handoff_s: float = 0.0           # vehicle.landing: the autopilot's centring and LAND (07 D80)
    heard_window_s: float = 0.0      # health.heartbeat_timeout_s: a drone's telemetry lists who it heard this recently (07 D146)
    beacon_measure_s: float = 30.0   # health.beacon_measure_s: window of its beacon delivery measurement (07 D149)
    beacon_measure_min: int = 10     # health.beacon_measure_min: gaps needed before the measurement counts
    hear_miss_p: float = 1e-3        # health.hear_miss_p: "not heard" is evidence only if missing a present drone is this unlikely

    @classmethod
    def from_scenario(cls, sc) -> "AgentConfig":
        # A confirm orbit only works if the cue stays inside the narrowest footprint that looks at it:
        # at orbit radius r the thermal camera must be at least r / (half-footprint per metre) high.
        th = CameraModel.from_fov(int(sc.get("sensors.thermal.width_px")), int(sc.get("sensors.thermal.height_px")),
                                  sc.num("sensors.thermal.hfov_rad"))
        orbit_r = sc.num("policy.confirm_orbit_radius_m")
        confirm_agl = max(sc.num("policy.confirm_agl_m"), orbit_r / (0.5 * min(th.footprint_m(1.0))))
        return cls(v_max=sc.num("vehicle.v_max_mps"), a_max=sc.num("vehicle.a_max_mps2"),
                   response_tau=sc.num("vehicle.response_tau_s"),
                   response_delay=sc.num("vehicle.response_delay_s"),
                   climb_max=sc.num("vehicle.climb_max_mps"), descent_max=sc.num("vehicle.descent_max_mps"),
                   search_speed=sc.num("policy.search_speed_mps"), clearance=sc.num("policy.canopy_clearance_m"),
                   confirm_agl=confirm_agl, confirm_orbit_r=orbit_r,
                   confirm_max_dwell=sc.num("policy.confirm_max_dwell_s"),
                   confirm_min_dwell=sc.num("policy.confirm_time_s"), k_safety=sc.num("policy.k_safety"),
                   landing_reserve_s=sc.num("policy.landing_reserve_s"),
                   fallback_return_s=sc.num("health.fallback_return_s"),
                   ignore_radius=sc.num("policy.candidate_ignore_radius_m"),
                   candidate_memory_s=sc.num("policy.candidate_memory_s"),
                   coverage_period=sc.num("comms.coverage_period_s"),
                   telemetry_period=1.0 / sc.num("comms.telemetry_hz"),
                   report_deadline=sc.num("comms.report_deadline_s"),
                   image_bytes=int(sc.get("comms.image_bytes")), pkt=sc.section("comms.packet_bytes"),
                   snr_report=sc.num("belief.candidate_snr_report"),
                   lidar_report=sc.num("belief.lidar_returns_report"),
                   lookahead_s=sc.num("policy.cpa_horizon_s"),
                   fallback_land_s=sc.num("health.fallback_land_s"),
                   mule_settle_s=sc.num("health.mule_settle_s"),
                   land_speed=sc.num("vehicle.land_speed_mps"), hold_speed=sc.num("vehicle.hold_speed_mps"),
                   hold_agl=sc.num("policy.hold_agl_m"),
                   report_resend_s=sc.num("policy.plan_refresh_s"), handoff_s=handoff_s(sc),
                   heard_window_s=sc.num("health.heartbeat_timeout_s"),
                   beacon_measure_s=sc.num("health.beacon_measure_s"),
                   beacon_measure_min=int(sc.get("health.beacon_measure_min")),
                   hear_miss_p=sc.num("health.hear_miss_p"))


class Agent:
    def __init__(self, name: str, sysid: int, spawn_enu, cfg: AgentConfig, airspace: Airspace,
                 safety: SafetyLayer, power: RotorPowerModel, grid: CellGrid, prior_gap: float,
                 prior_canopy_m: float, prior_outside_m: float, gcs_id: str):
        self.name, self.sysid = name, sysid
        self.home = np.array(spawn_enu[:3], float)
        self.cfg, self.air, self.safety, self.power = cfg, airspace, safety, power
        self.canopy = CanopyMap(grid, prior_gap, prior_canopy_m, prior_outside_m)
        self.gcs_id = gcs_id
        self.state = "PAD_READY"
        self.plan: Plan | None = None
        self.task: Task | None = None
        self.task_done = False
        self.wp_idx = 0
        self.outbox: list[Packet] = []
        self.cov_buf: list[tuple] = []
        self.canopy_buf: list[CanopyObs] = []
        self.t_last_cov = 0.0
        self.t_last_tel = -1e9
        self.t_last_sample = -1e9
        self.t_last_connected = 0.0
        self.connected = True
        self.reported_ids: set[int] = set()
        self.reported_xy: list[tuple[float, float]] = []
        self.known_sites: list[tuple[float, float]] = []
        self.rejected: list[tuple[float, float, float]] = []
        self.unacked: list[dict] = []        # detection reports no GCS plan has acknowledged yet
        self.heard: list[Beacon] = []        # neighbours heard on the last step
        self.known_ids: set[int] = set()
        self.imaged_ids: set[int] = set()            # B06 item 4: reports whose image is complete at the GCS
        self.imaged_sites: list[tuple[float, float]] = []
        self.confirm: dict | None = None
        self.resume_state = "WORKING"
        self.sep = airspace.sep
        self.v_cruise = cfg.v_max            # until a plan brings live R_COMM / R_SAFE (07 D36)
        self.v_ret = power.best_range_speed(self.v_cruise)
        self.events: list[dict] = []
        self.ground_here = float(self.home[2])
        self.landing_wait_start: float | None = None
        self.mule_conn_t: float | None = None
        self.delivered_key: str | None = None
        self.mule_slot: tuple[float, float] | None = None
        self.critical = False
        self.params: dict = {}
        self._climb_cache: tuple[tuple[float, float], float] | None = None
        self.conv: cv.Schedule | None = None     # conveyor mode (policy.mode: conveyor, 07 D92): the clock schedule
        self.spine = None                        # spine mode (policy.mode: spine, brief B16): the plan (spine.Plan)
        self.spine_track = None                  # ... a spare's order from the GCS, flown instead of its own (none)
        self.conv_entry: int | None = None       # the step this drone flies (its own turn on the roster)
        self.conv_slot: tuple | None = None      # (phase, slot coordinate or None, task label) as last flown
        self.conv_out = None                     # 07 D142: its landing on open ground after a T_MAX_BATTERY drop
        self.conv_bridge = None                  # 07 D144: the bridge it flies over a lost drone's hole (bridge.Route)
        self.conv_excursion = None               # B12 (07 D212): its flight over the area the line never reaches
        self.conv_missed: list[tuple[float, int]] = []   # 07 D195: (schedule tag, entry) of turns it did not fly
        self.switched_off = False                # 07 D145: switched off from the panel: silent, it lands and stays down
        self._heard_t: dict[int, float] = {}     # sysid -> when its beacon last reached this drone (07 D146)
        self._gaps: list[tuple[float, int]] = []  # (t, steps between two beacons of one drone): its beacon delivery (07 D149)
        self._dt = 0.0
        self._last_b: dict[int, Beacon] = {}      # sysid -> its last beacon heard (07 D149: a lost beacon is not a departure)
        self.conv_exit: tuple[float, float, float] | None = None   # early exit (energy backstop): where it began
        self._conv_cap: float | None = None      # battery capacity last seen (a live T_MAX_BATTERY change shows here)
        self._conv_ready = 0.0                   # when it was last ready on its pad
        self._conv_last = 0                      # the last entry it flew on its schedule
        self.rosters: dict[float, tuple[float, dict[int, int]]] = {}   # schedule tag -> (h, hand-overs), 07 D99
        self._conv_changes: set = set()          # R_COMM / R_SAFE announcements applied (t_a, tag)
        self._conv_held = 0.0                    # how long its launch was held on the apron (07 D127)
        self._conv_e_prev: float | None = None   # its battery energy on the last tick (07 D130)
        self._conv_drop_t: float | None = None   # when its charge vanished on the pad: a drop it could not read yet
        self._conv_late: float | None = None     # its take-off's lag behind the clock, once handed over (07 D127)
        self._conv_hold_logged: int | None = None

    def attach_spine(self, plan) -> None:
        """Fly the spine plan (brief B16, `spine.py`): its own track on the clock, or stay on the pad (a spare)."""
        self.spine = plan

    def attach_conveyor(self, sched: "cv.Schedule") -> None:
        """Fly the conveyor line on the clock (brief B02 step 3). Spares (no turn on the roster) stay
        on their pads."""
        self.conv = sched
        self.conv_entry = sched.next_entry(self.sysid, 0.0)

    # 07 D99, D118: the launch roster the GCS repeats in every plan
    def _roster_view(self, s=None):
        s = s or self.conv
        r = self.rosters.get(s.tag)
        return s.roster if r is None else cv.RosterView(s.roster, r[1])

    def roster_h(self, s=None) -> float | None:
        """When the GCS sent the last roster this drone heard for its schedule; None: none yet."""
        if self.conv is None or self.conv.t_eff is None:
            return None
        r = self.rosters.get((s or self.conv).tag)
        return None if r is None else r[0]

    def _conv_change(self, t_a: float, r_comm: float, r_safe: float, t: float) -> None:
        """The GCS announced new R_COMM / R_SAFE at t_a (07 D111): the same `Schedule.with_change` it applied.
        The line in force stops launching from its effect step and unwinds on its own clock; on its pad with no
        turn left on it, the drone takes its next turn on the new line."""
        from dataclasses import replace as _replace
        s = self.conv
        self._conv_changes.add((t_a, s.tag))
        new = s.with_change(t_a, _replace(s.inp, r_comm_m=r_comm, r_safe_m=r_safe), s.t_eff, s.fleet_sysids)
        e = self.conv_entry
        self.conv = new
        if self.state in ("CHARGING", "PAD_READY") and (e is None or e > new.last_entry):
            if new.successor is None:
                self.conv_entry = None
            else:
                self._conv_to(new.successor)
                self.conv_entry = self._conv_next(max(self._conv_ready, t), 0)
        self.events.append({"t": t, "ev": "conveyor_change", "drone": self.name, "t_a": t_a, "r_comm_m": r_comm,
                            "r_safe_m": r_safe, "last_entry": new.last_entry, "entry": self.conv_entry})

    def _conv_next(self, ready_t: float, after: int) -> int | None:
        return self.conv.next_entry(self.sysid, ready_t, after, roster=self._roster_view())

    def _conv_to(self, new) -> None:
        """Fly the successor line `new` from now on; its roster as `ClockPilot._to` (07 D118)."""
        if new.tag not in self.rosters and self.conv.tag in self.rosters:
            self.rosters[new.tag] = (self.rosters[self.conv.tag][0], {})
        self.conv = new
        self._conv_last = 0

    def _on_roster(self, msg, t: float) -> None:
        if self.conv is None or self.conv.t_eff is None:
            return
        for (t_a, rc, rs, tag) in getattr(msg, "changes", ()):
            if tag == self.conv.tag and (t_a, tag) not in self._conv_changes:    # R_COMM / R_SAFE (07 D111)
                self._conv_change(t_a, rc, rs, t)
        for (tag, t_c) in getattr(msg, "turns", ()):                      # the line's turns (B04 step 5, 07 D154)
            if tag == self.conv.tag and t_c not in self.conv.sweep_turns:
                new_s = self.conv.with_turn(t_c)
                if new_s is not self.conv:
                    self.conv = new_s
                    self.events.append({"t": t, "ev": "conveyor_turn_heard", "drone": self.name, "t_c": t_c,
                                        "late_s": round(max(0.0, t - t_c), 3)})
        for (tag, j) in getattr(msg, "skips", ()):        # 07 D205: the line holds at a step nobody launches on
            if tag == self.conv.tag and j not in self.conv.skips:
                new_s = self.conv.with_skip(j)
                if new_s is not self.conv:
                    self.conv = new_s
                    self.events.append({"t": t, "ev": "conveyor_skip_heard", "drone": self.name, "step": j,
                                        "late_s": round(max(0.0, t - self.conv.clock.step_time(j)), 3)})
        new = False
        for tag, ov in msg.tags:
            if tag not in self.rosters or msg.h > self.rosters[tag][0]:
                self.rosters[tag] = (msg.h, dict(ov))
                new = new or tag == self.conv.tag
        if new and self.state in ("CHARGING", "PAD_READY"):      # on its pad: plan its next turn again
            e = self.conv_entry
            # a turn whose launch it is holding on the apron (07 D127) stays its own if the roster still says so;
            # the missed-turn rule ends the hold
            now = t if e is None or self._conv_hold_logged != e else min(t, self.conv.takeoff_at(e))
            self.conv_entry = self._conv_next(max(self._conv_ready, now), self._conv_last)
            if self.conv_entry is None and self.conv.successor is not None:
                self._conv_to(self.conv.successor)
                self.conv_entry = self._conv_next(max(self._conv_ready, t), 0)

    # ------------------------------------------------------------------ inputs
    def on_plan(self, plan: Plan, t: float) -> None:
        if self.plan is not None and plan.version < self.plan.version:
            return
        self.plan = plan
        if plan.roster is not None:
            self._on_roster(plan.roster, t)
        self.known_sites = list(plan.known_sites)
        self.known_ids = set(plan.known_ids)
        self.imaged_ids = set(plan.imaged_ids)
        self.imaged_sites = list(plan.imaged_sites)
        self.params = dict(plan.params)
        if self.conv is not None:            # conveyor mode: the GCS sends no task; the drone labels its own (07 D121)
            if plan.bridge is not None:
                self._on_bridge(plan.bridge, t)
            if plan.excursion is not None:               # B12 (07 D212)
                from .residual import on_order
                on_order(self, plan.excursion, t)
            if "r_safe_m" in self.params and "buffer_m" in self.params:
                self.sep = self.params["r_safe_m"] + self.params["buffer_m"]
                # 07 D197: the safety layer never deconflicts at more than the spacing the line this drone flies
                # was planned for, or it fights the line (twin: 18.23 m at R_SAFE 21, eval_results/b05_rsafe_20261121/);
                # the successor line, planned at the new value, brings its own spacing
                self.air.sep = min(self.sep, self.conv.inp.min_sep_m)
            return
        if self.spine is not None:           # brief B16: the GCS sends no task; the clock track is the drone's own
            tr = getattr(plan, "spine", None)
            if tr is not None and tr.sysid == self.sysid and self.spine_track is None and not self.switched_off \
                    and self.state == "PAD_READY" and t < tr.t_launch - self.cfg.response_delay:
                self.spine_track = tr                    # a spare's order: a lost drone's work (spine.spare_track)
                self.events.append({"t": t, "ev": "spine_spare_taken", "drone": self.name, "role": tr.role,
                                    "t_launch": round(tr.t_launch, 1)})
            if "r_safe_m" in self.params and "buffer_m" in self.params:
                self.sep = self.params["r_safe_m"] + self.params["buffer_m"]
                self.air.sep = min(self.sep, self.spine.inp.sep)     # as 07 D197: never wider than the plan's spacing
            return
        if "r_safe_m" in self.params and "buffer_m" in self.params:
            self.sep = self.params["r_safe_m"] + self.params["buffer_m"]     # live R_SAFE (S22, S25)
            self.air.sep = self.sep
        if "r_safe_m" in self.params and "r_comm_m" in self.params:
            self.v_cruise = horizon_speed(self.cfg.v_max, self.cfg.a_max, self.params["r_comm_m"],
                                          self.params["r_safe_m"], self.cfg.response_tau, self.cfg.response_delay)
            self.v_ret = self.power.best_range_speed(self.v_cruise)
        new = plan.task
        same = (new is not None and self.task is not None and new.kind == self.task.kind
                and new.key == self.task.key)
        if (not same and self.confirm is not None and self.confirm.get("kind") == "gcs"
                and self.task is not None and self.task.kind == "confirm"):
            self._end_confirm(t, "released")     # the GCS gave it another task: one holder per confirm (07 D122)
        if not same:
            self.task = new
            self.task_done = False
            self.wp_idx = 0
            if self.state in ("WORKING", "ENROUTE") and new is not None and new.kind == "return":
                self._go("RETURNING", t, "gcs_return")
            elif self.state in ("WORKING",) and new is not None:
                self._go("ENROUTE", t, "new_task")
        elif new is not None:
            self.task.waypoints = new.waypoints or self.task.waypoints
            self.task.target = new.target

    def switch_off(self, t: float) -> None:
        """07 D145: the panel switched this drone off (its radio is off). It keeps its schedule until the GCS hands it
        a landing route over the panel's channel (`switch_route`), or until its schedule lands it on its pad; it
        never launches again."""
        self.switched_off = True
        self.conv_bridge = None if self.state in ("PAD_READY", "CHARGING") else self.conv_bridge
        self.conv_excursion = None if self.state in ("PAD_READY", "CHARGING") else self.conv_excursion
        self.events.append({"t": t, "ev": "switched_off", "drone": self.name, "state": self.state})

    def switch_route(self, r, t: float) -> None:
        """Its landing route to open ground (land_out.Route, planned by the GCS). Flown only if it arrives before the
        route starts and the drone is still on its schedule in the air."""
        if self.spine is not None:                       # brief B16: its way home (spine.vacate_track)
            self.spine_track = r
            self.events.append({"t": t, "ev": "switch_route_taken", "drone": self.name, "t_land": round(r.t_land, 2)})
            return
        if self.conv is None or self.conv_out is not None or self.state not in ("WORKING", "ENROUTE") \
                or t > r.t0 - self.cfg.response_delay:
            self.events.append({"t": t, "ev": "switch_route_refused", "drone": self.name, "state": self.state})
            return
        self.conv_out = r
        self.events.append({"t": t, "ev": "switch_route_taken", "drone": self.name, "t0": round(r.t0, 2)})

    def _on_bridge(self, r, t: float) -> None:
        """07 D144: the GCS orders this spare to bridge a hole. Taken only if it is for this drone, it reaches it at
        least the order lead before the launch (a late order is never flown: the GCS drops it), the drone is on its
        pad, charged, flies no other bridge, and holds no turn before the bridge is over."""
        if r.sysid != self.sysid:
            return
        old = self.conv_bridge
        if old is not None and (r.entry == old.entry or self.state != "PAD_READY"
                                or t > old.t0 - self.cfg.response_delay):
            return
        # 07 D198: on its pad before the launch, an order over another hole replaces the one it holds (the GCS moves a
        # spare inboard of a newer hole; the old route stays in the GCS's checks until this drone's telemetry shows it)
        if self.state != "PAD_READY" or t > r.t0 - self.cfg.response_delay:
            self.events.append({"t": t, "ev": "bridge_refused", "drone": self.name, "entry": r.entry,
                                "why": "late" if self.state == "PAD_READY" else self.state})
            return
        s = self.conv
        e = self.conv_entry
        if e is not None and s.takeoff_at(e) < r.ready_s(s):
            self.events.append({"t": t, "ev": "bridge_refused", "drone": self.name, "entry": r.entry, "why": "turn"})
            return
        self.conv_bridge = r
        self.conv_missed = [m for m in self.conv_missed if m[1] != r.entry]     # 07 D195: flown now (a rejoin)
        if self.conv_excursion is not None:      # 07 D213: the bridge wins over a sweep order not yet flown (B12)
            from .residual import on_bridge
            on_bridge(self, t)
        if old is not None:
            self.events.append({"t": t, "ev": "bridge_replaced_taken", "drone": self.name, "entry": old.entry,
                                "by": r.entry})
        self.events.append({"t": t, "ev": "bridge_taken", "drone": self.name, **r.as_dict()})

    def on_obs(self, obs, t: float) -> None:
        if isinstance(obs, CanopyObs):
            self.canopy.ingest(obs.cells, obs.canopy_top, obs.ground, obs.gap)
            self.canopy_buf.append(obs)
            return
        if isinstance(obs, MarkerObs):
            if obs.marker_id in self.reported_ids:
                return
            self.reported_ids.add(obs.marker_id)
            self._report(t, obs.est_xy, obs.sigma_m, obs.image_id, marker_id=obs.marker_id, type_class=None,
                         t_detect=obs.t)
            if self.confirm is not None and math.dist(self.confirm["xy"], obs.est_xy) < self.cfg.ignore_radius * 2:
                self._end_confirm(t, "confirmed_marker")
            return
        if isinstance(obs, CandidateObs) and self.conv is None and self.spine is None:   # clock modes: the decode is it
            self._on_candidate(obs, t)

    def _near_known(self, xy) -> bool:
        r = self.cfg.ignore_radius
        if any(math.dist(xy, k) < r for k in self.known_sites + self.reported_xy):
            return True
        return any(math.dist(xy, (x, y)) < r and t0 > 0 for x, y, t0 in self.rejected)

    def _on_candidate(self, c: CandidateObs, t: float) -> None:
        self.rejected = [r for r in self.rejected if t - r[2] < self.cfg.candidate_memory_s]
        if self._near_known(c.est_xy):
            return
        if self.confirm is not None and math.dist(self.confirm["xy"], c.est_xy) < self.cfg.ignore_radius:
            self.confirm["best"][c.kind] = max(self.confirm["best"].get(c.kind, 0.0), c.strength)
            self.confirm["last_cue"] = t
            if c.kind == "thermal" and c.strength >= self.cfg.snr_report:
                self._report(t, c.est_xy, c.sigma_m, c.image_id, None, "thermal", t)
                self._end_confirm(t, "thermal_report")
            elif c.kind == "lidar" and c.strength >= self.cfg.lidar_report:
                self._report(t, c.est_xy, c.sigma_m, c.image_id, None, "structure", t)
                self._end_confirm(t, "lidar_report")
            return
        self.outbox.append(Packet("candidate", self.name, self.gcs_id, int(self.cfg.pkt["report"]), t,
                                  payload={"kind": c.kind, "xy": c.est_xy, "strength": c.strength,
                                           "status": "cue", "drone": self.name}))
        busy_relay = self.task is not None and self.task.kind == "relay"
        # a neighbour already orbiting this cue has it: two orbits on one spot break separation (07 D31)
        taken = any(b.state == "CONFIRM" and math.dist(b.pos[:2], c.est_xy) < self.sep + 2.0 * self.cfg.confirm_orbit_r
                    for b in self.heard)
        if self.state == "WORKING" and not busy_relay and self.confirm is None and not taken:
            self.confirm = {"xy": c.est_xy, "kind": c.kind, "t0": t, "best": {c.kind: c.strength},
                            "last_cue": t, "phase": 0.0}
            self.resume_state = "WORKING"
            self._go("CONFIRM", t, f"cue_{c.kind}")

    def _end_confirm(self, t: float, outcome: str) -> None:
        if self.confirm is None:
            return
        xy = self.confirm["xy"]
        if outcome == "rejected":
            self.rejected.append((xy[0], xy[1], t))
            self.outbox.append(Packet("candidate", self.name, self.gcs_id, int(self.cfg.pkt["report"]), t,
                                      payload={"kind": self.confirm["kind"], "xy": xy, "status": "rejected",
                                               "drone": self.name}))
        self.events.append({"t": t, "ev": "confirm_end", "drone": self.name, "outcome": outcome,
                            "xy": [round(xy[0], 1), round(xy[1], 1)]})
        self.confirm = None
        if self.task is not None and self.task.kind == "confirm":
            self.task_done = True            # never re-run a finished GCS confirm (wait for a new plan)
        if self.state == "CONFIRM":
            self._go(self.resume_state, t, outcome)

    def _report(self, t, xy, sigma, image_id, marker_id, type_class, t_detect) -> None:
        key = f"{self.name}:{marker_id if marker_id is not None else type_class}:{t_detect:.1f}"
        n_chunks = max(1, math.ceil(self.cfg.image_bytes / int(self.cfg.pkt["image_chunk"])))
        dl = t_detect + self.cfg.report_deadline
        self.reported_xy.append(tuple(xy))
        parts = [("report", int(self.cfg.pkt["report"]),
                  {"key": key, "marker_id": marker_id, "type_class": type_class, "xy": xy, "sigma": sigma,
                   "t_detect": t_detect, "image_id": image_id, "n_chunks": n_chunks, "drone": self.name})]
        parts += [("image", int(self.cfg.pkt["image_chunk"]), {"key": key, "chunk": k, "n": n_chunks})
                  for k in range(n_chunks)]
        self.unacked.append({"key": key, "xy": tuple(xy), "marker_id": marker_id, "t_sent": t, "deadline": dl,
                             "parts": parts})
        self._send_report(self.unacked[-1], t)
        self.events.append({"t": t, "ev": "detection", "drone": self.name, "key": key,
                            "marker_id": marker_id, "type_class": type_class,
                            "xy": [round(xy[0], 2), round(xy[1], 2)], "t_detect": t_detect})

    def _send_report(self, rep: dict, t: float) -> None:
        for kind, size, payload in rep["parts"]:
            self.outbox.append(Packet(kind, self.name, self.gcs_id, size, t, payload=payload, deadline=rep["deadline"]))
        rep["t_sent"] = t

    def _service_reports(self, t: float, connected: bool) -> None:
        """Acknowledge and re-send. A report is acknowledged when a plan from the GCS lists its marker
        id, or a site within the ignore radius of its position, among the reports whose IMAGE is complete
        there (B06 item 4: acknowledged on the report text alone, a report whose image chunks the mesh had
        dropped was never sent again and its image never arrived); the mesh's store-and-forward queue
        drops packets after its time-to-live, so "handed to the radio" is not "delivered"."""
        r = self.cfg.ignore_radius
        self.unacked = [u for u in self.unacked
                        if not ((u["marker_id"] is not None and u["marker_id"] in self.imaged_ids)
                                or any(math.dist(u["xy"], k) < r for k in self.imaged_sites))]
        if connected:
            for u in self.unacked:
                if t - u["t_sent"] >= self.cfg.report_resend_s:
                    self._send_report(u, t)

    # ------------------------------------------------------------------ helpers
    def _go(self, state: str, t: float, why: str) -> None:
        if state != self.state:
            self.events.append({"t": t, "ev": "state", "drone": self.name, "from": self.state,
                                "to": state, "why": why})
            if state == "MULE":
                self.mule_slot = None                # choose a free delivery slot on arrival in MULE
            self.state = state

    def _ground(self, x: float, y: float) -> float:
        return self.canopy.ground_z(x, y, self.ground_here)

    def _floor(self, x: float, y: float, r: float) -> float:
        return self.canopy.floor_z(x, y, r, self._ground(x, y)) + self.cfg.clearance

    def _band_z(self, x: float, y: float, band: str, agl: float | None, r: float) -> float:
        base = max(self._ground(x, y) + (agl or 0.0), self._floor(x, y, r))
        off = BAND_LAYER.get(band, 0.0) * self.sep
        return base + off

    def _look_r(self) -> float:
        """Radius of ground the altitude logic looks at: half the distance covered in the look-ahead time."""
        return max(self.cfg.v_max * self.cfg.lookahead_s * 0.5, 10.0)

    def _hold_z(self, pos, hx: float, hy: float, band: str, r: float) -> float:
        """Band height at the own hold point. The ground there is unmeasured from afar (it lies outside
        the search area), so it defaults to the pad's own elevation (the manifest spawn pose): the
        hold ring borders the level apron. Once the drone is within `r` of the hold point its own
        rangefinder gives the real ground there, and that is used, so the target agrees with the
        safety floor. The generic fallback, the ground under the drone wherever it happens to be,
        is wrong by the local relief on hilly terrain and made both the hold altitude and the
        return energy drift with position."""
        near = math.dist(pos[:2], (hx, hy)) < r
        g = self.canopy.ground_z(hx, hy, self.ground_here if near else float(self.home[2]))
        base = max(g + self.cfg.hold_agl, self.canopy.floor_z(hx, hy, r, g) + self.cfg.clearance)
        return base + BAND_LAYER.get(band, 0.0) * self.sep

    def _path_climb_m(self, pos, hx: float, hy: float, r: float) -> float:
        """Total climb the inbound band demands between here and the hold point. Terrain following
        costs energy a straight-line model misses. Measured ground and canopy where the LiDAR map
        has them; elsewhere the ground is taken on a straight ramp from the ground under the drone
        to the pad elevation. Sampled every 2 r (the window each sample covers); cached until the
        drone has moved one window."""
        key = self._climb_cache
        if key is not None and math.dist(pos[:2], key[0]) < r:
            return key[1]
        d = math.dist(pos[:2], (hx, hy))
        n = max(1, int(math.ceil(d / (2.0 * r))))
        off = BAND_LAYER["inbound"] * self.sep
        prev = float(pos[2])
        gain = 0.0
        for k in range(1, n + 1):
            f = k / n
            x, y = pos[0] + (hx - pos[0]) * f, pos[1] + (hy - pos[1]) * f
            ramp = self.ground_here + (float(self.home[2]) - self.ground_here) * f
            g = self.canopy.ground_z(x, y, ramp)
            z = max(g, self.canopy.floor_z(x, y, r, g) + self.cfg.clearance) + off
            gain += max(z - prev, 0.0)
            prev = z
        self._climb_cache = ((float(pos[0]), float(pos[1])), gain)
        return gain

    def energy_home_j(self, pos) -> float:
        hx, hy, _ = self.air.hold_point(self.sysid)
        r = self._look_r()
        z_in = max(self._band_z(pos[0], pos[1], "inbound", None, r), self._hold_z(pos, hx, hy, "inbound", r))
        z_hold = self._hold_z(pos, hx, hy, "hold", r)
        # queue-aware: the GCS tells every drone the expected apron wait (queue x landing slot)
        reserve = self.cfg.landing_reserve_s + self.cfg.handoff_s + float(self.params.get("apron_wait_s", 0.0))
        extra = max(self._path_climb_m(pos, hx, hy, r) - max(z_in - float(pos[2]), 0.0), 0.0)
        return return_energy_j(self.power, pos, self.home, (hx, hy), z_in, z_hold, self.v_ret,
                               self.cfg.descent_max, self.cfg.land_speed, reserve, extra_climb_m=extra)

    def _vel_to(self, pos, target_xyz, speed) -> np.ndarray:
        d = np.asarray(target_xyz, float) - np.asarray(pos, float)
        dh = float(np.linalg.norm(d[:2]))
        v = np.zeros(3)
        if dh > 0.3:
            # arrive at a speed it can stop from in the distance left, with the airframe's dead time
            # and lag (07 D79; sqrt(2 a d) before: a limit cycle over the pad with the dead time)
            s = min(speed, stop_speed(dh, self.cfg.a_max, self.cfg.response_tau, self.cfg.response_delay))
            v[:2] = d[:2] / dh * s
        v[2] = max(-self.cfg.descent_max, min(self.cfg.climb_max, 0.8 * d[2]))
        return v

    # ------------------------------------------------------------------ main step
    def step(self, t: float, dt: float, own: OwnState, beacons: list[Beacon], connected: bool) -> SafeSetpoint | None:
        pos = np.array(own.pos, float)
        if own.agl_m is not None and not own.on_ground:
            self.ground_here = pos[2] - own.agl_m
        self.connected = connected
        self.heard = beacons
        self._dt = dt
        for b in beacons:                                # B04 step 2 (c): who it hears, for the GCS's loss judgement
            prev = self._heard_t.get(b.sysid)
            if prev is not None and dt > 0 and t - prev <= self.cfg.beacon_measure_s:
                self._gaps.append((t, max(1, round((t - prev) / dt))))   # B04 step 3: a closed gap, never a departure
            self._heard_t[b.sysid] = t
            self._last_b[b.sysid] = b
        if self._gaps and t - self._gaps[0][0] > self.cfg.beacon_measure_s:
            self._gaps = [g for g in self._gaps if t - g[0] <= self.cfg.beacon_measure_s]
        if connected:
            self.t_last_connected = t
        if self.state == "FAILED":
            return None
        if self.conv is not None:
            return self._conveyor_step(t, own, pos, beacons, connected)
        if self.spine is not None:                       # brief B16: the spine and the crossbar
            from .spine import fly as spine_fly
            return spine_fly(self, t, own, pos, beacons, connected)
        if own.on_ground:
            if self.state == "LANDING":
                self._go("CHARGING", t, "touchdown")
                self.confirm = None
            if self.switched_off:                        # 07 D145: down for good
                self.conv_entry = None
                self._telemetry(t, own)
                return None
            if self.state == "CHARGING" and own.battery_frac >= 0.999:
                self._go("PAD_READY", t, "battery_swapped")
            if self.state == "PAD_READY":
                if (self.plan and self.plan.takeoff_clear and self.task is not None
                        and self.task.kind not in ("return",) and not self._apron_busy(beacons)):
                    self._go("TAKEOFF", t, "takeoff_clear")
                else:
                    self._telemetry(t, own)
                    return None
            if self.state not in ("TAKEOFF",):
                self._telemetry(t, own)
                return None

        airborne = self.state in AIRBORNE_STATES
        # --- onboard overrides -------------------------------------------------
        if airborne and self.state not in ("RETURNING", "HOLDING", "LANDING", "TAKEOFF"):
            if own.battery_j <= self.cfg.k_safety * self.energy_home_j(pos):
                self.confirm = None
                self._go("RETURNING", t, "energy_trigger")
            elif (not connected and t - self.t_last_connected > self.cfg.fallback_return_s
                  and (self.task is None or self.task.tethered) and self.state != "MULE"):
                self.confirm = None
                self._go("RETURNING", t, "lost_contact")
            elif not connected and self.unacked and self.state != "MULE":
                self.confirm = None
                self._go("MULE", t, "report_needs_route")
            elif (not connected and self.task is not None and not self.task.tethered and self.task_done
                  and self.state != "MULE" and self.delivered_key != self.task.key):
                self._go("MULE", t, "deliver_untethered_data")
        self._service_reports(t, connected)

        landing = False
        on_final = False
        v_des = np.zeros(3)
        look_r = self._look_r()
        if self.state == "TAKEOFF":
            z_out = self._band_z(pos[0], pos[1], "search", self.task.agl_m if self.task else None, look_r)
            v_des = np.array([0.0, 0.0, self.cfg.climb_max])
            if pos[2] >= z_out - 1.0 or pos[2] >= self.home[2] + self.sep:
                self._go("ENROUTE", t, "climb_done")
        elif self.state in ("ENROUTE", "WORKING"):
            v_des = self._task_vel(t, pos, look_r)
        elif self.state == "CONFIRM":
            v_des = self._confirm_vel(t, pos)
        elif self.state == "MULE":
            # head for the OWN delivery slot: inner-ring radius (in range of the mast), on the side facing
            # the search area, clear of the hold slots and of the landing paths (07 D27)
            if self.mule_slot is None:              # chosen once per leg from what it hears (07 D37)
                others = [b.pos[:2] for b in beacons if not b.on_ground]
                self.mule_slot = self.air.free_delivery_slot(self.sysid, others)
            hx, hy = self.mule_slot
            at_hold = math.dist(pos[:2], (hx, hy)) < 6.0
            # at the slot a data mule waits at the hold height (level with the mast)
            if at_hold:
                z = self._hold_z(pos, hx, hy, "hold", look_r)
            else:
                z = self._band_z(pos[0], pos[1], "inbound", None, look_r)
            v_des = self._vel_to(pos, (hx, hy, z), self.v_cruise)
            self.mule_conn_t = (self.mule_conn_t or t) if connected else None
            settled = connected and t - self.mule_conn_t >= self.cfg.mule_settle_s
            delivering = self.task is not None and not self.task.tethered and self.task_done
            if settled and not self.unacked:            # a route that has lasted, and every report acknowledged
                if delivering and at_hold:
                    self.delivered_key = self.task.key
                    self._go("WORKING", t, "reserve_at_hold")      # wait here, in range, for a new plan
                elif not delivering:
                    self._go("ENROUTE", t, "route_restored")
        elif self.state in ("RETURNING", "HOLDING"):
            hx, hy, _ring = self.air.hold_point(self.sysid)
            z = self._hold_z(pos, hx, hy, "hold", look_r)
            if self.state == "RETURNING":
                # transit home on the inbound layer; climb to the hold layer only at the own hold point
                zc = self._band_z(pos[0], pos[1], "inbound", None, look_r)
                near = math.dist(pos[:2], (hx, hy)) < 6.0
                v_des = self._vel_to(pos, (hx, hy, z if near else zc), self.v_ret)
                if near and abs(pos[2] - z) < 2.0:
                    self._go("HOLDING", t, "at_hold_point")
                    self.landing_wait_start = t
            else:
                v_des = self._vel_to(pos, (hx, hy, z), self.cfg.hold_speed)
                cleared = self.plan is not None and self.plan.land_clear
                waited = t - (self.landing_wait_start or t)
                busy = self._apron_busy(beacons)
                # decentralised fallback: no GCS clearance, apron empty, and I am the lowest
                # sysid among the drones I can hear holding (deterministic, needs no GCS)
                lowest = all(self.sysid < b.sysid for b in beacons if b.state == "HOLDING")
                # holders that cannot hear each other are still staggered: one landing slot per sysid
                land_slot = (max(z - self.home[2], 0.0) / self.cfg.descent_max + self.cfg.fallback_land_s
                             + self.cfg.handoff_s)
                stagger = self.cfg.fallback_land_s + (self.sysid % 24) * land_slot
                # critical energy: less than two landing slots of hover left -> land as soon as the
                # apron is free, ahead of everyone (the state is broadcast, so others yield)
                t_left = own.battery_j / max(self.power.hover, 1e-6)
                t_land = self._land_time_s(pos, z)
                critical = t_left < 2.0 * land_slot + t_land
                if critical and not self.critical:
                    self.events.append({"t": t, "ev": "low_energy_priority", "drone": self.name,
                                        "t_left_s": round(t_left, 1)})
                    self.critical = True
                # last resort: not enough energy to wait for a busy apron -> land now (a short
                # separation infringement on a neighbouring pad beats a vehicle falling out of the sky)
                emergency = t_left < t_land + 5.0
                if (cleared and not busy) or (self.critical and not busy) or emergency or \
                        (not cleared and waited > stagger and not busy and lowest):
                    why = ("land_clear" if cleared and not busy else
                           "emergency_landing" if emergency and busy else
                           "land_critical_energy" if self.critical else "land_decentralised")
                    if why == "emergency_landing":
                        self.events.append({"t": t, "ev": "emergency_landing", "drone": self.name,
                                            "t_left_s": round(t_left, 1)})
                    self._go("LANDING", t, why)
                    self.critical = False
        elif self.state == "LANDING":
            above = (self.home[0], self.home[1], pos[2])
            if math.dist(pos[:2], self.home[:2]) > 1.0:
                v_des = self._vel_to(pos, above, self.cfg.land_speed)
                v_des[2] = 0.0
            else:
                v_des = self._vel_to(pos, (self.home[0], self.home[1], self.home[2]), 1.0)
                v_des[2] = -min(self.cfg.descent_max, max(0.3, 0.5 * (pos[2] - self.home[2])))
                on_final = True                 # over the own pad, descending: right of way (safety.filter)
            landing = True
        # the floor looks as far as the vehicle can travel in half the look-ahead time, so a slow
        # vehicle (a confirm orbit) may come down into a glade that a fast one must stay above
        hs = max(float(np.hypot(v_des[0], v_des[1])), float(np.hypot(own.vel[0], own.vel[1])))
        floor_r = min(look_r, max(hs * self.cfg.lookahead_s * 0.5, self.cfg.confirm_orbit_r + 2.0))
        floor = self._floor(pos[0], pos[1], floor_r)
        if self.state == "TAKEOFF":
            floor = -1e9
        sp = self.safety.filter(t, self.sysid, pos, v_des, beacons, floor,
                                landing=landing or self.state == "TAKEOFF", on_final=on_final,
                                floor_margin=self.cfg.clearance, v_now=own.vel, v_cap=self.v_cruise,
                                own_landing=self.state == "LANDING",
                                own_endurance_s=own.battery_j / max(self.power.hover, 1e-6))
        self._record(t, own)
        self._telemetry(t, own)
        return sp

    # ------------------------------------------------------------------ conveyor mode (07 D92)
    CONV_STATE = {cv.TAKEOFF: "TAKEOFF", cv.WAIT: "ENROUTE", cv.ENTER: "ENROUTE", cv.STATION: "WORKING",
                  cv.CLIMB: "RETURNING", cv.HOME: "RETURNING", cv.DESCEND: "LANDING", cv.PAD: "LANDING"}

    def _conveyor_step(self, t: float, own: OwnState, pos, beacons: list[Beacon], connected: bool):
        """One tick on the clock schedule. The drone flies `Schedule.where` for its own entry step,
        led by the airframe's dead time; nothing it hears moves it off that schedule (07 D88 rules 1
        and 3, D93). Underneath: the safety layer, and the energy trigger as a backstop: a drone on
        station that hits it leaves from where it is (straight up to the return layer, home on that
        layer, down when the apron is free) and its slot becomes a hole."""
        self._conveyor_tmax(t, own)
        s = self.conv
        self._service_reports(t, connected)
        if self.conv_out is not None and t >= self.conv_out.t0 - self.cfg.response_delay:    # 07 D142
            return self._conv_land_out(t, own, pos, beacons)
        if self.conv_bridge is not None and t >= self.conv_bridge.t0:                       # 07 D144
            return self._conv_bridge(t, own, pos, beacons)
        if self.conv_excursion is not None and t >= self.conv_excursion.t0:                 # B12 (07 D212)
            from .residual import fly
            return fly(self, t, own, pos, beacons)
        if own.on_ground:
            if self.state in ("LANDING", "RETURNING", "TAKEOFF", "ENROUTE", "WORKING"):
                if self.state != "TAKEOFF":
                    self._go("CHARGING", t, "touchdown")
                    last = self.conv_entry
                    self.conv_exit = None
                    if last is not None:
                        self._conv_ready = s.ready_at(last)
                        self._conv_last = last
                        self.conv_entry = self._conv_next(self._conv_ready, last)
                        if self.conv_entry is None and s.successor is not None:   # its next turn is on the new line
                            self._conv_to(s.successor)
                            s = self.conv
                            self.conv_entry = self._conv_next(self._conv_ready, 0)
            if self.switched_off:                        # 07 D145: down for good
                self.conv_entry = None
                self._telemetry(t, own)
                return None
            if self.state == "CHARGING" and own.battery_frac >= 0.999:
                self._go("PAD_READY", t, "battery_swapped")
            if self.state == "PAD_READY" and self.conv_entry is not None:
                t_to = s.takeoff_at(self.conv_entry)
                # missed its turn (not ready, or held so long it could not reach slot 1 in time): the slot stays a hole
                if t > t_to + min(s.tm.takeoff_s / 2.0, s.late_limit_s(self.conv_entry)):
                    self.events.append({"t": t, "ev": "conveyor_turn_missed", "drone": self.name,
                                        "entry": self.conv_entry})
                    self.conv_missed.append((s.tag, self.conv_entry))     # 07 D195: told to the GCS, which can bridge it
                    self.conv_entry = self._conv_next(t, self.conv_entry)
                elif t >= t_to and not s.may_launch(self.conv_entry, self.roster_h()):
                    # 07 D99: its roster is older than T_eff, so the GCS may have given this turn to another
                    # drone: it does not fly it (a lost roster costs a launch, never separation)
                    self.events.append({"t": t, "ev": "conveyor_turn_withheld", "drone": self.name,
                                        "entry": self.conv_entry, "roster_h": self.roster_h()})
                    self.conv_entry = self._conv_next(t, self.conv_entry)
                elif t >= t_to and self._conv_apron_held(t, beacons, s):
                    if self._conv_hold_logged != self.conv_entry:
                        self._conv_hold_logged = self.conv_entry
                        self.events.append({"t": t, "ev": "conveyor_launch_held", "drone": self.name,
                                            "entry": self.conv_entry})
                elif t >= t_to:
                    self._conv_held = t - t_to if self._conv_hold_logged == self.conv_entry else 0.0
                    self._conv_late = None
                    self._go("TAKEOFF", t, "clock_turn")
                    self.events.append({"t": t, "ev": "conveyor_entry", "drone": self.name, "entry": self.conv_entry,
                                        "tag": s.tag, "handed": s.roster.owner(self.conv_entry) != self.sysid})
            if self.state != "TAKEOFF":
                self._telemetry(t, own)
                return None
        z0 = float(self.home[2])
        pad = (float(self.home[0]), float(self.home[1]))
        lead = self.cfg.response_delay
        on_final = False
        hover = max(self.power.hover, 1e-6)
        e = self.conv_entry
        t_down = s.descent_start(e) + fm.leg_time(s.zr, s.descent, s.inp.a_max_mps2)     # planned touchdown
        # backstop (07 D94, changed by 07 D113): the battery must carry the rest of the drone's own schedule
        # plus the landing reserve at hover power. A normal sortie never trips it, nor a live T_MAX_BATTERY
        # drop (the schedule is rebuilt, `_conveyor_tmax`). If a battery fault trips it, the drone stays on
        # its schedule and says so: every landing window is planned (the apron is the line's limit), so it
        # cannot land earlier without a message, and leaving the line off-window broke R_SAFE (07 D94's
        # path, `endurance_drop`: 19.74 m, 8.19 m). An earlier window is the GCS's to make (B02 step 5).
        if (self.conv_exit is None and self.state == "WORKING"
                and own.battery_j < hover * (t_down - t + self.cfg.landing_reserve_s)):
            self.conv_exit = (float(pos[0]), float(pos[1]), t)        # marks the shortfall, once per sortie
            self.events.append({"t": t, "ev": "conveyor_battery_short", "drone": self.name, "entry": e,
                                "battery_s": round(own.battery_j / hover, 1), "schedule_s": round(t_down - t, 1)})
        stop_at = None                                       # a leg's end point it must be able to stop at
        late = self._conv_takeoff_late(t, pos, z0, s, e)
        sp = s.where_late(t + lead, self.conv_entry, pad, late)
        nx = s.where_late(t + lead + 0.5, self.conv_entry, pad, late)
        target = (sp.pos[0], sp.pos[1], z0 + sp.pos[2])
        ff = (np.array(nx.pos) - np.array(sp.pos)) / 0.5
        state = self.CONV_STATE[sp.phase]
        # what it does, as a task label (telemetry, the console, a batch's role-targeted failure): a link slot is a
        # relay, a search slot a sweep (B02 step 7, 07 D121)
        if sp.phase == cv.STATION:
            kind = "relay" if fm.is_link(s.ch, s.w_at(t), sp.q) else "sweep"   # a split chain's arm follows the sweep
            if self.task is None or self.task.kind != kind:
                self.task = Task(kind, f"slot:{kind}", (sp.pos[0], sp.pos[1]))
            self.conv_slot = (cv.PHASE_NAME[sp.phase], sp.q, kind)            # B04 step 0 (a): a loss's slot, logged
        else:
            self.conv_slot = (cv.PHASE_NAME[sp.phase], None, None)
            if self.task is not None:
                self.task = None
        if sp.phase == cv.PAD:                           # past its descent: settle on the pad
            target = (pad[0], pad[1], z0)
        elif sp.phase in (cv.TAKEOFF, cv.WAIT):
            stop_at = s.tm.entry_xy
        elif sp.phase == cv.ENTER:
            stop_at = s.ch.gate_xy
        if state != self.state:
            self._go(state, t, "clock")
        pred = pos + np.asarray(own.vel, float) * lead
        err = np.asarray(target, float) - pred
        v_des = ff + self.CONV_GAIN * err
        hs = float(np.hypot(v_des[0], v_des[1]))
        if hs > self.cfg.v_max:
            v_des[:2] *= self.cfg.v_max / hs
            hs = self.cfg.v_max
        if stop_at is not None:
            # B08 review F1: an entrant that fell behind its take-off (ArduCopter's arming and climb, 7-15 s
            # in uavsim) chased the setpoint and reached the waiting point at 6.6-8.5 m/s, going up to 7.5 m
            # past it towards slot 1. Never faster than it can stop from before the leg's end (07 D79)
            cap = stop_speed(math.dist(pos[:2], stop_at), self.cfg.a_max, self.cfg.response_tau,
                             self.cfg.response_delay)
            if hs > cap:
                v_des[:2] *= cap / hs
        if state == "LANDING":
            on_final = math.dist(pos[:2], pad) < 1.0
            if on_final:
                v_des[2] = -min(self.cfg.descent_max, max(0.3, 0.5 * (pos[2] - z0)))
        v_des[2] = max(-self.cfg.descent_max, min(self.cfg.climb_max, v_des[2]))
        landing = state in ("LANDING", "TAKEOFF")
        floor = -1e9 if landing else self._floor(pos[0], pos[1], self._look_r())
        traffic = self._conv_traffic(t, pos, beacons, s, z0, own.vel)
        sp_out = self.safety.filter(t, self.sysid, pos, v_des, traffic, floor, landing=landing, on_final=on_final,
                                    floor_margin=self.cfg.clearance, v_now=own.vel, v_cap=self.cfg.v_max,
                                    own_landing=state == "LANDING",
                                    own_endurance_s=own.battery_j / max(self.power.hover, 1e-6),
                                    tag=cv.PHASE_NAME[sp.phase])
        self._record(t, own)
        self._telemetry(t, own)
        return sp_out

    CONV_GAIN = 0.8          # 1/s: position error to velocity on the clock path (tracking, not a world value)
    HANDOFF_TOL_M = 0.5      # the uavsim runner hands a take-off to us this far below `takeoff_handoff_m` (runner.py)

    def _conv_takeoff_late(self, t: float, pos, z0: float, s, e: int) -> float:
        """How far its take-off runs behind the clock (07 D127). Until the autopilot hands it over (its height
        reaches `takeoff_handoff_m`, as the uavsim runner judges it) it is at least as late as its launch was held
        and as the time it has spent arming beyond the planned `arm_to_air_s`; at the hand-over that lag is fixed
        for the sortie, and `Schedule.where_late` flies the rest of the take-off that far behind the plan. A drone
        that chased the clock instead flew its out leg low over the next pad as that pad's drone lifted off (B02
        fifth review: 12.38 m with the run's first launch 20.25 s late to velocity control, `uavsim`'s figure)."""
        if self._conv_late is not None:
            return self._conv_late
        if self.state != "TAKEOFF":
            return 0.0
        t_arm = s.takeoff_at(e) + s.inp.arm_to_air_s
        late = max(self._conv_held, t - t_arm)
        if pos[2] - z0 >= s.inp.takeoff_handoff_m - self.HANDOFF_TOL_M:
            self._conv_late = max(0.0, min(late, t - t_arm))
            if self._conv_late > 0.0:
                self.events.append({"t": t, "ev": "conveyor_takeoff_late", "drone": self.name, "entry": e,
                                    "late_s": round(self._conv_late, 2), "held_s": round(self._conv_held, 2),
                                    "limit_s": round(s.late_limit_s(e), 2)})
            return self._conv_late
        return max(0.0, late)

    def _conv_apron_held(self, t: float, beacons: list[Beacon], s) -> bool:
        """Hold its launch (07 D127) while a drone it hears taking off off its schedule (late, so the schedule
        no longer keeps the apron apart) still has its pad, or the rest of its way out to the waiting point,
        within `R_SAFE + buffer` of this drone's pad. Rule 3 of D88: held on its pad, it is safe whether the
        beacon is right or not. A take-off on its schedule is left to the schedule, as in `_conv_traffic`."""
        pad = (float(self.home[0]), float(self.home[1]))
        z0 = float(self.home[2])
        tol = s.inp.buffer_m / 4.0
        view = self._roster_view()
        if not self.hears_reliably() and self._conv_clock_held(t, s, view, pad):
            return True
        # B04 step 3 (07 D149): a drone heard within the heartbeat window counts as it was last heard; a lost beacon
        # (5 % a step at bit-error rate 1e-4, 40 % at 1e-3) is not a drone gone
        heard = {b.sysid: b for b in self._last_b.values() if t - b.t <= self.cfg.heard_window_s}
        heard.update({b.sysid: b for b in beacons})
        for b in heard.values():
            if b.state != "TAKEOFF":
                continue
            bpad = s.pads.get(b.sysid)
            eb = None if bpad is None else s.flying_entry(b.sysid, b.t, view)
            if eb is not None:
                q = s.where(b.t, eb, bpad).pos
                if math.dist(b.pos, (q[0], q[1], z0 + q[2])) <= tol:
                    continue
            if s.apron_path_m(b.pos[:2], pad) < s.inp.min_sep_m:
                return True
        return False

    def _conv_clock_held(self, t: float, s, view, pad) -> bool:
        """B04 step 3 (07 D149), rule 3 of D88: when its own beacons fail too often to see a late take-off, it launches
        only once every earlier take-off whose path passes within `min_sep_m` of its pad has been heard clear since
        that take-off's turn began (on its pad and not taking off, or past this pad for good). A lift-off can run
        later than any bound the clock gives (arming time is the vehicle's), so silence never clears. Held on its
        pad it is safe; the cost is a missed turn, never separation."""
        e = self.conv_entry
        if e is None:
            return False
        j = e - 1
        while j >= 0 and s.takeoff_at(j) > t - 4.0 * s.tm.takeoff_s - 60.0:
            own = view.owner(j)
            p2 = None if own is None or own == self.sysid else s.pads.get(own)
            t0 = s.takeoff_at(j)
            if p2 is not None and s.launches_on(j) and t >= t0 and s.apron_path_m(p2, pad) < s.inp.min_sep_m:
                b = self._last_b.get(own)
                clear = b is not None and b.t >= t0 and (
                    (b.on_ground and b.state != "TAKEOFF") or
                    (not b.on_ground and b.state != "TAKEOFF") or
                    s.apron_path_m(b.pos[:2], pad) >= s.inp.min_sep_m)
                if not clear:
                    return True
            j -= 1
        return False

    def _conv_traffic(self, t: float, pos, beacons: list[Beacon], s, z0: float, vel=None) -> list[Beacon]:
        """The neighbours the safety layer must watch (B02 step 6(a), 07 D119; B04 S7, 07 D152). On the clock schedule
        every pair of scheduled points is at least R_SAFE + buffer apart at every instant (gate items 1 and 2).
        (1) A pair that are both within a quarter of the buffer of their scheduled points are at least R_SAFE + half
        the buffer apart, the other half left for the airframe's dead time: the layer leaves that pair to the
        schedule. Before, the layer changed a command 2713-5317 times a flight on pairs flying their schedules
        24.99-25.05 m apart (08 I20).
        (2) A pair that are both within the buffer of their points, but not both within a quarter of it, is predicted
        along the schedule (`_sched_clear`): each drone's scheduled path, plus its offset from it now, plus the
        offset's measured rate for at most the tracking loop's time constant. It stays traffic only if that comes
        within R_SAFE + buffer inside the safety layer's horizon. Before, the straight line from the measured velocity
        took two neighbours sliding round the sweep's end on curved scheduled paths 29-39 m apart for a conflict:
        40 acting interventions in B10's `uavsim` flight, 34 on station (07 D148).
        (3) Any drone further off its schedule, or one this drone cannot place (no pad known, a turn it does not know
        of, another schedule), stays traffic for the full check, and so does every neighbour while this drone itself
        is further off its schedule than the buffer."""
        e = self.conv_entry
        if e is None or not s.pads:
            return beacons
        buf = s.inp.buffer_m
        tol = buf / 4.0
        pad = (float(self.home[0]), float(self.home[1]))
        here = s.where(t, e, pad).pos
        off_a = np.asarray(pos, float) - np.array((here[0], here[1], z0 + here[2]))
        ea = float(np.linalg.norm(off_a))
        if ea > buf:
            return beacons
        view = self._roster_view()
        out = []
        mine = None
        for b in beacons:
            padb = s.pads.get(b.sysid)
            eb = None if padb is None else s.flying_entry(b.sysid, b.t, view)
            if eb is not None:
                q = s.where(b.t, eb, padb).pos
                off_b = np.asarray(b.pos, float) - np.array((q[0], q[1], z0 + q[2]))
                d_b = float(np.linalg.norm(off_b))
                if ea <= tol and d_b <= tol:
                    continue                             # (1) both on their schedules: the schedule keeps them apart
                if d_b <= buf:
                    if mine is None:
                        mine = self._sched_path(t, s, e, pad, z0, off_a, vel if vel is not None else (0.0, 0.0, 0.0))
                    if self._sched_clear(t, s, mine, eb, padb, z0, off_b, b, pos):
                        continue                         # (2) predicted along the schedule: clear
            out.append(b)
        return out

    SCHED_DT = 0.25          # s: the step of `_sched_path`'s samples (as the land-out and bridge checks, half of theirs)
    TMAX_DIGITS = 6          # a limit read from the battery is rounded to the microsecond (07 D181: float noise only)

    def _sched_path(self, t: float, s, e: int, pad, z0: float, off, vel) -> np.ndarray:
        """This drone's predicted path over the safety layer's horizon (`_conv_traffic` (2)): its scheduled point at
        t + tau, plus its offset now, plus the offset's rate (its own measured velocity minus the schedule's) for at most
        1 / CONV_GAIN. The tracking loop pulls the offset back at CONV_GAIN, so an offset that grows at a rate r under a
        steady disturbance settles near r / CONV_GAIN further out: the straight piece covers that."""
        taus = np.arange(0.0, self.safety.cfg.horizon_s + 1e-9, self.SCHED_DT)
        return self._path_of(s, e, pad, z0, t, t, taus, off, vel)

    def _path_of(self, s, e: int, pad, z0: float, t_meas: float, t: float, taus, off, vel) -> np.ndarray:
        h = 0.25
        p0, p1 = s.where(t_meas - h, e, pad).pos, s.where(t_meas + h, e, pad).pos
        rate = np.asarray(vel, float) - (np.array(p1) - np.array(p0)) / (2 * h)
        tc = 1.0 / self.CONV_GAIN
        P = np.empty((len(taus), 3))
        for i, tau in enumerate(taus):
            q = s.where(t + tau, e, pad).pos
            P[i] = (q[0], q[1], z0 + q[2])
            P[i] += off + rate * min(t + tau - t_meas, tc)
        return P

    def _sched_clear(self, t: float, s, mine: np.ndarray, eb: int, padb, z0: float, off_b, b: Beacon, pos) -> bool:
        """True when neighbour `b` (on its schedule, within the buffer of its point) and this drone, both predicted
        along the schedule (`_sched_path`), stay at least R_SAFE + buffer apart over the horizon, and are now. Its
        offset and its rate come from its beacon, at the beacon's time."""
        sep = self.safety.air.sep
        if math.dist(pos, b.pos) < sep:
            return False
        taus = np.arange(0.0, self.safety.cfg.horizon_s + 1e-9, self.SCHED_DT)
        theirs = self._path_of(s, eb, padb, z0, b.t, t, taus, off_b, b.vel)
        return bool(np.min(np.linalg.norm(theirs - mine, axis=1)) >= sep)

    def _conveyor_tmax(self, t: float, own: OwnState) -> None:
        """A live T_MAX_BATTERY change (S22), seen in its own battery: capacity = hover power x the limit
        (`Battery.full`, `rescale_capacity`). Every drone sees it at the same tick and builds the same new
        schedule (`Schedule.with_tmax`, 07 D111): no message, so none can be lost."""
        if own.battery_frac <= 1e-6:
            # 07 D130: a drone on its pad that had already used more than the new limit reads an empty battery at the
            # drop and cannot see the new capacity until its next battery; it keeps the moment its charge vanished,
            # so it builds the same schedule as everyone else then (it built a different one 48 s later before)
            if own.on_ground and self._conv_e_prev is not None and self._conv_e_prev > 0.0 and own.battery_j <= 0.0:
                self._conv_drop_t = t
            self._conv_e_prev = own.battery_j
            return
        self._conv_e_prev = own.battery_j
        cap = own.battery_j / own.battery_frac
        old, self._conv_cap = self._conv_cap, cap
        if old is None or abs(cap - old) <= 1e-6 * old:
            self._conv_drop_t = None
            return
        t_c = t if self._conv_drop_t is None else self._conv_drop_t
        self._conv_drop_t = None
        # 07 D181: capacity / hover power carries a bit or two of float noise that differs from drone to drone
        # (900.0000000000001 and ...02 where the GCS reads 900.0); rounded off, every drone and the GCS build the
        # schedule from the same value, as D111 says they do, and a design computed once serves them all
        new = self.conv.with_tmax(t_c, round(cap / max(self.power.hover, 1e-6), self.TMAX_DIGITS))
        if new is self.conv:
            return
        J = new.changes[-1][3]
        e = self.conv_entry
        overrun = bool(e is not None and e < J and new.overruns(e))
        self.conv = new
        if self.conv_bridge is not None:
            # 07 D175: its bridge was checked against the old schedule: home at the cruise layer, landing in a gap the
            # new one leaves (`bridge.recall`, the same inputs as the GCS's, so both hold the same route)
            from .bridge import recall
            r2, clear = recall(new, self.conv_bridge, t_c, self._roster_view().owner)
            self.events.append({"t": t, "ev": "bridge_recalled", "drone": self.name, "entry": self.conv_bridge.entry,
                                "dropped": r2 is None, "clear": clear,
                                **({} if r2 is None else {"t_leave": round(r2.t_leave, 2), "t_desc": round(r2.t_desc, 2),
                                                          "t_land": round(r2.t_land, 2),
                                                          "spot": None if r2.spot is None else
                                                          [round(c, 1) for c in r2.spot]})})
            self.conv_bridge = r2
            if r2 is not None and r2.spot is not None:
                # no gap on the apron: from its leave it flies 07 D142's landing on open ground (the same route,
                # as a `land_out.Route`), so the autopilot lands it on the spot and it never launches again
                from .land_out import Route as OutRoute
                self.conv_out = OutRoute(r2.entry, r2.t_leave, r2.pad, 0.0, r2.leave_xy, r2.spot, r2.home_s, r2.z,
                                         r2.descent_s)
        if self.conv_excursion is not None:                  # B12 (07 D212): the same recall as the GCS's
            from .residual import on_tmax
            on_tmax(self, new, t_c, t)
        if overrun and not own.on_ground and self.conv_out is None:
            # 07 D142: given up by the unwind; every given-up drone's route comes from the shared schedule alone
            from .land_out import plan
            view = self._roster_view()
            routes = plan(new, J, lambda k: new.pads.get(view.owner(k)), t_c)
            self.conv_out = routes.get(e)
            self.events.append({"t": t, "ev": "conveyor_land_out_planned", "drone": self.name, "entry": e,
                                "given_up": sorted(k for k in routes), "route": None if self.conv_out is None else {
                                    "t0": round(self.conv_out.t0, 2), "spot": [round(c, 1) for c in self.conv_out.spot],
                                    "t_land": round(self.conv_out.t_land, 1),
                                    "climb": self.conv_out.climb_s > 0.0}})
        if e is not None and e >= J:                         # not launched yet: its turn may be a pause now
            self.conv_entry = self._conv_next(max(self._conv_ready, t), e - 1)
            if self.conv_entry is None and new.successor is not None:   # the line unwinds: its turn is on the new one
                self._conv_to(new.successor)
                self.conv_entry = self._conv_next(max(self._conv_ready, t), 0)
        self.events.append({"t": t, "ev": "conveyor_tmax", "drone": self.name, "t_max_s": round(new.inp.t_max_s, 1),
                            "effect_step": J, "kind": new.changes[-1][0], "n_line": new.changes[-1][4],
                            "pauses": new.changes[-1][5], "entry": self.conv_entry,
                            "successor_t0": None if new.successor is None else round(new.successor.clock.t0, 1),
                            "overrun": overrun})

    def _conv_bridge(self, t: float, own: OwnState, pos, beacons: list[Beacon]):
        """07 D144: fly its bridge (`bridge.Route`): the autopilot's take-off at the launch, up to the cruise layer over
        its pad, over the lost drone's point, home at the cruise layer, and the landing as any lander's (LANDING near
        its pad hands it to the autopilot). Led by the dead time as on the clock."""
        from .bridge import route_pos
        r, s = self.conv_bridge, self.conv
        z0 = float(self.home[2])
        pad = (float(self.home[0]), float(self.home[1]))
        if own.on_ground:
            if self.state in ("LANDING", "BRIDGE") or (self.state == "TAKEOFF" and t > r.t_top):
                self._go("CHARGING", t, "touchdown")
                self.conv_bridge = None
                self._conv_ready = t + s.swap
                self.conv_entry = self._conv_next(self._conv_ready, self._conv_last)
                self.events.append({"t": t, "ev": "bridge_down", "drone": self.name, "entry": r.entry})
                self._telemetry(t, own)
                return None
            if self.state != "TAKEOFF":
                self._go("TAKEOFF", t, "bridge")
                self.events.append({"t": t, "ev": "bridge_launch", "drone": self.name, "entry": r.entry})
        elif self.state == "TAKEOFF" and float(pos[2]) - z0 >= s.inp.takeoff_handoff_m - self.HANDOFF_TOL_M:
            self._go("BRIDGE", t, "airborne")
        self.task = None
        lead = self.cfg.response_delay
        p = route_pos(s, r, t + lead)
        nx = route_pos(s, r, t + lead + 0.5)
        if p is None:
            p = (pad[0], pad[1], 0.0)
        if nx is None:
            nx = (pad[0], pad[1], 0.0)
        down = t + lead >= r.t_desc
        if down and self.state == "BRIDGE":
            self._go("LANDING", t, "bridge_home")
        target = np.array([p[0], p[1], z0 + p[2]])
        ff = (np.array(nx) - np.array(p)) / 0.5
        pred = pos + np.asarray(own.vel, float) * lead
        v_des = ff + self.CONV_GAIN * (target - pred)
        hs = float(np.hypot(v_des[0], v_des[1]))
        if hs > self.cfg.v_max:
            v_des[:2] *= self.cfg.v_max / hs
        on_final = down and math.dist(pos[:2], pad) < 1.0
        if on_final:
            v_des[2] = -min(self.cfg.descent_max, max(0.3, 0.5 * (pos[2] - z0)))
        v_des[2] = max(-self.cfg.descent_max, min(self.cfg.climb_max, v_des[2]))
        landing = self.state in ("LANDING", "TAKEOFF")
        floor = -1e9 if landing else self._floor(pos[0], pos[1], self._look_r())
        self.conv_slot = ("bridge", None, "relay")
        sp = self.safety.filter(t, self.sysid, pos, v_des, beacons, floor, landing=landing, on_final=on_final,
                                floor_margin=self.cfg.clearance, v_now=own.vel, v_cap=self.cfg.v_max,
                                own_landing=self.state == "LANDING",
                                own_endurance_s=own.battery_j / max(self.power.hover, 1e-6), tag="bridge")
        self._record(t, own)
        self._telemetry(t, own)
        return sp

    def _conv_land_out(self, t: float, own: OwnState, pos, beacons: list[Beacon]):
        """07 D142: fly its planned route to open ground (`land_out.Route`), led by the dead time as on the clock."""
        from .land_out import route_pos
        if own.on_ground:
            if self.state != "LANDED_OUT":
                self._go("LANDED_OUT", t, "touchdown_out")
                self.conv_entry = None
                self.events.append({"t": t, "ev": "conveyor_landed_out", "drone": self.name,
                                    "xy": [round(float(pos[0]), 1), round(float(pos[1]), 1)]})
            self._telemetry(t, own)
            return None
        r, s = self.conv_out, self.conv
        if self.state != "LANDING_OUT":
            self._go("LANDING_OUT", t, "given_up")
            self.events.append({"t": t, "ev": "conveyor_land_out", "drone": self.name, "entry": r.entry,
                                "spot": [round(c, 1) for c in r.spot], "z": round(float(pos[2]), 1),
                                "battery_s": round(own.battery_j / max(self.power.hover, 1e-6), 1)})
        self.task = None
        z0 = float(self.home[2])
        lead = self.cfg.response_delay
        p = route_pos(s, r, t + lead)
        nx = route_pos(s, r, t + lead + 0.5)
        if p is None:
            p = (r.spot[0], r.spot[1], 0.0)
        if nx is None:
            nx = (r.spot[0], r.spot[1], 0.0)
        ff = (np.array(nx) - np.array(p)) / 0.5
        pred = pos + np.asarray(own.vel, float) * lead
        v_des = ff + self.CONV_GAIN * (np.array([p[0], p[1], z0 + p[2]]) - pred)
        hs = float(np.hypot(v_des[0], v_des[1]))
        if hs > self.cfg.v_max:
            v_des[:2] *= self.cfg.v_max / hs
        h = float(pos[2]) - self._ground(pos[0], pos[1])
        down = t >= r.t0 + r.climb_s + r.transit_s
        if down and h < 2.0:                                  # touch down gently
            v_des[2] = -max(0.3, 0.5 * h)
        v_des[2] = max(-self.cfg.descent_max, min(self.cfg.climb_max, v_des[2]))
        sp = self.safety.filter(t, self.sysid, pos, v_des, beacons, -1e9 if down else self._floor(pos[0], pos[1], 10.0),
                                landing=down, on_final=down and h < 1.0, floor_margin=self.cfg.clearance,
                                v_now=own.vel, v_cap=self.cfg.v_max, own_landing=down,
                                own_endurance_s=own.battery_j / max(self.power.hover, 1e-6), tag="land_out")
        self._record(t, own)
        self._telemetry(t, own)
        return sp

    def _land_time_s(self, pos, z_hold: float) -> float:
        """Time from the current position to touchdown on the own pad (the LANDING branch)."""
        return (math.dist(pos[:2], self.home[:2]) / self.cfg.land_speed
                + max(z_hold - self.home[2], 0.0) / self.cfg.descent_max + 6.0 + self.cfg.handoff_s)

    def _departure_z(self, pos, z_task: float, look_r: float) -> float:
        """Inside the apron airspace (hold rings), leave on the outbound layer above every holder;
        drop to the task height only once clear of it."""
        if math.dist(pos[:2], self.air.gcs_xy) < self.air.max_hold_r() + self.sep:
            return max(z_task, self._band_z(pos[0], pos[1], "outbound", None, look_r))
        return z_task

    def _apron_busy(self, beacons: list[Beacon]) -> bool:
        """Another vehicle is taking off or landing on the apron (heard by beacon)."""
        r = self.air.apron_r + self.sep
        return any(b.state in ("TAKEOFF", "LANDING") and math.dist(b.pos[:2], self.air.gcs_xy) < r
                   for b in beacons)

    def _task_vel(self, t: float, pos, look_r: float) -> np.ndarray:
        task = self.task
        if task is None:
            return np.zeros(3)
        if task.kind == "return":
            self._go("RETURNING", t, "task_return")
            return np.zeros(3)
        if task.kind == "relay":
            z = self._band_z(task.target[0], task.target[1], "relay", None, look_r)
            z = max(z, self._band_z(pos[0], pos[1], "relay", None, look_r))
            if math.dist(pos[:2], task.target) < 3.0:
                self._go("WORKING", t, "on_station")
            return self._vel_to(pos, (task.target[0], task.target[1], z), self.v_cruise)
        if task.kind == "confirm":
            if self.task_done:
                return self._vel_to(pos, (pos[0], pos[1], pos[2]), 0.0)
            if self.confirm is None:
                self.confirm = {"xy": task.target, "kind": "gcs", "t0": t, "best": {}, "last_cue": t,
                                "phase": 0.0}
                self.resume_state = "WORKING"
                self._go("CONFIRM", t, "gcs_confirm")
            return np.zeros(3)
        if task.kind == "hold":
            z = self._band_z(task.target[0], task.target[1], "search", task.agl_m, look_r)
            return self._vel_to(pos, (task.target[0], task.target[1], z), self.v_cruise)
        # sweep
        wps = task.waypoints or [task.target]
        if self.task_done and not task.tethered:
            # finished an untethered sweep and delivered its data: wait in range for a new plan
            return self._vel_to(pos, (pos[0], pos[1], pos[2]), 0.0)
        if self.wp_idx >= len(wps):
            self.task_done = True
            last = wps[-1]
            z = self._band_z(last[0], last[1], "search", task.agl_m, look_r)
            return self._vel_to(pos, (last[0], last[1], z), self.cfg.search_speed)
        wx, wy = wps[self.wp_idx]
        z = self._band_z(wx, wy, "search", task.agl_m, look_r)
        z = max(z, self._band_z(pos[0], pos[1], "search", task.agl_m, look_r))
        z = self._departure_z(pos, z, look_r)
        in_sector = self.state == "WORKING"
        speed = self.cfg.search_speed if in_sector else self.v_cruise
        if math.dist(pos[:2], (wx, wy)) < 4.0:
            self.wp_idx += 1
            if self.state == "ENROUTE":
                self._go("WORKING", t, "sector_entry")
        return self._vel_to(pos, (wx, wy, z), speed)

    def _confirm_vel(self, t: float, pos) -> np.ndarray:
        c = self.confirm
        if c is None:
            self._go(self.resume_state, t, "no_confirm")
            return np.zeros(3)
        cx, cy = c["xy"]
        r = self.cfg.confirm_orbit_r
        floor = self._floor(cx, cy, r + 2.0)
        z = max(self._ground(cx, cy) + self.cfg.confirm_agl, floor)
        if math.dist(pos[:2], (cx, cy)) > r * 1.5:
            # still on the way: the dwell clock starts on arrival. It used to start when the task was
            # assigned, so a GCS-ordered confirm far away was "rejected" unseen once the dwell ran out,
            # and that rejection thinned the belief around a cue nobody had looked at (07 D30)
            c["t0"] = c["last_cue"] = t
            return self._vel_to(pos, (cx, cy, z), self.v_cruise)
        dwell = t - c["t0"]
        if dwell > self.cfg.confirm_max_dwell or (dwell > self.cfg.confirm_min_dwell
                                                  and t - c["last_cue"] > self.cfg.confirm_max_dwell / 2):
            self._end_confirm(t, "rejected")
            return np.zeros(3)
        omega = (self.cfg.search_speed * 0.5) / r
        c["phase"] += omega * 0.2
        tx, ty = cx + r * math.cos(c["phase"]), cy + r * math.sin(c["phase"])
        return self._vel_to(pos, (tx, ty, z), self.cfg.search_speed * 0.6)

    # ------------------------------------------------------------------ outputs
    def _record(self, t: float, own: OwnState) -> None:
        if t - self.t_last_sample >= 1.0 and self.state in ("WORKING", "CONFIRM", "ENROUTE"):
            v = own.vel
            self.cov_buf.append((round(t, 1), round(own.pos[0], 1), round(own.pos[1], 1),
                                 round(own.agl_m, 1), round(math.hypot(v[0], v[1]), 2),
                                 round(math.atan2(v[1], v[0]), 3)))
            self.t_last_sample = t
        if t - self.t_last_cov >= self.cfg.coverage_period:
            if self.cov_buf:
                self.outbox.append(Packet("coverage", self.name, self.gcs_id, int(self.cfg.pkt["coverage"]), t,
                                          payload={"drone": self.name, "samples": self.cov_buf}))
                self.cov_buf = []
            if self.canopy_buf:
                cells, top, gr, gap = [], [], [], []
                for o in self.canopy_buf:
                    cells += o.cells
                    top += o.canopy_top
                    gr += o.ground
                    gap += o.gap
                self.outbox.append(Packet("canopy", self.name, self.gcs_id, int(self.cfg.pkt["coverage"]), t,
                                          payload={"cells": cells, "top": top, "ground": gr, "gap": gap}))
                self.canopy_buf = []
            self.t_last_cov = t

    def _telemetry(self, t: float, own: OwnState) -> None:
        if t - self.t_last_tel < self.cfg.telemetry_period:
            return
        self.t_last_tel = t
        self.outbox.append(Packet("telemetry", self.name, self.gcs_id, int(self.cfg.pkt["telemetry"]), t,
                                  payload={"name": self.name, "t": t, "pos": list(own.pos), "vel": list(own.vel),
                                           "battery_j": own.battery_j, "battery_frac": own.battery_frac,
                                           "state": self.state, "task": self.task.key if self.task else None,
                                           "task_kind": self.task.kind if self.task else None,
                                           "task_done": self.task_done, "on_ground": own.on_ground,
                                           "agl": own.agl_m,
                                           # conveyor (07 D99, D118): its schedule, the roster it holds, its turn
                                           "conv_tag": self.conv.tag if self.conv is not None else None,
                                           "roster_h": self.roster_h(),
                                           "conv_entry": self.conv_entry,
                                           "conv_bridge": None if self.conv_bridge is None else self.conv_bridge.entry,
                                           "conv_excursion": None if self.conv_excursion is None else self.conv_excursion.part,
                                           # 07 D195: its missed turns whose slot is still in the line (empty)
                                           "conv_missed": self._missed_open(t),
                                           # 07 D146: the drones it heard within the heartbeat timeout
                                           "heard": sorted(k for k, v in self._heard_t.items()
                                                           if t - v <= self.cfg.heard_window_s),
                                           "hears_ok": self.hears_reliably()}))

    def _missed_open(self, t: float) -> list[int]:
        """07 D195: the entries of the schedule in force it missed (held on its pad, or not ready) whose slot has not left
        the line: empty slots that a bridge can still fill, on station now or still to come on station (B05 review: a
        missed entry whose slot is not on station yet still holds the older ones back at the GCS, inside out)."""
        s = self.conv
        if s is None:
            return []
        j = s.clock.last_step(t)
        self.conv_missed = [(tg, e) for tg, e in self.conv_missed if tg == s.tag and j < s.exit_step(e)]
        return [e for _, e in self.conv_missed]

    def hears_reliably(self) -> bool:
        """B04 step 3 (07 D149): its own beacon delivery, measured from the gaps between beacons it heard from one
        drone in the last `beacon_measure_s` (a gap that ended; a drone flying out of range closes none), is good
        enough that a drone in range and alive would be missed for the whole heartbeat window with probability at
        most `hear_miss_p`. With too few gaps to measure, it is not: its "not heard" judges nothing."""
        n = len(self._gaps)
        if n < self.cfg.beacon_measure_min or self._dt <= 0:
            return False
        ratio = n / sum(g for _, g in self._gaps)
        steps = max(1.0, self.cfg.heard_window_s / self._dt)
        return (1.0 - ratio) ** steps <= self.cfg.hear_miss_p

    def take_outbox(self) -> list[Packet]:
        out, self.outbox = self.outbox, []
        return out

    def take_events(self) -> list[dict]:
        out, self.events = self.events, []
        return out
