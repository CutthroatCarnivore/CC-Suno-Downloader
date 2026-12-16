---
name: cc-art-reference-registry
description: Select and maintain exact-ID style and approved identity/character references with hashes and provenance.
---
# Reference registry

Use a private JSON registry with albums, tracks keyed by recording UUID, references, and character mappings. A style reference describes rendering and layout; a likeness reference is an approved depiction of the person, and an illustrated character reference is not proof of a real person's identity. A reference may serve two roles when explicitly approved. Do not substitute unknown characters. Prefer a current live exact track cover, then album style. Reserve identity slots before style and deduplicate by hash. Honor the provider's reference capacity, or stop with missing references. Check cached artwork against the live source before generation; cached is not current. Exclude rejected, archived and superseded images. Register only owner-authorized references and never redistribute private files. Inspect actual image content, record provenance and SHA-256, then use creative_plan.py and creative_bundle.py. Mark a changed file for revalidation, never silently accept a new hash.
