# B06 step 4 (W7.3): compliance lights, twin (2026-11-19)

Five lights under the map, each with its live number (`cdawn/server/compliance.py`): every hop ≤ `R_COMM`, separation
≥ `R_SAFE`, longest sortie ≤ `T_MAX_BATTERY`, inside the geofence, last report inside the deadline. In the twin the
numbers are `metrics.py`'s `LiveMetrics` counters (a sortie still flying counts with its time so far); in `uavsim` they
come from the runner's log and say "our telemetry".

- **Green for a whole undisturbed run, numbers = metrics.py** (`lights_gate.py`; `uavsim_forest_500`, conveyor, seed 3):
  `lights_gate_r50.json` (fleet 20, `R_COMM` 50, 102 samples every 30 s) and `lights_gate_r100.json` (fleet 19, `R_COMM`
  100, 101 samples): no red sample; at the end closest pair 25.0 m, 0 separation violations, 0 fence exits, longest
  sortie 1174.6 s, 10 reports with image inside 10 s, each equal to `LiveMetrics` run afterwards on the run's
  `events.jsonl` and `judge.jsonl`.
- **Red in a run built to break each rule:** `tests/test_server_uavsim.py::test_each_compliance_light_turns_red_in_a_log_built_to_break_it`
  (a hand-written runner log: a 150 m hop at `R_COMM` 100, two drones 10 m apart, a 690 s sortie on a 600 s limit, a
  drone outside the fence, an image 12 s late; and the same log within every rule, all green). No hard constraint was
  broken in the autonomy to show it.
- Found and fixed on the way: the first gate runs had one red hop sample each (50.14 m at 50, 100.11 m at 100) because
  the light measured links the radio had joined between positions sampled after the drones moved; the twin's light
  now uses the radio's own link distance (`Edge.d`), and B05 is asked to log it for `uavsim` (B06 Progress).
- From the Docker image: all five green with live numbers at T+07:06 (`docker_lights_narrow_before_fix.jpg`, an 800 px
  window where they stacked over the camera bar); after the layout fix (`source_lights_narrow_after_fix.jpg`, from
  source, the same static files).

> **2026-12-02 (07 D273):** the console screenshots this file names were removed from the repository (an old design of the page); the logs and text records stay. To see one: `git show 42ac437:<its path>`.
