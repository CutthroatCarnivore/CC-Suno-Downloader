---
name: cc-workflow-maintenance
description: Improve a shared agent production workflow with versioned skills, regression tests, evidence-based performance review, safe GitHub publication and release communication.
---

# Continuous production maintenance

Before each change, identify the real bottleneck from stage timing, cache misses, quality receipts or user feedback. Prefer small bounded changes over duplicate engines. Define a measurable success criterion and preserve rollback artifacts.

- Keep one canonical skill per capability. Agent-specific copies should resolve to the same source or be verified by hash. Update the relevant skill, index, changelog, tests and handoff in the same change; newly opened sessions should reload the canonical instructions.
- Test cold and warm processing separately, including cache invalidation and corruption, missing assets, worker locks, interruption, honest metrics and no live overwrite. Never claim a stage is qualified merely because it compiles.
- Run the complete offline test suite before publishing. Inspect the staged Git diff for private paths, credentials, recordings, catalog data and local configuration. Publish only portable code, docs and tests. Do not include private job receipts or personal presets.
- Announce a verified public commit only after checking the push. Mention measured results and remaining limits; distinguish a development update from a downloadable game or chart-pack release. Use only the owner's authorized channel and integration, no mass mentions, never expose webhook URLs, and record the delivery result without credentials. Do not overwrite an unrelated pinned release announcement.
- For ongoing improvement, review blocked jobs, slow stages, cache misses and measured chart weaknesses; choose the highest-value next bounded experiment. Do not invent throughput numbers, claim automatic cloud processing or install a candidate without all existing release gates.

Use skill_install.py list/check/install for public skill discovery and conflict-safe installation. Never replace a customized private skill with a portable one; verify canonical links and reload active sessions.

## Guarded execution (2026-12-15)
Run all regression tests and synthetic cloud worker proof; record exact results and unresolved runtime qualification. Maintain the canonical local skills and public portable docs in the same change.
