# v2 publication status — development only

Published on December 1, 2026, from frozen v1 commit `f0de2cf7310b5e7470b030cf3984fa37c398f59c`.

This branch contains the existing development package, including all 17 original package files byte-for-byte, the frozen baseline CI summary and the CI runner integration from the installer. The historical permission limitation described in V2_DEVELOPMENT.md and the execution summary was resolved for publication.

The active config/design.json, delivered CAD/FEM artifacts, original requirements and physical evidence remain the v1 baseline. The proposed geometry is in config/design_v2_candidate.json and is not yet activated or qualified. The three new tests passed in the development run, and the 13 original CI-control tests and 78 analytical check executions passed. Full 208-check engineering regression, all 46 unit tests, native CAD rebuild and candidate FEM are not yet verified. CA-02 is excluded. Physical qualification is still blocked.

Do not interpret old results/ci_summary.json as a fresh v2 result, or the inherited static manifest as a valid v2 release manifest. See V2_DEVELOPMENT.md for rebuild steps. No acceptance threshold was changed.

## Consolidated corrective audit

See [V2_CORRECTIVE_AUDIT.md](V2_CORRECTIVE_AUDIT.md) for the later A01–A20 reconciliation, tested evidence validators, and outstanding native engineering work. The original publication status above is historical.
