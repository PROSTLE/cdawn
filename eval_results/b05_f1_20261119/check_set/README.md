# B02's check set on the F1 fix (07 D164)

`eval_results/b02_worker7_20261118/check_set.sh` flown from a worktree of `f1ba3f1` (before) and from the tree with the
fix (after), seed 1, 17 flights each (thirteen plain, two with `uavsim`'s take-off delays, four drops). Every result file
compared whole, apart from `run_dir` and `wall_s`: **17 of 17 identical.** The fix acts only on an emergency mark, and
the one check-set flight with one (`combined` at 100) sends its turn at the mark on both, with no late drone.
