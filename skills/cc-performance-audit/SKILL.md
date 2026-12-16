---
name: cc-performance-audit
description: Measure bottlenecks and rank actual chart work
---
# Measure bottlenecks and rank actual chart work

Use studio/cc_studio.py private audit and stage_metrics receipts. Separate fresh scan from cached data, cold from warm, and actual runtime from estimates. Rank measured queue weaknesses with production_tools.rank_audit; live Scorecard coverage counts are not fresh rescoring. Track cache misses, blocked jobs, storage, stream responsiveness and per-stage wall time. Use existing golden standard and independent Scorecard; no lowering thresholds or manipulating metrics.

## Guarded execution (2026-12-15)
Use metric_audit.py for stored metric review and timing summaries. Distinguish raw measured fractions, missing measurements, historical calibrated scores and fresh rescoring.
