# Charting workflow: portable queue

The downloader now provides a resumable exact-ID queue. This is a portable orchestration layer, **not** a standalone chart generator. The full CC chart engine and its personal installation paths are not bundled. Run only with authorized exports and an explicitly configured local staging adapter.

## Commands

Set CC_SUNO_DATA to your authorized data directory. Verify the collection's live track count and order independently before preparing it:

```sh
python3 chart_queue.py prepare "https://suno.com/album/YOUR_ALBUM_UUID" --expected-count 12
python3 chart_queue.py run JOB_PATH
python3 chart_queue.py status JOB_PATH
python3 chart_queue.py run JOB_PATH --compute --limit 1
```

For a single song no count is needed. For selected recordings pass the approved ordered list using --ids UUID1 UUID2. The command prints the job path. Reuse it for subsequent runs. Jobs live beneath ChartAssets/queue in CC_SUNO_DATA. Missing assets remain pending until authorized acquisition is completed. Use agent_cli.py and the local website to acquire/check assets; the queue never initiates an audio download. Use --compute only when local processing is appropriate.

## Optional trusted local chart adapter

`python3 chart_queue.py run JOB_PATH --adapter /path/to/local/staging-adapter`

The executable receives a single JSON request file path as its argument. The schema includes schema=1, id, assets, fingerprint, analysis, and stage_directory. It must validate actual audio and chart timing independently, stage only inside stage_directory, and write a QC report there. Stdout must be one JSON object with id, status (staged_review or staged_verified), and report (the report's path). The queue fingerprints sources and adapter code and checks the report digest before skipping completed items. This does not independently verify adapter claims or every staged artifact; adapter owners must implement those checks. Do not configure an executable you do not trust. The queue invokes it without a shell; it is not a sandbox or network service.

Keep chart-engine presets, timing maps, official LRC transformations, footing checks, per-difficulty ratings, and quality gates inside the adapter. Separate installation/publication from staging. No live chart edits, automatic public release, credentials, private catalog or personal paths are supplied. Local queue locks coordinate this CLI's workers on POSIX; integrate with your existing library-wide locks before using a second worker system. The adapter should defer expensive work while playing or streaming.

## Next enhancements

- Prove a cold source-to-five-chart build with measured stage timings and a second exact-ID resume.
- Add content-addressed per-stage cache for normalized audio, beat/downbeat inference, conform map and chart artifacts, with engine/config/model hashes and full integrity checks.
- Use official timed lyrics and audio section/energy maps for stamina phrasing. Keep independent sync lock and avoid treating global BPM/danceability proxies as final chart timing.
- Independently score emitted SSC files; target low categories with bounded retries, keep the best verified candidate, and avoid regressions in already-good categories.
- Add a local queue dashboard and manifest integration, safe atomic pack installer/rollback, and game/pad validation before release.
- Benchmark actual charts per hour, repeated downloads avoided, cache reuse, stream responsiveness and score distribution rather than promise unmeasured speedups.
