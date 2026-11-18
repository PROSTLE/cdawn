# B04 step 1: every profile once (2026-11-18)

Brief [B04](../../docs/briefs/B04_communication_under_disturbance.md) step 1. **Twin** (calibrated, `uavsim_forest_500`,
`policy.mode: conveyor`, fleet from the analyser: 19 at `R_COMM` 50 (split chain, 15 slots), 18 at 100), macOS arm64,
`.venv`, code `770950e` (step 0), flown from a worktree of that commit. Nothing here was flown in `uavsim`.

All thirteen profiles of `scenarios/eval_profiles.yaml` (the eleven plus F2's drops `drop_rot900`, `drop_rot1200`),
**varied seeds 1–3** (step 0, 07 D139: loss times, lost drones, take-off delays and dead time drawn from the seed),
`R_COMM` 50 and 100: 78 flights, none failed. `fly_step1.sh` flew them with `../b04_worker1_20261118/fly_vary.py`;
logs kept locally (`runs/` is gitignored); `flights.jsonl` is every flight's JSON; `summary.py flights.jsonl` →
`summary.md`; `../b04_worker1_20261118/check_table.py` → `per_run.md` (one row per flight: hard-constraint counts,
closest pair, connectivity, inside 10 s, found, 07 D121 recovery per loss with its slot, all home by F10, loss alarms).

## Per profile (three seeds each)

| profile | `R_COMM` | runs | coll / sep / fence / flat / overtime (tolerated) | closest pair (m) | connectivity % (min–max) | inside 10 s (mean) | found (mean) | losses: link / search / off station | D121: recovered (s) / never | loss alarms (min–max) |
|---|---|---|---|---|---|---|---|---|---|---|
| `baseline` | 50 | 3 | 0 / 0 / 0 / 0 / 0 (0) | 25.0 | 93.3–93.3 | 9.67 of 10.0 | 9.67 | 0 / 0 / 0 | – / 0 | 5–7 |
| `baseline` | 100 | 3 | 0 / 0 / 0 / 0 / 0 (0) | 23.86 | 98.0–98.0 | 10.00 of 10.0 | 10.00 | 0 / 0 / 0 | – / 0 | 2–2 |
| `ber_1e-4` | 50 | 3 | 0 / 0 / 0 / 0 / 0 (0) | 25.0 | 93.3–93.3 | 9.67 of 10.0 | 9.67 | 0 / 0 / 0 | – / 0 | 5–7 |
| `ber_1e-4` | 100 | 3 | 0 / 0 / 0 / 0 / 0 (0) | 23.86 | 98.0–98.0 | 10.00 of 10.0 | 10.00 | 0 / 0 / 0 | – / 0 | 2–2 |
| `combined` | 50 | 3 | 0 / 0 / 0 / 0 / 0 (0) | 25.0 | 60.0–64.0 | 8.00 of 11.0 | 9.67 | 3 / 3 / 0 | 694.7, 903.1 / 4 | 11–18 |
| `combined` | 100 | 3 | 0 / 0 / 0 / 0 / 0 (0) | 23.69 | 87.1–96.8 | 10.00 of 11.0 | 10.00 | 3 / 3 / 0 | 593.9, 593.9, 816.6, 816.6 / 2 | 5–7 |
| `drop_rot1200` | 50 | 3 | 0 / 0 / 0 / 12 / 0 (18) | 25.0 | 93.5–93.7 | 8.00 of 10.0 | 8.00 | 0 / 0 / 0 | – / 0 | 2–2 |
| `drop_rot1200` | 100 | 3 | 0 / 0 / 0 / 12 / 3 (15) | 23.86 | 97.7–97.8 | 7.67 of 10.0 | 7.67 | 0 / 0 / 0 | – / 0 | 0–0 |
| `drop_rot900` | 50 | 3 | 0 / 0 / 0 / 10 / 2 (1) | 25.0 | 93.8–94.3 | 7.33 of 10.0 | 7.33 | 0 / 0 / 0 | – / 0 | 2–2 |
| `drop_rot900` | 100 | 3 | 0 / 0 / 0 / 12 / 3 (6) | 23.86 | 98.2–98.3 | 8.00 of 10.0 | 8.00 | 0 / 0 / 0 | – / 0 | 0–0 |
| `emergency` | 50 | 3 | 0 / 0 / 0 / 0 / 0 (0) | 25.0 | 93.3–93.3 | 9.67 of 11.0 | 9.67 | 0 / 0 / 0 | – / 0 | 5–7 |
| `emergency` | 100 | 3 | 0 / 0 / 0 / 0 / 0 (0) | 23.86 | 98.0–98.0 | 10.00 of 11.0 | 10.00 | 0 / 0 / 0 | – / 0 | 2–2 |
| `endurance_drop` | 50 | 3 | 0 / 0 / 0 / 0 / 0 (0) | 25.0 | 96.2–96.2 | 5.33 of 10.0 | 5.33 | 0 / 0 / 0 | – / 0 | 4–4 |
| `endurance_drop` | 100 | 3 | 0 / 0 / 0 / 0 / 0 (0) | 24.06 | 98.6–98.6 | 7.67 of 10.0 | 7.67 | 0 / 0 / 0 | – / 0 | 4–5 |
| `fail1` | 50 | 3 | 0 / 0 / 0 / 0 / 0 (0) | 25.0 | 68.7–82.2 | 9.00 of 10.0 | 9.67 | 2 / 1 / 0 | 555.8, 764.2 / 1 | 7–13 |
| `fail1` | 100 | 3 | 0 / 0 / 0 / 0 / 0 (0) | 23.86 | 94.8–97.0 | 10.00 of 10.0 | 10.00 | 2 / 1 / 0 | 445.4, 742.4 / 1 | 3–4 |
| `fail2` | 50 | 3 | 0 / 0 / 0 / 0 / 0 (0) | 25.0 | 56.3–77.0 | 8.00 of 10.0 | 9.67 | 2 / 2 / 2 | – / 6 | 9–14 |
| `fail2` | 100 | 3 | 0 / 0 / 0 / 0 / 0 (0) | 23.86 | 92.6–94.4 | 9.67 of 10.0 | 10.00 | 4 / 2 / 0 | – / 6 | 6–7 |
| `fail3` | 50 | 3 | 0 / 0 / 0 / 0 / 0 (0) | 25.0 | 57.6–61.2 | 8.00 of 10.0 | 10.00 | 4 / 3 / 2 | – / 9 | 10–13 |
| `fail3` | 100 | 3 | 0 / 0 / 0 / 0 / 0 (0) | 23.86 | 85.4–91.3 | 9.67 of 10.0 | 10.00 | 6 / 3 / 0 | – / 9 | 7–8 |
| `gcs_outage` | 50 | 3 | 0 / 0 / 0 / 0 / 0 (0) | 25.0 | 89.6–89.6 | 9.67 of 10.0 | 9.67 | 0 / 0 / 0 | – / 0 | 9–15 |
| `gcs_outage` | 100 | 3 | 0 / 0 / 0 / 0 / 0 (0) | 23.86 | 94.0–94.1 | 10.00 of 10.0 | 10.00 | 0 / 0 / 0 | – / 0 | 6–7 |
| `interference` | 50 | 3 | 0 / 0 / 0 / 0 / 0 (0) | 25.0 | 93.3–93.3 | 8.00 of 10.0 | 9.67 | 0 / 0 / 0 | – / 0 | 89–98 |
| `interference` | 100 | 3 | 0 / 0 / 0 / 0 / 0 (0) | 23.86 | 98.0–98.0 | 8.67 of 10.0 | 10.00 | 0 / 0 / 0 | – / 0 | 183–263 |
| `relay_loss` | 50 | 3 | 0 / 0 / 0 / 0 / 0 (0) | 25.0 | 67.1–84.0 | 9.33 of 10.0 | 9.67 | 3 / 0 / 0 | 625.2, 764.2 / 1 | 7–12 |
| `relay_loss` | 100 | 3 | 0 / 0 / 0 / 0 / 0 (0) | 23.86 | 95.7–98.0 | 10.00 of 10.0 | 10.00 | 3 / 0 / 0 | 668.1, 742.4 / 1 | 3–5 |

"off station": lost while entering the line (`enter`). In `combined` the two losses of a seed share a recovery
(D121 measures to the line's last short window), so a value appears twice.

## What it shows

1. **Hard-constraint events.** None outside the drops: 0 collisions, separation violations, fence exits, flat
   batteries and overtime sorties in the 66 other flights. **The drops:** flat 3–4 per flight (given up on purpose,
   07 D130; B02's check set 4 / 4 / 3 / 3) and **one non-tolerated overtime sortie in seven of the twelve flights**:
   every seed of `drop_rot1200` at 100 and of `drop_rot900` at 100, two seeds of `drop_rot900` at 50. B02's check set
   had one, in `drop_rot900` at 100 (`b02_worker7_20261118/check_f6/`). New: `drop_rot1200` at 100 and `drop_rot900`
   at 50, with the drop moved by up to 60 s and `uavsim`'s take-off delays.
2. **Closest pair at `R_COMM` 100: 23.69–24.50 m in every varied flight** (25.01 m without variation; 25.00 m at 50 in
   every flight). Above `R_SAFE` 20, so no violation; below the 25 m the design spaces for. It falls between two
   drones of consecutive launch turns (uav_15 / uav_16 at 529.4 s in seed 1). B09's `uavsim` flight 3 showed 24.94 m.
3. **Losses.** 54 losses in all: D121 recovery **never in 40**, 445–903 s in 14. Connectivity under losses at 50:
   `fail1` 68.7–82.2 %, `relay_loss` 67.1–84.0 %, `fail2` 56.3–77.0 %, `fail3` 57.6–61.2 %, `combined` 60.0–64.0 %
   (93.3 % without). At 100: 85.4–98.0 %.
4. **Loss alarms.** 2–7 in undisturbed flights; **89–263 under `interference`** and 9–15 under `gcs_outage`: the GCS
   judges live drones lost when its predicted route fails.
5. **Finds.** `endurance_drop` 5.33 of 10 at 50, 7.67 at 100; the late drops 7.33–8.00. `interference` costs 1.7 and
   1.3 reports inside 10 s at 50 and 100.
6. **Not yet measured:** `emergency_response_s` is empty in every `emergency` and `combined` flight (the sweep does
   not turn, step 5). `ber_1e-4` flies identically to `baseline` (every packet still arrives after retries).

## Order of steps 2–6 after this table (B04 decides alone)

1. **Step 4's late drops first** (hard-constraint events: non-tolerated overtime sorties in seven of twelve drop
   flights), with `gcs_outage` and `interference` (loss alarms 89–263, reports lost).
2. **Step 2, losses** (fault recovery 15 % + relay 20 %: recovery never in 40 of 54 losses, connectivity 56–84 % at
   50; the wreck on the return layer; false alarms, which step 4's `interference` result makes larger).
3. **Step 3, bit errors** (communication 25 %; nothing tested above 1e-4).
4. **Step 5, the emergency turn** (no metric logged at all).
5. **Step 6** (cut first if behind).

**Correction, 2026-11-18 (07 D142):** the step 1 figures for the twelve late-drop flights are **46 flat batteries** and **8 non-tolerated overtime sorties, one in each of 8 of the 12 flights** (every seed of `drop_rot1200` and `drop_rot900` at 100, seeds 1 and 2 of `drop_rot900` at 50), from `flights.jsonl` here. This file said 34 flat and "seven of the twelve"; the per-profile table above was right.
