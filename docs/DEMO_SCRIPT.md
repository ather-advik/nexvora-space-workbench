# Engineering demonstration video script (about 3 minutes)

1. **0:00–0:25 — Scope.** Show the workbench and state that the bundled web page is a static preview while Python kernels run locally.
2. **0:25–1:05 — Transit.** Adjust the deterministic dropout slider, export CSV, then run `nexvora-bench --trials 12 --seed 2026`. Identify the injection and noise assumptions before showing the measured recovery fraction.
3. **1:05–1:45 — Actuator.** Explain ARX identification inputs and why servo/IMU characterization is not flight hardware qualification. Do not present preview rotation as measured telemetry.
4. **1:45–2:25 — Mission math.** Change two altitudes, review the ideal Hohmann delta-v and list the circular, coplanar, impulsive assumptions.
5. **2:25–3:00 — Reproduction.** Show pytest output, lockfiles, provenance and the research drafts’ pending-results labels. Close with limitations and the need for independent review.
