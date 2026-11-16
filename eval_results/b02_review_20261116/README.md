# Review of brief B02 Part 1 — two checks (2026-11-16, macOS arm64, `.venv`)

Written by the reviewing session. Review text: `docs/briefs/B02_calibrated_twin_and_conveyor_line.md`,
"Review". Neither script changes project code.

| File | What it is |
|---|---|
| `deadtime_fit.py`, `deadtime_fit.txt` | W1.2 velocity log (`../uavsim_w12_20261116/link.jsonl`) fitted as one continuous record with a command dead time. Best fit with 0.50 s: sum of squares 19.7; best with none: 37.5; the adopted values (τ 0.826 s, 1.881 m/s², no dead time): 47.8. Fitted leg by leg, as `tools/twin_calibration.py` does, the same dead time looks worse (67–76 against 68.1), because a leg's first ticks still answer the previous leg's command |
| `deadtime_landing.py`, `deadtime_landing.txt` | The twin's lone landing (`tools/twin_calibration.py::twin_lone_landing`, `…_as_flown`, measured hand-off on) with the setpoints reaching the integrator 0, 2, 3 or 4 ticks late (patched from outside). With 0.6 s on the adopted airframe the W2.1 agent configuration lands in **56.0 s** on every seed (measured 57.2 and 60.7 s); today's agent in 41.6 s. 0.4 s gives 38.0 s and 0.8 s gives 78.6 s: the time is steep in the dead time |

Both are checks of a mechanism, not a calibration: the dead time is not yet a scenario value, and the
twin's 0.2 s tick allows only 0.4, 0.6, 0.8 s here.
