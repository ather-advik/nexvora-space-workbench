# nexvora-space

Python 3.11+ scientific kernels for reproducible transit recovery, spacecraft attitude, orbit/power, and telemetry studies.

Install from this package directory with `python -m pip install .` or install the versioned wheel `nexvora_space-0.3.0-py3-none-any.whl`. The `nexvora-bench` command runs deterministic BLS recovery trials and can write CSV/JSON manifests. `nexvora-sweep` runs the multi-seed transit matrix.

Built-in fixtures and most manuscript experiments are simulated or numerical reference comparisons. The separately labeled archived Kepler injection campaign adds simulated transit signals to MAST observations; it is not a new planet search or a vetted completeness/reliability measurement. No physical spacecraft validation or flight qualification is claimed. See the repository README and `REVIEW_SUMMARY.md` for models, assumptions, results and limitations.

MIT License; see `LICENSE`.
