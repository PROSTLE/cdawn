# 02 · Goals, non-goals, and how every metric is computed

Status: **v2 · 2026-11-15** (v1 2026-11-08). A goal is met only when the matching check in
[06](06_VERIFICATION_CHECKLIST.md) passes on logged runs.

**Targets live in one place: [00 §2](00_STRATEGY.md)**, where each is tied to a scored criterion
`[S48]` and a package. The G-table below is the original goal list and stays valid as the list of
*what* we measure; where its target column and 00 §2 differ, 00 §2 wins (07 D45). Evaluate on the
organisers' world (`uavsim_forest_500`, RGB only after W3.1); the 1 km world is reported once as a
scalability section (00 §6).

## 1. Goals (in priority order)

| ID | Goal | Measured by | Target (set before building; revise only with a logged reason in 07) |
|---|---|---|---|
| G1 | Find every site that appears, as soon as possible after it appears | completion rate; mean and p95 spawn→detect | ≥ 9/10 on the 500 m preset, mean over ≥ 20 seeds; report the 1 km figure honestly whatever it is |
| G2 | Report every detection to the GCS with its image within the deadline | % of detections delivered ≤ `T_report` (10 s, S24); detect→GCS latency p50/p95 | ≥ 95 % at BER = 0; degradation curve vs BER published |
| G3 | Never violate a hard constraint | collisions; min airborne separation vs `R_SAFE`; geofence exits; drones out of charge; RTL commands issued | all exactly 0 (separation ≥ `R_SAFE`) on every evaluated run |
| G4 | Survive injected disturbances | recovery time per disturbance type; performance retained after 1, 2, 3 failures | recovery time published per type; no stall (mission continues) |
| G5 | Keep the network useful | PDR, connectivity availability, downtime, relay reallocations | published baseline vs disturbed, mean ± std |
| G6 | Run on the organisers' machine with their parameters | portability check: changed ports, fleet size, `params.yaml` values, area preset | passes with zero edits |
| G7 | Explain itself | console + log replay + SITREP, every number traceable to a log line | judge can click any number to its source event |
| G8 | Efficient fleet | score per drone; feasibility analyser output | fleet size chosen from measured score-vs-fleet curve, not intuition |

## 2. Non-goals (explicitly out of scope for Stage 2)

- Training a perception neural network on invented imagery (violates [03](03_SOURCE_OF_TRUTH.md) rule 1).
- High-fidelity aerodynamics in the twin; the uavsim backend provides real flight physics.
- ns-3 integration (allowed by QA Q26 but optional; our link model is self-contained and swappable).
- Hardware, business plan (QA Q47).
- The F1 learned prior (dropped, C8) and the F8 site-type classifier (id→type is fixed, S14, so the
  marker id already gives the type).

## 3. Priority weights

The template asks for a priority-weighted score (TPL §10) but the organisers have not published
weights. Weights live in `scenarios/*.yaml → scoring.priority`, default
`survivor 5, signal_fire 4, wreckage 3, tent 2, crate 1` (**grade A**, our triage judgement: life
first, then active hazard). Changing them is a config change; every run logs the weights it used.

Priority-weighted score (ours, documented in the report):

```
score = Σ_found  w_type · f(t_detect − t_spawn) · g(t_gcs − t_detect)  /  Σ_all  w_type
f(Δ) = exp(−Δ / τ_find)          τ_find from config (time-to-find decay)
g(Δ) = 1 if Δ ≤ T_report else scoring.late_credit (late but delivered; default 0.25, grade A); 0 if never delivered
type-only finds (no marker id) are multiplied by scoring.unconfirmed_credit (default 0.5, grade A)
```

## 4. Metric definitions (all computed by `cdawn/eval/metrics.py` from the JSONL log only)

| Metric (TPL §10) | Definition | Log events used |
|---|---|---|
| Completion rate | sites confirmed and delivered to GCS / sites that spawned before mission end | `site_spawned`*, `detection`, `gcs_rx` |
| Completion time | sim time when the last spawned site was delivered (or mission end) | `gcs_rx` |
| Priority-weighted score | §3 | as above |
| Spawn→detect | `t_detect − t_spawn` per site | `site_spawned`*, `detection` |
| Detect→GCS latency | `t_gcs_rx − t_detect` (GPS-synchronised sim time, S28) | `detection`, `gcs_rx` |
| PDR | delivered packets / originated packets, split by class (telemetry, report, image) | `pkt_tx`, `pkt_rx`, `pkt_drop` |
| Latency (ms) | per delivered packet, end to end incl. retries and queueing | `pkt_rx` |
| Connectivity availability | Σ over airborne drones of time with a GCS path / Σ airborne time | `topology` snapshots |
| Downtime | total and longest interval an airborne drone had no GCS path | `topology` |
| Relay reallocations | count of relay-slot assignment changes (planned rotation and failover counted separately) | `role_change` |
| Recovery time | disturbance injected → all affected work reassigned and connectivity restored | `disturbance`, `recovered` |
| Network reconfiguration efficiency | (connectivity restored) / (role changes + metres flown for repair) | as above |
| Performance after failures | completion rate and score at 0/1/2/3 simultaneous failures | batch runs |
| Collision count | pairs closer than physical contact radius; trees: drone inside a crown/trunk volume | `state` snapshots (twin truth, judge-side only) |
| Min separation | min airborne pairwise 3D distance | `state` |
| Out-of-charge / geofence | count | `state`, `energy` |
| Longest sortie *(added 2026-11-15, 03 C10; built 2026-11-16, W3.2)* | `longest_sortie_s`: longest pad-to-pad flight of any drone (the twin's truth clock, from leaving the pad to touching it, a crash or the mission end). `sortie_overtime`: sorties longer than the `T_MAX_BATTERY` in force; `sortie_overtime_tolerated`: those after a live drop below what the drone could still honour (07 D50), reported apart. `tools/sortie_duration.py` is the independent check from the FSM states | `sortie`, `sortie_overtime`, `sortie_limit_drop`* ; `state` |
| Emergency response time *(added 2026-11-15, `[S58]`; built in W4.6)* | emergency region marked → first drone's sensor footprint over it | `disturbance`, `state` |
| Image inside the deadline *(added 2026-11-15, QA Q24)* | report text and image arrival are logged separately; "inside 10 s" requires both | `gcs_rx` |
| End of mission *(added 2026-11-15, `[S58]`; built in W4.6)* | every drone on its own pad at `mission.duration_s` | `state` |

\* `site_spawned` and truth positions are written by the **twin's judge logger**, never visible to
the autonomy (fair-play boundary, S17). In uavsim runs these come from `ground_truth.json` after the
run, the way the organisers score.

## 5. Acceptance discipline

- Every comparison is paired (same seeds), with mean ± std and N stated; a change that does not beat
  run-to-run spread is "not distinguishable", not "better".
- A target missed is reported as missed, with the reason, in the report's Known Limitations.
- The fleet size for the hand-in is chosen from the measured score-vs-fleet curve (G8, 05 W5.3).
- Every headline comparison is against the fixed-role baseline on the same seeds (05 W6.2), with
  at least 20 seeds per setting in the final batch (05 W6.3).
- The organisers compute their own metrics from logs with their own scripts `[S59]`. Ours are the
  ones we can state; anything they can check from positions alone (hop lengths against `R_COMM`,
  separation, sortie time, geofence) must hold in the raw pose log, not only in our metrics.
