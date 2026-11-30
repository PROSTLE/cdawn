# 09 · Report, video and hand-in

Status: **outline v1 · 2026-11-15, amended 2026-11-16 · nothing drafted.** Package W8 in [05](05_PLAN.md), brief [B07](briefs/B07_report_video_handin.md). Rule for
every line of the report: a number has a run path, a claim has a section here, a missed target is
in Known Limitations (CLAUDE.md §3 rule 5).

## 1. What is submitted

Due on or before **2026-12-02**; plan to send on the morning of 2026-12-02 (after `uavsim` `q3e`, SUBMISSION_PLAN §2; before: 2026-12-01). The template checklist and the
competition page say submission is by e-mail from the registered team-leader address `[S39]`; the
qualification e-mail promises a submission link and detailed instructions about one week before the
deadline, and says late submissions are not considered `[S53]`. The link shown on the competition
page on 2026-11-16 is the **closed Stage 1 form**, not a Stage 2 link `[S66]` (03 C11). Follow the
latest organiser message to the team leader, and update this section first when it arrives.

A Docker image cannot be sent by e-mail. Prepare both forms so either instruction is met: a
`Dockerfile` plus the repository (builds on their image), and a built image pushed to a registry
with its digest. **If no submission instructions have arrived by 2026-11-24, ask the organisers
how the Docker environment should be delivered** (one line, from the team-leader address).

| Item | Source | Status |
|---|---|---|
| **Docker environment** that Team PUSHPAK runs on its own machine: source and run scripts, simulation and communication models, configuration and parameter files `[S59]` | W3.0 (twin image) and W2.5 (inside the organisers' image) | ☐ |
| Source code | this repository at the frozen commit, plus our fork of the organisers' repository with the install script | ☐ |
| Technical report (PDF) on the organisers' Stage 2 template, sections 1–16 `[S30]` | §2 below | ☐ |
| Simulation logs, per `uavsim` run `[S71]` | (1) the organisers' pose archive `uavsim_runs/<team>_<UTC>.tar.gz` from `uavsim down`, **unmodified**, with its SHA-256; (2) beside it, in a separate folder named after the archive (`<team>_<UTC>_mission_log/`), the runner's `<--out>/mission_log/` copied as it is: `mission.jsonl` (their JSON Lines schema: `mission`, `report`, `comms`, `command`), `images/`, `README.md` (what is logged and how to read it), checked with `tools/mission_log_check.py` first (07 D241); (3) our own `events.jsonl` as supporting evidence. Batch results in `eval_results/final_<date>/` | ☐ (writer built, twin and fake fleet only; not yet in a `uavsim` run) |
| Reproducibility steps | `docs/10` §2 runbook + README "Run it" + the one-command script (W2.5); **built 2026-11-29, not yet run on the organisers' machine:** `scripts/run_uavsim.sh` (host) + `scripts/uavsim_flight.sh` (inside their container) run our swarm in `uavsim` with one command (defaults = the hand-in flight Q7: their `test/params.yaml`, fleet 24, `forest_rescue.yaml` headless, `--duration 4200`) and print their archive and our mission log; `scripts/uavsim_console.sh` for the control panel; guide `docs/RUN_IN_UAVSIM.md`, README "Run it in the organisers' simulator". Checked on the Mac only (`bash -n`, `--help`, `--dry-run`, a plumbing test with a stand-in `uavsim`; 06 §D). The twin's `Dockerfile` + `scripts/run.sh` stay the fallback | ◐ |
| Demo video | §4 below | ☐ |

The mission log is written by the runner itself on every run (no manual step, S71 (e)); only copying it beside the archive is done by hand at hand-in. Every run must end with `uavsim down` so the archive is closed and checksummed `[S11][S71]`.

## 2. Report outline

The template's exact section titles are **not in this repository** (W0.4, W8.1). The ledger records
only that it has sections 1–16 and a metric table in §10 `[S30]`. Until the template is at hand,
draft by topic in the order below, then pour the text into the template's own headings. Do not
invent section titles. Whatever the headings, the report must visibly answer the organisers' own
list of what they expect `[S61]` (surveying, detecting and tracking, coordinating, managing
communication, handling failures and disturbances, battery use and mission time, and reliability,
scalability, adaptability), and it is read by a jury that will also question the team in a viva
`[S65]`: every claim needs a number a team member can defend.

| Topic | Draw it from | Evidence needed |
|---|---|---|
| Problem as we read it, rules and parameters | 01 §1–2, 03 §1 | — |
| What changed since Stage 1 and why | §3 below | — |
| Architecture and the truth boundary | 01 §3–4, 04, 10 §3 | fair-play and hardcode audits passing (06 §A) |
| The twin against the organisers' simulator: why our simulator "captures the required physics" `[S37]` | 07 D58, B02 Part 1 | calibration table (`eval_results/w33cal_<date>/calibration.md`), updated by B05 |
| Search: belief with births, conveyor line, fleet size | 01 M3, 00 §4 | W3.3 comparison, W5.3 curve |
| Communication: link model, routing, report-first, degradation with bit-error rate | 01 M5, W4 | W4.2 curve, in-deadline counts |
| Relay and role management: slots, hot-swap, reassignment reasons | 01 M6, W3.3 | reassignment log, planned against unplanned counts |
| Fault detection and recovery (the template's §7 by the ledger) | 01 M9, W4.3–W4.5 | recovery time per disturbance type, 11 profiles |
| Safety: separation, apron, geofence, sortie cap | 01 M8, W5, W3.2 | 0 / 0 / 0 / 0 over the final batch; `uavsim review` separation |
| Energy and rotation | 01 M7 | longest sortie, flat batteries 0 |
| Control panel and dynamic parameters | 01 M11, W2.3 | video segment; logged `disturbance` events |
| Evaluation method: seeds, profiles, baseline, paired comparison | 02, W6 | `eval_results/final_<date>/` |
| Results: the template's metric table (§10 by the ledger) | 02 §4 | regenerated by script (W6.4) |
| Runs in the organisers' simulator | 10, W2.6, W9 | run archives, review output |
| Scalability (larger area, larger fleet) | existing `forest_1km` batches; W5.3 | `eval_results/d40_20261114/b1km` |
| Known limitations | STATUS "What does not", 00 §2 unmet targets | — |
| Reproducibility | 10 §2, RUN_IN_UAVSIM.md (`scripts/run_uavsim.sh`), README | W9.1 |

## 3. Continuity with Stage 1 (the jury has read it)

Our Stage 1 report claimed, on our own simulator and on different scenarios (mountain valleys,
4.2 km corridor, 5–6 drones, 12–15 minute clock): completion 97.3 %, packet delivery 96.7 %,
connectivity 95.3 %, recovery 6.7 s, failover 200–300 ms, against a fixed-role baseline `[S50]`.
It promised for Stage 2 a bridge to a standard autopilot simulator and the organisers' log format.

The Stage 2 report must therefore:
1. Say plainly that the problem changed: a hard 50–100 m radio range, a 20-minute battery against a
   30-minute appearance window, sites that must be found rather than surveyed, 20 m separation.
   Stage 1 numbers are not comparable and are not repeated as if they were.
2. Explain why learned relay placement and causal link diagnosis are not in the Stage 2 system: the
   organisers' radio rule is a distance threshold over flat ground, so there is no terrain shadow
   to place around or to diagnose (00 §6).
3. Keep what carried the Stage 1 report: the truth boundary with an audit, detection of failures
   from silence rather than from a flag, make-before-break hand-over, the fixed-role baseline on
   the same seeds, "what did not work".
4. Show the promised simulator bridge as delivered (10).

## 4. Demo video — shot list

Working plan, kept up to date by the team: [DEMO_VIDEO.md](DEMO_VIDEO.md) (shots, sources, how to record with `tools/replay_uavsim.py`).

One continuous console capture per segment; captions from logged values only.

1. Launch and form-up in the organisers' world; the chain of link and search slots, hop counts, one rotation step.
2. One full sweep; a site appears and is reported; time from appearance and time to the GCS on screen.
3. Fail a line drone from the panel: banner, gap closes, recovery time.
4. Fail a link relay; then two drones at once.
5. Bit-error slider up: reports still arrive, images slow, then the stated limit.
6. `R_COMM` 100 → 50 live: the analyser re-plans and states what is covered.
7. Battery rotation: a new drone enters at the GCS end, every drone moves one slot outward, the oldest leaves from the far end.
8. The same mission in the organisers' Gazebo window, and `uavsim review` output.
9. Closing table: ours against the fixed-role baseline.

## 5. Hand-in checklist (fill in during W8.5)

- [ ] Frozen commit hash: ______ ; tests and audits pass on it
- [ ] Every table and figure regenerated from `eval_results/` by script
- [ ] 06 §C spot checks done on the final PDF (5 numbers → runs; 5 constants → ledger)
- [ ] Known Limitations lists every unmet target in 00 §2
- [ ] Run archives present with SHA-256
- [ ] Clean-machine rehearsal passed (W9.1) on date ______
- [ ] No personal data, keys or organiser documents in the archive
- [ ] Sent from the registered address on ______ ; archive name and SHA-256: ______
