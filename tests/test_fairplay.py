"""Fair-play audit (docs/04 §3, ledger S17, S6)."""

from pathlib import Path

import pytest

from audit_rules import fairplay_findings, fairplay_scope


def test_decision_code_never_touches_truth_or_rtl():
    findings = [f for p in fairplay_scope() for f in fairplay_findings(p)]
    assert not findings, "fair-play violations:\n" + "\n".join(str(f) for f in findings)


def test_scope_is_not_empty():
    names = {p.parent.name for p in fairplay_scope()}
    assert {"autonomy", "comms", "models"} <= names


@pytest.mark.parametrize("src,needle", [
    ("from cdawn.twin.world import World\n", "cdawn.twin"),
    ("import cdawn.twin.sim\n", "cdawn.twin"),
    ("p = 'ground_truth.json'\n", "ground_truth"),
    ("t = '/world/rescue/pose/info'\n", "/world/"),
    ("m = 'RTL'\n", "RTL"),
    ("x = 'MAV_CMD_NAV_RETURN_TO_LAUNCH'\n", "MAV_CMD_NAV_RETURN_TO_LAUNCH"),
    ("m.mav.command_long_send(1, 1, 20, 0, 0, 0, 0, 0, 0, 0, 0)\n", "command_long"),
])
def test_audit_catches_planted_violations(tmp_path: Path, src, needle):
    f = tmp_path / "bad.py"
    f.write_text(src, encoding="utf-8")
    found = fairplay_findings(f, "bad.py")
    assert found and any(needle in x.value or needle.lower() in x.rule.lower() or "S6" in x.rule or "S17" in x.rule
                         for x in found)


def test_relative_import_of_twin_is_caught(tmp_path: Path):
    # emulate cdawn/autonomy/x.py doing "from ..twin import world"
    from audit_rules import ROOT
    d = ROOT / "cdawn" / "autonomy"
    f = d / "_tmp_fairplay_probe.py"
    try:
        f.write_text("from ..twin import world\n", encoding="utf-8")
        assert any("cdawn.twin" in x.value for x in fairplay_findings(f))
    finally:
        f.unlink(missing_ok=True)
