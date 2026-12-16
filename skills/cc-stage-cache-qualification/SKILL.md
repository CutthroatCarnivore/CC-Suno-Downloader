---
name: cc-stage-cache-qualification
description: Build complete cache identities, test cold and warm restoration, and prove artifact integrity for local or cloud charting workers.
---

# Stage cache qualification

Use stage_cache.py with exact recording UUID, source content SHA-256, tool/model/runtime versions, recipe, effective configurations and context dependencies. Store coherent bundles, especially conformed audio with every accepted timing map. Native chart candidates also depend on effective presets, reference patterns, other staged charts and pack phrase pools.

1. Validate actual outputs before publishing an immutable cache entry under the recording lock. Reject partial output or changed input fingerprints.
2. Cold-test an isolated job; record wall time, per-stage timings and actual emitted chart quality. A cache miss must not reuse unproven intermediates.
3. Warm-test the same inputs in a separate empty workspace. Verify each artifact SHA-256, and confirm the runner skipped computation. Change one relevant dependency and confirm a miss; corrupt a fixture and confirm rejection.
4. Record which cache stage is verified and which remains experimental. A cache hit never substitutes for independent emitted SSC checks, exact LRC timing or playtest.
5. Cloud portability is a separate qualification: use pinned compatible runtimes, explicit authorized input scope and private transfer. Never ship credentials or the entire personal catalog. Verify outputs on the local installation before release.

Use immutable plan_checkpoint.py receipts for completed rhythm tiers with exact native input and prior-plan identity. Restore only verified content; independently validate all five emitted charts. Use audio_worker_probe.py for synthetic cross-runtime PCM qualification; never equate this with native cloud charting.

Use chart-runtime.yml and beat_worker_probe.py to qualify synthetic Beat This inference and upstream GrooveAuthor runtime on Linux. Verify downloaded proof locally. Matching detected beats/downbeats are parity, not ground-truth accuracy; pad/graph loading and simfile parsing are not native pattern generation. Do not transfer owner audio, presets or private engine source to public CI.

The synthetic native_pattern_probe.py validates actual fixed-seed upstream generated note rows and independently expressed footing. Compare the downloaded proof against a local run, then use --emit-fixture to reparse a synthetic SSC locally. Never equate this test with full-song production or measured difficulty ratings; keep the private rhythm planner, approved presets and real recordings out of public CI.

For one-song private worker preparation, use scoped_worker_manifest.py with an explicit minimal file list and verified hashes, then returned_chart_gate.py for structural candidate validation. A local manifest is not remote authorization, provisioning, transport, or execution evidence. Use only a verified authorized private destination; if provisioning is blocked, retain the prepared local handoff, do not bypass the restriction. Reconstruct staged SSC locally with approved audio/lyrics/art and independently measure it before any release.

Use search_identity.py to bind each rhythm checkpoint to the actual effective search settings, including ladder repair salt and weights, prior rows and budget. Cache keys must include meter-model content, ruler dependencies, native resources, runtime configuration and FFmpeg. Hold unfinished V4 snapshots for revision upgrade; do not silently resume a stale attempt. The V5 reduced-budget smoke verifies save/restore and retry isolation only.

For repair or assembled candidate comparisons, freeze one read-only calibration snapshot with calibration_snapshot.py, measure both charts against it and verify its SHA-256 after use. Verify receipt SSC fingerprints and unchanged ancillary assets; historical reports must be labeled historical rather than fresh scoring. Keep repair attempts isolated and acquire the existing pack then exact UUID locks.

Keep derived checkpoint bookkeeping out of search fingerprints. On a cache publication hold, preserve the candidate and validate a staged copy independently. Do not mark a held cache entry verified or silently migrate old checkpoints.

Use cache_qualification.py to check cold/warm receipt identity, explicit artifact membership, hashes and measured stage-only speedup. Warm qualification must forbid cold fallback and use a separate destination. Report native generation separately from timing, setup, staging and independent QC.
