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


def test_every_early_piece_fits_a_battery_with_its_climbs_charged():
    """07 D227: in the twin's battery a metre of climb costs W / (eta x P_hover) seconds beyond its flight time (about
    0.2 s); with the early pieces flying again until the mission's end (07 D226) one ran flat 15 s before touchdown
    (R_COMM 50, every seed). Each piece is now sized with its climbs charged, so it fits T_MAX less the reserve."""
    from cdawn.autonomy import residual as rs
    sim = Simulation("uavsim_forest_1000", seed=1, fleet=24, log_dir=False, overrides={"policy": {"mode": "conveyor"}},
                     params_override={"R_COMM": 100.0})
    for _ in range(3):
        sim.step()
    p, k = sim.gcs.residual, rs.climb_s_per_m(sim.gcs)
    s = p._sched
    pat, pad, tail = p._sizing[0], p._sizing[1], p._sizing[2]
    full = s.inp.t_max_s - s.inp.landing_reserve_s - tail
    assert 0.1 < k < 1.0 and p._early
    for piece in p._early:
        charged, _ = rs.duration_s(s, piece, pad, p.slack_s, rep=p.rep, climb_s_per_m=k)
        plain, _ = rs.duration_s(s, piece, pad, p.slack_s, rep=p.rep)
        assert charged <= full + 1e-6 and charged - plain >= k * s.zs


def test_an_outer_search_drone_lands_two_separations_from_every_spot_taken():
    """07 D228: the spot grid is one separation apart; two drones coming down at once on neighbouring spots had only the
    buffer between them (twin, R_COMM 50 seed 5: 23.35 m). A spot next to a taken one is not offered any more."""
    from cdawn.autonomy import residual as rs
    m = 25.0
    pts = [(-624.0 + i * m, 75.0 + j * m) for i in range(4) for j in range(4)]
    free = rs.free_spots(pts, [(-624.0, 100.0)], m)
    assert (-624.0, 75.0) not in free and (-599.0, 125.0) not in free      # 25 m and 35.4 m away
    assert (-624.0, 150.0) in free and (-574.0, 100.0) in free             # 50 m away
    assert rs.free_spots(pts, [], m) == pts
