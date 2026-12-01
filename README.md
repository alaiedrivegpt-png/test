# Engineering infrastructure template

Extracted from source v1 commit f0de2cf7310b5e7470b030cf3984fa37c398f59c. This branch contains no original design data or results. Its Git ancestry retains the source history; export the current tree or use a shallow clone if history is unwanted.

## Adopt
Copy this tree into a new project. Read AGENTS.md and docs/METHODS.md. Set project requirements, tool policy and stage adapters in config/. Replace requirement.md with the approved baseline; freeze it explicitly with the command below. The supplied configuration intentionally has an unresolved requirement, so it cannot authorize release.

Python 3.12; core uses standard library only. Optional engineering tools are documented, not installed by default.
```sh
python -m venv .venv
python -m pip install -r requirements.txt
python scripts/run_ci.py --mode selftest
python scripts/package_project.py freeze-requirements
python scripts/run_ci.py --mode audit
python scripts/run_ci.py --mode full
python scripts/package_project.py manifest
python scripts/package_project.py verify
python scripts/package_project.py archive --output ../release.zip
```
Run manifest before final audit if the project requires a frozen artifact manifest; regenerate only in a new approved release. See docs/METHODS.md for adapter contract. Audit runs configured audit commands; full runs configured full commands. Neither can pass without mapped requirements. Codes 0 PASS, 1 FAIL, 2 BLOCKED, 3 ERROR. Selftest is never release approval. GitHub Actions runs selftest and uploads evidence from full and audit, even on failure. A starter project is expected to block release.

## Modules
Governance (AGENTS.md), requirements (requirement.md/config/project.json), tools (config/tools.json), tests (tests/), CI (scripts/run_ci.py), engineering adapters (docs/METHODS.md), evidence (infrastructure/core.py), reporting and iteration (infrastructure/reporting.py), packaging (scripts/package_project.py). Native CAD/FEM adapters must be implemented for the new design; no simulated PASS is provided.
