"""Brief B05 H4 (07 D214): `tools/uavsim_pad_check.py` passes a drone that ends on its pad or on the open-ground spot
its own last planning event names (B12's `excursion_to_spot`, D142, D145, D175), and fails one off both.

A fake run: a stand-in for the organisers' `uavsim.review.load` and `uavsim.site.SiteLayout` (the tool's only use of
their code) that reads tracks from a JSON file, and a runner event log, as the tool reads them after a flight."""
from __future__ import annotations

import gzip
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from uavsim_pad_check import judge, planned_spots  # noqa: E402

FAKE_REVIEW = '''
import json
from types import SimpleNamespace
def load(path):
    d = json.load(open(path))
    return SimpleNamespace(info={"team": "fake"},
                           tracks={n: SimpleNamespace(xyz=[tuple(p) for p in v], t=[float(i) for i in range(len(v))])
                                   for n, v in d.items()})
'''
FAKE_SITE = '''
class SiteLayout:
    pad_radius_m = 1.6
'''

PAD_A, PAD_B, PAD_C, PAD_D = (-374.0, -15.0), (-374.0, -9.0), (-374.0, -3.0), (-368.0, 3.0)
SPOT_B, SPOT_C = (-374.0, 100.0), (-324.0, 100.0)


def _track(pad, end, z_end=0.2):
    return [(pad[0], pad[1], 0.2), (pad[0], pad[1], 45.0), (end[0], end[1], 30.0), (end[0], end[1], z_end)]


def _events():
    return [
        {"t": 1928.0, "ev": "excursion_ordered", "drone": "d_b", "part": 0, "spot": [-324.0, 100.0]},  # not the commit
        {"t": 2290.0, "ev": "excursion_to_spot", "drone": "d_b", "part": 0, "spot": list(SPOT_B)},
        {"t": 2300.0, "ev": "excursion_to_spot", "drone": "d_c", "part": 1, "spot": list(SPOT_C)},
        {"t": 2001.0, "ev": "conveyor_land_out_planned", "drone": "d_a", "entry": 3, "route": None},
    ]


def _fake_run(tmp: Path, tracks: dict, events: list[dict]) -> tuple[Path, Path, Path]:
    pkg = tmp / "fake_uavsim" / "uavsim"
    pkg.mkdir(parents=True)
    (pkg / "__init__.py").write_text("")
    (pkg / "review.py").write_text(FAKE_REVIEW)
    (pkg / "site.py").write_text(FAKE_SITE)
    log = tmp / "run.json"
    log.write_text(json.dumps(tracks))
    ev = tmp / "events.jsonl.gz"
    ev.write_bytes(gzip.compress("\n".join(json.dumps(e) for e in events).encode()))
    return pkg.parent, log, ev


def _run(*args) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(ROOT / "tools" / "uavsim_pad_check.py"), *map(str, args)],
                          capture_output=True, text=True)


def test_last_spot_named_counts():
    sp = planned_spots(_events())
    assert sp["d_b"][0] == SPOT_B and sp["d_b"][1] == "excursion_to_spot"      # the ordered spot is not the commit
    assert sp["d_c"][0] == SPOT_C
    assert "d_a" not in sp                                                      # a land-out plan with no route


def test_spot_exempts_and_off_both_fails(tmp_path):
    tracks = {"d_a": _track(PAD_A, (PAD_A[0] + 0.05, PAD_A[1])),               # home
              "d_b": _track(PAD_B, (SPOT_B[0] + 0.4, SPOT_B[1] - 0.3)),        # on its sweep spot (0.5 m)
              "d_c": _track(PAD_C, (SPOT_C[0] + 3.0, SPOT_C[1])),              # 3 m off its spot: off both
              "d_d": _track(PAD_D, (-300.0, 50.0))}                            # no spot at all, off its pad
    fake, log, ev = _fake_run(tmp_path, tracks, _events())
    out = tmp_path / "h4.json"
    r = _run(log, "--uavsim", fake, "--events", ev, "--json", out)
    assert r.returncode == 1, r.stdout + r.stderr
    rows = {v["vehicle"]: v for v in json.loads(out.read_text())["vehicles"]}
    assert rows["d_a"]["pass"] and rows["d_a"]["on_own_pad"]
    assert rows["d_b"]["pass"] and rows["d_b"]["on_planned_spot"] and rows["d_b"]["spot_event"] == "excursion_to_spot"
    assert not rows["d_c"]["pass"] and abs(rows["d_c"]["spot_offset_m"] - 3.0) < 1e-9
    assert not rows["d_d"]["pass"] and rows["d_d"]["spot"] is None
    assert "ON SPOT (excursion_to_spot)" in r.stdout and "H4 (tolerance 1 m" in r.stdout


def test_all_on_pad_or_spot_passes_and_without_events_spot_fails(tmp_path):
    tracks = {"d_a": _track(PAD_A, PAD_A), "d_b": _track(PAD_B, SPOT_B), "d_c": _track(PAD_C, SPOT_C)}
    fake, log, ev = _fake_run(tmp_path, tracks, _events())
    assert _run(log, "--uavsim", fake, "--events", ev).returncode == 0
    assert _run(log, "--uavsim", fake).returncode == 1                          # pad only, as before 07 D214


def test_hovering_over_the_spot_is_not_down():
    tracks = {"d_b": ((*PAD_B, 0.2), (*SPOT_B, 12.5), 0.2, 2400.0)}
    rows, ok = judge(tracks, planned_spots(_events()))
    assert not ok and not rows[0]["on_ground"]


def test_pad_tolerance_is_h4s_one_metre():
    tracks = {"d_a": ((*PAD_A, 0.2), (PAD_A[0] + 1.2, PAD_A[1], 0.2), 0.2, 3000.0)}  # inside their 1.6 m pad radius
    rows, ok = judge(tracks, {})
    assert not ok and not rows[0]["on_own_pad"]
