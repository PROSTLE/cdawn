# Review of brief B10 (2026-11-19): the split chain's first `uavsim` flight, recomputed from the raw pose log

Brief [B10](../../docs/briefs/B10_split_chain_flight_in_uavsim.md), `## Review`; 07 D148. Reviewer, on the Mac (macOS
arm64, `.venv`), while the B04 check flight flew on the simulator machine.

`A` = `../uavsim_runs/cdawn_20261118T121354Z.tar.gz` (SHA-256 `6bd55885…54e8280b`, checked against
`../uavsim_split_20261118/archive_sha256.txt`; its own `SHA256SUMS` checked), extracted to a scratch folder `X`.
`EV` = `../uavsim_split_20261118/flight/events.jsonl.gz`. `M` = `../uavsim_split_20261118/b10_flight_20261118T121354Z_manifest.json`,
`P` = `../uavsim_conveyor2_20261118/b09_params_r50.yaml`, `CJ` = `../uavsim_split_20261118/conveyor_check_flight.json`.

**H1–H5 and S3 with no project code**: B09's reviewer's own scripts, copied here unchanged (`decode.py` reads the
`/uavsim/poses` CDR messages straight from the rosbag's SQLite file; `uavsim/review.py`'s definitions: airborne = more
than 1 m above the vehicle's own lowest point, 3D distance at every sample). Run with `python -I`.

| File | Command | What it gives |
|---|---|---|
| `decode.txt` | `decode.py X/…/bag/bag_0.db3 poses10.npz` | 30291 samples, 19 vehicles, 3.283–3061.87 s, none missing |
| `recompute.txt` | `recompute.py poses10.npz sorties10.npy` | H1 25.001 m (drones 1 / 14, t 573.8 s, layers 45 / 20 m), 0 samples under 25 m; H2 37 sorties, longest 1161.66 s; H4 19 of 19 on the ground, 0.009–0.077 m from the first pose; H3 poses x −374.1…223.8, y −227.1…226.9, margins W 24.9, E 26.2, S 22.9, N 23.1 m |
| `landings.txt` | `landings.py EV poses10.npz` | H5: 37 of 37 landings, scheduled descent start → ArduPilot's `Disarming motors` 26.27–27.02 s, median 26.62 s, 0 over 34.5 s |
| `route_apron.txt` | `route_apron.py EV poses10.npz` | S3: route to the mast at `R_COMM` 50, 93.31 % of airborne time; apron: 0 climbs overlapping a descent (the first apron line's 60 s window is too wide, as in B09's review) |

**S5's worst sample, traced** (project code: the schedule rebuilt with `flown_schedule`, as `tools/uavsim_split_check.py`):

| File | Command | What it gives |
|---|---|---|
| `s5_trace.py`, `s5_trace.txt` | `python eval_results/b10_review_20261119/s5_trace.py A EV M P CJ` (from the repo root) | drones 8, 9, 10, 16 every 0.5 s from mission time 505 to 560 s: phase, slot `q`, distance from the scheduled point, the 9–10 and 8–9 distances flown and scheduled; every safety-layer record in that window |

What `s5_trace.txt` shows: drone 9 leaves its scheduled point from mission time 517.5 s (0.22 m) to 521.0 s (10.34 m at
the 0.5 s grid; the split check's 10.27 m is at 520.8 s), back under 1 m at 528 s. **Drone 9 has no safety-layer record
in the whole window.** Drone 10's five records (518.5–519.5 s, `dv` up to 0.71 m/s) leave drone 10 itself within 0.12 m of
its point. Then drone 10 leaves its point in the same way, 5.98–9.01 m at 525.0–527.0 s, also with no record of its own.
Both excursions happen on the slide from slot 7 to 8 at the sweep's end, while the scheduled 9–10 distance drops from
40.0 to 32.9 m and back in about 6 s (the arm straightening). B10's guess 2 (drone 9 pushed by the layer) is not what
the log shows. Cause not found: the excursion looks like ArduCopter lagging a scheduled path that turns sharply, not
the safety layer.

S7's counts recomputed straight from `EV`'s `mission_end`: 49 records, 40 acting (the twin's rule), as B10 states.
