"""Fragmentation and repetition from the link's own measurement (brief B04 step 3, 07 D149)."""

import numpy as np

from cdawn.autonomy.observations import Packet
from cdawn.comms.link import LinkModel
from cdawn.comms.network import Network
from cdawn.config import load_scenario

SC = load_scenario("forest_1km")
L = LinkModel.from_scenario(SC)
LOS = lambda a, b: True  # noqa: E731
REPORT = int(SC.get("comms.packet_bytes.report"))
CHUNK = int(SC.get("comms.packet_bytes.image_chunk"))


def test_fragment_shrinks_as_errors_grow_and_whole_on_a_clean_link():
    sizes = [L.fragment_payload(b, CHUNK - L.header_bytes) for b in (0.0, 1e-5, 1e-4, 1e-3, 1e-2)]
    assert sizes[0] == CHUNK - L.header_bytes and sizes[1] == sizes[0]
    assert all(a >= b for a, b in zip(sizes, sizes[1:])) and sizes[-1] < 32


def test_ratio_gives_back_the_rate():
    for b, nbytes in ((1e-5, 1000), (1e-3, 100), (1e-2, 20)):
        n = 8 * nbytes
        s = (1 - b) ** n
        assert abs(L.ber_from_ratio(1000 * s, 1000, n) - b) / b < 1e-6


def test_repetition_reaches_the_hop_target():
    for per in (0.3, 0.8, 0.95):
        k = L.attempts_for(per, 1 + L.max_retries)
        assert 1 - per ** k >= L.hop_target or k == L.max_attempts


def chain(ber: float, seed: int):
    n = Network(L, "GCS", 300.0, 256, np.random.default_rng(seed))
    got = []
    n.delivered_cb = lambda p, t: got.append((p, t))
    pos = {"GCS": (0, 0, 10), "a": (40, 0, 20), "b": (80, 0, 20), "c": (120, 0, 20)}
    n.rebuild(pos, {k: True for k in pos}, 50.0, ber, LOS)
    return n, got


def test_report_crosses_three_hops_at_1e_2_once_the_link_is_measured():
    n, got = chain(1e-2, 0)
    for k in range(20):                                   # telemetry teaches every link its own ratio
        for s in ("a", "b", "c"):
            n.send(Packet("telemetry", s, "GCS", 64, k * 0.2))
        n.step(k * 0.2, 0.2)
    got.clear()
    ok = 0
    for k in range(200):
        t = 4.0 + k * 0.2
        n.send(Packet("report", "c", "GCS", REPORT, t))
        n.step(t, 0.2)
        ok += sum(1 for p, _ in got if p.kind == "report")
        got.clear()
        n.queues["c"].clear(), n.queues["b"].clear(), n.queues["a"].clear()
    assert ok / 200 >= L.hop_target ** 3 - 0.02
    assert 0.003 < n.ber_estimate("c", "b") < 0.03


def test_a_cut_hop_resumes_from_the_fragments_through():
    n, got = chain(1e-2, 1)
    p = Packet("image", "a", "GCS", CHUNK, 0.0)
    n.send(p)
    for k in range(400):
        n.step(k * 0.2, 0.2)
        if got:
            break
    assert got, "a 1 kB chunk crosses one hop at 1e-2 in fragments"


def test_nothing_crosses_at_1e_1():
    n, got = chain(1e-1, 2)
    for k in range(50):
        n.send(Packet("report", "a", "GCS", REPORT, k * 0.2))
        n.step(k * 0.2, 0.2)
    assert not got


def test_beacon_goes_lean_and_repeated_on_a_poor_link_only():
    full, lean = int(SC.get("comms.packet_bytes.telemetry")), int(SC.get("comms.packet_bytes.beacon_lean"))
    tgt, kmax = SC.num("comms.beacon_step_target"), int(SC.get("comms.beacon_max_repeats"))
    for ber, want_lean in ((1e-5, False), (1e-2, True)):
        n, _ = chain(ber, 3)
        for k in range(40):
            n.send(Packet("telemetry", "a", "GCS", 64, k * 0.2))
            n.step(k * 0.2, 0.2)
        nb, reps = n.beacon_plan("a", full, lean, tgt, kmax)
        assert (nb == lean) == want_lean
        if want_lean:
            assert reps > 1 and 1 - L.per(ber, nb) ** reps > 0.4
