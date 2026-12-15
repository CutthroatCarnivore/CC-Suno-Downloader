"""Validate cached full-song critiques and rank only complete version groups."""
import json, math
from pathlib import Path
from analyze import digest,source_file,write_json
KEYS=('Coherence','Musicality','Memorability','Clarity','Naturalness')
def report(folder):
    m=json.loads((folder/'cc_export_manifest.json').read_text())
    t=json.loads((folder/'best_version_picker.json').read_text())
    c=json.loads((folder/'musecritic_audio_cache.json').read_text())
    if {x['id'] for x in m['tracks']}!={x['id'] for g in t['groups'] for x in g['takes']}:raise ValueError('Technical report is stale.')
    groups=[]
    for g in t['groups']:
        rows=[]
        for x in g['takes']:
            row={**x}
            z=c['tracks'].get(x['id'],{})
            try:
                s=z['scores'];valid=z['sha256']==digest(source_file(folder,x)) and all(k in s and math.isfinite(s[k]) and 1<=s[k]<=5 for k in KEYS) and isinstance(z.get('critique'),str) and bool(z['critique'].strip())
            except Exception:valid=False
            if valid and 'album_score' in x:
                # Normalize the model's 1–5 scale; emphasize memorability and vocal naturalness.
                q=sum(s[k]*w for k,w in zip(KEYS,[.15,.25,.30,.10,.20]))
                row.update(musecritic=s,critique=z['critique'],deep_album_score=round(.70*(q-1)*25+.30*x['album_score'],2))
            rows.append(row)
        ranked=sorted(rows,key=lambda x:-x.get('deep_album_score',-1))
        w=ranked[0] if all('deep_album_score' in x for x in rows) else None
        why=[]
        if w:
            why.append('Model predictions (1–5): '+', '.join(f'{k} {w["musecritic"][k]:.2f}' for k in KEYS))
            if len(ranked)>1:
                alt=ranked[1];margin=w['deep_album_score']-alt['deep_album_score']
                why.append(f'Combined score advantage over {alt["title"]}: {margin:.2f} points.')
                if margin<3:why.append('Close decision; review both.')
            why.append(w['critique'])
        else:why.append('Full-song model evidence missing for at least one take.')
        groups.append({'song':g['song'],'album_winner':w['id'] if w else None,'stamina_winner':g['stamina_winner'],'album_reason':why,'takes':ranked})
    result={'title':m['title'],'track_count':len(m['tracks']),'song_count':len(groups),'complete':all(g['album_winner'] for g in groups),'method':'MuseCritic full-song model predictions, not human ratings. 70% weighted aesthetics (memorability 30%, musicality 25%, vocal naturalness 20%, coherence 15%, structure 10%), 30% technical score. Does not establish singer identity. Raw critique language follows the upstream model prompt.','groups':groups}
    write_json(folder/'musecritic_version_picker.json',result)
    md=['# '+m['title']+' — MuseCritic full-song picks','',result['method'],'']
    for g in groups:
        w=next((x for x in g['takes'] if x['id']==g['album_winner']),None)
        md.extend(['## '+g['song'],w['title'] if w else 'Pending',*g['album_reason'],''])
    (folder/'musecritic_version_picker.md').write_text('\n'.join(md),encoding='utf-8')
    return result

