"""Policy tuning by the cross-entropy method (model M10) — the honest meaning of "training the drones".

    python -m cdawn.eval.tune --scenario uavsim_forest_500 --train 1-3 --test 11-13 --pop 10 --iters 3

theta = a few policy parameters (bounds below). Objective per run = priority-weighted score minus a
large penalty per safety event (collision, out-of-charge, geofence exit, separation violation).
CEM: sample a population from a Gaussian, evaluate on the TRAINING seeds, refit to the elite, repeat.
The best theta is then scored on HELD-OUT seeds against the default policy (paired). It is written to
models/policy_theta.json only if it beats the default on the held-out seeds; otherwise the result
is still reported and nothing changes (02 §5).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy import stats

from ..config.loader import PROJECT_ROOT
from .batch import parse_seeds, run_one

SPACE = {                       # policy key: (low, high) — bounds are search limits, not values
    "search_speed_mps": (3.0, 10.0),
    "search_agl_m": (15.0, 30.0),
    "hysteresis": (0.0, 0.6),
    "energy_weight": (0.0, 2.0),
    "relay_spacing_fraction": (0.5, 0.95),
    "tether_margin_s": (0.0, 5.0),
    "k_safety": (1.0, 1.4),
}
SAFETY_PENALTY = 0.25           # objective units lost per safety event (score is in [0, 1])
POLICY_FILE = PROJECT_ROOT / "models" / "policy_theta.json"


def objective(m: dict) -> float:
    bad = m["collisions"] + m["out_of_charge"] + m["geofence_exits"] + m["separation_violations"]
    return float(m["priority_score"]) - SAFETY_PENALTY * bad


def evaluate(theta: dict, scenario: str, seeds: list[int], workers: int) -> list[float]:
    jobs = [{"scenario": scenario, "seed": s, "profile": "baseline", "schedule": [],
             "overrides": {"policy": theta}, "use_tuned": False} for s in seeds]
    with ProcessPoolExecutor(max_workers=workers) as ex:
        return [objective(r["metrics"]) for r in ex.map(run_one, jobs)]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--scenario", default="uavsim_forest_500")
    ap.add_argument("--train", default="1-3")
    ap.add_argument("--test", default="11-13")
    ap.add_argument("--pop", type=int, default=10)
    ap.add_argument("--iters", type=int, default=3)
    ap.add_argument("--elite", type=float, default=0.3)
    ap.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 2) - 2))
    ap.add_argument("--rng", type=int, default=0)
    a = ap.parse_args(argv)
    rng = np.random.default_rng(a.rng)
    keys = list(SPACE)
    lo = np.array([SPACE[k][0] for k in keys])
    hi = np.array([SPACE[k][1] for k in keys])
    mu, sd = (lo + hi) / 2, (hi - lo) / 4
    train, test = parse_seeds(a.train), parse_seeds(a.test)
    history = []
    best = (None, -1e9)
    t0 = time.time()
    for it in range(a.iters):
        pop = np.clip(rng.normal(mu, sd, size=(a.pop, len(keys))), lo, hi)
        scores = []
        for x in pop:
            theta = {k: round(float(v), 4) for k, v in zip(keys, x)}
            s = float(np.mean(evaluate(theta, a.scenario, train, a.workers)))
            scores.append(s)
            if s > best[1]:
                best = (theta, s)
        n_el = max(2, int(round(a.elite * a.pop)))
        el = pop[np.argsort(scores)[-n_el:]]
        mu, sd = el.mean(0), np.maximum(el.std(0), (hi - lo) * 0.03)
        history.append({"iter": it, "mean": float(np.mean(scores)), "max": float(np.max(scores))})
        print(f"iter {it}: mean {np.mean(scores):.3f} max {np.max(scores):.3f} best {best[1]:.3f} "
              f"({time.time() - t0:.0f} s)", flush=True)
    tuned = evaluate(best[0], a.scenario, test, a.workers)
    default = evaluate({}, a.scenario, test, a.workers)
    diff = np.array(tuned) - np.array(default)
    p = float(stats.ttest_rel(tuned, default).pvalue) if len(test) > 1 and np.any(diff) else 1.0
    better = float(np.mean(diff)) > 0 and p < 0.1
    out = {"scenario": a.scenario, "theta": best[0], "train_seeds": train, "test_seeds": test,
           "train_score": best[1], "test_tuned": tuned, "test_default": default,
           "test_mean_diff": float(np.mean(diff)), "paired_t_p": p,
           "verdict": "BETTER" if better else "NOT DISTINGUISHABLE / WORSE", "history": history,
           "objective": f"priority_score - {SAFETY_PENALTY} x safety events", "space": SPACE,
           "created": time.strftime("%Y-%m-%dT%H:%M:%S")}
    rep = PROJECT_ROOT / "eval_results" / f"tune_{a.scenario}_{time.strftime('%Y%m%dT%H%M%S')}.json"
    rep.parent.mkdir(parents=True, exist_ok=True)
    rep.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(json.dumps({k: out[k] for k in ("theta", "test_tuned", "test_default", "paired_t_p", "verdict")}, indent=2))
    if better:
        POLICY_FILE.parent.mkdir(parents=True, exist_ok=True)
        POLICY_FILE.write_text(json.dumps(out, indent=2), encoding="utf-8")
        print(f"written {POLICY_FILE}")
    else:
        print("tuned theta NOT adopted (did not beat the default on held-out seeds); report kept at", rep)
    return 0


def load_tuned(scenario_name: str) -> tuple[dict, str] | None:
    if not POLICY_FILE.exists():
        return None
    blob = POLICY_FILE.read_bytes()
    d = json.loads(blob)
    if d.get("scenario") != scenario_name or d.get("verdict") != "BETTER":
        return None
    return d["theta"], hashlib.sha256(blob).hexdigest()


if __name__ == "__main__":
    raise SystemExit(main())
