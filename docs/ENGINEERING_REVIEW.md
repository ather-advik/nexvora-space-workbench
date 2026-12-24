# Adversarial engineering review — initial pass

**Review status:** self-review, not independent release approval.

- The browser does not call Python; labels disclose static preview behavior. Static deployment is therefore honest but not feature-parity with the scientific kernels.
- Transit benchmark uses a fixed cadence, a single injected planet, uniform noise and a finite period grid. The 12/12 recovery result is narrow and should not be generalized.
- `search` checks sorted input and array length but does not validate all NaN, uncertainty, alias, or duration failure modes. It delegates periodogram behavior to Astropy.
- The ADCS ARX implementation has no physical dynamics, PID gain synthesis, excitation generator, or independent hardware dataset. Reject any claim that it validates spacecraft attitude behavior.
- Eclipse energy is an ideal ledger with a constant orbit and load; it does not model battery efficiency/capacity, panel attitude, thermal effects, or orbital perturbations.
- Provenance identifies local source paths and records unavailable revision metadata. Imported files are attribution references and not silently represented as NEXVORA originals.
- Dependency audit initially identified vulnerable Next.js 14.2.25. The dependency is being moved to a patched release and CI lockfile builds must be rerun before release.

Release blockers: independent adversarial review, Python 3.11 CI run, documented dependency audit result after upgrade, convergence/failure tests, complete fixture inventory, and validated methods/results for manuscript claims.
