# Review of brief B09 (2026-11-18): flight 3 recomputed from the raw pose log, and B10's gates checked

Brief [B09](../../docs/briefs/B09_second_conveyor_flight_in_uavsim.md), `## Review`; the next brief
[B10](../../docs/briefs/B10_split_chain_flight_in_uavsim.md); 07 D137. Reviewer, on the Mac (macOS arm64, `.venv`).

**Flight 3 (`uavsim`), recomputed with the reviewer's own scripts.** No project code is used. `decode.py` reads the
`/uavsim/poses` CDR messages straight from the rosbag's SQLite file, and the scripts apply `uavsim/review.py`'s
definitions (airborne = more than 1 m above the vehicle's own lowest point; 3D distance at every sample). `A` = the
archive `../uavsim_runs/cdawn_20261118T041357Z.tar.gz` (SHA-256 `fd1c7c81…b23fb10a`, checked, and its `SHA256SUMS`
checked), extracted to a scratch folder `X`. `EV` = `eval_results/uavsim_conveyor2_20261118/flight3/events.jsonl.gz`.
Run with `python -I`.

| File | Command | What |
|---|---|---|
| `decode.txt` | `decode.py X/…/bag/bag_0.db3 poses.npz` | samples, vehicles, time span, missing poses |
| `recompute.txt` | `recompute.py poses.npz sorties.npy` | sample spacing; every sortie and the longest five; the closest airborne pairs; home; poses against the fence box |
| `landings.txt` | `landings.py EV poses.npz` | per landing: the runner's logged scheduled descent start → ArduPilot's `Disarming motors` status text, and → touchdown in the poses, against 34.5 s |
| `route_apron.txt` | `route_apron.py EV poses.npz` | route to the mast at `R_COMM` 50 over all vehicles; disarm → arming from pads within 25 m; climbs overlapping a descent. The first apron line uses a window that is too wide (60 s before the disarm) and is superseded by the last two lines |

**B10's gates, by arithmetic** (the analyser, not a flight), run from a checkout (`git archive`) of each commit:

| File | Command | What |
|---|---|---|
| `gate_check_b10_3c9499f.txt` | `gate_check_b10.py eval_results/uavsim_conveyor2_20261118/b09_flight3_20261118T041357Z_manifest.json 19 20` on `3c9499f` | the split chain at 50 with flight 3's manifest cut to 19 and 20 drones: slots, fleet, sweep, closest slots, hops, sortie, fence, x-reach, last landing |
| `gate_check_b10_487ddea.txt` | the same on `487ddea` (attributes the split chain added read with `getattr`) | flight 3's plan, for comparison |
| `reach_3c9499f.txt` | `reach.py <manifest>` on `3c9499f` | for each site flight 3 missed: the split chain's search slots at that plate's sweep row |
