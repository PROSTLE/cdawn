"""GCS brain: fuses what the radio delivers, plans, and hands out plans (models M3, M4, M6, M9).

It only knows what has arrived over the mesh: telemetry, coverage summaries, LiDAR canopy cells,
candidates, detection reports and image chunks. A drone it cannot hear from is planned around.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from ..models.energy import RotorPowerModel
from . import formation as fm
from .energy import handoff_s, return_energy_j
from .maps import CanopyMap, CellGrid, IntensityMap
from .market import (DroneView, Sector, assign, lawnmower, make_sectors, path_length, select,
                     untethered_fill, value_sectors)
from .observations import Packet
from .relay import Slot, feasibility, tether_band_m
from .safety import Airspace, horizon_speed
from .sensing import SensorSuite
from .tasks import Plan, Task


LAND_OUT_STATES = ("LANDING_OUT", "LANDED_OUT")   # agent states of a drone sent to land on open ground
NO_TURN_STATES = LAND_OUT_STATES + ("EXCURSION",)  # 07 D240: a drone in these flies no turn of the line

CAPACITY_REL_TOL = 1e-6   # relative change of battery_j / battery_frac read as a new capacity, not a drain (numerical)


def _capacity_changed(a: dict, b: dict) -> bool:
    """The capacity a drone's two telemetry reports imply (energy / fraction) differs: its battery was rescaled."""
    fa, fb = a.get("battery_frac", 0.0), b.get("battery_frac", 0.0)
    if fa <= 1e-6 or fb <= 1e-6:
        return False
    ca, cb = a["battery_j"] / fa, b["battery_j"] / fb
    return abs(ca - cb) > CAPACITY_REL_TOL * max(abs(ca), abs(cb))


@dataclass
class FleetEntry:
    name: str
    sysid: int
    spawn: tuple[float, float, float]
    tel: dict | None = None
    t_tel: float = -1e9
    lost: bool = False
    battery_fault: bool = False
    cusum: float = 0.0
    prev: dict | None = None
    current: Task | None = None
    version: int = 0
    t_sent: float = -1e9
    sent_sig: tuple | None = None
    win_used: float = 0.0
    win_exp: float = 0.0
    win_t: float = 0.0
    out_of_contact: bool = False
    usable_at_tel: float = 0.0


@dataclass
class ReportRec:
    key: str
    drone: str
    marker_id: int | None
    type_class: str | None
    xy: tuple[float, float]
    t_detect: float
    t_report_rx: float | None = None
    chunks: set = field(default_factory=set)
    n_chunks: int = 1
    t_complete: float | None = None


class GCSBrain:
    def __init__(self, manifest, sc, live, suite: SensorSuite, power: RotorPowerModel, airspace: Airspace,
                 gcs_id: str):
        self.m, self.sc, self.live, self.suite, self.power, self.air = manifest, sc, live, suite, power, airspace
        self.id = gcs_id
        self.grid = CellGrid.over(manifest.extent_enu, sc.num("belief.cell_m"))
        self.belief = IntensityMap(self.grid, manifest.roi_count, sc.section("sites.timing"))
        self.canopy = CanopyMap(self.grid, sc.num("belief.prior_gap_fraction"), sc.num("forest.canopy_prior_max_m"),
                                sc.num("forest.canopy_prior_outside_m"))
        self.hold_agl = sc.num("policy.hold_agl_m")
        self.types = list(sc.get("sites.types"))
        self.type_remaining = {t: float(self.types.count(t)) * manifest.roi_count / len(self.types)
                               for t in set(self.types)}
        self.fleet: dict[str, FleetEntry] = {v.name: FleetEntry(v.name, v.sysid, v.spawn_enu[:3])
                                             for v in manifest.vehicles}
        p = "policy."
        self.base_agl = sc.num(p + "search_agl_m")
        self.clearance = sc.num(p + "canopy_clearance_m")
        self.search_speed = sc.num(p + "search_speed_mps")
        self.overlap = sc.num(p + "lane_overlap")
        self.lane_loss = sc.num(p + "lane_cue_loss_max")
        self.hyst = sc.num(p + "hysteresis")
        self.energy_w = sc.num(p + "energy_weight")
        self.k_safety = sc.num(p + "k_safety")
        self.landing_reserve = sc.num(p + "landing_reserve_s")
        self.relay_frac = sc.num(p + "relay_spacing_fraction")
        self.tether_margin = sc.num(p + "tether_margin_s")
        self.confirm_time = sc.num(p + "confirm_time_s")
        self.hot_swap = sc.num(p + "hot_swap_margin_s")
        self.handover_r = sc.num(p + "handover_radius_m")
        self.buffer = sc.num(p + "separation_buffer_m")
        self.plan_refresh = sc.num(p + "plan_refresh_s")
        self.idle_return = sc.num(p + "idle_return_s")
        self.top_k = int(sc.get(p + "select_top_k"))
        self.confirm_stale = sc.num(p + "confirm_stale_s")
        self.late_credit = sc.num("scoring.late_credit")
        self.fallback_land = sc.num("health.fallback_land_s")
        self.apron_wait_s = 0.0
        self.apron_wait: dict[str, float] = {}      # per drone: expected wait for its turn to land (s)
        self.confirm_orbit_r = sc.num(p + "confirm_orbit_radius_m")
        self.plan_period = sc.num("mission.plan_period_s")
        self.hb_timeout = sc.num("health.heartbeat_timeout_s")
        # B04 step 3 (07 D149): the GCS measures its own telemetry delivery (gaps between telemetry it received from one
        # drone, in telemetry periods) and calls a silence lost only when a live drone would almost surely have been heard
        self.tel_period = 1.0 / sc.num("comms.telemetry_hz")
        self.meas_window = sc.num("health.beacon_measure_s")
        self.meas_min = int(sc.get("health.beacon_measure_min"))
        self.miss_p = sc.num("health.hear_miss_p")
        self._tel_gaps: list[tuple[float, int]] = []
        # 07 D246: stretches of mission time the GCS itself was down (not stepped: a GCS outage, S51, or a stalled
        # runner tick, as 07 D231), when it could hear nothing; silence inside them is no evidence against a drone
        self._t_step_prev: float | None = None
        self._deaf: list[tuple[float, float]] = []
        self.cusum_h = sc.num("health.battery_cusum_threshold")
        self.cusum_k = sc.num("health.battery_cusum_drift")
        self.cusum_window = sc.num("health.battery_window_s")
        self.found_r = sc.num("belief.found_clear_radius_m")
        self.v_max = sc.num("vehicle.v_max_mps")
        self.a_max = sc.num("vehicle.a_max_mps2")
        self.response_tau = sc.num("vehicle.response_tau_s")       # 07 D74
        self.response_delay = sc.num("vehicle.response_delay_s")   # 07 D78
        self.handoff = handoff_s(sc)                                # 07 D80: the autopilot's centring and LAND
        self.climb = sc.num("vehicle.climb_max_mps")
        self.descent = sc.num("vehicle.descent_max_mps")
        self.land_speed = sc.num("vehicle.land_speed_mps")
        self.t_report = sc.num("comms.report_deadline_s")
        lane = suite.rgb.lane_spacing_m(self.base_agl, self.overlap)
        self.sector_side = lane * sc.num(p + "sector_lanes")
        self.sectors: list[Sector] = make_sectors(manifest.extent_enu, self.sector_side, self.grid)
        self.X, self.Y = self.grid.centres()
        self.slot_keys: dict[str, tuple[float, float]] = {}
        self.slots: list[Slot] = []
        self.reports: dict[str, ReportRec] = {}
        self.found: list[dict] = []
        self.candidates: list[dict] = []
        self.apron: dict | None = None
        self.t_last_plan = -1e9
        self.events: list[dict] = []
        self.outbox: list[Packet] = []
        self.status: dict = {}
        self.handover: dict[str, str] = {}     # old drone -> slot key it must hold until relieved
        self.emergencies: list[dict] = []
        self.untethered: list[str] = []
        # conveyor mode (07 D99, D118; brief B02 step 5): the clock schedule the drones fly, built the same way
        # from the same inputs, and the launch turns it hands over. `attach_conveyor` replaces it (a backend
        # whose clock starts elsewhere must give the GCS the drones' own schedule)
        self.turns = None
        self._conv_geo: tuple[float, float] | None = None   # R_COMM, R_SAFE the conveyor's newest line is built for
        self._conv_tm: float | None = None      # W9.2 F5 (07 D240): the T_MAX_BATTERY the GCS last acted on (s)
        self.antenna = sc.num("comms.gcs_antenna_m")
        self._conv_lost: dict[str, float] = {}           # judged lost (silent where a route was expected), when
        self.t_eff = sc.num(p + "change_effect_s")
        self.turn_lead = sc.num(p + "sweep_turn_lead_s")
        # B04 review F1 (07 D164): a turn is sent only while every airborne drone was heard this recently, so the next
        # roster reaches it at least two planning cycles before the turn takes effect; else the mark waits
        self.turn_heard_s = self.turn_lead - 2.0 * self.plan_period
        self.turn_marks: list[dict] = []                 # emergency marks whose turn waits for every drone to be heard
        self._last_wait: tuple | None = None
        # B04 step 2 (a), 07 D144: a spare bridges a lost drone's hole, one separation above its slot (bridge.py)
        self.bridge_on = bool(sc.opt(p + "bridge", False))
        self.bridge_wait = sc.num(p + "bridge_wait_s") if self.bridge_on else 0.0
        self.bridge_lead = sc.num(p + "bridge_order_lead_s") if self.bridge_on else 0.0
        self.bridge_reach = sc.num(p + "bridge_reach_fraction") if self.bridge_on else 0.0
        self.bridge_slack = sc.num(p + "bridge_takeoff_slack_s") if self.bridge_on else 0.0
        self.bridges: dict[int, object] = {}             # lost entry -> its bridge (bridge.Route), as ordered
        self._heard_from: dict[str, float] = {}          # drone -> start of the stretch it has been heard without a break
        # B04 step 2 (b), 07 D145: drones switched off from the panel (S25; the command passes through this GCS):
        # name -> (entry, pad, when); their landing routes to open ground (land_out.plan_switch_off), and the routes
        # not yet handed to the drone over the panel's channel (it is radio silent)
        self._switch_pending: dict[str, tuple] = {}
        self.switch_routes: dict[str, object] = {}
        self._switch_out: list[tuple[str, object]] = []
        self._bridge_busy: dict[int, float] = {}         # spare sysid -> when it is ready again after its bridge
        self._bridge_tried: dict[int, float] = {}        # lost entry -> when a bridge was last looked for
        # 07 D198: drones judged lost whose silence the line's known gaps explain (cut off, perhaps alive), and the
        # drones switched off from the panel (known down, never cut off)
        self._cut: set[str] = set()
        self._switched: set[str] = set()
        # 07 D198: spare sysid -> the bridge it was ordered before an order over a newer hole inboard replaced it; kept
        # in every separation check until the spare's telemetry shows it holds the new one
        self._replaced: dict[int, tuple] = {}    # sysid -> (old bridge, when replaced)
        # B12 (07 D212): drones sent over the area the line never reaches (residual.py); None when the policy is off
        from .residual import Planner
        self.residual = Planner.from_scenario(sc) if sc.opt("policy.mode", "frontier") == "conveyor" else None
        if sc.opt("policy.mode", "frontier") == "conveyor":
            from .conveyor import schedule_from_scenario
            try:
                self.attach_conveyor(schedule_from_scenario(sc, manifest, live.r_comm_m, live.r_safe_m,
                                                            live.t_max_battery_s))
            except ValueError:
                self.turns = None

    def attach_conveyor(self, sched) -> None:
        """Hand over launch turns on this schedule (the one every drone flies)."""
        from .conveyor import TurnKeeper
        self.turns = TurnKeeper(sched, self.t_eff) if sched.t_eff is not None else None
        if self.turns is not None:                      # for the metrics: slots, period, the line's end (07 D121)
            self.events = [e for e in self.events if e.get("ev") != "conveyor_schedule"]
            self.events.append({"t": 0.0, "ev": "conveyor_schedule", "n_slots": sched.ch.n_slots,
                                "period_s": round(sched.ch.period_s, 3), "tag": sched.tag,
                                "line_end_s": None if sched.line_end_t is None else round(sched.line_end_t, 3),
                                "first_step_s": round(sched.clock.t0, 3),
                                # 07 D199: the hop, only where the line flies a fallback spacing (logs elsewhere unchanged)
                                **({"relay_spacing_fraction": sched.inp.spacing_fraction}
                                   if abs(sched.inp.spacing_fraction - self.relay_frac) > 1e-9 else {})})

    # ------------------------------------------------------------------ inbound
    def on_packet(self, pkt: Packet, t_rx: float) -> None:
        k, pl = pkt.kind, pkt.payload
        if k == "telemetry":
            self._telemetry(pl, t_rx)
        elif k == "coverage":
            self._coverage(pl)
        elif k == "canopy":
            self.canopy.ingest(pl["cells"], pl["top"], pl["ground"], pl["gap"])
        elif k == "candidate":
            self._candidate(pl, t_rx)
        elif k == "report":
            self._report(pl, t_rx)
        elif k == "image":
            rec = self.reports.get(pl["key"])
            if rec is None:
                rec = ReportRec(pl["key"], pkt.src, None, None, (math.nan, math.nan), math.nan)
                self.reports[pl["key"]] = rec
            rec.chunks.add(pl["chunk"])
            rec.n_chunks = pl["n"]
            self._maybe_complete(rec, t_rx)

    def _telemetry(self, tel: dict, t_rx: float) -> None:
        f = self.fleet.get(tel["name"])
        if f is None:
            return
        if f.tel is None or t_rx - f.t_tel > self.hb_timeout:
            self._heard_from[f.name] = t_rx               # heard again after a silence: a new unbroken stretch
        if f.tel is not None and tel["t"] > f.tel["t"] and t_rx - f.t_tel <= self.meas_window \
                and not self._deaf_s(f.t_tel, t_rx):    # 07 D246: periods the GCS was down are no delivery loss
            self._tel_gaps.append((t_rx, max(1, round((tel["t"] - f.tel["t"]) / self.tel_period))))
            if t_rx - self._tel_gaps[0][0] > self.meas_window:
                self._tel_gaps = [g for g in self._tel_gaps if t_rx - g[0] <= self.meas_window]
        if f.lost:
            f.lost = False
            self.events.append({"t": t_rx, "ev": "drone_recovered", "drone": f.name})
        steady = ("ENROUTE", "WORKING", "CONFIRM", "MULE", "RETURNING", "HOLDING")
        if f.tel is not None and _capacity_changed(f.tel, tel):
            # B05 review F2: a live T_MAX_BATTERY change rescales every battery's capacity at once (S22); the energy
            # step it reports is not a drain. That interval leaves the window (it raised 12 false battery faults at
            # the drop in the combined flight, in uavsim and in the twin)
            f.win_used = f.win_exp = f.win_t = 0.0
        elif (f.tel is not None and not tel["on_ground"] and tel["t"] > f.tel["t"]
                and tel["state"] in steady and f.tel["state"] in steady):
            # windowed CUSUM on (measured drain / model drain - 1): a battery fault drains faster
            dt = tel["t"] - f.tel["t"]
            v0, v1 = f.tel["vel"], tel["vel"]
            p_exp = 0.5 * (self.power.power(math.hypot(v0[0], v0[1]), v0[2]) +
                           self.power.power(math.hypot(v1[0], v1[1]), v1[2]))
            f.win_used += f.tel["battery_j"] - tel["battery_j"]
            f.win_exp += p_exp * dt
            f.win_t += dt
            if f.win_t >= self.cusum_window and f.win_exp > 0:
                r = f.win_used / f.win_exp - 1.0
                f.cusum = max(0.0, f.cusum + r - self.cusum_k)
                f.win_used = f.win_exp = f.win_t = 0.0
                if f.cusum > self.cusum_h and not f.battery_fault:
                    f.battery_fault = True
                    self.events.append({"t": t_rx, "ev": "battery_fault_detected", "drone": f.name,
                                        "cusum": round(f.cusum, 3)})
        if tel["on_ground"] and tel["battery_frac"] >= 0.999:
            f.battery_fault = False
            f.cusum = 0.0
        f.prev, f.tel, f.t_tel = f.tel, tel, t_rx
        f.usable_at_tel = self._usable_s(f)
        f.out_of_contact = False

    def _coverage(self, pl: dict) -> None:
        weights = {t: max(w, 0.0) for t, w in self.type_remaining.items()}
        gap = self.canopy.gap_estimate()
        prev = None
        th = self.suite.thermal
        tan_l = math.tan(self.suite.lidar_half_angle)
        for (t, x, y, agl, spd, hdg) in pl["samples"]:
            if agl <= 0.5:
                continue
            # each sensor thins the belief only where its own footprint reached (07 D29): the RGB
            # frame is several times wider than the thermal frame and the LiDAR swath
            w, l = self.suite.rgb.footprint_m(agl)
            sl, m_rgb = self.grid.footprint_mask(x, y, hdg, w / 2, l / 2, self.X, self.Y)
            dx, dy = self.X[sl] - x, self.Y[sl] - y
            c, s = math.cos(hdg), math.sin(hdg)
            along, across = dx * c + dy * s, -dx * s + dy * c
            masks = {"rgb": m_rgb}
            if self.suite.has_lidar:
                masks["lidar"] = np.hypot(dx, dy) <= max(agl * tan_l, 1.0)
            if th is not None:
                tw, tl = th.footprint_m(agl)
                masks["thermal"] = (np.abs(along) <= tl / 2) & (np.abs(across) <= tw / 2)
            new = {}
            for k, m in masks.items():                    # only cells newly entering a footprint are updated
                if prev is not None and k in prev[1]:
                    full = np.zeros_like(self.X, dtype=bool)
                    full[prev[0]] |= prev[1][k]
                    new[k] = m & ~full[sl]
                else:
                    new[k] = m
            any_new = np.logical_or.reduce(list(new.values()))
            if any_new.any():
                p = self.suite.p_pass(agl, max(spd, 0.5), gap[sl], weights, cover=new)
                self.belief.negative(sl, any_new, p)
            prev = (sl, masks)

    def _candidate(self, pl: dict, t: float) -> None:
        if pl.get("status") == "rejected":
            sl, mask = self.grid.footprint_mask(pl["xy"][0], pl["xy"][1], 0.0, 8.0, 8.0, self.X, self.Y)
            self.belief.negative(sl, mask, 0.8)
            self.candidates = [c for c in self.candidates if math.dist(c["xy"], pl["xy"]) > 8.0]
            return
        for c in self.candidates:
            if math.dist(c["xy"], pl["xy"]) < 10.0:
                c["strength"] = max(c["strength"], pl["strength"])
                c["t_last"] = t
                return
        self.candidates.append({"id": f"C{len(self.candidates)}_{int(t)}", "xy": tuple(pl["xy"]),
                                "kind": pl["kind"], "strength": pl["strength"], "t0": t, "t_last": t,
                                "by": pl["drone"]})

    def _report(self, pl: dict, t_rx: float) -> None:
        rec = self.reports.get(pl["key"])
        if rec is None:
            rec = ReportRec(pl["key"], pl["drone"], pl["marker_id"], pl["type_class"], tuple(pl["xy"]),
                            pl["t_detect"], n_chunks=pl["n_chunks"])
            self.reports[pl["key"]] = rec
        else:
            rec.marker_id, rec.type_class, rec.xy, rec.t_detect = pl["marker_id"], pl["type_class"], tuple(pl["xy"]), pl["t_detect"]
        rec.t_report_rx = t_rx
        dup = any((rec.marker_id is not None and f["marker_id"] == rec.marker_id) or
                  math.dist(f["xy"], rec.xy) < self.found_r for f in self.found)
        if not dup:
            self.found.append({"key": rec.key, "marker_id": rec.marker_id, "type_class": rec.type_class,
                               "xy": rec.xy, "t_detect": rec.t_detect, "t_rx": t_rx, "drone": rec.drone})
            self.belief.confirm_found(rec.xy[0], rec.xy[1], self.found_r)
            typ = self.types[rec.marker_id % len(self.types)] if rec.marker_id is not None else None
            if typ in self.type_remaining:
                self.type_remaining[typ] = max(0.0, self.type_remaining[typ] - 1)
            self.candidates = [c for c in self.candidates if math.dist(c["xy"], rec.xy) > self.found_r]
            self.events.append({"t": t_rx, "ev": "gcs_report", "key": rec.key, "marker_id": rec.marker_id,
                                "type_class": rec.type_class, "xy": [round(rec.xy[0], 2), round(rec.xy[1], 2)],
                                "t_detect": rec.t_detect, "latency_s": round(t_rx - rec.t_detect, 3),
                                "drone": rec.drone})
        self._maybe_complete(rec, t_rx)

    def _imaged(self) -> tuple[list[int], list[tuple[float, float]]]:
        """Marker ids and positions of the reports whose image is complete here (B06 item 4): what a plan
        acknowledges. A report's text arriving is not enough: its image may still be lost on the radio."""
        done = [r for r in self.reports.values() if r.t_complete is not None]
        return sorted({r.marker_id for r in done if r.marker_id is not None}), [r.xy for r in done]

    def _maybe_complete(self, rec: ReportRec, t_rx: float) -> None:
        if rec.t_complete is None and rec.t_report_rx is not None and len(rec.chunks) >= rec.n_chunks:
            rec.t_complete = t_rx
            lat = t_rx - rec.t_detect
            self.events.append({"t": t_rx, "ev": "gcs_image_complete", "key": rec.key,
                                "latency_s": round(lat, 3), "within_deadline": bool(lat <= self.t_report)})

    # ------------------------------------------------------------------ operator
    def add_vehicle(self, v) -> None:
        if v.name not in self.fleet:
            self.fleet[v.name] = FleetEntry(v.name, v.sysid, v.spawn_enu[:3])

    def emergency(self, x: float, y: float, t: float) -> None:
        self.belief.boost(x, y, self.found_r * 2, 1.0)
        self.emergencies.append({"x": x, "y": y, "t": t})
        self.events.append({"t": t, "ev": "emergency_task", "xy": [round(x, 1), round(y, 1)]})
        if self.turns is not None:
            self._turn_toward(x, y, t, t)
        # emergency dispatch (template S7): the outer search's next drone flies the region first if it is there before the
        # line's footprint (`residual.Planner.mark`); the region's radius is the belief boost's
        if self.residual is not None and self.turns is not None:
            self.residual.mark(x, y, self.found_r * 2, t, lambda tt, x=x, y=y: self._first_over(self.turns.s, x, y, tt))

    def _unheard_airborne(self, t: float) -> list[str]:
        """B04 review F1 (07 D164): airborne drones not judged lost whose newest telemetry the GCS holds was *sent*
        more than `turn_heard_s` ago. Each of them may not hold the next roster before a turn sent now takes effect.
        The send time, not the arrival: a drone cut off behind a lost, unbridged link slot still has its telemetry
        arrive, late, carried in by a drone flying home, while nothing the GCS sends can reach it."""
        return sorted(f.name for f in self.fleet.values()
                      if f.tel is not None and not f.tel["on_ground"] and not f.lost
                      and f.name not in self._conv_lost and t - f.tel["t"] > self.turn_heard_s)

    def _on_piece(self, f, t: float) -> bool:
        """07 D247: the drone flies an outer-search piece (07 D223) now, by the GCS's own orders: launched and not yet
        down (`residual.Excursion.t0` <= t < `t_land`), or sent down on an open-ground spot by one (07 D242). Its route
        is a fixed path that never reads the sweep (`Excursion.pos` takes only the vehicle's limits from the schedule),
        so a turn changes nothing it flies; it flies a turn of the line only after it is down on its pad and charged
        again (`Excursion.ready_s`), where it is fit for a turn only while it holds a fresh roster (`_conveyor_turns`),
        like every drone on its pad."""
        if self.residual is None:
            return False
        if self._down_out(f.sysid):
            return True
        return any(r.sysid == f.sysid and r.t0 <= t < r.t_land for r in self.residual.routes.values())

    def _off_line_by(self, f, t_c: float) -> bool:
        """07 D247: the drone flies the line's current schedule (its telemetry's entry and tag) and is off the line,
        up on the return layer, before `t_c`: its exit step's time plus the climb (`Schedule.where`: from then on its
        route home is fixed by the sweep at its exit step, `_exit_xy`, `_home_departs`). A turn at `t_c` changes
        nothing it flies before it is on its pad again (`tests/test_sweep_turn_pieces.py` checks the two schedules'
        points agree). Twin, flight A's layout with Q1's outage, BER and new region: `uav_12` flying home from entry 13
        out of radio range held the turn at 1308.2 s."""
        s = self.turns.s
        e = f.tel.get("conv_entry")
        if not e or f.tel.get("conv_tag", s.tag) != s.tag:
            return False
        return s.clock.step_time(s.exit_step(int(e))) + s.tm.climb_s <= t_c - 1e-9

    def _turn_holders_unheard(self, t: float, t_c: float) -> list[str]:
        """07 D247: the drones that hold a sweep turn (07 D164): every airborne drone not judged lost that is not
        flying an outer-search piece (`_on_piece`) and not already off the line before the turn (`_off_line_by`):
        line drones, entrants, drones still climbing out, bridges, land-outs, drones of another schedule.
        Returns those not heard recently enough (`_unheard_airborne`) or cut off from the mast before `t_c`
        (`_cut_off_before`, the pieces taken out of the chain: their relaying is not counted on). On 1 km the pieces
        fly far outside the line's band and out of radio range for most of their flight, and D164's whole-fleet test
        held the turn for them: twin, flight A's layout at R_COMM 50, a new region at (-300, -300) at 1300 s never
        turned (waiting for uav_18, uav_20, then uav_12; `eval_results/flights_1km_20261127/` finding 2)."""
        pieces = {f.name for f in self.fleet.values() if f.tel is not None and self._on_piece(f, t)}
        home = {f.name for f in self.fleet.values() if f.tel is not None and self._off_line_by(f, t_c)}
        unheard = (set(self._unheard_airborne(t)) | set(self._cut_off_before(t, t_c, skip=pieces))) - pieces - home
        return sorted(unheard)

    def _cut_off_before(self, t: float, t_c: float, skip=frozenset()) -> list[str]:
        """B04 review F1 (07 D164): airborne drones not judged lost that the schedule leaves without a route to the
        mast at every second from now to one second before `t_c`, once the drones judged lost are taken out of the
        chain. A roster sent now is held by the relays and delivered once a route exists, so one second with a route
        is enough; none means it arrives after the turn. That is the hole a lost link slot leaves (every drone
        outboard of it) and an entrant waiting out of the mast's range (F14). Each drone is placed where its own
        schedule puts it (`where`, its entry and pad); a drone with no entry (a bridge, a landing on open ground)
        where it last reported. Pure prediction from the schedule and what the GCS was told."""
        s = self.turns.s
        r_comm = self.live.snapshot()["r_comm_m"]
        gx, gy, gz = self.m.gcs_pose_enu[:3]
        mast = (gx, gy, gz + self.antenna)
        air = [f for f in self.fleet.values()
               if f.tel is not None and not f.tel["on_ground"] and not f.lost and f.name not in self._conv_lost
               and f.name not in skip]
        cut = {f.name for f in air}
        tau = t
        while cut and tau <= t_c - 1.0 + 1e-9:
            pos = {}
            for f in air:
                e = f.tel.get("conv_entry")
                if e and f.tel.get("conv_tag", s.tag) == s.tag:
                    pos[f.name] = s.where(tau, int(e), tuple(f.spawn[:2])).pos
                else:
                    pos[f.name] = tuple(f.tel["pos"])
            seen, frontier = set(), [mast]
            while frontier:
                a = frontier.pop()
                for n, p_ in pos.items():
                    if n not in seen and math.dist(a, p_) <= r_comm:
                        seen.add(n)
                        frontier.append(p_)
            cut -= seen
            tau += 1.0
        return sorted(cut)

    def _turn_marks(self, t: float) -> None:
        """Each planning cycle: try again every emergency mark whose turn is waiting (07 D164)."""
        marks, self.turn_marks = self.turn_marks, []
        for m in marks:
            self._turn_toward(m["x"], m["y"], m["t_mark"], t)

    def _turn_toward(self, x: float, y: float, t_mark: float, t: float) -> None:
        """B04 step 5 (07 D154): turn the line toward an emergency region if that brings a search footprint over it
        sooner. The turn starts `sweep_turn_lead_s` after the mark (every roster repeats it, so every drone holds it
        by then) and is the sweep's own reversal: slow to rest at its acceleration, back from rest. Both futures are
        the schedule's own pure functions; the region is under a footprint when a slot point is within half the
        footprint of it, along and across track. Logs the choice either way.
        07 D247: every airborne drone but those flying an outer-search piece (`_turn_holders_unheard`).
        B04 review F1 (07 D164): a turn that would help is sent only while every airborne drone is heard
        (`_unheard_airborne`); otherwise the mark waits and is tried again each planning cycle with a fresh `t_c`,
        until the turn is sent or no longer brings the region under a footprint sooner (then it is dropped). A drone
        that holds a turn flies it, so a turn must never go out that some drone can only hear after `t_c`."""
        s = self.turns.s
        t_c = t + self.turn_lead
        turned = s.with_turn(t_c)
        a = self._first_over(s, x, y, t)
        b = None if turned is s else self._first_over(turned, x, y, t)
        helps = b is not None and (a is None or b < a - 1.0)
        unheard = self._turn_holders_unheard(t, t_c) if helps else []
        # 07 D247: every outer-search piece ordered or flying stays clear of the turned line (its route was checked
        # against the line without the turn); else the mark waits, as for an unheard drone
        if helps and not unheard and not self._routes_clear_with(turned, t):
            unheard = ["outer_search_route"]
        go = helps and not unheard
        if go:
            self.turns.s = turned
        elif unheard:
            self.turn_marks.append({"x": x, "y": y, "t_mark": t_mark})
        ev = {"t": t, "ev": "sweep_turn", "xy": [round(x, 1), round(y, 1)], "turn": go,
              "t_c": round(t_c, 3) if go else None,
              "over_s": None if a is None else round(a - t, 1),
              "over_turned_s": None if b is None else round(b - t, 1)}
        if t > t_mark or unheard:
            ev.update(t_mark=round(t_mark, 3), waited_s=round(t - t_mark, 3))
        if unheard:
            ev.update(waiting_for=unheard)
        if not (unheard and t > t_mark and self._last_wait == tuple(unheard)):   # one line per change while waiting
            self.events.append(ev)
        self._last_wait = tuple(unheard) if unheard else None

    def _first_over(self, s, x: float, y: float, t: float) -> float | None:
        """When a slot point of schedule `s` first has (x, y) within its footprint, after t (over two passes), or None
        (outside the line's reach)."""
        ch, inp = s.ch, s.inp
        ha, hc = inp.footprint_along_m / 2.0, inp.footprint_across_m / 2.0
        a = ch.u_near
        u_r = (x if ch.axis == 0 else y) - a
        w_r = y if ch.axis == 0 else x
        horizon = 2.0 * fm.sweep_pass_s(ch, inp)
        tt = t
        if ch.pivot:                                 # brief B14: a pivot line's footprints turn with the ray
            from . import pivot as pv
            while tt <= t + horizon:
                if pv.under_footprint(ch, inp, s.w_at(tt), x, y):
                    return tt
                tt += 0.5
            return None
        while tt <= t + horizon:
            w = s.w_at(tt)
            if abs(w - w_r) <= ha:
                for px, py in fm.slots_at(ch, w):
                    pu, pw = ((px if ch.axis == 0 else py) - a), (py if ch.axis == 0 else px)
                    if abs(pu - u_r) <= hc and abs(pw - w_r) <= ha:
                        return tt
            tt += 0.5
        return None

    # ------------------------------------------------------------------ planning
    def _usable_s(self, f: FleetEntry, apron_wait: float | None = None) -> float:
        """Search time left before the drone must turn for home, given the wait it should budget for
        its turn to land (default: its own slot in the landing schedule)."""
        tel = f.tel
        if tel is None:
            return 0.0
        wait = self.apron_wait.get(f.name, 0.0) if apron_wait is None else apron_wait
        pos = tel["pos"]
        v_ret = self.power.best_range_speed(self._v_cruise())
        hx, hy, _ = self.air.hold_point(f.sysid)
        z_hold = f.spawn[2] + max(self.hold_agl, self.canopy.prior_outside_m + self.clearance)
        z_in = max(pos[2], z_hold + self.air.sep)
        e_home = return_energy_j(self.power, pos, f.spawn, (hx, hy), z_in, z_hold, v_ret,
                                 self.descent, self.land_speed, self.landing_reserve + self.handoff + wait)
        spare = tel["battery_j"] - self.k_safety * e_home
        return max(0.0, spare / self.power.power(self.search_speed, 0.0))

    def _deaf_s(self, t0: float, t1: float) -> float:
        """07 D246: seconds of (t0, t1) the GCS was down (`_deaf`)."""
        return sum(max(0.0, min(b, t1) - max(a, t0)) for a, b in self._deaf)

    def silence_s(self, f: FleetEntry, t: float) -> float:
        """07 D246: how long the GCS has listened for `f` without hearing it: the time since its last telemetry less
        the time the GCS was down. A GCS outage of 600-690 s otherwise judged four drones on their pads lost at
        690.2 s, silent 90.2 s, the outage's own length (twin, R_COMM 50, flight A's layout,
        `eval_results/flights_1km_20261127/` finding 1); the runner's own stalls are the same fault (07 D231)."""
        return t - f.t_tel - (self._deaf_s(f.t_tel, t) if self._deaf else 0.0)

    def step(self, t: float) -> list[Packet]:
        if self._t_step_prev is not None and t - self._t_step_prev > self.tel_period:
            # 07 D246: not stepped for longer than a telemetry period: down (an outage) or stalled, deaf meanwhile
            self._deaf.append((self._t_step_prev, t))
            self.events.append({"t": t, "ev": "gcs_resumed", "down_s": round(t - self._t_step_prev, 1)})
        self._t_step_prev = t
        self.belief.births(t)
        self._conveyor_tmax(t)
        if t - self.t_last_plan < self.plan_period:
            return self._flush()
        self.t_last_plan = t
        if self.turns is not None:                      # conveyor mode: no frontier planning (B02 step 7, 07 D121)
            return self._conveyor_plan(t)
        lp = self.live.snapshot()
        r_comm, r_safe = lp["r_comm_m"], lp["r_safe_m"]
        self.air.sep = r_safe + self.buffer

        # health: silence is only alarming when a route *should* exist (predicted from last known
        # positions); a drone that flew out of range is "out of contact" until its battery must be gone
        predicted = self._predicted_connected(r_comm)
        v_ret = self.power.best_range_speed(self._v_cruise())
        for f in self.fleet.values():
            if f.tel is None or f.lost or f.tel["on_ground"]:
                continue
            silence = self.silence_s(f, t)              # 07 D246: less the time the GCS was down
            if silence <= self.hb_timeout:
                continue
            exhausted_by = (f.usable_at_tel + math.dist(f.tel["pos"][:2], f.spawn[:2]) / v_ret + self.landing_reserve
                            + self.handoff)
            why = None
            if f.name in predicted:
                why = "silent_while_route_expected"
            elif t - f.t_tel > exhausted_by:             # the battery drains whether the GCS listens or not
                why = "silent_past_endurance"
            if why:
                f.lost = True
                self.events.append({"t": t, "ev": "drone_lost_detected", "drone": f.name, "why": why,
                                    "silence_s": round(silence, 1),
                                    "last_task": f.current.key if f.current else None})
            elif not f.out_of_contact:
                f.out_of_contact = True
                self.events.append({"t": t, "ev": "out_of_contact", "drone": f.name,
                                    "task": f.current.key if f.current else None})

        views: list[DroneView] = []
        for f in self.fleet.values():
            tel = f.tel
            if tel is None or f.lost:
                continue
            st = tel["state"]
            if st in ("RETURNING", "HOLDING", "LANDING", "CHARGING", "FAILED", "MULE"):
                continue
            if f.battery_fault:
                continue
            on_pad = tel["on_ground"] and st != "TAKEOFF"
            if on_pad and st != "PAD_READY":
                continue
            views.append(DroneView(f.name, tuple(tel["pos"]), on_pad, on_pad and st == "PAD_READY",
                                   self._usable_s(f), f.current.key if f.current else None,
                                   f.current.kind if f.current else None))

        band = tether_band_m(self._v_cruise(), self.t_report, self.confirm_time, self.tether_margin)
        spacing = self.relay_frac * r_comm
        weights = {k: max(v, 0.0) for k, v in self.type_remaining.items()}
        value_sectors(self.sectors, self.belief, self.canopy, self.suite, self.base_agl, self.clearance,
                      self.search_speed, weights)
        for e in self.emergencies:                # operator emergencies dominate the auction
            for s in self.sectors:
                if s.x0 <= e["x"] <= s.x1 and s.y0 <= e["y"] <= s.y1:
                    s.value += 10.0
        gcs_xy = self.m.gcs_pose_enu[:2]
        min_value = 1e-4
        committed = {f.current.key for f in self.fleet.values()
                     if f.current and f.current.kind == "sweep" and f.tel and not f.tel.get("task_done")
                     and not f.lost and f.current.tethered}
        scale = max(self.m.width_m, self.m.height_m)
        chosen, slots, extra = select(self.sectors, gcs_xy, len(views), spacing, r_comm, band, min_value,
                                      self.top_k, self.late_credit, scale, committed)
        slots = self._stable_slot_keys(slots, spacing)
        self.slots = slots
        extra += untethered_fill(self.sectors, chosen + extra, len(views) - len(chosen) - len(extra) - len(slots),
                                 gcs_xy, scale, min_value)
        self.untethered = [s.key for s in extra]

        tasks: list[Task] = []
        need: dict[str, float] = {}
        for s in slots:
            tasks.append(Task("relay", s.key, (s.x, s.y), band="relay"))
            need[s.key] = math.dist(gcs_xy, (s.x, s.y)) / self._v_cruise() + self.hot_swap
        gap_now = self.canopy.gap_estimate()
        flying = {f.current.key: f.current for f in self.fleet.values()
                  if f.current is not None and f.current.kind == "sweep" and not f.lost}
        for s in chosen + extra:
            if s.key in flying:                   # a sweep under way keeps its lanes: never re-cut them mid-flight
                wps = flying[s.key].waypoints
            else:
                lane = self.suite.lane_spacing_m(s.agl_m, self.search_speed, gap_now[s.sl], weights,
                                                 self.overlap, self.lane_loss)
                wps = lawnmower(s, lane)
            tasks.append(Task("sweep", s.key, s.centre, waypoints=wps, agl_m=s.agl_m, value=s.value,
                              tethered=s in chosen))
            need[s.key] = 0.5 * path_length(wps) / self.search_speed
        # Confirm orbits must not overlap: two cues closer than one separation plus two orbit radii are
        # never tasked together, and a cue a drone is already orbiting is left to it (07 D31). Confirms
        # already assigned keep their place; the rest go strongest first.
        gap_c = self.air.sep + 2.0 * self.confirm_orbit_r
        assigned = {f.current.key for f in self.fleet.values()
                    if f.current is not None and f.current.kind == "confirm" and not f.lost}
        # One holder per confirm task (07 D86, B02 step 8, D122): a drone whose last telemetry says CONFIRM is taken
        # to hold the cue it is near until it says otherwise, heard or not, lost or not (a silent drone may be
        # orbiting still). No second drone is sent within one orbit spacing of it.
        holders = {f.name: tuple(f.tel["pos"][:2]) for f in self.fleet.values()
                   if f.tel is not None and f.tel["state"] == "CONFIRM"}
        orbiting = [xy for n, xy in holders.items()
                    if not (self.fleet[n].current is not None and self.fleet[n].current.kind == "confirm")]
        picked: list[tuple[float, float]] = []
        for c in sorted(self.candidates, key=lambda c: (f"confirm:{c['id']}" not in assigned, -c["strength"])):
            # GCS-ordered confirm only when the reporter cannot resolve it: it is lost, or the cue has
            # stayed unresolved (no rejection delivered) for a long time
            reporter = self.fleet.get(c["by"])
            orphaned = reporter is None or reporter.lost
            stale = t - c["t_last"] > self.confirm_stale
            if (orphaned or stale) and not any(math.dist(c["xy"], f["xy"]) < self.found_r for f in self.found):
                if any(math.dist(c["xy"], p) < gap_c for p in picked + orbiting):
                    continue
                picked.append(tuple(c["xy"]))
                key = f"confirm:{c['id']}"
                tasks.append(Task("confirm", key, c["xy"], value=c["strength"], tethered=False))
                need[key] = self.sc.num("policy.confirm_max_dwell_s")
        takeoff_s = (self.base_agl + 2 * self.air.sep) / self.climb
        # A confirm task stays with the drone that holds it until that drone's telemetry says it is done with it,
        # or that it has left for home (07 D122): the market used to move a confirm from one drone to another
        # between plans, and the first went on orbiting (its confirm is not tied to its task)
        kept: dict[str, Task] = {}
        for f in self.fleet.values():
            cur = f.current
            if cur is None or cur.kind != "confirm" or f.tel is None:
                continue
            done = f.tel.get("task") == cur.key and f.tel.get("task_done")
            gone = f.tel["state"] in ("RETURNING", "HOLDING", "LANDING", "CHARGING", "PAD_READY", "FAILED") \
                or f.tel["on_ground"] or f.battery_fault
            if not done and not gone:
                kept[f.name] = cur
        if kept:
            keys = {tk.key for tk in kept.values()}
            views = [v for v in views if v.name not in kept]
            tasks = [tk for tk in tasks if tk.key not in keys]
        assignment = assign(views, tasks, self._v_cruise(), takeoff_s, self.hyst, self.energy_w, need)
        assignment.update(kept)
        # ... and a confirm task goes only to a drone with no other holder near its point: the market may move a
        # confirm from one drone to another between plans, and the first may not have heard (07 D122)
        for name in [n for n, tk in assignment.items() if tk.kind == "confirm" and n not in kept]:
            tk = assignment[name]
            if any(n != name and math.dist(xy, tk.target) < gap_c for n, xy in holders.items()):
                del assignment[name]
                self.events.append({"t": t, "ev": "confirm_held_elsewhere", "drone": name, "task": tk.key})

        # hot-swap handover: an incumbent relay keeps station until its replacement is close
        new_handover = {}
        for f in self.fleet.values():
            cur = f.current
            if cur is None or cur.kind != "relay" or f.lost or f.tel is None or f.tel["on_ground"]:
                continue
            if assignment.get(f.name) is not None and assignment[f.name].key == cur.key:
                continue
            repl = next((n for n, tk in assignment.items() if tk.key == cur.key), None)
            if repl is None:
                continue
            rp = self.fleet[repl].tel["pos"] if self.fleet[repl].tel else None
            if rp is not None and math.dist(rp[:2], cur.target) > self.handover_r and f.tel["state"] in ("WORKING", "ENROUTE"):
                new_handover[f.name] = cur.key
                assignment[f.name] = cur
        for old, key in new_handover.items():
            if old not in self.handover:
                self.events.append({"t": t, "ev": "relay_handover_start", "drone": old, "slot": key})
        for old in self.handover:
            if old not in new_handover:
                self.events.append({"t": t, "ev": "relay_handover_done", "drone": old, "slot": self.handover[old]})
        self.handover = new_handover

        # apron mutex: landings first, then take-offs; one vehicle in the apron at a time (S47)
        self._apron(t, assignment)

        # Queue-aware return (07 D32). The apron lands one vehicle per slot, and a fleet launched together
        # runs low together. Order the airborne vehicles by the time each can still work, give each
        # the first landing slot at or after that time, and tell it the wait it must budget for. The
        # ones later in a bunch carry a larger reserve, so they turn for home earlier: returns are
        # staggered by the schedule instead of piling up over the pads.
        z_hold = max(self.hold_agl, self.canopy.prior_outside_m + self.clearance)
        land_slot = ((self.air.hold_ring_r + self.air.apron_r) / self.land_speed + z_hold / self.descent + self.fallback_land
                     + self.handoff)
        order = sorted(((self._usable_s(f, apron_wait=0.0), f.sysid, f.name) for f in self.fleet.values()
                        if f.tel is not None and not f.lost and not f.tel["on_ground"]))
        waits: dict[str, float] = {}
        t_slot = -math.inf
        for usable, _sysid, name in order:
            t_slot = max(usable, t_slot + land_slot)
            waits[name] = t_slot - usable
        self.apron_wait = waits
        self.apron_wait_s = max(waits.values(), default=0.0)

        roster = self._conveyor_turns(t)

        # plans
        known = [f["xy"] for f in self.found]
        known_ids = [f["marker_id"] for f in self.found if f["marker_id"] is not None]
        img_ids, img_sites = self._imaged()
        common = {"r_safe_m": r_safe, "r_comm_m": r_comm, "buffer_m": self.buffer,
                  "t_max_battery_s": lp["t_max_battery_s"]}
        for f in self.fleet.values():
            if f.tel is None or f.lost:
                continue
            task = assignment.get(f.name)
            st = f.tel["state"]
            if task is None and not f.tel["on_ground"] and st in ("WORKING", "ENROUTE", "CONFIRM", "TAKEOFF"):
                if self._usable_s(f) < self.idle_return:
                    task = Task("return", "return", f.spawn[:2])
                else:                         # ready reserve: wait at the own hold point, in radio range
                    key = f"hold:{f.name}"
                    hx, hy, _ = self.air.hold_point(f.sysid)
                    task = f.current if (f.current and f.current.key == key) else Task("hold", key, (hx, hy), band="hold")
            if f.battery_fault and not f.tel["on_ground"]:
                task = Task("return", "return", f.spawn[:2])
            old = f.current
            if (old is None) != (task is None) or (old and task and (old.kind, old.key) != (task.kind, task.key)):
                self.events.append({"t": t, "ev": "role_change", "drone": f.name,
                                    "from": f"{old.kind}:{old.key}" if old else None,
                                    "to": f"{task.kind}:{task.key}" if task else None,
                                    "planned": bool(old and old.kind == "relay" and f.name not in new_handover
                                                    and self._usable_s(f) < need.get(old.key, 0))})
            f.current = task
            tk_clear = self.apron is not None and self.apron["drone"] == f.name and self.apron["op"] == "takeoff"
            ld_clear = self.apron is not None and self.apron["drone"] == f.name and self.apron["op"] == "land"
            wait_f = waits.get(f.name, 0.0)
            sig = (task.kind if task else None, task.key if task else None, tk_clear, ld_clear,
                   len(known), round(r_safe, 1), round(r_comm, 1), round(wait_f / 15.0),
                   len(self.turns.log) if self.turns is not None else 0, len(img_sites))
            if sig != f.sent_sig or t - f.t_sent > self.plan_refresh:
                f.version += 1
                params = {**common, "apron_wait_s": round(wait_f, 1)}
                plan = Plan(f.name, f.version, task, tk_clear, ld_clear, known, known_ids, params,
                            roster=roster, imaged_ids=img_ids, imaged_sites=img_sites)
                self.outbox.append(Packet("plan", self.id, f.name, int(self.sc.get("comms.packet_bytes.report")), t,
                                          payload=plan))
                f.sent_sig, f.t_sent = sig, t

        airborne = [f for f in self.fleet.values() if f.tel and not f.tel["on_ground"] and not f.lost]
        self.status = {"t": t, "relays_needed": len(slots), "searchers": len(chosen),
                       "untethered_searchers": len(extra),
                       "usable": len(views), "airborne": len(airborne),
                       "relays_flying": sum(1 for f in airborne if f.current and f.current.kind == "relay"
                                            and f.tel["state"] == "WORKING"),
                       "belief_total": round(self.belief.total(), 3),
                       "expected_spawned": round(self.belief.expected_spawned(t), 2),
                       "found": len(self.found), "candidates": len(self.candidates),
                       "tether_band_m": round(band, 1), "relay_spacing_m": round(spacing, 1),
                       "canopy_known": round(self.canopy.known_fraction(), 3),
                       "lost": [f.name for f in self.fleet.values() if f.lost]}
        self.events.append({"t": t, "ev": "plan_status", **{k: v for k, v in self.status.items() if k != "t"}})
        return self._flush()

    # ------------------------------------------------------------------ conveyor launch turns (07 D99, D118)
    def _conveyor_tmax(self, t: float) -> None:
        """A live T_MAX_BATTERY drop: the same `Schedule.with_tmax` the drones apply when they see it in their
        batteries (07 D111). Applied at the tick the GCS first sees it; seen late (the GCS was down), its step
        times for launches are never later than the drones', so its T_eff check stays on the safe side (D118)."""
        if self.turns is None:
            return
        lp = self.live.snapshot()
        tm = lp["t_max_battery_s"]
        s = self.turns.s
        geo = (lp["r_comm_m"], lp["r_safe_m"])
        if self._conv_geo is None:
            self._conv_geo = (s.inp.r_comm_m, s.inp.r_safe_m)
        if abs(geo[0] - self._conv_geo[0]) > 1e-6 or abs(geo[1] - self._conv_geo[1]) > 1e-6:
            # 07 D206 (brief B11 fix 3): a change that only loosens what every line still to fly was built for (R_COMM
            # no lower, R_SAFE no higher) leaves those lines valid: every hop is still within range and every pair and
            # pad still R_SAFE + buffer apart. They fly on; nothing is announced, so no drone changes its schedule.
            # Replacing the line cost a whole sortie with no chain (twin, R_COMM 50 -> 100 at 300 s: new line at 1816 s,
            # connectivity 0.669; R_SAFE 20 -> 15: 1814 s, 0.558; eval_results/b11_params_20261121/)
            # 07 D207 (brief B11 fix 4): R_COMM lowered so far that no line fits (below about 45 m the gate relay cannot
            # be both within range of the GCS and R_SAFE + buffer from the pads), with R_SAFE not raised: the lines in
            # force are still separated as built, so they fly on and keep searching; a find is re-sent until the GCS
            # has it (07 D194), at the latest as its drone comes home. Before, nobody relaunched and the search ended
            # (twin, R_COMM 50 -> 30 at 300 s: connectivity 0.154)
            from dataclasses import replace as _replace
            looser = all(geo[0] >= x.inp.r_comm_m - 1e-6 and geo[1] <= x.inp.r_safe_m + 1e-6
                         for x in self.turns.chain())
            nofit = (not looser and all(geo[1] <= x.inp.r_safe_m + 1e-6 for x in self.turns.chain())
                     and not fm.design(_replace(s.inp, r_comm_m=geo[0], r_safe_m=geo[1])).feasible)
            if looser or nofit:
                self._conv_geo = geo
                self.events.append({"t": t, "ev": "conveyor_change_kept", "r_comm_m": geo[0], "r_safe_m": geo[1],
                                    "built_for": [s.inp.r_comm_m, s.inp.r_safe_m],
                                    "why": "still valid" if looser else "no line fits"})
                return
            # R_COMM or R_SAFE changed (07 D111): announced in every roster from now on (D99 keeps a drone that
            # missed it on the ground from the effect step on)
            new = self.turns.announce(t, _replace(s.inp, r_comm_m=geo[0], r_safe_m=geo[1]))
            self._conv_geo = geo
            self.events.append({"t": t, "ev": "conveyor_change_announced", "r_comm_m": geo[0], "r_safe_m": geo[1],
                                "last_entry": new.last_entry,
                                "successor_t0": None if new.successor is None else round(new.successor.clock.t0, 1)})
            return
        if self._conv_tm is None:
            self._conv_tm = s.inp.t_max_s
        if tm >= s.inp.t_max_s - 1e-6 and (tm > self._conv_tm + 1e-6 or s.longest_after() > tm + 1e-6):
            # W9.2 F5 (07 D240): a rise, or a value this line fits but a line after it (a rise gave it) does not: the
            # same `Schedule.with_tmax` the drones apply, once per value (a rise with no line for the new limit leaves
            # the schedule as it is and is not retried every tick)
            self._conv_tm = tm
            new = s.with_tmax(t, tm)
            if new is not s:
                self.turns.set_schedule(new)
                last = self.turns.chain()[-1]
                self.events.append({"t": t, "ev": "conveyor_tmax_gcs", "t_max_s": round(tm, 1),
                                    "effect_step": new.changes[-1][3], "kind": new.changes[-1][0],
                                    "successor_t0": None if last is new else round(last.clock.t0, 1)})
            else:                                        # 07 D244: e.g. a rise after a drop; the line flies on
                self.events.append({"t": t, "ev": "conveyor_tmax_kept", "t_max_s": round(tm, 1),
                                    "built_for": round(s.inp.t_max_s, 1)})
            return
        self._conv_tm = tm
        if tm < s.inp.t_max_s - 1e-6:
            new = s.with_tmax(t, tm)
            if new is not s:
                self.turns.set_schedule(new)
                if self.bridges:                         # 07 D175: as each spare recalls its own (`bridge.recall`)
                    from .bridge import recall
                    view = self.turns.view(new)
                    for e, r in list(self.bridges.items()):
                        r2, clear = recall(new, r, t, view.owner)
                        if r2 is None:
                            del self.bridges[e]
                        else:
                            self.bridges[e] = r2
                        self.events.append({"t": t, "ev": "bridge_recalled_gcs", "entry": e, "dropped": r2 is None,
                                            "clear": clear, "spot": None if r2 is None or r2.spot is None else
                                            [round(c, 1) for c in r2.spot]})
                self.events.append({"t": t, "ev": "conveyor_tmax_gcs", "t_max_s": round(tm, 1),
                                    "effect_step": new.changes[-1][3], "kind": new.changes[-1][0]})

    def _conveyor_plan(self, t: float) -> list[Packet]:
        """The GCS in conveyor mode (brief B02 step 7, 07 D121): every drone flies the clock schedule, so the
        frontier planner's sectors, relay slots, confirm tasks, apron grants, hold points and queue-aware returns
        have nothing to do. What is left: who is lost (judged from the schedule, `_conveyor_turns`), the launch
        roster, the live parameters, and the finds the drones need to stop re-reporting. Before, the frontier
        planner kept planning for drones on their schedule and its loss alarm flagged every drone beyond a hole
        (2-205 false `drone_lost_detected` a flight, B02 step 2; 122 in `fail1`, step 5)."""
        lp = self.live.snapshot()
        r_comm, r_safe = lp["r_comm_m"], lp["r_safe_m"]
        self.air.sep = r_safe + self.buffer
        if self.turn_marks:
            self._turn_marks(t)
        roster = self._conveyor_turns(t)
        if roster is not None and self._conveyor_skips(t):            # 07 D205: the roster carries the new skip
            roster = self.turns.message(t)
        if self._switch_pending:
            self._conveyor_switch_off(t)
        if self.bridge_on and self.turns is not None:
            self._conveyor_bridges(t)
        if self.residual is not None and self.turns is not None:
            self.residual.step(self, t)
        known = [f["xy"] for f in self.found]
        known_ids = [f["marker_id"] for f in self.found if f["marker_id"] is not None]
        img_ids, img_sites = self._imaged()
        params = {"r_safe_m": r_safe, "r_comm_m": r_comm, "buffer_m": self.buffer,
                  "t_max_battery_s": lp["t_max_battery_s"]}
        for f in self.fleet.values():
            if f.tel is None or f.lost:
                continue
            order = next((r for r in self.bridges.values() if r.sysid == f.sysid and t < r.t0), None)
            exc = None if self.residual is None else self.residual.order_for(f.sysid, t)
            # the sweep turns are in the signature (07 D164, B04 review F1): a new turn goes to every drone this cycle,
            # not on its next plan refresh, which came up to 20 s after the turn had taken effect
            sig = (len(known), round(r_safe, 1), round(r_comm, 1), len(self.turns.log), len(self.turns.announced),
                   None if order is None else order.entry, self.turns.s.sweep_turns, len(img_sites),
                   self.turns.s.skips, None if exc is None else (exc.part, exc.t0))
            if sig != f.sent_sig or t - f.t_sent > self.plan_refresh or \
                    ((order is not None or exc is not None) and t - f.t_sent >= 1.0):
                f.version += 1
                plan = Plan(f.name, f.version, None, False, False, known, known_ids, params, roster=roster,
                            bridge=order, excursion=exc, imaged_ids=img_ids, imaged_sites=img_sites)
                self.outbox.append(Packet("plan", self.id, f.name, int(self.sc.get("comms.packet_bytes.report")), t,
                                          payload=plan))
                f.sent_sig, f.t_sent = sig, t
        airborne = [f for f in self.fleet.values() if f.tel and not f.tel["on_ground"] and not f.lost]
        self.status = {"t": t, "mode": "conveyor", "airborne": len(airborne), "found": len(self.found),
                       "lost": [f.name for f in self.fleet.values() if f.lost],
                       "handovers": len(self.turns.log), "line": self.turns.s.tag, "bridges": len(self.bridges)}
        self.events.append({"t": t, "ev": "plan_status", **{k: v for k, v in self.status.items() if k != "t"}})
        return self._flush()

    def _conveyor_turns(self, t: float):
        """Plan the launch turns and return the roster for every plan (`conveyor.TurnKeeper`). Fit to fly a
        turn: not lost, no battery fault, and, on its pad, heard within the heartbeat timeout and holding a
        roster less than T_eff / 2 old (it hears the GCS). A drone's turns are moved only once its telemetry
        has shown it holds a roster for that schedule (07 D118). Hand-overs are logged."""
        k = self.turns
        if k is None:
            return None
        s = k.s
        # flown out: its last launch is past and no drone flies a turn of it. W9.2 F5 (07 D240): a drone on an
        # outer-search piece or landing on open ground flies no turn (its route is checked on its own); its last
        # telemetry may say airborne for good when it came down out of radio range, and the GCS planned the old line
        # to the end of the run: after a T_MAX drop at 300 s two pieces landed out of range at 396 and 452 s, the GCS
        # never took the 10-minute successor and ordered no piece again (twin, R_COMM 50 seed 1 on the 1 km mirror)
        while s.successor is not None and s.last_entry is not None and s.takeoff_at(s.last_entry) < t - 1e-9 \
                and all(f.tel is None or f.tel.get("conv_tag") != s.tag or f.tel["on_ground"]
                        or f.tel.get("state") in NO_TURN_STATES for f in self.fleet.values()):
            s = s.successor                              # the old schedule is flown out: plan the successor
        k.set_schedule(s)
        fit, movable, busy = set(), {}, {}
        r_comm = self.live.snapshot()["r_comm_m"]
        gx, gy, gz = self.m.gcs_pose_enu[:3]
        mast = (gx, gy, gz + self.antenna)
        heard = [tuple(f.tel["pos"]) for f in self.fleet.values()
                 if f.tel is not None and t - f.t_tel <= self.hb_timeout and not f.tel["on_ground"]]
        by_tag = {x.tag: x for x in k.chain()}
        self._lost_cut_off(t, by_tag, mast, r_comm)
        for f in self.fleet.values():
            tel = f.tel
            if tel is None:
                continue
            tag, rh = tel.get("conv_tag"), tel.get("roster_h")
            if tag is not None and rh is not None:
                movable.setdefault(tag, set()).add(f.sysid)
            if f.battery_fault:
                continue
            if tel["state"] in LAND_OUT_STATES or self._down_out(f.sysid):
                # 07 D242: or sent down on a spot by an outer-search piece, though last heard airborne on it.
                # B05 F3: a drone landing or landed on open ground (07 D142, D145, D175) cannot launch again, so its
                # turns go to drones on their pads. It kept them: after a T_MAX_BATTERY drop at 900 s (R_COMM 50) the
                # successor gave entries 10, 12 and 15 to the three drones that landed out, none flew, and the chain to
                # the mast held 7-18 % of airborne time from 2000 s (twin, `b05_f3_20261120`)
                continue
            if t < self._bridge_busy.get(f.sysid, -math.inf):
                # flying a bridge or a rejoin, or not ready again after it. 07 D198: still fit for its own turns from the
                # time it is ready again: a bridge is ordered only if the drone's next turn comes after that time
                # (`_conveyor_bridges`), and the drone flies that turn after it (`agent._on_bridge`). Taken for unfit,
                # it lost that turn to the spare (twin, B05 Flight 1's case: uav_9's rejoin of entry 10 is ready
                # again at 1290 s and its turn 29 takes off at 1303.5 s; turn 29 went to the only spare at 278.8 s,
                # which then had no bridge for a link drone switched off from 550 to 900 s)
                if not (f.name in self._conv_lost and f.t_tel <= self._conv_lost[f.name]):
                    fit.add(f.sysid)
                    busy[f.sysid] = self._bridge_busy[f.sysid]
                continue
            silent = self.silence_s(f, t) > self.silence_limit_s(t)     # 07 D246: not while the GCS was down
            if f.name in self._conv_lost and f.t_tel <= self._conv_lost[f.name] and f.name not in self._cut:
                continue                                 # judged lost below: until it is heard again
            if f.name not in self._cut:                  # 07 D198: a cut-off drone stays judged lost and keeps its turns
                self._conv_lost.pop(f.name, None)
            if tel["on_ground"] and f.name not in self._cut:     # 07 D198: a cut-off drone may be flying its turn
                if silent:
                    self._conv_judge_lost(f, t, "silent_on_pad")
                    continue                             # gone or radio off
                if rh is None or rh < t - self.t_eff / 2.0:
                    continue                             # it does not hear the GCS
            elif silent:
                # B04 step 2 (c), 07 D146: lost only when its chain neighbours stop hearing it. On station, its
                # neighbours are the drones one step younger and one step older on the chain (the mast for the gate):
                # judged lost if one of them, heard now and within radio range of its scheduled point, reports not
                # hearing it. Off station (waiting, entering, going home) it has no neighbour on the chain: its silence
                # is no evidence (the waiting point at 50 is out of the mast's range, F14). The old test (its point
                # within R_COMM of a drone heard now) raised 2-7 false alarms a flight, 89-263 under interference
                sc_ = by_tag.get(tag)
                e = tel.get("conv_entry")
                if sc_ is None or not e:
                    if f.lost:
                        continue
                elif self._chain_says_lost(sc_, int(e), f, t, mast, r_comm):
                    self._conv_judge_lost(f, t, "chain_neighbours_lost_it")
                    continue
            fit.add(f.sysid)
        names = {f.sysid: f.name for f in self.fleet.values()}
        gone = set(self._never_launch())                 # 07 D204; 07 D242: and the drones down on open ground
        exc = self._excursions(None)
        for (tc, tag, j, a, b) in k.update(t, [f.sysid for f in self.fleet.values()], fit, movable,
                                             ready=busy, gone=gone, lead_s=self.bridge_lead,
                                             blocked=(lambda s_, j_, x_: self._excursion_block(s_, j_, x_, exc))
                                             if exc else None):
            self.events.append({"t": t, "ev": "turn_handover", "tag": tag, "step": j, "from": names.get(a),
                                "to": names.get(b)})
        return k.message(t)

    def _never_launch(self) -> dict[int, tuple[str, str]]:
        """Drones that never launch again, sysid -> (name, why): switched off from the panel (07 D204), or landing or
        landed on open ground (07 D242: `LAND_OUT_STATES` is final, the agent never leaves it, so telemetry heard
        once in it stays true however old)."""
        out = {}
        for f in self.fleet.values():
            if f.name in self._switched:
                out[f.sysid] = (f.name, "switched_off")
            elif (f.tel is not None and f.tel.get("state") in LAND_OUT_STATES) or self._down_out(f.sysid):
                out[f.sysid] = (f.name, "landed_out")
        return out

    def _down_out(self, sysid: int) -> bool:
        """07 D242: an outer-search piece sent this drone down on an open-ground spot (`residual.Planner.down_out`),
        heard there or not."""
        return self.residual is not None and sysid in self.residual.down_out

    def _routes_clear_with(self, new, t: float) -> bool:
        """07 D242: every outer-search piece ordered or flying (`residual.Planner.flying`) is still clear of the
        schedule `new` (a skip) from now to its landing, by its own route check (`residual._RouteCheck`: every
        scheduled drone from every pad a turn may fly from, `bridge.CHECK_DT_S` samples, R_SAFE + buffer). Each was
        checked against the schedule without the skip; on 1 km pieces fly from the start to the end, so D205's rule
        (no skip while a route checked without it is flown) would never skip. The other routes do not move."""
        if self.residual is None:
            return True
        from . import bridge as br
        from . import residual as rs
        rts = [r for r in self.residual.flying() if t < r.t_land]
        if not rts:
            return True
        view = self.turns.view(new)
        spares = [x for x in new.fleet_sysids if x not in new.roster.sysids]
        sep = self.live.snapshot()["r_safe_m"] + self.buffer
        memo = br._Memo(new)
        for r in rts:
            chk = rs._RouteCheck(new, r.sysid, t, view.owner, (), spares, self.residual.slack_s, sep, memo=memo)
            if not chk.clear(r, max(t, r.t0), r.t_land):
                return False
        return True

    def _busy_on_line(self, s, view, j: int, o: int) -> tuple[str, str] | None:
        """07 D242: the owner of step j is heard flying an earlier turn e of this line that keeps it on the line at
        step j (e < j < exit_step(e)): it is in the air at j's take-off and lands long after, so it never flies j
        (`agent._conv_next` takes only a turn after it is ready again). Left to it when no drone was free to take j
        (`TurnKeeper.update` keeps the owner then): with 16 drones for an 18-drone line the hand-overs that took the
        land-outs' turns left step 18 to the drone flying step 17 (twin, R_COMM 50 seed 1, T_MAX 10 -> 20 min).
        Confirmed from its telemetry, not the roster: a drone that missed e is on its pad and may still fly j."""
        f = next((x for x in self.fleet.values() if x.sysid == o), None)
        tel = None if f is None else f.tel
        if tel is None or tel["on_ground"] or tel.get("conv_tag") != s.tag or not tel.get("conv_entry"):
            return None
        e = int(tel["conv_entry"])
        if e < j < s.exit_step(e) and view.owner(e) == o and s.launches_on(e):
            return (f.name, "busy_on_line")
        return None

    def _conveyor_skips(self, t: float) -> bool:
        """Fault recovery step 3 (07 D205): a turn of a drone switched off from the panel that no drone could take
        (07 D204 found none free by its take-off) would take off empty, and its hole would ride out from the gate,
        cutting every drone beyond it off the mast until it left the far end. The line holds at that step instead
        (`Schedule.with_skip`): the drones on it move one slot nearer the mast, the far slot stays empty until they
        are out, and nobody's sortie or landing window changes. Decided once no hand-over can still reach a pad
        drone in time (`bridge_order_lead_s` before the take-off) and at least `sweep_turn_lead_s` before the step:
        like a sweep turn (07 D164) it is a change of the schedule every drone flies, so it goes out only while
        every drone on the line at that step (the drones it moves) is heard and none is cut off before it takes
        effect, and every roster repeats it.
        Not while a bridge or a switched-off drone's landing route is planned or flown: those routes were checked
        against the schedule without it. Only a switched-off drone's turn: a drone only judged lost may still
        launch on it. Returns True if a skip was added.
        W9.2 F5 follow-up (07 D242): also a turn of a drone down on open ground (`LAND_OUT_STATES`: it never launches
        again, like a switched-off one), and an outer-search piece no longer needs to be down first: each one ordered
        or flying is checked again against the schedule with the skip, and the skip waits while one is not clear
        (`_routes_clear_with`). Twin, R_COMM 50 on the 1 km mirror, T_MAX 10 -> 20 min at 300 s: seven drones were
        down on spots from the 10-minute line's pieces when the 20-minute line launched, and its steps 12 and 14 flew
        empty, route to the mast 0.07-0.68 from 1200 to 1900 s. The GCS knows a drone is down on a spot from its own
        piece orders too (`residual.Planner.down_out`: most landed out of radio range, last heard in EXCURSION), and
        a turn left to a drone flying an earlier turn that keeps it on the line at that step is skipped as well
        (`_busy_on_line`: with the land-outs' turns handed over, the same shortage left step 18 to the drone flying
        step 17)."""
        k = self.turns
        if k is None:
            return False
        s = k.s
        gone = self._never_launch()                      # 07 D242: switched off, or down on open ground
        if self.bridges or self._replaced or self._switch_pending \
                or any(r.t_land > t for r in self.switch_routes.values()) \
                or any(f.tel is not None and not f.tel["on_ground"] and f.tel["state"] in LAND_OUT_STATES
                       and not self._down_out(f.sysid) for f in self.fleet.values()):
            # routes checked against the schedule without the skip. 07 D242: not a piece's landing that is over (heard
            # last while landing out of range, its telemetry says airborne for good)
            return False
        view = k.view(s)
        for j in range(max(1, s.clock.last_step(t) + 1), s.effect_step(t + self.t_eff) + 1):
            t_step = s.clock.step_time(j)
            if t_step - t < self.turn_lead:
                continue
            if t < s.takeoff_at(j) - self.bridge_lead and t_step - t > self.turn_lead + 2.0 * self.plan_period:
                break                                    # a hand-over may still take it (07 D204); later steps too
            o = view.owner(j)
            who = gone.get(o) or self._busy_on_line(s, view, j, o)
            if who is None or not s.launches_on(j):
                continue
            new = s.with_skip(j)
            if new is s:
                continue
            # only the drones on the line at step j fly differently (they hold); the one leaving at j, those already
            # flying home and those on their pads fly as before. At R_COMM 50 a drone flying home out of everyone's
            # range was nearly always "cut off" by D164's whole-fleet test, and skips were refused (twin, spare
            # grounded: a search drone switched off at 500 s got none, `fault_recovery_20261122`)
            n = s.ch.n_slots
            by_sysid = {f.sysid: f.name for f in self.fleet.values()}
            on_line = {by_sysid.get(view.owner(e)) for e in range(max(1, j - n), j)
                       if s.launches_on(e) and s.exit_step(e) > j}
            if on_line & (set(self._unheard_airborne(t)) | set(self._cut_off_before(t, t_step))):
                return False                             # tried again next cycle while the window lasts
            if not self._routes_clear_with(new, t):
                return False                             # 07 D242: a piece checked without the skip would meet it
            k.s = new
            ev = {"t": t, "ev": "conveyor_skip", "step": j, "owner": who[0], "t_step": round(t_step, 2),
                  "leaver": new.pause_exit[j], "n_line": new.n_line(j)}
            if who[1] != "switched_off":
                ev["why"] = who[1]                       # 07 D242 (a switched-off owner's event as before)
            self.events.append(ev)
            return True
        return False

    def _lost_cut_off(self, t: float, by_tag: dict, mast, r_comm: float) -> None:
        """07 D198: which drones judged lost are cut off: last heard airborne, and the line as the GCS knows it leaves
        their scheduled point no route to the mast. The line: every drone last heard airborne (judged lost or not; a
        loss is no gap, as the drone may be alive) at the point its own schedule gives it, and the bridges where they
        last reported. A gap is a slot nobody was heard flying: an entry whose owner was last heard on its pad (a
        missed turn, or a launch held through a blackout), a drone landing on open ground or switched off. Behind
        such a gap a live drone is silent too, so its silence is no evidence (as off station, 07 D146): it keeps its
        turns (`_conveyor_turns`) and no spare bridges its slot or its turns (`_conveyor_bridges`). Twin, B05 Flight
        1's case: during a bit-error blackout uav_4 was taken for lost behind the four entries nobody launched; its
        next turn went to the only spare 697 s ahead; uav_4 was heard again only on its way home (755 s, 201 s before
        that turn, inside T_eff), and the spare, holding the turn, had no bridge for a link drone switched off at any
        time from 550 to 900 s. A switched-off drone is known down and never counts as cut off. Pure prediction from
        the schedule and what the drones last told the GCS.
        A drone judged lost that was last heard on its pad before its turn's take-off (silent through a blackout as
        its turn came) may have launched: it is placed where that turn puts it now (Flight 1's case: uav_6, last heard
        on its pad before entry 7, flew it behind the same gap, and its next turn went to the spare instead). It is
        no relay for the others: whether it flies is not known, and a gap is the reading that leaves drones their
        turns."""
        from . import conveyor as cv
        air, maybe = {}, {}
        for f in self.fleet.values():
            tel = f.tel
            if tel is None or tel["state"] in LAND_OUT_STATES or f.name in self._switched:
                continue
            e, sc_ = tel.get("conv_entry"), by_tag.get(tel.get("conv_tag"))
            pad = (f.spawn[0], f.spawn[1])
            if tel["on_ground"]:
                if (e and sc_ is not None and (f.lost or f.name in self._conv_lost)
                        and tel["t"] < sc_.takeoff_at(int(e)) <= t and sc_.where(t, int(e), pad).phase != cv.PAD):
                    x, y, z = sc_.where(t, int(e), pad).pos
                    maybe[f.name] = (x, y, f.spawn[2] + z)
                continue
            if e and sc_ is not None:
                x, y, z = sc_.where(t, int(e), pad).pos
                air[f.name] = (x, y, f.spawn[2] + z)
            else:
                air[f.name] = tuple(tel["pos"])          # a bridge, or on no line: where it last reported
        seen, reached, frontier = set(), [mast], [mast]
        while frontier:
            a = frontier.pop()
            for n, p_ in air.items():
                if n not in seen and math.dist(a, p_) <= r_comm:
                    seen.add(n)
                    reached.append(p_)
                    frontier.append(p_)
        cut = {n for n in air if n not in seen and (self.fleet[n].lost or n in self._conv_lost)}
        cut |= {n for n, p_ in maybe.items() if all(math.dist(a, p_) > r_comm for a in reached)}
        for n in sorted(cut ^ self._cut):
            self.events.append({"t": t, "ev": "lost_cut_off" if n in cut else "lost_cut_off_end", "drone": n})
        self._cut = cut

    def _conveyor_bridges(self, t: float) -> None:
        """B04 step 2 (a), 07 D144: order a spare to bridge each hole a lost drone leaves on the chain. Holes: the
        slot of a drone judged lost that was on station when last heard, once it has been silent `bridge_wait_s`
        while the drone inboard of it on the chain (one step younger) has been heard steadily, or it held the gate;
        and each of a lost drone's launch turns too close to hand over (T_eff), on which nobody launches. Earliest
        hole first, from the spares on their pads that hear the GCS and hold no turn before the bridge is over. The route (`bridge.plan`) is clear of every scheduled
        drone and every bridge already ordered; the spare flies it only if this order reaches it in time
        (`agent._on_bridge`). An order it did not take (no sign in its telemetry by the launch) is dropped."""
        from . import bridge as br
        k = self.turns
        s = k.s
        by_sysid = {f.sysid: f for f in self.fleet.values()}
        for e, r in list(self.bridges.items()):         # flown, or an order the spare never took
            if t > r.t_land + s.landing_budget:
                del self.bridges[e]
                continue
            f = by_sysid.get(r.sysid)
            if r.t0 + self.hb_timeout < t < r.t_top and f is not None and f.tel is not None and f.tel["on_ground"] \
                    and f.tel.get("conv_bridge") != e:
                self.events.append({"t": t, "ev": "bridge_dropped", "drone": f.name, "entry": e})
                del self.bridges[e]
                self._bridge_busy.pop(r.sysid, None)
        for x, (old, t_rep) in list(self._replaced.items()):     # 07 D198: a replaced order, until the spare shows which it holds
            f = by_sysid.get(x)
            held = None if f is None or f.tel is None else f.tel.get("conv_bridge")
            new = next((r for r in self.bridges.values() if r.sysid == x), None)
            if f is not None and f.tel is not None and f.tel["t"] > t_rep and held != old.entry:
                del self._replaced[x]                    # it dropped the old order (it holds the new one, or none)
            elif held == old.entry and (t >= old.t0 or f.tel is None or not f.tel["on_ground"]):
                # it flies the old order (the new one never reached it): the old one stands, the new one is void
                del self._replaced[x]
                if new is not None:
                    del self.bridges[new.entry]
                self.bridges[old.entry] = old
                self._bridge_busy[x] = old.ready_s(s)
                self.events.append({"t": t, "ev": "bridge_replace_failed", "drone": f.name, "entry": old.entry})
            elif t > old.t_land + s.landing_budget:
                del self._replaced[x]
        view = k.view(s)
        spares = [x for x in s.fleet_sysids if x not in s.roster.sysids]
        heard = {f.sysid for f in self.fleet.values() if f.tel is not None and t - f.t_tel <= self.hb_timeout}
        # heard without a break for the whole wait: a drone cut off behind a hole that the route has only just
        # reached again is not taken for lost before its own telemetry has had time to arrive
        steady = {f.sysid for f in self.fleet.values() if f.sysid in heard
                  and t - self._heard_from.get(f.name, t) >= self.bridge_wait}
        holes = []                                       # (first time it is a hole, entry, lost drone, slot now)
        # B05 review of 08 I35: no drone heard steadily means the GCS has just come out of a blackout or an outage, when
        # every drone it could not hear is taken for lost; a drone last heard on its pad just before its launch then
        # leaves a "hole" on the turn it is flying (twin: a spare bridged over uav_9's slot 0.8 s after a bit-error
        # rate of 1 ended, took the apron's take-off windows and delayed three rejoins by 5-7 min). Wait until a drone is
        # heard steadily; the drone itself is heard again by then and is no longer lost
        for f in (self.fleet.values() if steady else ()):
            tel = f.tel
            if tel is None or not f.lost or t - f.t_tel < self.bridge_wait or tel.get("conv_tag") != s.tag:
                continue
            if f.name in self._cut:
                continue                                 # 07 D198: cut off, perhaps alive, and flying its own turns
            e = tel.get("conv_entry")
            if e and not tel["on_ground"] and tel.get("state") == "WORKING":
                e = int(e)
                q = s.slot_q(t, e)
                # on station when last heard: its slot is a hole now. Only if the drone inboard of it on the chain
                # (one step younger) has been heard steadily, or it holds the gate (07 D144)
                if q is not None and (q < 2.0 - 1e-9 or view.owner(e + 1) in steady):
                    holes.append((t, e, f, round(q, 2)))
            # its turns that can no longer be handed over (T_eff, 07 D99): nobody launches on them, so each is a
            # hole from the gate outward (08 I15). A bridge can fly that empty entry's schedule as well
            for j in view.turns(f.sysid, 0):
                tk = s.takeoff_at(j)
                if tk >= t + self.t_eff:
                    break
                if tk > f.t_tel and s.launches_on(j) and view.owner(j) == f.sysid:
                    holes.append((s.clock.step_time(j), j, f, None))
        holes.sort(key=lambda h: h[0])
        # 07 D195: a turn its owner did not fly (held on its pad while it could not hear its neighbours, as at a
        # bit-error rate of 1) leaves its slot empty until the slot leaves the line; the owner says so in its
        # telemetry, and its entry is ordered once it has been heard steadily again (`bridge_wait_s`). The owner
        # itself, on its pad, flies its own entry late (`bridge.plan`, a rejoin); a spare may
        # bridge it as for a lost drone. Inside out: youngest first, and an entry only once every younger missed entry
        # has its bridge. A refilled slot outboard of an empty one has no route to the GCS either: filling the outer
        # ones first (the apron leaves room for about one late launch a period) left both cut off and lowered the
        # route to the GCS (replay, 85.0 -> 81.0 %)
        # B05 review: the owners become steady one by one (in a twin replay 0.26 s apart), so the inside-out rule
        # counts the missed entries of every owner heard, and only a steady owner's entry is ordered (below); counting
        # only the steady ones let entries 9 and 10 be refilled while the owner of entry 11 was 0.26 s short of steady,
        # and no route was then found for 11, so both sat cut off beyond it
        missed = []
        for f in self.fleet.values():
            tel = f.tel
            if tel is None or f.lost or f.sysid not in heard or tel.get("conv_tag") != s.tag:
                continue
            for e in tel.get("conv_missed") or ():
                e = int(e)
                if view.owner(e) != f.sysid or s.clock.last_step(t) >= s.exit_step(e):
                    continue
                q = s.slot_q(t, e)                       # None: its slot is not on station yet (B05 review)
                missed.append((s.clock.step_time(e), e, f, None if q is None else round(q, 2)))
        missed.sort(key=lambda h: -h[1])
        for (_, e, f, q) in holes + missed:
            if e in self.bridges or t - self._bridge_tried.get(e, -math.inf) < self.plan_refresh:
                continue
            if any(j > e and j not in self.bridges for (_, j, _, jq) in missed + [h for h in holes if h[3] is not None]):
                continue                                 # a younger missed entry is still empty: it goes first. B05
                # review of 08 I35: a lost drone's hole too. A drone cut off beyond empty missed slots is taken for
                # lost, and a spare sent over its slot first took the apron's take-off windows and delayed the rejoins
                # that reconnect it (twin, R_COMM 50); outboard of an empty slot a bridge has no route to the mast
            if not f.lost and (q is None or f.sysid not in steady):
                continue                                 # B05 review: its slot is not on station yet, or its owner is
                # not steady yet; it holds the older ones back (above) until it has its bridge, so they are never refilled
                # outboard of it first
            self._bridge_tried[e] = t
            # 07 D213: a spare holding a sweep order (B12) is tried after the free spares, so a sweep is given up only
            # when no free spare can bridge (`sorted` is stable: the spares keep their order otherwise)
            sp = spares if self.residual is None else \
                sorted(spares, key=lambda y: self.residual.waiting(y, t, self.bridge_lead) is not None)
            # D259: the slot of a drone switched off from the panel (07 D145) is refilled in place by a spare, on the
            # lost entry's own schedule: the GCS planned the switched-off drone's landing route itself, so it knows when
            # that drone leaves the slot (the route's launch). A bridge above the slot (07 D144) relays to nobody on a
            # line spaced at the reach fraction (twin, 1 km: no bridge in any loss, D259). Not for a drone judged lost
            # by silence alone: it may still fly that slot with a dead radio
            sw = self.switch_routes.get(f.name) if f.lost and q is not None and f.name in self._switched else None

            def candidate(x, refill):
                """Spare (or owner) x's route for this hole, with what ordering it needs; None if x cannot fly one."""
                g = by_sysid.get(x)
                if g is None or g.tel is None or not g.tel["on_ground"] or g.tel.get("state") != "PAD_READY":
                    return None
                # 07 D198, inside out (as D195's missed entries): a spare not yet launched on a bridge over a slot
                # outboard of this lost drone's slot may bridge this one instead; outboard of an empty slot its bridge
                # has no route to the mast. Twin, B05 Flight 1's case: freed by the two rules above, the spare was
                # ordered at 278.8 s over missed entry 9 (launch 766 s); entry 17 switched off inboard of it at 550-750 s
                # then had no bridge, and the one over entry 9 sat cut off behind it
                old = next((r for r in self.bridges.values() if r.sysid == x), None)
                swap = (old is not None and f.lost and q is not None and old.entry < e and x not in self._replaced
                        and g.tel.get("conv_bridge") == old.entry and t + self.bridge_lead < old.t0 - self.bridge_lead)
                if old is not None and not swap:
                    return None
                # 07 D213: a sweep order (B12) not yet near its launch does not keep a drone from a bridge: the bridge wins
                sweep = None if self.residual is None or old is not None else self.residual.waiting(x, t, self.bridge_lead)
                if x not in heard or (not swap and sweep is None and t < self._bridge_busy.get(x, -math.inf)) \
                        or g.battery_fault:
                    return None
                rh = g.tel.get("roster_h")
                if rh is None or rh < t - self.t_eff / 2.0:
                    return None                             # it does not hear the GCS
                end = s.last_landing_s()
                # the schedule's own search, which stops at the line's last launch: the open scan never ended for a
                # drone with no launch turn left (the console froze after a bit-error rate of 1 ended, twin 2026-11-23)
                nxt = s.next_entry(x, t, 0, roster=view)
                # 08 I35: the planner is told when the spare must be down (the two checks below), so it can find a
                # shorter bridge that lands in time for the spare's next turn instead of one that is always refused
                land_by = min(math.inf if end is None else end - s.landing_budget,
                              math.inf if nxt is None else s.takeoff_at(nxt) - s.landing_budget - s.swap)
                # 07 D198, inside out over the whole flight, not only at the order: the slot inboard of this one flown by
                # an ordered route (a bridge or a rejoin), this bridge is down no later than that route; outboard of
                # the slot it leaves it relays to nobody. Twin, D195's blackout set at R_COMM 50: the spare refilled
                # missed entry 9 to 1206 s behind uav_9's rejoin of entry 10, which left at 1053 s, and sat cut off
                # (300 s more of airborne time with no route to the mast; connectivity 0.849 -> 0.840)
                inb = self.bridges.get(e + 1)
                if inb is not None and inb.sysid != x:
                    land_by = min(land_by, inb.t_land)
                others = tuple(b for b in self.bridges.values() if b is not old or not swap)
                avoid = others + tuple(self.switch_routes.values()) + tuple(o for o, _ in self._replaced.values()) \
                    + self._excursions(None if sweep is None else x)
                if refill:
                    # D259: on its slot for at least one step, or it never makes the line whole sooner (the hole rides
                    # out a step later anyway) and only takes a spare from outer search. Twin, R_COMM 50 fail1 seed 10:
                    # a refill on its slot for under a step left 07 D121 recovery at 369.9 s and cost 2 sites (10 -> 8)
                    r = br.plan_refill(s, e, x, t + self.bridge_lead, view.owner, avoid, spares=spares,
                                       takeoff_slack_s=self.bridge_slack, gone_from=sw.t0,
                                       min_cover_s=s.ch.period_s)
                else:
                    r = br.plan(s, e, x, t + self.bridge_lead, view.owner, avoid,
                                spares=spares, reach_fraction=self.bridge_reach, takeoff_slack_s=self.bridge_slack,
                                land_by=land_by)
                if r is None:
                    return None
                if not r.refill and end is not None and r.t_land + s.landing_budget > end:
                    return None                             # 07 D155: it would still be landing after the line's last drone
                    # (a refill lands in its entry's own landing window, part of the line's schedule)
                ready = r.ready_s(s)
                if nxt is not None and s.takeoff_at(nxt) < ready:
                    return None                             # it holds a turn before the bridge is over
                return r, x, g, old, swap, sweep, ready

            order = sp if f.lost else [f.sysid, *sp]     # 07 D195: its owner first (a rejoin)
            got = None
            if sw is not None:                           # D259: every free spare; the one on the slot first
                cands = [c for c in (candidate(x, True) for x in order) if c is not None]
                got = min(cands, key=lambda c: c[0].t_join + c[0].layer_s, default=None)
            if got is None:
                got = next((c for c in (candidate(x, False) for x in order) if c is not None), None)
            if got is None:
                self.events.append({"t": t, "ev": "bridge_none", "lost": f.name, "entry": e, "slot": q})
                continue
            r, x, g, old, swap, sweep, ready = got
            if sweep is not None:
                self.residual.yield_to_bridge(self, x, t)
            if swap:
                del self.bridges[old.entry]
                self._replaced[x] = (old, t)
                self.events.append({"t": t, "ev": "bridge_replaced", "drone": g.name, "entry": old.entry,
                                    "by": e})
            self.bridges[e] = r
            self._bridge_busy[x] = ready
            self.events.append({"t": t, "ev": "bridge_ordered", "drone": g.name, "lost": f.name, "slot": q,
                                **r.as_dict()})

    def _excursion_block(self, s, j: int, x: int, exc: tuple) -> bool:
        """07 D224: would turn j, flown from drone x's pad, come within R_SAFE + buffer of an outer-search drone already
        ordered (`exc`, B12's excursions)? Sampled as the bridge check samples the schedule (`bridge._Traffic`: a column
        over the pad at take-off and landing, the scheduled point between), only where the turn's take-off or landing
        overlaps an excursion's time near the ground (launch to the top of its climb out, start of its way down to
        touchdown). With this check on every hand-over, the excursion planner checks each turn from its owner's pad
        alone (`residual.plan`): before, it assumed any later turn might move to any spare's pad, and as every pad is
        within R_SAFE + buffer of another no spare could launch while the line rotated (twin, 1 km R_COMM 100: 4 of 6
        spares on their pads until about 1700 s, brief B13)."""
        from . import bridge as br
        pad = s.pads.get(x)
        if pad is None:
            return False
        tk, ds = s.takeoff_at(j), s.descent_start(j)
        slack = self.bridge_slack
        mine = ((tk, tk + s.tm.takeoff_s + slack), (ds - slack, ds + s.landing_budget))
        m = s.inp.min_sep_m
        tr = None
        for r in exc:
            if r.sysid == x:
                continue
            out_end = r.legs[1].t1 if len(r.legs) > 1 else r.t_top
            rh = r.report_hold()     # B15-3: low over the report point too, from its way down to it
            low = min([lg.t0 for lg in r.legs if rh is not None and lg.t1 == rh.t0], default=r.t_home)
            for a0, a1 in mine:
                for b0, b1 in ((r.t0, out_end + slack), (low - slack, r.t_land + slack)):
                    lo, hi = max(a0, b0), min(a1, b1)
                    if lo > hi:
                        continue
                    if tr is None:
                        tr = br._Traffic(s, {j: [pad]}, slack)
                    for kk in range(int(math.floor(lo / br.CHECK_DT_S)), int(math.ceil(hi / br.CHECK_DT_S)) + 1):
                        tt = kk * br.CHECK_DT_S
                        for it in tr.at(kk):
                            if it[0] == "p":
                                d = r.dist_to(s, tt, it[1], None, it[1])
                            else:
                                d = r.dist_to(s, tt, None, (1.0, it[2]), it[1])
                            if d < m - 1e-6:
                                return True
        return False

    def _excursions(self, skip_sysid: int | None = None) -> tuple:
        """B12 (07 D212): the excursions ordered or flying, for the bridge and switch-off planners to keep clear of
        (less `skip_sysid`'s: a bridge that takes a drone from its sweep order, 07 D213)."""
        return () if self.residual is None else self.residual.flying(skip_sysid)

    def silence_limit_s(self, t: float) -> float:
        """B04 step 3 (07 D149): how long a drone must be silent to be judged lost: the heartbeat timeout, or longer when
        the GCS's own measured telemetry delivery (last `beacon_measure_s`) is poor enough that a live drone would
        go unheard that long more often than `hear_miss_p`. Unmeasured: the heartbeat timeout."""
        gaps = [g for tg, g in self._tel_gaps if t - tg <= self.meas_window]
        if len(gaps) < self.meas_min:
            return self.hb_timeout
        lost = 1.0 - len(gaps) / sum(gaps)
        if lost <= 0.0:
            return self.hb_timeout
        if lost >= 1.0:
            return math.inf
        return max(self.hb_timeout, math.log(self.miss_p) / math.log(lost) * self.tel_period)

    def _chain_says_lost(self, s, e: int, f, t: float, mast, r_comm: float) -> bool:
        pad = (f.spawn[0], f.spawn[1])
        q = s.slot_q(t, e)
        if q is None:
            return False
        x, y, z = s.where(t, e, pad).pos
        p = (x, y, f.spawn[2] + z)
        if q < 2.0 - 1e-9 and math.dist(p, mast) <= r_comm:
            return True                                  # the gate: the mast is its inboard neighbour, and is silent
        view = self.turns.view(s) if self.turns is not None else s.roster
        by_sysid = {g.sysid: g for g in self.fleet.values()}
        for nb in (e + 1, e - 1):
            if s.slot_q(t, nb) is None:
                continue
            g = by_sysid.get(view.owner(nb))
            if g is None or g.tel is None or g.lost or t - g.t_tel > self.hb_timeout or "heard" not in g.tel:
                continue
            if not g.tel.get("hears_ok", True):
                continue                                 # 07 D149: its beacons fail too often for silence to mean absence
            if math.dist(tuple(g.tel["pos"]), p) <= r_comm and f.sysid not in g.tel["heard"]:
                return True
        return False

    def switch_off(self, name: str, t: float) -> None:
        """The control panel switched `name` off (S25, QA Q32; B04 step 2 (b), 07 D145). It is radio silent from now;
        it is judged lost at once (the GCS issued the command), and its landing route is planned here, where every
        bridge is known, and handed to it over the panel's channel (`take_switch_routes`)."""
        f = self.fleet.get(name)
        if f is None or self.turns is None:
            return
        tel = f.tel
        e = None if tel is None else tel.get("conv_entry")
        self._conv_judge_lost(f, t, "switched_off")
        self._switched.add(name)
        if self.residual is not None:
            self.residual.switch_off(self, f.sysid, t)           # B15-6: on an outer-search flight
        if tel is None or tel["on_ground"] or not e or tel.get("conv_tag") != self.turns.s.tag:
            return                                       # on its pad, or on no line: it stays down
        self._switch_pending[name] = (int(e), (float(f.spawn[0]), float(f.spawn[1])), t)

    def _conveyor_switch_off(self, t: float) -> None:
        from . import conveyor as cv
        from .land_out import plan_switch_off
        s = self.turns.s
        view = self.turns.view(s)
        spares = [x for x in s.fleet_sysids if x not in s.roster.sysids]
        for name, (e, pad, t_off) in list(self._switch_pending.items()):
            if s.where(t, e, pad).phase in (cv.CLIMB, cv.HOME, cv.DESCEND, cv.PAD):   # its schedule lands it home
                del self._switch_pending[name]
                self.events.append({"t": t, "ev": "switch_off_home", "drone": name, "entry": e})
                continue
            r = plan_switch_off(s, e, pad, t + self.bridge_lead, view.owner,
                                tuple(self.bridges.values()) + tuple(self.switch_routes.values()) + self._excursions(),
                                spares=spares,
                                horizon_s=self.plan_period, slack_s=self.bridge_slack)
            if r is None:
                continue
            del self._switch_pending[name]
            self.switch_routes[name] = r
            self._switch_out.append((name, r))
            self.events.append({"t": t, "ev": "switch_off_route", "drone": name, "entry": e, "t0": round(r.t0, 2),
                                "spot": [round(c, 1) for c in r.spot], "t_land": round(r.t_land, 1)})

    def take_switch_routes(self) -> list[tuple[str, object]]:
        out, self._switch_out = self._switch_out, []
        return out

    def _conv_judge_lost(self, f: FleetEntry, t: float, why: str) -> None:
        """Conveyor mode: judged lost until heard again (`_telemetry` clears `lost` and logs the recovery)."""
        self._conv_lost[f.name] = t
        if not f.lost:
            f.lost = True
            self.events.append({"t": t, "ev": "drone_lost_detected", "drone": f.name, "why": why,
                                "silence_s": round(self.silence_s(f, t), 1), "last_task": None})

    def _predicted_connected(self, r_comm: float) -> set[str]:
        """Drones that *should* have a route to the GCS given their last reported positions."""
        nodes = {self.id: tuple(self.m.gcs_pose_enu)}
        for f in self.fleet.values():
            if f.tel is not None and not f.lost:
                nodes[f.name] = tuple(f.tel["pos"])
        seen, frontier = {self.id}, [self.id]
        while frontier:
            n = frontier.pop()
            for m, p in nodes.items():
                if m not in seen and math.dist(nodes[n], p) <= r_comm:
                    seen.add(m)
                    frontier.append(m)
        seen.discard(self.id)
        return seen

    def _stable_slot_keys(self, slots: list[Slot], spacing: float) -> list[Slot]:
        used = set()
        out_keys: dict[str, tuple[float, float]] = {}
        for s in slots:
            best = None
            for k, xy in self.slot_keys.items():
                if k in used:
                    continue
                d = math.dist(xy, (s.x, s.y))
                if d < 0.5 * spacing and (best is None or d < best[1]):
                    best = (k, d)
            if best:
                s.key = best[0]
                used.add(best[0])
            out_keys[s.key] = (s.x, s.y)
        self.slot_keys = out_keys
        return slots

    def _apron(self, t: float, assignment: dict[str, Task]) -> None:
        a = self.apron
        if a is not None:
            f = self.fleet[a["drone"]]
            tel = f.tel
            done = False
            if tel is None or f.lost:
                done = True
            elif a["op"] == "land" and tel["on_ground"]:
                done = True
            elif a["op"] == "takeoff" and not tel["on_ground"] and \
                    math.dist(tel["pos"][:2], self.air.gcs_xy) > self.air.hold_ring_r:
                done = True
            elif t - a["t"] > 120.0:
                done = True
                self.events.append({"t": t, "ev": "apron_timeout", "drone": a["drone"], "op": a["op"]})
            if done:
                self.apron = None
        if self.apron is not None:
            return
        holding = [f for f in self.fleet.values() if f.tel and f.tel["state"] == "HOLDING" and not f.lost]
        if holding:
            f = min(holding, key=lambda f: f.tel["battery_j"])
            self.apron = {"drone": f.name, "op": "land", "t": t}
            return
        ready = [f for f in self.fleet.values() if f.tel and f.tel["on_ground"] and f.tel["state"] == "PAD_READY"
                 and assignment.get(f.name) is not None and assignment[f.name].kind not in ("return",)]
        airborne_near = any(f.tel and not f.tel["on_ground"] and
                            math.dist(f.tel["pos"][:2], self.air.gcs_xy) < self.air.apron_r + self.air.sep * 0.5
                            and f.tel["state"] not in ("HOLDING",)
                            for f in self.fleet.values() if not f.lost)
        if ready and not airborne_near:
            f = min(ready, key=lambda f: f.sysid)
            self.apron = {"drone": f.name, "op": "takeoff", "t": t}

    def _flush(self) -> list[Packet]:
        out, self.outbox = self.outbox, []
        return out

    def take_events(self) -> list[dict]:
        out, self.events = self.events, []
        return out

    def _v_cruise(self) -> float:
        """Cruise speed the drones fly at under the live R_COMM / R_SAFE (07 D36): planning, return
        energy and the tether band use the speed the safety layer will actually allow."""
        lp = self.live.snapshot()
        return horizon_speed(self.v_max, self.a_max, lp["r_comm_m"], lp["r_safe_m"], self.response_tau,
                             self.response_delay)

    def feasibility(self, fleet_size: int) -> dict:
        if self.sc.opt("policy.mode", "frontier") == "conveyor":    # the analyser the drones fly (07 D63, D121)
            from .relay import conveyor_feasibility
            lp = self.live.snapshot()
            return conveyor_feasibility(self.sc, self.m, lp["r_comm_m"], lp["r_safe_m"], lp["t_max_battery_s"],
                                        fleet_size)
        lp = self.live.snapshot()
        band = tether_band_m(self._v_cruise(), self.t_report, self.confirm_time, self.tether_margin)
        return feasibility(self.m.extent_enu, self.m.gcs_pose_enu[:2], lp["r_comm_m"], band,
                           self.relay_frac * lp["r_comm_m"], fleet_size, lp["t_max_battery_s"],
                           self.sc.num("mission.duration_s"), self._v_cruise(), self.sc.num("vehicle.battery_swap_s"))
