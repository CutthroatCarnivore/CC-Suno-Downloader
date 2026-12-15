import os,sys,tempfile,wave,json,struct,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
with tempfile.TemporaryDirectory() as d:
    os.environ['CC_SUNO_DATA']=d
    import server,best_picker,weighted_review,muq_scan
    assert server.BASE==Path(d).resolve()
    assert best_picker.version_group("Sample (Version 2)")==("Sample",2)
    t={'id':'12345678-1234-1234-1234-123456789abc','title':'Sample (Version 2)','art':'','duration':1}
    data={'title':'Synthetic smoke test','tracks':[t]}
    p=server.folder(data); stem=server.safe(t['title'])+' [12345678]'
    with wave.open(str(p/(stem+'.wav')),'wb') as w:
        w.setparams((1,2,8000,8000,'NONE','not compressed'))
        w.writeframes(b''.join(struct.pack('<h',int(5000*math.sin(i*2*math.pi*440/8000))) for i in range(8000)))
    (p/(stem+'.lrc')).write_text('[00:00.10]Test\n[00:00.50]Again\n')
    rows=server.status(data)
    assert rows[0]['wav'] and rows[0]['lrc'] and not rows[0]['art_ok']
    assert not server.manifest(data)['complete']
    assert sum(weighted_review.WEIGHTS.values())==100
    assert 'Weighted Album Review' in weighted_review.HTML
    assert 'rank' in muq_scan.JS
print('Synthetic local smoke tests passed.')
