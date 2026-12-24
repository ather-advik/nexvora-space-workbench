# NEXVORA Space Workbench

NEXVORA is an independent scientific Python package and browser based aerospace engineering workstation. Version 0.2.0 contains executable orbital, transit, actuator identification, attitude propagation, power and telemetry tools. All bundled study results are simulated numerical experiments unless explicitly marked otherwise.

```mermaid
flowchart LR
  F[Deterministic fixtures] --> P[Python nexvora_space]
  P --> T[pytest and reproducible study runner]
  T --> R[CSV and JSON result manifests]
  P --> W[Pyodide browser runtime]
  W --> UI[Next.js / React Three Fiber / Plotly workstation]
  L[Lean 4 + Mathlib proofs] --> CI[GitHub Actions]
  T --> CI
  UI --> CI
```

## Features

- **Transit recovery:** deterministic BLS with Astropy and NumPy backends, simulated Gaussian noise, random and periodic gaps, independent seeds, periodogram and folded light curve plots.
- **ADCS:** rigid-body quaternion propagation with three reaction wheels, wheel momentum and torque saturation, PID control with anti-windup, gravity-gradient and configurable sinusoidal disturbances. This is a simulated idealized model. MG90S/MPU6050 work is actuator identification only, not flight qualification.
- **Orbit and power:** two-body Kepler periods, coplanar Hohmann transfers, eclipse and energy ledger with explicit SI units and stated idealizations.
- **Telemetry:** CRC-protected packet framing, sequence/time integrity checks, fault injection, anomaly flags, and lossless zlib/LZMA compression measurements.
- **Web:** real Three.js/React Three Fiber 1U CubeSat and reaction wheel visualization, Plotly scientific plots, interactive controls, and local Pyodide execution of the packaged Python engine. The UI requires network access to load the pinned Pyodide runtime from jsDelivr on first visit; it does not imply a static-hosted Python server.
- **Formal methods:** Lean 4 + Mathlib source and CI build for named arithmetic/orbital lemmas. Only statements that pass the recorded Lean build are presented as verified.

## Install and run

The installable package supports Python 3.11+. The exact repository lock and CI run use Python 3.13.

```sh
python -m pip install .
python -m pip install pytest
pytest -q
nexvora-bench --trials 12 --seed 2026 --csv benchmark.csv --json benchmark.json
```

Build the web workstation:

```sh
cd web
npm ci
npm run build
npm run test:e2e
```

Builds use static export. GitHub Pages project path configuration is handled by CI. The Pyodide browser runtime is downloaded from its pinned CDN URL; offline browser execution is not currently supported.

## Reproducible study results

Run `python research/run_experiments.py` to regenerate versioned CSV/JSON manifests under `research/results/`. The committed results were generated with deterministic seeds and are synthetic/simulated:

| Study | Cases | Result summary |
|---|---:|---|
| Transit recovery | 270 | At 250 and 500 ppm, all 30 trials in each of three gap patterns recovered within the configured period tolerance. At 1000 ppm, recovery was 0.70 random, 0.90 periodic, and 0.60 combined. Wilson 95% intervals are in `summary.json`. |
| ARX identification | 90 | Synthetic held-out mean R²: step 0.9911, chirp 0.9315, PRBS 0.9566. These are simulated fixture results, not measurements from an ESP32/servo/IMU. |
| Attitude integration reference | 120 | Constant-torque analytic comparison. Maximum angle error fell from 4.03e-10 rad at 0.2 s to 1.18e-13 rad at 0.025 s across the recorded cases. |
| Mission uncertainty | 50,000 | Seed 71000 altitude Monte Carlo: Δv mean 216.678 m/s, SD 0.772 m/s, 5th–95th percentiles 215.404–217.947 m/s. Power integration is compared to a 1 s numerical reference in the manifest. |

These experiments validate software behavior under specified synthetic assumptions; they do not validate a physical spacecraft or establish operational performance. Full protocols and limitations are in the three manuscript packages.

## Validation and security

```sh
python -m pytest -q tests
python research/run_experiments.py
cd web && npm ci && npm audit --audit-level=high && npm run build && npm run test:e2e
python -m pip_audit -r engine/requirements-lock.txt
```

GitHub Actions runs Python tests and dependency audit, web audit/build/browser checks, Lean build and Pages deployment. Dependency versions are pinned in Python lock metadata and `web/package-lock.json`. Review `SECURITY.md` for supported reporting. Release wheels and source archives are generated with `python -m build engine`; they are installable artifacts, not uploaded to PyPI by this workflow.

## Research packages

`research/01-transit-gaps`, `research/02-actuator-identification`, and `research/03-mission-uncertainty` each contain a LaTeX draft, exact reproduction commands and corresponding machine-readable results. They are draft manuscripts, not peer-reviewed publications. No novelty or physical validation claim is made.

## Provenance and disclosure

Imported local source and license details are recorded in `provenance/IMPORTS.md`; copied ExoSignal source license text is preserved in `provenance/EXOSIGNAL-LICENSE`. Other named projects are not represented as contributors or upstream code sources unless listed there. NEXVORA implementation and research scripts were developed independently in this repository. AI assistance was used to draft and refine code, documentation, tests and manuscript text; a human maintainer remains responsible for source review, scientific interpretation and release decisions.

## Deployment

GitHub Actions builds the static site and deploys the artifact to GitHub Pages after push to `main`. For Vercel, import the repository, set the project root to `web`, and use `npm ci` / `npm run build`. GitHub Pages remains the reproducible default deployment.

## License

MIT. See [LICENSE](LICENSE). Third-party attribution and source licensing are recorded separately in `provenance/`.
