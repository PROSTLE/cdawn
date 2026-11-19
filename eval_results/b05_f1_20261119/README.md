# B04 review F1, fixed by B05 (07 D164): a sweep turn no drone hears late

Twin only. `fly_f1.py` flies one case (`emergency`, `combined`, `linkmark`: a relay lost 5-60 s before the mark), at
`R_COMM` 50 or 100, varied seed 1-5, fleet `fleet_needed` + 1, regions and times drawn from the seed alone.
`fly_gate.sh <tree> <out>` flies all 30 from a tree's own copy of the driver; `analyse_f1.py <after> <before>` reads them.

- `after/`, `before/`: the 30 result files on the fixed code and on `f1ba3f1` (logs not kept; each flight replays from its
  commit and seed, 07 D39). Scratch paths are written `<scratch>/`.
- `gate_table.txt`: the table, per flight: the turn's outcome, late hearings, emergency response, hard-constraint events,
  every drone home, closest pair, which drones a turn waited for.
- `check_set/`: B02's check set before and after, 17 of 17 identical.
- `verify_all.txt`: the full suite on the fixed code.
