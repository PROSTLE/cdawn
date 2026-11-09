"""Metrics from logs (02 §4): matching by id, deadline credit, position-error rejection."""

from cdawn.config import load_scenario
from cdawn.eval.metrics import from_logs

SC = load_scenario("uavsim_forest_500")
SCORING = SC.section("scoring")
TYPES = list(SC.get("sites.types"))


def layout():
    return [{"ev": "site_layout", "index": i, "marker_id": i, "type": TYPES[i % 5], "xy": [i * 20.0, 0.0]} for i in range(3)] + \
           [{"ev": "site_spawned", "t": 0.0, "index": i} for i in range(3)]


def rep(key, mid, xy, t):
    return {"ev": "gcs_report", "t": t + 1, "key": key, "marker_id": mid, "type_class": None, "xy": xy, "t_detect": t}


def test_perfect_reports_score_full():
    ev = [rep(f"k{i}", i, [i * 20.0, 0.0], 0.0) for i in range(3)] + \
         [{"ev": "gcs_image_complete", "t": 2.0, "key": f"k{i}", "latency_s": 2.0, "within_deadline": True} for i in range(3)]
    m = from_logs(ev, layout(), SCORING, TYPES, 10.0)
    assert m["sites_found"] == 3 and m["in_deadline"] == 3 and abs(m["priority_score"] - 1.0) < 1e-9


def test_wrong_position_and_late_image():
    ev = [rep("a", 0, [0.0, 0.0], 0.0), rep("b", 1, [20.0 + 50.0, 0.0], 0.0), rep("c", 2, [40.0, 0.0], 0.0),
          {"ev": "gcs_image_complete", "t": 2, "key": "a", "latency_s": 2.0, "within_deadline": True},
          {"ev": "gcs_image_complete", "t": 30, "key": "c", "latency_s": 30.0, "within_deadline": False}]
    m = from_logs(ev, layout(), SCORING, TYPES, 10.0)
    assert m["sites_found"] == 2 and m["false_reports"] == 1 and m["in_deadline"] == 1
    w = SCORING["priority"]
    expect = (w[TYPES[0]] * 1.0 + w[TYPES[2]] * SCORING["late_credit"]) / sum(w[TYPES[i]] for i in range(3))
    assert abs(m["priority_score"] - round(expect, 4)) < 1e-3
