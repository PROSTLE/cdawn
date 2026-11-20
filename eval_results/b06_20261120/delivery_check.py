"""Brief B06 step 6 gate (2026-11-20): each new panel control changes delivery within one planning cycle, read from a
twin run's log. One conveyor flight on `uavsim_forest_500`, seed 1, R_COMM 100, fleet as the check set (fleet_for),
panel commands through the console's Controller path (`Simulation.set_param` / `gcs_outage`), each logged as one
`disturbance`. Per planning cycle (mission.plan_period_s) it prints the radio's attempts and deliveries (all traffic)
and the packets the GCS took in; the disturbance events are read back from the run's own events.jsonl.
    python eval_results/b06_20261120/delivery_check.py <out dir>      (relative, from the worktree root)"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "eval_results" / "b02_worker5_20261117"))

from cdawn.twin.sim import Simulation  # noqa: E402
from fly import fleet_for  # noqa: E402

PLAN = [(600.0, ("set_param", "loss", 0.5)), (640.0, ("set_param", "loss", 1.0)), (680.0, ("set_param", "loss", 0.0)),
        (720.0, ("gcs_outage", True)), (760.0, ("gcs_outage", False))]


def main(out: str) -> None:
    out_p = Path(out)
    out_p.mkdir(parents=True, exist_ok=True)
    s = Simulation("uavsim_forest_500", seed=1, fleet=fleet_for(100.0), log_dir=out_p / "logs",
                   overrides={"policy": {"mode": "conveyor"}}, params_override={"R_COMM": 100.0}, use_tuned=False)
    period = s.sc.num("mission.plan_period_s")
    gcs_in = [0]
    orig = s.gcs.on_packet
    s.gcs.on_packet = lambda pkt, t: (gcs_in.__setitem__(0, gcs_in[0] + 1), orig(pkt, t))[1]
    def tot():
        st = s.net.stats.values()
        return sum(x.attempts for x in st), sum(x.delivered for x in st), gcs_in[0]
    rows, plan, prev, t_next = [], list(PLAN), tot(), 560.0
    while s.t < 800.0 - 1e-9:
        if plan and s.t >= plan[0][0] - 1e-9:
            _, cmd = plan.pop(0)
            s.set_param(cmd[1], cmd[2]) if cmd[0] == "set_param" else s.gcs_outage(cmd[1])
        s.step()
        if s.t >= t_next - 1e-9:
            now = tot()
            if s.t > 560.0 + 1e-9:
                a, d, g = (now[i] - prev[i] for i in range(3))
                rows.append((round(s.t - period, 1), round(s.t, 1), a, d, round(d / a, 3) if a else None, g,
                             s.net.loss, s.gcs_up))
            prev, t_next = now, t_next + period
    s.finish()
    ev = [json.loads(x) for x in (s.run_dir / "events.jsonl").read_text().splitlines()]
    dist = [e for e in ev if e.get("ev") == "disturbance"]
    lines = [f"twin, uavsim_forest_500, seed 1, R_COMM 100, fleet {len(s.vehicles)}, conveyor; planning cycle {period} s; "
             f"log {s.run_dir.relative_to(ROOT) if s.run_dir.is_relative_to(ROOT) else s.run_dir}", "",
             "disturbance events in the run's events.jsonl:"]
    lines += ["  " + json.dumps({k: e[k] for k in ("t", "kind", "name", "value") if k in e}) for e in dist]
    lines += ["", "| cycle from (s) | to (s) | attempts | delivered | delivered / attempt | packets into the GCS | "
              "loss in force | GCS up |", "|---|---|---|---|---|---|---|---|"]
    lines += ["| " + " | ".join(str(x) for x in r) + " |" for r in rows]
    text = "\n".join(lines) + "\n"
    (out_p / "delivery_check.md").write_text(text)
    print(text)


if __name__ == "__main__":
    main(sys.argv[1])
