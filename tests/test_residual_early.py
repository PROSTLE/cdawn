"""07 D223 (branch forest-1km): earlier rounds of B12's sweep only where its final round cannot fly every lane."""
from cdawn.twin.sim import Simulation


def _planner(scenario, r_comm, fleet):
    s = Simulation(scenario, seed=1, fleet=fleet, log_dir=False, overrides={"policy": {"mode": "conveyor"}},
                   params_override={"R_COMM": r_comm})
    for _ in range(3):
        s.step()
    return s.gcs.residual


def test_no_earlier_round_on_500m():
    p = _planner("uavsim_forest_500", 50.0, 20)
    flown = sum(len(seg) for part in p._parts for seg in part)
    assert flown > 0 and p._early == []                       # B12's final round flies every lane there


def test_earlier_rounds_cover_every_lane_on_1km():
    p = _planner("uavsim_forest_1000", 100.0, 24)
    final = sum(len(seg) for part in p._parts for seg in part)
    early = sum(len(seg) for part in p._early for seg in part)
    assert early > final and p._early_until < p._sizing[3]    # more lanes than the final round, down before its launch


def test_no_lane_crosses_the_lines_own_area_on_the_search_layer():
    """07 D225: on 1 km the area north and south of the band joins round the line's far end into one patch; a lane
    beside the line ran from one side to the other through the band, on the search layer, where the line's drones
    search. Every stretch of a lane now lies over uncovered cells (gaps up to one camera frame)."""
    from cdawn.autonomy import residual as rs
    p = _planner("uavsim_forest_1000", 100.0, 24)
    s = p._sched
    area, inp = p._area, s.inp
    pat = rs.lanes(area, s.ch, inp)
    lane = inp.footprint_across_m * (1.0 - inp.lane_overlap)
    gap = inp.footprint_along_m
    step = area.cw[1] - area.cw[0]
    assert len(pat) >= 2                                      # the band splits the area beside the line in two
    for segs in pat:
        for a, b in segs:
            u = (a[area.axis] - area.u_near) * area.sign
            ws = sorted(area.cw[j] for i, j in area.open if abs(area.cu[i] - u) <= lane / 2.0 + 1e-9)
            w0, w1 = sorted((a[1 - area.axis], b[1 - area.axis]))
            w = w0
            while w <= w1 + 1e-9:
                assert min(abs(w - x) for x in ws) <= gap + step, (u, w)
                w += step
