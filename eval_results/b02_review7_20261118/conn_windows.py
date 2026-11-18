"""B02 seventh review: connectivity (airborne drone-time connected to the GCS, from `topology` rows) by time window,
and the drones on station against the slots, for runs of the same case on two designs. No cdawn import.

    python conn_windows.py <label=run log dir> [...]
"""
import json
import sys

EDGES = (0, 300, 600, 900, 1200, 1500, 1800, 2100, 4000)


def one(label, d):
    ev = [json.loads(l) for l in open(f"{d}/events.jsonl")]
    sch = next(e for e in ev if e.get("ev") == "conveyor_schedule")
    air = [0.0] * (len(EDGES) - 1)
    conn = [0.0] * (len(EDGES) - 1)
    last = None
    for e in ev:
        if e.get("ev") != "topology":
            continue
        if last is not None:
            i = max(k for k in range(len(EDGES) - 1) if EDGES[k] <= last)
            a = set(e["airborne"])
            air[i] += (e["t"] - last) * len(a)
            conn[i] += (e["t"] - last) * len(a & set(e["connected"]))
        last = e["t"]
    fails = [(round(e["t"]), e["drone"]) for e in ev if e.get("ev") == "disturbance" and e.get("kind") == "uav_failure"]
    hand = sum(1 for e in ev if e.get("ev") == "turn_handover")
    missed = sum(1 for e in ev if e.get("ev") == "conveyor_turn_missed")
    cells = " | ".join(f"{100 * c / a:.1f}" if a else "-" for c, a in zip(conn, air))
    print(f"| {label} | {sch['n_slots']} | {round(sch['line_end_s'])} | {fails} | {hand} / {missed} | {cells} | "
          f"{100 * sum(conn) / sum(air):.1f} |")


print("| run | slots | line end s | failures (t, drone) | hand-overs / turns missed | "
      + " | ".join(f"{a}-{b}" for a, b in zip(EDGES, EDGES[1:])) + " | all |")
print("|---" * (6 + len(EDGES) - 1) + "|")
for arg in sys.argv[1:]:
    one(*arg.split("=", 1))
