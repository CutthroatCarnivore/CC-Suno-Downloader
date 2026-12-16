# Creative intelligence: music references and visual styles

## Music reference workflow

Use cc-universal-music-style-analyzer with a Spotify, YouTube, Suno, Apple Music, SoundCloud, Bandcamp, Tidal, other authorized service URL or local audio. Resolve exact identity and collection membership using available official interfaces or authorized exports. Do not download protected streams or bypass platform restrictions. A URL alone is not an audio analysis. Record evidence per observation; mark inaccessible audio and missing members. Do not copy lyrics, melodies or identifiable singer voices from references. Describe production characteristics and create original music.

music_style_library.py accepts a JSON record or array of records: url, title, evidence (source and method), observations (genre, rhythm, instrumentation, vocals, arrangement, production, mood, optional measured bpm/key), exclude (array). It creates draft presets using a separately supplied private profile, deduplicates canonical known-service identifiers, and maintains versioned JSON plus MASTER_STYLE_LIBRARY.md. It is a compiler for reviewed analysis, not an audio classifier or a streaming API. Unknown services can supply authorized observations. For playlists, use cluster summaries and representative drafts, clearly identify coverage, and synthesize a new reviewed prompt when reliable evidence supports a common sound. Avoid silently truncating long prompts or contradicting the voice configuration.

```sh
python3 music_style_library.py --input examples/creative/music-reference.example.json --profile examples/creative/profile.json --library /path/to/private-library
python3 cached_suno_style.py --catalog /path/to/catalog --url https://suno.com/song/RECORDING_UUID --profile /path/to/private-profile.json --library /path/to/private-library
```

cached_suno_style.py uses exact-ID cached Suno records and collection rosters. It distinguishes original requested production tags from actual audio measurements, writes collection JSON and Markdown grouped by cached genre, and records missing coverage. Refresh roster before treating it as current. A source prompt is not a guarantee of the generated sound.

## Visual style library

Visual definitions are generic reusable instructions, with a private hash-to-style index for the owner's reviewed image references. examples/creative/visual-styles.example.json includes 22 visual families and an empty hash mapping. Populate the mapping only after inspecting owned or approved references. Keep identities, hashes and personal art private. Reuse exact hashes; new image bytes require review. Separate identity from style, material effects from composition, and current character rules from older designs.

visual_style_plan.py produces a ChatGPT image-generation handoff for a registered exact Suno song, album or album-backed playlist. It verifies reference hashes, resolves album context, and selects a style-specific reference. Use explicit style choice and foil flag to customize. An unresolved playlist, short link or missing roster must first be resolved by the existing authorized catalog tools. Use the available current image-generation interface to attach actual reference images and invoke image generation when the user asks for art. A generated JSON plan does not perform provider attachment or image generation. Inspect actual result and save only approved art; never claim execution without a provider result. For an arbitrary playlist, inspect its roster and obtain an approved collection reference and brief before proceeding. Do not assume it is an album.

```sh
python3 visual_style_plan.py --registry /path/to/private-registry.json --styles /path/to/private-styles.json --root /path/to/private-assets --source https://suno.com/song/RECORDING_UUID --out handoff.json
```

Use the existing creative_bundle.py and art quality review for verified local reference bundles. This toolkit does not install into ChatGPT automatically or enable new provider capabilities. Review actual available tools each session. Public tests use synthetic examples.

Optional --catalog supplies exact cached titles, genre/production tags and hashed local lyric references for the artwork brief. Do not infer lyrics from the title or claim audio analysis from metadata. Refresh live identity/membership before attaching a cover.

## Authorized external references and local audio measurements

reference_identity.py normalizes Spotify and YouTube song/playlist URLs. Its optional --display mode uses the official oEmbed endpoints for supported single items; display metadata is transient and not an input to prompt generation. Spotify developer terms restrict AI ingestion of Spotify content; YouTube API policies restrict audio extraction and aggregation. Use independently supplied musical observations or authorized local audio, not service-ripped audio or platform API content. Do not use this toolkit as a workaround for platform terms. Full playlist API retrieval is not implemented.

- Spotify policy: https://developer.spotify.com/policy
- Spotify oEmbed: https://developer.spotify.com/documentation/embeds/reference/oembed
- YouTube policy: https://developers.google.com/youtube/terms/developer-policies

local_audio_style.py measures an authorized local file with FFmpeg and NumPy (bounded to 300 seconds). Reports contain tempo-recurrence candidates, approximate mixed-audio key candidates, spectral centroid, low-band energy and eight-second RMS windows, bound to a source hash. These are not ground-truth tempo, instrumentation, genre, vocal identity, or structural section labels. Review octave ambiguity and harmonic uncertainty. Do not insert an unreviewed candidate as an exact BPM/key.

style_condense.py preserves complete clauses rather than silently truncating text. Store full original prompt, omitted clauses and explicit review-required status. The Markdown library renders that evidence alongside the draft. Existing voice/exclusion conflicts must remain blocked.

## Full local playlist analysis

Use local_playlist_audio.py for an entire authorized local collection rather than running individual analyses manually. Provide a local M3U/M3U8 playlist or a JSON roster of title and tracks (each track has id, title, file relative to a selected local root). No remote media URLs, symlinks, path traversal, or automatic audio acquisition are allowed. The tool reuses SHA-256 and analyzer/runtime-bound measurement receipts, deduplicates exact roster IDs, reports missing files, and creates JSON plus PLAYLIST_AUDIO_REPORT.md. Existing reviewed style observations and representative Suno presets can be paired with these measured features; do not infer genre or instrumentation solely from signal statistics.

Install NumPy and FFmpeg in the intended runtime. Optional librosa_reference_check.py uses the ISC-licensed librosa package as a separate beat estimator for a local audio file; its output requires musical interpretation and does not automatically override BPM.

Recommended open-source integrations: https://github.com/watsonbox/exportify (Spotify playlist backup/identity organization only), https://github.com/librosa/librosa (audio analysis), https://github.com/MTG/essentia and https://github.com/robertolupi/deep-cuts (review code and individual model licenses before installing or redistributing). https://github.com/rtfirst/music-analyzer is a candidate agent skill; inspect its implementation before installing. MusicBrainz core recording identities are CC0, but community genre tags are supplementary noncommercial-licensed data and commercial API use requires appropriate terms. No MusicBrainz ingestion is enabled here. Do not bypass streaming platform restrictions via third-party downloaders.

Example:

```sh
python3 local_playlist_audio.py --root /path/to/authorized/audio --m3u /path/to/local/playlist.m3u --out /path/to/private/report
python3 librosa_reference_check.py /path/to/authorized/song.wav --out /path/to/private/check.json
```

A complete 48-recording owner-local batch was verified: 7,019.16 seconds of measured audio, all 48 produced tempo/key candidates, none truncated. Cold measurement 24.990 s; warm cache run 2.063 s. This is local batch analysis, not remote streaming access, exact key/tempo certification, or a universal semantic classifier. Only code and synthetic fixtures are published.

## Detailed open-source audio features

The MIT-licensed rtfirst/music-analyzer feature extractor is included under vendor/music_analyzer_features with its original copyright, license and pinned upstream commit/hash manifest. Only its local signal-feature module is incorporated; no transcription model, remote analysis, or automatic genre/instrument classifier is bundled. Install NumPy, FFmpeg and librosa 0.11.0 in the intended environment. music_feature_reference.py analyzes a bounded center excerpt, producing BPM/key candidates, chroma, spectral statistics, MFCCs, onset density and energy trends. Upstream confidence values are heuristic scores, not calibrated probabilities. The reported dynamic_range_db is peak-to-mean RMS ratio, not full-recording mastering dynamic range.

detailed_playlist_features.py supports an explicit authorized local roster and cached source/runtime/segment-policy fingerprints. feature_evidence.py attaches detailed receipts to previously measured presets only when audio hashes match; preserve style, voice settings and exclusions. Review differences between full-file and excerpt estimates, particularly half/double-time ambiguity. Never infer a specific instrument or mood solely from MFCCs, chroma or energy. Use reviewed original production observations and separate mixed playlists into compatible directions; record target BPM separately from measured estimates.

Verified local batch: 48 distinct authorized recordings, 30-second center samples, 27.171 seconds cold and 0.676 seconds warm, all 48 cache hits. Detailed receipts and prior full-file evidence were linked to all 48 existing presets. Three separate playlist draft directions were prepared from the original production prompts and measurements; these are creative targets, not classifier output.

Deep Cuts (AGPLv3) is a candidate separate local application, not bundled here. Its Essentia model licenses restrict commercial use; do not enable them in a commercial workflow without appropriate permissions. LAION CLAP and Qwen2-Audio are promising semantic-model candidates; verify exact model license and performance before installing. No semantic neural model was installed or qualified by this integration.

## Pinned open-source detailed and semantic local analysis

The MIT-licensed audio feature module from https://github.com/rtfirst/music-analyzer is vendored unchanged with its license and upstream commit/hash manifest. music_feature_reference.py verifies the pinned source and uses existing librosa to measure a bounded center excerpt. detailed_playlist_features.py runs an explicitly authorized local roster with source-, wrapper-, and runtime-bound caching. Results are estimates, not ground-truth tempo/key or instrument recognition. feature_evidence.py attaches exact-hash receipts without changing existing production instructions.

Optional clap_semantic.mjs runs the Xenova/clap-htsat-unfused quantized ONNX conversion of the Apache-2.0 LAION CLAP model. The conversion model card links upstream but does not separately declare a license; retain provenance and review rights before redistribution. No weights are bundled. Use a separate runtime with Node and @huggingface/transformers 3.7.2, the explicit pinned model revision c28f2883575e590e04d3146ff0713c2448d691ba, and a model-receipt.json listing verified SHA-256 of config.json, preprocessor_config.json, tokenizer.json, tokenizer_config.json, special_tokens_map.json, merges.txt, vocab.json, README.md and onnx/model_quantized.onnx. Place files under models/Xenova/clap-htsat-unfused relative to the script. The quantized model has SHA-256 3f559313ec268518193101007fc0569ee4b2cfac03e369091c50adb4795f5c5d. Model retrieval is separate from inference; inference disables remote models and only decodes explicitly scoped local audio. Install runtime dependencies only after reviewing them; no remote audio uploads or automatic streaming acquisition.

The classifier examines three 10-second windows per track and compares a fixed label vocabulary. Top-ranked labels are relative model hypotheses, not calibrated confidence or proven instrument/genre/vocal presence. Cache identity includes audio hash, model receipt, wrapper, runtime and labels. semantic_playlist_review.py combines exact-hash matched model receipts with independently authorized existing production observations, keeps genre groups separate, preserves the private voice settings, and writes review-required Suno proposals. Never turn model suggestions into automatic voice overrides, verified music facts, or paid generation. Preserve disagreements and original source prompts. Actual full local collection tests completed 48/48 detailed and semantic rows; no private audio or model weights published.

Deep Cuts is AGPL-3.0 and includes separately licensed noncommercial Essentia classifier weights; do not install these for commercial production absent appropriate rights. Qwen2-Audio is a larger optional candidate, not installed here. See https://github.com/robertolupi/deep-cuts and https://huggingface.co/laion/clap-htsat-unfused.

## YouTube Data API v3 metadata and independent prompt bridge

youtube_metadata.py uses official videos.list, playlists.list, and playlistItems.list. It supports public video and playlist URLs, paginates up to a caller-specified bound, retains duplicate playlist positions, batches up to 50 distinct video IDs, exposes missing entries and marks incomplete results. Duration is the original ISO 8601 contentDetails.duration field. Timestamp lines are copied from the description, not inferred song structure. The API key comes from YOUTUBE_API_KEY or YOUTUBE_DATA_API_KEY in the process environment; never commit it. HTTP failures are sanitized, requests are spaced by at least 6.1 seconds within one process, and responses are transient display output, not stored automatically.

```sh
python3 youtube_metadata.py 'https://www.youtube.com/playlist?list=PLAYLIST_ID' --max-items 500
```

YouTube's developer policies III.E.4 restrict derived data and require refresh/deletion of stored API metadata within 30 days. The separate additional analytics policies require acceptance for approved uses. Do not automatically feed API data into the Suno prompt converter or persist it in the style library without appropriate permission. The reference display is not itself permission to derive prompts. See https://developers.google.com/youtube/terms/developer-policies and https://developers.google.com/youtube/terms/derived-metrics-policy.

metadata_prompt_bridge.py accepts owner-source metadata, independently licensed metadata, independently supplied musical observations or authorized audio analysis. It validates provenance and passes musical fields to the existing Suno compiler and private advanced settings. It accepts a JSON object or array, maintains revisions, and does not infer genre, tempo or instrumentation from titles alone. Use exact external URLs as reference identity; observations must be independently authorized for this use, not copied from restricted API responses. This is a separate prompt-input path, not an override of a platform's permissions.

```sh
python3 metadata_prompt_bridge.py --input examples/creative/independent-metadata.example.json --profile /path/to/private-profile.json --library /path/to/private-library
```

Offline fixtures verify multi-page playlists, duplicate and missing IDs, timestamp lines, duration, truncation and revision idempotence. No live authenticated Data API qualification until a user configures a valid key.

## Unified knowledge and review orchestration

production_knowledge.py index builds a read-only private exact-recording-ID snapshot from the existing creative registry, style library, catalog and isolated chart queue receipts. It includes source hashes, local asset existence, evidence fields and coverage counts. Active Scorecard counts are reported separately, not guessed from song titles. An index is not a live catalog scan or an independent chart rescore. Use plan with an exact ID, requested goals (style/art/chart/release/review), and --busy when streaming or playing. Plans are review-only dependency descriptions: no dispatch, approval, paid generation or live installation. Recheck source hashes, resource use and actual prerequisites before executing.

production_feedback.py records explicitly observed owner feedback against a hashed local artifact and canonical recording ID. Stable event IDs prevent duplicate or conflicting journal entries. Playtest review is grouped by exact artifact revision and uses the existing feedback planner. No synthetic approval should enter the real journal; no model training or automatic repair is performed. Review current artifact identity before applying feedback.

Private snapshots and feedback journals must not be committed. Use the existing job ledger and pack/UUID locks for actual approved execution. Heavy work must defer while the local game/stream is active unless a separately qualified private worker is available.

## Local credential setup and resource review

For a user who already generated a YouTube API key, the toolkit accepts either the environment variable or an explicit locally configured owner-only credential file. It does not read Apple Passwords automatically. The local credential is plaintext protected by filesystem permissions (not a Keychain integration); use a trusted terminal, keep it outside all repositories and shared workspaces, and prefer a managed secret store where available. Do not paste real keys into chat, command arguments, logs or public files. Run:

```sh
python3 youtube_credential.py configure
python3 youtube_credential.py status
python3 youtube_metadata.py 'https://www.youtube.com/watch?v=VIDEO_ID'
```

The configure command uses hidden terminal entry; replacement must be intentional. A configured status does not certify API authentication or permission to derive prompts from API data.

resource_guardian.py checks protected process presence. Open OBS/ITGmania alone does not establish active streaming. Use --owner-confirmed-idle only with explicit current-session confirmation; still limit local concurrency and check capacity. This is a review signal, not an automatic dispatch permission. Do not terminate applications. Private worker provisioning requires separate authorized access.

## Stored chart repair priorities

catalog_repair_priority.py ranks existing read-only Scorecard rescore rows by aggregate deficit per exact pack/song pair. The default threshold is 80, limited to Medium, Hard and Challenge. It distinguishes timing/grid review, other flagged-chart review, and isolated-candidate review. Chart keys and pack/song identities are not Suno IDs: verify the exact recording origin and stage independently before any repair. No files are rewritten, and no jobs are dispatched. The report is bound to its source SHA-256. A low score alone is not grounds to modify a chart.

A local authenticated YouTube Data API check also completed against a public developer playlist: all 75 reported entries were retrieved over multiple pages, zero missing. This verifies live public playlist metadata retrieval, not musical analysis or permission to derive prompts from API responses. Private playlists require appropriate OAuth authorization.

## Explicit reusable calibration batches

calibration_batch.py creates a private frozen SQLite copy in an explicitly chosen new directory. It validates database integrity and records the exact SHA-256. Use verify before reusing a batch for multiple isolated baseline/candidate comparisons. Reuse is intentionally explicit: an older frozen batch is not a fresh snapshot of the current live Scorecard. Reject writable, changed or incomplete artifacts. Use a private local temporary directory when the external drive is the bottleneck, and keep private calibration data out of GitHub. The backup has a cooperative progress deadline; callers must enforce a separate process timeout for blocked I/O. Do not run parallel comparisons until resource and lock qualification passes.

### Chart origin review before repair
Run catalog_origin_review.py against the existing catalog_repair_priority report and configured local active pack and catalog roots. This reads one unambiguous simfile header per group, fingerprints the file, and matches canonical explicit Suno origin to cached catalog metadata. Missing, unsupported or conflicting origins and ambiguous simfiles remain review-only. Local asset presence is not content validation. Stored scores must still be freshly measured and source assets verified before isolated staging. Never merge title-matched remixes or silently change active packs. No private report is to be published.

## Scoped Scorecard evaluation session (qualification)

scorecard_session.py loads only active latest gold calibration rows and the exact target CC pack from a verified frozen calibration batch. It retains the original scorer and its reference pools. Fully independently measured non-gold candidate charts are scored using a per-call identity overlay; old and new same-song patterns are excluded by the original scorer. No candidate mutations are accumulated across calls. Sessions are single-threaded, pack-bound, and require fresh source measurement outside the session. They do not replace audio/timing/footing verification, installation approval, or full rescan. Requalify exact parity with the full legacy store-and-score path after Scorecard changes and before deployment.

### Qualified local scratch and changed-candidate scoring
Use chart_scratch.stage(source) for a single isolated song copy to the device's private temporary directory. It preserves the folder basename (Scorecard identity), six required files, SHA-256/size, owner-only permissions, and checks free space and source stability. Recheck with verify(root), remove only that caller-owned scratch root after use, and never copy back to an active pack. This is not a full worker bundle or an installation tool.
The scoped Scorecard session is qualified against full legacy score dictionaries for both a real staged baseline and a changed rhythm candidate using the same explicit frozen calibration. Private queue verifier accepts an opt-in session argument while retaining full legacy scoring by default. Same pack, Scorecard module and frozen database are required; verify calibration digest before/after each comparison. Fresh audio measurement, source identity, assets, LRC, ladder, timing and independent native footing remain necessary. Do not claim full repair speed from evaluation-only timing.

## Scoped native repair qualification

A local isolated Hard arrow repair completed using one explicit scoped Scorecard session, followed by an independent legacy verifier check of the changed Hard chart receipt. Exact parity passed. Native footing passed; the candidate was rejected for a lower quality score. The legacy path remains the default, and the private optimizer exposes a batch-bound opt-in for repair and assembly. No live chart was modified; native assembly through the new option is not yet qualified. Do not relax the quality acceptance gate to improve throughput.

## Fresh scoped assembly requalification

The isolated assembly workflow can explicitly requalify an existing combined candidate without replacing historical receipts. Reconstruct the selected chart blocks, check unchanged assets and original fingerprints, independently remeasure all five tiers with the pinned scoped session, rerun native footing and preserve the baseline. A real two-tier combined candidate passed all gates; a separate Hard rhythm attempt was rejected for introducing a longer gap and lower score. No live installation or new accepted repair was performed.

## Bounded rhythm proposal screening

The optional rhythm_prefilter.py ranks up to three deterministic native-planner proposals by real-onset share, tap-only pulse coverage and maximum tap gap. It rejects malformed rows, non-improving onset share, coverage loss and longer gaps before expensive native generation. Tap-only proxy results are not independent Scorecard measurements; holds and variable timing can change the final result. Private targeted repair --rhythm-trials requires rhythm mode and adds final independently measured beat coverage/max-gap non-regression to the existing meter, footing and quality gates. Legacy defaults unchanged. No live installation is authorized.

## Coordinated baseline-preserving onset search

window_onset_search.py searches bounded windows of neighboring notes using a dynamic program. It preserves step count, first/last note, per-measure count, sixteenth-grid alignment, maximum tap gap, tap coverage and fast-transition count; it only takes windows with increased detected onset hits. Individual notes may shift at most two sixteenths. Tap-only proxies do not establish hold-aware flow, independent sync or playability. The private repair entry point exposes opt-in --window-onset with onset mode, preserving meter, native footing, independent quality and final gap/coverage gates. No live installation.

## Bounded parallel verification

Two explicit isolated verification jobs, distinct recording IDs and pack scopes, single-threaded subprocesses, deadline and cleanup. Real two-song qualification returned exact serial/parallel parity for ten chart dictionaries. This is verification only; no native generation or live installation. Respect protected application activity and explicit session-specific idle confirmation.
