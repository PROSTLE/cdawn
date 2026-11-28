# Flying past the mission time until every drone is down (twin, 2026-11-28, 07 D251)

**Why.** The twin console stopped stepping at `mission.duration_s` (2400 s, our own assumption, 07 D101; the organisers'
last site appears at 1800 s, S12), so a console run ended with the line's drones frozen in the air (11 of 20 in the
user's run). The `uavsim` runner instead flies on until the schedule's last landing and stops at
`all_home_after_line_end` (`cdawn/backends/uavsim/runner.py`). Since 07 D251 the console does the same. This folder
measures what flying on changes, and how late the finds that miss the 10 s deadline are.

**Run.** Twin only, `main` `bb77857` plus the uncommitted D251 console change (the script does not use the console;
no autonomy code changed), `uavsim_forest_1000`, seed 1734979148 (flight A's layout), R_COMM 50, the console's start
(`console_run`: fleet 24), undisturbed, flown past 2400 s until every drone is down (cap 2400 s + 1800 s).
Script `fly_to_home.py` (`PYTHONPATH=<repo> python fly_to_home.py 1734979148 50`), output `flight_a_r50.json`,
128 s wall on the development Mac.

| | at 2400 s | when every drone is down |
|---|---|---|
| mission time | 2400.0 s | **3193.8 s** (last landing) |
| drones in the air | **12 of 24** (9 line searchers `SCT`, 1 relay, 1 outer-search piece, 1 returning) | 0 |
| sites at the GCS (judge) | 10 of 10 | 10 of 10 |
| reports inside 10 s | 5 | 5 |
| report / image packets queued in the mesh | 10 | 0 |
| reports held unacknowledged on drones | 0 | 0 |
| hard-constraint events | 0 (closest pair rule, fence, flat battery, overtime all 0; longest sortie 1174.6 s) | **0 after 2400 s** |

**Finds by who made them** (`reports` in the JSON; the role at the moment of detection):

| Found by | Sites | Report at the GCS after detection | Image complete after detection |
|---|---|---|---|
| the line (`SCT`) | 5 (markers 1, 2, 3, 6, 8) | 0.217–0.228 s | 0.649–0.879 s |
| outer-search pieces (`EXC`) | 5 (markers 0, 4, 5, 7, 9) | **204.2–634.6 s** | 204.2–634.8 s |

**Reading.**
1. Flying on to all-down costs nothing measured here: 0 hard-constraint events after 2400 s, the last drone down
   793.8 s after it (within one T_MAX of 1200 s, the console's cap). On this layout it gains no site either: all 10 were
   at the GCS by 2400 s; the 10 queued packets that drained on the way home were repeats.
2. Every report outside 10 s came from an outer-search piece out of radio range; every line find was inside 1 s.
3. **How far the late finds were from radio contact** (`beyond_contact_m`: distance at detection to the nearest node
   with a route to the GCS, less R_COMM; added to the script after the first run, same flight, event-identical):
   53 m (marker 9), 197 m (0), 284 m (7), 855 m (4), 911 m (5). A flight toward the chain at 10 m/s would have delivered
   them in roughly 5–91 s instead of 204–635 s (estimate: straight line, no climb, no deconfliction).
4. **Against what the organisers said they score** (`docs/03`): the report and image within 10 s is a stated requirement
   (S24) that all five outer-search finds broke; "latency" is in their metric list (S30) with no formula (S63), so a judge
   may average it, and these five pull a 0.2 s line latency to about 210 s; spawn-to-detection time is scored (S36), and a
   drone flying back to deliver is not searching. Our own `metrics.py` (a flat `late_credit` for any late report) is our
   reading, not theirs. The decision on these deliveries and on drones that end parked away from their pad is written in
   07 D252 and `parked.md` here.
