"""Fast-refill gate (07 D259), twin only: `main` against the fix, paired by seed, from the records alone.
    python gate.py <main tag> <fix tag> > gate_table.md
Seeded records: <tag>/conveyor_<profile>_r<R>_s<seed>.json (km1000_20261123/fly.py via b15_20261125/fly15.py), logs
under each tree's runs/km1000/ (the record's run_dir, relative to its tree). Q records: q_<tag>/twin_<q>.json.
Gate (task from the session that started this one): 0 hard-constraint events everywhere; 07 D121 recovery shorter in
the loss cases (fail1 seeds 1-10 at R_COMM 50 and 100, Q3, the entry-16 case), here: no loss longer, and shorter in
every loss main does not already recover at once (0 s); sites found and reports inside 10 s no worse in any cell (mean);
undisturbed (`baseline`) flights event-identical (every event but the code version); Q dry runs no worse (sites, inside
10 s, hard-constraint events)."""
import json, math, statistics as st, sys
from pathlib import Path

H = Path(__file__).resolve().parent
MT, FT = sys.argv[1], sys.argv[2]
TREES = {MT: Path.home() / "Desktop/iitb/cdawn_fastrefill_base", FT: Path.home() / "Desktop/iitb/cdawn_fastrefill"}
HARD = ("collisions", "separation_violations", "geofence_exits", "out_of_charge", "sortie_overtime")
hard = lambda m: sum(m.get(k) or 0 for k in HARD)
META = ("code_version", "wall_start_utc", "scenario_sources", "params_path")
fails = []


def load(tag):
    out = {}
    for p in sorted((H / tag).glob("conveyor_*.json")):
        r = json.loads(p.read_text())
        out[(r["R_COMM"], r["profile"], r["seed"])] = r
    return out


def rec_s(v):
    """07 D121 recovery as a number: None (never before the line's end) is infinite."""
    return math.inf if v is None else float(v)


def losses(m):
    return [(x["t"], x.get("slot_kind"), x.get("phase"), None if x.get("never") else x.get("recovery_s"),
             x.get("after_line_end")) for x in (m.get("conveyor_losses") or [])]


def events(tag, r):
    p = TREES[tag] / r["run_dir"] / "events.jsonl"
    out = []
    for line in p.read_text().splitlines():
        e = json.loads(line)
        for k in META:                # the run's own checkout path and wall clock, not behaviour
            e.pop(k, None)
        out.append(e)
    return out


M, F = load(MT), load(FT)
err = [k for d in (M, F) for k, r in d.items() if "metrics" not in r]
print(f"Twin only. `uavsim_forest_1000`, fleet 24, conveyor, seeds 1-10, paired by seed. main = `{MT}`, fix = `{FT}`.\n")
if err:
    print(f"**Flights with an error (no metrics): {sorted(err)}**\n")
    fails.append(f"{len(err)} flights errored")
print("| R_COMM | profile | seeds | sites found main -> fix | inside 10 s main -> fix | route to the mast main -> fix |"
      " closest pair (m) main / fix | longest sortie (s) main / fix | hard events main / fix |")
print("|---|---|---|---|---|---|---|---|---|")
for rc in (50.0, 100.0):
    for prof in ("baseline", "fail1"):
        ks = sorted(k[2] for k in M if k[:2] == (rc, prof) and (rc, prof, k[2]) in F
                    and "metrics" in M[k] and "metrics" in F[(rc, prof, k[2])])
        if not ks:
            continue
        a = [M[(rc, prof, s)]["metrics"] for s in ks]
        b = [F[(rc, prof, s)]["metrics"] for s in ks]
        f = lambda xs, key: [x[key] for x in xs]
        sa, sb = st.mean(f(a, "sites_found")), st.mean(f(b, "sites_found"))
        ia, ib = st.mean(f(a, "in_deadline")), st.mean(f(b, "in_deadline"))
        ca, cb = st.mean(f(a, "connectivity")), st.mean(f(b, "connectivity"))
        ha, hb = sum(map(hard, a)), sum(map(hard, b))
        print(f"| {rc:g} | {prof} | {len(ks)} | {sa:.2f} -> {sb:.2f} | {ia:.2f} -> {ib:.2f} | {ca:.4f} -> {cb:.4f} |"
              f" {min(f(a, 'min_sep_m')):.2f} / {min(f(b, 'min_sep_m')):.2f} |"
              f" {max(f(a, 'longest_sortie_s')):.1f} / {max(f(b, 'longest_sortie_s')):.1f} | {ha} / {hb} |")
        if len(ks) < 10:
            fails.append(f"R{rc:g} {prof}: only {len(ks)} paired seeds")
        if hb:
            fails.append(f"R{rc:g} {prof}: {hb} hard-constraint events on the fix")
        if sb < sa - 1e-9:
            fails.append(f"R{rc:g} {prof}: sites {sa:.2f} -> {sb:.2f}")
        if ib < ia - 1e-9:
            fails.append(f"R{rc:g} {prof}: inside 10 s {ia:.2f} -> {ib:.2f}")

print("\n**`fail1`: the loss and its 07 D121 recovery per seed, main -> fix** (s; never = not whole again before the line's"
      " end; refills ordered on the fix)\n")
print("| R_COMM | seed | loss (t, slot kind, phase) | recovery main | recovery fix | refill ordered (t, launch, on slot) | verdict |")
print("|---|---|---|---|---|---|---|")
tally = {"shorter": 0, "same": 0, "longer": 0}
for rc in (50.0, 100.0):
    for s in range(1, 11):
        a, b = M.get((rc, "fail1", s)), F.get((rc, "fail1", s))
        if not a or not b or "metrics" not in a or "metrics" not in b:
            continue
        la, lb = losses(a["metrics"]), losses(b["metrics"])
        ra = [rec_s(x[3]) for x in la]
        rb = [rec_s(x[3]) for x in lb]
        refills = [e for e in events(FT, b) if e.get("ev") == "bridge_ordered" and e.get("refill")]
        rf = "; ".join(f"{e['t']:.0f}, {e['t0']:.0f}, {e['t_join']:.0f}" for e in refills) or "none"
        if len(ra) != len(rb):
            v = "losses differ"
            fails.append(f"R{rc:g} s{s}: losses differ")
        elif all(y < x - 1e-6 or (x == 0.0 and y == 0.0) for x, y in zip(ra, rb)) and any(y < x for x, y in zip(ra, rb)):
            v = "shorter"
        elif all(abs(x - y) < 1e-6 or (math.isinf(x) and math.isinf(y)) for x, y in zip(ra, rb)):
            v = "same"
        elif any(y > x + 1e-6 for x, y in zip(ra, rb)):
            v = "longer"
        else:
            v = "shorter"
        tally[v if v in tally else "longer"] += 1
        if v == "longer":
            fails.append(f"R{rc:g} s{s}: recovery longer")
        elif v == "same" and any(x > 0.0 for x in ra):
            fails.append(f"R{rc:g} s{s}: recovery not shorter ({ra})")
        loss = "; ".join(f"{x[0]:.0f}, {x[1]}, {x[2]}" for x in lb)
        print(f"| {rc:g} | {s} | {loss} | {', '.join('never' if math.isinf(x) else f'{x:g}' for x in ra)} |"
              f" {', '.join('never' if math.isinf(x) else f'{x:g}' for x in rb)} | {rf} | {v} |")
print(f"\nRecovery: {tally['shorter']} shorter, {tally['same']} same, {tally['longer']} longer.\n")

print("**`baseline`: event-identical (every event but the code version, checkout paths and wall clock)**\n")
same, diff = [], []
for rc in (50.0, 100.0):
    for s in range(1, 11):
        a, b = M.get((rc, "baseline", s)), F.get((rc, "baseline", s))
        if not a or not b or "run_dir" not in a or "run_dir" not in b:
            continue
        (same if events(MT, a) == events(FT, b) else diff).append(f"r{rc:g}_s{s}")
print(f"identical {len(same)} of {len(same) + len(diff)}" + (f"; differ: {diff}" if diff else "") + "\n")
if diff or len(same) < 20:
    fails.append(f"baseline not event-identical or missing: {diff or len(same)}")

QC = ("sites_found", "in_deadline", "inside_10s_by_2400", "connectivity", "min_sep_m", "longest_sortie_s",
      "hard_constraint_events", "outer_launches", "conveyor_recovery_s")
print("**Q dry runs and the loss cases (flight A's layout, `flights_1km_20261127/fly_twin_combo.py`, 2400 s), main -> fix**\n")
print("| run | " + " | ".join(QC) + " | worse |")
print("|---|" + "---|" * (len(QC) + 1))
for q in ("q3_ab", "q3_b", "e16_t900", "q1_all", "q2_tmax", "q4_overlap", "q5_rise", "q6_rsafe25"):
    pa, pb = H / f"q_{MT}" / f"twin_{q}.json", H / f"q_{FT}" / f"twin_{q}.json"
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
    if b.get("hard_constraint_events"):
        bad.append("hard events")
    if q in ("q3_b", "e16_t900"):
        ra, rb = [rec_s(x) for x in a["conveyor_recovery_s"]], [rec_s(x) for x in b["conveyor_recovery_s"]]
        if not all(y < x for x, y in zip(ra, rb)):
            bad.append("recovery not shorter")
    if q == "q3_ab" and rec_s(b["conveyor_recovery_s"][-1]) >= rec_s(a["conveyor_recovery_s"][-1]):
        bad.append("gate-link recovery not shorter")
    if bad:
        fails.append(f"{q}: {', '.join(bad)}")
    print(f"| {q} | " + " | ".join(f"{a.get(c)} -> {b.get(c)}" for c in QC) + f" | {', '.join(bad) or 'no'} |")

print("\n**Gate: " + ("PASS**" if not fails else "FAIL**: " + "; ".join(fails)))
