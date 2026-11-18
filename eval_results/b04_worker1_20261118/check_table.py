"""Brief B04's check-set table from the JSON files B02's flight driver writes (`fly.py`, `fly_extra.py`,
`fly_failtimes.py`, `fly_vary.py`): hard-constraint counts, closest pair, connectivity, reports inside 10 s, sites
found, 07 D121 recovery per loss with the loss's slot (`metrics.conveyor_losses`, step 0 (a); "never" written as
never), the driver's first return to a full count beside it (labelled), all_home over every drone not lost to an
injected failure (F10), and the GCS's loss alarms.

    python eval_results/b04_worker1_20261118/check_table.py <dir> [<dir> ...]
"""
import json
import sys
from pathlib import Path


def loss_cell(m: dict) -> str:
    ls = m.get("conveyor_losses")
    if not ls:
        return "–"
    out = []
    for x in ls:
        where = (f"{x['slot_kind']} {x['slot']:g}" if x.get("slot_kind") else x.get("phase", "?"))
        if x.get("after_line_end"):
            r = "after the line's end"
        elif x.get("never"):
            r = "never"
        else:
            r = f"{x['recovery_s']:g} s"
        out.append(f"{x['t']:g} s {x['drone']} ({where}): {r}")
    return "; ".join(out)


def rows(dirs):
    for d in dirs:
        for p in sorted(Path(d).glob("*_s*_r*.json")):
            r = json.loads(p.read_text(encoding="utf-8"))
            r["_group"] = Path(d).name
            yield r


def main(argv) -> int:
    print("| group | profile | `R_COMM` | seed | fleet | collisions / sep. viol. / fence / flat / overtime (tolerated) | "
          "closest pair (m) | connectivity | inside 10 s | found | D121 recovery per loss (slot) | "
          "driver: first full again (s) | all home (F10) | loss alarms |")
    print("|" + "---|" * 14)
    for r in sorted(rows(argv[1:]), key=lambda r: (r["_group"], r["profile"], r["r_comm"], r["seed"])):
        m = r["metrics"]
        cov = m.get("connectivity")
        print(f"| {r['_group']} | `{r['profile']}` | {r['r_comm']:g} | {r['seed']} | {r['fleet']} | "
              f"{m['collisions']} / {m['separation_violations']} / {m['geofence_exits']} / {m['out_of_charge']} / "
              f"{m['sortie_overtime']} ({m.get('sortie_overtime_tolerated', 0)}) | {m['min_sep_m']} | "
              f"{'' if cov is None else f'{100 * cov:.1f} %'} | {m['in_deadline']} of {m['sites_spawned']} | "
              f"{m['sites_found']} | {loss_cell(m)} | {r.get('recovery_whole_again_s')} | {m.get('all_home')} | "
              f"{r.get('drone_lost_alarms')} |")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
