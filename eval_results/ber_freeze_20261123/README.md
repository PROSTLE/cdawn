# Console freeze after a bit-error rate of 1 (twin, 2026-11-23)

**Case.** `uavsim_forest_500`, seed 200863319, fleet 20, conveyor, `R_COMM` 50, `R_SAFE` 20, `T_MAX_BATTERY` 20 min;
the panel's bit-error slider at 1 from 421.0 s to 624.8 s (taken from the console run that froze).

**Before** (`main` at `b03d590`): the twin stops advancing at mission time 647 s. The GCS's bridge planner
(`gcs._conveyor_bridges`) looked for the drone's next launch turn with an open scan over `RosterView.turns`, which
never ends; a drone whose turns all fall after the line's last launch (`Schedule.last_entry`) had none, so the scan
ran forever. Seen in the console (server at 100 % CPU, log stopped at 646 s) and reproduced headless on `main`
with the stack in `gcs.py` line 1186 (`launches_on` inside that scan).

**Fix.** The same search through `Schedule.next_entry`, which stops at the line's last launch. It returns the same
turn whenever the old scan returned (no step after `last_entry` launches), and `None` where the old one hung.

**After** (`fly.py`, this commit's code): `after_fix.txt`. The full 2400 s, slowest step 2.18 s wall at 647 s;
0 collisions, 0 separation violations, 0 fence exits, 0 flat batteries, 0 overlong sorties (longest 1174.2 s);
9 of 10 sites; connectivity 0.8153. Drones with a route to the GCS: 1 of 15 airborne at 640 s, 5 of 16 at 900 s,
16 of 17 at 1000 s (the line rebuilds at the apron's launch rate after the blackout; not changed here).

Re-run from the repo root: `python eval_results/ber_freeze_20261123/fly.py runs/ber_freeze`.
