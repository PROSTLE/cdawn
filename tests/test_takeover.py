"""08 I45 / 07 D233 (B14-5): the takeover of a switched-off drone's entry is off by default, and 07 D213's reserved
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


def _planner(t_end=2400.0):
    from cdawn.autonomy.residual import Planner, Report
    p = Planner(t_search=1800.0, t_end=t_end, max_parts=2, lead_s=3.0, slack_s=3.0, refresh_s=10.0,
                rep=Report.__new__(Report))
    p._area = object()
    p._early = [["piece 0"], ["piece 1"]]
    p._early_dur, p._early_dur_of = [1000.0, 600.0], p._early
    p._piece_round = [1, 1]
    p._t_begin = 1700.0
    p._sizing = ("lanes", (0.0, 0.0), 0.0, 1800.0, 1000.0)
    return p


def test_outer_search_wants_a_drone_while_a_piece_can_still_fly():
    from cdawn.autonomy.residual import EARLY_KEY
    g = SimpleNamespace(turns=SimpleNamespace(s=SimpleNamespace(successor=None)))
    p = _planner()
    assert p.wants_a_drone(g, 500.0)                       # both pieces unordered, both fit before the end
    p.routes = {EARLY_KEY + 0: object(), EARLY_KEY + 1: object()}
    assert not p.wants_a_drone(g, 500.0)                   # both flying: the takeover may go
    p.routes = {EARLY_KEY + 0: object()}
    assert p.wants_a_drone(g, 1500.0)                      # piece 1 (600 s) still fits: 1500 + 3 + 600 <= 2400
    p.routes = {EARLY_KEY + 1: object()}
    assert not p.wants_a_drone(g, 1500.0)                  # piece 0 (1000 s) no longer fits: the takeover may go


def test_takeover_only_from_a_spare_surplus():
    """07 D234 (takeover v3): with an outer search a takeover takes a spare only while one free spare stays for 07
    D213's bridge reserve and `policy.takeover_outer_spares` for the outer search; the spare the outer search tries
    last goes first."""
    from cdawn.autonomy.gcs import takeover_spares
    assert takeover_spares([], True, 1) == []
    assert takeover_spares([20, 21], True, 1) == []        # R_COMM 50's case: the reserve and the outer search's own
    assert takeover_spares([20, 21, 22], True, 1) == [22, 21, 20]
    assert takeover_spares([16, 20, 21, 22], True, 1) == [22, 21, 20, 16]
    assert takeover_spares([20, 21, 22], True, 2) == []    # a larger share for the outer search needs a larger surplus
    assert takeover_spares([20, 21], True, 0) == [21, 20]  # share 0: only the bridge reserve is kept
    assert takeover_spares([20, 21], False, 1) == [20, 21] # no outer search: any free spare, as version 2
    sc = load_scenario("uavsim_forest_1000")
    assert sc.num("policy.takeover_outer_spares") == 1     # the shipped value: 3 free spares before a takeover
