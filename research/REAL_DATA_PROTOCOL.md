# Archived Kepler validation protocol (Phase III)

**Status: not yet executed; no archived light curve has been included in the results.** The published transit sweep remains a synthetic software benchmark.

## Preregistered selection and processing

Use the NASA Exoplanet Archive Q1–Q17 DR25 KOI table to enumerate targets and periods. The fetched catalog snapshot and its checksum are in `research/data/`. Provisional candidates are the first 30 unique KIC IDs in ascending order with `CONFIRMED` disposition and finite positive DR25 period. Before analysis, require MAST long-cadence PDCSAP coverage with at least three catalog-predicted transits, preserve excluded-target reasons, and freeze the coverage-qualified list. Do not rank by measured NEXVORA recovery. Controls must be selected from the same Kepler target population, with disposition `FALSE POSITIVE` and no confirmed-planet label; report those controls separately.

Retrieve Kepler long-cadence light curves from MAST through `astroquery.mast.Observations`. Preserve the original FITS files, observation/product metadata, MAST query timestamp, target and quarter identifiers, archive URLs, byte counts, and SHA-256 digests. Prefer PDCSAP flux, discard non-finite flux/time and non-positive quality rows under an explicitly recorded quality mask, and normalize each quarter independently by its median. Do not stitch across quarter discontinuities without a documented transform. Keep each target wholly in one analysis partition; use one quarter/segment only to estimate noise and different quarter/segments for injection evaluation. A target is never used in both tuning and final evaluation.

Inject periodic box transits at catalog periods into held-out archived flux residuals. Stratify trial counts equally over targets, depths and the three frozen gap conditions (random, periodic downlink, combined). Seed each trial from SHA-256 of `target_id|segment_id|gap|trial_index`, so the trial is independent of execution order. Compare recovered periods against the catalog period using the prespecified relative tolerance of 1%; count a trial as a false positive if the strongest BLS candidate is outside tolerance. Report target-clustered bootstrap 95% intervals alongside trial counts; do not treat injections within one target as independent astronomical targets. Compare the period grid and power ranking with Astropy `BoxLeastSquares`; Lightkurve is an optional independent I/O and preprocessing cross-check, not ground truth.

## Required output and provenance

`REAL_DATA_RESULTS.csv` must contain one row per trial and fields for target, segment, catalog period, injected period/depth, noise estimate, gap pattern, seed, recovery flag, recovered period, relative error, false-positive flag, backend, and source checksums. `real_data_manifest.json` must record API/query version, all selected/excluded targets, exact parameters, file checksums, software versions, and execution timestamp. This report is deliberately not populated with invented observational metrics.

## Current execution status

The public catalog query succeeded and is preserved with provenance. A MAST filtered query for the first provisional target returned no rows, and a retry timed out; no light-curve FITS file has been obtained. Therefore the 30-target archive sample, controls, and injection experiment are not yet executed. `REAL_DATA_RESULTS.csv` is intentionally header-only. The optional dependencies are recorded in `research/requirements.txt`, but an end-to-end campaign runner has not yet been implemented or validated. Do not infer that protocol completion means experimental completion.

## Reference sources

- NASA Exoplanet Archive, [Kepler Stellar data resources](https://exoplanetarchive.ipac.caltech.edu/docs/Kepler_stellar_docs.html) and [TAP/API documentation](https://exoplanetarchive.ipac.caltech.edu/docs/program_interfaces.html).
- STScI MAST, [API Advanced Search](https://outerspace.stsci.edu/spaces/MASTDOCS/pages/153686876/API%2BAdvanced%2BSearch).
- NASA Exoplanet Archive, [Kepler data products overview](https://exoplanetarchive.ipac.caltech.edu/docs/Kepler_Data_Products_Overview.html).
