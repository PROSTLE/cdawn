# 05 · Build phases

Status legend: ☐ not started · ◐ in progress · ☑ done (only when its gate in
[06](06_VERIFICATION_CHECKLIST.md) passes) · ⊘ dropped (reason in 07).

Calendar: plan written 2026-11-08 → report due 2026-12-02 (S39). Gates are exit criteria, not dates.

## Repository layout (as built)

```
cdawn/
  config/      loader (extends, strict keys), params.yaml + LiveParams, manifest parser, geometry
  twin/        world (terrain, forest, canopy optics, sites), sensors, sim (truth physics), recorder, roles
  models/      energy (rotor power, battery), detection (decode fit, thermal AOS SNR)
  comms/       link (SNR, BER, PER), network (ETX routing, ARQ, store-and-forward)
  autonomy/    observations, maps (canopy, PHD belief), sensing, market, relay, energy, safety, agent, gcs, tasks
  eval/        metrics (log-only), batch, tune (CEM)
  server/      app (FastAPI + WS), sitrep
scenarios/     forest_1km.yaml, uavsim_forest_500.yaml, params.yaml, eval_profiles.yaml
web/           index.html, style.css, app.js (panels, messages, interaction),
               scene/ core.js (renderer, sky, sun + shadow map, shader patches, quality governor),
                      terrain.js (mesh, ground texture, contours, skirt, draped lines),
                      forest.js (tree geometry, instancing, near/far detail), aircraft.js (glyph, track, trail),
                      director.js (cinematic follow camera: shots, auto director),
               vendor/three (0.170.0, MIT)
tests/         71 tests incl. audit_rules + test_no_hardcode + test_fairplay + test_terrain_hold + test_delivery
tools/         check_upstream.py (+ upstream_pins.json), verify_all.py, verify_missions.py, diagnose_finds.py
```

## Phase 0 — Plan and ledger  ☑
- ☑ 0.1 Read every provided PDF, the screenshots, the email, the organiser repos.
- ☑ 0.2 Write 01–07 + README.
- ☑ 0.3 Ledger S1–S47 with grades; conflicts C1–C8.
- ☑ 0.4 `tools/check_upstream.py` (15 pinned items, "no drift" on 2026-11-08).

## Phase 1 — Configuration and world twin  ☑
- ☑ 1.1 `cdawn/config` (strict, `extends:`, ConfigError names key + file).
- ☑ 1.2 Scenarios `forest_1km`, `uavsim_forest_500`, `params.yaml`, `eval_profiles.yaml`.
- ☑ 1.3 World: fBm terrain with ridges (80 m relief in 1 km, mean slope ≈ 15 %, 07 D20; was 40 m of smooth domes), 28 000 trees with truncated-Weibull heights (6–40 m), allometric crowns, clearings, Beer–Lambert rasters, sites per S12/S14.
- ☑ 1.4 Tests (test_config, test_world).

## Phase 2 — Physics models  ☑
- ☑ 2.1 Ray transmittance through crowns.  ☑ 2.2 Decode (logistic+lapse, MLE on S15), thermal AOS SNR, LiDAR CHM + structure.
- ☑ 2.3 Comms (link, PER, ETX, ARQ, store-and-forward).  ☑ 2.4 Energy (Zeng 2019, normalised to T_MAX).  ☑ 2.5 Kinematics + wind.
- Note: decode criterion revised (07 D7).

## Phase 3 — Autonomy  ◐  (works end to end; residuals listed in 06 §D)

*2026-11-14:* traffic avoidance rebuilt (sampled RVO, radio-horizon speed, landing right of way, free
delivery slots; 07 D36–D40). 100-run disturbance batch: 0 collisions, 0 flat, 0 geofence; 14 separation
violations (was 65). The residual list in 3.7 below predates this and is kept for history.
- ☑ 3.1 PHD belief with births, occlusion-aware negative updates.
- ☑ 3.2 Market: joint tethered/untethered greedy (value per drone), Hungarian assignment, hysteresis, commitment.
- ☑ 3.3 Relay spine + hot-swap handover + feasibility analyser.
- ☑ 3.4 Safety layer (token-only setpoints, CPA with geometry-aware vertical split, fence box, layers, apron mutex + decentralised fallback).
- ☑ 3.5 Health: predicted-connectivity lost detection, windowed battery CUSUM.
- ☑ 3.6 Agent FSM; queue-aware return energy along the real path home; MULE; emergency landing.
- ☑ 3.8 Apron airspace and hill terrain (07 D21–D25): hold height in radio range of the mast, canopy prior only inside the search area, out-of-grid window fix, return energy on hills, right of way on final descent, climb first then go. Evidence: `eval_results/verify_20261112` (10 runs: 0 collisions, 0 out of charge, 0 geofence exits, 1 separation violation).
- ◐ 3.7 Residuals: separation dips (one violation in the 10-run check, 17.95 m at R_COMM 100 in the 500 m world), relay churn, GCS-confirm time on false cues. **The 1 km world is weak:** 0–5 of 10 sites at R_COMM 50 and 5–6 of 10 at 100, with at most 2 reports inside the 10 s deadline (3 seeds each). The analyser flags whole-area tethered search as infeasible there; search runs as short untethered sorties that fly back to deliver. Traced on seed 2 at R_COMM 50 (`eval_results/verify_20261112/diag_1km_seed2_rcomm50.txt`, `tools/diagnose_finds.py`), three causes, none fixed yet:
  1. **Search height.** Over unmeasured forest drones fly at prior canopy + clearance, 51–68 m above ground. The plate decode cliff is at 30–35 m (S15), so a plate in the open is not decoded from there (an open wreckage was passed 25 times); finds depend on thermal/LiDAR cues and confirm descents.
  2. **Delivery.** Three thermal detections were made and none reached the GCS. Drones with sysid ≥ 6 hold on the second ring, 73.5 m from the mast, outside R_COMM 50, and queued packets expire after `comms.ttl_s`.
  3. **Coverage.** 16 % of the canopy was measured in 40 min and 6 of 10 sites were never overflown within 30 m.

## Phase 4 — Console  ◐
- ☑ 4.1 Server (thread + WS, commands, truth gated by judge view).  ☑ 4.2 Three.js scene.  ☑ 4.3 Control panel (all S25 controls).  ☑ 4.4 Panels, SITREP (deterministic; LLM hook off).
- ☑ 4.5 Visual check in a browser (2026-11-12): console rebuilt (07 D26); launch, selection, top-down, judge view, layers and a live mission checked, no console errors.
- ◐ 4.6 FPS (B4.6): one frame of the 1 km overview (1.8 M triangles, 68 draw calls) rendered and finished in 2.6 ms on an RTX 3050 Laptop GPU at 1228×774. A sustained frame rate was not measured: the embedded browser pane throttles animation. The console prints its own measured fps and frame time on screen (bottom right).

## Phase 5 — Evaluation and tuning  ◐
- ☑ 5.1 Metrics from logs; batch runner; profiles.  ☑ 5.2 Disturbance batches, both worlds, 5 profiles × 5 seeds × R_COMM 50/100 (2026-11-14, 06 §D; `tools/compare_batches.py`).
- ◐ 5.3 CEM tuner implemented; not yet run to completion.  ☑ 1 km batch (2026-11-14).  ☐ Fleet-size sweep (G8).

## Phase 6 — uavsim backend (requires Ubuntu/Docker)  ☐
- 6.1 MAVLink per drone from manifest; GUIDED, takeoff, velocity setpoints from SafeSetpoint, gimbal nadir, land at own pad; never RTL.
- 6.2 ROS 2 camera ingest + ArUco + two-estimate geolocation (BM S4–S6) replacing twin sensors.
- 6.3 Comms overlay on the real fleet (same `cdawn/comms`).  6.4 Docker packaging; portability drill.

## Phase 7 — Report and hand-in  ☐
- 7.1 Figures and §10 table from `eval_results/`.  7.2 Demo video (console + a recovery).  7.3 Reproducibility + checklist.
