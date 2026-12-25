# Adversarial review record

**Scope:** engineering kernels, archived-transit experiment design, browser execution, release evidence. These were internal AI-assisted read-only review passes. They are not external peer review or a substitute for a human scientific review.

## Aerospace and numerical models

- Review caught the quaternion error being formed in the inertial frame. The controller now uses `conj(q) * q_desired`, expressing the error in the body frame; regression coverage checks the expected motor command.
- Review rejected deleting wheel momentum by hard clipping and flagged held disturbance torque across RK4 stages. The implementation uses rate limiting at the momentum boundary and evaluates disturbances at each RK stage. Friction, gyro bias/noise, torque/momentum saturation, and a seeded PID robustness sweep are included.
- The Kepler period and Hohmann calculations are checked against analytical expressions. Cowell RK4/J2 propagation is compared with SciPy DOP853 at three steps; the recorded one-orbit position error falls from 29.34 m at 60 s to 0.0905 m at 15 s.
- Remaining model limits: rigid bus, ideal orthogonal reaction wheels, simplified friction and sensor model, spherical cylindrical eclipse, fixed panel incidence, two-body impulsive Hohmann transfers. No hardware or flight qualification is claimed.

## Astronomy experiment

- Review identified the MAST path error. The campaign now uses the zero-padded nine-digit KIC directory and archives the FITS inputs with SHA-256 values.
- Review identified leakage from a catalog-centered period window, native-transit contamination, and confusion between injected-signal misses and false-positive controls. The campaign uses a broad period grid, masks native confirmed transits before injection, and reports DR25 false-positive controls separately.
- The latest campaign uses 30 confirmed targets, 30 DR25 false-positive controls, 1,000 injections, and 90 null-control runs. The 7-MAD candidate threshold fires on 73.3–80.0% of the selected control light curves, so it is explicitly described as an inadequate standalone classifier.
- Remaining limits: deterministic catalog-ordered sample, box-shaped injected signals, catalog duration prior, imposed downlink mask, and selected DR25 controls. This is not a Kepler pipeline completeness or reliability measurement.

## Web and release surface

- Review identified that static export could not execute Python and that CDN-only runtime loading prevented offline reruns. The app bundles checksum-verified Pyodide/NumPy assets locally and runs the engine in-browser. Chromium E2E verifies a transit rerun with network access disabled.
- Review flagged navigation and keyboard-accessibility gaps. The workbench now provides named navigation, pressed-state tabs, skip link, focus treatment, online/offline status, and install metadata.
- Remaining limits: static-hosted Python runs only in the browser through Pyodide; no remote API service is included. First use needs successful download of the static site and its local runtime assets.

## Review status

The review findings above were addressed in code or recorded as limitations. Python, browser, Lean, dependency, scientific-experiment, and LaTeX jobs run in GitHub Actions. Human review of authorship, scientific interpretation, and release claims remains outstanding.
