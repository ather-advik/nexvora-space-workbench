# NEXVORA Space Workbench — Execution Report

**Release:** v0.2.0  
**Repository:** https://github.com/ather-advik/nexvora-space-workbench  
**Deployment:** https://ather-advik.github.io/nexvora-space-workbench/  
**Report checkpoint:** commit `55a5ab9` on `main` (execution report added in a follow-up commit)

## Scope completed

Work resumed in the separate NEXVORA workspace from the existing project state at commit `33a0079`. No Operation APEX working files were modified.

- Replaced preview graphics with a live React Three Fiber / Three.js CubeSat and reaction-wheel visualization, including attitude timeline scrubbing.
- Added Plotly transit, attitude, torque, orbit/power and telemetry plots. Browser-to-Python execution uses the pinned Pyodide runtime and copied local engine modules; no Python server is implied by static hosting.
- Implemented idealized rigid-body quaternion attitude propagation, three reaction wheels, wheel torque and momentum saturation, disturbances, PID gains and closed-loop metrics.
- Added orbit/Hohmann and interactive power/eclipse scenario analysis, CRC and packet-integrity checks, fault/noise fixtures and lossless zlib/LZMA compression measurements.
- Extended transit experiments to 270 deterministic cases: 250/500/1000 ppm noise, random/periodic/combined gaps and 30 seeds per cell.
- Added analytical/reference regressions, a seeded mission Monte Carlo, Lean 4 / Mathlib theorem sources, Python/browser tests, dependency audits, CI, documentation, licensing, provenance, and three LaTeX manuscript drafts with PDFs.
- Created public GitHub repository, configured Actions and GitHub Pages, deployed the static site, and published v0.2.0 with wheel and source distribution assets.

## Verification evidence

- Latest GitHub Actions run: [51673954917 — success](https://github.com/ather-advik/nexvora-space-workbench/actions/runs/51673954917). Python, web, Lean and Pages deployment jobs passed.
- Local regression results: **13 Python tests passed** and **5 Chromium integration tests passed**.
- Dependency checks: `pip-audit` reported no known vulnerabilities; `npm audit --audit-level=high` reported zero vulnerabilities.
- Package validation: `twine check` passed for `nexvora_space-0.2.0-py3-none-any.whl` and `nexvora_space-0.2.0.tar.gz`.
- Deployment checks: the Pages root returned HTTP 200 with title `NEXVORA Space Workbench`; `/python/manifest.json` returned HTTP 200 and listed all eight engine modules.
- Lean 4.37.1 / Mathlib 4.37.1 build and configured axiom audit passed in the latest Actions run. The shown propositions are the compiled statements in `lean/NexvoraFormal/`.

Two earlier Actions runs failed before the final green run. One exposed a Python 3.11 versus NumPy 2.5.1 lock incompatibility; CI was aligned with the locked Python 3.13 environment. Another exposed that the Lean library was not a Lake default target; the target was declared explicitly. GitHub Pages was then enabled for workflow deployment. These failures are resolved in the current successful run.

## Recorded experiment outputs

The committed machine-readable data are under `research/results/` and can be regenerated using `python research/run_experiments.py`.

| Experiment | Recorded result | Classification |
|---|---|---|
| Transit, 270 trials | At 250 and 500 ppm, recovery was 1.00 in each gap cell. At 1000 ppm: random 0.70, periodic 0.90, combined 0.60. | Synthetic light curves |
| ARX actuator identification, 90 cases | Mean held-out R²: step 0.9911, chirp 0.9315, PRBS 0.9566. | Synthetic command/response fixtures |
| Attitude analytic reference, 120 cases | Maximum angle error decreased from 4.03×10⁻¹⁰ rad at 0.2 s steps to 1.18×10⁻¹³ rad at 0.025 s. | Numerical comparison against constant-torque reference |
| Mission uncertainty, 50,000 draws | Seed 71000; mean Δv 216.678 m/s, standard deviation 0.772 m/s, 5th–95th percentile 215.404–217.947 m/s. | Simulated altitude uncertainty |

## Remaining work and boundaries

No implementation or deployment blocker remains for the v0.2.0 software release. These items remain outside the evidence supplied by this release:

- No independent external adversarial review or peer review has been completed. The manuscripts are drafts.
- No physical actuator/IMU campaign, archived Kepler validation, spacecraft test, or flight qualification is claimed. The MG90S-style model is an actuator-identification/simulation context, not flight hardware.
- The idealized attitude and orbit models omit real-world effects such as wheel friction/flexible modes, orbital perturbations and operational margins. Eclipse fraction is an explicit scenario input; the power ledger is an idealized budget.
- The browser needs network access to fetch the pinned Pyodide runtime from jsDelivr. Offline browser execution and a hosted Python API are not provided.
- Python distribution artifacts are attached to the GitHub release; they have not been uploaded to PyPI. Zenodo metadata is prepared, but no DOI has been minted.

## Attribution and release record

Source imports, license status, hashes and exclusions are recorded in `provenance/IMPORTS.md`; the ExoSignal MIT license text is preserved. ECHO-X source without a detected reuse license was excluded. NEXVORA includes an AI-assistance disclosure and does not claim unlocated AxiomForge, PhaseGuard or AstraForge code as imported.

Release assets: [v0.2.0](https://github.com/ather-advik/nexvora-space-workbench/releases/tag/v0.2.0).
