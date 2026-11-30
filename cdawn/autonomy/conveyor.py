"""Conveyor line, on board: clock slots (brief B02 Part 2 step 2; 07 D88 rule 1, D92). Pure functions.

`formation.py` says where slot i is at time t. This module says where one drone must be at time t,
from the GPS clock and its own entry step alone: no message is needed, so no lost message can upset
it (rule 1). It replaces the shared event log of 07 D81 (kept in
`eval_results/b02_worker4_20261117/d81_conveyor.py`).

The clock. Step j (j = 1, 2, ...) happens at `Clock.step_time(j)`: the first `n_slots` steps (the
chain filling, no landings yet; no phase 1, a faster slide, the sweep held at `w_start` until the
chain is whole: 07 D116) one fill period apart, then one rotation period apart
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
BRAKE_DT_S = 0.25                               # 07 D183: half-step of the sweep velocity's central difference
UNWIND_SETTLE_S = 0.05                          # `_space_unwind` settles a moving exit point to this late
END_CHECK_DT_S = 0.25                           # 07 D262: `_end_waits_meet` samples two leavers this often


@dataclass(frozen=True)
class Clock:
    t0: float                   # step 1, mission seconds
    fill_period_s: float
    period_s: float
    n_fill: int                 # steps 1 .. n_fill are fill steps (the chain filling)
    # runs of steps closer than a period (an unwind with no take-off, 07 D117): (a, b, dt) makes steps
    # a + 1 .. b each dt after the one before; always after the fill
    runs: tuple[tuple[int, int, float], ...] = ()

    def _base(self, j: int) -> float:
        if j <= self.n_fill:
            return self.t0 + (j - 1) * self.fill_period_s
        return self.t0 + (self.n_fill - 1) * self.fill_period_s + (j - self.n_fill) * self.period_s

    def step_time(self, j: int) -> float:
        t = self._base(j)
        for a, b, dt in self.runs:
            t -= (self.period_s - dt) * max(0, min(j, b) - a)
        return t

    def last_step(self, t: float) -> int:
        """The latest step j with step_time(j) <= t; 0 before step 1."""
        if t < self.t0:
            return 0
        tf = self._base(self.n_fill)
        if t < tf:
            return 1 + int(math.floor((t - self.t0) / self.fill_period_s + 1e-9))
        j = self.n_fill + int(math.floor((t - tf) / self.period_s + 1e-9))
        if self.runs:                                   # steps only come earlier: walk on from the base answer
            while self.step_time(j + 1) <= t + 1e-9:
                j += 1
            while j > 0 and self.step_time(j) > t + 1e-9:
                j -= 1
        return j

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


class RosterView:
    """The roster a drone flies by: the manifest's round robin with the GCS's hand-overs on top (07 D99,
    D118). `ov` maps a step to its owner where the GCS changed it (a spare, back again, anyone)."""

    def __init__(self, base: Roster, ov: dict[int, int] | None = None):
        self.base = base
        self.ov = dict(ov or {})
        self.sysids = base.sysids

    def owner(self, j: int) -> int:
        return self.ov.get(j, self.base.owner(j))

    def turns(self, sysid: int, after: int = 0):
        if not self.ov:
            yield from self.base.turns(sysid, after)
            return
        top = max(self.ov)
        j = after + 1
        while j <= top:
            if self.owner(j) == sysid:
                yield j
            j += 1
        yield from self.base.turns(sysid, top)


@dataclass(frozen=True)
class RosterMsg:
    """What the GCS repeats in every plan (07 D99): its send time `h` (the GPS clock) and, for every
    schedule it knows (a live change may have given a successor), that schedule's tag and the steps whose
    owner it changed. Fixed size per hand-over; no log."""
    h: float
    tags: tuple[tuple[float, tuple[tuple[int, int], ...]], ...]
    # announced changes of R_COMM / R_SAFE (07 D111): (t_a, r_comm_m, r_safe_m, tag of the schedule changed); every
    # roster sent after t_a carries it, so a drone that holds a newer roster than t_a knows of it (D99)
    changes: tuple[tuple[float, float, float, float], ...] = ()
    # B04 step 5 (07 D154): the line's turns toward an emergency region, (tag, t_c); every roster repeats them
    turns: tuple[tuple[float, float], ...] = ()
    # 07 D205: steps of a switched-off drone's turns nobody could take, (tag, step); the line holds at each
    skips: tuple[tuple[float, int], ...] = ()


@dataclass(frozen=True)
class Beacon:
    """The fixed-size conveyor part of a drone's beacon (07 D92): no log, no membership list."""
    sysid: int
    t: float
    pos: tuple[float, float, float]
    vel: tuple[float, float, float]
    entry: int                  # the entry step it flies, 0 if none
    phase: int
    rtag: float | None = None   # the schedule it flies (its tag) ...
    rh: float | None = None     # ... and when the GCS sent the last roster it heard for it; None: none yet (07 D118)


@dataclass(frozen=True)
class Setpoint:
    phase: int
    pos: tuple[float, float, float]
    q: float = 0.0              # slot coordinate while on station (1 .. n_slots)


class Schedule:
    """Everything a drone needs to fly the conveyor on the clock. Built from the analyser's chain and
    step timing, the clock origin and the roster; the same on every drone."""

    fence = None            # 07 D263: the organisers' geofence (`geofence.Fence`); None: the line's box, as before
    after_drop = False      # 07 D244: built as a T_MAX_BATTERY drop's successor (a rise then changes nothing)
    end_step: int | None = None     # 07 D262: the end rule's first step (`with_line_end`); None after a drop's replan

    def __init__(self, ch: fm.Chain, inp: fm.ChainInputs, timing: fm.StepTiming, t0: float,
                 roster: Roster, descent_mps: float, landing_budget_s: float, swap_s: float,
                 t_eff: float | None = None):
        if not (ch.feasible and timing.ok):
            raise ValueError(ch.reason or timing.reason)
        self.ch, self.inp, self.tm = ch, inp, timing
        self.clock = Clock(t0, timing.fill_period_s, ch.period_s, ch.n_slots)
        self.roster = roster
        # 07 D99, D118: T_eff (`policy.change_effect_s`). None: no hand-over; every drone launches by the
        # manifest's roster for as long as it flies (as before brief B02 step 5)
        self.t_eff = t_eff
        self.fleet_sysids: tuple[int, ...] = roster.sysids
        self.pads: dict[int, tuple[float, float]] = {}  # sysid -> pad (manifest): where another drone's schedule is
        self.pad_sysids: tuple[int, ...] = ()           # sysid of each pad in `inp.pads_xy` order (07 D236)
        self._overlap_m: list[list[bool]] | None = None
        self.descent = descent_mps
        self.landing_budget = landing_budget_s
        self.swap = swap_s
        self.zs, self.zr = inp.search_agl_m, inp.return_agl_m
        self._w_t = None
        self.sweep_turns: tuple[float, ...] = ()        # B04 step 5: times the line turns (an emergency region)
        self.skips: tuple[int, ...] = ()                # 07 D205: steps nobody launches on and the line holds at
        self._turn_at: tuple = ()                       # (t_c, t_s, w_stop, direction) for each turn
        self._arm = None
        # live changes (brief B02 fifth session, step 1; 07 D111). `line`: (from step, slots in force);
        # `pause_exit`: pause step -> the entry that leaves at it (no slide, no launch on a pause step);
        # `last_entry`: no launch after it (a change that needs a new schedule); `changes`: a log
        self.line: tuple[tuple[int, int], ...] = ((1, ch.n_slots),)
        self.pause_exit: dict[int, int] = {}
        self.exit_by_entry: dict[int, int] = {}
        self.last_entry: int | None = None
        self.successor: "Schedule | None" = None
        # mission time 0 on this schedule's clock: 0 in the twin, the uavsim runner's `t_start` after `shifted`
        # (07 D220). Times given in mission seconds (the scenario's `sites.timing.window_s`, `mission.duration_s`)
        # are on this clock at `t_origin` + that time; a successor keeps its line's origin
        self.t_origin = 0.0
        self.changes: tuple = ()
        self._exit: dict[int, int] = {}
        self._enter: dict[int, float] = {}
        self.line_end_t: float | None = None           # `with_line_end`'s time, kept for a successor (07 D117)
        self.fast: frozenset[int] = frozenset()         # pause steps of an unwind at the apron's rate (07 D117)
        # the fill (07 D116): the sweep is held at w_start until the last fill entrant is at the gate; with a
        # timing that has no fill slide (built by hand) the line sweeps from mission time 0 as before
        tm = timing
        self.sweep_t0 = (self.clock.step_time(self.clock.n_fill) + tm.fill_slide_s - tm.fill_lead_s + tm.enter_s
                         if tm.fill_slide_s > 0.0 else 0.0)

    @staticmethod
    def build(ch, inp, timing, t0: float, sysids, descent_mps: float, landing_budget_s: float,
              swap_s: float, pad_sysids=None) -> "Schedule":
        """Roster: the first `fleet_needed` sysids in order (the rest are spares). On an overlap apron
        (`Chain.apron_mode` "overlap", a take-off during a landing on a far pad) the roster is the line's checked
        `launch_order` instead, mapped to drones by `pad_sysids` (the sysid of each pad in `inp.pads_xy` order):
        any other order puts take-offs beside landings (07 D236; twin, R_COMM 100 + R_SAFE 15 on the 1 km
        mirror: 13 pairs at 12.0 m a flight in sysid order). An overlap line with no such map, or whose order
        needs a drone outside `sysids`, is refused (ValueError)."""
        pool = tuple(sorted(sysids))
        if ch.feasible and ch.apron_mode == "overlap":
            if not pad_sysids or len(pad_sysids) != len(inp.pads_xy):
                raise ValueError("overlap apron: no pad-to-drone map to fly its launch order")
            ids = tuple(pad_sysids[p] for p in ch.launch_order)
            missing = sorted(x for x in ids if x not in pool)
            if missing:
                raise ValueError(f"overlap apron: its launch order needs drones {missing} outside the fleet")
        else:
            ids = pool[: max(ch.fleet_needed, ch.n_slots + 1)]
        s = Schedule(ch, inp, timing, t0, Roster(ids), descent_mps, landing_budget_s, swap_s)
        s.fleet_sysids = pool
        s.pad_sysids = tuple(pad_sysids or ())
        return s

    def pad_fits(self, j: int, x: int, owner) -> bool:
        """07 D236: may drone `x` launch on step j as far as the apron goes? On a sequential apron always; on an
        overlap apron only if its pad is clear of the landing during its take-off (the drone that launched at
        j - lag) and its own landing is clear of the take-off at j + lag (`formation.overlap_matrix`), with
        `owner(k)` the drone holding step k. A hand-over to another drone moves the take-off to that drone's pad."""
        if self.ch.apron_mode != "overlap":
            return True
        if self._overlap_m is None:
            self._overlap_m = fm.overlap_matrix(self.ch, self.inp)
        m, lag = self._overlap_m, self.ch.overlap_lag

        def pad(k: int) -> int | None:
            y = owner(k)
            return self.pad_sysids.index(y) if y in self.pad_sysids else None

        def flies(k: int) -> bool:
            return k >= 1 and self.launches_on(k) and (self.last_entry is None or k <= self.last_entry)

        a = self.pad_sysids.index(x) if x in self.pad_sysids else None
        if a is None or lag <= 0:
            return False
        if flies(j - lag):
            b = pad(j - lag)
            if b is None or not m[a][b]:
                return False
        if flies(j + lag):
            c = pad(j + lag)
            if c is None or not m[c][a]:
                return False
        return True

    @property
    def tag(self) -> float:
        """Which schedule this is, for a roster (07 D118): its clock origin. A live change that keeps the
        clock keeps the tag (the step numbers keep their meaning); a successor has its own."""
        return round(self.clock.t0, 3)

    def flying_entry(self, sysid: int, t: float, roster=None) -> int | None:
        """The step `sysid` flies at time t by `roster` (the latest of its turns whose launch is not after t),
        or None. A drone that missed or withheld that turn is not where this says: callers treat that as off
        its schedule (B02 step 6(a))."""
        r = roster or self.roster
        lo = max(0, self.clock.last_step(t + self.tm.takeoff_s) - 4 * self.ch.n_slots - 8)
        last = None
        for j in r.turns(sysid, lo):
            if self.takeoff_at(j) > t:
                break
            if self.launches_on(j) and (self.last_entry is None or j <= self.last_entry):
                last = j
        return last

    def may_launch(self, j: int, h: float | None) -> bool:
        """07 D99's launch rule: a drone that holds a roster for this schedule, sent by the GCS at h, launches
        on step j only if the take-off is before h + T_eff. `h` None: it has never heard one for this
        schedule, so the GCS never moved its turns (07 D118) and the manifest's roster holds."""
        return self.t_eff is None or h is None or self.takeoff_at(j) < h + self.t_eff - 1e-9

    # ------------------------------------------------------------------ chain points
    def w_at(self, t: float) -> float:
        """The line's sweep coordinate at time t: held at `Chain.w_start` while the chain fills, then
        sweeping from there (07 D116); after a turn (`with_turn`) from where the turn left it."""
        return self.w_rate(t)[0]

    def w_rate(self, t: float) -> tuple[float, float]:
        """(sweep coordinate, its rate) at time t, with the turns (B04 step 5, 07 D154). A turn at t_c slows the line to
        rest at the sweep's own acceleration (as at a limit, 07 D120), then starts it from rest the other way
        (`formation._sweep_from`): a pure function of time and the shared turn times."""
        ch, inp = self.ch, self.inp
        k = len(self._turn_at)
        while k and self._turn_at[k - 1][0] > t:
            k -= 1
        if k == 0:
            return fm.sweep_w(ch, inp, max(0.0, t - self.sweep_t0))
        t_c, t_s, w_stop, d = self._turn_at[k - 1]
        if t < t_s:
            w_c, r_c = self._turn_start(k - 1)
            a = fm.sweep_accel(ch, inp)
            tau = t - t_c
            return w_c + r_c * tau - math.copysign(a * tau * tau / 2.0, r_c), r_c - math.copysign(a * tau, r_c)
        if d > 0:
            x, r = fm._sweep_from(ch, inp, w_stop - ch.w_lo, t - t_s)
            return ch.w_lo + x, r
        x, r = fm._sweep_from(ch, inp, ch.w_hi - w_stop, t - t_s)
        return ch.w_hi - x, -r

    def _turn_start(self, i: int) -> tuple[float, float]:
        """(w, rate) just before turn i: from the schedule as it was before it."""
        t_c = self._turn_at[i][0]
        keep = self._turn_at
        self._turn_at = keep[:i]
        try:
            return self.w_rate(t_c)
        finally:
            self._turn_at = keep

    def turn_ok(self, t_c: float) -> bool:
        """Whether the line may turn at t_c: sweeping (not filling), moving, and with room after it stops to reach
        the search speed and stop again before the limit it turns toward (else `formation._sweep_from` would join
        the pass at speed)."""
        if t_c <= self.sweep_t0 or self.ch.w_hi <= self.ch.w_lo:
            return False
        w, r = self.w_rate(t_c)
        a = fm.sweep_accel(self.ch, self.inp)
        if abs(r) < 1e-6 or not math.isfinite(a):
            return False
        w_stop = w + math.copysign(r * r / (2.0 * a), r)
        room = (w_stop - self.ch.w_lo) if r > 0 else (self.ch.w_hi - w_stop)
        return room >= 2.0 * fm.sweep_room_m(self.ch, self.inp) and self.ch.w_lo <= w_stop <= self.ch.w_hi

    def with_turn(self, t_c: float) -> "Schedule":
        """This schedule with the line turning at t_c (B04 step 5, 07 D154); itself if it may not (`turn_ok`) or
        already does. Steps, slots and the clock are unchanged; every point that follows the sweep follows the turn.
        Once per schedule and turn time (07 D181, `derived`): the drones that hear the same turn keep one object."""
        t_c = round(t_c, 3)
        return self.derived(("with_turn", repr(t_c)), lambda: self._with_turn(t_c))

    def _with_turn(self, t_c: float) -> "Schedule":
        if t_c in self.sweep_turns or not self.turn_ok(t_c) or (self.sweep_turns and t_c <= max(self.sweep_turns)):
            return self
        w, r = self.w_rate(t_c)
        a = fm.sweep_accel(self.ch, self.inp)
        t_s = t_c + abs(r) / a
        w_stop = w + math.copysign(r * r / (2.0 * a), r)
        new = Schedule.__new__(Schedule)
        new.__dict__.update(self.__dict__)
        new.sweep_turns = self.sweep_turns + (t_c,)
        new._turn_at = self._turn_at + ((t_c, t_s, w_stop, -1 if r > 0 else 1),)
        new._enter = {}
        new._decide_end()                               # 07 D262: the end's exit points follow the turned sweep
        return new

    def with_skip(self, j: int) -> "Schedule":
        """This schedule with nobody launching on step j and the line holding at it (fault recovery step 3, 07 D205);
        itself if it may not. Step j's owner was switched off from the panel and no drone could take its turn, so
        it would take off empty and its hole would ride out from the gate, cutting every drone beyond it off the
        mast. Instead step j is a pause step: no launch, no slide, and the drone whose turn it is to leave leaves on
        it (it takes that step's landing window, as on the end rule's pause steps). Every drone already on the line
        then holds a slot one nearer the mast than before, the slot at the far end stays empty, and each leaves at
        the step it would have left (the line is one slot shorter from j until the last of them is out), so no
        sortie gets longer and every landing window is unchanged. The drones that enter after j fly as before, and
        the line is whole again once they reach the far end. Every point flown is a slot of the line, and the moves
        are the pause step and the exit from an inner slot that a T_MAX_BATTERY drop and the end rule already fly.
        With no drop in force.
        W9.2 F5 follow-up (07 D242): also on a fill step (nobody leaves during the fill, so nobody leaves on it: the
        line fills one slot shorter and the drones before j leave from one slot nearer the mast, at the step they
        would have left), and while an earlier skip still shortens the line (each skip shortens it by one more slot
        for n_slots steps; every drone still leaves at its own step, n_slots after its entry, from a slot one nearer
        the mast for each skip it was on the line for). Before, both were refused: a live T_MAX rise from 10 to 20
        min left the 20-minute line's fill steps 12 and 14 to two drones down on open-ground spots, both flew empty,
        and the route to the mast was 0.07-0.68 from 1200 to 1900 s (twin, R_COMM 50 seed 1 on the 1 km mirror)."""
        return self.derived(("with_skip", repr(int(j))), lambda: self._with_skip(int(j)))

    def _skips_on(self, b: int) -> int:
        """Skips that shorten the line at step b (07 D242): each does for n_slots steps from its own."""
        n = self.ch.n_slots
        return sum(1 for p in self.skips if p <= b < p + n)

    def _with_skip(self, j: int) -> "Schedule":
        n = self.ch.n_slots
        drop_fast = any(self.end_step is None or p < self.end_step for p in self.fast)   # 07 D262: not the end's own
        if j in self.skips or not self.launches_on(j) or drop_fast or self.n_line(j) < 2:
            return self
        # no drop in force: at j and after it the line is the full line, less the skips on it (or the end rule's 0)
        if any(self.n_line(b) != 0 and self.n_line(b) + self._skips_on(b) != n
               for b in sorted({j} | {j0 for j0, _ in self.line if j0 > j})):
            return self
        leaving = [e for e in range(max(1, j - n - 4), j) if e not in self.exit_by_entry and self.exit_step(e) == j]
        if j <= self.clock.n_fill:
            if leaving:
                return self
            leaver = None                               # 07 D242: a fill step, nobody leaves on it
        elif not leaving:
            return self
        else:
            leaver = leaving[0]
        new = Schedule.__new__(Schedule)
        new.__dict__.update(self.__dict__)
        new.skips = self.skips + (j,)
        new.pause_exit = {**self.pause_exit, j: leaver}
        new.exit_by_entry = {e: p for p, e in new.pause_exit.items() if e is not None}
        pts = sorted({j0 for j0, _ in self.line} | {j, j + n})
        new.line = tuple((b, self.n_line(b) - (1 if j <= b < j + n and self.n_line(b) > 0 else 0)) for b in pts)
        new._exit = {}
        new._enter = {}
        new.changes = self.changes + (("skip", j, leaver),)
        new._decide_end()                               # 07 D262: the end's leavers now leave a slot nearer the mast
        return new

    def point(self, t: float, q: float) -> tuple[float, float]:
        return fm.slot_point(self.ch, self.w_at(t), q)

    def phases(self, j: int) -> tuple[float, float]:
        """(phase 1, phase 2) of step j in seconds. A fill step has no phase 1 (nobody leaves during the
        first n_slots steps) and a faster slide (the sweep is held): 07 D116."""
        if j <= self.clock.n_fill and self.tm.fill_slide_s > 0.0:
            return 0.0, self.tm.fill_slide_s
        return self.tm.climb_s, self.tm.slide_s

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
        j = self.clock.last_step(t)
        if j < e or j >= self.exit_step(e):
            return None
        k = self.slides(e, j)                           # slides since its entry: it holds slot k + 1 after them
        if k == 0:
            return 1.0
        if self.is_pause(j):
            return float(k + 1)
        c, s = self.phases(j)
        f = fm.smoothstep((t - self.clock.step_time(j) - c) / s)
        return float(k) + f

    def ready_at(self, e: int) -> float:
        """When the drone that entered at step e is on its pad and charged again."""
        return self.descent_start(e) + self.landing_budget + self.swap

    def descent_start(self, e: int) -> float:
        """When its descent begins at the latest (for any pad: a fast exit descends on arrival, 07 D117)."""
        j = self.exit_step(e)
        tl = self.clock.step_time(j)
        if j in self.fast:
            go, xy, _ = self._fast_home(tl, self.exit_q(e))
            return go + self._legs(xy)[1]
        return tl + self.ch.landing_start_s

    def _legs(self, xy) -> tuple[float, float]:
        """(shortest, longest) flight on the return layer from xy to any pad, at rest at both ends."""
        pads = self.inp.pads_xy or (self.inp.gcs_xy,)
        legs = [fm.leg_time(math.dist(xy, p), self.inp.v_max_mps, self.inp.a_max_mps2) for p in pads]
        return min(legs), max(legs)

    def enter_start(self, e: int) -> float:
        """When the entrant of step e leaves its waiting point for the gate (07 D115): before phase 2 of its
        step ends by the smallest of `formation.entry_lead`'s leads over the sweep positions the line
        passes through in that phase (one sample beyond each end), and at the gate `enter_s` later; it
        then holds slot 1. A function of the clock: every drone computes the same time."""
        if e in self._enter:
            return self._enter[e]
        tm, ch = self.tm, self.ch
        c, sl = self.phases(e)
        p2 = self.clock.step_time(e) + c
        end = p2 + sl
        lead = tm.enter_lead_s
        if e <= self.clock.n_fill and tm.fill_slide_s > 0.0:
            lead = tm.fill_lead_s                       # a fill step: the line held at w_start (07 D116)
        elif tm.enter_lead_w and ch.w_hi > ch.w_lo:
            n = len(tm.enter_lead_w)
            k = max(2, int(math.ceil(sl / ENTER_W_DT_S)))
            wv = [self.w_at(p2 + sl * i / k) for i in range(k + 1)]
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

    def next_entry(self, sysid: int, ready_t: float, after: int = 0, roster=None) -> int | None:
        """The first step after `after` that belongs to `sysid` (by `roster`, default the manifest's), on
        which anyone launches, and whose take-off is not before `ready_t`. None after this schedule's last
        entry."""
        for j in (roster or self.roster).turns(sysid, after):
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

    def derived(self, key: tuple, make):
        """07 D181 (B05 review F2): the schedule derived from this one by `key` (a pure function of this schedule and
        the key's arguments, each as its `repr`), computed once. Every drone holds the same schedule object and sees a
        T_MAX_BATTERY drop (or a turn) at the same tick with the same arguments: one computation serves all, and they
        go on holding one object, as before the change. Before, each of 20 drones designed the same successor line,
        14 s wall in one runner step. The memo is this object's own: a copy made by `__dict__.update` (`_replan`,
        `with_turn`, `shifted`, `with_change`) finds another object's memo and starts its own."""
        memo = self.__dict__.get("_derived_memo")
        if memo is None or memo[0] != id(self):
            memo = self._derived_memo = (id(self), {})
        if key not in memo[1]:
            memo[1][key] = make()
        return memo[1][key]

    def with_tmax(self, t_c: float, t_max_s: float) -> "Schedule":
        """`_with_tmax`, once per schedule and arguments (07 D181, `derived`)."""
        return self.derived(("with_tmax", repr(t_c), repr(t_max_s)), lambda: self._with_tmax(t_c, t_max_s))

    def _with_tmax(self, t_c: float, t_max_s: float) -> "Schedule":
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
        longer than the old plan made it (`overruns`). A rise: `_with_rise` (W9.2 F5, 07 D240)."""
        if t_max_s > self.inp.t_max_s + 1e-6:
            return self._with_rise(t_c, t_max_s)
        if t_max_s >= self.inp.t_max_s - 1e-6:
            return self._next_within(t_c, t_max_s)
        new = self._drop(t_c, t_max_s)
        # W9.2 F5 (07 D240): a line that follows this one and was built for a longer limit (a rise gave it, or a drop
        # replanned this line and kept its successor) must fit the new limit too: it is cut as any line is
        if new.successor is not None and new.successor is self.successor and self.longest_after() > t_max_s + 1e-6:
            new.successor = self.successor.with_tmax(t_c, t_max_s)
        return new

    def longest_after(self) -> float:
        """The longest T_MAX_BATTERY a line after this one (its successors) was built for, or 0 if none follows."""
        out, s, k = 0.0, self.successor, 0
        while s is not None and k < 8:
            out, s, k = max(out, s.inp.t_max_s), s.successor, k + 1
        return out

    def _copy(self) -> "Schedule":
        new = object.__new__(Schedule)
        new.__dict__.update(self.__dict__)
        new._exit = {}
        new._enter = {}
        return new

    def _next_within(self, t_c: float, t_max_s: float) -> "Schedule":
        """W9.2 F5 (07 D240): this line already fits `t_max_s`; a line after it built for a longer limit (a rise gave
        it) is cut to the new one. This line flies on as planned: no entry of it moves (effect step past its last)."""
        if self.longest_after() <= t_max_s + 1e-6:
            return self
        new = self._copy()
        new.successor = self.successor.with_tmax(t_c, t_max_s)
        J = (self.last_entry or 0) + 1
        new.changes = self.changes + (("t_max_next", round(t_c, 3), t_max_s, J, 0, 0),)
        return new

    def _with_rise(self, t_c: float, t_max_s: float) -> "Schedule":
        """W9.2 F5 (07 D240, D244): T_MAX_BATTERY rose to `t_max_s` at `t_c`, seen by every drone at once in its battery
        as a drop is (07 D111), so this is a pure function of the schedule and the two numbers and needs no message.
        Every drone in the air is within the old, shorter limit. From the effect step J nobody launches on this line,
        which ends as the end rule ends a line (`with_line_end`: from the far end, the drones nearest the mast last, no
        sortie longer); the line built for the new limit (`formation.design_fit`, as a drop's successor) launches when
        this one's last landing budget is over and fills from the mast outwards. A line that already has a successor
        flies out unchanged and the rise goes to that successor. Before, a rise changed nothing: a run that started at
        10 min flew the 10-minute line (6 search slots, 11 % of the area) to the end where the 20-minute one has 13
        (50 %) (twin, R_COMM 50 on the 1 km mirror).
        07 D244: after a T_MAX drop (in this line's history) a rise changes nothing: the drop leaves drones landed on
        open ground for good (given-up line drones, recalled sweeps), too few are left for the longer line, and its
        empty steps cut the chain (twin, 20 -> 10 -> 20 min, seed 1: route to the mast 0.358 against 0.627). No line
        for the new limit, or none of this line's launches left: it flies on as it is."""
        if self.after_drop or any(c[0] in ("t_max", "t_max_unwind") for c in self.changes):
            return self
        if self.successor is not None:
            nxt = self.successor.with_tmax(t_c, t_max_s)
            if nxt is self.successor:
                return self
            new = self._copy()
            new.successor = nxt
            J = (self.last_entry or 0) + 1
            new.changes = self.changes + (("t_max_rise", round(t_c, 3), t_max_s, J, 0, 0),)
            return new
        J = self.effect_step(t_c)
        if self.last_entry is not None and J > self.last_entry:
            return self                                  # its launches are over (the end rule): nothing to refill
        inp2, ch2 = fm.design_fit(replace(self.inp, t_max_s=t_max_s))
        tm2 = fm.step_timing(ch2, inp2)
        if not ch2.feasible or not tm2.ok:
            return self
        if J > 1:
            # step J on: no launch, the line ends from the far end (just before step J's time, so the end rule's step
            # is J: never a step whose take-off has begun)
            new = self.with_line_end(self.clock.step_time(J) - 1e-3)
            if new.changes[-1][3] != J:
                return self
            new.line_end_t = self.line_end_t
            free = new.last_landing_s() or t_c
        else:
            # it has launched nobody yet: the new line launches no earlier than this one's first step, which waits for
            # the line before it to land (a successor); on that step's time, so its clock (its tag) is its own
            new = self._copy()
            new.last_entry = 0
            free = self.clock.step_time(1)
        try:
            # the whole fleet, as the line a run starts with: the longer line needs more drones than this one's roster
            succ = Schedule.build(ch2, inp2, tm2, max(free, t_c) + tm2.takeoff_s, self.fleet_sysids,
                                  self.descent, self.landing_budget, self.swap, self.pad_sysids)
        except ValueError:
            return self
        succ.t_eff = self.t_eff
        succ.pads = self.pads
        succ.fence = getattr(self, 'fence', None)      # 07 D263
        succ.t_origin = self.t_origin
        if self.line_end_t is not None:                  # 07 D182's end rule, as a drop's successor
            succ = succ.with_line_end(max(self.line_end_t, succ.sweep_t0 + succ.ch.pass_s))
        new.successor = succ
        new.changes = new.changes + (("t_max_rise", round(t_c, 3), t_max_s, J, 0, 0, round(succ.clock.t0, 2)),)
        return new

    def _drop(self, t_c: float, t_max_s: float) -> "Schedule":
        J = self.effect_step(t_c)
        limit = t_max_s - self.inp.landing_reserve_s + 1e-6
        P, ls, L, T = self.ch.period_s, self.ch.landing_start_s, self.landing_budget, self.tm.takeoff_s
        airborne = [e for e in range(max(1, J - 4 * self.ch.n_slots - 4), J) if self.exit_step(e) >= J
                    and (self.last_entry is None or e <= self.last_entry)]
        n2 = next((k for k in range(self.n_line(J), 0, -1) if T + k * P + ls + L <= limit), 0)
        part = self._replan(J, n2, airborne, t_c, t_max_s)
        late = [e for e in airborne if part.overruns(e)]
        if not late:
            return part
        # 07 D117: the line cannot keep everyone it has within the new limit (after a fast fill the airborne
        # drones are close in age, and one exit a period lands too few in time). Unwind it all instead, from
        # the far end (oldest first: earliest deadline first) at the apron's landing rate, as no one takes
        # off meanwhile; a successor schedule for the new limit refills the line after the last landing.
        # Taken only if fewer drones overrun.
        start = self._unwind_start(J, t_c)
        order = self._unwind_order(J, airborne, start, t_max_s)

        def build(order_):
            u = self._replan(J, 0, airborne, t_c, t_max_s, kind="t_max_unwind", order=order_)
            u.last_entry = J - 1 if self.last_entry is None else min(self.last_entry, J - 1)
            u._space_unwind(J, sorted(p for p in u.pause_exit if p >= J), airborne, start=start)
            return u
        # 07 D130 (D125): a drone that would overrun even in its turn does not take a landing window from one that
        # need not; it goes to the end of the unwind and holds its slot meanwhile. Repeated until every drone
        # before the given-up ones is in time (each pass gives up at most one more, so at most len(order) passes)
        given_up: list[int] = []
        unwind = build(order)
        for _ in range(len(order)):
            keep = [e for e in order if e not in given_up]
            first_late = next((e for e in keep if unwind.overruns(e)), None)
            if first_late is None:
                break
            given_up.append(first_late)
            unwind = build([e for e in order if e not in given_up] + given_up)
        if sum(1 for e in airborne if unwind.overruns(e)) >= len(late):
            return part
        last = unwind.last_entry
        free = max((unwind.descent_start(e) + L for e in range(max(1, last - 4 * self.ch.n_slots - 4), last + 1)),
                   default=t_c)
        inp2, ch2 = fm.design_fit(replace(self.inp, t_max_s=t_max_s))   # 07 D208, D210: the fallback spacing if none flies
        tm2 = fm.step_timing(ch2, inp2)
        try:
            succ = Schedule.build(ch2, inp2, tm2, max(free, t_c) + tm2.takeoff_s,
                                  self.fleet_sysids if ch2.apron_mode == "overlap" else self.roster.sysids,
                                  self.descent, self.landing_budget, self.swap, self.pad_sysids)
            # W9.2 F5 (07 D240): the same roster, but the fleet stays the whole fleet. Built from the roster alone, the
            # successor's fleet was the old roster: the spares (sysids 19-24 of 24 at R_COMM 50 on the 1 km mirror) were
            # no longer anyone's to send on the outer search or a bridge after a drop
            succ.fleet_sysids = self.fleet_sysids
            succ.after_drop = True
            succ.t_eff = self.t_eff
            succ.pads = self.pads
            succ.fence = getattr(self, 'fence', None)      # 07 D263
            succ.t_origin = self.t_origin
            # B05 review F3 (07 D182): the end rule (07 D114) wants the line whole when the last site may appear and
            # for one pass over the area after it. Cut at the old line end, a successor that is whole only after it
            # never flew (combined uavsim flight: successor 2061.4 s, line end 1919.74 s), so the sites that appeared
            # after the drop were never passed over. It now ends no earlier than one pass after it is whole
            # (`sweep_t0`, its fill over) and never earlier than the old line end
            if self.line_end_t is not None:
                unwind.successor = succ.with_line_end(max(self.line_end_t, succ.sweep_t0 + succ.ch.pass_s))
            else:
                unwind.successor = succ
        except ValueError:
            unwind.successor = None                     # no line for the new limit: nobody relaunches
        return unwind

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
        new.line_end_t = t_end
        # 07 D262: where a leaver waiting over its exit point on the return layer (`_home_departs`) would meet another
        # leaver's way home, the end is D117's unwind instead (nobody launches from J on): each leaver flies home at
        # once and descends on arrival, never later than the clock's step. `uavsim` Q4 (R_COMM 100, R_SAFE 15) 12.79 m,
        # the schedule itself 3.07 m; 3.14 m at R_SAFE 25. An end with no such meeting flies as before
        new.end_step = J
        new._decide_end()
        return new

    def _decide_end(self) -> None:
        """07 D262: the end rule's waits or D117's unwind for this schedule's end (`with_line_end`), decided again after
        a change that moves its leavers (a skip, one slot nearer the mast; a turn, with the sweep): the end's own clock
        runs and fast steps are dropped and the waits checked on the schedule as it now is. In place, on a new copy."""
        J = self.end_step
        if J is None:
            return
        ck = self.clock
        self.clock = Clock(ck.t0, ck.fill_period_s, ck.period_s, ck.n_fill, tuple(r for r in ck.runs if r[0] < J - 1))
        self.fast = frozenset(p for p in self.fast if p < J)
        self._exit, self._enter = {}, {}
        n = self.ch.n_slots
        airborne = [e for e in range(max(1, J - 4 * n - 4), J) if self.exit_step(e) >= J
                    and (self.last_entry is None or e <= self.last_entry)]
        if self._end_waits_meet(airborne):
            self._space_unwind(J, sorted(p for p in self.pause_exit if p >= J), airborne)

    def _end_waits_meet(self, airborne: list[int]) -> bool:
        """07 D262: does a leaver of the end rule, on its way home on the return layer, come within `min_sep_m` of a
        later leaver climbing out of its slot or waiting over its exit point for its own time home? Toward every pad of
        the apron, not only the roster's (a hand-over flies an entry from another pad), from when the later one starts
        its climb until the earlier one is over the pad or the later one leaves, sampled every `END_CHECK_DT_S` with half
        the distance the vehicle covers in that time as margin. The end rule's waits make every leaver arrive over the
        apron `Chain.time_home_s` after its step; when that is longer than the step, the earlier leaver is still waiting
        as the next one climbs out one slot nearer the mast, on its way home (Q4 above)."""
        m, vm, acc = self.inp.min_sep_m, self.inp.v_max_mps, self.inp.a_max_mps2
        dt = END_CHECK_DT_S
        tol = m + 0.5 * vm * dt
        pads = list(self.inp.pads_xy) or [self.inp.gcs_xy]
        out = sorted((self.clock.step_time(self.exit_step(e)), e) for e in airborne)
        legs = []
        for tl, e in out:
            lq = self.exit_q(e)
            legs.append((tl, e, lq, self._exit_xy(tl, lq)))
        for i, (tl_a, _a, lq_a, xa) in enumerate(legs):
            home_a = [(p, self._home_departs(tl_a, lq_a, xa, p)) for p in pads]
            over_a = max(go + fm.leg_time(math.dist(xa, p), vm, acc) for p, go in home_a)
            for tl_b, b, lq_b, xb in legs[i + 1:]:
                if tl_b > over_a:                        # it climbs out after the earlier one is over the apron
                    break
                go_b = min(self._home_departs(tl_b, lq_b, xb, p) for p in pads)   # before it leaves, no pad matters
                n = int(max(0.0, min(go_b, over_a) - tl_b) / dt) + 1
                at_b = [self.where(tl_b + k * dt, b, pads[0]).pos for k in range(n)]
                for p, go_a in home_a:
                    arrive = go_a + fm.leg_time(math.dist(xa, p), vm, acc)
                    for k in range(max(0, math.ceil((go_a - tl_b) / dt)), n):
                        t = tl_b + k * dt
                        if t > arrive:
                            break
                        ax, ay = _along(xa, p, vm, acc, t - go_a)
                        if math.dist((ax, ay, self.zr), at_b[k]) < tol:
                            return True
        return False

    def last_landing_s(self) -> float | None:
        """When the last drone of this schedule is down (its landing budget over), if it has a last entry. None
        when it launches nobody (`last_entry` 0: a successor cut before its first step). On `f6d5fe4` that raised
        and ended the `uavsim` runner at a late R_SAFE rise with 18 drones in the air (07 D211)."""
        if self.last_entry is None or self.last_entry < 1:
            return None
        lo = max(1, self.last_entry - 4 * self.ch.n_slots - 4)
        return max(self.descent_start(e) + self.landing_budget for e in range(lo, self.last_entry + 1))

    def shifted(self, dt: float) -> "Schedule":
        """The same schedule with its clock moved by `dt` (the `uavsim` runner counts mission time from
        `t_start`): steps, pauses, the line and the last entry are by step number and carry over."""
        new = object.__new__(Schedule)
        new.__dict__.update(self.__dict__)
        ck = self.clock
        new.clock = Clock(ck.t0 + dt, ck.fill_period_s, ck.period_s, ck.n_fill, ck.runs)
        new.t_origin = self.t_origin + dt
        new.line_end_t = None if self.line_end_t is None else self.line_end_t + dt
        new.sweep_t0 = self.sweep_t0 + dt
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
                                           self.descent, self.landing_budget, self.swap, self.pad_sysids)
            old.successor.t_eff = self.t_eff
            old.successor.pads = self.pads
            old.successor.fence = getattr(self, 'fence', None)      # 07 D263
            old.successor.t_origin = self.t_origin
            # 07 D182's rule, here too (07 D211): cut at the old line end, a successor whose first take-off is after it
            # never flew (twin, R_COMM 40 -> 100 at 300 s and R_SAFE 20 -> 21 at 900 s: successor 2439.9 s, line end
            # 1897.7 s, nobody in the air from 2408 s). It ends no earlier than one pass after it is whole, never
            # earlier than the old line end (07 D114)
            if self.line_end_t is not None:
                succ = old.successor
                old.successor = succ.with_line_end(max(self.line_end_t, succ.sweep_t0 + succ.ch.pass_s))
        except ValueError as err:                      # no line for the new values: the old one unwinds, nobody relaunches
            old.successor = None
            old.changes = self.changes + (("geometry", round(t_a, 3), inp.r_comm_m, inp.r_safe_m, J, None, str(err)),)
            return old
        old.changes = self.changes + (("geometry", round(t_a, 3), inp.r_comm_m, inp.r_safe_m, J,
                                       round(old.successor.clock.t0, 2)),)
        return old

    def _unwind_start(self, J: int, t_c: float) -> float:
        """The earliest an unwind after a drop at `t_c` may take its first leaver (07 D130): at once, but not before
        step J-1's slide is over and its entrant holds slot 1 (that step launched before the drop and goes on)."""
        if J <= 1:
            return t_c
        c, sl = self.phases(J - 1)
        return max(t_c, self.clock.step_time(J - 1) + c + sl, self.enter_start(J - 1) + self.tm.enter_s)

    def _unwind_order(self, J: int, airborne: list[int], start: float, t_max_s: float) -> list[int]:
        """Who leaves first in an unwind after a drop (07 D130): the drone that must leave soonest to start its
        descent within the new limit (`takeoff_at` + limit - reserve - landing budget), less its climb and its trip
        home from where it stands, to its pad by the manifest's roster (the longest trip if that pad is not known);
        ties outermost first. Oldest first (07 D117) made a far drone with a long trip home wait behind none, but
        took the first window up to a period after the drop and let drones nearer the apron with less time left run
        flat (twin, `R_COMM` 100, drop to 15 min at 900 s: 8 flat). A function of the schedule: every drone computes
        the same order."""
        lim = t_max_s - self.inp.landing_reserve_s - self.landing_budget
        c = self.tm.climb_s

        def key(e: int):
            q = 1 + self.slides(e, J - 1)
            xy = self.point(start, float(q))
            pad = self.pads.get(self.roster.owner(e))
            leg = (fm.leg_time(math.dist(xy, pad), self.inp.v_max_mps, self.inp.a_max_mps2) if pad is not None
                   else self._legs(xy)[1])
            return (self.takeoff_at(e) + lim - c - leg, -q)
        return sorted(airborne, key=key)

    def _space_unwind(self, J: int, steps: list[int], airborne: list[int], start: float | None = None) -> None:
        """Time an unwind's pause steps (07 D117). Each leaver climbs where it is, flies home at once and
        descends on arrival (`fast`), so nobody waits on the return layer; each step comes as soon as its
        leaver's earliest arrival over any pad is at least one landing budget after the latest arrival of
        the leaver before it (or the end of the landing budget of anyone who left before J), so the apron
        takes one lander at a time. Steps closer than a period are clock runs; a pure function of the
        schedule, so every drone computes the same times."""
        if not steps:
            return
        self.fast = frozenset(self.fast | set(steps))
        L, c, P = self.landing_budget, self.tm.climb_s, self.ch.period_s
        before = [e for e in range(max(1, J - 4 * self.ch.n_slots - 4), J) if e not in airborne
                  and (self.last_entry is None or e <= self.last_entry)]
        free = max((self.descent_start(e) + L for e in before if self.exit_step(e) < J), default=-math.inf)
        prev = J - 1
        for j in steps:
            if j == J and start is not None:            # 07 D130: the first leaver at once after the drop
                base = max(start, self.clock.step_time(prev) + 1e-3)
            else:
                base = self.clock.step_time(prev) + (P if j == J else max(L, c))
            dt = base - self.clock.step_time(prev)
            for _ in range(20):                         # its exit point moves with the sweep: settle the time,
                tl = self.clock.step_time(prev) + dt    # erring late (UNWIND_SETTLE_S)
                go, xy, _ = self._fast_home(tl, self.exit_q(self.pause_exit[j]))
                need = free - (go + self._legs(xy)[0])
                if need <= 0.0:
                    break
                dt += need + UNWIND_SETTLE_S
            ck = self.clock
            self.clock = Clock(ck.t0, ck.fill_period_s, ck.period_s, ck.n_fill, ck.runs + ((prev, j, dt),))
            self._exit, self._enter = {}, {}
            tl = self.clock.step_time(j)
            go, xy, _ = self._fast_home(tl, self.exit_q(self.pause_exit[j]))
            free = go + self._legs(xy)[1] + L
            prev = j

    def overruns(self, e: int) -> bool:
        """Its planned sortie passes the limit in force (only a drone launched before a drop can)."""
        return self.sortie_s(e) > self.inp.t_max_s - self.inp.landing_reserve_s + 1e-6

    def _replan(self, J: int, n2: int, airborne: list[int], t_c: float, t_max_s: float,
                kind: str = "t_max", order: list[int] | None = None) -> "Schedule":
        new = object.__new__(Schedule)
        new.__dict__.update(self.__dict__)
        new.end_step = None                             # 07 D262: the end rule's steps are replanned here
        new.inp = replace(self.inp, t_max_s=t_max_s)
        new.line = tuple((j0, k) for j0, k in self.line if j0 < J) + ((J, n2),)
        slot_at = {e: 1 + self.slides(e, J - 1) for e in airborne}
        excess = sorted((e for e in airborne if slot_at[e] > n2), key=lambda e: -slot_at[e])
        if order is not None:                           # 07 D130: an unwind's own order
            excess = [e for e in order if slot_at[e] > n2]
        new.pause_exit = {p: e for p, e in self.pause_exit.items() if p < J}
        for i, e in enumerate(excess):
            new.pause_exit[J + i] = e
        new.exit_by_entry = {e: p for p, e in new.pause_exit.items()}
        ck = self.clock                                 # steps before J keep their times; from J on, one period apart
        runs = ck.runs
        if self.end_step is not None:                   # 07 D262: not the end's own unwind, replanned here
            runs = tuple(r for r in runs if r[0] < self.end_step - 1)
            new.fast = frozenset(p for p in self.fast if p < self.end_step)
        new.clock = Clock(ck.t0, ck.fill_period_s, ck.period_s, min(ck.n_fill, max(n2, J - 1)), runs)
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
        if self.exit_step(e) in self.fast:              # an unwind at the apron's rate: home at once, down on arrival
            go, (lx, ly), brake = self._fast_home(tl, lq)
            ds = go + fm.leg_time(math.dist((lx, ly), pad), vm, acc)
            if brake is not None and t < go:            # 07 D183: it first stops from the sweep's speed
                t1, (bx, by), (ux, uy), v = brake
                tau = t - t1
                d = v * tau - 0.5 * acc * tau * tau
                return Setpoint(HOME, (bx + ux * d, by + uy * d, self.zr))
        else:
            go = None
            ds = self.descent_start(e)
        if t < ds:
            go = self._home_departs(tl, lq, (lx, ly), pad) if go is None else go
            return Setpoint(HOME, (*_along((lx, ly), pad, vm, acc, t - go), self.zr))
        z = self.zr - fm.leg_pos(self.zr, self.descent, acc, t - ds)
        if z > 0.0:
            return Setpoint(DESCEND, (pad[0], pad[1], z))
        return Setpoint(PAD, (pad[0], pad[1], 0.0))

    def where_late(self, t: float, e: int, pad: tuple[float, float], late: float) -> Setpoint:
        """`where` for a drone whose take-off runs `late` seconds behind the clock (07 D127: an autopilot
        that hands over late, or a launch held on the apron). It flies its take-off, out leg and wait on its
        own timeline, `late` seconds behind the plan: straight up over its own pad, then out to `entry_xy`,
        where it arrives at rest; it leaves for the gate when the plan says or, if later, as soon as it is
        there, and from the gate on it is on the clock again. Leaving later than planned is a smaller lead
        than `formation.entry_lead`'s, which passes too; it holds slot 1 in time while `late <=
        late_limit_s(e)`. With `late` 0 this is `where`."""
        if late <= 0.0:
            return self.where(t, e, pad)
        te = self.clock.step_time(e)
        if t - late < te:
            return self.where(t - late, e, pad)
        tm = self.tm
        es = self.enter_start_late(e, late)
        if t < es:
            return Setpoint(WAIT, (tm.entry_xy[0], tm.entry_xy[1], self.zs))
        if t < es + tm.enter_s:
            return Setpoint(ENTER, (*_along(tm.entry_xy, self.ch.gate_xy, self.inp.v_max_mps, self.inp.a_max_mps2,
                                            t - es), self.zs))
        return self.where(t, e, pad)

    def enter_start_late(self, e: int, late: float) -> float:
        """When the entrant of step e leaves the waiting point if its take-off runs `late` behind (`where_late`)."""
        return max(self.enter_start(e), self.clock.step_time(e) + max(late, 0.0))

    def late_limit_s(self, e: int) -> float:
        """The latest a take-off for step e may run (07 D127) and the drone still be at the gate before slot 1
        next moves (phase 2 of the next step that slides): `where_late` arrives at `entry_xy` `late` after the
        step and needs `enter_s` from there."""
        j = e + 1
        while self.is_pause(j):
            j += 1
        return self.clock.step_time(j) + self.phases(j)[0] - self.tm.enter_s - self.clock.step_time(e)

    def apron_path_m(self, xy, pad) -> float:
        """Horizontal distance from `pad` to what is left of a take-off at `xy`: the straight path from there
        to `entry_xy` (07 D127). A take-off is clear of that pad for good once this is `min_sep_m`."""
        w = self.tm.entry_xy
        dx, dy = w[0] - xy[0], w[1] - xy[1]
        den = dx * dx + dy * dy
        k = 0.0 if den <= 0.0 else min(1.0, max(0.0, ((pad[0] - xy[0]) * dx + (pad[1] - xy[1]) * dy) / den))
        return math.dist(pad, (xy[0] + k * dx, xy[1] + k * dy))

    def _exit_xy(self, tl: float, lq: float) -> tuple[float, float]:
        """Where a leaver is when it reaches the return layer: over the last slot as it stood at the step,
        or over its inner slot as it stands at the end of the climb."""
        if lq >= self.ch.n_slots - 1e-9:
            return self.point(tl, lq)
        return self.point(tl + self.tm.climb_s, lq)

    def _fast_home(self, tl: float, lq: float):
        """07 D183 (B05 review F2): a fast exit's home leg (an unwind at the apron's rate, 07 D117): (when it starts,
        where from, the brake before it or None). From the last slot it climbs straight up and leaves at once, at rest.
        From an inner slot it climbs on its slot point as the line sweeps, so at the top it is moving at the sweep's
        speed: it first stops along that direction at `a_max` (v / a_max s, v^2 / 2 a_max m) and leaves from where it
        stopped. Before, the home leg started at once as if from rest: in the combined uavsim flight a drone reversing
        out of a 6 m/s sweep lost 2 s and flew its 320 m leg 20.4 m behind its schedule, then 7.5 m past its pad."""
        c = self.tm.climb_s
        lx, ly = self._exit_xy(tl, lq)
        if lq >= self.ch.n_slots - 1e-9:
            return tl + c, (lx, ly), None
        t1, h = tl + c, BRAKE_DT_S
        x0, y0 = self.point(t1 - h, lq)
        x1, y1 = self.point(t1 + h, lq)
        vx, vy = (x1 - x0) / (2 * h), (y1 - y0) / (2 * h)
        v = math.hypot(vx, vy)
        acc = self.inp.a_max_mps2
        if v <= 1e-9 or not math.isfinite(acc):
            return t1, (lx, ly), None
        ux, uy = vx / v, vy / v
        d = v * v / (2.0 * acc)
        return t1 + v / acc, (lx + ux * d, ly + uy * d), (t1, (lx, ly), (ux, uy), v)

    def _home_departs(self, tl: float, lq: float, xy, pad) -> float:
        """When a leaver starts home on the return layer. From the last slot: as soon as it is up (the
        schedule as flown before 07 D111). From an inner slot (a shortened line, a pause step): it waits
        over the point it climbed out of and leaves so as to arrive over its pad when a leaver from the
        last slot at the farthest point of the sweep would (`time_home_s`): never earlier over the apron
        than the analyser's landing pattern allows."""
        if lq >= self.ch.n_slots - 1e-9 or self.clock.last_step(tl + 1e-6) in self.fast:
            return tl + self.tm.climb_s
        leg = fm.leg_time(math.dist(xy, pad), self.inp.v_max_mps, self.inp.a_max_mps2)
        return max(tl + self.tm.climb_s, tl + self.ch.time_home_s - leg)

    def arrives_home_s(self, e: int, pad: tuple[float, float]) -> float:
        """Arrival over its pad on the return layer, for the drone that entered at step e."""
        tl = self.clock.step_time(self.exit_step(e))
        lq = self.exit_q(e)
        if self.exit_step(e) in self.fast:              # 07 D183
            go, xy, _ = self._fast_home(tl, lq)
            return go + fm.leg_time(math.dist(xy, pad), self.inp.v_max_mps, self.inp.a_max_mps2)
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
    directly). Sends a fixed-size `Beacon` and launches on its own turns only: the manifest's, with the
    GCS's hand-overs from the last roster it heard (07 D99, D118).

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
        self.rosters: dict[float, tuple[float, dict[int, int]]] = {}   # schedule tag -> (h, hand-overs)
        self._changes: set = set()              # R_COMM / R_SAFE announcements applied (t_a, tag)
        self._last = 0                          # the last entry it flew on this schedule
        self.entry: int | None = sched.next_entry(sysid, 0.0)
        self._ready_t = 0.0
        self._flying: tuple | None = None       # (schedule tag, entry) it has launched on: step numbers restart
                                                # on a successor line, so the number alone is not enough
        self.launches: list[tuple[int, float, float]] = []   # (entry, schedule tag, t): one per launch
        self.withheld: list[tuple[int, float]] = []          # turns it did not fly: its roster too old (D99)
        self.tolerated: list = []               # (entry, old plan, new plan): a drop it cannot honour (step 1)
        self.heard: dict[int, Beacon] = {}
        self.alerts = 0
        self._last_pos = (pad[0], pad[1], 0.0)
        self._sp: Setpoint | None = None

    # ------------------------------------------------------------------ rosters (07 D99, D118)
    def view(self, s: Schedule | None = None):
        s = s or self.s
        r = self.rosters.get(s.tag)
        return s.roster if r is None else RosterView(s.roster, r[1])

    def roster_h(self, s: Schedule | None = None) -> float | None:
        r = self.rosters.get((s or self.s).tag)
        return None if r is None else r[0]

    def _next(self, ready_t: float, after: int) -> int | None:
        return self.s.next_entry(self.sysid, ready_t, after, roster=self.view())

    def _to(self, new: Schedule) -> None:
        """Fly `new` from now on (a successor line). Its roster: the newest heard for it, else the one for the
        line it leaves, with no hand-overs and the same send time (07 D118): every change the GCS made on the
        new line came after it knew that line, so a roster heard before has no word on it."""
        if new.tag not in self.rosters and self.s.tag in self.rosters:
            self.rosters[new.tag] = (self.rosters[self.s.tag][0], {})
        self.s = new
        self._last = 0

    def hear_roster(self, t: float, msg: RosterMsg) -> None:
        """A roster from the GCS. Kept per schedule tag, newest send time only. On its pad and not yet
        launched on its next turn, it plans that turn again."""
        for (t_a, rc, rs, tag) in msg.changes:          # R_COMM / R_SAFE announced (07 D111), once each
            if tag == self.s.tag and (t_a, tag) not in self._changes:
                self._changes.add((t_a, tag))
                self.on_change(t_a, replace(self.s.inp, r_comm_m=rc, r_safe_m=rs), self.s.t_eff, self.s.fleet_sysids)
        for (tag, j) in getattr(msg, "skips", ()):      # 07 D205: the line holds at a step nobody launches on
            if tag == self.s.tag and j not in self.s.skips:
                self.s = self.s.with_skip(j)
        new = False
        for tag, ov in msg.tags:
            if tag not in self.rosters or msg.h > self.rosters[tag][0]:
                self.rosters[tag] = (msg.h, dict(ov))
                new = new or tag == self.s.tag
        on_pad = self.entry is None or (self._flying != (self.s.tag, self.entry)
                                        and self.s.where(t, self.entry, self.pad).phase == PAD)
        if new and on_pad:
            self.entry = self._next(max(self._ready_t, t), self._last)

    # ------------------------------------------------------------------ the clock
    def _current(self, t: float) -> Setpoint:
        if self.entry is None:
            return Setpoint(PAD, (self.pad[0], self.pad[1], 0.0))
        if self._flying != (self.s.tag, self.entry) and t >= self.s.takeoff_at(self.entry):
            if not self.s.may_launch(self.entry, self.roster_h()):      # its roster is too old (D99)
                self.withheld.append((self.entry, t))
                self.entry = self._next(t, self.entry)
                return self._current(t)
            self._flying = (self.s.tag, self.entry)
            self.launches.append((self.entry, self.s.tag, t))
        sp = self.s.where(t, self.entry, self.pad)
        if sp.phase == PAD and t >= self.s.descent_start(self.entry):      # landed: plan the next turn
            last = self._last = self.entry
            self._ready_t = self.s.ready_at(last)
            self.entry = self._next(self._ready_t, last)
            if self.entry is None and self.s.successor is not None:      # its next turn is on the new line
                self._to(self.s.successor)
                self.entry = self._next(self._ready_t, 0)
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
            self.s = new
            self.entry = self._next(max(self._ready_t, t), e - 1)
            if self.entry is None and new.successor is not None:    # the line unwinds (07 D117): the new line
                self._to(new.successor)
                self.entry = self._next(max(self._ready_t, t), 0)
            return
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
            self._to(new.successor)
            self.entry = self._next(max(self._ready_t, t_a), 0)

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
        return Beacon(self.sysid, t, tuple(pos), vel, self.entry or 0, sp.phase, self.s.tag, self.roster_h())

    def hear(self, t, b: Beacon):
        self.heard[b.sysid] = b
        if t - b.t <= self.max_age and self._sp is not None and self._sp.phase != PAD:
            if math.dist(b.pos, self._last_pos) < self.s.inp.min_sep_m - fm.TOL_M:
                self.alerts += 1


class TurnKeeper:
    """The GCS's side of the hand-over of launch turns (07 D99, D118). Pure bookkeeping: the GCS (or the
    harness's GCS) tells it, at each plan, which drones are fit to fly a turn and which have shown that they
    hold a roster for a schedule; it returns the roster to repeat in every plan.

    Two rules make two launches on one step impossible whatever is lost:
      - the owner of step j is changed (to anyone, back again, ...) only if step j's take-off is at least
        T_eff after the change, and only away from a drone that has shown it holds a roster for this
        schedule (`movable`; a drone that never heard one launches by the manifest, which nobody changes);
      - a drone holding a roster sent at h launches on j only if it is named and the take-off is before
        h + T_eff (`Schedule.may_launch`).
    If j moved from A at time c, every roster naming A for j was sent before c, so A launches only before
    h + T_eff < c + T_eff <= j's take-off: never. After a restart it knows none of the changes it made, so it
    sends nothing for T_eff and a launch window (`restart`): every roster from before is then too old.

    Which drone gets a turn (`update`): for every step from the first it may still change, in order, the
    manifest's owner if it is fit and back on its pad by then, else the present owner if so, else the fit
    drone that has been ready longest. With equal sorties the number of turns flown does not depend on who
    flies them, so this fills every step that can be filled and moves as few turns as it can."""

    HORIZON_ROUNDS = 2          # plan this many rounds of the roster ahead

    def __init__(self, sched: Schedule, t_eff: float):
        self.s = sched
        self.t_eff = t_eff
        self.ov: dict[float, dict[int, int]] = {}
        self.silent_until = -math.inf
        self.log: list[tuple] = []              # (t, tag, step, from, to)
        self.announced: list[tuple[float, float, float, float]] = []   # R_COMM / R_SAFE changes (RosterMsg)

    def announce(self, t: float, inp: fm.ChainInputs) -> Schedule:
        """R_COMM or R_SAFE changed at t: the schedule in force stops launching from the first step whose
        take-off is at least T_eff away and a successor follows (`Schedule.with_change`, effect T_eff); every
        later roster carries the announcement, so every drone that hears one builds the same."""
        s = self.s
        t = round(t, 3)                                 # as every roster carries it, so every drone builds the same
        new = s.with_change(t, inp, self.t_eff, s.fleet_sysids)
        self.announced.append((t, inp.r_comm_m, inp.r_safe_m, s.tag))
        self.s = new
        return new

    def chain(self) -> list[Schedule]:
        out, s = [], self.s
        while s is not None and len(out) < 8:
            out.append(s)
            s = s.successor
        return out

    def view(self, s: Schedule) -> RosterView:
        return RosterView(s.roster, self.ov.get(s.tag, {}))

    def set_schedule(self, s: Schedule) -> None:
        self.s = s

    def message(self, t: float) -> RosterMsg | None:
        if t < self.silent_until:
            return None
        return RosterMsg(round(t, 3), tuple((x.tag, tuple(sorted(self.ov.get(x.tag, {}).items())))
                                            for x in self.chain()), tuple(self.announced),
                         tuple((self.s.tag, tc) for tc in self.s.sweep_turns),
                         tuple((x.tag, j) for x in self.chain() for j in getattr(x, "skips", ())))

    def restart(self, t: float) -> None:
        self.ov = {}
        self.silent_until = t + self.t_eff + self.s.tm.takeoff_s

    def owner(self, s: Schedule, j: int) -> int:
        return self.view(s).owner(j)

    def update(self, t: float, pool, fit: set[int], movable: dict[float, set[int]],
               ready: dict[int, float] | None = None, gone: set[int] | frozenset = frozenset(),
               lead_s: float = 0.0, blocked=None) -> list[tuple]:
        """Re-plan the turns from the first step whose take-off is at least T_eff away. `pool`: every
        drone the GCS may give a turn to; `fit`: those it expects to fly one (alive, heard, hearing the
        GCS, no fault); `movable[tag]`: those that have shown a roster for that schedule; `ready`: when a fit
        drone busy off the schedule (a bridge or a rejoin, 07 D198) is on its pad and charged again, so it gets
        no turn before then and keeps only its own. `gone`: drones the GCS itself switched off (the panel, 07 D145):
        they never launch again, so their turns inside T_eff are handed over too, to a drone that can still hear the
        roster `lead_s` before the take-off (07 D204). `blocked(s, j, x)` (07 D224): True when turn j flown from drone x's
        pad would pass an outer-search drone already ordered (`residual`): x is then not given j; None: no such check.
        Returns the changes made (also in `log`)."""
        if t < self.silent_until:
            return []
        made = []
        ready = ready or {}
        free = {x: ready.get(x, -math.inf) for x in pool}
        mv_prev: set[int] = set()
        for s in self.chain():
            view = self.view(s)
            ov = self.ov.setdefault(s.tag, {})
            def live(k, s=s, ov=ov):                        # the owner with this update's own hand-overs (07 D236)
                return ov.get(k, s.roster.owner(k))
            J0 = s.effect_step(t + self.t_eff)
            n = s.ch.n_slots
            for j in range(max(1, J0 - 4 * n - 4), J0):           # turns it can no longer change
                if s.launches_on(j) and (s.last_entry is None or j <= s.last_entry):
                    o = view.owner(j)
                    tk = s.takeoff_at(j)
                    if o in gone and tk >= t + lead_s:
                        # 07 D204: D99's T_eff keeps a turn with an owner that may still launch on an old roster. A
                        # drone switched off by the GCS's own command never launches, so only the new owner's side of
                        # D99 remains: it launches on j only on a roster sent less than T_eff before the take-off
                        # (`Schedule.may_launch`), which this one is. Left with it, the turn took off empty and its hole
                        # rode out from the gate, cutting every drone beyond it off the mast (twin, a drone switched
                        # off on its pad: 3338-5725 drone-seconds with no route, `fault_recovery_20261122`)
                        busy_until = s.ready_at(j)
                        ok = [x for x in free if x in fit and x not in gone and free[x] <= tk + 1e-6
                              and x not in ready and s.pad_fits(j, x, live)
                              and not (blocked is not None and blocked(s, j, x))
                              and not any(s.launches_on(j2) and view.owner(j2) == x
                                          and s.takeoff_at(j2) < busy_until for j2 in range(j + 1, J0))]
                        if ok:
                            pick = min(ok, key=lambda x: (free[x], x))
                            made.append((round(t, 3), s.tag, j, o, pick))
                            ov[j] = pick
                            free[pick] = s.ready_at(j)
                        continue
                    if o in free and o in fit:
                        free[o] = max(free[o], s.ready_at(j))
            top = J0 + self.HORIZON_ROUNDS * len(s.roster.sysids)
            if s.last_entry is not None:
                top = min(top, s.last_entry)
            mv = mv_prev | movable.get(s.tag, set())   # a successor inherits its predecessor's (D118)
            mv_prev = mv
            for j in range(J0, top + 1):
                if not s.launches_on(j):
                    continue
                tk = s.takeoff_at(j)
                cur, base = view.owner(j), s.roster.owner(j)
                if cur not in mv:                               # never moved away from a drone not under D99
                    if cur in free and cur in fit:
                        free[cur] = max(free[cur], s.ready_at(j))
                    continue
                # 07 D198: a drone busy off the schedule keeps its own turns, but takes no other: the bridge was ordered
                # on the condition that its turns come after it; taking another moved the turn it held to nobody
                # (twin, I35 gate `combined` s4 at R_COMM 100: the spare took turn 30 and left its turn 33 empty, a hole
                # three entries nearer the mast; connectivity 0.950 -> 0.880)
                ok = [x for x in free if x in fit and free[x] <= tk + 1e-6 and (x not in ready or x in (cur, base))
                      and s.pad_fits(j, x, live)
                      and (x == cur or blocked is None or not blocked(s, j, x))]      # 07 D224
                if base in ok:
                    pick = base
                elif cur in ok:
                    pick = cur
                elif ok:
                    pick = min(ok, key=lambda x: (free[x], x))
                else:
                    pick = cur
                if pick != cur:
                    made.append((round(t, 3), s.tag, j, cur, pick))
                if pick == base:
                    ov.pop(j, None)
                else:
                    ov[j] = pick
                if pick in free and pick in fit:
                    free[pick] = s.ready_at(j)
        self.log.extend(made)
        return made


def no_line_flag(r_comm_m: float, why: str) -> str:
    """The sentence that flags a start with no conveyor line as not possible (S32): the console's New run says it, and
    the twin and the `uavsim` runner write it into the run's own log (`NoLine.event`, W9.2 F2, 07 D238)."""
    return f"no conveyor line fits at R_COMM {r_comm_m:.0f} m ({why})"


class NoLine(ValueError):
    """`schedule_from_scenario` found no line that flies for the evaluator values at the start (07 D238, W9.2 F2: R_COMM
    30 or 40 on the 1 km forest). `str(e)` is the refusal, the check that failed (07 D199, D200), as before; `event`
    is what the twin and the `uavsim` runner log instead of ending the run with a traceback. Nothing here sets a lower
    bound on R_COMM: the refusal is the designer failing, at whatever values the evaluator gives."""

    def __init__(self, reason: str, r_comm_m: float, r_safe_m: float, t_max_s: float, fleet: int):
        super().__init__(reason)
        self.reason, self.r_comm_m, self.r_safe_m, self.t_max_s, self.fleet = reason, r_comm_m, r_safe_m, t_max_s, fleet

    def event(self, t: float) -> dict:
        """`mission_not_possible`: the console's flag, the check that failed and the values in force. No drone
        launches; the run ends with every drone on its pad (never armed, never RTL: S6)."""
        return {"t": t, "ev": "mission_not_possible", "flag": no_line_flag(self.r_comm_m, self.reason),
                "reason": self.reason, "R_COMM": self.r_comm_m, "R_SAFE": self.r_safe_m,
                "T_MAX_BATTERY_s": self.t_max_s, "fleet": self.fleet}


def schedule_from_scenario(sc, manifest, r_comm_m: float, r_safe_m: float, t_max_s: float,
                           fleet: int | None = None) -> Schedule:
    """The schedule every drone builds on board from what it holds: the scenario, the manifest and the
    evaluator parameters at the start (docs/04). Step 1's take-off is at mission time 0. Parameters
    are fixed for the run (brief B02 steps 1-3; a live change is an open point for step 4). Raises `NoLine` (a
    ValueError) when no line flies."""
    inp, ch = fm.design_start(fm.inputs_from_scenario(sc, manifest, r_comm_m, r_safe_m, t_max_s, fleet),   # 07 D208, D209
                              sc.num("comms.r_comm_ceiling_m"), sc.opt("policy.start_range_fallback_step_m", None))
    tm = fm.step_timing(ch, inp)
    if not (ch.feasible and tm.ok):                     # no mission: say why, at the widest spacing tried (07 D199)
        raise NoLine(fm.refusal(inp, fm.spacing_fallback(sc)), r_comm_m, r_safe_m, t_max_s,
                     len(manifest.vehicles) if fleet is None else int(fleet))
    sysids = [v.sysid for v in manifest.vehicles]       # in `inp.pads_xy` order (`formation.inputs_from_scenario`)
    s = Schedule.build(ch, inp, tm, tm.takeoff_s, sysids, sc.num("vehicle.descent_max_mps"),
                       sc.num("apron.landing_budget_s"), sc.num("vehicle.battery_swap_s"), pad_sysids=sysids)
    s.t_eff = sc.num("policy.change_effect_s")          # T_eff of 07 D99 (D118)
    s.pads = {v.sysid: (float(v.spawn_enu[0]), float(v.spawn_enu[1])) for v in manifest.vehicles}
    from .geofence import from_scenario as _fence
    s.fence = _fence(sc, manifest)                       # 07 D263: the organisers' geofence, for planned points
    return s.with_line_end(line_end_s(sc, ch))


def line_end_s(sc, ch: fm.Chain) -> float:
    """When the line starts to unwind (07 D114): W3.4 wants it whole when the last site may appear
    (`sites.timing.window_s[1]`) and until it has passed over the area once more (`Chain.pass_s`). The
    last site wins over `mission.duration_s` (07 D101): the time the last drone is down is reported."""
    return float(sc.get("sites.timing.window_s")[1]) + ch.pass_s
