"""T3 (evaluator settings sweep) on the hand-in code 35b0e74, from the records alone. Twin only (no `uavsim` number here).

    python3 summarise_t3.py [<folder holding rec_t3/>]          (default: this script's folder)

Copied from eval_results/final_t3t5_20261130/summarise_t3t5.py; changes: T5 dropped (not re-flown), the default-setting
cells come from ../final_91f_20261130/rec_1km/ (91f002d; 35b0e74 makes the same decisions with no emergency mark, and
the baseline profile has none: eval_results/emergency_dispatch_20261201/ gate 2), fence_watch.py's verdict per flight
(rec_t3/fence_<tag>.json, every pose against the organisers' geofence, 03 S72), and a side-by-side against the same
cells flown on 81beeb5 (../final_t3t5_20261130/rec_t3/ and ../final_20261129/rec_1km/).

T3: 1 km, baseline profile, seeds 1-3, one evaluator value changed at a time from R_COMM 50 / R_SAFE 20 m /
T_MAX_BATTERY 20 min, plus R_SAFE 15, 25 and T_MAX 10 at R_COMM 100, T_MAX 8 at R_COMM 50 and R_COMM 40 with R_SAFE 35
(the refusal case). A setting is "refused" when the twin logged `mission_not_possible` at the start (07 D238).
Writes table_t3.md (with the fence table and the 81beeb5 side-by-side) beside the records."""
import json, statistics as st, sys
from pathlib import Path

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent
EVAL = ROOT.parent
NEW_DEF = EVAL / "final_91f_20261130"          # rec_1km/ + fence_1km/
OLD_T3 = EVAL / "final_t3t5_20261130" / "rec_t3"
OLD_DEF = EVAL / "final_20261129" / "rec_1km"
HARD = ("collisions", "separation_violations", "geofence_exits", "out_of_charge", "sortie_overtime")


def ms(xs, n=2):
    xs = [x for x in xs if x is not None]
    if not xs:
        return "—"
    return f"{xs[0]:.{n}f}" if len(xs) == 1 else f"{st.mean(xs):.{n}f} ± {st.stdev(xs):.{n}f}"


def load(p, where, fence=None):
    r = json.loads(p.read_text())
    r["_path"] = f"{where}/{p.name}"
    if fence is not None:
        r["_fence"] = json.loads(fence.read_text()) if fence.exists() else None
    return r


def key(r):
    x = r.get("params_extra") or {}
    return (float(r["R_COMM"]), float(x.get("R_SAFE", 20)), float(x.get("T_MAX_BATTERY", 20)))


def cells_of(t3dir, label, defdir, deflabel, fence_dir=None):
    cells = {}
    if t3dir.exists():
        for p in sorted(t3dir.glob("conveyor_*.json")):
            f = (t3dir / f"fence_{p.name}") if fence_dir is not None else None
            r = load(p, label, f)
            cells.setdefault(key(r), []).append(r)
    for rc in (50, 100):
        for s in (1, 2, 3):
            p = defdir / f"conveyor_baseline_r{rc}_s{s}.json"
            if p.exists():
                f = (fence_dir / f"fence_{p.name}") if fence_dir is not None else None
                cells.setdefault((float(rc), 20.0, 20.0), []).append(load(p, deflabel, f))
    for k in cells:
        cells[k].sort(key=lambda r: r["seed"])
    return cells


def summ(rs):
    ok = [r for r in rs if "metrics" in r]
    m = [r["metrics"] for r in ok]
    seps = [x["min_sep_m"] for x in m if x.get("min_sep_m") is not None]
    return {"n": len(rs), "err": len(rs) - len(ok), "refused": sum(1 for r in ok if r.get("mission_not_possible")),
            "sites": [x["sites_found"] for x in m], "in10": [x["in_deadline"] for x in m],
            "route": [x["connectivity"] for x in m], "sep": min(seps) if seps else None,
            "sortie": max((x["longest_sortie_s"] for x in m), default=0.0),
            "hard": sum(x.get(h) or 0 for x in m for h in HARD), "ok": ok}


def t3():
    new = cells_of(ROOT / "rec_t3", "rec_t3", NEW_DEF / "rec_1km", "../final_91f_20261130/rec_1km", NEW_DEF / "fence_1km")
    old = cells_of(OLD_T3, "../final_t3t5_20261130/rec_t3", OLD_DEF, "../final_20261129/rec_1km")
    out = ["# T3: evaluator settings sweep on 35b0e74 (twin, 1 km, fleet 24, conveyor, baseline, 3500 s)\n",
           "Twin only (our simulator on the Mac, not `uavsim`). Code `35b0e74` (each record's `provenance.code_version`). "
           "1 km, baseline profile, seeds 1-3, one evaluator value changed at a time from R_COMM 50 / R_SAFE 20 m / "
           "T_MAX_BATTERY 20 min, plus R_SAFE 15, 25 and T_MAX 10 at R_COMM 100, T_MAX 8 at R_COMM 50, and R_COMM 40 "
           "with R_SAFE 35 (the refusal case). Refused = the twin logged `mission_not_possible` at the start (07 D238). "
           "Mean ± std over the seeds unless a cell says min, max or a count. The default-setting rows (R_SAFE 20, "
           "T_MAX 20 at R_COMM 50 and 100) are the 91f002d final batch's records (`../final_91f_20261130/rec_1km/`); "
           "35b0e74 makes the same decisions with no emergency mark (`../emergency_dispatch_20261201/` gate 2).\n",
           "| R_COMM (m) | R_SAFE (m) | T_MAX (min) | flights | refused at start | sites found | inside 10 s | route to the mast | "
           "closest pair min (m) | min − R_SAFE (m) | longest sortie max (s) / T_MAX (s) | hard-constraint events | "
           "drones outside the geofence (sum) | records |",
           "|" + "---|" * 14]
    bad = []
    for k in sorted(new):
        rs = new[k]
        s = summ(rs)
        why = ""
        if s["refused"]:
            e = next(r["mission_not_possible"] for r in s["ok"] if r.get("mission_not_possible"))
            why = " (" + str(e.get("reason") or e.get("why") or "")[:140] + ")"
        fen = [r.get("_fence") for r in rs]
        nout = sum(f["drones_outside"] for f in fen if f)
        nf = sum(1 for f in fen if f)
        for r in rs:
            m = r.get("metrics") or {}
            f = r.get("_fence") or {}
            if "metrics" not in r or sum(m.get(h) or 0 for h in HARD) or f.get("drones_outside") or not f:
                bad.append(r["_path"])
        errs = f" ({s['err']} errors)" if s["err"] else ""
        sep = (f"{s['sep']:.2f} | {s['sep'] - k[1]:+.2f}" if s["sep"] is not None else "— (none airborne together) | —")
        out.append(f"| {k[0]:g} | {k[1]:g} | {k[2]:g} | {s['n']}{errs} | "
                   f"{s['refused']}{why} | {ms(s['sites'])} | {ms(s['in10'])} | {ms(s['route'], 3)} | {sep} | "
                   f"{s['sortie']:.1f} / {k[2] * 60:g} | {s['hard']} | {nout}{'' if nf == len(rs) else f' (fence verdicts {nf} of {len(rs)})'} | "
                   + ", ".join(f"`{r['_path']}`" for r in rs) + " |")
    out += ["\n## Organisers' geofence, every pose (twin)\n",
            "`fence_watch.py` (`eval_results/geofence_20261130/`) judged every drone's pose at every step against the "
            "organisers' geofence (03 S72: forest x, y in [-500, 500]; corridor x in [-600, -500] full width; apron x in "
            "[-630, -600], y in [-21, 21]), tolerance 0 m. One `fence_<tag>.json` per flight beside its record.\n",
            "| R_COMM (m) | R_SAFE (m) | T_MAX (min) | flights | drones outside (sum) | drone-s outside (sum) | deepest (m) | "
            "closest pair min (m) |", "|---|---|---|---|---|---|---|---|"]
    tot = [0, 0, 0.0]
    for k in sorted(new):
        fen = [r["_fence"] for r in new[k] if r.get("_fence")]
        if not fen:
            continue
        seps = [f["min_sep_m"] for f in fen if f.get("min_sep_m") is not None]
        tot[0] += len(fen); tot[1] += sum(f["drones_outside"] for f in fen); tot[2] += sum(f["drone_s_outside"] for f in fen)
        out.append(f"| {k[0]:g} | {k[1]:g} | {k[2]:g} | {len(fen)} | {sum(f['drones_outside'] for f in fen)} | "
                   f"{sum(f['drone_s_outside'] for f in fen):.1f} | {max(f['max_depth_m'] for f in fen):.2f} | "
                   f"{f'{min(seps):.2f}' if seps else '— (none airborne together)'} |")
    out.append(f"\nAll: {tot[0]} flights, {tot[1]} drones outside, {tot[2]:.1f} drone-s outside.")
    out += ["\n## Against the same cells on 81beeb5 (twin)\n",
            "81beeb5 (pre-geofence hand-in, flown as `217af60`): `../final_t3t5_20261130/rec_t3/` and, for the default "
            "settings, `../final_20261129/rec_1km/`. Same seeds, settings and harness. 81beeb5 was not judged against the "
            "organisers' geofence (its drones leave it: `eval_results/geofence_20261130/`). Cells: 81beeb5 → 35b0e74.\n",
            "| R_COMM | R_SAFE | T_MAX | refused | sites found | inside 10 s | route to the mast | closest pair min (m) | "
            "longest sortie max (s) | hard-constraint events |", "|" + "---|" * 10]
    for k in sorted(set(new) | set(old)):
        a, b = summ(old.get(k, [])), summ(new.get(k, []))
        sp = lambda x: "—" if x is None else f"{x:.2f}"
        out.append(f"| {k[0]:g} | {k[1]:g} | {k[2]:g} | {a['refused']} → {b['refused']} | {ms(a['sites'])} → {ms(b['sites'])} | "
                   f"{ms(a['in10'])} → {ms(b['in10'])} | {ms(a['route'], 3)} → {ms(b['route'], 3)} | "
                   f"{sp(a['sep'])} → {sp(b['sep'])} | {a['sortie']:.1f} → {b['sortie']:.1f} | {a['hard']} → {b['hard']} |")
    (ROOT / "table_t3.md").write_text("\n".join(out) + "\n")
    n = sum(len(v) for k, v in new.items() if k not in ((50.0, 20.0, 20.0), (100.0, 20.0, 20.0)))
    print(f"T3: {n} new records; flights with an error, a hard-constraint event, a drone outside or no fence verdict: "
          f"{len(bad)}" + "".join(f"\n  {b}" for b in bad))


if __name__ == "__main__":
    t3()
