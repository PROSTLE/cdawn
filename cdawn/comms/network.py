"""Multi-hop mesh simulator (model M5): topology, ETX routing, hop-by-hop ARQ, store-and-forward.

Physical-layer simulation infrastructure. Knows nothing about sites; it carries packets.

Per tick:
  1. Topology: an edge exists if both nodes are up, d <= R_COMM (live) and `los_fn` says the
     terrain does not block. Edge BER = combine(link BER(d), operator BER, interference BER).
  2. Routing: Dijkstra from the GCS with ETX = 1 / (1 - PER(reference packet)) weights.
  3. Forwarding: each node sends queued packets (priority order) along the route, within its
     byte budget (link rate x dt). Each hop tries up to 1 + max_retries times; a packet that
     exhausts its retries stays at the node it reached (store-and-forward) and tries next tick.
     Packets older than TTL are dropped. Latency = queueing + sum of attempt times.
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
        self.delivered_cb: Callable[[Packet, float], None] | None = None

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
                    per = self.link.per(self.edges[(at, nxt)].ber, pkt.nbytes)
                    ok = False
                    for _ in range(1 + self.link.max_retries):
                        pkt.attempts += 1
                        self.stats[pkt.kind].attempts += 1
                        lat += self.link.tx_time_s(pkt.nbytes)
                        spent += pkt.nbytes
                        if self.rng.random() >= per:
                            ok = True
                            break
                    if not ok:
                        break
                    at, moved = nxt, True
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
