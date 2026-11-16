"""Brief B02 fourth session, step 1: the committed slot protocol (07 D81, SlotBook) flown through
the protocol harness in metres (cdawn/eval/conveyor_harness.py). No protocol change: the on-board
logic below is the old test's (tests/test_conveyor_protocol.py at 744e419), word for word where it
can be: the shared log in every beacon, silence for health.heartbeat_timeout_s -> LEAVE, refute in
time, fly the chain as it stood flood_s ago, and the old test's launch rule (at every step time the
lowest-sysid drone ready on its pad launches; global, as that test had it).

What is added is only what turns slot numbers into positions, the same as the clock pilot uses: the
two-phase step (07 D68; a drone whose flown slot changes waits climb_s, then slides along the chain
for slide_s per slot), the entrant's take-off to formation.entry_point and its entry once phase 2
is over, the leaver's climb to the return layer, the flight home on that layer and the descent.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from cdawn.autonomy import formation as fm                       # noqa: E402
from cdawn.eval.conveyor_harness import Fleet, World               # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from d81_conveyor import SlotBook                                   # noqa: E402  (the committed D81 module, copied)


class CachedBook(SlotBook):
    """SlotBook with its replay memoised (speed only: the same answers). A replay "until" u is
    valid until the log changes or u passes the next event time."""

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self._ver = 0
        self._memo = None

    def add(self, ev):
        ch = super().add(ev)
        if ch:
            self._ver += 1
        return ch

    def members(self, until=None):
        if until is None:
            return super().members()
        m = self._memo
        if m is not None and m[0] == self._ver and m[1] <= until < m[2]:
            return list(m[3])
        times = sorted(e.t for e in self.events.values())
        lo = max((x for x in times if x <= until), default=-1e18)
        hi = min((x for x in times if x > until), default=1e18)
        res = super().members(until)
        self._memo = (self._ver, lo, hi, tuple(res))
        return list(res)

    def slot_of(self, sysid, until=None):
        for i, m in enumerate(self.members(until)):
            if m is not None and m[0] == sysid:
                return i + 1
        return None


class D81Pilot:
    def __init__(self, sysid: int, w: World, flood_s: float):
        self.sysid, self.w = sysid, w
        self.book = CachedBook(w.ch.n_slots, flood_s=flood_s)
        self.flood = flood_s
        self.member = None
        self.ready_at = 0.0
        self.heard: dict[int, float] = {}
        self.watch: dict[tuple, float] = {}
        self.mode = "pad"
        self.q0 = self.q1 = 1.0
        self.ts = self.te = 0.0
        self.flown_prev = None
        self.enter_at = None
        self.alive = True
        self.pad = w.pads[sysid]
        self.zs = w.inp.search_agl_m
        self.zr = w.inp.return_agl_m

    # ---------------------------------------------------------------- on board
    def flown(self, t):
        return None if self.member is None else self.book.slot_of(self.sysid, until=t - self.flood)

    def beacon(self, t, pos):
        if getattr(self, "_wire_ver", None) != self.book._ver:          # speed only: the same log, not rebuilt
            self._wire, self._wire_ver = tuple(self.book.wire()), self.book._ver
        return (self.sysid, self._wire)

    def hear(self, t, payload):
        s, wire = payload
        last = getattr(self, "_last", None)
        if last is None:
            last = self._last = {}
        if last.get(s) is not wire:                                      # speed only: a log merged once is merged
            self.book.merge(wire)
            last[s] = wire
        self.heard[s] = t

    def after_tick(self, t, pos):
        """The old harness's per-drone logic after beacons (refute, go home, ready, watch)."""
        if self.member is not None:
            lv = self.book.leave_of(self.member)
            if lv is not None and t <= lv.t + self.flood:
                self.book.refute(t, lv)
        if self.member is not None and self.book.slot_of(self.sysid) is None:
            self.member = None
            self.go_home(pos)
            return
        if self.member is None:
            return
        f = self.flown(t)
        if f is None:
            return
        mem = self.book.members(until=t - self.flood)
        i = f - 1
        nbrs = [mem[j] for j in (i - 1, i + 1) if 0 <= j < len(mem) and mem[j] is not None]
        self.watch = {m: v for m, v in self.watch.items() if m in nbrs}
        for m in nbrs:
            start = max(self.heard.get(m[0], -1e9), self.watch.setdefault(m, t))
            if t - start > self.w.heartbeat_timeout_s:
                self.book.leave(start + self.w.heartbeat_timeout_s, m)

    def go_home(self, pos):
        if self.mode in ("pad",):
            return
        self.mode = "climb"
        self.hold_xy = (pos[0], pos[1])

    def launch(self, t, k):
        self.book.entry(t, k, self.sysid)
        self.member = (self.sysid, k)
        self.mode = "out"
        self.flown_prev = None
        self.enter_at = None

    # ---------------------------------------------------------------- positions
    def _q(self, t):
        if t <= self.ts:
            return self.q0
        if t >= self.te:
            return self.q1
        return self.q0 + (self.q1 - self.q0) * (t - self.ts) / (self.te - self.ts)

    def setpoint(self, t, pos):
        w, tm = self.w, self.w.timing
        ch, inp = w.ch, w.inp
        if self.mode == "pad":
            return (*self.pad, 0.0)
        if self.mode in ("out", "enter", "chain"):
            f = self.flown(t)
            if f is not None and f != self.flown_prev:
                if self.flown_prev is None:                   # first flown slot: enter once phase 2 is over
                    self.mode = "enter"
                    self.enter_at = t + tm.climb_s + tm.slide_s
                    self.q0 = self.q1 = float(f)
                    self.ts = self.te = t
                else:
                    q = self._q(t)
                    self.q0, self.q1 = q, float(f)
                    self.ts = t + tm.climb_s
                    self.te = self.ts + tm.slide_s * abs(self.q1 - q)
                self.flown_prev = f
        if self.mode == "out":
            if pos[2] < self.zs - 1e-6 and abs(pos[0] - self.pad[0]) < 0.5 and abs(pos[1] - self.pad[1]) < 0.5:
                return (*self.pad, self.zs)
            return (*tm.entry_xy, self.zs)
        if self.mode == "enter":
            if t < self.enter_at:
                return (*tm.entry_xy, self.zs)
            x, y = fm.slot_point(ch, fm.sweep_w(ch, inp, t)[0], self._q(t))
            if abs(pos[0] - x) < 0.5 and abs(pos[1] - y) < 0.5:
                self.mode = "chain"
            return (x, y, self.zs)
        if self.mode == "chain":
            x, y = fm.slot_point(ch, fm.sweep_w(ch, inp, t)[0], self._q(t))
            return (x, y, self.zs)
        if self.mode == "climb":
            if pos[2] >= self.zr - 1e-6:
                self.mode = "home"
            return (*self.hold_xy, self.zr)
        if self.mode == "home":
            if abs(pos[0] - self.pad[0]) < 0.05 and abs(pos[1] - self.pad[1]) < 0.05:
                self.mode = "descend"
            return (*self.pad, self.zr)
        if self.mode == "descend":
            if pos[2] <= 0.0:
                self.mode = "pad"
                self.ready_at = t + w.swap_s
            return (*self.pad, 0.0)
        raise AssertionError(self.mode)


def make_fleet(w: World, n_drones: int | None = None) -> Fleet:
    flood = w.inp.takeoff_cycle_s                     # the old test's FLOOD (apron.takeoff_cycle_s)
    sysids = sorted(w.pads)[: (n_drones or w.ch.n_slots + 6)]
    pilots = [D81Pilot(s, w, flood) for s in sysids]
    P = w.ch.period_s
    state = {"next": P}

    def hook(h, t):
        if t >= state["next"] - 1e-9:
            k = int(round(state["next"] / P))
            ready = sorted((p for p in pilots if not h.bodies[p.sysid].lost and p.member is None
                            and p.mode == "pad" and p.ready_at <= t), key=lambda p: p.sysid)
            if ready:
                ready[0].launch(state["next"], k)
            state["next"] += P
        for p in pilots:
            b = h.bodies[p.sysid]
            if not b.lost:
                p.after_tick(t, tuple(b.pos))

    def next_step(t):
        return (int(t // P) + 1) * P

    return Fleet(pilots, next_step, [hook])
