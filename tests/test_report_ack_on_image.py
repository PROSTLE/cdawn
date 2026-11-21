"""B05, B06 item 4: a drone stops re-sending a report only when its image is complete at the GCS. It stopped as soon as
a plan listed the marker (the report text had arrived), so a report whose image chunks the mesh dropped was never sent
again and its image never arrived (B06 trace, `eval_results/b06_20261120/image_pending_trace.txt`)."""
from __future__ import annotations

from types import SimpleNamespace

from cdawn.autonomy.agent import Agent
from cdawn.autonomy.gcs import GCSBrain, ReportRec


def _drone(**kw):
    sent = []
    d = SimpleNamespace(cfg=SimpleNamespace(ignore_radius=5.0, report_resend_s=4.0), known_ids=set(), known_sites=[],
                        imaged_ids=set(), imaged_sites=[], unacked=[], **kw)
    d._send_report = lambda rep, t: (sent.append((t, rep["key"])), rep.__setitem__("t_sent", t))
    return d, sent


def _rep(key, marker_id, xy=(10.0, 10.0), t_sent=0.0):
    return {"key": key, "marker_id": marker_id, "xy": xy, "t_sent": t_sent, "parts": []}


def test_a_report_the_gcs_holds_without_its_image_is_sent_again():
    d, sent = _drone()
    d.unacked = [_rep("uav_4:2:404.0", 2)]
    d.known_ids, d.known_sites = {2}, [(10.0, 10.0)]           # the report text is in, the image is not
    Agent._service_reports(d, 10.0, True)
    assert [u["key"] for u in d.unacked] == ["uav_4:2:404.0"]
    assert sent == [(10.0, "uav_4:2:404.0")]


def test_a_report_whose_image_is_in_is_acknowledged():
    d, sent = _drone()
    d.unacked = [_rep("uav_4:2:404.0", 2), _rep("uav_5:thermal:500.0", None, xy=(50.0, 50.0))]
    d.imaged_ids, d.imaged_sites = {2}, [(52.0, 50.0)]           # marker 2's image, and one within the ignore radius
    Agent._service_reports(d, 10.0, True)
    assert d.unacked == [] and sent == []


def test_not_connected_nothing_is_sent():
    d, sent = _drone()
    d.unacked = [_rep("uav_4:2:404.0", 2)]
    Agent._service_reports(d, 10.0, False)
    assert len(d.unacked) == 1 and sent == []


def test_the_gcs_lists_only_complete_images():
    recs = {"a": ReportRec("a", "uav_1", 3, None, (1.0, 2.0), 100.0, t_report_rx=101.0, n_chunks=16, t_complete=120.0),
            "b": ReportRec("b", "uav_2", 4, None, (5.0, 6.0), 100.0, t_report_rx=101.0, n_chunks=16),
            "c": ReportRec("c", "uav_3", None, "thermal", (7.0, 8.0), 100.0, t_report_rx=101.0, t_complete=110.0)}
    ids, sites = GCSBrain._imaged(SimpleNamespace(reports=recs))
    assert ids == [3] and sorted(sites) == [(1.0, 2.0), (7.0, 8.0)]
