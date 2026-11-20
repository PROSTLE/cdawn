"""B05 review F1 (07 D180): H5 for a bridge spare's landing is timed against the apron window its own route reserved
(`land_hold_s` - 2 s from its scheduled descent start), not the 45 m conveyor layer's 34.5 s.
`tools/uavsim_apron_gap.bridge_landings` reads the route from `bridge_recalled`, else from `bridge_ordered`
(`t_desc = t_land - land_hold(z)`), and the disarm from the drone's `Disarming` status text. A fake fleet's event log
here; the combined `uavsim` flight's log where this checkout has it."""

from __future__ import annotations

import gzip
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from uavsim_apron_gap import bridge_landings  # noqa: E402

SPARE = "ardupilot_iris_gimbal_19"
HOLD = lambda z: 36.5 + (z - 45.0) / 2.0           # noqa: E731  the line's budget, plus the extra height at 2 m/s


def _fleet(disarm_t=None, recall=None, other_disarm_t=None):
    ev = [{"t": 491.5, "ev": "bridge_ordered", "drone": SPARE, "lost": "ardupilot_iris_gimbal_13", "entry": 14,
           "t0": 788.0, "t_join": 857.42, "t_leave": 1213.93, "t_land": 1324.0, "z": 70.0},
          {"t": 788.0, "ev": "bridge_launch", "drone": SPARE, "entry": 14}]
    if other_disarm_t is not None:            # another drone's disarm is not the spare's
        ev.append({"ev": "statustext", "t": other_disarm_t, "text": "Disarming motors", "drone": "ardupilot_iris_gimbal_3"})
    if recall is not None:
        ev.append({"t": recall[0], "ev": "bridge_recalled", "drone": SPARE, "entry": 14, "dropped": recall[1] is None,
                   "clear": True, **({} if recall[1] is None else {"t_desc": recall[1], "t_land": recall[2],
                                                                    "spot": None})})
    if disarm_t is not None:
        ev.append({"ev": "statustext", "t": disarm_t, "text": "Disarming motors", "drone": SPARE})
    return ev


def test_an_ordered_bridge_is_timed_from_its_routes_hold():
    (r,) = bridge_landings(_fleet(disarm_t=1316.86, other_disarm_t=1290.0), HOLD)
    assert r["source"] == "bridge_ordered" and r["t_desc"] == 1275.0 and r["land_hold_s"] == 49.0
    assert r["descent_start_to_disarm_s"] == 41.86 and r["limit_s"] == 47.0 and not r["over_window"]


def test_the_45m_tripwire_is_not_applied_to_a_bridge():
    (r,) = bridge_landings(_fleet(disarm_t=1275.0 + 40.0), HOLD)
    assert r["descent_start_to_disarm_s"] == 40.0 > 34.5 and not r["over_window"]


def test_a_disarm_inside_the_last_2_s_of_the_window_fails():
    (r,) = bridge_landings(_fleet(disarm_t=1275.0 + 47.5), HOLD)
    assert r["over_window"] and r["disarm_before_window_end_s"] == 1.5


def test_a_recalled_route_replaces_the_ordered_one():
    (r,) = bridge_landings(_fleet(disarm_t=1303.0, recall=(1250.0, 1255.0, 1304.0)), HOLD)
    assert r["source"] == "bridge_recalled" and r["t_desc"] == 1255.0 and r["descent_start_to_disarm_s"] == 48.0
    assert r["over_window"]          # 48.0 > 49 - 2 from the recalled descent; 28.0 s from the ordered one would pass


def test_a_recalled_route_needs_no_hold():
    (r,) = bridge_landings(_fleet(disarm_t=1316.86, recall=(1272.2, 1275.0, 1324.0)))
    assert r["descent_start_to_disarm_s"] == 41.86 and not r["over_window"]


def test_an_ordered_route_without_the_hold_is_refused():
    with pytest.raises(ValueError):
        bridge_landings(_fleet(disarm_t=1316.86))


def test_no_disarm_or_a_dropped_route_is_left_untimed():
    (r,) = bridge_landings(_fleet(), HOLD)
    assert r["disarm_t"] is None and "descent_start_to_disarm_s" not in r
    (r,) = bridge_landings(_fleet(disarm_t=1316.86, recall=(1272.2, None, None)), HOLD)
    assert r.get("dropped") and "descent_start_to_disarm_s" not in r


def test_an_order_never_launched_is_not_a_landing():
    ev = [e for e in _fleet(disarm_t=1316.86) if e["ev"] != "bridge_launch"]
    assert bridge_landings(ev, HOLD) == []


EV = ROOT / "eval_results/uavsim_b05_20261119/combined/flight_9c1bffc/events.jsonl.gz"


@pytest.mark.skipif(not EV.exists(), reason="the combined flight's log is not in this checkout")
def test_the_combined_flights_spare_passes_its_window():
    ev = [json.loads(x) for x in gzip.open(EV, "rt")]
    (r,) = bridge_landings(ev, HOLD)
    assert (r["drone"], r["source"], r["t_desc"], r["t_land"]) == (SPARE, "bridge_recalled", 1275.0, 1324.0)
    assert r["descent_start_to_disarm_s"] == 41.86 and r["limit_s"] == 47.0 and not r["over_window"]
    no_recall = [e for e in ev if e.get("ev") != "bridge_recalled"]
    (o,) = bridge_landings(no_recall, HOLD)                 # the ordered route gives the same descent start here
    assert o["source"] == "bridge_ordered" and o["t_desc"] == 1275.0
