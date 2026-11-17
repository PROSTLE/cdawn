"""Conveyor line, on board: clock slots (brief B02 Part 2 step 2; 07 D88 rule 1, D92). Pure functions.

`formation.py` says where slot i is at time t. This module says where one drone must be at time t,
from the GPS clock and its own entry step alone: no message is needed, so no lost message can upset
it (rule 1). It replaces the shared event log of 07 D81 (kept in
`eval_results/b02_worker4_20261117/d81_conveyor.py`).

The clock. Step j (j = 1, 2, ...) happens at `Clock.step_time(j)`: the first `n_slots` steps (the
chain filling, no landings yet) one fill period apart, then one rotation period apart
(`formation.step_timing`, `formation.design`). Both are functions of the live parameters and the
manifest, so every drone computes the same times.

Who launches. Step j belongs to one drone: `Roster.owner(j)`, the manifest's vehicles taken in sysid
order, round robin over the first `fleet_needed` of them. Every drone computes the same owner from the
manifest with no message, so two pad drones can never launch on the same step, also when they hear
neither each other nor the GCS. A drone that is not ready on its turn (still charging, lost, or
stopped) does not launch and the slot stays empty: the hole rides outward (no repair: 07 D89). The
other vehicles are spares; they launch only when a repair rule (brief B02 step 4) gives them a turn.

Where a drone is, for its entry step e (all on the search layer unless said):
  take-off   from step_time(e) - takeoff_s (the launch command): the autopilot arms and lifts it to
             `takeoff_handoff_m` over its pad in `arm_to_air_s` (07 D106; ArduCopter's own take-off,
             no setpoint acts meanwhile), then straight up to the search layer, then to `entry_xy`
             (formation.entry_point), where it arrives at rest by step_time(e) and waits clear of every
             pad and slot;
  entry      when phase 2 of step e is over: straight to slot 1 (the gate), `enter_s`;
  on station step j > e: slot (j - e) -> (j - e + 1), sliding along the chain in phase 2 of step j
             (`formation.slot_point(ch, w, slot + f)`); nobody moves in phase 1;
  exit       at step e + n_slots (it holds the last slot): in phase 1 it climbs straight up to the
             return layer where it is, then flies home on that layer to above its pad, waits there
             until `landing_start_s` after that step (formation.design) and descends;
  on its pad from touchdown; ready again `landing_budget_s + battery_swap_s` after the descent began.

Rule 2 (a message may always make a drone hold) is applied by the caller: `ClockPilot` here, the
agent's safety layer in flight. Rule 3: nothing here moves a drone off its schedule.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from . import formation as fm

PAD, TAKEOFF, WAIT, ENTER, STATION, CLIMB, HOME, DESCEND = range(8)
PHASE_NAME = ("pad", "takeoff", "wait", "enter", "station", "climb", "home", "descend")
AT_M = 0.05                                     # "is there" for a point mass tracking a setpoint (harness)


@dataclass(frozen=True)
class Clock:
    t0: float                   # step 1, mission seconds
    fill_period_s: float
    period_s: float
    n_fill: int                 # steps 1 .. n_fill are fill steps (the chain filling)

    def step_time(self, j: int) -> float:
        if j <= self.n_fill:
            return self.t0 + (j - 1) * self.fill_period_s
        return self.t0 + (self.n_fill - 1) * self.fill_period_s + (j - self.n_fill) * self.period_s

    def last_step(self, t: float) -> int:
        """The latest step j with step_time(j) <= t; 0 before step 1."""
        if t < self.t0:
            return 0
        tf = self.step_time(self.n_fill)
        if t < tf:
            return 1 + int(math.floor((t - self.t0) / self.fill_period_s + 1e-9))
        return self.n_fill + int(math.floor((t - tf) / self.period_s + 1e-9))

    def next_step(self, t: float) -> float:
        return self.step_time(self.last_step(t) + 1)


@dataclass(frozen=True)
class Roster:
    sysids: tuple[int, ...]     # launch order, from the manifest

    def owner(self, j: int) -> int:
        return self.sysids[(j - 1) % len(self.sysids)]

    def turns(self, sysid: int, after: int = 0):
        """The steps after `after` that belong to `sysid`, in order (a generator)."""
        if sysid not in self.sysids:
            return
        k = len(self.sysids)
        i = self.sysids.index(sysid) + 1
        j = i if i > after else i + k * ((after - i) // k + 1)
        while True:
            yield j
            j += k


@dataclass(frozen=True)
class Beacon:
    """The fixed-size conveyor part of a drone's beacon (07 D92): no log, no membership list."""
    sysid: int
    t: float
    pos: tuple[float, float, float]
    vel: tuple[float, float, float]
    entry: int                  # the entry step it flies, 0 if none
    phase: int


@dataclass(frozen=True)
class Setpoint:
    phase: int
    pos: tuple[float, float, float]
    q: float = 0.0              # slot coordinate while on station (1 .. n_slots)


class Schedule:
    """Everything a drone needs to fly the conveyor on the clock. Built from the analyser's chain and
    step timing, the clock origin and the roster; the same on every drone."""

    def __init__(self, ch: fm.Chain, inp: fm.ChainInputs, timing: fm.StepTiming, t0: float,
                 roster: Roster, descent_mps: float, landing_budget_s: float, swap_s: float):
        if not (ch.feasible and timing.ok):
            raise ValueError(ch.reason or timing.reason)
        self.ch, self.inp, self.tm = ch, inp, timing
        self.clock = Clock(t0, timing.fill_period_s, ch.period_s, ch.n_slots)
        self.roster = roster
        self.descent = descent_mps
        self.landing_budget = landing_budget_s
        self.swap = swap_s
        self.zs, self.zr = inp.search_agl_m, inp.return_agl_m
        self._w_t = None
        self._arm = None

    @staticmethod
    def build(ch, inp, timing, t0: float, sysids, descent_mps: float, landing_budget_s: float,
              swap_s: float) -> "Schedule":
        """Roster: the first `fleet_needed` sysids in order (the rest are spares)."""
        ids = tuple(sorted(sysids))[: max(ch.fleet_needed, ch.n_slots + 1)]
        return Schedule(ch, inp, timing, t0, Roster(ids), descent_mps, landing_budget_s, swap_s)

    # ------------------------------------------------------------------ chain points
    def point(self, t: float, q: float) -> tuple[float, float]:
        w = fm.sweep_w(self.ch, self.inp, t)[0]
        return fm.slot_point(self.ch, w, q)

    def slot_q(self, t: float, e: int) -> float | None:
        """Slot coordinate of the drone that entered at step e, or None if it is not on station."""
        c, s, n = self.tm.climb_s, self.tm.slide_s, self.ch.n_slots
        j = self.clock.last_step(t)
        if j < e:
            return None
        k = j - e                                       # steps since its entry: it holds slot k + 1 after them
        if k >= n:
            return None
        if k == 0:
            return 1.0
        f = fm.smoothstep((t - self.clock.step_time(j) - c) / s)
        return float(k) + f

    def ready_at(self, e: int) -> float:
        """When the drone that entered at step e is on its pad and charged again."""
        return self.descent_start(e) + self.landing_budget + self.swap

    def descent_start(self, e: int) -> float:
        return self.clock.step_time(e + self.ch.n_slots) + self.ch.landing_start_s

    def takeoff_at(self, e: int) -> float:
        return self.clock.step_time(e) - self.tm.takeoff_s

    def next_entry(self, sysid: int, ready_t: float, after: int = 0) -> int | None:
        """The first step after `after` that belongs to `sysid` and whose take-off is not before
        `ready_t`."""
        for j in self.roster.turns(sysid, after):
            if self.takeoff_at(j) >= ready_t - 1e-9:
                return j
        return None

    # ------------------------------------------------------------------ where to be
    def where(self, t: float, e: int, pad: tuple[float, float]) -> Setpoint:
        """Where the drone that entered (or will enter) at step e must be at time t. A pure function
        of the clock: before its take-off and after its touchdown it is on its pad."""
        tm, ch, ck, inp = self.tm, self.ch, self.clock, self.inp
        acc, vm = inp.a_max_mps2, inp.v_max_mps
        te = ck.step_time(e)
        t_to = te - tm.takeoff_s
        if t < t_to:
            return Setpoint(PAD, (pad[0], pad[1], 0.0))
        arm, zh = inp.arm_to_air_s, min(inp.takeoff_handoff_m, self.zs)
        if t < t_to + arm:                              # the autopilot's own take-off (07 D106)
            return Setpoint(TAKEOFF, (pad[0], pad[1], zh * (t - t_to) / arm))
        climb_end = t_to + arm + fm.leg_time(self.zs - zh, inp.climb_max_mps, acc)
        if t < climb_end:
            return Setpoint(TAKEOFF, (pad[0], pad[1],
                                      zh + fm.leg_pos(self.zs - zh, inp.climb_max_mps, acc, t - t_to - arm)))
        w_xy = tm.entry_xy
        if t < te:                                      # out to the waiting point (or waiting there)
            return Setpoint(TAKEOFF if t < climb_end + fm.leg_time(math.dist(pad, w_xy), vm, acc) else WAIT,
                            (*_along(pad, w_xy, vm, acc, t - climb_end), self.zs))
        enter_t = te + tm.climb_s + tm.slide_s
        if t < enter_t:
            return Setpoint(WAIT, (w_xy[0], w_xy[1], self.zs))
        if t < enter_t + tm.enter_s:
            return Setpoint(ENTER, (*_along(w_xy, ch.gate_xy, vm, acc, t - enter_t), self.zs))
        q = self.slot_q(t, e)
        if q is not None:
            x, y = self.point(t, q)
            return Setpoint(STATION, (x, y, self.zs), q)
        tl = ck.step_time(e + ch.n_slots)                # the step at which it leaves
        lx, ly = self.point(tl, float(ch.n_slots))
        up = self.zr - self.zs
        if t < tl + tm.climb_s:
            return Setpoint(CLIMB, (lx, ly, self.zs + fm.leg_pos(up, inp.climb_max_mps, acc, t - tl)))
        ds = self.descent_start(e)
        if t < ds:
            return Setpoint(HOME, (*_along((lx, ly), pad, vm, acc, t - tl - tm.climb_s), self.zr))
        z = self.zr - fm.leg_pos(self.zr, self.descent, acc, t - ds)
        if z > 0.0:
            return Setpoint(DESCEND, (pad[0], pad[1], z))
        return Setpoint(PAD, (pad[0], pad[1], 0.0))

    def arrives_home_s(self, e: int, pad: tuple[float, float]) -> float:
        """Arrival over its pad on the return layer, for the drone that entered at step e."""
        tl = self.clock.step_time(e + self.ch.n_slots)
        lx, ly = self.point(tl, float(self.ch.n_slots))
        return tl + self.tm.climb_s + fm.leg_time(math.dist((lx, ly), pad), self.inp.v_max_mps, self.inp.a_max_mps2)


def _along(p0, p1, v: float, a: float, tau: float) -> tuple[float, float]:
    """The point on the straight leg p0 -> p1 reached `tau` s after leaving p0 at rest (formation.leg_pos)."""
    d = math.dist(p0, p1)
    if d <= 0.0:
        return (p0[0], p0[1])
    k = fm.leg_pos(d, v, a, tau) / d
    return (p0[0] + k * (p1[0] - p0[0]), p0[1] + k * (p1[1] - p0[1]))


class ClockPilot:
    """One drone flying the clock schedule (the protocol harness's pilot; the agent uses `Schedule`
    directly). Sends a fixed-size `Beacon` and launches on its own turns only.

    It does not hold on what it hears (07 D93). Attempt 1 of step 2 held whenever a heard drone was
    predicted within R_SAFE + buffer of its next setpoint: with 30 % and 60 % of beacons lost the
    predictions from stale beacons triggered false holds (226 in one fill), the holding drone fell
    behind the clock while the drone behind it kept to it, and pairs closed to 21.7 m. On a chain
    flown by the clock a hold is a move off the schedule, so rule 3 applies to it. Hearing a drone
    closer than R_SAFE + buffer is counted in `alerts` (fresh beacons only, reported positions, no
    prediction); avoidance in flight stays with the safety layer underneath."""

    def __init__(self, sysid: int, pad: tuple[float, float], sched: Schedule, heard_max_age_s: float):
        self.sysid, self.pad, self.s = sysid, pad, sched
        self.max_age = heard_max_age_s
        self.entry: int | None = sched.next_entry(sysid, 0.0)
        self.heard: dict[int, Beacon] = {}
        self.alerts = 0
        self._last_pos = (pad[0], pad[1], 0.0)
        self._sp: Setpoint | None = None

    def _current(self, t: float) -> Setpoint:
        if self.entry is None:
            return Setpoint(PAD, (self.pad[0], self.pad[1], 0.0))
        sp = self.s.where(t, self.entry, self.pad)
        if sp.phase == PAD and t >= self.s.descent_start(self.entry):      # landed: plan the next turn
            last = self.entry
            self.entry = self.s.next_entry(self.sysid, self.s.ready_at(last), after=last)
            return self._current(t) if self.entry is not None else sp
        return sp

    def setpoint(self, t, pos):
        sp = self._current(t)
        self._sp = sp
        return sp.pos

    def beacon(self, t, pos):
        self._last_pos = tuple(pos)
        sp = self._sp or self._current(t)
        dt = 0.5
        nxt = self.s.where(t + dt, self.entry, self.pad).pos if self.entry is not None else sp.pos
        vel = tuple((nxt[i] - sp.pos[i]) / dt for i in range(3))
        return Beacon(self.sysid, t, tuple(pos), vel, self.entry or 0, sp.phase)

    def hear(self, t, b: Beacon):
        self.heard[b.sysid] = b
        if t - b.t <= self.max_age and self._sp is not None and self._sp.phase != PAD:
            if math.dist(b.pos, self._last_pos) < self.s.inp.min_sep_m - fm.TOL_M:
                self.alerts += 1


def schedule_from_scenario(sc, manifest, r_comm_m: float, r_safe_m: float, t_max_s: float,
                           fleet: int | None = None) -> Schedule:
    """The schedule every drone builds on board from what it holds: the scenario, the manifest and the
    evaluator parameters at the start (docs/04). Step 1's take-off is at mission time 0. Parameters
    are fixed for the run (brief B02 steps 1-3; a live change is an open point for step 4)."""
    inp = fm.inputs_from_scenario(sc, manifest, r_comm_m, r_safe_m, t_max_s, fleet)
    ch = fm.design(inp)
    tm = fm.step_timing(ch, inp)
    sysids = [v.sysid for v in manifest.vehicles]
    return Schedule.build(ch, inp, tm, tm.takeoff_s, sysids, sc.num("vehicle.descent_max_mps"),
                          sc.num("apron.landing_budget_s"), sc.num("vehicle.battery_swap_s"))
