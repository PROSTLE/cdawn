# Review of brief B08, 2026-11-17: the reviewer's own checks

Evidence for the `## Review` section of `docs/briefs/B08_first_conveyor_flight_in_uavsim.md`
(07 D105, D106). Simulator: **`uavsim`** (the organisers'), one flight, archive
`../uavsim_runs/cdawn_20261117T033206Z.tar.gz`, SHA-256 `f828ba38…8cf6` (matches the worker's).
The two sizing files are analyser arithmetic, not flights.

| File | What it is | How it was made |
|---|---|---|
| `pairs_sorties.txt` | Closest airborne pair, sorties, longest sortie, end offsets, from the raw `bag_0.db3` | `python recompute_pairs_sorties.py <bag_0.db3>`: its own CDR reader, no project code |
| `route_overshoot.txt` | Route to the mast with and without relaying through drones on pads; each take-off's overshoot of the waiting point | `python recompute_route_overshoot.py <bag_0.db3> <events.jsonl.gz>` |
| `arrival_speed.txt` | Each take-off's speed 20, 10 and 5 m before the waiting point | `python recompute_arrival_speed.py <bag_0.db3> <events.jsonl.gz>` |
| `apron_sizing.txt` | The line the analyser gives for take-off 19 / 26 / 30 s and landing 45 / 34 s at `R_COMM` 50, 75, 100 | `python eval_results/b08_review_20261117/apron_sizing.py` |
| `next_flight_sizing.txt` | Which fleets and battery limits give a line that can be timed (for brief B09) | `python eval_results/b08_review_20261117/next_flight_sizing.py` |

`<bag_0.db3>` is `bag/bag_0.db3` inside the unpacked archive; `<events.jsonl.gz>` is
`eval_results/uavsim_conveyor_20261117/flight/events.jsonl.gz`. The waiting point (-309, 10), slot 1
(-285, 0), the mast (-365, 0, 10) and the clock origin (18.789 s, pose log 0.12 s behind) are this
flight's values, typed into the two overshoot scripts from `gate_encounter.txt` and
`conveyor_check.json`: they are analysis of one archive, not code that flies.

Also re-run and identical to the committed outputs: `tools/uavsim_bag_check.py` and
`tools/uavsim_conveyor_check.py` with the commands in the brief; `python -m pytest -q` 202 passed,
1 skipped.
