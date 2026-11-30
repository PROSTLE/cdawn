# Q3 re-fly with the report template's disturbances: twin dry run (2026-11-30)

**Twin only** (our simulator on the Mac). No `uavsim` number here.

Why: the hand-in code `81beeb5` had never flown the organisers' named disturbances (comms outage, packet loss, new
emergency task) in `uavsim`. Q1 flew them on `d7b3d0d`, before B15's outer search and D259-D262. The Q3 re-fly (`q3r`,
two switch-offs, R_COMM 100) had not started yet, so the user asked to add them to its inject file if each behaviour
reacts the same combined as alone (the rule for combined flights, `../../docs/FLIGHTS_PENDING.md`).

Inject file flown in `uavsim`: `../flights_1km_20261127/inject/inject_q3r_ab.jsonl` (drone names; the twin files in
`inject/` use line entries, which only `fly_twin_combo.py` resolves):

| t (mission s) | command |
|---|---|
| 600 / 690 | `gcs_outage` on / off |
| 900 | `fail_uav` `ardupilot_iris_gimbal_11` (line entry 12, search slot 6.09) |
| 1050 / 1200 | `set_param loss` 0.2 / 0 (20 % of every link's attempts lost) |
| 1300 | `emergency` (-300, -300) |
| 1500 | `fail_uav` `ardupilot_iris_gimbal_9` (line entry 24, the gate link) |

Set-up: `run.sh`: `fly_twin_combo.py` from `81beeb5` on a worktree of `81beeb5`, flight A's layout, R_COMM 100,
R_SAFE 20, T_MAX 20 min, `--duration 3500`. Runs: `none`, each disturbance alone (`outage`, `a`, `b`, `loss`,
`emerg`), both switch-offs (`ab`, as Q3 flew them) and all together (`all`). `compare.py` > `compare.txt`.

## Result

| run | sites | inside 10 s | route to the mast | closest pair (m) | hard-constraint events | recovery (s) |
|---|---|---|---|---|---|---|
| none | 9 | 8 | 0.7726 | 25.0 | 0 | — |
| ab | 9 | 6 | 0.7306 | 25.0 | 0 | 726.8, 0.0 |
| all | 9 | 6 | 0.6900 | 25.0 | 0 | 726.8, 0.0 |

- **Same decisions as alone.** Every reaction the solo runs cause (beyond the undisturbed run) is in `all`, and `all`
  has nothing else: the same switch-off routes, hand-over, refills (`uav_17` for entry 12, `uav_18` for the gate link,
  launch 1602 s) and the same recoveries. The five switch-off reactions come 0.8 s earlier than in `ab`, because the
  outage moves the GCS's planning cycle. That is the same shift Q1's combined check accepted (`twin_table.md`).
- **The emergency gets no turn at R_COMM 100**: `sweep_turn` false, alone and combined. The line is over (-300, -300)
  350.5 s later without a turn and 385.5 s later with one, so the GCS keeps going (07 D154). A probe at 1300 s found no
  point on the 150 m grid that a turn reaches sooner at R_COMM 100. Q1 (R_COMM 50) showed a turn in `uavsim`.
- **Packet loss** leaves no reaction beyond its own `param` events (each hop retries).
- One more outer-search launch in `all` (32 against 31), in the late wave after about 2900 s, where the drone choices
  follow the fleet's state; no hard-constraint event, closest pair 25.0 m.
- Route to the mast 0.690 in `all` against 0.731 in `ab`: the outage alone costs about 0.03 (0.7443 against 0.7726).
