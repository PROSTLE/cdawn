"""Report delivery and confirm descents (07 D27, D28): a detection is not "delivered" until the GCS
acknowledges it, a mule with no route at an outer-ring hold point comes in to the inner ring, and a
slow vehicle may descend into a measured glade that a fast one must stay above."""

import math

import numpy as np
import pytest

from cdawn.autonomy.agent import AgentConfig
from cdawn.autonomy.observations import OwnState
from cdawn.config import CameraModel, load_scenario
from cdawn.twin.sim import Simulation


@pytest.fixture(scope="module")
def sim1k():
    return Simulation("forest_1km", seed=3, log_dir=False)


def own(sim, name, t, pos, vel=(0.0, 0.0, 0.0)):
    v = sim.vehicles[name]
    agl = float(pos[2] - sim.world.ground_z(pos[0], pos[1]))
    return OwnState(name, t, tuple(pos), tuple(vel), agl, 1.0, v.battery.energy_j, False, True)


def test_report_is_resent_until_a_plan_acknowledges_it(sim1k):
    ag = next(iter(sim1k.agents.values()))
    ag.unacked.clear()
    ag.take_outbox()
    ag._report(100.0, (10.0, 20.0), 1.0, "img", marker_id=3, type_class=None, t_detect=100.0)
    first = [p.kind for p in ag.take_outbox()]
    assert first.count("report") == 1 and first.count("image") >= 1 and len(ag.unacked) == 1
    ag._service_reports(100.0 + ag.cfg.report_resend_s / 2, connected=True)
    assert not ag.take_outbox()                                   # too soon
    ag._service_reports(100.0 + ag.cfg.report_resend_s, connected=False)
    assert not ag.take_outbox()                                   # no route: nothing to send into
    ag._service_reports(100.0 + ag.cfg.report_resend_s, connected=True)
    assert [p.kind for p in ag.take_outbox()] == first            # the whole report again, image included
    ag.known_ids = {3}                                            # the report text is in: not an acknowledgement (07 D194)
    ag._service_reports(150.0, connected=True)
    assert len(ag.unacked) == 1
    ag.imaged_ids = {3}                                           # the GCS plan lists the marker's image as complete
    ag._service_reports(200.0, connected=True)
    assert not ag.unacked
    ag._report(300.0, (50.0, 60.0), 1.0, "img", marker_id=None, type_class="thermal", t_detect=300.0)
    ag.imaged_sites = [(50.0 + ag.cfg.ignore_radius / 2, 60.0)]   # type-only: acknowledged by position
    ag._service_reports(301.0, connected=True)
    assert not ag.unacked
    ag.known_ids, ag.known_sites, ag.imaged_ids, ag.imaged_sites = set(), [], set(), []
    ag.take_outbox()


@pytest.mark.parametrize("scenario", ["forest_1km", "uavsim_forest_500"])
def test_delivery_slots_are_in_range_and_clear_of_holds_and_pads(scenario):
    sim = Simulation(scenario, seed=3, log_dir=False)
    air, sc = sim.air, sim.sc
    mast = (air.gcs_xy[0], air.gcs_xy[1], sim.world.gcs_pose[2] + sc.num("comms.gcs_antenna_m"))
    slots = sorted({tuple(round(c, 3) for c in air.delivery_point(a.sysid)) for a in sim.agents.values()})
    holds = [air.hold_point(a.sysid)[:2] for a in sim.agents.values()]
    cx = 0.5 * (air.extent[0] + air.extent[1])
    for sxy in slots:
        z = sim.world.ground_z(*sxy) + sc.num("policy.hold_agl_m")
        assert math.dist((*sxy, z), mast) <= sim.live.r_comm_m                 # a mule waiting there has a route
        assert abs(sxy[0] - cx) < abs(air.gcs_xy[0] - cx)                      # on the side facing the search area
        assert all(math.dist(sxy, h) >= air.sep for h in holds)                # clear of every hold slot
        assert all(math.dist(sxy, p[:2]) >= air.sep for p in sim.world.pads)   # and of every pad column
    assert all(math.dist(a, b) >= air.sep for i, a in enumerate(slots) for b in slots[i + 1:])


def test_mules_sharing_a_slot_index_do_not_stack(sim1k):
    """07 D37: two mules with the same sysid modulo the slot count stacked 26 m apart vertically at one
    slot; the upper one was failed and fell onto the lower one. A mule that hears a drone at its slot
    takes the nearest free one; hearing nobody, it keeps its own."""
    air = sim1k.air
    slots = air.delivery_slots()
    n = len(slots)
    assert n >= 2
    own = air.free_delivery_slot(1, [])
    assert own == slots[1 % n]
    taken = air.free_delivery_slot(1 + n, [own])                 # same index, the slot is occupied
    assert taken != own and math.dist(taken, own) >= air.sep and taken in slots
    everyone = air.free_delivery_slot(1, list(slots))            # no free slot left: fall back to the own one
    assert everyone == own


def test_mule_flies_to_its_delivery_slot_and_waits_for_the_ack(sim1k):
    sim, air = sim1k, sim1k.air
    name, ag = next((n, a) for n, a in sim.agents.items() if air.hold_point(a.sysid)[2] >= 1)   # an outer-ring drone
    dx, dy = air.delivery_point(ag.sysid)
    start = np.array([dx + 120.0, dy, 60.0])
    ag.state, ag.task, ag.mule_conn_t = "MULE", None, None
    ag.take_outbox()
    ag._report(0.0, (0.0, 0.0), 1.0, "img", marker_id=7, type_class=None, t_detect=0.0)
    sp = ag.step(0.0, 0.2, own(sim, name, 0.0, start), [], connected=False)
    assert float(sp.vel[:2] @ (np.array([dx, dy]) - start[:2])) > 0            # heading for its slot, not its hold point
    at = np.array([dx, dy, sim.world.ground_z(dx, dy) + ag.cfg.hold_agl])
    t, dt = 1.0, 0.2
    for _ in range(int(ag.cfg.mule_settle_s / dt) + 5):                        # a route, but the report is not acknowledged
        ag.step(t, dt, own(sim, name, t, at), [], connected=True)
        t += dt
    assert ag.state == "MULE" and ag.unacked
    ag.imaged_ids = {7}                                           # its image complete at the GCS (07 D194)
    ag.step(t, dt, own(sim, name, t, at), [], connected=True)
    assert ag.state == "ENROUTE" and not ag.unacked
    ag.state, ag.imaged_ids = "PAD_READY", set()
    ag.take_outbox()
    ag.take_events()


def test_confirm_clock_starts_on_arrival(sim1k):
    """07 D30: a confirm ordered from afar must not be rejected unseen while the drone is still flying to it."""
    sim = sim1k
    name, ag = next(iter(sim.agents.items()))
    far = np.array([300.0, 0.0, 80.0])
    ag.state, ag.task, ag.resume_state = "CONFIRM", None, "WORKING"
    ag.confirm = {"xy": (-300.0, 0.0), "kind": "gcs", "t0": 0.0, "best": {}, "last_cue": 0.0, "phase": 0.0}
    t, dt = 0.0, 0.2
    while t < ag.cfg.confirm_max_dwell * 2:                                    # twice the dwell, still far away
        ag.step(t, dt, own(sim, name, t, far), [], connected=True)
        t += dt
    assert ag.state == "CONFIRM" and ag.confirm is not None
    assert not [e for e in ag.take_events() if e.get("ev") == "confirm_end"]
    ag.state, ag.confirm = "PAD_READY", None
    ag.take_outbox()


def test_confirm_height_keeps_the_cue_inside_the_thermal_footprint():
    sc = load_scenario("forest_1km")
    cfg = AgentConfig.from_scenario(sc)
    th = CameraModel.from_fov(int(sc.get("sensors.thermal.width_px")), int(sc.get("sensors.thermal.height_px")),
                              sc.num("sensors.thermal.hfov_rad"))
    assert cfg.confirm_agl >= sc.num("policy.confirm_agl_m")
    assert min(th.footprint_m(cfg.confirm_agl)) / 2 >= cfg.confirm_orbit_r - 1e-9
    rgb = CameraModel.from_fov(int(sc.get("sensors.rgb.width_px")), int(sc.get("sensors.rgb.height_px")),
                               sc.num("sensors.rgb.hfov_rad"))
    slant = math.hypot(cfg.confirm_agl, cfg.confirm_orbit_r)
    assert rgb.object_px(sc.num("sites.plate_size_m"), slant) > 20.5     # S15: 30/30 decodes at 30 m (20.5 px)


def test_slow_vehicle_descends_into_a_measured_glade_a_fast_one_does_not(sim1k):
    sim = sim1k
    name, ag = next(iter(sim.agents.items()))
    cm, g = ag.canopy, ag.canopy.grid
    X, Y = g.centres()
    saved = (cm.top.copy(), cm.ground.copy())
    cm.ground[:] = 0.0
    cm.top[:] = 30.0                                                      # measured forest, check value
    cm.top[(np.abs(X) < 30.0) & (np.abs(Y) < 30.0)] = 0.0                 # a measured glade 60 m across at the origin
    r = ag.cfg.confirm_orbit_r
    z0 = 30.0 + ag.cfg.clearance + 0.5                                    # just above the forest floor height
    pos = np.array([r, 0.0, z0])
    ag.ground_here = 0.0

    def confirm_step(vel):
        ag.state, ag.task = "CONFIRM", None
        ag.confirm = {"xy": (0.0, 0.0), "kind": "plate", "t0": 0.0, "best": {}, "last_cue": 0.0, "phase": 0.0}
        return ag.step(0.0, 0.2, own(sim, name, 0.0, pos, vel), [], connected=True)

    slow = confirm_step((0.0, 0.0, 0.0))
    assert slow.vel[2] < -0.5                                             # hovering over the glade: it comes down
    fast = confirm_step((ag.cfg.v_max, 0.0, 0.0))
    assert fast.vel[2] >= 0.0                                             # at speed the trees 30 m on are in its floor
    cm.top[:], cm.ground[:] = saved
    ag.state, ag.confirm = "PAD_READY", None
    ag.take_outbox()
    ag.take_events()


def _airborne_tel(sim, name, pos, batt_frac, state="WORKING"):
    v = sim.vehicles[name]
    return {"name": name, "t": 0.0, "pos": list(pos), "vel": [0.0, 0.0, 0.0], "battery_j": v.battery.energy_j * batt_frac,
            "battery_frac": batt_frac, "state": state, "task": None, "task_kind": None, "task_done": False,
            "on_ground": False, "agl": 50.0}


def test_landing_schedule_staggers_a_fleet_that_runs_low_together():
    """07 D32: vehicles with the same endurance left get landing slots one slot apart, so the later
    ones are told to budget a longer wait and turn for home earlier."""
    sim = Simulation("uavsim_forest_500", seed=3, log_dir=False)
    gcs = sim.gcs
    names = list(sim.vehicles)[:4]
    for k, n in enumerate(names):
        gcs.fleet[n].tel = _airborne_tel(sim, n, (0.0, 40.0 * k, 30.0), 0.5)
        gcs.fleet[n].t_tel = 0.0
    gcs.step(0.0)
    waits = sorted(gcs.apron_wait[n] for n in names)
    slot = waits[1] - waits[0]
    assert waits[0] == 0.0 and slot > 0
    assert all(b - a >= slot - 1.0 for a, b in zip(waits, waits[1:]))          # one landing slot apart
    usable = [gcs._usable_s(gcs.fleet[n]) for n in names]
    assert max(usable) - min(usable) >= (len(names) - 1) * slot * 0.5            # so they come home in turn
    sent = [gcs.fleet[n].sent_sig for n in names]
    assert len(set(sent)) == len(sent)                                           # each drone was told its own wait


def test_confirms_are_never_tasked_closer_than_two_orbits_plus_separation():
    """07 D31: cue points 15 m apart must not both get a confirm task in the same plan."""
    sim = Simulation("uavsim_forest_500", seed=3, log_dir=False)
    gcs = sim.gcs
    names = list(sim.vehicles)[:4]
    for k, n in enumerate(names):
        gcs.fleet[n].tel = _airborne_tel(sim, n, (-100.0 + 60.0 * k, 0.0, 30.0), 0.9)
        gcs.fleet[n].t_tel = 0.0
    stale = -gcs.confirm_stale - 1.0
    for k, xy in enumerate([(50.0, 50.0), (62.0, 58.0), (40.0, 62.0), (150.0, 150.0)]):
        gcs.candidates.append({"id": f"C{k}", "xy": xy, "kind": "thermal", "strength": 5.0 - k, "t0": stale,
                               "t_last": stale, "by": "nobody"})
    gcs.step(0.0)
    confirms = [f.current.target for f in gcs.fleet.values() if f.current is not None and f.current.kind == "confirm"]
    gap = sim.air.sep + 2.0 * gcs.confirm_orbit_r
    assert len(confirms) == 2                                                   # the strongest of the cluster, and the far one
    assert all(math.dist(a, b) >= gap for i, a in enumerate(confirms) for b in confirms[i + 1:])


def test_select_survives_a_backbone_that_shrinks_when_a_sector_is_added(monkeypatch):
    """07 D33: the greedy backbone re-plans from scratch and can need one relay FEWER with an extra
    anchor; the marginal count is floored at 0 instead of dividing by zero."""
    from cdawn.autonomy import market
    from cdawn.autonomy.relay import Slot
    sectors = [market.Sector(f"S{k}", 100.0 * k, 100.0 * k + 50.0, 0.0, 50.0, (slice(0, 1), slice(0, 1)), value=1.0 + k)
               for k in range(3)]
    sizes = iter([2, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1])                       # first plan needs 2 relays, later ones 1

    def shrinking(gcs_xy, anchors, spacing, reach):
        return [Slot(f"R{i}", 10.0 * i, 0.0, 0) for i in range(next(sizes, 1))]

    monkeypatch.setattr(market, "plan_backbone", shrinking)
    chosen, slots, unteth = market.select(sectors, (0.0, 0.0), capacity=6, spacing=40.0, r_comm=50.0, band=30.0,
                                          min_value=1e-4, top_k=8, late_credit=0.25, scale_m=500.0)
    assert len(chosen) + len(unteth) >= 1 and len(chosen) + len(unteth) + len(slots) <= 6
