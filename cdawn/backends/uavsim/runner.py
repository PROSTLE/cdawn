"""The `uavsim` runner: our autonomy flying the organisers' fleet (docs/10 §3, plan step W2.1).

It does each tick what `cdawn/twin/sim.py::Simulation.step` does, with real inputs: MAVLink
telemetry instead of truth kinematics, camera frames → ArUco → `MarkerObs` instead of the sensor
model, our `Battery` on measured velocity (with the sortie cap), and a `Pilot` per drone that turns
the agent's state and safe setpoint into ArduCopter commands. There are no truth checks and no judge
log here: the judges' run log and `uavsim review` are read after the run.

`Agent`, `GCSBrain`, `SafetyLayer`, `Airspace` and `Network` are the twin's objects, unchanged. The
radio is our model over real positions (S21, S24): a packet reaches the GCS process only if
`Network` delivers it. Every value comes from the manifest, the scenario (`uavsim:` block and the
rest) or `params.yaml` (docs/04). Nothing here reads simulator truth (S17) or commands RTL (S6).

Run inside the organisers' container while `uavsim up` is running:

    python3 -m cdawn.backends.uavsim.runner --out <dir> [--params params.yaml] [--duration S]
                                            [--launch-until S] [--policy-mode conveyor] [--schedule-only]

Conveyor mode (brief B08, 07 D92): with `policy.mode: conveyor` (from the scenario, or
`--policy-mode conveyor` on the command line so the scenario file keeps its default) every agent
flies the clock schedule the twin builds (`cdawn/twin/sim.py`, "brief B02 step 3"). The schedule's
clock is the runner's **mission time**: simulation seconds since the end of `connect()` (`t_start`,
logged in the `conveyor_schedule` event). In that mode `--duration` and `--launch-until` count from
`t_start` too. After `--launch-until` no drone on its pad gets a further turn; a drone in the air
flies out its own turn and lands in its own landing window. Without `--launch-until` the schedule's own
end rule ends the line (brief B02 step 2, 07 D114; brief B09 flight 2) and the run stops once the
schedule's last landing window is over and every drone is home.
"""

from __future__ import annotations

import argparse
import json
import math
import signal
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np

from cdawn.autonomy.agent import Agent, AgentConfig
from cdawn.autonomy.gcs import GCSBrain
from cdawn.autonomy.maps import CellGrid
from cdawn.autonomy.observations import Beacon, OwnState
from cdawn.autonomy.relay import feasibility_of
from cdawn.autonomy.safety import Airspace, SafetyConfig, SafetyLayer
from cdawn.autonomy.sensing import SensorSuite
from cdawn.comms.link import LinkModel
from cdawn.comms.network import Network
from cdawn.config import LiveParams, load_manifest_file, load_params, load_scenario
from cdawn.config.geometry import CameraModel
from cdawn.config.manifest import Manifest
from cdawn.eval.mission_log import BeaconTally, MissionLog, SetpointTally, mav_cmd_name, provenance_note
from cdawn.eval.recorder import EventRecorder
from cdawn.models.energy import Battery, RotorPowerModel

from .camera import CameraFeed
from .detect import ArucoDecoder, marker_obs
from .link import ML, MavLink

GCS_ID = "GCS"
SLOW_STEP_S = 1.0          # a GCS or agent step slower than this (wall s) is logged (07 D178): a logging threshold,
                           # not a world value; it changes no command

@dataclass(frozen=True)
class RunnerConfig:
    source_system: int
    rates_hz: dict
    ready_timeout_s: float
    arm_retry_s: float
    command_retry_s: float
    takeoff_handoff_m: float
    land_handoff_m: float
    land_capture_r_m: float
    land_center_tol_m: float
    land_center_speed_mps: float
    land_center_timeout_s: float
    hold_after_s: float
    yaw_follow_speed_mps: float
    ground_z_m: float
    camera_queue: int
    px_sigma: float
    pose_sigma_m: float
    stall_wall_s: float
    autopilot_silent_s: float

    @classmethod
    def from_scenario(cls, sc) -> "RunnerConfig":
        u = "uavsim."
        return cls(int(sc.get(u + "source_system")), dict(sc.get(u + "telemetry_rates_hz")),
                   sc.num(u + "ready_timeout_s"), sc.num(u + "arm_retry_s"), sc.num(u + "command_retry_s"),
                   sc.num(u + "takeoff_handoff_m"), sc.num(u + "land_handoff_m"), sc.num(u + "land_capture_r_m"),
                   sc.num(u + "land_center_tol_m"), sc.num(u + "land_center_speed_mps"),
                   sc.num(u + "land_center_timeout_s"), sc.num(u + "hold_after_s"), sc.num(u + "yaw_follow_speed_mps"), sc.num(u + "ground_z_m"),
                   int(sc.get(u + "camera_queue")), sc.num(u + "marker_px_sigma"), sc.num(u + "pose_sigma_m"),
                   sc.num(u + "stall_wall_s"), sc.num(u + "autopilot_silent_s"))


GROUND, ARMING, TAKEOFF_CMD, AIR, CENTRE, LAND_CMD = "GROUND", "ARMING", "TAKEOFF_CMD", "AIR", "CENTRE", "LAND_CMD"


@dataclass
class Pilot:
    """Turns the agent's state and safe setpoint into ArduCopter commands, without blocking.

    GROUND → (agent TAKEOFF) → ARMING (GUIDED, arm, retried) → TAKEOFF_CMD (NAV_TAKEOFF to the
    hand-off height) → AIR (velocity setpoints) → (agent LANDING, low over the own pad) →
    LAND_CMD (NAV_LAND) → disarmed → GROUND.
    """

    link: MavLink
    pad: tuple[float, float, float]
    cfg: RunnerConfig
    guided_id: int
    phase: str = GROUND
    t_cmd: float = -math.inf
    t_last_sp: float = -math.inf
    t_sortie: float | None = None
    yaw: float | None = None
    centre_z: float = 0.0
    gimbal_sent: bool = False
    withheld: bool = False
    land_here: bool = False          # brief B05 step 1: switched off outside conveyor mode: NAV_LAND where it is
    target: tuple | None = None      # where the current landing touches down (pad or open-ground spot)
    events: list = field(default_factory=list)

    @property
    def on_ground(self) -> bool:
        return self.phase in (GROUND, ARMING)

    @property
    def airborne(self) -> bool:
        return self.phase in (TAKEOFF_CMD, AIR, CENTRE, LAND_CMD)

    def _ev(self, t: float, ev: str, **kw) -> None:
        self.events.append({"t": t, "ev": ev, "drone": self.link.vehicle.name, **kw})

    def _height(self) -> float:
        return self.link.tel.pos[2] - self.pad[2]

    def _takeoff(self) -> None:
        self.link.send_command(ML.MAV_CMD_NAV_TAKEOFF, 0, 0, 0, math.nan, 0, 0, self.cfg.takeoff_handoff_m)

    def _land(self) -> None:
        self.link.send_command(ML.MAV_CMD_NAV_LAND, 0, 0, 0, math.nan, 0, 0, 0)

    def update(self, t: float, agent_state: str, sp: Any, allow_launch: bool, land_xy=None) -> None:
        """`land_xy`: where an agent in LANDING_OUT touches down (07 D142, D145; brief B05 step 1): the route's spot on
        open ground. The pilot centres over it and lands there with NAV_LAND exactly as over its own pad."""
        L, tel, c = self.link, self.link.tel, self.cfg
        if tel.pos is None:
            return
        if self.land_here and self.phase in (TAKEOFF_CMD, AIR):
            self._land()
            self.phase, self.t_cmd, self.target = LAND_CMD, t, tuple(tel.pos[:2])
            self._ev(t, "pilot_land", err_m=0.0, centre_s=0.0, timed_out=False, where="here")
            return
        if self.phase == GROUND:
            if agent_state != "TAKEOFF":
                return
            if not allow_launch:
                if not self.withheld:
                    self._ev(t, "launch_withheld", why="after --launch-until")
                    self.withheld = True
                return
            self.phase, self.t_cmd = ARMING, -math.inf
            self._ev(t, "pilot_arming")
        if self.phase == ARMING:
            if tel.armed:
                self._takeoff()
                self.phase, self.t_cmd, self.t_sortie, self.gimbal_sent = TAKEOFF_CMD, t, t, False
                self._ev(t, "pilot_takeoff", to_m=c.takeoff_handoff_m)
            elif t - self.t_cmd >= c.arm_retry_s:
                if tel.custom_mode != self.guided_id:
                    L.send_command(ML.MAV_CMD_DO_SET_MODE, ML.MAV_MODE_FLAG_CUSTOM_MODE_ENABLED, self.guided_id)
                else:
                    L.send_command(ML.MAV_CMD_COMPONENT_ARM_DISARM, 1)
                self.t_cmd = t
            return
        if self.phase == TAKEOFF_CMD:
            if not tel.armed:                                     # auto-disarmed before lifting: start again
                self.phase, self.t_cmd = ARMING, -math.inf
                self._ev(t, "pilot_disarmed_on_pad")
            elif self._height() >= c.takeoff_handoff_m - 0.5:
                self.phase = AIR
                self._ev(t, "pilot_air")
            elif L.ack(ML.MAV_CMD_NAV_TAKEOFF) != ML.MAV_RESULT_ACCEPTED and t - self.t_cmd >= c.command_retry_s:
                self._takeoff()
                self.t_cmd = t
            return
        if self.phase == AIR:
            if not self.gimbal_sent:
                L.send_command(ML.MAV_CMD_DO_MOUNT_CONTROL, -90.0, 0, 0, 0, 0, 0,
                               ML.MAV_MOUNT_MODE_MAVLINK_TARGETING)
                self.gimbal_sent = True
            if not tel.armed:
                self._land_done(t, "disarmed_in_air_phase")
                return
            p = tel.pos
            out = agent_state == "LANDING_OUT" and land_xy is not None
            goal = (float(land_xy[0]), float(land_xy[1])) if out else self.pad[:2]
            near = math.dist(p[:2], goal) <= c.land_capture_r_m
            # over open ground the height is above the ground, not the pad (the analyser's ground is flat, ground_z_m)
            h = p[2] - c.ground_z_m if out else self._height()
            if (agent_state == "LANDING" or out) and near and h <= c.land_handoff_m:
                # W2.1 run 1: handing straight to LAND while still moving sideways put drones 1.4–2.5 m
                # off a 1.6 m pad. Hold a position target over the pad until centred and slow, then land.
                self.phase, self.t_cmd, self.centre_z, self.target = CENTRE, t, p[2], goal
                self._ev(t, "pilot_centre", err_m=round(math.dist(p[:2], goal), 2),
                         **({"where": "out", "spot": [round(goal[0], 1), round(goal[1], 1)]} if out else {}))
                return
            if sp is not None:
                v = np.asarray(sp.vel, float)
                if math.hypot(v[0], v[1]) > c.yaw_follow_speed_mps:
                    self.yaw = math.atan2(v[1], v[0])
                L.velocity_enu(float(v[0]), float(v[1]), float(v[2]), self.yaw)
                self.t_last_sp = t
            elif t - self.t_last_sp >= c.hold_after_s:
                L.velocity_enu(0.0, 0.0, 0.0, self.yaw)
                self.t_last_sp = t
            return
        if self.phase == CENTRE:
            if not tel.armed:
                self._land_done(t, "disarmed_while_centring")
                return
            p, v = tel.pos, tel.vel or (0.0, 0.0, 0.0)
            goal = self.target or self.pad[:2]
            err = math.dist(p[:2], goal)
            slow = math.hypot(v[0], v[1]) <= c.land_center_speed_mps
            timed_out = t - self.t_cmd >= c.land_center_timeout_s
            if (err <= c.land_center_tol_m and slow) or timed_out:
                self._land()
                self._ev(t, "pilot_land", err_m=round(err, 2), centre_s=round(t - self.t_cmd, 2),
                         timed_out=timed_out)
                self.phase, self.t_cmd = LAND_CMD, t
            else:
                L.position_enu(goal[0], goal[1], self.centre_z)
            return
        if self.phase == LAND_CMD:
            if not tel.armed:
                self._land_done(t, "landed")
            elif L.ack(ML.MAV_CMD_NAV_LAND) != ML.MAV_RESULT_ACCEPTED and t - self.t_cmd >= c.command_retry_s:
                self._land()
                self.t_cmd = t

    def _land_done(self, t: float, how: str) -> None:
        p = self.link.tel.pos
        extra = {}
        if self.target is not None and tuple(self.target) != tuple(self.pad[:2]):
            how = "landed_out" if how == "landed" else how
            extra = {"spot": [round(self.target[0], 1), round(self.target[1], 1)],
                     "spot_err_m": round(math.dist(p[:2], self.target), 2)}
        self._ev(t, "sortie_end", how=how, duration_s=round(t - (self.t_sortie or t), 2),
                 pad_err_m=round(math.dist(p[:2], self.pad[:2]), 2), **extra)
        self.phase, self.t_sortie, self.target = GROUND, None, None

    @property
    def on_pad(self) -> bool:
        p = self.link.tel.pos
        return p is not None and math.dist(p[:2], self.pad[:2]) <= self.cfg.land_capture_r_m


class Runner:
    def __init__(self, *, scenario: str, out: Path | None, manifest: Manifest | None = None,
                 params_path: str | None = None, seed: int = 0, links: dict | None = None,
                 feed: Any = None, decoder: Any = None, overrides: dict | None = None):
        sc = load_scenario(scenario)
        if overrides:
            sc = sc.with_overrides(overrides)
        self.sc = sc
        self.mode = sc.opt("policy.mode", "frontier")
        self.conveyor = None                     # the clock schedule in conveyor mode (attached in connect)
        self.t_start: float | None = None        # mission time 0 on the runner's clock
        self.design_wall_s: float | None = None  # wall seconds the schedule took to build (brief B10 S10)
        self.not_possible: dict | None = None    # 07 D238: the `mission_not_possible` event when no line flies
        self.cfg = RunnerConfig.from_scenario(sc)
        self.m = manifest or load_manifest_file()
        ep = load_params(params_path)
        self.live = LiveParams.from_eval(ep, sc.num("comms.r_comm_ceiling_m"))
        self.rng = np.random.default_rng(seed)
        self.suite = SensorSuite.from_scenario(sc, kinds=self.m.sensor_kinds())
        self.power = RotorPowerModel.from_scenario(sc)
        self.linkm = LinkModel.from_scenario(sc)
        self.grid = CellGrid.over(self.m.extent_enu, sc.num("belief.cell_m"))
        self.net = Network(self.linkm, GCS_ID, sc.num("comms.ttl_s"), int(sc.get("comms.packet_bytes.coverage")),
                           self.rng)
        self.net.delivered_cb = self._delivered
        from cdawn.autonomy import geofence
        self.air = Airspace.derive(self.m, self.live.r_safe_m, sc.num("policy.separation_buffer_m"),
                                   sc.num("world.gcs.pads.spacing_m"),
                                   shape=geofence.from_scenario(sc, self.m) if self.mode == "conveyor" else None)   # 07 D263
        # From the scenario, so the look-ahead carries the airframe's lag and dead time (B02 review, finding 4)
        self.safety = SafetyLayer(SafetyConfig.from_scenario(sc), self.air)
        self.gcs = GCSBrain(self.m, sc, self.live, self.suite, self.power, self.air, GCS_ID)
        acfg = AgentConfig.from_scenario(sc)
        self.agents: dict[str, Agent] = {}
        self.batt: dict[str, Battery] = {}
        self.swap_until: dict[str, float | None] = {}
        for v in self.m.vehicles:
            # 07 D197: each drone its own airspace and safety layer (the GCS keeps `self.air`), as the twin; the
            # layers share only their intervention log
            air = self.air.copy()
            safety = SafetyLayer(self.safety.cfg, air, log=self.safety.interventions)
            self.agents[v.name] = Agent(v.name, v.sysid, v.spawn_enu, acfg, air, safety, self.power,
                                        self.grid, sc.num("belief.prior_gap_fraction"),
                                        sc.num("forest.canopy_prior_max_m"), sc.num("forest.canopy_prior_outside_m"),
                                        GCS_ID)
            self.batt[v.name] = Battery.full(self.power, self.live.t_max_battery_s)
            self.swap_until[v.name] = None
        self.rec = EventRecorder(out)
        self.rec.provenance(backend="uavsim", scenario=sc.name, scenario_sources=sc.sources,
                            scenario_sha256=sc.sha256(), manifest_sha256=self.m.sha256, manifest_source=self.m.source,
                            params_path=ep.source, params={"R_SAFE": ep.r_safe_m, "R_COMM": ep.r_comm_m,
                                                           "T_MAX_BATTERY_s": ep.t_max_battery_s},
                            fleet=len(self.m.vehicles), seed=seed, intrinsics_source="declared_fov+frame_size",
                            feasibility=self.gcs.feasibility(len(self.m.vehicles)))
        # the organisers' mission log (03 S71, 07 D241), beside events.jsonl in every run that has an output folder
        self.mlog = (MissionLog(out, backend="uavsim", gcs_id=GCS_ID, ground_z=self.cfg.ground_z_m,
                                clock="ardupilot_time_boot_ms") if out is not None else None)
        self._beacons, self._setpoints = BeaconTally(), SetpointTally()
        self.links: dict[str, MavLink] = links or {
            v.name: MavLink(v, source_system=self.cfg.source_system, stall_wall_s=self.cfg.stall_wall_s,
                            log=self._link_log(v.name)) for v in self.m.vehicles}
        if self.mlog is not None:
            for name, L in self.links.items():
                self._tap_link(name, L)
        self.feed = feed if feed is not None else CameraFeed(self.m.vehicles, queue_len=self.cfg.camera_queue)
        self.decoder = decoder if decoder is not None else ArucoDecoder(self.m.marker_dictionary, self.m.marker_ids)
        self.hfov = sc.num("sensors.rgb.hfov_rad")
        self.cams: dict[str, CameraModel] = {}
        self.pilots: dict[str, Pilot] = {}
        self.decodes = {v.name: 0 for v in self.m.vehicles}
        self.t = 0.0
        self.t_last_state = -math.inf
        self._slow: list[dict] = []          # this tick's `runner_slow_step` records, logged with the next tick's overrun
        # brief B05 step 1 (inject.py): our own disturbances on our own aircraft
        self.radio_off: set[str] = set()         # no beacons in or out, no packets, not connected
        self.switched_off: set[str] = set()      # 07 D145: switched off from the panel; never launches again
        self.autopilot_dead: set[str] = set()    # 07 D157: its own autopilot went silent; the aircraft has failed
        self._ap_seen: dict[str, int] = {}       # 07 D232: each link's autopilot-message count at the last check
        self._dead_radio: set[str] = set()       # 07 D232: radios this runner cut for a silence (not the panel's)
        self.gcs_up = True                       # False during the panel's GCS outage (the twin's `gcs_up`, B06)
        self.injector = None                     # an inject.Injector, ticked at the start of every step
        self.state_period = sc.num("mission.telemetry_log_period_s")
        self.dt = sc.num("mission.sim_dt_s")

    def _link_log(self, name: str):
        def log(ev: dict) -> None:
            if ev.get("ev") in ("statustext", "connected"):
                self.rec.event({**ev, "drone": name})
        return log

    def _tap_link(self, name: str, L: MavLink) -> None:
        """Mission log only (S71 `command`): the link's COMMAND_LONG records and its setpoints, as they are sent."""
        prev = L._log

        def log(ev: dict) -> None:
            prev(ev)
            if ev.get("ev") == "command":
                t = ev.get("t")
                self.mlog.command(self.t if t is None else t, name, "COMMAND_LONG",
                                  {"command": mav_cmd_name(ev["command"]), "command_id": int(ev["command"]),
                                   "params": list(ev.get("params", [])), "confirmation": ev.get("attempt", 0)})
        L._log = log
        L.on_setpoint = lambda kind, enu, yaw, n=name: self._setpoints.add(n, kind, enu, yaw)

    def _delivered(self, pkt, t_rx: float) -> None:
        if pkt.dst == GCS_ID:
            if self.gcs_up:                      # the twin's rule: nothing reaches a silent GCS
                n0 = len(self.gcs.found)
                self.gcs.on_packet(pkt, t_rx)
                if self.mlog is not None:
                    self._log_delivery(pkt, t_rx, self.gcs.found[n0:])
        elif pkt.dst in self.agents and pkt.kind == "plan":
            self.agents[pkt.dst].on_plan(pkt.payload, t_rx)
            if self.mlog is not None:
                self._log_delivery(pkt, t_rx, ())

    def _log_delivery(self, pkt, t_rx: float, claimed) -> None:
        """Mission log (S71): the message as delivered, and the GCS's claim of a site if this report made one. The
        report's image is the frame the reporting drone decoded the marker in (saved by `_frames`)."""
        self.mlog.packet(pkt, self.t, t_rx)
        for f in claimed:
            img = self.mlog.images.get((pkt.payload or {}).get("image_id"))
            self.mlog.report(self.t, pkt, f, img)

    def connect(self) -> None:
        """Connect every drone (system id checked), request rates, wait until each can fly, put it in GUIDED.
        In conveyor mode the schedule is built first (B14 review F3): on the 1 km world its design takes minutes of wall
        time, and built after `t_start` it would cost mission time while the simulation runs on."""
        if self.mode == "conveyor":
            from cdawn.autonomy.conveyor import NoLine
            try:
                self._build_conveyor()
            except NoLine as e:
                # 07 D238 (W9.2 F2): no line flies at these values. S32's flag goes in the run's own log; no link is
                # connected, so no drone is armed, put in GUIDED or sent anywhere (never RTL, S6): all stay on their pads
                self.not_possible = e.event(self.t)
                self.rec.event(self.not_possible)
                # the mission log opens with its start and ends with `abort` naming why (LOGGING.md); no link is read,
                # so there is no simulation clock to stamp it with, and the record says so
                self._log_start(clock="none: refused before any drone was connected")
                return
        self.feed.start()
        for L in self.links.values():
            L.connect()
            L.request_rates(self.cfg.rates_hz)
        for name, L in self.links.items():
            L.wait_until(lambda L=L: L.ready_to_fly and L.tel.pos is not None, self.cfg.ready_timeout_s,
                         "GPS fix and EKF position", tick=self._pump_all)
            L.set_mode("GUIDED")
            v = self.m.vehicle(name)
            self.pilots[name] = Pilot(L, tuple(v.spawn_enu[:3]), self.cfg, L.mode_id("GUIDED"))
            self.rec.event({"t": L.t, "ev": "drone_ready", "drone": name, "pos": L.tel.pos,
                            "pad": v.spawn_enu[:3]})
        self.t = self._clock()
        self.t_start = self.t
        if self.mode == "conveyor":
            self._attach_conveyor()
        self._log_start()

    def _log_start(self, clock: str | None = None) -> None:
        if self.mlog is None:
            return
        ep = {"R_SAFE": self.live.r_safe_m, "R_COMM": self.live.r_comm_m, "T_MAX_BATTERY_s": self.live.t_max_battery_s}
        self.mlog.mission(self.t if self.t_start is None else self.t_start, "start",
                          provenance_note("uavsim", self.sc.name, len(self.m.vehicles), ep, self.mode),
                          clock=clock or self.mlog.clock, fleet=[v.name for v in self.m.vehicles], policy=self.mode)

    def _attach_conveyor(self) -> None:
        """Brief B08 step 1: the twin's schedule (`schedule_from_scenario`, as `cdawn/twin/sim.py` builds
        it, step 1's take-off at mission time 0) with its clock origin moved to `t_start`, attached to
        every agent and to the GCS. `Schedule.shifted` keeps the end rule's line end (brief B09 flight 2);
        rebuilding the schedule from its parts, as B08 did, would drop it. The GCS gets the same schedule
        (B02 review, finding 5; brief B09 flight 3): it judges a silent drone lost from where this schedule
        puts it, and its rosters carry this schedule's tag, the only one the drones keep rosters for."""
        base = self._conveyor_base if getattr(self, "_conveyor_base", None) is not None else self._build_conveyor()
        self.conveyor = s = base.shifted(self.t_start)
        for ag in self.agents.values():
            ag.attach_conveyor(s)
        self.gcs.attach_conveyor(s)
        self.rec.event({"t": self.t, "ev": "conveyor_schedule", **self.schedule_summary()})

    def _build_conveyor(self):
        """The schedule in mission time (step 1's take-off at 0), built before any drone connects (B14 review F3)."""
        from cdawn.autonomy.conveyor import schedule_from_scenario
        w0 = time.perf_counter()
        self._conveyor_base = schedule_from_scenario(self.sc, self.m, self.live.r_comm_m, self.live.r_safe_m,
                                                     self.live.t_max_battery_s)
        # brief B10 S10: what `formation.design` + the schedule cost on this machine (wall seconds; each drone and
        # the GCS run the same call at the start). Since B14 review F3 it is spent before `t_start`
        self.design_wall_s = round(time.perf_counter() - w0, 3)
        return self._conveyor_base

    def schedule_summary(self, steps: int | None = None) -> dict:
        """The schedule in mission seconds: chain, timing and the first `steps` turns (default two rounds
        of the roster)."""
        s = self.conveyor
        ts = self.t_start or 0.0
        k = len(s.roster.sysids)
        names = {v.sysid: v.name for v in self.m.vehicles}
        turns = []
        for j in range(1, (steps or 2 * k) + 1):
            turns.append({"step": j, "drone": names.get(s.roster.owner(j)),
                          "takeoff": round(s.takeoff_at(j) - ts, 2), "step_time": round(s.clock.step_time(j) - ts, 2),
                          "descent_start": round(s.descent_start(j) - ts, 2), "ready": round(s.ready_at(j) - ts, 2)})
        return {"t_start": ts, "n_slots": s.ch.n_slots, "n_link": s.ch.n_link, "split": bool(s.ch.split),
                "covered_fraction": round(s.ch.covered_fraction, 4), "sweep_mps": round(s.ch.sweep_mps, 2),
                "design_wall_s": self.design_wall_s, "period_s": round(s.ch.period_s, 2),
                "fill_period_s": round(s.tm.fill_period_s, 2), "n_fill": s.clock.n_fill,
                "takeoff_s": round(s.tm.takeoff_s, 2), "fleet_needed": s.ch.fleet_needed,
                "relay_spacing_fraction": s.inp.spacing_fraction,          # 07 D199: above the scenario's on a fallback
                "roster": [names.get(i) for i in s.roster.sysids], "search_agl_m": s.zs, "return_agl_m": s.zr,
                "landing_budget_s": s.landing_budget, "swap_s": s.swap, "turns": turns}

    def last_landing_s(self) -> float | None:
        """The last landing of the schedule the GCS holds now and of every successor it hands over to (after a
        T_MAX_BATTERY drop the line unwinds and a successor refills it, 07 D117, D182). Ends the run only."""
        s = self.gcs.turns.s if getattr(self.gcs, "turns", None) is not None else self.conveyor
        out = None
        while s is not None:
            ll = s.last_landing_s()
            if ll is not None:
                out = ll if out is None else max(out, ll)
            s = s.successor
        return out

    def _log_slow(self, overrun_s: float | None) -> None:
        """B05 review F2: the `runner_slow_step` records of the tick before, with `sim_s` = that tick's overrun: how far
        the simulation clock ran past one tick while the runner was busy (nothing reads the links during a step, so
        the clock right after it, used before, was always the step's own time). One overrun for the whole tick: every
        slow step in it shares it. None at the end of the run (no next tick). Logging only."""
        for r in self._slow:
            self.rec.event({**r, "sim_s": overrun_s})
        self._slow = []

    def _pump_all(self) -> None:
        for L in self.links.values():
            L.pump()

    def _check_autopilots(self, t: float) -> None:
        """07 D157 (brief B05 step 3): a drone whose own autopilot has sent nothing for `autopilot_silent_s` of
        simulation time while the other drones' clocks run has failed as an aircraft (the evaluators stop its SITL
        process). Its companion computer and radio share its power, so the runner stops its software and its radio:
        from then on it is silent, and the other drones and the GCS learn of it only from that silence (07 D146).
        Only this drone's own link is read: never the act that stopped it, never ground truth. Logged for the record
        only (`autopilot_silent`); no agent or GCS reads the runner's log.

        07 D232: "sent nothing" means nothing at all. A link counts as silent only if its autopilot delivered no message
        since the last check, as well as lagging the clock. After a runner step that overran (B14 flight B: GCS steps of
        32-48 s wall), each link's socket holds a backlog the drain has only just read, so a live link can lag the
        newest one by seconds while it delivers hundreds of messages; flight B judged 11 such live autopilots dead in
        one tick and 7 drones hovered uncommanded to the end. A stopped autopilot delivers none, so D157's case is
        unchanged. A link judged silent that later catches up within `autopilot_silent_s` again was misjudged: it is
        restored (`autopilot_back`), its software and the radio this check cut running again."""
        thr = self.cfg.autopilot_silent_s
        for n, L in self.links.items():
            seen, self._ap_seen[n] = self._ap_seen.get(n), L.ap_msgs
            if L.t is None:
                continue
            if n in self.autopilot_dead:
                if L.ap_msgs != seen and t - L.t <= thr:
                    self.autopilot_dead.discard(n)
                    if n in self._dead_radio:
                        self._dead_radio.discard(n)
                        self.radio_off.discard(n)
                    self.rec.event({"t": t, "ev": "autopilot_back", "drone": n, "last_msg_t": round(L.t, 3),
                                    "pilot_phase": self.pilots[n].phase, **self.slot_of(n)})
                continue
            if t - L.t <= thr or L.ap_msgs != seen:
                continue
            self.autopilot_dead.add(n)
            if n not in self.radio_off:
                self._dead_radio.add(n)
            self.radio_off.add(n)
            self.net.drop_node_queue(n)
            self.rec.event({"t": t, "ev": "autopilot_silent", "drone": n, "last_msg_t": round(L.t, 3),
                            "silence_s": round(t - L.t, 3), "pilot_phase": self.pilots[n].phase, **self.slot_of(n)})

    def _clock(self) -> float:
        ts = [L.t for L in self.links.values() if L.t is not None]
        return max(ts) if ts else 0.0

    def step(self, allow_launch: bool = True) -> None:
        """One tick of `mission.sim_dt_s` simulation seconds (the twin's `Simulation.step`)."""
        t_next = self.t + self.dt
        # block on a drone that still answers: the evaluators may stop any drone's autopilot, the first too (07 D157)
        first = next((L for n, L in self.links.items() if n not in self.autopilot_dead), next(iter(self.links.values())))
        while self._clock() < t_next:
            first.pump(block=True)
            self._pump_all()
        t_prev, self.t = self.t, round(self._clock(), 3)
        dt, t = self.t - t_prev, self.t
        self._log_slow(round(max(0.0, dt - self.dt), 3))
        self._check_autopilots(t)
        self._frames(t)
        if self.injector is not None:
            self.injector.tick(t)
        gx, gy, gz = self.m.gcs_pose_enu
        positions = {GCS_ID: (gx, gy, gz + self.sc.num("comms.gcs_antenna_m"))}
        up = {GCS_ID: self.gcs_up}               # GCS outage: the GCS node has no link, so no packet in or out
        for n, L in self.links.items():
            if L.tel.pos is not None:
                positions[n], up[n] = tuple(L.tel.pos), n not in self.radio_off
        lp = self.live.snapshot()
        self.net.rebuild(positions, up, lp["r_comm_m"], lp["ber"], lambda a, b: True, lambda a, b: 0.0)
        tel_bytes = int(self.sc.get("comms.packet_bytes.telemetry"))
        for n, ag in self.agents.items():
            L, pil = self.links[n], self.pilots[n]
            if L.tel.pos is None or n in self.autopilot_dead:
                continue                                 # a failed aircraft: its software and radio are gone
            self._battery(n, pil, t, dt)
            b = self.batt[n]
            pos = tuple(L.tel.pos)
            own = OwnState(n, t, pos, tuple(L.tel.vel or (0.0, 0.0, 0.0)), pos[2] - self.cfg.ground_z_m,
                           b.fraction, b.energy_j, pil.on_ground, True)
            beacons = []
            silent = n in self.radio_off
            for mname in ([] if silent else self.net.neighbours(n)):
                e = self.net.edges.get((n, mname))
                if (mname == GCS_ID or e is None
                        or self.rng.random() < self.net.lossy(self.linkm.per(e.ber, tel_bytes))):
                    continue
                u = self.links[mname]
                if self.mlog is not None:
                    self._beacons.add(mname, n)
                beacons.append(Beacon(mname, u.sysid, tuple(u.tel.pos), tuple(u.tel.vel or (0.0, 0.0, 0.0)), t,
                                      self.agents[mname].state, self.pilots[mname].on_ground,
                                      self.batt[mname].energy_j / max(self.power.hover, 1e-6)))
            w0 = time.perf_counter()
            sp = ag.step(t, dt, own, beacons, (not silent) and self.net.connected(n))
            wall = time.perf_counter() - w0
            if wall > SLOW_STEP_S:                       # 07 D178, as the GCS's below
                self._slow.append({"t": t, "ev": "runner_slow_step", "part": n, "wall_s": round(wall, 3)})
            for p in ag.take_outbox():
                if not silent:                           # radio off: nothing leaves the airframe (the twin's rule)
                    self.net.send(p)
            for e in ag.take_events():
                self.rec.event(e)
            if (self.conveyor is not None and not allow_launch and pil.phase == GROUND
                    and ag.state in ("CHARGING", "PAD_READY") and ag.conv_entry is not None):
                # B08 step 2: after --launch-until a drone on its pad gets no further turn
                self.rec.event({"t": t, "ev": "conveyor_turn_withheld", "drone": n, "entry": ag.conv_entry})
                ag.conv_entry = None
            out = getattr(ag, "conv_out", None)
            pil.update(t, ag.state, sp, allow_launch and n not in self.switched_off,
                       land_xy=out.spot if (out is not None and ag.state == "LANDING_OUT") else None)
            for e in pil.events:
                self.rec.event(e)
            pil.events.clear()
        if self.gcs_up:                                  # GCS outage: the GCS waits, as the twin's (`Simulation.step`)
            self._gcs_step(t)
        self.net.step(t, dt)
        if t - self.t_last_state >= self.state_period:
            self.t_last_state = t
            self._log_state(t)

    def _gcs_step(self, t: float) -> None:
        for n, r in self.gcs.take_switch_routes():       # 07 D145: the panel's channel, not the radio (as the twin)
            self.agents[n].switch_route(r, t)
            self.rec.event({"t": t, "ev": "switch_route_handed", "drone": n, "t0": round(r.t0, 2),
                            "spot": [round(c, 1) for c in r.spot]})
            if self.mlog is not None:
                self.mlog.comms(t, GCS_ID, n, "switch_route", f"switched off: land at open-ground spot "
                                f"({r.spot[0]:.1f}, {r.spot[1]:.1f}) from {r.t0:.1f} s", channel="panel")
        w0 = time.perf_counter()
        for p in self.gcs.step(t):
            self.net.send(p)
        wall = time.perf_counter() - w0
        for e in self.gcs.take_events():
            self.rec.event(e)
        if wall > SLOW_STEP_S:
            # 07 D178: ArduPilot flies on while the runner computes; a step this slow is logged with what it cost in
            # simulation time (B05 step 2 found 10-21 s of it after a loss). Logging only
            self._slow.append({"t": t, "ev": "runner_slow_step", "part": "gcs", "wall_s": round(wall, 3)})

    def _battery(self, n: str, pil: Pilot, t: float, dt: float) -> None:
        """Our battery model on real velocity (10 §5); swap after `vehicle.battery_swap_s` on the pad."""
        if pil.airborne:
            v = self.links[n].tel.vel or (0.0, 0.0, 0.0)
            self.batt[n].drain(self.power.power(float(math.hypot(v[0], v[1])), float(v[2])), dt)
            self.swap_until[n] = None
        elif pil.phase == GROUND and pil.on_pad:          # landed out on open ground (07 D142, D145): no swap
            if self.swap_until[n] is None and self.batt[n].fraction < 0.999:
                self.swap_until[n] = t + self.sc.num("vehicle.battery_swap_s")
            if self.swap_until[n] is not None and t >= self.swap_until[n]:
                self.batt[n] = Battery.full(self.power, self.live.t_max_battery_s)
                self.swap_until[n] = None
                self.rec.event({"t": t, "ev": "battery_swapped", "drone": n})

    def _frames(self, t: float) -> None:
        """Decode every waiting frame of a drone in AIR with the gimbal commanded to nadir."""
        for n, pil in self.pilots.items():
            frames = self.feed.take(n)
            if pil.phase != AIR or not pil.gimbal_sent or n in self.autopilot_dead:
                continue
            L = self.links[n]
            for fr in frames:
                if self.mlog is not None:
                    self.mlog.clock_sample(fr.t - t)     # S71 (c): sim time from the camera header stamps
                cam = self.cams.get(n)
                if cam is None or (cam.width_px, cam.height_px) != (fr.width, fr.height):
                    cam = self.cams[n] = CameraModel.from_fov(fr.width, fr.height, self.hfov)
                pose, att = L.pose_at(fr.t), L.attitude_at(fr.t)
                if pose is None or att is None or pose.pos[2] - self.cfg.ground_z_m <= 0:
                    continue
                for d in self.decoder.decode(fr.gray):
                    self.decodes[n] += 1
                    obs = marker_obs(n, fr.t, d, cam, pose.pos, att.yaw, self.cfg.ground_z_m,
                                     self.cfg.px_sigma, self.cfg.pose_sigma_m)
                    if self.mlog is not None and d.marker_id not in self.agents[n].reported_ids:
                        # this frame is the one the drone reports the marker with (`Agent.on_obs`): keep it
                        img = getattr(fr, "rgb", None)
                        self.mlog.save_frame(obs.image_id, fr.gray if img is None else img, d.corners_px)
                    self.agents[n].on_obs(obs, t)

    def _log_state(self, t: float) -> None:
        drones = {}
        for n, ag in self.agents.items():
            L, pil = self.links[n], self.pilots[n]
            drones[n] = {"pos": None if L.tel.pos is None else [round(x, 2) for x in L.tel.pos],
                         "state": ag.state, "phase": pil.phase, "batt": round(self.batt[n].fraction, 4),
                         "task": ag.task.key if ag.task else None, "task_kind": ag.task.kind if ag.task else None,
                         "connected": self.net.connected(n), "hops": self.net.hops.get(n),
                         "armed": L.tel.armed, "mode": L.tel.mode, "radio": n not in self.radio_off,
                         # brief B06 U13 (e), (g): the conveyor slot, the autopilot's heading (ENU rad)
                         "slot": self.slot_of(n), "yaw": None if L.tel.yaw is None else round(L.tel.yaw, 3)}
        clocks = [L.t for n, L in self.links.items() if L.t is not None and n not in self.autopilot_dead]
        self.rec.event({"t": t, "ev": "state", "drones": drones,
                        "clock_spread_s": round(max(clocks) - min(clocks), 3) if clocks else None})
        airborne = [n for n, p in self.pilots.items() if p.airborne]
        if self.mlog is not None:
            self._beacons.flush(self.mlog, t, self.state_period)
            self._setpoints.flush(self.mlog, t)
        self.rec.event({"t": t, "ev": "topology", "airborne": airborne,
                        "connected": [n for n in airborne if self.net.connected(n) and n not in self.radio_off],
                        "radio_off": sorted(self.radio_off),
                        "edges": len(self.net.edges) // 2, "r_comm": self.live.r_comm_m, "ber": self.live.ber,
                        "found": len(self.gcs.found), **self._console_fields()})

    def _console_fields(self) -> dict:
        """Brief B06 U13 (a)-(d), (f), logging only (07 D166): what the console reads in the twin, logged so it can
        read a `uavsim` run too. Nothing here draws a random number, moves a packet or runs the analyser: the links
        as the twin's console lists them (`cdawn/server/app.py`: a, b, delivery ratio of a 256 B packet, on the
        route tree), the network's running summary, the store-and-forward count, the parameters in force, and the
        feasibility of the line the GCS flies (`relay.feasibility_of`, recomputed only when that line changes)."""
        links, seen = [], set()
        for (a, b), e in self.net.edges.items():
            if (b, a) in seen:
                continue
            seen.add((a, b))
            on_route = self.net.parent.get(a) == b or self.net.parent.get(b) == a
            links.append([a, b, round(1.0 - self.linkm.per(e.ber, 256), 3), on_route])
        line = self.gcs.turns.s if self.gcs.turns is not None else None
        if line is not None and getattr(self, "_feas_line", None) is not line:
            self._feas_line, self._feas = line, feasibility_of(line.ch, line.tm, line.inp, len(self.agents))
        elif line is None and getattr(self, "_feas", None) is None:
            self._feas = self.gcs.feasibility(len(self.agents))           # frontier mode: the relay analysis
        return {"links": links, "network": self.net.summary(),
                "queued": self.net.queued_count(("report", "image", "coverage", "candidate", "canopy")),
                "params": {**self.live.snapshot(), "loss": self.net.loss}, "gcs_up": self.gcs_up,
                "feasibility": self._feas}

    def slot_of(self, name: str) -> dict:
        """Where a conveyor drone is on the line now (the twin's `_slot_of`, brief B04 step 0 (a)): its schedule phase,
        and on station its slot coordinate and whether that slot is a link or a search slot. Empty otherwise."""
        sl = getattr(self.agents[name], "conv_slot", None)
        if self.conveyor is None or sl is None:
            return {}
        phase, q, kind = sl
        out = {"phase": phase}
        if q is not None:
            out.update(slot=round(float(q), 2), slot_kind="link" if kind == "relay" else "search")
        return out

    def all_home(self) -> bool:
        """Every drone on its pad and disarmed. An agent that wants to launch after `--launch-until`
        stays in TAKEOFF on the pad (W2.1 run 1), so the pilots' phase decides, not the agents' state.
        A drone whose autopilot has gone silent (07 D157) is a wreck, not ours to bring home: it does not count."""
        return all(p.phase == GROUND for n, p in self.pilots.items() if n not in self.autopilot_dead)

    def safety_interventions(self) -> list[dict]:
        """Every record of every safety layer the agents fly with (brief B10 step 1, B09 follow-up a): the runner's
        own and any other an agent holds, each log counted once (the drones' layers share the runner's log, 07 D197).
        One record per conflict the layer flagged: the drone, `t` on the runner's clock (the time the agent stepped
        with), `min_cpa_m`, `dv` (command out − command in) and `tag` (what the drone was doing). The twin writes
        the same layer's count into its `mission_end`."""
        layers, seen = [], set()
        for lay in (self.safety, *(getattr(a, "safety", None) for a in self.agents.values())):
            if lay is not None and id(lay.interventions) not in seen:
                seen.add(id(lay.interventions))
                layers.append(lay)
        names = {v.sysid: v.name for v in self.m.vehicles}
        out = [{"drone": names.get(r["sysid"], r["sysid"]), "t": r["t"], "min_cpa_m": r["min_cpa_m"], "dv": r["dv"],
                "tag": r.get("tag")} for lay in layers for r in lay.interventions]
        return sorted(out, key=lambda r: r["t"])

    def finish(self, why: str) -> dict:
        self._log_slow(None)
        iv = self.safety_interventions()
        summary = {"t": self.t, "ev": "mission_end", "why": why, "network": self.net.summary(),
                   "safety_interventions": len(iv),
                   # the twin's rule (`cdawn/twin/sim.py::finish`): acting = some component of dv over 0.01 m/s
                   "safety_interventions_acting": sum(1 for r in iv if max(abs(x) for x in r["dv"]) > 0.01),
                   "safety_intervention_list": iv,
                   "found": self.gcs.found, "decodes": self.decodes, "camera": self.feed.stats(),
                   "camera_errors": list(getattr(self.feed, "errors", []))[:10],
                   "phases": {n: p.phase for n, p in self.pilots.items()},
                   "switched_off": sorted(self.switched_off), "radio_off": sorted(self.radio_off),
                   "autopilot_dead": sorted(self.autopilot_dead)}
        self.rec.event(summary)
        self.rec.close()
        if self.mlog is not None:
            self.mlog.end(self.t, why, sites_claimed=len(self.gcs.found))
            self.mlog.close()
        return summary

    def close(self) -> None:
        try:
            self.feed.stop()
        finally:
            for L in self.links.values():
                L.close()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True)
    ap.add_argument("--scenario", default="uavsim_forest_1000")
    ap.add_argument("--manifest")
    ap.add_argument("--params", help="params.yaml (R_SAFE, R_COMM, T_MAX_BATTERY); default as in docs/04 §2")
    ap.add_argument("--duration", type=float, help="stop at this simulation time (default mission.duration_s)")
    ap.add_argument("--launch-until", type=float, default=math.inf,
                    help="no new take-off after this simulation time; the run ends when every drone is home")
    ap.add_argument("--seed", type=int, default=0, help="for the radio model's random draws")
    ap.add_argument("--policy-mode", choices=("frontier", "conveyor"),
                    help="override the scenario's policy.mode (B08); in conveyor mode times count from t_start")
    ap.add_argument("--schedule-only", action="store_true",
                    help="connect, build and print the conveyor schedule, then stop: no take-off")
    ap.add_argument("--inject", help="panel commands to apply, JSON lines with 't' (mission s) and 'cmd' (inject.py)")
    ap.add_argument("--panel-port", type=int, help="also take live panel commands on 127.0.0.1:PORT (POST /command)")
    args = ap.parse_args()

    def _term(signum, frame):                          # a stopped container still closes both logs
        raise KeyboardInterrupt
    signal.signal(signal.SIGTERM, _term)
    r = Runner(scenario=args.scenario, out=Path(args.out),
               manifest=load_manifest_file(args.manifest) if args.manifest else None,
               params_path=args.params, seed=args.seed,
               overrides={"policy": {"mode": args.policy_mode}} if args.policy_mode else None)
    end = args.duration if args.duration is not None else r.sc.num("mission.duration_s")
    launch_until = args.launch_until
    why = "duration"
    wall0 = time.monotonic()
    next_print = -math.inf
    try:
        r.connect()
        t0 = r.t
        if r.not_possible is not None:                 # 07 D238: no mission; the run ends here, nothing launched
            print(json.dumps(r.not_possible), flush=True)
            why, end = "mission_not_possible", t0
        elif args.inject or args.panel_port is not None:
            from .inject import Injector, load_schedule
            r.injector = Injector(r, load_schedule(args.inject) if args.inject else [], t0=t0)
            if args.panel_port is not None:
                port = r.injector.serve(args.panel_port)
                r.rec.event({"t": r.t, "ev": "panel_listening", "port": port})
            r.rec.event({"t": r.t, "ev": "inject_schedule", "commands": r.injector.pending})
        if r.conveyor is not None:                     # mission time: count from t_start
            end = t0 + end
            if launch_until is not None:
                launch_until = t0 + launch_until
        if launch_until is None:
            launch_until = math.inf
        last_down = r.conveyor.last_landing_s() if r.conveyor is not None else None
        if args.schedule_only and r.not_possible is None:
            if r.conveyor is None:
                raise SystemExit("--schedule-only needs conveyor mode")
            print(json.dumps(r.schedule_summary(), indent=1), flush=True)
            why, end = "schedule_only", t0
        while r.t < end:
            allow = r.t < launch_until
            r.step(allow_launch=allow)
            if not allow and r.all_home():
                why = "all_home_after_launch_cutoff"
                break
            if last_down is not None:                  # B05 review F3 (07 D182): a successor after a drop flies too
                last_down = r.last_landing_s()
            if last_down is not None and r.t > last_down and r.all_home():
                why = "all_home_after_line_end"
                break
            if r.t >= next_print:
                next_print = r.t + r.sc.num("mission.telemetry_log_period_s") * 60
                print(json.dumps({"t": round(r.t, 1), "mt": round(r.t - t0, 1), "found": len(r.gcs.found),
                                  "phases": {n: p.phase for n, p in r.pilots.items()},
                                  "states": {n: a.state for n, a in r.agents.items()},
                                  "rtf": round((r.t - t0) / max(time.monotonic() - wall0, 1e-6), 2)}), flush=True)
    except KeyboardInterrupt:
        why = "interrupted (SIGINT or SIGTERM)"         # the mission log closes with `abort` (S71)
        raise
    except Exception as e:
        why = f"error: {type(e).__name__}: {e}"
        r.rec.event({"t": r.t, "ev": "runner_error", "error": why})
        for L in r.links.values():                      # land anything airborne where it is
            try:
                if L.tel.armed:
                    L.send_command(ML.MAV_CMD_NAV_LAND, 0, 0, 0, math.nan, 0, 0, 0)
            except Exception:
                pass
        raise
    finally:
        if r.injector is not None:
            r.injector.close()
        s = r.finish(why)
        r.close()
        print(json.dumps({k: s[k] for k in ("why", "found", "decodes", "phases", "safety_interventions",
                                            "safety_interventions_acting")}, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
