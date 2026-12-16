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

shared={**base,'source_song_ids':[A,B]}
def genre_trial(x,y):
 return trial([{**shared,**x},{**shared,**y}])
assert len(genre_trial({'genre':'pop'},{'genre':'rock'}))==2
assert len(genre_trial({'genre':'Eurodance'},{'genre':'euro-dance'}))==1
assert len(genre_trial({'genre':'trance'},{}))==2
assert len(genre_trial({'genres':['pop','house']},{'genres':['house','pop']}))==1
common=' constant tempo male vocal steady beat and crisp clear mix for dancing'
def style(name):return {'style_prompt':name+common}
assert len(genre_trial(style('dark psychedelic trance'),style('happy hardcore eurobeat')))==2
assert len(genre_trial(style('psytrance'),style('trance')))==2
assert len(genre_trial(style('eurodance'),style('eurobeat')))==2
assert genre_trial(style('happy hardcore eurobeat'),style('happy hardcore eurobeat'))[0][0]['identity']['genres']==['eurobeat','happy hardcore']
print('Eight genre grouping checks passed.')

def plain(spec):
 tracks=[];rows=[];refs={}
 for i,s in enumerate(spec):
  t={'id':str(uuid.uuid4()),'title':f'Sample Song (Version {i+1})',**s}
  tracks.append(t);base,v=version_group(t['title']);rows.append({'id':t['id'],'group':base,'version':v});refs[t['id']]=s.get('lyrics','')
 with tempfile.TemporaryDirectory() as tmp:
  return partition(rows,tracks,refs,Path(tmp))[0]
hh={**base,'style_prompt':'happy hardcore eurobeat gamer rave anthem 174 bpm supersaw leads'}
assert len(plain([{**hh,'cover_clip_id':A},{**hh}]))==2
assert len(plain([{**hh,'cover_clip_id':A},{**hh,'cover_clip_id':A}]))==1
assert len(plain([{**hh,'cover_clip_id':A},{**hh,'cover_clip_id':B}]))==2
assert len(plain([{**hh,'task':'cover'},{**hh,'task':'cover'}]))==2
print('Four cover arrangement checks passed.')
from version_identity import genre_key
assert genre_key({},'90s Eurodance, rolling octave bassline, piano-house chord stabs')==('eurodance',)
assert genre_key({},'full-on dark psy, rolling triplet psytrance bassline, trap drums')==('psytrance',)
assert genre_key({},'deep house groove track, deep house')==('deep house',)
print('Three descriptive-genre checks passed.')
