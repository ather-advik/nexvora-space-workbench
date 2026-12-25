# Phase III reproducibility guide

## Current release evidence

The repository's existing synthetic experiments can be reproduced with `python research/run_experiments.py` in an environment satisfying `engine/requirements-lock.txt`. These fixtures are software benchmarks and do not contain archive observations or physical hardware telemetry. Use `python -m pytest -q tests` for the current numerical suite, `npm ci && npm run build && npm run test:e2e` in `web/`, and `lake build` plus the repository Lean axiom audit in `lean/`.

## Archived Kepler campaign

The catalog snapshot is `research/data/q1_q17_dr25_confirmed_koi.csv`; verify it against `research/data/real_data_manifest.json`. The real-data protocol is `research/REAL_DATA_PROTOCOL.md`. `REAL_DATA_RESULTS.csv` is currently header-only because no archived light curve has been retrieved or processed. An end-to-end campaign runner remains to be implemented. Never fill the results with generated fixtures. Preserve downloaded original FITS files outside Git if archive size is too large, and publish their checksums and exact MAST product identifiers in the manifest. Keep held-out targets separate from tuning.

## Hardware campaign

No physical telemetry is currently available. Follow `HARDWARE_VALIDATION_PROTOCOL.pdf`; label every run and raw file with measured provenance. Stop if board/sensor/servo identities or supply limits are uncertain. Keep the raw acquisition and calibration files immutable.

## Releasing

Rebuild from the tagged source, run full CI and local package checks, and verify artifact checksums. PyPI and Zenodo account-side steps remain unperformed and require their respective owner authorization. A GitHub release or DOI is not a scientific review.
