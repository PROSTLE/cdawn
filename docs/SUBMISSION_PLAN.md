# Submission plan: from now to the hand-in (2026-12-02)

Written 2026-11-29 19:45 IST. One page that says what is left, in what order, and why. Times are **estimates** unless a
log path is given. Details live where they already are: the `uavsim` queue in [FLIGHTS_PENDING.md](FLIGHTS_PENDING.md),
the hand-in list and report outline in [09](09_REPORT_AND_HANDIN.md), the video in [DEMO_VIDEO.md](DEMO_VIDEO.md).
Update this page as items close; delete lines that are done rather than letting it grow.

## 1. What wins (what the judges read)

- **Scored world: the 1 km forest** (03 S69, C13). They run our code in their 1 km world and judge it from the logs.
  Every headline number in the report and video is 1 km, `uavsim` first, twin second.
- **Settled 2026-11-30 (03 S73, the organisers' reply): Stage 2 is the 1 km forest at R_COMM 100 only.** 500 m was a
  reference; no 500 m tables, flights or video. Lead every table with R_COMM 100; other R_COMM values are robustness.
  Only the team leader writes to the organisers, and the hand-in goes from that address. Before: **Which world Stage 2 is judged on is not settled beyond doubt, so cover both properly.** The Stage 2 FAQ says
  500 m, "not 1 km" (03 S29). `uavsim`'s author answered "the final evaluation will happen on the 1km by 1km forest
  region" when asked about "Stage 2 and the finale" (S69), and the simulator itself moved to 1 km (S68). "Final
  evaluation" could mean the finale only. Hedge, because it costs little: the report and video give **each world its
  own results**, with 1 km first (the latest word and the current simulator), 500 m second, and the same tables for
  both. The code has no branch on area size, so the same commit flies both. That is also evidence that nothing is
  hardcoded, which helps for the unseen finale scenario (template §14). Label every number with its world. Do not
  call 500 m "better": it is a smaller world. **Ask the organisers** (one line, from the team leader's address) which
  world Stage 2 is judged on; whatever they answer, the report already covers it.
- **The template leads with "results under disturbance"** (§1) and wants each disturbance's detection, response,
  recovery time and mission impact (§7). It also wants mean ± std over repetitions (§10) and a robustness plot against
  1, 2 and 3 failures (§7.3). `uavsim` gives one flight per scenario, so the spread and the plot come from the twin;
  the `uavsim` flights confirm them.
- **Hard constraints are zero-tolerance** (CLAUDE.md §3.6). The report states minimum separation and collisions
  across all scenarios (§8), so Q4's 12.79 m is reported with its cause, the fix (07 D262) and the re-fly.

## 2. Hand-in commit

**`9a820cc`** (the user, 2 Dec; 07 D272): `28a8ae8` plus console and replay-tool changes only (07 D267–D269, D271). Before: `79e6f5f` (07 D270), the same without D271's `web/` files.
Nothing a flight runs differs, so `28a8ae8`'s twin gates and its `uavsim` flights (`b100`, `q3h`) stand for it; this
prints nothing:

```bash
git diff --stat 28a8ae8 9a820cc -- cdawn ':!cdawn/server' scenarios scripts Dockerfile requirements.txt requirements-uavsim.txt
```

Full suite on `64674b5` (`9a820cc` differs from it in three `web/` files; the tests that read `web/` pass on it): 817 passed, 3 skipped, 1 xfailed (06 §D). **The flights' own records name `28a8ae8`**, so the report says: flown on
`28a8ae8`; the submitted commit differs from it only in the console and the replay tool. Commits after `9a820cc` may
carry docs and evidence only: tag the last one, and first check that the line above, with the tag in place of
`9a820cc`, still prints nothing and that `git diff --stat 9a820cc <tag> -- cdawn web tools` does too. If `28a8ae8`'s
`b100` fails its checks, this choice is reopened with it.

Before: **`28a8ae8`** (the user, 1 Dec 18:20 IST): main after the merge of `climbout-fix`, `35b0e74` plus the climb over its own pad (07 D265) and bridge / refill legs inside the organisers' geofence (07 D266); twin gates in `eval_results/climbout_fix_20261201/` (160 flights and 40 emergency flights, 0 hard-constraint events, 0 drones outside). `b100` re-flies on it as the hand-in log (row 2 below); `q3e` on `35b0e74` was stopped for it and is kept, partial, as the dispatch's `uavsim` evidence (`eval_results/uavsim_q3e_partial_20261201/`). Before: **Decided on the morning of 2 Dec, after `q3e` lands (send day moved, the user 2026-12-01 04:10 IST): `35b0e74` if `q3e`
passes; if it fails, `91f002d`, and the report says that `b100`, the hand-in log, flew `35b0e74`, which makes the same
decisions with no emergency mark (twin gate 2), so its COMMIT file is not the hand-in commit.** `35b0e74` = `91f002d` plus the emergency dispatch
(07 D264, twin gates in `eval_results/emergency_dispatch_20261201/`); with no emergency mark it decides exactly as
`91f002d` (24 of 24 twin flights identical), so `b100`, the hand-in log, flies `35b0e74` and stands for either commit.
`q3e` (q3f's flight on `35b0e74`) gives the dispatch verdict in `uavsim` about 2 Dec 02:00–04:00 IST. Before:
**`91f002d`** (2026-11-30 evening): `81beeb5` plus the organisers' geofence (forest + corridor + GCS apron, their e-mail
of 30 Nov, 03 S72, 07 D263) and the R_COMM 100 default. Later commits are docs and evidence only. Before: `81beeb5`
(the user, 2026-11-29), which Q3, Q7 and the first Q4 re-fly flew; under the new fence those flights leave it (Q7: 16
drones, up to 24 m), so every claim of "none left the geofence" rests on `91f002d`'s flights and twin batch.
If flight code changes again, the hand-in commit and the flights that prove it must move together.

## 3. `uavsim` flights (one at a time, on the university machine, about 11 h each at 1 km)

| Order | Flight | World | Code | Proves (template §) | Status / end (estimate, IST) |
|---|---|---|---|---|---|
| done | Q0 refusal at R_COMM 40 | 1 km | `352382e` | infeasible input refused cleanly, **on the pre-B15 code only**: the hand-in code does not refuse it: since B15-9 (`9db3ce0`) a start range with no line flies the partial line of a higher range whose hop still closes, so R_COMM 40 on 1 km flies the R_COMM 45 line (twin, seed 1: 4 of 10 sites, 0 hard-constraint events; not flown in `uavsim`); the report cites Q0 for `352382e`, not for the hand-in code | passed; its mission log check failed (no `start` record), fixed by 07 D258 in logging only, not re-flown |
| done | Q2 live T_MAX drop | 1 km | `352382e` | live parameter change (§7) | passed |
| done | Q1 comms outage + bit errors + new region | 1 km | `d7b3d0d` | three of the four §7 disturbances | passed |
| done | M1 B15 merge, undisturbed | 1 km | `477d5e4` | baseline on the merge | passed every hard-constraint check: 10 sites, 6 inside 10 s, closest pair 24.94 m |
| done | Q4 R_SAFE 15 | 1 km | `1547526` | safety (§8) | **failed: 12.79 m < 15** (`eval_results/uavsim_q4_20261129/`); fixed by D262 |
| done | Q5 T_MAX 10 → 20 live | 1 km | `1547526` | live parameter change (§7) | passed, closest pair 24.21 m |
| done | Q3 two switch-offs | 1 km | `81beeb5` | — | flew undisturbed (both injects refused: line entries, not drone names); 9 of 10 sites, 24.99 m; an R_COMM 100 result on the old code |
| done | **Q7** undisturbed R_COMM 50 | 1 km | `81beeb5` | R_COMM 50 result (§10) | passed: 10 of 10 sites, 24.9 m, H4, battery and log checks; **left the new fence** (16 drones, up to 24 m), flown before it was clarified |
| done | **`q3f`**: outage + 2 switch-offs + packet loss + new region, R_COMM 100 | 1 km | `91f002d` | all four §7 disturbances; fence in `uavsim` | **passed** (`eval_results/uavsim_q3f_20261201/`): 9 of 10 sites, 7 inside 10 s, closest pair 23.49 m, 0 drones outside the fence, every inject applied, pad and mission log checks pass |
| done | **`b100`** (first): undisturbed R_COMM 100 (the organisers' default) | 1 km | **`35b0e74`** (re-pointed from `91f002d` 1 Dec 03:51; no mark, so the same decisions) | **the hand-in log**; §10 baseline column; fence (§8, §10) | **passed** 1 Dec 13:12 IST (`eval_results/uavsim_b100_20261201/`): 9 of 10 sites, closest pair 24.77 m, 0 drones outside the fence, pad and mission log checks pass |
| stopped | **`q3e`**: q3f's exact flight (same inject, params) | 1 km | `35b0e74` | the emergency dispatch (07 D264) in `uavsim`, side by side with q3f (§7 new region) | **stopped on purpose** 1 Dec 18:21 IST at mission time about 1751 s, for `b100` on `28a8ae8`; kept as dispatch evidence (`eval_results/uavsim_q3e_partial_20261201/`): gimbal_18 dispatched, within 20 m of the region 122.5 s after the mark (q3f 464.6 s), 24.36 m, 0 drones outside |
| 4 | **`b100`** on the hand-in flight code | 1 km | **`28a8ae8`** | **the hand-in log** (the commit handed in, `9a820cc`, differs only in the console and the replay tool, §2); §10 baseline column; fence | **passed** 2 Dec 03:14 IST (`eval_results/uavsim_b100_28a8ae8_20261202/`): 9 of 10 sites, 8 inside 10 s, closest pair 24.94 m, 0 drones outside the fence, pad and mission log checks pass. Before: flying since 1 Dec 18:29 IST |
| 5 | **`q3h`**: q3f's exact flight (same inject, params) | 1 km | **`28a8ae8`** | all four §7 disturbances and D266's bridge-leg fence rule on the code handed in (§7, §8); does not gate the morning send | **passed** 2 Dec 12:23 IST (`eval_results/uavsim_q3h_20261202/`): every inject applied, 9 of 10 sites, 9 inside 10 s, 24.96 m, 0 drones outside the fence; the emergency dispatch fired in `uavsim` (region within 20 m 297.6 s after the mark, q3f 464.6 s), unlike the twin dry run. Before: flying since 2 Dec 03:16 IST; lands about 2 Dec 12:00–14:00 IST (estimate). Twin dry run clean (`eval_results/q3h_twin_20261201/`): 0 hard-constraint events, 0 drones outside, 25.00 m; no dispatch at R_COMM 100 (as `91f002d`) |
| dropped | `q4r`: R_SAFE 15, R_COMM 100 | 1 km | `91f002d` | D262 at R_SAFE 15 (§8) | dropped 1 Dec 03:52 (does not fit before 2 Dec); R_SAFE 15 stays twin-only on the hand-in code (16.69 m, 0 events) |
| dropped | Q9 500 m, Q6 R_SAFE 25 | — | — | — | the 30 Nov e-mail gives the 1 km forest; Q6 does not fit |

Each flight starts 60 s after the one before it ends, pass or fail: q3f → b100 → q3e (stopped) → b100 on `28a8ae8` → q3h on `28a8ae8` (before: q3f → b100 → q4r). Judge every archive with
`tools/uavsim_fence_check.py` as well as the checks of FLIGHTS_PENDING.

**Disturbances on 500 m:** in the twin (T4), not in `uavsim`. Repeating Q1–Q3 on 500 m would take about 15 h of machine
time that does not exist before the hand-in. The 500 m `uavsim` flights from before 2026-11-24 (older code, B05 and
earlier) can be cited as behaviour on 500 m, labelled with their commit.

**After each flight:** copy the archive to `../uavsim_runs/`; into `eval_results/uavsim_<flight>_<date>/` the judge
output, the check files and **`events.jsonl.gz`** (what `tools/replay_uavsim.py` replays for the video); the camera
frames (`mission_log/images/`, about 30 MB) to `../uavsim_runs/<out>_mission_log/`; then mark its row. Check that the hand-in flight Q7 passes `mission_log_check.py` (Q0's failed before D258; M1's passed).

## 4. Twin runs (on the Mac, shared: watch the load and the disk)

**T3 + the §7 sets re-flown on the hand-in `747332d` (= main `28a8ae8`; later main commits touch only the console): done** (93 flights, `eval_results/final_rerun_747332d_20261201/`: 0 hard-constraint events, 0 drones outside the fence, the 3 R_COMM 40 / R_SAFE 35 flights refused by design; 1 Dec 20:32 IST). Quote these. `eval_results/final_rerun_35b0e74_20261201/` is the **fallback only, not the hand-in** (two R_SAFE 25 breaches, fixed by D265); quote it only if the hand-in falls back to `35b0e74`. `b100` in `uavsim` flies `28a8ae8` (§3).

**T1 + T2 re-flown on `91f002d`: done** (160 flights, `eval_results/final_91f_20261130/`: 10/10 sites in each, 0 hard-constraint events, 0 drones outside the fence; 1 Dec 04:03 IST). Set-up (2026-11-30 evening, `../final_twin_91f_20261130/`, `run.sh`): seeds 1–10, R_COMM 50 and
100, all 8 profiles (baseline, fail1–3, gcs_outage, ber_1e-4, emergency, combined), every pose judged against the
organisers' fence (`eval_results/geofence_20261130/fence_watch.py`); about 6.5 h with 4 workers. These replace the
`81beeb5` records of `eval_results/final_20261129/` in §10 and §7.3. T3–T5 stay on `81beeb5`, labelled with it.
Before: all on `81beeb5`, `--duration 3500` or longer. The end of the line runs to about 3450 s, and the 2400 s default hid
Q4's breach (07 D262). Nothing to `--keep-logs` (disk). Each is labelled twin in every table.

| # | Batch | World | Profiles / settings | Seeds | Feeds |
|---|---|---|---|---|---|
| T1 | **Final metric batch** | 1 km | baseline, fail1, fail3, ber_1e-4, combined at R_COMM 50 and 100 | 1–10 | §10 table (mean ± std), §7 table |
| T2 | **Robustness curve** | 1 km | baseline (0), fail1, fail2, fail3 (check the batch accepts `fail2`) at R_COMM 50 | 1–10 | §7.3 plot: sites, inside 10 s and route to the mast against failures |
| T3 | **Evaluator settings sweep** (S22: they change R_SAFE, R_COMM, T_MAX) | 1 km | R_COMM 40, 50, 75, 100 · R_SAFE 15, 20, 25 · T_MAX 8, 10, 20 | 1–3 | §9, §11: the plan adapts, 0 hard-constraint events; R_COMM 40 flies the R_COMM 45 line (B15-9), T_MAX 8 at R_COMM 50 is the clean refusal on the hand-in code |
| T4 | **The same metric batch as T1** | 500 m | as T1, fleet 20 | 1–10 | the 500 m column of the §10 and §7 tables (the twin's 500 m flights are a few times faster than 1 km) |
| T5 | Fixed-role baseline against ours (only if it still runs) | 1 km | baseline, fail1 | 1–5 | §12 innovation, video closing table |

Order: T1, T4 and T2 first (the report's tables for both worlds), then T3, then T5 if time allows.
Each batch takes hours: start them the moment the report session begins.

## 5. Report (template: `../organiser_docs/stage2_report_template.docx`, never in the repository)

- **Status, 2026-12-01 23:00 IST: full report** (`docs/report/STAGE2_REPORT.md`), twin numbers on `747332d`, `uavsim` numbers recomputed from each flight's archive. Build: `docs/report/build.sh <python>` → `../report_out/Hackatoons_Stage2_Report.pdf`. Figures 3, 4 and 8 are `q3f` and Figure 5 is the first `b100`, on purpose: they do not switch (captions name the code). **When `b100` (then `q3h`) on `28a8ae8` lands:** put its `events.jsonl.gz` and an `archive.txt` (one line, `hackatoons_<UTC>.tar.gz`, the file being in `../uavsim_runs/`) in `eval_results/uavsim_b100_28a8ae8_20261202/` (`eval_results/uavsim_q3h_20261202/`), run `build.sh`, then read §1, §7, §10 and §11.2 once: figures, Table 9.2, Table 10.1 and the in-text numbers switch over by themselves, statements written about q3f do not. Still `[TO FILL]`: cover, team, repository and tag, licence, Docker digest, video link. Before: **draft v1 written 2026-12-01** (`docs/report/STAGE2_REPORT.md`, every template section 1–16; figures and the §10 table in the template's rows made by `docs/report/make_assets.py` from `final_91f_20261130/`); pending data marked `[TO FILL]` (q3f, b100, q3e, re-flown twin plots and T3, video, cover and team). Before: **nothing drafted** (09, 2026-11-29). This is the largest open item. A session for it was proposed on
  2026-11-29 ("Draft the Stage 2 report on the organisers' template (B07)").
- Map every template row to a source before writing. §10's rows: completion rate and time, priority-weighted score,
  PDR, latency, connectivity availability, downtime, relay reallocations, recovery time, network reconfiguration
  efficiency, performance after failures, collisions, min separation (03 S30). Check that each one is computed by our
  logs or `cdawn/eval/metrics.py`; anything missing is either computed now or stated as not measured.
- Write the text as Markdown in the repository, pour it into the template on 1 Dec, export a PDF.
- Fill the results last (Q7 lands about 20:00 on 30 Nov; the Q4 re-fly about 07:00 on 1 Dec).

## 6. Other hand-in items (09 §1)

| Item | Status |
|---|---|
| Reproducibility instructions | **written but not committed**: `docs/RUN_IN_UAVSIM.md` and `scripts/run_uavsim.sh`, `uavsim_flight.sh`, `uavsim_console.sh` sit uncommitted in `../cdawn_runguide` (session "Hand-in run guide + Q5 row update"). Finish, check and push them |
| Docker environment (S59) | `Dockerfile` in the repository; build it once on the hand-in commit and note the digest |
| Simulation logs (S71) | `b100`'s archive (the hand-in log, flown on `28a8ae8`, §2; before: `91f002d`, Q7's) unmodified with its SHA-256, the mission log beside it; the other flights as supporting logs |
| Source code | the repository at `9a820cc` or a later docs-and-evidence-only commit (tag it after the check in §2; before: `79e6f5f`, `28a8ae8`, `91f002d`, `81beeb5`), run scripts included |
| Demo video | plan in [DEMO_VIDEO.md](DEMO_VIDEO.md); record on 1 Dec from finished flights |
| Send | by e-mail from the team leader's address to the address in the template (03 S39); **plan to send on the morning of 2 Dec** (about 06:00–10:00 IST, after `b100` on `28a8ae8` is checked; before: `q3e`; the user, 2026-12-01). The template says "On or before 02 December 2026" with no time of day; the team leader may ask the organisers the closing time. Before: 1 Dec evening |

## 7. Calendar (estimate, IST)

| When | What |
|---|---|
| 29 Nov evening | start T1, T4 and T2; start the report session; commit the run guide; Q5 ends, Q3 starts |
| 30 Nov | Q3 results in the morning; draft report §1–§9 and §11–§16; T3 |
| 30 Nov 20:00 | Q7 (hand-in log) lands: check it, then fill §10 and §13 |
| 1 Dec 05:00 | `q3f` lands: check it, fill the §7 `uavsim` rows; twin batch on `91f002d` summarised |
| 1 Dec 15:30 | `b100` (hand-in log, `35b0e74`) lands: check it, fill §10 and §13; re-fly it at once if it fails |
| 1 Dec evening | report into the template with every result but `q3e`'s, PDF draft, package, video |
| 2 Dec 03:00–05:00 | `b100` on `28a8ae8` lands: check it, fill §10 and §13 (`q3e` was stopped, §3; the hand-in commit is §2's) |
| 2 Dec morning | tag the hand-in commit, final PDF, **send** (about 06:00–10:00 IST) |
| 2 Dec rest | spare: the deadline's hour is not stated |
