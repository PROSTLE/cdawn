"""Gate 3 table (twin): the final batch on the climb-out fix against final_91f_20261130 (91f002d), per cell
(R_COMM x profile), means over the seeds both have (paired). Hard-constraint events from the records' metrics, drones
outside from fence_watch.py's verdicts.   python3 summarise_gate3.py <new rec dir> <91f rec dir> [<91f fence dir>]"""
import json, statistics as st, sys
from pathlib import Path
new, old = Path(sys.argv[1]), Path(sys.argv[2])
ofence = Path(sys.argv[3]) if len(sys.argv) > 3 else old
HARD = ("collisions", "separation_violations", "geofence_exits", "out_of_charge", "sortie_overtime")
PROF = ("baseline", "fail1", "fail2", "fail3", "gcs_outage", "ber_1e-4", "emergency", "combined")
tot = {"n": 0, "hard": 0, "out": 0, "err": 0, "worse": []}
print("| R_COMM | profile | n | sites new / 91f | inside 10 s new / 91f | route to mast new / 91f | closest pair new (91f) m | hard events | drones outside |")
print("|---|---|---|---|---|---|---|---|---|")
for rc in (50, 100):
    for p in PROF:
        N, O, hard, out, ms, mso = [], [], 0, 0, [], []
        for s in range(1, 11):
            f = f"conveyor_{p}_r{rc}_s{s}.json"
            pn, fn, po = new / f, new / f"fence_{f}", old / f
            if not (pn.exists() and fn.exists()):
                continue
            r, fv = json.loads(pn.read_text()), json.loads(fn.read_text())
            m = r.get("metrics")
            if not m:
                tot["err"] += 1; continue
            tot["n"] += 1
            hard += sum(m.get(k) or 0 for k in HARD); out += fv.get("drones_outside") or 0
            ms.append(fv.get("min_sep_m") if fv.get("min_sep_m") is not None else m.get("min_sep_m"))
            if po.exists():
                o = json.loads(po.read_text())["metrics"]
                N.append(m); O.append(o)
                of = ofence / f"fence_{f}"
                if of.exists():
                    mso.append(json.loads(of.read_text()).get("min_sep_m"))
        if not ms:
            continue
        tot["hard"] += hard; tot["out"] += out
        mean = lambda L, k: st.mean(x[k] for x in L) if L else float("nan")
        cells = [(k, mean(N, k), mean(O, k)) for k in ("sites_found", "in_deadline", "connectivity")]
        for k, a, b in cells:
            if a < b - 1e-9:
                tot["worse"].append(f"R_COMM {rc} {p} {k} {a:.4g} < {b:.4g}")
        fmt = lambda a, b, d: f"{a:.{d}f} / {b:.{d}f}" + (" ▼" if a < b - 1e-9 else (" ▲" if a > b + 1e-9 else ""))
        print(f"| {rc} | {p} | {len(N)} | {fmt(cells[0][1], cells[0][2], 2)} | {fmt(cells[1][1], cells[1][2], 2)} | "
              f"{fmt(cells[2][1], cells[2][2], 4)} | {min(ms):.2f} ({min(mso) if mso else float('nan'):.2f}) | {hard} | {out} |")
print(f"\n{tot['n']} flights with metrics, {tot['err']} errors, {tot['hard']} hard-constraint events, {tot['out']} drones outside")
print("cells worse than 91f002d (paired means):" + ("".join("\n  " + w for w in tot["worse"]) or " none"))
