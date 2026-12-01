# Engineering execution rules
1. Read requirement.md, config/project.json, config/tools.json, and latest results before changes.
2. Freeze approved requirements; changes require explicit approval and a new version. Preserve old releases and failed evidence.
3. Use authoritative versioned inputs; never silently change thresholds or edit output to pass.
4. Use only approved tools for project stages; substitutions require approval. Record real commands, versions, inputs and output hashes. Never fabricate execution, measurements, citations or visual review.
5. Map every requirement to independent checks. Test positive and deliberate-negative cases. Missing/skipped/stale/malformed evidence cannot pass.
6. Distinguish test-system functionality, computational validity, physical qualification and release. A zero subprocess exit is not engineering acceptance.
7. Recompute affected downstream artifacts after source changes. Audit raw evidence where possible, not just saved verdicts.
8. Physical evidence needs real operator, date, observations and files; human review remains necessary.
9. Preserve assumptions, limitations, units, sources, failures and corrective actions. Historical results are not current evidence.
10. Package frozen versions with a manifest; record logs separately. Do not claim hosted runs without actual execution evidence.
