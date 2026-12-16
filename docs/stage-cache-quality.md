# Verified stage caching and candidate review

The optional reusable modules in this repository support local chart-engine adapters:

- `stage_cache.py`: content-addressed snapshots of explicitly named relative files and directories. Each entry records caller-supplied input identity plus SHA-256 hashes of output artifacts. Restore verifies every file, refuses conflicting destination files, and never treats a corrupt entry as a hit. Use a fresh revision for incompatible work. This is not a remote cache or automatic eviction service.
- `quality_policy.py`: derive per-difficulty review actions from independently measured Scorecard categories. Compare a candidate against its same-song, same-meter baseline; reject new flags, protected category regressions or no meaningful score gain. Native footing, chart timing, actual note bounds and playtesting remain separate gates.

## Adapter contract

Use a caller-defined key with exact recording UUID, source content hash, stage implementation, model/checkpoint, runtime and engine configuration fingerprints. Normalized audio, beat/downbeat evidence, accepted timing maps and conformed audio are separate stages or coherent bundles. Include the pack's phrase pool, presets, score references and generation settings when caching native candidates. An input change invalidates affected downstream stages. The caller is responsible for a complete key and meaningful output validation. Do not cache partial outputs as finished results or use a global BPM estimate as a beat grid.

Example:

```python
from pathlib import Path
from stage_cache import publish, restore
inputs = {"source_sha256": "verified source hash", "engine": "pinned version"}
# Execute under the recording lock, only after validating generated outputs.
publish(Path("cache"), inputs, Path("work"), ["timing.json", "maps"])
restore(Path("cache"), inputs, Path("other-work"))
```

Chorus-aware planning should align written chorus text to the official LRC **after** applying accepted audio conform maps. Only confident matches guide phrase boundaries and high-energy runs; no forced gaps or fabricated sections. Do not substitute alignment for actual beat validation. Candidate regeneration should keep baseline artifacts, change only the affected difficulty, preserve timing and hard gates, and independently remeasure the emitted SSC.

Keep queue status, private cloud handoff, playtest evidence and installation/release separate. Never expose an authenticated local downloader to the Internet or upload private music, credentials, personal presets, or catalog records. Keep reusable source and tests public only where authorized. Run `python3 tests/test_stage_cache_quality.py` for offline integrity and policy tests.

## Bounded actual-onset refinement

The optional onset_optimizer.py module accepts ordered grid rows and a boolean mask of detected actual hits on the gameplay audio timeline. It shifts individual or coordinated adjacent interior notes by at most one subdivision within their original measure, retaining note count, start/end, local maximum gap, stream-gap count and beat-coverage duration. The result is only a candidate: verify the real meter, regenerate native arrow patterns, measure full emitted SSC and reject any protected-category regression. Preserve the existing metronome fallback where real onset evidence is absent. Do not interpret a hit count as a final Scorecard or playtest result. Run python3 tests/test_onset_optimizer.py.
