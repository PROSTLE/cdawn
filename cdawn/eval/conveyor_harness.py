"""Protocol harness for the conveyor line, in metres (brief B02 Part 2, gate item 2; 07 D88).

The harness owns the physics; a protocol under test owns only what a drone would have on board. Each
drone is a `Pilot`: at every substep it is told the GPS time and its own position (own telemetry) and
returns the point it wants to be at; at every beacon interval it sends a payload, and it hears the
payloads of the drones within `R_COMM` (3D distance) that got through. Nothing else reaches it: no
GCS, no truth, no other drone's state.

Physics: a point mass that moves straight toward its setpoint at up to `vehicle.v_max_mps`
horizontally and `vehicle.climb_max_mps` / `vehicle.descent_max_mps` vertically. No dead time, no
acceleration limit: this harness tests the protocol and the geometry, not the airframe (the twin
does that, step 3). A drone is flying when it is above the ground; on its pad at height 0 it is not.

What is measured, at every substep (`mission.sim_dt_s`), over every pair of flying drones that are not
lost: the closest 3D distance (gate item 2: at least `R_SAFE + policy.separation_buffer_m`). Breaches
are counted per substep and kept with the pair, the time and where both were, so a failure can be
traced. Also: the longest airborne time per sortie, how many slots are occupied over time (for the
"hole refilled" report), and two drones near the same slot point after the chain has settled.

Disturbances: `kill(sysid)` removes a drone (lost: it neither flies nor sends); `radio_off(sysid)`
leaves it flying with nothing sent or received. Beacon loss: each delivery is dropped independently
with probability `drop`.

Every value comes from the scenario, the live parameters and `formation` (docs/04).
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass, field
from typing import Any, Protocol

import numpy as np

from ..autonomy import formation as fm


class Pilot(Protocol):
    sysid: int

    def setpoint(self, t: float, pos: tuple[float, float, float]) -> tuple[float, float, float]: ...

    def beacon(self, t: float, pos: tuple[float, float, float]) -> Any: ...

    def hear(self, t: float, payload: Any) -> None: ...


@dataclass
class World:
    """The fixed parameters of one harness run (from the scenario, the manifest and the analyser)."""
    ch: fm.Chain
    inp: fm.ChainInputs
    timing: fm.StepTiming
    pads: dict[int, tuple[float, float]]           # sysid -> pad (manifest)
    dt_s: float                                    # mission.sim_dt_s
    beacon_s: float                                # 1 / comms.telemetry_hz
    descent_mps: float                             # vehicle.descent_max_mps
    heartbeat_timeout_s: float                     # health.heartbeat_timeout_s
    landing_budget_s: float                        # apron.landing_budget_s
    swap_s: float                                  # vehicle.battery_swap_s

    @property
    def min_sep(self) -> float:
        return self.inp.min_sep_m

    @staticmethod
    def build(sc, manifest, r_comm_m: float, r_safe_m: float, t_max_s: float) -> "World":
        inp = fm.inputs_from_scenario(sc, manifest, r_comm_m, r_safe_m, t_max_s)
        ch = fm.design(inp)
        timing = fm.step_timing(ch, inp)
        pads = {v.sysid: (v.spawn_enu[0], v.spawn_enu[1]) for v in manifest.vehicles}
        return World(ch, inp, timing, pads, sc.num("mission.sim_dt_s"), 1.0 / sc.num("comms.telemetry_hz"),
                     sc.num("vehicle.descent_max_mps"), sc.num("health.heartbeat_timeout_s"),
                     sc.num("apron.landing_budget_s"), sc.num("vehicle.battery_swap_s"))


@dataclass
class Breach:
    t: float
    a: int
    b: int
    d: float
    pa: tuple[float, float, float]
    pb: tuple[float, float, float]


@dataclass
class Body:
    sysid: int
    pos: np.ndarray
    lost: bool = False
    radio: bool = True
    airborne_since: float | None = None


@dataclass
class Report:
    min_pair_m: float = math.inf
    min_pair_at: tuple = ()
    breach_ticks: int = 0
    breaches: list[Breach] = field(default_factory=list)   # first few, for tracing
    longest_sortie_s: float = 0.0
    occupied: list[tuple[float, int]] = field(default_factory=list)   # (t, occupied slots) per beacon tick
    doubled: list[tuple[float, int]] = field(default_factory=list)    # (t, slot) with two drones on it


class Harness:
    KEEP_BREACHES = 20

    def __init__(self, world: World, pilots: list[Pilot], seed: int = 1, drop: float = 0.0):
        self.w = world
        self.pilots = {p.sysid: p for p in pilots}
        self.bodies = {p.sysid: Body(p.sysid, np.array([*world.pads[p.sysid], 0.0])) for p in pilots}
        self.rng = random.Random(seed)
        self.drop = float(drop)
        self.t = 0.0
        self.next_beacon = 0.0
        self.rep = Report()
        self.hooks: list = []                       # called once per beacon tick, after delivery (test scaffolding)
        self._search_z = world.inp.search_agl_m

    # ------------------------------------------------------------------ disturbances
    def kill(self, sysid: int) -> None:
        self.bodies[sysid].lost = True

    def radio_off(self, sysid: int, off: bool = True) -> None:
        self.bodies[sysid].radio = not off

    # ------------------------------------------------------------------ the loop
    def run(self, seconds: float) -> Report:
        end = self.t + seconds
        while self.t < end - 1e-9:
            self._substep()
        return self.rep

    def run_until(self, t: float) -> Report:
        return self.run(max(t - self.t, 0.0))

    def _substep(self) -> None:
        w = self.w
        dt = w.dt_s
        t = self.t = round(self.t + dt, 9)
        for s, b in self.bodies.items():
            if b.lost:
                continue
            sp = self.pilots[s].setpoint(t, (float(b.pos[0]), float(b.pos[1]), float(b.pos[2])))
            d = np.array(sp, float) - b.pos
            h = math.hypot(d[0], d[1])
            hmax = w.inp.v_max_mps * dt
            if h > hmax:
                d[0], d[1] = d[0] * hmax / h, d[1] * hmax / h
            vmax = (w.inp.climb_max_mps if d[2] > 0 else w.descent_mps) * dt
            d[2] = max(-vmax, min(vmax, d[2]))
            b.pos = b.pos + d
            if b.pos[2] < 1e-9:
                b.pos[2] = 0.0
            flying = b.pos[2] > 0.0
            if flying and b.airborne_since is None:
                b.airborne_since = t
            elif not flying and b.airborne_since is not None:
                self.rep.longest_sortie_s = max(self.rep.longest_sortie_s, t - b.airborne_since)
                b.airborne_since = None
        self._measure(t)
        if t >= self.next_beacon - 1e-9:
            self.next_beacon += w.beacon_s
            self._beacons(t)
            for hook in self.hooks:
                hook(self, t)
            self._occupancy(t)

    def flying(self) -> list[Body]:
        return [b for b in self.bodies.values() if not b.lost and b.pos[2] > 0.0]

    def _measure(self, t: float) -> None:
        fl = self.flying()
        for b in fl:
            if b.airborne_since is not None:
                self.rep.longest_sortie_s = max(self.rep.longest_sortie_s, t - b.airborne_since)
        if len(fl) < 2:
            return
        p = np.array([b.pos for b in fl])
        d = np.linalg.norm(p[:, None, :] - p[None, :, :], axis=-1)
        np.fill_diagonal(d, np.inf)
        i, j = np.unravel_index(int(np.argmin(d)), d.shape)
        if d[i, j] < self.rep.min_pair_m:
            self.rep.min_pair_m = float(d[i, j])
            self.rep.min_pair_at = (round(t, 2), fl[i].sysid, fl[j].sysid, tuple(np.round(p[i], 1)),
                                    tuple(np.round(p[j], 1)))
        if d[i, j] < self.w.min_sep - fm.TOL_M:
            self.rep.breach_ticks += 1
            if len(self.rep.breaches) < self.KEEP_BREACHES:
                self.rep.breaches.append(Breach(round(t, 2), fl[i].sysid, fl[j].sysid, float(d[i, j]),
                                                tuple(np.round(p[i], 1)), tuple(np.round(p[j], 1))))

    def _beacons(self, t: float) -> None:
        r = self.w.inp.r_comm_m
        live = [b for b in self.bodies.values() if not b.lost and b.radio]
        out = {b.sysid: self.pilots[b.sysid].beacon(t, tuple(float(x) for x in b.pos)) for b in live}
        for s in live:
            if out[s.sysid] is None:
                continue
            for rcv in live:
                if rcv is s or np.linalg.norm(rcv.pos - s.pos) > r:
                    continue
                if self.drop > 0.0 and self.rng.random() < self.drop:
                    continue
                self.pilots[rcv.sysid].hear(t, out[s.sysid])

    def _occupancy(self, t: float) -> None:
        """Slots with a drone on them (within 1 m, at the search height), and slots with two."""
        ch = self.w.ch
        wv = fm.sweep_w(ch, self.w.inp, t)[0]
        slots = np.array(fm.slots_at(ch, wv))
        fl = [b for b in self.flying() if abs(b.pos[2] - self._search_z) < 0.5]
        if not fl or not len(slots):
            self.rep.occupied.append((t, 0))
            return
        p = np.array([b.pos[:2] for b in fl])
        d = np.linalg.norm(p[:, None, :] - slots[None, :, :], axis=-1)
        near = d <= 1.0
        count = near.sum(axis=0)
        self.rep.occupied.append((t, int((count > 0).sum())))
        for k in np.flatnonzero(count > 1):
            self.rep.doubled.append((t, int(k) + 1))

    # ------------------------------------------------------------------ helpers for reports
    def full_since(self, t0: float) -> float | None:
        """First time at or after `t0` from which the chain is whole for two periods running, or None.
        "Whole in a period" means every slot held at some tick of it: drones are between slot points
        while they slide, but every period has a rest interval after its step, and a hole lasts a whole
        period, so the largest occupancy over any window one period long is the number of slots exactly
        when there is no hole. Resolution: a quarter period."""
        n, P = self.w.ch.n_slots, self.w.ch.period_s
        occ = [(t, k) for t, k in self.rep.occupied if t >= t0]
        if not occ:
            return None
        end = occ[-1][0]

        def whole(a: float) -> bool:
            return max((k for t, k in occ if a <= t < a + P), default=0) >= n
        t = t0
        while t + 2.0 * P <= end + 1e-9:
            if whole(t) and whole(t + P):
                return t
            t += P / 4.0
        return None


def drone_pair_kind(world: World, pa, pb) -> str:
    """Where a breach happened: on the chain (both at the search height away from the apron), on
    the return layer, or at the apron (one of them within one separation of a pad horizontally)."""
    pads = np.array(list(world.pads.values()))
    near_apron = any(float(np.linalg.norm(pads - np.array(p[:2]), axis=-1).min()) < world.min_sep * 2
                     for p in (pa, pb))
    if near_apron:
        return "apron"
    z = world.inp.search_agl_m
    if abs(pa[2] - z) < 0.5 and abs(pb[2] - z) < 0.5:
        return "chain"
    return "layer change / return"


# ---------------------------------------------------------------------------------------- gate item 2
LOSS_RATES = (0.0, 0.3, 0.6, 1.0)          # brief B02 gate item 2 (07 D88)
LOSSY_SEEDS = (1, 2, 3, 4, 5)              # "at least five seeds per lossy case"
SETTLED_CHECK_RATES = (0.0, 0.3)           # "after the chain has settled, at 0 % and 30 %: no slot holds two"


@dataclass
class Fleet:
    """What a protocol under test hands the case driver: its pilots, any per-tick scaffolding, and
    its step clock (the case driver times "during a step" from it)."""
    pilots: list
    next_step: Any                              # t -> the first step time after t
    hooks: list = field(default_factory=list)


@dataclass
class CaseResult:
    case: str
    drop: float
    seed: int
    passed: bool
    min_pair_m: float
    breach_ticks: int
    first_breach: Breach | None
    breach_kind: str
    longest_sortie_s: float
    doubled_after_settling: int
    full_at_s: float | None                     # when the chain was first whole
    disturbed_at_s: float | None
    whole_again_s: float | None                 # seconds from the disturbance until the chain was whole again
    end_s: float
    alerts: int = 0                             # pilots' count of drones heard closer than R_SAFE + buffer


def cases(n_slots: int) -> list[str]:
    return (["fill", "rotations"] + [f"lost_slot_{k}" for k in range(1, n_slots + 1)]
            + ["lost_during_step", "two_lost_adjacent", "two_lost_apart", "radio_off", "radio_off_on_pad",
               "no_gcs_300s"])


def _at_slot(h: Harness, k: int) -> int | None:
    """The drone flying nearest to slot k now, from its true position (the case driver may look)."""
    ch, inp = h.w.ch, h.w.inp
    p = np.array(fm.slot_point(ch, fm.sweep_w(ch, inp, h.t)[0], k))
    fl = [b for b in h.flying() if abs(b.pos[2] - inp.search_agl_m) < 0.5]
    if not fl:
        return None
    d = [float(np.linalg.norm(b.pos[:2] - p)) for b in fl]
    i = int(np.argmin(d))
    return fl[i].sysid if d[i] < h.w.min_sep / 2.0 else None


def _wait_full(h: Harness, limit_s: float) -> float | None:
    n = h.w.ch.n_slots
    while h.t < limit_s:
        h.run(h.w.beacon_s)
        if h.rep.occupied and h.rep.occupied[-1][1] == n:
            return h.t
    return None


def run_case(world: World, make_fleet, case: str, drop: float, seed: int, fill_limit_s: float) -> CaseResult:
    """One case of gate item 2. `make_fleet(world)` -> Fleet."""
    fleet = make_fleet(world)
    h = Harness(world, fleet.pilots, seed=seed, drop=drop)
    h.hooks.extend(fleet.hooks)
    P, n = world.ch.period_s, world.ch.n_slots
    full = _wait_full(h, fill_limit_s)
    disturbed = None
    after = 3 * P                                       # what is flown after the disturbance
    if full is not None:
        if case == "fill":
            after = P
        elif case == "rotations":
            after = 3 * P
        elif case.startswith("lost_slot_"):
            k = int(case.rsplit("_", 1)[1])
            _to_rest(h, fleet)
            v = _at_slot(h, k)
            if v is not None:
                h.kill(v)
                disturbed = h.t
            after = (n - k + 3) * P                     # long enough for the hole to ride out
        elif case == "lost_during_step":
            ts = fleet.next_step(h.t)
            h.run_until(ts + world.timing.climb_s + world.timing.slide_s / 2.0)
            v = _at_slot_moving(h, n // 2)
            if v is not None:
                h.kill(v)
                disturbed = h.t
            after = (n // 2 + 3) * P
        elif case in ("two_lost_adjacent", "two_lost_apart"):
            _to_rest(h, fleet)
            ks = (n // 2, n // 2 + 1) if case == "two_lost_adjacent" else (3, n - 2)
            vs = [_at_slot(h, k) for k in ks]
            for v in vs:
                if v is not None:
                    h.kill(v)
            disturbed = h.t
            after = (n - min(ks) + 3) * P
        elif case == "radio_off":
            _to_rest(h, fleet)
            v = _at_slot(h, n // 2)
            if v is not None:
                h.radio_off(v)
                disturbed = h.t
            after = (n + 3) * P                         # it leaves, lands, and may fly again with its radio off
        elif case == "radio_off_on_pad":
            on_pad = [b for b in h.bodies.values() if not b.lost and b.pos[2] == 0.0]
            for b in on_pad:                            # every drone on the apron: whoever launches next is deaf
                h.radio_off(b.sysid)
            disturbed = h.t
            after = 4 * P
        elif case == "no_gcs_300s":
            v = _at_slot(h, 2)
            if v is not None:
                h.kill(v)
            disturbed = h.t
            h.run(100.0)
            v = _at_slot(h, n - 1)
            if v is not None:
                h.kill(v)
            after = max(300.0 - (h.t - disturbed), 0.0) + 2 * P
    h.run(after)
    end = h.t
    whole = h.full_since(disturbed) if disturbed is not None else None
    doubled = sum(1 for t, _ in h.rep.doubled if t >= end - P) if full is not None else 0
    rep = h.rep
    ok = (full is not None and rep.breach_ticks == 0
          and (drop not in SETTLED_CHECK_RATES or doubled == 0))
    fb = rep.breaches[0] if rep.breaches else None
    return CaseResult(case, drop, seed, ok, rep.min_pair_m, rep.breach_ticks, fb,
                      drone_pair_kind(world, fb.pa, fb.pb) if fb else "", rep.longest_sortie_s, doubled,
                      full, disturbed, None if whole is None or disturbed is None else whole - disturbed, end,
                      sum(getattr(p, "alerts", 0) for p in fleet.pilots))


def _to_rest(h: Harness, fleet: Fleet) -> None:
    """On to the rest interval after the next step (its slide and the entry over, every drone on a slot
    point, the entrant at the gate), so the
    drone "at slot k" is found by its position (a drone climbing out of the last slot is not on one)."""
    tm = h.w.timing
    h.run_until(fleet.next_step(h.t) + tm.climb_s + tm.slide_s + tm.enter_s + 2.0)


def _at_slot_moving(h: Harness, k: int) -> int | None:
    """During a step: the drone between slots k and k + 1 (nearest to slot k + 0.5)."""
    ch, inp = h.w.ch, h.w.inp
    p = np.array(fm.slot_point(ch, fm.sweep_w(ch, inp, h.t)[0], k + 0.5))
    fl = [b for b in h.flying() if abs(b.pos[2] - inp.search_agl_m) < 0.5]
    if not fl:
        return None
    d = [float(np.linalg.norm(b.pos[:2] - p)) for b in fl]
    i = int(np.argmin(d))
    return fl[i].sysid if d[i] < h.w.min_sep else None


def matrix(n_slots: int, rates=LOSS_RATES, seeds=LOSSY_SEEDS) -> list[tuple[str, float, int]]:
    """Every (case, loss rate, seed) of gate item 2: one seed at 0 % loss, five at every other rate."""
    out = []
    for c in cases(n_slots):
        for r in rates:
            for s in ((1,) if r == 0.0 else seeds):
                out.append((c, r, s))
    return out


def clock_fleet(world: World, n_drones: int | None = None) -> Fleet:
    """Clock slots (cdawn/autonomy/conveyor.py, 07 D92) for the harness: the first n_slots + 6
    vehicles of the manifest, as the old protocol test had; t0 = one take-off after mission start."""
    from ..autonomy.conveyor import ClockPilot, Schedule
    sysids = sorted(world.pads)[: (n_drones or world.ch.n_slots + 6)]
    sched = Schedule.build(world.ch, world.inp, world.timing, world.timing.takeoff_s, sysids,
                           world.descent_mps, world.landing_budget_s, world.swap_s)
    pilots = [ClockPilot(s, world.pads[s], sched, heard_max_age_s=world.beacon_s) for s in sysids]
    return Fleet(pilots, sched.clock.next_step)
