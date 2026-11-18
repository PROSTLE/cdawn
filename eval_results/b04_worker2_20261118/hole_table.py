"""B04 step 2 (a): before / after table of the hole flights (fly_hole.sh), from each flight's JSON and its events log.

    python eval_results/b04_worker2_20261118/hole_table.py <before dir> <after dir> [label] > table.md

Per flight: connectivity, sites found, reports inside 10 s, closest pair, hard-constraint counts (collisions /
separation violations / fence exits / flat batteries / non-tolerated overtime), all home, 07 D121 recovery per loss
(never written as never), loss alarms; after: the bridge (ordered, over the hole, down) from the events."""
from __future__ import annotations

import gzip
import json
import sys
from pathlib import Path


def events(run_dir: str, root: Path) -> list[dict]:
    d = Path(run_dir)
    if not d.is_absolute():
        d = root / d
    for name in ("events.jsonl", "events.jsonl.gz"):
        p = d / name
        if p.exists():
            op = gzip.open if name.endswith(".gz") else open
            with op(p, "rt", encoding="utf-8") as fh:
                return [json.loads(x) for x in fh if x.strip()]
    return []


def load(d: Path) -> dict:
    out = {}
    for p in sorted(d.glob("*.json")):
        r = json.loads(p.read_text(encoding="utf-8"))
        out[(r["profile"], float(r["r_comm"]))] = r
    return out


def hard(r: dict) -> str:
    m = r["metrics"]
    return " / ".join(str(m.get(x)) for x in ("collisions", "separation_violations", "geofence_exits", "out_of_charge",
                                                "sortie_overtime"))


def rec(r: dict) -> str:
    ls = r["metrics"].get("conveyor_losses") or []
    if not ls:
        return "–"
    return ", ".join("never" if x.get("never") else ("after end" if x.get("after_line_end") else f"{x['recovery_s']:.0f}")
                     for x in ls)


def bridge(r: dict, root: Path) -> str:
    ev = events(r["run_dir"], root)
    tf = r.get("failure_t_s")
    orders = [e for e in ev if e.get("ev") == "bridge_ordered"]
    if not orders:
        return "none"
    parts = []
    for o in orders:
        down = next((e["t"] for e in ev if e.get("ev") == "bridge_down" and e.get("entry") == o["entry"]), None)
        rel = (lambda x: f"{x - tf:.0f}") if tf is not None else (lambda x: f"{x:.0f}")
        parts.append(f"{o['drone']} for {o['lost']} (slot {o['slot']}): ordered +{rel(o['t'])}, over the hole "
                     f"+{rel(o['t_join'])} to +{rel(o['t_leave'])}, down {'?' if down is None else '+' + rel(down)}")
    return "; ".join(parts)


def main() -> int:
    bdir, adir = Path(sys.argv[1]), Path(sys.argv[2])
    root = Path.cwd()
    B, A = load(bdir), load(adir)
    keys = sorted(set(B) | set(A), key=lambda k: (k[1], k[0] != "baseline", float(k[0].split("_t")[-1]) if "_t" in k[0] else 0))
    print("| profile | `R_COMM` | connectivity % before → after | found | inside 10 s | closest pair m | hard events "
          "(coll / sep / fence / flat / overtime) | all home | D121 recovery s | loss alarms | bridge (after; times from the loss) |")
    print("|---|---|---|---|---|---|---|---|---|---|---|")
    sums = {}
    for k in keys:
        b, a = B.get(k), A.get(k)
        def f(r, key, fmt="{}"):
            return "?" if r is None else fmt.format(r.get(key))
        conn = f"{'?' if b is None else round(100 * b['connectivity'], 1)} → {'?' if a is None else round(100 * a['connectivity'], 1)}"
        if a is not None and b is not None:
            sums.setdefault((k[1], k[0] == "baseline"), []).append((b["connectivity"], a["connectivity"]))
        print(f"| `{k[0]}` | {k[1]:g} | {conn} | {f(b, 'sites_found')} → {f(a, 'sites_found')} | "
              f"{f(b, 'in_deadline')} → {f(a, 'in_deadline')} | {f(b, 'min_sep_m')} → {f(a, 'min_sep_m')} | "
              f"{'?' if b is None else hard(b)} → {'?' if a is None else hard(a)} | {f(b, 'all_home')} → {f(a, 'all_home')} | "
              f"{'?' if b is None else rec(b)} → {'?' if a is None else rec(a)} | "
              f"{f(b, 'drone_lost_alarms')} → {f(a, 'drone_lost_alarms')} | {'?' if a is None else bridge(a, root)} |")
    print()
    for (rc, base), v in sorted(sums.items()):
        up = sum(1 for x, y in v if y > x + 1e-9)
        same = sum(1 for x, y in v if abs(y - x) <= 1e-9)
        print(f"- `R_COMM` {rc:g}, {'baseline' if base else 'loss flights'}: mean connectivity "
              f"{100 * sum(x for x, _ in v) / len(v):.1f} % → {100 * sum(y for _, y in v) / len(v):.1f} %; "
              f"higher in {up}, same in {same}, lower in {len(v) - up - same} of {len(v)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
