"""07 D199: B04's gate driver (`../b04_worker2_20261118/fly_gate.py`: B02's `fly.py`, the seed varying the flight, fleet =
analyser's `fleet_needed` + SPARES) with R_SAFE and T_MAX_BATTERY set at the start of the run as the evaluators set them
in params.yaml (S22), not only R_COMM. The fleet is sized for those values, as the console's New run does. Twin only.

    SPARES=1 python eval_results/rsafe_start_20261121/fly_start.py --rcomm 50 --rsafe 23 [--tmax-min 20] --seed 2 --out <dir>

Writes <out>/start_rc<R_COMM>_rs<R_SAFE>_tm<T_MAX min>_s<seed>.json: fly.py's record plus the start values and the relay
spacing the line flew (`relay_spacing_fraction`, from the GCS's `conveyor_schedule` event when it is not the scenario's).
"""
import argparse
import json
import os
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root))
from cdawn.config import load_params, load_scenario  # noqa: E402
from cdawn.eval import batch as _b  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--rcomm", type=float, required=True)
ap.add_argument("--rsafe", type=float, required=True)
ap.add_argument("--tmax-min", type=float, default=None)
ap.add_argument("--seed", type=int, default=1)
ap.add_argument("--out", required=True)
a = ap.parse_args()
ep = load_params()
tmax_min = a.tmax_min if a.tmax_min is not None else ep.t_max_battery_s / 60.0
params = {"R_COMM": a.rcomm, "R_SAFE": a.rsafe, "T_MAX_BATTERY": tmax_min}
out = Path(a.out)
tag = f"start_rc{a.rcomm:g}_rs{a.rsafe:g}_tm{tmax_min:g}_s{a.seed}"

_orig = _b.run_one
_b.run_one = lambda job: _orig({**job, "vary": True, "params": params})
drv = root / "eval_results" / "b02_worker5_20261117" / "fly.py"
src = drv.read_text(encoding="utf-8")
subs = [("    return min(ch.fleet_needed, len(w.pads))",
         f"    return min(ch.fleet_needed + {int(os.environ.get('SPARES', '1'))}, len(w.pads))"),
        ("fm.inputs_from_scenario(sc, man, r_comm, ep.r_safe_m, ep.t_max_battery_s)",
         f"fm.inputs_from_scenario(sc, man, r_comm, {a.rsafe!r}, {tmax_min * 60.0!r})"),
        ('(out / f"{a.profile}_s{a.seed}_r{a.rcomm:g}.json")', f'(out / "{tag}.json")')]
for old, new in subs:
    assert old in src, f"fly.py changed: {old}"
    src = src.replace(old, new)
sys.argv = [str(drv), "--profile", "baseline", "--rcomm", f"{a.rcomm:g}", "--seed", str(a.seed), "--out", str(out)]
try:
    exec(compile(src, str(drv), "exec"), {"__name__": "__main__", "__file__": str(drv)})
except SystemExit:
    pass
f = out / f"{tag}.json"
res = json.loads(f.read_text(encoding="utf-8"))
sc = load_scenario("uavsim_forest_500")
ev = [json.loads(line) for line in (Path(res["run_dir"]) / "events.jsonl").read_text().splitlines()] \
    if (Path(res["run_dir"]) / "events.jsonl").exists() else []
sched = next((e for e in ev if e.get("ev") == "conveyor_schedule"), {})
res["start"] = params
res["relay_spacing_fraction"] = sched.get("relay_spacing_fraction", sc.num("policy.relay_spacing_fraction"))
res["run_dir"] = os.path.relpath(res["run_dir"], root)          # relative: the repo is public
f.write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
