"""Brief B16 (B16-1): the spine and the crossbar (cdawn/autonomy/spine.py). The plan is proved on its own schedule:
these tests hold it to that proof on the 1 km mirror at both evaluator ranges (twin geometry, no flight)."""
import math

import numpy as np
import pytest

from cdawn.autonomy import spine
from cdawn.twin.sim import Simulation


def _inp(r_comm: float, fleet: int = 24):
    sim = Simulation("uavsim_forest_1000", seed=1, fleet=fleet, log_dir=False, params_override={"R_COMM": r_comm})
    return spine.inputs_from_scenario(sim.sc, sim.manifest, sim.live.r_comm_m, sim.live.r_safe_m,
                                      sim.live.t_max_battery_s, sim.air.fence_box())


@pytest.fixture(scope="module", params=[50.0, 100.0])
def planned(request):
    inp = _inp(request.param)
    p, why = spine.plan(inp)
    assert p is not None, why
    return inp, p


def test_schedule_keeps_every_hard_constraint(planned):
    inp, p = planned
    ck = spine.check(p, dt=0.25)
    assert ck["samples_below_sep"] == 0 and ck["min_pair_m"] >= inp.sep
    assert ck["longest_sortie_s"] <= inp.t_max_s - inp.landing_reserve_s + 1e-6
    assert ck["fence_margin_m"] >= 0.0


def test_crossbar_sweeps_only_in_range_of_the_gcs(planned):
    _inp_, p = planned
    assert spine.check(p)["bar_connected"] == 1.0


def test_launches_are_one_takeoff_cycle_apart_and_the_first_two(planned):
    inp, p = planned
    ts = sorted(tr.t_launch for tr in p.tracks.values())
    gaps = np.diff(ts)
    assert gaps.min() >= inp.takeoff_cycle_s - 1e-6
    assert gaps[0] >= 2.0 * inp.takeoff_cycle_s - 1e-6


def test_a_full_cycle_starts_when_the_last_site_has_appeared(planned):
    inp, p = planned
    assert p.meta["t_final"] == pytest.approx(inp.t_last_site_s)
    assert p.meta["t_form"] <= inp.t_last_site_s
    assert p.meta["t_end_bar"] <= inp.t_end_s


def test_every_drone_lands_on_open_ground_outside_the_area(planned):
    inp, p = planned
    x0, x1, y0, y1 = inp.extent
    for tr in p.tracks.values():
        sx, sy = tr.spot
        assert not (x0 - inp.sep < sx < x1 + inp.sep and y0 - inp.sep < sy < y1 + inp.sep)
        assert tr.pos(inp, tr.t_land + 1.0) is None
        assert tr.pos(inp, tr.t_land - 1e-6)[2] < 1.0


def test_wider_range_covers_more():
    p50, _ = spine.plan(_inp(50.0))
    p100, _ = spine.plan(_inp(100.0))
    assert p100.meta["cover"] > p50.meta["cover"] > 0.4
    assert p100.meta["cover"] > 0.9            # at R_COMM 100 the spine reaches the far edge (analyser)


def test_no_shape_choice_reads_the_area_size():
    # one logic for every area (brief B16 rules): the same function on the 500 m mirror gives a plan too
    sim = Simulation("uavsim_forest_500", seed=1, fleet=20, log_dir=False, params_override={"R_COMM": 100.0})
    inp = spine.inputs_from_scenario(sim.sc, sim.manifest, sim.live.r_comm_m, sim.live.r_safe_m,
                                     sim.live.t_max_battery_s, sim.air.fence_box())
    p, why = spine.plan(inp)
    assert p is not None, why
    assert p.meta["cover"] > 0.9


def test_loop_state_matches_the_crossbar_legs(planned):
    inp, p = planned
    fr = p.fr
    sh = spine._shapes(inp, fr, len(inp.pads) - inp.spares)
    k, n = p.meta["k"], p.meta["n"]
    shp = next(s for s in sh if s.k == k and s.n == n)
    lp = spine.make_loop(inp, shp, p.meta["t_form"], p.meta["cycles_before_final"])
    bars = sorted((tr for tr in p.tracks.values() if tr.kind == "sweep"), key=lambda r: r.role)
    for t in np.linspace(p.meta["t_form"] + 1.0, p.meta["t_end_bar"] - 1.0, 40):
        for tr in bars:
            j = int(tr.role.split()[1]) - 1
            a, b = spine.bar_pos(inp, fr, lp, j, float(t)), tr.pos(inp, float(t))
            assert math.dist(a, b) < 0.5


@pytest.mark.parametrize("role", ["spine 1", "spine 12", "bar 1"])
def test_a_spare_takes_a_lost_drones_work_clear_of_every_track(role):
    inp = _inp(100.0)
    p, _why = spine.plan(inp)
    lost = next(tr for tr in p.tracks.values() if tr.role == role)
    spare = p.meta["spares"][0]
    for t_lost, on_pad in ((lost.t_launch - 60.0, True), (p.meta["t_form"] + 30.0, False)):
        others = [o for s, o in p.tracks.items() if s != lost.sysid or not on_pad]
        tr = spine.spare_track(p, lost, spare, t_lost, others, 9.0, on_pad)
        assert tr is not None
        assert tr.t_launch >= t_lost + 9.0
        assert spine._clear(inp, tr, others)
        assert spine.energy_s(inp, tr) <= inp.t_max_s - inp.landing_reserve_s
        assert all(abs(tr.t_launch - o.t_launch) >= inp.takeoff_cycle_s for o in others)
        # it does the same work: over the lost drone's point (one layer up when the lost drone may still fly there)
        t = spine._station_legs(tr)[0].t1
        a, b = tr.pos(inp, t), lost.pos(inp, t)
        assert math.dist(a[:2], b[:2]) < 0.5 and a[2] - b[2] == pytest.approx(0.0 if on_pad else inp.layer_gap)


def test_early_shift_only_where_the_shape_does_not_reach():
    from dataclasses import replace
    p50, _ = spine.plan(replace(_inp(50.0), early=True))
    p100, _ = spine.plan(replace(_inp(100.0), early=True))
    assert p100.early == {}                                  # at R_COMM 100 the shape covers the whole length
    assert p50.early and p50.meta["samples_below_sep"] == 0
    inp = p50.inp
    for sid, tr in p50.early.items():
        late = p50.tracks[sid]
        assert tr.to_pad and tr.spot == tr.pad
        assert tr.t_land + inp.swap_s <= late.t_launch       # down and charged before its late launch
        u_min = min(p50.fr.uw(*lg.a[:2])[0] for lg in tr.legs if lg.kind == "sweep")
        assert u_min > p50.meta["u_hi_m"]                    # never searches where the shape will (no early claim there)
    n = p50.meta["n"]
    assert sorted(int(p50.tracks[sid].role.split()[1]) for sid in p50.early) == list(range(n - len(p50.early) + 1, n + 1))
    first_late = min(tr.t_launch for tr in p50.tracks.values())
    assert max(tr.t_land for tr in p50.early.values()) + inp.landing_budget_s <= first_late + 1e-6


@pytest.mark.parametrize("r_comm", [50.0, 100.0])
def test_a_lost_first_relay_goes_home_and_a_spare_takes_its_station(r_comm):
    # twin R_COMM 50 fail1 seed 3 before this: the first relay switched off 29 s after its launch, the only route to
    # the GCS, and no find of the flight was ever delivered (0 of 10)
    inp = _inp(r_comm)
    p, _why = spine.plan(inp)
    assert p.meta["spares"]
    lost = next(tr for tr in p.tracks.values() if tr.role == "spine 1")
    t_l = lost.t_launch + 30.0
    sp = spine.Spares(p, 9.0)
    sp.lose(lost.sysid, t_l)
    ev = sp.step(t_l, {s: True for s, _ in inp.pads if s not in p.tracks}, {s for s, _ in inp.pads}, 10.0)
    assert [e["ev"] for e in ev] == ["spine_vacate", "spine_spare_ordered"]
    home = sp.vacated[lost.sysid]
    (spare_sid, order), = sp.orders.items()
    others = [sp.flown(s) for s in p.tracks if s != lost.sysid]
    assert spine._clear(inp, home, others, t_from=t_l) and spine._clear(inp, order, others + [home])
    # the spare holds the relay's own point, at its own height, until the relay's work ends
    t = (spine._station_legs(order)[0].t0 + lost.legs[-1].t0) / 2.0
    assert math.dist(order.pos(inp, t), lost.pos(inp, t)) < 0.5
    assert home.t_land < lost.t_land


def test_a_spare_for_an_early_drone_keeps_clear_of_the_early_landings():
    # twin R_COMM 50, early shift, fail1 seed 5 on `5204547`: an early drone switched off at 641.6 s, its spare
    # launched at 965 s beside another early drone landing on its pad: 19.97 m (R_SAFE 20)
    from dataclasses import replace
    inp = replace(_inp(50.0), early=True)
    p, _why = spine.plan(inp)
    assert p.early and p.meta["spares"]
    for lost_sid, etr in p.early.items():
        t_l = (etr.t_launch + etr.t_desc) / 2.0              # during its early sweep
        sp = spine.Spares(p, 9.0)
        sp.lose(lost_sid, t_l)
        sp.step(t_l, {s: s not in p.tracks for s, _ in inp.pads}, {s for s, _ in inp.pads}, 10.0)
        for order in sp.orders.values():
            others = [tr for tr in p.all_tracks() if tr.sysid != lost_sid or tr is etr]
            assert spine._clear(inp, order, others)
            assert all(not (o.t_desc - inp.landing_budget_s < order.t_launch < o.t_land + inp.landing_budget_s)
                       for o in p.early.values())
