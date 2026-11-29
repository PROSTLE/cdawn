"""The one-command `uavsim` run guide (docs/RUN_IN_UAVSIM.md): the scripts parse, and a dry run of the defaults is the
hand-in flight (FLIGHTS_PENDING Q7). Runs nothing: no Docker, no simulator."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ["scripts/run_uavsim.sh", "scripts/uavsim_flight.sh", "scripts/uavsim_console.sh"]

pytestmark = pytest.mark.skipif(shutil.which("bash") is None or shutil.which("git") is None, reason="needs bash and git")


@pytest.mark.parametrize("script", SCRIPTS)
def test_script_parses(script):
    subprocess.run(["bash", "-n", str(ROOT / script)], check=True)


def _dry(*args: str) -> str:
    r = subprocess.run(["bash", str(ROOT / "scripts/run_uavsim.sh"), "--dry-run", *args],
                       capture_output=True, text=True, timeout=60, cwd=ROOT)
    assert r.returncode == 0, r.stderr
    return r.stdout


def test_dry_run_defaults_are_the_hand_in_flight():
    out = _dry("--name", "t")
    assert "FLEET=24" in out and "SEED=1734979148" in out and "DURATION=4200" in out and "HEADLESS=1" in out
    assert "/uavsim/scenarios/forest_rescue.yaml" in out            # their scenario, not a copy of ours
    assert "./bin/uavsim up" in out and "./bin/uavsim down" in out
    assert "--schedule-only" in out and "--duration 4200 --panel-port 8790" in out
    assert "tools/mission_log_check.py" in out and "tools/uavsim_bag_check.py" in out
    assert "dry run: nothing was run" in out


def test_dry_run_options_reach_the_runner(tmp_path):
    inj = tmp_path / "inject.jsonl"
    inj.write_text('{"t": 300, "cmd": "set_param", "name": "t_max_battery_min", "value": 20}\n')
    par = tmp_path / "p.yaml"
    par.write_text("R_SAFE: 25\nR_COMM: 100\nT_MAX_BATTERY: 10\n")
    out = _dry("--name", "t", "--fleet", "12", "--seed", "random", "--panel-port", "0", "--inject", str(inj),
               "--params", str(par), "--duration", "3000")
    assert "FLEET=12" in out and "SEED=random" in out
    assert "--seed" not in out.split("./bin/uavsim up", 1)[1].splitlines()[0]   # a fresh layout: no --seed
    assert "--panel-port" not in out and "--inject" in out and "--duration 3000" in out
    assert "R_SAFE: 25 R_COMM: 100 T_MAX_BATTERY: 10" in out


def test_params_without_a_key_is_refused(tmp_path):
    par = tmp_path / "p.yaml"
    par.write_text("R_SAFE: 20\nR_COMM: 50\n")
    r = subprocess.run(["bash", str(ROOT / "scripts/run_uavsim.sh"), "--dry-run", "--params", str(par)],
                       capture_output=True, text=True, timeout=60, cwd=ROOT)
    assert r.returncode != 0 and "T_MAX_BATTERY" in r.stderr
