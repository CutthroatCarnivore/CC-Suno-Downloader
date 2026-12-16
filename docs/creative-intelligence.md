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
