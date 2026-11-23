"""07 D222 (branch forest-1km): the sweep band. A line sweeps a strip centred on the GCS only where no line flies over the
whole area (the organisers' 1 km forest, uavsim d7e9ca8); on the 500 m world the key changes nothing."""
from dataclasses import replace

from cdawn.autonomy import formation as fm
from cdawn.config import load_params, load_scenario, parse_manifest
from cdawn.twin.sim import make_manifest
from cdawn.twin.world import build_world


def _inputs(name, r_comm, fleet, overrides=None):
    sc = load_scenario(name)
    if overrides:
        sc = sc.with_overrides(overrides)
    ep = load_params()
    man = parse_manifest(make_manifest(sc, build_world(sc, 1), fleet), "<test>")
    return sc, fm.inputs_from_scenario(sc, man, r_comm, ep.r_safe_m, ep.t_max_battery_s, fleet)


def test_band_changes_nothing_where_the_whole_area_flies():
    for r in (50.0, 100.0):
        sc, inp = _inputs("uavsim_forest_500", r, 20)
        got, ch = fm.design_start(inp, sc.num("comms.r_comm_ceiling_m"), sc.opt("policy.start_range_fallback_step_m", None))
        assert got.sweep_band is None and ch.feasible             # today's line, chosen from the numbers


def test_1km_at_rcomm_100_flies_a_band_centred_on_the_mast_inside_the_whole_fence():
    sc, whole = _inputs("uavsim_forest_1000", 100.0, 24)
    inp = fm.fit_band(whole)              # brief B14: `design_start` now takes the band or the pivot line, whichever covers
    assert not fm.flies(whole)            # more (tests/test_pivot.py); the band itself is tested here                                  # why the band exists (why_refused.txt)
    assert inp.sweep_band is not None and fm.flies(inp)
    lo, hi = inp.sweep_band
    assert abs((lo + hi) / 2.0 - inp.gcs_xy[1]) < 1e-6           # centred on the mast (inside the area here)
    assert hi - lo < 1000.0
    assert inp.fence == whole.fence                             # the geofence is still the whole area and the apron
    ch = fm.design(inp)
    assert ch.w_lo >= lo - 1e-6 and ch.w_hi <= hi + 1e-6        # the line sweeps inside the band
    assert ch.fleet_needed <= 24
    assert 0.0 < ch.covered_fraction < (hi - lo) / 1000.0 + 1e-9   # an area share, the band's at most


def test_an_intermediate_area_gets_a_line_or_a_named_refusal_from_the_same_rule():
    """No size cutoff (07 D222): a 750 m forest with the organisers' 100 m stand-off (the GCS 115 m from the edge, as
    in both of their worlds) goes through the same `design_start`; it returns a line that flies, with or without a
    band, or a refusal that names the check. Analyser only."""
    sc = load_scenario("uavsim_forest_1000").with_overrides({"world": {"extent_enu": [-375, 375, -375, 375],
                                                                       "gcs": {"pose_enu": [-490, 0, 0]}}})
    ep = load_params()
    man = parse_manifest(make_manifest(sc, build_world(sc, 1), 24), "<test>")
    for r in (50.0, 100.0):
        inp = fm.inputs_from_scenario(sc, man, r, ep.r_safe_m, ep.t_max_battery_s, 24)
        got, ch = fm.design_start(inp, sc.num("comms.r_comm_ceiling_m"), sc.opt("policy.start_range_fallback_step_m", None))
        if ch.feasible and fm.step_timing(ch, got).ok:
            assert ch.fleet_needed <= 24 and 0.0 < ch.covered_fraction <= 1.0
        else:
            assert fm.refusal(got, got.spacing_fallback)           # a named check, never a silent None
