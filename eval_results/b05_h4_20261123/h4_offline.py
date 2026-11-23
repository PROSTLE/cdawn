"""07 D214 check: `tools/uavsim_pad_check.judge` on a real `uavsim` archive, on a machine without the organisers'
loader's dependencies. Poses from our ROS-free reader (`tools/uavsim_bag_check.read_poses`, which reproduced every
pose-level number of W2.1), events from the runner's log; both read after the run (S17).

    python eval_results/b05_h4_20261123/h4_offline.py <archive.tar.gz> <events.jsonl.gz>
"""
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from uavsim_bag_check import find_bag, read_poses  # noqa: E402
from uavsim_pad_check import judge, planned_spots, read_events  # noqa: E402

with tempfile.TemporaryDirectory() as tmp:
    poses = read_poses(find_bag(Path(sys.argv[1]), Path(tmp)))
tr: dict = {}
for t, frame in poses:
    for name, p in frame.items():
        tr.setdefault(name, []).append((t, p))
tracks = {n: (v[0][1], v[-1][1], min(p[2] for _, p in v), v[-1][0]) for n, v in sorted(tr.items())}
for label, spots in (("pad only (as before 07 D214)", {}), ("with the events' planned spots", planned_spots(read_events(sys.argv[2])))):
    rows, ok = judge(tracks, spots)
    print(f"--- {label}: H4 {'PASS' if ok else 'FAIL'}; on pads {sum(r['on_own_pad'] for r in rows)}, "
          f"on planned spots {sum(r['on_planned_spot'] for r in rows)}, failed {sum(not r['pass'] for r in rows)}")
    for r in rows:
        if not r["on_own_pad"]:
            so = "-" if r["spot_offset_m"] is None else f"{r['spot_offset_m']:.3f} m"
            print(f"  {r['vehicle']:28s} pad offset {r['offset_m']:7.2f} m  spot {r['spot']} ({r['spot_event']}) "
                  f"offset {so}  on ground {r['on_ground']}  pass {r['pass']}")
    print(f"  largest pad offset among drones on their pads: "
          f"{max((r['offset_m'] for r in rows if r['on_own_pad']), default=0):.3f} m")
