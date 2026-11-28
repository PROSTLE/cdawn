"""Console drone labels in either simulator (display only; web/scene/labels.js). No JavaScript runs here: the checks
read the source text, like tests/test_server_disturb.py."""
import re
from pathlib import Path

from cdawn.autonomy.agent import AIRBORNE_STATES

ROOT = Path(__file__).resolve().parents[1]
LABELS = (ROOT / "web" / "scene" / "labels.js").read_text(encoding="utf-8")


def _js_list(name: str) -> set[str]:
    body = re.search(rf"export const {name} = \[(.*?)\];", LABELS).group(1)
    pad = _js_list("PAD_STATES") if "...PAD_STATES" in body else set()
    return pad | set(re.findall(r"'([A-Z_]+)'", body))


def test_the_console_treats_every_grounded_agent_state_as_resting():
    """A drone on the ground and not failed gets no badge. `agl` cannot tell (uavsim reads about 0.2 m on the ground),
    so the console goes by the agent's state: every state the autonomy code enters outside AIRBORNE_STATES."""
    src = "\n".join(p.read_text(encoding="utf-8") for p in (ROOT / "cdawn" / "autonomy").glob("*.py"))
    states = set(re.findall(r'_go\("([A-Z_]+)"', src)) | set(re.findall(r'self\.state = "([A-Z_]+)"', src))
    assert "LANDED_OUT" in states and "PAD_READY" in states
    assert _js_list("GROUND_STATES") == states - AIRBORNE_STATES


def test_badges_and_names_use_the_trailing_number_for_either_naming():
    """The twin names drones `uav_15`, uavsim `ardupilot_iris_gimbal_15`: both read 15 on the badge, UAV-15 in tags."""
    app = (ROOT / "web" / "app.js").read_text(encoding="utf-8")
    assert "uav_" not in LABELS.split("export const badgeText")[1].split("\n")[0]
    assert "replace('uav_'" not in app and "const uavName = shortName" in app
    assert r"/(\d+)$/" in LABELS


def test_down_drones_get_a_crossed_chip_and_overlapping_chips_merge():
    """07 D257: a down drone shows a red-crossed number chip ("✕ 3") under the live badges, not a "UAV-3 · off" tag
    (a pile of those at one spot read as "off ff off"); chips that would overlap on screen share one, in the 3D view
    and on the map alike. Selected or hovered, it still gets its full tag."""
    app = (ROOT / "web" / "app.js").read_text(encoding="utf-8")
    map2d = (ROOT / "web" / "scene" / "map2d.js").read_text(encoding="utf-8")
    css = (ROOT / "web" / "style.css").read_text(encoding="utf-8")
    attn = LABELS.split("export function attention")[1].split("\n}")[0]
    assert attn.index("'selected'") < attn.index("'hover'") < attn.index("return 'down'")
    assert "'fault'" not in LABELS
    assert "export const downText = (name) => `✕ ${badgeText(name)}`" in LABELS
    assert "export function groupDown(" in LABELS and "export const downGroupText" in LABELS
    assert "export const DOWN_PRIO = 7" in LABELS            # under a live badge's 6
    assert "why === 'down'" in app and "groupDown(down)" in app and "'badge down'" in app
    assert "groupDown(downs)" in map2d and "if (why === 'down') continue;" in map2d
    assert ".label3d.badge.down {" in css
