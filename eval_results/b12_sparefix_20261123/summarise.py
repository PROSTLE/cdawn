"""Summarise the 07 D212 flights (twin): records/<label>/*.json from `fly_late.py`, labels `base` (origin/main b03d590,
no B12), `before` (b12-merge 5ef249a) and `after` (the fix). Prints the markdown tables of summary.md.

    python summarise.py [records dir]        (default: records/ beside this file)
"""
import json
import sys
from pathlib import Path

REC = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent / "records"
LABELS = ("base", "before", "after")
HARD = ("collisions", "separation_violations", "geofence_exits", "out_of_charge", "sortie_overtime")


def load():
    out = {}
    for lab in LABELS:
        for p in sorted((REC / lab).glob("*.json")):
            r = json.loads(p.read_text())
            out[(r["profile"], r["seed"], lab)] = r
    return out


def bridges(r):
    """(drone, entry, launch t) of each bridge ordered, and the number of `bridge_none` cycles."""
    ev = r.get("fault_events", [])
    got = [(e.get("drone"), e.get("entry"), e.get("t0")) for e in ev if e.get("ev") == "bridge_ordered"]
    return got, sum(1 for e in ev if e.get("ev") == "bridge_none")


def sweeps(r):
    ev = r.get("residual_events", [])
    return ([(e.get("drone"), round(e["t"], 1), e.get("t0")) for e in ev if e.get("ev") == "excursion_ordered"],
            [(e.get("drone"), round(e["t"], 1), e.get("why")) for e in ev if e.get("ev") == "excursion_dropped"])


def row(r):
    if r is None:
        return "not flown"
    if "crash" in r:
        return "CRASH " + r["crash"]
    m = r["metrics"]
    hard = sum(m.get(k) or 0 for k in HARD)
    b, nb = bridges(r)
    s, d = sweeps(r)
    bt = ", ".join(f"{x} e{e} @{t0:.0f}" for x, e, t0 in b) or "none"
    st = ", ".join(f"{x} @{t0:.0f}" for x, _t, t0 in s) or "none"
    dt = (" dropped: " + ", ".join(f"{x} ({w})" for x, _t, w in d)) if d else ""
    return (f"{m['sites_found']} | {100 * m['connectivity']:.2f} | {hard} | {r.get('min_sep_m')} | bridges: {bt} | "
            f"sweeps: {st}{dt}")


def main():
    R = load()
    keys = sorted({(p, s) for p, s, _ in R}, key=lambda k: (k[0] not in ("baseline", "fail1"), k[0], k[1]))
    print("| profile | seed | code | sites | connectivity % | hard-constraint events | closest pair m | bridges "
          "(drone, entry, launch s) | sweeps (drone, launch s) |")
    print("|---|---|---|---|---|---|---|---|---|")
    for p, s in keys:
        for lab in LABELS:
            print(f"| {p} | {s} | {lab} | {row(R.get((p, s, lab)))} |")
    print()
    print("| profile | code | flights | mean sites | mean connectivity % | hard-constraint events | closest pair m |")
    print("|---|---|---|---|---|---|---|")
    for p in sorted({k[0] for k in keys}):
        for lab in LABELS:
            rs = [R[(p, s, lab)] for (pp, s) in keys if pp == p and (p, s, lab) in R and "crash" not in R[(p, s, lab)]]
            if not rs:
                continue
            n = len(rs)
            sites = sum(r["metrics"]["sites_found"] for r in rs) / n
            conn = sum(r["metrics"]["connectivity"] for r in rs) / n * 100
            hard = sum(sum(r["metrics"].get(k) or 0 for k in HARD) for r in rs)
            ms = min(r["min_sep_m"] for r in rs if r.get("min_sep_m") is not None)
            print(f"| {p} | {lab} | {n} | {sites:.2f} | {conn:.2f} | {hard} | {ms} |")


if __name__ == "__main__":
    main()
