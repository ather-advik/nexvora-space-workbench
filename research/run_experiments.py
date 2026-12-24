"""Generate deterministic numerical study artifacts used by the manuscript drafts."""
import csv, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "engine"))
from nexvora_space.studies import (  # noqa: E402
    attitude_reference_sweep, actuator_identification_sweep,
    export_transit_sweep, mission_numerical_sweep, transit_gap_noise_sweep,
)

OUT = ROOT / "research" / "results"
OUT.mkdir(exist_ok=True)

transit = transit_gap_noise_sweep(seeds_per_cell=30, seed_base=42000, period_samples=600)
export_transit_sweep(transit, OUT / "transit_sweep.csv", OUT / "transit_sweep.json")

act = actuator_identification_sweep(seed_count=30, seed_base=81000, noise_std=.03)
(OUT / "actuator_identification.json").write_text(json.dumps(act, indent=2), encoding="utf-8")
with (OUT / "actuator_identification.csv").open("w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(act["rows"][0])); w.writeheader(); w.writerows(act["rows"])

attitude = attitude_reference_sweep(duration_s=20, seed_count=30)
(OUT / "attitude_reference.json").write_text(json.dumps(attitude, indent=2), encoding="utf-8")
with (OUT / "attitude_reference.csv").open("w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(attitude["rows"][0])); w.writeheader(); w.writerows(attitude["rows"])

mission = mission_numerical_sweep(seed=71000, monte_carlo_samples=50000)
(OUT / "mission_uncertainty.json").write_text(json.dumps(mission, indent=2), encoding="utf-8")

cells = []
patterns = ("random", "periodic_downlink", "combined")
for idx, row in enumerate(transit["rows"][::30]):
    cells.append({"noise_ppm": transit["noise_levels_ppm"][idx // 3], "gap_pattern": patterns[idx % 3],
                  "recovery_fraction": row["cell_recovery_fraction"],
                  "wilson95": [row["cell_recovery_wilson95_low"], row["cell_recovery_wilson95_high"]]})
act_summary = {}
for excitation in ("step", "chirp", "prbs"):
    selected = [r for r in act["rows"] if r["excitation"] == excitation]
    act_summary[excitation] = {
        "mean_holdout_r2": sum(r["holdout_r2"] for r in selected) / len(selected),
        "mean_velocity_rmse_units_s": sum(r["holdout_velocity_rmse_units_s"] for r in selected) / len(selected),
        "mean_a_bias": sum(r["identified_a"] - act["true_a"] for r in selected) / len(selected),
        "mean_b_bias": sum(r["identified_b"] - act["true_b"] for r in selected) / len(selected),
    }
att_summary = {str(dt): {
    "mean_rate_abs_error_rad_s": sum(r["rate_abs_error_rad_s"] for r in attitude["rows"] if r["dt_s"] == dt) / 30,
    "max_angle_abs_error_rad": max(r["angle_abs_error_rad"] for r in attitude["rows"] if r["dt_s"] == dt),
} for dt in (.2, .1, .05, .025)}
summary = {"transit": {"trial_count": transit["trial_count"], "elapsed_s": transit["elapsed_s"], "cells": cells},
           "actuator_identification": {"case_count": len(act["rows"]), "by_excitation": act_summary},
           "attitude_reference": {"case_count": len(attitude["rows"]), "by_dt": att_summary},
           "mission": mission}
(OUT / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
print(json.dumps({"transit_trials": transit["trial_count"], "transit_elapsed_s": transit["elapsed_s"],
                  "actuator_cases": len(act["rows"]), "attitude_cases": len(attitude["rows"]),
                  "mission_mc_samples": mission["monte_carlo"]["n"]}, indent=2))
