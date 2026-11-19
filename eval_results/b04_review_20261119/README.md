# Review of brief B04 (2026-11-19, twin, macOS arm64)

Verdict and findings: `## Review` in `docs/briefs/B04_communication_under_disturbance.md`; decisions 07 D159, D160.
Raw logs read from `../b04_fly_50744d4/runs/w4_final/logs/` (outside the repository, the worker's fly worktree; 1.5 GB).

| File | What |
|---|---|
| `recompute_final.py` → `recompute_final.txt` | The final batch's gate from `events.jsonl` / `judge.jsonl` alone, no `cdawn` import: **PASS**, every figure as `w4_20261119/table.md`; emergency response 0.2 s longer from the mark than the metric (it starts at the site's spawn tick) |
| `refly.sh`, `compare_refly.py` → `refly_compare.txt` | Six flights whose raw logs were not kept, re-flown from detached worktrees of their commits (`../b04rv_<sha>`): all identical to the worker's json |
| `late_turns.py` → `late_turns.txt` | Finding 1: when each drone applied the sweep turn (D154); 11 drones 20.0 s late in `combined` at 100 seeds 2 and 3 |
| `acting_by_profile.py` → `acting_by_profile.txt` | Finding 2: the safety layer's acting interventions per flight: 157–636 at `R_COMM` 100 in every profile, 0 in `baseline` at 50 |
| `sortie_duration_fixed.txt` | `tools/sortie_duration.py` after the reviewer's fix (`LANDED_OUT` is a ground state) on the final batch: 0 over the limit, longest 19.59 min, 46 tolerated |
| `verify_all.txt` | `python tools/verify_all.py` on the review branch with the fix |
