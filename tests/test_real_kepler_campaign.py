from pathlib import Path

import numpy as np

from research.real_kepler_campaign import (
    _apply_gap, _bls, _fetch_segments, _remove_catalog_transits, _target_name, _trial_plan,
)


def test_archive_target_path_uses_nine_digit_kic():
    assert _target_name("757450") == "000757450"


def test_gap_patterns_are_deterministic_and_monotone_masks():
    t = np.arange(0.0, 90.0, 0.0204)
    y = np.ones_like(t)
    for pattern in ("random", "periodic", "combined"):
        ta, ya = _apply_gap(t, y, pattern, 1234)
        tb, yb = _apply_gap(t, y, pattern, 1234)
        assert np.array_equal(ta, tb) and np.array_equal(ya, yb)
        assert len(ta) <= len(t)


def test_trial_design_crosses_targets_patterns_and_depths():
    plan = [_trial_plan(i, 30) for i in range(1000)]
    for target in range(30):
        assert {gap for index, gap, _ in plan if index == target} == {"random", "periodic", "combined"}
        assert {depth for index, _, depth in plan if index == target} == {500.0, 1000.0, 2000.0}


def test_native_transit_mask_removes_known_periodic_dips():
    t = np.arange(0.0, 30.0, 0.02)
    p, epoch, duration = 5.0, 1.0, 0.1
    phase = np.abs((t - epoch + p / 2) % p - p / 2)
    y = np.ones_like(t) - (phase < duration / 2) * 0.02
    clean = _remove_catalog_transits(t, y, p, epoch, duration * 24)
    assert np.min(clean) > 0.999


def test_archived_kepler_quarter_recovers_catalog_period():
    root = Path(__file__).resolve().parents[1]
    cached = root / "research/data/kepler/000757450/kplr000757450-2009166043257_llc.fits"
    assert cached.is_file(), "archived FITS fixture missing"
    row = {"kepid": "757450"}
    t, y, files = _fetch_segments(row, 20.0)
    assert files and len(t) > 1000
    found = _bls(t, y, 8.884922995, 2.07004 / 24, broad=True)
    assert abs(found["period_d"] - 8.884922995) / 8.884922995 < 0.01
