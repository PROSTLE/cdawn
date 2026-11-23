# B05 H4 for planned open-ground landings (07 D214), 2026-11-23

- `drop_f2_h4.txt`, `switchoff_8815fa2_h4.txt`: `h4_offline.py` (the new `tools/uavsim_pad_check.judge` on poses read
  by `tools/uavsim_bag_check.read_poses`; the organisers' loader needs packages not on the Mac) on the raw `uavsim`
  archives `../uavsim_runs/cdawn_20261120T152241Z.tar.gz` (drop flight, `50982ac`) and
  `cdawn_20261120T005321Z.tar.gz` (switch-off re-flight, `8815fa2`), with each flight's `events.jsonl.gz`. Pad only:
  FAIL (the drones that landed out); with the events: PASS, offsets as each flight's review.
- `rcomm100_identity.txt`, `records/`: twin, `R_COMM` 100 seed 1 on `217f696`, `policy.residual` on against off
  (`eval_results/b12_sparefix_20261123/fly_check.py`), `baseline` and `fail1`: event-identical.
