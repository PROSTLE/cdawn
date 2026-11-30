# Final twin batch on the geofence-fixed code `91f002d` (2026-11-30/12-01): T1 + T2 of SUBMISSION_PLAN §4

**Twin only**: our simulator on the Mac, never `uavsim`. Every number in `table_s10.md`, `table_s7.md`,
`table_fence.md` and `robustness.*` is made by `summarise.py` from the records in `rec_1km/` and `fence_1km/`.
These replace `eval_results/final_20261129/` (flown on `81beeb5`, before the organisers' geofence) for the report's
§10, §7 and §7.3 tables. 1 km forest only (03 S73).

## Set-up

- **Code:** `git archive 91f002d cdawn scenarios tools` (each record's `provenance.code_version` is `91f002df…`). One
  local change, as the earlier batch: `scenarios/forest_1km.yaml` `mission.duration_s` 2400 → **3500** (the line's end
  runs to about 3450 s; 2400 s hid Q4's breach, 07 D262). Every other file under `cdawn/` is byte-identical to
  `91f002d`.
- **Design and seeds:** as `final_20261129`: `policy.mode conveyor`, fleet 24, seeds 1–10 varied (`--vary`), R_COMM 50
  and 100 m, R_SAFE 20 m, T_MAX_BATTERY 20 min, the same harness `fly15.py` and design cache. Profiles
  (`scenarios/eval_profiles.yaml`): baseline, fail1, fail2, fail3, gcs_outage, ber_1e-4, emergency, combined.
  160 flights.
- **Geofence:** every flight ran under `eval_results/geofence_20261130/fence_watch.py`, which judges every pose of every
  drone against the organisers' geofence (03 S72: forest x, y in [−500, 500]; corridor x in [−600, −500], full
  width; apron x in [−630, −600], y in [−21, 21]) with 0 m tolerance. One `fence_*.json` per flight in `fence_1km/`.
- **Command:** `bash run.sh 4` (`harness/run.sh`) in `final_twin_91f_20261130/`, a folder beside the repository on the
  Mac, started 30 Nov evening. At about 00:13 IST on 1 Dec an outside SIGTERM stopped the batch with 152 of 160 done
  (the R_COMM 100 seed 10 flights left; `harness/run.out` shows the `Terminated` line). Restarted at 03:46 IST with the
  same command, which skips finished flights; done 04:03 IST. 0 errors (`err.log` empty), 0 records without metrics.
- **Repeatability check:** the emergency-dispatch session flew `conveyor_emergency_r100_s10` and
  `conveyor_combined_r100_s10` on the same `91f002d` tree while this batch was stopped
  (`eval_results/emergency_dispatch_20261201/records/91f002d_s10/`). Both equal this batch's records in every
  `metrics` key and in `schedule_flown`.
- Flight logs were deleted after each record was written (disk), so the records are the evidence.

## Results (twin, 160 flights)

- **Sites:** 10 of 10 plate sites in every flight, both R_COMM values, every profile.
- **Hard constraints:** 0 collisions, 0 separation violations, 0 geofence exits, 0 flat batteries, 0 sorties over
  T_MAX. Longest sortie 1174.8 s against 1200 s.
- **Geofence, every pose:** 0 drones outside in 160 flights (`table_fence.md`).
- **Closest pair:** 20.74 m at the lowest (R_COMM 50, fail3), against R_SAFE 20 m; at or above 21.89 m in every
  other cell.
- **Reports inside 10 s (mean):** 7.40 at R_COMM 100, 5.60 at R_COMM 50, undisturbed.
- **Emergency region (300, 300) at 900 s:** first covered 546 s after the mark at R_COMM 100 and 1829 s at R_COMM 50
  (`table_s7.md`). This is what the emergency dispatch (07 D264, `35b0e74`) shortens; see
  `eval_results/emergency_dispatch_20261201/`.

## Files

| File | What |
|---|---|
| `table_s10.md` | template §10: per R_COMM, baseline and each disturbance, mean ± std over seeds |
| `table_s7.md` | template §7: one row per disturbance: detection, response, recovery, mission impact against baseline on the same seeds |
| `table_fence.md` | the organisers' geofence, every pose: drones outside, drone-seconds outside, deepest, closest pair |
| `robustness.csv`, `robustness.png` | template §7.3: sites found, reports inside 10 s and route to the mast against 0–3 failures |
| `summarise.py` | makes all of them: `python3 summarise.py` (needs matplotlib for the PNG only). Copied from `final_20261129/summarise.py`; changes: 1 km only, and `table_fence.md` |
| `rec_1km/` | one record per flight: `conveyor_<profile>_r<R_COMM>_s<seed>.json` |
| `fence_1km/` | `fence_watch.py`'s verdict per flight: `fence_conveyor_<profile>_r<R_COMM>_s<seed>.json` |
| `harness/` | `run.sh` and its output `run.out` |
