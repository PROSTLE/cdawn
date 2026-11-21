"""07 D199: one row per start-of-run flight (`fly_start.py`), from its result file. Hard-constraint columns: closest pair,
separation violations (judged against the R_SAFE in force), collisions, geofence exits, flat batteries, sorties over
T_MAX_BATTERY, every drone home. Twin only.
    python eval_results/rsafe_start_20261121/start_table.py <out dir>"""
import json
import sys
from pathlib import Path

rows = []
for f in sorted(Path(sys.argv[1]).glob("start_*.json")):
    r = json.loads(f.read_text())
    st = r["start"]
    rows.append((st["R_COMM"], st["R_SAFE"], st["T_MAX_BATTERY"], r["seed"], r))
print("| R_COMM | R_SAFE | T_MAX min | seed | spacing | fleet | slots | sites | connectivity | in 10 s | closest pair m |"
      " sep. viol. | collisions | fence exits | flat | overtime | longest sortie s | all home | safety acting |")
print("|" + "---|" * 19)
hard = 0
for rc, rs, tm, s, r in sorted(rows, key=lambda x: x[:4]):
    m = r["metrics"]
    h = [r["separation_violations"], r["collisions"], r["geofence_exits"], r["out_of_charge"], r["sortie_overtime"]]
    hard += sum(int(x or 0) for x in h) + (0 if r["all_home"] else 1)
    found = f'{r["sites_found"]}/{r["sites_spawned"]}'
    print(f'| {rc:g} | {rs:g} | {tm:g} | {s} | {r["relay_spacing_fraction"]:g} | {r["fleet"]} | {r["n_slots"]} | {found} | '
          f'{r["connectivity"]:.3f} | {r["in_deadline"]} | {r["min_sep_m"]} | ' + " | ".join(str(x) for x in h)
          + f' | {r["longest_sortie_s"]} | {r["all_home"]} | {r["safety_interventions_acting"]} |')
print(f"\n{len(rows)} flights; hard-constraint events (incl. a drone not home): {hard}")
