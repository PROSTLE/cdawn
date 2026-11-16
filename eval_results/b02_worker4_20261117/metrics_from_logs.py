"""Metrics of a kept run from its logs on disk (cdawn.eval.metrics.from_logs, as the batch computes them)."""
import gzip, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from cdawn.config import load_scenario
from cdawn.eval.metrics import from_logs

sc = load_scenario("uavsim_forest_500")
for d in sys.argv[1:]:
    d = Path(d)
    def rows(name):
        f = d / name
        op = (lambda: gzip.open(f.with_suffix(f.suffix + ".gz"), "rt", encoding="utf-8")) if not f.exists() else              (lambda: open(f, encoding="utf-8"))
        with op() as fh:
            return [json.loads(l) for l in fh]
    ev, jd = rows("events.jsonl"), rows("judge.jsonl")
    m = from_logs(ev, jd, sc.section("scoring"), list(sc.get("sites.types")), sc.num("comms.report_deadline_s"))
    keys = ("sites_spawned", "sites_found", "in_deadline", "spawn_to_detect_mean_s", "connectivity", "min_sep_m",
            "separation_violations", "collisions", "geofence_exits", "out_of_charge", "longest_sortie_s",
            "sortie_overtime", "recovery_mean_s")
    print(d.name, {k: m.get(k) for k in keys})
    print("  judge events:", sorted({j["ev"] for j in jd}))
