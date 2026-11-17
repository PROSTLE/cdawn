# B03 step 1 — real-time factor of the organisers' simulator against fleet size (2026-11-16)

Brief [B03](../../docs/briefs/B03_apron_and_fleet_scaling_in_uavsim.md) step 1, plan step W2.5
(first half); rule 00 §8 row 6, decisions 07 D63, D82, D83. `tools/uavsim_scale_test.py` inside the
organisers' container on the simulator machine (x86-64, 24 cores, Gazebo headless with software
camera rendering, image digest in docs/10 §2), one fleet per run, on copies of their reference
scenario that change only `name`, `fleet.count`, `gazebo.headless: true` and
`backends.ardupilot.extra_out: []` (07 D77: their port template breaks above 10 drones).
`params.yaml` as shipped: `R_SAFE` 20 m, `T_MAX_BATTERY` 20 min. No agents fly; nothing else ran on
the machine during a scale run.

The flight (tool docstring has the details): one at a time, take off, climb to 20 m over the pad,
fly to an own hold point beyond the apron (hold points `R_SAFE + 10` = 30 m apart across the track,
rows 60 m apart along it, 07 D82); next take-off when the previous drone has settled at its hold
point and at least 25 s later. **Hold 180 simulated seconds with every drone airborne, every camera
subscribed and every frame decoded** (`ArucoDecoder`, as the runner does): this window is the
measurement. Then home one at a time in take-off order by the D62 procedure (return layer 45 m,
descent within `uavsim.land_capture_r_m`), the next drone pipelined behind the previous one.

## Result (measured)

Recompute with `python tools/uavsim_scale_table.py eval_results/uavsim_scale_20261116/fleet*`
([`scale_table.md`](scale_table.md), [`scale_table.json`](scale_table.json)).

| Fleet | Hold: sim s / wall s | **Real-time factor, all airborne** | Factor during take-offs / landings | Wall h for a 2400 s mission at the hold factor / at the slowest phase | Gazebo server (cores) | Machine busy | Frames per drone per sim s (min / mean) | Frames dropped | Closest airborne pair (m) | Longest airborne (s) | On own pad | Whole run: sim s / wall h |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4 | 180.25 / 188.29 | **0.957** | 0.566 / 0.644 | 0.70 / 1.18 | 2.37 | 13 % | 9.04 / 9.52 | 0 | 28.72 | 345.4 | 4 of 4 | 441.5 / 0.18 |
| 8 | 180.00 / 268.61 | **0.670** | 0.311 / 0.350 | 0.99 / 2.14 | 2.68 | 17 % | 8.99 / 9.53 | 0 | **20.06** (below) | 476.2 | 8 of 8 | 684.7 / 0.51 |
| 12 | 180.00 / 399.70 | **0.450** | 0.208 / 0.226 | 1.48 / 3.21 | 2.69 | 18 % | 9.02 / 9.43 | 0 | 25.00 | 588.7 | 12 of 12 | 943.7 / 1.10 |
| 16 | 180.12 / 567.78 | **0.317** | 0.150 / 0.164 | 2.10 / 4.44 | 2.49 | 18 % | 9.25 / 9.44 | 0 | 25.01 | 764.7 | 16 of 16 | 1282.8 / 2.13 |

**The gate is met:** the table exists for 4, 8, 12 and 16 drones, and every archive passes
`tools/uavsim_bag_check.py --r-safe 20 --t-max-s 1200` (listed below). The `uavsim` hand-in fleet
(00 §8 row 6) is applied below. The analyser's `R_COMM` 50 fleet, 23 drones (07 D83), is in the addendum below. No 24-drone run (D83).

**A drone on its pad slows the simulator more than one in the air.** Measured factor by number of
drones on their pads, the rest airborne (simulated s / wall s over every second in that state):

| Fleet | 0 on pads | 2 | 4 | 6 | 8 | 10 | 12 | 14 | 16 |
|---|---|---|---|---|---|---|---|---|---|
| 4 | 0.952 | 0.535 | 0.377 | | | | | | |
| 8 | 0.667 | 0.415 | 0.305 | 0.243 | 0.206 | | | | |
| 12 | 0.448 | 0.321 | 0.252 | 0.207 | 0.176 | 0.153 | 0.137 | | |
| 16 | 0.316 | 0.246 | 0.204 | 0.174 | 0.152 | 0.134 | 0.120 | see table | see table |

(Every column, with the seconds behind each figure: `scale_table.md`.) The Gazebo server stays at
2.4–2.7 cores whatever the fleet, and the machine is at most 18 % busy: the simulator is bound by
one server process, so more cores would not help (only a faster single core could), and nothing we run beside
it (SITL 0.2–0.5 cores, our tool 0.2–0.4) is the limit. Cameras keep up: about 9.0–9.5 frames per
drone per simulated second at every fleet size, none dropped, every one decoded.

**The 0.33× on record for four drones (W2.1 README) is not reproduced.** This run's whole-run
figure for four drones, 441.5 simulated s in 635.7 wall s (0.69×), agrees with the 0.62× R01 read
from the W2.1 archive; the 0.33 came from the runner's progress print, which counts wall time from
before the drones connect. The 16-drone idle check of 2026-11-16 12:46 UTC (0.10×, archive
`cdawn_20261116T124644Z`, scratch) is void: MAVProxy for drones 10–15 had died on the port bug of
07 D77, and their stalled SITLs held Gazebo's lock-step.

**The 8-drone run came within 20.06 m.** Drone 6 reached its hold point at 10 m/s, braking at 3 m/s²,
and ArduCopter carried it about 10 m past, toward drone 4 holding 30 m further along the same track
(t = 214.7 s). No breach (≥ `R_SAFE`), but no margin: the 12-drone run was stopped before any drone
flew, and the tool changed (D82: rows 60 m apart, braking 1 m/s², "arrived" only once slower than
1 m/s). The 12 and 16 runs, flown with the change, kept 25.0 m.

## Estimate (fit, not a measurement)

Least squares over every one-second interval of the four runs:
**wall s per simulated s ≈ 0.116 + 0.187 × drones airborne + 0.615 × drones on pads** (largest
residual of the group means 0.19). Checked before relying on it: the same fit made from the 4- and
8-drone runs alone (0.530 + 0.125 × airborne + 0.553 × on pads) predicted for 12 drones a hold
factor of 0.49 (measured 0.450), 0.15 at the first take-off (measured 0.144 with 11 on pads) and
1.1 wall hours for the run (measured 1.10); and the three-run fit predicted 0.35 for 16 airborne
(measured 0.317). All within 10–11 %, inside the 25 % D83 allows.

## 00 §8 row 6: which fleet the `uavsim` hand-in run can afford

Row 6 asks whether a full mission at the fleet D63 sizes for `R_COMM` 50 takes more than about
eight wall hours on this machine. D83 applies it to the conveyor's mix, not to the all-airborne
hold: the analyser's slots airborne, the rest of the fleet on pads.

| Apron values (B03 step 2) | Analyser at `R_COMM` 50 (estimate) | Mix | Factor (fit, estimate) | 2400 s mission (estimate) |
|---|---|---|---|---|
| 45 + 19 s (descent 2 m/s, the scenario today) | fleet 20, 16 slots | 16 airborne + 4 on pads | 0.180 | **3.7 wall h** |
| 36 + 19 s (descent 3 m/s, if B02 adopts it) | fleet 23, 18 slots | 18 airborne + 5 on pads | 0.152 | **4.4 wall h** |

Both are about half of the eight-hour trigger. A measured check: the 16-drone run flew 1283 simulated
s in 2.13 wall h, most of it with many drones on pads, a worse mix than the conveyor's. **Row 6 does not
trigger: the `uavsim` hand-in run is sized for `R_COMM` 50, at the analyser's fleet (20, or 23 with
the faster descent).** Plan about four wall hours per full run, and run them detached.

## Archives (outside the repository, `../uavsim_runs/`, 07 D53)

| Run | Archive | SHA-256 | `uavsim_bag_check.py --r-safe 20 --t-max-s 1200` |
|---|---|---|---|
| `fleet4/` | `cdawn_20261116T133120Z` | `d416ffbac2a7ced5de5dd64803d832c3e084a0778cc64b1bad3f570e6296e84d` | exit 0; closest 28.72 m; longest 345.4 s |
| `fleet8/` | `cdawn_20261116T134245Z` | `b0ceb905c03afb3b35d0412eca02ef421e18685cf78979d27f76ca2edbe0a88e` | exit 0; closest 20.06 m; longest 476.2 s |
| `fleet12/` | `cdawn_20261116T141844Z` | `f2bb22fbd7adc615fcc1df03c82cab5ea885e8f419b5eda1d731563a0256efc3` | exit 0; closest 25.00 m; longest 588.7 s |
| `fleet16/` | `cdawn_20261116T153409Z` | `ea3d418dcb18636a62c43697205b8d08dda4aebf5723f61a73543c443a96ba43` | exit 0; closest 25.01 m; longest 764.7 s |
| idle check, 16 drones (scratch, void) | `cdawn_20261116T124644Z` | `02ce5c2bdbd484c7bd41b11ad23e7f4b95f574f7fb575faa280f290addd8278c` | nothing flew |
| aborted start, 16 drones | `cdawn_20261116T141533Z` | `d77b0c2c221daff0b2d08b254b97df869e6403e0b87019166bc6618b36e9c511` | nothing flew (0.0 s airborne for every drone) |
| aborted start, 12 drones (never packed; folder only, on the simulator machine) | `cdawn_20261116T141427Z` | — | nothing flew |
| aborted start, 23 drones (restarted with command-response logging) | `cdawn_20261116T174536Z` | `78df9ff8ed34a00f9c7960c7f992071390ccf0ea96cd69bb5230ea9e69c47585` | nothing flew (0.0 s airborne for every drone) |

## Files

`fleet4/` … `fleet16/`: `events.jsonl` (every command and phase mark, one `clock` row per simulated
second with wall time, airborne count and CPU), `summary.json` (hold window, frames, marks,
sorties), `bag_check.json`, `pad_check.json`, `tracks.png` (`uavsim review`).

## Addendum 2026-11-17: 23 drones, a 4-drone repeat, and the command dead time

Flown after the gate, with the tool also logging each command's response (B02 review follow-up 4).
`fleet23/`: the analyser's `R_COMM` 50 fleet with the faster-descent apron values (07 D83).
`dead4/`: four drones again, as a baseline for the response times and a repeat of `fleet4/`.

| Fleet | Hold: sim s / wall s | **Factor, all airborne** | Take-offs / landings | Closest airborne pair (m) | Longest airborne (s), limit 1200 | On own pad | Whole run: sim s / wall h |
|---|---|---|---|---|---|---|---|
| 23 | 180.00 / 906.35 | **0.199** | 0.092 / 0.107 | 24.99 | 1072.1 | 23 of 23 (≤ 0.02 m) | 1879.6 / 5.03 |
| 4 (repeat) | 180.00 / 187.54 | **0.960** | 0.557 / 0.639 | 29.84 | 335.2 | 4 of 4 | — |

- **Repeatable:** four drones gave 0.960 against 0.957 the first time.
- **Against the fit (D83's trigger):** the fit made from 4–16 drones predicted 0.226 with 23 airborne;
  measured 0.199, 12 % slower, inside the 25 % D83 allows. A fit over all six runs has a largest
  residual of 1.5 wall s per sim s: the cost is no longer linear at 23, so **no figure above 23
  drones is given, not even as an estimate**.
- **Row 6 at the conveyor's own mix, measured:** with 18 drones airborne and 5 on pads (the
  analyser's slots for 23) the factor was **0.138** (73 simulated s in that state); a 2400 s mission at
  that rate is about 4.8 wall hours (estimate from a measured factor). Still under eight: row 6 does
  not trigger at 23 either.
- **The last drone was close to the tool's battery margin:** 1081 s airborne by the runner's clock
  (1072.1 s by the judges'), against the tool's land-in-place threshold of 1080 s (`T_MAX_BATTERY`
  − 120 s). One-at-a-time out and back with 23 drones is near the limit of a 20-minute battery;
  the conveyor does not fly everyone out and back at once.

**Command → first response (B02 review follow-up 4):** from the first setpoint of a new command to
the first telemetry sample with velocity 0.3 m/s toward it, simulated seconds on the drone's own
clock (`python tools/uavsim_scale_table.py … dead4 fleet23`, last table of `scale_table.md`):

| Fleet | Commands | Median (s) | 90th percentile (s) | Max (s) |
|---|---|---|---|---|
| 4 | 16 | 0.75 | 1.0 | 1.0 |
| 23 | 92 | 0.75 | 1.0 | 2.0 |

Every response above 1.0 s at 23 drones (7 of 92, 1.25–2.0 s) is a `descend` command, which by
design holds height until the drone is within `uavsim.land_capture_r_m` of the pad: that is the
procedure waiting, not the airframe. The other commands (`hold`, `return_layer`, `over_pad`) took at
most 1.0 s. **Load does not lengthen the response: the median is 0.75 s at 4 and at 23 drones**, and
it includes the 10 Hz telemetry sampling and the time to reach 0.3 m/s, so the dead time itself is
shorter. Below the 1.0 s the review set: `vehicle.response_delay_s` (0.55 s) need not rise.

| Run | Archive | SHA-256 | `uavsim_bag_check.py --r-safe 20 --t-max-s 1200` |
|---|---|---|---|
| `fleet23/` | `cdawn_20261116T175037Z` | `630a5a5d21b9c32e26f6c570b4176ddbcc2e1b020c2f796370ad94ad86d579e9` | exit 0; closest 24.99 m; longest 1072.1 s |
| `dead4/` | `cdawn_20261116T230331Z` | `2edbce61bdd04b2cd7eb46e1035e2b97c7782e1fb429aa4a95720fad1749628b` | exit 0; closest 29.84 m; longest 335.2 s |
