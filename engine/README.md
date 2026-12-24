# nexvora-space

Python 3.11+ scientific kernels for reproducible transit recovery, spacecraft attitude and orbit/power studies.

Install with `python -m pip install nexvora_space-0.2.0-py3-none-any.whl` or `python -m pip install .` from this package directory. The command `nexvora-bench` runs deterministic BLS recovery trials and can write CSV/JSON manifests. `nexvora-sweep` runs the multi-seed transit matrix.

All built-in fixtures and manuscript experiments are simulated or numerical reference comparisons. They are not physical spacecraft validation or flight-qualified software. See the repository README for models, assumptions, results and limitations.

MIT License; see `LICENSE`.
