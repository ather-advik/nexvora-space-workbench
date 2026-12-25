# NEXVORA Space Workbench — execution report

**Repository:** https://github.com/ather-advik/nexvora-space-workbench  
**Current implementation:** commit `3c3d6b1` plus release-documentation changes in progress  
**Target release:** v0.3.0 (awaiting final green CI and release asset verification)  
**Pages:** https://ather-advik.github.io/nexvora-space-workbench/

## Completed

- Implemented the Python scientific package and a static Next.js workbench using local Pyodide/NumPy assets, React Three Fiber, Plotly, and offline service-worker caching.
- Added reaction-wheel/body attitude simulation with saturation, disturbances, sensor effects, PID and actuator effectiveness fault injection; added orbit propagation, Hohmann transfer, geometric eclipse/power, telemetry integrity and compression modules.
- Expanded browser E2E coverage for transit, attitude/3D/faults, orbit/power, telemetry, Lean display and offline computation. CI runs Python tests and experiments, web build/E2E, Lean, dependency audits, package build/twine/install smoke check and Pages deployment.
- Ran an archived Kepler injection campaign against 30 confirmed targets and 30 DR25 false-positive controls: 1,000 injections, 90 controls, 82 FITS files (20,998,080 bytes), zero retrieval failures. Results and source SHA-256 manifest are committed in `research/results/` and `REAL_DATA_RESULTS.csv`.
- Archived-cadence recovery within 1% period error: 807/1,000 overall; random gaps 273/334 (81.7%), periodic gaps 269/333 (80.8%), combined gaps 265/333 (79.6%). Held-out target results are 181/220 (82.3%), 182/220 (82.7%), and 177/220 (80.5%). Recovery by injected depth: 500 ppm 221/360 (61.4%), 1,000 ppm 317/360 (88.1%), 2,000 ppm 269/280 (96.1%). These measure this injection protocol and selected targets only. The 7-MAD control threshold crossed on 24/30, 24/30 and 22/30 controls; this is not a false-alarm rate or classifier validation.
- Measured reproducible simulations: 90 ARX cases (mean held-out R² 0.9911 step, 0.9315 chirp, 0.9566 PRBS); 120 attitude analytic-reference cases (maximum angle error 4.028e-10 rad at 0.2 s, 1.183e-13 rad at 0.025 s); 30 simulated PID cases; 50,000 seeded mission draws (mean Δv 216.678 m/s, SD 0.772 m/s, 5th–95th 215.404–217.947 m/s). J2 RK4 endpoint position error against SciPy DOP853 fell from 29.340 m at 60 s to 0.09049 m at 15 s.
- Built source and wheel distributions, passed `twine check` and installed-wheel smoke test in CI. Pinned dependency audits passed in the previous CI run.
- The Lean CI job completed successfully for the committed theorem set. Only statements actually compiled by that build are labelled verified.
- The repository is public and GitHub Pages is configured. The latest run deployed Pages successfully.
- Recorded internal AI-assisted adversarial reviews and source attribution; no external review is claimed.

## Latest verification and blocker

GitHub Actions run [51745337128](https://github.com/ather-advik/nexvora-space-workbench/actions/runs/51745337128) passed Python tests/experiments/audit/package checks, web build/E2E/security audit, Lean, and Pages deployment. The manuscript job failed on one 6.91 pt overfull line in manuscript 03. That text has now been shortened; a fresh CI run is required to verify the final-pass warning check. This report and release documentation are also being synchronized to the actual campaign and release state.

## Remaining before release

- Push the corrected manuscript and synchronized report, then confirm all jobs including final-pass LaTeX warning checks pass.
- Download and inspect the final CI wheel, sdist, experiment results and three PDFs; attach the installable artifacts and manuscripts to GitHub release v0.3.0.
- Verify the release tag/assets and live Pages response after the final deployment, then record exact URLs and hashes here.

## Evidence limits

The Kepler data are archived observations with controlled injected signals, not a measurement of survey completeness. The control result is a method-specific threshold crossing count, not an astrophysical false-positive rate. The MG90S/MPU6050 setup is an actuator identification/simulation context; no physical bench session, flight qualification or hardware validation is claimed. Mission models are idealized and do not constitute mission design certification. Manuscripts are research drafts, not peer-reviewed publications. No Zenodo DOI or PyPI upload is claimed. AI assistance was used in code and documentation drafting; authorship, interpretation and publication claims remain subject to author review.
