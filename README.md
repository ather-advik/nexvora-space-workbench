# NEXVORA Space Workbench

An independent, reproducible Python science package plus a static mission-control interface. Version 0.1 is an engineering prototype: the Python kernels are executable; the web UI uses clearly labeled deterministic preview data and has no browser-to-Python bridge.

```mermaid
flowchart LR
  A[Deterministic fixtures] --> B[Python 3.11 scientific kernels]
  B --> C[pytest and CLI benchmark]
  A --> D[Next.js static interface]
  C --> E[CSV / JSON reports]
  F[Imported source copies] --> G[Provenance register]
```

## Modules

- Transit: seeded 500 ppm synthetic noise, random dropout/downlink gap injection, Astropy BoxLeastSquares recovery, CSV/JSON benchmark CLI.
- ADCS: first-order ARX identification of supplied command/angle telemetry, R² and velocity RMSE. MG90S-class equipment is actuator identification only, not flight-qualified hardware.
- Mission: SI two-body orbital period/Hohmann estimates, idealized eclipse/power accumulation, seeded altitude-uncertainty Monte Carlo.
- Web: responsive static Next.js preview with transit dropout and CSV export, attitude command visualization, and Hohmann calculator. Python calculations are run in the package/CLI, not silently claimed in-browser.

## Install and reproduce

```sh
python -m pip install ./engine
python -m pip install pytest
pytest -q
nexvora-bench --trials 12 --seed 2026 --csv benchmark.csv --json benchmark.json
```

`python -m pip install ./engine` requires Python 3.11+ and installs NumPy, SciPy, and Astropy. Web build: `cd web && npm ci && npm run build`; static output is `web/out/`, suitable for Vercel static output or GitHub Pages artifact deployment. No backend is configured.

## Initial reproducible benchmark

Executed locally with CPython 3.13.14, NumPy 2.5.1, SciPy 1.18.1 and Astropy 7.2.4: `python -m nexvora_space.cli --trials 12 --seed 2026` reported 12/12 trials (1.0 fraction) with absolute period error below 0.1 day. Each trial used the deterministic synthetic setup, a fixed 3 day period and 500 ppm Gaussian noise; random dropout ranged from 0 to 30% and an 8% periodic downlink window was applied. The generated row-level manifest is `benchmark.json`. This small, seeded result is a reproducibility check, not a general recovery performance estimate. No timing benchmark or independent hardware result is supplied.

## Scientific boundaries

The transit fixtures are simulated, not archived Kepler data. The ADCS estimator is a linear ARX model, not a rigid-body reaction-wheel simulation or a validated PID tuner. Power/eclipse uses a circular orbit and a constant eclipse fraction; battery energy may go negative because this is an unconstrained energy ledger. Hohmann assumes coplanar circular orbits and impulsive burns. These tools are educational and are not flight software.

Three research folders contain manuscript **draft packages**, with explicit result placeholders until their reproducible experiments and literature reviews are completed. No publication, novelty, Lean verification, authorship beyond the disclosed project contribution, or experimental result is asserted. AI assistance was used for implementation drafting; all scientific claims require human review.
