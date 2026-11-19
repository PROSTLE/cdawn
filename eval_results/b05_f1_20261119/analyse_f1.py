"""B04 review F1 (07 D164): the gate, and the three cases the reviewer asked about, from the raw logs of fly_gate.sh.
    python eval_results/b05_f1_20261119/analyse_f1.py <after dir> <before dir>
Per flight, after against before (the same flight on the code before the fix):
  gate   late turns (`conveyor_turn_heard` with late_s > 0), hard-constraint counts, `all_home`;
  (a)    each mark: sent at once, sent after a wait (how long), or dropped (after how long), and while it waited which
         drones were unheard; the emergency response (02 §4: mark to the first footprint over the region) both ways;
  (b)    the agent state of every drone the rule waited for, when it first waited for it (on a pad, taking off,
         entering, climbing out would be a false wait).
"""
import json, sys
from pathlib import Path

HARD = ("separation_violations", "collisions", "geofence_exits", "out_of_charge")


def flight(d: Path):
    r = json.loads(d.read_text())
    logdir = Path(r["run_dir"])
    state, waits, marks, n_tel = {}, {}, [], 0
    for line in open(logdir / "events.jsonl"):
        e = json.loads(line)
        ev = e.get("ev")
        if ev == "state" and "drone" in e:
            state[e["drone"]] = e["to"]
        elif ev == "sweep_turn":
            marks.append(e)
            for n in e.get("waiting_for", []):
                waits.setdefault(n, state.get(n))
    return r, marks, waits


def outcome(marks):
    if not marks:
        return "no mark"
    first, last = marks[0], marks[-1]
    if first["turn"]:
        return "sent at the mark"
    if last["turn"]:
        return f"sent after {last['waited_s']:.0f} s"
    if "waiting_for" in first and "waiting_for" not in last:
        return f"waited, dropped after {last.get('waited_s', 0):.0f} s (no longer sooner)"
    if "waiting_for" in last:
        return f"still waiting at the end ({last.get('waited_s', 0):.0f} s)"
    return "not sooner: no turn"


def main():
    after, before = Path(sys.argv[1]), Path(sys.argv[2])
    rows, late_a, late_b, hard_a, home_a, wait_states = [], 0, 0, 0, 0, {}
    for fa in sorted(after.glob("*.json")):
        fb = before / fa.name
        ra, ma, wa = flight(fa)
        rb, mb, _ = flight(fb) if fb.exists() else (None, [], {})
        la, lb = len(ra["turn_heard_late"]), (len(rb["turn_heard_late"]) if rb else None)
        late_a += la; late_b += lb or 0
        h = sum(ra[k] or 0 for k in HARD) + (ra["sortie_overtime"] or 0) - (ra.get("sortie_overtime_tolerated") or 0)
        hard_a += h; home_a += 0 if ra["all_home"] else 1
        for n, s in wa.items():
            wait_states[s] = wait_states.get(s, 0) + 1
        rows.append((fa.stem, outcome(mb), lb, rb and rb["emergency_response_s"], outcome(ma), la,
                     ra["emergency_response_s"], h, ra["all_home"], ra["min_sep_m"], sorted(wa)))
    print(f"{'flight':24s} | before: turn; late; resp s | after: turn; late; resp s; hard; home; min sep m; waited for")
    for r in rows:
        print(f"{r[0]:24s} | {r[1]:28s}; {r[2]}; {r[3]} | {r[4]:40s}; {r[5]}; {r[6]}; {r[7]}; {r[8]}; {r[9]}; {r[10]}")
    print(f"\nflights {len(rows)}; late turn hearings after {late_a}, before {late_b}; hard-constraint events after "
          f"{hard_a}; flights not all home after {home_a}")
    print("(b) agent state of each drone waited for, when first waited for:", wait_states)


if __name__ == "__main__":
    main()
