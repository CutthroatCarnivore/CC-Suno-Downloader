---
name: cc-chart-quality-optimizer
description: Plan bounded per-difficulty chart improvements, choose independently measured candidates, and verify complete staged charts before release.
---

# Chart quality optimizer

Use the configured chart adapter, independent QC tool and actual gameplay audio. Read the current asset acquisition and chart staging instructions first. The public repository supplies candidate_planner.py, quality_policy.py and onset_optimizer.py; it does not bundle a proprietary chart engine.

1. Freeze the exact recording ID, source hashes, current emitted SSC, written meter, and independent baseline measurements. Never overwrite a live or baseline chart.
2. Call candidate_planner.plan(report, budget, attempted) to rank weak rhythm and arrow categories. Exclude unresolved sync/grid/flags from automatic repair. Use a bounded number of attempts and one local heavy worker; defer during gameplay or streaming.
3. Preserve musical timing and approved continuous stamina rules. For actual-onset problems, test constrained onset shifts or native rhythm replanning, with honest meter and adjacent-tier constraints. For freshness or variety, regenerate native arrow patterns on the original rhythm.
4. Retain candidates only when quality_policy.choose and native footing pass, no new flags or protected category regressions appear, and baseline is unchanged. Do not lower the score threshold or manipulate gold calibration.
5. Select the best measured candidate per difficulty using candidate_planner.select. If combining tiers, preserve the exact audio, timing headers, other tiers and artwork; independently remeasure the whole emitted SSC and call compare_full. Do not assume separately passing candidates are safe together.
6. Save receipts with source and SSC fingerprints, metrics, checks, elapsed time, and blocked reasons. A staged candidate is not an installed release. Require game/pad playtest and the user's release procedure before replacing any live pack.

Use immutable plan_checkpoint.py receipts for completed rhythm tiers with exact native input and prior-plan identity. Restore only verified content; independently validate all five emitted charts. Use audio_worker_probe.py for synthetic cross-runtime PCM qualification; never equate this with native cloud charting.

The synthetic native_pattern_probe.py validates actual fixed-seed upstream generated note rows and independently expressed footing. Compare the downloaded proof against a local run, then use --emit-fixture to reparse a synthetic SSC locally. Never equate this test with full-song production or measured difficulty ratings; keep the private rhythm planner, approved presets and real recordings out of public CI.

For one-song private worker preparation, use scoped_worker_manifest.py with an explicit minimal file list and verified hashes, then returned_chart_gate.py for structural candidate validation. A local manifest is not remote authorization, provisioning, transport, or execution evidence. Use only a verified authorized private destination; if provisioning is blocked, retain the prepared local handoff, do not bypass the restriction. Reconstruct staged SSC locally with approved audio/lyrics/art and independently measure it before any release.

Use search_identity.py to bind each rhythm checkpoint to the actual effective search settings, including ladder repair salt and weights, prior rows and budget. Cache keys must include meter-model content, ruler dependencies, native resources, runtime configuration and FFmpeg. Hold unfinished V4 snapshots for revision upgrade; do not silently resume a stale attempt. The V5 reduced-budget smoke verifies save/restore and retry isolation only.

For repair or assembled candidate comparisons, freeze one read-only calibration snapshot with calibration_snapshot.py, measure both charts against it and verify its SHA-256 after use. Verify receipt SSC fingerprints and unchanged ancillary assets; historical reports must be labeled historical rather than fresh scoring. Keep repair attempts isolated and acquire the existing pack then exact UUID locks.

Keep derived checkpoint bookkeeping out of search fingerprints. On a cache publication hold, preserve the candidate and validate a staged copy independently. Do not mark a held cache entry verified or silently migrate old checkpoints.

Use cache_qualification.py to check cold/warm receipt identity, explicit artifact membership, hashes and measured stage-only speedup. Warm qualification must forbid cold fallback and use a separate destination. Report native generation separately from timing, setup, staging and independent QC.

Use catalog_repair_priority.py to review stored Scorecard deficits for standard Medium/Hard/Challenge tiers; resolve exact recording origin before staging. Timing/grid or flagged charts require specific diagnosis, not blind arrow optimization. For isolated local repairs only, a current explicit owner-idle confirmation may permit the private optimizer --owner-confirmed-idle option; keep pack/UUID locks and independent calibration/QC. Never treat it as permanent or live-install approval.

Use calibration_batch.py create/verify to pin one explicit frozen calibration batch for isolated comparisons. Private targeted repairs accept --calibration-batch. Reuse identical reference bytes for baseline/candidate; no claim of latest calibration on reuse. Never publish the private DB or trust incomplete receipts.

For isolated rhythm repairs, opt-in --rhythm-trials 1–3 screens deterministic proposals for onset-share improvement, tap-gap and coverage preservation. It does not replace fresh Scorecard measurements or native footing; preserve baseline if no proposal passes. Legacy defaults unchanged.

Optional --window-onset with onset mode uses coordinated bounded baseline-preserving windows (window_onset_search.py). Treat its tap metrics as proxies only; retain existing meter, footing, independent quality and gap/coverage gates. Do not install automatically.
