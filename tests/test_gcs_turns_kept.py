"""07 D198: two ways the GCS took a turn from a drone that could still fly it (twin, B05 Flight 1's case: no spare was
left to bridge a link drone switched off at any time from 550 to 900 s).
1. A drone judged lost that the line's known gaps cut off from the mast keeps its turns, and no spare bridges its slot:
   during a bit-error blackout uav_4 was taken for lost behind four entries nobody launched, and its next turn went to
   the only spare 697 s ahead; it was heard again only on its way home, inside T_eff of that turn.
2. A drone flying a bridge or a rejoin keeps the turns that take off after it is ready again: uav_9's rejoin was
   ready at 1290 s and its turn 29 (1303.5 s) went to the spare."""
from __future__ import annotations

import pytest

from cdawn.twin.sim import Simulation


@pytest.fixture(scope="module")
def sim():
    s = Simulation("uavsim_forest_500", seed=1, log_dir=False, overrides={"policy": {"mode": "conveyor"}},
                   fleet=20, params_override={"R_COMM": 50.0}, use_tuned=False)
    while s.t < 120.0:
        s.step()
    return s


def _on_station(g, t):
    """The drones on station, outermost first: (slot, fleet entry)."""
    s = g.turns.s
    out = []
    for f in g.fleet.values():
        tel = f.tel
        if tel is None or tel["on_ground"] or tel["state"] != "WORKING" or not tel.get("conv_entry"):
            continue
        q = s.slot_q(t, int(tel["conv_entry"]))
        if q is not None:
            out.append((q, f))
    return sorted(out, key=lambda x: -x[0])


def _silent_lost(g, f, t, where):
    """Judge `f` lost after a long silence. `where`: last heard on station, or on its pad just before the take-off of
    the turn it is in fact flying (silent through a blackout as its turn came)."""
    if where == "station":
        f.t_tel = t - 30.0                               # silent well past the heartbeat timeout and bridge_wait_s
        g._conv_judge_lost(f, t, "chain_neighbours_lost_it")
    else:
        t_last = g.turns.s.takeoff_at(int(f.tel["conv_entry"])) - 1.0
        f.tel = dict(f.tel, on_ground=True, state="PAD_READY", t=t_last, pos=list(f.spawn[:3]))
        f.t_tel = t_last
        g._conv_judge_lost(f, t, "silent_on_pad")


@pytest.mark.parametrize("where", ["station", "pad_before_launch"])
def test_a_lost_drone_cut_off_by_a_gap_keeps_its_turns_and_gets_no_bridge(sim, where):
    g, t = sim.gcs, sim.t
    k = g.turns
    station = _on_station(g, t)
    assert len(station) >= 3, "the case needs three drones on station"
    x = station[0][1]                                    # the outermost
    gap = station[-2][1]                                 # a link drone between it and the gate
    saved = {n: (f.tel, f.t_tel, f.lost) for n, f in g.fleet.items()}
    ov0 = {tag: dict(v) for tag, v in k.ov.items()}
    log0, ev0, lost0, cut0 = list(k.log), len(g.events), dict(g._conv_lost), set(getattr(g, "_cut", ()))
    try:
        # control: the line is whole, so its silence is evidence; its next turn (more than T_eff away) is handed over
        _silent_lost(g, x, t, where)
        g._conveyor_turns(t)
        moved = [h for h in k.log[len(log0):] if h[3] == x.sysid]
        assert moved, "a lost drone on a whole line keeps its turns: the control does not exercise the hand-over"
        assert x.name not in getattr(g, "_cut", ())
        # the gap: the link drone inboard of it was last heard on its pad (its turn not flown), so nothing the GCS
        # knows of reaches the lost drone's slot: it may be alive and cut off. Its turns go back to it, and stay
        for n, (tel, t_tel, lost) in saved.items():
            g.fleet[n].tel, g.fleet[n].t_tel, g.fleet[n].lost = tel, t_tel, lost
        k.ov.clear()
        k.ov.update({tag: dict(v) for tag, v in ov0.items()})
        del k.log[len(log0):]
        g._conv_lost.clear()
        g._conv_lost.update(lost0)
        gap.tel = dict(gap.tel, on_ground=True, state="PAD_READY")
        _silent_lost(g, x, t, where)
        n1 = len(k.log)
        g._conveyor_turns(t)
        assert not [h for h in k.log[n1:] if h[3] == x.sysid], "a lost drone cut off by a gap lost its turns"
        assert x.name in g._cut
        assert any(e.get("ev") == "lost_cut_off" and e.get("drone") == x.name for e in g.events[ev0:])
        if g.bridge_on:
            g._conveyor_bridges(t)
            assert not [e for e in g.events[ev0:] if e.get("ev") in ("bridge_ordered", "bridge_none")
                        and e.get("lost") == x.name], "a spare was sent over a cut-off drone's slot"
    finally:
        for n, (tel, t_tel, lost) in saved.items():
            g.fleet[n].tel, g.fleet[n].t_tel, g.fleet[n].lost = tel, t_tel, lost
        k.ov.clear()
        k.ov.update(ov0)
        del k.log[len(log0):]
        g._conv_lost.clear()
        g._conv_lost.update(lost0)
        g._cut = cut0


def test_a_switched_off_drone_is_never_cut_off(sim):
    g, t = sim.gcs, sim.t
    station = _on_station(g, t)
    x, gap = station[0][1], station[-2][1]
    saved = {n: (f.tel, f.t_tel, f.lost) for n, f in g.fleet.items()}
    lost0, cut0, sw0 = dict(g._conv_lost), set(g._cut), set(g._switched)
    pend0 = dict(g._switch_pending)
    try:
        gap.tel = dict(gap.tel, on_ground=True, state="PAD_READY")
        g.switch_off(x.name, t)
        x.t_tel = t - 30.0
        g._conveyor_turns(t)
        assert x.name not in g._cut
    finally:
        for n, (tel, t_tel, lost) in saved.items():
            g.fleet[n].tel, g.fleet[n].t_tel, g.fleet[n].lost = tel, t_tel, lost
        g._conv_lost.clear()
        g._conv_lost.update(lost0)
        g._cut, g._switched = cut0, sw0
        g._switch_pending.clear()
        g._switch_pending.update(pend0)


def test_a_drone_flying_a_bridge_keeps_its_turns_after_its_ready_time(sim):
    """07 D198: a drone flying a bridge or a rejoin is fit for every turn that takes off after it is ready again (the
    GCS orders a bridge only then, and the drone flies that turn after it). Taken for unfit, it lost such a turn to the
    spare (Flight 1's case: uav_9's rejoin ready at 1290 s, its turn 29 at 1303.5 s, turn 29 to the spare at 278.8 s)."""
    g, t = sim.gcs, sim.t
    k = g.turns
    s = k.s
    view = k.view(s)
    x = next(f for f in g.fleet.values() if f.tel is not None and f.tel["on_ground"]
             and f.tel["state"] == "PAD_READY" and f.tel.get("conv_tag") == s.tag and f.sysid in s.roster.sysids)
    j0 = s.effect_step(t + k.t_eff)
    j = next(i for i in view.turns(x.sysid, 0) if i >= j0 and s.launches_on(i))
    tk = s.takeoff_at(j)
    ov0 = {tag: dict(v) for tag, v in k.ov.items()}
    log0, busy0 = list(k.log), dict(g._bridge_busy)
    try:
        for ready, kept in ((tk - 100.0, True), (tk + 100.0, False)):
            k.ov.clear()
            k.ov.update({tag: dict(v) for tag, v in ov0.items()})
            del k.log[len(log0):]
            g._bridge_busy[x.sysid] = ready
            n1 = len(k.log)
            g._conveyor_turns(t)
            moved = [h for h in k.log[n1:] if h[3] == x.sysid and h[2] == j]
            if kept:
                assert not moved, f"turn {j} (take-off {tk:.1f} s) left a drone ready again at {ready:.1f} s"
            else:
                assert moved, f"turn {j} (take-off {tk:.1f} s) stayed with a drone ready only at {ready:.1f} s"
    finally:
        k.ov.clear()
        k.ov.update(ov0)
        del k.log[len(log0):]
        g._bridge_busy.clear()
        g._bridge_busy.update(busy0)


def test_a_drone_flying_a_bridge_takes_no_other_drones_turn(sim):
    """07 D198: a busy drone keeps its own turns but is given no other: the spare, bridging, took a switched-off drone's
    turn 30 and left its own turn 33 to nobody, a hole nearer the mast (twin, I35 gate `combined` s4 at R_COMM 100)."""
    g, t = sim.gcs, sim.t
    k = g.turns
    s = k.s
    view = k.view(s)
    pool = [f.sysid for f in g.fleet.values()]
    x = next(f.sysid for f in g.fleet.values() if f.tel is not None and f.tel["on_ground"]
             and f.tel["state"] == "PAD_READY" and f.sysid not in s.roster.sysids)          # the spare
    j0 = s.effect_step(t + k.t_eff)
    top = j0 + k.HORIZON_ROUNDS * len(s.roster.sysids)    # the steps the turn keeper plans
    j = next(i for i in range(j0, top + 1) if s.launches_on(i) and view.owner(i) != x)
    y = view.owner(j)
    fit = {x}                                            # y (and the rest) unfit: turn j needs a new owner
    movable = {s.tag: set(pool)}
    ov0 = {tag: dict(v) for tag, v in k.ov.items()}
    n0 = len(k.log)
    try:
        made = k.update(t, pool, fit, movable)
        assert any(h[2] == j and h[4] == x for h in made), "the control: a spare on its pad takes the lost drone's turn"
        k.ov.clear()
        k.ov.update({tag: dict(v) for tag, v in ov0.items()})
        made = k.update(t, pool, fit, movable, ready={x: s.takeoff_at(j) - 100.0})
        assert not any(h[2] == j and h[4] == x for h in made), "a spare busy on a bridge was given another drone's turn"
    finally:
        k.ov.clear()
        k.ov.update(ov0)
        del k.log[n0:]
