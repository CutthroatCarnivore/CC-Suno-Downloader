# CC Suno Downloader & Best Version Picker

A local, experimental toolkit for comparing alternate takes of your own Suno music, by CutthroatCarnivore. Paste a supported Suno collection URL, organize your authorized WAV/LRC/artwork exports, and compare recordings with actual audio measurements and chorus-by-chorus listening.

**Public beta (macOS + Brave).** Not affiliated with Suno or Suno Toolkit. This is source code, not a hosted service, a universal downloader, or an automatic substitute for musical judgment.

## Features

- Inspect public song, album, playlist and share URLs; organize exported WAV, timed LRC and original artwork by song ID.
- Optional integration with your separately installed Suno Toolkit v0.40.0 in Brave; uses the existing library and lyrics controls, not private authentication tokens. Only export content you own or have permission to download, using authorized functionality and respecting plan limits and terms.
- Technical Best Version Picker: estimated BPM, pulse consistency, low-band continuity, LUFS, true peak, and written-versus-timed lyric alignment.
- Chorus matching from section-labelled written lyrics and LRC; mix recurrence, chorus lift, beat correlation and a danceability heuristic.
- Optional Meta Audiobox Aesthetics chorus enjoyment/production estimates and full-track perceptual analysis.
- Optional HTDemucs first-chorus vocal separation and Whisper.cpp transcript diagnostics.
- Optional Agentic Loop MuQ style matching (bring your own compatible, authorized runtime and weights).
- Weighted Album Review with chorus playback, optional vocal-stem playback, evidence, manually entered listening scores, and a separate provisional automatic shortlist.
- Local JSON and Markdown reports. No automatic publication or playlist edits in this public release.

## Install

Requirements: macOS, Python 3.11+ (3.11 recommended), FFmpeg on PATH; Brave and separately installed Suno Toolkit for optional browser export. Install the prerequisites with your preferred package manager (e.g. Homebrew: `brew install python@3.11 ffmpeg`). Download this repository and run:

```sh
git clone https://github.com/CutthroatCarnivore/CC-Suno-Downloader.git
cd CC-Suno-Downloader
export CC_SUNO_DATA="$HOME/Music/CC Suno Downloads"
mkdir -p "$CC_SUNO_DATA"
python3 server.py --open
```

Open http://127.0.0.1:8768/ on the Mac. Keep the terminal running. The server binds to loopback only, with request-token checks; do not expose it to the internet. To use automated Toolkit export, set Brave's download location inside CC_SUNO_DATA, keep Brave signed in, enable the browser's Apple Events JavaScript setting only if you trust your local automation, and sync the matching playlist in Toolkit. macOS may request Automation permission. Public URL metadata and third-party UI selectors can change. If export fails, export via an authorized method instead and place files in the collection directory.

Manual workflow: Inspect URL, then use the reported title and Suno ID to name each bundle `Title [first8-of-ID].wav`, `.lrc`, and `.jpg` or `.png`. Verify bundle, then run Best Version Picker. For chorus matching, provide `written_lyric_references.json` in the collection folder as a mapping of full song IDs to original lyrics, including [Chorus] labels. Toolkit may populate these references when the matching library is visible. Use exact matching recordings and timestamps. Explicit version suffixes such as (Version 1) identify candidate alternates; composition evidence determines whether they can share a review group.

### Mashup-aware composition identity

A shared title is not sufficient to declare two recordings duplicates. The picker now compares known source-song ID sets (order-independent), declared remix/arrangement identities, written lyric similarity and style prompts. Different source combinations or substantial arrangement conflicts remain separate. Unknown or zero-filled source IDs are not treated as proof of a matching mashup. When source IDs are unavailable, closely matching written lyrics and style can suggest candidate alternates, but the grouping is provisional and flagged for review. Insufficient evidence keeps recordings separate. Tempo alone is not an identity test, and the tool does not establish musical identity by listening.

The picker compares genre labels before ranking alternate takes. Set `genre_id`, `genre`, or a list in `genres` for an explicit classification. Otherwise it looks for known phrases in the recording's style prompt or tags. Different genre sets and one-sided genre evidence keep versions separate, even with identical lyrics and source IDs. The identity report lists matched labels. This is a text heuristic. It can miss unfamiliar genres or include an incidental influence. Review the labels and override them by song ID when necessary.

Optional local metadata can be supplied in `version_identity_overrides.json` inside the collection folder, keyed by each full recording ID. Supported fields include `source_song_ids` (a list of real source recording UUIDs), `arrangement_id` or `remix_identity`, and `style_prompt`. Use the same arrangement identifier for genuine alternate takes and different identifiers for materially distinct arrangements. Existing exact-ID `Catalog/Tracks/<id>/meta.json` files under the configured data root are also read when present. Lyrics come from the written lyric references described above. Never invent source IDs.

The resulting `version_identity_report.json` records group membership and review flags. Re-run Best Version Picker to refresh older title-only reports. Review uncertain groups before removing memberships; the public tool does not edit Suno albums or playlists automatically.

Regression tests: `python3 tests/test_version_identity.py` and `python3 tests/smoke.py`.


Environment variables (set before launch):
- CC_SUNO_DATA: output directory (default ~/Music/CC Suno Downloads).
- CC_BRAVE_PREFERENCES: optional Brave profile Preferences path.
- CC_TOOLKIT_ARTIST_SUFFIX: optional exact artist suffix present in Toolkit ZIP entry names.
- CC_DEMUCS_PYTHON: optional Python executable for vocal separation.
- CC_AUDIO_MODELS: optional model directory with torch-home and whisper subdirectories.

## Optional audio models

**Chorus enjoyment and deep analysis:** run `./Setup\ Deep\ Analysis.command` to create the Python environment and download the Audiobox checkpoint from its original publisher. The model is approximately 396 MiB. Install only if you accept its terms. Use Chorus & Danceability Analysis, then AI Chorus Enjoyment. Model outputs are predicted enjoyment and production quality, not listener-test memorability.

**Vocal diagnostics:** install Demucs in a separate Python environment (e.g. `python3.11 -m venv DeepAnalysis/vocals-venv`; `DeepAnalysis/vocals-venv/bin/pip install demucs numpy`). Install whisper.cpp (e.g. `brew install whisper-cpp`) and obtain the official ggml-small.en.bin checkpoint from the whisper.cpp project's model distribution. Place it in `DeepAnalysis/models/whisper/`, or configure CC_AUDIO_MODELS. Demucs may obtain its own checkpoint on first use. CPU fallback is used for vocal separation; this can be slow. Only the first aligned chorus is currently separated. ASR text match and pitch periodicity do not establish vocal quality, emotional delivery, or singer identity.

**MuQ:** see [MuQ/README.md](MuQ/README.md). A compatible separately obtained Toolkit ranker and runtime are required. No model weights or extension source are included. The tested weights were marked noncommercial; confirm your rights before use. Optional MuseCritic adapters require an independently installed compatible GPU environment; not validated here.

## Scoring

Final weighted listening rubric: catchiness 25%, chorus/vocal delivery 25%, danceability 25%, production 10%, arrangement 10%, lyric accuracy 5%. The automated danceability and technical production measures cover 35% of this rubric. Other scores are entered through listening review, not invented. A separate auto-screen combines hook-related proxies (predicted enjoyment and recurrence), danceability, and production, normalized over 60 points; it is not a final quality score. Review both candidates before changing a release.

## Tested and limitations

The originating local workflow analyzed 34 versions and 102 aligned chorus sections; all 34 chorus enjoyment scans completed, and vocal separation/transcription succeeded on sampled takes. The public copy removes personal paths and third-party assets. Fresh-install compatibility across other systems, arbitrary Suno collection layouts, and the full vocal batch are not established. Windows/Linux browser automation is not supported in this beta. Report issues with redacted logs and never upload credentials or music you do not own.

Code license: MIT (original project code only). Third-party components and model weights retain their respective licenses. Audiobox: https://github.com/facebookresearch/audiobox-aesthetics ; Demucs: https://github.com/facebookresearch/demucs ; Whisper.cpp: https://github.com/ggml-org/whisper.cpp ; MuQ: https://github.com/tencent-ailab/MuQ .

## Agent-friendly charting workflow

The repository includes a portable JSON CLI and reusable [agent skill](skills/cc-suno-chart-assets/SKILL.md) for Claude Code, Codex, ChatGPT or another authorized local worker. Set `CC_SUNO_DATA` to your own storage directory before running commands. No personal catalog, credentials, private paths, model weights or recordings are included.

```sh
python3 agent_cli.py inspect "https://suno.com/s/YOUR_SHARE_CODE"
python3 agent_cli.py plan YOUR_EXACT_SONG_UUID
python3 agent_cli.py analyze YOUR_EXACT_SONG_UUID
python3 agent_cli.py analyze YOUR_EXACT_SONG_UUID --compute
python3 agent_cli.py collection-art "https://suno.com/album/YOUR_ALBUM_UUID" --fetch
```

- Asset planning recognizes `Catalog/Tracks/<uuid>/` (original.wav, original.mp3, lyrics.lrc, cover.jpeg, meta.json), `Downloads-work/<uuid>.<ext>` and `ChartAssets/<uuid>/` (the downloader's title + ID-suffix filenames). Metadata must identify the recording and provide verified duration; alternatively supply `--duration` with verified evidence. Full decoding and source provenance remain separate checks.
- The analysis cache under `ChartAssets/analysis-cache/` is keyed by exact UUID, audio SHA-256, analysis-code SHA-256, FFmpeg version and explicit target tempo. It is advisory for charting, not a final timing or quality gate.
- Collection artwork checks the current public cover URL, reuses matching catalog art and writes newly fetched art by content hash. Original files are not overwritten.
- Audio downloads remain in the existing local browser workflow; this CLI does not start downloads or claim to provide a hosted download API. Reuse existing assets, coordinate one export worker, verify quota changes, and respect authorization and plan restrictions. Use the website for WAV/LRC/track artwork, and appropriate authorized Toolkit controls for MP3 and enhanced LRC when offered.
- Install or copy the generic skill in your agent's configured skill directory, or reference it from your project instructions. Local charting workflows may supply their own authorized paths and job locks. Never expose the local server externally.

Test the new CLI without actual audio downloads: `python3 tests/test_agent_cli.py`.

## Resumable charting queue

Use [the portable chart queue](docs/charting-workflow.md) to prepare verified Suno rosters, check existing assets, reuse source analysis and resume interrupted jobs. An explicitly configured trusted local staging adapter can connect a chart engine and report QC results. The repository does not bundle the private CC chart engine or automatically install/publish music or charts. Test offline with `python3 tests/test_chart_queue.py`.

### Verified stage caches and candidate review

Reusable adapter modules: [stage cache and quality policy](docs/stage-cache-quality.md). Test with `python3 tests/test_stage_cache_quality.py`.

## Repair planning and workflow skills

Use candidate_planner.py for bounded difficulty repair planning, measured candidate selection and full-chart comparison. New reusable skills: [quality optimizer](skills/cc-chart-quality-optimizer/SKILL.md), [cache qualification](skills/cc-stage-cache-qualification/SKILL.md), and [workflow maintenance](skills/cc-workflow-maintenance/SKILL.md). Test offline with python3 tests/test_candidate_planner.py.


## Creative production skills

[Reference-aware album/track art, lyrics and Suno draft workflow](docs/creative-workflow.md). Includes a portable reference selector, verified local attachment bundles, and seven reusable skills. Private imagery and settings stay local.


## Master production toolkit

[Unified production workflow](docs/master-production.md): capability routing, creative review, evidence-based take ranking, media prep, release checks, audits, backup verification and 14 reusable workflow skills. Uses existing engines and authorized providers; no automatic publishing.


## Install reusable skills

[Skill installation and verification](docs/skill-installation.md): discover and install portable skills for Claude Code and Codex without overwriting any existing private skills. Use `python3 skill_install.py list` first.


## Guarded execution and worker handoff

[Execution safeguards and worker handoff](docs/execution-workflow.md): immutable job ledger, provider preflight checks, deterministic review workers, verified release bundles and stored-metric audits.


## Creative intelligence

[Music reference and visual style workflow](docs/creative-intelligence.md): reusable evidence-grounded Suno style libraries, playlist metadata ingestion, visual style families and ChatGPT artwork handoffs.

## Chrome / Brave artwork extension

[CC Suno Artwork Downloader](chrome-extension/suno-artwork-downloader/README.md) adds a one-click download arrow on detected Suno cover images. It is standalone and does not require the Python downloader or Suno Toolkit.
