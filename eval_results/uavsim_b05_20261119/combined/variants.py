"""B05: the combined uavsim flight's twin dry runs on 9c1bffc (fly_twin_combined.py, tags r9c*), one row each, read from
twin_combined_<tag>.json and the run's events in twin_logs_<tag>/ (local, not committed; the json has the summary).
    python eval_results/uavsim_b05_20261119/combined/variants.py > eval_results/uavsim_b05_20261119/combined/variants_twin_20261120.md"""
import gzip, itertools, json, math
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUNS = [("r9c", "15 min at 1250 s (the flight's)"), ("r9c1150", "15 min at 1150 s"), ("r9c1200", "15 min at 1200 s"),
        ("r9c900", "15 min at 900 s"), ("r9c17", "17 min at 1250 s"), ("r9c17_1150", "17 min at 1150 s"),
        ("r9cdrop", "15 min at 1250 s, the drop alone")]


def events(tag):
    for p in (HERE / f"twin_logs_{tag}").glob("*/events.jsonl*"):
        op = gzip.open if p.suffix == ".gz" else open
        with op(p, "rt") as f:
            return [json.loads(s) for s in f]
    return []


print("# The combined flight's twin dry runs on `9c1bffc` (B05, 07 D175)\n")
print("Twin, macOS arm64, fleet 20, `R_COMM` 50, `T_MAX_BATTERY` 20 min, seed 1, the flight's `inject_combined.jsonl` "
      "(radio off for the link drone at 460 s, emergency at 630 s, radio on at 700 s, bit-error rate 1e-3 from 850 to "
      "1000 s, the `T_MAX_BATTERY` drop) with the drop moved or changed as named. `variants.py` reads "
      "`twin_combined_<tag>.json` and the run's own events.\n")
print("| tag | drop | hard-constraint events | closest pair (m) | longest sortie (s) | late turns | bridge recall: spare / GCS | land-outs (spots) | closest two land-outs (m) | connectivity | sites |")
print("|---|---|---|---|---|---|---|---|---|---|---|")
for tag, drop in RUNS:
    d = json.load(open(HERE / f"twin_combined_{tag}.json"))
    ev = events(tag)
    hard = d["separation_violations"] + d["collisions"] + d["geofence_exits"] + d["out_of_charge"] + d["sortie_overtime"]
    rs = [e for e in ev if e["ev"] == "bridge_recalled"]
    rg = [e for e in ev if e["ev"] == "bridge_recalled_gcs"]
    if rs:
        a, g = rs[0], rg[0] if rg else {}
        agree = "agree" if g and (a["dropped"], a["clear"], a["spot"]) == (g.get("dropped"), g.get("clear"), g.get("spot")) else "DIFFER"
        rec = f"t {a['t']}: {'spot ' + str(tuple(a['spot'])) if a['spot'] else 'pad, descent ' + str(a['t_desc'])}, clear {a['clear']}; {agree}"
    else:
        rec = "none (no bridge)"
    outs = [(e["drone"], tuple(e["xy"])) for e in ev if e["ev"] == "conveyor_landed_out"]
    gap = min((math.dist(p, q) for (_, p), (_, q) in itertools.combinations(outs, 2)), default=None)
    print(f"| `{tag}` | {drop} | {hard} | {d['min_sep_m']} | {d['longest_sortie_s']} | {len(d['turn_heard_late'])} | {rec} | "
          f"{len(outs)}: " + ", ".join(f"{n} {tuple(int(c) for c in p)}" for n, p in outs) + f" | {gap if gap is None else round(gap, 1)} | {d['connectivity']} | {d['sites_found']} of {d['sites_spawned']} |")
print("\nHard-constraint events: separation below `R_SAFE`, collisions, fence exits, flat batteries, overtime sorties "
      "(the json's counts). Every drone not landed out is home in each run (`fly_twin_combined.py`'s check; `all_home` "
      "is False only because of the land-outs).")
