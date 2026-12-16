---
name: cc-version-number-maker
description: Give each Suno recording in a collection a stable unique version suffix and verify the saved titles by song ID.
---
# Version Number Maker

Use when asked to number or renumber takes. Work from a fresh album or playlist inventory in display order, with full Suno IDs and titles. Include every page. Repeated appearances of one ID are one recording. Suno title edits follow the recording across collections.

1. Save the original ID and title map. Confirm the scope and preserve the artist's chosen takes. Separate unrelated compositions, retaining remix, mashup partner, language and arrangement wording. Never infer publication eligibility from numbering.
2. Run the planner below on the inventory. Supply preferred IDs in priority order to resolve duplicate suffixes, for example an artist-selected take followed by picker winners. Existing valid numbers are reserved first. Unnumbered recordings get the lowest available numbers before duplicate labels. Do not renumber already unique suffixes just to close gaps.
3. Check the plan for collisions, unexpected titles and the current editor length limit. Save it before editing. Only apply requested changes through the signed-in song editor. Match the exact ID and original title immediately before saving. Skip already-applied changes. Stop on conflicting edits.
4. Reload and compare every ID to its planned title. Report failures and retain the original map for rollback. Do not change artwork, collection membership or visibility as part of numbering. If separately authorized, perform curation by ID after verification.

```python
import re
from collections import defaultdict

def plan(tracks, preferred=(), limit=80):
    suffix = re.compile(r"\s*\(Version\s+([0-9]+)\)\s*$", re.I)
    groups = defaultdict(list)
    titles = {}
    rank = {key: n for n, key in enumerate(preferred)}
    for t in tracks:
        key, title = t["id"], t["title"]
        if not key or not title.strip() or titles.setdefault(key, title) != title:
            raise ValueError("Missing ID or conflicting titles")
    for key, title in titles.items():
        base = suffix.sub("", title).strip()
        if not base or suffix.search(base):
            raise ValueError("Review stacked or empty title")
        match = suffix.search(title)
        groups[base.casefold()].append((key, base, int(match[1]) if match else 0))
    result = {}
    for rows in groups.values():
        used = set()
        pending = []
        for key, base, number in sorted(rows, key=lambda r: rank.get(r[0], len(rank))):
            if number and number not in used:
                used.add(number)
                result[key] = f"{base} (Version {number})"
            else:
                pending.append((key, base, number))
        n = 1
        for key, base, old in sorted(pending, key=lambda r: bool(r[2])):
            while n in used:
                n += 1
            result[key] = f"{base} (Version {n})"
            used.add(n)
    if any(len(s.encode("utf-16-le")) // 2 > limit for s in result.values()):
        raise ValueError("Review title length before applying")
    return [{"id": k, "before": v, "after": result[k]} for k, v in titles.items()]
```

## Multi-genre albums

Keep one number sequence per base title across genres. Different genres can share a base title without being duplicate recordings. Preserve genre and remix wording in the base title. Pass the ID map and per-track genre evidence to cc-suno-take-evaluation. Compare takes within the same genre, source combination and arrangement. Never restart numbering or fill gaps simply because other versions became link-only.

## Covers and descriptive genre words

A Suno cover (song page "Made from … Cover", or `cover_clip_id` / task `cover` in metadata) rides another song's music, so it is its own arrangement even when its genre matches an original take. Covers of the same source can compete with each other; a cover never competes with an original generation, and a cover whose source is unknown stays alone for review. Read the "Made from" section of every take before comparing.

Genre words used only to describe a sound ("piano-house chord stabs", "psytrance bassline", "trap drums") are not genres. Only the genre the style prompt actually declares counts.

Curation rule: keep the best take of each genre + arrangement group public. Only takes that share both genre and arrangement are extras. Visibility changes still need the artist's yes.

