# PyPI release status

Checked 2026-12-25: `https://pypi.org/pypi/nexvora-space/json` returned HTTP 404 (name not registered at check time). Local v0.2.0 wheel and sdist are available from the existing GitHub release and have passed the repository's existing package checks. PyPI publication is not authorized by the project instructions; no upload was attempted.

Remaining action: the package owner must confirm account ownership/name reservation and explicitly authorize the PyPI upload. Before upload, rebuild from the final release commit, run `twine check dist/*`, install each artifact in a clean environment, execute documented examples, and configure PyPI trusted publishing for the repository workflow. A 404 is time-sensitive and is not a reservation.
