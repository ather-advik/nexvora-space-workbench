import Mathlib

namespace NexvoraFormal

/-- Every positive integer no larger than n divides n!, a basic finite-count bound. -/
theorem positive_le_dvd_factorial (n m : ℕ) (hm0 : 0 < m) (hmn : m ≤ n) :
    m ∣ Nat.factorial n := by
  exact Nat.dvd_factorial hm0 hmn

end NexvoraFormal
