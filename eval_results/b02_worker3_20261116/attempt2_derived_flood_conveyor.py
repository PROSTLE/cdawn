"""Conveyor line, on board: who holds which slot (brief B02 Part 2, "Slots and steps"; 00 §4, 07 D60-D63).

`formation.py` says where slot i is at time t. This module says which drone holds slot i, from what
each drone has heard, with no GCS and with lost packets. No state outside a `SlotBook`, no I/O.

Every drone keeps the same small event log and computes the slots by replaying it:

    ENTRY (k, sysid)    launch number k on the step clock: the entrant takes slot 1; the drones
                        inside the innermost hole move one slot outward (with no hole, every drone
                        does, and the one pushed beyond the last slot exits). Brief: "entry step".
    LEAVE (sysid, k)    the member that entered at launch k is gone (silent for
                        health.heartbeat_timeout_s, or leaving early on energy). Every drone inside
                        its slot g moves one slot outward and slot 1 becomes a hole that the next
                        entry fills. Brief: "repair step: every drone with a slot number below g adds
                        one; a spare takes off into slot 1".
    REFUTE (sysid, k)   the member said to have left is still flying: a LEAVE is void if its member
                        refutes it no later than `flood_s` after the LEAVE's time, that is before
                        anyone has moved for it (with 30 % of beacons lost a live neighbour is often
                        silent for a whole heartbeat timeout; protocol tests). A member that hears its
                        own LEAVE later than that accepts it and goes home.
    RESIZE (n)          the live parameters changed the number of slots: more slots open as holes at
                        slot 1 (spares launch into them; the chain moves outward), fewer trim the far
                        end (the far-end drones exit). Brief: "Live changes".

The log is a set, so receiving an event twice changes nothing (steps are idempotent), and merging two
logs is a union with one rule per identity: a LEAVE keeps the earliest time anyone gave it, an ENTRY
with launch number k keeps the lowest sysid (two drones that both launched as k: the other one is not
in the chain and goes home; a clash, logged by the caller). Replay order is (time, kind, sysid), so
every drone with the same log has the same slots and two drones can never hold the same slot. A drone
that hears a longer log (the step counter in its beacon) merges it and recomputes: that is catch-up.

Times are GPS seconds; an ENTRY's time is its step time on the clock, a LEAVE's is the last time the
member was heard plus the heartbeat timeout (the earliest anyone could declare it), so the replay order
does not depend on who noticed first.

Knowing and moving are separate (07 D81, D87). A drone flies the chain as it stood `flood_s` ago
(`members(until=t - flood_s)`), so every step starts at the same moment on every drone, `flood_s`
after the event, once the news has had that long to flood the chain. `flood_s` is derived, not
chosen (`flood_time_s`): the time within which news crosses the whole chain, and a refutation comes
back, at the beacon loss the protocol is built for, except with a stated small probability. With a
value that merely happened to be near (19 s, the take-off cycle) two drones flew one slot for up to
5 s in every run at 30 % loss (07 D85). A drone that moved as soon as it
heard would leave radio range of an inner neighbour that had not heard yet; each would then declare
the other lost (the cascade the protocol tests found).
"""

from __future__ import annotations

import math
from dataclasses import dataclass

LEAVE, RESIZE, ENTRY, REFUTE = 0, 1, 2, 3   # replay order at equal times: a leave before a resize before an entry
KIND_NAME = {LEAVE: "leave", RESIZE: "resize", ENTRY: "entry", REFUTE: "refute"}


@dataclass(frozen=True, order=True)
class Event:
    t: float            # GPS time at which it takes effect
    kind: int           # LEAVE, RESIZE or ENTRY
    sysid: int          # ENTRY: the entrant; LEAVE: the member gone; RESIZE: -1
    k: int              # ENTRY and LEAVE: the launch number of the membership; RESIZE: the new number of slots
    n: int = 0          # LEAVE and REFUTE: how many times this membership was refuted before (a live drone
                        # refutes a false LEAVE; if it dies later, that is a new LEAVE, not the voided one)

    @property
    def identity(self) -> tuple:
        if self.kind == ENTRY:
            return (ENTRY, self.k)
        if self.kind in (LEAVE, REFUTE):
            return (self.kind, self.sysid, self.k, self.n)
        return (RESIZE, self.t)

    def wins_over(self, other: "Event") -> bool:
        """Of two events with the same identity, the one every drone keeps."""
        if self.kind == ENTRY:
            return self.sysid < other.sysid
        if self.kind in (LEAVE, REFUTE):
            return self.t < other.t
        return self.k < other.k                 # two resizes at one instant: the smaller line (cannot break a rule)

    def to_wire(self) -> tuple:
        return (round(self.t, 3), self.kind, self.sysid, self.k, self.n)

    @staticmethod
    def from_wire(w) -> "Event":
        return Event(float(w[0]), int(w[1]), int(w[2]), int(w[3]), int(w[4]) if len(w) > 4 else 0)


Member = tuple[int, int]                 # (sysid, launch number k)


class SlotBook:
    """One drone's view of the chain. `n_slots` is the number of slots at the start (the analyser's
    `Chain.n_slots`); later changes arrive as RESIZE events."""

    def __init__(self, n_slots: int, flood_s: float = 0.0, timeout_s: float = 0.0):
        self.n0 = int(n_slots)
        self.flood_s = float(flood_s)
        self.timeout_s = float(timeout_s)
        self.events: dict[tuple, Event] = {}
        self._members: list[Member | None] | None = None
        self._exits: dict[Member, float] = {}

    # ------------------------------------------------------------------ the log
    def add(self, ev: Event) -> bool:
        """Merge one event; True if the log changed."""
        old = self.events.get(ev.identity)
        if old is not None and (old == ev or not ev.wins_over(old)):
            return False
        self.events[ev.identity] = ev
        self._members = None
        return True

    def merge(self, events) -> bool:
        changed = False
        for ev in events:
            changed |= self.add(ev if isinstance(ev, Event) else Event.from_wire(ev))
        return changed

    def entry(self, t: float, k: int, sysid: int) -> bool:
        return self.add(Event(float(t), ENTRY, int(sysid), int(k)))

    def _refutes(self, member: Member) -> int:
        return sum(1 for e in self.events.values() if e.kind == REFUTE and (e.sysid, e.k) == tuple(member))

    def leave(self, t: float, member: Member) -> bool:
        return self.add(Event(float(t), LEAVE, int(member[0]), int(member[1]), self._refutes(member)))

    def refute(self, t: float, leave: Event) -> bool:
        """The member of `leave` is still flying: void it (if in time, see `void`)."""
        return self.add(Event(float(t), REFUTE, leave.sysid, leave.k, leave.n))

    def leave_of(self, member: Member) -> Event | None:
        """The member's latest LEAVE that is not void, if any."""
        evs = [e for e in self.events.values() if e.kind == LEAVE and (e.sysid, e.k) == tuple(member)
               and not self.void(e)]
        return max(evs, key=lambda e: e.n, default=None)

    def void(self, ev: Event) -> bool:
        """A LEAVE its member refuted before anyone moved for it."""
        r = self.events.get((REFUTE, ev.sysid, ev.k, ev.n))
        return r is not None and r.t <= ev.t + self.flood_s

    def resize(self, t: float, n_slots: int) -> bool:
        return self.add(Event(float(t), RESIZE, -1, int(n_slots)))

    @property
    def counter(self) -> int:
        """The step counter broadcast in the beacon: how many events this drone has."""
        return len(self.events)

    def wire(self) -> list[tuple]:
        return [e.to_wire() for e in sorted(self.events.values())]

    # ------------------------------------------------------------------ the replay
    def effective(self, ev: Event) -> float:
        """When the event moves anyone: `flood_s` after it, or, if it happened while a lost drone's gap
        cut the chain in two (from its last hearing minus `flood_s` until the inner side closes the
        gap, `flood_s` after the LEAVE), `flood_s` after that gap has closed (07 D87). Until the gap
        closes, news from one side cannot reach the other; both sides know the LEAVE (each neighbour
        of the lost drone declares it), so both delay the same events."""
        eff = ev.t + self.flood_s
        for lv in self.events.values():
            if lv.kind != LEAVE or lv is ev or self.void(lv):
                continue
            gone_at = self.exited((lv.sysid, lv.k))
            if gone_at is not None and gone_at <= lv.t:
                continue                       # it had already left the line: no gap
            if lv.t - self.timeout_s - self.flood_s <= ev.t <= lv.t + self.flood_s:
                eff = max(eff, lv.t + 2.0 * self.flood_s)
        return eff

    def _replay(self, until: float | None = None,
                flown_at: float | None = None) -> tuple[list[Member | None], dict[Member, float], int]:
        members: list[Member | None] = []
        exits: dict[Member, float] = {}
        n = self.n0
        for ev in sorted(self.events.values()):
            if until is not None and ev.t > until:
                break
            if flown_at is not None and self.effective(ev) > flown_at:
                continue
            if ev.kind == ENTRY:
                if (ev.sysid, ev.k) in members:
                    continue
                members.insert(0, (ev.sysid, ev.k))
                if None in members[1:]:
                    members.pop(members.index(None, 1))      # the innermost hole closes; drones outside it stay
            elif ev.kind == REFUTE:
                continue
            elif ev.kind == LEAVE:
                if self.void(ev):
                    continue
                m = (ev.sysid, ev.k)
                if m in members:
                    members.remove(m)
                    members.insert(0, None)
            else:
                if ev.k > n:
                    members[0:0] = [None] * (ev.k - n)
                n = ev.k
            while len(members) > n:                           # beyond the last slot: it exits
                m = members.pop()
                if m is not None:
                    exits[m] = ev.t
        return members, exits, n

    def _ensure(self) -> None:
        if self._members is None:
            self._members, self._exits, self._n = self._replay()

    def members(self, until: float | None = None) -> list[Member | None]:
        """The chain, slot 1 first; None is an empty slot. `until`: as it stood at that time."""
        if until is not None:
            return self._replay(until)[0]
        self._ensure()
        return list(self._members)

    @property
    def n_slots(self) -> int:
        self._ensure()
        return self._n

    def flown(self, now: float) -> list[Member | None]:
        """The chain as it is flown at `now`: every event counted from its `effective` time."""
        return self._replay(flown_at=now)[0]

    def flown_slot(self, sysid: int, now: float) -> int | None:
        for i, m in enumerate(self.flown(now)):
            if m is not None and m[0] == sysid:
                return i + 1
        return None

    def slot_of(self, sysid: int, until: float | None = None) -> int | None:
        """1-based slot of the drone, or None if it holds none (not entered, exited, or left)."""
        for i, m in enumerate(self.members(until)):
            if m is not None and m[0] == sysid:
                return i + 1
        return None

    def member_of(self, sysid: int) -> Member | None:
        self._ensure()
        return next((m for m in self._members if m is not None and m[0] == sysid), None)

    def exited(self, member: Member) -> float | None:
        """When the member was pushed beyond the last slot (its exit step), or None."""
        self._ensure()
        return self._exits.get(member)

    def holes(self) -> list[int]:
        self._ensure()
        return [i + 1 for i, m in enumerate(self._members) if m is None]

    def next_launch(self) -> int:
        """The next free launch number: one more than any entry heard."""
        return 1 + max((e.k for e in self.events.values() if e.kind == ENTRY), default=0)


def flood_time_s(n_hops: int, beacon_s: float, loss: float, miss: float) -> float:
    """Time within which news travels `n_hops` hops, one hop per beacon that gets through, except with
    probability `miss` (07 D87). Each hop takes a geometric number of beacons (each lost with
    probability `loss`, independently), so the total is negative binomial: the news has crossed after
    k beacons iff at least `n_hops` of k beacons got through. For the conveyor, `n_hops` is the
    number of slots plus two: an ENTRY crosses from the apron to the far end, and a REFUTE must come
    back to everyone a LEAVE reached (one hop to the drone declared lost, one back, then the chain)."""
    p = 1.0 - loss
    if n_hops <= 0:
        return 0.0
    if p <= 0.0:
        return math.inf
    k = n_hops
    while True:
        # P(fewer than n_hops successes in k trials)
        fail = sum(math.comb(k, j) * p ** j * loss ** (k - j) for j in range(n_hops))
        if fail <= miss:
            return k * beacon_s
        k += 1

