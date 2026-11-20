"""B05 review F2: a live T_MAX_BATTERY change rescales every battery's capacity at once (S22). The GCS's battery-fault
CUSUM read the energy step as a drain and raised 12 false faults at the drop (combined flight, uavsim and twin).
An interval over which a drone's own reported capacity (energy / fraction) changes leaves the window; a battery fault
(a drain multiplier, capacity unchanged) still counts."""
from cdawn.autonomy.gcs import _capacity_changed


def _tel(e, frac):
    return {"battery_j": e, "battery_frac": frac}


def test_a_rescaled_capacity_is_seen_as_one():
    # T_MAX_BATTERY 20 -> 15 min: the same energy, a quarter less capacity (the fraction jumps)
    assert _capacity_changed(_tel(60000.0, 0.5), _tel(59990.0, 59990.0 / 90000.0))
    assert not _capacity_changed(_tel(48000.0, 0.4), _tel(46800.0, 0.39))            # a drain, the same capacity


def test_a_faulty_battery_drains_at_the_same_capacity():
    a, b = _tel(50000.0, 0.5), _tel(47000.0, 0.47)                                     # three times the drain
    assert not _capacity_changed(a, b)


def test_an_empty_report_is_not_read_as_a_change():
    assert not _capacity_changed(_tel(0.0, 0.0), _tel(1000.0, 0.01))
