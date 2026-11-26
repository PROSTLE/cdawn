"""Tables for plan W9.2 on the 1 km mirror (twin) from `records/*.json` written by `fly_w92.py`.
    python summarise.py [records dir]    -> prints step 2 and step 3 tables (markdown)"""
import json, sys
from pathlib import Path

D = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent / "records"
recs = [json.loads(p.read_text()) for p in sorted(D.glob("*.json"))]
HARD = ("collisions", "separation_violations", "geofence_exits", "out_of_charge", "sortie_overtime")


def shape(ln: dict) -> str:
    if not ln.get("gcs_has_line"):
        return "no line"
    if ln.get("pivot"):
        p = ln["pivot"]
        s = f"pivot ±{p['half_angle_deg']:g}°"
    elif ln.get("sweep_band"):
        s = f"band {ln['sweep_band'][0]:g}..{ln['sweep_band'][1]:g}"
    else:
        s = "line"
    s += f", {ln['link_slots']}+{ln['search_slots']} slots, needs {ln['fleet_needed']}, {ln['covered_fraction']:.1%}"
    if ln.get("built_for_r_comm_m") and abs(ln["built_for_r_comm_m"] - ln.get("_rc", 0)) > 1e-6:
        s += f", built for R_COMM {ln['built_for_r_comm_m']:g}"
    return s


def hard(m: dict) -> str:
    n = sum(int(m.get(k) or 0) for k in HARD)
    tol = int(m.get("sortie_overtime_tolerated") or 0)
    return f"{n}" + (f" (+{tol} tolerated overtime)" if tol else "")


def row(r: dict) -> list[str]:
    m, ln, p = r.get("metrics", {}), dict(r.get("line", {})), r["params"]
    ln["_rc"] = p["R_COMM"]
    con = r["console"]
    flag = f"accepted, fleet {con['fleet']}" if con["accepted"] else f"FLAG: {con['flag']}"
    return [f"{p['R_COMM']:g} / {p['R_SAFE']:g} / {p['T_MAX_BATTERY']:g} / {r['fleet']}", str(r["seed"]),
            f"{flag} ({con['wall_s']:g} s)", shape(ln),
            f"{m.get('sites_found')}/{m.get('sites_spawned')}", str(m.get("in_deadline")),
            f"{m.get('connectivity', 0):.3f}", str(m.get("min_sep_m")), str(m.get("longest_sortie_s")),
            str(m.get("fence_margin_m")), hard(m), str(m.get("all_home")), f"{r['wall_s'] / 60:.1f}"]


H2 = ["R_COMM / R_SAFE / T_MAX min / fleet", "seed", "console New run (S32 flag), design wall", "line the GCS flies",
      "sites found", "inside 10 s", "route to the mast", "closest pair (m)", "longest sortie (s)", "fence margin (m)",
      "hard-constraint events", "all home at 2400 s", "wall (min)"]
print("## Step 2: start values (twin)\n")
print("| " + " | ".join(H2) + " |\n|" + "---|" * len(H2))
errs = []
for r in recs:
    if r.get("changes_asked"):
        continue
    if "error" in r:
        p, con = r["params"], r.get("console", {})
        if con.get("accepted") is False and "ValueError" in r["error"]:
            # no line at these inputs: the panel flags it (S32); the scripted start raises (finding F2 in README)
            print("| " + " | ".join([f"{p['R_COMM']:g} / {p['R_SAFE']:g} / {p['T_MAX_BATTERY']:g} / {r['fleet']}", str(r["seed"]),
                                     f"FLAG: {con['flag']} ({con['wall_s']:g} s)",
                                     "none: `Simulation()` raises ValueError, no flight"] + ["—"] * 9) + " |")
        else:
            errs.append(r)
        continue
    print("| " + " | ".join(row(r)) + " |")


def react(r: dict) -> str:
    c = r["reaction_counts"]
    out = []
    for e in r["reactions"]:
        if e["ev"] in ("conveyor_change_kept", "conveyor_change_announced", "conveyor_tmax_gcs"):
            extra = {k: e[k] for k in ("why", "successor_t0", "last_entry", "effect_step", "kind") if k in e}
            out.append(f"{e['t']:.1f} s {e['ev']} {extra}")
    drones = c.get("conveyor_change", 0)
    return "; ".join(out) + (f"; {drones} drones logged `conveyor_change`" if drones else "") + \
        (f"; {c['sortie_limit_drop']} `sortie_limit_drop`" if c.get("sortie_limit_drop") else "")


H3 = ["change (seed 1)", "applied at (s), value in force", "console slider offers it", "reactions logged (GCS, drones)",
      "closest pair per phase vs R_SAFE (m)", "sites found", "inside 10 s", "route to the mast", "longest sortie (s)",
      "hard-constraint events", "all home"]
print("\n## Step 3: live changes (twin)\n")
print("| " + " | ".join(H3) + " |\n|" + "---|" * len(H3))
for r in recs:
    if not r.get("changes_asked"):
        continue
    if "error" in r:
        errs.append(r); continue
    m = r["metrics"]
    ch = ", ".join(f"{c['t']:g} s {c['name']} {c['in_force']:g}" for c in r["changes"])
    offers = ", ".join(f"{c['name']} {c['value']:g}: {'yes' if c['console_offers'] else 'NO'} [{c['slider'][0]:g}, {c['slider'][1]:g}]"
                       for c in r["changes"])
    ph = ", ".join(f"from {p['from_s']:g} s {p['closest_pair_m']} vs {p['r_safe_m']:g}" + ("" if p["holds_r_safe"] else " BELOW")
                   for p in r["phases"])
    p = r["params"]
    print("| " + " | ".join([f"{r['tag'].split('live_')[-1]} (start R_COMM {p['R_COMM']:g})", ch, offers, react(r) or "none",
                             ph, f"{m['sites_found']}/{m['sites_spawned']}", str(m["in_deadline"]),
                             f"{m['connectivity']:.3f}", str(m["longest_sortie_s"]), hard(m), str(m["all_home"])]) + " |")
for r in errs:
    print(f"\nERROR {r['tag']}:\n```\n{r['error'][-1500:]}\n```")
