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


def test_batch_log_folders_carry_profile_and_parameters(tmp_path):
    """05 W6.1: two jobs with the same seed and different R_COMM write two folders."""
    from cdawn.eval.batch import make_jobs, make_sim
    jobs = make_jobs("uavsim_forest_500", [1], ["baseline"], [50.0, 100.0], {"baseline": []},
                     fleet=2, log_dir=str(tmp_path))
    sims = [make_sim(j) for j in jobs]
    for s in sims:
        s.rec.close()
    dirs = {s.run_dir for s in sims}
    assert len(dirs) == 2 and all(d.is_dir() for d in dirs)
    assert {d.parent for d in dirs} == {tmp_path}
    assert all("baseline" in d.name for d in dirs)
    assert any("R_COMM50" in d.name for d in dirs) and any("R_COMM100" in d.name for d in dirs)


def test_sortie_metrics_from_judge_log():
    judge = layout() + [
        {"ev": "sortie", "t": 900.0, "drone": "a", "start": 10.0, "duration_s": 890.0, "end": "landed",
         "t_max_s": 1200.0, "tolerated": False},
        {"ev": "sortie_overtime", "t": 1300.0, "drone": "b", "start": 0.0, "t_max_s": 1200.0, "tolerated": False},
        {"ev": "sortie_overtime", "t": 400.0, "drone": "c", "start": 0.0, "t_max_s": 300.0, "tolerated": True},
    ]
    m = from_logs([], judge, SCORING, TYPES, 10.0)
    assert m["longest_sortie_s"] == 890.0
    assert m["sortie_overtime"] == 1 and m["sortie_overtime_tolerated"] == 1
