#!/bin/bash
# Gate 1 (Mac): full pytest on the branch tree in 4 shards (round-robin over tests/test_*.py, as emergency_dispatch_20261201).
cd "$(dirname "$0")/repo"; source .venv/bin/activate
P=../pytest; : > $P/summary.txt
for i in 0 1 2 3; do
  ( python -m pytest -q -p no:cacheprovider $(cat $P/shard$i.txt) > $P/out$i.txt 2>&1; echo "shard$i: exit $?" >> $P/summary.txt ) &
done
wait; for i in 0 1 2 3; do echo "shard$i: $(tail -1 $P/out$i.txt)" >> $P/summary.txt; done; echo PYTEST_DONE >> $P/summary.txt
