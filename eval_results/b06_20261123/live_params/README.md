# Live parameter sliders changed mid-flight (twin), 2026-11-23

Code `c71adfa` (before 07 D215), macOS arm64, twin only. The console's run: `uavsim_forest_500`, conveyor, the
console's fleet (`console_run`: 20 drones at `R_COMM` 50, 19 at 100), seed 1 unless stated. One parameter changed at
mission time 500 s, flown to 1500 s. `probe.py <name> <value> <t_end> [r_comm] [seed]`; `run_all.sh`, `run_rsafe.sh`.

`min_airborne_sep_after_m`: closest pair of airborne drones (3D, the twin's `_airborne`) after the change.
`overtime`: `sortie_overtime` truth events (a sortie longer than the `T_MAX_BATTERY` in force).

## sliders_midflight.jsonl (one run per row)

| change at 500 s | closest pair after (m) | reports to the GCS after | overtime sorties | line |
|---|---|---|---|---|
| none | 25.0 | 5 | 0 | — |
| BER 1e-3 / 1 | 25.0 / 25.0 | 5 / 0 | 0 / 0 | — |
| packet loss 30 % / 100 % | 25.0 / 25.0 | 5 / 0 | 0 / 0 | — |
| `R_COMM` 10 / 30 / 100 | 25.0 | 5 / 5 / 5 | 0 | kept (D206/D207) |
| `R_SAFE` 5 | 25.0 | 5 | 0 | kept |
| `R_SAFE` 25 / 30 / 40 | **25.0 (below 30 and 40)** | 5 | 0 | announced |
| `T_MAX` 15 / 10 | 25.0 | 5 / 2 | 0 / 0 | longest sortie ending after: 13.1 / 9.6 min |
| `T_MAX` 5 | 25.0 | 1 | **11** | drones already up longer than 5 min |

## rsafe_sweep.jsonl

`R_SAFE` raised live to 22, 23, 24, 25 m at `R_COMM` 50 and 100, seeds 1-3 (24 runs): closest pair after the change
25.0 m in every run, 0 overtime sorties. The line keeps the spacing it was built with (20 + 5 m buffer) to its end.

→ 07 D215: the live `R_SAFE` slider stops at the largest whole metre strictly below that spacing (24 m); the
`T_MAX_BATTERY` slider starts at 10 min.
