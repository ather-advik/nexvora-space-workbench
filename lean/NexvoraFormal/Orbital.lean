import Mathlib

namespace NexvoraFormal

/-- The ideal Kepler period is positive for positive semimajor axis and μ. -/
theorem kepler_period_positive (a μ : ℝ) (ha : 0 < a) (hμ : 0 < μ) :
    0 < 2 * Real.pi * Real.sqrt (a ^ 3 / μ) := by
  have hratio : 0 < a ^ 3 / μ := by positivity
  positivity

/-- Squaring the ideal period expression gives Kepler's third-law form. -/
theorem kepler_period_squared (a μ : ℝ) (ha : 0 < a) (hμ : 0 < μ) :
    (2 * Real.pi * Real.sqrt (a ^ 3 / μ)) ^ 2 = 4 * Real.pi ^ 2 * a ^ 3 / μ := by
  have hratio : 0 ≤ a ^ 3 / μ := by positivity
  rw [mul_pow, Real.sq_sqrt hratio]
  ring

/-- The ideal circular-to-circular Hohmann transfer half-orbit time is positive. -/
theorem hohmann_transfer_time_positive (a μ : ℝ) (ha : 0 < a) (hμ : 0 < μ) :
    0 < Real.pi * Real.sqrt (a ^ 3 / μ) := by
  have hratio : 0 < a ^ 3 / μ := by positivity
  positivity

end NexvoraFormal
