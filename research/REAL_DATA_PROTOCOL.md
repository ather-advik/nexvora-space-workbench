# Archived Kepler validation protocol and execution record

**Status:** executed as GitHub Actions campaign [51742956373](https://github.com/ather-advik/nexvora-space-workbench/actions/runs/51742956373). This is a controlled injection-recovery experiment on archived observations, not a new planet search or a pipeline reliability estimate.

## Data and target selection

The campaign uses NASA Exoplanet Archive Q1–Q17 DR25 confirmed and false-positive KOI snapshots. It selects 30 unique confirmed targets and 30 unique false-positive controls in catalog order, excluding identifiers that do not meet the implemented period/duration constraints. A target is scored only when public MAST Kepler long-cadence coverage spans at least 3.1 catalog periods. The archived FITS inputs are kept under `research/data/kepler/`; each file's MAST URL, target, quarter, byte count, usable cadence count, and SHA-256 are listed in `research/results/real_kepler_summary.json`.

PDCSAP flux is filtered to finite positive flux with `SAP_QUALITY == 0`. Each file is median filtered and normalized, then target segments are time sorted and deduplicated. For confirmed targets, catalog transit neighborhoods are interpolated over before injection. Controls are not altered and receive no injected signal. The deterministic first 10 targets per group form development samples; the remaining 20 per group are held out.

## Injection and scoring

The 1,000 trials are distributed over the 30 confirmed targets, random/periodic/combined gap patterns, and 500/1,000/2,000 ppm depths. Random masking removes 10% of cadences. Periodic masking removes `t mod 30 d < 1.5 d`; combined masking applies both. Epochs are seeded and offset from catalog transit epochs. Period search uses 2,500 geometrically spaced periods from 0.8 d to `min(20 d, observed baseline / 3)` and does not use the known period to narrow the search. The duration grid is centered on the catalog duration. Recovery is relative period error at most 1%.

A separate unmodified-control run for each gap pattern flags a best candidate at robust MAD-based SNR >= 7. This is a threshold-crossing diagnostic for these selected DR25 false-positive objects, not an instrument false-alarm rate. Injections that fail the period tolerance are recorded as misses/wrong periods and are not counted as control false positives.

## Results and reproducibility

The campaign recovered 807 of 1,000 injected periods overall: 273/334 random-gap trials (81.7%), 269/333 periodic-gap trials (80.8%), and 265/333 combined-gap trials (79.6%). Held-out recovery across 20 targets was 82.3%, 82.7%, and 80.5%, respectively. By injection depth, recovery was 221/360 (61.4%) at 500 ppm, 317/360 (88.1%) at 1,000 ppm, and 269/280 (96.1%) at 2,000 ppm. The 7-MAD control threshold crossed on 24/30, 24/30, and 22/30 controls across the three patterns, showing that threshold alone does not vet candidates.

- Trial-level records: `REAL_DATA_RESULTS.csv`.
- Observation/file manifest, backend baselines, uncertainty intervals, and aggregate results: `research/results/real_kepler_summary.json`.
- Retrieval/coverage errors: `research/results/real_kepler_failures.csv` (header-only for this successful run).
- Reproduce with `python research/real_kepler_campaign.py --targets 30 --trials 1000 --controls 30` after installing `engine/requirements-lock.txt`.

The raw archive files are committed so cached-data reproduction is possible. The script still reads MAST directory listings before reusing cached files.

## Limitations

This deterministic sample is not population representative. PDCSAP processing, per-file median filtering, native-transit interpolation, a catalog-duration prior, box-shaped synthetic injections, and imposed gap masks affect the measured rates. The DR25 false-positive controls are not pure noise. No Kepler pipeline completeness, exoplanet discovery, physical validation, or originality claim follows from these results.

## References

See the cited MAST archive and DR25 catalog papers in `research/01-transit-gaps/main.tex`. The campaign uses publicly archived inputs; exact source checksums are retained in the JSON manifest.
