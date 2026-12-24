# Reproduction guide

1. Use Python 3.13 for the checked-in exact environment lock and Node.js 22. The installable package supports Python 3.11+.
2. Install `python -m pip install -r engine/requirements-lock.txt` and `python -m pip install --no-deps ./engine`.
3. Run `python -m pytest -q tests`.
4. Regenerate synthetic experiment manifests with `python research/run_experiments.py`.
5. Build the three PDFs with `tectonic research/01-transit-gaps/main.tex` and corresponding paths for 02 and 03.
6. In `web/`, run `npm ci`, `npm run build`, then `npm run test:e2e`.
7. Build distributions with `python -m build engine --outdir dist` and inspect with `twine check dist/*`.

Results are synthetic or numerical reference comparisons, not archived observations or physical measurements. Seeds and model assumptions are embedded in the study runner and JSON manifests.
