"""Brief B02 fifth session, step 7 (07 D121): the conveyor's measures in `cdawn/eval/metrics.py`, from logged
events only: seconds until every slot is held again after a failure, steps flown against steps handed over,
and the time from an operator's emergency to the GCS's report of the survivor there."""
from __future__ import annotations

from cdawn.eval.metrics import LiveMetrics

SCORING = {"priority": {"survivor": 1.0}, "match_radius_m": 5.0, "unconfirmed_credit": 0.5, "late_credit": 0.5,
           "tau_find_s": 600.0}


def _state(t, working, n_total=5):
    return {"t": t, "ev": "state", "drones": {f"uav_{i}": {"state": "WORKING" if i < working else "ENROUTE"}
                                                for i in range(n_total)}}


def test_recovery_is_until_every_slot_is_held_again():
    m = LiveMetrics(SCORING, ["survivor"], 10.0)
    m.event({"t": 0.0, "ev": "conveyor_schedule", "n_slots": 3, "period_s": 10.0, "line_end_s": 300.0, "tag": 1.0})
    m.event({"t": 100.0, "ev": "disturbance", "kind": "uav_failure", "drone": "uav_0"})
    for t in range(0, 300):
        if t < 100:
            k = 3 if t % 10 >= 2 else 2                 # whole: off station only during the step
        elif t < 160:
            k = 2                                        # a hole for six periods
        else:
            k = 3 if t % 10 >= 2 else 2
        m.event(_state(float(t), k))
    s = m.summary()
    assert s["conveyor_recovery_s"] == [60.0]
    assert s["recovery_mean_s"] == 60.0


def test_a_line_never_short_recovers_at_once_and_steps_are_counted():
    m = LiveMetrics(SCORING, ["survivor"], 10.0)
    m.event({"t": 0.0, "ev": "conveyor_schedule", "n_slots": 3, "period_s": 10.0, "line_end_s": 200.0, "tag": 1.0})
    m.event({"t": 50.0, "ev": "disturbance", "kind": "uav_failure", "drone": "uav_9"})
    for t in range(0, 200):
        m.event(_state(float(t), 3))
    for j, handed in ((1, False), (2, False), (3, True)):
        m.event({"t": float(j), "ev": "conveyor_entry", "drone": "uav_0", "entry": j, "tag": 1.0, "handed": handed})
    m.event({"t": 9.0, "ev": "conveyor_turn_withheld", "drone": "uav_1", "entry": 4})
    s = m.summary()
    assert s["conveyor_recovery_s"] == [0.0]
    assert s["relay_reallocations"] == 3 and s["planned_reallocations"] == 2
    assert s["conveyor_steps"]["withheld"] == 1 and s["conveyor_steps"]["handed_over"] == 1


def test_emergency_response_is_report_minus_the_emergency():
    """Before B04 step 5 this was `emergency_response_s`; it stays beside 02's measure as `emergency_report_s`."""
    m = LiveMetrics(SCORING, ["survivor"], 10.0)
    m.judge({"ev": "site_layout", "index": 0, "marker_id": -1, "type": "survivor", "xy": [10.0, 10.0],
             "appear_s": 900.0, "emergency": True})
    m.judge({"ev": "site_spawned", "t": 900.0, "index": 0, "marker_id": -1, "type": "survivor", "xy": [10.0, 10.0]})
    m.event({"t": 960.0, "ev": "gcs_report", "key": "k", "marker_id": -1, "type_class": None, "xy": [10.5, 10.0],
             "t_detect": 955.0, "latency_s": 5.0, "drone": "uav_0"})
    assert m.summary()["emergency_report_s"] == 60.0
    assert m.summary()["emergency_response_s"] is None          # no footprint was over it (02 section 4)
    assert LiveMetrics(SCORING, ["survivor"], 10.0).summary()["emergency_response_s"] is None


def test_emergency_response_is_the_first_footprint_over_the_region():
    """02 section 4 (B04 step 5, 07 D153): marked -> the first drone's sensor footprint over it, from the judge."""
    m = LiveMetrics(SCORING, ["survivor"], 10.0)
    m.judge({"ev": "site_layout", "index": 0, "marker_id": -1, "type": "survivor", "xy": [10.0, 10.0],
             "appear_s": 900.0, "emergency": True})
    m.judge({"ev": "site_spawned", "t": 900.0, "index": 0, "marker_id": -1, "type": "survivor", "xy": [10.0, 10.0]})
    m.judge({"ev": "emergency_covered", "t": 930.0, "index": 0, "drone": "uav_3"})
    m.judge({"ev": "emergency_covered", "t": 940.0, "index": 0, "drone": "uav_4"})     # only the first counts
    s = m.summary()
    assert s["emergency_response_s"] == 30.0 and s["emergencies"] == 1 and s["emergencies_covered"] == 1
