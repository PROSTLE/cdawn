# B03 step 2 — the apron procedure of 07 D62, measured in the organisers' simulator (2026-11-16)

Brief [B03](../../docs/briefs/B03_apron_and_fleet_scaling_in_uavsim.md) step 2, plan steps W2.5
(first half) and W5.2 (`uavsim` side). Four flights of `tools/uavsim_apron_test.py` inside the
organisers' container (image digest in docs/10 §2), on a copy of their reference scenario with
`fleet.count: 4`, `gazebo.headless: true` and `backends.ardupilot.extra_out: []` (07 D77). The
four drones sit on neighbouring pads of the front row, 6 m apart (y = −15, −9, −3, 3 at x = −356).
`params.yaml` as shipped: `R_SAFE` 20 m, `T_MAX_BATTERY` 20 min. No agents fly: the tool scripts
the moves through `link.py`, with the runner's own `Pilot` for take-off, centring and NAV_LAND
(`cdawn/backends/uavsim/fleettest.py`). Never RTL.

The procedure (07 D62), as flown:

1. **Out, one at a time.** Take off, climb straight up over the pad to the search height
   (`policy.search_agl_m` 20 m), then fly to a hold point 60 m east of the front pads. The hold
   points are `R_SAFE + 10` = 30 m apart across the track (y = −51, −21, 9, 39): four drones flown
   60 m due east of pads 6 m apart would hold 6 m apart (07 D76). The next drone takes off **as soon
   as** the previous one is `R_SAFE + separation_buffer_m` (25 m) clear, in 3D, of the next drone's
   whole climb, from its pad to the search height.
2. **Home, in take-off order.** Climb where it is to the return layer (`search_agl_m + R_SAFE +
   separation_buffer_m` = 45 m), fly to over the own pad, descend straight down at
   `vehicle.descent_max_mps` (2 m/s), correcting sideways, to `uavsim.land_handoff_m` (1.5 m);
   the `Pilot` centres and sends NAV_LAND. One vertical movement at a time on the apron: the next
   drone climbs once the previous one is descending, crosses once it is below the search height,
   and starts down once it has disarmed.
3. Runs 1, 2 and 4 descend while within `uavsim.land_capture_r_m` (3 m) of the pad centre. Run 3
   uses the agents' current rule, descend only within 1 m (`cdawn/autonomy/agent.py`, LANDING
   branch), for comparison.

## Runs, judged from the archives' pose logs

Archives are kept outside this repository (07 D53) in `../uavsim_runs/`. Each was checked on the
Mac with `python tools/uavsim_bag_check.py <archive> --r-safe 20 --t-max-s 1200` (exit 0 for all
four) and on the simulator machine with `uavsim review` and `tools/uavsim_pad_check.py`.

| Run | Descent | Archive | SHA-256 | Closest airborne pair | Airborne per drone (s), limit 1200 | On own pad (judges' pose log) | Sim s / wall s |
|---|---|---|---|---|---|---|---|
| `run1/` | within 3 m | `cdawn_20261116T130011Z` | `a3fa3759b33c4133ce5c3dceef6166acc884ae6e1952c41a15b64d1c400d2fab` | 25.72 m (drones 2/3, t = 105.3 s) | 131.5, 143.3, 153.3, 164.4 | 4 of 4, 0.01–0.02 m | 243.5 / 410.5 |
| `run2/` | within 3 m | `cdawn_20261116T130818Z` | `04bcd22b4e30b6608cecd3a804be7e75bc7538398ab1acd40438d3130a752d8a` | 25.72 m (drones 2/3, t = 106.1 s) | 129.9, 141.9, 152.5, 164.7 | 4 of 4, 0.01–0.02 m | 243.7 / 411.9 |
| `run3/` | within 1 m | `cdawn_20261116T131556Z` | `78324fcaf8cca318b4cb5ab4c5c068c20b9c28e83f399d4bb375604e8dc131d9` | 25.73 m (drones 2/3, t = 104.8 s) | 133.0, 146.4, 159.0, 172.2 | 4 of 4, 0.01 m | 250.5 / 421.6 |
| `run4/` | within 3 m | `cdawn_20261116T132345Z` | `9d2341d56281aef0abaf0cd7b4c423c3ba242ffc5472e63c4426ea7e6d38b0be` | 25.73 m (drones 2/3, t = 105.2 s) | 129.8, 140.7, 151.2, 163.1 | 4 of 4, 0.00–0.02 m | 241.7 / 409.1 |

The closest pair in every run is drone 3 flying out past drone 2 already holding, both at 20 m:
25.7 m, above `R_SAFE` + buffer. No `guard_hold` event in any run (the tool's last-resort hover
never had to act). Every drone landed on its own pad.

## Landings: arrival over the pad → disarm

Full per-landing and per-take-off tables: [`apron_table.md`](apron_table.md) (and
`apron_table.json`), made by `python tools/uavsim_apron_table.py eval_results/uavsim_apron_20261116/run*`
from each run's `summary.json`.

| Descent | Landings | Arrival → disarm (s): min / mean / max | Wait over the pad (s) | Descent 45 m → 1.5 m (s) | Centring (s) | ArduCopter LAND 1.5 m → disarm (s) |
|---|---|---|---|---|---|---|
| within 3 m (runs 1, 2, 4) | 12 | **34.25 / 35.77 / 37.0** | 0 (first drone), 5.5–6.25 (others) | 23.75–31.0 | 0.25 | 4.75–5.5 |
| within 1 m (run 3) | 4 | 37.25 / 37.62 / 38.0 | 0, 5.5–5.75 | 26.0–33.0 | 0.25 | 4.75–5.25 |

**Target (arrival → disarm ≤ 40 s): met.** Worst 37.0 s, against 55–114 s in W2.1
(`eval_results/uavsim_w21_20261116/`).

Where the time goes:

- **The descent from the return layer is two thirds of it.** 43.5 m at 2 m/s is 21.75 s; measured
  23.75–25.5 s for a drone that waited over its pad, because the last metres slow to
  `--approach` 0.5 m/s before the hand-off.
- **The wait over the pad is the D62 rule at work.** Drones 1–3 arrive while the drone before
  them is still on its way down 6 m away, and wait 5.5–6.25 s for it to disarm. The wait is inside
  "arrival → disarm" on purpose: a schedule must budget it.
- **The first drone home has no wait but wanders.** It arrives at the end of a 10 m/s crossing and
  starts down at once; ArduCopter overshoots the pad by 9.4–10.3 m and the descent pauses until it
  is back inside 3 m (descent 28.75–31.0 s). Drones that waited over the pad wander 1.0–3.6 m. The
  totals come out about equal, so this does not change the budget; settling before descending
  would not save time.
- **Centring is 0.25 s and ArduCopter's own landing 4.75–5.5 s.** The hand-off at 1.5 m arrives
  already centred.
- **Descend within 1 m or within 3 m: 1.5–2 s apart** (run 3 against runs 1, 2, 4). The 1 m stall was
  not what made W2.1's landings slow. W2.1 lost its time to neighbouring landings pushing each
  other out of the apron (W2.1 README), which the one-vertical-movement rule removes.

## Take-off interval

The shortest safe interval, measured as the previous drone's take-off command → the moment it is
25 m clear in 3D of the next drone's climb: **17.5–18.5 s** over 12 intervals (the previous drone
arms, NAV_TAKEOFF to 5 m, climbs to 20 m, then flies out 25 m). The first launch of a run also
waits 13–14 s for ArduCopter's pre-arm checks (launch → next launch 31–31.75 s for the first pair,
18.5–19.0 s afterwards); later drones arm in under 1 s.

## Two pads farther apart than `R_SAFE` + buffer

Not tested: in this fleet the farthest pads are 18 m apart (front row, y = −15 and 3), less than
25 m, so no pair may land at the same time (`pad_pairs_beyond_clear` is empty in every
`summary.json`). On the 4 × 6 apron the farthest pads are 35 m apart, so only a fleet that uses
the back rows or the far corners could test it.

## Values for the scenario (handed to B02 in `docs/STATUS.md`)

| Value | Rule (B03 step 2) | Value |
|---|---|---|
| `apron.landing_budget_s` | worst arrival → disarm with the default descent, + 20 %: 37.0 × 1.2 = 44.4 | **45** |
| `apron.takeoff_cycle_s` | worst shortest-safe take-off interval: 18.5 | **19** |

These hold for the procedure above: the 45 m return layer and `vehicle.descent_max_mps` 2 m/s.
A lower return layer or a faster descent changes them and must be measured again.

## Files

`run1/` … `run4/`: `events.jsonl` (every command, phase mark and status text), `summary.json`
(marks, per-landing breakdown, descent tracks), `bag_check.json`, `pad_check.json`, `tracks.png`
(`uavsim review`). `apron_table.md`, `apron_table.json`: the tables above, recomputed from the runs.

## Addendum 2026-11-16: a faster descent (run 5, trial)

`run5_descent3/`: the same procedure with the descent at 3 m/s instead of `vehicle.descent_max_mps`
2 m/s (`tools/uavsim_apron_test.py --descent 3.0`), flown as decision 07 D83 asked. Archive
`cdawn_20261116T152701Z`, SHA-256 `2410b947c2bad9caf540cdc2b867b6afa9260b7c5c1c36ced0614683556d704b`;
`uavsim_bag_check.py --r-safe 20 --t-max-s 1200` exit 0: closest airborne pair 25.73 m, airborne
124.7–143.5 s, every drone within 0.03 m of its pad centre.

| Descent | Landings | Arrival → disarm (s): min / mean / max | Wait over the pad (s) | Descent (s) | ArduCopter LAND (s) | Take-off command → clear (s) |
|---|---|---|---|---|---|---|
| 3 m/s within 3 m (trial) | 4 | **27.25 / 28.25 / 29.5** | 0, 2.25–2.75 | 19.0–24.25 | 5.0–5.5 | 17.5–18.5 |

ArduCopter follows the faster descent setpoint (19–20.25 s for 43.5 m after a wait, against
23.75–25.5 s at 2 m/s), and the wait behind the previous drone shrinks with it. Worst 29.5 s + 20 %
= 35.4 → **36 s**, with the take-off cycle unchanged at 19 s. This holds **only** if the agents
descend at 3 m/s, which needs `vehicle.descent_max_mps` raised to 3.0 in the scenario (B02's block),
and it rests on 4 landings, not the 8 the brief asks for a budget. With 36 + 19 s the analyser
(estimate) asks for 23 drones at `R_COMM` 50 (18 airborne, 91.5 % of the width), 19 at 75 and 17
at 100: `python tools/conveyor_estimate.py --fleet 24 --landing 36 --takeoff 19 --r-comm 50,75,100`.
Per D83 the last scale run (B03 step 1) flies 23 drones.
