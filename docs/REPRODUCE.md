# Reviewer reproduction guide

1. Use CPython 3.11 or newer and Node 20 or newer; record OS and package lock hashes.
2. In `engine`, `python -m pip install -e .`; from repository root, `python -m pip install pytest` and `python -m pytest -q tests`.
3. Run `python -m nexvora_space.cli --trials 12 --seed 2026 --csv benchmark.csv --json benchmark.json` from `engine`. Preserve both generated files unchanged and inspect all 12 rows.
4. In `web`, run `npm ci && npm run build`. `web/out` is a static preview only; it does not invoke the Python solver.
5. For any physical telemetry, keep the original immutable, label measured/simulated/archived roles, include units and calibration records, and reserve independent sessions for validation.

Known review issues: tests cover only baseline numerical behavior, not convergence or broad failure envelopes. Benchmarks are short synthetic recovery checks, not timing benchmarks. The ARX velocity metric is a finite-difference diagnostic. No experimental dataset, Lean proof, uncertainty propagation for every kernel, or flight qualification is included.
