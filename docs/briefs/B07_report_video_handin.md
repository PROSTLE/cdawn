# B07 · Report, video, package, submit

Status: **open, starts 2026-11-26** (outline work can start earlier) · written 2026-11-16 by the
reviewer · plan steps **W8.1–W8.5** in [05](../05_PLAN.md) · outline, shot list and checklist:
[09](../09_REPORT_AND_HANDIN.md) · due **2026-12-02**, send on **2026-12-01**.

**Sketch, not yet a task (07 D91).** Written on 2026-11-16. The hand-in list and dates stand; the claims and the evidence map depend on what B02 to B06 actually deliver. **Rewrite the outline against the results in hand before drafting**, and against the organisers' report template when it arrives.

Read first: `CLAUDE.md`, `docs/STATUS.md`, 09 in full, 00, 03 (S30, S39, S48, S53, S58–S61, S65,
S66, C11), the Results of every brief.

## Needs from the user (ask on day one if missing)

- **The Stage 2 report template.** No session has seen it since 2026-11-08; it is not in
  `../organiser_docs/`. Without it by 2026-11-24, draft in the topic order of 09 §2 (00 §8 row 12).
- **The submission instructions** the organisers promised about a week before the deadline
  `[S53]`. The form linked on the competition page is the closed Stage 1 form `[S66]`.
- A decision on whether the repository stays public (05 W0.3), and who records the video voice,
  if any.

## What the report must do

1. **Follow the template's own headings** `[S30]`; fill 09 §2 with them first (W8.1).
2. **Answer the organisers' list** `[S61]` in their words: surveying, detecting and tracking,
   coordinating, managing communication, handling failures and disturbances, battery use and
   mission time, and reliability, scalability, adaptability. One short section each, each ending
   in a number with its run path.
3. **Lead with what a judge can verify from logs** `[S27]`: every hop under `R_COMM`, every pair
   over `R_SAFE`, every flight under `T_MAX_BATTERY`, every drone home, reports inside 10 s with
   the image `[S24]`. State how to check each from the pose log (`tools/uavsim_bag_check.py`).
4. **Show the twin is honest** `[S37]`: the calibration table, twin against the organisers'
   simulator (B02 Part 1, updated by B05).
5. **Ours against the fixed-role baseline**, same seeds, mean ± std, N, per disturbance profile
   and range (B06). "Not distinguishable" where that is the truth.
6. **Argue the fleet size** from geometry and the measured curve `[S34]`, and say what the system
   does when the fleet is too small for the range: the covered share, flagged `[S32]`.
7. **Continuity with Stage 1** (09 §3): the problem changed; what was kept and what was dropped.
8. **Known Limitations**, complete: every missed target of 00 §2, every assumption of 00 §5 with
   the value we chose, what was not run in the organisers' simulator. A stated limitation costs
   less than one a judge finds.
9. Every number from a logged run through `tools/make_report_assets.py`. No number typed by hand.
   Do the 06 §C spot check on the final PDF: five numbers traced to runs, five constants to the
   ledger.

## Video (09 §4)

Shot list is in 09 §4; record from the Docker image's console on the calibrated twin for the
interactive segments, and include the organisers' Gazebo run with its `uavsim review` output.
Captions show logged values only. Keep it under the organisers' limit if one is given, else under
five minutes.

## Package and submit (09 §1, §5)

Prepare both forms (03 C11): the repository at the frozen commit with `Dockerfile`, runbook and
`scripts/`, and a built image with its digest. Logs: the final batch summary, the `uavsim`
archives with SHA-256, our `events.jsonl`. Run the checklist of 09 §5. **Sending is the user's
or the team leader's action** from the registered address: prepare the message and the archive,
and stop there.

## Gate

05 W8.1–W8.5 and every box of 09 §5. A fresh session runs `cdawn-review` on the final PDF and the
package before it is sent.

## Report back

`## Result`: the PDF path, the package list with hashes, the checklist, what was sent, when, by
whom (07 §2).
