# NEXVORA Space Workbench

NEXVORA is an independent scientific Python package and browser based aerospace engineering workstation. Version 0.3.0 contains executable orbital, transit, actuator identification, attitude propagation, power and telemetry tools. All bundled study results are simulated numerical experiments unless explicitly marked otherwise.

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
- **Web:** Three.js/React Three Fiber 1U CubeSat and reaction wheel visualization, interactive Plotly charts, and Pyodide execution of the packaged Python engine in the browser. The pinned Pyodide core and NumPy wheel are served from this repository and cached by a service worker; after the first successful load the workbench can rerun calculations offline. Static hosting does not provide a Python server.
- **Formal methods:** Lean 4 + Mathlib source and CI build for named arithmetic/orbital lemmas. Only statements that pass the recorded Lean build are presented as verified.

## Install and run

The installable package supports Python 3.11+. The exact repository lock and CI run use Python 3.13.

```sh
python -m pip install ./engine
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

Builds use static export. GitHub Pages project paths are configured by CI. The browser runtime is pinned to Pyodide 314.0.8 and NumPy's wheel digest is checked against the Pyodide lockfile during asset preparation. See `web/THIRD_PARTY_NOTICES.md` for attribution and license details.

## Reproducible study results

Run `python research/run_experiments.py` to regenerate the deterministic numerical studies under `research/results/`. These experiments are simulated. A separate archived-data injection campaign uses public Kepler observations and is reported separately below:

| Study | Cases | Result summary |
|---|---:|---|
| Transit recovery | 270 | At 250 and 500 ppm, all 30 trials in each of three gap patterns recovered within the configured period tolerance. At 1000 ppm, recovery was 0.70 random, 0.90 periodic, and 0.60 combined. Wilson 95% intervals are in `summary.json`. |
| ARX identification | 90 | Synthetic held-out mean R²: step 0.9911, chirp 0.9315, PRBS 0.9566. These are simulated fixture results, not measurements from an ESP32/servo/IMU. |
| Closed-loop PID gain sweep | 30 | Three fixed gain pairs, ten seeded cases each. Highest tested pair: median final error 0.530°, median overshoot 6.16%; 0/10 cases met the 2% settling criterion within 20 s. |
| Attitude integration reference | 120 | Constant-torque analytic comparison. Maximum angle error fell from 4.03e-10 rad at 0.2 s to 1.18e-13 rad at 0.025 s across the recorded cases. |
| Mission uncertainty and numerical cross-check | 50,000 + 3 step sizes | Seed 71000 altitude Monte Carlo: Δv mean 216.678 m/s, SD 0.772 m/s, 5th–95th percentiles 215.404–217.947 m/s. Cowell RK4/J2 one-orbit endpoint error against SciPy DOP853 decreased from 29.34 m at 60 s to 0.0905 m at 15 s. |

### Archived Kepler injection campaign

GitHub Actions campaign 51742956373 used 30 confirmed DR25 targets and 30 DR25 false-positive controls. It scored 1,000 box-transit injections into archived PDCSAP light curves and 90 unmodified control runs. No Gaussian noise was added; the observed archive residuals were retained. A blind 2,500-period Astropy BLS search recovered 807/1,000 injected periods within 1%: random cadence gaps 273/334 (81.7%), periodic gaps 269/333 (80.8%), and combined gaps 265/333 (79.6%). On the 20-target held-out set, recovery was 82.3%, 82.7%, and 80.5%. Recovery varied strongly with injected depth: 61.4% at 500 ppm, 88.1% at 1,000 ppm, and 96.1% at 2,000 ppm.

The best BLS candidate exceeded a 7-MAD SNR threshold on 24/30, 24/30, and 22/30 DR25 false-positive controls across the same gap patterns. This shows the threshold is not a reliable candidate classifier or calibrated false-alarm test. Full row-level trial data are in `REAL_DATA_RESULTS.csv`; FITS file hashes, baseline comparisons, and cluster intervals are in `research/results/real_kepler_summary.json`. Reproduce with `python research/real_kepler_campaign.py --targets 30 --trials 1000 --controls 30`.

These experiments validate software behavior under specified synthetic assumptions; they do not validate a physical spacecraft or establish operational performance. Full protocols and limitations are in the three manuscript packages.

### Archived Kepler Q1 cross-check (limited observational software check)

`python research/real_kepler_validation.py` downloads four public Q1 long-cadence PDCSAP light curves from MAST, checks each file against the SHA-256 recorded in `research/real_kepler_q1_targets.json`, and compares the package's Astropy and NumPy BLS backends. The check crosses two flux treatments (median and 301-cadence rolling-median normalization) with 2,500- and 5,000-sample period grids, writing 32 rows to `research/results/real_kepler_q1_validation.csv`. Raw FITS files stay outside the repository.

In this selected four-target check, the two catalog-confirmed controls had best grid errors of 0.0207% (KIC 10666592, catalog period 2.204735417 d) and 0.00434% (KIC 8191672, 3.548465446 d). The two catalog false-positive controls did not recover their catalog periods within this search: best errors were 350% (KIC 1433962, 1.592633181 d) and 69.6% (KIC 2014991, 6.49676881 d). These four hand-selected targets are a reproducibility/sanity check, not a blinded benchmark, a sensitivity estimate, an independent discovery, or a validation of the model's false-positive classifier. Reported box depths are algorithm outputs and are not vetted physical transit depths. Results depend on one Q1 segment, the stated search range, cadence quality filtering and detrending choice; catalog dispositions are comparison labels, not labels inferred by NEXVORA.

Source products: [MAST Kepler archive](https://archive.stsci.edu/missions-and-data/kepler); catalog comparison: [NASA Exoplanet Archive](https://exoplanetarchive.ipac.caltech.edu/docs/intro.html). The retrieval, hash check, data cleaning, backend comparison and tests were AI-assisted implementation. A human maintainer must reproduce and review the result before claiming independent student achievement or using it in a submission.

## Validation and security

```sh
python -m pytest -q tests
python research/run_experiments.py
cd web && npm ci && npm audit --audit-level=high && npm run build && npm run test:e2e
pip-audit -r engine/requirements-lock.txt
```

GitHub Actions runs 27 Python tests, reproducible numerical experiments, a pip dependency audit and wheel/sdist smoke check; npm audit, static build, six Chromium end-to-end checks (including offline engine reuse and a failed-wheel simulation), Lean build/axiom audit, warning-free final-pass LaTeX compilation, and GitHub Pages deployment. The latest successful full workflow is [51746008636](https://github.com/ather-advik/nexvora-space-workbench/actions/runs/51746008636). Dependency versions are pinned in Python lock metadata and `web/package-lock.json`. Review `SECURITY.md` for reporting. The v0.3.0 wheel, source archive, manuscript PDFs and SHA-256 list are attached to the [GitHub release](https://github.com/ather-advik/nexvora-space-workbench/releases/tag/v0.3.0). PyPI publication is separate from the GitHub release.

## Research packages

`research/01-transit-gaps`, `research/02-actuator-identification`, and `research/03-mission-uncertainty` each contain a LaTeX draft, exact reproduction commands and corresponding machine-readable results. They are draft manuscripts, not peer-reviewed publications. No novelty or physical validation claim is made.

## Provenance and disclosure

Imported local source and license details are recorded in `provenance/IMPORTS.md`; copied ExoSignal source license text is preserved in `provenance/EXOSIGNAL-LICENSE`. Other named projects are not represented as contributors or upstream code sources unless listed there. NEXVORA implementation and research scripts were developed independently in this repository. AI assistance was used to draft and refine code, documentation, tests and manuscript text; a human maintainer remains responsible for source review, scientific interpretation and release decisions.

## Deployment

GitHub Actions builds the static site and deploys the artifact to GitHub Pages after push to `main`. For Vercel, import the repository, set the project root to `web`, and use `npm ci` / `npm run build`. GitHub Pages remains the reproducible default deployment.

## License

MIT. See [LICENSE](LICENSE). Third-party attribution and source licensing are recorded separately in `provenance/`.

