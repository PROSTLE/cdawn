"""Batch evaluation over seeds x disturbance profiles x evaluator parameters (docs/02 §5, M12).

    python -m cdawn.eval.batch --scenario uavsim_forest_500 --seeds 1-4 --profiles baseline,fail1 \
        --rcomm 50,100 --workers 6

Every number comes from metrics.from_logs over the run's own events/judge logs. Writes
eval_results/<stamp>/runs.jsonl (one record per run, with provenance) and summary.md (mean ± std,
N stated), ready for template §10.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import numpy as np
import yaml

from ..config.loader import PROJECT_ROOT, SCENARIOS_DIR
from .metrics import from_logs

METRIC_ROWS = [
    ("Mission", "Completion rate", "completion_rate", "%"),
    ("Mission", "Completion time (last delivery, s)", "completion_time_s", ""),
    ("Mission", "Priority-weighted score", "priority_score", ""),
    ("Mission", "Reports within 10 s with image", "in_deadline", ""),
    ("Mission", "Spawn-to-detect mean (s)", "spawn_to_detect_mean_s", ""),
    ("Mission", "Geolocation error mean (m)", "geoloc_err_mean_m", ""),
    ("Communication", "Packet delivery ratio, reports (%)", "pdr_report", "%"),
    ("Communication", "Detect-to-GCS p50 (s)", "detect_to_gcs_p50_s", ""),
    ("Communication", "Connectivity availability (%)", "connectivity", "%"),
    ("Communication", "Communication downtime (s)", "downtime_s", ""),
    ("Autonomy", "Relay reallocations (count)", "relay_reallocations", ""),
    ("Autonomy", "Recovery time (s)", "recovery_mean_s", ""),
    ("Safety", "Collision count", "collisions", ""),
    ("Safety", "Min. inter-UAV separation (m)", "min_sep_m", ""),
    ("Safety", "Separation violations", "separation_violations", ""),
    ("Safety", "Out-of-charge", "out_of_charge", ""),
    ("Safety", "Geofence exits", "geofence_exits", ""),
    ("Safety", "Longest sortie (s)", "longest_sortie_s", ""),
    ("Safety", "Sorties over T_MAX_BATTERY", "sortie_overtime", ""),
    ("Safety", "Sorties over T_MAX_BATTERY after a limit drop (tolerated)", "sortie_overtime_tolerated", ""),
    ("Safety", "Safety-layer conflicts flagged", "safety_interventions", ""),
    ("Safety", "Safety-layer interventions that changed a command", "safety_interventions_acting", ""),
    ("Safety", "Every drone home at the end", "all_home", ""),
]


def parse_seeds(s: str) -> list[int]:
    out = []
    for part in s.split(","):
        if "-" in part:
            a, b = part.split("-")
            out += list(range(int(a), int(b) + 1))
        elif part:
            out.append(int(part))
    return out


def _apply(sim, step: dict) -> None:
    c = step["cmd"]
    x0, x1, y0, y1 = sim.world.extent
    if c == "fail":
        role = step.get("role", "any")
        from ..twin.roles import role_of
        pick = [n for n, v in sim.vehicles.items() if v.alive and not v.on_ground and v.status != "switched_off"
                and (role == "any" or role_of(sim.agents[n], v) == role)]   # a switched-off drone is lost already
        if pick:                    # a varied seed's draw (B04 step 0) picks among them; else the first, as always
            u = step.get("pick_u")
            name = pick[int(u * len(pick)) if u is not None else 0]
            # `fail`: the panel's switch off (07 D145); `mode: crash`: the airframe falls where it is
            (sim.crash_uav if step.get("mode") == "crash" else sim.fail_uav)(name)
    elif c == "set_param":
        sim.set_param(step["name"], float(step["value"]))
    elif c == "gcs_outage":
        sim.gcs_outage(bool(step["on"]))
    elif c == "interference":
        sim.add_interference(x0 + step["fx"] * (x1 - x0), y0 + step["fy"] * (y1 - y0))
    elif c == "emergency":
        sim.emergency(x0 + step["fx"] * (x1 - x0), y0 + step["fy"] * (y1 - y0))


def vary_schedule(schedule: list[dict], seed: int) -> list[dict]:
    """A profile's disturbances as a varied seed flies them (brief B04 step 0, F9, 07 D139). A step with
    `vary_t: [lo, hi]` moves by an offset drawn uniformly in that range; steps of one profile that carry the same
    range share one draw, so `fail3`'s three losses stay simultaneous and `gcs_outage` keeps its length. A step
    with `pick: random` fails a drone drawn among the candidates, not the first. Without these keys a step is
    unchanged. The draws come from the seed alone, on a stream of their own."""
    rng = np.random.default_rng([int(seed), 0xB04, 1])
    shift: dict[tuple, float] = {}
    out = []
    for st in schedule:
        st = dict(st)
        vt = st.pop("vary_t", None)
        if vt is not None:
            key = tuple(float(x) for x in vt)
            if key not in shift:
                shift[key] = float(rng.uniform(*key))
            st["t"] = round(float(st["t"]) + shift[key], 2)
        if st.pop("pick", None) == "random":
            st["pick_u"] = float(rng.random())
        out.append(st)
    return out


def plain_schedule(schedule: list[dict]) -> list[dict]:
    """A profile's disturbances with the varied-seed keys dropped: exactly as before B04 step 0."""
    return [{k: v for k, v in st.items() if k not in ("vary_t", "pick")} for st in schedule]


def run_tag(job: dict) -> str:
    """Log-folder tag: profile plus every evaluator parameter the job sets, so jobs that share a
    seed never share a folder (05 W6.1)."""
    parts = [str(job.get("profile") or "run")]
    for k, v in sorted((job.get("params") or {}).items()):
        parts.append(f"{k}{v:g}" if isinstance(v, (int, float)) else f"{k}{v}")
    if job.get("fleet"):
        parts.append(f"n{job['fleet']}")
    if job.get("vary"):
        parts.append("vary")
    return "_".join(parts)


def make_sim(job: dict):
    from ..twin.sim import Simulation
    return Simulation(job["scenario"], seed=job["seed"], fleet=job.get("fleet"), log_dir=job.get("log_dir", False),
                      params_override=job.get("params") or None, overrides=job.get("overrides") or None,
                      use_tuned=job.get("use_tuned", True), run_tag=run_tag(job), vary=bool(job.get("vary")))


def run_one(job: dict) -> dict:
    t0 = time.time()
    sim = make_sim(job)
    sch = job.get("schedule", [])
    sch = vary_schedule(sch, job["seed"]) if job.get("vary") else plain_schedule(sch)
    schedule = sorted(sch, key=lambda s: s["t"])
    k = 0
    while sim.t < sim.duration - 1e-9:
        while k < len(schedule) and sim.t >= schedule[k]["t"]:
            _apply(sim, schedule[k])
            k += 1
        sim.step()
    fin = sim.finish()
    sc = sim.sc
    m = from_logs(sim.rec.events, sim.rec.judge, sc.section("scoring"), list(sc.get("sites.types")),
                  sc.num("comms.report_deadline_s"))
    net = sim.net.summary()
    m["pdr_report"] = net.get("report", {}).get("pdr")
    m["pdr_telemetry"] = net.get("telemetry", {}).get("pdr")
    m["min_sep_m"] = None if math.isinf(sim.min_sep) else round(sim.min_sep, 2)
    rx = [e["t"] for e in sim.rec.events if e["ev"] == "gcs_report"]
    m["completion_time_s"] = max(rx) if rx else None
    prov = sim.rec.events[0]
    return {"job": {k2: v for k2, v in job.items() if k2 != "schedule"}, "profile": job["profile"], "metrics": m,
            "schedule_flown": schedule,
            "wall_s": round(time.time() - t0, 1), "run_dir": fin["run_dir"],
            "provenance": {k2: prov.get(k2) for k2 in ("code_version", "scenario_sha256", "world_fingerprint",
                                                       "params", "seed", "fleet")}}


def summarise(records: list[dict]) -> str:
    groups: dict[tuple, list[dict]] = {}
    for r in records:
        key = (r["job"]["scenario"], r["profile"], json.dumps(r["job"].get("params") or {}, sort_keys=True))
        groups.setdefault(key, []).append(r["metrics"])
    lines = ["# Batch results", "",
             "Every value: mean ± std over N seeds, computed by cdawn.eval.metrics from the run logs.", ""]
    for (scen, prof, params), ms in sorted(groups.items()):
        lines += [f"## {scen} · profile `{prof}` · params {params} · N = {len(ms)}", "",
                  "| Category | Metric | Value |", "|---|---|---|"]
        for cat, label, key, unit in METRIC_ROWS:
            vals = [m.get(key) for m in ms if m.get(key) is not None]
            if not vals:
                cell = "–"
            else:
                a = np.array(vals, float) * (100 if unit == "%" else 1)
                cell = f"{a.mean():.2f} ± {a.std(ddof=1) if len(a) > 1 else 0:.2f}" + (" %" if unit == "%" else "")
            lines.append(f"| {cat} | {label} | {cell} |")
        lines.append("")
    return "\n".join(lines)


def make_jobs(scenario: str, seeds: list[int], profile_names: list[str], rcomms: list, profiles: dict,
              fleet: int | None = None, log_dir: str | bool = False, vary: bool = False) -> list[dict]:
    jobs = []
    for prof in profile_names:
        for rc in rcomms:
            for seed in seeds:
                jobs.append({"scenario": scenario, "seed": seed, "profile": prof, "schedule": profiles[prof] or [],
                             "fleet": fleet, "params": ({"R_COMM": rc} if rc else None), "log_dir": log_dir,
                             **({"vary": True} if vary else {})})
    return jobs


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--scenario", default="uavsim_forest_500")
    ap.add_argument("--seeds", default="1-3")
    ap.add_argument("--profiles", default="baseline")
    ap.add_argument("--rcomm", default="", help="comma list of R_COMM values to sweep (default: params.yaml)")
    ap.add_argument("--fleet", type=int, default=None)
    ap.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 2) - 2))
    ap.add_argument("--keep-logs", action="store_true")
    ap.add_argument("--vary", action="store_true", help="a seed also draws the loss times, the lost drones, the "
                    "take-off delays and the dead time (B04 step 0; scenario vehicle.vary, profiles' vary_t / pick)")
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    profiles = yaml.safe_load((SCENARIOS_DIR / "eval_profiles.yaml").read_text(encoding="utf-8"))
    out = Path(a.out) if a.out else PROJECT_ROOT / "eval_results" / time.strftime("%Y%m%dT%H%M%S")
    out.mkdir(parents=True, exist_ok=True)
    rcomms = [float(x) for x in a.rcomm.split(",") if x] or [None]
    jobs = make_jobs(a.scenario, parse_seeds(a.seeds), a.profiles.split(","), rcomms, profiles, a.fleet,
                     str(out / "logs") if a.keep_logs else False, vary=a.vary)
    print(f"{len(jobs)} runs on {a.workers} workers -> {out}")
    records = []
    with ProcessPoolExecutor(max_workers=a.workers) as ex, open(out / "runs.jsonl", "w", encoding="utf-8") as f:
        futs = {ex.submit(run_one, j): j for j in jobs}
        for fu in as_completed(futs):
            r = fu.result()
            records.append(r)
            f.write(json.dumps(r, default=str) + "\n")
            f.flush()
            m = r["metrics"]
            print(f"  {r['profile']:<12} seed={r['job']['seed']:<3} R_COMM={r['job'].get('params')} "
                  f"found={m['sites_found']}/{m['sites_spawned']} in10s={m['in_deadline']} "
                  f"score={m['priority_score']} minsep={m['min_sep_m']} bad={m['collisions']}/{m['out_of_charge']}/{m['geofence_exits']} "
                  f"({r['wall_s']} s)", flush=True)
    (out / "summary.md").write_text(summarise(records), encoding="utf-8")
    print(f"summary: {out / 'summary.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
