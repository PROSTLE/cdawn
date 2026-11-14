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
| D20 | 2026-11-11 | `forest_1km` terrain: relief 40 → 80 m, base wavelength 700 → 600 m, persistence 0.5 → 0.45, new `ridge_weight` 0.4 (second fBm field folded about its mid-level, blended and renormalised) | User review: "everything is built on the same flat level". 40 m of smooth 700 m domes is a 4 % grade and reads as flat. Measured over seeds 3/7/11: mean slope ≈ 15 %, 95th percentile ≈ 29 %, steepest ≈ 40 %. `uavsim_forest_500` stays at 0 m (S1). Grade A | yes |
| D21 | 2026-11-12 | Holding height over the apron is its own value, `policy.hold_agl_m` (10 m = the GCS antenna height); the forest canopy prior applies only inside the search area, `forest.canopy_prior_outside_m` (0) covers the apron and corridor | In `forest_1km` drones held at prior 42 + clearance 8 = 50 m: 62.9 m from the mast, outside R_COMM 50. A data mule at its hold point could never deliver, so the world reported 0–5 of 10 sites and 5–7 % connectivity. At 10 m the inner ring is 48.5 m from the mast. S2: the apron stands on open ground short of the forest | yes |
| D22 | 2026-11-12 | `CellGrid.window` clamps both ends into the grid | For a point beyond the grid the stop index went negative, which numpy reads as "from the end": the window was most of the search area, not empty. It kept the hold point "seeing" unmeasured forest after D21 was in place. Found by `tests/test_terrain_hold.py` | no |
| D23 | 2026-11-12 | Return energy: ground at the own hold point defaults to the pad elevation until the drone is within the look radius (then its rangefinder); the climb the terrain-following transit needs is added from the measured map (straight ramp where unmeasured) | With D20, a drone in a valley took the ground under itself as the ground at the hold point and under-budgeted the return by up to the local relief: flat batteries 40–80 s after the return trigger in 2 of 3 seeds | yes |
| D24 | 2026-11-12 | A vehicle over its own pad on final descent has right of way: traffic avoidance never lifts it or moves it off the pad column (`SafetyLayer.filter(on_final=True)`); the other vehicle yields | Trace, 500 m seed 1, R_COMM 50: uav_4 reached its pad with 41 s of hover left and needed about 6 s, but uav_1 and then uav_0 landing on pads 18 and 24 m away pushed it back up to 30 m ("the upper one yields upward") until it ran flat. Whether the same mode explains the three flat batteries in the earlier b500_v1 batch (06 §D) was not checked | yes |
| D25 | 2026-11-12 | Climb first, then go: below the floor (obstacle top + clearance) ground speed is scaled by 1 − deficit / clearance, zero at or below the obstacle top | After D21/D22 the corridor is low airspace. Drones leaving a confirm orbit there at v_max met the forest edge 30 m (3 s) after the floor rose 35 m and hit crowns at 22–31 m while still climbing: 3 and 7 tree collisions on two of three 1 km seeds. A first rule (speed ∝ look radius × climb / deficit) failed its own test: the allowed distance diverges as the deficit closes | yes |
| D26 | 2026-11-12 | Console rebuilt (`web/scene/*`): terrain texture from the height raster and tree list, contours, sun + static shadow map, sky; trees as multi-lobed / tiered instanced meshes scaled by each tree's own numbers, two detail levels by distance; belief shown relative to what a never-searched cell holds now; dark layout | User review of the first console. No world value is typed in `web/` (04 §2); button magnitudes and slider bounds moved to the scenario `console:` block | yes |
| D27 | 2026-11-13 | Delivery: a report stays unacknowledged until a GCS plan lists its marker id or a site within the ignore radius (`Plan.known_ids`, `known_sites`); while unacknowledged it is re-sent every `policy.plan_refresh_s` with a route, and without one the drone becomes a mule. A mule flies to its own **delivery slot**: inner-ring radius, on the side of the apron facing the search area, `sep` apart, shared by sysid modulo the slot count | Trace, 1 km seed 2: 3 detections, 0 delivered. A mule went to its hold slot; slots for sysid ≥ 6 are on the second ring, 73.5 m from the mast, outside R_COMM 50; it then "delivered" without a route and its queued packets expired after `comms.ttl_s`. First attempt (come in along the hold radial to the inner ring) put mules 25 m in front of other drones' hold slots: a returning drone was pushed about for 218 s and ran flat, so it was replaced by slots clear of holds, pads and landing paths | yes |
| D28 | 2026-11-13 | Confirm descents: the safety floor looks as far as the vehicle can travel in half the look-ahead time (floor radius from speed, never below orbit radius + 2 m), and the confirm height is at least the height at which the thermal footprint contains the orbit centre (derived from the thermal camera, 21.5 m for the 8 m orbit) | The floor used the v_max look radius (30 m) even for a 3.6 m/s orbit, so a drone could not come down in any glade under 60 m across; plates decode only within about 35 m (S15: 12/30 at 35 m, 0 beyond). At the configured 15 m the 8 m orbit put the cue outside the thermal frame | yes |
| D29 | 2026-11-13 | Coverage: (a) each sensor thins the belief only where its own footprint reached; (b) plate visibility uses the placement rule's under-canopy share (`sites.under_canopy_fraction`: 0 in the organisers' world, S13); (c) lane spacing is the widest sensor swath that still keeps `1 − policy.lane_cue_loss_max` of the cues full coverage would give; a sweep under way keeps its lanes; (d) `forest_1km` uses `policy.sector_lanes` 3, the 500 m preset stays at 1 | (a) one RGB frame at 50 m is 156 m wide, the thermal frame 46 m and the LiDAR swath 68 m; the whole RGB frame was marked searched by all three. (b) an open plate was treated as hidden wherever the cell's gap fraction was under 0.6, including the unmeasured prior 0.5. (c) lanes were cut at the RGB swath even under closed canopy. (d) in a 1 km area a 53 m sector is about 7 s of sweep per 100 s round trip | yes |
| D30 | 2026-11-13 | The confirm dwell clock starts when the drone arrives at the cue, not when the task is assigned | A GCS-ordered confirm 600 m away was "rejected" after 15 s without the drone ever reaching it, and the rejection thinned the belief around a cue nobody had looked at (seen in every trace as a rejection 15.2 s after `gcs_confirm`) | no |
| D31 | 2026-11-13 | Confirm orbits never overlap: the GCS does not task two confirms closer than `sep` + 2 × orbit radius (assigned ones keep their place, then strongest first) and leaves a cue alone while a drone is already orbiting it; a drone does not start its own confirm where a neighbour it hears is confirming | Once D30 let GCS-ordered confirms actually be flown, drones sent to cue points 15–20 m apart orbited into each other: 22 of the 26 separation violations in the first 20-run check were pairs in CONFIRM (worst run 13) | yes |
| D32 | 2026-11-13 | Landing schedule: airborne drones are ordered by the search time each has left; each gets the first landing slot at or after that time and is told the wait to budget (`apron_wait_s`, now per drone) | A fleet launched together runs low together; the queue outlasted a reserve sized for the queue at trigger time (D15). Trace, 1 km seed 4, R_COMM 100: two drones held 67 and 93 s, went critical with 56 s left and ran flat over their pads | yes |
| D33 | 2026-11-13 | `market.select`: the marginal relay count of a sector is floored at 0 | The greedy backbone re-plans from scratch and can need one relay fewer with an extra anchor; the score divided by 1 + (−1) = 0 and the planner raised `ZeroDivisionError`, which killed a mission mid-run (500 m, found in the 20-run batch) and would have frozen the console's simulation thread | no |
| D34 | 2026-11-13 | Cinematic follow camera v1 (`web/scene/director.js`): five shots, auto director, cinema view | User request; the demo video (Phase 7.2). Design and what remains in 08 §5 | yes |

## 4. Change log

| Date | What changed | Files |
|---|---|---|
| 2026-11-08 | Plan v1, ledger v1 | README.md, docs/01–07 |
| 2026-11-08 | Update checker (15 pinned facts, no drift) | tools/check_upstream.py, tools/upstream_pins.json |
| 2026-11-08 | Phases 1–2: config layer, world twin, physics models | cdawn/config, cdawn/twin/world.py, cdawn/models, cdawn/comms/link.py, scenarios/ |
| 2026-11-08/09 | Phase 3 autonomy with iterative fixes D9–D18 found by running full missions and tracing failures | cdawn/autonomy, cdawn/comms/network.py, cdawn/twin/{sensors,sim,recorder}.py |
| 2026-11-09 | Console: server + Three.js client; behaviour constants moved to config (land/hold speed) | cdawn/server, web/ |
| 2026-11-09 | Tests (51) incl. audits with planted-violation fixtures; verify_all; metrics; batch; CEM tuner | tests/, tools/verify_all.py, cdawn/eval |
| 2026-11-11 | Hill terrain with ridges (D20); console constants into the scenario `console:` block and the `init` message; site type lookup uses `len(types)` not 5; terrain mesh origin corrected (sample i sits at the centre of raster cell i·step) | cdawn/twin/world.py, scenarios/forest_1km.yaml, cdawn/server/app.py |
| 2026-11-11/12 | Console rebuild (D26) | web/index.html, web/style.css, web/app.js, web/scene/{core,terrain,forest,aircraft}.js |
| 2026-11-12 | Apron airspace and hill fixes found by running missions and tracing failures (D21–D25) | cdawn/autonomy/{agent,maps,gcs,safety,energy}.py, cdawn/twin/sim.py, scenarios/forest_1km.yaml |
| 2026-11-13 | Delivery, confirm descents, coverage accounting and lanes, confirm clock (D27–D33); tests 61 → 71 | cdawn/autonomy/{agent,gcs,safety,sensing,tasks}.py, scenarios/*.yaml, tests/test_delivery.py |
| 2026-11-13 | Roadmap: what is left, model and console proposals with sources, follow-camera design (08); follow camera v1 (D34) | docs/08_ROADMAP.md, web/scene/director.js, web/app.js, web/index.html, web/style.css |
| 2026-11-12 | Tests 52 → 61: terrain and hold-ring invariants, out-of-grid window, final-descent right of way, climb-first rule | tests/test_terrain_hold.py, tests/test_safety.py |
