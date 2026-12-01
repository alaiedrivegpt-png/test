# Beam wall mount — v2 development correction package (not a release)

Baseline: `alaiedrivegpt-png/test`, `v1`, commit `f0de2cf7310b5e7470b030cf3984fa37c398f59c`.
The frozen requirements, original thresholds and original physical record remain unchanged. CA-02 (new retention rib concept) was excluded. The nominal rib shape, widths, positions, envelope and 0.30 mm envelope/core offset are retained; alternate whole plug sizes follow the same geometry. No independent rib adjustment, tapered redesign or added compliant mechanism was implemented.

## Iteration feedback
- Initial baseline screens fail CA-01, CA-03 and CA-04 when the new dimensional allowances are included.
- Iteration 1: 0.10 mm coupon increment, 28 candidates, 16 uncovered intervals. CA-01 and CA-04 pass; CA-03 fails.
- Iteration 2: 0.05 mm coupon increment, 44 candidates (30.75–32.90 mm envelope), zero uncovered intervals for symmetric catalogue profiles. Three corrective-action unit tests pass, including deliberately failing controls.
- Iteration 3: exact repository calculator: all 13 original analytical checks pass on six parameter combinations, 78 check executions; original 13 CI-control unit tests pass. Independent OCCT profile checks pass at catalogue minimum, nominal and maximum opening, including a positive old-core collision control. No full assembly, native FreeCAD rebuild or FEM convergence claim is made.

The candidate is `config/design_v2_candidate.json`. It is a nominal configuration for the existing native CAD generator: nominal plug core 31.55 mm, rib envelope 31.85 mm, plate 7.65 mm, reinforcement 6.15 mm, original assembly x positions, 44 parametric coupon sizes. For different actual tube lots, select a compatible size; do not simply use one universal smaller plug. The selector rejects sets of openings that cannot use a common plug. Corners, axial variation, misalignment, measurement uncertainty and printed part deviations require actual measurements. Assumed width uncertainty ±0.05 mm, measurement uncertainty ±0.02 mm and plate thickness ±0.10 mm have not been physically qualified. The 0.01 mm minimum geometric diametral rib overlap is a numerical screening margin only, not a pull-out force criterion. The washer gap increases and remains a physical/modeling limitation.

## Reproduction in a new branch
From a clean checkout of the exact v1 commit:
```
git switch -c v2-development
python /path/to/extracted/beam_v2_development/apply_v2.py .
python -m unittest discover -s tests -p test_corrective_actions.py -v
python scripts/run_analytical_regression.py
python scripts/verify_corrective_kernel.py
```
The installer leaves active `config/design.json` unchanged, captures the frozen v1 summary, adds development files and makes the fourth test module and at least 46 tests mandatory in the CI runner. Static manifest/report/CAD output still needs rebuilding; do not interpret the baseline results as v2. To activate the candidate, use a separate development branch, preserve original requirements, update the active config from the candidate, regenerate native CAD and all dependent artifacts using the project's documented FreeCAD/Gmsh/CalculiX toolchain. Confirm actual geometry, update outdated model descriptions (including FEM washer-gap and plate position statements), run full solver and convergence checks, regenerate source-bound reports/Google Doc receipt and package manifest. The exact v1 requirements and thresholds must not be weakened. Do not blindly refreeze stale results. Then execute:
```
python -m unittest discover -s tests -v
python scripts/run_ci.py --mode full
python scripts/check_v1_regression.py
```
The last gate verifies all 208 exact v1 PASS IDs, requires at least 46 successful unit tests and a new full CI run with matching provenance, and refuses stale/missing/failing results. It reports physical blockers separately. The candidate's full regression has NOT been proven.

## Outstanding blockers
The remote GitHub connector is read-only. A separate remote local `v2` branch was created but not pushed. The available remote Linux environment had missing NumPy/CadQuery/FreeCAD/Gmsh/CalculiX and insufficient space for a full native runtime. The Windows environment had a full system disk, checkout ownership issues and slow dependency downloads; the attempted isolated installation was stopped. A full unit attempt passed 16 tests but two modules could not import (30 original cases not executed). The independent kernel execution used CadQuery 2.8.0/OCP 7.9.3.1, not the pinned v1 runtime. No physical evidence was manufactured. The two unconditional physical BLOCKED statuses in the existing geometric checker have not been changed, because closure requires defined physical criteria and real evidence. The CA-05–CA-12 software redesign and native/report integration are not fully implemented; this package is specifically the three requested design-correction screens, candidate parameters, and regression gate.
