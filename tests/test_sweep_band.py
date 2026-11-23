"""07 D220 (branch forest-1km): the sweep band. A line sweeps a strip centred on the GCS only where no line flies over the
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
    inp, _ch = fm.design_start(whole, sc.num("comms.r_comm_ceiling_m"), sc.opt("policy.start_range_fallback_step_m", None))
    assert not fm.flies(whole)                                  # why the band exists (why_refused.txt)
    assert inp.sweep_band is not None and fm.flies(inp)
    lo, hi = inp.sweep_band
    assert abs((lo + hi) / 2.0 - inp.gcs_xy[1]) < 1e-6           # centred on the mast (inside the area here)
    assert hi - lo < 1000.0
    assert inp.fence == whole.fence                             # the geofence is still the whole area and the apron
    ch = fm.design(inp)
    assert ch.w_lo >= lo - 1e-6 and ch.w_hi <= hi + 1e-6        # the line sweeps inside the band
    assert ch.fleet_needed <= 24
    assert 0.0 < ch.covered_fraction < (hi - lo) / 1000.0 + 1e-9   # an area share, the band's at most
