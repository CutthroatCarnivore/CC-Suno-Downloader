# Execution safeguards and worker handoff

Use job_ledger.py for explicit local draft approval, ownership, preflight, submission barrier and result reconciliation. It does not authenticate an owner or execute external calls: trust only an authorized local operator/worker. The request is immutable and content-addressed; intentional repeats require a separately approved distinct request. Art and Suno jobs require a provider preflight receipt bound to the exact request digest before marking submitting. Once submitting or uncertain, never automatically retry. Reconcile actual provider history and exact returned IDs first. A receipt must come from real tool observations, not copied intended values.

provider_guard.py validates observed Suno fields and exact attached reference SHA-256 receipts. It does not upload, click Create, or supply credentials. Use the installed authenticated generation skill and an authorized supported provider. If the tool cannot directly receive the files, leave the job blocked. Local-only job review controls are part of the owner's private studio installation, not hosted by this repository.

worker_bundle.py creates content-addressed deterministic review requests (lyrics, highlights, takes, audit) and verifies the returned result against the same pinned code and input. This qualifies only the listed pure-Python tasks, not native chart generation, model inference or paid provider actions. Use synthetic inputs for public CI; never upload private material. The cloud smoke job publishes only a synthetic result artifact. An owner-approved private transfer and separately qualified runtime are required for real recordings.

release_bundle.py creates a new verified archive from an explicitly approved metadata and asset manifest. It validates input and archive content hashes; it does not decode audio, certify rights, meet every distributor requirement or submit a release.

metric_audit.py ranks stored chart metrics and summarizes timing observations. It never substitutes raw onset fraction for calibrated Scorecard results or claims that stored data was freshly measured. Run the actual Scorecard and independent native QC separately.

Examples:
```sh
python3 job_ledger.py --db private-jobs.db prepare suno private-draft.json --actor local-worker
python3 job_ledger.py --db private-jobs.db list
python3 worker_bundle.py prepare lyrics examples/studio/lyric-review.json synthetic-job.json --scope synthetic
python3 worker_bundle.py run synthetic-job.json synthetic-result.json
python3 worker_bundle.py verify synthetic-job.json synthetic-result.json
python3 release_bundle.py private-release.json --root /path/to/private-assets --out release.zip
```

Do not commit private databases, requests, results, receipts, audio, personal artwork or voice profiles. The public CI tests use fixtures only.

## Native planning checkpoints and audio runtime probe

plan_checkpoint.py persists immutable results for completed expensive stages. Key each checkpoint by exact source, effective engine/config/runtime hashes, planning parameters and earlier dependent plans. Verify content hashes before restoring; never count a checkpoint as independent chart QC. A new queue revision can use it to avoid redoing completed difficulty planning on interruption.

audio_worker_probe.py compares decoded PCM from an integer-only synthetic fixture across supported FFmpeg runtimes. The CI audio job publishes only a synthetic proof. Verify the returned JSON locally with python3 audio_worker_probe.py --verify result.json. This does not qualify beat inference, resampling, native GrooveAuthor or real catalog audio.

## Synthetic beat and native-runtime qualification

The chart-runtime.yml workflow installs the public Beat This CPU runtime, verifies the official final0 checkpoint SHA-256 before loading it, and runs a generated 24-second fixture. Download synthetic-beat-proof and compare against a local run with beat_worker_probe.py --compare LOCAL.json CLOUD.json. For GrooveAuthor, the probe downloads and hash-verifies the public v1.1.4 Linux archive, then uses the upstream assemblies to load the dance-single pad/graph and parse an original synthetic simfile. It does not use the private production adapter.

Verified run 49761119157: both jobs passed; local comparison found 48 matching beat timestamps and 23 matching detected downbeat timestamps, maximum difference 0 seconds. GrooveAuthor parsed one level-8 chart with 10 events and loaded pad/graph on both systems. The synthetic fixture intends accents every four beats; the 23 detected downbeats are not a ground-truth accuracy pass. These probes establish runtime parity only, not musical accuracy, full native pattern generation, real audio transfer or cloud production throughput.

## Native pattern generation parity

The upgraded public GrooveAuthor probe invokes PerformedChart.CreateWithPattern with five original synthetic configurations, fixed seeds, and quarter/eighth/sixteenth-note grids. It independently re-analyzes the generated events through ExpressedChart. The validation helper native_pattern_probe.py checks every row/lane and footing receipt, compares Linux and Mac outputs, and can serialize an exclusive new synthetic five-chart SSC via --emit-fixture. Fixture difficulty labels are not measured production meters.

Verified Linux job in run 49764004461, source 65d1653: 184 generated note rows across five patterns, 179 alternating transitions, exact matching note/footing receipts across Linux and Mac. The returned notes were serialized locally into an SSC byte-identical to the locally generated fixture and reparsed by the production Mac native footing analyzer; all five chart counts matched, with zero jumps, brackets, same-foot jacks/doublesteps, or crossover-like footings. This is not a full-song production chart, Scorecard calibration, pad playtest, or private worker qualification. No private engine or audio was transferred.

## Scoped private full-song handoff

scoped_worker_manifest.py constructs a local explicit file manifest, verifies exact content hashes and rejects path traversal, symlinks, extra files and conflicting destinations. It does not transmit data, provision machines or establish remote identity. Use manifest/verify/prepare with a separately reviewed exact recording scope. Keep private payloads and manifests out of the public repository. A private authorized worker must verify the manifest before execution, bind its actual result to the request and provide independently verifiable execution evidence.

returned_chart_gate.py validates candidate timing, effective preset hashes, the five-tier meter and note-count ladder, rows, lanes, holds and native-success evidence before local staging. This strict gate is for the specified one-song sandbox and may reject other legitimate production arrangements; do not silently relax it. Structural validation does not prove remote provenance, verify every native event or independently score the chart. Reconstruct the SSC in a new local folder with verified audio and official LRC/art retained; run independent Scorecard and native footing analysis before review. Never auto-install.

A real local handoff rehearsal verified 45 scoped files (13.24 MB) and a five-tier native candidate with 1,462 note rows. Portable path imports and presets loaded, and local reconstruction reproduced the previously independently measured SSC byte-for-byte with all six ancillary files intact. No remote execution, fresh scoring or transfer was performed. The private-worker provisioning action was blocked; public CI uses synthetic inputs only.

## Effective search identity and checkpoint safety

search_identity.py extracts literal environment reads from the planner and snapshots the effective values per attempt. A ladder retry that changes search weights or random salt must not restore an earlier plan. Include the immutable native input key, prior tier rows, bounds, search budget and effective search settings in each checkpoint identity. Reject dynamic environment reads until explicitly accounted for. Cache identity must also cover the actual meter model, audio-analysis dependencies, native pad/step graph, runtime configuration and FFmpeg.

Local V5 integration smoke: actual Medium rhythm plan saved with 277 rows at a reduced search budget, restored on an identical attempt, and correctly missed on a changed ladder salt/weight. This confirms checkpoint isolation, not full production-budget resume or a new chart quality result. Keep V4 snapshots for evidence; unfinished builds should initialize V5 rather than reusing old checkpoints.

## Frozen calibration for chart repair

calibration_snapshot.py makes a read-only SQLite backup of the calibration source, fingerprints the snapshot and verifies it after candidate scoring. Use the same snapshot for baseline and candidate independent measurement; do not compare results measured against different calibration states. Retain candidate and baseline SSC hashes in new receipts. Before reusing an old combined-candidate report, verify its exact chart and asset fingerprints and label the measurements historical, not fresh. Never overwrite a live chart or treat structural verification as a playtest.

## Derived cache-key isolation

A derived checkpoint identity exported for child processes is not a search input. Use one effective-search fingerprint, exclude only explicitly derived bookkeeping keys, and compare full inputs before and after the export. If publication rejects a completed candidate, retain the artifact under hold and independently measure a staged copy; do not mark that cache verified.

## Cold/warm cache qualification

Use cache_qualification.py to compare explicit artifact sets from separate cold and warm destinations. Require a real cold miss and warm hit on the same stage and cache key, positive finite recorded durations, and identical file membership and SHA-256 hashes. Abort a warm-only qualification on cache miss rather than falling back to computation. Independently check the staged SSC, matching source assets and native footing/Scorecard. Stage speedup is not end-to-end throughput. Do not publish private receipts or infer playtest readiness from cache parity.
