"""Brief B02 Part 2, gate item 2: the on-board slot protocol (cdawn/autonomy/conveyor.py).

A drone lost at each slot in turn, a drone lost during a step, two lost at once, 30 % of beacons
dropped, no GCS at all. At EVERY tick no two drones fly the same slot (`Harness.clashes` stays zero,
07 D85); afterwards slot numbers are unique and contiguous from 1, and every drone flies the slot the
chain agrees it holds.

The harness gives each drone only what it would have on board: its own SlotBook, the beacons it
hears (a beacon reaches drones within one slot of the sender, as at the analyser's hop spacing;
drones on the apron hear the gate drone in slot 1 and each other), and the GPS clock. Launches
follow the step clock with no GCS: at every step time the lowest-sysid drone ready on its pad
launches (brief: "if no plan has arrived ... pad drones apply the same clock rule themselves,
lowest sysid first"). Silence for health.heartbeat_timeout_s makes a neighbour declare a LEAVE.
The period, the number of slots and the timeout come from the scenario and the analyser.
"""

from __future__ import annotations

import random
from dataclasses import replace

import pytest

from cdawn.autonomy import formation as fm
from cdawn.autonomy.conveyor import ENTRY, LEAVE, Event, SlotBook, flood_time_s
from cdawn.config import load_params, load_scenario, parse_manifest
from cdawn.twin.sim import make_manifest
from cdawn.twin.world import build_world

SC = load_scenario("uavsim_forest_500")
EP = load_params()
WORLD = build_world(SC, 1)
MANIFEST = parse_manifest(make_manifest(SC, WORLD, len(WORLD.pads)), "<test>")
TIMEOUT = SC.num("health.heartbeat_timeout_s")
BEACON = 1.0 / SC.num("comms.telemetry_hz")
CHAIN = fm.design(fm.inputs_from_scenario(SC, MANIFEST, EP.r_comm_m, EP.r_safe_m, EP.t_max_battery_s))
TURNAROUND = SC.num("apron.landing_budget_s") + SC.num("vehicle.battery_swap_s")   # home -> ready again
CLIMB = (EP.r_safe_m + SC.num("policy.separation_buffer_m")) / SC.num("vehicle.climb_max_mps")  # to the return layer
DESIGN_LOSS = SC.num("policy.conveyor_design_loss")
# every drone flies the chain as it stood this long ago (conveyor.py, 07 D87)
FLOOD = flood_time_s(CHAIN.n_slots + 2, 1.0 / SC.num("comms.telemetry_hz"), DESIGN_LOSS,
                     SC.num("policy.conveyor_flood_miss"))
REACH = 1.0 / SC.num("policy.relay_spacing_fraction")   # radio range in slots: R_COMM / hop


class Drone:
    def __init__(self, sysid: int, n_slots: int):
        self.sysid = sysid
        self.book = SlotBook(n_slots, flood_s=FLOOD, timeout_s=TIMEOUT)
        self.alive = True
        self.member = None              # (sysid, k) while it believes it is in the chain
        self.ready_at = 0.0             # on its pad and charged from this time
        self.heard: dict[int, float] = {}
        self.watch: dict[tuple, float] = {}
        self.climb_pos = 0
        self.home_at = -float("inf")

    def flown(self, t):
        """The slot it flies at time t (SlotBook.flown: every event counted from its effective time)."""
        return None if self.member is None else self.book.flown_slot(self.sysid, t)

    @property
    def slot(self):
        return None if self.member is None else self.book.slot_of(self.sysid)

    def position(self, t):
        """Where it is: the slot it flies (0 until its entry step takes effect: on the apron);
        the slot it climbs out over for CLIMB s after leaving; 0 on the apron; None on its way home."""
        if self.member is not None:
            return self.flown(t) or 0
        if self.climb_pos and t - self.home_at < CLIMB:
            return self.climb_pos
        return 0 if self.ready_at != float("inf") else None


class Harness:
    def __init__(self, n_drones: int, seed: int = 1, drop: float = 0.0, period: float | None = None,
                 n_slots: int | None = None):
        assert CHAIN.feasible
        self.n = n_slots or CHAIN.n_slots
        self.period = period or CHAIN.period_s
        self.rng = random.Random(seed)
        self.drop = drop
        self.drones = [Drone(100 + i, self.n) for i in range(n_drones)]
        self.t = 0.0
        self.clashes = 0               # drone-ticks in which two drones flew one slot (ground truth)
        assert FLOOD < self.period, (FLOOD, self.period)   # a step must take effect before the next
        self.refuted = 0
        self.next_step = self.period

    def by_sysid(self, s):
        return next(d for d in self.drones if d.sysid == s)

    def kill(self, sysid: int):
        self.by_sysid(sysid).alive = False

    def chain_drones(self):
        return [d for d in self.drones if d.alive and d.member is not None]

    def tick(self):
        t = self.t = round(self.t + BEACON, 6)
        if t >= self.next_step - 1e-9:                 # the step clock: one launch per period
            k = int(round(self.next_step / self.period))
            ready = sorted((d for d in self.drones if d.alive and d.member is None and d.ready_at <= t),
                           key=lambda d: d.sysid)
            if ready:
                d = ready[0]
                d.book.entry(self.next_step, k, d.sysid)
                d.member = (d.sysid, k)
            self.next_step += self.period
        # beacons: each alive drone's log reaches drones within one slot of it
        pos = {d.sysid: d.position(t) for d in self.drones if d.alive}
        for s in self.drones:
            if not s.alive or pos[s.sysid] is None:
                continue
            wire = s.book.wire()
            for r in self.drones:
                if r is s or not r.alive or pos[r.sysid] is None:
                    continue
                if abs(pos[r.sysid] - pos[s.sysid]) > REACH or self.rng.random() < self.drop:
                    continue
                r.book.merge(wire)
                r.heard[s.sysid] = t
                if pos[r.sysid] == pos[s.sysid] and pos[r.sysid] != 0:
                    self.clashes += 1                  # two drones flying one slot: resolved by the merge
        for d in self.drones:
            if not d.alive:
                continue
            # said to have left while still flying: refute it in time, before anyone moves for it
            if d.member is not None:
                lv = d.book.leave_of(d.member)
                if lv is not None and t <= lv.t + FLOOD:
                    d.book.refute(t, lv)
                    self.refuted += 1
            # a drone that is no longer in the chain it hears goes home (exit, or lost a launch clash)
            # once that takes effect: until then it flies its slot. It climbs out over it still
            # beaconing, so its neighbours do not take it for lost
            if d.member is not None and d.book.slot_of(d.sysid) is None and d.flown(t) is None:
                d.climb_pos = d.position(t)
                d.member = None
                d.ready_at = float("inf")
                d.home_at = t
                continue
            if d.member is None and d.ready_at == float("inf") and t - d.home_at >= TURNAROUND:
                d.ready_at = t
            if d.member is None:
                continue
            # watch the neighbours its own book says it has; silence past the timeout is a LEAVE
            mem = d.book.flown(t)                           # who is next to it now
            if d.flown(t) is None:
                continue                                    # entered, not yet flying its slot
            i = d.flown(t) - 1
            nbrs = [mem[j] for j in (i - 1, i + 1) if 0 <= j < len(mem) and mem[j] is not None]
            d.watch = {m: v for m, v in d.watch.items() if m in nbrs}   # a new neighbour is watched from now
            for m in nbrs:
                start = max(d.heard.get(m[0], -1e9), d.watch.setdefault(m, t))
                if t - start > TIMEOUT:
                    d.book.leave(start + TIMEOUT, m)
        # ground truth, every tick: no two drones fly one slot (07 D85)
        flying = sorted((d.flown(t), d.sysid) for d in self.chain_drones() if d.flown(t) is not None)
        slots = [f for f, _ in flying]
        if len(slots) != len(set(slots)):
            self.clashes += len(slots) - len(set(slots))
            raise AssertionError(f"t={t}: two drones fly one slot: {flying}")

    def run(self, seconds: float):
        end = self.t + seconds
        while self.t < end - 1e-9:
            self.tick()

    def run_until_step(self, extra: float = 0.0):
        self.run(self.next_step - self.t + extra)

    # ------------------------------------------------------------------ the gate's checks
    def check(self):
        """Every drone in the chain flies the same chain, slots are unique and contiguous from 1 to
        n, and every drone flies the slot that chain gives it. "Flies" is the chain as it stood
        FLOOD ago (conveyor.py, 07 D81): an event younger than that (a false LEAVE and its REFUTE,
        frequent with 30 % of beacons lost) has moved nobody yet. Checked between the moment the
        last step took effect (FLOOD after it) and the next step; `tick` has asserted at every tick
        that no two drones flew one slot."""
        mid = self.next_step - (self.period - FLOOD) / 2.0
        self.run(mid - self.t if mid > self.t else mid + self.period - self.t)
        t = self.t
        ds = [d for d in self.chain_drones() if d.flown(t) is not None]
        views = {tuple(d.book.flown(t)) for d in ds}
        assert len(views) == 1, f"drones fly different chains: {views}"
        mem = list(next(iter(views)))
        assert None not in mem and len(mem) == self.n, mem
        slots = sorted(d.flown(t) for d in ds)
        assert slots == list(range(1, self.n + 1)), slots
        for d in ds:
            assert mem[d.flown(t) - 1][0] == d.sysid
        assert self.clashes == 0
        return mem


def full_harness(**kw) -> Harness:
    h = Harness(n_drones=CHAIN.n_slots + 6, **kw)
    h.run(h.period * (h.n + 2))
    h.check()
    return h


def settle(h: Harness, steps: int = 3):
    """Long enough for the repair to flood and for spares to refill every hole."""
    h.run(h.period * steps)


# ---------------------------------------------------------------------------------------- the book
def test_entry_shifts_everyone_and_the_far_drone_exits():
    b = SlotBook(3)
    for k, s in enumerate((1, 2, 3), start=1):
        b.entry(10.0 * k, k, s)
    assert b.members() == [(3, 3), (2, 2), (1, 1)]
    b.entry(40.0, 4, 4)
    assert b.members() == [(4, 4), (3, 3), (2, 2)]
    assert b.slot_of(1) is None and b.exited((1, 1)) == 40.0


def test_repair_moves_only_the_inner_drones_and_a_spare_fills_slot_1():
    b = SlotBook(4)
    for k in range(1, 5):
        b.entry(10.0 * k, k, k)                     # slots: 4 3 2 1
    b.leave(45.0, (3, 3))                            # slot 2 is gone
    assert b.members() == [None, (4, 4), (2, 2), (1, 1)]
    b.entry(50.0, 5, 9)
    assert b.members() == [(9, 5), (4, 4), (2, 2), (1, 1)]
    assert b.exited((1, 1)) is None                  # a repair does not push anyone out


def test_steps_are_idempotent_and_order_free():
    rng = random.Random(3)
    events = [Event(10.0 * k, ENTRY, k, k) for k in range(1, 9)] + [Event(55.0, LEAVE, 3, 3),
                                                                      Event(56.0, LEAVE, 6, 6)]
    ref = SlotBook(5)
    ref.merge(events)
    for _ in range(20):
        b = SlotBook(5)
        evs = events * 2
        rng.shuffle(evs)
        for e in evs:
            b.add(e)
        assert b.members() == ref.members() and b.counter == ref.counter


def test_launch_clash_keeps_the_lowest_sysid_and_an_early_leave_wins():
    a, b = SlotBook(3), SlotBook(3)
    a.entry(10.0, 1, 7)
    b.entry(10.0, 1, 5)
    a.merge(b.wire()), b.merge(a.wire())
    assert a.members() == b.members() == [(5, 1)]
    a.leave(30.0, (5, 1))
    b.leave(28.0, (5, 1))
    a.merge(b.wire())
    assert a.events[(LEAVE, 5, 1, 0)].t == 28.0


def test_resize_opens_holes_at_the_gate_and_trims_the_far_end():
    b = SlotBook(3)
    for k in range(1, 4):
        b.entry(10.0 * k, k, k)
    b.resize(35.0, 5)
    assert b.members() == [None, None, (3, 3), (2, 2), (1, 1)]
    b.resize(36.0, 2)
    assert b.members() == [None, None] and b.exited((1, 1)) == 36.0 and b.slot_of(3) is None


# ---------------------------------------------------------------------------------------- the protocol
def test_chain_fills_from_the_clock_with_no_gcs():
    """No GCS at any point: the chain fills one launch per period and holds."""
    h = full_harness()
    h.run(h.period * 4)                              # four more rotations: exits, re-entries
    h.check()


@pytest.mark.parametrize("slot", range(1, CHAIN.n_slots + 1))
def test_drone_lost_at_each_slot(slot):
    h = full_harness(seed=slot)
    h.run(h.period / 3)
    victim = next(d for d in h.chain_drones() if d.slot == slot)
    h.kill(victim.sysid)
    settle(h)
    mem = h.check()
    assert all(m[0] != victim.sysid for m in mem)


def test_drone_lost_during_a_step():
    """Lost right after an entry, before the step has reached it."""
    h = full_harness(seed=11)
    h.run_until_step(extra=BEACON)
    victim = max(h.chain_drones(), key=lambda d: d.slot)    # the far end hears the step last
    h.kill(victim.sysid)
    settle(h)
    h.check()


def test_two_lost_at_once():
    h = full_harness(seed=12)
    h.run(h.period / 2)
    mid = h.n // 2
    for d in [d for d in h.chain_drones() if d.slot in (mid, mid + 1)]:
        h.kill(d.sysid)
    settle(h)
    h.check()


@pytest.mark.parametrize("seed", range(20, 25))
def test_thirty_percent_of_beacons_dropped(seed):
    """Several seeds: with 30 % lost a live neighbour is often silent for a whole heartbeat timeout,
    so false LEAVEs happen in every run and must be refuted before anyone moves (conveyor.py)."""
    h = full_harness(seed=seed, drop=0.3)
    h.run(h.period / 3)
    h.kill(next(d for d in h.chain_drones() if d.slot == h.n // 2).sysid)
    settle(h, steps=4)
    h.check()


def test_three_hundred_seconds_without_gcs_and_with_losses():
    """300 s with no GCS (there is none in the harness), losses and dropped beacons."""
    h = full_harness(seed=14, drop=0.3)
    t0 = h.t
    h.kill(next(d for d in h.chain_drones() if d.slot == 2).sysid)
    h.run(100.0)
    h.kill(next(d for d in h.chain_drones() if d.slot == h.n - 1).sysid)
    h.run(max(300.0 - (h.t - t0), 0.0))
    settle(h)
    h.check()
