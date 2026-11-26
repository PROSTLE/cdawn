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
    mast_z: float = 0.0                            # comms.gcs_antenna_m: the harness GCS's antenna (step 5)
    t_eff_s: float | None = None                   # policy.change_effect_s: T_eff of 07 D99 (None: no GCS rosters)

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
                     sc.num("apron.landing_budget_s"), sc.num("vehicle.battery_swap_s"),
                     sc.num("comms.gcs_antenna_m"), sc.num("policy.change_effect_s"))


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
    sorties: list[tuple[int, float, float]] = field(default_factory=list)   # (sysid, lift-off, touchdown)
    occupied: list[tuple[float, int]] = field(default_factory=list)   # (t, occupied slots) per beacon tick
    doubled: list[tuple[float, int]] = field(default_factory=list)    # (t, slot) with two drones on it


class Harness:
    KEEP_BREACHES = 20

    def __init__(self, world: World, pilots: list[Pilot], seed: int = 1, drop: float = 0.0):
        self.w = world
        self.pilots = {p.sysid: p for p in pilots}
        self.bodies = {p.sysid: Body(p.sysid, np.array([*world.pads[p.sysid], 0.0])) for p in pilots}
        self.rng = random.Random(seed)
        self.seed = seed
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

    def set_tmax(self, t_max_s: float) -> None:
        """A live T_MAX_BATTERY change (S22): every drone sees it at once in its own battery (07 D111)."""
        for p in self.pilots.values():
            if hasattr(p, "on_tmax"):
                p.on_tmax(self.t, t_max_s)

    # ------------------------------------------------------------------ the loop
    def run(self, seconds: float) -> Report:
        end = self.t + seconds
        while self.t < end - 1e-9:
            self._substep()
        return self.rep

    def w_at(self, t: float) -> float:
        """The line's sweep coordinate at t, from the schedule the drones fly (held during the fill, 07 D116)."""
        s = getattr(next(iter(self.pilots.values()), None), "s", None)
        return s.w_at(t) if s is not None else fm.sweep_w(self.w.ch, self.w.inp, t)[0]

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
                self.rep.sorties.append((s, b.airborne_since, t))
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
        wv = self.w_at(t)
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
    gcs: Any = None                             # the harness's GCS, if the protocol has one (step 5)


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
    p = np.array(fm.slot_point(ch, h.w_at(h.t), k))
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
            s0 = getattr(fleet.pilots[0], "s", None)
            c, sl = (s0.phases(s0.clock.last_step(ts + 1e-6)) if s0 is not None
                     else (world.timing.climb_s, world.timing.slide_s))
            h.run_until(ts + c + sl / 2.0)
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
            if fleet.gcs is not None:                   # the GCS silent for 300 s (step 5: it exists now)
                fleet.gcs.silent = True
            v = _at_slot(h, 2)
            if v is not None:
                h.kill(v)
            disturbed = h.t
            h.run(100.0)
            v = _at_slot(h, n - 1)
            if v is not None:
                h.kill(v)
            h.run(max(300.0 - (h.t - disturbed), 0.0))
            if fleet.gcs is not None:
                fleet.gcs.silent = False
            after = 2 * P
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
    p = np.array(fm.slot_point(ch, h.w_at(h.t), k + 0.5))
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


def clock_fleet(world: World, n_drones: int | None = None, seed: int = 1, drop: float | None = None) -> Fleet:
    """Clock slots (cdawn/autonomy/conveyor.py, 07 D92) for the harness: the first n_slots + 6
    vehicles of the manifest, as the old protocol test had; t0 = one take-off after mission start. With
    T_eff in the world, a GCS at the mast hands launch turns over (07 D99, D118; brief B02 step 5)."""
    from ..autonomy.conveyor import ClockPilot, Schedule
    sysids = sorted(world.pads)[: (n_drones or world.ch.n_slots + 6)]
    sched = Schedule.build(world.ch, world.inp, world.timing, world.timing.takeoff_s, sysids,
                           world.descent_mps, world.landing_budget_s, world.swap_s, tuple(world.pads))
    sched.t_eff = world.t_eff_s
    pilots = [ClockPilot(s, world.pads[s], sched, heard_max_age_s=world.beacon_s) for s in sysids]
    fleet = Fleet(pilots, sched.clock.next_step)
    if world.t_eff_s is not None:
        g = HarnessGCS(world, sched, pilots, seed=seed, drop=drop)
        fleet.gcs = g
        fleet.hooks.append(g)
    return fleet


class HarnessGCS:
    """The GCS at the mast, for the protocol harness (brief B02 step 5). Once per beacon tick it hears the
    beacons of the drones within R_COMM of the mast (3D; no relaying), plans the launch turns
    (`conveyor.TurnKeeper`) and sends the roster to the drones within R_COMM. Each delivery, either way,
    is lost with the harness's beacon loss rate (its own random stream, so the drones' beacons are drawn
    as before). What it knows of a drone is only what it heard.

    Fit to fly a turn: heard within `heartbeat_timeout_s` and holding a roster less than T_eff / 2 old; a
    drone it has not heard for that long counts as fit while it is airborne and its schedule puts it out
    of the mast's range (silence there is expected), unfit once it should be in range or it was last
    heard on its pad (the twin GCS's "silent while a route is expected")."""

    def __init__(self, world: World, sched, pilots, seed: int = 1, drop: float | None = None):
        from ..autonomy.conveyor import TurnKeeper
        self.w = world
        self.keeper = TurnKeeper(sched, world.t_eff_s)
        self.pilots = {p.sysid: p for p in pilots}
        self.rng: random.Random | None = None   # drawn from the harness's seed at the first tick
        self.drop = drop                        # None: the harness's own rate
        self.silent = False                     # sends nothing and plans nothing (GCS down)
        self.deaf_to: set[int] = set()          # drones that cannot hear the GCS (they still send)
        self.heard: dict[int, Any] = {}         # sysid -> last beacon heard
        self.heard_t: dict[int, float] = {}
        self.movable: dict[float, set[int]] = {}
        self.sent = 0

    def mast(self) -> np.ndarray:
        x, y = self.w.inp.gcs_xy
        return np.array([x, y, self.w.mast_z])

    def restart(self, t: float) -> None:
        """A GCS restart: everything it knew is gone (hand-overs, who it heard)."""
        self.keeper.restart(t)
        self.heard, self.heard_t, self.movable = {}, {}, {}

    def __call__(self, h: Harness, t: float) -> None:
        if self.rng is None:
            self.rng = random.Random(h.seed * 7919 + 17)
        self.w = h.w                                    # the values in force (a live R_COMM change)
        if self.silent:
            return
        drop = h.drop if self.drop is None else self.drop
        r = self.w.inp.r_comm_m
        m = self.mast()
        for sid, b in h.bodies.items():
            if b.lost or not b.radio or float(np.linalg.norm(b.pos - m)) > r:
                continue
            if drop > 0.0 and self.rng.random() < drop:
                continue
            bc = self.pilots[sid].beacon(t, tuple(float(x) for x in b.pos))
            self.heard[sid], self.heard_t[sid] = bc, t
            if bc.rh is not None and bc.rtag is not None:
                self.movable.setdefault(bc.rtag, set()).add(sid)
        self.keeper.update(t, list(self.pilots), self._fit(t), self.movable)
        msg = self.keeper.message(t)
        if msg is None:
            return
        for sid, b in h.bodies.items():
            if b.lost or not b.radio or sid in self.deaf_to or float(np.linalg.norm(b.pos - m)) > r:
                continue
            if drop > 0.0 and self.rng.random() < drop:
                continue
            self.pilots[sid].hear_roster(t, msg)
            self.sent += 1

    def _fit(self, t: float) -> set[int]:
        out = set()
        r, m = self.w.inp.r_comm_m, self.mast()
        s = self.keeper.s
        for sid, bc in self.heard.items():
            silent = t - self.heard_t[sid] > self.w.heartbeat_timeout_s
            if silent:
                if bc.pos[2] <= 0.0 or bc.entry <= 0:
                    continue                            # silent on its pad: radio off, or gone
                try:
                    where = s.where(t, bc.entry, self.w.pads[sid]).pos
                except Exception:                       # its entry is on a schedule this GCS no longer flies
                    continue
                if float(np.linalg.norm(np.array(where) - m)) <= r:
                    continue                            # silent where a route is expected: lost
            elif bc.pos[2] <= 0.0 and (bc.rh is None or bc.rh < t - self.keeper.t_eff / 2.0):
                continue                                # on its pad and it does not hear the GCS
            out.add(sid)
        return out


# ---------------------------------------------------------------------------------------- step 1 (07 D111)
CHANGE_CASES = ("tmax_drop_fill", "tmax_drop_rotation", "rcomm_100_to_75", "rsafe_20_to_25")
GEOMETRY_CHANGES = {"rcomm_100_to_75": {"r_comm_m": 75.0}, "rsafe_20_to_25": {"r_safe_m": 25.0},
                    # step 5 (07 D99, D118): announced by the GCS in its rosters, one pad drone deaf to the GCS from
                    # just before (it must not launch from the effect step on)
                    "rcomm_100_to_75_gcs": {"r_comm_m": 75.0}, "rsafe_20_to_25_gcs": {"r_safe_m": 25.0}}
TMAX_DROP_TO = 0.75                         # brief B02 step 1: "a drop of T_MAX_BATTERY to 75 %"


@dataclass
class ChangeResult:
    case: str
    drop: float
    seed: int
    passed: bool
    min_pair_m: float
    breach_ticks: int
    first_breach: Breach | None
    changed_at_s: float | None
    t_max_s: float                              # the limit in force after the change
    n_line: int | None                          # slots after the change
    pauses: int                                 # drones that left on pause steps
    tolerated: int                              # sorties launched before the drop whose plan overruns it
    over_limit: list = field(default_factory=list)   # (sysid, start, end, length): over the limit, not tolerated
    longer_than_planned: list = field(default_factory=list)   # tolerated, but longer than the old plan
    longest_sortie_s: float = 0.0
    end_s: float = 0.0
    gap_s: float | None = None                  # geometry change: announcement -> the new line's first launch
    new_line_whole_s: float | None = None       # ... -> the new line whole
    min_pair_old_line_m: float | None = None
    min_pair_new_line_m: float | None = None
    double_launches: list = field(default_factory=list)   # (schedule tag, step, sysids): must be empty (step 5)
    withheld: int = 0                                       # turns not flown on an old roster (D99)


def _doubles(pilots) -> list:
    per: dict = {}
    for p in pilots:
        for (e, tag, _t) in getattr(p, "launches", []):
            per.setdefault((tag, e), []).append(p.sysid)
    return [(tag, e, sids) for (tag, e), sids in per.items() if len(sids) > 1]


def world_with(world: World, **inp_changes) -> World:
    """The same world with new evaluator values (R_COMM, R_SAFE): the analyser's line for them."""
    from dataclasses import replace as _replace
    inp = _replace(world.inp, **inp_changes)
    ch = fm.design(inp)
    return _replace(world, ch=ch, inp=inp, timing=fm.step_timing(ch, inp))


def run_geometry_case(world: World, make_fleet, case: str, drop: float, seed: int, fill_limit_s: float,
                      effect_s: float) -> ChangeResult:
    """R_COMM 100 -> 75 or R_SAFE 20 -> 25 announced mid-rotation to every pilot (07 D111; a pilot that
    misses it is D99's launch rule, step 5). Pass: until the new line's first launch no tick below the old
    R_SAFE + buffer nor below the new R_SAFE; from it, none below the new R_SAFE + buffer."""
    new_world = world_with(world, **GEOMETRY_CHANGES[case])
    fleet = make_fleet(world)
    h = Harness(world, fleet.pilots, seed=seed, drop=drop)
    h.hooks.extend(fleet.hooks)
    P = world.ch.period_s
    if _wait_full(h, fill_limit_s) is None:
        return ChangeResult(case, drop, seed, False, h.rep.min_pair_m, h.rep.breach_ticks, None, None,
                            world.inp.t_max_s, None, 0, 0)
    h.run(P / 3.0)
    t_a = round(h.t, 3)
    sysids = sorted(world.pads)[: len(fleet.pilots)]
    deaf = None
    if case.endswith("_gcs") and fleet.gcs is not None:
        # through the GCS (07 D99): every later roster carries it; the pad drone whose turn comes first after the
        # effect step hears nothing from the GCS from now on
        on_pad = [p for p in fleet.pilots if h.bodies[p.sysid].pos[2] == 0.0 and p.entry is not None]
        if on_pad:
            deaf = min(on_pad, key=lambda p: p.s.takeoff_at(p.entry)).sysid
            fleet.gcs.deaf_to.add(deaf)
        fleet.gcs.keeper.announce(t_a, new_world.inp)
        h.run(world.beacon_s)
    else:
        tag = fleet.pilots[0].s.tag
        for p in fleet.pilots:                          # every pilot hears it at once (step 1's case) ...
            p.on_change(t_a, new_world.inp, effect_s, sysids)
            if hasattr(p, "_changes"):
                p._changes.add((t_a, tag))
        if fleet.gcs is not None:                       # ... and the GCS's rosters carry it (07 D99)
            fleet.gcs.keeper.announce(t_a, new_world.inp)
    succ = fleet.gcs.keeper.s.successor if deaf is not None or case.endswith("_gcs") else fleet.pilots[0].s.successor
    sep_old = min(world.min_sep, new_world.inp.r_safe_m)
    if succ is None:                                    # no line for the new values: the old one unwinds and stops
        h.w = _replace_min_sep(world, sep_old)
        h.run((world.ch.n_slots + 4) * P + world.inp.t_max_s)
        ok = h.rep.breach_ticks == 0 and not h.flying()
        return ChangeResult(case, drop, seed, ok, h.rep.min_pair_m, h.rep.breach_ticks,
                            h.rep.breaches[0] if h.rep.breaches else None, t_a, world.inp.t_max_s, 0, 0, 0, [], [],
                            h.rep.longest_sortie_s, h.t, min_pair_old_line_m=round(h.rep.min_pair_m, 2))
    first = succ.takeoff_at(1)
    rep_old = h.rep
    h.w = _replace_min_sep(world, sep_old)
    h.run_until(first)
    old_min, old_ticks, old_first = h.rep.min_pair_m, h.rep.breach_ticks, (h.rep.breaches[0] if h.rep.breaches else None)
    h.rep = Report()
    h.w = new_world
    h.run((new_world.ch.n_slots + 3) * new_world.ch.period_s + new_world.ch.n_slots * new_world.timing.fill_period_s)
    full = h.full_since(first)
    ticks = old_ticks + h.rep.breach_ticks
    dbl = _doubles(fleet.pilots)
    # with one pad drone deaf to the GCS (the "_gcs" cases) the new line misses its turns, so it may never be whole
    ok = ticks == 0 and not dbl and (full is not None or deaf is not None)
    return ChangeResult(case, drop, seed, ok, min(old_min, h.rep.min_pair_m), ticks,
                        old_first or (h.rep.breaches[0] if h.rep.breaches else None), t_a, world.inp.t_max_s,
                        new_world.ch.n_slots, 0, 0, [], [], max(rep_old.longest_sortie_s, h.rep.longest_sortie_s), h.t,
                        gap_s=round(first - t_a, 1), new_line_whole_s=None if full is None else round(full - t_a, 1),
                        min_pair_old_line_m=round(old_min, 2), min_pair_new_line_m=round(h.rep.min_pair_m, 2),
                        double_launches=dbl, withheld=sum(len(getattr(p, "withheld", [])) for p in fleet.pilots))


def _replace_min_sep(world: World, sep: float) -> World:
    """The world with the breach threshold `sep` (R_SAFE + buffer = sep): the old line while it unwinds."""
    from dataclasses import replace as _replace
    return _replace(world, inp=_replace(world.inp, r_safe_m=sep - world.inp.buffer_m))


def run_change_case(world: World, make_fleet, case: str, drop: float, seed: int, fill_limit_s: float) -> ChangeResult:
    """A live change (brief B02 step 1). The fleet's pilots learn a T_MAX_BATTERY drop all at once
    (`Harness.set_tmax`). Pass: no tick below R_SAFE + buffer; no sortie longer than the limit in force
    when it ended, except a drone launched before the drop whose plan overruns it (the pilots say which:
    `tolerated`), and none of those longer than its plan before the drop (07 D111: at the apron's rate
    a drop during rotation cannot be honoured for them; the drop must not make it worse)."""
    fleet = make_fleet(world)
    h = Harness(world, fleet.pilots, seed=seed, drop=drop)
    h.hooks.extend(fleet.hooks)
    P, n = world.ch.period_s, world.ch.n_slots
    t_new = TMAX_DROP_TO * world.inp.t_max_s
    if case == "tmax_drop_fill":
        s0 = fleet.pilots[0].s
        j = s0.clock.last_step(fleet.next_step(0.0) + 1e-6) + n // 3
        c, sl = s0.phases(j)
        h.run_until(s0.clock.step_time(j) + c + sl / 2.0)       # a third of the way into the fill, mid-slide
    else:
        if _wait_full(h, fill_limit_s) is None:
            return ChangeResult(case, drop, seed, False, h.rep.min_pair_m, h.rep.breach_ticks,
                                h.rep.breaches[0] if h.rep.breaches else None, None, t_new, None, 0, 0)
        h.run(P / 3.0)
    t_c = h.t
    h.set_tmax(t_new)
    s = fleet.pilots[0].s
    ch = s.changes[-1] if s.changes else None
    n2 = ch[4] if ch else None
    x = ch[5] if ch else 0
    h.run((n + x + 4) * P)
    tol = {p.sysid: old for p in fleet.pilots for (_e, old, _new) in getattr(p, "tolerated", [])}
    over, longer = [], []
    for sid, a, b in h.rep.sorties:
        limit = t_new if b > t_c else world.inp.t_max_s
        if b - a <= limit + 1e-6:
            continue
        if sid in tol and a < t_c:
            if b - a > tol[sid] + 1e-6:
                longer.append((sid, round(a, 1), round(b, 1), round(b - a, 1), round(tol[sid], 1)))
        else:
            over.append((sid, round(a, 1), round(b, 1), round(b - a, 1)))
    rep = h.rep
    ok = rep.breach_ticks == 0 and not over and not longer
    return ChangeResult(case, drop, seed, ok, rep.min_pair_m, rep.breach_ticks, rep.breaches[0] if rep.breaches else None,
                        t_c, t_new, n2, x, len(tol), over, longer, rep.longest_sortie_s, h.t)


def run_end_case(world: World, make_fleet, case: str, drop: float, seed: int, fill_limit_s: float) -> ChangeResult:
    """The end rule (brief B02 step 2, 07 D114) on clock slots: the line ends one rotation after it is
    first whole. Pass: no tick below R_SAFE + buffer, every drone on its pad at the end, no sortie longer
    than rotation's (`Chain.sortie_s`)."""
    fleet = make_fleet(world)
    s0 = fleet.pilots[0].s
    t_end = s0.clock.step_time(world.ch.n_slots + 2) + world.ch.period_s / 3.0
    s = s0.with_line_end(t_end)
    for p in fleet.pilots:                              # every drone holds the ended schedule from the start
        p.s = s
        p.entry = s.next_entry(p.sysid, 0.0)
    h = Harness(world, fleet.pilots, seed=seed, drop=drop)
    h.hooks.extend(fleet.hooks)
    h.run_until(s.last_landing_s() + 30.0)
    rep = h.rep
    long = [x for x in rep.sorties if x[2] - x[1] > world.ch.sortie_s + 1e-6]
    ok = rep.breach_ticks == 0 and not h.flying() and not long
    return ChangeResult(case, drop, seed, ok, rep.min_pair_m, rep.breach_ticks, rep.breaches[0] if rep.breaches else None,
                        t_end, world.inp.t_max_s, 0, s.changes[-1][5], 0, long, [], rep.longest_sortie_s, h.t)


# ---------------------------------------------------------------------------------------- step 5 (07 D99, D118)
HANDOVER_CASES = ("h_lost", "h_lost_on_pad", "h_radio_off", "h_deaf", "h_back", "h_gcs_silent_fill",
                  "h_gcs_silent_after_loss", "h_gcs_outage_600s", "h_gcs_restart")


@dataclass
class HandoverResult:
    case: str
    drop: float
    seed: int
    passed: bool
    min_pair_m: float
    breach_ticks: int
    first_breach: Breach | None
    double_launches: list                       # (schedule tag, step, sysids): must be empty
    launches: int
    withheld: int                               # turns a drone did not fly because its roster was too old
    handovers: int                              # changes of a step's owner the GCS made
    disturbed_at_s: float | None
    whole_again_s: float | None                 # disturbance -> the chain whole for two periods running
    turns_unflown: int                          # launch steps after the disturbance on which nobody launched
    turns_after: int                            # launch steps after the disturbance
    end_s: float
    short_s: float = 0.0                        # after the disturbance: time in periods with a slot never held


def _pad_soonest(h: Harness, fleet: Fleet) -> int | None:
    """The drone on its pad whose next turn comes first (losing it costs the most)."""
    best = None
    for p in fleet.pilots:
        b = h.bodies[p.sysid]
        if b.lost or b.pos[2] > 0.0 or p.entry is None:
            continue
        tk = p.s.takeoff_at(p.entry)
        if tk > h.t and (best is None or tk < best[0]):
            best = (tk, p.sysid)
    return None if best is None else best[1]


def run_handover_case(world: World, make_fleet, case: str, drop: float, seed: int, fill_limit_s: float) -> HandoverResult:
    """One case of step 5's gate (brief B02 step 5; 07 D99, D118). Pass: never two launches on one step, and
    no tick below R_SAFE + buffer. Reported: how long the chain is short of a drone, the turns nobody flew."""
    fleet = make_fleet(world)
    g = fleet.gcs
    h = Harness(world, fleet.pilots, seed=seed, drop=drop)
    h.hooks.extend(fleet.hooks)
    P, n = world.ch.period_s, world.ch.n_slots
    k = len(fleet.pilots[0].s.roster.sysids)
    t_eff = world.t_eff_s or 0.0
    disturbed = None
    after = (k + n + 2) * P
    if case == "h_gcs_silent_fill":
        s0 = fleet.pilots[0].s
        h.run_until(s0.clock.step_time(max(1, n // 2)))
        if g is not None:
            g.silent = True
        disturbed = h.t
        after = (n + 4) * P + t_eff
    else:
        _wait_full(h, fill_limit_s)
        _to_rest(h, fleet)
        mid = _at_slot(h, n // 2)
        if case == "h_lost":
            if mid is not None:
                h.kill(mid)
        elif case == "h_lost_on_pad":
            v = _pad_soonest(h, fleet)
            if v is not None:
                h.kill(v)
        elif case == "h_radio_off":
            if mid is not None:
                h.radio_off(mid)
        elif case == "h_deaf":
            if mid is not None and g is not None:
                g.deaf_to.add(mid)
        elif case == "h_back":
            if mid is not None:
                h.radio_off(mid)
                disturbed = h.t
                h.run(n * P + t_eff + 2 * P)            # it lands, the GCS hands its turns over
                h.radio_off(mid, False)                 # back: the GCS hands them back
        elif case == "h_gcs_silent_after_loss":
            if mid is not None:
                h.kill(mid)
                disturbed = h.t
            h.run(2 * world.heartbeat_timeout_s + 2 * world.beacon_s)   # the GCS has seen it and moved its turns
            if g is not None:
                g.silent = True
        elif case.startswith("h_gcs_outage_"):          # h_gcs_outage_<seconds>s: down that long, then back
            if g is not None:
                g.silent = True
            disturbed = h.t
            h.run(float(case[len("h_gcs_outage_"):-1]))
            if g is not None:
                g.silent = False
        elif case == "h_gcs_restart":
            if mid is not None:
                h.kill(mid)
                disturbed = h.t
            h.run(t_eff / 2.0)
            if g is not None:
                g.restart(h.t)
        if disturbed is None:
            disturbed = h.t
    h.run(after)
    end = h.t
    launches = [(tag, e, p.sysid) for p in fleet.pilots for (e, tag, _t) in p.launches]
    per: dict = {}
    for tag, e, sid in launches:
        per.setdefault((tag, e), []).append(sid)
    dbl = [(tag, e, sids) for (tag, e), sids in per.items() if len(sids) > 1]
    s = fleet.pilots[0].s
    while s is not None and s.successor is not None and s.last_entry is not None and \
            s.takeoff_at(s.last_entry) < disturbed:
        s = s.successor
    steps = []
    if s is not None:
        j = s.clock.last_step(disturbed + s.tm.takeoff_s) + 1
        while s.takeoff_at(j) < end - s.tm.takeoff_s and (s.last_entry is None or j <= s.last_entry):
            if s.launches_on(j):
                steps.append(j)
            j += 1
    unflown = sum(1 for j in steps if (s.tag, j) not in per)
    whole = h.full_since(disturbed)
    occ = [(t, c) for t, c in h.rep.occupied if t >= disturbed]
    short, a = 0.0, disturbed
    while occ and a + P <= end + 1e-9:                  # a period with a slot never held is a period short
        if max((c for t, c in occ if a <= t < a + P), default=0) < n:
            short += P
        a += P
    rep = h.rep
    ok = rep.breach_ticks == 0 and not dbl
    return HandoverResult(case, drop, seed, ok, rep.min_pair_m, rep.breach_ticks, rep.breaches[0] if rep.breaches else None,
                          dbl, len(launches), sum(len(p.withheld) for p in fleet.pilots),
                          len(g.keeper.log) if g is not None else 0, disturbed,
                          None if whole is None else round(whole - disturbed, 1), unflown, len(steps), end,
                          round(short, 1))
