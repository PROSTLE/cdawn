"""Mean over seeds of detection.md's per-run figures, per profile and R_COMM (B02 seventh session).
    python eval_results/w33f6_20261118/detection_summary.py <detection.md> [...]"""
import re
import statistics as st
import sys
from collections import defaultdict

for path in sys.argv[1:]:
    g = defaultdict(lambda: ([], []))
    for line in open(path):
        m = re.match(r"\| `(\S+)` `R_COMM` (\d+) seed \d+ \| [^|]+\| \d+ \| \d+ \| ([\d.]+|None|–) \| \d+ \| ([\d.]+|None|–) \|", line)
        if m:
            p, r, a, b = m.groups()
            if a not in ("None", "–"):
                g[(int(r), p)][0].append(float(a))
            if b not in ("None", "–"):
                g[(int(r), p)][1].append(float(b))
    print(path)
    print("| `R_COMM` | profile | appearance → detection, all found (mean, s) | after the chain is whole (mean, s) |")
    print("|---|---|---|---|")
    for (r, p), (a, b) in sorted(g.items(), key=lambda kv: (-kv[0][0], kv[0][1])):
        print(f"| {r} | `{p}` | {st.mean(a):.1f} | {st.mean(b):.1f} |" if a and b else f"| {r} | `{p}` | – | – |")
