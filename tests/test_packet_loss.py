"""Brief B06 step 6 (11 §3, W4.7): the panel's packet loss, a share of attempts lost on every link independent of bit
errors (`Network.loss`). Off by default: at 0 no random number is drawn, so every flight without it is unchanged. The
twin's `set_param loss` sets it and logs the `disturbance` the panel's other parameters log."""

import numpy as np

from cdawn.autonomy.observations import Packet
from cdawn.comms.link import LinkModel
from cdawn.comms.network import Network
from cdawn.config import load_scenario

SC = load_scenario("forest_1km")
LOS = lambda a, b: True
POS = {"GCS": (0, 0, 10), "a": (30, 0, 20), "b": (60, 0, 20)}   # b two hops out at R_COMM 50


class CountingRng:
    def __init__(self, seed: int):
        self.g, self.n = np.random.default_rng(seed), 0

    def random(self):
        self.n += 1
        return self.g.random()


def _fly(loss: float, n_packets: int = 400, seed: int = 3):
    rng = CountingRng(seed)
    n = Network(LinkModel.from_scenario(SC), "GCS", 300.0, 256, rng)
    n.loss = loss
    got = []
    n.delivered_cb = lambda p, t: got.append(p)
    n.rebuild(POS, {k: True for k in POS}, 50.0, 0.0, LOS)
    for i in range(n_packets):
        n.send(Packet("telemetry", "b", "GCS", 64, 0.0))
    n.step(0.0, 1000.0)
    return n, got, rng.n


def test_zero_loss_draws_no_extra_random_number_and_changes_nothing():
    n0, got0, draws0 = _fly(0.0)
    assert Network(LinkModel.from_scenario(SC), "GCS", 300.0, 256, np.random.default_rng(0)).loss == 0.0
    assert n0.lossy(0.1) == 0.1                                  # the per itself, not recomputed
    # at BER 0 each attempt is one draw: one per hop per packet, nothing for the loss
    assert len(got0) == 400 and draws0 == 2 * 400


def test_loss_drops_that_share_of_attempts_on_every_link():
    n, got, _ = _fly(0.5)
    st = n.stats["telemetry"]
    assert len(got) < 400
    hop_ok = (len(got) + 0.0) / 400
    # two hops, each a share 0.5 lost per attempt with 1 + max_retries attempts: delivery per hop 1 - 0.5^(k)
    k = 1 + n.link.max_retries
    expect = (1 - 0.5 ** k) ** 2
    assert abs(hop_ok - expect) < 0.08
    assert st.attempts > 2 * 400 * 1.5                         # about two attempts per hop


def test_total_loss_delivers_nothing_and_routes_see_the_loss():
    n, got, _ = _fly(1.0)
    assert got == []
    assert all(e.etx >= 1e5 for e in n.edges.values())          # the route cost carries the loss (ETX)


def test_twin_set_param_loss_sets_the_network_and_logs_a_disturbance():
    from cdawn.twin.sim import Simulation
    s = Simulation("uavsim_forest_500", seed=1, fleet=4, log_dir=False)
    for _ in range(5):
        s.step()
    assert s.net.loss == 0.0
    assert s.set_param("loss", 0.2) == 0.2
    assert s.net.loss == 0.2
    d = [e for e in s.disturbance_log if e["kind"] == "param"]
    assert d[-1]["name"] == "loss" and d[-1]["value"] == 0.2
    assert s.set_param("loss", -1.0) == 0.0 and s.set_param("loss", 7.0) == 1.0
