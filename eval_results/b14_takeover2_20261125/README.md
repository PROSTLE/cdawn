# B14-5: takeover version 2 (08 I45, 07 D231) — killed after two fixes (2026-11-25)

Twin only (macOS arm64, fleet 24, `uavsim_forest_1000`, varied seeds). **Nothing here has flown in `uavsim`.** Branch
`b14-takeover2` (from `b14-reports` + `main` with 07 D228). The takeover is behind `policy.takeover`, **off by default**;
the kill leaves it off. Every table is recomputed from the raw `events.jsonl` / `judge.jsonl` by `gate_table.py`
(standard library; it reuses `../b14_reports_20261124/faults_table.py`'s site/report recount and `reconnect.py`'s
reconnect rule). Raw logs stay on the development Mac (`runs/` is gitignored): every flight replays from its seed and
commit.

| file | what it is |
|---|---|
| `fly.py` | `../b14_20261124/fly.py` plus, per takeover, the takeover drone's closest airborne neighbour in take-off, on the entry and home |
| `run_gate.sh` | the batch (fail1, fail3, relay_loss or baseline; R_COMM 50 and 100; given seeds), flown from a worktree at the commit under test |
| `gate_table.py` | paired table, takeover flights against the reference flights of the same (R_COMM, profile, seed) |
| `identity.py`, `identity_9211407/`, `identity_9211407.md` | 20 undisturbed flights with the switch on against the same 20 with it off: **20 of 20 event-identical** |
| `ref_5439ba7/`, `ref_5439ba7.log` | reference flights on `5439ba7` (the code under the `uavsim` flights) not already in `../b14_reports_20261124/`: fail1 R_COMM 50 seeds 1–10 (the earlier ones were on `29d5e8a`), fail3 and relay_loss seeds 6–20. With `faults_5439ba7/` and `table_5439ba7/` there: every cell seeds 1–20 |
| `v2_9211407/`, `gate_s1-10.md`, `gate_s11-20.md` | **fix 1** (`9211407`): 120 flights, seeds 1–20 |
| `v2fix2_d955a9e/`, `gate_fix2_s1-10.md`, `gate_fix2_s11-20.md` | **fix 2** (`d955a9e`): 66 flights (relay_loss seeds 1–20 both ranges, fail1 R_COMM 50 seeds 1–20, R_COMM 100 seeds 2–7), stopped at the kill |
| `uavsim_forest_1000_takeover.yaml` | the 1 km mirror with only `policy.takeover: true`, for a `uavsim` flight if a later version passes |

## What was built

- **Fix 1 (`9211407`, 07 D231):** the takeover runs after the outer search has planned in each GCS cycle
  (`gcs._conveyor_takeovers`), books its take-off no further ahead than an outer piece (`plan_refresh_s`), takes only a
  spare holding no outer-search order, and frees 07 D213's reserved spare while it flies (`keeps_spare_reserve`).
  v1 booked 200 s ahead and took drones holding outer orders.
- **Fix 2 (`d955a9e`):** also waits while the outer search has an earlier-round piece neither ordered nor flying that
  could still be flown whole (`residual.Planner.wants_a_drone`).

## Gate (twin, against `5439ba7`, paired by seed; sites / inside 10 s per flight)

| fix | seeds | R_COMM | relay_loss sites | fail1 sites | fail3 sites | inside 10 s (relay_loss) | link-loss reconnect, relay_loss (median) | hard-constraint events |
|---|---|---|---|---|---|---|---|---|
| 1 | 1–10 | 50 | 8.50 → 8.40 | 8.50 → 8.40 | 7.80 → 7.80 | 3.10 → 4.00 | 892 → 880 s (4 of 10 taken over: 238–417 s) | 0 |
| 1 | 1–10 | 100 | 9.70 → 9.80 | 9.80 → 9.80 | 9.70 → 9.50 | 5.30 → 6.70 | 817 → 82 s (55–600) | 0 |
| 1 | 11–20 | 50 | **8.90 → 7.60** (worse on 5) | 8.00 → 7.90 | 6.60 → 6.60 | 4.10 → 4.60 | 894 → 626 s | 0 |
| 1 | 11–20 | 100 | 9.20 → 9.30 | 9.20 → 9.30 | 9.00 → 9.00 | 4.90 → 6.30 | 845 → 148 s (50–606) | 0 |
| 2 | 1–10 | 50 | 8.50 → 8.30 | 8.50 → 8.40 | — | 3.10 → 3.60 | 892 → 880 s | 0 |
| 2 | 1–10 | 100 | 9.70 → 9.80 | (2–7) 9.83 → 9.83 | — | 5.30 → 6.70 | 817 → 82 s | 0 |
| 2 | 11–20 | 50 | **8.90 → 7.60** (worse on 5) | 8.00 → 8.00 | — | 4.10 → 4.60 | 894 → 644 s | 0 |
| 2 | 11–20 | 100 | 9.20 → 9.30 | — | — | 4.90 → 6.30 | 845 → 148 s | 0 |

Closest any takeover drone came to another airborne drone: 25.00 m (fix 1), 25.02 / 25.00 m (fix 2); closest pair
in any flight 22.71 m (the line's gate at R_COMM 100, as on `5439ba7`); longest sortie 1174.6 s; v1's 17.18 m case
(R_COMM 100 fail3 seed 3) 23.61 m. Fault-flight reports inside 10 s rose in every cell of both fixes.

## Why it fails at R_COMM 50

At R_COMM 50 the apron gives an outer-search piece a clear take-off only a few times a flight, and the window is a
property of one pad (twin: about 865, 1224 and 1817 s). A switch-off at 650–730 s gets a takeover at 853–889 s, which
takes a drone that is idle then but whose pad holds a later window: relay_loss seed 11, fix 1 took `uav_20` at 853 s,
the 865 s piece moved to `uav_18` at 884 s, and nobody was left on the pad that launches at 1224 s; that piece reported
five sites (9 → 4). Fix 2 took `uav_18` itself at 879 s (no piece was waiting then; one became ready at 1139 s): the same
loss. A rule that sees this future need (no takeover while any outer piece lands and could fly again before the
takeover is down) would also remove nearly every takeover at R_COMM 100 before about 1300 s, where the takeover costs
no sites (fix 1, seeds 1–20: sites +0.1 / 0.0 / +0.1 to −0.2, reconnect 817 → 82 s and 845 → 148 s).
