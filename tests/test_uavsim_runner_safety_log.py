"""Brief B10 step 1 (B09 follow-up a, B09 review finding 3): the `uavsim` runner writes the safety layer's
interventions into its `mission_end` event, as the twin does (`safety_interventions`, `safety_interventions_acting`
with the twin's rule: some `dv` component over 0.01 m/s), plus the list itself: drone, `t` on the runner's clock,
`min_cpa_m`, `dv`, `tag`. Every agent's own layer counts, each once. Uses the fake fleet of
`test_uavsim_conveyor_hook.py`. Skipped where pymavlink is not installed."""

from __future__ import annotations

import json

import pytest

pytest.importorskip("pymavlink")

from cdawn.autonomy.observations import Beacon  # noqa: E402
from cdawn.autonomy.safety import SafetyConfig, SafetyLayer  # noqa: E402

from tests.test_uavsim_conveyor_hook import _runner, b08_params  # noqa: E402,F401


def _head_on(layer: SafetyLayer, t: float, sysid: int, tag: str) -> None:
    """A real call of the layer: two drones closing head-on at 5 m/s each, 30 m apart on one layer."""
    other = Beacon("x", 99, (30.0, 0.0, 20.0), (-5.0, 0.0, 0.0), t, "SEARCH", False, 600.0)
    layer.filter(t, sysid, (0.0, 0.0, 20.0), (5.0, 0.0, 0.0), [other], 0.0, v_now=(5.0, 0.0, 0.0), tag=tag)


def _mission_end(run_dir) -> dict:
    evs = [json.loads(line) for line in (run_dir / "events.jsonl").read_text().splitlines()]
    ends = [e for e in evs if e.get("ev") == "mission_end"]
    assert len(ends) == 1
    return ends[0]


def test_mission_end_carries_the_safety_layers_interventions(b08_params, tmp_path):
    r, m, _ = _runner(b08_params, tmp_path)
    r.connect()
    t0 = r.t_start
    while r.t < t0 + 120.0:                          # the fleet flies: whatever the layer flags is kept
        r.step(allow_launch=True)
    flown = len(r.safety.interventions)
    d0, d1 = m.vehicles[0], m.vehicles[1]
    _head_on(r.safety, r.t, d0.sysid, "station")
    # an agent flying with a layer of its own: counted too, and the shared one only once
    own = SafetyLayer(SafetyConfig.from_scenario(r.sc), r.air)
    r.agents[d1.name].safety = own
    _head_on(own, r.t + 0.5, d1.sysid, "slide")
    s = r.finish("test")
    e = _mission_end(tmp_path / "run")
    assert e["safety_interventions"] == s["safety_interventions"] == flown + 2
    iv = e["safety_intervention_list"]
    assert len(iv) == flown + 2
    assert all(set(x) == {"drone", "t", "min_cpa_m", "dv", "tag"} for x in iv)
    assert [x["t"] for x in iv] == sorted(x["t"] for x in iv)
    acting = sum(1 for x in iv if max(abs(c) for c in x["dv"]) > 0.01)      # the twin's rule
    assert e["safety_interventions_acting"] == acting
    a, b = iv[-2], iv[-1]                            # the two injected above are the latest
    assert (a["drone"], a["tag"], b["drone"], b["tag"]) == (d0.name, "station", d1.name, "slide")
    assert a["t"] == pytest.approx(r.t) and b["t"] == pytest.approx(r.t + 0.5)
    assert max(abs(c) for c in a["dv"]) > 0.01      # head-on: the layer changed the command
    assert max(abs(c) for c in b["dv"]) > 0.01


def test_schedule_summary_says_split_and_times_the_design(b08_params, tmp_path):
    r, _, _ = _runner(b08_params, tmp_path)
    r.connect()
    s = r.schedule_summary()
    assert s["split"] is bool(r.conveyor.ch.split)
    assert 0.0 < s["covered_fraction"] <= 1.0
    assert s["design_wall_s"] is not None and s["design_wall_s"] >= 0.0
    ev = [e for e in r.rec.events if e.get("ev") == "conveyor_schedule"]
    assert ev and ev[0]["design_wall_s"] == s["design_wall_s"]


def test_the_schedule_is_built_before_any_drone_connects(b08_params, tmp_path, monkeypatch):
    """B14 review F3: on the 1 km world the design takes minutes; built after `t_start` it would cost mission time while
    the simulation runs on. The runner builds it first, before the feed starts or any link connects."""
    import cdawn.autonomy.conveyor as cv
    r, _, _ = _runner(b08_params, tmp_path)
    seen = []
    real = cv.schedule_from_scenario

    def spy(*a, **k):
        seen.append((r.t_start, r.feed.started if hasattr(r.feed, "started") else None,
                     [getattr(L, "_connected", None) for L in r.links.values()]))
        return real(*a, **k)

    monkeypatch.setattr(cv, "schedule_from_scenario", spy)
    connects = []
    for L in r.links.values():
        orig = L.connect
        L.connect = (lambda o=orig: (connects.append(len(seen)), o())[1])
    r.connect()
    assert len(seen) == 1                                # once, not again after t_start
    assert connects and all(n == 1 for n in connects)   # every link connected after the build
    assert seen[0][0] is None                            # t_start not yet taken
    assert r.conveyor is not None and r.design_wall_s is not None
