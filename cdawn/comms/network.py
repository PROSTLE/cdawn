"""Multi-hop mesh simulator (model M5): topology, ETX routing, hop-by-hop ARQ, store-and-forward.

Physical-layer simulation infrastructure. Knows nothing about sites; it carries packets.

Per tick:
  1. Topology: an edge exists if both nodes are up, d <= R_COMM (live) and `los_fn` says the
     terrain does not block. Edge BER = combine(link BER(d), operator BER, the caller's extra BER (0 since 07 D216)).
  2. Routing: Dijkstra from the GCS with ETX = 1 / (1 - PER(reference packet)) weights.
  3. Forwarding: each node sends queued packets (priority order) along the route, within its
     byte budget (link rate x dt). Each hop tries up to 1 + max_retries times; a packet that
     exhausts its retries stays at the node it reached (store-and-forward) and tries next tick.
     Packets older than TTL are dropped. Latency = queueing + sum of attempt times.
  4. Fragmentation and repetition from the link's own measurement (brief B04 step 3, 07 D149): every node counts
     its acknowledged and failed attempts on each link it sends on (forgetting old attempts) and estimates the
     link's bit-error rate from that ratio, never from the true one. A packet crosses a hop in fragments of the
     size that moves the most payload per second at the estimate, each paying the frame header; fragments
     already acknowledged stay acknowledged (selective repeat), so a hop cut short resumes where it stopped.
     A report gets the attempts it needs for `hop_target` delivery per hop (repetition), other kinds
     1 + max_retries per fragment.
"""

from __future__ import annotations

import heapq
import math
from collections import defaultdict, deque
from dataclasses import dataclass, field
from typing import Callable

import numpy as np

from ..autonomy.observations import Packet
from .link import LinkModel

PRIORITY = {"report": 0, "image": 1, "plan": 2, "candidate": 3, "telemetry": 4,
            "coverage": 5, "canopy": 6}


@dataclass
class Edge:
    d: float
    ber: float
    etx: float


@dataclass
class ClassStats:
    originated: int = 0
    delivered: int = 0
    dropped: int = 0
    attempts: int = 0
    latency_s: list = field(default_factory=list)


REPEAT_KINDS = ("report",)       # repeated until hop_target per hop (W4.1: the report's text must arrive)
MEAS_KEEP = 0.995                # weight kept per attempt in a link's delivery count (memory of about 200 attempts)
MEAS_PRIOR = 4.0                 # attempts of prior belief (all through) a new link starts with


class Network:
    def __init__(self, link: LinkModel, gcs_id: str, ttl_s: float, ref_packet_bytes: int,
                 rng: np.random.Generator):
        self.link = link
        self.gcs = gcs_id
        self.ttl = ttl_s
        self.ref_bytes = ref_packet_bytes
        self.rng = rng
        self.pos: dict[str, np.ndarray] = {}
        self.up: dict[str, bool] = {}
        self.queues: dict[str, deque] = defaultdict(deque)
        self.edges: dict[tuple[str, str], Edge] = {}
        self.adj: dict[str, list[str]] = defaultdict(list)
        self.parent: dict[str, str | None] = {}
        self.hops: dict[str, int] = {}
        self.cost: dict[str, float] = {}
        self.stats: dict[str, ClassStats] = defaultdict(ClassStats)
        self._pid = 0
        self.meas: dict[tuple[str, str], list[float]] = {}   # link -> [weighted ok, weighted tries, weighted bits]
        self._frag_cache: dict[tuple[int, int], int] = {}
        self.delivered_cb: Callable[[Packet, float], None] | None = None
        # the panel's packet loss (11 §3, brief B06 step 6): the share of attempts lost on every link, independent
        # of bit errors. 0 draws no random number, so every flight without it is unchanged
        self.loss = 0.0

    # ------------------------------------------------------------------ topology
    def rebuild(self, positions: dict[str, tuple], up: dict[str, bool], r_comm: float,
                operator_ber: float, los_fn: Callable[[np.ndarray, np.ndarray], bool],
                extra_ber_fn: Callable[[np.ndarray, np.ndarray], float] | None = None) -> None:
        self.pos = {k: np.asarray(v, float) for k, v in positions.items()}
        self.up = dict(up)
        self.edges.clear()
        self.adj = defaultdict(list)
        names = [n for n in self.pos if self.up.get(n, False)]
        P = np.array([self.pos[n] for n in names]) if names else np.zeros((0, 3))
        for a_i in range(len(names)):
            if len(names) - a_i <= 1:
                break
            d = np.linalg.norm(P[a_i + 1:] - P[a_i], axis=1)
            for off in np.nonzero(d <= r_comm)[0]:
                b_i = a_i + 1 + int(off)
                a, b = names[a_i], names[b_i]
                if not los_fn(self.pos[a], self.pos[b]):
                    continue
                dist = float(d[off])
                extra = extra_ber_fn(self.pos[a], self.pos[b]) if extra_ber_fn else 0.0
                ber = self.link.combine_ber(self.link.ber_link(dist, r_comm), operator_ber, extra)
                per = self.link.per(ber, self.ref_bytes)
                per = self.lossy(per)
                etx = 1.0 / max(1.0 - per, 1e-6)
                e = Edge(dist, ber, etx)
                self.edges[(a, b)] = e
                self.edges[(b, a)] = e
                self.adj[a].append(b)
                self.adj[b].append(a)
        self._route()

    def _route(self) -> None:
        self.parent = {}
        self.hops = {}
        self.cost = {}
        if not self.up.get(self.gcs, False):
            return
        dist = {self.gcs: 0.0}
        hops = {self.gcs: 0}
        par: dict[str, str | None] = {self.gcs: None}
        pq = [(0.0, self.gcs)]
        while pq:
            c, n = heapq.heappop(pq)
            if c > dist.get(n, math.inf):
                continue
            for m in self.adj[n]:
                nc = c + self.edges[(n, m)].etx
                if nc < dist.get(m, math.inf) - 1e-12:
                    dist[m] = nc
                    par[m] = n
                    hops[m] = hops[n] + 1
                    heapq.heappush(pq, (nc, m))
        self.parent, self.hops, self.cost = par, hops, dist

    def connected(self, node: str) -> bool:
        return node in self.parent

    def path_to_gcs(self, node: str) -> list[str]:
        if node not in self.parent:
            return []
        path = [node]
        while path[-1] != self.gcs:
            path.append(self.parent[path[-1]])
        return path

    def neighbours(self, node: str) -> list[str]:
        return list(self.adj.get(node, []))

    # ------------------------------------------------------------------ traffic
    def send(self, pkt: Packet) -> None:
        self._pid += 1
        pkt.pid = self._pid
        self.stats[pkt.kind].originated += 1
        self.queues[pkt.src].append(pkt)

    def _next_hop(self, at: str, dst: str) -> str | None:
        if dst == self.gcs:
            return self.parent.get(at)
        path = self.path_to_gcs(dst)            # dst ... GCS
        if not path or at not in path:
            # at is not on the GCS->dst path (e.g. stranded mid-route): go toward the GCS first
            return self.parent.get(at) if at != self.gcs else None
        k = path.index(at)
        return path[k - 1] if k > 0 else None

    def step(self, t: float, dt: float) -> None:
        budget = self.link.link_rate_bps * dt / 8.0
        for node in list(self.queues.keys()):
            q = self.queues[node]
            if not q:
                continue
            if not self.up.get(node, False):
                continue
            items = sorted(q, key=lambda p: (PRIORITY.get(p.kind, 9), p.t_created))
            q.clear()
            spent = 0.0
            keep = []
            for pkt in items:
                if t - pkt.t_created > self.ttl:
                    self.stats[pkt.kind].dropped += 1
                    continue
                if spent >= budget:
                    keep.append(pkt)
                    continue
                at, lat = node, pkt.meta.get("lat", 0.0)
                moved = False
                while at != pkt.dst:
                    nxt = self._next_hop(at, pkt.dst)
                    if nxt is None or (at, nxt) not in self.edges:
                        break
                    ok, dl, ds = self._hop(pkt, at, nxt)
                    lat += dl
                    spent += ds
                    if not ok:
                        break
                    at, moved = nxt, True
                    # the nodes it has passed, for the mission log's relay order (07 D241); read by no decision
                    pkt.meta.setdefault("route", [pkt.src]).append(nxt)
                pkt.meta["lat"] = lat
                if at == pkt.dst:
                    st = self.stats[pkt.kind]
                    st.delivered += 1
                    t_rx = t + lat
                    st.latency_s.append(t_rx - pkt.t_created)
                    if self.delivered_cb:
                        self.delivered_cb(pkt, t_rx)
                elif at != node:
                    self.queues[at].append(pkt)   # stored at the furthest node reached
                else:
                    keep.append(pkt)
                _ = moved
            q.extend(keep)

    def lossy(self, per: float) -> float:
        """A frame's loss probability with the panel's packet loss on top (one draw, as before); `per` itself, not
        recomputed, while the panel's loss is 0."""
        return per if self.loss <= 0.0 else 1.0 - (1.0 - per) * (1.0 - self.loss)

    def ber_estimate(self, a: str, b: str) -> float:
        """The link's bit-error rate as node `a` measures it from its own attempts to `b` (0 before any)."""
        m = self.meas.get((a, b))
        return 0.0 if m is None else self.link.ber_from_ratio(m[0], m[1], m[2] / max(m[1], 1e-9))

    def beacon_plan(self, node: str, full_bytes: int, lean_bytes: int, tick_target: float,
                    max_repeats: int) -> tuple[int, int]:
        """The beacon `node` broadcasts this step, from its own measured links (07 D149): the full beacon once while
        it would reach a neighbour with probability `tick_target` a step at the measured rate; else the lean
        beacon, repeated until it would (at most `max_repeats` times). Broadcasts are not acknowledged, so the
        measurement is the one its acknowledged traffic gives."""
        ests = sorted(self.ber_estimate(a, b) for (a, b) in self.meas if a == node)
        est = ests[len(ests) // 2] if ests else 0.0
        if 1.0 - self.link.per(est, full_bytes) >= tick_target:
            return full_bytes, 1
        per = self.link.per(est, lean_bytes)
        if per >= 1.0:
            return lean_bytes, max_repeats
        k = math.ceil(math.log(1.0 - tick_target) / math.log(per)) if per > 0.0 else 1
        return lean_bytes, int(min(max(k, 1), max_repeats))

    def _count(self, a: str, b: str, ok: bool, nbytes: int) -> None:
        m = self.meas.get((a, b))
        if m is None:
            m = self.meas[(a, b)] = [MEAS_PRIOR, MEAS_PRIOR, MEAS_PRIOR * 8 * nbytes]
        m[0] = m[0] * MEAS_KEEP + (1.0 if ok else 0.0)
        m[1] = m[1] * MEAS_KEEP + 1.0
        m[2] = m[2] * MEAS_KEEP + 8 * nbytes

    def _hop(self, pkt: Packet, a: str, b: str) -> tuple[bool, float, float]:
        """One packet over one hop, in fragments sized from `a`'s own measurement of the link. Returns
        (whole packet across, time spent, bytes sent). Fragments acknowledged stay acknowledged."""
        hdr = self.link.header_bytes
        payload = max(pkt.nbytes - hdr, 1)
        est = self.ber_estimate(a, b)
        key = (int(round(math.log10(max(est, 1e-12)) * 20)), payload)
        f = self._frag_cache.get(key)
        if f is None:
            f = self._frag_cache[key] = self.link.fragment_payload(est, payload)
        prog = pkt.meta.get("hop")
        done = prog[2] if prog is not None and prog[0] == a and prog[1] == b else 0
        true_ber = self.edges[(a, b)].ber
        dt = sent = 0.0
        base = 1 + self.link.max_retries
        while done < payload:
            take = min(f, payload - done)
            nb = pkt.nbytes if take >= payload else take + hdr
            per = self.link.per(true_ber, nb)
            tries = (self.link.attempts_for(self.link.per(est, nb), base, -(-payload // f))
                     if pkt.kind in REPEAT_KINDS else base)
            ok = False
            for _ in range(tries):
                pkt.attempts += 1
                self.stats[pkt.kind].attempts += 1
                dt += self.link.tx_time_s(nb)
                sent += nb
                ok = self.rng.random() >= per and (self.loss <= 0.0 or self.rng.random() >= self.loss)
                self._count(a, b, ok, nb)
                if ok:
                    break
            if not ok:
                pkt.meta["hop"] = (a, b, done)
                return False, dt, sent
            done += take
        pkt.meta.pop("hop", None)
        return True, dt, sent

    def drop_node_queue(self, node: str) -> int:
        """A node died: everything it was carrying is lost."""
        q = self.queues.pop(node, deque())
        for p in q:
            self.stats[p.kind].dropped += 1
        return len(q)

    def queued_bytes(self, node: str | None = None, kinds: tuple[str, ...] | None = None) -> int:
        qs = [self.queues[node]] if node else list(self.queues.values())
        return sum(p.nbytes for q in qs for p in q if kinds is None or p.kind in kinds)

    def queued_count(self, kinds: tuple[str, ...]) -> int:
        return sum(1 for q in self.queues.values() for p in q if p.kind in kinds)

    def summary(self) -> dict:
        out = {}
        for k, s in self.stats.items():
            lat = np.array(s.latency_s[-2000:]) if s.latency_s else np.array([])
            out[k] = {"originated": s.originated, "delivered": s.delivered, "dropped": s.dropped,
                      "pdr": (s.delivered / s.originated) if s.originated else None,
                      "lat_p50_ms": float(np.percentile(lat, 50) * 1000) if lat.size else None,
                      "lat_p95_ms": float(np.percentile(lat, 95) * 1000) if lat.size else None}
        return out
