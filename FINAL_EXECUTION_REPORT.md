# NEXVORA Phase III execution report

**Checkpoint:** 2026-12-25. **Repository:** [`ather-advik/nexvora-space-workbench`](https://github.com/ather-advik/nexvora-space-workbench). **Current published version:** v0.2.0. **Phase III v0.3.0:** not released.

## Completed in this checkpoint

- Reconfirmed repository at commit `6b70d34`; work began from existing `main`, no duplicate repository created.
- Confirmed GitHub Actions run `51730006358` completed successfully (Python, web and Lean CI); previous release is v0.2.0.
- Added `research/REAL_DATA_PROTOCOL.md` defining deterministic archival target selection, no-leakage segmentation, MAST provenance/checksum fields, injection trial seeding, controls, metrics, and explicit stop conditions. This is a protocol only; no real-data experiment is claimed.
- Retrieved and preserved the NASA Exoplanet Archive Q1–Q17 DR25 confirmed KOI catalog snapshot (2,731 rows, SHA-256 `964cd3b9ea5ed019fbe35a8f6d99e2564f07bbff98f95d042758ba880f685d82`) and a manifest with 30 provisional unique target IDs. This is catalog evidence, not light-curve validation. A MAST filtered query for KIC 757450 returned zero results; a retry timed out after 30 seconds. No FITS was downloaded.
- Added `research/requirements.txt` for optional Astroquery/Lightkurve research dependencies.
- Added `PYPI_RELEASE_STATUS.md`: name lookup returned HTTP 404 at check time; no upload attempted because publication requires owner authorization.
- Added `ZENODO_RELEASE_STATUS.md` and `EXTERNAL_REVIEW_TRACKER.md`; no DOI, manuscript submission, outreach, or independent review is claimed.
- Added LaTeX source for the scientific validation status and hardware protocol. PDF build status is reported after compilation checks.
- Built the requested scientific validation, hardware protocol, and student mastery PDFs with Tectonic; each compiled successfully. Tectonic emitted a host Fontconfig configuration error message during PDF rendering; it did not prevent PDF output. This environment warning remains unresolved.
- Checked Windows serial devices: COM3–COM6 are Bluetooth serial links; no ESP32 was identified and no hardware experiment was run.

## Existing evidence, not new Phase III results

- v0.2.0 already includes 270 deterministic **synthetic** transit injections; 90 synthetic actuator identification cases; attitude reference simulations; 50,000-sample mission uncertainty simulation; browser, Python, and Lean tests; and three software-research manuscript drafts.
- Phase III checks run locally: `pytest` 13 passed; web static production build succeeded; Playwright 5 passed; `npm audit --audit-level=high` found 0 vulnerabilities; package wheel/sdist built and `twine check` passed. `lake` is not installed locally. Existing GitHub CI run 51730006358 was green on the prior commit.
- Existing 100% recovery cells at 250/500 ppm and lower recovery at 1000 ppm describe the configured synthetic fixtures only. They are not Kepler completeness estimates.
- Existing attitude dynamics are simulated rigid-body/reaction-wheel results. They do not establish physical validity or flight qualification.
- Existing Lean build/axiom audit covers only the committed theorem set. No expanded Phase III theorem claims have been made.

## Remaining work

| Workstream | Remaining status |
|---|---|
| Archived Kepler validation | Fix MAST target query/retrieval; retain original FITS/checksums, freeze coverage-qualified 30-target/control sample, implement and run ≥1,000 seeded trials, calculate clustered uncertainty and compare Astropy/Lightkurve. Current `REAL_DATA_RESULTS.csv` is header-only. |
| Spacecraft models | Audit/update wheel friction, sensor bias/noise, momentum limits, disturbances, robust PID, perturbation and eclipse/power models; add analytical, convergence and Monte Carlo tests. Existing code needs review before claiming these requirements complete. |
| Physical ECHO-X | Advik must connect and identify exact ESP32/MG90S/MPU6050 variants, confirm datasheets and safe supply, then collect raw sessions using `HARDWARE_VALIDATION_PROTOCOL.pdf`. No experiment was performed here. |
| Lean | Add proved propositions and rerun complete Lean build and axiom audit. |
| Manuscripts | Update drafts with real results only after the above runs; compile, inspect warnings and assemble reviewer package. No peer review or submission. |
| Distribution | Run fresh package build, `twine check`, clean installs and examples on final commit; obtain explicit PyPI owner/release approval before upload. |
| Zenodo | Review metadata, authorship, license and archive contents; link account and mint DOI only with approval. |
| Web/PWA/accessibility | Verify offline Pyodide dependency licensing, service-worker behavior, mobile/accessibility and exports, then expand browser tests. |
| v0.3.0 | Run full checks/security/licensing and install validation, update changelog, push, wait for green CI/Pages, then create and verify release. |
| Required packaging | Build and inspect `RESEARCH_REVIEW_PACKAGE.zip`, student PDF, exact real-data CSV and final PDFs; include no fictitious evidence. |

## Decision limits

PyPI publication, Zenodo DOI creation, manuscript submission, and contacting external researchers remain gated by account ownership/author approval. The existing GitHub repository publication authorization does not satisfy those separate gates. The current release and production website are v0.2.0 and the existing Pages site.

AI assistance was used for code and documentation drafting. The named student author must review attribution, interpretation, and claims before external use.
