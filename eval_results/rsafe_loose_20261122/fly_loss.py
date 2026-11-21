"""Drone loss on a line flown at a start-of-run R_SAFE (07 D199 follow-up, issue 1): `../rsafe_start_20261121/fly_start.py`
(B04's gate driver, the seed varying the flight, fleet = analyser's `fleet_needed` + SPARES, R_SAFE and T_MAX_BATTERY set
at the start as the evaluators set them in params.yaml, S22) with a disturbance profile from `scenarios/eval_profiles.yaml`.
Twin only.

    SPARES=1 python eval_results/rsafe_loose_20261122/fly_loss.py --profile fail1 --rcomm 50 --rsafe 25 --seed 2 --out <dir>

With --fleet N the fleet is N drones (a fleet smaller than the line at policy.relay_spacing_fraction needs).

Writes <out>/<profile>_rc<R_COMM>_rs<R_SAFE>[_f<fleet>]_s<seed>.json: fly.py's record plus the start values, the relay spacing the
line flew, the bridge events (ordered, launched, none found) and each loss with 07 D121's recovery (cdawn.eval.metrics).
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
ap.add_argument("--profile", default="baseline")
ap.add_argument("--rcomm", type=float, required=True)
ap.add_argument("--rsafe", type=float, required=True)
ap.add_argument("--tmax-min", type=float, default=None)
ap.add_argument("--seed", type=int, default=1)
ap.add_argument("--out", required=True)
ap.add_argument("--fleet", type=int, default=None, help="a fixed fleet instead of fleet_needed + SPARES")
a = ap.parse_args()
ep = load_params()
tmax_min = a.tmax_min if a.tmax_min is not None else ep.t_max_battery_s / 60.0
params = {"R_COMM": a.rcomm, "R_SAFE": a.rsafe, "T_MAX_BATTERY": tmax_min}
out = Path(a.out)
tag = f"{a.profile}_rc{a.rcomm:g}_rs{a.rsafe:g}" + (f"_f{a.fleet}" if a.fleet else "") + f"_s{a.seed}"

_orig = _b.run_one
_b.run_one = lambda job: _orig({**job, "vary": True, "params": params})
drv = root / "eval_results" / "b02_worker5_20261117" / "fly.py"
src = drv.read_text(encoding="utf-8")
subs = [("    return min(ch.fleet_needed, len(w.pads))",
         f"    return min(ch.fleet_needed + {int(os.environ.get('SPARES', '1'))}, len(w.pads))" if a.fleet is None
         else f"    return {a.fleet}"),
        ("fm.inputs_from_scenario(sc, man, r_comm, ep.r_safe_m, ep.t_max_battery_s)",
         f"fm.inputs_from_scenario(sc, man, r_comm, {a.rsafe!r}, {tmax_min * 60.0!r})"),
        ('(out / f"{a.profile}_s{a.seed}_r{a.rcomm:g}.json")', f'(out / "{tag}.json")')]
for old, new in subs:
    assert old in src, f"fly.py changed: {old}"
    src = src.replace(old, new)
sys.argv = [str(drv), "--profile", a.profile, "--rcomm", f"{a.rcomm:g}", "--seed", str(a.seed), "--out", str(out)]
try:
    exec(compile(src, str(drv), "exec"), {"__name__": "__main__", "__file__": str(drv)})
except SystemExit:
    pass
f = out / f"{tag}.json"
res = json.loads(f.read_text(encoding="utf-8"))
sc = load_scenario("uavsim_forest_500")
evf = Path(res["run_dir"]) / "events.jsonl"
ev = [json.loads(line) for line in evf.read_text().splitlines()] if evf.exists() else []
sched = next((e for e in ev if e.get("ev") == "conveyor_schedule"), {})
res["start"] = params
res["relay_spacing_fraction"] = sched.get("relay_spacing_fraction", sc.num("policy.relay_spacing_fraction"))
res["bridges"] = {k: sum(1 for e in ev if e.get("ev") == k)
                  for k in ("bridge_ordered", "bridge_taken", "bridge_launch", "bridge_down", "bridge_none",
                            "bridge_dropped", "bridge_refused", "bridge_recalled")}
res["bridge_none_entries"] = sorted({(e.get("lost"), e.get("entry"), e.get("slot")) for e in ev
                                     if e.get("ev") == "bridge_none"}, key=str)
res["losses"] = res["metrics"].get("conveyor_losses")
res["run_dir"] = os.path.relpath(res["run_dir"], root)          # relative: the repo is public
f.write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
