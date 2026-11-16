# STATUS — where the project stands

Last updated: **2026-11-16** · code at `5e20fee` (brief B01) · **16 days to the
02 Dec 2026 deadline** · next checkpoint: **2026-11-18** (05 §2).

## Now

| | |
|---|---|
| **Do first** | **W0.1**: send the two-question e-mail (`docs/drafts/organiser_email.md`) from the team leader's address. **Not sent.** The simulator machine is **connected and verified** (2026-11-16): a GPU workstation (x86-64, 24 cores, 64 GB RAM, RTX A4000 16 GB, Ubuntu 24.04 host, Docker only, no host installs, campus network only, no display so Gazebo runs headless). Connection details are with the user, not in this repo. |
| **In progress** | **Brief B01** (`docs/briefs/B01_twin_baseline_fixes.md`): Gates run 2026-11-16 for W3.2 sortie cap (`eval_results/w32_20261116`), W3.1 RGB-only mirror and its baseline (`eval_results/w31_20261116`, 08 §1b), W3.0 Docker image (`eval_results/w30_20261116`). **Done, awaiting review** |
| **Next, in parallel** | **Review** (Fable) of B01 and of W1.1–W2.1, then brief B02 for **W3.3** the connected sweep line. Hard-constraint findings from W2.1 to plan: separation 9.3 m and a sortie over `T_MAX_BATTERY` in the organisers' simulator (`eval_results/uavsim_w21_20261116/`) |
| **Blocked** | W8 needs the Stage 2 report template, which no session has seen since 2026-11-08 (05 W0.4). W1, W2, W9 are no longer blocked: the machine runs the organisers' container. |

## What works (built, with evidence)

- Twin simulator, autonomy stack, comms model, console, batch harness. `python -m pytest -q`:
  **118 passed** (2026-11-16, macOS arm64, Python 3.13.4; the `uavsim` backend tests also pass in the organisers' container).
- The 500 m mirror carries the RGB camera only, like the organisers' drone (W3.1, awaiting review).
- Sortie cap (W3.2, awaiting review): 30 runs, longest sortie **18.96 min**, 0 over `T_MAX_BATTERY`
  including the drop to 15 min; 0 flat batteries (`eval_results/w32_20261116`).
- Batch log folders carry profile and parameters (W6.1, awaiting review).
- Docker image for the console, tests and batch runner; builds for arm64 and amd64 (W3.0, awaiting
  review; `eval_results/w30_20261116`). Not yet built on a clean x86-64 machine.
- RGB-only 500 m baseline, 50 runs (`eval_results/w31_20261116`, 08 §1b): finds 9.9 / 9.8 of ≈ 10.2.
- Console runs a live mission at 52 fps with no script errors (2026-11-15, built-in browser pane,
  about 800 × 600; not yet measured at 1080p).
- The organisers' container runs on our simulator machine, headless: real-time factor 1.00 with one drone, camera ≈ 9.8 Hz (W1.1, `eval_results/uavsim_w11_20261116/`).
- **Our code flies in the organisers' simulator** (W1.2, awaiting review): `cdawn/backends/uavsim/link.py` flew one drone round a 40 m square and landed it 0.25 m from its spawn point (pad radius 1.6 m) by the judges' own pose log; autopilot position within 0.22 m of truth (`eval_results/uavsim_w12_20261116/`).
- **Our swarm flies the organisers' fleet** (W2.1, awaiting review): 4 drones, our unchanged agents, GCS and radio model; sequenced take-offs, search, a report delivered over the radio model, all 4 back on their own pads within 0.07 m (`eval_results/uavsim_w21_20261116/`, run 2).
- **Decode rate measured on real frames** (W1.5, two markers, awaiting review): 15 m reliable; 20 m seen on every pass, 0.59–0.99 per frame depending on the marker, full footprint width usable (one marker); above 20 m unproven (one marker: 25 m 2–8 %, 30 m 0 %); speed does not matter (`eval_results/uavsim_w15_20261116/`). **The twin's decode model is optimistic above 20 m**: re-fit is the reviewer's call; more markers at 20–25 m first.
- **It finds and locates markers on real frames** (W1.3–W1.4, awaiting review): searching with no site knowledge, one drone decoded 3 of the 3 markers it flew over, 0 wrong ids, hover estimate 0.06–0.07 m from the true plate, every decode median 0.20 m (`eval_results/uavsim_w14_20261116/`).
- Organiser repos unchanged since the pinned commits (`uavsim@a09359a`, `meity@d42d39e`, 2026-11-15).
- 500 m world, 8 drones, 25 runs per range (`eval_results/d40_20261114/b500`): **9.6–9.8 of 10
  sites found** under every tested disturbance; **0 collisions, 0 flat batteries, 0 geofence exits**.

## What does not (measured)

| Problem | Evidence | Fixed by |
|---|---|---|
| **In the organisers' simulator: separation 9.3 m (< `R_SAFE` 20) and the last drone airborne 381–384 s against a 360 s `T_MAX_BATTERY`** (4 drones, `R_COMM` 50). Real landings take 55–114 s against a 22–25 s budget: concurrent landings on neighbouring pads push each other away (`R_SAFE` 20 m, pads 6 m), so the apron lands about one drone a minute. Transit layers at 66–90 m, too high to decode. A report took 28 s. 0.33× real time | `eval_results/uavsim_w21_20261116/` | W5.1, W3.2 follow-up, W3.3 |
| No failure injection or control panel on the real fleet; the scipy fix is not yet in a hand-in script | — | W2.2–W2.5 |
| Connectivity 15 % at `R_COMM` 50, 43 % at 100 (RGB-only baseline) | w31 batch | W3.3 |
| Reports inside 10 s: 0 of 10 at `R_COMM` 50, about 3 of 10 at 100 | d40 batch | W3.3, W4 |
| Appearance → detection 200–390 s | d40 batch | W3.3 |
| Recovery after failures 245–400 s at `R_COMM` 50 | d40 batch | W3.3, W4 |
| Separation below `R_SAFE` in 6 of 50 runs, worst 13.7 m (RGB-only baseline); 1 of 30 in w32 (two drones landing on the apron at once, 15.9 m) | `eval_results/w31_20261116`, `w32_20261116` | W5 |
| Bit-error rate tested only up to 1e-4; no error coding, 1 KB image chunks | `scenarios/eval_profiles.yaml`, `cdawn/comms` | W4 |
| GCS outage, interference, relay loss, emergency never batch-tested (endurance drop: first batch 2026-11-16, w32); no packet-loss or link-cut input | same | W4, W6 |
| Emergency response time and "all UAVs home at the end of the allotted time" are not measured `[S58]` | `cdawn/eval/metrics.py` | W4.6 |
| Report, demo video, reproducibility steps not started | — | W8 |

## Open points about the rules

Nine open points are listed in 00 §5 with the stricter reading we build for. Only two go to the
organisers (07 D48): the standardised log format they promised `[S33][S58]`, and how long a UAV
must stay on its pad before relaunching. The e-mail is drafted, not sent.

Still owed by the organisers to every team: that log format, and the submission link and
instructions promised about a week before the deadline `[S53]`.

## Handoff notes

- 2026-11-16 (Opus, while the reviewer was out): the ubuntu track from 05 and docs/10, no brief:
  W1.1–W1.4, W2.1, a landing-time analysis and W1.5 run 1, all **awaiting review**; evidence in
  `eval_results/uavsim_w1*_20261116/`, `uavsim_w21_20261116/`. Open: the W2.1 hard-constraint
  findings, the decode re-fit decision (measure more markers at 20–25 m first). The simulator machine is reachable
  only from the campus network; long runs there go through one SSH session, so the Mac must not
  sleep or change network during a run.

- 2026-11-15: docs restructured (07 D41–D47). No autonomy code was changed.
- **Build on the existing code; do not restart.** The autonomy, comms model, console, batch
  harness and audits are reused as they are; what is missing is a backend, a Docker image, one
  planner mode and the fixes listed above (00 §3). The plan of record is `docs/05_PLAN.md`; the old
  phase list and "what is left" list are folded into it.
- The sweep-line numbers in 00 §4 are **estimates from geometry**, not results. W3.3 measures them.
- The team's development Mac is arm64: the organisers' amd64 Gazebo image is not practical there.
