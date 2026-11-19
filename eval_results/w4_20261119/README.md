# B04 step 7, the final batch (2026-11-19, twin, macOS arm64)

Varied seeds 1-5 × the eleven profiles + `drop_rot900`, `drop_rot1200` × `R_COMM` 50 and 100 = 130 flights, fleet
`fleet_needed` + 1 (`SPARES=1`, 07 D144), on `50744d4` (autonomy = `origin/main` `e65d962`; B05's commit there changes
only the `uavsim` backend). `bash eval_results/w4_20261119/fly_final.sh runs/w4_final 8` from a worktree of the commit.

| File | What |
|---|---|
| `table.md` | `final_table.py runs/w4_final`: per profile and range over the five seeds, and the asserted gate: **PASS** |
| `flights.md` | `eval_results/b04_worker1_20261118/check_table.py runs/w4_final`: every flight, D121 recovery per loss with its slot |
| `flight_results/*.json` | each flight's result (`fly_gate.py`), metrics included |
| `sortie_duration_landed_out.txt` | `sortie_duration_landed_out.py runs/w4_final/logs`: **0 sorties over the limit**, longest 19.59 min, 46 tolerated (the limit fell while airborne) |
| `sortie_duration_tool.txt` | `tools/sortie_duration.py` as it is: 113 "over the limit", all drones set down on open ground (07 D142, D145) that the tool does not know as a ground state (`LANDED_OUT`); a follow-up for the tool's owner |

Against B02's gate batch (`w33f6_20261118/`, 9a769af, analyser's fleet): `baseline` at 100 98.0 % and 10 of 10 inside
10 s (then 98.0 %, 10 of 10), at 50 93.3 % and 10 of 10 (then 93.4 %, 9.7). The first batch on these profiles was cut off
at 69 flights by a session restart and flown again in full; its results were lost with the scratch folder.
