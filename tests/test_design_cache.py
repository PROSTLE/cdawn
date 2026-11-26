"""B14 review F3: `formation.fit_partial` keeps its choice on disk, keyed by the inputs and the designer's source, and a
read-back gives the same inputs (so the same `design`) as the search."""
from dataclasses import replace

from cdawn.autonomy import formation as fm
from cdawn.config import load_params, load_scenario, parse_manifest
from cdawn.twin.sim import make_manifest
from cdawn.twin.world import build_world


def _inp(r_comm=50.0):
    sc = load_scenario("uavsim_forest_1000")
    ep = load_params()
    man = parse_manifest(make_manifest(sc, build_world(sc, 1), 24), "<test>")
    return fm.inputs_from_scenario(sc, man, r_comm, ep.r_safe_m, ep.t_max_battery_s, 24)


def test_a_cached_choice_reads_back_as_the_same_inputs(tmp_path, monkeypatch):
    monkeypatch.setenv("CDAWN_DESIGN_CACHE", str(tmp_path))
    monkeypatch.setattr(fm, "_choice_memo", {})
    inp = _inp()
    chosen = replace(inp, spacing_fraction=0.95, pivot=(0, 0, 0, 1.0))
    calls = []
    monkeypatch.setattr(fm, "_fit_partial_search", lambda i: calls.append(i) or chosen)
    assert fm.fit_partial(inp) == chosen and len(calls) == 1
    assert len(list(tmp_path.glob("*.json"))) == 1
    monkeypatch.setattr(fm, "_choice_memo", {})                  # a new process: only the disk is left
    got = fm.fit_partial(inp)
    assert got == chosen and got is not inp and len(calls) == 1
    assert isinstance(got.pivot, tuple)


def test_an_unchanged_choice_reads_back_as_the_inputs_themselves(tmp_path, monkeypatch):
    monkeypatch.setenv("CDAWN_DESIGN_CACHE", str(tmp_path))
    monkeypatch.setattr(fm, "_choice_memo", {})
    inp = _inp()
    monkeypatch.setattr(fm, "_fit_partial_search", lambda i: i)
    assert fm.fit_partial(inp) is inp
    monkeypatch.setattr(fm, "_choice_memo", {})
    monkeypatch.setattr(fm, "_fit_partial_search", lambda i: (_ for _ in ()).throw(AssertionError("searched")))
    assert fm.fit_partial(inp) is inp                             # callers test identity (`banded is not inp`)


def test_other_inputs_or_other_code_miss_the_cache(tmp_path, monkeypatch):
    monkeypatch.setenv("CDAWN_DESIGN_CACHE", str(tmp_path))
    a, b = _inp(50.0), _inp(100.0)
    assert fm._choice_key(a) != fm._choice_key(b)
    path = fm._choice_cache_path(fm._choice_key(a))
    path.write_text('{"inputs": "something else", "same": true, "fields": {}}')
    assert fm._choice_read(fm._choice_key(a), a) is None          # a key collision or a stale file is never trusted
