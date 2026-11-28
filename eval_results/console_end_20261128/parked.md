# Drones that end parked away from their pad: could they fly home? (twin, 2026-11-28, 07 D252)

**Question (the user's).** Since 07 D251 the console flies past the mission time until every drone is down, as the
`uavsim` runner does. Some outer-search drones end on open-ground spots, not on their pads at the GCS. Should they fly
home ("hop") at the end, or mid-flight, so that every drone ends at the GCS?

**Run.** Twin, `main` `bb77857` + 07 D251 (uncommitted at the time; no autonomy change), `uavsim_forest_1000`, seed
1734979148 (flight A's layout), the console's start (`console_run`; fleet 24 at R_COMM 50, 20 at R_COMM 100),
undisturbed, flown until every drone is down. Script `parked_hop.py` (`PYTHONPATH=<repo> python parked_hop.py
1734979148 <R_COMM>`), output `parked_r50.json`, `parked_r100.json`. *Need* = the drone's own return estimate from where
it stands (`Agent.energy_home_j`: climb, leg, hold, landing reserve) × its return trigger's `policy.k_safety`; *have* =
the energy left in its battery; both in seconds of hover.

| R_COMM | drone | landed on its spot | to its pad | battery | have | need | hop fits |
|---|---|---|---|---|---|---|---|
| 50 | `uav_18` | 2384.6 s | 148.7 m | 9.5 % | 114.0 s | 133.2 s | **no** |
| 50 | `uav_19` | 2392.4 s | 109.0 m | 5.9 % | 71.2 s | 127.6 s | **no** |
| 50 | `uav_20` | 1130.0 s | 128.0 m | 29.3 % | 351.7 s | 131.5 s | yes |
| 100 | `uav_14` | 2120.4 s | 83.5 m | 46.4 % | 556.7 s | 135.3 s | yes |

21 of 24 drones end on their pads at R_COMM 50 (last down 3193.8 s), 19 of 20 at R_COMM 100 (3302.8 s).

**What the organisers said.** No rule asks a drone to end on its own pad (07 D214; the e-mail asking it is not sent).
Their documents assume drones return: `uavsim` MANUAL §1 ("fly an explicit leg to your spawn point ... and land there"),
QA Q9, FAQ GC1 Q6, the problem statement's "return to home for recharging" (cited in
`eval_results/padonly_20261126/README.md` on branch `pad-only-landing`). A flat battery is zero-tolerance (CLAUDE.md
§3.6), and nothing recharges a battery on an open-ground spot.

**Reading.**
1. The drones that land out late do so because their battery cannot reach home: 2 of the 3 at R_COMM 50 can never fly home
   safely. A hop home at the end would bring back 1 of 3 at R_COMM 50 and 1 of 1 at R_COMM 100: it cannot make every
   drone end at the GCS.
2. Every drone ending on its pad needs pieces that never land out (branch `pad-only-landing`, `f00584c`: on the code
   before B15, sites 8.2 → 8.8 at R_COMM 50 but 9.8 → 9.0 at R_COMM 100, because the apron is full from about 1100 to
   1700 s) or pieces cut short to keep the hop's energy (fewer sites searched). Mission completion is 25 % (S48).
3. Mid-flight delivery of finds by a detour toward the chain is backlog I49, rejected on 2026-11-24 (1–2 of 18 late
   reports brought inside 10 s, about 100 s of search lost per detour); this flight agrees (only the find 53 m beyond
   contact could have made 10 s, `flight_a_r50.json`).
