# v2 consolidated corrective audit — development, not release

Parent commit: 0fde5849d6662b6fd8eb16f746f896c1987c96fe.
The active design, CAD, FEM, report and old CI summary remain the v1 baseline.
Candidate geometry is not activated. Frozen requirements and original numerical thresholds remain unchanged.
CA-02 (new rib concept) remains excluded as in the parent revision.

| Finding | Disposition |
| --- | --- |
| A01 | Candidate measured-to-fit sizing; not universal interchangeability. Actual fit and rebuilt CAD outstanding. |
| A02 | 44 candidate sizes cover symmetric flat openings under assumed tolerances; not 44 manufactured or qualified coupons. |
| A03 | Open: retained washer ID +0.36 mm versus configured +0.30 mm; obtain controlling vendor specification. |
| A04 | Candidate 7.65 mm flange with assumed +/-0.10 mm tolerance; actual process and structural verification open. |
| A05 | Open: axial wall/beam/fillet/engagement stack and feasible installation sequence. |
| A06 | Full-length insertion and retention observations and matching active coupon geometry now mandatory; physical evidence open. |
| A07 | Open: 120 mm anchor pitch cannot represent both transverse axes. Do not treat old interaction screen as qualification. |
| A08 | Open: internal bearing length not established by external load footprint. Validate contact distribution. |
| A09 | Open: complete EN 1992-4/ETA combined anchor verification, custom fixture/preload. |
| A10 | Open: material anisotropy, typical PETG strength, preload and print qualification. |
| A11 | Procurement surplus documented, not installed redundancy; seek verified smaller pack quotes. |
| A12 | Open: qualification coupon consumption needs inclusion in final procurement/qualification cost. |
| A13 | Open: engaged bilateral FEM restraints omit physical gaps and slip. |
| A14 | Open: coupled assembly/contact and actual load transfer not established. |
| A15 | Service displacement criterion now checked in physical proof records; complete assembly verification outstanding. |
| A16 | Conditional measured-lot fit and physical press-fit verdicts replace fixed BLOCKED constants; real evidence still absent. |
| A17 | Opening dimensions now compared to active core clearance and rib envelope; actual corner/full engagement evidence separate. |
| A18 | Proof plan, scope, case coverage, duration, residual, damage and service displacement validated; authenticity and plan adequacy require competent review. |
| A19 | Per-purchased-row identity, quantities, cost arithmetic, HTTPS links and evidence checks added to CI. Does not independently prove current vendor stock or validate vendor content. |
| A20 | Manifest checks shared by CI and packaging; unrelated MNIST notebook excluded from engineering archive without deleting unrelated repository content. Inherited manifest intentionally not refrozen. |

## Acceptance evidence schema (no synthetic evidence may be entered into the real record)

The original physical record remains unchanged. Records requesting PASS need operator, date, nonempty retained evidence files and SHA-256 of active config/design.json.
Selected coupon requires core_mm, rib_envelope_mm, and actual_end_fit (two records, each with minimum_core_clearance_mm, minimum_rib_overlap_mm, corners_and_full_engagement_checked).
Press-fit requires approved_plan (approved_by, max_insertion_force_N, min_retention_force_N), ends (two records, insertion_force_N, retention_force_N, full_engagement, damage).
Proof requires load_N >=30; approved_plan (approved_by, scope_reviewed, min_duration_s, max_residual_mm, required_cases); cases with id, proof_load_N, duration_s, residual_mm, service_load_N, service_displacement_mm, station_mm, direction, damage. A competent reviewer defines adequate coverage and approves the plan before physical tests. A case list alone does not prove coverage of every load direction.
The automated checks verify recorded values, not authenticity. Synthetic test fixtures are confined to temporary test directories.

## Remaining release work

Resolve A03/A05/A07-A10/A12/A13-A15, qualify actual fit/material/installation, and integrate candidate CAD/STL/FEM/report and Google Doc. The explicit corrective engineering gates remain BLOCKED pending this engineering implementation and review; they must be replaced with substantive acceptance logic and evidence when the work is complete, not disabled. Never refreeze inherited stale results as a v2 release. Rebuild the manifest and execute the full CI and strict v1 regression gate on current artifacts. A prior PASS that relied on an invalid model may need a justified new result; never silently force it green.

## Validation scope

Fresh source-level tests in a temporary Linux workspace, Python 3.9.25: 7 acceptance tests, 13 CI-control tests, 3 existing corrective tests; six candidate analytical configurations (13 checks each). Full CAD/FEM and 30 remaining original unit tests not executed in that workspace: system disk full, native dependencies unavailable. Candidate analytical checks exercise the inherited simplified formulas and are not proof of corrected contact/anchor models. See logs/v2_consolidated_audit.log and results/v2_analytical_regression.json.
