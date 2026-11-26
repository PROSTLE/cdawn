# B16 evidence (twin only; nothing here was flown in `uavsim`)

Brief `docs/briefs/B16_open_design.md`, branch `b16-open-design`, macOS arm64, Python 3.13.15 (`uv`), 2026-11-26.
Every flight is `eval_results/km1000_20261123/fly.py` unchanged (B13's harness: `uavsim_forest_1000`, fleet 24, varied
take-offs), driven by `run_set.py` here; tables by B13's `summarise.py` and `extra_table.py` here.

| Directory | What | Code |
|---|---|---|
| `base_head/` | The conveyor band line (07 D222 + D223), seeds 1–5, R_COMM 50 / 100, `baseline` / `fail1`: the reference on the same seeds. Flown while the spine code was being written: records say `a27dab6`, `a27dab6-dirty` or `1f9a512`; the B16 hooks are inactive outside spine mode, shown by `identity_conveyor/` | `a27dab6` (+ inactive hooks) |
| `identity_conveyor/` | The conveyor, R_COMM 100, seed 1, `baseline`, re-flown on `5204547`: every metric equal to `base_head/conveyor_baseline_r100_s1.json` (`a27dab6`, clean) | `5204547` |
| `smoke/` | First two spine flights: 10/10 and 5/10, each with **one flat battery** (the sortie limit was a time limit; climbs and cruise draw more than hover). Led to the energy budget (`spine.energy_s`) | `1f9a512`-dirty |
| `spine_v1/` | Preview set, stopped after 8 records: code changed under it (launch-order choice, spares). Not used in the tables | mixed |
| `spare_check/` | `fail1_late` seed 1 at both ranges: a crossbar searcher lost at 2061 s, no spare could reach it (as planned), 10/10 kept | `1f9a512`-dirty |
| `early_check/` | First flight of the early shift (R_COMM 50, seed 1): 7 found against 5, inside 10 s unchanged | `b389e9b`-dirty |
| `spine_b389e9b/`, `spine_early_5204547/` | The full spine sets before the spare fix (no spare at R_COMM 50): **R_COMM 50 `fail1` seed 3 found 0 of 10** (the first relay switched off 29 s after its launch, the only route to the GCS; no find was ever delivered), 1 of 10 with the early shift. Led to `vacate_track` + one spare kept. Also **`spine_early_5204547/spine_fail1_r50_s5_early.json`: one separation violation (19.97 m, R_SAFE 20)**, a spare launching beside an early drone landing on its pad: led to `b566d3d` | `b389e9b`, `5204547` |
| `spine_aba1042/`, `spine_early_b566d3d/` | **The result sets**: spine (one spare kept, vacate and replace; `b566d3d` changes only what the early shift does, so this set flies as on it), and the same with the early shift at R_COMM 50 (its first run on `aba1042` was stopped and deleted when the 19.97 m case below was found) | `aba1042`, `b566d3d` |
| `late_spine_aba1042/`, `late_conveyor/` | `fail1_late` (one drone switched off at 1500–2100 s, 07 B16-3) for both designs, seeds 1–5, R_COMM 50 / 100 | spine `aba1042` (no early tracks there, so as `b566d3d`), conveyor `b566d3d` (conveyor behaviour as `a27dab6`) |
| `param_grid.md` | The planner across fleet / R_COMM / R_SAFE / T_MAX (schedule only, `param_grid.py`) | `aba1042` |
| `pytest_1f9a512plus.txt`, `pytest_2583ae0.txt` | `python -m pytest -q tests` (583 passed, 22 skipped on the first; the root run stops collecting at `tools/uavsim_apron_test.py`: `pymavlink` is not in `requirements.txt`) | the first started on `1f9a512` + the spare code, the second on `2583ae0` |
| `table_b16.md`, `table_conveyor_a27dab6.md` | The result tables | |

A record's `code_version` ending in `-dirty` means the working tree held uncommitted docs and evidence only (every code
change was committed before the flights that use it). The non-early sets were flown before `2583ae0` turned the early
shift on by default; none of their R_COMM 50 flights has early sorties (fence margin 64–68 m, early flights 27.7 m).
