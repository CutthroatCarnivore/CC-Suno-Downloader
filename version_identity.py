"""Conservative composition identity checks for numbered alternate takes.

Source-pair IDs and declared arrangements outrank titles. Lyrics and style
are proxies, not proof of the underlying music or original source pairing.
Missing or conflicting evidence produces separate review groups.
"""
import collections, difflib, json, re, unicodedata, uuid
from pathlib import Path

METHOD = ('Keep different genres, distinct source-song pairs, declared remix/arrangement identities, '
          'Suno covers built on different source songs (or on none), '
          'and substantially different written lyrics or style prompts separate. '
          'Unknown mashup source IDs are never interpreted as a shared source pair. '
          'Matching lyrics and style may suggest alternate takes, but source identity '
          'remains provisional and requires review. No automatic removal.')

def tokens(s):
    s=unicodedata.normalize('NFKC',str(s or '')).casefold().replace('’',"'")
    return re.findall(r"\b[\w]+(?:'[\w]+)?\b", re.sub(r'\[[^\]]*\]','',s))
def ratio(a,b):
    return difflib.SequenceMatcher(None,a,b,autojunk=False).ratio() if a and b else None
def ids(value,minimum=2):
    if not isinstance(value,(list,tuple)): return None
    result=[]
    for x in value:
        try:
            v=uuid.UUID(str(x))
            if not v.int:return None
            result.append(str(v))
        except (ValueError,TypeError,AttributeError):return None
    return tuple(sorted(result)) if len(result)>=minimum else None

# Prefer explicit metadata. Only infer known genre phrases from the style
# brief, never lyrics, BPM, artist names or incidental title words.
GENRES = (
    ('psytrance', r'psy(?:chedelic)?\s*trance|dark psy'),
    ('happy hardcore', r'happy hardcore|uk hardcore'),
    ('drum and bass', r'drum (?:and |n )?bass|dnb'),
    ('eurodance', r'euro ?dance'), ('eurobeat', r'euro ?beat'),
    ('nu metal', r'nu ?metal'), ('metalcore', r'metal ?core'),
    ('hip hop', r'hip ?hop'), ('pop punk', r'pop punk'),
    ('hardstyle', r'hard ?style'), ('tech house', r'tech house'),
    ('deep house', r'deep house'), ('progressive house', r'progressive house'),
    ('trance', r'trance'), ('house', r'house'), ('techno', r'techno'),
    ('dubstep', r'dubstep'), ('trap', r'trap'), ('hyphy', r'hyphy'),
    ('reggaeton', r'reggaeton'), ('country', r'country'), ('punk', r'punk'),
    ('metal', r'metal'), ('rock', r'rock'), ('jazz', r'jazz'),
)

SOUND_WORDS = (r'(?:chords?|stabs?|leads?|bass(?:line)?s?|synths?|pads?|pianos?|kicks?|drums?|'
               r'grooves?|riffs?|guitars?|vocals?|samples?|arps?|plucks?|hats?|snares?|claps?|'
               r'elements?|influences?|feel|flavou?r|vibes?|textures?|fx)')

def genre_key(meta, style):
    declared = meta.get('genre_id') or meta.get('genre') or meta.get('genres')
    values = declared if isinstance(declared, (list, tuple)) else [declared or style]
    found = set()
    for value in values:
        text = re.sub(r'[\W_]+', ' ', str(value).casefold().replace('&', ' and ')).strip()
        if not text:
            continue
        if declared:
            found.add(next((name for name, pat in GENRES if re.fullmatch(pat, text)), text))
            continue
        for name, pat in GENRES:
            # Skip a genre word used only to describe a sound ("piano-house
            # chord stabs", "psytrance bassline", "trap drums").
            pattern = r'\b(?:' + pat + r')\b(?!\s+' + SOUND_WORDS + r'\b)'
            if re.search(pattern, text):
                found.add(name)
                text = re.sub(pattern, ' ', text)
    return tuple(sorted(found))

def metadata(t,folder,catalog=None,overrides=None):
    id=t['id']; root=Path(catalog) if catalog else None
    m={}
    try:
        u=uuid.UUID(id)
        if root:
            raw=json.loads((root/str(u)/'meta.json').read_text(encoding='utf-8'))
            if raw.get('id')==id:m=raw.get('metadata',{})
    except (OSError,ValueError,TypeError,AttributeError):pass
    if not isinstance(m,dict):m={}
    override=(overrides or {}).get(id,{})
    if not isinstance(override,dict):override={}
    merged={**m,**t,**override}
    pair=ids(merged.get('source_song_ids') or merged.get('mashup_clip_ids') or merged.get('source_clip_ids'))
    style=tokens(merged.get('style_prompt') or merged.get('tags') or merged.get('style'))
    arrangement=merged.get('arrangement_id') or merged.get('remix_identity')
    task=str(merged.get('task','')).casefold()
    # A Suno cover rides another song's music, so it is its own arrangement:
    # covers of the same source can group, a cover never groups with an
    # original generation, and a cover with an unknown source stays alone.
    cover=merged.get('cover_clip_id') or merged.get('cover_source_id') or merged.get('covered_clip_id')
    if not arrangement and (cover or 'cover' in task):
        try:arrangement='cover:'+str(uuid.UUID(str(cover)))
        except (ValueError,TypeError,AttributeError):arrangement='cover-unverified:'+str(id)
    mashup=bool('mashup' in task or 'mashup' in t['title'].casefold() or pair or m.get('mashup_clip_ids'))
    return {'genres':genre_key(merged,merged.get('style_prompt') or merged.get('tags') or merged.get('style') or ''),'sources':pair,'style':style,'arrangement':str(arrangement).strip().casefold() if arrangement else None,'mashup':mashup}

def compare(a,b):
    """Return group compatibility and evidence; never use tempo alone as identity."""
    if a['sources'] and b['sources'] and a['sources']!=b['sources']:
        return False,'different source-song combinations'
    if a['arrangement'] and b['arrangement'] and a['arrangement']!=b['arrangement']:
        return False,'different declared arrangement/remix identities'
    if bool(a['arrangement'])!=bool(b['arrangement']):
        return False,'arrangement identity missing on one take'
    if a.get('genres') != b.get('genres'):
        return False,'different genres or genre evidence missing on one take'
    lr=ratio(a['lyrics'],b['lyrics'])
    sr=ratio(a['style'],b['style'])
    if lr is not None and lr<.75:
        return False,'substantially different written lyrics (%.0f%% similarity)'%(100*lr)
    if sr is not None and sr<.45:
        return False,'substantially different style prompts (%.0f%% similarity)'%(100*sr)
    if a['mashup'] or b['mashup']:
        if a['sources'] and b['sources']:
            return True,'same source-song pair; no detected arrangement conflict'
        if a['sources'] or b['sources']:
            return False,'source pairing known for only one take'
        if lr is not None and lr>=.92 and sr is not None and sr>=.80:
            return True,'matching written lyrics/style; source pairing unverified'
        return False,'source pairing unverified and insufficient matching arrangement evidence'
    if a['arrangement'] and a['arrangement']==b['arrangement']:
        return True,'same declared arrangement; no detected conflict'
    if lr is not None and lr>=.75:
        return True,'matching written composition; no detected style conflict'
    if sr is not None and sr>=.90:
        return True,'matching style and numbered title; lyrics unverified'
    return False,'insufficient composition evidence; preserve separately'

def partition(rows,tracks,references,folder,catalog=None):
    folder=Path(folder)
    try: overrides=json.loads((folder/'version_identity_overrides.json').read_text(encoding='utf-8'))
    except (OSError,ValueError):overrides={}
    if not isinstance(overrides,dict):overrides={}
    byid={t['id']:t for t in tracks}
    buckets=collections.OrderedDict()
    for r in rows:
        e=metadata(byid[r['id']],folder,catalog,overrides)
        ref=references.get(r['id'])
        if isinstance(ref,str):ref=tokens(ref)
        e['lyrics']=ref or []
        r['identity']={'genres':list(e['genres']),'source_song_ids':list(e['sources']) if e['sources'] else None,
                       'source_pair_verified':bool(e['sources']),
                       'written_lyrics_available':bool(e['lyrics']),
                       'style_available':bool(e['style']),
                       'declared_arrangement':e['arrangement'],
                       'mashup':e['mashup']}
        key=r['group'].casefold() if r.get('version') is not None else r['id']
        buckets.setdefault(key,[]).append((r,e))
    result=[]; audit=[]
    for batch in buckets.values():
        clusters=[]
        for row,e in sorted(batch,key=lambda x:(x[0].get('version') or 0,x[0]['id'])):
            choices=[]; conflicts=[]
            for cluster in clusters:
                checks=[compare(e,other) for _,other in cluster]
                if all(ok for ok,_ in checks):choices.append((cluster,checks))
                else:conflicts.extend(reason for ok,reason in checks if not ok)
            # Complete-link compatibility avoids a bridge joining two incompatible arrangements.
            if len(choices)==1:
                cluster,checks=choices[0];cluster.append((row,e))
                row['identity']['grouping_evidence']=sorted(set(reason for _,reason in checks))
            else:
                clusters.append([(row,e)])
                row['identity']['grouping_evidence']=sorted(set(conflicts)) or ['first take or ambiguous compatible clusters']
        base=batch[0][0]['group']
        for i,cluster in enumerate(clusters,1):
            label=base if len(clusters)==1 else f'{base} [Arrangement {i}]'
            genres=cluster[0][1]['genres']
            if genres and len(clusters)>1:
                label += ' ['+' / '.join(genres)+']'
            members=[]
            for row,e in cluster:
                row['group']=label
                row['identity']['review_required']=bool(e['mashup'] and not e['sources']) or len(clusters)>1 or not e['lyrics']
                members.append(row)
            result.append(members)
            audit.append({'song':label,'members':[r['id'] for r in members],
                          'review_required':any(r['identity']['review_required'] for r in members),
                          'evidence':[r['identity'] for r in members]})
    return result,audit
