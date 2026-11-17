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
  entry      `enter_lead_s` before phase 2 of step e is over (07 D115: it follows the gate drone in, so the
             chain keeps a route to the mast): straight to slot 1 (the gate), `enter_s`, then it holds it;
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
from dataclasses import dataclass, replace

from . import formation as fm

PAD, TAKEOFF, WAIT, ENTER, STATION, CLIMB, HOME, DESCEND = range(8)
PHASE_NAME = ("pad", "takeoff", "wait", "enter", "station", "climb", "home", "descend")
AT_M = 0.05                                     # "is there" for a point mass tracking a setpoint (harness)
ENTER_W_DT_S = 1.0                              # `enter_start` samples the sweep through phase 2 this often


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
        # live changes (brief B02 fifth session, step 1; 07 D111). `line`: (from step, slots in force);
        # `pause_exit`: pause step -> the entry that leaves at it (no slide, no launch on a pause step);
        # `last_entry`: no launch after it (a change that needs a new schedule); `changes`: a log
        self.line: tuple[tuple[int, int], ...] = ((1, ch.n_slots),)
        self.pause_exit: dict[int, int] = {}
        self.exit_by_entry: dict[int, int] = {}
        self.last_entry: int | None = None
        self.successor: "Schedule | None" = None
        self.changes: tuple = ()
        self._exit: dict[int, int] = {}
        self._enter: dict[int, float] = {}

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

    # ------------------------------------------------------------------ steps, slides and exits
    def n_line(self, j: int) -> int:
        """Slots in force at step j (the line is shortened by a live drop of T_MAX_BATTERY)."""
        n = self.line[0][1]
        for j0, k in self.line:
            if j0 <= j:
                n = k
        return n

    def is_pause(self, j: int) -> bool:
        return j in self.pause_exit

    def slides(self, e: int, j: int) -> int:
        """Steps after step e up to step j at which the chain slid (every step but a pause step)."""
        return (j - e) - sum(1 for p in self.pause_exit if e < p <= j)

    def exit_step(self, e: int) -> int:
        """The step at whose phase 1 the drone that entered at step e climbs out of the line: its
        pause step, or the first slide step that would carry it beyond the line in force. With no
        change: e + n_slots."""
        if e in self._exit:
            return self._exit[e]
        if e in self.exit_by_entry:
            j = self.exit_by_entry[e]
        else:
            j = e + 1
            while self.is_pause(j) or 1 + self.slides(e, j) <= self.n_line(j):
                j += 1
        self._exit[e] = j
        return j

    def exit_q(self, e: int) -> float:
        """The slot it climbs out of."""
        return float(1 + self.slides(e, self.exit_step(e) - 1))

    def slot_q(self, t: float, e: int) -> float | None:
        """Slot coordinate of the drone that entered at step e, or None if it is not on station."""
        c, s = self.tm.climb_s, self.tm.slide_s
        j = self.clock.last_step(t)
        if j < e or j >= self.exit_step(e):
            return None
        k = self.slides(e, j)                           # slides since its entry: it holds slot k + 1 after them
        if k == 0:
            return 1.0
        if self.is_pause(j):
            return float(k + 1)
        f = fm.smoothstep((t - self.clock.step_time(j) - c) / s)
        return float(k) + f

    def ready_at(self, e: int) -> float:
        """When the drone that entered at step e is on its pad and charged again."""
        return self.descent_start(e) + self.landing_budget + self.swap

    def descent_start(self, e: int) -> float:
        return self.clock.step_time(self.exit_step(e)) + self.ch.landing_start_s

    def enter_start(self, e: int) -> float:
        """When the entrant of step e leaves its waiting point for the gate (07 D115): before phase 2 of its
        step ends by the smallest of `formation.entry_lead`'s leads over the sweep positions the line
        passes through in that phase (one sample beyond each end), and at the gate `enter_s` later; it
        then holds slot 1. A function of the clock: every drone computes the same time."""
        if e in self._enter:
            return self._enter[e]
        tm, ch = self.tm, self.ch
        p2 = self.clock.step_time(e) + tm.climb_s
        end = p2 + tm.slide_s
        lead = tm.enter_lead_s
        if tm.enter_lead_w and ch.w_hi > ch.w_lo:
            n = len(tm.enter_lead_w)
            k = max(2, int(math.ceil(tm.slide_s / ENTER_W_DT_S)))
            wv = [fm.sweep_w(ch, self.inp, p2 + tm.slide_s * i / k)[0] for i in range(k + 1)]
            pos = [(x - ch.w_lo) / (ch.w_hi - ch.w_lo) * (n - 1) for x in wv]
            lo, hi = max(0, int(math.floor(min(pos))) - 1), min(n - 1, int(math.ceil(max(pos))) + 1)
            lead = min(tm.enter_lead_w[lo:hi + 1])
        self._enter[e] = end - lead
        return self._enter[e]

    def takeoff_at(self, e: int) -> float:
        return self.clock.step_time(e) - self.tm.takeoff_s

    def sortie_s(self, e: int) -> float:
        """Planned sortie of the drone that entered at step e: launch command to the end of its landing
        budget (as `formation.design`'s `sortie_s`)."""
        return self.descent_start(e) + self.landing_budget - self.takeoff_at(e)

    def launches_on(self, j: int) -> bool:
        return not self.is_pause(j) and (self.last_entry is None or j <= self.last_entry)

    def next_entry(self, sysid: int, ready_t: float, after: int = 0) -> int | None:
        """The first step after `after` that belongs to `sysid`, on which anyone launches, and whose
        take-off is not before `ready_t`. None after this schedule's last entry."""
        for j in self.roster.turns(sysid, after):
            if self.last_entry is not None and j > self.last_entry:
                return None
            if self.launches_on(j) and self.takeoff_at(j) >= ready_t - 1e-9:
                return j
        return None

    # ------------------------------------------------------------------ live changes (step 1, 07 D111)
    def effect_step(self, t: float) -> int:
        """The first step whose take-off is at or after t: every launch before t belongs to an earlier
        step, which goes on as planned."""
        return self.clock.last_step(t + self.tm.takeoff_s - 1e-9) + 1

    def with_tmax(self, t_c: float, t_max_s: float) -> "Schedule":
        """T_MAX_BATTERY fell to `t_max_s` at `t_c` (every drone sees it at once in its own battery
        capacity, 07 D111). Same clock period, same geometry; from the effect step J the line is the
        longest n' whose planned sortie fits `t_max_s - landing_reserve_s`. Drones then beyond slot n'
        leave one per step from the outermost, on pause steps J, J+1, ... (no slide, no launch: each
        takes that step's landing window); the rest go on and leave at slot n'.

        A drone launched before the drop may not fit the new limit, and at the apron's rate nothing can
        make all of them fit: with one landing per period and the line sized to the apron, the drone in
        slot s has flown about (s - 1) periods and can leave at the earliest after the drones outboard of
        it, so whatever the order it lands about when the old plan had it. Oldest first (outermost
        first) is earliest-deadline-first and gives the smallest worst overrun; no planned sortie gets
        longer than the old plan made it (`overruns`). A rise changes nothing."""
        if t_max_s >= self.inp.t_max_s - 1e-6:
            return self
        J = self.effect_step(t_c)
        limit = t_max_s - self.inp.landing_reserve_s + 1e-6
        P, ls, L, T = self.ch.period_s, self.ch.landing_start_s, self.landing_budget, self.tm.takeoff_s
        airborne = [e for e in range(max(1, J - 4 * self.ch.n_slots - 4), J) if self.exit_step(e) >= J
                    and (self.last_entry is None or e <= self.last_entry)]
        n2 = next((k for k in range(self.n_line(J), 0, -1) if T + k * P + ls + L <= limit), 0)
        return self._replan(J, n2, airborne, t_c, t_max_s)

    def with_line_end(self, t_end: float) -> "Schedule":
        """The end rule (brief B02 step 2, "End"; 07 D114): from the first step at or after `t_end` nobody
        launches and the line shortens to nothing, one drone a step from the far end on pause steps (no
        slide, no launch, each takes that step's landing window). The drones nearest the mast stay longest,
        so the route to the mast lasts as long as anyone is on the line; and each drone leaves at the same
        step as rotation would have taken it out (it is outboard of every drone still there), so no
        sortie gets longer. A pure function of the clock: every drone holds the same end."""
        J = self.clock.last_step(t_end - 1e-9) + 1
        airborne = [e for e in range(max(1, J - 4 * self.ch.n_slots - 4), J) if self.exit_step(e) >= J
                    and (self.last_entry is None or e <= self.last_entry)]
        new = self._replan(J, 0, airborne, t_end, self.inp.t_max_s, kind="end")
        new.last_entry = J - 1 if self.last_entry is None else min(self.last_entry, J - 1)
        return new

    def last_landing_s(self) -> float | None:
        """When the last drone of this schedule is down (its landing budget over), if it has a last entry."""
        if self.last_entry is None:
            return None
        lo = max(1, self.last_entry - 4 * self.ch.n_slots - 4)
        return max(self.descent_start(e) + self.landing_budget for e in range(lo, self.last_entry + 1))

    def shifted(self, dt: float) -> "Schedule":
        """The same schedule with its clock moved by `dt` (the `uavsim` runner counts mission time from
        `t_start`): steps, pauses, the line and the last entry are by step number and carry over."""
        new = object.__new__(Schedule)
        new.__dict__.update(self.__dict__)
        ck = self.clock
        new.clock = Clock(ck.t0 + dt, ck.fill_period_s, ck.period_s, ck.n_fill)
        new._exit = {}
        new._enter = {}
        return new

    def with_change(self, t_a: float, inp: fm.ChainInputs, effect_s: float, sysids,
                    pads: dict | None = None) -> "Schedule":
        """R_COMM or R_SAFE changed; the GCS first sent the new values at `t_a` (07 D111). The line's
        geometry changes with them, so the two lines must not fly at once. From the first step whose
        take-off is at least `effect_s` after `t_a` (J) nobody launches on this schedule; the drones in
        the air need no message: they fly this schedule to its end, the line unwinding from the far end
        at its own clock, so one that never heard the change does exactly what the others do. The new
        line (`formation.design` for the new values, with its own clock and roster) has its first launch
        when this one's last landing budget is over. Returns this schedule with `last_entry` and
        `successor` set; a pad drone takes its next turn on the successor. A pad drone that missed the
        change must not launch after J: that is D99's launch rule (B02 step 5)."""
        J = self.effect_step(t_a + effect_s)
        old = object.__new__(Schedule)
        old.__dict__.update(self.__dict__)
        old._exit = {}
        old._enter = {}
        old.last_entry = J - 1 if self.last_entry is None else min(self.last_entry, J - 1)
        last = old.last_entry
        free = max(old.descent_start(e) + old.landing_budget for e in range(max(1, last - 4 * self.ch.n_slots), last + 1)) \
            if last >= 1 else t_a + effect_s
        ch = fm.design(inp)
        tm = fm.step_timing(ch, inp)
        try:
            old.successor = Schedule.build(ch, inp, tm, max(free, t_a + effect_s) + tm.takeoff_s, sysids,
                                           self.descent, self.landing_budget, self.swap)
        except ValueError as err:                      # no line for the new values: the old one unwinds, nobody relaunches
            old.successor = None
            old.changes = self.changes + (("geometry", round(t_a, 3), inp.r_comm_m, inp.r_safe_m, J, None, str(err)),)
            return old
        old.changes = self.changes + (("geometry", round(t_a, 3), inp.r_comm_m, inp.r_safe_m, J,
                                       round(old.successor.clock.t0, 2)),)
        return old

    def overruns(self, e: int) -> bool:
        """Its planned sortie passes the limit in force (only a drone launched before a drop can)."""
        return self.sortie_s(e) > self.inp.t_max_s - self.inp.landing_reserve_s + 1e-6

    def _replan(self, J: int, n2: int, airborne: list[int], t_c: float, t_max_s: float,
                kind: str = "t_max") -> "Schedule":
        new = object.__new__(Schedule)
        new.__dict__.update(self.__dict__)
        new.inp = replace(self.inp, t_max_s=t_max_s)
        new.line = tuple((j0, k) for j0, k in self.line if j0 < J) + ((J, n2),)
        slot_at = {e: 1 + self.slides(e, J - 1) for e in airborne}
        excess = sorted((e for e in airborne if slot_at[e] > n2), key=lambda e: -slot_at[e])
        new.pause_exit = {p: e for p, e in self.pause_exit.items() if p < J}
        for i, e in enumerate(excess):
            new.pause_exit[J + i] = e
        new.exit_by_entry = {e: p for p, e in new.pause_exit.items()}
        ck = self.clock                                 # steps before J keep their times; from J on, one period apart
        new.clock = Clock(ck.t0, ck.fill_period_s, ck.period_s, min(ck.n_fill, max(n2, J - 1)))
        new._exit = {}
        new._enter = {}
        new.changes = self.changes + ((kind, round(t_c, 3), t_max_s, J, n2, len(excess)),)
        return new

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
        enter_t = self.enter_start(e)
        if t < enter_t:
            return Setpoint(WAIT, (w_xy[0], w_xy[1], self.zs))
        if t < enter_t + tm.enter_s:
            return Setpoint(ENTER, (*_along(w_xy, ch.gate_xy, vm, acc, t - enter_t), self.zs))
        q = self.slot_q(t, e)
        if q is not None:
            x, y = self.point(t, q)
            return Setpoint(STATION, (x, y, self.zs), q)
        tl = ck.step_time(self.exit_step(e))             # the step at which it leaves
        lq = self.exit_q(e)
        lx, ly = self._exit_xy(tl, lq)
        up = self.zr - self.zs
        if t < tl + tm.climb_s:
            # from the last slot straight up where it stood (as flown before 07 D114); from an inner slot it
            # keeps to its slot point as the line sweeps until it is a separation above it: its neighbours
            # move with the sweep, and the chain keeps them apart only at the same moment (an arm slot's
            # neighbour came within 9.5 m of a fixed climbing column, harness, 2026-11-17)
            cx, cy = (lx, ly) if lq >= ch.n_slots - 1e-9 else self.point(t, lq)
            return Setpoint(CLIMB, (cx, cy, self.zs + fm.leg_pos(up, inp.climb_max_mps, acc, t - tl)))
        ds = self.descent_start(e)
        if t < ds:
            go = self._home_departs(tl, lq, (lx, ly), pad)
            return Setpoint(HOME, (*_along((lx, ly), pad, vm, acc, t - go), self.zr))
        z = self.zr - fm.leg_pos(self.zr, self.descent, acc, t - ds)
        if z > 0.0:
            return Setpoint(DESCEND, (pad[0], pad[1], z))
        return Setpoint(PAD, (pad[0], pad[1], 0.0))

    def _exit_xy(self, tl: float, lq: float) -> tuple[float, float]:
        """Where a leaver is when it reaches the return layer: over the last slot as it stood at the step,
        or over its inner slot as it stands at the end of the climb."""
        if lq >= self.ch.n_slots - 1e-9:
            return self.point(tl, lq)
        return self.point(tl + self.tm.climb_s, lq)

    def _home_departs(self, tl: float, lq: float, xy, pad) -> float:
        """When a leaver starts home on the return layer. From the last slot: as soon as it is up (the
        schedule as flown before 07 D111). From an inner slot (a shortened line, a pause step): it waits
        over the point it climbed out of and leaves so as to arrive over its pad when a leaver from the
        last slot at the farthest point of the sweep would (`time_home_s`): never earlier over the apron
        than the analyser's landing pattern allows."""
        if lq >= self.ch.n_slots - 1e-9:
            return tl + self.tm.climb_s
        leg = fm.leg_time(math.dist(xy, pad), self.inp.v_max_mps, self.inp.a_max_mps2)
        return max(tl + self.tm.climb_s, tl + self.ch.time_home_s - leg)

    def arrives_home_s(self, e: int, pad: tuple[float, float]) -> float:
        """Arrival over its pad on the return layer, for the drone that entered at step e."""
        tl = self.clock.step_time(self.exit_step(e))
        lq = self.exit_q(e)
        lx, ly = self._exit_xy(tl, lq)
        return (self._home_departs(tl, lq, (lx, ly), pad)
                + fm.leg_time(math.dist((lx, ly), pad), self.inp.v_max_mps, self.inp.a_max_mps2))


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
        self._ready_t = 0.0
        self.tolerated: list = []               # (entry, old plan, new plan): a drop it cannot honour (step 1)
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
            self._ready_t = self.s.ready_at(last)
            self.entry = self.s.next_entry(self.sysid, self._ready_t, after=last)
            if self.entry is None and self.s.successor is not None:      # its next turn is on the new line
                self.s = self.s.successor
                self.entry = self.s.next_entry(self.sysid, self._ready_t)
            return self._current(t) if self.entry is not None else sp
        return sp

    def on_tmax(self, t: float, t_max_s: float) -> None:
        """T_MAX_BATTERY changed at t: seen in its own battery at the same instant as every other drone
        (07 D111). The new schedule is the same pure function of what every drone holds."""
        new = self.s.with_tmax(t, t_max_s)
        if new is self.s:
            return
        J = new.changes[-1][3]
        e = self.entry
        if e is not None and e >= J:                    # not launched yet: its turn may be a pause now
            self.entry = new.next_entry(self.sysid, max(self._ready_t, t), after=e - 1)
        elif e is not None and new.overruns(e):
            self.tolerated.append((e, self.s.sortie_s(e), new.sortie_s(e)))
        self.s = new

    def on_change(self, t_a: float, inp: fm.ChainInputs, effect_s: float, sysids) -> None:
        """R_COMM or R_SAFE changed, announced at t_a (07 D111): see `Schedule.with_change`."""
        new = self.s.with_change(t_a, inp, effect_s, sysids)
        e = self.entry
        self.s = new
        if e is None or e > new.last_entry:                 # on its pad, its turn not yet flown: the new line
            if new.successor is None:
                self.entry = None
                return
            self.s = new.successor
            self.entry = self.s.next_entry(self.sysid, max(self._ready_t, t_a))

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
    s = Schedule.build(ch, inp, tm, tm.takeoff_s, sysids, sc.num("vehicle.descent_max_mps"),
                       sc.num("apron.landing_budget_s"), sc.num("vehicle.battery_swap_s"))
    return s.with_line_end(line_end_s(sc, ch))


def line_end_s(sc, ch: fm.Chain) -> float:
    """When the line starts to unwind (07 D114): W3.4 wants it whole when the last site may appear
    (`sites.timing.window_s[1]`) and until it has passed over the area once more (`Chain.pass_s`). The
    last site wins over `mission.duration_s` (07 D101): the time the last drone is down is reported."""
    return float(sc.get("sites.timing.window_s")[1]) + ch.pass_s
