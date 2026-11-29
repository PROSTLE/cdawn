"""T3 (evaluator settings sweep) and T5 (comparison) tables from the records alone. Twin only (no `uavsim` number here).

    python3 summarise_t3t5.py [<folder holding rec_t3/, rec_t5/ and ../final_20261129/rec_1km/>]

T3: 1 km, baseline profile, seeds 1-3, one evaluator value changed at a time from R_COMM 50 / R_SAFE 20 m /
T_MAX_BATTERY 20 min, plus R_SAFE 15, 25 and T_MAX 10 at R_COMM 100, T_MAX 8 at R_COMM 50 and R_COMM 40 with R_SAFE 35
(the start `tests/test_no_line_start.py` refuses: the hand-in code flies R_COMM 40 at R_SAFE 20 with the R_COMM 45 line,
B15-9, so this is the refusal case). The cells at the default R_SAFE and T_MAX for R_COMM
50 and 100 are T1's own records (`rec_1km/conveyor_baseline_r{50,100}_s{1,2,3}.json`: same harness, seeds and set-up).
A setting is "refused" when the twin logged `mission_not_possible` at the start (07 D238: no line flies; the GCS says so
in its log and launches nothing).
T5: there is no fixed-role mode in the code (B06 step 7's `baseline_fixed` never landed), so this is B06's fallback:
`policy.mode frontier`, "our earlier frontier design", never called a fixed-role baseline, against the conveyor on the
same seeds (T1's records), fleet 24, 1 km.
Writes table_t3.md and table_t5.md beside the records."""
import json, statistics as st, sys
from pathlib import Path

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent
T1 = ROOT / "../final_20261129/rec_1km"
if not T1.exists():
    T1 = ROOT / "rec_1km"
HARD = ("collisions", "separation_violations", "geofence_exits", "out_of_charge", "sortie_overtime")


def ms(xs, n=2):
    xs = [x for x in xs if x is not None]
    if not xs:
        return "—"
    return f"{xs[0]:.{n}f}" if len(xs) == 1 else f"{st.mean(xs):.{n}f} ± {st.stdev(xs):.{n}f}"


def load(p, where):
    r = json.loads(p.read_text())
    r["_path"] = f"{where}/{p.name}"
    return r


def t3():
    cells = {}
    for p in sorted((ROOT / "rec_t3").glob("*.json")):
        r = load(p, "rec_t3")
        x = r.get("params_extra") or {}
        cells.setdefault((r["R_COMM"], float(x.get("R_SAFE", 20)), float(x.get("T_MAX_BATTERY", 20))), []).append(r)
    for rc in (50, 100):
        for s in (1, 2, 3):
            f = T1 / f"conveyor_baseline_r{rc}_s{s}.json"
            if f.exists():
                cells.setdefault((float(rc), 20.0, 20.0), []).append(load(f, "../final_20261129/rec_1km"))
    out = ["# T3: evaluator settings sweep (twin, 1 km, fleet 24, conveyor, baseline, 3500 s)\n", __doc__.split("T5:")[0]
           .split("\n", 3)[3].strip() + "\n",
           "| R_COMM (m) | R_SAFE (m) | T_MAX (min) | flights | refused at start | sites found | inside 10 s | route to the mast | "
           "closest pair min (m) | min − R_SAFE (m) | longest sortie max (s) / T_MAX (s) | hard-constraint events | records |",
           "|" + "---|" * 13]
    for k in sorted(cells):
        rs = sorted(cells[k], key=lambda r: r["seed"])
        err = [r for r in rs if "metrics" not in r]
        ok = [r for r in rs if "metrics" in r]
        m = [r["metrics"] for r in ok]
        refused = sum(1 for r in ok if r.get("mission_not_possible"))
        seps = [x["min_sep_m"] for x in m if x.get("min_sep_m") is not None]
        why = ""
        if refused:
            e = next(r["mission_not_possible"] for r in ok if r.get("mission_not_possible"))
            why = " (" + str(e.get("reason") or e.get("why") or "")[:140] + ")"
        out.append(
            f"| {k[0]:g} | {k[1]:g} | {k[2]:g} | {len(rs)}{f' ({len(err)} errors)' if err else ''} | {refused}{why} | "
            f"{ms([x['sites_found'] for x in m])} | {ms([x['in_deadline'] for x in m])} | {ms([x['connectivity'] for x in m], 3)} | "
            f"{min(seps):.2f} | {min(seps) - k[1]:+.2f} | " if seps else
            f"| {k[0]:g} | {k[1]:g} | {k[2]:g} | {len(rs)}{f' ({len(err)} errors)' if err else ''} | {refused}{why} | "
            f"{ms([x['sites_found'] for x in m])} | {ms([x['in_deadline'] for x in m])} | {ms([x['connectivity'] for x in m], 3)} | "
            f"— (none airborne together) | — | ")
        out[-1] += (f"{max((x['longest_sortie_s'] for x in m), default=0):.1f} / {k[2] * 60:g} | "
                    f"{sum(x.get(h) or 0 for x in m for h in HARD)} | " + ", ".join(f"`{r['_path']}`" for r in rs) + " |")
    (ROOT / "table_t3.md").write_text("\n".join(out) + "\n")


def kinds(m):
    """Hard-constraint events, total and by kind (e.g. `24 (separation_violations 24)`)."""
    by = {h: sum(x.get(h) or 0 for x in m) for h in HARD}
    tot = sum(by.values())
    return str(tot) + (" (" + ", ".join(f"{h} {v}" for h, v in by.items() if v) + ")" if tot else "")


def t5():
    fr = [load(p, "rec_t5") for p in sorted((ROOT / "rec_t5").glob("*.json"))]
    if not fr:
        return
    out = ["# T5: our conveyor against our earlier frontier design (twin, 1 km, fleet 24, 3500 s)\n",
           "Not a fixed-role baseline: no fixed-role mode exists in the code (B06 step 7's `baseline_fixed` never landed). "
           "The frontier planner is the design the GCS falls back to when no line can be designed. Same seeds, same harness; "
           "conveyor cells are T1's records (`../final_20261129/rec_1km/`). Mean ± std over the seeds.\n",
           "| R_COMM | profile | design | flights | sites found | inside 10 s | detect→GCS p50 (s) | route to the mast | "
           "closest pair min (m) | hard-constraint events | longest sortie max (s) |", "|" + "---|" * 11]
    keys = sorted({(r["R_COMM"], r["profile"]) for r in fr})
    for rc, p in keys:
        f = sorted([r for r in fr if (r["R_COMM"], r["profile"]) == (rc, p) and "metrics" in r], key=lambda r: r["seed"])
        seeds = [r["seed"] for r in f]
        c = [load(T1 / f"conveyor_{p}_r{rc:g}_s{s}.json", "../final_20261129/rec_1km") for s in seeds
             if (T1 / f"conveyor_{p}_r{rc:g}_s{s}.json").exists()]
        for name, rs in (("conveyor (ours)", c), ("frontier (earlier design)", f)):
            m = [r["metrics"] for r in rs]
            if not m:
                continue
            seps = [x["min_sep_m"] for x in m if x.get("min_sep_m") is not None]
            out.append(f"| {rc:g} | {p} | {name} | {len(rs)} (seeds {','.join(str(r['seed']) for r in rs)}) | "
                       f"{ms([x['sites_found'] for x in m])} | {ms([x['in_deadline'] for x in m])} | "
                       f"{ms([x['detect_to_gcs_p50_s'] for x in m], 1)} | {ms([x['connectivity'] for x in m], 3)} | "
                       f"{min(seps) if seps else float('nan'):.2f} | {kinds(m)} | "
                       f"{max(x['longest_sortie_s'] for x in m):.1f} |")
    (ROOT / "table_t5.md").write_text("\n".join(out) + "\n")


t3()
t5()
