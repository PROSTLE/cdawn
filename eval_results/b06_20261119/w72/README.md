# B06 step 3 (W7.2): event banner and recovery timer, twin (2026-11-19)

Gate: switch a drone off in the twin; the banner names it, then "recovered in N s", where N is the number
`cdawn/eval/metrics.py` gives for the same run's log. The console sends `LiveMetrics.conveyor_losses()` (07 D121) as it
is; the browser only words it.

- `banner_gate.py`: a console run (`uavsim_forest_500`, conveyor, fleet 20 = analyser + 1, `R_COMM` 50, seed 3), one
  Switch off at mission time 700 s of a drone on station, flown until every drone is home; the banner's figure at the
  end against `metrics.from_logs` on the run's `events.jsonl`.
  - `banner_gate_link.json`: `uav_13`, link slot → **recovered in 625.2 s**, banner = metrics.py (`equal: true`).
  - `banner_gate_search.json`: `uav_4`, search slot → **never** (the line stayed short until its end), banner =
    metrics.py (`equal: true`).
  - `timeline` in each: what the banner had every 60 s. Live, 07 D121 returns 0 while no period-long window since the
    loss has had an empty slot (for the search loss until about 1020 s: the hole opens when the lost drone's turn comes
    round), so the banner shows a 0 as "no slot empty since the loss, so far" until the line has ended, and a positive
    figure as "recovered in N s, provisional until the line ends".
- `docker_banner_recovered.jpg`: the same case from the Docker image (`cdawn:b06`, `scripts/run.sh console`), "Switch
  off a link relay" at 701.0 s → `uav_13`, banner "recovered in 625.2 s" at T+29:05.

Twin only. A loss in `uavsim` gets the same banner from the runner's log (the console feeds the same `LiveMetrics`).

> **2026-12-02 (07 D273):** the console screenshots this file names were removed from the repository (an old design of the page); the logs and text records stay. To see one: `git show 42ac437:<its path>`.
