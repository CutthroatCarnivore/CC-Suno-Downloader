# Creative workflow: private references, portable skills

Use creative_plan.py and creative_bundle.py to select and package actual artwork references. Install the skills in this repository in your agent's skill directory or point both agents to a single canonical private copy. The supplied sample registry is fictional. Build your own private registry and verify source images. No personal art, credentials or private voice profiles are bundled.

```sh
python3 creative_plan.py art --registry private-registry.json --root /path/to/private-assets --album "Example Album" --title "Example Track" --kind track --out private-job.json
python3 creative_bundle.py private-job.json --root /path/to/private-assets --out private-job-bundle
python3 creative_plan.py suno --brief examples/creative/brief.json --profile examples/creative/profile.json --out draft.json
```

The selector chooses owner-approved identity/character images and album/track style references with exact IDs, checksum verification, path containment and reference limits. Inspect images and verify live source freshness before generation. The bundle contains actual local file copies plus a prompt/reference manifest, not provider-uploaded attachments. Attach the files with the selected provider's authorized interface and verify actual attachments before submitting. No implicit generation, paid calls or publication. The private registry, bundle and draft must stay out of source control.

For lyrics, write original material with a clear hook and genre-specific rhythmic phrasing; use bracketed tags, a single constant BPM and explicit key. Validate the complete Suno draft against the current interface; only an authorized authenticated worker may click Create. Capture resulting exact recording IDs; link lyrics, art and charting assets by those IDs. Use official LRC for charting. See the seven creative skills for the complete workflow.
