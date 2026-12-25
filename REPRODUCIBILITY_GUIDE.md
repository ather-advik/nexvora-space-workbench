# Reviewer reproduction guide

## Software and numerical suite

Use the repository's Python lock file and Node lock file. The current Python package requires Python 3.11+; the verified CI run uses Python 3.13. From the repository root:

```sh
python -m pip install -r engine/requirements-lock.txt
python -m pip install --no-deps ./engine
python -m pytest -q tests
python research/run_experiments.py
```

For the browser app:

```sh
cd web
npm ci
npm audit --audit-level=high
npm run build
npm run test:e2e
```

The end-to-end suite checks transit BLS, the 3D reaction-wheel model and fault injection, orbit/power with geometric eclipse, telemetry integrity/compression, theorem labels, and offline Python execution. GitHub Actions builds static output and deploys Pages; Pyodide runs in the browser, not on a static-hosting server.

## Archived Kepler campaign

The committed `REAL_DATA_RESULTS.csv`, 82 MAST FITS files, and `research/results/real_kepler_summary.json` correspond to successful Actions campaign 51742956373. Re-run with:

```sh
python research/real_kepler_campaign.py --targets 30 --trials 1000 --controls 30
```

The run records individual seeds, injected depths and epochs, period error, backend, source checksums, and control detections. Its threshold crosses frequently on DR25 false-positive controls; do not interpret it as an astrophysical reliability or Kepler pipeline completeness result. See `research/REAL_DATA_PROTOCOL.md` for implemented design and limitations.

## Hardware boundary

No physical telemetry is included. MG90S/MPU6050-style models support actuator identification and simulation only. A future bench run must preserve immutable raw files and device identity, calibration, units, timestamps, power limits, and session-level validation partitions. No flight qualification or physical validation is claimed.

## Distribution and review

Wheel and sdist build, `twine check`, and wheel-install smoke checks run in CI. The Python files are attached to the GitHub release; PyPI publication is separate. Lean statements shown in the UI are built with the pinned Mathlib target and axiom audit. Internal AI-assisted adversarial passes are documented in `REVIEW_SUMMARY.md`; no independent external or peer review has occurred.
