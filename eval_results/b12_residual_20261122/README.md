# B12 gate flights: search beyond the chain (07 D211) — twin only

Twin, macOS arm64, 2026-11-22. **Before** = `prostle-main` at `f6d5fe4` (B11 merged), flown from its own checkout;
**B12** = branch `b12` (this folder's code). Same seeds, same cases, same driver for both. No `uavsim` number here.

| File | What |
|---|---|
| `fly_b12.py` | one flight: a case, a seed, a disturbance profile; set up as the console's New run (B11's `fly_param.py`) |
| `run_set.sh`, `jobs.txt` | the 170 flights (85 pairs), 8 at a time; `jobs.txt` names the two checkouts by role |
| `records/*.json` | one record per flight: metrics (`cdawn.eval.metrics`), closest pair, event hash, B12 events, every site and whether the GCS had it before mission end |
| `summarise.py` → `summary.md` | the gate tables, per case and seed |
| `verify_all.txt` | `python tools/verify_all.py` on the final code (G7) |
| `reach_b12.py`, `.txt` | G3's re-run on the organisers' site placement (`place_rois`, upstream `a09359a`), before and after B12 (below) |

Reproduce: `bash run_set.sh <out> 8 < jobs.txt` with the two checkouts in place of the role names, then
`python summarise.py <out>` from the B12 repo root.

## Results (twin)

| Case (seeds) | Sites delivered before mission end, mean: before → B12 | Connectivity %: before → B12 | Hard-constraint events (both) |
|---|---|---|---|
| `R_COMM` 50 defaults (1–20), G3/G4 | 9.25 → **10.00** | 93.73 → 92.03 (−1.70) | 0; closest pair 25.00 m |
| `R_COMM` 50, `fail1` (1–20), G3/G4 | 9.25 → **9.95** | 87.74 → 86.18 (−1.56) | 0; 25.00 m |
| `R_COMM` 100 (1–20), G2 | 10.00 → 10.00, **20 of 20 flights event-for-event identical** | 97.84 → 97.84 | 0; 25.00 m |
| `R_COMM` 75 (1–5), G5 | 9.80 → 10.00 | 96.60 → 95.90 | 0; 25.01 m |
| `T_MAX_BATTERY` 900 s at 50 (1–5), G5 | 6.20 → **8.20** | 92.90 → 91.56 | 0; 25.01 m |
| `R_SAFE` 25 at 50 (1–5), G5 | 10.00 → 10.00 (no excursion fits; none flown) | 89.33 → 89.33 | 0; 30.04 m |
| `R_COMM` 100 → 50 at 600 s (1–5), G6 | 9.00 → 9.00 (area recomputed at the change; no order while the successor line waits) | 35.06 → 35.06 | 0; 25.00 m |
| `T_MAX_BATTERY` 1200 → 900 s at 600 s (1–5), G6 | 7.40 → **9.60** | 95.19 → 92.30 (−2.89) | 0; 25.00 m |

- Sites outside the start plan's reach (`residual.uncovered`, analysis only): `R_COMM` 50 defaults 18 spawned, delivered
  3 before and **18** with B12; `fail1` 3 → 17; `T_MAX` 900 s 1 → 11 of 20.
- Per seed at `R_COMM` 50 defaults, B12 minus before: 0, 2, 1, 0, 0, 0, 1, 2, 1, 3, 0, 2, 1, 0, 0, 0, 0, 0, 1, 1 (seeds
  1–20). No seed delivers fewer.
- Reports inside 10 s: unchanged in every case (9.25 and 8.75 at `R_COMM` 50). The excursion's sites are delivered
  late (detected over the uncovered area after 2000 s, sent from the report point), so spawn → detect rises (166 →
  253 s at the defaults). They count for completion (02 §4) and not for the 10 s deadline.
- Every excursion at 50 came down on a checked open-ground spot (40 drones in 20 flights; `drones on open ground`).
- The five `T_MAX` 1200 → 900 flights with B12 were flown again after the shared-spot fix (both pieces had been ordered
  in one cycle onto the same spot, (-374, 100); now (-374, 100) and (-324, 100)); their numbers did not change. No
  other flight ordered two pieces in one cycle, so no other flight is changed by that fix.
- The `T_MAX` 1200 → 900 change costs 2.89 points of connectivity: G4's 2-point limit is for the `R_COMM` 50 flights
  above (1.70, 1.56), G6 asserts G1 only. Reported, not hidden.

## G3 on the organisers' site placement (estimate)

`reach_b12.py`: 500 layouts from the organisers' `place_rois` (upstream `uavsim` at the pinned `a09359a`, a local copy
of the clone `tools/check_upstream.py` keeps; `world.py` is unchanged from `a09359a` to upstream HEAD `0875e3e`), the
same 19-vehicle manifest and seeds as `eval_results/b12_corner_20261122/reach_settings.py`. Spatial reach only.

| Setting (fleet 19) | Sites in reach, mean of 10: before → B12 | All 10 in reach | Why |
|---|---|---|---|
| `R_COMM` 100 | 10.00 → 10.00 | 100 % → 100 % | nothing uncovered |
| `R_COMM` 75 | 9.75 → **10.00** | 76.2 % → 100 % | 1 piece, 1 lane |
| `R_COMM` 60 | 9.57 → **9.87** | 64.4 % → 88.4 % | 1 piece, 4 lanes |
| `R_COMM` 50 (defaults) | 8.68 → **9.82** | 21.6 % → 83.6 % | 1 piece, 6 lanes |
| `R_COMM` 50, `T_MAX` 900 s | 5.63 → **9.47** | 0.2 % → 57.0 % | 2 pieces, 4 of 6 lanes |
| `R_COMM` 50, `R_SAFE` 25 | 9.44 → 9.44 | 55.6 % → 55.6 % | no report point in range |
| `R_COMM` 40 | 8.59 → 8.59 | 19.8 % → 19.8 % | no report point in range (B11 flies the next range's line) |
| `R_COMM` 30 | 8.59 → 8.59 | 19.8 % → 19.8 % | as 40 |

"Before" takes the line from the schedule (B11's stretched hops and start ranges count), so the 40 and 30 rows fly a
line where the earlier `reach_settings.txt` had none. The rule counts only search slots as covering, as that script
does; B12's uncovered area counts every chain point (a relay's camera sees a site in the twin), which is why "after"
stays under 10 at `R_COMM` 60 and 50 where every lane is flown. Where the GCS's range clears no point off the pads,
gate and entry (`R_SAFE` 25: a separation is 30 m, and the best point in range keeps 25.8 m from the pads; `R_COMM` 40
and 30: the range is too short), nothing is ordered.

## Event hash

`event_sha256` hashes every event and judge record without wall-clock and provenance fields (`wall_s`, `wall_start_utc`,
paths, git). `wall_start_utc` was added to that list after the first set: before it, two flights matched only when
they started in the same second (1 of 20 at `R_COMM` 100). The `R_COMM` 100 pairs were flown again with it (20 of 20
identical); the other cases' hashes still include the start time, so their "identical" counts in `summary.md` mean
nothing (their flights differ in any case: B12 logs `residual_area` there).

## Not done here

- G8 (`uavsim`): in B05's queue.
