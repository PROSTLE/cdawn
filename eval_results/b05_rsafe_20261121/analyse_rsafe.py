"""Tables for B05's R_SAFE live-rise flights (`rsafe_rise.py`): per flight, from `below.jsonl` (every tick and pair of
airborne drones closer than the live R_SAFE after the change): time with at least one pair below, pair-seconds below,
the longest continuous stretch with a pair below and the longest for one pair, the worst distance with both drones'
phase (`conv_slot` as last flown) and state, the pair-seconds by phase pair, and whether the pair was the line in the
air at the change (both airborne then) or not. A stretch breaks when a tick has no pair below.

    python eval_results/b05_rsafe_20261121/analyse_rsafe.py <dir holding the flights' folders> [--detail r50_v28_s1310420345]
"""
import json
import sys
from collections import defaultdict
from pathlib import Path


def ph(w: dict) -> str:
    if w["bridge"]:
        return "bridge"
    return w["phase"] if w["phase"] is not None else w["state"].lower()


def flight(d: Path) -> dict:
    sm = json.loads((d / "summary.json").read_text())
    dt = sm["dt"]
    rows = [json.loads(x) for x in open(d / "below.jsonl")]
    ticks = sorted({r["t"] for r in rows})
    pairs = defaultdict(list)
    by_phase = defaultdict(float)
    line = defaultdict(float)
    worst = None
    for r in rows:
        k = tuple(sorted((r["a"]["drone"], r["b"]["drone"])))
        pairs[k].append(r["t"])
        by_phase[" / ".join(sorted((ph(r["a"]), ph(r["b"]))))] += dt
        line["both in the line in the air" if r["a"]["line"] and r["b"]["line"] else "a drone launched after the change"] += dt
        if worst is None or r["d"] < worst["d"]:
            worst = r

    def longest(ts):
        best = run = 0.0
        prev = None
        for t in ts:
            run = run + dt if prev is not None and t - prev <= dt * 1.5 else dt
            best = max(best, run)
            prev = t
        return best
    first = min(ticks) if ticks else None
    return {"rcomm": sm["rcomm"], "rsafe": sm["rsafe"], "seed": sm["seed"], "fleet": sm["fleet"],
            "twin_violations": sm["twin_separation_violations"], "min_sep_m": sm["min_sep_m"],
            "time_below_s": round(len(ticks) * dt, 1), "pair_s": round(len(rows) * dt, 1), "pairs": len(pairs),
            "longest_s": round(longest(ticks), 1), "longest_pair_s": round(max((longest(v) for v in pairs.values()), default=0), 1),
            "first_t": first, "last_t": max(ticks) if ticks else None, "worst": worst,
            "by_phase": dict(sorted(by_phase.items(), key=lambda x: -x[1])), "line": dict(line)}


def main() -> None:
    root = Path(sys.argv[1])
    detail = sys.argv[sys.argv.index("--detail") + 1] if "--detail" in sys.argv else None
    fl = [flight(d) for d in sorted(root.iterdir()) if (d / "summary.json").exists()]
    fl.sort(key=lambda f: (f["seed"], f["rcomm"], f["rsafe"]))
    print("| seed | R_COMM | R_SAFE from 190 s | fleet | twin violations (pairs) | closest pair (whole flight) | time with a pair below | pair-seconds below | longest stretch | longest, one pair | first / last below | worst: distance, t, phases |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|")
    for f in fl:
        w = f["worst"]
        ws = "—" if w is None else (f"{w['d']} m at {w['t']} s: {w['a']['drone']} {ph(w['a'])} {w['a']['z']} m / "
                                    f"{w['b']['drone']} {ph(w['b'])} {w['b']['z']} m")
        print(f"| {f['seed']} | {f['rcomm']:g} | {f['rsafe']:g} | {f['fleet']} | {f['twin_violations']} | {f['min_sep_m']} "
              f"| {f['time_below_s']} s | {f['pair_s']} s | {f['longest_s']} s | {f['longest_pair_s']} s "
              f"| {f['first_t']} / {f['last_t']} | {ws} |")
    for f in fl:
        if detail and f"r{f['rcomm']:g}_v{f['rsafe']:g}_s{f['seed']}" != detail:
            continue
        if f["pair_s"]:
            print(f"\nR_COMM {f['rcomm']:g}, R_SAFE {f['rsafe']:g}, seed {f['seed']}: pair-seconds below by phase pair "
                  f"{f['by_phase']}; by whether the pair was in the air at the change {f['line']}")


if __name__ == "__main__":
    main()
