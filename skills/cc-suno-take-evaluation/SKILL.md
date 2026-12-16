---
name: cc-suno-take-evaluation
description: Evidence-based take selection
---
# Evidence-based take selection

Use existing Best Version Picker/version_identity and actual playback/audio metrics. Group verified same compositions only; distinct mashups, remixes, languages, genres, arrangements and Suno covers (each cover is its own arrangement, keyed by its source song) stay separate. production_tools.take_review combines explicitly supplied voice, hook, stamina, mix and lyric scores, requiring evidence for each. Missing ratings stay unranked. Subjective voice/hook judgment needs listening, not global audio proxies. No automatic publish/unpublish or deletion.

## Compare versions within each genre

1. Inventory all song IDs before editing. Capture per-track style prompts and source IDs. Record remakes and other distinct arrangements with separate arrangement IDs. When numbering is requested, use cc-version-number-maker and retain the original title map.
2. Run Best Version Picker and inspect the genres and evidence in version_identity_report.json. The genre detector uses metadata and style phrases. Check incidental influences, negated genres, missing labels, and hybrids before choosing winners. Never classify by tempo alone.
3. Correct ambiguous labels in version_identity_overrides.json under the full recording ID using genre_id, genre or genres. Preserve existing source and arrangement fields. Rerun the picker and confirm each intended genre and arrangement has its own comparison group.
4. Shortlist a winner per comparable group. Keep artist-selected takes and distinct source combinations separate from any list of extras. Explain the evidence and any missing audio or lyric checks.
5. Only change visibility when separately requested. Match each ID to its saved title, verify link-only status for extras and check the remaining public IDs. Preserve the original title and visibility map for recovery.
