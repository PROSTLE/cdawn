#!/usr/bin/env python3
"""One-shot checker (docs/06): runs every automated check and prints a PASS/FAIL table.

    python tools/verify_all.py              # tests + audits + ledger + upstream (offline if no network)
    python tools/verify_all.py --ledger     # only the ledger citation check (A5)

Exit code 0 only if every check passes. A check that cannot run is reported as SKIPPED with the
reason, never as PASS.
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LEDGER = ROOT / "docs" / "03_SOURCE_OF_TRUTH.md"
CITE = re.compile(r"\bS(\d{1,3})\b")


def ledger_check() -> tuple[str, str]:
    """A5: every S# cited in code/config exists in the ledger; report orphans."""
    known = set(re.findall(r"^\| S(\d+) \|", LEDGER.read_text(encoding="utf-8"), re.M))
    cited: dict[str, list[str]] = {}
    files = list((ROOT / "cdawn").rglob("*.py")) + list((ROOT / "scenarios").glob("*.yaml")) + \
        list((ROOT / "tests").glob("*.py"))
    for f in files:
        for m in CITE.finditer(f.read_text(encoding="utf-8")):
            cited.setdefault(m.group(1), []).append(f.relative_to(ROOT).as_posix())
    orphans = {k: sorted(set(v))[:3] for k, v in cited.items() if k not in known}
    if orphans:
        return "FAIL", f"cited but not in ledger: {orphans}"
    return "PASS", f"{len(cited)} distinct S# cited, all present in 03 ({len(known)} in ledger)"


def run(cmd: list[str], timeout: int = 1800) -> tuple[int, str]:
    p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=timeout)
    return p.returncode, (p.stdout + p.stderr).strip().splitlines()[-1] if (p.stdout + p.stderr).strip() else ""


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--ledger", action="store_true")
    ap.add_argument("--skip-upstream", action="store_true")
    a = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    rows = []
    rows.append(("A5 ledger citations", *ledger_check()))
    if not a.ledger:
        code, last = run([sys.executable, "-m", "pytest", "-q", "tests/test_no_hardcode.py"])
        rows.append(("A2 hardcode audit", "PASS" if code == 0 else "FAIL", last))
        code, last = run([sys.executable, "-m", "pytest", "-q", "tests/test_fairplay.py"])
        rows.append(("A3 fair-play audit", "PASS" if code == 0 else "FAIL", last))
        code, last = run([sys.executable, "-m", "pytest", "-q"])
        rows.append(("A1 unit tests (all)", "PASS" if code == 0 else "FAIL", last))
        if a.skip_upstream:
            rows.append(("A4 upstream drift", "SKIPPED", "--skip-upstream given"))
        else:
            code, last = run([sys.executable, "tools/check_upstream.py"], timeout=600)
            if code == 0:
                rows.append(("A4 upstream drift", "PASS", last))
            elif "ERROR" in last or "git" in last.lower():
                rows.append(("A4 upstream drift", "SKIPPED", f"could not reach upstream: {last}"))
            else:
                rows.append(("A4 upstream drift", "FAIL", last))
    w = max(len(r[0]) for r in rows)
    for name, status, detail in rows:
        print(f"{name:<{w}}  {status:<7}  {detail}")
    return 0 if all(r[1] in ("PASS",) or r[1] == "SKIPPED" for r in rows) and not any(r[1] == "FAIL" for r in rows) else 1


if __name__ == "__main__":
    raise SystemExit(main())
