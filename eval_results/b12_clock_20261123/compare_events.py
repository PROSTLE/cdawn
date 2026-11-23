"""07 D220 identity check: two twin flights' event logs, event for event, without wall-clock and provenance fields
(`fly_b12.py`'s strip list). Prints the count and the first difference.
    python compare_events.py <events.jsonl before> <events.jsonl after>"""
import json, sys
DROP = ("wall_s", "code_version", "wall", "run_dir", "started", "scenario_sha256", "world_fingerprint", "git", "dirty",
        "params_path", "scenario_sources", "wall_start_utc")


def load(p):
    return [{k: v for k, v in json.loads(l).items() if k not in DROP} for l in open(p, encoding="utf-8")]


a, b = load(sys.argv[1]), load(sys.argv[2])
diff = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), None)
print(f"events {len(a)} / {len(b)}; identical: {a == b}")
if diff is not None:
    print("first difference at", diff, "\n ", a[diff], "\n ", b[diff])
