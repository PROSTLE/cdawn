"""The twin backend: truth kinematics + sensors + mesh + agents + GCS, stepped in sim time.

This is the only object that sees both truth (World) and the autonomy, and it passes the
autonomy nothing but OwnState, Beacons, observations and delivered packets (fair play, S17).
"""

from __future__ import annotations

import math
import os
import secrets
import time
from collections import deque
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from ..autonomy.agent import Agent, AgentConfig
from ..autonomy.gcs import GCSBrain
from ..autonomy.maps import CellGrid
from ..autonomy.observations import Beacon, OwnState
from ..autonomy.safety import Airspace, SafetyConfig, SafetyLayer
from ..autonomy.sensing import SensorSuite
from ..comms.link import LinkModel
from ..comms.network import Network
from ..config import LiveParams, load_params, load_scenario, parse_manifest
from ..config.loader import PROJECT_ROOT, Scenario
from ..models.energy import Battery, RotorPowerModel
from .recorder import Recorder
from .sensors import SensorSim
from .world import Site, World, build_world

GCS_ID = "GCS"


@dataclass
class Vehicle:
    name: str
    sysid: int
    pad: tuple[float, float, float]
    pos: np.ndarray
    vel: np.ndarray
    battery: Battery
    on_ground: bool = True
    alive: bool = True
    radio_ok: bool = True
    status: str = "ok"              # ok | failed | crashed | out_of_charge
    swap_until: float | None = None
    falling: bool = False
    fault_mult: float = 1.0
    last_sp_landing: bool = False
    dist_m: float = 0.0
    airborne_s: float = 0.0
    sortie_start: float | None = None   # twin time the vehicle left its pad (truth, 07 D50)
    sortie_overtime: bool = False       # sortie_overtime already raised for this sortie
    sortie_tolerated: bool = False      # T_MAX_BATTERY fell below what this sortie could still honour
    extra: dict = field(default_factory=dict)


def make_manifest(sc: Scenario, world: World, n: int, start_index: int = 0) -> dict:
    """A manifest in uavsim's schema (S9) for the twin's fleet — no site positions, ever."""
    o = sc.get("world.origin")
    rgb = {"kind": "camera.rgb", "rate_hz": sc.num("sensors.rgb.rate_hz"),
           "width_px": int(sc.get("sensors.rgb.width_px")), "height_px": int(sc.get("sensors.rgb.height_px")),
           "hfov_rad": sc.num("sensors.rgb.hfov_rad"), "ros": {"topic": None}}
    th = {"kind": "camera.thermal", "rate_hz": sc.num("sensors.thermal.rate_hz"),
          "width_px": int(sc.get("sensors.thermal.width_px")), "hfov_rad": sc.num("sensors.thermal.hfov_rad")}
    li = {"kind": "lidar", "pulses_per_s": sc.num("sensors.lidar.pulses_per_s")}
    by_kind = {"camera.rgb": rgb, "camera.thermal": th, "lidar": li}
    carried = [by_kind[k] for k in sc.get("fleet.sensors")]     # 05 W3.1: from the scenario, never assumed
    vehicles = []
    for k in range(start_index, start_index + n):
        pad = world.pads[k]
        vehicles.append({"name": f"uav_{k}", "sysid": k + 1, "spawn": {"enu": [pad[0], pad[1], pad[2], 0, 0, 0]},
                         "endpoints": {"mavlink": None, "extra_out": []},
                         "capabilities": {"sensors": [dict(s) for s in carried]}})
    return {"schema_version": "cdawn-twin-1",
            "world": {"name": sc.name, "origin": o},
            "roi": {"mission_extent_enu": list(world.extent)},
            "gcs": {"pose_enu": [*world.gcs_pose, 0, 0, 0], "pads": len(world.pads)},
            "targets": {"roi_count": int(sc.get("sites.count")),
                        "marker": {"dictionary": sc.get("sites.dictionary"), "size_m": sc.num("sites.plate_size_m"),
                                   "ids": [int(sc.opt("sites.first_marker_id", 0)) + i
                                           for i in range(int(sc.get("sites.count")))]}},
            "vehicles": vehicles}


class Simulation:
    def __init__(self, scenario: str | Scenario = "forest_1km", seed: int | None = None,
                 params_path: str | None = None, fleet: int | None = None, log_dir: Path | None | bool = None,
                 overrides: dict | None = None, params_override: dict | None = None, use_tuned: bool = True,
                 run_tag: str | None = None, vary: bool = False, mission_log: bool = False):
        sc = scenario if isinstance(scenario, Scenario) else load_scenario(scenario)
        self.policy_sha = None
        if use_tuned:                    # M10: a tuned policy is used only if it beat the default on held-out seeds
            from ..eval.tune import load_tuned
            tuned = load_tuned(sc.name)
            if tuned:
                sc = sc.with_overrides({"policy": tuned[0]})
                self.policy_sha = tuned[1]
        if overrides:
            sc = sc.with_overrides(overrides)
        self.sc = sc
        self.seed = int(seed if seed is not None else (sc.opt("seed", None) or secrets.randbelow(2 ** 31)))
        self.rng = np.random.default_rng(self.seed + 1)
        self.world = build_world(sc, self.seed)
        # brief B04 step 0 (F9, 07 D139): with `vary` a seed also draws the airframe's take-off and dead time from
        # `vehicle.vary`, on a stream of its own, so the world, the sensors and the radio draw exactly as without it
        self.vary = sc.opt("vehicle.vary", None) if vary else None
        self.vary_rng = np.random.default_rng([self.seed, 0xB04]) if self.vary else None
        self.injected: set[str] = set()          # drones lost to an injected failure (F10: all_home counts the rest)
        ep = load_params(params_path)
        if params_override:            # start-of-run evaluator values (e.g. from the console's reset form)
            from dataclasses import replace
            ep = replace(ep, r_safe_m=float(params_override.get("R_SAFE", ep.r_safe_m)),
                         r_comm_m=float(params_override.get("R_COMM", ep.r_comm_m)),
                         t_max_battery_s=float(params_override.get("T_MAX_BATTERY", ep.t_max_battery_s / 60.0)) * 60.0,
                         source=f"{ep.source} + overrides {params_override}")
        self.params_source = ep.source
        self.live = LiveParams.from_eval(ep, sc.num("comms.r_comm_ceiling_m"))
        n = int(fleet if fleet is not None else sc.get("fleet.count"))
        n = min(n, len(self.world.pads))
        self.manifest_dict = make_manifest(sc, self.world, n)
        self.manifest = parse_manifest(self.manifest_dict, "<twin>")
        self.suite = SensorSuite.from_scenario(sc, kinds=self.manifest.sensor_kinds())   # plan with what is carried
        self.power = RotorPowerModel.from_scenario(sc)
        self.link = LinkModel.from_scenario(sc)
        self.grid = CellGrid.over(self.manifest.extent_enu, sc.num("belief.cell_m"))
        self.sensors = SensorSim(self.world, sc, self.grid, self.rng)
        self.carried = {v.name: {s.kind for s in v.sensors} for v in self.manifest.vehicles}
        self.net = Network(self.link, GCS_ID, sc.num("comms.ttl_s"), int(sc.get("comms.packet_bytes.coverage")), self.rng)
        self._beacon_cfg = (int(sc.get("comms.packet_bytes.telemetry")), int(sc.get("comms.packet_bytes.beacon_lean")),
                            sc.num("comms.beacon_step_target"), int(sc.get("comms.beacon_max_repeats")))
        self.net.delivered_cb = self._delivered
        buf = sc.num("policy.separation_buffer_m")
        self.pad_spacing = sc.num("world.gcs.pads.spacing_m")
        from ..autonomy import geofence
        self.air = Airspace.derive(self.manifest, self.live.r_safe_m, buf, self.pad_spacing,
                                   shape=geofence.from_scenario(sc, self.manifest)       # 07 D263: conveyor only (the
                                   if sc.opt("policy.mode", "frontier") == "conveyor" else None)   # frontier's hold ring lies outside)
        self.sep_start = self.air.sep     # W9.2 F3 (07 D239): `air.sep` follows the live R_SAFE; the cap does not
        self.safety = SafetyLayer(SafetyConfig.from_scenario(sc), self.air)
        self.gcs = GCSBrain(self.manifest, sc, self.live, self.suite, self.power, self.air, GCS_ID)
        self.agent_cfg = AgentConfig.from_scenario(sc)
        self.vehicles: dict[str, Vehicle] = {}
        self.agents: dict[str, Agent] = {}
        for v in self.manifest.vehicles:
            self._spawn_vehicle(v)
        self.mode = sc.opt("policy.mode", "frontier")
        self.conveyor = None
        self.not_possible = None          # 07 D238: the `mission_not_possible` event when no line flies at the start
        if self.mode == "conveyor":       # brief B02 step 3 (07 D92): every drone flies the clock schedule
            from ..autonomy.conveyor import NoLine, schedule_from_scenario
            try:
                self.conveyor = schedule_from_scenario(sc, self.manifest, self.live.r_comm_m, self.live.r_safe_m,
                                                       self.live.t_max_battery_s)
            except NoLine as e:           # W9.2 F2: S32's flag in the run's own log, not a traceback
                self.not_possible = e.event(0.0)
            else:
                for ag in self.agents.values():
                    ag.attach_conveyor(self.conveyor)
        self.t = 0.0
        self.dt = sc.num("mission.sim_dt_s")
        # 07 D238: with no line there is no mission: the run ends at once, every drone on its pad (never armed)
        self.duration = 0.0 if self.not_possible else sc.num("mission.duration_s")
        self.spawned: set[int] = set()
        self.wind = np.zeros(3)
        self.gcs_up = True
        self.collision_r = sc.num("vehicle.collision_radius_m")
        # the bottom of a landing as the uavsim runner flies it (brief B02 1c); off unless the scenario sets it
        self.landing_handoff = sc.opt("vehicle.landing", None)
        # ... and the top of a take-off: ArduCopter's arm-to-air time (07 D106); off unless the scenario sets it
        self.takeoff_handoff = sc.opt("vehicle.takeoff", None)
        # the airframe's command dead time (B02 1b/1c, 07 D78): whole ticks and the fraction of the next
        self.response_delay = sc.num("vehicle.response_delay_s")
        k = int(math.floor(self.response_delay / self.dt + 1e-9))
        self.delay_ticks, self.delay_frac = k, self.response_delay / self.dt - k
        # brief B04 S7: what a neighbour hears of a drone that tracks its setpoint as loosely as ArduCopter does in
        # uavsim (B10's flight: offset from the scheduled point median 0.18 m, p95 0.81 m on station; its rate p95
        # 0.42 m/s). A critically damped random offset per drone, horizontal, added to the position and velocity in
        # its beacon only (the flight itself is unchanged); its own stream, so nothing else draws differently. Off
        # (sigma 0) unless the scenario sets it
        te = sc.opt("vehicle.beacon_track_error", None) or {}
        self.track_sigma = float(te.get("sigma_m", 0.0))
        self.track_rate = float(te.get("rate_sigma_mps", 0.0))
        self.track_rng = np.random.default_rng([self.seed, 0x57]) if self.track_sigma > 0.0 else None
        self.track_err: dict[str, np.ndarray] = {}
        self.emergency_covered: dict[int, float] = {}   # site index -> first footprint over it (02 section 4)
        self.min_sep = math.inf
        self.min_sep_pair = None
        self.sep_violations: dict[tuple, bool] = {}
        self.fence_flag: dict[str, bool] = {}
        self.t_last_state = -1e9
        self.state_period = sc.num("mission.telemetry_log_period_s")
        self.setpoints: dict[str, object] = {}
        self.disturbance_log: list[dict] = []
        if log_dir is False:
            run_dir = None
        else:
            base = Path(log_dir) if log_dir else PROJECT_ROOT / "runs"
            tag = f"_{run_tag}" if run_tag else ""      # profile and parameters (05 W6.1)
            run_dir = base / f"{sc.name}{tag}_s{self.seed}_{time.strftime('%Y%m%dT%H%M%S')}"
        self.rec = Recorder(run_dir)
        self.run_dir = run_dir
        self.rec.provenance(scenario=sc.name, scenario_sources=sc.sources, scenario_sha256=sc.sha256(),
                            manifest_sha256=self.manifest.sha256, params_path=ep.source,
                            params={"R_SAFE": ep.r_safe_m, "R_COMM": ep.r_comm_m, "T_MAX_BATTERY_s": ep.t_max_battery_s},
                            intrinsics_source=self.suite.rgb.source, seed=self.seed, fleet=n,
                            policy_theta_sha256=self.policy_sha,
                            world_fingerprint=self.world.fingerprint(),
                            decode_fit={"px50": self.suite.decode.px50, "slope": self.suite.decode.slope,
                                        "lapse": self.suite.decode.lapse, "deviance": self.suite.decode.deviance},
                            feasibility=self.gcs.feasibility(n),
                            blas_threads=os.environ.get("OPENBLAS_NUM_THREADS"),   # 07 D39
                            **({"vary": self.vary} if self.vary else {}))
        # the organisers' mission log (03 S71, 07 D241), on request: the same records the uavsim runner writes, with a
        # drawn marker for the image (the twin has no camera frames). Logging only; no draw, packet or command changes
        self.mlog = None
        if mission_log and run_dir is not None:
            from ..eval.mission_log import BeaconTally, MissionLog, provenance_note
            self.mlog = MissionLog(run_dir, backend="twin", gcs_id=GCS_ID, clock="twin")
            self._beacons = BeaconTally()
            self.mlog.mission(0.0, "start", provenance_note("twin", sc.name, n, {"R_SAFE": ep.r_safe_m,
                              "R_COMM": ep.r_comm_m, "T_MAX_BATTERY_s": ep.t_max_battery_s}, self.mode),
                              clock="twin", fleet=[v.name for v in self.manifest.vehicles], policy=self.mode)
        if self.not_possible:
            self.rec.event(self.not_possible)
        for s in self.world.sites:
            self.rec.truth({"ev": "site_layout", "index": s.index, "marker_id": s.marker_id, "type": s.type,
                            "xy": [s.x, s.y], "appear_s": s.appear_s, "under_canopy": s.under_canopy,
                            "vertical_tau": round(s.vertical_transmittance, 3)})

    # ------------------------------------------------------------------ fleet
    def _spawn_vehicle(self, v) -> None:
        sc = self.sc
        pad = tuple(v.spawn_enu[:3])
        veh = Vehicle(v.name, v.sysid, pad, np.array(pad, float), np.zeros(3),
                      Battery.full(self.power, self.live.t_max_battery_s))
        if self.vary and "response_delay_s" in self.vary:     # B04 step 0: this airframe's own dead time
            d = float(self.vary_rng.uniform(*self.vary["response_delay_s"]))
            k = int(math.floor(d / sc.num("mission.sim_dt_s") + 1e-9))
            veh.extra["delay_kf"] = (k, d / sc.num("mission.sim_dt_s") - k)
            veh.extra["delay_s"] = round(d, 3)
        self.vehicles[v.name] = veh
        # 07 D197: each drone its own airspace and safety layer (the GCS keeps `self.air`), so a live R_SAFE reaches
        # a drone's deconfliction only in a plan over the radio; the layers share only their intervention log
        air = self.air.copy()
        safety = SafetyLayer(self.safety.cfg, air, log=self.safety.interventions)
        self.agents[v.name] = Agent(v.name, v.sysid, v.spawn_enu, self.agent_cfg, air, safety,
                                    self.power, self.grid, sc.num("belief.prior_gap_fraction"),
                                    sc.num("forest.canopy_prior_max_m"),
                                    sc.num("forest.canopy_prior_outside_m"), GCS_ID)

    def add_uav(self) -> str | None:
        used = {tuple(round(c, 3) for c in v.pad) for v in self.vehicles.values()}
        free = [i for i, p in enumerate(self.world.pads) if tuple(round(c, 3) for c in p) not in used]
        if not free:
            return None
        k = free[0]
        d = make_manifest(self.sc, self.world, 1, start_index=k)["vehicles"][0]
        d["sysid"] = max(v.sysid for v in self.vehicles.values()) + 1
        self.manifest_dict["vehicles"].append(d)
        self.manifest = parse_manifest(self.manifest_dict, "<twin>")
        spec = self.manifest.vehicle(d["name"])
        self._spawn_vehicle(spec)
        self.carried[spec.name] = {s.kind for s in spec.sensors}
        self.gcs.add_vehicle(spec)
        self._disturb("add_uav", drone=spec.name)
        return spec.name

    # ------------------------------------------------------------------ operator commands
    def _disturb(self, kind: str, **kw) -> None:
        rec = {"t": round(self.t, 2), "ev": "disturbance", "kind": kind, **kw}
        self.disturbance_log.append(rec)
        self.rec.event(rec)

    def fail_uav(self, name: str) -> None:
        """The control panel's "switch off" (S25, QA Q32). In conveyor mode (B04 step 2 (b), 07 D145) as `uavsim`
        will fly it (brief B05): the drone goes radio silent, the GCS (which issued the command) plans its landing on
        open ground, clear of every drone, and hands it over the panel's channel; until then, or if none is clear,
        it keeps its schedule silently, and it never launches again. It stays a flying drone for the separation
        check until it is down, and leaves the connectivity count at once (it has no radio). Elsewhere, and for
        `crash`, the old failure: the airframe falls where it is."""
        v = self.vehicles[name]
        if not v.alive:
            return
        ag = self.agents[name]
        if self.conveyor is None or getattr(ag, "conv", None) is None:
            return self.crash_uav(name)
        where = self._slot_of(name)
        v.radio_ok, v.status = False, "switched_off"
        self.injected.add(name)
        self.net.drop_node_queue(name)
        ag.switch_off(self.t)
        self.gcs.switch_off(name, self.t)
        self._disturb("uav_failure", drone=name, mode="switch_off", **where)

    def crash_uav(self, name: str) -> None:
        v = self.vehicles[name]
        if not v.alive:
            return
        where = self._slot_of(name)
        v.alive, v.radio_ok, v.status, v.falling = False, False, "failed", not v.on_ground
        self.agents[name].state = "FAILED"
        self.injected.add(name)
        self.net.drop_node_queue(name)
        self._disturb("uav_failure", drone=name, **where)

    def _slot_of(self, name: str) -> dict:
        """Where a conveyor drone is on the line at this moment (brief B04 step 0 (a)): the phase of its schedule,
        and on station its slot coordinate and whether that slot is a link (gate and arm relays) or a search
        slot, as the agent labels its task. Empty outside conveyor mode."""
        ag = self.agents[name]
        sl = getattr(ag, "conv_slot", None)
        if self.conveyor is None or sl is None:
            return {}
        phase, q, kind = sl
        out = {"phase": phase}
        if q is not None:
            out.update(slot=round(float(q), 2), slot_kind="link" if kind == "relay" else "search")
        return out

    def set_radio(self, name: str, on: bool) -> None:
        v = self.vehicles[name]
        if v.alive:
            v.radio_ok = on
            if not on:
                self.net.drop_node_queue(name)
            self._disturb("radio_on" if on else "radio_out", drone=name)

    def battery_fault(self, name: str, multiplier: float = 3.0) -> None:
        v = self.vehicles[name]
        v.battery.drain_multiplier = multiplier
        self._disturb("battery_fault", drone=name, multiplier=multiplier)

    def restore(self, name: str) -> None:
        v = self.vehicles[name]
        if v.status == "failed":          # a replacement airframe on the same pad, fully charged
            v.pos = np.array(v.pad, float)
            v.vel[:] = 0
            v.on_ground, v.alive, v.radio_ok, v.status, v.falling = True, True, True, "ok", False
            v.battery = Battery.full(self.power, self.live.t_max_battery_s)
            self.injected.discard(name)
            ag = self.agents[name]
            ag.state = "PAD_READY"
            ag.task = None
            ag.plan = None
        else:
            v.radio_ok = True
            v.battery.drain_multiplier = 1.0
        self._disturb("return_to_service", drone=name)

    def gcs_outage(self, on: bool) -> None:
        self.gcs_up = not on
        self._disturb("gcs_outage" if on else "gcs_restored")

    def set_param(self, name: str, value: float) -> float:
        if name == "t_max_battery_min":
            got = self.live.set("t_max_battery_s", value * 60.0)
            for n, v in self.vehicles.items():
                airborne = v.alive and not v.on_ground
                # what this drone needs to get home from here, by its own estimate (the same code its
                # return trigger uses). A drone whose new budget is below its trigger keeps the trigger
                # level, so it turns home at once instead of running flat; its sortie is the tolerated
                # case only if even the expected return (no safety factor) does not fit (05 W3.2, D50)
                need = self.agents[n].energy_home_j(v.pos) if airborne else 0.0
                floor = self.agent_cfg.k_safety * need
                left = v.battery.rescale_capacity(self.power, got, floor)
                if airborne and left < floor:
                    v.sortie_tolerated = bool(v.sortie_tolerated or left < need)
                    self.rec.truth({"ev": "sortie_limit_drop", "t": self.t, "drone": n,
                                    "sortie_s": round(self.t - (v.sortie_start or self.t), 1),
                                    "left_s": round(left / self.power.hover, 1),
                                    "need_s": round(float(need) / self.power.hover, 1),
                                    "t_max_s": got, "tolerated": bool(v.sortie_tolerated)})
            self._disturb("param", name="T_MAX_BATTERY", value=got / 60.0)
            return got / 60.0
        if name == "loss":                       # the panel's packet loss on every link (11 §3), share 0..1
            self.net.loss = got = min(max(float(value), 0.0), 1.0)
            self._disturb("param", name="loss", value=got)
            return got
        key = {"ber": "ber", "r_comm": "r_comm_m", "r_safe": "r_safe_m"}[name]
        got = self.live.set(key, value)
        self._disturb("param", name=name, value=got)
        return got

    def emergency(self, x: float, y: float, spawn_site: bool = True) -> None:
        """Operator reports a new emergency (template §7): GCS gets a priority region; the twin
        optionally places a real survivor there so the response can be scored."""
        self.gcs.emergency(x, y, self.t)
        if spawn_site:
            idx = len(self.world.sites)
            i, j = self.world.grid.ij(x, y)
            site = Site(index=idx, marker_id=-1 - idx, type="survivor", x=x, y=y, z=float(self.world.ground[i, j]),
                        appear_s=self.t, under_canopy=bool(self.world.optical_depth[i, j] > 0),
                        vertical_transmittance=float(math.exp(-self.world.optical_depth[i, j])), emergency=True)
            self.world.sites.append(site)
            self.rec.truth({"ev": "site_layout", "index": idx, "marker_id": site.marker_id, "type": site.type,
                            "xy": [x, y], "appear_s": self.t, "under_canopy": site.under_canopy, "emergency": True})
        self._disturb("emergency", x=round(x, 1), y=round(y, 1))

    def set_wind(self, vx: float, vy: float) -> None:
        self.wind = np.array([vx, vy, 0.0])
        self._disturb("wind", vx=vx, vy=vy)

    # ------------------------------------------------------------------ helpers
    def _delivered(self, pkt, t_rx: float) -> None:
        if pkt.dst == GCS_ID:
            if self.gcs_up:
                n0 = len(self.gcs.found)
                self.gcs.on_packet(pkt, t_rx)
                if self.mlog is not None:
                    self._log_delivery(pkt, t_rx, self.gcs.found[n0:])
        elif pkt.dst in self.agents and pkt.kind == "plan":
            self.agents[pkt.dst].on_plan(pkt.payload, t_rx)
            if self.mlog is not None:
                self._log_delivery(pkt, t_rx, ())

    def _log_delivery(self, pkt, t_rx: float, claimed) -> None:
        self.mlog.packet(pkt, self.t, t_rx)
        for f in claimed:
            pl = pkt.payload or {}
            img = (self.mlog.save_synthetic(pl["image_id"], f["marker_id"], self.manifest.marker_dictionary)
                   if pl.get("image_id") and f.get("marker_id") is not None else None)
            xy = f.get("xy") or (0.0, 0.0)
            self.mlog.report(self.t, pkt, f, img, z=self.world.ground_z(float(xy[0]), float(xy[1])))

    def _los(self, a, b) -> bool:
        return not self.world.terrain_blocks(a, b)

    def active_sites(self) -> list[Site]:
        return [s for s in self.world.sites if s.index in self.spawned]

    def _track_step(self, dt: float) -> None:
        """Advance every drone's beacon offset (brief B04 S7): e'' = -2 w e' - w^2 e + q noise, per horizontal axis,
        w = rate_sigma / sigma, q = sqrt(4 w^3) sigma, so the offset's standard deviation is sigma and its rate's
        is rate_sigma. Euler-Maruyama at the tick; state [ex, ey, vx, vy]."""
        w = self.track_rate / self.track_sigma
        q = math.sqrt(4.0 * w ** 3) * self.track_sigma
        for n in sorted(self.vehicles):
            x = self.track_err.get(n)
            if x is None:
                x = self.track_err[n] = np.zeros(4)
            noise = self.track_rng.standard_normal(2)
            x[2:] += (-2.0 * w * x[2:] - w * w * x[:2]) * dt + q * math.sqrt(dt) * noise
            x[:2] += x[2:] * dt

    # ------------------------------------------------------------------ the tick
    def step(self) -> None:
        dt = self.dt
        self.t = round(self.t + dt, 6)
        t = self.t
        if self.not_possible:             # 07 D238: no mission; a caller that steps on anyway moves only the clock
            return
        for s in self.world.sites:
            if s.index not in self.spawned and s.appear_s <= t:
                self.spawned.add(s.index)
                self.rec.truth({"ev": "site_spawned", "t": t, "index": s.index, "marker_id": s.marker_id,
                                "type": s.type, "xy": [s.x, s.y], "emergency": s.emergency})
        # mesh topology from current positions
        gx, gy, gz = self.world.gcs_pose
        positions = {GCS_ID: (gx, gy, gz + self.sc.num("comms.gcs_antenna_m"))}
        up = {GCS_ID: self.gcs_up}
        for n, v in self.vehicles.items():
            positions[n] = tuple(v.pos)
            up[n] = v.alive and v.radio_ok
        lp = self.live.snapshot()
        self.net.rebuild(positions, up, lp["r_comm_m"], lp["ber"], self._los, lambda a, b: 0.0)   # no interference zones (07 D216)
        if self.track_rng is not None:
            self._track_step(dt)
        # agents
        plans: dict[str, tuple[int, int]] = {}
        for n, ag in self.agents.items():
            v = self.vehicles[n]
            if not v.alive:
                continue
            gz_here = self.world.ground_z(v.pos[0], v.pos[1])
            own = OwnState(n, t, tuple(v.pos), tuple(v.vel), float(v.pos[2] - gz_here), v.battery.fraction,
                           v.battery.energy_j, v.on_ground, v.radio_ok)
            beacons = []
            if v.radio_ok:
                for m in self.net.neighbours(n):
                    if m == GCS_ID:
                        continue
                    e = self.net.edges.get((n, m))
                    # B04 step 3 (07 D149): the sender's beacon follows its own measured links (lean and repeated
                    # when they are poor); heard if any copy gets through, one draw as before
                    nb, k = plans.get(m) or plans.setdefault(m, self.net.beacon_plan(m, *self._beacon_cfg))
                    if e and self.rng.random() >= self.net.lossy(self.link.per(e.ber, nb)) ** k:
                        u = self.vehicles[m]
                        if self.mlog is not None:
                            self._beacons.add(m, n)
                        bp, bv = tuple(u.pos), tuple(u.vel)
                        if m in self.track_err and not u.on_ground:
                            x = self.track_err[m]
                            bp = (bp[0] + x[0], bp[1] + x[1], bp[2])
                            bv = (bv[0] + x[2], bv[1] + x[3], bv[2])
                        beacons.append(Beacon(m, u.sysid, bp, bv, t, self.agents[m].state,
                                              u.on_ground, u.battery.energy_j / max(self.power.hover, 1e-6)))
            sp = ag.step(t, dt, own, beacons, v.radio_ok and self.net.connected(n))
            self.setpoints[n] = sp
            if v.radio_ok:
                for p in ag.take_outbox():
                    self.net.send(p)
            else:
                ag.take_outbox()            # radio dead: nothing leaves the airframe
            for e in ag.take_events():
                self.rec.event(e)
        # physics
        self._integrate(dt)
        # sensors
        sites = self.active_sites()
        for n, v in self.vehicles.items():
            if not v.alive or v.on_ground:
                continue
            for obs in self.sensors.observe(t, dt, n, v.pos, v.vel, sites, self.carried[n]):
                self.agents[n].on_obs(obs, t)
        # 02 section 4 (brief B04 step 5): the judge logs when a drone's camera footprint is first over each emergency
        for s_ in sites:
            if s_.emergency and s_.index not in self.emergency_covered:
                for n, v in self.vehicles.items():
                    if v.alive and not v.on_ground and self.sensors.rgb_over(v.pos, v.vel, s_.x, s_.y):
                        self.emergency_covered[s_.index] = t
                        self.rec.truth({"ev": "emergency_covered", "t": t, "index": s_.index, "drone": n})
                        break
        # GCS plans
        if self.gcs_up:
            for n, r in self.gcs.take_switch_routes():   # B04 step 2 (b): the panel's channel, not the radio
                self.agents[n].switch_route(r, t)
                if self.mlog is not None:
                    self.mlog.comms(t, GCS_ID, n, "switch_route", f"switched off: land at open-ground spot "
                                    f"({r.spot[0]:.1f}, {r.spot[1]:.1f}) from {r.t0:.1f} s", channel="panel")
            for p in self.gcs.step(t):
                self.net.send(p)
            for e in self.gcs.take_events():
                self.rec.event(e)
        self.net.step(t, dt)
        self._truth_checks()
        if t - self.t_last_state >= self.state_period:
            self.t_last_state = t
            self._log_state()

    def _integrate(self, dt: float) -> None:
        a_max = self.sc.num("vehicle.a_max_mps2")
        # horizontal velocity follows the setpoint through a first-order lag, each axis's change
        # limited to a_max * dt: the response of ArduCopter's GUIDED velocity control measured in the
        # organisers' simulator (W1.2; brief B02 1b, 07 D74, tools/twin_calibration.py). Vertical: the
        # acceleration limit only (not measured)
        tau = self.sc.num("vehicle.response_tau_s")
        gain = np.array([1.0 - math.exp(-dt / tau), 1.0 - math.exp(-dt / tau), 1.0]) if tau > 0 else np.ones(3)
        for n, v in self.vehicles.items():
            if v.falling:
                v.vel = np.array([v.vel[0] * 0.9, v.vel[1] * 0.9, max(v.vel[2] - 9.8 * dt, -15.0)])
                v.pos = v.pos + v.vel * dt
                g = self.world.ground_z(v.pos[0], v.pos[1])
                if v.pos[2] <= g:
                    v.pos[2], v.vel[:], v.falling, v.on_ground = g, 0.0, False, True
                continue
            if not v.alive:
                continue
            if v.on_ground and v.swap_until is not None and self.t >= v.swap_until:
                v.battery = Battery.full(self.power, self.live.t_max_battery_s)
                v.swap_until = None
            sp = self.setpoints.get(n)
            if sp is None:
                v.extra.pop("sp_hist", None)
                if not v.on_ground:          # no command while airborne: hold (autopilot GUIDED hold)
                    v.vel = v.vel * 0.8
                    v.pos = v.pos + v.vel * dt
                continue
            arrived = self._delayed(v, sp.vel)  # what reaches the autopilot this tick (dead time, 07 D78)
            hand = self._takeoff(v, tau)        # until arm_to_air_s after the launch the autopilot lifts it
            if hand is None:
                hand = self._handoff(v, sp, tau)   # below the hand-off height the autopilot lands it (as uavsim)
            lim = np.array([a_max, a_max, 2 * a_max]) * dt
            if hand is not None:
                arrived = ((1.0, hand),)
            v.vel = v.vel + sum(w * np.clip((target - v.vel) * gain, -lim, lim) for w, target in arrived)
            old = v.pos.copy()
            v.pos = v.pos + v.vel * dt
            if v.on_ground and v.pos[2] > v.pad[2] + 0.2:
                v.on_ground = False
                v.sortie_start, v.sortie_overtime, v.sortie_tolerated = self.t, False, False
            if not v.on_ground:
                v.dist_m += float(np.linalg.norm(v.pos - old))
                v.airborne_s += dt
                air = v.vel - self.wind
                v.battery.drain(self.power.power(float(np.hypot(air[0], air[1])), float(v.vel[2])), dt)
                if sp.landing and math.dist(v.pos[:2], v.pad[:2]) < self.world.pad_radius_m and v.pos[2] <= v.pad[2] + 0.05:
                    v.pos = np.array(v.pad, float)
                    v.vel[:] = 0
                    v.extra.pop("handoff_t", None)
                    v.extra.pop("sp_hist", None)         # disarmed: commands still in flight are void
                    v.on_ground = True
                    v.swap_until = self.t + self.sc.num("vehicle.battery_swap_s")
                    self._end_sortie(n, v, "landed")
                elif (sp.landing and self.agents[n].state == "LANDING_OUT"
                      and v.pos[2] <= self.world.ground_z(v.pos[0], v.pos[1]) + 0.05):
                    # 07 D142: a drone given up after a T_MAX_BATTERY drop lands on open ground, off its pad: no swap
                    v.pos[2] = self.world.ground_z(v.pos[0], v.pos[1])
                    v.vel[:] = 0
                    v.extra.pop("sp_hist", None)
                    v.on_ground = True
                    self._end_sortie(n, v, "landed_out")
                if v.battery.energy_j <= 0 and not v.on_ground:
                    v.alive, v.status, v.falling = False, "out_of_charge", True
                    self.agents[n].state = "FAILED"
                    self.rec.truth({"ev": "out_of_charge", "t": self.t, "drone": n, "xy": v.pos[:2].round(1)})
                    self._end_sortie(n, v, "out_of_charge")

    def _delayed(self, v: Vehicle, vel) -> tuple:
        """The velocity setpoints the autopilot works on during this tick: sent `vehicle.response_delay_s`
        earlier (ArduCopter in the organisers' simulator answers a GUIDED command 0.5-0.75 s late,
        W1.2; fitted by tools/twin_calibration.py, 07 D78). With delay = (k + f) dt the tick is spent
        a fraction f on the setpoint sent k + 1 ticks ago and 1 - f on the one sent k ticks ago, so
        `_integrate` applies the two updates with those weights: a time-weighted mix of the dynamics
        within the tick, not of the targets (a mixed target would be undone by the acceleration
        limit and round the dead time down to whole ticks). Until the first command arrives the
        airframe holds the velocity it had. Returns ((weight, setpoint), ...)."""
        k, f = v.extra.get("delay_kf", (self.delay_ticks, self.delay_frac))
        hist = v.extra.get("sp_hist")
        if hist is None:
            hist = v.extra["sp_hist"] = deque([v.vel.copy()], maxlen=k + 2)
        hist.append(np.asarray(vel, float).copy())
        n = len(hist)
        return ((1.0 - f, hist[max(n - 1 - k, 0)]), (f, hist[max(n - 2 - k, 0)]))

    def _takeoff(self, v: Vehicle, tau: float) -> np.ndarray | None:
        """The top of a take-off as the uavsim runner flies it (`vehicle.takeoff`, 07 D106): from the
        tick a vehicle on its pad is first commanded by an agent in TAKEOFF (the runner's launch: arm,
        then NAV_TAKEOFF to `handoff_m`), the autopilot holds it over the pad and lifts it to
        `handoff_m` in `arm_to_air_s`, ignoring the agent's setpoints; only then do they act, each
        `vehicle.response_delay_s` late as always (the commands sent meanwhile are void, as the
        runner sends none). One measured value, not a model of arming. Returns the velocity target,
        or None when the agent is flying."""
        tp = self.takeoff_handoff
        if tp is None:
            return None
        t0 = v.extra.get("takeoff_t")
        if t0 is None:
            if not v.on_ground or self.agents[v.name].state != "TAKEOFF":
                return None
            t0 = v.extra["takeoff_t"] = self.t
            if self.vary:                              # B04 step 0: this launch's own arm-to-air time
                first = not getattr(self, "_launched", False)
                self._launched = True
                lo, hi = self.vary["first_arm_to_air_s" if first else "arm_to_air_s"]
                v.extra["arm_s"] = float(self.vary_rng.uniform(lo, hi))
                self.rec.event({"t": round(self.t, 2), "ev": "vary_takeoff", "drone": v.name,
                                "arm_to_air_s": round(v.extra["arm_s"], 3), "first": first})
        arm = v.extra.get("arm_s", tp["arm_to_air_s"])
        tau_s = self.t - t0
        if tau_s >= arm or not v.alive:
            v.extra.pop("takeoff_t", None)
            v.extra.pop("arm_s", None)
            v.extra.pop("sp_hist", None)               # velocity control starts now: nothing older reaches it
            return None
        out = np.zeros(3)
        out[:2] = (np.asarray(v.pad[:2], float) - v.pos[:2]) / max(tau, self.dt)
        rate = tp["handoff_m"] / arm
        z_want = v.pad[2] + rate * min(tau_s + self.dt, arm)
        out[2] = (z_want - v.pos[2]) / self.dt
        return out

    def _handoff(self, v: Vehicle, sp, tau: float) -> np.ndarray | None:
        """The bottom of a landing as the uavsim runner flies it (`vehicle.landing`, mirroring the
        runner's `uavsim.land_*` values; brief B02 1c): once a landing vehicle is within
        `capture_r_m` of its pad and `handoff_m` above it, the autopilot centres it over the pad for
        `centre_s` (position hold), then ArduCopter's LAND takes it down from `handoff_m` in
        `autoland_s`. The agent's setpoints are ignored meanwhile. Returns the velocity target, or
        None when the agent is flying. Only an agent in LANDING is handed off, as the runner does
        (`sp.landing` is also set during TAKEOFF, where it lifts the floor: keyed on it, the hand-off
        put every drone straight back on its pad 5 s after take-off)."""
        lp = self.landing_handoff
        if lp is None or v.on_ground or not sp.landing or self.agents[v.name].state != "LANDING":
            v.extra.pop("handoff_t", None)
            return None
        err = np.asarray(v.pad[:2], float) - v.pos[:2]
        t0 = v.extra.get("handoff_t")
        if t0 is None:
            if v.pos[2] - v.pad[2] > lp["handoff_m"] or float(np.hypot(err[0], err[1])) > lp["capture_r_m"]:
                return None
            t0 = v.extra["handoff_t"] = self.t
        out = np.zeros(3)
        out[:2] = err / max(tau, self.dt)              # position hold over the pad centre
        if self.t - t0 >= lp["centre_s"]:
            out[2] = -lp["handoff_m"] / lp["autoland_s"]
        return out

    def _end_sortie(self, n: str, v: Vehicle, how: str) -> None:
        """Truth record of one sortie, pad to pad (or to a crash or the end of the mission)."""
        if v.sortie_start is None:
            return
        self._check_sortie(n, v)
        self.rec.truth({"ev": "sortie", "t": self.t, "drone": n, "start": v.sortie_start,
                        "duration_s": round(self.t - v.sortie_start, 2), "end": how,
                        "t_max_s": self.live.t_max_battery_s, "tolerated": v.sortie_tolerated})
        v.sortie_start = None

    def _check_sortie(self, n: str, v: Vehicle) -> None:
        """S20, S22: no sortie longer than the T_MAX_BATTERY in force (C10, 05 W3.2)."""
        if v.sortie_start is None or v.sortie_overtime:
            return
        elapsed = self.t - v.sortie_start
        if elapsed > self.live.t_max_battery_s + 1e-6:
            v.sortie_overtime = True
            self.rec.truth({"ev": "sortie_overtime", "t": self.t, "drone": n, "start": v.sortie_start,
                            "t_max_s": self.live.t_max_battery_s, "tolerated": v.sortie_tolerated})

    def _airborne(self, v: Vehicle) -> bool:
        """Off the ground and not lifting off from / settling onto its own pad (07 D35). The old test,
        "more than 1 m above pad height", hid a drone flying low in a valley below the apron."""
        if v.on_ground or not (v.alive or v.falling):
            return False
        on_pad_column = math.dist(v.pos[:2], v.pad[:2]) < self.world.pad_radius_m
        return not (on_pad_column and v.pos[2] <= v.pad[2] + 1.0)

    def _truth_checks(self) -> None:
        t = self.t
        for n, v in self.vehicles.items():
            if v.sortie_start is not None:
                if v.on_ground or not v.alive and not v.falling:
                    self._end_sortie(n, v, "landed" if v.status == "ok" else v.status)
                else:
                    self._check_sortie(n, v)
        names = [n for n, v in self.vehicles.items() if self._airborne(v)]
        r_safe = self.live.r_safe_m
        if len(names) >= 2:
            P = np.array([self.vehicles[n].pos for n in names])
            D = np.linalg.norm(P[:, None, :] - P[None, :, :], axis=2)
            iu = np.triu_indices(len(names), 1)
            d = D[iu]
            k = int(np.argmin(d))
            if d[k] < self.min_sep:
                self.min_sep = float(d[k])
                self.min_sep_pair = (names[iu[0][k]], names[iu[1][k]], round(t, 1))
            for a, b, dist in zip(iu[0], iu[1], d):
                pair = (names[a], names[b])
                if dist < r_safe and not self.sep_violations.get(pair):
                    self.sep_violations[pair] = True
                    self.rec.truth({"ev": "separation_violation", "t": t, "pair": pair, "d": round(float(dist), 2),
                                    "r_safe": r_safe})
                elif dist >= r_safe * 1.1:
                    self.sep_violations[pair] = False
                if dist < 2 * self.collision_r:
                    for nm in pair:
                        u = self.vehicles[nm]
                        if u.alive:
                            u.alive, u.status, u.falling = False, "crashed", True
                            self.agents[nm].state = "FAILED"
                    self.rec.truth({"ev": "collision", "t": t, "kind": "uav-uav", "pair": pair})
        for n in names:
            v = self.vehicles[n]
            if not v.alive:
                continue
            i, j = self.world.grid.ij(v.pos[0], v.pos[1])
            if self.world.optical_depth[i, j] > 0 and v.pos[2] <= self.world.canopy_top[i, j] and \
                    v.pos[2] >= self.world.crown_bottom[i, j] - 0.5:
                v.alive, v.status, v.falling = False, "crashed", True
                self.agents[n].state = "FAILED"
                self.rec.truth({"ev": "collision", "t": t, "kind": "uav-tree", "drone": n,
                                "xy": v.pos[:2].round(1), "z": round(float(v.pos[2]), 1)})
            g = self.world.ground_z(v.pos[0], v.pos[1])
            if v.alive and v.pos[2] < g:          # every landing is on the own pad or open ground (07 D142)
                v.alive, v.status, v.falling = False, "crashed", True
                self.agents[n].state = "FAILED"
                self.rec.truth({"ev": "collision", "t": t, "kind": "uav-ground", "drone": n,
                                "xy": v.pos[:2].round(1), "z": round(float(v.pos[2]), 1), "ground_z": round(g, 1)})
            out =not self.air.in_fence(v.pos[0], v.pos[1])
            if out and not self.fence_flag.get(n):
                self.rec.truth({"ev": "geofence_exit", "t": t, "drone": n, "xy": v.pos[:2].round(1)})
            self.fence_flag[n] = out

    def _log_state(self) -> None:
        t = self.t
        drones = {}
        for n, v in self.vehicles.items():
            ag = self.agents[n]
            drones[n] = {"pos": v.pos.round(2).tolist(), "state": ag.state, "status": v.status,
                         "batt": round(v.battery.fraction, 4), "task": ag.task.key if ag.task else None,
                         "task_kind": ag.task.kind if ag.task else None, "radio": v.radio_ok,
                         "connected": self.net.connected(n), "hops": self.net.hops.get(n)}
        self.rec.event({"t": t, "ev": "state", "drones": drones}, keep=True)
        if self.mlog is not None:
            self._beacons.flush(self.mlog, t, self.state_period)
        airborne = [n for n, v in self.vehicles.items() if v.alive and not v.on_ground and v.status != "switched_off"]
        self.rec.event({"t": t, "ev": "topology", "airborne": airborne,
                        "connected": [n for n in airborne if self.net.connected(n)],
                        "edges": len(self.net.edges) // 2, "r_comm": self.live.r_comm_m, "ber": self.live.ber,
                        "store_forward_pkts": self.net.queued_count(("report", "image", "coverage", "candidate"))},
                       keep=True)

    # ------------------------------------------------------------------ running
    def run(self, until: float | None = None, progress: bool = False) -> None:
        end = self.duration if until is None else until
        t0 = time.time()
        while self.t < end - 1e-9:
            self.step()
            if progress and int(self.t / self.dt) % int(60 / self.dt) == 0:
                print(f"  t={self.t:7.1f}s found={len(self.gcs.found)} airborne={self.gcs.status.get('airborne')} "
                      f"wall={time.time() - t0:5.1f}s", flush=True)

    def finish(self) -> dict:
        for n, v in self.vehicles.items():
            self._end_sortie(n, v, "airborne_at_end")
        self.rec.event({"t": self.t, "ev": "mission_end", "network": self.net.summary(),
                        "min_sep_m": None if math.isinf(self.min_sep) else round(self.min_sep, 2),
                        "min_sep_pair": self.min_sep_pair,
                        "safety_interventions": len(self.safety.interventions),
                        # of those, the ones that changed the command (a conflict flagged with no change is not an action)
                        "safety_interventions_acting": sum(1 for r in self.safety.interventions
                                                           if max(abs(x) for x in r["dv"]) > 0.01),
                        # every drone not lost to an injected failure (F10): one run flat or crashed counts as not home
                        "home": {n: bool(v.alive and v.on_ground and math.dist(v.pos[:2], v.pad[:2]) < self.world.pad_radius_m)
                                 for n, v in self.vehicles.items() if n not in self.injected},
                        "vehicles": {n: {"status": v.status, "dist_m": round(v.dist_m, 1),
                                         "airborne_s": round(v.airborne_s, 1)} for n, v in self.vehicles.items()}})
        self.rec.close()
        if self.mlog is not None:
            self.mlog.end(self.t, "twin_duration" if self.t >= self.duration - 1e-9 else "twin stopped before "
                          "mission.duration_s", sites_claimed=len(self.gcs.found))
            self.mlog.close()
        return {"run_dir": str(self.run_dir) if self.run_dir else None}
