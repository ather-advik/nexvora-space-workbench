"""Two-body orbital estimates in SI units."""
import math
MU_EARTH = 3.986004418e14
R_EARTH = 6_378_137.0

def period(a_m: float, mu: float = MU_EARTH) -> float:
    if a_m <= 0 or mu <= 0: raise ValueError("a and mu must be positive")
    return 2 * math.pi * math.sqrt(a_m**3 / mu)

def hohmann(r1_m: float, r2_m: float, mu: float = MU_EARTH) -> dict:
    if min(r1_m, r2_m, mu) <= 0: raise ValueError("radii and mu must be positive")
    at = (r1_m + r2_m) / 2
    v1, v2 = math.sqrt(mu/r1_m), math.sqrt(mu/r2_m)
    dv1 = math.sqrt(mu*(2/r1_m-1/at))-v1
    dv2 = v2-math.sqrt(mu*(2/r2_m-1/at))
    return {"dv1_m_s": abs(dv1), "dv2_m_s": abs(dv2), "total_dv_m_s": abs(dv1)+abs(dv2), "transfer_time_s": math.pi*math.sqrt(at**3/mu)}
