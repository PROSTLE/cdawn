# B02 Part 2, third review: re-runs (2026-11-17)

Reviewer session, development Mac (macOS arm64, `.venv`), on a clean export of `origin/main` at
`c864b92` (`git archive`), so the shared checkout was not touched. Brief:
[B02](../../docs/briefs/B02_calibrated_twin_and_conveyor_line.md), "Review, third session".

| Check | Command | Result | File |
|---|---|---|---|
| The worker's attempt 2b (derived `flood_s` + gap windows), as its README says to reproduce it | copy the two `attempt2_*` Python files of `../b02_worker3_20261116/` over `cdawn/autonomy/conveyor.py` and `tests/test_conveyor_protocol.py`, `git apply attempt2_scenario.diff`, `python -m pytest -q tests/test_conveyor_protocol.py` | **6 failed, 24 passed** in 77 s: the same count and the same six cases the worker reported | `attempt2b_rerun_summary.txt` |
| The second review's every-tick count on the committed protocol | `PYTHONPATH=. python eval_results/b02_review2_20261116/protocol_every_tick.py` | identical to `../b02_review2_20261116/protocol_every_tick.txt`, line for line | `protocol_every_tick_rerun.txt` |
| The committed suites | `python -m pytest -q tests/test_conveyor_protocol.py tests/test_formation.py` | 55 passed in 87 s | — |

Not re-run: attempt 1 (its harness was not kept) and attempt 2a (29 of 30; the files in the
worker's folder are 2b). Both stand as the worker reported them, unverified.

Arithmetic used in the review (not a run; `PER = 1 − (1 − BER)^bits`, 03 S44, grade A):
a 64-byte beacon is lost 0.5 % of the time at a bit-error rate of 1e-5, 5.0 % at 1e-4, 40.1 % at
1e-3 and 99.4 % at 1e-2. With independent losses a live neighbour is silent for a whole 5 s
timeout with probability 0.24 % at 30 % loss, 7.8 % at 60 % and 33 % at 80 %.
