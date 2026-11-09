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
web/           index.html, style.css, app.js, vendor/three (0.170.0, MIT)
tests/         51 tests incl. audit_rules + test_no_hardcode + test_fairplay
tools/         check_upstream.py (+ upstream_pins.json), verify_all.py
```

## Phase 0 — Plan and ledger  ☑
- ☑ 0.1 Read every provided PDF, the screenshots, the email, the organiser repos.
- ☑ 0.2 Write 01–07 + README.
- ☑ 0.3 Ledger S1–S47 with grades; conflicts C1–C8.
- ☑ 0.4 `tools/check_upstream.py` (15 pinned items, "no drift" on 2026-11-08).

## Phase 1 — Configuration and world twin  ☑
- ☑ 1.1 `cdawn/config` (strict, `extends:`, ConfigError names key + file).
- ☑ 1.2 Scenarios `forest_1km`, `uavsim_forest_500`, `params.yaml`, `eval_profiles.yaml`.
- ☑ 1.3 World: fBm terrain (40 m relief in 1 km), 28 000 trees with truncated-Weibull heights (6–40 m), allometric crowns, clearings, Beer–Lambert rasters, sites per S12/S14.
- ☑ 1.4 Tests (test_config, test_world).

## Phase 2 — Physics models  ☑
- ☑ 2.1 Ray transmittance through crowns.  ☑ 2.2 Decode (logistic+lapse, MLE on S15), thermal AOS SNR, LiDAR CHM + structure.
- ☑ 2.3 Comms (link, PER, ETX, ARQ, store-and-forward).  ☑ 2.4 Energy (Zeng 2019, normalised to T_MAX).  ☑ 2.5 Kinematics + wind.
- Note: decode criterion revised (07 D7).

## Phase 3 — Autonomy  ◐  (works end to end; residuals listed in 06 §D)
- ☑ 3.1 PHD belief with births, occlusion-aware negative updates.
- ☑ 3.2 Market: joint tethered/untethered greedy (value per drone), Hungarian assignment, hysteresis, commitment.
- ☑ 3.3 Relay spine + hot-swap handover + feasibility analyser.
- ☑ 3.4 Safety layer (token-only setpoints, CPA with geometry-aware vertical split, fence box, layers, apron mutex + decentralised fallback).
- ☑ 3.5 Health: predicted-connectivity lost detection, windowed battery CUSUM.
- ☑ 3.6 Agent FSM; queue-aware return energy along the real path home; MULE; emergency landing.
- ◐ 3.7 Residuals: marginal separation dips at R_COMM 50 (≈19.5 m), relay churn, GCS-confirm time on false cues, 1 km world finds 6/10 in early runs.

## Phase 4 — Console  ◐
- ☑ 4.1 Server (thread + WS, commands, truth gated by judge view).  ☑ 4.2 Three.js scene.  ☑ 4.3 Control panel (all S25 controls).  ☑ 4.4 Panels, SITREP (deterministic; LLM hook off).
- ☐ 4.5 Visual check in a browser and FPS measurement (B4.6) — not possible from the build session (no browser tool).

## Phase 5 — Evaluation and tuning  ◐
- ☑ 5.1 Metrics from logs; batch runner; profiles.  ◐ 5.2 First batch (500 m, 4 seeds × 5 profiles × 2 R_COMM).
- ◐ 5.3 CEM tuner implemented; not yet run to completion.  ☐ 1 km batch; fleet-size sweep (G8).

## Phase 6 — uavsim backend (requires Ubuntu/Docker)  ☐
- 6.1 MAVLink per drone from manifest; GUIDED, takeoff, velocity setpoints from SafeSetpoint, gimbal nadir, land at own pad; never RTL.
- 6.2 ROS 2 camera ingest + ArUco + two-estimate geolocation (BM S4–S6) replacing twin sensors.
- 6.3 Comms overlay on the real fleet (same `cdawn/comms`).  6.4 Docker packaging; portability drill.

## Phase 7 — Report and hand-in  ☐
- 7.1 Figures and §10 table from `eval_results/`.  7.2 Demo video (console + a recovery).  7.3 Reproducibility + checklist.
