"""08 I45 / 07 D231 (B14-5): the takeover of a switched-off drone's entry is off by default, and 07 D213's reserved
spare is freed only while a takeover is ordered or flying."""
from types import SimpleNamespace

from cdawn.autonomy.gcs import GCSBrain
from cdawn.autonomy.residual import _keeps_spare_reserve
from cdawn.config.loader import load_scenario


def test_switch_is_off_in_every_world():
    for name in ("forest_1km", "uavsim_forest_500", "uavsim_forest_1000"):
        assert load_scenario(name).opt("policy.takeover", None) is False


def test_reserve_kept_without_a_takeover():
    route = object()
    g = SimpleNamespace(bridges={18: route}, _takeovers={})
    assert GCSBrain.keeps_spare_reserve(g) is True         # an ordinary bridge keeps the reserve


def test_reserve_freed_while_a_takeover_is_ordered_or_flying():
    route = object()
    g = SimpleNamespace(bridges={18: route}, _takeovers={18: route})
    assert GCSBrain.keeps_spare_reserve(g) is False
    g.bridges = {}                                         # flown and dropped from the books: the reserve is back
    assert GCSBrain.keeps_spare_reserve(g) is True
    g.bridges = {18: object()}                             # a later route over the same entry is no takeover
    assert GCSBrain.keeps_spare_reserve(g) is True


def test_outer_search_reads_the_hook_and_defaults_to_keeping():
    assert _keeps_spare_reserve(SimpleNamespace()) is True     # a GCS without the hook (test stubs) keeps the reserve
    assert _keeps_spare_reserve(SimpleNamespace(keeps_spare_reserve=lambda: False)) is False
