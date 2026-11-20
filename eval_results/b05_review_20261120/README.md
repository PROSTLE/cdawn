# B05 review, 2026-11-20 (07 D179, D180)

Reviewer's checks of `8815fa2`, `120d982`, `ceff3b1`, on Windows 11 x86-64 (`.venv`, Python 3.13.5). No project code in
`recompute.py` or `drop_check.py`; both read the runner's `events.jsonl.gz` (the raw pose archives are on the Mac).

| File | What |
|---|---|
| `xcheck_review_win.txt` | `python eval_results/b05_stall_20261120/xcheck.py <scratch> 8` (after `prof_bridge.py <scratch>/case17.pkl`): 53 of 53 identical to `c5acba9` |
| `verify_all.txt` | `verify_all`, the full suite, the cost test on `c5acba9`'s `bridge.py` |
| `recompute.py` → `recompute.txt` | per flight: gaps between periodic `state` records, largest after the loss / drop, closest airborne pair from the 1 Hz snapshots; switch-off re-flight, step 2, combined flight |
| `drop_check.py` → `drop_check.txt` | combined flight: the spare's landing against its reserved window; `gimbal_11` past its pad; the same overshoot from the westmost pads (estimate) |

Commands (repository root): `python -I eval_results/b05_review_20261120/recompute.py <events.jsonl.gz>`;
`python -I eval_results/b05_review_20261120/drop_check.py eval_results/uavsim_b05_20261119/combined/flight_9c1bffc/events.jsonl.gz eval_results/uavsim_b05_20261119/combined/flight_9c1bffc/b05comb_flight_20261119T162335Z_manifest.json -399`
