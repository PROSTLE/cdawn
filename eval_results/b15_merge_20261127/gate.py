"""B15 merge gate, twin only: paired table main vs merged by seed, Q dry runs side by side, and the gate verdict.
    python gate.py <main tag> <merged tag> [<re-flown tag>] > gate_table.md
<re-flown tag>: records flown again on a later commit of the merged tree (a fix for flights that stopped with an error);
each replaces the merged record of the same name, the stopped one stays on disk.
Seeded records: <tag>/conveyor_<profile>_r<R>_s<seed>.json (km1000_20261123/fly.py); Q records: q_<tag>/twin_<q>.json
(flights_1km_20261127/fly_twin_combo.py). Gate (brief from the session that started this one): 0 hard-constraint events;
sites found >= main's mean in every cell; reports inside 10 s no worse than main's in any cell; no Q dry run worse than on
main (here: fewer sites, fewer inside 10 s, or more hard-constraint events; route to the mast reported, not gated)."""
import json, statistics as st, sys
from pathlib import Path

H = Path(__file__).resolve().parent
MT, GT = sys.argv[1], sys.argv[2]
PT = sys.argv[3] if len(sys.argv) > 3 else None
HARD = ("collisions", "separation_violations", "geofence_exits", "out_of_charge", "sortie_overtime")
hard = lambda m: sum(m.get(k) or 0 for k in HARD)
fails = []


def load(tag):
    out = {}
    for p in sorted((H / tag).glob("conveyor_*.json")):
        r = json.loads(p.read_text())
        out[(r["R_COMM"], r["profile"], r["seed"])] = r
    return out


M, G = load(MT), load(GT)
if PT:
    G.update(load(PT))
err = [k for d in (M, G) for k, r in d.items() if "metrics" not in r]
print(f"Twin only. `uavsim_forest_1000`, fleet 24, conveyor, seeds 1-10, paired by seed. main = `{MT}`, merged = `{GT}`"
      + (f", re-flown on `{PT}`: {sorted(p.stem for p in (H / PT).glob('conveyor_*.json'))}"
         f" {sorted(p.stem for p in (H / f'q_{PT}').glob('twin_*.json'))}" if PT else "") + ".\n")
if err:
    print(f"**Flights with an error (no metrics): {sorted(err)}**\n")
    fails.append(f"{len(err)} flights errored")
print("| R_COMM | profile | seeds | sites found main -> merged (min-max) | seeds worse / better | inside 10 s main -> merged |"
      " route to the mast main -> merged | closest pair (m) main / merged | longest sortie (s) main / merged |"
      " fence min (m) merged | hard events main / merged |")
print("|---|---|---|---|---|---|---|---|---|---|---|")
for rc in (50.0, 100.0):
    for prof in ("baseline", "fail1"):
        ks = sorted(k[2] for k in M if k[:2] == (rc, prof) and (rc, prof, k[2]) in G
                    and "metrics" in M[k] and "metrics" in G[(rc, prof, k[2])])
        if not ks:
            continue
        a = [M[(rc, prof, s)]["metrics"] for s in ks]
        b = [G[(rc, prof, s)]["metrics"] for s in ks]
        f = lambda xs, key: [x[key] for x in xs]
        sa, sb = st.mean(f(a, "sites_found")), st.mean(f(b, "sites_found"))
        ia, ib = st.mean(f(a, "in_deadline")), st.mean(f(b, "in_deadline"))
        ca, cb = st.mean(f(a, "connectivity")), st.mean(f(b, "connectivity"))
        ha, hb = sum(map(hard, a)), sum(map(hard, b))
        worse = sum(y["sites_found"] < x["sites_found"] for x, y in zip(a, b))
        better = sum(y["sites_found"] > x["sites_found"] for x, y in zip(a, b))
        print(f"| {rc:g} | {prof} | {len(ks)} | {sa:.2f} ({min(f(a, 'sites_found'))}-{max(f(a, 'sites_found'))}) -> "
              f"{sb:.2f} ({min(f(b, 'sites_found'))}-{max(f(b, 'sites_found'))}) | {worse} / {better} | {ia:.2f} -> {ib:.2f} |"
              f" {ca:.3f} -> {cb:.3f} | {min(f(a, 'min_sep_m')):.2f} / {min(f(b, 'min_sep_m')):.2f} |"
              f" {max(f(a, 'longest_sortie_s')):.1f} / {max(f(b, 'longest_sortie_s')):.1f} |"
              f" {min(f(b, 'fence_margin_m')):.2f} | {ha} / {hb} |")
        if len(ks) < 10:
            fails.append(f"R{rc:g} {prof}: only {len(ks)} paired seeds")
        if hb:
            fails.append(f"R{rc:g} {prof}: {hb} hard-constraint events on merged")
        if sb < sa - 1e-9:
            fails.append(f"R{rc:g} {prof}: sites {sa:.2f} -> {sb:.2f}")
        if ib < ia - 1e-9:
            fails.append(f"R{rc:g} {prof}: inside 10 s {ia:.2f} -> {ib:.2f}")

print("\n**Per seed, sites found / inside 10 s, main -> merged**\n")
print("| R_COMM | profile | " + " | ".join(f"s{s}" for s in range(1, 11)) + " |")
print("|---|---|" + "---|" * 10)
for rc in (50.0, 100.0):
    for prof in ("baseline", "fail1"):
        cells = []
        for s in range(1, 11):
            x, y = M.get((rc, prof, s), {}).get("metrics"), G.get((rc, prof, s), {}).get("metrics")
            cells.append("-" if not x or not y else
                         f"{x['sites_found']}/{x['in_deadline']} -> {y['sites_found']}/{y['in_deadline']}")
        print(f"| {rc:g} | {prof} | " + " | ".join(cells) + " |")

QC = ("sites_found", "in_deadline", "inside_10s_by_2400", "connectivity", "min_sep_m", "longest_sortie_s",
      "hard_constraint_events", "outer_launches", "conveyor_recovery_s")
print("\n**Q dry runs (flight A's layout, `flights_1km_20261127/fly_twin_combo.py`, 2400 s), main -> merged**\n")
print("| run | " + " | ".join(QC) + " | worse |")
print("|---|" + "---|" * (len(QC) + 1))
for q in ("q1_all", "q2_tmax", "q3_ab", "q4_overlap", "q5_rise", "q6_rsafe25"):
    pa, pb = H / f"q_{MT}" / f"twin_{q}.json", H / f"q_{GT}" / f"twin_{q}.json"
    if PT and (H / f"q_{PT}" / f"twin_{q}.json").exists():
        pb = H / f"q_{PT}" / f"twin_{q}.json"
    if not (pa.exists() and pb.exists()):
        print(f"| {q} | missing |" + " |" * len(QC))
        fails.append(f"{q}: record missing")
        continue
    a, b = json.loads(pa.read_text()), json.loads(pb.read_text())
    bad = []
    if (b.get("sites_found") or 0) < (a.get("sites_found") or 0):
        bad.append("sites")
    if (b.get("in_deadline") or 0) < (a.get("in_deadline") or 0):
        bad.append("inside 10 s")
    if (b.get("hard_constraint_events") or 0) > (a.get("hard_constraint_events") or 0) or (b.get("hard_constraint_events") or 0):
        bad.append("hard events")
    if bad:
        fails.append(f"{q}: worse on {', '.join(bad)}")
    print(f"| {q} | " + " | ".join(f"{a.get(c)} -> {b.get(c)}" for c in QC) + f" | {', '.join(bad) or 'no'} |")

print("\n**Gate: " + ("PASS**" if not fails else "FAIL**: " + "; ".join(fails)))
