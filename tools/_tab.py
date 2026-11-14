import json, sys
rows = [json.loads(l) for l in open(sys.argv[1])]
rows.sort(key=lambda r: (r["scenario"], str(r.get("tag", "")), (r["params"] or {}).get("R_COMM", 50), r["seed"]))
for r in rows:
    print(f'{r["scenario"]:18s} {str(r.get("tag", "")):10s} R {(r["params"] or {}).get("R_COMM", 50)!s:6} seed {r["seed"]}  found {r["sites_found"]}/{r["sites_spawned"]}  in10s {r["in_deadline"]}  score {r["priority_score"]:.4f}  conn {r["connectivity"]}  minsep {r["min_sep_m"]}  viol {r["separation_violations"]}  coll {r["collisions"]}  ooc {r["out_of_charge"]}  fence {r["geofence_exits"]}')
