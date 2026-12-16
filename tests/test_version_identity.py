import tempfile,uuid,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from version_identity import partition
from best_picker import version_group
A,B,C=[str(uuid.uuid4()) for _ in range(3)]
def trial(spec):
 tracks=[];rows=[];refs={}
 for i,s in enumerate(spec):
  t={'id':str(uuid.uuid4()),'title':f'Sample Mashup (Version {i+1})',**s}
  tracks.append(t);base,v=version_group(t['title']);rows.append({'id':t['id'],'group':base,'version':v});refs[t['id']]=s.get('lyrics','')
 with tempfile.TemporaryDirectory() as tmp:
  return partition(rows,tracks,refs,Path(tmp))[0]
base={'lyrics':'we can stand together and carry the light across the night','style_prompt':'melodic hardcore heavy guitar chorus singing rap'}
assert len(trial([{**base,'source_song_ids':[A,B]},{**base,'source_song_ids':[B,A]}]))==1
assert len(trial([{**base,'source_song_ids':[A,B]},{**base,'source_song_ids':[A,C]}]))==2
assert len(trial([{**base,'source_song_ids':[A,B]},{**base,'source_song_ids':[A,B],'lyrics':'completely separate composition about fruit and planets'}]))==2
assert len(trial([{**base,'arrangement_id':'rock'},{**base,'arrangement_id':'dance'}]))==2
assert len(trial([{**base},{**base}]))==1
assert len(trial([{},{}]))==2
assert len(trial([{**base,'source_song_ids':[A,B]},{**base}]))==2
assert len(trial([{**base,'source_song_ids':[A,B]},{**base,'source_song_ids':[A,B],'style_prompt':'solo acoustic country fiddle banjo roots folk'}]))==2
print('Eight synthetic composition identity checks passed.')
