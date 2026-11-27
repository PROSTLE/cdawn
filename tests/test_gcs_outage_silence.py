"""07 D246: silence the GCS measured while it was itself down is no evidence that a drone is lost.

Twin, R_COMM 50, flight A's layout on the 1 km mirror: a GCS outage from 600 to 690 s judged uav_0, uav_17, uav_20 and
uav_21 lost on their pads at 690.2 s (`silent_on_pad`, silence 90.2 s, the outage's own length;
`eval_results/flights_1km_20261127/` finding 1). Here the same outage on the 500 m mirror (fast): no drone that was
heard right before the outage is judged lost after it, while a drone whose radio really went off before the outage is
judged lost once the GCS has listened for it, up again, past its silence limit."""
from __future__ import annotations

import pytest

from cdawn.twin.sim import Simulation

T_OUT, OUT_S = 120.0, 90.0


def _lost(s, t0):
    return [e for e in s.rec.events if e.get("ev") == "drone_lost_detected" and e["t"] >= t0]


@pytest.fixture(scope="module")
def flown():
    s = Simulation("uavsim_forest_500", seed=1, log_dir=False, overrides={"policy": {"mode": "conveyor"}},
                   fleet=20, params_override={"R_COMM": 50.0}, use_tuned=False)
    while s.t < T_OUT:
        s.step()
    g = s.gcs
    # heard on their pads before the outage; the last to launch first (no turn, or the latest)
    on_pad = sorted((f for f in g.fleet.values() if f.tel is not None and f.tel["on_ground"] and not f.lost
                     and s.t - f.t_tel <= g.hb_timeout), key=lambda f: -(f.tel.get("conv_entry") or 10 ** 6))
    on_pad = [f.name for f in on_pad]
    assert len(on_pad) >= 2, "the case needs drones heard on their pads before the outage"
    quiet = on_pad[0]                                    # the control: its radio goes off just before the outage
    s.set_radio(quiet, False)
    s.step()
    t_down = s.t
    s.gcs_outage(True)
    while s.t < t_down + OUT_S:
        s.step()
    s.gcs_outage(False)
    t_up = s.t
    limit = g.hb_timeout
    while s.t < t_up + 3.0 * limit + 2.0 * g.plan_period:
        s.step()
    return s, quiet, on_pad[1:], t_down, t_up


def test_an_outage_judges_no_drone_lost_that_was_heard_before_it(flown):
    s, quiet, others, t_down, t_up = flown
    wrong = [e for e in _lost(s, t_down) if e["drone"] != quiet]
    assert wrong == [], f"judged lost for the GCS's own outage: {wrong}"
    resumed = [e for e in s.rec.events if e.get("ev") == "gcs_resumed" and e["t"] >= t_up]
    assert resumed and abs(resumed[0]["down_s"] - (t_up - t_down)) <= 2.0 * s.dt


def test_a_drone_silent_while_the_gcs_was_up_is_still_judged_lost(flown):
    s, quiet, others, t_down, t_up = flown
    got = [e for e in _lost(s, t_down) if e["drone"] == quiet]
    assert got, "a drone whose radio is off is never judged lost after the outage"
    e = got[0]
    assert e["why"] == "silent_on_pad" and e["t"] > t_up
    # its counted silence is the time the GCS listened: before the outage and after it, never the outage itself
    assert e["silence_s"] < (e["t"] - t_up) + 2.0 * s.gcs.plan_period + 1.0
    assert e["t"] - t_up <= s.gcs.silence_limit_s(e["t"]) + 2.0 * s.gcs.plan_period


def test_silence_leaves_out_only_the_time_the_gcs_was_down(flown):
    s, quiet, others, t_down, t_up = flown
    g = s.gcs
    f = g.fleet[quiet]
    raw = s.t - f.t_tel
    assert g.silence_s(f, s.t) == pytest.approx(raw - g._deaf_s(f.t_tel, s.t))
    assert g._deaf_s(f.t_tel, s.t) == pytest.approx(t_up - t_down, abs=2.0 * s.dt)
