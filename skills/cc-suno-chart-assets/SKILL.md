---
name: cc-suno-chart-assets
description: Inspect authorized Suno recordings and collections, reuse exact-ID WAV/MP3/LRC/art, cache audio-analysis hints, and prepare charting handoffs using CC Suno Downloader.
---

# CC Suno chart assets

Use the local CC Suno Downloader checkout, with CC_SUNO_DATA set to an authorized storage directory. The website is local to the Mac, not an Internet-hosted download service. Never share browser credentials, request tokens, unpublished audio or private catalog data. Use only content you own or are permitted to download, and respect service terms and quotas.

1. Inspect the song, album or playlist URL with `python3 agent_cli.py inspect URL`. Verify the roster, owner, order, total and exact UUIDs separately if needed; page parsing may be incomplete. Preserve explicitly approved versions and distinct remixes/mashups.
2. Run `python3 agent_cli.py plan UUID` for each approved recording. Use `--duration SECONDS` only with verified source-duration evidence when metadata is unavailable. Reuse WAV, MP3, official LRC and track artwork from the exact-ID catalog or staging paths. Do not infer identity from title alone.
3. For missing assets, use the existing local website or authorized Suno Toolkit controls in Brave. The website exports WAV, standard LRC and track art; MP3 and enhanced LRC use the appropriate Toolkit controls when available. Verify usage before/after new audio exports and stop on unexpected quota changes. Serialize browser operations across agents using your local job lock; do not use concurrent export sessions. Never bypass limits or use unapproved paid downloads. The public agent CLI deliberately does not start browser audio exports.
4. Run `python3 agent_cli.py collection-art URL` to inspect current album/playlist cover; add `--fetch` if needed. Follow your artwork approval policy. Do not overwrite original files.
5. Run `python3 agent_cli.py analyze UUID` to inspect cache state; add `--compute` on a miss when appropriate. The cache is keyed by source hash, analysis implementation, FFmpeg version and target BPM. Results are source-audio hints, not final beat grids, offsets, sections or musical judgments. Reuse reports across agents; only compare alternate recordings when selection is requested.
6. Fully verify source and duration, retain official timed lyrics, use your charting engine's actual audio timing, retime lyrics through its conform map, validate the charts and record exact IDs, source hashes, paths and exceptions. No automatic publication, deletion or chart installation.

For local export automation, a worker with authorized Mac access may use the installed downloader's own helpers. Otherwise route only the missing assets to that worker. Do not expose the loopback site or attempt to bypass a missing authenticated session.

## Ongoing workflow maintenance

Read docs/charting-workflow.md and docs/stage-cache-quality.md. Use complete content-addressed stage keys and independently validate each candidate. Whenever changing the workflow, update its canonical shared skill, documentation, regression tests and change log together; verify every agent points to the current skill. Keep private installations, source audio, credentials and configuration out of the public repo. State which stages are implemented versus tested.

For targeted musical-follow refinement, onset_optimizer.py can propose within-measure step shifts from actual gameplay audio hits while retaining flow constraints. It is not a native chart generator or independent QC. Validate the meter and full emitted chart with your charting adapter; keep the baseline on any failed gate.
