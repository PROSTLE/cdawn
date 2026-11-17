# B02 gate item 4: the gate batch (2026-11-18)

Brief [B02](../../docs/briefs/B02_calibrated_twin_and_conveyor_line.md), sixth session, task item 3, read as 07 D126.
**Twin** (calibrated, `uavsim_forest_500`, `policy.mode: conveyor`, macOS arm64, `.venv`), code at `8d8df0a`
(`commit.txt`: F1 `1d771bc`, D128 `ebfdc2f`, F3 `24713cf`; landing budget 36.5 s). Nothing here was flown in `uavsim`.

- `run_batch.sh`: seeds 1–10 × `baseline, ber_1e-4, fail1, fail3, combined, endurance_drop` × `R_COMM` 100, 75, 50, fleet
  from the analyser (18, 18, 20), each run flown until every drone is home (`../b02_worker5_20261117/fly.py`); plus,
  reported only, seed 1: `baseline` at 50 and 100 with `uavsim`'s take-off delays (`extra/delayed/`) and `T_MAX_BATTERY`
  to 15 min at 900 s and 1200 s at 50 and 100 (`extra/drops/`, on `8d8df0a`, before F2). The first launch of the
  script ran without the virtualenv and every run failed at once; it was relaunched (`batch.log` is the second).
- `runs/` (local only: `.gitignore` excludes `runs/`; logs replay from seed and commit, 07 D39): one JSON per run; `runs.jsonl` (committed): every run, the driver's record under `conveyor`, in
  `cdawn.eval.batch`'s shape (`to_runs_jsonl.py`); `runs_paired.jsonl`: seeds 1–5, Part 1's profiles, 50 and 100.
- `gate4.py runs.jsonl` → `gate4.md`: per range and profile, the asserted and reported items. **PASS.**
- `../../tools/sortie_duration.py runs/logs` → `sortie_duration.txt`: exit 0, longest sortie 19.59 min, none over.
- `../b02_worker5_20261117/step4_gate.py runs` → `detection.md`: appearance → detection per site, the chain's first
  whole time, the mean over sites that appear after it.
- `tools/compare_batches.py` against the Part 1 baseline (`../w33cal_20261116/runs.jsonl`, seeds 1–5, 50 and 100):
  `compare_part1_paired.md` (by world) and `compare_part1_paired_profiles.md` (per profile); `compare_part1*.md`
  without pairing (seeds differ).
- `extra/table.md`: the six reported flights.
