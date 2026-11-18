"""B04 step 3's bit-error curve: one row per flight, then the curve (mean over seeds per rate and range).

    python eval_results/b04_worker2_20261118/ber_table.py <worktree>/runs/<dir> [...] > table.md

From each flight's JSON and its logs (events.jsonl, judge.jsonl):
- hard-constraint events (collisions / separation violations / fence exits / flat batteries / non-tolerated overtime);
- sites reported: distinct sites detected whose report reached the GCS (`gcs_report`) over distinct sites detected;
- report latency: detection to the GCS's first receipt of the site's report (median / max over sites);
- images: detections whose whole image reached the GCS (`gcs_image_complete`) over detections, and the median
  latency of those images;
- inside 10 s: sites found with the image inside the report deadline (the batch's `in_deadline`);
- connectivity (the batch's), the radio's report and telemetry delivery ratios (packets delivered / sent);
- turns missed (the flight's `turns_missed`: launches that did not happen on the clock; slots held means none);
- launches into a live drone's turn: bridges ordered for a drone that did not fail, and launches on a turn handed
  over from a drone that did not fail (the gate: none).
"""
from __future__ import annotations

import json
import statistics as st
import sys
from collections import defaultdict
from pathlib import Path


def jl(p: Path) -> list[dict]:
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()] if p.exists() else []


def row(p: Path) -> dict:
    r = json.loads(p.read_text(encoding="utf-8"))
    m = r["metrics"]
    run = Path(r["run_dir"])
    if not run.is_absolute():
        run = p.parents[2] / run
    ev, judge = jl(run / "events.jsonl"), jl(run / "judge.jsonl")
    failed = {e.get("drone") for e in ev if e.get("ev") == "disturbance" and e.get("kind") == "uav_failure"}
    det = [e for e in ev if e.get("ev") == "detection"]
    site = lambda e: e.get("marker_id") if e.get("marker_id") is not None else e.get("key")  # noqa: E731
    first_det = {}
    for e in det:
        first_det.setdefault(site(e), e["t_detect"])
    rep = {}
    for e in ev:
        if e.get("ev") == "gcs_report":
            rep.setdefault(site(e), e["t"] - first_det.get(site(e), e["t_detect"]))
    imgs = [e for e in ev if e.get("ev") == "gcs_image_complete"]
    keys = {e["key"] for e in det}
    owner = {}
    live_launch = 0
    for e in ev:
        if e.get("ev") == "turn_handover":
            owner.setdefault((e.get("tag"), e.get("step")), e.get("from"))     # the turn's first owner
        elif e.get("ev") == "conveyor_entry":
            frm = owner.get((e.get("tag"), e.get("entry")))
            if frm is not None and frm != e.get("drone") and frm not in failed:
                live_launch += 1
    bridges = [e for e in ev if e.get("ev") == "bridge_launch"]
    lost_for = {e.get("drone") for e in ev if e.get("ev") == "drone_lost_detected"}
    live_bridge = sum(1 for e in bridges if not (lost_for & failed))
    seps = sum(1 for j in judge if j.get("ev") == "separation_violation")
    rl = sorted(rep.values())
    il = sorted(e["latency_s"] for e in imgs)
    return {"rate": r["profile"].split("_")[-1], "r": r["r_comm"], "seed": r["seed"],
            "hard": (m["collisions"], seps, m["geofence_exits"], m["out_of_charge"], m["sortie_overtime"]),
            "min_sep": r["min_sep_m"], "conn": 100 * (r["connectivity"] or 0.0),
            "sites_det": len(first_det), "sites_rep": len(rep),
            "rep_med": st.median(rl) if rl else None, "rep_max": rl[-1] if rl else None,
            "det": len(keys), "img": len({e["key"] for e in imgs} & keys), "img_med": st.median(il) if il else None,
            "in10": r["in_deadline"], "found": r["sites_found"],
            "pdr_rep": m.get("pdr_report"), "pdr_tel": m.get("pdr_telemetry"),
            "live": live_launch + live_bridge, "missed": r.get("turns_missed"), "alarms": r.get("drone_lost_alarms"), "home": r.get("all_home")}


def f(x, fmt="{:.1f}", none="–"):
    return none if x is None else fmt.format(x)


def main() -> int:
    files = sorted(p for a in sys.argv[1:] for p in Path(a).resolve().glob("*.json"))
    rows = [row(p) for p in files]
    rows.sort(key=lambda x: (float(x["rate"]), x["r"], x["seed"]))
    print("| BER | `R_COMM` | seed | coll / sep / fence / flat / overtime | closest m | connectivity % | sites reported / detected | "
          "report latency med / max s | images whole / detections | image latency med s | inside 10 s / found | "
          "PDR report / telemetry | launches into a live turn | turns missed | loss alarms | all home |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for x in rows:
        print(f"| {x['rate']} | {x['r']:g} | {x['seed']} | {' / '.join(map(str, x['hard']))} | {x['min_sep']} | "
              f"{x['conn']:.1f} | {x['sites_rep']} / {x['sites_det']} | {f(x['rep_med'])} / {f(x['rep_max'])} | "
              f"{x['img']} / {x['det']} | {f(x['img_med'])} | {x['in10']} / {x['found']} | "
              f"{f(x['pdr_rep'], '{:.3f}')} / {f(x['pdr_tel'], '{:.3f}')} | {x['live']} | {x['missed']} | {x['alarms']} | {x['home']} |")
    print()
    print("Curve (sums over seeds; latency the median of the seeds' medians):")
    print()
    print("| BER | `R_COMM` | flights | hard-constraint events | sites reported / detected | report latency s | "
          "images whole / detections | image latency s | inside 10 s / found | connectivity % | launches into a live turn |")
    print("|---|---|---|---|---|---|---|---|---|---|---|")
    g = defaultdict(list)
    for x in rows:
        g[(x["rate"], x["r"])].append(x)
    for (rate, rc), xs in sorted(g.items(), key=lambda k: (float(k[0][0]), k[0][1])):
        med = lambda k: (st.median([x[k] for x in xs if x[k] is not None])  # noqa: E731
                         if any(x[k] is not None for x in xs) else None)
        print(f"| {rate} | {rc:g} | {len(xs)} | {sum(sum(x['hard']) for x in xs)} | "
              f"{sum(x['sites_rep'] for x in xs)} / {sum(x['sites_det'] for x in xs)} | {f(med('rep_med'))} | "
              f"{sum(x['img'] for x in xs)} / {sum(x['det'] for x in xs)} | {f(med('img_med'))} | "
              f"{sum(x['in10'] for x in xs)} / {sum(x['found'] for x in xs)} | {st.mean(x['conn'] for x in xs):.1f} | "
              f"{sum(x['live'] for x in xs)} |")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
