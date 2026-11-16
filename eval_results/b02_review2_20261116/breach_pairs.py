"""Review of B02, second session: where do the baseline's separation breaches come from?

One run of the 1d baseline batch re-flown with its logs kept:
    python -m cdawn.eval.batch --scenario uavsim_forest_500 --seeds 4 --profiles baseline \
           --rcomm 100 --workers 1 --keep-logs --out <dir>
This reads <dir>/logs/<run>/judge.jsonl (the breaches) and events.jsonl (states, tasks, positions).

    python eval_results/b02_review2_20261116/breach_pairs.py <dir>/logs/<run>
"""
import collections
import json
import math
import sys

L = sys.argv[1]
J = [json.loads(x) for x in open(L + "/judge.jsonl")]
E = [json.loads(x) for x in open(L + "/events.jsonl")]
sv = [e for e in J if e.get("ev") == "separation_violation"]
snap = [e for e in E if e.get("ev") == "state" and "drones" in e]
trans = [e for e in E if e.get("ev") == "state" and "from" in e]


def at(t):
    return min(snap, key=lambda e: abs(e["t"] - t))["drones"]


print(f"breaches: {len(sv)} (a pair counts again each time it comes back under R_SAFE after 1.1 R_SAFE)")
print("pair | breaches | first s | last s | median gap s | states and tasks at the first breach")
for pair, n in collections.Counter(tuple(e["pair"]) for e in sv).most_common():
    ts = [e["t"] for e in sv if tuple(e["pair"]) == pair]
    gaps = sorted(b - a for a, b in zip(ts, ts[1:]))
    d = at(ts[0])
    who = "; ".join(f"{p} {d[p]['state']} {d[p]['task']}" for p in pair)
    print(f"{pair[0]}, {pair[1]} | {n} | {ts[0]:.1f} | {ts[-1]:.1f} | {gaps[len(gaps) // 2]:.1f} | {who}" if gaps
          else f"{pair[0]}, {pair[1]} | {n} | {ts[0]:.1f} | {ts[-1]:.1f} | - | {who}")
same = sum(1 for e in sv if (lambda d: d[e["pair"][0]]["task"] == d[e["pair"][1]]["task"]
                             and d[e["pair"][0]]["state"] == "CONFIRM")(at(e["t"])))
print(f"breaches with both drones in CONFIRM on the same task: {same} of {len(sv)}")

print("\ntime in CONFIRM per drone, s (longest three):")
start, dur = {}, collections.defaultdict(list)
for e in trans:
    if e["to"] == "CONFIRM":
        start[e["drone"]] = e["t"]
    elif e["from"] == "CONFIRM" and e["drone"] in start:
        dur[e["drone"]].append(round(e["t"] - start.pop(e["drone"])))
for n in sorted(dur):
    print(f"  {n}: {sorted(dur[n], reverse=True)[:3]} of {len(dur[n])} confirm flights")

worst = collections.Counter(tuple(e["pair"]) for e in sv).most_common(1)[0][0]
t0 = [e["t"] for e in sv if tuple(e["pair"]) == worst][5]
print(f"\n{worst[0]} and {worst[1]} around t = {t0:.0f} s (position x, y, z; distance):")
for e in snap:
    if t0 - 2 <= e["t"] <= t0 + 12:
        a, b = e["drones"][worst[0]], e["drones"][worst[1]]
        print(f"  {e['t']:7.1f}  {a['task']} {[round(x, 1) for x in a['pos']]}   {b['task']} "
              f"{[round(x, 1) for x in b['pos']]}   {math.dist(a['pos'], b['pos']):.1f} m")
