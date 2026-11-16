# W2.1 — our autonomy flying 4 drones in the organisers' simulator (2026-11-16)

Plan step 05 W2.1, check 06 B6.5. First time our agents, GCS, safety layer and radio model
flew the organisers' fleet: `python3 -m cdawn.backends.uavsim.runner` inside the organisers'
container, on their reference scenario with `fleet.count` 4 and `gazebo.headless: true`.
Agents, `GCSBrain`, `SafetyLayer`, `Airspace` and `Network` are the twin's code, unchanged.

Parameters: `R_SAFE` 20 m and `R_COMM` 50 m (the organisers' defaults), `T_MAX_BATTERY`
**6 min** (shortened, an evaluator-adjustable value `[S20]`, so every drone completes a sortie in
a short run). No new take-off after 300 s of simulation time (`--launch-until 300`).

The organisers' image ships scipy 1.8 next to numpy 2.2.6, which cannot import; our autonomy
needs scipy, so scipy 1.15.3 is installed into a separate folder (`test/cdawn_deps`) put first on
our `PYTHONPATH` only (07 D56). Their tools are untouched.

| | Run 1 (`run1/`) | Run 2 (`run2/`), after the landing fix (`3eceaf9`) |
|---|---|---|
| Run log, layout seed | `cdawn_20261116T074133Z`, 844432552 | `cdawn_20261116T084542Z` |
| Archive sha256 (not committed, 07 D53) | `915f2bf5…c814331` | `08abbd4a…d9deb3c6a` |
| Take-offs, one at a time (s) | 28.4, 54.9, 79.4, 103.4 | 28.5, 53.0, 77.5, 103.5 |
| Sorties, runner's clock: take-off command to disarm (s) | 204, 348, 364, 393 | 207, 350, 363, 389 |
| **Airborne time, judges' view** (`uavsim review`, s), limit 360 | 194, 338, 354, **384** | 198, 339, 354, **381** |
| Reports at the GCS over our radio model | 1: marker 0, 1.6 m from the true plate, detected 237.0 s, received 261.9 s | 1: marker 7, 0.95 m from the true plate (also decoded by a second drone, merged by the GCS), detected 173.5 s, received **201.7 s (28 s later)** |
| Decodes (frames) | 8 | 45 |
| **On its own pad** (judges' pose log, `tools/uavsim_pad_check.py`) | **1 of 4**: offsets 2.18, 1.84, 1.41, 2.54 m (pad radius 1.6 m) | **4 of 4**: offsets 0.06, 0.06, 0.07, 0.03 m |
| **Closest two airborne drones** (`uavsim review`) | 21.0 m | **9.3 m < `R_SAFE` 20 m: hard-constraint violation** (drones 2 and 3, t = 185 s) |
| Max altitude | 66.1–89.8 m | 66.2–73.9 m |
| Camera frames received / dropped | 52 204 / 0 | 18 378 / 124 |
| Real-time factor | ≈ 0.33 | ≈ 0.33 |
| Run ended | at the 1500 s cap (end-of-run check bug, fixed in `3eceaf9`) | every drone disarmed on its pad, 492.5 s |

Note on sortie length: drone 3, the last to launch, was airborne **longer than `T_MAX_BATTERY`
in both runs** (384 s and 381 s against 360 s), by the judges' own count. The twin's sortie cap
(W3.2) holds in the twin but not here: the real landing (hold, centring, ArduCopter's LAND
descent) takes longer than the agents budget for, and the energy margin at a 6 min budget is
thin (critical-energy landings in both runs).

## Gate W2.1 (05): "4 drones take off in sequence, search, decode, report to the GCS process, land on their own pads"

**Met in run 2**, with two findings that are not part of this gate but are hard constraints
(CLAUDE.md §3.6) and must be fixed before any scored run (so W2.1 is not ready to be marked done
by a reviewer without them being planned):

1. **Separation, run 2: 9.3 m.** A head-on crossing at about 41 m: drone 2 ENROUTE leaving the
   apron airspace and descending from its outbound layer to search height; drone 3 in MULE
   (delivering data) climbing to its inbound layer. Closing speed about 20 m/s. With `R_COMM`
   50 m each drone hears the other's beacon only inside 50 m, about 2.5 s before closest approach,
   and ArduCopter needs 2–3 s to change velocity (W1.2: 90 % of 5 m/s in 2.25–3 s). The safety
   layer cannot react in time. The twin's kinematic model reacts faster, which is why the twin
   shows fewer and smaller violations (worst 13.7 m in w31). → W5.1, now first priority there.
2. **Sortie over the limit, both runs, drone 3** (384 s and 381 s airborne against 360 s). The
   landing takes longer in the real simulator than the agents' budget assumes. → W3.2 follow-up
   for the uavsim path: measure real landing time and feed it into the return trigger; re-test
   at the 20 min default too.

## Other findings

- **Altitude layers.** The agents' vertical layers (outbound, inbound, relay, spaced by
  `R_SAFE` + buffer) take drones to 66–90 m in transit. The camera cannot decode there
  (MAN §6: 12/30 at 35 m), so sites are flown over without a decode (judges' table: plates passed
  at 2.5 m and 2.7 m horizontally, but at 42 m and 59 m height). The twin's decode model hid this.
- **Connectivity at `R_COMM` 50 m** is as poor as the twin predicts: one return on lost contact,
  five or six MULE legs per run, the one report 28 s after detection (10 s rule `[S24]`). → W3.3.
- **GCS health false alarms**: 8–12 `drone_lost_detected` followed by `drone_recovered` per run,
  "silent while route expected": the GCS predicts a route that our radio model then does not
  give. → W4.4.
- **Speed**: 0.33× real time with 4 drones; GPU camera rendering gave no gain (memory note,
  docs/10 §2).

## Landing time against the agents' budget (added after the runs, `tools/uavsim_landing_times.py`)

`landing_times.json`, from both runs' `events.jsonl`. "Budget" is what `return_energy_j` allows
from the hold point to touchdown (crossing at `vehicle.land_speed_mps`, the agent's descent
profile at `vehicle.descent_max_mps`); `policy.landing_reserve_s` (20 s) comes on top.

| Run, drone | Sortie (s), limit 360 | Over (s) | Return to hold (s) | Wait at hold (s) | LANDING → disarm (s) | Budget (s) | of which centring / ArduCopter LAND (s) | Landing cleared by |
|---|---|---|---|---|---|---|---|---|
| 1, 0 | 204 | — | 43 | 25 | 57 | 25 | — / 5.5 | decentralised |
| 1, 1 | 348 | — | 60 | 0 | 55 | 25 | — / 5.2 | critical energy |
| 1, 2 | 364 | **4** | 65 | 6 | 79 | 23 | — / 4.8 | critical energy |
| 1, 3 | 393 | **33** | 32 | 17 | 82 | 23 | — / 6.0 | emergency |
| 2, 0 | 207 | — | 42 | 25 | 61 | 25 | 3.5 / 5.8 | decentralised |
| 2, 1 | 350 | — | 65 | 2 | 63 | 23 | 4.8 / 6.2 | critical energy |
| 2, 2 | 363 | **3** | 58 | 2 | 114 | 22 | 4.2 / 5.2 | GCS clearance |
| 2, 3 | 389 | **29** | 29 | 46 | 102 | 23 | 4.2 / 5.5 | critical energy |

(Runner's clock, take-off command to disarm; the judges' airborne times are a few seconds shorter.)

**Real landings take 55–114 s against a 22–25 s budget.** Centring (3.5–4.8 s) and ArduCopter's
LAND from 1.5 m (4.8–6.2 s) are small. The time goes into getting from the hold point to low over
the pad, for two reasons, both visible in `run2/events.jsonl`:

1. **Landings on neighbouring pads push each other away.** Run 2, drone 2: over its pad 15–20 s
   into LANDING, then drone 1 (critical energy, landing on the pad 6 m away) came within 26–44 m
   and the safety layer, holding `R_SAFE` 20 m between airborne drones as the judges' rule
   requires `[S47]`, moved drone 2 out to 37 m for about 60 s until drone 1 was down. With pads
   6 m apart and `R_SAFE` 20 m, **only one drone can be landing near the apron at a time**, and the
   energy budget does not include waiting for the others.
2. **The final descent is slow on ArduCopter.** The agent descends only while within 1 m of its
   pad (`agent.py`, LANDING branch); the real drone wanders 1–2 m, so the descent from about 8 m
   took about 20 s (run 2, drone 2, 86–106 s after LANDING), against about 10 s budgeted.

Consequence: the apron lands about **one drone per minute**. That bounds how many drones can
rotate through battery swaps (fleet size, W5.3), and every return trigger must include the
expected wait for the drones ahead of it, not only the drone's own landing.

## Files

`landing_times.json` (table above). `run1/`, `run2/`: `events.jsonl` (everything the runner, agents and GCS logged), `pad_check.json`,
`tracks.png`. Archives, frames and the full output folders are kept outside the repo.
