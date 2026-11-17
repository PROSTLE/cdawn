"""The check set's table, in the columns of eval_results/b02_review4_20261117/flights.md, from the
JSON files `fly_step3.py` writes.   python eval_results/b02_worker5_20261117/check_table.py <dir>"""
import json
import sys
from pathlib import Path

d = Path(sys.argv[1])
rows = sorted((json.loads(p.read_text(encoding="utf-8")) for p in d.glob("*_s*_r*.json")),
              key=lambda r: (r["profile"], r["r_comm"]))
print("| profile | `R_COMM` | seed | fleet | slots | connectivity | inside 10 s | found | appearance → detection (s) | "
      "closest pair (m) | separation violations | longest sortie (s) | overtime | flat | fence | collisions | "
      "interventions changing a command | early exits / battery short | chain first whole (s) | all home | "
      "hand-overs / withheld / double launches (step 5) |")
print("|" + "---|" * 21)
for r in rows:
    m = r["metrics"]
    ind = m.get("in_deadline")
    sites = m.get("sites_spawned")
    cov = r.get("connectivity")
    det = r.get("spawn_to_detect_mean_s")
    print(f"| `{r['profile']}` | {r['r_comm']:g} | {r['seed']} | {r['fleet']} | {r['n_slots']} | "
          f"{'' if cov is None else f'{100 * cov:.1f} %'} | {ind} of {sites} | {r['sites_found']} | "
          f"{'None' if det is None else f'{det:.1f}'} | {r['min_sep_m']} | {r['separation_violations']} | "
          f"{r['longest_sortie_s']} | {r['sortie_overtime']} | {r['out_of_charge']} | {r['geofence_exits']} | "
          f"{r['collisions']} | {r['safety_interventions_acting']} | {r['early_exits']} / {r.get('battery_short', '–')} | {r['chain_full_first_s']} | "
          f"{r['all_home']} | {r.get('handovers', '–')} / {r.get('turns_withheld', '–')} / "
          f"{len(r['double_launches']) if 'double_launches' in r else '–'} |")
