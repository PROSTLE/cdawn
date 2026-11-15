---
name: cdawn-review
description: Review the C-DAWN entry against the scoring weights, the organisers' rules and the plan, and report what would lose points. Use before marking a work package done, before any result goes into a doc or the report, when organisers send something new, at a calendar checkpoint, or when the user asks whether it is good enough to win.
---

# Review against the score

Work through these in order and report findings ranked by weight × size of the gap. Evidence for
every finding: a file and line, a log path, or a command output. Change nothing unless asked.

1. **Rules** (`docs/03`, CLAUDE.md §3). In the latest logged runs: every hop ≤ `R_COMM`, separation
   ≥ `R_SAFE`, longest sortie ≤ `T_MAX_BATTERY` (`python tools/sortie_duration.py <logs>`), no
   geofence exit, no flat battery, reports and images inside 10 s. Check the pose-level data, not
   only our own metrics: the organisers read logs with their own scripts.
2. **Score map** (`docs/00_STRATEGY.md` §2). For each criterion: latest measured value, target,
   gap. Flag any number in a doc that has no run path.
3. **Scored world.** Does the claim hold in `uavsim_forest_500` with RGB only? Has it run in the
   organisers' simulator, or only in the twin? Say which.
4. **Disturbances.** Which of the profiles in `scenarios/eval_profiles.yaml` has the current code
   been batch-tested on? Which bit-error rates?
5. **Audits and drift.** `python -m pytest -q`; `python tools/verify_all.py`;
   `python tools/check_upstream.py`. New organiser commits or mail change facts in `docs/03` first.
6. **Plan and calendar** (`docs/05_PLAN.md` §2). Is the next checkpoint reachable? If not, say what
   to cut, using the tiers in `docs/00_STRATEGY.md` §7.
7. **Docs.** Does `docs/STATUS.md` match `git log` and the files? Do code and docs agree?
8. **Scope.** Anything built since the last review that is frozen (00 §6) or not in the plan?

End with: the three findings that cost the most score, what you could not verify, and one
recommendation.
