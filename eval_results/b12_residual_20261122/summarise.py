"""B12 gate tables from the flight records of `fly_b12.py` (twin). Run from the B12 repo root:

    python eval_results/b12_residual_20261122/summarise.py <dir with the .json records>

`base` = the code before B12 (prostle-main, f6d5fe4); `on` = B12. Every number is from `cdawn.eval.metrics` in the
record, except "outside the plan's reach": the sites whose cell is uncovered by the start schedule's line
(`residual.uncovered`, rebuilt here from the scenario, the manifest and the start parameters as the drones build it).
That is analysis only (it reads the twin's site positions); nothing in the autonomy does."""
import json, math, statistics, sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path.cwd()))
from cdawn.autonomy import conveyor as cv, residual as rs
from cdawn.config import load_scenario, parse_manifest
from cdawn.twin.sim import make_manifest
from cdawn.twin.world import build_world

D = Path(sys.argv[1])
recs = [json.loads(p.read_text()) for p in sorted(D.glob("*.json"))]
SC = load_scenario("uavsim_forest_500")
_area = {}


def area_for(r):
    key = (r["case"], r["seed"], r.get("fleet"))
    if key not in _area:
        st = r["start"]
        w = build_world(SC, r["seed"])
        man = parse_manifest(make_manifest(SC, w, r["fleet"]), "<b12>")
        s = cv.schedule_from_scenario(SC, man, float(st["R_COMM"]), float(st["R_SAFE"]), st["T_MAX_BATTERY"] * 60.0)
        _area[key] = rs.uncovered(s.ch, s.inp)
    return _area[key]


def outside(r):
    a = area_for(r)
    du, dw = a.cu[1] - a.cu[0], a.cw[1] - a.cw[0]
    op = set(a.open)
    n = f = 0
    for st in r.get("sites", []):
        if st["spawn_t"] is None:
            continue
        x, y = st["xy"]
        u = a.sign * ((x if a.axis == 0 else y) - a.u_near)
        w = y if a.axis == 0 else x
        cell = (min(max(int(u // du), 0), len(a.cu) - 1), min(max(int((w - a.w_min) // dw), 0), len(a.cw) - 1))
        if cell in op:
            n += 1
            f += bool(st["found"])
    return n, f


def hard(m, r):
    return {"coll": m.get("collisions"), "sepv": m.get("separation_violations"), "fence": m.get("geofence_exits"),
            "flat": m.get("out_of_charge"), "over": m.get("sortie_overtime"), "min_sep": r.get("min_sep_m"),
            "longest": m.get("longest_sortie_s")}


groups = defaultdict(dict)
for r in recs:
    if "crash" in r:
        print("CRASH", r["tag"], r["crash"])
        continue
    groups[(r["case"], r["profile"])].setdefault(r["mode"], {})[r["seed"]] = r


def mean(xs):
    xs = [x for x in xs if x is not None]
    return statistics.mean(xs) if xs else float("nan")


print("# B12 gate flights (twin), code before B12 = base (prostle-main f6d5fe4), B12 = on\n")
for (case, prof), modes in sorted(groups.items()):
    b, o = modes.get("base", {}), modes.get("on", {})
    seeds = sorted(set(b) & set(o))
    if not seeds:
        print(f"## {case} {prof}: incomplete (base {len(b)}, on {len(o)})\n")
        continue
    print(f"## {case} · {prof} · seeds {seeds[0]}-{seeds[-1]} (N = {len(seeds)})\n")
    print("| | base | B12 |\n|---|---|---|")
    rows = [("sites delivered before mission end, mean", lambda r: r["metrics"]["sites_found"]),
            ("connectivity availability, mean %", lambda r: 100 * r["metrics"]["connectivity"]),
            ("reports inside 10 s, mean", lambda r: r["metrics"]["in_deadline"]),
            ("spawn -> detect, mean s", lambda r: r["metrics"]["spawn_to_detect_mean_s"]),
            ("priority-weighted score, mean", lambda r: r["metrics"]["priority_score"])]
    for label, f in rows:
        print(f"| {label} | {mean([f(b[s]) for s in seeds]):.3f} | {mean([f(o[s]) for s in seeds]):.3f} |")
    ob = [outside(b[s]) for s in seeds]
    oo = [outside(o[s]) for s in seeds]
    print(f"| sites outside the plan's reach (spawned), total | {sum(x for x, _ in ob)} | {sum(x for x, _ in oo)} |")
    print(f"| ... of them delivered, total | {sum(y for _, y in ob)} | {sum(y for _, y in oo)} |")
    for mode, rr in (("base", b), ("B12", o)):
        hs = [hard(rr[s]["metrics"], rr[s]) for s in seeds]
        tot = {k: sum(h[k] or 0 for h in hs) for k in ("coll", "sepv", "fence", "flat", "over")}
        print(f"| hard-constraint events ({mode}): collisions {tot['coll']}, separation {tot['sepv']}, fence "
              f"{tot['fence']}, flat {tot['flat']}, overtime sorties {tot['over']}; closest pair "
              f"{min(h['min_sep'] for h in hs if h['min_sep'] is not None):.2f} m; longest sortie "
              f"{max(h['longest'] or 0 for h in hs):.1f} s | | |")
    same = sum(1 for s in seeds if b[s]["event_sha256"] == o[s]["event_sha256"])
    print(f"| flights event-for-event identical to base | {same} of {len(seeds)} | |")
    exc = [e for s in seeds for e in o[s].get("residual_events", [])]
    kinds = defaultdict(int)
    for e in exc:
        kinds[e["ev"]] += 1
    print(f"| B12 events | {dict(kinds)} | |")
    lo = [len([d for d in o[s].get("landed_out", [])]) for s in seeds]
    print(f"| drones on open ground at the end (B12), total | {sum(len(b[s].get('landed_out', [])) for s in seeds)} "
          f"| {sum(lo)} |")
    print()
    print("per seed (sites base -> B12, connectivity base -> B12, excursion launch / land):")
    for s in seeds:
        ev = o[s].get("residual_events", [])
        la = [e["t0"] for e in ev if e["ev"] == "excursion_ordered"]
        ld = [round(e["t"], 1) for e in ev if e["ev"] in ("excursion_down", "excursion_landed_out")]
        print(f"  s{s}: {b[s]['metrics']['sites_found']} -> {o[s]['metrics']['sites_found']}, "
              f"{b[s]['metrics']['connectivity']:.4f} -> {o[s]['metrics']['connectivity']:.4f}, outside {outside(o[s])}, "
              f"launch {la} down {ld}")
    print()
