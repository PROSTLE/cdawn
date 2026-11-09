# 07 · Update log — organiser watch list, decisions, change log

## 1. Upstream watch list (the update checker)

`python tools/check_upstream.py` clones/pulls both repos into a scratch dir and compares against
the pinned values below. Any difference is printed as **DRIFT** with the ledger id it affects.

| Repo | Pinned commit | Date | Watched items |
|---|---|---|---|
| github.com/NirmanJaiswal36/uavsim | `a09359a` | 2026-11-05 | `ROI_AT_START`, `ROI_APPEAR_WINDOW_S`, last-site rule, `ROI_MIN_SEPARATION_M`, `DEFAULT_ROI_TYPES`, MANUAL timing row, camera row, ports table, fair-play section |
| github.com/TheAmanAnsari/meity_grand_challenge | `d42d39e` | 2026-11-05 | `test/params.yaml` keys and values, README run commands, Dockerfile base image |

Also watch the inbox for: log format (S33), answers to 03 §5 questions.

## 2. Timeline of organiser changes (what we know happened)

| Date | Change | Effect on us | Ledger |
|---|---|---|---|
| 2026-10-11 | uavsim challenge release: 500 m forest, 3 m plates, 1 drone shipped | baseline world | S1–S16 |
| 2026-10-14 | Stage 2 scenario email | — | — |
| 2026-10-18 | Teammate build manual v1 written | plan basis; partly superseded | BM |
| 2026-10-29 | Online session Q&A: 100 m comms, 20 min endurance, 10 s reporting, control panel, BER slider | **comms model required** | S20–S28 |
| 2026-10-30 | `f0d0fb8` staggers ROIs with window (30, 300) s (commit title says "first 20 minutes", value is 300 s); `b168f40` same day changes it to (30, 1800) s; org email | belief map needs birth term | S12, S38 |
| 2026-11-05 | Last site always at exactly 1800 s; manual updated | rotation mandatory (mission > endurance) | S12 |

## 3. Decisions

| # | Date | Decision | Reason | Reversible? |
|---|---|---|---|---|
| D1 | 2026-11-08 | Python core + Three.js console over WebSocket | numpy/scipy/fastapi available; same core serves headless batch, console and uavsim backend | yes |
| D2 | 2026-11-08 | Two presets (1 km default, 500 m uavsim mirror) | C1 | yes |
| D3 | 2026-11-08 | Drop F1 learned prior, F8 classifier | C8, S14 | yes |
| D4 | 2026-11-08 | "Training" = CEM policy tuning on seeded twins; sensors calibrated to published figures | no real data; 03 rule 1 | yes |
| D5 | 2026-11-08 | LLM (MetaMuse) only as optional SITREP rephraser, off by default, never source of numbers | U5, G7 | yes |
| D6 | 2026-11-08 | Vendor three.js into `web/vendor` (no runtime CDN) | evaluation machine may be offline | yes |
| D7 | 2026-11-08 | Decode model = logistic with lapse, MLE on S15; check B2.1 changed from per-point ±0.15 to cliff location + MAE ≤ 0.06 | Plain logistic deviance 19.8 (df 3, p<0.001); with lapse 11.5 (df 2, p=0.003). S15 is non-monotone (25 m 26/30 < 30 m 30/30), so no pixel-only model fits; criterion changed *after* seeing data, disclosed here; re-fit on our own uavsim frames in Phase 6 | yes |
| D8 | 2026-11-08 | `forest_1km` density 110 → 280 stems/ha | 110 gave 25 % crown cover, too open to exercise under-canopy sensing; 280 gives ~54 % over the area incl. 22 % clearings | yes |

| D9 | 2026-11-08 | Apron is a single-access resource: GCS mutex + decentralised fallback (beacons carry state; lowest sysid; sysid stagger) | S47: judge counts airborne pairs in 3D; pads 6 m apart; hold ring can be out of GCS range at R_COMM 50 | yes |
| D10 | 2026-11-08 | Grounded beacons ignored by CPA | parked drones on neighbouring pads pushed the landing drone off its pad until its battery died (found in run trace) | no |
| D11 | 2026-11-08 | Lost = silence while a route *should* exist (predicted from last positions), or silence past endurance; else "out of contact" | 44 false "lost" alarms at R_COMM 50 when drones simply left range | yes |
| D12 | 2026-11-08 | Battery-fault CUSUM over 10 s windows, steady phases only | 16 false alarms from single 1 Hz velocity samples during manoeuvres | yes |
| D13 | 2026-11-08 | Holding on semicircles facing away from the area, on the lowest layer; departures from inside apron airspace use an outbound layer | holders were out of GCS range at +3 sep; departures crossed holders | yes |
| D14 | 2026-11-08 | Vertical split follows geometry (the lower drone yields downward), sysid only breaks ties | min separation 13.4 m: "lower sysid goes lower" pushed a climbing drone into the one above it | no |
| D15 | 2026-11-08 | Return energy along the actual path (via the own hold point) + queue-aware apron wait from the GCS; emergency landing if no energy to wait | out-of-charge at the pad: straight-line trigger missed ~55 s; synchronised returns queued | yes |
| D16 | 2026-11-08 | Untethered (store-and-forward) search allowed; joint greedy compares tethered value/(1+relays) with untethered value×late_credit | at R_COMM 50 tethered search is infeasible with 8 drones (flagged by the feasibility analyser) and the fleet idled; at 100 m it put 7 relays behind 1 searcher | yes |
| D17 | 2026-11-08 | `scoring.late_credit` 0.25 (was 0.5 in plan 02 §3) | Q23 calls 10 s "stipulated"; 0.5 made untethered search dominate (10/45 in deadline). Assumption, logged, tunable | yes |
| D18 | 2026-11-08 | Geofence = bounding box of forest + apron with all hold rings | corridor narrower than the outer hold ring caused exits | yes |
| D19 | 2026-11-08 | Audit rule refinement: 3.0/2.4 flagged only with plate/marker/size naming; lat/lon needs ≥ 6 decimals | first audit flagged g = 9.80665 and a formula coefficient (3V²/U², Zeng eq. 64); 04 forbids these values only as marker sizes | yes |

## 4. Change log

| Date | What changed | Files |
|---|---|---|
| 2026-11-08 | Plan v1, ledger v1 | README.md, docs/01–07 |
| 2026-11-08 | Update checker (15 pinned facts, no drift) | tools/check_upstream.py, tools/upstream_pins.json |
| 2026-11-08 | Phases 1–2: config layer, world twin, physics models | cdawn/config, cdawn/twin/world.py, cdawn/models, cdawn/comms/link.py, scenarios/ |
| 2026-11-08/09 | Phase 3 autonomy with iterative fixes D9–D18 found by running full missions and tracing failures | cdawn/autonomy, cdawn/comms/network.py, cdawn/twin/{sensors,sim,recorder}.py |
| 2026-11-09 | Console: server + Three.js client; behaviour constants moved to config (land/hold speed) | cdawn/server, web/ |
| 2026-11-09 | Tests (51) incl. audits with planted-violation fixtures; verify_all; metrics; batch; CEM tuner | tests/, tools/verify_all.py, cdawn/eval |
