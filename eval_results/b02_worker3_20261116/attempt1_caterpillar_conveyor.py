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

Knowing and moving are separate (07 D81, D87). The book says which slot a drone should hold; how it
gets there is `next_position`, on the continuous chain coordinate (slot i at q = i). Every beacon
carries the sender's position. A drone moves toward its slot, never closer than R_SAFE + buffer to
the last heard position of the drone ahead and never out of radio range of the last heard position
of the member behind. Drones only move outward, so a stale position is always on the safe side: a
step ripples like a caterpillar, a hole that cannot close yet is held stretched and connected, and
no drone flies into another's slot on the strength of what it has heard. A LEAVE moves nobody until
it is older than `flood_s`: a live drone wrongly declared lost refutes it within that time. Two
rules tried first failed the protocol tests: moving as soon as a drone heard (a cascade of false
LEAVEs, 07 D81) and flying the chain as it stood `flood_s` ago (two drones in one slot for up to 5 s
at 30 % loss, 07 D85); a discrete slot hand-over deadlocks at the apron, where the drone waiting
there cannot hear the gate drone once it has moved on.
"""

from __future__ import annotations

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

    def __init__(self, n_slots: int, flood_s: float = 0.0):
        self.n0 = int(n_slots)
        self.flood_s = float(flood_s)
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

    def left(self, sysid: int) -> Event | None:
        """The latest LEAVE, not void, of any membership of this drone."""
        evs = [e for e in self.events.values() if e.kind == LEAVE and e.sysid == sysid and not self.void(e)]
        return max(evs, key=lambda e: (e.k, e.n), default=None)

    def known(self) -> frozenset:
        """The identities of the events in the log (what a beacon tells a neighbour)."""
        return frozenset(self.events)

    def subset(self, identities) -> "SlotBook":
        """The book a drone that knows only these events has."""
        b = SlotBook(self.n0, self.flood_s)
        for i in identities:
            if i in self.events:
                b.events[i] = self.events[i]
        return b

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
    def _replay(self, until: float | None = None,
                leaves_until: float | None = None) -> tuple[list[Member | None], dict[Member, float], int]:
        members: list[Member | None] = []
        exits: dict[Member, float] = {}
        n = self.n0
        for ev in sorted(self.events.values()):
            if until is not None and ev.t > until:
                break
            if ev.kind == ENTRY:
                if (ev.sysid, ev.k) in members:
                    continue
                members.insert(0, (ev.sysid, ev.k))
                if None in members[1:]:
                    members.pop(members.index(None, 1))      # the innermost hole closes; drones outside it stay
            elif ev.kind == REFUTE:
                continue
            elif ev.kind == LEAVE:
                if self.void(ev) or (leaves_until is not None and ev.t > leaves_until):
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

    def members(self, until: float | None = None, leaves_until: float | None = None) -> list[Member | None]:
        """The chain, slot 1 first; None is an empty slot. `until`: as it stood at that time;
        `leaves_until`: counting only the LEAVEs up to that time."""
        if until is not None or leaves_until is not None:
            return self._replay(until, leaves_until)[0]
        self._ensure()
        return list(self._members)

    @property
    def n_slots(self) -> int:
        self._ensure()
        return self._n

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


def target_slot(book: SlotBook, sysid: int, now: float) -> int | None:
    """The slot to fly to: the book's slot, counting a LEAVE only once it is older than `flood_s`
    (a live drone wrongly declared lost refutes it within that time, so a false LEAVE moves nobody;
    07 D87). ENTRY and RESIZE count at once."""
    for i, m in enumerate(book.members(leaves_until=now - book.flood_s)):
        if m is not None and m[0] == sysid:
            return i + 1
    return None


def gone(book: SlotBook, other: int, t_heard: float, now: float, timeout_s: float) -> bool:
    """A drone's last heard position no longer counts: it has a LEAVE older than `flood_s` and has not
    been heard since the time that LEAVE is based on (last heard + timeout)."""
    lv = book.left(other)
    return lv is not None and now >= lv.t + book.flood_s and t_heard <= lv.t - timeout_s + 1e-9


BISECT = 24          # bisection steps for the farthest allowed point (resolution of the algorithm, not a world value)


def next_position(book: SlotBook, sysid: int, q: float, claims: dict, now: float, dt: float,
                  v_mps: float, sep_m: float, reach_m: float, timeout_s: float, dist) -> float:
    """Where to be on the chain one tick from now (07 D87). `q` is the chain coordinate (slot i at
    q = i; 0 is the apron end). `claims`: sysid -> (q that drone last said it was at, None if it is in
    no slot (on a pad, or climbing out to the return layer); time heard). `dist(q1, q2)`: metres
    between two chain coordinates (the caller's geometry: `formation.slot_point` at the current sweep
    position, the apron below slot 1).

    The drone moves toward its target slot, at most `v_mps × dt` along the chain, to the farthest
    point that is
      - at least `sep_m` from the last heard position of the nearest drone ahead of it (any drone that
        says it is in the line; positions only grow, so a stale one is on the safe side), and
      - within `reach_m - v_mps × dt` of the last heard position of the nearest member behind it (the
        apron end if none): it stays in radio range of the drone that follows it, with one tick of
        travel to spare, so news reaches it and the follower's own bound keeps it clear.
    A hole the chain cannot close yet is held stretched, every hop in radio range, instead of open.
    Moving back toward the GCS (only after a refuted LEAVE) is bounded the same way from behind."""
    view = book.members(leaves_until=now - book.flood_s)
    me = next((i for i, m in enumerate(view) if m is not None and m[0] == sysid), None)
    if me is None:
        return q
    target = me + 1
    if abs(target - q) < 1e-12:
        return float(target)

    def heard_q(other: int):
        c = claims.get(other)
        if c is None or c[0] is None or gone(book, other, c[1], now, timeout_s):
            return None
        return c[0]

    # drones keep their order on the chain, so the book's order is the physical order: the drone to
    # keep clear of is the next member ahead in the book (a stale fix of one farther ahead would block
    # for nothing), and any drone still in the line that the book no longer counts (one that has not
    # heard it must exit), if heard within the timeout; the tether is to the next member behind
    ahead = None
    for m in view[me + 1:]:
        if m is not None:
            ahead = heard_q(m[0])
            if ahead is None and claims.get(m[0]) is None:
                return q                               # never heard where it is: stay
            break
    for other, (oq, t_heard) in claims.items():
        # and any drone heard ahead within the timeout, member or not: one closer than R_SAFE + buffer
        # is well inside radio range, so a fresh fix covers it even when two logs disagree
        if other != sysid and oq is not None and oq > q + 1e-9 and now - t_heard <= timeout_s:
            ahead = oq if ahead is None else min(ahead, oq)
    behind, apron_end = 0.0, True
    for m in reversed(view[:me]):
        if m is not None:
            bq = heard_q(m[0])
            if bq is None:
                return q                               # its follower's position unknown: stay
            behind, apron_end = bq, False
            break
    step = v_mps * dt
    tether = reach_m - step

    def ok(x: float) -> bool:
        if dist(q, x) > step + 1e-9:
            return False
        if x > q:
            return (ahead is None or dist(x, ahead) >= sep_m) and dist(x, behind) <= tether
        return behind <= 0.0 or dist(x, behind) >= sep_m

    if apron_end and dist(q, 0.0) > tether + 1e-9:
        # the innermost drone, out of radio range of the GCS end (the gate drone was lost): come back
        # in until it is in range again, clear of anything still taking off behind it, so the line
        # stays connected and the spare can join it. Nothing in the chain is behind it.
        floor = 0.0
        for other, (oq, t_heard) in claims.items():
            if other != sysid and oq is not None and 0.0 < oq < q and now - t_heard <= timeout_s:
                floor = max(floor, oq)

        def ok_in(x: float) -> bool:
            return dist(q, x) <= step + 1e-9 and (floor <= 0.0 or dist(x, floor) >= sep_m)

        lo, hi = q, 0.0                                # ok_in(lo) holds; find the farthest point in
        for _ in range(BISECT):
            mid = 0.5 * (lo + hi)
            lo, hi = (mid, hi) if ok_in(mid) else (lo, mid)
        return lo
    end = float(target)
    if ok(end):
        return end
    lo, hi = q, end                 # ok(lo) holds (it is where the drone is); move as far as allowed
    for _ in range(BISECT):
        mid = 0.5 * (lo + hi)
        lo, hi = (mid, hi) if ok(mid) else (lo, mid)
    return lo
