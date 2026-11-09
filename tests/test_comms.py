"""Mesh checks: range limit, multi-hop routing, store-and-forward (06 B2.5)."""

import numpy as np

from cdawn.autonomy.observations import Packet
from cdawn.comms.link import LinkModel
from cdawn.comms.network import Network
from cdawn.config import load_scenario

SC = load_scenario("forest_1km")
LOS = lambda a, b: True


def net():
    n = Network(LinkModel.from_scenario(SC), "GCS", 300.0, 256, np.random.default_rng(0))
    got = []
    n.delivered_cb = lambda p, t: got.append((p, t))
    return n, got


def test_no_link_beyond_range_and_multihop():
    n, _ = net()
    pos = {"GCS": (0, 0, 10), "a": (40, 0, 20), "b": (80, 0, 20), "c": (200, 0, 20)}
    n.rebuild(pos, {k: True for k in pos}, 50.0, 0.0, LOS)
    assert ("GCS", "b") not in n.edges and ("GCS", "a") in n.edges
    assert n.hops["b"] == 2 and not n.connected("c")


def test_store_and_forward_delivers_when_route_appears():
    n, got = net()
    pos = {"GCS": (0, 0, 10), "a": (200, 0, 20)}
    n.rebuild(pos, {k: True for k in pos}, 50.0, 0.0, LOS)
    n.send(Packet("report", "a", "GCS", 256, 0.0))
    n.step(0.0, 0.2)
    assert not got and n.queued_count(("report",)) == 1
    pos["a"] = (30, 0, 20)
    n.rebuild(pos, {k: True for k in pos}, 50.0, 0.0, LOS)
    n.step(5.0, 0.2)
    assert got and got[0][1] >= 5.0


def test_ber_one_blocks_everything():
    n, got = net()
    pos = {"GCS": (0, 0, 10), "a": (20, 0, 20)}
    n.rebuild(pos, {k: True for k in pos}, 50.0, 1.0, LOS)
    n.send(Packet("telemetry", "a", "GCS", 64, 0.0))
    for k in range(10):
        n.step(k * 0.2, 0.2)
    assert not got


def test_dead_node_drops_its_queue():
    n, _ = net()
    n.send(Packet("report", "a", "GCS", 256, 0.0))
    assert n.drop_node_queue("a") == 1 and n.stats["report"].dropped == 1
