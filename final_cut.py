"""Combine verified technical and MuQ style results for personal curation."""
import json,datetime
from pathlib import Path
def report(folder):
    folder=Path(folder)
    technical=json.loads((folder/'best_version_picker.json').read_text())
    style=json.loads((folder/'muq_style_scan.json').read_text())
    techids={t['id'] for g in technical['groups'] for t in g['takes']}
    styleids={t['id'] for t in style['tracks']}
    if techids!=styleids:raise ValueError('Technical and style scan track IDs differ; analyze the same complete collection first.')
    lookup={g['song']:g for g in style['groups']}
    rows=[]
    for g in technical['groups']:
        m=lookup[g['song']]
        tid=g['album_winner']; sid=m['style_winner']
        chosen=sid if sid!=tid and not m['style_tie'] else tid
        t=next(t for t in g['takes'] if t['id']==chosen)
        score=next(a['style_similarity'] for a in m['takes'] if a['id']==chosen)
        gap=m['gap']
        why=('Both technical and style rankings agree.' if tid==sid else 'Style difference exceeds Toolkit’s 0.02 tie threshold; prefer the style winner.' if chosen==sid else 'The top style scores are within Toolkit’s 0.02 tie threshold; retain the technical winner.')
        rows.append({'song':g['song'],'id':chosen,'title':t['title'],'technical_winner':tid,'style_winner':sid,'technical_score':t['album_score'],'style_similarity':score,'style_gap':gap,'why':why,'bpm':t.get('bpm'),'steady_pct':t.get('steady_pct'),'lufs':t.get('lufs'),'true_peak':t.get('true_peak'),'stamina_winner':g['stamina_winner'],'takes':m['takes']})
    result={'title':technical['title'],'source_count':len(techids),'selected_count':len(rows),'rule':'Personal curation: prefer a clear MuQ style winner; retain the technical winner when the top two MuQ scores differ by less than 0.02. The threshold is not a statistical confidence interval. No subjective vocal identity or hook assessment.','license':style['license'],'brief':style['brief'],'diagnostics':style['diagnostics'],'tracks':rows}
    (folder/'final_album_cut.json').write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding='utf-8')
    md=['# '+result['title']+' — final curation report','',f"{len(techids)} recordings → {len(rows)} selected songs.",'',result['rule'],'',result['license'],'','Style brief: '+result['brief'],'','| Song | Selected take | Technical score | Style cosine | Reason |','|---|---|---:|---:|---|']
    for r in rows:md.append(f"| {r['song']} | [{r['title']}](https://suno.com/song/{r['id']}) | {r['technical_score']:.2f} | {r['style_similarity']:.4f} | {r['why']} |")
    md+=['','## Per-song evidence','']
    for r in rows:
        md += [f"### {r['title']}",r['why'],f"Estimated BPM: {r['bpm']}; steady pulse windows: {r['steady_pct']}%; LUFS: {r['lufs']}; true peak: {r['true_peak']} dBFS.",'']
        for a in r['takes']:md.append(f"- {a['title']}: style cosine {a['style_similarity']:.4f}; technical score {a['technical_score']}.")
        md.append('')
    md+=['## Limitations','The AI evaluates style similarity on a high-energy 30-second excerpt, not the entire recording. The technical analysis covers the full WAV. Review singer authenticity, pronunciation, melody, hooks and close calls by listening. Model weights are licensed for noncommercial use; obtain appropriate rights before commercial use. No recordings are deleted.','']
    (folder/'final_album_cut.md').write_text('\n'.join(md),encoding='utf-8')
    return result

