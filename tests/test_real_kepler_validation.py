"""Offline unit checks for the real-observation validation pipeline."""

from pathlib import Path
import sys
import unittest

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "engine"))
sys.path.insert(0, str(ROOT / "research"))
from real_kepler_validation import clean_cadences, normalize_flux  # noqa: E402


class RealKeplerValidationTests(unittest.TestCase):
    def test_quality_and_nonfinite_cadences_are_removed_and_sorted(self) -> None:
        time = np.array([2.0, 1.0, 3.0, 4.0, 5.0] + list(np.arange(6.0, 40.0)))
        flux = np.ones_like(time)
        quality = np.zeros(len(time), dtype=np.int64)
        quality[0] = 1
        flux[2] = np.nan
        clean_time, clean_flux = clean_cadences(time, flux, quality)
        self.assertEqual(len(clean_time), len(time) - 2)
        self.assertTrue(np.all(np.diff(clean_time) > 0))
        self.assertTrue(np.isfinite(clean_flux).all())

    def test_flux_normalization_is_finite_and_centered(self) -> None:
        flux = np.linspace(980.0, 1020.0, 501)
        for treatment in ("median_normalized", "rolling_median_301"):
            result = normalize_flux(flux, treatment)
            self.assertTrue(np.isfinite(result).all())
            self.assertAlmostEqual(float(np.median(result)), 1.0, places=12)
        with self.assertRaises(ValueError):
            normalize_flux(flux, "unknown")


if __name__ == "__main__":
    unittest.main()
