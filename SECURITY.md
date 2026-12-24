# Security policy

## Supported releases

Security fixes are applied to the latest tagged release and the current `main` branch.

## Reporting

Please report suspected vulnerabilities privately to the repository owner through GitHub's private vulnerability reporting feature. Do not include exploit details in public issues. Include affected version, impact, and a minimal reproduction where possible.

## Runtime and data boundaries

The browser loads the pinned Pyodide runtime from jsDelivr and executes the copied Python engine modules locally in the browser. It does not transmit user-entered analysis data to a NEXVORA API. Do not load untrusted Python source or treat this educational prototype as a safety-critical system. Dependency audits run in CI.
