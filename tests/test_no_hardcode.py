"""Hardcode audit (docs/04 §3): no environment-describing literal outside the configuration layer."""

from pathlib import Path

from audit_rules import HARDCODE_EXEMPTIONS, ROOT, hardcode_findings, hardcode_scope


def _filtered():
    findings = []
    used = set()
    for p in hardcode_scope():
        for f in hardcode_findings(p):
            ex = next((e for e in HARDCODE_EXEMPTIONS if e[0] == f.file and e[1] == f.value), None)
            if ex:
                used.add(ex)
                continue
            findings.append(f)
    return findings, used


def test_no_world_literals_in_decision_code():
    findings, _ = _filtered()
    assert not findings, "hardcoded environment values:\n" + "\n".join(str(f) for f in findings)


def test_no_stale_exemptions():
    _, used = _filtered()
    stale = [e for e in HARDCODE_EXEMPTIONS if e not in used]
    assert not stale, f"exemptions that no longer match anything (remove them): {stale}"


def test_audit_catches_a_planted_violation(tmp_path: Path):
    bad = tmp_path / "bad.py"
    bad.write_text('PORT = 14650\nW = 640\nAREA = 250\nPLATE = 3.0\nR_COMM = 50\nTOPIC = "/uav_0/gimbal_cam/image_raw"\n'
                   'LAT = -35.389138\n', encoding="utf-8")
    rules = {f.rule.split(" (")[0] for f in hardcode_findings(bad, "bad.py")}
    vals = {f.value for f in hardcode_findings(bad, "bad.py")}
    assert {"14650", "640", "250", "3.0", "50", "35.389138"} <= vals     # "-x" parses as USub(x)
    assert any("topic" in r or "endpoint" in r for r in rules)
