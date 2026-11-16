# W1.5 — ArUco decode rate on real frames, by height, speed and position in the image (2026-11-16)

Plan step 05 W1.5, docs/10 §8. One drone in the organisers' simulator (headless, their default
software rendering), our camera feed and decoder (`cdawn/backends/uavsim/camera.py`,
`detect.py`; OpenCV 5.0.0 `ArucoDetector`, default detector parameters), flown by
`tools/uavsim_decode_rate.py`; table by `tools/uavsim_decode_table.py`.

Method, fair play kept (S17): the drone searches lanes until it decodes a manifest marker, hovers
over **its own estimate** of it and averages the estimates, then flies straight north–south passes
over that estimate (or hovers on it). Each frame, the estimate is projected into the image with
the pose and yaw at the frame's time; a frame counts when the projected 3 m plate lies wholly
inside the image. Truth is used only after `uavsim down`, to check the estimate.

## Run 1 — straight over the marker, 15–35 m, 0–10 m/s (`run1/`)

Run log `cdawn_20261116T090750Z`, layout seed 333117377, archive sha256
`b36effe4db6242a74731bdcb74d9edf2b874c0fa19fe5a8f60fa8dab0654a887` (not committed, 07 D53).
Marker 0; our estimate (156 decodes averaged) **0.139 m** from the true plate. 34 of 40 planned
passes before the flight limit; 2946 in-view frames. Airborne 1182 s (limit 1200 s); landed
0.19 m from its start, on its pad.

| Height | Plate in the image | Per-frame decode rate, real (all speeds) | Twin's per-frame p | Passes with ≥ 1 decode |
|---|---|---|---|---|
| 15 m | 41 px | **92–99 %** | 0.967 | 8 / 8 |
| 20 m | 31 px | **59–68 %** | 0.967 | 8 / 8 |
| 25 m | 25 px | **2–8 %** | 0.967 | 8 / 8 |
| 30 m | 21 px | **0 %** (0 of 687 frames) | 0.967 | 0 / 6 |
| 35 m | 18 px | **4–6 %** | 0.400 | 4 / 4 |

Full table, per speed: `run1/decode_table.md`. Findings:

- **Height decides; speed does not.** Within a height, 0, 3, 6 and 10 m/s give the same rate to
  within a few points: the simulated camera has no motion blur. Speed only reduces the number of
  frames per pass (69 → 26 at 15 m).
- **The twin is far too optimistic between 20 and 30 m.** Its decode curve (`DecodeModel`, fitted
  to the organisers' still-camera table S15: 30/30 at 15–30 m) gives 0.967 per frame up to 30 m;
  our detector on real frames gives 0.63 at 20 m, 0.05 at 25 m and 0 at 30 m. The organisers'
  table was measured "with parameters tuned for small markers" (MAN §6); ours uses OpenCV's
  defaults. Tuning the detector may move these numbers: not tried.
- **Non-monotone at 30–35 m** (0 % at 30 m, 5 % at 35 m), like the organisers' own table (25 m:
  26/30, 30 m: 30/30). Probably pixel-grid aliasing of the 6-cell marker; not investigated.
- **Off-centre is worse along the track.** By distance from the image centre (fraction of the
  half-diagonal): at 15 m 99 % / 97 % / 52 % (centre / middle / outer); at 20 m 66 % / 63 % / 48 %.
  Run 1's passes all crossed the image's centre column, so across-track (what sets lane spacing)
  is run 2.

## Run 2 — across-track offsets at 15, 18, 20 m (`run2/`)

**Interrupted.** Heights 15, 18, 20 m; hover and 6 m/s; pass lines 0, 7, 14, 21, 28 m east of the
marker. The run started (run log `cdawn_20261116T093125Z`), but the team's Mac slept and came back
on a network outside the campus, which dropped the SSH session that was running the tool. Passes
finished before that are written to `passes.jsonl` on the simulator machine; they are not yet
recovered, and the drone was left without commands (ArduCopter holds position). To do: recover
or re-fly, then fill this section. Until then, **across-track decode rate is not measured**.

## What this means (for the reviewer; nothing in the code or twin was changed)

- **Search height.** The twin plans at `policy.search_agl_m` 20 m. At 20 m a pass still sees a
  marker (many frames per pass), but each frame decodes 63 % of the time; at 25 m and above the
  camera is nearly blind. The W2.1 finding that transit layers sit at 66–90 m is worse than it
  looked: nothing above about 25 m reads markers with this detector.
- **The twin's decode model should be re-fitted** from `run1/frames.jsonl` (per-frame outcomes
  with plate pixels and image position) before W3.3 is judged. That changes the B01 baseline, so it
  is the reviewer's call (05 W1.5 says "re-fit `sensors.rgb.decode_calibration`").
- **Detector tuning** (`ArucoDecoder(params=…)`: e.g. `minMarkerPerimeterRate`,
  `adaptiveThreshWinSize*`, corner refinement) is a cheap experiment that could lift 20–25 m.
