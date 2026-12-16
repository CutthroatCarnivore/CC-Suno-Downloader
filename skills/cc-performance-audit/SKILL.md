---
name: cc-performance-audit
description: Measure bottlenecks and rank actual chart work
---
# Measure bottlenecks and rank actual chart work

Use studio/cc_studio.py private audit and stage_metrics receipts. Separate fresh scan from cached data, cold from warm, and actual runtime from estimates. Rank measured queue weaknesses with production_tools.rank_audit; live Scorecard coverage counts are not fresh rescoring. Track cache misses, blocked jobs, storage, stream responsiveness and per-stage wall time. Use existing golden standard and independent Scorecard; no lowering thresholds or manipulating metrics.

## Guarded execution (2026-12-15)
Use metric_audit.py for stored metric review and timing summaries. Distinguish raw measured fractions, missing measurements, historical calibrated scores and fresh rescoring.

For repair or assembled candidate comparisons, freeze one read-only calibration snapshot with calibration_snapshot.py, measure both charts against it and verify its SHA-256 after use. Verify receipt SSC fingerprints and unchanged ancillary assets; historical reports must be labeled historical rather than fresh scoring. Keep repair attempts isolated and acquire the existing pack then exact UUID locks.

Use cache_qualification.py to check cold/warm receipt identity, explicit artifact membership, hashes and measured stage-only speedup. Warm qualification must forbid cold fallback and use a separate destination. Report native generation separately from timing, setup, staging and independent QC.
