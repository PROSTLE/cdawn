"""B14-6 (twin): spares at the moment a lost link drone's hole is first left unbridged (its first `bridge_none`), from
the raw events.jsonl of switch-on flights. Standard library only. An estimate of what the takeover rule sees, not the
GCS's own count: "roster" = drones with a `conveyor_entry`; "spares" = the other drones that appear in the log; "on an
outer piece" = an `excursion_ordered` whose window (t0 less one minute, to t_land) holds that moment. The rest are the
spares the takeover could count as free, before the pad, battery and bridge checks.

    python3 free_spares.py <root holding runs/> <tag fragment> [<tag fragment> ...]
"""
import glob, json, sys

for d in sorted(glob.glob(sys.argv[1] + "/runs/km1000/conveyor_*")):
    tag = d.split("/")[-1]
    if not any(k in tag for k in sys.argv[2:]):
        continue
    f = glob.glob(d + "/*/events.jsonl")
    if not f:
        continue
    ev = [json.loads(l) for l in open(f[0])]
    fleet = {e["drone"] for e in ev if str(e.get("drone", "")).startswith("uav_")}
    roster = {e["drone"] for e in ev if e.get("ev") == "conveyor_entry"}
    spares = fleet - roster
    exc = [(e["t0"], e["t_land"], e["drone"]) for e in ev if e.get("ev") == "excursion_ordered"]
    bn = [e for e in ev if e.get("ev") == "bridge_none"]
    if not bn:
        print(tag, "no bridge_none")
        continue
    t = bn[0]["t"]
    busy = {x[2] for x in exc if x[0] - 60 <= t <= x[1]}
    print(f"{tag}: fleet {len(fleet)}, roster {len(roster)}, spares {len(spares)}, hole at {t:.0f} s, spares on an "
          f"outer piece then {len(busy)}, others {len(spares) - len(busy)}")
