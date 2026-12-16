---
name: cc-suno-run-prep
description: Validate a complete Suno draft with exact voice settings, lyric tags, constant BPM, key, exclusions and a single-run submission checklist.
---
# Suno run preparation

Use creative_plan.py suno --brief BRIEF.json --profile PRIVATE_PROFILE.json --out JOB.json. The owner chooses the actual genre, voice/persona, explicitness, BPM, key and settings; do not invent or expose private voice identifiers. The style prompt stays within the supported field length, with steady tempo, exact lyric performance and hard stop. Do not exclude the desired voice or requested genre. Confirm current interface availability and account controls with the authenticated generation skill. For each authorized run, clear old fields and set title, lyrics, style, exclude, voice, duration, gender, influence, weirdness, personalization, variety and Max Mode. Re-read the actual fields and record verified values. Create once unless the owner specifically requests more; one run may return two takes. If submission is uncertain, inspect library history before retrying. Record exact take IDs and authorized draft destination, and do not auto-publish or download paid assets. Reuse authorized asset acquisition for charting; official LRC is the source of timed lyrics.

## Guarded execution (2026-12-15)
Use job_ledger.py and provider_guard.py to compare the real visible form with the immutable draft; require exact fields before the submitting barrier. Never retry after an ambiguous Create response.
