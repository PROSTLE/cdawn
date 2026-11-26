# B14 pivot line in `uavsim` on the 1 km forest: flights A (R_COMM 50) and B (R_COMM 100)

FLIGHTS_PENDING row 0b. The first `uavsim` flights on the scored 1 km world (03 S68, S69). Code `5439ba7` (branch
`b14-pivot-line`, not merged). **A passes every hard-constraint check; B fails them**, through a runner fault this flight
found (07 D231). Every number below is `uavsim` unless it says twin.

## Setup

- **Organisers:** `meity_grand_challenge` at `1c84ba1` (2026-11-24, the 1 km world; 03 S70), fast-forwarded on the
  simulator machine from `d42d39e` (pull only). The `uavsim` upstream was `bad46f6`, pinned, with no drift.
- **Image:** Docker image `theamanansari/meity-uav-challenge:latest`, id `sha256:d72f77cf…` (the 2026-10-14 push; not
  republished, S70). The image holds no world: the world comes from the mounted repository.
- **Manifest (flight A):** extent ±500 m, GCS (−615, 0), 24 pads at x −624 … −606, y −15 … 15, all 24 ready. It matches
  S68.
- **Scenario:** `b14_fleet24_1km_headless.yaml` on the machine, the organisers' `forest_rescue.yaml` at `1c84ba1` with
  three fields changed: `name`, `fleet.count` 24, `gazebo.headless` true. `extra_out` is kept at their
  `127.0.0.1:{extra_port}` (14651 + 10·i, not the port the runner reads, 14650 + 10·i).
- **Layout:** `--seed 1734979148` (B05's), the same in both flights. The sites are in
  [`sites_1734979148.json`](sites_1734979148.json), taken from `ground_truth.json` after the runs (S17).
- **Team name:** A ran as `--team cdawn`. B ran as `--team hackatoons`, the team's name, which the organisers'
  `LOGGING.md` puts in the archive name.
- **Parameters:** R_SAFE 20, T_MAX_BATTERY 20 min, fleet 24, conveyor (the console's start), undisturbed. R_COMM 50 for
  A (`b09_params_r50.yaml`), 100 for B (`b09_params.yaml`).
- **Scripts:** [`b14_flight.sh`](b14_flight.sh) and [`b14_chain.sh`](b14_chain.sh) (A, then B, one at a time, 07 D151).
  The flight script took `TEAM` from B on; A ran the same script with `--team cdawn` and the `cdawn_*` lookup.
- **`--duration 3700`:** the line outlives `mission.duration_s` (2400 s). `conveyor.line_end_s` and 07 D101 report the
  time the last drone is down, and the schedule's last landing is 3199 s at R_COMM 50 and 3308 s at 100. The runner
  stops by itself once the line has ended and every drone is home. The planners still read 2400 s. The twin's B14
  records stop at 2400 s with `all_home: False`.

| | A | B |
|---|---|---|
| script start → end (UTC) | 2026-11-24 09:54:51 → 20:12:03 (10 h 17 min) | 20:13:03 → 2026-11-25 06:29:54 (10 h 17 min) |
| schedule (`--schedule-only`, = the Mac's twin-mirror build exactly) | pivot, 14 slots (1 link), covered 0.5018, period 73.98 s, fleet 18 | gapped ray, 11 slots (1 link), covered 0.6869, period 90.85 s, fleet 14 |
| start-up (F3) | schedule step 7.9 min wall; flight's build read from the disk cache (`design_wall_s` 0.001); `t_start` 50.81 s, **first take-off at mission 0.2 s** | 7.5 min; `t_start` 47.86 s; first take-off at mission 0.2 s |
| runner end | `all_home_after_line_end`, mission 3199.24 s, exit 0 | `all_home_after_line_end`, mission 3308.3 s, exit 0 (**wrong**: 7 drones airborne) |
| real-time factor | 0.071 over the first minutes (24 cameras, 1452 trees, software rendering); 0.093 over the flight | 0.096 over the flight |
| archive (`../uavsim_runs/`, not in the repository) | `cdawn_20261124T095451Z.tar.gz`, SHA-256 `abc15c679b85376ebccef2950b3cdefea28055c904c48c6e768f8eb8df2d8792` | `hackatoons_20261124T201303Z.tar.gz`, SHA-256 `114e2d5a3f6b64e1bad1476727dcd409abdb456db6520d06af520a366cfb9366` |

## Results

**Checks run:**
- Poses: `tools/uavsim_bag_check.py <archive> --r-safe 20 --t-max-s 1200 --r-comm <R> --gcs -615 0 10 [--layers 20,45,70] --top 8`
  → `flight_*/bag_check_flight.*`. The script's own run on the machine is in `bag_check.json`.
- Fence: [`fence_margin.py`](fence_margin.py), against the twin's `Airspace.fence_box`.
- Pads: `tools/uavsim_pad_check.py --events`, run on the machine because it needs the organisers' `uavsim.review`
  → `pad_check_*.txt`.
- Events: [`b14_checks.py`](b14_checks.py) → `flight_*/checks.txt`.
- Twin: [`fly_layout_b14.py`](fly_layout_b14.py), the flight's own pads, GCS and sites. Sites appear at `appear_s −
  t_start` mission seconds. Twin seed 1, 2400 s → `twin_layout_r50.json`, `twin_layout_r100.json`.

| | twin, A's layout | **`uavsim` A** | twin, B's layout | **`uavsim` B** |
|---|---|---|---|---|
| sites reported (by mission 2400 s) | 8: markers 0 1 2 3 4 5 7 8 | **8: the same markers** | 9 | 8 |
| inside 10 s | 6 | **6** | 9 | **2** |
| reports carried (latency) | marker 0 195.4 s, marker 7 594.8 s | **marker 0 194.8 s, marker 7 594.8 s** | none | 6 carried, 99–284 s |
| route to the mast (airborne time) | 0.827 | **83.0 %** | 0.792 | 36.5 % |
| line take-offs / outer-search launches | 37 / 7 | **37 / 7** | 32 / 10 | 25 / 7 |
| closest airborne pair (R_SAFE 20) | 25.00 m | **24.94 m** (gimbal 1 / 16 at the gate, 45.2 / 20.3 m layers) | 21.86 m | **1.04 m FAIL** |
| longest sortie (limit 1200 s) | 1174.6 s | **1161.5 s** (pose); 1170.9 s runner `sortie_end` | 1174.4 s | **3304.0 s FAIL** (7 over) |
| fence margin (twin's box) | — | **28.21 m** | — | 22.82 m |
| home (H4, 1 m) | (twin stops at 2400 s) | **PASS: 19 on pads ≤ 0.15 m, 5 on their planned spots ≤ 0.03 m** | — | **FAIL: 7 airborne at the end** |
| layers held (5–95 %) | — | 20 m 19.99–20.02, 45 m 45.0–45.1, 70 m 70.0–70.11 | — | — |
| runner | — | 0 errors, 0 loss alarms, 0 missed turns, 0 battery faults; 8 slow steps (GCS, ≤ 5.4 s wall) | — | 24 slow steps (GCS, up to 48.3 s wall), **11 drones judged dead at once** |

**Flight A** behaves as the twin predicts on the same layout: the same sites, the same two store-and-forward reports
within 0.6 s, the same take-offs and route to the mast within 0.3 points. Against the twin's 10-seed table (8.60 sites,
5.50 inside 10 s) it is inside the spread. Sites 6 and 9 were never reported. In the judges' table (`uavsim review`,
sim seconds) both closest passes came before the site appeared: marker 6 at 4.1 m from 70 m height at 1410 s, against its
appearance at 1509.0 s; marker 9 at 5.3 m at 705 s, against 1234.7 s.

**Flight B is a failed flight** (07 D231):
1. From mission 282 s the GCS step took 32–48 s wall every ~10 s. Each step was the outer-search planner retrying part
   10004 against 7–8 candidates and finding none (`excursion_none`).
2. While the runner stalled, each drone's UDP socket filled with stale telemetry. The runner's clock is the newest
   timestamp on any link, so after the drain 11 links read 3.2–3.4 sim s behind it.
3. `_check_autopilots` (07 D157) judged all 11 autopilots dead in one tick at mission 359.6 s and cut their radios for
   good. 7 of them were airborne. Their SITLs and MAVProxies ran on: dataflash and `mav.tlog` grew until 05:58.
4. The 7 airborne drones hovered in GUIDED where they were until the run's end. Link drone 10 hovered over slot 1 at
   (−520, 10, 20 m), and the line flew past it at 1.04 m (gimbal 5, 1225.5 s), 3.4, 5.1, 6.0, 7.0 and 10.1 m.
5. The runner then counted "all home" without them.

The design is not judged by B: the twin on its layout gives 9 sites, all inside 10 s, closest pair 21.86 m. The fault is
twin-invisible (wall time) and is the runner's and the planner's. **B is owed again after the fix.** The twin's 21.86 m
and 529 acting safety interventions say the gapped ray flies close to R_SAFE, so that flight is a real test.

## Flight B re-flown on the fixes (07 D232): `flight_b2/`

- **Run:** code `518649d`, [`b14_flight2.sh`](b14_flight2.sh) (`b14_flight.sh` with `CODE`, `OUT` and the pad check's
  events path changed), `TEAM=hackatoons`. Settings as B: R_COMM 100, fleet 24, seed 1734979148, `--duration 3700`.
- **Timing:** started 2026-11-25 12:17:38 UTC; schedule check 12:23:21 (gapped ray, 11 slots, covered 0.6869, fleet 14);
  runner exit 0 at 22:38:52 on `all_home_after_line_end` (mission 3308.44 s); `ALL_DONE` at 23:09:51 (10 h 52 min).
- **Archive:** `../uavsim_runs/hackatoons_20261125T121738Z.tar.gz`, SHA-256
  `d20bd0d998985731d1e972a1cc0eca213d0cfa38fd8c434fdc4192ed2eb63bce` (the same on the machine and the Mac).

| | twin, B's layout (`twin_layout_r100.json`) | **`uavsim` B on `518649d`** | `uavsim` B on `5439ba7` (failed) |
|---|---|---|---|
| sites reported | 9: markers 0 1 3 4 5 6 7 8 9 | **9: the same markers**, all by mission 2109.5 s | 8 |
| inside 10 s | 9 | **9** (latency −0.01 … 0.17 s; markers 4, 0, 8 within 0.3 s of the twin's times) | 2 |
| route to the mast (airborne time) | 0.792 | **80.6 %** | 36.5 % |
| line take-offs / outer-search launches | 32 / 10 | **32 / 10** | 25 / 7 |
| closest airborne pair (R_SAFE 20) | 21.86 m | **23.14 m** (gimbal 2 / 3, both at 45 m, 3201.6 s, the line coming home) | 1.04 m |
| longest sortie (limit 1200 s) | 1174.4 s | **1161.4 s** (pose); 1171.0 s runner `sortie_end` | 3304.0 s |
| fence margin (twin's box) | — | **27.90 m** | 22.82 m |
| home (H4, 1 m) | — | **PASS: 15 on their pads ≤ 0.14 m, 9 on their planned spots ≤ 0.03 m** | FAIL, 7 airborne |
| layers held (5–95 %) | — | 20 m 19.98–20.02, 45 m 45.0–45.06, 70 m 69.99–70.14 | — |
| runner | — | 0 autopilots judged silent, 0 loss alarms, 0 missed turns, 0 battery faults, 0 errors; 27 slow GCS steps, the slowest **23.6 s wall** at mission 1671.4 s (largest gap between state records 2.85 sim s) | 11 judged dead at once |

**All of B's hard-constraint checks pass in `uavsim`.** It reports what the twin predicts on the same layout. Against the
twin's 5-seed table (9.80 sites, 7.80 inside 10 s) it is inside the spread.

**What remains:** one GCS step of 23.6 s wall at mission 1671.4 s. It is an outer-search planning cycle the D232 memo
did not bring under 10 s, and it delayed commands by under 3 sim s. Nothing was judged silent and no pair came within
23.14 m. It is a cost to watch on a slower or faster machine, not a breach.
