# B06 · Evidence the jury can check, and the control panel the evaluators will use

Status: **open, starts when B04 is accepted** (step 1 can start as soon as B02 is) · written
2026-11-16 by the reviewer · plan steps **W5.3, W6.2–W6.4, W7.1–W7.5** in [05](../05_PLAN.md) ·
machine: **any** · spec for the panel: [11](../11_CONTROL_PANEL.md).

**Sketch, not yet a task (07 D91).** Written on 2026-11-16. The evidence and panel work stands whatever search mode flies, but the mode names, profiles and fleet sizes in it assume the conveyor line. **The reviewer who accepts B04 checks every step against what B02 and B04 actually delivered and rewrites what no longer fits** before a worker starts it.

Read first: `CLAUDE.md`, `docs/STATUS.md`, 00 §2 and §8, 02 §5, 11, the Results of B02 and B04.
Files: `cdawn/eval/`, `tools/`, `web/`, `cdawn/server/`, `scenarios/` (a `baseline_fixed` mode
switch), `eval_results/`. Autonomy changes only to add the baseline mode.

## Order

1. **W6.2 fixed-role baseline** (`policy.mode: baseline_fixed`): lawnmower lanes split between
   fixed searchers, a fixed relay chain, no reassignment, no rotation beyond flying home when the
   battery says so. Same layer and apron rules as the conveyor, so the comparison is about the
   idea, not about safety bugs. This is the comparison that carried Stage 1 `[S50]`.
2. **W5.3 fleet curve:** conveyor, `R_COMM` 50, 75, 100, fleet from 6 to 24 in steps of 2, 5
   seeds, profile `baseline` and `fail1`: finds, appearance → detection, connectivity, reports
   inside 10 s, score per drone. Mark on it the fleet the analyser asks for. This is the argument
   `[S34]` wants. If time is short: three fleet sizes per range (00 §8 row 14).
3. **Console, in the order of 11 §5** (W7.1–W7.5; stop when the day is over, each step stands
   alone): the organisers' world as the default screen with the conveyor shown as a chain; a
   **Switch off** button on every drone row `[S25]`; a banner and "recovered in N s" from the log;
   five compliance lights (every hop ≤ `R_COMM`, separation ≥ `R_SAFE`, flight ≤ `T_MAX_BATTERY`,
   geofence, last report inside 10 s); a scorecard in the organisers' metric names `[S30]`; the
   bit-error slider 0–1 with presets, packet loss, cut a link, `R_COMM` / `R_SAFE` /
   `T_MAX_BATTERY` sliders, an emergency click. Check it in a browser from the Docker image
   (`scripts/run.sh console`), not only from source.
4. **Provenance clean-up** (R01): record the `params.yaml` file name and SHA-256, not its absolute
   path, before any log leaves the machine.
5. **Freeze, then W6.3 the final batch** on the frozen autonomy commit: 20 seeds × every profile
   × `R_COMM` 50 and 100, conveyor and baseline, same seeds, into `eval_results/final_<yyyymmdd>/`.
   This takes hours: start it in the background the moment the code is frozen
   (2026-11-25 at the latest) and do step 6 while it runs.
6. **W6.4 `tools/make_report_assets.py`:** every table and figure of the report regenerated from
   `eval_results/` by one command, including the twin-against-`uavsim` calibration table (B02),
   the bit-error curve (B04), the fleet curve (step 2), ours against the baseline with mean ± std
   and N, and the hard-constraint counts.

## Gate

05 W5.3, W6.2–W6.4, W7.1–W7.5. And: a difference inside the run-to-run spread is written "not
distinguishable" (02 §5); every missed target of 00 §2 is listed for Known Limitations; the final
batch has zero hard-constraint events, or each one is traced and either fixed (new freeze, new
batch) or stated.

## Decisions already taken

- Not built: console steps W7.6–W7.8, policy tuning W6.5, unless everything else here is done
  before 2026-11-26.
- The 1 km world gets one short scalability table from the existing batches. No new 1 km work.
- The scorecard shows logged values only; nothing on the panel is computed from simulator truth
  that the autonomy could not know, except the judge-side rows, which are labelled as such.

## Report back

`## Result`: the baseline comparison table, the fleet curve and the chosen `fleet.count` with its
`D#`, the console checklist against 11 §5, the final-batch summary, the asset script's output list.
